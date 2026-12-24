#!/usr/bin/env python3
"""
planche_se3130_texture.py
Dessine la texture de la planche SE 3130 du modèle libre : la face avant
dépliée (voir planche_se3130_donnees.py), peinte en noir satiné (les tôles autour sont olive), avec ses
plaques vissées, les faces des cadrans sans aiguilles (même dessin que le
poste 3dexport, interieur_4096.py), les disjoncteurs, interrupteurs, boutons,
la radio et les étiquettes du pupitre. En haut, des aplats de couleur pour
les pièces sans dessin. planche_se3130.py la plaque ensuite sur la géométrie.

Usage :
    python3 tools/modele/planche_se3130_texture.py ~/.cache/cc/planche/planche-se3130.png

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import interieur_4096 as I  # noqa: E402
import planche_se3130_donnees as D  # noqa: E402

SURECH = 2  # dessin à 2x puis réduit, pour des traits lisses
POLICE = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
PEINTURE = (27, 28, 29)  # façade noir satiné
CAISSON = (66, 69, 52)   # tôles olive autour de la façade
JOINT = (50, 51, 52)
OMBRE_LARGEUR, OMBRE_FORCE = 0.090, 0.70  # sous la casquette : portée en m, part de lumière perdue
BLANC = (225, 225, 218)
GRIS = (120, 120, 118)


# Faces du modèle libre d'après les graduations du manuel (figure 1-1) : les
# barres épaisses du schéma sont des traits rouges, ses arcs creux des arcs
# verts. Les autres faces (volts, servo) restent celles du poste 3dexport.
G = D.GRADUATIONS
_TACHY_INT = dict(r_ext=0.50, r_maj=0.42, r_min=0.46, r_chiffres=0.31, police=0.12, r_arc=0.52,
                  l_arc=0.05)
_HUILE = dict(pivot=0.45, r_ext=0.45, r_maj=0.36, r_min=0.40, r_chiffres=0.26, police=0.10,
              r_arc=0.42, l_arc=0.05)
FACES = dict(I.FACES)
FACES.update({
    "tachymetre": dict(
        echelles=[
            I.echelle(None, None, 0, 40000, 2000,
                      {0: "0", 10000: "10", 20000: "20", 30000: "30", 40000: "40"},
                      arcs=[(32000, 35000, I.VERT)], table=G["turbine"],
                      reperes=[(32000, I.ROUGE), (35000, I.ROUGE)]),
            I.echelle(None, None, 0, 420, 25, {v: str(v // 10) for v in range(50, 401, 50)},
                      arcs=[(280, 420, I.VERT)], table=G["rotor"],
                      reperes=[(280, I.ROUGE), (420, I.ROUGE), (325, I.TRAIT)], **_TACHY_INT),
        ],
        textes=[("ROTOR", 0.20, 0.09), ("TURBINE", 0.80, 0.10)], moyeux=[0.0]),
    "triple": dict(
        echelles=[
            I.echelle(-65, 130, 0, 800, 50, {0: "0", 200: "2", 400: "4", 600: "6", 800: "8"},
                      reperes=[(550, I.ROUGE)]),
            I.echelle(-100, 85, 0, 120, 10, {0: "0", 40: "4", 80: "8", 120: "12"},
                      arcs=[(20, 80, I.VERT)], reperes=[(20, I.ROUGE), (80, I.ROUGE)], **_HUILE),
            I.echelle(None, None, 0, 6, 0.5, {0: "0", 2: "2", 4: "4", 6: "6"},
                      arcs=[(0.8, 4, I.VERT)], table=G["huile_bar"],
                      reperes=[(0.8, I.ROUGE), (4, I.ROUGE)], **_HUILE),
        ],
        textes=[("TUYÈRE x100", -0.40, 0.09), ("HUILE", 0.86, 0.09)], moyeux=[0.0, 0.45]),
    "pas": dict(
        echelles=[I.echelle(None, None, 6, 20, 1, {v: str(v) for v in range(6, 21, 2)},
                            table=G["pas"], reperes=[(14.5, I.ROUGE)], police=0.15)],
        textes=[("PAS", 0.36, 0.12), ("degrés", 0.54, 0.10)], moyeux=[0.0]),
    "carburant": dict(
        echelles=[I.echelle(-60, 120, 0, 150, 10, {0: "0", 30: "3", 60: "6", 90: "9", 120: "12",
                                                   150: "15"},
                            reperes=[(4, I.ROUGE)], police=0.17)],
        textes=[("CARBURANT", 0.38, 0.10), ("US gal x10", 0.56, 0.09)], moyeux=[0.0]),
    "anemometre": dict(
        echelles=[I.echelle(None, None, 20, 140, 5, {v: str(v) for v in range(20, 141, 20)},
                            arcs=[(30, 95, I.VERT), (95, 105, I.JAUNE)], table=G["anemometre"],
                            reperes=[(105, I.ROUGE)], police=0.15, r_chiffres=0.60)],
        textes=[("kt", 0.42, 0.14)], moyeux=[0.0]),
})


def px(u, s):
    x, y = D.pixel(u, s)
    return (x * SURECH, y * SURECH)


def mm(m):
    """Longueur en px du dessin suréchantillonné."""
    return D.metres_en_px(m) * SURECH


def police(hauteur_m):
    return ImageFont.truetype(POLICE, max(6, int(mm(hauteur_m))))


def texte(d, u, s, t, hauteur=0.004, couleur=BLANC):
    d.text(px(u, s), t, font=police(hauteur), fill=couleur, anchor="mm")


def disque(d, u, s, r, couleur, contour=None, epais=1):
    x, y = px(u, s)
    d.ellipse([x - mm(r), y - mm(r), x + mm(r), y + mm(r)], fill=couleur, outline=contour,
              width=epais)


def plaque(d, u0, u1, s0, s1):
    """Plaque vissée : joint clair en retrait de 2 mm et une vis à chaque coin."""
    a, b = px(u0 + 0.002, s1 - 0.002), px(u1 - 0.002, s0 + 0.002)
    d.rectangle([a, b], outline=JOINT, width=int(mm(0.0012)))
    for u, s in ((u0 + 0.007, s0 + 0.007), (u1 - 0.007, s0 + 0.007),
                 (u0 + 0.007, s1 - 0.007), (u1 - 0.007, s1 - 0.007)):
        disque(d, u, s, 0.0022, (70, 70, 72))
        x, y = px(u, s)
        d.line([x - mm(0.0016), y, x + mm(0.0016), y], fill=(20, 20, 20), width=int(mm(0.0006)))


def interrupteur(d, u, s, nom=None):
    """Embase et étiquette d'un interrupteur ; l'écrou et le levier sont en relief."""
    disque(d, u, s, 0.0045, (85, 85, 88), (40, 40, 40), int(mm(0.0006)))
    if nom:
        texte(d, u, s + 0.010, nom, 0.0036)


def disjoncteur(d, u, s, nom=None):
    disque(d, u, s, 0.0054, (200, 200, 195))
    if nom:
        texte(d, u, s + 0.010, nom, 0.0034)


def bouton(d, u, s, r, nom=None):
    """Bouton rond strié, avec son index."""
    disque(d, u, s, r, (10, 10, 10), (60, 60, 60), int(mm(0.0008)))
    disque(d, u - r * 0.2, s + r * 0.2, r * 0.5, (35, 35, 36))
    x, y = px(u, s)
    d.line([x, y - mm(r * 0.9), x, y - mm(r * 0.4)], fill=BLANC, width=int(mm(0.0012)))
    if nom:
        texte(d, u, s - r - 0.005, nom, 0.0030)


def etiquette(d, u, s, t, hauteur=0.0040):
    """Texte dans un cadre blanc, comme sur les appareils réels."""
    x, y = px(u, s)
    x0, y0, x1, y1 = d.textbbox((x, y), t, font=police(hauteur), anchor="mm")
    m = mm(0.0014)
    d.rectangle([x0 - m, y0 - m, x1 + m, y1 + m], outline=BLANC, width=int(mm(0.0006)))
    texte(d, u, s, t, hauteur)


def fond(img_l, img_h):
    """Peinture unie au grain fin, assombrie au bord du capot."""
    alea = np.random.default_rng(3130)
    grain = alea.normal(0.0, 2.0, (img_h, img_l))
    base = np.array(PEINTURE, np.float32)[None, None, :]
    # Ombre de la casquette : distance au bord du capot, dessinée sur son masque.
    masque = Image.new("L", (img_l, img_h), 0)
    r, arc = D.CAPOT[4], D.ARC_CENTRE
    contour = [(D.CAPOT[1], D.S_CAPOT)]
    demi = np.arccos(D.CAPOT[1] / r)
    contour += [(r * np.cos(a), arc + r * np.sin(a)) for a in np.linspace(demi, np.pi - demi, 60)]
    contour.append((D.CAPOT[0], D.S_CAPOT))
    # Prolongé vers le bas : ce bord-là n'a pas de casquette.
    contour = [(u, s - 0.2 if s <= D.S_CAPOT else s) for u, s in contour]
    ImageDraw.Draw(masque).polygon([px(u, s) for u, s in contour], fill=255)
    bord = ndimage.distance_transform_edt(np.asarray(masque)) / mm(1.0)
    y = np.arange(img_h)[:, None]
    capot = (y < px(0, D.S_CAPOT)[1]) & (np.asarray(masque) > 0)
    ombre = np.where(capot, OMBRE_FORCE * np.clip(1.0 - bord / OMBRE_LARGEUR, 0.0, 1.0) ** 1.5, 0.0)
    rgb = (base + grain[..., None]) * (1.0 - ombre[..., None])
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def dessiner():
    L, H = D.LARGEUR * SURECH, D.HAUTEUR * SURECH
    img = fond(L, H)
    d = ImageDraw.Draw(img)

    # Aplats des pièces sans dessin.
    couleurs = {"peinture": CAISSON, "lunette": (16, 16, 17), "rouge": (165, 20, 20),
                "noir": (6, 6, 6), "metal": (140, 140, 140)}
    for nom, (u, s) in D.APLATS.items():
        a = px(u - D.APLAT_DEMI, s + D.APLAT_DEMI)
        b = px(u + D.APLAT_DEMI, s - D.APLAT_DEMI)
        d.rectangle([a, b], fill=couleurs[nom])
    u, s, c = D.VITRE_DESSIN
    d.rectangle([px(u - c, s + c), px(u + c, s - c)], fill=(52, 12, 11))
    u, s, l, h = D.FREIN_PLAQUE_DESSIN
    d.rectangle([px(u - l / 2, s + h / 2), px(u + l / 2, s - h / 2)], fill=(190, 190, 182))
    texte(d, u, s, "FREIN ROTOR", 0.0056, (35, 35, 35))

    # Plaques : col, trois rangées du bandeau, trois du pupitre.
    plaque(d, *D.COL[:4])
    for s0, s1 in D.PLAQUES_BANDEAU:
        plaque(d, D.BANDEAU[0], D.BANDEAU[1], s0, s1)
    for s0, s1 in D.PLAQUES_PUPITRE:
        plaque(d, D.PUPITRE[0], D.PUPITRE[1], s0, s1)

    # Capot : étiquettes des deux voyants du haut, sous eux (la casquette
    # couvrirait celles du dessus).
    for nom, texte_voyant in (("huile_btp", "HUILE BTP"), ("pression_carburant", "PRESS. CARB.")):
        u, s = next((v[1], v[2]) for v in D.VOYANTS if v[0] == nom)
        etiquette(d, u, s - 0.018, texte_voyant)

    # Col : étiquettes du frein rotor (12) et volet de contrôle puissance (49).
    u0, u1, s0, s1 = D.FREIN_ROTOR
    texte(d, (u0 + u1) / 2, s0 - 0.006, "FREIN ROTOR", 0.0032)
    a, b = px(0.045, s1 + 0.002), px(0.110, s0 - 0.002)
    d.rectangle([a, b], fill=(190, 190, 182), outline=(90, 90, 90), width=int(mm(0.0008)))
    texte(d, 0.0775, (s0 + s1) / 2 + 0.003, "CONTRÔLE", 0.0030, (30, 30, 30))
    texte(d, 0.0775, (s0 + s1) / 2 - 0.003, "PUISSANCE", 0.0030, (30, 30, 30))

    # Bandeau, rangée haute : étiquettes des voyants, sélecteur moteur (18),
    # génératrice (50) et batterie (51).
    r = D.RANG_VOYANTS
    for nom, texte_voyant in (("relais", "RELAIS"), ("demarreur", "DÉMAR."),
                              ("micropompe", "MICROP."), ("generatrice", "GÉNÉ.")):
        u = next(v[1] for v in D.VOYANTS if v[0] == nom)
        texte(d, u, r - 0.016, texte_voyant, 0.0036)
    for u, s, nom in D.INTERRUPTEURS:
        interrupteur(d, u, s, nom)
    for u, s, nom in D.DISJONCTEURS:
        disjoncteur(d, u, s, nom)

    # Pupitre : boîte d'interphone, radio VHF, leviers de carburant.
    texte(d, 0.0, 0.183, "INTERPHONE", 0.0040)
    for u, s, r, nom in D.BOUTONS:
        bouton(d, u, s, r, nom)
    # Robinet de compensation latérale (64) : étoile à droite.
    x, y = px(0.060, 0.158)
    pts = []
    for k in range(10):
        r = mm(0.014 if k % 2 == 0 else 0.007)
        a = k * np.pi / 5
        pts.append((x + r * np.sin(a), y - r * np.cos(a)))
    d.polygon(pts, fill=(15, 15, 15), outline=(90, 90, 90))
    texte(d, 0.060, 0.137, "COMPENS.", 0.0028)

    texte(d, 0.0, 0.118, "VHF", 0.0045)
    for u0 in (-0.082, 0.010):
        a, b = px(u0, 0.111), px(u0 + 0.072, 0.089)
        d.rectangle([a, b], fill=(5, 5, 5), outline=(80, 80, 80), width=int(mm(0.001)))
    texte(d, -0.046, 0.100, "118.50", 0.011, (255, 150, 40))
    texte(d, 0.046, 0.100, "122.80", 0.011, (255, 150, 40))

    img = img.resize((D.LARGEUR, D.HAUTEUR), Image.LANCZOS).convert("RGBA")

    # Faces des cadrans dessinés (les autres reçoivent un instrument FlightGear).
    for nom, u, s, _, r_face, _ in D.CADRANS:
        if r_face <= 0.0:
            continue
        motif = I.face_cadran(D.metres_en_px(r_face), nom, FACES)
        x, y = D.pixel(u, s)
        img.alpha_composite(motif, (int(round(x - motif.width / 2)),
                                    int(round(y - motif.height / 2))))
    # Jauge carburant : lentille du voyant de bas niveau, dans le haut de la face.
    nom, u, s, _, r_face, _ = next(c for c in D.CADRANS if c[0] == "carburant")
    d = ImageDraw.Draw(img)
    x, y = D.pixel(u, s + 0.32 * r_face)
    r = D.metres_en_px(0.13 * r_face)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(90, 14, 10), outline=(120, 120, 118))
    return img.convert("RGB")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sortie = os.path.expanduser(sys.argv[1])
    os.makedirs(os.path.dirname(sortie), exist_ok=True)
    dessiner().save(sortie)
    print("planche_se3130_texture : écrit", sortie)


if __name__ == "__main__":
    main()

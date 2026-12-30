#!/usr/bin/env python3
"""
planche_se3130_texture.py
Dessine la texture de la planche SE 3130 du modèle libre : la face avant
dépliée (voir planche_se3130_donnees.py), peinte en noir satiné, avec ses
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
PEINTURE = (27, 28, 29)  # noir satiné, façade et tôles (photos d'appareils réels)
JOINT = (50, 51, 52)
OMBRE_LARGEUR, OMBRE_FORCE = 0.090, 0.70  # sous la casquette : portée en m, part de lumière perdue
BLANC = (225, 225, 218)
GRIS = (120, 120, 118)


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
    disque(d, u, s, 0.0054, (120, 48, 42))
    if nom:
        texte(d, u, s + 0.0105, nom, 0.0032)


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
    # Elle s'efface avec les flancs de la casquette.
    s = D.S1 * (1.0 - y / img_h)
    part = np.clip((s - D.CASQUETTE_FIN + 0.02) / D.CASQUETTE_ARRONDI, 0.0, 1.0)
    ombre = np.where(capot, part * OMBRE_FORCE
                     * np.clip(1.0 - bord / OMBRE_LARGEUR, 0.0, 1.0) ** 1.5, 0.0)
    rgb = (base + grain[..., None]) * (1.0 - ombre[..., None])
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def plaque_vne(img):
    """Table des vitesses limites, tournée d'un quart de tour dans la texture."""
    p = D.PLAQUE_VNE
    L, H = (int(mm(p[c] * p["echelle"])) for c in ("largeur", "hauteur"))
    t = Image.new("RGB", (L, H), (14, 14, 14))
    d = ImageDraw.Draw(t)
    d.rectangle([4, 4, L - 5, H - 5], outline=BLANC, width=3)
    lignes = [["kg \\ m", *D.VNE_ALTITUDES_M]] + [[m, *v] for m, v in D.VNE_KMH.items()]
    haut = H / (len(lignes) + 1.6)
    f = ImageFont.truetype(POLICE, int(haut * 0.68))
    d.text((L / 2, haut * 0.75), "VITESSES À NE JAMAIS DÉPASSER (km/h)", font=f, fill=BLANC, anchor="mm")
    for i, ligne in enumerate(lignes):
        y = haut * (i + 1.75)
        d.line([10, y - haut / 2, L - 11, y - haut / 2], fill=GRIS, width=1)
        for j, valeur in enumerate(ligne):
            d.text((L * (j + 0.5) / 7, y), str(valeur), font=f, fill=BLANC, anchor="mm")
    t = t.rotate(90, expand=True)
    x, y = px(*p["dessin"])
    img.paste(t, (int(x - t.width / 2), int(y - t.height / 2)))


def dessiner():
    L, H = D.LARGEUR * SURECH, D.HAUTEUR * SURECH
    img = fond(L, H)
    d = ImageDraw.Draw(img)

    # Aplats des pièces sans dessin.
    couleurs = {"peinture": PEINTURE, "lunette": (16, 16, 17), "rouge": (165, 20, 20),
                "noir": (6, 6, 6), "metal": (140, 140, 140), "ivoire": (214, 204, 172)}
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

    # Capot : étiquettes des voyants, sous ceux du haut (la casquette les
    # couvrirait) et au-dessus des autres.
    for nom, sens, texte_voyant in (
            ("huile_btp", -1.0, "PRESS. HUILE BTP"), ("debit_maxi", -1.0, "DÉBIT"),
            ("pression_carburant", 1.0, "PRESS. CARB."), ("filtre", 1.0, "FILTRE CARB.")):
        u, s = next((v[1], v[2]) for v in D.VOYANTS if v[0] == nom)
        etiquette(d, u, s + sens * (D.rayons_voyant(nom)[1] + 0.006), texte_voyant, 0.0036)

    # Col : étiquettes du frein rotor (12) et volet de contrôle puissance (49).
    u0, u1, s0, s1 = D.FREIN_ROTOR
    texte(d, (u0 + u1) / 2, s0 - 0.006, "FREIN ROTOR", 0.0032)
    a, b = px(0.045, s1 + 0.002), px(0.110, s0 - 0.002)
    d.rectangle([a, b], fill=(190, 190, 182), outline=(90, 90, 90), width=int(mm(0.0008)))
    texte(d, 0.0775, (s0 + s1) / 2 + 0.003, "CONTRÔLE", 0.0030, (30, 30, 30))
    texte(d, 0.0775, (s0 + s1) / 2 - 0.003, "PUISSANCE", 0.0030, (30, 30, 30))

    # Bandeau, rangée haute : sélecteur de démarrage entre ses deux étiquettes
    # rouges, voyants, puis interrupteurs marche (M) et arrêt (A).
    r = D.RANG_VOYANTS
    u, s, demi_u, demi_s = D.SELECTEUR
    for signe, nom in ((1.0, "DÉMAR."), (-1.0, "VENT.")):
        c = s + signe * (demi_s + 0.0040)
        d.rectangle([px(u - demi_u, c + 0.0028), px(u + demi_u, c - 0.0028)], fill=(165, 25, 25))
        texte(d, u, c, nom, 0.0034)
    for nom, texte_voyant in (("demarreur", "DÉMAR."), ("micropompe", "ROBINET"),
                              ("relais", "BLOC. DÉM."), ("generatrice", "GÉNÉ.")):
        u = next(v[1] for v in D.VOYANTS if v[0] == nom)
        texte(d, u, r + 0.0152, texte_voyant, 0.0034)
    for u, s, nom in D.INTERRUPTEURS_BORD:
        interrupteur(d, u, s)
        texte(d, u, s + 0.0152, nom, 0.0034)
        texte(d, u, s + 0.0102, "MARCHE", 0.0030)
        texte(d, u, s - 0.0110, "ARRÊT", 0.0030)
    for u, s, nom in D.INTERRUPTEURS:
        interrupteur(d, u, s, nom)
    for u, s, nom in D.DISJONCTEURS:
        disjoncteur(d, u, s, nom)
    for u, s, r, nom in D.RHEOSTATS:
        bouton(d, u, s, r)
        texte(d, u, s + 0.0158, nom, 0.0034)
    u, s, r = D.TEST_CARBURANT
    texte(d, u, s + r + 0.004, "TEST", 0.0030)

    # Pupitre : radio à vumètre et fréquence sur rouleaux, sélecteurs d'interphone.
    for u, s, nom in D.INTERRUPTEURS_COTES:
        interrupteur(d, u, s)
        texte(d, u, s + 0.0098, nom, 0.0030)
    for u, s, r, nom in D.BOUTONS:
        bouton(d, u, s, r, nom)
    u, s, r, _ = D.BOUTONS[1]
    for a in np.radians(np.arange(-150, 151, 25)):  # graduations du sélecteur de canal
        d.line([px(u + 1.32 * r * np.sin(a), s + 1.32 * r * np.cos(a)),
                px(u + 1.48 * r * np.sin(a), s + 1.48 * r * np.cos(a))], fill=BLANC,
               width=int(mm(0.0006)))
    u, s, r = D.RADIO_VUMETRE
    disque(d, u, s, r, (12, 12, 12))
    haut, bas = px(u - 0.75 * r, s + 0.60 * r), px(u + 0.75 * r, s - 0.90 * r)
    d.arc([haut, bas], 215, 325, fill=BLANC, width=int(mm(0.0007)))
    d.line([px(u, s - 0.40 * r), px(u - 0.42 * r, s + 0.30 * r)], fill=BLANC, width=int(mm(0.0006)))
    u0, u1, s0, s1 = D.RADIO_FENETRE
    d.rectangle([px(u0, s1), px(u1, s0)], fill=(5, 5, 5), outline=GRIS, width=int(mm(0.0006)))
    texte(d, (u0 + u1) / 2, (s0 + s1) / 2, "118,5", 0.0062)
    for u, s in ((-0.045, 0.0833), (0.045, 0.0162)):
        texte(d, u, s, "INTERPH.", 0.0026)

    # Plaque de température d'huile (11) : textes de board.jpg, noms d'huile du manuel.
    u, s = -0.113, D.S_CAPOT + 0.021
    d.rectangle([px(u - 0.046, s + 0.0115), px(u + 0.046, s - 0.0115)], outline=BLANC,
                width=int(mm(0.0007)))
    for k, ligne in enumerate(("TEMPÉRATURE D'HUILE", "DE 20 °C À 80 °C POUR HUILE AIR 3512",
                               "DE 0 °C À 35 °C POUR HUILE AIR 3515 A")):
        texte(d, u, s + 0.0065 - 0.0065 * k, ligne, 0.0036)
    # plaque_vne(img)  # plaque retirée de la planche, voir construire()
    u, s, c = D.VITRE_UV_DESSIN
    d.rectangle([px(u - c, s + c), px(u + c, s - c)], fill=(13, 9, 20))

    img = img.resize((D.LARGEUR, D.HAUTEUR), Image.LANCZOS).convert("RGBA")
    # Thermomètre sur la verrière, commenté dans construire().
    # motif = I.face_cadran(D.metres_en_px(D.THERMOMETRE["face"]), "air")
    # x, y = D.pixel(*D.THERMOMETRE["dessin"])
    # img.alpha_composite(motif, (int(round(x - motif.width / 2)), int(round(y - motif.height / 2))))

    # Faces des cadrans dessinés (les autres reçoivent un instrument FlightGear).
    for nom, u, s, _, r_face, _ in D.CADRANS:
        if r_face <= 0.0:
            continue
        motif = I.face_cadran(D.metres_en_px(r_face), nom)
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

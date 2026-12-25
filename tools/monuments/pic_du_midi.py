#!/usr/bin/env python3
"""
Nom du fichier : pic_du_midi.py
Description : Observatoire du Pic du Midi, construit volume par volume.
Auteur : O. Booklage
Date : Décembre 2026
Licence : GPL v2

Le rocher vient du LiDAR HD, avec la photo aérienne. Les bâtiments, les coupoles et
l'antenne sont des volumes simples. Leurs positions et leurs altitudes ont été
mesurées sur le LiDAR et la BD TOPO, les façades sont peintes d'après des photos.

Données : IGN Géoplateforme (LiDAR HD, BD ORTHO, BD TOPO), Licence Ouverte Etalab 2.0.

Usage : tools/.venv/bin/python tools/monuments/pic_du_midi.py
Sortie : assets/models/monuments/pic-du-midi/observatoire.{glb,jpg}
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

RACINE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RACINE / "tools"))
from lidar.carte import EPAISSEUR_SOL, M_PAR_DEG_LAT, fondu_des_bords, sol_de_la_carte
from lidar.gltf import ecrire_glb
from lidar.services import COUCHE_MNH, COUCHE_MNT, telecharger_ortho, telecharger_relief

LON, LAT = 0.14184, 42.93667
DEMI_X, DEMI_Y = 160, 130        # demi-emprise est-ouest et nord-sud (m)
PAS = 2                          # maille du rocher (m)
MARGE = 20.0                     # raccord au relief de la carte (m)
DECALAGE = -0.5                  # carte moins LiDAR, médiane sous les bâtiments (m)
SORTIE = RACINE / "assets" / "models" / "monuments" / "pic-du-midi"

# --- Texture : la photo du rocher en haut, puis une bande par matière ----------
LARGEUR = 2048
H_PHOTO = LARGEUR * DEMI_Y // DEMI_X
PX_M = 32                        # pixels par mètre le long d'un mur
PERIODE = LARGEUR / PX_M         # longueur de mur couverte par une bande (m)
ETAGE = 3.0
H_BANDE = 96                     # un étage
MATIERES = ["pierre", "pierre_nue", "blanc", "blanc_nu", "beton", "bardage",
            "coupole", "inox", "dalle", "zinc", "vitre", "sombre", "verriere"]
H_IMAGE = H_PHOTO + H_BANDE * len(MATIERES)

BLANC, PIERRE, BETON = (226, 227, 224), (138, 134, 127), (164, 161, 154)
FENETRE = (52, 62, 74)


def grain(rng, base, force, taille=1):
    """Bande unie avec un grain, raccordée à elle-même en largeur."""
    g = rng.normal(0, force, (H_BANDE // taille + 1, LARGEUR // taille))
    g = g.repeat(taille, 0).repeat(taille, 1)[:H_BANDE]
    return Image.fromarray(np.clip(np.array(base) + g[..., None], 0, 255).astype(np.uint8))


def moellons(rng):
    """Mur de pierre : rangs irréguliers, joints clairs."""
    im = Image.new("RGB", (LARGEUR, H_BANDE), (160, 153, 142))
    d = ImageDraw.Draw(im)
    y = 0
    while y < H_BANDE:
        h = int(rng.integers(6, 11))
        x = 0
        while x < LARGEUR:
            w = int(rng.integers(9, 24))
            t = rng.normal(0, 9)
            d.rectangle((x, y, x + w - 2, y + h - 2),
                        fill=tuple(int(c + t) for c in PIERRE))
            x += w
        y += h
    return im


def percer(im, pas, l, h, cadre):
    """Une fenêtre tous les pas mètres, de l x h mètres, à deux vantaux."""
    d = ImageDraw.Draw(im)
    for k in range(int(PERIODE / pas)):
        x = int((k + 0.5) * pas * PX_M)
        a, b = x - int(l * PX_M / 2), x + int(l * PX_M / 2)
        haut = int(0.55 * PX_M)
        bas = haut + int(h * PX_M)
        d.rectangle((a - 3, haut - 3, b + 3, bas + 3), fill=cadre)
        d.rectangle((a, haut, b, bas), fill=FENETRE)
        d.line((x, haut, x, bas), fill=cadre, width=2)
    return im


def bande(nom, rng):
    """Peint une matière sur un étage de haut."""
    if nom == "pierre":
        return percer(moellons(rng), 4.0, 1.5, 1.3, BLANC)
    if nom == "pierre_nue":
        return moellons(rng)
    if nom == "blanc":
        return percer(grain(rng, BLANC, 3, 4), 4.0, 1.4, 1.1, (190, 194, 198))
    if nom == "beton":
        im = grain(rng, BETON, 5, 6)
        ImageDraw.Draw(im).line((0, H_BANDE - 2, LARGEUR, H_BANDE - 2), fill=(134, 130, 122), width=2)
        return im
    if nom == "bardage":
        # Bâtiment de 1962 : panneaux gris-bleu clair et fenêtres groupées.
        im = percer(grain(rng, (188, 199, 210), 3, 4), 4.0, 2.4, 0.9, (232, 234, 236))
        d = ImageDraw.Draw(im)
        for x in range(0, LARGEUR, 2 * PX_M):
            d.line((x, 0, x, H_BANDE), fill=(166, 177, 190), width=2)
        return im
    if nom == "coupole":
        # Les fuseaux de tôle : 16 joints par tour, la bande faisant un tour.
        im = grain(rng, (236, 237, 236), 2, 4)
        d = ImageDraw.Draw(im)
        for x in range(0, LARGEUR, LARGEUR // 16):
            d.line((x, 0, x, H_BANDE), fill=(206, 209, 211), width=5)
        return im
    if nom == "vitre":
        im = Image.new("RGB", (LARGEUR, H_BANDE), (226, 227, 224))
        d = ImageDraw.Draw(im)
        for x in range(0, LARGEUR, 2 * PX_M):
            d.rectangle((x + 4, 22, x + 2 * PX_M - 4, 66), fill=(58, 76, 96))
        return im
    if nom == "dalle":
        im = grain(rng, (178, 175, 168), 4, 4)
        d = ImageDraw.Draw(im)
        for x in range(0, LARGEUR, 2 * PX_M):
            d.line((x, 0, x, H_BANDE), fill=(160, 157, 150), width=2)
        d.line((0, 0, LARGEUR, 0), fill=(160, 157, 150), width=2)
        return im
    unies = {"blanc_nu": (BLANC, 3), "inox": ((168, 172, 176), 6), "zinc": ((128, 144, 158), 5),
             "sombre": ((72, 72, 74), 4), "verriere": ((74, 96, 122), 5)}
    base, force = unies[nom]
    return grain(rng, base, force, 4)


def v_bande(nom, t):
    """Coordonnée V d'une bande : t vaut 0 en haut de l'étage, 1 en bas. Deux pixels
       de garde évitent de baver sur la voisine."""
    y = H_PHOTO + MATIERES.index(nom) * H_BANDE
    return (y + 2 + t * (H_BANDE - 4)) / (H_IMAGE - 1)


# --- Géométrie : x vers l'est, y vers le nord, altitudes du LiDAR --------------
class Modele:
    def __init__(self, sol):
        self.p, self.n, self.t, self.i = [], [], [], []
        self.sol = sol

    def face(self, points, normales, uvs, triangles):
        k = len(self.p)
        self.p += [(x, z, -y) for x, y, z in points]
        self.n += [(x, z, -y) for x, y, z in normales]
        self.t += uvs
        self.i += [k + j for j in triangles]

    def pied(self, contour):
        """Altitude sous le point le plus bas du rocher le long d'un contour."""
        return min(self.sol(x, y) for x, y in contour) - 3.0

    def mur(self, a, b, bas, haut, matieres, u=0.0):
        """Mur vertical découpé en étages depuis le haut. La dernière matière de la
           liste se répète jusqu'en bas."""
        long = math.dist(a, b)
        n = ((b[1] - a[1]) / long, (a[0] - b[0]) / long, 0.0)
        etage = 0
        z = haut
        while z > bas + 1e-3:
            z2 = max(z - ETAGE, bas)
            m = matieres[min(etage, len(matieres) - 1)]
            v1, v2 = v_bande(m, 0.0), v_bande(m, (z - z2) / ETAGE)
            u1, u2 = u / PERIODE, (u + long) / PERIODE
            self.face([(*a, z), (*b, z), (*b, z2), (*a, z2)], [n] * 4,
                      [(u1, v1), (u2, v1), (u2, v2), (u1, v2)], [0, 1, 2, 0, 2, 3])
            z, etage = z2, etage + 1

    def dalle(self, contour, z, matiere):
        """Toit plat, découpé en bandes de 3 m pour ne pas étirer la texture."""
        ys = [c[1] for c in contour]
        for k in range(math.floor(min(ys) / ETAGE), math.ceil(max(ys) / ETAGE)):
            y0, y1 = k * ETAGE, (k + 1) * ETAGE
            for tri in triangles(contour):
                bout = couper(couper(tri, y0, 1), y1, -1)
                if len(bout) >= 3:
                    self.face([(x, y, z) for x, y in bout], [(0, 0, 1)] * len(bout),
                              [(x / PERIODE, v_bande(matiere, (y1 - y) / ETAGE)) for x, y in bout],
                              [j for q in range(1, len(bout) - 1) for j in (0, q, q + 1)])

    def bloc(self, contour, haut, murs, toit="blanc_nu", bas=None, garde=0.0):
        """Volume droit. garde : hauteur du parapet au-dessus du toit."""
        bas = self.pied(contour) if bas is None else bas
        if aire(contour) < 0:
            contour = contour[::-1]
        u = 0.0
        for a, b in zip(contour, contour[1:] + contour[:1]):
            self.mur(a, b, bas, haut, murs, u)
            if garde:
                self.mur(a, b, haut, haut + garde, ["blanc_nu"], u)
            u += math.dist(a, b)
        self.dalle(contour, haut, toit)

    def tour(self, x, y, bas, haut, r, matieres, r_haut=None, cotes=32, tours=None):
        """Cylindre ou tronc de cône. tours : la bande fait ce nombre de tours."""
        r_haut = r if r_haut is None else r_haut
        per = tours if tours else 2 * math.pi * r / PERIODE
        pente = (r - r_haut) / max(haut - bas, 1e-6)
        z, etage = haut, 0
        while z > bas + 1e-3:
            z2 = max(z - ETAGE, bas)
            m = matieres[min(etage, len(matieres) - 1)]
            for k in range(cotes):
                pts, nor, uv = [], [], []
                for q, h in ((k, z), (k + 1, z), (k + 1, z2), (k, z2)):
                    c, s = math.cos(2 * math.pi * q / cotes), math.sin(2 * math.pi * q / cotes)
                    rr = r_haut + (haut - h) * pente
                    pts.append((x + rr * c, y + rr * s, h))
                    nor.append((c, s, pente))
                    uv.append((q / cotes * per, v_bande(m, (z - h) / ETAGE)))
                self.face(pts, nor, uv, [0, 1, 2, 0, 2, 3])
            z, etage = z2, etage + 1

    def disque(self, x, y, z, r, matiere, cotes=32):
        self.dalle([(x + r * math.cos(2 * math.pi * k / cotes),
                     y + r * math.sin(2 * math.pi * k / cotes)) for k in range(cotes)], z, matiere)

    def coupole(self, x, y, naissance, sommet, r, cotes=32, rangs=8):
        """Calotte de rayon r à la naissance, de la hauteur mesurée."""
        h = sommet - naissance
        for j in range(rangs):
            for k in range(cotes):
                pts, nor, uv = [], [], []
                for q, w in ((k, j + 1), (k + 1, j + 1), (k + 1, j), (k, j)):
                    a, b = 2 * math.pi * q / cotes, 0.5 * math.pi * w / rangs
                    c = (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))
                    pts.append((x + r * c[0], y + r * c[1], naissance + h * c[2]))
                    nor.append((c[0] * h, c[1] * h, c[2] * r))
                    uv.append((q / cotes, v_bande("coupole", 1.0 - w / rangs)))
                self.face(pts, nor, uv, [0, 1, 2, 0, 2, 3])

    def cimier(self, x, y, naissance, sommet, r, cap):
        """Trappe de la coupole : un arceau en relief, tourné vers le cap (degrés)."""
        h, a = sommet - naissance, math.radians(90 - cap)
        d, t = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        demi, rangs = 0.22 * r, 8
        for j in range(rangs):
            q = []
            for w in (j, j + 1):
                b = math.radians(8 + 92 * w / rangs)
                for cote in (-demi, demi):
                    q.append((x + 1.05 * r * math.cos(b) * d[0] + cote * t[0],
                              y + 1.05 * r * math.cos(b) * d[1] + cote * t[1],
                              naissance + 1.05 * h * math.sin(b)))
            b = math.radians(8 + 92 * (j + 0.5) / rangs)
            n = (math.cos(b) * d[0], math.cos(b) * d[1], math.sin(b))
            u = v_bande("inox", 0.5)
            self.face([q[0], q[1], q[3], q[2]], [n] * 4, [(0, u), (0.05, u), (0.05, u), (0, u)],
                      [0, 1, 2, 0, 2, 3])


def aire(c):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(c, c[1:] + c[:1]))


def couper(poly, y, sens):
    """Garde la part d'un polygone convexe au-dessus (sens 1) ou au-dessous de y."""
    sortie = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da, db = sens * (a[1] - y), sens * (b[1] - y)
        if da >= 0:
            sortie.append(a)
        if da * db < 0:
            k = da / (da - db)
            sortie.append((a[0] + k * (b[0] - a[0]), a[1] + k * (b[1] - a[1])))
    return sortie


def triangles(contour):
    """Découpe un contour simple en triangles, une oreille après l'autre."""
    pts = list(contour) if aire(contour) > 0 else list(contour)[::-1]
    sortie = []
    while len(pts) > 3:
        for k in range(len(pts)):
            tri = [pts[k - 1], pts[k], pts[(k + 1) % len(pts)]]
            if aire(tri) <= 1e-9:
                continue
            reste = [p for p in pts if p not in tri]
            if not any(all(aire([a, b, p]) >= 0 for a, b in zip(tri, tri[1:] + tri[:1]))
                       for p in reste):
                sortie.append(tri)
                del pts[k]
                break
        else:
            raise RuntimeError("contour croisé ou plat")
    return sortie + [pts]


def batir(m):
    """Les volumes du site, du nord-ouest au sud-est."""
    # Télescope Bernard Lyot : tour ronde, balcon et grande coupole.
    m.tour(-97.4, 73.0, m.pied([(-104, 73), (-91, 73), (-97, 66), (-97, 80)]), 2876.5, 7.2,
           ["beton"])
    m.tour(-97.4, 73.0, 2876.0, 2877.6, 8.5, ["blanc_nu"])
    m.disque(-97.4, 73.0, 2877.6, 8.5, "blanc_nu")
    m.coupole(-97.4, 73.0, 2877.6, 2886.0, 8.0)
    m.cimier(-97.4, 73.0, 2877.6, 2886.0, 8.0, 140)
    m.bloc([(-90.5, 71.8), (-75.8, 64.7), (-74.3, 67.2), (-89.2, 74.3)], 2864.8, ["blanc_nu"],
           bas=2861.8)

    # Cabanes et abris autour de l'antenne.
    for contour, haut, toit in (
            ([(-55.3, 87.7), (-60.9, 87.7), (-60.8, 81.6), (-55.4, 81.7)], 2865.6, "blanc_nu"),
            ([(-72.0, 81.6), (-76.9, 78.4), (-74.5, 74.9), (-69.5, 78.0)], 2865.4, "dalle"),
            ([(-68.9, 74.4), (-74.0, 70.1), (-69.4, 65.9), (-64.9, 70.5)], 2868.6, "sombre"),
            ([(-63.6, 85.3), (-69.8, 83.2), (-68.2, 78.7), (-62.0, 80.9)], 2866.4, "blanc_nu"),
            ([(-35.5, 79.3), (-40.2, 75.6), (-34.5, 68.1), (-29.4, 71.6)], 2865.6, "blanc_nu")):
        m.bloc(contour, haut, ["blanc_nu", "beton"], toit)

    # Antenne de télévision : trois tronçons, deux ressauts et une échelle.
    x, y = -60.8, 68.7
    m.tour(x, y, 2862.0, 2867.0, 3.2, ["beton"], cotes=8)
    m.disque(x, y, 2867.0, 3.2, "dalle", 8)
    m.tour(x, y, 2866.0, 2908.0, 1.75, ["blanc_nu"], r_haut=1.6, cotes=8)
    m.tour(x, y, 2907.0, 2908.6, 2.3, ["sombre"], cotes=8)
    m.disque(x, y, 2908.6, 2.3, "sombre", 8)
    m.tour(x, y, 2908.0, 2945.0, 1.15, ["blanc_nu"], r_haut=1.0, cotes=12)
    m.tour(x, y, 2944.0, 2945.6, 1.0, ["inox"], r_haut=1.7, cotes=12)
    m.disque(x, y, 2945.6, 1.7, "inox", 12)
    m.tour(x, y, 2945.0, 2963.2, 0.6, ["blanc_nu"], r_haut=0.45, cotes=8)
    m.disque(x, y, 2963.2, 0.45, "blanc_nu", 8)
    m.bloc([(x - 2.7, y - 0.5), (x - 1.6, y - 0.5), (x - 1.6, y + 0.5), (x - 2.7, y + 0.5)],
           2909.5, ["sombre"], "sombre", bas=2866.0)

    # Bâtiment interministériel : socle, étages en bardage, cône et tourelle vitrée.
    m.bloc([(-38.7, 67.2), (-34.0, 67.2), (-33.6, 60.3), (-35.0, 56.0), (-33.5, 51.6),
            (-32.4, 46.3), (-33.5, 41.7), (-36.1, 38.5), (-41.6, 30.5), (-47.2, 32.0),
            (-59.2, 34.0), (-59.7, 39.3), (-56.5, 66.9)], 2865.2, ["beton"], "dalle", garde=0.9)
    m.bloc([(-55.0, 40.4), (-39.4, 40.4), (-39.4, 66.2), (-55.0, 66.2)], 2868.0, ["beton"],
           bas=2862.0)
    m.bloc([(-56.1, 39.5), (-38.3, 39.5), (-38.5, 67.2), (-56.1, 66.7)], 2876.5,
           ["bardage", "bardage", "beton"], "dalle", bas=2867.6, garde=0.5)
    m.tour(-47.0, 48.6, 2876.0, 2878.6, 5.6, ["bardage"])
    m.tour(-47.0, 48.6, 2878.6, 2884.4, 5.9, ["zinc"], r_haut=0.1, tours=1)
    m.bloc([(-51.0, 57.0), (-43.0, 57.0), (-41.4, 58.4), (-41.4, 61.0), (-43.0, 62.4),
            (-43.0, 65.0), (-51.0, 65.0), (-51.0, 62.4), (-52.6, 61.0), (-52.6, 58.4)],
           2882.8, ["vitre", "blanc"], "dalle", bas=2876.0, garde=0.5)

    # Aile ouest : terrasse des coupoles et galerie nord.
    m.bloc([(-34.1, 9.8), (-33.3, -3.5), (-28.6, -17.1), (-10.0, -19.8), (-7.6, -11.0),
            (-3.2, -2.5), (-1.5, 1.7), (-23.8, 10.4), (-28.7, 12.2)], 2862.2,
           ["blanc", "pierre", "pierre", "pierre_nue"], "dalle", garde=0.9)
    m.bloc([(-31.0, 15.0), (-28.7, 12.2), (-23.8, 10.4), (-1.5, 1.7), (0.0, 9.5), (-30.0, 20.0)],
           2859.8, ["blanc", "pierre", "pierre_nue"])
    m.tour(-20.0, -1.0, 2861.5, 2865.2, 5.6, ["blanc_nu"])
    m.disque(-20.0, -1.0, 2865.2, 5.6, "dalle")
    m.coupole(-20.0, -1.0, 2865.2, 2870.5, 5.0)
    m.cimier(-20.0, -1.0, 2865.2, 2870.5, 5.0, 190)
    for x, y, r, naissance, sommet in ((-7.6, 1.0, 2.8, 2866.2, 2869.0),
                                       (-13.0, -11.8, 2.9, 2865.3, 2868.2),
                                       (-26.6, 13.4, 3.0, 2861.8, 2864.7)):
        m.tour(x, y, 2859.0, naissance, r, ["blanc_nu"])
        m.coupole(x, y, naissance, sommet, r)

    # Gare du téléphérique, ouverte au sud-ouest.
    gare = [(-33.3, -3.5), (-36.1, -1.2), (-43.0, -7.1), (-44.4, -12.8), (-34.3, -22.5),
            (-28.6, -17.1)]
    m.bloc(gare, 2865.4, ["blanc", "blanc_nu", "beton"])
    a, b = (-43.6, -13.9), (-37.4, -19.9)
    m.mur((a[0] - 0.3, a[1] - 0.3), (b[0] - 0.3, b[1] - 0.3), 2856.0, 2862.6, ["sombre"])

    # Grande terrasse et sa façade sud, trois étages de pierre sous un bandeau blanc.
    m.bloc([(0.0, 9.5), (-3.2, -2.5), (-8.0, -14.0), (-4.2, -22.1), (12.5, -27.0),
            (20.0, -35.0), (40.0, -43.2), (59.0, -50.0), (62.0, -36.0), (73.7, -34.0),
            (73.7, -18.6), (59.5, -13.9), (46.1, -9.6), (25.0, -0.2)], 2856.1,
           ["blanc", "pierre", "pierre", "pierre", "pierre_nue"], "dalle", garde=0.9)
    m.bloc([(-4.2, -22.1), (6.0, -32.7), (11.5, -27.8), (13.4, -24.9), (-2.5, -18.1)], 2859.0,
           ["blanc", "pierre", "beton"])
    m.bloc([(-4.6, -23.0), (-3.6, -31.0), (7.5, -38.0), (14.0, -30.5), (12.0, -26.0)], 2853.7,
           ["verriere", "beton"], "dalle", garde=0.9)
    m.tour(19.4, -32.0, 2855.0, 2856.9, 1.9, ["inox"])
    m.coupole(19.4, -32.0, 2856.9, 2858.5, 1.9, cotes=20, rangs=5)
    voute(m)

    # Bâtiments de l'est : musée, tour et coupole de l'angle.
    m.bloc([(27.0, -17.3), (40.3, -22.7), (46.1, -13.6), (30.8, -7.7)], 2861.7,
           ["pierre", "pierre"], "sombre", bas=2855.0)
    m.bloc([(40.3, -22.7), (39.5, -28.3), (45.3, -32.7), (67.1, -33.1), (71.7, -32.1),
            (73.0, -19.0), (59.5, -14.4), (46.1, -13.6)], 2860.8, ["blanc", "pierre"],
           bas=2853.0, garde=0.5)
    m.bloc([(46.5, -32.5), (58.5, -32.8), (58.5, -25.5), (46.5, -25.2)], 2862.0, ["blanc"],
           bas=2860.0)
    m.bloc([(58.5, -33.0), (62.0, -33.0), (62.0, -27.0), (58.5, -27.0)], 2863.6, ["pierre"],
           bas=2855.0, garde=0.4)
    m.tour(41.5, -30.8, 2853.0, 2863.6, 3.4, ["blanc_nu", "pierre_nue"])
    m.disque(41.5, -30.8, 2863.6, 3.9, "blanc_nu")
    m.coupole(41.5, -30.8, 2863.6, 2867.4, 3.2)
    m.cimier(41.5, -30.8, 2863.6, 2867.4, 3.2, 200)
    m.coupole(64.0, -30.2, 2860.8, 2862.2, 1.4, cotes=16, rangs=5)

    # Pointe est : terrasse basse, télescope d'un mètre et rotonde.
    m.bloc([(71.4, -35.0), (71.4, -21.0), (74.8, -20.5), (82.9, -25.0), (88.2, -23.4),
            (91.8, -27.9), (92.1, -36.0)], 2856.0, ["blanc", "pierre", "pierre", "pierre_nue"],
           "dalle", garde=0.9)
    m.tour(79.6, -31.8, 2855.0, 2858.6, 2.5, ["blanc_nu"])
    m.coupole(79.6, -31.8, 2858.6, 2861.0, 2.4, cotes=24)
    m.bloc([(60.0, -38.0), (60.0, -47.2), (63.4, -51.2), (69.9, -49.0), (84.0, -49.4),
            (86.6, -36.0), (71.0, -36.0)], 2853.4,
           ["blanc", "pierre", "pierre", "pierre", "pierre_nue"], "dalle", garde=0.9)
    m.bloc([(76.5, -42.0), (78.5, -38.4), (86.6, -38.0), (86.6, -41.2), (82.5, -46.0)], 2856.7,
           ["blanc", "pierre"], bas=2850.0)
    m.tour(64.4, -46.4, m.pied([(64, -51), (60, -47), (68, -51)]), 2860.6, 4.3,
           ["beton", "beton", "pierre"])
    m.tour(64.4, -46.4, 2859.8, 2860.6, 5.1, ["inox"])
    m.disque(64.4, -46.4, 2860.6, 5.1, "inox")
    m.coupole(64.4, -46.4, 2860.6, 2865.1, 4.3)
    m.cimier(64.4, -46.4, 2860.6, 2865.1, 4.3, 120)
    m.tour(86.3, -46.8, m.pied([(86, -52), (91, -50), (92, -45), (81, -50)]), 2849.6, 5.4,
           ["pierre", "pierre_nue"])
    m.tour(86.3, -46.8, 2849.2, 2852.6, 5.7, ["blanc_nu"])
    m.disque(86.3, -46.8, 2852.6, 5.7, "blanc_nu")
    m.coupole(85.3, -47.6, 2852.6, 2857.0, 3.2, cotes=8, rangs=3)


def voute(m):
    """Salle voûtée de la terrasse : toit cintré blanc, pignons de pierre."""
    a, b = np.array((-8.6, -15.2)), np.array((13.4, -24.9))   # rive sud, d'ouest en est
    t = np.array((5.4, 12.8))                                 # vers la rive nord
    bas, naissance, sommet, rangs = 2855.0, 2858.6, 2861.9, 10
    prof = [(w / rangs, naissance + (sommet - naissance) * math.sin(math.pi * w / rangs))
            for w in range(rangs + 1)]
    nt = t / np.linalg.norm(t)
    long = math.dist(a, b)
    for (w0, z0), (w1, z1) in zip(prof, prof[1:]):
        p0, p1 = a + t * w0, b + t * w0
        q0, q1 = a + t * w1, b + t * w1
        n = np.array((-(z1 - z0) * nt[0], -(z1 - z0) * nt[1], np.linalg.norm(t) / rangs))
        v0, v1 = v_bande("coupole", 0.2), v_bande("coupole", 0.8)
        m.face([(*p0, z0), (*p1, z0), (*q1, z1), (*q0, z1)], [tuple(n)] * 4,
               [(0, v0), (long / 32, v0), (long / 32, v1), (0, v1)], [0, 1, 2, 0, 2, 3])
        for bout, d in ((a, -1), (b, 1)):
            n = tuple(np.array((b - a) / long) * d) + (0.0,)
            r0, r1 = bout + t * w0, bout + t * w1
            u0, u1 = w0 * 14 / PERIODE, w1 * 14 / PERIODE
            for h0, h1, c0, c1 in ((bas, bas, naissance, naissance), (naissance, naissance, z0, z1)):
                haut = max(c0, c1)
                m.face([(*r0, h0), (*r1, h1), (*r1, c1), (*r0, c0)], [n] * 4,
                       [(u0, v_bande("pierre_nue", min(1, (haut - h0) / 4))),
                        (u1, v_bande("pierre_nue", min(1, (haut - h1) / 4))),
                        (u1, v_bande("pierre_nue", min(1, (haut - c1) / 4))),
                        (u0, v_bande("pierre_nue", min(1, (haut - c0) / 4)))], [0, 1, 2, 0, 2, 3])
    m.mur(tuple(a), tuple(b), bas, naissance, ["blanc"])
    m.mur(tuple(b + t), tuple(a + t), bas, naissance, ["blanc"])


def effacer_bati(photo, hauteur):
    """Remplace les toits de la photo par du rocher pris au sud-est du sommet. Sans
       cela, leur bord blanc dépasse au pied des murs."""
    px = photo.width / (2 * DEMI_X)
    masque = np.asarray(Image.fromarray(((hauteur > 1.5) * 255).astype(np.uint8)).resize(photo.size))
    masque = ndimage.binary_dilation(masque > 0, iterations=int(2 * px))
    part = ndimage.gaussian_filter(masque.astype(np.float32), px)[..., None]
    image = np.asarray(photo).astype(np.float32)
    j, i = int((DEMI_Y + 62) * px), int((DEMI_X + 22) * px)
    roche = image[j:j + int(38 * px), i:i + int(55 * px)]
    # Le motif est retourné d'une copie à l'autre, pour se raccorder.
    roche = np.concatenate([roche, roche[::-1]])
    roche = np.concatenate([roche, roche[:, ::-1]], axis=1)
    fond = np.tile(roche, (photo.height // roche.shape[0] + 1, photo.width // roche.shape[1] + 1, 1))
    fond = fond[:photo.height, :photo.width]
    return Image.fromarray((part * fond + (1 - part) * image).astype(np.uint8))


def rocher():
    """Sol nu du LiDAR recalé sur la carte, fondu avec elle sur les bords."""
    nx, ny = 2 * DEMI_X // PAS + 1, 2 * DEMI_Y // PAS + 1
    dlat = 1.0 / M_PAR_DEG_LAT
    dlon = dlat / math.cos(math.radians(LAT))
    dx, dy = DEMI_X + PAS / 2, DEMI_Y + PAS / 2
    boite = (LAT - dy * dlat, LON - dx * dlon, LAT + dy * dlat, LON + dx * dlon)
    mnt = telecharger_relief(COUCHE_MNT, boite, nx, ny)
    mnh = telecharger_relief(COUCHE_MNH, boite, nx, ny)
    if mnt.min() < 0:
        raise RuntimeError("le LiDAR HD ne couvre pas toute l'emprise")
    x, y = np.meshgrid(-DEMI_X + np.arange(nx) * PAS, DEMI_Y - np.arange(ny) * PAS)
    carte = sol_de_la_carte("bigorre", LON + x * dlon, LAT + y * dlat)
    poids = fondu_des_bords(nx, ny, PAS, MARGE)
    z = poids * np.maximum(mnt + DECALAGE, carte + EPAISSEUR_SOL) + (1 - poids) * carte
    photo = telecharger_ortho((LAT - DEMI_Y * dlat, LON - DEMI_X * dlon,
                               LAT + DEMI_Y * dlat, LON + DEMI_X * dlon), LARGEUR, H_PHOTO)
    return x, y, z, effacer_bati(photo, mnh)


def main():
    x, y, z, photo = rocher()
    ny, nx = z.shape

    def sol(px, py):
        """Altitude LiDAR du rocher, le modèle étant décalé d'un bloc à la fin."""
        i = min(max(int(round((px + DEMI_X) / PAS)), 0), nx - 1)
        j = min(max(int(round((DEMI_Y - py) / PAS)), 0), ny - 1)
        return float(z[j, i]) - DECALAGE

    m = Modele(sol)
    batir(m)
    p = np.array(m.p, np.float64)
    p[:, 1] += DECALAGE
    n = np.array(m.n, np.float64)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    t, i = np.array(m.t), np.array(m.i)

    gy, gx = np.gradient(z, PAS)
    ns = np.stack([-gx, np.ones_like(z), -gy], -1).reshape(-1, 3)
    ns /= np.linalg.norm(ns, axis=1, keepdims=True)
    ps = np.stack([x, z, -y], -1).reshape(-1, 3)
    ts = np.stack([(x + DEMI_X) / (2 * DEMI_X),
                   (DEMI_Y - y) / (2 * DEMI_Y) * (H_PHOTO - 1) / (H_IMAGE - 1)], -1).reshape(-1, 2)
    k = (np.arange(ny - 1)[:, None] * nx + np.arange(nx - 1)[None]).ravel()
    quads = np.stack([k, k + nx, k + 1, k + 1, k + nx, k + nx + 1], -1).ravel()

    image = Image.new("RGB", (LARGEUR, H_IMAGE))
    image.paste(photo, (0, 0))
    rng = np.random.default_rng(2877)
    for rang, nom in enumerate(MATIERES):
        image.paste(bande(nom, rng), (0, H_PHOTO + rang * H_BANDE))

    SORTIE.mkdir(parents=True, exist_ok=True)
    image.save(SORTIE / "observatoire.jpg", quality=90)
    positions = np.concatenate([ps, p])
    ecrire_glb(SORTIE / "observatoire.glb", positions, np.concatenate([ns, n]),
               np.concatenate([ts, t]), np.concatenate([quads, i + len(ps)]),
               "observatoire.jpg", "observatoire")
    # Le moteur centre le modèle sur son emprise : rien ne doit en dépasser.
    assert abs(positions[:, 0]).max() <= DEMI_X and abs(positions[:, 2]).max() <= DEMI_Y
    print(f"rocher {len(quads) // 3} triangles, bâtiments {len(i) // 3}, "
          f"image {LARGEUR}x{H_IMAGE}")
    print(f"altitudes {positions[:, 1].min():.1f} à {positions[:, 1].max():.1f} m")
    print("ligne de assets/terrain/bigorre/monuments.txt :")
    print(f"{LON} {LAT} {positions[:, 1].min():.1f} 0 1 1 200 "
          "pic-du-midi/observatoire.glb Observatoire du Pic du Midi")


if __name__ == "__main__":
    main()

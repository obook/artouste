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
Sortie : assets/models/monuments/pic-du-midi/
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
MATERIAUX = Path(__file__).resolve().parent / "materiaux"

# --- Texture : la photo du rocher en haut, puis une bande par matière ----------
LARGEUR = 2048
H_PHOTO = LARGEUR * DEMI_Y // DEMI_X
PX_M = 64                        # pixels par mètre le long d'un mur
PERIODE = LARGEUR / PX_M         # longueur de mur couverte par une bande (m)
ETAGE = 3.0
H_BANDE = 192                    # un étage
MATIERES = ["pierre", "pierre_nue", "blanc", "blanc_nu", "beton", "bardage", "coupole",
            "inox", "dalle", "ombre", "toit", "zinc", "vitre", "sombre", "mat"]
H_IMAGE = H_PHOTO + H_BANDE * len(MATIERES)

BLANC = (226, 227, 224)
# Vitre allumée la nuit : monument.frag la reconnaît à ce bleu franc.
ALLUMEE = (26, 36, 78)


def grain(rng, base, force, taille=4):
    """Bande unie avec un grain, raccordée à elle-même en largeur."""
    g = rng.normal(0, force, (H_BANDE // taille + 1, LARGEUR // taille))
    g = g.repeat(taille, 0).repeat(taille, 1)[:H_BANDE]
    return Image.fromarray(np.clip(np.array(base) + g[..., None], 0, 255).astype(np.uint8))


def materiau(rng, nom, cote, teinte, saturation, contraste):
    """Bande carrelée avec une photo de matériau, ramenée à la teinte voulue. Un voile
       clair et sombre, plus large que le carreau, casse la répétition."""
    carreau = Image.open(MATERIAUX / f"{nom}.jpg").resize((cote, cote), Image.LANCZOS)
    a = np.asarray(carreau).astype(np.float32)
    gris = a.mean(axis=2, keepdims=True)
    a = gris + (a - gris) * saturation
    a = (a - a.mean(axis=(0, 1))) * contraste + np.array(teinte)
    a = np.tile(a, (H_BANDE // cote + 1, LARGEUR // cote, 1))[:H_BANDE]
    voile = ndimage.gaussian_filter(rng.normal(0, 1, (H_BANDE, LARGEUR)), (30, 60),
                                    mode=("nearest", "wrap"))
    a *= 1 + 0.07 * voile[..., None] / voile.std()
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def fenetre(d, rng, x, haut, l, h, cadre, allumees):
    """Une fenêtre à deux vantaux, avec l'ombre du linteau et un appui clair."""
    a, b, bas = x - l // 2, x + l // 2, haut + h
    tirage = rng.random()
    verre = (46, 56, 68)
    if tirage < allumees:
        verre = ALLUMEE
    elif tirage > 0.88:
        verre = (150, 156, 160)      # rideau tiré
    d.rectangle((a - 5, haut - 5, b + 5, bas + 5), fill=cadre)
    d.rectangle((a, haut, b, bas), fill=verre)
    d.rectangle((a, haut, b, haut + 6), fill=tuple(c * 6 // 10 for c in verre))
    d.line((x, haut, x, bas), fill=cadre, width=5)
    d.rectangle((a - 8, bas + 5, b + 8, bas + 9), fill=(196, 194, 188))


def percer(im, rng, pas, l, h, cadre, absentes=0.0, allumees=0.0):
    """Une fenêtre tous les pas mètres environ, de l x h mètres."""
    d = ImageDraw.Draw(im)
    for k in range(int(PERIODE / pas)):
        if rng.random() >= absentes:
            x = (k + 0.5) * pas + rng.uniform(-0.25, 0.25)
            fenetre(d, rng, int(x * PX_M), int(0.6 * PX_M), int(l * PX_M), int(h * PX_M), cadre,
                    allumees)
    return im


def lignes(im, pas, couleur, epaisseur, bas=False):
    """Joints verticaux tous les pas mètres, et un joint horizontal en bas d'étage."""
    d = ImageDraw.Draw(im)
    for k in range(int(PERIODE / pas)):
        d.line((k * pas * PX_M, 0, k * pas * PX_M, H_BANDE), fill=couleur, width=epaisseur)
    if bas:
        d.rectangle((0, H_BANDE - 10, LARGEUR, H_BANDE), fill=couleur)
    return im


def bande(nom, rng):
    """Peint une matière sur un étage de haut."""
    if nom in ("pierre", "pierre_nue"):
        im = materiau(rng, "schiste", 128, (126, 122, 114), 0.45, 0.85)
        if nom == "pierre":
            # Le nez de dalle en béton, visible à chaque étage.
            ImageDraw.Draw(im).rectangle((0, H_BANDE - 14, LARGEUR, H_BANDE), fill=(158, 154, 146))
            percer(im, rng, 3.2, 1.35, 1.25, (222, 223, 220), 0.12, 0.04)
        return im
    if nom in ("blanc", "blanc_nu"):
        im = lignes(grain(rng, BLANC, 2), 1, (212, 214, 213), 2)
        return percer(im, rng, 3.2, 1.3, 1.1, (184, 189, 193), 0.1, 0.1) if nom == "blanc" else im
    if nom == "beton":
        # Béton brut : taches et coulures, joint de coffrage à chaque étage.
        a = np.asarray(materiau(rng, "sol", 256, (158, 154, 146), 0.25, 0.4)).astype(np.float32)
        coulures = ndimage.gaussian_filter1d(rng.normal(0, 1, LARGEUR), 5, mode="wrap")
        a *= 1 + 0.05 * (coulures / coulures.std())[None, :, None]
        im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
        ImageDraw.Draw(im).line((0, H_BANDE - 3, LARGEUR, H_BANDE - 3), fill=(134, 130, 122), width=3)
        return im
    if nom == "bardage":
        # Bâtiment de 1962 : panneaux gris-bleu et fenêtres groupées.
        im = lignes(grain(rng, (164, 175, 188), 3), 2, (140, 151, 165), 4)
        return percer(im, rng, 4, 2.5, 0.95, (214, 218, 221), 0.0, 0.4)
    if nom == "coupole":
        # Les fuseaux de tôle : 16 joints par tour, la bande faisant un tour.
        return lignes(grain(rng, (232, 233, 232), 2), 2, (200, 203, 206), 5)
    if nom == "vitre":
        im = Image.new("RGB", (LARGEUR, H_BANDE), (222, 224, 224))
        d = ImageDraw.Draw(im)
        for x in range(0, LARGEUR, PX_M):
            d.rectangle((x + 4, 22, x + PX_M - 4, 150), fill=(62, 84, 108))
            d.rectangle((x + 4, 22, x + PX_M - 4, 40), fill=(38, 52, 68))
        return im
    if nom in ("dalle", "ombre"):
        im = lignes(materiau(rng, "sol", 256, (164, 160, 151), 0.35, 0.35), 4, (142, 139, 131), 3)
        if nom == "ombre":
            # Pénombre au pied d'un mur : sombre en haut de la bande, dalle claire en bas.
            f = 0.52 + 0.48 * np.linspace(0, 1, H_BANDE)[:, None, None] ** 0.6
            im = Image.fromarray((np.asarray(im) * f).astype(np.uint8))
        return im
    if nom == "toit":
        return lignes(grain(rng, (218, 219, 216), 3), 2, (198, 200, 198), 3)
    base, force = {"inox": ((168, 172, 176), 5), "zinc": ((142, 156, 168), 4),
                   "sombre": ((66, 67, 70), 4), "mat": ((168, 170, 170), 5)}[nom]
    return grain(rng, base, force)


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

    def barre(self, p, q, epaisseur, matiere="sombre"):
        """Barre fine : deux faces croisées, visibles sous tous les angles."""
        p, q = np.array(p, float), np.array(q, float)
        d = (q - p) / np.linalg.norm(q - p)
        u = np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0))
        u /= np.linalg.norm(u)
        v = v_bande(matiere, 0.5)
        for w in (u, np.cross(d, u)):
            e = w * epaisseur / 2
            n = tuple(np.cross(d, w) + (0, 0, 0.3))
            self.face([tuple(p - e), tuple(q - e), tuple(q + e), tuple(p + e)], [n] * 4,
                      [(0, v), (0.1, v), (0.1, v), (0, v)], [0, 1, 2, 0, 2, 3])

    def garde_corps(self, points, z, matiere="inox", ferme=True):
        """Deux lisses et un poteau tous les 2 m environ."""
        for a, b in zip(points, points[1:] + points[:1] if ferme else points[1:]):
            for h in (0.55, 1.05):
                self.barre((*a, z + h), (*b, z + h), 0.07, matiere)
            n = max(1, round(math.dist(a, b) / 2))
            for k in range(n):
                x, y = (a[i] + (b[i] - a[i]) * k / n for i in (0, 1))
                self.barre((x, y, z), (x, y, z + 1.05), 0.07, matiere)

    def treillis(self, x, y, cote, bas, haut, pas=2.0):
        """Échelle en treillis : quatre montants, traverses et diagonales."""
        c = cote / 2
        coins = [(x - c, y - c), (x + c, y - c), (x + c, y + c), (x - c, y + c)]
        for k in coins:
            self.barre((*k, bas), (*k, haut), 0.16)
        for j in range(int((haut - bas) / pas)):
            z = bas + j * pas
            for a, b in zip(coins, coins[1:] + coins[:1]):
                a, b = (a, b) if j % 2 else (b, a)
                self.barre((*a, z), (*b, z + pas), 0.10)
                self.barre((*a, z + pas), (*b, z + pas), 0.10)

    def ombre(self, contour, z, support, largeur=1.6):
        """Pénombre au sol autour d'un volume, là où son support continue."""
        if aire(contour) < 0:
            contour = contour[::-1]
        n = len(contour)
        ext = []
        for k in range(n):
            a, b, c = contour[k - 1], contour[k], contour[(k + 1) % n]
            n1, n2 = ((q[1] - p[1], p[0] - q[0]) for p, q in ((a, b), (b, c)))
            n1, n2 = (np.array(v) / math.hypot(*v) for v in (n1, n2))
            m = n1 + n2
            ext.append(tuple(np.array(b) + m * largeur / max(0.4, float(m @ n1))))
        for k in range(n):
            a, b, c, d = contour[k], contour[(k + 1) % n], ext[(k + 1) % n], ext[k]
            if not all(dedans(q, support) for q in (c, d, ((c[0] + d[0]) / 2, (c[1] + d[1]) / 2))):
                continue
            u, v0, v1 = math.dist(a, b) / PERIODE, v_bande("ombre", 0), v_bande("ombre", 1)
            self.face([(*q, z + 0.04) for q in (a, b, c, d)], [(0, 0, 1)] * 4,
                      [(0, v0), (u, v0), (u, v1), (0, v1)], [0, 1, 2, 0, 2, 3])

    def bloc(self, contour, haut, murs, toit="toit", bas=None, garde=0.0, support=None):
        """Volume droit. garde : parapet au-dessus du toit, complété d'un garde-corps
           à partir de 0,3 m. support : la terrasse qui reçoit son ombre."""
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
        if garde >= 0.3:
            self.garde_corps(contour, haut + garde - 0.35)
        if support:
            self.ombre(contour, support[1], support[0])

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
        self.dalle(cercle(x, y, r, cotes), z, matiere)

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


def cercle(x, y, r, cotes=32):
    return [(x + r * math.cos(2 * math.pi * k / cotes), y + r * math.sin(2 * math.pi * k / cotes))
            for k in range(cotes)]


def dedans(p, c):
    """Vrai si le point est dans le contour."""
    oui = False
    for a, b in zip(c, c[1:] + c[:1]):
        if (a[1] > p[1]) != (b[1] > p[1]):
            oui ^= p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
    return oui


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


# Terrasses : contour et altitude du sol.
GRANDE = ([(0.0, 9.5), (-3.2, -2.5), (-8.0, -14.0), (-4.2, -22.1), (12.5, -27.0), (20.0, -35.0),
           (40.0, -43.2), (59.0, -50.0), (62.0, -36.0), (73.7, -34.0), (73.7, -18.6),
           (59.5, -13.9), (46.1, -9.6), (25.0, -0.2)], 2856.1)
OUEST = ([(-34.1, 9.8), (-33.3, -3.5), (-28.6, -17.1), (-10.0, -19.8), (-7.6, -11.0),
          (-3.2, -2.5), (-1.5, 1.7), (-23.8, 10.4), (-28.7, 12.2)], 2862.2)
POINTE = ([(71.4, -35.0), (71.4, -21.0), (74.8, -20.5), (82.9, -25.0), (88.2, -23.4),
           (91.8, -27.9), (92.1, -36.0)], 2856.0)
AILE = ([(60.0, -38.0), (60.0, -47.2), (63.4, -51.2), (69.9, -49.0), (84.0, -49.4),
         (86.6, -36.0), (71.0, -36.0)], 2853.4)
SOCLE = ([(-38.7, 67.2), (-34.0, 67.2), (-33.6, 60.3), (-35.0, 56.0), (-33.5, 51.6),
          (-32.4, 46.3), (-33.5, 41.7), (-36.1, 38.5), (-41.6, 30.5), (-47.2, 32.0),
          (-59.2, 34.0), (-59.7, 39.3), (-56.5, 66.9)], 2865.2)
TOUR_TV = ([(-56.1, 39.5), (-38.3, 39.5), (-38.5, 67.2), (-56.1, 66.7)], 2876.5)


def batir(m):
    """Les volumes du site, du nord-ouest au sud-est."""
    # Télescope Bernard Lyot : tour ronde, balcon et grande coupole.
    x, y = -97.4, 73.0
    m.tour(x, y, m.pied([(-104, 73), (-91, 73), (-97, 66), (-97, 80)]), 2875.8, 7.2, ["beton"])
    m.tour(x, y, 2875.6, 2876.2, 8.7, ["beton"])
    m.disque(x, y, 2876.2, 8.7, "dalle")
    m.garde_corps(cercle(x, y, 8.6, 24), 2876.2)
    m.tour(x, y, 2876.2, 2878.0, 7.8, ["blanc_nu"])
    m.coupole(x, y, 2878.0, 2886.0, 8.0)
    m.cimier(x, y, 2878.0, 2886.0, 8.0, 140)
    m.bloc([(-90.5, 71.8), (-75.8, 64.7), (-74.3, 67.2), (-89.2, 74.3)], 2864.8, ["blanc_nu"],
           bas=2861.8)

    # Cabanes et abris autour de l'antenne.
    for contour, haut, toit in (
            ([(-55.3, 87.7), (-60.9, 87.7), (-60.8, 81.6), (-55.4, 81.7)], 2865.6, "toit"),
            ([(-72.0, 81.6), (-76.9, 78.4), (-74.5, 74.9), (-69.5, 78.0)], 2865.4, "dalle"),
            ([(-68.9, 74.4), (-74.0, 70.1), (-69.4, 65.9), (-64.9, 70.5)], 2868.6, "sombre"),
            ([(-63.6, 85.3), (-69.8, 83.2), (-68.2, 78.7), (-62.0, 80.9)], 2866.4, "toit"),
            ([(-35.5, 79.3), (-40.2, 75.6), (-34.5, 68.1), (-29.4, 71.6)], 2865.6, "toit")):
        m.bloc(contour, haut, ["blanc_nu", "beton"], toit)

    # Antenne de télévision : trois tronçons, deux ressauts et l'échelle en treillis.
    x, y = -60.8, 68.7
    m.tour(x, y, 2862.0, 2867.0, 3.2, ["beton"], cotes=8)
    m.disque(x, y, 2867.0, 3.2, "dalle", 8)
    m.tour(x, y, 2866.0, 2908.0, 1.75, ["mat"], r_haut=1.6, cotes=8)
    m.tour(x, y, 2907.6, 2908.2, 2.5, ["sombre"], cotes=8)
    m.disque(x, y, 2908.2, 2.5, "sombre", 8)
    m.garde_corps(cercle(x, y, 2.4, 8), 2908.2, "sombre")
    m.tour(x, y, 2908.0, 2945.0, 1.15, ["mat"], r_haut=1.0, cotes=12)
    # Collerette, puis le tube gris et son embout blanc.
    m.tour(x, y, 2943.6, 2944.8, 1.75, ["inox"], cotes=12)
    m.tour(x, y, 2944.8, 2946.6, 1.75, ["inox"], r_haut=0.6, cotes=12)
    m.tour(x, y, 2946.0, 2960.2, 0.6, ["mat"], cotes=12)
    m.tour(x, y, 2960.2, 2963.2, 0.6, ["blanc_nu"], cotes=12)
    m.disque(x, y, 2963.2, 0.6, "blanc_nu", 12)
    m.treillis(x - 2.5, y, 1.3, 2866.0, 2911.0, 2.25)
    m.treillis(x - 1.45, y, 0.5, 2911.0, 2944.0, 1.5)

    # Bâtiment interministériel : socle, étages en bardage, cône et tourelle vitrée.
    m.bloc(*SOCLE, ["beton"], "dalle", garde=0.4)
    m.bloc([(-55.0, 40.4), (-39.4, 40.4), (-39.4, 66.2), (-55.0, 66.2)], 2867.8, ["sombre"],
           bas=2862.0, support=SOCLE)
    m.bloc(*TOUR_TV, ["bardage", "bardage", "beton"], "dalle", bas=2867.6, garde=0.35)
    m.tour(-47.0, 48.6, 2876.0, 2878.6, 5.6, ["blanc_nu"])
    m.ombre(cercle(-47.0, 48.6, 5.6), TOUR_TV[1], TOUR_TV[0])
    m.tour(-47.0, 48.6, 2878.6, 2884.4, 6.0, ["zinc"], r_haut=0.1, tours=1)
    m.bloc([(-51.0, 57.0), (-43.0, 57.0), (-41.4, 58.4), (-41.4, 61.0), (-43.0, 62.4),
            (-43.0, 65.0), (-51.0, 65.0), (-51.0, 62.4), (-52.6, 61.0), (-52.6, 58.4)],
           2882.8, ["vitre", "blanc_nu"], "dalle", bas=2876.0, garde=0.35, support=TOUR_TV)
    m.treillis(-47.0, 60.0, 1.0, 2882.8, 2888.8, 1.5)

    # Aile ouest : terrasse des coupoles et galerie nord.
    m.bloc(*OUEST, ["blanc", "beton", "beton"], "dalle", garde=0.4)
    m.bloc([(-31.0, 15.0), (-28.7, 12.2), (-23.8, 10.4), (-1.5, 1.7), (0.0, 9.5), (-30.0, 20.0)],
           2859.8, ["blanc", "pierre", "pierre_nue"])
    m.tour(-20.0, -1.0, 2861.5, 2865.2, 5.6, ["blanc_nu"])
    m.ombre(cercle(-20.0, -1.0, 5.6), OUEST[1], OUEST[0])
    m.disque(-20.0, -1.0, 2865.2, 5.6, "dalle")
    m.garde_corps(cercle(-20.0, -1.0, 5.5, 20), 2865.2)
    m.coupole(-20.0, -1.0, 2865.2, 2870.5, 5.0)
    m.cimier(-20.0, -1.0, 2865.2, 2870.5, 5.0, 190)
    for x, y, r, naissance, sommet in ((-7.6, 1.0, 2.8, 2866.2, 2869.0),
                                       (-13.0, -11.8, 2.9, 2865.3, 2868.2),
                                       (-26.6, 13.4, 3.0, 2861.8, 2864.7)):
        m.tour(x, y, 2859.0, naissance, r, ["blanc_nu"])
        m.ombre(cercle(x, y, r), OUEST[1], OUEST[0])
        m.coupole(x, y, naissance, sommet, r)

    # Gare du téléphérique : une grande baie ouverte au sud, où entrent les cabines.
    m.bloc([(-33.3, -3.5), (-36.1, -1.2), (-43.0, -7.1), (-44.4, -12.8), (-34.3, -22.5),
            (-28.6, -17.1)], 2865.4, ["blanc_nu", "blanc_nu", "beton"])
    a, b = np.array((-43.4, -14.3)), np.array((-35.4, -22.0))
    m.mur(tuple(a), tuple(b), 2851.5, 2863.9, ["sombre"])
    dehors = np.array((-0.69, -0.72)) * 0.5
    for k in (0.0, 0.5, 1.0):
        p = a + (b - a) * k + dehors
        m.barre((*p, 2851.5), (*p, 2863.9), 0.5, "beton")
    for z in (2853.5, 2857.5):
        m.barre((*(a + dehors), z), (*(b + dehors), z), 0.35, "beton")

    # Grande terrasse : façade sud en pierre sous un bandeau blanc.
    m.bloc(*GRANDE, ["blanc", "pierre", "pierre", "pierre_nue"], "dalle", garde=0.4)
    m.bloc([(-4.2, -22.1), (6.0, -32.7), (11.5, -27.8), (13.4, -24.9), (-2.5, -18.1)], 2859.0,
           ["blanc", "beton"], support=GRANDE)
    m.bloc([(-4.6, -23.0), (-3.6, -31.0), (7.5, -38.0), (14.0, -30.5), (12.0, -26.0)], 2853.7,
           ["beton"], "dalle", garde=0.4)
    # Verrière en saillie, au premier tiers de la façade.
    d, n = np.array((0.925, -0.379)), np.array((-0.379, -0.925))
    p = np.array((25.0, -37.05))
    m.bloc([tuple(p), tuple(p + 1.3 * n), tuple(p + 6 * d + 1.3 * n), tuple(p + 6 * d)],
           2856.3, ["vitre"], "vitre", bas=2853.0)
    m.tour(19.4, -32.0, 2855.0, 2856.9, 1.9, ["inox"])
    m.ombre(cercle(19.4, -32.0, 1.9), GRANDE[1], GRANDE[0], 1.0)
    m.coupole(19.4, -32.0, 2856.9, 2858.5, 1.9, cotes=20, rangs=5)
    voute(m)

    # Bâtiments de l'est : musée, volume blanc et coupole de l'angle.
    m.bloc([(27.0, -17.3), (40.3, -22.7), (46.1, -13.6), (30.8, -7.7)], 2861.7,
           ["pierre", "pierre"], "sombre", bas=2855.0, support=GRANDE)
    m.bloc([(40.3, -22.7), (39.5, -28.3), (45.3, -32.7), (67.1, -33.1), (71.7, -32.1),
            (73.0, -19.0), (59.5, -14.4), (46.1, -13.6)], 2860.8, ["blanc", "pierre"],
           bas=2853.0, garde=0.35, support=GRANDE)
    m.bloc([(46.5, -32.5), (58.5, -32.8), (58.5, -25.5), (46.5, -25.2)], 2862.0, ["blanc_nu"],
           bas=2860.0)
    m.bloc([(58.5, -33.0), (62.0, -33.0), (62.0, -27.0), (58.5, -27.0)], 2863.6, ["blanc"],
           bas=2855.0, garde=0.35)
    m.tour(41.5, -30.8, 2853.0, 2863.4, 3.4, ["blanc_nu", "pierre_nue"])
    m.ombre(cercle(41.5, -30.8, 3.4), GRANDE[1], GRANDE[0])
    m.tour(41.5, -30.8, 2862.2, 2862.6, 4.6, ["beton"])
    m.disque(41.5, -30.8, 2862.6, 4.6, "dalle")
    m.garde_corps(cercle(41.5, -30.8, 4.5, 16), 2862.6)
    m.coupole(41.5, -30.8, 2863.4, 2867.4, 3.3)
    m.cimier(41.5, -30.8, 2863.4, 2867.4, 3.3, 200)
    m.coupole(64.0, -30.2, 2860.8, 2862.2, 1.4, cotes=16, rangs=5)

    # Pointe est : terrasse basse et petite coupole.
    m.bloc(*POINTE, ["blanc_nu", "beton", "pierre", "pierre_nue"], "dalle", garde=0.4)
    m.tour(79.6, -31.8, 2855.0, 2858.6, 2.5, ["blanc_nu"])
    m.ombre(cercle(79.6, -31.8, 2.5), POINTE[1], POINTE[0])
    m.coupole(79.6, -31.8, 2858.6, 2861.0, 2.4, cotes=24)
    m.bloc(*AILE, ["pierre", "pierre", "pierre", "pierre_nue"], "dalle", garde=0.4)
    m.bloc([(76.5, -42.0), (78.5, -38.4), (86.6, -38.0), (86.6, -41.2), (82.5, -46.0)], 2856.7,
           ["blanc"], bas=2850.0, support=AILE)

    # Télescope d'un mètre : tour de béton sur un corps de pierre, loggia vitrée dessous.
    m.bloc([(60.4, -43.0), (60.4, -52.2), (69.0, -52.2), (69.0, -43.0)], 2853.9,
           ["pierre", "pierre", "pierre", "pierre_nue"], "dalle", garde=0.4)
    m.bloc([(60.8, -52.0), (60.8, -54.6), (68.6, -54.6), (68.6, -52.0)], 2847.6, ["vitre", "beton"],
           bas=2844.2)
    for x in (61.4, 68.0):
        m.barre((x, -54.2, 2836.0), (x, -54.2, 2844.3), 0.8, "beton")
    x, y = 64.4, -46.4
    m.tour(x, y, 2853.0, 2859.9, 4.1, ["beton"])
    m.tour(x, y, 2859.7, 2860.2, 5.2, ["beton"])
    m.disque(x, y, 2860.2, 5.2, "dalle")
    m.garde_corps(cercle(x, y, 5.1, 20), 2860.2)
    m.coupole(x, y, 2860.2, 2865.1, 4.4)
    m.cimier(x, y, 2860.2, 2865.1, 4.4, 60)

    # Rotonde de la pointe : base de pierre, tambour blanc et balcon.
    x, y = 86.3, -46.8
    m.tour(x, y, m.pied([(86, -52), (91, -50), (92, -45), (81, -50)]), 2849.4, 5.4,
           ["pierre", "pierre_nue"])
    m.tour(x, y, 2849.2, 2849.6, 6.0, ["blanc_nu"])
    m.disque(x, y, 2849.6, 6.0, "dalle")
    m.garde_corps(cercle(x, y, 5.9, 20), 2849.6)
    m.tour(x, y, 2849.4, 2852.6, 5.2, ["blanc_nu"])
    m.disque(x, y, 2852.6, 5.2, "toit")
    m.garde_corps(cercle(x, y, 5.1, 20), 2852.6)
    m.coupole(85.3, -47.6, 2852.6, 2857.0, 3.2, cotes=8, rangs=3)


def baie(m, p, d, n, bas, demi, haut):
    """Baie cintrée du pignon : vitrage sombre, encadrement et croisillons clairs."""
    def pose(points, matiere, ecart):
        normale = tuple(n) + (0.0,)
        v = v_bande(matiere, 0.5)
        pts = [(*(p + d * a + n * ecart), bas + h) for a, h in points]
        m.face(pts, [normale] * len(pts), [(0, v)] * len(pts),
               [j for q in range(1, len(pts) - 1) for j in (0, q, q + 1)])

    def arc(r):
        return [(-r, 0.0), (r, 0.0)] + [(r * math.cos(t), haut + r * math.sin(t))
                                        for t in np.linspace(0, math.pi, 13)]

    pose(arc(demi + 0.25), "beton", 0.04)
    pose(arc(demi), "sombre", 0.08)
    for a in (-demi / 2, 0.0, demi / 2):
        q = p + d * a + n * 0.12
        m.barre((*q, bas), (*q, bas + haut + math.sqrt(demi ** 2 - a ** 2)), 0.09, "blanc_nu")
    for h in (0.9, haut):
        m.barre((*(p - d * demi + n * 0.12), bas + h), (*(p + d * demi + n * 0.12), bas + h),
                0.09, "blanc_nu")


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
    m.ombre([tuple(a), tuple(b), tuple(b + t), tuple(a + t)], GRANDE[1], GRANDE[0])
    # Les deux baies cintrées et la porte du pignon est.
    n = (b - a) / long
    for w in (0.27, 0.73):
        baie(m, b + t * w, nt, n, GRANDE[1], 1.35, 1.7)
    baie(m, b + t * 0.5, nt, n, GRANDE[1], 0.5, 1.7)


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
    sol = part * fond + (1 - part) * image
    # Pénombre au pied des murs.
    bati = np.asarray(Image.fromarray(((hauteur > 1.5) * 255).astype(np.uint8)).resize(photo.size))
    pied = ndimage.gaussian_filter((bati > 0).astype(np.float32), 1.6 * px)[..., None]
    return Image.fromarray((sol * (1 - 0.55 * pied)).astype(np.uint8))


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


def lampe(fichier, haut):
    """Support d'un feu d'obstacle de l'antenne. Le moteur allume la lampe sur son axe,
       d'où un petit modèle à part."""
    m = Modele(None)
    m.tour(0, 0, 0.0, haut, 0.12, ["sombre"], cotes=6)
    m.tour(0, 0, haut, haut + 0.35, 0.22, ["blanc_nu"], cotes=8)
    m.disque(0, 0, haut + 0.35, 0.22, "sombre", 8)
    n = np.array(m.n, np.float64)
    ecrire_glb(SORTIE / fichier, np.array(m.p, np.float64),
               n / np.linalg.norm(n, axis=1, keepdims=True), np.array(m.t), np.array(m.i),
               "observatoire.jpg", fichier[:-4])


def ligne(dx, dy, altitude, rayon, fichier, nom):
    """Ligne de monuments.txt pour un modèle placé à dx, dy mètres du centre."""
    dlat = 1.0 / M_PAR_DEG_LAT
    lon = LON + dx * dlat / math.cos(math.radians(LAT))
    print(f"{lon:.6f} {LAT + dy * dlat:.6f} {altitude:.1f} 0 1 1 {rayon} pic-du-midi/{fichier} {nom}")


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
    lampe("feu-sommet.glb", 0.3)
    lampe("feu-balcon.glb", 1.2)
    print("lignes de assets/terrain/bigorre/monuments.txt :")
    ligne(0, 0, positions[:, 1].min(), 200, "observatoire.glb", "Observatoire du Pic du Midi")
    ligne(-60.8, 68.7, 2963.2 + DECALAGE, 0, "feu-sommet.glb", "Feu de l'antenne")
    for cote in (-2.3, 2.3):
        ligne(-60.8, 68.7 + cote, 2908.2 + DECALAGE, 0, "feu-balcon.glb", "Feu du balcon de l'antenne")


if __name__ == "__main__":
    main()

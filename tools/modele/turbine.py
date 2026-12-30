#!/usr/bin/env python3
"""
turbine.py
Construit la turbine et la boîte de transmission du modèle libre.
Écrit turbine.glb, les deux tuyères et turbine.png. Cotes estimées sur photos (voir docs/ASSETS.md).

Usage (depuis la racine du dépôt) :
    python3 tools/modele/turbine.py assets/models/Alouette-II/Models

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pieces_moteur import courbe

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lidar.gltf import ecrire_glb  # noqa: E402

ANGLE_VIF = np.radians(40.0)

# Repère de la turbine : s vers l'arrière, h vers le haut, l vers la gauche.
ORIGINE = np.array([-1.45, 0.435, 0.0])
PENTE = np.radians(1.2)
AXE = np.array([np.cos(PENTE), np.sin(PENTE), 0.0])
HAUT = np.array([-np.sin(PENTE), np.cos(PENTE), 0.0])
GAUCHE = np.array([0.0, 0.0, 1.0])

MAT = np.array([-2.142, 0.0, 0.0])      # axe du rotor (MAIN_HUB)
PLATEAU = 0.88                          # bas du plateau de rotor.py, qui tourne

TUYERE_LONGUEUR = 0.50
TUYERE_ANGLE = np.radians(14.0)         # mesuré sur photo
MANCHON_ANGLE = np.radians(10.0)        # mesuré sur photos

TAILLE = 1024
MARGE = 8                               # évite que deux zones voisines se mélangent
# Zones de la texture en pixels : x, y, largeur, hauteur.
ZONES = {
    "bronze": (0, 0, 512, 256), "tuyere": (512, 0, 256, 256), "manchon": (768, 0, 256, 256),
    "carter": (0, 256, 256, 256), "boite": (256, 256, 256, 256),
    "collier": (512, 256, 256, 256), "alu": (768, 256, 256, 256),
    "grille": (0, 512, 256, 256), "gris": (256, 512, 256, 256),
    "noir": (512, 512, 256, 256), "acier": (768, 512, 256, 256),
    "fond": (0, 768, 256, 256), "frein": (256, 768, 256, 256),
    "laiton": (512, 768, 256, 256), "fente": (768, 768, 256, 256),
}


def lieu(s, h, l):
    return ORIGINE + s * AXE + h * HAUT + l * GAUCHE


class Turbine:
    """Liste des triangles et de leurs coordonnées de texture."""

    zones = ZONES

    def __init__(self):
        self.points, self.triangles, self.uv, self.n = [], [], [], 0

    def ajouter(self, points, triangles, uv, zone):
        x, y, w, h = self.zones[zone]
        uv = np.clip(np.asarray(uv, float), 0.0, 1.0)
        u = (x + MARGE + uv[..., 0] * (w - 2 * MARGE)) / TAILLE
        v = (y + MARGE + (1.0 - uv[..., 1]) * (h - 2 * MARGE)) / TAILLE
        self.points.append(points)
        self.triangles.append(np.asarray(triangles) + self.n)
        self.uv.append(np.stack([u, v], -1))
        self.n += len(points)

    def peau(self, contours, zone, bouts=(True, True), dedans=False, zone_bout=None):
        """Relie des contours fermés qui ont le même nombre de points."""
        c = np.asarray(contours, float)
        m, n = c.shape[:2]
        pas = np.r_[0.0, np.linalg.norm(np.diff(c, axis=0), axis=2).mean(1).cumsum()]
        v = pas / pas[-1]
        tri, uv = [], []
        for i in range(m - 1):
            for k in range(n):
                a, b = i * n + k, i * n + (k + 1) % n
                u0, u1 = k / n, (k + 1) / n
                tri += [(a, b, b + n), (a, b + n, a + n)]
                uv += [((u0, v[i]), (u1, v[i]), (u1, v[i + 1])),
                       ((u0, v[i]), (u1, v[i + 1]), (u0, v[i + 1]))]
        points = np.concatenate([c.reshape(-1, 3), c[0].mean(0)[None], c[-1].mean(0)[None]])
        # Le signe du volume dit si les faces regardent dehors.
        bout = [[(centre, base + (k + 1) % n, base + k) if sens else
                 (centre, base + k, base + (k + 1) % n) for k in range(n)]
                for centre, base, sens in ((m * n, 0, True), (m * n + 1, (m - 1) * n, False))]
        tout = np.array(tri + bout[0] + bout[1])
        p = points - points.mean(0)
        volume = np.einsum("ij,ij->i", p[tout[:, 0]], np.cross(p[tout[:, 1]], p[tout[:, 2]])).sum()
        retourner = (volume < 0.0) != dedans
        sens = slice(None, None, -1) if retourner else slice(None)
        self.ajouter(points, np.array(tri)[:, sens], np.array(uv)[:, sens], zone)
        t = 2.0 * np.pi * np.arange(n) / n
        rond = 0.5 + 0.5 * np.stack([np.cos(t), np.sin(t)], 1)
        for ouvert, b in zip(bouts, bout):
            if ouvert:
                f = np.array(b)
                e = np.array([[(0.5, 0.5), rond[x[1] % n], rond[x[2] % n]] for x in b])
                self.ajouter(points, f[:, sens], e[:, sens], zone_bout or zone)

    def tour(self, profil, zone, cotes=32, h=0.0, l=0.0, **options):
        """Pièce ronde autour de l'axe de la turbine : profil en (s, rayon)."""
        # Raccord de la texture en bas, moins visible.
        t = np.pi + 2.0 * np.pi * np.arange(cotes) / cotes
        self.peau([[lieu(s, h + r * np.cos(a), l + r * np.sin(a)) for a in t]
                   for s, r in profil], zone, **options)

    def mat(self, profil, zone, cotes=32, **options):
        """Pièce ronde autour du mât : profil en (y, rayon)."""
        t = 2.0 * np.pi * np.arange(cotes) / cotes
        self.peau([[MAT + (r * np.cos(a), y, r * np.sin(a)) for a in t] for y, r in profil],
                  zone, **options)

    def tuyau(self, points, rayon, zone="acier", cotes=6, pas=0.045):
        """Tuyau passant par les points."""
        c = courbe(points, pas)
        axes = np.gradient(c, axis=0)
        axes /= np.linalg.norm(axes, axis=1, keepdims=True)
        u = np.cross(axes[0], (0.0, 1.0, 0.0) if abs(axes[0][1]) < 0.9 else (1.0, 0.0, 0.0))
        t = 2.0 * np.pi * np.arange(cotes) / cotes
        anneaux = []
        for centre, axe in zip(c, axes):
            u = u - np.dot(u, axe) * axe
            u /= np.linalg.norm(u)
            v = np.cross(axe, u)
            anneaux.append(centre + rayon * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v))
        self.peau(anneaux, zone)

    def bloc(self, centre, x, y, z, demi, zone, arrondi=0.012, chanfrein=0.006):
        """Boîte aux bords arrondis, orientée selon x, y et z."""
        a, b, c = demi
        plan = rectangle(a, b, arrondi)
        etages = [(-c, 1), (-c + chanfrein, 0), (c - chanfrein, 0), (c, 1)]
        self.peau([[centre + p * (1 - e * chanfrein / a) * x + q * (1 - e * chanfrein / b) * y + w * z
                    for p, q in plan] for w, e in etages], zone)

    def boulon(self, centre, axe, rayon=0.006, hauteur=0.008, zone="acier"):
        u = np.cross(axe, (0.0, 1.0, 0.0) if abs(axe[1]) < 0.9 else (1.0, 0.0, 0.0))
        u /= np.linalg.norm(u)
        v = np.cross(axe, u)
        t = 2.0 * np.pi * np.arange(6) / 6
        self.peau([[centre + w * axe + rayon * (np.cos(a) * u + np.sin(a) * v) for a in t]
                   for w in (-0.002, hauteur)], zone, bouts=(False, True))

    def couronne(self, s, cercle, nombre, **options):
        """Cercle de boulons, têtes vers l'avant."""
        for a in 2.0 * np.pi * (np.arange(nombre) + 0.5) / nombre:
            self.boulon(lieu(s, cercle * np.cos(a), cercle * np.sin(a)), -AXE, **options)

    def ecrire(self, chemin, image):
        p = np.concatenate(self.points)
        t, uv = np.concatenate(self.triangles), np.concatenate(self.uv)
        n = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
        aire = np.linalg.norm(n, axis=1)
        garde = aire > 1e-10
        t, uv, n = t[garde], uv[garde], n[garde]
        unite = n / aire[garde][:, None]
        # Au-delà de ANGLE_VIF, l'arête reste nette.
        voisines = {}
        for f, coins in enumerate(t):
            for i in coins:
                voisines.setdefault(i, []).append(f)
        normales = np.empty((len(t), 3, 3))
        for f, coins in enumerate(t):
            for k, i in enumerate(coins):
                v = np.array(voisines[i])
                normales[f, k] = n[v[unite[v] @ unite[f] > np.cos(ANGLE_VIF)]].sum(0)
        normales /= np.linalg.norm(normales, axis=2, keepdims=True)
        sommets = np.concatenate([p[t], normales, uv], 2).reshape(-1, 8).round(5)
        uniques, indices = np.unique(sommets, axis=0, return_inverse=True)
        ecrire_glb(chemin, uniques[:, :3], uniques[:, 3:6], uniques[:, 6:], indices.reshape(-1),
                   image, "turbine")
        return len(t)


def rectangle(a, b, rayon, pas=3):
    """Rectangle arrondi de demi-côtés a et b."""
    r = min(rayon, 0.99 * a, 0.99 * b)
    points = []
    for x, y, debut in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for d in np.radians(debut + 90.0 * np.arange(pas + 1) / pas):
            points.append((x * (a - r) + r * np.cos(d), y * (b - r) + r * np.sin(d)))
    return points


def transmission(t):
    """Boîte de transmission, disque de frein et arbre."""
    monte = np.array([0.0, 1.0, 0.0])

    def tourne(degres):
        """Directions vers le dehors et le long du mât rond."""
        a = np.radians(degres)
        return np.array([np.cos(a), 0.0, np.sin(a)]), np.array([-np.sin(a), 0.0, np.cos(a)])

    # Corps resserré vers le bas, puis trois gorges.
    corps_bas = [(0.07, 0.150), (0.095, 0.150), (0.0951, 0.128), (0.25, 0.140), (0.40, 0.160), (0.455, 0.165)]
    for y in (0.4551, 0.4701, 0.4851):
        corps_bas += [(y, 0.176), (y + 0.008, 0.176), (y + 0.0081, 0.162)]
    t.mat(corps_bas, "boite", bouts=(False, False))
    # Couronne à alvéoles.
    t.mat([(0.50, 0.162), (0.5001, 0.185), (0.510, 0.185), (0.5101, 0.168)], "boite", bouts=(False, False))
    t.mat([(0.510, 0.168), (0.570, 0.168)], "carter", bouts=(False, False))
    for degres in np.arange(15, 375, 30):
        r, c = tourne(degres)
        centre = MAT + 0.540 * monte
        contours = ((0.150, 0.048, 0.030, 0.002), (0.180, 0.048, 0.030, 0.002),
                    (0.180, 0.032, 0.020, 0.019), (0.166, 0.030, 0.018, 0.017))
        t.peau([[centre + d * r + p * c + q * monte for p, q in rectangle(a, b, arrondi)]
                for d, a, b, arrondi in contours], "boite", bouts=(False, False))
    # Cône et col.
    t.mat([(0.570, 0.168), (0.5701, 0.187), (0.582, 0.187), (0.5821, 0.158), (0.60, 0.150), (0.70, 0.092),
           (0.7001, 0.088), (0.7151, 0.094), (0.755, 0.094), (0.7551, 0.078), (0.775, 0.076)],
          "boite", bouts=(False, True))
    for degres in np.arange(0, 360, 15):
        t.boulon(MAT + 0.174 * tourne(degres)[0] + 0.582 * monte, monte, 0.006, 0.014, "boite")
    # Pattes des tubes qui tiennent le mât.
    for cote in (1.0, -1.0):
        t.bloc(MAT + 0.196 * cote * GAUCHE + 0.545 * monte, AXE, monte, cote * GAUCHE, (0.045, 0.030, 0.020),
               "boite", 0.010)
    # Couvercles, trappe et plaque.
    for degres, y, rayon in ((60, 0.21, 0.042), (-60, 0.21, 0.042), (130, 0.24, 0.036), (-130, 0.18, 0.038)):
        r, c = tourne(degres)
        b = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        for d0, d1, k in ((0.10, 0.156, 1.0), (0.156, 0.163, 0.62)):
            t.peau([[MAT + d * r + y * monte + k * rayon * (np.cos(q) * c + np.sin(q) * monte) for q in b]
                    for d in (d0, d1)], "boite", bouts=(False, True))
        for q in b[::3]:
            t.boulon(MAT + 0.156 * r + y * monte + 0.82 * rayon * (np.cos(q) * c + np.sin(q) * monte), r,
                     0.004, 0.004)
    r, c = tourne(100)
    t.bloc(MAT + 0.146 * r + 0.29 * monte, c, monte, r, (0.026, 0.055, 0.010), "boite", 0.008, 0.003)
    for p, q in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        t.boulon(MAT + 0.156 * r + 0.018 * p * c + (0.29 + 0.046 * q) * monte, r, 0.004, 0.004)
    r, c = tourne(-100)
    t.bloc(MAT + 0.161 * r + 0.42 * monte, c, monte, r, (0.028, 0.011, 0.003), "laiton", 0.003, 0.001)
    # Plateau cyclique fixe et ses trois tiges de commande.
    t.mat([(0.79, 0.075), (0.805, 0.100), (0.845, 0.100), (0.86, 0.080)], "boite", 24)
    for a in np.radians((60, 180, 300)):
        r, c = np.array([np.cos(a), 0.0, np.sin(a)]), np.array([-np.sin(a), 0.0, np.cos(a)])
        t.peau([[MAT + d * r + p * c + (0, 0.825 + q, 0) for p, q in rectangle(w, 0.014, 0.006)]
                for d, w in ((0.08, 0.035), (0.235, 0.014))], "boite")
        bas, haut = MAT + 0.215 * r + (0, 0.09, 0), MAT + 0.225 * r + (0, 0.825, 0)
        cercle = np.linspace(0, 2 * np.pi, 9)[:-1]
        t.peau([[bas + s * (haut - bas) + k * (np.cos(q) * r + np.sin(q) * c) for q in cercle]
                for s, k in ((0.0, 0.007), (0.12, 0.007), (0.25, 0.015), (0.80, 0.013), (0.95, 0.007), (1.0, 0.007))],
               "boite")
    # Disque de frein et arbre.
    s0 = MAT[0] - ORIGINE[0]
    t.tour([(s0 + 0.10, 0.088), (s0 + 0.155, 0.078), (s0 + 0.185, 0.058), (s0 + 0.186, 0.045), (s0 + 0.215, 0.045)], "boite", 20)
    t.tour([(s0 + 0.215, 0.080), (s0 + 0.216, 0.084), (s0 + 0.226, 0.084), (s0 + 0.227, 0.080)], "frein", 28)
    t.tour([(s0 + 0.227, 0.046), (s0 + 0.245, 0.046), (s0 + 0.246, 0.024), (s0 + 0.32, 0.024),
            (s0 + 0.321, 0.033), (s0 + 0.44, 0.033), (s0 + 0.441, 0.025), (-0.06, 0.025),
            (-0.059, 0.05), (-0.03, 0.05), (-0.029, 0.075), (0.0, 0.085)], "acier", 20)
    t.couronne(s0 + 0.245, 0.036, 8)


def avant(t):
    """Carter d'accessoires, démarreur et boîtier électrique."""
    t.tour([(-0.012, 0.06), (0.0, 0.165), (0.0001, 0.178), (0.022, 0.178), (0.0221, 0.166), (0.055, 0.170),
            (0.0551, 0.184), (0.075, 0.184), (0.0751, 0.160), (0.20, 0.158), (0.2001, 0.168), (0.215, 0.168),
            (0.2151, 0.150), (0.34, 0.158)], "carter")
    t.couronne(0.0, 0.170, 20)
    t.couronne(0.055, 0.177, 24, rayon=0.005)
    # Démarreur.
    t.bloc(lieu(0.085, 0.20, 0.0), GAUCHE, HAUT, AXE, (0.095, 0.105, 0.065), "carter", 0.04)
    t.tour([(0.018, 0.070), (0.0, 0.074)], "carter", 24, h=0.222)
    t.tour([(0.0, 0.076), (-0.028, 0.076)], "alu", 24, h=0.222)
    t.tour([(-0.028, 0.080), (-0.0281, 0.084), (-0.205, 0.084), (-0.215, 0.078), (-0.2151, 0.030)],
           "noir", 24, h=0.222)
    t.tour([(-0.214, 0.030), (-0.235, 0.026), (-0.236, 0.012)], "acier", 12, h=0.222)
    t.tour([(0.150, 0.056), (0.165, 0.054), (0.1651, 0.040)], "gris", 20, h=0.225, l=0.0)
    # Boîtier électrique et ses connecteurs, à gauche.
    c = lieu(0.13, 0.135, 0.205)
    t.bloc(c, AXE, HAUT, GAUCHE, (0.098, 0.102, 0.045), "gris", 0.014)
    for signe in (1.0, -1.0):
        d = (AXE + signe * HAUT) / np.sqrt(2.0)
        t.bloc(c + 0.045 * GAUCHE, d, np.cross(GAUCHE, d), GAUCHE, (0.112, 0.006, 0.006), "gris", 0.004, 0.003)
    for x in (-1, 1):
        for y in (-1, 1):
            t.boulon(c + 0.084 * x * AXE + 0.088 * y * HAUT + 0.045 * GAUCHE, GAUCHE)
    for x in (-0.055, 0.0, 0.055):
        p = c + x * AXE - 0.10 * HAUT
        for r, h0, h1, zone in ((0.021, 0.0, 0.035, "alu"), (0.024, 0.035, 0.048, "acier"),
                                (0.016, 0.048, 0.085, "alu")):
            b = 2 * np.pi * np.arange(12) / 12
            t.peau([[p - h * HAUT + r * (np.cos(q) * AXE + np.sin(q) * GAUCHE) for q in b]
                    for h in (h0, h1)], zone)
        t.tuyau([p - 0.08 * HAUT, p - 0.16 * HAUT - 0.02 * GAUCHE, lieu(0.16 + x / 2, -0.20, 0.10)], 0.010, "noir")
    # Accessoires du dessous et équerres du berceau.
    t.bloc(lieu(0.17, -0.185, 0.0), GAUCHE, HAUT, AXE, (0.105, 0.055, 0.10), "carter", 0.025)
    t.tour([(0.02, 0.035), (0.021, 0.042), (0.15, 0.042), (0.151, 0.030)], "acier", 16, h=-0.215, l=0.07)
    t.tour([(0.00, 0.030), (0.001, 0.036), (0.13, 0.036), (0.131, 0.028)], "noir", 16, h=-0.205, l=-0.075)
    for cote in (1.0, -1.0):
        z = cote * GAUCHE
        t.bloc(lieu(0.20, -0.045, cote * 0.165), AXE, HAUT, z, (0.045, 0.036, 0.022), "laiton", 0.006, 0.003)
        for x in (-0.03, 0.03):
            t.boulon(lieu(0.20 + x, -0.045, cote * 0.187), z)
    # Boîte de droite et câbles.
    t.bloc(lieu(0.13, 0.09, -0.165), AXE, HAUT, GAUCHE, (0.06, 0.05, 0.035), "carter", 0.008)
    for points, r in ((((-0.17, 0.26, 0.075), (-0.10, 0.20, 0.13), (-0.03, 0.10, 0.17), (0.04, 0.07, 0.175)), 0.015),
                      (((-0.12, 0.29, 0.05), (0.0, 0.335, 0.05), (0.12, 0.35, 0.03), (0.22, 0.30, 0.02),
                        (0.26, 0.13, 0.03)), 0.013),
                      (((-0.12, 0.21, -0.08), (-0.09, 0.08, -0.13), (-0.06, -0.08, -0.15), (0.02, -0.20, -0.14)), 0.018),
                      (((-0.15, 0.22, 0.082), (-0.13, 0.06, 0.12), (-0.08, -0.10, 0.13), (0.03, -0.21, 0.10)), 0.013)):
        t.tuyau([lieu(*p) for p in points], r, "noir", 10)


def entree(t, cote):
    """Entrée d'air : conduit, cadre et grille."""
    a = np.radians(30.0)
    face = -np.sin(a) * AXE + cote * np.cos(a) * GAUCHE
    large = np.cos(a) * AXE + cote * np.sin(a) * GAUCHE
    centre = lieu(0.445, 0.02, cote * 0.242)

    def contour(demi_l, demi_h, r, recul):
        return [centre - recul * face + x * large + y * HAUT for x, y in rectangle(demi_l, demi_h, r, 5)]

    fond = [lieu(0.47, 0.02, cote * 0.08) + x * AXE + y * HAUT for x, y in rectangle(0.075, 0.125, 0.04, 5)]
    t.peau([contour(0.118, 0.205, 0.045, 0.045), fond], "alu", bouts=(False, False))
    t.peau([contour(0.118, 0.205, 0.045, 0.045), contour(0.128, 0.215, 0.05, 0.035),
            contour(0.128, 0.215, 0.05, 0.008), contour(0.120, 0.207, 0.045, 0.0),
            contour(0.092, 0.172, 0.030, 0.0), contour(0.084, 0.164, 0.026, 0.012)], "alu", bouts=(False, False))
    grille = np.array([centre - 0.012 * face + x * 0.088 * large + y * 0.168 * HAUT
                       for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    normale = np.cross(grille[1] - grille[0], grille[3] - grille[0])
    ordre = [(0, 1, 2), (0, 2, 3)] if np.dot(normale, face) > 0 else [(0, 2, 1), (0, 3, 2)]
    uv = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
    t.ajouter(grille, ordre, uv[np.array(ordre)], "grille")
    for x, y in [(x, y) for x in (-1, 1) for y in (-0.8, -0.4, 0.0, 0.4, 0.8)] + [(0, -1.12), (0, 1.12)]:
        t.boulon(centre + 0.106 * x * large + 0.170 * y * HAUT - 0.001 * face, face, 0.004, 0.003)


def corps(t):
    """Compresseur, carter de turbine et collier."""
    t.tour([(0.33, 0.150), (0.36, 0.165), (0.50, 0.196), (0.545, 0.203)], "carter", bouts=(False, False))
    t.tour([(0.545, 0.203), (0.5451, 0.214), (0.562, 0.214), (0.5621, 0.206), (0.66, 0.207), (0.76, 0.202),
            (0.86, 0.190), (0.94, 0.175), (0.9401, 0.183), (0.955, 0.183)], "bronze", 40, bouts=(False, False))
    t.couronne(0.5455, 0.209, 20, rayon=0.004, hauteur=0.004)
    t.tour([(0.955, 0.183), (0.9551, 0.163), (1.00, 0.160), (1.0001, 0.168), (1.012, 0.168), (1.0121, 0.158),
            (1.075, 0.156), (1.0751, 0.176), (1.10, 0.176), (1.1001, 0.156), (1.16, 0.156)],
           "collier", bouts=(False, False))
    # Tuyauteries.
    t.tuyau([lieu(0.14, 0.225, 0.05), lieu(0.32, 0.215, 0.05), lieu(0.45, 0.222, 0.04), lieu(0.62, 0.222, 0.03),
             lieu(0.80, 0.212, 0.02), lieu(0.97, 0.196, 0.0)], 0.007)
    t.tuyau([lieu(0.14, 0.18, -0.03), lieu(0.34, 0.205, -0.03), lieu(0.55, 0.225, -0.025), lieu(0.75, 0.213, -0.03),
             lieu(0.92, 0.200, -0.05), lieu(1.02, 0.172, -0.06)], 0.006)
    for s, r, debut, fin in ((0.985, 0.178, -150, 150), (1.045, 0.171, -120, 160)):
        a = np.radians(np.linspace(debut, fin, 13))
        t.tuyau([lieu(s, r * np.cos(x), r * np.sin(x)) for x in a], 0.006)
    for a in np.radians((-140, -75, -20, 35, 90, 145)):
        r = np.cos(a) * HAUT + np.sin(a) * GAUCHE
        base = lieu(1.045, 0.0, 0.0)
        t.boulon(base + 0.150 * r, r, 0.011, 0.034, "laiton")
        t.tuyau([base + 0.18 * r, base + 0.195 * r - 0.03 * AXE, base + 0.176 * r - 0.06 * AXE], 0.005)
    t.boulon(lieu(0.70, 0.200, 0.0), HAUT, 0.016, 0.030, "acier")
    t.boulon(lieu(0.70, -0.200, 0.03), -HAUT, 0.014, 0.030, "laiton")
    t.tuyau([lieu(0.70, -0.225, 0.03), lieu(0.80, -0.225, 0.05), lieu(0.95, -0.195, 0.06),
             lieu(1.04, -0.172, 0.05)], 0.008, "laiton")
    t.tuyau([lieu(0.24, -0.19, 0.09), lieu(0.50, -0.212, 0.09), lieu(0.70, -0.225, 0.03)], 0.007)


def coude(part, h=0.0, l=0.0):
    """Point de la tuyère : part vaut 0 au collier et 1 au bout."""
    a = part * TUYERE_ANGLE
    r = TUYERE_LONGUEUR / TUYERE_ANGLE
    return lieu(1.10 + (r - h) * np.sin(a), r - (r - h) * np.cos(a), l)


def tuyere(t):
    """Tuyère recourbée vers le haut, un peu évasée au bout."""
    tour = np.pi + 2.0 * np.pi * np.arange(30) / 30

    def anneau(part, epaisseur=0.0):
        r = 0.158 + 0.020 * part ** 2 - epaisseur
        return [coude(part, r * np.cos(a), r * np.sin(a)) for a in tour]

    parts = np.linspace(0.0, 1.0, 8)
    t.peau([*(anneau(p) for p in parts), anneau(1.0, 0.003)], "tuyere", bouts=(False, False))
    t.peau([anneau(p, 0.003) for p in parts[::-1]], "fond", bouts=(False, True), dedans=True)
    # Cône intérieur, visible de derrière.
    t.tour([(1.11, 0.085), (1.20, 0.075), (1.29, 0.045), (1.35, 0.004)], "collier", 20)
    # Patte du collier, à gauche.
    t.bloc(lieu(1.12, 0.06, 0.155), AXE, HAUT, GAUCHE, (0.030, 0.010, 0.008), "alu", 0.004, 0.002)


def manchon(t):
    """Tuyère à manchon, montée de biais, avec sa fente grillagée à droite."""
    bas, haut = 1.115, 1.585
    t.tour([(bas, 0.157), (bas + 0.02, 0.188), (bas + 0.045, 0.200), (1.35, 0.205), (haut, 0.207),
            (haut + 0.0001, 0.202)], "manchon", 40, bouts=(False, False))
    t.tour([(haut, 0.202), (bas + 0.10, 0.194)], "fond", 32, bouts=(False, False), dedans=True)
    # Tube et cône, visibles de derrière.
    t.tour([(1.16, 0.156), (1.44, 0.160), (1.4401, 0.154)], "collier", bouts=(False, False))
    t.tour([(1.44, 0.154), (1.20, 0.150)], "fond", bouts=(False, True), dedans=True)
    t.tour([(1.20, 0.085), (1.30, 0.075), (1.38, 0.045), (1.43, 0.004)], "collier", 20)

    def arc(s, r, debut, fin):
        return [lieu(s, r * np.cos(a), r * np.sin(a)) for a in np.radians(np.linspace(debut, fin, 7))]

    # Fente : le rebord, puis la grille.
    t.peau([arc(s, 0.2125, -66, -40) + arc(s, 0.19, -66, -40)[::-1] for s in (1.17, 1.54)], "alu")
    p = np.array(arc(1.18, 0.2135, -64, -42) + arc(1.53, 0.2135, -64, -42))
    tri = [f for k in range(6) for f in ((k, k + 1, k + 8), (k, k + 8, k + 7))]
    n = np.cross(p[1] - p[0], p[8] - p[0])
    if np.dot(n, p[0] - lieu(1.18, 0, 0)) < 0:
        tri = [f[::-1] for f in tri]
    t.ajouter(p, tri, [[(i // 7, (i % 7) / 6) for i in f] for f in tri], "fente")
    a = np.radians(-82)
    t.tour([(1.135, 0.004), (1.14, 0.016), (1.155, 0.027), (1.18, 0.031), (1.42, 0.028), (1.50, 0.004)],
           "manchon", 16, h=0.196 * np.cos(a), l=0.196 * np.sin(a))
    # Tout pivote vers le haut autour du collier.
    pivot, c, s = lieu(1.10, 0.0, 0.0), np.cos(MANCHON_ANGLE), np.sin(MANCHON_ANGLE)
    t.points = [pivot + (p - pivot) @ np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]]) for p in t.points]


def bruit(alea, h, w, *tailles):
    """Taches au hasard, de plusieurs tailles en pixels."""
    b = np.zeros((h, w), np.float32)
    for t in tailles:
        petit = Image.fromarray(alea.standard_normal((max(2, h // t), max(2, w // t))).astype(np.float32))
        b += np.asarray(petit.resize((w, h), Image.BICUBIC))
    return b / len(tailles) ** 0.5


def texture(chemin):
    """Dessine turbine.png. Teintes choisies à l'oeil d'après les photos."""
    alea = np.random.default_rng(3130)
    image = np.zeros((TAILLE, TAILLE, 3), np.float32)

    teintes = {"bronze": (142, 116, 76), "tuyere": (122, 108, 94), "carter": (58, 62, 64),
               "boite": (72, 79, 84), "collier": (92, 70, 58), "alu": (176, 180, 180),
               "grille": (60, 60, 56), "gris": (134, 138, 136), "noir": (34, 34, 35),
               "acier": (102, 104, 104), "fond": (14, 12, 11), "frein": (92, 80, 70),
               "laiton": (128, 112, 70), "manchon": (56, 55, 53), "fente": (60, 58, 54)}
    for nom, (x, y, w, h) in ZONES.items():
        c = np.ones((h, w, 1), np.float32) * np.array(teintes[nom], np.float32)
        haut = np.linspace(1.0, 0.0, h)[:, None]
        tour = np.abs(np.linspace(-1.0, 1.0, w))[None, :]  # 0 dessus, 1 dessous
        ombre = 1.0 + 0.045 * bruit(alea, h, w, 6, 24, 64)
        if nom in ("bronze", "tuyere", "manchon", "collier"):
            ombre = ombre * (1.0 - 0.28 * tour ** 3)       # plus sale dessous
        if nom == "bronze":
            # Métal bruni par la chaleur à l'arrière.
            chaud = np.clip((haut - 0.72) / 0.28, 0.0, 1.0)[..., None]
            c = c * (1 - 0.45 * chaud) + np.array((86, 62, 52)) * 0.45 * chaud
        if nom == "tuyere":
            # Plus cuivré près du collier, plus sombre au bout.
            chaud = (1.0 - haut)[..., None]
            c = c * (1 - 0.5 * chaud) + np.array((118, 82, 56)) * 0.5 * chaud
            ombre = ombre * (1.0 - 0.30 * np.clip((haut - 0.90) / 0.10, 0.0, 1.0))
        if nom in ("carter", "boite", "noir"):
            ombre = ombre * (0.80 + 0.20 * np.clip(haut * 4.0, 0.0, 1.0))
            eclat = (bruit(alea, h, w, 3) > 2.6)[..., None]
            c = np.where(eclat, c + 45, c)
        if nom in ("grille", "fente"):
            i, j = np.mgrid[0:h, 0:w]
            if nom == "grille":
                fil = (((i + j) % 16) < 4) | (((i - j) % 16) < 4)
            else:
                fil = ((j % 14) < 4) | ((i % 60) < 8)
            c = np.where(fil[..., None], c * 2.1, c * 0.28)
        image[y:y + h, x:x + w] = c * ombre[..., None]
    rendu = Image.fromarray(np.clip(image, 0, 255).astype(np.uint8))
    # Marquage des deux côtés, couché car l'arrière est en haut de la texture.
    mot = Image.new("L", (240, 80))
    ImageDraw.Draw(mot).text((120, 40), "II C 6", font=ImageFont.load_default(64), fill=235, anchor="mm")
    mot = mot.crop(mot.getbbox()).resize((96, 22), Image.LANCZOS)
    for u, quart in ((0.25, Image.ROTATE_270), (0.75, Image.ROTATE_90)):
        pochoir = mot.transpose(quart)
        coin = (round(ZONES["bronze"][2] * u) - 11, 158 - 48)
        rendu.paste((38, 32, 26), (*coin, coin[0] + pochoir.width, coin[1] + pochoir.height), pochoir)
    rendu.save(chemin, optimize=True)


def verifier(t):
    """La boîte ne doit pas toucher les pièces du rotor qui tournent."""
    p = np.concatenate(t.points)
    d = np.hypot(p[:, 0] - MAT[0], p[:, 2])
    pres = (d < 0.24) & (p[:, 1] > 0.0)
    haut = p[pres][:, 1].max()
    assert haut < PLATEAU, f"boîte trop haute : {haut:.3f}"
    assert np.isfinite(p).all()


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    t = Turbine()
    transmission(t)
    avant(t)
    for cote in (1.0, -1.0):
        entree(t, cote)
    corps(t)
    verifier(t)
    texture(dossier / "turbine.png")
    n = t.ecrire(dossier / "turbine.glb", "turbine.png")
    # Les deux tuyères, au choix selon la livrée.
    for nom, dessiner in (("tuyere-courbe", tuyere), ("tuyere-manchon", manchon)):
        piece = Turbine()
        dessiner(piece)
        assert n + piece.ecrire(dossier / f"{nom}.glb", "turbine.png") < 20000
    # À recopier dans ApplicationRenderEffects.cpp (NOZZLE_POS).
    x, y, _ = coude(1.0)
    print(f"turbine : {n} triangles, bout de la tuyère : {{{-x:.3f}, {y + 1.387:.3f}, 0}}")


if __name__ == "__main__":
    main()

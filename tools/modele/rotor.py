#!/usr/bin/env python3
"""
rotor.py
Construit la tête, un bras et une pale du rotor principal, pour les deux modèles.
Écrit rotor-tete.glb, rotor-bras.glb, rotor-pale.glb, rotor.png et
rotor-armeedeterre.png (pales olive à bout rouge). mainrotor-armeedeterre.png
est le disque flou assorti, tiré de mainrotor.png. Cotes prises sur le plan trois
vues et sur photos (voir docs/ASSETS.md).

Usage (depuis la racine du dépôt) :
    python3 tools/modele/rotor.py assets/models/Alouette-II/Models/Externals/MainRotor

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from turbine import TAILLE, Turbine, bruit, rectangle

PALES = 0.826                   # hauteur des pales dans la tête (MAIN_BLADE_RISE)
SOMMET = 1.0                    # haut de l'anneau, pour 2,75 m au-dessus du sol
CHAPE = 0.88                    # axe intérieur de la chape
PIED, PLEINE, BOUT = 1.0, 1.25, 5.10    # pale : pied, corde entière, bout
BORD_ATTAQUE, BORD_FUITE = 0.065, -0.215
EPAISSEUR = 0.105               # part de la corde

X, Y, Z = np.eye(3)
ZONES = {
    "pale": (0, 0, 256, 1024),
    "tete": (256, 0, 256, 256), "acier": (512, 0, 256, 256), "noir": (768, 0, 256, 256),
    "rouge": (256, 256, 128, 128), "jaune": (384, 256, 128, 128),
    "bleu": (512, 256, 128, 128), "blanc": (640, 256, 128, 128),
}


class Rotor(Turbine):
    """Mêmes outils que la turbine, avec la texture du rotor."""

    zones = ZONES

    def rond(self, centre, axe, profil, zone, cotes=20, **options):
        """Pièce ronde autour d'un axe : profil en (distance, rayon)."""
        u = np.cross(axe, Y if abs(axe[1]) < 0.9 else X)
        u /= np.linalg.norm(u)
        v = np.cross(axe, u)
        t = 2.0 * np.pi * np.arange(cotes) / cotes
        self.peau([[centre + d * axe + r * (np.cos(a) * u + np.sin(a) * v) for a in t]
                   for d, r in profil], zone, **options)

    def poutre(self, sections, zone, arrondi=0.012):
        """Barre à section rectangulaire variable : (centre, large, haut, demi-côtés)."""
        self.peau([[c + p * large + q * haut for p, q in rectangle(a, b, arrondi, 2)]
                   for c, large, haut, a, b in sections], zone)

    def cercle(self, centre, axe, ecart, nombre, **options):
        """Boulons en cercle, têtes dans le sens de l'axe."""
        u = np.cross(axe, Y if abs(axe[1]) < 0.9 else X)
        u /= np.linalg.norm(u)
        v = np.cross(axe, u)
        for a in 2.0 * np.pi * (np.arange(nombre) + 0.5) / nombre:
            self.boulon(centre + ecart * (np.cos(a) * u + np.sin(a) * v), axe, **options)

    def tige(self, a, b, rayon, zone, bouts=0.014):
        """Tige droite avec une rotule à chaque bout."""
        axe = (b - a) / np.linalg.norm(b - a)
        long = np.linalg.norm(b - a)
        self.rond(a, axe, [(0.0, 0.6 * rayon), (0.12 * long, rayon), (0.88 * long, rayon), (long, 0.6 * rayon)],
                  zone, 8)
        for p in (a, b):
            self.rond(p - bouts * Y, Y, [(0.0, 0.5 * bouts), (0.6 * bouts, bouts), (1.4 * bouts, bouts),
                                         (2 * bouts, 0.5 * bouts)], "acier", 8)


def tete(t):
    """Mât, plateau tournant, étoile à trois bras et anneau de levage."""
    # Soufflet du mât.
    plis = [(y, 0.062 if i % 2 else 0.054) for i, y in enumerate(np.linspace(0.54, 0.67, 13))]
    t.rond(0 * Y, Y, [(0.37, 0.060), (0.50, 0.060)], "acier")
    t.rond(0 * Y, Y, plis, "noir")
    t.rond(0 * Y, Y, [(0.505, 0.085), (0.51, 0.095), (0.545, 0.095), (0.55, 0.070)], "tete")
    # Dessous de l'étoile.
    t.rond(0 * Y, Y, [(0.665, 0.075), (0.68, 0.098), (0.71, 0.098), (0.7101, 0.084), (0.74, 0.084),
                      (0.755, 0.125), (0.775, 0.130)], "tete", 24)
    t.cercle(0.71 * Y, -Y, 0.090, 12, rayon=0.005, hauteur=0.034)
    # Corps de l'étoile.
    t.rond(0 * Y, Y, [(0.765, 0.105), (0.775, 0.130), (0.865, 0.130), (0.880, 0.110), (0.8801, 0.075),
                      (0.890, 0.070), (0.8901, 0.034), (0.915, 0.030)], "tete", 24)
    t.cercle(0.880 * Y, Y, 0.092, 12, rayon=0.006)
    # Anneau de levage.
    a = np.linspace(0.0, 2.0 * np.pi, 17)[:-1]
    centre, r = (SOMMET - 0.040) * Y, 0.032
    anneau = [centre + r * (np.cos(x) * X + np.sin(x) * Y) for x in np.append(a, a[0])]
    t.tuyau(anneau, 0.008, "acier", 6, 0.02)

    for k, couleur in enumerate(("rouge", "jaune", "bleu")):
        angle = k * 2.0 * np.pi / 3.0
        e = np.cos(angle) * X - np.sin(angle) * Z
        l = np.sin(angle) * X + np.cos(angle) * Z
        plan = PALES * Y
        # Bras en fourche et axe de battement.
        t.poutre([(plan + d * e, l, Y, a, b) for d, a, b in ((0.08, 0.085, 0.050), (0.17, 0.070, 0.046),
                                                             (0.24, 0.074, 0.048))], "tete")
        t.rond(plan + 0.225 * e - 0.105 * l, l, [(0.0, 0.026), (0.001, 0.034), (0.022, 0.034), (0.0221, 0.040),
                                                 (0.188, 0.040), (0.1881, 0.034), (0.209, 0.034), (0.21, 0.026)],
               "tete", 16)
        # Bras du plateau tournant, puis biellette de pas à la couleur de la pale.
        bas = 0.527 * Y + 0.165 * e + 0.150 * l
        t.poutre([(0.527 * Y + 0.06 * e, l, Y, 0.045, 0.018), (0.527 * Y + 0.12 * e + 0.08 * l, l, Y, 0.032, 0.016),
                  (bas, l, Y, 0.020, 0.013)], "tete", 0.006)
        haut = plan - 0.045 * Y + 0.21 * e + 0.150 * l
        t.tige(bas + 0.02 * Y, haut, 0.010, couleur)
    # Compas d'entraînement du plateau.
    for signe in (1.0, -1.0):
        genou = 0.61 * Y + signe * (-0.135 * X + 0.05 * Z)
        for p, w in ((0.70 * Y + signe * -0.085 * X, 0.018), (0.53 * Y + signe * -0.090 * X, 0.018)):
            d = (genou - p) / np.linalg.norm(genou - p)
            cote = np.cross(d, Y)
            cote /= np.linalg.norm(cote)
            t.poutre([(p, cote, np.cross(cote, d), w, 0.007), (genou, cote, np.cross(cote, d), 0.012, 0.007)],
                     "tete", 0.004)


def manchon(t):
    """Manchon de pale : carter de roulements, tube, chape à deux axes."""
    t.rond(0 * X, X, [(0.205, 0.040), (0.23, 0.052), (0.27, 0.058), (0.2701, 0.076), (0.290, 0.076),
                      (0.2901, 0.066), (0.395, 0.066), (0.3951, 0.078), (0.415, 0.078), (0.4151, 0.062),
                      (0.50, 0.050), (0.60, 0.044), (0.795, 0.044), (0.80, 0.054), (0.825, 0.054)], "tete", 24)
    t.cercle(0.290 * X, X, 0.071, 12, rayon=0.005, hauteur=0.007)
    t.cercle(0.415 * X, X, 0.071, 12, rayon=0.005, hauteur=0.007)
    t.rond(0 * X, X, [(0.735, 0.0445), (0.7351, 0.046), (0.75, 0.046), (0.7501, 0.0445)], "blanc", 24)
    # Levier de pas.
    t.poutre([(0.34 * X, X, Y, 0.035, 0.030), (0.31 * X - 0.02 * Y + 0.09 * Z, X, Y, 0.026, 0.018),
              (0.21 * X - 0.040 * Y + 0.150 * Z, X, Y, 0.018, 0.012)], "tete", 0.006)
    # Chape : trois paires de plaques traversées par deux axes.
    for y in (-0.040, 0.0, 0.040):
        t.poutre([(0.82 * X + y * Y, Z, Y, 0.042, 0.008), (0.86 * X + y * Y, Z, Y, 0.046, 0.008),
                  (0.955 * X + y * Y, Z, Y, 0.040, 0.008)], "tete", 0.004)
    for z in (-0.024, 0.024):
        t.rond(CHAPE * X + 0.02 * X + z * Z - 0.068 * Y, Y,
               [(0.0, 0.005), (0.004, 0.009), (0.018, 0.009), (0.0181, 0.013), (0.118, 0.013), (0.1181, 0.009),
                (0.132, 0.009), (0.136, 0.005)], "acier", 10)
    # Amortisseur de traînée posé sur le carter, son ressort et son graisseur.
    base = 0.345 * X + 0.088 * Y
    t.poutre([(base - 0.03 * Y - 0.05 * Z, X, Z, 0.030, 0.014), (base - 0.03 * Y + 0.03 * Z, X, Z, 0.030, 0.014)],
             "tete", 0.004)
    t.rond(base - 0.115 * Z, Z, [(0.0, 0.014), (0.02, 0.020), (0.07, 0.020), (0.0701, 0.027), (0.125, 0.027),
                                 (0.1251, 0.020), (0.15, 0.020)], "tete", 12)
    spires = [(0.15 + 0.006 * i, 0.026 if i % 2 else 0.019) for i in range(11)]
    t.rond(base - 0.115 * Z, Z, [*spires, (0.225, 0.010), (0.235, 0.010)], "acier", 12)
    t.rond(base - 0.02 * Z, Y, [(0.02, 0.012), (0.045, 0.012), (0.0451, 0.016), (0.085, 0.016), (0.0851, 0.019),
                                (0.092, 0.019)], "blanc", 10)
    # Tige vers la chape de la pale voisine.
    a = CHAPE * X + 0.062 * Y + 0.0 * Z
    angle = 2.0 * np.pi / 3.0
    b = CHAPE * (np.cos(angle) * X - np.sin(angle) * Z) + 0.062 * Y
    d = (b - a) / np.linalg.norm(b - a)
    t.tige(a + 0.02 * d, b - 0.02 * d, 0.006, "acier", 0.012)
    for p, s in ((a, 1.0), (b, -1.0)):
        t.rond(p + 0.03 * s * d, s * d, [(0.0, 0.010), (0.10, 0.010), (0.105, 0.007)], "noir", 8)


def pale(t):
    """Pale à profil symétrique, coupée en biais au pied, côté bord de fuite."""
    # Ferrure entre la chape et la pale.
    for y in (-0.020, 0.020):
        t.poutre([(0.845 * X + y * Y, Z, Y, 0.034, 0.010), (0.95 * X + y * Y, Z, Y, 0.036, 0.010),
                  (1.13 * X + 0.6 * y * Y - 0.012 * Z, Z, Y, 0.046, 0.005)], "tete", 0.004)
        for x in (0.985, 1.025, 1.065, 1.105):
            for z in (-0.028, 0.012):
                # La ferrure s'amincit vers la pale.
                dessus = np.interp(x, [0.95, 1.13], [0.030, 0.017])
                t.boulon(x * X + z * Z + np.sign(y) * dessus * Y, np.sign(y) * Y, 0.006, 0.005)
    # Contour du profil, du bord de fuite au bord d'attaque et retour.
    n = 15
    s = 0.5 * (1.0 - np.cos(np.pi * np.arange(n) / (n - 1)))
    e = 5.0 * EPAISSEUR * (0.2969 * np.sqrt(s) - 0.126 * s - 0.3516 * s ** 2 + 0.2843 * s ** 3 - 0.1036 * s ** 4)
    dessus = list(zip(s[::-1], e[::-1]))
    profil = dessus + [(a, -b) for a, b in zip(s[1:-1], e[1:-1])]
    sections = []
    for x in (PIED, 1.06, PLEINE, 1.6, 2.2, 2.9, 3.6, 4.3, 4.9, 5.07, BOUT):
        fuite = np.interp(x, [PIED, 1.06, PLEINE], [-0.075, -0.080, BORD_FUITE])
        corde = BORD_ATTAQUE - fuite
        epais = (BORD_ATTAQUE - BORD_FUITE) * np.interp(x, [PIED, PLEINE, 5.07, BOUT], [0.75, 1.0, 1.0, 0.55])
        # Vrillage : le pied est plus incidé que le bout.
        v = np.radians(np.interp(x, [PIED, BOUT], [6.0, 0.0]))
        points = []
        for a, b in profil:
            z, y = BORD_ATTAQUE - a * corde, b * epais
            points.append((x, y * np.cos(v) + z * np.sin(v), z * np.cos(v) - y * np.sin(v)))
        sections.append(points)
    t.peau(sections, "pale")
    # Petite barre qui tient l'angle du pied.
    t.tige(0.96 * X - 0.045 * Z, 1.20 * X - 0.165 * Z - 0.012 * Y, 0.005, "acier", 0.008)


# Pale et son bout. Armée de terre : olive et rouge, d'après BEJ au musée de Dax.
PALES_CIVILES = (45, 49, 45), (196, 156, 34)
PALES_ARMEE = (68, 68, 54), (124, 34, 30)


def texture(chemin, couleurs=PALES_CIVILES):
    """Dessine rotor.png. Teintes choisies à l'oeil d'après les photos."""
    alea = np.random.default_rng(1020)
    image = np.zeros((TAILLE, TAILLE, 3), np.float32)
    teintes = {"pale": couleurs[0], "tete": (62, 68, 75), "acier": (112, 113, 112), "noir": (26, 26, 27),
               "rouge": (138, 30, 28), "jaune": (188, 140, 30), "bleu": (52, 92, 128), "blanc": (172, 170, 160)}
    for nom, (x, y, w, h) in ZONES.items():
        c = np.ones((h, w, 1), np.float32) * np.array(teintes[nom], np.float32)
        ombre = 1.0 + 0.05 * bruit(alea, h, w, 4, 16, 48)
        if nom in ("tete", "rouge", "jaune", "bleu"):
            # Graisse par plaques et écaillures.
            gras = np.clip(0.5 + 0.3 * bruit(alea, h, w, 24, 64), 0.0, 1.0)
            ombre = ombre * (1.08 - 0.20 * gras)
            c = np.where((bruit(alea, h, w, 3) > 2.4)[..., None], c + 50, c)
        if nom == "pale":
            u = np.abs(np.linspace(-1.0, 1.0, w))[None, :]      # 0 au bord d'attaque
            rayon = np.linspace(BOUT, PIED, h)[:, None]
            # Bord d'attaque usé jusqu'au métal, surtout vers le bout.
            nu = np.clip((0.10 + 0.05 * bruit(alea, h, w, 6, 20) - u) / 0.04, 0.0, 1.0)
            nu = (nu * np.clip((rayon - 1.6) / 2.0, 0.0, 1.0))[..., None]
            c = c * (1 - 0.6 * nu) + np.array((120, 120, 116)) * 0.6 * nu
            # Joints des caissons du bord de fuite.
            for r in np.arange(1.45, 4.95, 0.35):
                ombre = np.where((np.abs(rayon - r) < 0.003) & (u > 0.35), ombre * 0.72, ombre)
            c = np.where(rayon[..., None] > 4.97, np.array(couleurs[1]), c)
        image[y:y + h, x:x + w] = c * ombre[..., None]
    Image.fromarray(np.clip(image, 0, 255).astype(np.uint8)).save(chemin, optimize=True)


def disque_armee(dossier):
    """Plans flous du rotor lancé : le jaune des bouts passe au rouge."""
    a = np.asarray(Image.open(dossier / "mainrotor.png").convert("RGBA")).astype(np.float32)
    jaune = a[..., 0] - a[..., 2] > 50
    clarte = a[..., :3].mean(-1, keepdims=True) / 133.0     # 133 : clarté moyenne du jaune
    a[..., :3] = np.where(jaune[..., None], np.array(PALES_ARMEE[1]) * clarte, a[..., :3])
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(
        dossier / "mainrotor-armeedeterre.png", optimize=True)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    texture(dossier / "rotor.png")
    texture(dossier / "rotor-armeedeterre.png", PALES_ARMEE)
    disque_armee(dossier)
    pieces = {"tete": tete, "bras": manchon, "pale": pale}
    n = {}
    for nom, dessiner in pieces.items():
        t = Rotor()
        dessiner(t)
        p = np.concatenate(t.points)
        if nom == "tete":
            assert abs(p[:, 1].max() - SOMMET) < 0.005, p[:, 1].max()
        if nom == "pale":
            assert abs(p[:, 0].max() - BOUT) < 0.005, p[:, 0].max()
        n[nom] = t.ecrire(dossier / f"rotor-{nom}.glb", "rotor.png")
    print("rotor, triangles :", n)


if __name__ == "__main__":
    main()

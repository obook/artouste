#!/usr/bin/env python3
"""Texture du Centre Pompidou : façades dessinées et photo IGN du toit.

Les flancs et le toit d'origine n'ont qu'un ou deux pixels par mètre. Les façades
est, nord et sud sont redessinées en mètres : ossature blanche, travées de 12,9 m,
étages de 7 m. Conduits et cages rouges suivent leur place sur l'orthophoto.

Module utilisé par pompidou.py. Seul, il écrit la texture pour la regarder :
    pompidou_texture.py sortie.jpg

Données : IGN Géoplateforme (BD ORTHO), Licence Ouverte Etalab 2.0.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import io
import math
import sys

import numpy as np
from PIL import Image

from asseoir_ac import RACINE, metres_par_degre
from lidar import services

SOURCE = RACINE / 'assets/models/monuments/paris/Texture01.png'
LON, LAT, CAP = 2.352276, 48.860645, 110.3
X0, X1, Z0, Z1, HAUT = -76.5, 92.5, -48.0, 14.5, 47.2     # emprise réelle du bâtiment
SOL = 5.0            # niveau de la rue au-dessus de la base du modèle
ETAGE = 7.0
TRAVEE = (X1 - X0) / 13

# Zones de l'image, en pixels : x, y, largeur, hauteur.
TAILLE = (2048, 1664)
ORIGINE = (0, 0, 512, 512)
TOIT = (512, 0, 1536, 512)
EST = (0, 520, 2048, 568)
NORD = (0, 1096, 752, 568)
SUD = (760, 1096, 752, 568)

BLANC, VITRE, OMBRE = (214, 216, 214), (62, 76, 88), (38, 43, 48)
BLEU, VERT, ROUGE, JAUNE = (62, 118, 160), (38, 124, 84), (176, 44, 40), (206, 160, 46)


class Facade:
    """Dessin en mètres, y vers le haut, deux fois plus fin que l'image finale."""

    def __init__(self, a, b, zone):
        self.a, self.zone = a, zone
        self.l, self.h = 2 * zone[2], 2 * zone[3]
        self.kx, self.ky = self.l / (b - a), self.h / HAUT
        self.im = np.zeros((self.h, self.l, 3), float)
        self.im[:] = OMBRE

    def _cadre(self, x0, x1, y0, y1):
        i0, i1 = (int(round((x - self.a) * self.kx)) for x in (x0, x1))
        j0, j1 = (int(round((HAUT - y) * self.ky)) for y in (y1, y0))
        i1, j1 = max(i1, i0 + 1), max(j1, j0 + 1)
        return tuple(int(np.clip(v, 0, m)) for v, m in
                     ((i0, self.l), (i1, self.l), (j0, self.h), (j1, self.h)))

    def plein(self, x0, x1, y0, y1, couleur):
        i0, i1, j0, j1 = self._cadre(x0, x1, y0, y1)
        self.im[j0:j1, i0:i1] = couleur

    def tube(self, x0, x1, y0, y1, couleur, debout=True):
        """Cylindre : clair au centre, sombre aux bords."""
        i0, i1, j0, j1 = self._cadre(x0, x1, y0, y1)
        n = i1 - i0 if debout else j1 - j0
        t = np.linspace(-1, 1, n + 2)[1:-1]
        f = .45 + .7 * np.sqrt(1 - (.85 * t + .15) ** 2)
        f = f[None, :, None] if debout else f[:, None, None]
        self.im[j0:j1, i0:i1] = np.array(couleur) * f

    def barre(self, x0, y0, x1, y1, e, couleur):
        """Tirant oblique d'épaisseur e."""
        i0, i1, j0, j1 = self._cadre(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1))
        J, I = np.mgrid[j0:j1, i0:i1]
        x, y = I / self.kx + self.a, HAUT - J / self.ky
        d = np.abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) / math.hypot(x1 - x0, y1 - y0)
        self.im[j0:j1, i0:i1][d < e / 2] = couleur

    def vitrage(self, x0, x1, pas=1.6):
        """Panneaux vitrés, allèges et nez de plancher sur toute la hauteur."""
        alea = np.random.default_rng(4)
        y = SOL - ETAGE
        while y < HAUT:
            n = max(1, int(round((x1 - x0) / pas)))
            for k in range(n):
                a, b = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                for bas, haut in ((.9, 3.4), (3.5, 6.1)):
                    c = np.array(VITRE) * (1 + alea.normal(0, .16))
                    self.plein(a + .07, b - .07, y + bas, y + haut, np.clip(c, 0, 255))
            self.plein(x0, x1, y + 6.2, y + 7.0, (112, 118, 120))
            y += ETAGE

    def ossature(self, poteaux, croix=True):
        """Poteaux, poutres de plancher et croix de Saint-André."""
        for y in np.arange(SOL, HAUT, ETAGE):
            self.tube(poteaux[0], poteaux[-1], y - .35, y + .35, BLANC, debout=False)
            if croix:
                for a, b in zip(poteaux, poteaux[1:]):
                    self.barre(a, y, b, y + ETAGE, .22, BLANC)
                    self.barre(a, y + ETAGE, b, y, .22, BLANC)
        for x in poteaux:
            self.tube(x - .45, x + .45, 0, HAUT, BLANC)
        self.tube(poteaux[0], poteaux[-1], HAUT - .9, HAUT, BLANC, debout=False)

    def image(self):
        im = Image.fromarray(np.uint8(np.clip(self.im, 0, 255)))
        return im.resize(self.zone[2:], Image.LANCZOS)


def facade_est():
    """Rue du Renard : conduits debout devant l'ossature."""
    f = Facade(X0, X1, EST)
    f.vitrage(X0, X1)
    f.ossature([X0 + k * TRAVEE for k in range(14)])
    # Départs de gaines à chaque étage, derrière les conduits.
    for n, y in enumerate(np.arange(SOL + 4.6, HAUT - 2, ETAGE)):
        for a, b in ((-75, -58), (-39, -4), (2, 38), (66, 91)):
            f.tube(a + n % 3, b - n % 2, y, y + .9, BLEU, debout=False)
    # Conduits d'air bleus, groupés comme sur l'orthophoto.
    for a, n, d in ((-75.5, 5, 2.3), (-62, 2, 2.0), (-39, 5, 2.3), (-24, 4, 2.4), (-9, 3, 2.1),
                    (2.5, 4, 2.3), (16, 4, 2.3), (30, 4, 2.2), (67, 4, 2.4), (80, 5, 2.2)):
        for k in range(n):
            x, bas = a + k * (d + .25), SOL + ETAGE * ((k * 2 + n) % 3) * .5
            f.tube(x, x + d, bas, HAUT, BLEU)
            for y in np.arange(bas, HAUT, ETAGE / 2):      # brides
                f.tube(x - .08, x + d + .08, y, y + .22, (44, 98, 142))
    # Eau en vert, électricité en jaune.
    for x in (57.6, 58.8, 60.0, 61.2, 62.4, 63.6, -13.2, -12.2, 13.0, 14.1):
        f.tube(x, x + .8, 0, HAUT, VERT)
    for x in (-27.0, 11.8, 27.0, 65.2, 78.6):
        f.tube(x, x + .7, 0, HAUT, JAUNE)
        for y in np.arange(SOL + 1, HAUT - 3, ETAGE):
            f.plein(x - .6, x + 1.4, y, y + 2.4, JAUNE)
    # Cages rouges des monte-charge et des ascenseurs.
    for a, b in ((-56, -53.2), (-49.5, -41), (41, 50), (53.8, 56.6)):
        f.plein(a, b, 0, HAUT, (104, 28, 28))
        for y in np.arange(SOL - ETAGE, HAUT, ETAGE):
            f.plein(a + .3, b - .3, y + .8, y + 6.3, ROUGE)
            f.plein(a + .8, b - .8, y + 3.2, y + 5.6, (70, 34, 36))
        n = max(1, round((b - a) / 2.8))
        for k in range(n + 1):
            x = a + (b - a) * k / n
            f.tube(x - .16, x + .16, 0, HAUT, (196, 70, 62))
    return f.image()


def facade_pignon(zone):
    """Pignons nord et sud : verre, galerie ouverte de 6 m à chaque bout."""
    f = Facade(Z0, Z1, zone)
    f.vitrage(Z0 + 6.4, Z1 - 7.5)
    f.ossature([Z0 + .5, Z0 + 6.4])
    f.ossature([Z1 - 7.5, Z1 - .5])
    f.ossature(list(np.linspace(Z0 + 6.4, Z1 - 7.5, 5)), croix=False)
    # Contreventement des travées du milieu.
    p = np.linspace(Z0 + 6.4, Z1 - 7.5, 5)
    for y in np.arange(SOL, HAUT, 2 * ETAGE):
        for a, b in ((p[0], p[1]), (p[3], p[4])):
            f.barre(a, y, b, y + 2 * ETAGE, .3, BLANC)
            f.barre(a, y + 2 * ETAGE, b, y, .3, BLANC)
    # Conduits du côté de la rue du Renard.
    for k, c in enumerate((BLEU, BLEU, VERT)):
        f.tube(Z0 + 1.3 + 1.6 * k, Z0 + 2.6 + 1.6 * k, 0, HAUT, c)
    return f.image()


def photo_toit():
    """Orthophoto tournée dans le repère du bâtiment."""
    demi, cote = 105.0, 2048
    mx, mz = metres_par_degre('paris')
    photo = services.telecharger_ortho(
        (LAT - demi / mz, LON - demi / mx, LAT + demi / mz, LON + demi / mx), cote, cote)
    if isinstance(photo, (bytes, bytearray)):
        photo = Image.open(io.BytesIO(photo))
    elif isinstance(photo, np.ndarray):
        photo = Image.fromarray(photo)
    a, e = math.radians(CAP), cote / (2 * demi)
    c, s = math.cos(a), math.sin(a)
    kx, kz = (X1 - X0) / TOIT[2], (Z1 - Z0) / TOIT[3]
    return photo.convert('RGB').transform(
        TOIT[2:], Image.AFFINE,
        (e * c * kx, -e * s * kz, e * (X0 * c - Z0 * s + demi),
         e * s * kx, e * c * kz, e * (X0 * s + Z0 * c + demi)), Image.BICUBIC)


def uv(zone, u, v):
    """Coordonnées AC3D d'un point de la zone ; u et v de 0 à 1, v vers le bas."""
    x, y, l, h = zone
    u, v = min(max(u, 0), 1), min(max(v, 0), 1)
    return ((x + .5 + u * (l - 1)) / TAILLE[0], 1 - (y + .5 + v * (h - 1)) / TAILLE[1])


def ecrire(chemin):
    im = Image.new('RGB', TAILLE, OMBRE)
    for zone, contenu in ((ORIGINE, Image.open(SOURCE).convert('RGB').resize(ORIGINE[2:])),
                          (TOIT, photo_toit()), (EST, facade_est()),
                          (NORD, facade_pignon(NORD)), (SUD, facade_pignon(SUD))):
        im.paste(contenu, zone[:2])
    im.save(chemin, quality=90)


if __name__ == '__main__':
    ecrire(sys.argv[1])

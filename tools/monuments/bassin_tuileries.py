#!/usr/bin/env python3
"""Construit le bassin octogonal des Tuileries : margelle, eau et jet.

Les huit coins sont relevés sur l'orthophoto. Le jet est fait de plans croisés à
texture ajourée, comme le treillis de la tour Eiffel. Le relief IGN y dessine une
bosse de 13 m : passer corriger_relief.py.

Usage :
    bassin_tuileries.py bassin_tuileries-ba.ac      (écrit aussi bassin_tuileries.png)

Affiche la ligne de monuments.txt.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

from asseoir_ac import metres_par_degre
from cour_louvre import ecrire_ac

LON, LAT = 2.32416, 48.86455
SOL = 32.1                          # altitude du jardin autour du bassin
# Coins de l'eau, en mètres est et sud de (LON, LAT).
COINS = ((.5, -31), (23.7, -20.5), (31.9, 5.3), (21.4, 28), (-3.8, 36.6), (-27.3, 25.5),
         (-35.3, .5), (-25, -22.5))
JET = (-.9, 3.2)
MARGELLE, HAUT_MARGELLE, HAUT_EAU, ENFOUI = 1.1, .55, .30, 1.0
LARGEUR_JET, HAUTEUR_JET, PLANS = 5.0, 12.0, 3

COTE = 256                          # trois cases : eau, pierre, jet


def dessiner_texture(chemin):
    alea = np.random.default_rng(11)
    im = np.zeros((COTE, 3 * COTE, 4))
    im[..., 3] = 255
    y, x = np.mgrid[0:COTE, 0:COTE] / COTE
    # Rides courtes et irrégulières, qui accrochent le reflet du ciel.
    rides = gaussian_filter(alea.normal(size=(COTE, COTE)), (.7, 2.2), mode='wrap')
    reflet = np.clip(rides / rides.std() * .16 + .22, 0, 1)[..., None]
    im[:, :COTE, :3] = np.array([72, 98, 94]) * (1 - reflet) + np.array([142, 166, 176]) * reflet
    im[:, COTE:2 * COTE, :3] = np.array([206, 198, 184]) + alea.normal(0, 6, (COTE, COTE, 1))
    # Jet : colonne serrée, puis panache qui retombe en gouttes.
    h = 1 - y
    ecart = np.abs(x - .5)
    largeur = .10 + .26 * h ** 1.8
    densite = 1.25 - ecart / largeur - .55 * np.clip((h - .8) / .2, 0, 1)
    gouttes = alea.random((COTE // 4, COTE // 4)).repeat(4, 0).repeat(4, 1)
    im[:, 2 * COTE:, :3] = np.array([232, 240, 244])
    im[:, 2 * COTE:, 3] = np.where(densite > .75 * gouttes + .12, 255, 0)
    Image.fromarray(np.uint8(np.clip(im, 0, 255)), 'RGBA').save(chemin)


def main():
    sortie = Path(sys.argv[1])
    eau = np.array(COINS, float)
    milieu = eau.mean(0)
    bord = eau + MARGELLE * (eau - milieu) / np.linalg.norm(eau - milieu, axis=1)[:, None]
    points, faces = [], []

    def face(sommets, case, uvs):
        faces.append([])
        for p, (u, v) in zip(sommets, uvs):
            faces[-1].append((len(points), (case + .01 + .98 * u) / 3, .01 + .98 * v))
            points.append(p)

    n = len(eau)
    face([(x, HAUT_EAU, z) for x, z in eau[::-1]], 0, [(x / 80 + .5, z / 80 + .5) for x, z in eau[::-1]])
    for i in range(n):
        a, b, c, d = eau[i], eau[(i + 1) % n], bord[(i + 1) % n], bord[i]
        carre = ((0, 0), (1, 0), (1, 1), (0, 1))
        face([(d[0], HAUT_MARGELLE, d[1]), (a[0], HAUT_MARGELLE, a[1]), (b[0], HAUT_MARGELLE, b[1]),
              (c[0], HAUT_MARGELLE, c[1])], 1, carre)
        face([(c[0], -ENFOUI, c[1]), (d[0], -ENFOUI, d[1]), (d[0], HAUT_MARGELLE, d[1]),
              (c[0], HAUT_MARGELLE, c[1])], 1, carre)
        face([(a[0], HAUT_EAU - .1, a[1]), (b[0], HAUT_EAU - .1, b[1]), (b[0], HAUT_MARGELLE, b[1]),
              (a[0], HAUT_MARGELLE, a[1])], 1, carre)
    for k in range(PLANS):
        a = math.pi * k / PLANS
        dx, dz = LARGEUR_JET / 2 * math.cos(a), LARGEUR_JET / 2 * math.sin(a)
        x, z, h = *JET, HAUT_EAU + HAUTEUR_JET
        face([(x - dx, HAUT_EAU, z - dz), (x + dx, HAUT_EAU, z + dz), (x + dx, h, z + dz), (x - dx, h, z - dz)],
             2, ((0, 0), (1, 0), (1, 1), (0, 1)))

    dessiner_texture(sortie.with_name('bassin_tuileries.png'))
    ecrire_ac(sortie, 'bassin_tuileries.png', points, faces)
    p = np.array(points)
    c = (p.min(0) + p.max(0)) / 2
    mx, mz = metres_par_degre('paris')
    print('%.6f %.6f %.2f 0 1 1 0 paris/bassin_tuileries-ba.ac Bassin des Tuileries'
          % (LON + c[0] / mx, LAT - c[2] / mz, SOL - ENFOUI))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Refait un immeuble BD TOPO accolé à un monument, rogné au ras de celui-ci.

Les emprises BD TOPO mordent parfois sur un monument, ou portent sa hauteur. Le
modèle produit remplace l'immeuble : posé avec un petit rayon de dégagement, il
efface l'original et prend sa place.

Usage :
    immeuble_accole.py carte lon lat hauteur paris/monument.ac sortie.ac

L'immeuble est celui dont les sommets ont leur moyenne au plus près de (lon, lat).
Hauteur en mètres. Affiche la position et le rayon à mettre dans monuments.txt,
puis asseoir_ac.py ajuste l'altitude.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt

from asseoir_ac import RACINE, lire_modele, lire_pose, metres_par_degre

PAS = 0.2            # finesse du masque du monument, en mètres
JEU = 0.4            # mètres laissés entre l'immeuble et le monument
MODULE = 25.0        # largeur de façade couverte par la texture
FACADE = (0.28, 0.41, 0.0, 0.098)      # u0, u1, v0, v1 dans Texture01.png
TOIT = (0.30, 0.35, 0.105, 0.125)


def emprises(carte):
    """Toutes les emprises BD TOPO de la carte, en longitude et latitude."""
    d = open(RACINE / 'assets/terrain' / carte / 'buildings.bin', 'rb').read()
    version, n = struct.unpack_from('<II', d, 4)
    assert d[:4] == b'ABLD' and version == 2, 'buildings.bin inattendu'
    tous, o = [], 12
    for _ in range(n):
        k = struct.unpack_from('<ffBH', d, o)[3]
        tous.append(np.frombuffer(d, '<f4', 2 * k, o + 11).reshape(k, 2).astype(float))
        o += 11 + 8 * k
    return tous


def emprise(carte, lon, lat, mx, mz):
    """Emprise la plus proche, en mètres est et sud depuis (lon, lat)."""
    return min((np.c_[(p[:, 0] - lon) * mx, (lat - p[:, 1]) * mz] for p in emprises(carte)),
               key=lambda q: np.hypot(*q.mean(0)))


def aire(p):
    q = np.roll(p, 1, 0)
    return float(np.sum(q[:, 0] * p[:, 1] - p[:, 0] * q[:, 1]) / 2)


def simplifier(p, tolerance):
    """Douglas-Peucker sur une ligne ouverte."""
    if len(p) < 3:
        return p
    d = p[-1] - p[0]
    n = np.hypot(*d)
    v = p - p[0]
    e = np.abs(d[0] * v[:, 1] - d[1] * v[:, 0]) / n if n > 1e-6 else np.hypot(*v.T)
    k = int(e.argmax())
    if e[k] <= tolerance:
        return p[[0, -1]]
    return np.vstack([simplifier(p[:k + 1], tolerance)[:-1], simplifier(p[k:], tolerance)])


def rogner(contour, triangles):
    """Repousse au bord du monument la partie du contour qui tombe dedans."""
    demi = np.abs(contour).max() + 10
    n = int(2 * demi / PAS)
    masque = Image.new('1', (n, n))
    dessin = ImageDraw.Draw(masque)
    for t in triangles:
        dessin.polygon([tuple((q + demi) / PAS) for q in t], fill=1)
    dehors = distance_transform_edt(~np.asarray(masque)) * PAS > JEU
    proche = distance_transform_edt(~dehors, return_distances=False, return_indices=True)
    points = []
    for a, b in zip(contour, np.roll(contour, -1, 0)):
        k = max(1, int(np.hypot(*(b - a)) / 0.5))
        points += [a + (b - a) * i / k for i in range(k)]
    sortie = []
    for p in points:
        j, i = (int(v) for v in ((p + demi) / PAS)[::-1])
        if not dehors[j, i]:
            p = np.array([proche[1][j, i] + .5, proche[0][j, i] + .5]) * PAS - demi
        sortie.append(p)
    sortie = np.array(sortie)
    loin = int(np.hypot(*(sortie - sortie[0]).T).argmax())
    ligne = np.vstack([simplifier(sortie[:loin + 1], 0.4)[:-1],
                       simplifier(np.vstack([sortie[loin:], sortie[:1]]), 0.4)[:-1]])
    return ligne if aire(ligne) > 0 else ligne[::-1]


def main():
    carte, lon, lat, hauteur, monument, sortie = sys.argv[1:7]
    lon, lat, hauteur = float(lon), float(lat), float(hauteur)
    mx, mz = metres_par_degre(carte)
    contour = emprise(carte, lon, lat, mx, mz)

    # Empreinte au sol du monument, dans le même repère.
    mlon, mlat, cap, ech, _ = lire_pose(carte, monument)
    lignes = open(RACINE / 'assets/models/monuments' / monument, errors='replace').read().split('\n')
    _, sommets, surfaces = lire_modele(lignes)
    c = (sommets.min(0) + sommets.max(0)) / 2
    a, x, z = math.radians(cap), ech * (sommets[:, 0] - c[0]), ech * (sommets[:, 2] - c[2])
    plan = np.c_[x * math.cos(a) - z * math.sin(a) + (mlon - lon) * mx,
                 x * math.sin(a) + z * math.cos(a) + (lat - mlat) * mz]
    p = rogner(contour, [plan[s] for s in surfaces if len(s) > 2])
    bas, haut = p.min(0), p.max(0)
    centre = (bas + haut) / 2
    p = p - centre

    # Aire positive avec z vers le sud : l'intérieur est à droite du parcours vu de dessus.
    n = len(p)
    u0, u1, v0, v1 = FACADE
    points = [(q[0], hauteur, q[1]) for q in p]
    faces = []
    for i in range(n):
        d = p[(i + 1) % n] - p[i]
        nb = max(1, round(float(np.hypot(*d)) / MODULE))
        ub = u0 + (u1 - u0) * min(1.0, float(np.hypot(*d)) / nb / MODULE)
        for m in range(nb):
            q0, q1, k = p[i] + d * m / nb, p[i] + d * (m + 1) / nb, len(points)
            points += [(q0[0], 0, q0[1]), (q1[0], 0, q1[1]),
                       (q1[0], hauteur, q1[1]), (q0[0], hauteur, q0[1])]
            faces.append([(k + 3, u0, v1), (k + 2, ub, v1), (k + 1, ub, v0), (k, u0, v0)])
    tu0, tu1, tv0, tv1 = TOIT
    t = (p - p.min(0)) / np.ptp(p, 0)
    faces.append([(i, tu0 + (tu1 - tu0) * t[i][0], tv0 + (tv1 - tv0) * t[i][1])
                  for i in range(n)][::-1])

    P = np.array(points)
    for f in faces:
        q = P[[r[0] for r in f]]
        normale = sum(np.cross(q[k], q[(k + 1) % len(q)]) for k in range(len(q)))
        if f is faces[-1]:
            assert normale[1] > 0, 'toit à l\'envers'

    texte = ['AC3Db', 'MATERIAL "blanc" rgb 1 1 1  amb 1 1 1  emis 0 0 0  spec 0 0 0  shi 0  trans 0',
             'OBJECT world', 'kids 1', 'OBJECT poly', 'name "immeuble"', 'texture "Texture01.png"',
             'numvert %d' % len(points)]
    texte += ['%.3f %.3f %.3f' % q for q in points] + ['numsurf %d' % len(faces)]
    for f in faces:
        texte += ['SURF 0x20', 'mat 0', 'refs %d' % len(f)] + ['%d %.5f %.5f' % r for r in f]
    open(sortie, 'w').write('\n'.join(texte + ['kids 0', '']))
    print('position %.6f %.6f, rayon %d, aire %.0f m2 au lieu de %.0f'
          % (lon + centre[0] / mx, lat - centre[1] / mz,
             math.ceil(np.hypot(*(contour.mean(0) - centre))) + 1, abs(aire(p)), abs(aire(contour))))


if __name__ == '__main__':
    main()

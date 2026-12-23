#!/usr/bin/env python3
"""Complète le corps d'église générique pour Saint-Eustache.

Le modèle est ouvert à l'ouest et n'a pas de tour. Le mur est fermé, la tour
nord-ouest est ajoutée à sa place dans le LiDAR HD, et les arcs-boutants que
traversent les immeubles accolés au chevet sont retirés.

Usage, avant asseoir_ac.py :
    saint_eustache.py corp_cathedrale-ba.ac sortie.ac

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys

import numpy as np

from asseoir_ac import lire_modele, pieces

# Repère de l'église : l le long de la nef vers l'est, t vers le sud, en mètres
# depuis le centre. La nef est tournée de 8,6 degrés dans le fichier.
AXE = math.radians(-8.6)
OUEST = -41.62
TOUR = (-42.0, -28.2, -20.7, -6.5)      # l0, l1, t0, t1
TOUR_Y = 54.0
ARCS_RETIRES = [(9.5, -18.8), (14.8, -18.8), (19.5, -18.8), (30.0, -15.7),
                (34.4, 8.2), (30.4, 12.6)]

# Portions de texture du modèle : u0, u1, v0, v1.
PORTAIL = (0.0, 0.062, 0.5, 0.61)
ARCADES = (0.083, 0.185, 0.499, 0.589)
ARDOISE = (0.330, 0.336, 0.939, 0.955)


def main():
    source, sortie = sys.argv[1:3]
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    piece = pieces(sommets, surfaces)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    x, z = sommets[:, 0] - centre[0], sommets[:, 2] - centre[2]
    lt = np.c_[x * math.cos(AXE) + z * math.sin(AXE), -x * math.sin(AXE) + z * math.cos(AXE)]

    arcs = {p: (lt[piece == p].min(0) + lt[piece == p].max(0)) / 2
            for p in set(piece) if (piece == p).sum() == 54}
    retires = set()
    for voulu in ARCS_RETIRES:
        p = min(arcs, key=lambda p: np.hypot(*(arcs[p] - voulu)))
        assert np.hypot(*(arcs[p] - voulu)) < 1.5, 'arc-boutant introuvable en %s' % (voulu,)
        retires.add(p)
    assert len(retires) == len(ARCS_RETIRES)

    points = [tuple(p) for p in sommets]
    blocs, k = [], debut + len(sommets) + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        textes = [l.split() for l in lignes[k + 1:k + 1 + len(refs)]]
        if piece[refs[0]] not in retires:
            blocs.append((lignes[d:k], textes))
        k += 1 + len(refs)
    entete = next(e for e, r in blocs if len(r) == 4)

    def ajouter(coins, texture, dehors):
        """Face plane : coins (l, y, t, a, b), a et b de 0 à 1 dans la texture."""
        u0, u1, v0, v1 = texture
        pts = [np.array([l * math.cos(AXE) - t * math.sin(AXE) + centre[0], y,
                         l * math.sin(AXE) + t * math.cos(AXE) + centre[2]])
               for l, y, t, _, _ in coins]
        sens = np.cross(pts[1] - pts[0], pts[2] - pts[0])
        l, y, t = dehors
        vers = (l * math.cos(AXE) - t * math.sin(AXE), y, l * math.sin(AXE) + t * math.cos(AXE))
        refs = []
        for p, (_, _, _, a, b) in zip(pts, coins):
            refs.append([str(len(points)), '%g' % (u0 + a * (u1 - u0)), '%g' % (v0 + b * (v1 - v0))])
            points.append(tuple(p))
        blocs.append((entete, refs if np.dot(sens, vers) > 0 else refs[::-1]))

    # Mur ouest : portail au centre, en deux moitiés symétriques, bas-côtés de part et d'autre.
    ouest = (-1, 0, 0)
    for t0, t1, a0, a1 in ((-11.3, -1.3, 1, 0), (-1.3, 8.7, 0, 1)):
        ajouter([(OUEST, 0, t0, a0, 0), (OUEST, 0, t1, a1, 0),
                 (OUEST, 24.1, t1, a1, 1), (OUEST, 24.1, t0, a0, 1)], PORTAIL, ouest)
    for t0, t1 in ((-18.6, -11.3), (15.4, 8.7)):
        ajouter([(OUEST, 0, t0, 0, 0), (OUEST, 0, t1, .5, 0),
                 (OUEST, 24.1, t1, .5, 1), (OUEST, 17.9, t0, 0, .74)], ARCADES, ouest)

    # Tour : trois étages d'arcades et une terrasse.
    l0, l1, t0, t1 = TOUR
    for a, b, dehors in (((l0, t0), (l0, t1), ouest), ((l1, t0), (l1, t1), (1, 0, 0)),
                         ((l0, t0), (l1, t0), (0, 0, -1)), ((l0, t1), (l1, t1), (0, 0, 1))):
        for etage in range(3):
            y0, y1 = TOUR_Y * etage / 3, TOUR_Y * (etage + 1) / 3
            ajouter([(a[0], y0, a[1], 0, 0), (b[0], y0, b[1], 1, 0),
                     (b[0], y1, b[1], 1, 1), (a[0], y1, a[1], 0, 1)], ARCADES, dehors)
    ajouter([(l0, TOUR_Y, t0, 0, 0), (l1, TOUR_Y, t0, 1, 0),
             (l1, TOUR_Y, t1, 1, 1), (l0, TOUR_Y, t1, 0, 1)], ARDOISE, (0, 1, 0))

    gardes = sorted({int(r[0]) for _, refs in blocs for r in refs})
    numero = {v: i for i, v in enumerate(gardes)}
    texte = lignes[:debut - 1] + ['numvert %d' % len(gardes)]
    texte += ['%g %g %g' % tuple(points[v]) for v in gardes]
    texte.append('numsurf %d' % len(blocs))
    for e, refs in blocs:
        texte += e + ['refs %d' % len(refs)] + ['%d %s %s' % (numero[int(r[0])], *r[1:]) for r in refs]
    open(sortie, 'w').write('\n'.join(texte + ['kids 0', '']))
    g = np.array([points[v] for v in gardes])
    c = (g.min(0) + g.max(0)) / 2 - centre
    print('%d surfaces, centre décalé de x %+.2f z %+.2f' % (len(blocs), c[0], c[2]))


if __name__ == '__main__':
    main()

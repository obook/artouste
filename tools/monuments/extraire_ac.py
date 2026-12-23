#!/usr/bin/env python3
"""Extrait une pièce d'un modèle AC3D, entière ou limitée à un rectangle.

decouper_ac.py coupe par rectangles. Il ne suffit pas quand les bâtiments d'un
même fichier s'imbriquent, comme les barres du campus de Jussieu. Une pièce est
ici un ensemble de surfaces qui se touchent.

Usage :
    extraire_ac.py source.ac sortie.ac x z [x0 x1 z0 z1]

La pièce retenue est celle dont le milieu est le plus proche de (x, z). Mètres
relatifs au centre de la boîte englobante, comme pour decouper_ac.py. Une surface
appartient au rectangle si son centre y tombe.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys

import numpy as np

from asseoir_ac import lire_modele, pieces


def main():
    source, sortie = sys.argv[1:3]
    x, z, *boite = map(float, sys.argv[3:])
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    piece = pieces(sommets, surfaces)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    plan = (sommets - centre)[:, [0, 2]]

    milieux = {p: (plan[piece == p].min(0) + plan[piece == p].max(0)) / 2 for p in set(piece)}
    voulue = min(milieux, key=lambda p: np.hypot(*(milieux[p] - (x, z))))

    x0, x1, z0, z1 = boite or (-np.inf, np.inf, -np.inf, np.inf)
    blocs, k = [], debut + len(sommets) + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        cx, cz = plan[refs].mean(0)
        if piece[refs[0]] == voulue and x0 <= cx <= x1 and z0 <= cz <= z1:
            blocs.append((lignes[d:k + 1], [l.split() for l in lignes[k + 1:k + 1 + len(refs)]]))
        k += 1 + len(refs)

    gardes = sorted({int(r[0]) for _, refs in blocs for r in refs})
    numero = {v: i for i, v in enumerate(gardes)}
    texte = lignes[:debut - 1] + ['numvert %d' % len(gardes)]
    texte += ['%g %g %g' % tuple(sommets[v]) for v in gardes]
    texte.append('numsurf %d' % len(blocs))
    for entete, refs in blocs:
        texte += entete + ['%d %s %s' % (numero[int(r[0])], r[1], r[2]) for r in refs]
    open(sortie, 'w').write('\n'.join(texte + ['kids 0', '']))
    p = plan[gardes]
    m = (p.min(0) + p.max(0)) / 2
    print('%d surfaces, milieu x %.2f z %.2f' % (len(blocs), *m))


if __name__ == '__main__':
    main()

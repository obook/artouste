#!/usr/bin/env python3
"""Ramène l'auvent du palais des congrès à la largeur du bâtiment.

Dans le modèle, il dépasse d'une dizaine de mètres de chaque côté, au-dessus des
rues. Ses bouts sont repliés sur l'emprise BD TOPO, plus étroite vers l'arrière.

Usage, avant toits_photo.py :
    auvent_lafayette.py lafayette-ba.ac sortie.ac

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys

import numpy as np

from asseoir_ac import lire_modele

# Bords du bâtiment relatifs au centre du modèle : x à l'arrière (z = 98 m) et à
# l'avant (z = 131 m) de l'auvent.
ARRIERE, AVANT = 98.0, 131.0
OUEST, EST = (-91.0, -97.0), (92.0, 100.0)


def main():
    source, sortie = sys.argv[1:3]
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, _ = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    x, z = sommets[:, 0] - centre[0], sommets[:, 2] - centre[2]
    t = np.clip((z - ARRIERE) / (AVANT - ARRIERE), 0, 1)
    ouest, est = OUEST[0] + t * (OUEST[1] - OUEST[0]), EST[0] + t * (EST[1] - EST[0])
    auvent = (z > ARRIERE - 1) & (sommets[:, 1] > 12.5) & (sommets[:, 1] < 15.5)
    bouge = auvent & ((x < ouest) | (x > est))
    for i in np.where(bouge)[0]:
        p = sommets[i]
        lignes[debut + i] = '%g %g %g' % (centre[0] + min(max(x[i], ouest[i]), est[i]), p[1], p[2])
    assert bouge.any()
    open(sortie, 'w').write('\n'.join(lignes))
    print('%d points repliés' % bouge.sum())


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Remet chaque bâtiment du quartier de la Défense à sa vraie place.

Le modèle d'origine réunit une quarantaine de bâtiments sur 2 km, décalés de
quelques mètres à 90 m et souvent à une hauteur fausse. defense_poses.txt donne
la pose de chacun, calée sur le LiDAR HD et BD TOPO. Les bâtiments absents de ce
fichier, démolis depuis 2009, ne sont pas repris.

Usage, avant asseoir_ac.py :
    defense.py Defense-ba.ac sortie.ac

Affiche les lignes de monuments.txt : le modèle, puis un dégagement par immeuble
BD TOPO remplacé.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys
from pathlib import Path

import numpy as np

from asseoir_ac import lire_modele, metres_par_degre, pieces
from immeuble_accole import emprises

POSES = Path(__file__).with_name('defense_poses.txt')
CARTE = 'paris'
LON, LAT = 2.2440, 48.8905      # origine des poses


def main():
    source, sortie = sys.argv[1:3]
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    plan = (sommets - centre)[:, [0, 2]]
    poses, immeubles = [], []
    for ligne in open(POSES):
        if ligne.strip() and not ligne.startswith('#'):
            t = ligne.split()
            poses.append(tuple(map(float, t[:9])))
            immeubles += [int(i) for i in t[9].split(',')]

    # Chaque pièce rejoint le bâtiment dont le rectangle la contient.
    piece = pieces(sommets, surfaces)
    monde = np.full_like(sommets, np.nan)
    for p in set(piece):
        w = piece == p
        c = (plan[w].min(0) + plan[w].max(0)) / 2
        for x, z, demi_x, demi_z, est, sud, cap, ech_h, ech_v in poses:
            if abs(c[0] - x) <= demi_x + .5 and abs(c[1] - z) <= demi_z + .5:
                a = math.radians(cap)
                l, m = ech_h * (plan[w][:, 0] - x), ech_h * (plan[w][:, 1] - z)
                monde[w] = np.c_[est + l * math.cos(a) - m * math.sin(a),
                                 sommets[w][:, 1] * ech_v,
                                 sud + l * math.sin(a) + m * math.cos(a)]
                break
    # Base de chaque bâtiment ramenée à zéro.
    for x, z, demi_x, demi_z, *_ in poses:
        w = ~np.isnan(monde[:, 0]) & (np.abs(plan[:, 0] - x) <= demi_x + .5) & \
            (np.abs(plan[:, 1] - z) <= demi_z + .5)
        assert w.any(), 'bâtiment introuvable en %.0f %.0f' % (x, z)
        monde[w, 1] -= monde[w, 1].min()

    garde = ~np.isnan(monde[:, 0])
    numero = np.cumsum(garde) - 1
    blocs, k = [], debut + len(sommets) + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        if garde[refs[0]]:
            textes = [l.split() for l in lignes[k + 1:k + 1 + len(refs)]]
            blocs.append(lignes[d:k + 1] + ['%d %s %s' % (numero[int(t[0])], t[1], t[2]) for t in textes])
        k += 1 + len(refs)
    texte = lignes[:debut - 1] + ['numvert %d' % garde.sum()]
    texte += ['%.3f %.3f %.3f' % tuple(p) for p in monde[garde]]
    texte += ['numsurf %d' % len(blocs)] + [l for b in blocs for l in b] + ['kids 0', '']
    open(sortie, 'w').write('\n'.join(texte))

    mx, mz = metres_par_degre(CARTE)
    v = monde[garde]
    c = (v.min(0) + v.max(0)) / 2
    print('%.6f %.6f 0 0 1 1 0 paris/defense-ba.ac Quartier de la Défense'
          % (LON + c[0] / mx, LAT - c[2] / mz))
    tous = emprises(CARTE)
    for i in sorted(set(immeubles)):
        lon, lat = tous[i].mean(0)
        print('%.6f %.6f 0 0 1 1 1 - Immeuble remplacé' % (lon, lat))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Sépare la colonnade du Palais Bourbon et allonge son escalier.

Le terrain LiDAR contient le vrai escalier : il monte de 34 à 38,5 m sur 12 m.
Celui du modèle, plus court et plus bas, restait dessous. La colonnade demande
aussi une échelle verticale plus forte que le reste du palais.

Usage, sur le palais issu de decouper_ac.py et avant asseoir_ac.py :
    colonnade_assemblee.py palais.ac reste.ac colonnade.ac

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys

import numpy as np

from asseoir_ac import lire_modele, pieces

# Coin de la colonnade opposé à la Seine et coin côté Seine, relatifs au centre.
BOITE_X, BOITE_Z = (25.0, 83.5), (-71.5, -14.0)
LONGUEUR_M = 14.6    # marches, au lieu de 8,9
PIED_Y = -1.2        # bas des marches, au lieu de 0,41
SOUS_SOL_Y = -3.4     # bas des murs, au lieu de -0,40


def ecrire(chemin, lignes, debut, sommets, surfaces, garder):
    """Recopie le modèle avec les seuls sommets gardés et leurs surfaces."""
    numero = np.cumsum(garder) - 1
    sortie = lignes[:debut - 1] + ['numvert %d' % garder.sum()]
    sortie += ['%g %g %g' % tuple(p) for p in sommets[garder]]
    blocs, k = [], debut + len(sommets) + 1
    for refs in surfaces:
        entete = []
        while not lignes[k].startswith('refs'):
            entete.append(lignes[k])
            k += 1
        textes = [l.split() for l in lignes[k + 1:k + 1 + len(refs)]]
        k += 1 + len(refs)
        if garder[refs[0]]:
            blocs.append(entete + [lignes[k - 1 - len(refs)]] +
                         ['%d %s %s' % (numero[int(t[0])], t[1], t[2]) for t in textes])
    sortie += ['numsurf %d' % len(blocs)] + [l for b in blocs for l in b] + ['kids 0', '']
    open(chemin, 'w').write('\n'.join(sortie))
    return len(blocs)


def main():
    source, reste, colonnade = sys.argv[1:4]
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    piece = pieces(sommets, surfaces)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    x, z = sommets[:, 0] - centre[0], sommets[:, 2] - centre[2]
    dedans = (x > BOITE_X[0]) & (x < BOITE_X[1]) & (z > BOITE_Z[0]) & (z < BOITE_Z[1])
    garder = np.array([dedans[piece == p].all() for p in piece])

    # Le pied des marches est à 0,41 ; sa direction se lit sur un limon.
    pied = garder & (np.abs(sommets[:, 1] - 0.41) < 0.02)
    haut = garder & (np.abs(sommets[:, 1] - 3.59) < 0.02)
    bas = garder & (np.abs(sommets[:, 1] + 0.40) < 0.02)
    assert pied.sum() == 4 and bas.sum() == 8, 'modèle inattendu'
    for k in np.where(pied)[0]:
        ecarts = sommets[haut][:, [0, 2]] - sommets[k][[0, 2]]
        proche = ecarts[np.argmin(np.hypot(*ecarts.T))]
        avance = -proche / np.hypot(*proche) * (LONGUEUR_M - np.hypot(*proche))
        for j in np.where(bas)[0]:
            if np.allclose(sommets[j][[0, 2]], sommets[k][[0, 2]], atol=.05):
                sommets[j][[0, 2]] += avance
        sommets[k][[0, 2]] += avance
        sommets[k][1] = PIED_Y
    sommets[bas, 1] = SOUS_SOL_Y

    n = ecrire(reste, lignes, debut, sommets, surfaces, ~garder)
    m = ecrire(colonnade, lignes, debut, sommets, surfaces, garder)
    assert n + m == len(surfaces)
    for nom, g in (('reste', ~garder), ('colonnade', garder)):
        c = (sommets[g].min(0) + sommets[g].max(0)) / 2 - centre
        print('%-9s centre décalé de x %+.2f z %+.2f' % (nom, c[0], c[2]))


if __name__ == '__main__':
    main()

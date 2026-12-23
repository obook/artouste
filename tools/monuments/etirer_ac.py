#!/usr/bin/env python3
"""Étire un modèle AC3D séparément selon ses trois axes.

monuments.txt n'a qu'une échelle en plan. Cet outil sert aux modèles écrasés, dont
la longueur et la largeur ne demandent pas la même correction.

Usage :
    etirer_ac.py source.ac sortie.ac facteur_x facteur_y facteur_z

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys


def main():
    source, sortie = sys.argv[1:3]
    facteurs = list(map(float, sys.argv[3:6]))
    lignes = open(source, errors='replace').read().split('\n')
    k = 0
    while k < len(lignes):
        t = lignes[k].split()
        n = 0
        if t[:1] == ['loc']:
            lignes[k] = 'loc ' + ' '.join('%g' % (float(v) * f) for v, f in zip(t[1:4], facteurs))
        elif t[:1] == ['numvert']:
            n = int(t[1])
            for j in range(k + 1, k + 1 + n):
                lignes[j] = ' '.join('%g' % (float(v) * f) for v, f in zip(lignes[j].split()[:3], facteurs))
        k += 1 + n
    open(sortie, 'w').write('\n'.join(lignes))


if __name__ == '__main__':
    main()

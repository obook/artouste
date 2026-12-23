#!/usr/bin/env python3
"""Raccorde les toits de la place Vendôme aux immeubles situés derrière.

Le modèle est un décor : une façade et un seul pan de toit, ouvert à l'arrière.
Son faîte dépasse de 4 à 10 m les immeubles BD TOPO, et le vide se voit d'en haut.
Le faîte est ramené à la hauteur du LiDAR HD et l'arrière est fermé jusqu'au sol,
car BD TOPO n'a pas d'immeuble derrière toutes les façades.

Usage, sur la couronne issue de decouper_ac.py et avant asseoir_ac.py :
    toits_vendome.py couronne.ac sortie.ac

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys

from asseoir_ac import lire_modele

# Mètres dans le repère du modèle, posé ensuite à l'échelle verticale 0,90 :
# 24,8 m au lieu de 29.
FAITE_Y = 27.5


def main():
    source, sortie = sys.argv[1:3]
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    n = len(sommets)
    faite = sommets[:, 1] > 30
    sommets[faite, 1] = FAITE_Y

    # Relit chaque surface avec son en-tête, pour copier celui des toits.
    blocs, k = [], debut + n + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        entete = lignes[d:k]
        k += 1
        blocs.append((entete, [l.split() for l in lignes[k:k + len(refs)]]))
        k += len(refs)

    points = [tuple(p) for p in sommets]
    sol_y = sommets[:, 1].min()

    def plan(r):
        return tuple(sommets[int(r[0])][[0, 2]].round(1))

    # Texture des façades : pour chaque mur, haut et bas de ses deux bords.
    murs = {}
    for _, refs in blocs:
        y = [sommets[int(r[0])][1] for r in refs]
        if len(refs) == 4 and max(y) - min(y) > 20:
            bords = {}
            for r, h in zip(refs, y):
                bords.setdefault(plan(r), {})['haut' if h > 20 else 'bas'] = r[1:]
            murs[frozenset(bords)] = bords
    dos = []
    for entete, refs in blocs:
        haut = [r for r in refs if faite[int(r[0])]]
        bas = [r for r in refs if not faite[int(r[0])]]
        if len(haut) != 2 or len(bas) != 2:
            continue
        # Mur sous le faîte, avec la texture de la façade qui lui fait face.
        a, b = haut
        i, j = refs.index(a), refs.index(b)
        if (i + 1) % len(refs) != j:
            a, b, i, j = b, a, j, i
        sous_b, sous_a = refs[(j + 1) % len(refs)], refs[i - 1]
        for r in (a, b):
            x, _, z = points[int(r[0])]
            points.append((x, sol_y, z))
        p = len(points)
        bords = murs[frozenset((plan(sous_a), plan(sous_b)))]
        ta, tb = bords[plan(sous_a)], bords[plan(sous_b)]
        dos.append((entete, [[b[0], *tb['haut']], [a[0], *ta['haut']],
                             [str(p - 2), *ta['bas']], [str(p - 1), *tb['bas']]]))
    assert len(dos) == 11 * 2, '%d pans de toit au lieu de 22' % len(dos)

    texte = lignes[:debut - 1] + ['numvert %d' % len(points)]
    texte += ['%g %g %g' % p for p in points]
    texte.append('numsurf %d' % (len(blocs) + len(dos)))
    for entete, refs in blocs + dos:
        texte += entete + ['refs %d' % len(refs)] + [' '.join(r) for r in refs]
    open(sortie, 'w').write('\n'.join(texte + ['kids 0', '']))
    print('%d arrières de toit ajoutés' % len(dos))


if __name__ == '__main__':
    main()

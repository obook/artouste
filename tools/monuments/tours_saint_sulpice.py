#!/usr/bin/env python3
"""Refait l'étage carré des tours de Saint-Sulpice.

Dans le modèle d'origine, les points de ces huit faces sont donnés dans un ordre
croisé et la texture s'y plie en diagonale. Chaque face est remplacée par un mur
à fenêtre, du même motif que l'étage rond au-dessus, et par son fronton.

Usage, sur la façade sortie du modèle du Luxembourg et avant asseoir_ac.py :
    tours_saint_sulpice.py tours.ac sortie.ac

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys

import numpy as np

from asseoir_ac import lire_modele

BAS, CORNICHE, FAITE = 29.0, 39.5, 44.0      # hauteurs de l'étage, en mètres
FENETRE = (1, 27, 311, 337)                  # x0, x1, y0, y1 dans Texture01.png
PIERRE = (111, 115, 260, 270)
TAILLE = 512


def uv(zone, a, b):
    x0, x1, y0, y1 = zone
    return '%.5f' % ((x0 + a * (x1 - x0)) / TAILLE), '%.5f' % (1 - (y1 - b * (y1 - y0)) / TAILLE)


def main():
    source, sortie = sys.argv[1:3]
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    blocs, cotes, k = [], [], debut + len(sommets) + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        textes = [l.split() for l in lignes[k + 1:k + 1 + len(refs)]]
        q = sommets[refs]
        normale = np.cross(q[1] - q[0], q[2] - q[0]) if len(q) > 2 else np.array([0, 1, 0])
        debout = abs(normale[1]) < .2 * np.linalg.norm(normale)
        etage = abs(q[:, 1].min() - BAS) < .3 and q[:, 1].max() > CORNICHE - .3
        if debout and etage and len(refs) == 4:
            # Les quatre points : coin bas, faîte, coin haut opposé, milieu bas.
            cotes.append((q[0][[0, 2]], q[2][[0, 2]], lignes[d:k]))
        elif not (debout and etage):
            blocs.append((lignes[d:k], textes))
        k += 1 + len(refs)
    assert len(cotes) == 8, '%d côtés au lieu de 8' % len(cotes)

    points = [tuple(p) for p in sommets]
    milieux = np.array([(a + b) / 2 for a, b, _ in cotes])
    for (a, b, entete), m in zip(cotes, milieux):
        # Centre de la tour : moyenne des quatre côtés les plus proches.
        proches = milieux[np.argsort(np.hypot(*(milieux - m).T))[:4]]
        dehors = m - proches.mean(0)
        normale = np.array([-(b - a)[1], (b - a)[0]])
        if np.dot(normale, dehors) < 0:
            a, b = b, a
        mur = [(a, BAS, FENETRE, 0, 0), (b, BAS, FENETRE, 1, 0),
               (b, CORNICHE, FENETRE, 1, 1), (a, CORNICHE, FENETRE, 0, 1)]
        fronton = [(a, CORNICHE, PIERRE, 0, 0), (b, CORNICHE, PIERRE, 1, 0), (m, FAITE, PIERRE, .5, 1)]
        for face in (mur, fronton):
            refs = []
            for p, y, zone, s, t in face:
                refs.append([str(len(points)), *uv(zone, s, t)])
                points.append((p[0], y, p[1]))
            blocs.append((entete, refs))

    gardes = sorted({int(r[0]) for _, refs in blocs for r in refs})
    numero = {v: i for i, v in enumerate(gardes)}
    texte = lignes[:debut - 1] + ['numvert %d' % len(gardes)]
    texte += ['%g %g %g' % tuple(points[v]) for v in gardes]
    texte.append('numsurf %d' % len(blocs))
    for entete, refs in blocs:
        texte += entete + ['refs %d' % len(refs)] + ['%d %s %s' % (numero[int(r[0])], *r[1:]) for r in refs]
    open(sortie, 'w').write('\n'.join(texte + ['kids 0', '']))
    print('%d côtés refaits, %d surfaces' % (len(cotes), len(blocs)))


if __name__ == '__main__':
    main()

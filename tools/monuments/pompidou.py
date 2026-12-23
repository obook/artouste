#!/usr/bin/env python3
"""Recale le Centre Pompidou sur le LiDAR HD et l'orthophoto.

Le modèle d'origine est trop large de 18 m et trop haut d'un tiers. À ses deux
bouts, un pan de la loggia ouest est confondu avec le mur et tourné à l'envers :
les normales s'annulent, d'où la bande noire. Ce pan est rentré de 30 cm.
Le toit et les façades est, nord et sud reçoivent la texture de
pompidou_texture.py ; la façade ouest garde la sienne.

Usage :
    pompidou.py Beaubourg-ba.ac sortie.ac      (écrit aussi pompidou.jpg)

Ne pas passer par asseoir_ac.py : le terrain descend de 3,5 m vers la piazza et
le toit doit rester plat. La base est déjà prolongée dans le sol.

Affiche les lignes de monuments.txt.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys

from pathlib import Path

import numpy as np

import pompidou_texture as T
from asseoir_ac import lire_modele, metres_par_degre, pieces
from immeuble_accole import emprises
from invalides import interpoler

CARTE = 'paris'
LON, LAT, CAP = 2.352276, 48.860645, 110.3      # centre et cap du modèle d'origine
IMMEUBLE = 7452
ALTITUDE = 31.0       # 1,5 m sous la piazza ; le toit arrive à 78,2 m (LiDAR HD)

# Cotes du modèle, puis cotes réelles, en mètres. Repère du modèle d'origine :
# x vers le sud, z vers la piazza, y au-dessus de sa base.
X = ((-70.1, 104.8), (-76.5, 92.5))
Y = ((0.6, 61.1), (0, 47.2))
BATIMENT = dict(x=X, y=Y, z=((-62.5, -55, -52.5, -40.3, -24, -8, 17.8),
                             (-48, -47.5, -47, -36.5, -23.5, -11.5, 14.5)))
ESCALATOR = dict(x=((-64.8, 96.2), (-66, 81)), y=Y, z=((17.8, 24.9), (14.5, 20)))
RETRAIT = 0.3

# Manches à air : x du modèle, puis places réelles (x, z).
RUE = {86: ((81, -51), (-72.5, -50)), 92: ((84, -51), (-69.3, -50)), 100: ((87.2, -51), (-66, -50))}
PIAZZA = {-102: ((-72.5, 67),), -70: ((-47.5, 67),), -62: ((-43.5, 67),), -6: ((-8.5, 67),),
          1: ((-5, 67),), 63: ((29.5, 67),), 71: ((33, 67),), 102: ((65, 66),)}
ECHELLE_MANCHE = 0.6
PIED_MANCHE = 4.4     # la rue et le haut de la piazza dominent le pied du bâtiment


def transformations(v):
    """Fonctions à appliquer à une pièce, une par exemplaire voulu."""
    milieu = (v.min(0) + v.max(0)) / 2
    x, _, z = milieu
    if abs(z) > 60:
        table = RUE if z < 0 else PIAZZA
        places = table[min(table, key=lambda k: abs(k - x))]
        base = v[:, 1].min()
        return [lambda p, a=a, b=b: (a + ECHELLE_MANCHE * (p[0] - x),
                                     PIED_MANCHE + ECHELLE_MANCHE * (p[1] - base),
                                     b + ECHELLE_MANCHE * (p[2] - z)) for a, b in places]
    if z > 28:
        return []                   # pot posé sur la piazza, absent de la photo
    c = ESCALATOR if v[:, 2].min() > 17.5 else BATIMENT
    return [lambda p: tuple(float(interpoler(p[j], c[n])) for j, n in enumerate('xyz'))]


def zone_de_texture(v, origine, petite):
    """Fonction point réel -> texture d'une surface refaite ; None garde l'ancienne."""
    if petite and v[:, 1].min() > 46 and -45 < v[:, 2].mean() < 0:
        # Toit et caissons : la photo vue du dessus.
        return lambda p: T.uv(T.TOIT, (p[0] - T.X0) / (T.X1 - T.X0), (p[2] - T.Z0) / (T.Z1 - T.Z0))
    if np.ptp(v[:, 2]) < .1 and v[:, 2].max() < T.Z0 + .2 and np.ptp(v[:, 1]) > 20:
        return lambda p: T.uv(T.EST, (p[0] - T.X0) / (T.X1 - T.X0), 1 - p[1] / T.HAUT)
    if np.ptp(v[:, 0]) < .1 and np.ptp(origine[:, 2]) > 60 and np.ptp(v[:, 1]) > 20:
        zone = T.NORD if v[0, 0] < 0 else T.SUD
        return lambda p: T.uv(zone, (p[2] - T.Z0) / (T.Z1 - T.Z0), 1 - p[1] / T.HAUT)
    return None


def main():
    source, sortie = sys.argv[1:3]
    T.ecrire(Path(sortie).with_name('pompidou.jpg'))
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    centre[1] = sommets[:, 1].min()
    local = sommets - centre
    piece = pieces(sommets, surfaces)
    poses = {p: transformations(local[piece == p]) for p in set(piece)}

    taille = {p: (piece == p).sum() for p in set(piece)}
    t = next(i for i, l in enumerate(lignes) if l.startswith('texture '))
    lignes[t] = 'texture "pompidou.jpg"'

    points, numeros, blocs, pans, refaites = [], {}, [], 0, 0
    k = debut + len(sommets) + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        v = local[refs]
        pan = np.ptp(v[:, 0]) < .1 and np.ptp(v[:, 1]) > 50 and 9 < np.ptp(v[:, 2]) < 11
        pans += pan
        retrait = -RETRAIT * np.sign(v[0, 0]) if pan else 0
        for n, pose in enumerate(poses[piece[refs[0]]]):
            bloc = lignes[d:k + 1]
            refaite = zone_de_texture(np.array([pose(p) for p in v]), v,
                                      taille[piece[refs[0]]] <= 8)
            refaites += refaite is not None
            for l in lignes[k + 1:k + 1 + len(refs)]:
                i, a, b = l.split()
                if refaite:
                    a, b = ('%.6f' % t for t in refaite(pose(local[int(i)])))
                else:
                    a, b = ('%.6f' % t for t in T.uv(T.ORIGINE, float(a), 1 - float(b)))
                cle = (int(i), n, retrait)
                if cle not in numeros:
                    numeros[cle] = len(points)
                    x, y, z = pose(local[int(i)])
                    points.append((x + retrait, y, z))
                bloc.append('%d %s %s' % (numeros[cle], a, b))
            blocs.append(bloc)
        k += 1 + len(refs)
    assert pans == 2, 'pans de la loggia introuvables'

    print('%d surfaces sur %d ont une nouvelle texture' % (refaites, len(blocs)))

    points = np.array(points)
    texte = lignes[:debut - 1] + ['numvert %d' % len(points)]
    texte += ['%.3f %.3f %.3f' % tuple(p) for p in points]
    texte += ['numsurf %d' % len(blocs)] + [l for b in blocs for l in b] + ['kids 0', '']
    open(sortie, 'w').write('\n'.join(texte))

    mx, mz = metres_par_degre(CARTE)
    c, a = (points.min(0) + points.max(0)) / 2, math.radians(CAP)
    print('%.6f %.6f %.2f %.1f 1 1 0 paris/Beaubourg-ba.ac Centre Pompidou'
          % (LON + (c[0] * math.cos(a) - c[2] * math.sin(a)) / mx,
             LAT - (c[0] * math.sin(a) + c[2] * math.cos(a)) / mz,
             ALTITUDE + points[:, 1].min(), CAP))
    print('%.6f %.6f 0 0 1 1 1 - Dégagement Pompidou' % tuple(emprises(CARTE)[IMMEUBLE].mean(0)))


if __name__ == '__main__':
    main()

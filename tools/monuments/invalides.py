#!/usr/bin/env python3
"""Recale l'Hôtel des Invalides pièce par pièce sur le LiDAR HD.

Le modèle d'origine donne la même hauteur au corps nord et aux ailes sud, presque
deux fois trop haute, et décale l'église du Dôme d'une quinzaine de mètres. Chaque
partie reçoit ici ses propres cotes. Les pavillons d'angle, absents du modèle,
sont ajoutés : ils ferment aussi les raccords entre corps et ailes.

Usage, avant asseoir_ac.py :
    invalides.py invalides-ba.ac sortie.ac

Affiche les lignes de monuments.txt : le modèle, puis un dégagement par immeuble
BD TOPO remplacé.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys

import numpy as np

from asseoir_ac import lire_modele, metres_par_degre, pieces
from immeuble_accole import emprises

CARTE = 'paris'
LON, LAT, CAP = 2.312271, 48.855574, -85.8      # centre et cap du modèle d'origine
IMMEUBLES = (4081, 4082, 62346, 62353, 121060, 121061, 121062)

# Cotes du modèle, puis cotes relevées sur le LiDAR HD, en mètres. Repère du
# modèle d'origine : x vers la façade nord, z vers l'est, y au-dessus du sol.
CORPS = dict(
    x=((-13, 1, 39.6, 53.8, 98.8, 113.3, 160.5, 175.1),
       (-16, 1, 38, 52, 97, 110, 154.5, 168.5)),
    y=((0.7, 26.9, 35.8), (0, 18, 23.8)),
    z=((-74.7, -61.2, -21.7, -8.1, 57.6, 71.7, 111.6, 125),
       (-73.3, -59.5, -21, -7, 57, 70, 107.5, 121)))
AILE_OUEST = dict(
    x=((-84.3, -71.1, -28.5, -15, 39.6, 53.8), (-82, -71, -28.5, -16.5, 34, 44.5)),
    y=((0.7, 26.9, 35.8), (0, 8.2, 11)),
    z=((-118.8, -105.9, -74.7, -61.2, -28, -16), (-114.5, -102.7, -74, -62, -26.5, -15.5)))
AILE_EST = dict(
    x=((-84.3, -71.5, -45.7, -33.1, -10.2, 1.3, 39.4, 53.5),
       (-82, -72.5, -45, -36, -12, 0.5, 34, 44.5)),
    y=((0.7, 26.9, 35.8), (0, 8.2, 11)),
    z=((64.2, 77.7, 108.3, 121, 151.5, 163), (63, 76.5, 108, 118, 150, 159)))
NEF = dict(x=((-44.6, -24.9, 37), (-37, -24, 40)),
           y=((0.5, 27.7, 44), (0, 26, 34.5)),
           z=((15, 31, 47.1), (16.5, 24.6, 32.8)))
# Bas-côtés : la nef reprise une seconde fois, plus large et plus basse.
BAS_COTES = dict(x=((-44.6, -24.9, 37), (-26, -22, 39.5)),
                 y=((0.5, 27.7, 44), (0, 14.5, 18)),
                 z=((15, 31, 47.1), (10.3, 24.6, 38.6)))
EGLISE = dict(x=((-102.5, -96.8, -47.2), (-92, -86, -33)),
              y=((0.4, 37, 40.3), (0, 28, 30.5)),
              z=((2.8, 5, 54.6, 58.9), (-5, -2.8, 50.3, 52.5)))
# La flèche, trop fine pour le LiDAR, monte à la cote publiée de 107 m.
DOME = dict(x=((-90.1, -54.1), (-73.3, -44.9)),
            y=((37, 56, 58, 70, 87, 93, 108, 113, 131),
               (28, 45, 47, 55.5, 66.5, 71, 83, 87, 107)),
            z=((11.9, 47.9), (9.9, 38.3)))
ANNEXE_NO = dict(x=((113.8, 169.6), (109, 168.7)),
                 y=((0.5, 16, 25.4), (0, 5.8, 8)),
                 z=((-163, -154.1, -116.9), (-158, -150, -97)))
ANNEXE_O = dict(x=((45.7, 96.9), (39, 98)), y=ANNEXE_NO['y'], z=ANNEXE_NO['z'])
ANNEXE_SE = dict(x=((-175.1, -160, -92.3), (-166, -152, -91.5)),
                 y=((0.1, 21, 30.2), (0, 10, 13.3)),
                 z=((93.7, 149, 162.1), (94, 145.5, 159)))

# Pavillons, en cotes réelles : x0, x1, z0, z1, égout, faîte.
PAVILLONS = ((33.2, 53, -77, -59, 19.5, 26), (33.2, 53, 107, 125, 19.5, 26),
             (154, 173.5, -77, -59, 19.5, 26), (154, 173.5, 107, 125, 19.5, 26),
             (-17, 1.5, -26, -6.5, 18.5, 24.5), (-17, 1.5, 55.5, 74, 18.5, 24.5),
             (152.5, 174.5, 13, 38, 20.5, 27))
UV_MUR = ((.124, .254), (.194, .254), (.194, .3), (.124, .3))
UV_TOIT = ((.338, .1), (.389, .1), (.379, .125), (.347, .125))


def interpoler(v, noeuds):
    """Interpolation linéaire, prolongée au-delà des nœuds extrêmes."""
    a, b = np.array(noeuds[0], float), np.array(noeuds[1], float)
    i = np.clip(np.searchsorted(a, v) - 1, 0, len(a) - 2)
    return b[i] + (v - a[i]) * (b[i + 1] - b[i]) / (a[i + 1] - a[i])


def partie_du_corps(x, z):
    """Corps nord ou aile, d'après le centre d'une surface."""
    if x > 39:
        nord = -74.8 < z < 125
    else:
        nord = (-14 < x and -23 < z < -8) or (-11 < x and 57 < z < 72.5)
    return CORPS if nord else AILE_OUEST if z < 25 else AILE_EST


def pavillon(x0, x1, z0, z1, egout, faite):
    """Quatre murs, quatre pans et un terrasson."""
    r = .3 * min(x1 - x0, z1 - z0)
    bas = [(x0, z1), (x1, z1), (x1, z0), (x0, z0)]
    haut = [(x0 + r, z1 - r), (x1 - r, z1 - r), (x1 - r, z0 + r), (x0 + r, z0 + r)]
    for i in range(4):
        a, b, c, d = bas[i], bas[(i + 1) % 4], haut[(i + 1) % 4], haut[i]
        yield [(a[0], 0, a[1]), (b[0], 0, b[1]), (b[0], egout, b[1]), (a[0], egout, a[1])], UV_MUR
        yield [(a[0], egout, a[1]), (b[0], egout, b[1]), (c[0], faite, c[1]), (d[0], faite, d[1])], UV_TOIT
    yield [(x, faite, z) for x, z in haut], UV_TOIT


def main():
    source, sortie = sys.argv[1:3]
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    centre[1] = sommets[:, 1].min()
    local = sommets - centre
    piece = pieces(sommets, surfaces)

    # Chaque pièce se reconnaît à son milieu et à sa base.
    cotes = {}
    for p in set(piece):
        v = local[piece == p]
        (x, _, z), y = (v.min(0) + v.max(0)) / 2, v[:, 1].min()
        if len(v) > 300 and y < 2:
            cotes[p] = None                      # corps et ailes, triés par surface
        elif y > 30:
            cotes[p] = DOME
        elif x < -60:
            cotes[p] = ANNEXE_SE if z > 80 else EGLISE
        elif z < -130:
            cotes[p] = ANNEXE_NO if x > 110 else ANNEXE_O
        else:
            cotes[p] = NEF
    assert sorted(id(c) for c in cotes.values() if c is not DOME) == sorted(
        map(id, (None, EGLISE, NEF, ANNEXE_NO, ANNEXE_O, ANNEXE_SE))), 'pièces inattendues'

    points, numeros, blocs = [], {}, []

    def ajouter(cle, p):
        if cle not in numeros:
            numeros[cle] = len(points)
            points.append(p)
        return numeros[cle]

    k = debut + len(sommets) + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        c = cotes[piece[refs[0]]]
        if c is None:
            m = local[refs].mean(0)
            c = partie_du_corps(m[0], m[2])
            # Cloison enfouie, orientée à l'envers : sa normale annule celle du mur voisin.
            if np.ptp(local[refs][:, 0]) < .1 and abs(m[0] - 39.6) < .1 and -70 < m[2] < -66:
                k += 1 + len(refs)
                continue
        for c in (NEF, BAS_COTES) if c is NEF else (c,):
            bloc = lignes[d:k + 1]
            for l in lignes[k + 1:k + 1 + len(refs)]:
                i, u, v = l.split()
                p = [float(interpoler(local[int(i)][j], c[a])) for j, a in enumerate('xyz')]
                bloc.append('%d %s %s' % (ajouter((id(c), i), p), u, v))
            blocs.append(bloc)
        k += 1 + len(refs)
    for n, cote in enumerate(PAVILLONS):
        for face, uv in pavillon(*cote):
            blocs.append(['SURF 0x10', 'mat 1', 'refs %d' % len(face)] +
                         ['%d %g %g' % (ajouter((n, p), p), *t) for p, t in zip(face, uv)])

    points = np.array(points)
    texte = lignes[:debut - 1] + ['numvert %d' % len(points)]
    texte += ['%.3f %.3f %.3f' % tuple(p) for p in points]
    texte += ['numsurf %d' % len(blocs)] + [l for b in blocs for l in b] + ['kids 0', '']
    open(sortie, 'w').write('\n'.join(texte))

    mx, mz = metres_par_degre(CARTE)
    c, a = (points.min(0) + points.max(0)) / 2, math.radians(CAP)
    print('%.6f %.6f sol %.1f 1 1 0 paris/invalides-ba.ac Hôtel des Invalides'
          % (LON + (c[0] * math.cos(a) - c[2] * math.sin(a)) / mx,
             LAT - (c[0] * math.sin(a) + c[2] * math.cos(a)) / mz, CAP))
    tous = emprises(CARTE)
    for i in IMMEUBLES:
        print('%.6f %.6f 0 0 1 1 1 - Dégagement Invalides' % tuple(tous[i].mean(0)))


if __name__ == '__main__':
    main()

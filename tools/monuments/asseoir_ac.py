#!/usr/bin/env python3
"""Fait épouser le terrain à un modèle de monument AC3D.

Un modèle est plat et rigide : posé sur un terrain en pente, il flotte d'un côté
et s'enfonce de l'autre. Chaque sommet reçoit ici l'altitude du terrain sous lui,
si bien que les murs restent verticaux. Le bas des murs est prolongé dans le sol
pour ne laisser aucun jour.

La pose (position, cap, échelles) est lue dans monuments.txt. L'altitude affichée
à la fin remplace ensuite "sol" sur la ligne du monument. À relancer depuis le
modèle d'origine si la pose change.

Usage :
    asseoir_ac.py source.ac sortie.ac carte paris/assemblee-ba.ac

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / 'tools'))
from lidar import services  # noqa: E402

COUCHE = 'IGNF_LIDAR-HD_MNT_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G'
LISSAGE_PIED_M = 2.0     # pied des murs : suit le terrain de près
LISSAGE_CORPS_M = 15.0   # corps du bâtiment : la pente seule, sinon les toits ondulent
JUPE_M = 1.5       # prolongement des murs sous le sol
AU_SOL_M = 2.5     # une pièce dont la base est plus haute est portée par une autre


def lire_pose(carte, fichier):
    for ligne in open(RACINE / 'assets/terrain' / carte / 'monuments.txt'):
        t = ligne.split()
        if len(t) > 7 and not ligne.startswith('#') and t[7] == fichier:
            return float(t[0]), float(t[1]), float(t[3]), float(t[4]), float(t[5])
    sys.exit('%s absent de monuments.txt' % fichier)


def metres_par_degre(carte):
    """Même conversion que Terrain::worldAt : les bornes de la carte."""
    v = {}
    for ligne in open(RACINE / 'assets/terrain' / carte / 'terrain.txt'):
        t = ligne.split()
        if len(t) == 2 and not ligne.startswith('#'):
            v[t[0]] = t[1]
    v = {k: float(v[k]) for k in ('width_m', 'height_m', 'lon_min', 'lon_max',
                                  'lat_min', 'lat_max')}
    return (v['width_m'] / (v['lon_max'] - v['lon_min']),
            v['height_m'] / (v['lat_max'] - v['lat_min']))


def lire_modele(lignes):
    """Lignes des sommets, sommets et surfaces (un seul objet, sans décalage)."""
    if any(l.startswith('loc ') and any(float(x) for x in l.split()[1:]) for l in lignes) or \
            sum(l.startswith('numvert') for l in lignes) != 1:
        sys.exit('modèle à plusieurs objets ou décalé : non géré')
    i = next(k for k, l in enumerate(lignes) if l.startswith('numvert'))
    n = int(lignes[i].split()[1])
    sommets = np.array([[float(x) for x in l.split()[:3]] for l in lignes[i + 1:i + 1 + n]])
    surfaces, k = [], i + 1 + n
    while k < len(lignes):
        if lignes[k].startswith('refs'):
            m = int(lignes[k].split()[1])
            surfaces.append([int(l.split()[0]) for l in lignes[k + 1:k + 1 + m]])
            k += m
        k += 1
    return i + 1, sommets, surfaces


def pieces(sommets, surfaces):
    """Numéro de pièce de chaque sommet : sommets reliés par une surface ou confondus."""
    parent = list(range(len(sommets)))

    def racine(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    vus = {}
    for a, p in enumerate(sommets):
        parent[racine(a)] = racine(vus.setdefault(tuple(np.round(p * 2)), a))
    for s in surfaces:
        for a in s[1:]:
            parent[racine(a)] = racine(s[0])
    return np.array([racine(a) for a in range(len(sommets))])


def asseoir(sommets, piece, pente, sol, ech_v):
    """Altitude monde de chaque sommet. pente et sol : terrain sous lui, lissé et précis."""
    y = sommets[:, 1] * ech_v
    base = np.array([y[piece == p].min() for p in piece])
    pose = base - y.min() < AU_SOL_M
    ref = np.median(base[pose])
    haut = pente + y - np.where(pose, base, ref)
    pied = pose & (y - base < 0.3)
    haut[pied] = np.minimum(haut, sol)[pied] - JUPE_M
    return haut


def main():
    source, sortie, carte, fichier = sys.argv[1:5]
    lon, lat, cap, ech_h, ech_v = lire_pose(carte, fichier)
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    x, z = ech_h * (sommets[:, 0] - centre[0]), ech_h * (sommets[:, 2] - centre[2])
    a = math.radians(cap)
    est, sud = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a)

    rayon = int(max(np.abs(est).max(), np.abs(sud).max())) + 20
    mx, mz = metres_par_degre(carte)
    n = 2 * rayon
    mnt = services.telecharger_relief(
        COUCHE, (lat - rayon / mz, lon - rayon / mx, lat + rayon / mz, lon + rayon / mx), n, n)
    if isinstance(mnt, (bytes, bytearray)):
        mnt = np.frombuffer(mnt, '<f4')
    mnt = np.asarray(mnt, float).reshape(n, n)
    if mnt.min() < -50:
        sys.exit('relevé LiDAR incomplet sous le monument')
    pente, sol = (map_coordinates(gaussian_filter(mnt, lissage),
                                  [sud + rayon - .5, est + rayon - .5], order=1, mode='nearest')
                  for lissage in (LISSAGE_CORPS_M, LISSAGE_PIED_M))

    haut = asseoir(sommets, pieces(sommets, surfaces), pente, sol, ech_v)
    for k, (p, h) in enumerate(zip(sommets, haut)):
        lignes[debut + k] = '%g %.4f %g' % (p[0], h / ech_v, p[2])
    open(sortie, 'w').write('\n'.join(lignes))
    print('terrain de %.1f à %.1f m sous le monument' % (sol.min(), sol.max()))
    print('altitude à mettre dans monuments.txt : %.2f' % haut.min())


def verifier():
    """Deux boîtes sur une pente : la basse suit le sol, la haute reste portée."""
    s = np.array([[0, 0, 0], [10, 0, 0], [0, 5, 0], [10, 5, 0], [0, 9, 0], [10, 9, 0]], float)
    p = pieces(s, [[0, 1, 3, 2], [4, 5]])
    assert len(set(p)) == 2
    pente = np.array([30, 32, 30, 32, 30, 32], float)
    h = asseoir(s, p, pente, pente - [1, 0, 1, 0, 1, 0], 1.0)
    assert np.allclose(h, [29 - JUPE_M, 32 - JUPE_M, 35, 37, 39, 41])


if __name__ == '__main__':
    verifier()
    main()

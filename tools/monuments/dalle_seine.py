#!/usr/bin/env python3
"""Refait la dalle et les immeubles bas du Front de Seine par paliers.

BD TOPO extrude chaque bloc d'une seule hauteur, 18 à 22 m, alors que la dalle est
vers 6 m et porte des immeubles de tailles diverses. Les hauteurs viennent ici du
LiDAR HD, arrondies par paliers dans une grille d'un mètre alignée sur le
quartier. Les toits portent la photo IGN.

Usage, sans asseoir_ac.py car les altitudes sont déjà les bonnes :
    dalle_seine.py sortie.ac      (écrit aussi dalle_seine.jpg)

Affiche les lignes de monuments.txt.

Données : IGN Géoplateforme (LiDAR HD, BD ORTHO), Licence Ouverte Etalab 2.0.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import (binary_dilation, binary_opening, distance_transform_edt, gaussian_filter,
                           map_coordinates, median_filter, minimum_filter, uniform_filter)

from asseoir_ac import JUPE_M, metres_par_degre
from front_de_seine import CARTE, LAT, LON, inclinaison, nettete
from immeuble_accole import emprises
from lidar import services

COUCHE = 'IGNF_LIDAR-HD_%s_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G'
BLOCS = (7494, 7924, 7920, 3178, 3179, 3203, 59780, 59782, 7495, 7499, 7509, 3205, 3197)
ANGLE = math.radians(38.8)      # orientation du quartier
DEMI = 500                      # demi-côté de la grille, en mètres
PALIER = 1.5
ETAGE = 3.2
TOUR = 33.0                     # plus haut, c'est une tour : elle a son propre modèle
BAS = 2.5                       # plus bas, c'est le sol
CARREAU = 100                   # côté des photos, en mètres
MARGE = 5                       # autour des carreaux, pour le décalage de la photo
M_PAR_PX = 0.2
FACADE_M = (50, 32)             # largeur et hauteur couvertes par la façade
FACADE_PX = (1000, 640)
ECART = 0.15                    # évase le pied des murs, voir murs()
C, S = math.cos(ANGLE), math.sin(ANGLE)


def monde(u, v):
    """Repère du quartier vers est et sud."""
    return u * C - v * S, u * S + v * C


def geographique(x, z):
    mx, mz = metres_par_degre(CARTE)
    return LON + x / mx, LAT - z / mz


def relever(couche):
    """Altitudes du LiDAR HD dans la grille du quartier."""
    r, n = 720, 1440
    lon0, lat0 = geographique(-r, r)
    lon1, lat1 = geographique(r, -r)
    h = services.telecharger_relief(couche, (lat0, lon0, lat1, lon1), n, n)
    if isinstance(h, (bytes, bytearray)):
        h = np.frombuffer(h, '<f4')
    h = np.asarray(h, float).reshape(n, n)
    v, u = np.mgrid[-DEMI:DEMI, -DEMI:DEMI] + .5
    x, z = monde(u, v)
    return map_coordinates(h, [z + r - .5, x + r - .5], order=0)


def paliers(masque, h, sol):
    """Altitude par palier de chaque case du masque ; 0 hors du bâti.

    On travaille en altitude : la hauteur au-dessus du sol ferait des rampes, le
    sol étant interpolé sous les bâtiments.
    """
    # Sous une tour, on prolonge le palier voisin.
    tour = uniform_filter((h - sol > TOUR).astype(float), 5) > .05
    h = h[tuple(distance_transform_edt(tour | ~masque, return_distances=False, return_indices=True))]
    niveau = np.round(median_filter(h, 7) / PALIER).astype(int)
    # Vote des voisins : efface les liserés et les petits îlots.
    for _ in range(4):
        votes = np.stack([uniform_filter((niveau == k).astype(float), 7) for k in range(niveau.max() + 1)])
        niveau = votes.argmax(0)
    h = niveau * PALIER
    return np.where(binary_opening(masque & (h - sol >= BAS), np.ones((4, 4))), h, 0)


def rectangles(h):
    """Rectangles de même hauteur, sans dépasser un carreau ni la façade."""
    libre = h > 0
    n = len(h)
    for i in range(n):
        for j in range(n):
            if not libre[i, j]:
                continue
            j_max = min(n, (j // CARREAU + 1) * CARREAU, j + FACADE_M[0])
            i_max = min(n, (i // CARREAU + 1) * CARREAU, i + FACADE_M[0])
            b = j
            while b < j_max and libre[i, b] and h[i, b] == h[i, j]:
                b += 1
            a = i
            while a < i_max and (libre[a, j:b] & (h[a, j:b] == h[i, j])).all():
                a += 1
            libre[i:a, j:b] = False
            yield j, b, i, a, h[i, j]


def murs(h, j0, j1, i0, i1, haut):
    """Portions visibles d'un rectangle : deux points, la normale, mur ou ressaut."""
    n = len(h)
    for cote, longueur in (('n', j1 - j0), ('s', j1 - j0), ('o', i1 - i0), ('e', i1 - i0)):
        i, j = {'n': (i0 - 1, None), 's': (i1, None), 'o': (None, j0 - 1), 'e': (None, j1)}[cote]
        voisin = h[i, j0:j1] if j is None else h[i0:i1, j]
        for mur in (True, False):
            # Un étage au moins fait un mur ; moins, un simple ressaut de toiture.
            denivele = haut - voisin
            visible = np.r_[False, denivele > ETAGE if mur else (denivele > 0) & (denivele <= ETAGE), False]
            bords = np.flatnonzero(visible[1:] != visible[:-1])
            for a, b in zip(bords[::2], bords[1::2]):
                assert 0 <= a < b <= longueur <= n
                yield (*{'n': ((j0 + b, i0), (j0 + a, i0), (0, -1)),
                         's': ((j0 + a, i1), (j0 + b, i1), (0, 1)),
                         'o': ((j0, i0 + a), (j0, i0 + b), (-1, 0)),
                         'e': ((j1, i0 + b), (j1, i0 + a), (1, 0))}[cote], mur)


def facade():
    """Façade claire : bandeaux et fenêtres, étages de 3,2 m."""
    alea = np.random.default_rng(5)
    im = Image.new('RGB', FACADE_PX, (166, 160, 150))
    d = ImageDraw.Draw(im)
    kx, ky = FACADE_PX[0] / FACADE_M[0], FACADE_PX[1] / FACADE_M[1]
    for e in range(10):
        y = FACADE_PX[1] - (e + 1) * 3.2 * ky
        d.rectangle([0, y, FACADE_PX[0], y + .35 * ky], fill=(140, 134, 126))
        for t in range(20):
            x = t * 2.5 * kx
            k = 1 + alea.normal(0, .14)
            d.rectangle([x + .35 * kx, y + .9 * ky, x + 2.15 * kx, y + 2.5 * ky],
                        fill=tuple(int(c * k) for c in (76, 90, 100)))
    return im


def image_des_tours(h):
    """Cases où la photo, prise de biais, montre une tour au lieu de la dalle."""
    couvert = np.zeros(h.shape, bool)
    i, j = np.nonzero(h > TOUR)
    est, sud = monde(j + .5 - DEMI, i + .5 - DEMI)
    dx, dz = inclinaison(est, sud)
    for part in np.linspace(0, 1, 10):
        x, z = est + part * h[i, j] * dx, sud + part * h[i, j] * dz
        u, v = x * C + z * S + DEMI, -x * S + z * C + DEMI
        couvert[np.clip(v, 0, 2 * DEMI - 1).astype(int), np.clip(u, 0, 2 * DEMI - 1).astype(int)] = True
    return binary_dilation(couvert, iterations=2)


def photo(j, i, tours):
    """Photo d'un carreau et de sa marge, tournée dans le repère du quartier."""
    u, v = j * CARREAU - DEMI, i * CARREAU - DEMI
    x, z = monde(u + CARREAU / 2, v + CARREAU / 2)
    demi = CARREAU * .75
    cote = round(2 * demi / M_PAR_PX)
    lon0, lat0 = geographique(x - demi, z + demi)
    lon1, lat1 = geographique(x + demi, z - demi)
    im = services.telecharger_ortho((lat0, lon0, lat1, lon1), cote, cote)
    n = round((CARREAU + 2 * MARGE) / M_PAR_PX)
    m = cote / 2
    im = np.array(nettete(im.transform((n, n), Image.AFFINE, (
        C, -S, m - n / 2 * (C - S), S, C, m - n / 2 * (S + C)), Image.BICUBIC)))
    cases = np.pad(tours, MARGE)[i * CARREAU:(i + 1) * CARREAU + 2 * MARGE,
                                 j * CARREAU:(j + 1) * CARREAU + 2 * MARGE]
    r = round(1 / M_PAR_PX)
    cases = cases.repeat(r, 0).repeat(r, 1)
    if cases.any() and not cases.all():
        # Prolonge les abords, floutés pour éviter les rayures.
        a, b = distance_transform_edt(cases, return_distances=False, return_indices=True)
        poids = gaussian_filter((~cases).astype(float), 8) + 1e-6
        flou = np.dstack([gaussian_filter(np.where(cases, 0, im[..., c]).astype(float), 8) / poids
                          for c in range(3)])
        im[cases] = np.clip(flou[a, b][cases], 0, 255)
    return Image.fromarray(im)


def main():
    sortie = Path(sys.argv[1])
    mx, mz = metres_par_degre(CARTE)
    tous = [np.c_[(e[:, 0] - LON) * mx, (LAT - e[:, 1]) * mz] for e in emprises(CARTE)]

    def tracer(points):
        im = Image.new('1', (2 * DEMI, 2 * DEMI))
        ImageDraw.Draw(im).polygon([(x * C + z * S + DEMI, -x * S + z * C + DEMI) for x, z in points], fill=1)
        return np.asarray(im)

    masque = np.zeros((2 * DEMI,) * 2, bool)
    for i in BLOCS:
        masque |= tracer(tous[i])
    sol = relever(COUCHE % 'MNT')
    dessus_sol = relever(COUCHE % 'MNS')
    hauteurs = paliers(masque, dessus_sol, sol)
    tours = image_des_tours(dessus_sol - sol)
    pied = minimum_filter(sol, 5) - JUPE_M

    # Texture : la façade, puis les carreaux de photo utiles.
    n = 2 * DEMI // CARREAU
    pixels = round((CARREAU + 2 * MARGE) / M_PAR_PX)
    utiles = [(j, i) for i in range(n) for j in range(n)
              if (hauteurs[i * CARREAU:(i + 1) * CARREAU, j * CARREAU:(j + 1) * CARREAU] > 0).any()]
    largeur = 4 * pixels
    haut_facade = FACADE_PX[1] + 8
    image = Image.new('RGB', (largeur, haut_facade + math.ceil(len(utiles) / 4) * pixels), (120, 118, 112))
    image.paste(facade(), (0, 0))
    coins = {}
    with ThreadPoolExecutor(4) as equipe:
        for k, (carreau, im) in enumerate(zip(utiles, equipe.map(lambda c: photo(*c, tours), utiles))):
            coins[carreau] = (k % 4 * pixels, haut_facade + k // 4 * pixels)
            image.paste(im, coins[carreau])
    image.save(sortie.with_name('dalle_seine.jpg'), quality=86)

    points, numeros, blocs = [], {}, []

    def surface(sommets, textures):
        bloc = ['SURF 0x10', 'mat 0', 'refs %d' % len(sommets)]
        for p, (px, py) in zip(sommets, textures):
            cle = tuple(round(c, 3) for c in p)
            if cle not in numeros:
                numeros[cle] = len(points)
                x, z = monde(p[0] - DEMI, p[2] - DEMI)
                points.append((x, p[1], z))
            bloc.append('%d %.6f %.6f' % (numeros[cle], px / image.width, 1 - py / image.height))
        blocs.append(bloc)

    for j0, j1, i0, i1, h in rectangles(hauteurs):
        carreau = (j0 // CARREAU, i0 // CARREAU)
        cx, cy = coins[carreau]

        # Décalage de la photo à cette hauteur, ramené dans le repère du quartier.
        dx, dz = (c * (h - sol[i0, j0]) for c in inclinaison(*monde(j0 - DEMI, i0 - DEMI)))
        du, dv = dx * C + dz * S, -dx * S + dz * C

        def dessus(u, v):
            return (cx + min(max((u + du + MARGE - carreau[0] * CARREAU) / M_PAR_PX, .5), pixels - .5),
                    cy + min(max((v + dv + MARGE - carreau[1] * CARREAU) / M_PAR_PX, .5), pixels - .5))

        coin = [(j0, i1), (j1, i1), (j1, i0), (j0, i0)]
        surface([(u, h, v) for u, v in coin], [dessus(u, v) for u, v in coin])
        for a, b, (nu, nv), mur in murs(hauteurs, j0, j1, i0, i1, h):
            # Pied évasé : deux murs opposés au même coin annuleraient leurs normales.
            bas = pied[min(a[1], 2 * DEMI - 1), min(a[0], 2 * DEMI - 1)]
            p, q = ((c[0] + nu * ECART, bas, c[1] + nv * ECART) for c in (a, b))
            l = math.hypot(b[0] - a[0], b[1] - a[1]) * FACADE_PX[0] / FACADE_M[0]
            y = max(FACADE_PX[1] - (h - bas) * FACADE_PX[1] / FACADE_M[1], 0)
            surface([p, q, (b[0], h, b[1]), (a[0], h, a[1])],
                    [dessus(*a), dessus(*b), dessus(*b), dessus(*a)] if not mur else
                    [(.5, FACADE_PX[1] - 1), (l - .5, FACADE_PX[1] - 1), (l - .5, y), (.5, y)])

    texte = ['AC3Db', 'MATERIAL "mur" rgb 1 1 1  amb 1 1 1  emis 0 0 0  spec 0.2 0.2 0.2  shi 10  trans 0',
             'OBJECT world', 'kids 1', 'OBJECT poly', 'name "dalle"', 'texture "dalle_seine.jpg"',
             'numvert %d' % len(points)]
    texte += ['%.3f %.3f %.3f' % p for p in points] + ['numsurf %d' % len(blocs)]
    texte += [l for b in blocs for l in b] + ['kids 0', '']
    sortie.write_text('\n'.join(texte))
    print('%d surfaces, texture de %d x %d' % (len(blocs), *image.size))

    p = np.array(points)
    c = (p.min(0) + p.max(0)) / 2
    print('%.6f %.6f %.2f 0 1 1 0 paris/dalle_seine-ba.ac Dalle du Front de Seine'
          % (*geographique(c[0], c[2]), p[:, 1].min()))
    for i in BLOCS:
        print('%.6f %.6f 0 0 1 1 1 - Dégagement dalle' % geographique(*tous[i].mean(0)))


if __name__ == '__main__':
    main()

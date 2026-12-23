#!/usr/bin/env python3
"""Refait la texture du quartier de la Défense.

Deux défauts du modèle d'origine : deux immeubles dont la façade n'a qu'un pixel
pour deux mètres, et des toits verdâtres et flous. Les façades sont redessinées,
et chaque toit reçoit sa propre photo IGN, prise à la bonne hauteur : la prise de
vue étant oblique, un toit y est décalé de PENCHE mètres par mètre de hauteur.

Usage, entre defense.py et asseoir_ac.py :
    defense_texture.py defense.ac sortie.ac      (écrit aussi defense.jpg)

Données : IGN Géoplateforme (BD ORTHO), Licence Ouverte Etalab 2.0.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import io
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from asseoir_ac import RACINE, lire_modele, metres_par_degre, pieces
from defense import CARTE, LAT, LON, POSES
from lidar import services

SOURCE = RACINE / 'assets/models/monuments/paris/Texture03.png'
LARGEUR, HAUTEUR = 1536, 1536     # texture produite, façades dans le coin de 512 pixels
PENCHE = (0.117, -0.040)           # est et sud, mesuré sur la Grande Arche
SANS_PHOTO = (77.0, -569.8)        # x du CNIT (voûte) et des tours en demi-lune (à l'ombre)

# Portions floues de la texture d'origine et façades qui les remplacent, en
# pixels : x0, x1, y0, y1.
TOUR, TOUR_NETTE = (183, 218, 314, 373), (256, 384, 0, 512)
BARRE, BARRE_NETTE = (49, 94, 335, 371), (384, 512, 0, 256)


def facade(d, zone, etages, travees, mur, vitre, part):
    """Quadrillage de fenêtres ; part est la fraction occupée par la vitre."""
    alea = np.random.default_rng(2)
    x0, x1, y0, y1 = zone
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=mur)
    h, l = (y1 - y0) / etages, (x1 - x0) / travees
    for e in range(etages):
        for t in range(travees):
            k = 1 + alea.normal(0, .10)
            d.rectangle([x0 + (t + .5 - part[0] / 2) * l, y0 + (e + .5 - part[1] / 2) * h,
                         x0 + (t + .5 + part[0] / 2) * l - 1, y0 + (e + .5 + part[1] / 2) * h - 1],
                        fill=tuple(int(min(255, c * k)) for c in vitre))


def ranger(cadres, m_par_px):
    """Coin de chaque toit, par bandes autour des façades ; None s'ils ne tiennent pas."""
    x, y, bande, coins = 512, 0, 0, []
    for _, bas, haut, _ in cadres:
        l, h = np.ceil((haut - bas) / m_par_px).astype(int)
        if x + l > LARGEUR:
            y, bande = y + bande, 0
            x = 512 if y < 512 else 0
        if y + h > HAUTEUR or x + l > LARGEUR:
            return None
        coins.append((int(x), int(y)))
        x, bande = x + l, max(bande, h)
    return coins


def main():
    source, sortie = sys.argv[1], Path(sys.argv[2])
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    piece = pieces(sommets, surfaces)
    poses = [tuple(map(float, l.split()[:9])) for l in open(POSES) if l.strip() and l[0] != '#']

    image = Image.new('RGB', (LARGEUR, HAUTEUR), (120, 118, 112))
    image.paste(Image.open(SOURCE).convert('RGB').crop((0, 0, 256, 512)), (0, 0))
    d = ImageDraw.Draw(image)
    facade(d, TOUR_NETTE, 36, 26, (176, 184, 186), (96, 118, 132), (.72, .66))
    facade(d, BARRE_NETTE, 11, 14, (196, 192, 182), (70, 78, 88), (.62, .52))

    # Bâtiment de chaque pièce : la pose la plus proche, rapportée à sa taille.
    est_sud = np.array([p[4:6] for p in poses])
    taille = np.array([max(p[2], p[3]) for p in poses])
    batiment = np.empty(len(sommets), int)
    for p in set(piece):
        w = piece == p
        c = (sommets[w][:, [0, 2]].min(0) + sommets[w][:, [0, 2]].max(0)) / 2
        batiment[w] = np.argmin(np.hypot(*(est_sud - c).T) / taille)

    normales = [np.cross(sommets[r[1]] - sommets[r[0]], sommets[r[2]] - sommets[r[0]])
                if len(r) > 2 else np.zeros(3) for r in surfaces]
    toit = np.array([len(r) > 2 and abs(n[1]) > .7 * np.linalg.norm(n) and sommets[r][:, 1].min() > 5
                     and poses[batiment[r[0]]][0] not in SANS_PHOTO
                     for r, n in zip(surfaces, normales)])

    # Une photo par bâtiment et par niveau de toit, rangées par bandes.
    niveaux = {}
    for k in np.where(toit)[0]:
        y = float(sommets[surfaces[k]][:, 1].mean())
        niveaux.setdefault((batiment[surfaces[k][0]], round(y / 12)), []).append(k)
    mx, mz = metres_par_degre(CARTE)
    cadres = []
    for groupe in niveaux.values():
        q = np.concatenate([sommets[surfaces[k]] for k in groupe])
        bas, haut = q[:, [0, 2]].min(0) - 1, q[:, [0, 2]].max(0) + 1
        decal = np.array(PENCHE) * float(q[:, 1].mean())
        cadres.append((groupe, bas, haut, decal))
    cadres.sort(key=lambda c: -(c[2] - c[1])[1])
    # La finesse la plus grande qui fasse tenir tous les toits.
    m_par_px = next(m for m in np.arange(.30, 1, .02) if ranger(cadres, m))
    rangs = ranger(cadres, m_par_px)

    def photographier(cadre):
        _, bas, haut, decal = cadre
        b, h = bas + decal, haut + decal
        px = np.ceil((haut - bas) / m_par_px).astype(int)
        h = b + px * m_par_px
        photo = services.telecharger_ortho((LAT - h[1] / mz, LON + b[0] / mx, LAT - b[1] / mz, LON + h[0] / mx),
                                           int(px[0]), int(px[1]))
        if isinstance(photo, (bytes, bytearray)):
            return Image.open(io.BytesIO(photo)).convert('RGB')
        return (Image.fromarray(photo) if isinstance(photo, np.ndarray) else photo).convert('RGB')

    place = {}
    with ThreadPoolExecutor(4) as equipe:
        for (groupe, bas, _, _), coin, photo in zip(cadres, rangs, equipe.map(photographier, cadres)):
            image.paste(photo, coin)
            for k in groupe:
                place[k] = (*coin, bas)

    remplaces, k = 0, debut + len(sommets) + 1
    for rang, refs in enumerate(surfaces):
        while not lignes[k].startswith('refs'):
            k += 1
        t = np.array([[float(v) for v in l.split()[1:]] for l in lignes[k + 1:k + 1 + len(refs)]])
        px = np.c_[t[:, 0] * 512, (1 - t[:, 1]) * 512]
        if rang in place:
            x0, y0, bas = place[rang]
            px = np.array([x0, y0]) + (sommets[refs][:, [0, 2]] - bas) / m_par_px
        else:
            for flou, net in ((TOUR, TOUR_NETTE), (BARRE, BARRE_NETTE)):
                if (px[:, 0] >= flou[0]).all() and (px[:, 0] <= flou[1]).all() and \
                        (px[:, 1] >= flou[2]).all() and (px[:, 1] <= flou[3]).all():
                    px = np.c_[net[0] + (px[:, 0] - flou[0]) / (flou[1] - flou[0]) * (net[1] - net[0]),
                               net[2] + (px[:, 1] - flou[2]) / (flou[3] - flou[2]) * (net[3] - net[2])]
                    remplaces += 1
                    break
        for j, i in enumerate(refs):
            lignes[k + 1 + j] = '%d %.6f %.6f' % (i, px[j][0] / LARGEUR, 1 - px[j][1] / HAUTEUR)
        k += 1 + len(refs)
    k = next(i for i, l in enumerate(lignes) if l.startswith('texture '))
    lignes[k] = 'texture "defense.jpg"'
    image.save(sortie.with_name('defense.jpg'), quality=88)
    sortie.write_text('\n'.join(lignes))
    print('%d photos de toits à %.2f m par pixel, %d façades refaites'
          % (len(cadres), m_par_px, remplaces))


if __name__ == '__main__':
    main()

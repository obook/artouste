#!/usr/bin/env python3
"""Plaque l'orthophoto IGN sur les toits d'un modèle de monument.

Le modèle garde sa texture pour les murs. Une image est créée à côté, qui réunit
cette texture et la photo du dessus ; les toits plats sont raccordés à la photo.

La prise de vue n'est jamais exactement verticale : un toit y apparaît décalé
d'autant plus qu'il est haut. inclinaison_est et inclinaison_sud donnent ce
décalage en mètres par mètre de hauteur ; il se mesure sur une tour voisine.

Usage, avant asseoir_ac.py (la pose est lue dans monuments.txt) :
    toits_photo.py source.ac sortie.ac carte paris/monument.ac y_min \\
                   [inclinaison_est inclinaison_sud]

y_min écarte les surfaces plus basses, en mètres dans le repère du modèle.

Données : IGN Géoplateforme (BD ORTHO), Licence Ouverte Etalab 2.0.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import io
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from asseoir_ac import RACINE, lire_modele, lire_pose, metres_par_degre
from lidar import services

COTE = 1024          # côté de la photo dans l'image, en pixels
PLAT = 0.7           # part verticale de la normale au-delà de laquelle c'est un toit


def main():
    source, sortie, carte, fichier = sys.argv[1], Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    y_min = float(sys.argv[5])
    penche = tuple(map(float, sys.argv[6:8])) if len(sys.argv) > 7 else (0.0, 0.0)
    lon, lat, cap, ech_h, ech_v = lire_pose(carte, fichier)
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    x, z = ech_h * (sommets[:, 0] - centre[0]), ech_h * (sommets[:, 2] - centre[2])
    haut = ech_v * (sommets[:, 1] - sommets[:, 1].min())
    a = math.radians(cap)
    est = x * math.cos(a) - z * math.sin(a) + penche[0] * haut
    sud = x * math.sin(a) + z * math.cos(a) + penche[1] * haut

    demi = float(max(np.abs(est).max(), np.abs(sud).max())) + 2
    mx, mz = metres_par_degre(carte)
    photo = services.telecharger_ortho(
        (lat - demi / mz, lon - demi / mx, lat + demi / mz, lon + demi / mx), COTE, COTE)
    if isinstance(photo, (bytes, bytearray)):
        photo = Image.open(io.BytesIO(photo))
    elif isinstance(photo, np.ndarray):
        photo = Image.fromarray(photo)

    k = next(i for i, l in enumerate(lignes) if l.startswith('texture '))
    murs = Image.open(RACINE / 'assets/models/monuments' / Path(fichier).parent /
                      lignes[k].split('"')[1]).convert('RGB')
    image = Image.new('RGB', (murs.width + COTE, max(murs.height, COTE)))
    image.paste(murs, (0, 0))
    image.paste(photo.convert('RGB'), (murs.width, 0))
    nom = sortie.stem.replace('-ba', '').replace('-plat', '') + '-toits.jpg'
    image.save(sortie.with_name(nom), quality=88)
    lignes[k] = 'texture "%s"' % nom

    toits, k = 0, debut + len(sommets) + 1
    for refs in surfaces:
        while not lignes[k].startswith('refs'):
            k += 1
        q = sommets[refs]
        n = np.cross(q[1] - q[0], q[2] - q[0]) if len(refs) > 2 else np.zeros(3)
        toit = len(refs) > 2 and abs(n[1]) > PLAT * np.linalg.norm(n) and q[:, 1].min() >= y_min
        toits += toit
        for j, i in enumerate(refs):
            _, u, v = lignes[k + 1 + j].split()
            if toit:
                px = murs.width + (est[i] + demi) / (2 * demi) * COTE
                py = (sud[i] + demi) / (2 * demi) * COTE
            else:
                # Les textures d'origine se répètent parfois : on les ramène dans l'image.
                u, v = float(u), float(v)
                assert -.02 <= u <= 1.02 and -.02 <= v <= 1.02, 'texture répétée, non gérée'
                px, py = min(max(u, 0), 1) * murs.width, (1 - min(max(v, 0), 1)) * murs.height
            lignes[k + 1 + j] = '%d %.6f %.6f' % (i, px / image.width, 1 - py / image.height)
        k += 1 + len(refs)
    sortie.write_text('\n'.join(lignes))
    print('%d toits sur %d surfaces, %.2f m par pixel, image %s'
          % (toits, len(surfaces), 2 * demi / COTE, nom))


if __name__ == '__main__':
    main()

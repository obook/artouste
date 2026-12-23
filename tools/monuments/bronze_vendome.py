#!/usr/bin/env python3
"""Passe la colonne Vendôme en bronze patiné, beige dans le modèle d'origine.

Elle partage sa texture avec d'autres monuments : la portion qu'elle utilise est
copiée à part, teintée, et les coordonnées de texture sont ramenées dessus.

Usage, sur la colonne issue de decouper_ac.py :
    bronze_vendome.py colonne.ac sortie.ac
    (écrit aussi colonne_vendome-bronze.png à côté de sortie.ac)

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ATLAS = Path(__file__).resolve().parents[2] / 'assets/models/monuments/paris/Texture01.png'
COIN, COTE = (72, 292), 128                       # portion utilisée, en pixels
SOMBRE, CLAIR = (38, 58, 52), (128, 168, 152)     # patine, lue sur la photo IGN


def main():
    source, sortie = sys.argv[1], Path(sys.argv[2])
    atlas = Image.open(ATLAS).convert('RGB')
    x, y = COIN
    gris = np.asarray(atlas.crop((x, y, x + COTE, y + COTE)).convert('L'), float)[..., None] / 255
    teinte = np.array(SOMBRE) * (1 - gris) + np.array(CLAIR) * gris
    image = sortie.with_name('colonne_vendome-bronze.png')
    Image.fromarray(teinte.round().astype(np.uint8)).save(image)

    lignes = open(source, errors='replace').read().split('\n')
    k = 0
    while k < len(lignes):
        if lignes[k].startswith('texture '):
            lignes[k] = 'texture "%s"' % image.name
        elif lignes[k].startswith('refs'):
            for j in range(k + 1, k + 1 + int(lignes[k].split()[1])):
                i, u, v = lignes[j].split()
                u = (float(u) * atlas.width - x) / COTE
                v = 1 - ((1 - float(v)) * atlas.height - y) / COTE
                assert -.01 <= u <= 1.01 and -.01 <= v <= 1.01, 'texture hors de la portion copiée'
                lignes[j] = '%s %.6f %.6f' % (i, u, v)
        k += 1
    sortie.write_text('\n'.join(lignes))


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Fabrique la Voie lactée affichée dans le ciel de nuit (sky.frag).

Source : NASA SVS "Deep Star Maps 2020", fichier milkyway_2020_4k.exr (la Voie lactée
sans les étoiles brillantes), à télécharger depuis https://svs.gsfc.nasa.gov/4851/

Carte en coordonnées équatoriales : ascension droite 0 h au centre, croissante vers la
gauche, pôle nord céleste en haut. L'image garde la racine carrée de la lumière, que
sky.frag élève au carré : le ciel sombre garde ainsi ses nuances en 8 bits.

Dépendances : NumPy, Pillow et ffmpeg, qui lit le format EXR.

Usage : tools/.venv/bin/python tools/textures/voie_lactee.py milkyway_2020_4k.exr
"""

import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

LARGEUR, HAUTEUR = 4096, 2048
SORTIE = Path(__file__).resolve().parents[2] / "assets" / "textures" / "voie-lactee.jpg"


def main():
    brut = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[1], "-pix_fmt", "gbrpf32le",
                           "-f", "rawvideo", "-"], check=True, capture_output=True).stdout
    vert, bleu, rouge = np.frombuffer(brut, "<f4").reshape(3, HAUTEUR, LARGEUR)
    ciel = np.stack([rouge, vert, bleu], axis=-1)

    # Moyenne par paquets de quatre : elle gomme le bruit du fond.
    ciel = ciel.reshape(HAUTEUR // 2, 2, LARGEUR // 2, 2, 3).mean(axis=(1, 3))
    # Le fond du ciel est retiré, sinon toute la nuit s'éclaircit.
    fond, haut = np.percentile(ciel, (45, 99.7))
    ciel = np.sqrt(np.clip((ciel - fond) / (haut - fond), 0.0, 1.0))

    Image.fromarray((ciel * 255.0 + 0.5).astype(np.uint8)).save(SORTIE, quality=88)
    print(f"{SORTIE} : {SORTIE.stat().st_size // 1024} Ko")


if __name__ == "__main__":
    main()

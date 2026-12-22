#!/usr/bin/env python3
"""Fabrique le disque de la pleine lune affiché dans le ciel (sky.frag).

Source : mosaïque de la sonde LRO, NASA SVS "CGI Moon Kit" (domaine public),
fichier lroc_color_2k.jpg de 2048 x 1024 pixels, à télécharger depuis
https://svs.gsfc.nasa.gov/4720/

La carte est en longitude/latitude, centrée sur la face visible. On la projette
en vue lointaine (orthographique) : le disque remplit l'image, nord en haut.

Usage : python3 tools/textures/disque_lune.py lroc_color_2k.jpg
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

TAILLE = 512
SURECHANTILLONNAGE = 2

SORTIE = Path(__file__).resolve().parents[2] / "assets" / "textures" / "lune.jpg"


def projeter(carte):
    """Renvoie la face visible, vue de loin, et le masque du disque."""
    hauteur, largeur = carte.shape[:2]
    n = TAILLE * SURECHANTILLONNAGE
    axe = (np.arange(n) + 0.5) / n * 2.0 - 1.0
    x, y = np.meshgrid(axe, -axe)
    rayon = np.hypot(x, y)

    # Hors du disque, on prolonge le bord : pas de liseré noir dans les mipmaps.
    echelle = np.where(rayon > 0.999, 0.999 / rayon, 1.0)
    x, y = x * echelle, y * echelle
    longitude = np.arctan2(x, np.sqrt(1.0 - x * x - y * y))
    latitude = np.arcsin(y)

    colonne = ((longitude / (2.0 * np.pi) + 0.5) * largeur).astype(int) % largeur
    ligne = np.clip(((0.5 - latitude / np.pi) * hauteur).astype(int), 0, hauteur - 1)
    return carte[ligne, colonne], rayon < 1.0


def main():
    carte = np.asarray(Image.open(sys.argv[1]).convert("RGB"), dtype=float)
    disque, dedans = projeter(carte)

    # Étale les valeurs : les mers restent grises, les cratères clairs vont au blanc.
    bas, haut = np.percentile(disque[dedans], (0.5, 99.5))
    disque = np.clip((disque - bas) / (haut - bas), 0.0, 1.0) * 0.82 + 0.18

    image = Image.fromarray((disque * 255.0).astype(np.uint8))
    image.resize((TAILLE, TAILLE), Image.LANCZOS).save(SORTIE, quality=92)
    print(f"{SORTIE} : {SORTIE.stat().st_size // 1024} Ko")


if __name__ == "__main__":
    main()

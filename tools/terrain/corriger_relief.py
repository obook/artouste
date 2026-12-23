#!/usr/bin/env python3
"""Corrige les défauts du relevé IGN dans la carte de relief de Paris.

Le modèle de terrain LiDAR HD prend parfois un bâtiment pour du sol, ou garde la
trace d'un chantier. Chaque défaut est décrit par un disque et par la hauteur que
le sol ne doit pas dépasser, vers le haut ou vers le bas.

À relancer après chaque fabrication de heightmap.png. Relancé sur une carte déjà
corrigée, il ne change rien. Les tuiles de relief fin ne sont pas traitées.

Usage :
    corriger_relief.py [--essai]

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

RACINE = Path(__file__).resolve().parents[2]
DOSSIER = RACINE / 'assets/terrain/paris'

# Longitude, latitude, rayon en mètres, minimum, maximum, défaut.
DEFAUTS = (
    (2.235868, 48.892569, 80, None, 65.5, "toit de la Grande Arche pris pour du sol, jusqu'à 143 m"),
    (2.283010, 48.877910, 70, 39.5, None, 'fouille de 25 m sur la place de la porte Maillot'),
    (2.324145, 48.864525, 52, None, 32.1, 'bosse de 13 m dans le bassin des Tuileries'),
    (2.335856, 48.861014, 60, 33.9, None, 'trou de 9 m sous la pyramide du Louvre, hall vu à travers le verre'),
    (2.334050, 48.861450, 35, 33.9, None, 'trou de 9 m sous la pyramide inversée du Carrousel'),
)


def main():
    meta = {}
    for ligne in open(DOSSIER / 'terrain.txt'):
        t = ligne.split()
        if len(t) == 2 and not ligne.startswith('#'):
            meta[t[0]] = float(t[1])
    chemin = DOSSIER / 'heightmap.png'
    image = Image.open(chemin)
    niveaux = np.array(image)
    assert niveaux.max() > 255, 'heightmap 16 bits attendue'
    amplitude = meta['elev_max'] - meta['elev_min']
    haut = meta['elev_min'] + niveaux.astype(float) / 65535 * amplitude
    lignes, colonnes = haut.shape
    z, x = np.mgrid[0:lignes, 0:colonnes]
    est = (x / (colonnes - 1) - .5) * meta['width_m']
    sud = (z / (lignes - 1) - .5) * meta['height_m']

    corrige = niveaux.copy()
    for lon, lat, rayon, mini, maxi, nom in DEFAUTS:
        cx = ((lon - meta['lon_min']) / (meta['lon_max'] - meta['lon_min']) - .5) * meta['width_m']
        cz = (.5 - (lat - meta['lat_min']) / (meta['lat_max'] - meta['lat_min'])) * meta['height_m']
        dedans = np.hypot(est - cx, sud - cz) < rayon
        borne = np.clip(haut, mini, maxi)
        faux = dedans & (np.abs(borne - haut) > .01)
        corrige[faux] = np.round((borne[faux] - meta['elev_min']) / amplitude * 65535)
        print('%s : %d points corrigés%s' % (nom, faux.sum(), ', de %.0f à %.0f m' % (
            haut[faux].min(), haut[faux].max()) if faux.any() else ''))
    if '--essai' not in sys.argv and (corrige != niveaux).any():
        Image.fromarray(corrige.astype(np.uint16)).save(chemin, optimize=True)
        assert (np.array(Image.open(chemin)) == corrige).all()


if __name__ == '__main__':
    main()

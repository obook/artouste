#!/usr/bin/env python3
"""
turbine_dehors.py
Corrige les raies de running-outside.wav, la boucle turbine des vues extérieures.
Sur trois vidéos d'Alouette II, seul le sifflement à 9 000 Hz (raie 16 de
l'arbre) ressort ; la boucle de FlightGear en a deux autres aussi fortes, à
2 240 et 6 170 Hz (raies 4 et 11), qu'on ramène près du fond.

Partir du son d'origine, jamais d'un fichier déjà traité :
    git show c589eb7:assets/models/Alouette-II/Sounds/running-outside.wav \\
        > /tmp/dehors.wav
    python3 tools/sons/turbine_dehors.py /tmp/dehors.wav \\
        assets/models/Alouette-II/Sounds/running-outside.wav

Refaire ensuite turbine-stop.wav (arret_turbine.py), qui part de cette boucle.
Demande numpy et scipy.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys

import numpy as np
import scipy.io.wavfile as wavfile

SIFFLEMENT = 8971.0  # Hz, raie 16 de l'arbre
CORRECTIONS_DB = {4: -15.0, 7: -8.0, 11: -15.0, 16: 3.0}
LARGEUR = 90.0       # Hz, demi-largeur corrigée autour de chaque raie


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sr, son = wavfile.read(sys.argv[1])
    if sr != 44100 or son.ndim != 1 or son.dtype != np.int16:
        sys.exit("Il faut la boucle d'origine (mono, 16 bits, 44 100 Hz).")
    # La boucle entière d'un coup : elle reste une boucle, sans raccord à refaire.
    spectre = np.fft.rfft(son / 32768)
    hz = np.fft.rfftfreq(len(son), 1 / sr)
    gain_db = np.zeros(len(hz))
    for rang, db in CORRECTIONS_DB.items():
        ecart = np.abs(hz - rang * SIFFLEMENT / 16) / LARGEUR
        gain_db += db * np.clip(2 - 2 * ecart, 0, 1)
    corrige = np.fft.irfft(spectre * 10 ** (gain_db / 20), len(son))
    if np.abs(corrige).max() >= 1:
        corrige *= 0.99 / np.abs(corrige).max()
    wavfile.write(sys.argv[2], sr, np.round(corrige * 32767).astype(np.int16))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
demarrage_turbine.py
Ajoute à turbine-start.wav le début qui lui manque. L'enregistrement de
FlightGear commence turbine déjà lancée, à 6 % : on fabrique le claquement du
relais, le démarreur électrique et le lancement depuis l'arrêt. Niveaux et
durées sont calés sur la vidéo d'un démarrage réel ; rien n'en est extrait.
Le palier final est prolongé, pour laisser au moteur audio le temps d'un fondu
vers la boucle turbine (RELAIS_S dans AudioEngineImpl.hpp).

Partir du son d'origine, jamais d'un fichier déjà traité :
    git show 8e3dc9b:assets/models/Alouette-II/Sounds/turbine-start.wav \\
        > /tmp/origine.wav
    python3 tools/sons/demarrage_turbine.py /tmp/origine.wav \\
        assets/models/Alouette-II/Sounds/turbine-start.wav

Si la durée change, reprendre TURBINE_START_TIME (constants.hpp) et MONTEE
(Turbine.cpp), relevés sur ce son. Demande numpy et scipy.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys

import numpy as np
import scipy.io.wavfile as wavfile
import scipy.signal as signal

DUREE_ORIGINE = 48.63  # s
SILENCE = 0.12         # s de silence au début du son d'origine
LANCEMENT = 2.4        # s, de l'arrêt à la vitesse normale du son d'origine
MARGE = 0.1            # s avant le relais
AVANCE_RELAIS = 0.15   # s entre le relais et la mise en rotation
DEMARREUR = 6.0        # s, effacement compris
PALIER = (44.2, 45.6)  # s, passage stable du son d'origine, répété à la fin
REPRISES = 8           # nombre de répétitions
RACCORD = 0.4          # s de fondu entre deux répétitions


def lancement(son, sr):
    """Lit le son en partant de l'arrêt jusqu'à sa vitesse normale."""
    t = np.arange(int(LANCEMENT * sr)) / sr
    vitesse = 1 - (1 - t / LANCEMENT) ** 1.8
    position = SILENCE * sr + np.cumsum(vitesse)
    corps = np.concatenate(
        [np.interp(position, np.arange(len(son)), son), son[int(position[-1]):]])
    # L'origine s'ouvre en fondu : on relève ses premières secondes au niveau réel.
    t = np.arange(len(corps)) / sr
    fenetre = np.hanning(sr // 4)
    niveau = np.sqrt(signal.fftconvolve(corps ** 2, fenetre / fenetre.sum(), "same") + 1e-12)
    cible = 10 ** (np.interp(t, [0, 0.4, 1.4, 2.6, 5.5], [-46, -30, -20, -16.5, -15]) / 20)
    retour = np.clip((t - 4.0) / 2.0, 0, 1)
    return corps * (np.clip(cible / niveau, 0, 5) * (1 - retour) + retour)


def prolonger(son, sr):
    """Remplace l'extinction finale par le palier répété, puis un fondu d'une seconde."""
    debut, fin = (int(t * sr) for t in PALIER)
    n, jeu = int(RACCORD * sr), int(0.02 * sr)
    montee = np.sin(np.linspace(0, np.pi / 2, n)) ** 2
    sortie = son[:fin].copy()
    for _ in range(REPRISES):
        # Décalage qui met les sifflements en phase au raccord.
        accord = np.correlate(son[debut:debut + n + jeu], sortie[-n:], "valid")
        i = debut + int(np.argmax(accord))
        a, b = sortie[-n:], son[i:i + n]
        lien = np.sum(a * b) / np.sqrt(np.sum(a * a) * np.sum(b * b))
        # Puissance constante quelle que soit la ressemblance des deux passages.
        puissance = (1 - montee) ** 2 + montee ** 2 + 2 * lien * montee * (1 - montee)
        sortie[-n:] = (a * (1 - montee) + b * montee) / np.sqrt(puissance)
        sortie = np.concatenate([sortie, son[i + n:fin]])
    sortie[-sr:] *= np.linspace(1, 0, sr)
    return sortie


def demarreur(sr, hasard):
    """Grondement et denture du démarreur, qui s'effacent à mesure que ça monte."""
    t = np.arange(int(DEMARREUR * sr)) / sr
    phase = 2 * np.pi * np.cumsum(45 * (1 - np.exp(-t / 1.1))) / sr
    enveloppe = (1 - np.exp(-t / 0.08)) * np.interp(t, [0, 2.2, DEMARREUR], [1, 0.8, 0])
    filtre = signal.butter(2, [110, 480], "band", fs=sr, output="sos")
    bruit = signal.sosfilt(filtre, hasard.standard_normal(len(t)))
    grondement = bruit / bruit.std() * (1 + 0.5 * np.sin(phase))
    denture = 2 * sum(np.sin(k * phase) / k for k in (5, 10, 15))
    return enveloppe * (0.030 * grondement + 0.016 * denture)


def contact(sr, hasard, force):
    """Claquement sec, puis résonance de la cellule pendant environ 60 ms."""
    t = np.arange(int(0.35 * sr)) / sr
    coup = hasard.standard_normal(len(t)) * np.exp(-t / 0.004)
    for hz, amplitude, tau in ((780, 0.5, 0.012), (1950, 0.45, 0.009),
                               (3400, 0.3, 0.006), (130, 0.9, 0.025)):
        coup += amplitude * np.sin(2 * np.pi * hz * t) * np.exp(-t / tau)
    filtre = signal.butter(2, [450, 4500], "band", fs=sr, output="sos")
    queue = signal.sosfilt(filtre, hasard.standard_normal(len(t)))
    queue *= (1 - np.exp(-t / 0.002)) * np.exp(-t / 0.040) / queue.std()
    coup = coup / np.abs(coup).max() + 0.16 * queue
    return force * coup / np.abs(coup).max()


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    sr, son = wavfile.read(sys.argv[1])
    if son.ndim != 1 or son.dtype != np.int16 or abs(len(son) / sr - DUREE_ORIGINE) > 0.05:
        sys.exit("Ce n'est pas le turbine-start.wav d'origine (48,63 s, mono, 16 bits).")
    hasard = np.random.default_rng(3130)  # graine fixe : même fichier à chaque fois
    corps = lancement(prolonger(son / 32768, sr), sr)
    marge, avance = int(MARGE * sr), int(AVANCE_RELAIS * sr)
    sortie = np.zeros(marge + avance + len(corps))

    def poser(morceau, debut):
        sortie[debut:debut + len(morceau)] += morceau

    poser(corps, marge + avance)
    poser(demarreur(sr, hasard), marge + avance)
    poser(contact(sr, hasard, 0.48), marge)
    poser(contact(sr, hasard, 0.28), marge + int(0.018 * sr))  # rebond du relais
    if np.abs(sortie).max() >= 1:
        sys.exit("Le son sature.")
    wavfile.write(sys.argv[2], sr, np.round(sortie * 32767).astype(np.int16))


if __name__ == "__main__":
    main()

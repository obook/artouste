#!/usr/bin/env python3
"""
arret_turbine.py
Fabrique turbine-stop.wav, l'arrêt de la turbine depuis le plein régime, à
partir des sons du jeu. Ralentir la boucle turbine faisait glisser le souffle et
toutes les raies ensemble, comme une bande qui s'arrête. Ici on sépare le
sifflement du son de démarrage de son souffle, puis on le rejoue en descente
continue sur la courbe d'extinction du jeu, le souffle restant en place.

Le son de démarrage est celui d'origine, sans le relais ajouté après coup :
    git show 8e3dc9b:assets/models/Alouette-II/Sounds/turbine-start.wav \\
        > /tmp/origine.wav
    python3 tools/sons/arret_turbine.py /tmp/origine.wav \\
        assets/models/Alouette-II/Sounds/running-outside.wav \\
        assets/models/Alouette-II/Sounds/turbine-stop.wav

DUREE et EXPOSANT reprennent TURBINE_STOP_TIME et EXTINCTION_EXPOSANT
(constants.hpp) : le moteur audio place la lecture d'après le régime, il faut
refaire le son si elles changent. Demande numpy et scipy.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys

import numpy as np
import scipy.io.wavfile as wavfile
import scipy.signal as signal

SIFFLEMENT = 8971.0  # Hz au régime nominal, raie 16 de l'arbre
ARBRE = SIFFLEMENT / 16
DUREE, EXPOSANT = 30.0, 2.2
FIN = 45.6           # s : au-delà, le son d'origine s'éteint et la raie se perd
ENVELOPPE_PAS = 441  # échantillons entre deux points d'enveloppe


def passe_bas(ordre, hz, sr):
    return signal.butter(ordre, hz, fs=sr, output="sos")


def suivre_regime(son, sr):
    """Régime au fil du son, lu sur les raies 16 et 27 de l'arbre."""
    n = 16384
    hz = np.fft.rfftfreq(n, 1 / sr)
    f, instants, regimes = 6030.0, [], []
    for t in np.arange(FIN, 0.25, -0.05):
        i = int(t * sr) - n // 2
        if i < 0:
            break
        spectre = np.abs(np.fft.rfft(son[i:i + n] * np.hanning(n)))
        essais = np.linspace(f * 0.97, f * 1.01, 600)
        f = essais[np.argmax(np.log(np.interp(essais, hz, spectre) + 1e-4)
                             + 0.5 * np.log(np.interp(essais * 27 / 16, hz, spectre) + 1e-4))]
        instants.append(t)
        regimes.append(f / SIFFLEMENT)
    return np.array(instants[::-1]), signal.savgol_filter(regimes[::-1], 31, 3)


def phase_arbre(son, sr, instants, regimes):
    """Phase de l'arbre, affinée sur celle du sifflement lui-même."""
    t = np.arange(len(son)) / sr
    phase = 2 * np.pi * np.cumsum(np.interp(t, instants, regimes) * ARBRE) / sr
    lent = passe_bas(2, 4, sr)
    for coupure in (20, 10):
        c = signal.sosfiltfilt(passe_bas(3, coupure, sr), son * np.exp(-16j * phase))
        ecart, poids = np.angle(c[1:] * np.conj(c[:-1])), np.abs(c[1:]) ** 2
        phase[1:] += np.cumsum(signal.sosfiltfilt(lent, ecart * poids)
                               / (signal.sosfiltfilt(lent, poids) + 1e-9)) / 16
    return phase


def separer(son, sr, phase):
    """Enveloppe de chaque raie de l'arbre, et le souffle débarrassé d'elles."""
    etroit, large = passe_bas(3, 5, sr), passe_bas(3, 60, sr)
    zone = slice(3 * sr, 44 * sr)
    enveloppes, souffle = {}, son.copy()
    for k in range(3, 70):
        raie = signal.sosfiltfilt(etroit, son * np.exp(-1j * k * phase))
        fond = signal.sosfiltfilt(etroit, son * np.exp(-1j * (k + 0.5) * phase))
        if np.mean(np.abs(raie[zone]) ** 2) > 2.5 * np.mean(np.abs(fond[zone]) ** 2):
            enveloppes[k] = raie[::ENVELOPPE_PAS]
            bande = signal.sosfiltfilt(large, souffle * np.exp(-1j * k * phase))
            souffle -= 2 * np.real(bande * np.exp(1j * k * phase))
    return enveloppes, souffle


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    sr, son = wavfile.read(sys.argv[1])
    sr_boucle, boucle = wavfile.read(sys.argv[2])
    if sr_boucle != sr or abs(len(son) / sr - 48.63) > 0.05:
        sys.exit("Il faut le turbine-start.wav d'origine (48,63 s) et une boucle à la même cadence.")
    son, boucle = son / 32768, boucle / 32768

    instants, regimes = suivre_regime(son, sr)
    phase = phase_arbre(son, sr, instants, regimes)
    enveloppes, souffle = separer(son, sr, phase)

    n = int(DUREE * sr)
    t = np.arange(n) / sr
    regime = np.clip(1 - t / DUREE, 0, 1) ** EXPOSANT
    # Instant du son d'origine au même régime ; au-dessus du palier, on y reste.
    croissant = np.maximum.accumulate(regimes) + np.arange(len(regimes)) * 1e-9
    source = np.interp(regime, croissant, instants)
    haut = regime > croissant[-1]
    source[haut] = source[~haut][0] - (t[haut].max() - t[haut]) * 0.3

    # Sifflement : enveloppes d'origine, phase continue de la descente.
    descente = 2 * np.pi * np.cumsum(regime * ARBRE) / sr
    sifflement = np.zeros(n)
    for k, e in enveloppes.items():
        points = np.arange(len(e)) * ENVELOPPE_PAS / sr
        a = np.interp(source, points, e.real) + 1j * np.interp(source, points, e.imag)
        sifflement += (2 * np.real(a * np.exp(1j * k * descente))
                       * np.clip((15000 - k * regime * ARBRE) / 1000, 0, 1))

    # Souffle : longs morceaux fondus. Sans raie, les raccords ne s'entendent pas.
    hasard = np.random.default_rng(3130)  # graine fixe : même fichier à chaque fois
    longueur = int(0.4 * sr)
    moitie = longueur // 2
    fenetre = np.sqrt(np.hanning(longueur + 1)[:longueur])
    fond = np.zeros(n + longueur)
    for d in range(0, n, moitie):
        # Pas avant 8 s : plus tôt, les raies sont trop serrées pour être séparées.
        instant = max(source[min(d + moitie, n - 1)], 8) + hasard.uniform(-0.3, 0.3)
        c = min(max(int(instant * sr), moitie), int(45.4 * sr))
        fond[d:d + longueur] += souffle[c - moitie:c + moitie] * fenetre

    # Niveau régulier, effacé sous 10 % de régime.
    lissage = np.hanning(sr) / np.hanning(sr).sum()
    cible = 10 ** (np.interp(regime, [0, 0.015, 0.05, 0.12, 0.3, 1],
                             [-70, -42, -27, -20, -16, -15]) / 20)

    def regler(x, part):
        niveau = np.sqrt(signal.fftconvolve(x ** 2, lissage, "same") + 1e-10)
        return x * np.minimum(part * cible / niveau, 12)

    sortie = regler(sifflement, 0.75) + regler(fond[:n], 0.66)

    # Au départ, la boucle du plein régime, dont le souffle tombe avec la flamme.
    position = np.cumsum(regime) % (len(boucle) - 1)
    plein = np.interp(position, np.arange(len(boucle)), boucle) * 0.5
    part = np.clip(t / 2.5, 0, 1)
    sortie = sortie * np.sqrt(part) + plein * np.sqrt(1 - part)
    if np.abs(sortie).max() >= 1:
        sys.exit("Le son sature.")
    wavfile.write(sys.argv[3], sr, np.round(sortie * 32767).astype(np.int16))


if __name__ == "__main__":
    main()

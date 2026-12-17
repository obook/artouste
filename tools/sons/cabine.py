#!/usr/bin/env python3
"""
cabine.py
Fabrique les sons de cabine à partir des sons du jeu : démarrage, arrêt, turbine
au plein régime, pales et transmission. Leur timbre est recalé, bande par bande,
sur trois vidéos prises en cabine d'Alouette II ; rien n'en est extrait, seuls
les relevés ci-dessous en viennent.

Ce qui fait la cabine : des graves devant le sifflement, un sifflement presque
effacé au plein régime, un chant d'engrenages à 1 550 et 1 950 Hz et un bourdon
à 97 Hz, qui suivent le rotor et non la turbine.

    git show 8e3dc9b:assets/models/Alouette-II/Sounds/turbine-start.wav \\
        > /tmp/origine.wav
    python3 tools/sons/cabine.py /tmp/origine.wav \\
        assets/models/Alouette-II/Sounds

Le démarrage et l'arrêt ont la même durée et le même déroulé que les sons
extérieurs : le jeu les lit ensemble et passe de l'un à l'autre avec la vue.
Demande numpy et scipy.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
import scipy.io.wavfile as wavfile
import scipy.signal as signal

import arret_turbine as arret
import demarrage_turbine as demarrage

SR = 44100
RALENTI = 0.671  # régime d'embrayage (RALENTI_ACCELERE)

# Bandes de fréquence (centres, Hz) et niveau du fond relevé en cabine, en dB par
# hertz, les raies mises à part. Zéro : moyenne de 100 à 550 Hz au ralenti accéléré,
# soit REFERENCE dans l'échelle où SIFFLEMENT_DB a été relevé.
REFERENCE = -46.5
BANDES = np.array([40, 100, 180, 320, 550, 900, 1500, 2500, 4000, 6000, 9000, 14000.0])
REGIMES = np.array([0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.64, RALENTI])
FOND = np.array([
    [-13, -12, -12, -14, -20, -25, -32, -33, -37, -42, -62, -66],
    [-11, -8, -7, -7, -11, -17, -25, -19, -23, -30, -49, -49],
    [-12, -10, -6, -4, -8, -15, -24, -14, -23, -19, -41, -50],
    [-12, -8, -6, -3, -7, -15, -22, -12, -17, -18, -43, -46],
    [-6, -3, -1, -2, -6, -15, -22, -19, -16, -24, -40, -44],
    [-5, -1, -1, 0, -7, -16, -24, -27, -11, -27, -41, -49],
    [-6, -2, 0, -1, -6, -15, -22, -27, -21, -28, -41, -48],
    [-3, 0, 0, -3, -9, -16, -23, -28, -20, -21, -40, -51],
    [-5, -1, 0, -2, -10, -15, -24, -29, -28, -24, -43, -49],
    [-7, -2, 0, 1, -8, -14, -22, -26, -26, -20, -41, -46],
    [-4, 0, 3, 2, -5, -11, -19, -24, -27, -19, -43, -44.0]]) + REFERENCE
SANS_FLAMME = np.array([-12, -12, -12, -16, -20, -25, -29, -22, -31, -38, -56, -65.0]) + REFERENCE
PLEIN_REGIME = np.array([-6.4, 1.3, 2.2, 0.1, -3.6, -8.5, -14.5, -19.9, -22.8, -20.3,
                         -35.5, -36.4])
ALLUMAGE = 0.17          # régime où la flamme prend et apporte les graves
SIFFLEMENT_DB = -3.0     # le sifflement en cabine par rapport au dehors
SIFFLEMENT_EMBRAYAGE_DB = -9.0  # par rapport aux graves (80-500 Hz), au ralenti accéléré

# Avant l'allumage la cabine reste discrète : niveau relevé, en dB sous le palier du
# ralenti accéléré, selon le temps du son de démarrage (s).
DISCRET_S = [0, 0.5, 1.5, 3, 10.5, 12.5]
DISCRET_DB = [-32, -22, -17, -14, -13, -6]

# Engrenages : fréquence au plein régime et part de chacun. 1 550 Hz domine, 29 dB
# au-dessus de la densité du fond ; le bourdon de 97 Hz, 24 dB.
ENGRENAGES = [(1548, 1.0), (1948, 0.45), (3096, 0.12), (3896, 0.12), (1130, 0.12), (974, 0.15)]
CHANT_DB, BOURDON_HZ, BOURDON_DB = 29.0, 97, 24.0

BATTEMENTS = 50          # dans la boucle rotor-inside.wav
CADENCE = 17.55          # battements par seconde au plein régime (360 tr/min, trois pales)

# Volumes du jeu en vue cabine, collectif en bas (AudioEngine.cpp, viewMix) : les
# fichiers sont écrits pour retomber sur le bon équilibre une fois ces volumes appliqués.
# Seuls leurs rapports comptent : le jeu les multiplie tous par le même facteur.
VOLUME_TURBINE, VOLUME_ROTOR, VOLUME_PONCTUEL = 0.35 * 0.80, 0.35 * 0.70, 0.70 * 0.80

BORDS = np.concatenate([[20], np.sqrt(BANDES[1:] * BANDES[:-1]), [18000]])


def en_cercle(filtre, x, marge=2 * SR):
    """Filtre une boucle sans claquement à ses deux bouts."""
    marge = min(marge, len(x))
    return filtre(np.concatenate([x[-marge:], x, x[:marge]]))[marge:marge + len(x)]


def fond(x):
    """Densité du fond par bande, en dB, les raies écartées."""
    hz, p = signal.welch(x, SR, nperseg=4096)
    p = signal.medfilt(p, 31) * 1.4
    return np.array([10 * np.log10(p[(hz >= a) & (hz < b)].mean() + 1e-20)
                     for a, b in zip(BORDS, BORDS[1:])])


def egaliser(x, gains_db):
    """Applique un gain par bande à une boucle."""
    hz = np.concatenate([[0], BANDES, [SR / 2]])
    gains = 10 ** (np.concatenate([[gains_db[0]], gains_db, [gains_db[-1]]]) / 20)
    noyau = signal.firwin2(2049, hz / (SR / 2), gains)
    return en_cercle(lambda y: signal.fftconvolve(y, noyau, "same"), x)


def colorer(x, gains_db):
    """Applique des gains par bande qui changent au fil du son (gains_db(instants))."""
    hz, t, z = signal.stft(x, SR, nperseg=2048)
    lf = np.log(np.maximum(hz, 20))
    gains = np.array([np.interp(lf, np.log(BANDES), g) for g in gains_db(t)]).T
    return signal.istft(z * 10 ** (gains / 20), SR, nperseg=2048)[1][:len(x)]


def efficace(x):
    return np.sqrt(np.mean(x ** 2))


class Demarrage:
    """Sifflement et souffle du son d'origine, séparés."""

    def __init__(self, son):
        self.instants, self.regimes = arret.suivre_regime(son, SR)
        self.phase = arret.phase_arbre(son, SR, self.instants, self.regimes)
        self.raies, self.souffle = arret.separer(son, SR, self.phase)
        self.t = np.arange(len(son)) / SR
        self.regime = np.interp(self.t, self.instants, self.regimes)
        dehors = []
        for r in REGIMES:
            i = int(self.instants[np.argmin(np.abs(self.regimes - r))] * SR)
            dehors.append(fond(son[max(i - int(0.6 * SR), 0):i + int(0.6 * SR)]))
        self.gains = signal.savgol_filter(FOND - np.array(dehors), 5, 1, axis=0)

    def gains_souffle(self, regime, flamme):
        """Gains du souffle (dB) selon le régime ; flamme : 0 éteinte, 1 allumée."""
        g = np.array([np.interp(regime, REGIMES, colonne) for colonne in self.gains.T]).T
        return g + (np.clip(SANS_FLAMME - FOND[0], -15, 0)
                    * (1 - np.broadcast_to(flamme, len(g)))[:, None])

    def sifflement(self, source, regime, phase, retrait_db=0.0):
        """Rejoue les raies lues aux instants 'source', à la phase d'arbre donnée."""
        y = np.zeros(len(source))
        for k, e in self.raies.items():
            points = np.arange(len(e)) * arret.ENVELOPPE_PAS / SR
            a = np.interp(source, points, e.real) + 1j * np.interp(source, points, e.imag)
            hz = k * regime * arret.ARBRE
            gain = (SIFFLEMENT_DB + retrait_db - 12 * np.clip(hz / 6000 - 1, 0, 2)
                    - 25 * np.clip(k * regime / 16 - RALENTI, 0, 1) / 0.33)
            y += 2 * np.real(a * np.exp(1j * k * phase)) * 10 ** (gain / 20)
        return y

    def souffle_en_morceaux(self, centres, n, hasard):
        """Souffle recollé en longs morceaux fondus, pris autour de 'centres'."""
        longueur = int(0.4 * SR)
        moitie = longueur // 2
        fenetre = np.sqrt(np.hanning(longueur + 1)[:longueur])
        y = np.zeros(n + longueur)
        for d in range(0, n, moitie):
            c = int(np.clip((centres(min(d + moitie, n - 1)) + hasard.uniform(-0.3, 0.3)) * SR,
                            moitie, 45.4 * SR))
            y[d:d + longueur] += self.souffle[c - moitie:c + moitie] * fenetre
        return y[:n]


def son_demarrage(d, hasard, duree):
    """Montée recalée, palier prolongé, puis le même début que le son extérieur."""
    fin = int(45.4 * SR)
    # Sous 27 % de régime, le sifflement perce à peine en cabine.
    retrait = np.interp(d.regime, [0.2, 0.27], [-12, 0])
    montee = d.sifflement(d.t, d.regime, d.phase, retrait) + colorer(
        d.souffle, lambda t: d.gains_souffle(
            np.interp(t, d.t, d.regime),
            np.clip((np.interp(t, d.t, d.regime) - ALLUMAGE) / 0.03, 0, 1)))
    n = int(9 * SR)
    t = np.arange(n) / SR
    va_et_vient = 45.35 - np.abs((t + 1.1) % 2.2 - 1.1)
    phase = d.phase[fin - 1] + 2 * np.pi * RALENTI * arret.ARBRE * t
    palier = d.sifflement(va_et_vient, np.full(n, RALENTI), phase)
    souffle = colorer(d.souffle_en_morceaux(lambda _: 44.7, n, hasard),
                      lambda instants: np.tile(d.gains[-1], (len(instants), 1)))
    souffle[:int(0.2 * SR)] *= np.sqrt(np.linspace(0, 1, int(0.2 * SR)))
    corps = np.concatenate([montee[:fin], palier + souffle])
    corps *= 0.16 / efficace(corps[-5 * SR:])  # niveau attendu par demarrage.lancement
    corps = demarrage.lancement(corps, SR)

    marge = int(demarrage.MARGE * SR)
    avance = marge + int(demarrage.AVANCE_RELAIS * SR)
    y = np.zeros(int(duree * SR))
    corps = corps[:len(y) - avance]
    y[avance:avance + len(corps)] += corps
    etouffer = signal.butter(2, 1500, fs=SR, output="sos")
    moteur = signal.sosfilt(etouffer, demarrage.demarreur(SR, hasard))
    y[avance:avance + len(moteur)] += 0.6 * moteur

    # Niveau du début calé sur la vidéo, puis laissé à lui-même après l'allumage.
    t = np.arange(len(y)) / SR
    fenetre = np.hanning(SR // 2) / np.hanning(SR // 2).sum()
    niveau = np.sqrt(signal.fftconvolve(y ** 2, fenetre, "same") + 1e-10)
    cible = efficace(y[46 * SR:50 * SR]) * 10 ** (np.interp(t, DISCRET_S, DISCRET_DB) / 20)
    libre = np.clip((t - 12.5) / 3, 0, 1)
    y *= (cible / niveau) ** (1 - libre)

    for decalage, force in ((0, 0.48), (0.018, 0.28)):
        i = marge + int(decalage * SR)
        coup = signal.sosfilt(etouffer, demarrage.contact(SR, hasard, force))
        y[i:i + len(coup)] += 0.6 * coup
    y[-SR:] *= np.linspace(1, 0, SR)
    return y


def son_arret(d, plein, hasard):
    """Arrêt depuis le plein régime : le son part de la boucle, la flamme s'éteint."""
    t = np.arange(int(arret.DUREE * SR)) / SR
    regime = np.clip(1 - t / arret.DUREE, 0, 1) ** arret.EXPOSANT
    croissant = np.maximum.accumulate(d.regimes) + np.arange(len(d.regimes)) * 1e-9
    source = np.interp(regime, croissant, d.instants)
    haut = regime > croissant[-1]
    source[haut] = source[~haut][0] - (t[haut].max() - t[haut]) * 0.3
    y = d.sifflement(source, regime, 2 * np.pi * np.cumsum(regime * arret.ARBRE) / SR)
    souffle = d.souffle_en_morceaux(lambda i: max(source[i], 8), len(t), hasard)
    y += colorer(souffle, lambda x: d.gains_souffle(
        np.maximum(np.interp(x, t, regime), REGIMES[0]), np.exp(-x / 1.2)))
    return y * np.clip(regime / 0.06, 0, 1), t, regime


def boucle_sifflement(d, niveau_graves):
    """Sifflement seul, au plein régime : le jeu le joue pendant l'embrayage et
    l'efface en approchant du nominal, ce que la boucle turbine ne peut pas faire."""
    n = int(9.6 * SR)  # quatre allers-retours dans le palier, sans raccord
    t = np.arange(n) / SR
    source = 45.4 - np.abs((t + 1.2) % 2.4 - 1.2)
    e = d.raies[16]
    points = np.arange(len(e)) * arret.ENVELOPPE_PAS / SR
    a = np.interp(source, points, e.real) + 1j * np.interp(source, points, e.imag)
    hz = round(arret.SIFFLEMENT * n / SR) * SR / n
    y = np.real(a * np.exp(2j * np.pi * hz * t))
    return y * niveau_graves * 10 ** (SIFFLEMENT_EMBRAYAGE_DB / 20) / efficace(y)


def separer_engrenages(boucle):
    """Boucle turbine sans ses raies d'engrenages, et l'enveloppe de la plus nette."""
    n = len(boucle)
    hz, p = signal.welch(boucle, SR, nperseg=32768)
    e = 10 * np.log10(p + 1e-20)
    e -= signal.medfilt(e, 101)
    pics, _ = signal.find_peaks(np.where((hz > 450) & (hz < 5200), e, 0), height=7, distance=5)
    etroit = signal.butter(3, 6, fs=SR, output="sos")
    t, propre, enveloppes = np.arange(n) / SR, boucle.copy(), {}
    for f in np.round(hz[pics] * n / SR) * SR / n:  # nombre entier de périodes par boucle
        a = en_cercle(lambda x: signal.sosfiltfilt(etroit, x),
                      propre * np.exp(-2j * np.pi * f * t))
        propre -= 2 * np.real(a * np.exp(2j * np.pi * f * t))
        enveloppes[f] = a
    nette = enveloppes[min(enveloppes, key=lambda f: abs(f - 1915))]
    return propre, nette / efficace(np.abs(nette))


def pales_a_la_cadence(boucle):
    """La boucle d'origine bat trop vite : on en écarte les battements."""
    n, periode = len(boucle), len(boucle) / BATTEMENTS
    e = np.convolve(np.abs(boucle), np.hanning(700), "same")
    rangs = np.arange(BATTEMENTS) * periode
    depart = max(np.arange(0, periode, 10), key=lambda q: e[(q + rangs).astype(int) % n].sum())
    centres = (depart + rangs).astype(int)
    total, demi = int(BATTEMENTS * SR / CADENCE), int(periode)
    k = np.arange(-demi, demi)
    pas = (CADENCE / (SR / periode)) ** 0.35  # comme Pales.cpp : un peu plus longs et graves
    lecture = np.arange(0, 2 * demi - 1, pas)
    y = np.zeros(total)
    for i, c in enumerate(centres):
        grain = boucle[(c + k) % n] * (0.5 + 0.5 * np.cos(np.pi * k / demi))
        grain = np.interp(lecture, np.arange(2 * demi), grain)
        np.add.at(y, (int(i * SR / CADENCE) + np.arange(len(grain))) % total, grain)
    return y


def transmission(enveloppe, niveau):
    """Chant d'engrenages et bourdon, en boucle au plein régime."""
    n = len(enveloppe)
    t = np.arange(n) / SR
    y = np.zeros(n)
    for rang, (f, part) in enumerate(ENGRENAGES + [(BOURDON_HZ, None)]):
        f = round(f * n / SR) * SR / n
        a = np.roll(enveloppe, 37777 * rang)
        if part is None:
            puissance = 10 ** ((niveau[1] + BOURDON_DB) / 10)
        else:
            puissance = 10 ** ((niveau[6] + CHANT_DB) / 10) * part ** 2
        y += np.sqrt(2 * puissance) * np.real(a * np.exp(2j * np.pi * f * t))
    return y


def lire(chemin):
    sr, x = wavfile.read(chemin)
    x = (x.astype(float) - 128) / 128 if x.dtype == np.uint8 else x / 32768
    return x if sr == SR else signal.resample_poly(x, SR // sr, 1)


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    origine, dossier = lire(sys.argv[1]), Path(sys.argv[2])
    if abs(len(origine) / SR - demarrage.DUREE_ORIGINE) > 0.05:
        sys.exit("Il faut le turbine-start.wav d'origine (48,63 s).")
    hasard = np.random.default_rng(3130)  # graine fixe : mêmes fichiers à chaque fois

    # Plein régime : turbine et pales recalées ensemble, transmission par-dessus.
    turbine, enveloppe = separer_engrenages(lire(dossier / "running-inside.wav"))
    pales = pales_a_la_cadence(lire(dossier / "rotor-inside.wav"))
    n = 10 * SR
    ensemble = (VOLUME_TURBINE * np.resize(turbine, n) + VOLUME_ROTOR * np.resize(pales, n))
    correction = PLEIN_REGIME - 60 - fond(ensemble)
    turbine, pales = egaliser(turbine, correction), egaliser(pales, correction)
    engrenages = transmission(enveloppe, PLEIN_REGIME - 60) / VOLUME_ROTOR

    d = Demarrage(origine)
    duree = len(lire(dossier / "turbine-start.wav")) / SR
    demarre = son_demarrage(d, hasard, duree)
    # Au relais, la boucle joue au ralenti accéléré : même niveau des deux côtés.
    lecture = (np.arange(8 * SR) * RALENTI) % (len(turbine) - 1)
    ralentie = VOLUME_TURBINE * np.interp(lecture, np.arange(len(turbine)), turbine)
    niveau = efficace(ralentie) / VOLUME_PONCTUEL
    demarre *= niveau / efficace(demarre[46 * SR:50 * SR])
    arrete, t, regime = son_arret(d, turbine, hasard)
    arrete *= niveau / efficace(arrete[5 * SR:7 * SR])
    depart = np.interp(np.cumsum(regime) % (len(turbine) - 1), np.arange(len(turbine)), turbine)
    part = np.clip(t / 1.5, 0, 1)
    arrete = (arrete * np.sqrt(part)
              + depart * VOLUME_TURBINE / VOLUME_PONCTUEL * np.sqrt(1 - part))

    graves = signal.sosfilt(signal.butter(3, [80, 500], "band", fs=SR, output="sos"), ralentie)
    siffle = boucle_sifflement(d, efficace(graves)) / VOLUME_TURBINE

    sons = {"sifflement-inside.wav": siffle,
            "turbine-start-inside.wav": demarre, "turbine-stop-inside.wav": arrete,
            "turbine-inside.wav": turbine, "pales-inside.wav": pales,
            "transmission-inside.wav": engrenages}
    gain = 0.95 / max(np.abs(x).max() for x in sons.values())
    for nom, x in sons.items():
        wavfile.write(dossier / nom, SR, np.round(x * gain * 32767).astype(np.int16))
        print(f"{nom:26s} {len(x) / SR:6.2f} s, crête {np.abs(x).max() * gain:.2f}")


if __name__ == "__main__":
    main()

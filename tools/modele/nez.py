"""
nez.py
Ajoute les deux trappes vissées du nez du modèle libre, d'après la planche de
marquage de l'ALAT (Malcros, page 16). Appelé par recaler_cellule.py.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import numpy as np

from peau import Peau
from pieces_moteur import anneaux

# Bas, haut (y) et demi-largeur de chaque trappe, en mètres.
TRAPPES = ((-0.80, -0.455, 0.110), (-0.425, -0.200, 0.105))
CADRE = 0.020           # largeur du cadre
RELIEF = 0.005
RAYON_VIS = 0.005
COIN = 0.028


class Nez(Peau):
    """Surface du nez vue de face : (z, y) donne x."""

    def __init__(self, texte):
        super().__init__(texte, "tourvitre", -1)
        # Le reste du vitrage ralentirait la recherche.
        self.triangles = [t[:, [2, 1, 0]] for t in self.triangles
                          if t[:, 0].max() < -4.6 and np.abs(t[:, 2]).min() < 0.15]

    def poser(self, z, y, dehors):
        """Point du nez, avancé de dehors le long de la normale, et cette normale."""
        point, normale = self.trouver(z, y)
        return (point + dehors * normale)[[2, 1, 0]], normale[[2, 1, 0]]


def contour(bas, haut, demi, retrait):
    """Rectangle arrondi, avec assez de points pour suivre la courbure du nez."""
    a, b, r = demi - retrait, (haut - bas) / 2.0 - retrait, max(COIN - retrait, 0.006)
    coins = []
    for sz, sy, debut in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for d in np.radians(debut + np.array([0.0, 30.0, 60.0, 90.0])):
            coins.append((sz * (a - r) + r * np.cos(d), (bas + haut) / 2.0 + sy * (b - r) + r * np.sin(d)))
    points = []
    for i, p in enumerate(coins):
        q = coins[(i + 1) % len(coins)]
        n = 10 if i % 4 == 3 else 1                     # côtés droits découpés
        points += [tuple(np.array(p) + (np.array(q) - p) * k / n) for k in range(n)]
    return points


def trappes(lignes):
    """Cadres en relief et leurs vis."""
    nez = Nez("\n".join(lignes))
    morceaux = []
    for bas, haut, demi in TRAPPES:
        etages = ((0.0, -0.002), (0.001, RELIEF), (CADRE - 0.001, RELIEF), (CADRE, 0.0005))
        p = np.array([[nez.poser(z, y, dehors)[0] for z, y in contour(bas, haut, demi, retrait)]
                      for retrait, dehors in etages])
        m, n = p.shape[:2]
        faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
                 for i in range(m - 1) for k in range(n)]
        plat = p.reshape(-1, 3)
        # Le dessus du cadre doit regarder vers l'avant.
        f = faces[n]
        if np.cross(plat[f[1]] - plat[f[0]], plat[f[2]] - plat[f[0]])[0] > 0:
            faces = [f[::-1] for f in faces]
        morceaux.append((plat, faces))
        milieu = CADRE / 2.0
        hauteurs = np.linspace(bas + 0.035, haut - 0.035, 4 if haut - bas > 0.3 else 3)
        places = [(s * (demi - milieu), y) for s in (-1, 1) for y in hauteurs]
        places += [(z, y) for y in (bas + milieu, haut - milieu) for z in (-0.045, 0.045)]
        for z, y in places:
            a, normale = nez.poser(z, y, RELIEF - 0.001)
            morceaux.append(anneaux([a, a + 0.003 * normale], RAYON_VIS, cotes=6, bouts=True))
    return morceaux

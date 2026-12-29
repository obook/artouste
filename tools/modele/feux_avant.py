#!/usr/bin/env python3
"""
feux_avant.py
Construit les feux de position avant, rouge à gauche et vert à droite : une
plaque peinte, un carénage en métal et une ampoule. Formes et couleurs d'après
des photos. Écrit un .ac par modèle et feux-avant.png.

Usage (depuis la racine du dépôt) :
    python3 tools/modele/feux_avant.py assets/models/Alouette-II/Models

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from peau import Peau
from pieces_moteur import anneaux, objet

# Carénage : distance à l'avant et rayon, en parts de sa longueur et de son rayon.
CARENAGE = [(0.0, 1.0), (0.35, 1.0), (0.6, 0.88), (0.8, 0.65), (0.93, 0.36), (1.0, 0.12)]
EPAISSEUR = 0.0025

# Texture : plaques, métal, ampoules.
COULEURS = {"rouge": (122, 14, 24), "vert": (22, 88, 58), "metal": (168, 170, 170),
            "ampoule-rouge": (92, 8, 10), "ampoule-verte": (8, 82, 46)}
TAILLE = 32


class Plan:
    """Flanc du modèle 3dexport : sa plaque en relief est plane."""

    def __init__(self, z):
        self.cote = np.sign(z)
        self.z = z

    def trouver(self, x, y):
        return np.array([x, y, self.z]), np.array([0.0, 0.0, self.cote])


def plaque(flanc, centre, avant, arriere, demi_hauteur):
    """Plaque en goutte : large devant, effilée derrière."""
    angles = np.arange(40) * 2 * np.pi / 40
    normale = flanc.trouver(*centre)[1]
    points = []
    for part, dehors in ((1.0, -EPAISSEUR), (1.0, EPAISSEUR), (0.7, EPAISSEUR), (0.4, EPAISSEUR)):
        for a in angles:
            longueur = avant if np.cos(a) < 0 else arriere
            x = centre[0] + part * longueur * np.cos(a)
            y = centre[1] + part * demi_hauteur * np.sin(a)
            points.append(flanc.trouver(x, y)[0] + dehors * normale)
    n = len(angles)
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
             for i in range(3) for k in range(n)]
    return np.array(points), faces + [tuple(range(3 * n, 4 * n))]


def carenage(axe, longueur, rayon):
    return anneaux([axe + (t * longueur, 0, 0) for t, _ in CARENAGE],
                   [rayon * r for _, r in CARENAGE], cotes=20, bouts=True)


def ampoule(axe, rayon):
    """Demi-boule à l'avant du carénage."""
    angles = np.radians([0, 20, 40, 60, 75, 88])
    return anneaux([axe - (1.05 * rayon * np.sin(a), 0, 0) for a in angles],
                   [0.9 * rayon * np.cos(a) for a in angles], cotes=20, bouts=True)


def couleur(nom):
    """Coordonnées de texture au milieu d'une couleur."""
    u = (list(COULEURS).index(nom) + 0.5) / len(COULEURS)
    return [(u - 0.03, 0.4), (u + 0.03, 0.4), (u + 0.03, 0.6), (u - 0.03, 0.6)]


def ecrire(fichier, feux):
    """Écrit les deux feux d'un modèle, le gauche en premier."""
    plaques, carenages, ampoules = [], [], []
    for flanc, dimensions, axe, longueur, rayon in feux:
        axe = np.array(axe)
        plaques.append(plaque(flanc, *dimensions))
        carenages.append(carenage(axe, longueur, rayon))
        ampoules.append(ampoule(axe, rayon))
        # Centre de la lueur, à recopier dans ApplicationRenderEffects.cpp.
        print("%s : %.3f %.3f %.3f" % (fichier.name, -axe[0] + 0.4 * rayon, axe[1] + 1.387, -axe[2]))
    image = "feux-avant.png"
    lignes = ["AC3Db", 'MATERIAL "feux" rgb 1 1 1  amb 0.5 0.5 0.5  emis 0 0 0  '
              'spec 0.5 0.5 0.5  shi 64 trans 0', "OBJECT world", "kids 5",
              *objet("plaque-gauche", plaques[:1], couleur("rouge"), image),
              *objet("plaque-droite", plaques[1:], couleur("vert"), image),
              *objet("carenages", carenages, couleur("metal"), image),
              *objet("ampoule-gauche", ampoules[:1], couleur("ampoule-rouge"), image),
              *objet("ampoule-droite", ampoules[1:], couleur("ampoule-verte"), image), ""]
    fichier.write_text("\n".join(lignes))


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    texte = (dossier / "alouette.ac").read_text()

    # Modèle libre : autour de l'ancien carénage, qui reste caché dessous.
    dimensions = ((-4.245, -1.037), 0.055, 0.095, 0.043)
    ecrire(dossier / "feux-avant.ac",
           [(Peau(texte, "fuselage", cote), dimensions, (-4.253, -1.037, cote * 0.5725),
             0.085, 0.0265) for cote in (1, -1)])
    # Modèle 3dexport : sur la plaque et le carénage déjà en relief.
    dimensions = ((-4.300, -0.867), 0.047, 0.084, 0.036)
    ecrire(dossier / "feux-avant-3dexport.ac",
           [(Plan(z), dimensions, (-4.3045, -0.867, z + np.sign(z) * 0.002), 0.072, 0.0215)
            for z in (0.6535, -0.6685)])

    image = Image.new("RGB", (TAILLE * len(COULEURS), TAILLE))
    for i, teinte in enumerate(COULEURS.values()):
        image.paste(teinte, (i * TAILLE, 0, (i + 1) * TAILLE, TAILLE))
    image.save(dossier / "feux-avant.png")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
feu_toit.py
Construit le feu anticollision du toit, d'après des photos : un cône peint à la
couleur de la livrée et un dôme rouge. Écrit feu-toit.ac et une texture par livrée.

Usage (depuis la racine du dépôt) :
    python3 tools/modele/feu_toit.py assets/models/Alouette-II/Models

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pieces_moteur import anneaux, objet

X = -3.65  # milieu du toit, repère du .ac
TOIT = 0.49
# Hauteur au-dessus du toit et rayon ; le pied descend un peu dans le toit.
CONE = [(-0.025, 0.099), (0.0, 0.095), (0.190, 0.062), (0.196, 0.056)]
DOME_BAS, DOME_RAYON, DOME_HAUTEUR = 0.194, 0.046, 0.055

# Texture : peinture à gauche, rouge du dôme à droite.
# Le bleu Gendarmerie n'est pas le même sur le modèle 3dexport.
PEINTURES = {"blanche": (225, 225, 221), "gendarmerie": (24, 64, 107),
             "gendarmerie-3dexport": (38, 52, 93), "armeedeterre": (70, 73, 50),
             "protectioncivile": (160, 24, 22)}
ROUGE = (150, 14, 12)
UV_CONE = [(0.2, 0.4), (0.3, 0.4), (0.3, 0.6), (0.2, 0.6)]
UV_DOME = [(0.7, 0.4), (0.8, 0.4), (0.8, 0.6), (0.7, 0.6)]


def pile(profil):
    return anneaux([(X, TOIT + h, 0.0) for h, _ in profil], [r for _, r in profil], cotes=24, bouts=True)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    a = np.radians([0, 20, 40, 60, 80])
    dome = [(DOME_BAS + DOME_HAUTEUR * np.sin(v), DOME_RAYON * np.cos(v)) for v in a]
    image = "feu-toit-blanche.png"
    lignes = ["AC3Db", 'MATERIAL "peinture" rgb 1 1 1  amb 0.5 0.5 0.5  emis 0 0 0  '
              'spec 0.5 0.5 0.5  shi 64 trans 0', "OBJECT world", "kids 2",
              *objet("cone", [pile(CONE)], UV_CONE, image), *objet("dome", [pile(dome)], UV_DOME, image), ""]
    (dossier / "feu-toit.ac").write_text("\n".join(lignes))
    for nom, couleur in PEINTURES.items():
        im = Image.new("RGB", (32, 32), couleur)
        im.paste(ROUGE, (16, 0, 32, 32))
        im.save(dossier / f"feu-toit-{nom}.png")


if __name__ == "__main__":
    main()

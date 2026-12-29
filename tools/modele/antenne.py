#!/usr/bin/env python3
"""
antenne.py
Construit la petite antenne noire au-dessus du nez du modèle libre : une tige
souple sur une embase. Écrit antenne.ac et antenne.png.

La pièce est dans le repère de la cellule glTF (nez vers +Z) : model.vert y fait
plier l'antenne du modèle 3dexport, dans une boîte que la tige doit respecter.
Le moteur la décale ensuite au croisement des montants (ANTENNE_CROISEMENT dans
LoadedHelicopterDraw.cpp).

Usage (depuis la racine du dépôt) :
    python3 tools/modele/antenne.py assets/models/Alouette-II/Models

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pieces_moteur import anneaux, objet

SHADER = Path(__file__).resolve().parents[2] / "assets/shaders/model.vert"

# Pied et pointe de la tige, en mètres : elle penche un peu vers le nez.
PIED, POINTE = (-0.003, 0.054, 4.542), (-0.003, 0.2515, 4.552)
RAYON_PIED, RAYON_POINTE = 0.0025, 0.0012
# Assez de tronçons pour que la tige plie sans cassure.
TRONCONS = 10
# Embase : hauteur et rayon. La peau du nez est à y = 0,066 m, en pente. Plus
# large que le montant du vitrage, elle se verrait depuis le poste.
EMBASE = [(0.048, 0.009), (0.074, 0.009), (0.081, 0.006), (0.085, 0.003)]

NOIR = (25, 25, 25)
UV = [(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6)]


def verifier(tige):
    """La tige tient dans la boîte du shader, sinon elle ne plie pas ou se déchire."""
    texte = SHADER.read_text()
    mini, maxi = (np.array([float(v) for v in re.search(
        rf"ANTENNE_{b} = vec3\(([^)]*)\)", texte).group(1).split(",")]) for b in ("MIN", "MAX"))
    assert (tige > mini).all() and (tige < maxi).all(), "tige hors de la boîte de model.vert"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    tige = anneaux(np.linspace(PIED, POINTE, TRONCONS + 1),
                   np.linspace(RAYON_PIED, RAYON_POINTE, TRONCONS + 1), cotes=8, bouts=True)
    verifier(tige[0])
    embase = anneaux([(PIED[0], y, PIED[2]) for y, _ in EMBASE], [r for _, r in EMBASE],
                     cotes=16, bouts=True)
    lignes = ["AC3Db", 'MATERIAL "noir" rgb 1 1 1  amb 0.5 0.5 0.5  emis 0 0 0  '
              'spec 0.5 0.5 0.5  shi 64 trans 0', "OBJECT world", "kids 1",
              *objet("antenne", [tige, embase], UV, "antenne.png"), ""]
    (dossier / "antenne.ac").write_text("\n".join(lignes))
    Image.new("RGB", (8, 8), NOIR).save(dossier / "antenne.png")


if __name__ == "__main__":
    main()

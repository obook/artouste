#!/usr/bin/env python3
"""
antenne.py
Construit la tige du fil de laine, au-dessus du nez du modèle libre, et le fil :
un fil d'acier enroulé en ressort au pied, une boucle au bout et un brin rouge. D'après BEJ
et AEX, au musée de l'ALAT de Dax. Écrit antenne.ac, antenne.png, fil-laine.ac et
fil-laine.png.

La tige est dans le repère de la cellule glTF (nez vers +Z) : model.vert y fait
plier celle du modèle 3dexport, dans une boîte qu'elle doit respecter. Le moteur la
décale ensuite sur le montant (TIGE_PIED dans LoadedHelicopterDetail.hpp). Le fil
pend sous l'origine ; le moteur l'accroche dans la boucle (TIGE_BOUT) et l'oriente.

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
# Tige de 16 cm et fil de 14 cm, mesurés sur la photo de BEJ calée sur le modèle.
PIED, POINTE = (-0.003, 0.060, 4.553), (-0.003, 0.2188, 4.538)
RAYON_TIGE = 0.0010
RAYON_BOUCLE, FIL_BOUCLE = 0.0036, 0.0007
# Ressort au pied, devant la tige : rayon et largeur des deux spires.
RAYON_RESSORT, RESSORT = 0.007, 0.004
# Fil : longueur, rayon et ondulation du brin.
FIL, RAYON_FIL, ONDE = 0.14, 0.0014, 0.0015
# Assez de tronçons pour que la tige plie sans cassure.
TRONCONS = 10

ACIER, ROUGE = (62, 63, 65), (196, 34, 28)
UV = [(0.4, 0.4), (0.6, 0.4), (0.6, 0.6), (0.4, 0.6)]


def verifier(tige):
    """La tige tient dans la boîte du shader, sinon elle ne plie pas ou se déchire."""
    texte = SHADER.read_text()
    mini, maxi = (np.array([float(v) for v in re.search(
        rf"ANTENNE_{b} = vec3\(([^)]*)\)", texte).group(1).split(",")]) for b in ("MIN", "MAX"))
    assert (tige > mini).all() and (tige < maxi).all(), "tige hors de la boîte de model.vert"


def ecrire(dossier, nom, morceaux, couleur):
    lignes = ["AC3Db", 'MATERIAL "uni" rgb 1 1 1  amb 0.5 0.5 0.5  emis 0 0 0  '
              'spec 0.5 0.5 0.5  shi 64 trans 0', "OBJECT world", "kids 1",
              *objet(nom, morceaux, UV, f"{nom}.png"), ""]
    (dossier / f"{nom}.ac").write_text("\n".join(lignes))
    Image.new("RGB", (8, 8), couleur).save(dossier / f"{nom}.png")


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    tige = anneaux(np.linspace(PIED, POINTE, TRONCONS + 1), RAYON_TIGE, cotes=8, bouts=True)
    t = np.linspace(-0.5 * np.pi, 1.5 * np.pi, 17)
    boucle = anneaux(np.array(POINTE) + np.stack(
        [RAYON_BOUCLE * np.cos(t), RAYON_BOUCLE * (1.0 + np.sin(t)), 0.0 * t], axis=1),
        FIL_BOUCLE, cotes=6)
    verifier(np.concatenate([tige[0], boucle[0]]))
    t = np.linspace(0.0, 4.0 * np.pi, 33)
    ressort = anneaux(np.array(PIED) + np.stack(
        [RESSORT * (t / t[-1] - 0.5), 0.008 + RAYON_RESSORT * np.sin(t),
         RAYON_RESSORT * (1.0 - np.cos(t))], axis=1), RAYON_TIGE, cotes=6, bouts=True)
    ecrire(dossier, "antenne", [tige, boucle, ressort], ACIER)

    s = np.linspace(0.0, 1.0, 13)
    brin = np.stack([ONDE * np.sin(9.0 * s) * s, -FIL * s, ONDE * np.sin(7.0 * s + 1.0) * s], axis=1)
    ecrire(dossier, "fil-laine", [anneaux(brin, RAYON_FIL, cotes=6, bouts=True)], ROUGE)


if __name__ == "__main__":
    main()

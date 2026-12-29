#!/usr/bin/env python3
"""
feux.py
Construit les deux feux rouges de l'appareil, d'après des photos : le feu
anticollision du toit et celui suspendu sous la poutre de queue. Chacun a un
cône peint à la couleur de la livrée et un dôme rouge. Écrit feux.ac et une
texture par livrée.

Usage (depuis la racine du dépôt) :
    python3 tools/modele/feux.py assets/models/Alouette-II/Models

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from pieces_moteur import anneaux, objet

# Pied du feu (x, y), sens (1 vers le haut), cône (distance au pied, rayon),
# puis dôme : distance au pied, rayon, hauteur. Repère du .ac.
# Au croisement de l'arceau et du montant central : 3,81 m sur le modèle libre,
# 3,76 m sur le modèle 3dexport. La pièce est commune, d'où l'entre-deux.
TOIT = ((-3.785, 0.461), 1, [(-0.025, 0.099), (0.0, 0.095), (0.163, 0.062), (0.169, 0.056)],
        (0.167, 0.046, 0.038))
# Sous le premier noeud bas du treillis.
POUTRE = ((0.09, -0.600), -1, [(-0.012, 0.070), (0.0, 0.076), (0.150, 0.056), (0.156, 0.050)],
          (0.154, 0.042, 0.050))

# Texture : peinture à gauche, rouge du dôme à droite.
# Le bleu Gendarmerie n'est pas le même sur le modèle 3dexport.
PEINTURES = {"blanche": (225, 225, 221), "gendarmerie": (24, 64, 107),
             "gendarmerie-3dexport": (38, 52, 93), "armeedeterre": (70, 73, 50),
             "protectioncivile": (160, 24, 22)}
ROUGE = (150, 14, 12)
UV_CONE = [(0.2, 0.4), (0.3, 0.4), (0.3, 0.6), (0.2, 0.6)]
UV_DOME = [(0.7, 0.4), (0.8, 0.4), (0.8, 0.6), (0.7, 0.6)]


def feu(pied, sens, cone, dome):
    """Les deux morceaux d'un feu : cône et dôme."""
    bas, rayon, hauteur = dome
    a = np.radians([0, 20, 40, 60, 80])
    profils = [cone, [(bas + hauteur * np.sin(v), rayon * np.cos(v)) for v in a]]
    return [anneaux([(pied[0], pied[1] + sens * h, 0.0) for h, _ in p], [r for _, r in p],
                    cotes=24, bouts=True) for p in profils]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    cones, domes = zip(feu(*TOIT), feu(*POUTRE))
    image = "feux-blanche.png"
    lignes = ["AC3Db", 'MATERIAL "peinture" rgb 1 1 1  amb 0.5 0.5 0.5  emis 0 0 0  '
              'spec 0.5 0.5 0.5  shi 64 trans 0', "OBJECT world", "kids 2",
              *objet("cones", cones, UV_CONE, image), *objet("domes", domes, UV_DOME, image), ""]
    (dossier / "feux.ac").write_text("\n".join(lignes))
    for nom, couleur in PEINTURES.items():
        im = Image.new("RGB", (32, 32), couleur)
        im.paste(ROUGE, (16, 0, 32, 32))
        im.save(dossier / f"feux-{nom}.png")
    # Centres des lueurs, à recopier dans ApplicationRenderEffects.cpp (x avant, y depuis le sol).
    # Décalage depuis la base du dôme : la sphère de lueur doit à peine le dépasser.
    for quoi, (pied, sens, _, dome), decalage in (("BEACON_POS", TOIT, -0.009),
                                                  ("NAV_BOOM_POS", POUTRE, 0.02)):
        print(f"{quoi} : {-pied[0]:.3f} {pied[1] + sens * (dome[0] + decalage) + 1.387:.3f}")


if __name__ == "__main__":
    main()

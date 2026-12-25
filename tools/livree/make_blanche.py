#!/usr/bin/env python3
"""
make_blanche.py
Génère une livrée toute blanche à partir de l'atlas d'origine de l'Alouette II.
On repeint en blanc cassé #f0f0ec (RGB 240, 240, 236) uniquement les pixels
neutres (le "métal" gris) et l'accent orange de la poutre, en laissant intacts
les marquages saturés (cocardes tricolores). Voir retint.py pour le principe
(partagé avec make_armeedeterre.py et make_protectioncivile.py). Un blanc légèrement moins lumineux que le blanc
pur (#ffffff) évite de saturer trop de pixels neutres en blanc absolu, ce qui
aplatirait le modelé du fuselage et rendrait la livrée éblouissante en plein
soleil : en visant #f0f0ec, les hautes lumières restent claires mais l'ombrage
(lignes de tôle, recoins) reste lisible. L'image d'origine n'est jamais
modifiée : on écrit un fichier séparé.

Usage : python3 tools/livree/make_blanche.py [src] [dst]
Sortie par défaut : assets/models/Alouette-II/Models/texture-blanche.png

Auteur : O. Booklage
Licence : GPL v2
"""

import sys

from marquages import (COCARDES_ARRIERE, COCARDES_PORTE, DROITE, SOMBRE, SOUS_PORTE, coller,
                       ecrire, effacer_cocardes, noircir)
from retint import retint

SRC_DEFAUT = "assets/models/Alouette-II/Models/texture-fond.png"
DST_DEFAUT = "assets/models/Alouette-II/Models/texture-blanche.png"
CIBLE = (0xf0, 0xf0, 0xec)


# Décors des flancs : image, coin dans l'atlas, axe entre les deux flancs.
CUISSON = "assets/models/Alouette-II/Models/cuisson/"
DECORS = [
    (CUISSON + "panneau-chat.png", (1530, 1250), 1760.5),    # réservoir
    (CUISSON + "panneau-arriere.png", (1495, 915), 1769.0),  # carter arrière
]
# Dessus et dessous du réservoir, puis longerons des patins sans leurs jambes.
RESERVOIR_NOIR = [
    [(1598, 1270), (1923, 1270), (1923, 1278), (1598, 1278)],
    [(1558, 1470), (1963, 1470), (1963, 1490), (1558, 1490)],
]
PATIN = [(36, 1958), (80, 1971), (120, 1986), (164, 1994), (976, 1994),
         (976, 2017), (164, 2017), (120, 2009), (80, 1994), (36, 1981)]
PATINS = [PATIN, [(x, 3849 - y) for x, y in PATIN]]


def marquer(dst):
    effacer_cocardes(dst, COCARDES_PORTE + COCARDES_ARRIERE)
    ecrire(dst, "F-BRHP", SOUS_PORTE, 0.085, DROITE, SOMBRE)
    for image, coin, axe in DECORS:
        coller(dst, image, coin, axe)
    noircir(dst, RESERVOIR_NOIR + PATINS)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SRC_DEFAUT
    dst = sys.argv[2] if len(sys.argv) > 2 else DST_DEFAUT
    retint(src, dst, CIBLE)
    marquer(dst)


if __name__ == "__main__":
    main()

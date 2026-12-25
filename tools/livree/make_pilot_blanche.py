#!/usr/bin/env python3
"""
make_pilot_blanche.py
Génère l'uniforme blanc du pilote (F-BRHP) à partir de l'atlas d'origine du
modèle (general_pilot.png) : chemise, pantalon et casque. Voir pilot.py pour le
principe. L'image d'origine n'est jamais modifiée : on écrit un fichier séparé.

Usage : python3 tools/livree/make_pilot_blanche.py [src] [dst]
Sortie par défaut :
  assets/models/Alouette-II/Models/Pilot/general_pilot-blanche.png

Auteur : O. Booklage
Licence : GPL v2
"""

import sys

from pilot import make_pilot_outfit

SRC_DEFAUT = "assets/models/Alouette-II/Models/Pilot/general_pilot.png"
DST_DEFAUT = "assets/models/Alouette-II/Models/Pilot/general_pilot-blanche.png"

BLANC = (0xec, 0xec, 0xe8)
PLIS = 0.62


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SRC_DEFAUT
    dst = sys.argv[2] if len(sys.argv) > 2 else DST_DEFAUT
    make_pilot_outfit(src, dst, BLANC, (0xff, 0xff, 0xff), trousers_hex=BLANC, shirt_floor=PLIS)


if __name__ == "__main__":
    main()

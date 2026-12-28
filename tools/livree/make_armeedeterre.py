#!/usr/bin/env python3
"""
make_armeedeterre.py
Génère une livrée armée de terre (ALAT, Aviation légère de l'armée de terre) à
partir de l'atlas d'origine de l'Alouette II. On repeint en vert armée (olive
drab, proche RAL 6014) #4b4e35 (RGB 75, 78, 53) uniquement les pixels neutres
(le "métal" gris) et l'accent orange de la poutre, puis on
reprend les cocardes arrière de l'atlas d'origine. Celles des portes sont
effacées. Voir retint.py pour le principe
(partagé avec make_blanche.py et make_protectioncivile.py). L'image d'origine
n'est jamais modifiée : on écrit un fichier séparé.

Usage : python3 tools/livree/make_armeedeterre.py [src] [dst]
Sortie par défaut : assets/models/Alouette-II/Models/texture-armeedeterre.png

Auteur : O. Booklage
Licence : GPL v2
"""

import sys

from marquages import (COCARDES_ARRIERE, COCARDES_PORTE, DROITE, PATINS, RESERVOIR,
                       SERRAGE_RESERVOIR, SOUS_PORTE, ecrire, effacer_cocardes, noircir,
                       reprendre_cocardes)
from retint import retint

SRC_DEFAUT = "assets/models/Alouette-II/Models/texture-fond.png"
DST_DEFAUT = "assets/models/Alouette-II/Models/texture-armeedeterre.png"
CIBLE = (0x4b, 0x4e, 0x35)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SRC_DEFAUT
    dst = sys.argv[2] if len(sys.argv) > 2 else DST_DEFAUT
    retint(src, dst, CIBLE)
    effacer_cocardes(dst, COCARDES_PORTE)
    reprendre_cocardes(dst, src, COCARDES_ARRIERE)
    # Marquages d'après une photo de l'Alouette II codée BBN.
    ecrire(dst, "armée de TERRE", SOUS_PORTE, 0.160, DROITE)
    ecrire(dst, "BBN", RESERVOIR, 0.052, DROITE, serrage=SERRAGE_RESERVOIR)
    noircir(dst, PATINS)


if __name__ == "__main__":
    main()

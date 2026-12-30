#!/usr/bin/env python3
"""
make_armeedeterre.py
Génère une livrée armée de terre (ALAT, Aviation légère de l'armée de terre) à
partir de l'atlas d'origine de l'Alouette II. On repeint en vert armée (olive
drab, proche RAL 6014) #4b4e35 (RGB 75, 78, 53) uniquement les pixels neutres
(le "métal" gris) et l'accent orange de la poutre, puis on
redessine les cocardes arrière. Celles des portes sont
effacées. Voir retint.py pour le principe
(partagé avec make_blanche.py et make_protectioncivile.py). L'image d'origine
n'est jamais modifiée : on écrit un fichier séparé.

Usage : python3 tools/livree/make_armeedeterre.py [src] [dst]
Sortie par défaut : assets/models/Alouette-II/Models/texture-armeedeterre.png

Auteur : O. Booklage
Licence : GPL v2
"""

import sys
from pathlib import Path

from PIL import Image

from marquages import (COCARDES_ALAT, COCARDES_ARRIERE, COCARDES_PORTE, DROITE, LARGEUR_RESERVOIR,
                       PATINS, RESERVOIR, SERRAGE_RESERVOIR, SOUS_PORTE_ALAT, ecrire,
                       effacer_cocardes, noircir, peindre_cocardes)
from retint import retint

SRC_DEFAUT = "assets/models/Alouette-II/Models/texture-fond.png"
DST_DEFAUT = "assets/models/Alouette-II/Models/texture-armeedeterre.png"
CIBLE = (0x4b, 0x4e, 0x35)
VERT_PALES = (44, 48, 38)


def uni(chemin, couleur):
    Image.new("RGB", (32, 32), couleur).save(chemin)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SRC_DEFAUT
    dst = sys.argv[2] if len(sys.argv) > 2 else DST_DEFAUT
    retint(src, dst, CIBLE)
    effacer_cocardes(dst, COCARDES_PORTE + COCARDES_ARRIERE)
    peindre_cocardes(dst, COCARDES_ALAT)
    ecrire(dst, "armée de TERRE", SOUS_PORTE_ALAT, 0.180, DROITE)
    ecrire(dst, "BBN", RESERVOIR, LARGEUR_RESERVOIR, DROITE, serrage=SERRAGE_RESERVOIR)
    noircir(dst, PATINS)
    # Arceau et pales de queue verts, comme sur les photos des années 1980.
    dossier = Path(dst).parent
    uni(dossier / "tailguard-armeedeterre.png", CIBLE)
    uni(dossier / "Externals/TailRotor/tailrotor-armeedeterre.png", VERT_PALES)


if __name__ == "__main__":
    main()

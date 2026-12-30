#!/usr/bin/env python3
"""
make_protectioncivile.py
Génère la livrée Protection civile d'après le F-AYEM (SE 313 B n° 1635). On
repeint en rouge #aa1a18, comme la cellule 3dexport, les pixels neutres (le
"métal" gris) et l'accent orange de la poutre. Voir retint.py pour le principe
(partagé avec make_armeedeterre.py et make_blanche.py). Le gain d'ombrage est
borné à (0.45, 1.30) : sans borne haute, les reflets du métal délavent le rouge
vers le rose ; le plancher garde les creux d'un rouge sombre plutôt que noir.
Le F-AYEM n'a pas de cocarde : celles de l'atlas sont effacées. L'image
d'origine n'est jamais modifiée : on écrit un fichier séparé.

Usage : python3 tools/livree/make_protectioncivile.py [src] [dst]
Sortie par défaut : assets/models/Alouette-II/Models/texture-protectioncivile.png

Auteur : O. Booklage
Licence : GPL v2
"""

import sys

from marquages import (ARRIERE, COCARDES_ARRIERE, COCARDES_PORTE, DROITE, PATINS, PENCHEE,
                       SOUS_PORTE, ecrire, effacer_cocardes, jaunir_jambes, noircir)
from retint import retint

SRC_DEFAUT = "assets/models/Alouette-II/Models/texture-fond.png"
DST_DEFAUT = "assets/models/Alouette-II/Models/texture-protectioncivile.png"
CIBLE = (0xaa, 0x1a, 0x18)
GAIN_CLIP = (0.45, 1.30)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else SRC_DEFAUT
    dst = sys.argv[2] if len(sys.argv) > 2 else DST_DEFAUT
    retint(src, dst, CIBLE, gain_clip=GAIN_CLIP)
    effacer_cocardes(dst, COCARDES_PORTE + COCARDES_ARRIERE)
    ecrire(dst, "PROTECTION CIVILE", SOUS_PORTE, 0.165, PENCHEE)
    ecrire(dst, "F-AYEM", ARRIERE, 0.070, DROITE)
    noircir(dst, PATINS)
    jaunir_jambes(dst)


if __name__ == "__main__":
    main()

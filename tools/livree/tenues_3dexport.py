#!/usr/bin/env python3
"""
tenues_3dexport.py
Peint les tenues des deux pilotes du modèle 3dexport, une par livrée, aux
couleurs de celles du modèle libre (make_pilot_*.py). Les deux atlas du modèle
(512, même découpage) donnent les visages : "Map #7" le pilote, "Map #6" le
copilote. Les images produites en dérivent : jamais dans ce dépôt.

Usage : python3 tools/livree/tenues_3dexport.py pilote.png copilote.png dossier
Sortie : <dossier>/<livrée>-pilote.jpg et <livrée>-copilote.jpg

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import os
import sys

import numpy as np
from PIL import Image

from pilot import tint

MARINE = (0x1e, 0x26, 0x38)
BLANC = (0xec, 0xec, 0xe8)
# Blouson, pantalon, clarté des plis (haute sur du blanc, sinon ils sont gris).
TENUES = {
    "gendarmerie": ((0x37, 0x4f, 0x6b), MARINE, 0.35),
    "armeedeterre": ((0x4b, 0x4e, 0x35), (0x3e, 0x41, 0x2c), 0.35),
    "protectioncivile": ((0xe8, 0x60, 0x0a), MARINE, 0.35),
    "blanche": (BLANC, BLANC, 0.62),
}
# Rectangles de l'atlas (x0, x1, y0, y1) : devant, dos, manches, poignets.
BLOUSON = [(0, 174, 0, 224), (175, 358, 0, 200), (0, 139, 274, 512), (333, 394, 267, 362)]
PANTALON = [(5, 170, 224, 262), (182, 352, 201, 262), (359, 464, 3, 257)]
COU = (62, 118, 0, 16)
FOND = 0.66  # canal le plus sombre : au-delà, c'est le papier entre les pièces


def masque(mini, rectangle):
    x0, x1, y0, y1 = rectangle
    m = np.zeros(mini.shape, dtype=bool)
    m[y0:y1, x0:x1] = True
    x0, x1, y0, y1 = COU
    m[y0:y1, x0:x1] = False
    return m & (mini < FOND)


def main():
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    os.makedirs(sys.argv[3], exist_ok=True)
    for siege, source in (("pilote", sys.argv[1]), ("copilote", sys.argv[2])):
        img = np.asarray(Image.open(source).convert("RGB")).astype(np.float32) / 255.0
        lum = img @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        for livree, (blouson, pantalon, plis) in TENUES.items():
            sortie = img.copy()
            for zones, teinte in ((BLOUSON, blouson), (PANTALON, pantalon)):
                for zone in zones:
                    sortie = tint(sortie, lum, masque(img.min(-1), zone), teinte, floor=plis)
            chemin = os.path.join(sys.argv[3], f"{livree}-{siege}.jpg")
            Image.fromarray((np.clip(sortie, 0, 1) * 255).astype(np.uint8)).save(chemin, quality=92)


if __name__ == "__main__":
    main()

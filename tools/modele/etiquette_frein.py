#!/usr/bin/env python3
"""
etiquette_frein.py
Dessine la plaque "FREIN ROTOR" de la poignée de frein rotor du poste
3dexport : plaque de métal clair, un rivet à chaque bout, texte gravé sombre
(d'après une photo d'Alouette II). convertir_3dexport.py la pose sur l'olive
si elle est à côté du FBX ; sinon la plaque reste unie.

Usage :
    python3 tools/modele/etiquette_frein.py .../civil/etiquette_frein.png

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys

from PIL import Image, ImageDraw, ImageFont

POLICE = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
# Même rapport que la plaque (ETIQUETTE dans convertir_3dexport.py, 34 x 5 mm).
LARGEUR, HAUTEUR = 544, 80
METAL = (190, 190, 182)
GRAVURE = (35, 35, 35)


def main():
    im = Image.new("RGB", (LARGEUR, HAUTEUR), METAL)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, LARGEUR - 1, HAUTEUR - 1], outline=(120, 120, 115), width=3)
    r = HAUTEUR * 0.2
    for x in (HAUTEUR * 0.45, LARGEUR - HAUTEUR * 0.45):
        d.ellipse([x - r, HAUTEUR / 2 - r, x + r, HAUTEUR / 2 + r],
                  fill=(150, 150, 145), outline=(90, 90, 88), width=2)
    police = ImageFont.truetype(POLICE, int(HAUTEUR * 0.62))
    d.text((LARGEUR / 2, HAUTEUR / 2), "FREIN ROTOR", font=police, fill=GRAVURE, anchor="mm")
    im.save(sys.argv[1])
    print("etiquette_frein : écrit " + sys.argv[1])


if __name__ == "__main__":
    main()

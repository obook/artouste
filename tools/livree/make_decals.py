#!/usr/bin/env python3
"""
make_decals.py
Génère les décalques (textes blancs sur fond transparent) appliqués en 3D sur
les flancs des livrées armée de terre et Protection civile. Ceux de la
Gendarmerie sont peints dans la texture d'Emmanuel Baranger. Chaque décalque est un PNG RGBA posé ensuite sur un quad
texturé.

Usage : python3 tools/livree/make_decals.py
Sortie : assets/models/Alouette-II/Models/decal-*.png

Auteur : O. Booklage
Licence : GPL v2
"""

import os

from PIL import Image, ImageDraw, ImageFont

OUT = "assets/models/Alouette-II/Models"
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def make_text(text, w, h, font_px, dst, tracking=0):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, font_px)
    # Largeur totale en tenant compte d'un éventuel espacement entre lettres.
    widths = [d.textlength(c, font=font) for c in text]
    total = sum(widths) + tracking * (len(text) - 1)
    x = (w - total) / 2
    # Centrage vertical d'après la boîte du texte.
    bbox = font.getbbox(text)
    y = (h - (bbox[3] - bbox[1])) / 2 - bbox[1]
    for c, cw in zip(text, widths):
        d.text((x, y), c, font=font, fill=(255, 255, 255, 255))
        x += cw + tracking
    img.save(os.path.join(OUT, dst))
    print("décalque écrit ->", dst, img.size)


def main():
    # Code d'appareil de la livrée armée de terre (ALAT), sur la poutre de queue.
    make_text("341-HN", 640, 200, 150, "decal-341hn.png", tracking=4)
    # Même graphie que sur la cellule 3dexport.
    make_text("armée de TERRE", 1100, 150, 110, "decal-armeedeterre.png", tracking=4)
    # Livrée Protection civile : le texte des flancs et l'immatriculation de l'appareil.
    make_text("PROTECTION CIVILE", 1400, 150, 110, "decal-protectioncivile.png", tracking=4)
    make_text("F-AYEM", 640, 200, 150, "decal-fayem.png", tracking=4)


if __name__ == "__main__":
    main()

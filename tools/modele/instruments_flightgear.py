#!/usr/bin/env python3
"""
instruments_flightgear.py
Repeint les faces de l'altimètre (hm), du vario (m/s) et de l'anémomètre (km/h)
de FlightGear, avec le dessin de interieur_4096.py.

Usage :
    python3 tools/modele/instruments_flightgear.py

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import os

from PIL import Image, ImageDraw

import interieur_4096 as I

DOSSIER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "models",
                       "Alouette-II", "Models", "Interior", "Panel", "Instruments")
TAILLE = 1024
SURECH = 4

# Place de la face dans la texture : centre (u, v) et rayon, lus dans le .ac.
FACES = {
    "alt": ("altimetre", 0.7499, 0.7541, 0.2046),
    "vsi": ("vario", 0.7524, 0.7586, 0.2118),
    "asi": ("anemometre", 0.7528, 0.7423, 0.2459),
}


def completer(face, nature):
    """Textes placés à droite du centre."""
    d = ImageDraw.Draw(face)
    c = S = face.width / 2
    if nature == "vario":
        d.text((c + 0.60 * S, c), "12",font=I.police(S * 0.19), fill=I.TRAIT, anchor="mm")
    elif nature == "altimetre":
        d.text((c + 0.44 * S, c - 0.03 * S), "mb", font=I.police(S * 0.08), fill=I.TRAIT, anchor="mm")


def disque_calage(img):
    """Pression de calage, vue par la fenêtre de l'altimètre. Fixe : pas de météo."""
    d = ImageDraw.Draw(img)
    c, h, r = 0.25 * TAILLE, 0.75 * TAILLE, 0.169 * TAILLE
    d.ellipse([c - 1.4 * r, h - 1.4 * r, c + 1.4 * r, h + 1.4 * r], fill=(5, 5, 5))
    d.text((c + 0.83 * r, h - 0.17 * r), "1013", font=I.police(0.12 * r), fill=I.TRAIT, anchor="mm")


def main():
    for nom, (nature, u, v, r) in FACES.items():
        chemin = os.path.join(DOSSIER, nom, nom + ".png")
        with Image.open(chemin) as source:
            mode, img = source.mode, source.convert("RGBA")
        if img.width != TAILLE:
            img = img.resize((TAILLE, TAILLE), Image.LANCZOS)
        x, y, R = u * TAILLE, (1.0 - v) * TAILLE, r * TAILLE
        # Fond plus large, pour couvrir le bord de l'ancienne face.
        ImageDraw.Draw(img).ellipse([x - 1.02 * R, y - 1.02 * R, x + 1.02 * R, y + 1.02 * R],
                                    fill=I.FOND + (255,))
        face = I.face_cadran(R * SURECH, nature)
        completer(face, nature)
        face = face.resize((round(2 * R), round(2 * R)), Image.LANCZOS)
        img.alpha_composite(face, (round(x - face.width / 2), round(y - face.height / 2)))
        if nature == "altimetre":
            disque_calage(img)
        img.convert(mode).save(chemin, optimize=True)
        print("instruments_flightgear : écrit", os.path.relpath(chemin), mode)


if __name__ == "__main__":
    main()

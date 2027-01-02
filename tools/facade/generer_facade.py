#!/usr/bin/env python3
"""
generer_facade.py
Génère l'atlas des façades des bâtiments (facade.png) : une colonne par
variante de mur (enduits de maison, béton d'immeuble), trois bandes par
colonne : l'étage courant (fenêtres), le rez-de-chaussée (porte ou vitrine) et
le mur aveugle (pignon). Chaque case est une tuile répétable de
TILE_W_M x TILE_H_M mètres (mêmes valeurs que FACADE_TILE_W_M / FACADE_TILE_H_M
dans src/render/buildings/BuildingsGeometrie.cpp), que building.frag répète
dans sa case ; la variante voyage par l'UV vertical (voir BuildingsGeometrie).

Usage : tools/.venv/bin/python tools/facade/generer_facade.py [sortie.png]
Sortie : assets/textures/facade.png par défaut

Auteur : O. Booklage
Licence : GPL v2
"""

import random
import sys
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # tools/
from common import imaging
from common.paths import assets_dir

# Doit correspondre à FACADE_TILE_W_M / FACADE_TILE_H_M dans BuildingsGeometrie.cpp.
TILE_W_M = 12.0   # largeur réelle de la tuile (3 travées de 4 m)
TILE_H_M = 3.0    # hauteur réelle de la tuile (un étage)
PX_PER_M = 32
WIDTH    = int(TILE_W_M * PX_PER_M)
HEIGHT   = int(TILE_H_M * PX_PER_M)
BAYS     = 3      # travées horizontales

@dataclass(frozen=True)
class Variante:
    """Une colonne de l'atlas. fenetre : (largeur, hauteur, centre vertical) en
       fraction de la cellule, MÊMES valeurs que FENETRES dans building.frag, qui
       y allume les carreaux la nuit."""
    nom: str
    mur: tuple
    cadre: tuple
    bande: tuple
    fenetre: tuple
    matiere: str = "enduit"    # enduit, taille, moellon, brique, bardage, colombage
    volets: tuple | None = None
    porte: int = 1             # travée de la porte d'entrée
    boutique: bool = False     # vitrines au rez-de-chaussée
    appui: str | None = None   # None, "balcon" (filant) ou "fonte" (garde-corps)


BOIS  = (92, 66, 44)
FONTE = (44, 46, 50)

# Les maisons d'abord, puis les immeubles : l'ordre et les deux longueurs sont
# repris par FACADES_MAISON / FACADES_IMMEUBLE dans BuildingsGeometrie.hpp.
MAISONS = [
    Variante("Enduit clair", (219, 214, 204), (232, 226, 214), (196, 190, 178),
             (0.36, 0.60, 0.55), volets=(96, 112, 128)),
    Variante("Ocre", (214, 190, 150), (236, 228, 212), (190, 166, 128),
             (0.44, 0.46, 0.52), volets=BOIS, porte=0),
    Variante("Pierre grise", (178, 172, 164), (210, 204, 196), (150, 144, 136),
             (0.28, 0.64, 0.56), porte=2),
    Variante("Landaise à colombages", (226, 220, 206), (206, 198, 182), (104, 58, 44),
             (0.34, 0.50, 0.55), "colombage", volets=(122, 46, 38)),
    Variante("Blanche, volets verts", (230, 228, 220), (240, 238, 232), (204, 200, 190),
             (0.40, 0.52, 0.54), volets=(62, 98, 78), porte=2),
    Variante("Villa en bois", (150, 112, 78), (226, 220, 208), (116, 84, 58),
             (0.42, 0.50, 0.54), "bardage", volets=(206, 212, 210), porte=0),
    Variante("Pavillon récent", (224, 208, 182), (238, 238, 236), (206, 190, 164),
             (0.54, 0.46, 0.52)),
    Variante("Montagne, moellons", (150, 144, 134), (186, 180, 168), (122, 116, 108),
             (0.30, 0.50, 0.54), "moellon", volets=(104, 74, 50), porte=0),
    Variante("Béarnaise", (222, 210, 186), (168, 164, 156), (176, 170, 160),
             (0.34, 0.60, 0.56), volets=(112, 52, 50)),
    Variante("Brique toulousaine", (178, 104, 82), (222, 208, 186), (206, 190, 166),
             (0.32, 0.60, 0.55), "brique", volets=(124, 150, 168), porte=2),
    Variante("Échoppe en pierre blonde", (216, 196, 158), (230, 214, 180), (198, 178, 140),
             (0.32, 0.66, 0.55), "taille", porte=0),
]
IMMEUBLES = [
    Variante("Béton clair", (196, 196, 192), (168, 168, 164), (140, 140, 136),
             (0.56, 0.52, 0.55), boutique=True, appui="balcon"),
    Variante("Béton beige", (172, 160, 150), (150, 138, 128), (120, 110, 102),
             (0.60, 0.48, 0.55), boutique=True, appui="balcon"),
    Variante("Résidence balnéaire", (232, 230, 224), (244, 244, 240), (210, 208, 200),
             (0.64, 0.56, 0.56), appui="balcon"),
    Variante("Haussmannien", (212, 200, 174), (226, 216, 192), (188, 176, 150),
             (0.32, 0.72, 0.57), "taille", boutique=True, appui="fonte"),
    Variante("Parisien enduit, persiennes", (222, 214, 198), (232, 226, 214), (196, 188, 172),
             (0.30, 0.68, 0.56), volets=(212, 210, 202), boutique=True, appui="fonte"),
    Variante("Pierre de Bordeaux", (208, 186, 146), (224, 206, 170), (186, 164, 126),
             (0.34, 0.68, 0.56), "taille", boutique=True, appui="fonte"),
    Variante("Brique de Toulouse", (172, 98, 78), (218, 202, 178), (200, 182, 158),
             (0.34, 0.64, 0.56), "brique", volets=(150, 162, 168), boutique=True, appui="fonte"),
]
VARIANTES = MAISONS + IMMEUBLES
RANGEES = ("etage", "rdc", "plein")   # de haut en bas dans l'image
GLASS_COLORS = [
    (66, 77, 90),
    (58, 68, 82),
    (74, 82, 94),
]  # une teinte par travée : casse la répétition mécanique du carrelage
DOOR_COLOR  = (82, 62, 48)
SHOP_COLOR  = (48, 56, 66)

# Le mur aveugle est le même enduit, assombri : un pignon sans ouverture prend
# moins de lumière du ciel qu'une façade et se distingue ainsi de ses voisines.
PLEIN_GAIN = 0.9


def nuance(couleur, gain):
    return tuple(min(255, int(c * gain)) for c in couleur)


def appareil(draw, couleur, hasard, rang_h, larg_min, larg_max, joint, ecart):
    """Rangs de blocs à joints décalés. Le dernier bloc d'un rang se referme sur
       le premier : la case reste tuilable en largeur."""
    for y in range(0, HEIGHT, rang_h):
        coupes, x = [], hasard.randrange(larg_max)
        fin = x + WIDTH
        while fin - x >= larg_min:
            coupes.append(x)
            x += hasard.randint(larg_min, larg_max)
        for a, b in zip(coupes, coupes[1:] + [coupes[0] + WIDTH]):
            teinte = nuance(couleur, 1.0 + hasard.uniform(-ecart, ecart))
            for dx in (0, -WIDTH):
                draw.rectangle([a + dx, y, b + dx - 1, y + rang_h - 1], fill=teinte)
                draw.line([a + dx, y, a + dx, y + rang_h - 1], fill=joint)
        draw.line([0, y, WIDTH, y], fill=joint)


def matiere(base, variante):
    """Dessine la matière du mur : blocs, briques, planches ou pans de bois."""
    draw   = ImageDraw.Draw(base)
    hasard = random.Random(variante.nom)   # même atlas d'une génération à l'autre
    mur    = variante.mur
    if variante.matiere == "taille":
        appareil(draw, mur, hasard, 16, 26, 38, nuance(mur, 0.84), 0.03)
    elif variante.matiere == "moellon":
        appareil(draw, mur, hasard, 8, 8, 22, nuance(mur, 0.72), 0.16)
    elif variante.matiere == "brique":
        appareil(draw, mur, hasard, 4, 8, 8, nuance(mur, 1.14), 0.08)
    elif variante.matiere == "bardage":
        for x in range(0, WIDTH, 8):
            draw.rectangle([x, 0, x + 7, HEIGHT], fill=nuance(mur, hasard.uniform(0.90, 1.08)))
            draw.line([x, 0, x, HEIGHT], fill=nuance(mur, 0.66))
    elif variante.matiere == "colombage":
        bay_w = WIDTH // BAYS
        for col in range(BAYS + 1):
            x = col * bay_w
            draw.rectangle([x - 3, 0, x + 3, HEIGHT], fill=variante.bande)
            for sens in (-1, 1):   # écharpe de part et d'autre du poteau
                draw.line([x, HEIGHT * 0.45, x + sens * 20, HEIGHT], fill=variante.bande, width=5)


def wall_base(variante):
    """Fond du mur, avec un grain fin de plâtre (indépendant par pixel, donc
       tuilable sans couture par construction)."""
    base = Image.new("RGB", (WIDTH, HEIGHT), variante.mur)
    matiere(base, variante)
    grain = imaging.noise(WIDTH, HEIGHT, 18).point(lambda p: 128 + (p - 128) // 3)
    return ImageChops.overlay(base, Image.merge("RGB", (grain, grain, grain)))


def ombre(img, x0, y0, x1, y1, force=0.35):
    """Ombre portée sous un relief (bandeau, balcon, linteau)."""
    masque = Image.new("L", (WIDTH, HEIGHT), 0)
    ImageDraw.Draw(masque).rectangle([x0, y0, x1, y1], fill=int(255 * force))
    return Image.composite(Image.new("RGB", (WIDTH, HEIGHT), (0, 0, 0)), img, masque)


def fenetre(draw, cx, cy, w, h, frame, glass, FRAME):
    x0, x1 = cx - w / 2, cx + w / 2
    y0, y1 = cy - h / 2, cy + h / 2
    draw.rectangle([x0 - frame, y0 - frame, x1 + frame, y1 + frame], fill=FRAME)
    draw.rectangle([x0, y0, x1, y1], fill=glass)
    mullion = max(1, frame // 2)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    draw.rectangle([mx - mullion / 2, y0, mx + mullion / 2, y1], fill=FRAME)
    draw.rectangle([x0, my - mullion / 2, x1, my + mullion / 2], fill=FRAME)
    return (x0, y0, x1, y1)


def facade(variante, rangee):
    """Une case de l'atlas : un étage de la variante, selon la rangée."""
    FRAME, volets = variante.cadre, variante.volets
    fw, fh, fcy = variante.fenetre
    img = wall_base(variante)
    draw = ImageDraw.Draw(img)
    bay_w = WIDTH / BAYS
    frame = max(2, int(PX_PER_M * 0.08))

    # Bandeau filant en haut de l'étage (ligne de plancher) et son ombre.
    band_h = max(2, int(HEIGHT * 0.04))
    draw.rectangle([0, 0, WIDTH, band_h], fill=variante.bande)
    img = ombre(img, 0, band_h, WIDTH, band_h * 2, 0.25)
    draw = ImageDraw.Draw(img)

    if rangee == "plein":
        return img.point(lambda p: int(p * PLEIN_GAIN))

    win_w = bay_w * fw
    win_h = HEIGHT * fh
    for col in range(BAYS):
        cx = (col + 0.5) * bay_w
        glass = GLASS_COLORS[col % len(GLASS_COLORS)]
        if rangee == "rdc" and variante.boutique:
            # Vitrine sur toute la travée, porte vitrée au milieu.
            box = (cx - bay_w * 0.42, HEIGHT * 0.3, cx + bay_w * 0.42, HEIGHT * 0.96)
            draw.rectangle(box, fill=SHOP_COLOR, outline=FRAME, width=frame)
        elif rangee == "rdc" and col == variante.porte:
            # Porte d'entrée, un peu plus haute qu'une fenêtre.
            box = (cx - bay_w * 0.14, HEIGHT * 0.3, cx + bay_w * 0.14, HEIGHT * 0.96)
            draw.rectangle(box, fill=DOOR_COLOR, outline=FRAME, width=frame)
        else:
            box = fenetre(draw, cx, HEIGHT * fcy, win_w, win_h, frame, glass, FRAME)
            if volets:
                # Volets ouverts de part et d'autre, un peu moins hauts que la fenêtre.
                vw = win_w * 0.42
                for sx in (-1, 1):
                    vx = cx + sx * (win_w / 2 + frame + vw / 2 + 1)
                    draw.rectangle([vx - vw / 2, box[1] + 2, vx + vw / 2, box[3] - 2], fill=volets)
                    draw.line([vx, box[1] + 2, vx, box[3] - 2], fill=nuance(volets, 0.8))
            if variante.appui == "fonte" and rangee == "etage":
                # Garde-corps : lisse et barreaux devant le bas de la fenêtre.
                g0, g1, haut = box[0] - frame, box[2] + frame, box[3] - HEIGHT * 0.26
                draw.rectangle([g0, haut, g1, haut + 1], fill=FONTE)
                draw.rectangle([g0, box[3] - 1, g1, box[3]], fill=FONTE)
                for x in range(int(g0), int(g1) + 1, 4):
                    draw.line([x, haut, x, box[3]], fill=FONTE)
        # Ombre sous le linteau : donne du creux à l'ouverture.
        img = ombre(img, box[0], box[1], box[2], box[1] + frame * 2, 0.4)
        draw = ImageDraw.Draw(img)

    if variante.appui == "balcon" and rangee == "etage":
        # Balcon filant : dalle claire en bas de l'étage et son ombre.
        dalle = max(3, int(HEIGHT * 0.06))
        draw.rectangle([0, HEIGHT - dalle, WIDTH, HEIGHT], fill=FRAME)
        img = ombre(img, 0, HEIGHT - dalle * 3, WIDTH, HEIGHT - dalle, 0.45)
    else:
        # Pilastres discrets entre les travées (ombre verticale légère).
        for col in range(1, BAYS):
            x = col * bay_w
            img = ombre(img, x - 1, 0, x + 1, HEIGHT, 0.15)
    return img


def main():
    atlas = Image.new("RGB", (WIDTH * len(VARIANTES), HEIGHT * len(RANGEES)))
    for col, variante in enumerate(VARIANTES):
        for row, rangee in enumerate(RANGEES):
            atlas.paste(facade(variante, rangee), (col * WIDTH, row * HEIGHT))
    sortie = Path(sys.argv[1]) if len(sys.argv) > 1 else assets_dir("textures", "facade.png")
    sortie.parent.mkdir(parents=True, exist_ok=True)
    atlas.save(sortie)
    print(f"[facade] {sortie} écrit ({atlas.width}x{atlas.height}, "
          f"{len(VARIANTES)} variantes x {len(RANGEES)} rangées, "
          f"case {TILE_W_M:g}x{TILE_H_M:g} m)")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
compose_trees_atlas.py
Compose l'atlas de sprites d'arbres (assets/vegetation/trees_atlas.png) à partir
des cellules photographiques extraites des atlas FlightGear (rangées dans
assets/vegetation/fgdata-trees/, licence GPL v2 -- voir CREDITS.txt).

Chaque espèce est détourée (rognée sur son alpha), mise à l'échelle pour tenir
dans une cellule de 256x512, et calée sur la BASE (bas de la cellule) et centrée
horizontalement -- le pied de l'arbre touche ainsi le sol dans le moteur. Les
quatre cellules sont posées côte à côte : atlas final 1024x512, agencement attendu
par le shader (ATLAS_COUNT = 4, une colonne par espèce).

Ordre des espèces (doit coller au choix d'espèce dans render::Vegetation) :
  0 sapin (conifère sombre), 1 feuillu, 2 mélèze / épicéa (conifère clair),
  3 pin des Landes, l'essence dominante de plusieurs cartes. FlightGear n'a qu'un
  jeune pin : pin_maritime() compose un adulte avec ses bouquets d'aiguilles.

L'assemblage final (collage côte à côte, écriture) vit dans atlas.py, partagé
avec make_trees_atlas.py (dont les cellules sont procédurales, pas photographiques).

Usage : python3 tools/vegetation/compose_trees_atlas.py
Sortie : assets/vegetation/trees_atlas.png (1024x512, RGBA)

Auteur : O. Booklage
Licence : GPL v2 (assets sources : FlightGear, GPL v2)
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from atlas import assemble_atlas

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # tools/
from common.paths import assets_dir

CELL_W = 256
CELL_H = 512
FILL_H = 0.98   # fraction de la hauteur de cellule que l'arbre peut occuper au plus


def pin_maritime(src):
    """Pin des Landes adulte : long fût roux un peu penché, houppier rond et troué dans
       le tiers supérieur. Les bouquets d'aiguilles sont pris sur le pin de FlightGear,
       qui est un jeune arbre à la silhouette de sapin."""
    rng = np.random.default_rng(40)
    e = 2                                        # dessin en double, réduit à la fin
    w, h = CELL_W * e, CELL_H * e
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)

    def fut(t):
        """Axe et demi-largeur du tronc, t de 0 (pied) à 1 (cime)."""
        x = w * (0.47 + 0.06 * t + 0.018 * math.sin(4.2 * t))
        return x, h * (1 - 0.93 * t), e * (5.2 * (1 - t) ** 0.8 + 1.0)

    # Fût : écorce rousse, plus claire du côté du soleil.
    for k in range(700):
        x, y, r = fut(k / 700)
        for j in range(-int(r), int(r) + 1):
            c = 0.80 + 0.30 * j / r + rng.normal(0, 0.09)
            d.rectangle((x + j, y - 2, x + j + 1, y), fill=tuple(int(v * c) for v in (104, 80, 66)) + (255,))

    bouquets = [src.crop(b) for b in ((25, 422, 112, 476), (138, 422, 224, 476),
                                      (32, 368, 112, 424), (138, 368, 216, 424))]
    # Teinte du pin maritime : vert olive, plus clair que le sujet d'origine.
    teints = []
    for b in bouquets:
        a = np.asarray(b).astype(np.float32).copy()
        clair = a[..., :3].mean(axis=2, keepdims=True) / 42.0
        a[..., :3] = np.clip(np.array((78, 94, 52)) * clair, 0, 255)
        # Bords estompés : la coupe du bouquet ne doit pas se voir.
        v, u = np.mgrid[-1:1:a.shape[0] * 1j, -1:1:a.shape[1] * 1j]
        a[..., 3] *= np.clip((1.0 - u ** 4 - v ** 4) * 3.0, 0, 1)
        teints.append(Image.fromarray(a.astype(np.uint8)))

    # Houppier : bouquets répartis dans une ellipse, du fond vers l'avant.
    cx, cy, rx, ry = w * 0.52, h * 0.20, w * 0.36, h * 0.15
    places = []
    while len(places) < 34:
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.02, 1))
        places.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    for x, y in places:
        if rng.random() < 0.7:
            bx, by, _ = fut(min(0.97, max(0.55, 1.03 - y / h - 0.05)))
            d.line((bx, by, x, y + 8 * e), fill=(82, 62, 50, 255), width=e + 1)
    for k, (x, y) in enumerate(places):
        b = teints[int(rng.integers(0, len(teints)))]
        t = rng.uniform(0.85, 1.25) * e
        b = b.resize((int(b.width * t * 0.85), int(b.height * t)), Image.LANCZOS)
        b = b.rotate(float(rng.uniform(-22, 22)), expand=True, resample=Image.BICUBIC)
        # Le dessous du houppier est à l'ombre.
        ombre = 1.12 - 0.42 * (y - (cy - ry)) / (2 * ry)
        a = np.asarray(b).astype(np.float32).copy()
        a[..., :3] = np.clip(a[..., :3] * ombre, 0, 255)
        b = Image.fromarray(a.astype(np.uint8))
        out.alpha_composite(b, (int(min(max(x - b.width / 2, 0), w - b.width)),
                                int(max(y - b.height / 2, 0))))
    return out.resize((CELL_W, CELL_H), Image.LANCZOS)


def fit_cell(src):
    """Détoure, met à l'échelle pour tenir dans (CELL_W, CELL_H*FILL_H), et cale sur
    la base (bas) de la cellule, centré horizontalement."""
    bbox = src.getbbox()            # boîte englobante des pixels non transparents
    if bbox is not None:
        src = src.crop(bbox)
    w, h = src.size
    # Hauteur toujours remplie : le moteur y fait correspondre la hauteur de l'arbre.
    # Un arbre trop large pour la cellule est donc étiré (le feuillu, de 17 %).
    nh = int(round(CELL_H * FILL_H))
    nw = min(CELL_W, max(1, int(round(w * nh / h))))
    src = src.resize((nw, nh), Image.LANCZOS)

    cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    x = (CELL_W - nw) // 2          # centré horizontalement
    y = CELL_H - nh                 # calé sur la base (bas de la cellule)
    cell.paste(src, (x, y), src)
    return cell


def main():
    veg = assets_dir("vegetation")
    src_dir = veg / "fgdata-trees"

    order = ["conifer_fir.png", "broadleaf.png", "conifer_spruce.png",
             "pine.png"]  # 0,1,2,3
    sources = [Image.open(src_dir / name).convert("RGBA") for name in order]
    cells = [fit_cell(src) for src in sources[:3]] + [pin_maritime(sources[3])]

    out_path = veg / "trees_atlas.png"
    assemble_atlas(cells, out_path, verbe="composé", note="sources FlightGear GPL v2")


if __name__ == "__main__":
    main()

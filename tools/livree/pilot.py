"""
pilot.py
Repeint la tenue du pilote (combinaison et casque) à partir de l'atlas
d'origine du modèle (general_pilot.png). Contrairement au fuselage (métal gris
nuancé sur toute sa surface, voir retint.py), l'atlas du pilote n'a pas de zone
"métal neutre" à repeindre : la chemise et le casque sont repérés par leur
rectangle dans l'atlas, mesuré une fois sur general_pilot.png et stable tant
que le modèle n'est pas retexturé. Facteur commun aux trois tenues
(make_pilot_gendarmerie.py, make_pilot_armeedeterre.py,
make_pilot_protectioncivile.py).

Auteur : O. Booklage
Licence : GPL v2
"""

import numpy as np
from PIL import Image, ImageFilter

# Rectangles de l'atlas (x0:x1, y0:y1, origine en haut à gauche) occupés par la
# chemise (combinaison) et le casque, mesurés sur general_pilot.png.
SHIRT_RECT = (139, 352, 286, 486)
HELMET_RECT = (400, 512, 0, 175)
TROUSERS_RECT = (227, 351, 130, 286)
TRIM_RECT = (309, 328, 162, 211)  # dans le pantalon : liseré du casque, reste noir
BOOTS_RECT = (140, 227, 181, 231)
BOOTS_RGB = (92, 56, 34)
SOLE_RGB = (24, 22, 21)
SOLE_Y = 38                      # haut de la semelle, dans BOOTS_RECT
STRIPES_RECT = (28, 66, 16, 38)  # bandes des baskets, dans BOOTS_RECT


def region_mask(mx, rect):
    """Masque booléen du rectangle donné, restreint aux pixels non blancs (le
       fond de l'atlas) : à l'intérieur du rectangle, seul le vêtement (non
       blanc) appartient au masque, le reste est du remplissage."""
    x0, x1, y0, y1 = rect
    m = np.zeros(mx.shape, dtype=bool)
    m[y0:y1, x0:x1] = True
    return m & (mx < 0.96)


def tint(out, lum, mask, target_hex, floor):
    """Teinte le masque donné dans la couleur target_hex (tuple RGB 0..255).

       La chemise et le casque sont des aplats presque unis (peu de dynamique
       de luminance) : un simple gain multiplicatif autour de la moyenne (comme
       pour le fuselage, voir retint.py) laisserait le casque quasi noir, sa
       luminance moyenne étant très basse. On étire donc la luminance du
       masque entre ses 1er et 99e centiles vers [floor, 1] avant de moduler la
       couleur cible : les creux gardent floor fois la teinte (jamais noir),
       les hautes lumières atteignent la teinte pleine."""
    target = np.array(target_hex, dtype=np.float32) / 255.0
    vals = lum[mask]
    lo, hi = np.percentile(vals, 1), np.percentile(vals, 99)
    norm = np.clip((lum - lo) / max(hi - lo, 1e-4), 0.0, 1.0)
    factor = floor + (1.0 - floor) * norm
    for c in range(3):
        out[..., c] = np.where(mask, target[c] * factor, out[..., c])
    return out


def boots(out, lum):
    """Peint des chaussures en cuir brun sur les baskets d'origine, sans leurs bandes."""
    def flou(image, rayon):
        image = Image.fromarray((image * 255).astype("uint8"))
        return np.asarray(image.filter(ImageFilter.GaussianBlur(rayon))).astype(np.float32) / 255.0

    x0, x1, y0, y1 = BOOTS_RECT
    zone = lum[y0:y1, x0:x1]
    bandes = np.zeros_like(zone)
    bx0, bx1, by0, by1 = STRIPES_RECT
    bandes[by0:by1, bx0:bx1] = 1.0
    bandes = flou(bandes, 3)
    ombre = 0.50 + 0.65 * (flou(zone, 1) * (1.0 - bandes) + 0.72 * bandes)
    out[y0:y1, x0:x1] = np.array(BOOTS_RGB, dtype=np.float32) / 255.0 * ombre[..., None]
    out[y0 + SOLE_Y:y1, x0:x1] = np.array(SOLE_RGB, dtype=np.float32) / 255.0
    return out


def make_pilot_outfit(src, dst, shirt_hex, helmet_hex, trousers_hex=None, shirt_floor=0.30):
    """Repeint la tenue (chemise + casque, pantalon si demandé) de src vers dst.
       shirt_floor : plus haut pour une tenue claire, sinon ses plis sont gris."""
    img = np.asarray(Image.open(src).convert("RGB")).astype(np.float32) / 255.0
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    shirt = region_mask(mx, SHIRT_RECT)
    helmet = region_mask(mx, HELMET_RECT)

    out = img.copy()
    out = tint(out, lum, shirt, shirt_hex, floor=shirt_floor)
    out = tint(out, lum, helmet, helmet_hex, floor=0.50)
    if trousers_hex is not None:
        trousers = region_mask(mx, TROUSERS_RECT) & ~region_mask(mx, TRIM_RECT)
        out = tint(out, lum, trousers, trousers_hex, floor=shirt_floor)

    out = np.clip(boots(out, lum), 0.0, 1.0)
    Image.fromarray((out * 255).astype("uint8")).save(dst)
    print(f"tenue pilote écrite -> {dst}  (chemise {shirt.sum()} px, casque {helmet.sum()} px)")

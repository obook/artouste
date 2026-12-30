"""
marquages.py
Peint les inscriptions d'une livrée dans l'atlas du fuselage et efface
les cocardes d'origine. Emplacements relevés sur la livrée Gendarmerie
d'Emmanuel Baranger, en fraction de l'atlas : un centre par flanc.

Auteur : O. Booklage
Licence : GPL v2
"""

import numpy as np
from PIL import Image, ImageDraw, ImageFont

POLICES = "/usr/share/fonts/truetype/dejavu/"
DROITE = POLICES + "DejaVuSansCondensed-Bold.ttf"
PENCHEE = POLICES + "DejaVuSansCondensed-BoldOblique.ttf"
BLANC = (235, 235, 230)
SOMBRE = (28, 32, 44)  # sur la livrée blanche
NOIR = (26, 26, 28)

SOUS_PORTE = ((0.256, 0.3845), (0.767, 0.3845))
RESERVOIR = ((0.8039, 0.6514), (0.9156, 0.6514))
# Lettres de 27 cm de haut sur 58 cm de large, d'après la photo du BIZ.
LARGEUR_RESERVOIR, SERRAGE_RESERVOIR = 0.0777, 0.626
ARRIERE = ((0.802, 0.519), (0.921, 0.519))
# Cocardes : centre et rayon, une par flanc.
COCARDES_PORTE = ((0.3815, 0.3590, 0.0185), (0.6435, 0.3590, 0.0185))
COCARDES_ARRIERE = ((0.8145, 0.519, 0.027), (0.908, 0.519, 0.027))
# Marquages de l'ALAT au 1er novembre 1985 (Malcros, pages 16 et 17).
# "armée de TERRE" commence 95 mm derrière le feu avant.
SOUS_PORTE_ALAT = ((0.293, 0.3845), (0.730, 0.3845))
# Cocarde de 30 cm, en haut à l'arrière du carter.
COCARDES_ALAT =((0.8263, 0.4946), (0.9011, 0.4946))
RAYON_COCARDE_M = 0.15
METRES_PAR_ATLAS = (8.385, 9.034)  # largeur et hauteur de l'atlas sur le carter arrière
# Part du rayon, couleur.
ANNEAUX = ((1.0, (236, 172, 48)), (0.88, (186, 34, 32)), (0.62, (226, 226, 220)), (0.31, (34, 62, 112)))
JAUNE = (245, 168, 0)  # celui de l'arceau
# Jambes de l'arceau, en pixels d'un atlas de 2048.
JAMBES = [[(260, 1450), (270, 1450), (342, 1281), (333, 1281)],
          [(1176, 982), (1185, 982), (1258, 1151), (1249, 1151)]]
# Longerons des patins sans leurs jambes, pour noircir().
PATIN = [(36, 1958), (80, 1971), (120, 1986), (164, 1994), (976, 1994),
         (976, 2017), (164, 2017), (120, 2009), (80, 1994), (36, 1981)]
PATINS = [PATIN, [(x, 3849 - y) for x, y in PATIN]]


def ecrire(chemin, texte, centres, largeur, police, couleur=BLANC, serrage=1.0):
    """Écrit le texte sur chaque flanc ; largeur en fraction de l'atlas, avant serrage."""
    img = Image.open(chemin).convert("RGB")
    cote = img.width
    # Taille de police déduite de la largeur voulue.
    essai = ImageFont.truetype(police, 100)
    taille = round(100 * largeur * cote / essai.getlength(texte))
    fonte = ImageFont.truetype(police, taille)
    w, h = round(largeur * cote) + 8, 2 * taille
    calque = Image.new("L", (w, h), 0)
    ImageDraw.Draw(calque).text((w / 2, h / 2), texte, font=fonte, fill=255, anchor="mm")
    calque = calque.resize((round(w * serrage), h), Image.LANCZOS)
    for x, y in centres:
        img.paste(couleur, (round(x * cote - calque.width / 2), round(y * cote - h / 2)), calque)
    img.save(chemin)


def noircir(chemin, polygones):
    """Peint des zones en noir (points en pixels d'un atlas de 2048), ombrage gardé."""
    img = Image.open(chemin).convert("RGB")
    masque = Image.new("L", img.size, 0)
    dessin = ImageDraw.Draw(masque)
    for points in polygones:
        points = [(x * img.width / 2048, y * img.width / 2048) for x, y in points]
        dessin.polygon(points, fill=255)
        # Débord de 3 px, pour les mipmaps.
        dessin.line(points + points[:1], fill=255, width=6)
    a = np.asarray(img).astype(np.float32)
    ombre = np.clip(a.mean(-1, keepdims=True) / 200.0, 0.5, 1.2)
    a = np.where(np.asarray(masque)[..., None] > 0, np.array(NOIR) * ombre, a)
    Image.fromarray(a.astype(np.uint8)).save(chemin)


def coller(chemin, panneau, coin, axe):
    """Colle une image (atlas de 2048) à son coin et son miroir autour de x = axe."""
    img = Image.open(chemin).convert("RGB")
    p = Image.open(panneau).convert("RGBA")
    img.paste(p, coin, p)
    p = p.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    img.paste(p, (round(2 * axe) - coin[0] - p.width, coin[1]), p)
    img.save(chemin)


def peindre_cocardes(chemin, cocardes):
    """Dessine les cocardes, rondes une fois posées sur la tôle."""
    a = np.asarray(Image.open(chemin).convert("RGB")).astype(np.float32)
    cote = a.shape[1]
    yy, xx = np.mgrid[0:a.shape[0], 0:cote]
    for cx, cy in cocardes:
        d = np.hypot((xx / cote - cx) * METRES_PAR_ATLAS[0], (yy / cote - cy) * METRES_PAR_ATLAS[1])
        for part, couleur in ANNEAUX:
            # Bord fondu sur un pixel.
            t = np.clip((part * RAYON_COCARDE_M - d) * cote / METRES_PAR_ATLAS[0] + 0.5, 0.0, 1.0)[..., None]
            a = a + (np.array(couleur) - a) * t
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(chemin)


def jaunir_jambes(chemin):
    """Peint en jaune les jambes de l'arceau, comme sur les photos."""
    img = Image.open(chemin).convert("RGB")
    dessin = ImageDraw.Draw(img)
    for points in JAMBES:
        points = [(x * img.width / 2048, y * img.width / 2048) for x, y in points]
        dessin.polygon(points, fill=JAUNE)
        dessin.line(points + points[:1], fill=JAUNE, width=4)
    img.save(chemin)


def effacer_cocardes(chemin, cocardes):
    """Remplace chaque cocarde par un dégradé entre ses bords, ligne par ligne."""
    a = np.asarray(Image.open(chemin).convert("RGB")).astype(np.float32).copy()
    cote = a.shape[1]
    for cx, cy, rayon in cocardes:
        x, y, r = (round(v * cote) for v in (cx, cy, rayon))
        for dy in range(-r, r + 1):
            demi = int((r * r - dy * dy) ** 0.5)
            g, d = x - demi, x + demi
            t = np.linspace(0.0, 1.0, d - g + 1)[:, None]
            a[y + dy, g:d + 1] = (1.0 - t) * a[y + dy, g] + t * a[y + dy, d]
    Image.fromarray(a.astype(np.uint8)).save(chemin)

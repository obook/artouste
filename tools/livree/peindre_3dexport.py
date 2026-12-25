#!/usr/bin/env python3
"""
peindre_3dexport.py
Peint une livrée (Gendarmerie, armée de terre, Protection civile, blanche) dans l'atlas
extérieur du modèle commercial 3dexport (sa_313b.jpg, 4096, hors dépôt).

La peinture se fait "en mètres" : la carte de position cuite par
cuire_geometrie.py --npy donne, pour chaque texel de l'atlas, son point sur
l'appareil. On choisit ainsi la teinte par zone (corps, poutre, train...),
puis on pose les marquages par leur place sur la cellule, quel que soit le
découpage de l'atlas.

Fond : la teinte de la livrée remplace la peinture d'origine. On ne garde de
l'origine que sa crasse fine (rapport à une médiane locale) ; les écarts trop
forts pour être de la crasse (aigles, textes, bords des anciens aplats) sont
neutralisés.

Chaîne (repère : x latéral, y vers la queue, z haut, en mètres) :

    convertir_3dexport.py -- Civil_FBX.FBX essai.glb --poste --obj cellule.obj
    cuire_geometrie.py -- cellule.obj geo 4096 --npy
    python3 tools/livree/peindre_3dexport.py gendarmerie geo sa_313b.jpg \\
        sa_313b_gendarmerie.jpg [--zones]

--zones peint chaque zone d'une couleur franche, pour régler les boîtes.
--test lance l'auto-contrôle sur des données synthétiques.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Zones de l'appareil : boîtes (xmin, ymin, zmin, xmax, ymax, zmax) en mètres.
# Un texel prend la première zone qui le contient, "corps" sinon. Le train
# s'arrête à 0,7 m de l'axe : plus près, c'est le bas de la cabine.
INF = 99.0
ZONES = {
    # Patins sur les côtés seulement : plus près de l'axe, c'est le ventre.
    # Leur bout avant se relève au-dessus de z = -1,15 m.
    "patins":  [(0.75, -INF, -INF, INF, INF, -1.15), (-INF, -INF, -INF, -0.75, INF, -1.15),
                (0.75, -INF, -INF, INF, -4.15, -0.85), (-INF, -INF, -INF, -0.75, -4.15, -0.85)],
    # Roues de manutention, au bout des patins.
    "roues":   [(0.75, -2.20, -1.40, INF, -1.40, -0.90), (-INF, -2.20, -1.40, -0.75, -1.40, -0.90)],
    "train":   [(0.70, -INF, -INF, INF, INF, -0.80), (-INF, -INF, -INF, -0.70, INF, -0.80)],
    "turbine": [(-0.65, -2.60, 0.15, 0.65, 0.30, INF)],
    "toit":    [(-INF, -INF, 0.10, INF, -2.60, INF)],
    "poutre":  [(-INF, -0.60, -INF, INF, INF, INF)],
}
ZONE_DEFAUT = "corps"
APERCU = {"patins": (40, 40, 40), "roues": (255, 0, 0), "train": (230, 230, 230), "turbine": (255, 0, 255),
          "toit": (0, 200, 255), "poutre": (255, 200, 0), "corps": (0, 160, 0)}

# Teintes par zone ; une zone absente garde la peinture d'origine (turbine,
# patins et roues noirs). Bleu, kaki et rouge repris des
# livrées du modèle libre (texture-*.png).
BLEU = (38, 52, 92)
KAKI = (78, 82, 52)
ROUGE = (170, 26, 24)
BLANC = (226, 226, 222)
NOIR = (26, 26, 28)
GRIS = (149, 158, 159)
LIVREES = {
    "gendarmerie": {"corps": BLEU, "poutre": BLEU, "train": BLEU, "toit": BLEU},
    "armeedeterre": {"corps": KAKI, "poutre": KAKI, "train": KAKI, "toit": KAKI},
    "protectioncivile": {"corps": ROUGE, "poutre": ROUGE, "train": ROUGE, "toit": ROUGE},
    "blanche": {"corps": BLANC, "poutre": BLANC, "train": BLANC, "toit": BLANC},
}
# Part de la crasse d'origine gardée : entière, elle donne au blanc un air de plâtre.
CRASSE_GARDEE = {"blanche": 0.35}
# Pièces peintes à part : contour convexe de profil (y, z), limites en x (les tubes
# du châssis passent juste devant), teinte des flancs, du dessus et du dessous.
PIECES = {
    "blanche": [
        # Réservoir.
        ([(-2.435, 0.10), (-1.615, 0.10), (-1.615, -1.03), (-2.535, -1.03)], (-0.465, 0.425),
         (58, 77, 107), NOIR, NOIR),
        # Carter arrière.
        ([(-1.515, 0.10), (-0.57, -0.05), (-0.54, -0.63), (-0.61, -0.77), (-1.29, -1.04), (-1.515, -1.04)],
         (-0.50, 0.50), (34, 52, 76), (34, 52, 76), GRIS),
    ],
}
# Décors : dessin SVG, hauteur du rendu en pixels, quatre points du dessin (dans
# son viewBox) et leur place (y, z) sur l'appareil, limites en x de la tôle.
CUISSON = "assets/models/Alouette-II/Models/cuisson/"
DECORS = {
    "blanche": [
        dict(svg=CUISSON + "panneau-chat.svg", hauteur=1048,
             dessin=[(236, 48), (856, 48), (860, 972), (84, 972)],
             place=[(-2.425, 0.025), (-1.632, 0.025), (-1.632, -0.932), (-2.517, -0.932)],
             limites=(-0.465, 0.425), plancher=0.33),
        dict(svg=CUISSON + "panneau-arriere.svg", hauteur=1300,
             dessin=[(125, 90), (795, 215), (786, 872), (281, 1180)],
             place=[(-1.500, 0.088), (-0.583, -0.062), (-0.618, -0.750), (-1.292, -1.018)],
             limites=(-0.50, 0.50), plancher=0.05),
    ],
}

POLICES = "/usr/share/fonts/truetype/dejavu/"
DROITE = POLICES + "DejaVuSansCondensed-Bold.ttf"
PENCHEE = POLICES + "DejaVuSansCondensed-BoldOblique.ttf"
PETITE = POLICES + "DejaVuSans-Bold.ttf"

# Marquages : centre (x ignoré, seul son signe compte : le flanc), hauteur
# en mètres (la largeur suit le texte), plancher = distance minimale à l'axe
# des texels peints (écarte les pièces intérieures, derrière la tôle).
# Chaque marquage est posé sur les deux flancs, lisible de l'extérieur.
# Jupe sous la porte : tôle de z = -1,08 à -0,82 m, de y = -4,25 à -2,9 m,
# qui rentre vers le bas (normale x jusqu'à 0,35).
SOUS_PORTE = {"y": -3.57, "z": -0.935, "plancher": 0.40}
RESERVOIR = {"y": -1.95, "z": -0.30, "plancher": 0.30}
ARRIERE = {"y": -0.88, "z": -0.32, "plancher": 0.05}
# Le numéro de série va en bas du carénage, comme sur le profil "JAY" : le
# panneau avant du nez des photos n'existe pas sur ce modèle (le montant
# avant fait 8 cm de large, trop peu de texels pour du texte).
BAS_CARENAGE = {"y": -1.55, "z": -0.74, "plancher": 0.30}
MARQUAGES = {
    "gendarmerie": [
        dict(SOUS_PORTE, texte="GENDARMERIE", hauteur=0.085, police=DROITE),
        dict(SOUS_PORTE, texte=None, filet=(1.30, 0.016), z=-0.855),
        dict(RESERVOIR, texte="JAY", hauteur=0.22, police=DROITE),
        dict(ARRIERE, cocarde=0.30),
        dict(BAS_CARENAGE, texte="SE 3130\nN° 1577", hauteur=0.06, police=PETITE),
    ],
    "armeedeterre": [
        dict(SOUS_PORTE, texte="armée de TERRE", hauteur=0.085, police=DROITE),
        dict(RESERVOIR, texte="CPL", hauteur=0.22, police=DROITE),
        dict(ARRIERE, cocarde=0.30),
        dict(BAS_CARENAGE, texte="SA313B\nN°1506", hauteur=0.06, police=PETITE),
    ],
    "protectioncivile": [
        dict(SOUS_PORTE, texte="PROTECTION CIVILE", hauteur=0.08, police=PENCHEE),
        dict(ARRIERE, texte="F-AYEM", hauteur=0.11, police=DROITE),
        dict(BAS_CARENAGE, texte="SE 313 B\nN°1635", hauteur=0.06, police=PETITE),
    ],
    "blanche": [
        dict(SOUS_PORTE, texte="F-BRHP", hauteur=0.11, police=DROITE, couleur=(28, 32, 44)),
    ],
}
COCARDE = [(1.0, (206, 36, 46)), (0.66, (240, 240, 236)), (0.33, (20, 45, 140))]

MEDIANE_PX = 25           # plus large qu'un trait de marquage, sur l'atlas 4096
CRASSE_MIN, CRASSE_MAX = 0.85, 1.10
MARQUAGE = 1.35           # au-delà de ce rapport, ce n'est plus de la crasse


def lire_geo(prefixe):
    pos = np.load(prefixe + "-position.npy")
    nor = np.load(prefixe + "-normale.npy")
    # Texel vide, ou mélangé au noir par la marge de cuisson : sa normale
    # n'est plus unitaire.
    cuit = np.abs(np.linalg.norm(nor, axis=-1) - 1.0) < 0.2
    return pos, nor, cuit


def zones(pos, cuit):
    """Nom de zone par texel ("" pour un texel non cuit)."""
    noms = np.full(pos.shape[:2], ZONE_DEFAUT, dtype=object)
    libre = cuit.copy()
    for nom, boites in ZONES.items():
        for x0, y0, z0, x1, y1, z1 in boites:
            dedans = libre & (pos[..., 0] >= x0) & (pos[..., 0] <= x1) \
                & (pos[..., 1] >= y0) & (pos[..., 1] <= y1) \
                & (pos[..., 2] >= z0) & (pos[..., 2] <= z1)
            noms[dedans] = nom
            libre &= ~dedans
    noms[~cuit] = ""
    return noms


def crasse(atlas, mediane_px=MEDIANE_PX):
    """Crasse fine de l'origine : luminance / médiane locale, marquages neutralisés."""
    lum = cv2.cvtColor(atlas, cv2.COLOR_RGB2GRAY)
    med = cv2.medianBlur(lum, mediane_px | 1).astype(np.float64)
    g = (lum.astype(np.float64) + 4.0) / (med + 4.0)
    g = np.where((g > MARQUAGE) | (g < 1.0 / MARQUAGE), 1.0, g)
    g = np.clip(g, CRASSE_MIN, CRASSE_MAX)
    return cv2.GaussianBlur(g, (0, 0), 0.7)


def fond(atlas, noms, livree, mediane_px=MEDIANE_PX):
    """Atlas repeint : teinte de zone x crasse, origine dans les autres zones."""
    sortie = atlas.astype(np.float64)
    g = 1.0 + (crasse(atlas, mediane_px)[..., None] - 1.0) * CRASSE_GARDEE.get(livree, 1.0)
    for zone, teinte in LIVREES[livree].items():
        ici = noms == zone
        sortie[ici] = (np.array(teinte, dtype=np.float64) * g[ici])
    return np.clip(sortie, 0, 255).astype(np.uint8), g[..., 0]


def image_marquage(m):
    """(RGBA float [0, 1], largeur en m, hauteur en m) d'un marquage."""
    if m.get("cocarde"):
        d = 512
        im = Image.new("RGBA", (d, d), (0, 0, 0, 0))
        dessin = ImageDraw.Draw(im)
        for r, couleur in COCARDE:
            e = d * (1.0 - r) / 2
            dessin.ellipse((e, e, d - e, d - e), fill=couleur + (255,))
        return np.asarray(im) / 255.0, m["cocarde"], m["cocarde"]
    if m.get("filet"):
        largeur, hauteur = m["filet"]
        return np.ones((8, 8, 4)), largeur, hauteur
    police = ImageFont.truetype(m["police"], 200)
    boite = [int(round(b)) for b in ImageDraw.Draw(Image.new("L", (1, 1))).multiline_textbbox(
        (0, 0), m["texte"], font=police, align="center")]
    marge = 10
    im = Image.new("RGBA", (boite[2] - boite[0] + 2 * marge, boite[3] - boite[1] + 2 * marge))
    ImageDraw.Draw(im).multiline_text((marge - boite[0], marge - boite[1]), m["texte"],
                                      font=police, fill=m.get("couleur", (240, 240, 236)) + (255,),
                                      align="center")
    rgba = np.asarray(im) / 255.0
    # La hauteur demandée est celle d'une ligne de texte, marges en plus.
    lignes = m["texte"].count("\n") + 1
    hauteur = m["hauteur"] * lignes * rgba.shape[0] / (rgba.shape[0] - 2 * marge)
    return rgba, hauteur * rgba.shape[1] / rgba.shape[0], hauteur


def poser(image, g, pos, nor, cuit, m):
    """Pose un marquage sur les deux flancs, multiplié par la crasse g."""
    rgba, largeur, hauteur = image_marquage(m)
    h, w = rgba.shape[:2]
    sortie = image.astype(np.float64)
    for cote in (1.0, -1.0):
        # Vu de l'extérieur du flanc 'cote', la droite du lecteur va vers
        # y * cote (vers la queue sur le flanc x > 0).
        u = (pos[..., 1] - m["y"]) * cote / largeur + 0.5
        v = (m["z"] - pos[..., 2]) / hauteur + 0.5
        ici = cuit & (nor[..., 0] * cote > 0.3) & (pos[..., 0] * cote > m["plancher"]) \
            & (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        px = rgba[(v[ici] * h).astype(int), (u[ici] * w).astype(int)]
        a = px[:, 3:4]
        sortie[ici] = sortie[ici] * (1 - a) + px[:, :3] * 255.0 * g[ici][:, None] * a
    return np.clip(sortie, 0, 255).astype(np.uint8)


def peindre_piece(image, g, pos, nor, cuit, piece):
    """Repeint une pièce : flancs, dessus et dessous, d'après la normale."""
    contour, (x0, x1), flancs, dessus, dessous = piece
    ici = cuit & (pos[..., 0] >= x0) & (pos[..., 0] <= x1)
    for (ya, za), (yb, zb) in zip(contour, contour[1:] + contour[:1]):
        ici &= (yb - ya) * (pos[..., 2] - za) - (zb - za) * (pos[..., 1] - ya) <= 0
    sortie = image.astype(np.float64)
    for teinte, face in ((flancs, np.abs(nor[..., 2]) <= 0.6), (dessus, nor[..., 2] > 0.6),
                         (dessous, nor[..., 2] < -0.6)):
        sortie[ici & face] = np.array(teinte, dtype=np.float64) * g[ici & face][:, None]
    return np.clip(sortie, 0, 255).astype(np.uint8)


def poser_decor(image, g, pos, nor, cuit, d):
    """Pose un dessin sur les deux flancs, en miroir : son avant reste vers le nez."""
    png = subprocess.run(["rsvg-convert", "-h", str(d["hauteur"]), d["svg"]],
                         check=True, capture_output=True).stdout
    dessin = cv2.cvtColor(cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR), cv2.COLOR_BGR2RGB)
    # Les points du dessin sont en unités du viewBox, égales aux pixels à cette hauteur.
    h = cv2.getPerspectiveTransform(np.float32(d["place"]), np.float32(d["dessin"]))
    sortie = image.copy()
    for cote in (1.0, -1.0):
        x = pos[..., 0]
        ici = cuit & (nor[..., 0] * cote > 0.3) & (x * cote > d["plancher"]) \
            & (x > d["limites"][0]) & (x < d["limites"][1])
        uv = cv2.perspectiveTransform(pos[ici][:, 1:3].astype(np.float32)[None], h)[0]
        # Petit débord hors des quatre points, pour couvrir la tôle jusqu'au bord.
        contour = np.float32(d["dessin"])
        dedans = (uv >= contour.min(0) - 15).all(1) & (uv <= contour.max(0) + 15).all(1)
        ys, xs = np.nonzero(ici)
        ys, xs = ys[dedans], xs[dedans]
        carte = np.zeros(cuit.shape + (2,), np.float32)
        carte[ys, xs] = uv[dedans]
        px = cv2.remap(dessin, carte, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[ys, xs]
        sortie[ys, xs] = np.clip(px * g[ys, xs][:, None], 0, 255).astype(np.uint8)
    return sortie


def peindre(atlas, pos, nor, cuit, livree):
    image, g = fond(atlas, zones(pos, cuit), livree)
    for piece in PIECES.get(livree, ()):
        image = peindre_piece(image, g, pos, nor, cuit, piece)
    for d in DECORS.get(livree, ()):
        image = poser_decor(image, g, pos, nor, cuit, d)
    for m in MARQUAGES[livree]:
        image = poser(image, g, pos, nor, cuit, m)
    return image


def apercu_zones(atlas, noms):
    sortie = atlas.copy()
    for zone, couleur in APERCU.items():
        sortie[noms == zone] = couleur
    return sortie


def autotest():
    # Gris uni à 50 % de crasse près, avec un carré noir de 4 px (un marquage).
    rng = np.random.default_rng(1)
    atlas = np.full((64, 64, 3), 150, np.uint8)
    atlas += rng.integers(0, 8, (64, 64, 1), dtype=np.uint8)
    atlas[30:34, 30:34] = 10
    noms = np.full((64, 64), "corps", dtype=object)
    peint, _ = fond(atlas, noms, "gendarmerie", mediane_px=9)
    lum = peint.astype(np.float64).mean(-1)
    carre, voisin = lum[30:34, 30:34].mean(), lum[20:28, 20:28].mean()
    assert abs(carre - voisin) / voisin < 0.10, (carre, voisin)
    assert abs(peint[10, 10].astype(int) - np.array(BLEU)).max() < 40, peint[10, 10]
    # Marquage moitié gauche blanche, sur un flanc plat x = +/-0,5 : la moitié
    # gauche vue de l'extérieur tombe vers le nez (y < 0) côté x > 0, vers la
    # queue côté x < 0 ; jamais en miroir.
    yy, zz = np.meshgrid(np.linspace(-0.5, 0.5, 64), np.linspace(0.5, -0.5, 64))
    for cote in (1.0, -1.0):
        pos = np.stack([np.full_like(yy, 0.5 * cote), yy, zz], -1)
        nor = np.zeros_like(pos)
        nor[..., 0] = cote
        cuit = np.ones(yy.shape, bool)
        image = np.zeros((64, 64, 3), np.uint8)
        global image_marquage
        vrai = image_marquage
        moitie = np.zeros((4, 4, 4))
        moitie[:, :2] = 1.0
        image_marquage = lambda m: (moitie, 0.8, 0.8)
        try:
            peint = poser(image, np.ones((64, 64)), pos, nor, cuit,
                          {"y": 0.0, "z": 0.0, "plancher": 0.1})
        finally:
            image_marquage = vrai
        nez, queue = peint[32, 16].max(), peint[32, 48].max()
        assert (nez > queue) == (cote > 0), (cote, nez, queue)
    print("autotest peindre_3dexport : OK")


def main():
    if "--test" in sys.argv:
        autotest()
        return
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 4 or args[0] not in LIVREES:
        raise SystemExit("Usage : peindre_3dexport.py <%s> prefixe_geo atlas.jpg sortie.jpg "
                         "[--zones]" % "|".join(LIVREES))
    livree, prefixe, entree, sortie = args
    atlas = np.asarray(Image.open(entree).convert("RGB"))
    pos, nor, cuit = lire_geo(prefixe)
    noms = zones(pos, cuit)
    if "--zones" in sys.argv:
        image = apercu_zones(atlas, noms)
    else:
        image = peindre(atlas, pos, nor, cuit, livree)
    Image.fromarray(image).save(sortie, quality=90)
    print("peindre_3dexport : %s -> %s" % (livree, sortie))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
estacade.py
Fabrique les deux jetées du chenal du Boucarot à Capbreton : la jetée sud, dalle
basse entre deux enrochements, et la jetée nord, promenade en béton adossée à
ses blocs.

La hauteur vient du LiDAR HD, la photo de la BD ORTHO est plaquée dessus et
l'emprise est détourée à la main sur cette photo. Le détourage évite le plateau
qu'une pièce rectangulaire (tools/piece_surface.py) pose sur la mer.

Altitudes relevées : dalle sud de 1,6 m côté plage à 0,6 m à la tête, promenade
nord à 3,6 m, quai à terre à 4,7 m.

Usage : python3 tools/monuments/estacade.py
Sortie : assets/models/monuments/capbreton/{estacade,jetee-nord}.{glb,jpg}
         et les lignes à reporter dans monuments.txt

Auteur : O. Booklage
Licence : GPL v2
"""

import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

RACINE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RACINE / "tools"))
from lidar.carte import sol_de_la_carte
from lidar.gltf import ecrire_glb
from lidar.maillage import normales_lissees
from lidar.services import (COUCHE_MNS, COUCHE_MNT, ORTHO_M_PAR_PX, telecharger_ortho,
                            telecharger_relief)

SORTIE = RACINE / "assets" / "models" / "monuments" / "capbreton"

# Tous les tracés sont en mètres depuis ce point, X est et Z sud.
REF_LON, REF_LAT = -1.4470, 43.6556
M_PAR_DEG_LAT = 111320.0
M_PAR_DEG_LON = M_PAR_DEG_LAT * math.cos(math.radians(REF_LAT))

PAS = 0.5          # maille native du LiDAR HD
JUPE_M = -1.5      # le bord plonge sous l'eau et sous le sable

# Axe du tablier de bois, du quai vers la tour, relevé au milieu des lames.
AXE_TABLIER = [(145.0, 66.8),(138.7, 65.1), (120.5, 59.7), (80.0, 49.3), (12.0, 30.7),
               (-12.7, 23.2), (-36.7, 17.5)]
# Demi-largeur où la photo montre le tablier et où le MNS en garde des échos.
DEMI_TABLIER_M = 2.6

# Tours, ôtées du relief et de la photo : elles ont leur propre modèle. Les deux
# derniers nombres donnent la direction où la dalle est nue, pour la recopier.
TOURS = [(-37.4, 21.9, 0, 1), (-72.2, 13.9, 0, 1), (-110.4, -39.0, 1, -0.2)]
RAYON_TOUR_M = 5.0          # relief à rabattre, galerie et contrefort compris
RAYON_PHOTO_TOUR_M = 2.4    # galerie vue de dessus sur la photo

QUAI_X = 132.0     # au-delà, vers l'est, on est sur le quai

EMPRISE_SUD = [
    (-79.3, 18.0), (-80.7, 14.0), (-76.7, 9.3), (-70.7, 7.0), (-61.3, 7.0), (-52.0, 6.0),
    (-45.3, 7.7), (-38.7, 8.0), (-31.3, 10.3), (-24.0, 11.3), (-16.0, 14.0), (-8.7, 16.0),
    (1.3, 18.7), (12.0, 21.3), (22.9, 25.1), (37.7, 29.7), (54.9, 34.9), (70.9, 38.9),
    (86.9, 42.9), (102.9, 48.6), (118.9, 53.1), (130.3, 56.6), (146.1, 60.0), (160.0, 63.5),
    # Bord du quai : le relief de la carte l'arrondit à 2,3 m au lieu de 5,1 m, et
    # le tablier y finissait dans le vide.
    (200.0, 74.0), (200.0, 104.0), (160.0, 95.0), (132.0, 92.0), (137.6, 70.0),
    (128.0, 64.8), (114.1, 61.6), (109.9, 61.6), (108.8, 65.9), (102.9, 65.3), (96.0, 63.7),
    (88.0, 61.6), (80.0, 58.9), (12.0, 42.0), (5.3, 40.7), (-1.3, 39.7), (-9.3, 36.7),
    (-18.0, 36.0), (-24.7, 36.7), (-29.3, 40.0), (-33.3, 44.3), (-37.3, 42.0), (-42.0, 35.3),
    (-45.3, 29.3), (-50.7, 26.0), (-59.3, 28.0), (-66.0, 28.7), (-71.3, 28.0), (-76.0, 22.7),
]
EMPRISE_NORD = [
    (-112.5, -37.0), (-108.0, -36.0), (-96.0, -39.0), (-84.0, -40.7), (-72.0, -41.2),
    (-60.0, -41.0), (-48.0, -39.5), (-38.0, -37.2), (-32.3, -35.7),
    # Pied de la jetée : le sable de la carte y est 2 m trop bas.
    (-14.0, -32.0), (0.0, -29.0), (16.0, -23.8), (22.0, -22.0), (16.0, -45.0), (-10.0, -52.0),
    (-36.0, -47.0), (-48.0, -53.0), (-58.0, -58.0), (-68.0, -62.0), (-80.0, -64.0),
    (-91.0, -61.0), (-104.0, -57.0), (-115.0, -52.0), (-119.0, -46.0), (-117.0, -40.0),
]


# Mur de la jetée nord : de la tête, en contournant la balise, jusqu'à la plage.
QUAI_NORD = [
    (-110.6, -41.7), (-112.6, -40.6), (-113.0, -38.4), (-112.0, -36.8), (-108.0, -36.4),
    (-96.0, -39.0), (-84.0, -40.7), (-72.0, -41.2), (-60.0, -41.0), (-48.0, -39.5),
    (-38.0, -37.2), (-32.3, -35.7),
]
# Bord de la promenade côté blocs, relevé sur la BD ORTHO. La dalle entre les deux
# tracés est posée plane : le LiDAR y met des creux et des bords en dents.
BLOCS_NORD = [
    (-112.4, -40.9), (-110.0, -41.3), (-100.7, -43.8), (-88.7, -45.7), (-78.7, -46.7),
    (-69.3, -46.8), (-61.3, -46.2), (-51.3, -44.9), (-38.7, -42.7), (-32.3, -42.7),
]
# Suite du mur vers le port, au ras du sable, relevée sur la BD ORTHO.
RIVE_NORD = [(-32.3, -35.7), (-14.0, -32.0), (0.0, -29.0), (16.0, -23.8), (46.0, -14.9)]
FONDU_M = 4.0            # largeur du raccord entre le LiDAR et le sol de la carte
FONDU_PLAGE_M = 25.0     # au pied de la jetée nord, où le sable a 2 m à rattraper
DALLE_NORD_M = 3.6
FINESSE_NORD = 2       # agrandissement de la photo, pour un grain de béton net
QUAI_HAUT_M = 3.8        # dessus de la poutre
QUAI_POUTRE_M = 1.3
QUAI_PERIODE_M = 14.4    # longueur de mur couverte par une largeur de texture
QUAI_PX = 128
CRENEAU_PAS_M = 3.0      # mesuré sur la BD ORTHO, moitié gris, moitié blanc
CRENEAU_DEBUT_M = 26.0   # la tête, autour de la balise, est pleine
CRENEAU_PX = 10


def lon_lat(x, z):
    return REF_LON + x / M_PAR_DEG_LON, REF_LAT - z / M_PAR_DEG_LAT


def distance(x, z, ligne):
    """Distance de chaque point à une ligne brisée."""
    mini = np.full(np.shape(x), np.inf)
    for (ax, az), (bx, bz) in zip(ligne, ligne[1:]):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0.0, 1.0)
        mini = np.minimum(mini, np.hypot(x - ax - t * dx, z - az - t * dz))
    return mini


def effacer_ouvrages(photo, x0, z0, tablier):
    """Remplace le tablier et les tours photographiés par la dalle voisine : ils
       ont leur modèle, et leur photo se verrait au sol."""
    pixels = np.array(photo)
    haut, large = pixels.shape[:2]
    col, lig = np.meshgrid(np.arange(large), np.arange(haut))
    x, z = x0 + col * ORTHO_M_PAR_PX, z0 + lig * ORTHO_M_PAR_PX
    # Les tours d'abord : le tablier recopie la dalle au pied de la tour verte.
    for tx, tz, vers_x, vers_z in TOURS:
        touche = np.hypot(x - tx, z - tz) < RAYON_PHOTO_TOUR_M
        decalage = 2.0 * RAYON_PHOTO_TOUR_M / ORTHO_M_PAR_PX
        pixels[touche] = pixels[np.clip(lig + int(round(vers_z * decalage)), 0, haut - 1),
                                np.clip(col + int(round(vers_x * decalage)), 0, large - 1)][touche]
    if tablier:
        touche = distance(x, z, AXE_TABLIER) < DEMI_TABLIER_M
        decalage = int(round(2.0 * DEMI_TABLIER_M / ORTHO_M_PAR_PX))
        pixels[touche] = pixels[np.minimum(lig + decalage, haut - 1), col][touche]
    return Image.fromarray(pixels)


def texture_quai(largeur):
    """Bande du quai nord, d'après photo : poutre blanche un peu rouillée, puis
       palplanches sombres au pas de 0,96 m, puis le gris des créneaux sur les
       dernières lignes. Elle se raccorde en largeur."""
    haut_poutre = int(QUAI_PX * QUAI_POUTRE_M / (QUAI_HAUT_M - JUPE_M))
    image = Image.new("RGB", (largeur, QUAI_PX), (36, 22, 18))
    dessin = ImageDraw.Draw(image)
    hasard = random.Random(1975)   # tirage fixe : fichier stable d'un essai à l'autre
    dessin.rectangle([0, 0, largeur, haut_poutre], fill=(228, 222, 208))
    for _ in range(largeur // 30):
        x, y = hasard.randrange(largeur), hasard.randrange(haut_poutre // 2)
        teinte = hasard.choice([(206, 184, 150), (188, 150, 104), (214, 202, 180)])
        dessin.rectangle([x, y, x + hasard.randint(1, 4), haut_poutre], fill=teinte)
    planches = round(QUAI_PERIODE_M / 0.96)
    for i in range(planches):
        x = i * largeur // planches
        dessin.rectangle([x, haut_poutre + 1, x + int(0.35 * largeur / planches), QUAI_PX],
                         fill=(84 + hasard.randint(-14, 18), 54, 38))
    dessin.rectangle([0, QUAI_PX - CRENEAU_PX, largeur, QUAI_PX], fill=(118, 111, 100))
    return image


def v_du_gris(v0):
    """Ordonnée du béton gris uni, au bas de la bande du quai."""
    return 1.0 - (1.0 - v0) * 0.5 * CRENEAU_PX / QUAI_PX


def dalle_nord(uv_photo, v0):
    """Promenade plane de la jetée nord : le dessus porte la photo, les chants côté
       blocs et côté plage un béton uni."""
    xs = np.linspace(BLOCS_NORD[0][0], BLOCS_NORD[-1][0], 80)
    eau, blocs = np.array(QUAI_NORD[2:]), np.array(BLOCS_NORD)
    z_eau = np.interp(xs, eau[:, 0], eau[:, 1])
    z_blocs = np.interp(xs, blocs[:, 0], blocs[:, 1])
    p, n, t = [], [], []

    def quad(coins, normale, uvs):
        for c in (0, 1, 2, 2, 1, 3):
            p.append(coins[c])
            n.append(normale)
            t.append(uvs[c])

    uni = [(0.5, v_du_gris(v0))] * 4
    y = DALLE_NORD_M
    for k in range(len(xs) - 1):
        a, b = k, k + 1
        dessus = [(xs[a], y, z_blocs[a]), (xs[a], y, z_eau[a]),
                  (xs[b], y, z_blocs[b]), (xs[b], y, z_eau[b])]
        quad(dessus, (0.0, 1.0, 0.0), [uv_photo(cx, cz) for cx, _, cz in dessus])
        quad([(xs[a], y, z_blocs[a]), (xs[b], y, z_blocs[b]),
              (xs[a], JUPE_M, z_blocs[a]), (xs[b], JUPE_M, z_blocs[b])], (0.0, 0.0, -1.0), uni)
    quad([(xs[-1], y, z_blocs[-1]), (xs[-1], y, z_eau[-1]),
          (xs[-1], JUPE_M, z_blocs[-1]), (xs[-1], JUPE_M, z_eau[-1])], (1.0, 0.0, 0.0), uni)
    return np.array(p), np.array(n), np.array(t)


def mur_de_rive(hauteur_en, v0):
    """Suite du mur après la jetée : palplanches et couronnement de béton, dont le
       dessus suit le sable. hauteur_en : relief de la pièce en un point."""
    axe = np.array(RIVE_NORD)
    cumul = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(axe, axis=0).T))])
    d = np.arange(0.0, cumul[-1], 1.0)
    xs, zs = np.interp(d, cumul, axe[:, 0]), np.interp(d, cumul, axe[:, 1])
    hauts = np.array([max(hauteur_en(px, pz - r) for r in (0.5, 1.0, 1.5, 2.0))
                      for px, pz in zip(xs, zs)]) + 0.08
    # Maximum glissant puis moyenne : lisse, et jamais sous le sable.
    hauts = np.max([np.pad(hauts, 2, mode="edge")[k:k + len(d)] for k in range(5)], axis=0)
    hauts = np.convolve(np.pad(hauts, 2, mode="edge"), np.ones(5) / 5, mode="valid")
    v_haut = v0 + (1.0 - v0) * (QUAI_POUTRE_M / (QUAI_HAUT_M - JUPE_M) + 0.04)
    v_fin = 1.0 - (1.0 - v0) * (CRENEAU_PX + 3) / QUAI_PX
    gris = v_du_gris(v0)
    p, n, t = [], [], []
    for k in range(len(d) - 1):
        a, b = k, k + 1
        u_a, u_b = d[a] / QUAI_PERIODE_M, d[b] / QUAI_PERIODE_M
        face = [((xs[i], y, zs[i] + 0.1), (u, v)) for i, u, y, v in (
            (a, u_a, hauts[a], v_haut), (b, u_b, hauts[b], v_haut),
            (a, u_a, JUPE_M, v_fin), (b, u_b, JUPE_M, v_fin))]
        dessus = [((xs[i], hauts[i], zs[i] + dz), (0.5, gris)) for i, dz in (
            (a, -1.9), (b, -1.9), (a, 0.1), (b, 0.1))]
        for coins, normale in ((face, (0.0, 0.0, 1.0)), (dessus, (0.0, 1.0, 0.0))):
            for c in (0, 2, 1, 1, 2, 3):
                p.append(coins[c][0])
                n.append(normale)
                t.append(coins[c][1])
    return np.array(p), np.array(n), np.array(t)


def affiner(photo, facteur, x0, z0):
    """Agrandit la photo et donne un grain à la promenade : à 0,2 m par pixel, le
       béton vu de près n'est qu'un flou."""
    grande = photo.resize((photo.width * facteur, photo.height * facteur), Image.LANCZOS)
    pixels = np.array(grande).astype(float)
    hasard = np.random.default_rng(1975)
    fin = hasard.normal(0.0, 7.0, pixels.shape[:2])
    echelle = facteur / ORTHO_M_PAR_PX
    dalle = Image.new("L", grande.size)
    ImageDraw.Draw(dalle).polygon([((px - x0) * echelle, (pz - z0) * echelle)
                                   for px, pz in BLOCS_NORD + QUAI_NORD[:1:-1]], fill=1)
    pixels += (fin * np.array(dalle))[:, :, None]
    return Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))


def mur_de_quai(ligne, v0):
    """Triangles du mur : poutre en saillie, son dessus et les palplanches.
       v0 : ordonnée de texture où commence la bande du quai."""
    def v(y):
        # Un cran sous le bord, pour que le filtrage ne ramène pas la photo.
        return v0 + (1.0 - v0) * (0.02 + 0.98 * (QUAI_HAUT_M - y) / (QUAI_HAUT_M - JUPE_M))

    # Sens du tracé : l'eau est à droite, la normale sortante vaut (-dz, dx).
    axe = np.array(ligne)
    pas = np.diff(axe, axis=0)
    longueurs = np.hypot(pas[:, 0], pas[:, 1])
    sorties = np.stack([-pas[:, 1], pas[:, 0]], axis=1) / longueurs[:, None]
    aux_points = np.concatenate([sorties[:1], sorties[:-1] + sorties[1:], sorties[-1:]])
    aux_points /= np.hypot(aux_points[:, 0], aux_points[:, 1])[:, None]
    u = np.concatenate([[0.0], np.cumsum(longueurs)]) / QUAI_PERIODE_M
    bas_poutre = QUAI_HAUT_M - QUAI_POUTRE_M
    v_fin = 1.0 - (1.0 - v0) * (CRENEAU_PX + 3) / QUAI_PX   # avant le gris des créneaux
    #      écart haut, y haut, écart bas, y bas, ordonnées de texture
    bandes = [(0.45, QUAI_HAUT_M, 0.45, bas_poutre, v(QUAI_HAUT_M), v(bas_poutre + 0.05)),
              (-0.60, QUAI_HAUT_M, 0.45, QUAI_HAUT_M, v(QUAI_HAUT_M), v(QUAI_HAUT_M - 0.2)),
              (-0.60, QUAI_HAUT_M, -0.60, bas_poutre, v(QUAI_HAUT_M), v(bas_poutre + 0.05)),
              (0.30, bas_poutre, 0.30, JUPE_M, v(bas_poutre - 0.05), v_fin)]
    p, n, t = [], [], []

    def poser(bouts, sorties_bouts, u_bouts, face, bande):
        """Un quadrilatère entre deux points du tracé."""
        e0, y0, e1, y1, v_0, v_1 = bande
        coins = [((*(bouts[k] + sorties_bouts[k] * e),), y, (u_bouts[k], w))
                 for k, e, y, w in ((0, e0, y0, v_0), (1, e0, y0, v_0),
                                    (1, e1, y1, v_1), (0, e1, y1, v_1))]
        normale = (0.0, 1.0, 0.0) if y0 == y1 else (face[0], 0.0, face[1])
        for c in (0, 3, 1, 1, 3, 2):
            (cx, cz), cy, uv = coins[c]
            p.append((cx, cy, cz))
            n.append(normale)
            t.append(uv)

    for i in range(len(axe) - 1):
        for bande in bandes:
            poser(axe[i:i + 2], aux_points[i:i + 2], u[i:i + 2], sorties[i], bande)

    # Créneaux : un parement gris sur la poutre, dessus compris.
    cumul = u * QUAI_PERIODE_M
    gris = v_du_gris(v0)
    for d in np.arange(CRENEAU_DEBUT_M, cumul[-1] - CRENEAU_PAS_M, CRENEAU_PAS_M):
        bornes = np.array([d, d + 0.5 * CRENEAU_PAS_M])
        bouts = np.stack([np.interp(bornes, cumul, axe[:, k]) for k in (0, 1)], axis=1)
        dehors = np.stack([np.interp(bornes, cumul, aux_points[:, k]) for k in (0, 1)], axis=1)
        for bande in ((0.48, QUAI_HAUT_M + 0.03, 0.48, bas_poutre, gris, gris),
                      (-0.10, QUAI_HAUT_M + 0.03, 0.48, QUAI_HAUT_M + 0.03, gris, gris)):
            poser(bouts, dehors, (0.5, 0.5), dehors[0], bande)
    return np.array(p), np.array(n), np.array(t)


def fabriquer(nom, titre, emprise, plafond_tours, tablier=False, quai=None):
    """plafond_tours : hauteur de la dalle au pied des tours.
       quai : tracé d'un mur vertical, sinon None."""
    # Une maille de marge après le fondu, pour que la jupe tienne dans la grille.
    marge = (FONDU_PLAGE_M if quai else FONDU_M) + 1.0
    x0 = math.floor(min(p[0] for p in emprise)) - marge
    z0 = math.floor(min(p[1] for p in emprise)) - marge
    nx = int((math.ceil(max(p[0] for p in emprise)) + marge - x0) / PAS) + 1
    nz = int((math.ceil(max(p[1] for p in emprise)) + marge - z0) / PAS) + 1
    x1, z1 = x0 + (nx - 1) * PAS, z0 + (nz - 1) * PAS

    def bbox(marge):
        ouest, nord = lon_lat(x0 - marge, z0 - marge)
        est, sud = lon_lat(x1 + marge, z1 + marge)
        return sud, ouest, nord, est

    # Demi-maille de marge : le service rend des pixels, la grille est aux noeuds.
    mns = telecharger_relief(COUCHE_MNS, bbox(0.5 * PAS), nx, nz)
    mnt = telecharger_relief(COUCHE_MNT, bbox(0.5 * PAS), nx, nz)
    x, z = np.meshgrid(x0 + np.arange(nx) * PAS, z0 + np.arange(nz) * PAS)

    # Médiane 3 x 3 : le MNS porte des pointes isolées entre les blocs.
    bords = np.pad(mns, 1, mode="edge")
    hauteurs = np.median([bords[dj:dj + nz, di:di + nx] for dj in range(3) for di in range(3)],
                         axis=0)

    contour = Image.new("L", (nx, nz))
    ImageDraw.Draw(contour).polygon([((px - x0) / PAS, (pz - z0) / PAS) for px, pz in emprise],
                                    fill=1)
    ecart = np.where(np.array(contour, dtype=bool), 0.0,
                     distance(x, z, emprise + emprise[:1]))
    # Pas de raccord en pente là où l'ouvrage tombe à pic.
    if quai:
        rive = np.array(quai[2:] + RIVE_NORD[1:])
        a_pic = z > np.interp(x, rive[:, 0], rive[:, 1])
    else:
        a_pic = (x > QUAI_X - 8.0) & (z > 60.0)

    if tablier:
        # MNT aussi sur le quai, dont les kiosques sont dans le MNS.
        sol_nu = (distance(x, z, AXE_TABLIER) < DEMI_TABLIER_M + 1.0) | (x > QUAI_X)
        hauteurs[sol_nu] = mnt[sol_nu]
    for tx, tz, _, _ in TOURS:
        pied = np.hypot(x - tx, z - tz) < RAYON_TOUR_M
        hauteurs[pied] = np.minimum(hauteurs[pied], plafond_tours)
    if quai:
        # La dalle et la poutre ont leur géométrie : le relief passe dessous.
        eau, blocs = np.array(quai[2:]), np.array(BLOCS_NORD)
        bout = eau[-1, 0]
        sous_dalle = ((z < np.interp(x, eau[:, 0], eau[:, 1]) + 2.0) & (x < bout)
                      & (z > np.interp(x, blocs[:, 0], blocs[:, 1]) - 0.8))
        hauteurs[sous_dalle] = np.minimum(hauteurs[sous_dalle], DALLE_NORD_M - 0.3)
        # Le sable monte jusqu'au bout de la dalle, en pente de 6 %.
        plage = x >= bout - 1.5
        sable = plage | (ecart > 0.0)
        hauteurs[sable] = mnt[sable]
        pente = DALLE_NORD_M - 0.05 - 0.06 * distance(x, z, [tuple(blocs[-1]), tuple(eau[-1])])
        # Plus raide vers le nord, où elle ferait une marche le long des blocs.
        pente -= 0.3 * np.maximum(blocs[-1, 1] - z, 0.0)
        hauteurs[plage] = np.maximum(hauteurs[plage], pente[plage])

    # Autour de l'emprise, le relief rejoint le sol de la carte et passe dessous.
    # Un bord coupé net étirait la photo sur une falaise.
    sol = sol_de_la_carte("cote-landes", *lon_lat(x, z))
    dedans = ecart <= 0.0
    # Dans l'emprise, la pièce reste au-dessus de la carte, sinon elle s'y noie par plaques.
    hauteurs[dedans] = np.maximum(hauteurs, sol + 0.12)[dedans]
    fondu = np.full(x.shape, FONDU_M)
    if quai:
        fondu = np.interp(x, [-50.0, -25.0], [FONDU_M, FONDU_PLAGE_M])
    poids = np.clip(1.0 - ecart / fondu, 0.0, 1.0)
    poids = poids * poids * (3.0 - 2.0 * poids)
    hauteurs = poids * hauteurs + (1.0 - poids) * (sol - 0.6)

    # Une maille est gardée si elle est dans l'ouvrage ou son raccord, et si elle
    # ou une voisine dépasse du sol de la carte.
    retenu = np.where(a_pic, ecart <= 0.0, ecart < fondu)
    visible = np.pad(hauteurs > sol - 0.15, 2)
    proche = np.any([visible[dj:dj + nz, di:di + nx] for dj in range(5) for di in range(5)], axis=0)
    garde = np.ones((nz - 1, nx - 1), dtype=bool)
    for bloc in (retenu, proche):
        garde &= bloc[:-1, :-1] & bloc[1:, :-1] & bloc[:-1, 1:] & bloc[1:, 1:]
    # Un bord qui dépasse du sol plonge pour se fermer, sauf derrière les murs de la
    # jetée nord. Un bord déjà enterré reste tel quel : vertical, il ressortait en
    # traits à travers le sable, le moteur avançant les faces raides.
    voisins = np.pad(garde, 1).astype(int)
    compte = voisins[:-1, :-1] + voisins[1:, :-1] + voisins[:-1, 1:] + voisins[1:, 1:]
    normales = normales_lissees(hauteurs, PAS)
    relief = hauteurs.copy()
    if not quai:
        hauteurs[(compte > 0) & (compte < 4) & (hauteurs > sol - 0.15)] = JUPE_M

    j, i = np.nonzero(garde)
    a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i, (j + 1) * nx + i + 1
    indices = np.stack([a, c, b, b, c, d], axis=1).ravel()
    positions = np.stack([x, hauteurs, z], axis=-1).reshape(-1, 3)
    normales = normales.reshape(-1, 3)
    utiles, indices = np.unique(indices, return_inverse=True)
    uvs = np.stack([(x - x0) / (x1 - x0), (z - z0) / (z1 - z0)], axis=-1).reshape(-1, 2)[utiles]
    positions, normales = positions[utiles], normales[utiles]

    photo = telecharger_ortho(bbox(0.0), int(round((x1 - x0) / ORTHO_M_PAR_PX)),
                              int(round((z1 - z0) / ORTHO_M_PAR_PX)))
    photo = effacer_ouvrages(photo, x0, z0, tablier)
    if quai:
        # La bande du quai est collée sous la photo : un modèle, une texture.
        bande = texture_quai(photo.width)
        bande = bande.resize((bande.width * FINESSE_NORD, bande.height * FINESSE_NORD), Image.NEAREST)
        photo = affiner(photo, FINESSE_NORD, x0, z0)
        totale = photo.height + bande.height
        agrandie = Image.new("RGB", (photo.width, totale))
        agrandie.paste(photo, (0, 0))
        agrandie.paste(bande, (0, photo.height))
        v0 = photo.height / totale
        uvs[:, 1] *= v0

        def uv_photo(px, pz):
            return (px - x0) / (x1 - x0), v0 * (pz - z0) / (z1 - z0)

        def hauteur_en(px, pz):
            return relief[int(round((pz - z0) / PAS)), int(round((px - x0) / PAS))]

        for p, n, t in (mur_de_quai(quai, v0), dalle_nord(uv_photo, v0),
                        mur_de_rive(hauteur_en, v0)):
            indices = np.concatenate([indices, len(positions) + np.arange(len(p))])
            positions = np.concatenate([positions, p])
            normales = np.concatenate([normales, n])
            uvs = np.concatenate([uvs, t])
        photo = agrandie
    SORTIE.mkdir(parents=True, exist_ok=True)
    photo.save(SORTIE / f"{nom}.jpg", quality=90)

    # Le moteur recentre tout monument sur sa boîte englobante : la coordonnée
    # déclarée est celle de ce centre.
    cx = 0.5 * (positions[:, 0].min() + positions[:, 0].max())
    cz = 0.5 * (positions[:, 2].min() + positions[:, 2].max())
    positions[:, 0] -= cx
    positions[:, 2] -= cz
    ecrire_glb(SORTIE / f"{nom}.glb", positions, normales, uvs, indices, f"{nom}.jpg", nom)

    assert positions[:, 1].min() == JUPE_M, "le bord ne plonge pas"
    assert positions[:, 1].max() < 7.0, "une tour ou un écho du tablier reste dans le relief"
    lon, lat = lon_lat(cx, cz)
    print(f"[jetée] {nom} : {len(indices) // 3} triangles, sommet {positions[:, 1].max():.1f} m")
    print(f"    {lon:.6f} {lat:.6f} {JUPE_M} 0 1 1 0 capbreton/{nom}.glb {titre}")


def main():
    fabriquer("estacade", "Estacade de Capbreton", EMPRISE_SUD, 0.8, tablier=True)
    fabriquer("jetee-nord", "Jetée nord de Capbreton", EMPRISE_NORD, 3.6,
              quai=QUAI_NORD)


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"[erreur] {err}", file=sys.stderr)
        sys.exit(1)

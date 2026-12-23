#!/usr/bin/env python3
"""Remet chaque tour du Front de Seine à sa vraie place et refait ses textures.

seine_poses.txt donne la pose de chaque bâtiment, calée sur le LiDAR HD. Les
façades d'origine n'ont qu'un pixel par mètre : elles sont redessinées dans leurs
couleurs. Chaque toit reçoit la photo IGN.

Usage, avant asseoir_ac.py :
    front_de_seine.py beaugrenelle-ba.ac sortie.ac      (écrit aussi seine.jpg)

Affiche les lignes de monuments.txt : le modèle, puis un dégagement par immeuble
BD TOPO remplacé.

Données : IGN Géoplateforme (BD ORTHO), Licence Ouverte Etalab 2.0.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import io
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy.ndimage import (binary_erosion, binary_fill_holes, distance_transform_edt, gaussian_filter,
                           label)

from asseoir_ac import RACINE, lire_modele, metres_par_degre, pieces
from immeuble_accole import emprises
from lidar import services

CARTE = 'paris'
LON, LAT = 2.2846, 48.850166
POSES = Path(__file__).with_name('seine_poses.txt')
SOURCE = RACINE / 'assets/models/monuments/paris/Texture03.png'
COUCHE = 'IGNF_LIDAR-HD_MNH_ELEVATION.ELEVATIONGRIDCOVERAGE.WGS84G'
CHEMINEE, CHANTIER, HOTEL = 5, 14, 19       # rangs dans seine_poses.txt
TOIT_UNI = (168, 162, 152)                  # tour photographiée en travaux
MARGE = 9                                   # autour des toits, pour le décalage de la photo

QUART = 256                # le modèle n'utilise que le quart bas gauche de la texture
FINESSE = 8                # agrandissement des façades
M_PAR_PX = 0.2             # photo des toits

# Façades refaites : x0, x1, y0, y1 dans le quart de texture, travées, étages,
# couleurs du mur et du vitrage, part vitrée en largeur et en hauteur, reprise
# des nuances d'origine (0 à 1).
FACADES = (
    (48, 82, 46, 128, 12, 32, (180, 172, 168), (78, 78, 82), (.80, .45), .4),
    (82, 106, 46, 128, 10, 30, (198, 198, 192), (82, 92, 100), (.62, .60), .3),
    (106, 128, 46, 128, 9, 30, (132, 120, 112), (54, 54, 58), (.60, .60), .9),
    (82, 128, 0, 45, 16, 16, (138, 136, 134), (60, 62, 68), (.60, .55), .4),
    (128, 156, 51, 128, 10, 33, (146, 124, 110), (60, 58, 60), (.62, .66), .2),
    (156, 184, 51, 128, 10, 15, (92, 74, 78), (170, 184, 194), (.92, .66), .4),
    (184, 221, 51, 128, 14, 14, (92, 94, 86), (150, 154, 146), (.88, .88), .8),
    (221, 256, 57, 128, 9, 16, (116, 110, 106), (190, 192, 192), (.96, .48), .6),
    (0, 30, 128, 192, 8, 16, (150, 142, 132), (82, 94, 98), (.94, .50), .5),
    (30, 61, 128, 192, 14, 31, (202, 200, 200), (66, 66, 70), (.50, .84), .9),
    (128, 173, 131, 210, 12, 31, (208, 186, 144), (52, 50, 50), (.86, .45), .5),
    (194, 220, 132, 256, 22, 51, (34, 36, 48), (68, 76, 94), (.62, .66), .2),
    (231, 256, 0, 25, 4, 3, (156, 156, 152), (120, 142, 164), (.88, .88), .3),
)
NOVOTEL = (130, 228, 6, 51, 12, 7)


def refaire_facades():
    """Quart de texture agrandi, façades redessinées par-dessus."""
    alea = np.random.default_rng(3)
    petit = Image.open(SOURCE).convert('RGB').crop((0, 256, QUART, 256 + QUART))
    source = np.asarray(petit, float)
    grand = np.asarray(petit.resize((QUART * FINESSE,) * 2, Image.LANCZOS), float).copy()

    def cases(x0, x1, y0, y1, colonnes, etages):
        X = np.linspace(x0, x1, colonnes + 1)
        Y = np.linspace(y0, y1, etages + 1)
        for i in range(colonnes):
            for j in range(etages):
                yield X[i], X[i + 1], Y[j], Y[j + 1]

    def plein(x0, x1, y0, y1, couleur):
        a, b, c, d = (int(round(v * FINESSE)) for v in (x0, x1, y0, y1))
        grand[c:max(d, c + 1), a:max(b, a + 1)] = np.clip(couleur, 0, 255)

    for x0, x1, y0, y1, colonnes, etages, mur, vitre, part, nuance in FACADES:
        moyenne = source[y0:y1, x0:x1].mean((0, 1))
        for a, b, c, d in cases(x0, x1, y0, y1, colonnes, etages):
            local = source[int(c):max(int(math.ceil(d)), int(c) + 1),
                           int(a):max(int(math.ceil(b)), int(a) + 1)].mean((0, 1))
            teinte = 1 + nuance * (local / moyenne - 1)
            plein(a, b, c, d, np.array(mur) * teinte)
            l, h = (b - a) * part[0], (d - c) * part[1]
            x, y = (a + b - l) / 2, (c + d - h) / 2
            verre = np.array(vitre) * teinte * (1 + alea.normal(0, .12))
            plein(x, x + l, y, y + h, verre)
            plein(x, x + l, y, y + h * .22, verre * .72)          # ombre du linteau

    # Édicules des toits, presque noirs à l'origine.
    plein(0, 45, 24, 31, TOIT_UNI)

    # Novotel : caissons rouges autour de fenêtres claires.
    for a, b, c, d in cases(*NOVOTEL):
        l, h = b - a, d - c
        plein(a, b, c, d, (168, 152, 152))
        plein(a + .08 * l, b - .08 * l, c + .08 * h, d - .08 * h, (150, 34, 44))
        plein(a + .24 * l, b - .24 * l, c + .26 * h, d - .26 * h,
              np.array((206, 198, 172)) * (1 + alea.normal(0, .10)))
    return Image.fromarray(np.uint8(grand))


def lire_poses():
    poses, immeubles = [], []
    for ligne in open(POSES):
        if ligne.strip() and not ligne.startswith('#'):
            t = ligne.split()
            poses.append(tuple(map(float, t[:9])))
            immeubles += [int(i) for i in t[9].split(',') if i != '-']
    return poses, immeubles


def nettete(photo):
    """Accentue la photo et éclaircit les ombres, très denses au pied des tours."""
    v = np.asarray(photo.convert('RGB').filter(ImageFilter.UnsharpMask(2, 90, 2)), float) / 255
    lumiere = v.mean(2, keepdims=True)
    gain = np.clip((lumiere + .02) ** -.25, 1, 1.6)
    poids = np.clip((.40 - lumiere) / .30, 0, 1)
    return Image.fromarray(np.uint8(np.clip(v * (1 + poids * (gain - 1)), 0, 1) * 255))


def photo_du_toit(cadre):
    """Photo IGN d'un rectangle x0, z0, x1, z1 en mètres depuis (LON, LAT)."""
    x0, z0, x1, z1 = cadre
    mx, mz = metres_par_degre(CARTE)
    photo = services.telecharger_ortho(
        (LAT - z1 / mz, LON + x0 / mx, LAT - z0 / mz, LON + x1 / mx),
        round((x1 - x0) / M_PAR_PX), round((z1 - z0) / M_PAR_PX))
    if isinstance(photo, (bytes, bytearray)):
        photo = Image.open(io.BytesIO(photo))
    elif isinstance(photo, np.ndarray):
        photo = Image.fromarray(photo)
    return nettete(photo)


def inclinaison(est, sud):
    """Décalage de la photo, est et sud, en mètres par mètre de hauteur.

    La prise de vue est oblique et l'angle varie avec la position : loi ajustée sur
    le contour LiDAR de seize toits.
    """
    return (.0510 + .000135 * est - .000002 * sud, -.0541 + .000019 * est + .000133 * sud)


def borner_au_toit(photo, cadre, hauteur):
    """Remplace ce qui déborde du vrai toit (façade, rue) par le bord de celui-ci."""
    x0, z0, x1, z1 = cadre
    l, h = photo.size
    mx, mz = metres_par_degre(CARTE)
    dx, dz = (hauteur * k for k in inclinaison((x0 + x1) / 2, (z0 + z1) / 2))
    releve = services.telecharger_relief(
        COUCHE, (LAT - (z1 - dz) / mz, LON + (x0 - dx) / mx, LAT - (z0 - dz) / mz, LON + (x1 - dx) / mx), l, h)
    if isinstance(releve, (bytes, bytearray)):
        releve = np.frombuffer(releve, '<f4')
    toit = np.asarray(releve, float).reshape(h, l) > .6 * hauteur
    numeros, _ = label(toit)
    milieu = numeros[h // 4:3 * h // 4, l // 4:3 * l // 4]
    toit = numeros == np.bincount(milieu[milieu > 0]).argmax()
    toit = binary_erosion(binary_fill_holes(toit), iterations=round(1 / M_PAR_PX))
    v = np.asarray(photo).copy()
    # Le bord est flouté avant d'être prolongé, sinon il s'étire en rayures.
    i, j = distance_transform_edt(~toit, return_distances=False, return_indices=True)
    poids = gaussian_filter(toit.astype(float), 8) + 1e-6
    flou = np.dstack([gaussian_filter(np.where(toit, v[..., c], 0).astype(float), 8) / poids for c in range(3)])
    v[~toit] = np.clip(flou[i, j][~toit], 0, 255)
    return Image.fromarray(v)


def main():
    source, sortie = sys.argv[1], Path(sys.argv[2])
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    plan = (sommets - centre)[:, [0, 2]]
    poses, immeubles = lire_poses()

    # Chaque pièce rejoint le premier bâtiment dont le rectangle contient son milieu.
    piece = pieces(sommets, surfaces)
    batiment = np.full(len(sommets), -1)
    for p in set(piece):
        w = piece == p
        c = (plan[w].min(0) + plan[w].max(0)) / 2
        for n, (x, z, demi_x, demi_z, *_) in enumerate(poses):
            if abs(c[0] - x) <= demi_x + .5 and abs(c[1] - z) <= demi_z + .5:
                batiment[w] = n
                break
    assert set(batiment) == set(range(len(poses))), 'pièce ou bâtiment sans correspondance'

    monde = np.empty_like(sommets)
    for n, (x, z, _, _, est, sud, cap, ech_h, ech_v) in enumerate(poses):
        w = batiment == n
        a = math.radians(cap)
        l, m = ech_h * (plan[w][:, 0] - x), ech_h * (plan[w][:, 1] - z)
        y = sommets[w][:, 1] * ech_v
        monde[w] = np.c_[est + l * math.cos(a) - m * math.sin(a), y - y.min(),
                         sud + l * math.sin(a) + m * math.cos(a)]

    # Photos des toits, rangées par bandes sous les façades.
    largeur = QUART * FINESSE
    cadres = {}
    for n in range(len(poses)):
        v = monde[batiment == n]
        # Arrondi au pixel, sinon la photo est étirée par rapport au cadre.
        t = np.ceil((np.ptp(v[:, [0, 2]], 0) + 2 * MARGE) / M_PAR_PX) * M_PAR_PX
        x0, z0 = v[:, 0].min() - MARGE, v[:, 2].min() - MARGE
        cadres[n] = (x0, z0, x0 + t[0], z0 + t[1])
    hauteur = {n: monde[batiment == n][:, 1].max() for n in range(len(poses))}
    coins, x, y, bande = {}, 0, largeur + 8, 0
    for n in sorted(cadres, key=lambda n: cadres[n][1] - cadres[n][3]):
        x0, z0, x1, z1 = cadres[n]
        l, h = round((x1 - x0) / M_PAR_PX), round((z1 - z0) / M_PAR_PX)
        if x + l > largeur:
            x, y, bande = 0, y + bande + 4, 0
        coins[n] = (x, y)
        x, bande = x + l + 4, max(bande, h)
    image = Image.new('RGB', (largeur, y + bande), (120, 118, 112))
    image.paste(refaire_facades(), (0, 0))
    for n, coin in coins.items():
        photo = photo_du_toit(cadres[n])
        if n in (CHEMINEE, CHANTIER):
            grain = np.random.default_rng(1).normal(0, 5, (*photo.size[::-1], 1))
            photo = Image.fromarray(np.uint8(np.array(TOIT_UNI) + np.clip(grain, -20, 20)))
        elif n != HOTEL:
            photo = borner_au_toit(photo, cadres[n], hauteur[n])
        image.paste(photo, coin)
    image.save(sortie.with_name('seine.jpg'), quality=86)

    k, toits = debut + len(sommets) + 1, 0
    for refs in surfaces:
        while not lignes[k].startswith('refs'):
            k += 1
        q, n = monde[refs], batiment[refs[0]]
        normale = np.cross(q[1] - q[0], q[2] - q[0]) if len(refs) > 2 else np.zeros(3)
        toit = len(refs) > 2 and abs(normale[1]) > .7 * np.linalg.norm(normale) and \
            q[:, 1].min() > (5 if n == HOTEL else .8 * hauteur[n])
        toits += toit
        for j, i in enumerate(refs):
            _, u, v = lignes[k + 1 + j].split()
            if toit:
                est, haut, sud = monde[i]
                dx, dz = (haut * c for c in inclinaison(*poses[n][4:6]))
                px = coins[n][0] + (est + dx - cadres[n][0]) / M_PAR_PX
                py = coins[n][1] + (sud + dz - cadres[n][1]) / M_PAR_PX
            else:
                px, py = float(u) * 512, (1 - float(v)) * 512 - 256
                assert -1 < px < QUART + 1 and -1 < py < QUART + 1, 'texture hors du quart prévu'
                px, py = px * FINESSE, py * FINESSE
            lignes[k + 1 + j] = '%d %.6f %.6f' % (i, px / image.width, 1 - py / image.height)
        k += 1 + len(refs)
    for i, p in enumerate(monde):
        lignes[debut + i] = '%.3f %.3f %.3f' % tuple(p)
    k = next(i for i, l in enumerate(lignes) if l.startswith('texture '))
    lignes[k] = 'texture "seine.jpg"'
    sortie.write_text('\n'.join(lignes))
    print('%d toits, texture de %d x %d' % (toits, *image.size))

    mx, mz = metres_par_degre(CARTE)
    c = (monde.min(0) + monde.max(0)) / 2
    print('%.6f %.6f sol 0 1 1 0 paris/front_de_seine-ba.ac Front de Seine'
          % (LON + c[0] / mx, LAT - c[2] / mz))
    tous = emprises(CARTE)
    for i in sorted(set(immeubles)):
        print('%.6f %.6f 0 0 1 1 1 - Dégagement Front de Seine' % tuple(tous[i].mean(0)))


if __name__ == '__main__':
    main()

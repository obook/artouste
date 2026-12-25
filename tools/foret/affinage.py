#!/usr/bin/env python3
"""
Nom du fichier : affinage.py
Description : Masque de forêt à 4 m et hauteur des arbres, d'après CoSIA et le LiDAR HD.
Auteur : O. Booklage
Date : Décembre 2026
Licence : GPL v2
"""

import io
import math
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from PIL import Image
from scipy import ndimage

from foret.reglages import CONIFERE, FEUILLU, NON_BOISE, PIN
from lidar import services
from terrain import config

COUCHE_COSIA = "IGNF_COSIA_2024-2026"

# Couleurs relevées sur les images CoSIA, faute de légende.
COSIA_CONIFERE = 0
COSIA_FEUILLU = 1
COSIA_IMPERMEABLE = 2
COULEURS = np.array([
    (0x12, 0x64, 0x21), (0x4c, 0x91, 0x29), (0xa6, 0xaa, 0xb7),
    # Classes sans arbre : herbe, sol nu, cultures, broussaille, eau, bâti, vigne.
    (0x8c, 0xd7, 0x6a), (0x98, 0x77, 0x52), (0xde, 0xcf, 0x55), (0xd0, 0xa3, 0x49),
    (0xb5, 0xc3, 0x35), (0x33, 0x75, 0xa1), (0xce, 0x70, 0x79), (0xb0, 0x82, 0x90),
], dtype=np.int32)

CELLULE_M = 4.0        # maille du masque
SURECH = 2             # échantillons par maille et par axe, soit 2 m
PAR_BLOC = 1024        # mailles par requête : 2048 pixels, la limite du service
HAUTEUR_MIN_M = 3.0    # en dessous, coupe rase ou jeune plant : pas d'arbre
HAUTEUR_MAX_M = 45.0   # au-delà, ligne électrique ou point aberrant
REQUETES = 3           # requêtes simultanées


def classer(rgba):
    """Classe CoSIA la plus proche de chaque pixel, -1 là où la donnée manque."""
    rgb = rgba[..., :3].astype(np.int32)
    ecarts = np.stack([((rgb - c) ** 2).sum(axis=-1) for c in COULEURS])
    return np.where(rgba[..., 3] == 0, -1, ecarts.argmin(axis=0))


def reduire(tableau, n, operation):
    """Agrège un tableau par paquets de n x n."""
    h, w = tableau.shape
    return operation(tableau.reshape(h // n, n, w // n, n), axis=(1, 3))


def agreger(classes, mnh):
    """Renvoie l'essence (0 sans arbre), la hauteur et la présence de données par maille."""
    connu = reduire((classes >= 0) & (mnh > config.NODATA), SURECH, np.all)
    arbre = (((classes == COSIA_CONIFERE) | (classes == COSIA_FEUILLU))
             & (mnh >= HAUTEUR_MIN_M))
    # Pas d'arbre si la maille touche du bitume.
    boise = (reduire(arbre, SURECH, np.mean) >= 0.5) \
        & ~reduire(classes == COSIA_IMPERMEABLE, SURECH, np.any)
    conifere = reduire(arbre & (classes == COSIA_CONIFERE), SURECH, np.sum)
    feuillu = reduire(arbre & (classes == COSIA_FEUILLU), SURECH, np.sum)
    essence = np.where(boise, np.where(conifere > feuillu, CONIFERE, FEUILLU), 0)
    cime = reduire(np.where(arbre, np.minimum(mnh, HAUTEUR_MAX_M), 0.0), SURECH, np.max)
    return essence, np.where(boise, cime, 0.0), connu


def fusionner(base, essence, hauteur, connu):
    """Remplace le masque de base partout où il y a des données, en France."""
    # CoSIA ne reconnaît pas le pin : on prend le résineux le plus proche de la base.
    resineux = (base == PIN) | (base == CONIFERE)
    if resineux.any():
        proche = ndimage.distance_transform_edt(~resineux, return_distances=False,
                                                return_indices=True)
        essence = np.where(essence == CONIFERE, base[tuple(proche)], essence)
    # CoSIA prend souvent le pin maritime pour un feuillu : la BD Forêt tranche.
    essence = np.where((essence == FEUILLU) & (base == PIN), PIN, essence)
    mesure = connu & (base > 0)
    masque = np.where(mesure, np.where(essence > 0, essence, NON_BOISE), base)
    return masque.astype(np.uint8), np.where(mesure, hauteur, 0.0)


def _mercator(lat, lon):
    """Coordonnées EPSG:3857, le format demandé à CoSIA."""
    rayon = 6378137.0
    return (rayon * math.radians(lon),
            rayon * math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


def telecharger_cosia(bbox, largeur, hauteur):
    """Image RGBA de CoSIA. bbox = (lat_min, lon_min, lat_max, lon_max)."""
    x0, y0 = _mercator(bbox[0], bbox[1])
    x1, y1 = _mercator(bbox[2], bbox[3])
    requete = urllib.parse.urlencode({
        "SERVICE": "WMS", "VERSION": "1.3.0", "REQUEST": "GetMap",
        "LAYERS": COUCHE_COSIA, "STYLES": "", "CRS": "EPSG:3857",
        "BBOX": f"{x0},{y0},{x1},{y1}", "WIDTH": largeur, "HEIGHT": hauteur,
        "FORMAT": "image/png", "TRANSPARENT": "TRUE",
    })
    brut = services._lire_url(config.WMS_URL + "?" + requete)
    return np.asarray(Image.open(io.BytesIO(brut)).convert("RGBA"))


def affiner(base, bornes, width_m, height_m):
    """Masque à 4 m et hauteurs à 8 m (entiers, en mètres, 0 = inconnue).
       bornes = (lon_min, lon_max, lat_min, lat_max)."""
    lon_min, lon_max, lat_min, lat_max = bornes
    # Nombre pair, car les hauteurs regroupent les mailles deux par deux.
    cols = 2 * max(1, round(width_m / CELLULE_M / 2))
    rows = 2 * max(1, round(height_m / CELLULE_M / 2))
    dlon, dlat = (lon_max - lon_min) / cols, (lat_max - lat_min) / rows

    essence = np.zeros((rows, cols), np.uint8)
    hauteur = np.zeros((rows, cols), np.float32)
    connu = np.zeros((rows, cols), bool)

    def traiter(bloc):
        j0, i0 = bloc
        j1, i1 = min(j0 + PAR_BLOC, rows), min(i0 + PAR_BLOC, cols)
        bbox = (lat_max - j1 * dlat, lon_min + i0 * dlon,
                lat_max - j0 * dlat, lon_min + i1 * dlon)
        w, h = (i1 - i0) * SURECH, (j1 - j0) * SURECH
        mnh = services.telecharger_relief(services.COUCHE_MNH, bbox, w, h)
        zone = np.s_[j0:j1, i0:i1]
        essence[zone], hauteur[zone], connu[zone] = agreger(
            classer(telecharger_cosia(bbox, w, h)), mnh)

    blocs = [(j, i) for j in range(0, rows, PAR_BLOC) for i in range(0, cols, PAR_BLOC)]
    print(f"[forêt]   affinage : {cols}x{rows} mailles de {CELLULE_M:.0f} m, "
          f"{len(blocs)} blocs CoSIA + LiDAR HD")
    with ThreadPoolExecutor(REQUETES) as taches:
        list(taches.map(traiter, blocs))

    # Agrandit le masque de base à 4 m.
    lignes = np.round((np.arange(rows) + 0.5) / rows * (base.shape[0] - 1)).astype(int)
    colonnes = np.round((np.arange(cols) + 0.5) / cols * (base.shape[1] - 1)).astype(int)
    masque, hauteur = fusionner(base[np.ix_(lignes, colonnes)], essence, hauteur, connu)
    print(f"[forêt]   {connu.mean() * 100.0:.1f} % de la carte mesurés, le reste garde "
          f"la BD TOPO")

    # Une rangée et une colonne de plus, car toPixel() multiplie par (taille - 1).
    cimes = np.round(reduire(hauteur, 2, np.max)).astype(np.uint8)
    return np.pad(masque, (0, 1), "edge"), np.pad(cimes, (0, 1), "edge")


def autotest():
    """Contrôle hors ligne : classement, agrégation et fusion."""
    couleurs = np.array([[(0x12, 0x64, 0x21, 255), (0x4b, 0x90, 0x28, 255),
                          (255, 255, 255, 0)]], np.uint8)
    assert classer(couleurs).tolist() == [[COSIA_CONIFERE, COSIA_FEUILLU, -1]]

    # Six mailles : pinède, coupe rase, bord de route, feuillus, sans LiDAR, sans CoSIA.
    c, f, g = COSIA_CONIFERE, COSIA_FEUILLU, COSIA_IMPERMEABLE
    classes = np.array([[c, c, c, c, c, c, f, f, c, c, -1, -1],
                        [c, c, c, c, c, g, f, f, c, c, -1, -1]])
    mnh = np.array([[18.0, 20, 0, 1, 15, 15, 9, 9, -9999, -9999, 9, 9]] * 2)
    essence, hauteur, connu = agreger(classes, mnh)
    assert essence[0, :4].tolist() == [CONIFERE, 0, 0, FEUILLU], essence
    assert hauteur[0, :4].tolist() == [20.0, 0.0, 0.0, 9.0], hauteur
    assert connu[0].tolist() == [True] * 4 + [False] * 2

    base = np.array([[PIN, PIN, PIN, NON_BOISE, FEUILLU, 0]], np.uint8)
    assert fusionner(np.array([[PIN]], np.uint8), np.array([[FEUILLU]]), np.array([[9.0]]),
                     np.array([[True]]))[0][0, 0] == PIN
    masque, hauteur = fusionner(base, essence, hauteur, connu)
    assert masque[0].tolist() == [PIN, NON_BOISE, NON_BOISE, FEUILLU, FEUILLU, 0], masque
    assert hauteur[0, 4] == 0.0

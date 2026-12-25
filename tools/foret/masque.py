#!/usr/bin/env python3
"""
Nom du fichier : masque.py
Description : Peinture du masque de forêt, puis gomme des routes et terrains.
Auteur : O. Booklage
Date : Août 2026
Licence : GPL v2
"""

import math

import numpy as np
from PIL import Image, ImageDraw

from foret.geometrie import (anneaux_de, en_pixels, epaisseur_route,
                             lignes_de, surface)
from foret.reglages import (CHAUSSEE_MIN_M, NATURES_ROUTE, NON_BOISE, WFS_LAYER_PISTE,
                            WFS_LAYER_ROUTE, WFS_LAYER_SPORT)
from foret.service_ign import fetch_pages, filtre_natures

def peindre(cadre, entites, niveau_de_feature):
    """Rastérise des entités WFS dans une image de niveaux de gris. niveau_de_feature
       rend le niveau à peindre pour une entité, ou 0 pour l'ignorer. Les polygones
       sont posés du plus grand au plus petit : une entité nichée dans le trou d'une
       autre est donc dessinée par-dessus, ce qui rend les trous sans les traiter."""
    image = Image.new("L", (cadre[4], cadre[5]), 0)
    dessin = ImageDraw.Draw(image)
    polygones = []
    for feat in entites:
        niveau = niveau_de_feature(feat["properties"])
        if niveau == 0:
            continue
        for anneau in anneaux_de(feat.get("geometry")):
            pts = en_pixels(anneau, cadre)
            if len(pts) >= 3:
                polygones.append((surface(pts), niveau, pts))
    polygones.sort(key=lambda p: p[0], reverse=True)
    for _, niveau, pts in polygones:
        dessin.polygon(pts, fill=niveau)
    return np.asarray(image), len(polygones)


def charger_routes(bbox):
    """Chaussées goudronnées de la BD TOPO, sans les tunnels : un parc peut être dessus."""
    routes = fetch_pages(bbox, WFS_LAYER_ROUTE,
                         "nature,largeur_de_chaussee,position_par_rapport_au_sol,geometrie",
                         filtre=filtre_natures(bbox, NATURES_ROUTE))
    return [r for r in routes
            if int(r["properties"].get("position_par_rapport_au_sol") or 0) >= 0]


def gommer_chaussees(masque, routes, bornes, maille_m):
    """Repeint en non boisé toute maille du masque fin touchée par une chaussée : vu du
       ciel, le feuillage d'un arbre d'alignement couvre la rue et y plantait un tronc.
       bornes = (lon_min, lon_max, lat_min, lat_max)."""
    # Le masque fin a une rangée et une colonne de plus que ses mailles.
    rows, cols = masque.shape[0] - 1, masque.shape[1] - 1
    n = 2                                        # tracé en double, soit 2 m
    image = Image.new("L", (cols * n, rows * n), 0)
    dessin = ImageDraw.Draw(image)
    cadre = (*bornes, cols * n + 1, rows * n + 1)
    for feat in routes:
        largeur = max(float(feat["properties"].get("largeur_de_chaussee") or 0.0),
                      CHAUSSEE_MIN_M)
        for ligne in lignes_de(feat.get("geometry")):
            pts = en_pixels(ligne, cadre)
            if len(pts) >= 2:
                dessin.line(pts, fill=1, width=math.ceil(largeur * n / maille_m),
                            joint="curve")
    touche = np.asarray(image).reshape(rows, n, cols, n).max(axis=(1, 3)) > 0
    touche = np.pad(touche, (0, 1), "edge")
    return np.where(touche & (masque > 0), NON_BOISE, masque).astype(np.uint8)


def gommer(cadre, bbox, liste_routes):
    """Rastérise ce qui ne peut porter aucun arbre quoi qu'en dise la végétation :
       chaussées goudronnées, terrains de sport, pistes d'aérodrome. La BD TOPO
       cartographie les HAIES de bord de route ; large de 3 m, une haie gonfle d'un
       pixel à 10 m/px et déborde sur la chaussée, d'où des arbres sur l'A63. La
       parade est géométrique : on repasse par-dessus. Renvoie le raster de gomme
       et le compte par couche."""
    image = Image.new("L", (cadre[4], cadre[5]), 0)
    dessin = ImageDraw.Draw(image)

    routes = 0
    for feat in liste_routes:
        epaisseur = epaisseur_route(feat["properties"].get("largeur_de_chaussee"))
        for ligne in lignes_de(feat.get("geometry")):
            pts = en_pixels(ligne, cadre)
            if len(pts) >= 2:
                dessin.line(pts, fill=255, width=epaisseur, joint="curve")
                routes += 1

    surfaces = 0
    for couche in (WFS_LAYER_SPORT, WFS_LAYER_PISTE):
        for feat in fetch_pages(bbox, couche):
            for anneau in anneaux_de(feat.get("geometry")):
                pts = en_pixels(anneau, cadre)
                if len(pts) >= 3:
                    dessin.polygon(pts, fill=255)
                    surfaces += 1

    return np.asarray(image), routes, surfaces

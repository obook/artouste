#!/usr/bin/env python3
"""
fetch_blockhaus.py
Marque les blockhaus dans le buildings.bin d'une carte : le moteur les dessine alors
en béton nu, à toit plat, sans fenêtre ni lumière la nuit.

Deux sources, car aucune n'est complète : la BD TOPO de l'IGN (nature "Fort,
blockhaus, casemate") et OpenStreetMap (military=bunker ou building=bunker). Un
bâtiment est marqué quand un point relevé tombe dedans ou à moins de MARGE_M.

Seul l'octet de matériau change : bâtiments, hauteurs et emprises restent tels quels.
À relancer après tools/fetch_buildings.py, qui réécrit le fichier.

  python3 tools/fetch_blockhaus.py cote-landes
  python3 tools/fetch_blockhaus.py --test

Auteur : O. Booklage
Licence : GPL v2
"""

import json
import math
import os
import struct
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_buildings import WFS_LAYER, WFS_URL
from terrain.config import TERRAIN_ROOT
from terrain.zones import ZONES

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Même valeur que MATERIAU_BLOCKHAUS dans BuildingsMesh.cpp. Hors des codes de la
# BD TOPO, qui tiennent sur un chiffre.
MATERIAU_BLOCKHAUS = 10
MARGE_M = 6.0
M_PAR_DEG = 111320.0


def lire(url, donnees=None):
    requete = urllib.request.Request(url, data=donnees, headers={"User-Agent": "fetch_blockhaus"})
    with urllib.request.urlopen(requete, timeout=120) as reponse:
        return json.loads(reponse.read())


def milieu(geometrie):
    """Centre d'une géométrie GeoJSON, sur son premier anneau."""
    points = geometrie["coordinates"]
    while isinstance(points[0][0], list):
        points = points[0]
    points = points[:-1] or points
    return (sum(p[0] for p in points) / len(points), sum(p[1] for p in points) / len(points))


def points_ign(lon0, lon1, lat0, lat1):
    parametres = {
        "SERVICE": "WFS", "VERSION": "2.0.0", "REQUEST": "GetFeature", "TYPENAMES": WFS_LAYER,
        "SRSNAME": "EPSG:4326", "OUTPUTFORMAT": "application/json", "COUNT": "5000",
        "CQL_FILTER": f"BBOX(geometrie,{lon0},{lat0},{lon1},{lat1},'EPSG:4326') "
                      "AND nature = 'Fort, blockhaus, casemate'"}
    reponse = lire(WFS_URL + "?" + urllib.parse.urlencode(parametres))
    return [milieu(f["geometry"]) for f in reponse["features"]]


def points_osm(lon0, lon1, lat0, lat1):
    zone = f"({lat0},{lon0},{lat1},{lon1})"
    question = ("[out:json][timeout:60];("
                f'nwr["military"="bunker"]{zone};nwr["building"="bunker"]{zone};);out center;')
    reponse = lire(OVERPASS_URL, urllib.parse.urlencode({"data": question}).encode())
    return [(p["lon"], p["lat"]) for p in (e.get("center", e) for e in reponse["elements"])]


def distance(point, anneau):
    """Distance en mètres d'un point à une emprise, nulle à l'intérieur."""
    k = M_PAR_DEG * math.cos(math.radians(point[1]))
    p = [((x - point[0]) * k, (y - point[1]) * M_PAR_DEG) for x, y in anneau]
    dedans, mini = False, float("inf")
    for (ax, ay), (bx, by) in zip(p, p[1:] + p[:1]):
        if (ay > 0.0) != (by > 0.0) and ax + (bx - ax) * ay / (ay - by) > 0.0:
            dedans = not dedans
        longueur2 = (bx - ax) ** 2 + (by - ay) ** 2
        t = 0.0 if longueur2 == 0.0 else min(1.0, max(0.0, -(ax * (bx - ax) + ay * (by - ay)) / longueur2))
        mini = min(mini, math.hypot(ax + t * (bx - ax), ay + t * (by - ay)))
    return 0.0 if dedans else mini


def marquer(donnees, points):
    """Pose MATERIAU_BLOCKHAUS sur les bâtiments touchés ; rend leur nombre."""
    magie, version, nombre = struct.unpack_from("<4sII", donnees)
    if magie != b"ABLD" or version != 2:
        raise RuntimeError("buildings.bin : en-tête inattendu")
    # Tri grossier par case de 0,01 degré : 190 000 bâtiments par carte.
    cases = {}
    for p in points:
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                cases.setdefault((math.floor(p[0] * 100) + i, math.floor(p[1] * 100) + j), []).append(p)
    marques, debut = 0, 12
    for _ in range(nombre):
        sommets = struct.unpack_from("<ffBH", donnees, debut)[3]
        anneau = list(struct.iter_unpack("<ff", donnees[debut + 11:debut + 11 + 8 * sommets]))
        proches = cases.get((math.floor(anneau[0][0] * 100), math.floor(anneau[0][1] * 100)), [])
        if any(distance(p, anneau) <= MARGE_M for p in proches):
            donnees[debut + 8] = MATERIAU_BLOCKHAUS
            marques += 1
        debut += 11 + 8 * sommets
    return marques


def test():
    carre = [(-1.0, 44.0), (-0.9999, 44.0), (-0.9999, 44.0001), (-1.0, 44.0001)]
    loin = [(x + 0.001, y) for x, y in carre]
    donnees = bytearray(struct.pack("<4sII", b"ABLD", 2, 2))
    for anneau in (carre, loin):
        donnees += struct.pack("<ffBH", 3.0, -1.0, 1, 4) + b"".join(struct.pack("<ff", *p) for p in anneau)
    assert marquer(donnees, [(-0.99995, 44.00005)]) == 1
    assert donnees[12 + 8] == MATERIAU_BLOCKHAUS and donnees[12 + 43 + 8] == 1
    print("test : ok")


def main():
    if sys.argv[1:] == ["--test"]:
        return test()
    if len(sys.argv) != 2 or sys.argv[1] not in ZONES:
        sys.exit(__doc__)
    zone = sys.argv[1]
    chemin = os.path.join(TERRAIN_ROOT, zone, "buildings.bin")
    ign, osm = points_ign(*ZONES[zone]["bbox"]), points_osm(*ZONES[zone]["bbox"])
    with open(chemin, "rb") as f:
        donnees = bytearray(f.read())
    marques = marquer(donnees, ign + osm)
    with open(chemin, "wb") as f:
        f.write(donnees)
    print(f"[blockhaus] {zone} : {len(ign)} IGN, {len(osm)} OpenStreetMap, {marques} bâtiment(s) marqué(s)")


if __name__ == "__main__":
    main()

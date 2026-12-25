#!/usr/bin/env python3
"""
atlas_glb.py
Travaille sur l'atlas extérieur (image sa_313b) de la cellule 3dexport, dans
le .glb déjà converti, sans le FBX ni Blender.

    atlas_glb.py extraire  cellule.glb atlas.jpg
    atlas_glb.py positions cellule.glb prefixe [taille]
    atlas_glb.py remplacer cellule.glb atlas.jpg sortie.glb

positions écrit <prefixe>-position.npy et <prefixe>-normale.npy, comme
cuire_geometrie.py --npy : x latéral, y vers la queue, z haut, en mètres.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import json
import struct
import sys

import numpy as np

IMAGE = "sa_313b"
NOEUD = "fuselage"
TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
TAILLES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def lire_glb(chemin):
    with open(chemin, "rb") as f:
        if f.read(12)[:4] != b"glTF":
            raise SystemExit(f"{chemin} n'est pas un .glb")
        n, _ = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(n))
        n, _ = struct.unpack("<II", f.read(8))
        return gltf, f.read(n)


def numero_image(gltf):
    return next(i for i, im in enumerate(gltf["images"]) if im.get("name") == IMAGE)


def extraire(chemin, sortie):
    gltf, binaire = lire_glb(chemin)
    v = gltf["bufferViews"][gltf["images"][numero_image(gltf)]["bufferView"]]
    o = v.get("byteOffset", 0)
    with open(sortie, "wb") as f:
        f.write(binaire[o:o + v["byteLength"]])


def remplacer(chemin, image, sortie):
    gltf, binaire = lire_glb(chemin)
    with open(image, "rb") as f:
        neuve = f.read()
    cible = gltf["images"][numero_image(gltf)]["bufferView"]
    morceaux, place = [], 0
    for i, v in enumerate(gltf["bufferViews"]):
        o = v.get("byteOffset", 0)
        d = neuve if i == cible else binaire[o:o + v["byteLength"]]
        v["byteOffset"], v["byteLength"] = place, len(d)
        d += b"\0" * (-len(d) % 4)
        morceaux.append(d)
        place += len(d)
    gltf["buffers"][0]["byteLength"] = place
    texte = json.dumps(gltf, separators=(",", ":"), ensure_ascii=False).encode()
    texte += b" " * (-len(texte) % 4)
    with open(sortie, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(texte) + 8 + place))
        f.write(struct.pack("<I4s", len(texte), b"JSON") + texte)
        f.write(struct.pack("<I4s", place, b"BIN\0") + b"".join(morceaux))


def positions(chemin, prefixe, taille=4096):
    gltf, binaire = lire_glb(chemin)

    def lire(i):
        a = gltf["accessors"][i]
        v = gltf["bufferViews"][a["bufferView"]]
        c = TAILLES[a["type"]]
        o = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(binaire, TYPES[a["componentType"]], a["count"] * c, o).reshape(-1, c)

    def porte_atlas(numero):
        t = gltf["materials"][numero].get("pbrMetallicRoughness", {}).get("baseColorTexture")
        return t is not None and gltf["textures"][t["index"]]["source"] == numero_image(gltf)

    pos = np.zeros((taille, taille, 3), np.float32)
    nor = np.zeros_like(pos)
    noeud = next(n for n in gltf["nodes"] if n.get("name") == NOEUD)
    for p in gltf["meshes"][noeud["mesh"]]["primitives"]:
        if not porte_atlas(p["material"]):
            continue
        faces = lire(p["indices"]).reshape(-1, 3).astype(int)
        # glTF : y haut, z vers le nez.
        points = lire(p["attributes"]["POSITION"])[:, [0, 2, 1]] * (1, -1, 1)
        normales = lire(p["attributes"]["NORMAL"])[:, [0, 2, 1]] * (1, -1, 1)
        uv = lire(p["attributes"]["TEXCOORD_0"])[faces].astype(np.float64)
        uv -= np.floor(uv.mean(1, keepdims=True))  # des UV débordent de [0, 1]
        uv = uv * taille - 0.5
        for face, ((ax, ay), (bx, by), (cx, cy)) in zip(faces, uv):
            d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            x0, x1 = max(int(min(ax, bx, cx)) - 1, 0), min(int(max(ax, bx, cx)) + 2, taille - 1)
            y0, y1 = max(int(min(ay, by, cy)) - 1, 0), min(int(max(ay, by, cy)) + 2, taille - 1)
            if abs(d) < 1e-9 or x1 < x0 or y1 < y0:
                continue
            gy, gx = np.mgrid[y0:y1 + 1, x0:x1 + 1]
            a = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
            b = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
            marge = 0.7 / max(np.sqrt(abs(d)), 1.0)  # léger débord sur les bords
            ici = (a >= -marge) & (b >= -marge) & (1 - a - b >= -marge)
            poids = np.stack([a[ici], b[ici], 1 - a[ici] - b[ici]], 1)
            pos[gy[ici], gx[ici]] = poids @ points[face]
            n = poids @ normales[face]
            nor[gy[ici], gx[ici]] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
    np.save(prefixe + "-position.npy", pos)
    np.save(prefixe + "-normale.npy", nor)


def main():
    commande, args = (sys.argv[1] if len(sys.argv) > 1 else ""), sys.argv[2:]
    if commande == "extraire" and len(args) == 2:
        extraire(*args)
    elif commande == "remplacer" and len(args) == 3:
        remplacer(*args)
    elif commande == "positions" and len(args) in (2, 3):
        positions(args[0], args[1], int(args[2]) if len(args) == 3 else 4096)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

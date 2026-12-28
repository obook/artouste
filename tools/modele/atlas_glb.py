#!/usr/bin/env python3
"""
atlas_glb.py
Travaille sur les images de la cellule 3dexport, dans le .glb déjà converti,
sans le FBX ni Blender. Sans autre précision, l'image est l'atlas extérieur
(sa_313b).

    atlas_glb.py extraire  cellule.glb sortie.jpg [nom de l'image]
    atlas_glb.py positions cellule.glb prefixe [taille]
    atlas_glb.py remplacer cellule.glb atlas.jpg sortie.glb [nom de l'image]
    atlas_glb.py tenues    cellule.glb dossier sortie.glb
    atlas_glb.py enfoncer  cellule.glb sortie.glb

enfoncer rentre dans la planche les trois cadrans du bas. Une seule fois après
une conversion.

tenues ajoute les images de tenues_3dexport.py, sur des noeuds livree-*-pilote
et livree-*-copilote que le moteur lit au changement de livrée.

positions écrit <prefixe>-position.npy et <prefixe>-normale.npy, comme
cuire_geometrie.py --npy : x latéral, y vers la queue, z haut, en mètres.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import copy
import json
import os
import struct
import sys

import numpy as np

IMAGE = "sa_313b"
NOEUD = "fuselage"
TYPES = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
TAILLES = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
# Voltmètre, carburant et montre (repère du .glb, mètres). Ils dépassent de
# 6,8 mm : enfoncés de 5,3 mm, il reste un rebord de 1,5 mm.
ENFONCES = [(0.0733, -0.3988, 4.3305), (-0.0779, -0.3984, 4.3306), (-0.0055, -0.3722, 4.3394)]
PLANCHE_NORMALE = (-0.002, 0.318, -0.948)
ENFONCEMENT = 0.0053


def lire_glb(chemin):
    with open(chemin, "rb") as f:
        if f.read(12)[:4] != b"glTF":
            raise SystemExit(f"{chemin} n'est pas un .glb")
        n, _ = struct.unpack("<II", f.read(8))
        gltf = json.loads(f.read(n))
        n, _ = struct.unpack("<II", f.read(8))
        return gltf, f.read(n)


def numero_image(gltf, nom=IMAGE):
    return next(i for i, im in enumerate(gltf["images"]) if im.get("name") == nom)


def vues(gltf, binaire):
    return [binaire[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]] for v in gltf["bufferViews"]]


def extraire(chemin, sortie, nom=IMAGE):
    gltf, binaire = lire_glb(chemin)
    with open(sortie, "wb") as f:
        f.write(vues(gltf, binaire)[gltf["images"][numero_image(gltf, nom)]["bufferView"]])


def remplacer(chemin, image, sortie, nom=IMAGE):
    gltf, binaire = lire_glb(chemin)
    donnees = vues(gltf, binaire)
    with open(image, "rb") as f:
        donnees[gltf["images"][numero_image(gltf, nom)]["bufferView"]] = f.read()
    ecrire_glb(gltf, donnees, sortie)


def enfoncer(chemin, sortie):
    """Enfonce dans la planche les cadrans de ENFONCES, îlots séparés du maillage."""
    gltf, binaire = lire_glb(chemin)
    donnees = [bytearray(d) for d in vues(gltf, binaire)]

    def tableau(i):
        a = gltf["accessors"][i]
        n = TAILLES[a["type"]]
        return np.frombuffer(donnees[a["bufferView"]], TYPES[a["componentType"]], a["count"] * n,
                             a.get("byteOffset", 0)).reshape(-1, n)

    noeud = next(n for n in gltf["nodes"] if n.get("name") == NOEUD)
    faits = 0
    for prim in gltf["meshes"][noeud["mesh"]]["primitives"]:
        sommets = tableau(prim["attributes"]["POSITION"])
        # Les sommets d'un même point sont dédoublés aux coutures : on les réunit.
        _, points = np.unique(np.round(sommets, 5), axis=0, return_inverse=True)
        points = points.reshape(-1)
        triangles = points[tableau(prim["indices"]).reshape(-1, 3)]
        for centre in ENFONCES:
            proche = np.linalg.norm(sommets - centre, axis=1) < 0.034
            ilot = np.zeros(points.max() + 1, bool)
            face = np.abs((sommets - centre) @ PLANCHE_NORMALE) < 0.0008
            ilot[points[proche & face]] = True
            while True:
                touches = triangles[ilot[triangles].any(axis=1)]
                if ilot[touches].all():
                    break
                ilot[touches] = True
            choisis = ilot[points]
            if not choisis.any():
                continue
            if not proche[choisis].all():
                raise SystemExit(f"cadran en {centre} : îlot soudé au reste, rien n'est écrit")
            sommets[choisis] -= (ENFONCEMENT * np.array(PLANCHE_NORMALE)).astype(np.float32)
            faits += 1
    if faits != len(ENFONCES):
        raise SystemExit(f"{faits} cadrans trouvés sur {len(ENFONCES)}, rien n'est écrit")
    ecrire_glb(gltf, [bytes(d) for d in donnees], sortie)


def tenues(chemin, dossier, sortie):
    """Ajoute un noeud livree-<nom> par image du dossier, copie d'un noeud de livrée."""
    gltf, binaire = lire_glb(chemin)
    donnees = vues(gltf, binaire)
    modele = next(n for n in gltf["nodes"] if n.get("name") == "livree-gendarmerie")
    for fichier in sorted(os.listdir(dossier)):
        nom = "livree-" + os.path.splitext(fichier)[0]
        with open(os.path.join(dossier, fichier), "rb") as f:
            image = f.read()
        existante = [im for im in gltf["images"] if im.get("name") == nom]
        if existante:
            donnees[existante[0]["bufferView"]] = image
            continue
        gltf["bufferViews"].append({"buffer": 0})
        donnees.append(image)
        gltf["images"].append({"name": nom, "mimeType": "image/jpeg", "bufferView": len(donnees) - 1})
        gltf["textures"].append({"source": len(gltf["images"]) - 1})
        maille = copy.deepcopy(gltf["meshes"][modele["mesh"]])
        maille["name"] = nom
        matiere = {"name": nom, "pbrMetallicRoughness":
                   {"baseColorTexture": {"index": len(gltf["textures"]) - 1}, "metallicFactor": 0}}
        gltf["materials"].append(matiere)
        maille["primitives"][0]["material"] = len(gltf["materials"]) - 1
        gltf["meshes"].append(maille)
        gltf["nodes"].append(dict(modele, name=nom, mesh=len(gltf["meshes"]) - 1))
        gltf["scenes"][gltf.get("scene", 0)]["nodes"].append(len(gltf["nodes"]) - 1)
    ecrire_glb(gltf, donnees, sortie)


def ecrire_glb(gltf, donnees, sortie):
    morceaux, place = [], 0
    for v, d in zip(gltf["bufferViews"], donnees):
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
    if commande == "extraire" and len(args) in (2, 3):
        extraire(*args)
    elif commande == "enfoncer" and len(args) == 2:
        enfoncer(*args)
    elif commande == "tenues" and len(args) == 3:
        tenues(*args)
    elif commande == "remplacer" and len(args) in (3, 4):
        remplacer(*args)
    elif commande == "positions" and len(args) in (2, 3):
        positions(args[0], args[1], int(args[2]) if len(args) == 3 else 4096)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()

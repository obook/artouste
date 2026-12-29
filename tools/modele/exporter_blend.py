#!/usr/bin/env python3
"""
exporter_blend.py
Exporte les .blend de blender/Alouette-II vers les .ac lus par le jeu. Seuls les
objets modifiés sont réécrits : les autres gardent leur texte d'origine.

Usage (depuis la racine du dépôt) :
    blender -b --factory-startup -P tools/modele/exporter_blend.py -- [options] [noms]

    noms         fichiers à exporter, sans extension (tous par défaut)
    --verifier   montre les différences sans rien écrire
    --forcer     exporte même si le .ac est plus récent que le .blend

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import os
import subprocess
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

RACINE = Path(__file__).resolve().parents[2]
BLENDER = RACINE / "blender/Alouette-II"
MODELES = RACINE / "assets/models/Alouette-II/Models"
INSTRUMENTS = "Interior/Panel/Instruments/"

FICHIERS = {
    "alouette": "alouette.ac",
    "tailguard": "tailguard.ac",
    "interior": "Interior/interior.ac",
    "pilot": "Pilot/general_pilot.ac",
    "mainrotor": "Externals/MainRotor/mainrotor.ac",
    "mainrotor-blade": "Externals/MainRotor/blade.ac",
    "tailrotor": "Externals/TailRotor/tailrotor.ac",
    "tailrotor-blade": "Externals/TailRotor/blade.ac",
    "commande-cyclique": INSTRUMENTS + "yokes/yoke.ac",
    "commande-collectif": INSTRUMENTS + "collective/collective.ac",
    "commande-palonnier": INSTRUMENTS + "pedals/pedals.ac",
    "instrument-alt": INSTRUMENTS + "alt/alt.ac",
    "instrument-asi": INSTRUMENTS + "asi/asi.ac",
    "instrument-vsi": INSTRUMENTS + "vsi/vsi.ac",
}
# Pièces refaites par leur script : un export serait perdu à son prochain lancement.
FABRIQUES = {
    "feux": "feux.py",
    "antenne": "antenne.py",
    "sieges": "sieges_se3130.py",
    "planche": "planche_se3130.py",
}

# Passage du repère de Blender (z en haut) à celui du .ac (y en haut).
VERS_AC = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
# Écarts en dessous desquels rien n'a bougé : Blender arrondit en simple précision.
TOLERANCE_M = 5e-6
TOLERANCE_UV = 2e-6
LISSE = 0x10


class Objet:
    """Un objet : position, sommets (Vector) et faces (drapeau, matériau, coins)."""

    def __init__(self, nom):
        self.nom = nom
        self.position = Vector((0, 0, 0))
        self.sommets = []
        self.faces = []
        self.texture = False
        # Lignes du .ac d'origine, reprises telles quelles si rien n'a changé.
        self.lignes = []
        self.entete = []
        self.texte_sommets = []
        self.texte_faces = []


def lire_objet(lignes):
    """Lit un bloc OBJECT poly du .ac."""
    objet = Objet("")
    objet.lignes = lignes
    i = 0
    while i < len(lignes):
        mots = lignes[i].split()
        cle = mots[0] if mots else ""
        if cle == "numvert":
            objet.entete = lignes[:i]
            fin = i + 1 + int(mots[1])
            objet.texte_sommets = lignes[i + 1:fin]
            for ligne in objet.texte_sommets:
                objet.sommets.append(Vector([float(v) for v in ligne.split()[:3]]))
            i = fin
            continue
        if cle == "SURF":
            # SURF, mat, refs, puis un coin par ligne.
            fin = i + 3 + int(lignes[i + 2].split()[1])
            coins = []
            for ligne in lignes[i + 3:fin]:
                sommet, u, v = ligne.split()[:3]
                coins.append((int(sommet), float(u), float(v)))
            materiau = int(lignes[i + 1].split()[1])
            objet.faces.append((int(mots[1], 16) & LISSE, materiau, coins))
            objet.texte_faces.append(lignes[i:fin])
            i = fin
            continue
        if cle == "name":
            objet.nom = lignes[i].split('"')[1]
        elif cle == "texture":
            objet.texture = True
        elif cle == "loc":
            objet.position = Vector([float(v) for v in mots[1:4]])
        elif cle == "rot" or (cle == "kids" and mots[1] != "0"):
            sys.exit(f"{objet.nom} : rotation ou groupe dans le .ac, non pris en charge")
        # La ligne qui suit "data" est du texte libre.
        i += 2 if cle == "data" else 1
    return objet


def lire_ac(lignes):
    """Sépare le .ac en en-tête, matériaux et objets."""
    debuts = [i for i, ligne in enumerate(lignes) if ligne.startswith("OBJECT poly")]
    entete = lignes[:debuts[0]]
    materiaux = [ligne.split('"')[1] for ligne in entete if ligne.startswith("MATERIAL")]
    bornes = debuts + [len(lignes)]
    objets = [lire_objet(lignes[a:b]) for a, b in zip(bornes, bornes[1:])]
    return entete, materiaux, objets


def lire_blender(source, materiaux):
    """Lit un maillage de la scène, modificateurs appliqués, dans le repère du .ac."""
    objet = Objet(source.name)
    evalue = source.evaluated_get(bpy.context.evaluated_depsgraph_get())
    maillage = evalue.to_mesh()
    # L'origine de l'objet va dans "loc", sa rotation et son échelle dans les sommets.
    pose = VERS_AC @ source.matrix_world
    objet.position = pose.to_translation()
    orientation = pose.to_3x3()
    objet.sommets = [orientation @ sommet.co for sommet in maillage.vertices]

    indices = []
    for case in source.material_slots:
        nom = case.material.name if case.material else ""
        # Matériau inconnu du .ac : le premier. Le moteur n'en lit que la texture.
        indices.append(materiaux.index(nom) if nom in materiaux else 0)
    uv = maillage.uv_layers.active.data if maillage.uv_layers.active else None
    for face in maillage.polygons:
        coins = []
        for boucle in face.loop_indices:
            u, v = uv[boucle].uv if uv else (0.0, 0.0)
            coins.append((maillage.loops[boucle].vertex_index, u, v))
        if orientation.determinant() < 0:
            coins.reverse()  # objet en miroir : la face se retournerait
        materiau = indices[face.material_index] if indices else 0
        objet.faces.append((LISSE if face.use_smooth else 0, materiau, coins))
    evalue.to_mesh_clear()
    return objet


def meme_face(face, face_ac, texture):
    """Compare deux faces, coin par coin. Sans texture, les UV ne comptent pas."""
    if face[:2] != face_ac[:2] or len(face[2]) != len(face_ac[2]):
        return False
    for (i, u, v), (j, s, t) in zip(face[2], face_ac[2]):
        if i != j or (texture and max(abs(u - s), abs(v - t)) > TOLERANCE_UV):
            return False
    return True


def identiques(objet, objet_ac):
    """Vrai si l'objet a la géométrie de celui du .ac, à l'arrondi près."""
    if len(objet.sommets) != len(objet_ac.sommets) or len(objet.faces) != len(objet_ac.faces):
        return False
    for p, q in zip(objet.sommets, objet_ac.sommets):
        if ((objet.position + p) - (objet_ac.position + q)).length > TOLERANCE_M:
            return False
    return all(meme_face(a, b, objet_ac.texture) for a, b in zip(objet.faces, objet_ac.faces))


def entete_nouveau(source, dossier):
    """En-tête d'un objet absent du .ac d'origine : son nom et sa texture."""
    for case in source.material_slots:
        noeuds = case.material.node_tree.nodes if case.material and case.material.use_nodes else []
        for noeud in noeuds:
            if noeud.type == "TEX_IMAGE" and noeud.image and noeud.image.filepath:
                image = Path(bpy.path.abspath(noeud.image.filepath)).resolve()
                texture = Path(os.path.relpath(image, dossier)).as_posix()
                return ["OBJECT poly", f'name "{source.name}"', f'texture "{texture}"']
    sys.exit(f"{source.name} : nouvel objet sans texture, le jeu ne saurait pas le peindre")


def ecrire_objet(objet, ancien, entete):
    """Bloc de texte d'un objet, en gardant les lignes d'origine encore justes."""
    lignes = [ligne for ligne in entete if not ligne.startswith("loc ")]
    if objet.position.length > 0:
        lignes.insert(2, "loc %.6f %.6f %.6f" % tuple(objet.position))
    lignes.append(f"numvert {len(objet.sommets)}")
    for i, p in enumerate(objet.sommets):
        garder = ancien and i < len(ancien.sommets)
        if garder and (p - ancien.sommets[i]).length < TOLERANCE_M:
            lignes.append(ancien.texte_sommets[i])
        else:
            lignes.append("%.6f %.6f %.6f" % tuple(p))
    lignes.append(f"numsurf {len(objet.faces)}")
    for i, face in enumerate(objet.faces):
        garder = ancien and i < len(ancien.faces)
        if garder and meme_face(face, ancien.faces[i], ancien.texture):
            lignes += ancien.texte_faces[i]
            continue
        lignes += [f"SURF 0x{face[0]:02x}", f"mat {face[1]}", f"refs {len(face[2])}"]
        lignes += ["%d %.6f %.6f" % coin for coin in face[2]]
    return lignes + ["kids 0"]


def date(chemin):
    """Date du dernier commit, ou du fichier s'il n'est pas commité tel quel."""
    def git(*arguments):
        resultat = subprocess.run(["git", "-C", str(RACINE), *arguments, "--", str(chemin)],
                                  capture_output=True, text=True, check=False)
        return resultat.stdout.strip()

    commit = git("log", "-1", "--format=%ct")
    if commit and not git("status", "--porcelain"):
        return int(commit)
    return chemin.stat().st_mtime


def exporter(nom, verifier, forcer):
    """Exporte un .blend. Rend faux si l'export est refusé."""
    blend, cible = BLENDER / f"{nom}.blend", MODELES / FICHIERS[nom]
    try:
        bpy.ops.wm.open_mainfile(filepath=str(blend))
    except RuntimeError as erreur:
        print(f"{nom} : illisible, enregistré par un Blender plus récent ? ({erreur})")
        return False

    origine = cible.read_text(encoding="utf-8")
    entete, materiaux, anciens = lire_ac(origine.rstrip("\n").split("\n"))
    anciens = {objet.nom: objet for objet in anciens}
    sources = {o.name: o for o in bpy.context.scene.objects if o.type == "MESH"}
    if not sources:
        print(f"{nom} : aucun objet dans la scène, export refusé")
        return False

    # Ordre du .ac d'abord, puis les objets ajoutés.
    ordre = [n for n in anciens if n in sources] + [n for n in sources if n not in anciens]
    blocs, voulus, changements = [], [], []
    for nom_objet in ordre:
        objet, ancien = lire_blender(sources[nom_objet], materiaux), anciens.get(nom_objet)
        voulus.append(objet)
        if ancien and identiques(objet, ancien):
            blocs += ancien.lignes
            continue
        changements.append(("modifié  " if ancien else "ajouté   ") + nom_objet)
        debut = ancien.entete if ancien else entete_nouveau(sources[nom_objet], cible.parent)
        blocs += ecrire_objet(objet, ancien, debut)
    changements += ["supprimé " + n for n in anciens if n not in sources]

    if not changements:
        print(f"{nom} : à jour")
        return True
    print(f"{nom} : {len(changements)} objet(s) différent(s) de {FICHIERS[nom]}")
    for changement in changements:
        print("   ", changement)
    if date(cible) > date(blend) and not forcer:
        print("    REFUSÉ : le .ac est plus récent que le .blend, l'export effacerait ce qu'il a "
              "de nouveau. Réimporter le .ac, ou relancer avec --forcer.")
        return False
    if verifier:
        return True

    entete = [f"kids {len(ordre)}" if ligne.startswith("kids ") else ligne for ligne in entete]
    # Relecture avant d'écrire : le texte doit redonner la géométrie de Blender.
    relus = lire_ac(entete + blocs)[2]
    assert len(relus) == len(voulus) and all(map(identiques, voulus, relus)), nom
    cible.write_text("\n".join(entete + blocs) + "\n", encoding="utf-8")
    print("    écrit")
    return True


def main():
    arguments = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    options = {a for a in arguments if a.startswith("--")}
    noms = [a.removesuffix(".blend") for a in arguments if not a.startswith("--")]
    if options - {"--verifier", "--forcer"}:
        sys.exit(__doc__)
    for nom in noms:
        if nom in FABRIQUES:
            sys.exit(f"{nom} : pièce fabriquée par tools/modele/{FABRIQUES[nom]}, à modifier là")
        if nom not in FICHIERS:
            sys.exit(f"{nom} : inconnu. Noms possibles : {', '.join(FICHIERS)}")

    resultats = [exporter(nom, "--verifier" in options, "--forcer" in options)
                 for nom in noms or FICHIERS]
    sys.exit(0 if all(resultats) else 1)


if __name__ == "__main__":
    main()

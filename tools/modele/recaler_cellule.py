#!/usr/bin/env python3
"""
recaler_cellule.py
Corrige les proportions du modèle libre, trop large et trop bas : patins de
2,08 m (fiche EASA R.124), cabine, poutre et stabilisateur.
Retire aussi l'ancienne turbine, remplacée par turbine.py.
Les livrées restent valables.

Repère du .ac : x vers la queue, y vers le haut, z latéral.

Usage, sur les fichiers d'origine (voir docs/ASSETS.md) :
    python3 tools/modele/recaler_cellule.py orig assets/models/Alouette-II/Models

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np

import pieces_moteur
from cadres import NOIR, aplatir_cadres, groupes, noircir_interieur
from nez import trappes

FICHIERS = {"alouette.ac": "alouette.ac", "tailguard.ac": "tailguard.ac",
            "interior.ac": "Interior/interior.ac"}

# Échelle en largeur selon x, corrigée selon la hauteur dans la cabine.
ECHELLE_X = ([-4.87, -4.6, -4.4, -4.2, -4.0, -3.6, -3.0, -2.7, -2.5, -1.5, -0.53, 0.8, 4.0],
             [0.90, 0.93, 0.875, 0.855, 0.85, 0.825, 0.81, 0.84, 0.86, 0.86, 0.79, 0.77, 0.78])
ECHELLE_Y = ([-1.05, -0.9, -0.75, -0.3, -0.15, 0.0, 0.15, 0.3],
             [0.88, 0.97, 1.0, 1.0, 1.03, 1.06, 1.075, 1.10])
# De combien montent le haut et le bas de la cellule, selon x (m).
MONTEE_HAUT = ([-4.9, -3.3, -2.6, -1.5, -0.53, 3.9], [0.08, 0.08, 0.08, 0.07, 0.09, 0.14])
MONTEE_BAS = ([-2.9, -2.5, -1.5, -0.53, 3.9], [0.0, 0.03, 0.04, 0.10, 0.14])
# Le plancher de la cabine ne monte pas : hauteur où la montée commence.
SEUIL = ([-2.9, -2.5], [-0.85, -1.10])
# Décalage en longueur du nez et de la poutre (m).
GLISSEMENT = ([-4.87, -4.2, -0.53, 0.8, 2.8, 3.9], [-0.04, 0.0, 0.0, -0.04, -0.04, 0.0])

PATIN_VOIE = 0.992          # axe d'un patin, pour 2,08 m hors tout
FINESSE_ARBRE = 0.45        # arbre de queue, trop gros dans l'original
FINESSE_TUBES = 0.65        # treillis
GROSSEUR_MAT = 1.4          # tubes qui tiennent le mât, trop fins dans l'original
SOMBRE_CABINE = "0.009766 0.980469"     # point gris sombre d'interior.png
TUBES_MAT = ("structure.001", "structure.002", "structure.003", "structure.004")

# Carter arrière : part coupée à l'avant (12 cm), sommets avant et leur suivant.
CARTER_COUPE = 0.126
CARTER_BORDS = {3: 7, 4: 0, 11: 15, 12: 8, 1: 2, 6: 5, 9: 10, 14: 13, 16: 19, 18: 17}


def montee(x, y):
    bas, seuil = np.interp(x, *MONTEE_BAS), np.interp(x, *SEUIL)
    t = np.clip((y - seuil) / -seuil, 0.0, 1.0)
    return bas + t * (np.interp(x, *MONTEE_HAUT) - bas)


def deformer(p, lateral=True):
    x, y, z = p.T
    cabine = np.clip((-2.7 - x) / 0.3, 0.0, 1.0)
    echelle = np.interp(x, *ECHELLE_X) * (1.0 + cabine * (np.interp(y, *ECHELLE_Y) - 1.0))
    # Le menton garde sa place : seul le haut du nez avance.
    glisse = np.interp(x, *GLISSEMENT) * np.where(x < -4.0, np.clip((y + 0.85) / 0.35, 0, 1), 1)
    return np.stack([x + glisse, y + montee(x, y), z * echelle if lateral else z], 1)


def affiner_tubes(p, facteur):
    """Resserre chaque anneau de tube autour de son centre."""
    ecart = np.linalg.norm(p[:, None] - p[None], axis=2)
    lab = groupes(len(p), np.argwhere(ecart < 0.02))
    q = p.copy()
    for l in np.unique(lab):
        a = lab == l
        if a.sum() > 5 and np.ptp(p[a], 0).max() < 0.09:
            c = p[a].mean(0)
            q[a] = c + facteur * (p[a] - c)
    return q


def patins(p):
    q = p.copy()
    x, z = p[:, 0], np.abs(p[:, 2])
    # Les tubes gardent leur diamètre, seules les traverses raccourcissent.
    q[:, 2] = np.sign(p[:, 2]) * np.where(z > 1.15, z - 1.217 + PATIN_VOIE,
                                          np.interp(z, [0.0, 0.55, 1.15], [0.0, 0.55, 0.925]))
    # Fin du plat et pointe avant d'après le plan trois vues.
    q[:, 0] = np.where(x < -3.4, np.interp(x, [-4.71, -4.405, -3.4], [-4.72, -4.19, -3.4]), x)
    return q


def arbre_de_queue(p, faces):
    """Sommets de l'arbre du rotor de queue, seule pièce gardée."""
    aretes = np.concatenate([np.stack([f, np.roll(f, 1)], 1) for f in faces])
    # Certains sommets sont en double : on les regroupe par position.
    _, inv = np.unique(p.round(4), axis=0, return_inverse=True)
    lab = groupes(inv.max() + 1, inv.reshape(-1)[aretes])[inv.reshape(-1)]
    garde = np.zeros(len(p), bool)
    for l in np.unique(lab):
        garde |= (lab == l) & (np.ptp(p[lab == l][:, 0]) > 3.0)
    assert garde.any(), "arbre du rotor de queue introuvable"
    return garde


def arceau(p):
    q = p.copy()
    q[:, 0] = np.interp(p[:, 0], [2.779, 4.875], [2.779, 4.767])
    q[:, 1] = np.interp(p[:, 1], [-0.939, 0.099], [-0.801, 0.220])
    return q


def reservoir(p):
    """Allongé jusqu'au carter arrière, comme sur les photos."""
    q = deformer(p, lateral=False)
    q[:, 0] = np.interp(p[:, 0], [-2.53, -1.686], [-2.55, -1.52])
    q[:, 2] = p[:, 2] * (0.42 / 0.392)
    return q


def reculer_carter(p):
    """Coupe l'avant du carter arrière : il commence derrière le cadre."""
    q = p.copy()
    for avant, arriere in CARTER_BORDS.items():
        q[avant] += CARTER_COUPE * (p[arriere] - p[avant])
    return q


def replacer_uv(avant, apres, uv):
    """UV de sommets déplacés dans le plan de leur face : le décor ne bouge pas."""
    a, b, c = avant[:3]
    base = np.stack([b - a, c - a], 1)
    st = np.linalg.lstsq(base, (apres - a).T, rcond=None)[0].T
    return uv[0] + st @ np.stack([uv[1] - uv[0], uv[2] - uv[0]])


def stabilisateur(p):
    z = np.abs(p[:, 2])
    return np.stack([p[:, 0] - 0.18, p[:, 1] + 0.20,
                     np.sign(p[:, 2]) * np.interp(z, [0.0, 0.17, 0.86], [0.0, 0.13, 0.86])], 1)


def recaler(nom, p):
    nom = nom.lower()
    if nom.startswith(("flotteurs", "roue", "barres")):  # jamais dessinés
        return p
    if nom == "patins":
        return patins(p)
    if nom == "moteur":
        return deformer(affiner_tubes(p, FINESSE_ARBRE), lateral=False)
    if nom == "structure.070":
        return arceau(p)
    if nom in ("ailerons", "structure"):
        return stabilisateur(p)
    if nom == "structure.006":                         # déjà à la bonne largeur
        return deformer(p, lateral=False)
    if nom == "reservoir":
        return reservoir(p)
    if nom in ("supports", "lamper"):
        # Ancien feu du toit, trop petit : caché dans le cône de feux.py.
        p = np.where(((p[:, 0] > -3.5) & (p[:, 1] > 0.4))[:, None], p + (-0.675, 0.0, 0.0), p)
    if nom.startswith("structure"):
        p = affiner_tubes(p, GROSSEUR_MAT if nom in TUBES_MAT else FINESSE_TUBES)
    q = deformer(p)
    if nom in TUBES_MAT:
        # Le haut va aux pattes de la couronne (turbine.py), de chaque côté.
        haut = np.clip((q[:, 1:2] - 0.10) / 0.41, 0.0, 1.0)
        q += haut * np.array([-0.095, 0.035, 0.155 * np.sign(q[:, 2].mean())])
    if nom == "interieur":
        # Le bord arrière du plancher traversait la coque.
        q[:, 2] *= np.where((q[:, 0] > -3.1) & (q[:, 1] < -0.8), 0.92, 1.0)
    return q


def traiter(source, cible):
    lignes = source.read_text().split("\n")
    nom, loc, debut, n, faces, refs = "", np.zeros(3), 0, 0, [], []
    extremes = {}
    i = 0
    while i < len(lignes):
        t = lignes[i].split()
        cle = t[0] if t else ""
        if cle == "OBJECT":
            nom, loc, n, faces, refs = "", np.zeros(3), 0, [], []
        elif cle == "name":
            nom = t[1].strip('"')
        elif cle == "loc":
            loc = np.array([float(v) for v in t[1:4]])
        elif cle == "rot":
            sys.exit(f"{source} : rotation d'objet non prévue ({nom})")
        elif cle == "numvert":
            n, debut = int(t[1]), i + 1
            i += n
        elif cle == "refs":
            m = int(t[1])
            faces.append(np.array([int(l.split()[0]) for l in lignes[i + 1:i + 1 + m]]))
            refs.append(i + 1)
            i += m
        elif cle == "kids" and n:
            p = np.array([[float(v) for v in l.split()[:3]] for l in lignes[debut:debut + n]]) + loc
            if nom == "patins" and np.abs(p[:, 2]).max() < 1.1:
                sys.exit(f"{source} : cellule déjà recalée, partir de l'original")
            if nom == "moteur":
                garde = arbre_de_queue(p, faces)
                numero = np.cumsum(garde) - 1
                blocs = []
                for f, k in zip(faces, refs):
                    if garde[f].all():
                        blocs += lignes[k - 3:k]
                        blocs += [f"{numero[s]} {lignes[k + j].split(None, 1)[1]}" for j, s in enumerate(f)]
                p, n = p[garde], int(garde.sum())
                nombre = sum(l.startswith("SURF") for l in blocs)
                corps = [f"numvert {n}", *[""] * n, f"numsurf {nombre}", *blocs]
                lignes[debut - 1:i] = corps
                i = debut - 1 + len(corps)
            q = recaler(nom, p)
            if nom == "cache":
                entier, q = q, reculer_carter(q)
                for f, k in zip(faces, refs):
                    uv = np.array([[float(v) for v in l.split()[1:]] for l in lignes[k:k + len(f)]])
                    for s, (u, v) in enumerate(replacer_uv(entier[f], q[f], uv)):
                        lignes[k + s] = f"{f[s]} {u:.6f} {v:.6f}"
            if nom == "interieur":                     # fond de cabine, trop clair
                for f, k in zip(faces, refs):
                    if float(lignes[k].split()[1]) > 0.4:
                        for j, s in enumerate(f):
                            lignes[k + j] = f"{s} {SOMBRE_CABINE}"
            if nom in TUBES_MAT:                       # couleur de la livrée
                for f, k in zip(faces, refs):
                    for j, s in enumerate(f):
                        u, v = pieces_moteur.CLAIR[min(j, 3)]
                        lignes[k + j] = f"{s} {u} {v}"
            assert np.isfinite(q).all() and q.shape == p.shape
            extremes[nom] = (q.min(0), q.max(0))
            for k, v in enumerate(q - loc):
                lignes[debut + k] = f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}"
        i += 1
    if "moteur" in extremes:
        joints = pieces_moteur.objet("joints", aplatir_cadres(lignes), [NOIR] * 4)
        noircir_interieur(lignes)
        nez = pieces_moteur.objet("trappes", trappes(lignes), pieces_moteur.CLAIR)
        pieces = [*pieces_moteur.objets(), joints, nez]
        racine = next(k for k, l in enumerate(lignes) if l.startswith("kids"))
        lignes[racine] = f"kids {int(lignes[racine].split()[1]) + len(pieces)}"
        while not lignes[-1]:
            lignes.pop()
        lignes += [l for piece in pieces for l in piece] + [""]
    cible.write_text("\n".join(lignes))
    return extremes


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, cible = Path(sys.argv[1]), Path(sys.argv[2])
    for nom, chemin in FICHIERS.items():
        ext = traiter(source / nom, cible / chemin)
        if "patins" in ext:
            largeur = ext["patins"][1][2] - ext["patins"][0][2]
            assert abs(largeur - 2.08) < 0.01, largeur
            print(f"patins : {largeur:.2f} m hors tout")
        print(chemin, "recalé")
    # Positions à recopier dans le moteur.
    for quoi, p in (("feu de navigation", (-4.24, -1.031, 0.77)),
                    ("feu de poutre", (0.10, -0.727, 0)), ("montant du compas", (-4.32, 0.122, 0))):
        print(f"{quoi} :", deformer(np.array([p], float))[0].round(3))


if __name__ == "__main__":
    main()

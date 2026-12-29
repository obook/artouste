#!/usr/bin/env python3
"""
ouies.py
Construit les deux ouïes d'aération des portes du modèle libre : un cadre en U
vissé, une coque transparente ouverte vers l'avant et un disque tournant percé
de trois secteurs. Écrit ouies.ac et ouies.png. Cotes estimées sur des photos.

Usage (depuis la racine du dépôt) :
    python3 tools/modele/ouies.py assets/models/Alouette-II/Models

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from peau import Peau
from pieces_moteur import anneaux, objet

# Centre du volet (x, y), repère du .ac : 24 cm derrière le montant avant de la
# porte, 15 cm au-dessus de la barre.
CENTRE = (-3.90, 0.011)
RAYON_CADRE = 0.065     # bord extérieur
LARGEUR_CADRE = 0.012
EPAISSEUR_CADRE = 0.003
AVANCEE = 0.055         # longueur droite du U, du centre vers l'avant
RAYON_COQUE = RAYON_CADRE - LARGEUR_CADRE
HAUTEUR_COQUE = 0.030
RAYON_VOLET = 0.047
FENTE = (0.012, 0.041)  # rayons intérieur et extérieur des trois ouvertures
DEMI_BRAS = 0.0045
LISERE = 0.0008
RAYON_VIS = 0.0035
# Vis du cadre : position le long du U, de 0 à 1.
VIS = (0.04, 0.22, 0.40, 0.60, 0.78, 0.96)

# Texture : cadre, vis, plexiglas.
COULEURS = ((44, 46, 40), (150, 150, 145), (190, 205, 210))
TAILLE = 32


class Vitre(Peau):
    """Vitre d'une porte."""

    def __init__(self, texte, nom, cote):
        super().__init__(texte, nom, cote)
        self.normale = self.trouver(*CENTRE)[1]

    def poser(self, avant, haut, dehors):
        """Point repéré depuis le centre de l'ouïe."""
        return self.trouver(CENTRE[0] - avant, CENTRE[1] + haut)[0] + dehors * self.normale


def tracer_u(rayon, pas=24):
    """Ligne en U ouverte vers l'avant, de haut en bas."""
    angles = np.linspace(np.pi / 2, 3 * np.pi / 2, pas)
    arc = [(rayon * np.cos(a), rayon * np.sin(a)) for a in angles]
    return [(AVANCEE, rayon), *arc, (AVANCEE, -rayon)]


def cadre(vitre):
    points = []
    for (a, b), (c, d) in zip(tracer_u(RAYON_CADRE), tracer_u(RAYON_COQUE)):
        points += [vitre.poser(a, b, -0.001), vitre.poser(a, b, EPAISSEUR_CADRE),
                   vitre.poser(c, d, EPAISSEUR_CADRE), vitre.poser(c, d, -0.001)]
    fin = len(points) - 4
    faces = [(i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k)
             for i in range(0, fin, 4) for k in range(4)]
    return np.array(points), faces + [(3, 2, 1, 0), (fin, fin + 1, fin + 2, fin + 3)]


def vis(vitre):
    ligne = np.array(tracer_u(RAYON_CADRE - LARGEUR_CADRE / 2))
    longueur = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(ligne, axis=0), axis=1))])
    morceaux = []
    for part in VIS:
        a, b = (np.interp(part * longueur[-1], longueur, ligne[:, k]) for k in (0, 1))
        morceaux.append(anneaux([vitre.poser(a, b, EPAISSEUR_CADRE + h) for h in (0, 0.0015)],
                                (RAYON_VIS, RAYON_VIS * 0.7), cotes=8, bouts=True))
    return morceaux


def coque(vitre, rangs=8):
    """Coque bombée : une bande par rang, du cadre jusqu'à l'arête du dessus."""
    points = []
    for angle in np.linspace(0, np.pi / 2, rangs):
        hauteur = EPAISSEUR_CADRE + HAUTEUR_COQUE * np.sin(angle)
        ligne = tracer_u(RAYON_COQUE * np.cos(angle))
        points += [vitre.poser(a, b, hauteur) for a, b in ligne]
    n = len(points) // rangs
    faces = [(i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k)
             for i in range(rangs - 1) for k in range(n - 1)]
    return np.array(points), faces


def volet(vitre, dehors, pas=8):
    """Une face du disque, percée de trois secteurs."""
    points, faces = [], []

    def bande(rayons, angles):
        """Bande entre deux angles, donnés pour chaque rayon."""
        base = len(points)
        for rayon, ligne in zip(rayons, angles):
            points.extend(vitre.poser(rayon * np.cos(a), rayon * np.sin(a), dehors) for a in ligne)
        n = len(angles[0])
        faces.extend((base + i * n + k, base + i * n + k + 1,
                      base + (i + 1) * n + k + 1, base + (i + 1) * n + k)
                     for i in range(len(rayons) - 1) for k in range(n - 1))

    rayon_moyeu, rayon_fente = FENTE
    for secteur in range(3):
        milieu = secteur * 2 * np.pi / 3
        # Demi-angle ouvert : les bras gardent la même largeur sur toute leur longueur.
        rayons = np.linspace(rayon_moyeu, rayon_fente, 6)
        demi = np.pi / 6 - np.arcsin(DEMI_BRAS / rayons)
        pleins = [np.linspace(milieu + d, milieu + 2 * np.pi / 3 - d, 2 * pas) for d in demi]
        bande(rayons, pleins)
        for bords, d, plein in (((0.0, rayon_moyeu), demi[0], pleins[0]),
                                ((rayon_fente, RAYON_VOLET), demi[-1], pleins[-1])):
            tour = np.concatenate([np.linspace(milieu - d, milieu + d, pas), plein[1:]])
            bande(bords, [tour, tour])
    return np.array(points), faces


def liseres(vitre, pas=10):
    """Trait fin sur la tranche du disque et des ouvertures, seule partie bien visible."""
    tour = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    contours = [[(RAYON_VOLET, a) for a in tour]]
    for secteur in range(3):
        milieu = secteur * 2 * np.pi / 3
        interieur, exterieur = (np.pi / 6 - np.arcsin(DEMI_BRAS / r) for r in FENTE)
        contours.append([(FENTE[0], milieu + a) for a in np.linspace(interieur, -interieur, 4)]
                        + [(FENTE[1], milieu + a) for a in np.linspace(-exterieur, exterieur, pas)])
    morceaux = []
    for contour in contours:
        bord = np.array([(r * np.cos(a), r * np.sin(a)) for r, a in contour])
        ecart = bord - bord.mean(axis=0)
        dedans = bord - LISERE * ecart / np.linalg.norm(ecart, axis=1, keepdims=True)
        n = len(bord)
        points = [vitre.poser(a, b, 0.0035) for a, b in np.concatenate([bord, dedans])]
        morceaux.append((np.array(points), [(k, (k + 1) % n, n + (k + 1) % n, n + k)
                                            for k in range(n)]))
    return morceaux


def moyeu(vitre):
    return anneaux([vitre.poser(0, 0, h) for h in (-0.004, 0.006)], 0.005, cotes=12, bouts=True)


def couleur(rang):
    """Coordonnées de texture au milieu d'une couleur."""
    u = (rang + 0.5) / len(COULEURS)
    return [(u - 0.05, 0.4), (u + 0.05, 0.4), (u + 0.05, 0.6), (u - 0.05, 0.6)]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    texte = (dossier / "alouette.ac").read_text()
    vitres = [Vitre(texte, "vitreporteD", -1), Vitre(texte, "vitreporteG", 1)]

    cadres, metal, verres = [], [], []
    for vitre in vitres:
        cadres.append(cadre(vitre))
        metal += [*vis(vitre), moyeu(vitre), *liseres(vitre)]
        verres += [coque(vitre), volet(vitre, 0.001), volet(vitre, 0.003)]
    lignes = ["AC3Db", 'MATERIAL "ouies" rgb 1 1 1  amb 0.5 0.5 0.5  emis 0 0 0  '
              'spec 0.5 0.5 0.5  shi 64 trans 0', "OBJECT world", "kids 3",
              *objet("cadres", cadres, couleur(0), "ouies.png"),
              *objet("vis", metal, couleur(1), "ouies.png"),
              *objet("vitres", verres, couleur(2), "ouies.png"), ""]
    (dossier / "ouies.ac").write_text("\n".join(lignes))

    image = Image.new("RGB", (TAILLE * len(COULEURS), TAILLE))
    for i, teinte in enumerate(COULEURS):
        image.paste(teinte, (i * TAILLE, 0, (i + 1) * TAILLE, TAILLE))
    image.save(dossier / "ouies.png")


if __name__ == "__main__":
    main()

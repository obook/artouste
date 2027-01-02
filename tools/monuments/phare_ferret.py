#!/usr/bin/env python3
"""
phare_ferret.py
Fabrique le phare du Cap Ferret et les feux des ports d'Arcachon et de La Vigne.

  phare         tour blanche tronconique de 1947, haut rouge à 12 pans, galerie,
                lanterne rouge, dôme bronze, porche de pierre au nord. 51,5 m du
                sol au sommet, diamètres et hauteur pris au LiDAR HD, le reste
                sur photos.
  balise-verte, poteaux de 3 m (OpenStreetMap, d'après les avis aux navigateurs).
  balise-rouge  Aucune photo : leur forme est supposée.
  bouee-arc1..4 bouées du chenal d'accès, d'après la photo d'ARC 4 (SHOM, 2025),
                mises à l'échelle du feu à 3 m (OpenStreetMap).
  bouee-per     cardinale ouest, au large de La Salie.
  feu-vigne     pylône du port de La Vigne, forme supposée.

Outils et teintes communs avec les feux de Capbreton (feux_capbreton.py).

Usage : python3 tools/monuments/phare_ferret.py
Sortie : assets/models/monuments/arcachon/*.ac

Auteur : O. Booklage
Licence : GPL v2
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feux_capbreton import ATLAS, RACINE, cone, cylindre, ecrire_ac, ecrire_atlas, panneau

SORTIE = RACINE / "assets" / "models" / "monuments" / "arcachon"
M_PAR_DEG_LAT = 111320.0

# Axe de la tour : empreinte OpenStreetMap, recalée de 0,3 m sur le LiDAR.
PHARE_LON, PHARE_LAT, PHARE_SOL_M = -1.248818, 44.645967, 8.4


def pave(s, f, x0, x1, y0, y1, z0, z1, mat):
    """Pavé droit, sans dessous."""
    panneau(s, f, [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)], mat)
    panneau(s, f, [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)], mat)
    panneau(s, f, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], mat)
    panneau(s, f, [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], mat)
    panneau(s, f, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], mat)


def fenetre(s, f, angle, rayon, y, large, haut, mat="noir"):
    """Baie plaquée sur le fût, face à la direction donnée (radians, 0 = est)."""
    ux, uz = -math.sin(angle), math.cos(angle)
    cx, cz = rayon * math.cos(angle), rayon * math.sin(angle)
    panneau(s, f, [(cx + ux * d, h, cz + uz * d) for d, h in (
        (-large / 2, y), (-large / 2, y + haut), (large / 2, y + haut), (large / 2, y))], mat)


def phare():
    s, f = [], []
    nord = -0.5 * math.pi
    # Pied évasé, puis fût tronconique.
    cylindre(s, f, 0, 0, 0.0, 0.8, 4.9, 4.7, "blanc")
    cylindre(s, f, 0, 0, 0.8, 6.0, 4.4, 3.85, "blanc", ferme_haut=False)
    cylindre(s, f, 0, 0, 6.0, 36.4, 3.85, 3.05, "blanc", ferme_haut=False)
    for y in (6.4, 11.8, 17.4, 22.9, 28.4, 33.6):
        rayon = 3.85 - (y - 6.0) * 0.8 / 30.4
        fenetre(s, f, nord, rayon + 0.04, y - 0.15, 1.3, 1.3, "metal")
        fenetre(s, f, nord, rayon + 0.08, y, 0.9, 1.0)
    # Haut rouge à 12 pans, une baie haute un pan sur deux.
    cylindre(s, f, 0, 0, 36.2, 36.7, 3.2, 3.2, "rouge-ferret", segments=12)
    cylindre(s, f, 0, 0, 36.7, 43.2, 2.95, 2.95, "rouge-ferret", ferme_haut=False, segments=12)
    for i in range(12):
        a = 2.0 * math.pi * (i + 0.5) / 12
        fenetre(s, f, a, 2.95 * math.cos(math.pi / 12) + 0.04, 38.0 if i % 2 else 40.6, 0.55, 1.5)
    # Galerie en encorbellement et son garde-corps.
    cylindre(s, f, 0, 0, 43.2, 44.4, 2.95, 3.6, "rouge-ferret", ferme_haut=False)
    cylindre(s, f, 0, 0, 44.4, 44.8, 3.6, 3.6, "metal")
    cylindre(s, f, 0, 0, 44.4, 44.8, 3.63, 3.63, "blanc", ferme_haut=False)   # liseré
    for y in (45.2, 45.7):
        cylindre(s, f, 0, 0, y, y + 0.08, 3.5, 3.5, "rouge-ferret", ferme_haut=False)
    for i in range(16):
        fenetre(s, f, 2.0 * math.pi * i / 16, 3.5, 44.8, 0.07, 0.98, "rouge-ferret")
    # Lanterne : soubassement, vitrage et ses montants, dôme.
    cylindre(s, f, 0, 0, 44.8, 45.8, 2.0, 2.0, "rouge-ferret")
    cylindre(s, f, 0, 0, 45.8, 49.5, 1.9, 1.9, "vitre-ferret", ferme_haut=False)
    for i in range(16):
        fenetre(s, f, 2.0 * math.pi * i / 16, 1.93, 45.8, 0.09, 3.7, "rouge-ferret")
    for y in (47.0, 48.2):
        cylindre(s, f, 0, 0, y, y + 0.09, 1.93, 1.93, "rouge-ferret", ferme_haut=False)
    cylindre(s, f, 0, 0, 49.4, 49.7, 2.1, 2.1, "dome")
    cylindre(s, f, 0, 0, 49.7, 50.6, 1.9, 1.2, "dome", ferme_haut=False)
    cylindre(s, f, 0, 0, 50.6, 51.0, 1.2, 0.45, "dome")
    cone(s, f, 0, 0, 51.0, 51.5, 0.3, "dome")
    # Porche de pierre, porte et marches, au nord (Z négatif).
    pave(s, f, -2.1, 2.1, 0.0, 5.6, -5.2, -3.0, "porche")
    pave(s, f, -2.3, 2.3, 5.6, 5.9, -5.4, -3.0, "porche")
    fenetre(s, f, nord, 5.24, 0.5, 1.9, 3.7)
    pave(s, f, -2.2, 2.2, 0.0, 0.25, -6.4, -5.2, "porche")
    pave(s, f, -1.9, 1.9, 0.25, 0.5, -5.9, -5.2, "porche")
    return s, f


def balise(teinte):
    """Poteau blanc, haut à la couleur de la rive, petite lampe."""
    s, f = [], []
    cylindre(s, f, 0, 0, 0.0, 1.5, 0.14, 0.14, "blanc", ferme_haut=False)
    cylindre(s, f, 0, 0, 1.5, 2.7, 0.14, 0.14, teinte)
    cylindre(s, f, 0, 0, 2.7, 3.0, 0.10, 0.10, "verre-vert" if teinte == "vert-phare" else "optique")
    return s, f


def bouee(teinte):
    """Bouée de chenal : flotteur, tourelle à quatre pans, lanterne dans sa cage,
       voyant (cône à tribord, cylindre à bâbord). L'eau est à y = 0."""
    s, f = [], []
    vert = teinte == "vert-phare"
    cylindre(s, f, 0, 0, 0.0, 0.14, 0.88, 0.88, "noir", ferme_haut=False)     # ligne d'eau
    cylindre(s, f, 0, 0, 0.14, 0.62, 0.90, 0.90, teinte, ferme_haut=False)
    cylindre(s, f, 0, 0, 0.62, 0.72, 0.90, 0.78, teinte)
    cylindre(s, f, 0, 0, 0.72, 0.80, 0.50, 0.46, "noir")                      # embase
    cylindre(s, f, 0, 0, 0.80, 2.90, 0.46, 0.24, teinte, segments=4)
    for y in (1.75, 2.75):                                                    # échelons
        pave(s, f, -0.60, -0.15, y, y + 0.06, -0.10, 0.10, teinte)
    cylindre(s, f, 0, 0, 2.90, 3.20, 0.11, 0.11, "verre-vert" if vert else "optique")
    for x, z in ((-0.17, 0.0), (0.17, 0.0), (0.0, -0.17), (0.0, 0.17)):       # cage
        cylindre(s, f, x, z, 2.88, 3.42, 0.02, 0.02, teinte, segments=4)
    if vert:
        cone(s, f, 0, 0, 3.40, 4.15, 0.32, teinte)
        cylindre(s, f, 0, 0, 3.38, 3.40, 0.32, 0.32, teinte)
    else:
        cylindre(s, f, 0, 0, 3.40, 4.15, 0.24, 0.24, teinte)
    return s, f


def bouee_per():
    """Cardinale ouest au large : jaune, noir, jaune, deux cônes pointe à pointe.
       Couleurs et voyant d'OpenStreetMap, taille supposée égale aux bouées ARC."""
    s, f = [], []
    cylindre(s, f, 0, 0, 0.0, 0.14, 0.88, 0.88, "noir", ferme_haut=False)
    cylindre(s, f, 0, 0, 0.14, 0.62, 0.90, 0.90, "jaune", ferme_haut=False)
    cylindre(s, f, 0, 0, 0.62, 0.72, 0.90, 0.78, "jaune")
    cylindre(s, f, 0, 0, 0.72, 1.40, 0.47, 0.40, "jaune", segments=4)
    cylindre(s, f, 0, 0, 1.40, 2.20, 0.40, 0.31, "noir", segments=4)
    cylindre(s, f, 0, 0, 2.20, 2.90, 0.31, 0.24, "jaune", segments=4)
    cylindre(s, f, 0, 0, 2.90, 3.20, 0.11, 0.11, "blanc", ferme_haut=False)
    for x, z in ((-0.17, 0.0), (0.17, 0.0), (0.0, -0.17), (0.0, 0.17)):
        cylindre(s, f, x, z, 2.88, 3.42, 0.02, 0.02, "noir", segments=4)
    cylindre(s, f, 0, 0, 3.38, 3.40, 0.30, 0.30, "noir")
    cone(s, f, 0, 0, 3.40, 3.90, 0.30, "noir")
    cylindre(s, f, 0, 0, 3.90, 4.40, 0.02, 0.30, "noir")
    return s, f


def pylone_vigne():
    """Feu du port de La Vigne, sur la pointe sud de l'entrée. Forme supposée, reprise
       du pylône de Capbreton à la hauteur du feu (4 m)."""
    s, f = [], []
    cylindre(s, f, 0, 0, 0.0, 0.25, 0.55, 0.55, "porche")                     # massif
    cylindre(s, f, 0, 0, 0.25, 2.6, 0.24, 0.24, "blanc", ferme_haut=False)
    cylindre(s, f, 0, 0, 2.55, 2.85, 0.24, 0.60, "noir")                      # nacelle
    for y in (3.15, 3.45):
        cylindre(s, f, 0, 0, y, y + 0.05, 0.60, 0.60, "noir", ferme_haut=False)
    for i in range(10):
        fenetre(s, f, 2.0 * math.pi * i / 10, 0.60, 2.85, 0.05, 0.65, "noir")
    cylindre(s, f, 0, 0, 2.85, 3.80, 0.25, 0.20, "rouge")
    cylindre(s, f, 0, 0, 3.80, 4.15, 0.17, 0.17, "optique", ferme_haut=False)
    cylindre(s, f, 0, 0, 4.15, 4.22, 0.24, 0.24, "rouge")
    cone(s, f, 0, 0, 4.22, 4.45, 0.20, "rouge")
    return s, f


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    ecrire_atlas(SORTIE / ATLAS)
    for nom, (sommets, faces) in (("phare-ferret", phare()), ("balise-verte", balise("vert-phare")),
                                  ("balise-rouge", balise("rouge")),
                                  # Une ligne "feu" vise un fichier : un par rythme et par couleur.
                                  ("bouee-arc1", bouee("vert-phare")), ("bouee-arc2", bouee("rouge")),
                                  ("bouee-arc3", bouee("vert-phare")), ("bouee-arc4", bouee("rouge")),
                                  ("bouee-per", bouee_per()), ("feu-vigne", pylone_vigne())):
        ecrire_ac(SORTIE / f"{nom}.ac", sommets, faces, nom)
        haut = max(y for _, y, _ in sommets)
        # Le moteur recentre le modèle sur sa boîte : le porche déporte le phare.
        cz = 0.5 * (min(z for _, _, z in sommets) + max(z for _, _, z in sommets))
        print(f"[phare] {nom}.ac : {len(faces)} faces, {haut:.1f} m de haut")
        if nom == "phare-ferret":
            print(f"    {PHARE_LON:.6f} {PHARE_LAT - cz / M_PAR_DEG_LAT:.6f} {PHARE_SOL_M} 0 1 1 6 "
                  f"arcachon/{nom}.ac Phare du Cap Ferret")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"[erreur] {err}", file=sys.stderr)
        sys.exit(1)

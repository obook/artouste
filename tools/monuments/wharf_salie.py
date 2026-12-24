#!/usr/bin/env python3
"""
wharf_salie.py
Fabrique le wharf de La Salie, l'émissaire en mer au sud d'Arcachon (1973-1974).

  tracé     extrémités relevées sur la BD ORTHO, 790 m.
  tablier   3 m de large, de 15 m d'altitude au large à 11 m côté dune (LiDAR HD).
            Il porte un tuyau de 1,5 m entre deux ailes d'acier.
  piles     22 palées en V renversé, tous les 35 m environ sur la BD ORTHO.
  balise    cardinale ouest au large, feu à 18 m (NGA Pub. 113, feu 1576).

Sources : rapport R4 "Wharf de la Salie" de la commune de La Teste-de-Buch (2015)
et sa photo des années 1970 pour la section ; une photo récente du bout du wharf
pour les teintes, les jambes, la grille et la balise. Supposée : la hauteur des deux
abris blancs côté dune.

L'origine du modèle est au pied du mât de la balise, où le moteur place la lampe.

Usage : python3 tools/monuments/wharf_salie.py
Sortie : assets/models/monuments/arcachon/wharf-salie.ac

Auteur : O. Booklage
Licence : GPL v2
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from feux_capbreton import ATLAS, cylindre, ecrire_ac, ecrire_atlas, panneau
from phare_ferret import M_PAR_DEG_LAT, SORTIE, pave

# Bout au large et bout côté dune.
LARGE = (-1.261101, 44.514787)
DUNE = (-1.251493, 44.516665)

ALT_LARGE_M, ALT_DUNE_M = 15.0, 11.0
FOND_M = -2.0             # les piles plongent sous l'eau et sous le sable
DEMI_LARGEUR_M = 1.5
TUYAU_RAYON_M = 0.75
AILE_M = 1.95             # bas de la section, sous le tablier
NB_PALEES = 22
PAS_PALEES_M = 35.5
TETE_M, PIED_M = 1.5, 5.6  # écart des jambes à l'axe, en tête et au niveau 0
SOUILLE_M = 1.8           # au-dessous, les jambes sont noircies par la mer
PAS_CONSOLES_M = 4.4      # huit par travée sur la photo


def jambe(s, f, haut, bas, rayon, mat, cotes=8):
    """Tube entre deux points proches de la verticale."""
    base = len(s)
    for i in range(cotes):
        a = 2.0 * math.pi * i / cotes
        for x, y, z in (bas, haut):
            s.append((x + rayon * math.cos(a), y, z + rayon * math.sin(a)))
    for i in range(cotes):
        j = (i + 1) % cotes
        f.append(((base + 2 * i, base + 2 * i + 1, base + 2 * j + 1, base + 2 * j), mat))


def construire(longueur):
    """Wharf le long de +X, du large vers la dune. Z est l'écart à l'axe."""
    s, f = [], []

    def alt(x):
        return ALT_LARGE_M + (ALT_DUNE_M - ALT_LARGE_M) * x / longueur

    def bande(profil, mat, x0=0.0, x1=longueur):
        """Quadrilatères en long entre points (écart, hauteur sur tablier) voisins."""
        for (z0, h0), (z1, h1) in zip(profil, profil[1:]):
            panneau(s, f, [(x0, alt(x0) + h0, z0), (x1, alt(x1) + h0, z0),
                           (x1, alt(x1) + h1, z1), (x0, alt(x0) + h1, z1)], mat)

    d = DEMI_LARGEUR_M
    bande([(-d, 0.0), (d, 0.0)], "tablier")
    bande([(d, 0.0), (d, -0.22), (-d, -0.22), (-d, 0.0)], "acier")
    centre = -0.25 - TUYAU_RAYON_M
    bande([(TUYAU_RAYON_M * math.cos(a), centre + TUYAU_RAYON_M * math.sin(a))
           for a in (2.0 * math.pi * i / 12 for i in range(13))], "acier")
    bande([(-0.95, -AILE_M + 0.2), (0.95, -AILE_M + 0.2), (0.95, -AILE_M), (-0.95, -AILE_M),
           (-0.95, -AILE_M + 0.2)], "acier")
    for z in (-d, d):
        for h, e in ((1.05, 0.07), (0.70, 0.04), (0.35, 0.04)):
            bande([(z - e / 2, h), (z + e / 2, h), (z + e / 2, h + e), (z - e / 2, h + e),
                   (z - e / 2, h)], "acier")

    # Consoles entre l'aile basse et le bord du tablier, poteaux de garde-corps.
    for k in range(int(longueur / PAS_CONSOLES_M) + 1):
        x = k * PAS_CONSOLES_M
        y = alt(x)
        for c in (-1, 1):
            panneau(s, f, [(x, y - AILE_M, c * 0.80), (x, y - AILE_M, c * 0.95),
                           (x, y - 0.2, c * d), (x, y - 0.2, c * 0.80)], "acier")
            pave(s, f, x - 0.04, x + 0.04, y, y + 1.1, c * d - 0.04, c * d + 0.04, "acier")

    # Palées : deux jambes tubulaires et leur chevêtre. Celle du large en a quatre,
    # écartées aussi dans le sens de la longueur. Le pied est noirci par la mer.
    for k in range(NB_PALEES):
        x = 1.5 + k * PAS_PALEES_M
        y = alt(x) - AILE_M
        en_long = (-1, 1) if k == 0 else (0,)
        pave(s, f, x - (1.6 if k == 0 else 0.6), x + (1.6 if k == 0 else 0.6), y - 1.1, y,
             -1.95, 1.95, "acier")
        for c in (-1, 1):
            for e in en_long:
                def axe(h):
                    """Point de la jambe à l'altitude h."""
                    t = (y - 0.6 - h) / (y - 0.6)
                    return x + e * (0.9 + 2.2 * t), h, c * (TETE_M + (PIED_M - TETE_M) * t)
                jambe(s, f, axe(y - 0.6), axe(SOUILLE_M), 0.52, "acier")
                jambe(s, f, axe(SOUILLE_M), axe(FOND_M), 0.54, "souille")

    # Bout du large : garde-corps, tuyau de rejet qui plonge et grille.
    y = alt(0.0)
    for h in (0.35, 0.70, 1.05):
        pave(s, f, -0.04, 0.04, y + h, y + h + 0.06, -DEMI_LARGEUR_M, DEMI_LARGEUR_M, "acier")
    jambe(s, f, (-0.5, y - 0.9, 0.0), (-0.9, 2.5, 0.0), 0.42, "rejet")
    jambe(s, f, (-0.9, 2.5, 0.0), (-1.0, FOND_M, 0.0), 0.50, "souille")
    for i in range(15):
        z = -2.45 + 0.35 * i
        pave(s, f, 3.98, 4.02, y - 0.1, y + 2.5, z - 0.02, z + 0.02, "noir")
    for h in (0.1, 2.2):
        pave(s, f, 3.96, 4.04, y + h, y + h + 0.08, -2.5, 2.5, "noir")

    # Culée de béton et abris côté dune.
    y = alt(longueur)
    pave(s, f, longueur - 1.5, longueur + 3.0, FOND_M, y, -2.0, 2.0, "porche")
    for x in (709.0, 730.0):
        pave(s, f, x - 3.2, x + 3.2, alt(x) + 2.6, alt(x) + 2.9, -2.4, 2.4, "blanc")
        for c in (-1, 1):
            pave(s, f, x - 3.2, x + 3.2, alt(x), alt(x) + 2.6, c * 2.3 - 0.08, c * 2.3 + 0.08, "blanc")

    # Balise cardinale ouest : mât jaune, lampe, deux cônes opposés par la pointe.
    y = ALT_LARGE_M
    cylindre(s, f, 0, 0, y, y + 2.9, 0.09, 0.09, "jaune")
    cylindre(s, f, 0, 0, y + 2.9, y + 3.2, 0.13, 0.13, "blanc")
    cylindre(s, f, 0, 0, y + 3.2, y + 3.6, 0.04, 0.04, "noir")
    cylindre(s, f, 0, 0, y + 3.6, y + 4.2, 0.24, 0.02, "noir")
    cylindre(s, f, 0, 0, y + 4.2, y + 4.8, 0.02, 0.24, "noir")
    return s, f


def main():
    lat = 0.5 * (LARGE[1] + DUNE[1])
    m_par_deg_lon = M_PAR_DEG_LAT * math.cos(math.radians(lat))
    dx, dz = (DUNE[0] - LARGE[0]) * m_par_deg_lon, (LARGE[1] - DUNE[1]) * M_PAR_DEG_LAT
    longueur = math.hypot(dx, dz)
    c, n = dx / longueur, dz / longueur

    sommets, faces = construire(longueur)
    sommets = [(x * c - z * n, y, x * n + z * c) for x, y, z in sommets]
    ecrire_atlas(SORTIE / ATLAS)
    ecrire_ac(SORTIE / "wharf-salie.ac", sommets, faces, "wharf-salie")

    # Le moteur recentre le modèle sur sa boîte englobante.
    cx = 0.5 * (min(p[0] for p in sommets) + max(p[0] for p in sommets))
    cz = 0.5 * (min(p[2] for p in sommets) + max(p[2] for p in sommets))
    print(f"[wharf] {longueur:.0f} m, {len(faces)} faces")
    print(f"    {LARGE[0] + cx / m_par_deg_lon:.6f} {LARGE[1] - cz / M_PAR_DEG_LAT:.6f} {FOND_M} "
          f"0 1 1 0 arcachon/wharf-salie.ac Wharf de La Salie")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"[erreur] {err}", file=sys.stderr)
        sys.exit(1)

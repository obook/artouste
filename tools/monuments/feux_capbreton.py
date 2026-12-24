#!/usr/bin/env python3
"""
feux_capbreton.py
Fabrique les trois feux d'entrée du port de Capbreton, d'après leurs fiches
pharologiques (ARLHS FRA-808 et FRA-809, ibiblio Lighthouses of France:
Aquitaine ; Wikipédia "Phares de Capbreton").

  feu-vert-tour    tour en pierre de 1948, sur la jetée sud, au bout du tablier.
                   Inactive depuis que le feu est passé sur le pylône avant.
                   Fût rond en pierre appareillée, galerie blanche pleine,
                   petite lanterne verte à dôme, d'après photo.
  feu-vert-pylone  pylône blanc rouillé, 35 m à l'ouest de la tour, même jetée.
                   Nacelle noire et balise verte effilée, d'après photo.
                   Porte le feu actif : 2 éclats verts / 6 s.
  feu-rouge-tour   tour cylindrique en béton de 1975, sur la jetée nord.
                   Fût blanc taché de rouille, bandeau rouge plein, fine
                   lanterne rouge, contrefort triangulaire côté terre,
                   d'après photo.
                   2 éclats rouges / 6 s.

Hauteurs mesurées au LiDAR HD, du pied au sommet : 10,4 m (tour verte), 9 m
(pylône), 7,3 m (tour rouge). Les 8 m et 6 m des fiches partaient d'une dalle
supposée à 3,4 m.

L'axe du fût est à l'origine du modèle : le moteur y place la lampe, à la hauteur
donnée par la ligne "feu" de monuments.txt.

Les couleurs passent par un ATLAS de teintes plates : monument.frag ne lit
qu'une texture, ni la couleur de matériau AC3D ni celle des sommets. Chaque face
pointe donc sur la pastille de sa couleur. Sans cela le modèle sort tout gris.

Ce que ce modèle ne porte pas : l'inscription "CAPBRETON" en lettres rouges sur
la face ouest de la tour rouge.

Usage : python3 tools/monuments/feux_capbreton.py
Sortie : assets/models/monuments/capbreton/feu-*.ac

Auteur : O. Booklage
Licence : GPL v2
"""

import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RACINE = Path(__file__).resolve().parent.parent.parent
SORTIE = RACINE / "assets" / "models" / "monuments" / "capbreton"

# Palette de la signalisation maritime, telle que la fiche la donne.
COULEURS = {
    "blanc": (0.92, 0.92, 0.90),
    "rouge": (0.78, 0.10, 0.10),    # rouge feu
    "noir": (0.09, 0.09, 0.11),
    "metal": (0.55, 0.56, 0.58),    # garde-corps de la tour rouge, métal nu
    "vert-phare": (0.04, 0.50, 0.38),   # tour verte, relevé sur photo
    "verre-vert": (0.04, 0.27, 0.32),
    "gaine": (0.63, 0.45, 0.29),        # le long du fût de la tour verte
    "optique": (0.62, 0.27, 0.22),      # tour rouge
    "coulure": (0.72, 0.58, 0.40),
    "rouge-ferret": (0.80, 0.08, 0.09),   # phare du Cap Ferret (phare_ferret.py)
    "vitre-ferret": (0.34, 0.05, 0.05),
    "porche": (0.44, 0.39, 0.35),
    "dome": (0.36, 0.27, 0.22),
    "acier": (0.47, 0.65, 0.70),          # wharf de La Salie (wharf_salie.py)
    "souille": (0.24, 0.21, 0.19),
    "rejet": (0.76, 0.70, 0.52),
    "tablier": (0.36, 0.35, 0.37),
    "jaune": (0.90, 0.74, 0.08),
}
NOMS = list(COULEURS)
SEGMENTS = 16
PASTILLE_PX = 32          # côté d'une pastille dans l'atlas
ATLAS = "feux-teintes.png"

# Pierre appareillée de la tour verte, à droite des teintes : l'image fait le tour
# du fût. Assises et blocs comptés sur photo, teintes relevées au même endroit.
PIERRE_PX = 512
ASSISES = 30
BLOCS = 18
LARGEUR_ATLAS = PASTILLE_PX * len(NOMS) + PIERRE_PX


def ecrire_atlas(chemin):
    """Une bande par teinte, puis la pierre appareillée."""
    image = Image.new("RGB", (LARGEUR_ATLAS, PIERRE_PX), (84, 74, 58))   # joints
    dessin = ImageDraw.Draw(image)
    for i, cle in enumerate(NOMS):
        dessin.rectangle([i * PASTILLE_PX, 0, (i + 1) * PASTILLE_PX - 1, PIERRE_PX],
                         fill=tuple(int(c * 255) for c in COULEURS[cle]))
    hasard = random.Random(1948)   # tirage fixe : le fichier ne change pas d'un essai à l'autre
    gauche = PASTILLE_PX * len(NOMS)
    for a in range(ASSISES):
        y0, y1 = a * PIERRE_PX // ASSISES, (a + 1) * PIERRE_PX // ASSISES
        # Le bas du fût, battu par la mer, est plus sombre.
        clarte = 1.0 - 0.35 * max(0.0, (a / ASSISES - 0.6) / 0.4)
        for b in range(BLOCS):
            x0 = gauche + int((b + 0.5 * (a % 2)) * PIERRE_PX / BLOCS)
            x1 = min(gauche + int((b + 1 + 0.5 * (a % 2)) * PIERRE_PX / BLOCS), LARGEUR_ATLAS)
            ton = clarte * hasard.uniform(0.85, 1.12)
            dessin.rectangle([x0, y0, x1 - 2, y1 - 2],
                             fill=(int(172 * ton), int(153 * ton), int(120 * ton)))
    image.save(chemin)
    return image.size


def uv_de(mat):
    """Centre de la pastille : on échantillonne loin des bords, le mipmap
       mélangeant les teintes voisines si l'on s'en approche."""
    return ((NOMS.index(mat) + 0.5) * PASTILLE_PX / LARGEUR_ATLAS, 0.5)


def fut_de_pierre(sommets, faces, y1, r0, r1):
    """Fût tronconique dont chaque face porte ses propres UV dans la pierre."""
    debut = len(faces)
    cylindre(sommets, faces, 0, 0, 0.0, y1, r0, r1, None, ferme_haut=False)
    # Un texel de retrait, pour ne pas mordre sur la teinte voisine.
    gauche = (PASTILLE_PX * len(NOMS) + 2) / LARGEUR_ATLAS
    pas = (PIERRE_PX - 4) / LARGEUR_ATLAS / SEGMENTS
    for i in range(SEGMENTS):
        u0, u1 = gauche + i * pas, gauche + (i + 1) * pas
        faces[debut + i] = (faces[debut + i][0], [(u0, 0.0), (u0, 1.0), (u1, 1.0), (u1, 0.0)])


def cylindre(sommets, faces, cx, cz, y0, y1, r0, r1, mat, ferme_haut=True, segments=SEGMENTS):
    """Tronc de cône vertical, plus son disque supérieur."""
    base = len(sommets)
    for i in range(segments):
        a = 2.0 * math.pi * i / segments
        sommets.append((cx + r0 * math.cos(a), y0, cz + r0 * math.sin(a)))
        sommets.append((cx + r1 * math.cos(a), y1, cz + r1 * math.sin(a)))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append(((base + 2 * i, base + 2 * i + 1, base + 2 * j + 1, base + 2 * j), mat))
    if ferme_haut:
        faces.append((tuple(base + 2 * i + 1 for i in range(segments)), mat))


def cone(sommets, faces, cx, cz, y0, y1, r, mat):
    """Toit conique, pour couronner une lanterne."""
    base = len(sommets)
    sommets.append((cx, y1, cz))
    for i in range(SEGMENTS):
        a = 2.0 * math.pi * i / SEGMENTS
        sommets.append((cx + r * math.cos(a), y0, cz + r * math.sin(a)))
    for i in range(SEGMENTS):
        j = (i + 1) % SEGMENTS
        faces.append(((base, base + 1 + i, base + 1 + j), mat))


def ecrire_ac(chemin, sommets, faces, nom):
    """Chaque face reçoit ses propres sommets : l'UV porte la couleur, deux faces
       de teintes différentes ne peuvent donc pas partager un sommet."""
    positions, uv, refs = [], [], []
    for face, mat in faces:
        debut = len(positions)
        coins = mat if isinstance(mat, list) else [uv_de(mat)] * len(face)
        for k, coin in zip(face, coins):
            positions.append(sommets[k])
            uv.append(coin)
        refs.append(tuple(range(debut, debut + len(face))))
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("AC3Db\n")
        f.write("MATERIAL \"teintes\" rgb 1 1 1 amb 1 1 1 emis 0 0 0 "
                "spec 0.2 0.2 0.2 shi 32 trans 0\n")
        f.write(f"OBJECT world\nkids 1\nOBJECT poly\nname \"{nom}\"\n")
        f.write(f"texture \"{ATLAS}\"\n")
        f.write(f"numvert {len(positions)}\n")
        for x, y, z in positions:
            f.write(f"{x:.4f} {y:.4f} {z:.4f}\n")
        f.write(f"numsurf {len(refs)}\n")
        for face in refs:
            f.write("SURF 0x30\nmat 0\n")
            f.write(f"refs {len(face)}\n")
            for k in face:
                f.write(f"{k} {uv[k][0]:.5f} {uv[k][1]:.5f}\n")
        f.write("kids 0\n")


def panneau(sommets, faces, coins, mat):
    """Un quadrilatère plat, posé tel quel."""
    faces.append((tuple(range(len(sommets), len(sommets) + 4)), mat))
    sommets.extend(coins)


def tour_verte():
    """Tour en pierre de 1948. Proportions relevées sur photo, mises à l'échelle des
       10,4 m du LiDAR."""
    s, f = [], []
    fut_de_pierre(s, f, 7.2, 1.45, 1.14)
    cylindre(s, f, 0, 0, 7.15, 7.45, 1.20, 1.45, "blanc", ferme_haut=False)   # corniche
    cylindre(s, f, 0, 0, 7.45, 7.7, 1.45, 1.45, "blanc")
    cylindre(s, f, 0, 0, 7.7, 8.75, 1.16, 1.16, "blanc")                      # galerie pleine
    for i in range(8):                                                        # ses fentes
        a = 2.0 * math.pi * i / 8
        panneau(s, f, [(1.18 * math.cos(a + d), y, 1.18 * math.sin(a + d))
                       for d, y in ((-0.07, 7.85), (-0.07, 8.6), (0.07, 8.6), (0.07, 7.85))],
                "verre-vert")
    cylindre(s, f, 0, 0, 8.75, 9.0, 0.46, 0.46, "vert-phare", ferme_haut=False)
    cylindre(s, f, 0, 0, 9.0, 9.7, 0.43, 0.43, "verre-vert", ferme_haut=False)
    cylindre(s, f, 0, 0, 9.7, 9.85, 0.57, 0.57, "vert-phare")                 # rebord du toit
    cylindre(s, f, 0, 0, 9.85, 10.1, 0.48, 0.34, "vert-phare", ferme_haut=False)
    cone(s, f, 0, 0, 10.1, 10.4, 0.34, "vert-phare")
    # Gaine brune, côté large sur la photo prise depuis la plage.
    panneau(s, f, [(r * math.cos(a), y, r * math.sin(a))
                   for a, y, r in ((3.0, 0.0, 1.49), (3.0, 7.2, 1.18), (3.1, 7.2, 1.18), (3.1, 0.0, 1.49))],
            "gaine")
    return s, f


def pylone_vert():
    """Pylône du feu avant. Proportions relevées sur photo, mises à l'échelle des
       9 m du LiDAR."""
    s, f = [], []
    cylindre(s, f, 0, 0, 0.0, 6.1, 0.43, 0.43, "blanc", ferme_haut=False)
    for a, bas, haut, large in ((0.3, 0.0, 6.0, 0.18), (1.6, 0.0, 3.2, 0.30), (2.6, 1.0, 6.0, 0.12),
                                (3.9, 0.0, 4.0, 0.25), (5.2, 0.0, 6.0, 0.15)):
        panneau(s, f, [(0.445 * math.cos(b), y, 0.445 * math.sin(b))
                       for b, y in ((a, bas), (a, haut), (a + large, haut), (a + large, bas))],
                "coulure")
    cylindre(s, f, 0, 0, 6.0, 6.65, 0.42, 1.10, "noir")            # nacelle
    for y in (7.0, 7.4, 7.8):                                      # garde-corps ajouré
        cylindre(s, f, 0, 0, y, y + 0.06, 1.10, 1.10, "noir", ferme_haut=False)
    for i in range(12):
        a = 2.0 * math.pi * i / 12
        panneau(s, f, [(1.10 * math.cos(a + d), y, 1.10 * math.sin(a + d))
                       for d, y in ((0.0, 6.65), (0.0, 7.86), (0.05, 7.86), (0.05, 6.65))], "noir")
    cylindre(s, f, 0, 0, 6.65, 7.9, 0.41, 0.41, "vert-phare")
    cylindre(s, f, 0, 0, 7.9, 9.0, 0.34, 0.16, "vert-phare")
    cylindre(s, f, -0.7, 0, 6.65, 8.95, 0.04, 0.04, "noir")        # petit mât
    return s, f


def tour_rouge():
    """Tour béton de 1975. Proportions relevées sur photo, mises à l'échelle des
       7,3 m du LiDAR."""
    s, f = [], []
    cylindre(s, f, 0, 0, 0.0, 4.9, 1.25, 1.25, "blanc")
    cylindre(s, f, 0, 0, 4.9, 5.9, 1.15, 1.15, "rouge")           # bandeau plein
    cylindre(s, f, 0, 0, 5.9, 6.25, 0.28, 0.28, "rouge", ferme_haut=False)
    cylindre(s, f, 0, 0, 6.25, 6.9, 0.31, 0.31, "optique", ferme_haut=False)
    cylindre(s, f, 0, 0, 6.9, 6.97, 0.36, 0.36, "rouge")
    cone(s, f, 0, 0, 6.97, 7.3, 0.28, "rouge")
    # Coulures de rouille sous le bandeau.
    for a, bas, large in ((0.5, 0.0, 0.10), (1.0, 2.2, 0.05), (1.7, 0.6, 0.07), (2.4, 3.0, 0.05),
                          (3.6, 1.0, 0.08), (4.8, 2.0, 0.06), (5.6, 0.4, 0.09)):
        panneau(s, f, [(1.27 * math.cos(b), y, 1.27 * math.sin(b))
                       for b, y in ((a, bas), (a, 4.9), (a + large, 4.9), (a + large, bas))],
                "coulure")
    # Échelle, contre le contrefort.
    for x in (1.50, 2.00):
        panneau(s, f, [(x, 1.7, 0.4), (x, 5.6, 0.4), (x + 0.05, 5.6, 0.4), (x + 0.05, 1.7, 0.4)],
                "metal")
    for k in range(9):
        y = 1.7 + 0.48 * k
        panneau(s, f, [(1.50, y, 0.4), (1.50, y + 0.05, 0.4), (2.05, y + 0.05, 0.4), (2.05, y, 0.4)],
                "metal")
    # Contrefort en triangle rectangle, accolé côté terre, en +X.
    base = len(s)
    for z in (-0.35, 0.35):
        s.extend([(1.10, 0.0, z), (3.55, 0.0, z), (1.10, 3.60, z)])
    f.extend([((base, base + 1, base + 2), "blanc"),
              ((base + 3, base + 5, base + 4), "blanc"),
              ((base, base + 3, base + 4, base + 1), "blanc"),
              ((base + 1, base + 4, base + 5, base + 2), "blanc"),
              ((base, base + 2, base + 5, base + 3), "blanc")])
    return s, f


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    taille = ecrire_atlas(SORTIE / ATLAS)
    print(f"[feux] {ATLAS} : {taille[0]}x{taille[1]}, {len(NOMS)} teintes")
    for nom, fabrique in (("feu-vert-tour", tour_verte),
                          ("feu-vert-pylone", pylone_vert),
                          ("feu-rouge-tour", tour_rouge)):
        sommets, faces = fabrique()
        chemin = SORTIE / f"{nom}.ac"
        ecrire_ac(chemin, sommets, faces, nom)
        haut = max(y for _, y, _ in sommets)
        print(f"[feux] {chemin.name} : {len(sommets)} sommets, {len(faces)} faces, "
              f"{haut:.1f} m de haut, {chemin.stat().st_size / 1024:.0f} ko")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"[erreur] {err}", file=sys.stderr)
        sys.exit(1)

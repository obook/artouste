#!/usr/bin/env python3
"""
passerelle.py
Fabrique la passerelle en bois de l'estacade de Capbreton : le platelage sur
pilotis qui mène du quai à la tour du feu vert, au-dessus de la jetée sud.

  axe       relevé au milieu des lames sur la BD ORTHO (AXE_TABLIER d'estacade.py).
            Le tablier s'arrête à la tour : la tête de la jetée est nue.
  largeur   3,3 m, mesurée sur la même photo.
  hauteur   4,8 m au quai (LiDAR), 4,2 m à la tour, mesurée sur une photo de profil
            à l'échelle de la tour. La main courante y arrive à 5,1 m, ce que le
            LiDAR confirme. Entre les deux, pente supposée régulière.
  charpente jambes sud inclinées jusqu'à la main courante, lisses et écharpes
            croisées, d'après la même photo.

Le bois est une texture de synthèse, lames brun-gris patinées : l'orthophoto
n'offre que 16 pixels en travers du platelage, trop peu pour en tirer une tuile.

Usage : python3 tools/monuments/passerelle.py
Sortie : assets/models/monuments/capbreton/passerelle.{ac,png}

Auteur : O. Booklage
Licence : GPL v2
"""

import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw

RACINE = Path(__file__).resolve().parent.parent.parent
SORTIE = RACINE / "assets" / "models" / "monuments" / "capbreton"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from estacade import AXE_TABLIER, lon_lat

TEXTURE = "bois.png"

LARGEUR_M = 3.3
DESSUS_QUAI_M, DESSUS_TOUR_M = 4.8, 4.2   # platelage, à chaque bout
DALLE_QUAI_M, DALLE_TOUR_M = 1.6, 0.7     # dalle de la jetée, LiDAR
EPAISSEUR_M = 0.35    # sommiers sous les lames
PAS_PILOTIS_M = 3.5   # ombres des portiques sur la BD ORTHO
RECUL_M = 1.1         # pied des jambes inclinées, au-delà du bord du tablier
JAMBE_COTE_M = 0.32
ECHARPE_COTE_M = 0.22
GARDE_CORPS_M = 0.95

# Une tuile de texture porte quatre lames de 25 cm, soit 1 m de passerelle.
TUILE_M = 1.0


def ecrire_texture(chemin):
    """Lames transversales, brun-gris patiné, veinées d'une nuance par lame."""
    px = 256
    image = Image.new("RGB", (px, px), (120, 106, 92))
    dessin = ImageDraw.Draw(image)
    lames = 4
    for i in range(lames):
        y0 = i * px // lames
        y1 = (i + 1) * px // lames
        # Chaque lame tire une teinte propre, pour que le platelage ne soit pas
        # un aplat : le bois de mer grise irrégulièrement.
        ton = 96 + (i * 37) % 46
        dessin.rectangle([0, y0, px, y1 - 2], fill=(ton + 36, ton + 27, ton + 14))
        dessin.rectangle([0, y1 - 2, px, y1], fill=(58, 50, 43))   # joint entre lames
    image.save(chemin)
    return image.size


def normales_de_section(points):
    """Direction perpendiculaire à l'axe en chaque point, moyennée aux sommets
       intérieurs pour que le ruban ne s'ouvre pas dans les virages."""
    n = len(points)
    sorties = []
    for i in range(n):
        dx = dz = 0.0
        for a, b in ((i - 1, i), (i, i + 1)):
            if 0 <= a and b < n:
                ex, ez = points[b][0] - points[a][0], points[b][1] - points[a][1]
                longueur = math.hypot(ex, ez)
                if longueur > 1e-6:
                    dx += ex / longueur
                    dz += ez / longueur
        longueur = math.hypot(dx, dz)
        sorties.append((dz / longueur, -dx / longueur))
    return sorties


def rallonger(axe, pas):
    """Rééchantillonne l'axe à pas constant : les pilotis doivent tomber à
       intervalle régulier, pas aux sommets du relevé."""
    total = [0.0]
    for i in range(1, len(axe)):
        total.append(total[-1] + math.hypot(axe[i][0] - axe[i - 1][0], axe[i][1] - axe[i - 1][1]))
    sorties, d = [], 0.0
    while d <= total[-1]:
        i = max(k for k in range(len(total)) if total[k] <= d)
        if i + 1 < len(axe):
            f = (d - total[i]) / max(total[i + 1] - total[i], 1e-6)
            sorties.append((axe[i][0] + f * (axe[i + 1][0] - axe[i][0]),
                            axe[i][1] + f * (axe[i + 1][1] - axe[i][1])))
        else:
            sorties.append(axe[-1])
        d += pas
    return sorties


def boite(sommets, faces, centre, demi):
    """Pavé droit aligné sur les axes, six faces."""
    cx, cy, cz = centre
    dx, dy, dz = demi
    base = len(sommets)
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                sommets.append((cx + sx * dx, cy + sy * dy, cz + sz * dz))
    # indices des 8 coins : bit 2 = x, bit 1 = y, bit 0 = z
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
              (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        faces.append(tuple(base + k for k in q))


def barre(sommets, faces, a, b, demi_cote):
    """Barreau droit entre deux points, de section carrée ORIENTÉE sur son axe.
       Une boîte alignée sur les axes du monde faisait, pour un barreau en
       diagonale, un pavé de plusieurs mètres de côté : la rambarde en devenait
       un bandeau plein aussi large que le môle."""
    dx, dy, dz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
    longueur = math.hypot(math.hypot(dx, dy), dz)
    if longueur < 1e-6:
        return
    ux, uy, uz = dx / longueur, dy / longueur, dz / longueur
    # Deux perpendiculaires à l'axe du barreau.
    px, py, pz = (-uz, 0.0, ux) if abs(uy) > 0.9 else (-uz, 0.0, ux)
    n = math.hypot(px, pz) or 1.0
    px, pz = px / n, pz / n
    qx, qy, qz = (uy * pz - uz * py, uz * px - ux * pz, ux * py - uy * px)
    base = len(sommets)
    for bout in (a, b):
        for sp in (-1, 1):
            for sq in (-1, 1):
                sommets.append((bout[0] + (px * sp + qx * sq) * demi_cote,
                                bout[1] + (py * sp + qy * sq) * demi_cote,
                                bout[2] + (pz * sp + qz * sq) * demi_cote))
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
              (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        faces.append(tuple(base + k for k in q))


def construire(axe_m):
    stations = rallonger(axe_m, PAS_PILOTIS_M)
    demi = 0.5 * LARGEUR_M
    perp = normales_de_section(stations)
    sommets, faces = [], []

    # Platelage : un ruban de segments, dessus, dessous et flancs.
    avance = [i / (len(stations) - 1) for i in range(len(stations))]
    dessus = [DESSUS_QUAI_M + t * (DESSUS_TOUR_M - DESSUS_QUAI_M) for t in avance]
    massif = [DALLE_QUAI_M + t * (DALLE_TOUR_M - DALLE_QUAI_M) + 0.4 for t in avance]
    for i in range(len(stations) - 1):
        a, b = stations[i], stations[i + 1]
        pa, pb = perp[i], perp[i + 1]
        coins = []
        for creux in (0.0, EPAISSEUR_M):
            ya, yb = dessus[i] - creux, dessus[i + 1] - creux
            coins += [(a[0] + pa[0] * demi, ya, a[1] + pa[1] * demi),
                      (a[0] - pa[0] * demi, ya, a[1] - pa[1] * demi),
                      (b[0] - pb[0] * demi, yb, b[1] - pb[1] * demi),
                      (b[0] + pb[0] * demi, yb, b[1] + pb[1] * demi)]
        base = len(sommets)
        sommets.extend(coins)
        faces.extend([(base, base + 1, base + 2, base + 3),               # dessus
                      (base + 4, base + 7, base + 6, base + 5),           # dessous
                      (base, base + 3, base + 7, base + 4),               # flanc
                      (base + 1, base + 5, base + 6, base + 2)])          # flanc

    lames = len(faces)

    def point(i, lateral, y):
        """Point de la station i, lateral positif côté dalle (sud)."""
        return (stations[i][0] + perp[i][0] * lateral, y, stations[i][1] + perp[i][1] * lateral)

    # Charpente d'après photo, un portique par station.
    pied_sud = demi + RECUL_M
    for i in range(len(stations)):
        tete = dessus[i] + GARDE_CORPS_M
        sous = dessus[i] - EPAISSEUR_M
        # Le massif part de zéro, la dalle l'enterre plus ou moins.
        x, _, z = point(i, pied_sud, 0.0)
        boite(sommets, faces, (x, 0.5 * massif[i], z), (0.35, 0.5 * massif[i], 0.35))
        # Jambe sud inclinée, d'un seul tenant jusqu'à la main courante ; jambe
        # nord verticale, dans les blocs.
        barre(sommets, faces, point(i, pied_sud, massif[i] - 0.1), point(i, demi, tete),
              0.5 * JAMBE_COTE_M)
        x, _, z = point(i, -demi, 0.0)
        boite(sommets, faces, (x, 0.5 * tete, z),
              (0.5 * JAMBE_COTE_M, 0.5 * tete, 0.5 * JAMBE_COTE_M))
        # Écharpes croisées sous le tablier.
        barre(sommets, faces, point(i, pied_sud - 0.2, massif[i] + 0.2), point(i, -demi, sous),
              0.5 * ECHARPE_COTE_M)
        barre(sommets, faces, point(i, -demi, massif[i]), point(i, demi + 0.2, sous),
              0.5 * ECHARPE_COTE_M)
        if i + 1 == len(stations):
            continue
        # Pièces en long : (écart, hauteur au-dessus du tablier, demi-côté).
        for lateral, dy, cote in ((demi, GARDE_CORPS_M, 0.11), (-demi, GARDE_CORPS_M, 0.11),
                                  (demi + 0.1, 0.45, 0.07), (-demi, 0.45, 0.07),
                                  (demi + 0.25, -0.15, 0.16), (-demi, -0.15, 0.16)):
            barre(sommets, faces, point(i, lateral, dessus[i] + dy),
                  point(i + 1, lateral, dessus[i + 1] + dy), cote)
        # Lisse basse, le long des jambes sud.
        barre(sommets, faces, point(i, pied_sud - 0.15, massif[i] + 0.6),
              point(i + 1, pied_sud - 0.15, massif[i + 1] + 0.6), 0.12)
    return sommets, faces, lames


def plaquer(sommets, face):
    """UV par face, sur les deux axes du monde les moins alignés avec sa
       normale. La projection unique que portait la première version dégénérait
       sur toute face parallèle à elle, d'où l'aplat brun."""
    a, b, c = (sommets[k] for k in face[:3])
    u = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
    v = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
    n = (abs(u[1] * v[2] - u[2] * v[1]), abs(u[2] * v[0] - u[0] * v[2]),
         abs(u[0] * v[1] - u[1] * v[0]))
    # Vue de dessus, V suit X : le tablier court d'est en ouest, ses lames en travers.
    axes = (1, 2) if n[0] >= max(n[1], n[2]) else ((2, 0) if n[1] >= n[2] else (0, 1))
    return [(sommets[k][axes[0]] / TUILE_M, sommets[k][axes[1]] / TUILE_M) for k in face]


def ecrire_ac(chemin, sommets, faces, nom, lames):
    """lames : nombre de faces, en tête de liste, qui portent le platelage. Les
       pièces de charpente prennent la teinte unie d'une lame, une par pièce :
       le platelage les rayait en travers."""
    with open(chemin, "w", encoding="utf-8") as f:
        f.write("AC3Db\n")
        f.write("MATERIAL \"bois\" rgb 1 1 1 amb 1 1 1 emis 0 0 0 "
                "spec 0.1 0.1 0.1 shi 16 trans 0\n")
        f.write(f"OBJECT world\nkids 1\nOBJECT poly\nname \"{nom}\"\n")
        f.write(f"texture \"{TEXTURE}\"\n")
        f.write(f"numvert {len(sommets)}\n")
        for x, y, z in sommets:
            f.write(f"{x:.4f} {y:.4f} {z:.4f}\n")
        f.write(f"numsurf {len(faces)}\n")
        for rang, face in enumerate(faces):
            piece = (rang - lames) // 6
            uv = (plaquer(sommets, face) if rang < lames
                  else [(0.5, (piece % 4 + 0.45) / 4)] * len(face))
            f.write("SURF 0x30\nmat 0\n")
            f.write(f"refs {len(face)}\n")
            for k, (u, v) in zip(face, uv):
                f.write(f"{k} {u:.4f} {v:.4f}\n")
        f.write("kids 0\n")


def main():
    axe_m = AXE_TABLIER
    sommets, faces, lames = construire(axe_m)

    ecart_x = 0.5 * (min(x for x, _, _ in sommets) + max(x for x, _, _ in sommets))
    ecart_z = 0.5 * (min(z for _, _, z in sommets) + max(z for _, _, z in sommets))
    sommets = [(x - ecart_x, y, z - ecart_z) for x, y, z in sommets]
    centre = lon_lat(ecart_x, ecart_z)

    SORTIE.mkdir(parents=True, exist_ok=True)
    taille = ecrire_texture(SORTIE / TEXTURE)
    chemin = SORTIE / "passerelle.ac"
    ecrire_ac(chemin, sommets, faces, "passerelle", lames)
    longueur = sum(math.hypot(axe_m[i + 1][0] - axe_m[i][0], axe_m[i + 1][1] - axe_m[i][1])
                   for i in range(len(axe_m) - 1))
    print(f"[passerelle] {TEXTURE} : {taille[0]}x{taille[1]}")
    print(f"[passerelle] {chemin.name} : {len(sommets)} sommets, {len(faces)} faces, "
          f"{chemin.stat().st_size / 1024:.0f} ko")
    print(f"[passerelle] {longueur:.0f} m de long, {LARGEUR_M} m de large, "
          f"platelage de {DESSUS_QUAI_M} a {DESSUS_TOUR_M} m")
    print(f"\n[monuments.txt] ligne a ecrire :\n")
    print(f"{centre[0]:.6f} {centre[1]:.6f} 0.0 0 1 1 0 capbreton/passerelle.ac "
          f"Passerelle de l'estacade\n")


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        print(f"[erreur] {err}", file=sys.stderr)
        sys.exit(1)

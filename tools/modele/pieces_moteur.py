"""
pieces_moteur.py
Pièces ajoutées au modèle libre autour du moteur, d'après des photos : berceau
de la turbine, plancher, caisson, amortisseurs, conduit vers le toit et tuyaux
derrière la cabine. Appelé par recaler_cellule.py.

Elles prennent la couleur de la livrée ou le noir de l'atlas.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import numpy as np

from cadres import NOIR

# Quatre coins d'une facette déjà dépliée dans l'atlas.
CLAIR = [(0.476246, 0.512295), (0.531323, 0.488365), (0.531426, 0.488681), (0.476349, 0.512610)]

# Berceau, côté gauche : coins du cadre, puis attaches de la turbine.
COIN_AVANT, COIN_ARRIERE = (-1.42, 0.095, 0.445), (-0.55, -0.015, 0.30)
# Attaches sur la turbine (turbine.py).
ATTACHE_AVANT, ATTACHE_ARRIERE = (-1.25, 0.370, 0.185), (-0.43, 0.295, 0.03)
MILIEU = (-0.92, 0.03, 0.36)
TUBES = [(COIN_AVANT, ATTACHE_AVANT), (ATTACHE_AVANT, COIN_ARRIERE),
         (MILIEU, ATTACHE_ARRIERE), (ATTACHE_ARRIERE, COIN_ARRIERE)]
RAYON_TUBE = 0.013

# Caisson entre le mât et la turbine, vu de gauche (x, y).
CAISSON = [(-1.90, 0.11), (-1.58, 0.11), (-1.58, 0.17), (-1.69, 0.335), (-1.71, 0.35), (-1.88, 0.35), (-1.90, 0.33)]
CAISSON_Z = (-0.02, 0.175)
BOUCHON = (-1.65, 0.165)

# Conduit de la turbine au toit, à droite : gaine noire, tube peint, gaine noire.
MANCHON_BAS = [(-0.29, 0.38, -0.09), (-0.36, 0.27, -0.20), (-0.55, 0.185, -0.30), (-0.85, 0.155, -0.36),
               (-1.12, 0.15, -0.43), (-1.38, 0.140, -0.499), (-1.53, 0.18, -0.46), (-1.70, 0.31, -0.39)]
CONDUIT_MILIEU = [(-1.68, 0.294, -0.398), (-1.80, 0.38, -0.36), (-1.95, 0.435, -0.33),
                  (-2.15, 0.455, -0.30), (-2.40, 0.45, -0.27)]
MANCHON_HAUT = [(-2.38, 0.452, -0.272), (-2.55, 0.435, -0.26), (-2.70, 0.40, -0.25), (-2.85, 0.35, -0.24)]
RAYON_CONDUIT = 0.036

# Tuyaux entre la cabine et le réservoir, du plancher au pied du mât.
TUYAUX = [[(-2.74, -1.05, z), (-2.66, -0.62, z), (-2.56, -0.25, z), (-2.45, 0.03, z),
           (-2.34, 0.095, 0.85 * z), (-2.20, 0.11, 0.45 * z)] for z in (-0.38, -0.345, 0.36)]
TUYAUX += [[(-2.73, -1.05, z), (-2.65, -0.62, z), (-2.58, -0.33, z),
            (-2.52, -0.12, z), (-2.42, 0.06, z), (-2.30, 0.10, z),
            (-2.18, 0.12, z)] for z in (-0.05, 0.04)]
RAYON_TUYAU = 0.011


def anneaux(centres, rayons, cotes=12, bouts=False):
    """Peau tendue sur des cercles posés le long d'une ligne."""
    c = np.array(centres, float)
    r = np.broadcast_to(rayons, len(c))
    axes = np.gradient(c, axis=0)
    axes /= np.linalg.norm(axes, axis=1, keepdims=True)
    u = np.cross(axes[0], (0.0, 1.0, 0.0) if abs(axes[0][1]) < 0.9 else (1.0, 0.0, 0.0))
    t = np.arange(cotes) * 2.0 * np.pi / cotes
    points = []
    for centre, axe, rayon in zip(c, axes, r):
        # Le repère du cercle suit la ligne sans tourner sur lui-même.
        u = u - np.dot(u, axe) * axe
        u /= np.linalg.norm(u)
        v = np.cross(axe, u)
        points.append(centre + rayon * (np.cos(t)[:, None] * u + np.sin(t)[:, None] * v))
    faces = [(i * cotes + k, i * cotes + (k + 1) % cotes, (i + 1) * cotes + (k + 1) % cotes,
              (i + 1) * cotes + k) for i in range(len(c) - 1) for k in range(cotes)]
    if bouts:
        fin = (len(c) - 1) * cotes
        faces += [tuple(range(cotes - 1, -1, -1)), tuple(range(fin, fin + cotes))]
    return np.concatenate(points), faces


def courbe(points, pas=0.02):
    """Ligne lisse passant par les points (Catmull-Rom)."""
    p = np.array(points, float)
    p = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    ligne = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        n = max(2, round(np.linalg.norm(c - b) / pas))
        t = np.arange(n)[:, None] / n
        ligne.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                            + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate([*ligne, p[-2:-1]])


def souple(points):
    """Gaine annelée."""
    ligne = courbe(points, 0.012)
    return anneaux(ligne, RAYON_CONDUIT + 0.004 + 0.003 * (np.arange(len(ligne)) % 2))


def amortisseur(cote):
    """Jambe du train : tige en haut, corps plus gros en bas."""
    x, z = -1.45, 0.47 * cote
    y = [0.06, -0.55, -0.56, -0.93, -0.94, -1.07]
    return anneaux([(x, v, z) for v in y], [0.012, 0.012, 0.024, 0.024, 0.014, 0.014], bouts=True)


def berceau():
    segments = [(ATTACHE_AVANT, (*ATTACHE_AVANT[:2], -ATTACHE_AVANT[2])),
                (ATTACHE_ARRIERE, (*ATTACHE_ARRIERE[:2], -ATTACHE_ARRIERE[2]))]
    for cote in (1.0, -1.0):
        segments += [tuple((x, y, cote * z) for x, y, z in s) for s in TUBES]
    return [anneaux(s, RAYON_TUBE) for s in segments]


def plancher():
    """Plaque posée juste sous les tubes du cadre."""
    haut = np.array([(-1.31, 0.070, 0.425), (-0.54, -0.035, 0.295),
                     (-0.54, -0.035, -0.295), (-1.31, 0.070, -0.425)])
    faces = [(0, 1, 2, 3), (7, 6, 5, 4)]
    faces += [(k, k + 4, (k + 1) % 4 + 4, (k + 1) % 4) for k in range(4)]
    return np.concatenate([haut, haut - (0.0, 0.008, 0.0)]), faces


def caisson():
    """Boîte au profil CAISSON, avec un rebord."""
    c, (z0, z1) = np.array(CAISSON), CAISSON_Z
    n, centre = len(c), c.mean(0)
    etages = [(z0, 0.94), (z0 + 0.01, 1.0), (z1 - 0.035, 1.0), (z1 - 0.034, 1.04), (z1 - 0.022, 1.04),
              (z1 - 0.021, 1.0), (z1 - 0.01, 1.0), (z1, 0.94)]
    p = np.concatenate([np.column_stack([centre + e * (c - centre), np.full(n, z)]) for z, e in etages])
    faces = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k)
             for i in range(len(etages) - 1) for k in range(n)]
    fin = (len(etages) - 1) * n
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(fin, fin + n))]
    return p, faces


def bouchon():
    """Bouchon du caisson."""
    z = CAISSON_Z[1]
    return anneaux([(*BOUCHON, z + d) for d in (-0.01, 0.012, 0.013, 0.028)],
                   [0.030, 0.030, 0.022, 0.022], bouts=True)


def objet(nom, morceaux, uv, image="texture.png"):
    """Texte d'un objet AC3D."""
    points, surfaces, base = [], [], 0
    for p, faces in morceaux:
        points += [f"{x:.6f} {y:.6f} {z:.6f}" for x, y, z in p]
        for f in faces:
            surfaces += ["SURF 0X10", "mat 0", f"refs {len(f)}"]
            surfaces += [f"{base + k} {uv[min(i, 3)][0]} {uv[min(i, 3)][1]}" for i, k in enumerate(f)]
        base += len(p)
    n = sum(len(f) for _, f in morceaux)
    return ["OBJECT poly", f'name "{nom}"', "crease 40.0", f'texture "{image}"',
            f"numvert {len(points)}", *points, f"numsurf {n}", *surfaces, "kids 0"]


def objets():
    claires = [*berceau(), caisson(), bouchon(), amortisseur(1.0), amortisseur(-1.0),
               anneaux(courbe(CONDUIT_MILIEU, 0.03), RAYON_CONDUIT)]
    sombres = [plancher(), souple(MANCHON_BAS), souple(MANCHON_HAUT),
               *(anneaux(courbe(t, 0.06), RAYON_TUYAU, cotes=8) for t in TUYAUX)]
    return [objet("pieces-claires", claires, CLAIR), objet("pieces-sombres", sombres, [NOIR] * 4)]


def verifier():
    """Volume positif : les faces regardent dehors, sinon le moteur les cache."""
    for p, faces in [anneaux([(0, 0, 0), (1, 2, 3)], 0.1, bouts=True), amortisseur(1.0),
 plancher(), caisson()]:
        volume = sum(np.dot(p[f[0]], np.cross(p[f[k]], p[f[k + 1]]))
                     for f in faces for k in range(1, len(f) - 1))
        assert volume > 0
    print("pièces : faces bien orientées")


if __name__ == "__main__":
    verifier()

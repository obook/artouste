"""
peau.py
Trouve la surface d'un objet du .ac, pour poser une pièce dessus.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import numpy as np


class Peau:
    """Surface extérieure d'un objet, d'un côté de l'appareil (cote : 1 ou -1 selon z)."""

    def __init__(self, texte, nom, cote):
        self.cote = cote
        bloc = next(b for b in texte.split("OBJECT poly") if f'name "{nom}"' in b).split("\n")
        debut = next(i for i, ligne in enumerate(bloc) if ligne.startswith("numvert"))
        nombre = int(bloc[debut].split()[1])
        points = np.array([ligne.split()[:3] for ligne in bloc[debut + 1:debut + 1 + nombre]],
                          float)
        self.triangles = []
        for i, ligne in enumerate(bloc):
            if ligne.startswith("refs"):
                n = int(ligne.split()[1])
                coins = [int(c.split()[0]) for c in bloc[i + 1:i + 1 + n]]
                self.triangles += [points[[coins[0], coins[k], coins[k + 1]]]
                                   for k in range(1, n - 1)]

    def couvre(self, x, y):
        """Vrai si l'objet a une surface en (x, y)."""
        return self.chercher(x, y) is not None

    def trouver(self, x, y):
        """Point le plus à l'extérieur en (x, y) et sa normale."""
        trouve = self.chercher(x, y)
        assert trouve is not None and trouve[0][2] * self.cote > 0, f"rien en {x:.3f} {y:.3f}"
        return trouve

    def chercher(self, x, y):
        """Comme trouver, mais None s'il n'y a rien."""
        trouve = None
        for a, b, c in self.triangles:
            base = np.array([b - a, c - a])[:, :2].T
            if abs(np.linalg.det(base)) < 1e-9:
                continue
            s, t = np.linalg.solve(base, np.array([x, y]) - a[:2])
            if min(s, t) < -1e-6 or s + t > 1 + 1e-6:
                continue
            point = a + s * (b - a) + t * (c - a)
            if trouve is None or point[2] * self.cote > trouve[0][2] * self.cote:
                normale = np.cross(b - a, c - a)
                normale *= np.sign(normale[2]) * self.cote / np.linalg.norm(normale)
                trouve = point, normale
        return trouve

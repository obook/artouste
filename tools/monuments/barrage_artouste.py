#!/usr/bin/env python3
"""
Nom du fichier : barrage_artouste.py
Description : Barrage du lac d'Artouste, son mur ouest et le niveau du lac.
Auteur : O. Booklage
Date : Décembre 2026
Licence : GPL v2

Le relief a été levé lac presque vide (1957 m) et la crête du barrage est plus étroite
que sa maille. Ce script construit les deux murs et écrit plans_eau.txt : la nappe au
niveau de la photo aérienne, et les bandes où le relief est raboté sous les murs.

Tracé, altitudes et talus sont mesurés sur le LiDAR HD. L'aspect du parement et le
garde-corps sont supposés.

Données : IGN Géoplateforme (LiDAR HD), Licence Ouverte Etalab 2.0.

Usage : tools/.venv/bin/python tools/monuments/barrage_artouste.py
Sorties : assets/models/monuments/artouste/ et assets/terrain/ossau/plans_eau.txt
"""

import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

RACINE = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RACINE / "tools"))
from lidar.gltf import ecrire_glb
from lidar.services import COUCHE_MNS, COUCHE_MNT, telecharger_relief

LON, LAT = -0.3331, 42.8627      # origine du modèle
M_LAT = 111200.0
M_LON = 111320.0 * math.cos(math.radians(LAT))
SORTIE = RACINE / "assets" / "models" / "monuments" / "artouste"
PLANS = RACINE / "assets" / "terrain" / "ossau" / "plans_eau.txt"

BASE = 1940.0                    # altitude du zéro du modèle
NIVEAU = 1984.5                  # lac de la photo aérienne : altitude médiane de la rive
CRETE = 1990.6
DEMI = 1.7                       # demi-largeur de la crête
# Axe de l'arc : z (sud) en fonction de x (est), polynôme calé sur la crête.
ARC = np.poly1d([7.08794689e-07, -2.42760394e-03, 2.75709224e-01, 8.07249641e+01])
ARC_X = (-77.0, 56.0)
# Mur ouest, droit : ses deux bouts relevés sur la photo.
MUR = ((-194.0, 126.5), (-161.0, 77.5))
TEINTE_EAU = (0.115, 0.170, 0.180)

# Texture : 32 m de parement sur 40 m de haut, puis dessus de crête, puis métal.
PX_M = 32
L_IMG, H_FACE, H_DALLE, H_METAL = 32 * PX_M, 40 * PX_M, 128, 32
H_IMG = H_FACE + H_DALLE + H_METAL


def talus(prof):
    """Distance à l'axe du parement aval à une profondeur sous la crête."""
    return DEMI + max(0.0, prof - 3.0) / 1.15


def texture():
    """Béton à joints de coulée, coulures sombres sous la crête, dalle et métal."""
    rng = np.random.default_rng(7)

    def bruit(h, w, sigma, force):
        b = ndimage.gaussian_filter(rng.normal(0, 1, (h, w)), sigma, mode="wrap")
        return force * b / b.std()

    face = np.full((H_FACE, L_IMG), 150.0)
    face += bruit(H_FACE, L_IMG, 1.0, 4) + bruit(H_FACE, L_IMG, 24, 7)
    face += bruit(H_FACE, L_IMG, (120, 3), 7)
    for y in range(0, H_FACE, int(1.5 * PX_M)):
        face[y:y + 2] -= 26
    for x in range(0, L_IMG, 8 * PX_M):
        face[:, x:x + 3] -= 34
    haut = np.linspace(1, 0, 5 * PX_M)[:, None]
    face[:5 * PX_M] -= 22 * haut * (bruit(5 * PX_M, L_IMG, (60, 5), 1) > 0.2)
    dalle = 176 + bruit(H_DALLE, L_IMG, 1.2, 6) + bruit(H_DALLE, L_IMG, 16, 6)
    metal = np.full((H_METAL, L_IMG), 105.0)
    gris = np.concatenate([face, dalle, metal])[..., None]
    rgb = np.clip(gris * np.array([1.0, 0.97, 0.91]), 0, 255).astype(np.uint8)
    return Image.fromarray(rgb).filter(ImageFilter.GaussianBlur(0.4))


class Maillage:
    """Quadrilatères à normale plate."""

    def __init__(self):
        self.p, self.n, self.uv, self.i = [], [], [], []

    def quad(self, pts, uvs, vers):
        """pts : quatre (x, altitude, z). vers : direction approchée de la face."""
        q = [np.array((x, y - BASE, z), float) for x, y, z in pts]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        norme = np.linalg.norm(n)
        if norme < 1e-9:
            return
        n /= norme
        ordre = (0, 1, 2, 0, 2, 3)
        if np.dot(n, vers) < 0:
            n, ordre = -n, (0, 2, 1, 0, 3, 2)
        k = len(self.p)
        self.p += q
        self.n += [n] * 4
        self.uv += uvs
        self.i += [k + o for o in ordre]

    def boite(self, a, b, demi, y0, y1, v):
        """Barre de section carrée entre deux points du plan (x, z)."""
        d = np.array(b, float) - a
        long = np.linalg.norm(d)
        c = np.array((-d[1], d[0])) / long * demi
        uv = [(0, v), (long / 32, v), (long / 32, v), (0, v)]
        for s in (1, -1):
            pa, pb = np.array(a) + s * c, np.array(b) + s * c
            self.quad([(pa[0], y0, pa[1]), (pb[0], y0, pb[1]), (pb[0], y1, pb[1]),
                       (pa[0], y1, pa[1])], uv, (s * c[0], 0, s * c[1]))
        g, h = np.array(a) + c, np.array(a) - c
        g2, h2 = np.array(b) + c, np.array(b) - c
        self.quad([(g[0], y1, g[1]), (g2[0], y1, g2[1]), (h2[0], y1, h2[1]), (h[0], y1, h[1])],
                  uv, (0, 1, 0))


def v_face(prof):
    return min(prof * PX_M, H_FACE - 2) / H_IMG


V_DALLE = (H_FACE + 8) / H_IMG, (H_FACE + H_DALLE - 8) / H_IMG
V_METAL = (H_FACE + H_DALLE + H_METAL / 2) / H_IMG


def mur(m, axe, aval, crete, fond, demi, pente):
    """Mur le long d'un axe : points (x, z) et normales vers l'aval. pente(prof) rend la
       distance du parement aval à l'axe."""
    long = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(axe, axis=0), axis=1))])
    profs = [0.0, 3.0] + list(np.arange(6.0, fond + 0.1, 3.0))

    def pt(i, d, y):
        return axe[i][0] + d * aval[i][0], y, axe[i][1] + d * aval[i][1]

    for i in range(len(axe) - 1):
        u0, u1 = long[i] / 32, long[i + 1] / 32
        n = np.array((aval[i][0], 0.0, aval[i][1]))
        # Crête, légèrement débordante.
        b = demi + 0.15
        m.quad([pt(i, -b, crete), pt(i + 1, -b, crete), pt(i + 1, b, crete), pt(i, b, crete)],
               [(u0, V_DALLE[0]), (u1, V_DALLE[0]), (u1, V_DALLE[1]), (u0, V_DALLE[1])], (0, 1, 0))
        for s in (-b, b):
            m.quad([pt(i, s, crete), pt(i + 1, s, crete), pt(i + 1, s, crete - 0.45),
                    pt(i, s, crete - 0.45)],
                   [(u0, V_DALLE[0]), (u1, V_DALLE[0]), (u1, V_DALLE[0] + 0.01),
                    (u0, V_DALLE[0] + 0.01)], n * s)
        # Parement amont, vertical.
        m.quad([pt(i, -demi, crete), pt(i + 1, -demi, crete), pt(i + 1, -demi, crete - fond),
                pt(i, -demi, crete - fond)],
               [(u0, 0), (u1, 0), (u1, v_face(fond)), (u0, v_face(fond))], -n)
        # Parement aval, vertical puis en talus.
        for a, c in zip(profs, profs[1:]):
            m.quad([pt(i, pente(a), crete - a), pt(i + 1, pente(a), crete - a),
                    pt(i + 1, pente(c), crete - c), pt(i, pente(c), crete - c)],
                   [(u0, v_face(a)), (u1, v_face(a)), (u1, v_face(c)), (u0, v_face(c))],
                   n + np.array((0, 0.5, 0)))
        # Garde-corps des deux côtés : deux lisses.
        for s in (-demi, demi):
            p, q = pt(i, s, 0), pt(i + 1, s, 0)
            for y in (0.55, 1.05):
                m.boite((p[0], p[2]), (q[0], q[2]), 0.04, crete + y - 0.04, crete + y + 0.04, V_METAL)
    # Bouts fermés.
    for i, sens in ((0, -1), (len(axe) - 1, 1)):
        t = np.array((-aval[i][1], 0.0, aval[i][0])) * -sens
        for a, c in zip(profs, profs[1:]):
            m.quad([pt(i, -demi, crete - a), pt(i, pente(a), crete - a), pt(i, pente(c), crete - c),
                    pt(i, -demi, crete - c)],
                   [(0, v_face(a)), (0.1, v_face(a)), (0.1, v_face(c)), (0, v_face(c))], t)
    # Poteaux du garde-corps, tous les 2,5 m.
    for d in np.arange(0, long[-1], 2.5):
        i = min(int(np.searchsorted(long, d, "right")) - 1, len(axe) - 2)
        f = (d - long[i]) / (long[i + 1] - long[i])
        c, n = axe[i] + f * (axe[i + 1] - axe[i]), aval[i]
        for s in (-demi, demi):
            p = c + s * n
            m.boite((p[0] - 0.04, p[1]), (p[0] + 0.04, p[1]), 0.04, crete, crete + 1.1, V_METAL)


def geo(x, z):
    return LON + x / M_LON, LAT - z / M_LAT


class Releve:
    """Altitudes du LiDAR à 1 m, en coordonnées du modèle."""

    def __init__(self, couche, x0, z0, x1, z1):
        self.x0, self.z0 = x0, z0
        g, h = geo(x0, z1), geo(x1, z0)
        self.a = telecharger_relief(couche, (g[1], g[0], h[1], h[0]), x1 - x0, z1 - z0)

    def __call__(self, x, z):
        return float(ndimage.map_coordinates(self.a, [[z - self.z0 - 0.5], [x - self.x0 - 0.5]],
                                             order=1, mode="nearest")[0])


def ligne(a, b, alt):
    (o1, l1), (o2, l2) = geo(*a), geo(*b)
    return f"{o1:.6f} {l1:.6f} {o2:.6f} {l2:.6f} {alt:.1f}"


def main():
    m = Maillage()
    sol = Releve(COUCHE_MNS, -230, -80, 130, 160)

    xs = np.linspace(*ARC_X, 46)
    axe = np.array([(x, ARC(x + 130) - 80) for x in xs])
    pente = np.arctan(np.polyder(ARC)(xs + 130))
    aval = np.stack([np.sin(pente), -np.cos(pente)], axis=1)
    mur(m, axe, aval, CRETE, 39.0, DEMI, talus)

    # Mur ouest : l'aval est au nord-ouest.
    a, b = np.array(MUR[0]), np.array(MUR[1])
    t = (b - a) / np.linalg.norm(b - a)
    axe2 = np.array([a + f * (b - a) for f in np.linspace(0, 1, 16)])
    aval2 = np.array([(t[1], -t[0])] * 16)
    crete2 = float(np.median([max(sol(*(p + d * aval2[0])) for d in np.arange(-3, 3.1, 0.5))
                              for p in axe2[2:-2]]))
    print(f"[barrage] mur ouest : crête à {crete2:.1f} m, {np.linalg.norm(b - a):.0f} m de long")
    mur(m, axe2, aval2, crete2, 18.0, 1.3, lambda p: 1.3 + max(0.0, p - 2.0) * 0.15)

    SORTIE.mkdir(parents=True, exist_ok=True)
    texture().save(SORTIE / "barrage.jpg", quality=90)
    ecrire_glb(SORTIE / "barrage.glb", np.array(m.p), np.array(m.n), np.array(m.uv),
               np.array(m.i), "barrage.jpg", "barrage")
    # Le moteur centre le modèle sur son emprise et pose son point le plus bas.
    p = np.array(m.p)
    centre = (p.min(axis=0) + p.max(axis=0)) / 2
    lon, lat = geo(centre[0], centre[2])
    print(f"[barrage] {len(m.i) // 3} triangles, à reporter dans monuments.txt :")
    print(f"{lon:.6f} {lat:.6f} {p[:, 1].min() + BASE:.1f} 0 1 1 0 artouste/barrage.glb "
          "Barrage d'Artouste")

    # Lac : emprise sous le niveau, reliée au centre.
    x0, z0, x1, z1 = -370, -200, 540, 1140
    lac = Releve(COUCHE_MNT, x0, z0, x1, z1).a
    etiquettes, _ = ndimage.label(lac < NIVEAU)
    eau = etiquettes == etiquettes[600 - z0, 80 - x0]
    print(f"[barrage] lac : {eau.sum() / 1e4:.1f} ha à {NIVEAU} m")

    out = ["# Lac d'Artouste, écrit par tools/monuments/barrage_artouste.py.",
           "# Le relief a été levé lac presque vide : la nappe est posée au niveau de la photo.",
           "# Voir render/terrain/PlansEau.hpp pour le format.",
           "eau " + " ".join(f"{c:.3f}" for c in TEINTE_EAU)]
    out += [ligne(p - 0.8 * n, (p[0], 14.0), NIVEAU) for p, n in zip(axe[::3], aval[::3])]
    out += [ligne((95.0, axe[-1][1] + 1.0), (95.0, 14.0), NIVEAU), "eau "
            + " ".join(f"{c:.3f}" for c in TEINTE_EAU)]
    for z in list(range(12, 1080, 12)):
        colonnes = np.nonzero(eau[max(0, z - 14 - z0):z + 14 - z0].any(axis=0))[0]
        if len(colonnes) == 0:
            continue
        g, d = colonnes[0] + x0 - 10.0, colonnes[-1] + x0 + 10.0
        # Au nord du mur ouest, la nappe s'arrête dans l'épaisseur du mur.
        if z < b[1]:
            g = max(g, b[0] - 5.0)
        elif z < a[1]:
            g = max(g, a[0] + (z - a[1]) / (b[1] - a[1]) * (b[0] - a[0]))
        out.append(ligne((g, z), (d, z), NIVEAU))

    # Rabot : sous le barrage, jusqu'au pied du talus où le sol reprend.
    out.append("rabot")
    for p, n in zip(axe[::2], aval[::2]):
        pied = DEMI
        for prof in np.arange(4.0, 36.0, 0.5):
            if sol(*(p + talus(prof) * n)) > CRETE - prof + 1.5:
                break
            pied = talus(prof)
        bas = CRETE - 3.0 - (pied - DEMI) * 1.15 - 0.6
        out.append(ligne(p - 7.0 * n, p + pied * n, bas))
    out.append("rabot")
    out += [ligne(p - 12.0 * n, p + 4.0 * n, NIVEAU - 2.0) for p, n in zip(axe2[::3], aval2[::3])]
    PLANS.write_text("\n".join(out) + "\n", encoding="utf-8")

    # La nappe ne doit déborder sur aucun creux en dehors du lac.
    for x, z in ((95.0, axe[-1][1] + 1.0), (80.0, -15.0), (b[0] - 5.0, b[1] - 6.0)):
        print(f"[barrage] sol au bord de la nappe ({x:.0f}, {z:.0f}) : {sol(x, z):.1f} m")
    print(f"[barrage] {PLANS.relative_to(RACINE)} : {len(out)} lignes")


if __name__ == "__main__":
    main()

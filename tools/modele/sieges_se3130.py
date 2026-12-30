#!/usr/bin/env python3
"""
sieges_se3130.py
Construit sous Blender les sièges du modèle libre (alouette.ac) et les exporte
en .glb : deux sièges à armature tubulaire, la banquette arrière à trois places
et les ceintures. D'après des photos d'appareils réels ; les cotes suivent les
pilotes et la cabine du modèle FlightGear, dans son repère : x vers la queue,
y vers le haut, droite du pilote vers -z.

Deux objets : "sieges", et "harnais" (dossier et bretelles du pilote, que le
moteur cache en vue cockpit parce que la caméra est juste devant).

Usage (depuis la racine du dépôt) :
    blender -b --factory-startup -P tools/modele/sieges_se3130.py -- \\
        assets/models/Alouette-II/Models/Interior/sieges-se3130.glb

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import math
import os
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planche_se3130 as P  # noqa: E402

V = Vector

# Atlas : deux carrés de tissu en haut (assise, dossier), les aplats en bas.
TAILLE = 1024
TEINTES = {"tissu": (112, 108, 98), "lisere": (112, 28, 26), "sangle": (66, 62, 66),
           "metal": (150, 150, 150), "lunette": (18, 18, 19), "noir": (6, 6, 6),
           "peinture": (66, 69, 52)}
NOMS = list(TEINTES)
REGIONS = {"assise": (0.0, 0.5), "dossier": (0.5, 0.5)}  # coin bas gauche, côté 0,5


def aplat(nom):
    return ((NOMS.index(nom) + 0.5) / len(NOMS), 0.25)


P.aplat = aplat  # les pièces reprises de la planche prennent leurs teintes ici

PLANCHER = -0.875
# Sièges avant : milieu (z), demi-largeur, dessus de l'assise (avant, arrière)
# et devant du dossier (bas, haut), en (x, y). Le bord intérieur laisse passer
# le levier de pas collectif, à z = 0,19.
SIEGE_Z, SIEGE_DEMI = 0.365, 0.160
# Assise à 38 cm du plancher et dossier au ras de la ceinture, d'après des photos.
ASSISE = ((-4.110, -0.492), (-3.600, -0.570))
DOSSIER = ((-3.580, -0.550), (-3.455, -0.060))
EPAISSEUR = 0.070
# Banquette : trois places, même principe.
BANC_Z, BANC_DEMI = (-0.390, 0.0, 0.390), 0.190
BANC_ASSISE = ((-3.290, -0.540), (-2.900, -0.565))
BANC_DOSSIER = ((-2.945, -0.560), (-2.800, -0.050))

# Passage de la sangle ventrale, relevé sur general_pilot.ac : z, puis avance
# des deux bords depuis HANCHE. Repère du pilote, posé à PILOTE.
PILOTE = (-3.97159, -0.42200)  # PILOT_OFFSET dans LoadedHelicopterDetail.hpp
PILOTE_Z = 0.3500
HANCHE = (0.33, -0.10)
VERS_AVANT = V((-0.64, 0.77, 0.0)).normalized()
VERS_HAUT = V((0.77, 0.64, 0.0)).normalized()
VENTRALE = [(-0.167, 0.199, 0.133), (-0.133, 0.237, 0.190), (-0.100, 0.252, 0.235),
            (-0.067, 0.257, 0.274), (-0.033, 0.258, 0.274), (0.0, 0.260, 0.278),
            (0.033, 0.256, 0.278), (0.067, 0.252, 0.240), (0.100, 0.240, 0.211),
            (0.133, 0.211, 0.199), (0.167, 0.188, 0.151)]
SANGLE = 0.044  # largeur
BRETELLES_Z = (-0.082, 0.082)


def plan(a, b, z):
    """Repère d'un coussin dont la face va de a à b, en (x, y) : milieu, axe de
    largeur, axe de longueur, demi-longueur."""
    a, b = V((a[0], a[1], z)), V((b[0], b[1], z))
    return (a + b) / 2, V((0.0, 0.0, -1.0)), (b - a).normalized(), (b - a).length / 2


def coussin(p, a, b, z, demi, region, r=0.045, bombe=0.010):
    """Coussin bombé à bord rond et liseré ; sa face va de a à b."""
    milieu, eu, es, long_demi = plan(a, b, z)
    n = eu.cross(es)
    if n.x + n.y > 0.0 and region == "dossier" or n.y < 0.0 and region == "assise":
        n = -n
    e = EPAISSEUR / 2
    milieu = milieu - n * e
    contour = P.rectangle_arrondi(demi, long_demi, r, 6)
    x0, y0 = REGIONS[region]
    tissu = aplat("tissu")

    def uv(x, y):
        return (x0 + 0.5 * (0.5 + 0.47 * x / demi), y0 + 0.5 * (0.5 + 0.47 * y / long_demi))

    # Anneaux du centre vers le bord : part du contour, hauteur.
    anneaux = [(0.35, e + bombe), (0.70, e + 0.8 * bombe), (0.86, e + 0.3 * bombe)]
    for k in range(6):
        t = math.radians(18.0 * k)
        anneaux.append((0.90 + 0.10 * math.sin(t), e * math.cos(t)))
    anneaux += [(q, -h if h < e else -e) for q, h in reversed(anneaux[3:-1])]
    pos = lambda q, h, c: milieu + eu * c[0] * q + es * c[1] * q + n * h
    for face, (q, h) in ((1.0, anneaux[0]), (-1.0, anneaux[-1])):
        p.face([pos(q, h, c) for c in contour],
               [uv(c[0] * q, c[1] * q) if face > 0 else tissu for c in contour], n * face)
    for (qa, ha), (qb, hb) in zip(anneaux, anneaux[1:]):
        for c, d in zip(contour, contour[1:] + contour[:1]):
            quad = [pos(qa, ha, c), pos(qa, ha, d), pos(qb, hb, d), pos(qb, hb, c)]
            dessus = ha > 0.0
            m = (quad[0] + quad[2]) / 2 - milieu
            cote = eu * (c[0] + d[0]) + es * (c[1] + d[1])
            dehors = n * (qb - qa) * 40.0 * (1.0 if dessus else -1.0) + cote * abs(hb - ha) * 10.0
            p.face(quad, [uv(k[0] * q, k[1] * q) if dessus else tissu
                          for k, q in ((c, qa), (d, qa), (d, qb), (c, qb))],
                   dehors if dehors.length > 1e-9 else m)
    # Liseré : un jonc au bord de la face.
    bord = [pos(0.985, 0.55 * e, c) for c in contour]
    tube(p, bord + bord[:1], 0.0035, "lisere", 6)
    return milieu, n


def tube(p, points, rayon, teinte="lunette", n_seg=12):
    """Tube coudé : un tronçon par segment, prolongé pour fermer les coudes."""
    points = [V(q) for q in points]
    for a, b in zip(points, points[1:]):
        axe = (b - a).normalized()
        pied, longueur = a - axe * rayon * 0.4, (b - a).length + rayon * 0.8
        P.tige(p, pied, axe if abs(axe.z) < 0.99 else axe + V((1e-3, 1e-3, 0.0)), longueur,
               [(0.0, rayon), (1.0, rayon)], teinte, n_seg=n_seg)


def ruban(p, bords, teinte="sangle", epaisseur=0.0025):
    """Sangle : bande entre deux lignes de points (gauche, droite), vue des deux
    côtés. 'bords' donne pour chaque section (gauche, droite, normale)."""
    c = aplat(teinte)
    for (a, b, n), (d, e, m) in zip(bords, bords[1:]):
        for signe in (1.0, -1.0):
            h, k = n * epaisseur / 2 * signe, m * epaisseur / 2 * signe
            p.face([a + h, b + h, e + k, d + k], [c] * 4, (n + m) * signe)


def sangle_plate(p, points, largeur=SANGLE, axe=(0.0, 0.0, 1.0), dessus=(0.0, 1.0, 0.0)):
    """Sangle le long de 'points', sa largeur selon 'axe'."""
    points, axe = [V(q) for q in points], V(axe)
    bords = []
    for i, q in enumerate(points):
        t = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        n = t.cross(axe).normalized()
        if n.dot(V(dessus)) < 0.0:
            n = -n
        bords.append((q - axe * largeur / 2, q + axe * largeur / 2, n))
    ruban(p, bords)


def boucle(p, centre, n, eu, a=0.026, b=0.030):
    """Boucle métallique à ouverture rapide."""
    n, eu = V(n).normalized(), V(eu).normalized()
    es = n.cross(eu)
    P.boite_arrondie(p, centre, n, eu, es, a, b, 0.006, 0.002, 0.009, -0.002, teinte="metal")
    P.boite_arrondie(p, centre, n, eu, es, 0.6 * a, 0.35 * b, 0.004, 0.001, 0.012, 0.0,
                     teinte="lunette")


def siege(p, harnais, z):
    """Un siège avant, sa ceinture ventrale et ses bretelles."""
    coussin(p, *ASSISE, z, SIEGE_DEMI, "assise")
    coussin(harnais, *DOSSIER, z, SIEGE_DEMI, "dossier", r=0.070)
    r = 0.011
    sol = PLANCHER + r
    (xa, ya), (xb, yb) = ASSISE
    (xc, yc), (xd, yd) = DOSSIER
    ya, yb = ya - EPAISSEUR - r, yb - EPAISSEUR - r  # sous le coussin
    xd2, xc2 = xd + EPAISSEUR + r, xc + EPAISSEUR + r  # derrière le dossier
    for cote in (z - SIEGE_DEMI + 0.018, z + SIEGE_DEMI - 0.018):
        tube(p, [(xa + 0.03, ya, cote), (xa + 0.01, sol, cote), (xb + 0.13, sol, cote),
                 (xc2, yc - 0.03, cote), (xd2, yd - 0.05, cote)], r)
        tube(p, [(xa + 0.03, ya, cote), (xb + 0.02, yb, cote), (xc2, yc - 0.03, cote)], r)
        tube(p, [(xa + 0.20, ya - 0.02, cote), (xb - 0.06, sol, cote)], 0.008)
    g, d = z - SIEGE_DEMI + 0.018, z + SIEGE_DEMI - 0.018
    for x, y in ((xa + 0.03, ya), (xb + 0.02, yb), (xa + 0.01, sol), (xb + 0.13, sol),
                 (xd2, yd - 0.05), ((xc2 + xd2) / 2, (yc + yd) / 2)):
        tube(p, [(x, y, g), (x, y, d)], r if y != sol else 0.009)

    zp = math.copysign(PILOTE_Z, z)
    # Ventrale : du longeron au corps, d'un côté à l'autre.
    base = V((PILOTE[0] + HANCHE[0], PILOTE[1] + HANCHE[1], zp))
    ancrage = V((xb + 0.02, yb + 0.02, 0.0))
    bords = []
    for q, bas, haut in VENTRALE:
        c = base + V((0.0, 0.0, q))
        bords.append((c - VERS_HAUT * SANGLE / 2 + VERS_AVANT * (bas + 0.006),
                      c + VERS_HAUT * SANGLE / 2 + VERS_AVANT * (haut + 0.006),
                      (VERS_AVANT + V((0.0, 0.0, 3.0 * q))).normalized()))
    for bout, signe in ((0, -1.0), (-1, 1.0)):
        a = V((ancrage.x, ancrage.y, z + signe * (SIEGE_DEMI + 0.004)))
        section = (a - VERS_HAUT * SANGLE / 2, a + VERS_HAUT * SANGLE / 2, V((0.0, 0.0, signe)))
        bords.insert(0, section) if bout == 0 else bords.append(section)
    ruban(p, bords)
    boucle(p, base + VERS_AVANT * 0.272, VERS_AVANT, (0.0, 0.0, 1.0))
    # Bretelles : de l'épaule, par-dessus le dossier, jusqu'à la barre du dos.
    for dz in BRETELLES_Z:
        sangle_plate(harnais, [(-3.560, 0.008, zp + dz), (-3.520, 0.024, zp + dz),
                               (xd - 0.005, yd + 0.016, z + dz), (xd + 0.045, yd + 0.012, z + dz),
                               (xd2 + 0.012, yd - 0.05, z + dz),
                               ((xc2 + xd2) / 2 + 0.012, (yc + yd) / 2, z + dz)],
                     dessus=(0.6, 1.0, 0.0))


def banquette(p):
    """Banquette arrière : caisson, trois places et leurs harnais débouclés."""
    (xa, ya), (xb, yb) = BANC_ASSISE
    (xc, yc), (xd, yd) = BANC_DOSSIER
    large = BANC_Z[2] + BANC_DEMI
    # Les coins arrière touchaient la coque.
    P.boite(p, xa + 0.05, xb - 0.06, PLANCHER, ya - EPAISSEUR, -large + 0.10, large - 0.10)
    tube(p, [(xa + 0.03, ya - EPAISSEUR - 0.012, -large), (xa + 0.03, ya - EPAISSEUR - 0.012, large)],
         0.012)
    for z in BANC_Z:
        coussin(p, *BANC_ASSISE, z, BANC_DEMI, "assise")
        milieu, n = coussin(p, *BANC_DOSSIER, z, BANC_DEMI, "dossier")
        # Bretelles contre le dossier, ventrale posée sur l'assise.
        dos = lambda t, h: (xc + (xd - xc) * t + n.x * h, yc + (yd - yc) * t + n.y * h)
        for dz in (-0.085, 0.085):
            sangle_plate(p, [(*dos(1.06, -0.050), z + dz), (*dos(1.02, 0.004), z + dz),
                             (*dos(0.90, 0.015), z + dz), (*dos(0.35, 0.016), z + 0.8 * dz),
                             (*dos(0.12, 0.016), z + 0.5 * dz)], dessus=n)
        dessus = lambda t: ya + (yb - ya) * t + 0.016
        x = lambda t: xa + (xb - xa) * t
        for signe in (-1.0, 1.0):
            sangle_plate(p, [(x(0.93), dessus(0.93) - 0.004, z + signe * (BANC_DEMI - 0.012)),
                             (x(0.70), dessus(0.70), z + signe * 0.110),
                             (x(0.55), dessus(0.55) + 0.001, z + signe * 0.018)],
                         axe=V((1.0, 0.0, 0.55 * signe)).normalized())
        boucle(p, (x(0.54), dessus(0.54), z), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0))


def texture():
    """Atlas : tissu piqué de coutures, ombré au bord, et aplats."""
    alea = np.random.default_rng(3130)
    img = np.zeros((TAILLE, TAILLE, 3), np.float32)  # rangée 0 en bas
    for i, nom in enumerate(NOMS):
        a, b = round(i * TAILLE / len(NOMS)), round((i + 1) * TAILLE / len(NOMS))
        img[:TAILLE // 2, a:b] = TEINTES[nom]
    m = TAILLE // 2
    y, x = np.mgrid[0:m, 0:m] / m
    bord = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
    trame = 3.0 * ((np.arange(m)[:, None] // 2 + np.arange(m)[None, :] // 2) % 2) - 1.5
    for nom, (x0, y0) in REGIONS.items():
        clair = 0.72 + 0.28 * np.clip(bord / 0.10, 0.0, 1.0)
        # Coutures : quatre côtes sur l'assise, trois bandes sur le dossier.
        for c in ((0.2, 0.4, 0.6, 0.8) if nom == "assise" else (0.27, 0.73)):
            clair *= 1.0 - 0.45 * np.exp(-((x - c) / 0.007) ** 2) - 0.10 * np.exp(-((x - c) / 0.03) ** 2)
        carre = np.array(TEINTES["tissu"], np.float32) * clair[..., None]
        carre += (trame + alea.normal(0.0, 2.5, (m, m)))[..., None]
        ax, ay = round(x0 * TAILLE), round(y0 * TAILLE)
        img[ay:ay + m, ax:ax + m] = carre
    image = bpy.data.images.new("sieges", TAILLE, TAILLE)
    rgba = np.ones((TAILLE, TAILLE, 4), np.float32)
    rgba[..., :3] = np.clip(img, 0, 255) / 255.0
    image.pixels.foreach_set(rgba.ravel())
    chemin = os.path.join(tempfile.mkdtemp(), "sieges.png")
    image.filepath_raw, image.file_format = chemin, "PNG"
    image.save()
    return chemin


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 1:
        sys.exit(__doc__)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    sieges, harnais = P.Pieces(), P.Pieces()
    siege(sieges, harnais, -SIEGE_Z)
    siege(sieges, sieges, SIEGE_Z)
    banquette(sieges)
    m = P.materiau(texture())
    P.objet("sieges", sieges, m)
    P.objet("harnais", harnais, m)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(args[0]), export_format="GLB",
                              export_yup=True, export_image_format="JPEG", export_jpeg_quality=90)
    print("sieges_se3130 : écrit", args[0], sum(len(o.data.polygons) for o in bpy.data.objects), "faces")


if __name__ == "__main__":
    main()

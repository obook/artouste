#!/usr/bin/env python3
"""Remet l'arc du Carrousel et la pyramide du Louvre à leur place.

Dans le modèle d'origine, l'arc est à 20 m de son emplacement et la pyramide à
17 m, avec une texture en bandes sans rapport. La pyramide et ses bassins passent
dans un modèle à part, avec une texture dessinée : losanges de verre, eau, granit.

Usage :
    cour_louvre.py louvre-ba.ac louvre-sortie.ac pyramide_louvre-ba.ac
                                       (écrit aussi pyramide_louvre.png)

Affiche la ligne de monuments.txt de la pyramide. Celle du Louvre ne change pas.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from asseoir_ac import lire_modele, lire_pose, metres_par_degre, pieces

CARTE, FICHIER = 'paris', 'paris/louvre-ba.ac'
# Places dans le modèle posé, en mètres est et sud de son centre : lues dans le
# modèle, puis sur l'orthophoto.
ARC, ARC_REEL = (-188.0, -46.0), (-168.0, -40.3)
PYRAMIDE, PYRAMIDE_REELLE = (32.9, 34.3), (49.1, 37.5)
RAYON_ARC, RAYON_PYRAMIDE = 16, 64
HAUTEUR = 21.6                      # la grande pyramide en fait 20 dans le modèle
LOSANGES = 18

COTE = 512
VERRE, EAU, GRANIT = (0, 0, 512, 512), (516, 0, 508, 250), (516, 260, 508, 250)


def ecrire_ac(chemin, texture, points, surfaces):
    """Modèle AC3D d'un seul objet ; surfaces : [(rang du point, u, v)...]."""
    texte = ['AC3Db', 'MATERIAL "blanc" rgb 1 1 1  amb 1 1 1  emis 0 0 0  spec 0.2 0.2 0.2  shi 10  trans 0',
             'OBJECT world', 'kids 1', 'OBJECT poly', 'name "monument"', 'texture "%s"' % texture,
             'numvert %d' % len(points)]
    texte += ['%.3f %.3f %.3f' % tuple(p) for p in points] + ['numsurf %d' % len(surfaces)]
    for s in surfaces:
        texte += ['SURF 0x10', 'mat 0', 'refs %d' % len(s)] + ['%d %.5f %.5f' % r for r in s]
    Path(chemin).write_text('\n'.join(texte + ['kids 0', '']))


def dessiner_texture(chemin):
    alea = np.random.default_rng(7)
    im = np.zeros((COTE, 2 * COTE, 3))
    # Verre : deux familles de barres parallèles aux arêtes de la face.
    y, x = np.mgrid[0:COTE, 0:COTE]
    u, v = (x + .5) / COTE, 1 - (y + .5) / COTE
    a, b = (u - .5 * v) * LOSANGES, (u + .5 * v) * LOSANGES
    panneau = alea.normal(1, .07, (64, 64))[np.floor(a).astype(int) % 64, np.floor(b).astype(int) % 64]
    verre = np.array([106, 130, 144]) * (panneau * (.78 + .50 * v))[..., None]
    barre = np.minimum(np.abs(a - np.round(a)), np.abs(b - np.round(b))) < .055
    im[:, :COTE] = np.where(barre[..., None], (196, 203, 206), verre)
    for (x0, y0, l, h), teinte, grain in ((EAU, (64, 80, 84), 5), (GRANIT, (128, 124, 120), 9)):
        im[y0:y0 + h, x0:x0 + l] = np.array(teinte) + alea.normal(0, grain, (h, l, 1))
    Image.fromarray(np.uint8(np.clip(im, 0, 255))).save(chemin)


def uv(zone, u, v):
    x, y, l, h = zone
    return (x + 1 + u * (l - 2)) / (2 * COTE), 1 - (y + h - 1 - v * (h - 2)) / COTE


def main():
    source, louvre, pyramide = sys.argv[1:4]
    lon, lat, cap, ech_h, _ = lire_pose(CARTE, FICHIER)
    lignes = open(source, errors='replace').read().split('\n')
    debut, sommets, surfaces = lire_modele(lignes)
    centre = (sommets.min(0) + sommets.max(0)) / 2
    a = math.radians(cap)
    c, s = math.cos(a), math.sin(a)
    x, z = ech_h * (sommets[:, 0] - centre[0]), ech_h * (sommets[:, 2] - centre[2])
    est, sud = x * c - z * s, x * s + z * c
    piece = pieces(sommets, surfaces)

    def proches(lieu, rayon, haut_max):
        """Sommets des pièces entières tenant dans ce cercle."""
        choix = np.zeros(len(sommets), bool)
        for p in set(piece):
            w = piece == p
            if np.hypot(est[w] - lieu[0], sud[w] - lieu[1]).max() < rayon and sommets[w, 1].max() < haut_max:
                choix |= w
        return choix

    sol = sommets[:, 1].min()
    arc = proches(ARC, RAYON_ARC, sol + 25)
    cour = proches(PYRAMIDE, RAYON_PYRAMIDE, sol + 25)
    trouve = len(set(piece[arc])), len(set(piece[cour]))
    assert trouve == (4, 11), 'pièces inattendues dans la cour : %d et %d' % trouve

    # Arc : décalage ramené dans le repère du modèle.
    de, ds = (r - m for r, m in zip(ARC_REEL, ARC))
    sommets[arc, 0] += (de * c + ds * s) / ech_h
    sommets[arc, 2] += (-de * s + ds * c) / ech_h

    # Louvre sans la pyramide.
    garde = ~cour
    numero = np.cumsum(garde) - 1
    blocs, k = [], debut + len(sommets) + 1
    for refs in surfaces:
        d = k
        while not lignes[k].startswith('refs'):
            k += 1
        if garde[refs[0]]:
            blocs.append(lignes[d:k + 1] + ['%d %s %s' % (numero[int(t[0])], t[1], t[2]) for t in
                                            (l.split() for l in lignes[k + 1:k + 1 + len(refs)])])
        k += 1 + len(refs)
    texte = lignes[:debut - 1] + ['numvert %d' % garde.sum()] + ['%g %g %g' % tuple(p) for p in sommets[garde]]
    texte += ['numsurf %d' % len(blocs)] + [l for b in blocs for l in b] + ['kids 0', '']
    Path(louvre).write_text('\n'.join(texte))

    # Pyramide et bassins, en est et sud depuis le milieu de la pyramide.
    points = np.c_[est - PYRAMIDE[0], sommets[:, 1] - sol, sud - PYRAMIDE[1]]
    rang = np.cumsum(cour) - 1
    sortie, faces = list(points[cour]), []
    pyramides = [p for p in set(piece[cour]) if np.ptp(points[piece == p][:, 1]) > 3]
    for refs in surfaces:
        if cour[refs[0]] and piece[refs[0]] not in pyramides:
            zone = EAU if len(refs) == 3 else GRANIT
            faces.append([(rang[r], *uv(zone, q[0] / 130 + .5, q[2] / 130 + .5))
                          for r, q in zip(refs, points[refs])])
    # Les faces d'origine joignent deux milieux de côtés et un coin, qui reste à
    # plat au sol : on refait quatre triangles par pyramide.
    for p in pyramides:
        q = points[piece == p]
        sommet, pied = q[q[:, 1].argmax()].copy(), q[q[:, 1] < q[:, 1].min() + .1]
        pied = np.unique(pied.round(2), axis=0)
        ecart = pied - pied.mean(0)
        coins = pied[np.argsort(-np.hypot(ecart[:, 0], ecart[:, 2]))[:4]]
        coins = coins[np.argsort(np.arctan2(*(coins - pied.mean(0))[:, [2, 0]].T))]
        if sommet[1] > 15:
            sommet[1] = coins[0, 1] + HAUTEUR
        for i in range(4):
            n = len(sortie)
            sortie += [coins[(i + 1) % 4], coins[i], sommet]
            faces.append([(n, *uv(VERRE, 0, 0)), (n + 1, *uv(VERRE, 1, 0)), (n + 2, *uv(VERRE, .5, 1))])
    points = np.array(sortie)
    utiles = sorted({r[0] for f in faces for r in f})
    nouveau = {r: i for i, r in enumerate(utiles)}
    points, faces = points[utiles], [[(nouveau[r], u, v) for r, u, v in f] for f in faces]
    dessiner_texture(Path(pyramide).with_name('pyramide_louvre.png'))
    ecrire_ac(pyramide, 'pyramide_louvre.png', points, faces)

    mx, mz = metres_par_degre(CARTE)
    m = (points.min(0) + points.max(0)) / 2
    print('%.6f %.6f sol 0 1 1 0 paris/pyramide_louvre-ba.ac Pyramide du Louvre'
          % (lon + (PYRAMIDE_REELLE[0] + m[0]) / mx, lat - (PYRAMIDE_REELLE[1] + m[2]) / mz))


if __name__ == '__main__':
    main()

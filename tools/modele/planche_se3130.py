#!/usr/bin/env python3
"""
planche_se3130.py
Construit sous Blender la planche de bord SE 3130 du modèle libre (alouette.ac)
et l'exporte en .glb : la caisse (pupitre, bandeau, col, capot et sa
casquette, lampes, boîtier du servo, compas, lunettes et vis des cadrans,
interrupteurs et boutons) et, à part, les faces des cadrans dessinés (le moteur les éclaire
la nuit) et la poignée de frein rotor (le moteur la tire quand le frein est
serré). Tout est dans le repère du modèle et prend sa couleur dans la
texture de planche_se3130_texture.py. Les positions des pièces animées sont
écrites à la fin (voir planche_se3130_donnees.py).

Usage (Blender en flatpak : chemins absolus, pas de /tmp) :
    flatpak run org.blender.Blender -b --factory-startup \\
        -P $PWD/tools/modele/planche_se3130.py -- \\
        ~/.cache/cc/planche/planche-se3130.png \\
        $PWD/assets/models/Alouette-II/Models/Interior/Panel/planche-se3130.glb

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planche_se3130_donnees as D  # noqa: E402

V = Vector


def vers_blender(p):
    """Repère du modèle (y vers le haut) vers Blender (z vers le haut) ; l'export
    glTF (+Y en haut) fait le chemin inverse."""
    return V((p[0], -p[2], p[1]))


def aplat(nom):
    u, s = D.APLATS[nom]
    return D.uv(u, s)


class Pieces:
    """Faces accumulées d'un objet : sommets (repère du modèle) et uv."""

    def __init__(self):
        self.faces = []

    def face(self, pts, uvs, dehors):
        """Ajoute une face, retournée si sa normale ne va pas vers 'dehors'."""
        pts = [V(p) for p in pts]
        n = V((0.0, 0.0, 0.0))
        for a, b in zip(pts, pts[1:] + pts[:1]):
            n += a.cross(b)
        if n.dot(V(dehors)) < 0.0:
            pts, uvs = pts[::-1], uvs[::-1]
        self.faces.append((pts, uvs))


def axes(s):
    """Normale et directions de u et de s sur la face, au niveau 's'."""
    n = V(D.normale(s))
    eu = V((0.0, 0.0, -1.0))
    es = n.cross(eu).normalized()
    if es.y < 0.0:
        es = -es
    return n, eu, es


def contour_capot(n_flanc=10, n_coin=8, n_arc=24, niveaux=None):
    """Contour du capot en (u, s), sens trigonométrique, du bas du flanc droit
    au bas du flanc gauche : flancs droits, coins arrondis, sommet en arc.
    'niveaux' impose les s des points des flancs."""
    _, u1, s0, _, r = D.CAPOT
    c = D.CAPOT_COIN
    s_coin = D.ARC_CENTRE + math.sqrt((r - c) ** 2 - (u1 - c) ** 2)
    a0 = math.atan2(s_coin - D.ARC_CENTRE, u1 - c)  # où le coin rejoint l'arc
    droite = [(u1, s) for s in niveaux or [s0 + (s_coin - s0) * k / n_flanc for k in range(n_flanc)]]
    droite += [(u1 - c + c * math.cos(a0 * k / n_coin), s_coin + c * math.sin(a0 * k / n_coin))
               for k in range(n_coin)]
    arc = [a0 + (math.pi - 2.0 * a0) * k / n_arc for k in range(n_arc + 1)]
    haut = [(r * math.cos(a), D.ARC_CENTRE + r * math.sin(a)) for a in arc]
    return droite + haut + [(-u, s) for u, s in reversed(droite)]


def dehors_contour(pts, ferme):
    """Normale sortante de chaque sommet d'un contour, dans le plan (u, s)."""
    n = len(pts)
    cotes = []
    for i in range(n if ferme else n - 1):
        (ua, sa), (ub, sb) = pts[i], pts[(i + 1) % n]
        l = math.hypot(ub - ua, sb - sa)
        cotes.append(((sb - sa) / l, -(ub - ua) / l))
    sortie = []
    for i in range(n):
        a = cotes[i - 1] if ferme or i > 0 else cotes[0]
        b = cotes[i] if ferme or i < n - 1 else cotes[-1]
        # Onglet : le décalage reste constant le long des deux côtés.
        k = 1.0 + a[0] * b[0] + a[1] * b[1]
        sortie.append(((a[0] + b[0]) / k, (a[1] + b[1]) / k))
    return sortie


def rectangle(u0, u1, s0, s1):
    return [(u0, s0), (u1, s0), (u1, s1), (u0, s1)]


def prisme(p, contour, x_fond=None, n_arete=3):
    """Bloc dont la face avant est 'contour' (u, s), aux arêtes adoucies sur
    ARETE, jusqu'à un dos vertical en 'x_fond' ; sans lui, une plaque de 4 mm."""
    n = V(D.normale(sum(s for _, s in contour) / len(contour)))
    dehors = dehors_contour(contour, True)
    gris = aplat("peinture")
    anneaux = []  # (point, uv) du flanc à la face avant
    for k in range(n_arete + 1):
        t = math.radians(90.0 * k / n_arete)
        retrait, fond = D.ARETE * (1.0 - math.cos(t)), D.ARETE * (1.0 - math.sin(t))
        anneau_k = []
        for (u, s), (du, ds) in zip(contour, dehors):
            # Le pli voisin a une autre pente : le point suit celle du bloc.
            q = V(D.point(u, s)) - n * fond
            _, eu, es = axes(sum(s for _, s in contour) / len(contour))
            anneau_k.append((q - (eu * du + es * ds) * retrait,
                             D.uv(u - du * retrait, s - ds * retrait)))
        anneaux.append(anneau_k)
    _, eu, es = axes(sum(s for _, s in contour) / len(contour))
    fond = [(V((q.x - 0.004 if x_fond is None else x_fond, q.y, q.z)), gris)
            for q, _ in anneaux[0]]
    p.face([q for q, _ in anneaux[-1]], [t for _, t in anneaux[-1]], n)
    p.face([q for q, _ in fond], [gris] * len(fond), (-1.0, 0.0, 0.0))
    for i in range(len(contour)):
        j = (i + 1) % len(contour)
        cote = eu * (dehors[i][0] + dehors[j][0]) + es * (dehors[i][1] + dehors[j][1])
        p.face([fond[i][0], fond[j][0], anneaux[0][j][0], anneaux[0][i][0]], [gris] * 4, cote)
        for a, b in zip(anneaux, anneaux[1:]):
            p.face([a[i][0], a[j][0], b[j][0], b[i][0]], [gris] * 4, cote + n)


def casquette(p, n_bord=12):
    """Tôle qui fait le tour du capot : un profil (débord, avance) balayé le long
    du contour et terminé par un bourrelet. Au bas des flancs, l'avance revient
    en courbe contre la planche."""
    fin, arrondi, plein = D.CASQUETTE_FIN, D.CASQUETTE_ARRONDI, D.CASQUETTE_HAUT - D.CASQUETTE_BAS
    bord = contour_capot(niveaux=[D.S_CAPOT, fin] + [fin + arrondi * k / 14 for k in range(1, 15)])
    dehors = dehors_contour(bord, False)
    vers_pilote = V(D.normale(D.S_CAPOT))
    rayon = (D.CASQUETTE_DEHORS + D.CASQUETTE_DEDANS) / 2
    milieu = (D.CASQUETTE_DEHORS - D.CASQUETTE_DEDANS) / 2
    peinture, noir = aplat("peinture"), aplat("noir")
    sections = []
    for (u, s), (du, ds) in zip(bord, dehors):
        t = math.sin(math.pi / 2 * min(1.0, max(0.0, (s - fin) / arrondi)))
        avance = D.CASQUETTE_BAS + plein * t
        # Le bourrelet s'efface là où la tôle rejoint la planche.
        r = rayon + (D.CASQUETTE_BOURRELET - rayon) * min(1.0, 4.0 * t)
        a0 = math.acos(rayon / r)
        profil = [(D.CASQUETTE_DEHORS, -D.CAPOT_PROFONDEUR), (D.CASQUETTE_DEHORS, 0.0)]
        profil += [(milieu + r * math.cos(a), avance - r + r * math.sin(a))
                   for a in (-a0 + (math.pi + 2.0 * a0) * k / n_bord for k in range(n_bord + 1))]
        profil.append((-D.CASQUETTE_DEDANS, -0.002))
        _, eu, es = axes(s)
        cote = eu * du + es * ds
        q = V(D.point(u, s))
        # Évaser en agrandissant tout le contour : le décaler selon sa normale
        # creuserait une encoche dans les coins.
        evase = (eu * D.CASQUETTE_EVASEMENT[0] * u / D.CAPOT[1]
                 + es * D.CASQUETTE_EVASEMENT[1] * (s - D.S_CAPOT) / (D.S_HAUT - D.S_CAPOT))
        # Vers l'arrière, la tôle se resserre moitié moins.
        sections.append((cote, profil,
                         [q + cote * w + (vers_pilote + evase * (1.0 if a > 0.0 else 0.5)) * a
                          for w, a in profil]))
    for (ca, pa, a), (cb, _, b) in zip(sections, sections[1:]):
        for k in range(len(pa) - 1):
            dw, da = pa[k + 1][0] - pa[k][0], pa[k + 1][1] - pa[k][1]
            # Le dessous est noir mat, il ne renvoie pas de lumière sur les cadrans.
            # Le bourrelet est en caoutchouc noir.
            teinte = peinture if k < 2 else noir
            p.face([a[k], b[k], b[k + 1], a[k + 1]], [teinte] * 4,
                   (ca + cb) * da - vers_pilote * dw * 2.0)
    droite, gauche = sections[0][2], sections[-1][2]
    for section in (droite, gauche):  # tranche de la tôle
        p.face(section[1:], [peinture] * (len(section) - 1), (0.0, -1.0, 0.0))
    # Dos et dessous du capot.
    dos = [section[0] for _, _, section in sections]
    p.face(dos, [peinture] * len(dos), -vers_pilote)
    p.face([droite[0], droite[1], gauche[1], gauche[0]], [peinture] * 4, (0.0, -1.0, 0.0))


def tige(p, pied, axe, longueur, rayons, teinte, uv_bout=None, n_seg=20):
    """Pièce ronde : 'rayons' donne (part de la longueur, rayon) du pied au bout.
    'uv_bout(x, y)' plaque la texture sur le bout, sinon l'aplat 'teinte'."""
    axe = V(axe).normalized()
    eu = V((0.0, 0.0, -1.0))
    es = axe.cross(eu).normalized()
    if es.y < 0.0:
        es = -es
    couleur = aplat(teinte)
    tours = [2.0 * math.pi * k / n_seg for k in range(n_seg)]
    cercles = [[V(pied) + axe * longueur * h + (eu * math.cos(a) + es * math.sin(a)) * r
                for a in tours] for h, r in rayons]
    for (ha, ra), (hb, rb), bas, haut in zip(rayons, rayons[1:], cercles, cercles[1:]):
        for i, a in enumerate(tours):
            j = (i + 1) % n_seg
            m = a + math.pi / n_seg
            radial = eu * math.cos(m) + es * math.sin(m)
            p.face([bas[i], bas[j], haut[j], haut[i]], [couleur] * 4,
                   radial * (hb - ha) * longueur + axe * (ra - rb))
    r = rayons[-1][1]
    p.face(cercles[-1], [uv_bout(r * math.cos(a), r * math.sin(a)) if uv_bout else couleur
                         for a in tours], axe)


def pastille(p, u, s, r, h, teinte, base=0.0, dessin=False):
    """Bouton rond chanfreiné ; 'dessin' garde la texture de la face dessus."""
    tige(p, D.point(u, s, base), D.normale(s), h, [(0.0, r), (0.8, r), (1.0, 0.88 * r)], teinte,
         (lambda x, y: D.uv(u + x, s + y)) if dessin else None)


def commandes(p):
    """Interrupteurs, disjoncteurs, boutons et leviers du bandeau et du pupitre."""
    # Ceux du bord sont sur marche, levier vers le haut.
    for commutateurs, base, sens in ((D.INTERRUPTEURS_BORD, 0.0, 0.5),
                                     (D.INTERRUPTEURS, D.MODULE_RELIEF, 0.5),
                                     (D.INTERRUPTEURS_COTES, 0.0, -0.5)):
        for u, s, _ in commutateurs:
            n, _, es = axes(s)
            pastille(p, u, s, 0.0045, 0.0025, "metal", base=base)
            tige(p, D.point(u, s, base + 0.0020), n * 0.85 + es * sens, 0.013,
                 [(0.0, 0.0011), (0.75, 0.0017), (0.92, 0.0019), (1.0, 0.0012)], "metal", n_seg=12)
    for u, s, _ in D.DISJONCTEURS:
        pastille(p, u, s, 0.0042, 0.0050, "lunette")
    for boutons, base in ((D.BOUTONS, D.MODULE_RELIEF), (D.RHEOSTATS, 0.0)):
        for u, s, r, _ in boutons:
            pastille(p, u, s, 1.25 * r, 0.0030, "lunette", base=base)
            pastille(p, u, s, r, 0.0140, "noir", base=base, dessin=True)
    pastille(p, *D.TEST_CARBURANT, 0.0050, "lunette")
    # Capot de protection du sélecteur de démarrage, rouge sur l'appareil n. 65.
    u, s, demi_u, demi_s = D.SELECTEUR
    n, eu, es = axes(s)
    boite_arrondie(p, D.point(u, s), n, eu, es, demi_u, demi_s, 0.002, 0.0015, 0.011, 0.0,
                   teinte="rouge")


def nez(y):
    """x de la tôle du nez à la hauteur y."""
    for (ya, xa), (yb, xb) in zip(D.NEZ, D.NEZ[1:]):
        if y <= yb + 1e-9:
            return xa + (y - ya) / (yb - ya) * (xb - xa)
    raise ValueError(y)


def caisson(p, n_flanc=8, n_coin=5):
    """Caisson entre la colonne et le nez : dessus arrondi, flancs nervurés,
    arrière qui épouse la tôle du nez."""
    c = D.CAISSON
    y0, y1, demi, r = D.PROFIL[0][1], c["haut"], c["demi"], c["rayon"]
    cote = [(demi, y0 + (y1 - r - y0) * k / n_flanc) for k in range(n_flanc)]
    cote += [(demi - r + r * math.cos(math.radians(90.0 * k / n_coin)),
              y1 - r + r * math.sin(math.radians(90.0 * k / n_coin))) for k in range(n_coin + 1)]
    tour = cote + [(-z, y) for z, y in reversed(cote)]
    gris = aplat("peinture")
    avant = [V((D.CAPOT_FOND, y, z)) for z, y in tour]
    arriere = [V((nez(y), y, z)) for z, y in tour]
    axe = V((0.0, (y0 + y1) / 2, 0.0))
    for i in range(len(tour) - 1):
        m = (avant[i] + avant[i + 1]) / 2 - axe
        p.face([avant[i], avant[i + 1], arriere[i + 1], arriere[i]], [gris] * 4, (0.0, m.y, m.z))
    p.face(avant, [gris] * len(avant), (1.0, 0.0, 0.0))
    l, h = D.NERVURE
    for x in c["nervures"]:
        for z in (-demi, demi):
            z0, z1 = sorted((z, z + math.copysign(h, z)))
            boite(p, x - l, x + l, y0, y1 - r, z0, z1)


def pied(p):
    """Pied en avant de la colonne, dessus en pente, et ses trois leviers."""
    f = D.PIED
    x0, y0 = D.PROFIL[0]
    x1 = x0 + f["avance"]
    x_col = D.point(0.0, D.S_BAS + f["haut"] / D.normale(0.0)[0])[0] - 0.005  # noyé dans la colonne
    profil = [(x_col, y0), (x1, y0), (x1, y0 + f["bout"]), (x_col, y0 + f["haut"])]
    gris = aplat("peinture")
    cotes = [[V((x, y, z)) for x, y in profil] for z in (-f["demi"], f["demi"])]
    for cote, z in zip(cotes, (-1.0, 1.0)):
        p.face(cote, [gris] * 4, (0.0, 0.0, z))
    pente = V((f["haut"] - f["bout"], x1 - x_col, 0.0)).normalized()
    for i, dehors in ((1, (1.0, 0.0, 0.0)), (2, pente)):
        p.face([cotes[0][i], cotes[0][i + 1], cotes[1][i + 1], cotes[1][i]], [gris] * 4, dehors)
    x = (x_col + x1) / 2
    y = y0 + (f["haut"] + f["bout"]) / 2
    vers_avant = V((-pente.y, pente.x, 0.0))
    for u, forme, teinte in D.LEVIERS:
        # Fente noire, tige et pommeau.
        c = V((x, y, -u)) + pente * 0.0006
        lo, la = vers_avant * 0.055, V((0.0, 0.0, 0.004))
        p.face([c - lo - la, c + lo - la, c + lo + la, c - lo + la], [aplat("noir")] * 4, pente)
        if forme is None:
            continue
        axe = (pente + vers_avant * 0.35).normalized()
        h = D.LEVIER_HAUTEUR
        tige(p, c, axe, h, [(0.0, 0.0035), (1.0, 0.0030)], "lunette", n_seg=12)
        if forme == "boule":
            # Butée réglable, au bas de la fente du régulateur.
            tige(p, c - vers_avant * 0.042, pente, 0.010, [(0.0, 0.008), (0.8, 0.008), (1.0, 0.006)],
                 "metal", n_seg=16)
            tige(p, c + axe * (h - 0.002), axe, 0.024,
                 [(0.5 - 0.5 * math.cos(a), max(0.0125 * math.sin(a), 0.001))
                  for a in (math.pi * k / 10 for k in range(11))], teinte, n_seg=20)
        else:
            # Tête tournée vers le pilote, fermée des deux côtés.
            tete, r = c + axe * (h + 0.006), 0.0125 if forme == "six pans" else 0.0105
            for sens in (1.0, -1.0):
                tige(p, tete, vers_avant * sens, 0.007, [(0.0, r), (0.8, r), (1.0, 0.85 * r)], teinte,
                     n_seg=6 if forme == "six pans" else 24)


def anneau(p, u, s, base, r_in, r_out, h, n_seg=48):
    """Lunette : couronne en relief de hauteur 'h', bord extérieur chanfreiné."""
    n, eu, es = axes(s)
    c = V(D.point(u, s, base))
    r_ch = r_out - 0.3 * (r_out - r_in)
    profil = [(r_in, 0.0), (r_in, h), (r_ch, h), (r_out, 0.5 * h), (r_out, 0.0)]
    gris = aplat("lunette")
    for k in range(n_seg):
        a0 = 2.0 * math.pi * k / n_seg
        a1 = 2.0 * math.pi * (k + 1) / n_seg
        d0 = eu * math.cos(a0) + es * math.sin(a0)
        d1 = eu * math.cos(a1) + es * math.sin(a1)
        for (ra, ha), (rb, hb) in zip(profil, profil[1:]):
            quad = [c + d0 * ra + n * ha, c + d1 * ra + n * ha, c + d1 * rb + n * hb,
                    c + d0 * rb + n * hb]
            # Dehors : le profil (r, h) tourné d'un quart de tour, hors de la matière.
            dr, dh = rb - ra, hb - ha
            dehors = d0 * -dh + n * dr
            p.face(quad, [gris] * 4, dehors)


def disque_face(p, u, s, base, r, n_seg=64):
    """Face d'un cadran : disque plaqué de la texture à sa place (u, s)."""
    n, eu, es = axes(s)
    c = V(D.point(u, s, base))
    pts, uvs = [], []
    for k in range(n_seg):
        a = 2.0 * math.pi * k / n_seg
        pts.append(c + (eu * math.cos(a) + es * math.sin(a)) * r)
        uvs.append(D.uv(u + r * math.cos(a), s + r * math.sin(a)))
    p.face(pts, uvs, n)


def boite(p, x0, x1, y0, y1, z0, z1, teinte="peinture"):
    """Pavé aligné sur les axes du modèle."""
    gris = aplat(teinte)
    c = V(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    coins = [V((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for axe in range(3):
        for cote in (0, 1):
            face = [q for q in coins if abs(q[axe] - (x0, y0, z0)[axe] if cote == 0
                                            else q[axe] - (x1, y1, z1)[axe]) < 1e-5]
            # Ordonner les 4 coins autour du centre de la face.
            cf = sum(face, V((0.0, 0.0, 0.0))) / 4
            autres = [i for i in range(3) if i != axe]
            face.sort(key=lambda q: math.atan2(q[autres[1]] - cf[autres[1]],
                                               q[autres[0]] - cf[autres[0]]))
            p.face(face, [gris] * 4, cf - c)


def rectangle_arrondi(a, b, r, n_arc=6):
    """Contour d'un rectangle de demi-côtés (a, b) aux coins de rayon r,
    centré sur l'origine, sens trigonométrique."""
    pts = []
    for cx, cy, debut in ((a - r, -b + r, -90), (a - r, b - r, 0), (-a + r, b - r, 90),
                          (-a + r, -b + r, 180)):
        for k in range(n_arc + 1):
            t = math.radians(debut + 90.0 * k / n_arc)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def boite_arrondie(p, centre, n, eu, es, a, b, r, rb, avant, arriere, uv=None, n_bord=3,
                   teinte="peinture"):
    """Boîtier aux coins de rayon r et au bord avant arrondi de rayon rb : face
    avant de demi-côtés (a, b) le long de (eu, es), à 'avant' le long de n,
    fond à 'arriere'. 'uv(x, y)' plaque la face avant ; sinon l'aplat 'teinte'."""
    gris = aplat(teinte)
    c = V(centre)
    anneaux = []  # du flanc (k = 0) à la face avant (k = n_bord)
    for k in range(n_bord + 1):
        t = math.radians(90.0 * k / n_bord)
        retrait = rb * (1.0 - math.cos(t))
        prof = avant - rb + rb * math.sin(t)
        anneaux.append([(x, y, prof) for x, y in
                        rectangle_arrondi(a - retrait, b - retrait, r - retrait)])
    pos = lambda x, y, h: c + eu * x + es * y + n * h
    fond = [(x, y, arriere) for x, y, _ in anneaux[0]]
    for bas, haut in [(fond, anneaux[0])] + list(zip(anneaux, anneaux[1:])):
        for i in range(len(bas)):
            j = (i + 1) % len(bas)
            quad = [pos(*bas[i]), pos(*bas[j]), pos(*haut[j]), pos(*haut[i])]
            milieu = sum(quad, V((0.0, 0.0, 0.0))) / 4
            axe = c + n * n.dot(milieu - c)
            p.face(quad, [gris] * 4, milieu - axe)
    face = anneaux[-1]
    p.face([pos(*q) for q in face], [uv(x, y) if uv else gris for x, y, _ in face], n)
    p.face([pos(*q) for q in fond], [gris] * len(fond), -n)


def poignee_frein(p, n_tour=24, n_haut=12):
    """Olive dos contre le col, plaque sur le devant et tige. La tige part du
    fond du col : elle ne se voit que poignée tirée."""
    u0, u1, s0, s1 = D.FREIN_ROTOR
    uc, sc = (u0 + u1) / 2, (s0 + s1) / 2
    n, eu, es = axes(sc)
    a, b, c = (t / 2 for t in D.FREIN_OLIVE)
    centre = V(D.point(uc, sc)) + n * c
    pos = lambda x, y, z: centre + eu * x + es * y + n * z
    tours = [2.0 * math.pi * k / n_tour for k in range(n_tour + 1)]

    def olive(i, t):
        h = math.pi * i / n_haut
        return pos(a * math.cos(h), b * math.sin(h) * math.cos(t), c * math.sin(h) * math.sin(t))

    rouge, metal = aplat("rouge"), aplat("metal")
    for t0, t1 in zip(tours, tours[1:]):
        for i in range(n_haut):
            quad = [olive(i, t0), olive(i + 1, t0), olive(i + 1, t1), olive(i, t1)]
            if i == 0:
                quad = quad[1:]  # aux deux bouts, un triangle
            elif i == n_haut - 1:
                quad = quad[:2] + quad[3:]
            p.face(quad, [rouge] * len(quad), sum(quad, V((0.0, 0.0, 0.0))) / len(quad) - centre)
        r, fond = D.FREIN_TIGE_RAYON, -c - D.FREIN_ROTOR_COURSE - 0.005
        bord = [(r * math.cos(t), r * math.sin(t)) for t in (t0, t1)]
        quad = [pos(*bord[0], fond), pos(*bord[1], fond), pos(*bord[1], 0.0), pos(*bord[0], 0.0)]
        p.face(quad, [metal] * 4, eu * (bord[0][0] + bord[1][0]) + es * (bord[0][1] + bord[1][1]))

    # Plaque : plate en hauteur, 0,9 mm devant, sinon l'olive bombée la traverse.
    lp, hp = D.FREIN_PLAQUE
    ud, sd, ld, hd = D.FREIN_PLAQUE_DESSIN
    coin = lambda x, y: (
        pos(x, y, c * math.sqrt(1.0 - (x / a) ** 2 - (y / b) ** 2) + 0.0009),
        D.uv(ud + x / lp * ld, sd + y / hp * hd))
    xs = [lp * (i / 12 - 0.5) for i in range(13)]
    for x0, x1 in zip(xs, xs[1:]):
        quad = [coin(x0, -hp / 2), coin(x1, -hp / 2), coin(x1, hp / 2), coin(x0, hp / 2)]
        p.face([q for q, _ in quad], [t for _, t in quad], n)


def construire():
    caisse, faces, frein = Pieces(), Pieces(), Pieces()
    for u0, u1, s0, s1, _ in (D.SOCLE, D.PUPITRE, D.BANDEAU, D.COL):
        prisme(caisse, rectangle(u0, u1, s0, s1), D.CAPOT_FOND)
    caisson(caisse)
    pied(caisse)
    # Le capot n'est qu'une plaque : la casquette en fait l'enveloppe.
    prisme(caisse, contour_capot())
    casquette(caisse)
    # Lampes de planche : pied rond, tête inclinée vers les cadrans.
    for (u, s), vitre in zip(D.LAMPES, (D.VITRE_DESSIN, D.VITRE_UV_DESSIN)):
        n, eu, es = axes(s)
        tige(caisse, D.point(u, s), n, 0.012, [(0.0, 0.0065), (1.0, 0.0065)], "lunette")
        boite_arrondie(caisse, D.point(u, s, 0.010), (n - es * 0.45).normalized(), eu,
                       (es + n * 0.45).normalized(), 0.014, 0.009, 0.004, 0.003, 0.018, 0.0,
                       uv=lambda x, y, v=vitre: D.uv(*v[:2]), teinte="lunette")
    u, s = D.SUPPORT
    n, eu, es = axes(s)
    boite_arrondie(caisse, D.point(u, s), n, eu, es, 0.011, 0.020, 0.002, 0.0015, 0.006, 0.0,
                   teinte="lunette")
    modules(caisse)
    commandes(caisse)

    # Boîtier du servo et poignée de frein rotor, en saillie sur le col.
    u0, u1, s0, s1 = D.BOITIER_SERVO
    uc, sc = (u0 + u1) / 2, (s0 + s1) / 2
    n, eu, es = axes(sc)
    boite_arrondie(caisse, D.point(uc, sc), n, eu, es, (u1 - u0) / 2, (s1 - s0) / 2, 0.012,
                   0.004, D.BOITIER_SERVO_AVANCE, -0.05, lambda x, y: D.uv(uc + x, sc + y))
    poignee_frein(frein)

    for nom, u, s, r_lun, r_face, base in D.CADRANS:
        if r_face > 0.0:
            anneau(caisse, u, s, base, r_face, r_lun, D.LUNETTE_HAUTEUR)
            disque_face(faces, u, s, base + D.FACE_AVANCE, r_face)
        if base == 0.0:
            e = D.VIS_PART * r_lun
            for du, ds in ((e, e), (-e, e), (-e, -e), (e, -e)):
                pastille(caisse, u + du, s + ds, D.VIS_RAYON, D.VIS_HAUTEUR, "lunette")
    for nom, u, s in D.VOYANTS:
        anneau(caisse, u, s, 0.0, *D.rayons_voyant(nom), 0.004, 32)

    compas(caisse)
    # Conformes au manuel, mais gênants pour la vue : le thermomètre est dans le
    # boîtier de droite.
    # plaque_vne(caisse)
    # thermometre(caisse, faces)
    # Boîtier de complément, contre le flanc droit du capot.
    u0, u1, s0, s1 = D.BOITIER_DROIT
    uc, sc = (u0 + u1) / 2, (s0 + s1) / 2
    n, eu, es = axes(sc)
    boite_arrondie(caisse, D.point(uc, sc), n, eu, es, (u1 - u0) / 2, (s1 - s0) / 2, 0.006,
                   0.0015, D.BOITIER_DROIT_AVANCE, D.BOITIER_DROIT_FOND,
                   lambda x, y: D.uv(uc + x, sc + y))
    return caisse, faces, frein


def compas(p):
    """Compas fixé sous le montant de la verrière : tambour, fenêtre, patte."""
    (x, y), h, r = D.COMPAS_CENTRE, D.COMPAS_HAUTEUR, D.COMPAS_RAYON
    centre = V((x, y, 0.0))
    fenetre, n = (V(v) for v in D.compas())
    eu = V((0.0, 0.0, -1.0))
    haut = n.cross(eu).normalized()
    if haut.y < 0.0:
        haut = -haut
    tige(p, centre - haut * h / 2, haut, h,
         [(0.0, 0.70 * r), (0.10, 0.95 * r), (0.16, r), (0.80, r), (0.88, 0.9 * r), (1.0, 0.6 * r)],
         "lunette", n_seg=32)
    tige(p, centre - haut * h / 2, -haut, 0.001, [(0.0, 0.70 * r), (1.0, 0.70 * r)], "lunette", n_seg=32)
    # Cadre de la fenêtre, à fleur de la rose posée par le moteur.
    f = D.COMPAS_FENETRE
    l, k = f["largeur"] / 2 + 0.003, f["hauteur"] / 2 + 0.003
    noir = aplat("noir")
    boite_arrondie(p, fenetre - n * 0.0005, n, eu, haut, l, k, 0.003, 0.001, 0.0, -0.020,
                   teinte="noir")
    for signe in (-1.0, 1.0):  # rebords au-dessus et au-dessous
        boite_arrondie(p, fenetre + haut * signe * (k + 0.0015), n, eu, haut, l + 0.003, 0.0018,
                       0.001, 0.0005, 0.005, -0.020, teinte="lunette")
    # Patte plate, du tambour au montant.
    y_haut, a, b = D.COMPAS_PATTE
    boite_arrondie(p, V((x, y, 0.0)), V((0.0, 1.0, 0.0)), eu, V((1.0, 0.0, 0.0)), a, b, 0.002, 0.0005,
                   y_haut - y, 0.0, teinte="lunette")


def modules(p):
    """Radio et sélecteurs d'interphone en saillie, vumètre, lampe UV."""
    for u0, u1, s0, s1 in D.MODULES:
        uc, sc = (u0 + u1) / 2, (s0 + s1) / 2
        n, eu, es = axes(sc)
        boite_arrondie(p, D.point(uc, sc), n, eu, es, (u1 - u0) / 2, (s1 - s0) / 2, 0.003, 0.0015,
                       D.MODULE_RELIEF, -0.002, lambda x, y: D.uv(uc + x, sc + y), teinte="lunette")
        for u in (u0 + 0.006, u1 - 0.006):
            for s in (s0 + 0.006, s1 - 0.006):
                pastille(p, u, s, 0.0025, 0.0015, "metal", base=D.MODULE_RELIEF)
    u, s, r = D.RADIO_VUMETRE
    anneau(p, u, s, D.MODULE_RELIEF, r, r + 0.0025, 0.003)
    # Lampe UV du pupitre : capuchon et vitre presque noire, vers le bas.
    u, s, a, b = D.LAMPE_UV_PUPITRE
    n, eu, es = axes(s)
    boite_arrondie(p, D.point(u, s), n, eu, es, a, b, 0.011, 0.004, 0.016, 0.0, teinte="lunette")
    boite_arrondie(p, D.point(u, s - 0.3 * b, 0.0145), n, eu, es, 0.6 * a, 0.35 * b, 0.003, 0.001,
                   0.002, 0.0, lambda x, y: D.uv(*D.VITRE_UV_DESSIN[:2]))


def plaque_vne(p):
    """Plaque des vitesses limites et sa patte sous le montant."""
    f = D.PLAQUE_VNE
    n = V((math.cos(f["pente"]), -math.sin(f["pente"]), 0.0))
    eu = V((0.0, 0.0, -1.0))
    es = V((math.sin(f["pente"]), math.cos(f["pente"]), 0.0))
    c = V((*f["centre"], 0.0))
    (u, s), k = f["dessin"], f["echelle"]
    boite_arrondie(p, c, n, eu, es, f["largeur"] / 2, f["hauteur"] / 2, 0.004, 0.0005, 0.001, -0.002,
                   lambda x, y: D.uv(u - k * y, s + k * x))
    boite_arrondie(p, c - n * 0.002 + es * (f["hauteur"] / 2 + 0.004), n, eu, es, 0.012, 0.012,
                   0.002, 0.0005, 0.0, -0.003, teinte="lunette")


def thermometre(p, faces):
    """Thermomètre d'air extérieur : boîtier, face et sondes à travers la verrière."""
    t = D.THERMOMETRE
    centre, n = (V(v) for v in D.thermometre())
    es = (V((0.0, 1.0, 0.0)) - n * n.y).normalized()
    eu = es.cross(n)
    gris = aplat("lunette")
    tours = [2.0 * math.pi * k / 48 for k in range(48)]
    rayon = [eu * math.cos(a) + es * math.sin(a) for a in tours]
    u, s = t["dessin"]
    faces.face([centre + d * t["face"] for d in rayon],
               [D.uv(u + t["face"] * math.cos(a), s + t["face"] * math.sin(a)) for a in tours], n)
    profil = [(t["face"], 0.0), (t["face"], 0.003), (t["lunette"], 0.003), (t["lunette"], -t["fond"])]
    for (ra, ha), (rb, hb) in zip(profil, profil[1:]):
        for k, d0 in enumerate(rayon):
            d1 = rayon[(k + 1) % 48]
            p.face([centre + d0 * ra + n * ha, centre + d1 * ra + n * ha, centre + d1 * rb + n * hb,
                    centre + d0 * rb + n * hb], [gris] * 4, (d0 + d1) * (ha - hb) + n * (rb - ra))
    p.face([centre + d * t["lunette"] - n * t["fond"] for d in rayon], [gris] * 48, -n)
    for signe in (-1.0, 1.0):
        tige(p, centre + eu * 0.007 * signe - n * t["fond"], -n, t["sondes"],
             [(0.0, 0.0022), (1.0, 0.0022)], "metal", n_seg=10)


def objet(nom, pieces, materiau):
    """Arrondis lissés, arêtes de plus de 35 degrés gardées vives."""
    maillage = bpy.data.meshes.new(nom)
    bm = bmesh.new()
    couche = bm.loops.layers.uv.new("UVMap")
    for pts, uvs in pieces.faces:
        f = bm.faces.new([bm.verts.new(vers_blender(q)) for q in pts])
        for boucle, t in zip(f.loops, uvs):
            boucle[couche].uv = t
        f.smooth = True
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    for arete in bm.edges:
        arete.smooth = len(arete.link_faces) == 2 and arete.calc_face_angle() < math.radians(35)
    bm.to_mesh(maillage)
    bm.free()
    ob = bpy.data.objects.new(nom, maillage)
    bpy.context.scene.collection.objects.link(ob)
    maillage.materials.append(materiau)


def materiau(image):
    m = bpy.data.materials.new("planche")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.8
    tex = m.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(image)
    m.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    if len(args) != 2:
        sys.exit(__doc__)
    image, sortie = (os.path.abspath(os.path.expanduser(a)) for a in args)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    caisse, faces, frein = construire()
    m = materiau(image)
    objet("caisse", caisse, m)
    objet("faces", faces, m)
    objet("frein-rotor", frein, m)
    bpy.ops.export_scene.gltf(filepath=sortie, export_format="GLB", export_yup=True,
                              export_image_format="JPEG", export_image_quality=90)
    print("planche_se3130 : écrit", sortie)
    D.verifier()
    D.constantes_cpp()


if __name__ == "__main__":
    main()

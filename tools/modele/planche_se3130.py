#!/usr/bin/env python3
"""
planche_se3130.py
Construit sous Blender la planche de bord SE 3130 du modèle libre (alouette.ac)
et l'exporte en .glb : la caisse (pupitre, bandeau, col, capot et sa visière,
boîtier du servo, poignée de frein rotor, compas et lunettes des cadrans et
des voyants) et, à part, les faces des cadrans dessinés (le moteur les éclaire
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


def contour_capot(n_arc=24):
    """Contour du capot en (u, s), sens trigonométrique : flancs droits, sommet
    en arc de cercle. Un point marque, sur chaque flanc, le bas de la visière."""
    u0, u1, s0, s1, r = D.CAPOT
    pts = [(u0, s0), (u1, s0), (u1, D.VISIERE_DEPUIS)]
    a0 = math.acos(u1 / r)
    for k in range(n_arc + 1):
        a = a0 + (math.pi - 2.0 * a0) * k / n_arc
        pts.append((r * math.cos(a), D.ARC_CENTRE + r * math.sin(a)))
    pts.append((u0, D.VISIERE_DEPUIS))
    return pts


def rectangle(u0, u1, s0, s1):
    return [(u0, s0), (u1, s0), (u1, s1), (u0, s1)]


def prisme(p, contour, avant, recul, uv_avant=True, teinte="peinture"):
    """Bloc dont la face avant est 'contour' (u, s) avancée de 'avant' ;
    l'arrière est la face avant décalée de 'recul' (vecteur, repère modèle)."""
    s_mil = sum(s for _, s in contour) / len(contour)
    devant = [V(D.point(u, s, avant)) for u, s in contour]
    derriere = [q + V(recul) for q in devant]
    centre = sum(devant, V((0.0, 0.0, 0.0))) / len(devant)
    gris = aplat(teinte)
    uv_face = [D.uv(u, s) for u, s in contour] if uv_avant else [gris] * len(contour)
    p.face(devant, uv_face, D.normale(s_mil))
    p.face(derriere, [gris] * len(contour), -V(recul))
    for i in range(len(devant)):
        j = (i + 1) % len(devant)
        milieu = (devant[i] + devant[j]) * 0.5
        p.face([devant[i], devant[j], derriere[j], derriere[i]], [gris] * 4, milieu - centre)


def visiere(p):
    """Casquette du capot : une plaque qui prolonge les flancs et le haut du
    capot vers le pilote, en pente douce vers le bas."""
    bord = [(u, s) for u, s in contour_capot() if s >= D.VISIERE_DEPUIS - 1e-9]
    # 'bord' va du flanc droit au flanc gauche en passant par le haut.
    vers_pilote = V((1.0, -0.12, 0.0)).normalized() * D.VISIERE_AVANCEE
    gris = aplat("peinture")
    centre = V(D.point(0.0, D.S_HAUT - 0.08))
    ext, inte = [], []
    for u, s in bord:
        q = V(D.point(u, s))
        dehors = q - centre
        dehors -= V(D.normale(s)) * dehors.dot(V(D.normale(s)))
        dehors.normalize()
        ext.append(q)
        inte.append(q - dehors * D.VISIERE_EPAISSEUR)
    for i in range(len(bord) - 1):
        a, b = ext[i], ext[i + 1]
        c, d = inte[i], inte[i + 1]
        dehors = (a + b) * 0.5 - centre
        p.face([a, b, b + vers_pilote, a + vers_pilote], [gris] * 4, dehors)
        p.face([c, d, d + vers_pilote, c + vers_pilote], [gris] * 4, -dehors)
        p.face([a + vers_pilote, b + vers_pilote, d + vers_pilote, c + vers_pilote], [gris] * 4,
               vers_pilote)
    for i in (0, len(bord) - 1):
        a, c = ext[i], inte[i]
        p.face([a, c, c + vers_pilote, a + vers_pilote], [gris] * 4, V((0.0, -1.0, 0.0)))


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

    # Plaque : bande qui épouse l'olive, 0,3 mm devant.
    lp, hp = D.FREIN_PLAQUE
    ud, sd, ld, hd = D.FREIN_PLAQUE_DESSIN
    coin = lambda x, y: (
        pos(x, y, c * math.sqrt(1.0 - (x / a) ** 2 - (y / b) ** 2) + 0.0003),
        D.uv(ud + x / lp * ld, sd + y / hp * hd))
    xs = [lp * (i / 12 - 0.5) for i in range(13)]
    for x0, x1 in zip(xs, xs[1:]):
        quad = [coin(x0, -hp / 2), coin(x1, -hp / 2), coin(x1, hp / 2), coin(x0, hp / 2)]
        p.face([q for q, _ in quad], [t for _, t in quad], n)


def construire():
    caisse, faces, frein = Pieces(), Pieces(), Pieces()
    recul = (-D.PROFONDEUR, 0.0, 0.0)
    for u0, u1, s0, s1, _ in (D.PUPITRE, D.BANDEAU, D.COL):
        prisme(caisse, rectangle(u0, u1, s0, s1), 0.0, recul)
    prisme(caisse, contour_capot(), 0.0, recul)
    visiere(caisse)
    # Capuchons des lampes de planche, sous la casquette.
    for u, s in D.LAMPES:
        n, eu, es = axes(s)
        boite_arrondie(caisse, D.point(u, s), n, eu, es, 0.020, 0.012, 0.011, 0.003, 0.030, 0.0)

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
    for nom, u, s in D.VOYANTS:
        anneau(caisse, u, s, 0.0, D.VOYANT_RAYON, D.VOYANT_LUNETTE, 0.004, 32)

    # Compas sur le capot : boîte, fenêtre noire et casquette.
    b, f = D.COMPAS_BOITE, D.COMPAS_FENETRE
    boite_arrondie(caisse, (b["x_avant"], (b["bas"] + b["haut"]) / 2, 0.0), V((1.0, 0.0, 0.0)),
                   V((0.0, 0.0, -1.0)), V((0.0, 1.0, 0.0)), b["demi_largeur"],
                   (b["haut"] - b["bas"]) / 2, 0.020, 0.006, 0.0, b["x_arriere"] - b["x_avant"])
    x = b["x_avant"] + 0.0005
    l, h = f["largeur"] * 0.5 + 0.003, f["hauteur"] * 0.5 + 0.003
    noir = aplat("noir")
    caisse.face([(x, f["y"] - h, l), (x, f["y"] - h, -l), (x, f["y"] + h, -l), (x, f["y"] + h, l)],
                [noir] * 4, (1.0, 0.0, 0.0))
    haut = f["y"] + h + 0.002
    boite(caisse, b["x_avant"], b["x_avant"] + 0.025, haut, haut + 0.002, -l - 0.004, l + 0.004)
    return caisse, faces, frein


def objet(nom, pieces, materiau, lisse=False):
    maillage = bpy.data.meshes.new(nom)
    bm = bmesh.new()
    couche = bm.loops.layers.uv.new("UVMap")
    for pts, uvs in pieces.faces:
        f = bm.faces.new([bm.verts.new(vers_blender(q)) for q in pts])
        for boucle, t in zip(f.loops, uvs):
            boucle[couche].uv = t
        f.smooth = lisse
    if lisse:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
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
    objet("frein-rotor", frein, m, lisse=True)
    bpy.ops.export_scene.gltf(filepath=sortie, export_format="GLB", export_yup=True,
                              export_image_format="JPEG", export_jpeg_quality=90)
    print("planche_se3130 : écrit", sortie)
    D.verifier()
    D.constantes_cpp()


if __name__ == "__main__":
    main()

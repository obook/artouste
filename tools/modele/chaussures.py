#!/usr/bin/env python3
"""
chaussures.py
Construit les chaussures montantes des pilotes : tige en cuir brun, semelle à
talon, lacets croisés et leur noeud. Écrit chaussures.ac (objets chaussureG et
chaussureD) et chaussures.png.

La chaussure est dessinée à plat (pointe vers -X, semelle à y = 0, talon à
l'origine), puis basculée autour du talon pour prendre la place des pieds de
general_pilot.ac, dans le repère du pilote.

Usage (depuis la racine du dépôt) :
    tools/.venv/bin/python tools/modele/chaussures.py assets/models/Alouette-II/Models/Pilot

Auteur : O. Booklage
Date : janvier 2027
Licence : GPL v2
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from pieces_moteur import anneaux

# Pied d'origine : talon et inclinaison (TALON et PIED_A_PLAT_DEG dans
# LoadedHelicopterPilote.cpp), milieu de l'avant-pied.
TALON = np.array([-0.464, -0.314])
PENTE = np.radians(57.0)
MILIEU = {"G": 0.0993, "D": -0.0972}

# Profil, de la pointe au talon : x, demi-largeur, hauteur, décalage vers l'extérieur.
PROFIL = np.array([
    (-0.245, 0.000, 0.022, -0.005), (-0.241, 0.014, 0.031, -0.005), (-0.231, 0.026, 0.038, -0.004),
    (-0.215, 0.035, 0.043, -0.003), (-0.190, 0.042, 0.047, -0.001), (-0.165, 0.0435, 0.052, 0.000),
    (-0.135, 0.040, 0.062, 0.000), (-0.105, 0.035, 0.077, -0.002), (-0.080, 0.033, 0.088, -0.004),
    (-0.045, 0.032, 0.090, -0.006), (-0.012, 0.031, 0.090, -0.006), (0.003, 0.025, 0.089, -0.006),
    (0.011, 0.014, 0.087, -0.006), (0.014, 0.000, 0.080, -0.006)])
TOUR = 12                  # facettes d'un côté à l'autre de la tige
BAS_TIGE = 0.010           # la tige s'enfonce dans la semelle
GALBE_Z, GALBE_Y = 0.75, 0.70
SEMELLE, DEBORD = 0.012, 0.004
# Le talon et l'avant-pied touchent le sol, la cambrure entre les deux non.
TALON_X, AVANT_X, APPUI = -0.070, -0.100, 0.008

# Lacets : rangées d'oeillets, écart au milieu et rayon du cordon.
RANGS = (-0.178, -0.160, -0.142, -0.124, -0.106)
OEILLET_Z = 0.014
CORDON = 0.0017

# Image : la tige à gauche (pointe en bas), les teintes unies à droite.
COTE = 512
TIGE_PX = 384
CUIR, LANGUETTE, FIL = (78, 50, 33), (55, 35, 24), (140, 108, 74)
TEINTES = {"semelle": (26, 24, 22), "lacet": (34, 25, 20)}


def profil(x):
    """Demi-largeur, hauteur et décalage de la tige en x."""
    return [np.interp(x, PROFIL[:, 0], PROFIL[:, k]) for k in (1, 2, 3)]


def dessus(x, z):
    """Hauteur du cuir en (x, z), z compté depuis le milieu de la tige."""
    large, haut, _ = profil(x)
    c = np.clip(np.abs(z) / np.maximum(large, 1e-6), 0.0, 1.0) ** (1.0 / GALBE_Z)
    return BAS_TIGE + (haut - BAS_TIGE) * (1.0 - c * c) ** (0.5 * GALBE_Y)


def tige():
    """Peau de cuir ; l'UV déroule la tige, le dessus du pied au milieu."""
    angles = np.linspace(0.0, np.pi, TOUR + 1)
    c, s = np.cos(angles), np.maximum(np.sin(angles), 0.0)
    points, uv = [], []
    for x, large, haut, ecart in PROFIL:
        z = large * np.sign(c) * np.abs(c) ** GALBE_Z + ecart
        y = BAS_TIGE + (haut - BAS_TIGE) * s ** GALBE_Y
        points.append(np.column_stack([np.full(TOUR + 1, x), y, z]))
        v = (x - PROFIL[0, 0]) / (PROFIL[-1, 0] - PROFIL[0, 0])
        uv.append(np.column_stack([angles / np.pi * TIGE_PX / COTE, np.full(TOUR + 1, v)]))
    n = TOUR + 1
    faces = [(i * n + k, i * n + k + 1, (i + 1) * n + k + 1, (i + 1) * n + k)
             for i in range(len(PROFIL) - 1) for k in range(TOUR)]
    return np.concatenate(points), faces, np.concatenate(uv)


def dalle(lignes, bas, haut):
    """Tranche de semelle sous les stations données du profil."""
    bords = []
    for x, large, _, ecart in lignes:
        d = large + DEBORD
        bords.append((x, ecart - d, ecart + d))
    # La semelle déborde aussi devant et derrière.
    bords[0] = (bords[0][0] - 0.5 * DEBORD, *bords[0][1:])
    bords[-1] = (bords[-1][0] + 0.5 * DEBORD, *bords[-1][1:])
    points = np.array([(x, y, z) for x, z0, z1 in bords for y, z in ((bas, z0), (bas, z1), (haut, z1), (haut, z0))])
    faces = [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k)
             for i in range(len(bords) - 1) for k in range(4)]
    fin = (len(bords) - 1) * 4
    return points, faces + [(3, 2, 1, 0), (fin, fin + 1, fin + 2, fin + 3)]


def cordon(x, z, leve=0.0):
    """Lacet posé sur le cuir le long des points (x, z)."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    y = dessus(x, z) + CORDON + leve
    return anneaux(np.column_stack([x, y, z + profil(x)[2]]), CORDON, cotes=5, bouts=True)


def lacets():
    t = np.linspace(-1.0, 1.0, 5)
    brins = [cordon(np.full(5, RANGS[0]), OEILLET_Z * t)]
    for a, b in zip(RANGS, RANGS[1:]):
        x = 0.5 * (a + b) + 0.5 * (b - a) * t
        # Un brin passe sur l'autre au milieu.
        brins += [cordon(x, OEILLET_Z * t), cordon(x, -OEILLET_Z * t, 0.0022 * (1.0 - t * t))]
    # Noeud : deux boucles couchées sur les côtés et deux bouts libres.
    noeud = RANGS[-1] + 0.003
    b = np.linspace(0.0, 1.0, 9)
    for cote in (-1.0, 1.0):
        brins.append(cordon(noeud - 0.004 - 0.009 * np.sin(2.0 * np.pi * b) - 0.010 * np.sin(np.pi * b),
                            cote * 0.030 * np.sin(np.pi * b), 0.003 + 0.003 * np.sin(np.pi * b)))
        f = np.linspace(0.0, 1.0, 5)
        brins.append(cordon(noeud - 0.030 * f, cote * (0.004 + 0.017 * f), 0.004 * (1.0 - f)))
    brins.append(cordon(np.full(3, noeud), [-0.0045, 0.0, 0.0045], 0.0035))
    return brins


def dehors(points, faces):
    """Retourne les faces si la peau regarde vers l'intérieur."""
    centre = points.mean(0)
    volume = 0.0
    for f in faces:
        p = points[list(f)] - centre
        volume += sum(np.dot(p[0], np.cross(p[k], p[k + 1])) for k in range(1, len(f) - 1))
    return faces if volume > 0.0 else [f[::-1] for f in faces]


def en_place(points, cote):
    """De la chaussure à plat au repère du pilote ; le pied droit est en miroir."""
    x, y, z = points.T
    sens = 1.0 if cote == "G" else -1.0
    c, s = np.cos(PENTE), np.sin(PENTE)
    return np.column_stack([TALON[0] + x * c + y * s, TALON[1] - x * s + y * c, MILIEU[cote] + sens * z])


def uv_teinte(nom):
    i = list(TEINTES).index(nom)
    return ((TIGE_PX + 0.5 * (COTE - TIGE_PX)) / COTE, 1.0 - (i + 0.5) / len(TEINTES))


def objet(cote):
    x = PROFIL[:, 0]
    semelle = [dalle(PROFIL, 0.0, SEMELLE), dalle(PROFIL[x > TALON_X], -APPUI, 0.001),
               dalle(PROFIL[x < AVANT_X], -APPUI, 0.001)]
    pieces = [tige()]
    pieces += [(p, f, np.tile(uv_teinte("semelle"), (len(p), 1))) for p, f in semelle]
    pieces += [(p, f, np.tile(uv_teinte("lacet"), (len(p), 1))) for p, f in lacets()]
    sommets, surfaces, debut = [], [], 0
    for points, faces, uv in pieces:
        points = en_place(points, cote)
        sommets += [f"{x:.5f} {y:.5f} {z:.5f}" for x, y, z in points]
        for f in dehors(points, faces):
            surfaces += ["SURF 0x10", "mat 0", f"refs {len(f)}"]
            surfaces += [f"{debut + k} {uv[k][0]:.5f} {uv[k][1]:.5f}" for k in f]
        debut += len(points)
    nombre = sum(1 for s in surfaces if s.startswith("SURF"))
    triangles = sum(int(s.split()[1]) - 2 for s in surfaces if s.startswith("refs"))
    print(f"[chaussures] {cote} : {len(sommets)} sommets, {triangles} triangles")
    return ["OBJECT poly", f'name "chaussure{cote}"', 'texture "chaussures.png"', f"numvert {len(sommets)}",
            *sommets, f"numsurf {nombre}", *surfaces, "kids 0"]


def pixel(x, z):
    """Point de l'image pour (x, z) sur le dessus du pied."""
    large = float(profil(x)[0])
    c = np.sign(z) * min(1.0, abs(z) / large) ** (1.0 / GALBE_Z)
    v = (x - PROFIL[0, 0]) / (PROFIL[-1, 0] - PROFIL[0, 0])
    return np.arccos(c) / np.pi * TIGE_PX, (1.0 - v) * COTE


def image():
    hasard = np.random.default_rng(1956)
    im = Image.new("RGB", (COTE, COTE), CUIR)
    d = ImageDraw.Draw(im)

    # Languette entre les deux rangs d'oeillets, puis le bord des quartiers.
    xs = np.linspace(RANGS[0] - 0.008, 0.0, 24)
    gauche = [pixel(x, -0.008) for x in xs]
    droite = [pixel(x, 0.008) for x in xs]
    d.polygon(gauche + droite[::-1], fill=LANGUETTE)
    for bord in (gauche, droite):
        d.line(bord, fill=(44, 27, 17), width=3)

    def couture(points):
        """Fil clair, un point sur deux."""
        points = np.array(points)
        for a, b in zip(points[::2], points[1::2]):
            d.line([tuple(a), tuple(b)], fill=FIL, width=2)

    for z in (-0.021, 0.021):
        couture([pixel(x, z) for x in np.linspace(RANGS[0] - 0.006, -0.03, 60)])
    # Bout rapporté : deux piqûres et un trait d'ombre.
    for x in (-0.200, -0.1965):
        y = pixel(x, 0.0)[1]
        couture([(u, y) for u in np.linspace(0, TIGE_PX, 110)])
    y = pixel(-0.2025, 0.0)[1]
    d.line([(0, y), (TIGE_PX, y)], fill=(62, 38, 23), width=3)
    for x in RANGS:
        for z in (-OEILLET_Z, OEILLET_Z):
            u, v = pixel(x, z)
            d.ellipse([u - 6, v - 6, u + 6, v + 6], fill=(150, 124, 78))
            d.ellipse([u - 3, v - 3, u + 3, v + 3], fill=(24, 18, 14))

    # Cuir : taches larges, grain fin, plis de marche, bout usé et bas sali.
    a = np.asarray(im).astype(float)
    taches = Image.fromarray((hasard.random((16, 16)) * 255).astype("uint8")).resize((COTE, COTE), Image.BICUBIC)
    a *= (0.86 + 0.26 * np.asarray(taches) / 255.0 + hasard.normal(0.0, 0.035, (COTE, COTE)))[..., None]
    v, u = np.mgrid[0:COTE, 0:COTE]
    for x in (-0.172, -0.158, -0.147):
        pli = pixel(x, 0.0)[1] + 5.0 * np.sin(u / 31.0)
        a *= (1.0 - 0.22 * np.exp(-((v - pli) / 3.0) ** 2))[..., None]
    bord = np.minimum(u, TIGE_PX - u) / TIGE_PX
    a *= (0.62 + 0.38 * np.clip(bord / 0.16, 0.0, 1.0))[..., None]
    bout = np.exp(-((v - COTE) / 50.0) ** 2) * np.clip(1.0 - np.abs(u / TIGE_PX - 0.5) * 2.0, 0.0, 1.0)
    a += bout[..., None] * np.array([34.0, 26.0, 18.0])
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.6))

    d = ImageDraw.Draw(im)
    pas = COTE // len(TEINTES)
    for i, teinte in enumerate(TEINTES.values()):
        d.rectangle([TIGE_PX, i * pas, COTE, (i + 1) * pas], fill=teinte)
    return im


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    dossier = Path(sys.argv[1])
    lignes = ["AC3Db", 'MATERIAL "cuir" rgb 1 1 1  amb 1 1 1  emis 0 0 0  spec 0.5 0.5 0.5  shi 64  trans 0',
              "OBJECT world", "kids 2", *objet("G"), *objet("D"), ""]
    (dossier / "chaussures.ac").write_text("\n".join(lignes))
    image().save(dossier / "chaussures.png")


if __name__ == "__main__":
    main()

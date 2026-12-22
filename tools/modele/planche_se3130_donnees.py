#!/usr/bin/env python3
"""
planche_se3130_donnees.py
Données communes de la planche de bord SE 3130 du modèle libre (alouette.ac) :
silhouette, cadrans, voyants et compas, d'après le manuel de vol (figure 2-5a,
docs/tableau-de-bord/al2m3a.jpeg). Lues par planche_se3130_texture.py (le
dessin) et planche_se3130.py (la géométrie, sous Blender) ; les positions des
pièces animées sont recopiées dans src/render/LoadedHelicopterPlanche.cpp et
LoadedHelicopterDetail.hpp : lancé seul, ce fichier vérifie ses données et les
affiche.

Usage :
    python3 tools/modele/planche_se3130_donnees.py

Repère du modèle (celui des .ac du poste) : x vers la queue (le pilote est du
côté des x croissants), y vers le haut, z latéral (droite du pilote vers -z).

La face avant de la planche est une bande pliée : un profil (vu de côté) monte
du plancher, vertical pour le pupitre, puis incliné pour le col et le capot.
Un point de la face se repère par (u, s) : u vers la droite du pilote, s la
longueur parcourue sur le profil depuis le plancher. La texture est dessinée
dans ces coordonnées : elle se plaque sur la face sans déformation.

Auteur : O. Booklage
Date : décembre 2026
Licence : GPL v2
"""

import math

# Profil de la face avant, du plancher au haut du capot : (x, y) en m.
# Pupitre et bandeau verticaux, col incliné de 15 deg, capot de 18 deg. Le
# haut du capot reste sous l'oeil du pilote (y = -0,091), à 0,75 m de lui.
# Cotes relevées sur le modèle commercial (cotes seulement, aucune
# géométrie reprise) : capot de 0,36 m de large et 0,32 m de haut le long de
# sa pente, sommet en arc de 0,266 m de rayon, cadrans espacés de 113 mm et
# rangées de 111 mm, casquette de 11 cm (8 ici, l'oeil du modèle libre est
# plus bas), section basse de 0,21 m ; peinture olive foncé.
_Y3 = -0.125
_Y2 = _Y3 - 0.32 * math.cos(math.radians(18))
_Y1 = _Y2 - 0.135
_X0, _Y0 = -4.240, -0.876
_X2 = _X0 - (_Y2 - _Y1) * math.tan(math.radians(15))
_X3 = _X2 - (_Y3 - _Y2) * math.tan(math.radians(18))
PROFIL = [(_X0, _Y0), (_X0, _Y1), (_X2, _Y2), (_X3, _Y3)]


def _longueurs():
    s = [0.0]
    for (xa, ya), (xb, yb) in zip(PROFIL, PROFIL[1:]):
        s.append(s[-1] + math.hypot(xb - xa, yb - ya))
    return s


PLIS = _longueurs()  # s de chaque point du profil
S_COL, S_CAPOT, S_HAUT = PLIS[1], PLIS[2], PLIS[3]


def _segment(s):
    for i in range(len(PROFIL) - 1):
        if s < PLIS[i + 1] or i == len(PROFIL) - 2:
            return i
    return len(PROFIL) - 2


def normale(s):
    """Normale de la face au niveau 's', vers le pilote : (x, y, z)."""
    i = _segment(s)
    (xa, ya), (xb, yb) = PROFIL[i], PROFIL[i + 1]
    l = math.hypot(xb - xa, yb - ya)
    return ((yb - ya) / l, -(xb - xa) / l, 0.0)


def point(u, s, avance=0.0):
    """Point (x, y, z) de la face en (u, s), avancé de 'avance' m vers le pilote."""
    i = _segment(s)
    (xa, ya), (xb, yb) = PROFIL[i], PROFIL[i + 1]
    t = (s - PLIS[i]) / (PLIS[i + 1] - PLIS[i])
    n = normale(s)
    return (xa + t * (xb - xa) + avance * n[0], ya + t * (yb - ya) + avance * n[1], -u)


# Blocs de la caisse : (u gauche, u droite, s bas, s haut, rayon des coins du
# haut). Chacun tient sur un seul pli ; il s'enfonce dans le nez de PROFONDEUR.
PROFONDEUR = 0.18
PUPITRE = (-0.100, 0.100, 0.0, 0.192, 0.0)
BANDEAU = (-0.130, 0.130, 0.192, S_COL, 0.0)
COL = (-0.120, 0.120, S_COL, S_CAPOT, 0.0)
CAPOT = (-0.180, 0.180, S_CAPOT, S_HAUT, 0.266)  # dernier nombre : rayon de l'arc du sommet
BLOCS = [PUPITRE, BANDEAU, COL, CAPOT]

# Plaques vissées (s bas, s haut) : trois rangées du bandeau (interrupteurs,
# disjoncteurs, voyants), trois du pupitre (leviers, radio, interphone).
PLAQUES_BANDEAU = [(0.192, 0.228), (0.228, 0.266), (0.266, S_COL)]
PLAQUES_PUPITRE = [(0.0, 0.045), (0.045, 0.125), (0.125, 0.192)]
RANG_INTERRUPTEURS = 0.205
RANG_DISJONCTEURS = 0.240

# Boîtier du manomètre de servocommande (13), en saillie à gauche du col.
BOITIER_SERVO = (-0.190, -0.126, S_COL + 0.020, S_COL + 0.120)
BOITIER_SERVO_AVANCE = 0.022

# Cadrans : nom, u, s, rayon de la lunette (bord extérieur), rayon de la face
# (0 : instrument FlightGear posé là, sans face dessinée), avance de la
# surface qui les porte. Rangées du manuel : tachymètre, vario, anémomètre ;
# unité triple, altimètre, pas ; voltmètre, montre, carburant ; servo à part.
# Au-dessus des cadrans, la bande des voyants du capot.
_R2 = S_CAPOT + 0.084
_R1 = _R2 + 0.111
_R3 = S_COL + 0.066
CADRANS = [
    ("tachymetre", -0.113, _R1, 0.040, 0.0360, 0.0),
    ("vario", 0.000, _R1, 0.040, 0.0, 0.0),
    ("anemometre", 0.113, _R1, 0.040, 0.0360, 0.0),
    ("triple", -0.113, _R2, 0.043, 0.0390, 0.0),
    ("altimetre", 0.000, _R2, 0.040, 0.0, 0.0),
    ("pas", 0.113, _R2, 0.040, 0.0360, 0.0),
    ("volts", -0.078, _R3, 0.031, 0.0280, 0.0),
    ("montre", 0.000, _R3 + 0.004, 0.032, 0.0290, 0.0),
    ("carburant", 0.078, _R3, 0.031, 0.0280, 0.0),
    ("servo", -0.158, S_COL + 0.070, 0.025, 0.0210, BOITIER_SERVO_AVANCE),
]

# Sommet du capot : les flancs droits s'arrêtent où l'arc les rejoint.
ARC_CENTRE = _R1 - 0.141
ARC_DEPART = ARC_CENTRE + math.sqrt(CAPOT[4] ** 2 - CAPOT[1] ** 2)

# Casquette : avancée vers le pilote, épaisseur (m), et bas de la partie du
# contour qu'elle suit (en s). Deux capuchons de lampe dessous.
VISIERE_AVANCEE = 0.08
VISIERE_EPAISSEUR = 0.003
VISIERE_DEPUIS = _R1 - 0.04
LAMPES = [(-0.090, _R1 + 0.094), (0.090, _R1 + 0.094)]

# Poignée de frein rotor (12), en haut du col : olive rouge et sa plaque, sur
# une tige qui sort du col quand le moteur la tire. Mêmes cotes que sur la
# cellule 3dexport (convertir_3dexport.py), en mètres.
FREIN_ROTOR = (-0.100, -0.045, S_CAPOT - 0.026, S_CAPOT - 0.010)
FREIN_OLIVE = (0.070, 0.020, 0.016)  # longueur, hauteur, épaisseur
FREIN_PLAQUE = (0.034, 0.005)
FREIN_TIGE_RAYON = 0.004
FREIN_ROTOR_COURSE = 0.025  # tirée de 25 mm vers le pilote, frein serré

# Graduations relevées sur le manuel de vol (figure 1-1, al2m10.jpeg) :
# (valeur, angle en degrés depuis midi, sens horaire). Recopiées dans
# src/render/PlancheBord.hpp (GRAD_*_SE3130).
GRADUATIONS = {
    "turbine": [(0, -160), (10000, -90), (20000, 0), (30000, 90), (40000, 160)],
    "rotor": [(0, -150), (100, -90), (200, -7), (300, 70), (350, 109), (400, 143), (420, 155)],
    "anemometre": [(20, -172), (40, -125), (60, -55), (80, 5), (100, 58), (120, 115),
                   (140, 155)],
    "pas": [(6, -70), (20, 65)],
    "huile_bar": [(0, 100), (6, 15)],
}

# Lunettes : hauteur au-dessus de la surface ; faces : avance (en retrait).
LUNETTE_HAUTEUR = 0.006
FACE_AVANCE = 0.001

# Voyants (repères du manuel) : nom, u, s. Coupoles posées par le moteur.
VOYANT_RAYON = 0.0086
VOYANT_LUNETTE = 0.0120
RANG_VOYANTS = S_COL - 0.020
VOYANTS = [
    ("huile_btp", -0.060, _R1 + 0.072),      # 6, rouge, en haut du capot
    ("relais", -0.080, RANG_VOYANTS),        # 17, rouge
    ("demarreur", -0.050, RANG_VOYANTS),     # 19, vert
    ("micropompe", -0.020, RANG_VOYANTS),    # 20, ambre
    ("generatrice", 0.050, RANG_VOYANTS),    # 48, rouge
    ("pression_carburant", 0.060, _R1 + 0.072),  # 9, rouge, en haut du capot
]

# Compas magnétique (3) posé sur le capot, fenêtre face au pilote, et sa
# casquette (2). Mêmes dimensions de fenêtre que le poste 3dexport.
COMPAS_BOITE = dict(x_avant=_X3 + 0.020, x_arriere=_X3 - 0.055, bas=_Y3, haut=_Y3 + 0.068,
                    demi_largeur=0.0375)
COMPAS_FENETRE = dict(y=_Y3 + 0.035, largeur=0.030, hauteur=0.016)

# Texture : la face dépliée, de U0 à U1 et de 0 à S1, en LARGEUR x HAUTEUR px.
U0, U1, S1 = -0.23, 0.23, 0.84
LARGEUR, HAUTEUR = 1024, 2048

# Aplats de couleur, dans la bande libre au-dessus du capot : (u, s) du
# centre. Les pièces sans dessin (flancs, visière, compas, lunettes) y
# prennent leur couleur.
APLATS = {
    "peinture": (-0.16, 0.81),
    "lunette": (-0.08, 0.81),
    "rouge": (0.0, 0.81),
    "noir": (0.08, 0.81),
    "metal": (0.16, 0.81),
}
APLAT_DEMI = 0.03  # demi-côté d'un aplat, m
# Dessin de la plaque du frein, agrandi, au bas de l'aplat "metal" : (u, s) du
# centre, largeur, hauteur.
FREIN_PLAQUE_DESSIN = (0.16, 0.792, 0.0544, 0.008)


def uv(u, s):
    """Coordonnées de texture du point (u, s) de la face (v vers le haut)."""
    return ((u - U0) / (U1 - U0), s / S1)


def pixel(u, s):
    """Pixel (x, y) de la texture pour le point (u, s) (y vers le bas)."""
    return ((u - U0) / (U1 - U0) * LARGEUR, (1.0 - s / S1) * HAUTEUR)


def metres_en_px(m):
    return m / (U1 - U0) * LARGEUR


def constantes_cpp():
    """Positions des pièces animées, dans le repère du modèle."""
    f3 = lambda v: "{%.4ff, %.4ff, %.4ff}" % tuple(0.0 if abs(x) < 5e-5 else x for x in v)
    print("--- cadrans : centre de la face, normale, rayon ---")
    for nom, u, s, r_lun, r_face, base in CADRANS:
        if r_face > 0.0:
            print(nom, f3(point(u, s, base + FACE_AVANCE)), f3(normale(s)), r_face)
        else:
            print(nom, "(FlightGear)", f3(point(u, s, base)), f3(normale(s)), 2 * r_lun)
    print("--- graduations : n, valeurs, angles ---")
    for nom, table in GRADUATIONS.items():
        print(nom, "{%d, {%s}, {%s}}" % (len(table), ", ".join("%.1ff" % v for v, _ in table),
                                         ", ".join("%.1ff" % a for _, a in table)))
    print("--- voyants : centre, normale ---")
    for nom, u, s in VOYANTS:
        print(nom, f3(point(u, s)), f3(normale(s)))
    print("--- compas : centre de la fenêtre ---")
    print(f3((COMPAS_BOITE["x_avant"], COMPAS_FENETRE["y"], 0.0)))


def verifier():
    """Profil continu aux plis ; cadrans et voyants dans leur bloc ; tables
    de graduation croissantes."""
    for nom, table in GRADUATIONS.items():
        assert all(a[0] < b[0] for a, b in zip(table, table[1:])), nom
    for s in PLIS[1:-1]:
        assert math.dist(point(0.1, s - 1e-9), point(0.1, s)) < 1e-6, s
    boitier = (*BOITIER_SERVO, 0.0)
    for nom, u, s, r, _, base in CADRANS + [(n, u, s, VOYANT_LUNETTE, 0, 0) for n, u, s in VOYANTS]:
        u0, u1, s0, s1, _ = boitier if base > 0.0 else next(b for b in BLOCS if b[2] <= s < b[3])
        assert u0 <= u - r and u + r <= u1 and s0 <= s - r and s + r <= s1, nom


if __name__ == "__main__":
    verifier()
    constantes_cpp()

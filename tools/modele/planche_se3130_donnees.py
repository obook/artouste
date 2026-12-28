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
# Pupitre, bandeau et col inclinés de 22 deg, capot de 18 deg. Le
# haut du capot reste sous l'oeil du pilote (y = -0,091), à 0,75 m de lui.
# Cotes relevées sur le modèle commercial (cotes seulement, aucune
# géométrie reprise) : capot de 0,36 m de large et 0,32 m de haut le long de
# sa pente, sommet en arc de 0,266 m de rayon, cadrans espacés de 113 mm et
# rangées de 111 mm, casquette de 11 cm (8 ici, l'oeil du modèle libre est
# plus bas), section basse de 0,21 m.
_Y3 = -0.125
_Y2 = _Y3 - 0.32 * math.cos(math.radians(18))
_Y1 = _Y2 - 0.135
_Y0 = -0.876
_X2 = -4.2762
# Du capot au plancher, une seule pente (photos d'appareils réels).
_PENTE_COLONNE = math.tan(math.radians(22))
_X1 = _X2 + (_Y2 - _Y1) * _PENTE_COLONNE
_X0 = _X2 + (_Y2 - _Y0) * _PENTE_COLONNE
_X3 = _X2 - (_Y3 - _Y2) * math.tan(math.radians(18))
PROFIL = [(_X0, _Y0), (_X1, _Y1), (_X2, _Y2), (_X3, _Y3)]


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
# haut). Chacun tient sur un seul pli ; son dos est à CAPOT_FOND.
# Dos vertical du capot et de la colonne. Le nez est à x = -4,60 en haut.
CAPOT_FOND = -4.560
# Caisson nervuré entre la colonne et la tôle du nez : demi-largeur, dessus,
# rayon des arêtes, nervures. NEZ est la tôle relevée dans alouette.ac, (y, x).
CAISSON = dict(demi=0.125, haut=-0.500, rayon=0.030, nervures=(-4.62, -4.69, -4.76))
NERVURE = (0.012, 0.006)  # demi-largeur, relief
NEZ = [(-0.876, -4.830), (-0.80, -4.822), (-0.70, -4.838), (-0.60, -4.841), (-0.50, -4.827)]
# Pied devant la colonne, vers les sièges : demi-largeur, avancée, hauteur
# contre la colonne et au bout. Il porte les trois leviers.
PIED = dict(demi=0.085, avance=0.170, haut=0.060, bout=0.035)
LEVIER_HAUTEUR = 0.085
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
# Boîtier de complément à droite du capot : virage et bille, air extérieur.
BOITIER_DROIT = (0.188, 0.288, S_CAPOT + 0.010, S_CAPOT + 0.200)
BOITIER_DROIT_AVANCE, BOITIER_DROIT_FOND = 0.004, -0.110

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
    ("virage", 0.238, S_CAPOT + 0.151, 0.036, 0.0320, BOITIER_DROIT_AVANCE),
    ("air", 0.238, S_CAPOT + 0.059, 0.036, 0.0320, BOITIER_DROIT_AVANCE),
]

# Centre de l'arc du sommet du capot, en s.
ARC_CENTRE = _R1 - 0.141

# Coins arrondis entre les flancs et l'arc, arête adoucie des autres blocs.
CAPOT_COIN = 0.022
ARETE = 0.0015

# Casquette, d'après les photos d'appareils réels : une seule tôle fine, du dos
# du capot jusqu'au bord, coupée en biais sur les flancs et évasée vers le
# pilote. Sans l'évasement, le flanc droit lui cacherait l'anémomètre.
CASQUETTE_HAUT = 0.130
CASQUETTE_BAS = 0.015
CASQUETTE_DEHORS = 0.002   # débord hors du capot
CASQUETTE_DEDANS = 0.001   # débord sur la planche
CASQUETTE_EVASEMENT = (0.20, 0.06)  # sur les flancs, en haut (m par m d'avance)

# Lampes sous la casquette et support vissé entre elles. Courtes et écartées :
# plus près du centre, celle de droite cache un voyant au pilote.
LAMPES = [(-0.101, _R1 + 0.066), (0.101, _R1 + 0.066)]
SUPPORT = (0.0, _R1 + 0.080)

# Vis d'un cadran : place en part du rayon de la lunette, rayon, hauteur.
VIS_PART, VIS_RAYON, VIS_HAUTEUR = 0.90, 0.0032, 0.0022

# Poignée de frein rotor (12), en haut du col : olive rouge et sa plaque, sur
# une tige qui sort du col quand le moteur la tire. Mêmes cotes que sur la
# cellule 3dexport (convertir_3dexport.py), en mètres.
FREIN_ROTOR = (-0.100, -0.045, S_CAPOT - 0.026, S_CAPOT - 0.010)
FREIN_OLIVE = (0.070, 0.020, 0.016)  # longueur, hauteur, épaisseur
FREIN_PLAQUE = (0.034, 0.005)
FREIN_TIGE_RAYON = 0.004
FREIN_ROTOR_COURSE = 0.025  # tirée de 25 mm vers le pilote, frein serré

# Graduations : (valeur, angle depuis midi, sens horaire). À recopier dans
# src/render/PlancheBord.hpp. Turbine, rotor, pas et huile : manuel de vol
# (al2m10.jpeg). Anémomètre et carburant : photo d'un SA 318 de l'ALAT.
GRADUATIONS = {
    "turbine": [(0, -160), (10000, -90), (20000, 0), (30000, 90), (40000, 160)],
    "rotor": [(0, -150), (100, -90), (200, -7), (300, 70), (350, 109), (400, 143), (420, 155)],
    "anemometre": [(0, -180), (50, -154), (100, -82), (150, 3), (200, 78), (250, 147)],
    # Montée en m/s, comme le HUD (hm/mn sur la photo).
    "vario": [(0, -90), (2, -53), (5, -8), (8, 30), (10, 55), (12, 85)],
    "carburant": [(0, -54), (100, -36), (200, -12), (300, 13), (400, 30), (500, 41), (580, 48)],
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

# Commandes en relief : (u, s, nom), et le rayon pour les boutons.
INTERRUPTEURS = [(0.015, RANG_VOYANTS - 0.002, "MOTEUR"), (0.090, RANG_VOYANTS - 0.002, "GÉNÉ"),
                 (0.120, RANG_VOYANTS - 0.002, "BATT"), (0.075, 0.064, "MARCHE")]
INTERRUPTEURS += [(-0.114 + i * 0.038, RANG_INTERRUPTEURS, nom) for i, nom in enumerate(
    ["POMPE", "FEUX POS.", "ANTICOLL.", "PHARE", "CABINE", "UV", "INTERPH."])]
DISJONCTEURS = [(-0.115 + i * 0.023, RANG_DISJONCTEURS, nom) for i, nom in enumerate(
    ["DÉM.", "INSTR.", "RADIO", "PHARE", "FEUX", "CAB.", "UV", "SECOURS", "PRISE", "JAUGE",
     "POMPE"])]
BOUTONS = [(-0.065, 0.157, 0.009, "VOL."), (-0.030, 0.157, 0.009, "SÉLECT."),
           (0.005, 0.157, 0.009, "SQUELCH"), (-0.060, 0.068, 0.009, "MHz"),
           (-0.020, 0.068, 0.007, None), (0.035, 0.068, 0.009, "kHz")]
LEVIERS = [(-0.045, "rouge"), (0.0, "noir"), (0.045, "metal")]  # sur le pied : u, teinte

# Modules en saillie du pupitre (interphone, radio) : u, s, relief ; afficheurs
# de la radio et étoile du robinet de compensation (64).
MODULE_RELIEF = 0.008
MODULES = [(-0.092, 0.092, 0.128, 0.190), (-0.092, 0.092, 0.047, 0.124)]
AFFICHEURS = [(-0.082, -0.010, 0.089, 0.111), (0.010, 0.082, 0.089, 0.111)]
ETOILE = (0.060, 0.158, 0.014, 0.007)  # u, s, rayon des pointes, des creux

# Compas magnétique (3) suspendu au montant central de la verrière, dont le
# dessous est à y = 0,202 pour ce x. Fenêtre penchée vers le pilote, mêmes
# dimensions que sur le poste 3dexport.
COMPAS_CENTRE = (-4.320, 0.040)
COMPAS_PENTE = math.radians(10)
COMPAS_RAYON, COMPAS_HAUTEUR = 0.034, 0.066
COMPAS_FENETRE = dict(avance=0.0395, largeur=0.030, hauteur=0.016)
COMPAS_MONTANT = (0.202, math.radians(36.4))  # y du dessous et pente du montant


def compas():
    """Centre de la fenêtre du compas et normale, dans le repère du modèle."""
    n = (math.cos(COMPAS_PENTE), -math.sin(COMPAS_PENTE), 0.0)
    a = COMPAS_FENETRE["avance"]
    return (COMPAS_CENTRE[0] + a * n[0], COMPAS_CENTRE[1] + a * n[1], 0.0), n


# Texture : la face dépliée, de U0 à U1 et de 0 à S1, en LARGEUR x HAUTEUR px.
# Même échelle sur les deux axes, sinon les cadrans deviennent ovales.
U0, U1, S1 = -0.23, 0.23, 0.92
LARGEUR, HAUTEUR = 1024, 2048

# Aplats de couleur, dans la bande libre au-dessus du capot : (u, s) du
# centre. Les pièces sans dessin (flancs, visière, compas, lunettes) y
# prennent leur couleur.
APLATS = {
    "peinture": (-0.16, 0.885),
    "lunette": (-0.08, 0.885),
    "rouge": (0.0, 0.885),
    "noir": (0.08, 0.885),
    "metal": (0.16, 0.885),
}
APLAT_DEMI = 0.03  # demi-côté d'un aplat, m
# Dessin de la plaque du frein, agrandi, au bas de l'aplat "metal" : (u, s) du
# centre, largeur, hauteur.
FREIN_PLAQUE_DESSIN = (0.16, 0.867, 0.0544, 0.008)
# Vitre des lampes, au bas de l'aplat "rouge" : trop sombre pour passer pour
# un voyant allumé. (u, s) du centre et demi-côté.
VITRE_DESSIN = (0.0, 0.865, 0.008)


def _place(u, s):
    """Le boîtier de droite déborde de la texture : il est dessiné plus bas,
    dans la bande libre à droite de la colonne."""
    u0, _, s0, s1 = BOITIER_DROIT
    dedans = u > u0 - 0.004 and s0 - 0.004 < s < s1 + 0.004
    return (u - 0.062, s - 0.350) if dedans else (u, s)


def uv(u, s):
    """Coordonnées de texture du point (u, s) de la face (v vers le haut)."""
    u, s = _place(u, s)
    return ((u - U0) / (U1 - U0), s / S1)


def pixel(u, s):
    """Pixel (x, y) de la texture pour le point (u, s) (y vers le bas)."""
    u, s = _place(u, s)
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
    print(*(f3(v) for v in compas()))


def verifier():
    """Profil continu aux plis ; cadrans et voyants dans leur bloc ; tables
    de graduation croissantes."""
    for nom, table in GRADUATIONS.items():
        assert all(a[0] < b[0] for a, b in zip(table, table[1:])), nom
    for s in PLIS[1:-1]:
        assert math.dist(point(0.1, s - 1e-9), point(0.1, s)) < 1e-6, s
    for nom, u, s, r, _, base in CADRANS + [(n, u, s, VOYANT_LUNETTE, 0, 0) for n, u, s in VOYANTS]:
        boitier = BOITIER_DROIT if u > 0.0 else BOITIER_SERVO
        u0, u1, s0, s1 = boitier if base > 0.0 else next(b for b in BLOCS if b[2] <= s < b[3])[:4]
        assert u0 <= u - r and u + r <= u1 and s0 <= s - r and s + r <= s1, nom


if __name__ == "__main__":
    verifier()
    constantes_cpp()

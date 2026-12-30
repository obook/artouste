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
# haut du capot reste sous l'oeil du pilote (y = 0,063), à 0,75 m de lui.
# Cotes relevées sur le modèle commercial (cotes seulement, aucune
# géométrie reprise) : capot de 0,36 m de large et 0,32 m de haut le long de
# sa pente, sommet en arc de 0,266 m de rayon, cadrans espacés de 113 mm et
# rangées de 111 mm, casquette de 11 cm (13 ici), section basse de 0,21 m.
# RELEVE monte toute la planche pour dégager les voyants du bas à l'écran ; un
# socle comble l'écart avec le plancher.
RELEVE = 0.050
_Y3 = -0.125 + RELEVE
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


# s part du bas du pupitre : le socle, au-dessous, a des s négatifs.
S_BAS = -RELEVE / math.cos(math.radians(22))


def _longueurs():
    s = [S_BAS]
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
# Le dos du capot est parallèle à sa face (photos d'appareils réels), à cette
# profondeur. Celui de la colonne est vertical, sous l'arête basse du capot.
CAPOT_PROFONDEUR = 0.100
CAPOT_FOND = _X2 - CAPOT_PROFONDEUR * math.cos(math.radians(18))
# Caisson nervuré entre la colonne et la tôle du nez : demi-largeur, dessus,
# rayon des arêtes, nervures. NEZ est la tôle relevée dans alouette.ac, (y, x).
CAISSON = dict(demi=0.125, haut=-0.500, rayon=0.030, nervures=(-4.41, -4.48, -4.55, -4.62, -4.69, -4.76))
NERVURE = (0.012, 0.006)  # demi-largeur, relief
NEZ = [(-0.876, -4.830), (-0.80, -4.822), (-0.70, -4.838), (-0.60, -4.841), (-0.50, -4.827)]
# Pied devant la colonne, vers les sièges : demi-largeur, avancée, hauteur
# contre la colonne et au bout. Il porte les trois leviers.
PIED = dict(demi=0.085, avance=0.170, haut=0.060, bout=0.035)
LEVIER_HAUTEUR = 0.085
SOCLE = (-0.100, 0.100, S_BAS, 0.0, 0.0)
PUPITRE = (-0.100, 0.100, 0.0, 0.192, 0.0)
BANDEAU = (-0.130, 0.130, 0.192, S_COL, 0.0)
COL = (-0.120, 0.120, S_COL, S_CAPOT, 0.0)
CAPOT = (-0.180, 0.180, S_CAPOT, S_HAUT, 0.266)  # dernier nombre : rayon de l'arc du sommet
BLOCS = [SOCLE, PUPITRE, BANDEAU, COL, CAPOT]

# Plaques vissées (s bas, s haut) : trois rangées du bandeau (rhéostats,
# disjoncteurs, voyants), deux du pupitre (interphone, radio).
PLAQUES_BANDEAU = [(0.192, 0.228), (0.228, 0.266), (0.266, S_COL)]
PLAQUES_PUPITRE = [(0.0, 0.096), (0.096, 0.192)]
RANG_RHEOSTATS = 0.2045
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

# Casquette, d'après les photos d'appareils réels : une seule tôle fine,
# d'équerre avec la face, du dos du capot jusqu'au bord et évasée vers le
# pilote. Ses flancs s'arrêtent, arrondis, en haut de la rangée basse de cadrans
# (board.jpg et photos du F-ZLAS et de l'appareil n. 65). Sans l'évasement, le flanc droit lui cacherait l'anémomètre.
CASQUETTE_HAUT = 0.130
CASQUETTE_BAS = 0.004      # simple rebord sous les flancs
CASQUETTE_FIN = S_CAPOT + 0.36 * (S_HAUT - S_CAPOT)
CASQUETTE_ARRONDI = 0.095  # hauteur sur laquelle le bord revient à la planche
CASQUETTE_BOURRELET = 0.0035  # rayon du bord roulé
CASQUETTE_DEHORS = 0.002   # débord hors du capot
CASQUETTE_DEDANS = 0.001   # débord sur la planche
CASQUETTE_EVASEMENT = (0.20, 0.06)  # sur les flancs, en haut (m par m d'avance)

# Lampes sous la casquette, rouge (5) à gauche et UV (38) à droite, et support
# vissé entre elles. Courtes et écartées :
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
    ("demarreur", -0.072, RANG_VOYANTS),     # 19, vert
    ("micropompe", -0.041, RANG_VOYANTS),    # 20, ambre
    ("relais", -0.010, RANG_VOYANTS),        # 17, rouge
    ("generatrice", 0.0495, RANG_VOYANTS),   # 48, rouge
    # 9, entre les deux rangées de cadrans. Ambre d'après une photo du F-ZLAS :
    # le manuel ne donne pas sa couleur.
    ("pression_carburant", -0.0565, (_R1 + _R2) / 2),
    ("filtre", 0.0565, (_R1 + _R2) / 2),     # 36, ambre sur les appareils français
    ("debit_maxi", 0.060, _R1 + 0.072),      # 39, rouge, plus gros que les autres
]
VOYANT_RAYONS = {"debit_maxi": (0.0115, 0.0155)}  # lentille, lunette


def rayons_voyant(nom):
    return VOYANT_RAYONS.get(nom, (VOYANT_RAYON, VOYANT_LUNETTE))

# Commandes en relief : (u, s, nom), et le rayon pour les boutons. Bandeau d'après
# la figure 2-5a du manuel, étiquettes lues sur une photo de l'appareil n. 65.
SELECTEUR = (-0.103, RANG_VOYANTS, 0.009, 0.0085)  # 18, sous capot : demi-côtés
INTERRUPTEURS_BORD = [(0.020, RANG_VOYANTS, "POMPE"),  # 16, 50, 51
                      (0.079, RANG_VOYANTS, "GÉNÉ."), (0.1065, RANG_VOYANTS, "BATT.")]
INTERRUPTEURS = [(0.0, 0.176, None)]  # marche de la radio
# Côtés du pupitre : 29, 30, 32, 33, 34 à gauche, 59 à 62 à droite. Les trois
# premiers sont lus sur la photo, les autres traduisent la légende.
INTERRUPTEURS_COTES = [(-0.085, s, nom) for s, nom in (
    (0.170, "FEUX POS."), (0.143, "ÉCL. EXT."), (0.116, "PRISE 24 V"), (0.072, "FLOTT."),
    (0.040, "COUVERT."))]
INTERRUPTEURS_COTES += [(0.085, s, nom) for s, nom in (
    (0.170, "TREUIL"), (0.143, "RADIO"), (0.116, "INTERPH."), (0.072, "LARGAGE"))]
# 22, 23, 24, 25, 27, 52, 53, 56, 55.
DISJONCTEURS = [(-0.104 + i * 0.026, RANG_DISJONCTEURS, nom) for i, nom in enumerate(
    ["PRISE 24 V", "ÉCL. UV", "ÉCL. SEC.", "PHARE", "ÉCL. CAB.", "FX. POS.", "RADIO", "DÉMARR.",
     "PL. BORD"])]
# 26, 28, 58, 57.
RHEOSTATS = [(u, RANG_RHEOSTATS, 0.0075, nom) for u, nom in (
    (-0.092, "ÉCL. UV"), (-0.031, "ÉCL. SEC."), (0.031, "ÉCL. CAB."),
    (0.092, "INTERPH."))]
TEST_CARBURANT = (0.039, _R3 + 0.028, 0.0045)  # 46, essai de la lampe de bas niveau
# Radio (31), puis les deux sélecteurs d'interphone (63), tête-bêche.
BOUTONS = [(-0.042, 0.163, 0.0080, None), (0.0, 0.137, 0.0150, None), (-0.042, 0.118, 0.0085, None),
           (0.044, 0.114, 0.0060, None), (0.0, 0.108, 0.0060, None),
           (-0.045, 0.071, 0.0085, None), (0.045, 0.029, 0.0085, None)]
BOUTONS += [(-0.045, s, 0.0042, None) for s in (0.051, 0.037, 0.023)]
BOUTONS += [(0.045, s, 0.0042, None) for s in (0.077, 0.063, 0.049)]
RADIO_VUMETRE = (0.043, 0.162, 0.0165)
RADIO_FENETRE = (0.030, 0.058, 0.130, 0.139)
LAMPE_UV_PUPITRE = (0.0, 0.052, 0.013, 0.018)  # 65 : u, s, demi-côtés
# Leviers du pied : coupe-carburant (70), régulateur (69), débit (68), fente
# vide ; puis la butée réglable (71), sur la fente du régulateur. Formes et
# couleurs d'après une photo de poste exposé en musée.
LEVIERS = [(-0.058, "six pans", "rouge"), (-0.026, "boule", "noir"), (0.004, "disque", "ivoire"),
           (0.042, None, None)]

# Modules en saillie du pupitre (interphone, radio) : u, s, relief.
MODULE_RELIEF = 0.008
MODULES = [(-0.069, 0.069, 0.099, 0.189), (-0.067, -0.023, 0.012, 0.086),
           (0.023, 0.067, 0.012, 0.086)]

# Compas magnétique (3) contre le montant central de la verrière, dont le
# dessous est à y = 0,105 pour ce x. Il reste sous l'horizon du pilote. Fenêtre
# penchée vers lui, mêmes dimensions que sur le poste 3dexport.
COMPAS_CENTRE = (-4.450, 0.024)
COMPAS_PENTE = math.radians(10)
COMPAS_RAYON, COMPAS_HAUTEUR = 0.034, 0.066
COMPAS_FENETRE = dict(avance=0.0395, largeur=0.030, hauteur=0.016)
COMPAS_PATTE = (0.116, 0.008, 0.011)  # y du haut, noyé dans le montant, et demi-côtés


def compas():
    """Centre de la fenêtre du compas et normale, dans le repère du modèle."""
    n = (math.cos(COMPAS_PENTE), -math.sin(COMPAS_PENTE), 0.0)
    a = COMPAS_FENETRE["avance"]
    return (COMPAS_CENTRE[0] + a * n[0], COMPAS_CENTRE[1] + a * n[1], 0.0), n


# Plaque et thermomètre ci-dessous : gardés, mais commentés dans construire().
# Plaque des vitesses limites (1), sous le montant, au-dessus du compas : centre,
# pente vers le pilote, largeur, hauteur. Dessinée tournée d'un quart de tour,
# agrandie, dans la bande libre à gauche de la colonne : (u, s) du centre, échelle.
PLAQUE_VNE = dict(centre=(-4.220, 0.250), pente=math.radians(17), largeur=0.110, hauteur=0.044,
                  dessin=(-0.183, 0.170), echelle=1.6)
# Table du SE 3130 : FAA TCDS 7H1 rév. 16, note 2 (b)(1), convertie des pieds,
# livres et noeuds.
VNE_ALTITUDES_M = (0, 900, 1800, 2700, 3650, 4100)
VNE_KMH = {1500: (195, 176, 157), 1400: (195, 185, 167, 148), 1315: (195, 195, 176, 157, 139),
           1225: (195, 195, 185, 167, 148, 139), 1090: (195, 195, 195, 176, 157, 148),
           1000: (195, 195, 195, 185, 167, 157)}
# Thermomètre d'air extérieur (37), monté à travers la verrière à droite du
# compas : centre de la face, rayons de la face et de la lunette, profondeur du
# boîtier, longueur des sondes. Sa face est dessinée à droite du pupitre.
THERMOMETRE = dict(centre=(-4.425, 0.100, -0.130), face=0.0260, lunette=0.0295, fond=0.024,
                   sondes=0.055, dessin=(0.185, 0.080))


def thermometre():
    """Centre de sa face et normale, tournée vers l'oeil du pilote."""
    c = THERMOMETRE["centre"]
    v = [o - x for o, x in zip((-3.62, 0.063, -0.38), c)]
    l = math.hypot(*v)
    return c, tuple(x / l for x in v)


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
    "ivoire": (0.222, 0.885),  # coupé par le bord de la texture
}
APLAT_DEMI = 0.03  # demi-côté d'un aplat, m
# Dessin de la plaque du frein, agrandi, au bas de l'aplat "metal" : (u, s) du
# centre, largeur, hauteur.
FREIN_PLAQUE_DESSIN = (0.16, 0.867, 0.0544, 0.008)
# Vitre des lampes, au bas de l'aplat "rouge" : trop sombre pour passer pour
# un voyant allumé. (u, s) du centre et demi-côté.
VITRE_DESSIN = (0.0, 0.865, 0.008)
VITRE_UV_DESSIN = (0.08, 0.865, 0.008)  # presque noire (board.jpg)


def _place(u, s):
    """Le boîtier de droite déborde de la texture : il est dessiné plus bas,
    dans la bande libre à droite de la colonne."""
    u0, _, s0, s1 = BOITIER_DROIT
    dedans = u > u0 - 0.004 and s0 - 0.004 < s < s1 + 0.004
    return (u - 0.062, s - 0.350) if dedans else (u, s)


def uv(u, s):
    """Coordonnées de texture du point (u, s) de la face (v vers le haut). Le
    socle, sous la texture, prend la peinture du bas du pupitre."""
    u, s = _place(u, max(s, 0.0))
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
    print("--- voyants : centre, normale, rayon ---")
    for nom, u, s in VOYANTS:
        print(nom, f3(point(u, s)), f3(normale(s)), rayons_voyant(nom)[0])
    print("--- compas : centre de la fenêtre ---")
    print(*(f3(v) for v in compas()))
    # print("--- thermomètre sur la verrière : centre de la face, normale, rayon ---")
    # print(*(f3(v) for v in thermometre()), THERMOMETRE["face"])


def verifier():
    """Profil continu aux plis ; cadrans et voyants dans leur bloc, sans se
    recouvrir ; tables de graduation croissantes."""
    ronds = [(n, u, s, r) for n, u, s, r, _, base in CADRANS if base == 0.0]
    ronds += [(n, u, s, rayons_voyant(n)[1]) for n, u, s in VOYANTS]
    ronds += [(n, u, s, 0.0045) for u, s, n in INTERRUPTEURS + INTERRUPTEURS_BORD
              + INTERRUPTEURS_COTES + DISJONCTEURS]
    ronds += [(n, u, s, 1.25 * r) for u, s, r, n in RHEOSTATS + BOUTONS]
    ronds += [("test", *TEST_CARBURANT), ("vumètre", *RADIO_VUMETRE)]
    for i, (n, u, s, r) in enumerate(ronds):
        for n2, u2, s2, r2 in ronds[:i]:
            assert math.hypot(u - u2, s - s2) > r + r2, (n, n2)
    for nom, table in GRADUATIONS.items():
        assert all(a[0] < b[0] for a, b in zip(table, table[1:])), nom
    for s in PLIS[1:-1]:
        assert math.dist(point(0.1, s - 1e-9), point(0.1, s)) < 1e-6, s
    for nom, u, s, r, _, base in CADRANS + [(n, u, s, rayons_voyant(n)[1], 0, 0)
                                             for n, u, s in VOYANTS]:
        boitier = BOITIER_DROIT if u > 0.0 else BOITIER_SERVO
        u0, u1, s0, s1 = boitier if base > 0.0 else next(b for b in BLOCS if b[2] <= s < b[3])[:4]
        assert u0 <= u - r and u + r <= u1 and s0 <= s - r and s + r <= s1, nom


if __name__ == "__main__":
    verifier()
    constantes_cpp()

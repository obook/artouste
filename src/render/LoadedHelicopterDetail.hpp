/*
 * LoadedHelicopterDetail.hpp
 * Constantes et petits utilitaires partagés par les unités de compilation de
 * LoadedHelicopter (construction, instruments, dessin) : positions issues des
 * fichiers d'assemblage FlightGear, conversion de repère, chargement d'une pièce
 * et fabrication/pose d'un décalque. Regroupés ici en éléments "inline" (C++17)
 * pour une seule définition partagée entre les .cpp.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Model.hpp"
#include "render/ModelLoader.hpp"
#include "render/Shader.hpp"
#include "util/Math.hpp"

#include <cmath>
#include <cstdio>
#include <filesystem>
#include <string>
#include <vector>

namespace artouste::render::heli_detail {

/* Correction de repère FlightGear vers notre moteur. */
/* Remonte les patins au niveau du sol. Ne pas prendre le bas des flotteurs
   masqués (1,951 m) : l'appareil posé flotterait de 56 cm. */
inline constexpr float Y_OFFSET = 1.387f;

/* Position des rotors (dans le repère du modèle, avant correction). Ces valeurs
   proviennent des fichiers d'assemblage de FlightGear. Une coordonnée
   FlightGear (x, y, z) correspond chez nous à (x, z, y). */
/* Hauteur lue sur le plan trois vues : pales à 2,59 m du sol. */
inline const vec3      MAIN_HUB{-2.142f, 0.377f, 0.000f};
inline constexpr float MAIN_BLADE_RISE = 0.826f;
inline constexpr int   MAIN_BLADES     = 3;

inline const vec3      TAIL_HUB{3.963f, 0.330f, 0.226f};
inline constexpr float TAIL_BLADE_RISE = 0.031f;
inline constexpr int   TAIL_BLADES     = 2;

/* Vitesses de rotation purement décoratives (en radians par seconde). Elles sont
   volontairement ralenties pour éviter l'effet stroboscopique. Le rotor de queue,
   bipale, tourne environ 3,5 fois plus vite que le rotor principal : moins que le
   rapport réel (~5,9x), mais au-delà il franchit le seuil stroboscopique (90 deg par
   image à 60 fps) et paraît ralentir, surtout quand la cadence baisse en vol. */
inline constexpr float MAIN_SPIN = 15.0f;
inline constexpr float TAIL_SPIN = 52.5f;  /* 3,5 x MAIN_SPIN */

/* Régime rotor nominal, comme au cadran NR du HUD. */
inline constexpr float ROTOR_NOMINAL_RPM = 360.0f;

/* Régimes entre lesquels les pales nettes s'effacent au profit du flou, en
   fraction du nominal. En dessous de 200 tr/min le rotor est assez lent pour
   qu'on suive chaque pale : pas de flou du tout. */
inline constexpr float BLUR_START = 200.0f / ROTOR_NOMINAL_RPM;
inline constexpr float BLUR_FULL  = 300.0f / ROTOR_NOMINAL_RPM;

/* Opacité des plans flous à plein régime. Le modèle les donne sur un matériau
   "transparent" (trans 0.7 dans le .ac), que le chargeur n'exploite pas : on
   reprend sa valeur ici. Monter = disque plus dense. */
inline constexpr float BLUR_OPACITY = 0.24f;

/* Le secteur propdisc du modèle couvre 45 degrés. Posé une fois par pale, il
   laisserait des trous entre les pales ; on le répète tout autour du mât. */
inline constexpr int DISC_COPIES = 8;  /* 8 x 45 deg = le tour complet */

/* Part du flou : 0 = pales nettes seules, 1 = flou seul. */
inline float blurFade(float rotorFraction) {
    const float t = (rotorFraction - BLUR_START) / (BLUR_FULL - BLUR_START);
    return t < 0.0f ? 0.0f : (t > 1.0f ? 1.0f : t);
}

/* Convertit une position exprimée dans le repère FlightGear (x avant/arrière,
   y latéral, z vertical) vers le repère du modèle (x, y vertical, z latéral). */
inline vec3 fgToAssimp(const vec3& fg) {
    return vec3{fg.x, fg.z, fg.y};
}

/* Grands cadrans de la planche 3dexport, mesurés sur leurs lunettes dans le
   .glb (repère racine) : deux rangées de trois sur une planche inclinée de
   18 deg vers l'arrière. Gauche et droite vus du pilote. */
struct CadranPoste {
    vec3  centre;
    float diametre;  /* lunette, bord extérieur */
};
inline const vec3        NORMALE_PLANCHE_3DEXPORT{0.948f, 0.318f, 0.0f};
/* Poignée de frein rotor du poste 3dexport (noeud commande-frein-rotor) :
   tirée de cette course vers le pilote, frein serré (FREIN_ROTOR_COURSE dans
   convertir_3dexport.py). */
inline constexpr float   FREIN_ROTOR_COURSE_GLTF = 0.025f;
inline const CadranPoste CADRAN_HAUT_GAUCHE{{-4.4146f, -0.1517f, 0.1411f}, 0.079f};
inline const CadranPoste CADRAN_HAUT_CENTRE{{-4.4146f, -0.1517f, 0.0285f}, 0.079f};
inline const CadranPoste CADRAN_HAUT_DROITE{{-4.4146f, -0.1517f, -0.0871f}, 0.079f};
inline const CadranPoste CADRAN_MILIEU_GAUCHE{{-4.3789f, -0.2568f, 0.1370f}, 0.086f};
inline const CadranPoste CADRAN_MILIEU_CENTRE{{-4.3789f, -0.2568f, 0.0274f}, 0.086f};
inline const CadranPoste CADRAN_MILIEU_DROITE{{-4.3789f, -0.2568f, -0.0871f}, 0.086f};

/* Planche SE 3130 du modèle libre (planche-se3130.glb, construite par
   tools/modele/planche_se3130.py) : places des deux instruments FlightGear
   (vario, altimètre) sur le capot, incliné de 18 deg vers l'arrière. */
inline const vec3        NORMALE_CAPOT_SE3130{0.9511f, 0.3090f, 0.0f};
inline const vec3        NORMALE_COL_SE3130{0.9272f, 0.3746f, 0.0f};  /* colonne, 22 deg */
/* Poignée de frein rotor : tirée de cette course le long du col, frein serré
   (FREIN_ROTOR_COURSE dans planche_se3130_donnees.py). */
inline constexpr float   FREIN_ROTOR_COURSE_SE3130 = 0.025f;
inline const CadranPoste CADRAN_VARIO_SE3130{{-4.3364f, -0.1939f, 0.0f}, 0.080f};
inline const CadranPoste CADRAN_ALTIMETRE_SE3130{{-4.3021f, -0.2994f, 0.0f}, 0.080f};

/* Position du pilote sur son siège (issue de Pilot/all-pilots.xml). Sur l'Alouette
   II le pilote est à droite : on prend donc le côté latéral négatif (la place
   "copilote" de FlightGear). */
/* Pilotes et commandes rapprochés de l'axe de 5 cm : la cabine est plus étroite
   que celle de FlightGear. Pilotes relevés de PILOTE_RELEVE, d'après des photos :
   les yeux 20 cm au-dessus de la ceinture. Même valeur dans sieges_se3130.py. */
inline constexpr float PILOTE_RELEVE = 0.12f;
/* Tige du fil de laine : décalage de son pied, puis attache du fil (POINTE dans
   tools/modele/antenne.py). */
inline constexpr vec3 TIGE_PIED{0.0f, -0.044f, 0.039f};
inline constexpr vec3 TIGE_BOUT{-0.003f, 0.2198f, 4.538f};
/* Part du tremblement de l'antenne 3dexport : un fil d'acier de 2 mm résonne vers
   55 Hz, loin des 18 Hz du rotor, son bout ne bouge que d'un millimètre. */
inline constexpr float TIGE_TREMBLEMENT = 0.15f;
/* Part de la flèche à l'attache, plus bas que le sommet de la boîte de model.vert. */
inline constexpr float TIGE_FLECHE_BOUT = 0.70f;
/* Uniforme u_mat pendant le dessin de l'équipage : tenues et peau sans éclat. */
inline constexpr float MATITE_TISSU = 0.95f;
/* Tôles extérieures : satinées, presque mates pour l'armée de terre. */
inline constexpr float MATITE_CIVILE = 0.45f;
inline constexpr float MATITE_ARMEE  = 0.75f;
/* Tête et pales du rotor : peinture terne. */
inline constexpr float MATITE_ROTOR = 0.6f;
inline const vec3 PILOT_OFFSET = fgToAssimp(vec3{-3.97159f, -0.35000f, -0.54200f + PILOTE_RELEVE});

/* Copilote sur le siège gauche : même position que le pilote mais côté latéral
   opposé (c'est le placement d'origine du pilote chez FlightGear). */
inline const vec3 COPILOT_OFFSET = fgToAssimp(vec3{-3.97159f, 0.35000f, -0.54200f + PILOTE_RELEVE});

/* Palonniers (rudder) au sol, en avant des sièges (issus de all-pedals.xml). Une
   paire par siège. */
inline constexpr float PEDALS_DEG = 15.0f;  /* bascule à fond de palonnier */
inline const vec3 PEDALS_PILOT_OFFSET   = fgToAssimp(vec3{-4.46341f, -0.33800f, -0.83315f});
inline const vec3 PEDALS_COPILOT_OFFSET = fgToAssimp(vec3{-4.46341f, 0.33800f, -0.83315f});

/* Manche cyclique complet (modèle yokes/yoke.ac, colonne depuis le plancher) : une
   colonne par siège, devant le pilote (issus de all-yokes.xml). La poignée incluse
   dans le modèle pilote n'en est qu'un bout ; c'est ce yoke qui fait la vraie tige.
   Tige allongée de CYCLIC_ALLONGE dans yoke.ac et avancée de CYCLIC_AVANCE : le
   haut de la poignée est 31 cm sous l'oeil du pilote (32 sur le commercial). */
inline constexpr float CYCLIC_ALLONGE = 0.078f;
inline constexpr float CYCLIC_AVANCE  = 0.07f;
inline const vec3 CYCLIC_PILOT_OFFSET =
    fgToAssimp(vec3{-4.18685f - CYCLIC_AVANCE, -0.33800f, -0.80400f});
inline const vec3 CYCLIC_COPILOT_OFFSET =
    fgToAssimp(vec3{-4.18685f - CYCLIC_AVANCE, 0.33800f, -0.80400f});

/* Levier de collectif, un par siège, à gauche de chaque pilote. Le modèle FlightGear
   le pose presque à plat au plancher, où il est masqué ; on le replace bien en vue,
   redressé (le vrai collectif monte en biais), et on l'anime avec la commande.
   Coordonnées dans le repère du modèle (avant correction) : x avant/arrière (négatif
   vers l'avant), y vertical, z latéral (négatif = côté droit, place du pilote). */
inline const vec3      COLLECTIVE_PILOT_OFFSET   = vec3{-3.74f, -0.80f, -0.13f}; /* le long du siège du pilote, côté pupitre */
inline const vec3      COLLECTIVE_COPILOT_OFFSET = vec3{-3.74f, -0.80f, 0.60f};  /* à gauche du siège du copilote, côté porte */
inline constexpr float COLLECTIVE_STAND_DEG = 19.0f;  /* au repos, poignée au bord avant du coussin (photo ALAT) */
inline constexpr float COLLECTIVE_RAISE_DEG = 7.0f;  /* levée supplémentaire à plein collectif */
inline constexpr float COLLECTIVE_SCALE     = 1.3f;   /* léger grossissement pour la lisibilité */
/* Vu du poste, levier allongé : au repos, le bout de la poignée entre tout juste
   dans le champ, puis la main monte sans cacher les cadrans. Même astuce que
   poseCollectifCockpit. */
inline constexpr float COLLECTIVE_COCKPIT_ALLONGE = 1.15f;
inline constexpr float COLLECTIVE_COCKPIT_COURSE  = 0.10f;

/* Charge une pièce du modèle et affiche un petit compte-rendu (nom du fichier et
   nombre de parties obtenues), pratique pour vérifier le chargement. */
inline Model loadPart(const std::filesystem::path& path, const std::vector<std::string>& skip,
                      const std::vector<std::string>& transparent = {}) {
    Model model = ModelLoader::load(path, skip, transparent);
    std::printf("[modèle] %-44s : %zu parties\n", path.filename().string().c_str(),
                model.partCount());
    return model;
}

}  /* namespace artouste::render::heli_detail */

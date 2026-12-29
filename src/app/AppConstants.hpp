/*
 * AppConstants.hpp
 * Constantes de scène partagées par les différentes unités de compilation de
 * la classe Application (mise en place de la scène, boucle, rendu, capture).
 * Comme Application.cpp a été découpé en plusieurs fichiers .cpp qui se
 * partagent ces réglages, on les regroupe ici en variables "inline" (C++17) :
 * une seule définition, visible partout où ce fichier est inclus.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

namespace artouste::app {

/*
 * Position de l'oeil du pilote (siège droit) dans le repère corps : avant (X),
 * haut (Y), droite (Z). Réglée pour cadrer la planche de bord et la verrière, et
 * pour laisser voir les avant-bras du pilote sur le manche en partie basse (le
 * torse et le haut des bras, eux, sont retirés du modèle en vue cockpit, voir
 * LoadedHelicopter). À la hauteur des yeux du pilote, 20 cm au-dessus de la
 * ceinture. Plus haut, la casquette cacherait le haut des cadrans.
 */
inline const vec3 COCKPIT_EYE{3.62f, 1.45f, 0.38f};

/* Oeil du pilote avec le poste de la cellule 3dexport : à la place des yeux
   de son pilote (tête mesurée sur le modèle), plus haut et plus en avant que
   COCKPIT_EYE, réglé pour l'ancien poste. Voir Application::cockpitEye. */
inline const vec3 COCKPIT_EYE_POSTE_FBX{3.70f, 1.55f, 0.365f};

/* Projecteur d'appareil (mode zombie), repère corps : sous le nez, braqué vers
   l'avant et à ~15 degrés sous l'horizontale, pour porter loin. */
inline const vec3 PROJECTEUR_POS{4.80f, 0.20f, 0.0f};
inline const vec3 PROJECTEUR_DIR{0.966f, -0.259f, 0.0f};

/*
 * Amplitude maximale des vibrations du rotor ressenties en vue cockpit (mètres).
 * Le rotor tripale génère trois impulsions par tour (3/rev, ~18 Hz à 360 tr/min) :
 * on décale légèrement l'oeil du pilote pour rendre ce tremblement caractéristique.
 * Valeur volontairement très faible (0,3 mm) : à peine perceptible, juste de quoi
 * animer la vue sans gêner la lecture des cadrans. Depuis que le tremblement
 * s'applique uniformément à toute l'image (et non plus au seul appareil proche),
 * une amplitude aussi petite suffit largement.
 */
inline constexpr float COCKPIT_VIBRATION_AMPLITUDE = 0.0003f;  /* m */

/*
 * Brume atmosphérique : le terrain et la mer se fondent dans cette teinte de
 * ciel entre FOG_START et FOG_END (distance à la caméra, en mètres). Elle donne
 * la profondeur et masque le bord du terrain comme le plan de coupe lointain.
 */
inline const vec3      FOG_COLOR{0.74f, 0.80f, 0.86f};
inline constexpr float FOG_START = 4000.0f;
inline constexpr float FOG_END   = 22000.0f;

/*
 * Plan de mer : couleur de l'océan (accordée à la mer recolorée de l'orthophoto)
 * et demi-côté en mètres. Il est au même niveau que la mer du bloc de terrain
 * (dessinée à y=0 par l'orthophoto), pour un raccord net au bord du terrain : sans
 * cela, un plan plus bas laissait une marche visible (jointure en escalier) le long
 * du bord. Pas de z-fighting malgré ce niveau commun car ce plan est dessiné sans
 * écrire dans le tampon de profondeur (voir renderScene), donc le terrain le
 * recouvre toujours ; il ne se voit qu'au-delà du bord du terrain, jusqu'à l'horizon.
 */
inline const vec3      SEA_COLOR{0.180f, 0.259f, 0.271f};  /* (46,66,69) : mer de l'orthophoto */
inline constexpr float SEA_LEVEL = 0.0f;
inline constexpr float SEA_HALF  = 100000.0f;

}  /* namespace artouste::app */

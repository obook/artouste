/*
 * ZombieHordeReglages.hpp
 * Réglages de la horde, partagés par la simulation et le rendu.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

namespace artouste::app {

/* Durée de l'anim de chute avant despawn, une fois à 0 PV. */
constexpr float DEATH_ANIM_DURATION_S = 1.0f;
/* Durée du flash de coup touché (décroissance linéaire vers 0). */
constexpr float HIT_FLASH_DURATION_S = 0.15f;

/* Vitesse propre de l'animation de chaque personnage du pack, en m/s pour un
   modèle calibré à 1,80 m, avant le facteur de difficulté. MESURÉE, pas choisie :
   voir tools/clip_probe.cpp, qui l'affiche avec la hauteur et le glissement des
   pieds.

   Cinq personnages n'ont pas de marche dans le pack : ils empruntent les jambes
   d'un autre au chargement (voir render/SkinnedModelMarche.cpp).

   Si le modèle ou les emprunts changent, relancer clip_probe et remettre cette
   table à jour. */
inline constexpr float VITESSE_VARIANTE_MS[] = {
    1.054f,  /* 0 : jambes de 6 */
    1.108f,  /* 1 : jambes de 8 */
    1.028f,  /* 2 : jambes de 7 */
    0.990f,  /* 3 : jambes de 6 */
    2.121f,  /* 4 : marche rapide */
    0.911f,  /* 5 : jambes de 7 */
    0.947f,  /* 6 : marche */
    0.958f,  /* 7 : marche */
    1.033f,  /* 8 : marche */
};

/* Nombre de personnages du pack. Le rendu déduit la variante d'un zombie de
   kind % ce nombre (voir render::SkinnedZombies::bucketIndex) : c'est le seul
   endroit où la horde a besoin de le connaître, pour composer un kind qui tombe
   sur la variante voulue. */
inline constexpr unsigned int VARIANTES_PACK = 9u;

/* Accélération maximale de la marche avec la difficulté : environ 170 pas par minute.
   Au-delà, des gestes de marcheur passent pour un film accéléré. Les jets, eux,
   suivent toute la difficulté. */
inline constexpr float ALLURE_MAX = 1.5f;

[[nodiscard]] inline float vitesseVariante(unsigned int variante) noexcept {
    return VITESSE_VARIANTE_MS[variante % VARIANTES_PACK];
}

/* Distance minimale (m) entre deux marcheurs, à l'échelle près : une largeur d'épaules
   et les bras. */
inline constexpr float ECART_MARCHEURS_M = 0.9f;
/* Vitesse d'écartement (m/s), ajoutée à la marche : sans plafond, deux zombies nés au
   même point sauteraient d'un coup à leur place. */
inline constexpr float VITESSE_ECART_MS = 2.0f;

/* Portée maximale d'un jet (m, distance horizontale). Hors de portée, un
   zombie continue de marcher vers le joueur sans lancer. */
constexpr float TOXIC_RANGE_MAX_M = 60.0f;
/* Cooldown de jet par zombie (s), tiré aléatoirement dans cet intervalle à
   chaque jet pour désynchroniser la horde (éviter une salve groupée). */
constexpr float THROW_COOLDOWN_MIN_S = 2.0f;
constexpr float THROW_COOLDOWN_MAX_S = 4.0f;
/* Hauteur (m) à laquelle part le pneu, à peu près celle des mains d'un
   zombie qui lance le bras en avant. */
constexpr float THROW_ORIGIN_HEIGHT_M = 1.4f;

/* Rayon de base de la lueur (m), c'est-à-dire sa taille au contact. Le shader la
   fait ensuite grossir avec la distance pour qu'elle reste repérable depuis
   l'hélicoptère (voir zombie_eyes.vert) : cette valeur ne vaut donc que de tout
   près. 13 cm à l'origine, soit une boule de 26 cm sur une tête de 26 cm : les
   yeux mangeaient le visage dès qu'on approchait. Ramené à l'échelle d'un oeil
   qui luit, la croissance à distance étant relancée pour ne rien perdre de loin. */
constexpr float EYE_RADIUS_M = 0.032f;

/* Couleurs des lueurs, au-delà de 1 pour saturer franchement le rendu additif :
   vert pour un marcheur venu du bord de l'arène, rouge pour le largueur ET pour
   ce qu'il lâche. Le boss se repère ainsi de loin, avant même de distinguer sa
   silhouette (sa lueur est aussi trois fois plus large, à son échelle), et le
   rouge annonce du même coup quels marcheurs tomberont avec lui. */
inline const vec3 EYE_COLOR_WALKER{0.30f, 3.00f, 0.50f};
inline const vec3 EYE_COLOR_BROOD{3.20f, 0.18f, 0.10f};

} /* namespace artouste::app */

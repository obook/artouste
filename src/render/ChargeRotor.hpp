/*
 * ChargeRotor.hpp
 * Ce qui montre que le rotor porte la masse de l'appareil : les pales se
 * relèvent en cône sous la charge et pendent à l'arrêt. Leur pas et le disque
 * suivent aussi les commandes. Affichage seul, le modèle de vol n'en dépend pas.
 * L'écrasement des patins, lui, vient des ressorts du contact au sol
 * (FlightModelContact.cpp).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "physics/constants.hpp"

#include <algorithm>
#include <cmath>

namespace artouste::render {

inline constexpr float PALES_AFFAISSEMENT_DEG = -1.2f; /* pales arrêtées, sous leur poids */
inline constexpr float CONICITE_STATION_DEG   = 2.0f;  /* stationnaire, poussée = poids */
inline constexpr float CONICITE_MAX_DEG       = 3.5f;

/* Angle des pales au-dessus du plan du moyeu, en degrés. charge = poussée /
   poids ; regimeRotor dans [0, 1]. La force centrifuge redresse les pales au
   fil de la montée en régime, la poussée les relève ensuite. */
[[nodiscard]] inline float conicitePalesDeg(float charge, float regimeRotor) noexcept {
    const float centrifuge = std::clamp(regimeRotor / 0.6f, 0.0f, 1.0f);
    const float cone =
        std::clamp(CONICITE_STATION_DEG * charge, 0.0f, CONICITE_MAX_DEG);
    return PALES_AFFAISSEMENT_DEG + (cone - PALES_AFFAISSEMENT_DEG) * centrifuge;
}

/* Courbure des pales arrêtées : descente du bout, en mètres. Avec l'affaissement,
   le bout tombe de 34 cm, mesuré sur deux photos. La rotation les redresse. */
inline constexpr float FLECHE_PALE_M = 0.23f;
[[nodiscard]] inline float flechePale(float regimeRotor) noexcept {
    const float reste = 1.0f - std::clamp(regimeRotor / 0.6f, 0.0f, 1.0f);
    return FLECHE_PALE_M * reste * reste;
}

/* Débattement du cyclique, manche à fond. Valeur estimée. */
inline constexpr float CYCLIQUE_PALE_DEG = 6.0f;

/* Pas d'une pale en degrés. 'angle' est sa direction : 0 vers le nez, PI/2 à gauche.
   La pale monte un quart de tour après avoir pris du pas : manche en avant, le pas
   le plus fort est donc à droite. */
[[nodiscard]] inline float pasPaleDeg(float collective, float cyclicLong, float cyclicLat,
                                      float angle) noexcept {
    return physics::PAS_MIN_DEG +
           (physics::PAS_MAX_DEG - physics::PAS_MIN_DEG) * std::clamp(collective, 0.0f, 1.0f) -
           CYCLIQUE_PALE_DEG * (std::clamp(cyclicLong, -1.0f, 1.0f) * std::sin(angle) +
                                std::clamp(cyclicLat, -1.0f, 1.0f) * std::cos(angle));
}

/* Pas des pales de queue en degrés, valeurs estimées. Pédale droite en avant : plus
   de pas et le nez part à droite. */
inline constexpr float PAS_QUEUE_NEUTRE_DEG      = 6.0f;
inline constexpr float PAS_QUEUE_DEBATTEMENT_DEG = 10.0f;
[[nodiscard]] inline float pasQueueDeg(float pedales) noexcept {
    return PAS_QUEUE_NEUTRE_DEG +
           PAS_QUEUE_DEBATTEMENT_DEG * std::clamp(pedales, -1.0f, 1.0f);
}

/* Inclinaison du disque en degrés, nulle rotor arrêté. Faible : vu du poste, le bord
   du disque monte et descend devant le pilote. */
inline constexpr float DISQUE_DEG = 2.0f;
[[nodiscard]] inline float inclinaisonDisqueDeg(float cyclique, float regimeRotor) noexcept {
    return DISQUE_DEG * std::clamp(cyclique, -1.0f, 1.0f) *
           std::clamp(regimeRotor / 0.6f, 0.0f, 1.0f);
}

} /* namespace artouste::render */

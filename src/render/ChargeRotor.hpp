/*
 * ChargeRotor.hpp
 * Ce qui montre que le rotor porte la masse de l'appareil : les pales se
 * relèvent en cône sous la charge et pendent à l'arrêt. Affichage seul, le
 * modèle de vol n'en dépend pas. L'écrasement des patins, lui, vient des
 * ressorts du contact au sol (FlightModelContact.cpp).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include <algorithm>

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

} /* namespace artouste::render */

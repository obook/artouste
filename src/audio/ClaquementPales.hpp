/*
 * ClaquementPales.hpp
 * Le claquement des pales durcit quand le rotor porte : collectif tiré,
 * virage serré, ressource. Un rotor qui ne porte rien sonne plus doux.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include <algorithm>

namespace artouste::audio {

/* Part du son des pales qui suit la charge. 0 : volume d'avant, quelle que soit
   la charge. */
inline constexpr float CLAQUEMENT_CHARGE = 0.45f;

/* Gain du son des pales selon la charge du rotor (poussée / poids) : 1 en
   stationnaire, le volume d'avant ; moins collectif en bas, plus en ressource. */
[[nodiscard]] inline float gainClaquementPales(float charge) noexcept {
    return 1.0f + CLAQUEMENT_CHARGE * (std::clamp(charge, 0.0f, 1.6f) - 1.0f);
}

} /* namespace artouste::audio */

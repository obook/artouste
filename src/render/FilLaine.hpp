/*
 * FilLaine.hpp
 * Fil de laine devant la verrière : il pend à l'arrêt, se couche dans le vent
 * relatif en vol et part de côté quand l'appareil dérape.
 *
 * Repère du corps : X vers l'avant, Y vers le haut, Z vers la droite.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

namespace artouste::render {

/* Vitesse d'air où la traînée du fil égale son poids (brin de 2 mm, 0,5 g/m). */
inline constexpr float FIL_EQUILIBRE_MS = 1.9f;
/* L'air remonte le long de la verrière : part de la vitesse avant. À l'oeil. */
inline constexpr float FIL_REMONTEE = 0.45f;
/* Souffle du rotor sur le nez en stationnaire (m/s), effacé en prenant de la vitesse. */
inline constexpr float FIL_SOUFFLE_MS         = 8.0f;
inline constexpr float FIL_SOUFFLE_EFFACE_MS  = 10.0f;

/* Direction du fil, de son attache vers son bout. 'vitesse' est celle de
   l'appareil et 'bas' la direction de la pesanteur, dans le repère du corps.
   Limite : le fil reste droit, il ne s'enroule pas. */
[[nodiscard]] inline vec3 directionFil(const vec3& vitesse, const vec3& bas,
                                       float rotorFraction) noexcept {
    const float rapport = glm::length(vitesse) / FIL_SOUFFLE_EFFACE_MS;
    vec3        vent    = -vitesse;
    vent.y += FIL_REMONTEE * glm::max(vitesse.x, 0.0f) -
              FIL_SOUFFLE_MS * rotorFraction / (1.0f + rapport * rapport);
    const vec3  force =
        vent * glm::length(vent) / (FIL_EQUILIBRE_MS * FIL_EQUILIBRE_MS) + bas;
    const float norme = glm::length(force);
    return norme > 1e-3f ? force / norme : bas;
}

} /* namespace artouste::render */

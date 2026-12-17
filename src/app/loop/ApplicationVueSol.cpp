/*
 * ApplicationVueSol.cpp
 * Vue du sol : un spectateur debout qui suit l'appareil du regard. Près d'un
 * pad il se tient à côté ; en route il attend en avant de l'appareil, le voit
 * passer, puis se replace plus loin une fois distancé.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "render/Camera.hpp"
#include "render/Terrain.hpp"
#include "util/Math.hpp"

#include <algorithm>
#include <cmath>

namespace artouste::app {

namespace {

constexpr float HAUTEUR_YEUX_M   = 1.7f;
constexpr float RECUL_M          = 40.0f;   /* du pad, ou de la route de l'appareil */
constexpr float RAYON_PAD_M      = 400.0f;  /* en deçà, le spectateur est au pad */
constexpr float PORTEE_M         = 700.0f;  /* au-delà, à plat, il se replace */
constexpr float AVANCE_S         = 6.0f;    /* il attend à ce temps de vol... */
constexpr float AVANCE_MIN_M     = 60.0f;   /* ...mais pas sous l'appareil */
constexpr float CADRAGE_M        = 10.0f;   /* demi-hauteur cadrée autour de l'appareil */
constexpr float CHAMP_MIN_DEG    = 12.0f;
constexpr float CHAMP_MAX_DEG    = 60.0f;
constexpr float CHAMP_PAR_SITE   = 1.6f;    /* champ qui garde l'horizon en bas de l'image */
constexpr float SITE_SOUS        = 0.25f;   /* part du champ dont on vise sous l'appareil */

float distanceSol(const vec3& a, const vec3& b) {
    return glm::length(vec2{a.x - b.x, a.z - b.z});
}

}  /* namespace */

vec3 Application::placeSpectateur(const vec3& centre, const vec3& cible, float t) const {
    /* Soleil dans le dos d'abord, puis de plus en plus de côté : la première place d'où
       l'on voit l'appareil par-dessus le relief est la bonne. */
    const vec3  soleil = sunDirection(t);
    const float azimut = std::atan2(soleil.z, soleil.x);
    vec3        premiere{0.0f};
    for (const float ecart : {0.0f, 45.0f, -45.0f, 90.0f, -90.0f, 135.0f, -135.0f, 180.0f}) {
        const float a = azimut + glm::radians(ecart);
        vec3        oeil = centre + RECUL_M * vec3{std::cos(a), 0.0f, std::sin(a)};
        oeil.y = std::max(m_terrain->heightAt(oeil.x, oeil.z), 0.0f) + HAUTEUR_YEUX_M;
        bool degage = true;
        for (int i = 1; i < 16 && degage; ++i) {
            const vec3 p = glm::mix(oeil, cible, static_cast<float>(i) / 16.0f);
            degage       = p.y > m_terrain->heightAt(p.x, p.z);
        }
        if (degage) {
            return oeil;
        }
        if (ecart == 0.0f) {
            premiere = oeil;
        }
    }
    return premiere;
}

void Application::updateVueSol(const vec3& cible, float t, bool entree) {
    vec3       pad{0.0f};
    const bool auPad = padPlusProche(cible, pad) != nullptr && distanceSol(cible, pad) < RAYON_PAD_M;
    if (auPad && (entree || distanceSol(m_spectateur, pad) > RECUL_M + 1.0f)) {
        m_spectateur = placeSpectateur(pad, cible, t);
    } else if (!auPad && (entree || distanceSol(m_spectateur, cible) > PORTEE_M)) {
        const vec3  v       = m_flight.body().velocity;
        const float vitesse = glm::length(vec2{v.x, v.z});
        const vec3  route   = vitesse > 1.0f ? vec3{v.x, 0.0f, v.z} / vitesse : vec3{0.0f};
        m_spectateur =
            placeSpectateur(cible + route * std::max(AVANCE_MIN_M, AVANCE_S * vitesse), cible, t);
    }
    /* Il zoome quand l'appareil s'éloigne, comme on le ferait en filmant, mais garde
       l'horizon dans le bas de l'image : braqué droit sur un appareil qui monte, il ne
       cadrait qu'un ciel uni. */
    const vec3  vers     = cible - m_spectateur;
    const float plat     = std::max(glm::length(vec2{vers.x, vers.z}), 0.01f);
    const float site     = std::atan2(vers.y, plat);
    const float distance = std::max(glm::length(vers), 1.0f);
    const float champ    = clamp(std::max(2.0f * std::atan(CADRAGE_M / distance),
                                          CHAMP_PAR_SITE * site),
                                 glm::radians(CHAMP_MIN_DEG), glm::radians(CHAMP_MAX_DEG));
    const float visee    = site - clamp(SITE_SOUS * champ, 0.0f, std::max(site, 0.0f));
    m_camera.setFovYDeg(glm::degrees(champ));
    m_camera.setNear(0.5f);
    m_camera.setLookAt(m_spectateur, m_spectateur + vec3{vers.x, plat * std::tan(visee), vers.z},
                       vec3{0.0f, 1.0f, 0.0f});
}

}  /* namespace artouste::app */

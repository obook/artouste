/*
 * ApplicationPhare.cpp
 * Phare de la tour Eiffel : deux faisceaux opposés qui balaient l'horizon la
 * nuit, depuis la plateforme du sommet. L'éclairage doré de la structure est,
 * lui, dans monument.frag (u_dore).
 *
 * Le vrai phare compte quatre projecteurs qui se relaient par quarts de tour.
 * Vu de l'extérieur, il donne un double faisceau tournant, seul simulé ici.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "render/Mesh.hpp"
#include "render/Shader.hpp"
#include "util/Math.hpp"

#include <glad/glad.h>

#include <algorithm>
#include <cmath>

namespace artouste::app {

namespace {
/* Durée d'un tour. Aucune source trouvée : valeur à régler à l'oeil. */
constexpr float PHARE_TOUR_S = 30.0f;
/* Distance des lampes à l'axe : hors de la cabine du sommet, qui les cacherait. */
constexpr float PHARE_RAYON_M = 6.5f;
/* Opacité du faisceau, relative à celle du projecteur d'appareil. */
constexpr float PHARE_INTENSITE = 3.0f;
/* Xénon : blanc bleuté, relevé sur photo. */
const vec3 PHARE_COULEUR{0.62f, 0.76f, 1.0f};
} /* namespace */

void Application::drawPhare(const RenderContext& ctx, float timeSeconds) {
    const float nuit = nuitTourEiffel(ctx.lightDir);
    if (nuit <= 0.0f || !m_phareCone || !m_faisceauShader || !m_flatShader) {
        return;
    }
    const auto tour = std::find_if(m_monuments.begin(), m_monuments.end(),
                                   [](const MonumentInstance& m) { return m.tourEiffel; });
    if (tour == m_monuments.end()) {
        return;
    }

    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE);
    glDepthMask(GL_FALSE);

    /* Sens horaire vu de dessus. */
    const float angle = TWO_PI * std::fmod(timeSeconds, PHARE_TOUR_S) / PHARE_TOUR_S;
    const vec3  axe   = vec3(ctx.toRel * vec4{tour->phare, 1.0f});

    for (const float a : {angle, angle + 0.5f * TWO_PI}) {
        const vec3 dir{std::cos(a), 0.0f, std::sin(a)};
        const vec3 lampe = axe + dir * PHARE_RAYON_M;

        m_faisceauShader->use();
        m_faisceauShader->setMat4("u_view", ctx.view);
        m_faisceauShader->setMat4("u_proj", ctx.proj);
        m_faisceauShader->setMat4("u_model", glm::translate(mat4(1.0f), lampe) *
                                                 glm::rotate(mat4(1.0f), -a, vec3{0.0f, 1.0f, 0.0f}));
        m_faisceauShader->setVec3("u_camPos", ctx.camPosRel);
        m_faisceauShader->setVec3("u_couleur", PHARE_COULEUR);
        m_faisceauShader->setFloat("u_proche", 4.0f);
        m_faisceauShader->setFloat("u_intensite", PHARE_INTENSITE * nuit);
        m_phareCone->draw();

        /* Lampe : elle grossit avec la distance pour rester visible de loin, et
           éblouit au passage du faisceau sur la caméra. */
        const vec3  versCam = ctx.camPosRel - lampe;
        const float dist    = std::max(glm::length(versCam), 1.0f);
        const float face    = std::max(glm::dot(dir, versCam / dist), 0.0f);
        const float rayon   = std::max(0.8f, 0.0012f * dist) * (1.0f + 3.0f * std::pow(face, 200.0f));

        m_flatShader->use();
        m_flatShader->setMat4("u_view", ctx.view);
        m_flatShader->setMat4("u_proj", ctx.proj);
        for (const vec2& couche : {vec2{1.0f, 0.9f}, vec2{2.0f, 0.25f}, vec2{3.5f, 0.10f}}) {
            m_flatShader->setMat4("u_model", glm::translate(mat4(1.0f), lampe) *
                                                 glm::scale(mat4(1.0f), vec3{rayon * couche.x}));
            m_flatShader->setVec4("u_color", vec4{PHARE_COULEUR, couche.y * nuit});
            m_glowSphere->draw();
        }
    }

    glDepthMask(GL_TRUE);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDisable(GL_BLEND);
}

} /* namespace artouste::app */

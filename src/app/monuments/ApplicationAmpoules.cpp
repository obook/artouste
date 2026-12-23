/*
 * ApplicationAmpoules.cpp
 * Scintillement de la tour Eiffel : des ampoules fixes semées sur la charpente,
 * dessinées en éclats lumineux (ampoules.vert et ampoules.frag).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "render/Mesh.hpp"
#include "render/Model.hpp"
#include "render/Shader.hpp"
#include "util/Math.hpp"

#include <glad/glad.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <memory>
#include <random>
#include <vector>

namespace artouste::app {

namespace {
constexpr std::size_t AMPOULES     = 2800;
constexpr float       ECART_MIN_M  = 2.5f; /* entre deux ampoules */

/* Pas d'ampoule sur les socles, les galeries des trois étages ni au-dessus.
   Hauteurs du modèle, comme dans monument.frag, élargies d'un mètre. */
bool porteAmpoule(float y) {
    const auto dans = [y](float bas, float haut) { return y > bas - 1.0f && y < haut + 1.0f; };
    return y > 11.0f && y < 235.0f && !dans(48.5f, 61.5f) && !dans(103.0f, 108.0f);
}
} /* namespace */

std::unique_ptr<render::Mesh> Application::semerAmpoules(const render::Model& tour) {
    const std::vector<vec3>&         pos = tour.positions();
    const std::vector<unsigned int>& tri = tour.triangles();

    /* Aire cumulée : un tirage uniforme y désigne un triangle selon sa surface. */
    std::vector<float> cumul;
    cumul.reserve(tri.size() / 3);
    float total = 0.0f;
    for (std::size_t i = 0; i + 2 < tri.size(); i += 3) {
        const vec3& a = pos[tri[i]];
        total += 0.5f * glm::length(glm::cross(pos[tri[i + 1]] - a, pos[tri[i + 2]] - a));
        cumul.push_back(total);
    }
    if (total <= 0.0f) {
        return nullptr;
    }

    std::mt19937                          alea(1889); /* même semis à chaque lancement */
    std::uniform_real_distribution<float> unif(0.0f, 1.0f);
    std::vector<vec3>                     semis;
    for (std::size_t essai = 0; essai < 40 * AMPOULES && semis.size() < AMPOULES; ++essai) {
        const auto  it = std::lower_bound(cumul.begin(), cumul.end(), unif(alea) * total);
        const auto  t  = 3 * std::min<std::size_t>(static_cast<std::size_t>(it - cumul.begin()),
                                                   cumul.size() - 1);
        const float r  = std::sqrt(unif(alea));
        const float s  = unif(alea);
        const vec3  p  = (1.0f - r) * pos[tri[t]] + r * (1.0f - s) * pos[tri[t + 1]] +
                       r * s * pos[tri[t + 2]];
        const bool libre = std::none_of(semis.begin(), semis.end(), [&p](const vec3& q) {
            return glm::distance(p, q) < ECART_MIN_M;
        });
        if (porteAmpoule(p.y) && libre) {
            semis.push_back(p);
        }
    }

    /* Quatre sommets confondus par ampoule : ampoules.vert les écarte. */
    std::vector<render::Vertex> sommets;
    std::vector<unsigned int>   indices;
    for (const vec3& p : semis) {
        const auto base   = static_cast<unsigned int>(sommets.size());
        const vec3 tirage{unif(alea), 0.0f, 0.0f};
        for (const vec2& coin : {vec2{-1.0f, -1.0f}, vec2{1.0f, -1.0f}, vec2{1.0f, 1.0f},
                                 vec2{-1.0f, 1.0f}}) {
            sommets.push_back({p, tirage, vec3{1.0f}, coin});
        }
        for (const unsigned int k : {0u, 1u, 2u, 0u, 2u, 3u}) {
            indices.push_back(base + k);
        }
    }
    std::printf("[scène] tour Eiffel : %zu ampoules à éclats.\n", semis.size());
    return std::make_unique<render::Mesh>(sommets, indices);
}

/* La tour scintille les cinq premières minutes de chaque heure. En temps accéléré,
   cela ferait deux secondes toutes les 25 : on compte alors en secondes réelles,
   30 s toutes les 150 s, la première fois à 30 s de vol. */
bool Application::tourScintille(float timeSeconds) const {
    return m_soleil.vitesse > 1.0f
               ? std::fmod(timeSeconds - m_soleil.origine + 120.0f, 150.0f) < 30.0f
               : std::fmod(timeOfDaySeconds(timeSeconds), 3600.0f) < 300.0f;
}

void Application::drawAmpoules(const RenderContext& ctx, float timeSeconds) {
    const float nuit = nuitTourEiffel(ctx.lightDir);
    if (nuit <= 0.0f || !m_ampoulesShader || !tourScintille(timeSeconds)) {
        return;
    }
    for (const MonumentInstance& mon : m_monuments) {
        if (!mon.ampoules) {
            continue;
        }
        glEnable(GL_BLEND);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE);
        glDepthMask(GL_FALSE);

        m_ampoulesShader->use();
        m_ampoulesShader->setMat4("u_model", ctx.toRel * mon.transform);
        m_ampoulesShader->setMat4("u_view", ctx.view);
        m_ampoulesShader->setMat4("u_proj", ctx.proj);
        m_ampoulesShader->setFloat("u_hauteurEcran", static_cast<float>(m_height));
        m_ampoulesShader->setFloat("u_temps", std::fmod(timeSeconds, 100.0f));
        m_ampoulesShader->setFloat("u_intensite", nuit);
        m_ampoulesShader->setFloat("u_fogStart", m_fogStart);
        m_ampoulesShader->setFloat("u_fogEnd", m_fogEnd);
        mon.ampoules->draw();

        glDepthMask(GL_TRUE);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        glDisable(GL_BLEND);
    }
}

} /* namespace artouste::app */

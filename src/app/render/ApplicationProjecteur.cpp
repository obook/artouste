/*
 * ApplicationProjecteur.cpp
 * Projecteur de recherche sous le nez : corps, étrier, réflecteur et vitre,
 * dessinés d'après la photo d'un vrai projecteur d'hélicoptère. L'Alouette II
 * d'origine n'en a pas : il n'est monté que lorsque le phare sert.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"

#include "render/Camera.hpp"
#include "render/Mesh.hpp"
#include "render/Primitives.hpp"
#include "render/Shader.hpp"

#include <glad/glad.h>

#include <algorithm>
#include <cmath>

namespace artouste::app {

namespace {

/* Repère de la lampe : vitre à l'origine, faisceau vers +X, étrier vers +Y. Cotes en
   mètres. 22 cm de diamètre : plus gros, il toucherait le sol patins posés. */
constexpr float RAYON_BORD   = 0.110f;
constexpr float RAYON_CORPS  = 0.098f;
constexpr float RAYON_VITRE  = 0.092f;
constexpr float LONGUEUR     = 0.260f;
constexpr float RAYON_ETRIER = 0.128f;
constexpr float X_ETRIER     = -0.115f;
constexpr int   FACETTES     = 40;

const vec3 NOIR_CORPS{0.075f, 0.078f, 0.085f};
const vec3 NOIR_BORD{0.120f, 0.123f, 0.130f};
const vec3 METAL{0.420f, 0.425f, 0.440f};
const vec3 MIROIR{0.800f, 0.810f, 0.840f};

const vec3 LUMIERE{1.0f, 0.97f, 0.88f};

using render::primitives::MeshData;

void ajouter(MeshData& vers, const MeshData& piece) {
    const auto n = static_cast<unsigned int>(vers.vertices.size());
    vers.vertices.insert(vers.vertices.end(), piece.vertices.begin(), piece.vertices.end());
    for (const unsigned int i : piece.indices) {
        vers.indices.push_back(n + i);
    }
}

/* Boîte placée dans le repère de la lampe. */
MeshData boite(const vec3& centre, const vec3& demi, const vec3& couleur) {
    MeshData b = render::primitives::box(demi, couleur);
    for (auto& s : b.vertices) {
        s.position += centre;
    }
    return b;
}

/* Bande de l'étrier : demi-cercle au-dessus du corps, d'un axe à l'autre. */
MeshData etrier() {
    MeshData        out;
    constexpr int   PAS     = 28;
    constexpr float DEMI    = 0.024f; /* demi-largeur le long de l'axe */
    constexpr float EPAISSE = 0.007f;
    for (int i = 0; i < PAS; ++i) {
        const float a = PI * (static_cast<float>(i) + 0.5f) / static_cast<float>(PAS);
        const vec3  r{0.0f, std::sin(a), std::cos(a)};
        const vec3  t{0.0f, std::cos(a), -std::sin(a)};
        MeshData    b = render::primitives::box(
            vec3{DEMI, EPAISSE, 0.55f * PI * RAYON_ETRIER / static_cast<float>(PAS)}, NOIR_BORD);
        const mat3 pose{vec3{1.0f, 0.0f, 0.0f}, r, t};
        for (auto& s : b.vertices) {
            s.position = pose * s.position + r * RAYON_ETRIER + vec3{X_ETRIER, 0.0f, 0.0f};
            s.normal   = pose * s.normal;
        }
        ajouter(out, b);
    }
    return out;
}

} /* namespace */

void Application::creerProjecteur() {
    using render::primitives::revolution;
    MeshData m;
    /* Corps, de l'arrière vers la vitre, puis la lèvre qui entoure celle-ci. */
    ajouter(m, revolution({{-LONGUEUR, 0.0f},
                           {-LONGUEUR, 0.060f},
                           {-LONGUEUR + 0.022f, RAYON_CORPS},
                           {-0.105f, RAYON_CORPS}},
                          FACETTES, NOIR_CORPS));
    ajouter(m, revolution({{-0.105f, RAYON_CORPS},
                           {-0.095f, RAYON_BORD},
                           {0.006f, RAYON_BORD},
                           {0.006f, RAYON_VITRE},
                           {-0.012f, RAYON_VITRE}},
                          FACETTES, NOIR_BORD));
    /* Réflecteur creux, du bord vers le fond, puis la lampe au centre. */
    ajouter(m, revolution({{-0.012f, RAYON_VITRE},
                           {-0.045f, 0.082f},
                           {-0.075f, 0.066f},
                           {-0.098f, 0.044f},
                           {-0.108f, 0.018f},
                           {-0.110f, 0.0f}},
                          FACETTES, MIROIR));
    ajouter(m, revolution({{-0.108f, 0.017f}, {-0.040f, 0.017f}, {-0.040f, 0.0f}}, 20, METAL));
    /* Étrier, moteurs de site sur les côtés, pivot sous le ventre. */
    ajouter(m, etrier());
    for (const float cote : {-1.0f, 1.0f}) {
        ajouter(m, boite(vec3{X_ETRIER, 0.0f, cote * (RAYON_ETRIER + 0.004f)},
                         vec3{0.026f, 0.030f, 0.014f}, METAL));
    }
    ajouter(m, boite(vec3{X_ETRIER, RAYON_ETRIER + 0.018f, 0.0f}, vec3{0.045f, 0.016f, 0.032f},
                     NOIR_CORPS));
    ajouter(m, boite(vec3{X_ETRIER, RAYON_ETRIER + 0.055f, 0.0f}, vec3{0.020f, 0.030f, 0.020f},
                     METAL));
    m_projecteurCorps = std::make_unique<render::Mesh>(m.vertices, m.indices);

    const auto disque = render::primitives::disc(1.0f, 48, vec3{1.0f});
    m_disqueLueur     = std::make_unique<render::Mesh>(disque.vertices, disque.indices);
}

void Application::drawProjecteur(const RenderContext& ctx) {
    if (!(m_projecteurVoulu || m_combat.active()) || m_viewMode == 1 || !m_projecteurCorps) {
        return;
    }
    m_shader->use();
    m_shader->setMat4("u_view", ctx.view);
    m_shader->setMat4("u_proj", ctx.proj);
    m_shader->setMat4("u_model", repereProjecteur());
    m_shader->setVec3("u_lightDir", ctx.lightDir);
    /* Ce shader ne connaît pas la nuit : on l'assombrit par la teinte. */
    m_shader->setVec3("u_tint", vec3{glm::mix(0.22f, 1.0f, ctx.isDay)});
    m_shader->setFloat("u_alpha", 1.0f);
    m_shader->setFloat("u_texMix", 0.0f);
    m_projecteurCorps->draw();
}

mat4 Application::repereProjecteur() const {
    const vec3 x = m_projecteurDir;
    const vec3 z = glm::normalize(glm::cross(x, m_projecteurHaut));
    mat4       m(1.0f);
    m[0] = vec4{x, 0.0f};
    m[1] = vec4{glm::cross(z, x), 0.0f};
    m[2] = vec4{z, 0.0f};
    m[3] = vec4{m_projecteurPos, 1.0f};
    return m;
}

void Application::drawLueurProjecteur() {
    const vec3  oeil  = m_camera.position() - m_renderOrigin;
    const vec3  vers  = oeil - m_projecteurPos;
    const float dist  = std::max(0.1f, glm::length(vers));
    const float face  = std::max(0.0f, glm::dot(vers / dist, m_projecteurDir));
    const float force = m_projecteurOn;

    /* Vitre allumée : un disque net, vu de biais il s'aplatit avec la lampe. */
    const mat4 lampe = repereProjecteur();
    mat4       vitre(1.0f);
    vitre[0] = lampe[1] * RAYON_VITRE;
    vitre[1] = lampe[0];
    vitre[2] = lampe[2] * RAYON_VITRE;
    vitre[3] = lampe * vec4{0.002f, 0.0f, 0.0f, 1.0f};
    drawLueur(vitre, LUMIERE, force * glm::mix(0.35f, 1.0f, face), true);

    /* Éblouissement : fort dans l'axe, nul de côté et de dos. Il grandit avec la distance
       moins vite que la perspective, pour rester visible de loin sans envahir de près. */
    const float axe   = face * face * face;
    const float rayon = 0.32f * clamp(std::sqrt(dist / 4.0f), 1.0f, 7.0f);
    drawHalo(m_projecteurPos + m_renderOrigin, rayon * (0.6f + 0.9f * axe), LUMIERE,
             force * (0.06f * std::min(1.0f, 6.0f * face) + 0.85f * axe));
}

void Application::drawHalo(const vec3& centre, float rayon, const vec3& couleur, float force) {
    /* Le disque est dans le plan XZ : ses axes prennent la droite et le haut de l'image. */
    const mat4 vue    = m_camera.view();
    const vec3 droite{vue[0][0], vue[1][0], vue[2][0]};
    const vec3 haut{vue[0][1], vue[1][1], vue[2][1]};
    const vec3 avant{vue[0][2], vue[1][2], vue[2][2]};
    /* Avancé vers l'oeil : sinon la cellule coupe le halo d'un bord net. */
    const vec3  vers = m_camera.position() - centre;
    const float d    = glm::length(vers);
    const vec3  p    = centre - m_renderOrigin + vers * (std::min(0.5f * rayon, 0.4f * d) / std::max(d, 0.01f));
    mat4        m(1.0f);
    m[0] = vec4{droite * rayon, 0.0f};
    m[1] = vec4{avant, 0.0f};
    m[2] = vec4{haut * rayon, 0.0f};
    m[3] = vec4{p, 1.0f};
    drawLueur(m, couleur, force, false);
}

void Application::drawLueur(const mat4& pose, const vec3& couleur, float force, bool net) {
    if (force <= 0.003f || !m_disqueLueur || !m_lueurShader) {
        return;
    }
    m_lueurShader->use();
    m_lueurShader->setMat4("u_view", m_camera.view() * glm::translate(mat4(1.0f), m_renderOrigin));
    m_lueurShader->setMat4("u_proj", m_camera.projPaysage());
    m_lueurShader->setMat4("u_model", pose);
    m_lueurShader->setVec3("u_couleur", couleur);
    m_lueurShader->setFloat("u_force", force);
    m_lueurShader->setFloat("u_net", net ? 1.0f : 0.0f);
    glBlendFunc(GL_SRC_ALPHA, net ? GL_ONE_MINUS_SRC_ALPHA : GL_ONE);
    m_disqueLueur->draw();
    /* Rend l'état attendu par les lueurs qui suivent (voir drawEngineEffects). */
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    m_flatShader->use();
}

} /* namespace artouste::app */

/*
 * OmbreRelief.cpp
 * Textures d'ombre du relief et suivi du soleil.
 *
 * Auteur : O. Booklage
 * Date : janvier 2027
 * Licence : GPL v2
 */

#include "render/OmbreRelief.hpp"

#include "render/Shader.hpp"
#include "render/Terrain.hpp"

#include <glad/glad.h>

#include <chrono>
#include <cstdio>
#include <utility>

namespace artouste::render {

namespace {

/* Côté maximal de la grille balayée : un point tous les 17 m sur Ossau. */
constexpr int COTE_MAX = 1024;
/* Angle du soleil entre deux calculs : environ une seconde en vol. */
constexpr float CRAN_RAD = 0.0052f;
/* Au-delà, l'heure a été changée à la main : calcul immédiat, sans fondu. */
constexpr float SAUT_RAD = 0.05f;
/* Soleil jamais plus bas que 2 degrés : l'ombre tiendrait toute la carte. */
constexpr float HAUTEUR_MIN = 0.035f;
/* Demi-diamètre apparent du soleil, en radians. */
constexpr float DEMI_SOLEIL_RAD = 0.00465f;

float angle(const vec3& a, const vec3& b) {
    return std::acos(glm::clamp(glm::dot(a, b), -1.0f, 1.0f));
}

}  /* namespace */

OmbreRelief::OmbreRelief(const Terrain& terrain) {
    const std::vector<float>& source = terrain.hauteurs();
    const int cols = terrain.gridCols();
    const int rows = terrain.gridRows();
    const int pas  = std::max(1, (std::max(cols, rows) + COTE_MAX - 1) / COTE_MAX);
    m_grille.cols  = (cols - 1) / pas + 1;
    m_grille.rows  = (rows - 1) / pas + 1;
    m_grille.dx    = 2.0f * terrain.halfWidth() / static_cast<float>(cols - 1) * static_cast<float>(pas);
    m_grille.dz    = 2.0f * terrain.halfHeight() / static_cast<float>(rows - 1) * static_cast<float>(pas);
    m_coin = vec2{terrain.originX() - terrain.halfWidth(), terrain.originZ() - terrain.halfHeight()};
    m_grille.hauteurs.reserve(static_cast<std::size_t>(m_grille.cols) *
                              static_cast<std::size_t>(m_grille.rows));
    for (int j = 0; j < m_grille.rows; ++j) {
        for (int i = 0; i < m_grille.cols; ++i) {
            m_grille.hauteurs.push_back(
                source[static_cast<std::size_t>(j * pas) * static_cast<std::size_t>(cols) +
                       static_cast<std::size_t>(i * pas)]);
        }
    }

    glGenTextures(2, m_textures.data());
    for (const unsigned int texture : m_textures) {
        glBindTexture(GL_TEXTURE_2D, texture);
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RG32F, m_grille.cols, m_grille.rows, 0, GL_RG, GL_FLOAT,
                     nullptr);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    }
    glBindTexture(GL_TEXTURE_2D, 0);
}

OmbreRelief::~OmbreRelief() {
    if (m_calcul.valid()) {
        m_calcul.wait(); /* le fil lit m_grille */
    }
    glDeleteTextures(2, m_textures.data());
}

void OmbreRelief::envoyer(unsigned int texture, const std::vector<vec2>& ombre) const {
    glBindTexture(GL_TEXTURE_2D, texture);
    glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, m_grille.cols, m_grille.rows, GL_RG, GL_FLOAT,
                    ombre.data());
}

void OmbreRelief::suivre(const vec3& versSoleil) {
    /* L'ombre s'efface au crépuscule en même temps que le jour (voir isDay). */
    m_force = glm::smoothstep(-0.2f, 0.0f, versSoleil.y);
    if (m_force <= 0.0f) {
        return;
    }
    const vec3 soleil =
        glm::normalize(vec3{versSoleil.x, std::max(versSoleil.y, HAUTEUR_MIN), versSoleil.z});
    /* Un écart d'angle sur le soleil déplace l'altitude d'ombre de 1 + tan2. */
    const float horizontal2 = std::max(1.0f - soleil.y * soleil.y, 1e-4f);
    m_penombre              = DEMI_SOLEIL_RAD / horizontal2;

    glActiveTexture(GL_TEXTURE0);
    if (angle(soleil, m_soleilApres) > SAUT_RAD) {
        if (m_calcul.valid()) {
            m_calcul.get(); /* calcul d'une heure abandonnée */
        }
        const auto              debut = std::chrono::steady_clock::now();
        const std::vector<vec2> ombre = balayerOmbre(m_grille, soleil);
        const auto              milieu = std::chrono::steady_clock::now();
        for (const unsigned int texture : m_textures) {
            envoyer(texture, ombre);
        }
        using Ms = std::chrono::duration<double, std::milli>;
        std::printf("[ombre] relief %d x %d : balayage %.1f ms, envoi %.1f ms.\n", m_grille.cols,
                    m_grille.rows, Ms(milieu - debut).count(),
                    0.5 * Ms(std::chrono::steady_clock::now() - milieu).count());
        m_soleilApres = soleil;
    } else if (m_calcul.valid() &&
               m_calcul.wait_for(std::chrono::seconds(0)) == std::future_status::ready) {
        std::swap(m_textures[0], m_textures[1]);
        envoyer(m_textures[1], m_calcul.get());
        m_soleilApres = m_soleilCalcul;
    }

    const float ecart = angle(soleil, m_soleilApres);
    m_fondu           = glm::clamp(ecart / CRAN_RAD, 0.0f, 1.0f);
    if (ecart >= CRAN_RAD && !m_calcul.valid()) {
        m_soleilCalcul = soleil;
        m_calcul = std::async(std::launch::async,
                              [this, soleil] { return balayerOmbre(m_grille, soleil); });
    }

    glActiveTexture(GL_TEXTURE0 + UNITE_AVANT);
    glBindTexture(GL_TEXTURE_2D, m_textures[0]);
    glActiveTexture(GL_TEXTURE0 + UNITE_APRES);
    glBindTexture(GL_TEXTURE_2D, m_textures[1]);
    glActiveTexture(GL_TEXTURE0);
}

void OmbreRelief::regler(Shader& shader, const vec3& origine) const {
    const vec2 taille{static_cast<float>(m_grille.cols) * m_grille.dx,
                      static_cast<float>(m_grille.rows) * m_grille.dz};
    /* Le point (i, j) de la grille est au centre de son texel. */
    const vec2 demiPas{0.5f * m_grille.dx, 0.5f * m_grille.dz};
    shader.setInt("u_ombreReliefAvant", UNITE_AVANT);
    shader.setInt("u_ombreReliefApres", UNITE_APRES);
    shader.setVec2("u_ombreReliefCoin", m_coin - demiPas - vec2{origine.x, origine.z});
    shader.setVec2("u_ombreReliefTaille", taille);
    shader.setFloat("u_ombreReliefFondu", m_fondu);
    shader.setFloat("u_ombreReliefForce", m_force);
    shader.setFloat("u_ombreReliefPenombre", m_penombre);
}

}  /* namespace artouste::render */

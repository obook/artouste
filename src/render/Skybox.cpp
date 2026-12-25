/*
 * Skybox.cpp
 * Affiche le ciel : on dessine un grand triangle au fond de l'image et
 * on désactive l'écriture de profondeur pour qu'il reste derrière tous
 * les autres objets.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "render/Skybox.hpp"

#include <glad/glad.h>

#include "render/Shader.hpp"

#include <cmath>

namespace artouste::render {

namespace {

/* Passage du repère monde (X est, Y haut, Z sud) aux coordonnées équatoriales, pour
   un soir de la mi-août à 43 degrés nord. L'heure se lit sur la course du soleil. Le
   ciel tourne dix fois moins vite qu'elle : une nuit de jeu dure dix minutes, et les
   étoiles défileraient sous les yeux du pilote. */
mat4 versEquatorial(const vec3& sunDir) {
    constexpr float LATITUDE       = 0.7505f; /* 43 degrés */
    constexpr float SIDERAL_MINUIT = 5.262f;  /* 20 h 06 au méridien : le ciel de 22 h 30 */
    constexpr float RALENTI        = 0.1f;
    /* Écart à minuit, entre -12 h et +12 h : le raccord tombe à midi, en plein jour. */
    const float depuisMinuit = std::remainder(std::atan2(sunDir.y, sunDir.x) + 0.5f * PI, TWO_PI);
    const float heure        = SIDERAL_MINUIT + RALENTI * depuisMinuit;
    const vec3  sud(0.0f, std::cos(LATITUDE), std::sin(LATITUDE)); /* équateur au méridien */
    const vec3  est(1.0f, 0.0f, 0.0f);
    const vec3  pole(0.0f, std::sin(LATITUDE), -std::cos(LATITUDE));
    const vec3  x = std::cos(heure) * sud - std::sin(heure) * est;
    const vec3  y = std::sin(heure) * sud + std::cos(heure) * est;
    return mat4(glm::transpose(mat3(x, y, pole)));
}

} /* namespace */

Skybox::Skybox(const std::filesystem::path& cheminLune,
               const std::filesystem::path& cheminVoieLactee) {
    glGenVertexArrays(1, &m_vao);
    if (std::filesystem::exists(cheminLune)) {
        m_lune = Texture(cheminLune);
    }
    m_aVoieLactee = std::filesystem::exists(cheminVoieLactee);
    if (m_aVoieLactee) {
        m_voieLactee = Texture(cheminVoieLactee);
    }
}

Skybox::~Skybox() {
    if (m_vao != 0) {
        glDeleteVertexArrays(1, &m_vao);
    }
}

void Skybox::draw(Shader& shader, const mat4& invRotProj, const vec3& sunDir, const vec3& moonDir,
                  const vec3& fogColor, float timeSeconds, float noirceur) const {
    shader.use();
    shader.setMat4("u_invViewProj", invRotProj);
    shader.setVec3("u_sunDir", sunDir);
    shader.setVec3("u_moonDir", moonDir);
    shader.setVec3("u_fogColor", fogColor);
    shader.setFloat("u_time", timeSeconds);
    shader.setInt("u_lune", 0);
    m_lune.bind(0);
    shader.setMat4("u_celeste", versEquatorial(sunDir));
    shader.setFloat("u_voieForce", m_aVoieLactee ? noirceur : 0.0f);
    shader.setFloat("u_noirceur", noirceur);
    shader.setInt("u_voieLactee", 1);
    if (m_aVoieLactee) {
        m_voieLactee.bind(1);
    }

    /*
     * On désactive le test et l'écriture de profondeur le temps de
     * tracer le ciel, puis on les rétablit pour le reste de la scène.
     */
    glDepthMask(GL_FALSE);
    glDisable(GL_DEPTH_TEST);
    glBindVertexArray(m_vao);
    glDrawArrays(GL_TRIANGLES, 0, 3);
    glBindVertexArray(0);
    glEnable(GL_DEPTH_TEST);
    glDepthMask(GL_TRUE);
}

}  /* namespace artouste::render */

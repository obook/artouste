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

namespace artouste::render {

Skybox::Skybox(const std::filesystem::path& cheminLune) {
    glGenVertexArrays(1, &m_vao);
    if (std::filesystem::exists(cheminLune)) {
        m_lune = Texture(cheminLune);
    }
}

Skybox::~Skybox() {
    if (m_vao != 0) {
        glDeleteVertexArrays(1, &m_vao);
    }
}

void Skybox::draw(Shader& shader, const mat4& invRotProj, const vec3& sunDir, const vec3& moonDir,
                  const vec3& fogColor, float timeSeconds) const {
    shader.use();
    shader.setMat4("u_invViewProj", invRotProj);
    shader.setVec3("u_sunDir", sunDir);
    shader.setVec3("u_moonDir", moonDir);
    shader.setVec3("u_fogColor", fogColor);
    shader.setFloat("u_time", timeSeconds);
    shader.setInt("u_lune", 0);
    m_lune.bind(0);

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

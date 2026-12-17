/*
 * OmbreHelico.cpp
 * Carte d'ombre de l'appareil : voir OmbreHelico.hpp.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/OmbreHelico.hpp"

#include <glad/glad.h>

#include <cmath>
#include <cstdio>

namespace artouste::render {

namespace {

constexpr int   TAILLE = 2048;   /* texels de côté : 7 mm au sol, un tube en fait cinq */
constexpr float DEMI   = 7.5f;   /* demi-côté de la boîte autour de l'appareil (m) : le bout de
                                    pale avant passe à 7,15 m de son origine */
constexpr float RECUL  = 50.0f;  /* l'oeil de la lumière, en amont de l'appareil (m) */
constexpr float LOIN   = 3000.0f; /* portée : l'ombre d'un appareil en vol tombe loin */
/* Marge vers le soleil du seuil 'centreZ'. Posé, l'origine de l'appareil est au ras du
   sol : sans elle, la moitié du disque rotor côté soleil n'avait pas d'ombre. Son bord
   le plus proche du soleil est à 7,15 m de l'origine. */
constexpr float MARGE_VOILE = 8.0f;
/* TAILLE, DEMI et LOIN sont recopiés dans ombreHelico() (terrain.frag, model.frag). */

}  /* namespace */

OmbreHelico::OmbreHelico() {
    glGenTextures(1, &m_texture);
    glBindTexture(GL_TEXTURE_2D, m_texture);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT24, TAILLE, TAILLE, 0, GL_DEPTH_COMPONENT,
                 GL_FLOAT, nullptr);
    /* Comparaison faite par le GPU, filtrée : chaque lecture mêle quatre
       texels, ce qui adoucit le bord de l'ombre. */
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_COMPARE_REF_TO_TEXTURE);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_FUNC, GL_LEQUAL);
    /* Hors de la boîte : profondeur maximale, donc pas d'ombre. */
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_BORDER);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_BORDER);
    const float bord[4] = {1.0f, 1.0f, 1.0f, 1.0f};
    glTexParameterfv(GL_TEXTURE_2D, GL_TEXTURE_BORDER_COLOR, bord);

    /* Même carte lue en profondeur brute, pour mesurer la distance des pièces
       qui font ombre (largeur de la pénombre) : un échantillonneur à part,
       sans comparaison, prend le pas sur les réglages de la texture. */
    glGenSamplers(1, &m_lecteur);
    glSamplerParameteri(m_lecteur, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
    glSamplerParameteri(m_lecteur, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
    glSamplerParameteri(m_lecteur, GL_TEXTURE_COMPARE_MODE, GL_NONE);
    glSamplerParameteri(m_lecteur, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_BORDER);
    glSamplerParameteri(m_lecteur, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_BORDER);
    glSamplerParameterfv(m_lecteur, GL_TEXTURE_BORDER_COLOR, bord);

    /* Voile : opacité des pièces translucides, nulle hors de la boîte. */
    glGenTextures(1, &m_voile);
    glBindTexture(GL_TEXTURE_2D, m_voile);
    glTexImage2D(GL_TEXTURE_2D, 0, GL_R8, TAILLE, TAILLE, 0, GL_RED, GL_UNSIGNED_BYTE, nullptr);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_BORDER);
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_BORDER);
    const float rien[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    glTexParameterfv(GL_TEXTURE_2D, GL_TEXTURE_BORDER_COLOR, rien);

    glGenFramebuffers(1, &m_fbo);
    glBindFramebuffer(GL_FRAMEBUFFER, m_fbo);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_TEXTURE_2D, m_texture, 0);
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, m_voile, 0);
    if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE) {
        std::fprintf(stderr, "[ombre] carte d'ombre refusée par le pilote : pas d'ombre.\n");
        glDeleteFramebuffers(1, &m_fbo);
        m_fbo = 0;
    }
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
}

OmbreHelico::~OmbreHelico() {
    glDeleteFramebuffers(1, &m_fbo);
    glDeleteTextures(1, &m_texture);
    glDeleteTextures(1, &m_voile);
    glDeleteSamplers(1, &m_lecteur);
}

mat4 OmbreHelico::commencer(const vec3& centre, const vec3& versLumiere) {
    glGetIntegerv(GL_VIEWPORT, m_ecran);
    glBindFramebuffer(GL_FRAMEBUFFER, m_fbo);
    glViewport(0, 0, TAILLE, TAILLE);
    const float zero = 0.0f;
    const float un   = 1.0f;
    glClearBufferfv(GL_COLOR, 0, &zero);
    glClearBufferfv(GL_DEPTH, 0, &un);
    /* Des pièces translucides superposées, le voile garde la plus opaque. */
    glBlendEquation(GL_MAX);

    /* Astre presque au zénith : la verticale ne peut plus servir de haut. */
    const vec3 haut = std::fabs(versLumiere.y) > 0.99f ? vec3{1.0f, 0.0f, 0.0f}
                                                       : vec3{0.0f, 1.0f, 0.0f};
    const mat4 vue  = glm::lookAt(centre + versLumiere * RECUL, centre, haut);
    const mat4 proj = glm::ortho(-DEMI, DEMI, -DEMI, DEMI, 1.0f, LOIN);
    const mat4 vueProj = proj * vue;
    /* De [-1, 1] à [0, 1] sur les trois axes. */
    const mat4 versTexture = glm::translate(mat4(1.0f), vec3{0.5f}) *
                             glm::scale(mat4(1.0f), vec3{0.5f});
    m_matrice = versTexture * vueProj;
    m_centreZ = (m_matrice * vec4(centre + versLumiere * MARGE_VOILE, 1.0f)).z;
    return vueProj;
}

void OmbreHelico::finir() const {
    glBlendEquation(GL_FUNC_ADD);
    glBindFramebuffer(GL_FRAMEBUFFER, 0);
    glViewport(m_ecran[0], m_ecran[1], m_ecran[2], m_ecran[3]);
}

void OmbreHelico::lier() const {
    glActiveTexture(GL_TEXTURE0 + UNITE);
    glBindTexture(GL_TEXTURE_2D, m_texture);
    glActiveTexture(GL_TEXTURE0 + UNITE_PROF);
    glBindTexture(GL_TEXTURE_2D, m_texture);
    glBindSampler(UNITE_PROF, m_lecteur);
    glActiveTexture(GL_TEXTURE0 + UNITE_VOILE);
    glBindTexture(GL_TEXTURE_2D, m_voile);
    glActiveTexture(GL_TEXTURE0);
}

}  /* namespace artouste::render */

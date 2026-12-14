/*
 * ApplicationGroundShadow.cpp
 * Ombre portée de l'appareil : sa profondeur vue de l'astre levé (soleil le
 * jour, lune la nuit, à l'opposé du soleil) est rendue dans une carte d'ombre
 * (render/OmbreHelico), que terrain.frag et model.frag (hélipads) lisent pour
 * s'assombrir. L'ombre a la silhouette exacte de l'appareil et suit le relief.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "render/LoadedHelicopter.hpp"
#include "render/OmbreHelico.hpp"
#include "render/Shader.hpp"
#include "util/Math.hpp"

namespace artouste::app {

void Application::preparerOmbre(const RenderContext& ctx,
                                 const mat4& base,
                                 float rotorAngle,
                                 float rotorFraction,
                                 float rudder,
                                 float cyclicLong,
                                 float cyclicLat,
                                 float collective) {
    m_ombreForce = 0.0f;
    if (!m_loadedHeli || !m_ombreHelico || !m_ombreHelico->valide()) {
        return;
    }
    /* Astre éclairant : le soleil levé, sinon une lune simplifiée à l'opposé.
       L'ombre naît au-dessus de l'horizon ; celle de la lune est bien plus
       faible. */
    const bool  soleilLeve = ctx.lightDir.y > 0.0f;
    const vec3  versAstre  = soleilLeve ? ctx.lightDir : -ctx.lightDir;
    const float leve       = clamp((versAstre.y - 0.02f) / 0.20f, 0.0f, 1.0f);
    constexpr float LUNE   = 0.30f;
    m_ombreForce           = leve * (soleilLeve ? 1.0f : LUNE);
    if (m_ombreForce <= 0.0f) {
        return;
    }

    const mat4 pose = ctx.toRel * base;
    const mat4 vueProj = m_ombreHelico->commencer(vec3(pose[3]), glm::normalize(versAstre));
    m_ombreShader->use();
    m_ombreShader->setMat4("u_view", vueProj);
    m_ombreShader->setMat4("u_proj", mat4(1.0f));
    m_ombreShader->setInt("u_texture", 0);
    /* Pilote entier : sa tête porte ombre même en vue cockpit. Les instruments
       ne servent à rien ici. */
    m_loadedHeli->draw(*m_ombreShader, pose, rotorAngle, rotorFraction, true, rudder,
                       cyclicLong, cyclicLat, collective, 0.0f, 0.0f, 0.0f);
    m_ombreHelico->finir();
    m_ombreHelico->lier();
    m_ombreMat     = m_ombreHelico->matrice();
    m_ombreCentreZ = m_ombreHelico->centreZ();
}

} /* namespace artouste::app */

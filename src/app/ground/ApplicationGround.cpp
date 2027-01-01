/*
 * ApplicationGround.cpp
 * Décalques posés au sol et dessinés avant l'appareil : les hélipads (départ et
 * ceux du terrain) et les traces de brûlure laissées par les impacts de
 * roquettes. L'ombre portée de l'appareil (carte d'ombre) vit dans
 * ApplicationGroundShadow.cpp et le rendu des balises HAPI dans
 * ApplicationGroundHapi.cpp. Les hélipads gardent le test de profondeur (le
 * relief peut donc les cacher) mais tirent leur profondeur vers la caméra
 * (polygon offset) pour éviter le z-fighting au ras du relief ; ils n'écrivent
 * pas la profondeur et l'appareil, dessiné après, les recouvre.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "render/Camera.hpp"
#include "render/Mesh.hpp"
#include "render/Model.hpp"
#include "render/OmbreRelief.hpp"
#include "render/Shader.hpp"
#include "render/Terrain.hpp"
#include "app/types/RenderContext.hpp"
#include "util/Math.hpp"

#include <glad/glad.h>

#include <cmath>

namespace artouste::app {

void Application::drawHelipads(const mat4& view, const mat4& proj, const vec3& lightDir) {
    /*
     * Hélipads : celui de la zone de départ (où l'appareil démarre et où le reset,
     * touche X ou R, le ramène), plus ceux propres au terrain (hôpital, ports...)
     * listés dans helipads.txt. Chacun est posé à plat juste au-dessus du sol pour
     * rester visible sans accrocher le relief.
     */
    if (!m_helipad) {
        return;
    }

    /* Le disque du pad est quasiment dans le plan du sol : au test de profondeur
       brut, les deux se disputaient la profondeur et le pad se brisait en damier
       (z-fighting), surtout posé au ras de l'eau (Capbreton). Couper le test
       réglait le damier mais faisait du pad un tampon : ses pixels recouvraient
       tout le paysage déjà rendu, montagnes comprises (flagrant au sommet du pic
       du Midi d'Ossau). On garde donc le test et on tire la profondeur du pad
       vers la caméra (polygon offset) : il gagne contre le sol qui le porte, mais
       le relief devant lui le cache normalement. Il n'écrit pas la profondeur ;
       l'appareil, dessiné après, le recouvre proprement. */
    glDepthMask(GL_FALSE);
    glEnable(GL_POLYGON_OFFSET_FILL);
    glPolygonOffset(-2.0f, -2.0f);

    /* Pose un hélipad à plat au point (x, z) du monde, juste au-dessus du sol.
       On cale le disque sur la hauteur du sol AU CENTRE, c'est-à-dire le niveau
       où repose l'appareil : ainsi les patins touchent toujours le pad. (Sur une
       forte pente, le bord amont du disque peut affleurer le relief, moindre mal
       comparé à un pad qui flotterait au-dessus des patins.) */
    /* Rendu relatif à la caméra : la vue reçue est déjà relative à m_renderOrigin ;
       on retranche donc la même origine des positions monde et de u_camPos. */
    const vec3 camPosRel = m_camera.position() - m_renderOrigin;
    const float isDay = glm::clamp(lightDir.y + 0.2f, 0.0f, 1.0f); /* comme ApplicationRender.cpp */
    const auto drawPad = [&](float x, float z, float capDeg) {
        const float padTop = m_terrain->heightAt(x, z);
        /* Cap du marquage : le H sort du maillage montants selon Z, soit l'axe
           nord-sud, ce qui correspond au cap 0. Une rotation de -cap autour de la
           verticale met donc ses montants sur l'axe demandé (le H étant symétrique
           d'un demi-tour, cap et cap + 180 donnent la même figure). */
        const mat4 padModel =
            glm::rotate(glm::translate(mat4(1.0f), vec3{x - m_renderOrigin.x, padTop + 0.08f,
                                                        z - m_renderOrigin.z}),
                        glm::radians(-capDeg), vec3{0.0f, 1.0f, 0.0f});
        /* Jupe sous le disque : sur un pad perché, le plateau surplombe le relief ;
           la paroi cylindrique habille la tranche (sa partie enterrée est cachée
           par le test de profondeur). Vraie géométrie : elle écrit la profondeur,
           pour que le disque, dessiné après sans l'écrire, ne transparaisse pas au
           travers vu de dessous. */
        if (m_padSkirt) {
            glDepthMask(GL_TRUE);
            /* Sans décalage de profondeur : il la ferait traverser le sol, en
               pointillés, au bord du disque. */
            glDisable(GL_POLYGON_OFFSET_FILL);
            m_shader->use();
            m_shader->setFloat("u_alpha", 1.0f);
            /* Teinte du disque : à l'ombre, la tranche faisait un filet noir. */
            m_shader->setVec3("u_tint", vec3{glm::mix(1.0f, 2.6f, glm::min(isDay / 0.6f, 1.0f))});
            m_shader->setFloat("u_texMix", 0.0f);
            m_shader->setMat4("u_view", view);
            m_shader->setMat4("u_proj", proj);
            m_shader->setMat4(
                "u_model",
                glm::translate(mat4(1.0f),
                               vec3{x - m_renderOrigin.x, padTop + 0.06f, z - m_renderOrigin.z}));
            /* Lumière verticale : la paroi ne reçoit que l'ambiante, égale sur tout le tour. */
            m_shader->setVec3("u_lightDir", vec3{0.0f, 1.0f, 0.0f});
            if (m_ombreRelief) {
                m_ombreRelief->regler(*m_shader, m_renderOrigin);
            }
            m_padSkirt->draw();
            m_shader->setFloat("u_ombreReliefForce", 0.0f); /* shader partagé */
            glEnable(GL_POLYGON_OFFSET_FILL);
            glDepthMask(GL_FALSE);
        }
        if (m_helipadModel) {
            /* Version texturée (modèle Blender), dessinée avec le shader des modèles. */
            m_modelShader->use();
            m_modelShader->setMat4("u_view", view);
            m_modelShader->setMat4("u_proj", proj);
            m_modelShader->setMat4("u_model", padModel);
            m_modelShader->setVec3("u_lightDir", lightDir);
            m_modelShader->setVec3("u_camPos", camPosRel);
            m_modelShader->setInt("u_texture", 0);
            /* La nuit, les six feux du pad (voir initScene) posent chacun leur
               halo sur la dalle ; remis à zéro ensuite, le shader sert aussi à
               l'appareil. */
            m_modelShader->setFloat("u_isDay", isDay);
            if (nuitLampadaires(lightDir) > 0.0f && !m_combat.active()) { /* zombie : arène noire */
                std::vector<vec3> feux;
                for (const vec4& f : feuxDuPad(x, z)) {
                    feux.push_back(vec3{f.x, f.y, f.z} - m_renderOrigin);
                }
                m_modelShader->setInt("u_nbFeux", static_cast<int>(feux.size()));
                m_modelShader->setVec3Array("u_feux", &feux[0].x, static_cast<int>(feux.size()));
            }
            /* Mode zombie : la dalle reçoit le phare de l'appareil. */
            m_modelShader->setVec3("u_spotPos", m_projecteurPos);
            m_modelShader->setVec3("u_spotDir", m_projecteurDir);
            m_modelShader->setFloat("u_spotOn", m_projecteurOn);
            /* L'ombre de l'appareil sur la dalle ; coupée ensuite, le même
               shader dessinant l'appareil. */
            m_modelShader->setMat4("u_ombreMat", m_ombreMat);
            m_modelShader->setFloat("u_ombreForce", m_ombreForce);
            m_modelShader->setFloat("u_ombreCentreZ", m_ombreCentreZ);
            if (m_ombreRelief) {
                m_ombreRelief->regler(*m_modelShader, m_renderOrigin);
            }
            m_helipadModel->draw(*m_modelShader, render::Pass::Opaque);
            m_modelShader->setInt("u_nbFeux", 0);
            m_modelShader->setFloat("u_spotOn", 0.0f);
            m_modelShader->setFloat("u_ombreForce", 0.0f);
        } else {
            /* Repli procédural (aplats de couleur). */
            m_shader->use();
            m_shader->setFloat("u_alpha", 1.0f);
            m_shader->setVec3("u_tint", vec3{1.0f});
            m_shader->setFloat("u_texMix", 0.0f);
            m_shader->setMat4("u_view", view);
            m_shader->setMat4("u_proj", proj);
            m_shader->setMat4("u_model", padModel);
            m_shader->setVec3("u_lightDir", lightDir);
            m_helipad->draw();
        }
    };

    for (const vec3& pad : padsDessines()) {
        drawPad(pad.x, pad.y, pad.z);
    }

    glDisable(GL_POLYGON_OFFSET_FILL);
    glPolygonOffset(0.0f, 0.0f);
    glDepthMask(GL_TRUE);
}

std::vector<vec4> Application::feuxDuPad(float x, float z) const {
    /* Six feux verts au bord de la dalle (périmètre d'hélistation, OACI),
       juste à l'intérieur de l'anneau blanc, encastrés. Type 2 pour
       lampadaires.vert. */
    const float y = m_terrain->heightAt(x, z) + 0.25f;
    std::vector<vec4> feux;
    for (int k = 0; k < 6; ++k) {
        const float a = glm::radians(60.0f * static_cast<float>(k));
        feux.push_back(vec4{x + 6.3f * std::cos(a), y, z + 6.3f * std::sin(a), 2.0f});
    }
    return feux;
}

std::vector<vec3> Application::padsDessines() const {
    /* Hélipads du terrain, convertis de lon/lat en position monde et ignorés
       s'ils tombent hors de l'emprise courante. */
    const float halfW = m_terrain->halfWidth();
    const float halfH = m_terrain->halfHeight();
    const float origX = m_terrain->originX();
    const float origZ = m_terrain->originZ();
    /* Le départ est calé sur l'hélipad le plus proche du repère de la carte (voir
       initScene) : quand la carte en déclare, le pad de départ est donc l'un d'eux,
       et le tracer une seconde fois croiserait deux H de caps différents. */
    std::vector<vec3> pads;
    bool departCouvert = false;
    for (const render::Landmark& pad : m_terrain->helipads()) {
        float x = 0.0f, z = 0.0f;
        m_terrain->worldAt(pad.lon, pad.lat, x, z);
        if (std::fabs(x - origX) <= halfW && std::fabs(z - origZ) <= halfH) {
            pads.push_back(vec3{x, z, pad.headingDeg});
        }
        const float dx = x - m_startPos.x, dz = z - m_startPos.z;
        if (dx * dx + dz * dz < 1.0f) {
            departCouvert = true;
        }
    }
    /* Hélipad de départ, seulement si la carte n'en a pas déclaré un à cet endroit. */
    if (!departCouvert) {
        pads.push_back(vec3{m_startPos.x, m_startPos.z, 0.0f});
    }
    return pads;
}

void Application::drawScorchMarks(const mat4& view, const mat4& proj) {
    if (!m_combat.active() || !m_shadowShader || !m_shadowDisc) {
        return;
    }
    const std::vector<RocketSystem::ScorchView> scorches = m_combat.scorches();
    if (scorches.empty()) {
        return;
    }

    constexpr float DISC_MESH_R = 6.0f;   /* rayon du maillage de disque (cf. disc(6, ...)) */
    constexpr float SCORCH_ALPHA = 0.55f; /* opacité max (gris foncé, pas noir pur) */
    /* Part de l'allongement reportée vers l'avant : une roquette rasante projette
       sa gerbe devant elle, pas également de part et d'autre du point d'impact.
       0 centrerait l'ellipse, 1 la ferait commencer exactement à l'impact. */
    constexpr float SCORCH_FORWARD_BIAS = 0.45f;

    m_shadowShader->use();
    m_shadowShader->setMat4("u_view", view);
    m_shadowShader->setMat4("u_proj", proj);

    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    /* Décalage de profondeur pour ne pas lutter avec le sol (comme l'ombre). */
    glEnable(GL_POLYGON_OFFSET_FILL);
    glPolygonOffset(-1.0f, -1.0f);

    for (const RocketSystem::ScorchView& s : scorches) {
        /* Disque du maillage étiré en ellipse à surface constante (voir
           ScorchView::radius) : petit axe sur X, grand axe sur Z, l'axe que la
           rotation de lacet aligne sur la trajectoire de la roquette (voir
           ScorchView::yaw), puis décalé vers l'avant. Un impact vertical a une
           élongation de 1 : ni étirement, ni décalage, le rond d'avant. */
        const float stretch = std::sqrt(std::max(s.elongation, 1.0f));
        const float halfLong  = s.radius * stretch;   /* demi-grand axe (m) */
        const float halfShort = s.radius / stretch;   /* demi-petit axe (m) */
        const float scaleX  = halfShort / DISC_MESH_R;
        const float scaleZ  = halfLong / DISC_MESH_R;
        const float forward = (halfLong - s.radius) * SCORCH_FORWARD_BIAS;
        const vec3  offset{std::sin(s.yaw) * forward, 0.0f, std::cos(s.yaw) * forward};

        mat4 model = glm::translate(
            mat4(1.0f),
            vec3{s.center.x, s.center.y + 0.05f, s.center.z} + offset - m_renderOrigin);
        model = glm::rotate(model, s.yaw, vec3{0.0f, 1.0f, 0.0f});
        model = glm::scale(model, vec3{scaleX, 1.0f, scaleZ});
        m_shadowShader->setMat4("u_model", model);
        m_shadowShader->setFloat("u_alpha", SCORCH_ALPHA * s.alpha);
        m_shadowDisc->draw();
    }

    glDisable(GL_POLYGON_OFFSET_FILL);
    glPolygonOffset(0.0f, 0.0f);
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
}

} /* namespace artouste::app */

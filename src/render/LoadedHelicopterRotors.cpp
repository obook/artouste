/*
 * LoadedHelicopterRotors.cpp
 * Rotors en mouvement et pièces de livrée de l'appareil.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "render/LoadedHelicopter.hpp"

#include <glad/glad.h>

#include "render/ChargeRotor.hpp"
#include "render/LoadedHelicopterDetail.hpp"
#include "render/Model.hpp"
#include "render/Shader.hpp"

#include <cmath>

namespace artouste::render {

using namespace heli_detail;

void LoadedHelicopter::drawRotors(Shader& shader, const mat4& root, float rotorAngle,
                                  float rotorFraction, float rudder, float cyclicLong,
                                  float cyclicLat, float collective) const {
    /* L'angle du rotor principal est fourni par l'application (sens horaire vu de
       dessus, comme sur l'Alouette II ; à l'arrêt, une pale est alignée sur l'axe de
       l'appareil). La correction de nez appliquée à 'root' (demi-tour autour de Y)
       place la pale 0 vers l'arrière ; on ajoute donc un demi-tour au rotor pour qu'au
       parking une pale pointe vers l'avant et que les deux autres encadrent la sortie
       turbine. */
    const float mainAngle = rotorAngle + PI;
    const mat4  mainBase  = root * glm::translate(mat4(1.0f), MAIN_HUB) *
                           glm::rotate(mat4(1.0f), mainAngle, vec3{0.0f, 1.0f, 0.0f});
    /* Rotor de queue : son disque est vertical, on bascule donc le rotor de -90
       degrés autour de X avant de le faire tourner autour de son propre axe. Il est
       solidaire du rotor principal, d'où l'angle déduit par le rapport de vitesse
       (et de sens opposé). */
    const float tailAngle = -rotorAngle * (TAIL_SPIN / MAIN_SPIN);
    const mat4  tailBase  = root * glm::translate(mat4(1.0f), TAIL_HUB) *
                           glm::rotate(mat4(1.0f), -HALF_PI, vec3{1.0f, 0.0f, 0.0f}) *
                           glm::rotate(mat4(1.0f), tailAngle, vec3{0.0f, 1.0f, 0.0f});

    /* Conicité : les pales pendent à l'arrêt et se relèvent en cône quand le rotor
       porte l'appareil (voir ChargeRotor.hpp). Chaque pale bascule autour de son
       pied, le bout vers le haut. */
    const float cone = glm::radians(conicitePalesDeg(m_chargeRotor, rotorFraction));
    const mat4  coneMat = glm::rotate(mat4(1.0f), cone, vec3{0.0f, 0.0f, 1.0f});

    /* Plan des pales, incliné dans le sens du manche. Le moyeu reste droit, avec le
       mât. Dans le repère de 'root', le nez est vers -X et la droite vers -Z. */
    const mat4 disque =
        root * glm::translate(mat4(1.0f), MAIN_HUB + vec3{0.0f, MAIN_BLADE_RISE, 0.0f}) *
        glm::rotate(mat4(1.0f), glm::radians(inclinaisonDisqueDeg(cyclicLong, rotorFraction)),
                    vec3{0.0f, 0.0f, 1.0f}) *
        glm::rotate(mat4(1.0f), -glm::radians(inclinaisonDisqueDeg(cyclicLat, rotorFraction)),
                    vec3{1.0f, 0.0f, 0.0f}) *
        glm::rotate(mat4(1.0f), mainAngle, vec3{0.0f, 1.0f, 0.0f});

    /* Position d'une pale du rotor principal, répartie autour de l'axe (une pale
       unique recopiée et tournée), au niveau du plan rotor. */
    const auto capPale = [](int k) {
        return static_cast<float>(k) * (TWO_PI / static_cast<float>(MAIN_BLADES));
    };
    const auto mainBladeMat = [&](int k) {
        return disque * glm::rotate(mat4(1.0f), capPale(k), vec3{0.0f, 1.0f, 0.0f}) * coneMat;
    };

    /* Pale seule : elle pivote dans son bras, autour de son axe de pas (X, bord
       d'attaque en +Z). La flèche au repos reste verticale malgré ce pivot. */
    const auto dessinerPale = [&](int k, float opacite) {
        const float pas =
            glm::radians(pasPaleDeg(collective, cyclicLong, cyclicLat, rotorAngle + capPale(k)));
        shader.setVec2("u_flechePale",
                       flechePale(rotorFraction) * vec2{std::cos(pas), std::sin(pas)});
        drawModel(shader, m_mainBlade,
                  mainBladeMat(k) * glm::rotate(mat4(1.0f), -pas, vec3{1.0f, 0.0f, 0.0f}),
                  Pass::Opaque, opacite);
        shader.setVec2("u_flechePale", vec2{0.0f});
    };

    /* Position d'une pale du rotor de queue, même principe. */
    const auto tailBladeMat = [&](int k) {
        const float heading =
            static_cast<float>(k) * (TWO_PI / static_cast<float>(TAIL_BLADES));
        return tailBase * glm::rotate(mat4(1.0f), heading, vec3{0.0f, 1.0f, 0.0f}) *
               glm::translate(mat4(1.0f), vec3{0.0f, TAIL_BLADE_RISE, 0.0f});
    };
    /* Pas donné par le palonnier, autour de l'axe de la pale (X, bord d'attaque en
       -Z). Il tourne vers -Y, le côté gauche de l'appareil. */
    const mat4 pasQueue =
        glm::rotate(mat4(1.0f), -glm::radians(pasQueueDeg(rudder)), vec3{1.0f, 0.0f, 0.0f});

    shader.setFloat("u_mat", MATITE_ROTOR);
    drawModel(shader, m_mainHub, mainBase, Pass::Opaque);
    shader.setFloat("u_mat", 0.0f);
    drawModel(shader, m_tailHub, tailBase, Pass::Opaque);

    /* Rotor lent ou arrêté : les pales nettes, opaques. */
    const float blur = blurFade(rotorFraction);
    if (blur <= 0.0f) {
        shader.setFloat("u_mat", MATITE_ROTOR);
        for (int k = 0; k < MAIN_BLADES; ++k) {
            drawModel(shader, m_mainArm, mainBladeMat(k), Pass::Opaque);
            dessinerPale(k, 1.0f);
        }
        shader.setFloat("u_mat", 0.0f);
        for (int k = 0; k < TAIL_BLADES; ++k) {
            drawModel(shader, m_tailBlade, tailBladeMat(k) * pasQueue, Pass::Opaque);
        }
        return;
    }

    /* En régime : les pales s'effacent, les plans flous du modèle prennent leur
       place. Les deux se dessinent en mélange, profondeur en lecture seule pour
       qu'un plan n'en cache pas un autre. */
    const float sharp   = 1.0f - blur;
    const float opacity = blur * BLUR_OPACITY;
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    shader.setFloat("u_mat", MATITE_ROTOR);
    for (int k = 0; k < MAIN_BLADES; ++k) {
        /* Les bras restent visibles, plus légers. */
        drawModel(shader, m_mainArm, mainBladeMat(k), Pass::Opaque, 1.0f - 0.6f * blur);
        if (sharp > 0.0f) {
            dessinerPale(k, sharp);
        }
        drawModel(shader, m_mainBlur, mainBladeMat(k), Pass::Opaque, opacity);
    }
    shader.setFloat("u_mat", 0.0f);
    for (int k = 0; k < TAIL_BLADES; ++k) {
        if (sharp > 0.0f) {
            drawModel(shader, m_tailBlade, tailBladeMat(k) * pasQueue, Pass::Opaque, sharp);
        }
        drawModel(shader, m_tailBlur, tailBladeMat(k), Pass::Opaque, opacity);
    }
    /* Secteurs de disque, répétés pour faire le tour complet des deux rotors. */
    for (int k = 0; k < DISC_COPIES; ++k) {
        const float heading =
            static_cast<float>(k) * (TWO_PI / static_cast<float>(DISC_COPIES));
        drawModel(shader, m_mainDisc,
                  disque * glm::rotate(mat4(1.0f), heading, vec3{0.0f, 1.0f, 0.0f}) * coneMat,
                  Pass::Opaque, opacity);
        drawModel(shader, m_tailDisc,
                  tailBase * glm::rotate(mat4(1.0f), heading, vec3{0.0f, 1.0f, 0.0f}) *
                      glm::translate(mat4(1.0f), vec3{0.0f, TAIL_BLADE_RISE, 0.0f}),
                  Pass::Opaque, opacity);
    }
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
}

void LoadedHelicopter::drawVitrages(Shader& shader, const mat4& root, bool vuePoste) const {
    /* Vitrages, dessinés en dernier. Les marquages sont dans les textures. */
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);
    /* Le verre de la cellule glTF n'a pas de texture : il lit la dernière liée,
       ce qui lui fait déjà des reflets. */
    shader.setInt("u_vitrage", m_gltf ? 0 : (vuePoste ? 2 : 1));
    drawModel(shader, m_fuselage, root * m_fuselageFix, Pass::Transparent);
    shader.setInt("u_vitrage", 0);
    /* Sans la teinte des bords, trop sombre sur de si petites pièces. */
    drawModel(shader, m_ouies, root, Pass::Transparent);
    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
}

} /* namespace artouste::render */

/*
 * ApplicationRenderEffects.cpp
 * Lueurs du moteur (feu anti-collision, feux de position, distorsion
 * thermique de la tuyère) et souffle rotor (poussière soulevée au ras du sol),
 * dessinés en dernier par-dessus la scène puisque translucides. Appelé depuis
 * renderScene (ApplicationRender.cpp).
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"

#include "app/AppConstants.hpp"
#include "render/LoadedHelicopter.hpp"
#include "render/Mesh.hpp"
#include "render/Shader.hpp"
#include "render/SouffleFx.hpp"
#include "render/Terrain.hpp"
#include "util/Math.hpp"

#include <glad/glad.h>

#include <cmath>
#include <vector>

namespace artouste::app {

namespace {

/*
 * Repères des effets moteur, dans le même repère corps que COCKPIT_EYE (X avant,
 * Y haut, Z droite, origine au centre de l'appareil). Réglés à l'oeil via le mode
 * capture (ARTOUSTE_SHOT_*).
 *
 * Strombo (feu anti-collision) : le dôme rouge du toit s'allume une brève fraction
 * de la période tant que la turbine tourne.
 */
const vec3      BEACON_POS{3.785f, 2.006f, 0.0f};  /* dôme de tools/modele/feux.py */
constexpr float BEACON_RADIUS = 0.050f;          /* rayon de la sphère (m) */
constexpr float BEACON_PERIOD = 1.2f;            /* période du clignotement (s) */
constexpr float BEACON_ON     = 0.18f;         /* fraction de la période où le feu est allumé */

/*
 * Feux de position, placés sur les lampes du modèle, en repère corps. Allumés la
 * nuit (voir renderScene). Rouge à bâbord (gauche), vert à tribord (droite).
 */
/* Ampoules des feux avant, valeurs affichées par tools/modele/feux_avant.py. */
const vec3      NAV_LEFT_POS{4.264f, 0.350f, -0.573f};   /* bâbord (rouge) */
const vec3      NAV_RIGHT_POS{4.264f, 0.350f, 0.573f};   /* tribord (vert) */
const vec3      NAV_LEFT_POS_GLTF{4.313f, 0.520f, -0.655f};   /* modèle 3dexport */
const vec3      NAV_RIGHT_POS_GLTF{4.313f, 0.520f, 0.670f};
constexpr float NAV_AVANT_RADIUS = 0.025f;            /* rayon du coeur d'un feu avant (m) */
constexpr float NAV_HALO_RADIUS  = 0.20f;             /* rayon du halo de tous les feux (m) */
/* Feu de queue blanc : mis en commentaire, l'Alouette II du plan n'en a pas à
   cet endroit ; le feu rouge de poutre (NAV_BOOM_POS) le remplace.
const vec3      NAV_TAIL_POS{-3.96f, 1.566f, 0.20f};
*/
/* Feu rouge suspendu sous la poutre, dôme de tools/modele/feux.py. */
const vec3      NAV_BOOM_POS{-0.09f, 0.613f, 0.0f};
constexpr float NAV_BOOM_RADIUS = 0.05f;              /* rayon de son coeur (m) */

/*
 * Tuyère : sortie de la turbine, derrière le bloc moteur, au départ de la poutre.
 * La turbine est haute sur le pont moteur (derrière le mât) : la sortie est donc en
 * arrière de l'origine (X négatif) et en hauteur, pas dans le carter (plus bas, plus
 * en avant). On ne dessine pas de flamme : la turbine rejette de l'air très chaud,
 * qui se traduit par une distorsion thermique localisée (léger halo bleuté qui ondule)
 * et un petit coeur tiède sur le métal de la tuyère.
 */
const vec3      NOZZLE_POS{-0.143f, 1.916f, 0.0f};    /* affichée par turbine.py */
const vec3      NOZZLE_POS_GLTF{-0.03f, 1.92f, 0.0f};  /* modèle 3dexport */
constexpr float NOZZLE_RADIUS = 0.24f;

}  /* namespace */

void Application::drawEngineEffects(const mat4& base, float turbineFraction, float timeSeconds,
                                    float nuit) {
    /* Lueurs moteur (turbine coupée = rien à dessiner) et flash de bouche
       (mode zombie, indépendant du régime turbine -- on tire aussi bien à
       plein régime). Sans l'un ni l'autre, rien à faire. */
    const bool engineGlows = turbineFraction > 0.01f;
    const bool muzzleFlash = m_combat.active() && m_combat.muzzleFlashActive();
    /* Roquettes en vol (mode zombie) : peuvent survivre plus longtemps que le
       flash de bouche, donc prises en compte à part dans la condition de
       dessin. Les explosions au sol, elles, sont désormais un modèle 3D animé
       dessiné dans la passe principale (voir ApplicationRender.cpp), plus des
       lueurs ici. */
    const std::vector<RocketSystem::RocketView> rockets =
        m_combat.active() ? m_combat.rockets() : std::vector<RocketSystem::RocketView>{};
    /* Explosions au sol : le corps de la boule de feu est le modèle 3D animé
       (ApplicationRender.cpp), mais on ajoute ICI un flash lumineux TRÈS BREF à
       l'impact (début de vie de l'explosion), pour un coup d'éclat immédiat,
       synchrone avec la mort du zombie, sans attendre que l'animation se
       développe. */
    const std::vector<RocketSystem::ExplosionView> blasts =
        m_combat.active() ? m_combat.explosions() : std::vector<RocketSystem::ExplosionView>{};
    if (!engineGlows && !muzzleFlash && rockets.empty() && blasts.empty() && nuit <= 0.0f &&
        m_projecteurOn <= 0.0f) {
        return;
    }

    /* Position d'une lueur exprimée en repère corps (X avant, Y haut, Z droite),
       comme COCKPIT_EYE, puis ramenée dans le monde par la pose 'base'. */
    const auto bodyToWorld = [&](const vec3& bodyPos) {
        return vec3(base * vec4(bodyPos, 1.0f));
    };
    const bool  gltf      = m_loadedHeli != nullptr && m_loadedHeli->gltf();
    const vec3& nozzlePos = gltf ? NOZZLE_POS_GLTF : NOZZLE_POS;
    const vec3& navLeft   = gltf ? NAV_LEFT_POS_GLTF : NAV_LEFT_POS;
    const vec3& navRight  = gltf ? NAV_RIGHT_POS_GLTF : NAV_RIGHT_POS;

    /* Une petite sphère lumineuse de couleur unie, mélangée par-dessus la scène.
       Rendu relatif à la caméra : on retranche m_renderOrigin de la position monde,
       en accord avec la vue relative posée plus bas. */
    const auto drawGlow = [&](const vec3& worldPos, float radius, const vec4& color) {
        if (color.a <= 0.01f) {
            return;
        }
        m_flatShader->setMat4("u_model", glm::translate(mat4(1.0f), worldPos - m_renderOrigin) *
                                             glm::scale(mat4(1.0f), vec3{radius}));
        m_flatShader->setVec4("u_color", color);
        m_glowSphere->draw();
    };

    /* Traînée lumineuse tendue entre deux points monde : un disque de lueur étiré le
       long du segment et tourné vers l'oeil, donc sans contour. */
    const auto drawStreak = [&](const vec3& a, const vec3& b, float radius, const vec4& color) {
        const vec3  milieu = 0.5f * (a + b);
        const vec3  cote   = glm::cross(b - a, m_camera.position() - milieu);
        const float n      = glm::length(cote);
        if (n < 1e-4f) {
            return; /* pile dans l'axe du regard : le halo de l'ogive suffit */
        }
        mat4 pose(1.0f);
        pose[0] = vec4{0.5f * (b - a), 0.0f};
        pose[2] = vec4{cote * (radius / n), 0.0f};
        pose[1] = vec4{glm::normalize(glm::cross(vec3(pose[2]), vec3(pose[0]))), 0.0f};
        pose[3] = vec4{milieu - m_renderOrigin, 1.0f};
        drawLueur(pose, vec3(color), color.a, false);
    };

    m_flatShader->use();
    m_flatShader->setMat4("u_view", m_camera.view() * glm::translate(mat4(1.0f), m_renderOrigin));
    m_flatShader->setMat4("u_proj", m_camera.projPaysage());

    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glDepthMask(GL_FALSE);  /* les lueurs ne masquent rien : elles s'ajoutent au rendu */

    /* --- Feux de position (nuit) --------------------------------------------- */
    /* Rouge bâbord, vert tribord, blanc en queue : allumés au crépuscule,
       comme l'éclairage public (nuit = nuitLampadaires), éteints le jour.
       Sur batterie : allumés même turbine coupée. */
    if (nuit > 0.0f) {
        const auto drawLight = [&](const vec3& bodyPos, const vec3& rgb, float rayon) {
            const vec3 w = bodyToWorld(bodyPos);
            drawGlow(w, rayon, vec4{rgb, 0.95f * nuit});
            drawHalo(w, NAV_HALO_RADIUS, rgb, 0.7f * nuit);
        };
        drawLight(navLeft, vec3{1.0f, 0.05f, 0.05f}, NAV_AVANT_RADIUS);   /* bâbord : rouge */
        drawLight(navRight, vec3{0.05f, 1.0f, 0.10f}, NAV_AVANT_RADIUS);  /* tribord : vert */
        /* drawLight(NAV_TAIL_POS, vec3{1.0f, 1.0f, 0.95f});  queue : blanc, voir NAV_TAIL_POS */
        drawLight(NAV_BOOM_POS, vec3{1.0f, 0.05f, 0.05f}, NAV_BOOM_RADIUS);   /* poutre : rouge */
    }

    if (engineGlows) {
        /* --- Strombo ----------------------------------------------------------- */
        /* Allumé au début de chaque période, avec un halo la nuit. */
        const float beaconPhase = std::fmod(timeSeconds, BEACON_PERIOD) / BEACON_PERIOD;
        if (beaconPhase < BEACON_ON) {
            const vec3 feu = bodyToWorld(BEACON_POS);
            drawGlow(feu, BEACON_RADIUS, vec4{1.0f, 0.08f, 0.08f, 0.95f});
            drawHalo(feu, BEACON_RADIUS * 4.0f, vec3{1.0f, 0.08f, 0.08f}, 0.7f * nuit);
        }

        /* --- Tuyère -------------------------------------------------------------- */
        /* Air chaud rejeté par la turbine : pas de flamme, mais une distorsion
           thermique, suggérée par un léger halo bleuté qui ondule doucement (deux
           sinus de fréquences différentes pour un scintillement non répétitif). */
        const float heat        = clamp(turbineFraction, 0.0f, 1.0f);
        const float shimmer     = 0.85f + 0.15f * std::sin(timeSeconds * 9.0f) * std::sin(timeSeconds * 5.3f);
        const vec3  nozzleWorld = bodyToWorld(nozzlePos);
        drawHalo(nozzleWorld, NOZZLE_RADIUS * 1.8f * shimmer, vec3{0.55f, 0.75f, 1.0f}, 0.14f * heat);
    }

    if (muzzleFlash) {
        /* --- Flash de bouche (mode zombie) --------------------------------------
         * Retour visuel du tir, indépendant du son (les fichiers audio du mode
         * zombie n'existent pas forcément, voir AudioEngineCombat.cpp) : sans lui,
         * un tir qui ne touche rien ne se voit ni ne s'entend, ce qui donne
         * l'impression que la gâchette ne fait rien. Posé au canon visible que
         * CombatMode place déjà devant l'appareil (au-delà de l'oeil du pilote,
         * COCKPIT_EYE.x ~3,6 m), origine commune avec les traceurs. */
        const vec3 flashPos = m_combat.muzzleVisualPos();
        drawHalo(flashPos, 0.90f, vec3{1.0f, 0.80f, 0.35f}, 0.8f);
        drawHalo(flashPos, 0.40f, vec3{1.0f, 0.97f, 0.80f}, 0.9f);
    }

    /* --- Roquettes en vol ------------------------------------------------------
     * La roquette file du canon vers le sol : ogive lumineuse en pointe et
     * traînée de feu étirée derrière elle (coeur clair doublé d'un halo orangé),
     * pour bien la voir voyager avant l'explosion. */
    for (const RocketSystem::RocketView& rk : rockets) {
        drawStreak(rk.tail, rk.head, 0.42f, vec4{1.0f, 0.55f, 0.20f, 0.9f});
        drawStreak(rk.tail, rk.head, 0.20f, vec4{1.0f, 0.90f, 0.55f, 1.0f});
        drawHalo(rk.head, 0.60f, vec3{1.0f, 0.90f, 0.65f}, 0.95f);
    }

    /* --- Flash d'impact des roquettes ------------------------------------------
     * Coup d'éclat lumineux très bref au tout début de chaque explosion (les
     * ~25 premiers % de sa vie), pour un impact franc et immédiat, synchrone
     * avec la mort du zombie -- le corps 3D de la boule de feu (passe principale)
     * prend le relais. Blanc-jaune qui enfle un peu et s'éteint vite. */
    for (const RocketSystem::ExplosionView& bl : blasts) {
        const float k = 1.0f - clamp(bl.progress / 0.25f, 0.0f, 1.0f);
        if (k <= 0.01f) {
            continue;
        }
        const vec3  c = bl.center + vec3{0.0f, 1.2f, 0.0f};
        const float r = 1.6f + 2.2f * (1.0f - k);  /* enfle en s'éteignant */
        drawHalo(c, r * 2.4f, vec3{1.0f, 0.80f, 0.45f}, 0.9f * k);
        drawHalo(c, r * 1.3f, vec3{1.0f, 0.97f, 0.85f}, k);
    }

    /* --- Faisceau du projecteur (vues extérieures) --------------------------
     * Cône très léger à bords fondus (voir faisceau.frag), plus la vitre et son
     * éblouissement. Caché en cockpit : on est dans le faisceau. */
    if (m_projecteurOn > 0.0f && m_viewMode != 1 && m_faisceauCone && m_faisceauShader) {
        drawLueurProjecteur();

        const vec3 x   = m_projecteurDir;
        const vec3 ref = std::abs(x.y) < 0.99f ? vec3{0.0f, 1.0f, 0.0f} : vec3{1.0f, 0.0f, 0.0f};
        const vec3 z   = glm::normalize(glm::cross(x, ref));
        mat4       rot(1.0f);
        rot[0] = vec4{x, 0.0f};
        rot[1] = vec4{glm::cross(z, x), 0.0f};
        rot[2] = vec4{z, 0.0f};
        m_faisceauShader->use();
        m_faisceauShader->setMat4("u_view", m_camera.view() * glm::translate(mat4(1.0f), m_renderOrigin));
        m_faisceauShader->setMat4("u_proj", m_camera.projPaysage());
        m_faisceauShader->setMat4("u_model", glm::translate(mat4(1.0f), m_projecteurPos) * rot);
        m_faisceauShader->setVec3("u_camPos", m_camera.position() - m_renderOrigin);
        m_faisceauShader->setVec3("u_couleur", vec3{1.0f, 0.97f, 0.85f});
        m_faisceauShader->setFloat("u_proche", 0.0f); /* réglé par le phare, même shader */
        m_faisceauShader->setFloat("u_intensite", m_projecteurOn);
        const GLboolean cull = glIsEnabled(GL_CULL_FACE);
        glDisable(GL_CULL_FACE);
        glBlendFunc(GL_SRC_ALPHA, GL_ONE);
        m_faisceauCone->draw();
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
        if (cull) {
            glEnable(GL_CULL_FACE);
        }
    }

    glDepthMask(GL_TRUE);
    glDisable(GL_BLEND);
}

} /* namespace artouste::app */

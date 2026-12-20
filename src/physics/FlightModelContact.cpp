/*
 * FlightModelContact.cpp
 * Garde-fous numériques et contact avec le sol, appliqués après l'intégration.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "physics/FlightModel.hpp"

#include "physics/constants.hpp"

#include <algorithm>
#include <array>
#include <cmath>

namespace artouste::physics {

namespace {

/* Borne une valeur en valeur absolue. */
[[nodiscard]] float clampAbs(float v, float limit) noexcept {
    return v > limit ? limit : (v < -limit ? -limit : v);
}

/* Garde-fous numériques : on limite vitesses et rotations pour que la
   simulation reste stable. */
void brider(RigidBody& body) noexcept {
    body.velocity.x = clampAbs(body.velocity.x, MAX_SPEED);
    body.velocity.y = clampAbs(body.velocity.y, MAX_SPEED);
    body.velocity.z = clampAbs(body.velocity.z, MAX_SPEED);
    body.angularVelocity.x = clampAbs(body.angularVelocity.x, MAX_OMEGA);
    body.angularVelocity.y = clampAbs(body.angularVelocity.y, MAX_OMEGA);
    body.angularVelocity.z = clampAbs(body.angularVelocity.z, MAX_OMEGA);
}

/* Points de contact, repère corps : les quatre bouts du plat des patins
   d'abord (gardesPatins les lit), puis les points durs de la cellule (nez,
   flancs et toit de la cabine, tête du rotor, rotor de queue) pour qu'un
   appareil couché repose sur son flanc au lieu de passer sous le sol. */
constexpr std::array<vec3, FlightModel::NB_POINTS_CONTACT> POINTS_CONTACT{{
    {PATIN_ARRIERE_X, 0.0f, PATIN_DEMI_VOIE},
    {PATIN_ARRIERE_X, 0.0f, -PATIN_DEMI_VOIE},
    {PATIN_AVANT_X, 0.0f, PATIN_DEMI_VOIE},
    {PATIN_AVANT_X, 0.0f, -PATIN_DEMI_VOIE},
    {CELLULE_NEZ_X, 0.9f, 0.0f},
    {CELLULE_CABINE_X, 1.2f, CELLULE_FLANC_Z},
    {CELLULE_CABINE_X, 1.2f, -CELLULE_FLANC_Z},
    {CELLULE_CABINE_X, 1.8f, 0.0f},
    {PIVOT_AVANT, CELLULE_MOYEU_Y, 0.0f},
    {CELLULE_QUEUE_X, 1.56f, 0.0f},
}};

} /* namespace */

void FlightModel::effortsPatins(vec3& force, vec3& torque) noexcept {
    const vec3 pivot{PIVOT_AVANT, PIVOT_HAUTEUR, 0.0f};
    const quat versCorps = glm::conjugate(m_body.orientation);
    for (std::size_t i = 0; i < POINTS_CONTACT.size(); ++i) {
        const vec3 bras = POINTS_CONTACT[i] - pivot;
        const vec3 p    = m_body.position + m_body.orientation * POINTS_CONTACT[i];
        const float sol = hauteurSol(p.x, p.z);
        if (sol <= p.y) {
            m_patinAccroche[i] = false;
            continue;
        }
        /* En vol réel, l'appui suit la normale du relief (différences finies) :
           au-delà de la pente que tient le frottement (atan PATIN_FROTTEMENT,
           vers 26 degrés) l'appareil posé glisse, et pris de travers il peut
           faire un tonneau. Mode assisté, démo et pose automatique gardent un
           appui vertical : ni glisse ni tonneau, ces modes ne doivent pas
           piéger le joueur. */
        constexpr float D = 0.5f;
        const vec3 n =
            m_realFlyPhysicsEnabled
                ? glm::normalize(vec3{hauteurSol(p.x - D, p.z) - hauteurSol(p.x + D, p.z), 2.0f * D,
                                      hauteurSol(p.x, p.z - D) - hauteurSol(p.x, p.z + D)})
                : vec3{0.0f, 1.0f, 0.0f};
        const float enfoncement = (sol - p.y) * n.y;

        /* Vitesse du bout : l'appareil tourne autour du pivot (voir update). */
        const vec3 v  = m_body.velocity + m_body.orientation * glm::cross(m_body.angularVelocity, bras);
        const float vn = glm::dot(v, n);
        const float appui =
            std::clamp(PATIN_RAIDEUR * enfoncement - PATIN_AMORTI * vn, 0.0f, PATIN_APPUI_MAX);

        /* Frottement dans le plan du relief : le bout s'accroche là où il a
           touché, comme un ressort, et ne glisse que si l'effort dépasse le
           frottement. Un simple frottement visqueux laisserait l'appareil
           ramper en pente. */
        if (!m_patinAccroche[i]) {
            m_ancrePatin[i]    = p;
            m_patinAccroche[i] = true;
        }
        const vec3 ecart = p - m_ancrePatin[i];
        vec3 lateral = -PATIN_RAIDEUR_SOL * (ecart - glm::dot(ecart, n) * n)
                       - PATIN_AMORTI_SOL * (v - vn * n);
        const float limite = PATIN_FROTTEMENT * appui;
        const float effort = glm::length(lateral);
        if (effort > limite) {
            lateral *= (effort > 0.0f) ? limite / effort : 0.0f;
            m_ancrePatin[i] = p + lateral / PATIN_RAIDEUR_SOL;
        }

        const vec3 f = appui * n + lateral;
        force += f;
        torque += glm::cross(bras, versCorps * f);
    }
}

std::array<float, 4> FlightModel::gardesPatins() const {
    std::array<float, 4> gardes{};
    for (std::size_t i = 0; i < gardes.size(); ++i) {
        const vec3 p = m_body.position + m_body.orientation * POINTS_CONTACT[i];
        gardes[i] = p.y - hauteurSol(p.x, p.z);
    }
    return gardes;
}

bool FlightModel::patinsPoses(float seuil) const {
    const std::array<float, 4> g = gardesPatins();
    /* Indices : 0 et 2 sont le patin droit (z > 0), 1 et 3 le gauche (voir POINTS_CONTACT). */
    return std::min(g[0], g[2]) <= seuil && std::min(g[1], g[3]) <= seuil;
}

void FlightModel::poserSurPatins(float dt) noexcept {
    brider(m_body);

    float garde = 1e9f;
    for (const vec3& bout : POINTS_CONTACT) {
        const vec3 p = m_body.position + m_body.orientation * bout;
        garde = std::min(garde, p.y - hauteurSol(p.x, p.z));
    }
    /* Même mesure du choc que le contact simple, au point le plus bas. */
    const float rapprochement =
        (dt > 0.0f) ? std::min((m_clearancePrev - garde) / dt, glm::length(m_body.velocity)) : 0.0f;
    const bool contact = garde <= 0.0f;
    if (contact && !m_inGroundContact) {
        m_groundImpactMs = std::max(m_groundImpactMs, std::max(0.0f, rapprochement));
    }
    /* Garde-fou : un crash à pleine vitesse ne doit pas traverser le sol. */
    if (garde < -PATIN_ENFONCEMENT_MAX) {
        m_body.position.y += -PATIN_ENFONCEMENT_MAX - garde;
        m_body.velocity.y = std::max(m_body.velocity.y, 0.0f);
    }
    m_inGroundContact = contact;
    m_clearancePrev   = garde;
}

void FlightModel::briderEtPoser(float dt) noexcept {
    brider(m_body);

    /* Vitesse de rapprochement du sol : de combien la garde au sol a baissé
       pendant ce pas. Au-dessus d'un terrain plat, c'est le taux de chute ; elle
       monte toute seule quand le relief se soulève sous l'appareil, donc rentrer
       dans un versant à plat reste un choc. On prenait avant la vitesse
       complète : frôler une plaine à 40 m/s coûtait le prix d'un crash.
       Plafonnée à la vitesse de l'appareil, sinon un saut de m_groundHeight
       (changement de carte) passerait pour un choc. */
    const float clearance   = m_body.position.y - m_groundHeight;
    const float rapprochement =
        (dt > 0.0f) ? std::min((m_clearancePrev - clearance) / dt, glm::length(m_body.velocity))
                    : 0.0f;

    /* Contact avec le sol : l'appareil ne descend pas sous le relief. */
    if (m_body.position.y < m_groundHeight) {
        /* Relevée avant d'annuler la vitesse verticale, sinon il n'en reste
           rien. Seul le pas qui entre en contact compte : un appareil posé se
           blesserait sinon à chaque pas. */
        if (!m_inGroundContact) {
            m_groundImpactMs = std::max(m_groundImpactMs, std::max(0.0f, rapprochement));
        }
        m_body.position.y = m_groundHeight;
        if (m_body.velocity.y < 0.0f) {
            m_body.velocity.y = 0.0f;
        }
    }
    m_inGroundContact = m_body.position.y <= m_groundHeight;
    m_clearancePrev   = m_body.position.y - m_groundHeight;

    /* Posé sur les patins : tant que la poussée ne dépasse pas le poids, l'appareil
     * reste collé au sol, sans glisser ni tourner. Dès que le collectif suffit à
     * le soulever, il décolle normalement. */
    if (m_body.position.y <= m_groundHeight && m_lastThrust <= MASS * G) {
        m_body.position.y      = m_groundHeight;
        m_body.velocity        = vec3{0.0f, 0.0f, 0.0f};
        m_body.angularVelocity = vec3{0.0f, 0.0f, 0.0f};
    }
}

} /* namespace artouste::physics */

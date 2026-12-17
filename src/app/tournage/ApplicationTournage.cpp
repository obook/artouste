/*
 * ApplicationTournage.cpp
 * Tournage de la vidéo : le jeu joue seul un plan du fichier de plans
 * (ARTOUSTE_TOURNAGE, ARTOUSTE_TOURNAGE_PLAN). Le pilote de la démo suit la
 * route, les événements datés changent vue, HUD et livrée, puis le jeu se
 * ferme à la fin du plan. Les touches sont ignorées, sauf Échap.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"

#include "render/LoadedHelicopter.hpp"
#include "render/Terrain.hpp"
#include "render/tuiles/Fenetre.hpp"

#include <GLFW/glfw3.h>

#include <cstdio>
#include <cstdlib>
#include <fstream>

namespace artouste::app {

namespace {

/* Au-delà, on tourne même si toutes les tuiles fines ne sont pas arrivées :
   un disque de tuiles absent ne doit pas bloquer le tournage. */
constexpr float ATTENTE_MAX_S = 15.0f;
/* En deçà, les fenêtres de tuiles n'ont pas encore recensé ce qu'elles
   attendent et se disent à tort complètes. */
constexpr float ATTENTE_MIN_S = 2.0f;

} /* namespace */

bool Application::chargerTournage() {
    const char* fichier = std::getenv("ARTOUSTE_TOURNAGE");
    if (fichier == nullptr || fichier[0] == '\0') {
        return true;
    }
    const char* numero = std::getenv("ARTOUSTE_TOURNAGE_PLAN");
    std::ifstream flux(fichier);
    if (!flux) {
        std::fprintf(stderr, "[tournage] fichier introuvable : %s\n", fichier);
        return false;
    }
    const tournage::Lecture lecture =
        tournage::lirePlan(flux, numero != nullptr ? std::atoi(numero) : 0);
    if (!lecture.plan) {
        std::fprintf(stderr, "[tournage] %s\n", lecture.erreur.c_str());
        return false;
    }
    m_tournage = lecture.plan;

    /* Les options de lancement font le reste : carte sans menu, point
       d'apparition (turbine au régime), heure de départ. */
    const tournage::Plan& p = *m_tournage;
    m_options.carte  = p.carte;
    m_options.heure  = p.heure;
    m_options.aHeure = true;
    if (!p.departPad) {
        m_options.lon       = p.lon;
        m_options.lat       = p.lat;
        m_options.aLonLat   = true;
        m_options.altitude  = p.hauteurSol;
        m_options.aAltitude = true;
        m_options.cap       = p.cap;
        m_options.aCap      = true;
    }
    std::printf("[tournage] plan %d, carte %s, %.0f s.\n", p.numero, p.carte.c_str(),
                static_cast<double>(p.duree));
    return true;
}

void Application::demarrerTournage() {
    const tournage::Plan& p = *m_tournage;
    if (p.turbineRegime) {
        m_flight.turbine().forceRunning();
    } else {
        m_flight.turbine().stopNow();
    }

    std::vector<DemoPilot::Waypoint> route;
    for (const tournage::PointRoute& r : p.route) {
        float x = 0.0f;
        float z = 0.0f;
        m_terrain->worldAt(r.lon, r.lat, x, z);
        route.push_back(DemoPilot::Waypoint{vec3{x, m_terrain->heightAt(x, z), z}, r.hauteurSol});
    }
    m_demo.start(m_parkPos, route, DemoPilot::Mission{!p.departPad, false});
    m_etatDemo.vueReprise = true; /* le plan impose la vue et le HUD, pas la démo */
    m_etatDemo.hudRepris  = true;
    m_etatDemo.graceS     = 0.0f;
    /* Temps réel : une reprise ressemble à la première prise, quelle que soit
       la configuration. */
    m_soleil.heureDepart  = timeOfDaySeconds(m_animTime);
    m_soleil.origine      = m_animTime;
    m_soleil.vitesse      = 1.0f;

    /* Réglages de t = 0 tout de suite, pour que les tuiles chargées pendant
       l'attente soient celles que la caméra du plan regarde. */
    while (m_tournageProchain < p.evenements.size() &&
           p.evenements[m_tournageProchain].t <= 0.0f) {
        appliquerAction(p.evenements[m_tournageProchain].action);
        ++m_tournageProchain;
    }
    m_paused = true; /* tout reste figé jusqu'à l'arrivée des tuiles */
}

bool Application::tuilesEnPlace() const {
    const render::tuiles::Fenetre* large  = m_terrain->detail();
    const render::tuiles::Fenetre* serree = m_terrain->detailFin();
    return (large == nullptr || large->stabilisee()) &&
           (serree == nullptr || serree->stabilisee());
}

void Application::avancerTournage(float frameDt) {
    const tournage::Plan& p = *m_tournage;
    if (!m_tournageEnCours) {
        m_tournageAttente += frameDt;
        if (m_tournageAttente < ATTENTE_MIN_S ||
            (!tuilesEnPlace() && m_tournageAttente < ATTENTE_MAX_S)) {
            return;
        }
        m_paused          = false;
        m_tournageEnCours = true;
        std::printf("[tournage] début de la prise après %.1f s d'attente.\n",
                    static_cast<double>(m_tournageAttente));
        return;
    }

    m_tournageT += frameDt;
    while (m_tournageProchain < p.evenements.size() &&
           p.evenements[m_tournageProchain].t <= m_tournageT) {
        appliquerAction(p.evenements[m_tournageProchain].action);
        ++m_tournageProchain;
    }
    if (m_tournageT >= p.duree) {
        glfwSetWindowShouldClose(m_window, GLFW_TRUE);
    }
}

void Application::appliquerAction(const tournage::Action& action) {
    using Type = tournage::Action::Type;
    switch (action.type) {
        case Type::Vue:
            m_vueTournage = action.vue;
            m_camera.cut(); /* coupe franche, sans glissé depuis la vue précédente */
            switch (action.vue.type) {
                case tournage::Vue::Type::Cockpit:   m_viewMode = 1; break;
                case tournage::Vue::Type::Orbite:    m_viewMode = 2; break;
                case tournage::Vue::Type::Solaire:   m_viewMode = 3; break;
                case tournage::Vue::Type::Sol:       m_viewMode = 4; break;
                case tournage::Vue::Type::Poursuite: m_viewMode = 0; break;
                case tournage::Vue::Type::Passage:   m_viewMode = 0; break; /* caméra posée ensuite */
            }
            break;
        case Type::Hud:
            m_hudMode = action.hud == tournage::Hud::Complet ? ui::HudMode::Overlay
                        : action.hud == tournage::Hud::Coins ? ui::HudMode::Corners
                                                             : ui::HudMode::Off;
            break;
        case Type::Livree:
            m_livery = action.livree;
            if (m_loadedHeli) {
                m_loadedHeli->setLivery(m_livery);
            }
            break;
        case Type::Champ:
            m_champTournage = action.valeur;
            break;
        case Type::Temps:
            /* On repart de l'heure courante, sinon changer la vitesse en cours de
               prise ferait sauter le soleil. */
            m_soleil.heureDepart = timeOfDaySeconds(m_animTime);
            m_soleil.origine     = m_animTime;
            m_soleil.vitesse     = action.valeur;
            break;
        case Type::Atterrissage:
            m_demo.stop();
            toggleAutoland();
            break;
        case Type::TurbineDemarrer:
            basculerTurbine();
            break;
    }
}

void Application::cameraTournage(const vec3& cible, float t) {
    using V = tournage::Vue::Type;
    if (m_vueTournage.type == V::Passage) {
        /* Caméra posée près de la route : elle suit l'appareil des yeux pendant
           qu'il approche, passe et s'éloigne. */
        float x = 0.0f;
        float z = 0.0f;
        m_terrain->worldAt(m_vueTournage.lon, m_vueTournage.lat, x, z);
        const vec3 oeil{x, m_terrain->heightAt(x, z) + m_vueTournage.hauteurSol, z};
        m_camera.setFovYDeg(60.0f);
        m_camera.setNear(0.5f);
        m_camera.setLookAt(oeil, cible, vec3{0.0f, 1.0f, 0.0f});
    } else if (m_vueTournage.type == V::Orbite) {
        m_camera.setFovYDeg(60.0f);
        m_camera.setNear(0.5f);
        m_camera.orbit(cible, m_vueTournage.rayon, m_vueTournage.hauteur,
                       t * glm::radians(m_vueTournage.degresParS));
    }
    if (m_champTournage > 0.0f) {
        m_camera.setFovYDeg(m_champTournage);
    }
}

} /* namespace artouste::app */

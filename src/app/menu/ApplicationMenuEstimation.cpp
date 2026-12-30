/*
 * ApplicationMenuEstimation.cpp
 * Mesure le temps d'une image de référence, pour conseiller un niveau de
 * qualité sur ce PC (bouton Estimer du panneau des réglages).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "app/ReglagesQualite.hpp"

#include <glad/glad.h>
#include <GLFW/glfw3.h>

#include <algorithm>
#include <chrono>
#include <cstdio>
#include <exception>
#include <vector>

namespace artouste::app {

namespace {

using Horloge = std::chrono::steady_clock;

/* Toujours la même vue, pour que deux PC se comparent. */
constexpr const char* CARTE_REFERENCE  = "ossau";
constexpr float       HAUTEUR_M        = 300.0f;
constexpr double      CHAUFFE_S        = 1.0; /* le GPU quitte son mode économe */
constexpr double      MESURE_S         = 3.0;
constexpr std::size_t IMAGES_MIN       = 8;
constexpr std::size_t IMAGES_MAX       = 90;

double secondesDepuis(Horloge::time_point debut) {
    return std::chrono::duration<double>(Horloge::now() - debut).count();
}

} /* namespace */

std::optional<double> Application::estimerTempsImage() {
    /* Tout ce que la mesure change est remis en place à la fin. */
    const Config         config   = m_config;
    const EtatMenu       menu     = m_menu;
    const EtatSoleil     soleil   = m_soleil;
    const render::Camera camera   = m_camera;
    const int            viewMode = m_viewMode;

    std::optional<double> resultat;
    renderLoadingScreen("Estimation de la qualité pour ce PC...");
    try {
        /* Niveau Normale, sans relief ni tuiles : elles dépendent de ce qui est
           installé. */
        ReglagesQualite reference = reglagesDe(Qualite::Normale);
        reference.tuiles          = 0;
        poserDans(m_config, reference);
        m_config.demo = false;
        m_menu        = EtatMenu{};
        m_menu.terrain = CARTE_REFERENCE;
        m_combat.stop();
        m_demo.stop();
        if (m_scenePrete) {
            appliquerReglagesQualite();
            loadTerrain(CARTE_REFERENCE);
        } else {
            initScene();
            m_audio.setPaused(true); /* on est encore au menu */
        }

        m_neige              = -1.0f;
        m_soleil.heureDepart = 12.0f * 3600.0f;
        m_soleil.vitesse     = 0.0f;
        m_viewMode           = 1;

        const vec3 position = m_startPos + vec3{0.0f, HAUTEUR_M, 0.0f};
        const mat4 base     = glm::translate(mat4(1.0f), position);
        const vec3 oeil     = vec3(base * vec4(cockpitEye(), 1.0f));
        m_camera.setFovYDeg(70.0f);
        m_camera.setNear(0.05f);
        m_camera.setLookAt(oeil, oeil + glm::normalize(vec3{1.0f, -0.22f, 0.0f}),
                           vec3{0.0f, 1.0f, 0.0f});

        /* Sans échange des tampons, l'écran ne bride pas la cadence. glFinish
           attend la fin réelle du dessin. */
        const auto image = [&] {
            const auto debut = Horloge::now();
            renderScene(base, 1.3f, 1.0f, 0.0f, 0.0f, 0.0f, 0.0f, 1.0f, 0.1f);
            glFinish();
            glfwPollEvents();
            return 1000.0 * secondesDepuis(debut);
        };
        const auto ouverte = [&] { return glfwWindowShouldClose(m_window) == GLFW_FALSE; };

        for (const auto debut = Horloge::now(); secondesDepuis(debut) < CHAUFFE_S && ouverte();) {
            (void)image();
        }
        std::vector<double> temps;
        const auto          debut = Horloge::now();
        while (ouverte() && temps.size() < IMAGES_MAX &&
               (temps.size() < IMAGES_MIN || secondesDepuis(debut) < MESURE_S)) {
            temps.push_back(image());
        }
        if (!temps.empty()) {
            std::sort(temps.begin(), temps.end());
            int msaa = 0;
            glGetIntegerv(GL_SAMPLES, &msaa);
            resultat = tempsEnMsaa4(temps[temps.size() / 2], msaa);
            std::printf("[estimation] %zu images : médiane %.1f ms, anticrénelage %d, "
                        "soit %.1f ms en 4x.\n",
                        temps.size(), temps[temps.size() / 2], msaa, *resultat);
        }
    } catch (const std::exception& e) {
        std::fprintf(stderr, "[estimation] impossible : %s\n", e.what());
    }

    m_config   = config;
    m_menu     = menu;
    m_soleil   = soleil;
    m_camera   = camera;
    m_viewMode = viewMode;
    appliquerReglagesQualite();
    m_cartesRemaniees = true; /* la carte chargée ici n'a pas les réglages du vol */
    return resultat;
}

} /* namespace artouste::app */

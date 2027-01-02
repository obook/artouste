/*
 * ApplicationCapture.cpp
 * Capture d'écran hors boucle interactive : déclenchée par la variable
 * d'environnement ARTOUSTE_SCREENSHOT, elle place l'appareil et la caméra selon
 * d'autres variables ARTOUSTE_SHOT_*, rend quelques images puis enregistre un PNG.
 * Pratique pour vérifier le rendu et les marquages sans piloter.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"

#include <glad/glad.h>
#include <GLFW/glfw3.h>

#include "app/ApplicationCaptureReglages.hpp"
#include "app/AppConstants.hpp"
#include "render/Camera.hpp"
#include "render/FilLaine.hpp"
#include "render/LoadedHelicopter.hpp"
#include "physics/constants.hpp"
#include "render/Terrain.hpp"
#include "ui/Hud.hpp"
#include "util/Math.hpp"

#define STB_IMAGE_WRITE_IMPLEMENTATION
#include <stb_image_write.h>

#include <algorithm>
#include <chrono>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <string>
#include <thread>
#include <vector>

namespace artouste::app {



void Application::captureScreenshot(const std::filesystem::path& path) {
    int fbw = 0;
    int fbh = 0;
    glfwGetFramebufferSize(m_window, &fbw, &fbh);
    if (fbw <= 0 || fbh <= 0) {
        std::fprintf(stderr, "[capture] taille de framebuffer invalide\n");
        return;
    }
    m_camera.setAspect(static_cast<float>(fbw) / static_cast<float>(fbh));

    /* Livrée de la capture : ARTOUSTE_SHOT_LIVERY=0 force la blanche, =2 l'armée de
       terre, =3 la Protection civile, toute autre valeur la Gendarmerie. Variable
       absente : on garde l'état par défaut (Gendarmerie). */
    if (m_loadedHeli) {
        if (const char* e = std::getenv("ARTOUSTE_SHOT_LIVERY")) {
            render::Livery liv = render::Livery::Gendarmerie;
            if (e[0] == '0') {
                liv = render::Livery::Blanche;
            } else if (e[0] == '2') {
                liv = render::Livery::ArmeeDeTerre;
            } else if (e[0] == '3') {
                liv = render::Livery::ProtectionCivile;
            }
            m_loadedHeli->setLivery(liv);
        }
    }

    /* Heure du soleil pour la capture : ARTOUSTE_SHOT_HOUR fixe l'heure du jour (0 à
       24) afin d'obtenir un lever, un plein jour ou un coucher de soleil reproductible
       (par exemple 17.7 pour un soleil bas sur la mer). On fige le temps (échelle 0)
       pour que le rendu reste à cette heure. */
    if (const char* e = std::getenv("ARTOUSTE_SHOT_HOUR")) {
        m_soleil.heureDepart = std::strtof(e, nullptr) * 3600.0f;
        m_soleil.vitesse   = 0.0f;
    }

    /*
     * Cadrage par défaut (vue trois quarts arrière). On peut le modifier via
     * des variables d'environnement pour observer plusieurs angles sans
     * recompiler.
     */
    const float angle   = shotFloat("ARTOUSTE_SHOT_ANGLE", 2.4f);
    const float radius  = shotFloat("ARTOUSTE_SHOT_RADIUS", 14.0f);
    const float height  = shotFloat("ARTOUSTE_SHOT_HEIGHT", 6.0f);
    const float targetY = shotFloat("ARTOUSTE_SHOT_TARGETY", 1.8f);
    /* Hauteur de vol au-dessus du sol pour la capture, en mètres. */
    const float agl = shotFloat("ARTOUSTE_SHOT_AGL", 140.0f);

    /* L'appareil est placé en vol au-dessus de la côte (sa position de départ),
       de sorte que la capture montre le relief réel et la mer sous lui.
       ARTOUSTE_SHOT_LON / ARTOUSTE_SHOT_LAT le placent ailleurs (terrain
       géoréférencé), toujours à agl mètres au-dessus du sol (0 = posé) :
       pratique pour cadrer un lieu précis (sommet, dune...). Avec
       ARTOUSTE_SHOT_PARK, on le pose plutôt à sa position de parking (mât centré
       sur le H), pour vérifier ce placement. */
    float shotX = m_startPos.x;
    float shotZ = m_startPos.z;
    const char* shotLon = std::getenv("ARTOUSTE_SHOT_LON");
    const char* shotLat = std::getenv("ARTOUSTE_SHOT_LAT");
    if (shotLon != nullptr && shotLat != nullptr && m_terrain->hasGeo()) {
        m_terrain->worldAt(std::strtof(shotLon, nullptr), std::strtof(shotLat, nullptr),
                           shotX, shotZ);
    }
    vec3 shotPos{shotX, m_terrain->heightAt(shotX, shotZ) + agl, shotZ};
    if (shotFlag("ARTOUSTE_SHOT_PARK")) {
        shotPos = m_parkPos;
    }
    /* Cap de l'appareil : ARTOUSTE_SHOT_HEADING (cap boussole en degrés, 0 = nord,
       90 = est). Par défaut 90, le nez vers l'est (+X monde) comme au départ, ce qui
       ne tourne rien. Permet une vue arrière orientée vers un paysage choisi. */
    const float headingDeg = shotFloat("ARTOUSTE_SHOT_HEADING", 90.0f);
    const mat4  rotation   = glm::rotate(mat4(1.0f), glm::radians(90.0f - headingDeg),
                                         vec3{0.0f, 1.0f, 0.0f});
    const mat4  base       = glm::translate(mat4(1.0f), shotPos) * rotation;

    /* ARTOUSTE_SHOT_DERAPAGE : degrés, positif vers la droite, pour voir le fil de laine
       à la vitesse ARTOUSTE_SHOT_IAS (km/h). */
    if (std::getenv("ARTOUSTE_SHOT_DERAPAGE") != nullptr) {
        const float derapage = glm::radians(shotFloat("ARTOUSTE_SHOT_DERAPAGE", 0.0f));
        const vec3  vitesse  = vec3{std::cos(derapage), 0.0f, std::sin(derapage)} *
                              (shotFloat("ARTOUSTE_SHOT_IAS", 170.0f) / 3.6f);
        m_flight.reset(shotPos, glm::quat_cast(mat3(rotation)), mat3(rotation) * vitesse);
        /* Déjà stabilisé : une capture n'a pas le temps du lissage. */
        m_fil = render::directionFil(vitesse, vec3{0.0f, -1.0f, 0.0f}, 1.0f);
    }

    /* ARTOUSTE_SHOT_CARBURANT : litres restants, pour voir la lampe de la jauge. */
    m_flight.drainFuel(m_flight.fuelLiters() -
                       shotFloat("ARTOUSTE_SHOT_CARBURANT", m_flight.fuelLiters()));

    if (shotFlag("ARTOUSTE_SHOT_COCKPIT")) {
        m_viewMode = 1;  /* vue cockpit : pilote allégé, jambes animées */
        /* Zoom sur la planche : ARTOUSTE_SHOT_FOV (degrés) et la visée
           ARTOUSTE_SHOT_VISEE_Y / _Z (pente et dérive pour 1 vers l'avant).
           ARTOUSTE_SHOT_VISEE_X négatif : regard par-dessus l'épaule. */
        m_camera.setFovYDeg(shotFloat("ARTOUSTE_SHOT_FOV", 70.0f));
        m_camera.setNear(0.05f);  /* petit : ne tranche pas la verrière toute proche */
        const vec3 eye   = vec3(base * vec4(cockpitEye(), 1.0f));
        const vec3 visee = {shotFloat("ARTOUSTE_SHOT_VISEE_X", 1.0f),
                            shotFloat("ARTOUSTE_SHOT_VISEE_Y", -0.22f),
                            shotFloat("ARTOUSTE_SHOT_VISEE_Z", 0.0f)};
        m_camera.setLookAt(eye, eye + glm::normalize(visee),
                           vec3{0.0f, 1.0f, 0.0f});
    } else if (shotFlag("ARTOUSTE_SHOT_SOL")) {
        m_viewMode = 4;  /* vue du sol : au pad, ou en avant de l'appareil */
        updateVueSol(shotPos + vec3{0.0f, targetY, 0.0f}, 0.0f, true);
    } else if (const char* solar = std::getenv("ARTOUSTE_SHOT_SOLAR")) {
        /* Vue d'orbite solaire (plan "golden hour") : on synthétise un soleil bas
           dont la hauteur vaut ARTOUSTE_SHOT_SOLAR (0,2 par défaut) et on cadre
           comme en jeu, pour vérifier que l'appareil reste dans le cadre. */
        m_viewMode = 3;
        m_camera.setFovYDeg(60.0f);
        m_camera.setNear(0.5f);
        float elev = std::strtof(solar, nullptr);
        if (elev <= 0.0f) {
            elev = 0.2f;
        }
        const vec3 sunDir = glm::normalize(vec3{0.35f, elev, 1.0f});
        m_camera.orbitSolar(shotPos + vec3{0.0f, targetY, 0.0f}, sunDir, radius, height);
    } else {
        /* Caméra placée en orbite autour de l'appareil : il faut donc le dessiner
           en entier. Le vol commence en cockpit, où le modèle est allégé (voir
           ApplicationRenderActors) ; sans ce retour à la vue extérieure, la
           capture cadrerait un appareil incomplet. */
        m_viewMode = 0;
        m_camera.setNear(0.5f);
        /* Décalages horizontaux du point visé (le repère corps est aligné sur le monde
           en capture) : pratique pour centrer la cabine, en avant de l'origine. */
        const float targetX = shotFloat("ARTOUSTE_SHOT_TARGETX", 0.0f);
        const float targetZ = shotFloat("ARTOUSTE_SHOT_TARGETZ", 0.0f);
        m_camera.orbit(shotPos + vec3{targetX, targetY, targetZ}, radius, height, angle);
    }

    /* ARTOUSTE_SHOT_PHARE : projecteur monté, et allumé si la nuit est tombée. */
    if (shotFlag("ARTOUSTE_SHOT_PHARE")) {
        m_projecteurVoulu = true;
    }

    const ui::HudData hud = hudDeCapture(shotPos);

    /* Commandes de capture (pour vérifier les animations pédales/jambes/manche). */
    const float shotRudder     = shotFloat("ARTOUSTE_SHOT_RUDDER", 0.0f);
    const float shotCyclicLong = shotFloat("ARTOUSTE_SHOT_CYCLIC_LONG", 0.0f);
    const float shotCyclicLat  = shotFloat("ARTOUSTE_SHOT_CYCLIC_LAT", 0.0f);
    const float shotCollective = shotFloat("ARTOUSTE_SHOT_COLLECTIVE", 0.0f);
    /* Mode du HUD pour la capture : coins par défaut, ou via ARTOUSTE_SHOT_HUDMODE. */
    ui::HudMode shotHud = m_hudMode;
    if (const char* e = std::getenv("ARTOUSTE_SHOT_HUDMODE")) {
        const std::string v = e;
        shotHud = (v == "overlay") ? ui::HudMode::Overlay
                  : (v == "lieux") ? ui::HudMode::Lieux
                  : (v == "off")   ? ui::HudMode::Off
                                   : ui::HudMode::Corners;
    }
    /* Angle du rotor (rad) : figé par défaut pour une capture reproductible, réglable
       par ARTOUSTE_SHOT_ROTORANGLE (utile pour enchaîner des captures avec des pales
       à des angles différents, par exemple pour composer une séquence animée). */
    const float shotRotorAngle = shotFloat("ARTOUSTE_SHOT_ROTORANGLE", 1.3f);
    /* Régime rotor (0 pales nettes à l'arrêt, 1 disque flou) : 1 par défaut, la
       turbine est au régime pour la capture. */
    const float shotRotorFraction = shotFloat("ARTOUSTE_SHOT_ROTORFRACTION", 1.0f);
    attendreTuilesDeDetail();

    /* Souffle rotor : le nuage de poussière se construit au fil de la boucle de
       vol, qu'une capture ne fait pas tourner. On l'amorce donc ici sur deux
       secondes simulées, sans quoi une capture au ras du sol montrerait un
       appareil parfaitement propre. Au-dessus du plafond, cette boucle ne coûte
       rien : rien ne se lève. */
    for (int i = 0; i < 120; ++i) {
        updateSouffle(base, 1.0f, shotCollective, 1.0f / 60.0f);
    }

    for (int i = 0; i < 3; ++i) {
        /* Turbine au régime pour la capture : strombo et tuyère visibles (le temps
           0,1 s tombe dans la phase allumée du flash). */
        renderScene(base, shotRotorAngle, shotRotorFraction, shotRudder, shotCyclicLong, shotCyclicLat,
                    shotCollective, 1.0f, 0.1f);
        m_hud.updateScale(fbw, fbh);  /* échelle et police, avant le NewFrame ImGui */
        m_hud.render(hud, shotHud, false);
    }

    /* ARTOUSTE_DEBUG_COUT=n : n images de plus, chronométrées une à une, glFinish
       entre chaque pour mesurer le GPU et non la file d'attente. La médiane est
       publiée, la moyenne serait tirée par la première image encore froide. À
       retirer. */
    if (const char* e = std::getenv("ARTOUSTE_DEBUG_COUT")) {
        const int           images = std::max(5, std::atoi(e));
        std::vector<double> temps;
        temps.reserve(static_cast<std::size_t>(images));
        for (int i = 0; i < images; ++i) {
            const auto debut = std::chrono::steady_clock::now();
            renderScene(base, shotRotorAngle, shotRotorFraction, shotRudder, shotCyclicLong, shotCyclicLat,
                        shotCollective, 1.0f, 0.1f);
            m_hud.updateScale(fbw, fbh);
            m_hud.render(hud, shotHud, false);
            glFinish();
            temps.push_back(std::chrono::duration<double, std::milli>(
                                std::chrono::steady_clock::now() - debut)
                                .count());
        }
        std::sort(temps.begin(), temps.end());
        std::printf("[coût] %d images : médiane %.2f ms, min %.2f, max %.2f\n", images,
                    temps[temps.size() / 2], temps.front(), temps.back());
    }
    glFinish();

    const std::size_t count =
        static_cast<std::size_t>(fbw) * static_cast<std::size_t>(fbh) * 3u;
    std::vector<unsigned char> pixels(count);
    glPixelStorei(GL_PACK_ALIGNMENT, 1);
    glReadBuffer(GL_BACK);
    glReadPixels(0, 0, fbw, fbh, GL_RGB, GL_UNSIGNED_BYTE, pixels.data());

    stbi_flip_vertically_on_write(1);
    if (stbi_write_png(path.string().c_str(), fbw, fbh, 3, pixels.data(), fbw * 3) != 0) {
        std::printf("[capture] écrit %s (%dx%d)\n", path.string().c_str(), fbw, fbh);
    } else {
        std::fprintf(stderr, "[capture] échec d'écriture %s\n", path.string().c_str());
    }
}

}  /* namespace artouste::app */

/*
 * pilote_tournage_tests.cpp
 * Pilote de la démo en tournage : départ en vol (sans décollage) et
 * poursuite du vol après le dernier point, sans retour au pad.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include <catch2/catch_test_macros.hpp>

#include "app/DemoPilot.hpp"
#include "app/DemoPilotDetail.hpp"
#include "pas_simulation.hpp"
#include "physics/FlightModel.hpp"

#include <algorithm>
#include <cmath>
#include <vector>

using artouste::vec3;
using artouste::app::DemoPilot;
using artouste::physics::FlightModel;
using essais::SIM_DT;

namespace {

struct Vol {
    float hauteurMin     = 1.0e6f;  /* plus petite hauteur avant le point */
    float tempsAuPoint   = -1.0f;   /* instant où le point est atteint, < 0 sinon */
    float hauteurApres   = 0.0f;    /* hauteur 30 s après le point */
    float vitesseApres   = 0.0f;    /* vitesse horizontale 30 s après le point */
    float sensApres      = 0.0f;    /* vitesse projetée sur le sens du dernier tronçon */
};

/* Départ en stationnaire à 300 m au-dessus d'un sol plat, cap au nord, un
   seul point 2 000 m au nord à 300 m. */
Vol voler(float dureeMax) {
    FlightModel model;
    model.reset(vec3{0.0f, 300.0f, 0.0f}, 0.0f);
    model.turbine().forceRunning();
    model.setRealFlyPhysicsEnabled(false);

    const vec3 point{0.0f, 0.0f, -2000.0f};
    DemoPilot pilote;
    pilote.start(vec3{0.0f, 0.0f, 5000.0f}, {DemoPilot::Waypoint{point, 300.0f}},
                 DemoPilot::Mission{true, false});

    Vol   vol;
    float t = 0.0f;
    float tImage = 0.0f;
    DemoPilot::Output sortie;
    while (t < dureeMax) {
        const vec3& pos = model.body().position;
        const vec3& vel = model.body().velocity;
        if (tImage <= 0.0f) { /* le pilote tourne à la cadence des images, 60 Hz */
            const vec3  fwd = model.body().orientation * vec3{1.0f, 0.0f, 0.0f};
            sortie = pilote.update(1.0f / 60.0f, pos, vel, std::atan2(-fwd.z, fwd.x), 0.0f,
                                   model.turbine().rotorFraction(), 0.5f);
            tImage += 1.0f / 60.0f;
        }
        tImage -= SIM_DT;
        model.update(sortie.controls, SIM_DT);
        t += SIM_DT;

        const float dist = std::hypot(point.x - pos.x, point.z - pos.z);
        if (vol.tempsAuPoint < 0.0f) {
            vol.hauteurMin = std::min(vol.hauteurMin, pos.y);
            if (dist < artouste::app::demo_detail::RAYON_POINT) {
                vol.tempsAuPoint = t;
            }
        } else if (t >= vol.tempsAuPoint + 30.0f) {
            vol.hauteurApres = pos.y;
            vol.vitesseApres = std::hypot(vel.x, vel.z);
            vol.sensApres    = -vel.z; /* le tronçon va vers le nord (z décroissant) */
            break;
        }
    }
    return vol;
}

} /* namespace */

TEST_CASE("Départ en vol : le premier point est atteint sans plonger", "[tournage]") {
    const Vol vol = voler(200.0f);
    REQUIRE(vol.tempsAuPoint > 0.0f);
    CHECK(vol.tempsAuPoint < 120.0f);
    CHECK(vol.hauteurMin > 270.0f);
}

TEST_CASE("Sans retour au pad : après le dernier point, l'appareil continue", "[tournage]") {
    const Vol vol = voler(200.0f);
    REQUIRE(vol.tempsAuPoint > 0.0f);
    CHECK(vol.hauteurApres > 250.0f);
    CHECK(vol.hauteurApres < 350.0f);
    CHECK(vol.vitesseApres > 30.0f);
    CHECK(vol.sensApres > 0.0f);
}

TEST_CASE("Mission par défaut : collectif au repos tant que le rotor n'est pas lancé",
          "[tournage]") {
    DemoPilot pilote;
    pilote.start(vec3{0.0f}, {});
    const DemoPilot::Output sortie =
        pilote.update(1.0f / 60.0f, vec3{0.0f}, vec3{0.0f}, 0.0f, 0.0f, 0.2f, 0.5f);
    CHECK(sortie.controls.collective == 0.0f);
}

TEST_CASE("Décollage de la démo : stationnaire bas, puis nez légèrement bas en montant",
          "[tournage]") {
    /* Un pilote ne monte pas à la verticale jusqu'à dix mètres : il décolle, se
       stabilise près du sol, puis pique légèrement pour prendre de la vitesse en
       montant. */
    FlightModel model;
    model.reset(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    model.turbine().forceRunning();
    model.setRealFlyPhysicsEnabled(false);
    DemoPilot pilote;
    pilote.start(vec3{0.0f, 0.0f, 0.0f},
                 {DemoPilot::Waypoint{vec3{0.0f, 0.0f, -3000.0f}, 150.0f}});

    float vitesseA8m  = -1.0f; /* vitesse horizontale au passage de 8 m */
    float piqueMaxDeg = 0.0f;  /* plus forte assiette à piquer, 30 premières s */
    float t = 0.0f, tImage = 0.0f;
    DemoPilot::Output sortie;
    while (t < 60.0f) {
        const vec3& pos = model.body().position;
        const vec3& vel = model.body().velocity;
        const vec3  fwd = model.body().orientation * vec3{1.0f, 0.0f, 0.0f};
        if (tImage <= 0.0f) {
            sortie = pilote.update(1.0f / 60.0f, pos, vel, std::atan2(-fwd.z, fwd.x), 0.0f,
                                   model.turbine().rotorFraction(), 0.5f);
            tImage += 1.0f / 60.0f;
        }
        tImage -= SIM_DT;
        model.update(sortie.controls, SIM_DT);
        t += SIM_DT;
        if (vitesseA8m < 0.0f && pos.y >= 8.0f) {
            vitesseA8m = std::hypot(vel.x, vel.z);
        }
        if (t < 30.0f) {
            piqueMaxDeg = std::max(piqueMaxDeg, -std::asin(fwd.y) * 57.2958f);
        }
    }
    REQUIRE(vitesseA8m >= 0.0f);
    CHECK(vitesseA8m > 3.0f);  /* il avance déjà en montant */
    CHECK(piqueMaxDeg > 3.0f); /* nez bas, visible */
    CHECK(piqueMaxDeg < 15.0f); /* mais légèrement */
}

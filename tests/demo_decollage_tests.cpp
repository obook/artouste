/*
 * demo_decollage_tests.cpp
 * Décollage du pilote de la démo : court stationnaire, puis nez légèrement
 * bas en montant, au lieu d'une longue montée verticale.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include <catch2/catch_test_macros.hpp>

#include "app/DemoPilot.hpp"
#include "pas_simulation.hpp"
#include "physics/FlightModel.hpp"

#include <algorithm>
#include <cmath>

using artouste::vec3;
using artouste::app::DemoPilot;
using artouste::physics::FlightModel;
using essais::SIM_DT;

TEST_CASE("Décollage de la démo : stationnaire bas, puis nez légèrement bas en montant",
          "[demo]") {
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

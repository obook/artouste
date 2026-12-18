/*
 * flight_model_pivot_tests.cpp
 * Point autour duquel l'appareil tourne : sous le mât, et non à l'origine du
 * modèle (aux patins, en arrière du mât). Sans cela la cabine décrit un grand
 * arc à chaque coup de palonnier ou de cyclique.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "flight_model/aide_vol.hpp"
#include "physics/constants.hpp"

#include <catch2/catch_test_macros.hpp>

#include <cmath>

using artouste::vec3;
using artouste::physics::Controls;
using artouste::physics::FlightModel;
using essais_vol::advance;

namespace {

vec3 pivotMonde(const FlightModel& m) {
    const vec3 local{artouste::physics::PIVOT_AVANT, artouste::physics::PIVOT_HAUTEUR, 0.0f};
    return m.body().position + m.body().orientation * local;
}

} /* namespace */

TEST_CASE("En stationnaire, le palonnier fait tourner l'appareil autour du mât",
          "[vol][pivot]") {
    FlightModel model;
    model.reset(vec3{0.0f, 50.0f, 0.0f}, 0.0f);
    model.turbine().forceRunning();
    model.setRealFlyPhysicsEnabled(false);

    Controls c;
    c.collective = artouste::physics::COLL_HOVER;
    c.pedals     = 1.0f;
    const vec3 pivotAvant  = pivotMonde(model);
    const vec3 origineAvant = model.body().position;
    advance(model, c, 1.5f);

    const vec3 fwd = model.body().orientation * vec3{1.0f, 0.0f, 0.0f};
    const float lacetDeg = std::fabs(std::atan2(fwd.z, fwd.x)) * 57.2958f;
    const vec3 dPivot   = pivotMonde(model) - pivotAvant;
    const vec3 dOrigine = model.body().position - origineAvant;
    REQUIRE(lacetDeg > 20.0f);
    CHECK(std::hypot(dPivot.x, dPivot.z) < 0.3f);    /* le mât reste en place */
    CHECK(std::hypot(dOrigine.x, dOrigine.z) > 0.5f); /* c'est la queue qui balaie */
}

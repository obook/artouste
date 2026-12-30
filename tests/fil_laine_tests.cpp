/*
 * fil_laine_tests.cpp
 * Tests du fil de laine : il pend, se couche vers l'arrière et montre le dérapage.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/FilLaine.hpp"

#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

using namespace artouste;
using Catch::Approx;

namespace {
const vec3 BAS{0.0f, -1.0f, 0.0f};
}

TEST_CASE("À l'arrêt ou en stationnaire, le fil pend", "[fil]") {
    CHECK(render::directionFil(vec3{0.0f}, BAS, 0.0f).y == Approx(-1.0f));
    CHECK(render::directionFil(vec3{0.0f}, BAS, 1.0f).y == Approx(-1.0f));
}

TEST_CASE("En croisière, le fil se couche vers l'arrière, dans l'axe", "[fil]") {
    const vec3 d = render::directionFil(vec3{45.0f, 0.0f, 0.0f}, BAS, 1.0f);
    CHECK(d.x < -0.85f);
    CHECK(d.z == Approx(0.0f));
}

TEST_CASE("Dérapage : le fil part du côté opposé au vent, autant à gauche qu'à droite", "[fil]") {
    const vec3 droite = render::directionFil(vec3{45.0f, 0.0f, 8.0f}, BAS, 1.0f);
    const vec3 gauche = render::directionFil(vec3{45.0f, 0.0f, -8.0f}, BAS, 1.0f);
    CHECK(droite.z < -0.1f);
    CHECK(gauche.z == Approx(-droite.z));
}

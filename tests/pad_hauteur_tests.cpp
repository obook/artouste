/*
 * pad_hauteur_tests.cpp
 * Un pad posé sur un monument porte l'appareil arrivé par le dessus, et laisse
 * passer celui qui vole dessous. Un pad au sol porte toujours : c'est ce qui
 * évite à l'appareil de s'enfoncer dans une pente.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/terrain/PointsCarte.hpp"

#include <catch2/catch_test_macros.hpp>

#include <limits>

using artouste::render::padPorte;

namespace {
constexpr float TOIT = 177.4f; /* pad de la Grande Arche */
}

TEST_CASE("Un pad en hauteur porte l'appareil qui vient du dessus", "[pads]") {
    CHECK(padPorte(true, TOIT, TOIT + 50.0f));
    CHECK(padPorte(true, TOIT, TOIT));
    CHECK(padPorte(true, TOIT, TOIT - 1.0f)); /* patins enfoncés au contact */
}

TEST_CASE("Un pad en hauteur laisse passer dessous", "[pads]") {
    CHECK_FALSE(padPorte(true, TOIT, TOIT - 20.0f));
    CHECK_FALSE(padPorte(true, TOIT, 70.0f));
}

TEST_CASE("Un pad au sol porte à toute hauteur", "[pads]") {
    CHECK(padPorte(false, TOIT, 0.0f));
    CHECK(padPorte(false, TOIT, std::numeric_limits<float>::infinity()));
}

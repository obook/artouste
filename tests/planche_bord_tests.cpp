/*
 * planche_bord_tests.cpp
 * Tests des échelles des cadrans dessinés de la planche 3dexport : une valeur
 * devient un angle depuis midi, sens horaire vu du pilote.
 *
 * Auteur : O. Booklage
 * Date : novembre 2026
 * Licence : GPL v2
 */

#include "render/PlancheBord.hpp"

#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

using namespace artouste::render;
using Catch::Approx;

TEST_CASE("Une valeur hors échelle reste en butée", "[planche]") {
    CHECK(angleSur(ECHELLE_VOLTS, -5.0f) == Approx(-60.0f));
    CHECK(angleSur(ECHELLE_VOLTS, 99.0f) == Approx(60.0f));
}

TEST_CASE("Unité triple : la pression d'huile tourne dans l'autre sens", "[planche]") {
    CHECK(angleSur(GRAD_HUILE_BAR_SE3130, 0.0f) == Approx(100.0f));
    CHECK(angleSur(GRAD_HUILE_BAR_SE3130, 6.0f) == Approx(15.0f));
    CHECK(angleSur(ECHELLE_HUILE_C, 0.0f) == Approx(-100.0f));
    CHECK(angleSur(ECHELLE_TUYERE, 400.0f) == Approx(0.0f));
}

TEST_CASE("Vario en m/s, descente symétrique de la montée", "[planche]") {
    CHECK(angleVario(0.0f) == Approx(-90.0f));
    CHECK(angleVario(5.0f) == Approx(-8.0f));
    CHECK(angleVario(-5.0f) == Approx(-172.0f));   /* même écart, sous 9 h */
    CHECK(angleVario(50.0f) == Approx(85.0f));     /* butée à 12 */
    CHECK(angleVario(-50.0f) == Approx(-265.0f));
}

TEST_CASE("Altimètre métrique : zéro en bas, 500 m en haut", "[planche]") {
    CHECK(angleAltimetre(0.0f, 1000.0f) == Approx(180.0f));
    CHECK(angleAltimetre(500.0f, 1000.0f) == Approx(360.0f));
    CHECK(angleAltimetre(2500.0f, 10000.0f) == Approx(270.0f));
}

TEST_CASE("Bille-aiguille et thermomètre : virage au taux standard, air à mi-échelle", "[planche]") {
    /* Virage au taux standard (3 deg/s, demi-tour en une minute) : repère à 25 deg. */
    CHECK(angleSur(ECHELLE_VIRAGE, 3.0f) == Approx(25.0f));
    CHECK(angleSur(ECHELLE_VIRAGE, -3.0f) == Approx(-25.0f));
    CHECK(angleSur(ECHELLE_AIR, 10.0f) == Approx(0.0f));
}

TEST_CASE("Thermomètre extérieur : atmosphère type", "[planche]") {
    CHECK(temperatureAir(0.0f) == Approx(15.0f));
    CHECK(temperatureAir(2000.0f) == Approx(2.0f));
}

TEST_CASE("Carburant en litres, plein à 580", "[planche]") {
    CHECK(angleSur(GRAD_CARBURANT_SE3130, 300.0f) == Approx(13.0f));
    CHECK(angleSur(GRAD_CARBURANT_SE3130, 580.0f) == Approx(48.0f));
}

TEST_CASE("Graduation en table : interpolée entre ses points, en butée hors d'elle", "[planche]") {
    /* Tachymètre du manuel (figure 1-1) : 10 000 à 9 h, 20 000 à midi, 30 000 à 3 h. */
    CHECK(angleSur(GRAD_TURBINE_SE3130, 20000.0f) == Approx(0.0f));
    CHECK(angleSur(GRAD_TURBINE_SE3130, 30000.0f) == Approx(90.0f));
    CHECK(angleSur(GRAD_TURBINE_SE3130, 15000.0f) == Approx(-45.0f));
    CHECK(angleSur(GRAD_TURBINE_SE3130, -1.0f) == Approx(-160.0f));
    CHECK(angleSur(GRAD_TURBINE_SE3130, 99000.0f) == Approx(160.0f));
    CHECK(angleSur(GRAD_ROTOR_SE3130, 350.0f) == Approx(109.0f));
}

TEST_CASE("Pas sous 6 deg en butée, anémomètre en km/h, huile dans le vert", "[planche]") {
    CHECK(angleSur(GRAD_PAS_SE3130, 2.0f) == Approx(-70.0f));
    CHECK(angleSur(GRAD_PAS_SE3130, 20.0f) == Approx(65.0f));
    CHECK(angleSur(GRAD_ANEMOMETRE_SE3130, 0.0f) == Approx(-180.0f));
    CHECK(angleSur(GRAD_ANEMOMETRE_SE3130, 150.0f) == Approx(3.0f));
    /* Pression d'huile en hpz : 3 hpz en vol, dans le vert (0,8 à 4). */
    const float vert0 = angleSur(GRAD_HUILE_BAR_SE3130, 0.8f);
    const float vert1 = angleSur(GRAD_HUILE_BAR_SE3130, 4.0f);
    const float vol   = angleSur(GRAD_HUILE_BAR_SE3130, 3.0f);
    CHECK(vol < vert0);
    CHECK(vol > vert1);
}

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
    CHECK(angleSur(ECHELLE_TURBINE, -500.0f) == Approx(-135.0f));
    CHECK(angleSur(ECHELLE_TURBINE, 99000.0f) == Approx(135.0f));
}

TEST_CASE("Tachymètre double : régimes nominaux", "[planche]") {
    /* 34 000 tr/min turbine : 85 % de l'échelle de 270 deg. */
    CHECK(angleSur(ECHELLE_TURBINE, 34000.0f) == Approx(94.5f));
    /* 360 tr/min rotor sur 0-420. */
    CHECK(angleSur(ECHELLE_ROTOR, 360.0f) == Approx(-135.0f + 270.0f * 360.0f / 420.0f));
}

TEST_CASE("Unité triple : la pression d'huile tourne dans l'autre sens", "[planche]") {
    CHECK(angleSur(ECHELLE_HUILE_BAR, 0.0f) == Approx(100.0f));
    CHECK(angleSur(ECHELLE_HUILE_BAR, 0.8f) == Approx(15.0f));
    CHECK(angleSur(ECHELLE_HUILE_C, 0.0f) == Approx(-100.0f));
    CHECK(angleSur(ECHELLE_TUYERE, 400.0f) == Approx(0.0f));
}

TEST_CASE("Pas, carburant et volts : midi au milieu de l'échelle", "[planche]") {
    CHECK(angleSur(ECHELLE_PAS, 10.0f) == Approx(0.0f));
    CHECK(angleSur(ECHELLE_CARBURANT, 75.0f) == Approx(0.0f));
    CHECK(angleSur(ECHELLE_VOLTS, 15.0f) == Approx(0.0f));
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

TEST_CASE("Carburant : les litres du simulateur en gallons US", "[planche]") {
    CHECK(gallonsUs(378.5f) == Approx(100.0f));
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

TEST_CASE("Modèle libre : pas sous 6 deg et anémomètre au repos en butée", "[planche]") {
    CHECK(angleSur(GRAD_PAS_SE3130, 2.0f) == Approx(-70.0f));
    CHECK(angleSur(GRAD_PAS_SE3130, 20.0f) == Approx(65.0f));
    CHECK(angleSur(GRAD_ANEMOMETRE_SE3130, 0.0f) == Approx(-172.0f));
    CHECK(angleSur(GRAD_ANEMOMETRE_SE3130, 80.0f) == Approx(5.0f));
    /* Pression d'huile en hpz : 3 hpz en vol, dans le vert (0,8 à 4). */
    const float vert0 = angleSur(GRAD_HUILE_BAR_SE3130, 0.8f);
    const float vert1 = angleSur(GRAD_HUILE_BAR_SE3130, 4.0f);
    const float vol   = angleSur(GRAD_HUILE_BAR_SE3130, 3.0f);
    CHECK(vol < vert0);
    CHECK(vol > vert1);
}

TEST_CASE("Une échelle linéaire en table donne les mêmes angles", "[planche]") {
    const Graduation g = lineaire(ECHELLE_TURBINE);
    for (float v = -1000.0f; v <= 41000.0f; v += 1250.0f) {
        CHECK(angleSur(g, v) == angleSur(ECHELLE_TURBINE, v));
    }
    const Graduation h = lineaire(ECHELLE_HUILE_BAR);
    CHECK(angleSur(h, 0.4f) == angleSur(ECHELLE_HUILE_BAR, 0.4f));
}

TEST_CASE("Poste 3dexport : l'aiguille d'huile garde la place de l'ancienne pression",
          "[planche]") {
    /* Avant : 0,65 bar en vol sur l'échelle 0-0,8. Maintenant HUILE_BAR_VOL
       sur la table étirée du 3dexport : même angle à tout régime. */
    for (float s = 0.0f; s <= 1.0f; s += 0.05f) {
        CHECK(angleSur(GRAD_HUILE_BAR_3DEXPORT, HUILE_BAR_VOL * s) ==
              Approx(angleSur(ECHELLE_HUILE_BAR, 0.65f * s)));
    }
}

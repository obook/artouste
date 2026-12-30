/*
 * charge_rotor_tests.cpp
 * Signes de la masse portée par le rotor : conicité des pales et claquement
 * des pales selon la charge.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

#include "audio/ClaquementPales.hpp"
#include "render/ChargeRotor.hpp"

using Catch::Approx;
using artouste::audio::gainClaquementPales;
using artouste::render::conicitePalesDeg;
using artouste::render::flechePale;

TEST_CASE("Pales : affaissées à l'arrêt, relevées en cône sous la charge", "[charge]") {
    CHECK(conicitePalesDeg(0.0f, 0.0f) == Approx(-1.2f));      /* au repos, elles pendent */
    CHECK(conicitePalesDeg(0.0f, 1.0f) < 0.6f);                /* au régime, collectif en bas */
    CHECK(conicitePalesDeg(1.0f, 1.0f) == Approx(2.0f).margin(0.2f)); /* stationnaire */
    CHECK(conicitePalesDeg(1.6f, 1.0f) > conicitePalesDeg(1.0f, 1.0f));
    CHECK(conicitePalesDeg(5.0f, 1.0f) <= 3.5f);               /* plafonnée */
    CHECK(conicitePalesDeg(1.0f, 0.5f) < conicitePalesDeg(1.0f, 1.0f) + 0.01f);
    CHECK(flechePale(0.0f) == Approx(0.35f)); /* courbées au repos */
    CHECK(flechePale(0.3f) < flechePale(0.0f));
    CHECK(flechePale(1.0f) == Approx(0.0f));  /* droites en vol */
}

TEST_CASE("Claquement des pales : plus fort quand le rotor porte", "[charge]") {
    CHECK(gainClaquementPales(0.0f) == Approx(0.55f));
    CHECK(gainClaquementPales(1.0f) == Approx(1.0f)); /* stationnaire : volume d'avant */
    CHECK(gainClaquementPales(1.6f) > gainClaquementPales(1.0f));
    CHECK(gainClaquementPales(5.0f) == Approx(gainClaquementPales(1.6f)));
}

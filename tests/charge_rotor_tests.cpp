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
using artouste::render::inclinaisonDisqueDeg;
using artouste::render::pasPaleDeg;
using artouste::render::pasQueueDeg;

TEST_CASE("Pales : affaissées à l'arrêt, relevées en cône sous la charge", "[charge]") {
    CHECK(conicitePalesDeg(0.0f, 0.0f) == Approx(-1.2f));      /* au repos, elles pendent */
    CHECK(conicitePalesDeg(0.0f, 1.0f) < 0.6f);                /* au régime, collectif en bas */
    CHECK(conicitePalesDeg(1.0f, 1.0f) == Approx(2.0f).margin(0.2f)); /* stationnaire */
    CHECK(conicitePalesDeg(1.6f, 1.0f) > conicitePalesDeg(1.0f, 1.0f));
    CHECK(conicitePalesDeg(5.0f, 1.0f) <= 3.5f);               /* plafonnée */
    CHECK(conicitePalesDeg(1.0f, 0.5f) < conicitePalesDeg(1.0f, 1.0f) + 0.01f);
    CHECK(flechePale(0.0f) == Approx(0.23f)); /* courbées au repos */
    CHECK(flechePale(0.3f) < flechePale(0.0f));
    CHECK(flechePale(1.0f) == Approx(0.0f));  /* droites en vol */
}

TEST_CASE("Pales : le pas suit le collectif et le cyclique, même à l'arrêt", "[charge]") {
    constexpr float NEZ = 0.0f, GAUCHE = 1.5707963f, QUEUE = 2.0f * GAUCHE, DROITE = -GAUCHE;
    /* Collectif : toutes les pales ensemble, sur la graduation du levier. */
    CHECK(pasPaleDeg(0.0f, 0.0f, 0.0f, DROITE) == Approx(6.0f));
    CHECK(pasPaleDeg(1.0f, 0.0f, 0.0f, GAUCHE) == Approx(15.0f));
    /* Manche en avant : plus de pas à droite, moins à gauche, rien devant. */
    CHECK(pasPaleDeg(0.0f, 1.0f, 0.0f, DROITE) == Approx(12.0f));
    CHECK(pasPaleDeg(0.0f, 1.0f, 0.0f, GAUCHE) == Approx(0.0f).margin(1e-4f));
    CHECK(pasPaleDeg(0.0f, 1.0f, 0.0f, NEZ) == Approx(6.0f));
    /* Manche à droite : plus de pas derrière, le disque se lève à gauche. */
    CHECK(pasPaleDeg(0.0f, 0.0f, 1.0f, QUEUE) == Approx(12.0f));
    /* Palonnier : pédale droite en avant, plus de pas derrière. */
    CHECK(pasQueueDeg(1.0f) > pasQueueDeg(0.0f));
    CHECK(pasQueueDeg(-1.0f) < 0.0f); /* à fond à gauche, la poussée s'inverse */
    /* Le disque ne s'incline qu'en tournant. */
    CHECK(inclinaisonDisqueDeg(1.0f, 0.0f) == Approx(0.0f));
    CHECK(inclinaisonDisqueDeg(1.0f, 1.0f) == Approx(2.0f));
}

TEST_CASE("Claquement des pales : plus fort quand le rotor porte", "[charge]") {
    CHECK(gainClaquementPales(0.0f) == Approx(0.55f));
    CHECK(gainClaquementPales(1.0f) == Approx(1.0f)); /* stationnaire : volume d'avant */
    CHECK(gainClaquementPales(1.6f) > gainClaquementPales(1.0f));
    CHECK(gainClaquementPales(5.0f) == Approx(gainClaquementPales(1.6f)));
}

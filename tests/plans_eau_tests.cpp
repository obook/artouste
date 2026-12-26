/*
 * plans_eau_tests.cpp
 * Lac de barrage : l'eau couvre le fond mais pas la rive, et le rabot ne fait
 * que baisser le relief, dans sa bande seulement.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/terrain/PlansEau.hpp"

#include <catch2/catch_test_macros.hpp>

#include <sstream>

using artouste::render::PlansEau;

namespace {

/* Lac carré de 100 m à 50 m d'altitude, bande rabotée à 20 m sur son bord nord. */
PlansEau lacDeTest() {
    std::istringstream texte("# commentaire\n"
                             "eau 0.1 0.2 0.3\n"
                             "0 0 100 0 50\n"
                             "0 100 100 100 50\n"
                             "rabot\n"
                             "0 -10 0 0 20\n"
                             "100 -10 100 0 20\n"
                             "ligne illisible\n");
    PlansEau p;
    p.lire(texte, [](float lon, float lat, float& x, float& z) {
        x = lon;
        z = lat;
    });
    return p;
}

} /* namespace */

TEST_CASE("La nappe couvre le fond et laisse la rive", "[plans_eau]") {
    const PlansEau p = lacDeTest();
    CHECK(p.nappes() == 1);
    CHECK(p.surface(50.0f, 50.0f, 30.0f) == 50.0f);
    CHECK(p.surface(50.0f, 50.0f, 60.0f) == 60.0f); /* îlot */
    CHECK(p.surface(150.0f, 50.0f, 30.0f) == 30.0f);
}

TEST_CASE("Le rabot baisse le relief dans sa bande seulement", "[plans_eau]") {
    const PlansEau p = lacDeTest();
    CHECK(p.raboter(50.0f, -5.0f, 45.0f) == 20.0f);
    CHECK(p.raboter(50.0f, -5.0f, 10.0f) == 10.0f);
    CHECK(p.raboter(50.0f, 50.0f, 45.0f) == 45.0f);
    CHECK(p.rabotDans(-20.0f, -20.0f, 5.0f, 5.0f));
    CHECK_FALSE(p.rabotDans(0.0f, 10.0f, 100.0f, 100.0f));
}

TEST_CASE("Sans fichier, rien ne change", "[plans_eau]") {
    const PlansEau p;
    CHECK(p.vide());
    CHECK(p.surface(1.0f, 2.0f, 3.0f) == 3.0f);
    CHECK(p.raboter(1.0f, 2.0f, 3.0f) == 3.0f);
}

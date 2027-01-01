/*
 * balayage_ombre_tests.cpp
 * Ombre portée du relief : longueur, côté et pente, sur un mur isolé en plaine.
 *
 * Auteur : O. Booklage
 * Date : janvier 2027
 * Licence : GPL v2
 */

#include "render/terrain/BalayageOmbre.hpp"

#include <catch2/catch_test_macros.hpp>
#include <catch2/matchers/catch_matchers_floating_point.hpp>

using artouste::vec2;
using artouste::vec3;
using artouste::render::balayerOmbre;
using artouste::render::GrilleRelief;
using Catch::Matchers::WithinAbs;

namespace {

constexpr int   COTE  = 64;
constexpr int   MUR   = 32;
constexpr float PAS   = 10.0f;
constexpr float HAUT  = 100.0f;

/* Plaine à l'altitude 0, avec un mur nord-sud ou est-ouest au milieu. */
GrilleRelief plaineAvecMur(bool nordSud) {
    GrilleRelief g{std::vector<float>(COTE * COTE, 0.0f), COTE, COTE, PAS, PAS};
    for (int k = 0; k < COTE; ++k) {
        g.hauteurs[static_cast<std::size_t>(nordSud ? k * COTE + MUR : MUR * COTE + k)] = HAUT;
    }
    return g;
}

vec2 lire(const std::vector<vec2>& ombre, int col, int row) {
    return ombre[static_cast<std::size_t>(row * COTE + col)];
}

}  /* namespace */

TEST_CASE("l'ombre part à l'opposé du soleil et descend selon sa hauteur", "[ombre]") {
    /* Soleil à l'est, à 45 degrés : 100 m de mur font 100 m d'ombre à l'ouest. */
    const auto ombre = balayerOmbre(plaineAvecMur(true), glm::normalize(vec3{1.0f, 1.0f, 0.0f}));
    REQUIRE_THAT(lire(ombre, MUR - 5, 20).x, WithinAbs(50.0f, 0.01f));
    REQUIRE_THAT(lire(ombre, MUR - 5, 20).y, WithinAbs(50.0f, 0.01f));
    REQUIRE(lire(ombre, MUR - 9, 20).x > 0.0f);
    REQUIRE(lire(ombre, MUR - 11, 20).x < 0.0f);
    REQUIRE(lire(ombre, MUR + 1, 20).x < 0.0f);
}

TEST_CASE("l'ombre suit aussi un soleil au sud", "[ombre]") {
    const auto ombre = balayerOmbre(plaineAvecMur(false), glm::normalize(vec3{0.0f, 1.0f, 1.0f}));
    REQUIRE_THAT(lire(ombre, 20, MUR - 5).x, WithinAbs(50.0f, 0.01f));
    REQUIRE(lire(ombre, 20, MUR + 1).x < 0.0f);
}

TEST_CASE("un soleil de biais garde la bonne longueur d'ombre", "[ombre]") {
    /* Azimut à 30 degrés de l'est : 5 cases vers l'ouest font 50 / cos(30) m. */
    const float c = std::cos(glm::radians(30.0f));
    const float s = std::sin(glm::radians(30.0f));
    const auto  ombre = balayerOmbre(plaineAvecMur(true), glm::normalize(vec3{c, 1.0f, s}));
    REQUIRE_THAT(lire(ombre, MUR - 5, 20).x, WithinAbs(HAUT - 50.0f / c, 0.05f));
}

TEST_CASE("une plaine ou un soleil au zénith ne donnent aucune ombre", "[ombre]") {
    const GrilleRelief plaine{std::vector<float>(COTE * COTE, 200.0f), COTE, COTE, PAS, PAS};
    for (const vec2& o : balayerOmbre(plaine, glm::normalize(vec3{-1.0f, 0.1f, 0.4f}))) {
        REQUIRE(o.x < 200.0f);
    }
    for (const vec2& o : balayerOmbre(plaineAvecMur(true), vec3{0.0f, 1.0f, 0.0f})) {
        REQUIRE(o.x < 0.0f);
    }
}

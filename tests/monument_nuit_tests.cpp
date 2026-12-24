/*
 * monument_nuit_tests.cpp
 * Lignes "nuit" de monuments.txt : le joker vaut pour tous, la dernière ligne
 * l'emporte et une carte sans ligne "nuit" garde ses monuments éteints.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/terrain/PointsCarte.hpp"

#include <catch2/catch_test_macros.hpp>

using artouste::render::nuitDuMonument;
using Nuit = artouste::render::Monument::Nuit;

TEST_CASE("Sans ligne nuit, un monument reste éteint", "[monuments]") {
    CHECK(nuitDuMonument({}, "paris/opera-ba.ac") == Nuit::Eteint);
}

TEST_CASE("La dernière ligne nuit l'emporte", "[monuments]") {
    const std::vector<std::string> lignes{"nuit dore *", "nuit fenetres paris/BNF-ba.ac paris/ima-ba.ac"};
    CHECK(nuitDuMonument(lignes, "paris/opera-ba.ac") == Nuit::Dore);
    CHECK(nuitDuMonument(lignes, "paris/BNF-ba.ac") == Nuit::Fenetres);
    CHECK(nuitDuMonument(lignes, "paris/ima-ba.ac") == Nuit::Fenetres);
}

TEST_CASE("Les feux de port se déclarent par couleur", "[monuments]") {
    const std::vector<std::string> lignes{"nuit feu-vert p/a.ac", "nuit feu-rouge p/b.ac"};
    CHECK(nuitDuMonument(lignes, "p/a.ac") == Nuit::FeuVert);
    CHECK(nuitDuMonument(lignes, "p/b.ac") == Nuit::FeuRouge);
    CHECK(nuitDuMonument(lignes, "p/c.ac") == Nuit::Eteint);
}

TEST_CASE("Un feu de port donne deux éclats toutes les six secondes", "[monuments]") {
    /* Éclat 1 s, noir 1 s, éclat 1 s, noir 3 s, un relevé au milieu de chaque seconde. */
    const bool attendu[6] = {true, false, true, false, false, false};
    for (int s = 0; s < 12; ++s) {
        CHECK(artouste::render::feuDePortAllume(static_cast<float>(s) + 0.5f) == attendu[s % 6]);
    }
}

TEST_CASE("Un mode inconnu éteint le monument", "[monuments]") {
    CHECK(nuitDuMonument({"nuit dore *", "nuit rien paris/BNF-ba.ac"}, "paris/BNF-ba.ac") == Nuit::Eteint);
}

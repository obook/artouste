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

TEST_CASE("Un mode inconnu éteint le monument", "[monuments]") {
    CHECK(nuitDuMonument({"nuit dore *", "nuit rien paris/BNF-ba.ac"}, "paris/BNF-ba.ac") == Nuit::Eteint);
}

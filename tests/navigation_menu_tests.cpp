/*
 * navigation_menu_tests.cpp
 * Choix du bouton voisin dans les écrans du menu.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/menu/NavigationMenu.hpp"

#include <catch2/catch_test_macros.hpp>

using artouste::app::AUCUN_BOUTON;
using artouste::app::boutonVoisin;

TEST_CASE("menu : un bouton grisé est sauté", "[menu]") {
    REQUIRE(boutonVoisin(0, +1, {true, false, true}) == 2);
    REQUIRE(boutonVoisin(2, -1, {true, false, true}) == 0);
}

TEST_CASE("menu : les boutons se parcourent en boucle", "[menu]") {
    REQUIRE(boutonVoisin(2, +1, {true, false, true}) == 0);
    REQUIRE(boutonVoisin(0, -1, {true, false, true}) == 2);
}

TEST_CASE("menu : départ sans bouton surligné", "[menu]") {
    REQUIRE(boutonVoisin(AUCUN_BOUTON, +1, {false, true}) == 1);
    REQUIRE(boutonVoisin(AUCUN_BOUTON, -1, {true, true}) == 1);
}

TEST_CASE("menu : aucun bouton disponible", "[menu]") {
    REQUIRE(boutonVoisin(1, +1, {false, false}) == AUCUN_BOUTON);
    REQUIRE(boutonVoisin(0, +1, {}) == AUCUN_BOUTON);
}

TEST_CASE("menu : le seul bouton disponible reste choisi", "[menu]") {
    REQUIRE(boutonVoisin(1, +1, {false, true, false}) == 1);
}

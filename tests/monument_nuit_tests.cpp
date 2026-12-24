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

using artouste::render::feuxDuMonument;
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
    const std::vector<std::string> lignes{"feu vert 1,1,1,3 8.1 tous p/a.ac", "feu rouge 1,1 6.4 tous p/b.ac"};
    const auto vert  = feuxDuMonument(lignes, "p/a.ac");
    const auto rouge = feuxDuMonument(lignes, "p/b.ac");
    REQUIRE(vert.size() == 1);
    REQUIRE(rouge.size() == 1);
    CHECK(vert[0].couleur.g > vert[0].couleur.r);
    CHECK(rouge[0].couleur.r > rouge[0].couleur.g);
    CHECK(rouge[0].hauteurM == 6.4f);
    CHECK(feuxDuMonument(lignes, "p/c.ac").empty());
}

TEST_CASE("Un feu de port donne deux éclats toutes les six secondes", "[monuments]") {
    /* Éclat 1 s, noir 1 s, éclat 1 s, noir 3 s, un relevé au milieu de chaque seconde. */
    const auto feux = feuxDuMonument({"feu vert 1,1,1,3 8.1 tous p/a.ac"}, "p/a.ac");
    REQUIRE(feux.size() == 1);
    const bool attendu[6] = {true, false, true, false, false, false};
    for (int s = 0; s < 12; ++s) {
        CHECK(feux[0].allume(static_cast<float>(s) + 0.5f) == attendu[s % 6]);
    }
}

TEST_CASE("Un feu à secteur ne se voit que du large", "[monuments]") {
    /* Cap Ferret, feu auxiliaire : relevé entre 45 et 135 degrés, donc vu de l'ouest. */
    const auto feux = feuxDuMonument({"feu blanc 1.5,1.5,1.5,1.5,4.5,1.5 37.6 45-135 a/p.ac"}, "a/p.ac");
    REQUIRE(feux.size() == 1);
    CHECK(feux[0].visibleDepuis({1.0f, 0.0f, 0.0f}));        /* observateur à l'ouest */
    CHECK_FALSE(feux[0].visibleDepuis({-1.0f, 0.0f, 0.0f})); /* observateur à l'est */
}

TEST_CASE("Un phare tournant et ses lignes mal formées", "[monuments]") {
    const auto feux = feuxDuMonument({"phare rouge 4 20 47.7 a/p.ac", "phare rouge 0 20 47.7 a/p.ac",
                                      "feu vert 1,1 3 4x a/p.ac", "feu vert"}, "a/p.ac");
    REQUIRE(feux.size() == 1);
    CHECK(feux[0].panneaux == 4);
    CHECK(feux[0].tourS == 20.0f);
}

TEST_CASE("L'éclat du phare tombe toutes les cinq secondes, selon l'observateur", "[monuments]") {
    const auto feux = feuxDuMonument({"phare rouge 4 20 47.7 a/p.ac"}, "a/p.ac");
    REQUIRE(feux.size() == 1);
    const artouste::vec3 est{1000.0f, 0.0f, 0.0f};
    const artouste::vec3 sudEst{1000.0f, 0.0f, 1000.0f};
    CHECK(feux[0].eclat(0.0f, est) == 1.0f);
    CHECK(feux[0].eclat(5.0f, est) > 0.99f);
    CHECK(feux[0].eclat(2.5f, est) == 0.0f);
    CHECK(feux[0].eclat(2.5f, sudEst) > 0.99f); /* un huitième de tour plus loin */
    CHECK(feux[0].eclat(0.0f, {100.0f, 100.0f, 0.0f}) == 0.0f); /* vu de haut */
}

TEST_CASE("Un mode inconnu éteint le monument", "[monuments]") {
    CHECK(nuitDuMonument({"nuit dore *", "nuit rien paris/BNF-ba.ac"}, "paris/BNF-ba.ac") == Nuit::Eteint);
}

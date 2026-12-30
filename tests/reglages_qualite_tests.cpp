/*
 * reglages_qualite_tests.cpp
 * Niveaux de qualité graphique, valeurs proposées et lignes à écrire.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/ReglagesQualite.hpp"

#include <catch2/catch_test_macros.hpp>

using namespace artouste::app;

TEST_CASE("qualité : chaque niveau se reconnaît", "[reglages]") {
    for (const Qualite q : {Qualite::Legere, Qualite::Normale, Qualite::Elevee}) {
        REQUIRE(qualiteDe(reglagesDe(q)) == q);
    }
}

TEST_CASE("qualité : les défauts du jeu sont le niveau Normale", "[reglages]") {
    REQUIRE(qualiteDe(lireDepuis(Config{})) == Qualite::Normale);
}

TEST_CASE("qualité : aller et retour par la configuration", "[reglages]") {
    Config config;
    poserDans(config, reglagesDe(Qualite::Legere));
    REQUIRE(lireDepuis(config) == reglagesDe(Qualite::Legere));
    REQUIRE(config.treeBudget == 200'000);
    REQUIRE(config.msaa == 0);
    REQUIRE(config.reliefVertexBudget == 300'000);
    REQUIRE(config.detailWindowPx == 4096);
    REQUIRE_FALSE(config.reliefWindow);
}

TEST_CASE("qualité : une valeur hors liste s'affiche et se décale", "[reglages]") {
    ReglagesQualite r = reglagesDe(Qualite::Normale);
    r.arbres = 750'000;
    REQUIRE(qualiteDe(r) == Qualite::Personnalisee);
    REQUIRE(libelleValeur(r, LigneReglage::Qualite) == "Personnalisée");
    REQUIRE(libelleValeur(r, LigneReglage::Arbres) == "750 000");

    ReglagesQualite moins = r;
    decaler(moins, LigneReglage::Arbres, -1);
    REQUIRE(moins.arbres == 500'000);
    decaler(r, LigneReglage::Arbres, +1);
    REQUIRE(r.arbres == 1'000'000);
}

TEST_CASE("qualité : le maillage complet vaut 0 et vient en dernier", "[reglages]") {
    ReglagesQualite r = reglagesDe(Qualite::Normale);
    decaler(r, LigneReglage::Sommets, +1);
    REQUIRE(r.sommets == 0);
    REQUIRE(libelleValeur(r, LigneReglage::Sommets) == "complet");
    decaler(r, LigneReglage::Sommets, +1);
    REQUIRE(r.sommets == 0);
    decaler(r, LigneReglage::Sommets, -1);
    REQUIRE(r.sommets == 1'200'000);
}

TEST_CASE("qualité : les listes s'arrêtent aux bouts", "[reglages]") {
    ReglagesQualite r = reglagesDe(Qualite::Legere);
    decaler(r, LigneReglage::Msaa, -1);
    REQUIRE(r.msaa == 0);
    decaler(r, LigneReglage::Arbres, -1);
    REQUIRE(r.arbres == 200'000);
    decaler(r, LigneReglage::Tuiles, -1);
    REQUIRE(r.tuiles == 0);
    REQUIRE(libelleValeur(r, LigneReglage::Tuiles) == "éteintes");
}

TEST_CASE("qualité : changer de niveau", "[reglages]") {
    ReglagesQualite r = reglagesDe(Qualite::Normale);
    decaler(r, LigneReglage::Qualite, -1);
    REQUIRE(r == reglagesDe(Qualite::Legere));
    decaler(r, LigneReglage::Qualite, -1);
    REQUIRE(r == reglagesDe(Qualite::Legere));
    decaler(r, LigneReglage::Qualite, +1);
    decaler(r, LigneReglage::Qualite, +1);
    REQUIRE(r == reglagesDe(Qualite::Elevee));

    r.msaa = 2; /* personnalisée */
    ReglagesQualite gauche = r;
    decaler(gauche, LigneReglage::Qualite, -1);
    REQUIRE(gauche == reglagesDe(Qualite::Legere));
    decaler(r, LigneReglage::Qualite, +1);
    REQUIRE(r == reglagesDe(Qualite::Elevee));
}

TEST_CASE("qualité : le relief bascule dans les deux sens", "[reglages]") {
    ReglagesQualite r;
    decaler(r, LigneReglage::Relief, -1);
    REQUIRE(r.relief);
    decaler(r, LigneReglage::Relief, -1);
    REQUIRE_FALSE(r.relief);
}

TEST_CASE("qualité : seules les lignes changées sont à écrire", "[reglages]") {
    const ReglagesQualite avant = reglagesDe(Qualite::Normale);
    ReglagesQualite       apres = avant;
    REQUIRE(changements(avant, apres).empty());
    apres.msaa = 0;
    REQUIRE(changements(avant, apres) == ReglagesTexte{{"msaa", "0"}});
    REQUIRE(changements(avant, reglagesDe(Qualite::Elevee)) ==
            ReglagesTexte{{"relief_fenetre", "1"}, {"tuiles_fenetre_px", "16384"}});
    for (const auto& [cle, valeur] : changements(reglagesDe(Qualite::Legere),
                                                 reglagesDe(Qualite::Elevee))) {
        REQUIRE(clesConnues().count(cle) == 1);
    }
}

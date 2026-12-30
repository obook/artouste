/*
 * reglages_qualite_tests.cpp
 * Niveaux de qualité graphique, valeurs proposées et lignes à écrire.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "config/aide_config.hpp"

#include "app/ReglagesQualite.hpp"

#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <filesystem>
#include <string>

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

/* Premier lancement : config.txt n'existe pas, loadConfig le crée depuis le
   modèle livré, où ces clés sont en commentaire. */
TEST_CASE("qualité : premier lancement puis changement de niveau", "[reglages]") {
    const auto config = essais_config::writeTemp("artouste_premier_lancement", "");
    std::filesystem::remove(config);
    std::filesystem::copy_file(ARTOUSTE_CONFIG_MODELE,
                               config.parent_path() / "config.default.txt");

    const ReglagesQualite depart = lireDepuis(loadConfig(config));
    REQUIRE(std::filesystem::exists(config));
    REQUIRE(qualiteDe(depart) == Qualite::Normale);

    for (const Qualite q : {Qualite::Legere, Qualite::Elevee, Qualite::Normale}) {
        const std::string avant = essais_config::lireTout(config);
        const auto lignes = changements(lireDepuis(loadConfig(config)), reglagesDe(q));
        REQUIRE(ecrireReglages(config, lignes));
        REQUIRE(qualiteDe(lireDepuis(loadConfig(config))) == q);
        /* Aucune ligne ajoutée : les exemples en commentaire sont activés sur place. */
        const std::string apres = essais_config::lireTout(config);
        REQUIRE(std::count(apres.begin(), apres.end(), '\n') ==
                std::count(avant.begin(), avant.end(), '\n'));
    }
    essais_config::effacerTemp(config);
}

/* Ni config.txt ni modèle : le fichier est créé avec les seuls réglages changés. */
TEST_CASE("qualité : enregistrement sans aucun fichier", "[reglages]") {
    const auto config = essais_config::writeTemp("artouste_sans_fichier", "");
    std::filesystem::remove(config);
    REQUIRE(ecrireReglages(config, changements(ReglagesQualite{}, reglagesDe(Qualite::Legere))));
    REQUIRE(qualiteDe(lireDepuis(loadConfig(config))) == Qualite::Legere);
    essais_config::effacerTemp(config);
}

TEST_CASE("qualité : niveau conseillé d'après le temps d'une image", "[reglages]") {
    REQUIRE(qualiteConseillee(3.0) == Qualite::Elevee);
    REQUIRE(qualiteConseillee(7.9) == Qualite::Elevee);
    REQUIRE(qualiteConseillee(8.0) == Qualite::Normale);
    REQUIRE(qualiteConseillee(13.0) == Qualite::Normale);
    REQUIRE(qualiteConseillee(13.1) == Qualite::Legere);
    REQUIRE(qualiteConseillee(200.0) == Qualite::Legere);
}

/* La mesure se fait avec l'anticrénelage de la fenêtre ouverte, pas toujours 4x. */
TEST_CASE("qualité : temps ramené à l'anticrénelage 4x", "[reglages]") {
    REQUIRE(tempsEnMsaa4(10.0, 4) == 10.0);
    REQUIRE(tempsEnMsaa4(10.0, 0) > 11.0);
    REQUIRE(tempsEnMsaa4(10.0, 2) > 10.0);
    REQUIRE(tempsEnMsaa4(10.0, 2) < tempsEnMsaa4(10.0, 0));
    REQUIRE(tempsEnMsaa4(10.0, 8) < 10.0);
}

TEST_CASE("configuration : premier lancement signalé une seule fois", "[reglages]") {
    const auto config = essais_config::writeTemp("artouste_nouvelle", "");
    std::filesystem::remove(config);
    std::filesystem::copy_file(ARTOUSTE_CONFIG_MODELE,
                               config.parent_path() / "config.default.txt");
    REQUIRE(loadConfig(config).premierLancement);
    REQUIRE_FALSE(loadConfig(config).premierLancement);
    essais_config::effacerTemp(config);
}

/* Un échec ne doit pas faire croire, à l'essai suivant, que tout est déjà écrit. */
TEST_CASE("qualité : enregistrer de nouveau après un échec", "[reglages]") {
    const auto dossier =
        essais_config::writeTemp("artouste_apres_echec", "").parent_path() / "absent";
    const auto config = dossier / "config.txt";
    REQUIRE_FALSE(enregistrerQualite(config, reglagesDe(Qualite::Legere)));
    std::filesystem::create_directories(dossier);
    REQUIRE(enregistrerQualite(config, reglagesDe(Qualite::Legere)));
    REQUIRE(qualiteDe(lireDepuis(loadConfig(config))) == Qualite::Legere);
    std::filesystem::remove_all(dossier.parent_path());
}

TEST_CASE("qualité : rien à changer, fichier intact", "[reglages]") {
    const auto        config = essais_config::writeTemp("artouste_rien", "terrain dax\n");
    (void)loadConfig(config);
    const std::string avant = essais_config::lireTout(config);
    REQUIRE(enregistrerQualite(config, reglagesDe(Qualite::Normale)));
    REQUIRE(essais_config::lireTout(config) == avant);
    essais_config::effacerTemp(config);
}

TEST_CASE("qualité : une valeur hors liste s'affiche et se décale", "[reglages]") {
    ReglagesQualite r = reglagesDe(Qualite::Normale);
    r.arbres = 750'000;
    REQUIRE(qualiteDe(r) == Qualite::Personnalisee);
    REQUIRE(libelleValeur(r, LigneReglage::Qualite) == "Personnalisée");
    REQUIRE(libelleValeur(r, LigneReglage::Arbres) == "750 000");

    ReglagesQualite moins = r;
    decaler(moins, LigneReglage::Arbres, -1);
    REQUIRE(moins.arbres == 600'000);
    decaler(r, LigneReglage::Arbres, +1);
    REQUIRE(r.arbres == 1'600'000);
}

TEST_CASE("qualité : arbres non, min, moyen, normal", "[reglages]") {
    ReglagesQualite r = reglagesDe(Qualite::Legere);
    REQUIRE(libelleValeur(r, LigneReglage::Arbres) == "min");
    decaler(r, LigneReglage::Arbres, -1);
    REQUIRE(libelleValeur(r, LigneReglage::Arbres) == "non");
    decaler(r, LigneReglage::Arbres, -1);
    REQUIRE(r.arbres == 0);
    decaler(r, LigneReglage::Arbres, +1);
    decaler(r, LigneReglage::Arbres, +1);
    REQUIRE(libelleValeur(r, LigneReglage::Arbres) == "moyen");
    decaler(r, LigneReglage::Arbres, +1);
    REQUIRE(libelleValeur(r, LigneReglage::Arbres) == "normal");
    decaler(r, LigneReglage::Arbres, +1);
    REQUIRE(r.arbres == 1'600'000);
}

/* "non" passe par la clé arbres : arbres_max 0 veut dire "valeur par défaut". */
TEST_CASE("qualité : arbres coupés puis rallumés dans config.txt", "[reglages]") {
    const auto config = essais_config::writeTemp("artouste_arbres", "arbres_max 200000\n");
    ReglagesQualite r = lireDepuis(loadConfig(config));
    r.arbres          = 0;
    REQUIRE(enregistrerQualite(config, r));
    Config lue = loadConfig(config);
    REQUIRE_FALSE(lue.trees);
    REQUIRE(lue.treeBudget == 200'000);
    REQUIRE(lireDepuis(lue).arbres == 0);

    r.arbres = 1'600'000;
    REQUIRE(enregistrerQualite(config, r));
    lue = loadConfig(config);
    REQUIRE(lue.trees);
    REQUIRE(lireDepuis(lue).arbres == 1'600'000);

    poserDans(lue, reglagesDe(Qualite::Legere));
    REQUIRE(lue.trees);
    essais_config::effacerTemp(config);
}

TEST_CASE("qualité : arbres_max 0 vaut la valeur par défaut", "[reglages]") {
    Config config;
    config.treeBudget = 0;
    REQUIRE(lireDepuis(config).arbres == 1'600'000);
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

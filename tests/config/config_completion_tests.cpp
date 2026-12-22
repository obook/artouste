/*
 * config_completion_tests.cpp
 * Report des options nouvelles dans une configuration ancienne.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "config/aide_config.hpp"

#include "app/Config.hpp"

#include <catch2/catch_test_macros.hpp>

#include <filesystem>
#include <fstream>
#include <functional>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <utility>
#include <vector>

using artouste::app::Config;
using artouste::app::loadConfig;
using essais_config::clesDuModele;
using essais_config::effacerTemp;
using essais_config::lireTout;
using essais_config::preparerDossier;
using essais_config::writeTemp;

TEST_CASE("option nouvelle ajoutée à une configuration ancienne", "[config]") {
    const auto dossier = preparerDossier("artouste_cfg_maj", "terrain bordeaux\n");
    const Config cfg = loadConfig(dossier / "config.txt");

    /* Le réglage existant est respecté, et l'option absente garde son défaut. */
    REQUIRE(cfg.terrain == "bordeaux");
    REQUIRE(cfg.checkUpdate);

    const std::string apres = lireTout(dossier / "config.txt");
    /* L'option manquante a été recopiée du modèle, avec sa documentation. */
    REQUIRE(apres.find("verifier_maj 1") != std::string::npos);
    REQUIRE(apres.find("# verifier_maj : recherche d'une mise à jour") != std::string::npos);
    REQUIRE(apres.find("# 0 pour ne rien demander au réseau.") != std::string::npos);
    /* Le choix de l'utilisateur n'a pas été réécrit, et la clé qu'il avait déjà
       n'a pas été ajoutée une seconde fois. */
    REQUIRE(apres.find("terrain bordeaux") != std::string::npos);
    REQUIRE(apres.find("terrain ossau") == std::string::npos);

    std::filesystem::remove_all(dossier);
}

TEST_CASE("configuration complète : le fichier n'est pas touché", "[config]") {
    const auto dossier =
        preparerDossier("artouste_cfg_complet", "terrain bordeaux\nverifier_maj 0\n");
    const std::string avant = lireTout(dossier / "config.txt");

    const Config cfg = loadConfig(dossier / "config.txt");
    REQUIRE_FALSE(cfg.checkUpdate);
    REQUIRE(lireTout(dossier / "config.txt") == avant);

    std::filesystem::remove_all(dossier);
}

TEST_CASE("deux lancements de suite : pas de doublon", "[config]") {
    const auto dossier = preparerDossier("artouste_cfg_deuxfois", "terrain bordeaux\n");
    loadConfig(dossier / "config.txt");
    const std::string apresPremier = lireTout(dossier / "config.txt");
    loadConfig(dossier / "config.txt");
    REQUIRE(lireTout(dossier / "config.txt") == apresPremier);

    std::filesystem::remove_all(dossier);
}

TEST_CASE("option proposée en commentaire : recopiée une fois, sans effet", "[config]") {
    const auto dossier = preparerDossier("artouste_cfg_proposee", "terrain bordeaux\n");
    std::ofstream(dossier / "config.default.txt", std::ios::binary)
        << "# Lissage des contours.\n# Défaut : 4.\n#msaa 2\n";

    REQUIRE(loadConfig(dossier / "config.txt").msaa == 4);
    const std::string apres = lireTout(dossier / "config.txt");
    REQUIRE(apres.find("# Lissage des contours.\n# Défaut : 4.\n#msaa 2\n") != std::string::npos);

    loadConfig(dossier / "config.txt");
    REQUIRE(lireTout(dossier / "config.txt") == apres);

    std::filesystem::remove_all(dossier);
}

TEST_CASE("modèle livré : les défauts annoncés sont ceux du jeu", "[config]") {
    /* Écrire "cle defaut" doit donner la même configuration que ne rien écrire. */
    const auto reglages = [](const Config& c) {
        std::ostringstream s;
        s << c.terrain << ' ' << c.turbineRunning << c.demo << c.trees << c.reliefWindow
          << c.reliefDebug << c.zoneHv << c.checkUpdate << ' ' << c.sunTimeScale << ' '
          << c.nightSpeedFactor << ' ' << c.fogStartM << ' ' << c.fogEndM << ' ' << c.treeBudget
          << ' ' << c.msaa << ' ' << c.collectiveSensitivity << ' ' << c.detailWindowPx << ' '
          << c.tilesDir << ' ' << c.reliefVertexBudget;
        return s.str();
    };
    std::ifstream in(ARTOUSTE_CONFIG_MODELE);
    const std::string prefixe = "# Défaut : ";
    std::string ligne;
    std::string defaut;
    int verifiees = 0;
    while (std::getline(in, ligne)) {
        if (ligne.rfind(prefixe, 0) == 0) {
            defaut = ligne.substr(prefixe.size());
            defaut.pop_back(); /* point final */
        } else if (ligne.size() > 1 && ligne[0] == '#' && ligne[1] != ' ') {
            const std::string cle = ligne.substr(1, ligne.find(' ') - 1);
            INFO(cle << " annonce le défaut " << defaut);
            const auto path = writeTemp("artouste_cfg_defaut.txt", cle + " " + defaut + "\n");
            CHECK(reglages(loadConfig(path)) == reglages(Config{}));
            effacerTemp(path);
            ++verifiees;
        }
    }
    /* Toutes les options, sauf radio_url qui n'a pas de défaut. */
    REQUIRE(verifiees == static_cast<int>(artouste::app::clesConnues().size()) - 1);
}

TEST_CASE("configuration en CRLF : les lignes ajoutées le sont aussi", "[config]") {
    /* Fichier enregistré par le Bloc-notes de Windows. Mêler des fins de ligne LF
       aux siennes donnerait un fichier illisible dans certains éditeurs. */
    const auto dossier = preparerDossier("artouste_cfg_crlf", "terrain bordeaux\r\n");
    loadConfig(dossier / "config.txt");

    const std::string apres = lireTout(dossier / "config.txt");
    REQUIRE(apres.find("verifier_maj 1\r\n") != std::string::npos);
    /* Aucun saut de ligne isolé : chaque \n doit être précédé d'un \r. */
    for (std::size_t i = 0; i < apres.size(); ++i) {
        if (apres[i] == '\n') {
            REQUIRE(i > 0);
            REQUIRE(apres[i - 1] == '\r');
        }
    }

    std::filesystem::remove_all(dossier);
}

TEST_CASE("configuration sans saut de ligne final : l'ajout ne colle pas à la dernière clé",
          "[config]") {
    const auto dossier = preparerDossier("artouste_cfg_sansfin", "terrain bordeaux");
    const Config cfg = loadConfig(dossier / "config.txt");
    REQUIRE(cfg.terrain == "bordeaux");

    const std::string apres = lireTout(dossier / "config.txt");
    REQUIRE(apres.find("terrain bordeaux\n") != std::string::npos);

    /* Relu, le fichier complété doit rendre exactement les mêmes réglages. */
    const Config relu = loadConfig(dossier / "config.txt");
    REQUIRE(relu.terrain == "bordeaux");
    REQUIRE(relu.checkUpdate);

    std::filesystem::remove_all(dossier);
}

TEST_CASE("modèle effacé : la configuration est lue quand même", "[config]") {
    /* Sans modèle, il n'y a rien à recopier : les réglages de l'utilisateur
       restent lus, les options nouvelles gardent la valeur par défaut du
       chargeur, et son fichier n'est pas touché. */
    const auto dossier = preparerDossier("artouste_cfg_sansmodele", "terrain bordeaux\n");
    std::filesystem::remove(dossier / "config.default.txt");

    const Config cfg = loadConfig(dossier / "config.txt");
    REQUIRE(cfg.terrain == "bordeaux");
    REQUIRE(cfg.checkUpdate); /* défaut du chargeur, faute de modèle à recopier */
    REQUIRE(lireTout(dossier / "config.txt") == "terrain bordeaux\n");

    std::filesystem::remove_all(dossier);
}

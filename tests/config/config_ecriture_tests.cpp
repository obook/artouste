/*
 * config_ecriture_tests.cpp
 * Écriture de réglages dans config.txt : seules les lignes visées changent.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "config/aide_config.hpp"

#include "app/Config.hpp"

#include <catch2/catch_test_macros.hpp>

#include <filesystem>
#include <fstream>
#include <string>

using artouste::app::ecrireReglages;
using artouste::app::ReglagesTexte;
using essais_config::effacerTemp;
using essais_config::lireTout;
using essais_config::writeTemp;

namespace {

/* Contenu du fichier après l'écriture d'un réglage, qui doit réussir. */
std::string apres(const std::string& avant, const ReglagesTexte& reglages) {
    const auto path = writeTemp("artouste_cfg_ecriture", avant);
    REQUIRE(ecrireReglages(path, reglages));
    const std::string contenu = lireTout(path);
    effacerTemp(path);
    return contenu;
}

} /* namespace */

TEST_CASE("écriture : clé active remplacée, le reste intact", "[config]") {
    REQUIRE(apres("# note\nmsaa 4\nradio_url x\n", {{"msaa", "0"}}) ==
            "# note\nmsaa 0\nradio_url x\n");
}

TEST_CASE("écriture : clé en commentaire activée à sa place", "[config]") {
    REQUIRE(apres("# Défaut : 4.\n#msaa 2\n", {{"msaa", "0"}}) == "# Défaut : 4.\nmsaa 0\n");
}

TEST_CASE("écriture : la ligne active passe avant la ligne en commentaire", "[config]") {
    REQUIRE(apres("#msaa 2\nmsaa 4\n", {{"msaa", "0"}}) == "#msaa 2\nmsaa 0\n");
}

TEST_CASE("écriture : clé absente ajoutée à la fin", "[config]") {
    REQUIRE(apres("terrain dax", {{"msaa", "0"}}) == "terrain dax\nmsaa 0\n");
    REQUIRE(apres("", {{"msaa", "0"}}) == "msaa 0\n");
}

TEST_CASE("écriture : fins de ligne Windows gardées", "[config]") {
    REQUIRE(apres("terrain dax\r\n#msaa 2\r\n", {{"msaa", "0"}}) == "terrain dax\r\nmsaa 0\r\n");
    REQUIRE(apres("terrain dax\r\n", {{"msaa", "0"}}) == "terrain dax\r\nmsaa 0\r\n");
}

TEST_CASE("écriture : dernière ligne sans saut de ligne", "[config]") {
    REQUIRE(apres("terrain dax\nmsaa 4", {{"msaa", "0"}}) == "terrain dax\nmsaa 0");
}

TEST_CASE("écriture : en cas de doublon, la dernière ligne l'emporte", "[config]") {
    REQUIRE(apres("msaa 2\nmsaa 4\n", {{"msaa", "0"}}) == "msaa 2\nmsaa 0\n");
}

TEST_CASE("écriture : plusieurs réglages d'un coup", "[config]") {
    REQUIRE(apres("msaa 4\n#arbres_max 500000\n", {{"msaa", "0"}, {"arbres_max", "200000"}}) ==
            "msaa 0\narbres_max 200000\n");
}

TEST_CASE("écriture : une clé inconnue ne touche pas au fichier", "[config]") {
    const auto path = writeTemp("artouste_cfg_ecriture_inconnue", "terrain dax\n");
    REQUIRE_FALSE(ecrireReglages(path, {{"msaa", "0"}, {"essai", "1"}}));
    REQUIRE(lireTout(path) == "terrain dax\n");
    effacerTemp(path);
}

TEST_CASE("écriture : fichier en lecture seule gardé tel quel", "[config]") {
    const auto path = writeTemp("artouste_cfg_ecriture_protegee", "msaa 4\n");
    std::filesystem::permissions(path, std::filesystem::perms::owner_read);
    /* root écrit partout : le cas n'existe pas pour lui. */
    if (!std::ofstream(path, std::ios::app)) {
        REQUIRE_FALSE(ecrireReglages(path, {{"msaa", "0"}}));
        REQUIRE(lireTout(path) == "msaa 4\n");
    }
    std::filesystem::permissions(path, std::filesystem::perms::owner_all);
    effacerTemp(path);
}

TEST_CASE("écriture : dossier absent signalé", "[config]") {
    REQUIRE_FALSE(ecrireReglages("/chemin/qui/n/existe/pas/config.txt", {{"msaa", "0"}}));
}

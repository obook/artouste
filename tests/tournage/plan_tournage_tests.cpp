/*
 * plan_tournage_tests.cpp
 * Lecture du fichier de plans de tournage : directives, plan choisi parmi
 * plusieurs, fins de ligne Windows et messages d'erreur.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

#include "app/tournage/PlanTournage.hpp"

#include <sstream>
#include <string>

using artouste::app::tournage::Action;
using artouste::app::tournage::Hud;
using artouste::app::tournage::Lecture;
using artouste::app::tournage::lirePlan;
using artouste::app::tournage::Vue;
using artouste::render::Livery;
using Catch::Approx;

namespace {

Lecture lire(const std::string& texte, int numero) {
    std::istringstream flux(texte);
    return lirePlan(flux, numero);
}

const char* const EXEMPLE =
    "plan 3\n"
    "carte ossau\n"
    "heure 12\n"
    "depart -0.3150 42.8900 350 200      # lon lat hauteur cap\n"
    "turbine regime\n"
    "livree gendarmerie\n"
    "vue poursuite\n"
    "hud aucun\n"
    "route -0.3330 42.8580 300\n"
    "route -0.3600 42.8500 300\n"
    "duree 25\n"
    "a 12 vue orbite\n"
    "a 4 hud complet\n";

} /* namespace */

TEST_CASE("Un plan complet se lit directive par directive", "[tournage]") {
    const Lecture l = lire(EXEMPLE, 3);
    REQUIRE(l.erreur.empty());
    REQUIRE(l.plan.has_value());
    const auto& p = *l.plan;
    CHECK(p.numero == 3);
    CHECK(p.carte == "ossau");
    CHECK(p.heure == Approx(12.0f));
    CHECK_FALSE(p.departPad);
    CHECK(p.lon == Approx(-0.315f));
    CHECK(p.lat == Approx(42.89f));
    CHECK(p.hauteurSol == Approx(350.0f));
    CHECK(p.cap == Approx(200.0f));
    CHECK(p.turbineRegime);
    REQUIRE(p.route.size() == 2);
    CHECK(p.route[1].lon == Approx(-0.36f));
    CHECK(p.duree == Approx(25.0f));

    bool livreeAZero = false;
    bool hudA4 = false;
    for (const auto& e : p.evenements) {
        if (e.t == 0.0f && e.action.type == Action::Type::Livree) {
            livreeAZero = e.action.livree == Livery::Gendarmerie;
        }
        if (e.t == Approx(4.0f) && e.action.type == Action::Type::Hud) {
            hudA4 = e.action.hud == Hud::Complet;
        }
    }
    CHECK(livreeAZero);
    CHECK(hudA4);
}

TEST_CASE("Les événements sont rendus triés par instant", "[tournage]") {
    const Lecture l = lire(EXEMPLE, 3);
    REQUIRE(l.plan.has_value());
    const auto& ev = l.plan->evenements;
    REQUIRE(ev.size() >= 2);
    for (std::size_t i = 1; i < ev.size(); ++i) {
        CHECK(ev[i - 1].t <= ev[i].t);
    }
    CHECK(ev.back().t == Approx(12.0f));
}

TEST_CASE("Le plan demandé est pris parmi plusieurs", "[tournage]") {
    const std::string texte =
        "plan 1\ncarte pau\nduree 5\n"
        "plan 2\ncarte paris\nduree 7\n"
        "plan 3\ncarte bordeaux\nduree 9\n";
    const Lecture l = lire(texte, 2);
    REQUIRE(l.plan.has_value());
    CHECK(l.plan->carte == "paris");
    CHECK(l.plan->duree == Approx(7.0f));
}

TEST_CASE("depart pad garde l'appareil au pad", "[tournage]") {
    const Lecture l = lire("plan 1\ncarte pau\ndepart pad\nturbine froid\n", 1);
    REQUIRE(l.plan.has_value());
    CHECK(l.plan->departPad);
    CHECK_FALSE(l.plan->turbineRegime);
}

TEST_CASE("Un fichier en fins de ligne Windows se lit comme en Unix", "[tournage]") {
    std::string windows;
    for (const char* c = EXEMPLE; *c != '\0'; ++c) {
        if (*c == '\n') {
            windows += '\r';
        }
        windows += *c;
    }
    const Lecture unix = lire(EXEMPLE, 3);
    const Lecture win = lire(windows, 3);
    REQUIRE(win.erreur.empty());
    REQUIRE(win.plan.has_value());
    CHECK(win.plan->carte == unix.plan->carte);
    CHECK(win.plan->route.size() == unix.plan->route.size());
    CHECK(win.plan->evenements.size() == unix.plan->evenements.size());
}

TEST_CASE("La vue orbite prend ses réglages ou ceux du jeu", "[tournage]") {
    const Lecture avec = lire("plan 1\ncarte pau\nvue orbite 8 2 4\n", 1);
    REQUIRE(avec.plan.has_value());
    const Vue& v = avec.plan->evenements.front().action.vue;
    CHECK(v.type == Vue::Type::Orbite);
    CHECK(v.rayon == Approx(8.0f));
    CHECK(v.hauteur == Approx(2.0f));
    CHECK(v.degresParS == Approx(4.0f));

    const Lecture sans = lire("plan 1\ncarte pau\nvue orbite\n", 1);
    REQUIRE(sans.plan.has_value());
    const Vue& d = sans.plan->evenements.front().action.vue;
    CHECK(d.rayon == Approx(15.0f));
    CHECK(d.hauteur == Approx(6.0f));
    CHECK(d.degresParS == Approx(6.9f));
}

TEST_CASE("La vue de passage lit son point", "[tournage]") {
    const Lecture l = lire("plan 1\ncarte pau\na 3 vue passage -0.4 43.3 20\n", 1);
    REQUIRE(l.plan.has_value());
    const Action& a = l.plan->evenements.front().action;
    CHECK(a.vue.type == Vue::Type::Passage);
    CHECK(a.vue.lon == Approx(-0.4f));
    CHECK(a.vue.hauteurSol == Approx(20.0f));
}

TEST_CASE("Directives d'événement : champ, temps, atterrissage, turbine", "[tournage]") {
    const Lecture l = lire(
        "plan 1\ncarte pau\ndepart pad\nturbine froid\n"
        "a 1 turbine demarrer\na 2 champ 35\na 3 atterrissage\ntemps 20\n", 1);
    REQUIRE(l.erreur.empty());
    const auto& ev = l.plan->evenements;
    REQUIRE(ev.size() == 4);
    CHECK(ev[0].action.type == Action::Type::Temps);
    CHECK(ev[0].action.valeur == Approx(20.0f));
    CHECK(ev[1].action.type == Action::Type::TurbineDemarrer);
    CHECK(ev[2].action.type == Action::Type::Champ);
    CHECK(ev[2].action.valeur == Approx(35.0f));
    CHECK(ev[3].action.type == Action::Type::Atterrissage);
}

TEST_CASE("Une directive inconnue donne le numéro de sa ligne", "[tournage]") {
    const Lecture l = lire("plan 1\ncarte pau\nvoler vite\n", 1);
    CHECK_FALSE(l.plan.has_value());
    CHECK(l.erreur.rfind("ligne 3 :", 0) == 0);
}

TEST_CASE("Un plan absent est signalé", "[tournage]") {
    const Lecture l = lire("plan 1\ncarte pau\n", 7);
    CHECK_FALSE(l.plan.has_value());
    CHECK(l.erreur == "plan 7 introuvable");
}

TEST_CASE("Turbine froide en vol : refusé", "[tournage]") {
    const Lecture l = lire("plan 1\ncarte pau\ndepart 0 43 300 0\nturbine froid\n", 1);
    CHECK_FALSE(l.plan.has_value());
    CHECK_FALSE(l.erreur.empty());
}

TEST_CASE("Carte manquante : refusé", "[tournage]") {
    const Lecture l = lire("plan 1\nduree 5\n", 1);
    CHECK_FALSE(l.plan.has_value());
    CHECK_FALSE(l.erreur.empty());
}

TEST_CASE("Une valeur manquante est une erreur", "[tournage]") {
    const Lecture l = lire("plan 1\ncarte pau\nduree\n", 1);
    CHECK_FALSE(l.plan.has_value());
    CHECK(l.erreur.rfind("ligne 3 :", 0) == 0);
}

TEST_CASE("Démarrer une turbine déjà au régime : refusé", "[tournage]") {
    /* Sinon la bascule l'arrêterait en pleine prise. */
    const Lecture l = lire("plan 1\ncarte pau\ndepart pad\nturbine regime\na 2 turbine demarrer\n", 1);
    CHECK_FALSE(l.plan.has_value());
    CHECK_FALSE(l.erreur.empty());
}

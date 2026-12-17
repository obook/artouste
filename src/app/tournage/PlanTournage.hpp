/*
 * PlanTournage.hpp
 * Fichier de plans de tournage : chaque plan dit où l'appareil part, par où
 * il passe, et ce qui change pendant la prise (vue, HUD, livrée...). Le jeu
 * joue un plan seul et l'enregistre (voir ApplicationTournage.cpp).
 *
 * Format : une directive par ligne, "#" commente la fin de ligne, un bloc par
 * plan à partir de "plan N". Les réglages hors "a" valent pour t = 0.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Livery.hpp"

#include <istream>
#include <optional>
#include <string>
#include <vector>

namespace artouste::app::tournage {

struct Vue {
    enum class Type { Cockpit, Orbite, Solaire, Sol, Poursuite, Passage };
    Type  type = Type::Poursuite;
    float lon = 0.0f, lat = 0.0f, hauteurSol = 0.0f;         /* passage : caméra fixe */
    float rayon = 15.0f, hauteur = 6.0f, degresParS = 6.9f;  /* orbite : valeurs du jeu */
};

enum class Hud { Aucun, Complet, Coins };

struct Action {
    enum class Type { Vue, Hud, Livree, Champ, Temps, Atterrissage, TurbineDemarrer };
    Type           type = Type::Vue;
    Vue            vue;
    Hud            hud    = Hud::Aucun;
    render::Livery livree = render::Livery::Gendarmerie;
    float          valeur = 0.0f; /* champ en degrés (0 = celui du jeu), facteur de temps */
};

struct Evenement {
    float  t = 0.0f;
    Action action;
};

struct PointRoute {
    float lon = 0.0f, lat = 0.0f, hauteurSol = 0.0f;
};

struct Plan {
    int         numero = 0;
    std::string carte;
    float       heure     = 12.0f;
    bool        departPad = true;
    float       lon = 0.0f, lat = 0.0f, hauteurSol = 0.0f, cap = 0.0f;
    bool        turbineRegime = true;
    std::vector<PointRoute> route;
    float       duree = 10.0f;
    std::vector<Evenement> evenements; /* triés par t */
};

struct Lecture {
    std::optional<Plan> plan;
    std::string         erreur; /* "ligne N : ..." ou "plan N introuvable" */
};

/* Lit le plan numéro `numero` du texte. Le reste du fichier n'est pas vérifié. */
[[nodiscard]] Lecture lirePlan(std::istream& texte, int numero);

} /* namespace artouste::app::tournage */

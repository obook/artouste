/*
 * ApplicationMenuEntrees.hpp
 * Lecture des entrées du menu de démarrage : clavier et première manette.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#pragma once

struct GLFWwindow;

namespace artouste::app {

/* Touches et boutons du menu, à l'état brut (les fronts sont calculés par
   l'appelant). */
struct EntreesMenu {
    bool haut    = false;
    bool bas     = false;
    bool gauche  = false;
    bool droite  = false;
    bool valider = false;
    bool turbine = false;
    bool demo    = false;
    bool quitter = false;
    bool boutonA = false; /* A de la manette seul, sans la touche Entrée */
    bool boutonB = false; /* B seul, sans la touche Échap */
};

[[nodiscard]] EntreesMenu lireEntreesMenu(GLFWwindow* fenetre);

/* Vrai à l'image où l'entrée vient de s'enfoncer. Met "precedent" à jour. */
[[nodiscard]] inline bool frontMenu(bool actuel, bool& precedent) {
    const bool debut = actuel && !precedent;
    precedent        = actuel;
    return debut;
}

/* Entrées tenues au changement d'écran : à reprendre comme état précédent, sinon
   un bouton encore enfoncé compterait comme un nouvel appui. */
[[nodiscard]] EntreesMenu rearmerEntreesMenu(GLFWwindow* fenetre);

} /* namespace artouste::app */

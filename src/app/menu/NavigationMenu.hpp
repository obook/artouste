/*
 * NavigationMenu.hpp
 * Parcours des boutons d'un écran du menu, à la manette ou aux flèches.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include <vector>

namespace artouste::app {

inline constexpr int AUCUN_BOUTON = -1;

/* Bouton suivant dans le sens donné (-1 ou +1), en boucle et sans s'arrêter sur
   un bouton grisé. AUCUN_BOUTON s'ils le sont tous. */
[[nodiscard]] int boutonVoisin(int actuel, int sens, const std::vector<bool>& actifs);

} /* namespace artouste::app */

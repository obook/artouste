/*
 * NavigationMenu.cpp
 * Parcours des boutons d'un écran du menu.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/menu/NavigationMenu.hpp"

#include <cstddef>

namespace artouste::app {

int boutonVoisin(int actuel, int sens, const std::vector<bool>& actifs) {
    const int nb = static_cast<int>(actifs.size());
    /* Sans bouton surligné, on part juste avant le premier ou après le dernier. */
    int i = (actuel == AUCUN_BOUTON) ? (sens > 0 ? -1 : nb) : actuel;
    for (int essai = 0; essai < nb; ++essai) {
        i = (i + sens + nb) % nb;
        if (actifs[static_cast<std::size_t>(i)]) {
            return i;
        }
    }
    return AUCUN_BOUTON;
}

} /* namespace artouste::app */

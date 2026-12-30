/*
 * BoutonMenu.hpp
 * Affichage commun aux écrans du menu : bouton surligné et capture d'image.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include <imgui.h>

namespace artouste::app {

/* Bouton ImGui, surligné quand la manette ou les flèches le visent. Vrai au clic. */
[[nodiscard]] bool boutonSurligne(const char* libelle, const ImVec2& taille, bool vise);

/* Si la variable d'environnement donne un chemin, y enregistre l'image affichée
   (PNG) à la troisième image, ou à celle d'ARTOUSTE_SHOT_IMAGE, et rend vrai :
   l'écran se ferme alors. À appeler avant l'échange des tampons. "images" est le compteur de l'appelant. */
[[nodiscard]] bool capturerEcranMenu(const char* variable, int largeur, int hauteur, int& images);

} /* namespace artouste::app */

/*
 * EcranCartesInterne.hpp
 * Ce que les blocs d'affichage du gestionnaire de cartes se passent entre eux.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#pragma once

#include "app/menu/cartes/EcranCartes.hpp"
#include "ui/HudWidgets.hpp"

#include <imgui.h>

namespace artouste::app::ecran_cartes {

/* Largeur commune des boutons, à l'échelle du HUD. */
[[nodiscard]] inline ImVec2 bouton(float largeur) {
    return ImVec2(ui::hud_widgets::sc(largeur), 0.0f);
}

/* Bouton de l'écran, accessible à la souris et à la manette. Vrai s'il est
   activé. Défini dans EcranCartesManette.cpp, comme les deux suivantes. */
[[nodiscard]] bool boutonCarte(Etat& etat, const char* libelle, float largeur,
                               bool actif = true);

/* À appeler avant et après le dessin des boutons d'un bloc. ouvrirBloc rend vrai
   si le bloc vient de changer, fermerBloc place alors le surlignage. */
[[nodiscard]] bool ouvrirBloc(Etat& etat, Bloc bloc);
void               fermerBloc(Etat& etat, bool nouveau);

/* Annonce avant fabrication, image ou relief selon surRelief : place occupée,
   volume, durée probable. Défini dans EcranCartesAnnonce.cpp. */
void dessinerAnnonce(Etat& etat);

/* Réglages de la carte, puis les actions qui touchent au disque et la sortie.
   Définis dans EcranCartesBoutons.cpp. */
void dessinerReglages(Etat& etat);
void dessinerBoutonsDisque(Etat& etat);

} /* namespace artouste::app::ecran_cartes */

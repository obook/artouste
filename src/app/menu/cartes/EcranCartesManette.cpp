/*
 * EcranCartesManette.cpp
 * Le gestionnaire de cartes à la manette : haut et bas choisissent la carte,
 * gauche et droite un bouton, A l'active, B fait ce que fait Échap.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/menu/cartes/EcranCartesInterne.hpp"

#include "app/menu/BoutonMenu.hpp"
#include "app/menu/NavigationMenu.hpp"
#include "input/Gamepad.hpp"

#include <imgui.h>

namespace artouste::app::ecran_cartes {

void amorcerManette(Etat& etat) {
    etat.manette.precedentes = lireManetteMenu();
    etat.manette.surligne    = input::Gamepad::isPresent();
}

AppuisManette traiterManette(Etat& etat) {
    Manette&          m      = etat.manette;
    const EntreesMenu e      = lireManetteMenu();
    const bool        gauche = frontMenu(e.gauche, m.precedentes.gauche);
    const bool        droite = frontMenu(e.droite, m.precedentes.droite);
    const bool        a      = frontMenu(e.valider, m.precedentes.valider);

    AppuisManette appuis;
    appuis.haut   = frontMenu(e.haut, m.precedentes.haut);
    appuis.bas    = frontMenu(e.bas, m.precedentes.bas);
    appuis.retour = frontMenu(e.quitter, m.precedentes.quitter);

    /* Bouton invisible : le premier appui le montre, il n'active rien. */
    m.activer = a && m.surligne;
    if (m.surligne && (gauche || droite)) {
        m.bouton = boutonVoisin(m.bouton, droite ? +1 : -1, m.actifs);
    }
    if (gauche || droite || a || appuis.haut || appuis.bas) {
        m.surligne = true;
    }
    return appuis;
}

bool boutonCarte(Etat& etat, const char* libelle, float largeur, bool actif) {
    Manette&   m    = etat.manette;
    const bool vise = actif && m.surligne && m.bouton == static_cast<int>(m.actifs.size());
    m.actifs.push_back(actif);
    ImGui::BeginDisabled(!actif);
    const bool clic = boutonSurligne(libelle, bouton(largeur), vise);
    ImGui::EndDisabled();
    return clic || (vise && m.activer);
}

bool ouvrirBloc(Etat& etat, Bloc bloc) {
    Manette&   m       = etat.manette;
    const bool nouveau = m.bloc != bloc;
    m.actifs.clear();
    if (nouveau) {
        m.bloc    = bloc;
        m.activer = false; /* le A qui a ouvert ce bloc ne valide rien dedans */
        /* Fabrication en cours : rien de surligné, un double appui sur "Lancer"
           l'arrêterait aussitôt. */
        m.bouton = (bloc == Bloc::EnCours) ? AUCUN_BOUTON : 0;
    }
    return nouveau;
}

void fermerBloc(Etat& etat, bool nouveau) {
    Manette& m = etat.manette;
    /* Une confirmation s'ouvre sur son dernier bouton, Annuler ou Renoncer. */
    if (nouveau && (m.bloc == Bloc::Annonce || m.bloc == Bloc::Suppression)) {
        m.bouton = static_cast<int>(m.actifs.size()) - 1;
    }
    if (m.bouton >= static_cast<int>(m.actifs.size())) {
        m.bouton = 0;
    }
    if (m.bouton != AUCUN_BOUTON && !m.actifs.empty() &&
        !m.actifs[static_cast<std::size_t>(m.bouton)]) {
        m.bouton = boutonVoisin(m.bouton, +1, m.actifs);
    }
}

} /* namespace artouste::app::ecran_cartes */

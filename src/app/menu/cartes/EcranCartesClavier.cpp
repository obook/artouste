/*
 * EcranCartesClavier.cpp
 * Touches du gestionnaire de cartes (voir EcranCartes.hpp). La manette est lue
 * dans EcranCartesManette.cpp.
 *
 * Le curseur est masqué en plein écran : tout doit être atteignable au
 * clavier. Entrée lance puis confirme, Échap annule puis ferme. Pas de F pour
 * "fabriquer" : elle bascule le plein écran partout dans le jeu.
 *
 * Le relief double les deux actions d'image : L pour le fabriquer, Maj+Suppr
 * pour le supprimer.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "app/menu/cartes/EcranCartes.hpp"

#include "app/cartes/FabriqueRelief.hpp"
#include "app/menu/cartes/EcranCartesRegles.hpp"
#include "input/Keyboard.hpp"

#include <GLFW/glfw3.h>

#include <algorithm>

namespace artouste::app::ecran_cartes {

namespace {

[[nodiscard]] Fronts lireTouches(GLFWwindow* fenetre) {
    const auto touche = [&](int code) { return glfwGetKey(fenetre, code) == GLFW_PRESS; };
    /* GLFW_KEY_A désigne une POSITION, celle qui écrit "q" en AZERTY. */
    const auto lettre = [&](char c) { return touche(input::toucheImprimant(c)); };

    Fronts t;
    t.haut      = touche(GLFW_KEY_UP);
    t.bas       = touche(GLFW_KEY_DOWN);
    t.retour    = touche(GLFW_KEY_ESCAPE);
    t.valider   = touche(GLFW_KEY_ENTER) || touche(GLFW_KEY_KP_ENTER);
    t.supprimer = touche(GLFW_KEY_DELETE);
    t.arbres    = lettre('a');
    t.batiments = lettre('b');
    t.tuiles    = lettre('t');
    t.rendre    = lettre('r');
    t.relief    = lettre('l');
    return t;
}

} /* namespace */

void amorcerEntrees(GLFWwindow* fenetre, Etat& etat) {
    glfwPollEvents();
    etat.fronts = lireTouches(fenetre);
    amorcerManette(etat);
}

void traiterEntrees(GLFWwindow* fenetre, Etat& etat) {
    const Fronts t = lireTouches(fenetre);
    /* Maj enfoncée : la suppression porte sur le relief, pas sur l'image. */
    const bool maj = glfwGetKey(fenetre, GLFW_KEY_LEFT_SHIFT) == GLFW_PRESS ||
                     glfwGetKey(fenetre, GLFW_KEY_RIGHT_SHIFT) == GLFW_PRESS;

    const bool clavierHaut    = frontMenu(t.haut, etat.fronts.haut);
    const bool clavierBas     = frontMenu(t.bas, etat.fronts.bas);
    const bool clavierRetour  = frontMenu(t.retour, etat.fronts.retour);
    const bool frontValider   = frontMenu(t.valider, etat.fronts.valider);
    const bool frontSupprimer = frontMenu(t.supprimer, etat.fronts.supprimer);
    const bool frontArbres    = frontMenu(t.arbres, etat.fronts.arbres);
    const bool frontBatiments = frontMenu(t.batiments, etat.fronts.batiments);
    const bool frontTuiles    = frontMenu(t.tuiles, etat.fronts.tuiles);
    const bool frontRendre    = frontMenu(t.rendre, etat.fronts.rendre);
    const bool frontRelief    = frontMenu(t.relief, etat.fronts.relief);

    const AppuisManette manette = traiterManette(etat);
    const bool          frontHaut   = clavierHaut || manette.haut;
    const bool          frontBas    = clavierBas || manette.bas;
    const bool          frontRetour = clavierRetour || manette.retour;

    /* "Annuler" est surligné à la manette : un premier Entrée efface le surlignage
       sans confirmer, sinon il ferait le contraire de ce qui est affiché. */
    const bool confirmation   = etat.aFabriquer >= 0 || etat.aSupprimer >= 0;
    const bool entreeAmbigue = frontValider && confirmation && etat.manette.surligne;

    /* Clavier ou souris : le surlignage de la manette s'efface. */
    if (clavierHaut || clavierBas || frontValider || frontSupprimer || frontRelief ||
        glfwGetMouseButton(fenetre, GLFW_MOUSE_BUTTON_LEFT) == GLFW_PRESS) {
        etat.manette.surligne = false;
        etat.manette.activer  = false;
    }

    cartes::EtatCarte& courante = etat.courante();

    if (etat.fabrique.enCours()) {
        /* Pendant la fabrication, la seule décision possible est de l'arrêter. */
        if (frontRetour) {
            etat.fabrique.annuler();
        }
        return;
    }

    if (etat.fabrique.avancement().termine) {
        /* Les deux touches ferment le compte rendu ; le disque a changé. */
        if (frontRetour || frontValider) {
            etat.fabrique.oublier();
            etat.refaireInventaire    = true;
            etat.inventaireCarteSeule = true;
        }
        return;
    }

    if (confirmation) {
        /* Une confirmation attend : Entrée confirme, Échap renonce. */
        if (entreeAmbigue) {
            return;
        }
        if (frontValider && etat.aFabriquer >= 0) {
            /* Rien à lancer sur une estimation invalide : le bouton de l'écran
               reste caché dans ce cas, la touche doit faire de même. */
            if (etat.estimation.valide) {
                lancerFabrication(etat);
            }
            etat.aFabriquer = -1;
        } else if (frontValider && etat.aSupprimer >= 0) {
            supprimerTuiles(etat);
            etat.aSupprimer = -1;
        } else if (frontRetour) {
            etat.aFabriquer = -1;
            etat.aSupprimer = -1;
        }
        return;
    }

    if (frontHaut && etat.selection > 0) {
        --etat.selection;
    }
    if (frontBas && etat.selection + 1 < etat.cartes.size()) {
        ++etat.selection;
    }
    if (frontRetour) {
        etat.fini = true;
    }
    /* Entrée ouvre l'annonce, jamais le téléchargement. Une carte qui n'a rien
       à y gagner ne s'ouvre pas. */
    if (frontValider && cartes::reseauDisponible() &&
        (courante.interet.vaut || courante.tuilesInachevees)) {
        etat.surRelief  = false;
        etat.estimation = cartes::estimer(courante.dossier, finesseAFabriquer(courante));
        etat.aFabriquer = static_cast<int>(etat.selection);
    }
    /* L comme relief : toute carte peut en recevoir, il n'y a pas d'intérêt à
       mesurer comme pour l'image. */
    if (frontRelief && cartes::reseauDisponible()) {
        etat.surRelief  = true;
        etat.estimation = cartes::estimerRelief(courante.dossier);
        etat.aFabriquer = static_cast<int>(etat.selection);
    }
    if (frontSupprimer && (maj ? courante.octetsRelief > 0 : courante.octetsTuiles > 0)) {
        etat.surRelief  = maj;
        etat.aSupprimer = static_cast<int>(etat.selection);
    }
    if (frontArbres) {
        courante.arbres       = !courante.arbres;
        courante.arbresDefini = true;
        ecrireOptions(courante);
    }
    if (frontBatiments) {
        courante.batiments       = !courante.batiments;
        courante.batimentsDefini = true;
        ecrireOptions(courante);
    }
    if (frontRendre) {
        rendreAuDefaut(courante, etat.arbresGeneral);
    }
    /* Sans tuiles, la touche écrirait une option sans effet. */
    if (frontTuiles && courante.octetsTuiles > 0) {
        courante.tuiles        = !courante.tuiles;
        courante.tuilesDefinie = true;
        ecrireOptions(courante);
    }
}

} /* namespace artouste::app::ecran_cartes */

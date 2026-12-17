/*
 * Turbine.hpp
 * Turbine Artouste de l'Alouette II, modélisée comme une petite machine à états.
 * Le démarrage se fait en trois temps :
 *   1. la turbine (générateur) monte seule au ralenti accéléré ; le rotor reste
 *      immobile, les pales ne tournent pas ;
 *   2. elle y reste quelques secondes, frein rotor encore serré : c'est le temps
 *      que prend le pilote avant de lâcher le frein ;
 *   3. le frein lâché, le rotor rejoint le régime de la turbine, puis les deux
 *      montent ensemble jusqu'au régime de vol.
 * Le lâcher du frein lui-même n'est pas une commande du joueur : il est simulé
 * par le délai de l'étape 2.
 * On suit donc deux régimes distincts, chacun dans [0, 1] :
 *   - le régime turbine, qui pilote le son (sifflement de montée en régime) ;
 *   - le régime rotor, qui pilote la portance (le modèle de vol le multiplie à
 *     la poussée et à l'anti-couple) et l'animation des pales.
 * Tant que la turbine n'est pas lancée, le rotor reste à l'arrêt : pas de
 * portance, pas de pales qui tournent.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "physics/constants.hpp"

namespace artouste::physics {

class Turbine {
public:
    /* Les états du cycle. Le démarrage passe par Demarrage (la turbine monte),
     * Attente (ralenti accéléré, frein rotor encore serré) puis Embrayage (le
     * rotor rejoint la turbine, puis montée commune) avant le plein régime. */
    enum class State { Arret, Demarrage, Attente, Embrayage, Regime, Extinction };

    /* Lance le démarrage si la turbine est coupée, sinon entame l'extinction.
     * Pendant une transition, bascule simplement vers l'autre sens. */
    void toggle() noexcept;

    /* Avance d'un pas de temps : fait évoluer les régimes selon l'état courant.
     * t4CibleC est la température de tuyère visée au plein régime, en degrés
     * Celsius : l'appelant la calcule d'après la loi pas/température du manuel
     * (voir T4_LOI_* et FlightModel), transitoire compris. Pendant la montée en
     * régime, la cible est proportionnelle au régime turbine. */
    /* 'pasDeg' est le pas collectif courant, c'est-à-dire la charge que les
     * pales opposent à la turbine : c'est lui qui fait fléchir le régime (voir
     * DROOP_*). Sa valeur par défaut est le pas de sustentation, donc aucun
     * droop : de quoi appeler update sans se soucier de la charge quand seule la
     * séquence de démarrage intéresse. */
    void update(float dt, float t4CibleC, float pasDeg = DROOP_PAS_REF_DEG) noexcept;

    /* Met directement la turbine et le rotor en régime établi (100 %). Utile pour
     * les tests et pour un éventuel démarrage immédiat. */
    void forceRunning() noexcept;

    /* --- Forme des régimes, exposée pour être vérifiable -----------------------
     * Chaque couple (regime, progres) est une bijection (la montée s'arrête à
     * RALENTI_ACCELERE, les autres couvrent [0, 1]) : regime donne
     * le régime atteint après une fraction 'p' du temps de la phase, progres
     * fait le chemin inverse. C'est ce retour en arrière qui permet de couper
     * une turbine en pleine montée, ou de la relancer en pleine extinction, sans
     * mémoriser autre chose que le régime lui-même. */
    [[nodiscard]] static float regimeMontee(float p) noexcept;
    [[nodiscard]] static float progresMontee(float regime) noexcept;
    [[nodiscard]] static float regimeEmbrayage(float p) noexcept;
    [[nodiscard]] static float progresEmbrayage(float regime) noexcept;
    [[nodiscard]] static float regimeExtinction(float p) noexcept;
    [[nodiscard]] static float progresExtinction(float regime) noexcept;

    /* Lance un démarrage rapide (mode démo) : mêmes étapes que le démarrage normal,
     * mais avec des durées raccourcies (voir les constantes DEMO_*). Sans effet si
     * la turbine n'est pas à l'arrêt (ou en extinction). */
    void startFast() noexcept;

    /* Coupe instantanément la turbine et le rotor (état Arrêt, régimes à zéro).
     * Sert à remettre la démo à froid avant de rejouer le démarrage rapide. */
    void stopNow() noexcept;

    /* Verrou d'engagement du rotor : tant qu'il est posé, le frein rotor reste serré
     * (état Attente) même le délai écoulé. Sert à attendre l'autorisation radio de la
     * tour (fin du message) avant de lâcher le rotor. */
    void setRotorHold(bool hold) noexcept { m_rotorHold = hold; }

    /* Régime du rotor [0, 1] : portance et rotation des pales. */
    [[nodiscard]] float rotorFraction() const noexcept { return m_rotor; }

    /* Démarrage rapide en cours (mode démo). */
    [[nodiscard]] bool fastStart() const noexcept { return m_fastStart; }

    /* Régime de la turbine [0, 1] : sert au son (sifflement de la turbine). */
    [[nodiscard]] float turbineFraction() const noexcept { return m_turbine; }

    /* Température de la tuyère (gaz d'échappement, T4), en degrés Celsius. */
    [[nodiscard]] float exhaustTempC() const noexcept { return m_exhaustC; }

    [[nodiscard]] State state() const noexcept { return m_state; }

    /* Frein rotor serré : à l'arrêt, pendant la mise en route de la turbine et
     * jusqu'au lâcher (états Arret, Demarrage, Attente), et à l'extinction dès
     * que le rotor passe sous ROTOR_BRAKE_FRACTION. Lâché, le rotor s'embraye
     * ou tourne librement. Sert à la poignée de frein de la planche. */
    [[nodiscard]] bool freinRotorSerre() const noexcept {
        return m_state == State::Arret || m_state == State::Demarrage ||
               m_state == State::Attente ||
               (m_state == State::Extinction && m_rotor < ROTOR_BRAKE_FRACTION);
    }

    /* Rotor entraîné (au moins en partie) : permet de savoir si un décollage est
     * possible. */
    [[nodiscard]] bool turning() const noexcept { return m_rotor > 0.0f; }

    /* Libellé court pour le HUD, en français. */
    [[nodiscard]] const char* label() const noexcept;

private:
    State m_state   = State::Arret;
    float m_turbine = 0.0f;  /* régime turbine [0, 1] */
    float m_rotor   = 0.0f;  /* régime rotor   [0, 1] */
    bool  m_fastStart  = false;  /* démarrage rapide en cours (mode démo) */
    float m_brakeTimer = 0.0f;  /* s écoulées en Attente, frein rotor serré */
    bool  m_rotorHold  = false; /* maintien du frein rotor (attente autorisation radio) */
    /* Avancement dans la phase en cours, de 0 à 1, pour la turbine et pour le
       rotor. On le MÉMORISE au lieu de le relire du régime à chaque pas : les
       courbes s'aplatissent en approchant du but, si bien qu'y lire une
       progression y devient trop sensible et la montée n'atteignait jamais tout
       à fait son terme. L'inversion ne sert donc qu'une fois, au changement de
       phase, là où la courbe a encore de la pente. */
    /* Pas collectif filtré : ce que le régulateur a EU LE TEMPS de suivre.
       L'écart avec le pas réel est le creux transitoire du droop. */
    float m_pasLisse = DROOP_PAS_REF_DEG;
    float m_progresTurbine = 0.0f;
    float m_progresRotor   = 0.0f;
    /* Horloge du battement de régime établi, remise à zéro à chaque coupure
       pour qu'une machine relancée ne reprenne pas la respiration de la
       précédente au même endroit. */
    float m_regimeS  = 0.0f;
    float m_exhaustC = EXHAUST_TEMP_AMBIENT_C;  /* température tuyère, degrés Celsius */
    float m_residuC  = EXHAUST_TEMP_AMBIENT_C;  /* chaleur du métal autour de la sonde :
                                                   cible de la tuyère une fois coupée */
};

}  /* namespace artouste::physics */

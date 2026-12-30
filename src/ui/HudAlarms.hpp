/*
 * HudAlarms.hpp
 * États d'alarme des paramètres surveillés du HUD (vert = normal, jaune =
 * surveiller, rouge = limite franchie), partagés entre les deux affichages :
 * LED des cadrans du Super HUD (HudOverlay.cpp) et couleur des lignes de texte
 * du HUD 4 coins (Hud.cpp). Les seuils s'appuient sur les constantes physiques.
 *
 * Auteur : O. Booklage
 * Date : juillet 2026
 * Licence : GPL v2
 */

#pragma once

#include "physics/constants.hpp"
#include "ui/Hud.hpp"
#include "ui/HudWidgets.hpp"

#include <cstring>

namespace artouste::ui::hud_widgets {

/* Régime rotor : autour de la bande nominale 340-380 tr/min du cadran. Alarme
 * inhibée (LED éteinte, texte vert) tant que le rotor n'a pas atteint son régime
 * depuis le dernier lancement de la turbine : pendant le démarrage et
 * l'extinction, un NR bas est normal. Clignotante pendant la montée en régime du
 * rotor (embrayage, juste après le lâcher du frein), plutôt qu'éteinte. */
inline GaugeLed alarmeNr(const HudData& d) noexcept {
    if (!d.rotorLedArmed) {
        if (d.rotorSpoolingUp) {  /* embrayage en cours : clignote plutôt que de rester éteinte */
            return d.alarmBlinkOn ? GaugeLed::Green : GaugeLed::Off;
        }
        return GaugeLed::Off;
    }
    if (d.rotorRpm < 320.0f || d.rotorRpm > 400.0f) {
        return GaugeLed::Red;
    }
    if (d.rotorRpm < 340.0f || d.rotorRpm > 380.0f) {
        return GaugeLed::Yellow;
    }
    return GaugeLed::Green;
}

/* Tolérance au battement du régulateur. Le régime nominal (34 000 tr/min) est le
 * HAUT de la bande verte du cadran, et une turbine régulée respire autour de son
 * nominal (voir physics::BATTEMENT_REGIME, +-0,40 %, soit +-136 tr/min ici) :
 * sans marge, la LED virait au jaune à chaque inspiration et clignotait en
 * permanence au régime établi. La marge couvre le battement avec de la réserve,
 * tout en restant bien en deçà d'un vrai surrégime. */
inline constexpr float TURBINE_RPM_NOMINAL   = 34000.0f;
inline constexpr float TURBINE_RPM_TOLERANCE = 250.0f;  /* environ 0,7 % */

/* Régime turbine : verte dans la bande nominale du cadran (33 000-34 000 tr/min,
 * battement du régulateur compris), clignotante pendant la montée en régime
 * (démarrage), éteinte à l'arrêt complet et pendant l'extinction (un régime bas y
 * est normal mais ne monte pas), jaune puis rouge au-dessus (surrégime, théorique
 * avec la régulation actuelle).
 * Sert surtout d'indicateur "turbine prête" pendant la séquence de démarrage. */
inline GaugeLed alarmeTurbine(const HudData& d) noexcept {
    if (d.turbineRpm > 34500.0f + TURBINE_RPM_TOLERANCE) {
        return GaugeLed::Red;
    }
    if (d.turbineRpm > TURBINE_RPM_NOMINAL + TURBINE_RPM_TOLERANCE) {
        return GaugeLed::Yellow;
    }
    if (d.turbineRpm >= 33000.0f) {
        return GaugeLed::Green;
    }
    if (d.turbineEtabli) {
        /* Sous-régime turbine établie : le régulateur n'a pas suivi la charge
           (droop transitoire sur une action franche au collectif). C'est une
           alerte, pas une extinction -- éteindre le voyant se lirait comme une
           turbine coupée alors qu'elle peine. */
        return GaugeLed::Yellow;
    }
    if (d.turbineSpoolingUp) {  /* montée en régime : clignote plutôt que de rester éteinte */
        return d.alarmBlinkOn ? GaugeLed::Green : GaugeLed::Off;
    }
    return GaugeLed::Off;
}

/* Vitesse : sur la VNE réelle du moment, qui décroît avec l'altitude (le cadran
 * IAS, lui, garde une bande fixe). Jaune à partir de 95 % de la VNE : en altitude la
 * VNE est déjà basse (par ex. ~176 km/h à 1700 m), et la vitesse de croisière normale
 * s'en approche ; à 90 %, le jaune se déclenchait dès ~160 km/h, une vitesse pourtant
 * ordinaire (aiguille encore sous la bande verte du cadran). On réserve donc le jaune
 * aux 5 derniers pour cent avant VNE, pour un vrai "surveiller, proche de la limite". */
inline GaugeLed alarmeIas(const HudData& d) noexcept {
    if (d.turbineRpm <= 0.0f) {  /* turbine à l'arrêt : voyant éteint, pas de survol à surveiller */
        return GaugeLed::Off;
    }
    const float vneKmh = physics::vneAtAltitudeMs(d.altitudeM) * 3.6f;
    if (d.airspeedKmh > vneKmh) {
        return GaugeLed::Red;
    }
    if (d.airspeedKmh > 0.95f * vneKmh) {
        return GaugeLed::Yellow;
    }
    return GaugeLed::Green;
}

/* Température tuyère (T4) : seuils du manuel (surveiller / limite continue). */
inline GaugeLed alarmeTmp(const HudData& d) noexcept {
    if (d.turbineRpm <= 0.0f) {  /* turbine à l'arrêt : voyant éteint, même si la
                                    tuyère garde un peu de chaleur résiduelle */
        return GaugeLed::Off;
    }
    if (d.exhaustTempC > physics::EXHAUST_TEMP_MAXI_C) {
        return GaugeLed::Red;
    }
    if (d.exhaustTempC > physics::EXHAUST_TEMP_WARN_C) {
        return GaugeLed::Yellow;
    }
    return GaugeLed::Green;
}

/* Taux de descente : reprend l'alerte "façon GPWS" déjà calculée dans fillHud
 * (descente rapide à faible hauteur sol, voir ApplicationHud.cpp) plutôt que de
 * refixer un second seuil ici. Même comportement que les autres cadrans : verte
 * tant que la turbine tourne (état normal), éteinte à l'arrêt comme le reste de
 * la planche hors tension, rouge en cas d'alerte. */
inline GaugeLed alarmeVario(const HudData& d) noexcept {
    if (d.turbineRpm <= 0.0f) {  /* turbine à l'arrêt : voyant éteint, comme le reste
                                    de la planche hors tension */
        return GaugeLed::Off;
    }
    return d.sinkRateAlert ? GaugeLed::Red : GaugeLed::Green;
}

/* Carburant : jaune dès que la lampe de la jauge s'allume, rouge sous le repère
 * de carburant inutilisable. */
inline GaugeLed alarmeCarb(const HudData& d) noexcept {
    /* Réservoir vide : rouge en toutes circonstances, turbine arrêtée comprise.
     * C'est la seule alarme qui survit à l'extinction, et pour cause : la panne
     * sèche EST la raison de cet arrêt. L'éteindre avec le reste de la planche
     * effacerait l'explication au moment précis où le pilote la cherche, en le
     * laissant devant des cadrans muets. */
    if (d.fuelLiters <= 0.0f) {
        return GaugeLed::Red;
    }
    if (d.turbineRpm <= 0.0f) {  /* turbine à l'arrêt : voyant éteint, comme le reste
                                    de la planche hors tension */
        return GaugeLed::Off;
    }
    if (d.fuelLiters < physics::FUEL_LOW_L) {
        return GaugeLed::Red;
    }
    if (d.fuelLiters < physics::FUEL_CAUTION_L) {
        return GaugeLed::Yellow;
    }
    return GaugeLed::Green;
}

/* Fluidité : jaune sous 30 images par seconde, rouge sous 20. */
inline GaugeLed alarmeFps(const HudData& d) noexcept {
    return d.fps < 20.0f ? GaugeLed::Red : (d.fps < 30.0f ? GaugeLed::Yellow : GaugeLed::Green);
}

/* Carte graphique : rouge si le processeur fait tout le rendu, jaune si une carte
   dédiée est là mais inutilisée. */
inline GaugeLed alarmeGpu(const HudData& d) noexcept {
    if (d.gpuNom != nullptr && std::strcmp(d.gpuNom, "LOGICIEL") == 0) {
        return GaugeLed::Red;
    }
    return d.gpuIntegre ? GaugeLed::Yellow : GaugeLed::Green;
}

}  /* namespace artouste::ui::hud_widgets */

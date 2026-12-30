/*
 * PlancheBord.hpp
 * Cadrans dessinés de la planche, sur les deux postes (3dexport et modèle
 * libre) : l'état que lisent leurs aiguilles et les échelles qui changent une
 * valeur en angle. Les faces sont dessinées avec les mêmes échelles (FACES,
 * tools/modele/interieur_4096.py) : modifier les deux ensemble.
 *
 * Auteur : O. Booklage
 * Date : novembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

#include <cassert>
#include <cmath>

namespace artouste::render {

/* Ce que montrent les cadrans dessinés, rempli à chaque image par
   l'application (voir Application::renderScene). */
struct EtatPlanche {
    float heure      = 10.0f;   /* heure du jeu, en heures décimales */
    float turbineTpm = 0.0f;    /* régime turbine, tr/min */
    float rotorTpm   = 0.0f;    /* régime rotor, tr/min */
    float tuyereC    = 15.0f;   /* température tuyère (T4), °C */
    float pasDeg     = 0.0f;    /* pas collectif, degrés de pale */
    float carburantL = 0.0f;    /* carburant, litres */
    float volts      = 24.0f;   /* tension du réseau de bord */
    float huileC     = 15.0f;   /* température d'huile moteur, °C */
    float huileBar   = 0.0f;    /* pression d'huile moteur, hpz (bar) */
    float servoBar   = 0.0f;    /* pression des servocommandes, bar */
    float capDeg     = 0.0f;    /* cap, degrés : 0 au nord, 90 à l'est */
    float virageDegS = 0.0f;    /* taux de virage, deg/s, positif à droite */
    float billeG     = 0.0f;    /* bille : force latérale en g, positif à droite */
    float airC       = 15.0f;   /* température extérieure, °C */
    /* Voyants de la console, sous la planche (repères du manuel). */
    bool voyantRelais      = false;  /* relais démarreur (17), rouge */
    bool voyantDemarreur   = false;  /* démarreur en marche (19), vert */
    bool voyantMicropompe  = false;  /* micropompe carburant (20), ambre */
    bool voyantGeneratrice = false;  /* génératrice hors ligne (48), rouge */
    bool voyantHuileBtp    = false;  /* pression huile boîte de transmission (6), rouge */
    bool voyantPressionCarb = false;  /* pression carburant (9), ambre */
    bool voyantDebitMaxi    = false;  /* débit carburant maximal (39), rouge */
    bool voyantBasCarburant = false;  /* bas niveau, dans la jauge (47), rouge */
    /* Poignée de frein rotor (12) : 1 tirée (frein serré), 0 rentrée. */
    float freinRotor = 1.0f;
    /* Antenne avant : flèche de sa pointe, en mètres (x de côté, y vers le nez). */
    vec2 antenne{0.0f};
    /* Fil de laine au bout de la tige : sa direction, repère du corps (FilLaine.hpp). */
    vec3 fil{0.0f, -1.0f, 0.0f};
};

/* Échelle d'un cadran : angle de la valeur 'vmin' en degrés depuis midi,
   sens horaire vu du pilote, étendue jusqu'à 'vmax' (négative : sens
   inverse). */
struct Echelle {
    float debut;
    float etendue;
    float vmin;
    float vmax;
};

/* Angle de l'aiguille pour la valeur 'v', en butée hors de l'échelle. */
inline float angleSur(const Echelle& e, float v) {
    const float t = glm::clamp((v - e.vmin) / (e.vmax - e.vmin), 0.0f, 1.0f);
    return e.debut + e.etendue * t;
}

/* Unité triple : tuyère sur l'arc du haut, autour du centre ; huile sur deux
   petits arcs autour d'un pivot bas, température à gauche, pression à droite. */
inline constexpr Echelle ECHELLE_TUYERE{-65.0f, 130.0f, 0.0f, 800.0f};      /* °C */
inline constexpr Echelle ECHELLE_HUILE_C{-100.0f, 85.0f, 0.0f, 120.0f};     /* °C */
inline constexpr Echelle ECHELLE_VOLTS{-60.0f, 120.0f, 0.0f, 30.0f};        /* volts */
inline constexpr Echelle ECHELLE_SERVO{-135.0f, 270.0f, 0.0f, 40.0f};       /* bar */
/* Côté copilote, hors figure du manuel : bille-aiguille, repère du taux
   standard (3 deg/s) à 25 deg ; thermomètre extérieur. */
inline constexpr Echelle ECHELLE_VIRAGE{-50.0f, 100.0f, -6.0f, 6.0f};       /* deg/s */
inline constexpr Echelle ECHELLE_AIR{-135.0f, 270.0f, -30.0f, 50.0f};       /* °C */

/* Graduation d'un cadran : quelques valeurs croissantes et leur angle (depuis
   midi, sens horaire vu du pilote). Entre deux, l'angle est interpolé ; hors
   de la table, l'aiguille reste en butée. */
struct Graduation {
    int   n;
    float valeurs[8];
    float angles[8];
};

inline float angleSur(const Graduation& g, float v) {
    assert(g.n >= 1 && "graduation vide");
    if (v <= g.valeurs[0]) {
        return g.angles[0];
    }
    for (int i = 1; i < g.n; ++i) {
        if (v <= g.valeurs[i]) {
            const float t = (v - g.valeurs[i - 1]) / (g.valeurs[i] - g.valeurs[i - 1]);
            return g.angles[i - 1] + (g.angles[i] - g.angles[i - 1]) * t;
        }
    }
    return g.angles[g.n - 1];
}

/* Copie de GRADUATIONS (tools/modele/planche_se3130_donnees.py). */
inline constexpr Graduation GRAD_TURBINE_SE3130{
    5, {0.0f, 10000.0f, 20000.0f, 30000.0f, 40000.0f}, {-160.0f, -90.0f, 0.0f, 90.0f, 160.0f}};
inline constexpr Graduation GRAD_ROTOR_SE3130{
    7, {0.0f, 100.0f, 200.0f, 300.0f, 350.0f, 400.0f, 420.0f},
    {-150.0f, -90.0f, -7.0f, 70.0f, 109.0f, 143.0f, 155.0f}};
inline constexpr Graduation GRAD_ANEMOMETRE_SE3130{  /* km/h */
    6, {0.0f, 50.0f, 100.0f, 150.0f, 200.0f, 250.0f},
    {-180.0f, -154.0f, -82.0f, 3.0f, 78.0f, 147.0f}};
inline constexpr Graduation GRAD_VARIO_SE3130{  /* m/s, montée */
    6, {0.0f, 2.0f, 5.0f, 8.0f, 10.0f, 12.0f}, {-90.0f, -53.0f, -8.0f, 30.0f, 55.0f, 85.0f}};
inline constexpr Graduation GRAD_CARBURANT_SE3130{  /* litres */
    7, {0.0f, 100.0f, 200.0f, 300.0f, 400.0f, 500.0f, 580.0f},
    {-54.0f, -36.0f, -12.0f, 13.0f, 30.0f, 41.0f, 48.0f}};
inline constexpr Graduation GRAD_PAS_SE3130{2, {6.0f, 20.0f}, {-70.0f, 65.0f}};
inline constexpr Graduation GRAD_HUILE_BAR_SE3130{2, {0.0f, 6.0f}, {100.0f, 15.0f}};  /* hpz */

/* Pression d'huile moteur simulée en vol, hpz (dans le vert du manuel, 0,8 à 4). */
inline constexpr float HUILE_BAR_VOL = 3.0f;

/* Vario : zéro à 9 h, descente symétrique de la montée. */
inline float angleVario(float montee_ms) {
    const float a = angleSur(GRAD_VARIO_SE3130, std::fabs(montee_ms));
    return montee_ms < 0.0f ? -180.0f - a : a;
}

/* Altimètre : zéro en bas. */
inline float angleAltimetre(float altitudeM, float metresParTour) {
    return 180.0f + 360.0f * altitudeM / metresParTour;
}

/* Température de l'air à l'altitude 'altitudeM' (mètres), atmosphère type :
   15 °C au niveau de la mer, -6,5 °C par 1 000 m. La météo n'est pas simulée. */
inline float temperatureAir(float altitudeM) {
    return 15.0f - 0.0065f * altitudeM;
}

}  /* namespace artouste::render */

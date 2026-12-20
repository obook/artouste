/*
 * DemoPilot.hpp
 * Pilote automatique du mode démo : il joue tout seul une démonstration, puis boucle.
 * Mission : décollage du pad, puis survol d'une suite de points de passage, chacun à
 * sa propre altitude (par exemple le cap Ferret à 500 m puis Arcachon à 1000 m) ;
 * après le dernier point, retour au pad de départ et pose. Le démarrage et la montée
 * initiale sont scriptés ; ensuite un guidage proportionnel léger mène l'appareil vers
 * le point courant : il vise au cap, règle sa vitesse et sa hauteur d'après la distance
 * restante. Une fois assez proche d'un point, il vise le suivant ; après le dernier, il
 * ralentit et descend pour se poser au pad. La démo se relance une fois l'appareil
 * reposé sur son pad.
 *
 * Le pilote ne fait que produire des commandes : il ne touche ni à la physique ni à
 * la turbine. L'application applique ses commandes, change de vue et déclenche le
 * démarrage rapide de la turbine au lancement de la démo.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "physics/Controls.hpp"
#include "util/Math.hpp"

#include <cstddef>
#include <functional>
#include <vector>

namespace artouste::app {

class DemoPilot {
public:
    /* Un point de passage : un lieu à survoler (coordonnées monde) et la hauteur de
       survol visée à cet endroit (m). */
    struct Waypoint {
        vec3  point{0.0f};
        float altitude = 0.0f;
    };

    /* Ce que la démo demande à l'application à chaque image. */
    struct Output {
        physics::Controls controls;            /* commandes à appliquer à l'appareil */
        int               viewMode   = 2;      /* vue souhaitée (0 poursuite, 1 cockpit, 2 orbite, 3 orbite solaire, 4 sol) */
        int               hudStyle   = 0;      /* HUD souhaité (0 aucun, 1 complet, 2 quatre coins) */
        bool              cutTurbine = false;  /* couper la turbine (une fois posé) */
        bool              finished   = false;  /* séquence d'arrêt terminée : relancer la démo */
        float             rappelRoulis = 1.0f; /* part du rappel de roulis à garder (virages de croisière) */
    };

    /* (Re)lance la démo au temps zéro. returnPad est le pad de départ et d'arrivée (on
       décolle de là et on y revient se poser) ; route est la suite des points à survoler,
       dans l'ordre, chacun avec sa hauteur de survol. Tout en coordonnées monde (x est,
       z sud, y au sol). Si la route est vide, la démo se contente d'un décollage et d'une
       pose. */
    void start(const vec3& returnPad, const std::vector<Waypoint>& route) noexcept;

    /* Avance la démo d'un pas de temps et renvoie les commandes à appliquer.
       position et velocity sont l'état courant de l'appareil (repère monde) ; heading
       est le cap (lacet, rad) au sens de l'application (atan2(-forward.z, forward.x)) ;
       groundHeight est l'altitude du sol sous l'appareil ; rotorFraction est le régime
       du rotor [0, 1] : on attend qu'il soit plein avant de décoller ; sunElevation est
       la hauteur du soleil (composante y de sa direction, > 0 le jour) : la vue d'orbite
       solaire n'est proposée que de jour. */
    Output update(float dt, const vec3& position, const vec3& velocity, float heading,
                  float groundHeight, float rotorFraction, float sunElevation,
                  bool patinsPoses = true) noexcept;

    [[nodiscard]] bool active() const noexcept { return m_active; }

    /* Relief (altitude du sol en x, z) : le vrai départ le lit devant le pad pour
       choisir entre départ en translation et départ vertical. Sans lui, sol plat. */
    void setTerrain(std::function<float(float, float)> relief) { m_terrain = std::move(relief); }

    /* Vrai quand le relief devant le pad a imposé le départ vertical. */
    [[nodiscard]] bool departVertical() const noexcept { return m_departVertical; }

    /* Vrai quand la démo a fini ses points de passage et revient se poser au pad
       (phase d'approche / atterrissage). Faux pendant le décollage et la croisière. */
    [[nodiscard]] bool returning() const noexcept { return m_returning; }

    void stop() noexcept { m_active = false; }

private:
    /* Fait évoluer le collectif lissé vers la valeur visée à vitesse bornée, pour un
       maniement progressif du levier (décollage et manoeuvres en douceur). */
    float rampeCollectif(float cible, float dt) noexcept;

    /* Collectif pour tenir une hauteur visée, montée et descente bornées à vzMax,
       avec une intégrale qui rattrape l'effet de sol. */
    float collectifHauteur(float hauteurVisee, float agl, float vy, float vzMax, float dt) noexcept;

    /* Vrai départ (VRAI_DEPART) : envol, stationnaire et rotation. Rend vrai s'il a
       rempli out (la démo s'arrête là pour cette image). */
    bool departSurPlace(float dt, const vec3& position, const vec3& velocity, float heading,
                        float agl, Output& out) noexcept;

    enum class PhaseDepart { Choix, Envol, Stationnaire, Rotation, Translation, Montee, Fini };

    bool  m_active        = false;
    float m_elapsed       = 0.0f;   /* secondes écoulées depuis le début de la démo */
    float m_rotorReadyTime = -1.0f; /* instant (m_elapsed) où le rotor a atteint son régime, < 0 tant qu'on attend */
    bool  m_returning     = false;  /* étape : false = on enchaîne les points, true = retour au pad */
    std::size_t m_index   = 0;      /* indice du point de passage courant (tant qu'on n'est pas au retour) */
    float m_collective    = 0.0f;   /* collectif lissé (monte/descend progressivement) */
    bool  m_landed        = false;  /* posé sur le pad : on entame la séquence d'arrêt */
    float m_rappelRoulis  = 1.0f;   /* rappel de roulis courant, lissé (voir Output::rappelRoulis) */
    float m_tempsPose     = 0.0f;   /* s écoulées depuis m_landed */
    float m_tempsFinale   = 0.0f;   /* s passées à moins de DIST_POSE du pad, au retour */
    bool  m_turbineCut    = false;  /* la coupure de la turbine a déjà été demandée */
    float m_stoppedTime   = -1.0f;  /* instant (m_elapsed) où le rotor s'est arrêté, < 0 sinon */

    vec3                  m_returnPad{0.0f};  /* pad de départ et d'arrivée */
    std::vector<Waypoint> m_route;            /* points à survoler, dans l'ordre */
    bool                  m_transition = false; /* décollé du pad, vitesse pas encore acquise */

    std::function<float(float, float)> m_terrain;   /* relief, voir setTerrain */
    PhaseDepart m_phase          = PhaseDepart::Choix;
    bool        m_departVertical = false;
    float       m_debutPhase     = 0.0f;   /* m_elapsed au début de la phase de départ */
    float       m_envol          = -1.0f;  /* m_elapsed quand les patins quittent le sol */
    float       m_capDepart      = 0.0f;   /* cap tenu en stationnaire, puis consigne de rotation */
    float       m_capVise        = 0.0f;   /* cap vers le premier point */
    float       m_vitesseCap     = 0.0f;   /* vitesse de rotation commandée (rad/s) */
    float       m_trimCollectif  = 0.0f;   /* voir collectifHauteur */
    vec3        m_pointEnvol{0.0f};        /* mât au moment de l'envol : point tenu en stationnaire */
    bool        m_routeInit      = false;  /* direction visée initialisée (guidage) */
    float       m_routeVisee     = 0.0f;   /* direction visée (rad), voir INCLINAISON_VIRAGE */
    float       m_tauxVirage     = 0.0f;   /* sa vitesse de rotation (rad/s) */
    float       m_integraleCap   = 0.0f;   /* intégrale de l'écart de cap (rad.s) */
};

}  /* namespace artouste::app */

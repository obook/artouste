/*
 * demo_decollage_tests.cpp
 * Décollage du pilote de la démo : court stationnaire, puis nez légèrement
 * bas en montant, au lieu d'une longue montée verticale.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include <catch2/catch_test_macros.hpp>

#include "app/DemoPilot.hpp"
#include "pas_simulation.hpp"
#include "physics/FlightModel.hpp"
#include "physics/constants.hpp"

#include <algorithm>
#include <cmath>
#include <functional>
#include <vector>

using artouste::vec3;
using artouste::app::DemoPilot;
using artouste::physics::FlightModel;
using essais::SIM_DT;

TEST_CASE("Décollage de la démo : stationnaire bas, puis nez légèrement bas en montant",
          "[demo]") {
    /* Un pilote ne monte pas à la verticale jusqu'à dix mètres : il décolle, se
       stabilise près du sol, puis pique légèrement pour prendre de la vitesse en
       montant. */
    FlightModel model;
    model.reset(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    model.turbine().forceRunning();
    model.setRealFlyPhysicsEnabled(false);
    DemoPilot pilote;
    pilote.start(vec3{0.0f, 0.0f, 0.0f},
                 {DemoPilot::Waypoint{vec3{0.0f, 0.0f, -3000.0f}, 150.0f}});

    float vitesseA8m  = -1.0f; /* vitesse horizontale au passage de 8 m */
    float piqueMaxDeg = 0.0f;  /* plus forte assiette à piquer, 30 premières s */
    float t = 0.0f, tImage = 0.0f;
    DemoPilot::Output sortie;
    while (t < 60.0f) {
        const vec3& pos = model.body().position;
        const vec3& vel = model.body().velocity;
        const vec3  fwd = model.body().orientation * vec3{1.0f, 0.0f, 0.0f};
        if (tImage <= 0.0f) {
            sortie = pilote.update(1.0f / 60.0f, pos, vel, std::atan2(-fwd.z, fwd.x), 0.0f,
                                   model.turbine().rotorFraction(), 0.5f);
            tImage += 1.0f / 60.0f;
        }
        tImage -= SIM_DT;
        model.update(sortie.controls, SIM_DT);
        t += SIM_DT;
        /* Hauteur mesurée au mât, point autour duquel l'appareil tourne : les
           patins arrière montent dès que le nez pique. */
        const vec3 mat = pos + model.body().orientation *
                                   vec3{artouste::physics::PIVOT_AVANT, 0.0f, 0.0f};
        if (vitesseA8m < 0.0f && mat.y >= 8.0f) {
            vitesseA8m = std::hypot(vel.x, vel.z);
        }
        if (t < 30.0f) {
            piqueMaxDeg = std::max(piqueMaxDeg, -std::asin(fwd.y) * 57.2958f);
        }
    }
    REQUIRE(vitesseA8m >= 0.0f);
    CHECK(vitesseA8m > 3.0f);  /* il avance déjà en montant */
    CHECK(piqueMaxDeg > 3.0f); /* nez bas, visible */
    CHECK(piqueMaxDeg < 15.0f); /* mais légèrement */
}

namespace {

/* Suit la démo image par image (60 Hz) sur un pad plat, physique à SIM_DT. */
struct EchantillonDemo {
    float t, agl, charge, inclinaisonDeg, ecartPad;
    bool  auSol;
    float roulisDeg;
    float vH       = 0.0f; /* vitesse sol (m/s) */
    float ecartCap = 0.0f; /* écart du cap au premier point de passage (degrés) */
    bool  departVertical = false;
    vec3  mat{0.0f};       /* position du mât */
    float derapageDeg = 0.0f; /* écart entre le nez et la trajectoire (degrés) */
    bool  retour = false;
    float cabrageDeg = 0.0f; /* nez au-dessus de l'horizon (degrés) */
};

using Relief = std::function<float(float, float)>;

/* Premier point de passage au nord par défaut (aucune rotation au départ, le
   nez est au nord) ; relief plat si aucun n'est donné. */
std::vector<EchantillonDemo> volerRoute(float duree, const std::vector<DemoPilot::Waypoint>& route,
                                        const Relief& relief = {});

std::vector<EchantillonDemo> volerDemo(float duree, vec3 cible = vec3{0.0f, 0.0f, -3000.0f},
                                       const Relief& relief = {}) {
    return volerRoute(duree, {DemoPilot::Waypoint{cible, 150.0f}}, relief);
}

std::vector<EchantillonDemo> volerRoute(float duree, const std::vector<DemoPilot::Waypoint>& route,
                                        const Relief& relief) {
    const vec3 cible = route.front().point;
    FlightModel model;
    model.reset(vec3{0.0f, relief ? relief(0.0f, 0.0f) : 0.0f, 0.0f}, 0.0f);
    model.setRealFlyPhysicsEnabled(false);
    DemoPilot pilote;
    pilote.setTerrain(relief);
    pilote.start(vec3{0.0f, relief ? relief(0.0f, 0.0f) : 0.0f, 0.0f}, route);
    /* Démarrage de la turbine comme dans le jeu (rotor lancé, puis plein régime). */
    model.turbine().forceRunning();

    const auto sol = [&relief](const vec3& p) { return relief ? relief(p.x, p.z) : 0.0f; };
    std::vector<EchantillonDemo> serie;
    float t = 0.0f, tImage = 0.0f;
    DemoPilot::Output sortie;
    while (t < duree) {
        const vec3& pos = model.body().position;
        const vec3  fwd = model.body().orientation * vec3{1.0f, 0.0f, 0.0f};
        if (tImage <= 0.0f) {
            sortie = pilote.update(1.0f / 60.0f, pos, model.body().velocity,
                                   std::atan2(-fwd.z, fwd.x), sol(pos),
                                   model.turbine().rotorFraction(), 0.5f);
            tImage += 1.0f / 60.0f;
        }
        tImage -= SIM_DT;
        model.setGroundHeight(sol(pos));
        model.setFacteurRappelRoulis(sortie.rappelRoulis);
        model.update(sortie.controls, SIM_DT);
        t += SIM_DT;
        const vec3 haut = model.body().orientation * vec3{0.0f, 1.0f, 0.0f};
        const float cap  = std::atan2(-fwd.z, fwd.x);
        const float vise = std::atan2(-(cible.z - pos.z), cible.x - pos.x);
        /* Écart au pad mesuré au mât : l'appareil tourne autour de lui. */
        const vec3 mat = pos + model.body().orientation * vec3{artouste::physics::PIVOT_AVANT, 0.0f, 0.0f};
        serie.push_back({t, pos.y - sol(pos), model.lastThrust() / (artouste::physics::MASS * artouste::physics::G),
                         std::acos(std::clamp(haut.y, -1.0f, 1.0f)) * 57.2958f,
                         std::hypot(mat.x, mat.z), model.auSol(),
                         std::asin(std::clamp((model.body().orientation * vec3{0.0f, 0.0f, 1.0f}).y,
                                              -1.0f, 1.0f)) * 57.2958f,
                         std::hypot(model.body().velocity.x, model.body().velocity.z),
                         std::fabs(std::remainder(vise - cap, 6.2831853f)) * 57.2958f,
                         pilote.departVertical(), mat,
                         std::fabs(std::remainder(
                             cap - std::atan2(-model.body().velocity.z, model.body().velocity.x),
                             6.2831853f)) * 57.2958f,
                         pilote.returning(),
                         std::asin(std::clamp(fwd.y, -1.0f, 1.0f)) * 57.2958f});
    }
    return serie;
}

} /* namespace */

TEST_CASE("Démo : avant l'envol, l'appareil reste au moins une seconde léger sur ses patins",
          "[demo]") {
    const auto serie = volerDemo(20.0f);
    const auto envol = std::find_if(serie.begin(), serie.end(),
                                    [](const EchantillonDemo& e) { return e.agl > 0.05f; });
    REQUIRE(envol != serie.end());
    float leger = 0.0f; /* temps posé, rotor portant 75 à 100 % du poids */
    for (auto it = serie.begin(); it != envol; ++it) {
        if (it->charge > 0.75f && it->charge < 1.0f) {
            leger += SIM_DT;
        }
    }
    CHECK(leger > 0.8f);
}

TEST_CASE("Vrai départ : stationnaire à 2 m au moins 3 s, la cellule vit, l'appareil reste sur le pad",
          "[demo][depart]") {
    const auto serie = volerDemo(40.0f);
    REQUIRE_FALSE(serie.back().departVertical);
    float tenu = 0.0f, inclinaisonMax = 0.0f, ecartMax = 0.0f;
    const vec3 depart = serie.front().mat; /* point d'envol, tenu au mât */
    for (const auto& e : serie) {
        if (e.vH > 2.0f) {
            break; /* mise en translation */
        }
        if (e.agl > 1.5f && e.agl < 2.5f) {
            tenu += SIM_DT;
            inclinaisonMax = std::max(inclinaisonMax, e.inclinaisonDeg);
            if (e.vH < 0.7f) {
                ecartMax = std::max(ecartMax, std::hypot(e.mat.x - depart.x, e.mat.z - depart.z));
            }
        }
    }
    CHECK(tenu > 3.0f);
    CHECK(inclinaisonMax > 1.0f); /* la main du pilote se voit */
    CHECK(ecartMax < 1.0f);       /* au-dessus de son point d'envol */
}

TEST_CASE("Vrai départ : rotation sur place vers le premier point avant de partir",
          "[demo][depart]") {
    /* Premier point à l'est, nez au nord : 90 degrés à tourner. */
    const auto serie = volerDemo(60.0f, vec3{3000.0f, 0.0f, 0.0f});
    bool parti = false;
    for (const auto& e : serie) {
        if (!parti && e.vH > 2.0f && e.agl > 0.5f) {
            parti = true;
            CHECK(e.ecartCap < 10.0f);
        }
    }
    CHECK(parti);
}

TEST_CASE("Vrai départ : translation près du sol, sans piquer ni toucher", "[demo][depart]") {
    const auto serie = volerDemo(60.0f);
    bool envole = false, quinze = false;
    float gardeMin = 1e9f, assietteMax = 0.0f;
    for (const auto& e : serie) {
        envole = envole || e.agl > 1.5f;
        quinze = quinze || e.vH > 15.0f;
        if (envole && !quinze) {
            gardeMin    = std::min(gardeMin, e.agl);
            assietteMax = std::max(assietteMax, e.inclinaisonDeg);
        }
    }
    CHECK(quinze);
    CHECK(gardeMin > 1.5f);
    CHECK(assietteMax < 12.0f);
}

TEST_CASE("Vrai départ : le rase-mottes dure moins de 7 s avant la montée", "[demo][depart]") {
    const auto serie = volerDemo(60.0f);
    float debut = -1.0f, montee = -1.0f;
    for (const auto& e : serie) {
        if (debut < 0.0f && e.vH > 1.0f && e.agl > 1.0f) {
            debut = e.t;
        }
        if (debut >= 0.0f && montee < 0.0f && e.agl > 4.0f) {
            montee = e.t;
        }
    }
    REQUIRE(montee > 0.0f);
    INFO("rase-mottes " << montee - debut << " s");
    CHECK(montee - debut < 7.0f);
}

TEST_CASE("Vrai départ : relief qui monte devant, départ vertical", "[demo][depart]") {
    /* Versant à 15 % vers le nord (z négatif), au-dessus du plan de dégagement. */
    const Relief versant = [](float, float z) { return z < -10.0f ? 0.15f * (-z - 10.0f) : 0.0f; };
    const auto serie = volerDemo(20.0f, vec3{0.0f, 0.0f, -3000.0f}, versant);
    CHECK(serie.back().departVertical);
}

TEST_CASE("Démo : virages entre les points inclinés en douceur et coordonnés", "[demo][virage]") {
    /* Comme la démo d'Arcachon : un point au loin, un second à 135 degrés de
       là, puis le retour au pad. */
    const auto serie = volerRoute(400.0f, {DemoPilot::Waypoint{vec3{0.0f, 0.0f, -4000.0f}, 300.0f},
                                           DemoPilot::Waypoint{vec3{-3000.0f, 0.0f, -1500.0f}, 60.0f}});
    float roulisMax = 0.0f, vitesseRoulisMax = 0.0f, derapageMax = 0.0f;
    for (std::size_t i = 1; i < serie.size(); ++i) {
        const auto& e = serie[i];
        if (e.vH < 25.0f || e.ecartPad < 400.0f) {
            continue; /* départ et approche finale : autres règles */
        }
        roulisMax = std::max(roulisMax, std::fabs(e.roulisDeg));
        vitesseRoulisMax = std::max(vitesseRoulisMax, std::fabs(e.roulisDeg - serie[i - 1].roulisDeg) / SIM_DT);
        derapageMax = std::max(derapageMax, e.derapageDeg);
    }
    INFO("roulis max " << roulisMax << " vitesse de roulis max " << vitesseRoulisMax
                       << " dérapage max " << derapageMax);
    /* Virage plus incliné depuis le 20/12/2026 : 22 degrés environ (10 avant),
       dérapage de 13 degrés au plus. */
    CHECK(roulisMax < 25.0f);
    CHECK(roulisMax > 15.0f);        /* le virage est bien incliné */
    CHECK(vitesseRoulisMax < 15.0f); /* degrés par seconde */
    CHECK(derapageMax < 15.0f);
}

TEST_CASE("Démo : retour rapide depuis le dernier point, puis finale inchangée", "[demo][retour]") {
    const auto serie = volerRoute(560.0f, {DemoPilot::Waypoint{vec3{0.0f, 0.0f, -4000.0f}, 300.0f},
                                           DemoPilot::Waypoint{vec3{-3000.0f, 0.0f, -1500.0f}, 60.0f}});
    float vRetourMax = 0.0f, vFinaleMax = 0.0f;
    for (const auto& e : serie) {
        if (!e.retour) {
            continue;
        }
        vRetourMax = std::max(vRetourMax, e.vH);
        if (e.ecartPad < 300.0f) {
            vFinaleMax = std::max(vFinaleMax, e.vH);
        }
    }
    INFO("vitesse max au retour " << vRetourMax << " à moins de 300 m du pad " << vFinaleMax);
    CHECK(vRetourMax > 48.0f);   /* presque la VNE (54,2 m/s) */
    CHECK(vRetourMax < 54.0f);   /* mais jamais au-delà */
    CHECK(vFinaleMax < 36.0f);   /* la finale garde son plafond d'approche */
}

TEST_CASE("Démo : pas de freinage avant un point de passage intermédiaire", "[demo][virage]") {
    /* Le freinage à l'approche d'un point ne sert qu'au retour vers le pad :
       avant, l'appareil se cabrait en arrivant sur chaque point. */
    const auto serie = volerRoute(200.0f, {DemoPilot::Waypoint{vec3{0.0f, 0.0f, -4000.0f}, 300.0f},
                                           DemoPilot::Waypoint{vec3{-3000.0f, 0.0f, -1500.0f}, 60.0f}});
    bool croisiere = false;
    float vMin = 1e9f, cabrageMax = 0.0f;
    for (const auto& e : serie) {
        if (e.retour) {
            break;
        }
        croisiere = croisiere || e.vH > 40.0f;
        if (croisiere) {
            vMin = std::min(vMin, e.vH);
            cabrageMax = std::max(cabrageMax, e.cabrageDeg);
        }
    }
    INFO("vitesse min " << vMin << " cabrage max " << cabrageMax);
    CHECK(vMin > 36.0f);
    CHECK(cabrageMax < 3.0f);
}

TEST_CASE("Démo : la main du pilote est la même d'une démo à l'autre", "[demo]") {
    const auto a = volerDemo(15.0f);
    const auto b = volerDemo(15.0f);
    REQUIRE(a.size() == b.size());
    CHECK(a.back().inclinaisonDeg == b.back().inclinaisonDeg);
    CHECK(a.back().ecartPad == b.back().ecartPad);
}

TEST_CASE("Démo complète avec le contact par patins : retour et pose sur le pad",
          "[demo][patins]") {
    /* Jusqu'à 10 s après la pose (demande de coupure de la turbine) : le rotor
       lancé d'office par forceRunning ne s'arrête pas dans ce banc, la démo
       n'atteint donc jamais sa fin. */
    FlightModel model;
    model.reset(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    model.setRealFlyPhysicsEnabled(false);
    model.setContactPatins(true);
    model.turbine().forceRunning();
    DemoPilot pilote;
    pilote.start(vec3{0.0f, 0.0f, 0.0f}, {DemoPilot::Waypoint{vec3{0.0f, 0.0f, -800.0f}, 120.0f}});

    float t = 0.0f, tImage = 0.0f, inclinaisonApresPose = 0.0f, tPose = -1.0f;
    float vitessePatins = -1.0f, vzPatins = 0.0f;  /* à l'instant où les deux patins touchent */
    bool fini = false, coupe = false;
    DemoPilot::Output sortie;
    while (t < 400.0f && !fini) {
        const vec3& pos = model.body().position;
        const vec3  fwd = model.body().orientation * vec3{1.0f, 0.0f, 0.0f};
        if (vitessePatins < 0.0f && model.patinsPoses()) {
            const vec3& v = model.body().velocity;
            vitessePatins = std::hypot(v.x, v.z);
            vzPatins      = -v.y;
        }
        if (tImage <= 0.0f) {
            sortie = pilote.update(1.0f / 60.0f, pos, model.body().velocity,
                                   std::atan2(-fwd.z, fwd.x), 0.0f,
                                   model.turbine().rotorFraction(), 0.5f, model.patinsPoses());
            tImage += 1.0f / 60.0f;
            if (sortie.cutTurbine && !coupe) {
                coupe = true;
                tPose = t;
            }
            fini = coupe && t - tPose > 10.0f;
        }
        tImage -= SIM_DT;
        model.update(sortie.controls, SIM_DT);
        t += SIM_DT;
        if (coupe) {
            const vec3 haut = model.body().orientation * vec3{0.0f, 1.0f, 0.0f};
            inclinaisonApresPose = std::max(inclinaisonApresPose,
                                            std::acos(std::clamp(haut.y, -1.0f, 1.0f)) * 57.2958f);
        }
    }
    REQUIRE(fini);
    const vec3& pos = model.body().position;
    CHECK(std::hypot(pos.x, pos.z) < 8.0f);
    CHECK(inclinaisonApresPose < 3.0f);
    CHECK(model.auSol());
    /* Quand les deux patins touchent : presque à l'arrêt, descente très lente. */
    CHECK(vitessePatins >= 0.0f);
    CHECK(vitessePatins < 0.1f);
    CHECK(vzPatins < 0.2f);
}

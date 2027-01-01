/*
 * flight_model_patins_tests.cpp
 * Contact au sol par les quatre extrémités des patins (drapeau setContactPatins) :
 * un patin touche avant l'autre, l'appareil prend la pente, ne bouge plus une
 * fois posé, et un choc dur reste mesuré.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "flight_model/aide_vol.hpp"
#include "physics/constants.hpp"

#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>
#include <catch2/generators/catch_generators.hpp>

#include <cmath>

using artouste::quat;
using artouste::vec3;
using artouste::physics::Controls;
using artouste::physics::FlightModel;
using essais_vol::advance;

namespace {

constexpr float PAS = 1.0f / 240.0f;

/* Garde au sol (sol plat à 0) du patin gauche (+Z) ou droit (-Z), au plus bas. */
float gardePatin(const FlightModel& m, float cote) {
    using namespace artouste::physics;
    float garde = 1e9f;
    for (const float x : {PATIN_ARRIERE_X, PATIN_AVANT_X}) {
        const vec3 p = m.body().position + m.body().orientation * vec3{x, 0.0f, cote * PATIN_DEMI_VOIE};
        garde = std::min(garde, p.y);
    }
    return garde;
}

/* Roulis en degrés, positif quand le côté +Z monte. */
float roulisDeg(const FlightModel& m) {
    const vec3 cote = m.body().orientation * vec3{0.0f, 0.0f, 1.0f};
    return glm::degrees(std::asin(std::clamp(cote.y, -1.0f, 1.0f)));
}

FlightModel appareilAuxPatins(const vec3& position, float roulisInitialDeg) {
    FlightModel m;
    m.reset(position, glm::angleAxis(glm::radians(roulisInitialDeg), vec3{1.0f, 0.0f, 0.0f}));
    m.setContactPatins(true);
    return m;
}

} /* namespace */

TEST_CASE("Posé en roulis : un patin touche avant l'autre, puis l'appareil se met à plat",
          "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.5f, 0.0f}, 6.0f);
    const Controls repos;

    float toucheBas = -1.0f;
    float toucheHaut = -1.0f;
    for (float t = 0.0f; t < 6.0f; t += PAS) {
        m.update(repos, PAS);
        /* +6 degrés autour de X abaissent le côté +Z. */
        if (toucheBas < 0.0f && gardePatin(m, 1.0f) <= 0.0f) {
            toucheBas = t;
        }
        if (toucheHaut < 0.0f && gardePatin(m, -1.0f) <= 0.0f) {
            toucheHaut = t;
        }
    }
    REQUIRE(toucheBas >= 0.0f);
    REQUIRE(toucheHaut > toucheBas + 0.05f);
    REQUIRE(std::fabs(roulisDeg(m)) < 0.5f);
    REQUIRE(m.auSol());
}

TEST_CASE("Posé sur un dévers, l'appareil prend la pente et n'y glisse pas", "[vol][patins]") {
    const float pente = std::tan(glm::radians(8.0f));
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.4f, 0.0f}, 0.0f);
    m.setGroundSampler([pente](float, float z) { return pente * z; });
    const Controls repos;

    advance(m, repos, 4.0f);
    REQUIRE(roulisDeg(m) == Catch::Approx(8.0f).margin(1.0f));

    const vec3 avant = m.body().position;
    advance(m, repos, 10.0f);
    const vec3 d = m.body().position - avant;
    REQUIRE(std::sqrt(d.x * d.x + d.z * d.z) < 0.02f);
}

TEST_CASE("Posé immobile, rien ne bouge en 10 s", "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    const Controls repos;
    advance(m, repos, 1.0f);

    const vec3 pos = m.body().position;
    const quat ori = m.body().orientation;
    advance(m, repos, 10.0f);

    REQUIRE(glm::length(m.body().position - pos) < 0.002f);
    REQUIRE(glm::degrees(glm::angle(m.body().orientation * glm::inverse(ori))) < 0.05f);
    REQUIRE(m.body().position.y > -0.05f); /* ne s'enfonce pas */
    REQUIRE(m.auSol());
}

TEST_CASE("Rotor arrêté, les commandes ne bougent pas l'appareil posé", "[vol][patins]") {
    const bool patins = GENERATE(true, false);
    const bool reel   = GENERATE(true, false);
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    m.setContactPatins(patins);
    m.setRealFlyPhysicsEnabled(reel);
    advance(m, Controls{}, 1.0f);
    const vec3 pos = m.body().position;
    const quat ori = m.body().orientation;

    Controls butee;
    butee.cyclicLongitudinal = 1.0f;
    butee.cyclicLateral      = 1.0f;
    butee.pedals             = 1.0f;
    butee.collective         = 1.0f;
    float ecart = 0.0f;
    for (int i = 0; i < 5 * 240; ++i) {
        m.update(butee, PAS);
        ecart = std::max(ecart, glm::degrees(glm::angle(m.body().orientation * glm::inverse(ori))));
    }
    REQUIRE(ecart < 0.1f);
    REQUIRE(glm::length(m.body().position - pos) < 0.005f);
}

TEST_CASE("Un choc dur sur les patins reste mesuré", "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 3.0f, 0.0f}, 0.0f);
    const Controls repos;
    advance(m, repos, 1.5f);
    REQUIRE(m.consumeGroundImpact() > 6.0f);
    REQUIRE(m.auSol());
}

TEST_CASE("En mode assisté aussi, l'appareil posé sur un dévers prend la pente",
          "[vol][patins]") {
    const float pente = std::tan(glm::radians(8.0f));
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.4f, 0.0f}, 0.0f);
    m.setRealFlyPhysicsEnabled(false);
    m.setGroundSampler([pente](float, float z) { return pente * z; });
    advance(m, Controls{}, 4.0f);
    REQUIRE(roulisDeg(m) == Catch::Approx(8.0f).margin(1.0f));
    for (const float g : m.gardesPatins()) {
        REQUIRE(g > -0.05f); /* aucun bout enterré */
    }
}

TEST_CASE("Posé turbine en marche, collectif à demi, l'appareil ne tourne ni ne tremble",
          "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    m.turbine().forceRunning();
    Controls c;
    c.collective = 0.5f * artouste::physics::COLL_HOVER;
    advance(m, c, 2.0f);

    const vec3 pos = m.body().position;
    const quat ori = m.body().orientation;
    advance(m, c, 10.0f);

    REQUIRE(glm::length(m.body().position - pos) < 0.005f);
    REQUIRE(glm::degrees(glm::angle(m.body().orientation * glm::inverse(ori))) < 0.1f);
    REQUIRE(glm::length(m.body().angularVelocity) < 0.01f);
}

TEST_CASE("Décollage sur un dévers : un patin quitte le sol avant l'autre", "[vol][patins]") {
    const float pente = std::tan(glm::radians(8.0f));
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.4f, 0.0f}, 0.0f);
    m.setGroundSampler([pente](float, float z) { return pente * z; });
    advance(m, Controls{}, 4.0f);

    m.turbine().forceRunning();
    /* Décollage lent : le collectif monte en 8 s. */
    Controls c;
    float departAmont = -1.0f;
    float departAval  = -1.0f;
    for (int i = 0; i < 3000 && (departAmont < 0.0f || departAval < 0.0f); ++i) {
        c.collective = std::min(1.0f, static_cast<float>(i) * PAS / 8.0f);
        m.update(c, PAS);
        /* Garde au-dessus du dévers, le corps restant presque dans la pente. */
        const float amont = gardePatin(m, 1.0f) - pente * (m.body().position.z + 1.2f);
        const float aval  = gardePatin(m, -1.0f) - pente * (m.body().position.z - 1.2f);
        if (departAmont < 0.0f && amont > 0.01f) {
            departAmont = static_cast<float>(i) * PAS;
        }
        if (departAval < 0.0f && aval > 0.01f) {
            departAval = static_cast<float>(i) * PAS;
        }
    }
    REQUIRE(departAmont >= 0.0f);
    REQUIRE(departAval >= 0.0f);
    REQUIRE(std::fabs(departAmont - departAval) > 0.02f);
}

TEST_CASE("Posé, plein palonnier turbine en marche, les patins ne pivotent pas", "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    m.turbine().forceRunning();
    advance(m, Controls{}, 1.0f);
    const quat ori = m.body().orientation;
    Controls c;
    c.pedals = 1.0f;
    advance(m, c, 3.0f);
    REQUIRE(glm::degrees(glm::angle(m.body().orientation * glm::inverse(ori))) < 1.0f);
}

TEST_CASE("Toucher de travers un versant de 15 degrés à 5 m/s ne retourne pas l'appareil",
          "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.6f, 0.0f}, 0.0f);
    const float pente = std::tan(glm::radians(15.0f));
    m.setGroundSampler([pente](float, float z) { return pente * z; });
    m.reset(vec3{0.0f, 0.6f, 0.0f}, quat{1.0f, 0.0f, 0.0f, 0.0f}, vec3{0.0f, -0.5f, 5.0f});
    m.turbine().forceRunning();
    Controls c;
    c.collective = artouste::physics::COLL_HOVER;
    float roulisMax = 0.0f;
    for (int i = 0; i < 4 * 240; ++i) {
        m.update(c, PAS);
        roulisMax = std::max(roulisMax, std::fabs(roulisDeg(m)));
    }
    REQUIRE(roulisMax < 30.0f);
}

TEST_CASE("Couché sur le flanc, l'appareil repose sur sa cellule et ne passe pas sous le sol",
          "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 2.0f, 0.0f}, 100.0f);
    advance(m, Controls{}, 4.0f);
    const vec3 moyeu = m.body().position + m.body().orientation * vec3{2.142f, 2.4f, 0.0f};
    REQUIRE(moyeu.y > -0.1f);
    REQUIRE(m.body().position.y > -0.5f);
}

TEST_CASE("Bien posé, plein manche ne bascule pas l'appareil sur ses patins",
          "[vol][patins]") {
    /* Presque porté (0,95 du stationnaire), il bascule avec du manche, comme un
       vrai appareil léger sur ses patins. */
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.0f, 0.0f}, 0.0f);
    m.turbine().forceRunning();
    Controls c;
    c.collective = 0.94f * artouste::physics::COLL_HOVER; /* encore bien posé */
    advance(m, c, 2.0f);
    c.cyclicLongitudinal = 1.0f;
    advance(m, c, 3.0f);
    REQUIRE(essais_vol::tiltAngle(m) < glm::radians(3.0f));
}

TEST_CASE("Versant de 20 degrés pris de travers, collectif maintenu : tonneau",
          "[vol][patins]") {
    /* Basculement dynamique, en vol réel seulement : le patin amont accroche
       et la poussée maintenue emmène l'appareil sur le flanc. Dès 2 m/s. Le
       remède, baisser le collectif, est vérifié plus bas. */
    const float pente = std::tan(glm::radians(20.0f));
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.6f, 0.0f}, 0.0f);
    m.setGroundSampler([pente](float, float z) { return pente * z; });
    m.reset(vec3{0.0f, 0.6f, 0.0f}, quat{1.0f, 0.0f, 0.0f, 0.0f}, vec3{0.0f, -0.5f, 3.0f});
    m.turbine().forceRunning();
    Controls c;
    c.collective = artouste::physics::COLL_HOVER;
    float roulisMax = 0.0f;
    for (int i = 0; i < 4 * 240; ++i) {
        m.update(c, PAS);
        roulisMax = std::max(roulisMax, std::fabs(roulisDeg(m)));
    }
    REQUIRE(roulisMax > 60.0f);
}

TEST_CASE("Un choc sur un seul patin ne catapulte pas la cellule en roulis", "[vol][patins]") {
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.5f, 0.0f}, 10.0f);
    m.reset(vec3{0.0f, 0.5f, 0.0f}, glm::angleAxis(glm::radians(10.0f), vec3{1.0f, 0.0f, 0.0f}),
            vec3{0.0f, -6.0f, 0.0f});
    float rouliMax = 0.0f;
    for (int i = 0; i < 240; ++i) {
        m.update(Controls{}, PAS);
        rouliMax = std::max(rouliMax, std::fabs(m.body().angularVelocity.x));
    }
    REQUIRE(rouliMax < 2.0f); /* rad/s */
}

TEST_CASE("Même versant de 25 degrés, collectif baissé au contact : pas de tonneau",
          "[vol][patins]") {
    /* Le remède réel au basculement dynamique : baisser le collectif. */
    const float pente = std::tan(glm::radians(25.0f));
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.6f, 0.0f}, 0.0f);
    m.setGroundSampler([pente](float, float z) { return pente * z; });
    m.reset(vec3{0.0f, 0.6f, 0.0f}, quat{1.0f, 0.0f, 0.0f, 0.0f}, vec3{0.0f, 0.0f, 3.0f});
    m.turbine().forceRunning();
    Controls c;
    c.collective = artouste::physics::COLL_HOVER;
    float roulisMax = 0.0f;
    for (int i = 0; i < 3 * 240; ++i) {
        m.update(c, PAS);
        if (m.auSol()) {
            c.collective = 0.0f;
        }
        roulisMax = std::max(roulisMax, std::fabs(roulisDeg(m)));
    }
    REQUIRE(roulisMax < 35.0f);
}

TEST_CASE("Posé dans la pente : tenu à 25 degrés, glisse à 30 selon Coulomb",
          "[vol][patins]") {
    const auto glisse = [](float deg) {
        const float pente = std::tan(glm::radians(deg));
        FlightModel m;
        m.reset(vec3{0.0f, 0.0f, 0.0f}, glm::angleAxis(glm::radians(-deg), vec3{1.0f, 0.0f, 0.0f}));
        m.setContactPatins(true);
        m.setGroundSampler([pente](float, float z) { return pente * z; });
        advance(m, Controls{}, 0.5f);
        const vec3 a = m.body().position;
        advance(m, Controls{}, 8.0f);
        return glm::length(m.body().position - a);
    };
    REQUIRE(glisse(15.0f) < 0.1f);
    REQUIRE(glisse(25.0f) < 0.1f);
    /* g (sin 30 - 0,5 cos 30) sur 8 s : 21 m. */
    REQUIRE(glisse(30.0f) == Catch::Approx(21.0f).margin(4.0f));
}

TEST_CASE("En mode assisté, l'appui reste vertical : ni tonneau ni glisse en pente",
          "[vol][patins]") {
    /* L'accident de la boîte noire : mode assisté, versant pris avec de la vitesse. */
    const float pente = std::tan(glm::radians(28.0f));
    FlightModel m = appareilAuxPatins(vec3{0.0f, 0.6f, 0.0f}, 0.0f);
    m.setRealFlyPhysicsEnabled(false);
    m.setGroundSampler([pente](float, float z) { return pente * z; });
    m.reset(vec3{0.0f, 0.6f, 0.0f}, quat{1.0f, 0.0f, 0.0f, 0.0f}, vec3{0.0f, 0.0f, 3.0f});
    m.turbine().forceRunning();
    Controls c;
    c.collective = artouste::physics::COLL_HOVER;
    float roulisMax = 0.0f;
    for (int i = 0; i < 3 * 240; ++i) {
        m.update(c, PAS);
        roulisMax = std::max(roulisMax, std::fabs(roulisDeg(m)));
    }
    REQUIRE(roulisMax < 40.0f);

    /* Posé moteur coupé dans cette pente, il ne glisse pas. On
       attend 6 s, car il se balance en se posant. */
    advance(m, Controls{}, 6.0f);
    const vec3 avant = m.body().position;
    advance(m, Controls{}, 5.0f);
    const vec3 d = m.body().position - avant;
    REQUIRE(std::sqrt(d.x * d.x + d.z * d.z) < 0.05f);
}

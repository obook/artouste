/*
 * flight_model_rejeu_tests.cpp
 * Rejeu d'un accident enregistré pendant une partie d'essai :
 * état juste avant le contact, commandes à 20 Hz et relief autour, tirés d'une
 * partie réelle. L'appareil, en mode assisté, entrait dans un versant à 8 m/s
 * et s'y retournait.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "flight_model/aide_vol.hpp"

#include <catch2/catch_test_macros.hpp>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

using artouste::quat;
using artouste::vec3;
using artouste::physics::Controls;
using artouste::physics::FlightModel;
using artouste::physics::RigidBody;

namespace {

struct Echantillon {
    double   t = 0.0;
    RigidBody etat;
    Controls commandes;
    bool     reel = false;
};

std::vector<Echantillon> lireEnregistrement(const std::string& chemin) {
    std::vector<Echantillon> lignes;
    std::ifstream in(chemin);
    std::string ligne;
    std::getline(in, ligne); /* en-tête */
    while (std::getline(in, ligne)) {
        std::vector<double> v;
        std::stringstream ss(ligne);
        std::string champ;
        while (std::getline(ss, champ, ',')) {
            v.push_back(std::stod(champ));
        }
        if (v.size() < 25) {
            continue;
        }
        Echantillon e;
        e.t = v[0];
        e.etat.position        = vec3{float(v[1]), float(v[2]), float(v[3])};
        e.etat.orientation     = quat{float(v[4]), float(v[5]), float(v[6]), float(v[7])};
        e.etat.velocity        = vec3{float(v[8]), float(v[9]), float(v[10])};
        e.etat.angularVelocity = vec3{float(v[11]), float(v[12]), float(v[13])};
        e.commandes.collective         = float(v[14]);
        e.commandes.cyclicLateral      = float(v[15]);
        e.commandes.cyclicLongitudinal = float(v[16]);
        e.commandes.pedals             = float(v[17]);
        e.reel = v[19] != 0.0;
        lignes.push_back(e);
    }
    return lignes;
}

/* Grille de relief au mètre, interpolée en bilinéaire, bornée au bord. */
struct Relief {
    float x0 = 0.0f, z0 = 0.0f;
    int   n  = 0;
    std::vector<float> h;

    float operator()(float x, float z) const {
        const float fx = std::clamp(x - x0, 0.0f, float(n - 1) - 0.001f);
        const float fz = std::clamp(z - z0, 0.0f, float(n - 1) - 0.001f);
        const int   i = int(fx), j = int(fz);
        const float a = fx - float(i), b = fz - float(j);
        const auto  H = [&](int ii, int jj) { return h[std::size_t(jj * n + ii)]; };
        return (1 - a) * (1 - b) * H(i, j) + a * (1 - b) * H(i + 1, j) + (1 - a) * b * H(i, j + 1) +
               a * b * H(i + 1, j + 1);
    }
};

Relief lireRelief(const std::string& chemin) {
    Relief r;
    std::ifstream in(chemin);
    std::string ligne;
    std::getline(in, ligne);
    std::sscanf(ligne.c_str(), "# x0=%f z0=%f pas=1 n=%d", &r.x0, &r.z0, &r.n);
    while (std::getline(in, ligne)) {
        std::stringstream ss(ligne);
        std::string champ;
        while (std::getline(ss, champ, ',')) {
            r.h.push_back(std::stof(champ));
        }
    }
    return r;
}

/* Rejoue l'enregistrement et rend l'inclinaison la plus forte (degrés). */
float rejouer(bool volReel) {
    const std::string dossier = ARTOUSTE_DONNEES_TESTS;
    const auto lignes = lireEnregistrement(dossier + "/tonneau-assiste.csv");
    const Relief relief = lireRelief(dossier + "/tonneau-assiste-relief.csv");
    REQUIRE(lignes.size() > 40);
    REQUIRE(relief.h.size() == std::size_t(relief.n * relief.n));

    FlightModel m;
    m.reset(lignes.front().etat);
    m.turbine().forceRunning();
    m.setContactPatins(true);
    m.setRealFlyPhysicsEnabled(volReel);
    m.setGroundSampler([&relief](float x, float z) { return relief(x, z); });

    float inclinaisonMax = 0.0f;
    for (std::size_t k = 0; k + 1 < lignes.size(); ++k) {
        const int pas = int(std::lround((lignes[k + 1].t - lignes[k].t) / double(essais_vol::SIM_DT)));
        for (int i = 0; i < pas; ++i) {
            m.update(lignes[k].commandes, essais_vol::SIM_DT);
            inclinaisonMax = std::max(inclinaisonMax, essais_vol::tiltAngle(m));
        }
    }
    return glm::degrees(inclinaisonMax);
}

} /* namespace */

TEST_CASE("Rejeu du tonneau enregistré en mode assisté : l'appareil ne se retourne plus",
          "[vol][patins][rejeu]") {
    const auto lignes = lireEnregistrement(std::string(ARTOUSTE_DONNEES_TESTS) + "/tonneau-assiste.csv");
    REQUIRE_FALSE(lignes.front().reel); /* la partie était bien en mode assisté */
    const float inclinaison = rejouer(false);
    INFO("inclinaison maximale " << inclinaison);
    REQUIRE(inclinaison < 45.0f); /* 89,7 avec l'appui selon la pente en assisté */
}

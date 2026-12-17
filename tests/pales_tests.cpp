/*
 * pales_tests.cpp
 * Lecture des pales battement par battement (audio::Pales), sur une boucle
 * fabriquée : des bouffées espacées de 1000 échantillons, un peu irrégulières.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "audio/Pales.hpp"

#include <catch2/catch_test_macros.hpp>

#include <cmath>
#include <cstddef>
#include <vector>

using artouste::audio::Pales;

namespace {

constexpr float PERIODE = 1000.0f;

std::vector<float> boucleEssai() {
    std::vector<float> x(10000);
    for (std::size_t i = 0; i < x.size(); ++i) {
        const float numero = std::floor(static_cast<float>(i) / PERIODE);
        const float centre = (numero + 0.5f) * PERIODE + 40.0f * std::sin(numero * 2.0f);
        const float ecart  = (static_cast<float>(i) - centre) / 60.0f;
        x[i] = std::exp(-ecart * ecart) * std::sin(static_cast<float>(i) * 0.3f);
    }
    return x;
}

std::vector<float> jouer(Pales& pales, std::size_t n, float regime) {
    std::vector<float> sortie(n);
    /* Par petits blocs, comme le fait le fil audio. */
    for (std::size_t i = 0; i < n; i += 100) {
        pales.lire(sortie.data() + i, 100, regime);
    }
    return sortie;
}

/* Nombre de bouffées : passages du silence au bruit. */
int compter(const std::vector<float>& x) {
    int nombre = 0;
    int calme  = 1000;
    for (const float v : x) {
        if (std::fabs(v) > 0.3f) {
            nombre += calme > 300 ? 1 : 0;
            calme = 0;
        } else {
            ++calme;
        }
    }
    return nombre;
}

}  /* namespace */

TEST_CASE("Au plein régime, les pales redonnent la boucle", "[audio][pales]") {
    const std::vector<float> boucle = boucleEssai();
    Pales                    pales(boucle, PERIODE);
    REQUIRE(pales.battements() == 10);

    jouer(pales, 10000, 1.0f);  /* mise en route */
    const std::vector<float> sortie = jouer(pales, 10000, 1.0f);
    float                    meilleur = 1.0f;
    for (std::size_t d = 0; d < boucle.size(); ++d) {
        float pire = 0.0f;
        for (std::size_t i = 0; i < sortie.size() && pire < meilleur; ++i) {
            pire = std::fmax(pire, std::fabs(sortie[i] - boucle[(i + d) % boucle.size()]));
        }
        meilleur = std::fmin(meilleur, pire);
    }
    CHECK(meilleur < 1e-4f);
}

TEST_CASE("Les battements s'espacent avec le régime", "[audio][pales]") {
    for (const float regime : {1.0f, 0.5f, 0.25f, 0.1f}) {
        Pales pales(boucleEssai(), PERIODE);
        jouer(pales, 20000, regime);
        const int attendu = static_cast<int>(100.0f * regime);
        const int compte  = compter(jouer(pales, 100000, regime));
        INFO("régime " << regime);
        CHECK(std::abs(compte - attendu) <= 1);
    }
}

TEST_CASE("Rotor arrêté puis relancé : silence, puis les pales reviennent", "[audio][pales]") {
    Pales pales(boucleEssai(), PERIODE);
    jouer(pales, 20000, 1.0f);
    jouer(pales, 20000, 0.0f);  /* le dernier battement finit de s'éteindre */
    CHECK(compter(jouer(pales, 20000, 0.0f)) == 0);
    /* Relance brutale : des battements longs et des courts se chevauchent. */
    jouer(pales, 5000, 0.05f);
    jouer(pales, 5000, 1.0f);
    CHECK(compter(jouer(pales, 20000, 1.0f)) >= 19);
}

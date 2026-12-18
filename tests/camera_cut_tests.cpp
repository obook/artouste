/*
 * camera_cut_tests.cpp
 * Changement de vue : la poursuite se cale d'un coup, position ET point visé.
 * Un point visé qui glisse depuis l'ancienne vue fait basculer l'image pendant
 * une demi-seconde (mal au coeur en passant de la vue du sol à la poursuite).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include <catch2/catch_test_macros.hpp>

#include "render/Camera.hpp"

#include <cmath>

using artouste::vec3;
using artouste::render::Camera;

TEST_CASE("Après un changement de vue, la poursuite vise l'appareil dès la première image",
          "[camera]") {
    Camera camera;
    /* Vue du sol : spectateur au sol, regard vers le haut, point visé tout près
       de lui (pas sur l'appareil). */
    camera.setLookAt(vec3{0.0f, 2.0f, 0.0f}, vec3{0.3f, 2.9f, 0.0f}, vec3{0.0f, 1.0f, 0.0f});
    camera.cut();

    const vec3 appareil{200.0f, 120.0f, 50.0f};
    camera.chase(appareil, 0.0f, 1.0f / 60.0f);

    const vec3 regard = glm::normalize(camera.target() - camera.position());
    const vec3 versAppareil = glm::normalize(appareil - camera.position());
    /* La poursuite vise 1,5 m au-dessus de l'appareil, soit 9 degrés à 9 m. */
    CHECK(glm::dot(regard, versAppareil) > 0.97f); /* moins de 14 degrés d'écart */
}

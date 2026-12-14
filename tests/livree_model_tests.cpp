/*
 * livree_model_tests.cpp
 * Tests du choix de texture d'une partie quand une livrée est posée : toutes
 * les parties texturées, ou seulement celles d'un atlas visé (cellule glTF,
 * dont l'intérieur garde sa texture).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/Model.hpp"

#include <catch2/catch_test_macros.hpp>

using artouste::render::textureAffichee;

TEST_CASE("Livrée sans cible : toute partie texturée", "[livree]") {
    int a = 0, b = 0, l = 0;
    CHECK(textureAffichee(&a, &l, static_cast<int*>(nullptr)) == &l);
    CHECK(textureAffichee(&b, &l, static_cast<int*>(nullptr)) == &l);
}

TEST_CASE("Livrée ciblée : seulement l'atlas visé", "[livree]") {
    int ext = 0, inter = 0, l = 0;
    CHECK(textureAffichee(&ext, &l, &ext) == &l);
    CHECK(textureAffichee(&inter, &l, &ext) == &inter);
}

TEST_CASE("Pas de livrée ou partie sans texture : origine", "[livree]") {
    int a = 0, l = 0;
    CHECK(textureAffichee(&a, static_cast<int*>(nullptr), &a) == &a);
    CHECK(textureAffichee(static_cast<int*>(nullptr), &l, static_cast<int*>(nullptr)) == nullptr);
}

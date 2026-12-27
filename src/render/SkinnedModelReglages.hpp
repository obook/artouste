/*
 * SkinnedModelReglages.hpp
 * Mesures de calage du pack de personnages : taille visée, position des yeux,
 * emprunts de marche.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

#include <assimp/matrix4x4.h>

#include <cstddef>

namespace artouste::render {

/* Hauteur cible (m) d'un zombie une fois recalé, comme pour le modèle statique
   (render::combat::Zombies) : le pack est exporté en centimètres, pivot au sol
   mais centré arbitrairement en X/Z. */
constexpr float TARGET_HEIGHT_M = 1.80f;

/* Place des yeux dans le repère de l'os de tête, le même pour tout le pack : X vers le
   haut, Y vers l'avant, Z sur le côté, en unités du fichier (environ 1 cm). Hauteurs
   relevées sur le visage de chaque variante, dans l'ordre du pack. Les déduire du point
   le plus avancé échouait : tête penchée ou mèche, les lueurs montaient sur le front. */
constexpr float YEUX_HAUT[]  = {9.0f, 8.8f, 10.4f, 9.8f, 9.4f, 10.5f, 10.3f, 10.2f, 10.2f};
constexpr float YEUX_AVANT   = 9.0f;
constexpr float YEUX_ECART   = 3.0f; /* de l'axe du visage à chaque oeil */

/* Variantes du pack animées sur place, et celle dont chacune emprunte les jambes (voir
   SkinnedModelMarche.cpp). Marches réelles : 4 rapide, 6 et 7 moyennes, 8 lente. */
struct EmpruntMarche {
    std::size_t receveur;
    std::size_t donneur;
};
constexpr EmpruntMarche EMPRUNTS_MARCHE[] = {{0, 6}, {1, 8}, {2, 7}, {3, 6}, {5, 7}};

inline mat4 toGlm(const aiMatrix4x4& a) {
    /* Assimp range par lignes, GLM par colonnes : la conversion transpose. */
    return mat4(a.a1,
                a.b1,
                a.c1,
                a.d1, /* */
                a.a2,
                a.b2,
                a.c2,
                a.d2, /* */
                a.a3,
                a.b3,
                a.c3,
                a.d3, /* */
                a.a4,
                a.b4,
                a.c4,
                a.d4);
}

} /* namespace artouste::render */

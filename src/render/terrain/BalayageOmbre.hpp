/*
 * BalayageOmbre.hpp
 * Ombre portée du relief, calculée sur la grille d'altitudes. Pour chaque point,
 * on cherche l'altitude sous laquelle le soleil est caché par le relief. Un seul
 * passage suffit, en partant du bord côté soleil : chaque point se déduit de son
 * voisin. Aucun appel OpenGL ici, pour que les tests s'en servent.
 *
 * Auteur : O. Booklage
 * Date : janvier 2027
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

namespace artouste::render {

/* Grille d'altitudes. Rangée 0 au nord, colonne 0 à l'ouest, pas en mètres. */
struct GrilleRelief {
    std::vector<float> hauteurs;
    int                cols = 0;
    int                rows = 0;
    float              dx   = 0.0f;
    float              dz   = 0.0f;
};

/* Altitude d'ombre d'un point que rien ne cache. */
inline constexpr float SANS_OMBRE = -10000.0f;

/* Par point : x, altitude sous laquelle il est à l'ombre ; y, distance au sol
   jusqu'au relief qui le cache (m), pour la largeur de la pénombre. */
inline std::vector<vec2> balayerOmbre(const GrilleRelief& g, const vec3& versSoleil) {
    std::vector<vec2> ombre(g.hauteurs.size(), vec2{SANS_OMBRE, 0.0f});
    const float       horizontal = std::hypot(versSoleil.x, versSoleil.z);
    if (g.cols < 2 || g.rows < 2 || horizontal < 1e-4f) {
        return ombre; /* soleil au zénith */
    }

    /* Direction du soleil en cases par mètre. On avance d'une case à la fois sur
       l'axe principal, le plus rapide des deux. */
    const float ux       = versSoleil.x / horizontal / g.dx;
    const float uz       = versSoleil.z / horizontal / g.dz;
    const bool  parCols  = std::abs(ux) >= std::abs(uz);
    const float principal = parCols ? ux : uz;
    const float pasM     = 1.0f / std::abs(principal);
    const float derive   = (parCols ? uz : ux) * pasM;
    const float chute    = pasM * versSoleil.y / horizontal;
    const int   sens     = principal > 0.0f ? 1 : -1;
    const int   nbLignes = parCols ? g.cols : g.rows;
    const int   nbPoints = parCols ? g.rows : g.cols;
    const auto  indice   = [&](int ligne, int point) {
        const int col = parCols ? ligne : point;
        const int row = parCols ? point : ligne;
        return static_cast<std::size_t>(row) * static_cast<std::size_t>(g.cols) +
               static_cast<std::size_t>(col);
    };

    /* Ce qui cache le soleil vu du voisin : son sol, ou ce qui le cachait déjà. */
    const auto obstacle = [&](std::size_t i) {
        return g.hauteurs[i] >= ombre[i].x ? vec2{g.hauteurs[i], 0.0f} : ombre[i];
    };

    const int   decalage = static_cast<int>(std::floor(derive));
    const float part     = derive - static_cast<float>(decalage);
    for (int n = 1; n < nbLignes; ++n) {
        const int ligne  = sens > 0 ? nbLignes - 1 - n : n;
        const int voisin = ligne + sens;
        for (int p = 0; p < nbPoints; ++p) {
            const int  a = std::clamp(p + decalage, 0, nbPoints - 1);
            const int  b = std::clamp(p + decalage + 1, 0, nbPoints - 1);
            const vec2 o = glm::mix(obstacle(indice(voisin, a)), obstacle(indice(voisin, b)), part);
            ombre[indice(ligne, p)] = vec2{o.x - chute, o.y + pasM};
        }
    }
    return ombre;
}

}  /* namespace artouste::render */

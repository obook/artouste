/*
 * BordsVitre.hpp
 * Prépare un vitrage pour le shader : découpe ses grands triangles et range
 * dans color.x la distance (m) au bord du panneau, donc aux montants.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Mesh.hpp"
#include "util/Math.hpp"

#include <algorithm>
#include <array>
#include <cmath>
#include <map>
#include <tuple>
#include <utility>
#include <vector>

namespace artouste::render {

/* Côté maximal d'un triangle : assez fin pour un liseré de quelques centimètres. */
inline constexpr float VITRE_MAILLE_M = 0.05f;

inline float distanceSegment(const vec3& p, const vec3& a, const vec3& b) {
    const vec3  ab = b - a;
    const float l2 = glm::dot(ab, ab);
    const float t  = l2 > 0.0f ? glm::clamp(glm::dot(p - a, ab) / l2, 0.0f, 1.0f) : 0.0f;
    return glm::length(p - (a + ab * t));
}

inline void marquerBords(std::vector<Vertex>& sommets, std::vector<unsigned int>& indices) {
    /* Une arête de bord n'appartient qu'à un triangle. Comparaison par position :
       les sommets sont dédoublés aux plis. */
    using Point = std::tuple<long, long, long>;
    const auto point = [](const vec3& p) {
        return Point{std::lround(p.x * 1e4f), std::lround(p.y * 1e4f), std::lround(p.z * 1e4f)};
    };
    std::map<std::pair<Point, Point>, std::pair<int, std::pair<vec3, vec3>>> aretes;
    for (std::size_t i = 0; i + 2 < indices.size(); i += 3) {
        for (std::size_t k = 0; k < 3; ++k) {
            const vec3& a = sommets[indices[i + k]].position;
            const vec3& b = sommets[indices[i + (k + 1) % 3]].position;
            auto&       e = aretes[std::minmax(point(a), point(b))];
            ++e.first;
            e.second = {a, b};
        }
    }
    std::vector<std::pair<vec3, vec3>> bords;
    for (const auto& [cle, e] : aretes) {
        if (e.first == 1) {
            bords.push_back(e.second);
        }
    }

    /* Chaque triangle est coupé par le milieu de son plus grand côté, jusqu'à la maille. */
    using Triangle = std::array<Vertex, 3>;
    std::vector<Triangle> pile;
    for (std::size_t i = 0; i + 2 < indices.size(); i += 3) {
        pile.push_back({sommets[indices[i]], sommets[indices[i + 1]], sommets[indices[i + 2]]});
    }
    sommets.clear();
    indices.clear();
    while (!pile.empty()) {
        const Triangle t = pile.back();
        pile.pop_back();
        std::size_t grand = 0;
        float       cote  = 0.0f;
        for (std::size_t k = 0; k < 3; ++k) {
            const float l = glm::length(t[k].position - t[(k + 1) % 3].position);
            if (l > cote) {
                cote  = l;
                grand = k;
            }
        }
        const Vertex& a = t[grand];
        const Vertex& b = t[(grand + 1) % 3];
        const Vertex& c = t[(grand + 2) % 3];
        if (cote > VITRE_MAILLE_M) {
            /* Normale laissée brute : le shader interpole de la même façon. */
            Vertex m;
            m.position = 0.5f * (a.position + b.position);
            m.normal   = 0.5f * (a.normal + b.normal);
            m.color    = a.color;
            m.uv       = 0.5f * (a.uv + b.uv);
            pile.push_back({a, m, c});
            pile.push_back({m, b, c});
            continue;
        }
        for (Vertex v : t) {
            float d = 1.0f;
            for (const auto& [p, q] : bords) {
                d = std::min(d, distanceSegment(v.position, p, q));
            }
            v.color.x = d;
            indices.push_back(static_cast<unsigned int>(sommets.size()));
            sommets.push_back(v);
        }
    }
}

}  /* namespace artouste::render */

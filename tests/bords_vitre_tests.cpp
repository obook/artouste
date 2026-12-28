/*
 * bords_vitre_tests.cpp
 * Tests du découpage des vitrages : maille respectée, aire gardée, distance au
 * bord du panneau.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/BordsVitre.hpp"

#include <catch2/catch_approx.hpp>
#include <catch2/catch_test_macros.hpp>

using namespace artouste::render;
using artouste::vec3;
using Catch::Approx;

TEST_CASE("Un panneau carré garde son aire et connaît la distance à son bord", "[vitre]") {
    /* Carré de 40 cm en deux triangles : la diagonale n'est pas un bord. */
    std::vector<Vertex> sommets(4);
    sommets[0].position = vec3{0.0f, 0.0f, 0.0f};
    sommets[1].position = vec3{0.4f, 0.0f, 0.0f};
    sommets[2].position = vec3{0.4f, 0.4f, 0.0f};
    sommets[3].position = vec3{0.0f, 0.4f, 0.0f};
    std::vector<unsigned int> indices{0, 1, 2, 0, 2, 3};

    marquerBords(sommets, indices);

    float aire = 0.0f;
    float loin = 0.0f;
    bool  maille = true;
    bool  distances = true;
    for (std::size_t i = 0; i < indices.size(); i += 3) {
        const vec3 a = sommets[indices[i]].position;
        const vec3 b = sommets[indices[i + 1]].position;
        const vec3 c = sommets[indices[i + 2]].position;
        aire += 0.5f * glm::length(glm::cross(b - a, c - a));
        maille = maille && glm::length(b - a) <= VITRE_MAILLE_M && glm::length(c - b) <= VITRE_MAILLE_M;
    }
    for (const Vertex& v : sommets) {
        const vec3& p = v.position;
        const float d = std::min({p.x, p.y, 0.4f - p.x, 0.4f - p.y});
        distances = distances && std::fabs(v.color.x - d) < 1e-4f;
        loin = std::max(loin, v.color.x);
    }
    CHECK(aire == Approx(0.16f));
    CHECK(maille);
    CHECK(distances);
    CHECK(loin == Approx(0.2f));
}

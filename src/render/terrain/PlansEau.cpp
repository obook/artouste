/*
 * PlansEau.cpp
 * Lecture de plans_eau.txt, altitude des nappes et rabot du relief.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/terrain/PlansEau.hpp"

#include <algorithm>
#include <cstdio>
#include <sstream>
#include <string>

namespace artouste::render {

namespace {

float croix(const vec2& o, const vec2& a, const vec2& b) noexcept {
    return (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x);
}

bool dansTriangle(const vec2& p, const vec2& a, const vec2& b, const vec2& c) noexcept {
    const float u = croix(a, b, p);
    const float v = croix(b, c, p);
    const float w = croix(c, a, p);
    return (u >= 0.0f && v >= 0.0f && w >= 0.0f) || (u <= 0.0f && v <= 0.0f && w <= 0.0f);
}

} /* namespace */

void PlansEau::lire(std::istream& texte, const VersMonde& versMonde) {
    m_bandes.clear();
    std::string ligne;
    int         n = 0;
    while (std::getline(texte, ligne)) {
        ++n;
        if (const auto diese = ligne.find('#'); diese != std::string::npos) {
            ligne.erase(diese);
        }
        std::istringstream mots(ligne);
        std::string        mot;
        if (!(mots >> mot)) {
            continue;
        }
        if (mot == "eau" || mot == "rabot") {
            Bande b;
            b.eau = mot == "eau";
            if (vec3 t{0.0f}; b.eau && (mots >> t.x >> t.y >> t.z)) {
                b.teinte = t;
            }
            m_bandes.push_back(b);
            continue;
        }
        std::istringstream nombres(ligne);
        float              lonA = 0.0f, latA = 0.0f, lonB = 0.0f, latB = 0.0f;
        Paire              p;
        if (m_bandes.empty() || !(nombres >> lonA >> latA >> lonB >> latB >> p.alt)) {
            std::fprintf(stderr, "[Terrain] plans_eau.txt, ligne %d ignorée.\n", n);
            continue;
        }
        versMonde(lonA, latA, p.a.x, p.a.y);
        versMonde(lonB, latB, p.b.x, p.b.y);
        Bande& b = m_bandes.back();
        b.mini   = glm::min(b.mini, glm::min(p.a, p.b));
        b.maxi   = glm::max(b.maxi, glm::max(p.a, p.b));
        b.paires.push_back(p);
    }
    std::erase_if(m_bandes, [](const Bande& b) { return b.paires.size() < 2; });
}

int PlansEau::nappes() const noexcept {
    return static_cast<int>(
        std::count_if(m_bandes.begin(), m_bandes.end(), [](const Bande& b) { return b.eau; }));
}

bool PlansEau::altitudeEn(const Bande& b, float x, float z, float& alt) noexcept {
    if (x < b.mini.x || x > b.maxi.x || z < b.mini.y || z > b.maxi.y) {
        return false;
    }
    const vec2 p{x, z};
    for (std::size_t i = 0; i + 1 < b.paires.size(); ++i) {
        const Paire& q = b.paires[i];
        const Paire& r = b.paires[i + 1];
        if (dansTriangle(p, q.a, q.b, r.b) || dansTriangle(p, q.a, r.b, r.a)) {
            alt = 0.5f * (q.alt + r.alt);
            return true;
        }
    }
    return false;
}

float PlansEau::raboter(float x, float z, float h) const noexcept {
    for (const Bande& b : m_bandes) {
        if (float alt = 0.0f; !b.eau && altitudeEn(b, x, z, alt)) {
            h = std::min(h, alt);
        }
    }
    return h;
}

float PlansEau::surface(float x, float z, float h) const noexcept {
    for (const Bande& b : m_bandes) {
        if (float alt = 0.0f; b.eau && altitudeEn(b, x, z, alt)) {
            h = std::max(h, alt);
        }
    }
    return h;
}

bool PlansEau::rabotDans(float x0, float z0, float x1, float z1) const noexcept {
    return std::any_of(m_bandes.begin(), m_bandes.end(), [&](const Bande& b) {
        return !b.eau && b.mini.x <= x1 && b.maxi.x >= x0 && b.mini.y <= z1 && b.maxi.y >= z0;
    });
}

void PlansEau::maillage(std::vector<Vertex>& sommets, std::vector<unsigned int>& indices) const {
    const vec3 haut{0.0f, 1.0f, 0.0f};
    for (const Bande& b : m_bandes) {
        if (!b.eau) {
            continue;
        }
        const auto debut = static_cast<unsigned int>(sommets.size());
        for (const Paire& p : b.paires) {
            sommets.push_back({{p.a.x, p.alt, p.a.y}, haut, b.teinte, {0.0f, 0.0f}});
            sommets.push_back({{p.b.x, p.alt, p.b.y}, haut, b.teinte, {0.0f, 0.0f}});
        }
        for (unsigned int i = 0; i + 1 < b.paires.size(); ++i) {
            const unsigned int k = debut + 2 * i;
            indices.insert(indices.end(), {k, k + 1, k + 3, k, k + 3, k + 2});
        }
    }
}

vec3 PlansEau::teinte() const noexcept {
    for (const Bande& b : m_bandes) {
        if (b.eau) {
            return b.teinte;
        }
    }
    return vec3{0.1f, 0.18f, 0.2f};
}

} /* namespace artouste::render */

/*
 * toit_batiment_tests.cpp
 * Toit d'un bâtiment (render/buildings/BuildingsGeometrie.hpp) : deux pans sur
 * une emprise de maison, toit plat juste sur une emprise concave. Du calcul
 * pur, sans contexte graphique.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

#include <catch2/catch_test_macros.hpp>
#include <catch2/matchers/catch_matchers_floating_point.hpp>

#include <cmath>
#include <vector>

#include "render/buildings/BuildingsGeometrie.hpp"

using namespace artouste;
using namespace artouste::render;
using Catch::Matchers::WithinAbs;

namespace {

const vec3 GRIS{0.5f, 0.5f, 0.5f};

struct Batiment {
    std::vector<Vertex>       v;
    std::vector<unsigned int> i;
    float                     sommet = 0.0f;

    /* Base à 100 m, gouttière à 6 m au-dessus par défaut. */
    Batiment(const std::vector<float>& px, const std::vector<float>& pz, float toit,
             bool ardoise = false, float hauteur = 6.0f, int facade = 0) {
        sommet = extruderBatiment(v, i, px, pz, 100.0f, hauteur, toit, ardoise, facade, GRIS, GRIS);
    }

    /* Plus haut point des murs (normale horizontale). */
    [[nodiscard]] float hautDesMurs() const {
        float h = 0.0f;
        for (const Vertex& s : v) {
            if (std::fabs(s.normal.y) < 0.01f) {
                h = std::max(h, s.position.y);
            }
        }
        return h;
    }

    /* Surface en plan des triangles de toit plat (normale verticale). */
    [[nodiscard]] float surfaceToitPlat() const {
        float s = 0.0f;
        for (std::size_t k = 0; k + 2 < i.size(); k += 3) {
            const Vertex& a = v[i[k]];
            const Vertex& b = v[i[k + 1]];
            const Vertex& c = v[i[k + 2]];
            if (a.normal.y > 0.99f) {
                s += 0.5f * std::fabs((b.position.x - a.position.x) * (c.position.z - a.position.z) -
                                      (c.position.x - a.position.x) * (b.position.z - a.position.z));
            }
        }
        return s;
    }
};

/* Maison de 10 m (est-ouest) sur 6 m. */
const std::vector<float> MAISON_X{0.0f, 10.0f, 10.0f, 0.0f};
const std::vector<float> MAISON_Z{0.0f, 0.0f, 6.0f, 6.0f};

} /* namespace */

TEST_CASE("Toit à deux pans : faîtage sur le grand axe, à la hauteur BD TOPO", "[toit]") {
    const Batiment b(MAISON_X, MAISON_Z, 3.0f); /* 3 m sur 3 m de demi-largeur : 45 degrés */
    REQUIRE_THAT(b.sommet, WithinAbs(109.0f, 1e-3));
    for (const Vertex& s : b.v) {
        if (std::fabs(s.position.y - 109.0f) < 1e-3f && s.normal.y > 0.01f) {
            REQUIRE_THAT(s.position.z, WithinAbs(3.0f, 1e-3)); /* faîtage au milieu */
        }
    }
    /* Les pignons montent jusqu'au faîtage : pas de jour sous le toit. */
    REQUIRE_THAT(b.hautDesMurs(), WithinAbs(109.0f, 1e-3));
}

TEST_CASE("Toit à deux pans : pente minimale selon le matériau", "[toit]") {
    /* Hauteur inconnue : pente minimale, 30 degrés, ou 40 pour l'ardoise. */
    REQUIRE_THAT(Batiment(MAISON_X, MAISON_Z, -1.0f).sommet, WithinAbs(106.0f + 3.0f * 0.5774f, 1e-3));
    REQUIRE_THAT(Batiment(MAISON_X, MAISON_Z, -1.0f, true).sommet,
                 WithinAbs(106.0f + 3.0f * 0.8391f, 1e-3));
}

TEST_CASE("Toit plat quand la BD TOPO le dit", "[toit]") {
    const Batiment b(MAISON_X, MAISON_Z, 0.2f);
    REQUIRE_THAT(b.sommet, WithinAbs(106.0f, 1e-3));
    REQUIRE_THAT(b.surfaceToitPlat(), WithinAbs(60.0f, 1e-2));
}

TEST_CASE("Toit plat sur un immeuble, même étroit", "[toit]") {
    /* Terrasse à 120 m, l'édicule de 2,6 m posé dessus. */
    const Batiment b(MAISON_X, MAISON_Z, 3.0f, false, 20.0f);
    REQUIRE_THAT(b.sommet, WithinAbs(122.6f, 1e-3));
    /* Terrasse, dessus de l'édicule (3 x 2,5) et d'un climatiseur (1,2 x 1,2). */
    REQUIRE_THAT(b.surfaceToitPlat(), WithinAbs(60.0f + 7.5f + 1.44f, 1e-2));
}

TEST_CASE("Toit plat d'une emprise en L : ni débord ni trou", "[toit]") {
    /* L de 10 x 10 privé d'un carré de 5 x 5 : 75 m². Depuis le sommet 0,
       un éventail couvrirait aussi le carré manquant (100 m²). */
    const std::vector<float> px{0.0f, 0.0f, 10.0f, 10.0f, 5.0f, 5.0f};
    const std::vector<float> pz{10.0f, 0.0f, 0.0f, 5.0f, 5.0f, 10.0f};
    const Batiment           b(px, pz, 3.0f); /* trop loin du rectangle : plat */
    REQUIRE_THAT(b.sommet, WithinAbs(106.0f, 1e-3));
    REQUIRE_THAT(b.surfaceToitPlat(), WithinAbs(75.0f, 1e-2));
}

TEST_CASE("Emprise trouée : la cour reste ouverte, son mur la regarde", "[toit]") {
    /* Carré de 10 m percé d'une cour de 4 m (2 à 6), relié au contour par un
       pont, comme l'écrit tools/fetch_buildings.py : 100 - 16 = 84 m². */
    const std::vector<float> px{0.0f, 10.0f, 10.0f, 6.0f, 6.0f, 2.0f, 2.0f, 6.0f, 10.0f, 0.0f};
    const std::vector<float> pz{0.0f, 0.0f, 10.0f, 6.0f, 2.0f, 2.0f, 6.0f, 6.0f, 10.0f, 10.0f};
    const Batiment           b(px, pz, 3.0f);
    REQUIRE_THAT(b.sommet, WithinAbs(106.0f, 1e-3)); /* trop loin du rectangle : plat */
    REQUIRE_THAT(b.surfaceToitPlat(), WithinAbs(84.0f, 1e-2));

    /* Mur ouest de la cour (x = 2) : sa normale pointe vers la cour, +x. */
    bool vu = false;
    for (const Vertex& s : b.v) {
        if (std::fabs(s.normal.y) < 0.01f && std::fabs(s.normal.z) < 0.01f &&
            std::fabs(s.position.x - 2.0f) < 1e-4f) {
            REQUIRE(s.normal.x > 0.99f);
            vu = true;
        }
    }
    REQUIRE(vu);
}

TEST_CASE("Façade : un nombre entier d'étages, la colonne de l'atlas dans l'UV", "[facade]") {
    /* 7 m de gouttière : deux étages de 3 m étirés, colonne 2 de l'atlas. */
    const Batiment b(MAISON_X, MAISON_Z, 0.2f, false, 7.0f, 2);
    float vMin = 1e9f, vMax = -1e9f;
    for (const Vertex& s : b.v) {
        if (std::fabs(s.normal.y) < 0.01f) {
            vMin = std::min(vMin, s.uv.y);
            vMax = std::max(vMax, s.uv.y);
        }
    }
    REQUIRE_THAT(vMin, WithinAbs(200.0f, 1e-3));
    REQUIRE_THAT(vMax, WithinAbs(202.0f, 1e-3));
}

TEST_CASE("Façades d'une carte : chaque bâtiment tire dans sa liste", "[facade]") {
    /* Numéros comptés à partir de 1, hors bornes ignorés. */
    const Facades f = choisirFacades({1, 4, 12, 14, 0, 99});
    REQUIRE(f.maisons == std::vector<int>{0, 3});
    REQUIRE(f.immeubles == std::vector<int>{11, 13});
    REQUIRE(f.tirer(6.0f, true, 5u) == 3);
    REQUIRE(f.tirer(20.0f, false, 4u) == 11);

    /* Carte muette, ou liste sans immeuble : les façades ordinaires. */
    REQUIRE(choisirFacades({}).maisons == std::vector<int>{0, 1, 2});
    REQUIRE(choisirFacades({8}).immeubles == std::vector<int>{11, 12});

    /* Bois et colombages (4 et 6) : seulement là où ils sont permis. */
    const Facades landes = choisirFacades({4, 5, 6});
    for (std::uint32_t t = 0; t < 6u; ++t) {
        REQUIRE(landes.tirer(6.0f, false, t) == 4);
    }
    REQUIRE(landes.tirer(6.0f, true, 0u) == 3);
    REQUIRE(choisirFacades({4, 6}).tirer(6.0f, false, 0u) == 0);
}

TEST_CASE("Bois : maisons basses, et petites sous un toit plat", "[facade]") {
    const auto permis = [](float longueur, float largeur, float hauteur, float toit) {
        return boisPermis({0.0f, longueur, longueur, 0.0f}, {0.0f, 0.0f, largeur, largeur}, hauteur, toit);
    };
    REQUIRE(permis(12.0f, 10.0f, 6.0f, 0.2f));        /* petite, toit plat */
    REQUIRE_FALSE(permis(20.0f, 12.0f, 6.0f, 0.2f));  /* grande, toit plat */
    REQUIRE(permis(20.0f, 12.0f, 6.0f, 3.0f));        /* grande, à deux pans */
    REQUIRE_FALSE(permis(12.0f, 10.0f, 9.0f, 3.0f));  /* trois niveaux */
}

TEST_CASE("Blockhaus : toit plat et aucun mur percé", "[facade]") {
    std::vector<Vertex>       v;
    std::vector<unsigned int> i;
    /* Mêmes dimensions qu'une maison à deux pans, hauteur de toit inconnue. */
    const float sommet = extruderBatiment(v, i, {0.0f, 12.0f, 12.0f, 0.0f}, {0.0f, 0.0f, 9.0f, 9.0f}, 100.0f,
                                          4.0f, -1.0f, false, 11, GRIS, GRIS, true);
    REQUIRE_THAT(sommet, WithinAbs(104.0f, 1e-3));
    for (const Vertex& s : v) {
        if (std::fabs(s.normal.y) < 0.01f) {
            REQUIRE(s.uv.x <= 0.0f);
        }
    }
}

TEST_CASE("Mur aveugle : seulement un petit côté", "[facade]") {
    /* Compte les sommets de mur aveugle (UV horizontal négatif), sous le toit. */
    const auto aveugles = [](float longueur, float largeur, float toit, float hauteur) {
        const std::vector<float> px{0.0f, longueur, longueur, 0.0f};
        const std::vector<float> pz{0.0f, 0.0f, largeur, largeur};
        const Batiment           b(px, pz, toit, false, hauteur);
        int                      n = 0;
        for (const Vertex& s : b.v) {
            n += std::fabs(s.normal.y) < 0.01f && s.uv.x < 0.0f ? 1 : 0;
        }
        return n;
    };
    REQUIRE(aveugles(30.0f, 12.0f, 0.2f, 12.0f) == 0); /* quatre niveaux, façade sur rue : percée */
    REQUIRE(aveugles(12.0f, 6.0f, 0.2f, 12.0f) > 0);   /* quatre niveaux, petit côté : nu */
    REQUIRE(aveugles(30.0f, 12.0f, 0.2f, 6.0f) > 0);   /* maison à toit plat : deux faces nues */
    REQUIRE(aveugles(14.0f, 10.0f, 3.0f, 6.0f) > 0);   /* à deux pans : pignons nus, même larges */

    /* Longues faces coupées en deux par un point du contour : le plus long
       segment est alors le pignon, qui doit rester nu quand même. */
    const Batiment b({0.0f, 7.0f, 14.0f, 14.0f, 7.0f, 0.0f}, {0.0f, 0.0f, 0.0f, 10.0f, 10.0f, 10.0f},
                     3.0f, false, 6.0f);
    for (const Vertex& s : b.v) {
        if (std::fabs(s.normal.x) > 0.9f) {
            REQUIRE(s.uv.x <= 0.0f);
        } else if (std::fabs(s.normal.z) > 0.9f) {
            REQUIRE(s.uv.x >= 0.0f);
        }
    }
}

TEST_CASE("Terrasse d'immeuble : édicule et climatiseurs dans l'emprise", "[facade]") {
    /* Immeuble de 30 x 12 m, 20 m de haut : des boîtes au-dessus du toit. */
    const std::vector<float> px{0.0f, 30.0f, 30.0f, 0.0f};
    const std::vector<float> pz{0.0f, 0.0f, 12.0f, 12.0f};
    const Batiment           b(px, pz, 3.0f, false, 20.0f, 3);
    REQUIRE_THAT(b.sommet, WithinAbs(122.6f, 1e-3));
    for (const Vertex& s : b.v) {
        if (s.position.y > 120.01f) {
            REQUIRE(s.position.x > 0.0f);
            REQUIRE(s.position.x < 30.0f);
            REQUIRE(s.position.z > 0.0f);
            REQUIRE(s.position.z < 12.0f);
        }
    }
    /* Une maison n'en reçoit pas. */
    REQUIRE_THAT(Batiment(MAISON_X, MAISON_Z, 0.2f).sommet, WithinAbs(106.0f, 1e-3));
}

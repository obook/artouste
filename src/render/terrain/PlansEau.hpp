/*
 * PlansEau.hpp
 * Retenues dont le relief a été levé à vide (plans_eau.txt) : une nappe plate posée
 * au bon niveau, et des bandes où le relief est raboté sous un ouvrage modélisé.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Mesh.hpp"
#include "util/Math.hpp"

#include <functional>
#include <istream>
#include <vector>

namespace artouste::render {

class PlansEau {
public:
    /* Conversion longitude, latitude vers le monde. */
    using VersMonde = std::function<void(float lon, float lat, float& x, float& z)>;

    /* Format (une bande par bloc, '#' pour un commentaire) :
           eau <r> <v> <b>                  nappe d'eau, sa teinte de 0 à 1
           rabot                            relief ramené sous une altitude
           <lon> <lat> <lon> <lat> <alt>    une paire de points par ligne
       Deux paires qui se suivent forment un quadrilatère. La nappe peut déborder sur
       la rive, le relief la cache. */
    void lire(std::istream& texte, const VersMonde& versMonde);

    [[nodiscard]] bool vide() const noexcept { return m_bandes.empty(); }
    [[nodiscard]] int  nappes() const noexcept;

    /* Altitude du relief h une fois raboté. */
    [[nodiscard]] float raboter(float x, float z, float h) const noexcept;
    /* Surface sur laquelle on se pose : l'eau là où elle couvre le relief h. */
    [[nodiscard]] float surface(float x, float z, float h) const noexcept;

    /* Faux si aucune bande à raboter ne touche ce rectangle. */
    [[nodiscard]] bool rabotDans(float x0, float z0, float x1, float z1) const noexcept;

    /* Maillage de toutes les nappes, la teinte dans la couleur des sommets. */
    void maillage(std::vector<Vertex>& sommets, std::vector<unsigned int>& indices) const;
    [[nodiscard]] vec3 teinte() const noexcept;

private:
    struct Paire {
        vec2  a{0.0f}, b{0.0f};
        float alt = 0.0f;
    };
    struct Bande {
        bool               eau = false;
        vec3               teinte{0.1f, 0.18f, 0.2f};
        std::vector<Paire> paires;
        vec2               mini{1e9f}, maxi{-1e9f};
    };

    /* Altitude de la bande en (x, z), ou faux en dehors. */
    static bool altitudeEn(const Bande& b, float x, float z, float& alt) noexcept;

    std::vector<Bande> m_bandes;
};

} /* namespace artouste::render */

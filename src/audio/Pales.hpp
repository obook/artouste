/*
 * Pales.hpp
 * Bruit des pales à n'importe quel régime, tiré de la boucle enregistrée au
 * plein régime. Ralentir la boucle rendait les pales sourdes, comme une bande
 * qui s'arrête : ici chaque battement garde à peu près son timbre, c'est
 * l'écart entre eux qui s'allonge. Au plein régime on retrouve la boucle,
 * échantillon pour échantillon.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include <array>
#include <cstddef>
#include <vector>

namespace artouste::audio {

class Pales {
public:
    /* 'boucle' est l'enregistrement mono au plein régime, 'periode' l'écart moyen
     * entre deux battements, en échantillons. */
    Pales(std::vector<float> boucle, float periode);

    /* Écrit 'n' échantillons au régime donné (1 = plein régime). */
    void lire(float* sortie, std::size_t n, float regime) noexcept;

    [[nodiscard]] std::size_t battements() const noexcept { return m_centres.size(); }

private:
    /* Un battement en cours : il va du centre du précédent à celui du suivant. */
    struct Grain {
        std::size_t battement = 0;
        float       position  = 0.0f;  /* depuis son centre, en échantillons de la boucle */
        float       pas       = 1.0f;  /* vitesse de lecture */
        bool        actif     = false;
    };

    [[nodiscard]] float ecart(std::size_t battement) const noexcept;
    [[nodiscard]] float valeur(const Grain& g) const noexcept;
    void                lancer(float pas) noexcept;

    std::vector<float>       m_boucle;
    std::vector<std::size_t> m_centres;
    std::array<Grain, 8>     m_grains{};
    std::size_t              m_dernier = 0;     /* dernier battement lancé */
    float                    m_attente = 0.0f;  /* chemin parcouru depuis son centre */
    bool                     m_centrePasse = true;
};

}  /* namespace artouste::audio */

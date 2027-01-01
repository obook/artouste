/*
 * OmbreRelief.hpp
 * Ombre des montagnes sur le sol et les arbres (voir BalayageOmbre.hpp). Le
 * calcul se fait dans un fil à part, à chaque fois que le soleil a assez tourné.
 * Les shaders fondent les deux dernières textures, pour que l'ombre glisse au
 * lieu de sauter. Elle a donc un cran de retard sur le soleil.
 *
 * Auteur : O. Booklage
 * Date : janvier 2027
 * Licence : GPL v2
 */

#pragma once

#include "render/terrain/BalayageOmbre.hpp"
#include "util/Math.hpp"

#include <array>
#include <future>
#include <vector>

namespace artouste::render {

class Shader;
class Terrain;

class OmbreRelief {
public:
    /* Unités de texture, à la suite de celles d'OmbreHelico. */
    static constexpr int UNITE_AVANT = 13;
    static constexpr int UNITE_APRES = 14;

    explicit OmbreRelief(const Terrain& terrain);
    ~OmbreRelief();
    OmbreRelief(const OmbreRelief&)            = delete;
    OmbreRelief& operator=(const OmbreRelief&) = delete;

    /* Suit le soleil et lie les deux textures. À appeler une fois par image. */
    void suivre(const vec3& versSoleil);

    /* Donne au shader, déjà actif, de quoi appeler ombreRelief(). 'origine' est
       l'origine de rendu. */
    void regler(Shader& shader, const vec3& origine) const;

private:
    void envoyer(unsigned int texture, const std::vector<vec2>& ombre) const;

    GrilleRelief                   m_grille;
    vec2                           m_coin{0.0f};       /* coin nord-ouest, monde */
    std::array<unsigned int, 2>    m_textures{};       /* avant, après */
    vec3                           m_soleilApres{0.0f};
    vec3                           m_soleilCalcul{0.0f};
    std::future<std::vector<vec2>> m_calcul;
    float                          m_fondu    = 1.0f;
    float                          m_force    = 0.0f;
    float                          m_penombre = 0.0f;
};

}  /* namespace artouste::render */

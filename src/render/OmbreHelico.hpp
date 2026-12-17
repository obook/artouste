/*
 * OmbreHelico.hpp
 * Carte d'ombre de l'appareil : sa profondeur vue du soleil (ou de la lune),
 * rendue dans une texture que le sol et les hélipads lisent pour s'assombrir.
 * L'ombre reprend ainsi la vraie silhouette, poutre en treillis comprise, et
 * épouse le relief. Seul l'appareil y est dessiné : une boîte de quelques
 * mètres autour de lui suffit, d'où une texture fine.
 * Un second canal, le voile, garde l'opacité des pièces translucides (disque
 * flou du rotor en régime, verrière) : elles n'écrivent pas la profondeur et
 * donnent une ombre légère.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

namespace artouste::render {

class OmbreHelico {
public:
    /* Unités de texture où la carte et son voile sont liés pour les shaders
       qui les lisent. */
    static constexpr int UNITE       = 10;
    static constexpr int UNITE_VOILE = 11;
    static constexpr int UNITE_PROF  = 12;  /* la carte lue sans comparaison */

    OmbreHelico();
    ~OmbreHelico();
    OmbreHelico(const OmbreHelico&)            = delete;
    OmbreHelico& operator=(const OmbreHelico&) = delete;

    [[nodiscard]] bool valide() const noexcept { return m_fbo != 0; }

    /* Ouvre la passe de profondeur : la carte devient la cible, vidée.
       'centre' est le centre de l'appareil et 'versLumiere' la direction de
       l'astre, dans le repère de rendu. Renvoie la matrice vue-projection de
       la lumière, à donner au shader de profondeur. */
    mat4 commencer(const vec3& centre, const vec3& versLumiere);

    /* Referme la passe : retour à l'écran et à sa fenêtre d'affichage. */
    void finir() const;

    /* Matrice qui mène un point du repère de rendu dans la carte : x, y en
       coordonnées de texture et z en profondeur, tous entre 0 et 1. */
    [[nodiscard]] const mat4& matrice() const noexcept { return m_matrice; }

    /* Profondeur où commence le voile, un peu avant l'appareil (MARGE_VOILE) : il
       ne tombe que sur ce qui est plus loin de l'astre. */
    [[nodiscard]] float centreZ() const noexcept { return m_centreZ; }

    void lier() const;

private:
    unsigned int m_fbo     = 0;
    unsigned int m_texture = 0;
    unsigned int m_voile   = 0;
    unsigned int m_lecteur = 0;  /* échantillonneur sans comparaison, pour UNITE_PROF */
    float        m_centreZ = 0.0f;
    int          m_ecran[4]{};
    mat4         m_matrice{1.0f};
};

}  /* namespace artouste::render */

/*
 * SkinnedModel.hpp
 * Modèle 3D "skinné" (animation squelettique) chargé depuis un glTF/.glb via
 * Assimp, distinct du render::Model statique (qui aplatit les transformations
 * de noeuds dans les sommets et ne connaît ni os ni animation). Pensé pour le
 * mode zombie : le pack fourni contient plusieurs variantes de personnages
 * (chacune sa géométrie et son squelette) et une animation de marche commune.
 *
 * Le modèle expose, par variante :
 *   - la géométrie skinnée (position/normale/uv + 4 os et 4 poids par sommet) ;
 *   - la liste de ses os (noeud du squelette + matrice de bind inverse) ;
 *   - une correction de recentrage/échelle (localFix), le pack étant exporté en
 *     centimètres et pivot arbitraire.
 * Et, pour l'animation :
 *   - poseAtTime(t) pose TOUT le squelette à l'instant t (bouclé) et renvoie la
 *     matrice globale de chaque noeud ;
 *   - boneMatrices(variante, poses) en déduit les matrices d'os finales, prêtes
 *     pour l'uniforme u_bones du shader de skinning.
 * Le calcul CPU est volontairement séparé du rendu : render::combat::Zombies
 * pose le squelette une fois par groupe de phase, puis dessine chaque variante
 * en instancié (voir l'approche par groupes de phase du mode zombie).
 *
 * Auteur : O. Booklage
 * Date : juillet 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Texture.hpp"
#include "util/Math.hpp"

#include <cstddef>
#include <filesystem>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace artouste::render {

class SkinnedModel {
public:
    /* Nombre maximal d'os par variante, borne de l'uniforme u_bones du shader.
       Les squelettes du pack en comptent ~40, cette marge est confortable. */
    static constexpr int MAX_BONES = 64;

    /* Un sommet skinné : jusqu'à quatre os influents (indices dans la liste
       d'os de SA variante) et leurs poids (normalisés, somme ~1). */
    struct SkinnedVertex {
        vec3 position{0.0f};
        vec3 normal{0.0f, 1.0f, 0.0f};
        vec2 uv{0.0f, 0.0f};
        int joints[4] = {0, 0, 0, 0};
        float weights[4] = {0.0f, 0.0f, 0.0f, 0.0f};
    };

    /* Une variante de personnage (femme A, homme C...) : sa géométrie et son
       squelette propres. */
    struct MeshData {
        std::vector<SkinnedVertex> vertices;
        std::vector<unsigned int> indices;
        std::vector<int> boneNode;    /* index du noeud dans m_nodes, par os */
        std::vector<mat4> boneOffset; /* matrice de bind inverse, par os */
        mat4 localFix{1.0f};          /* recentrage + cm->m propre à la variante */
        /* Ancrage des yeux (voir eyePoints) : os qui pilote la tête, -1 si la
           calibration n'a rien trouvé, et les deux points dans SON repère. */
        int  eyeBone = -1;
        vec3 eyeLocal[2]{vec3(0.0f), vec3(0.0f)};
    };

    /* Charge le modèle depuis un glTF/.glb via Assimp. Définie dans
       SkinnedModelLoad.cpp. */
    explicit SkinnedModel(const std::filesystem::path& path);

    [[nodiscard]] bool built() const noexcept { return m_built; }
    [[nodiscard]] std::size_t meshCount() const noexcept { return m_meshes.size(); }
    [[nodiscard]] const MeshData& mesh(std::size_t i) const { return m_meshes[i]; }
    [[nodiscard]] const Texture* texture() const noexcept { return m_texture.get(); }
    [[nodiscard]] float durationS() const noexcept { return m_durationS; }

    /* Pose tout le squelette à l'instant t (secondes, bouclé sur durationS) :
       renvoie la matrice globale (repère du modèle) de chaque noeud, dans
       l'ordre de m_nodes (un parent précède toujours ses enfants). Définie
       dans SkinnedModelAnim.cpp. */
    [[nodiscard]] std::vector<mat4> poseAtTime(float t) const;

    /* Matrices d'os finales d'une variante à partir des poses de poseAtTime :
       out[b] = localFix * globalInverse * globalNoeud(os_b) * offset_b. Prêtes
       telles quelles pour l'uniforme u_bones (la correction localFix est déjà
       intégrée, le shader n'a donc qu'à appliquer le skinning puis la matrice
       d'instance). Taille = nombre d'os de la variante (<= MAX_BONES). Définie
       dans SkinnedModelAnim.cpp. */
    [[nodiscard]] std::vector<mat4> boneMatrices(std::size_t meshIndex,
                                                 const std::vector<mat4>& globals) const;

    /* Les deux yeux d'une variante dans le repère du modèle (celui des matrices
       d'os fournies), à l'instant que ces matrices décrivent. Calibrés au
       chargement sur l'os qui pilote la tête, et non sur un point fixe du
       modèle : la tête s'écarte de 13 à 34 cm d'un tel point selon la variante
       et l'instant du cycle (soit plus qu'un crâne), ce qui faisait flotter les
       lueurs devant le visage. Renvoie faux si la variante n'a pas d'ancrage.
       Définie dans SkinnedModelAnim.cpp. */
    [[nodiscard]] bool eyePoints(std::size_t meshIndex, const std::vector<mat4>& bones,
                                 vec3& left, vec3& right) const;

    /* Décalage que le rendu retranche à la variante à l'instant t, en repère final.
       Le pied d'appui reste alors immobile au sol quand le personnage avance à la
       vitesse de sa marche (voir SkinnedModelMarche.cpp). Interpolé depuis une table
       précalculée ; t est bouclé comme dans poseAtTime. Définie dans
       SkinnedModelAnim.cpp. */
    [[nodiscard]] vec3 derive(std::size_t meshIndex, float t) const;

    /* Vitesse (m/s) à laquelle faire avancer la variante pour que ses pieds ne
       glissent pas. À reporter dans app::VITESSE_VARIANTE_MS. */
    [[nodiscard]] float vitesseMarche(std::size_t meshIndex) const {
        return m_vitesse[meshIndex];
    }

private:
    /* Après le chargement des maillages : mesure la pose réelle de chaque
       variante et en déduit son localFix. Défini dans SkinnedModelCalage.cpp. */
    void calibrerVariantes();

    /* Remplit m_derive, après calibrerVariantes. Défini dans SkinnedModelMarche.cpp. */
    void ancrerPieds(const std::vector<std::string>& noms);

    /* Donne une vraie marche aux variantes animées sur place. noms : nom de chaque
       noeud, dans l'ordre de m_nodes. Avant calibrerVariantes, qui mesure la pose.
       Défini dans SkinnedModelMarche.cpp. */
    void emprunterMarche(const std::vector<std::string>& noms);

    /* Exprime les deux lueurs d'yeux dans le repère de l'os de tête, par
       variante. Défini dans SkinnedModelMarche.cpp. */
    void ancrerYeux(const std::vector<std::string>& noms);

    /* Un noeud du squelette : sa transformation locale par défaut, son parent
       (index dans m_nodes, -1 pour la racine) et son canal d'animation
       éventuel (-1 si le noeud n'est pas animé). */
    struct Node {
        mat4 localDefault{1.0f};
        int parent = -1;
        int channel = -1;
    };

    /* Canal d'animation d'un noeud : trois pistes de clés (translation,
       rotation, échelle), horodatées en secondes. */
    struct Channel {
        std::vector<std::pair<float, vec3>> posKeys;
        std::vector<std::pair<float, quat>> rotKeys;
        std::vector<std::pair<float, vec3>> scaleKeys;
    };

    /* Poses mesurées sur le cycle pour suivre le pied d'appui : une tous les 3
       centièmes de seconde. */
    static constexpr int POSES_CYCLE = 241;

    std::vector<Node> m_nodes;
    std::vector<Channel> m_channels;
    std::vector<MeshData> m_meshes;
    std::vector<std::vector<vec3>> m_derive; /* par variante, POSES_CYCLE points (voir derive) */
    std::vector<float> m_vitesse;            /* par variante (voir vitesseMarche) */
    std::unique_ptr<Texture> m_texture;
    mat4 m_globalInverse{1.0f};
    float m_durationS = 0.0f;
    bool m_built = false;
};

} /* namespace artouste::render */

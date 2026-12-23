/*
 * Model.hpp
 * Modèle 3D chargé depuis un fichier : une liste de parties, chacune associant
 * un maillage et une texture. Le modèle possède toutes ses textures (rangées
 * dans un cache par chemin) ; les parties ne font qu'y pointer.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Mesh.hpp"
#include "render/Texture.hpp"

#include <filesystem>
#include <memory>
#include <string>
#include <unordered_map>
#include <vector>

namespace artouste::render {

class Shader;

/* Choix des parties à dessiner. On dessine les opaques d'abord, puis les
   translucides : c'est l'ordre correct pour que la transparence (blending)
   se mélange bien avec ce qui est derrière. */
enum class Pass { Opaque, Transparent, All };

/* Texture à afficher pour une partie : la livrée si elle est posée et que la
   partie est texturée, et, si une cible est donnée, seulement quand la partie
   porte cet atlas (la cellule glTF garde ainsi son intérieur). */
template <class T>
const T* textureAffichee(const T* origine, const T* livree, const T* cible) noexcept {
    if (livree != nullptr && origine != nullptr && (cible == nullptr || cible == origine)) {
        return livree;
    }
    return origine;
}

class Model {
public:
    Model() = default;

    /* Move-only : le modèle possède ses maillages (Mesh, non copiable) et ses
       textures (unique_ptr). On déclare explicitement la copie supprimée et le
       déplacement par défaut. Sans cette déclaration, MSVC tente d'instancier la
       copie de std::vector<Part> (donc la copie d'un Mesh, supprimée) en générant
       les fonctions spéciales de Model, et la compilation échoue. */
    Model(const Model&)            = delete;
    Model& operator=(const Model&) = delete;
    Model(Model&&)                 = default;
    Model& operator=(Model&&)      = default;

    /* Dessine les parties retenues par la passe demandée. L'appelant a déjà
       fixé la matrice u_model ; on règle ici, pour chaque partie, son opacité
       (u_opacity) et sa texture (unité 0). 'opacityScale' multiplie l'opacité de
       chaque partie, pour faire apparaître un modèle en fondu (le disque flou du
       rotor selon le régime, par exemple). */
    void draw(Shader& shader, Pass pass = Pass::All, float opacityScale = 1.0f) const;
    /* Comme draw, mais seulement les parties venues du nœud 'noeud' du fichier :
       plusieurs pièces mobiles chargées en un seul modèle (une seule copie de
       leur texture) se dessinent ainsi chacune avec sa propre pose. */
    void drawNoeud(Shader& shader, const std::string& noeud, Pass pass = Pass::All) const;

    [[nodiscard]] bool        empty() const noexcept { return m_parts.empty(); }
    [[nodiscard]] std::size_t partCount() const noexcept { return m_parts.size(); }

    /* Méthodes de construction, appelées par ModelLoader pendant le chargement. */

    /* Renvoie la texture du chemin donné, en la chargeant une seule fois :
       si elle est déjà dans le cache, on réutilise celle-ci. */
    const Texture* acquireTexture(const std::filesystem::path& path);

    /* Comme acquireTexture, mais pour une texture EMBARQUÉE dans le fichier
       modèle (glTF/.glb) plutôt que sur disque : key doit être unique par
       texture (par exemple sa référence Assimp "*N"), data/size ses octets
       bruts encodés (PNG/JPG). Voir ModelLoader::resolveTexture. */
    const Texture* acquireEmbeddedTexture(const std::string& key, const unsigned char* data,
                                          std::size_t size);

    /* Remplace, à l'affichage, la texture de toutes les parties texturées par
       celle-ci (livrée de rechange). Passer nullptr pour revenir aux textures
       d'origine. Les parties sans texture (le vitrage) ne sont pas touchées.
       Avec une cible, seules les parties qui portent cette texture changent. */
    void setLivery(const Texture* texture, const Texture* cible = nullptr) noexcept {
        m_livery      = texture;
        m_liveryCible = cible;
    }
    /* Texture de la première partie venue du nœud 'noeud', nullptr si aucune. */
    [[nodiscard]] const Texture* textureDuNoeud(const std::string& noeud) const;
    /* Ajoute une partie au modèle (maillage + texture + réglages de rendu). */
    void addPart(Mesh&& mesh, const Texture* texture, bool transparent = false,
                 float opacity = 1.0f, const Texture* relief = nullptr, std::string noeud = {});

    /* Mémorise les positions des sommets (repère local du modèle), pendant le
       chargement. Sert à retrouver le point de jonction réel entre deux pièces
       (le coude, le poignet), en cherchant la paire de sommets la plus proche. */
    void recordVertices(const std::vector<Vertex>& vertices,
                        const std::vector<unsigned int>& indices);
    [[nodiscard]] const std::vector<vec3>& positions() const noexcept { return m_positions; }
    /* Triangles du modèle entier, en indices dans positions(). */
    [[nodiscard]] const std::vector<unsigned int>& triangles() const noexcept { return m_triangles; }

private:
    /* Une partie du modèle : un morceau de géométrie avec sa texture et son
       réglage de transparence. */
    struct Part {
        Mesh           mesh;
        const Texture* texture     = nullptr;
        /* Carte de relief éventuelle, trouvée à côté de la texture au chargement
           (voir ModelLoader). Elle reste attachée à la pièce quand la livrée
           change : seule la couleur est repeinte, pas la tôle. */
        const Texture* relief      = nullptr;
        bool           transparent = false;
        float          opacity     = 1.0f;
        std::string    noeud;  /* nœud du fichier d'où vient la partie */
    };

    /* Dessine une partie si elle relève de la passe demandée. */
    void drawPart(Shader& shader, const Part& part, Pass pass, float opacityScale) const;

    std::vector<Part>                                        m_parts;
    std::unordered_map<std::string, std::unique_ptr<Texture>> m_textures;
    const Texture*                                           m_livery = nullptr;
    const Texture*                                           m_liveryCible = nullptr;
    std::vector<vec3>                                        m_positions;
    std::vector<unsigned int>                                m_triangles;
};

}  /* namespace artouste::render */

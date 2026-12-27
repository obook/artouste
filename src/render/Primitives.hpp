/*
 * Primitives.hpp
 * Fabrique des formes géométriques de base (boîte, plan, pales, disque)
 * par le calcul, sans modèle 3D importé. C'est ainsi qu'on construit
 * l'hélicoptère et le terrain. Chaque fonction renvoie les sommets et
 * indices (MeshData) prêts à devenir un Mesh.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Mesh.hpp"

#include <vector>

namespace artouste::render::primitives {

struct MeshData {
    std::vector<Vertex>       vertices;
    std::vector<unsigned int> indices;
};

/* Boîte centrée sur l'origine, définie par ses demi-dimensions. */
[[nodiscard]] MeshData box(const vec3& halfExtents, const vec3& color);

/*
 * Plan horizontal (y = 0) en damier, centré sur l'origine.
 * halfSize : demi-côté du plan (m) ; cells : nombre de cases par axe.
 */
[[nodiscard]] MeshData groundGrid(float halfSize, int cells, const vec3& colorA,
                                  const vec3& colorB);

/*
 * Jeu de pales réparties autour de l'axe Y, plus un moyeu central.
 * Les pales s'étendent dans le plan XZ ; l'animation se fait en faisant
 * tourner tout le rotor autour de Y au moment de l'affichage.
 */
[[nodiscard]] MeshData bladeSet(int count, float length, float chord, float thickness,
                                const vec3& color);

/*
 * Disque plat dans le plan XZ (normale +Y), centré sur l'origine.
 * Sert à dessiner l'ombre portée au sol.
 */
[[nodiscard]] MeshData disc(float radius, int segments, const vec3& color);

/*
 * Disque plat dégradé (plan XZ, normale +Y) pour l'ombre portée douce : le canal
 * rouge de la couleur vaut 0 au centre et 1 sur le pourtour. Le shader d'ombre s'en
 * sert pour estomper l'opacité vers le bord (contour flou).
 */
[[nodiscard]] MeshData softDisc(float radius, int segments);

/*
 * Sphère UV centrée sur l'origine, de rayon donné. 'rings' compte les tranches
 * en latitude, 'sectors' les quartiers en longitude. Sert aux petites lueurs
 * (strombo, tuyère) dessinées avec le shader plat.
 */
[[nodiscard]] MeshData sphere(float radius, int rings, int sectors, const vec3& color);

/*
 * Hélipad posé à plat (plan XZ, normale +Y), centré sur l'origine : un disque
 * sombre, un anneau près du bord et un grand H au centre. Sert à marquer la zone
 * de départ où l'appareil est posé et où le reset le ramène.
 */
/* Paroi cylindrique ouverte (sans fonds) : du plan y = 0 vers le bas jusqu'à
   y = -depth, couleur dégradée du haut vers le bas. Sert de jupe sous le disque
   d'un hélipad perché (plate-forme en surplomb du relief). */
[[nodiscard]] MeshData tube(float radius, float depth, int segments, const vec3& topColor,
                            const vec3& bottomColor);

/* Cône ouvert (sans fond) d'axe +X : pointe à l'origine, base à x = length. La
   coordonnée u de chaque sommet vaut 0 à la pointe et 1 à la base ; les normales
   sont celles de la paroi. Sert au faisceau du projecteur. */
[[nodiscard]] MeshData cone(float length, float halfAngleRad, int segments);

/* Pièce de révolution autour de l'axe X. Chaque point du profil est (x, rayon) ; la
   matière est à droite du sens de parcours : vers +X on dessine un extérieur, vers -X
   un intérieur. Arêtes vives entre deux segments. */
[[nodiscard]] MeshData revolution(const std::vector<vec2>& profil, int segments,
                                  const vec3& color);

[[nodiscard]] MeshData helipad(float radius, int segments, const vec3& padColor,
                               const vec3& ringColor, const vec3& letterColor);

}  /* namespace artouste::render::primitives */

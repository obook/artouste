/*
 * SkinnedModelCalage.cpp
 * Calage d'une variante de personnage sur sa pose réelle.
 *
 * Le rig applique sa propre échelle et une orientation Z-up, et chaque
 * variante est posée ailleurs dans la scène du pack : on mesure la sortie
 * effectivement posée plutôt que de croire le fichier.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "render/SkinnedModel.hpp"

#include "render/SkinnedModelReglages.hpp"

#include <limits>
#include <vector>

namespace artouste::render {

void SkinnedModel::calibrerVariantes() {
    /* --- Calibration de localFix, par variante, sur la pose RÉELLE ----------
     * Le rig applique déjà sa propre échelle (cm -> m) et une orientation Z-up,
     * et chaque variante est posée à un endroit différent de la scène du pack.
     * On mesure donc la sortie effectivement posée (os sans localFix) à t=0,
     * puis on construit localFix pour : remettre l'axe vertical sur Y (rotation
     * Z-up -> Y-up), recentrer en X/Z, poser les pieds à Y=0 et mettre à la
     * taille cible. Calibrer sur les sommets bruts (comme le modèle statique)
     * doublait l'échelle et ignorait la rotation, d'où des zombies invisibles. */
    {
        const std::vector<mat4> globals0 = poseAtTime(0.0f);
        /* Z-up (rig) -> Y-up (monde) : +Z devient +Y. */
        const mat4 zUpToYUp = glm::rotate(mat4(1.0f), -HALF_PI, vec3{1.0f, 0.0f, 0.0f});
        for (MeshData& md : m_meshes) {
            std::vector<mat4> bones(md.boneNode.size());
            for (std::size_t b = 0; b < md.boneNode.size(); ++b) {
                bones[b] = zUpToYUp * m_globalInverse *
                           globals0[static_cast<std::size_t>(md.boneNode[b])] * md.boneOffset[b];
            }
            vec3 lo{std::numeric_limits<float>::max()};
            vec3 hi{std::numeric_limits<float>::lowest()};
            for (const SkinnedVertex& sv : md.vertices) {
                mat4 skin(0.0f);
                for (int k = 0; k < 4; ++k) {
                    skin += sv.weights[k] * bones[static_cast<std::size_t>(sv.joints[k])];
                }
                const vec3 p = vec3(skin * vec4(sv.position, 1.0f));
                lo = glm::min(lo, p);
                hi = glm::max(hi, p);
            }
            const float height = hi.y - lo.y;
            const float scale = (height > 1e-4f) ? TARGET_HEIGHT_M / height : 1.0f;
            const vec3 center{(lo.x + hi.x) * 0.5f, lo.y, (lo.z + hi.z) * 0.5f};
            /* localFix appliqué à GAUCHE des os (voir boneMatrices) : d'abord la
               rotation Z-up -> Y-up, puis recentrage/pieds au sol, puis échelle. */
            md.localFix = glm::scale(mat4(1.0f), vec3{scale}) *
                          glm::translate(mat4(1.0f), -center) * zUpToYUp;
        }
    }
}

} /* namespace artouste::render */

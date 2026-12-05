/*
 * LoadedHelicopterInstruments.cpp
 * Les trois instruments FlightGear du tableau de bord (altimètre, vario,
 * anémomètre) : chargement de chaque cadran en cadran fixe plus aiguilles
 * (loadInstruments), pose sur la planche (poserSurPlanche), puis animation au
 * régime de vol (drawInstruments). Reproduit les animations des fichiers .xml
 * de FlightGear. Les autres cadrans de l'Alouette II sont dessinés (voir
 * LoadedHelicopterPlanche.cpp).
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "render/LoadedHelicopter.hpp"

#include "render/LoadedHelicopterDetail.hpp"
#include "render/PlacementCadran.hpp"
#include "render/Shader.hpp"

#include <algorithm>
#include <cmath>

namespace artouste::render {

using namespace heli_detail;

namespace {

/* Pose un instrument FlightGear sur un cadran de la planche, de normale
   'normale' : mis à la taille de la lunette, le fond de son boîtier sur le
   plan de la lunette, donc sa face devant la planche. Décalé vers la droite
   et le haut du pilote (m) comme les cadrans dessinés du poste 3dexport : de
   l'oeil, le flanc du cadran en relief le décentre (voir CadranDessine,
   LoadedHelicopterPlanche.cpp). */
mat4 placerSurCadran(const Model& cadranFixe, const CadranPoste& cadran, const vec3& normale,
                     float droite, float haut) {
    float xMin = 1e30f;
    float yMin = 1e30f;
    float yMax = -1e30f;
    for (const vec3& p : cadranFixe.positions()) {
        xMin = std::min(xMin, p.x);
        yMin = std::min(yMin, p.y);
        yMax = std::max(yMax, p.y);
    }
    const float echelle = cadran.diametre / (yMax - yMin);
    const vec3  x       = glm::normalize(normale);
    const vec3  y       = glm::normalize(vec3{0.0f, 1.0f, 0.0f} - x * x.y);
    const vec3  centre  = cadran.centre + y * haut - glm::cross(x, y) * droite;
    return placementCadran(centre, normale, echelle, -xMin * echelle);
}

}  /* namespace */

void LoadedHelicopter::poserSurPlanche(const std::filesystem::path& dir) {
    /* Disposition du manuel de vol (figure 2-5a) : vario et anémomètre en
       haut, altimètre au milieu. Les autres cadrans sont dessinés (voir
       LoadedHelicopterPlanche.cpp). */
    if (m_posteGltf) {
        const vec3& n = NORMALE_PLANCHE_3DEXPORT;
        m_vsiPlace    = placerSurCadran(m_vsiStatic, CADRAN_HAUT_CENTRE, n, 0.0015f, 0.0003f);
        m_asiPlace    = placerSurCadran(m_asiStatic, CADRAN_HAUT_DROITE, n, 0.0011f, 0.0003f);
        m_altPlace    = placerSurCadran(m_altStatic, CADRAN_MILIEU_CENTRE, n, 0.0016f, 0.0007f);
    } else {
        /* L'anémomètre y est dessiné d'après le manuel (voir LoadedHelicopterPlanche.cpp). */
        const vec3& n = NORMALE_CAPOT_SE3130;
        m_vsiPlace    = placerSurCadran(m_vsiStatic, CADRAN_VARIO_SE3130, n, 0.0f, 0.0f);
        m_altPlace    = placerSurCadran(m_altStatic, CADRAN_ALTIMETRE_SE3130, n, 0.0f, 0.0f);
        m_hasAsi      = false;
    }
    chargerPlanche(dir);
}

void LoadedHelicopter::loadInstruments(const std::filesystem::path& dir) {
    /* Altimètre animé : on charge alt.ac en quatre morceaux (cadran + 3 aiguilles).
       Les noms needle100 / needle1000 / needle10000 se contiennent en sous-chaîne :
       on les isole donc par NOM EXACT (préfixe '=' du filtre). */
    {
        const std::filesystem::path altFile = dir / "Interior/Panel/Instruments/alt/alt.ac";
        /* Cadran statique : on écarte les 3 aiguilles (par nom exact) et le verre. */
        m_altStatic = loadPart(
            altFile, {"=needle100", "=needle1000", "=needle10000", "vitre", "blur", "disc"});
        /* Aiguille des centaines : on garde needle100, on écarte les deux autres. */
        m_altN100 = loadPart(altFile, {"fond", "button", "face", "inhg", "=needle1000",
                                       "=needle10000", "vitre", "blur", "disc"});
        /* Aiguille des milliers. */
        m_altN1000 = loadPart(altFile, {"fond", "button", "face", "inhg", "=needle100",
                                        "=needle10000", "vitre", "blur", "disc"});
        /* Aiguille des dizaines de milliers. */
        m_altN10000 = loadPart(altFile, {"fond", "button", "face", "inhg", "=needle100",
                                         "=needle1000", "vitre", "blur", "disc"});
        m_hasAlt = !m_altN100.empty() || !m_altN1000.empty() || !m_altN10000.empty();
    }

    /* Vario (VSI) animé : on charge vsi.ac en deux morceaux. L'aiguille est l'objet
       "needle"; le reste (face, fond, vitre) forme le cadran fixe. */
    {
        const std::filesystem::path vsiFile = dir / "Interior/Panel/Instruments/vsi/vsi.ac";
        /* Cadran : on garde face + fond, on écarte l'aiguille et le verre "vitre"
           (opaque, il apparaîtrait comme un disque noir, comme pour l'altimètre). */
        m_vsiStatic = loadPart(vsiFile, {"needle", "vitre"});
        m_vsiNeedle = loadPart(vsiFile, {"face", "fond", "vitre"});   /* l'aiguille seule */
        m_hasVsi    = !m_vsiNeedle.empty();
    }

    /* Anémomètre (ASI) animé : on charge asi.ac en deux morceaux (cadran fixe +
       aiguille "needle"). Verre "vitre" exclu (opaque, disque noir sinon). */
    {
        const std::filesystem::path asiFile = dir / "Interior/Panel/Instruments/asi/asi.ac";
        m_asiStatic = loadPart(asiFile, {"needle", "vitre"});         /* face + fond */
        m_asiNeedle = loadPart(asiFile, {"face", "fond", "vitre"});   /* l'aiguille seule */
        m_hasAsi    = !m_asiNeedle.empty();
    }
}

void LoadedHelicopter::drawInstruments(Shader& shader, const mat4& root, float altitudeFt,
                                       float varioFpm, float airspeedKt) const {
    /* Poste 3dexport : la planche est dans la cellule, on n'y pose que les
       instruments animés. */
    if (!m_posteGltf) {
        drawModel(shader, m_panel, root, Pass::Opaque);
        /* Poignée de frein rotor : tirée le long du col quand le frein est serré. */
        const vec3 tirage =
            NORMALE_COL_SE3130 * (FREIN_ROTOR_COURSE_SE3130 * m_etatPlanche.freinRotor);
        drawModel(shader, m_freinRotor, root * glm::translate(mat4(1.0f), tirage), Pass::Opaque);
    }
    /* Les lampes de planche n'arrosent que les cadrans (u_planche, model.frag). */
    shader.setFloat("u_planche", 1.0f);
    if (!m_posteGltf) {
        drawModel(shader, m_facesPlanche, root, Pass::Opaque);
    }

    /* Altimètre animé (d'après alt.xml) : les trois aiguilles tournent autour de X
       avec l'altitude (en pieds), aux facteurs FlightGear : 0.36 deg/ft (centaines,
       un tour par 1000 ft), 0.036 (milliers) et 0.0036 (dizaines de milliers). */
    if (m_hasAlt) {
        const mat4 altBase = root * m_altPlace;
        const auto needleM = [&](float factor) {
            return altBase *
                   glm::rotate(mat4(1.0f), glm::radians(factor * altitudeFt), vec3{-1.0f, 0.0f, 0.0f});
        };
        drawModel(shader, m_altStatic, altBase, Pass::Opaque);
        drawModel(shader, m_altN10000, needleM(0.0036f), Pass::Opaque);
        drawModel(shader, m_altN1000, needleM(0.036f), Pass::Opaque);
        drawModel(shader, m_altN100, needleM(0.36f), Pass::Opaque);
    }

    /* Vario (VSI) animé : l'aiguille tourne autour de X selon la vitesse verticale,
       suivant la table non linéaire relevée sur le cadran (vsiNeedleAngleDeg). Le
       calage du zéro (VSI_ZERO_OFFSET_DEG) et le sens de rotation sont à confirmer
       en vol, comme cela a été fait pour l'altimètre. */
    if (m_hasVsi) {
        constexpr float VSI_ZERO_OFFSET_DEG = 0.0f;
        const mat4      vsiBase = root * m_vsiPlace;
        const float     angle   = vsiNeedleAngleDeg(varioFpm) + VSI_ZERO_OFFSET_DEG;
        const mat4      needleMat =
            vsiBase * glm::rotate(mat4(1.0f), glm::radians(angle), vec3{-1.0f, 0.0f, 0.0f});
        drawModel(shader, m_vsiStatic, vsiBase, Pass::Opaque);
        drawModel(shader, m_vsiNeedle, needleMat, Pass::Opaque);
    }

    /* Anémomètre animé : l'aiguille tourne autour de X selon la vitesse air, suivant la
       table non linéaire relevée sur les graduations du cadran (asiNeedleAngleDeg). */
    if (m_hasAsi) {
        const mat4      asiBase = root * m_asiPlace;
        const float     angle   = asiNeedleAngleDeg(airspeedKt);
        const mat4      needleMat =
            asiBase * glm::rotate(mat4(1.0f), glm::radians(angle), vec3{-1.0f, 0.0f, 0.0f});
        drawModel(shader, m_asiStatic, asiBase, Pass::Opaque);
        drawModel(shader, m_asiNeedle, needleMat, Pass::Opaque);
    }

    /* Cadrans dessinés : leurs aiguilles, les voyants et le compas. Sans
       planche (autre modèle essayé par ARTOUSTE_MODELE), rien à poser. */
    if (m_posteGltf || !m_panel.empty()) {
        dessinerPlanche(shader, root, airspeedKt);
    }

    shader.setFloat("u_planche", 0.0f);
}

}  /* namespace artouste::render */

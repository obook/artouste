/*
 * LoadedHelicopterInstruments.cpp
 * Les trois instruments FlightGear du tableau de bord (altimètre, vario,
 * anémomètre) : chargement de chaque cadran en cadran fixe plus aiguilles
 * (loadInstruments), pose sur la planche (poserSurPlanche), puis animation au
 * régime de vol (drawInstruments). Faces repeintes par
 * tools/modele/instruments_flightgear.py. Les autres cadrans sont dessinés
 * (voir LoadedHelicopterPlanche.cpp).
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "render/LoadedHelicopter.hpp"

#include "render/LoadedHelicopterDetail.hpp"
#include "render/PlacementCadran.hpp"
#include "render/PlancheBord.hpp"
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
    /* Cadrans seuls : sans leurs aiguilles, remplacées par m_aiguille, ni le
       verre (opaque, disque noir sinon). */
    m_altStatic = loadPart(dir / "Interior/Panel/Instruments/alt/alt.ac", {"needle", "vitre"});
    m_hasAlt    = !m_altStatic.empty();
    m_vsiStatic = loadPart(dir / "Interior/Panel/Instruments/vsi/vsi.ac", {"needle", "vitre"});
    m_hasVsi    = !m_vsiStatic.empty();
    m_asiStatic = loadPart(dir / "Interior/Panel/Instruments/asi/asi.ac", {"needle", "vitre"});
    m_hasAsi    = !m_asiStatic.empty();
}

void LoadedHelicopter::drawInstruments(Shader& shader, const mat4& root, float altitudeM,
                                       float varioMs, float vitesseKmh) const {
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

    /* Aiguille posée en 'x', devant une face de rayon 'r' ; longueur et largeur
       en rayons. */
    const auto lame = [&](const mat4& pose, float angle, float x, float r, float longueur = 0.85f,
                          float largeur = 0.08f) {
        const mat4 m = pose * glm::translate(mat4(1.0f), vec3{x, 0.0f, 0.0f}) *
                       glm::rotate(mat4(1.0f), glm::radians(angle), vec3{-1.0f, 0.0f, 0.0f}) *
                       glm::scale(mat4(1.0f), r * vec3{1.0f, longueur, largeur});
        drawModel(shader, m_aiguille, m, Pass::Opaque);
    };
    if (m_hasAlt) {
        const mat4 altBase = root * m_altPlace;
        drawModel(shader, m_altStatic, altBase, Pass::Opaque);
        lame(altBase, angleAltimetre(altitudeM, 10000.0f), 0.0008f, 0.0484f, 0.50f, 0.14f);
        lame(altBase, angleAltimetre(altitudeM, 1000.0f), 0.0014f, 0.0484f);
    }
    if (m_hasVsi) {
        drawModel(shader, m_vsiStatic, root * m_vsiPlace, Pass::Opaque);
        lame(root * m_vsiPlace, angleVario(varioMs), -0.0111f, 0.0474f);
    }
    if (m_hasAsi) {
        drawModel(shader, m_asiStatic, root * m_asiPlace, Pass::Opaque);
        lame(root * m_asiPlace, angleSur(GRAD_ANEMOMETRE_SE3130, vitesseKmh), -0.0125f, 0.0489f);
    }

    /* Cadrans dessinés : leurs aiguilles, les voyants et le compas. Sans
       planche (autre modèle essayé par ARTOUSTE_MODELE), rien à poser. */
    if (m_posteGltf || !m_panel.empty()) {
        dessinerPlanche(shader, root, vitesseKmh);
    }

    shader.setFloat("u_planche", 0.0f);
}

}  /* namespace artouste::render */

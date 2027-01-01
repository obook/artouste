/*
 * LoadedHelicopterDraw.cpp
 * Dessin de l'hélicoptère : orchestration (draw) puis la cellule et ses commandes
 * animées (drawAirframe), les rotors (drawRotors) et la passe transparente des
 * vitrages (drawVitrages). Les instruments du tableau de
 * bord sont dessinés par LoadedHelicopterInstruments.cpp.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "render/LoadedHelicopter.hpp"

#include <glad/glad.h>

#include "render/CommandesPoste.hpp"
#include "render/LoadedHelicopterDetail.hpp"
#include "render/Shader.hpp"

#include <cmath>

namespace artouste::render {

using namespace heli_detail;

void LoadedHelicopter::draw(Shader& shader, const mat4& base, float rotorAngle,
                            float rotorFraction, bool fullPilot, float rudder, float cyclicLong,
                            float cyclicLat, float collective, float altitudeM,
                            float varioMs, float vitesseKmh) const {
    /* Correction commune à tout l'appareil : demi-tour autour de l'axe vertical
       (le nez FlightGear est à l'opposé du nôtre) puis remontée pour poser les
       patins au sol. 'root' est la transformation de base de tout l'hélicoptère. */
    const mat4 correction = glm::translate(mat4(1.0f), vec3{0.0f, Y_OFFSET, 0.0f}) *
                            glm::rotate(mat4(1.0f), PI, vec3{0.0f, 1.0f, 0.0f});
    const mat4 root = base * correction;

    /* Passe opaque : cellule et commandes, instruments du tableau de bord, puis
       rotors. Enfin la passe transparente (vitrages). */
    drawAirframe(shader, root, fullPilot, rudder, cyclicLong, cyclicLat, collective);
    drawInstruments(shader, root, altitudeM, varioMs, vitesseKmh);
    drawRotors(shader, root, rotorAngle, rotorFraction, rudder, cyclicLong, cyclicLat, collective);
    /* Le pilote n'est allégé (fullPilot faux) que vu du poste. */
    drawVitrages(shader, root, !fullPilot);
}

void LoadedHelicopter::drawAirframe(Shader& shader, const mat4& root, bool fullPilot,
                                    float rudder, float cyclicLong, float cyclicLat,
                                    float collective) const {
    /* Fuselage (hors vitrages), intérieur et les deux occupants. Les pales du rotor
       principal sont traitées à part, en mélange, pour le fondu selon le régime. */
    if (!m_gltf) {
        drawModel(shader, m_interior, root, Pass::Opaque);
    }
    shader.setFloat("u_mat", m_matitePeinture);
    if (m_posteGltf) {
        /* Poste glTF : le nœud de la cellule seul ; ses commandes (nœuds
           commande-* du même modèle) se dessinent plus bas, chacune avec sa
           pose. */
        lampesFacesGltf(shader, true);
        shader.setMat4("u_model", root * m_fuselageFix);
        shader.setVec2("u_antenne", m_etatPlanche.antenne);
        m_fuselage.drawNoeud(shader, "fuselage", Pass::Opaque);
        shader.setVec2("u_antenne", vec2{0.0f});
        lampesFacesGltf(shader, false);
    } else {
        drawModel(shader, m_fuselage, root * m_fuselageFix, Pass::Opaque);
    }
    /* Arceau de protection du rotor de queue (jaune en livrée Gendarmerie). Il a
       été retiré du fuselage (alouette.ac) et rechargé en pièce séparée, donc il se
       dessine simplement à sa place, sans z-fighting. */
    if (!m_gltf) {
        drawModel(shader, m_tailGuard, root, Pass::Opaque);
        drawModel(shader, m_ouies, root, Pass::Opaque);
        drawModel(shader, m_turbine, root, Pass::Opaque);
        drawModel(shader, m_versionArmee ? m_tuyereManchon : m_tuyereCourbe, root, Pass::Opaque);
        /* Tige du fil de laine. Repère de la cellule glTF, où model.vert la fait
           plier. Le pied est sur le montant central, à mi-chemin entre la ceinture
           et le compas (BEJ, musée de Dax). */
        const mat4 tige = root * glm::rotate(mat4(1.0f), -PI / 2.0f, vec3{0.0f, 1.0f, 0.0f}) *
                          glm::translate(mat4(1.0f), TIGE_PIED);
        const vec2 fleche = TIGE_TREMBLEMENT * m_etatPlanche.antenne;
        shader.setVec2("u_antenne", fleche);
        drawModel(shader, m_antenne, tige, Pass::Opaque);
        shader.setVec2("u_antenne", vec2{0.0f});
        /* Le fil, modelé vers le bas, tourné dans sa direction au bout de la tige.
           Corps (avant, haut, droite) vers ce repère (droite, haut, avant). */
        const vec3 haut = -vec3{-m_etatPlanche.fil.z, m_etatPlanche.fil.y, m_etatPlanche.fil.x};
        const vec3 cote = glm::normalize(glm::cross(
            haut, std::abs(haut.x) < 0.9f ? vec3{1.0f, 0.0f, 0.0f} : vec3{0.0f, 0.0f, 1.0f}));
        const mat4 pose{vec4(cote, 0.0f), vec4(haut, 0.0f), vec4(glm::cross(cote, haut), 0.0f),
                        vec4(TIGE_BOUT + TIGE_FLECHE_BOUT * vec3{fleche.x, 0.0f, fleche.y}, 1.0f)};
        shader.setFloat("u_mat", MATITE_TISSU);
        drawModel(shader, m_filLaine, tige * pose, Pass::Opaque);
        shader.setFloat("u_mat", m_matitePeinture);
    }
    drawModel(shader, m_feux, root, Pass::Opaque);
    drawModel(shader, m_feuxAvant, root, Pass::Opaque);
    shader.setFloat("u_mat", 0.0f);
    /* Poste du FBX : commandes mobiles, pilotes figés à part. En vue cockpit,
       la caméra est dans la tête du pilote : on la retire, on voit son corps,
       ses bras et ses mains. */
    if (m_posteGltf) {
        const mat4 cellule = root * m_fuselageFix;
        /* Commandes conjuguées des deux sièges, chacune tournée autour de son
           pivot. */
        const auto commande = [&](const char* noeud, const mat4& pose) {
            shader.setMat4("u_model", root * pose * m_fuselageFix);
            m_fuselage.drawNoeud(shader, noeud, Pass::Opaque);
        };
        commande("commande-manche", poseManche(PIVOT_MANCHE, cyclicLong, cyclicLat));
        commande("commande-manche-copilote",
                 poseManche(PIVOT_MANCHE_COPILOTE, cyclicLong, cyclicLat));
        /* Collectifs : en vue cockpit, la pose trichée qui les fait voir
           (poseCollectifCockpit), ailleurs le vrai levier. */
        const auto poseDuCollectif = [&](const vec3& pivot, const vec3& poignee) {
            return fullPilot ? poseCollectif(pivot, collective)
                             : poseCollectifCockpit(pivot, poignee, collective);
        };
        const mat4 collectifPilote = poseDuCollectif(PIVOT_COLLECTIF, POIGNEE_COLLECTIF);
        commande("commande-collectif", collectifPilote);
        commande("commande-collectif-copilote",
                 poseDuCollectif(PIVOT_COLLECTIF_COPILOTE, POIGNEE_COLLECTIF_COPILOTE));
        commande("commande-palonnier-droit", posePalonnier(PIVOT_PALONNIER_DROIT, true, rudder));
        commande("commande-palonnier-gauche",
                 posePalonnier(PIVOT_PALONNIER_GAUCHE, false, rudder));
        commande("commande-palonnier-droit-copilote",
                 posePalonnier(PIVOT_PALONNIER_DROIT_COPILOTE, true, rudder));
        commande("commande-palonnier-gauche-copilote",
                 posePalonnier(PIVOT_PALONNIER_GAUCHE_COPILOTE, false, rudder));
        /* Poignée de frein rotor : tirée vers le pilote quand le frein est serré. */
        commande("commande-frein-rotor",
                 glm::translate(mat4(1.0f), NORMALE_PLANCHE_3DEXPORT *
                                                (FREIN_ROTOR_COURSE_GLTF * m_etatPlanche.freinRotor)));
        /* Pilote : le corps, puis ses bras posés par cinématique inverse, la
           main gauche sur la poignée du collectif, la droite sur celle du
           manche. Un modèle sans ces noeuds garde son pilote entier, figé. */
        shader.setFloat("u_mat", MATITE_TISSU);
        shader.setMat4("u_model", cellule);
        m_equipageDroit.drawNoeud(shader, "equipage-droit", Pass::Opaque);
        const auto membre = [&](const char* haut, const char* bas, const PoseBras& pose) {
            shader.setMat4("u_model", root * pose.bras * m_fuselageFix);
            m_equipageDroit.drawNoeud(shader, haut, Pass::Opaque);
            shader.setMat4("u_model", root * pose.avantBras * m_fuselageFix);
            m_equipageDroit.drawNoeud(shader, bas, Pass::Opaque);
        };
        const vec3 priseCollectif = vec3(collectifPilote * vec4(PRISE_COLLECTIF, 1.0f));
        const vec3 priseManche =
            vec3(poseManche(PIVOT_MANCHE, cyclicLong, cyclicLat) * vec4(PRISE_MANCHE, 1.0f));
        PoseBras gauche = poseBras(BRAS_PILOTE_GAUCHE, priseCollectif);
        gauche.avantBras =
            gauche.avantBras * rotationAvantBras(BRAS_PILOTE_GAUCHE, MAIN_GAUCHE_ROTATION_DEG);
        membre("equipage-droit-bras-g", "equipage-droit-avantbras-g", gauche);
        /* Main droite : le mannequin, tourné vers le manche, la présentait
           pouce à l'extérieur comme une main gauche ; symétrie de l'avant-bras. */
        PoseBras droit = poseBras(BRAS_PILOTE_DROIT, priseManche);
        droit.avantBras = droit.avantBras * symetrieAvantBras(BRAS_PILOTE_DROIT);
        membre("equipage-droit-bras-d", "equipage-droit-avantbras-d", droit);
        /* Jambes : l'avant de chaque pied sur sa pédale, hanche fixe. */
        const vec3 appuiGauche = vec3(posePalonnier(PIVOT_PALONNIER_GAUCHE, false, rudder) *
                                      vec4(APPUI_PALONNIER_GAUCHE, 1.0f));
        const vec3 appuiDroit  = vec3(posePalonnier(PIVOT_PALONNIER_DROIT, true, rudder) *
                                      vec4(APPUI_PALONNIER_DROIT, 1.0f));
        membre("equipage-droit-cuisse-g", "equipage-droit-jambe-g",
               poseBras(JAMBE_PILOTE_GAUCHE, appuiGauche, TENSION_JAMBE, 0.0f));
        membre("equipage-droit-cuisse-d", "equipage-droit-jambe-d",
               poseBras(JAMBE_PILOTE_DROITE, appuiDroit, TENSION_JAMBE, 0.0f));
        if (fullPilot) {
            drawModel(shader, m_tetePilote, cellule, Pass::Opaque);
        }
        drawModel(shader, m_equipageGauche, cellule, Pass::Opaque);
        shader.setFloat("u_mat", 0.0f);
        return;
    }
    drawModel(shader, m_versionArmee ? m_siegesArmee : m_sieges, root, Pass::Opaque);
    /* Inclinaison du manche cyclique (issue de yoke.xml) : tangage autour de l'axe
       latéral (notre Z), roulis autour de l'axe avant-arrière (notre X). */
    /* Débattement visuel réduit (15 et 10 degrés chez FlightGear) : au-delà, la main du
       pilote entre dans sa cuisse. Sans effet sur le pilotage. */
    const float cyclicPitch = glm::radians(cyclicLong * 9.0f);
    const float cyclicRoll  = glm::radians(cyclicLat * -6.0f);
    const mat4  cyclicR = glm::rotate(mat4(1.0f), cyclicPitch, vec3{0.0f, 0.0f, 1.0f}) *
                          glm::rotate(mat4(1.0f), cyclicRoll, vec3{1.0f, 0.0f, 0.0f});
    /* Manches cycliques devant chaque siège, conjugués. */
    for (const vec3& pied : {CYCLIC_PILOT_OFFSET, CYCLIC_COPILOT_OFFSET}) {
        drawModel(shader, m_cyclic,
                  root * glm::translate(mat4(1.0f), pied) * cyclicR, Pass::Opaque);
    }

    /* Palonniers devant chaque siège, conjugués : les deux pédales basculent en
       sens opposé, autour de l'axe latéral. */
    const float pedalAngle = glm::radians(rudder * -PEDALS_DEG);
    const auto pedalMat = [&](const vec3& offset, float angle) {
        return root * glm::translate(mat4(1.0f), offset) *
               glm::rotate(mat4(1.0f), angle, vec3{0.0f, 0.0f, 1.0f});
    };
    for (const vec3& pedales : {PEDALS_PILOT_OFFSET, PEDALS_COPILOT_OFFSET}) {
        drawModel(shader, m_pedalLeft, pedalMat(pedales, pedalAngle), Pass::Opaque);
        drawModel(shader, m_pedalRight, pedalMat(pedales, -pedalAngle), Pass::Opaque);
    }

    /* Levier de collectif à chaque siège : embase fixe au plancher, levier qui pivote
       autour de sa base. Il est modelé le long de l'axe X (poignée vers l'avant) ; on
       le redresse d'un angle de repos puis on le lève encore avec la commande, le tout
       en tournant autour de l'axe latéral (Z). Un angle négatif relève la poignée. */
    const float levee    = clamp(collective, 0.0f, 1.0f);
    const float leverDeg = -(COLLECTIVE_STAND_DEG + COLLECTIVE_RAISE_DEG * levee);
    const mat4  leverRot = glm::rotate(mat4(1.0f), glm::radians(leverDeg), vec3{0.0f, 0.0f, 1.0f});
    const float allonge =
        fullPilot ? 1.0f : COLLECTIVE_COCKPIT_ALLONGE + COLLECTIVE_COCKPIT_COURSE * levee;
    /* Transformation du levier relative à son embase (allonge, pivot puis grossissement). */
    const mat4 leverLocal = glm::scale(mat4(1.0f), vec3{COLLECTIVE_SCALE}) * leverRot *
                            glm::scale(mat4(1.0f), vec3{allonge, 1.0f, 1.0f});
    for (const vec3& embase : {COLLECTIVE_PILOT_OFFSET, COLLECTIVE_COPILOT_OFFSET}) {
        const mat4 colAt = root * glm::translate(mat4(1.0f), embase);
        drawModel(shader, m_collectiveBase, colAt * glm::scale(mat4(1.0f), vec3{COLLECTIVE_SCALE}),
                  Pass::Opaque);
        drawModel(shader, m_collectiveLever, colAt * leverLocal, Pass::Opaque);
    }

    dessinerEquipage(shader, root, fullPilot, rudder, cyclicR, leverLocal);
}

} /* namespace artouste::render */

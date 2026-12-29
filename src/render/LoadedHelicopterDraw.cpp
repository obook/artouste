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
    drawRotors(shader, root, rotorAngle, rotorFraction);
    /* Le pilote n'est allégé (fullPilot faux) que vu du poste. */
    drawVitrages(shader, root, !fullPilot);
}

void LoadedHelicopter::drawAirframe(Shader& shader, const mat4& root, bool fullPilot,
                                    float rudder, float cyclicLong, float cyclicLat,
                                    float collective) const {
    /* Fuselage (hors vitrages), intérieur et les deux occupants. Les pales du rotor
       principal sont traitées à part, en mélange, pour le fondu selon le régime. */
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
    if (!m_gltf) {
        drawModel(shader, m_interior, root, Pass::Opaque);
    }
    /* Arceau de protection du rotor de queue (jaune en livrée Gendarmerie). Il a
       été retiré du fuselage (alouette.ac) et rechargé en pièce séparée, donc il se
       dessine simplement à sa place, sans z-fighting. */
    if (!m_gltf) {
        drawModel(shader, m_tailGuard, root, Pass::Opaque);
        drawModel(shader, m_ouies, root, Pass::Opaque);
        /* Repère de la cellule glTF, où model.vert fait plier l'antenne. Le pied
           est décalé au croisement du montant central et de la ceinture. */
        constexpr vec3 ANTENNE_CROISEMENT{0.0f, -0.169f, 0.163f};
        shader.setVec2("u_antenne", m_etatPlanche.antenne);
        drawModel(shader, m_antenne,
                  root * glm::rotate(mat4(1.0f), -PI / 2.0f, vec3{0.0f, 1.0f, 0.0f}) *
                      glm::translate(mat4(1.0f), ANTENNE_CROISEMENT),
                  Pass::Opaque);
        shader.setVec2("u_antenne", vec2{0.0f});
    }
    drawModel(shader, m_feux, root, Pass::Opaque);
    drawModel(shader, m_feuxAvant, root, Pass::Opaque);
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
        return;
    }
    /* En vue cockpit, le pilote est dessiné sans tête, torse, jambes ni bras
       droit (chargés à part) : on anime ses membres au palonnier et au manche.
       Le copilote reste immobile ; seule la poignée de son manche suit le
       manche conjugué. En vues externes, les deux restent entiers et figés. */
    if (fullPilot) {
        drawModel(shader, m_pilot, root * glm::translate(mat4(1.0f), PILOT_OFFSET),
                  Pass::Opaque);
        drawModel(shader, m_pilot, root * glm::translate(mat4(1.0f), COPILOT_OFFSET),
                  Pass::Opaque);
    } else {
        drawModel(shader, m_pilotCockpit, root * glm::translate(mat4(1.0f), PILOT_OFFSET),
                  Pass::Opaque);
        drawModel(shader, m_copiloteCockpit, root * glm::translate(mat4(1.0f), COPILOT_OFFSET),
                  Pass::Opaque);
    }
    drawModel(shader, m_sieges, root, Pass::Opaque);
    if (fullPilot) {
        drawModel(shader, m_harnais, root, Pass::Opaque);  /* boucherait la vue arrière du cockpit */
    }
    /* Inclinaison du manche cyclique (issue de yoke.xml) : tangage autour de l'axe
       latéral (notre Z), roulis autour de l'axe avant-arrière (notre X), pivot à la
       base du manche. La même rotation servira à faire suivre l'avant-bras droit. */
    const float cyclicPitch = glm::radians(cyclicLong * 15.0f);
    const float cyclicRoll  = glm::radians(cyclicLat * -10.0f);
    const mat4  cyclicR = glm::rotate(mat4(1.0f), cyclicPitch, vec3{0.0f, 0.0f, 1.0f}) *
                          glm::rotate(mat4(1.0f), cyclicRoll, vec3{1.0f, 0.0f, 0.0f});
    /* Mouvement d'un manche, en tournant autour de sa base 'pivot'. */
    const auto manche = [&](const vec3& pivot) {
        return glm::translate(mat4(1.0f), pivot) * cyclicR * glm::translate(mat4(1.0f), -pivot);
    };

    if (!fullPilot) {
        /* Jambes du pilote : pivot à la hanche (issu de pilot.xml), rotation autour
           de l'axe latéral (notre Z), opposée d'une jambe à l'autre, ~10 deg par
           unité de palonnier. */
        const vec3  hip      = fgToAssimp(vec3{0.237f, 0.0f, -0.065f});
        const float legAngle = glm::radians(rudder * -10.0f);
        const auto  legMat   = [&](float angle) {
            return root * glm::translate(mat4(1.0f), PILOT_OFFSET) *
                   glm::translate(mat4(1.0f), hip) *
                   glm::rotate(mat4(1.0f), angle, vec3{0.0f, 0.0f, 1.0f}) *
                   glm::translate(mat4(1.0f), -hip);
        };
        drawModel(shader, m_legLeft, legMat(legAngle), Pass::Opaque);
        drawModel(shader, m_legRight, legMat(-legAngle), Pass::Opaque);

        const mat4 pilotBase  = root * glm::translate(mat4(1.0f), PILOT_OFFSET);
        const mat4 stickXform = manche(CYCLIC_PILOT_OFFSET);
        /* Haut du bras : laissé au repos. Il reste rattaché à l'épaule et tient le
           coude en place (donc aucun gonflement). */
        drawModel(shader, m_armUpper, pilotBase, Pass::Opaque);
        /* Poignée : elle suit rigidement le manche (même rotation autour de sa
           base), donc la prise reste parfaite. */
        drawModel(shader, m_grip, root * stickXform * glm::translate(mat4(1.0f), PILOT_OFFSET),
                  Pass::Opaque);
        /* Avant-bras : il pivote autour du coude pour rejoindre le poignet, qui a
           suivi la poignée sur le manche (voir forearmTransform) : raccord exact,
           sans trou. */
        const vec3 elbow  = PILOT_OFFSET + m_elbowLocal;
        const vec3 wrist0 = PILOT_OFFSET + m_wristLocal;
        const vec3 wrist1 = vec3(stickXform * vec4(wrist0, 1.0f));
        drawModel(shader, m_forearm,
                  forearmTransform(pilotBase, m_elbowLocal, elbow, wrist0, wrist1), Pass::Opaque);

        /* Poignée du copilote : elle suit son manche ; sa main, figée, reste en place. */
        drawModel(shader, m_grip,
                  root * manche(CYCLIC_COPILOT_OFFSET) * glm::translate(mat4(1.0f), COPILOT_OFFSET),
                  Pass::Opaque);
    }
    /* Palonniers devant chaque siège, conjugués : les deux pédales basculent en
       sens opposé (~15 deg par unité de palonnier), autour de l'axe latéral. */
    const float pedalAngle = glm::radians(rudder * -15.0f);
    const auto pedalMat = [&](const vec3& offset, float angle) {
        return root * glm::translate(mat4(1.0f), offset) *
               glm::rotate(mat4(1.0f), angle, vec3{0.0f, 0.0f, 1.0f});
    };
    for (const vec3& pedales : {PEDALS_PILOT_OFFSET, PEDALS_COPILOT_OFFSET}) {
        drawModel(shader, m_pedalLeft, pedalMat(pedales, pedalAngle), Pass::Opaque);
        drawModel(shader, m_pedalRight, pedalMat(pedales, -pedalAngle), Pass::Opaque);
    }
    /* Manches cycliques devant chaque siège, conjugués : ils s'inclinent avec la
       commande en vue cockpit, où les mains suivent ; figés en vues externes,
       comme les pilotes entiers qui les tiennent. */
    for (const vec3& pied : {CYCLIC_PILOT_OFFSET, CYCLIC_COPILOT_OFFSET}) {
        const mat4 pose = root * glm::translate(mat4(1.0f), pied);
        drawModel(shader, m_cyclic, fullPilot ? pose : pose * cyclicR, Pass::Opaque);
    }

    /* Levier de collectif à chaque siège : embase fixe au plancher, levier qui pivote
       autour de sa base. Il est modelé le long de l'axe X (poignée vers l'avant) ; on
       le redresse d'un angle de repos puis on le lève encore avec la commande, le tout
       en tournant autour de l'axe latéral (Z). Un angle négatif relève la poignée. */
    const float leverDeg = -(COLLECTIVE_STAND_DEG + COLLECTIVE_RAISE_DEG * clamp(collective, 0.0f, 1.0f));
    const mat4  leverRot = glm::rotate(mat4(1.0f), glm::radians(leverDeg), vec3{0.0f, 0.0f, 1.0f});
    /* Transformation du levier relative à son embase (grossissement puis pivot). */
    const mat4  leverLocal = glm::scale(mat4(1.0f), vec3{COLLECTIVE_SCALE}) * leverRot;

    struct Seat {
        vec3 pilot;       /* origine du pilote sur ce siège */
        vec3 collective;  /* origine du levier de collectif de ce siège */
    };
    const Seat seats[] = {
        {PILOT_OFFSET, COLLECTIVE_PILOT_OFFSET},
        {COPILOT_OFFSET, COLLECTIVE_COPILOT_OFFSET},
    };
    for (const Seat& s : seats) {
        /* Embase et levier du collectif. */
        const mat4 colAt = glm::translate(mat4(1.0f), s.collective);
        drawModel(shader, m_collectiveBase,
                  root * colAt * glm::scale(mat4(1.0f), vec3{COLLECTIVE_SCALE}), Pass::Opaque);
        drawModel(shader, m_collectiveLever, root * colAt * leverLocal, Pass::Opaque);

        /* Bras gauche : haut du bras laissé au repos (rattaché à l'épaule), avant-bras
           qui pivote au coude pour amener la main sur la poignée du levier. Même
           méthode que le bras droit sur le cyclique (rotation + léger étirement le long
           de l'os pour atteindre exactement la poignée, sans trou). */
        const mat4 pilotBaseL = root * glm::translate(mat4(1.0f), s.pilot);
        drawModel(shader, m_armUpperLeft, pilotBaseL, Pass::Opaque);

        /* Cible de prise = pommeau du levier, reculé de GRIP_DROP LE LONG DE LA TIGE
           (et non à la verticale du monde) : la main saisit la poignée juste sous le
           pommeau et y reste quel que soit l'angle du levier. Un simple décalage en Y
           tombait à côté de la tige à collectif bas (levier plus couché), d'où la main
           qui décrochait. La direction "vers la base" est l'axe +x local du levier
           transformé dans le monde ; le pivot du levier (sa base) et celui de la main
           (le coude) diffèrent, mais la cible restant sur la tige, la prise tient. */
        constexpr float GRIP_DROP = 0.05f;  /* m, recul de la prise sous le pommeau */
        const mat4 leverWorld = colAt * leverLocal;
        const vec3 alongShaft = glm::normalize(mat3(leverWorld) * vec3{1.0f, 0.0f, 0.0f});
        vec3       gripModel   = vec3(leverWorld * vec4(m_collectiveGripLocal, 1.0f));
        gripModel += alongShaft * GRIP_DROP;
        const vec3 elbow = s.pilot + m_elbowLeftLocal;
        const vec3 hand0 = s.pilot + m_handLeftLocal;          /* main au repos */
        drawModel(shader, m_forearmLeft,
                  forearmTransform(pilotBaseL, m_elbowLeftLocal, elbow, hand0, gripModel),
                  Pass::Opaque);
    }
}

} /* namespace artouste::render */

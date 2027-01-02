/*
 * LoadedHelicopterPilote.cpp
 * Équipage du modèle libre : pilote découpé en segments, posés sur les commandes,
 * et tenue selon la livrée.
 *
 * Les deux occupants partagent les mêmes segments. En vue cockpit, on ne dessine
 * pas la tête du pilote : la caméra est dedans.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "render/LoadedHelicopter.hpp"

#include "render/BrasPilote.hpp"
#include "render/LoadedHelicopterDetail.hpp"
#include "render/Model.hpp"

#include <algorithm>
#include <string>
#include <vector>

namespace artouste::render {

using namespace heli_detail;

namespace {

/* Une jambe ne se tend jamais tout à fait, et la hanche ne bouge pas. */
constexpr float TENSION_JAMBE_LIBRE = 0.98f;

/* Charge les objets 'garder' du pilote, et eux seuls. */
Model segment(const std::filesystem::path& fichier, const std::vector<std::string>& garder) {
    std::vector<std::string> sauter;
    for (const char* nom : {"tete", "casque", "corps", "manche", "brasd", "brasg", "avantbrasd",
                            "avantbrasg", "cuissed", "cuisseg", "jambed", "jambeg", "piedd",
                            "piedg", "maing", "maindposee", "maingposee"}) {
        if (std::find(garder.begin(), garder.end(), nom) == garder.end()) {
            /* '=' : nom exact, "brasg" est aussi dans "avantbrasg". */
            sauter.push_back(std::string("=") + nom);
        }
    }
    return loadPart(fichier, sauter);
}

/* Articulation entre deux segments : milieu des sommets de 'a' proches de 'b'. */
vec3 articulation(const Model& a, const Model& b) {
    constexpr float PROCHE = 0.03f; /* m */
    vec3 somme{0.0f};
    int  nombre = 0;
    for (const vec3& pa : a.positions()) {
        for (const vec3& pb : b.positions()) {
            if (glm::length(pa - pb) < PROCHE) {
                somme += pa;
                ++nombre;
                break;
            }
        }
    }
    return nombre > 0 ? somme / static_cast<float>(nombre) : vec3{0.0f};
}

/* Bout des avant-bras au repos (2,5 cm après la manche à gauche, sinon elle couvre
   le dos de la main), puis poignet sur chaque main. Les mains sont moulées
   sur leur poignée dans general_pilot.ac : la droite ("manche") dans le repère du
   pilote, la gauche ("mainG") dans celui du levier de collectif. */
const vec3 MANCHE_DROITE_BOUT{0.0577f, 0.1147f, -0.0765f};
const vec3 MANCHE_GAUCHE_BOUT{0.163f, -0.030f, 0.289f};
const vec3 POIGNET_DROIT{0.0596f, 0.0936f, -0.0615f};
const vec3 POIGNET_GAUCHE{0.091f, 0.077f, 0.013f};
/* Mains ouvertes du copilote ("mainDposee", "mainGposee") : repère du pilote, elles
   reposent sur ses cuisses. */
const vec3 POIGNET_DROIT_POSE{0.0755f, 0.0736f, -0.1201f};
const vec3 POIGNET_GAUCHE_POSE{0.0755f, 0.0799f, 0.1121f};
/* Pieds du pilote : reculés pour que la semelle s'appuie sur les barres des pédales
   au lieu de les traverser. Le gauche est aussi décalé de 2,2 cm vers le pupitre, pour
   être centré sur sa pédale. */
const vec3 PIED_SUR_PEDALE[2] = {{0.023f, 0.0f, 0.022f}, {0.023f, 0.0f, 0.0f}}; /* gauche, droit */
/* Pieds du copilote : à plat sur le plancher, en retrait des pédales. Ils basculent autour du
   talon (repère du pilote), puis reculent. */
const vec3      TALON{-0.464f, -0.314f, 0.0f};
constexpr float PIED_A_PLAT_DEG = 57.0f;
const vec3      PIED_AU_PLANCHER{0.245f, -0.014f, 0.0f};
/* Axe de la poignée ivoire du collectif, dans collective.ac : son bout et son talon. */
const vec3 COLLECTIF_BOUT{-0.345f, 0.0905f, 0.0f};
const vec3 COLLECTIF_TALON{-0.243f, 0.0800f, 0.0f};

}  /* namespace */

void LoadedHelicopter::chargerPilote(const std::filesystem::path& dir) {
    const std::filesystem::path pilote = dir / "Pilot/general_pilot.ac";
    m_buste      = segment(pilote, {"corps"});
    m_tete       = segment(pilote, {"tete"});
    m_casque     = segment(pilote, {"casque"});
    m_mainDroite = segment(pilote, {"manche"});
    m_mainGauche = segment(pilote, {"maing"});
    m_mainDroitePosee = segment(pilote, {"maindposee"});
    m_mainGauchePosee = segment(pilote, {"maingposee"});
    m_brasDroit  = {segment(pilote, {"brasd"}), segment(pilote, {"avantbrasd"})};
    m_brasGauche = {segment(pilote, {"brasg"}), segment(pilote, {"avantbrasg"})};
    m_jambes[0]  = {segment(pilote, {"cuisseg"}), segment(pilote, {"jambeg"})};
    m_jambes[1]  = {segment(pilote, {"cuissed"}), segment(pilote, {"jambed"})};
    /* Chaussures à part (tools/modele/chaussures.py), à la place des pieds du mannequin,
       qui ne servent plus qu'à trouver la cheville. */
    const std::filesystem::path chaussures = dir / "Pilot/chaussures.ac";
    m_pieds[0]   = loadPart(chaussures, {"=chaussured"});
    m_pieds[1]   = loadPart(chaussures, {"=chaussureg"});

    const auto relever = [&](Membre& m, const vec3& bout) {
        m.os = OsBras{articulation(m.haut, m_buste), articulation(m.haut, m.bas), bout};
    };
    relever(m_brasDroit, MANCHE_DROITE_BOUT);
    relever(m_brasGauche, MANCHE_GAUCHE_BOUT);
    relever(m_jambes[0], articulation(m_jambes[0].bas, segment(pilote, {"piedg"})));
    relever(m_jambes[1], articulation(m_jambes[1].bas, segment(pilote, {"piedd"})));

    /* Un segment ne partage pas ses textures avec les autres : à chacun ses tenues. */
    for (Model* m : {&m_buste, &m_tete, &m_casque, &m_mainDroite, &m_mainGauche, &m_mainDroitePosee,
                     &m_mainGauchePosee, &m_brasDroit.haut, &m_brasDroit.bas, &m_brasGauche.haut,
                     &m_brasGauche.bas, &m_jambes[0].haut, &m_jambes[0].bas, &m_jambes[1].haut,
                     &m_jambes[1].bas}) {
        loadPilotSkin(dir / "Pilot", *m);
    }
}

void LoadedHelicopter::dessinerEquipage(Shader& shader, const mat4& root, bool fullPilot,
                                        float rudder, const mat4& cyclicR,
                                        const mat4& leverLocal) const {
    const auto translation = [](const vec3& v) { return glm::translate(mat4(1.0f), v); };
    /* Rotation 'r' autour du point 'pivot'. */
    const auto autour = [&](const vec3& pivot, const mat4& r) {
        return translation(pivot) * r * translation(-pivot);
    };
    const auto appliquer = [](const mat4& m, const vec3& p) { return vec3(m * vec4(p, 1.0f)); };

    struct Place {
        vec3 pilote;
        vec3 cyclique;
        vec3 palonnier;
        vec3 collectif;
        bool tete;
        bool auxCommandes;  /* sinon mains sur les cuisses */
    };
    const Place places[] = {
        {PILOT_OFFSET, CYCLIC_PILOT_OFFSET, PEDALS_PILOT_OFFSET, COLLECTIVE_PILOT_OFFSET,
         fullPilot, true},
        {COPILOT_OFFSET, CYCLIC_COPILOT_OFFSET, PEDALS_COPILOT_OFFSET, COLLECTIVE_COPILOT_OFFSET,
         true, false},
    };
    /* Casques d'abord, brillants. Le reste est du tissu et de la peau, sans éclat. */
    for (const Place& p : places) {
        if (p.tete) {
            drawModel(shader, m_casque, root * translation(p.pilote), Pass::Opaque);
        }
    }
    shader.setFloat("u_mat", MATITE_TISSU);
    for (const Place& p : places) {
        const mat4 base = translation(p.pilote);
        drawModel(shader, m_buste, root * base, Pass::Opaque);
        if (p.tete) {
            drawModel(shader, m_tete, root * base, Pass::Opaque);
        }
        /* Pose un membre pour que son bout arrive en 'cible' (repère de la cellule).
           Rend la pose de son premier os. */
        const auto membre = [&](const Membre& m, const vec3& cible, float tension, float avance) {
            const PoseBras pose = poseBras(m.os, cible - p.pilote, tension, avance);
            drawModel(shader, m.haut, root * base * pose.bras, Pass::Opaque);
            drawModel(shader, m.bas, root * base * pose.avantBras, Pass::Opaque);
            return base * pose.bras;
        };
        /* Le mannequin a ses mains et ses pieds sur les commandes quand il est
           assis PILOTE_RELEVE plus bas. */
        const vec3 commandes = p.pilote - vec3{0.0f, PILOTE_RELEVE, 0.0f};

        /* Pieds : chacun bascule avec sa pédale, la jambe suit la cheville. */
        std::array<mat4, 2> cuisses; /* gauche, droite */
        for (std::size_t cote = 0; cote < 2; ++cote) {
            const float angle =
                glm::radians(p.auxCommandes ? rudder * (cote == 0 ? -PEDALS_DEG : PEDALS_DEG)
                                            : PIED_A_PLAT_DEG);
            const mat4 bascule = glm::rotate(mat4(1.0f), angle, vec3{0.0f, 0.0f, 1.0f});
            const mat4 pied =
                p.auxCommandes
                    ? autour(p.palonnier, bascule) * translation(commandes + PIED_SUR_PEDALE[cote])
                    : translation(commandes + PIED_AU_PLANCHER) * autour(TALON, bascule);
            drawModel(shader, m_pieds[cote], root * pied, Pass::Opaque);
            cuisses[cote] = membre(m_jambes[cote], appliquer(pied, m_jambes[cote].os.main),
                                   TENSION_JAMBE_LIBRE, 0.0f);
        }

        /* Mains libres : posées sur les cuisses, qu'elles suivent. */
        if (!p.auxCommandes) {
            drawModel(shader, m_mainDroitePosee, root * cuisses[1], Pass::Opaque);
            drawModel(shader, m_mainGauchePosee, root * cuisses[0], Pass::Opaque);
            membre(m_brasDroit, appliquer(cuisses[1], POIGNET_DROIT_POSE), TENSION_MAX,
                   EPAULE_AVANCE_MAX);
            membre(m_brasGauche, appliquer(cuisses[0], POIGNET_GAUCHE_POSE), TENSION_MAX,
                   EPAULE_AVANCE_MAX);
            continue;
        }

        /* Main droite : elle reste sur la poignée de yoke.ac, l'avant-bras la suit. */
        const mat4 droite =
            autour(p.cyclique, cyclicR) *
            translation(commandes + vec3{-CYCLIC_AVANCE, CYCLIC_ALLONGE, 0.0f});
        drawModel(shader, m_mainDroite, root * droite, Pass::Opaque);
        membre(m_brasDroit, appliquer(droite, POIGNET_DROIT), TENSION_MAX, EPAULE_AVANCE_MAX);

        /* Main gauche : sur la poignée du collectif. Son repère part du bout du levier,
           sans son allonge ni son grossissement, qui déformeraient la main. */
        const mat4 levier = translation(p.collectif) * leverLocal;
        const vec3 bout   = appliquer(levier, COLLECTIF_BOUT);
        const vec3 x      = glm::normalize(appliquer(levier, COLLECTIF_TALON) - bout);
        const vec3 z{0.0f, 0.0f, 1.0f};
        mat4       gauche(1.0f);
        gauche[0] = vec4(x, 0.0f);
        gauche[1] = vec4(glm::cross(z, x), 0.0f);
        gauche[3] = vec4(bout, 1.0f);
        drawModel(shader, m_mainGauche, root * gauche, Pass::Opaque);
        membre(m_brasGauche, appliquer(gauche, POIGNET_GAUCHE), TENSION_MAX, EPAULE_AVANCE_MAX);
    }
    shader.setFloat("u_mat", 0.0f);
}

} /* namespace artouste::render */

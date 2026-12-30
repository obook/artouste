/*
 * LoadedHelicopterPilote.cpp
 * Équipage du modèle libre : pilote découpé en segments, posés sur les commandes,
 * et tenue selon la livrée.
 *
 * Les deux occupants partagent les mêmes segments. En vue cockpit, on ne dessine
 * pas le buste ni la tête du pilote, qui masqueraient la planche de bord.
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
                            "piedg"}) {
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

/* Sommet de 'm' le plus loin de 'p' : le bout de la main vu du coude. */
vec3 plusLoin(const Model& m, const vec3& p) {
    vec3 bout = p;
    for (const vec3& q : m.positions()) {
        if (glm::length(q - p) > glm::length(bout - p)) {
            bout = q;
        }
    }
    return bout;
}

}  /* namespace */

void LoadedHelicopter::chargerPilote(const std::filesystem::path& dir) {
    const std::filesystem::path pilote = dir / "Pilot/general_pilot.ac";
    m_buste      = segment(pilote, {"tete", "casque", "corps"});
    m_poignee    = segment(pilote, {"manche"});
    m_brasDroit  = {segment(pilote, {"brasd"}), segment(pilote, {"avantbrasd"})};
    m_brasGauche = {segment(pilote, {"brasg"}), segment(pilote, {"avantbrasg"})};
    m_jambes[0]  = {segment(pilote, {"cuisseg"}), segment(pilote, {"jambeg"})};
    m_jambes[1]  = {segment(pilote, {"cuissed"}), segment(pilote, {"jambed"})};
    m_pieds[0]   = segment(pilote, {"piedg"});
    m_pieds[1]   = segment(pilote, {"piedd"});

    const auto relever = [&](Membre& m, const Model& bout) {
        m.os = OsBras{articulation(m.haut, m_buste), articulation(m.haut, m.bas),
                      articulation(m.bas, bout)};
    };
    relever(m_brasDroit, m_poignee);
    relever(m_brasGauche, m_poignee);
    m_brasGauche.os.main = plusLoin(m_brasGauche.bas, m_brasGauche.os.coude);
    relever(m_jambes[0], m_pieds[0]);
    relever(m_jambes[1], m_pieds[1]);

    /* Un segment ne partage pas ses textures avec les autres : à chacun ses tenues. */
    for (Model* m : {&m_buste, &m_poignee, &m_brasDroit.haut, &m_brasDroit.bas, &m_brasGauche.haut,
                     &m_brasGauche.bas, &m_jambes[0].haut, &m_jambes[0].bas, &m_jambes[1].haut,
                     &m_jambes[1].bas, &m_pieds[0], &m_pieds[1]}) {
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
        bool buste;
    };
    const Place places[] = {
        {PILOT_OFFSET, CYCLIC_PILOT_OFFSET, PEDALS_PILOT_OFFSET, COLLECTIVE_PILOT_OFFSET,
         fullPilot},
        {COPILOT_OFFSET, CYCLIC_COPILOT_OFFSET, PEDALS_COPILOT_OFFSET, COLLECTIVE_COPILOT_OFFSET,
         true},
    };
    for (const Place& p : places) {
        const mat4 base = translation(p.pilote);
        if (p.buste) {
            drawModel(shader, m_buste, root * base, Pass::Opaque);
        }
        /* Pose un membre pour que son bout arrive en 'cible' (repère de la cellule). */
        const auto membre = [&](const Membre& m, const vec3& cible, float tension, float avance) {
            const PoseBras pose = poseBras(m.os, cible - p.pilote, tension, avance);
            drawModel(shader, m.haut, root * base * pose.bras, Pass::Opaque);
            drawModel(shader, m.bas, root * base * pose.avantBras, Pass::Opaque);
        };
        /* Le mannequin a ses mains et ses pieds sur les commandes quand il est
           assis PILOTE_RELEVE plus bas. */
        const vec3 commandes = p.pilote - vec3{0.0f, PILOTE_RELEVE, 0.0f};

        /* Main droite (objet "manche" du pilote) : elle reste sur la poignée de
           yoke.ac, le poignet la suit. */
        const mat4 poignee =
            autour(p.cyclique, cyclicR) *
            translation(commandes + vec3{-CYCLIC_AVANCE, CYCLIC_ALLONGE, 0.0f});
        drawModel(shader, m_poignee, root * poignee, Pass::Opaque);
        membre(m_brasDroit, appliquer(poignee, m_brasDroit.os.main), TENSION_MAX,
               EPAULE_AVANCE_MAX);

        /* Main gauche : sur la tige du collectif, juste sous le pommeau. */
        constexpr float SOUS_POMMEAU = 0.05f; /* m */
        const mat4      levier       = translation(p.collectif) * leverLocal;
        const vec3      tige = glm::normalize(mat3(levier) * vec3{1.0f, 0.0f, 0.0f});
        membre(m_brasGauche, appliquer(levier, m_collectiveGripLocal) + tige * SOUS_POMMEAU,
               TENSION_MAX, EPAULE_AVANCE_MAX);

        /* Pieds : chacun bascule avec sa pédale, la jambe suit la cheville. */
        for (std::size_t cote = 0; cote < 2; ++cote) {
            const float angle = glm::radians(rudder * (cote == 0 ? -PEDALS_DEG : PEDALS_DEG));
            const mat4  pied =
                autour(p.palonnier, glm::rotate(mat4(1.0f), angle, vec3{0.0f, 0.0f, 1.0f})) *
                translation(commandes);
            drawModel(shader, m_pieds[cote], root * pied, Pass::Opaque);
            membre(m_jambes[cote], appliquer(pied, m_jambes[cote].os.main), TENSION_JAMBE_LIBRE,
                   0.0f);
        }
    }
}

} /* namespace artouste::render */

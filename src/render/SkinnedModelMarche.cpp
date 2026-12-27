/*
 * SkinnedModelMarche.cpp
 * Os des personnages : emprunt de jambes, ancrage des pieds au sol et des yeux
 * sur la tête.
 *
 * Emprunt : les personnages du pack dont l'animation reste sur place reçoivent
 * les jambes et le bassin d'un personnage qui marche.
 * Tous partagent le même squelette (mêmes os, mêmes repères, jambes de même
 * longueur à 5 % près) : les rotations se copient telles quelles. Le buste et
 * les bras gardent leur propre animation.
 *
 * Ancrage : la horde avance à vitesse constante, alors qu'un zombie boite et
 * avance par à-coups. On cale donc le personnage sur son pied d'appui, qui reste
 * immobile au sol ; c'est le corps qui prend l'à-coup.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "render/SkinnedModel.hpp"

#include "render/SkinnedModelReglages.hpp"

#include <algorithm>
#include <array>
#include <cctype>
#include <cstdio>
#include <iterator>
#include <limits>
#include <string>
#include <utility>

namespace artouste::render {

namespace {

/* Bassin en tête : son parent est la racine du squelette. */
constexpr std::array<const char*, 9> OS_MARCHE = {
    "Pelvis", "L Thigh", "L Calf", "L Foot", "L Toe0", "R Thigh", "R Calf", "R Foot", "R Toe0"};
constexpr std::size_t MOLLET = 2, PIED = 3;

/* "bip L Thigh003_0147" -> "bip L Thigh" : retire le numéro de noeud, puis le
   numéro de personnage, toujours sur trois chiffres. */
std::string nomOs(const std::string& nom) {
    std::string s = nom.substr(0, nom.rfind('_'));
    if (s.size() > 3 && std::isdigit(static_cast<unsigned char>(s[s.size() - 1])) != 0 &&
        std::isdigit(static_cast<unsigned char>(s[s.size() - 2])) != 0 &&
        std::isdigit(static_cast<unsigned char>(s[s.size() - 3])) != 0) {
        s.resize(s.size() - 3);
    }
    return s;
}

} /* namespace */

void SkinnedModel::emprunterMarche(const std::vector<std::string>& noms) {
    using Os = std::array<int, OS_MARCHE.size()>;
    const auto osDe = [&](const MeshData& md) {
        Os os;
        os.fill(-1);
        for (const int noeud : md.boneNode) {
            const std::string nom = nomOs(noms[static_cast<std::size_t>(noeud)]);
            for (std::size_t k = 0; k < OS_MARCHE.size(); ++k) {
                if (nom == std::string("bip ") + OS_MARCHE[k]) {
                    os[k] = noeud;
                }
            }
        }
        /* Os sans sommet propre (le maillage ne le cite pas) : on remonte. */
        if (os[0] < 0 && os[1] >= 0) {
            os[0] = m_nodes[static_cast<std::size_t>(os[1])].parent;
        }
        return os;
    };
    const auto canal = [&](int noeud) -> Channel* {
        const int c = noeud >= 0 ? m_nodes[static_cast<std::size_t>(noeud)].channel : -1;
        return c >= 0 ? &m_channels[static_cast<std::size_t>(c)] : nullptr;
    };
    /* Longueur d'un os : écart fixe avec son parent. */
    const auto longueur = [&](int noeud) {
        return glm::length(vec3(m_nodes[static_cast<std::size_t>(noeud)].localDefault[3]));
    };

    for (const EmpruntMarche& e : EMPRUNTS_MARCHE) {
        if (e.receveur >= m_meshes.size() || e.donneur >= m_meshes.size()) {
            continue;
        }
        const Os r = osDe(m_meshes[e.receveur]);
        const Os d = osDe(m_meshes[e.donneur]);
        if (r[0] < 0 || d[0] < 0 || r[MOLLET] < 0 || d[MOLLET] < 0 || r[PIED] < 0 || d[PIED] < 0) {
            std::fprintf(stderr, "[SkinnedModel] variante %zu : os de jambe introuvables.\n",
                         e.receveur);
            continue;
        }
        for (std::size_t k = 0; k < OS_MARCHE.size(); ++k) {
            const Channel* de = canal(d[k]);
            Channel*       a  = canal(r[k]);
            if (de != nullptr && a != nullptr) {
                a->rotKeys = de->rotKeys;
            }
        }
        /* Racine : elle porte le balancement du corps. Hauteur ramenée à la longueur des
           jambes du receveur, sinon ses pieds flotteraient ou passeraient sous le sol. */
        const Channel* de = canal(m_nodes[static_cast<std::size_t>(d[0])].parent);
        Channel*       a  = canal(m_nodes[static_cast<std::size_t>(r[0])].parent);
        if (de != nullptr && a != nullptr) {
            const float echelle = (longueur(r[MOLLET]) + longueur(r[PIED])) /
                                  (longueur(d[MOLLET]) + longueur(d[PIED]));
            a->rotKeys = de->rotKeys;
            a->posKeys = de->posKeys;
            for (auto& cle : a->posKeys) {
                cle.second *= echelle;
            }
        }
    }
}

void SkinnedModel::ancrerYeux(const std::vector<std::string>& noms) {
    for (std::size_t mi = 0; mi < m_meshes.size() && mi < std::size(YEUX_HAUT); ++mi) {
        MeshData& md = m_meshes[mi];
        for (std::size_t b = 0; b < md.boneNode.size(); ++b) {
            if (nomOs(noms[static_cast<std::size_t>(md.boneNode[b])]) != "bip Head") {
                continue;
            }
            const mat4 tete = glm::inverse(md.boneOffset[b]); /* repère de l'os -> maillage */
            md.eyeBone      = static_cast<int>(b);
            md.eyeLocal[0]  = vec3(tete * vec4(YEUX_HAUT[mi], YEUX_AVANT, -YEUX_ECART, 1.0f));
            md.eyeLocal[1]  = vec3(tete * vec4(YEUX_HAUT[mi], YEUX_AVANT, YEUX_ECART, 1.0f));
        }
    }
}

void SkinnedModel::ancrerPieds(const std::vector<std::string>& noms) {
    /* Épaisseur (m) au-dessus du point le plus bas où un sommet compte comme posé. */
    constexpr float CONTACT_M = 0.02f;
    const auto mediane = [](std::vector<float>& v) {
        const auto milieu = v.begin() + static_cast<std::ptrdiff_t>(v.size() / 2);
        std::nth_element(v.begin(), milieu, v.end());
        return *milieu;
    };

    std::vector<std::vector<mat4>> poses;
    for (int s = 0; s < POSES_CYCLE; ++s) {
        /* Dernière pose juste avant la boucle : à la durée exacte, le temps repart de 0. */
        const float t = m_durationS * static_cast<float>(s) / static_cast<float>(POSES_CYCLE - 1);
        poses.push_back(poseAtTime(std::min(t, m_durationS * 0.9999f)));
    }

    m_derive.assign(m_meshes.size(), {});
    m_vitesse.assign(m_meshes.size(), 0.0f);
    if (m_durationS <= 1e-4f) {
        return;
    }
    for (std::size_t mi = 0; mi < m_meshes.size(); ++mi) {
        const MeshData&    md = m_meshes[mi];
        std::vector<int>   piedDe(md.boneNode.size(), -1); /* 0 gauche, 1 droit */
        std::size_t        bassin = 0;
        for (std::size_t b = 0; b < md.boneNode.size(); ++b) {
            const std::string nom = nomOs(noms[static_cast<std::size_t>(md.boneNode[b])]);
            if (nom.find("Foot") != std::string::npos || nom.find("Toe") != std::string::npos) {
                piedDe[b] = nom.find(" L ") != std::string::npos ? 0 : 1;
            } else if (nom == "bip Pelvis") {
                bassin = b;
            }
        }
        std::vector<const SkinnedVertex*> semelles;
        std::vector<int>                  cote;
        for (const SkinnedVertex& sv : md.vertices) {
            for (int k = 0; k < 4; ++k) {
                const int pied = piedDe[static_cast<std::size_t>(sv.joints[k])];
                if (sv.weights[k] > 0.5f && pied >= 0) {
                    semelles.push_back(&sv);
                    cote.push_back(pied);
                }
            }
        }
        std::vector<vec3>& derive = m_derive[mi];
        derive.assign(static_cast<std::size_t>(POSES_CYCLE), vec3{0.0f});
        if (semelles.empty()) {
            continue;
        }

        const std::size_t cycle = derive.size() - 1; /* la dernière pose est la première */
        std::vector<vec2> pas(cycle, vec2{0.0f});
        std::vector<vec2> hanches(cycle, vec2{0.0f});
        std::vector<vec3> avant;
        float             basAvant = 0.0f;
        for (std::size_t s = 0; s < derive.size(); ++s) {
            const std::vector<mat4> os = boneMatrices(mi, poses[s]);
            std::vector<vec3>       ici;
            float                   bas = std::numeric_limits<float>::max();
            for (const SkinnedVertex* sv : semelles) {
                mat4 peau(0.0f);
                for (int k = 0; k < 4; ++k) {
                    peau += sv->weights[k] * os[static_cast<std::size_t>(sv->joints[k])];
                }
                ici.push_back(vec3(peau * vec4(sv->position, 1.0f)));
                bas = std::min(bas, ici.back().y);
            }
            derive[s].y = bas;
            if (s < cycle) {
                const vec3 h = vec3(os[bassin] * glm::inverse(md.boneOffset[bassin])[3]);
                hanches[s]   = vec2{h.x, h.z};
            }
            if (s > 0) {
                /* Les deux pieds peuvent toucher : celui qui porte est celui qui recule le
                   plus, l'autre traîne vers l'avant. */
                bool pose = false;
                for (int pied = 0; pied < 2; ++pied) {
                    std::vector<float> dx, dz;
                    for (std::size_t i = 0; i < ici.size(); ++i) {
                        if (cote[i] == pied && avant[i].y < basAvant + CONTACT_M &&
                            ici[i].y < bas + CONTACT_M) {
                            dx.push_back(ici[i].x - avant[i].x);
                            dz.push_back(ici[i].z - avant[i].z);
                        }
                    }
                    if (dx.empty()) {
                        continue;
                    }
                    /* Au pire immobile : le corps ne repart jamais en arrière. */
                    const vec2 recul{mediane(dx), std::min(0.0f, mediane(dz))};
                    if (!pose || recul.y < pas[s - 1].y) {
                        pas[s - 1] = recul;
                    }
                    pose = true;
                }
                if (!pose && s > 1) { /* changement de pied : on garde l'élan */
                    pas[s - 1] = pas[s - 2];
                }
            }
            avant    = std::move(ici);
            basAvant = bas;
        }

        /* Moyenne glissante de cinq pas (0,15 s) : arrondit le passage d'un pied à l'autre,
           que l'oeil prendrait pour un à-coup. */
        std::vector<vec2> doux(cycle, vec2{0.0f});
        vec2              total{0.0f};
        for (std::size_t s = 0; s < cycle; ++s) {
            for (std::size_t k = 0; k < 5; ++k) {
                doux[s] += pas[(s + cycle + k - 2) % cycle] / 5.0f;
            }
            total += doux[s];
        }
        /* total : l'opposé du chemin parcouru en un cycle. Le retirer à vitesse constante
           laisse l'avance que la horde donne au personnage. */
        const vec2 moyen = total / static_cast<float>(cycle);
        m_vitesse[mi]    = -total.y / m_durationS;
        vec2       cumul{0.0f}, centre{0.0f};
        for (std::size_t s = 0; s < derive.size(); ++s) {
            derive[s].x = cumul.x;
            derive[s].z = cumul.y;
            if (s < cycle) {
                centre += (hanches[s] - cumul) / static_cast<float>(cycle);
                cumul += doux[s] - moyen;
            }
        }
        for (vec3& d : derive) { /* bassin au-dessus de la position, en moyenne */
            d.x += centre.x;
            d.z += centre.y;
        }
    }
}

} /* namespace artouste::render */

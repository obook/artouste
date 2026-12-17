/*
 * PlanTournage.cpp
 * Lecture du fichier de plans de tournage (voir PlanTournage.hpp).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/tournage/PlanTournage.hpp"

#include <algorithm>
#include <sstream>

namespace artouste::app::tournage {

namespace {

/* Lit les nombres attendus ; faux s'il en manque un. */
template <typename... T>
bool nombres(std::istringstream& mots, T&... v) {
    return (static_cast<bool>(mots >> v) && ...);
}

/* Lit une action (vue, hud, livree, champ, temps, atterrissage, turbine
   demarrer) ; message d'erreur sinon. */
std::optional<Action> lireAction(const std::string& mot, std::istringstream& mots,
                                 std::string& erreur) {
    Action a;
    std::string v;
    if (mot == "vue") {
        a.type = Action::Type::Vue;
        mots >> v;
        if (v == "cockpit") {
            a.vue.type = Vue::Type::Cockpit;
        } else if (v == "orbite") {
            a.vue.type = Vue::Type::Orbite;
            float r = 0.0f, h = 0.0f, d = 0.0f;
            if (mots >> r) {
                if (!nombres(mots, h, d)) {
                    erreur = "vue orbite : rayon hauteur deg/s attendus";
                    return std::nullopt;
                }
                a.vue.rayon = r;
                a.vue.hauteur = h;
                a.vue.degresParS = d;
            }
        } else if (v == "solaire") {
            a.vue.type = Vue::Type::Solaire;
        } else if (v == "sol") {
            a.vue.type = Vue::Type::Sol;
        } else if (v == "poursuite") {
            a.vue.type = Vue::Type::Poursuite;
        } else if (v == "passage") {
            a.vue.type = Vue::Type::Passage;
            if (!nombres(mots, a.vue.lon, a.vue.lat, a.vue.hauteurSol)) {
                erreur = "vue passage : lon lat hauteur attendus";
                return std::nullopt;
            }
        } else {
            erreur = "vue inconnue : " + v;
            return std::nullopt;
        }
    } else if (mot == "hud") {
        a.type = Action::Type::Hud;
        mots >> v;
        if (v == "aucun") {
            a.hud = Hud::Aucun;
        } else if (v == "complet") {
            a.hud = Hud::Complet;
        } else if (v == "coins") {
            a.hud = Hud::Coins;
        } else {
            erreur = "hud inconnu : " + v;
            return std::nullopt;
        }
    } else if (mot == "livree") {
        a.type = Action::Type::Livree;
        mots >> v;
        if (v == "blanche") {
            a.livree = render::Livery::Blanche;
        } else if (v == "gendarmerie") {
            a.livree = render::Livery::Gendarmerie;
        } else if (v == "armee") {
            a.livree = render::Livery::ArmeeDeTerre;
        } else if (v == "protection-civile") {
            a.livree = render::Livery::ProtectionCivile;
        } else {
            erreur = "livrée inconnue : " + v;
            return std::nullopt;
        }
    } else if (mot == "champ" || mot == "temps") {
        a.type = mot == "champ" ? Action::Type::Champ : Action::Type::Temps;
        if (!nombres(mots, a.valeur)) {
            erreur = mot + " : valeur attendue";
            return std::nullopt;
        }
    } else if (mot == "atterrissage") {
        a.type = Action::Type::Atterrissage;
    } else if (mot == "turbine") {
        mots >> v;
        if (v != "demarrer") {
            erreur = "a ... turbine : seul \"demarrer\" est possible";
            return std::nullopt;
        }
        a.type = Action::Type::TurbineDemarrer;
    } else {
        erreur = "directive inconnue : " + mot;
        return std::nullopt;
    }
    return a;
}

} /* namespace */

Lecture lirePlan(std::istream& texte, int numero) {
    Lecture     resultat;
    Plan        plan;
    bool        dansLePlan = false;
    bool        trouve     = false;
    std::string ligne;
    int         n = 0;

    const auto echec = [&](const std::string& message) {
        resultat.erreur = "ligne " + std::to_string(n) + " : " + message;
        return resultat;
    };

    while (std::getline(texte, ligne)) {
        ++n;
        if (const auto diese = ligne.find('#'); diese != std::string::npos) {
            ligne.erase(diese);
        }
        ligne.erase(std::remove(ligne.begin(), ligne.end(), '\r'), ligne.end());
        std::istringstream mots(ligne);
        std::string mot;
        if (!(mots >> mot)) {
            continue;
        }
        if (mot == "plan") {
            int k = 0;
            if (!(mots >> k)) {
                return echec("plan : numéro attendu");
            }
            if (dansLePlan) {
                break; /* fin du plan demandé */
            }
            dansLePlan = k == numero;
            trouve = trouve || dansLePlan;
            plan.numero = k;
            continue;
        }
        if (!dansLePlan) {
            continue;
        }

        if (mot == "carte") {
            if (!(mots >> plan.carte)) {
                return echec("carte : nom attendu");
            }
        } else if (mot == "heure") {
            if (!nombres(mots, plan.heure)) {
                return echec("heure : valeur attendue");
            }
        } else if (mot == "depart") {
            std::string premier;
            mots >> premier;
            std::istringstream lon(premier);
            if (premier == "pad") {
                plan.departPad = true;
            } else if ((lon >> plan.lon) && nombres(mots, plan.lat, plan.hauteurSol, plan.cap)) {
                plan.departPad = false;
            } else {
                return echec("depart : \"pad\" ou lon lat hauteur cap attendus");
            }
        } else if (mot == "turbine") {
            std::string v;
            mots >> v;
            if (v != "regime" && v != "froid") {
                return echec("turbine : regime ou froid");
            }
            plan.turbineRegime = v == "regime";
        } else if (mot == "route") {
            PointRoute p;
            if (!nombres(mots, p.lon, p.lat, p.hauteurSol)) {
                return echec("route : lon lat hauteur attendus");
            }
            plan.route.push_back(p);
        } else if (mot == "duree") {
            if (!nombres(mots, plan.duree)) {
                return echec("duree : valeur attendue");
            }
        } else {
            float t = 0.0f;
            if (mot == "a") {
                if (!(mots >> t >> mot)) {
                    return echec("a : instant et directive attendus");
                }
            }
            std::string erreur;
            const std::optional<Action> action = lireAction(mot, mots, erreur);
            if (!action) {
                return echec(erreur);
            }
            plan.evenements.push_back(Evenement{t, *action});
        }
    }

    if (!trouve) {
        resultat.erreur = "plan " + std::to_string(numero) + " introuvable";
        return resultat;
    }
    if (plan.carte.empty()) {
        resultat.erreur = "plan " + std::to_string(numero) + " : carte manquante";
        return resultat;
    }
    if (!plan.departPad && !plan.turbineRegime) {
        resultat.erreur = "plan " + std::to_string(numero) +
                          " : turbine froide seulement au départ du pad";
        return resultat;
    }
    for (const Evenement& e : plan.evenements) {
        if (e.action.type == Action::Type::TurbineDemarrer && plan.turbineRegime) {
            resultat.erreur = "plan " + std::to_string(numero) +
                              " : turbine demarrer avec une turbine déjà au régime";
            return resultat;
        }
    }
    plan.numero = numero;
    std::stable_sort(plan.evenements.begin(), plan.evenements.end(),
                     [](const Evenement& a, const Evenement& b) { return a.t < b.t; });
    resultat.plan = plan;
    return resultat;
}

} /* namespace artouste::app::tournage */

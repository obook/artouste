/*
 * ReglagesQualite.cpp
 * Niveaux de qualité graphique et valeurs proposées ligne par ligne.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/ReglagesQualite.hpp"

#include <limits>
#include <span>

namespace artouste::app {

namespace {

struct Choix {
    int         valeur;
    const char* libelle; /* nul : le nombre lui-même */
};

/* Du plus léger au plus coûteux. */
constexpr int   ARBRES_NORMAL = 1'600'000;
constexpr Choix ARBRES[]  = {{0, "non"}, {200'000, "min"}, {600'000, "moyen"},
                             {ARBRES_NORMAL, "normal"}};
constexpr Choix MSAA[]    = {{0, "aucun"}, {2, "2x"}, {4, "4x"}, {8, "8x"}};
constexpr Choix SOMMETS[] = {{300'000, "simplifié"}, {1'200'000, "normal"}, {0, "complet"}};
constexpr Choix TUILES[]  = {{0, "éteintes"}, {4096, "réduites"}, {8192, "normales"},
                             {16384, "larges"}};

/* Liste et champ d'une ligne numérique. Vide pour Qualite et Relief. */
std::span<const Choix> choixDe(LigneReglage ligne) {
    switch (ligne) {
        case LigneReglage::Arbres: return ARBRES;
        case LigneReglage::Msaa: return MSAA;
        case LigneReglage::Sommets: return SOMMETS;
        case LigneReglage::Tuiles: return TUILES;
        case LigneReglage::Qualite:
        case LigneReglage::Relief: break;
    }
    return {};
}

int ReglagesQualite::* champDe(LigneReglage ligne) {
    switch (ligne) {
        case LigneReglage::Arbres: return &ReglagesQualite::arbres;
        case LigneReglage::Msaa: return &ReglagesQualite::msaa;
        case LigneReglage::Sommets: return &ReglagesQualite::sommets;
        case LigneReglage::Tuiles: return &ReglagesQualite::tuiles;
        case LigneReglage::Qualite:
        case LigneReglage::Relief: break;
    }
    return nullptr;
}

/* Coût d'une valeur : zéro sommet veut dire "tout dessiner". */
int rang(LigneReglage ligne, int valeur) {
    return (ligne == LigneReglage::Sommets && valeur == 0) ? std::numeric_limits<int>::max()
                                                           : valeur;
}

/* 1600000 -> "1 600 000". */
std::string nombreEspace(int valeur) {
    std::string texte = std::to_string(valeur);
    for (std::size_t i = texte.size(); i > 3;) {
        i -= 3;
        texte.insert(i, " ");
    }
    return texte;
}

} /* namespace */

ReglagesQualite reglagesDe(Qualite niveau) {
    ReglagesQualite r;
    if (niveau == Qualite::Legere) {
        r.arbres  = 200'000;
        r.msaa    = 0;
        r.sommets = 300'000;
        r.tuiles  = 4096;
    } else if (niveau == Qualite::Elevee) {
        r.relief = true;
        r.tuiles = 16384;
    }
    return r;
}

Qualite qualiteDe(const ReglagesQualite& r) {
    for (const Qualite q : {Qualite::Legere, Qualite::Normale, Qualite::Elevee}) {
        if (r == reglagesDe(q)) {
            return q;
        }
    }
    return Qualite::Personnalisee;
}

Qualite qualiteConseillee(double ms) {
    /* 60 images par seconde laissent 16,7 ms. La marge couvre la neige et les
       cartes plus lourdes que la référence. */
    if (ms < 8.0) {
        return Qualite::Elevee;
    }
    return (ms <= 13.0) ? Qualite::Normale : Qualite::Legere;
}

double tempsEnMsaa4(double ms, int msaa) {
    /* Rapports mesurés sur ossau (Quadro P2000), sauf 8x, supposé. */
    if (msaa < 2) {
        return ms * 1.17;
    }
    if (msaa < 4) {
        return ms * 1.09;
    }
    return (msaa > 4) ? ms * 0.8 : ms;
}

ReglagesQualite lireDepuis(const Config& config) {
    /* arbres_max 0 veut dire "valeur par défaut" : c'est la clé arbres qui coupe. */
    const int arbres = !config.trees          ? 0
                       : config.treeBudget > 0 ? config.treeBudget
                                               : ARBRES_NORMAL;
    return {config.reliefWindow, arbres, config.msaa, config.reliefVertexBudget,
            config.detailWindowPx};
}

void poserDans(Config& config, const ReglagesQualite& r) {
    config.reliefWindow       = r.relief;
    config.trees              = r.arbres > 0;
    if (r.arbres > 0) {
        config.treeBudget = r.arbres;
    }
    config.msaa               = r.msaa;
    config.reliefVertexBudget = r.sommets;
    config.detailWindowPx     = r.tuiles;
}

void decaler(ReglagesQualite& r, LigneReglage ligne, int sens) {
    if (ligne == LigneReglage::Relief) {
        r.relief = !r.relief;
        return;
    }
    if (ligne == LigneReglage::Qualite) {
        const Qualite q = qualiteDe(r);
        if (sens < 0) {
            r = reglagesDe(q == Qualite::Elevee ? Qualite::Normale : Qualite::Legere);
        } else {
            r = reglagesDe(q == Qualite::Legere ? Qualite::Normale : Qualite::Elevee);
        }
        return;
    }
    int& valeur = r.*champDe(ligne);
    /* Listes croissantes : première valeur au-dessus, ou dernière en dessous. */
    const int actuel = rang(ligne, valeur);
    if (sens > 0) {
        for (const Choix& c : choixDe(ligne)) {
            if (rang(ligne, c.valeur) > actuel) {
                valeur = c.valeur;
                return;
            }
        }
        return;
    }
    for (const Choix& c : choixDe(ligne)) {
        if (rang(ligne, c.valeur) < actuel) {
            valeur = c.valeur;
        }
    }
}

std::string libelleValeur(const ReglagesQualite& r, LigneReglage ligne) {
    if (ligne == LigneReglage::Relief) {
        return r.relief ? "oui" : "non";
    }
    if (ligne == LigneReglage::Qualite) {
        switch (qualiteDe(r)) {
            case Qualite::Legere: return "Légère";
            case Qualite::Normale: return "Normale";
            case Qualite::Elevee: return "Élevée";
            case Qualite::Personnalisee: break;
        }
        return "Personnalisée";
    }
    const int valeur = r.*champDe(ligne);
    for (const Choix& c : choixDe(ligne)) {
        if (c.valeur == valeur && c.libelle != nullptr) {
            return c.libelle;
        }
    }
    return nombreEspace(valeur);
}

ReglagesTexte changements(const ReglagesQualite& avant, const ReglagesQualite& apres) {
    ReglagesTexte lignes;
    if (avant.relief != apres.relief) {
        lignes.emplace_back("relief_fenetre", apres.relief ? "1" : "0");
    }
    const auto comparer = [&](const char* cle, int ReglagesQualite::* champ) {
        if (avant.*champ != apres.*champ) {
            lignes.emplace_back(cle, std::to_string(apres.*champ));
        }
    };
    if ((avant.arbres > 0) != (apres.arbres > 0)) {
        lignes.emplace_back("arbres", apres.arbres > 0 ? "1" : "0");
    }
    if (apres.arbres > 0) {
        comparer("arbres_max", &ReglagesQualite::arbres);
    }
    comparer("msaa", &ReglagesQualite::msaa);
    comparer("relief_sommets_max", &ReglagesQualite::sommets);
    comparer("tuiles_fenetre_px", &ReglagesQualite::tuiles);
    return lignes;
}

bool enregistrerQualite(const std::filesystem::path& config, const ReglagesQualite& voulu) {
    const ReglagesTexte lignes = changements(lireDepuis(loadConfig(config)), voulu);
    return lignes.empty() || ecrireReglages(config, lignes);
}

} /* namespace artouste::app */

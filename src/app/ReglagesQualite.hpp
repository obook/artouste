/*
 * ReglagesQualite.hpp
 * Réglages graphiques du panneau du menu : trois niveaux, puis le détail ligne
 * par ligne. Sans affichage, pour être testé seul.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include "app/Config.hpp"

#include <filesystem>
#include <string>

namespace artouste::app {

/* Valeurs par défaut : celles du jeu, donc le niveau Normale. */
struct ReglagesQualite {
    bool relief  = false;     /* relief_fenetre */
    int  arbres  = 1'600'000; /* arbres_max, 0 les coupe (clé arbres) */
    int  msaa    = 4;         /* msaa */
    int  sommets = 1'200'000; /* relief_sommets_max, 0 dessine tout */
    int  tuiles  = 8192;      /* tuiles_fenetre_px, 0 les éteint */

    [[nodiscard]] bool operator==(const ReglagesQualite&) const = default;
};

enum class Qualite { Legere, Normale, Elevee, Personnalisee };

/* Lignes du panneau, dans l'ordre d'affichage. */
enum class LigneReglage { Qualite, Relief, Arbres, Msaa, Sommets, Tuiles };
inline constexpr int NB_LIGNES_REGLAGE = 6;

/* Réglages d'un niveau. Personnalisee rend ceux de Normale. */
[[nodiscard]] ReglagesQualite reglagesDe(Qualite niveau);
[[nodiscard]] Qualite         qualiteDe(const ReglagesQualite& r);

/* Niveau conseillé d'après le temps d'une image de référence, en ms (voir
   Application::estimerTempsImage). Premiers seuils, posés sur un seul PC. */
[[nodiscard]] Qualite qualiteConseillee(double ms);

/* Temps ramené à l'anticrénelage 4x du niveau Normale, la mesure se faisant avec
   celui de la fenêtre ouverte. */
[[nodiscard]] double tempsEnMsaa4(double ms, int msaa);

[[nodiscard]] ReglagesQualite lireDepuis(const Config& config);
void                          poserDans(Config& config, const ReglagesQualite& r);

/* Passe à la valeur proposée suivante (+1) ou précédente (-1), sans boucler.
   Une valeur hors liste rejoint sa voisine. */
void decaler(ReglagesQualite& r, LigneReglage ligne, int sens);

[[nodiscard]] std::string libelleValeur(const ReglagesQualite& r, LigneReglage ligne);

/* Clés à écrire dans config.txt pour passer d'un état à l'autre. */
[[nodiscard]] ReglagesTexte changements(const ReglagesQualite& avant,
                                        const ReglagesQualite& apres);

/* Écrit dans config.txt ce qui diffère de son contenu actuel, relu ici : après un
   échec, la configuration en mémoire est en avance sur le fichier. */
[[nodiscard]] bool enregistrerQualite(const std::filesystem::path& config,
                                      const ReglagesQualite& voulu);

} /* namespace artouste::app */

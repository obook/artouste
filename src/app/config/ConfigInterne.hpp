/*
 * ConfigInterne.hpp
 * Ce que les fichiers du chargeur de configuration se passent entre eux et qui
 * n'a pas à sortir de app/config/.
 *
 * L'interface publique (loadConfig, clesConnues, clesRenommees,
 * renommerAnciennesCles) reste dans app/Config.hpp.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#pragma once

#include <filesystem>
#include <set>
#include <string>
#include <vector>

namespace artouste::app {

/* Retire les espaces de début et de fin. La valeur est le reste de la ligne
   après la clé : sans cela elle traînerait ses blancs. */
[[nodiscard]] std::string trim(const std::string& s);

/* Première clé d'une ligne déjà nettoyée, vide si la ligne n'en porte pas. */
[[nodiscard]] std::string cleDeLigne(const std::string& ligneNettoyee);

/* Clé d'une option proposée en commentaire ("#msaa 2", sans espace après le #),
   vide si la ligne n'est qu'un commentaire. */
[[nodiscard]] std::string cleCommentee(const std::string& ligneNettoyee);

/* Lignes du fichier, fins de ligne comprises : ce qu'on ne modifie pas ressort
   octet pour octet. Vide si le fichier est illisible, "lisible" le dit. */
[[nodiscard]] std::vector<std::string> lireLignes(const std::filesystem::path& config,
                                                  bool& lisible);

/* Fin de ligne du fichier : "\r\n" s'il en porte une, "\n" sinon. */
[[nodiscard]] const char* finDeLigne(const std::vector<std::string>& lignes);

/* Réécrit tout le fichier par un fichier intermédiaire : une coupure au mauvais
   moment ne doit pas laisser une configuration tronquée. Rend faux, fichier
   d'origine gardé, si l'écriture échoue. */
[[nodiscard]] bool remplacerFichier(const std::filesystem::path& config,
                                    const std::vector<std::string>& lignes);

/* Options qui ont existé puis ont été retirées. On les passe en silence : les
   signaler comme inconnues ferait croire à un défaut de l'utilisateur. */
[[nodiscard]] const std::set<std::string>& clesRetirees();

/* Ajoute au config.txt les options du modèle qui lui manquent, documentation
   comprise. Rien n'est réécrit : on n'ajoute qu'à la fin. */
void completerDepuisModele(const std::filesystem::path& config,
                           const std::filesystem::path& modele,
                           const std::set<std::string>& clesPresentes);

} /* namespace artouste::app */

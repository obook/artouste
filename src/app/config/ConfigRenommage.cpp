/*
 * ConfigRenommage.cpp
 * Rend leur nom actuel aux options renommées, avant toute lecture.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#include "app/Config.hpp"

#include "app/config/ConfigInterne.hpp"

#include <cstdio>
#include <map>
#include <set>
#include <string>
#include <vector>

namespace artouste::app {

std::size_t renommerAnciennesCles(const std::filesystem::path& config,
                                  const std::map<std::string, std::string>& renommages) {
    if (renommages.empty()) {
        return 0; /* cas courant : aucune option n'a jamais été renommée */
    }
    bool                           lisible = false;
    const std::vector<std::string> lignes  = lireLignes(config, lisible);
    if (!lisible) {
        return 0;
    }

    /* Clés déjà présentes : si le fichier porte déjà le nom actuel, renommer
       l'ancienne ligne créerait un doublon, et la dernière valeur lue l'emporterait
       sans que personne comprenne pourquoi. */
    std::set<std::string> presentes;
    for (const std::string& ligne : lignes) {
        const std::string cle = cleDeLigne(trim(ligne));
        if (!cle.empty()) {
            presentes.insert(cle);
        }
    }

    const char* fdl = finDeLigne(lignes);

    std::size_t modifiees = 0;
    std::vector<std::string> sortie;
    sortie.reserve(lignes.size() + 4);
    for (const std::string& ligne : lignes) {
        const std::size_t debut = ligne.find_first_not_of(" \t");
        if (debut == std::string::npos || ligne[debut] == '#') {
            sortie.push_back(ligne);
            continue;
        }
        std::size_t fin = ligne.find_first_of(" \t\r\n", debut);
        if (fin == std::string::npos) {
            fin = ligne.size();
        }
        const std::string cle = ligne.substr(debut, fin - debut);
        const auto trouv = renommages.find(cle);
        if (trouv == renommages.end()) {
            sortie.push_back(ligne);
            continue;
        }
        if (presentes.find(trouv->second) != presentes.end()) {
            /* Le nom actuel est déjà là : on neutralise l'ancienne ligne au lieu
               d'en faire un doublon, en expliquant pourquoi juste au-dessus. */
            sortie.push_back(std::string("# Ancien nom de \"") + trouv->second +
                             "\", que ce fichier porte déjà : ligne neutralisée par le "
                             "simulateur." +
                             fdl);
            sortie.push_back("# " + ligne);
        } else {
            /* Renommage : seul le nom change, la valeur et la mise en page restent
               exactement ce que l'utilisateur avait écrit. */
            sortie.push_back(ligne.substr(0, debut) + trouv->second + ligne.substr(fin));
            /* Le nom actuel existe désormais dans le fichier : si deux anciens noms
               menaient au même, le second sera neutralisé, pas dupliqué. */
            presentes.insert(trouv->second);
        }
        ++modifiees;
        std::printf("[Config] option renommée dans %s : %s -> %s\n",
                    config.filename().string().c_str(),
                    cle.c_str(),
                    trouv->second.c_str());
    }
    if (modifiees == 0) {
        return 0; /* rien à changer : on ne touche pas au fichier */
    }

    if (!remplacerFichier(config, sortie)) {
        std::fprintf(stderr, "[Config] les options renommées gardent leur ancien nom et seront "
                             "ignorées.\n");
        return 0;
    }
    return modifiees;
}

} /* namespace artouste::app */

/*
 * ConfigEcriture.cpp
 * Écriture de réglages dans config.txt, ligne par ligne.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Config.hpp"

#include "app/config/ConfigInterne.hpp"

#include <cstdio>
#include <fstream>
#include <iterator>
#include <string>
#include <system_error>
#include <vector>

namespace artouste::app {

std::vector<std::string> lireLignes(const std::filesystem::path& config, bool& lisible) {
    std::vector<std::string> lignes;
    std::ifstream in(config, std::ios::binary);
    lisible = static_cast<bool>(in);
    if (!lisible) {
        return lignes;
    }
    const std::string contenu((std::istreambuf_iterator<char>(in)),
                              std::istreambuf_iterator<char>());
    for (std::size_t debut = 0; debut < contenu.size();) {
        const std::size_t saut = contenu.find('\n', debut);
        const std::size_t fin = (saut == std::string::npos) ? contenu.size() : saut + 1;
        lignes.push_back(contenu.substr(debut, fin - debut));
        debut = fin;
    }
    return lignes;
}

const char* finDeLigne(const std::vector<std::string>& lignes) {
    for (const std::string& ligne : lignes) {
        if (ligne.ends_with("\r\n")) {
            return "\r\n";
        }
    }
    return "\n";
}

bool remplacerFichier(const std::filesystem::path& config,
                      const std::vector<std::string>& lignes) {
    const std::filesystem::path temporaire = config.string() + ".nouveau";
    std::error_code ec;
    {
        std::ofstream out(temporaire, std::ios::binary | std::ios::trunc);
        if (!out) {
            std::fprintf(stderr, "[Config] %s non modifiable.\n",
                         config.filename().string().c_str());
            return false;
        }
        for (const std::string& ligne : lignes) {
            out << ligne;
        }
        out.close();
        if (!out) {
            std::fprintf(stderr,
                         "[Config] écriture de %s incomplète : fichier d'origine gardé.\n",
                         temporaire.filename().string().c_str());
            std::filesystem::remove(temporaire, ec);
            return false;
        }
    }
    std::filesystem::rename(temporaire, config, ec);
    if (ec) {
        std::fprintf(stderr,
                     "[Config] remplacement de %s impossible (%s) : fichier d'origine gardé.\n",
                     config.filename().string().c_str(),
                     ec.message().c_str());
        std::filesystem::remove(temporaire, ec);
        return false;
    }
    return true;
}

bool ecrireReglages(const std::filesystem::path& config, const ReglagesTexte& reglages) {
    for (const auto& [cle, valeur] : reglages) {
        if (clesConnues().count(cle) == 0) {
            std::fprintf(stderr, "[Config] réglage inconnu, rien n'est écrit : %s\n", cle.c_str());
            return false;
        }
    }
    bool                     lisible = false;
    std::vector<std::string> lignes  = lireLignes(config, lisible);
    std::error_code ec;
    if (std::filesystem::exists(config, ec)) {
        /* Sous Linux, le remplacement réussirait même sur un fichier protégé : on
           s'assure d'abord d'avoir le droit d'y écrire. */
        if (!lisible || !std::ofstream(config, std::ios::app)) {
            std::fprintf(stderr, "[Config] %s protégé, rien n'est écrit.\n",
                         config.filename().string().c_str());
            return false;
        }
    }
    const std::string fdl = finDeLigne(lignes);

    for (const auto& [cle, valeur] : reglages) {
        /* Dernière ligne active, celle que loadConfig retient. À défaut, la
           première ligne en commentaire qui propose cette clé. */
        std::size_t cible = lignes.size();
        for (std::size_t i = 0; i < lignes.size(); ++i) {
            if (cleDeLigne(trim(lignes[i])) == cle) {
                cible = i;
            }
        }
        for (std::size_t i = 0; i < lignes.size() && cible == lignes.size(); ++i) {
            if (cleCommentee(trim(lignes[i])) == cle) {
                cible = i;
            }
        }

        const std::string texte = cle + " " + valeur;
        if (cible < lignes.size()) {
            lignes[cible] = texte + (lignes[cible].ends_with('\n') ? fdl : "");
            continue;
        }
        if (!lignes.empty() && !lignes.back().ends_with('\n')) {
            lignes.back() += fdl;
        }
        lignes.push_back(texte + fdl);
    }
    return remplacerFichier(config, lignes);
}

} /* namespace artouste::app */

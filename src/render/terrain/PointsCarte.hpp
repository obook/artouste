/*
 * PointsCarte.hpp
 * Points remarquables d'une carte (lieux, hélipads, monuments 3D) et lecture
 * d'une altitude entre quatre sommets de la grille.
 *
 * Auteur : O. Booklage
 * Date : août 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

#include <algorithm>
#include <cmath>
#include <sstream>
#include <string>
#include <vector>

namespace artouste::render {

/* Interpolation dans une maille de la carte, SUIVANT SES TRIANGLES. La maille
   est coupée par l'anti-diagonale, du coin (i+1, j) au coin (i, j+1) : c'est la
   découpe du maillage d'ensemble (voir la construction des indices) et celle de
   la grille de la fenêtre (construireGrille). Les trois doivent la partager,
   sinon la fenêtre et le maillage ne dessinent pas la même surface.

   Une bilinéaire à sa place passerait SOUS les triangles sur les fortes pentes,
   et l'appareil posé s'y enfoncerait. */
[[nodiscard]] inline float interpolerTriangle(float h00, float h10, float h01, float h11,
                                              float tx, float tz) noexcept {
    if (tx + tz <= 1.0f) {
        return h00 + tx * (h10 - h00) + tz * (h01 - h00);
    }
    return h11 + (1.0f - tx) * (h01 - h11) + (1.0f - tz) * (h10 - h11);
}

/* Lieu remarquable du terrain (nom + position WGS84) : étiqueté sur la scène et
   pointé sur la minimap. Chaque terrain a ses propres lieux, lus de landmarks.txt
   dans son dossier. */
struct Landmark {
    std::string name;
    float lon = 0.0f;
    float lat = 0.0f;
    /* Cap du marquage, en degrés (0 = nord), facultatif : il oriente l'axe des
       montants du H d'un hélipad, que le pilote suit à l'approche. Zéro, la valeur
       par défaut, laisse le H montants nord-sud, comme avant l'existence du champ.
       Ignoré pour un lieu remarquable, qui n'a pas de marquage au sol. */
    float headingDeg = 0.0f;
    /* Altitude du plateau en mètres, facultative, pour un hélipad posé sur un
       monument (toit de la Grande Arche). Zéro : le pad est au sol. */
    float altitudeM = 0.0f;
};

/* Un pad en hauteur ne porte que l'appareil arrivé par le dessus : le relief ne
   connaît qu'une altitude par point, et le pad de la Grande Arche barrerait sinon
   le passage dessous. La marge couvre l'enfoncement des patins au contact. */
inline constexpr float PAD_HAUTEUR_MARGE_M = 2.0f;

[[nodiscard]] inline bool padPorte(bool enHauteur, float plateau, float yAppareil) noexcept {
    return !enHauteur || yAppareil >= plateau - PAD_HAUTEUR_MARGE_M;
}

/* Monument 3D posé sur la carte : un modèle ponctuel placé à une coordonnée
   WGS84, lu de monuments.txt dans le dossier du terrain. Les bâtiments extrudés
   de la BD TOPO décrivent déjà l'emprise de ces édifices ; clearRadiusM dit
   quel rayon leur laisser libre pour ne pas empiler deux géométries. */
/* Feu de signalisation maritime porté par un monument. Une ligne par feu :

     feu   <couleur> <rythme> <hauteur_m> <secteur> <fichier>
     phare <couleur> <panneaux> <tour_s> <hauteur_m> <fichier>

   couleur : vert, rouge ou blanc. rythme : durées en secondes, allumé puis éteint
   en alternance (1,1,1,3). hauteur : au-dessus du pied du modèle, sur son axe
   d'origine. secteur : "tous", ou deux relèvements du feu vu du large (45-135),
   comme dans les livres de feux. */
struct FeuMarin {
    vec3               couleur{1.0f};
    std::vector<float> rythme;           /* feu fixe à éclats */
    int                panneaux = 0;    /* phare tournant si non nul */
    float              tourS     = 0.0f;
    float              hauteurM  = 0.0f;
    float              secteurDeb = 0.0f;
    float              secteurFin = 360.0f;

    [[nodiscard]] bool allume(float secondes) const {
        float cycle = 0.0f;
        for (const float duree : rythme) {
            cycle += duree;
        }
        if (cycle <= 0.0f) {
            return false;
        }
        float t = std::fmod(secondes, cycle);
        for (std::size_t i = 0; i < rythme.size(); ++i) {
            if (t < rythme[i]) {
                return i % 2 == 0;
            }
            t -= rythme[i];
        }
        return false;
    }

    /* Phare : direction du premier panneau de la lentille, en radians depuis l'est,
       dans le sens horaire vu de dessus. */
    [[nodiscard]] float angle(float secondes) const {
        return TWO_PI * std::fmod(secondes, tourS) / tourS;
    }

    /* Phare : force de l'éclat reçu par un observateur, versOeil allant du feu à lui.
       Plein pendant 0,1 s (NGA Pub. 113, Cap Ferret), 0,3 s avec la montée et la
       descente. La lentille ne concentre qu'à l'horizontale : rien vu de haut. */
    [[nodiscard]] float eclat(float secondes, const vec3& versOeil) const {
        const float pas     = TWO_PI / static_cast<float>(panneaux);
        const float ecart   = std::remainder(std::atan2(versOeil.z, versOeil.x) - angle(secondes), pas);
        const float attente = std::fabs(ecart) * tourS / TWO_PI; /* en secondes */
        const float hausse  = std::atan2(std::fabs(versOeil.y), std::hypot(versOeil.x, versOeil.z));
        return (1.0f - glm::smoothstep(0.05f, 0.15f, attente)) *
               (1.0f - glm::smoothstep(glm::radians(10.0f), glm::radians(25.0f), hausse));
    }

    /* versFeu : de l'observateur vers le feu, X est et Z sud. */
    [[nodiscard]] bool visibleDepuis(const vec3& versFeu) const {
        if (secteurFin - secteurDeb >= 360.0f) {
            return true;
        }
        const float relevement = std::fmod(glm::degrees(std::atan2(versFeu.x, -versFeu.z)) + 360.0f, 360.0f);
        return secteurDeb <= secteurFin ? relevement >= secteurDeb && relevement <= secteurFin
                                        : relevement >= secteurDeb || relevement <= secteurFin;
    }
};

/* Feux déclarés pour un modèle. Une ligne mal formée est ignorée. */
[[nodiscard]] inline std::vector<FeuMarin> feuxDuMonument(const std::vector<std::string>& lignes,
                                                          const std::string&              fichier) {
    std::vector<FeuMarin> feux;
    for (const std::string& ligne : lignes) {
        std::istringstream iss(ligne);
        std::string        sorte, couleur, rythme, secteur, cible;
        FeuMarin           feu;
        iss >> sorte >> couleur;
        if (sorte == "phare") {
            iss >> feu.panneaux >> feu.tourS >> feu.hauteurM >> cible;
        } else {
            iss >> rythme >> feu.hauteurM >> secteur >> cible;
            std::istringstream durees(rythme);
            for (float d = 0.0f; durees >> d; durees.ignore(1, ',')) {
                feu.rythme.push_back(std::max(d, 0.0f));
            }
            if (secteur != "tous") {
                std::istringstream bornes(secteur);
                bornes >> feu.secteurDeb;
                bornes.ignore(1, '-');
                bornes >> feu.secteurFin;
                if (!bornes) {
                    continue;
                }
            }
        }
        if (!iss || cible != fichier ||
            (sorte == "phare" ? feu.panneaux < 1 || feu.tourS <= 0.0f : feu.rythme.empty())) {
            continue;
        }
        feu.couleur = couleur == "vert"    ? vec3{0.10f, 1.0f, 0.45f}
                      : couleur == "rouge" ? vec3{1.0f, 0.12f, 0.08f}
                                           : vec3{1.0f, 0.95f, 0.82f};
        feux.push_back(std::move(feu));
    }
    return feux;
}

struct Monument {
    /* Chemin du modèle SOUS assets/models/monuments/, rangé par jeu d'origine
       (paris/TourEiffel-ba.ac). Toujours relatif et sans remontée : voir le
       filtrage de loadMonuments. */
    std::string file;
    std::string name;
    float lon = 0.0f;
    float lat = 0.0f;
    /* Altitude du socle en mètres. Le relief de Paris tient une cellule tous les
       17,6 m, trop lâche pour caler proprement un socle : une altitude explicite
       vaut mieux que heightAt. onGround remet le modèle sur le relief quand le
       fichier dit "sol" plutôt qu'un nombre. */
    float altitudeM = 0.0f;
    bool  onGround  = false;
    float headingDeg = 0.0f; /* cap boussole (0 = nord, 90 = est) */
    /* Échelles horizontale et verticale, séparées. Les modèles FlightGear sont
       en mètres (1 par défaut), mais ils ne sont pas toujours aux proportions de
       l'édifice : celui de la tour Eiffel est régulièrement tassé de 11 % en
       hauteur pour 3 % en largeur, ce qu'un facteur unique ne peut pas
       rattraper. Le rapport de la texture s'en trouve étiré d'autant, ce qui ne
       se voit pas sur un treillis. */
    float scaleH = 1.0f;
    float scaleV = 1.0f;
    float clearRadiusM = 0.0f;
    /* Éclairage de nuit, lu des lignes "nuit" du fichier. */
    enum class Nuit { Eteint, Dore, Blanc, Fenetres };
    Nuit nuit = Nuit::Eteint;
    std::vector<FeuMarin> feux; /* lues des lignes "feu" et "phare" */
};

/* Éclairage d'un modèle d'après les lignes "nuit <mode> <fichier...>" d'une carte,
   mode valant dore, blanc ou fenetres. "*" vaut pour tous ; la dernière ligne l'emporte. */
[[nodiscard]] inline Monument::Nuit nuitDuMonument(const std::vector<std::string>& lignes,
                                                   const std::string&              fichier) {
    Monument::Nuit nuit = Monument::Nuit::Eteint;
    for (const std::string& ligne : lignes) {
        std::istringstream iss(ligne);
        std::string        mot, mode;
        iss >> mot >> mode;
        const Monument::Nuit lue = mode == "dore"       ? Monument::Nuit::Dore
                                   : mode == "blanc"    ? Monument::Nuit::Blanc
                                   : mode == "fenetres" ? Monument::Nuit::Fenetres
                                                        : Monument::Nuit::Eteint;
        while (iss >> mot) {
            if (mot == "*" || mot == fichier) {
                nuit = lue;
            }
        }
    }
    return nuit;
}

} /* namespace artouste::render */

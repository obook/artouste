/*
 * Enregistreur.hpp
 * Enregistrement d'un plan de tournage : chaque image rendue part vers
 * ffmpeg par un tube, ffmpeg capte en même temps le son de la sortie audio
 * (PulseAudio) et écrit une vidéo H.264 à 60 images par seconde. Linux.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#pragma once

#include <cstdio>
#include <memory>
#include <string>

namespace artouste::app::tournage {

class Enregistreur {
public:
    /* nullptr et `erreur` rempli si ffmpeg ne démarre pas. Largeur et hauteur
       sont ramenées au pair (H.264 l'exige). */
    static std::unique_ptr<Enregistreur> ouvrir(const std::string& fichier, int largeur,
                                                int hauteur, const std::string& sourceSon,
                                                const std::string& ffmpeg,
                                                const std::string& encodeur,
                                                std::string& erreur);

    /* Lit le tampon arrière de l'image qui vient d'être rendue (avant l'échange
       des tampons) et envoie la précédente : deux PBO en alternance, pour ne
       pas attendre le GPU. Faux si ffmpeg ne lit plus le tube. */
    bool image();

    /* Fin normale du plan : dernière image, fin de ffmpeg, puis le fichier
       provisoire prend son nom définitif. Faux si ffmpeg a échoué. */
    bool terminer();

    /* Sans terminer() (Échap, erreur) : le fichier reste lisible sous son nom
       provisoire <fichier>.part.mp4, que le script de tournage ignore. */
    ~Enregistreur();

    Enregistreur(const Enregistreur&)            = delete;
    Enregistreur& operator=(const Enregistreur&) = delete;

private:
    Enregistreur() = default;
    bool envoyer(unsigned int pbo);

    int          fermerTube();
    std::FILE*   m_tube     = nullptr;
    std::string  m_fichier;  /* nom définitif */
    std::string  m_partiel;  /* nom pendant l'enregistrement */
    int          m_largeur  = 0;
    int          m_hauteur  = 0;
    unsigned int m_pbo[2]   = {0, 0};
    int          m_courant  = 0;     /* PBO qui reçoit l'image en cours */
    bool         m_attente  = false; /* l'autre PBO contient une image à envoyer */
    bool         m_casse    = false; /* ffmpeg a cessé de lire */
};

} /* namespace artouste::app::tournage */

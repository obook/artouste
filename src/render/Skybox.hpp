/*
 * Skybox.hpp
 * Ciel en dégradé : un grand triangle qui couvre tout l'écran et dont
 * la couleur varie selon la hauteur visée (plus clair vers l'horizon,
 * plus foncé vers le haut). Tout est calculé, sauf le disque de la lune,
 * qui vient d'une image.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/Texture.hpp"
#include "util/Math.hpp"

#include <filesystem>

namespace artouste::render {

class Shader;

class Skybox {
public:
    /* 'cheminLune' : image du disque lunaire (tools/textures/disque_lune.py).
       Absente, il ne reste que le halo de la lune. 'cheminVoieLactee' : carte du
       ciel (tools/textures/voie_lactee.py), facultative elle aussi. */
    Skybox(const std::filesystem::path& cheminLune, const std::filesystem::path& cheminVoieLactee);
    ~Skybox();

    Skybox(const Skybox&)            = delete;
    Skybox& operator=(const Skybox&) = delete;

    /* Dessine le ciel en arrière-plan, derrière tout le reste de la scène.
       'invRotProj' est l'inverse de (projection * rotation caméra SEULE, sans la
       translation) : le fragment en tire directement la direction du rayon, sans
       soustraire la position caméra (qui, en milliers de mètres, faisait trembloter
       le soleil par perte de précision). 'sunDir' donne la position du soleil et
       'moonDir' celle de la lune (opposée au soleil), dessinée la nuit. 'fogColor' est
       la brume du lointain, que l'horizon rejoint de jour. 'timeSeconds'
       (horloge d'animation, comme ailleurs dans le rendu) fait scintiller les étoiles.
       'noirceur' va de 1 loin des villes à 0 en pleine ville, où l'éclairage noie la
       Voie lactée et la plupart des étoiles. */
    void draw(Shader& shader, const mat4& invRotProj, const vec3& sunDir, const vec3& moonDir,
              const vec3& fogColor, float timeSeconds, float noirceur) const;

private:
    unsigned int m_vao = 0;
    Texture      m_lune;
    Texture      m_voieLactee;
    bool         m_aVoieLactee = false;
};

}  /* namespace artouste::render */

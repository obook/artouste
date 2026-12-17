/*
 * Enregistreur.cpp
 * Images vers ffmpeg par un tube, son capté par ffmpeg (voir Enregistreur.hpp).
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/tournage/Enregistreur.hpp"

#include <glad/glad.h>

#include <csignal>
#include <cstdio>
#include <cstddef>

namespace artouste::app::tournage {

namespace {

/* Chemin entre apostrophes pour le shell de popen. */
std::string cite(const std::string& s) {
    std::string r = "'";
    for (const char c : s) {
        r += (c == '\'') ? std::string("'\\''") : std::string(1, c);
    }
    return r + "'";
}

} /* namespace */

std::unique_ptr<Enregistreur> Enregistreur::ouvrir(const std::string& fichier, int largeur,
                                                   int hauteur, const std::string& sourceSon,
                                                   const std::string& ffmpeg,
                                                   const std::string& encodeur,
                                                   std::string& erreur) {
#if defined(_WIN32)
    (void)fichier; (void)largeur; (void)hauteur; (void)sourceSon; (void)ffmpeg; (void)encodeur;
    erreur = "enregistrement disponible sous Linux seulement";
    return nullptr;
#else
    std::unique_ptr<Enregistreur> e(new Enregistreur());
    e->m_fichier = fichier;
    e->m_partiel = fichier + ".part.mp4";
    e->m_largeur = largeur & ~1;
    e->m_hauteur = hauteur & ~1;
    if (e->m_largeur <= 0 || e->m_hauteur <= 0) {
        erreur = "taille de fenêtre invalide";
        return nullptr;
    }

    /* Les deux entrées sont horodatées à l'horloge : image et son restent
       calés même si le jeu rate une image (ffmpeg la double à 60 i/s). */
    const std::string video = encodeur == "h264_nvenc"
                                  ? "-c:v h264_nvenc -preset p7 -tune hq -rc vbr -cq 19 -b:v 0"
                                  : "-c:v " + cite(encodeur) + " -preset veryfast -crf 18";
    const std::string commande =
        cite(ffmpeg) + " -hide_banner -loglevel error -y" +
        " -thread_queue_size 64 -f rawvideo -pix_fmt rgb24 -s " +
        std::to_string(e->m_largeur) + "x" + std::to_string(e->m_hauteur) +
        " -use_wallclock_as_timestamps 1 -i -" +
        " -thread_queue_size 1024 -f pulse -i " + cite(sourceSon) +
        " -vf vflip -r 60 " + video + " -pix_fmt yuv420p" +
        " -c:a aac -b:a 320k -shortest -movflags +faststart -f mp4 " + cite(e->m_partiel);

    /* Un ffmpeg mort ferme le tube : sans cela, l'écriture suivante tuerait le
       jeu par SIGPIPE au lieu de renvoyer une erreur. */
    std::signal(SIGPIPE, SIG_IGN);
    e->m_tube = popen(commande.c_str(), "w");
    if (e->m_tube == nullptr) {
        erreur = "impossible de lancer " + ffmpeg;
        return nullptr;
    }

    const auto taille = static_cast<GLsizeiptr>(e->m_largeur) * e->m_hauteur * 3;
    glGenBuffers(2, e->m_pbo);
    for (const GLuint pbo : e->m_pbo) {
        glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo);
        glBufferData(GL_PIXEL_PACK_BUFFER, taille, nullptr, GL_STREAM_READ);
    }
    glBindBuffer(GL_PIXEL_PACK_BUFFER, 0);
    return e;
#endif
}

bool Enregistreur::envoyer(unsigned int pbo) {
    const std::size_t taille = static_cast<std::size_t>(m_largeur) * m_hauteur * 3;
    glBindBuffer(GL_PIXEL_PACK_BUFFER, pbo);
    const void* pixels = glMapBufferRange(GL_PIXEL_PACK_BUFFER, 0,
                                          static_cast<GLsizeiptr>(taille), GL_MAP_READ_BIT);
    bool ok = pixels != nullptr && std::fwrite(pixels, 1, taille, m_tube) == taille;
    if (pixels != nullptr) {
        glUnmapBuffer(GL_PIXEL_PACK_BUFFER);
    }
    glBindBuffer(GL_PIXEL_PACK_BUFFER, 0);
    m_casse = m_casse || !ok;
    return ok;
}

bool Enregistreur::image() {
    if (m_casse) {
        return false;
    }
    glPixelStorei(GL_PACK_ALIGNMENT, 1);
    glReadBuffer(GL_BACK);
    glBindBuffer(GL_PIXEL_PACK_BUFFER, m_pbo[m_courant]);
    glReadPixels(0, 0, m_largeur, m_hauteur, GL_RGB, GL_UNSIGNED_BYTE, nullptr);
    glBindBuffer(GL_PIXEL_PACK_BUFFER, 0);

    const int autre = 1 - m_courant;
    const bool ok = !m_attente || envoyer(m_pbo[autre]);
    m_attente = true;
    m_courant = autre;
    return ok;
}

int Enregistreur::fermerTube() {
    if (m_attente && !m_casse) {
        envoyer(m_pbo[1 - m_courant]);
    }
    m_attente = false;
    glDeleteBuffers(2, m_pbo);
    m_pbo[0] = m_pbo[1] = 0;
    int statut = -1;
    if (m_tube != nullptr) {
#if !defined(_WIN32)
        statut = pclose(m_tube); /* ffmpeg finit d'écrire le fichier avant de rendre la main */
#endif
        m_tube = nullptr;
    }
    return statut;
}

bool Enregistreur::terminer() {
    const bool ok = fermerTube() == 0 && !m_casse;
    return ok && std::rename(m_partiel.c_str(), m_fichier.c_str()) == 0;
}

Enregistreur::~Enregistreur() {
    if (m_tube != nullptr) {
        fermerTube();
    }
}

} /* namespace artouste::app::tournage */

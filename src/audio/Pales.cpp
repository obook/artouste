/*
 * Pales.cpp
 * Repérage des battements dans la boucle, puis lecture battement par battement.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "audio/Pales.hpp"

#include "util/Math.hpp"

#include <algorithm>
#include <cmath>
#include <utility>

namespace artouste::audio {

namespace {

constexpr float REGIME_MIN = 0.02f;  /* en dessous, les pales sont muettes */

/* Une pale lente passe plus lentement : son bruit s'allonge et s'aggrave un peu.
   0 garderait le timbre du plein régime, 1 redonnerait la bande qui ralentit. */
constexpr float ALLONGEMENT = 0.35f;

/* Enveloppe de la boucle : moyenne glissante du signal redressé. */
std::vector<float> enveloppe(const std::vector<float>& x, std::size_t largeur) {
    const std::size_t  n = x.size();
    std::vector<float> e(n);
    float              somme = 0.0f;
    for (std::size_t i = 0; i < largeur; ++i) {
        somme += std::fabs(x[i]);
    }
    for (std::size_t i = 0; i < n; ++i) {
        e[(i + largeur / 2) % n] = somme;
        somme += std::fabs(x[(i + largeur) % n]) - std::fabs(x[i]);
    }
    return e;
}

}  /* namespace */

Pales::Pales(std::vector<float> boucle, float periode) : m_boucle(std::move(boucle)) {
    const std::size_t n = m_boucle.size();
    const std::vector<float> e = enveloppe(m_boucle, static_cast<std::size_t>(periode * 0.25f));
    /* Les battements ne sont pas réguliers : on part du plus fort, puis on cherche
       chaque suivant autour de l'endroit attendu. La boucle est circulaire. */
    const auto depart =
        static_cast<std::size_t>(std::max_element(e.begin(), e.end()) - e.begin());
    std::size_t centre = depart;
    while (static_cast<float>(centre) < static_cast<float>(depart + n) - periode * 0.5f) {
        m_centres.push_back(centre);
        std::size_t meilleur = centre + static_cast<std::size_t>(periode);
        float       note     = -1.0f;
        for (auto i = centre + static_cast<std::size_t>(periode * 0.82f);
             i < centre + static_cast<std::size_t>(periode * 1.18f); ++i) {
            const float loin =
                std::fabs(static_cast<float>(i - centre) - periode) / periode;
            if (const float v = e[i % n] * (1.0f - 0.6f * loin); v > note) {
                note     = v;
                meilleur = i;
            }
        }
        centre = meilleur;
    }
}

float Pales::ecart(std::size_t battement) const noexcept {
    const std::size_t suivant = battement + 1;
    const std::size_t fin     = suivant < m_centres.size() ? m_centres[suivant]
                                                           : m_centres[0] + m_boucle.size();
    return static_cast<float>(fin - m_centres[battement]);
}

float Pales::valeur(const Grain& g) const noexcept {
    const std::size_t n  = m_boucle.size();
    const std::size_t nb = m_centres.size();
    const float bord  = ecart(g.position < 0.0f ? (g.battement + nb - 1) % nb : g.battement);
    const float fondu = 0.5f + 0.5f * std::cos(PI * g.position / bord);
    const float       entier = std::floor(g.position);
    const float       reste  = g.position - entier;
    const std::size_t recul  = entier < 0.0f ? static_cast<std::size_t>(-entier) : 0;
    const std::size_t avance = entier > 0.0f ? static_cast<std::size_t>(entier) : 0;
    const std::size_t i      = (m_centres[g.battement] + n + avance - recul) % n;
    return fondu * (m_boucle[i] + (m_boucle[(i + 1) % n] - m_boucle[i]) * reste);
}

void Pales::lancer(float pas) noexcept {
    for (Grain& g : m_grains) {
        if (!g.actif) {
            const float avant = ecart(m_dernier);
            m_dernier         = (m_dernier + 1) % m_centres.size();
            m_centrePasse     = false;
            g                 = Grain{m_dernier, -avant, pas, true};
            return;
        }
    }
}

void Pales::lire(float* sortie, std::size_t n, float regime) noexcept {
    const float v   = std::max(regime, 0.0f);
    const float pas = v < 1.0f ? std::pow(std::max(v, REGIME_MIN), ALLONGEMENT) : v;
    for (std::size_t i = 0; i < n; ++i) {
        /* Le battement suivant se lance pour que son centre tombe un écart plus loin :
           tout de suite au plein régime, après un silence en dessous. */
        if (m_centrePasse && v >= REGIME_MIN) {
            if (m_attente >= ecart(m_dernier) * (1.0f - v / pas)) {
                lancer(pas);
            }
            m_attente += v;
        }
        float somme = 0.0f;
        for (Grain& g : m_grains) {
            if (!g.actif) {
                continue;
            }
            somme += valeur(g);
            const bool avant = g.position < 0.0f;
            g.position += g.pas;
            if (avant && g.position >= 0.0f && g.battement == m_dernier) {
                m_centrePasse = true;
                m_attente     = 0.0f;
            }
            g.actif = g.position < ecart(g.battement);
        }
        sortie[i] = somme;
    }
}

}  /* namespace artouste::audio */

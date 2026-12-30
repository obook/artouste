/*
 * BoutonMenu.cpp
 * Bouton surligné et capture des écrans du menu.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/menu/BoutonMenu.hpp"

#include <glad/glad.h>
#include <stb_image_write.h>

#include <algorithm>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <vector>

namespace artouste::app {

bool boutonSurligne(const char* libelle, const ImVec2& taille, bool vise) {
    if (!vise) {
        return ImGui::Button(libelle, taille);
    }
    /* Mêmes couleurs que la case à cocher visée, plus un liseré. */
    ImGui::PushStyleColor(ImGuiCol_Button, ImGui::GetStyleColorVec4(ImGuiCol_ButtonActive));
    ImGui::PushStyleColor(ImGuiCol_Border, ImGui::GetStyleColorVec4(ImGuiCol_Text));
    ImGui::PushStyleVar(ImGuiStyleVar_FrameBorderSize, 2.0f);
    const bool clic = ImGui::Button(libelle, taille);
    ImGui::PopStyleVar();
    ImGui::PopStyleColor(2);
    return clic;
}

bool capturerEcranMenu(const char* variable, int largeur, int hauteur, int& images) {
    /* ARTOUSTE_SHOT_IMAGE : numéro de l'image à prendre, pour capturer l'écran
       après des appuis. */
    static const int attendue = [] {
        const char* e = std::getenv("ARTOUSTE_SHOT_IMAGE");
        return (e != nullptr) ? std::max(3, std::atoi(e)) : 3;
    }();
    const char* chemin = std::getenv(variable);
    if (chemin == nullptr || chemin[0] == '\0' || ++images < attendue) {
        return false;
    }
    glFinish();
    std::vector<unsigned char> px(static_cast<std::size_t>(largeur) *
                                  static_cast<std::size_t>(hauteur) * 3u);
    glPixelStorei(GL_PACK_ALIGNMENT, 1);
    glReadBuffer(GL_BACK);
    glReadPixels(0, 0, largeur, hauteur, GL_RGB, GL_UNSIGNED_BYTE, px.data());
    stbi_flip_vertically_on_write(1);
    stbi_write_png(chemin, largeur, hauteur, 3, px.data(), largeur * 3);
    std::printf("[menu] capture %s\n", chemin);
    return true;
}

} /* namespace artouste::app */

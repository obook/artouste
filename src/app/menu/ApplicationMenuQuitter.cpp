/*
 * ApplicationMenuQuitter.cpp
 * Question posée avant de quitter depuis le menu de démarrage.
 *
 * Auteur : O. Booklage
 * Date : janvier 2027
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "app/menu/ApplicationMenuEntrees.hpp"
#include "app/menu/BoutonMenu.hpp"
#include "input/Keyboard.hpp"
#include "ui/HudWidgets.hpp"

#include <glad/glad.h>
#include <GLFW/glfw3.h>
#include <imgui.h>

#include <backends/imgui_impl_glfw.h>
#include <backends/imgui_impl_opengl3.h>

namespace artouste::app {

bool Application::confirmerQuitter() {
    /* Rester est choisi d'office : un A de trop à la manette ne ferme pas le jeu. */
    bool quitter = false;
    int  images  = 0;

    const auto  oui         = [&] { return glfwGetKey(m_window, input::toucheImprimant('o')) == GLFW_PRESS; };
    EntreesMenu precedentes = rearmerEntreesMenu(m_window);
    bool        pvOui       = oui();
    while (glfwWindowShouldClose(m_window) == GLFW_FALSE) {
        glfwPollEvents();
        const EntreesMenu e       = lireEntreesMenu(m_window);
        const bool        gauche  = frontMenu(e.gauche, precedentes.gauche);
        const bool        droite  = frontMenu(e.droite, precedentes.droite);
        const bool        valider = frontMenu(e.valider, precedentes.valider);
        const bool        annuler = frontMenu(e.quitter, precedentes.quitter);
        const bool        toucheO = frontMenu(oui(), pvOui);
        if (gauche || droite) {
            quitter = !quitter;
        }

        int fbw = 0;
        int fbh = 0;
        glfwGetFramebufferSize(m_window, &fbw, &fbh);
        glViewport(0, 0, fbw, fbh);
        glClearColor(0.09f, 0.11f, 0.13f, 1.0f); /* même fond que le menu */
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        m_hud.updateScale(fbw, fbh);
        ImGui_ImplOpenGL3_NewFrame();
        ImGui_ImplGlfw_NewFrame();
        ImGui::NewFrame();

        const ImVec2 centre(ImGui::GetIO().DisplaySize.x * 0.5f,
                            ImGui::GetIO().DisplaySize.y * 0.5f);
        ImGui::SetNextWindowPos(centre, ImGuiCond_Always, ImVec2(0.5f, 0.5f));
        ImGui::Begin("Artouste -- quitter",
                     nullptr,
                     ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove |
                         ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_AlwaysAutoResize |
                         ImGuiWindowFlags_NoSavedSettings);
        ImGui::TextUnformatted("Quitter le simulateur ?");
        ImGui::Separator();
        const ImVec2 taille(ui::hud_widgets::sc(150.0f), 0.0f);
        const bool   clicRester = boutonSurligne("Rester", taille, !quitter);
        ImGui::SameLine();
        const bool clicQuitter = boutonSurligne("Quitter", taille, quitter);
        ImGui::Separator();
        ImGui::TextDisabled("Gauche/droite : choisir   Entrée/A : valider   O : quitter   Échap/B : rester");
        ImGui::End();

        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        if (capturerEcranMenu("ARTOUSTE_SHOT_QUITTER", fbw, fbh, images)) {
            return true;
        }
        glfwSwapBuffers(m_window);

        if (toucheO || clicQuitter || (valider && quitter)) {
            return true;
        }
        if (annuler || clicRester || valider) {
            return false;
        }
    }
    return true; /* fenêtre fermée par la croix */
}

} /* namespace artouste::app */

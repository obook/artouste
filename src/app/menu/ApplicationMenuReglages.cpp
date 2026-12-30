/*
 * ApplicationMenuReglages.cpp
 * Panneau des réglages graphiques, ouvert depuis le menu de démarrage. Un
 * niveau de qualité règle tout, puis chaque ligne se corrige à part.
 *
 * Les niveaux et les valeurs vivent dans ReglagesQualite.cpp, l'écriture de
 * config.txt dans config/ConfigEcriture.cpp.
 *
 * Auteur : O. Booklage
 * Date : décembre 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "app/ReglagesQualite.hpp"
#include "app/menu/ApplicationMenuEntrees.hpp"
#include "app/menu/BoutonMenu.hpp"
#include "app/menu/NavigationMenu.hpp"
#include "ui/HudWidgets.hpp"

#include <glad/glad.h>
#include <GLFW/glfw3.h>
#include <imgui.h>

#include <backends/imgui_impl_glfw.h>
#include <backends/imgui_impl_opengl3.h>

#include <array>
#include <cstdio>
#include <optional>
#include <string>

namespace artouste::app {

namespace {

/* Dans l'ordre de LigneReglage. */
constexpr std::array<const char*, NB_LIGNES_REGLAGE> LIBELLES = {
    "Qualité", "  Relief fin", "  Arbres", "  Anticrénelage", "  Maillage du sol",
    "  Tuiles fines"};

constexpr int LIGNE_BOUTONS = NB_LIGNES_REGLAGE;

/* Boutons du bas, de gauche à droite. */
constexpr int ENREGISTRER = 0;
constexpr int ESTIMER     = 1;
constexpr int ANNULER     = 2;

/* Une ligne : libellé, flèche, valeur, flèche. Rend le sens cliqué, 0 sinon. */
int dessinerLigne(const ReglagesQualite& r, int i, bool visee) {
    const auto ligne = static_cast<LigneReglage>(i);
    const auto sc    = [](float v) { return ui::hud_widgets::sc(v); };
    int        sens  = 0;

    ImGui::PushID(i);
    if (visee) {
        ImGui::PushStyleColor(ImGuiCol_Text, ImGui::GetStyleColorVec4(ImGuiCol_CheckMark));
    }
    ImGui::AlignTextToFramePadding();
    ImGui::TextUnformatted(LIBELLES[static_cast<std::size_t>(i)]);
    ImGui::SameLine(sc(180.0f));
    if (ImGui::ArrowButton("moins", ImGuiDir_Left)) {
        sens = -1;
    }
    const std::string valeur = libelleValeur(r, ligne);
    const float       vide   = sc(150.0f) - ImGui::CalcTextSize(valeur.c_str()).x;
    ImGui::SameLine(sc(210.0f) + 0.5f * vide);
    ImGui::TextUnformatted(valeur.c_str());
    ImGui::SameLine(sc(365.0f));
    if (ImGui::ArrowButton("plus", ImGuiDir_Right)) {
        sens = +1;
    }
    if (visee) {
        ImGui::PopStyleColor();
    }
    if (ligne == LigneReglage::Msaa) {
        ImGui::SameLine();
        ImGui::TextDisabled("au prochain lancement");
    }
    ImGui::PopID();
    return sens;
}

} /* namespace */

void Application::runReglages() {
    glfwSetInputMode(m_window, GLFW_CURSOR, GLFW_CURSOR_NORMAL);

    const ReglagesQualite avant = lireDepuis(m_config);
    ReglagesQualite       voulu = avant;

    int  visee  = 0; /* ligne visée, les boutons venant après les réglages */
    int  bouton = ENREGISTRER;
    int  images = 0;
    bool fini   = false;
    bool echec  = false; /* config.txt refusé : on le dit avant de fermer */
    std::string estimation; /* résultat du bouton Estimer */

    m_config.premierLancement = false; /* le conseil du menu a servi */

    /* Remplit les lignes sans rien écrire : à l'utilisateur d'enregistrer. */
    const auto estimer = [&] {
        const std::optional<double> ms = estimerTempsImage();
        if (!ms) {
            estimation = "Estimation impossible.";
            return;
        }
        voulu = reglagesDe(qualiteConseillee(*ms));
        char texte[128];
        std::snprintf(texte, sizeof(texte), "%.0f ms par image. Qualité conseillée : %s.", *ms,
                      libelleValeur(voulu, LigneReglage::Qualite).c_str());
        estimation = texte;
    };

    const auto enregistrer = [&] {
        if (echec) {
            fini = true;
            return;
        }
        echec = !enregistrerQualite(resolveAssetDir() / "config.txt", voulu);
        fini  = !echec;
        poserDans(m_config, voulu);
        appliquerReglagesQualite();
        /* L'anticrénelage seul ne demande pas de recharger la carte. */
        ReglagesQualite sansMsaa = voulu;
        sansMsaa.msaa            = avant.msaa;
        if (!(sansMsaa == avant)) {
            m_cartesRemaniees = true;
        }
    };

    EntreesMenu precedentes = rearmerEntreesMenu(m_window);
    while (!fini && glfwWindowShouldClose(m_window) == GLFW_FALSE) {
        glfwPollEvents();
        const EntreesMenu e = lireEntreesMenu(m_window);
        /* Les fronts se lisent toujours. Après un échec, il ne reste que Fermer. */
        const int haut = frontMenu(e.haut, precedentes.haut) ? 1 : 0;
        const int bas  = frontMenu(e.bas, precedentes.bas) ? 1 : 0;
        if (!echec) {
            visee = (visee + bas - haut + LIGNE_BOUTONS + 1) % (LIGNE_BOUTONS + 1);
        }
        const int  gauche  = frontMenu(e.gauche, precedentes.gauche) ? 1 : 0;
        const int  droite  = frontMenu(e.droite, precedentes.droite) ? 1 : 0;
        int        sens    = droite - gauche;
        const bool valider = frontMenu(e.valider, precedentes.valider);
        const bool annuler = frontMenu(e.quitter, precedentes.quitter);
        const bool mesurer = frontMenu(e.turbine, precedentes.turbine); /* Espace/X */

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
        ImGui::Begin("Artouste -- réglages",
                     nullptr,
                     ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove |
                         ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_AlwaysAutoResize |
                         ImGuiWindowFlags_NoSavedSettings);

        ImGui::BeginDisabled(echec); /* déjà appliqué : il ne reste qu'à fermer */
        for (int i = 0; i < NB_LIGNES_REGLAGE; ++i) {
            if (const int clic = dessinerLigne(voulu, i, visee == i); clic != 0) {
                visee = i;
                sens  = clic;
            }
        }
        ImGui::EndDisabled();
        ImGui::Separator();
        if (echec) {
            ImGui::TextColored(ImVec4(1.0f, 0.82f, 0.30f, 1.0f),
                               "config.txt n'est pas modifiable. "
                               "Les réglages valent pour cette partie, sauf l'anticrénelage.");
        } else if (!estimation.empty()) {
            ImGui::TextColored(ImVec4(1.0f, 0.82f, 0.30f, 1.0f), "%s", estimation.c_str());
        }
        const ImVec2 taille(ui::hud_widgets::sc(150.0f), 0.0f);
        const auto   vise = [&](int b) { return visee == LIGNE_BOUTONS && bouton == b; };
        const bool   clicValider =
            boutonSurligne(echec ? "Fermer" : "Enregistrer", taille, vise(ENREGISTRER));
        bool clicAnnuler = false;
        bool clicEstimer = false;
        if (!echec) {
            ImGui::SameLine();
            clicEstimer = boutonSurligne("Estimer", taille, vise(ESTIMER));
            ImGui::SameLine();
            clicAnnuler = boutonSurligne("Annuler", taille, vise(ANNULER));
        }
        ImGui::Separator();
        ImGui::TextDisabled("Flèches ou joysticks : choisir et changer   Entrée/A : valider");
        ImGui::TextDisabled("Estimer cherche la qualité adaptée à ce PC, en une dizaine de secondes.");
        ImGui::TextDisabled("L'écran Cartes règle les arbres et les tuiles carte par carte.");
        ImGui::End();

        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        if (capturerEcranMenu("ARTOUSTE_SHOT_REGLAGES", fbw, fbh, images)) {
            break;
        }
        glfwSwapBuffers(m_window);

        if (sens != 0 && !echec && visee == LIGNE_BOUTONS) {
            bouton = boutonVoisin(bouton, sens, {true, true, true});
        } else if (sens != 0 && !echec) {
            decaler(voulu, static_cast<LigneReglage>(visee), sens);
        }
        /* A sur une ligne mène à Enregistrer, un second A enregistre. */
        const bool surBoutons = visee == LIGNE_BOUTONS;
        if (valider && !surBoutons) {
            visee  = LIGNE_BOUTONS;
            bouton = ENREGISTRER;
        }
        const auto active = [&](int b) { return valider && surBoutons && bouton == b; };
        if (annuler || clicAnnuler || active(ANNULER)) {
            fini = true;
        } else if (clicValider || active(ENREGISTRER)) {
            enregistrer();
            visee  = LIGNE_BOUTONS; /* en cas d'échec, seul Fermer reste */
            bouton = ENREGISTRER;
        } else if ((mesurer || clicEstimer || active(ESTIMER)) && !echec) {
            estimer();
            precedentes = rearmerEntreesMenu(m_window);
            visee       = LIGNE_BOUTONS;
            bouton      = ENREGISTRER;
        }
    }
}

} /* namespace artouste::app */

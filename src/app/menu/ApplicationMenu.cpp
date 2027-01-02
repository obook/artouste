/*
 * ApplicationMenu.cpp
 * Menu de démarrage affiché dans la fenêtre (Dear ImGui) : choix de la carte à
 * charger et du démarrage immédiat de la turbine. Il remplace l'ancien launch.bat,
 * bloqué par le Contrôle intelligent des applications de Windows (un script non signé
 * qui lance un exécutable non signé). L'exe Windows étant une application fenêtrée
 * (pas de console), le menu doit vivre dans la fenêtre, cliquable au doigt. La
 * découverte des cartes vit dans ApplicationMenuMaps.cpp et l'écran de chargement
 * générique dans ApplicationLoadingScreen.cpp.
 *
 * Auteur : O. Booklage
 * Date : juillet 2026
 * Licence : GPL v2
 */

#include "app/Application.hpp"
#include "app/menu/ApplicationMenuEntrees.hpp"
#include "app/menu/BoutonMenu.hpp"
#include "app/menu/NavigationMenu.hpp"
#include "input/Keyboard.hpp"
#include "render/LoadedHelicopter.hpp"
#include "render/Terrain.hpp"
#include "ui/HudWidgets.hpp"
#include "VersionAffichee.hpp"

#include <glad/glad.h>
#include <GLFW/glfw3.h>
#include <imgui.h>

#include <backends/imgui_impl_glfw.h>
#include <backends/imgui_impl_opengl3.h>

#include <array>
#include <string>
#include <vector>

namespace artouste::app {

namespace {

enum class Action { Aucune, Demarrer, Demo, Cartes, Reglages, Quitter, Telecharger };

struct Bouton {
    const char* libelle;
    float       largeur;
    Action      action;
};

/* Télécharger reste en dernier : il s'affiche à part, sous l'annonce. */
constexpr std::array BOUTONS = {Bouton{"Démarrer", 160.0f, Action::Demarrer},
                                Bouton{"Démo", 120.0f, Action::Demo},
                                Bouton{"Cartes", 120.0f, Action::Cartes},
                                Bouton{"Réglages", 120.0f, Action::Reglages},
                                Bouton{"Quitter", 120.0f, Action::Quitter},
                                Bouton{"Télécharger", 140.0f, Action::Telecharger}};
constexpr int NB_BOUTONS_FIXES = static_cast<int>(BOUTONS.size()) - 1;

} /* namespace */

bool Application::runStartupMenu() {
    /* Le curseur n'est visible QUE pendant un menu : partout ailleurs, y compris
       sur les écrans de chargement, il est masqué (voir run, ApplicationLifecycle).
       Il resurgissait au-dessus du chargement d'une carte, celui-ci s'étant allongé.
       Le rétablir ici et le remasquer en sortant fait de ce menu son seul
       propriétaire, plutôt que de compter sur l'entrée en vol pour le cacher. */
    glfwSetInputMode(m_window, GLFW_CURSOR, GLFW_CURSOR_NORMAL);
    struct RemasquerEnSortant {
        GLFWwindow* fenetre;
        ~RemasquerEnSortant() { glfwSetInputMode(fenetre, GLFW_CURSOR, GLFW_CURSOR_HIDDEN); }
    } remasquer{m_window};

    const std::vector<MapEntry> cartes = recenserCartes(resolveAssetDir());
    if (cartes.empty()) {
        return true; /* aucune carte recensée : on laisse initScene décider (config/défaut) */
    }

    /* Carte cochée : celle de config.txt, ou la première si elle est introuvable. */
    std::size_t selection = 0;
    for (std::size_t i = 0; i < cartes.size(); ++i) {
        if (cartes[i].dir == m_config.terrain) {
            selection = i;
        }
    }
    /* Position du curseur clavier/manette : les cartes, puis les deux cases à cocher. */
    std::size_t curseur = selection;
    bool turbine = m_config.turbineRunning; /* turbine et rotor déjà démarrés ? */
    bool finApresMidi = false;     /* départ à midi pour voir la nuit tomber ? */
    bool lancer = false;           /* passe à true quand l'utilisateur valide */
    bool demoChoisi = false;       /* passe à true si l'utilisateur choisit la démo */
    /* Le menu lit les entrées directement dans GLFW (clavier + manette) plutôt que la
       navigation interne d'ImGui : comportement déterministe, indépendant du focus et du
       compositeur. La souris reste gérée par les widgets ImGui. m_inMenu neutralise le
       callback clavier de vol le temps du menu (sinon T, L, C... agiraient sur une scène
       pas encore initialisée). */
    m_inMenu = true;

    /* Silence pendant le menu : on suspend les sons de vol (moteur, rotor, son de
       démarrage). Sans danger au lancement (l'audio n'est pas encore initialisé :
       setPaused sort aussitôt). Au retour en vol, updateAudio rappelle setPaused(false)
       et tout reprend. */
    m_audio.setPaused(true);
    /* La radio, elle, est coupée pour de bon (pas seulement suspendue) : setPaused
       laisse le flux réseau actif en arrière-plan, ce qui le ferait reprendre tout seul
       au retour en vol -- même si l'utilisateur n'a rien redemandé. Quitter une carte
       pour le menu doit couper la radio, comme si on l'éteignait. */
    m_audio.stopRadio();

    /* Bouton surligné : Démarrer sur une carte, aucun sur une case à cocher. */
    int bouton = 0;
    int images = 0; /* pour la capture ARTOUSTE_SHOT_MENU */

    /* TOUT doit rester accessible au clavier et à la manette : les clics ne sont
       qu'un raccourci pour qui a la souris, jamais le seul chemin. */
    const auto touche = [&](char lettre) {
        return glfwGetKey(m_window, input::toucheImprimant(lettre)) == GLFW_PRESS;
    };

    /* États précédents amorcés avec l'état courant, ici et au retour d'un autre
       écran : l'Échap qui a fait sortir du vol, encore tenu, quitterait le jeu. */
    EntreesMenu precedentes;
    bool        pvCartes = false;
    bool        pvReglages = false;
    bool        pvMaj    = false;
    const auto  rearmer  = [&] {
        /* L'écran Cartes masque le curseur en sortant. */
        glfwSetInputMode(m_window, GLFW_CURSOR, GLFW_CURSOR_NORMAL);
        precedentes = rearmerEntreesMenu(m_window);
        pvCartes    = touche('c');
        pvReglages  = touche('r');
        pvMaj       = touche('m');
    };
    rearmer();

    while (glfwWindowShouldClose(m_window) == GLFW_FALSE && !lancer) {
        glfwPollEvents();

        const EntreesMenu e      = lireEntreesMenu(m_window);
        Action            action = Action::Aucune;

        /* Déplacement cyclique : les cartes, la case turbine, la case fin
           d'après-midi, puis retour à la première carte. Sur une case, la carte
           choisie reste celle d'avant. */
        const std::size_t positions = cartes.size() + 2;
        const std::size_t avant     = curseur;
        if (frontMenu(e.haut, precedentes.haut)) {
            curseur = (curseur + positions - 1) % positions;
        }
        if (frontMenu(e.bas, precedentes.bas)) {
            curseur = (curseur + 1) % positions;
        }
        if (curseur < cartes.size()) {
            selection = curseur;
        }
        if (curseur != avant) {
            bouton = (curseur < cartes.size()) ? 0 : AUCUN_BOUTON;
        }
        /* Gauche et droite : les boutons. Télécharger n'existe que s'il y a une
           mise à jour. */
        std::vector<bool> actifs(BOUTONS.size(), true);
        actifs.back() = m_maj.disponible();
        /* Pas de tour par la gauche : Démarrer mènerait droit à Quitter. */
        if (frontMenu(e.gauche, precedentes.gauche) && bouton > 0) {
            bouton = boutonVoisin(bouton, -1, actifs);
        }
        if (frontMenu(e.droite, precedentes.droite)) {
            bouton = boutonVoisin(bouton, +1, actifs);
        }
        /* Espace/X : coche la case sous le curseur, la turbine depuis une carte. */
        if (frontMenu(e.turbine, precedentes.turbine)) {
            if (curseur == cartes.size() + 1) {
                finApresMidi = !finApresMidi;
            } else {
                turbine = !turbine;
            }
        }
        if (frontMenu(e.valider, precedentes.valider)) {
            /* Entrée/A : le bouton surligné, ou la case sous le curseur. */
            if (bouton != AUCUN_BOUTON) {
                action = BOUTONS[static_cast<std::size_t>(bouton)].action;
            } else if (curseur == cartes.size()) {
                turbine = !turbine;
            } else {
                finApresMidi = !finApresMidi;
            }
        }
        if (frontMenu(e.demo, precedentes.demo)) {
            action = Action::Demo;
        }
        if (frontMenu(e.quitter, precedentes.quitter)) {
            action = Action::Quitter;
        }
        if (frontMenu(touche('c'), pvCartes)) {
            action = Action::Cartes;
        }
        if (frontMenu(touche('r'), pvReglages)) {
            action = Action::Reglages;
        }
        /* Page du projet, seulement si une version plus récente y attend. */
        if (frontMenu(touche('m'), pvMaj) && m_maj.disponible()) {
            action = Action::Telecharger;
        }

        int fbw = 0;
        int fbh = 0;
        glfwGetFramebufferSize(m_window, &fbw, &fbh);
        glViewport(0, 0, fbw, fbh);
        glClearColor(0.09f, 0.11f, 0.13f, 1.0f); /* fond sombre neutre */
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);

        m_hud.updateScale(fbw, fbh); /* police et espacements à l'échelle (avant NewFrame) */

        ImGui_ImplOpenGL3_NewFrame();
        ImGui_ImplGlfw_NewFrame();
        ImGui::NewFrame();

        const ImVec2 centre(ImGui::GetIO().DisplaySize.x * 0.5f,
                            ImGui::GetIO().DisplaySize.y * 0.5f);
        ImGui::SetNextWindowPos(centre, ImGuiCond_Always, ImVec2(0.5f, 0.5f));
        ImGui::Begin("Artouste -- choix du vol",
                     nullptr,
                     ImGuiWindowFlags_NoResize | ImGuiWindowFlags_NoMove |
                         ImGuiWindowFlags_NoCollapse | ImGuiWindowFlags_AlwaysAutoResize |
                         ImGuiWindowFlags_NoSavedSettings);

        ImGui::TextUnformatted("Simulateur Alouette II SE.3130");
        ImGui::Separator();
        ImGui::TextUnformatted("Carte :");
        for (std::size_t i = 0; i < cartes.size(); ++i) {
            if (ImGui::RadioButton(libelleCarte(cartes[i]).c_str(), selection == i)) {
                selection = i;
                curseur = i;
                bouton = 0;
            }
        }
        ImGui::Separator();
        /* La case sous le curseur est surlignée, sinon on ne voit pas où l'on est. */
        auto caseACocher = [&](const char* libelle, bool* valeur, std::size_t position) {
            const bool vise = curseur == position;
            if (vise) {
                ImGui::PushStyleColor(ImGuiCol_FrameBg, ImGui::GetStyleColorVec4(ImGuiCol_FrameBgActive));
                ImGui::PushStyleColor(ImGuiCol_Text, ImGui::GetStyleColorVec4(ImGuiCol_CheckMark));
            }
            ImGui::Checkbox(libelle, valeur);
            if (vise) {
                ImGui::PopStyleColor(2);
            }
        };
        caseACocher("Turbine et rotor déjà démarrés (décollage immédiat)", &turbine, cartes.size());
        caseACocher("Après-midi", &finApresMidi, cartes.size() + 1);
        ImGui::Separator();
        const auto dessinerBouton = [&](int i) {
            const Bouton& b = BOUTONS[static_cast<std::size_t>(i)];
            if (boutonSurligne(b.libelle, ImVec2(ui::hud_widgets::sc(b.largeur), 0.0f),
                               bouton == i)) {
                action = b.action;
            }
        };
        for (int i = 0; i < NB_BOUTONS_FIXES; ++i) {
            if (i > 0) {
                ImGui::SameLine();
            }
            dessinerBouton(i);
        }
        ImGui::Separator();
        ImGui::TextDisabled("Flèches/stick : choisir   Entrée/A : valider   Espace/X : turbine   "
                            "D/Y : démo");
        ImGui::TextDisabled("C : cartes   R : réglages   Échap/B : quitter");
        ImGui::TextDisabled("%s", ARTOUSTE_VERSION_STRING);
        if (m_config.premierLancement) {
            ImGui::Separator();
            ImGui::TextColored(ImVec4(1.0f, 0.82f, 0.30f, 1.0f),
                               "Premier lancement : dans Réglages, Estimer choisit la qualité "
                               "adaptée à ce PC.");
        }
        /* Version plus récente publiée : on la signale sans rien imposer -- le vol
           part comme d'habitude, la proposition attend en bas du menu (voir
           MiseAJour.hpp). Le bouton ouvre le navigateur ; l'adresse reste écrite
           en clair pour qui préfère la saisir lui-même. */
        if (m_maj.disponible()) {
            ImGui::Separator();
            ImGui::TextColored(ImVec4(1.0f, 0.82f, 0.30f, 1.0f),
                               "Version %s disponible (vous avez %s).",
                               m_maj.versionPubliee().c_str(),
                               ARTOUSTE_VERSION_SEMVER);
            dessinerBouton(NB_BOUTONS_FIXES);
            ImGui::SameLine();
            ImGui::TextDisabled("M : ouvrir %s", PAGE_PROJET);
        }
        ImGui::End();

        ImGui::Render();
        ImGui_ImplOpenGL3_RenderDrawData(ImGui::GetDrawData());
        if (capturerEcranMenu("ARTOUSTE_SHOT_MENU", fbw, fbh, images)) {
            break;
        }
        glfwSwapBuffers(m_window);

        /* L'action part une fois l'image finie : un autre écran ouvre ses propres
           images ImGui et ne peut pas le faire au milieu de celle-ci. */
        switch (action) {
            case Action::Demo: demoChoisi = true; [[fallthrough]];
            case Action::Demarrer: lancer = true; break;
            case Action::Cartes:
                runGestionnaireCartes();
                rearmer();
                break;
            case Action::Reglages:
                runReglages();
                rearmer();
                break;
            case Action::Quitter:
                /* B change le HUD en vol : un appui de trop fermait le jeu. */
                if (confirmerQuitter()) {
                    glfwSetWindowShouldClose(m_window, GLFW_TRUE);
                }
                bouton = (curseur < cartes.size()) ? 0 : AUCUN_BOUTON;
                rearmer();
                break;
            case Action::Telecharger: MiseAJour::ouvrirPage(); break;
            case Action::Aucune: break;
        }
    }

    m_inMenu = false; /* le callback clavier de vol reprend son rôle */

    if (!lancer) {
        return false; /* fenêtre fermée ou "Quitter" : on ne charge pas la scène */
    }

    m_menu.terrain = cartes[selection].dir;
    m_menu.turbine = turbine ? 1 : 0;
    m_menu.finApresMidi = finApresMidi;
    m_menu.demo = demoChoisi; /* démo demandée : lancée par initScene/applyMenuSession */
    /* Mode zombie : démarre automatiquement sur une carte dédiée (zombieOnly, ex.
       dax-arene), qui n'a alors pas d'autre usage -- un lancement normal doit y
       démarrer le combat. Lancé par initScene/applyMenuSession. */
    m_menu.combat = cartes[selection].zombieOnly;
    /* Présentation de départ, identique à chaque lancement depuis le menu : vue
       cockpit, HUD complet et livrée armée de terre. Les moteurs, eux, sont remis
       dans l'état choisi ci-dessus (turbine démarrée ou à froid) par
       initScene/applyMenuSession. La livrée n'est qu'enregistrée ici ; son
       application (setLivery) se fait au chargement de la scène. */
    m_viewMode = 1;                          /* vue cockpit, la place du pilote */
    m_prevCamView = -1;                      /* la caméra repart d'un état neuf */
    m_hudMode = ui::HudMode::Overlay;        /* HUD complet */
    m_livery = render::Livery::ArmeeDeTerre; /* livrée armée de terre (verte) */
    return true;
}

} /* namespace artouste::app */

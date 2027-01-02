# Cible exécutable principale du simulateur.

# Version affichée dans le pied du menu de démarrage : dernière release (tag
# v*, sans le "v") suivie du nombre total de commits, comme la notice PDF
# (voir build.sh, section "Chaine de version affichee dans la notice"). Calculée
# à la configuration : un ./cmake après un nouveau commit ou tag la rafraîchit,
# mais pas un simple rebuild sans reconfiguration.
set(ARTOUSTE_VERSION_STRING "version de développement")
find_package(Git QUIET)
if(GIT_FOUND)
    execute_process(
        COMMAND ${GIT_EXECUTABLE} describe --tags --abbrev=0 --match "v*"
        WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
        OUTPUT_VARIABLE ARTOUSTE_GIT_TAG
        OUTPUT_STRIP_TRAILING_WHITESPACE
        ERROR_QUIET
    )
    if(ARTOUSTE_GIT_TAG)
        execute_process(
            COMMAND ${GIT_EXECUTABLE} rev-list --count HEAD
            WORKING_DIRECTORY ${CMAKE_SOURCE_DIR}
            OUTPUT_VARIABLE ARTOUSTE_GIT_COMMIT_COUNT
            OUTPUT_STRIP_TRAILING_WHITESPACE
            ERROR_QUIET
        )
        string(REGEX REPLACE "^v" "" ARTOUSTE_GIT_TAG "${ARTOUSTE_GIT_TAG}")
        set(ARTOUSTE_VERSION_STRING "v${ARTOUSTE_GIT_TAG}.${ARTOUSTE_GIT_COMMIT_COUNT}")
    endif()
endif()
message(STATUS "  version (pied de menu) : ${ARTOUSTE_VERSION_STRING}")

# En-tête et non option de compilation : une option qui change à chaque commit
# ferait recompiler toute la cible. Le fichier n'est réécrit que s'il change.
file(CONFIGURE
    OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/generated/VersionAffichee.hpp"
    CONTENT "#pragma once\n#define ARTOUSTE_VERSION_STRING \"${ARTOUSTE_VERSION_STRING}\"\n"
)

add_executable(artouste
    main.cpp
    app/lifecycle/ApplicationLifecycle.cpp
    app/lifecycle/ApplicationRun.cpp
    app/lifecycle/ApplicationWindow.cpp
    app/lifecycle/ApplicationSession.cpp
    app/scene/ApplicationAssets.cpp
    app/scene/ApplicationScene.cpp
    app/scene/ApplicationSceneSoleil.cpp
    app/scene/ApplicationSceneTerrain.cpp
    app/scene/ApplicationSceneShaders.cpp
    app/scene/ApplicationSceneConfig.cpp
    app/loop/ApplicationLoop.cpp
    app/loop/ApplicationControls.cpp
    app/loop/ApplicationCameraAudio.cpp
    app/loop/ApplicationVueSol.cpp
    app/loop/ApplicationRotorRadio.cpp
    app/input/ApplicationInputKeyboard.cpp
    app/input/ApplicationInputButtons.cpp
    app/render/ApplicationSun.cpp
    app/render/ApplicationRender.cpp
    app/render/ApplicationRenderWorld.cpp
    app/render/ApplicationRenderTerrain.cpp
    app/render/ApplicationRenderActors.cpp
    app/render/ApplicationRenderEffects.cpp
    app/render/ApplicationProjecteur.cpp
    app/render/ApplicationRenderSouffle.cpp
    app/monuments/ApplicationAmpoules.cpp
    app/monuments/ApplicationMonuments.cpp
    app/monuments/ApplicationPhare.cpp
    app/ground/ApplicationGround.cpp
    app/ground/ApplicationGroundShadow.cpp
    app/ground/ApplicationGroundHapi.cpp
    app/hud/ApplicationHudInstruments.cpp
    app/hud/ApplicationHudLanding.cpp
    app/hud/ApplicationHudNav.cpp
    app/ApplicationCapture.cpp
    app/ApplicationCaptureHud.cpp
    app/menu/ApplicationMenu.cpp
    app/menu/ApplicationMenuEntrees.cpp
    app/menu/BoutonMenu.cpp
    app/menu/NavigationMenu.cpp
    app/ReglagesQualite.cpp
    app/menu/ApplicationMenuSession.cpp
    app/menu/ApplicationMenuMaps.cpp
    app/menu/ApplicationMenuEstimation.cpp
    app/menu/ApplicationMenuReglages.cpp
    app/menu/ApplicationMenuQuitter.cpp
    app/menu/ApplicationMenuCartes.cpp
    app/menu/ApplicationMenuCartesInventaire.cpp
    app/menu/cartes/EcranCartesActions.cpp
    app/menu/cartes/EcranCartesAnnonce.cpp
    app/menu/cartes/EcranCartesBoutons.cpp
    app/menu/cartes/EcranCartesClavier.cpp
    app/menu/cartes/EcranCartesDetail.cpp
    app/menu/cartes/EcranCartesManette.cpp
    app/menu/cartes/EcranCartesMesures.cpp
    app/menu/cartes/EcranCartesRegles.cpp
    app/menu/cartes/EcranCartesTableau.cpp
    app/cartes/FabriqueTuiles.cpp
    app/cartes/fabrique/FabriqueBoucle.cpp
    app/cartes/fabrique/FabriqueCalage.cpp
    app/cartes/fabrique/FabriqueReseau.cpp
    app/cartes/fabrique/FabriqueReliefBloc.cpp
    app/cartes/fabrique/FabriqueReliefBoucle.cpp
    app/cartes/fabrique/FabriqueReliefCalage.cpp
    app/cartes/fabrique/FabriqueReliefReseau.cpp
    app/cartes/fabrique/FabriqueReliefTuiles.cpp
    app/menu/ApplicationLoadingScreen.cpp
    app/Config.cpp
    app/config/ConfigCles.cpp
    app/config/ConfigCompletion.cpp
    app/config/ConfigEcriture.cpp
    app/config/ConfigRenommage.cpp
    app/config/ConfigTexte.cpp
    app/CycleJourNuit.cpp
    app/DemoPilot.cpp
    app/LandingAutopilot.cpp
    app/CartesGraphiques.cpp
    app/LigneCommande.cpp
    app/SouffleRotor.cpp
    app/MiseAJour.cpp
    app/combat/CombatMode.cpp
    app/combat/ZombieHorde.cpp
    app/combat/ZombieHordeInstances.cpp
    app/combat/Weapon.cpp
    app/combat/RocketSystem.cpp
    app/combat/RocketSystemVues.cpp
    app/combat/ProjectileSystem.cpp
    app/combat/WaveManager.cpp
    audio/AudioEngineControl.cpp
    audio/AudioEngineRadio.cpp
    audio/Pales.cpp
    input/Keyboard.cpp
    input/Gamepad.cpp
    input/GamepadAxes.cpp
    input/GamepadButtons.cpp
    input/InputSystem.cpp
    physics/RigidBody.cpp
    physics/FlightModel.cpp
    physics/FlightModelContact.cpp
    physics/FlightAssist.cpp
    physics/Raycast.cpp
    physics/Turbine.cpp
    render/Shader.cpp
    render/Dds.cpp
    render/Bc7.cpp
    render/Mesh.cpp
    render/Primitives.cpp
    render/Camera.cpp
    render/Terrain.cpp
    render/terrain/ChargerHeightmap.cpp
    render/terrain/TerrainDetail.cpp
    render/terrain/TerrainMaillage.cpp
    render/terrain/TerrainMetadata.cpp
    render/terrain/PlansEau.cpp
    render/terrain/TerrainPads.cpp
    render/TerrainSetup.cpp
    render/TerrainQuery.cpp
    render/tuiles/Pyramide.cpp
    render/tuiles/Fenetre.cpp
    render/tuiles/FenetreEnvoi.cpp
    render/tuiles/FenetreLecture.cpp
    render/tuiles/FenetreTextures.cpp
    render/relief/FenetreRelief.cpp
    render/relief/FenetreReliefOuverture.cpp
    render/relief/FenetreReliefTuiles.cpp
    render/hapi/Hapi.cpp
    render/buildings/BuildingsMesh.cpp
    render/buildings/BuildingsCouleurs.cpp
    render/buildings/BuildingsEmprise.cpp
    render/buildings/BuildingsGeometrie.cpp
    render/buildings/BuildingsDraw.cpp
    render/vegetation/Vegetation.cpp
    render/vegetation/VegetationMasks.cpp
    render/vegetation/VegetationWaterMask.cpp
    render/vegetation/VegetationBuildingMask.cpp
    render/vegetation/VegetationForestMask.cpp
    render/vegetation/VegetationScatter.cpp
    render/vegetation/VegetationBudget.cpp
    render/SkinnedModelLoad.cpp
    render/SkinnedModelMarche.cpp
    render/SkinnedModelCalage.cpp
    render/SkinnedModelAnim.cpp
    render/ExplosionModel.cpp
    render/ExplosionModelPose.cpp
    render/combat/SkinnedZombies.cpp
    render/combat/SkinnedZombiesDraw.cpp
    render/combat/ExplosionFx.cpp
    render/combat/Projectiles.cpp
    render/combat/ZombieEyes.cpp
    render/Lampadaires.cpp
    render/SouffleFx.cpp
    render/Clouds.cpp
    render/HelicopterModel.cpp
    render/Skybox.cpp
    render/Texture.cpp
    render/OmbreHelico.cpp
    render/OmbreRelief.cpp
    render/TextureCache.cpp
    render/Model.cpp
    render/ModelLoader.cpp
    render/CelluleEmbarquee.cpp
    render/LoadedHelicopter.cpp
    render/LoadedHelicopterPilote.cpp
    render/LoadedHelicopterInstruments.cpp
    render/LoadedHelicopterPlanche.cpp
    render/LoadedHelicopterDraw.cpp
    render/LoadedHelicopterRotors.cpp
    ui/Hud.cpp
    ui/hud/HudSetup.cpp
    ui/hud/HudCorners.cpp
    ui/hud/HudAlerts.cpp
    ui/hud/HudSuperOverlay.cpp
    ui/hud/HudPadGuidance.cpp
    ui/hud/HudLabelsMinimap.cpp
    ui/hud/HudCombat.cpp
    audio/AudioEngine.cpp
    audio/AudioEngineCombat.cpp
    audio/RingBuffer.cpp
    audio/RadioStream.cpp
    audio/radio/RadioLecture.cpp
    audio/radio/RadioReseau.cpp
    audio/radio/RadioSource.cpp
    util/Journal.cpp
)

# Cellule 3dexport fondue dans le binaire (releases) : ARTOUSTE_CELLULE_EMBARQUEE
# désigne le .glb, que release.yml récupère dans un dépôt privé. Sa licence
# interdit de le livrer en fichier lisible (docs/ASSETS.md). Sans lui, le binaire
# n'embarque rien et ne trouve la cellule que sur le disque.
set(ARTOUSTE_CELLULE_EMBARQUEE "" CACHE FILEPATH
    "Cellule 3dexport (.glb) à fondre dans l'exécutable, vide pour aucune")
if(ARTOUSTE_CELLULE_EMBARQUEE)
    # Chemin relatif : pris depuis la racine du dépôt (cas de release.yml).
    get_filename_component(ARTOUSTE_CELLULE_EMBARQUEE "${ARTOUSTE_CELLULE_EMBARQUEE}"
        ABSOLUTE BASE_DIR "${CMAKE_SOURCE_DIR}")
    if(NOT EXISTS "${ARTOUSTE_CELLULE_EMBARQUEE}")
        message(FATAL_ERROR "ARTOUSTE_CELLULE_EMBARQUEE : ${ARTOUSTE_CELLULE_EMBARQUEE} introuvable")
    endif()
    find_package(Python3 REQUIRED COMPONENTS Interpreter)
    set(_cellule_cpp "${CMAKE_CURRENT_BINARY_DIR}/cellule_donnees.cpp")
    add_custom_command(
        OUTPUT  "${_cellule_cpp}"
        COMMAND Python3::Interpreter
                "${CMAKE_SOURCE_DIR}/tools/modele/embarquer_cellule.py"
                "${ARTOUSTE_CELLULE_EMBARQUEE}" "${_cellule_cpp}"
        DEPENDS "${ARTOUSTE_CELLULE_EMBARQUEE}"
                "${CMAKE_SOURCE_DIR}/tools/modele/embarquer_cellule.py"
        COMMENT "Cellule 3dexport fondue dans l'exécutable")
    target_sources(artouste PRIVATE "${_cellule_cpp}")
    message(STATUS "  cellule 3dexport embarquée : ${ARTOUSTE_CELLULE_EMBARQUEE}")
else()
    set_source_files_properties(render/CelluleEmbarquee.cpp
        PROPERTIES COMPILE_DEFINITIONS ARTOUSTE_SANS_CELLULE)
endif()

# Racine des includes du projet : permet les chemins "render/...", "util/...".
target_include_directories(artouste PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}
    ${CMAKE_CURRENT_BINARY_DIR}/generated
)

# Chemin des ressources (shaders, modèles) connu à la compilation. Pratique en
# développement ; un packaging Release (M7) copiera les assets à côté du binaire.
target_compile_definitions(artouste PRIVATE
    ARTOUSTE_ASSET_DIR="${CMAKE_SOURCE_DIR}/assets"
    # Numéro de version seul (champ VERSION du projet, ex. 0.28.0), comparé au
    # tag de la dernière release publiée par la recherche de mise à jour (voir
    # app/MiseAJour.cpp). Contrairement à ARTOUSTE_VERSION_STRING, il ne dépend
    # pas de git : une archive source hors dépôt garde le bon numéro.
    ARTOUSTE_VERSION_SEMVER="${PROJECT_VERSION}"
)

target_link_libraries(artouste
    PRIVATE
        artouste_warnings
        glfw
        glad
        glm::glm
        OpenGL::GL
        assimp::assimp
        stb_image
        bc7enc
        imgui
        miniaudio
        Threads::Threads
        ${CMAKE_DL_LIBS}
)

# macOS : miniaudio passe par CoreAudio, qui vit dans des frameworks système.
# Sans eux, l'édition de liens échoue sur des symboles _AudioObjectGetPropertyData
# et consorts. GLFW, lui, déclare déjà les siens (Cocoa, IOKit).
if(APPLE)
    target_link_libraries(artouste PRIVATE
        "-framework CoreFoundation"
        "-framework CoreAudio"
        "-framework AudioToolbox"
    )
endif()

# Radio internet : libcurl optionnelle. Si présente, on l'ajoute et on définit
# ARTOUSTE_HAS_CURL ; sinon audio/RadioStream.cpp se compile en coquille vide.
if(CURL_FOUND)
    target_link_libraries(artouste PRIVATE CURL::libcurl)
    target_compile_definitions(artouste PRIVATE ARTOUSTE_HAS_CURL)
endif()

# Synthèse vocale (TTS) des messages radio : Flite, compilé par notre wrapper
# CMake (voir cmake/Dependencies.cmake). Toujours disponible (multiplateforme).
target_link_libraries(artouste PRIVATE flite)
target_compile_definitions(artouste PRIVATE ARTOUSTE_HAS_FLITE)

# clangd / IDE
set_target_properties(artouste PROPERTIES
    CXX_STANDARD          20
    CXX_STANDARD_REQUIRED ON
    CXX_EXTENSIONS        OFF
)

# Sous Windows, on construit une application graphique (sous-système GUI) et non
# une application console : sinon une fenêtre d'invite de commande s'ouvre derrière
# le jeu. WIN32_EXECUTABLE passe en /SUBSYSTEM:WINDOWS ; comme on garde un int main()
# classique (et non WinMain), on force l'entrée standard du CRT (mainCRTStartup)
# pour que main() reste le point d'entrée. Un tel binaire n'hérite d'aucune
# console, pas même de celle du terminal qui le lance : c'est util/Journal.cpp
# qui rattrape les diagnostics.
if(WIN32)
    set_target_properties(artouste PROPERTIES WIN32_EXECUTABLE TRUE)
    if(MSVC)
        target_link_options(artouste PRIVATE /ENTRY:mainCRTStartup)
    endif()
endif()

# --- Outils de diagnostic ----------------------------------------------------

if(ARTOUSTE_BUILD_TOOLS)
    # Sonde manette : console autonome, ne dépend que de GLFW.
    add_executable(gamepad_probe tools/gamepad_probe.cpp)
    target_link_libraries(gamepad_probe PRIVATE artouste_warnings glfw)
    set_target_properties(gamepad_probe PROPERTIES
        CXX_STANDARD          20
        CXX_STANDARD_REQUIRED ON
        CXX_EXTENSIONS        OFF
    )

    # Sonde modèle 3D : charge un fichier via Assimp et dump sa structure.
    add_executable(model_probe tools/model_probe.cpp)
    target_link_libraries(model_probe PRIVATE artouste_warnings assimp::assimp glm::glm)
    set_target_properties(model_probe PROPERTIES
        CXX_STANDARD          20
        CXX_STANDARD_REQUIRED ON
        CXX_EXTENSIONS        OFF
    )

    # Sonde de cadence de marche : mesure sur le clip la vitesse à laquelle le
    # sol doit défiler pour que les pieds ne glissent pas. Demande un contexte
    # OpenGL masqué (le chargement du modèle crée la texture atlas).
    add_executable(clip_probe
        tools/clip_probe.cpp
        render/SkinnedModelAnim.cpp
        render/SkinnedModelCalage.cpp
        render/SkinnedModelLoad.cpp
        render/SkinnedModelMarche.cpp
        render/Texture.cpp
    )
    target_include_directories(clip_probe PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    target_link_libraries(clip_probe PRIVATE
        artouste_warnings assimp::assimp glm::glm glad glfw stb_image)
    set_target_properties(clip_probe PROPERTIES
        CXX_STANDARD          20
        CXX_STANDARD_REQUIRED ON
        CXX_EXTENSIONS        OFF
    )

    # Découpage d'une orthophoto en tuiles BC7 (jeu de détail d'une carte). Ne
    # touche pas à OpenGL : compression et conteneur DDS sont du calcul pur, ce
    # qui laisse l'outil utilisable sur une machine sans carte graphique.
    add_executable(orthotuiles
        tools/orthotuiles.cpp
        tools/orthotuiles/OrthoBloc.cpp
        tools/orthotuiles/OrthoCalage.cpp
        tools/orthotuiles/OrthoComplet.cpp
        tools/orthotuiles/OrthoComposition.cpp
        render/Bc7.cpp
        render/Dds.cpp
        render/tuiles/Pyramide.cpp
    )
    target_include_directories(orthotuiles PRIVATE ${CMAKE_CURRENT_SOURCE_DIR})
    target_link_libraries(orthotuiles PRIVATE
        artouste_warnings
        stb_image
        bc7enc
        Threads::Threads
    )
    set_target_properties(orthotuiles PROPERTIES
        CXX_STANDARD          20
        CXX_STANDARD_REQUIRED ON
        CXX_EXTENSIONS        OFF
    )
endif()

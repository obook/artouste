/*
 * Application.hpp
 * Classe qui pilote tout le cycle de vie du simulateur : fenêtre GLFW,
 * contexte OpenGL, mise en place de la scène et boucle principale.
 * C'est le coeur du programme, autour duquel s'articulent le rendu, la
 * physique, les entrées et le son.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "app/Config.hpp"
#include "app/DemoPilot.hpp"
#include "app/LandingAutopilot.hpp"
#include "app/LigneCommande.hpp"
#include "app/MiseAJour.hpp"
#include "app/SouffleRotor.hpp"
#include "app/cartes/EtatCarte.hpp"
#include "app/types/EtatDemo.hpp"
#include "app/types/EtatFenetre.hpp"
#include "app/types/EtatPose.hpp"
#include "app/types/EtatRadio.hpp"
#include "app/types/EtatMenu.hpp"
#include "app/types/EtatSoleil.hpp"
#include "app/types/MapEntry.hpp"
#include "app/types/MonumentInstance.hpp"
#include "app/types/OptionsCarte.hpp"
#include "app/types/RenderContext.hpp"
#include "app/cartes/FabriqueTuiles.hpp"
#include "app/combat/CombatMode.hpp"
#include "audio/AudioEngine.hpp"
#include "physics/FlightAssist.hpp"
#include "physics/FlightModel.hpp"
#include "render/Camera.hpp"
#include "render/Livery.hpp"
#include "render/PlancheBord.hpp"
#include "ui/Hud.hpp"

#include <cstddef>
#include <filesystem>
#include <memory>
#include <optional>
#include <string>
#include <vector>

struct GLFWwindow;
struct GLFWmonitor;

namespace artouste::render {
class Shader;
class Terrain;
class Buildings;
class Lampadaires;
class Vegetation;
class Clouds;
class HelicopterModel;
class LoadedHelicopter;
class Skybox;
class Mesh;
class Model;
class Texture;
class SkinnedZombies;
class ExplosionFx;
class Projectiles;
class ZombieEyes;
class SouffleFx;
class OmbreHelico;
class OmbreRelief;
} /* namespace artouste::render */

namespace artouste::input {
class InputSystem;
} /* namespace artouste::input */

namespace artouste::app {

class Application {
public:
    Application();
    ~Application();

    Application(const Application&) = delete;
    Application& operator=(const Application&) = delete;

    /* Options de lancement lues sur la ligne de commande. À appeler AVANT run(),
       qui les consulte dès le choix de la carte. */
    void appliquerOptions(const OptionsLancement& options) { m_options = options; }

    /* Initialise tout, déroule la boucle, nettoie. Renvoie un code de sortie. */
    int run();

private:
    /* Résout le point d'apparition demandé sur la ligne de commande (--monument,
       --lieu ou --lon/--lat) en coordonnées WGS84, sur le terrain courant.
       Renvoie faux si rien n'a été demandé, si le terrain n'est pas géoréférencé
       ou si le nom cherché est introuvable, auquel cas l'appareil reste au pad.
       Définie dans ApplicationScene.cpp. */
    [[nodiscard]] bool resoudrePointDapparition(float& lon, float& lat) const;

    /* --- Cycle de vie et initialisation -------------------------------------- */

    /* Vérifie que le dossier des ressources ("assets") est bien présent avant
       d'ouvrir la fenêtre. En cas d'absence (typiquement un exe lancé depuis
       l'intérieur du zip, sans les ressources à côté), affiche un message natif
       expliquant qu'il faut d'abord extraire l'archive, puis renvoie false. */
    bool assetsDisponibles();

    bool initWindow();
    bool initGL();
    void initScene();

    /* Charge les shaders, les maillages procéduraux (disque, sphère, hélipad,
       jupe) et les modèles associés (zombies, projectiles, explosions,
       hélipad texturé), plus les textures de détail. Appelée par initScene.
       Définie dans ApplicationSceneShaders.cpp. */
    void initSceneShaders();

    /* Lit la configuration et les variables d'environnement ARTOUSTE_* (démo,
       arbres, terrain, turbine, radio), charge le terrain choisi et démarre
       la démo/le combat demandés. Appelée par initScene. Définie dans
       ApplicationSceneConfig.cpp. */
    void initSceneConfig();

    /* Relief fin, arbres, tuiles et maillage, d'après m_config et les variables
       d'environnement. Pris en compte au prochain loadTerrain. */
    void appliquerReglagesQualite();

    /* Boucle de vol. Renvoie true si l'utilisateur a demandé le retour au menu (touche
       Échap), false s'il a fermé la fenêtre (on quitte alors l'application). */
    bool mainLoop();

    /* Applique un nouveau choix du menu à une session déjà en cours (retour au menu par
       Échap) : recharge le terrain s'il a changé (sinon repose l'appareil au parking),
       règle l'état de la turbine, et repart d'un état neutre (ni démo, ni pause). */
    void applyMenuSession();

    /* --- Menu de démarrage ---------------------------------------------------- */

    using MapEntry = app::MapEntry; /* voir app/types/MapEntry.hpp */

    /* Recense les cartes : chaque sous-dossier de assets/terrain contenant un
       terrain.txt, trié par nom pour un ordre stable (la première est le choix par
       défaut), sauf les cartes dédiées au mode zombie qui passent systématiquement
       en dernier. Définie dans ApplicationMenuMaps.cpp. */
    static std::vector<MapEntry> recenserCartes(const std::filesystem::path& assets);

    /* Ce qu'une carte occupe sur le disque, et ce qu'elle affiche. La
       description elle-même vit dans app/cartes/EtatCarte.hpp : le gestionnaire
       de cartes la découpe en plusieurs fichiers, qui doivent tous pouvoir la
       nommer sans passer par cette classe. */
    using EtatCarte = cartes::EtatCarte;

    /* Recense les cartes du dossier de ressources donné et mesure ce qu'elles
       occupent. Le chemin est passé en argument parce que le gestionnaire s'ouvre
       depuis le menu, avant que m_assetsDir ne soit renseigné. Parcourt des
       milliers de fichiers sur une carte tuilée : à appeler à l'ouverture de
       l'écran, pas à chaque image. */
    std::vector<EtatCarte> inventorierCartes(const std::filesystem::path& assets);

    /* Mesure d'UNE carte, celle que le gestionnaire vient de remanier. Refaire
       l'inventaire complet après une fabrication coûte une minute et demie quand
       les tuiles sont sur un disque externe, pour onze cartes dont une seule a
       changé. part sert à l'écran d'attente. */
    EtatCarte inventorierCarte(const std::filesystem::path& assets, const MapEntry& carte,
                               float part);

    /* Gestionnaire de cartes : montre l'occupation disque de chaque carte, bascule
       ses arbres et ses bâtiments, et libère la place prise par ses tuiles. Rend
       la main au menu de démarrage. Défini dans ApplicationMenuCartes.cpp. */
    void runGestionnaireCartes();

    /* Panneau des réglages graphiques, écrits dans config.txt. Rend la main au
       menu de démarrage. Défini dans ApplicationMenuReglages.cpp. */
    void runReglages();

    /* Demande s'il faut vraiment quitter, vrai si oui. Défini dans
       ApplicationMenuQuitter.cpp. */
    [[nodiscard]] bool confirmerQuitter();

    /* Temps d'une image de référence sur ce PC, en ms, à la taille actuelle de la
       fenêtre. Charge la scène si elle ne l'est pas encore. Vide en cas d'échec.
       Défini dans ApplicationMenuEstimation.cpp. */
    [[nodiscard]] std::optional<double> estimerTempsImage();

    /* Menu de démarrage affiché dans la fenêtre (ImGui) : choix de la carte et du
       démarrage immédiat de la turbine, à la place de l'ancien launch.bat (bloqué par
       le Contrôle intelligent des applications de Windows). Les choix sont déposés dans
       m_menu.terrain / m_menu.turbine, lus ensuite par initScene(). Renvoie false si
       l'utilisateur ferme la fenêtre sans lancer (on quitte alors sans charger la scène).
       Non appelé en mode capture ni quand la carte est déjà imposée par une variable
       d'environnement. */
    bool runStartupMenu();

    /* Affiche un message centré ("Chargement...") puis force son rendu à l'écran
       (swap buffer immédiat) avant de lancer une étape bloquante (chargement de
       terrain, du modèle 3D...) : sans cela, la fenêtre reste figée sur la dernière
       image du menu pendant 3-4 s, sans retour visuel. Appelle glfwPollEvents()
       pour éviter que l'OS ne marque la fenêtre "ne répond pas". Nécessite que
       m_hud soit déjà initialisé (contexte ImGui). Définie dans ApplicationMenu.cpp. */
    /* Écran d'attente affiché avant un chargement bloquant. progression < 0
       n'affiche que le message ; entre 0 et 1, une barre s'y ajoute (voir la
       préparation de l'orthophoto dans TextureCache.hpp). */
    void renderLoadingScreen(const char* message, float progression = -1.0f);

    /* --- Ressources et fenêtre ------------------------------------------------ */

    /* Localise le dossier des ressources "assets" (variable d'environnement, puis à
       côté de l'exécutable, puis chemin de compilation). Statique : utilisable avant
       toute initialisation, notamment par le menu de démarrage. Définie dans
       ApplicationScene.cpp. */
    static std::filesystem::path resolveAssetDir();

    /* Plein écran sans bordure (résolution native du bureau, sans changement de mode
       vidéo) ou fenêtré. Masque le curseur en plein écran, le rétablit en fenêtré.
       toggleFullscreen est reliée à la touche F ; le lancement se fait en plein écran. */
    void setFullscreen(bool on);
    void toggleFullscreen();

    /* Moniteur sur lequel se met le plein écran : celui qui contient la fenêtre au
       moment de l'appel (le gestionnaire de fenêtres l'ouvre sur l'écran actif, celui
       du curseur), plutôt que le "principal" GLFW qui peut être un autre écran. Repli
       sur le moniteur principal si la position n'est pas exploitable. */
    GLFWmonitor* monitorForWindow() const;

    /* --- Terrain et cycle jour/nuit -------------------------------------------- */

    using OptionsCarte = app::OptionsCarte; /* voir app/types/OptionsCarte.hpp */

    /* Racine où chercher les jeux de tuiles : clé "tuiles_dossier" de la
       configuration, surchargée par ARTOUSTE_TUILES, et rendue absolue depuis le
       dossier du jeu si elle est relative. Utilisable dès le menu, avant même le
       chargement de la scène. Définie dans ApplicationScene.cpp. */
    [[nodiscard]] std::filesystem::path racineTuiles() const;

    /* Lit les options effectives d'une carte. Définie dans ApplicationScene.cpp. */
    [[nodiscard]] OptionsCarte optionsEffectives(const std::filesystem::path& dossierCarte) const;

    /* Charge (ou recharge) le terrain nommé : relief, bâtiments et position de
       départ. Réutilisable au runtime, notamment pour basculer sur Arcachon quand
       la démo est lancée alors qu'une autre carte est affichée. */
    void loadTerrain(const std::string& name);

    /* En montagne, enneige un vol sur deux. ARTOUSTE_NEIGE force l'altitude de la
       limite, ou l'absence de neige si elle est négative. */
    void tirerNeige();
    float m_neige = -1.0f; /* altitude de la limite de la neige (m), négative : aucune */

    /* (Re)règle l'heure/vitesse du soleil (m_soleil.vitesse/m_soleil.heureDepart) : la
       clé soleil_vitesse de la config par défaut, sauf sur une arène dédiée au
       mode zombie (zombie_only.txt du terrain courant, ex. Happy DeathHour) où la
       nuit est figée en permanence. Appelée par initScene ET applyMenuSession
       (pas seulement au premier lancement) : sans quoi une session qui visite une
       telle arène puis change de carte garde le temps figé indéfiniment sur les
       cartes suivantes -- le réglage n'était jamais réévalué à partir de la
       config lors d'un changement de carte en cours de session. */
    void applySunSchedule();

    /* --- Boucle principale -----------------------------------------------------
     * Auxiliaires de la boucle principale : chacun prend en charge une étape, pour
     * que mainLoop reste un enchaînement lisible plutôt qu'un long bloc unique.
     * ------------------------------------------------------------------------- */

    /* Commandes effectives de l'image : commandes du pilote automatique en mode
       démo, sinon commandes du pilote passées par le mode assisté. Met aussi à jour
       la vue et le HUD quand la démo les impose. Définie dans
       ApplicationControls.cpp. */
    physics::Controls computeControls(const physics::Controls& rawInput, float frameDt, float t);

    /* Boutons et croix de la manette (hors commandes de vol) : vue, turbine, HUD,
       pause, reset, livrée, ainsi que les réponses Oui/Non des panneaux de
       confirmation. Neutralisés pendant la démo. Définie dans
       ApplicationInputButtons.cpp. */
    void handleActionButtons();

    /* Vue du sol : place le spectateur si besoin ('entree' : on arrive dans la vue) et
       braque la caméra sur 'cible'. placeSpectateur choisit où il se tient autour de
       'centre'. Définies dans ApplicationVueSol.cpp. */
    void updateVueSol(const vec3& cible, float t, bool entree);
    [[nodiscard]] vec3 placeSpectateur(const vec3& centre, const vec3& cible, float t) const;

    /* Place la caméra selon la vue courante (poursuite, cockpit ou orbite) et gère
       le cut net au changement de vue. Définie dans ApplicationCameraAudio.cpp. */
    void updateCamera(const mat4& base, const vec3& renderPos, float yaw, float t, float frameDt);
    /* Oeil du pilote en vue cockpit, selon le poste chargé (FBX ou FlightGear). */
    [[nodiscard]] vec3 cockpitEye() const;

    /* Module les boucles sonores (rotor, turbine, vent), déclenche le son de
       démarrage et calcule l'effet Doppler de la vue orbite. Définie dans
       ApplicationCameraAudio.cpp. */
    void updateAudio(const physics::RigidBody& body,
                     const physics::Controls& controls,
                     float airspeed,
                     float turbineFraction,
                     float rotorFraction,
                     float frameDt);

    /* Fait tourner le rotor principal au prorata du régime, ou le ramène en douceur
       à sa position de parking quand la turbine est coupée. */
    void advanceRotor(float rotorFraction, float frameDt);

    /* Émet un message radio (voix de synthèse Flite + sous-titre) 2 s après que la
       turbine atteint son plein régime. Se réarme quand la turbine redescend. La
       clairance est tirée parmi plusieurs formulations ; 't' (secondes écoulées
       depuis le lancement) sert à en dater la salutation sur le cycle jour/nuit. */
    void updateRadioMessage(float turbineFraction, float t, float frameDt);

    /* Réarme l'annonce de la tour pour la session qui commence. Le réarmement
       automatique attend que la turbine redescende sous la moitié du régime, ce
       qui n'arrive jamais entre deux sessions lancées turbine chaude (mode
       zombie) : sans cet appel, seule la première du processus est annoncée. */
    void resetRadioMessage() noexcept;

    /* --- Rendu d'une image ------------------------------------------------------ */

    void renderScene(const mat4& base,
                     float rotorAngle,
                     float rotorFraction,
                     float rudder = 0.0f,
                     float cyclicLong = 0.0f,
                     float cyclicLat = 0.0f,
                     float collective = 0.0f,
                     float turbineFraction = 0.0f,
                     float timeSeconds = 0.0f);

    using RenderContext = app::RenderContext; /* voir app/types/RenderContext.hpp */

    /* Ciel en dégradé et plan de mer. Définie dans ApplicationRenderWorld.cpp. */
    void renderSkyAndSea(const RenderContext& ctx, float timeSeconds);
    /* Nappes des lacs de barrage (plans_eau.txt), après le terrain qui en découpe
       les rives. */
    void renderNappes(const RenderContext& ctx);
    /* Shader de l'eau, commun à la mer et aux nappes. houle : 1 en mer, 0 sur un lac. */
    void preparerEau(const RenderContext& ctx, const vec3& teinte, float houle);

    /* Terrain texturé (ou repli à couleurs de sommets) et bâtiments 3D extrudés.
       Définie dans ApplicationRenderTerrain.cpp. */
    void renderTerrainAndBuildings(const RenderContext& ctx);
    void renderLampadaires(const RenderContext& ctx);
    /* Halo des lampadaires (unité 9) pour un shader d'immeubles ou d'arbres. */
    void poserLueurRues(render::Shader& shader, const RenderContext& ctx) const;

    /* Monuments 3D de la carte (modèles ponctuels posés à une coordonnée), après
       les bâtiments extrudés. Ne dessine rien si la carte n'en déclare pas.
       Définie dans ApplicationMonuments.cpp. */
    void renderMonuments(const RenderContext& ctx, float timeSeconds);

    /* Phare tournant de la tour Eiffel, la nuit. Ne dessine rien si la carte n'a
       pas la tour. Définie dans ApplicationPhare.cpp. */
    void drawPhare(const RenderContext& ctx, float timeSeconds);
    /* Feux maritimes, la nuit : balises à éclats et phares tournants déclarés dans
       monuments.txt (voir FeuMarin). Définie dans ApplicationPhare.cpp. */
    void drawFeuxMarins(const RenderContext& ctx, float timeSeconds);
    /* Lampe, avec ou sans halo, en mélange additif déjà réglé par l'appelant. */
    void dessinerLampe(const RenderContext& ctx, const vec3& lampe, float rayon,
                       const vec3& couleur, float force, bool halo);

    /* Scintillement de la tour Eiffel : semis des ampoules au chargement, heure
       des éclats et dessin. Définis dans ApplicationAmpoules.cpp. */
    static std::unique_ptr<render::Mesh> semerAmpoules(const render::Model& tour);
    bool tourScintille(float timeSeconds) const;
    void drawAmpoules(const RenderContext& ctx, float timeSeconds);

    /* Charge les modèles des monuments déclarés par la carte courante et calcule
       leur matrice de pose. Appelée par loadTerrain ; définie dans
       ApplicationMonuments.cpp. */
    void loadMonuments();

    /* Végétation en billboards et nuages. Définie dans
       ApplicationRenderTerrain.cpp. */
    void renderVegetationAndClouds(const RenderContext& ctx);

    /* Mode zombie : personnages skinnés, pneus toxiques et explosions 3D
       des roquettes. Ne dessine rien hors combat. Définie dans
       ApplicationRenderActors.cpp. */
    void renderCombatEntities(const RenderContext& ctx, float timeSeconds);

    /* Hélicoptère : modèle FlightGear texturé s'il est chargé (avec ses
       instruments de cockpit dérivés de 'base'), sinon version procédurale.
       Définie dans ApplicationRenderActors.cpp. */
    void renderHelicopter(const RenderContext& ctx,
                          const mat4& base,
                          float rotorAngle,
                          float rudder,
                          float cyclicLong,
                          float cyclicLat,
                          float collective,
                          float rotorFraction);

    /* Heure du simulateur à l'instant t (s depuis le lancement), exprimée en
       secondes depuis minuit [0, 86400[. Part de l'heure locale du PC au lancement
       puis avance en temps réel (mode local) ou accéléré (mode accéléré). */
    float timeOfDaySeconds(float t) const;
    /* Ce que montrent les cadrans dessinés du poste 3dexport (ApplicationRender.cpp). */
    render::EtatPlanche etatPlanche(const mat4& base, float turbineFraction, float rotorFraction,
                                    float timeSeconds);

    /* Direction (unitaire) du soleil à l'instant t (s depuis le lancement), selon
       le mode d'heure choisi (heure locale réelle ou temps accéléré). Source unique
       pour l'éclairage, le ciel et la caméra d'orbite solaire. */
    vec3 sunDirection(float t) const;

    /* --- Décalques au sol et lueurs du moteur ----------------------------------- */

    /* Hélipads (départ + ceux du terrain) posés à plat au sol, dessinés avant
       l'appareil sans test de profondeur pour éviter le z-fighting au ras du sol.
       Définie dans ApplicationGround.cpp. */
    void drawHelipads(const mat4& view, const mat4& proj, const vec3& lightDir);
    /* Pads dessinés : ceux de helipads.txt dans l'emprise, plus celui du départ
       s'il n'en recouvre aucun. x, z monde et cap du H en degrés. */
    [[nodiscard]] std::vector<vec3> padsDessines() const;
    /* Les six feux d'un pad centré en (x, z) : position monde et type. */
    [[nodiscard]] std::vector<vec4> feuxDuPad(float x, float z) const;

    /* Balises HAPI du terrain (indicateur de pente d'approche) : une petite
       lueur au sol par balise, recolorée à chaque image selon la position de
       l'appareil par rapport à la pente d'approche visée.
       Définie dans ApplicationGroundHapi.cpp. */
    void drawHapi(const mat4& view, const mat4& proj, float timeSeconds);

    /* Ombre portée de l'appareil : rend sa profondeur vue du soleil (ou de la
       lune) dans la carte d'ombre que le sol et les hélipads lisent ensuite.
       Mêmes paramètres que renderHelicopter. Définie dans
       ApplicationGroundShadow.cpp. */
    void preparerOmbre(const RenderContext& ctx,
                       const mat4& base,
                       float rotorAngle,
                       float rotorFraction,
                       float rudder,
                       float cyclicLong,
                       float cyclicLat,
                       float collective);

    /* Traces de brûlure au sol laissées par les impacts de roquettes (mode
       zombie) : décalques sombres qui s'estompent en ~45 s, dessinés avec le
       maillage et le shader d'ombre (voir CombatMode::scorches).
       Définie dans ApplicationGround.cpp. */
    void drawScorchMarks(const mat4& view, const mat4& proj);

    /* Lueurs liées au moteur : strombo (flash rouge anti-collision au-dessus de la
       cabine, clignotant quand la turbine tourne) et tuyère (zone chaude jaune/rouge
       à la sortie de la turbine, d'intensité croissante avec le régime). */
    void drawEngineEffects(const mat4& base, float turbineFraction, float timeSeconds,
                           float nuit);

    /* Projecteur de recherche sous le nez, et lueurs douces. Définis dans
       ApplicationProjecteur.cpp. drawHalo prend un centre en repère monde ; les lueurs
       s'appellent depuis drawEngineEffects, qui pose l'état de mélange. */
    void creerProjecteur();
    void drawProjecteur(const RenderContext& ctx);
    void drawLueurProjecteur();
    void drawHalo(const vec3& centre, float rayon, const vec3& couleur, float force);
    void drawLueur(const mat4& pose, const vec3& couleur, float force, bool net);
    [[nodiscard]] mat4 repereProjecteur() const;

    /* Souffle rotor : avance le nuage de poussière soulevé près du sol (émission
       sous l'axe du mât, que 'base' situe dans le monde) puis le dessine. Un pas
       de temps nul fige le nuage sans le faire disparaître (pause).
       Définies dans ApplicationRenderSouffle.cpp. */
    void updateSouffle(const mat4& base, float rotorFraction, float collective, float dt);
    void drawSouffle(const RenderContext& ctx);

    /* --- HUD -------------------------------------------------------------------- */

    /* Pose les instruments lissés sur l'état courant de la turbine, sans les
       laisser glisser depuis les valeurs de la session précédente. */
    void calerInstruments() noexcept;

    /* Remplit les données instrumentales du HUD (altitude, vitesse, cap, régimes...)
       à partir de l'état physique courant. */
    void fillHud(ui::HudData& hud,
                 const physics::RigidBody& body,
                 const vec3& forward,
                 const physics::Controls& controls,
                 float airspeed,
                 float turbineFraction,
                 float rotorFraction,
                 float t,
                 float frameDt);

    /* Aide à l'atterrissage : réticule de centrage sur le pad le plus proche et
       score au posé (voir hud.padGuidance). Appelée par fillHud. Définie dans
       ApplicationHudLanding.cpp. */
    void updateLandingAid(ui::HudData& hud,
                          const physics::RigidBody& body,
                          const vec3& forward,
                          float frameDt);

    /* Cherche l'hélipad le plus proche de heliPos (parmi m_terrain->helipads() et le
       pad de départ m_startPos), dans le rayon PAD_SEARCH_RADIUS_M. Remplit poseMonde
       avec la position monde du pad retenu et renvoie son nom (ou nullptr si aucun pad
       n'est dans le rayon). Définie dans ApplicationHudLanding.cpp. */
    const char* padPlusProche(const vec3& heliPos, vec3& poseMonde) const noexcept;

    /* Remplit le HUD de repérage : étiquettes des lieux remarquables projetées sur la
       scène et données de la minimap (position de l'appareil, points). */
    void buildNavHud(ui::HudData& hud, const vec3& heliPos, float headingDeg, float timeSeconds);
    /* Instruments d'une capture : valeurs de croisière plausibles, réglables
       par les variables ARTOUSTE_SHOT_*. Défini dans ApplicationCaptureHud.cpp. */
    [[nodiscard]] ui::HudData hudDeCapture(const vec3& shotPos);

    /* Laisse la fenêtre de tuiles fines se remplir avant de photographier : une
       capture ne rend que trois images, la carte serait immortalisée floue.
       Défini dans ApplicationCaptureHud.cpp. */
    void attendreTuilesDeDetail();

    void captureScreenshot(const std::filesystem::path& path);
    void onResize(int width, int height);

    /* --- Actions diverses (livrée, reset, démo, atterrissage automatique) ------- */

    /* Fait défiler la livrée (touche L, bouton A, et chaque nouveau tour de démo) :
       blanche -> Gendarmerie -> armée de terre -> Protection civile -> blanche. */
    void cycleLivery();

    /* Ouvre le panneau de confirmation du retour au pad (touches R et X). Refusé
       en mode zombie, comme le confort de pilotage et le pilote automatique :
       resetToStart refait le plein (voir physics::FlightModel::reset), si bien
       que la touche annulait d'un coup tout le prix du kérosène -- celui des
       coups tirés, celui d'un choc au sol, et l'intérêt même des sphères
       bleues -- sans rien coûter à la partie en cours, ni score ni manche. */
    void demanderRetourAuPad();

    /* Bascule la turbine (touche T, bouton Start) et affiche le motif quand
       c'est refusé : sans message, la commande reste sans effet visible et le
       pilote croit à une panne de touche. */
    void basculerTurbine();

    /* Replace l'appareil au départ (appelé une fois la confirmation acceptée). */
    void resetToStart();

    /* Lance (ou relance en boucle) la démonstration automatique : appareil sur le
       pad de départ, turbine à froid puis démarrage rapide, et chorégraphie jouée
       par le pilote automatique m_demo. */
    void startDemo();

    /* Bascule le mode assisté (touche M / LB). Refusé en mode zombie, où le
       pilotage se fait sans filet : le point de passage est unique pour que le
       clavier et la manette soient bloqués ensemble. */
    void toggleAssist();

    /* Bascule l'atterrissage automatique (touche J / RB) : engage m_autoland
       vers l'hélipad le plus proche s'il est inactif, le désengage sinon (le pilote
       reprend la main). Sans effet en démo (pas de call site pendant la démo). */
    void toggleAutoland();

    /* --- Callbacks statiques GLFW ------------------------------------------------ */

    static void resizeCallback(GLFWwindow* window, int width, int height);
    /* Définie dans ApplicationInputKeyboard.cpp. */
    static void keyCallback(GLFWwindow* window, int key, int scancode, int action, int mods);

    /* ============================================================================
     * Membres, regroupés par thème : fenêtre, caméra et rendu du monde, combat,
     * hélicoptère, entrées et physique, audio et radio, temps et soleil, HUD et
     * vues, menu et configuration, état de session, livrée et rotor, aide à
     * l'atterrissage.
     * ============================================================================ */

    /* --- Fenêtre et système ------------------------------------------------------ */

    GLFWwindow* m_window = nullptr;
    int m_width = 1280;
    int m_height = 720;

    /* Carte graphique effectivement utilisée, lue une fois après création du
       contexte : glGetString ne change pas de réponse en cours de session. */
    const char* m_gpuNom     = nullptr;
    bool        m_gpuIntegre = false;

    /* --- Monde : caméra, shaders, maillages et décor ------------------------------ */

    render::Camera m_camera;
    std::filesystem::path
        m_assetsDir;           /* dossier des ressources (pour recharger un terrain au runtime) */
    std::string m_terrainName; /* nom du terrain courant (sous-dossier de assets/terrain/) */
    vec3 m_startPos{0.0f, 0.0f, 0.0f}; /* centre du H (pad) */
    vec3 m_parkPos{
        0.0f,
        0.0f,
        0.0f}; /* origine de l'appareil au parking : décalée pour centrer le mât sur le H */
    std::unique_ptr<render::Shader> m_shader;         /* géométrie à couleur (repli) */
    std::unique_ptr<render::Shader> m_modelShader;    /* géométrie texturée (modèle) */
    std::unique_ptr<render::Shader> m_terrainShader;  /* terrain réel drapé d'orthophoto */
    std::unique_ptr<render::Shader> m_seaShader;      /* plan de mer avec brume */
    std::unique_ptr<render::Shader> m_skyShader;      /* ciel en dégradé */
    std::unique_ptr<render::Shader> m_flatShader;     /* couleur unie (lueurs) */
    std::unique_ptr<render::Shader> m_faisceauShader; /* cône lumineux du projecteur */
    std::unique_ptr<render::Shader> m_lueurShader;    /* vitre allumée et halos doux */
    std::unique_ptr<render::Shader> m_shadowShader;   /* décalque sombre au dégradé doux */
    std::unique_ptr<render::Shader> m_ombreShader;    /* profondeur de l'appareil vue du soleil */
    std::unique_ptr<render::OmbreHelico> m_ombreHelico; /* carte d'ombre de l'appareil */
    std::unique_ptr<render::OmbreRelief> m_ombreRelief; /* ombre des montagnes, propre à la carte */
    mat4  m_ombreMat{1.0f};    /* repère de rendu -> carte d'ombre, pour l'image en cours */
    float m_ombreForce = 0.0f; /* force de l'ombre de l'appareil, 0 sans astre levé */
    float m_ombreCentreZ = 0.0f; /* profondeur où commence le voile dans la carte */
    std::unique_ptr<render::Shader> m_buildingShader; /* bâtiments extrudés (éclairage + brume) */
    std::unique_ptr<render::Shader> m_lampadairesShader; /* éclairage public, points additifs la nuit */
    std::unique_ptr<render::Shader> m_monumentShader; /* monuments 3D (test alpha + brume) */
    std::unique_ptr<render::Shader> m_ampoulesShader; /* éclats de la tour Eiffel (additif) */
    std::unique_ptr<render::Shader> m_vegetationShader; /* arbres en billboards instanciés */
    std::unique_ptr<render::Shader> m_cloudShader;      /* nuages en billboards (mélange alpha) */
    std::unique_ptr<render::Shader> m_zombieShader; /* mode zombie : modèle 3D skinné instancié */
    std::unique_ptr<render::Shader>
        m_projectileShader; /* mode zombie : pneus toxiques (billboard) */
    std::unique_ptr<render::Shader>
        m_explosionShader; /* mode zombie : explosion 3D animée (émissive) */
    std::unique_ptr<render::Shader>
        m_zombieEyesShader; /* mode zombie : lueur des yeux (billboard additif) */
    std::unique_ptr<render::Shader>
        m_souffleShader; /* souffle rotor : poussière en billboards instanciés */
    std::unique_ptr<render::Skybox> m_sky;
    std::unique_ptr<render::Mesh> m_shadowDisc;
    std::unique_ptr<render::Mesh> m_faisceauCone;  /* cône du projecteur (vue extérieure) */
    std::unique_ptr<render::Mesh> m_projecteurCorps; /* projecteur sous le nez */
    std::unique_ptr<render::Mesh> m_disqueLueur;   /* disque unité des vitres et halos */
    std::unique_ptr<render::Mesh> m_phareCone;     /* cône d'un faisceau du phare de la tour Eiffel */
    std::unique_ptr<render::Mesh> m_glowSphere;    /* petite sphère lumineuse (strombo, tuyère) */
    std::unique_ptr<render::Mesh> m_bonusSphere;     /* sphère du double kill (mode zombie) */
    std::unique_ptr<render::Mesh> m_bonusRocket;   /* tube noir de la fusée qui le porte */
    std::unique_ptr<render::Mesh> m_helipad;       /* marque au sol, repli procédural */
    std::unique_ptr<render::Model> m_helipadModel; /* hélipad texturé (modèle Blender) */
    std::unique_ptr<render::Mesh> m_padSkirt;      /* jupe sous le disque (pad perché) */
    std::unique_ptr<render::Texture> m_loadingImage;  /* fond de l'écran d'attente */
    std::unique_ptr<render::Texture> m_terrainDetail; /* grain rocheux du terrain (unité 1) */
    std::unique_ptr<render::Texture> m_terrainEau;    /* masque d'eau de la carte (unité 8) */
    std::unique_ptr<render::Texture> m_terrainLampes; /* halo des lampadaires au sol (unité 9) */
    std::unique_ptr<render::Texture> m_bonusTexteCarburant; /* lettrage des sphères de bonus */
    std::unique_ptr<render::Texture> m_bonusTexteSante;
    std::unique_ptr<render::Texture> m_bonusTexteMort;
    std::unique_ptr<render::Texture> m_buildingFacade; /* atlas des façades des bâtiments (unité 0) */
    std::unique_ptr<render::Texture> m_buildingCouverture; /* relief des toits (unité 1) */
    std::unique_ptr<render::Mesh> m_sea;               /* grand plan d'océan à l'horizon */
    std::unique_ptr<render::Terrain> m_terrain;
    std::unique_ptr<render::Buildings> m_buildings;   /* bâtiments 3D (BD TOPO extrudée) */
    std::unique_ptr<render::Lampadaires> m_lampadaires; /* éclairage public (BD TOPO, routes urbaines) */
    using MonumentInstance = app::MonumentInstance; /* voir app/types/MonumentInstance.hpp */

    std::vector<MonumentInstance> m_monuments;        /* monuments 3D de la carte */
    std::unique_ptr<render::Vegetation> m_vegetation; /* arbres en billboards (prototype) */
    std::unique_ptr<render::Clouds> m_clouds;         /* nuages en billboards (prototype) */

    /* --- Souffle rotor -------------------------------------------------------------
       Poussière soulevée au ras du sol : la simulation (app::SouffleRotor) est
       indépendante du rendu (render::SouffleFx). L'effet est toujours actif ; il a
       eu un interrupteur de configuration, retiré en août 2026, son coût de
       quelques centaines de billboards ne le justifiant pas. */

    SouffleRotor m_souffle;
    std::unique_ptr<render::SouffleFx> m_souffleFx;

    /* --- Mode zombie -------------------------------------------------------------- */

    std::unique_ptr<render::SkinnedZombies>
        m_zombiesRender; /* mode zombie : pack skinné animé, chargé une fois */
    std::unique_ptr<render::Projectiles> m_projectilesRender; /* mode zombie : pneus toxiques */
    std::unique_ptr<render::ZombieEyes>
        m_zombieEyesRender; /* mode zombie : lueur des yeux, deux par zombie */
    std::unique_ptr<render::ExplosionFx>
        m_explosionFx;   /* mode zombie : explosions 3D à l'impact des roquettes */
    CombatMode m_combat; /* mode zombie : horde et état de session */
    /* --- Hélicoptère ---------------------------------------------------------------- */

    std::unique_ptr<render::HelicopterModel> m_helicopter;  /* repli procédural */
    std::unique_ptr<render::LoadedHelicopter> m_loadedHeli; /* modèle FlightGear si présent */

    /* --- Entrées, physique et pilotage automatique ---------------------------------- */

    std::unique_ptr<input::InputSystem> m_input;
    physics::FlightModel m_flight;
    physics::FlightAssist m_assist; /* mode assisté : confort de pilotage (touche M / LB) */
    DemoPilot m_demo;               /* pilote automatique du mode démo (inactif par défaut) */
    LandingAutopilot m_autoland;    /* atterrissage automatique (touche J / RB) */

    /* --- Audio et radio --------------------------------------------------------------- */

    std::filesystem::path m_musicPath; /* musique jouée pendant la démo (assets/music/demo.mp3) */
    std::vector<std::string> m_radioUrls; /* stations radio, parcourues par la touche K */

    /* Brume de ce lancement, lue dans la configuration (clés brume_debut et
       brume_fin) : distances où le terrain commence à se fondre dans le ciel et
       où il y disparaît. Voir FOG_COLOR dans AppConstants.hpp pour la teinte. */
    float m_fogStart = 3000.0f;
    float m_fogEnd = 15000.0f;

    /* --- Cycle jour/nuit --------------------------------------------------------------- */

    EtatSoleil m_soleil;

    EtatDemo m_etatDemo;

    /* --- HUD et vues -------------------------------------------------------------------- */

    ui::Hud m_hud;
    audio::AudioEngine m_audio;
    /* 0 poursuite, 1 cockpit, 2 orbite, 3 orbite solaire, 4 sol. Le vol commence en
       cockpit : c'est la place du pilote, et le tableau de bord est le premier
       repère dont il a besoin. La touche C fait le tour des quatre vues. */
    static constexpr int NB_VUES = 5;
    int m_viewMode = 1;
    vec3 m_spectateur{0.0f}; /* oeil de la vue du sol (voir ApplicationVueSol.cpp) */
    /* Origine de rendu (rendu relatif à la caméra) : on retranche cette position
       horizontale (X, Z ; Y laissé à 0 pour préserver les altitudes) de la caméra et
       de toutes les géométries avant de les confier au GPU. Les coordonnées près de la
       caméra restent ainsi petites, ce qui supprime le tremblement de précision float32
       en grandes coordonnées monde (terrain de plusieurs dizaines de km). Posée au
       début de renderScene, lue par les fonctions de rendu sol/effets. */
    vec3 m_renderOrigin{0.0f};
    /* Changement de vue : cut net (voir Camera::cut). On garde la vue précédente pour
       détecter le changement. */
    int m_prevCamView = -1;    /* vue précédente (caméra), -1 au départ */
    /* Lacet de la tête du pilote en vue cockpit (rad, 0 = regard vers l'avant).
       Suit en douceur la commande de regard (L3 tenu + stick droit X) et revient à
       zéro au relâchement comme au changement de vue. */
    float m_headYaw = 0.0f;
    /* Tangage de la tête du pilote en vue cockpit (rad, 0 = regard dans l'axe,
       positif vers le haut). Même mécanique que m_headYaw. */
    float m_headPitch = 0.0f;
    /* Temps d'animation : avance comme le temps réel, mais se fige en pause (et
       pendant les panneaux de confirmation). Pilote la démo, la caméra d'orbite et
       la vibration du cockpit pour qu'ils s'arrêtent vraiment en pause. */
    float m_animTime = 0.0f;
    /* Cadence lissée (images/s) pour l'affichage du HUD 4 coins : moyenne mobile
       exponentielle du frameDt, pour un chiffre stable et lisible. */
    float m_fpsSmoothed = 0.0f;
    bool m_nrLedArmed = false; /* LED NR : rotor arrivé en régime (voir fillHud) */
    /* Régimes tels que les CADRANS les montrent, amortis comme l'est une aiguille
       réelle par son inertie (voir fillHud). Le régime physique, lui, garde son
       battement : c'est l'affichage qui traîne, pas la turbine. */
    float m_aiguilleTurbineRpm = 0.0f;
    float m_aiguilleRotorRpm   = 0.0f;
    /* Température d'huile des cadrans du poste 3dexport : elle monte en
       quelques minutes (voir etatPlanche), d'où un état. */
    float m_huileC   = 15.0f;
    float m_plancheT = 0.0f;  /* instant du dernier calcul */
    float m_freinRotor = 1.0f;  /* poignée de frein rotor, glisse vers sa position */
    vec3  m_fil{0.0f, -1.0f, 0.0f};  /* fil de laine, lissé */
    /* Valeurs réellement affichées : les précédentes calées sur la graduation de
       l'instrument, avec hystérésis. Sans elle, un régime posé sur une frontière
       d'arrondi ferait osciller le compteur entre deux graduations, ce qui est
       plus agaçant qu'un chiffre qui saute. */
    float m_turbineRpmAffiche = 0.0f;
    float m_rotorRpmAffiche   = 0.0f;
    /* Aiguille-bille lissée (voir fillHud) : les valeurs brutes suivent la physique
       image par image, l'instrument réel a l'inertie de son liquide et de son gyro. */
    float m_billeG     = 0.0f;
    float m_virageDegS = 0.0f;

    /* --- Menu et configuration ------------------------------------------------------------ */

    /* Choix du menu de démarrage (voir runStartupMenu), prioritaires sur config.txt
       mais pas sur les variables d'environnement. Terrain vide = pas de choix menu ;
       turbine -1 = pas de choix, 0 = à froid, 1 = démarrée. */
    EtatMenu m_menu;

    /* Configuration lue au lancement (assets/config.txt). Chargée tôt dans run(),
       avant l'ouverture de la fenêtre, car le MSAA doit être connu à sa création ;
       réutilisée ensuite par initScene (terrain, démo, végétation...). */
    app::Config m_config;

    /* Options de ligne de commande (carte, point d'apparition, cap), posées par
       appliquerOptions avant run(). Voir LigneCommande.hpp pour la priorité vis
       à vis de la configuration, du menu et des variables d'environnement. */
    OptionsLancement m_options;

    /* Recherche d'une version plus récente (clé "verifier_maj" de config.txt,
       coupée par ARTOUSTE_NO_MAJ). Lancée dans run() avant l'ouverture de la
       fenêtre, consultée par le menu de démarrage, qui propose alors d'ouvrir la
       page du projet. */
    app::MiseAJour m_maj;

    /* Végétation active (clé "arbres" de config.txt, vrai par défaut, forcée à faux
       par ARTOUSTE_NO_TREES). Lue par loadTerrain pour semer ou non les arbres. */
    bool m_treesEnabled = true;

    /* Fenêtre de relief fin (clé "relief_fenetre", éteinte par défaut). ARTOUSTE_RELIEF
       l'allume, ARTOUSTE_NO_RELIEF l'éteint et l'emporte. Lue par loadTerrain. */
    bool m_reliefWindow = false;

    /* Budget d'arbres effectif (clé "arbres_max" de config.txt, surchargée par
       ARTOUSTE_TREE_MAX), résolu dans initScene et passé à Vegetation par loadTerrain.
       0 = laisser Vegetation appliquer son défaut. */
    std::size_t m_treeBudget = 0;

    /* Côté de la fenêtre de tuiles fines (clé "tuiles_fenetre_px" de config.txt,
       surchargée par ARTOUSTE_TUILES_FENETRE), résolu dans initScene et passé à
       Terrain par loadTerrain. 0 = pas de détail fin. */
    int m_detailWindowPx = 0;

    /* Budget de sommets du relief dessiné (clé "relief_sommets_max", surchargée
       par ARTOUSTE_RELIEF_SOMMETS). 0 = dessiner tous les points de la carte
       d'altitude. */
    int m_reliefVertexBudget = 0;

    /* Options en vigueur pour le terrain actuellement chargé. Le gestionnaire de
       cartes peut les changer pendant que la scène est en mémoire : on les garde
       pour savoir, au retour du menu, s'il faut recharger la carte (voir
       applyMenuSession). */
    OptionsCarte m_optionsChargees;

    /* Le gestionnaire de cartes a fabriqué ou supprimé des tuiles pendant que la
       scène était en mémoire. Ni la carte choisie ni son options.txt n'en portent
       la trace, et pourtant la fenêtre de détail se construit au chargement du
       terrain : sans ce drapeau, des tuiles fraîchement téléchargées ne
       s'affichaient qu'au redémarrage du jeu. */
    bool m_cartesRemaniees = false;

    /* initScene a abouti. L'estimation du menu peut la charger avant le vol. */
    bool m_scenePrete = false;

    /* Date de dernière écriture du monuments.txt de la carte chargée, relevée au
       chargement. Comparée au retour du menu pour recharger la carte si le
       fichier a bougé : caler trente monuments demande de retoucher ce fichier
       des dizaines de fois, et sans ce test il fallait relancer le simulateur à
       chaque essai. Vaut file_time_type{} si la carte n'en a pas. Définie dans
       ApplicationMonuments.cpp (dateMonuments). */
    std::filesystem::file_time_type m_monumentsDate{};

    /* Date d'écriture du monuments.txt d'une carte, ou file_time_type{} s'il est
       absent ou illisible. */
    [[nodiscard]] std::filesystem::file_time_type
    dateMonuments(const std::filesystem::path& dossierCarte) const;

    /* --- État de session (menu, pause, plein écran) ---------------------------------------- */

    /* Passe à true quand l'utilisateur appuie sur Échap en vol : la boucle de vol rend
       la main pour réafficher le menu de démarrage (au lieu de quitter). */
    bool m_returnToMenu = false;

    /* Vrai pendant l'affichage du menu de démarrage : le callback clavier de vol
       (keyCallback) s'efface alors, car le menu lit ses propres entrées et la scène
       peut ne pas être initialisée (le menu s'affiche avant initScene au lancement). */
    bool m_inMenu = false;

    /* Plein écran sans bordure (voir setFullscreen). Géométrie de la fenêtre mémorisée
       avant de passer en plein écran, pour la restituer au retour en fenêtré (touche F). */
    EtatFenetre m_fenetre;
    /* Dernières commandes calculées : réutilisées en pause pour que les gouvernes
       dessinées et le HUD gardent leur position au lieu de revenir au neutre. */
    physics::Controls m_lastControls{};
    /* Message radio (voix de synthèse + sous-titre). */
    EtatRadio m_radio;
    /* Message court de l'atterrissage automatique (échec de l'engagement ou
       auto-désengagement), affiché quelques secondes dans le HUD. */
    std::string m_autolandMsg;
    float m_autolandMsgShow = 0.0f;
    ui::HudMode m_hudMode = ui::HudMode::Overlay; /* HUD complet au lancement ; H fait défiler */
    bool m_paused = false;
    /* Projecteur d'appareil (mode zombie, la nuit) : interrupteur (touche G) et
       cône du faisceau de l'image courante, repère de rendu (voir renderScene). */
    bool  m_projecteurVoulu = false;
    float m_projecteurOn    = 0.0f;
    vec3  m_projecteurPos{0.0f};
    vec3  m_projecteurDir{0.0f, -1.0f, 0.0f};
    vec3  m_projecteurHaut{0.0f, 1.0f, 0.0f}; /* haut de l'appareil, où tient l'étrier */
    bool m_confirmReset = false; /* panneau Oui/Non avant un reset (touche X/R) */
    bool m_confirmDemo = false;  /* panneau Oui/Non avant de lancer la démo (réservé) */

    /* --- Livrée et rotor ------------------------------------------------------------------- */

    render::Livery m_livery =
        render::Livery::Gendarmerie; /* livrée par défaut (touche L / bouton A) */
    float m_rotorAngle =
        0.0f; /* angle du rotor principal (rad) : rotation au régime rotor, parking à l'arrêt */
    float m_parkOffset =
        0.0f; /* décalage aléatoire de la position de parking (pale pas pile dans l'axe) */
    float m_closingSpeed =
        0.0f; /* vitesse de rapprochement caméra<->appareil lissée (effet Doppler, vue orbite) */
    physics::Turbine::State m_prevTurbineState =
        physics::Turbine::State::Arret; /* pour déclencher le son de démarrage au bon moment */

    /* --- Aide à l'atterrissage --------------------------------------------------------------
     * État persistant entre les images (mode assisté).
     * ------------------------------------------------------------------------------------- */
    EtatPose m_pose;
};

} /* namespace artouste::app */

/*
 * LoadedHelicopter.hpp
 * Hélicoptère assemblé à partir des fichiers du modèle FlightGear (.ac) :
 * fuselage texturé, intérieur, planche de bord et rotors (moyeu et pales
 * chargés séparément, puis animés à régime fixe).
 *
 * Les fichiers FlightGear utilisent un repère différent du nôtre. Au chargement
 * et au dessin, on applique donc des corrections (rotation de 180 degrés et
 * décalage vertical pour poser les patins au sol) afin d'orienter et de placer
 * l'appareil correctement dans la scène.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "render/BrasPilote.hpp"
#include "render/Livery.hpp"
#include "render/Model.hpp"
#include "render/PlancheBord.hpp"
#include "util/Math.hpp"

#include <array>
#include <filesystem>
#include <vector>

namespace artouste::render {

class Shader;

class LoadedHelicopter {
public:
    /* 'modelFile' est le .ac du fuselage ; toutes les autres pièces (intérieur,
       pilote, rotors, planche de bord) sont cherchées à côté de lui. */
    explicit LoadedHelicopter(const std::filesystem::path& modelFile);

    /* Vrai si le fuselage a bien été chargé. Sinon, l'appelant se rabat sur
       l'hélicoptère de remplacement construit par le code. */
    [[nodiscard]] bool loaded() const noexcept { return !m_fuselage.empty(); }
    /* Cellule glTF (modèle 3dexport) : certains repères de feux diffèrent du .ac. */
    [[nodiscard]] bool gltf() const noexcept { return m_gltf; }
    /* Cellule glTF portant son propre poste (planche, commandes, pilotes). */
    [[nodiscard]] bool posteGltf() const noexcept { return m_posteGltf; }

    /* Dessine l'appareil complet. 'base' place et oriente l'hélicoptère dans le
       monde ; 'rotorAngle' est l'angle du rotor principal (rad), géré par
       l'application (rotation au régime du rotor, puis parking à l'arrêt).
       'fullPilot' vaut vrai en vues externes (pilote entier) et faux en vue
       cockpit (pilote sans tête ni casque : on voit ses bras et ses jambes, mais
       la caméra n'est plus enfermée dans sa tête).
       'rudder' est la commande de palonnier ([-1, +1]) : elle fait basculer les
       pédales et, en vue cockpit, les jambes du pilote.
       'cyclicLong' et 'cyclicLat' ([-1, +1]) inclinent le manche cyclique (tangage
       et roulis) ; en vue cockpit, l'avant-bras droit du pilote suit le manche.
       'collective' ([0, +1]) lève le levier de collectif (commande de la main gauche).
       'rotorFraction' ([0, 1]) est le régime rotor : il fait passer les pales nettes
       aux plans flous du modèle. */
    void draw(Shader& shader, const mat4& base, float rotorAngle, float rotorFraction = 0.0f,
              bool fullPilot = true,
              float rudder = 0.0f, float cyclicLong = 0.0f, float cyclicLat = 0.0f,
              float collective = 0.0f, float altitudeM = 0.0f, float varioMs = 0.0f,
              float vitesseKmh = 0.0f) const;

    /* Ce que montrent les cadrans dessinés (montre, tachymètre, unité
       triple...). À donner à chaque image, avant draw. */
    void setEtatPlanche(const EtatPlanche& etat) noexcept { m_etatPlanche = etat; }

    /* Applique une livrée : origine (métal), Gendarmerie (bleu) ou armée de terre
       (olive). Commute la texture du fuselage, des pales et de l'arceau de queue,
       et la tenue (chemise et casque) de tous les segments du pilote. */
    void setLivery(Livery livery);

    /* Charge du rotor (poussée / poids) pour la conicité des pales : 1 en
       stationnaire, 0 collectif en bas. Affichage seul. */
    void setChargeRotor(float charge) noexcept { m_chargeRotor = charge; }

    /* Rayon du rotor principal, en mètres (longueur d'une pale). */
    static constexpr float MAIN_ROTOR_RADIUS = 5.0f;

    /* Distance horizontale, vers l'avant, entre l'origine du modèle (que la
       physique place dans le monde) et l'axe du mât rotor. Vaut la composante X du
       moyeu MAIN_HUB une fois la correction de repère appliquée. Sert à garer
       l'appareil mât centré sur le H, et non son origine. */
    static constexpr float ROTOR_FORWARD_OFFSET = 2.142f;

private:
    /* Petit raccourci de rendu : fixe la matrice du modèle puis dessine la pièce.
       'opacityScale' sert au fondu des pales selon le régime. */
    void drawModel(Shader& shader, const Model& model, const mat4& transform, Pass pass,
                   float opacityScale = 1.0f) const;

    /* Chargement des trois instruments FlightGear du tableau de bord (altimètre,
       vario, anémomètre), chacun découpé en cadran fixe et aiguilles. Appelé
       par le constructeur. */
    void loadInstruments(const std::filesystem::path& dir);

    /* Pose les instruments FlightGear sur la planche du poste (3dexport ou
       SE 3130 du modèle libre), puis charge les cadrans dessinés. */
    void poserSurPlanche(const std::filesystem::path& dir);

    /* Cadrans dessinés : charge la lame d'aiguille, les coupoles des voyants
       et la rose du compas, puis dessine aiguilles, voyants et rose selon
       m_etatPlanche. Définis dans LoadedHelicopterPlanche.cpp. */
    void chargerPlanche(const std::filesystem::path& dir);
    void dessinerPlanche(Shader& shader, const mat4& root, float vitesseKmh) const;
    /* Lampes de planche sur les faces peintes dans l'atlas de la cellule :
       allumées le temps du dessin de la cellule, éteintes ensuite. */
    void lampesFacesGltf(Shader& shader, bool allumees) const;

    /* Dessine la cellule : fuselage, intérieur, pilotes, et les commandes animées
       (jambes, bras du pilote, palonnier, manche cyclique, levier de collectif). */
    void drawAirframe(Shader& shader, const mat4& root, bool fullPilot, float rudder,
                      float cyclicLong, float cyclicLat, float collective) const;

    /* Dessine la planche de bord et ses instruments selon l'état de vol. */
    void drawInstruments(Shader& shader, const mat4& root, float altitudeM, float varioMs,
                         float vitesseKmh) const;

    /* Dessine les rotors (moyeux et pales, principaux et de queue), animés à partir
       de l'angle du rotor principal. Le régime commande le fondu vers le flou. Les
       pales suivent les commandes : collectif et cyclique devant, palonnier derrière. */
    void drawRotors(Shader& shader, const mat4& root, float rotorAngle, float rotorFraction,
                    float rudder, float cyclicLong, float cyclicLat, float collective) const;

    /* Passe transparente : vitrages. Rayures et poussière seulement vues du poste. */
    void drawVitrages(Shader& shader, const mat4& root, bool vuePoste) const;

    /* Tenue de rechange (chemise et casque) d'un segment du pilote : une texture
       de rechange par livrée. Tous les segments du pilote (torse, bras, jambes) sont
       découpés dans le même fichier general_pilot.ac/.png (voir le constructeur),
       donc chacun a besoin de sa propre copie de ces textures de rechange : une
       Model ne partage pas son cache de textures avec les autres. */
    struct PilotSkin {
        Model*         model            = nullptr;
        const Texture* blanche          = nullptr;
        const Texture* gendarmerie      = nullptr;
        const Texture* armeeDeTerre     = nullptr;
        const Texture* protectionCivile = nullptr;
    };
    /* Charge le pilote et ses segments animables. Défini dans
       LoadedHelicopterPilote.cpp. */
    void chargerPilote(const std::filesystem::path& dir);

    /* Dessine les deux occupants, mains et pieds sur leurs commandes. 'cyclicR' :
       inclinaison des manches ; 'leverLocal' : levier de collectif sur son embase. */
    void dessinerEquipage(Shader& shader, const mat4& root, bool fullPilot, float rudder,
                          const mat4& cyclicR, const mat4& leverLocal) const;

    /* Charge les trois tenues de rechange d'un segment du pilote et l'enregistre
       pour que setLivery() puisse ensuite commuter sa texture. Appelé une fois
       par segment (torse, bras, jambes) depuis le constructeur. */
    void loadPilotSkin(const std::filesystem::path& pilotDir, Model& model);

    std::vector<PilotSkin> m_pilotSkins;

    Model              m_fuselage;
    /* Redressement du fuselage seul : identité pour les modèles .ac FlightGear,
       quart de tour et recalage vertical pour un modèle glTF (voir constructeur). */
    mat4               m_fuselageFix{1.0f};
    bool               m_gltf = false;  /* cellule glTF : intérieur et arceau du .ac non dessinés */
    /* Cellule glTF avec son propre poste (planche, commandes, pilotes figés) :
       plus aucune pièce du poste FlightGear n'est dessinée. */
    bool               m_posteGltf = false;
    Model              m_equipageDroit;   /* pilote, siège droit, sans la tête */
    Model              m_tetePilote;      /* sa tête et son casque (cachés en vue cockpit) */
    Model              m_equipageGauche;  /* copilote, siège gauche */
    float              m_chargeRotor            = 1.0f;     /* voir setChargeRotor */
    const Texture*     m_liveryBlanche          = nullptr;  /* livrée blanche (fuselage) */
    const Texture*     m_liveryGendarmerie      = nullptr;  /* livrée bleue (fuselage) */
    const Texture*     m_liveryArmeeDeTerre     = nullptr;  /* livrée olive (fuselage) */
    const Texture*     m_liveryProtectionCivile = nullptr;  /* livrée rouge (fuselage) */
    const Texture*     m_tailBladeLivery   = nullptr;  /* pales de queue Gendarmerie (jaune zébré rouge) */
    const Texture*     m_tailGuardLivery   = nullptr;  /* arceau de queue Gendarmerie (jaune uni) */
    const Texture*     m_tailBladeVerte    = nullptr;  /* armée de terre, modèle libre */
    const Texture*     m_tailGuardVert     = nullptr;
    const Texture*     m_mainBladeArmee    = nullptr;  /* pales olive à bout rouge */
    const Texture*     m_mainBlurArmee     = nullptr;  /* même chose, rotor lancé */
    const Texture*     m_mainDiscArmee     = nullptr;
    const Texture*     m_tailGuardOrigine  = nullptr;  /* arceau de queue livrée d'origine (gris métal) */
    Model              m_interior;
    /* Équipage du modèle libre, partagé par les deux sièges. */
    struct Membre {
        Model  haut;  /* bras ou cuisse */
        Model  bas;   /* avant-bras ou jambe */
        OsBras os{};  /* articulations au repos : épaule, coude, poignet (ou hanche, genou, cheville) */
    };
    Model                 m_buste;       /* torse, sans la tête */
    Model                 m_tete;        /* cachée au poste pour le pilote */
    Model                 m_casque;
    Model                 m_mainDroite;  /* moulée sur la poignée du cyclique */
    Model                 m_mainGauche;  /* moulée sur la poignée du collectif */
    Model                 m_mainDroitePosee;  /* mains ouvertes du copilote, sur ses cuisses */
    Model                 m_mainGauchePosee;
    Membre                m_brasDroit;
    Membre                m_brasGauche;
    std::array<Membre, 2> m_jambes;      /* gauche, droite */
    std::array<Model, 2>  m_pieds;       /* gauche, droit */
    Model              m_pedalLeft;     /* pédale gauche (paloG, animée au palonnier) */
    Model              m_pedalRight;    /* pédale droite (paloD, animée au palonnier) */
    Model              m_cyclic;        /* manche cyclique (recopié devant chaque siège) */
    Model              m_collectiveBase;  /* embase du levier de collectif (fixe) */
    Model              m_collectiveLever; /* levier de collectif (pivote avec la commande) */
    Model              m_panel;         /* planche SE 3130 du modèle libre, sans les faces */
    Model              m_facesPlanche;  /* ses faces de cadrans, éclairées la nuit */
    Model              m_freinRotor;    /* sa poignée de frein rotor, mobile */
    Model              m_sieges;        /* sièges, banquette et ceintures du modèle libre */
    Model              m_siegesArmee;   /* skaï marine et banquette en toile */

    /* Altimètre : cadran seul, ses deux aiguilles sont m_aiguille. */
    Model              m_altStatic;
    mat4               m_altPlace{1.0f};  /* pose du cadran dans le repère racine */
    bool               m_hasAlt = false;

    /* Vario (VSI) : cadran seul, son aiguille est m_aiguille. */
    Model              m_vsiStatic;
    mat4               m_vsiPlace{1.0f};  /* pose du cadran dans le repère racine */

    /* Cadrans dessinés : une lame d'aiguille commune et l'état qu'elles
       affichent. */
    Model              m_aiguille;
    Model              m_traitFoi;    /* trait blanc devant la rose du compas */
    Model              m_bille;       /* bille de l'indicateur de virage */
    std::vector<Model> m_voyants;     /* coupoles des voyants, par couleur et état */
    Model              m_roseCompas;  /* bande graduée devant la fenêtre du compas */
    EtatPlanche        m_etatPlanche;
    bool               m_hasVsi = false;

    /* Anémomètre (ASI) : cadran seul, son aiguille est m_aiguille. */
    Model              m_asiStatic;
    mat4               m_asiPlace{1.0f};  /* pose du cadran dans le repère racine */
    bool               m_hasAsi = false;
    Model              m_mainHub;
    Model              m_mainArm;            /* bras, du moyeu à la pale */
    Model              m_mainBlade;
    Model              m_mainBlur;           /* propblur : pale élargie, une par pale */
    Model              m_mainDisc;           /* propdisc : secteur répété autour du mât */
    Model              m_tailHub;
    Model              m_tailBlade;
    Model              m_tailBlur;
    Model              m_tailDisc;
    Model              m_tailGuard;          /* arceau de protection du rotor de queue */
    Model              m_feux;               /* feux rouges du toit et de la poutre */
    Model              m_feuxAvant;          /* feux de position avant, rouge et vert */
    Model              m_antenne;            /* tige du fil de laine du modèle libre */
    Model              m_filLaine;
    Model              m_ouies;              /* ouïes d'aération des portes du modèle libre */
    Model              m_turbine;            /* turbine et boîte de transmission du modèle libre */
    Model              m_tuyereCourbe;
    Model              m_tuyereManchon;      /* armée de terre, années 1980 */
    bool               m_versionArmee = false;  /* tuyère à manchon et sièges de l'armée de terre */
    float              m_matitePeinture = 0.0f; /* selon la livrée, voir setLivery */
    std::filesystem::path m_dossier;         /* dossier du modèle, pour les textures des feux */
};

}  /* namespace artouste::render */

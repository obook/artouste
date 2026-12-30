/*
 * LoadedHelicopter.cpp
 * Construction de l'hélicoptère chargé : assemblage des pièces (fuselage,
 * intérieur, pilote et ses bras/jambes articulés, commandes, rotors, décalques)
 * à partir des fichiers FlightGear. Le chargement des instruments animés et le
 * dessin sont dans LoadedHelicopterInstruments.cpp et LoadedHelicopterDraw.cpp.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "render/LoadedHelicopter.hpp"

#include "render/LoadedHelicopterDetail.hpp"
#include "render/Shader.hpp"

#include <cmath>
#include <string>
#include <utility>
#include <vector>

namespace artouste::render {

using namespace heli_detail;

LoadedHelicopter::LoadedHelicopter(const std::filesystem::path& modelFile) {
    const std::filesystem::path dir = modelFile.parent_path();
    m_dossier = dir;
    /* Listes de nœuds à écarter au chargement :
       - skipBody : plans flous des rotors (blur/disc), doublons HDR des vitrages,
         version flotteurs du train (on garde les patins, par défaut chez FlightGear),
         et les roues (roueD/roueG) que l'on ne veut pas afficher.
       - skipRotor : uniquement les plans flous des rotors. */
    const std::vector<std::string> skipBody{"hdr", "blur", "disc", "flotteur", "barre", "roue"};
    const std::vector<std::string> skipRotor{"blur", "disc"};
    /* Nœuds à rendre translucides : la verrière de cabine et les vitres de porte.
       On ne vise pas "tourvitre" : c'est un maillage qui mêle le vitrage avant ET la
       partie pleine au niveau du tableau de bord ; le laisser opaque évite que cette
       partie pleine devienne un trou transparent. (Le vrai correctif serait de scinder
       ce maillage dans le modèle pour ne rendre transparent que le verre.) */
    const std::vector<std::string> glass{"verriere", "vitreporte"};

    std::vector<std::string> skipFuselage = skipBody;
    skipFuselage.emplace_back("equipage");     /* pilotes du poste glTF, chargés à part */
    skipFuselage.emplace_back("tete-pilote");
    skipFuselage.emplace_back("lampe");        /* anciens feux, remplacés par feux et feux-avant */
    m_fuselage  = loadPart(modelFile, skipFuselage, glass);

    /* Modèle glTF (.glb/.gltf) : autre convention d'axes que les .ac FlightGear
       (nez vers +Z au lieu de -X), redressée d'un quart de tour au dessin. Le
       fichier est déjà à l'échelle et à la hauteur du .ac (voir
       tools/modele/convertir_3dexport.py) ; ses livrées sont des atlas portés
       par ses nœuds livree-* (voir setLivery), et il apporte son propre
       intérieur et son arceau de queue. */
    if (const std::string ext = modelFile.extension().string();
        ext == ".glb" || ext == ".gltf") {
        m_gltf        = true;
        m_fuselageFix = glm::rotate(mat4(1.0f), -PI / 2.0f, vec3{0.0f, 1.0f, 0.0f});
        std::printf("[modèle] cellule glTF : quart de tour, livrée et intérieur du .ac ignorés.\n");
        /* Poste du FBX gardé à la conversion (option --poste) : ses deux pilotes
           sont dans des noeuds à part, un par siège, et la tête du pilote aussi. */
        m_equipageDroit  = loadPart(modelFile, {"fuselage", "verriere", "gauche", "tete", "commande", "livree"});
        m_tetePilote     = loadPart(modelFile, {"fuselage", "verriere", "equipage", "commande", "livree"});
        m_equipageGauche = loadPart(modelFile, {"fuselage", "verriere", "droit", "tete", "commande", "livree"});
        m_posteGltf      = !m_equipageDroit.empty();
    }
    /* Livrées de rechange du fuselage : blanc, bleu Gendarmerie, olive armée de
       terre et rouge Protection civile, préchargées dans le cache du fuselage et
       activables à la demande (setLivery). */
    m_liveryBlanche          = m_fuselage.acquireTexture(dir / "texture-blanche.png");
    m_liveryGendarmerie      = m_fuselage.acquireTexture(dir / "texture-gendarmerie.png");
    m_liveryArmeeDeTerre     = m_fuselage.acquireTexture(dir / "texture-armeedeterre.png");
    m_liveryProtectionCivile = m_fuselage.acquireTexture(dir / "texture-protectioncivile.png");
    m_interior  = loadPart(dir / "Interior/interior.ac", skipBody, glass);
    /* Intérieur de cabine : version assombrie par l'occlusion ambiante cuite
       (voir tools/livree/make_interior_ao.py), posée comme texture de rechange
       pour laisser intacte la texture d'origine du modèle FlightGear. Fichier
       absent : acquireTexture renvoie nullptr et l'original reste en place. */
    m_interior.setLivery(m_interior.acquireTexture(dir / "Interior/interior-occlusion.png"));

    chargerPilote(dir);

    /* Palonnier : pédales gauche (paloG) et droite (paloD) isolées, pour les faire
       basculer en sens opposé au palonnier. */
    m_pedalLeft  = loadPart(dir / "Interior/Panel/Instruments/pedals/pedals.ac", {"palod"});
    m_pedalRight = loadPart(dir / "Interior/Panel/Instruments/pedals/pedals.ac", {"palog"});
    /* Manche cyclique : la colonne complète, recopiée devant chaque siège. */
    m_cyclic = loadPart(dir / "Interior/Panel/Instruments/yokes/yoke.ac", skipBody);

    /* Levier de collectif, chargé en deux morceaux pour pouvoir animer le levier
       (qui pivote) sans bouger son embase (fixée au plancher). */
    const std::filesystem::path collectivePath =
        dir / "Interior/Panel/Instruments/collective/collective.ac";
    m_collectiveBase  = loadPart(collectivePath, {"collective"});  /* ne garde que l'embase */
    m_collectiveLever = loadPart(collectivePath, {"base"});        /* ne garde que le levier */

    /* Planche de bord SE 3130 du modèle libre, d'après le manuel de vol
       (tools/modele/planche_se3130.py) : la caisse, et à part les faces des
       cadrans, que les lampes de planche éclairent la nuit. Le poste 3dexport
       a la sienne dans la cellule. */
    if (!m_posteGltf) {
        const std::filesystem::path planche = dir / "Interior/Panel/planche-se3130.glb";
        m_panel        = loadPart(planche, {"faces", "frein"});
        m_facesPlanche = loadPart(planche, {"caisse", "frein"});
        m_freinRotor   = loadPart(planche, {"caisse", "faces"});
        /* Sièges, banquette et ceintures (tools/modele/sieges_se3130.py). */
        m_sieges      = loadPart(dir / "Interior/sieges-se3130.glb", {});
        m_siegesArmee = loadPart(dir / "Interior/sieges-se3130-armeedeterre.glb", {});
    }

    /* Instruments animés du tableau de bord (chargés à part, voir
       LoadedHelicopterInstruments.cpp). */
    loadInstruments(dir);
    poserSurPlanche(dir);

    /* Pièces des rotors : moyeu et pale, principaux et de queue. Une seule pale
       est chargée par rotor, puis recopiée et tournée à l'affichage. */
    m_mainHub   = loadPart(dir / "Externals/MainRotor/rotor-tete.glb", {});
    m_mainArm   = loadPart(dir / "Externals/MainRotor/rotor-bras.glb", {});
    m_mainBlade = loadPart(dir / "Externals/MainRotor/rotor-pale.glb", {});
    m_mainBladeArmee =
        m_mainBlade.acquireTexture(dir / "Externals/MainRotor/rotor-armeedeterre.png");
    m_tailHub   = loadPart(dir / "Externals/TailRotor/tailrotor.ac", skipRotor);
    m_tailBlade = loadPart(dir / "Externals/TailRotor/blade.ac", skipRotor);
    /* Plans flous du modèle : ils sont dans blade.ac, à côté de la pale nette. On
       recharge donc le fichier deux fois en écartant ce qu'on ne veut pas. Le
       propblur (pale élargie) se pose sur chaque pale, le propdisc (secteur de
       disque) se répète tout autour du mât, d'où deux pièces séparées. */
    m_mainBlur = loadPart(dir / "Externals/MainRotor/blade.ac", {"blade", "disc"});
    m_mainDisc = loadPart(dir / "Externals/MainRotor/blade.ac", {"blade", "blur"});
    const std::filesystem::path disqueArmee =
        dir / "Externals/MainRotor/mainrotor-armeedeterre.png";
    m_mainBlurArmee = m_mainBlur.acquireTexture(disqueArmee);
    m_mainDiscArmee = m_mainDisc.acquireTexture(disqueArmee);
    m_tailBlur = loadPart(dir / "Externals/TailRotor/blade.ac", {"blade", "disc"});
    m_tailDisc = loadPart(dir / "Externals/TailRotor/blade.ac", {"blade", "blur"});
    /* Livrée Gendarmerie des pales de queue : texture de rechange (jaune zébré
       rouge), préchargée dans le cache de la pale et activée à la demande. */
    m_tailBladeLivery =
        m_tailBlade.acquireTexture(dir / "Externals/TailRotor/tailrotor-gendarmerie.png");

    /* Arceau de protection du rotor de queue : isolé de la structure du fuselage
       (voir tools/livree) pour pouvoir le peindre en jaune en livrée Gendarmerie.
       Le fuselage lui-même (alouette.ac) ne le contient donc plus. */
    m_tailGuard        = loadPart(dir / "tailguard.ac", {});
    m_tailGuardLivery  = m_tailGuard.acquireTexture(dir / "tailguard-gendarmerie.png");
    m_tailGuardOrigine = m_tailGuard.acquireTexture(dir / "tailguard-origine.png");

    /* Feux rouges du toit et de la poutre (tools/modele/feux.py), sur les deux cellules. */
    m_feux = loadPart(dir / "feux.ac", {});
    /* Feux de position avant (tools/modele/feux_avant.py), un fichier par cellule. */
    m_feuxAvant = loadPart(dir / (m_gltf ? "feux-avant-3dexport.ac" : "feux-avant.ac"), {});

    /* Antenne, ouïes et turbine (tools/modele) : la cellule glTF a déjà les siennes. */
    if (!m_gltf) {
        m_turbine       = loadPart(dir / "turbine.glb", {});
        m_tuyereCourbe  = loadPart(dir / "tuyere-courbe.glb", {});
        m_tuyereManchon = loadPart(dir / "tuyere-manchon.glb", {});
        m_tailBladeVerte =
            m_tailBlade.acquireTexture(dir / "Externals/TailRotor/tailrotor-armeedeterre.png");
        m_tailGuardVert = m_tailGuard.acquireTexture(dir / "tailguard-armeedeterre.png");
        m_antenne  = loadPart(dir / "antenne.ac", {});
        m_filLaine = loadPart(dir / "fil-laine.ac", {});
        m_ouies    =loadPart(dir / "ouies.ac", {}, {"vitres"});
    }
}

void LoadedHelicopter::loadPilotSkin(const std::filesystem::path& pilotDir, Model& model) {
    PilotSkin skin;
    skin.model            = &model;
    skin.blanche          = model.acquireTexture(pilotDir / "general_pilot-blanche.png");
    skin.gendarmerie      = model.acquireTexture(pilotDir / "general_pilot-gendarmerie.png");
    skin.armeeDeTerre     = model.acquireTexture(pilotDir / "general_pilot-armeedeterre.png");
    skin.protectionCivile = model.acquireTexture(pilotDir / "general_pilot-protectioncivile.png");
    m_pilotSkins.push_back(skin);
}

void LoadedHelicopter::setLivery(Livery livery) {
    /* Fuselage : texture de rechange selon la livrée (nullptr = texture d'origine). */
    const Texture* fuselageTex = nullptr;
    const char*    feux        = nullptr;
    switch (livery) {
        case Livery::Gendarmerie:
            fuselageTex = m_liveryGendarmerie;
            feux        = m_gltf ? "feux-gendarmerie-3dexport.png" : "feux-gendarmerie.png";
            break;
        case Livery::ArmeeDeTerre:
            fuselageTex = m_liveryArmeeDeTerre;
            feux        = "feux-armeedeterre.png";
            break;
        case Livery::ProtectionCivile:
            fuselageTex = m_liveryProtectionCivile;
            feux        = "feux-protectioncivile.png";
            break;
        case Livery::Blanche:
            fuselageTex = m_liveryBlanche;
            feux        = "feux-blanche.png";
            break;
    }
    m_feux.setLivery(m_feux.acquireTexture(m_dossier / feux));
    if (m_gltf) {
        /* Cellule glTF : ses livrées sont des atlas portés par de petits nœuds
           livree-* du .glb (tools/modele/convertir_3dexport.py), cachés dans le
           mât. Elles ne remplacent que l'atlas extérieur (nœud livree-origine),
           jamais l'intérieur. Blanche ou ancien .glb sans ces nœuds : texture
           d'origine.
           Limite : les trois atlas 4096 restent tous chargés (+258 Mo de mémoire
           vidéo mesurés le 2026-12-13),
           les charger à la demande si elle manque. */
        std::string noeud = "livree-";
        switch (livery) {
            case Livery::Gendarmerie:      noeud += "gendarmerie";      break;
            case Livery::ArmeeDeTerre:     noeud += "armeedeterre";     break;
            case Livery::ProtectionCivile: noeud += "protectioncivile"; break;
            case Livery::Blanche:          noeud += "blanche";          break;
        }
        const Texture* cible = m_fuselage.textureDuNoeud("livree-origine");
        const Texture* tex   = m_fuselage.textureDuNoeud(noeud);
        m_fuselage.setLivery(cible != nullptr ? tex : nullptr, cible);
        /* Tenues de l'équipage (tools/livree/tenues_3dexport.py) ; la tête garde
           la sienne. */
        m_equipageDroit.setLivery(m_fuselage.textureDuNoeud(noeud + "-pilote"));
        m_equipageGauche.setLivery(m_fuselage.textureDuNoeud(noeud + "-copilote"));
    } else {
        m_fuselage.setLivery(fuselageTex);
    }

    /* Tenue du pilote (chemise et casque) : bleu Gendarmerie, olive armée de
       terre, orange Protection civile, uniforme blanc sur la livrée blanche. */
    for (const PilotSkin& skin : m_pilotSkins) {
        const Texture* pilotTex = nullptr;
        switch (livery) {
            case Livery::Gendarmerie:      pilotTex = skin.gendarmerie;      break;
            case Livery::ArmeeDeTerre:     pilotTex = skin.armeeDeTerre;     break;
            case Livery::ProtectionCivile: pilotTex = skin.protectionCivile; break;
            case Livery::Blanche:          pilotTex = skin.blanche;          break;
        }
        skin.model->setLivery(pilotTex);
    }

    /* Queue : pales zébrées et arceau jaune, sauf l'armée de terre du modèle libre,
       toute verte comme en 1985. */
    const bool verte = livery == Livery::ArmeeDeTerre && !m_gltf;
    m_tailBlade.setLivery(verte ? m_tailBladeVerte : m_tailBladeLivery);
    m_tailGuard.setLivery(verte ? m_tailGuardVert : m_tailGuardLivery);
    m_versionArmee = verte;
    /* Rotor principal : pièces communes aux deux modèles. */
    const bool armee = livery == Livery::ArmeeDeTerre;
    m_mainBlade.setLivery(armee ? m_mainBladeArmee : nullptr);
    m_mainBlur.setLivery(armee ? m_mainBlurArmee : nullptr);
    m_mainDisc.setLivery(armee ? m_mainDiscArmee : nullptr);
    m_matitePeinture = livery == Livery::ArmeeDeTerre ? MATITE_ARMEE : MATITE_CIVILE;
}

void LoadedHelicopter::drawModel(Shader& shader, const Model& model, const mat4& transform,
                                 Pass pass, float opacityScale) const {
    shader.setMat4("u_model", transform);
    model.draw(shader, pass, opacityScale);
}

}  /* namespace artouste::render */

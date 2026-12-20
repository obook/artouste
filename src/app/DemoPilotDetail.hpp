/*
 * DemoPilotDetail.hpp
 * Constantes de réglage et petites fonctions de guidage du pilote automatique de
 * démonstration (découpage des phases, cycle des vues, gains du guidage). Regroupés
 * ici en éléments "inline" (C++17) pour alléger DemoPilot.cpp.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "app/demo/DemoNavigation.hpp"
#include "app/demo/DemoRelief.hpp"

#include "physics/constants.hpp"
#include "util/Math.hpp"

#include <cmath>

namespace artouste::app::demo_detail {

/* --- Découpage du début de la démo ------------------------------------------- */
inline constexpr float ROTOR_PRET      = 0.99f; /* régime rotor à atteindre avant de décoller (plein régime) */
inline constexpr float DELAI_DECOLLAGE = 3.0f;  /* s : attente sur le pad après le plein régime rotor avant de décoller */
/* Délestage : pendant la fin de l'attente sur le pad, le collectif monte juste
   sous la sustentation (COLL_DELESTAGE, le rotor porte environ 90 % du poids)
   pour que les pales prennent leur cône et que l'appareil s'allège sur ses
   patins avant l'envol. Durée prise dans DELAI_DECOLLAGE, sans rien décaler ;
   0 = ancienne démo (collectif à zéro jusqu'à l'envol). Collectif mesuré en
   physique assistée, celle de la démo : 0,8 x COLL_HOVER porte 89 % du poids
   au ras du pad, effet de sol compris ; il décolle vers 0,9. */
inline constexpr float DUREE_DELESTAGE = 3.0f;
inline constexpr float COLL_DELESTAGE  = 0.80f * physics::COLL_HOVER;
/* Main du pilote : petites corrections lentes au manche et au palonnier pendant
   la montée verticale et la prise de vitesse, en fraction du débattement. Suite
   de sinus fixe, la démo reste identique d'une fois à l'autre. 0 = cellule figée. */
inline constexpr float MAIN_PILOTE     = 0.03f;
inline constexpr float DUREE_MONTEE    = 9.0f;  /* s : décollage vertical doux avant de partir vers la dune */
inline constexpr float V_TRANSITION       = 12.0f; /* m/s : vitesse acquise, la montée normale reprend */
inline constexpr float AGL_FIN_TRANSITION = 40.0f; /* m : au-delà, la transition est finie quoi qu'il arrive */
inline constexpr float HAUTEUR_STATIONNAIRE = 3.0f; /* m : la montée verticale s'arrête là ; l'appareil
                                                       pique ensuite légèrement et prend de la vitesse en
                                                       montant, comme un vrai décollage */
inline constexpr float COLLECTIF_RATE  = 0.25f; /* 1/s : vitesse de variation du collectif (levier monté en douceur) */
inline constexpr float COLLECTIF_MAX   = 0.72f; /* plafond du collectif : garde la tuyère sous ~480 deg en montée
                                                   (temp = 400 + 150*collectif^2 ; 0,72 -> ~478 deg, zone verte) */
inline constexpr float DELAI_REDEMARRAGE = 5.0f;/* s : attente après l'arrêt des pales avant de relancer la démo */
inline constexpr float T_MAX        = 1200.0f; /* garde-fou : on relance la démo au plus tard à cet instant
                                                  (20 min) ; large marge pour la route courte Dune -> cap Ferret */

/* --- Cycle des vues en croisière (s) ----------------------------------------- */
inline constexpr float DUREE_POURSUITE     = 28.0f;  /* vue de poursuite (chase) */
inline constexpr float DUREE_COCKPIT       = 28.0f;  /* vue cockpit (intérieur) */
inline constexpr float DUREE_ORBITE        = 20.0f;  /* vue orbite (un bon tiers de tour) */
inline constexpr float DUREE_ORBITE_SOLAIRE = 14.0f; /* vue orbite solaire (soleil rasant) ou vue du sol */
inline constexpr float CYCLE_VUES          = DUREE_POURSUITE + DUREE_COCKPIT + DUREE_ORBITE
                                           + DUREE_ORBITE_SOLAIRE;  /* durée d'un cycle complet */

/* --- Réglages du vol --------------------------------------------------------- */
inline constexpr float ALT_PLAFOND = 200.0f;  /* altitude de transit du retour et plafond de l'approche (m) :
                                                 évite de remonter haut depuis le dernier point bas (cap Ferret
                                                 en rase-mottes), pour une approche basse */
/* Vitesse de croisière visée : 170 km/h, la croisière documentée de la SE 313B
 * (voir REFERENCES.md et le tableau de docs/PROCEDURE_VOL.md). La valeur
 * précédente, 180 km/h, se plaçait à 97 % de la VNE : la démo volait alors voyant
 * de survitesse allumé, et depuis l'ajout du décrochage de pale reculante elle
 * aurait aussi traîné ses symptômes tout le long du parcours. */
inline constexpr float V_CROISIERE = 47.0f;   /* m/s, 170 km/h */
inline constexpr float RAYON_POINT = 300.0f;  /* distance à un point de passage en deçà de laquelle on vise le suivant (m) */

/* Plafond de vitesse pendant le retour au pad et l'atterrissage automatique,
 * distinct de V_CROISIERE (qui reste la vitesse de croisière entre points de
 * passage, hors approche). Une approche hélicoptère réelle s'amorce vers 70 kt
 * puis ralentit en continu (70, 65, 60, 50 kt...) jusqu'au posé ; avec le seul
 * V_CROISIERE (47 m/s, 170 km/h) comme plafond, l'appareil gardait une vitesse
 * quasi-croisière jusqu'à 357 m du pad (V_CROISIERE / GAIN_V_DIST) avant
 * d'entamer la décélération -- beaucoup plus tard que les 70 kt réels de
 * "début d'approche", d'où une approche perçue comme trop rapide. */
inline constexpr float V_APPROCHE_MAX = 36.0f;  /* m/s, 130 km/h (~70 kt) : plafond de vitesse en approche */

/* Retour au pad depuis loin : presque la VNE (54,2 m/s). Le plafond descend de
 * V_RETOUR à V_APPROCHE_MAX entre DIST_RETOUR_LOIN et DIST_RETOUR_PRES ; la finale
 * ne change pas. */
inline constexpr float V_RETOUR         = 51.0f;   /* m/s, 184 km/h (94 % de la VNE) */
inline constexpr float DIST_RETOUR_LOIN = 1500.0f; /* m : au-delà, plafond V_RETOUR */
inline constexpr float DIST_RETOUR_PRES = 500.0f;  /* m : en deçà, plafond V_APPROCHE_MAX */

/* --- Gains du guidage proportionnel ------------------------------------------ */
inline constexpr float GAIN_ALT        = 0.020f;  /* collectif par mètre d'erreur d'altitude */
inline constexpr float GAIN_VZ         = 0.04f;   /* amortissement par la vitesse verticale (m/s) */
inline constexpr float COLL_ALT_CLAMP  = 0.30f;   /* borne basse du terme d'altitude sur le collectif :
                                                     limite la vitesse de descente (évite la chute vertigineuse
                                                     sur un grand écart, ex. 1000 m -> 30 m après la dune).
                                                     La montée, elle, n'est pas bornée. */
inline constexpr float GAIN_V_DIST     = 0.11f;   /* vitesse visée (m/s) par mètre de distance à la cible.
                                                     Descendu de 0,14 le 09/08/2026 : la cellule ayant
                                                     retrouvé sa traînée physique (KDRAG_FWD de 2,2 à 1,0),
                                                     elle ne freine plus autant toute seule et arrivait
                                                     au-dessus du pad encore trop haute, à descendre
                                                     presque sur place. Décélérer depuis plus loin
                                                     (327 m au lieu de 257 m sous le plafond de vitesse
                                                     d'approche) laisse le temps d'écouler l'excédent. */

/* Cyclique longitudinal (tangage) et latéral (roulis) : deux gains distincts,
 * car les deux axes n'ont plus la même autorité de couple depuis l'adoucissement
 * du roulis manuel (ROLL_CTRL très inférieur à PITCH_CTRL, voir constants.hpp).
 * Avec un seul gain isotrope, l'autopilote corrigeait le roulis bien plus
 * mollement que le tangage -- gênant en montagne (couloir étroit, col) où la
 * correction latérale doit pouvoir aller vite. Les valeurs latérales sont
 * remises à l'échelle du ratio PITCH_CTRL/ROLL_CTRL pour retrouver le même
 * budget de couple qu'avant ce changement. */
inline constexpr float GAIN_CYCLIQUE_LON = 0.08f;   /* cyclique par (m/s) d'écart de vitesse, tangage */
inline constexpr float CYCLIQUE_MAX_LON  = 0.45f;   /* cyclique maximal, tangage : assiette réaliste */
inline constexpr float GAIN_CYCLIQUE_LAT = 0.18f;   /* cyclique par (m/s) d'écart de vitesse, roulis */
inline constexpr float CYCLIQUE_MAX_LAT  = 1.00f;   /* cyclique maximal, roulis : pleine autorité disponible */
inline constexpr float GAIN_ALT_RETOUR = 0.06f;   /* pente d'approche du retour : hauteur visée (m) par mètre de
                                                     distance au pad. 6 % = même pente que le HAPI (slopePercent
                                                     usuel des balises, voir Hapi.hpp) : reste dans le secteur
                                                     "vert fixe" (OnSlope) plutôt que de survoler la pente réelle. */
inline constexpr float DIST_CAP_MIN    = 30.0f;   /* en deçà, on ne pivote plus le nez (la cible est trop proche) */
inline constexpr float VZ_POSE         = -0.8f;   /* m/s : vitesse de descente visée à la pose (douce mais sans traîner) */
inline constexpr float GAIN_VZ_POSE    = 0.15f;   /* collectif par (m/s) d'écart de vitesse verticale, à la pose */
inline constexpr float VZ_FIN_POSE     = -0.47f;  /* m/s : descente visée près du sol (l'effet de sol la ramène vers -0,2) */
inline constexpr float AGL_ARRONDI     = 1.0f;    /* m : sous cette hauteur, la descente visée passe de VZ_POSE à VZ_FIN_POSE */
inline constexpr float DELAI_PATINS_S  = 6.0f;    /* s : sans les deux patins au sol après ce délai (pad en pente), on rend la main */
inline constexpr float AGL_STATIONNAIRE_M = 2.0f;  /* m : sous cette hauteur, la descente attend l'arrêt horizontal */
inline constexpr float V_STATIONNAIRE_MIN = 0.1f;  /* m/s : sous cette vitesse horizontale, descente normale */
inline constexpr float V_STATIONNAIRE_MAX = 0.5f;  /* m/s : au-dessus, stationnaire */
inline constexpr float DELAI_STABILISATION_S = 10.0f;  /* s : passé ce délai dans la finale, on descend quand même */
inline constexpr float AGL_ARRET_M     = 0.5f;    /* m : sous cette hauteur, plus de vitesse horizontale visée */
inline constexpr float ETALE_ARRET_M   = 2.5f;    /* m : au-dessus de AGL_ARRET_M, la vitesse visée remonte sur cette hauteur */
inline constexpr float BALANCE_AMP     = 0.25f;   /* cyclique latéral du balancement de la pose */
inline constexpr float BALANCE_FOND    = 0.1f;    /* part du balancement gardée au sol */
inline constexpr float BALANCE_FIN_M   = 1.5f;    /* m : sous cette hauteur, le balancement tombe vers BALANCE_FOND */
inline constexpr float BALANCE_AGL_M   = 8.0f;    /* m : le balancement commence sous cette hauteur */

/* --- Vues de la finale ------------------------------------------------------- */
inline constexpr float DIST_APPROCHE_FINALE = 250.0f;  /* au retour, en deçà : vue pilote (cockpit) pour l'approche */
inline constexpr float DIST_CABRAGE         = 40.0f;   /* au retour, en deçà : vue du sol pour le cabrage et la pose */

/* --- Vue du sol -------------------------------------------------------------- */
inline constexpr float DIST_DEPART_SOL = 350.0f;  /* à l'aller, en deçà du pad : on le regarde partir */
inline constexpr float AGL_VUE_SOL     = 300.0f;  /* au-dessus, il serait trop petit vu du sol */

/* --- Détection de la pose ---------------------------------------------------- */
inline constexpr float DIST_POSE = 6.0f;   /* distance horizontale au pad sous laquelle on est "arrivé" (m) :
                                              sous le rayon de la plate-forme (PAD_PLATFORM_RADIUS_M = 8 m,
                                              Hapi.hpp), sans quoi "posé" peut se déclencher jusqu'à 7 m en
                                              dehors du pad -- l'appareil se pose alors à côté, pas dessus. */
inline constexpr float AGL_POSE  = 0.2f;   /* hauteur-sol sous laquelle on considère l'appareil vraiment posé (m) :
                                              on ne coupe la turbine qu'au contact, pour éviter une chute du dernier mètre */

/* Ramène un angle dans l'intervalle [-PI, +PI]. */
/* Collectif pour rejoindre et tenir une hauteur-sol cible, amorti par la vitesse
   verticale pour ne pas osciller. Centré sur le collectif de sustentation. */
inline float collectifPour(float hauteurCible, float hauteurSol, float vitesseVerticale) noexcept {
    /* Terme d'altitude borné par le bas seulement : sans borne, un grand écart en
       descente (par ex. 1000 m -> 30 m après la dune) saturerait le collectif à zéro et
       l'appareil tomberait en chute libre. En bornant ce terme négatif, l'amortissement
       par la vitesse verticale garde la main et la descente se stabilise à une vitesse
       raisonnable. La montée, elle, garde toute son autorité (de toute façon plafonnée
       par COLLECTIF_MAX dans rampeCollectif). */
    float termeAlt = GAIN_ALT * (hauteurCible - hauteurSol);
    if (termeAlt < -COLL_ALT_CLAMP) {
        termeAlt = -COLL_ALT_CLAMP;
    }
    const float corr = termeAlt - GAIN_VZ * vitesseVerticale;
    return saturate(physics::COLL_HOVER + corr);
}

/* Collectif de la finale (atterrissage automatique et retour au pad de la démo) :
   descente à VZ_POSE, puis plus lente sous AGL_ARRONDI. */
inline float collectifPose(float agl, float vitesseVerticale, float vitesseHorizontale) noexcept {
    const float t        = clamp(agl / AGL_ARRONDI, 0.0f, 1.0f);
    float       vzVoulue = VZ_FIN_POSE + (VZ_POSE - VZ_FIN_POSE) * t;
    /* Sous AGL_STATIONNAIRE_M, on attend d'être presque arrêté pour descendre :
       les patins touchent alors sans vitesse horizontale. */
    if (agl < AGL_STATIONNAIRE_M) {
        vzVoulue *= clamp((V_STATIONNAIRE_MAX - vitesseHorizontale)
                              / (V_STATIONNAIRE_MAX - V_STATIONNAIRE_MIN), 0.0f, 1.0f);
    }
    return saturate(physics::COLL_HOVER + GAIN_VZ_POSE * (vzVoulue - vitesseVerticale));
}

/* Facteur sur la vitesse horizontale visée au-dessus du pad : 0 sous AGL_ARRET_M,
   1 à AGL_ARRET_M + ETALE_ARRET_M. L'appareil s'arrête en l'air avant de toucher. */
inline float facteurArretPose(float agl) noexcept {
    return clamp((agl - AGL_ARRET_M) / ETALE_ARRET_M, 0.0f, 1.0f);
}

/* Balancement de la pose : cyclique latéral fait de deux sinusoïdes de périodes
   différentes. Il apparaît sous BALANCE_AGL_M et tombe près du sol : un roulis fort
   au contact ferait glisser l'appareil de côté. */
inline float balancementPose(float temps, float agl) noexcept {
    const float force = clamp(1.0f - agl / BALANCE_AGL_M, 0.0f, 1.0f)
                        * (BALANCE_FOND + (1.0f - BALANCE_FOND) * clamp(agl / BALANCE_FIN_M, 0.0f, 1.0f));
    const float onde  = std::sin(temps * 2.4f) + 0.5f * std::sin(temps * 5.0f + 1.0f);
    return BALANCE_AMP * force * onde;
}

/* --- Approche en descente contrôlée (façon GPWS) ------------------------------ */
inline constexpr float GAIN_VZ_APPROCHE = 0.5f;  /* m/s de descente visée par mètre d'écart d'altitude */
inline constexpr float MARGE_GPWS       = 0.6f;  /* fraction du taux GPWS toléré effectivement visée :
                                                     une marge de sécurité, pas la limite pile.
                                                     Descendue de 0,7 à 0,6 le 09/08/2026 avec le
                                                     nouveau bilan de puissance : la traînée de cellule
                                                     ayant retrouvé sa valeur physique (KDRAG_FWD de 2,2
                                                     à 1,0), l'appareil freine moins tout seul et
                                                     l'approche arrivait à 2,74 m/s de taux de descente,
                                                     au-dessus du seuil de confort de 2,5. */

/* Collectif pour rejoindre hauteurCible en approche, avec un taux de descente
   plafonné sous le seuil de l'alerte GPWS du HUD (physics::gpwsSinkLimitMs, avec
   la marge MARGE_GPWS). Utilisé pour le retour au pad (DemoPilot) et l'atterrissage
   automatique (LandingAutopilot) à la place de collectifPour : celui-ci ne borne
   que le terme d'altitude du collectif, pas le taux de descente réellement obtenu,
   qui peut donc dépasser le seuil GPWS et déclencher l'alerte en approche. Ici, on
   vise directement une vitesse verticale (comme collectifPour au moment de la pose),
   dont la composante de descente est plafonnée à vzMaxDescente quel que soit l'écart
   d'altitude de départ. La montée, elle, n'est pas bornée, comme collectifPour. */
inline float collectifApprocheGpws(float hauteurCible, float hauteurSol,
                                   float vitesseVerticale) noexcept {
    const float vzMaxDescente = MARGE_GPWS * physics::gpwsSinkLimitMs(hauteurSol);
    const float ecart         = hauteurCible - hauteurSol;  /* > 0 : il faut monter */
    const float vzVoulue      = (ecart >= 0.0f) ? ecart * GAIN_VZ_APPROCHE
                                                 : std::max(ecart * GAIN_VZ_APPROCHE, -vzMaxDescente);
    const float corr          = GAIN_VZ_POSE * (vzVoulue - vitesseVerticale);
    return saturate(physics::COLL_HOVER + corr);
}

/* Filet de vitesse horizontale tant que l'appareil est plus haut que la pente
   d'approche (GAIN_ALT_RETOUR) ne l'exige à cette distance : sans lui, le
   ralentissement horizontal (piloté par la distance réelle) et la descente
   (plafonnée par collectifApprocheGpws) convergent à des rythmes indépendants ;
   l'appareil peut s'immobiliser au-dessus du pad avant d'avoir fini de perdre
   l'altitude en trop, et termine par une chute quasi verticale.

   Volontairement modeste (V_MIN_APPROCHE_HAUTE, quelques m/s) et non une remontée
   vers la croisière : une première version relançait la vitesse jusqu'à V_CROISIERE
   tant que trop haut, mais ne laissait alors que la finale (DIST_APPROCHE_FINALE à
   DIST_POSE) pour freiner jusqu'à zéro -- pas assez de distance pour décélérer
   depuis la croisière, d'où un dépassement du pad à grande vitesse. Un simple filet
   d'avance, lui, se dissipe sans jamais compromettre le freinage normal.

   S'estompe entre DIST_APPROCHE_FINALE (plein effet) et DIST_POSE (nul : la vitesse
   visée doit être nulle en finale, quelle que soit l'altitude résiduelle -- si
   l'appareil est encore trop haut à ce stade, mieux vaut une courte descente
   verticale contrôlée qu'un survol rapide du pad). */
inline constexpr float V_MIN_APPROCHE_HAUTE = 8.0f;  /* m/s : un filet d'avance, pas une croisière */

inline float vitesseMinApproche(float dist, float aglSurPad) noexcept {
    if (aglSurPad <= GAIN_ALT_RETOUR * dist || dist <= DIST_POSE) {
        return 0.0f;  /* pas trop haut, ou déjà en finale : le freinage normal suffit */
    }
    if (dist >= DIST_APPROCHE_FINALE) {
        return V_MIN_APPROCHE_HAUTE;
    }
    const float t = (dist - DIST_POSE) / (DIST_APPROCHE_FINALE - DIST_POSE);  /* 0 -> 1 */
    return t * V_MIN_APPROCHE_HAUTE;
}


/* Vrai départ : envol lent jusqu'à 2 m, stationnaire, rotation sur place vers le
   premier point, mise en translation nez bas près du sol, puis montée sur une
   pente une fois la vitesse prise. Si le relief monte trop près devant le pad
   (plan de dégagement), l'ancien départ vertical. false = ancien départ vertical
   partout, au bit près. */
inline constexpr bool  VRAI_DEPART             = true;
inline constexpr float VZ_ENVOL                = 0.5f;   /* m/s : envol lent */
inline constexpr float HAUTEUR_DEPART          = 2.0f;   /* m : garde aux patins en stationnaire */
inline constexpr float DUREE_STATIONNAIRE_DEPART = 3.5f; /* s */
inline constexpr float MAIN_PILOTE_STATIONNAIRE = 0.08f; /* près du sol, 3 % ne se voit pas */
inline constexpr float PALONNIER_ENVOL         = 0.5f;  /* le nez part à l'envol ... */
inline constexpr float DUREE_PALONNIER_ENVOL   = 0.3f;   /* ... avant que le palonnier le rattrape (s) */
inline constexpr float SEUIL_ROTATION          = 0.26f;  /* rad (15 degrés) : en deçà, pas de rotation */
inline constexpr float VITESSE_ROTATION        = 0.44f;  /* rad/s (25 degrés/s) au plus */
inline constexpr float ACCEL_ROTATION          = 0.44f;  /* rad/s2 : entrée et sortie progressives */
inline constexpr float CYCLIQUE_TRANSLATION    = 0.32f;  /* manche avant : nez bas vers 9 degrés */
inline constexpr float DUREE_MISE_EN_TRANSLATION = 2.0f; /* s pour y amener le manche */
inline constexpr float HAUTEUR_TRANSLATION     = 2.5f;   /* m tenus en accélérant */
inline constexpr float V_MONTEE_DEPART         = 9.0f;   /* m/s : on monte une fois le rotor porté par la vitesse */
inline constexpr float CYCLIQUE_MONTEE         = 0.06f;  /* nez bas d'environ 3 degrés en montée */
inline constexpr float VZ_MONTEE_DEPART        = 3.0f;   /* m/s : montée sur une pente */
inline constexpr float DIST_DEGAGEMENT         = 300.0f; /* m sondés devant le pad */
inline constexpr float PENTE_DEGAGEMENT        = 0.05f;  /* plan de dégagement : 2 m + 5 % */
inline constexpr float GAIN_HAUTEUR            = 0.8f;   /* (m/s) visés par mètre d'écart de hauteur */
inline constexpr float GAIN_TRIM_COLLECTIF     = 0.1f;   /* intégrale de l'écart de vitesse verticale */
inline constexpr float TRIM_COLLECTIF_MAX      = 0.15f;

/* Relief devant le pad au-dessus du plan de dégagement (2 m + 5 %) sur
   DIST_DEGAGEMENT, le long de la direction (dirX, dirZ) normée. */
template <typename Relief>
inline bool reliefBloqueDepart(const Relief& relief, const vec3& pad, float dirX, float dirZ) {
    const float solPad = relief(pad.x, pad.z);
    for (float d = 25.0f; d <= DIST_DEGAGEMENT; d += 25.0f) {
        if (relief(pad.x + dirX * d, pad.z + dirZ * d) - solPad > HAUTEUR_DEPART + PENTE_DEGAGEMENT * d) {
            return true;
        }
    }
    return false;
}

/* Virages entre les points : la direction visée tourne au taux d'un virage
   incliné à INCLINAISON_VIRAGE, prend DUREE_MISE_EN_VIRAGE pour s'incliner et se
   redresse sur les ANGLE_SORTIE_VIRAGE derniers radians ; le palonnier suit cette
   direction au lieu de pointer le nez sur le point suivant. Sous
   DIST_VIRAGE_DIRECT, on vise le point directement (approche du pad).
   Le rappel à l'horizontale limite le roulis à environ 12 degrés : en virage de
   croisière, la démo en garde RAPPEL_ROULIS_VIRAGE pour incliner jusqu'à 22 degrés
   environ. */
inline constexpr float INCLINAISON_VIRAGE   = 0.32f;  /* rad (18 degrés visés, environ 23 mesurés) */
inline constexpr float DUREE_MISE_EN_VIRAGE = 4.0f;   /* s : durée de l'entrée dans le virage */
inline constexpr float ANGLE_SORTIE_VIRAGE  = 0.50f;  /* rad (29 degrés) : on se redresse sur cet angle */
inline constexpr float RAPPEL_ROULIS_VIRAGE = 0.40f;  /* part du rappel de roulis gardée en virage de croisière */
inline constexpr float SENS_ROULIS_VIRAGE  = -0.7f;   /* roulis anticipé : un virage à gauche (taux > 0) demande un cyclique négatif ; 0,7 car la boucle de vitesse ajoute le reste */
inline constexpr float GAIN_PALONNIER_VIRAGE = -2.5f; /* palonnier par rad/s de taux de virage visé */
inline constexpr float CYCLIQUE_VIRAGE_MAX  = 0.70f;  /* cyclique latéral maximal en virage de croisière (22 degrés environ) */
inline constexpr float DUREE_RAPPEL_S       = 2.0f;   /* s : durée du passage entre rappel complet et rappel assoupli */
inline constexpr float V_VIRAGE_MIN         = 25.0f;  /* m/s : en dessous, ni roulis anticipé ni rappel assoupli */
inline constexpr float DIST_VIRAGE_DIRECT   = 150.0f; /* m */
inline constexpr float GAIN_INTEGRALE_CAP   = 0.6f;   /* palonnier par radian.seconde d'écart de cap */
inline constexpr float INTEGRALE_CAP_MAX    = 0.8f;   /* rad.s */

static_assert(DUREE_DELESTAGE <= DELAI_DECOLLAGE, "le délestage se prend dans l'attente sur le pad");

/* Main du pilote à l'instant t : deux sinus de périodes premières entre elles par
   axe, pour un mouvement lent et sans cycle visible. */
inline void mainPilote(float t, float& lateral, float& longitudinal, float& palonnier) noexcept {
    constexpr float DEUX_PI = 6.2831853f;
    lateral      = MAIN_PILOTE * (0.6f * std::sin(DEUX_PI * t / 4.3f) + 0.4f * std::sin(DEUX_PI * t / 2.9f + 1.1f));
    longitudinal = MAIN_PILOTE * (0.6f * std::sin(DEUX_PI * t / 5.1f + 0.7f) + 0.4f * std::sin(DEUX_PI * t / 3.3f + 2.0f));
    palonnier    = MAIN_PILOTE * (0.6f * std::sin(DEUX_PI * t / 6.7f + 0.3f) + 0.4f * std::sin(DEUX_PI * t / 3.7f + 1.7f));
}

}  /* namespace artouste::app::demo_detail */

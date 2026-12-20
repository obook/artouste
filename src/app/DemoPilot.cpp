/*
 * DemoPilot.cpp
 * Logique du pilote automatique de démonstration (voir DemoPilot.hpp).
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "app/DemoPilot.hpp"

#include "app/DemoPilotDetail.hpp"
#include "physics/constants.hpp"

#include <cmath>

namespace artouste::app {

using namespace demo_detail;

void DemoPilot::start(const vec3& returnPad, const std::vector<Waypoint>& route) noexcept {
    m_active         = true;
    m_elapsed        = 0.0f;
    m_rotorReadyTime = -1.0f;  /* on attendra le plein régime rotor avant de décoller */
    m_index          = 0;      /* on commence par le premier point de passage */
    m_collective     = 0.0f;   /* levier au repos */
    m_landed         = false;
    m_tempsPose      = 0.0f;
    m_rappelRoulis   = 1.0f;
    m_tempsFinale    = 0.0f;
    m_turbineCut     = false;
    m_stoppedTime    = -1.0f;
    m_returnPad      = returnPad;
    m_route          = route;
    /* Route vide : pas de point à survoler, on passe directement au retour (décollage
       puis pose sur le pad). */
    m_returning      = m_route.empty();
    m_transition     = true;
    m_phase          = PhaseDepart::Choix;
    m_departVertical = false;
    m_envol          = -1.0f;
    m_vitesseCap     = 0.0f;
    m_trimCollectif  = 0.0f;
    m_routeInit      = false;
    m_integraleCap   = 0.0f;
}

float DemoPilot::collectifHauteur(float hauteurVisee, float agl, float vy, float vzMax,
                                  float dt) noexcept {
    const float vzVisee = clamp(GAIN_HAUTEUR * (hauteurVisee - agl), -vzMax, vzMax);
    const float ecart   = vzVisee - vy;
    m_trimCollectif = clamp(m_trimCollectif + GAIN_TRIM_COLLECTIF * ecart * dt, -TRIM_COLLECTIF_MAX,
                            TRIM_COLLECTIF_MAX);
    return physics::COLL_HOVER + m_trimCollectif + GAIN_VZ_DECOLLAGE * ecart;
}

namespace {

/* Cyclique pour suivre une vitesse visée (repère monde), comme le guidage. */
void cycliquePour(const vec3& vitesseVisee, const vec3& velocity, float heading,
                  physics::Controls& c) noexcept {
    const vec3 ecartV{vitesseVisee.x - velocity.x, 0.0f, vitesseVisee.z - velocity.z};
    const vec3 avant{std::cos(heading), 0.0f, -std::sin(heading)};
    const vec3 droite{std::sin(heading), 0.0f, std::cos(heading)};
    c.cyclicLongitudinal = clamp(GAIN_CYCLIQUE_LON * glm::dot(ecartV, avant), -CYCLIQUE_MAX_LON, CYCLIQUE_MAX_LON);
    c.cyclicLateral      = clamp(GAIN_CYCLIQUE_LAT * glm::dot(ecartV, droite), -CYCLIQUE_MAX_LAT, CYCLIQUE_MAX_LAT);
}

/* Palonnier pour tenir un cap (rad), comme palonnierVers. */
float palonnierCap(float capVise, float cap) noexcept {
    return clamp(-GAIN_CAP * wrapPi(capVise - cap), -CAP_MAX, CAP_MAX);
}

} /* namespace */

bool DemoPilot::departSurPlace(float dt, const vec3& position, const vec3& velocity, float heading,
                               float agl, Output& out) noexcept {
    const float dansPhase = m_elapsed - m_debutPhase;
    const auto  passer    = [this](PhaseDepart p) {
        m_phase      = p;
        m_debutPhase = m_elapsed;
    };
    /* Petite vitesse de rappel du mât vers son point d'envol. Le mât, pas
       l'origine : l'appareil tourne autour de lui (PIVOT_AVANT). */
    const vec3 mat = position + vec3{std::cos(heading), 0.0f, -std::sin(heading)} * physics::PIVOT_AVANT;
    const vec3 versPad{(m_pointEnvol.x - mat.x) * 0.3f, 0.0f, (m_pointEnvol.z - mat.z) * 0.3f};

    if (m_phase == PhaseDepart::Envol) {
        out.controls.collective = rampeCollectif(collectifHauteur(HAUTEUR_DEPART, agl, velocity.y, VZ_ENVOL, dt), dt);
        if (m_envol < 0.0f && agl > 0.05f) {
            m_envol = m_elapsed;
        }
        /* Le nez part à l'envol, le palonnier ne le rattrape qu'après un temps. */
        const bool rattrape = m_envol >= 0.0f && m_elapsed - m_envol > DUREE_PALONNIER_ENVOL;
        out.controls.pedals = rattrape ? palonnierCap(m_capDepart, heading)
                                       : (m_envol >= 0.0f ? -PALONNIER_ENVOL : 0.0f);
        if (m_envol >= 0.0f) {
            cycliquePour(versPad, velocity, heading, out.controls);
        }
        if (agl > HAUTEUR_DEPART - 0.2f) {
            passer(PhaseDepart::Stationnaire);
        }
    } else if (m_phase == PhaseDepart::Stationnaire) {
        out.controls.collective = rampeCollectif(collectifHauteur(HAUTEUR_DEPART, agl, velocity.y, VZ_ENVOL, dt), dt);
        cycliquePour(versPad, velocity, heading, out.controls);
        out.controls.pedals = palonnierCap(m_capDepart, heading);
        float lat = 0.0f, lon = 0.0f, pal = 0.0f;
        mainPilote(m_elapsed, lat, lon, pal);
        const float ampli = MAIN_PILOTE_STATIONNAIRE / MAIN_PILOTE;
        out.controls.cyclicLateral      += ampli * lat;
        out.controls.cyclicLongitudinal += ampli * lon;
        out.controls.pedals             += ampli * pal;
        if (dansPhase >= DUREE_STATIONNAIRE_DEPART) {
            const bool tourner = std::fabs(wrapPi(m_capVise - heading)) > SEUIL_ROTATION;
            passer(tourner ? PhaseDepart::Rotation : PhaseDepart::Translation);
            m_capDepart = heading;
        }
    } else if (m_phase == PhaseDepart::Rotation) {
        out.controls.collective = rampeCollectif(collectifHauteur(HAUTEUR_DEPART, agl, velocity.y, VZ_ENVOL, dt), dt);
        cycliquePour(versPad, velocity, heading, out.controls);
        /* Consigne de cap qui tourne à vitesse bornée, entrée et sortie progressives. */
        const float reste  = wrapPi(m_capVise - m_capDepart);
        const float visee  = std::copysign(std::min(VITESSE_ROTATION, std::sqrt(2.0f * ACCEL_ROTATION * std::fabs(reste))), reste);
        m_vitesseCap += clamp(visee - m_vitesseCap, -ACCEL_ROTATION * dt, ACCEL_ROTATION * dt);
        m_capDepart = wrapPi(m_capDepart + m_vitesseCap * dt);
        out.controls.pedals = palonnierCap(m_capDepart, heading);
        if (std::fabs(reste) < 0.01f && std::fabs(wrapPi(m_capVise - heading)) < 0.05f) {
            passer(PhaseDepart::Translation);
        }
    } else {
        return false;
    }
    out.viewMode = 4; /* vue du sol : envol, stationnaire et rotation */
    return true;
}

float DemoPilot::rampeCollectif(float cible, float dt) noexcept {
    cible = clamp(cible, 0.0f, COLLECTIF_MAX);  /* limite la température de tuyère en montée */
    const float pas = COLLECTIF_RATE * dt;      /* variation maximale sur ce pas de temps */
    m_collective += clamp(cible - m_collective, -pas, pas);
    return m_collective;
}

DemoPilot::Output DemoPilot::update(float dt, const vec3& position, const vec3& velocity,
                                    float heading, float groundHeight,
                                    float rotorFraction, float sunElevation,
                                    bool patinsPoses) noexcept {
    Output out;
    if (!m_active) {
        return out;
    }

    m_elapsed += dt;
    const float agl = position.y - groundHeight;  /* hauteur au-dessus du sol (m) */

    /* Phase 1 : posé sur le pad, on attend que le rotor ait atteint son plein régime
       (la turbine monte en régime via le démarrage rapide déclenché par l'application).
       Tirer sur le collectif avant aurait fait décoller l'appareil pales pas encore
       lancées. Vue d'orbite pour montrer les pales qui s'élancent. */
    if (rotorFraction < ROTOR_PRET && m_rotorReadyTime < 0.0f) {
        out.viewMode = 2;
        return out;  /* collectif laissé à 0 : l'appareil reste collé au pad */
    }
    if (m_rotorReadyTime < 0.0f) {
        m_rotorReadyTime = m_elapsed;  /* instant où le rotor a atteint son régime */
    }

    /* Phase 2 : rotor au plein régime, on patiente quelques secondes sur le pad avant
       de décoller (départ posé, comme un vrai pilote qui stabilise avant de monter). */
    const float depuisRegime = m_elapsed - m_rotorReadyTime;
    if (depuisRegime < DELAI_DECOLLAGE) {
        out.viewMode = 2;  /* toujours sur le pad, vue d'orbite */
        if (depuisRegime >= DELAI_DECOLLAGE - DUREE_DELESTAGE) {
            /* Délestage : le rotor prend presque tout le poids, l'appareil reste posé. */
            out.controls.collective = rampeCollectif(COLL_DELESTAGE, dt);
        }
        return out;
    }
    const float tVol = depuisRegime - DELAI_DECOLLAGE;  /* temps écoulé depuis le décollage */

    if (VRAI_DEPART && m_phase == PhaseDepart::Choix) {
        /* Une fois, à l'envol : départ en translation vers le premier point, sauf si
           le relief monte trop près devant (ou route vide : rien vers où partir). */
        m_phase = PhaseDepart::Fini;
        if (!m_route.empty()) {
            const vec3  cible = m_route.front().point;
            const float dx = cible.x - m_returnPad.x, dz = cible.z - m_returnPad.z;
            const float d  = std::sqrt(dx * dx + dz * dz);
            const auto  relief = [&](float x, float z) {
                return m_terrain ? m_terrain(x, z) : groundHeight;
            };
            m_departVertical = d < 1.0f || reliefBloqueDepart(relief, m_returnPad, dx / d, dz / d);
            if (!m_departVertical) {
                m_phase      = PhaseDepart::Envol;
                m_debutPhase = m_elapsed;
                m_capDepart  = heading;
                m_capVise    = bearing(dx, dz);
                m_pointEnvol = position + vec3{std::cos(heading), 0.0f, -std::sin(heading)} * physics::PIVOT_AVANT;
                m_transition = false;
            }
        }
    }
    if (departSurPlace(dt, position, velocity, heading, agl, out)) {
        return out;
    }

    if ((!VRAI_DEPART || m_departVertical) && tVol < DUREE_MONTEE && agl < HAUTEUR_STATIONNAIRE) {
        /* Phase 3 : décollage vertical pour quitter le pad, sans avancer encore. On
           asservit la vitesse de montée à une valeur douce (collectifDecollage) plutôt
           que de tirer le collectif à fond : l'appareil s'élève lentement, en douceur.
           La rampe (rampeCollectif) lisse encore la mise en action du levier. */
        out.viewMode            = 4;  /* sol : on le voit s'élever depuis le bord du pad */
        out.controls.collective = rampeCollectif(collectifDecollage(velocity.y), dt);
        mainPilote(m_elapsed, out.controls.cyclicLateral, out.controls.cyclicLongitudinal,
                   out.controls.pedals);
        return out;
    }

    /* Phase d'arrêt : une fois posé, commandes neutres (l'appareil reste au sol),
       coupure de la turbine, puis attente de l'arrêt complet des pales (par la roue
       libre) et de quelques secondes avant de relancer la démo. Conforme à la
       procédure : collectif à zéro, coupure carburant, le rotor ralentit puis s'arrête. */
    if (m_landed) {
        /* Ni collectif ni turbine coupés tant que les deux patins ne sont pas au sol
           (6 s au plus, pad en pente) : descente très lente. */
        m_tempsPose += dt;
        if (!patinsPoses && m_tempsPose < DELAI_PATINS_S) {
            out.viewMode            = 4;
            out.controls.collective = rampeCollectif(collectifPose(agl, velocity.y, 0.0f), dt);
            out.controls.cyclicLateral = balancementPose(m_elapsed, agl);
            return out;
        }
        out.viewMode = 2;  /* orbite : on voit le rotor ralentir puis s'immobiliser */
        if (!m_turbineCut) {
            out.cutTurbine = true;  /* demande à l'application de couper la turbine (une fois) */
            m_turbineCut   = true;
        }
        if (rotorFraction <= 0.0f) {        /* pales arrêtées */
            if (m_stoppedTime < 0.0f) {
                m_stoppedTime = m_elapsed;  /* instant de l'arrêt complet du rotor */
            }
            if (m_elapsed - m_stoppedTime >= DELAI_REDEMARRAGE) {
                out.finished = true;        /* 5 s écoulées : on relance la démo */
            }
        }
        return out;  /* commandes neutres : collectif 0, l'appareil reste posé */
    }

    /* Phase 3 : vol guidé vers le point courant. Tant qu'il reste des points de passage,
       on vise le point courant à sa hauteur de survol ; une fois assez proche, on vise le
       suivant. Après le dernier point, on vise le pad de départ en descendant pour s'y
       poser. */
    vec3  cible;
    float hauteurCible;
    if (!m_returning) {
        cible        = m_route[m_index].point;
        hauteurCible = m_route[m_index].altitude;  /* hauteur de survol propre à ce point */
    } else {
        cible        = m_returnPad;
        const float dPad = std::sqrt((m_returnPad.x - position.x) * (m_returnPad.x - position.x) +
                                     (m_returnPad.z - position.z) * (m_returnPad.z - position.z));
        /* Descente proportionnelle à la distance au pad. Tout près du pad (pose), c'est
           un asservissement en vitesse verticale qui prend le relais (voir plus bas). */
        hauteurCible = clamp(GAIN_ALT_RETOUR * dPad, 0.0f, ALT_PLAFOND);
    }

    const float dx   = cible.x - position.x;
    const float dz   = cible.z - position.z;
    const float dist = std::sqrt(dx * dx + dz * dz);  /* distance horizontale à la cible (m) */

    /* Une fois assez proche du point courant, on passe au suivant ; après le dernier, on
       entame le retour vers le pad. */
    if (!m_returning && dist < RAYON_POINT) {
        ++m_index;
        if (m_index >= m_route.size()) {
            m_returning = true;
        }
    }

    /* Direction visée : elle rejoint celle de la cible au taux d'un virage incliné
       (voir INCLINAISON_VIRAGE), avec entrée et sortie progressives. */
    const float vSolGuidage = std::sqrt(velocity.x * velocity.x + velocity.z * velocity.z);
    const float routeCible  = bearing(dx, dz);
    if (!m_routeInit) {
        m_routeVisee = vSolGuidage > 3.0f ? bearing(velocity.x, velocity.z) : heading;
        m_tauxVirage = 0.0f;
        m_routeInit  = true;
    }
    if (dist < DIST_VIRAGE_DIRECT) {
        m_routeVisee = routeCible;
        m_tauxVirage = 0.0f;
    } else {
        const float reste    = wrapPi(routeCible - m_routeVisee);
        const float tauxMax  = physics::G * std::tan(INCLINAISON_VIRAGE) / std::max(vSolGuidage, 15.0f);
        const float tauxVise = std::copysign(tauxMax * std::min(1.0f, std::fabs(reste) / ANGLE_SORTIE_VIRAGE), reste);
        const float pas      = tauxMax / DUREE_MISE_EN_VIRAGE * dt;
        m_tauxVirage += clamp(tauxVise - m_tauxVirage, -pas, pas);
        m_routeVisee = wrapPi(m_routeVisee + m_tauxVirage * dt);
    }

    /* Vol coordonné : le nez suit la trajectoire réelle une fois la vitesse prise,
       la direction visée avant. Rien tout près (le cap n'aurait plus de sens et
       l'appareil se mettrait à tourner sur lui-même). */
    if (dist > DIST_CAP_MIN) {
        const float capVise = vSolGuidage > 10.0f ? bearing(velocity.x, velocity.z) : m_routeVisee;
        /* Plus une intégrale de l'écart de cap : en virage établi, le couple de
           réaction et l'amortissement en lacet laissaient le nez 18 degrés en
           retard sur la trajectoire. */
        m_integraleCap = clamp(m_integraleCap + wrapPi(capVise - heading) * dt, -INTEGRALE_CAP_MAX,
                               INTEGRALE_CAP_MAX);
        /* Le palonnier anticipe le taux de virage visé : le nez traîne moins. */
        out.controls.pedals = clamp(palonnierCap(capVise, heading) - GAIN_INTEGRALE_CAP * m_integraleCap
                                        - GAIN_PALONNIER_VIRAGE * m_tauxVirage,
                                    -1.0f, 1.0f);
    } else {
        m_integraleCap = 0.0f;
    }

    /* Asservissement horizontal en vitesse : vitesse visée dirigée vers la cible, dont
       la norme décroît avec la distance (pleine croisière au loin, nulle au but).
       L'écart avec la vitesse réelle est ramené dans le repère de l'appareil pour
       commander le cyclique : composante avant -> tangage, droite -> roulis. En
       annulant le vecteur vitesse au-dessus du pad, l'appareil s'arrête pour se poser
       au lieu de tourner autour. */
    /* Au retour, un filet de vitesse maintient un peu d'avance tant que l'appareil est
       plus haut que la pente ne l'exige à cette distance (voir vitesseMinApproche) :
       sinon il s'immobiliserait au-dessus du pad avant d'avoir fini de descendre. */
    const float vNormeMin    = m_returning ? vitesseMinApproche(dist, agl) : 0.0f;
    /* Plafond de vitesse : croisière entre les points de passage, approche
       (V_APPROCHE_MAX, plus lente) une fois le retour vers le pad entamé. */
    const float versLoin     = clamp((dist - DIST_RETOUR_PRES) / (DIST_RETOUR_LOIN - DIST_RETOUR_PRES), 0.0f, 1.0f);
    const float vPlafond     = m_returning ? V_APPROCHE_MAX + (V_RETOUR - V_APPROCHE_MAX) * versLoin
                                           : V_CROISIERE;
    /* Entre deux points de passage, on garde la croisière : freiner à l'approche
       de chaque point cabrait l'appareil avant de le relancer vers le suivant. Le
       freinage ne vaut que pour le retour au pad. */
    float       vNorme       = m_returning
                                   ? std::max(clamp(GAIN_V_DIST * dist, 0.0f, vPlafond), vNormeMin)
                                   : vPlafond;
    if (m_returning && dist < DIST_POSE) {
        vNorme *= facteurArretPose(agl);  /* arrêt en l'air avant le contact */
    }
    const vec3  versCible    = (dist > 0.001f) ? vec3{std::cos(m_routeVisee), 0.0f, -std::sin(m_routeVisee)}
                                               : vec3{0.0f};
    const vec3  vitesseCible = versCible * vNorme;
    /* Virage de croisière : rappel de roulis assoupli et roulis anticipé d'après le
       taux de virage (virage coordonné : tan(inclinaison) = taux * v / g). */
    const bool  virageCroisiere = dist >= DIST_VIRAGE_DIRECT && vSolGuidage > V_VIRAGE_MIN;
    const float rappelVise      = virageCroisiere ? RAPPEL_ROULIS_VIRAGE : 1.0f;
    m_rappelRoulis += clamp(rappelVise - m_rappelRoulis, -dt / DUREE_RAPPEL_S, dt / DUREE_RAPPEL_S);
    out.rappelRoulis = m_rappelRoulis;
    const vec3  ecartV{vitesseCible.x - velocity.x, 0.0f, vitesseCible.z - velocity.z};
    const vec3  avant{std::cos(heading), 0.0f, -std::sin(heading)};  /* nez, au sol */
    const vec3  droite{std::sin(heading), 0.0f, std::cos(heading)};  /* flanc droit, au sol */
    out.controls.cyclicLongitudinal =
        clamp(GAIN_CYCLIQUE_LON * glm::dot(ecartV, avant), -CYCLIQUE_MAX_LON, CYCLIQUE_MAX_LON);
    out.controls.cyclicLateral =
        clamp(GAIN_CYCLIQUE_LAT * glm::dot(ecartV, droite), -CYCLIQUE_MAX_LAT, CYCLIQUE_MAX_LAT);
    if (virageCroisiere) {
        /* Cyclique qui tient l'inclinaison contre le rappel
           (couple du rappel = LEVEL_GAIN * rappelRoulis * sin(inclinaison)). */
        const float inclinaison = std::atan(m_tauxVirage * vSolGuidage / physics::G);
        const float anticipe    = SENS_ROULIS_VIRAGE * physics::LEVEL_GAIN * m_rappelRoulis
                                  * std::sin(inclinaison) / physics::ROLL_CTRL;
        /* Borné : dans un long virage, la boucle de vitesse seule saturerait le manche. */
        out.controls.cyclicLateral = clamp(out.controls.cyclicLateral + anticipe, -CYCLIQUE_VIRAGE_MAX, CYCLIQUE_VIRAGE_MAX);
    }

    /* Collectif : en croisière (points de passage), on suit la hauteur visée sans
       contrainte de taux de descente (collectifPour). Au retour vers le pad, le taux
       de descente est plafonné sous le seuil de l'alerte GPWS du HUD
       (collectifApprocheGpws) pour ne jamais la déclencher ; tout près du pad, on
       passe à une descente douce à vitesse verticale contrôlée (~0,4 m/s), pour une
       pose très douce et robuste à l'effet de sol (réduction de collectif en finale,
       conforme à la procédure). */
    float collectifCible;
    if (m_returning && dist < DIST_POSE) {
        m_tempsFinale += dt;
        const float vH = std::sqrt(velocity.x * velocity.x + velocity.z * velocity.z);
        collectifCible = collectifPose(agl, velocity.y, (m_tempsFinale < DELAI_STABILISATION_S) ? vH : 0.0f);
        out.controls.cyclicLateral += balancementPose(m_elapsed, agl);
    } else if (m_returning) {
        collectifCible = collectifApprocheGpws(hauteurCible, agl, velocity.y);
    } else if (m_transition) {
        /* Juste après le décollage : montée douce pendant que l'appareil, nez
           légèrement bas, prend de la vitesse, comme un vrai décollage. */
        collectifCible = collectifDecollage(velocity.y);
        const float vH = std::sqrt(velocity.x * velocity.x + velocity.z * velocity.z);
        m_transition   = vH < V_TRANSITION && agl < AGL_FIN_TRANSITION;
        float lat = 0.0f, lon = 0.0f, pal = 0.0f;
        mainPilote(m_elapsed, lat, lon, pal);
        out.controls.cyclicLateral      += lat;
        out.controls.cyclicLongitudinal += lon;
        out.controls.pedals             += pal;
    } else {
        collectifCible = collectifPour(hauteurCible, agl, velocity.y);
    }
    /* Vrai départ, suite : accélérer nez bas près du sol, puis monter sur une pente
       une fois la vitesse prise ; le guidage garde le cap et la trajectoire. */
    const float vSol = std::sqrt(velocity.x * velocity.x + velocity.z * velocity.z);
    if (m_phase == PhaseDepart::Translation || m_phase == PhaseDepart::Montee) {
        /* Tenue de trajectoire sur une vitesse visée proche de la vitesse acquise :
           visée à la croisière, le moindre écart de cap demandait tout le manche
           latéral (10 degrés de roulis au départ). */
        physics::Controls suivi;
        cycliquePour(versCible * (vSol + 2.0f), velocity, heading, suivi);
        out.controls.cyclicLateral = suivi.cyclicLateral;
    }
    if (m_phase == PhaseDepart::Translation) {
        const float mise = std::min(1.0f, (m_elapsed - m_debutPhase) / DUREE_MISE_EN_TRANSLATION);
        out.controls.cyclicLongitudinal = mise * CYCLIQUE_TRANSLATION;
        collectifCible = collectifHauteur(HAUTEUR_TRANSLATION, agl, velocity.y, VZ_ENVOL, dt);
        if (vSol > V_MONTEE_DEPART) {
            m_phase      = PhaseDepart::Montee;
            m_debutPhase = m_elapsed;
        }
    } else if (m_phase == PhaseDepart::Montee) {
        out.controls.cyclicLongitudinal = std::min(out.controls.cyclicLongitudinal, CYCLIQUE_MONTEE);
        collectifCible = saturate(physics::COLL_HOVER + GAIN_VZ_DECOLLAGE * (VZ_MONTEE_DEPART - velocity.y));
        if (agl > AGL_FIN_TRANSITION) {
            m_phase = PhaseDepart::Fini;
        }
    }
    out.controls.collective = rampeCollectif(collectifCible, dt);

    /* Vues : du sol au départ et à la pose, cockpit à l'approche du pad, variété en
       route par bandes de temps. */
    const float dxPad = m_returnPad.x - position.x;
    const float dzPad = m_returnPad.z - position.z;
    const bool  presDuPad = dxPad * dxPad + dzPad * dzPad < DIST_DEPART_SOL * DIST_DEPART_SOL;
    if (m_returning && dist < DIST_CABRAGE) {
        /* Cabrage puis pose, vus du bord du pad ; l'orbite prend la suite pour montrer
           le rotor ralentir. */
        out.viewMode = 4;
    } else if (!m_returning && presDuPad) {
        out.viewMode = 4;  /* il s'éloigne : on le suit du regard et à l'oreille */
    } else if (m_returning && dist < DIST_APPROCHE_FINALE) {
        /* Approche finale : vue pilote (cockpit), le pad et son H arrivent dans la
           verrière comme pour un vrai poser. */
        out.viewMode = 1;
    } else {
        /* En route : on fait défiler les vues. L'orbite, plus courte, laisse la caméra tourner
           lentement autour de l'appareil. La dernière bande va à l'orbite solaire quand le
           soleil est BAS (lumière rasante, plan "golden hour"), sinon à la vue du sol. Soleil
           haut, l'orbite solaire n'apporte rien de plus que l'orbite ; soleil sous l'horizon,
           elle cadrerait un ciel sombre. sunElevation est le sinus de la hauteur du soleil (0
           à l'horizon, ~0,94 au zénith) ; la bande [0,05 ; 0,40] correspond grosso modo à un
           soleil rasant. */
        const float bande = std::fmod(tVol - DUREE_MONTEE, CYCLE_VUES);
        if (bande < DUREE_POURSUITE) {
            out.viewMode = 0;  /* poursuite */
        } else if (bande < DUREE_POURSUITE + DUREE_COCKPIT) {
            out.viewMode = 1;  /* cockpit */
        } else if (bande < DUREE_POURSUITE + DUREE_COCKPIT + DUREE_ORBITE) {
            out.viewMode = 2;  /* orbite */
        } else {
            const bool soleilBas = sunElevation > 0.05f && sunElevation < 0.40f;
            /* Orbite solaire si soleil rasant, sinon passage vu du sol, ou l'orbite
               quand il vole trop haut pour être vu d'en bas. */
            out.viewMode = soleilBas ? 3 : (agl < AGL_VUE_SOL ? 4 : 2);
        }
    }

    /* HUD : il change à chaque cycle de vues et boucle : aucun, puis complet, puis
       quatre coins. (Pendant le démarrage, la montée et l'arrêt, il reste à 0.) */
    out.hudStyle = static_cast<int>((tVol - DUREE_MONTEE) / CYCLE_VUES) % 3;

    /* Détection de la pose : au retour, près du pad et au sol -> on entame la séquence
       d'arrêt (traitée en tête de update au tour suivant). Le garde-fou de durée relance
       directement la démo si le vol s'éternise. */
    if (m_returning && dist < DIST_POSE && agl < AGL_POSE) {
        m_landed = true;
    }
    if (m_elapsed > T_MAX) {
        out.finished = true;
    }

    return out;
}

}  /* namespace artouste::app */

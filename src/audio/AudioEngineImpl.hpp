/*
 * AudioEngineImpl.hpp
 * Détails internes du moteur audio partagés par ses unités de compilation
 * (AudioEngine.cpp et AudioEngineControl.cpp) : la structure pImpl qui rassemble
 * les objets miniaudio, plus quelques utilitaires (bornage, rendu par vue, effet
 * Doppler). Cet en-tête inclut les déclarations de miniaudio, pas son
 * implémentation (générée une seule fois, dans AudioEngine.cpp).
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#pragma once

#include "audio/AudioEngine.hpp"
#include "audio/Pales.hpp"

#include <miniaudio.h>

#include <atomic>
#include <cmath>
#include <list>
#include <memory>
#include <vector>

namespace artouste::audio {

namespace audio_detail {

inline constexpr float START_VOLUME = 0.7f;  /* volume de base du son de démarrage */
inline constexpr float STOP_VOLUME  = 0.7f;  /* volume de base du son d'arrêt */
inline constexpr float RELAIS_S     = 6.0f;  /* s : fondu du son de démarrage à la boucle turbine */
inline constexpr float REGIME_PLEIN_VOLUME = 0.2f;  /* régime turbine où la boucle est déjà à plein volume */
inline constexpr float MUSIC_VOLUME = 0.5f;  /* volume de la musique de la démo (sous les sons moteur) */

inline float clamp01(float v) noexcept {
    return v < 0.0f ? 0.0f : (v > 1.0f ? 1.0f : v);
}

/* Rendu sonore propre à une vue : volumes relatifs de la turbine et des pales
 * (le mixage), et un facteur de timbre (l'égalisation, approchée par la hauteur :
 * < 1 assombrit le son, comme étouffé dans la cabine). */
struct ViewMix {
    float turbineVol;
    float rotorVol;
    float tone;
};

inline ViewMix viewMix(AudioEngine::View view) noexcept {
    switch (view) {
        case AudioEngine::View::Interior:
            return {1.45f, 1.27f, 0.90f};  /* cabine : sons à part, écrits moins forts */
        case AudioEngine::View::Fly:
            return {0.90f, 1.00f, 1.00f};  /* extérieur : souffle des pales présent */
        case AudioEngine::View::Ground:
        case AudioEngine::View::Rear:
            break;
    }
    return {1.00f, 1.00f, 1.00f};  /* poursuite : équilibré et clair */
}

/* Décalage de hauteur dû à l'effet Doppler. closingSpeed > 0 = la caméra se
 * rapproche -> son plus aigu. On borne la vitesse pour éviter les extrêmes. */
inline float dopplerPitch(float closingSpeed) noexcept {
    constexpr float SOUND_SPEED = 340.0f;  /* m/s */
    const float v = closingSpeed < -120.0f ? -120.0f : (closingSpeed > 120.0f ? 120.0f : closingSpeed);
    return SOUND_SPEED / (SOUND_SPEED - v);
}

/* Vue du sol : l'hélico perd environ 4 dB chaque fois que la distance double, à partir
 * de celle d'un spectateur près du pad. En vrai c'est 6, mais l'oreille s'y habitue : au
 * casque, l'appareil semblait s'éteindre dès le décollage. */
inline constexpr float DISTANCE_PLEIN_SON_M = 50.0f;

inline float gainDistance(float distanceM) noexcept {
    return distanceM <= DISTANCE_PLEIN_SON_M
               ? 1.0f
               : std::pow(DISTANCE_PLEIN_SON_M / distanceM, 0.7f);
}

/* L'air mange les aigus : fréquence de coupure (Hz) selon la distance. Calée sur la
 * vidéo d'un départ : à environ 280 m, le sifflement de 9 000 Hz a perdu 20 dB de plus
 * que le reste. L'absorption croît avec le carré de la fréquence, d'où la racine. */
inline float coupureAir(float distanceM) noexcept {
    const float d = distanceM < 1.0f ? 1.0f : distanceM;
    return 5000.0f * std::sqrt(280.0f / d);
}

/* Atténuation des sons ponctuels du mode zombie selon la distance à l'hélico
 * (voir AudioEngine::playExplosion et consorts) : plein volume jusqu'à
 * FULL_VOLUME_DIST_M, silence au-delà de SILENT_DIST_M, transition adoucie
 * entre les deux (plus agréable qu'une chute linéaire). */
inline constexpr float SOUND_FULL_VOLUME_DIST_M = 20.0f;
inline constexpr float SOUND_SILENT_DIST_M       = 250.0f;

inline float distanceAttenuation(const vec3& sourcePos, const vec3& listenerPos) noexcept {
    const float dist = glm::length(sourcePos - listenerPos);
    const float t    = clamp01((dist - SOUND_FULL_VOLUME_DIST_M) /
                             (SOUND_SILENT_DIST_M - SOUND_FULL_VOLUME_DIST_M));
    const float smooth = t * t * (3.0f - 2.0f * t);
    return 1.0f - smooth;
}

/* Instance de lecture ponctuelle en cours, avec le modèle dont elle est issue :
   c'est lui qui sert à compter les occurrences simultanées d'un MÊME son, pour
   les plafonner (voir playPositional). Sans ce plafond, une horde entière
   lançant ses pneus empilait une dizaine d'exemplaires d'un échantillon de sept
   secondes, dont la somme saturait la sortie et noyait tout le reste. */
struct OneShot {
    ma_sound        sound{};
    const ma_sound* source = nullptr;  /* modèle d'origine, jamais déréférencé */
};

/* Pales présentées à miniaudio comme un son sans fin. 'base' doit rester le premier
   membre : miniaudio ne connaît que lui. Le régime vient de la boucle de jeu, la
   lecture se fait sur le fil audio. */
struct SourcePales {
    ma_data_source_base    base{};
    std::unique_ptr<Pales> pales;
    std::atomic<float>     regime{0.0f};
    ma_uint32              cadence = 0;
};

}  /* namespace audio_detail */

/* Purge les instances de lecture ponctuelles arrivées à leur fin (voir
   AudioEngineCombat.cpp) : appelée chaque image depuis AudioEngine::update. */
void reapOneShots(std::list<audio_detail::OneShot>& oneShots);

struct AudioEngine::Impl {
    ma_engine engine{};
    ma_lpf_node filtreAir{};   /* aigus perdus avec la distance, sons extérieurs (vue du sol) */
    float       coupureHz = 0.0f;   /* coupure en place */
    float       gainSol   = 1.0f;   /* volume selon la distance, lissé */
    bool        filtreInit = false;
    ma_sound  engineSound{};   /* boucle turbine, vue extérieure */
    audio_detail::SourcePales pales;        /* battements du rotor, vue extérieure */
    audio_detail::SourcePales palesInside;  /* les mêmes, vue cabine */
    ma_sound  rotorSound{};    /* leur lecture, vue extérieure */
    ma_sound  engineInside{};  /* boucle turbine, vue cabine */
    ma_sound  rotorInside{};   /* lecture des pales, vue cabine */
    ma_sound  sifflement{};    /* sifflement de cabine, pendant l'embrayage */
    ma_sound  transmission{};  /* engrenages et bourdon de cabine, au régime rotor */
    ma_sound  startSound{};    /* son ponctuel de démarrage turbine (non bouclé) */
    ma_sound  stopSound{};     /* son ponctuel d'arrêt turbine (non bouclé) */
    /* Les mêmes vus de la cabine, joués en même temps : la vue choisit lequel on
       entend, et en changer ne décale rien. */
    ma_sound  startInside{};
    ma_sound  stopInside{};
    ma_sound  musicSound{};    /* musique de la démo (bouclée, chargée à la première lecture) */
    bool      engineInit         = false;
    bool      engineLoaded       = false;
    bool      rotorLoaded        = false;
    bool      engineInsideLoaded = false;
    bool      rotorInsideLoaded  = false;
    bool      sifflementLoaded   = false;
    bool      transmissionLoaded = false;
    bool      startLoaded        = false;
    bool      stopLoaded         = false;
    bool      startInsideLoaded  = false;
    bool      stopInsideLoaded   = false;
    bool      musicLoaded        = false;
    bool      paused             = false;  /* boucles suspendues (pause du jeu) */
    float     radioMix           = 0.45f;  /* crossfade radio/hélico : 0 = tout hélico, 1 = tout radio */

    /* Sons ponctuels du mode zombie (tir, touché, mort, jet, impact, nouvelle
       vague), chargés paresseusement à la première lecture depuis
       combatSoundsDir (voir AudioEngine::initCombatSounds), même principe que
       musicSound. combatSoundsDir vide (init jamais appelée) : silencieux.
       Chacun (sauf waveStartSound) sert de MODÈLE, entièrement décodé
       (MA_SOUND_FLAG_DECODE) et jamais joué lui-même : chaque lecture en copie
       une nouvelle instance à la volée (ma_sound_init_copy, peu coûteux car les
       données décodées sont partagées) dans oneShots, pour que plusieurs
       occurrences du même son se superposent au lieu de s'interrompre. */
    std::filesystem::path combatSoundsDir;
    ma_sound  gunfireSound{};
    ma_sound  explosionSound{};
    ma_sound  zombieHitSound{};
    ma_sound  zombieDeathSimpleSound{};
    ma_sound  zombieDeathBonusSound{};
    ma_sound  toxicThrowSound{};
    ma_sound  toxicImpactSound{};
    ma_sound  drinkSound{};
    ma_sound  launchSphereSound{};
    ma_sound  sphereOpenSound{};
    ma_sound  sphereSanteSound{};
    ma_sound  sphereMortSound{};
    /* Ces deux-là sont les exceptions : rejoués depuis le début, jamais copiés
       (voir playWaveStart et playRale). */
    ma_sound  waveStartSound{};
    ma_sound  broodSpawnSound{};
    bool      gunfireLoaded     = false;
    bool      explosionLoaded   = false;
    bool      zombieHitLoaded   = false;
    bool      zombieDeathSimpleLoaded = false;
    bool      zombieDeathBonusLoaded  = false;
    bool      toxicThrowLoaded  = false;
    bool      toxicImpactLoaded = false;
    bool      drinkLoaded       = false;
    bool      launchSphereLoaded  = false;
    bool      sphereOpenLoaded    = false;
    bool      sphereSanteLoaded = false;
    bool      sphereMortLoaded  = false;
    bool      waveStartLoaded   = false;
    bool      broodSpawnLoaded  = false;

    /* Instances de lecture en cours, une par appel à playGunfire/playExplosion/
       etc. std::list : contrairement à un vector, il ne déplace jamais les
       éléments existants (une réallocation invaliderait les ma_sound déjà
       démarrés). Purgées à chaque image (voir reapOneShots, appelé depuis
       update()) dès que ma_sound_at_end() les signale terminées. */
    std::list<audio_detail::OneShot> oneShots;

    /* Message radio : voix de synthèse (Flite) "radioïsée", générée à la volée sans
       fichier. Le tampon PCM doit rester en vie tant que la source l'utilise : ici. */
    std::vector<float> msgData;             /* PCM mono du message en cours */
    ma_audio_buffer    msgBuffer{};         /* source de données sur msgData */
    ma_sound           msgSound{};          /* lecture one-shot du message */
    bool               msgBufferReady = false;
    bool               msgSoundReady  = false;
    float              partBoucle     = 1.0f;  /* fondu son de démarrage (0) -> boucle turbine (1) */
    ma_uint64          finMonteeMs    = 0;     /* dernier instant de la montée : début de ce fondu */
    bool               arret          = false; /* son d'arrêt engagé (voir playStopSound) */
    float              partArret      = 0.0f;  /* fondu du reste (0) vers le son d'arrêt (1) */
    float              msgDuck        = 1.0f;  /* gain hélico abaissé pendant un message (lissé) */
};

}  /* namespace artouste::audio */

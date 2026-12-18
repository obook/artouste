/*
 * AudioEngine.cpp
 * Moteur audio avec miniaudio : cycle de vie (construction, libération),
 * chargement des boucles moteur et rotor (init) et modulation continue de leur
 * volume et de leur hauteur selon l'état de vol (update). La pause, le son de
 * démarrage et la musique sont dans AudioEngineControl.cpp.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

/* Sous Windows, miniaudio tire <windows.h>, dont les macros min/max entrent en conflit
 * avec std::min et std::max utilisés plus bas (même garde que AudioEngineRadio.cpp). */
#if defined(_WIN32)
#    define NOMINMAX
#endif

#include "audio/AudioEngine.hpp"
#include "audio/ClaquementPales.hpp"

/* L'implémentation de miniaudio (volumineuse) n'est générée qu'ici, dans cette
   seule unité de compilation. Les autres fichiers audio n'incluent que les
   déclarations (via AudioEngineImpl.hpp). */
#define MINIAUDIO_IMPLEMENTATION
#include <miniaudio.h>

#include "audio/AudioEngineImpl.hpp"
#include "physics/constants.hpp"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <string>

namespace artouste::audio {

using namespace audio_detail;

namespace {

constexpr float     COUPURE_OUVERTE  = 0.45f;  /* coupure du filtre ouvert, en part de la cadence */
constexpr ma_uint32 ORDRE_FILTRE_AIR = 4;

/* Écart moyen des battements, en secondes, dans chaque boucle de pales. */
constexpr float PERIODE_PALES_DEHORS_S = 0.0565f;  /* rotor-outside.wav */
constexpr float PERIODE_PALES_CABINE_S = 0.0570f;  /* pales-inside.wav */

ma_result lirePales(ma_data_source* source, void* sortie, ma_uint64 n, ma_uint64* lus) {
    auto& s = *static_cast<SourcePales*>(source);
    if (sortie != nullptr) {
        s.pales->lire(static_cast<float*>(sortie), static_cast<std::size_t>(n),
                      s.regime.load(std::memory_order_relaxed));
    }
    if (lus != nullptr) {
        *lus = n;
    }
    return MA_SUCCESS;
}

ma_result placerPales(ma_data_source*, ma_uint64) {
    return MA_SUCCESS;  /* son sans fin : rien à rembobiner */
}

ma_result formatPales(ma_data_source* source, ma_format* format, ma_uint32* canaux,
                      ma_uint32* cadence, ma_channel* disposition, size_t nbDisposition) {
    *format  = ma_format_f32;
    *canaux  = 1;
    *cadence = static_cast<SourcePales*>(source)->cadence;
    ma_channel_map_init_standard(ma_standard_channel_map_default, disposition, nbDisposition, 1);
    return MA_SUCCESS;
}

constexpr ma_data_source_vtable VTABLE_PALES{lirePales, placerPales, formatPales,
                                             nullptr,   nullptr,     nullptr,
                                             0};

/* Décode la boucle du rotor et y repère les battements. */
bool chargerPales(SourcePales& s, const std::filesystem::path& fichier, float periodeS) {
    ma_decoder_config config = ma_decoder_config_init(ma_format_f32, 1, 44100);
    ma_uint64         n      = 0;
    void*             pcm    = nullptr;
    if (ma_decode_file(fichier.string().c_str(), &config, &n, &pcm) != MA_SUCCESS) {
        return false;
    }
    const auto*        debut = static_cast<const float*>(pcm);
    std::vector<float> boucle(debut, debut + n);
    ma_free(pcm, nullptr);
    const float periode = periodeS * 44100.0f;
    if (static_cast<float>(boucle.size()) < 2.0f * periode) {
        return false;
    }
    s.cadence = 44100;
    s.pales   = std::make_unique<Pales>(std::move(boucle), periode);
    ma_data_source_config source = ma_data_source_config_init();
    source.vtable                = &VTABLE_PALES;
    return ma_data_source_init(&source, &s.base) == MA_SUCCESS;
}

}  /* namespace */

AudioEngine::AudioEngine() : m_impl(std::make_unique<Impl>()) {}

AudioEngine::~AudioEngine() {
    if (m_impl->engineLoaded) {
        ma_sound_uninit(&m_impl->engineSound);
    }
    if (m_impl->rotorLoaded) {
        ma_sound_uninit(&m_impl->rotorSound);
        ma_data_source_uninit(&m_impl->pales.base);
    }
    if (m_impl->engineInsideLoaded) {
        ma_sound_uninit(&m_impl->engineInside);
    }
    if (m_impl->rotorInsideLoaded) {
        ma_sound_uninit(&m_impl->rotorInside);
        ma_data_source_uninit(&m_impl->palesInside.base);
    }
    if (m_impl->sifflementLoaded) {
        ma_sound_uninit(&m_impl->sifflement);
    }
    if (m_impl->transmissionLoaded) {
        ma_sound_uninit(&m_impl->transmission);
    }
    if (m_impl->startLoaded) {
        ma_sound_uninit(&m_impl->startSound);
    }
    if (m_impl->stopLoaded) {
        ma_sound_uninit(&m_impl->stopSound);
    }
    if (m_impl->startInsideLoaded) {
        ma_sound_uninit(&m_impl->startInside);
    }
    if (m_impl->stopInsideLoaded) {
        ma_sound_uninit(&m_impl->stopInside);
    }
    if (m_impl->musicLoaded) {
        ma_sound_uninit(&m_impl->musicSound);
    }
    if (m_impl->gunfireLoaded) {
        ma_sound_uninit(&m_impl->gunfireSound);
    }
    if (m_impl->explosionLoaded) {
        ma_sound_uninit(&m_impl->explosionSound);
    }
    if (m_impl->zombieHitLoaded) {
        ma_sound_uninit(&m_impl->zombieHitSound);
    }
    if (m_impl->zombieDeathSimpleLoaded) {
        ma_sound_uninit(&m_impl->zombieDeathSimpleSound);
    }
    if (m_impl->zombieDeathBonusLoaded) {
        ma_sound_uninit(&m_impl->zombieDeathBonusSound);
    }
    if (m_impl->toxicThrowLoaded) {
        ma_sound_uninit(&m_impl->toxicThrowSound);
    }
    if (m_impl->toxicImpactLoaded) {
        ma_sound_uninit(&m_impl->toxicImpactSound);
    }
    if (m_impl->drinkLoaded) {
        ma_sound_uninit(&m_impl->drinkSound);
    }
    if (m_impl->launchSphereLoaded) {
        ma_sound_uninit(&m_impl->launchSphereSound);
    }
    if (m_impl->sphereOpenLoaded) {
        ma_sound_uninit(&m_impl->sphereOpenSound);
    }
    if (m_impl->sphereSanteLoaded) {
        ma_sound_uninit(&m_impl->sphereSanteSound);
    }
    if (m_impl->sphereMortLoaded) {
        ma_sound_uninit(&m_impl->sphereMortSound);
    }
    if (m_impl->waveStartLoaded) {
        ma_sound_uninit(&m_impl->waveStartSound);
    }
    if (m_impl->broodSpawnLoaded) {
        ma_sound_uninit(&m_impl->broodSpawnSound);
    }
    for (audio_detail::OneShot& s : m_impl->oneShots) {
        ma_sound_uninit(&s.sound);
    }
    if (m_impl->msgSoundReady) {
        ma_sound_uninit(&m_impl->msgSound);
    }
    if (m_impl->msgBufferReady) {
        ma_audio_buffer_uninit(&m_impl->msgBuffer);
    }
    if (m_impl->engineInit) {
        if (m_impl->filtreInit) {
            ma_lpf_node_uninit(&m_impl->filtreAir, nullptr);
        }
        ma_engine_uninit(&m_impl->engine);
    }
}

bool AudioEngine::init(const std::filesystem::path& soundsDir) {
    if (ma_engine_init(nullptr, &m_impl->engine) != MA_SUCCESS) {
        std::fprintf(stderr, "[audio] périphérique indisponible, son désactivé.\n");
        return false;
    }
    m_impl->engineInit = true;

    const auto loadLoop = [&](ma_sound& sound, const char* file) -> bool {
        const std::filesystem::path path = soundsDir / file;
        if (!std::filesystem::exists(path)) {
            return false;
        }
        if (ma_sound_init_from_file(&m_impl->engine, path.string().c_str(),
                                    MA_SOUND_FLAG_STREAM, nullptr, nullptr, &sound) != MA_SUCCESS) {
            return false;
        }
        ma_sound_set_looping(&sound, MA_TRUE);
        /* On démarre la boucle silencieuse : turbine coupée au lancement, c'est
         * update() qui montera le volume une fois la turbine en route. Sans cela,
         * un court extrait se ferait entendre entre l'init et la première image. */
        ma_sound_set_volume(&sound, 0.0f);
        ma_sound_start(&sound);
        return true;
    };

    const auto loadPales = [&](ma_sound& sound, SourcePales& source, const char* file,
                               float periodeS) -> bool {
        if (!chargerPales(source, soundsDir / file, periodeS) ||
            ma_sound_init_from_data_source(&m_impl->engine, &source.base, 0, nullptr, &sound) !=
                MA_SUCCESS) {
            return false;
        }
        ma_sound_set_volume(&sound, 0.0f);
        ma_sound_start(&sound);
        return true;
    };

    /* Son ponctuel (non bouclé) : on le charge sans le démarrer ; playStartSound()
     * le déclenchera au démarrage de la turbine. */
    const auto loadOneShot = [&](ma_sound& sound, const char* file) -> bool {
        const std::filesystem::path path = soundsDir / file;
        if (!std::filesystem::exists(path)) {
            return false;
        }
        return ma_sound_init_from_file(&m_impl->engine, path.string().c_str(),
                                       MA_SOUND_FLAG_STREAM, nullptr, nullptr, &sound) == MA_SUCCESS;
    };

    m_impl->engineLoaded       = loadLoop(m_impl->engineSound, "running-outside.wav");
    m_impl->rotorLoaded        = loadPales(m_impl->rotorSound, m_impl->pales,
                                           "rotor-outside.wav", PERIODE_PALES_DEHORS_S);
    m_impl->engineInsideLoaded = loadLoop(m_impl->engineInside, "turbine-inside.wav");
    m_impl->rotorInsideLoaded  = loadPales(m_impl->rotorInside, m_impl->palesInside,
                                           "pales-inside.wav", PERIODE_PALES_CABINE_S);
    m_impl->sifflementLoaded   = loadLoop(m_impl->sifflement, "sifflement-inside.wav");
    m_impl->transmissionLoaded = loadLoop(m_impl->transmission, "transmission-inside.wav");
    m_impl->startLoaded        = loadOneShot(m_impl->startSound, "turbine-start.wav");
    m_impl->stopLoaded         = loadOneShot(m_impl->stopSound, "turbine-stop.wav");
    m_impl->startInsideLoaded  = loadOneShot(m_impl->startInside, "turbine-start-inside.wav");
    m_impl->stopInsideLoaded   = loadOneShot(m_impl->stopInside, "turbine-stop-inside.wav");

    /* Les sons extérieurs passent par le filtre de l'air, ouvert hors vue du sol. */
    const ma_uint32 cadence = ma_engine_get_sample_rate(&m_impl->engine);
    m_impl->coupureHz       = COUPURE_OUVERTE * static_cast<float>(cadence);
    const ma_lpf_node_config filtre =
        ma_lpf_node_config_init(ma_engine_get_channels(&m_impl->engine), cadence,
                                static_cast<double>(m_impl->coupureHz), ORDRE_FILTRE_AIR);
    if (ma_lpf_node_init(ma_engine_get_node_graph(&m_impl->engine), &filtre, nullptr,
                         &m_impl->filtreAir) == MA_SUCCESS) {
        m_impl->filtreInit = true;
        ma_node_attach_output_bus(&m_impl->filtreAir, 0, ma_engine_get_endpoint(&m_impl->engine),
                                  0);
        const auto filtrer = [&](ma_sound& sound, bool loaded) {
            if (loaded) {
                ma_node_attach_output_bus(&sound, 0, &m_impl->filtreAir, 0);
            }
        };
        filtrer(m_impl->engineSound, m_impl->engineLoaded);
        filtrer(m_impl->rotorSound, m_impl->rotorLoaded);
        filtrer(m_impl->startSound, m_impl->startLoaded);
        filtrer(m_impl->stopSound, m_impl->stopLoaded);
    }

    if (!m_impl->engineLoaded && !m_impl->rotorLoaded) {
        std::printf("[audio] aucune boucle sonore trouvée, son désactivé.\n");
        return false;
    }
    std::printf("[audio] son actif.\n");
    return true;
}

void AudioEngine::update(float collective, float airspeed, float turbineFraction,
                         float rotorFraction, View view, float closingSpeed,
                         float distanceM, float chargeRotor) {
    if (!m_impl->engineInit) {
        return;
    }
    reapOneShots(m_impl->oneShots);

    const float   turbine  = clamp01(turbineFraction);  /* régime turbine [0, 1] */
    const float   rotor    = clamp01(rotorFraction);    /* régime rotor   [0, 1] */
    const ViewMix mix      = viewMix(view);
    const float   doppler  = dopplerPitch(closingSpeed);
    const bool    interior = (view == View::Interior);

    /* Crossfade radio/hélico : quand la radio joue, l'hélico est atténué de la part
     * laissée à la radio (gain = 1 - radioMix) ; radio coupée, l'hélico est plein. */
    float helicoGain = m_radio.playing() ? (1.0f - m_impl->radioMix) : 1.0f;

    /* Ducking : pendant un message radio (voix de synthèse), on baisse fortement les
     * sons hélico pour que la transmission reste intelligible, puis on remonte. La
     * cible est lissée d'une image à l'autre pour éviter tout à-coup. Pas en cabine :
     * plus douce, elle laisse passer la voix, et la baisse y sonnait comme un trou. */
    const bool  msgActive  = m_impl->msgSoundReady
                          && ma_sound_is_playing(&m_impl->msgSound) == MA_TRUE;
    const float duckTarget = (msgActive && !interior) ? 0.30f : 1.0f;
    m_impl->msgDuck += (duckTarget - m_impl->msgDuck) * 0.08f;
    helicoGain *= m_impl->msgDuck;

    /* Vue du sol : volume et aigus baissent avec la distance. */
    const bool  auSol     = (view == View::Ground);
    const float cibleGain = auSol ? gainDistance(distanceM) : 1.0f;
    m_impl->gainSol += (cibleGain - m_impl->gainSol) * 0.1f;
    helicoGain *= m_impl->gainSol;
    if (m_impl->filtreInit) {
        const ma_uint32 cadence = ma_engine_get_sample_rate(&m_impl->engine);
        const float     ouverte = COUPURE_OUVERTE * static_cast<float>(cadence);
        const float     coupure = auSol ? std::min(coupureAir(distanceM), ouverte) : ouverte;
        /* Seulement si l'écart s'entend : le fil audio lit ces réglages pendant ce temps. */
        if (std::fabs(coupure - m_impl->coupureHz) > 0.02f * m_impl->coupureHz) {
            const ma_lpf_config reglage =
                ma_lpf_config_init(ma_format_f32, ma_engine_get_channels(&m_impl->engine), cadence,
                                   static_cast<double>(coupure), ORDRE_FILTRE_AIR);
            ma_lpf_node_reinit(&reglage, &m_impl->filtreAir);
            m_impl->coupureHz = coupure;
        }
    }

    /* Aiguille une source (turbine ou rotor) vers sa boucle extérieure ou sa boucle
     * cabine, selon la vue. Sans boucle de cabine, on étouffe la boucle extérieure
     * via le facteur de timbre 'tone'. Le Doppler décale les deux de la même façon. */
    const auto routeSource = [&](ma_sound& outside, bool outLoaded, ma_sound& inside,
                                 bool inLoaded, float volume, float basePitch) {
        const bool useInside = interior && inLoaded;
        if (outLoaded) {
            const float muffle = (interior && !inLoaded) ? mix.tone : 1.0f;
            ma_sound_set_volume(&outside, useInside ? 0.0f : volume);
            ma_sound_set_pitch(&outside, basePitch * muffle * doppler);
        }
        if (inLoaded) {
            ma_sound_set_volume(&inside, useInside ? volume : 0.0f);
            ma_sound_set_pitch(&inside, basePitch * doppler);
        }
    };

    /* Le son de démarrage a son propre sifflement : la boucle se tait tant qu'il
     * mène la montée, puis prend le relais en fondu (RELAIS_S) au ralenti
     * accéléré, où les deux sifflent à la même hauteur. Le fondu est long parce
     * que leurs timbres diffèrent : en une seconde, le changement s'entendait. */
    const bool  demarrage   = m_impl->startLoaded
                           && ma_sound_is_playing(&m_impl->startSound) == MA_TRUE;
    const bool  enMontee    = turbineFraction < 0.995f * physics::RALENTI_ACCELERE;
    const ma_uint64 maintenantMs = ma_engine_get_time_in_milliseconds(&m_impl->engine);
    if (!demarrage || m_impl->arret) {
        m_impl->partBoucle += (1.0f - m_impl->partBoucle) * 0.1f;
        if (demarrage && m_impl->partBoucle > 0.99f) {
            ma_sound_stop(&m_impl->startSound);
            if (m_impl->startInsideLoaded) {
                ma_sound_stop(&m_impl->startInside);
            }
        }
    } else if (enMontee) {
        m_impl->finMonteeMs = maintenantMs;
    } else {
        m_impl->partBoucle =
            clamp01(static_cast<float>(maintenantMs - m_impl->finMonteeMs) / (1000.0f * RELAIS_S));
    }

    /* Les sons ponctuels ont une version cabine qui joue en même temps : on ouvre
     * celle de la vue. Sans elle, on étouffe la version extérieure. */
    const auto routePonctuel = [&](ma_sound& outside, ma_sound& inside, bool inLoaded,
                                   float volume) {
        const bool useInside = interior && inLoaded;
        ma_sound_set_volume(&outside, useInside ? 0.0f : volume);
        ma_sound_set_pitch(&outside, ((interior && !inLoaded) ? mix.tone : 1.0f) * doppler);
        if (inLoaded) {
            ma_sound_set_volume(&inside, useInside ? volume : 0.0f);
            ma_sound_set_pitch(&inside, doppler);
        }
    };

    /* Son d'arrêt : il remplace la boucle, qui ralentie sonnait comme une bande qui
     * s'arrête. */
    m_impl->partArret += ((m_impl->arret ? 1.0f : 0.0f) - m_impl->partArret) * 0.1f;
    const float partArret = m_impl->partArret;
    if (m_impl->stopLoaded) {
        if (!m_impl->arret && partArret < 0.01f) {
            ma_sound_stop(&m_impl->stopSound);
            if (m_impl->stopInsideLoaded) {
                ma_sound_stop(&m_impl->stopInside);
            }
        }
        routePonctuel(m_impl->stopSound, m_impl->stopInside, m_impl->stopInsideLoaded,
                      STOP_VOLUME * mix.turbineVol * helicoGain * std::sqrt(partArret));
    }

    /* Turbine : la boucle est enregistrée au régime nominal (raie à 8 971 Hz, soit
     * 16 fois 33 600 tr/min), sa hauteur est donc le régime lui-même. Le collectif
     * ne joue que sur le volume : le régulateur tient le régime. Plein volume dès
     * les bas régimes : une turbine coupée en plein démarrage ne doit pas
     * s'effacer d'un coup. En cabine, le collectif compte peu : environ 3 dB de bas en
     * haut, comme sur les vidéos prises en vol. */
    const float c          = clamp01(collective);
    const float partCollectif = interior ? 0.20f : 0.55f;
    const float turbineVol = (0.35f + partCollectif * c) * clamp01(turbine / REGIME_PLEIN_VOLUME)
                           * mix.turbineVol * helicoGain
                           * std::sqrt(m_impl->partBoucle * (1.0f - partArret));
    routeSource(m_impl->engineSound, m_impl->engineLoaded, m_impl->engineInside,
                m_impl->engineInsideLoaded, turbineVol, turbineFraction);

    /* Sifflement de cabine : bien présent pendant l'embrayage, il s'éteint au-dessus du
     * ralenti accéléré. La décroissance est relevée sur une vidéo prise à bord. */
    if (m_impl->sifflementLoaded) {
        const float auDela = std::max(0.0f, turbine - physics::RALENTI_ACCELERE);
        ma_sound_set_volume(&m_impl->sifflement,
                            interior ? 0.35f * std::exp(-11.0f * auDela)
                                           * clamp01(turbine / REGIME_PLEIN_VOLUME)
                                           * mix.turbineVol * helicoGain
                                           * std::sqrt(m_impl->partBoucle * (1.0f - partArret))
                                     : 0.0f);
        ma_sound_set_pitch(&m_impl->sifflement, turbineFraction * doppler);
    }

    /* Rotor : ne se fait entendre qu'une fois les pales lancées, un peu plus quand
     * l'appareil avance (translation). Le volume baisse peu avec le régime, sinon la
     * turbine couvre les battements dès 250 tr/min à l'arrêt ; il ne s'efface que
     * dans les derniers tours. La cadence vient de Pales, pas de la hauteur. */
    const float a        = airspeed > 40.0f ? 1.0f : airspeed / 40.0f;
    const float rotorVol = (0.35f + 0.20f * a) * std::pow(rotor, 0.75f) * clamp01(rotor / 0.2f)
                         * mix.rotorVol * helicoGain
                         * gainClaquementPales(chargeRotor); /* plus dur quand le rotor porte */
    routeSource(m_impl->rotorSound, m_impl->rotorLoaded, m_impl->rotorInside,
                m_impl->rotorInsideLoaded, rotorVol, 1.0f);
    m_impl->pales.regime.store(rotorFraction, std::memory_order_relaxed);
    m_impl->palesInside.regime.store(rotorFraction, std::memory_order_relaxed);

    /* Transmission : en cabine seulement. Elle tourne avec le rotor, pas avec la
     * turbine, et chante donc de plus en plus haut pendant l'embrayage. */
    if (m_impl->transmissionLoaded) {
        ma_sound_set_volume(&m_impl->transmission,
                            interior ? 0.35f * clamp01(rotor / 0.4f) * mix.rotorVol * helicoGain
                                     : 0.0f);
        ma_sound_set_pitch(&m_impl->transmission, rotorFraction * doppler);
    }

    /* Son de démarrage : ponctuel, mais il mène toute la montée de la turbine. */
    if (demarrage) {
        routePonctuel(m_impl->startSound, m_impl->startInside, m_impl->startInsideLoaded,
                      START_VOLUME * mix.turbineVol * helicoGain
                          * std::sqrt(1.0f - m_impl->partBoucle));
    }
}

}  /* namespace artouste::audio */

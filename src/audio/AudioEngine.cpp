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

#include "audio/AudioEngine.hpp"

/* L'implémentation de miniaudio (volumineuse) n'est générée qu'ici, dans cette
   seule unité de compilation. Les autres fichiers audio n'incluent que les
   déclarations (via AudioEngineImpl.hpp). */
#define MINIAUDIO_IMPLEMENTATION
#include <miniaudio.h>

#include "audio/AudioEngineImpl.hpp"
#include "physics/constants.hpp"

#include <cmath>
#include <cstdio>
#include <string>

namespace artouste::audio {

using namespace audio_detail;

namespace {

constexpr float PERIODE_PALES_S = 0.0565f;  /* écart moyen des battements de rotor-outside.wav */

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
bool chargerPales(SourcePales& s, const std::filesystem::path& fichier) {
    ma_decoder_config config = ma_decoder_config_init(ma_format_f32, 1, 44100);
    ma_uint64         n      = 0;
    void*             pcm    = nullptr;
    if (ma_decode_file(fichier.string().c_str(), &config, &n, &pcm) != MA_SUCCESS) {
        return false;
    }
    const auto*        debut = static_cast<const float*>(pcm);
    std::vector<float> boucle(debut, debut + n);
    ma_free(pcm, nullptr);
    const float periode = PERIODE_PALES_S * 44100.0f;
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
    }
    if (m_impl->startLoaded) {
        ma_sound_uninit(&m_impl->startSound);
    }
    if (m_impl->stopLoaded) {
        ma_sound_uninit(&m_impl->stopSound);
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
    if (chargerPales(m_impl->pales, soundsDir / "rotor-outside.wav") &&
        ma_sound_init_from_data_source(&m_impl->engine, &m_impl->pales.base, 0, nullptr,
                                       &m_impl->rotorSound) == MA_SUCCESS) {
        ma_sound_set_volume(&m_impl->rotorSound, 0.0f);
        ma_sound_start(&m_impl->rotorSound);
        m_impl->rotorLoaded = true;
    }
    m_impl->engineInsideLoaded = loadLoop(m_impl->engineInside, "running-inside.wav");
    m_impl->rotorInsideLoaded  = loadLoop(m_impl->rotorInside, "rotor-inside.wav");
    m_impl->startLoaded        = loadOneShot(m_impl->startSound, "turbine-start.wav");
    m_impl->stopLoaded         = loadOneShot(m_impl->stopSound, "turbine-stop.wav");

    if (!m_impl->engineLoaded && !m_impl->rotorLoaded) {
        std::printf("[audio] aucune boucle sonore trouvée, son désactivé.\n");
        return false;
    }
    std::printf("[audio] son actif.\n");
    return true;
}

void AudioEngine::update(float collective, float airspeed, float turbineFraction,
                         float rotorFraction, View view, float closingSpeed) {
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
     * cible est lissée d'une image à l'autre pour éviter tout à-coup. */
    const bool  msgActive  = m_impl->msgSoundReady
                          && ma_sound_is_playing(&m_impl->msgSound) == MA_TRUE;
    const float duckTarget = msgActive ? 0.30f : 1.0f;
    m_impl->msgDuck += (duckTarget - m_impl->msgDuck) * 0.08f;
    helicoGain *= m_impl->msgDuck;

    /* Aiguille une source (turbine ou rotor) vers sa boucle extérieure ou sa boucle
     * cabine, selon la vue. En cabine, on préfère la vraie boucle "inside" (déjà
     * étouffée à l'enregistrement) ; à défaut, on étouffe la boucle extérieure via
     * le facteur de timbre 'tone'. Le Doppler décale les deux de la même façon. */
    const auto routeSource = [&](ma_sound& outside, bool outLoaded, ma_sound& inside,
                                 bool inLoaded, float volume, float outPitch, float inPitch) {
        const bool useInside = interior && inLoaded;
        if (outLoaded) {
            const float muffle = (interior && !inLoaded) ? mix.tone : 1.0f;
            ma_sound_set_volume(&outside, useInside ? 0.0f : volume);
            ma_sound_set_pitch(&outside, outPitch * muffle * doppler);
        }
        if (inLoaded) {
            ma_sound_set_volume(&inside, useInside ? volume : 0.0f);
            ma_sound_set_pitch(&inside, inPitch * doppler);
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
        }
    } else if (enMontee) {
        m_impl->finMonteeMs = maintenantMs;
    } else {
        m_impl->partBoucle =
            clamp01(static_cast<float>(maintenantMs - m_impl->finMonteeMs) / (1000.0f * RELAIS_S));
    }

    /* Son d'arrêt : il remplace la boucle, qui ralentie sonnait comme une bande qui
     * s'arrête. Pas de version cabine : là, la boucle reste. */
    m_impl->partArret += ((m_impl->arret ? 1.0f : 0.0f) - m_impl->partArret) * 0.1f;
    const float partArret = interior ? 0.0f : m_impl->partArret;
    if (m_impl->stopLoaded) {
        if (!m_impl->arret && m_impl->partArret < 0.01f) {
            ma_sound_stop(&m_impl->stopSound);
        }
        ma_sound_set_volume(&m_impl->stopSound, STOP_VOLUME * mix.turbineVol * helicoGain
                                                    * std::sqrt(partArret));
        ma_sound_set_pitch(&m_impl->stopSound, doppler);
    }

    /* Turbine : la boucle est enregistrée au régime nominal (raie à 8 971 Hz, soit
     * 16 fois 33 600 tr/min), sa hauteur est donc le régime lui-même. Le collectif
     * ne joue que sur le volume : le régulateur tient le régime. Plein volume dès
     * les bas régimes : une turbine coupée en plein démarrage ne doit pas
     * s'effacer d'un coup. */
    const float c          = clamp01(collective);
    const float turbineVol = (0.35f + 0.55f * c) * clamp01(turbine / REGIME_PLEIN_VOLUME)
                           * mix.turbineVol * helicoGain
                           * std::sqrt(m_impl->partBoucle * (1.0f - partArret));
    routeSource(m_impl->engineSound, m_impl->engineLoaded, m_impl->engineInside,
                m_impl->engineInsideLoaded, turbineVol, turbineFraction, turbineFraction);

    /* Rotor : ne se fait entendre qu'une fois les pales lancées, un peu plus quand
     * l'appareil avance (translation). Le volume baisse peu avec le régime, sinon la
     * turbine couvre les battements dès 250 tr/min à l'arrêt ; il ne s'efface que
     * dans les derniers tours. En cabine, c'est encore la boucle ralentie. */
    const float a        = airspeed > 40.0f ? 1.0f : airspeed / 40.0f;
    const float rotorVol = (0.35f + 0.20f * a) * std::pow(rotor, 0.75f) * clamp01(rotor / 0.2f)
                         * mix.rotorVol * helicoGain;
    routeSource(m_impl->rotorSound, m_impl->rotorLoaded, m_impl->rotorInside,
                m_impl->rotorInsideLoaded, rotorVol, 1.0f, rotorFraction);
    m_impl->pales.regime.store(rotorFraction, std::memory_order_relaxed);

    /* Son de démarrage : ponctuel, mais il dure longtemps et domine pendant la
     * montée en régime. On le module donc aussi selon la vue (volume turbine et
     * étouffement en cabine), faute de quoi changer de vue au démarrage ne
     * s'entend pas. Il n'a pas de version cabine : on étouffe par la hauteur. */
    if (demarrage) {
        const float muffle = interior ? mix.tone : 1.0f;
        ma_sound_set_volume(&m_impl->startSound, START_VOLUME * mix.turbineVol * helicoGain
                                                      * std::sqrt(1.0f - m_impl->partBoucle));
        ma_sound_set_pitch(&m_impl->startSound, muffle * doppler);
    }
}

}  /* namespace artouste::audio */

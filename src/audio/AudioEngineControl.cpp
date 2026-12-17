/*
 * AudioEngineControl.cpp
 * Commandes ponctuelles du moteur audio hors radio : suspension/reprise des
 * boucles (pause), son de démarrage de la turbine, musique de la démo et état
 * "prêt". Le cycle de vie et la modulation continue sont dans AudioEngine.cpp ;
 * la radio internet et les messages radio de synthèse vocale sont dans
 * AudioEngineRadio.cpp.
 *
 * Auteur : O. Booklage
 * Date : juin 2026
 * Licence : GPL v2
 */

#include "audio/AudioEngine.hpp"
#include "audio/AudioEngineImpl.hpp"

namespace artouste::audio {

using namespace audio_detail;

void AudioEngine::setPaused(bool paused) {
    if (!m_impl->engineInit || paused == m_impl->paused) {
        return; /* audio inactif, ou état déjà à jour : rien à faire */
    }
    m_impl->paused = paused;

    /* Suspend ou reprend chaque boucle chargée. ma_sound_stop garde la position,
     * ma_sound_start reprend là où on s'était arrêté. */
    const auto applyTo = [paused](ma_sound& sound, bool loaded) {
        if (!loaded) {
            return;
        }
        if (paused) {
            ma_sound_stop(&sound);
        } else {
            ma_sound_start(&sound);
        }
    };
    applyTo(m_impl->engineSound, m_impl->engineLoaded);
    applyTo(m_impl->rotorSound, m_impl->rotorLoaded);
    applyTo(m_impl->engineInside, m_impl->engineInsideLoaded);
    applyTo(m_impl->rotorInside, m_impl->rotorInsideLoaded);
    applyTo(m_impl->sifflement, m_impl->sifflementLoaded);
    applyTo(m_impl->transmission, m_impl->transmissionLoaded);
    /* Le son de démarrage est ponctuel : on le coupe en pause, sans le reprendre
     * automatiquement (il ne doit pas rejouer tout seul à la reprise). */
    if (paused && m_impl->startLoaded) {
        ma_sound_stop(&m_impl->startSound);
    }
    if (paused && m_impl->startInsideLoaded) {
        ma_sound_stop(&m_impl->startInside);
    }
    /* Le son d'arrêt reprend, lui, où il en était : la turbine aussi était figée. */
    if (m_impl->arret) {
        if (paused || ma_sound_at_end(&m_impl->stopSound) == MA_FALSE) {
            applyTo(m_impl->stopSound, true);
            applyTo(m_impl->stopInside, m_impl->stopInsideLoaded);
        }
    }
    /* L'annonce vocale (message radio) est elle aussi ponctuelle : coupée en pause et
     * non reprise, pour qu'une vieille annonce ne reprenne pas au retour au jeu (ni ne
     * continue pendant le menu de démarrage). */
    if (paused && m_impl->msgSoundReady) {
        ma_sound_stop(&m_impl->msgSound);
    }
    /* La radio suit la pause du jeu (suspend ou reprend le flux). */
    m_radio.setPaused(paused);
}

namespace {

/* Lance un son ponctuel à 'debutS' secondes, ouvert en 'fonduMs' millisecondes. */
void lancerA(ma_sound& sound, float debutS, ma_uint64 fonduMs = 0) {
    ma_uint32 cadence = 0;
    ma_sound_get_data_format(&sound, nullptr, nullptr, &cadence, nullptr, 0);
    ma_sound_seek_to_pcm_frame(&sound,
                               static_cast<ma_uint64>(debutS * static_cast<float>(cadence)));
    ma_sound_set_fade_in_milliseconds(&sound, fonduMs > 0 ? 0.0f : 1.0f, 1.0f, fonduMs);
    ma_sound_set_volume(&sound, 0.0f);  /* update() ouvre celui de la vue */
    ma_sound_start(&sound);
}

}  /* namespace */

void AudioEngine::playStartSound(float debutS) {
    if (!m_impl->engineInit || !m_impl->startLoaded) {
        return;
    }
    /* Un arrêt qui finit de s'éteindre couvrirait le claquement du relais ; pris en
     * route, le démarrage se fond au contraire avec lui. */
    const bool enRoute = debutS > 1.0f;
    m_impl->arret      = false;
    if (!enRoute) {
        m_impl->partArret = 0.0f;
    }
    m_impl->partBoucle      = 0.0f;
    const ma_uint64 fonduMs = enRoute ? 300 : 0;
    lancerA(m_impl->startSound, debutS, fonduMs);
    if (m_impl->startInsideLoaded) {
        lancerA(m_impl->startInside, debutS, fonduMs);
    }
}

void AudioEngine::playStopSound(float debutS) {
    if (!m_impl->engineInit || !m_impl->stopLoaded) {
        /* Sans le fichier, la boucle prend la suite du son de démarrage. */
        if (m_impl->engineInit && m_impl->startLoaded) {
            ma_sound_stop(&m_impl->startSound);
        }
        if (m_impl->engineInit && m_impl->startInsideLoaded) {
            ma_sound_stop(&m_impl->startInside);
        }
        return;
    }
    lancerA(m_impl->stopSound, debutS);
    if (m_impl->stopInsideLoaded) {
        lancerA(m_impl->stopInside, debutS);
    }
    m_impl->arret = true;  /* update() fait le fondu */
}

void AudioEngine::cancelStopSound() {
    m_impl->arret = false;
}

void AudioEngine::playMusic(const std::filesystem::path& file) {
    if (!m_impl->engineInit) {
        return;
    }
    /* Chargement paresseux à la première lecture (en streaming, pour un long titre).
       Fichier absent ou illisible : on reste silencieux, sans erreur. */
    if (!m_impl->musicLoaded) {
        if (!std::filesystem::exists(file)) {
            return;
        }
        if (ma_sound_init_from_file(&m_impl->engine,
                                    file.string().c_str(),
                                    MA_SOUND_FLAG_STREAM,
                                    nullptr,
                                    nullptr,
                                    &m_impl->musicSound) != MA_SUCCESS) {
            return;
        }
        ma_sound_set_looping(&m_impl->musicSound, MA_TRUE);
        m_impl->musicLoaded = true;
    }
    /* (Re)lance la musique depuis le début. */
    ma_sound_seek_to_pcm_frame(&m_impl->musicSound, 0);
    ma_sound_set_volume(&m_impl->musicSound, MUSIC_VOLUME);
    ma_sound_start(&m_impl->musicSound);
}

void AudioEngine::stopMusic() {
    if (m_impl->engineInit && m_impl->musicLoaded) {
        ma_sound_stop(&m_impl->musicSound);
    }
}

bool AudioEngine::ready() const noexcept {
    return m_impl->engineInit && (m_impl->engineLoaded || m_impl->rotorLoaded);
}

} /* namespace artouste::audio */

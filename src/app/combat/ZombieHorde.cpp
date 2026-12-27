/*
 * ZombieHorde.cpp
 * Voir ZombieHorde.hpp.
 *
 * Auteur : O. Booklage
 * Date : juillet 2026
 * Licence : GPL v2
 */

#include "app/combat/ZombieHorde.hpp"

#include "app/combat/ZombieHordeReglages.hpp"

#include <algorithm>
#include <cmath>
#include <iterator>
#include <random>

namespace artouste::app {

void ZombieHorde::spawn(const vec3& position, float yaw, float phase) {
    Zombie z;
    z.position = position;
    z.yaw      = yaw;
    z.phase    = phase;
    /* Les neuf personnages du pack sont tirés, pour la variété des silhouettes.
       Chacun avance à la vitesse de sa propre animation, plancher compris (voir
       vitesseVariante) : le rendu fait variante = kind % VARIANTES_PACK, le
       reste du nombre décorrélant le groupe de phase (voir
       render::SkinnedZombies::bucketIndex). */
    z.kind        = static_cast<unsigned int>(m_rng());
    z.clipSpeedMs = vitesseVariante(z.kind);
    m_zombies.push_back(z);
}

void ZombieHorde::spawnBrood(const vec3& position, float yaw, float phase) {
    spawn(position, yaw, phase);
    Zombie& z = m_zombies.back();
    z.type    = Type::Brood;
    z.scale   = BROOD_SCALE;
    z.health  = BROOD_HEALTH;
}

void ZombieHorde::spawnBroodling(const vec3& position, float yaw, float phase) {
    spawn(position, yaw, phase);
    m_zombies.back().fromBrood = true;
}

std::vector<vec3> ZombieHorde::killBroodlings() noexcept {
    std::vector<vec3> positions;
    for (Zombie& z : m_zombies) {
        if (!z.fromBrood || z.state != State::Alive) {
            continue;
        }
        /* Mise à mort immédiate, sans passer par applyDamage : ils n'encaissent
           pas un coup, ils s'éteignent avec ce qui les a lâchés. L'animation de
           chute reste jouée (Dying), le temps que l'explosion les couvre. */
        z.health     = 0.0f;
        z.state      = State::Dying;
        z.stateTimer = DEATH_ANIM_DURATION_S;
        positions.push_back(z.position);
    }
    return positions;
}

bool ZombieHorde::killNearest(const vec3& depuis, vec3& position) noexcept {
    Zombie* victime  = nullptr;
    float   meilleur = 0.0f;
    for (Zombie& z : m_zombies) {
        if (z.state != State::Alive || z.type == Type::Brood) {
            continue;
        }
        const vec3  ecart = z.position - depuis;
        const float d2    = glm::dot(ecart, ecart);
        if (victime == nullptr || d2 < meilleur) {
            victime  = &z;
            meilleur = d2;
        }
    }
    if (victime == nullptr) {
        return false;
    }
    /* Même mise à mort immédiate que killBroodlings : l'animation de chute est
       jouée, l'explosion de l'appelant la couvre. */
    victime->health     = 0.0f;
    victime->state      = State::Dying;
    victime->stateTimer = DEATH_ANIM_DURATION_S;
    position            = victime->position;
    return true;
}

bool ZombieHorde::broodAlive() const noexcept {
    return std::any_of(m_zombies.begin(), m_zombies.end(), [](const Zombie& z) {
        return z.type == Type::Brood && z.state == State::Alive;
    });
}

vec3 ZombieHorde::broodPosition() const noexcept {
    for (const Zombie& z : m_zombies) {
        if (z.type == Type::Brood && z.state == State::Alive) {
            return z.position;
        }
    }
    return vec3{0.0f};
}

float ZombieHorde::broodHealthPct() const noexcept {
    for (const Zombie& z : m_zombies) {
        if (z.type == Type::Brood && z.state == State::Alive) {
            return saturate(z.health / BROOD_HEALTH);
        }
    }
    return 0.0f;
}

void ZombieHorde::applyDamage(std::size_t index, float amount) noexcept {
    if (index >= m_zombies.size()) {
        return;
    }
    Zombie& z = m_zombies[index];
    if (z.state != State::Alive) {
        return;
    }
    z.hitFlashTimer = HIT_FLASH_DURATION_S;
    z.health -= amount;
    if (z.health <= 0.0f) {
        z.health     = 0.0f;
        z.state      = State::Dying;
        z.stateTimer = DEATH_ANIM_DURATION_S;
    }
}

void ZombieHorde::snapToGround(const std::function<float(float, float)>& terrainHeight) noexcept {
    if (!terrainHeight) {
        return;
    }
    for (Zombie& z : m_zombies) {
        z.position.y = terrainHeight(z.position.x, z.position.z);
    }
}

namespace {
/* Sépare deux zombies debout qui se chevauchent, chacun de la moitié. Vrai s'ils se
   touchaient. */
bool ecarterPaire(ZombieHorde::Zombie& a, ZombieHorde::Zombie& b, std::size_t paire) noexcept {
    if (a.state != ZombieHorde::State::Alive || b.state != ZombieHorde::State::Alive) {
        return false;
    }
    const float voulu = 0.5f * ECART_MARCHEURS_M * (a.scale + b.scale);
    float       dx    = b.position.x - a.position.x;
    float       dz    = b.position.z - a.position.z;
    const float d2    = dx * dx + dz * dz;
    if (d2 >= voulu * voulu) {
        return false;
    }
    const float d     = std::sqrt(d2);
    const float reste = voulu - d;
    if (d < 1.0e-3f) {
        /* Même point : une direction propre à la paire, sinon tous partiraient du même côté. */
        const float angle = 2.4f * static_cast<float>(paire);
        dx                = std::cos(angle);
        dz                = std::sin(angle);
    } else {
        dx /= d;
        dz /= d;
    }
    const bool  aFixe = a.type == ZombieHorde::Type::Brood;
    const bool  bFixe = b.type == ZombieHorde::Type::Brood;
    const float partA = aFixe == bFixe ? 0.5f : (aFixe ? 0.0f : 1.0f);
    a.position.x -= dx * reste * partA;
    a.position.z -= dz * reste * partA;
    b.position.x += dx * reste * (1.0f - partA);
    b.position.z += dz * reste * (1.0f - partA);
    return true;
}
} /* namespace */

void ZombieHorde::ecarter(float dt, float speedFactor) noexcept {
    /* Limite : toutes les paires sont comparées, 45 000 à la capacité de 300. Passer à
       une grille si la horde grossit. */
    std::vector<vec3> depart;
    depart.reserve(m_zombies.size());
    for (const Zombie& z : m_zombies) {
        depart.push_back(z.position);
    }
    /* Écarter une paire en rapproche une autre : un seul passage laisse le centre de la
       foule à 0,55 m, six le tiennent vers 0,85 m. */
    constexpr int PASSAGES = 6;
    bool          touche   = true;
    for (int passage = 0; passage < PASSAGES && touche; ++passage) {
        touche = false;
        for (std::size_t i = 0; i < m_zombies.size(); ++i) {
            for (std::size_t j = i + 1; j < m_zombies.size(); ++j) {
                touche = ecarterPaire(m_zombies[i], m_zombies[j], i + j) || touche;
            }
        }
    }
    /* Plafond au-dessus de la marche : plus bas, la foule qui converge se tasserait. */
    for (std::size_t i = 0; i < m_zombies.size(); ++i) {
        Zombie&     z   = m_zombies[i];
        const vec3  e   = z.position - depart[i];
        const float pas = glm::length(e);
        const float max = (z.clipSpeedMs * z.scale * speedFactor + VITESSE_ECART_MS) * dt;
        if (pas > max) {
            z.position = depart[i] + e * (max / pas);
        }
    }
}

std::vector<ThrowRequest> ZombieHorde::update(float dt, const vec3& playerPos, float playerAgl,
                                              float speedFactor,
                                              const std::function<float(float, float)>& terrainHeight) noexcept {
    m_time += dt;
    std::vector<ThrowRequest> requests;
    std::uniform_real_distribution<float> cooldownDist(THROW_COOLDOWN_MIN_S, THROW_COOLDOWN_MAX_S);

    for (Zombie& z : m_zombies) {
        z.hitFlashTimer = std::max(0.0f, z.hitFlashTimer - dt);

        if (z.state == State::Dying) {
            z.stateTimer -= dt;
            if (z.stateTimer <= 0.0f) {
                z.state = State::Dead;
            }
            continue;  /* un zombie qui tombe ne marche plus et ne lance plus */
        }
        if (z.state != State::Alive) {
            continue;
        }

        /* Marche en ligne droite vers le joueur (plan horizontal), sans
           pathfinding -- suffisant sur un terrain dégagé. */
        const vec3  toPlayer = vec3{playerPos.x - z.position.x, 0.0f, playerPos.z - z.position.z};
        const float dist     = glm::length(toPlayer);
        if (dist > 0.01f) {
            const vec3  dir = toPlayer / dist;
            /* Chaque zombie avance à la vitesse de SA propre animation, mise à
               l'échelle de sa taille : un zombie agrandi de scale allonge sa
               foulée d'autant, donc il couvre scale fois plus de terrain. C'est
               la seule combinaison qui ne fait pas glisser les pieds. Reste le
               facteur de difficulté, qui accélère la marche sans accélérer
               l'animation : le glissement revient donc avec les manches.
               ponytail: cadence d'animation fixe, à piloter par groupe de rendu
               (render::SkinnedZombies) si le glissement en fin de partie gêne. */
            const float speed = z.clipSpeedMs * z.scale * speedFactor;
            const float step  = std::min(speed * dt, dist);
            z.position.x += dir.x * step;
            z.position.z += dir.z * step;
            z.yaw = std::atan2(dir.x, dir.z);
        }

        /* Attaque à distance : à portée, hors cooldown, et le joueur sous le
           plafond d'altitude -- au-dessus, les zombies restent visibles et
           continuent de converger, mais ne peuvent pas viser. */
        z.throwCooldownS = std::max(0.0f, z.throwCooldownS - dt);
        if (dist <= TOXIC_RANGE_MAX_M && playerAgl <= TOXIC_CEILING_M && z.throwCooldownS <= 0.0f) {
            /* Hauteur de bras mise à l'échelle du lanceur : sans cela, un
               largueur de près de six mètres lancerait depuis ses chevilles. */
            requests.push_back(
                ThrowRequest{z.position + vec3{0.0f, THROW_ORIGIN_HEIGHT_M * z.scale, 0.0f},
                             playerPos});
            /* Cooldown désynchronisé, raccourci par le facteur de difficulté
               (vagues tardives : jets plus fréquents, pas seulement plus
               rapides à marcher). */
            z.throwCooldownS = cooldownDist(m_rng) / std::max(speedFactor, 0.01f);
        }
    }

    m_zombies.erase(std::remove_if(m_zombies.begin(), m_zombies.end(),
                                   [](const Zombie& z) { return z.state == State::Dead; }),
                    m_zombies.end());

    ecarter(dt, speedFactor);
    snapToGround(terrainHeight);
    return requests;
}

} /* namespace artouste::app */

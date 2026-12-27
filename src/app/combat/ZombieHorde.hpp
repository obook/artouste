/*
 * ZombieHorde.hpp
 * État CPU de la horde de zombies : une position, une vie et un état par
 * instance, plus l'IA de déplacement vers le joueur (marche en ligne droite,
 * recalée sur le relief) et les jets de pneus toxiques. Traduit cet état
 * en matrices de transformation prêtes pour le rendu instancié skinné (voir
 * render::SkinnedZombies), qui anime la marche et les bras côté GPU.
 *
 * Auteur : O. Booklage
 * Date : juillet 2026
 * Licence : GPL v2
 */

#pragma once

#include "util/Math.hpp"

#include <cstddef>
#include <functional>
#include <random>
#include <vector>

namespace artouste::app {

/* Demande de jet d'un pneu toxique, produite par ZombieHorde::update()
   pour chaque zombie à portée, hors cooldown, avec le joueur sous le plafond
   d'altitude -- CombatMode la transmet à ProjectileSystem::spawn. */
struct ThrowRequest {
    vec3 origin;  /* position de départ du pneu (à hauteur de bras du zombie) */
    vec3 target;  /* position du joueur au moment du jet (pas de guidage ensuite) */
};

class ZombieHorde {
public:
    /* Plafond d'altitude (m, hauteur sol) sous lequel les zombies peuvent
       viser l'appareil : voler au-dessus met hors de portée, quelle que soit
       la distance horizontale. Public : exposé au HUD (indicateur "sous le
       plafond", voir CombatMode::belowCeiling). */
    static constexpr float TOXIC_CEILING_M = 35.0f;

    enum class State { Alive, Dying, Dead };

    /* Nature d'un zombie. Le largueur (Brood) est le boss des manches multiples
       de cinq (voir WaveManager) : même modèle et même IA de marche que les
       autres, mais agrandi, très résistant, plus lent, et surtout il fait
       apparaître des marcheurs autour de lui tant qu'il vit -- c'est le
       gestionnaire de vagues qui pilote ces apparitions, la horde ne fait que
       porter l'état. */
    enum class Type { Walker, Brood };

    /* Vie d'un largueur : la roquette inflige 1000 de dégâts de zone
       (RocketSystem::BLAST_DAMAGE), il faut donc cinq impacts pour l'abattre,
       là où un marcheur (100 PV) tombe du premier. */
    static constexpr float BROOD_HEALTH = 5000.0f;
    /* Facteur d'échelle du modèle et de sa sphère de collision : une silhouette
       qu'on repère de loin (près de six mètres de haut, le modèle étant
       normalisé à 1,80 m), et une cible plus facile à toucher en compensation du
       nombre de roquettes nécessaires. */
    static constexpr float BROOD_SCALE = 3.2f;
    /* Pas de constante de vitesse propre au largueur : elle est déduite de son
       échelle (voir update). Un facteur libre s'était désaccordé de l'animation
       et le largueur patinait sur place, ses jambes couvrant 3,2 fois plus de
       terrain que son déplacement. */

    struct Zombie {
        vec3  position{0.0f};        /* centre au sol (monde) */
        float yaw           = 0.0f;  /* orientation (rad), pour varier les silhouettes */
        float phase         = 0.0f;  /* déphasage de l'oscillation d'attente, par zombie */
        float health        = 100.0f;
        float throwCooldownS = 0.0f;  /* utilisé à partir de l'étape 3 (pneus toxiques) */
        State state         = State::Alive;
        float stateTimer    = 0.0f;   /* durée avant despawn une fois Dying */
        float hitFlashTimer = 0.0f;   /* décompte du flash de coup touché (voir applyDamage) */
        Type  type          = Type::Walker;
        /* Échelle du modèle ET de la sphère de collision (voir RocketSystem) :
           1 pour un marcheur, BROOD_SCALE pour un largueur. Un seul champ pour
           les deux, sans quoi la silhouette et la cible finiraient par diverger. */
        float scale         = 1.0f;
        /* Entier tiré à l'apparition : le rendu skinné en déduit, de façon
           stable, la variante de personnage et le groupe de phase de marche
           (voir render::SkinnedZombies). La horde reste ignorante de leur
           nombre. */
        unsigned int kind = 0;
        /* Vitesse propre de l'animation de sa variante (m/s), recopiée à
           l'apparition depuis VARIANTES_MARCHE. Le déplacement s'y cale, à
           l'échelle près : c'est ce qui empêche les pieds de glisser. */
        float clipSpeedMs = 1.0f;
        /* Marcheur lâché par le largueur, et non venu du bord de l'arène : il ne
           lui survit pas (voir killBroodlings). */
        bool fromBrood = false;
    };

    /* Fait apparaître un zombie à la position donnée. yaw/phase varient
       l'orientation et le déphasage de l'oscillation d'attente entre zombies
       (sans quoi ils seraient tous parfaitement synchronisés). */
    void spawn(const vec3& position, float yaw = 0.0f, float phase = 0.0f);

    /* Fait apparaître un largueur (le boss, voir Type) à la position donnée.
       Un seul à la fois en pratique : le gestionnaire de vagues n'en lance
       qu'un par manche de boss, et les accesseurs ci-dessous renvoient le
       premier trouvé. */
    void spawnBrood(const vec3& position, float yaw = 0.0f, float phase = 0.0f);

    /* Un largueur est-il encore debout (Alive, ni en train de tomber ni
       mort) ? Le gestionnaire de vagues s'en sert pour larguer autour de lui
       et pour retenir la fin de manche ; le HUD, pour afficher sa jauge. */
    [[nodiscard]] bool broodAlive() const noexcept;
    /* Position de ce largueur, ou l'origine s'il n'y en a plus (à lire
       seulement quand broodAlive() est vrai). */
    [[nodiscard]] vec3 broodPosition() const noexcept;
    /* Vie restante de ce largueur (0..1), 0 s'il n'y en a plus. */
    [[nodiscard]] float broodHealthPct() const noexcept;

    /* Fait apparaître un marcheur LÂCHÉ par le largueur, à la position donnée :
       même chose qu'un marcheur ordinaire, mais marqué comme sien (fromBrood). */
    void spawnBroodling(const vec3& position, float yaw = 0.0f, float phase = 0.0f);

    /* Tue d'un coup tous les marcheurs encore debout lâchés par le largueur, et
       renvoie leurs positions -- à l'appelant d'y poser une explosion et un cri
       (voir app::CombatMode). Sert quand le largueur tombe : ce qu'il a lâché ne
       lui survit pas. Les marcheurs venus du bord de l'arène ne sont pas
       touchés. */
    [[nodiscard]] std::vector<vec3> killBroodlings() noexcept;

    /* Tue le marcheur vivant le plus proche de 'depuis' et rend sa position
       (sphère noire du mode zombie : l'hécatombe part de l'appareil et gagne de
       proche en proche). Le largueur en est exempté, il ne tombe que sous les
       roquettes ; ce qu'il a lâché, lui, y passe. Rend false quand il ne reste
       plus de marcheur debout. */
    [[nodiscard]] bool killNearest(const vec3& depuis, vec3& position) noexcept;

    /* Vide la horde (fin de partie, changement de carte...). */
    void clear() noexcept { m_zombies.clear(); }

    /* Inflige des dégâts au zombie d'indice donné (voir zombies(), indexé
       comme le vecteur qu'elle expose) : déclenche le flash de coup touché,
       et sous 0 PV fait passer Alive -> Dying (anim de chute, despawn après
       DEATH_ANIM_DURATION_S). Sans effet si l'indice est hors bornes ou si le
       zombie n'est pas Alive (déjà en train de tomber ou mort). */
    void applyDamage(std::size_t index, float amount) noexcept;

    /* Recale l'altitude de chaque zombie sur le relief, sans avancer l'IA ni
       les cooldowns : utilisé une fois au spawn (CombatMode::start), avant la
       première image de jeu, où aucune position de joueur n'est encore
       pertinente. */
    void snapToGround(const std::function<float(float, float)>& terrainHeight) noexcept;

    /* Avance chaque zombie vivant d'un pas de temps : le fait marcher en
       ligne droite vers playerPos (plan horizontal, vitesse clipSpeedMs *
       scale * speedFactor -- voir WaveManager pour l'escalade de difficulté), recale
       l'altitude sur le relief (terrainHeight), avance l'anim de chute et le
       flash de coup touché, retire les zombies dont l'anim de chute est
       terminée. playerAgl (hauteur du joueur au-dessus du sol, m) détermine
       si les zombies à portée et hors cooldown peuvent lancer un pneu
       toxique (sous TOXIC_CEILING_M) ; renvoie leurs demandes de jet. */
    std::vector<ThrowRequest> update(float dt, const vec3& playerPos, float playerAgl,
                                     float speedFactor,
                                     const std::function<float(float, float)>& terrainHeight) noexcept;

    /* Matrices de transformation courantes (repère monde ; un zombie vivant ou
       en train de tomber = une instance, les morts ne sont plus dessinés),
       prêtes pour render::SkinnedZombies::updateInstances. */
    [[nodiscard]] std::vector<mat4> buildInstanceMatrices() const;

    /* Intensité du flash de coup touché (0 = normal, 1 = vient d'être touché),
       un élément par instance, dans le MÊME ordre/filtrage que
       buildInstanceMatrices (les deux vecteurs s'indexent pareil). */
    [[nodiscard]] std::vector<float> buildHitFlashes() const;

    /* Positions courantes (repère monde) des zombies encore affichés (vivants
       ou en train de tomber, même filtrage que buildInstanceMatrices) : pour
       un repérage annexe (minimap) qui n'a pas besoin de l'orientation. */
    [[nodiscard]] std::vector<vec3> alivePositions() const;

    /* "kind" de chaque zombie encore affiché, MÊME ordre/filtrage que
       buildInstanceMatrices/buildHitFlashes : le rendu skinné y lit la variante
       et le groupe de phase de chaque instance. */
    [[nodiscard]] std::vector<int> buildKinds() const;

    /* De quoi allumer les deux yeux d'un zombie (voir render::combat::ZombieEyes) :
       couleur et taille, sans position -- la horde ignore où le squelette du
       modèle a posé la tête à cette image. C'est le rendu qui place les lueurs,
       sur l'os de tête de la variante (voir render::SkinnedZombies::eyeAnchors).
       Type volontairement neutre (pas de type du module de rendu ici), converti
       à l'image par l'adaptateur de rendu -- même principe que
       RocketSystem::ExplosionView. */
    struct EyeTint {
        vec3  color{0.0f};    /* couleur ET intensité (elle s'éteint à la mort) */
        float radius = 0.0f;  /* rayon de la lueur (m), avant grossissement à distance */
    };

    /* Une teinte par zombie encore affiché, MÊME ordre/filtrage que
       buildInstanceMatrices/buildKinds. Verte pour un marcheur, rouge pour un
       largueur ; couleur nulle quand le regard est éteint (fin de chute), ce
       que le rendu prend pour "pas de lueur". */
    [[nodiscard]] std::vector<EyeTint> buildEyeTints() const;

    [[nodiscard]] std::size_t count() const noexcept { return m_zombies.size(); }
    [[nodiscard]] std::vector<Zombie>&       zombies() noexcept { return m_zombies; }
    [[nodiscard]] const std::vector<Zombie>& zombies() const noexcept { return m_zombies; }

private:
    /* Matrice monde d'un zombie (translation, balancement d'attente ou bascule
       de chute, orientation, échelle) : source unique de buildInstanceMatrices
       et de buildEyes, pour que les lueurs ne puissent pas se décaler du corps. */
    [[nodiscard]] mat4 instanceMatrix(const Zombie& z) const;

    /* Écarte les zombies debout qui se chevauchent (plan horizontal). Le largueur
       ne cède pas : les marcheurs le contournent. */
    void ecarter(float dt, float speedFactor) noexcept;

    std::vector<Zombie> m_zombies;
    float                m_time = 0.0f;  /* horloge locale de la horde (oscillation d'attente) */
    /* Cooldowns de jet désynchronisés entre zombies (voir update) : RNG dédié
       plutôt qu'un tirage global, pour rester déterministe par horde. */
    std::mt19937         m_rng{std::random_device{}()};
};

}  /* namespace artouste::app */

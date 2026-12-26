#version 410 core

/*
 * sea.frag
 * Plan de mer : couleur unie de l'océan qui se fond dans la brume de l'horizon,
 * exactement comme le terrain, pour que la mer et les terres lointaines
 * disparaissent ensemble dans la même teinte de ciel.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec3 v_worldPos;

out vec4 frag_color;

uniform vec3  u_seaColor;
uniform vec3  u_lightDir;   /* direction VERS la lumière (même éclairage que le terrain) */
uniform vec3  u_camPos;     /* position de la caméra (pour la distance de brume) */
uniform vec3  u_spotPos;    /* projecteur d'appareil : origine, repère de rendu */
uniform vec3  u_spotDir;    /* sens du faisceau, normalisé */
uniform float u_spotOn;     /* 0 éteint, jusqu'à 1 la nuit */
uniform vec3  u_fogColor;   /* teinte de l'horizon vers laquelle on fond */
uniform float u_fogStart;   /* distance où la brume commence (m) */
uniform float u_fogEnd;     /* distance où tout est noyé dans la brume (m) */
uniform float u_time;       /* secondes écoulées : le clapot dérive */
uniform float u_houle;      /* 1 en mer, 0 sur un lac de barrage */
uniform float u_isDay;      /* 1 en plein jour, 0 soleil couché (ApplicationRender.cpp) */
const float NUIT = 0.18;    /* part de l'éclairage qui reste la nuit (lune) */
uniform vec2  u_originXZ;   /* origine de rendu : reconstitue le monde absolu */

#include "eau.glsl"

/* Éclairement du projecteur d'appareil en un point : cône net au centre, doux
   sur le bord (demi-angles 8 et 18 degrés), en 1/d2 comme un vrai projecteur (type Nightsun : étroit, très puissant). Même
   code dans zombie_skinned.frag (pas d'include GLSL). */
float projecteur(vec3 p, vec3 n) {
    vec3  v = p - u_spotPos;
    float d = max(length(v), 0.01);
    float c = dot(v / d, u_spotDir);
    /* Lambert adouci : à plat sur un sol lointain le faisceau rase la surface,
       et sans plancher il s'éteindrait bien avant la portée voulue. */
    float lam = mix(0.35, 1.0, max(dot(n, -v / d), 0.0));
    float e = smoothstep(0.951, 0.990, c) * (1.0 - smoothstep(600.0, 1400.0, d))
            * 2.0 * 6400.0 / max(d * d, 400.0) * lam * u_spotOn; /* 1/d2, 2 fois la référence à 80 m */
    /* Épaule douce : le centre plafonne à la clarté du plein jour au lieu de
       cramer, et le lointain, peu éclairé, garde son rang. */
    return 1.0 - exp(-2.5 * e);
}

void main() {
    /* Même éclairage demi-Lambert que le terrain, pour une surface plate (normale
       vers le haut) : sinon la mer de l'orthophoto, éclairée, paraît plus claire que
       ce plan, et un raccord de luminosité apparaît au bord du terrain. */
    float diffuse = dot(vec3(0.0, 1.0, 0.0), normalize(u_lightDir)) * 0.5 + 0.5;
    float light   = (0.55 + 0.55 * diffuse) * mix(NUIT, 1.0, u_isDay);
    vec3  clarte  = min(light, 1.3)
                  + vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, vec3(0.0, 1.0, 0.0));

    float dist = length(u_camPos - v_worldPos);
    /* Même fonction que dans terrain.frag : les deux surfaces d'eau se raccordent.
       Vagues en monde absolu : v_worldPos est recalé sur la caméra à chaque
       image, elles suivraient l'appareil. Hors de la carte, toujours le large. */
    Eau  e     = surfaceEau(v_worldPos.xz + u_originXZ, dFdx(v_worldPos.xz), dFdy(v_worldPos.xz),
                            normalize(u_camPos - v_worldPos), normalize(u_lightDir), dist,
                            u_time, u_houle, 0.0);
    vec3 color = mix(u_seaColor * clarte * e.ton, u_fogColor, e.ciel) + COULEUR_SOLEIL * e.soleil;
    color      = mix(color, COULEUR_ECUME * clarte, e.ecume);
    float fog  = smoothstep(u_fogStart, u_fogEnd, dist);
    color      = mix(color, u_fogColor, fog);
    frag_color = vec4(color, 1.0);
}

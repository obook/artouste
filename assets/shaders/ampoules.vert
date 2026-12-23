#version 410 core

/*
 * ampoules.vert
 * Ampoules à éclats de la tour Eiffel : un carré face à la caméra par ampoule.
 * Chacune flashe une fois par seconde, à un instant retiré au sort à chaque
 * tour, et s'éteint aussitôt.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

layout(location = 0) in vec3 a_pos;    /* ampoule, repère du modèle */
layout(location = 1) in vec3 a_tirage; /* x : tirage propre à l'ampoule, 0 à 1 */
layout(location = 3) in vec2 a_coin;   /* coin du carré, -1 à 1 */

uniform mat4  u_model;
uniform mat4  u_view;
uniform mat4  u_proj;
uniform float u_hauteurEcran; /* pixels */
uniform float u_temps;        /* secondes réelles, repliées sur un nombre entier */

out vec2  v_coin;
out float v_demiPx;  /* demi-côté à l'écran, en pixels */
out float v_eclat;
out float v_dist;

const float DEMI_COTE_M  = 8.0;  /* halo et branches compris */
const float DEMI_COTE_PX = 5.0;  /* plancher à l'écran */
const float DUREE_S      = 0.14;

float hasard(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(0.1031, 0.1030, 0.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}

void main() {
    float tour   = u_temps + a_tirage.x;
    float depart = hasard(vec2(floor(tour), a_tirage.x * 1000.0)) * (1.0 - DUREE_S);
    float age    = (fract(tour) - depart) / DUREE_S;
    v_eclat = (age >= 0.0 && age < 1.0) ? (1.0 - age) * (1.0 - age) : 0.0;
    v_coin  = a_coin;

    vec4  vue  = u_view * u_model * vec4(a_pos, 1.0);
    v_dist     = length(vue.xyz);
    float pxParM = u_hauteurEcran * u_proj[1][1] * 0.5 / max(-vue.z, 1.0);
    v_demiPx   = max(DEMI_COTE_M * pxParM, DEMI_COTE_PX);

    if (v_eclat <= 0.0) {
        gl_Position = vec4(2.0, 2.0, 2.0, 1.0); /* éteinte : hors de l'écran */
        return;
    }
    /* Avancé vers la caméra, sinon la poutrelle qui porte l'ampoule la coupe. */
    vue.xyz *= 1.0 - min(max(2.0, 0.005 * v_dist) / v_dist, 0.5);
    float demi = v_demiPx * max(-vue.z, 1.0) / (u_hauteurEcran * u_proj[1][1] * 0.5);
    vue.xy += a_coin * demi;
    gl_Position = u_proj * vue;
}

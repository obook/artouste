/*
 * ombre_relief.glsl
 * Ombre des montagnes, inclus par terrain.frag et vegetation.vert. Les textures
 * donnent l'altitude sous laquelle un point est à l'ombre (voir OmbreRelief.hpp).
 *
 * Auteur : O. Booklage
 * Date : janvier 2027
 * Licence : GPL v2
 */

uniform sampler2D u_ombreReliefAvant;
uniform sampler2D u_ombreReliefApres;
uniform vec2      u_ombreReliefCoin;      /* coin de la grille, repère de rendu */
uniform vec2      u_ombreReliefTaille;    /* m */
uniform float     u_ombreReliefFondu;     /* 0 : texture d'avant, 1 : d'après */
uniform float     u_ombreReliefForce;     /* 0 : pas d'ombre */
uniform float     u_ombreReliefPenombre;  /* demi-largeur, en m d'altitude par m de distance */
/* Écart toléré entre la grille d'ombre et le relief dessiné, plus fin (m). */
const float OMBRE_RELIEF_MIN_M = 2.5;

/* Part d'ombre en un point : 0 au soleil, 1 à l'ombre. */
float ombreRelief(vec3 p) {
    if (u_ombreReliefForce <= 0.0) {
        return 0.0;
    }
    vec2  uv   = (p.xz - u_ombreReliefCoin) / u_ombreReliefTaille;
    vec2  o    = mix(textureLod(u_ombreReliefAvant, uv, 0.0).rg,
                     textureLod(u_ombreReliefApres, uv, 0.0).rg, u_ombreReliefFondu);
    float demi = max(OMBRE_RELIEF_MIN_M, o.y * u_ombreReliefPenombre);
    return smoothstep(0.0, 2.0 * demi, o.x - p.y) * u_ombreReliefForce;
}

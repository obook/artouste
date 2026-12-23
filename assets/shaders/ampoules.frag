#version 410 core

/*
 * ampoules.frag
 * Flash d'une ampoule de la tour Eiffel : coeur blanc, halo bleuté et étoile à
 * quatre branches, en additif.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec2  v_coin;
in float v_demiPx;
in float v_eclat;
in float v_dist;

out vec4 frag_color;

uniform float u_intensite;
uniform float u_fogStart;
uniform float u_fogEnd;

/* Branche horizontale, effilée vers la pointe et jamais sous le pixel. */
float branche(vec2 p) {
    float bout   = max(1.0 - abs(p.x), 0.0);
    float largeur = max(0.07 * bout, 0.8 / v_demiPx);
    return bout * bout * (1.0 - smoothstep(0.0, largeur, abs(p.y)));
}

void main() {
    float d     = length(v_coin);
    float coeur = 1.0 - smoothstep(0.08, 0.26, d);
    float halo  = pow(max(1.0 - d, 0.0), 3.0);
    float etoile = max(branche(v_coin), branche(v_coin.yx));

    vec3 color = vec3(1.0) * coeur + vec3(0.55, 0.70, 1.0) * 0.6 * halo
               + vec3(0.80, 0.88, 1.0) * 0.8 * etoile;
    float brume = 1.0 - smoothstep(u_fogStart, u_fogEnd, v_dist);
    frag_color  = vec4(color, v_eclat * u_intensite * brume);
}

#version 410 core

/*
 * lueur.frag
 * Vitre allumée du projecteur (u_net = 1 : disque plein, coeur plus clair) ou halo
 * d'éblouissement (u_net = 0 : dégradé qui s'éteint avant le bord, sans contour).
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec2 v_p;

out vec4 frag_color;

uniform vec3  u_couleur;
uniform float u_force;
uniform float u_net;

void main() {
    float d     = length(v_p);
    float vitre = smoothstep(1.0, 0.93, d);
    float reste = max(0.0, 1.0 - d);
    float halo  = 0.55 * reste * reste * reste + 0.45 * exp(-22.0 * d * d);
    halo       *= smoothstep(1.0, 0.8, d);
    /* Coeur blanc pour la vitre seule : sur un halo, il délaverait les feux de couleur. */
    vec3  c     = mix(u_couleur, vec3(1.0), u_net * exp(-6.0 * d * d));
    frag_color  = vec4(c, u_force * mix(halo, vitre, u_net));
}

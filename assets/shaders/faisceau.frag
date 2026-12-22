#version 410 core

/*
 * faisceau.frag
 * Brume lumineuse du projecteur. L'opacité est maximale quand la paroi fait
 * face au regard et tombe à zéro sur la silhouette : pas de contour dur. Elle
 * décroît le long de l'axe, plus vite que la lumière du sol, pour que le bout
 * se perde dans la nuit. Mélange additif posé par l'appelant.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec3  v_normal;
in vec3  v_worldPos;
in float v_t;

out vec4 frag_color;

uniform vec3  u_camPos;
uniform float u_proche;      /* surcroît d'éclat à la lampe, où le faisceau est concentré */
uniform vec3  u_couleur;     /* teinte de la lampe */
uniform float u_intensite;   /* 0 éteint, 1 la nuit (plus pour le phare) */

void main() {
    vec3  viewDir = normalize(u_camPos - v_worldPos);
    float face    = abs(dot(normalize(v_normal), viewDir));
    float centre  = pow(face, 2.0);
    float axe     = (1.0 - v_t) * (1.0 - v_t) * (1.0 + u_proche * exp(-30.0 * v_t));
    float a       = 0.10 * centre * axe * u_intensite;
    frag_color    = vec4(u_couleur, a);
}

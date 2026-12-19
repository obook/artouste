#version 410 core

/*
 * faisceau.vert
 * Cône lumineux du projecteur de l'appareil : transmet la position le long de
 * l'axe (uv.x, 0 à la lampe, 1 au bout), la normale de la paroi et la position
 * monde pour le calcul du regard.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

layout(location = 0) in vec3 a_pos;
layout(location = 1) in vec3 a_normal;
layout(location = 3) in vec2 a_uv;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;

out vec3  v_normal;
out vec3  v_worldPos;
out float v_t;

void main() {
    vec4 w     = u_model * vec4(a_pos, 1.0);
    v_worldPos = w.xyz;
    v_normal   = mat3(u_model) * a_normal;
    v_t        = a_uv.x;
    gl_Position = u_proj * u_view * w;
}

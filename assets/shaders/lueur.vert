#version 410 core

/*
 * lueur.vert
 * Disque lumineux : transmet la position dans le disque unité (plan XZ).
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

layout(location = 0) in vec3 a_pos;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;

out vec2 v_p;

void main() {
    v_p         = a_pos.xz;
    gl_Position = u_proj * u_view * u_model * vec4(a_pos, 1.0);
}

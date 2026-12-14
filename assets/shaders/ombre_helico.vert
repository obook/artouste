#version 410 core

/*
 * ombre_helico.vert
 * Passe de profondeur de la carte d'ombre de l'appareil (OmbreHelico) : mêmes
 * attributs que model.vert, vue et projection de la lumière dans u_view.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

layout(location = 0) in vec3 a_pos;
layout(location = 3) in vec2 a_uv;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;

out vec2 v_uv;

void main() {
    v_uv        = a_uv;
    gl_Position = u_proj * u_view * u_model * vec4(a_pos, 1.0);
}

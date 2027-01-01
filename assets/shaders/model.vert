#version 410 core

/*
 * model.vert
 * Shader de sommets pour un modèle texturé : transformation MVP, normale dans
 * le repère monde, position monde et coordonnées de texture (UV) transmises au fragment.
 * Sort aussi la position en repère modèle (v_pos) : les fêlures de la verrière
 * s'y accrochent, sans quoi elles glisseraient sur le verre pendant le vol.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

layout(location = 0) in vec3 a_pos;
layout(location = 1) in vec3 a_normal;
layout(location = 2) in vec3 a_color;
layout(location = 3) in vec2 a_uv;

uniform mat4 u_model;
uniform mat4 u_view;
uniform mat4 u_proj;
uniform vec2 u_uvDecalage; /* défilement de texture (rose du compas), 0 sinon */
uniform vec2 u_antenne;    /* flèche au bout de l'antenne avant (m) : côté, long ; 0 sinon */

uniform vec2 u_flechePale; /* pale au repos : descente du bout sous son poids (m), sur y et z ; 0 sinon */
const float PALE_PIED = 0.9; /* la pale plie à partir d'ici (m) */
const float PALE_BOUT = 5.1;

/* Antenne avant du modèle 3dexport : la boîte, en mètres dans le repère du
   maillage, ne contient qu'elle (ANTENNE dans convertir_3dexport.py). */
const vec3 ANTENNE_MIN = vec3(-0.012, 0.0525, 4.535);
const vec3 ANTENNE_MAX = vec3( 0.003, 0.2525, 4.556);

out vec3 v_normal;
out vec2 v_uv;
out vec3 v_worldPos;
out vec3 v_pos;
out float v_bord;   /* vitrage : distance au montant, en mètres (BordsVitre.hpp) */

void main() {
    vec3 pos = a_pos;
    if (u_antenne != vec2(0.0) && all(greaterThan(a_pos, ANTENNE_MIN)) &&
        all(lessThan(a_pos, ANTENNE_MAX))) {
        /* Tige tenue par le bas : elle plie de plus en plus vers la pointe. */
        float h = (a_pos.y - ANTENNE_MIN.y) / (ANTENNE_MAX.y - ANTENNE_MIN.y);
        pos.xz += u_antenne * h * h;
    }
    float part = max((a_pos.x - PALE_PIED) / (PALE_BOUT - PALE_PIED), 0.0);
    pos.yz -= u_flechePale * part * part;
    vec4 world  = u_model * vec4(pos, 1.0);
    v_worldPos  = world.xyz;
    v_pos       = a_pos;
    v_bord      = a_color.x;
    v_normal    = mat3(u_model) * a_normal;
    v_uv        = a_uv + u_uvDecalage;
    gl_Position = u_proj * u_view * world;
}

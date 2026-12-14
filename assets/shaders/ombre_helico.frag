#version 410 core

/*
 * ombre_helico.frag
 * Passe de profondeur de la carte d'ombre (render/OmbreHelico). Une pièce
 * opaque écrit sa profondeur, sauf ses parties ajourées. Une pièce translucide
 * (disque flou du rotor, pale qui s'efface, verrière), dessinée sans écrire la
 * profondeur, écrit son opacité dans le voile.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec2 v_uv;

uniform sampler2D u_texture;
uniform float     u_opacity;

layout(location = 0) out float voile;

void main() {
    float a = texture(u_texture, v_uv).a;
    if (u_opacity >= 0.999) {
        if (a < 0.5) {
            discard;
        }
        voile = 0.0;
    } else {
        voile = a * u_opacity;
    }
}

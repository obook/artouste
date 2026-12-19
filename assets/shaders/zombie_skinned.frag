#version 410 core

/*
 * zombie_skinned.frag
 * Éclairage identique à zombie.frag (demi-Lambert + appoint caméra + brume),
 * séparé seulement parce que le shader de skinning a ses propres entrées de
 * sommet. Le fragment, lui, ne change pas.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec3  v_normal;
in vec2  v_uv;
in vec3  v_worldPos;
in float v_hitFlash;
in float v_colorSeed;

out vec4 frag_color;

uniform sampler2D u_texture;
uniform vec3      u_lightDir;  /* direction VERS la lumière, déjà normalisée */
uniform vec3      u_camPos;    /* position de la caméra (repère recalé) */
uniform vec3      u_fogColor;
uniform float     u_fogStart;
uniform float     u_fogEnd;
uniform vec3      u_spotPos;    /* projecteur d'appareil : origine, repère de rendu */
uniform vec3      u_spotDir;    /* sens du faisceau, normalisé */
uniform float     u_spotOn;     /* 0 éteint, jusqu'à 1 la nuit */

/* Rotation de teinte autour de l'axe des gris (luminance), en radians. */
vec3 hueShift(vec3 col, float a) {
    const vec3 k = vec3(0.57735);
    float c = cos(a);
    float s = sin(a);
    return col * c + cross(k, col) * s + k * dot(k, col) * (1.0 - c);
}

/* Éclairement du projecteur d'appareil en un point : cône net au centre, doux
   sur le bord (demi-angles 8 et 18 degrés), en 1/d2 comme un vrai projecteur (type Nightsun : étroit, très puissant). Même
   code dans zombie_skinned.frag (pas d'include GLSL). */
float projecteur(vec3 p, vec3 n) {
    vec3  v = p - u_spotPos;
    float d = max(length(v), 0.01);
    float c = dot(v / d, u_spotDir);
    /* Lambert adouci : à plat sur un sol lointain le faisceau rase la surface,
       et sans plancher il s'éteindrait bien avant la portée voulue. */
    float lam = mix(0.35, 1.0, max(dot(n, -v / d), 0.0));
    float e = smoothstep(0.951, 0.990, c) * (1.0 - smoothstep(600.0, 1400.0, d))
            * 2.0 * 6400.0 / max(d * d, 400.0) * lam * u_spotOn; /* 1/d2, 2 fois la référence à 80 m */
    /* Épaule douce : le centre plafonne à la clarté du plein jour au lieu de
       cramer, et le lointain, peu éclairé, garde son rang. */
    return 1.0 - exp(-2.5 * e);
}

void main() {
    vec4 albedo = texture(u_texture, v_uv);
    if (albedo.a < 0.5) {
        discard;  /* alpha test : bords nets (cheveux, découpes du modèle) */
    }

    /* Variété entre zombies : on décale la teinte selon la graine d'instance.
       La texture (rampe de couleurs) mélange peau et vêtements dans les mêmes
       plages de saturation -- impossible de les distinguer proprement par ce
       seul critère -- donc l'angle max reste faible pour que la peau ne
       vire jamais vers une teinte improbable (vert, bleu...), au prix d'une
       variété un peu plus discrète sur les vêtements saturés. */
    float maxc = max(albedo.r, max(albedo.g, albedo.b));
    float minc = min(albedo.r, min(albedo.g, albedo.b));
    float sat  = maxc - minc;
    float amt  = (v_colorSeed * 2.0 - 1.0) * 0.6 * smoothstep(0.06, 0.30, sat);
    albedo.rgb = clamp(hueShift(albedo.rgb, amt), 0.0, 1.0);

    vec3  n       = normalize(v_normal);
    float diffuse = dot(n, normalize(u_lightDir)) * 0.5 + 0.5;

    vec3  viewDir   = normalize(u_camPos - v_worldPos);
    float headlight = max(dot(n, viewDir), 0.0);

    float light = 0.40 + 0.45 * diffuse + 0.45 * headlight;
    vec3  color = albedo.rgb * (min(light, 1.2)
                + vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, n));

    float dist = length(u_camPos - v_worldPos);
    float fog  = smoothstep(u_fogStart, u_fogEnd, dist);
    color      = mix(color, u_fogColor, fog);

    color = mix(color, vec3(1.0), v_hitFlash * 0.85);

    frag_color = vec4(color, 1.0);
}

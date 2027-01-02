#version 410 core

/*
 * vegetation.frag
 * Rendu d'un arbre en billboard croisé. La transparence du sprite est traitée par
 * ALPHA-TO-COVERAGE (activé côté application, sur le multi-échantillonnage) plutôt
 * que par un simple seuil : le bord du feuillage est alors tramé sur les
 * sous-échantillons, ce qui donne des contours doux et découpés (feuilles /
 * aiguilles) au lieu d'un bord net et crénelé. On rejette tout de même les pixels
 * quasi transparents pour ne pas écrire de profondeur sur du vide.
 *
 * Un éclairage simple (hauteur du soleil), un léger assombrissement du pied de
 * l'arbre (occlusion), puis la même brume que le terrain et les bâtiments.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec2  v_uv;
in vec3  v_worldPos;
in float v_vfrac;
in float v_ombre;

out vec4 frag_color;

uniform sampler2D u_texture;
uniform vec3      u_lightDir;   /* direction VERS le soleil, normalisée */
uniform float     u_isDay;      /* 1 en plein jour, 0 soleil couché (ApplicationRender.cpp) */
uniform vec3      u_camPos;     /* position caméra (distance de brume) */
uniform vec3  u_spotPos;    /* projecteur d'appareil : origine, repère de rendu */
uniform vec3  u_spotDir;    /* sens du faisceau, normalisé */
uniform float u_spotOn;     /* 0 éteint, jusqu'à 1 la nuit */
uniform vec3      u_fogColor;   /* teinte d'horizon */
uniform float     u_fogStart;
uniform float     u_fogEnd;
uniform sampler2D u_lampes;        /* halo des lampadaires, comme building.frag */
uniform float     u_lampesNuit;
uniform vec2      u_lampesCoin;
uniform vec2      u_lampesTailleM;
const vec3        SODIUM = vec3(0.98, 0.63, 0.27);
uniform float     u_neige;      /* altitude de la limite de la neige (m), négative : aucune */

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

/* Tons sombres et clairs du feuillage, par colonne de trees_atlas.png. À mesurer de
   nouveau si l'atlas change. */
const vec2 TONS_FEUILLAGE[4] = vec2[4](vec2(0.094, 0.205), vec2(0.140, 0.267),
                                       vec2(0.081, 0.235), vec2(0.173, 0.314));

void main() {
    vec4 texel = texture(u_texture, v_uv);
    /* Contour net, adouci sur un pixel. Au loin, l'image réduite est à moitié
       transparente : sans cela la carte graphique la trame en damier, qui défile en
       zébrures sur la neige. */
    float bord   = clamp(fwidth(texel.a), 0.01, 0.65);
    float niveau = textureQueryLod(u_texture, v_uv).x;
    texel.a      = clamp((texel.a - 0.5) / bord + 0.5, 0.0, 1.0);
    if (texel.a < 0.1) {
        discard;
    }

    /* Neige : la blancheur ne dépend que de l'altitude, pas de l'espèce. Elle se pose
       sur les parties claires du feuillage, surtout vers la cime. */
    if (u_neige >= 0.0) {
        float gris  = dot(texel.rgb, vec3(0.30, 0.59, 0.11));
        vec2  tons  = TONS_FEUILLAGE[clamp(int(v_uv.x * 4.0), 0, 3)];
        /* Au loin, clarté moyenne : le détail n'y ferait que scintiller. */
        float clair = mix(smoothstep(tons.x, tons.y, gris), 0.5, smoothstep(3.5, 5.0, niveau));
        /* Houppiers ronds (feuillu, pin) : ni cime chargée ni blanc vif, de loin ils
           feraient des points blancs. */
        float rond  = mod(floor(v_uv.x * 4.0), 2.0);
        float haut  = smoothstep(0.0, 400.0, v_worldPos.y - u_neige);
        float part  = smoothstep(-120.0, 120.0, v_worldPos.y - u_neige)
                    * mix(0.45, 0.92, haut) * mix(mix(0.5, 0.85, haut), 1.0, v_vfrac * (1.0 - rond));
        /* Le vert se ternit en montant, sinon les feuillus se détachent. */
        texel.rgb   = mix(texel.rgb, gris * vec3(1.02, 0.99, 0.94), 0.7 * haut);
        vec3  blanc = mix(vec3(0.53, 0.56, 0.60), mix(vec3(1.00, 0.99, 0.95), vec3(0.76, 0.77, 0.77), rond), clair);
        texel.rgb   = mix(texel.rgb, blanc, part);
    }

    /* Luminosité selon la hauteur du soleil (plein jour clair, nuit sombre). */
    /* Même chute nocturne que le terrain (NUIT dans terrain.frag). */
    float day = clamp(u_lightDir.y * 0.5 + 0.5, 0.25, 1.0) * mix(0.18, 1.0, u_isDay);
    /* Même perte que le sol à l'ombre (0,55 sur 1,08, voir terrain.frag). */
    day      *= mix(1.0, 0.51, v_ombre);
    /* Très léger assombrissement du pied (occlusion ambiante) : le sprite photo est
       déjà ombré, on se contente d'accentuer un peu. */
    float ao    = mix(0.85, 1.0, clamp(v_vfrac * 1.6, 0.0, 1.0));
    /* Sprite sans normale : on la prend face à la lampe. */
    vec3  vers  = normalize(u_spotPos - v_worldPos);
    vec3  color = texel.rgb * (day * ao + vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, vers));
    /* Les lampadaires éclairent le feuillage par en dessous. */
    vec2  carte = (v_worldPos.xz - u_lampesCoin) / u_lampesTailleM;
    float rue   = texture(u_lampes, vec2(carte.x, 1.0 - carte.y)).r * u_lampesNuit;
    color += SODIUM * dot(texel.rgb, vec3(0.30, 0.59, 0.11)) * rue * mix(1.1, 0.35, v_vfrac);

    /* Brume : proportion croissante de couleur d'horizon avec la distance. */
    float dist = length(u_camPos - v_worldPos);
    float fog  = smoothstep(u_fogStart, u_fogEnd, dist);
    color      = mix(color, u_fogColor, fog);

    /* On sort le vrai alpha : c'est lui qui pilote la couverture (alpha-to-coverage). */
    frag_color = vec4(color, texel.a);
}

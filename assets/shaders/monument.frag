#version 410 core

/*
 * monument.frag
 * Rendu des monuments 3D posés sur la carte. Deux besoins que model.frag (fait
 * pour l'appareil, toujours proche et plein) ne couvre pas :
 *
 *   - Le test alpha. Les modèles FlightGear dessinent leurs ajours dans le canal
 *     alpha de la texture : le treillis de la tour Eiffel n'est qu'un panneau
 *     plat dont 18 % des pixels sont transparents. Sans discard, la tour est un
 *     bloc opaque ; avec, on voit le ciel entre les poutrelles. On seuille plutôt
 *     que de mélanger : le mélange demanderait un tri des faces, coûteux et
 *     inutile ici, alors que le seuil écrit une vraie profondeur et laisse
 *     l'ordre de dessin indifférent.
 *
 *   - La brume. Un monument haut de 270 m se voit à des kilomètres : sans la
 *     même brume que le terrain et les bâtiments, il surgirait net sur un
 *     paysage déjà noyé.
 *
 * L'éclairage reprend le demi-Lambert de model.frag, sans la lumière d'appoint
 * caméra qui n'a de sens que dans une cabine.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec3 v_normal;
in vec2 v_uv;
in vec3 v_worldPos;
in vec3 v_localPos;

out vec4 frag_color;

uniform sampler2D u_texture;
uniform vec3  u_lightDir;    /* direction VERS la lumière, déjà normalisée */
uniform vec3  u_camPos;      /* position de la caméra (pour la distance de brume) */
uniform vec3  u_spotPos;    /* projecteur d'appareil : origine, repère de rendu */
uniform vec3  u_spotDir;    /* sens du faisceau, normalisé */
uniform float u_spotOn;     /* 0 éteint, jusqu'à 1 la nuit */
uniform vec3  u_fogColor;    /* teinte de l'horizon vers laquelle on fond */
uniform float u_fogStart;    /* distance où la brume commence (m) */
uniform float u_fogEnd;      /* distance où tout est noyé dans la brume (m) */
uniform float u_alphaCutoff; /* en deçà, le pixel est jeté (ajour du treillis) */
uniform float u_isDay;       /* 1 en plein jour, 0 soleil couché (ApplicationRender.cpp) */
uniform float u_dore;        /* éclairage doré de la tour Eiffel : 0 éteint, 1 la nuit */
uniform float u_scintille;   /* scintillement horaire de la tour : 0 éteint, 1 la nuit */
uniform float u_temps;       /* secondes réelles, repliées pour garder la précision */
const float NUIT = 0.18;     /* part de l'éclairage qui reste la nuit, comme terrain.frag */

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

/* Étages de la tour : les projecteurs éclairent la charpente depuis l'intérieur,
   les galeries et la cabine du sommet restent sombres. Hauteurs du modèle. */
float bande(float y, float bas, float haut) {
    return smoothstep(bas - 0.5, bas + 0.5, y) * (1.0 - smoothstep(haut - 0.5, haut + 0.5, y));
}

float hasard(vec3 p) {
    p = fract(p * vec3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yxz + 33.33);
    return fract((p.x + p.y) * p.z);
}

/* Ampoules à éclats : une par maille de 3 m, tirée au sort dix fois par seconde.
   L'éclat couvre au moins un pixel, pour rester visible de loin. */
float scintillement(vec3 p) {
    const float MAILLE = 3.0;
    vec3  cel    = floor(p / MAILLE);
    vec3  ampoule = (cel + 0.25 + 0.5 * vec3(hasard(cel), hasard(cel + 17.0), hasard(cel + 43.0)))
                  * MAILLE;
    float rayon  = max(0.9, 1.3 * length(fwidth(p)));
    float eclat  = step(0.72, hasard(cel + 7.0 * floor(u_temps * 10.0 + hasard(cel + 71.0))));
    return eclat * (1.0 - smoothstep(0.4 * rayon, rayon, distance(p, ampoule)));
}

void main() {
    vec4 albedo = texture(u_texture, v_uv);
    if (albedo.a < u_alphaCutoff) {
        discard;
    }

    /* Demi-Lambert : adoucit l'ombre sans aplatir le relief. Les poutrelles sont
       des panneaux plats dont la normale ne dit pas grand-chose du volume ;
       abs() évite qu'une face tournée à l'envers vire au noir. */
    vec3  n       = normalize(v_normal);
    float diffuse = abs(dot(n, normalize(u_lightDir))) * 0.5 + 0.5;
    vec3  color   = albedo.rgb * (0.45 + 0.55 * diffuse) * mix(NUIT, 1.0, u_isDay)
                  + albedo.rgb * vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, n);
    /* Projecteurs au sodium logés dans la structure : la clarté de la texture
       garde le dessin des poutrelles, la teinte vient de la lampe. */
    float dore = u_dore * (1.0 - 0.85 * max(max(bande(v_localPos.y, 48.5, 61.5),
                                                 bande(v_localPos.y, 103.0, 108.0)),
                                             bande(v_localPos.y, 236.0, 242.0)));
    /* Les socles en maçonnerie (10 m) ne portent ni projecteurs ni ampoules. */
    float charpente = smoothstep(9.5, 11.0, v_localPos.y);
    color += vec3(1.0, 0.62, 0.12) * dot(albedo.rgb, vec3(0.333)) * 1.4 * dore * charpente;
    if (u_scintille > 0.0) {
        color += vec3(0.9, 0.93, 1.0) * 1.5 * scintillement(v_localPos) * u_scintille * charpente;
    }

    /* Brume : proportion croissante de couleur d'horizon avec la distance,
       réglée comme celle du terrain et des bâtiments. */
    float dist = length(u_camPos - v_worldPos);
    float fog  = smoothstep(u_fogStart, u_fogEnd, dist);
    color      = mix(color, u_fogColor, fog);

    frag_color = vec4(color, 1.0);
}

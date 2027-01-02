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
uniform float u_neige;       /* altitude de la limite de la neige (m), négative : aucune */
uniform float u_dore;       /* éclairage doré de la tour Eiffel : 0 éteint, 1 la nuit */
uniform float u_treillis;    /* 1 pour la tour Eiffel, faite de panneaux plats ajourés */
uniform float u_piece;       /* 1 pour une pièce de relief posée sur la carte (.glb) */
uniform float u_projecteurs; /* façades de pierre éclairées d'en bas : 0 éteint, 1 la nuit */
uniform int   u_optiquePanneaux; /* phare tournant : panneaux de la lentille, 0 sinon */
uniform vec3  u_optiqueAxe;      /* centre de la lanterne, repère de rendu */
uniform float u_optiqueY;        /* le même, en hauteur, repère du modèle */
uniform float u_optiqueAngle;    /* direction du premier panneau */
uniform vec3  u_optiqueCouleur;
uniform float u_optiqueEclat;    /* 1 quand un panneau vise la caméra */
uniform vec3  u_projecteursTeinte;
uniform float u_fenetres;   /* bâtiment moderne, fenêtres allumées : 0 éteint, 1 la nuit */
uniform float u_partAllumees; /* part des fenêtres allumées, comme building.frag */
uniform float u_basY;        /* pied et hauteur du modèle, dans son repère */
uniform float u_hauteurY;
const float NUIT = 0.18;     /* part de l'éclairage qui reste la nuit, comme terrain.frag */

/* Lueurs, même code que building.frag. */
const vec3 LUEURS[3] = vec3[3](vec3(1.00, 0.82, 0.48), vec3(1.00, 0.92, 0.70),
                               vec3(0.96, 0.94, 0.88));
const vec2 FENETRE_M = vec2(2.8, 3.2);     /* largeur d'une travée, hauteur d'un étage */

float alea(ivec3 p, uint graine) {
    uint h = uint(p.x) * 374761393u + uint(p.y) * 668265263u + uint(p.z) * 2246822519u + graine;
    h = (h ^ (h >> 13u)) * 1274126177u;
    return float(h ^ (h >> 16u)) / 4294967296.0;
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

/* Lentille de Fresnel tournante, vue à travers le vitrage : un tambour de panneaux
   à anneaux concentriques, sombre tant qu'aucun panneau ne vise l'oeil, puis
   éblouissant. Rien ne sort de la lanterne : par temps clair un faisceau ne se voit
   pas. p : point du vitrage. */
vec3 optique(vec3 p) {
    const float RAYON      = 1.0;   /* tambour, dans une lanterne de 1,9 m */
    const float DEMI_HAUT  = 1.3;
    vec3  o = p - u_optiqueAxe;
    vec3  d = normalize(p - u_camPos);
    float clarte = 0.16;                             /* lueur diffuse de la lanterne */
    float a = max(dot(d.xz, d.xz), 1e-5);
    float b = dot(o.xz, d.xz);
    float delta = b * b - a * (dot(o.xz, o.xz) - RAYON * RAYON);
    if (delta > 0.0) {
        vec3  h     = o + d * ((-b - sqrt(delta)) / a);
        float pas   = 6.2831853 / float(u_optiquePanneaux);
        float ecart = mod(atan(h.z, h.x) - u_optiqueAngle + 0.5 * pas, pas) - 0.5 * pas;
        vec2  q     = vec2(ecart * RAYON, h.y);       /* depuis le centre du panneau */
        float r     = length(q);
        float cadre = smoothstep(0.42, 0.47, abs(ecart) / pas) + smoothstep(DEMI_HAUT - 0.1, DEMI_HAUT, abs(h.y));
        float grain = 0.75 + 0.25 * cos(r * 38.0) * (1.0 - smoothstep(0.05, 0.12, fwidth(r)));
        clarte = mix((0.16 + 0.55 * exp(-6.0 * r * r)) * grain, 0.05, clamp(cadre, 0.0, 1.0));
    }
    /* L'éclat part du panneau qui vise l'oeil, donc de l'axe, et baigne le reste du
       vitrage. Seul son coeur sature vers le blanc. */
    float flanc = abs(o.x * d.z - o.z * d.x) / sqrt(a);
    float coeur = exp(-1.6 * (flanc * flanc + 0.6 * o.y * o.y)) * u_optiqueEclat;
    return u_optiqueCouleur * (clarte + 0.45 * u_optiqueEclat + 0.8 * coeur)
         + vec3(0.30, 0.22, 0.16) * coeur * coeur;
}

/* Étages de la tour : les projecteurs éclairent la charpente depuis l'intérieur,
   les galeries et la cabine du sommet restent sombres. Hauteurs du modèle. */
float bande(float y, float bas, float haut) {
    return smoothstep(bas - 0.5, bas + 0.5, y) * (1.0 - smoothstep(haut - 0.5, haut + 0.5, y));
}

#include "ombre_relief.glsl"

void main() {
    vec4 albedo = texture(u_texture, v_uv);
    if (albedo.a < u_alphaCutoff) {
        discard;
    }

    /* Même éclairage que building.frag de jour, sinon les monuments paraissent
       posés sur une autre ville. Certaines faces sont tournées à l'envers dans les
       modèles : on oriente la normale du côté que l'on voit. */
    vec3  n       = normalize(v_normal);
    vec3  vue     = cross(dFdx(v_worldPos), dFdy(v_worldPos));
    vue          *= sign(dot(vue, u_camPos - v_worldPos));
    n            *= dot(n, vue) < 0.0 ? -1.0 : 1.0;
    float ambient = mix(0.72, 0.55, u_isDay);
    float diffuse = max(dot(n, normalize(u_lightDir)), 0.0);
    /* Tour Eiffel : la normale d'un panneau de treillis ne dit rien du volume. */
    if (u_treillis > 0.5) {
        ambient = 0.725;
        diffuse = abs(dot(n, normalize(u_lightDir)));
    }
    float auSoleil = 1.0 - ombreRelief(v_worldPos);
    diffuse       *= auSoleil;
    float light = ambient + (1.0 - ambient) * diffuse;
    /* Pièce découpée dans le relief : même éclairage que terrain.frag, sinon son sol
       tranche sur celui de la carte. */
    if (u_piece > 0.5) {
        light = 0.55 + 0.55 * (dot(n, normalize(u_lightDir)) * 0.5 + 0.5) * auSoleil;
    }
    vec3  color   = albedo.rgb * light * mix(NUIT, 1.0, u_isDay)
                  + albedo.rgb * vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, n);
    /* Neige sur les toits et le rocher peu pentu, mêmes teintes que terrain.frag. */
    if (u_neige >= 0.0) {
        float part = smoothstep(-120.0, 120.0, v_worldPos.y - u_neige) * smoothstep(0.55, 0.72, n.y);
        vec3  jour = mix(vec3(0.40, 0.47, 0.56), vec3(0.88, 0.87, 0.83), pow(diffuse, 0.8));
        /* Pièce : même pente limite et même clair-obscur de la photo que le terrain
           (partNeige et couleurNeige), sinon son contour se voit. */
        if (u_piece > 0.5) {
            float tenue = 0.15 * smoothstep(1700.0, 2700.0, v_worldPos.y) - 0.08 * n.z;
            part        = smoothstep(-120.0, 120.0, v_worldPos.y - u_neige)
                        * (1.0 - smoothstep(0.23, 0.36, 1.0 - n.y - tenue));
            float photo = clamp(dot(albedo.rgb, vec3(0.30, 0.59, 0.11)) / 0.42, 0.55, 1.15);
            jour       *= mix(1.0, photo, 0.30);
        }
        color = mix(color, jour * mix(NUIT, 1.0, u_isDay)
                           + vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, n), part);
    }

    /* Projecteurs au sodium logés dans la structure : la clarté de la texture
       garde le dessin des poutrelles, la teinte vient de la lampe. */
    float etages = max(max(bande(v_localPos.y, 48.5, 61.5), bande(v_localPos.y, 103.0, 108.0)),
                       bande(v_localPos.y, 236.0, 242.0));
    float dore   = u_dore * (1.0 - 0.85 * etages);
    /* Les socles en maçonnerie (10 m) ne portent pas de projecteurs. */
    float charpente = smoothstep(9.5, 11.0, v_localPos.y);
    color += vec3(1.0, 0.62, 0.12) * dot(albedo.rgb, vec3(0.333)) * 1.4 * dore * charpente;

    /* Normale de la face elle-même : v_normal est lissée d'une face à l'autre et ne
       distingue pas un mur d'un toit. Les dérivées se prennent hors des branches. */
    vec3  face = normalize(cross(dFdx(v_localPos), dFdy(v_localPos)) + vec3(0.0, 0.0, 1e-9));
    float mur  = 1.0 - smoothstep(0.55, 0.85, abs(face.y));

    /* Projecteurs au pied des façades : vifs en bas, plus doux vers le haut. Les
       toits restent dans l'ombre. */
    if (u_projecteurs > 0.0) {
        float haut   = clamp((v_localPos.y - u_basY) / u_hauteurY, 0.0, 1.0);
        float clarte = dot(albedo.rgb, vec3(0.30, 0.59, 0.11));
        vec3  pierre = mix(vec3(clarte), albedo.rgb, 0.5);
        color += u_projecteursTeinte * pierre * mix(0.78, 0.42, sqrt(haut)) * mix(0.10, 1.0, mur) * u_projecteurs;
    }

    /* Fenêtres : une grille de carreaux posée sur le mur, tirés au sort. */
    vec2 cellule = vec2(abs(face.x) > abs(face.z) ? v_localPos.z : v_localPos.x,
                        v_localPos.y - u_basY) / FENETRE_M;
    vec2 flou    = min(fwidth(cellule), vec2(0.5)) * 0.5 + 1e-4;
    if (u_fenetres > 0.0 && mur > 0.5) {
        vec2  d       = abs(fract(cellule) - 0.5);
        vec2  dedans  = 1.0 - smoothstep(vec2(0.32, 0.25) - flou, vec2(0.32, 0.25) + flou, d);
        /* La profondeur du mur, par pas de 8 m, distingue deux façades parallèles. */
        float fond    = abs(face.x) > abs(face.z) ? v_localPos.x : v_localPos.z;
        ivec3 cle     = ivec3(floor(cellule), floor(fond / 8.0));
        vec3  lueur   = LUEURS[int(alea(cle, 1u) * 3.0)] * (0.5 + 0.4 * alea(cle, 2u));
        /* Pas de fenêtre sur le blanc : conduits, cheminées et poteaux. */
        float blanc   = smoothstep(0.62, 0.74, dot(albedo.rgb, vec3(0.30, 0.59, 0.11)));
        float allumee = dedans.x * dedans.y * step(alea(cle, 0u), u_partAllumees) * (1.0 - blanc);
        color = mix(color, lueur, allumee * u_fenetres);
    }

    /* Pièce .glb : les vitres peintes en bleu franc s'allument la nuit. */
    if (u_piece > 0.5 && u_isDay < 1.0) {
        float clair = max(albedo.r, albedo.g);
        float vitre = smoothstep(0.11, 0.15, albedo.b - clair) * (1.0 - smoothstep(0.20, 0.25, clair));
        color = mix(color, vec3(1.00, 0.90, 0.70), vitre * (1.0 - u_isDay));
    }

    if (u_optiquePanneaux > 0) {
        /* Vitrage de phare : sa teinte sombre le distingue des montants, plus clairs. */
        float vitre = (1.0 - step(1.68, abs(v_localPos.y - u_optiqueY)))
                    * (1.0 - smoothstep(0.42, 0.55, albedo.r));
        color = mix(color, optique(v_worldPos), vitre);
    }

    /* Brume : proportion croissante de couleur d'horizon avec la distance,
       réglée comme celle du terrain et des bâtiments. */
    float dist = length(u_camPos - v_worldPos);
    float fog  = smoothstep(u_fogStart, u_fogEnd, dist);
    color      = mix(color, u_fogColor, fog);

    frag_color = vec4(color, 1.0);
}

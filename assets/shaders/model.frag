#version 410 core

/*
 * model.frag
 * Lit la couleur dans la texture du modèle, puis applique un éclairage de Lambert
 * adouci ainsi qu'une lumière d'appoint venant de la caméra.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec3 v_normal;
in vec2 v_uv;
in vec3 v_worldPos;
in vec3 v_pos;      /* repère modèle : les fêlures s'y accrochent, voir fissures() */
in float v_bord;    /* vitrage : distance au montant, en mètres */

out vec4 frag_color;

uniform sampler2D u_texture;
uniform sampler2D u_relief;    /* carte de relief en espace tangent, unité 1 */
uniform int       u_hasRelief; /* 0 = la pièce n'en a pas, on garde sa normale */
uniform vec3      u_lightDir;  /* direction VERS la lumière, déjà normalisée */
uniform float     u_isDay;     /* 1 en plein jour, 0 soleil couché (ApplicationRender.cpp) */
uniform vec3      u_camPos;    /* position de la caméra (sert de lumière d'appoint) */
uniform float     u_opacity;   /* 1 = opaque, < 1 = translucide */
uniform int       u_glass;     /* 1 = vitrage : ajouter le reflet de Fresnel */
uniform int       u_vitrage;   /* plexiglas du modèle libre : 1 vu du dehors, 2 vu du poste ; 0 sinon */
uniform mat4      u_model;     /* le même que dans model.vert */
uniform float     u_damage;    /* 0 = verrière intacte, 1 = en miettes (mode zombie) */
uniform vec3      u_spotPos;   /* projecteur d'appareil, posé seulement pendant le dessin du pad */
uniform vec3      u_spotDir;
uniform float     u_spotOn;    /* 0 hors pad : l'appareil ne s'éclaire pas lui-même */
uniform int       u_nbFeux;    /* feux posés sur la pièce (hélipad la nuit), 0 sinon */
uniform vec3      u_feux[6];   /* leur position, repère de rendu */
const vec3        FEU_VERT  = vec3(0.25, 1.00, 0.40); /* même teinte que lampadaires.vert */
const float       FEU_RAYON = 1.2;                    /* portée du halo au sol, en mètres */
uniform float     u_nuitPlanche; /* force des lampes de planche, 1 la nuit */
uniform float     u_planche;     /* 1 pendant le dessin des cadrans, 0 sinon */
uniform int       u_nbFaces;     /* faces de cadrans peintes dans la texture (poste 3dexport), 0 sinon */
uniform vec4      u_faces[9];    /* centre (repère modèle) et rayon de chacune */
uniform float     u_emissif;     /* 1 = la pièce luit d'elle-même (voyant allumé), 0 sinon */
uniform float     u_mat;         /* 1 = tissu ou peau, sans éclat ; 0 = tôle peinte */
const vec3        PLANCHE = vec3(1.00, 0.45, 0.30); /* rouge chaud des lampes à capuchon */

/* Taille d'une écaille de verre. La verrière fait environ un mètre : à 22 cm,
   cinq ou six écailles en travers, ce qui se lit comme du verre feuilleté. */
const float ECAILLE_M = 0.22;

/* Germe d'une cellule, tiré au sort une fois pour toutes : la fêlure doit
   rester la même d'une image à l'autre. */
vec3 germe(vec3 cellule) {
    return fract(sin(vec3(dot(cellule, vec3(127.1, 311.7, 74.7)),
                          dot(cellule, vec3(269.5, 183.3, 246.1)),
                          dot(cellule, vec3(113.5, 271.9, 124.6)))) * 43758.5453);
}

/*
 * Réseau de fêlures : un Voronoï en repère modèle dont on ne garde que les
 * arêtes. Un vitrage casse en écailles jointives, pas en traits rayonnants.
 * Première boucle : le germe le plus proche. Seconde : la distance au plan
 * médiateur qui le sépare de ses voisins, nulle pile sur l'arête.
 *
 * Pas d'UV : les pièces vitrées n'ont pas de texture (voir Model::draw), donc
 * pas de dépliage fiable.
 *
 * 'degats' (0..1) ouvre la casse écaille par écaille : intacte à 0, tout est
 * fêlé à 1.
 */
float fissures(vec3 p, float degats) {
    vec3 pos = p / ECAILLE_M;
    vec3 base = floor(pos);
    vec3 f    = pos - base;

    vec3  gagnant     = vec3(0.0);  /* germe le plus proche, en coordonnées locales */
    vec3  celluleGagnante = base;
    float meilleure   = 8.0;
    for (int i = -1; i <= 1; ++i) {
        for (int j = -1; j <= 1; ++j) {
            for (int k = -1; k <= 1; ++k) {
                vec3  o = vec3(i, j, k);
                vec3  g = o + germe(base + o);
                float d = length(g - f);
                if (d < meilleure) {
                    meilleure       = d;
                    gagnant         = g;
                    celluleGagnante = base + o;
                }
            }
        }
    }

    /* Écaille encore intacte : rien à dessiner. */
    if (germe(celluleGagnante + 17.0).x > degats) {
        return 0.0;
    }

    float arete = 8.0;
    for (int i = -1; i <= 1; ++i) {
        for (int j = -1; j <= 1; ++j) {
            for (int k = -1; k <= 1; ++k) {
                vec3 o     = vec3(i, j, k);
                vec3 g     = o + germe(base + o);
                vec3 ecart = g - gagnant;
                if (dot(ecart, ecart) > 1e-5) {
                    arete = min(arete, dot(0.5 * (g + gagnant) - f, normalize(ecart)));
                }
            }
        }
    }

    /* Trait plus épais à mesure que ça casse, bords adoucis sur un pixel : la
       verrière est trop près de l'oeil pour être nette. */
    float demi = 0.008 + 0.017 * degats;
    float flou = max(fwidth(arete), 0.004);
    return 1.0 - smoothstep(demi - flou, demi + flou, arete);
}

/*
 * Repère tangent reconstruit dans le fragment, à partir des dérivées d'écran de
 * la position et des coordonnées de texture. On évite ainsi de stocker une
 * tangente par sommet : la structure Vertex est partagée avec le terrain, dont
 * la grille fait un million de sommets qui n'auront jamais de carte de relief.
 * Ce repère suit le dépliage réel au pixel près, donc les îlots en miroir et la
 * convention de l'outil de cuisson ne posent pas de question de signe.
 * Carte attendue en convention OpenGL (canal vert vers le haut), celle que
 * Blender produit.
 */
vec3 relief(vec3 n, vec3 worldPos, vec2 uv) {
    vec3 dpx = dFdx(worldPos);
    vec3 dpy = dFdy(worldPos);
    vec2 dux = dFdx(uv);
    vec2 duy = dFdy(uv);

    vec3  perpY  = cross(dpy, n);
    vec3  perpX  = cross(n, dpx);
    vec3  t      = perpY * dux.x + perpX * duy.x;
    vec3  b      = perpY * dux.y + perpX * duy.y;
    float invMax = inversesqrt(max(dot(t, t), dot(b, b)));

    vec3 m = texture(u_relief, uv).xyz * 2.0 - 1.0;
    /* Pièce unie, dépliée sur un seul point : pas de repère, donc un fourmillement. */
    if (max(dot(dux, dux), dot(duy, duy)) < 1e-12) {
        return n;
    }
    return normalize(mat3(t * invMax, b * invMax, n) * m);
}

/*
 * Couleur du ciel dans une direction : le même dégradé que sky.frag (mêmes
 * teintes, même cycle jour/nuit, même halo), sans le disque du soleil ni les
 * étoiles, trop fins pour un reflet. Sous l'horizon, le reflet du sol, plutôt
 * que la brume d'abîme du ciel : la tôle du dessous renvoie la terre.
 * Un vrai cubemap coûterait six rendus par changement d'heure pour un ciel
 * qui se calcule en quelques lignes.
 */
vec3 ciel(vec3 dir, vec3 sunDir, float halo) {
    float isDay = smoothstep(-0.15, 0.15, sunDir.y);
    vec3 dayZenith   = vec3(0.12, 0.35, 0.75);
    vec3 dayHorizon  = vec3(0.70, 0.85, 0.95);
    vec3 duskHorizon = vec3(1.00, 0.45, 0.15);
    vec3 nightZenith = vec3(0.01, 0.02, 0.05);
    vec3 nightHorizon= vec3(0.05, 0.06, 0.10);
    vec3 horizon = mix(nightHorizon,
                       mix(duskHorizon, dayHorizon, clamp(sunDir.y * 3.0, 0.0, 1.0)), isDay);
    vec3 zenith  = mix(nightZenith, dayZenith, isDay);
    vec3 sol     = mix(nightZenith, vec3(0.30, 0.32, 0.24), isDay);
    float fade   = smoothstep(0.0, 0.5, abs(dir.y));
    vec3 color   = (dir.y >= 0.0) ? mix(horizon, zenith, fade) : mix(horizon, sol, fade);

    float sunAlign = max(0.0, dot(dir, sunDir));
    float sunGlow  = pow(sunAlign, 16.0) * 0.4 + pow(sunAlign, 64.0) * 0.5;
    vec3  sunColor = mix(vec3(1.0, 0.25, 0.05), vec3(1.0, 0.9, 0.8),
                         clamp(sunDir.y * 5.0, 0.0, 1.0));
    return color + sunColor * sunGlow * halo * smoothstep(-0.25, 0.05, dir.y) * isDay;
}

/* Ombre de l'appareil (render/OmbreHelico) : 0 au soleil, u_ombreForce dans
   l'ombre. Le soleil fait un demi-degré : le bord de l'ombre est flou sur
   environ 1 cm par mètre entre la pièce et le sol. On cherche d'abord à
   quelle distance se trouvent les pièces qui cachent le soleil autour du
   point, puis on filtre la carte sur la largeur de pénombre qui en découle :
   net sous les patins, flou sous le rotor et en vol. Le voile des pièces
   translucides (rotor en régime) ajoute une ombre légère.
   Même fonction dans terrain.frag et model.frag (pas d'include en GLSL). */
uniform sampler2DShadow u_ombreCarte;
uniform sampler2D       u_ombreProf;     /* la même carte, lue sans comparaison */
uniform sampler2D       u_ombreVoile;
uniform mat4            u_ombreMat;
uniform float           u_ombreForce;    /* 0 : pas d'ombre (nuit noire, autre pièce) */
uniform float           u_ombreCentreZ;  /* profondeur où commence le voile, juste avant l'appareil */
const float OMBRE_BIAIS   = 0.00001;       /* 3 cm, la carte couvrant 3 km de profondeur */
/* Rotor en régime : trois pales de 35 cm de corde couvrent 6 % du disque,
   son ombre n'est qu'un léger voile. Lue large pour fondre les secteurs du
   flou, qui tournent avec le rotor. */
const float VOILE_GAIN    = 1.0;
const float VOILE_FLOU    = 16.0;          /* rayon de lecture du voile, en texels */
/* Mêmes valeurs que OmbreHelico.cpp : profondeur couverte (LOIN - 1) et côté
   d'un texel (2 x DEMI / TAILLE), en mètres. */
const float OMBRE_PROF_M  = 2999.0;
const float OMBRE_TEXEL_M = 15.0 / 2048.0;
const float SOLEIL_PENTE  = 0.0093;        /* diamètre apparent du soleil, en radians */
const float FLOU_MAX      = 32.0;          /* rayon de pénombre plafonné, en texels */
const vec2  POISSON[16] = vec2[16](
    vec2(-0.942, -0.399), vec2(0.946, -0.769), vec2(-0.094, -0.929), vec2(0.345, 0.294),
    vec2(-0.916, 0.458), vec2(-0.815, -0.879), vec2(-0.383, 0.277), vec2(0.975, 0.756),
    vec2(0.443, -0.975), vec2(0.537, -0.474), vec2(-0.265, -0.419), vec2(0.792, 0.191),
    vec2(-0.242, 0.997), vec2(-0.814, 0.914), vec2(0.200, 0.786), vec2(0.144, -0.141));
float ombreHelico(vec3 p) {
    if (u_ombreForce <= 0.0) {
        return 0.0;
    }
    vec4 q = u_ombreMat * vec4(p, 1.0);
    if (q.z >= 1.0 || any(lessThan(q.xy, vec2(0.0))) || any(greaterThan(q.xy, vec2(1.0)))) {
        return 0.0;
    }
    vec2  texel = 1.0 / vec2(textureSize(u_ombreCarte, 0));
    /* Motif tourné d'un pixel à l'autre : un grain fin plutôt que des copies
       décalées de la silhouette. */
    float a   = 6.2831853 * fract(52.9829189 * fract(dot(gl_FragCoord.xy,
                                                         vec2(0.06711056, 0.00583715))));
    mat2  rot = mat2(cos(a), sin(a), -sin(a), cos(a));
    float voile = 0.0;
    if (q.z > u_ombreCentreZ) {
        for (int i = 0; i < 16; ++i) {
            voile += texture(u_ombreVoile, q.xy + rot * POISSON[i] * VOILE_FLOU * texel).r;
        }
        voile *= VOILE_GAIN / 16.0;
    }
    /* Pièces qui cachent le soleil autour du point : leur profondeur moyenne. */
    float somme = 0.0;
    float nb    = 0.0;
    for (int i = 0; i < 16; ++i) {
        float d = texture(u_ombreProf, q.xy + rot * POISSON[i] * FLOU_MAX * texel).r;
        if (d < q.z - OMBRE_BIAIS) {
            somme += d;
            nb    += 1.0;
        }
    }
    if (nb == 0.0) {
        return min(voile, 1.0) * u_ombreForce;
    }
    float ecartM = (q.z - somme / nb) * OMBRE_PROF_M;
    float rayon  = clamp(0.5 * ecartM * SOLEIL_PENTE / OMBRE_TEXEL_M, 1.0, FLOU_MAX);
    float clair  = 0.0;
    for (int i = 0; i < 16; ++i) {
        clair += texture(u_ombreCarte,
                         vec3(q.xy + rot * POISSON[i] * rayon * texel, q.z - OMBRE_BIAIS));
    }
    return max(1.0 - clair / 16.0, min(voile, 1.0)) * u_ombreForce;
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

/* Rayures et poussière du plexiglas, mises de côté : passer à 1 pour les revoir. */
#define RAYURES 0
#if RAYURES
/* Micro-rayures : une par case, au hasard, sur huit grilles. Une rayure ne
   brille que perpendiculaire à la direction du soleil 't' (vue dans le plan du
   verre) : ensemble elles dessinent des cercles autour de lui. */
float rayures(vec2 p, vec2 t, float pas) {
    float somme = 0.0;
    for (int i = 0; i < 8; ++i) {
        float fi    = float(i);
        float echelle = 9.0 + 2.3 * fi;
        /* Grille tournée à chaque passe, pour ne pas aligner les cases. */
        vec2  axe   = vec2(cos(fi), sin(fi));
        vec2  g     = vec2(dot(p, axe), dot(p, vec2(-axe.y, axe.x))) * echelle + 17.3 * fi;
        vec3  h     = germe(vec3(floor(g), fi));
        vec2  f     = fract(g) - 0.5 - 0.2 * (h.yz - 0.5);
        float a     = 3.14159 * h.x;
        vec2  d     = vec2(cos(a), sin(a));
        float s     = dot(f, d);
        float larg  = abs(dot(f, vec2(-d.y, d.x)) + (h.z - 0.5) * s * s);
        float pixel = max(pas * echelle, 1e-4);
        float trait = 1.0 - smoothstep(0.0, 1.2 * pixel, larg);
        trait      *= 1.0 - smoothstep(0.10, 0.40, abs(s));
        /* Direction ramenée dans le repère de p, où est donné 't'. */
        vec2  dp    = d.x * axe + d.y * vec2(-axe.y, axe.x);
        somme      += trait * pow(max(1.0 - abs(dot(dp, t)), 0.0), 5.0) * (0.3 + 0.7 * h.y);
    }
    return somme;
}

/* Grains de poussière flous et quelques longues rayures, visibles sous tous les
   éclairages. 'pas' : taille d'un pixel dans le repère de p. */
float poussiere(vec2 p, float pas) {
    float somme = 0.0;
    for (int i = 0; i < 3; ++i) {
        float echelle = 18.0 + 11.0 * float(i);
        vec2  g = p * echelle + 41.7 * float(i);
        vec3  h = germe(vec3(floor(g), 50.0 + float(i)));
        /* Un grain toutes les quatre cases. Rayon de 1 à 3 mm, jamais sous le pixel. */
        float rayon = max(mix(0.001, 0.003, h.x * h.x), 0.9 * pas) * echelle;
        float d     = length(fract(g) - 0.5 - 0.7 * (h.yz - 0.5));
        somme += step(0.75, fract(h.x * 7.0)) * (1.0 - smoothstep(0.2 * rayon, rayon, d))
               * (0.4 + 0.6 * h.y);
    }
    for (int i = 0; i < 2; ++i) {
        float echelle = 4.0 + 2.7 * float(i);
        vec2  g = p * echelle + 23.1 * float(i);
        vec3  h = germe(vec3(floor(g), 70.0 + float(i)));
        vec2  f = fract(g) - 0.5 - 0.3 * (h.yz - 0.5);
        vec2  d = vec2(cos(3.14159 * h.x), sin(3.14159 * h.x));
        float s = dot(f, d);
        float larg = abs(dot(f, vec2(-d.y, d.x)) + 0.6 * (h.z - 0.5) * s * s);
        somme += 0.6 * (1.0 - smoothstep(0.0, 1.2 * pas * echelle, larg))
               * (1.0 - smoothstep(0.05, 0.35, abs(s)));
    }
    return min(somme, 1.0);
}
#endif

/* Plexiglas de la verrière : teinte plus dense le long des montants, éclat du
   soleil sur la courbure. Rend la couleur et son opacité. */
vec4 plexiglas(vec3 viewDir, vec3 n, vec3 lightDir, float nuit, float ombre) {
    /* Joint sombre au ras du montant, puis teinte qui se dilue vers le centre. */
    float joint  = 1.0 - smoothstep(0.004, 0.014, v_bord);
    float teinte = 0.06 + 0.26 * exp(-v_bord / 0.06) + 0.25 * joint;
    vec3  couleur = mix(vec3(0.42, 0.62, 0.60), vec3(0.05, 0.08, 0.08), joint) * nuit;

    float face  = max(dot(lightDir, -viewDir), 0.0);
    float trait = 0.0;
#if RAYURES
    /* Repère du verre, collé au modèle : les rayures ne glissent pas en vol. */
    mat3  versModele = transpose(mat3(u_model));
    vec3  soleil = versModele * lightDir;
    vec3  regard = versModele * -viewDir;
    vec3  q= normalize(v_pos - vec3(-3.6, -0.2, 0.0));
    vec3  eu = normalize(vec3(-q.z, 0.0, q.x));
    vec3  ev = cross(q, eu);
    vec2  p = vec2(atan(q.z, -q.x), asin(clamp(q.y, -1.0, 1.0)));
    vec3  ecart = soleil - regard * dot(soleil, regard);
    vec2  t = vec2(dot(ecart, eu), dot(ecart, ev));
    t /= max(length(t), 1e-3);

    /* Coûteuses : calculées seulement du côté du soleil. fwidth reste hors du test. */
    float pas    = max(fwidth(p.x), fwidth(p.y));
    float allume = smoothstep(0.55, 0.98, face) * u_isDay;
    /* Du dehors, un trait d'un pixel couvre des centimètres : la verrière paraît givrée. */
    bool  poste  = u_vitrage == 2;
    trait = poste && allume > 0.01 ? rayures(p, t, pas) * allume : 0.0;
    /* Assez claire pour se détacher aussi devant le ciel pâle de l'horizon. */
    float grain = poste ? 0.28 * poussiere(p, pas) : 0.0;
    teinte  = mix(teinte, 1.0, grain);
    couleur = mix(couleur, vec3(0.88, 0.90, 0.88) * nuit, grain / teinte);
#endif

    float voile = 0.10 * pow(face, 6.0) + 0.16 * pow(face, 40.0);

    /* Éclat : la normale est tournée vers l'oeil, des deux côtés du verre. */
    vec3  nn     = dot(n, viewDir) < 0.0 ? -n : n;
    float miroir = max(dot(reflect(-viewDir, nn), lightDir), 0.0);
    float eclat  = 0.75 * pow(miroir, 700.0) + 0.16 * pow(miroir, 40.0);

    float lumiere = clamp(0.30 * trait + voile + eclat, 0.0, 0.9) * u_isDay * (1.0 - ombre);
    float a = mix(teinte, 1.0, lumiere);
    return vec4(mix(couleur, vec3(1.0, 0.97, 0.90), lumiere / max(a, 1e-3)), a);
}

#include "ombre_relief.glsl"

void main() {
    vec4 albedo = texture(u_texture, v_uv);

    /* Demi-Lambert : adoucit l'ombre sans aplatir le relief. */
    vec3  n       = normalize(v_normal);
    if (u_hasRelief != 0) {
        n = relief(n, v_worldPos, v_uv);
    }
    vec3  viewDir = normalize(u_camPos - v_worldPos);
    /* Tenue vue par l'envers (rabat du col, vu du poste) : sans cela, noire. */
    if (u_mat > 0.9) {
        n -= 2.0 * min(dot(n, viewDir), 0.0) * viewDir;
    }
    float diffuse = dot(n, normalize(u_lightDir)) * 0.5 + 0.5;

    /* Lumière d'appoint depuis la caméra : éclaire ce que l'on regarde (par
       exemple la planche de bord, à l'intérieur, dans l'ombre de la cellule). */
    float headlight = max(dot(n, viewDir), 0.0);

    /* La nuit, même chute que le terrain (NUIT dans terrain.frag). Le phare de
       caméra (headlight) reste entier de près, pour lire la cabine ; vu du
       dehors il faisait luire l'appareil comme un néon. */
    float nuit  = mix(0.18, 1.0, u_isDay);
    float pres  = 1.0 - smoothstep(3.0, 6.0, distance(u_camPos, v_worldPos));
    float phare = mix(0.18, 0.45, max(u_isDay, pres));
    float light = (0.40 + 0.45 * diffuse) * nuit + phare * headlight;
    /* Ombre d'une montagne, ou de l'appareil sur un hélipad. */
    float ombre = max(ombreHelico(v_worldPos), ombreRelief(v_worldPos));
    /* Cadrans et leurs lampes : moins assombris, pour rester lisibles. */
    float planche = u_planche;
    for (int i = 0; i < u_nbFaces; ++i) {
        planche = max(planche, step(distance(v_pos, u_faces[i].xyz), u_faces[i].w));
    }
    light      *= 1.0 - mix(0.50, 0.20, planche) * ombre;

    /* Reflets : la tôle peinte renvoie le soleil en un éclat serré (Blinn-Phong) et
       le ciel et le sol sur ses bords, là où le regard rase la surface. Sans ces deux termes,
       la cellule rend comme du plastique mat quelle que soit la finesse du maillage.
       L'éclat du soleil est coupé du côté à l'ombre, que le demi-Lambert éclaire
       encore, et s'éteint avec le soleil ; le reflet du ciel suit la nuit
       (sinon la tôle gardait un éclat blanc sous un soleil couché). */
    vec3  lightDir = normalize(u_lightDir);
    vec3  halfDir  = normalize(lightDir + viewDir);
    float lit      = clamp(dot(n, lightDir) * 4.0, 0.0, 1.0);
    float soleil   = pow(max(dot(n, halfDir), 0.0), 32.0) * 0.60 * lit * u_isDay * (1.0 - ombre);
    /* Reflet du ciel et du sol (Schlick, F0 de la peinture) : la tôle renvoie
       ce qu'elle a en face, bleu du zénith sur le dos, terre sous le ventre. */
    vec3  r        = reflect(-viewDir, n);
    /* Sans le halo du soleil : sur une pale noire à facettes, il peint chaque
       facette d'un gris différent. Plafonné en rasant : un liséré trop vif
       cerne les bords (planche de bord en vue cockpit) et crénelle. La
       planche, mate, en reçoit à peine. */
    vec3  reflet   = ciel(r, lightDir, 0.0);
    float fresnel  = 0.16 * pow(1.0 - max(dot(n, viewDir), 0.0), 5.0);
    fresnel       *= 1.0 - 0.8 * u_planche;
    soleil        *= 1.0 - u_mat;
    fresnel       *= 1.0 - u_mat;

    vec3  color = albedo.rgb * min(light, 1.2) + vec3(soleil) + reflet * fresnel;
    /* Feux de pad : chacun pose un petit halo vert sur la dalle autour de lui. */
    for (int i = 0; i < u_nbFeux; ++i) {
        float d = distance(v_worldPos, u_feux[i]) / FEU_RAYON;
        color += albedo.rgb * FEU_VERT * exp(-d * d) * 0.6;
    }
    color += albedo.rgb * vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, n);
    /* Lampes de planche : lumière rouge tombant du haut sur les cadrans. Multipliée
       par l'albédo, elle fait ressortir chiffres et aiguilles et laisse le fond noir. */
    color += albedo.rgb * PLANCHE * u_nuitPlanche * planche * (0.6 + 0.4 * max(n.y, 0.0));
    /* Voyant allumé : sa couleur propre, quel que soit l'éclairage. */
    color = mix(color, albedo.rgb, u_emissif);
    float alpha = albedo.a * u_opacity;

    /*
     * Verrière : une vitre vue de face est presque invisible, au point de sembler
     * absente. On ajoute un reflet de Fresnel (plus fort aux angles rasants) qui
     * éclaircit et opacifie les bords : la cabine se lit alors comme du verre
     * depuis l'intérieur, sans assombrir la vue de face. abs() rend l'effet
     * identique des deux côtés de la vitre.
     */
    if (u_glass == 1) {
        float fresnel = pow(1.0 - abs(dot(n, viewDir)), 3.0);
        /* Seul le ciel se reflète : le disque flou du rotor passe aussi par
           ici (opacité < 1) et, vu de côté, renverrait le sol en taches
           sombres. Vers le bas on garde la teinte pâle d'avant. */
        vec3 teinte = mix(vec3(0.85, 0.90, 0.95) * nuit, ciel(r, lightDir, 1.0 - ombre) * 1.1,
                          smoothstep(0.0, 0.25, r.y));
        teinte *= 1.0 - 0.5 * ombre;
        color = mix(color, teinte, fresnel * 0.6);
        alpha = clamp(alpha + fresnel * 0.5, 0.0, 1.0);

        if (u_vitrage != 0) {
            /* Le bord teinté s'assombrit aussi à l'ombre, sinon il luit comme un néon. */
            vec4 verre = plexiglas(viewDir, n, lightDir, nuit * (1.0 - 0.6 * ombre), ombre);
            alpha = mix(alpha, 1.0, verre.a);
            color = mix(color, verre.rgb, verre.a / max(alpha, 1e-3));
        }

        /* Verrière fêlée (mode zombie). Le trait opacifie le verre en plus de
           l'éclaircir, sinon il disparaît contre un ciel clair. Dessiné avec la
           pièce vitrée, il est masqué par le tableau de bord comme le reste. */
        if (u_damage > 0.0) {
            float trait = fissures(v_pos, u_damage);
            /* Le trait suit la nuit : blanc éclatant en plein jour, gris la nuit
               (sinon il éblouit sous un ciel noir). */
            color = mix(color, vec3(0.92, 0.95, 1.00) * mix(0.22, 1.0, nuit), trait);
            alpha = clamp(alpha + trait * 0.7, 0.0, 1.0);
        }
    }

    frag_color = vec4(color, alpha);
}

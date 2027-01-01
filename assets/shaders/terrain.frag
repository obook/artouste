#version 410 core

/*
 * terrain.frag
 * Drape l'orthophoto réelle sur le relief : couleur lue dans la texture,
 * éclairage de Lambert adouci (pour faire ressortir les pentes), puis brume
 * vers l'horizon qui fait fondre le lointain dans la couleur du ciel. La brume
 * masque aussi le bord du terrain et le plan de coupe lointain de la caméra.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec3 v_normal;
in vec2 v_uv;
in vec3 v_worldPos;

out vec4 frag_color;

/* Liserets de diagnostic (clé "relief_debug") : largeur au sol des traits qui
   marquent les frontières de la fenêtre de relief, en mètres. Zéro les éteint.
   Le reste du terrain garde ses couleurs, ce qui rend le mode utilisable en vol
   réel. */
uniform float u_reliefLiseret;
uniform vec2  u_reliefDemiNoyau;   /* demi-côtés (x, z) du noyau */
uniform vec2  u_reliefDemiAnneau;  /* idem pour l'anneau */
uniform vec2  u_reliefCentre;      /* centre calé : il porte les deux contours */
uniform vec2  u_reliefOeil;        /* position continue : elle porte les cercles */
uniform vec2  u_reliefFondu;       /* début et fin du fondu, en distance à l'oeil */

uniform sampler2D u_texture;
uniform sampler2D u_detail;     /* grain rocheux tuilable, unité 1 */
/* Tuiles d'orthophoto fine : deux niveaux au plus, du plus large au plus serré
   (voir render/tuiles/Fenetre.hpp). Le niveau large couvre l'emprise de la
   carte, le niveau serré n'existe qu'aux abords des aires de poser, là où l'on
   descend assez bas pour que la finesse du large ne suffise plus. */
uniform sampler2D u_fine;        /* fenêtre du niveau large, unité 2 */
uniform sampler2D u_fineMasque;  /* résidence par tuile, unité 3 */
uniform vec2      u_fineAncre;   /* coin nord-ouest de la grille (monde) */
uniform float     u_fineTailleM; /* côté de la fenêtre au sol : période du tore */
uniform float     u_fineMPP;     /* finesse des tuiles (m au sol par pixel) */
uniform float     u_finePlein;   /* distance jusqu'où le détail est plein (m) */
uniform float     u_fineFondu;   /* distance où le détail a disparu (m) */
uniform sampler2D u_serre;        /* idem pour le niveau serré, unités 4 et 5 */
uniform sampler2D u_serreMasque;
uniform vec2      u_serreAncre;
uniform float     u_serreTailleM;
uniform float     u_serreMPP;
uniform float     u_serrePlein;
uniform float     u_serreFondu;
uniform vec3      u_lightDir;   /* direction VERS la lumière, déjà normalisée */
uniform vec3      u_seaColor;   /* couleur du plan de mer, pour fondre le bord */
uniform float     u_time;       /* secondes écoulées : le clapot de l'eau dérive */
uniform float     u_isDay;      /* 1 en plein jour, 0 soleil couché (ApplicationRender.cpp) */
const float       NUIT = 0.18;  /* part de l'éclairage qui reste la nuit (lune) */
uniform sampler2D u_eau;        /* masque d'eau de la carte (eau.png), unité 8 */
uniform float     u_merMasque;  /* 1 si la carte a la mer et son masque : les fleuves des autres gardent leur couleur */
uniform float     u_eauActif;   /* 1 si la carte a son masque, 0 sinon, -1 sur un tablier (pas de reflet) */
uniform sampler2D u_lampes;     /* halo des lampadaires au sol (lampadaires.png), unité 9 */
uniform float     u_lampesNuit;  /* 0 le jour ou sans masque, 1 la nuit tombée */
const vec3        SODIUM = vec3(0.98, 0.63, 0.27); /* orangé des photos aériennes, même teinte que lampadaires.vert */
uniform vec3      u_camPos;     /* position de la caméra (pour la distance de brume) */
uniform vec3      u_spotPos;    /* projecteur d'appareil : origine, repère de rendu */
uniform vec3      u_spotDir;    /* sens du faisceau, normalisé */
uniform float     u_spotOn;     /* 0 éteint, jusqu'à 1 la nuit */
uniform vec3      u_fogColor;   /* teinte de l'horizon vers laquelle on fond */
uniform float     u_fogStart;   /* distance où la brume commence (m) */
uniform float     u_fogEnd;     /* distance où tout est noyé dans la brume (m) */
uniform vec2      u_originXZ;   /* origine de rendu : reconstitue le monde absolu */
/* Emprise de la carte et passe en cours, pour borner la fenêtre de relief (voir
   le début de main). Mêmes uniformes que terrain.vert, qui les pose déjà. */
uniform bool      u_reliefActif;
uniform bool      u_profondeurSeule; /* passe de profondeur du relief : aucune couleur à calculer */
uniform vec2      u_carteCoin;    /* coin nord-ouest de l'emprise, monde */
uniform vec2      u_carteTailleM; /* emprise au sol (largeur, hauteur) */
uniform float     u_orthoMPP;   /* finesse de l'orthophoto (m au sol par pixel) */

/* Sonde de mise au point (ARTOUSTE_DEBUG_SONDE) : 3 écrit l'altitude du sol au
   lieu de sa couleur. À retirer. */
uniform int       u_sonde;

/* Vrai sur le CONTOUR d'un rectangle centré, à demi-largeur près. Un rectangle
   et non un carré : les deux pas de la grille diffèrent de quelques pour cent,
   et un contour carré manquerait la frontière de plusieurs dizaines de mètres
   sur une grille de deux kilomètres. */
bool surLeContour(vec2 ecart, vec2 demis, float demi) {
    return (abs(ecart.x - demis.x) < demi && ecart.y < demis.y + demi) ||
           (abs(ecart.y - demis.y) < demi && ecart.x < demis.x + demi);
}

/* Pose un niveau de tuiles sur la couleur du sol et renvoie la part réellement
   appliquée (0 = couleur inchangée).

   La fenêtre est un tore : les coordonnées monde s'y ramènent par une simple
   division par sa période, la répétition de la texture faisant le reste (voir
   render/tuiles/Fenetre.hpp). On ne prend surtout pas le reste fractionnaire
   soi-même : la discontinuité qu'il introduirait ferait exploser les dérivées
   des coordonnées, et le GPU choisirait le niveau de réduction le plus
   grossier, traçant une couture floue le long de la couture du tore.

   Le masque de résidence dit, emplacement par emplacement, si la tuile attendue
   est bien arrivée : sans lui on afficherait des blocs vides, ou la tuile d'un
   autre bout de la carte. Une période nulle éteint le niveau, ce qui est le cas
   normal d'une carte sans tuiles : repli sans danger. */
float poserTuiles(sampler2D tuiles, sampler2D masque, vec2 monde, vec2 dmx, vec2 dmy,
                  vec2 ancre, float tailleM, float plein, float fondu, float dist,
                  inout vec3 couleur) {
    /* Au-delà du fondu la part est nulle : inutile de lire les textures. */
    if (tailleM <= 0.0 || dist >= fondu) {
        return 0.0;
    }
    vec2  uv   = (monde - ancre) / tailleM;
    vec2  dx   = dmx / tailleM;
    vec2  dy   = dmy / tailleM;
    float part = textureGrad(masque, uv, dx, dy).r * (1.0 - smoothstep(plein, fondu, dist));
    vec3  tuile = textureGrad(tuiles, uv, dx, dy).rgb;
    /* Au large, la photo IGN s'arrête et la tuile est blanche au-delà. On garde le
       socle quand il montre de l'eau : lui a été nettoyé. L'écume y est déjà. Le
       blanc se juge sur une moyenne de 12 m : au pixel, la limite gardait un filet
       clair, ou bien il fallait un seuil si bas que les bateaux disparaissaient.
       4 est le dernier niveau de réduction de la fenêtre (NIVEAUX_FENETRE). */
    vec3  autour = textureLod(tuiles, uv, 4.0).rgb;
    float blanc  = smoothstep(0.30, 0.50, min(autour.r, min(autour.g, autour.b)));
    float mer   = (1.0 - smoothstep(0.22, 0.40, couleur.r))
                * smoothstep(0.0, 0.03, couleur.b - couleur.r); /* mer d'Arcachon : 0,035 */
    part     *= 1.0 - blanc * mer;
    /* Au-delà de la frontière espagnole, même blanc sur une tuile à cheval. Rien ne
       distingue ici le socle, d'où un seuil de blanc pur, que la neige n'atteint
       guère. On sonde à 18 m autour pour couvrir aussi le liseré de la limite. */
    if (min(autour.r, min(autour.g, autour.b)) > 0.25) {
        vec2  pas = 24.0 / vec2(textureSize(tuiles, 0));
        float pur = min(autour.r, min(autour.g, autour.b));
        for (int i = 0; i < 4; ++i) {
            vec2 cote = vec2((i & 1) == 0 ? -1.0 : 1.0, i < 2 ? -1.0 : 1.0);
            vec3 v    = textureLod(tuiles, uv + cote * pas, 4.0).rgb;
            pur       = max(pur, min(v.r, min(v.g, v.b)));
        }
        part *= 1.0 - smoothstep(0.93, 0.98, pur);
    }
    couleur    = mix(couleur, tuile, part);
    return part;
}

/* Couleur de la photo en un point du sol : orthophoto d'ensemble, puis les deux
   niveaux de tuiles par-dessus, du plus large au plus serré. Les dérivées écran
   (de l'UV de la carte et du point monde) sont passées au lieu d'être laissées
   au GPU : effacerTabliers lit la photo ailleurs que sous le fragment, dans une
   branche que tous les fragments ne prennent pas, où le GPU ne sait pas les
   calculer. Ce sont celles du fragment, la lecture n'étant que décalée. */
vec3 photo(vec2 uv, vec2 monde, vec2 duvx, vec2 duvy, vec2 dmx, vec2 dmy, float dist,
           out float fine, out float serre) {
    vec3 couleur = textureGrad(u_texture, uv, duvx, duvy).rgb;
    fine  = poserTuiles(u_fine, u_fineMasque, monde, dmx, dmy, u_fineAncre,
                        u_fineTailleM, u_finePlein, u_fineFondu, dist, couleur);
    serre = poserTuiles(u_serre, u_serreMasque, monde, dmx, dmy, u_serreAncre,
                        u_serreTailleM, u_serrePlein, u_serreFondu, dist, couleur);
    return couleur;
}

/* Ouvrages d'art proches de l'appareil (Buildings::tabliersProches). Le relief
   est le sol nu : sous un tablier, la photo montre encore le pont, peint au
   fond du lit. Vu de biais ou en passant dessous, on le voyait deux fois.

   On y remplace la photo par celle prise de part et d'autre du tablier, au
   même endroit le long de l'axe, fondue d'un bord à l'autre : le fleuve ou la
   route du dessous se prolonge. La passe des chaussées met u_nbTabliers à 0,
   le tablier garde donc la photo du pont. */
const int   TABLIERS_MAX    = 64;   /* MÊME valeur que TABLIERS_EFFACES_MAX (BuildingsGeometrie.hpp) */
/* La photo se lit à ce recul du bord effacé. À 1 m, on tombait sur les
   avant-becs des piles du Pont Neuf de Toulouse, qui débordent de 6 à 8 m, et
   sur l'ombre du pont : la bande effacée en sortait striée. */
const float TABLIER_RECUL_M = 6.0;
const float TABLIER_ETALEMENT_M = 3.0;  /* écart des lectures le long de l'axe */
const float TABLIER_PAS_M   = 2.0;  /* pas pour sortir d'un tablier voisin */
const int   TABLIER_PAS_MAX = 8;
uniform int   u_nbTabliers;
uniform vec4  u_tablier[TABLIERS_MAX];      /* axe : a.x, a.z, b.x, b.z (monde) */
/* Demi-largeurs effacées (m), à gauche (x) et à droite (y) de a vers b. */
uniform vec2  u_tablierDemi[TABLIERS_MAX];

/* Enfoncement du point p sous le tablier k, en mètres : distance au bord le plus
   proche, négative au-dehors. s reçoit l'écart signé à l'axe, positif à droite
   (la perpendiculaire (-ab.y, ab.x) pointe à droite dans ce repère, Z au sud). */
float enfoncement(int k, vec2 p, out float s) {
    vec2  a  = u_tablier[k].xy;
    vec2  ab = u_tablier[k].zw - a;
    float l2 = max(dot(ab, ab), 1e-6);
    float t  = dot(p - a, ab) / l2;
    s        = dot(p - a, vec2(-ab.y, ab.x)) * inversesqrt(l2);
    if (t < 0.0 || t > 1.0) {
        return -1.0;
    }
    return min(u_tablierDemi[k].y - s, u_tablierDemi[k].x + s);
}

/* Vrai si le point est sous l'un des tabliers reçus. */
bool sousUnTablier(vec2 p) {
    float s;
    for (int k = 0; k < u_nbTabliers; ++k) {
        if (enfoncement(k, p, s) > 0.0) {
            return true;
        }
    }
    return false;
}

/* Distance à l'axe, depuis q et dans la direction dir, du premier point hors de
   tout tablier. Un pont est souvent rendu en tronçons parallèles, chaussée et
   trottoir : lu juste au bord de l'un, on retombait sur l'autre, et c'était
   encore le pont qu'on recopiait sur l'eau. */
float horsDesTabliers(vec2 q, vec2 dir, float depart) {
    float d = depart;
    for (int essai = 0; essai < TABLIER_PAS_MAX && sousUnTablier(q + dir * d); ++essai) {
        d += TABLIER_PAS_M;
    }
    return d;
}

void effacerTabliers(vec2 uv, vec2 monde, vec2 duvx, vec2 duvy, vec2 dmx, vec2 dmy,
                     float dist, inout vec3 couleur, inout float fine, inout float serre) {
    /* Le tablier sous lequel le fragment est le plus enfoncé. Prendre le premier
       venu ne suffit pas : sous un pont en deux tronçons, le bord de l'un tombe
       au milieu de l'autre, et le fondu du bord y laissait revoir la photo du
       pont, marquage central compris. */
    int   k       = -1;
    float enfonce = 0.0;
    float s       = 0.0;
    for (int i = 0; i < u_nbTabliers; ++i) {
        float si;
        float e = enfoncement(i, monde, si);
        if (e > enfonce) {
            enfonce = e;
            k       = i;
            s       = si;
        }
    }
    if (k < 0) {
        return;
    }

    vec2 a = u_tablier[k].xy;
    vec2 u = normalize(u_tablier[k].zw - a);   /* le long de l'axe */
    vec2 n = vec2(-u.y, u.x);                  /* en travers, vers la droite */

    /* Pied du fragment sur l'axe, les deux points lus de part et d'autre (A à
       droite, B à gauche), puis le trajet du fragment à chacun. */
    vec2  q     = monde - n * s;
    float dA    = horsDesTabliers(q, n, u_tablierDemi[k].y + TABLIER_RECUL_M);
    float dB    = horsDesTabliers(q, -n, u_tablierDemi[k].x + TABLIER_RECUL_M);
    vec2  versA = n * (dA - s);
    vec2  versB = -n * (dB + s);

    /* Trois lectures de chaque côté, étalées le long de l'axe et moyennées :
       une seule recopiait en travers de la bande tout détail qui s'y trouvait
       (pile, ponton), en longues stries. En UV de carte, V est inversée : la
       rangée 0 est au nord. */
    vec3  cA = vec3(0.0), cB = vec3(0.0);
    float fineA = 0.0, serreA = 0.0, fineB = 0.0, serreB = 0.0;
    for (int e = -1; e <= 1; ++e) {
        vec2  vA = versA + u * (TABLIER_ETALEMENT_M * float(e));
        vec2  vB = versB + u * (TABLIER_ETALEMENT_M * float(e));
        float f1, s1, f2, s2;
        cA += photo(uv + vec2(vA.x, -vA.y) / u_carteTailleM, monde + vA,
                    duvx, duvy, dmx, dmy, dist, f1, s1);
        cB += photo(uv + vec2(vB.x, -vB.y) / u_carteTailleM, monde + vB,
                    duvx, duvy, dmx, dmy, dist, f2, s2);
        fineA += f1; serreA += s1; fineB += f2; serreB += s2;
    }

    float w = (s + dB) / (dA + dB);   /* 0 au point B, 1 au point A */
    /* Fondu sur le dernier mètre avant le bord : une coupure franche y traçait
       un liseré, la photo ne changeant pas d'un coup. */
    float f = smoothstep(0.0, 1.0, enfonce);
    couleur = mix(couleur, mix(cB, cA, w) / 3.0, f);
    fine    = mix(fine, mix(fineB, fineA, w) / 3.0, f);
    serre   = mix(serre, mix(serreB, serreA, w) / 3.0, f);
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

#include "ombre_relief.glsl"
#include "eau.glsl"

/* Part d'eau de la carte autour d'un point, moyennée sur 2^niveau texels du
   masque. Bornée à la carte : la texture se répète et ramènerait l'autre bord. */
float partEau(vec2 uv, float niveau) {
    vec2 marge = 0.5 * exp2(niveau) / vec2(textureSize(u_eau, 0));
    return textureLod(u_eau, clamp(uv, marge, 1.0 - marge), niveau).r;
}

/* Distances vers l'ouest (m) où l'on cherche une terre. Serrées au début : une
   bande de 300 m suffit à abriter un port. */
const float AMONT_M[7] = float[](150.0, 350.0, 650.0, 1100.0, 1900.0, 3200.0, 5500.0);

/* 1 si la houle, qui vient de l'ouest, arrive jusqu'ici, 0 derrière une terre
   (bassin d'Arcachon) ou dans un chenal étroit (port de Capbreton). */
float exposition(vec2 uv) {
    float libre = 1.0;
    for (int i = 0; i < 7 && libre > 0.4; ++i) {
        vec2 amont = uv - vec2(AMONT_M[i] / u_carteTailleM.x, 0.0);
        if (amont.x < 0.0) {
            break;
        }
        libre = min(libre, partEau(amont, 4.0));
    }
    return smoothstep(0.4, 0.9, libre);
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

/* Neige : blanche partout au-dessus de u_neige, sauf dans les fortes pentes où
   la photo du rocher reste visible. */
uniform float u_neige;   /* altitude de la limite (m), négative : pas de neige */

float partNeige(vec3 n, vec2 monde) {
    if (u_neige < 0.0 || v_worldPos.y < u_neige - 330.0) {
        return 0.0;
    }
    /* Bruit à trois échelles, autour de zéro : il casse les limites. */
    float bruit = texture(u_detail, monde / 700.0).r + texture(u_detail, monde / 170.0).r
                + 0.6 * texture(u_detail, monde / 40.0).r - 1.3;
    float haut  = smoothstep(-120.0, 120.0, v_worldPos.y - u_neige + 160.0 * bruit);
    /* La neige tient mieux en altitude et sur les faces nord (-Z). Le rocher sort
       vers 40 à 50 degrés en bas, 50 à 60 sur les sommets. */
    float tenue = 0.15 * smoothstep(1700.0, 2700.0, v_worldPos.y) - 0.08 * n.z;
    float raide = smoothstep(0.23, 0.36, 1.0 - n.y + 0.12 * bruit - tenue);
    return haut * (1.0 - raide);
}

/* Eau des lacs, que la neige ne couvre pas. Le masque est à 10 m par pixel : son
   bord est affiné avec la photo, où l'eau est sombre. */
float partLac(vec3 ortho) {
    float autour = textureLod(u_eau, v_uv, 3.0).r;
    float sombre = 1.0 - smoothstep(0.20, 0.32, dot(ortho, vec3(0.30, 0.59, 0.11)));
    return step(0.0, u_eauActif) * smoothstep(0.02, 0.25, autour)
         * max(sombre, smoothstep(0.6, 0.95, autour));
}

/* Couleur éclairée de la neige : bleue à l'ombre, blanc chaud au soleil. */
vec3 couleurNeige(vec3 n, vec3 ortho, float ombre, float montagne) {
    /* À l'ombre d'une montagne, la neige garde le bleu du ciel. */
    float soleil = pow(max(dot(n, normalize(u_lightDir)), 0.0), 0.8) * (1.0 - montagne);
    /* Le plein soleil reste sous 0,9 : plus haut, les pentes claires se confondent. */
    vec3  jour   = mix(vec3(0.40, 0.47, 0.56), vec3(0.88, 0.87, 0.83), soleil);
    /* Un peu du clair-obscur de la photo, pour les détails que le relief n'a pas. */
    float photo  = clamp(dot(ortho, vec3(0.30, 0.59, 0.11)) / 0.42, 0.55, 1.15);
    jour        *= mix(1.0, photo, 0.30);
    return jour * (1.0 - 0.5 * ombre) * mix(NUIT, 1.0, u_isDay);
}

void main() {
    /* La grille de la fenêtre de relief est un carré centré sur l'appareil :
       près d'un bord de carte, elle DÉBORDE de l'emprise. Les textures de la
       carte étant en répétition, elle y dessinerait le relief et l'orthophoto
       de l'autre côté, ce qui se voit en vol comme une chute du sol puis une
       image répétée (constaté sur dax le 18/08/2026). On n'écrit donc rien
       au-delà du bord : un fragment écarté ne marque pas non plus le pochoir, et
       le maillage d'ensemble ne va pas plus loin, si bien qu'il reste le ciel,
       comme avant la fenêtre. Le maillage d'ensemble, lui, tient dans l'emprise
       et n'est pas concerné. */
    if (u_reliefActif) {
        vec2 dedans = (v_worldPos.xz + u_originXZ - u_carteCoin) / u_carteTailleM;
        if (any(lessThan(dedans, vec2(0.0))) || any(greaterThan(dedans, vec2(1.0)))) {
            discard;
        }
    }

    if (u_profondeurSeule) {
        frag_color = vec4(0.0);
        return;
    }

    if (u_sonde == 3 || u_sonde == 4) {
        /* 3 : altitude du sol. 4 : distance à la caméra. En centimètres sur
           24 bits. La 4 dit si deux rendus qui divergent montrent le même
           morceau de terrain ou deux morceaux différents. */
        float v = (u_sonde == 3) ? clamp((v_worldPos.y + 1000.0) * 100.0, 0.0, 16777215.0)
                                 : clamp(length(u_camPos - v_worldPos) * 100.0, 0.0, 16777215.0);
        frag_color = vec4(floor(v / 65536.0) / 255.0,
                          floor(mod(v, 65536.0) / 256.0) / 255.0,
                          floor(mod(v, 256.0)) / 255.0, 1.0);
        return;
    }

    float dist  = length(u_camPos - v_worldPos);
    vec2  monde = v_worldPos.xz + u_originXZ;

    /* Dérivées écran pour toutes les lectures de la photo (voir photo), prises
       ici, avant tout retour anticipé : là, tous les fragments passent. */
    vec2 duvx = dFdx(v_uv);
    vec2 duvy = dFdy(v_uv);
    vec2 dmx  = dFdx(monde);
    vec2 dmy  = dFdy(monde);

    /* Liserets des frontières : le contour du noyau et celui de l'anneau autour
       du centre calé, les deux cercles du fondu autour de l'oeil. Tracés avant
       tout le reste, ils priment sur la couleur du sol. */
    if (u_reliefLiseret > 0.0) {
        vec2  ecart = abs(monde - u_reliefCentre);
        float rayon = distance(monde, u_reliefOeil);
        float demi  = 0.5 * u_reliefLiseret;
        if (surLeContour(ecart, u_reliefDemiNoyau, demi)) {
            frag_color = vec4(1.0, 0.0, 1.0, 1.0);   /* noyau : magenta */
            return;
        }
        if (surLeContour(ecart, u_reliefDemiAnneau, demi)) {
            frag_color = vec4(0.0, 1.0, 1.0, 1.0);   /* anneau : cyan */
            return;
        }
        if (abs(rayon - u_reliefFondu.x) < demi) {
            frag_color = vec4(1.0, 0.45, 0.0, 1.0);  /* début du fondu : orange */
            return;
        }
        if (abs(rayon - u_reliefFondu.y) < demi) {
            frag_color = vec4(1.0, 1.0, 0.0, 1.0);   /* fin du fondu : jaune */
            return;
        }
    }

    /* La photo sous ce fragment, tuiles comprises, débarrassée du pont qu'un
       tablier porte au-dessus. */
    float fine, serre;
    vec3  ortho = photo(v_uv, monde, duvx, duvy, dmx, dmy, dist, fine, serre);
    effacerTabliers(v_uv, monde, duvx, duvy, dmx, dmy, dist, ortho, fine, serre);

    /* Finesse effective sous ce fragment : celle du niveau qui s'y applique
       réellement, l'orthophoto d'ensemble à défaut. C'est elle, et non la seule
       orthophoto, qui doit doser le grain de synthèse plus bas. */
    float finesse = mix(mix(u_orthoMPP, u_fineMPP, fine), u_serreMPP, serre);

    /* Grain rocheux de près : une texture de détail tuilée, échantillonnée en
       coordonnées MONDE ABSOLUES (v_worldPos est relatif à l'origine de rendu
       flottante : sans u_originXZ le motif glisserait à chaque rebasage), à
       DEUX échelles (tuiles de 1,5 m et 11 m) : la grande module la petite et
       casse la répétition, qui rayait les pentes en velours côtelé avec une
       seule tuile. Force = pente x proximité : plein sur les faces raides
       (> ~30 degrés), plancher discret partout pour casser l'aplat de
       l'ortho ; fondu éteint dès 1200 m, car au-delà la tuile de 11 m ne
       couvre plus que quelques pixels et sa répétition quadrillait les
       versants d'en face, alors que l'ortho seule y suffit largement.
       La modulation se fait autour de 1 : les couleurs IGN restent. */
    vec3  n      = normalize(v_normal);
    float detail = 0.6 * texture(u_detail, monde / 1.5).r
                 + 0.4 * texture(u_detail, monde / 11.0).r;
    float pente  = smoothstep(0.08, 0.30, 1.0 - n.y);
    /* Plancher du grain sur le PLAT : il n'existe que pour casser l'aplat d'une
       orthophoto qui n'a pas de détail propre à montrer de près. Sous ~0,3 m/px
       (dax, dax-arene) la photo a son vrai grain et le motif de synthèse ne
       compense plus rien : il pose au contraire un tissage régulier de 1,5 m,
       très visible sur une surface uniforme comme une plage vue de 30 m. On
       l'efface donc là, et seulement là.

       Le seuil a d'abord été posé à 0,8 m/px, ce qui éteignait aussi le grain
       sur les jeux de tuiles à 0,75 puis 0,50 : une plage de sable nu y devenait
       plus lisse en HR qu'en LR, faute de tout relief à montrer. La rampe part
       donc maintenant de 0,30 et n'atteint son plein qu'à 1 m/px.

       Le grain reste plein sur les fortes pentes, où il sert toujours, et sur
       les cartes larges restées grossières. Le dosage suit la finesse EFFECTIVE
       (tuiles comprises), sans quoi une carte large gardée grossière au loin
       poserait encore son tissage sur le sol fin juste sous l'appareil.
       u_orthoMPP vaut 0 si l'uniforme n'est pas fourni, ce qui éteint le
       plancher : repli sans danger. */
    float plancher = 0.15 * smoothstep(0.30, 1.00, finesse);
    float force  = mix(plancher, smoothstep(0.30, 1.00, finesse), pente)
                 * (1.0 - smoothstep(300.0, 1200.0, dist));
    vec3  albedo = ortho * mix(1.0, 0.72 + 0.56 * detail, force);

    /* Demi-Lambert : la lumière sculpte le relief sans plonger les versants à
       l'ombre dans le noir total. */
    float diffuse = dot(n, normalize(u_lightDir)) * 0.5 + 0.5;
    /* À l'ombre d'une montagne ou de l'appareil, le sol perd la part directe du soleil. */
    float helico      = ombreHelico(v_worldPos);
    float montagne    = ombreRelief(v_worldPos);
    float ombreNeige  = montagne;
    /* La photo a ses propres ombres, déjà deux fois plus sombres que le sol au soleil :
       on n'y ajoute presque rien, sinon on voit deux ombres. Clarté lue sur la photo
       floue (30 m), pour garder les détails du sol. */
    float clartePhoto = dot(textureLod(u_texture, v_uv, 3.0).rgb, vec3(0.30, 0.59, 0.11));
    montagne         *= mix(0.05, 1.0, smoothstep(0.12, 0.32, clartePhoto));
    float ombre       = max(montagne, helico);
    float light   = (0.55 + 0.55 * diffuse * (1.0 - ombre))
                  * mix(NUIT, 1.0, u_isDay);
    /* La nuit, les lampadaires éclairent la chaussée sous eux : halo orangé
       lu dans le masque de la carte, qui s'allume avec les points. Le sodium
       est quasi monochrome : seule la clarté du sol compte, pas sa couleur de
       jour (sinon la chaussée prend le beige de la photo, comme du sable). */
    float rue     = texture(u_lampes, v_uv).r * u_lampesNuit;
    /* Rapprochée d'un gris moyen, pour que les ombres de la photo ne trouent pas
       les avenues. */
    float clarte  = mix(dot(albedo, vec3(0.30, 0.59, 0.11)), 0.36, 0.45);
    vec3  color   = albedo * min(light, 1.3) + SODIUM * clarte * rue
                  + albedo * vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, n);

    float neige = partNeige(n, monde) * (1.0 - partLac(ortho));
    if (neige > 0.0) {
        vec3 blanc = couleurNeige(n, ortho, helico, ombreNeige) + SODIUM * 0.8 * rue
                   + vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, n);
        color = mix(color, blanc, neige);
    }

    /* La mer du terrain est rendue dans la couleur unie du plan de mer (même
       éclairage), partout où l'altitude est ~ 0. Cela donne une surface d'eau
       homogène, sans l'écume ni les sillages blancs de la photo satellite, et un
       raccord invisible avec le plan de mer au bord du bloc.
       Mais sur une côte basse (bassin d'Arcachon), des terres habitées sont aussi
       sous 3 m : la seule condition d'altitude leur donnait un sol bleu-vert. On
       ajoute donc un test de couleur sur l'orthophoto. L'eau y a deux signatures :
       un rouge faible (canal R ~ 0.1-0.2, contre R ~ 0.45+ pour les villes et le
       sable) ET un bleu nettement supérieur au rouge. Cette dominante bleue évite de
       teinter les sols sombres mais neutres (ombres, toits foncés) qu'un test sur le
       seul rouge prenait pour de l'eau. Mêmes conditions que le filtre des bâtiments
       sur l'eau (voir render/Buildings.cpp), pour que sol et bâtiments s'accordent. */
    float lowAlt  = 1.0 - smoothstep(0.0, 3.0, v_worldPos.y);   /* 1 près du niveau 0 */
    float redLow  = 1.0 - smoothstep(0.22, 0.40, ortho.r);      /* 1 si rouge faible */
    float blueDom = smoothstep(0.04, 0.12, ortho.b - ortho.r);  /* 1 si bleu domine (eau, pas une ombre) */
    /* Le masque est resserré sur son bord (10 m/px, flouté par les mipmaps au
       loin), pour ne pas déborder sur la berge. */
    float masque  = smoothstep(0.5, 0.8, texture(u_eau, v_uv).r);
    /* Sur une carte de bord de mer, il supplée au bleu : la mer d'Arcachon est grise
       sur la photo. Altitude plus large, le relief y garde des vagues de 2 m. */
    float merMasque = u_merMasque * step(0.0, u_eauActif) * masque
                    * (1.0 - smoothstep(3.0, 6.0, v_worldPos.y));
    float sea     = redLow * max(lowAlt * blueDom, merMasque);  /* eau = bas ET couleur d'eau */
    vec3  seaLit   = u_seaColor * (min(light, 1.3)
                   + vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, vec3(0.0, 1.0, 0.0)));
    color          = mix(color, seaLit, sea);

    /* Vagues et reflets (voir eau.glsl) sur l'eau du masque de la carte (BD
       TOPO, lacs et rivières compris), ou à défaut sur la couleur d'eau de la
       photo, sol plat et sans condition d'altitude. La couleur unie de la mer,
       elle, reste réservée au niveau 0. */
    float plat = smoothstep(0.96, 0.995, n.y);
    float eau  = max(sea, mix(redLow * blueDom * plat, masque, u_eauActif)) * step(0.0, u_eauActif);
    if (eau > 0.0) {
        /* La houle ne va qu'à la mer : lacs et rivières gardent leur clapot. */
        float houle  = 0.0;
        float rivage = 0.0;
        float mer    = max(sea, merMasque);
        if (mer > 0.0 && u_merMasque > 0.0) {
            houle  = mer * exposition(v_uv);
            rivage = 1.0 - smoothstep(0.60, 0.98, partEau(v_uv, 4.0));
        }
        /* Vagues en coordonnées monde absolues (v_worldPos est recalé sur la
           caméra à chaque image : elles suivraient l'appareil). */
        Eau  e     = surfaceEau(monde, dmx, dmy, normalize(u_camPos - v_worldPos),
                                normalize(u_lightDir), dist, u_time, houle, rivage);
        /* L'écume blanche de la photo ne prend pas l'ombre des vagues. */
        vec3 onde  = mix(color * mix(1.0, e.ton, redLow), u_fogColor, e.ciel)
                   + COULEUR_SOLEIL * e.soleil * (1.0 - ombre);
        vec3 ecume = COULEUR_ECUME * (min(light, 1.3)
                   + vec3(1.0, 0.97, 0.88) * projecteur(v_worldPos, vec3(0.0, 1.0, 0.0)));
        color = mix(color, mix(onde, ecume, e.ecume), eau);
    }

    /* Brume : proportion croissante de couleur d'horizon avec la distance (dist
       déjà calculé en tête de main() pour le fondu du grain rocheux). */
    float fog  = smoothstep(u_fogStart, u_fogEnd, dist);
    color      = mix(color, u_fogColor, fog);

    frag_color = vec4(color, 1.0);
}

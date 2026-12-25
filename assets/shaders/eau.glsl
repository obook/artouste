/*
 * eau.glsl
 * Surface de l'eau, commune au terrain (terrain.frag) et au plan de mer
 * (sea.frag), qui l'incluent (voir Shader.cpp). La surface reste plate : les
 * vagues ne changent que la normale, la teinte et l'écume.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

const vec3 COULEUR_SOLEIL = vec3(1.0, 0.95, 0.85);
const vec3 COULEUR_ECUME  = vec3(0.80, 0.85, 0.86);

/* Vagues : sens de déplacement (x est, y sud), longueur d'onde (m), pente.
   Houle : des sinus, de sens voisins. Trop écartés, ils se croisent en croisillons. */
const int  NB_HOULE = 4;
const vec4 HOULE[NB_HOULE] = vec4[](
    vec4( 0.990,  0.139, 131.0, 0.022),
    vec4( 0.999, -0.052,  89.0, 0.022),
    vec4( 0.970,  0.242,  57.0, 0.018),
    vec4( 0.990, -0.139,  37.0, 0.014));
/* Vagues courtes : un bruit qui dérive, sans motif régulier. */
const int  NB_COURTES = 5;
const vec4 COURTES[NB_COURTES] = vec4[](
    vec4( 0.940,  0.341,  23.0, 0.030),
    vec4( 0.970, -0.242,  12.1, 0.034),
    vec4( 0.819,  0.574,   6.3, 0.036),
    vec4( 0.899, -0.438,   3.4, 0.036),
    vec4( 0.985,  0.174,   1.9, 0.036));

struct Eau {
    float soleil;  /* intensité du reflet du soleil */
    float ciel;    /* part de ciel à mélanger */
    float ton;     /* facteur de clarté : creux sombres, crêtes claires */
    float ecume;   /* part d'écume */
};

float hasard(vec2 p) {
    vec3 a = fract(vec3(p.xyx) * 0.1031);
    a += dot(a, a.yzx + 33.33);
    return fract((a.x + a.y) * a.z);
}

/* Bruit de 0 à 1 (x) et son gradient (yz). */
vec3 bruitGradient(vec2 p) {
    vec2  i = floor(p);
    vec2  f = fract(p);
    vec2  u = f * f * (3.0 - 2.0 * f);
    vec2  du = 6.0 * f * (1.0 - f);
    float a = hasard(i);
    float b = hasard(i + vec2(1.0, 0.0));
    float c = hasard(i + vec2(0.0, 1.0));
    float d = hasard(i + vec2(1.0, 1.0));
    float e = a - b - c + d;
    return vec3(a + (b - a) * u.x + (c - a) * u.y + e * u.x * u.y,
                du * vec2(b - a + e * u.y, c - a + e * u.x));
}

float bruit(vec2 p) {
    return bruitGradient(p).x;
}

/* Vitesse d'une vague en eau profonde (m/s). */
float celerite(float longueur) {
    return sqrt(9.81 * longueur / 6.2831853);
}

/* Les deux fonctions ajoutent une vague à cumul : x = hauteur relative, yz =
   pente. dmx et dmy sont les dérivées écran de q : une vague trop serrée pour
   les pixels s'efface, sans quoi elle crépite de moiré au loin. */
void ajouterHoule(vec4 train, float force, vec2 q, vec2 dmx, vec2 dmy, float t, inout vec3 cumul) {
    float k     = 6.2831853 / train.z;
    float pas   = k * (abs(dot(train.xy, dmx)) + abs(dot(train.xy, dmy)));
    float pente = train.w * force * (1.0 - smoothstep(0.7, 2.2, pas));
    float phase = k * (dot(train.xy, q) - celerite(train.z) * t) + 1.7 * train.z;
    /* Le second harmonique pince les crêtes et élargit les creux. */
    cumul.x  += pente * (cos(phase) + 0.25 * cos(2.0 * phase));
    cumul.yz -= pente * train.xy * (sin(phase) + 0.5 * sin(2.0 * phase));
}

void ajouterCourte(vec4 vague, float force, vec2 q, vec2 dmx, vec2 dmy, float t, inout vec3 cumul) {
    /* Repère de la vague, étiré le long de la crête. Une maille vaut une
       demi-longueur d'onde. */
    vec2  travers = vec2(-vague.y, vague.x);
    vec2  maille  = vec2(2.0, 0.9) / vague.z;
    float pas     = max(maille.x * (abs(dot(vague.xy, dmx)) + abs(dot(vague.xy, dmy))),
                        maille.y * (abs(dot(travers, dmx)) + abs(dot(travers, dmy))));
    if (pas > 0.9) {
        return;
    }
    float pente = vague.w * force * (1.0 - smoothstep(0.3, 0.9, pas));
    vec3  b     = bruitGradient(maille * vec2(dot(vague.xy, q) - celerite(vague.z) * t,
                                              dot(travers, q)) + vague.z);
    cumul.x  += pente * (2.0 * b.x - 1.0);
    cumul.yz += pente * (b.y * vague.xy + 0.45 * b.z * travers);
}

/* q : point en monde absolu. houle : 1 en pleine mer, 0 sur un lac, une rivière
   ou dans un port. rivage : 1 près de la plage, où la houle déferle. */
Eau surfaceEau(vec2 q, vec2 dmx, vec2 dmy, vec3 versCam, vec3 versSoleil, float dist,
               float t, float houle, float rivage) {
    /* Lignes de crête ondulées et séries plus ou moins hautes : des sinus seuls
       se lisent comme une tôle. */
    float n1    = bruit(q / 170.0);
    float n2    = bruit(q / 61.0 + 37.0);
    vec3  h     = vec3(0.0);
    vec3  c     = vec3(0.0);
    if (houle > 0.0) {
        vec2  tordu = q + (vec2(n1, n2) - 0.5) * vec2(40.0, 16.0);
        float serie = houle * (0.4 + 1.2 * bruit(q / 310.0 - vec2(t * 0.02, 0.0)));
        for (int i = 0; i < NB_HOULE; ++i) {
            ajouterHoule(HOULE[i], serie, tordu, dmx, dmy, t, h);
        }
    }
    /* Eau abritée : seules les rides les plus courtes, et plus faibles. */
    for (int i = 0; i < NB_COURTES; ++i) {
        float force = mix(COURTES[i].z < 5.0 ? 0.45 : 0.0, 1.0, houle);
        if (force > 0.0) {
            ajouterCourte(COURTES[i], force, q, dmx, dmy, t, c);
        }
    }
    vec2 pente = h.yz + c.yz;

    vec3  n       = normalize(vec3(-pente.x, 1.0, -pente.y));
    vec3  demi    = normalize(versCam + versSoleil);
    float lobe    = mix(24.0, 90.0, 1.0 - smoothstep(500.0, 4000.0, dist));
    float spec    = pow(max(dot(n, demi), 0.0), lobe);
    float fresnel = pow(1.0 - max(dot(n, versCam), 0.0), 4.0);
    /* Pas de reflet d'un soleil sous l'horizon. */
    float jour    = smoothstep(0.0, 0.15, versSoleil.y);

    Eau e;
    e.soleil = spec * jour * (0.7 + fresnel);
    e.ciel   = 0.35 * fresnel;

    /* Contraste forcé : la surface plate ne cache ni n'ombre rien. */
    vec2  sensSoleil = versSoleil.xz / max(length(versSoleil.xz), 0.001);
    float relief     = 1.4 * dot(n.xz, sensSoleil) + 0.9 * (h.x + c.x) + 0.12 * houle * (n1 - 0.5);
    e.ton = clamp(1.0 + relief, 0.7, 1.35);

    /* Écume : sur les crêtes, rare au large, en rouleaux près de la plage. */
    e.ecume = 0.0;
    if (houle > 0.0) {
        float grain   = 0.5 * bruit(q / 1.3 + vec2(t * 0.15, 0.0)) + 0.5 * bruit(q / 3.7 - vec2(t * 0.2, 0.0));
        /* Grain ramené à sa moyenne quand il devient plus fin que le pixel. */
        float fin     = 1.0 - smoothstep(0.8, 4.0, length(dmx) + length(dmy));
        grain         = mix(0.5, grain, fin);
        float crete   = h.x + c.x;
        float mouton  = smoothstep(0.085, 0.130, crete) * smoothstep(0.55, 0.80, n2);
        float rouleau = smoothstep(0.020, 0.080, crete) * rivage;
        e.ecume = houle * smoothstep(0.40, 0.70, grain) * max(0.6 * mouton, 0.8 * rouleau);
    }
    return e;
}

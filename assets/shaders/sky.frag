#version 410 core

/*
 * sky.frag
 * Calcule la couleur du ciel en fonction de la hauteur du rayon de vue :
 * horizon clair, zénith bleu, et une légère brume colorée sous l'horizon.
 *
 * Auteur : O. Booklage
 * Licence : GPL v2
 */

in vec2 v_ndc;
out vec4 frag_color;

uniform mat4 u_invViewProj;
uniform vec3 u_sunDir;
uniform vec3 u_fogColor; /* brume du lointain : la mer et le relief s'y fondent à l'horizon */

const float EXPOSITION = 1.3; /* tone mapping final */
uniform vec3 u_moonDir;  /* direction vers la lune (opposée au soleil) */
uniform float u_time;    /* horloge d'animation (s), pour le scintillement des étoiles */
uniform sampler2D u_lune; /* pleine lune, nord en haut, disque tangent aux bords */

uniform sampler2D u_voieLactee; /* carte du ciel, racine carrée de la lumière */
uniform mat4 u_celeste;         /* du repère monde aux coordonnées équatoriales */
uniform float u_voieForce;      /* 1 loin des villes, 0 sans carte ou en pleine ville */
uniform float u_noirceur;       /* 1 loin des villes, 0 en pleine ville */

/* Rayon apparent de la lune : 1,1 degré, quatre fois le vrai. À sa taille réelle,
   le disque ferait une dizaine de pixels et l'image ne se verrait pas. */
const float LUNE_RAYON = 0.0192;
/* Axe de la course du soleil et de la lune (voir sunDirection) : le nord du disque. */
const vec3 NORD_CELESTE = vec3(0.0, 0.0, -1.0);

void main()
{
	/* u_invViewProj est construit avec la ROTATION caméra seule (translation
	   annulée), donc world.xyz est déjà la direction du rayon dans le repère monde.
	   On évite ainsi de soustraire la position caméra (en milliers de mètres) à un
	   point lointain de magnitude voisine : cette annulation en float32 faisait
	   trembloter le rayon, et donc le soleil (coeur très piqué). */
	vec4 world = u_invViewProj * vec4(v_ndc, 1.0, 1.0);
	vec3 dir = normalize(world.xyz / world.w);

	/* Cycle jour/nuit. */
	float isDay = smoothstep(-0.15, 0.15, u_sunDir.y);

	vec3 dayZenith = vec3(0.12, 0.35, 0.75);
	/* Teinte qui redonne exactement la brume une fois le tone mapping passé. */
	vec3 brume = -log(1.0 - u_fogColor) / EXPOSITION;
	vec3 dayHorizon = mix(vec3(0.70, 0.85, 0.95), brume, smoothstep(0.2, 0.5, u_sunDir.y));
	vec3 duskHorizon = vec3(1.00, 0.45, 0.15);
	vec3 nightZenith = vec3(0.01, 0.02, 0.05);
	vec3 nightHorizon= vec3(0.05, 0.06, 0.10);
	/* Horizon dynamique : vire à l'orange au voisinage du coucher/lever de soleil. */
	vec3 currentHorizon = mix(nightHorizon, mix(duskHorizon, dayHorizon, clamp(u_sunDir.y * 3.0, 0.0, 1.0)), isDay);
	vec3 currentZenith = mix(nightZenith, dayZenith, isDay);
	vec3 color;
	float verticalFade = smoothstep(0.0, 0.5, abs(dir.y));

	if (dir.y >= 0.0)
	{
		/* Ciel. */
		color = mix(currentHorizon, currentZenith, verticalFade);
		/* Au ras de l'horizon, le ciel se fond dans la brume : sans cela, une ligne
		   nette le sépare de la mer et du relief lointains. */
		color = mix(brume, color, smoothstep(0.0, 0.10, dir.y));
	} else
	{
		/* Sous la carte : on part aussi de la brume, pour que la transition soit
		   naturelle entre le ciel et le dessous. */
		vec3 abyssBottom = mix(vec3(0.01, 0.01, 0.02), vec3(0.05, 0.05, 0.06), isDay);
		color = mix(brume, abyssBottom, verticalFade);
	}

	/* Soleil et halo. */
	float sunAlign = max(0.0, dot(dir, u_sunDir));

	/* Halo. */
	float sunGlow = pow(sunAlign, 16.0) * 0.4 + pow(sunAlign, 64.0) * 0.5;
	float sunCore = pow(sunAlign, 2048.0) * 2.5;

	/* Couleur du soleil : dépend de sa hauteur (rougeoyant bas sur l'horizon). */
	vec3 sunColor = mix(vec3(1.0, 0.25, 0.05), vec3(1.0, 0.9, 0.8), clamp(u_sunDir.y * 5.0, 0.0, 1.0));
	float glowMask = smoothstep(-0.25, 0.05, dir.y);
	float coreMask = smoothstep(-0.02, 0.05, dir.y);
	color += sunColor * sunGlow * glowMask * isDay;
	color += vec3(1.0) * sunCore * coreMask * isDay;

	/* Lune : image du disque, à l'opposé du soleil (donc toujours pleine), visible la
	   nuit seulement. */
	float moonAlign = max(0.0, dot(dir, u_moonDir));
	float moonGlow = pow(moonAlign, 128.0) * 0.12;       /* halo discret */
	vec3 moonRight = normalize(cross(u_moonDir, NORD_CELESTE));
	vec3 moonTop = cross(moonRight, u_moonDir);
	vec2 moonPos = vec2(dot(dir, moonRight), dot(dir, moonTop)) / LUNE_RAYON;
	float moonDist = length(moonPos);
	float moonDisc = (1.0 - smoothstep(1.0 - 1.5 * fwidth(moonDist), 1.0, moonDist)) * step(0.5, moonAlign);
	vec3 moonCore = texture(u_lune, moonPos * 0.5 + 0.5).rgb * moonDisc * 2.6;
	float night = 1.0 - isDay;                           /* 1 la nuit, 0 le jour */
	float moonUp = smoothstep(-0.02, 0.08, u_moonDir.y); /* lune au-dessus de l'horizon */
	float moonMask = smoothstep(-0.02, 0.05, dir.y);     /* rayon de vue au-dessus de l'horizon */
	vec3 moonColor = vec3(0.85, 0.88, 0.98);             /* blanc légèrement bleuté */
	color += moonColor * (moonGlow + moonCore) * moonMask * night * moonUp;

	/* Étoiles : champ procédural, sans texture. La direction est projetée sur une face
	   du cube et découpée en cellules 2D, avec une étoile au plus par cellule, placée
	   au hasard. Chaque étoile est un point rond à bords doux (une cellule uniforme
	   donnait un carré net dès que la caméra zoomait). La densité tient compte de la
	   déformation de la projection. Visibles la nuit et au-dessus de l'horizon, en
	   fondu, comme la lune. */
	/* Le champ tourne très lentement avec la Voie lactée, autour du pôle céleste. */
	vec3 astre = mat3(u_celeste) * dir;
	vec3 ad = abs(astre);
	vec2 uv;
	float face;
	if (ad.x >= ad.y && ad.x >= ad.z) {
		uv = astre.yz / ad.x;
		face = astre.x > 0.0 ? 0.0 : 1.0;
	} else if (ad.y >= ad.z) {
		uv = astre.xz / ad.y;
		face = astre.y > 0.0 ? 2.0 : 3.0;
	} else {
		uv = astre.xy / ad.z;
		face = astre.z > 0.0 ? 4.0 : 5.0;
	}
	vec2 starGrid = uv * 400.0;
	vec3 starCell = vec3(floor(starGrid), face * 131.0);
	vec3 hp = fract(starCell * 0.3183099 + vec3(0.10, 0.20, 0.30)) * 17.0;
	float starHash = fract(hp.x * hp.y * hp.z * (hp.x + hp.y + hp.z));
	/* Environ 2 500 étoiles en montagne. En pleine ville, il ne reste que les 200 plus
	   brillantes. */
	float starSeuil = 1.0 - mix(0.0002, 0.0025, u_noirceur) * pow(1.0 + dot(uv, uv), -1.5);
	float starPresence = smoothstep(starSeuil, starSeuil + 0.4 * (1.0 - starSeuil), starHash);
	vec3 bp = fract((starCell + 7.0) * 0.3183099 + vec3(0.10, 0.20, 0.30)) * 17.0;
	float starBright = fract(bp.x * bp.y * bp.z * (bp.x + bp.y + bp.z));
	/* Forme : centre entre 0,3 et 0,7 de la cellule, halo coupé à 0,3, donc contenu
	   dans la cellule. */
	vec2 starCentre = 0.3 + 0.4 * vec2(fract(starHash * 7.31), fract(starBright * 5.17));
	float starDist  = length(fract(starGrid) - starCentre);
	float starShape = 3.0 * exp(-starDist * starDist / (2.0 * 0.2 * 0.2))
	                  * (1.0 - smoothstep(0.2, 0.3, starDist));
	float starMask = smoothstep(0.0, 0.25, dir.y);
	/* Scintillement : déphasage et vitesse propres à chaque étoile (tirés de ses
	   propres hash, starHash/starBright, déjà calculés) pour qu'elles ne clignotent
	   pas toutes ensemble. Fondu 0.55-1.0 : jamais totalement éteintes. */
	float twinklePhase = starBright * 6.28318;
	float twinkleSpeed = mix(0.6, 2.2, fract(starHash * 13.0));
	float twinkle = mix(0.55, 1.0, 0.5 + 0.5 * sin(u_time * twinkleSpeed + twinklePhase));
	float stars = starPresence * starShape * mix(mix(0.6, 0.18, u_noirceur), 1.3, pow(starBright, 4.0)) * twinkle * starMask * night
	              * (1.0 - moonDisc); /* pas d'étoile devant la lune */
	color += vec3(stars);

	/* Voie lactée : ascension droite croissante vers la gauche, 0 h au centre. Niveau 0
	   imposé, sinon la couture de la carte se verrait. */
	if (u_voieForce * night > 0.0) {
		vec2 carte = vec2(0.5 - atan(astre.y, astre.x) / 6.2831853, 0.5 + asin(clamp(astre.z, -1.0, 1.0)) / 3.1415927);
		vec3 voie = textureLod(u_voieLactee, carte, 0.0).rgb;
		/* Elle s'efface près de l'horizon et autour de la pleine lune. */
		float fondu = smoothstep(0.02, 0.35, dir.y) * (1.0 - 0.85 * moonUp * pow(moonAlign, 6.0));
		/* L'oeil voit peu les couleurs la nuit : teinte adoucie. L'exposant relève les
		   parties pâles sans brûler le coeur. */
		voie = mix(vec3(dot(voie, vec3(0.30, 0.59, 0.11))), voie, 0.45);
		color += pow(voie, vec3(1.5)) * vec3(0.92, 0.97, 1.08) * 0.17 * fondu * u_voieForce * night
		         * (1.0 - moonDisc);
	}

	/* Tone mapping. */
	color = vec3(1.0) - exp(-color * EXPOSITION);

	frag_color = vec4(color, 1.0);
}

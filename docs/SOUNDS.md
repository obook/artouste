# Mixage audio par vue

Le son du simulateur repose sur deux boucles : la **turbine** (`running-outside.wav`)
et le **rotor** (`rotor-outside.wav`). Leur volume et leur hauteur sont modulés en
continu selon l'état de vol, puis ajustés par un profil propre à la **vue caméra**
active (mixage, timbre, effet Doppler).

Ces valeurs vivent dans `src/audio/AudioEngine.cpp` (fonction `viewMix`). Ce tableau
en est le reflet ; le retoucher ici sert de référence pour ajuster le code.

## Tableau de mixage par vue

| Vue | Caméra | Volume turbine | Volume rotor | Timbre (tone) | Doppler |
|-----|--------|:--------------:|:------------:|:-------------:|:-------:|
| Intérieur | cockpit (solidaire) | 1,45 | 1,27 | sons à part | non |
| Arrière   | poursuite           | 1,00 | 1,00 | 1,00 | non |
| Fly       | orbite (libre)      | 0,90 | 1,00 | 1,00 | oui |
| Sol       | spectateur (fixe)   | 1,00 | 1,00 | filtre de l'air | oui |

- **Volume turbine / rotor** : facteurs multiplicateurs (le mixage entre les deux
  sources). 1,00 = volume de base inchangé.
- **Timbre (tone)** : facteur appliqué à la hauteur pour approcher une égalisation.
  Sous 1,00, le son est assombri (étouffé, comme dans la cabine). C'est une
  approximation (un vrai filtre passe-bas serait plus réaliste).
- **Doppler** : actif en vue du sol et en vue orbite, où la caméra est quasi fixe et
  l'appareil passe devant elle.

## Volumes et hauteurs de base (avant profil de vue)

Avant l'application du profil ci-dessus, chaque source est modulée ainsi :

| Source | Volume de base | Hauteur de base |
|--------|----------------|-----------------|
| Turbine | (0,35 + 0,55 x collectif, 0,20 en cabine) x min(1, régime_turbine / 0,2) | régime_turbine |
| Rotor   | (0,35 + 0,20 x facteur_vitesse) x régime_rotor^0,75, effacé sous 0,2 | battements espacés |
| Sifflement (cabine) | 0,35, effacé au-dessus de 0,67 | régime_turbine |
| Transmission (cabine) | 0,35 x min(1, régime_rotor / 0,4) | régime_rotor |

- `régime_turbine` et `régime_rotor` : dans [0, 1] (0 = turbine coupée, 1 = plein régime).
- `collectif` : dans [0, 1].
- `facteur_vitesse` : min(1, vitesse_air / 40 m/s) ; le rotor se fait un peu plus
  entendre en translation.

Volume final = volume_de_base x volume_de_vue.
Hauteur finale = hauteur_de_base x timbre x doppler.

Les boucles sont enregistrées au régime nominal : jouées à la hauteur du régime,
elles donnent le bon sifflement et la bonne cadence de pales.

`running-outside.wav` vient de FlightGear ; `tools/sons/turbine_dehors.py` en a
baissé deux sifflements, à 2 240 et 6 170 Hz, absents des vraies Alouette.

## Pales

La boucle du rotor n'est pas ralentie : `src/audio/Pales.cpp`
y repère chaque battement et les rejoue un par un, plus espacés quand le rotor
ralentit. Au plein régime, on retrouve la boucle telle quelle.

## Son de démarrage

`turbine-start.wav` couvre la montée de la turbine seule, jusqu'au ralenti
accéléré (67 %, à 46 s). La boucle turbine se tait pendant ce temps, puis prend
le relais en un fondu de 6 s, car les deux n'ont pas le même timbre. Le son vient du paquet FlightGear ; le relais, le démarreur
et le lancement depuis l'arrêt sont ajoutés par `tools/sons/demarrage_turbine.py`.

Le jeu le prend au régime où se trouve la turbine : au début pour un démarrage à
froid, plus loin si on la rallume encore en rotation. La démo commence à 36 s.

## Son d'arrêt

`turbine-stop.wav` couvre les 30 s d'extinction depuis le plein régime, sur la
même courbe que l'aiguille. Le jeu le prend au régime où la turbine est coupée.
Il est tiré des sons du jeu par `tools/sons/arret_turbine.py`.

## Cabine

La cabine a ses propres sons (`*-inside.wav`), fabriqués par `tools/sons/cabine.py`
à partir de ceux du jeu et recalés sur trois vidéos prises à bord : graves devant
le sifflement, engrenages à 1 550 et 1 950 Hz, bourdon à 97 Hz. Démarrage et arrêt
jouent en même temps que les versions extérieures, la vue choisit lequel on entend.
`running-inside.wav` et `rotor-inside.wav` ne servent plus qu'à ce script.

## Distance (vue du sol)

Plein son jusqu'à 50 m, puis environ 4 dB de moins chaque fois que la distance
double (6 en vrai, mais le départ paraissait trop brusque). Un
filtre passe-bas retire les aigus que l'air absorbe : coupure à 5 000 Hz à 280 m,
plus haut de près, plus bas de loin. Il est calé sur la vidéo d'un départ.

## Effet Doppler (vues orbite et sol)

- Vitesse de rapprochement : vitesse propre de l'appareil projetée sur l'axe
  caméra -> appareil (la caméra d'orbite est considérée fixe). Bornée à +/- 120 m/s.
- Lissage : constante de temps 0,25 s (entrée et sortie d'effet en douceur, sans
  saut sur les changements de vue).
- Hauteur : `doppler = 340 / (340 - vitesse_rapprochement)` (340 m/s = vitesse du son).
  Rapprochement positif -> son plus aigu ; éloignement -> son plus grave.
- En vues intérieure et arrière, la caméra suit l'appareil : aucun mouvement
  relatif, donc Doppler neutre (= 1,00).

## Pistes d'amélioration

- Vraie égalisation par filtre passe-bas (graphe de noeuds miniaudio) au lieu du
  facteur de hauteur.
- Spatialisation 3D native de miniaudio (distance et Doppler calculés par le moteur).

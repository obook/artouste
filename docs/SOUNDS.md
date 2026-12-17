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
| Intérieur | cockpit (solidaire) | 0,80 | 0,70 | 0,90 | non |
| Arrière   | poursuite           | 1,00 | 1,00 | 1,00 | non |
| Fly       | orbite (libre)      | 0,90 | 1,00 | 1,00 | oui |

- **Volume turbine / rotor** : facteurs multiplicateurs (le mixage entre les deux
  sources). 1,00 = volume de base inchangé.
- **Timbre (tone)** : facteur appliqué à la hauteur pour approcher une égalisation.
  Sous 1,00, le son est assombri (étouffé, comme dans la cabine). C'est une
  approximation (un vrai filtre passe-bas serait plus réaliste).
- **Doppler** : actif seulement en vue orbite, où la caméra est quasi fixe et
  l'appareil passe devant elle.

## Volumes et hauteurs de base (avant profil de vue)

Avant l'application du profil ci-dessus, chaque source est modulée ainsi :

| Source | Volume de base | Hauteur de base |
|--------|----------------|-----------------|
| Turbine | (0,35 + 0,55 x collectif) x min(1, régime_turbine / 0,2) | régime_turbine |
| Rotor   | (0,35 + 0,20 x facteur_vitesse) x régime_rotor^0,75, effacé sous 0,2 | battements espacés (cabine : régime_rotor) |

- `régime_turbine` et `régime_rotor` : dans [0, 1] (0 = turbine coupée, 1 = plein régime).
- `collectif` : dans [0, 1].
- `facteur_vitesse` : min(1, vitesse_air / 40 m/s) ; le rotor se fait un peu plus
  entendre en translation.

Volume final = volume_de_base x volume_de_vue.
Hauteur finale = hauteur_de_base x timbre x doppler.

Les boucles sont enregistrées au régime nominal : jouées à la hauteur du régime,
elles donnent le bon sifflement et la bonne cadence de pales.

## Pales

En vue extérieure, la boucle du rotor n'est pas ralentie : `src/audio/Pales.cpp`
y repère chaque battement et les rejoue un par un, plus espacés quand le rotor
ralentit. Au plein régime, on retrouve la boucle telle quelle. En cabine, la
boucle est encore ralentie.

## Son de démarrage

`turbine-start.wav` couvre la montée de la turbine seule, jusqu'au ralenti
accéléré (67 %, à 46 s). La boucle turbine se tait pendant ce temps, puis prend
le relais en un fondu de 6 s, car les deux n'ont pas le même timbre. Le son vient du paquet FlightGear ; le relais, le démarreur
et le lancement depuis l'arrêt sont ajoutés par `tools/sons/demarrage_turbine.py`.

## Son d'arrêt

`turbine-stop.wav` couvre les 30 s d'extinction depuis le plein régime, sur la
même courbe que l'aiguille. Le jeu le prend au régime où la turbine est coupée.
Il est tiré des sons du jeu par `tools/sons/arret_turbine.py`. En cabine, c'est
encore la boucle turbine qui ralentit.

## Effet Doppler (vue orbite)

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
- Boucles "inside" dédiées pour la vue intérieure (`running-inside.wav`,
  `rotor-inside.wav` existent dans le paquet FlightGear, non versionnées).
- Spatialisation 3D native de miniaudio (distance et Doppler calculés par le moteur).

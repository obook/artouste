# Assets : modèle 3D, sons et textures

## Modèle 3D et sons

Le modèle 3D de l'Alouette II et les sons proviennent du paquet **FlightGear**
d'Emmanuel Baranger (helijah), sous licence GPL. Le sous-ensemble utilisé par
le simulateur (modèles `.ac`, textures, quatre boucles sonores rotor et turbine en
intérieur et extérieur, plus le son de démarrage) est inclus dans ce dépôt avec le
fichier `COPYING` d'origine. Source :
<http://helijah.free.fr/flightgear/les-appareils/alouette2/appareil.htm>. S'ils
sont absents, l'application affiche un hélicoptère procédural et reste
silencieuse.

## Hélipad (régénérer l'asset)

L'hélipad de la zone de départ est un modèle `.ac` texturé (`assets/models/helipad/`),
fabriqué avec Blender. Le `.ac` et sa texture sont **versionnés** : compiler et
lancer le simulateur ne demande donc **ni Blender ni greffon**. Les étapes
ci-dessous ne servent qu'à le **régénérer** après modification.

1. Texture (béton, anneau, H rouge), via un environnement Python isolé (hors
   dépôt, voir `.gitignore`) :

```bash
python3 -m venv tools/.venv
tools/.venv/bin/pip install Pillow
tools/.venv/bin/python tools/helipad/make_texture.py assets/models/helipad/helipad.png
```

2. Modèle `.ac`, via Blender et le greffon AC3D d'Emmanuel
   (<https://github.com/NikolaiVChr/Blender-AC3D>, fork de l'original
   <https://github.com/majic79/Blender-AC3D>), installé comme module
   `io_scene_ac3d` :

```bash
blender --background --python tools/helipad/make_helipad.py
```

   Compatibilité Blender < 4.1 : la version actuelle du greffon cible Blender 4.3
   et son importateur appelle `Mesh.set_sharp_from_angle()`, une API qui n'existe
   qu'à partir de Blender 4.1. Sous Blender 4.0, l'import d'un `.ac` plante donc
   tant que ce point n'est pas corrigé. Le contournement consiste à garder cet
   appel dans `io_scene_ac3d/import_ac3d.py` (vers la ligne 585) :

```python
   if hasattr(me, "set_sharp_from_angle"):
       me.set_sharp_from_angle(angle=radians(self.crease))
   elif hasattr(me, "use_auto_smooth"):
       me.use_auto_smooth = True
       me.auto_smooth_angle = radians(self.crease)
```

   Ce correctif ne touche que l'installation locale du greffon, pas le dépôt : les
   `.ac` et leurs textures étant versionnés, compiler et lancer le simulateur ne
   demandent ni Blender ni greffon.

## Rotor de queue (régénérer le skin des pales)

Les pales du rotor de queue sont peintes par un outil Blender qui importe
`blade.ac`, lit les UV et l'envergure, puis colorie les triangles de la pale :
métal nu en livrée d'origine (`tailrotor.png`), jaune à zébrures rouges en livrée
Gendarmerie (`tailrotor-gendarmerie.png`). Les deux textures sont versionnées ;
régénérer ne sert qu'après modification :

```bash
blender --background --python tools/livree/make_tailrotor.py
```

Un contrôle rapide des textures produites :

```bash
tools/.venv/bin/python tools/livree/check_tailrotor.py \
    assets/models/Alouette-II/Models/Externals/TailRotor/tailrotor-gendarmerie.png --zebra
```

## Livrées du fuselage (régénérer les textures)

La touche `L` (ou le bouton `A`) fait défiler quatre livrées : blanche,
Gendarmerie (bleu), armée de terre (olive) et Protection civile (rouge). Celle
de la Gendarmerie est peinte par Emmanuel Baranger : `texture-gendarmerie.png`
est la copie de `Models/Liveries/2048x2048/gendarmerie.png` de son archive
FlightGear du 20/12/2026, marquages compris. Chacune des trois autres est
produite à partir de l'atlas d'origine `texture.png` en
reteintant les pixels neutres vers la couleur cible, sans toucher aux marquages
saturés (cocardes tricolores). Les textures sont versionnées ; régénérer ne sert
qu'après modification :

Les livrées sont en 2048 : chaque make_* part d'un fond fabriqué par
`make_fond.py` (atlas d'origine agrandi, lignes de tôle redessinées depuis la
carte de relief cuite), puis `retint.py` repeint, applique l'occlusion, assombrit
la turbine et pose la salissure. Ces cartes de travail sont cherchées A COTE du
fond : on travaille dans un dossier à part (ici `~/.cache/cc/livree`). La cellule
vient du commit 894aa8a, avant les cadres de porte plats : avec l'actuelle, un
pointillé noir apparaît le long des portes. Chaîne complète, depuis la racine du
dépôt :

```bash
W=~/.cache/cc/livree; M=assets/models/Alouette-II/Models; mkdir -p $W
git show 894aa8a:$M/alouette.ac > $W/cellule.ac
./build/bin/model_probe $W/cellule.ac $W/alouette.obj "hdr,blur,disc,flotteur,barre,roue"
./build/bin/model_probe $W/cellule.ac $W/tubes.obj "fuselage,cache,hdr,blur,disc"
cp $W/tubes.obj $W/texture-ao-epargne.obj
cp $M/cuisson/texture-ao.png $M/cuisson/texture-turbine.obj $W/
PYTHONPATH=tools/livree tools/.venv/bin/python tools/livree/make_fond.py \
    $M/texture.png $M/cuisson/texture-relief.png $W/texture-fond.png $W/tubes.obj
blender -b --factory-startup \
    -P $PWD/tools/livree/cuire_geometrie.py -- $W/alouette.obj $W/geo 2048
tools/.venv/bin/python tools/livree/usure.py $W/geo $W/texture-usure.png
for l in blanche armeedeterre protectioncivile; do
    PYTHONPATH=tools/livree tools/.venv/bin/python tools/livree/make_$l.py \
        $W/texture-fond.png $M/texture-$l.png
done
```

`marquages.py` peint les textes dans l'atlas ("armée de TERRE", BBN,
"PROTECTION CIVILE", F-AYEM, F-BRHP) et efface les cocardes de la Protection
civile et de la blanche. Il redessine celles de l'armée de terre, avec les marquages de
l'ALAT au 1er novembre 1985 (Malcros, ALAT vol. 18, page 16). Il noircit les
patins de ces trois livrées et peint en jaune les jambes de l'arceau, sauf pour
l'armée de terre, dont la queue est verte. La
blanche a le dessus et le dessous du réservoir en noir. Ses décors, `cuisson/panneau-chat.png` et
`cuisson/panneau-arriere.png`, vont sur les flancs du réservoir et du carter
arrière. Les dessins d'origine sont les `.svg` du même dossier.

`cuisson/texture-turbine.obj` est la zone UV de la turbine (faces du maillage
"moteur" assombries à 0,10 de luminance) : il est versionné de force, `*.obj`
étant ignoré par git, parce que le fichier d'origine a été perdu une fois avec
/tmp. `cuire_geometrie.py` cuit position et normale sur l'atlas, `usure.py` en
tire la salissure en mètres (suie derrière la tuyère, crasse en bas) : ses réglages sont des constantes en tête de fichier.

## Proportions du modèle libre (recaler la cellule)

Le modèle FlightGear était trop large. `tools/modele/recaler_cellule.py` ramène
les patins à 2,08 m (fiche EASA R.124) et la cabine de 1,78 à 1,46 m, comme sur
le modèle 3dexport. Il remonte aussi le toit et la poutre. Il allonge le
réservoir, recule l'avant du carter arrière, retire l'ancienne turbine et ajoute
des pièces autour de la nouvelle (`pieces_moteur.py`) : berceau, caisson, conduit
vers le toit, tuyaux. Il aplatit aussi les tubes des portes en deux cadres
(`cadres.py`) et pose les deux trappes du nez (`nez.py`). Il part des fichiers d'origine (commit f984cd8) :

```bash
M=assets/models/Alouette-II/Models
mkdir -p ~/.cache/cc/orig
for f in alouette.ac tailguard.ac Interior/interior.ac; do
    git show f984cd8:$M/$f > ~/.cache/cc/orig/$(basename $f)
done
python3 tools/modele/recaler_cellule.py ~/.cache/cc/orig $M
```

Les feux rouges du toit et de la poutre sont une pièce à part, posée sur les deux
modèles :

```bash
python3 tools/modele/feux.py $M
```

La tige du nez et son fil de laine rouge (`fil-laine.ac`) sont sur le modèle libre
seulement. La tige tremble en vol dans la boîte `ANTENNE_MIN` / `ANTENNE_MAX` de
`model.vert`. Le fil suit le vent relatif (`FilLaine.hpp`) :

```bash
python3 tools/modele/antenne.py $M
```

Les ouïes d'aération des portes, sur le modèle libre seulement :

```bash
python3 tools/modele/ouies.py $M
```

Les feux de position avant, un fichier par modèle. Le script affiche la place des
lueurs, à recopier dans `ApplicationRenderEffects.cpp` :

```bash
python3 tools/modele/feux_avant.py $M
```

La turbine et la boîte de transmission, sur le modèle libre seulement. Deux
tuyères : le manchon droit pour l'armée de terre, la recourbée pour les autres
livrées. Le script
affiche la position de la tuyère, à recopier dans `ApplicationRenderEffects.cpp`
(`NOZZLE_POS`) :

```bash
python3 tools/modele/turbine.py $M
```

Cotes et couleurs estimées d'après :

- Malcros, ALAT vol. 18 : plan (page 6) et photo du BIZ (page 113) ;
- heli-archive.ch : dessin de l'Artouste II ;
- Wikimedia Commons : photos de Kakoula10 et d'Alf van Beem ;
- photo du 9A-HAT par Boran Pivcic.

La tête, les bras et les pales du rotor principal, sur les deux modèles :

```bash
python3 tools/modele/rotor.py $M/Externals/MainRotor
```

Cotes d'après le plan trois vues (sommet à 2,75 m, pales à 2,59 m, corde de 28 cm).
Formes d'après des photos de Wikimedia Commons : `RMM Aérospatiale Alouette II 01.JPG`
et `Hermeskeil Sud Aviation Alouette II SE 3130.jpg`. `blade.ac` ne sert plus
qu'aux plans flous du rotor lancé.

Si les cotes changent, relancer ces scripts et mettre à jour :

- les feux et la tuyère dans `ApplicationRenderEffects.cpp` ;
- le pied de la tige du fil de laine (`TIGE_PIED`) dans `LoadedHelicopterDetail.hpp` ;
- le montant du compas dans `planche_se3130_donnees.py` ;
- les pilotes dans `LoadedHelicopterDetail.hpp` et les sièges dans `sieges_se3130.py` ;
- les appuis au sol dans `physics/constants.hpp`.

Les chaussures des pilotes ont leur script. Les pieds de `general_pilot.ac` ne
servent plus qu'à placer la cheville :

```bash
tools/.venv/bin/python tools/modele/chaussures.py $M/Pilot
```

## Planche de bord du modèle libre (régénérer l'asset)

`Interior/Panel/planche-se3130.glb` est la planche du modèle libre, d'après le
manuel de vol (disposition de la figure 2-5a, graduations de la figure 1-1),
des photos d'appareils réels (casquette, colonne inclinée, caisson jusqu'au nez,
couleurs) et quelques cotes relevées sur le modèle 3dexport. Trois scripts la
fabriquent :
`tools/modele/planche_se3130_donnees.py` (silhouette, cadrans, voyants,
graduations ; lancé seul, il se vérifie et affiche les constantes à recopier
dans `LoadedHelicopterPlanche.cpp`, `LoadedHelicopterDetail.hpp` et
`PlancheBord.hpp`), `planche_se3130_texture.py` (dessin) et `planche_se3130.py`
(géométrie, sous Blender). Depuis la racine du dépôt :

```bash
python3 tools/modele/planche_se3130_texture.py ~/.cache/cc/planche/planche-se3130.png
flatpak run org.blender.Blender -b --factory-startup \
    -P $PWD/tools/modele/planche_se3130.py -- \
    ~/.cache/cc/planche/planche-se3130.png \
    $PWD/assets/models/Alouette-II/Models/Interior/Panel/planche-se3130.glb
```

`Interior/sieges-se3130.glb` porte les sièges, la banquette arrière et les
ceintures, d'après des photos d'appareils réels. Un seul script le fabrique,
texture comprise :

```bash
blender -b --factory-startup -P tools/modele/sieges_se3130.py -- \
    assets/models/Alouette-II/Models/Interior/sieges-se3130.glb
```

L'armée de terre a les siens, `sieges-se3130-armeedeterre.glb` : même commande
avec ce nom de fichier, suivie de `armeedeterre`.

Le dossier `assets/models/Alouette-II/` est ignoré par git : les .glb
s'ajoutent avec `git add -f`.

## Cellule de rechange en glTF (modèle 3dexport, hors dépôt)

Le modèle commercial 3dexport de l'Alouette II (archive dans le coffre
Obsidian, projets/artouste/3dmodel/) se charge à la place d'alouette.ac quand
ARTOUSTE_MODELE donne le chemin d'`alouette-3dexport.glb`, ce que fait le choix 2
de `play-linux.sh`. Le fichier va dans `assets/models/Alouette-II/Models/`
(dossier ignoré par git, le .glb reste local). Les meubles du poste du FBX (planche, consoles, palonniers,
manches, collectif) sont retirés à la conversion, le jeu pose les siens ; les
feux de poutre et de tuyère ont leurs repères propres (constantes *_GLTF dans
ApplicationRenderEffects.cpp, celles du .ac restent à côté). Conversion depuis le FBX extrait (unrar, 7z ne lit pas cette archive) :

```bash
flatpak run org.blender.Blender -b --factory-startup \
    -P tools/modele/convertir_3dexport.py -- \
    .../3dmodel/civil/Civil_FBX.FBX \
    assets/models/Alouette-II/Models/alouette-3dexport.glb
```

Seule la cellule est convertie (vitrages à part, dans un noeud "verriere") ;
rotors, pilotes et commandes restent ceux du .ac, posés par le moteur, et la
planche est celle du modèle libre (`planche-se3130.glb`). Avec une cellule glTF, le moteur ne pose pas les décalques du .ac
et ne dessine ni l'intérieur ni l'arceau du .ac ; l'arceau du modèle (objet
`gear_c`) passe en jaune uni à la conversion. Les patins posent à la hauteur
de ceux du .ac (y = -1,387, Y_OFFSET) et le mât, plus court sur ce modèle,
monte 16 cm au-dessus du plan des pales du jeu : le moyeu de mainrotor.ac
descend assez pour couvrir le raccord.

Avec `--poste`, la conversion garde le poste du FBX (planche, consoles,
commandes) et ses deux pilotes. Le moteur ne pose alors plus les pièces
FlightGear du poste : il met ses trois instruments FlightGear (vario,
anémomètre, altimètre) sur les cadrans du FBX, cache la tête du pilote en vue cockpit et remonte l'oeil à hauteur de ses
yeux. Écrire ce .glb sous un autre nom (`alouette-3dexport-poste.glb`, chargé
par ARTOUSTE_MODELE) : `play-linux.sh` remplace `alouette-3dexport.glb` par la
copie du dépôt privé. Une tige pendue au plafond (Object001/002), une barre en
U entre les sièges et un berceau devant le copilote, absents de l'appareil
réel, ne sont jamais repris ; le compas magnétique, au-dessus du capot, reste.

Livrées de la cellule glTF : la touche `L` (bouton `A`) fait défiler les
mêmes quatre livrées que sur le modèle libre. Blanche (F-BRHP) est peinte à la
place de la peinture d'origine du modèle ; Gendarmerie, armée de terre et
Protection civile sont trois atlas 4096 à côté du FBX. Tous sont peints "en
mètres" et dérivés du modèle : jamais dans ce dépôt. La conversion les accroche à de petits noeuds `livree-*`
cachés dans le mât, plus `livree-origine` qui porte l'atlas d'origine : le
moteur ne remplace que celui-là, l'intérieur garde sa texture.

```bash
# 1. Faces de l'atlas extérieur en OBJ (mètres : x latéral, y queue, z haut) ;
#    --poste garde les pièces du poste, sinon elles gardent la peinture d'origine
flatpak run org.blender.Blender -b --factory-startup \
    -P $PWD/tools/modele/convertir_3dexport.py -- \
    .../civil/Civil_FBX.FBX ~/.cache/cc/livree3d/essai.glb \
    --poste --obj ~/.cache/cc/livree3d/cellule.obj
# 2. Position et normale de chaque texel, en flottants
flatpak run org.blender.Blender -b --factory-startup \
    -P $PWD/tools/livree/cuire_geometrie.py -- \
    ~/.cache/cc/livree3d/cellule.obj ~/.cache/cc/livree3d/geo 4096 --npy
# 3. Une livrée : zones, effacement des marquages d'origine, inscriptions
python3 tools/livree/peindre_3dexport.py gendarmerie ~/.cache/cc/livree3d/geo \
    .../civil/sa_313b.jpg .../civil/sa_313b_gendarmerie.jpg
```

Puis reconvertir (normal et `--poste`) : les `sa_313b_<livrée>.jpg` présents
à côté du FBX entrent dans le .glb. Zones et inscriptions sont des tables en
tête de `peindre_3dexport.py` ; `--zones` peint chaque zone d'une couleur
franche pour régler les boîtes, `--test` vérifie qu'un texte ne sort jamais
en miroir.

Une conversion remet la peinture d'origine à la place de la blanche. La
repeindre ensuite dans le .glb, sans Blender (`rsvg-convert` et OpenCV requis) :

```bash
python3 tools/modele/atlas_glb.py extraire cellule.glb origine.jpg
python3 tools/modele/atlas_glb.py positions cellule.glb geo
python3 tools/livree/peindre_3dexport.py blanche geo origine.jpg blanche.jpg
python3 tools/modele/atlas_glb.py remplacer cellule.glb blanche.jpg sortie.glb
```

Les tenues des deux pilotes suivent la livrée. Elles se perdent aussi à la
conversion ; pour les remettre dans le .glb :

```bash
python3 tools/modele/atlas_glb.py extraire cellule.glb pilote.png "Map #7-Map #7"
python3 tools/modele/atlas_glb.py extraire cellule.glb copilote.png "Map #6-Map #6"
python3 tools/livree/tenues_3dexport.py pilote.png copilote.png tenues
python3 tools/modele/atlas_glb.py tenues cellule.glb tenues sortie.glb
```

Une conversion remet aussi le voltmètre, la montre et la jauge de carburant en
relief. Les rentrer dans la planche, une seule fois :

```bash
python3 tools/modele/atlas_glb.py enfoncer cellule.glb sortie.glb
```

La planche suit le manuel de vol (figure 2-5a). Les cadrans absents de
FlightGear sont peints sans aiguilles dans l'atlas intérieur, agrandi en 4096
et vieilli par `tools/modele/interieur_4096.py` : le résultat, dérivé du
modèle, reste à côté du FBX et la conversion le prend s'il y est. Le moteur
anime leurs aiguilles (`src/render/LoadedHelicopterPlanche.cpp`, échelles
dans `PlancheBord.hpp`). La rose du compas et les coupoles des voyants ont
leurs textures dans `Interior/`, produites par `tools/modele/rose_compas.py`
et `tools/modele/voyants.py`.

Les faces des deux postes sont décrites dans `FACES` (`interieur_4096.py`).
Après une retouche, refaire la planche du modèle libre (voir plus haut), puis :

```bash
python3 tools/modele/instruments_flightgear.py
python3 tools/modele/atlas_glb.py extraire cellule.glb atlas.jpg sa_313b_interior_c_4096
python3 tools/modele/interieur_4096.py --cadrans atlas.jpg neuf.jpg
python3 tools/modele/atlas_glb.py remplacer cellule.glb neuf.jpg sortie.glb sa_313b_interior_c_4096
```

`--cadrans` n'efface pas une ancienne face déplacée ou plus grande. Refaire aussi
l'atlas à côté du FBX (commande complète de `interieur_4096.py`), sinon la
prochaine conversion remet les anciennes faces.

Livraison aux joueurs : depuis le 30/12/2026, les releases ne contiennent que
le modèle libre. La licence Basic de 3dexport interdit de fournir le modèle
lui-même : le .glb n'entre ni dans ce dépôt public ni dans les archives (exclu
par `install(DIRECTORY assets/ ...)`).

Pour le fondre dans un exécutable, octets mélangés à une clé : l'option CMake
`ARTOUSTE_CELLULE_EMBARQUEE` désigne le .glb, `tools/modele/embarquer_cellule.py`
en fait un source C++, `src/render/CelluleEmbarquee.cpp` le restitue à Assimp.
La clé vient de la variable d'environnement `ARTOUSTE_CELLULE_CLE` ; sans elle,
le script en tire une au hasard à chaque compilation. Un .glb présent sur le
disque garde la priorité.


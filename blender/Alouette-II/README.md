# Sources Blender du modèle

Un fichier `.blend` par fichier `.ac` ou `.glb` du modèle libre, dans
`assets/models/Alouette-II/Models/`.

| Fichier | Source |
|---|---|
| `alouette.blend` | la cellule : fuselage, portes, vitres, moteur, patins |
| `interior.blend`, `pilot.blend` | cabine, pilote |
| `mainrotor.blend`, `mainrotor-blade.blend` | rotor principal : moyeu et pale |
| `tailrotor.blend`, `tailrotor-blade.blend` | rotor de queue : moyeu et pale |
| `tailguard.blend` | arceau de protection |
| `feux.blend`, `antenne.blend` | feux rouges du toit et de la poutre, antenne du nez |
| `commande-cyclique.blend` | manche cyclique (`yoke.ac`) |
| `commande-collectif.blend` | levier de pas collectif (`collective.ac`) |
| `commande-palonnier.blend` | palonnier (`pedals.ac`) |
| `instrument-*.blend` | altimètre, anémomètre et variomètre |
| `sieges.blend` | sièges, banquette et ceintures (`sieges-se3130.glb`) |
| `planche.blend` | planche de bord (`planche-se3130.glb`) |

Les textures sont référencées en chemin relatif vers `assets/`, donc les fichiers
restent légers mais doivent rester à cet emplacement. Celles des sièges et de la
planche sont dans le `.blend`, comme dans leur `.glb`.

## Pièces fabriquées par un script

Les sièges, la planche, les feux et l'antenne sortent de `tools/modele/`
(`sieges_se3130.py`, `planche_se3130.py`, `feux.py`, `antenne.py`). Leur `.blend`
sert à les regarder : une retouche doit se faire dans le script, qui réécrit le
modèle à chaque exécution.

## Appareil assemblé

`alouette-assemblee.blend` montre l'appareil complet, en livrée Gendarmerie,
rotor arrêté. Les pièces y sont placées comme dans
`src/render/LoadedHelicopterDraw.cpp` et `LoadedHelicopterRotors.cpp`.

Il sert à regarder, pas à réexporter. Ses formes sont liées aux autres `.blend`
du dossier et suivent leurs modifications, sauf les avant-bras gauches des
pilotes. Les positions sont à reprendre si elles changent dans le code.

Les aiguilles, les voyants et la rose du compas n'y sont pas : le moteur les
dessine sans fichier de modèle.

## Aller-retour avec le .ac

L'import et l'export passent par l'add-on `io_scene_ac3d`, à installer dans
Blender. Les 16 fichiers `.ac` ont été réimportés le 29 décembre 2026 avec
Blender 4.0 : mêmes objets, faces, sommets et coordonnées.

Le moteur ne lit jamais les `.blend` : après une retouche, il faut réexporter le
`.ac` vers `assets/models/Alouette-II/Models/`.

# Sources Blender du modèle

Un fichier `.blend` par fichier `.ac` de `assets/models/Alouette-II/Models/`,
pour pouvoir retoucher la géométrie sans passer par AC3D.

| Fichier | Source |
|---|---|
| `alouette.blend` | la cellule complète |
| `interior.blend`, `panel.blend`, `pilot.blend` | cabine, planche de bord, pilote |
| `mainrotor.blend`, `mainrotor-blade.blend` | rotor principal : moyeu et pale |
| `tailrotor.blend`, `tailrotor-blade.blend` | rotor de queue : moyeu et pale |
| `tailguard.blend` | arceau de protection |
| `feux.blend`, `antenne.blend` | feux rouges du toit et de la poutre, antenne du nez |
| `instrument-*.blend` | les onze cadrans et commandes |

`panel.blend` et les instruments `ai`, `hi`, `rmi`, `torque` et `vor` n'ont plus
de `.ac` : ils viennent de l'ancienne planche de bord, remplacée par
`planche-se3130.glb`.

Les textures sont référencées en chemin relatif vers `assets/`, donc les fichiers
restent légers mais doivent rester à cet emplacement.

## Aller-retour avec le .ac

L'import et l'export passent par l'add-on `io_scene_ac3d`, à installer dans
Blender. Les 16 fichiers qui ont un `.ac` ont été réimportés le 29 décembre 2026
avec Blender 4.0 : mêmes objets, faces, sommets et coordonnées.

Le moteur lit les `.ac`, jamais les `.blend` : après une retouche, il faut
réexporter vers `assets/models/Alouette-II/Models/`.

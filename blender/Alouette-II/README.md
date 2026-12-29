# Sources Blender de l'Alouette II

Le jeu lit les `.ac` et les `.glb` de `assets/models/Alouette-II/Models/`, jamais
les `.blend`.

| Fichier | Contenu |
|---|---|
| `alouette-assemblee.blend` | l'appareil complet, pour le regarder |
| `alouette.blend` | cellule : fuselage, portes, vitres, moteur, patins |
| `tailguard.blend` | arceau du rotor de queue |
| `interior.blend`, `pilot.blend` | cabine, pilote |
| `mainrotor.blend`, `mainrotor-blade.blend` | rotor principal, sa pale |
| `tailrotor.blend`, `tailrotor-blade.blend` | rotor de queue, sa pale |
| `commande-*.blend` | manche cyclique, collectif, palonnier |
| `instrument-*.blend` | altimètre, anémomètre, variomètre |
| `sieges.blend`, `planche.blend` | sièges, planche de bord |
| `feux.blend`, `feux-avant.blend` | feux rouges, feux de position avant |
| `antenne.blend`, `ouies.blend` | antenne du nez, ouïes des portes |

Garder ces fichiers dans ce dossier, sinon les textures et l'assemblage se perdent.

## Modifier une pièce

Enregistrer dans Blender, puis lancer depuis la racine du dépôt :

```bash
blender -b --factory-startup -P tools/modele/exporter_blend.py -- --verifier
blender -b --factory-startup -P tools/modele/exporter_blend.py
```

La première commande montre les changements. La seconde les écrit dans les `.ac`.

- Garder le nom des objets, le jeu s'en sert.
- Un changement de texture n'est pas exporté.
- Si le `.ac` est plus récent que le `.blend`, l'export est refusé. L'option
  `--forcer` l'écrase quand même.
- Relancer `recaler_cellule.py` efface les retouches de `alouette`, `tailguard`
  et `interior`.

Les sièges, la planche, les feux, l'antenne et les ouïes se modifient dans leur
script, dans `tools/modele/`.

## Appareil assemblé

Il suit les changements des autres `.blend`, sauf pour les avant-bras gauches des
pilotes. Les positions sont celles de `LoadedHelicopterDraw.cpp` et
`LoadedHelicopterRotors.cpp`, à reprendre à la main si elles changent. Il manque
les aiguilles, les voyants et la rose du compas, dessinés par le jeu.

## Réimporter un .ac

Avec l'add-on `io_scene_ac3d`, à installer dans Blender.

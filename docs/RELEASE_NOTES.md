## v0.60.0 - 2 janvier 2027

### Nouvelles fonctionnalités

- **Réglages graphiques.** Un panneau au menu propose trois niveaux de qualité, puis chaque réglage à part. Le bouton Estimer mesure votre PC et choisit le niveau.
- **Menu à la manette.** Tout le menu se pilote à la manette, gestionnaire de cartes compris. On se déplace avec les joysticks et on valide avec A.
- **Ombre des montagnes.** Le relief projette son ombre sur le sol, les arbres, les bâtiments et l'appareil. Elle suit le soleil.
- **Façades par région.** 18 façades au lieu de 5 : colombages dans les Landes, moellons en montagne, brique à Toulouse, pierre à Bordeaux et à Paris.
- **HUD à quatre modes.** La touche H ou le bouton B passe du HUD complet aux 4 coins, puis aux lieux avec la minicarte, puis à rien.
- **Feux maritimes.** Quatre bouées devant le port d'Arcachon, la bouée PER au large et le feu du port de La Vigne.

### Changements

- Le menu demande une confirmation avant de fermer le jeu.
- Les pales pivotent avec les commandes et le disque s'incline avec le manche.
- Les arbres sont blancs en altitude quand il neige.
- Le relief demande moins de calcul. En vue pilote sur Ossau, chaque image est plus rapide de 4 à 5 ms.
- En vue pilote, la main gauche ne cache plus les cadrans.
- Les pilotes ont des chaussures à lacets.

### Corrections

- Les pads, la neige et les rochers ne clignotent plus au loin en vue pilote.
- Turbine coupée, les commandes ne font plus bouger l'appareil posé.
- Le pad du port d'Arcachon n'est plus dans l'eau. Ceux de Gavarnie et du Pont d'Espagne sont sur un terrain dégagé.
- Les grandes façades des immeubles ont des fenêtres sur tous leurs longs côtés.
- Les arbres lointains n'ont plus de contour tramé sur la neige.
- Le pied gauche du pilote est centré sur sa pédale.
- Gestionnaire de cartes : Entrée ne supprime plus une carte quand Annuler est choisi.
- Linux : le curseur ne reste plus affiché au lancement sous KDE Wayland.

## v0.59.0 - 30 décembre 2026

### Nouvelles fonctionnalités

- **Modèle libre.** L'Alouette II des archives est maintenant le modèle libre, basé sur celui d'Emmanuel Baranger et refait d'après des photos et le manuel de vol. Elle remplace le modèle commercial. Les quatre livrées sont toujours là.
- **Turbine et rotor.** La turbine, la tête de rotor et les pales sont refaites. Les pales tombent un peu à l'arrêt.
- **Fil de laine.** Un brin rouge devant la verrière montre le dérapage. En vol droit, il est parallèle au montant central. S'il s'en écarte, on corrige au palonnier.
- **Planche de bord.** Cadrans, voyants et pupitre sont à la place indiquée par le manuel. La lampe de la jauge s'allume à 60 litres.
- **Armée de terre.** Marquages de 1985, queue verte, pales à bout rouge, sièges bleu marine et banquette en toile, d'après deux appareils du musée de l'ALAT à Dax.

### Changements

- Le pilote est assis plus haut et voit mieux dehors.
- En vue du poste, on voit le torse du pilote, sa ceinture et son siège.
- Les poignées du cyclique et du collectif sont refaites. Le manche ne cache plus les cadrans.
- L'intérieur de la cabine est noir avec toutes les livrées.
- Les portes ont des cadres plats et des ouïes d'aération. Le nez a ses trappes.
- Les feux de position avant sont refaits. Le feu rouge du toit est à sa place.
- Les pilotes portent une combinaison et des chaussures brunes.
- La peinture brille moins.

### Corrections

- Linux : l'archive démarre de nouveau sur Ubuntu 24.04. Celle de la v0.58.0 demandait un système plus récent.
- Le collectif du copilote est à gauche de son siège.
- Les mains et les pieds des pilotes sont sur les commandes.
- Plus de traînées verticales sur les tôles.
- La procédure de vol mentionne l'embrayage entre la turbine et le rotor.

## v0.58.0 - 28 décembre 2026

### Nouvelles fonctionnalités

- **Projecteur.** Un vrai projecteur est monté sous le nez quand le phare sert (touche G).
- **Barrage d'Artouste.** Il est modélisé, et le lac est remonté à son vrai niveau.

### Changements

- Mode zombies : la marche n'accélère plus au-delà de 1,5 fois. Les jets de pneus suivent toujours la difficulté.
- Les tirs, les explosions, les feux de l'appareil et la tuyère ont une lueur douce, sans contour.
- La nuit, l'hélico est moins éclairé.
- Les cadrans de la planche sont en unités françaises : km/h, centaines de mètres, m/s et litres.
- Les aiguilles ont le moyeu noir et la lame blanche.

### Corrections

- Les zombies ne se superposent plus.
- Tous les zombies marchent avec leurs deux jambes, sans glisser.
- Leurs yeux verts sont à leur place.
- Plus d'arbres en mer ni sur les routes, et plus de pins des Landes en montagne.
- Les feuillus ont un nouveau dessin et la bonne hauteur.
- Plus de filet noir autour des pads.
- La poussière ne disparaît plus d'un coup au bord d'une terrasse.
- L'étiquette du frein rotor ne s'enfonce plus dans la poignée.
- La pression d'huile est bien graduée.
- Le voltmètre, la montre et la jauge de carburant ne dépassent plus de la planche.
- Modèle libre : le collectif est plus bas et ne cache plus les cadrans. Les patins sont noirs sur toutes les livrées.

## v0.57.0 - 25 décembre 2026

### Nouvelles fonctionnalités

- **Arbres.** Ils ont leur vraie hauteur, mesurée par l'IGN, et ne poussent plus sur les routes.
- **Pins des Landes.** Long tronc nu et couronne ronde.
- **Neige.** Un vol sur deux à Ossau, Cauterets et Bigorre.
- **Observatoire du Pic du Midi.** Refait en entier. On peut se poser sur la terrasse.
- **Voie lactée.** Elle se voit la nuit, loin des grandes villes. Il y a aussi moins d'étoiles en ville.
- **Vagues.** La mer a de la houle et de l'écume. Les ports et le bassin d'Arcachon restent calmes.
- **Hélico blanc F-BRHP.** Avec un chat aux magnolias et des pilotes en blanc. Sur le modèle des archives, il remplace "POLICE".
- **Arcachon.** Le phare du Cap Ferret, le wharf de La Salie et les balises du port.
- **Feux de port.** Les balises de Capbreton et d'Arcachon clignotent la nuit.
- **Cabine du modèle libre.** Planche de bord refaite d'après des photos, sièges et ceintures.

### Changements

- La nuit dure autant que le jour. Pour la raccourcir : `lune_vitesse 2` dans `config.txt`.
- Dans le HUD, les fps passent à l'orange sous 30 et au rouge sous 20.
- Le modèle libre a les bonnes proportions et ses pièces autour du moteur.
- Les feux rouges de l'appareil sont refaits d'après des photos.
- Sur le modèle des archives, la tenue des pilotes change avec la livrée.

### Corrections

- Arcachon : le sud de la carte n'avait pas d'arbres.
- Capbreton : les jetées, la passerelle et les balises sont à leur place.
- Ossau et Cauterets : plus de zones blanches côté espagnol.
- Plus de rectangles blancs au large.
- Les cartes graphiques Quadro affichaient "AUTRE" dans le HUD.

## v0.56.0 - 24 décembre 2026

### Nouvelles fonctionnalités

- **Paris en 3D.** De nouveaux monuments et quartiers entiers : la Défense, le Front de Seine, les Invalides, le Centre Pompidou, la BNF, Bercy, l'Opéra Bastille, l'Assemblée nationale, les places Vendôme et de la Concorde, Jussieu, Saint-Eustache, Saint-Sulpice, le palais des congrès. On se pose sur la Grande Arche et on passe dessous.
- **Paris la nuit.** La tour Eiffel est dorée, avec son phare et ses éclats. Les façades des monuments sont éclairées, des fenêtres s'allument dans les tours.
- **Rues éclairées.** Sur toutes les cartes, la lumière des lampadaires monte sur le bas des murs et sur les arbres.
- **Phare.** Touche G ou croix gauche de la manette, dans tous les modes. Il éclaire le sol, la mer, les bâtiments et les arbres.
- **Radios.** `config.txt` accepte plusieurs stations, la touche K passe de l'une à l'autre.
- **Joystick VelocityOne Flightstick** reconnu.
- **Arcachon.** 18 pads de plus, dont les aérodromes d'Andernos et de Biscarrosse.
- La lune est dessinée à partir d'une image de la NASA.

### Changements

- L'appareil repose sur ses patins et penche avec le terrain. La pose automatique garde du collectif jusqu'à ce que les deux patins touchent.
- La démo décolle en translation, incline ses virages et change de livrée à chaque tour.
- Le menu s'ouvre sur la carte de `config.txt`, qui liste maintenant toutes les options en commentaire.
- Sur le modèle libre, livrées Gendarmerie, armée de terre et Protection civile refaites.
- De jour, les murs à l'ombre des immeubles sont moins sombres. Paris prend une teinte de pierre.

### Corrections

- Pont de la Concorde coupé en deux, métro trop haut à Bercy et trop bas à Bir-Hakeim. Les ponts des autres cartes ne sont pas encore refaits.
- Bosse dans le bassin des Tuileries. La pyramide du Louvre et l'arc du Carrousel sont à leur place.
- Les étoiles étaient carrées dans les vues zoomées.
- Les étiquettes de lieux passaient devant l'appareil en vue du sol.

## v0.55.0 - 17 décembre 2026

### Nouvelles fonctionnalités

- **Démarrage d'une vraie Alouette.** La séquence est calée sur des vidéos : relais et démarreur, turbine seule jusqu'à 67 %, embrayage du rotor, puis montée commune. Compter environ 90 secondes. L'aiguille de la turbine suit le sifflement.
- **Nouveau son d'arrêt.** La turbine descend en sifflant, même coupée en plein démarrage.
- **Sons de cabine.** Le cockpit a les siens : graves, chant des engrenages, pales à la bonne cadence, sifflement qui s'efface au plein régime.
- **Vue du sol.** Cinquième vue de la touche C : on regarde l'appareil depuis le bord du pad ou de la route. Le son baisse et perd ses aigus avec la distance.
- **Ombre de l'appareil.** Elle reprend sa vraie silhouette et suit le relief.
- Sur le modèle détaillé, la poignée de frein rotor bouge et l'antenne avant tremble en vol.

### Changements

- Les pales s'entendent une par une quand le rotor est lent.
- Le collectif ne change plus la hauteur du sifflement, seulement le volume.
- La démo prend le démarrage en route, montre le départ et la pose depuis le sol, et tourne moins vite autour de l'appareil.
- À l'extinction, le frein rotor se serre sous 30 % de régime.

### Corrections

- Après un vol quitté en l'air, les aiguilles et les voyants mettaient 2 à 3 secondes à retomber sur la carte suivante.
- Une ligne nette séparait le ciel de la mer au loin.
- Sous Linux, la compilation signale les en-têtes X11 manquants au lieu d'échouer sur GLFW.

## v0.54.0 - 14 décembre 2026

### Nouvelles fonctionnalités

- **Nouveau modèle de l'Alouette.** Le jeu publié vole avec un modèle 3D bien plus détaillé, cabine et poste compris.
- **Poste de pilotage.** La planche suit le manuel de vol, avec ses aiguilles animées et des cadrans éclairés la nuit. Les commandes bougent et les mains du pilote les suivent.
- **Livrées.** Gendarmerie, armée de terre et Protection civile repeignent tout l'appareil, inscriptions comprises. Blanche garde la peinture d'origine du modèle. Touche L ou bouton A pour changer.
- **Reflet du ciel** sur la tôle et la verrière, qui suit l'heure du jour.
- Pour qui compile le dépôt sans le modèle détaillé : la planche du modèle FlightGear est refaite d'après le manuel de vol.

### Changements

- Le feu blanc de queue est remplacé par un feu rouge sous la poutre.
- L'arceau du rotor de queue est jaune sur toutes les livrées.

## v0.53.0 - 17 novembre 2026

### Nouvelles fonctionnalités

- **Départ l'après-midi.** Une case du menu fait partir à midi, pour voir la nuit tomber en vol sans passer par `--heure`.
- **Cadrans éclairés.** Une lampe rouge éclaire chacun des huit cadrans de la planche de bord. Elle s'allume avec les feux de position.
- **Ponts éclairés en ville.** Les lampadaires suivent maintenant les ponts urbains, à la hauteur du tablier. Les ponts de campagne restent noirs.
- **Seuils de piste balisés.** Une barre verte marque le seuil de chaque piste, décalé s'il l'est, et une barre rouge le bout de la chaussée. Les axes de piste viennent d'OpenStreetMap. Les pistes en herbe n'ont pas de balisage.

### Changements

- Au menu, le stick et la croix descendent des cartes jusqu'aux cases à cocher. A ou X cochent la case sous le curseur.

### Corrections

- Le pad de Haut-Lévêque, à Bordeaux, était sur le toit de l'hôpital. Il est maintenant sur l'hélisurface, sur la pelouse au sud.
- Les feux blancs d'aérodrome suivent aussi les trous des surfaces. À Dax, un bord de piste restait noir.

### Cartes

`lampadaires.bin` change de format sur toutes les cartes. Extraire l'archive par-dessus l'ancienne, comme pour la v0.51.0 : les tuiles de détail déjà téléchargées restent valables.

## v0.52.0 - 12 novembre 2026

### Nouvelles fonctionnalités

- **La nuit tombe.** Une fois le soleil couché, le sol, la mer, les bâtiments, les arbres et l'appareil passent à 18 % de leur éclairage. L'option `--heure` (0 à 24, décimale acceptée) choisit l'heure du soleil au lancement, pour voir une ville de nuit sans attendre.
- **Les villes s'allument.** Un lampadaire tous les 30 m le long des rues de la BD TOPO, mais seulement là où il y a des maisons à moins de 50 m : une route urbaine qui traverse les champs reste noire. Chaque lampadaire éclaire la chaussée d'un halo orangé. Les fenêtres des bâtiments s'allument avec leur propre tirage et leur teinte. Tout cela s'allume au crépuscule civil et s'éteint à l'aube.
- **Feux d'aérodrome et de pad.** Un feu blanc tous les 60 m sur le contour des surfaces d'aérodrome. Six feux verts sur le bord de chaque hélipad, chacun avec son halo sur la dalle, comme le veut le balisage des hélistations.
- **Feux de position de l'appareil.** Le feu blanc de queue rejoint le rouge et le vert. Tous trois s'allument la nuit, même turbine coupée.
- **Façades et toits habillés.** Cinq façades (trois maisons, deux immeubles) avec rez-de-chaussée, étages et pignon aveugle. Rangs de tuiles sur les pans, gravier, édicule et climatiseurs sur les terrasses, ombre au pied des murs.
- **Le soleil brille sur l'eau.** Un masque d'eau par carte (lacs, rivières, bassins de la BD TOPO, plus la mer sur les cartes côtières, moins l'estran du bassin d'Arcachon). Clapot, traînée vers le soleil et un peu de ciel en incidence rasante.

### Corrections

- La tôle de l'appareil gardait un éclat blanc la nuit, comme si le soleil brillait encore.
- Les feux de position suivaient une heure fixe (18 h à 6 h) ; ils suivent maintenant le soleil.

### Cartes

Les cartes reçoivent deux fichiers par carte : `eau.png` et `lampadaires.png`, et `lampadaires.bin` change de format. Les tuiles de détail déjà téléchargées restent valables ; extraire l'archive par-dessus l'ancienne, comme pour la v0.51.0.

## v0.51.0 - 10 novembre 2026

### Mise à jour depuis une version précédente

- **Extraire la nouvelle archive par-dessus l'ancienne**, dans le même dossier, en acceptant d'écraser les fichiers. Les tuiles de détail téléchargées depuis le jeu sont rangées dans ce dossier, sous `assets/terrain/<carte>/tuiles`, et pèsent jusqu'à plusieurs gigaoctets : l'archive ne les contient pas, elle les laisse en place, tout comme votre `config.txt`. Extraite dans un nouveau dossier, elle repart sans tuiles, et il faut les retélécharger auprès de l'IGN. Si `tuiles_dossier` pointe ailleurs dans `config.txt`, rien ne change.

### Nouvelles fonctionnalités

- **Toits à deux pans** sur les maisons. Tous les toits étaient plats, et les villages ressemblaient à des blocs de béton. Le faîtage suit le grand côté de la maison, à la hauteur que donne la BD TOPO de l'IGN, avec une pente minimale : 40 degrés pour l'ardoise, 30 pour la tuile. Les pignons montent jusqu'au faîtage et le toit déborde de 40 cm. Les immeubles, les grands bâtiments et les formes irrégulières gardent un toit plat.

### Changements

- **Collectif deux fois plus lent** à la manette : il montait trop vite pour tout le monde. `collectif_sensibilite 1` donne maintenant cette nouvelle vitesse.

### Corrections

- **Cours et arènes bouchées** : les bâtiments troués, comme les arènes de Dax ou les immeubles sur cour, recevaient un toit plein. La cour reste maintenant ouverte, avec ses murs.
- **Toits plats qui débordaient** sur les bâtiments en L ou en U : des pans de toit dépassaient des murs ou laissaient un trou.

## v0.50.0 - 25 octobre 2026

### Nouvelles fonctionnalités

- **Vitesse du collectif réglable** à la manette, par la clé `collectif_sensibilite` de `config.txt`. Un joueur trouvait la manette des gaz de l'Extreme 3D Pro trop vive pour tenir le collectif. À 1, rien ne change ; à 0.3, le levier va trois fois moins vite. Le réglage vaut aussi pour les gâchettes d'une manette classique.

## v0.49.0 - 24 octobre 2026

### Nouvelles fonctionnalités

- **Ponts en 3D** sur dix cartes. Le relief ne connaît pas les ponts : le tablier peint sur la photo plongeait dans le lit du fleuve. Les tabliers viennent maintenant de la BD TOPO de l'IGN, recalés sur le sol LiDAR, et la photo du pont est effacée en dessous. L'aspect reste sommaire, une dalle sans piles ni parapets.
- **Joystick Logitech Extreme 3D Pro** reconnu sous Linux, d'après la correspondance envoyée par un joueur. Torsion au palonnier, gâchette au tir, bouton du pouce au regard. La manette des gaz règle le collectif : immobile au milieu, il monte d'un côté et descend de l'autre.
- **Fenêtres qui s'éteignent** : la part de fenêtres allumées suit l'heure. La ville s'allume vers 21 h, s'éteint jusqu'au creux de la nuit et se rallume avant le lever du soleil.

### Changements

- **Relief d'ensemble** : le jeu lit aussi un `heightmap.bin`, qui passe devant le `heightmap.png`. Un outil C++ peut ainsi fabriquer une carte neuve. Les onze cartes livrées ne changent pas.
- **Manette non reconnue** : le README et la notice invitent à la signaler dans une issue GitHub, pour l'ajouter à la version suivante.

### Corrections

- **Appareil posé trop haut** : il reposait sur le bas des flotteurs, masqués, et flottait 56 cm au-dessus du sol. Il est posé sur ses patins ; vue cockpit, feux, canon et tuyère sont descendus d'autant.
- **Anémomètre** : le cadran n'est pas linéaire, l'aiguille suit maintenant ses graduations.
- **Compas** : la rose n'était pas calée sur le cap. Elle suit le cap boussole, nord à zéro.
- **Tuiles de détail** : leur en-tête faisait 144 octets au lieu des 148 du format DDS, et les outils tiers n'y lisaient que du bruit. Les tuiles déjà téléchargées restent valables.

## v0.48.0 - 9 septembre 2026

### Nouvelles fonctionnalités

- **Fenêtres allumées la nuit** : une fenêtre sur huit environ s'éclaire au coucher du soleil, d'un blanc chaud d'ampoule derrière un rideau. Le tirage est fait dans le shader et non dans la texture, qui est tuilée : une fenêtre allumée dedans le serait sur tous les murs au même endroit.
- **Verrière fêlée** : en mode zombie, le vitrage se casse en écailles jointives à mesure que la vie baisse, jusqu'à la mise en miettes. Un réseau de Voronoï accroché au repère du modèle, donc les fêlures ne bougent pas d'une image à l'autre.
- **Compilation sous macOS** : le simulateur compile et passe ses tests sur Apple Silicon. `build.sh` reconnaît Darwin, saute les vérifications X11 et OpenGL qui n'y ont pas de sens, et explique quoi installer plutôt que de proposer une commande apt. Un utilisateur l'a lancé sur un vrai Mac : il tourne.
- **Archive macOS** publiée à chaque version, à côté de Linux et Windows. Elle est compilée pour Apple Silicon (arm64) et ne tournera pas sur un Mac Intel.

### Changements

- **Contact du sol** : un posé en force entame la vie de l'appareil en mode zombie, en plus du kérosène et sur la même courbe. Le sol ne tue jamais, il laisse toujours 10 % de la jauge ; seuls les zombies achèvent.

### Corrections

- **Choc au sol mal mesuré** : c'est le rapprochement du sol qui compte désormais, et non la vitesse totale. Frôler une plaine à 40 m/s en vol horizontal se lisait comme une arrivée à 40 m/s et coûtait le prix d'un crash.

## v0.47.0 - 6 septembre 2026

### Nouvelles fonctionnalités

- **Diagnostics sous Windows** : les sorties partent à la fois au terminal et à un journal écrit à côté de l'exécutable. Il n'y avait rien jusqu'ici.
- **Sécurité turbine** : la coupure demande d'avoir touché le sol. Au clavier, la touche T est voisine des autres et une pression involontaire mettait en autorotation, sans recours. Rallumer en vol reste permis.
- **Flou des pales** à haut régime.
- **Mode zombie** : la fusée de bonus n'est plus automatique, elle est tirée au sort, de moins en moins souvent au fil des manches. Un tir qui tue au-delà de 150 m rapporte une prime, annoncée avec la distance et cumulable avec le kill multiple. Deux cris de mort distincts selon que l'explosion a lancé une fusée.
- **clip_probe** : outil qui mesure sur un modèle animé la vitesse à laquelle le sol doit défiler pour que les pieds ne glissent pas.

### Changements

- **Régime turbine** : la montée n'est plus une rampe. Le démarreur s'essouffle, l'allumage relance l'accélération, l'arrivée au nominal s'étire ; l'extinction chute d'abord puis traîne. Les durées ne changent pas, seule la forme. Le régime fléchit aussi sous la charge, 2 % au plein pas et 3 % de creux passager sur une action franche au collectif.
- **Vitesse des zombies** calée sur leur animation. Le pack contient neuf animations différentes, dont cinq qui ne se déplacent pas : tout le monde avançait à la même vitesse et le largueur, agrandi 3,2 fois, patinait sur place.
- **Sons du mode zombie** renouvelés.
- **Retour au pad** refusé en arène, comme le mode assisté et le pilote automatique : il refaisait le plein et annulait tout le prix du kérosène.
- **Énumération des cartes graphiques** annoncée comme propre à Linux.

### Corrections

- **Choc au sol** : il vidait le réservoir dès 20 m/s et clouait l'appareil au sol, partie perdue d'un seul contact. Il laisse maintenant la réserve du voyant bas carburant et remet turbine et rotor au régime.
- **Tir à sec** : les sphères bleues naissent des zombies abattus, donc un joueur qui ne pouvait plus tirer ne pouvait plus se ravitailler. Le canon est désormais gratuit sur les cinq derniers litres.
- **Voyant et compteur turbine** qui sautillaient : le seuil jaune tombait pile sur le régime nominal, et le compteur affichait cinq chiffres au tour près.

## v0.45.0 - 22 août 2026

### Nouvelles fonctionnalités

- **Entrée du port de Capbreton en 3D** : les deux môles du chenal du Boucarot, la passerelle en bois de l'estacade sud et les trois feux d'entrée. La maille de la carte, 25 x 38 m, aplatissait les jetées à 0,2 m.

### Changements

- **Ouverture du gestionnaire de cartes** : 0,8 s au lieu de 14,5 s. La fabrication écrit désormais le poids du jeu dans un resume.txt, au lieu de peser des centaines de milliers de fichiers à chaque ouverture.

### Corrections

- **Hélisurfaces à moitié enterrées** : le relief fin passait par-dessus les plateaux de pad, de 0,18 à 0,45 m mesurés. Et l'aplanissement du départ tombait jusqu'à 1 km à côté du pad où l'appareil se pose.
- **Point de départ qui voyageait** : la recherche de replat partait au bout de sa fenêtre pour quelques centimètres, 800 m payés pour 0,20 m sur arcachon.
- **Hélipads de Toulouse** recalés sur l'orthophoto.
- **Repère de l'estacade de Capbreton** : il tombait 110 m au large du bout de la jetée.

## v0.44.0 - 22 août 2026

### Nouvelles fonctionnalités

- **Carte Toulouse** : l'aérodrome de Lasbordes, la Cité de l'espace, la Garonne et le centre-ville (Capitole, Saint-Sernin, les Jacobins, Pont Neuf), sur 12 km de côté. Départ sur l'aire de poser de Lasbordes, hélipads au CHU Purpan et au CHU Rangueil.

## v0.43.0 - 20 août 2026

### Nouvelles fonctionnalités

- **Résolution de la carte dans le HUD** : sous le compteur d'images, une ligne indique si l'orthophoto est tuilée (HR) ou non (LR), et si le relief fin est chargé (3D) ou non (2D).

### Corrections

- **Double appui sur A à la manette** : le bouton ignorait un appui sur deux après un chargement de carte. La manette n'était plus lue pendant le chargement, sa file d'événements débordait et une relâche perdue laissait le bouton vu comme enfoncé.

### Changements

- **Carte banc-pic retirée** : ce banc d'essai du relief fin n'avait plus d'objet et pesait 6,2 Mo.

## v0.42.0 - 20 août 2026

### Nouvelles fonctionnalités

- **Aiguille-bille** : le HUD complet gagne son indicateur de virage, à gauche du variomètre. L'aiguille donne le taux de virage, avec ses repères du virage standard ; la bille dit si le virage est coordonné au palonnier.

### Changements

- **Girouette de dérive** : le fuselage se réaligne sur le vent relatif. L'appareil ne reste plus en crabe après un virage ou un coup de palonnier.

### Corrections

- **Atterrissage automatique sur un pad perché** : la pente d'approche se réfère désormais au niveau du pad. L'appareil passait sous le plateau, puis le contact le remettait dessus d'un coup.
- **Pad et repère du col du Tourmalet** : ils se trouvaient 115 m au sud du col et 33 m plus bas, sur le versant.

## v0.41.0 - 19 août 2026

### Nouvelles fonctionnalités

- **Sphères de bonus sur les kills** : une explosion qui fauche des zombies lance une fusée, qui monte poser une sphère à 50 m du sol. Kérosène pour un kill, vie pour un double, hécatombe pour un triple. Chaque coup de roquette coûte 2 L de carburant, ce qui donne un intérêt au ravitaillement.
- **Trois sons d'éclosion** : la sphère de kérosène, celle de vie et la tête de mort s'annoncent chacune avec le sien, joué là-haut où la sphère apparaît.
- **Sélection de carte en boucle** : dans le menu, après la dernière carte on revient à la première.

### Changements

- **Mode assisté et atterrissage automatique interdits en mode zombie.**
- **Pneus toxiques** : ce que lancent les zombies s'appelait des boulettes.

### Documentation

- **Chaîne du rendu des cartes**, du terrain nu au HR 3D : les quatre étapes, les fonctions en jeu, les formules, les difficultés rencontrées et les sources IGN.

## v0.40.0 - 18 août 2026

### Nouvelles fonctionnalités

- **Cartes améliorées depuis le jeu** : le gestionnaire de cartes fabrique désormais lui-même les tuiles d'orthophoto en haute résolution ET le relief 3D, récupérés auprès de l'IGN sans quitter le simulateur. La colonne Résolution annonce l'état de chaque carte (LR ou HR, 2D ou 3D, partiel, à refaire), et une fabrication interrompue reprend où elle s'est arrêtée.
- **Liserets de diagnostic du relief** : la clé `relief_debug` trace les frontières de la fenêtre de relief, contour du noyau en magenta, contour de l'anneau en cyan, cercles du fondu en orange et jaune, avec leur légende dans le HUD. Le terrain garde ses couleurs, le mode s'utilise en vol.
- **Bandeau VITESSE EXCESSIVE** : alerte rouge clignotante quand la VNE est franchie, du même style que TAUX DE DESCENTE.
- **Nouvelle page de notice, Des cartes plus vraies** : comment améliorer une carte, ce que cela coûte en disque et en temps.

### Corrections

- **Peigne de lames à la frontière des grilles de relief** : sur une arête vue en rasant, les triangles du noyau laissaient voir la corde de l'anneau, prise pour des pics qui se créaient à l'approche.
- **Fenêtre de relief bornée au bord de carte** : au-delà, elle répétait l'orthophoto et lisait le relief de l'autre côté de la carte.
- **Bornes géographiques en double précision** : en simple, l'arrondi décalait le relief de 80 cm sur les versants, et l'orthophoto d'autant.
- **Écran d'analyse animé** : le rouet tourne pendant les mesures, et non plus seulement entre elles.
- **Retour de fabrication** : seule la carte remaniée est remesurée, au lieu des onze.

## v0.33.0 - 12 août 2026

### Nouvelles fonctionnalités

- **Reflets, occlusion et relief sur le modèle** : reflets du soleil et du ciel, occlusion ambiante et carte de relief cuites avec Blender, posées sur la cabine et la planche de bord. La turbine garde la nuance de sa livrée en ressortant presque noire. Coût mesuré : 25,3 Mo de mémoire vidéo pour les textures du modèle, contre 10,7 avant.
- **Bâtiments habillés par paires de faces opposées** : les deux longues faces reçoivent la façade fenêtrée, les pignons un mur plein. Sans attribut de sommet en plus ni dessin supplémentaire.
- **Repères comblés sur toutes les cartes** : plus aucune zone importante sans nom. Chaque carte a été découpée en grille et les cases vides remplies avec des toponymes IGN et OpenStreetMap. Trente-six repères de plus, dont Cestas, Latresne et Artigues autour de Bordeaux, Luz-Ardiden et le pic de Cestrède sur Cauterets, Gourette et le pic de Ger sur Ossau, le parc de la Villette et le Parc des Princes sur Paris.
- **Hélipads recoupés avec les listes officielles** (BD TOPO de l'IGN, hélistations hospitalières de data.gouv.fr) : quatre hélistations manquaient, à Arès, Villenave-d'Ornon, Mérignac-Beutre et Pau-Pyrénées.
- **Saubrigues** ajoutée à la côte landaise.

### Changements

- **Flux transversal adouci**, de 900 à 450 N.m. Le roulis à gauche au passage en translation restait à contrer d'une pointe de cyclique, mais il arrivait comme une embardée que le rappel d'assiette rattrapait ensuite tout seul.
- **Refroidissement de la tuyère** : la TMP revenait à l'ambiante en une demi-minute. Elle décroche maintenant vers 250 degrés en quelques secondes, puis suit la chaleur du métal : environ 95 degrés cinq minutes après la coupure, 40 au bout de dix.

### Corrections

- **Écran des cartes** : le seuil HR/LR n'était pas celui du moteur, un jeu de tuiles entre les deux s'affichait LR alors qu'il était bien chargé. Les deux passent maintenant par la même règle.
- **Jeu de tuiles interrompu** : un niveau serré inachevé laissait la carte annoncée entière, et une fabrication lancée en ligne de commande ne posait aucun témoin. Les deux chemins posent désormais le même.
- **Golf de Saint-Paul-lès-Dax** retiré : il n'y a pas de parcours à cet endroit, l'orthophoto montre de la forêt.
- **Pitié-Salpêtrière** et **Bordeaux-Mérignac** recalés sur leur aire de poser officielle, à 290 et 233 m de leur ancien point.
- **Magescq** retirée de la côte landaise : la commune est à 6,6 km à l'est du bord de la carte.

### Documentation

- `docs/HELIPADS.md` réécrit : les deux listes officielles, leurs pièges (une erreur de coordonnées connue dans la liste hospitalière) et le nettoyage à faire avant d'ajouter un point.

## v0.32.0 - 9 août 2026

### Nouvelles fonctionnalités

- **Regard du pilote en vue cockpit** (manette) : L3 maintenu, puis stick droit pour tourner la tête. Relâcher ramène la vue vers l'avant.
- **Radio internet à la manette** : croix directionnelle droite pour allumer ou couper, haut/bas pour la balance radio/hélico.
- **Collectif gradué en degrés de pas**, comme la machine : 6 à 15 degrés, stationnaire à 11, butée élastique à 14,5 signalée en jaune, secours à 15. Le cadran et le coin du HUD affichent le pas réel.
- **Régime de décollage** : en altitude la turbine tient un plancher de puissance, ce qui porte le plafond de stationnaire hors effet de sol à 4078 m au lieu de 3090. La tuyère chauffe d'autant, et l'alarme TMP dit quand il est temps de redescendre.
- **Indicateur de zone hauteur-vitesse**, optionnel : clé `zone_hv` de `config.txt`, éteint par défaut.

### Changements

- **Enveloppe de vol refaite.** La montée, la vitesse maximale et l'assiette de croisière sortent maintenant d'un bilan de puissance, au lieu d'être trois réglages séparés qui se contredisaient. L'appareil pique de 8 degrés en croisière au lieu de 20, plafonne à 188 km/h en palier, et grimpe à 9,8 m/s au niveau de la mer.
- **Montée en montagne** : le vario était bloqué vers 1 m/s sur la carte ossau, qui en devenait injouable. Il monte à 7,9 m/s au décollage, et le plafond passe de 2300 à 3300 m.
- **VNE en altitude** moins sévère : la limite reste pleine jusqu'à 1829 m, comme au placard de l'appareil, au lieu de baisser dès le niveau de la mer.
- **Approche automatique** un peu plus douce : la décélération commence plus tôt, la cellule freinant moins qu'avant.

### Corrections

- **Radio internet** : léger gel à l'extinction, le temps que le thread réseau se termine.
- **Mode zombie optionnel** retiré du menu (touche Z) : sans effet, faute de carte compatible non dédiée.
- **Arbres sur les aires de poser** : le dégagement était centré à côté du pad, et les pads autres que celui de départ n'en avaient aucun. Aucun arbre à moins de 50 m d'un pad, sur toutes les cartes.

### Documentation

- Sources chiffrées de l'Alouette II (`REFERENCES.md`), et données de référence dans `docs/technique/` : chaque valeur porte sa source et ses conditions, les sources qui divergent sont conservées toutes les deux.
- **Planches du manuel de vol allemand** reconstituées avec leurs figures (`docs/technique/planches-manuel-vol.pdf`) : montée, carte moteur, puissances de décollage, butées de pas, VNE, domaine d'autorotation, masses maximales avec et sans effet de sol.

## v0.31.0 - 8 août 2026

### Nouvelles fonctionnalités

- **Couleur des toitures lue dans l'orthophoto** : le zinc parisien, la tuile landaise et la tôle des hangars sortent tels quels, au lieu d'une palette de tuiles unique qui couvrait Paris de terre cuite.
- **Quatre monuments de Paris de plus** : Grand Palais, palais de Chaillot, palais du Luxembourg et École militaire.
- **Cap du marquage H des hélipads**, facultatif, dans `helipads.txt`. Le pad d'Hossegor regarde désormais l'ouest.
- **Brume réglable** par les clés `brume_debut` et `brume_fin` de `config.txt`.
- **Notice** : une page sur la mise à jour du jeu, et ce que deviennent les tuiles déjà téléchargées.

### Changements

- **Option `souffle` retirée** : le souffle rotor est toujours actif.

### Corrections

- **Curseur de la souris** visible pendant le chargement d'une carte.
- **Heure de départ** : la deuxième carte d'une session partait à 8h plus tout le temps déjà joué, soit en pleine nuit.
- **Hélipad de départ** dessiné deux fois quand la carte en déclarait un au même endroit.

## v0.30.3 - 8 août 2026

### Nouvelles fonctionnalités

- **Trois monuments de Paris de plus** : Tour Saint-Jacques, Sainte-Chapelle et palais du Louvre, chacun posé après vérification visuelle. Position du Louvre approximative, comme les Invalides ou le Front de Seine.
- **Tour de contrôle de Dax-Seyresse** : nouveau lieu remarquable, signalé par un pilote.

### Corrections

- **Panneau combat du mode zombie** : recouvrait le ruban d'altitude et le cadran V/S en Super HUD depuis leur passage à droite (v0.30.2). Déplacé en haut à droite, seul coin encore libre.
- **Fond du premier écran de chargement** : ne se chargeait jamais, un chemin relatif utilisé avant que le dossier des ressources soit connu.

## v0.30.2 - 2 août 2026

### Nouvelles fonctionnalités

- **Nouvelle disposition du Super HUD** : collectif et IAS en bas à gauche, altitude et vario à droite (aiguille du vario repartant de l'horizontale comme un vrai VSI, avec un repère en pointillés à la valeur médiane), groupe central réduit à la turbine, au NR, à la température et au carburant. Disposition demandée par un pilote réel.

### Corrections

- **Virage coordonné** : avec de la vitesse, incliner au cyclique latéral tourne maintenant le nez dans le même sens, comme un avion. Au stationnaire, le cyclique latéral incline seulement l'appareil, qui part en crabe, pratique pour se décaler au posé. Retour d'un pilote réel.
- **Gamepad Freebox et autres manettes DragonRise PC TWIN SHOCK** : elles n'étaient pas reconnues du tout. Les correspondances existantes les décrivaient avec cinq axes alors qu'elles n'en exposent que quatre, ce qui suffisait à les faire rejeter en bloc et à laisser le simulateur sans aucune commande. Un fichier de correspondances propre au projet, chargé après la base communautaire et prioritaire sur elle, corrige le tir sans toucher à cette dernière. Attention, ces manettes exigent le mode analogique : diode éteinte, le stick droit ne pilote pas le palonnier mais recopie les quatre boutons de face.
- **Outil `gamepad_probe`** : il affiche désormais le GUID SDL de chaque manette, son état brut en permanence, et le relevé des amplitudes parcourues par chaque axe depuis le lancement. De quoi distinguer un axe mort d'un axe centré, et écrire la ligne de correspondance d'une manette inconnue.

## v0.30.1 - 2 août 2026

### Nouvelles fonctionnalités

- **Quatre monuments de Paris de plus** : Église de la Madeleine, tour Montparnasse, Grande Arche de la Défense et Hôtel de Ville, chacun posé après vérification en vol.

### Corrections

- **Palonnier plus vif** : le couple de lacet à pleine commande était retombé trop bas et rendait le virage sur place poussif ; l'appareil tourne de nouveau sur lui-même à environ 50 degrés par seconde.
- **Curseur de la souris** : il restait affiché au lancement tant qu'on ne bougeait pas la souris. Il est désormais masqué à l'entrée en vol et rendu au retour au menu, où les clics en ont besoin.
- **Grande Arche de la Défense** : orientation corrigée d'un quart de tour, son emprise carrée ne disant rien du sens du passage, et échelle revue, le modèle étant écrasé de 6 % en profondeur par rapport au monument.

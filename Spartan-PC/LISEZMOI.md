# Mode d'emploi

[English](README.md) · **Français** · [Présentation du projet](../README.fr.md)

Ce dossier est le jeu : les lanceurs, et tout ce que `setup` construit. Vous pouvez le copier en entier sur un autre ordinateur.

**À garder pour vous.** Une fois le jeu construit, les programmes, les textures et `boutons-xbox/` contiennent son code et ses images : ne les partagez pas et ne les mettez pas en ligne.

## Jouer

- **Windows** : double-cliquez sur `Spartan.exe`. Dans Steam, ajoutez-le avec « Ajouter un jeu non-Steam » ; `--fullscreen` dans les options de lancement démarre en plein écran. `Spartan.cmd` lance le jeu de la même façon, avec une fenêtre noire de plus : `Spartan.exe` s'en sert, gardez les deux.
- **Linux** : ouvrez « Spartan-forever » dans le menu des applications (rubrique Jeux), ou lancez `./Spartan.sh`. Dans Dolphin, double-cliquez sur « Spartan-forever », puis choisissez « Lancer » ; un clic droit propose « Démarrer en plein écran ». Pour le mode Jeu de Steam, ajoutez `Spartan.sh` comme jeu non-Steam.

L'image du disque (`.iso`) doit se trouver dans ce dossier ou dans le dossier juste au-dessus. S'il y en a plusieurs, le lanceur prend celle du jeu européen (SLES-53393) ; s'il n'y a qu'un autre disque, il le dit.

Pour un autre ordinateur, copiez ce dossier (environ 4,7 Go, sans `ancienne-version/`) et votre `.iso`. Sous Linux, lancez une fois `outils/lanceur-kde.sh` après un déplacement : il refait l'entrée du menu.

Au démarrage, choisissez la langue, puis « Mode 60Hz » si votre écran est à 60 Hz ou plus : le mouvement est plus régulier qu'en 50 Hz.

## Commandes

Une manette branchée fonctionne directement. Au clavier (AZERTY) et à la souris, voir la dernière colonne :

| Manette PS2 | Manette Xbox | Clavier et souris |
|---|---|---|
| Stick gauche | stick gauche | Z Q S D |
| Stick droit | stick droit | I J K L |
| Croix directionnelle | croix directionnelle | flèches |
| Croix | A | Espace ou Entrée |
| Rond | B | E |
| Carré | X | clic gauche |
| Triangle | Y | clic droit |
| L1, R1 | LB, RB | Maj gauche, F |
| L2, R2 | LT, RT | A, R |
| L3, R3 | clic sur le stick gauche, droit | X, C |
| Start, Select | Menu (☰), Affichage (⧉) | Échap, Tab |

| Touche | Effet |
|---|---|
| F1 | menu rapide : résolution, textures ×4 oui ou non, 16:9, 120 images par seconde, son, touches. À la manette : Select, puis Start |
| F2 | aspect de l'image : douce, pixels nets, ou accentuée |
| F3 | compteur de FPS, en petit en haut à gauche |
| F5, F8 | sauvegarde rapide, reprise |
| F11 | plein écran |
| T, maintenue | avance rapide, jusqu'à quatre fois plus vite |

## Réglages

Le menu F1 les écrit dans `partie/keys.ini`. Si vous effacez ce fichier, le lanceur remet les réglages de départ.

- **Résolution** (*Resolution*) : jusqu'à 8 fois celle de la console. Si l'ordinateur est trop juste, descendez à 3 ou 2.
- **Images par seconde** (*Pictures a second*) : 60 comme sur la console, ou 120 pour un écran qui en montre autant (50 ou 100 si vous avez choisi le mode 50 Hz). Le jeu garde sa vitesse, effets et vibrations compris. C'est deux fois plus de travail : si l'ordinateur ne suit pas pendant cinq secondes, le jeu revient à 60 jusqu'au prochain démarrage.
- **16:9** (*Widescreen*) : on voit plus large. La 3D, les menus et les textes gardent leurs proportions ; pendant la partie, la vie, la boussole et les ennemis s'affichent dans les coins de l'écran.
- **Aspect de l'image** (*Picture look*, F2) : *Soft* est l'image normale, *Crisp* montre des pixels nets, *Sharp* accentue les détails.
- **Image entière** : le jeu dessine une image de 448 lignes, puis la réduit à 224 pour les télévisions de son époque. Le programme montre l'image d'avant cette réduction. `PS2_GS_FIXES=wholePicture=0` rend l'image de la télévision.
- **Sols et murs** : les lanceurs demandent un filtrage plus fin des textures vues de loin, sinon les joints des dalles deviennent des pointillés. `PS2_GS_FIXES=mipmap=1` rend le réglage du jeu.
- **Boutons** : le jeu montre A, B, X et Y, et ses textes disent LB, LT, RB et RT. « START » garde son nom : c'est la touche Menu (☰). Les symboles PlayStation reviennent si une manette PlayStation est branchée au lancement, sans manette Xbox, ou si vous coupez les textures ×4. Pour choisir vous-même, lancez avec `BOUTONS=playstation` ou `BOUTONS=xbox` : dans Steam, `BOUTONS=playstation %command%` ; sous Windows, `set BOUTONS=playstation` avant `Spartan.cmd`.
- **Langue des messages** : celle du système, en français ou en anglais. `LANGUE=fr` ou `LANGUE=en` force le choix. Le menu F1, qui vient du traducteur, est en anglais.

## Sauvegardes

`partie/spartan.ps2` est la carte mémoire, au format de PCSX2. Sans elle, le jeu en crée une : à la première sauvegarde, il propose de la formater, puis demande confirmation. Répondez « Oui » à chaque fois : c'est « Non » qui est choisi au départ.

Une carte de PCSX2 marche aussi : mettez-la là, sous ce nom. L'installation ne touche jamais à `partie/` : vos sauvegardes, vos réglages et vos journaux restent quand vous mettez à jour.

F5 garde le jeu entier tel qu'il est, et F8 le reprend. Ces sauvegardes rapides peuvent ne plus marcher avec une nouvelle version : sauvegardez aussi dans le jeu avant de mettre à jour.

## Textures

- `textures/` : le pack utilisé par le jeu, 1 688 fichiers aux noms de PCSX2.
- `textures-png/` : les 472 mêmes images en PNG, à regarder ou à retoucher. `noms.csv` donne pour chacune ses noms dans le pack.
- `boutons-xbox/` : les deux images où le jeu prend ses boutons, avec A, B, X et Y. Le lanceur les pose dans `textures/` ou les en retire. La copie de l'image du disque aux touches Xbox est dans le même dossier.

Elles paraissent à moitié transparentes dans une visionneuse : c'est normal, 128 veut dire opaque sur PS2.

Pour mettre votre propre version d'une texture, placez votre PNG dans `textures/` sous son nom PCSX2 et retirez le fichier `.dds` du même nom. Pour les deux images des boutons, retirez aussi les fichiers `.dds` de `boutons-xbox/`, sinon le lanceur remet les siens.

Deux retouches suivent l'agrandissement : les bords transparents (feuillages, cheveux) ne prennent plus de liseré noir, et les couleurs d'origine sont rétablies là où le modèle les décalait.

## Version installée

`./Spartan.sh --version`, ou `Spartan.exe --version` sous Windows, donne le numéro de version, le commit des programmes et la version du traducteur. Sous Linux, il vérifie aussi que le programme installé est bien celui-là.

## Chaque étape à la main

`setup.sh` et `setup.cmd` lancent ces scripts pour vous. Tout part de votre image du disque.

```sh
outils/construire.sh "../votre disque.iso" ~/travail-spartan   # les deux programmes, 5 à 10 minutes
outils/installer.sh  ~/travail-spartan                         # les met dans ce dossier
outils/lanceur-kde.sh                                          # l'entrée du menu
outils/textures.sh   "../votre disque.iso" ~/travail-spartan   # textures et boutons Xbox, 30 minutes sur un Ryzen 7 5800X ; puis installer.sh de nouveau
```

```bat
outils\construire.cmd "..\votre disque.iso" C:\spartan -Installer
outils\textures.cmd   "..\votre disque.iso" C:\spartan
outils\construire.cmd "..\votre disque.iso" C:\spartan -Installer
```

Sous Windows, la troisième ligne met les textures en place ; elle prend quelques secondes, car le jeu est déjà construit. Choisissez un chemin court pour le dossier de travail : Windows s'arrête à 260 caractères.

Si une étape échoue, le script montre la fin de son journal et dit où il est. Les programmes remplacés vont dans `ancienne-version/`. Les textures ne sont copiées que s'il n'y en a pas encore, pour garder vos retouches : pour prendre un nouveau pack, déplacez d'abord `textures/` et `textures-png/`. Si vous mettez votre propre image `icone.png` dans ce dossier, le jeu et son lanceur la prennent comme icône.

Le programme Linux demande glibc 2.39 ou plus, donc un système de 2024 ou plus récent. `COEURS=4` limite le nombre de cœurs employés par une construction.

## Les corrections

Le traducteur est [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp), à une version précise, avec huit corrections rangées dans `outils/corrections/` :

| Correction | Ce qu'elle fait |
|---|---|
| `16-9-valeur-du-jeu` | Sans elle, le décor 3D disparaît quand le 16:9 est désactivé |
| `compteur-fps` | Le compteur de FPS (touche F3 et menu F1) |
| `demarrage-simultane` | Sans elle, le programme Linux peut s'arrêter au lancement si une autre copie démarre au même instant |
| `fermeture-session` | Sans elle, le programme Linux peut planter si la session graphique se ferme pendant le jeu |
| `image-entiere` | Montre les 448 lignes que le jeu dessine, et non les 224 qu'il en tire pour une télévision |
| `interface-16-9` | Garde les proportions des menus, des textes et de l'affichage de la partie en 16:9 |
| `sols-nets` | Sans elle, le filtrage des sols et des murs abîme les images qui ne sont pas dans le pack |
| `vers-120-images` | 120 images par seconde, à la vitesse normale du jeu. Elle va avec `outils/pas-de-temps.pnach` : les instructions du jeu qui comptent en pas, en deux versions |

<p align="center"><img src="docs/images/banner.svg" alt="Spartan-forever" width="100%"></p>

<p align="center">
  <a href="https://github.com/totorock-91/Spartan-forever/releases/latest"><img alt="Dernière version" src="https://img.shields.io/github/v/release/totorock-91/Spartan-forever?color=c98f3f&label=version"></a>
  <a href="https://github.com/totorock-91/Spartan-forever/actions/workflows/construction.yml"><img alt="Construction sous Linux et Windows" src="https://github.com/totorock-91/Spartan-forever/actions/workflows/construction.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/totorock-91/Spartan-forever/actions/workflows/controles.yml"><img alt="Contrôles" src="https://github.com/totorock-91/Spartan-forever/actions/workflows/controles.yml/badge.svg?branch=main"></a>
  <img alt="Linux et Windows" src="https://img.shields.io/badge/Linux%20%C2%B7%20Windows-x86--64-1d2634">
  <a href="LICENSE"><img alt="Licence : GPL 3 ou ultérieure" src="https://img.shields.io/badge/licence-GPL--3.0--or--later-b3262a"></a>
</p>

<p align="center">
  <a href="https://recomplauncher.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>
</p>

<p align="center"><a href="README.md">English</a> · <b>Français</b></p>

<p align="center">
  <a href="#installer">Installer</a> ·
  <a href="#ce-que-vous-avez">Ce que vous avez</a> ·
  <a href="#la-comparaison">La comparaison</a> ·
  <a href="#ce-qui-est-vérifié">Ce qui est vérifié</a> ·
  <a href="#commandes">Commandes</a> ·
  <a href="#comment-ça-marche">Comment ça marche</a>
</p>

**Jouez à *Spartan: Total Warrior* sous Linux et Windows, avec un vrai programme construit sur votre ordinateur depuis votre propre disque PlayStation 2.** Le code du jeu est traduit en C++ à l'avance, puis compilé pour votre processeur. Il ne faut ni console, ni BIOS.

> [!IMPORTANT]
> **Il faut l'image de votre propre disque**, l'édition européenne (SLES-53393). Il n'y a ici ni code, ni image, ni son du jeu, ni rien qui en soit tiré. Ce que ces outils fabriquent sur votre ordinateur, lui, contient le jeu : gardez-le pour vous.
>
> Ce projet de fan n'est ni affilié à SEGA ou à Creative Assembly, ni approuvé par eux. *Spartan: Total Warrior* est une marque de ses propriétaires.

## Ce que vous avez

- **120 images par seconde**, à la vitesse normale du jeu, pour les écrans de 120 Hz ou plus. Ou 60, comme sur la console.
- **Jusqu'à 8 fois la résolution** (4 096 × 3 584), et toutes les lignes de l'image. Le jeu dessine 448 lignes, puis les réduit à 224 pour les télévisions de 2005. Ici, vous voyez ce qu'il a dessiné.
- **Un vrai 16:9** : on voit plus large. Les menus et les textes gardent leurs proportions, et l'affichage de la partie va dans les coins.
- **Des textures quatre fois plus grandes** : les 472 images du disque, agrandies sur votre ordinateur par un modèle de Real-ESRGAN.
- **Les boutons PlayStation ou Xbox**, dans les images et dans les textes du jeu, selon la manette que vous tenez. Prenez-en une autre : ils changent en pleine partie.
- **Une vraie caméra à la souris** : elle tourne d'autant que la souris bouge, de haut en bas aussi, sans la limite de vitesse du stick.
- **Sauvegardes rapides, avance rapide, netteté réglable, compteur de FPS, touches modifiables**, et une carte mémoire que PCSX2 lit aussi.

<p align="center"><img src="docs/images/lines.png" alt="Le même dessin trois fois : flou et en escalier, en escalier, puis lisse" width="100%"></p>
<p align="center"><sub>Un dessin inventé, pas une image du jeu. À gauche : 224 lignes, ce que recevait une télévision. Au milieu : les 448 lignes que le jeu dessine. À droite : 8 fois la résolution.</sub></p>

## La comparaison

D'autres personnes portent aussi ce jeu sur ordinateur. Voici où en étaient les projets le 2 janvier 2027, d'après leurs propres pages :

| | **Spartan-forever** | [Port Mac](https://github.com/ze-castro/spartan-total-warrior-recomp) | [SpartanRecomp-Win](https://github.com/Andr995/SpartanRecomp-Win-) | [phalanx](https://github.com/CaduGimenes/phalanx) | [Total Spartan 2](https://github.com/iiFoox/Total-Spartan-2-Remaster) |
|---|---|---|---|---|---|
| Version | 2.2.0 | 1.1.0 | 1.0.3 | 2.0.0 | 23 novembre 2026 |
| Disque | PlayStation 2, Europe | Xbox, Europe | Xbox, Europe | Xbox, Europe | PlayStation 2, États-Unis |
| Marche sur | **Linux et Windows** | Mac | Windows | Linux, Windows en cours | Windows |
| Missions essayées | **les 14** ¹ | 1 sur 14 | 1, et une deuxième se charge | pas encore joué | non précisé |
| Arènes essayées | **les 6** ¹ | 1 sur 6 | non précisé | pas encore joué | non précisé |
| Résolution, jusqu'à | **4 096 × 3 584** | 2160p | 2160p | 2160p | 4K |
| Images par seconde | **60 ou 120** | **60 ou 120** | 60 | 60 | 60 ou plus |
| 16:9, affichage aux bonnes proportions | oui | oui | oui | oui | oui |
| Textures agrandies | **faites depuis votre disque** | non | non | non | avec un pack à trouver soi-même |
| Sauvegardes rapides | **oui** | non | non | non | **oui** |
| Fenêtre de réglages avant le jeu | non, un menu dans le jeu (F1) | **oui** | **oui** | **oui** | **oui** |
| Programme prêt à télécharger | un fichier sous Linux, un script sous Windows : les deux construisent le jeu depuis votre disque | **oui** | **oui** | **oui** | non |
| Deux joueurs | non | non | non | **à l'essai** | non |

¹ Par un programme qui appuie au hasard sur les boutons, deux minutes et demie dans chacune. Personne n'a encore joué cette version en entier : voir [ce qui est vérifié](#ce-qui-est-vérifié).

**En bref** : c'est le seul qui joue le disque PlayStation 2 européen, et le seul dont chaque mission et chaque arène a été lancée. C'est aussi celui qui dessine à la plus haute résolution, et il fait lui-même les textures agrandies. Avec un disque Xbox, ou sur un Mac, prenez l'un des autres : ils font ce que celui-ci ne sait pas faire.

## Installer

**Il vous faut :**

- **L'image du disque** : SLES-53393, vendu en Europe et en Australie, en français, anglais, allemand, espagnol et italien, dans un fichier `.iso`. Une bonne copie fait 2 199 420 928 octets, et son MD5 est `491931ef831f87bb22cceef3aca14871`. Les autres éditions ne marchent pas.
- **Un processeur qui connaît l'AVX2** : Intel Core depuis 2013 environ, ou AMD Ryzen. Et une carte graphique avec Vulkan (Linux) ou Direct3D 11 (Windows).
- **De la place** : 5 Go sous Windows, 2 Go sous Linux, et 3 Go de plus pour les textures.

### Windows 10 ou 11

[Téléchargez la dernière version](https://github.com/totorock-91/Spartan-forever/releases/latest), le fichier qui finit par `windows-x64.zip`, et extrayez-la. Mettez votre fichier `.iso` dans son dossier, puis double-cliquez sur **`setup.cmd`**. Il va chercher les outils de construction (343 Mo, dans un dossier que vous pourrez supprimer), construit le jeu en 5 à 10 minutes, puis propose les textures et un raccourci. Jouez ensuite avec `Spartan-PC\Spartan.exe`.

Windows peut se méfier d'un fichier venu d'Internet : choisissez « Informations complémentaires », puis « Exécuter quand même ». Si le « Contrôle intelligent des applications » est activé (sur certains PC sous Windows 11), il peut bloquer le jeu : fabriqué sur votre ordinateur, Windows ne le connaît pas. L'installation vous prévient avant de commencer.

### Linux

[Téléchargez la dernière version](https://github.com/totorock-91/Spartan-forever/releases/latest), le fichier qui finit par `.AppImage`. Rendez-le exécutable (dans ses propriétés, ou avec `chmod +x`) et ouvrez-le. Choisissez votre fichier `.iso`, puis « Construire et jouer » : le jeu est prêt en 2 à 5 minutes, et s'ouvre directement les fois suivantes.

Rien à installer, rien à télécharger : le compilateur et les outils des textures sont dedans. Il faut un système de 2022 ou plus récent : Ubuntu 22.04, Debian 12, Fedora, Arch, Bazzite. Ce qu'il fait est dans `~/.local/share/spartan-forever`. S'il ne s'ouvre pas, il manque FUSE : lancez-le avec `--appimage-extract-and-run`.

Pour construire plutôt depuis ce dépôt, lancez `bash setup.sh` : il fait les deux programmes dans un conteneur, en 5 à 10 minutes. Il faut `podman`, `git`, `python3`, `curl`, 5 Go et un système de 2024 ou plus récent. Pour jouer, il faut alors SDL2 et shaderc : `sudo apt install libsdl2-2.0-0 libshaderc1`, `sudo dnf install SDL2 libshaderc` ou `sudo pacman -S sdl2-compat shaderc`. Bazzite a déjà tout.

### Avec RecompLauncher

[RecompLauncher](https://recomplauncher.com) peut faire tout cela depuis sa fenêtre, sur les deux systèmes : choisissez votre `.iso`, cochez les textures si vous les voulez, puis appuyez sur Play. Les principaux réglages sont sur la page du jeu, et il garde des copies de votre carte mémoire. Ce qu'il construit et vos sauvegardes sont dans le dossier `recompdata` du dossier du jeu.

### Ensuite

Les textures prennent une demi-heure sur un processeur rapide, davantage sur un portable. Elles ne se servent pas de la carte graphique, et vous pouvez jouer en attendant. Pour mettre à jour sous Linux, ouvrez la nouvelle AppImage à la place de l'ancienne. Sous Windows, extrayez la nouvelle version par-dessus l'ancien dossier, puis relancez `setup`. Vos sauvegardes, vos réglages et vos textures restent.

Pour Steam, ajoutez l'AppImage ou `Spartan.exe` comme jeu non-Steam ; l'option `--fullscreen` démarre en plein écran. Le reste est dans le [mode d'emploi](Spartan-PC/LISEZMOI.md) : tous les réglages, les sauvegardes, chaque étape à la main.

## Commandes

Une manette fonctionne dès qu'elle est branchée ou connectée en Bluetooth, et vibre si vous l'activez dans les options du jeu. Si vous en avez deux, celle sur laquelle vous appuyez joue. Les touches sont celles d'un clavier AZERTY, et se changent dans le menu F1 :

| | PlayStation | Xbox | Clavier et souris |
|---|---|---|---|
| Marcher, courir | stick gauche | stick gauche | Z Q S D |
| Caméra | stick droit | stick droit | souris, ou I J K L |
| Attaque précise, valider | Croix | A | clic gauche, ou Entrée |
| Attaque circulaire | Rond | B | clic droit |
| Sauter, retour | Triangle | Y | Espace |
| Utiliser, achever un ennemi à terre | Carré | X | E |
| Bouclier, en le tenant | L2 | LT | Maj gauche |
| Arc, en le tenant | L1 | LB | A |
| Puissance, en la tenant | R2 | RT | F |
| Rage, en la tenant | R1 | RB | R |
| Armes, menus | croix directionnelle | croix directionnelle | 1 2 3 4, ou flèches |
| Pause | Options (Start) | Menu | Échap |

Avec le bouclier, l'arc, la puissance ou la rage, les deux attaques changent, et un saut avec le bouclier devient une roulade. Le menu de pause donne la liste complète. Arc en main, le stick droit ou la souris passe à la cible suivante.

<img src="docs/images/menu.png" alt="Le menu F1, avec la résolution, le 16:9 et les 120 images par seconde" width="340" align="right">

- **F1**, ou Select (Share, Affichage) puis Start, ouvre le menu. Les choix sont gardés.
- **F2** change l'aspect de l'image : douce, pixels nets, ou accentuée.
- **F3** affiche le compteur de FPS.
- **F5** et **F8** sauvegardent et reprennent aussitôt, n'importe où.
- **F11** passe en plein écran.
- **T**, maintenue, va jusqu'à quatre fois plus vite.

Au démarrage, choisissez la langue, puis « Mode 60Hz » si votre écran est à 60 Hz ou plus. Les 120 images par seconde sont dans le menu F1, comme le 4:3.

À la première sauvegarde, le jeu propose de formater la carte mémoire neuve, puis demande confirmation. Répondez « Oui » à chaque fois : c'est « Non » qui est choisi au départ.

Si le jeu est trop lent, baissez la résolution dans le menu F1. À 120 images par seconde, il revient tout seul à 60 quand l'ordinateur ne suit pas.

<br clear="right">

## Ce qui est vérifié

Dernier contrôle le 2 janvier 2027, avec la version 2.1.0 :

| | |
|---|---|
| Missions et arènes | Les 14 missions et les 6 arènes démarrent. Un programme a joué au hasard deux minutes et demie dans chacune, puis recommencé à 120 images par seconde : pas de plantage ni de code manquant, et l'affichage est bon, même dans un combat de boss |
| Joué à la main | La première mission seulement, plusieurs fois, sous Linux avec une manette Xbox, à pleine vitesse, avec des versions précédentes |
| Manettes, souris | Les boutons ont été regardés dans le vrai jeu, en anglais et en français, et contrôlés dans la mémoire des 20 niveaux. Le changement de manette a été essayé avec une DualSense, une DualShock 4 et une manette Xbox imitées. Personne n'a encore tenu une vraie manette PlayStation. La caméra à la souris a été essayée dans une arène, en pause et à l'arc |
| 120 images par seconde | Le héros court les mêmes 31 mètres dans le même temps qu'à 60, à 8 centimètres près. Les coups, les traînées des épées, le son, les vibrations, le sang, les orbes de soin, les jauges et les menus gardent aussi leur vitesse. Le jeu n'est pas plus dur : dans une arène, un héros immobile a reçu 267 coups à 120 et 262 à 60, en 32 essais chaque fois |
| Sauvegarde | Le jeu formate une carte mémoire neuve, sauvegarde, et retrouve ses données après un redémarrage. Essayé par un programme, pas encore dans une vraie partie |
| Linux | Joué sur Bazzite (Fedora 45) avec une carte graphique AMD. Une version précédente a aussi démarré et affiché ses menus sur des copies neuves d'Ubuntu 24.04 et 26.04, de Debian 13, d'Arch et de Fedora 44 |
| Windows | GitHub construit chaque version sous Windows et vérifie les images d'un petit jeu inventé, dessiné de la même façon que celui-ci. Sous Linux, avec Wine, le programme Windows calcule exactement ce que calcule le programme Linux. Le vrai jeu a été construit sur un portable Windows 10, où une version précédente a rejoué des parties enregistrées dans une fenêtre cachée. Il n'y a pas encore été joué à la main |
| AppImage | Elle a construit et lancé le vrai jeu sous Bazzite. Avec un petit jeu inventé, et sans réseau, elle a fait de même sur des copies nues d'Ubuntu 22.04, de Debian 12, d'Arch et de Fedora 45, et dans un Flatpak. GitHub la fait pour chaque version, et contrôle ses images |
| RecompLauncher | L'AppImage est passée par RecompLauncher 0.95 Beta 3 sous Bazzite, de l'ajout au jeu : disque contrôlé, installation annulée puis refaite, Play, fermeture. Il affiche « Prise en charge complète ». Sous Windows, GitHub lance les scripts comme le fait le lanceur, avec une fausse construction ; le lanceur lui-même n'y a pas été essayé |
| Vitesse | En ×8 avec les textures, sur un Ryzen 7 5800X et une Radeon RX 9070 XT : 120 images par seconde dans la plus grosse bataille de la première mission. Chacune demande 5 ms, sur les 8,3 disponibles. Sur un portable à puce graphique intégrée (Ryzen 5 5500U), une version précédente dessinait une image de la première mission en 8 ms en ×2, et en 14 ms en ×4. Une image à 60 par seconde laisse 16,7 ms |
| Pas essayé | Les cartes graphiques NVIDIA et Intel, Windows 11, le Steam Deck et le mode Jeu de Steam |

Si vous essayez l'un d'eux, [dites-moi ce que ça donne](https://github.com/totorock-91/Spartan-forever/issues) : c'est ce qui aide le plus.

## Comment ça marche

```mermaid
flowchart LR
  A["L'image de votre disque"] --> B["ps2-native-recomp<br>traduit le code du jeu en C++"]
  A --> C["46 petits programmes graphiques<br>lus sur le disque"]
  A --> D["472 images<br>agrandies ×4"]
  B --> E["Compilateur"]
  C --> E
  P["11 corrections<br>16:9, 120 images, souris, boutons…"] --> E
  E --> F(["Le jeu"])
  D --> F
```

1. [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) traduit le programme du jeu en C++, à une version précise. `entries.txt` liste les fonctions qu'il ne trouve pas tout seul.
2. `programmes-vu.py` lit sur votre disque les 46 petits programmes graphiques du jeu, pour qu'ils soient traduits aussi. Sans eux, le jeu est trop lent.
3. Onze corrections, dans [`corrections`](Spartan-PC/outils/corrections), réparent ou ajoutent ce dont ce jeu a besoin. Le [mode d'emploi](Spartan-PC/LISEZMOI.md#les-corrections) dit ce que fait chacune.
4. Les outils de textures lisent les archives du disque, agrandissent chaque image et écrivent un pack aux noms de fichiers de PCSX2.

**Comment marchent les 120 images par seconde** : le jeu avance d'un pas par image et n'en saute jamais, donc montrer plus d'images le ferait aller plus vite. Sept nombres dans sa mémoire disent combien dure un pas. La correction les divise par deux, double la cadence de l'écran de la console, et donne deux fois plus de temps au processeur émulé. Beaucoup de petites choses sont comptées en pas : les effets, les vibrations, les jauges, les menus, le délai des renforts. Pour elles, 112 instructions du jeu sont traduites [en deux versions](Spartan-PC/outils/pas-de-temps.pnach), et le programme choisit à chaque fois. À 60, le jeu suit les siennes.

## Contrôles

```sh
uvx ruff check
shellcheck -x setup.sh Spartan-PC/Spartan.sh Spartan-PC/outils/*.sh .github/archive.sh appimage/AppRun appimage/*.sh
uv run --no-project -p 3.13 --with-requirements Spartan-PC/outils/textures/requirements.txt --with pytest pytest
```

Les tests se servent de fausses données. `SPARTAN_ISO=<image du disque>` ajoute ceux qui lisent le vrai disque, `KIT=<dossier>` ceux qui téléchargent le traducteur, `CONSTRUCTION=<dossier>` la vraie construction, avec un minuscule jeu inventé, et `APPIMAGE_ESSAI=<fichier>` la même par une AppImage, que fait `appimage/construire.sh`. Sous Windows, `CXX=<compilateur>` ajoute ceux de `Spartan.exe`, et `PC_NEUF=1` celui qui télécharge tous les outils des textures. GitHub les lance sous Linux et sous Windows, vraie construction comprise, sans jamais avoir le disque.

`tests/missions.py` demande votre disque : il joue tout seul les 14 missions et les 6 arènes en quelques minutes, et garde des images à regarder.

## Participer

Les problèmes et les corrections sont les bienvenus, en français ou en anglais : voir [CONTRIBUTING.md](CONTRIBUTING.md). Une règle passe avant les autres : n'envoyez jamais le jeu, ses images, ni un programme que vous avez construit. Le [journal des versions](CHANGELOG.md), en anglais, dit ce que chacune a apporté.

## Autres projets

- **Disque Xbox** : [spartan-total-warrior-recomp](https://github.com/ze-castro/spartan-total-warrior-recomp) pour Mac, [SpartanRecomp-Win](https://github.com/Andr995/SpartanRecomp-Win-) pour Windows, [phalanx](https://github.com/CaduGimenes/phalanx) pour Linux et Windows, et [spartan-recomp](https://github.com/apexJCL/spartan-recomp), à ses débuts.
- **PlayStation 2, disque américain** : [Total Spartan 2](https://github.com/iiFoox/Total-Spartan-2-Remaster) pour Windows.
- **GameCube** : [stw-decomp](https://github.com/alydarus/stw-decomp) a reconstitué le code source du jeu entier. Ses notes sur la façon dont le jeu compte le temps ont montré ce que la correction des 120 images devait reprendre.

## Licence et crédits

Ces outils sont sous licence [GNU GPL 3](LICENSE) ou ultérieure, copyright 2026-2027 totorock-91. Elle couvre ce dépôt, jamais le jeu.

- [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp), d'exoteric33 et ses contributeurs (GPL 3 ou ultérieure), fait le plus dur. Il part de ps2-web-recomp, de Samir Nuri, et son moteur d'affichage vient de [PCSX2](https://github.com/PCSX2/pcsx2). Les corrections d'ici modifient son code.
- L'idée de montrer l'image entière vient du portage d'[Enthusia Professional Racing](https://github.com/PipeKnight/enthusia-professional-racing) par PipeKnight, un autre jeu. Le code d'ici est nouveau, pour le moteur de PCSX2.
- La valeur qui élargit le décor en 16:9 vient du correctif de paul_met, dans [pcsx2_patches](https://github.com/PCSX2/pcsx2_patches).
- Les textures sont agrandies par `realesrgan-x4plus-anime`, un modèle de [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN), de Xintao Wang et ses coauteurs (BSD à 3 clauses). [Upscayl](https://github.com/upscayl/upscayl) le propose sous le nom « Digital Art » (« Art Numérique »). Il est téléchargé quand vous faites les textures.
- Le casque et la bannière ont été dessinés pour ce projet. Les lettres viennent de [Cinzel](https://github.com/NDISCOVER/Cinzel), de Natanael Gama (SIL Open Font Licence).
- Le code a été écrit avec l'aide de Claude, une IA d'Anthropic.

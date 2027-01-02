# Manual

**English** · [Français](LISEZMOI.md) · [About the project](../README.md)

This folder is the game: the launchers, and everything that the setup builds. You can copy it whole to another computer.

**Keep it to yourself.** Once the game is built, the programs, the textures and `boutons-xbox/` contain its code and its pictures: do not share them and do not put them online.

## Play

- **Windows:** double-click `Spartan.exe`. In Steam, add it with *Add a Non-Steam Game*; the launch option `--fullscreen` starts in full screen. `Spartan.cmd` starts the game in the same way, with one more black window: `Spartan.exe` uses it, keep both.
- **Linux:** open the AppImage. If you built from the repository, open *Spartan-forever* in the applications menu, or run `./Spartan.sh`. For Steam's Game Mode, add `Spartan.sh` as a non-Steam game.

The disc image must lie in this folder or in the folder just above. If there are several, the launcher takes the European game (SLES-53393); if there is only another disc, it says so.

To move to another computer, copy this folder (about 1.6 GB, without `ancienne-version/`) and your `.iso`. On Linux, run `outils/lanceur-kde.sh` once after a move: it makes the menu entry again.

At the start, choose the language, then the 60 Hz mode if your screen runs at 60 Hz or more: movement is smoother than at 50 Hz.

The keys are in the [README](../README.md#controls).

**With the AppImage**, what this manual places in this folder (the programs, `partie/`, the textures) is in `~/.local/share/spartan-forever`.

**With a launcher:** `Spartan.sh --disc "<image>.iso"`, or `Spartan.cmd --disc "<image>.iso"`, takes the disc image from anywhere. [RecompLauncher](https://recomplauncher.com) uses it, and keeps what this manual places in this folder (the programs, `partie/`, the textures) in the folder `recompdata`, at the top of the game's folder. Its button *Delete Build Tools* makes room on Windows; the game still plays.

## Settings

The F1 menu writes them to `partie/keys.ini`. If you delete that file, the launcher puts the first settings back.

- **Resolution:** up to 8 times the console's. If the computer is too slow, go down to 3 or 2.
- **Pictures a second:** 60 as on the console, or 120 for a screen that shows that many (50 or 100 if you chose the 50 Hz mode). The game keeps its speed, effects and vibration included. It takes twice the work: if the computer cannot keep up for five seconds, the game goes back to 60 until the next start.
- **16:9:** on at the first start. You see more at the sides. Menus and texts keep their shape; while you play, health, compass and enemies are shown in the corners.
- **Picture look** (F2): *Soft* is the normal one, *Crisp* shows hard pixels, *Sharp* sharpens the picture.
- **Whole picture:** the game draws 448 lines, then shrinks them to 224 for the televisions of its time. The program shows the picture from before. `PS2_GS_FIXES=wholePicture=0` gives the picture of the television back.
- **Floors and walls:** the launchers ask for a finer filter for textures seen from afar; without it, the joints of the slabs turn into dots. `PS2_GS_FIXES=mipmap=1` gives the game's own setting back.
- **Buttons:** with a PlayStation controller, or without one, the game shows its own symbols and says L1, L2, R1 and R2. With any other controller, it shows A, B, X and Y and says LB, LT, RB and RT. They change when you take another controller; only a page of text that is open keeps its words until you open it again. To choose yourself: `BOUTONS=playstation` or `BOUTONS=xbox` before the start; in Steam, `BOUTONS=playstation %command%`. The letters come with the textures: without the pack, the game keeps its symbols.
- **Mouse:** it turns the camera while you play with the keyboard. In `keys.ini`, `mouse_speed` says how fast, `mouse_invert` turns a direction round, and `mouse_stick = off` leaves the mouse only its clicks.
- **Two graphics chips in a laptop:** the game takes the fast one. To choose: on Linux `DRI_PRIME`, on Windows the settings of the graphics driver.
- **Language of the messages:** they follow your system, in French or in English. `LANGUE=en` or `LANGUE=fr` chooses.

## Saves

`partie/spartan.ps2` is the memory card, in PCSX2's format. Without it, the game makes one: the first time you save, it offers to format the card, then asks if you are sure. Answer *Yes* each time: *No* is selected at first.

A card from PCSX2 works too: put it there under that name. The setup never touches `partie/`: your saves, settings and logs stay when you update.

F5 saves the whole game as it is, and F8 takes it back (the 20 newest are kept). These quick saves can stop working with a new version: save in the game as well before you update.

## Textures

- `textures/`: the pack that the game uses, 1,688 files with PCSX2's names.
- `textures-png/`: the same 472 pictures as PNG files, to look at or to change. `noms.csv` gives the names of each one in the pack.
- `boutons-xbox/`: the two pictures in which the game finds its buttons, with A, B, X and Y. The program takes them in place of those in `textures/` when the controller asks for it.

They look half transparent in a viewer. That is normal: on a PlayStation 2, 128 means opaque.

To use your own version of a texture, put your PNG file into `textures/` under its PCSX2 name and take away the `.dds` file with the same name. For the letters A, B, X and Y, change the files in `boutons-xbox/`.

## Which version is installed

`./Spartan.sh --version`, or `Spartan.exe --version` on Windows, gives the version, the commit that the programs come from, and the revision of the translator.

## Each step by hand

`setup.sh` and `setup.cmd` run these scripts for you. Everything starts from your disc image.

```sh
outils/construire.sh "../your disc.iso" ~/spartan-work   # both programs, 5 to 10 minutes
outils/installer.sh  ~/spartan-work                      # puts them into this folder
outils/lanceur-kde.sh                                    # the entry in the applications menu
outils/textures.sh   "../your disc.iso" ~/spartan-work   # textures and Xbox buttons, 30 minutes on a Ryzen 7 5800X; then installer.sh again
```

```bat
outils\construire.cmd "..\your disc.iso" C:\spartan -Installer
outils\textures.cmd   "..\your disc.iso" C:\spartan
outils\construire.cmd "..\your disc.iso" C:\spartan -Installer
```

On Windows, the third line puts the textures in place; it takes a few seconds, because the game is built already. Choose a short path for the work folder: Windows stops at 260 characters.

If a step fails, the script shows the end of its log and says where the rest is. Programs that are replaced go to `ancienne-version/`. Textures are only copied when there are none yet, to keep your changes: to take a new pack, move `textures/` and `textures-png/` away first. With a picture `icone.png` of your own in this folder, the game and its launcher use it as their icon.

The Linux program needs glibc 2.39 or later, so a system from 2024 or later. `COEURS=4` limits the number of processor cores that a build uses.

## The patches

The translator is [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp), at a fixed revision, with eleven patches from `outils/corrections/`:

| Patch | What it does |
|---|---|
| `16-9-valeur-du-jeu` | Without it, the 3D view disappears when 16:9 is switched off |
| `compteur-fps` | The frame rate counter (F3 and the F1 menu) |
| `demarrage-simultane` | Without it, the Linux program can stop at the start when another copy starts at the same moment |
| `deux-cartes` | On a laptop with two graphics chips, the game runs on the fast one |
| `fermeture-session` | Without it, the Linux program can crash when the desktop session closes during the game |
| `image-entiere` | Shows the 448 lines that the game draws, not the 224 it makes of them for a television |
| `interface-16-9` | Keeps the shape of menus, texts and the in-game display in 16:9 |
| `sols-nets` | Without it, the finer filter for floors and walls spoils the pictures that are not in the pack |
| `vers-120-images` | 120 pictures a second at the game's own speed. It works together with `outils/pas-de-temps.pnach`, the instructions of the game that count in steps, in two versions |
| `visee-souris` | The mouse turns the camera itself, and the first keys are those for this game |
| `xbox-ou-playstation` | The buttons of the controller that plays, in the pictures and in the texts. It also asks PlayStation 4 and 5 controllers to vibrate over Bluetooth |

## Remove everything

Delete the project's folder. On Windows, also the shortcut on the desktop, and `C:\spartan-forever` if the setup worked there. On Linux, also `~/.local/share/applications/spartan-forever.desktop`, and the container if you kept the build tools: `podman rmi localhost/spartan-dev:ubuntu24.04`. Nothing else was installed. To keep your saves, first copy `partie/spartan.ps2`.

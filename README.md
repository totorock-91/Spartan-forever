<p align="center"><img src="docs/images/banner.svg" alt="Spartan-forever" width="100%"></p>

<p align="center">
  <a href="https://github.com/totorock-91/Spartan-forever/releases/latest"><img alt="Latest version" src="https://img.shields.io/github/v/release/totorock-91/Spartan-forever?color=c98f3f&label=version"></a>
  <a href="https://github.com/totorock-91/Spartan-forever/actions/workflows/construction.yml"><img alt="Build on Linux and Windows" src="https://github.com/totorock-91/Spartan-forever/actions/workflows/construction.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/totorock-91/Spartan-forever/actions/workflows/controles.yml"><img alt="Tests" src="https://github.com/totorock-91/Spartan-forever/actions/workflows/controles.yml/badge.svg?branch=main"></a>
  <img alt="Linux and Windows" src="https://img.shields.io/badge/Linux%20%C2%B7%20Windows-x86--64-1d2634">
  <a href="LICENSE"><img alt="Licence: GPL 3 or later" src="https://img.shields.io/badge/licence-GPL--3.0--or--later-b3262a"></a>
</p>

<p align="center">
  <a href="https://recomplauncher.com"><picture><source media="(prefers-color-scheme: dark)" srcset="https://recomplauncher.com/assets/press/launcher/badge-light.svg"><img alt="Get it on RecompLauncher" src="https://recomplauncher.com/assets/press/launcher/badge-dark.svg" height="48"></picture></a>
</p>

<p align="center"><b>English</b> · <a href="README.fr.md">Français</a></p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#what-you-get">What you get</a> ·
  <a href="#how-it-compares">How it compares</a> ·
  <a href="#what-was-checked">What was checked</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#how-it-works">How it works</a>
</p>

**Play *Spartan: Total Warrior* as a native program on Linux and Windows, built on your computer from your own PlayStation 2 disc.** The game's code is translated to C++ ahead of time and compiled for your processor. You need no console and no BIOS.

> [!IMPORTANT]
> **You need an image of your own disc**, the European edition (SLES-53393). There is no game code, picture or sound here, nor anything made from them. What these tools build on your computer does contain the game: keep it to yourself.
>
> This is a fan project. It is not affiliated with or endorsed by SEGA or Creative Assembly. *Spartan: Total Warrior* is a trademark of its owners.

## What you get

- **120 pictures a second**, at the game's own speed, for screens of 120 Hz or more. Or 60, as on the console.
- **Up to 8 times the resolution** (4096 × 3584), and every line of the picture. The game draws 448 lines, then shrinks them to 224 for the televisions of 2005. Here you see what it drew.
- **Real 16:9:** you see more at the sides. Menus and text keep their shape, and the display of the game moves to the corners.
- **Textures four times larger:** all 472 pictures of the disc, enlarged on your computer by a Real-ESRGAN model.
- **PlayStation or Xbox buttons**, in the pictures and in the game's texts, for the controller in your hands. Take another one, and they change while you play.
- **A real mouse camera:** the camera turns as far as the mouse moves, up and down too, without the speed limit of the stick.
- **Quick saves, fast forward, sharpening, a frame rate counter, keys you can change**, and a memory card that PCSX2 reads too.

<p align="center"><img src="docs/images/lines.png" alt="The same drawing three times: blurred and jagged, jagged, and smooth" width="100%"></p>
<p align="center"><sub>An invented drawing, not a picture of the game. Left: 224 lines, what a television got. Middle: the 448 lines the game draws. Right: 8 times the resolution.</sub></p>

## How it compares

Other people are bringing this game to computers too. This is how the projects stood on 2 January 2027, from what their own pages say:

| | **Spartan-forever** | [Mac port](https://github.com/ze-castro/spartan-total-warrior-recomp) | [SpartanRecomp-Win](https://github.com/Andr995/SpartanRecomp-Win-) | [phalanx](https://github.com/CaduGimenes/phalanx) | [Total Spartan 2](https://github.com/iiFoox/Total-Spartan-2-Remaster) |
|---|---|---|---|---|---|
| Version | 2.2.0 | 1.1.0 | 1.0.3 | 2.0.0 | 23 November 2026 |
| Disc | PlayStation 2, Europe | Xbox, Europe | Xbox, Europe | Xbox, Europe | PlayStation 2, USA |
| Runs on | **Linux and Windows** | Mac | Windows | Linux, Windows in progress | Windows |
| Missions tried | **all 14** ¹ | 1 of 14 | 1, and a second loads | not played yet | not said |
| Arenas tried | **all 6** ¹ | 1 of 6 | not said | not played yet | not said |
| Resolution, up to | **4096 × 3584** | 2160p | 2160p | 2160p | 4K |
| Pictures a second | **60 or 120** | **60 or 120** | 60 | 60 | 60 or more |
| 16:9, display in proportion | yes | yes | yes | yes | yes |
| Larger textures | **made from your disc** | no | no | no | with a pack you find yourself |
| Quick saves | **yes** | no | no | no | **yes** |
| Settings window before the game | no, a menu in the game (F1) | **yes** | **yes** | **yes** | **yes** |
| Ready-made download | one file on Linux, one script on Windows: both build the game from your disc | **yes** | **yes** | **yes** | no |
| Two players | no | no | no | **being tried** | no |

¹ By a program that presses buttons at random for two and a half minutes in each. Nobody has played this version through yet: see [what was checked](#what-was-checked).

**In short:** this is the only one that plays the European PlayStation 2 disc, and the only one where every mission and every arena has been started and run. It also draws at the highest resolution, and makes the larger textures itself. With an Xbox disc, or on a Mac, take one of the others: they do what this one cannot.

## Install

**You need:**

- **The disc image:** SLES-53393, sold in Europe and Australia, in English, French, German, Spanish and Italian, as an `.iso` file. A good copy is 2,199,420,928 bytes long and its MD5 is `491931ef831f87bb22cceef3aca14871`. Other editions do not work.
- **A processor with AVX2:** Intel Core since about 2013, or AMD Ryzen. And a graphics card with Vulkan (Linux) or Direct3D 11 (Windows).
- **Free space:** 5 GB on Windows, 2 GB on Linux, and 3 GB more for the textures.

### Windows 10 or 11

[Download the latest version](https://github.com/totorock-91/Spartan-forever/releases/latest), the file that ends in `windows-x64.zip`, and extract it. Put your `.iso` file in its folder, then double-click **`setup.cmd`**. It fetches the build tools (343 MB, kept in a folder that you can delete), builds the game in 5 to 10 minutes, and offers the textures and a shortcut. Then play with `Spartan-PC\Spartan.exe`.

Windows may warn about a file from the Internet: choose *More info*, then *Run anyway*. If *Smart App Control* is on (some Windows 11 computers), it can block the game, because the game is made on your computer and Windows does not know it. The setup tells you first.

### Linux

[Download the latest version](https://github.com/totorock-91/Spartan-forever/releases/latest), the file that ends in `.AppImage`. Make it executable (in its properties, or with `chmod +x`) and open it. Choose your `.iso` file, then *Build and play*: the game is ready in 2 to 5 minutes, and the next time it just opens.

There is nothing to install and nothing to download: the compiler and the texture tools are inside. It takes a system from 2022 or later, such as Ubuntu 22.04, Debian 12, Fedora, Arch or Bazzite. What it makes is in `~/.local/share/spartan-forever`. If it does not open, FUSE is missing: start it with `--appimage-extract-and-run`.

To build from this repository instead, run `bash setup.sh`: it builds both programs in a container, in 5 to 10 minutes. It takes `podman`, `git`, `python3`, `curl`, 5 GB and a system from 2024 or later. To play, you then need SDL2 and shaderc: `sudo apt install libsdl2-2.0-0 libshaderc1`, `sudo dnf install SDL2 libshaderc` or `sudo pacman -S sdl2-compat shaderc`. Bazzite has all of it.

### With RecompLauncher

[RecompLauncher](https://recomplauncher.com) can do all of this from its own window, on both systems: choose your `.iso`, tick the textures if you want them, then press Play. The main settings are on the game's page, and it backs up your memory card. Everything it builds, and your saves, are in the folder `recompdata` of the game's folder.

### Then

The textures take half an hour on a fast processor, more on a laptop. They do not use the graphics card, and you can play meanwhile. To update on Linux, open the new AppImage in place of the old one. On Windows, extract the new version over the old folder and run the setup again. Your saves, settings and textures stay.

For Steam, add the AppImage or `Spartan.exe` as a non-Steam game; the option `--fullscreen` starts in full screen. The [manual](Spartan-PC/README.md) has the rest: every setting, saves, each step by hand.

## Controls

A controller works as soon as it is plugged in, or connected over Bluetooth, and vibrates if you switch that on in the game's options. If you have two, the one you press plays. Keys are named after a QWERTY keyboard, and you can change them in the F1 menu:

| | PlayStation | Xbox | Keyboard and mouse |
|---|---|---|---|
| Walk, run | left stick | left stick | W A S D |
| Camera | right stick | right stick | mouse, or I J K L |
| Strike ahead, confirm | Cross | A | left click, or Enter |
| Strike all round | Circle | B | right click |
| Jump, back | Triangle | Y | Space |
| Use, finish off a man who is down | Square | X | E |
| Shield, while held | L2 | LT | left Shift |
| Bow, while held | L1 | LB | Q |
| Power, while held | R2 | RT | F |
| Rage, while held | R1 | RB | R |
| Weapons, menus | D-pad | D-pad | 1 2 3 4, or arrow keys |
| Pause | Options (Start) | Menu | Esc |

With the shield, the bow, the power or the rage held, the two strikes do something else, and a jump with the shield is a roll. The pause menu has the whole list. With the bow in hand, the right stick or the mouse goes to the next target.

<img src="docs/images/menu.png" alt="The F1 menu, with the resolution, 16:9 and 120 pictures a second" width="340" align="right">

- **F1**, or Select (Share, View) and then Start, opens the menu. The choices are kept.
- **F2** changes the look of the picture: soft, crisp or sharp.
- **F3** shows the frame rate.
- **F5** and **F8** save and load at once, anywhere.
- **F11** switches to full screen.
- Hold **T** to go up to four times faster.

At the start, choose the language, then the 60 Hz mode if your screen runs at 60 Hz or more. 120 pictures a second are in the F1 menu, and so is 4:3.

The first time you save, the game offers to format the new memory card, then asks if you are sure. Answer *Yes* each time: *No* is selected at first.

If the game is too slow, lower the resolution in the F1 menu. With 120 pictures a second, it goes back to 60 by itself when the computer cannot keep up.

<br clear="right">

## What was checked

Last checked on 2 January 2027, with version 2.1.0:

| | |
|---|---|
| Missions and arenas | All 14 missions and all 6 arenas start. Each ran for two and a half minutes with a program pressing buttons at random, then again at 120 pictures a second: no crash, no missing code, and the pictures look right, a boss fight included |
| Played by hand | Only the first mission, several times, on Linux with an Xbox controller, at full speed, with earlier versions |
| Controllers, mouse | The buttons were looked at in the real game, in English and in French, and checked in the memory of all 20 levels. Changing controllers was tried with an imitated DualSense, DualShock 4 and Xbox controller. Nobody has held a real PlayStation controller yet. The mouse camera was tried in an arena, in the pause and with the bow |
| 120 pictures a second | The hero runs the same 31 metres in the same time as at 60, to within 8 centimetres. Blows, sword trails, sound, vibration, blood, healing orbs, gauges and menus keep their speed too. It is no harder: a hero who stands still in an arena took 267 blows at 120 and 262 at 60, in 32 tries each |
| Saving | The game formats a new memory card, saves, and finds its data again after a restart. Tried by a program, not yet in a real playthrough |
| Linux | Played on Bazzite (Fedora 45) with an AMD graphics card. An earlier version also started and drew its menus on fresh copies of Ubuntu 24.04 and 26.04, Debian 13, Arch and Fedora 44 |
| Windows | GitHub builds each version on Windows and checks the pictures of a small invented game, drawn in the same way as this one. On Linux, under Wine, the Windows program computes exactly what the Linux one does. The real game was built on a Windows 10 laptop, where an earlier version played recorded sessions back in a hidden window. Not played by hand there yet |
| AppImage | It built and started the real game on Bazzite. With a small invented game, and no network, it did the same on bare copies of Ubuntu 22.04, Debian 12, Arch and Fedora 45, and inside a Flatpak. GitHub makes it for each version, and checks its pictures |
| RecompLauncher | The AppImage went through RecompLauncher 0.95 Beta 3 on Bazzite, from adding it to playing: disc checked, a setup cancelled and done again, *Play*, *Close Game*. It shows *Full Support*. On Windows, GitHub runs the scripts the way the launcher does, with a pretend build; the launcher itself was not tried there |
| Speed | At 8× with the textures, on a Ryzen 7 5800X and a Radeon RX 9070 XT: 120 pictures a second in the biggest battle of the first mission. Each takes 5 ms of the 8.3 there are. On a laptop with integrated graphics (Ryzen 5 5500U), an earlier version took 8 ms for a picture of the first mission at 2×, and 14 ms at 4×. 60 pictures a second leave 16.7 ms |
| Not tried | NVIDIA and Intel graphics, Windows 11, the Steam Deck and Steam's Game Mode |

If you try one of these, [tell me how it went](https://github.com/totorock-91/Spartan-forever/issues): that helps the most.

## How it works

```mermaid
flowchart LR
  A["Your disc image"] --> B["ps2-native-recomp<br>translates the game's code to C++"]
  A --> C["46 small graphics programs<br>read from the disc"]
  A --> D["472 pictures<br>enlarged ×4"]
  B --> E["Compiler"]
  C --> E
  P["11 patches<br>16:9, 120 pictures, mouse, buttons…"] --> E
  E --> F(["The game"])
  D --> F
```

1. [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) translates the game's program to C++, at a fixed revision. `entries.txt` lists the functions that it cannot find by itself.
2. `programmes-vu.py` reads the game's 46 small graphics programs from your disc, so that they are translated too. Without them, the game is too slow.
3. Eleven patches in [`corrections`](Spartan-PC/outils/corrections) fix or add what this game needs. The [manual](Spartan-PC/README.md#the-patches) says what each one does.
4. The texture tools read the disc's archives, enlarge each picture, and write a texture pack with PCSX2's file names.

**How the 120 pictures a second work:** the game takes one step per picture and never skips one, so showing more pictures would make it run faster. Seven numbers in its memory say how long a step is. The patch halves them, doubles the rate of the console's screen, and gives the emulated processor twice the time. Many small things count in steps instead: effects, vibration, gauges, menus, the delay before reinforcements. For those, 112 of the game's instructions are translated [in two versions](Spartan-PC/outils/pas-de-temps.pnach), and the program picks one each time. At 60, the game runs its own.

## Tests

```sh
uvx ruff check
shellcheck -x setup.sh Spartan-PC/Spartan.sh Spartan-PC/outils/*.sh .github/archive.sh appimage/AppRun appimage/*.sh
uv run --no-project -p 3.13 --with-requirements Spartan-PC/outils/textures/requirements.txt --with pytest pytest
```

They use made-up data. `SPARTAN_ISO=<disc image>` adds those that read the real disc, `KIT=<folder>` those that download the translator, and `CONSTRUCTION=<folder>` the real build, with a tiny invented game, or `APPIMAGE_ESSAI=<file>` the same by an AppImage, which `appimage/construire.sh` makes. On Windows, `CXX=<compiler>` adds those of `Spartan.exe`, and `PC_NEUF=1` one that downloads all the texture tools. GitHub runs them on Linux and on Windows, the real build included. It never has the disc.

`tests/missions.py` needs your disc: it plays all 14 missions and 6 arenas by itself in a few minutes, and keeps pictures to look at.

## Contributing

Reports and fixes are welcome, in English or French: see [CONTRIBUTING.md](CONTRIBUTING.md). One rule comes before all others: never send the game, its pictures, or a program you built. The [changelog](CHANGELOG.md) says what each version brought.

## Other projects

- **Xbox disc:** [spartan-total-warrior-recomp](https://github.com/ze-castro/spartan-total-warrior-recomp) for the Mac, [SpartanRecomp-Win](https://github.com/Andr995/SpartanRecomp-Win-) for Windows, [phalanx](https://github.com/CaduGimenes/phalanx) for Linux and Windows, and [spartan-recomp](https://github.com/apexJCL/spartan-recomp), at an early stage.
- **PlayStation 2, American disc:** [Total Spartan 2](https://github.com/iiFoox/Total-Spartan-2-Remaster) for Windows.
- **GameCube:** [stw-decomp](https://github.com/alydarus/stw-decomp) has rebuilt the source code of the whole game. Its notes on how the game counts time showed what the 120-picture patch had to correct.

## Licence and credits

These tools are under the [GNU GPL 3](LICENSE) or any later version, copyright 2026-2027 totorock-91. The licence covers this repository, never the game.

- [ps2-native-recomp](https://github.com/exoteric33/ps2-native-recomp) by exoteric33 and contributors (GPL 3 or later) does the hardest part. It started from ps2-web-recomp by Samir Nuri, and its renderer comes from [PCSX2](https://github.com/PCSX2/pcsx2). The patches here change its code.
- The idea of showing the whole picture comes from PipeKnight's port of [Enthusia Professional Racing](https://github.com/PipeKnight/enthusia-professional-racing), another game. The code here is new, for PCSX2's renderer.
- The value that widens the 3D view in 16:9 comes from paul_met's patch in [pcsx2_patches](https://github.com/PCSX2/pcsx2_patches).
- The textures are enlarged with `realesrgan-x4plus-anime`, a model of [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) by Xintao Wang and co-authors (BSD 3-Clause). [Upscayl](https://github.com/upscayl/upscayl) offers the same model as "Digital Art". It is downloaded when you make the textures.
- The helmet and the banner were drawn for this project. The letters come from [Cinzel](https://github.com/NDISCOVER/Cinzel) by Natanael Gama (SIL Open Font Licence).
- The code was written with the help of Claude, an AI by Anthropic.

# Changelog

## 2.2.0 (2 January 2027)

- **Linux in one file.** The new AppImage asks for your disc image, builds the game in a few minutes and starts it. Nothing to install, nothing to download, no container: the compiler and the texture tools are inside. It runs on systems from 2022 or later, such as Ubuntu 22.04 and Debian 12.
- **RecompLauncher support**, on Linux and Windows. [RecompLauncher](https://recomplauncher.com) can build the game from your disc image, start it, show its main settings and back up your memory card. What it makes is in `recompdata`, in the game's folder.
- `Spartan.sh` and `Spartan.cmd` take a disc image from anywhere with `--disc "<image>.iso"`.
- The Windows archive is now called `Spartan-forever-<version>-windows-x64.zip`. GitHub makes the files of each version from this repository.
- On Linux, textures whose copy was interrupted no longer pass for a complete pack.

## 2.1.0 (2 January 2027)

- **PlayStation or Xbox buttons at any moment.** The game shows those of the controller in your hands, and changes them while you play. Before, they were chosen at the start, and only Sony's own controllers counted as PlayStation ones.
- PlayStation 4 and 5 controllers are now asked to vibrate over Bluetooth too: the library that reads controllers leaves that off. Not tried with a real one yet. With two controllers, the one you press plays.
- **The mouse turns the camera**, as far as it moves, up and down too. New keys made for this game: left and right click strike, Space jumps, left Shift raises the shield. Your own `keys.ini` stays as it is: delete `Spartan-PC/partie/keys.ini` to take the new keys.
- 16:9 from the first start.
- On a laptop with two graphics chips, the game runs on the fast one.
- The game no longer needs a second copy of the disc: 2.2 GB less on most computers, and a shorter setup. The textures take half as much room on Linux.
- The setup warns when Smart App Control of Windows 11 could block the game, checks that the disc image is a good copy, stops when the renderer does not compile, and offers to delete all the build tools at the end.
- On Linux, a game that stops on an error says so.
- The newest revision of the translator: changing the renderer in the F1 menu no longer crashes on some Windows computers, and the log of a crash says much more.
- "Show keys" in the F1 menu described another game.

## 2.0.0 (1 January 2027)

The first public version. The project is now called **Spartan-forever**.

- **120 pictures a second**, at the game's own speed down to the blood, the vibration and the menus, for screens of 120 Hz or more. Off at first: switch it on in the F1 menu. A computer that is too slow goes back to 60 by itself.
- **One setup for everything:** `setup.cmd` on Windows, `setup.sh` on Linux. It finds the disc image, builds the game, puts it in place and offers the textures.
- **The picture look** (F2): soft, crisp, or sharpened with AMD's CAS. It comes from the newest revision of the translator.
- On Windows, the game's threads go before other programs while its window is in front (from the translator, too).
- Messages in English, or in French on a French system. English manual.
- An icon and a banner of its own.
- The textures no longer need `uv` on Linux: the script fetches it if it is missing. They say how far they are.

## 1.7.0 (31 December 2026)

- **The whole picture.** The game draws 448 lines and shrinks them to 224 for a television. The program showed those 224, at every resolution; it now shows the 448. The black strip at the bottom of the screen is gone too.
- Fast forward: hold T.

## 1.6.0 (30 December 2026)

- The Linux program also starts on Ubuntu 24.04, Debian 13, Arch and Fedora 44, not only on Fedora 45.
- On Windows, a save is no longer lost when a compiler runs at the same time.
- GitHub builds the real programs on Linux and Windows, with an invented game.
- A tool plays all 14 missions and 6 arenas by itself.

## 1.5.0 (30 December 2026)

- Textures without Upscayl, and on Windows too.
- The launchers recognise the European disc among others.
- GPL 3 licence, credits, English README.

## 1.4.0 (29 December 2026)

- Frame rate counter: F3.

## 1.3.0 and 1.3.1 (29 December 2026)

- `Spartan.exe`: the game with a double-click, its icon, and no black window.
- 5 to 23 % less time for a picture on a laptop.
- No more thin black lines at the top of the picture.

## 1.2.0 (28 December 2026)

- The Windows program can be built on Windows, without Linux.

## 1.1.0 (28 December 2026)

- Up to 28 % less time for a picture in 3D scenes: four graphics programs that the translator refused are now translated.

## 1.0.0 (26 December 2026)

- The game as a native program for Linux and Windows, with 16:9, textures four times larger, and Xbox buttons in the pictures and the texts.

# Contributing

Reports, fixes and ideas are welcome, in English or in French. (Les tickets et les corrections en français sont les bienvenus.)

## The one rule

**Never send anything that comes from the game:** no disc image, no picture, no sound, no save with its data, no program you built, no C++ that the translator made. That holds for issues and pull requests alike. A screenshot of the game in an issue, to show a fault, is fine.

A test fails if such a file enters the repository.

## Report a problem

[Open an issue](https://github.com/totorock-91/Spartan-forever/issues/new/choose) with:

- what `Spartan.sh --version` or `Spartan.exe --version` says;
- your system and your graphics card;
- what you did, what you saw, and what you expected;
- the newest file of `Spartan-PC/partie/logs`. It names your folders, so your user name may be in it: take that out if you prefer.

F9 in the game writes a report into `Spartan-PC/partie/reports`. Its `info.txt`, `log.txt` and `picture.png` help. Never send its `.state` and `.ps2` files: they hold the memory of the game.

## What helps the most

- Play: nobody has finished the game with this version yet. Where did it go wrong, or how far did it go well?
- Try what nobody has tried: a real PlayStation controller, NVIDIA and Intel graphics, a laptop with two graphics chips, Windows 11, the Steam Deck.

## Change the code

- Comments and names are in French, messages in both languages (`dit` in the shell scripts, `Dit` in PowerShell). Write yours in the language you prefer.
- The code of the translator is not here, only patches, in `Spartan-PC/outils/corrections`. They are applied in alphabetical order to the revision that `construire.sh` names.
- `Spartan-PC/outils/pas-de-temps.pnach` holds the instructions of the game that need another version at 120 pictures a second. Each one is there twice, and `tests/test_pas_de_temps.py` checks the pairs, against your disc too. If something still goes too fast at 120, that is where it belongs.
- `Spartan-PC/outils/entries.txt` lists functions that the translator does not find by itself. `points-entree.py`, beside it, finds them in the game's program.
- Run the checks that the [README](README.md#tests) lists before you open a pull request. GitHub runs them too, on Linux and on Windows.
- After a change to a patch or to the revision of the translator, run `tests/missions.py` with your disc and look at the pictures: it finds what the other tests cannot see.
- `recomplauncher.json` tells [RecompLauncher](https://github.com/elripalda/RecompLauncher/blob/main/docs/DEVELOPERS.md) how to set the game up. Keep it in step with `keys-depart.ini`, the scripts' options and their exit codes: `tests/test_recomplauncher.py` compares them. After a change, also run `uvx check-jsonschema --schemafile https://recomplauncher.com/schema/recomplauncher.json recomplauncher.json`.
- A release: write its part of the changelog and its number in `Spartan-PC/VERSION`, then push the tag `v<number>`. GitHub makes the AppImage (`appimage/construire.sh`) and the Windows archive (`.github/archive.sh`), and a draft to read before you publish it. `recomplauncher.json` is at the top of both: launchers only read it from there.
- Keep the licence: GPL 3 or later.

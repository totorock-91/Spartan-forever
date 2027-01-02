#!/usr/bin/env bash
# Met dans le dossier du jeu ce que construire.sh et textures.sh ont fait.
#
#   ./installer.sh <dossier de travail>
#
# Les programmes remplacés restent dans ancienne-version/ : pour y revenir, remettez-les à leur place. Les textures et les boutons Xbox
# ne sont copiés que s'il n'y en a pas encore, pour garder vos retouches. Le dossier partie/ (sauvegardes, réglages) n'est jamais touché.
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; jeu="$(cd "${RECOMPLAUNCHER_DATA:-$ici/..}" && pwd)"  # RecompLauncher a son dossier, voir Spartan.sh
# shellcheck source=Spartan-PC/outils/langue.sh
. "$ici/langue.sh"
if [ $# -ne 1 ] || [ ! -d "$1" ]; then
  dit "$(sed -n '2,7p' "$0" | cut -c3-)" "Puts what construire.sh and textures.sh made into the game's folder.

  ./installer.sh <work folder>

The programs that are replaced stay in ancienne-version/: to go back to them, put them back in place. The textures and the Xbox buttons are only
copied when there are none yet, to keep your changes. The folder partie/ (saves, settings) is never touched."
  exit 2
fi
t="$(cd "$1" && pwd)"; neuf="$t/resultat"
[ -f "$neuf/version.txt" ] || {
  dit "Rien à installer : $neuf/version.txt manque. Lancez d'abord construire.sh jusqu'au bout." "Nothing to install: $neuf/version.txt is missing. First run construire.sh to its end." >&2; exit 1; }
mapfile -t programmes < <(sed -nE 's/^[0-9a-f]{64}  //p' "$neuf/version.txt")  # l'AppImage ne fait que celui de Linux
empreintes() { grep -E '^[0-9a-f]{64}  ' "$1/version.txt"; }
(cd "$neuf" && empreintes . | sha256sum -c --quiet) || {
  dit "Les programmes de $neuf ne sont pas ceux que version.txt décrit : relancez construire.sh." "The programs in $neuf are not those that version.txt describes: run construire.sh again." >&2; exit 1; }
for p in /proc/[0-9]*/exe; do
  if [ "$p" -ef "$jeu/linux/ps2run" ]; then dit "Le jeu est ouvert : fermez-le, puis relancez." "The game is open: close it, then start again." >&2; exit 1; fi
done
# l'ancienne version de côté, sauf si c'est la même : la sauvegarde d'une version vraiment plus ancienne serait perdue
if ! (cd "$jeu" && empreintes "$neuf" | sha256sum -c --status 2> /dev/null); then
  for f in "${programmes[@]}" version.txt; do
    if [ ! -f "$jeu/$f" ]; then rm -f "$jeu/ancienne-version/$f"; continue; fi
    mkdir -p "$jeu/ancienne-version/$(dirname "$f")"; cp -p "$jeu/$f" "$jeu/ancienne-version/$f"
  done
fi
for f in "${programmes[@]}" version.txt; do  # chaque fichier est remplacé d'un seul coup : une copie interrompue ne laisse pas un programme à moitié écrit
  mkdir -p "$(dirname "$jeu/$f")"; cp "$neuf/$f" "$jeu/$f.nouveau"; mv -f "$jeu/$f.nouveau" "$jeu/$f"
done
# d'un seul coup aussi : une copie interrompue passerait pour des textures entières
pose() { if [ -d "$t/$1" ] && [ ! -e "$jeu/$2" ]; then rm -rf "$jeu/$2.nouveau"; cp -a "$t/$1" "$jeu/$2.nouveau"; mv "$jeu/$2.nouveau" "$jeu/$2"; dit "$2 : copié" "$2: copied"; fi; }  # -a : les noms qui partagent une image restent un seul fichier
pose textures textures; pose png textures-png
if compgen -G "$t/boutons-xbox/*.dds" > /dev/null && ! compgen -G "$jeu/boutons-xbox/*.dds" > /dev/null; then
  mkdir -p "$jeu/boutons-xbox"; cp "$t"/boutons-xbox/*.dds "$jeu/boutons-xbox/"; dit "boutons-xbox : copié" "boutons-xbox: copied"
fi
[ -d "$jeu/textures" ] || dit "Pas encore de textures ×4 : outils/textures.sh les fait, puis relancez installer.sh." \
  "No ×4 textures yet: outils/textures.sh makes them, then run installer.sh again."
# jusqu'à la version 2.0.0, le lanceur posait les boutons Xbox dans textures/, et leurs noms demandaient une copie du disque. Le programme fait les deux lui-même
for f in "$jeu"/boutons-xbox/*.dds; do if cmp -s "$f" "$jeu/textures/${f##*/}"; then rm -f "$jeu/textures/${f##*/}"; fi; done
for f in "$jeu"/boutons-xbox/*' (touches Xbox).iso'; do
  original="${f##*/}"; original="${original%' (touches Xbox).iso'}.iso"
  if [ -f "$f" ] && { [ -f "$jeu/$original" ] || [ -f "$jeu/../$original" ]; }; then rm -f "$f"; dit "Copie du disque aux touches Xbox : effacée, elle ne sert plus" "Copy of the disc with the Xbox button names: deleted, it has no use any more"; fi
done
"$ici/../Spartan.sh" --version

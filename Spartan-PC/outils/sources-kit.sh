#!/usr/bin/env bash
# Prépare une copie des sources du kit : la version demandée, avec les corrections de ce projet et rien d'autre.
#
#   ./sources-kit.sh <dossier> <dépôt> <version> <dossier des corrections>
#
# Un dossier déjà préparé avec la même version et les mêmes corrections reste tel quel : la construction suivante est rapide. Sinon,
# les fichiers du kit reviennent d'abord à leur état d'origine. Vos propres changements dans ce dossier de travail seraient perdus.
set -euo pipefail
if [ $# -ne 4 ]; then sed -n '2,7p' "$0" | cut -c3-; exit 2; fi  # construire.sh seul l'appelle : son mode d'emploi reste en français
sources="$1"; depot="$2"; version="$3"; corrections="$(cd "$4" && pwd)"
if [ -d "$depot" ]; then depot="$(cd "$depot" && pwd)"; fi  # git travaille depuis le dossier des sources : il lui faut des chemins complets
[ -d "$sources/.git" ] || git -c advice.detachedHead=false clone -q "$depot" "$sources"
etat="$sources/.git/corrections-spartan"
voulu="$version $(cat "$corrections"/*.patch | sha256sum | cut -d' ' -f1)"
if [ "$(cat "$etat" 2> /dev/null)" = "$voulu" ]; then exit 0; fi
rm -f "$etat"  # écrit de nouveau à la fin : une préparation interrompue recommence
git -C "$sources" cat-file -e "$version^{commit}" 2> /dev/null || git -C "$sources" fetch -q "$depot" "$version"
git -C "$sources" -c advice.detachedHead=false checkout -q -f "$version"
for c in "$corrections"/*.patch; do git -C "$sources" apply "$c"; done
echo "$voulu" > "$etat"

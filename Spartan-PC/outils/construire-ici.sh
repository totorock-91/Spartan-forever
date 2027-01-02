#!/usr/bin/env bash
# Comme construire.sh, sans conteneur ni Internet : l'AppImage apporte le compilateur, et le kit en grande partie compilé. Seul le programme Linux est fait.
#
#   SPARTAN_ATELIER=<son dossier usr/atelier> ./construire-ici.sh "<image du disque>.iso" <dossier de travail>
#
# Résultat : <dossier de travail>/resultat/linux/ps2run et version.txt, que installer.sh met dans le dossier du jeu.
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
# shellcheck source=Spartan-PC/outils/langue.sh
. "$ici/langue.sh"
if [ $# -ne 2 ] || [ ! -f "$1" ] || [ ! -d "${SPARTAN_ATELIER:-}" ]; then sed -n '2,6p' "$0" | cut -c3-; exit 2; fi
iso="$(readlink -f "$1")"; mkdir -p "$2"; t="$(cd "$2" && pwd)"; a="$SPARTAN_ATELIER"; python="$a/python/bin/python3"
[ "$(md5sum < "$iso" | cut -d' ' -f1)" = 491931ef831f87bb22cceef3aca14871 ] || dit "Attention : « ${iso##*/} » n'est pas la copie connue de ce disque (MD5 491931ef831f87bb22cceef3aca14871). Elle est peut-être abîmée, incomplète ou modifiée." \
  "Warning: '${iso##*/}' is not the known copy of this disc (MD5 491931ef831f87bb22cceef3aca14871). It may be damaged, incomplete or changed." >&2
# des étapes sur 10 : la compilation prend presque tout le temps, et dit elle-même où elle en est
dit "== 1/10 petits programmes graphiques du jeu, relus sur le disque" "== 1/10 the game's small graphics programs, read from the disc"
# une copie neuve à chaque fois : l'AppImage ne se modifie pas, et ce qu'une construction interrompue aurait laissé ne compte plus
rm -rf "$t/kit" "$t/resultat"; mkdir -p "$t/resultat/linux"; cp -R "$a/kit" "$t/kit"; chmod -R u+w "$t/kit"; mkdir -p "$t/kit/games/spartan"
cp "$ici/entries.txt" "$ici/pas-de-temps.pnach" "$t/kit/games/spartan/"
"$python" -I -X utf8 "$ici/programmes-vu.py" "$iso" "$t/kit/games/spartan"
dit "== 2/10 traduction du jeu et compilation" "== 2/10 translation of the game and compilation"
# PS2_AVX2 : comme les parties déjà compilées, qui vont dans le même programme
traduit() {
  cd "$t/kit" && PATH="$a/llvm/bin:$a/python/bin:$a/sdl/bin:$PATH" CXX=clang++ CMAKE_PREFIX_PATH="$a/sdl" PS2_AVX2=1 PS2_CCACHE=0 PS2_JOBS="${COEURS:-$(( ($(nproc) * 3 + 3) / 4 ))}" \
    nice -n 15 bash scripts/port.sh spartan "$iso" --native-only --no-explore --pnach games/spartan/pas-de-temps.pnach
}
traduit > "$t/construction.log" 2>&1 & travaille=$!; dite=""; code=0
while kill -0 "$travaille" 2> /dev/null; do
  sleep 1; part="$({ tail -n 1 "$t/kit/build/native-spartan/ninja.log" 2> /dev/null || true; } | sed -nE 's/^\[([0-9]+)\/([0-9]+)\].*/\1 \2/p' | awk '{ print int($1 * 100 / $2) }')"
  if [ -n "$part" ] && [ "$part" != "$dite" ]; then dite="$part"; dit "   $part% de la compilation" "   $part% of the compilation"; fi
done
wait "$travaille" || code=$?
if [ "$code" -ne 0 ]; then
  tail -n 20 "$t/construction.log" >&2
  dit "La construction a échoué (code $code). Tout est dans $t/construction.log" "The build failed (code $code). All of it is in $t/construction.log" >&2; exit "$code"
fi
dit "== 10/10 mise en place" "== 10/10 putting it in place"
cp "$t/kit/build/native-spartan/ps2run" "$t/resultat/linux/"; "$ici/noter-version.sh" "$t/resultat" "$(cat "$a/kit/tools/update/installed.txt")"
if grep -q 'left to the interpreter' "$t/construction.log"; then
  dit "Attention : le traducteur a refusé des programmes graphiques du jeu, qui sera plus lent. Lesquels : grep 'using interpreter' \"$t/construction.log\"" \
    "Warning: the translator refused some of the game's graphics programs; the game will be slower. Which ones: grep 'using interpreter' \"$t/construction.log\"" >&2
fi
rm -rf "$t/kit"

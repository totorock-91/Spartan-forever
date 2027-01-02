#!/usr/bin/env bash
# Refait les deux programmes (Linux et Windows) à partir de votre image du disque PS2 européen (SLES-53393).
#
#   ./construire.sh "<image du disque>.iso" <dossier de travail>
#
# Il faut podman, git et python3 (présents sur Bazzite), environ 5 Go libres, et Internet la première fois. Rien n'est installé dans le
# système : tout se passe dans un conteneur et dans le dossier de travail. COEURS=4 limite le nombre de cœurs employés.
# Résultat : <dossier de travail>/resultat/linux/ps2run, windows/ps2run.exe et version.txt, que installer.sh met dans le dossier du jeu.
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
# shellcheck source=Spartan-PC/outils/langue.sh
. "$ici/langue.sh"
if [ $# -ne 2 ] || [ ! -f "$1" ]; then
  dit "$(sed -n '2,8p' "$0" | cut -c3-)" "Builds both programs (Linux and Windows) from your image of the European PS2 disc (SLES-53393).

  ./construire.sh \"<disc image>.iso\" <work folder>

It takes podman, git and python3, about 5 GB of free space, and the Internet the first time. Nothing is installed in the system: all of it
happens in a container and in the work folder. COEURS=4 limits the number of processor cores.
Result: <work folder>/resultat/linux/ps2run, windows/ps2run.exe and version.txt, which installer.sh puts into the game's folder."
  exit 2
fi
for o in podman git python3; do command -v "$o" > /dev/null || { dit "Il manque « $o » : installez-le, puis relancez." "'$o' is missing: install it, then start again." >&2; exit 1; }; done
# le disque d'abord : chez un joueur qui a une autre édition, inutile de tout télécharger avant de le dire. Le nom du programme du jeu est au début de l'image
LC_ALL=C grep -aqF 'SLES_533.93;1' <(head -c 1048576 "$1") || {
  dit "« ${1##*/} » n'est pas l'image du jeu européen (SLES-53393), la seule que ces outils connaissent." \
    "'${1##*/}' is not an image of the European game (SLES-53393), the only one these tools know." >&2; exit 1; }
# et sa copie : abîmée, elle donnerait un jeu qui s'arrête on ne sait pourquoi
[ "$(md5sum < "$1" | cut -d' ' -f1)" = 491931ef831f87bb22cceef3aca14871 ] || dit "Attention : « ${1##*/} » n'est pas la copie connue de ce disque (MD5 491931ef831f87bb22cceef3aca14871). Elle est peut-être abîmée, incomplète ou modifiée." \
  "Warning: '${1##*/}' is not the known copy of this disc (MD5 491931ef831f87bb22cceef3aca14871). It may be damaged, incomplete or changed." >&2
iso="$(readlink -f "$1")"; mkdir -p "$2"; t="$(cd "$2" && pwd)"; coeurs="${COEURS:-$(( ($(nproc) * 3 + 3) / 4 ))}"
depot=https://github.com/exoteric33/ps2-native-recomp; version=12a0107137fe7796114ffd8bb17d3bbff0625846
image=localhost/spartan-dev:ubuntu24.04
podman image exists "$image" || podman build -t "$image" -f "$ici/Containerfile" "$ici"
dans() {  # dans <dossier des sources> <commande...> : dans le conteneur, en priorité basse
  local sources="$1" garde=(); shift
  # un conteneur survit à ce qui l'a lancé. VERROU, un fichier que setup.sh --prepare tient verrouillé, dit s'il est encore là : sinon, tout s'arrête
  # shellcheck disable=SC2016
  [ -z "${VERROU:-}" ] || garde=(bash -c '"$@" & travail=$!; flock /verrou true & wait -n -p fini; code=$?; [ "$fini" = "$travail" ] || code=1; exit "$code"' -)
  podman run --rm --security-opt label=disable --userns=keep-id -e HOME=/tmp -e PS2_JOBS="$coeurs" \
    -v "$sources":/work -v "$t/linux/generated":/gen -v "$iso":/disc/spartan.iso:ro ${VERROU:+-v "$VERROU:/verrou"} -w /work "$image" "${garde[@]}" nice -n 15 "$@" 9>&-  # 9 : le verrou, que podman laisserait ouvert dans un programme à lui
}
note() {  # note <journal> <commande...> : sa sortie va dans ce journal. Si elle échoue, la fin s'affiche : sans cela, rien ne dirait pourquoi tout s'arrête
  local journal="$t/$1" code=0; shift
  "$@" >> "$journal" 2>&1 || code=$?
  if [ "$code" -ne 0 ]; then
    tail -n 20 "$journal" >&2
    dit "La construction a échoué (code $code). Tout est dans $journal" "The build failed (code $code). All of it is in $journal" >&2
    exit "$code"
  fi
}
"$ici/sources-kit.sh" "$t/linux" "$depot" "$version" "$ici/corrections"
"$ici/sources-kit.sh" "$t/windows" "$t/linux" "$version" "$ici/corrections"
# un dossier de travail commencé avec un autre conteneur : ce qui y est compilé nomme des outils qui ne sont plus là
[ "$(cat "$t/conteneur.txt" 2> /dev/null)" = "$image" ] || rm -rf "$t/linux/build" "$t/windows/build"
echo "$image" > "$t/conteneur.txt"
mkdir -p "$t/linux/generated" "$t/linux/games/spartan" "$t/resultat/linux" "$t/resultat/windows"
cp "$ici/entries.txt" "$ici/pas-de-temps.pnach" "$t/linux/games/spartan/"
python3 -I "$ici/programmes-vu.py" "$iso" "$t/linux/games/spartan"  # petits programmes graphiques du jeu : sans eux, il est trop lent
rm -f "$t"/[1-4]-*.log  # ceux d'une construction précédente
dit "== 1/4 outils du kit" "== 1/4 tools of the kit"
note 1-outils.log dans "$t/linux" bash scripts/setup.sh --native-only
dit "== 2/4 traduction du jeu et programme Linux" "== 2/4 translation of the game and Linux program"
# la bibliothèque C++ dans le programme : celle du joueur est souvent plus ancienne que celle du conteneur (voir Containerfile)
note 2-linux.log dans "$t/linux" env LDFLAGS="-static-libstdc++ -static-libgcc" bash scripts/port.sh spartan /disc/spartan.iso \
  --native-only --no-explore --pnach games/spartan/pas-de-temps.pnach
# quand le moteur d'affichage de PCSX2 ne se compile pas, le kit se contente de l'ancien : le jeu marcherait, avec une moins bonne image et sans les corrections
if grep -q 'new graphics could not be built' "$t/2-linux.log"; then
  tail -n 20 "$t"/linux/build/renderer-native-*/failed.log >&2
  dit "La construction a échoué : le moteur d'affichage ne se compile pas. Tout est dans $t/2-linux.log" "The build failed: the renderer does not compile. All of it is in $t/2-linux.log" >&2; exit 1
fi
cp "$t/linux/build/native-spartan/ps2run" "$t/resultat/linux/"
dit "== 3/4 compilateur pour Windows" "== 3/4 compiler for Windows"
[ -d "$t/windows/third_party/llvm-mingw" ] || note 3-windows-outils.log dans "$t/windows" sh scripts/fetch_win_cross.sh
note 3-windows-outils.log python3 -I "$ici/entetes-windows.py" "$t/windows" "$t/windows/third_party/llvm-mingw/generic-w64-mingw32/include" "$t/windows/winshim"
rm -f "$t/windows/winshim/Error.h" "$t/windows/winshim/Memory.h"  # deux fichiers du kit qui portent le nom d'un fichier de Windows
dit "== 4/4 programme Windows" "== 4/4 Windows program"
note 4-windows.log dans "$t/windows" cmake -S /work -B /work/build/win-spartan -G Ninja -DCMAKE_TOOLCHAIN_FILE=/work/cmake/win-x86_64-mingw.cmake -DCMAKE_BUILD_TYPE=Release \
  "-DCMAKE_CXX_FLAGS=-mavx2 -ffp-contract=off -isystem /work/winshim" -DPS2_GENERATED=/gen/spartan -DPS2_REQUIRE_SDL2=ON -DPS2_GS_PCSX2=ON
note 4-windows.log dans "$t/windows" ninja -C /work/build/win-spartan -j"$coeurs" ps2run
cp "$t/windows/build/win-spartan/ps2run.exe" "$t/resultat/windows/"
"$ici/noter-version.sh" "$t/resultat" "$version"
ls -la "$t/resultat/linux/ps2run" "$t/resultat/windows/ps2run.exe"
if grep -q 'left to the interpreter' "$t/2-linux.log"; then  # le jeu marche quand même : sans ce message, rien ne dirait pourquoi il est lent
  dit "Attention : le traducteur a refusé des programmes graphiques du jeu, qui sera plus lent. Lesquels : grep 'using interpreter' \"$t/2-linux.log\"" \
    "Warning: the translator refused some of the game's graphics programs; the game will be slower. Which ones: grep 'using interpreter' \"$t/2-linux.log\"" >&2
fi
dit "Pour les installer : $ici/installer.sh \"$t\"" "To install them: $ici/installer.sh \"$t\""

#!/usr/bin/env bash
# Spartan-forever : Spartan: Total Warrior en programme PC (Bazzite et autres Linux 64 bits)
set -u
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
# RecompLauncher donne un dossier pour tout ce qui n'est pas dans l'archive : le programme construit, les textures, la partie. Ailleurs, c'est celui-ci
donnees="${RECOMPLAUNCHER_DATA:-$ici}"
# les messages en français sur un système en français, en anglais ailleurs, comme outils/langue.sh : ce fichier-ci marche seul
langue="${LANGUE:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
dit() { if [[ $langue == fr* ]]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }
montre() {  # le message s'affiche aussi à l'écran, sous KDE et sous GNOME : lancé depuis le menu ou Steam, le jeu n'a pas de terminal
  echo "$1" >&2
  if [ -z "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] || [ -n "${RECOMPLAUNCHER:-}" ]; then return; fi  # RecompLauncher montre les siens (exit_codes de recomplauncher.json)
  if command -v kdialog > /dev/null; then kdialog --title "Spartan-forever" --error "$1"
  elif command -v zenity > /dev/null; then zenity --error --no-markup --title "Spartan-forever" --text "$1"; fi
}
arret() { montre "$2"; if [ -n "${RECOMPLAUNCHER:-}" ]; then exit "$1"; fi; exit 1; }  # arret <code pour RecompLauncher> <message>
if [ "${1:-}" = --version ]; then
  echo "Spartan-forever $(cat "$ici/VERSION")"
  if [ ! -f "$donnees/version.txt" ]; then dit "Programmes installés : version inconnue" "Installed programs: version unknown"; exit 1; fi
  sed 's/^/  /' "$donnees/version.txt"
  if (cd "$donnees" && grep -F '  linux/ps2run' version.txt | sha256sum -c --status); then dit "Le programme Linux installé est bien celui-là." "The installed Linux program is that one."
  else dit "Attention : linux/ps2run n'est pas celui que version.txt décrit." "Warning: linux/ps2run is not the one that version.txt describes."; exit 1; fi
  exit 0
fi
[ -x "$donnees/linux/ps2run" ] || arret 20 "$(dit "Le jeu n'est pas encore construit : il manque $donnees/linux/ps2run. Lancez setup.sh, dans le dossier du projet." \
  "The game is not built yet: $donnees/linux/ps2run is missing. Run setup.sh, in the project's folder.")"
# Deux bibliothèques que tous les Linux n'ont pas. Sans SDL2, le programme ne démarre pas ; sans shaderc, il prend son ancien moteur d'affichage, sans les
# corrections de l'image. ldconfig est souvent hors du PATH ; s'il manque aussi, le journal du jeu dira la même chose
paquets="Debian, Ubuntu: sudo apt install libsdl2-2.0-0 libshaderc1 ; Fedora: sudo dnf install SDL2 libshaderc ; Arch: sudo pacman -S sdl2-compat shaderc"
absent="$(LC_ALL=C ldd "$donnees/linux/ps2run" 2> /dev/null | grep 'not found')"
case "$absent" in
  *GLIBC_*) arret 23 "$(dit "Ce Linux est trop ancien pour le programme du jeu. Fait par outils/construire.sh, il demande au moins Ubuntu 24.04, Debian 13, Fedora 40 ou un système aussi récent (glibc 2.39)." \
    "This Linux is too old for the game's program. As outils/construire.sh builds it, it needs at least Ubuntu 24.04, Debian 13, Fedora 40 or a system as recent (glibc 2.39).")" ;;
  *SDL2*) arret 22 "$(dit "Il manque la bibliothèque SDL2." "The library SDL2 is missing.") $paquets" ;;
esac
bibliotheques="$(PATH="$PATH:/usr/sbin:/sbin" ldconfig -p 2> /dev/null)"
if [ -z "${SPARTAN_ATELIER:-}" ] && [ -n "$bibliotheques" ] && [[ $bibliotheques != *libshaderc* ]]; then  # l'AppImage apporte la sienne
  montre "$(dit "Il manque la bibliothèque shaderc : le jeu va s'ouvrir avec une image moins bonne." "The library shaderc is missing: the game will open with a poorer picture.") $paquets"
fi
# L'image du jeu européen, même s'il y en a d'autres à côté : le nom de son programme est au début, dans le répertoire du disque.
bon_disque() { head -c 1048576 "$1" 2> /dev/null | LC_ALL=C grep -aqF 'SLES_533.93;1'; }
disque=""; autre=""; shopt -s nocaseglob  # .ISO aussi
images=("$ici"/*.iso "$ici"/../*.iso)
if [ "${1:-}" = --disc ] && [ $# -gt 1 ]; then images=("$2"); shift 2; fi  # Spartan.sh --disc <image>.iso : celle-là, où qu'elle soit
for f in "${images[@]}"; do
  [ -f "$f" ] || continue
  if bon_disque "$f"; then disque="$f"; break; else autre="${f##*/}"; fi
done
shopt -u nocaseglob
[ -n "$disque$autre" ] || arret 21 "$(dit "Image du disque introuvable : placez votre fichier .iso dans $ici ou dans le dossier juste au-dessus." \
  "Disc image not found: put your .iso file in $ici or in the folder above it.")"
[ -n "$disque" ] || arret 21 "$(dit "« $autre » n'est pas l'image du jeu européen (SLES-53393), la seule que ce programme connaisse. Placez la bonne dans $ici ou dans le dossier juste au-dessus." \
  "'$autre' is not an image of the European game (SLES-53393), the only one this program knows. Put the right one in $ici or in the folder above it.")"
# Réglages de départ, s'il n'y en a pas : sans eux, le programme prend son ancien moteur d'affichage, sans les corrections de l'image.
partie="$donnees/partie"; if [ ! -e "$partie/keys.ini" ]; then mkdir -p "$partie"; cp "$ici/outils/keys-depart.ini" "$partie/keys.ini"; fi
# Les boutons de la manette qui joue : le programme la reconnaît, et prend dans boutons-xbox/ les images des lettres A, B, X et Y quand ce n'est pas une
# manette PlayStation. BOUTONS=xbox ou BOUTONS=playstation force le choix.
export PS2_TEX_BUTTONS="$donnees/boutons-xbox" PS2_BUTTONS="${BOUTONS:-}"
export PS2_TEX_PACK="${PS2_TEX_PACK:-$donnees/textures}" PS2_WINDOW_TITLE="Spartan-forever"
# Sols et murs vus de loin : sans ce réglage, les joints des dalles deviennent des pointillés. PS2_GS_FIXES=mipmap=1 rend le réglage du jeu.
export PS2_GS_FIXES="${PS2_GS_FIXES:-mipmap=0,trilinearFiltering=2,anisotropy=16}"
export SDL_APP_ID="${SDL_APP_ID:-spartan-forever}"  # le nom du lanceur du menu : la fenêtre prend son icône
if [ "${RECOMPLAUNCHER_MODE:-}" = bigpicture ]; then set -- --fullscreen "$@"; fi  # lancé depuis un canapé, à la manette
"$donnees/linux/ps2run" --disc "$disque" --window --game-dir "$partie" --memcard "$partie/spartan.ps2" --widescreen-patches "$ici/outils/16-9.txt" "$@" &
jeu=$!; trap 'kill "$jeu" 2> /dev/null' INT TERM HUP  # Steam et Ctrl+C arrêtent ce script : le jeu doit s'arrêter avec lui, et garder ses sauvegardes
wait "$jeu"; code=$?
if [ "$code" -gt 128 ] && kill -0 "$jeu" 2> /dev/null; then wait "$jeu"; exit 0; fi  # arrêté par l'un des deux : le jeu finit d'écrire
case "$code" in 0 | 129 | 130 | 137 | 143) exit 0 ;; 2) exit 2 ;; esac  # 2 : une option que le jeu ne connaît pas, il vient de le dire
montre "$(dit "Le jeu s'est arrêté sur une erreur ($code). Le dernier fichier de $partie/logs dit pourquoi." "The game stopped on an error ($code). The newest file in $partie/logs says why.")"
exit "$code"

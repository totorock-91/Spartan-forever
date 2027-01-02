#!/usr/bin/env bash
# De l'image de votre disque au jeu, d'un seul coup (Linux) : construit le programme, le met en place et dans le menu des applications, puis fait les textures.
#
#   ./setup.sh ["<image du disque>.iso"] [--textures | --no-textures] [--work <dossier de travail>] [--yes]
#   ./setup.sh --prepare --game=<image du disque>.iso [--textures]     pour RecompLauncher : ni question, ni menu, ni textures si on ne les demande pas
#
# Sans image donnée, il prend celle du jeu européen rangée ici, dans Spartan-PC/ ou dans le dossier au-dessus ; sinon, il la demande. Relancez-le après une mise
# à jour : ce qui n'a pas changé n'est pas refait. --yes prend la réponse proposée à chaque question.
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; jeu="$ici/Spartan-PC"
chmod +x "$jeu/Spartan.sh" "$jeu"/outils/*.sh 2> /dev/null || true  # certains extracteurs de ZIP perdent le droit d'exécution
# shellcheck source=Spartan-PC/outils/langue.sh
. "$jeu/outils/langue.sh"
donnees="${RECOMPLAUNCHER_DATA:-$jeu}"  # RecompLauncher a son dossier pour tout ce qui n'est pas dans l'archive, voir Spartan.sh
iso=""; travail="$ici/travail"; [ "$donnees" = "$jeu" ] || travail="$donnees/cache"
preparer=0; textures=""; questions=1; [ -t 0 ] || questions=0
while [ $# -gt 0 ]; do
  case "$1" in
    --textures) textures=1 ;;
    --no-textures) textures=0 ;;
    --work) [ $# -gt 1 ] || { dit "--work demande un dossier." "--work needs a folder." >&2; exit 2; }; travail="$2"; shift ;;
    --yes) questions=0 ;;
    --prepare) preparer=1; questions=0 ;;
    --game=*) iso="${1#--game=}" ;;
    -*) dit "$(sed -n '2,8p' "$0" | cut -c3-)" "From your disc image to the game in one go (Linux): builds the program, puts it in place and into the applications menu, then makes the textures.

  ./setup.sh [\"<disc image>.iso\"] [--textures | --no-textures] [--work <work folder>] [--yes]
  ./setup.sh --prepare --game=<disc image>.iso [--textures]     for RecompLauncher: no questions, no menu entry, and textures only when asked for

Without an image, it takes the one of the European game that lies here, in Spartan-PC/ or in the folder above; if there is none, it asks. Run it again after an
update: what has not changed is not made again. --yes takes the suggested answer to every question."
        [ "$1" = --help ] || [ "$1" = -h ] && exit 0; exit 2 ;;
    *) iso="$1" ;;
  esac
  shift
done
arret() { echo >&2; dit "$1" "$2" >&2; exit 1; }
demande() {  # demande <réponse proposée : o ou n> <en français> <en anglais> : vrai si la réponse est oui
  local reponse="$1" choix; choix="$(dit "[O/n]" "[Y/n]")"; [ "$1" = o ] || choix="$(dit "[o/N]" "[y/N]")"
  if [ "$questions" = 1 ]; then read -r -p "$(dit "$2" "$3") $choix " reponse || true; reponse="${reponse:-$1}"; fi
  case "$reponse" in [oOyY]*) return 0 ;; *) return 1 ;; esac
}
bon_disque() { LC_ALL=C grep -aqF 'SLES_533.93;1' <(head -c 1048576 "$1" 2> /dev/null); }
jeu_ouvert() { local p; for p in /proc/[0-9]*/exe; do if [ "$p" -ef "$donnees/linux/ps2run" ]; then return 0; fi; done; return 1; }

echo "Spartan-forever $(cat "$jeu/VERSION")"
# 1. ce PC peut-il construire le jeu, et le faire tourner ?
if [ "$(uname -m)" != x86_64 ] || ! grep -qw avx2 /proc/cpuinfo; then
  arret "Ce processeur ne connaît pas l'AVX2 : le jeu ne démarrerait pas. Il faut un Intel Core de 2013 ou plus récent, ou un AMD Ryzen." \
    "This processor does not have AVX2: the game would not start. It takes an Intel Core from 2013 or later, or an AMD Ryzen."
fi
# shellcheck source=Spartan-PC/outils/preparer.sh
if [ "$preparer" = 1 ]; then . "$jeu/outils/preparer.sh"; fi  # il s'arrête là si tout est à jour
manque=(); outils=(podman git python3 curl); [ -z "${SPARTAN_ATELIER:-}" ] || outils=()  # l'AppImage apporte les siens
for o in "${outils[@]}"; do command -v "$o" > /dev/null || manque+=("$o"); done
if [ ${#manque[@]} -gt 0 ]; then
  # shellcheck disable=SC1091
  famille="$( (. /etc/os-release && echo "${ID:-} ${ID_LIKE:-}") 2> /dev/null || true)"; commande=""
  case " $famille " in
    *" debian "* | *" ubuntu "*) commande="sudo apt install ${manque[*]}" ;;
    *" fedora "*) commande="sudo dnf install ${manque[*]}" ;;
    *" arch "*) commande="sudo pacman -S ${manque[*]}"; commande="${commande/python3/python}" ;;
  esac
  arret "Il manque : ${manque[*]}. ${commande:+Installez-les avec : $commande, puis relancez.}" "Missing: ${manque[*]}. ${commande:+Install them with: $commande, then start again.}"
fi
# 2. l'image du disque
if [ -z "$iso" ]; then
  shopt -s nocaseglob  # .ISO aussi
  for f in "$ici"/*.iso "$jeu"/*.iso "$ici"/../*.iso; do if [ -f "$f" ] && bon_disque "$f"; then iso="$f"; break; fi; done
  shopt -u nocaseglob
  if [ -z "$iso" ] && [ "$questions" = 1 ]; then
    titre="$(dit "L'image du disque européen (SLES-53393)" "The image of the European disc (SLES-53393)")"
    if [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && command -v kdialog > /dev/null; then iso="$(kdialog --title "$titre" --getopenfilename "$HOME" '*.iso *.ISO' 2> /dev/null || true)"
    elif [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && command -v zenity > /dev/null; then iso="$(zenity --file-selection --title "$titre" --file-filter '*.iso *.ISO' 2> /dev/null || true)"
    else read -r -p "$titre (.iso) : " iso || true; iso="${iso#[\"\']}"; iso="${iso%[\"\']}"; iso="${iso/#\~/$HOME}"; fi
  fi
  [ -n "$iso" ] || arret "Image du disque introuvable : placez votre fichier .iso dans $ici, ou donnez son chemin : ./setup.sh \"<image>.iso\"" \
    "Disc image not found: put your .iso file in $ici, or give its path: ./setup.sh \"<image>.iso\""
fi
[ -f "$iso" ] || arret "Image du disque introuvable : $iso" "Disc image not found: $iso"
bon_disque "$iso" || arret "« ${iso##*/} » n'est pas l'image du jeu européen (SLES-53393), la seule que ces outils connaissent." \
  "'${iso##*/}' is not an image of the European game (SLES-53393), the only one these tools know."
iso="$(readlink -f "$iso")"; dit "Disque : $iso" "Disc: $iso"
if [ "$preparer" = 1 ]; then prepare; exit 0; fi
# 3. ce qu'il reste à faire, et la place
mkdir -p "$travail"; travail="$(cd "$travail" && pwd)"
# un dossier neuf ou vide est à nous : lui seul pourra être effacé à la fin
[ -n "$(ls -A "$travail")" ] || touch "$travail/.spartan-forever"
if [ -d "$donnees/textures" ]; then textures=0
elif [ -z "$textures" ]; then
  if demande o "Faire aussi les textures ×4 et les boutons Xbox ? Une demi-heure de plus sur un PC rapide, sur le processeur seulement. Vous pourrez déjà jouer." \
    "Make the ×4 textures and the Xbox buttons too? Half an hour more on a fast PC, on the processor only. You will be able to play already."; then textures=1; else textures=0; fi
fi
besoin=5; [ "$textures" = 0 ] || besoin=8
libre=$(( $(df -Pk "$travail" | awk 'NR == 2 { print $4 }') / 1048576 ))
if [ "$libre" -lt "$besoin" ]; then
  demande n "Il ne reste que $libre Go dans $travail, et il en faut environ $besoin. Continuer quand même ?" "Only $libre GB are free in $travail, and it takes about $besoin. Go on anyway?" || exit 1
fi
if jeu_ouvert; then arret "Le jeu est ouvert : fermez-le, puis relancez." "The game is open: close it, then start again."; fi
# 4. le programme. Le lanceur cherche un .iso dans le dossier du jeu et juste au-dessus : une image rangée ou nommée autrement y est reliée, jamais par-dessus un
# autre fichier, et copiée là où les liens n'existent pas (exFAT)
trouve=0; for f in "$jeu"/*.iso "$ici"/*.iso; do if [ -f "$f" ] && bon_disque "$f"; then trouve=1; break; fi; done
if [ "$trouve" = 0 ]; then
  lien="${iso##*/}"; lien="$jeu/${lien%.*}"; if [ -e "$lien.iso" ]; then lien="$lien (SLES-53393)"; fi
  [ -e "$lien.iso" ] || ln -sf "$iso" "$lien.iso" 2> /dev/null || cp "$iso" "$lien.iso"
fi
dit "Construction du jeu : 5 à 10 minutes la première fois. Le PC reste utilisable." "Building the game: 5 to 10 minutes the first time. You can go on using the PC."
"$jeu/outils/construire.sh" "$iso" "$travail"
"$jeu/outils/installer.sh" "$travail"
[ "$donnees" != "$jeu" ] || "$jeu/outils/lanceur-kde.sh"  # RecompLauncher fait ses raccourcis lui-même
# 5. les textures
if [ "$textures" = 1 ]; then
  dit "Le jeu est prêt : vous pouvez déjà jouer. Les textures sont en route ; interrompues, elles reprennent où elles en étaient." \
    "The game is ready: you can play already. The textures are under way; when interrupted, they go on where they stopped."
  [ -d "$travail/textures" ] || "$jeu/outils/textures.sh" "$iso" "$travail"
  if jeu_ouvert; then
    dit "Les textures sont faites. Fermez le jeu pour les mettre en place." "The textures are done. Close the game to put them in place."
    while jeu_ouvert; do sleep 2; done
  fi
  "$jeu/outils/installer.sh" "$travail"
fi
# 6. et après
if [ -e "$travail/.spartan-forever" ]; then
  image="$(sed -n 's/^image=//p' "$jeu/outils/construire.sh")"; octets="$(podman image inspect --format '{{.Size}}' "$image" 2> /dev/null || echo 0)"
  go="$(( ($(du -sk "$travail" | cut -f1) + octets / 1024 + 524288) / 1048576 ))"
  if demande n "Effacer les outils de construction, environ $go Go ? Les garder rend la prochaine mise à jour plus rapide." "Delete the build tools, about $go GB? Keeping them makes the next update faster."; then
    rm -rf "$travail"; [ -z "$image" ] || podman rmi "$image" > /dev/null 2>&1 || true
  fi
fi
echo
dit "C'est prêt. Lancez « Spartan-forever » depuis le menu des applications, ou $jeu/Spartan.sh" "All done. Start \"Spartan-forever\" from the applications menu, or $jeu/Spartan.sh"
if [ "$questions" = 1 ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && demande o "Jouer maintenant ?" "Play now?"; then exec "$jeu/Spartan.sh"; fi

#!/usr/bin/env bash
# Refait le pack de textures x4 avec le modèle « Art Numérique » (Digital Art) d'Upscayl, à partir de votre image du disque.
#
#   ./textures.sh "<image du disque>.iso" <dossier de travail>
#
# Tout se calcule sur le PROCESSEUR, en priorité basse : la carte graphique n'est pas sollicitée. Comptez environ 30 minutes sur un
# Ryzen 7 5800X. Un calcul interrompu reprend où il s'était arrêté. Il faut curl et Internet la première fois ; Upscayl n'est pas
# nécessaire, son modèle vient de Real-ESRGAN.
# Résultat : <dossier de travail>/textures (le pack), <dossier de travail>/png (les mêmes images en PNG, à retoucher) et
# <dossier de travail>/boutons-xbox (les boutons A, B, X, Y, pour une manette Xbox).
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
# shellcheck source=Spartan-PC/outils/langue.sh
. "$ici/langue.sh"
if [ $# -ne 2 ] || [ ! -f "$1" ]; then
  dit "$(sed -n '2,10p' "$0" | cut -c3-)" "Makes the ×4 texture pack with the model that Upscayl calls \"Digital Art\", from your disc image.

  ./textures.sh \"<disc image>.iso\" <work folder>

All of it is computed on the PROCESSOR, at low priority: the graphics card has nothing to do. It takes about 30 minutes on a Ryzen 7 5800X. When
it is interrupted, it goes on where it stopped. It takes curl and the Internet the first time; Upscayl is not needed.
Result: <work folder>/textures (the pack), <work folder>/png (the same pictures, to look at or to change) and <work folder>/boutons-xbox
(the buttons A, B, X and Y, for an Xbox controller)."
  exit 2
fi
[ -n "${SPARTAN_ATELIER:-}" ] || command -v curl > /dev/null || { dit "Il manque « curl » : installez-le, puis relancez." "'curl' is missing: install it, then start again." >&2; exit 1; }
iso="$(readlink -f "$1")"; mkdir -p "$2"; t="$(cd "$2" && pwd)"
if [ -e "$t/textures" ]; then dit "$t/textures existe déjà : déplacez-le d'abord." "$t/textures is already there: move it away first." >&2; exit 1; fi
if [ -n "${SPARTAN_ATELIER:-}" ]; then  # l'AppImage apporte tout : Python et ses bibliothèques, la table et le modèle
  exec nice -n 19 "$SPARTAN_ATELIER/python/bin/python3" -X utf8 "$ici/textures/faire.py" "$iso" "$SPARTAN_ATELIER/kit/pcsx2-gs/pcsx2/GS/GSTables.cpp" "$SPARTAN_ATELIER/modele/realesrgan-x4plus-anime" "$t"
fi
# textures.ps1 lit ces deux lignes : les mêmes fichiers sous Windows
table=https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/12a0107137fe7796114ffd8bb17d3bbff0625846/pcsx2-gs/pcsx2/GS/GSTables.cpp
archive=https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-ubuntu.zip; empreinte=e5aa6eb131234b87c0c51f82b89390f5e3e642b7b70f2b9bbe95b6a285a40c96
# uv va chercher Python et ses bibliothèques. S'il n'est pas installé, le même que sous Windows, dans le dossier de travail
uv="$(command -v uv || true)"
if [ -z "$uv" ]; then
  uv="$t/uv/uv"; export UV_PYTHON_INSTALL_DIR="$t/uv/python" UV_CACHE_DIR="$t/uv/cache"
  if [ ! -x "$uv" ]; then
    mkdir -p "$t/uv"
    curl -fsSL --retry 3 -o "$t/uv/uv.tar.gz" https://github.com/astral-sh/uv/releases/download/0.14.0/uv-x86_64-unknown-linux-gnu.tar.gz
    echo "5ef099434875a9c9178db4c6d058b829f9b0619aaf9258ee38dec848acc216b9  $t/uv/uv.tar.gz" | sha256sum -c --status || {
      rm -f "$t/uv/uv.tar.gz"; dit "uv n'est pas le fichier attendu : il est supprimé, relancez." "uv is not the expected file: it is deleted, start again." >&2; exit 1; }
    tar -xzf "$t/uv/uv.tar.gz" -C "$t/uv" --strip-components=1
  fi
fi
p="$t/python/bin/python"
[ -x "$p" ] || "$uv" venv -q -p 3.13 "$t/python"
"$uv" pip install -q -p "$p" --require-hashes -r "$ici/textures/requirements.txt"
if [ ! -f "$t/GSTables.cpp" ]; then curl -fsSL --retry 3 -o "$t/GSTables.cpp.partiel" "$table"; mv "$t/GSTables.cpp.partiel" "$t/GSTables.cpp"; fi
modele="${MODELE:-$t/real-esrgan.zip}"  # MODELE=<chemin sans .param> : un autre modèle d'Upscayl de même forme
if [ -z "${MODELE:-}" ] && [ ! -f "$modele" ]; then
  dit "Téléchargement du modèle (45 Mo)" "Downloading the model (45 MB)"; curl -fsSL --retry 3 -o "$modele.partiel" "$archive"
  if ! echo "$empreinte  $modele.partiel" | sha256sum -c --status; then
    rm -f "$modele.partiel"; dit "Le modèle téléchargé n'est pas le fichier attendu : il est supprimé, relancez." "The downloaded model is not the expected file: it is deleted, start again." >&2; exit 1
  fi
  mv "$modele.partiel" "$modele"
fi
exec nice -n 19 "$p" -X utf8 "$ici/textures/faire.py" "$iso" "$t/GSTables.cpp" "$modele" "$t"

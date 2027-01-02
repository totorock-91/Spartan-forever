#!/usr/bin/env bash
# Fait l'AppImage de Linux : Spartan-forever-<version>-linux-x86_64.AppImage, et son empreinte. Rien n'y vient du jeu : elle construit le sien chez le joueur.
#
#   appimage/construire.sh <dossier de travail>
#
# Il faut podman, git et Internet, 4 Go et dix minutes la première fois. GitHub la fait pour chaque version (.github/workflows/version.yml).
# Pour l'essayer : APPIMAGE_ESSAI=<l'AppImage> pytest tests/test_construction_reelle.py
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; projet="$(cd "$ici/.." && pwd)"
if [ $# -ne 1 ]; then sed -n '2,7p' "$0" | cut -c3-; exit 2; fi
mkdir -p "$1"; t="$(cd "$1" && pwd)"; image=localhost/spartan-appimage:ubuntu22.04
commit="$(git -C "$projet" rev-parse HEAD)"; date="$(git -C "$projet" show -s --format=%ct HEAD)"
[ -z "$(git -C "$projet" status --porcelain)" ] || commit="$commit (avec des changements)"
podman build -q -t "$image" -f "$ici/Containerfile" "$ici"
dans() { podman run --rm --security-opt label=disable --userns=keep-id -e "NIVEAU=${NIVEAU:-19}" -v "$projet":/projet:ro -v "$t":/t "$image" nice -n 15 bash "$@"; }
dans /projet/appimage/fabrique.sh
rm -f "$t"/*.AppImage "$t"/*.AppImage.sha256
dans /projet/appimage/assemble.sh "$commit" "$date"
cd "$t" && for f in *.AppImage; do sha256sum "$f" > "$f.sha256"; echo "$t/$f"; done

#!/usr/bin/env bash
# Fait l'archive d'une version, et son empreinte : tout ce qu'il faut pour jouer, sans les essais ni la CI.
#
#   .github/archive.sh <étiquette ou commit> <dossier>
#
# Son nom dit les deux systèmes : sans eux, RecompLauncher la proposerait aussi sur Mac. recomplauncher.json y est en haut, sans quoi il ne sait pas installer le jeu.
set -euo pipefail
if [ $# -ne 2 ]; then sed -n '2,6p' "$0" | cut -c3-; exit 2; fi
depot="$(cd "$(dirname "$0")/.." && pwd)"; mkdir -p "$2"; dossier="$(cd "$2" && pwd)"
git -C "$depot" cat-file -e "$1:recomplauncher.json"
nom="Spartan-forever-$(git -C "$depot" show "$1:Spartan-PC/VERSION")-windows-linux-x64.zip"
git -C "$depot" archive --prefix=Spartan-forever/ -o "$dossier/$nom" "$1" ':!tests' ':!.github' ':!pyproject.toml' ':!.gitattributes'
cd "$dossier" && sha256sum "$nom" > "$nom.sha256" && echo "$dossier/$nom"

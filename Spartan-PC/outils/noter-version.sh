#!/usr/bin/env bash
# Écrit version.txt à côté des deux programmes : d'où ils viennent, et leurs empreintes pour reconnaître plus tard ceux qui sont installés.
#
#   ./noter-version.sh <dossier qui contient linux/ps2run, et windows/ps2run.exe s'il est fait> <version du kit>
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
if [ $# -ne 2 ]; then sed -n '2,4p' "$0" | cut -c3-; exit 2; fi
if [ -n "${SPARTAN_ATELIER:-}" ]; then commit="$(cat "$SPARTAN_ATELIER/commit.txt")"  # l'AppImage n'a pas de dépôt Git, et sait d'où elle vient
else commit="$(git -C "$ici" rev-parse HEAD 2> /dev/null || echo inconnu)"; fi
# des fichiers changés depuis ce commit : les programmes ne lui correspondent pas tout à fait
if [ -z "${SPARTAN_ATELIER:-}" ] && [ "$commit" != inconnu ] && [ -n "$(git -C "$ici/.." status --porcelain -- . 2> /dev/null)" ]; then commit="$commit (avec des changements)"; fi
cd "$1"
{
  echo "version $(cat "$ici/../VERSION")"
  echo "commit $commit"
  echo "kit $2"
  echo "construit le $(date +%Y-%m-%d)"
  sha256sum linux/ps2run; if [ -f windows/ps2run.exe ]; then sha256sum windows/ps2run.exe; fi
} > version.txt

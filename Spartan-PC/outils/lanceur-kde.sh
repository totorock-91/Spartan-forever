#!/usr/bin/env bash
# Met le jeu dans le menu des applications, sous le nom « Spartan-forever », et le même lanceur dans le dossier du jeu, à double-cliquer
# dans Dolphin. Fait pour KDE, il marche aussi avec les autres bureaux. À relancer si vous déplacez le dossier du jeu.
#
#   ./lanceur-kde.sh
set -euo pipefail
ici="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"; jeu="$(cd "$ici/.." && pwd)"
# shellcheck source=Spartan-PC/outils/langue.sh
. "$ici/langue.sh"
menu="${SPARTAN_MENU:-${XDG_DATA_HOME:-$HOME/.local/share}/applications}"  # SPARTAN_MENU : pour les essais
# votre image, si vous en avez mis une ; sinon celle du projet
icone="$jeu/icone.png"; [ -f "$icone" ] || icone="$ici/icone.png"; [ -f "$icone" ] || icone=applications-games
commande="\"$jeu/Spartan.sh\""
# le signe % s'écrit %% dans un fichier .desktop, mais KDE ne l'accepte que dans les paramètres, pas dans le nom du programme
[[ $jeu == *%* ]] && commande="bash \"${jeu//%/%%}/Spartan.sh\""
lanceur="$jeu/Spartan-forever.desktop"
cat > "$lanceur" <<FIN
[Desktop Entry]
Type=Application
Name=Spartan-forever
GenericName=Spartan: Total Warrior
Comment=Spartan: Total Warrior, built from your PlayStation 2 disc
Comment[fr]=Spartan: Total Warrior, construit depuis votre disque PlayStation 2
Exec=$commande
Path=$jeu
Icon=$icone
Terminal=false
Categories=Game;ActionGame;
Keywords=spartan;total warrior;sparte;ps2;
StartupNotify=true
StartupWMClass=spartan-forever
SingleMainWindow=true
Actions=plein-ecran;

[Desktop Action plein-ecran]
Name=Start in full screen
Name[fr]=Démarrer en plein écran
Exec=$commande --fullscreen
Icon=view-fullscreen
FIN
chmod 755 "$lanceur"  # hors du menu, KDE ne lance un fichier .desktop que s'il est exécutable
mkdir -p "$menu"
install -m 644 "$lanceur" "$menu/spartan-forever.desktop"
# jusqu'à la version 1.7.0, le lanceur portait le nom du jeu : sans cela, le menu aurait deux entrées
vieux="$menu/spartan-total-warrior.desktop"
if [ -f "$vieux" ] && grep -q '^Exec=.*/Spartan-PC/Spartan\.sh' "$vieux"; then rm -f "$vieux"; fi
rm -f "$jeu/Spartan Total Warrior.desktop"
if command -v kbuildsycoca6 > /dev/null; then kbuildsycoca6 > /dev/null 2>&1 || true; fi  # le menu se met à jour tout de suite
dit "Lanceur créé dans le menu des applications et ici : $lanceur" "Launcher made in the applications menu and here: $lanceur"

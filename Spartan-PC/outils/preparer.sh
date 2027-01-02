# shellcheck shell=bash
# L'étape que RecompLauncher lance sans fenêtre : setup.sh --prepare --game=<image>.iso [--textures]. Chargé par setup.sh ; sous Windows : preparer.ps1.
#
# Elle revient après chaque nouvelle version : ce qui est à jour n'est pas refait. RecompLauncher suit les lignes « progress », montre les dernières lignes si elle
# échoue, et tue tout d'un coup quand le joueur annule : rien ne doit rester bloqué, ni continuer à tourner. Tout va dans le dossier qu'il donne,
# RECOMPLAUNCHER_DATA, le seul qu'il sache déplacer, garder et effacer.
# shellcheck disable=SC2154  # jeu, donnees, travail, iso et textures viennent de setup.sh

export PYTHONDONTWRITEBYTECODE=1  # pas de __pycache__ parmi les fichiers de l'archive
atelier="$travail/textures-x4"; liste="$donnees/textures.sha256"  # la liste : les textures faites ici, pour ne pas confondre avec celles du joueur

suivre() {  # suivre <de> <à> <commande...> : ses étapes « == 2/4 texte » et ses « 35% » deviennent des lignes « progress », entre ces deux centièmes
  local de="$1" a="$2" part="$1" n ligne texte="" attente code debut=$SECONDS; shift 2
  "$@" 2>&1 | while :; do
    code=0; attente=""; IFS= read -r -t 60 ligne || code=$?
    if [ "$code" -gt 128 ]; then attente=" ($(( (SECONDS - debut) / 60 )) min)"  # une minute sans rien de neuf : l'étape est redite, avec le temps passé
    else
      if [ -n "$ligne" ]; then printf '%s\n' "$ligne"; fi
      if [ "$code" -ne 0 ]; then break; fi
      if [[ $ligne =~ ^==\ ([0-9]+)/([0-9]+)\ (.+) ]]; then n=$(( de + (a - de) * (BASH_REMATCH[1] - 1) / BASH_REMATCH[2] )); texte="${BASH_REMATCH[3]%% (*}"  # sans la parenthèse, qui donne le chemin des journaux
      elif [[ $ligne =~ ^\ +(([0-9]+)%.*) ]]; then n=$(( de + (a - de) * BASH_REMATCH[2] * 9 / 1000 )); texte="${BASH_REMATCH[1]}"  # 100% : il reste le pack à écrire
      else continue; fi
      if [ "$n" -gt "$part" ]; then part=$n; fi
    fi
    printf 'progress 0.%02d %s%s\n' "$part" "$texte" "$attente"
  done
}

retire_textures() {  # celles d'ici seulement : un fichier que le joueur a changé ou ajouté reste
  rm -rf "$atelier"
  if [ ! -e "$liste" ]; then return; fi
  (cd "$donnees" && { find textures textures-png boutons-xbox -type f -exec sha256sum {} + 2> /dev/null || true; } | LC_ALL=C sort |
    LC_ALL=C comm -12 - <(LC_ALL=C sort textures.sha256) | cut -c67- | xargs -r -d '\n' rm -f  # les lignes communes : même nom et même contenu
    find textures textures-png boutons-xbox -type d -empty -delete 2> /dev/null || true)
  rm -f "$liste"
}

fait_textures() {
  # arrêté net pendant un déballage, l'un de ces deux dossiers peut être à moitié plein ; les images déjà agrandies, elles, restent
  if [ -e "$atelier/.en-cours" ]; then rm -rf "$atelier/uv" "$atelier/python"; fi
  mkdir -p "$atelier"; touch "$atelier/.en-cours"
  # uv garde ses téléchargements dans le dossier personnel, sauf si on lui en donne un autre
  export UV_CACHE_DIR="$atelier/uv/cache" UV_PYTHON_INSTALL_DIR="$atelier/uv/python"
  if [ ! -d "$atelier/textures" ]; then suivre "$1" 99 "$jeu/outils/textures.sh" "$iso" "$atelier" || return 1; fi
  if [ ! -e "$atelier/liste" ]; then
    (cd "$atelier" && find textures png boutons-xbox -type f -exec sha256sum {} +) | sed 's|  png/|  textures-png/|' > "$atelier/liste.partielle" || return 1
    mv "$atelier/liste.partielle" "$atelier/liste"
  fi
  local d source
  for d in textures-png boutons-xbox textures; do
    source="$atelier/${d#textures-}"; if [ ! -d "$source" ]; then continue; fi
    # ce que le joueur avait gardé passe devant ; --remove-destination : plusieurs noms partagent une image, et un seul change
    if [ -d "$donnees/$d" ]; then cp -a --remove-destination "$donnees/$d/." "$source/" || return 1; rm -rf "${donnees:?}/$d"; fi
    mv "$source" "$donnees/$d" || return 1
  done
  mv "$atelier/liste" "$liste"; rm -rf "$atelier"
}

complete_reglages() {  # RecompLauncher peut écrire keys.ini avant nous, avec ses seuls réglages : ils passent dans le fichier entier, qui explique les autres et les touches
  local f="$donnees/partie/keys.ini" nom valeur
  if grep -qs '^# keys.ini' "$f"; then return; fi
  mkdir -p "$donnees/partie"; cp "$jeu/outils/keys-depart.ini" "$f.neuf"
  if [ -e "$f" ]; then
    while IFS='=' read -r nom valeur; do
      nom="${nom//[[:space:]]/}"; valeur="$(sed -E 's/^[[:space:]]+|[[:space:]]+$//g' <<< "$valeur")"
      if ! [[ $nom =~ ^[a-z0-9_]+$ && $valeur =~ ^[A-Za-z0-9_.,+:\ -]*$ ]]; then continue; fi
      if grep -qE "^(# )?$nom *=" "$f.neuf"; then sed -i -E "s/^(# )?$nom *=.*/$nom = $valeur/" "$f.neuf"; else echo "$nom = $valeur" >> "$f.neuf"; fi
    done < "$f"
  fi
  mv "$f.neuf" "$f"
}

# RecompLauncher a vérifié le disque ; un autre lanceur, peut-être pas. « wrong-input game » rouvre la ligne où le joueur choisit son image
if [ ! -f "$iso" ] || ! bon_disque "$iso"; then
  raison_fr="Ce n'est pas l'image du jeu européen (SLES-53393), la seule que ces outils connaissent."
  raison_en="This is not an image of the European game (SLES-53393), the only one these tools know."
  echo "wrong-input game $(dit "$raison_fr" "$raison_en")"; arret "$raison_fr" "$raison_en"
fi
echo "progress 0.01 $(dit "Vérification" "Checking")"
# de quoi dépend le programme : les outils qui le font, et le disque (sa taille et sa date : le relire en entier prendrait trop de temps à chaque version)
construire="$jeu/outils/construire.sh"; fabrication=(Containerfile sources-kit.sh entetes-windows.py); besoin=5  # en Go, la première fois
if [ -n "${SPARTAN_ATELIER:-}" ]; then construire="$jeu/outils/construire-ici.sh"; fabrication=(construire-ici.sh "$SPARTAN_ATELIER/atelier.txt"); besoin=2; fi  # l'AppImage a ses outils
voulu="$(cd "$jeu/outils" && cat construire.sh entries.txt pas-de-temps.pnach programmes-vu.py corrections/*.patch "${fabrication[@]}" | sha256sum | cut -d' ' -f1) $(stat -Lc '%s %Y' "$iso")"
construit=0; if [ "$(cat "$donnees/construit.txt" 2> /dev/null)" = "$voulu" ] && [ -x "$donnees/linux/ps2run" ]; then construit=1; fi
if [ "$textures" != 1 ]; then textures=0; fi
if [ "$construit" = 1 ]; then
  if [ "$textures" = 0 ]; then retire_textures; fi
  if [ "$textures" = 0 ] || [ -e "$liste" ]; then echo "progress 1 Already built"; exit 0; fi
fi
if [ -n "${SPARTAN_ATELIER:-}" ]; then
  glibc="$(getconf GNU_LIBC_VERSION 2> /dev/null | cut -d' ' -f2)"
  if [ -n "$glibc" ] && [ "$(printf '%s\n' 2.35 "$glibc" | sort -V | head -n 1)" != 2.35 ]; then
    arret "Ce Linux est trop ancien (glibc $glibc) : il faut la 2.35 ou une plus récente, donc un système de 2022 ou après." "This Linux is too old (glibc $glibc): it takes 2.35 or later, so a system from 2022 or after."
  fi
elif [ -n "${FLATPAK_ID:-}" ] && ! command -v podman > /dev/null; then
  arret "La version Flatpak de RecompLauncher ne peut pas lancer podman, qui construit le jeu. Prenez l'AppImage du jeu, qui n'en a pas besoin." \
    "The Flatpak of RecompLauncher cannot run podman, which builds the game. Take the game's AppImage, which does not need it."
fi
bibliotheques="$(PATH="$PATH:/usr/sbin:/sbin" ldconfig -p 2> /dev/null || true)"
if [ -z "${SPARTAN_ATELIER:-}" ] && [ -n "$bibliotheques" ] && [[ $bibliotheques != *libSDL2-2.0.so.0* ]]; then
  arret "Il manque la bibliothèque SDL2, sans laquelle le jeu ne démarre pas. Installez-la, puis recommencez : sudo apt install libsdl2-2.0-0 libshaderc1 (Debian, Ubuntu), sudo dnf install SDL2 libshaderc (Fedora) ou sudo pacman -S sdl2-compat shaderc (Arch)." \
    "The library SDL2 is missing, and the game does not start without it. Install it, then set up again: sudo apt install libsdl2-2.0-0 libshaderc1 (Debian, Ubuntu), sudo dnf install SDL2 libshaderc (Fedora) or sudo pacman -S sdl2-compat shaderc (Arch)."
fi

menage() { if [ -s "$travail/.images" ]; then xargs podman rmi < "$travail/.images" > /dev/null 2>&1 || true; fi; rm -f "$travail/.images"; }

prepare() {
  local libre fin=97 debut=2 i
  mkdir -p "$travail"
  # un seul à la fois. Le conteneur de construire.sh surveille aussi ce verrou, et s'arrête dès qu'il se libère : tué d'un coup, rien ne peut plus l'arrêter d'ici
  export VERROU="$travail/.verrou"; exec 9> "$VERROU"
  flock -w 30 9 || arret "Une autre installation du jeu est en cours : attendez qu'elle finisse." "Another setup of the game is running: wait until it is done."
  find "$travail/linux/.git" "$travail/windows/.git" -name '*.lock' -delete 2> /dev/null || true  # laissés par un git tué net, ils bloqueraient le suivant
  if [ "$construit" = 1 ] || { [ -z "${SPARTAN_ATELIER:-}" ] && [ -e "$travail/resultat/version.txt" ]; }; then besoin=1; fi
  if [ "$textures" = 1 ] && [ ! -e "$liste" ]; then besoin=$((besoin + 3)); fi
  libre=$(( $(df -Pk "$travail" | awk 'NR == 2 { print $4 }') / 1048576 ))
  if [ "$libre" -lt "$besoin" ]; then
    arret "Il ne reste que $libre Go sur ce disque, et il en faut environ $besoin. Faites de la place, puis recommencez." "Only $libre GB are free on this drive, and it takes about $besoin. Make some room, then set up again."
  fi
  if [ "$construit" = 0 ]; then
    rm -f "$donnees/construit.txt"  # écrit de nouveau à la fin : une construction interrompue recommence
    # les images du conteneur, 1,8 Go, vont hors de ce dossier, et rien ne les y effacerait : celles que cette étape fait venir repartent avec elle
    if [ -z "${SPARTAN_ATELIER:-}" ] && [ ! -e "$travail/.images" ]; then
      for i in "$(sed -n 's/^image=//p' "$jeu/outils/construire.sh")" "$(sed -n 's/^FROM //p' "$jeu/outils/Containerfile")"; do podman image exists "$i" || echo "$i"; done > "$travail/.images.partiel"
      mv "$travail/.images.partiel" "$travail/.images"
    fi
    trap menage EXIT
    if [ "$textures" = 1 ] && [ ! -e "$liste" ]; then fin=25; fi
    [ -n "${SPARTAN_ATELIER:-}" ] || echo "progress 0.02 $(dit "Téléchargement des outils de construction" "Downloading the build tools")"
    suivre 2 "$fin" "$construire" "$iso" "$travail"
    menage; "$jeu/outils/installer.sh" "$travail"
    complete_reglages
    echo "$voulu" > "$donnees/construit.txt"; debut=$fin
  fi
  if [ "$textures" = 0 ]; then retire_textures
  elif [ ! -e "$liste" ]; then
    fait_textures "$debut" || arret "Le jeu est construit, mais pas ses textures. Recommencez : elles reprendront où elles en étaient. Ou décochez-les." \
      "The game is built, but not its textures. Set up again and they go on where they stopped, or turn them off."
  fi
  echo "progress 1 $(dit "Prêt" "Ready")"
}

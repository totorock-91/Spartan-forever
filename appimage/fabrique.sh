#!/usr/bin/env bash
# Dans le conteneur : fait le dossier de l'AppImage. construire.sh l'appelle, avec /projet (ce dépôt, en lecture seule) et /t (le dossier de travail).
#
# Tout ce qui ne vient pas du disque est déjà compilé ici : le traducteur, la console et le moteur d'affichage. Chez le joueur, il reste le code de son jeu, avec le
# compilateur que voici. Chaque étape faite reste : relancé, ce script reprend où il s'était arrêté.
set -euo pipefail
outils=/projet/Spartan-PC/outils; ici=/projet/appimage; export HOME=/tmp/maison; mkdir -p "$HOME" /t/prets; cd /t
prend() {  # prend <adresse> <fichier> <sha256>
  [ -f "$2" ] || { curl -fsSL --retry 5 -o "$2.partiel" "$1"; mv "$2.partiel" "$2"; }
  echo "$3  $2" | sha256sum -c --status || { rm -f "$2"; echo "$2 n'est pas le fichier attendu" >&2; exit 1; }
}
etape() {  # etape <nom> <fonction> : une seule fois, avec son journal
  [ -e "/t/prets/$1" ] && return
  echo "== $1"; local debut=$SECONDS
  (set -euo pipefail; "$2") > "/t/$1.log" 2>&1 || { tail -n 40 "/t/$1.log" >&2; echo "échec de l'étape $1 : /t/$1.log" >&2; exit 1; }
  touch "/t/prets/$1"; echo "   $((SECONDS - debut)) s"
}

fait_python() {  # Python et les bibliothèques des textures, cmake et ninja : les mêmes versions que textures.sh, vérifiées par leur empreinte
  # shellcheck disable=SC2016
  prend "$(grep -oE 'https://github.com/astral-sh/uv/releases/[^ ]+' "$outils/textures.sh")" uv.tar.gz "$(grep -oE '[0-9a-f]{64}  \$t/uv' "$outils/textures.sh" | cut -d' ' -f1)"
  mkdir -p uv; tar -xzf uv.tar.gz -C uv --strip-components=1
  export UV_CACHE_DIR=/t/uv/cache UV_PYTHON_INSTALL_DIR=/t/uv/python
  uv/uv python install 3.13; rm -rf python; cp -a "$(dirname "$(dirname "$(readlink -f "$(uv/uv python find --managed-python 3.13)")")")" python
  uv/uv pip install --python python/bin/python3 --break-system-packages --require-hashes --link-mode copy -r "$outils/textures/requirements.txt" -r "$ici/outils.txt"
}

fait_sdl() {
  prend https://github.com/libsdl-org/SDL/releases/download/release-2.32.10/SDL2-2.32.10.tar.gz sdl.tar.gz 5f5993c530f084535c65a6879e9b26ad441169b3e25d789d83287040a9ca5165
  rm -rf sdl-src sdl-build sdl; mkdir sdl-src; tar -xzf sdl.tar.gz -C sdl-src --strip-components=1
  cmake -S sdl-src -B sdl-build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DCMAKE_INSTALL_PREFIX=/t/sdl -DCMAKE_INSTALL_LIBDIR=lib -DSDL_STATIC=OFF -DSDL_TEST=OFF
  ninja -C sdl-build install/strip
  # rien ne doit être lié pour de bon : la vidéo, le son et les manettes viennent du Linux du joueur, et SDL les ouvre lui-même
  [ "$(readelf -d sdl/lib/libSDL2-2.0.so.0 | grep NEEDED | grep -vcE 'lib(c|m|dl|pthread|rt)\.so')" = 0 ]
  grep -E 'X11|WAYLAND|PULSE|PIPEWIRE|ALSA|LIBUDEV|DBUS' sdl-build/CMakeCache.txt | grep -i shared
  for v in X11 WAYLAND; do grep -q "#define SDL_VIDEO_DRIVER_$v 1" sdl/include/SDL2/SDL_config.h; done
  for v in PULSEAUDIO PIPEWIRE ALSA; do grep -q "#define SDL_AUDIO_DRIVER_$v 1" sdl/include/SDL2/SDL_config.h; done
}

fait_shaderc() {  # le moteur d'affichage compile ses programmes graphiques avec, pendant le jeu
  rm -rf shaderc; git clone -q --depth 1 --branch v2026.5 https://github.com/google/shaderc; [ "$(git -C shaderc rev-parse HEAD)" = a990be083b48bd2357fe0c2db553ca92ac125494 ]
  (cd shaderc && python3 utils/git-sync-deps)
  cmake -S shaderc -B shaderc/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_COMPILER=clang -DCMAKE_CXX_COMPILER=clang++ -DSHADERC_SKIP_TESTS=ON -DSHADERC_SKIP_EXAMPLES=ON \
    -DSHADERC_SKIP_COPYRIGHT_CHECK=ON -DSHADERC_ENABLE_WERROR_COMPILE=OFF -DCMAKE_SHARED_LINKER_FLAGS="-static-libstdc++ -static-libgcc -Wl,--exclude-libs,ALL"
  ninja -C shaderc/build libshaderc/libshaderc_shared.so.1
  strip -o libshaderc_shared.so.1 shaderc/build/libshaderc/libshaderc_shared.so.1
}

depot="$(sed -n 's/^depot=\(.*\); version=.*/\1/p' "$outils/construire.sh")"; version="$(sed -n 's/^depot=.*; version=//p' "$outils/construire.sh")"
options=(-DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++)
jeu=("-DCMAKE_CXX_FLAGS=-stdlib=libc++ -mavx2 -ffp-contract=off")  # ce que le kit choisira chez le joueur : ces parties et son jeu vont dans le même programme
fait_traducteur() {
  "$outils/sources-kit.sh" /t/kit "$depot" "$version" "$outils/corrections"
  bash kit/scripts/fetch_wgpu.sh
  cmake -S kit -B tools -G Ninja "${options[@]}" -DCMAKE_CXX_FLAGS=-stdlib=libc++ -DCMAKE_EXE_LINKER_FLAGS="-static-libstdc++ -static-libgcc -L/t/cxx"
  ninja -C tools eerecomp vurecomp
}
fait_console() { export PATH="/t/sdl/bin:$PATH" CMAKE_PREFIX_PATH=/t/sdl; cmake -S kit -B runtime -G Ninja "${options[@]}" "${jeu[@]}"; ninja -C runtime ps2runtime; }
fait_affichage() { export PATH="/t/sdl/bin:$PATH" CMAKE_PREFIX_PATH=/t/sdl; cmake -S kit -B renderer -G Ninja "${options[@]}" "${jeu[@]}" -DPS2_GS_PCSX2=ON -DPS2_GS_LIB=; ninja -C renderer ps2pcsx2gs; }

# « -static-libstdc++ » ne prend que libc++.a, sans sa moitié libc++abi.a : ce petit texte donne les deux à l'éditeur de liens
mkdir -p cxx; L=/usr/lib/llvm-20/lib; cp -L $L/libc++.a cxx/libc++_seule.a; cp -L $L/libc++abi.a cxx/; echo 'INPUT(libc++_seule.a libc++abi.a)' > cxx/libc++.a
export CCACHE_DISABLE=1
etape python fait_python
export PATH="/t/python/bin:$PATH"  # son cmake et son ninja
etape sdl fait_sdl
etape shaderc fait_shaderc
etape traducteur fait_traducteur
etape console fait_console
etape affichage fait_affichage
ls -la tools/eerecomp tools/vurecomp runtime/libps2runtime.a renderer/libps2pcsx2gs.a libshaderc_shared.so.1 sdl/lib/libSDL2-2.0.so.0

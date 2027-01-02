#!/usr/bin/env bash
# Dans le conteneur, après fabrique.sh : range tout dans le dossier de l'AppImage, puis en fait un fichier.
#
#   assemble.sh <commit> <date du commit, en secondes>
#
# Le fichier est un petit programme (type2-runtime) suivi d'un SquashFS. RecompLauncher lit recomplauncher.json à sa racine, et le déplie au lieu de le lancer.
set -euo pipefail
ici=/projet/appimage; d=/t/AppDir; commun="$d/usr/share/spartan-forever"; a="$d/usr/atelier"; L=/usr/lib/llvm-20; x=x86_64-linux-gnu; export SOURCE_DATE_EPOCH="$2"  # les dates de tous les fichiers
rm -rf "$d"; mkdir -p "$d/usr/lib" "$commun/Spartan-PC" "$a"/{llvm/bin,llvm/lib,sdl,kit/build/tools,prefait,modele} "$a/sysroot/usr/lib/gcc/$x" "$a/sysroot/usr/include" "$a/sysroot/usr/lib/$x" "$d/usr/share/doc/spartan-forever"

# 1. ce qui se lance, et les scripts du projet
cp "$ici/AppRun" "$ici/spartan-forever.desktop" /projet/recomplauncher.json "$d/"; cp /projet/Spartan-PC/outils/icone.png "$d/spartan-forever.png"; ln -s spartan-forever.png "$d/.DirIcon"
cp "$ici/fenetre.py" /projet/setup.sh "$commun/"; cp -R /projet/Spartan-PC/{outils,Spartan.sh,VERSION} "$commun/Spartan-PC/"
rm -f "$commun"/Spartan-PC/outils/*.{cmd,ps1,cpp}; find "$commun" -name __pycache__ -prune -exec rm -rf {} +
cp -P /t/sdl/lib/libSDL2-2.0.so* "$d/usr/lib/"; cp /t/libshaderc_shared.so.1 "$d/usr/lib/"

# 2. le compilateur, avec ses propres bibliothèques : il ne demande au système que la glibc
cp -L $L/bin/clang-20 "$a/llvm/bin/clang-20"; cp -L $L/bin/lld "$a/llvm/bin/lld"; cp -L $L/bin/llvm-ar "$a/llvm/bin/llvm-ar"
for n in clang clang++; do ln -s clang-20 "$a/llvm/bin/$n"; done; ln -s lld "$a/llvm/bin/ld.lld"; for n in llvm-ranlib ar ranlib; do ln -s llvm-ar "$a/llvm/bin/$n"; done
for p in clang-20 lld llvm-ar; do ldd "$a/llvm/bin/$p" | awk '$3 ~ "^/" { print $3 }'; done | sort -u | grep -vE '/(libc|libm|libdl|libpthread|librt)\.so' | while read -r f; do cp -Ln "$f" "$a/llvm/lib/" 2> /dev/null || true; done
for f in "$a"/llvm/lib/*.so*; do patchelf --set-rpath "\$ORIGIN" "$f"; done; for p in clang-20 lld llvm-ar; do patchelf --set-rpath "\$ORIGIN/../lib" "$a/llvm/bin/$p"; done
mkdir -p "$a/llvm/lib/clang/20"; cp -RL $L/lib/clang/20/include "$a/llvm/lib/clang/20/"; mkdir -p "$a/llvm/include"; cp -RL $L/include/c++ "$a/llvm/include/"
cp /t/cxx/*.a "$a/llvm/lib/"
# ce que clang lit à chaque appel : où tout se trouve, d'où que l'AppImage soit dépliée, et la bibliothèque C++ mise dans le programme
printf '%s\n' '--sysroot=<CFGDIR>/../../sysroot' "--gcc-install-dir=<CFGDIR>/../../sysroot/usr/lib/gcc/$x/12" '-L<CFGDIR>/../lib' \
  -fuse-ld=lld -static-libstdc++ -static-libgcc -Wno-unused-command-line-argument > "$a/llvm/bin/clang++.cfg"; cp "$a/llvm/bin/clang++.cfg" "$a/llvm/bin/clang.cfg"

# 3. la bibliothèque C d'Ubuntu 22.04 : le programme construit marche partout où elle est au moins aussi récente
s="$a/sysroot"; cp -RL /usr/include/{X11,linux,asm-generic,rpc,rpcsvc,net,netinet,arpa,misc,mtd,rdma,scsi,sound,video,xen,drm,protocols} "$s/usr/include/" 2> /dev/null || true
dpkg -L libc6-dev linux-libc-dev | grep '^/usr/include/' | while read -r f; do if [ -f "$f" ]; then mkdir -p "$s$(dirname "$f")"; cp -L "$f" "$s$f"; fi; done
for f in crt1.o crti.o crtn.o Scrt1.o rcrt1.o gcrt1.o libc.so libc_nonshared.a libm.so libdl.a libpthread.a librt.a libutil.a libc.so.6 libm.so.6 libmvec.so.1 libdl.so.2 libpthread.so.0 librt.so.1 ld-linux-x86-64.so.2; do
  if [ -e "/usr/lib/$x/$f" ]; then cp -L "/usr/lib/$x/$f" "$s/usr/lib/$x/"; fi; done
ln -s usr/lib "$s/lib"; mkdir "$s/lib64"; ln -s "../usr/lib/$x/ld-linux-x86-64.so.2" "$s/lib64/"
mkdir "$s/usr/lib/gcc/$x/12"; cp -L /usr/lib/gcc/$x/12/{crtbegin.o,crtbeginS.o,crtbeginT.o,crtend.o,crtendS.o,libgcc.a,libgcc_eh.a} "$s/usr/lib/gcc/$x/12/"

# 4. Python, sans ce qui ne sert pas ici
cp -a /t/python "$a/python"; p="$a/python/lib/python3.13"
rm -rf "$a"/python/{include,share,BUILD} "$p"/{test,idlelib,ensurepip,turtledemo,pydoc_data,lib2to3} "$p"/site-packages/{pip*,cmake/data/{doc,share/{doc,vim,emacs,bash-completion}},numpy/*/tests,onnx/{test,backend/test/data},onnxruntime/{tools,transformers,quantization}}
rm -f "$p"/site-packages/cmake/data/bin/{ctest,cpack,ccmake,cmake-gui}; find "$a/python" -name __pycache__ -prune -exec rm -rf {} +
# les lanceurs de pip portent le chemin de ce conteneur : cmake et ninja directement
n="$(readlink -f /t/python/bin/ninja)"; find "$a/python/bin" -mindepth 1 ! -name 'python*' -delete; rm -f "$a"/python/bin/python*-config
ln -s ../lib/python3.13/site-packages/cmake/data/bin/cmake "$a/python/bin/cmake"; cp "$n" "$a/python/bin/ninja"
# compilés d'avance, et jamais comparés à leurs sources : Python n'écrit alors rien dans l'AppImage dépliée, et démarre plus vite
"$a/python/bin/python3" -B -m compileall -f -q -j 0 --invalidation-mode unchecked-hash "$p" "$commun/Spartan-PC/outils" "$commun/fenetre.py" > /dev/null || true

# 5. SDL2 pour l'édition de liens, et le kit : ses sources corrigées, son traducteur, et ses deux grandes parties compilées
cp -a /t/sdl/{bin,include} "$a/sdl/"; mkdir "$a/sdl/lib"; cp -a /t/sdl/lib/{cmake,libSDL2*} "$a/sdl/lib/"
git -C /t/kit ls-files -z | grep -zvE '^(app|docs)/' | tar -C /t/kit --null -c -T - | tar -x -C "$a/kit"
mkdir -p "$a/kit/tools/update" "$a/kit/third_party"; cp -a /t/kit/third_party/wgpu-native "$a/kit/third_party/"
git -C /t/kit rev-parse HEAD > "$a/kit/tools/update/installed.txt"
strip -o "$a/kit/build/tools/eerecomp" /t/tools/eerecomp; strip -o "$a/kit/build/tools/vurecomp" /t/tools/vurecomp
printf 'build eerecomp: phony\nbuild vurecomp: phony\n' > "$a/kit/build/tools/build.ninja"  # rien à refaire : port.sh le demande à ninja
cp /t/runtime/libps2runtime.a /t/renderer/libps2pcsx2gs.a "$a/prefait/"; strip --strip-debug "$a"/prefait/*.a
cat >> "$a/kit/scripts/runtime.sh" <<'FIN'

# Spartan-forever, AppImage : ces deux bibliothèques sont déjà compilées, avec les mêmes options
shared_runtime() { runtime_lib="$SPARTAN_ATELIER/prefait/libps2runtime.a"; runtime_ready=1; }
shared_renderer() { renderer_lib="$SPARTAN_ATELIER/prefait/libps2pcsx2gs.a"; renderer_ready=1; }
FIN

# 6. le modèle des textures, et les licences
archive="$(sed -nE 's/^archive=([^;]+);.*/\1/p' /projet/Spartan-PC/outils/textures.sh)"; empreinte="$(sed -nE 's/^archive=.*empreinte=([0-9a-f]{64}).*/\1/p' /projet/Spartan-PC/outils/textures.sh)"
[ -f /t/modele.zip ] || curl -fsSL --retry 5 -o /t/modele.zip "$archive"; echo "$empreinte  /t/modele.zip" | sha256sum -c --status
unzip -qoj /t/modele.zip 'models/realesrgan-x4plus-anime.*' -d "$a/modele"
doc="$d/usr/share/doc/spartan-forever"; cp /projet/LICENSE "$doc/LICENSE"; for f in LICENSE LICENSE-MIT.txt NOTICE.txt; do cp "/t/kit/$f" "$doc/ps2-native-recomp-$f"; done
cp /t/sdl-src/LICENSE.txt "$doc/SDL2.txt"; cp /t/shaderc/LICENSE "$doc/shaderc.txt"; cp /t/shaderc/third_party/glslang/LICENSE.txt "$doc/glslang.txt"; cp /t/shaderc/third_party/spirv-tools/LICENSE "$doc/SPIRV-Tools.txt"
for q in clang-20 libc++-20-dev libc6-dev linux-libc-dev libgcc-12-dev libx11-dev libedit2 libicu70 libxml2 libffi8 zlib1g libzstd1 liblzma5 libbsd0 libmd0 libtinfo6; do cp -L "/usr/share/doc/$q/copyright" "$doc/$q.txt"; done
if [ -f "$p/LICENSE.txt" ]; then cp "$p/LICENSE.txt" "$doc/Python.txt"; fi
echo "Le modèle des textures vient de Real-ESRGAN (BSD 3, https://github.com/xinntao/Real-ESRGAN). Les sources de tout le reste : https://github.com/totorock-91/Spartan-forever/tree/$1/appimage" > "$doc/LISEZMOI.txt"

echo "$1" > "$a/commit.txt"
# de quoi dépend le programme construit, hors du projet : si cela ne change pas, une nouvelle version n'est pas reconstruite chez le joueur
{ cat "$ici/Containerfile" "$ici/fabrique.sh" "$ici/outils.txt" "$a/kit/tools/update/installed.txt"; $L/bin/clang-20 --version | head -n 1; } | sha256sum | cut -d' ' -f1 > "$a/atelier.txt"
chmod -R u+rwX,go+rX,go-w "$d"

nom="Spartan-forever-$(cat /projet/Spartan-PC/VERSION)-linux-x86_64.AppImage"
[ -f /t/runtime-x86_64 ] || curl -fsSL --retry 5 -o /t/runtime-x86_64 https://github.com/AppImage/type2-runtime/releases/download/20251108/runtime-x86_64
echo "2fca8b443c92510f1483a883f60061ad09b46b978b2631c807cd873a47ec260d  /t/runtime-x86_64" | sha256sum -c --status
rm -f /t/image.sqfs; mksquashfs "$d" /t/image.sqfs -quiet -no-progress -comp zstd -Xcompression-level "${NIVEAU:-19}" -b 1M -all-root -no-xattrs
cat /t/runtime-x86_64 /t/image.sqfs > "/t/$nom"; chmod +x "/t/$nom"; rm -f /t/image.sqfs
du -sm "$d" "$a"/* | sort -rn | head -n 12; ls -la "/t/$nom"

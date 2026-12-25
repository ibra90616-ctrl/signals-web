#!/usr/bin/env bash
# Compila SDL3 estatico. Uso: compilar_sdl.sh linux|windows <carpeta_salida>
set -e
AQUI="$(cd "$(dirname "$0")/.." && pwd)"; OBJ="$1"; SAL="$2"
[ -f "$SAL/$OBJ/lib/libSDL3.a" ] && { echo "SDL3 $OBJ ya compilado"; exit 0; }
mkdir -p "$SAL/fuente"; [ -d "$SAL/fuente/SDL3" ] || tar xJf "$AQUI/terceros/SDL3-3.4.22.tar.xz" -C "$SAL/fuente"
EXTRA=(); [ "$OBJ" = windows ] && EXTRA+=("-DCMAKE_TOOLCHAIN_FILE=$AQUI/herramientas/mingw64.cmake")
[ "$OBJ" = linux ] && [ -n "$IGNIS_COMPAT" ] && EXTRA+=("-DCMAKE_TOOLCHAIN_FILE=$AQUI/herramientas/linux-compat.cmake")
cmake -S "$SAL/fuente/SDL3" -B "$SAL/obj-$OBJ" -G Ninja -DCMAKE_BUILD_TYPE=Release "${EXTRA[@]}" \
  -DSDL_SHARED=OFF -DSDL_STATIC=ON -DSDL_TEST_LIBRARY=OFF -DSDL_TESTS=OFF -DSDL_EXAMPLES=OFF -DSDL_INSTALL_DOCS=OFF \
  -DSDL_CAMERA=OFF -DSDL_GPU=OFF -DSDL_RENDER=OFF -DSDL_VULKAN=OFF -DSDL_DIALOG=OFF -DSDL_TRAY=OFF -DSDL_UNIX_CONSOLE_BUILD=OFF -DSDL_X11_XTEST=OFF \
  -DCMAKE_INSTALL_PREFIX="$SAL/$OBJ" > "$SAL/cfg-$OBJ.log" 2>&1 || { tail -30 "$SAL/cfg-$OBJ.log"; exit 1; }
cmake --build "$SAL/obj-$OBJ" -j "${TRABAJOS:-2}" > "$SAL/bld-$OBJ.log" 2>&1 || { tail -30 "$SAL/bld-$OBJ.log"; exit 1; }
cmake --install "$SAL/obj-$OBJ" > /dev/null
echo "SDL3 $OBJ listo"

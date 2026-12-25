#!/usr/bin/env bash
# Baja a una carpeta un compilador GCC 13 con glibc 2.28 (paquetes de conda-forge) para que el ejecutable de Linux
# corra tambien en distribuciones viejas. No instala nada en el sistema. Uso: compilador_linux.sh <carpeta>
set -e
SAL="$1"; [ -n "$SAL" ] || { echo "Uso: $0 <carpeta>"; exit 2; }; mkdir -p "$SAL"; SAL="$(cd "$SAL" && pwd)"
[ -x "$SAL/env/bin/x86_64-conda-linux-gnu-g++" ] && [ -f "$SAL/env/lib/pkgconfig/libdecor-0.pc" ] && { echo "$SAL/env"; exit 0; }
MM=micromamba-2.10.0-1.tar.bz2; SUMA=ac4e93e4e20c41525042e7c789efc6a3a615a954dfed52afebe83ddafe4199ad
[ -x "$SAL/bin/micromamba" ] || { curl -fsSL -o "$SAL/$MM" "https://conda.anaconda.org/conda-forge/linux-64/$MM"; echo "$SUMA  $SAL/$MM" | sha256sum -c - >&2; tar xjf "$SAL/$MM" -C "$SAL" bin/micromamba; rm -f "$SAL/$MM"; }
export MAMBA_ROOT_PREFIX="$SAL/raiz"
"$SAL/bin/micromamba" create -y -p "$SAL/env" --override-channels -c conda-forge "gxx_linux-64=13.3" "sysroot_linux-64=2.28" pkg-config \
  xorg-libx11 xorg-libxext xorg-libxrandr xorg-libxcursor xorg-libxi xorg-libxfixes xorg-libxscrnsaver xorg-xorgproto libxkbcommon wayland \
  pulseaudio-client pipewire alsa-lib dbus libudev libdrm libgbm libdecor libegl-devel libgl-devel libgles-devel >&2
rm -f "$SAL"/env/include/{iconv,libcharset,localcharset}.h   # que se use la iconv de glibc, no una biblioteca aparte
rm -rf "$SAL/raiz/pkgs"; echo "$SAL/env"

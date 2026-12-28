#!/usr/bin/env bash
# Arma lo que se le da a la gente (o a Steam) y lo prueba en una carpeta nueva.
# Uso: herramientas/empaquetar.sh [windows|linux|todo] [--compacto] [--tope MB] [--steam AppID] [--version X.Y.Z] [--sin-probar]
#   sin opciones   dist/DelPatioAMarte-windows.zip y dist/DelPatioAMarte-linux.tar.gz
#   --compacto     lo mismo con "-compacto" en el nombre y por debajo del tope (95 MB) para mandarlo por chat: ver compactar.py
#   --steam AppID  dist/steam/{windows,linux}: carpetas listas para steamcmd (tienda/steam). Pide la biblioteca de Steam en
#                  STEAM_SDK (la carpeta del SDK de Steamworks; si no esta puesta se busca en juego/steam/redistributable_bin)
# Variables: TRABAJOS (nucleos, 2) | SDL_RAIZ (SDL3 ya compilado) | IGNIS_COMPAT (compilador de Linux viejo) | SALIDA (carpeta dist)
#            NIVELES ("1 2 3"; con "2 3" no pierde tiempo en el que ya se sabe que no entra) | DATOS (carpeta de datos, para probar) | WINEPREFIX (carpeta de Wine de la prueba)
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; cd "$R"; B="${CONSTRUCCION:-$R/build}"; D="${SALIDA:-$R/dist}"; DATOS="${DATOS:-$R/datos}"; J="${TRABAJOS:-2}"
TODOS=("$@"); OBJ=todo; COMPACTO=0; TOPE=95; APP=0; PROBAR=1; VER="$(sed -n 's/^set(IG_VERSION "\([0-9.]*\)".*/\1/p' herramientas/plataforma.cmake)"; NOM="Del Patio a Marte"
while [ $# -gt 0 ]; do case "$1" in windows|linux|todo) OBJ="$1";; --compacto) COMPACTO=1;; --tope) TOPE="$2"; shift;; --steam) APP="$2"; shift;; --version) VER="$2"; shift;; --sin-probar) PROBAR=0;; *) sed -n '2,10p' "$0"; exit 2;; esac; shift; done
[[ "$APP" =~ ^[0-9]+$ ]] || { echo "El AppID tiene que ser un numero"; exit 2; }
[[ "$VER" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "La version va con tres numeros: 1.0.0"; exit 2; }
[ "$PROBAR" = 1 ] && [ -z "${DISPLAY:-}" ] && command -v xvfb-run > /dev/null && exec xvfb-run -a -s "-screen 0 1280x720x24" "$0" "${TODOS[@]}"   # sin pantalla: todo se prueba en una virtual
di() { printf '\n== %s\n' "$*"; }
mkdir -p "$B" "$D"

avisar() {   # lo que falta y NO impide armar el paquete: se dice al empezar y al terminar
  python3 - "$DATOS" "$R" <<'FIN' || true
import glob, json, os, sys
d, r = sys.argv[1:]; A = []; leer = lambda p: open(p, encoding='utf8', errors='replace').read() if os.path.isfile(p) else ''
if not glob.glob(os.path.join(d, 'naves', '**', '*.json'), recursive=True): A.append('datos/naves no tiene ninguna nave: el juego sale sin cohetes de serie ni estacion para visitar')
try:
    q = json.loads(leer(os.path.join(d, 'piezas.json'))); q = q.get('piezas', q) if isinstance(q, dict) else q
    if not any(str(x.get('id', '')).startswith('est_') for x in q): A.append('piezas.json no tiene piezas de la estacion internacional (est_*)')
except Exception as e: A.append(f'no pude leer datos/piezas.json ({e})')
for f, g in (('creditos.txt', 'pantalla-es.txt'), ('creditos_en.txt', 'pantalla-en.txt')):
    if not leer(os.path.join(d, f)).strip(): A.append(f'falta datos/{f}: la pantalla de creditos queda sin las atribuciones obligatorias (el texto esta listo en creditos/{g})')
if 'herramientas/plataforma.cmake' not in leer(os.path.join(r, 'CMakeLists.txt')): A.append('CMakeLists.txt no incluye herramientas/plataforma.cmake: el .exe sale sin icono, sin version y sin manifiesto')
if 'Steam::get().init' not in leer(os.path.join(r, 'src/game/app.cpp')): A.append('app.cpp no llama a Steam::init: el juego sale sin logros')
print('\n'.join('AVISO: ' + a for a in A))
FIN
}
AVISOS="$(avisar)"; [ -z "$AVISOS" ] || printf '%s\n' "$AVISOS"

compilar() {   # $1 = windows | linux  ->  deja el ejecutable sin simbolos en $B/paquete/$1 y los simbolos en dist/simbolos
  local o="$1" c="$B/final-$1" sdl="${SDL_RAIZ:-$B/sdl}" cruz=(); di "Compilando $o, version $VER"
  if [ "$o" = windows ]; then command -v x86_64-w64-mingw32-g++-posix > /dev/null || { echo "Falta MinGW: sudo apt install g++-mingw-w64-x86-64-posix"; exit 1; }; cruz=("-DCMAKE_TOOLCHAIN_FILE=$R/herramientas/mingw64.cmake"); S=x86_64-w64-mingw32
  else export IGNIS_COMPAT="${IGNIS_COMPAT:-$(herramientas/compilador_linux.sh "$B/compilador-linux" 2> "$B/compilador-linux.log")}"; sdl="${SDL_RAIZ_LINUX:-$B/sdl-compat}"; cruz=("-DCMAKE_TOOLCHAIN_FILE=$R/herramientas/linux-compat.cmake"); S="$IGNIS_COMPAT/bin/x86_64-conda-linux-gnu"; fi
  TRABAJOS=$J herramientas/compilar_sdl.sh "$o" "$sdl"
  cmake -S . -B "$c" -G Ninja -DCMAKE_BUILD_TYPE=Release "${cruz[@]}" -DSDL_RAIZ="$sdl" -DIG_FINAL=ON -DIG_STEAM_APPID="$APP" -DIG_VERSION="$VER" -DCMAKE_CXX_FLAGS=-g1 > "$c.log" 2>&1 || { tail -20 "$c.log"; exit 1; }
  cmake --build "$c" -j "$J" --target delpatioamarte >> "$c.log" 2>&1 || { grep -E "error|undefined" "$c.log" | head -20; exit 1; }
  local e=delpatioamarte; [ "$o" = windows ] && e=$e.exe; mkdir -p "$B/paquete/$o" "$D/simbolos"
  $S-objcopy --only-keep-debug "$c/$e" "$D/simbolos/delpatioamarte-$VER-$o.debug"; $S-strip -o "$B/paquete/$o/$e" "$c/$e"   # los simbolos no se reparten: sirven para leer los informes de fallo
  if [ "$o" = linux ]; then echo "glibc que pide: $($S-objdump -T "$B/paquete/$o/$e" | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1)"; else echo "DLL que pide: $($S-objdump -p "$B/paquete/$o/$e" | sed -n 's/.*DLL Name: //p' | sort | tr '\n' ' ')"; fi
}

copiar_datos() {   # $1 = origen, $2 = destino. Solo lo que el juego lee: nada de fuentes ni archivos de trabajo
  python3 - "$1" "$2" <<'FIN'
import os, shutil, sys
src, dst = sys.argv[1:]; FUERA = ('.py', '.md', '.blend', '.blend1', '.psd', '.xcf', '.tmp', '.log', '.csv~', '.bak', '.orig'); n = 0
for raiz, ds, fs in os.walk(src, followlinks=True):
    ds[:] = [d for d in ds if not d.startswith(('.', '__'))]
    for f in fs:
        if f.startswith('.') or f.lower().endswith(FUERA) or '.tmp' in f: continue
        d = os.path.join(dst, os.path.relpath(raiz, src)); os.makedirs(d, exist_ok=True); shutil.copyfile(os.path.join(raiz, f), os.path.join(d, f)); n += 1
print(f'{n} archivos de datos')
FIN
}

armar() {   # $1 = sistema, $2 = carpeta de datos, $3 = carpeta final, $4 = nivel de compacto (0 = completo)
  local o="$1" p="$3" v="" w="" fin=; rm -rf "$p"; mkdir -p "$p"
  [ "$4" != 0 ] && { v=" (compacta: imágenes y relieve con menos detalle)"; w=" (compact: images and terrain with less detail)"; }
  cp "$B/paquete/$o/"delpatioamarte* "$p/"; copiar_datos "$2" "$p/datos"; mkdir -p "$p/creditos"; cp creditos/*.txt "$p/creditos/"; rm -f "$p/creditos/pantalla-"*
  if [ "$o" = windows ]; then fin=$'\r'; else cp recursos/linux/delpatioamarte.png recursos/linux/instalar-acceso.sh "$p/"; chmod 755 "$p/delpatioamarte" "$p/instalar-acceso.sh"; fi
  sed -e "s/{VERSION}/$VER/; s/{VARIANTE}/$v/; s/\$/$fin/" recursos/leeme/LEEME.txt > "$p/LEEME.txt"; sed -e "s/{VERSION}/$VER/; s/{VARIANT}/$w/; s/\$/$fin/" recursos/leeme/README.txt > "$p/README.txt"
}

comprimir() {   # $1 = sistema, $2 = carpeta que contiene "$NOM", $3 = archivo de salida
  rm -f "$3"; if [ "$1" = windows ]; then python3 - "$2" "$3" <<'FIN'
import os, sys, zipfile
src, out = sys.argv[1:]
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for raiz, ds, fs in os.walk(src):
        ds.sort()
        for f in sorted(fs): p = os.path.join(raiz, f); z.write(p, os.path.relpath(p, src))
FIN
  else tar --sort=name --owner=0 --group=0 --numeric-owner -C "$2" -cf - "$NOM" | gzip -9 > "$3"; fi
}

probar() {   # $1 = sistema, $2 = archivo: descomprime en una carpeta nueva con acentos y espacios, abre el juego y mira que dibuje
  local t; t="$(mktemp -d "$B/prueba-XXXXXX")"; local c="$t/Juegos de José"; mkdir -p "$c" "$t/usuario"; di "Probando $(basename "$2") en una carpeta nueva"
  if [ "$1" = windows ]; then python3 -c 'import sys, zipfile; z = zipfile.ZipFile(sys.argv[1]); assert z.testzip() is None; z.extractall(sys.argv[2])' "$2" "$c"; else gzip -t "$2"; tar xzf "$2" -C "$c"; fi
  local p="$c/$NOM" ok=0; [ -n "${DISPLAY:-}" ] || { echo "NO SE PROBO EL ARRANQUE: no hay pantalla ni xvfb-run (el archivo esta sano)"; rm -rf "$t"; return 0; }
  if [ "$1" = windows ]; then command -v wine > /dev/null || { echo "NO SE PROBO EL ARRANQUE: falta Wine (el .zip esta sano)"; rm -rf "$t"; return 0; }
    local pre="${WINEPREFIX:-$B/wine-prueba}"; w() { env -i HOME="$t/usuario" PATH=/usr/bin:/bin DISPLAY="$DISPLAY" XAUTHORITY="${XAUTHORITY:-}" WINEPREFIX="$pre" WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" LANG=C.UTF-8 IGNIS_SIN_VENTANAS=1 "$@"; }   # entorno limpio: con variables ajenas Wine se cae
    [ -d "$pre" ] || w wineboot -i > /dev/null 2>&1; printf 'cuadros 4\nfoto %s\nsalir\n' "$(w winepath -w "$t/foto.jpg" 2> /dev/null | tr -d '\r')" > "$t/g.txt"
    w timeout 400 wine "$p/delpatioamarte.exe" --guion "$(w winepath -w "$t/g.txt" 2> /dev/null | tr -d '\r')" --ventana 960x540 --mudo --calidad 0 > "$t/salida.txt" 2>&1 || ok=$?
  else printf 'cuadros 4\nfoto %s\nsalir\n' "$t/foto.jpg" > "$t/g.txt"; (cd / && env -i HOME="$t/usuario" PATH=/usr/bin:/bin DISPLAY="$DISPLAY" XAUTHORITY="${XAUTHORITY:-}" LANG=C.UTF-8 IGNIS_SIN_VENTANAS=1 timeout 400 "$p/delpatioamarte" --guion "$t/g.txt" --ventana 960x540 --mudo --calidad 0) > "$t/salida.txt" 2>&1 || ok=$?; fi
  grep -E "\[E\]|\[e\]|falta |danad" "$t/salida.txt" | head -5 || true
  if [ -s "$t/foto.jpg" ]; then cp "$t/foto.jpg" "$D/prueba-$(basename "${2%%.*}").jpg"; fi
  python3 - "$t/foto.jpg" "$ok" <<'FIN' || { tail -15 "$t/salida.txt"; echo "LA PRUEBA FALLO: $t"; return 1; }
import os, sys
f, c = sys.argv[1:]; assert c == '0', f'el juego salio con codigo {c}'; assert os.path.exists(f), 'el juego no saco la foto'
try:
    from PIL import Image, ImageStat; s = ImageStat.Stat(Image.open(f).convert('L')).stddev[0]; assert s > 6, f'la foto salio lisa ({s:.1f})'; print(f'Arranco y dibujo bien (contraste {s:.0f})')
except ImportError: print('Arranco y saco la foto (sin Pillow no se pudo mirar)')
FIN
  rm -rf "$t"
}

compactar() {   # $1 = nivel -> carpeta de datos livianos; se reutiliza si datos/ no cambio
  local c="$B/datos-compactos-$1" h; h="$(cd "$DATOS" && find -L . -type f -printf '%P %s %T@\n' | sort | cat - "$R/herramientas/compactar.py" | sha256sum | cut -c1-32)"; [ "$(cat "$c.sello" 2> /dev/null)" = "$h" ] && return 0
  python3 -c 'import deflate' 2> /dev/null || { [ -d "$B/py/deflate" ] || python3 -m pip install -q --no-deps --target "$B/py" deflate > /dev/null 2>&1 || true; export PYTHONPATH="$B/py${PYTHONPATH:+:$PYTHONPATH}"; }   # comprime mejor; si no se puede instalar, sigue sin eso
  rm -rf "$c" "$c.sello"; HILOS=$J python3 herramientas/compactar.py "$DATOS" "$c" --nivel "$1"; echo "$h" > "$c.sello"
}

[ "$OBJ" = todo ] && L=(windows linux) || L=("$OBJ")
for o in "${L[@]}"; do
  compilar "$o"; ext=zip; [ "$o" = linux ] && ext=tar.gz
  if [ "$APP" != 0 ]; then
    di "Carpeta para Steam ($o, AppID $APP)"; SDK="${STEAM_SDK:-$R/steam}"; [ -d "$SDK/redistributable_bin" ] && SDK="$SDK/redistributable_bin"; lib="$SDK/win64/steam_api64.dll"; [ "$o" = linux ] && lib="$SDK/linux64/libsteam_api.so"; [ -f "$lib" ] || { echo "Falta $lib: copia ahi la carpeta redistributable_bin del SDK de Steamworks"; exit 1; }
    armar "$o" "$DATOS" "$D/steam/$o" 0; cp "$lib" "$D/steam/$o/"; rm -f "$D/steam/$o/LEEME.txt" "$D/steam/$o/README.txt" "$D/steam/$o/instalar-acceso.sh"; du -sh "$D/steam/$o"; echo "No se abre para probar: con AppID puesto, el juego le pide a Steam que lo abra. Se prueba subiendolo (tienda/PUBLICAR-EN-STEAM.md)."; continue
  fi
  if [ "$COMPACTO" = 1 ]; then
    S="$D/DelPatioAMarte-$o-compacto.$ext"
    for n in ${NIVELES:-1 2 3}; do di "Datos livianos, nivel $n"; compactar $n; armar "$o" "$B/datos-compactos-$n" "$B/paquete/$o-compacto/$NOM" $n; comprimir "$o" "$B/paquete/$o-compacto" "$S"; m=$(( $(stat -c %s "$S") / 10000 )); printf 'pesa %d,%02d MB (tope %s)\n' $((m / 100)) $((m % 100)) "$TOPE"; [ "$m" -lt $((TOPE * 100)) ] && break; [ $n = 3 ] && { echo "NI ASI ENTRA en $TOPE MB"; exit 1; }; done
  else S="$D/DelPatioAMarte-$o.$ext"; di "Juntando y comprimiendo $o"; armar "$o" "$DATOS" "$B/paquete/$o-completo/$NOM" 0; comprimir "$o" "$B/paquete/$o-completo" "$S"; fi
  [ "$PROBAR" = 1 ] && probar "$o" "$S"; rm -rf "$B/paquete/$o-completo" "$B/paquete/$o-compacto"
done
[ "$APP" != 0 ] || { di "Listo"; cd "$D"; ls DelPatioAMarte-* | while read -r f; do printf '%s  %s bytes  %s\n' "$(sha256sum "$f" | cut -c1-64)" "$(stat -c %s "$f")" "$f"; done | tee sumas.txt; }
[ -z "$AVISOS" ] || printf '\nEl paquete se armo igual, pero:\n%s\n' "$AVISOS"

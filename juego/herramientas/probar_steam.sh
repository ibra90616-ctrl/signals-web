#!/usr/bin/env bash
# Prueba la integracion con Steam contra una biblioteca de mentira (tests/steam), sin Steam ni conexion.
# Uso: probar_steam.sh <carpeta de compilacion> [lanzador...]     (lanzador: por ejemplo wine64, para el .exe)
set -e
AQUI="$(cd "$(dirname "$0")/.." && pwd)"; B="$(cd "$1" && pwd)"; shift; T="$B/prueba-steam"; rm -rf "$T"; mkdir -p "$T"/{con,sin,rota,vieja,dev}
if [ -f "$B/prueba_steam.exe" ]; then X=.exe; L=steam_api64.dll; F="$B/steam_falsa.dll"; V="$B/steam_falsa_vieja.dll"; else X=; L=libsteam_api.so; F="$B/libsteam_falsa.so"; V="$B/libsteam_falsa_vieja.so"; fi
for d in con sin rota vieja dev; do mkdir -p "$T/$d/datos"; cp "$AQUI/datos/logros.json" "$AQUI/datos/piezas.json" "$T/$d/datos/"; done
cp "$F" "$T/con/$L"; cp "$F" "$T/dev/$L"; cp "$V" "$T/vieja/$L"; echo "esto no es una biblioteca" > "$T/rota/$L"; echo 480000 > "$T/dev/steam_appid.txt"; mal=0; cd "$T"
caso() { local exe="$1" c="$2" d="$3"; "${LANZA[@]}" "$B/$exe$X" "$c" "$d/" "usuario ñandú/$exe-$c-$d/" 2>/dev/null | tr -d '\r' || true; [ "${PIPESTATUS[0]}" = 0 ] || { mal=1; echo "  ^^^ $exe $c MAL"; }; }
LANZA=("$@")
for c in "sin sin" "rota rota" "cerrado con" "relanzar con" "desarrollo dev" "vieja vieja" "completo con" "cierre con"; do set -- $c; caso prueba_steam "$1" "$2"; done
echo "version final:"; caso prueba_steam_final desarrollo dev; caso prueba_steam_final sin sin
[ $mal = 0 ] && echo "Steam: todo bien" || { echo "Steam: hay fallos"; exit 1; }

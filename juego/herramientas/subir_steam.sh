#!/usr/bin/env bash
# Sube a Steam lo que armo empaquetar.sh --steam. Uso: subir_steam.sh <AppID> [--depots WIN LIN] [--rama nombre] [--de-verdad] [--solo-armar]
# Sin --de-verdad hace un ensayo: revisa todo y no sube nada. Pide STEAMCMD (ruta de steamcmd) y USUARIO_STEAM (cuenta de subida).
# La clave la pide steamcmd en pantalla: no va en ningun archivo ni en este comando.
set -euo pipefail
R="$(cd "$(dirname "$0")/.." && pwd)"; APP="${1:-}"; [[ "$APP" =~ ^[0-9]+$ ]] || { sed -n '2,4p' "$0"; exit 2; }; shift; W=$((APP + 1)); L=$((APP + 2)); RAMA=""; ENSAYO=1; SOLO=0
while [ $# -gt 0 ]; do case "$1" in --depots) W="$2"; L="$3"; shift 2;; --rama) RAMA="$2"; shift;; --de-verdad) ENSAYO=0;; --solo-armar) SOLO=1;; *) echo "No entiendo $1"; exit 2;; esac; shift; done
[ "$RAMA" != default ] || { echo "La rama publica (default) se cambia a mano en la web de Steamworks, no desde aca"; exit 2; }
for s in windows linux; do [ -d "$R/dist/steam/$s/datos" ] || { echo "Falta dist/steam/$s: corre herramientas/empaquetar.sh todo --steam $APP"; exit 1; }; done
V="$(sed -n 's/^set(IG_VERSION "\([0-9.]*\)".*/\1/p' "$R/herramientas/plataforma.cmake")"; S="$R/build/steam-guiones"; mkdir -p "$S" "$R/build/steam-subida"
for f in app_build depot_windows depot_linux; do sed -e "/^\/\//d; s/9999990/$APP/; s/9999991/$W/; s/9999992/$L/; s/ *\/\/ EJEMPLO\$//; s/EJEMPLO: //; s/\"Preview\" \"1\"/\"Preview\" \"$ENSAYO\"/; s/\"SetLive\" \"\"/\"SetLive\" \"$RAMA\"/; s/Marte 1\.0\.0/Marte $V/" "$R/tienda/steam/$f.vdf" > "$S/$f.vdf"; done
if grep -qE '"999999[012]"|EJEMPLO' "$S"/*.vdf; then echo "Quedo un numero de ejemplo en $S"; exit 1; fi; echo "Guiones listos en $S"; [ $SOLO = 1 ] && exit 0
[ $ENSAYO = 1 ] && echo "ENSAYO: no se sube nada" || echo "SE SUBE DE VERDAD el AppID $APP"
exec "${STEAMCMD:-steamcmd}" +login "${USUARIO_STEAM:?Pone USUARIO_STEAM=cuenta}" +run_app_build "$S/app_build.vdf" +quit

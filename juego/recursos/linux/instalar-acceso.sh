#!/bin/sh
# Agrega el juego al menu de programas (solo para este usuario). Con --quitar lo saca.
A="$(cd "$(dirname "$0")" && pwd)"; D="${XDG_DATA_HOME:-$HOME/.local/share}/applications"; F="$D/delpatioamarte.desktop"
if [ "$1" = "--quitar" ]; then rm -f "$F"; echo "Acceso quitado / Shortcut removed"; exit 0; fi
mkdir -p "$D" && cat > "$F" <<FIN
[Desktop Entry]
Type=Application
Name=Backyard to Mars
Name[es]=Del Patio a Marte
Comment=Build and fly realistic rockets
Comment[es]=Armá y volá cohetes realistas
Exec="$A/delpatioamarte"
Path=$A
Icon=$A/delpatioamarte.png
Terminal=false
Categories=Game;Simulation;
PrefersNonDefaultGPU=true
FIN
echo "Listo: buscá «Del Patio a Marte» en el menú / Done: look for it in your menu"

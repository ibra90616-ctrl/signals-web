# Del Patio a Marte

Juego de cohetes para Windows y Linux, con motor propio (**Ignis**, C++20 y OpenGL 4.5). Empieza con una botella de agua en el patio y
termina con naves reutilizables, estaciones y bases en otros mundos. Desde la 1.5 también se recorre la Tierra entera
en auto y en avión. El diseño completo está en [`DISENO.md`](DISENO.md).

## Compilar y abrir (Linux)

```
sudo apt install cmake ninja-build g++ libgl-dev libx11-dev libxext-dev libxcursor-dev libxi-dev libxrandr-dev libwayland-dev libxkbcommon-dev
herramientas/compilar_sdl.sh linux build/sdl  # una sola vez: compila la copia de SDL3 que viene en terceros/
cmake -S . -B build/linux -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=build/sdl/linux
cmake --build build/linux --target delpatioamarte
./build/linux/delpatioamarte
```

## Armar los paquetes

```
herramientas/empaquetar.sh todo               # Windows y Linux, completos  -> dist/
herramientas/empaquetar.sh windows --compacto # zip liviano para mandar
```

Para subirlo a Steam: [`tienda/PUBLICAR-EN-STEAM.md`](tienda/PUBLICAR-EN-STEAM.md).

## Pruebas

```
cmake --build build/linux --target pruebas && ./build/linux/pruebas            # física, órbitas, piloto automático, guardado
cmake --build build/linux --target prueba_historia && ./build/linux/prueba_historia   # recorre los 50 trabajos de la historia
python3 herramientas/revisar_modelos.py                                          # modelos de Blender
```

El juego también se maneja solo con un guion de texto: `delpatioamarte --guion archivo.txt` (las órdenes están en `App::script`, `src/game/app.cpp`).

## Carpetas

`src/` código · `datos/` lo que viaja con el juego · `blender/` scripts que generan cada modelo · `herramientas/` planetas, texturas, piezas,
sitios y empaquetado · `tests/` pruebas · `tienda/` material para la página de Steam · `creditos/` licencias de datos y letras.

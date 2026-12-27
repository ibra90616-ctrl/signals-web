#!/usr/bin/env python3
"""Las fotos de producto en 3D (una funcion por escena, en los modulos esc_*.py).
Uso: productos.py escena [escena ...]   (sin nombres: las que falten)     BOCETO=1 para mirar rapido, HILOS=2 por defecto, REHACER=1 redibuja las etiquetas.
Las definitivas se hicieron con ESCALA=.65 MUESTRAS=.36 (de 10 segundos a 2 minutos y medio cada una). Orden de todo: nubes.py, productos.py, letras.py, anuncios.py.
Cada escena queda en TMP/renders/<nombre>.png; disenos.py las compone con el fondo y las letras."""
import glob, importlib, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from estudio import *
from tomas import ESCENAS
for _f in sorted(glob.glob(os.path.dirname(os.path.abspath(__file__)) + '/esc_*.py')): importlib.import_module(os.path.basename(_f)[:-3])

if __name__ == '__main__':
    q = sys.argv[1:] or [n for n in ESCENAS if not os.path.exists(f'{REND}/{n}.png')]
    for n in q: ESCENAS[n](); foto(n)

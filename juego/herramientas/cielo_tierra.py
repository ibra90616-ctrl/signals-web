"""Prepara los dos mapas de la Tierra que usa el cielo del juego: nubes reales y luces de ciudades.

Fuentes (dominio publico, NASA): "Blue Marble: Clouds" (NASA/GSFC, R. Stockli) y "Earth at Night" (NASA Earth Observatory / NOAA NCEI),
en proyeccion cilindrica equidistante, con el meridiano de Greenwich en el centro.

    python3 herramientas/cielo_tierra.py nubes_4096x2048.jpg luces_2048x1024.jpg
"""
import os, sys
import numpy as np
from PIL import Image

SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'datos', 'planetas')

def nubes(ruta):
    a = np.asarray(Image.open(ruta).convert('L').resize((4096, 2048), Image.LANCZOS)).astype(np.float32); h = a.shape[0]
    lat = 90 - (np.arange(h) + .5) / h * 180
    a = np.clip((a - 16) / (228 - 16), 0, 1)                         # el fondo guarda apenas la silueta de los continentes: se corta
    s = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    k = s(lat, -84, -64) * (1 - s(lat, 78, 87))                      # en los polos el satelite confunde hielo con nubes
    a = a * (.12 + .88 * k)[:, None]
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(os.path.join(SAL, 'tierra_nubes.jpg'), quality=82, optimize=True)

def luces(ruta):
    a = np.asarray(Image.open(ruta).convert('L').resize((2048, 1024), Image.LANCZOS)).astype(np.float32)
    a = np.clip((a - 5) / 235, 0, 1)
    Image.fromarray((np.sqrt(a) * 255 + .5).astype(np.uint8)).save(os.path.join(SAL, 'tierra_luces.jpg'), quality=84, optimize=True)   # raiz: guarda mejor los pueblos chicos

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    nubes(sys.argv[1]); luces(sys.argv[2])
    for n in ('tierra_nubes.jpg', 'tierra_luces.jpg'): print(n, os.path.getsize(os.path.join(SAL, n)) // 1024, 'KB')

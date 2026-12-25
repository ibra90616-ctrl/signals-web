#!/usr/bin/env python3
"""Zona de aterrizaje -> datos/sitios/zona.json: dos losas de 86 m separadas 300 m, camino, luces y un puesto. Metros; x = este, y = norte."""
import json, os
from sitios_lugares import *
class Lista:
    def __init__(s): s.P = []
    def p(s, n, x, y, z=0.0, g=0.0, papel=None): s.P.append([n, round(x, 3), round(y, 3), round(z, 3), round(g % 360, 2)] + ([papel] if papel else []))
def zona():
    L = Lista(); p = L.p; D = 150
    for y in (-D, D):
        p("pista_tierra", 0, y); [p("torre_luces", x, y + dy, 0, hacia(x, y + dy, 0, y)) for x, dy in ((-66, -58), (-66, 58))]
        camino(L, -58, y, -106, y, 3, -.012); p("camion_cisterna", -74, y - 9, .0, 95)
    camino(L, -118, -D - 12, -118, D + 12, 14, -.012); [p("farola", -126, y, 0, 90) for y in range(-150, 151, 50)]
    [p("losa_24", x, y, 0, 0) for x in (-142, -166) for y in (-12, 12)]; p("caseta", -150, 6, .05, 90); p("generador", -160, -12, .05, 0); p("tanque_horizontal", -166, 14, .05, 90); p("camioneta", -140, -8, .05, 12); p("camioneta", -140, -2, .05, 5); p("montacargas", -146, -16, .05, 70)
    [p("barrera", -110, s * D + dy, 0, 90) for s in (-1, 1) for dy in (-7, 7)]; [p("cono", -104, s * D - 4 + 2 * i, 0, i * 31) for s in (-1, 1) for i in range(5)]
    return {"id": "zona", "nombre": ["Zona de aterrizaje", "Landing zone"], "plano": [260, 460], "apoyo": [0, -D, .1], "foso": [0, 0, -50, 0], "gente": [[-134, 4, 270], [-134.5, 6.5, 272], [-133.8, 9, 268]], "losas": [[0, -D], [0, D]], "piezas": L.P}
if __name__ == "__main__":
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "sitios", "zona.json"); s = zona(); json.dump(s, open(f, "w", encoding="utf8"), ensure_ascii=False, separators=(",", ":")); print(len(s["piezas"]), "piezas")

#!/usr/bin/env python3
"""Arma los lugares del juego (datos/sitios/*.json) a partir de las mallas de los paquetes 'plataformas' y 'centro'.

Formato: {"id", "nombre": [es, en], "plano": [radio plano, radio de transicion], "apoyo": [x, y, z] donde se para el cohete,
          "piezas": [[malla, x, y, z, giro en grados, papel], ...]}   metros, ejes del lugar (X este, Y norte si giro = 0, Z arriba).
'papel' (opcional) le dice al juego que hacer con la pieza: brazo, grua, mesa, valla.
"""
import json, math, os
DEST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "sitios")

def hacia(x, y, tx=0.0, ty=0.0): return math.degrees(math.atan2(ty - y, tx - x)) + 90.0   # gira el frente (-Y) hacia un punto

def complejo(tramos=5):
    """Complejo de lanzamiento mediano: cohetes de 1 a 5 m de diametro y hasta unos 70 m de alto."""
    H, P = 7.0, []; p = lambda n, x, y, z=0.0, g=0.0, papel=None: P.append([n, round(x, 3), round(y, 3), round(z, 3), round(g % 360, 2)] + ([papel] if papel else []))
    p("explanada", 0, 0); p("plataforma_media", 0, 0); p("mesa_media", 0, 0, H, 0, "mesa")
    ty = 18.5; p("torre_base", 0, ty, H)
    for i in range(tramos): p("torre_tramo", 0, ty, H + 10 * (i + 1))
    zt = H + 10 * (tramos + 1); p("torre_cima", 0, ty, zt); p("torre_grua", -.6, ty - 1.6, zt + 8.6, 118, "grua")
    for z in (37, 47, 57): p("torre_brazo_umbilical", 2.0, ty - 4.9, z, math.degrees(math.atan2(-(ty - 4.9), -2.0)), "brazo")
    p("torre_brazo_tripulacion", -4.4, ty - 5.0, 52, 196, "brazo_tripulacion")
    for x, y in ((-60, -70), (60, -70), (-60, 70), (60, 70)): p("pararrayos", x, y, 0, 0)
    for x, y in ((-46, -36), (52, -50), (-40, 48), (44, 50)): p("torre_luces", x, y, 0, hacia(x, y))
    for x, y in ((-10.2, -8.0), (10.2, -8.0), (-10.2, 7.6), (10.2, 7.6)): p("diluvio", x, y, H, hacia(x, y))
    # granja de tanques al oeste, agua al este
    p("tanque_horizontal", -82, 7, .05, 0); p("tanque_horizontal", -70, 28, .05, 90); p("tanque_horizontal", -62, 28, .05, 90); p("esfera_propelente", -84, 44, .05, 40); p("torre_agua", 82, 46, 0, 0); p("generador", -64, 3.0, .05, 0); p("generador", -64, 11, .05, 0)
    # vehiculos y cosas sueltas
    p("camion_cisterna", -88, 17.6, .06, 92); p("camioneta", 47.5, -33.8, .06, 4); p("camioneta", 59.4, -33.6, .06, 178); p("camioneta", -17.5, -21.2, .06, 60); p("montacargas", 62, -9.5, .06, 215); p("camion_cisterna", 96, -99.0, .06, 88)
    for x, y in ((66, -24), (68.4, -24), (70.8, -24), (78, 1.2), (78, 15.8)): p("barrera", x, y, .05, 90 if x > 75 else 0)
    for x, y in ((-20, -24.5), (-16.4, -25.2), (77, 3.4), (77, 13.6), (70, -12.6)): p("cono", x, y, .05, x * 7)
    for x in range(-90, 91, 30): p("farola", x, -93.4, 0, 180); p("farola", x, 93.4, 0, 0)
    for y in range(-60, 61, 30): p("farola", -103.4, y, 0, 90); p("farola", 103.4, y, 0, 270) if abs(y - 8) > 12 else None
    # cerco de 252 x 228 m, con los portones de los caminos
    A, B = 126.0, 114.0; n, m = round(2 * A / 3), round(2 * B / 3)
    for i in range(n):
        x = -A + 1.5 + 3 * i
        for s in (-1, 1): p("valla", x, s * B, 0, 0 if s < 0 else 180, "valla")
    for i in range(m):
        y = -B + 1.5 + 3 * i
        for s in (-1, 1):
            if s > 0 and -1.5 < y < 18.5: continue
            p("valla", s * A, y, 0, 270 if s < 0 else 90, "valla")
    gente = [[x, y, round(math.degrees(math.atan2(x, -y)), 1)] for x, y in ((45, -72), (43.2, -74.2), (47.6, -73.3), (40.4, -71.4), (50.3, -71.8), (38.2, -73.6))]   # en el piso, al pie de la plataforma, mirando al cohete
    return {"id": "complejo", "nombre": ["Complejo de lanzamiento 1", "Launch Complex 1"], "plano": [190, 420], "apoyo": [0, 0, H + 5.0], "foso": [0, -18, 0, -90], "gente": gente, "piezas": P}

if __name__ == "__main__":
    os.makedirs(DEST, exist_ok=True)
    for s in (complejo(),):
        with open(os.path.join(DEST, s["id"] + ".json"), "w", encoding="utf-8") as f:
            f.write("{\n" + ",\n".join(f'  "{k}": ' + json.dumps(v, ensure_ascii=False) for k, v in s.items() if k != "piezas") + ',\n  "piezas": [\n    ' + ",\n    ".join(json.dumps(x, ensure_ascii=False) for x in s["piezas"]) + "\n  ]\n}\n")
        print(s["id"], len(s["piezas"]), "piezas")

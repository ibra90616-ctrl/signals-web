#!/usr/bin/env python3
"""Arma los demas lugares del juego (datos/sitios/*.json); el complejo de lanzamiento esta en sitios.py. Mismo formato, mas estas claves:

"gente":     [[x, y, rumbo], ...] donde se puede parar alguien a mirar; rumbo en grados, listo para girar una persona (frente +Y) hacia el cohete.
"suelo":     [[tipo, x, y, r1, r2], ...] manchas de suelo para GroundMark: tipo pasto | tierra | grava | regolito; pleno hasta r1, se pierde en r2.
"sin_pasto": [[x0, y0, x1, y1], ...] rectangulos donde el esparcido no tiene que poner pasto ni piedras (casas, calles, zona de lanzamiento).

Uso: sitios_lugares.py [id ...]
"""
import json, math, os, random, sys
from sitios import DEST, hacia

def escribir(s):
    with open(os.path.join(DEST, s["id"] + ".json"), "w", encoding="utf-8") as f:
        f.write("{\n" + ",\n".join(f'  "{k}": ' + json.dumps(v, ensure_ascii=False) for k, v in s.items() if k != "piezas") + ',\n  "piezas": [\n    ' + ",\n    ".join(json.dumps(x, ensure_ascii=False) for x in s["piezas"]) + "\n  ]\n}\n")
    print(s["id"], len(s["piezas"]), "piezas")

def mundo(o, g, x, y):
    """Punto local (x, y) de una pieza puesta en o con giro g."""
    c, s = math.cos(math.radians(g)), math.sin(math.radians(g)); return o[0] + x * c - y * s, o[1] + x * s + y * c

class Lugar:
    """Lista de piezas con un mapa de lo ocupado, para sembrar arboles y cosas sin que se pisen."""
    def __init__(self, semilla=1): self.P, self.cajas, self.ruedos, self.R = [], [], [], random.Random(semilla)
    def p(self, n, x, y, z=0.0, g=0.0, papel=None): self.P.append([n, round(x, 3), round(y, 3), round(z, 3), round(g % 360, 2)] + ([papel] if papel else []))
    def tapa(self, x0, y0, x1, y1): self.cajas.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    def tapa_local(self, o, g, x0, y0, x1, y1): a, b = mundo(o, g, x0, y0), mundo(o, g, x1, y1); self.tapa(*a, *b)
    def libre(self, x, y, r, entre=None):
        """entre: cuanto se tienen que separar los arboles (fraccion de la suma de sus radios)."""
        return all(x < a - r or x > c + r or y < b - r or y > d + r for a, b, c, d in self.cajas) and (entre is None or all(math.hypot(x - u, y - v) > (r + q) * entre for u, v, q in self.ruedos))
    def planta(self, n, x, y, r=1.0): self.ruedos.append((x, y, r)); self.p(n, x, y, 0, self.R.uniform(0, 360))
    def gente(self, L, o=(0, 0)): return [[x, y, round(math.degrees(math.atan2(x - o[0], -(y - o[1]))), 1)] for x, y in L]

# ================================================================= barrio
# local de cada casa: caja (x0, y0, x1, y1) con la entrada incluida, entrada de auto (x, y del garaje), corrimiento para centrarla en el lote
CASAS = {"a": ((-8.8, -8, 9.4, 8.3), (5.9, -7.4), 0), "b": ((-12.2, -8.2, 8.4, 6.3), (-9.45, -4.6), 1.9), "c": ((-6.2, -7.3, 11.8, 5.2), (8.0, -3.6), -2.8), "d": ((-6.2, -6.1, 6.9, 7.2), (-9.2, -5.8), 2.5)}
for a, b in ("eb", "fc", "gd"): CASAS[a] = CASAS[b]
CORDON = 4.2   # del eje de la calle al borde de afuera del cordon

def barrio():
    """Calle de los Robles: el patio del jugador con el lanzador en (0, 0), sus vecinos, el descampado del fondo y las calles de alrededor."""
    L = Lugar(7); p, R = L.p, L.R; N, S, D, CX = 38.65, -77.35, 130.65, 106.0   # ejes de las tres calles este-oeste y de las dos transversales
    # ---- calles
    for y in (N, S, D):
        [p("calle_cruce", s * CX, y) for s in (-1, 1)]; [p("calle_tramo" if i % 2 else "calle_tramo_b", -84 + 24 * i, y, 0, 180 * (i % 3 == 1)) for i in range(8)]; L.tapa(-116, y - 5.2, 116, y + 5.2)
    for s in (-1, 1):
        [p("calle_tramo" if i % 2 else "calle_tramo_b", s * CX, y, 0, 90 + 180 * (i % 2)) for i, y in enumerate((-55.35, -31.35, -7.35, 16.65, 60.65, 84.65, 108.65))]; L.tapa(s * CX - 5.2, S, s * CX + 5.2, D)
        p("calle_tramo", s * 128, N, 0, 0); p("calle_fondo", s * 154, N, 0, 0 if s > 0 else 180); L.tapa(s * 116, N - 5.2, s * 141, N + 5.2); L.tapa(s * 142, N - 12, s * 166, N + 12)
        p("calle_fondo", s * 130, D, 0, 0 if s > 0 else 180); L.tapa(s * 116, D - 12, s * 142, D + 12); p("calle_fondo", s * CX, D + 24, 0, 90); L.tapa(s * CX - 12, D + 10, s * CX + 12, D + 36); p("calle_fondo", s * CX, S - 24, 0, -90); L.tapa(s * CX - 12, S - 36, s * CX + 12, S - 10)
    p("calle_fondo", 130, S); L.tapa(116, S - 12, 142, S + 12)
    [p("calle_tramo" if i % 2 else "calle_tramo_b", -128 - 24 * i, S) for i in range(3)]; L.tapa(-190, S - 5.2, -116, S + 5.2); [p("barrera", -186.4, S + y, .06, 90) for y in (-2.4, 0, 2.4)]; p("monticulo", -191.5, S + 1, 0, 90)   # la salida del barrio esta cortada
    # ---- veredas, con sus esquinas
    def vereda(x0, y0, x1, y1):
        d = math.hypot(x1 - x0, y1 - y0); n = math.ceil(d / 13 - .01); g = math.degrees(math.atan2(y1 - y0, x1 - x0))
        for i in range(n): t = (6.5 + (d - 13) * i / max(1, n - 1)) / d; p("vereda", x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, 0 if n * 13 - d < .1 or i % 2 == 0 else -.016, g + 180 * (i % 2))
        L.tapa(min(x0, x1) - .75, min(y0, y1) - .75, max(x0, x1) + .75, max(y0, y1) + .75)
    v = 5.95; q = v + 2.55
    for y in (N, S, D):
        for s in (-1, 1):
            vereda(-CX + q, y + s * v, CX - q, y + s * v)
            for t in (-1, 1): p("vereda_esquina", t * (CX - q), y + s * q, 0, {(1, -1): 0, (-1, -1): 90, (-1, 1): 180, (1, 1): 270}[(t, s)])
    for s in (-1, 1):
        for a, b in ((S + q, N - q), (N + q, D - q)): vereda(s * (CX - v), a, s * (CX - v), b)
    # ---- casas: (fila, tipo por lote)
    autos = ["auto_viejo", "auto_viejo_b", "auto_viejo_c", "camioneta_vieja"]; k = [0]; casas = []
    def lote(t, cx, cy, g, dist, especial=False):
        """Una casa mirando a la calle que pasa a 'dist' + el fondo de la entrada; (cx, cy) es el punto del eje de la calle frente al lote."""
        k[0] += 1; i = k[0]; box, (gx, gy), cor = CASAS[t]; gy_ = -gy + 11 + CORDON; off = cor + (0 if especial else R.uniform(-.9, .9)); o = mundo((cx, cy), g, off, gy_)   # local +Y se aleja de la calle
        p("casa_" + t, *o, 0, g); casas.append((t, o, g)); L.tapa_local(o, g, *box); e = mundo(o, g, gx, gy); p("entrada_auto", *e, .05, g); L.tapa_local(e, g, -2.8, -11.8, 2.8, 2.5 if t in "dg" else 0)
        at = lambda n, x, y, z=0.0, h=0.0: p(n, *mundo(e, g, x, y), z, g + h)
        at("buzon" if i % 3 else "buzon_b", 3.35 if i % 2 else -3.35, -10.45); at("tacho_basura" if i % 4 else "tacho_basura_b", 3.2 if gx < 0 else -3.2, -1.2 if t not in "bed" else -5.4, 0, R.uniform(-20, 20))
        if not especial and R.random() < .72: at(autos[(i * 7 // 3) % 4], R.uniform(-1.0, 1.0), -R.uniform(3.4, 5.6), .16, R.choice((0, 180)) + R.uniform(-3, 3))
        if R.random() < .16: at("aro_basquet", 3.6 if gx < 0 else -3.6, -6.5, 0, 90 if gx < 0 else -90)
        # plantas del frente
        x0, y0, x1, y1 = box; frente = [(x, y0 + .9) for x in (x0 + 1.2, x0 + 3.4, x1 - 1.2, x1 - 3.4)]
        for x, y in frente:
            u = mundo(o, g, x, y - R.uniform(.3, 1.2)); n, r = R.choice((("arbusto_b", .9), ("arbusto_b", .9), ("palmito_a", .9), ("arbusto_c", 1.2), ("helecho", .5)))
            if abs(x - gx) > 4.2 and R.random() < .8 and all(math.hypot(u[0] - a, u[1] - b) > r + c for a, b, c in L.ruedos): L.planta(n, *u, r)
        return o, e
    fila = lambda tipos, y, g, xs=range(-78, 79, 26): [lote(t, x, y, g, 0) for t, x in zip(tipos, xs) if t != "."]
    marta = lote("c", -26, N, 180, 0, True); yo = lote("a", -2, N, 180, 0, True); ferreira = lote("b", 26, N, 180, 0, True)
    fila("ge", N, 180, (-78, -52)); fila("df", N, 180, (52, 78)); fila("dcgfebc", N, 0); fila("bdecfge", D, 180); fila("fgcdbfe", D, 0); fila("cg.....", S, 0); fila("eb", S, 0, (52, 78)); fila("ebgcdfb", S, 180)
    for s, T in ((-1, "dbfgc"), (1, "cegdf")): [lote(t, s * CX, y, -90 if s > 0 else 90, 0) for t, y in zip(T, (-51, -25, 1, 75, 101))]
    # ---- postes y cables: el poste de x = -19,5 alimenta la casa del jugador y la de al lado
    for y, g, extra in ((N - 4.7, 180, "")), (D - 4.7, 180, ""), (S + 4.7, 0, ""):
        [p("poste_luz" if i % 2 else "poste_luz_b", x, y, 0, g) for i, x in enumerate((-97.5, -58.5, -19.5, 19.5, 58.5, 97.5))]; [p("cables_tramo", x, y, 0, g) for x in (-78, -39, 0, 39, 78)]; [L.ruedos.append((x, y, 1.5)) for x in (-97.5, -58.5, -19.5, 19.5, 58.5, 97.5)]
    def bajada(n, poste, o, g, x, y): m = mundo(o, g, x, y); p(n, *poste, 0, math.degrees(math.atan2(m[1] - poste[1], m[0] - poste[0])))
    py = N - 4.75; bajada("bajada_casa", (-19.5, py), yo[0], 180, 8.85, -1.2); bajada("bajada_casa_c", (-19.5, py), marta[0], 180, 4.8, 3.9); bajada("bajada_casa_b", (19.5, py), ferreira[0], 180, -7, 4.9)
    # ---- patio del jugador: 26,4 x 26,4 m, el lanzador en el medio del pasto
    A, B0, B1 = 13.2, -14.4, 12.0; c = lambda n, x, y, g: p(n, x, y, 0, g)
    for i in range(11):
        y = B0 + 1.2 + 2.4 * i; c("cerco_tramo_b" if i in (2, 7) else "cerco_tramo", -A, y, 90); c("cerco_tramo_b" if i in (5,) else "cerco_tramo", A, y, -90); x = -A + 1.2 + 2.4 * i; c("cerco_puerta" if i == 4 else "cerco_tramo_b" if i == 8 else "cerco_tramo", x, B0, 180)
        for q_, g in (((-A, y - 1.2), 90), ((A, y - 1.2), -90), ((x - 1.2, B0), 180)): c("cerco_poste", *q_, g)
    [c("cerco_poste", *q_) for q_ in ((-A, B1, 90), (A, B1, -90), (A, B0, 180))]; c("cerco_tramo", -12.0, B1, 0); c("cerco_puerta", 12.0, B1, 0); [c("cerco_tramo", x, B1, 0) for x in (9.6, 7.2)]; [c("cerco_poste", x, B1, 0) for x in (10.8, 8.4)]
    L.tapa(-A - .4, B0 - .4, A + .4, 21)
    c("inflador", -1.25, 0, 0); c("cubo_agua", -1.62, -.62, 30); c("caja_herramientas", -1.95, .5, 24)
    c("banco_exterior", -4.9, 10.85, 0); c("silla_jardin", -6.3, 9.3, -35); c("tendedero", -10.4, 4.2, 82); c("mesa_picnic", -9.6, -3.2, 14); c("silla_plegable", -7.9, -5.6, 150); c("silla_plegable_b", -8.0, .3, 62); c("silla_plegable", 6.6, 6.4, -28); c("silla_plegable_b", 7.7, 5.4, -46)
    c("parrilla", 7.6, 9.6, -20); c("cama_elastica", 10.6, 2.4, 40); c("pileta_inflable", 10.9, -2.6, 0); c("cucha", 11.7, 7.2, -62); c("bicicleta", 7.7, -6.2, 200); c("carretilla", -11.9, -8.0, 130); c("galpon_chapa", 10.7, -12.3, 180); c("manguera_rollo", -2.7, 8.2, 186); c("regador", 3.4, -10.6, 100); c("pelota", 6.4, -9.2, 0); c("silla_jardin", 5.0, -12.6, 160); c("cartel_prohibido", 13.14, 1.2, -90)
    [c("flamenco", x, y, g) for x, y, g in ((6.6, 10.7, -30), (7.2, 11.2, -70))]; [L.planta(n, x, y, r) for n, x, y, r in (("arbusto_b", -12.2, 10.6, .9), ("palmera_c", -11.6, -12.6, 1.5), ("arbusto_c", 12.1, 10.2, 1), ("palmito_a", 6.0, -13.3, 1), ("palmito_b", -7.4, -13.4, 1), ("helecho", -8.9, -13.6, .6), ("arbusto_b", 1.5, -13.5, .9), ("helecho", 5.9, 8.9, .5), ("arbusto_a", -12.4, 1.0, 1.4))]
    c("invernadero_patio", 16.6, -.4, 180); L.tapa(14.6, -4.4, 18.6, 3.4)   # el de las orquideas del vecino, pegado al cerco
    # entrada de casa: camioneta, auto y aro
    p("camioneta_vieja", -9.25, 28.0, .16, 1.5); p("auto_viejo", -6.65, 29.2, .16, 178); p("aro_basquet", -11.5, 26.2, 0, 90); p("tacho_basura", -4.3, 23.9, 0, 175); p("flamenco", 1.6, 27.0, 0, 200); [L.planta(n, x, y, r) for n, x, y, r in (("arbusto_b", 1.2, 21.6, .9), ("arbusto_b", 3.1, 21.8, .9), ("palmito_b", 5.2, 21.9, .9), ("roble_b", 8.6, 28.2, 5))]
    # ---- cercos de los vecinos
    cl = lambda x0, y0, x1, y1, n: [p("cerco_largo", x0 + (x1 - x0) * (i + .5) / n, y0 + (y1 - y0) * (i + .5) / n, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))) for i in range(n)]
    for s in (-1, 1): cl(s * 39.2, 12, s * 39.2, -48, 5); cl(s * 65.2, 10, s * 65.2, -50, 5); cl(s * 39.4, -19.5, s * 90.5, -19.5, 4); cl(s * 13.6, B0, s * 38.8, B0, 2); cl(s * 91, 11, s * 91, -49, 5)
    cl(-91, 84.6, 91, 84.6, 15); [cl(x, 68, x, 102, 3) for x in (-65, -39, -13, 13, 39, 65)]; [cl(s * 141, y, s * 141, y + 24, 2) for s in (-1, 1) for y in (-62, -38, -14, 64, 88)]
    # ---- fondos de los vecinos
    for x, y, g in ((52, -1.5, 90), (-26.5, 78, 0), (26, 92.5, 180), (-78, -5, 90), (78, 93, 0), (146, 1, 90)): p("pileta_casa", x, y, 0, g); L.tapa(x - 6.5, y - 6.5, x + 6.5, y + 6.5)
    for n, x, y, g, r in (("galpon_chapa", -34.5, -10.5, 180, 2), ("cama_elastica", -53, -2, 0, 2.4), ("galpon_chapa", 61, -14, 180, 2), ("cama_elastica", 1, 79, 0, 2.4), ("galpon_chapa", 47, 79, 90, 2), ("galpon_chapa", -46, 91, 0, 2), ("cama_elastica", 58, 92, 0, 2.4), ("tendedero", -20, .5, 86, 2.8), ("galpon_chapa", -72, -15, 180, 2), ("tendedero", -72, 78, 0, 2.8), ("pileta_inflable", 71, -4, 0, 1.6), ("galpon_chapa", -84, 92, 0, 2), ("mesa_picnic", 28.5, .5, 20, 1.6), ("parrilla", 22.0, 4.6, 180, 1), ("silla_plegable", 26.4, 2.4, 60, .8), ("condensador", 0, 0, 0, 0)):
        if n != "condensador": p(n, x, y, 0, g); L.tapa(x - r, y - r, x + r, y + r)
    # ---- descampado: canchita, monticulo y el roble de la esquina
    p("arco_futbol", -25, -44, 0, 90); p("arco_futbol", 25, -44, 0, -90); L.tapa(-27, -56, 27, -32); p("monticulo", 21, -24.5, 0, 160); L.tapa(16, -29, 26, -20); p("neumatico", 0, 0) if False else None
    L.planta("roble_a", -16.8, -18.6, 7.5); L.planta("tronco", -8.5, -25.0, 1.6); L.planta("palmera_a", 33.5, -20, 2); L.planta("palmera_b", 35.5, -23.5, 2); L.planta("roble_c", 33, -61, 9); L.planta("roble_b", -33, -62, 7); [L.planta("pino_" + "abc"[i % 3], x, y, 2.6) for i, (x, y) in enumerate(((-35, -30), (-31.5, -36), (-35.5, -44), (35, -38), (-20, -66), (-13, -65.5), (15, -66)))]
    # las palmeras por atras de las que se ve subir el cohete (al este del patio)
    [L.planta(n, x, y, 2) for n, x, y in (("palmera_b", 31.5, -3.5), ("palmera_a", 34.6, .8), ("palmera_b", 36.6, 6.0), ("palmera_c", 29.6, -9.5), ("palmera_a", 24.5, -11.2))]
    # ---- calle arbolada y arboles de los fondos
    robles = (("roble_a", 6.5), ("roble_b", 6), ("roble_c", 7.5))
    for x in (-91, -65, -39, 13, 39, 65, 91):   # del lado de enfrente, en la linea de los lotes
        n, r = robles[int(abs(x) // 13) % 3]; X, Y = x + R.uniform(-1.4, 1.4), N + 13.5 + R.uniform(-1.5, 1.5); L.planta(n, X, Y, r) if L.libre(X, Y, .8) else None
    for x, y in ((-39.5, N - 11.5), (39.5, N - 12), (65.5, N - 11), (-65, N - 12)): L.planta(*(lambda q: (q[0], x, y, q[1]))(R.choice(robles)))
    zonas = ((-90, -48, 90, 10, 24), (-90, 62, 90, 104, 44), (-92, 142, 92, 178, 34), (-92, -122, 92, -92, 34), (112, -66, 160, 26, 30), (-160, -66, -112, 26, 30), (112, 58, 160, 116, 20), (-160, 58, -112, 116, 20), (-95, 14, 95, 30, 10), (-95, 46, 95, 66, 16), (-95, 108, 95, 122, 14), (-95, 138, 95, 150, 12), (-95, -70, -40, -60, 6), (40, -70, 95, -60, 6), (-95, -95, 95, -84, 12))
    tipos = (("palmera_a", 2.2, 5), ("palmera_b", 2.2, 5), ("palmera_c", 2.0, 4), ("pino_a", 2.8, 2), ("pino_b", 3, 2), ("pino_c", 2.6, 2), ("roble_a", 6.5, 2), ("roble_b", 6, 2), ("roble_c", 7.5, 1), ("arbusto_a", 1.9, 4), ("arbusto_c", 1.3, 3), ("palmito_a", 1.0, 3), ("palmito_b", 1.0, 2)); bolsa = [t for t in tipos for _ in range(t[2])]
    for x0, y0, x1, y1, n in zonas:
        for _ in range(n):
            t, r, _p = R.choice(bolsa)
            for _i in range(12):
                x, y = R.uniform(x0, x1), R.uniform(y0, y1)
                if L.libre(x, y, min(r * .72, 4.4), .8) and not (x > 13 and abs(y) < 13 and t.startswith(("roble", "pino"))): L.planta(t, x, y, r); break
    for i in range(110):   # borde del barrio: monte de pinos, palmeras y palmitos
        a, d = R.uniform(0, 360), R.uniform(176, 236); x, y = d * math.cos(math.radians(a)), d * math.sin(math.radians(a)); t, r, _p = R.choice([q for q in tipos if q[0][:4] in ("pino", "palm", "robl")] + [("pino_a", 2.8, 0), ("pino_b", 3, 0)])
        if L.libre(x, y, 3, .8): L.planta(t, x, y, r)
    # ---- esquinas, hidrantes y autos en la calle
    for y in (N, S, D):
        for s in (-1, 1): p("cartel_alto", s * CX - 5.0, y + 11.0, 0, 0 + 180 * 0); p("cartel_alto", s * CX + 5.0, y - 11.0, 0, 180); p("cartel_calle", s * CX - s * 7.2, y - 7.2, 0, 0)
    for x, y, g in ((-13.4, N - 5.0, 180), (65.5, N + 5.0, 0), (-52, S + 5.0, 180), (30, D - 5, 180)): p("hidrante", x, y, 0, g)
    for n, x, y, g in (("auto_viejo_c", 9.5, N + 2.55, 90), ("auto_viejo_b", -42, N - 2.5, -91), ("camioneta_vieja", 48, S + 2.5, 90), ("auto_viejo", -66, D + 2.5, 90), ("auto_viejo_c", 70, D - 2.5, -90), ("camioneta_vieja", 72, N - 2.45, -89)): p(n, x, y, .065, g)
    p("bicicleta", 5.0, N + 12.0, 0, 70); p("pelota", -3.0, -39, 0, 0); p("silla_plegable", -29, -34, 0, 90); p("silla_plegable_b", -29.3, -36, 0, 80)
    sin = [[round(v, 1) for v in q] for q in L.cajas if q != (-A - .4, B0 - .4, A + .4, 21)] + [[-3, -3, 3, 3]]
    suelo = [["pasto", 0, 0, 235, 330], ["tierra", 0, 0, .9, 3.4], ["tierra", -25, -44, 1.5, 5.5], ["tierra", 25, -44, 1.5, 5.5], ["tierra", 21, -24.5, 3.5, 8], ["tierra", 0, -44, 1.0, 5], ["tierra", -2.4, -16.5, .8, 3.6], ["tierra", 11.7, 6.6, .7, 2.4], ["tierra", -188, S, 5, 12]]
    return {"id": "barrio", "nombre": ["Calle de los Robles", "Oak Street"], "plano": [240, 380], "apoyo": [0, 0, 0], "foso": [0, 0, -50, 0], "gente": L.gente([(-3.4, 1.9), (-2.4, 3.3), (-4.5, .3), (3.7, 4.2), (5.0, 2.6), (-5.4, -2.6), (5.2, -3.4), (-2.6, -4.6)]), "suelo": suelo, "sin_pasto": sin, "piezas": L.P}

LUGARES = {"barrio": barrio}

if __name__ == "__main__":
    for n in sys.argv[1:] or LUGARES: escribir(LUGARES[n]())

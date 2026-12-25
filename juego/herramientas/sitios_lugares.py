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
    for n, x, y, g, r in (("galpon_chapa", -34.5, -10.5, 180, 2), ("cama_elastica", -53, -2, 0, 2.4), ("galpon_chapa", 61, -14, 180, 2), ("cama_elastica", 1, 79, 0, 2.4), ("galpon_chapa", 47, 79, 90, 2), ("galpon_chapa", -46, 91, 0, 2), ("cama_elastica", 58, 92, 0, 2.4), ("tendedero", -20, .5, 86, 2.8), ("galpon_chapa", -72, -15, 180, 2), ("tendedero", -72, 78, 0, 2.8), ("pileta_inflable", 71, -4, 0, 1.6), ("galpon_chapa", -84, 92, 0, 2), ("mesa_picnic", 28.5, .5, 20, 1.6), ("parrilla", 22.0, 4.6, 180, 1), ("silla_plegable", 26.4, 2.4, 60, .8)):
        p(n, x, y, 0, g); L.tapa(x - r, y - r, x + r, y + r)
    # ---- descampado: canchita, monticulo y el roble de la esquina
    p("arco_futbol", -25, -44, 0, 90); p("arco_futbol", 25, -44, 0, -90); L.tapa(-27, -56, 27, -32); p("monticulo", 21, -24.5, 0, 160); L.tapa(16, -29, 26, -20)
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
        for s in (-1, 1): p("cartel_alto", s * CX - 5.0, y + 11.0); p("cartel_alto", s * CX + 5.0, y - 11.0, 0, 180); p("cartel_calle", s * CX - s * 7.2, y - 7.2, 0, 0)
    for x, y, g in ((-13.4, N - 5.0, 180), (65.5, N + 5.0, 0), (-52, S + 5.0, 180), (30, D - 5, 180)): p("hidrante", x, y, 0, g)
    for n, x, y, g in (("auto_viejo_c", 9.5, N + 2.55, 90), ("auto_viejo_b", -42, N - 2.5, -91), ("camioneta_vieja", 48, S + 2.5, 90), ("auto_viejo", -66, D + 2.5, 90), ("auto_viejo_c", 70, D - 2.5, -90), ("camioneta_vieja", 72, N - 2.45, -89)): p(n, x, y, .065, g)
    p("bicicleta", 5.0, N + 12.0, 0, 70); p("pelota", -3.0, -39, 0, 0); p("silla_plegable", -29, -34, 0, 90); p("silla_plegable_b", -29.3, -36, 0, 80)
    sin = [[round(v, 1) for v in q] for q in L.cajas if q != (-A - .4, B0 - .4, A + .4, 21)] + [[-3, -3, 3, 3]]
    suelo = [["pasto", 0, 0, 235, 330], ["tierra", 0, 0, .9, 3.4], ["tierra", -25, -44, 1.5, 5.5], ["tierra", 25, -44, 1.5, 5.5], ["tierra", 21, -24.5, 3.5, 8], ["tierra", 0, -44, 1.0, 5], ["tierra", -2.4, -16.5, .8, 3.6], ["tierra", 11.7, 6.6, .7, 2.4], ["tierra", -188, S, 5, 12]]
    return {"id": "barrio", "nombre": ["Calle de los Robles", "Oak Street"], "plano": [240, 380], "apoyo": [0, 0, 0], "foso": [0, 0, -50, 0], "gente": L.gente([(-3.4, 1.9), (-2.4, 3.3), (-4.5, .3), (3.7, 4.2), (5.0, 2.6), (-5.4, -2.6), (5.2, -3.4), (-2.6, -4.6)]), "suelo": suelo, "sin_pasto": sin, "piezas": L.P}

# ================================================================= campo del club y lago seco
def campo():
    """Campo de lanzamiento de aficionados: chapa en (0, 0), soga de seguridad a 17 m y el campamento del club detras, hacia el noroeste.
    Sin piso propio: el juego lo usa en el pasto de Florida y en el lago seco."""
    L = Lugar(11); O, G = (-10.7, 13.2), 39.0; q = lambda n, x, y, g=0.0, z=0.0: L.p(n, *mundo(O, G, x, y), z, G + g)   # marco del campamento: -Y mira al cohete, la soga corre por y = 0
    L.p("placa_lanzamiento", 0, 0, 0, G)
    [q("soga_tramo", x, 0) for x in (-32.5, -27.5, -22.5, -17.5, -12.5, -2.5, 2.5, 7.5, 12.5, 17.5, 22.5, 27.5)]; [q("soga_poste", x, 0) for x in (-10, 30)]; [q("cono", x, .1, g) for x, g in ((-9.2, 20), (-5.8, 70))]; [q("cartel_linea", x, .35, g) for x, g in ((-15.2, 4), (5.1, -3), (20.2, 2))]
    q("consola_encendido", 1.6, 2.2); q("cable_encendido", 1.6, 1.5, -90); q("silla_plegable", 2.0, 3.7, 178); q("camara_tripode", -1.6, 1.2, 6); q("nevera", 3.4, 3.4, 20)
    q("carpa_club", -4.2, 8.6, 2); q("mesa_club", -4.3, 7.5, 1); q("silla_plegable_b", -4.8, 8.7, 172); q("silla_plegable", -3.6, 8.8, 196); q("pizarra_club", -7.4, 7.1, 14)
    q("carpa_club_b", 2.6, 9.0, -3); q("mesa_armado", 2.4, 8.6, -2); q("silla_plegable", 2.0, 9.9, 170); q("caja_herramientas", 3.6, 9.7, 30); q("generador_chico", 6.4, 11.6, -30); q("percha_cohetes", 7.2, 7.4, -12)
    q("rampas_chicas", -13.5, -7.5, 10); q("manga_viento", -19.5, 2.6, -62); q("cartel_club", -13.6, 12.0, 10); q("mesa_picnic", 10.6, 9.4, 24); q("nevera", 11.9, 8.2, -40); q("silla_plegable_b", 8.6, 4.4, 12); q("silla_plegable", 9.7, 4.0, -8); q("silla_jardin", 11.0, 4.6, -20); q("silla_plegable_b", -11.2, 4.2, 10); q("tacho_basura", 13.8, 11.4, 30)
    q("bano_quimico", 24.6, 14.6, -14); q("bano_quimico_b", 26.1, 14.9, -10); q("trailer_club", -21.5, 15.0, 205); q("casilla_rodante", 17.0, 17.2, 148); q("silla_plegable", 14.2, 14.2, -30)
    for n, x, y, g in (("camioneta_vieja", -12.4, 19.5, 188), ("camioneta", -8.2, 20.4, 3), ("auto_viejo_c", -4.0, 20.0, 176), ("auto_viejo_b", .6, 20.6, 5), ("camioneta", 5.0, 19.8, 183), ("auto_viejo", 9.4, 20.8, -4), ("camioneta_vieja", -27.6, 13.2, 160), ("generador", 30.5, 18.5, 12)): q(n, x, y, g)
    [q("cerco_malla", x, 27.5) for x in (-30, -18, 6, 18, 30)]; [q("cono", x, 27.2, x * 9) for x in (-11.2, -8.4, -3.2, -.6)]; [q("cerco_malla", s * 36.2, y, 90) for s in (-1, 1) for y in (21.4, 9.2)]
    g = [mundo(O, G, 1.7, 3.1), mundo(O, G, -2.6, 1.3)]; return {"id": "campo", "nombre": ["Campo del club", "Club field"], "plano": [70, 160], "apoyo": [0, 0, .02], "foso": [0, 0, -50, 0], "gente": L.gente([(-4.3, 2.4), (-3.1, 4.3), (-5.6, .3)] + [(round(x, 2), round(y, 2)) for x, y in g]), "sin_pasto": [[-3, -3, 3, 3]], "piezas": L.P}

# ================================================================= plataforma de gigantes
def cerco(L, x0, y0, x1, y1, saltar=lambda x, y: False):
    """Cerco olimpico de tramos de 3 m alrededor de un rectangulo; saltar(x, y) deja lugar a los portones."""
    n, m = round((x1 - x0) / 3), round((y1 - y0) / 3)
    for i in range(n): x = x0 + 1.5 + 3 * i; [L.p("valla", x, y, 0, g, "valla") for y, g in ((y0, 0), (y1, 180)) if not saltar(x, y)]
    for i in range(m): y = y0 + 1.5 + 3 * i; [L.p("valla", x, y, 0, g, "valla") for x, g in ((x0, 270), (x1, 90)) if not saltar(x, y)]
def camino(L, x0, y0, x1, y1, n, z=0.0):
    """n modulos de 24 m de camino con el primero centrado en (x0, y0) y el ultimo en (x1, y1)."""
    g = math.degrees(math.atan2(y1 - y0, x1 - x0)); [L.p("camino_24", x0 + (x1 - x0) * i / max(1, n - 1), y0 + (y1 - y0) * i / max(1, n - 1), z, g) for i in range(n)]
def gigante(tramos=14):
    """Plataforma de gigantes: hasta 190 m de alto y 22 m de diametro. La torre queda al oeste (el cohete se va al este) y la granja de tanques mas alla, detras de un muro."""
    L = Lugar(5); p = L.p; H = 12.0
    p("plataforma_grande", 0, 0); p("mesa_grande", 0, 0, H, 0, "mesa")
    for i in range(tramos): p("captura_tramo", -26, 0, H + 12 * i)
    p("captura_cima", -26, 0, H + 12 * tramos); p("captura_carro", -26, 0, 78)
    p("captura_brazo", -17, -5.9, 82.5, -38, "captura_der"); p("captura_brazo", -17, 5.9, 82.5, 38, "captura_izq")   # abiertos: dejan pasar 22 m de diametro
    for z in (52, 118): p("torre_brazo_umbilical", -18.6, 3.4, z, -10, "brazo")
    for x, y in ((-84, -84), (84, -84), (-84, 84), (84, 84)): p("pararrayos", x, y)
    for x, y in ((-72, -66), (72, -66), (-72, 66), (72, 66), (96, 30), (96, -30)): p("torre_luces", x, y, 0, hacia(x, y))
    # ---- camino de ronda con sus esquinas, la salida de la rampa y la entrada a la granja
    for s in (-1, 1): camino(L, -215.5, s * 123.5, 120.5, s * 123.5, 15)
    for x in (148, -243): camino(L, x, -96, x, 96, 9)
    for x, y, g in ((132.5, 108, 0), (-227.5, 108, 90), (-227.5, -108, 180), (132.5, -108, 270)): p("camino_curva", x, y, 0, g)
    p("losa_24", 136, 0, -.012); p("camino_24", -231, -36, -.012); p("camino_24", -200, 104, -.012, 90); p("camino_24", 60, -104, -.012, 90)
    # ---- granja de tanques
    [p("losa_24", x, y, 0, 90 * ((i + j) % 4)) for i, x in enumerate(range(-208, -87, 24)) for j, y in enumerate(range(-84, 85, 24))]
    [p("tanque_vertical", -152, y, .05, 90) for y in (-84, -67, -50, -33, -16)]; [p("tanque_vertical_b", -186, y, .05, 90) for y in (-80, -58, -36)]; [p("tanque_horizontal", x, y, .05, 90) for x, y in ((-200, 28), (-188, 28), (-176, 28))]; [p("esfera_propelente", x, y, .05, g) for x, y, g in ((-196, 66, 40), (-166, 66, 130))]
    p("torre_agua", -104, 62, .05, 90); p("torre_agua", -134, 80, .05, 40); p("planta_bombas", -112, 34, .05, 90); p("generador", -118, 14, .05, 0); p("generador", -124, 14, .05, 0); p("antorcha", -224, -84, 0, 30)
    [p("bastidor_canos", -139.5, y, .05, 90) for y in range(-84, 1, 12)]; [p("bastidor_canos", x, 8, .05, 0) for x in range(-134, -61, 12)]; [p("muro_berma", -100, y, .05, 90) for y in (-76, -52, -28)]
    # ---- vehiculos, faroles y cosas sueltas
    for n, x, y, g in (("camion_cisterna", -128, -58, 4), ("camion_cisterna", -122.6, -30, 183), ("camion_cisterna", -60, -125.3, 90), ("camioneta", 146.4, -58, 2), ("camioneta", 151.6, -49, 184), ("camioneta", -110, 6, 80), ("camioneta", 40, 121.8, 88), ("grua_movil", 62, -92, 20), ("montacargas", -120, -8, 215), ("camioneta_vieja", -209, 0, 170), ("caseta", 156.5, 9, -90)): p(n, x, y, .06, g)
    for x, y, g in ((137, 14, 0), (137, -14, 0), (133, 14.4, 0), (133, -14.4, 0), (-96, 20, 90), (-96, 24, 90)): p("barrera", x, y, .05, g)
    for i in range(8): p("cono", 126 + (i % 4) * 2.4, -13.2 + 26.4 * (i // 4), .05, i * 37)
    for x in range(-200, 121, 40): [p("farola", x, s * 129.2, 0, 0 if s > 0 else 180) for s in (-1, 1)]
    for y in range(-90, 91, 45): p("farola", -248.8, y, 0, 90); p("farola", 153.8, y, 0, 270) if y else None
    p("edificio_ensamblaje", -330, 262, 0, hacia(-330, 262)); cerco(L, -258, -138, 165, 138, lambda x, y: (x > 164 and -9 < y < 15))
    return {"id": "gigante", "nombre": ["Plataforma de gigantes", "Giants' pad"], "plano": [300, 620], "apoyo": [0, 0, H + 9.0], "foso": [0, -44, 0, -90], "gente": L.gente([(143.2, -56), (142.6, -53.4), (143.6, -50.8), (143.0, -47)]), "suelo": [["grava", 30, 0, 145, 195], ["grava", -130, 0, 145, 195]], "piezas": L.P}

# ================================================================= Luna y Marte
def base(w, n):
    """Base chica: pista en (0, 0) con terraplenes que la separan del campamento, que queda a mas de 50 m al norte."""
    m = w == "marte"; L = Lugar(21 if m else 17); O, G = (-12.0, 72.0) if not m else (-6.0, 74.0), 5.0 if not m else -7.0; R = L.R; t = lambda k: f"{k}_{w}"
    def q(k, x, y, g=0.0, z=0.0, r=3.0): c = mundo(O, G, x, y); L.ruedos.append((*c, r)); L.p(k, *c, z, G + g)
    L.p(t("pista"), 0, 0, 0, 0); L.ruedos.append((0, 0, 19)); [q(t("berma"), x, -27, g, r=8) for x, g in ((-19, 3), (18, -4))]
    # vivienda: modulo tapado, pasillo y modulo parado; Marte tiene uno mas con invernadero
    q(t("modulo_tapado"), -1, 7.5, r=9); q("pasillo", 6.95, 7.5); q("modulo_base", 12.6, 7.5, r=5); q("cajones_base", 2.4, 1.6, -8); q("bandera_base", -5.4, 2.6, 12)
    if m: q(t("modulo_tapado"), 0, 19, 180, r=9); q("pasillo", -7.95, 19, 180); q("invernadero", -13.0, 19, 20, r=4); q("habitat_inflable", 22.5, 21, 0, r=4)
    # energia, antenas y propelente
    [q(t("paneles_fila"), x, y, g, r=6) for x in (-30, -43.4) for y, g in ((7, 1), (12.6, -1), (18.2, 0), (23.8, 2))]; q("cables_base", -17, 11.6, -8); q("cables_base", -22.8, 17.5, 88); q("reactor", -24, 33, 0); q("torre_base_com", 25, 14, 20, r=4); q("antena_base", 30, 5.5, 14); q("antena_base", 34.5, 9, -6); q("estacion_cientifica", 38, 17, 30)
    q("tanques_base", 25, -8.5, 8, r=5); q("planta_isru", 31.6, -7.4, 15); [q("contenedor", x, y, g) for x, y, g in ((-12.6, -12.5, 12), (-15.8, -12.0, -5), (15.6, -11.6, 32))]
    if m: q("tanques_base", 26, -15.5, 6, r=5); q("planta_isru", 32.4, -13.4, -20); q("camion_base", 33, -1.8, -84)
    # huellas del campamento a la pista y las que se abren a los costados
    [q(t("huellas"), 0, y, 90, r=2.5) for y in (-20, -32, -44)]; q(t("huellas_curva"), -12, -14, 0, r=2); q(t("huellas_curva"), 12, -14, 90, r=2); [q(t("huellas"), x, -2 + d, g, r=2) for x, d, g in ((-18, 0, 0), (-30, -.4, 2), (18, 0, 0), (30, .3, -2))]; [q(t("pisadas"), x, y, g, r=1) for x, y, g in ((-8.2, 3.7, 58), (-3.4, -1.0, -20), (4.6, -3.2, 12), (-10.8, 7.0, 10), (18.4, 3.4, 40), (-14, 2.2, 160))]
    q("camion_base", -20.5, -1.7, 93, r=4); q("rover_tripulado", 6.6, -5.0, 24); q("rover_explorador", -7.4, -14.6, 205); q("etapa_vieja", 43, -7, 27, r=5)
    L.ruedos += [(*mundo(O, G, x, y), 6) for x, y in ((0, -54), (6, 14), (0, 0), (0, 7), (-36, 15))]
    piedra = ["roca_marte_" if m else "roca_luna_"][0]; k = 0
    while k < (64 if m else 46):
        a, d = R.uniform(0, 360), R.uniform(23, 150); x, y = d * math.cos(math.radians(a)), d * math.sin(math.radians(a))
        if L.libre(x, y, 1.6, 1.0): L.p(piedra + R.choice("aabbcd" if not m else "abcd"), x, y, -.05, R.uniform(0, 360)); L.ruedos.append((x, y, 1.0)); k += 1
    g = [mundo(O, G, x, y) for x, y in ((-3.4, -3.4), (3.2, -6.6), (9.4, -1.2), (-11.5, .8))]
    return {"id": w, "nombre": n, "plano": [118, 200], "apoyo": [0, 0, .06], "foso": [0, 0, -50, 0], "gente": L.gente([(round(x, 2), round(y, 2)) for x, y in g]), "piezas": L.P}
def luna(): return base("luna", ["Base Tranquilidad", "Tranquility Base Camp"])
def marte(): return base("marte", ["Base Jezero", "Jezero Base Camp"])

# ================================================================= lanzador mediano con erector, y barcaza
def mediano():
    """Plataforma para cohetes de 2 a 4 m de diametro que llegan acostados desde el hangar y se paran con el erector."""
    L = Lugar(9); p = L.p; H = 7.0; p("explanada", 0, 0); p("plataforma_media", 0, 0); p("mesa_media", 0, 0, H, 0, "mesa"); p("erector_base", 0, 7.2, H); p("erector", 0, 7.2, H + 1.5, 0, "erector")
    for x, y in ((-60, -70), (60, -70), (-60, 70), (60, 70)): p("pararrayos", x, y)
    for x, y in ((-46, -36), (52, -50), (-44, 52), (46, 52)): p("torre_luces", x, y, 0, hacia(x, y))
    for x, y in ((-10.2, -8.0), (10.2, -8.0)): p("diluvio", x, y, H, hacia(x, y))
    for x, y, g in ((-82, 7, 0), (-70, 28, 90), (-62, 28, 90)): p("tanque_horizontal", x, y, .05, g)
    p("esfera_propelente", -84, 44, .05, 40); p("torre_agua", 82, 46); p("generador", -64, 3, .05); p("tanque_vertical", -84, -22, .05, 90); p("tanque_vertical", -84, -38, .05, 90)
    [p("losa_24", x, y, .0) for x in (-36, -12, 12, 36) for y in (114.2,)]; p("hangar_horizontal", 0, 149, 0, 0); p("caseta", 60, 112, .05, 0)
    for n, x, y, g in (("transportador", 26, 113, 90), ("camion_cisterna", -88, 17.6, 92), ("camioneta", 47.5, -33.8, 4), ("camioneta", 40, 108, 96), ("montacargas", -30, 109, 200), ("grua_movil", 62, -8, 30), ("camioneta_vieja", -44, 118, 175)): p(n, x, y, .07, g)
    for x in range(-90, 91, 36): p("farola", x, -93.4, 0, 180); p("farola", x, 93.4, 0, 0)
    for y in (-50, 0, 50): p("farola", -103.4, y, 0, 90)
    cerco(L, -126, -114, 126, 180, lambda x, y: x > 125 and -1.5 < y < 18.5)
    return {"id": "mediano", "nombre": ["Plataforma del erector", "Erector pad"], "plano": [220, 450], "apoyo": [0, 0, H + 5.0], "foso": [0, -18, 0, -90], "gente": L.gente([(44.5, -37), (50.5, -38.5), (57, -38), (-22, -27)]), "piezas": L.P}
def barcaza():
    """La barcaza sola: el agua queda en z = 0 y la cubierta en z = 5. Sin aplanar nada (plano 0)."""
    return {"id": "barcaza", "nombre": ["Barcaza de aterrizaje", "Landing barge"], "plano": [0, 0], "apoyo": [0, 0, 5.0], "foso": [0, 0, -50, 0], "gente": [], "losas": [[0, 0]], "piezas": [["barcaza", 0, 0, 0, 0]]}

LUGARES = {"barrio": barrio, "campo": campo, "gigante": gigante, "luna": luna, "marte": marte, "mediano": mediano, "barcaza": barcaza}

if __name__ == "__main__":
    for n in sys.argv[1:] or LUGARES: escribir(LUGARES[n]())

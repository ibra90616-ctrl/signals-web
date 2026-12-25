#!/usr/bin/env python3
"""Paquete "tripulacion": capsulas, cabinas, modulos habitables, cupula, esclusa, soporte vital, puertos de acople, torre de escape,
escalera y asiento. Usa el KIT de piezas_avionica.py (marcos, losas curvas, ventanas, manta termica, conectores, remiendos...).
Uso: python3 piezas_tripulacion.py  |  python3 piezas_tripulacion.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_avionica import *
P = Paquete("tripulacion")

# ===================================================== piezas comunes de naves tripuladas =====================================================
def revestir(perfil, F, g, mt, hueco=.4, seg=4, b=None, fuera=0.0, salta=(), raros=None, hz=.006):
    """Revestimiento de paneles curvos por filas sobre un perfil. F = [(z0, z1, n, fase)] en metros y grados; salta y raros por (fila, panel)."""
    O = []; raros = raros or {}
    for k, (z0, z1, n, fase) in enumerate(F):
        h = 360 / n; G = {}
        for i in range(n):
            if (k, i) not in salta: G.setdefault(raros.get((k, i), mt), []).append(Rot(fase + h * i))
        for m, Ms in G.items(): O.append(repetir(losa(tramo(perfil, z0 + hz, z1 - hz), hueco / 2, h - hueco / 2, g, m, seg, b or g * .6, fuera), Ms, 30))
    return O
def nervio(perfil, z0, z1, w, h, mt, fuera=0.0, k=.45):
    """Resalte longitudinal (corrugado, larguero, cordon) sobre el perfil, en angulo 0."""
    P_ = tramo(perfil, z0, z1); S = []
    for i, (r, z) in enumerate(P_): e = .3 if i in (0, len(P_) - 1) else 1; S.append([(r + fuera, -w / 2, z), (r + fuera + h * e, -w * k / 2, z), (r + fuera + h * e, w * k / 2, z), (r + fuera, w / 2, z)])
    if len(P_) == 2: a, c = P_; q = min(.02, (c[1] - a[1]) * .1); S = [S[0]] + [[(r + fuera, -w / 2, z), (r + fuera + h, -w * k / 2, z), (r + fuera + h, w * k / 2, z), (r + fuera, w / 2, z)] for r, z in ((interp(perfil, a[1] + q), a[1] + q), (interp(perfil, c[1] - q), c[1] - q))] + [S[-1]]
    return loft(S, mt, False, suave=20)
def trapecio(C, h, k): return [(x * (1 + k * y / h), y) for x, y in C]
def borde(C, n, f0=.5):
    """n puntos equiespaciados sobre un contorno cerrado 2D."""
    C = [Vector(p) for p in C]; L = [0.0]; O = []
    for i in range(len(C)): L.append(L[-1] + (C[(i + 1) % len(C)] - C[i]).length)
    for j in range(n): s = L[-1] * (j + f0) / n; i = max(q for q in range(len(C)) if L[q] <= s + 1e-9); O.append(tuple(C[i].lerp(C[(i + 1) % len(C)], (s - L[i]) / max(1e-9, L[i + 1] - L[i]))))
    return O
@conjunto
def ventana(w, h, rr, M, mf="titanio", vid="vidrio_oscuro", b=.03, g=.028, hund=.020, k=0.0, n=0, fondo=.03, junta="ablativo_quemado"):
    """Ventana plana de esquinas redondeadas (trapecio con k): junta quemada, marco atornillado y vidrio hundido."""
    q = lambda a, r: trapecio(rect_red(w + 2 * a, h + 2 * a, max(.004, r)), h, k); O = [marco2d(q(b, rr + b), q(0, rr), g + fondo, mf, min(.006, b * .2), -fondo), plancha(q(.004, rr), .004, vid, 0, g - hund - .004)]
    if junta: O.append(marco2d(q(b * 1.55, rr + b * 1.5), q(b * .6, rr + b * .5), g * .35 + fondo, junta, 0, -fondo))
    O.append(marco2d(q(.002, rr), q(-min(w, h) * .035, rr * .9), .003, "goma", 0, g - hund))
    if n: O.append(pern([Tr(x, y, g) for x, y in borde(q(b * .5, rr + b * .5), n)], b * .16))
    return poner(O, M)
@conjunto
def escotilla(w, h, rr, M, mt="librea", g=.03, fondo=.03, k=0.0, vent=0.0, n=0, mf="aluminio", lado=1, palanca=True):
    """Escotilla: marco con junta de goma, tapa con bisagras, palanca, valvula de igualacion y ojo de buey opcional."""
    q = lambda a, r: trapecio(rect_red(w + 2 * a, h + 2 * a, max(.01, r)), h, k); e = min(w, h); O = [marco2d(q(e * .07, rr + e * .07), q(0, rr), g * .75 + fondo, mf, .004, -fondo), marco2d(q(.001, rr), q(-e * .02, rr * .9), g * .45 + fondo, "goma", 0, -fondo), plancha(q(-e * .022, rr * .9), g + fondo, mt, .006, -fondo)]
    if n: O.append(pern([Tr(x, y, g * .75) for x, y in borde(q(e * .035, rr + e * .035), n)], e * .011))
    for t in (-.3, .3): x = lado * w / 2 * (1 + k * t); O += [bl((e * .15, e * .10, g * .9), mf, (x + lado * e * .015, h * t, g * 1.05), .004), poner(torno("b", [(0, -e * .07), (e * .022, -e * .07), (e * .022, e * .07), (0, e * .07)], "titanio", 10, suave=30), Tr(x + lado * e * .035, h * t, g * 1.35) @ Rot(90, "X"))]
    if vent: O += ventana_red(vent, "titanio", "vidrio_oscuro", 10, vent * .16, Tr(0, h * .22, g))
    if palanca: O += [disco(e * .07, g * .5, "aluminio", 20, z=g), bl((e * .30, e * .045, e * .035), "aluminio_negro", (-lado * e * .10, 0, g * 1.5 + e * .03), .004, Tr(0, -h * (.16 if vent else .05), 0) @ Rot(18)), torno("p", [(e * .02, g), (e * .02, g * 1.5 + e * .03), (0, g * 1.5 + e * .03)], "titanio", 10)]; poner(O[-3], Tr(0, -h * (.16 if vent else .05), 0)); poner(O[-1], Tr(0, -h * (.16 if vent else .05), 0))
    O += [disco(e * .03, g * .4, "aluminio", 14, z=g, M=Tr(lado * w * .28, -h * .36, 0)), disco(e * .017, g * .55, "laton", 8, z=g, M=Tr(lado * w * .28, -h * .36, 0))]
    return poner(O, M)
@conjunto
def boca_rcs(M, r, incl=(0, 0), mt="inconel", placa_=None, sal=.02):
    """Motor de maniobra al ras: placa quemada, aro y garganta oscura. Devuelve (objetos, (posicion, cuaternion, diametro))."""
    N = M @ Rot(incl[0], "X") @ Rot(incl[1], "Y"); O = [poner(torno("t", [(r * 1.18, -r * 1.2), (r * 1.18, sal * .8), (r * 1.1, sal), (r, sal), (r * .55, -r * .9 + sal), (0, -r * .9 + sal)], [mt, mt, mt, "hollin", "hollin"], 20, suave=35), N), poner(disco(r * .98, .001, "hollin", 16, 0, .004), N)]
    if placa_: O.append(bl((*placa_, .010), "inconel", M=M @ Tr(0, 0, -.001), b=.003))
    return O, (tuple(N @ Vector((0, 0, sal))), qm(N), r * 2)
def cap_calc(nombre, C, ang, z, alto, giro=0.0, fuera=.006):
    """Calcomania sobre la pared conica de perfil C."""
    return calc(nombre, interp(C, z) + fuera, ang, z, alto, giro, R2=interp(C, z + .2) + fuera, z2=z + .2)
@conjunto
def grampon(M, r=.13):
    """Punto de agarre para brazo robotico."""
    O = [disco(r, .03, "aluminio", 28), disco(r * .62, .05, "pintura_negra", 24), poner(torno("p", [(r * .06, .05), (r * .06, r * 1.35), (r * .14, r * 1.45), (r * .14, r * 1.6), (0, r * 1.65)], "titanio", 10, suave=30), Matrix())]
    O.append(repetir(bl((r * .10, r * .16, r * .5), "titanio", (r * .78, 0, .03 + r * .2), .004), [Rot(120 * i) for i in range(3)])); O.append(pern_circ(r * .86, .03, 6, r * .05, fase=30)); return poner(O, M)

# =============================================================== CAPSULAS ===============================================================
@P.pieza("capsula_mono")
def capsula_mono():
    D, L = medidas("capsula_mono"); R = D / 2; C = [(.930, .205), (.415, 1.42)]; inc = math.degrees(math.atan((.930 - .415) / (1.42 - .205))); K = lambda a, z, f=0.0: mc(interp(C, z), a, z, inc, f); r = random.Random(3); O = []; eng = []
    # escudo ya usado y aro de cierre
    O.append(torno("e", [(0, 0), (.2, .007), (.4, .028), (.6, .064), (.78, .108), (.90, .145), (R - .008, .160), (R, .172), (R, .190), (.930, .206)], ["ablativo_quemado"] * 6 + ["titanio", "titanio", "hollin"], 64, suave=40)); O.append(pern_cil(R - .001, .181, 36, .006))
    O.append(torno("c", C, "hollin", 64)); F = [(.215, .405, 20, -9), (.405, .80, 20, -9), (.80, 1.12, 20, -9), (1.12, 1.41, 20, -9)]; esc = {(1, i) for i in (19, 0, 1)} | {(2, i) for i in (19, 0, 1)}; ven = {(k, i) for k in (2, 3) for i in (14, 15, 16)}
    raros = {(0, i): r.choice(("inconel", "aluminio_negro", "inconel")) for i in range(20)}; raros.update({(1, 11): "pintura_gris_osc", (2, 7): "inconel", (3, 4): "pintura_gris_osc", (1, 17): "inconel", (1, 14): "inconel"})
    O += revestir(C, F, .007, "aluminio_negro", .5, 2, .003, .003, esc | ven, raros, .004)
    for k, (z0, z1, n, fase) in enumerate(F):   # corrugado de las tejas
        if k == 0: continue
        Ms = [Rot(18 * i + (j - 2) * 3.1) for i in range(20) for j in range(5) if (k, i) not in esc | ven]; O.append(repetir(nervio(C, z0 + .028, z1 - .028, .017, .007, "aluminio_negro", .009), Ms, 20))
        O.append(pern([mc(interp(C, z), 18 * i + d, z, inc, .010) for i in range(20) for d in (-7.6, 7.6) for z in (z0 + .016, z1 - .016) if (k, i) not in esc | ven], .0042, mt="titanio"))
    # escotilla lateral con corona de pernos
    O.append(losa(tramo(C, .412, 1.113), -26.7, 26.7, .014, "aluminio_negro", 12, .004, .002)); O.append(losa(tramo(C, .455, 1.07), -23.6, 23.6, .006, "titanio", 12, .003, .016)); O.append(losa(tramo(C, .475, 1.05), -22.4, 22.4, .008, "librea", 12, .004, .018))
    q = [(a, z) for a in [-25.1 + 50.2 * i / 13 for i in range(14)] for z in (.434, 1.092)] + [(s * 25.1, .434 + .658 * j / 13) for j in range(1, 13) for s in (-1, 1)]; O.append(pern([K(a, z, .016) for a, z in q], .008))
    O += asa(.17, .035, .008, "aluminio", K(-14, .74, .026) @ Rot(90)); O += [disco(.040, .012, "aluminio", 20, M=K(9, .80, .025)), bl((.13, .022, .014), "aluminio_negro", (.035, 0, .0185), .004, K(9, .80, .025) @ Rot(-30)), bl((.085, .055, .03), "pintura_roja", M=K(11, .58, .036), b=.005), disco(.014, .03, "titanio", 10, M=K(11, .58, .05))]
    # ventanilla trapezoidal con marco quemado
    O.append(losa(tramo(C, .806, 1.408), -116.7, -63.3, .009, "aluminio_negro", 12, .003, .003)); O += ventana(.27, .33, .03, K(-90, 1.09, .010), "inconel", b=.045, g=.035, hund=.025, k=-.22, n=22, fondo=.045); O.append(pern([K(a, z, .012) for a in (-114.5, -102, -78, -65.5) for z in (.825, 1.39)] + [K(a, z, .012) for a in (-114.5, -65.5) for z in (.94, 1.06, 1.18, 1.29)], .005))
    # torre cilindrica: tejas de berilio, aro y bote de antena
    rc = .415; O.append(torno("t", [(rc, 1.40), (rc, 1.80)], "hollin", 48)); Cc = [(rc, 1.40), (rc, 1.81)]; O.append(torno("a", [(rc, 1.405), (rc + .022, 1.410), (rc + .022, 1.432), (rc, 1.438)], "inconel", 48, suave=30))
    O += revestir(Cc, [(1.44, 1.79, 12, 0)], .008, "aluminio_negro", .9, 3, .003, .002, (), {(0, 3): "inconel", (0, 8): "pintura_gris_osc"}); O.append(repetir(nervio(Cc, 1.465, 1.765, .018, .007, "aluminio_negro", .009), [Rot(30 * i + 15 + (j - 2) * 4.6) for i in range(12) for j in range(5) if i % 3 != 2 or j in (0, 4)], 20)); O.append(pern([mc(rc + .009, 30 * i + d, z) for i in range(12) for d in (3, 27) for z in (1.458, 1.772)], .0045))
    O.append(torno("b", [(rc, 1.79), (rc + .018, 1.795), (rc + .018, 1.825), (.345, 1.875), (.300, 1.895), (.290, 1.91), (.290, 2.062), (.300, 2.068), (.300, L - .006), (.294, L), (0, L)], ["inconel", "inconel", "librea", "librea", "aluminio", "librea", "aluminio", "aluminio", "aluminio", "aluminio"], 48, suave=30, mascaras=[0, 0, 0, 0, 0, 0, 1, 1, 1, 0, 0]))
    O += [pern_circ(.270, L, 12, .007), pern_cil(.300, 2.083, 16, .005, fase=8), rem_cil(.2905, 1.925, 24, .0035), repetir(bl((.05, .012, .10), "aluminio", (.300, 0, 1.985), .004), [Rot(90 * i + 45) for i in range(4)])]
    for a in (35, 215): O += [poner(torno("s", [(.036, -.02), (.036, .03), (.024, .055), (0, .06)], "pintura_blanca", 16, suave=35), mc(.375, a, 1.850, 40)), poner(disco(.016, .004, "vidrio_oscuro", 12, 0, .058), mc(.375, a, 1.850, 40))]   # sensores de horizonte
    # maniobra: 4 de cabeceo y guinada arriba, 4 de alabeo abajo
    for i, a in enumerate((0, 90, 180, 270)): o, e = boca_rcs(mc(rc + .006, a + 75, 1.615), .024, placa_=(.095, .095)); O += o; eng.append((f"tob{i}", *e))
    for i, a in enumerate((50, 140, 230, 320)):
        s = 1 if i % 2 else -1; B_ = K(a, .50, .006); O.append(bl((.15, .10, .030), "inconel", M=B_ @ Tr(0, 0, .006), b=.010)); o, e = boca_rcs(B_ @ Tr(s * .055, 0, .020), .018, (0, s * 62), sal=.012); O += o; eng.append((f"tob{i+4}", *e))
    # detalles: periscopio, respiradero, umbilical, cinta de liberacion
    O += [losa(tramo(C, .52, .70), 205, 217, .010, "pintura_gris_osc", 4, .004, .010), poner(torno("v", [(.030, 0), (.030, .035), (.022, .042), (.022, .02), (0, .02)], ["inconel", "inconel", "hollin", "hollin"], 16, suave=30), K(150, .62, .008)), bl((.16, .11, .022), "pintura_gris_osc", M=K(180, .32, .012), b=.006)] + [c for i in range(3) for c in conector(.017, "aluminio_oro" if i != 1 else "plastico_rojo", K(180, .32, .023) @ Tr(-.045 + .045 * i))]
    O += [cap_calc("peligro", C, -14, .935, .045, 0, .028), cap_calc("retirar", C, 11, .665, .035, 0, .028), cap_calc("hollin_1", C, -58, .52, .30, 0, .012), cap_calc("hollin_0", C, 95, .47, .26, 20, .012), calc("serie_3", .2905, -60, 1.985, .055), cap_calc("quemadura_1", C, -128, .95, .20, 0, .012), cap_calc("rasponazo_2", C, 3, .52, .07, 0, .028)]
    O += [cinta(.16, .035, "mli_ambar", K(158, .95, .018) @ Rot(20), sem=3), cinta(.12, .045, "cinta_plata", K(118, 1.22, .017) @ Rot(-70), sem=5)]
    return [armar("capsula_mono", O, pila(L, *eng), extra=dict(borde=.172), ao=.28)]

@P.pieza("capsula_trio")
def capsula_trio():
    D, L = medidas("capsula_trio"); R = D / 2; C = [(1.965, .43), (.655, 2.46)]; inc = math.degrees(math.atan((1.965 - .655) / 2.03)); K = lambda a, z, f=0.0: mc(interp(C, z), a, z, inc, f); r = random.Random(11); O = []; eng = []; g = .016
    O.append(torno("e", [(0, 0), (.4, .012), (.8, .05), (1.2, .112), (1.55, .19), (1.8, .26), (1.92, .30), (1.985, .345), (R, .385), (R - .005, .415), (1.965, .432)], ["ablativo_quemado"] * 8 + ["titanio"] * 2, 96, suave=45)); O.append(repetir(disco(.055, .006, "ablativo", 16, .002), [Matrix.Translation(pol(1.25, a, .112 + .0)) @ Rot(180, "X") for a in (30, 90, 150, 210, 270, 330)]))
    O.append(torno("c", C, "pintura_gris_osc", 96)); F = [(.435, .80, 24, 0), (.80, 1.32, 24, 0), (1.32, 1.85, 24, 0), (1.85, 2.45, 12, 0)]
    # losetas oscuras en la fila de abajo; pintura arriba; huecos para escotilla y ventanas
    esc = {(k, i) for k in (1, 2) for i in (23, 0)}; lado = {(2, i) for i in (2, 21)}; raros = {(0, i): "losetas" for i in range(24)}; raros.update({(0, 3): "losetas_blancas", (0, 9): "pintura_gris_osc", (0, 14): "losetas_blancas", (0, 17): "ablativo_quemado", (0, 18): "ablativo_quemado", (0, 19): "ablativo_quemado", (1, 18): "ablativo_quemado", (1, 17): "pintura_gris", (1, 7): "pintura_crema", (2, 12): "pintura_gris"})
    O += revestir(C, F, g, "librea", .45, 4, .005, .002, esc, raros, .007); O.append(pern([K(15 * i + d, z, g + .002) for k, z0, z1 in ((1, .80, 1.32), (2, 1.32, 1.85)) for i in range(24) if (k, i) not in esc for d in (1.6, 13.4) for z in (z0 + .035, z1 - .035)], .010, mt="aluminio_negro")); O.append(pern([K(30 * i + d, z, g + .002) for i in range(12) for d in (2.5, 15, 27.5) for z in (1.89, 2.41)], .010, mt="aluminio_negro"))
    # escotilla lateral (+X) con ojo de buey
    O.append(losa(tramo(C, .815, 1.838), -14.7, 14.7, .012, "aluminio", 10, .004, .002)); O += escotilla(.62, .96, .10, K(0, 1.315, .012), "librea", .030, .05, -.22, .105, 30, lado=1); O += [cap_calc("empujar", C, -4.5, 1.02, .05, 0, .050)]
    for s in (-1, 1):
        O += asa(.62, .055, .013, "pintura_amarilla", K(s * 19.5, 1.33, g) @ Rot(90), n=1); O += ventana(.30, .26, .05, K(s * 37.5, 1.60, g), "inconel", b=.045, g=.030, k=0, n=18, fondo=.05); O += ventana(.17, .34, .04, K(s * 15, 2.14, g), "inconel", b=.038, g=.028, k=-.30, n=16, fondo=.05)
    # maniobra: 4 racimos de 2 + 4 arriba
    n = 0
    for a in (52, 128, 232, 308):
        O.append(losa(tramo(C, .90, 1.18), a - 5.2, a + 5.2, .016, "inconel", 4, .006, g))
        for s in (-1, 1): o, e = boca_rcs(K(a + s * 2.4, 1.04, g + .014), .050, (s * 0 + 18, s * 10), "niobio", sal=.03); O += o; eng.append((f"tob{n}", *e)); n += 1
    # compartimento de paracaidas y tunel de acople
    ct = [(.655, 2.46), (.640, 3.02)]; O.append(torno("p", [(.655, 2.45), (.690, 2.46), (.690, 2.50), (.640, 2.515), (.625, 3.00), (.60, 3.04), (.50, 3.05)], ["aluminio", "aluminio", "aluminio", "imprimacion", "aluminio", "pintura_gris"], 64, suave=30)); O += revestir([(.6385, 2.52), (.6255, 2.995)], [(2.52, 2.995, 6, 15)], .014, "librea", 1.6, 8, .005, 0, (), {(0, 4): "pintura_gris"})
    O.append(pern([mc(q_, 15 + 60 * i + d, z) for i in range(6) for d in (3.5, 17, 30, 43, 56.5) for z, q_ in ((2.548, .651), (2.965, .6395))], .008)); O.append(torno("t", [(.50, 3.04), (.50, 3.20), (.55, 3.215), (.55, L - .02), (.545, L), (.40, L), (.40, L - .09), (0, L - .09)], ["mli_ambar", "aluminio", "aluminio", "aluminio", "aluminio", "goma", "pintura_gris"], 64, suave=30)); O += [toro("j", .47, .010, "goma_roja", L, 48, 8), pern_circ(.515, L, 24, .008), repetir(bl((.062, .05, .06), "titanio", (.527, 0, 3.17), .008), [Rot(30 * i) for i in range(12)])]
    O += [bl((.264, .05, .05), "aluminio_negro", (0, 0, L - .055), .01), toro("v", .13, .012, "aluminio", L - .035, 24, 8), disco(.03, .063, "titanio", 12, z=L - .09)]
    for i in range(4): o, e = boca_rcs(mc(.63, 45 + 90 * i, 3.10, 0), .030, (0, 0), "niobio", (.11, .11), sal=.02); O += [bl((.14, .13, .12), "aluminio", M=mc(.56, 45 + 90 * i, 3.10), b=.01)] + o; eng.append((f"tob{n}", *e)); n += 1
    # agarraderas, umbilical, antenas de parche, respiradero de vapor, correa de recuperacion
    for a in (60, 120, 180, 240, 300): O += asa(.26, .045, .010, "aluminio", K(a, 2.12, g))
    O += [losa(tramo(C, .84, 1.27), 172, 188, .06, "pintura_gris_osc", 5, .03, 0)] + [c for i in range(6) for c in conector(.032, "aluminio_oro" if i != 4 else "plastico_rojo", K(176 + 4 * (i % 3), .97 + .15 * (i // 3), .060))]
    for a in (82.5, 172.5, 277.5): O += [disco(.085, .010, "plastico_blanco", 24, M=K(a, 1.58, g)), disco(.035, .014, "cobre", 16, M=K(a, 1.58, g))]
    O += [poner(torno("v", [(.045, 0), (.045, .03), (.034, .034), (.034, .012), (0, .012)], ["inconel", "inconel", "inconel", "hollin"], 18, suave=30), K(97.5, 1.05, g)), tubo("c", [K(200, 2.40, .03).to_translation(), K(203, 2.1, .035).to_translation(), K(207, 1.5, .035).to_translation(), K(210, .86, .035).to_translation()], .014, "kevlar", 6), poner(torno("l", [(.05, 0), (.05, .03), (.035, .05), (0, .055)], ["aluminio", "aluminio", "espejo"], 16, suave=40), K(-26, 1.95, g))]
    # huellas de la reentrada
    O += [cap_calc("hollin_0", C, 262, 1.10, .60, 0, .021), cap_calc("hollin_1", C, 285, .98, .55, 0, .021), cap_calc("negro_chorreado_1", C, 37.5, 1.30, .40, 180, .021), cap_calc("negro_chorreado_0", C, -37.5, 1.30, .36, 180, .021), cap_calc("quemadura_1", C, 246, 1.55, .5, 0, .021), cap_calc("polvo_gris", C, 142, 1.7, .4, 0, .021)]
    O += [cap_calc("no_pisar", C, 67.5, 1.40, .06, 0, .021), cap_calc("placa_general", C, 157, 1.42, .11, 0, .021), cap_calc("serie_1", C, -67, 1.72, .09, 0, .021), cap_calc("salida", C, 26, 1.02, .07, 0, .021), cinta(.30, .07, "mli_ambar", K(112, 1.62, .020) @ Rot(65), sem=2), cinta(.22, .08, "cinta_plata", K(217, 1.62, .020) @ Rot(5), sem=8)]
    return [armar("capsula_trio", O, pila(L, *eng), extra=dict(borde=.385), ao=.5)]

@P.pieza("capsula_siete")
def capsula_siete():
    D, L = medidas("capsula_siete"); R = D / 2; C = [(2.165, .44), (1.345, 3.50)]; inc = math.degrees(math.atan((2.165 - 1.345) / 3.06)); K = lambda a, z, f=0.0: mc(interp(C, z), a, z, inc, f); O = []; eng = []; g = .014
    O.append(torno("e", [(0, 0), (.45, .012), (.9, .05), (1.35, .115), (1.75, .195), (2.02, .262), (2.14, .31), (R, .37), (R, .42), (2.165, .442)], ["ablativo_quemado"] * 6 + ["losetas"] * 1 + ["titanio"] * 2, 96, suave=45)); O.append(torno("c", C, "pintura_gris_osc", 96))
    F = [(.445, 1.05, 16, 0), (1.05, 2.05, 16, 0), (2.05, 3.0, 16, 0), (3.0, 3.49, 8, 0)]; esc = {(1, 15), (1, 0), (2, 15), (2, 0)}
    raros = {(0, i): "ablativo_quemado" for i in (10, 11, 12)}; raros.update({(0, 5): "pintura_gris", (1, 6): "pintura_crema", (2, 10): "pintura_gris", (0, 2): "pintura_crema"})
    O += revestir(C, F, g, "librea", .35, 6, .005, .002, esc, raros, .006); O.append(pern([K(22.5 * i + d, z, g + .002) for k, z0, z1 in ((0, .445, 1.05), (1, 1.05, 2.05), (2, 2.05, 3.0)) for i in range(16) if (k, i) not in esc for d in (1.4, 21.1) for z in (z0 + .04, z1 - .04)], .010, mt="aluminio_cepillado"))
    # escotilla grande con ventana, y ventanas negras
    O.append(losa(tramo(C, 1.058, 2.992), -22.2, 22.2, g, "librea", 12, .005, .002)); O += escotilla(.98, 1.22, .20, K(0, 1.92, g), "librea", .035, .11, -.10, .0, 36, "aluminio", 1, True); O += ventana(.40, .34, .08, K(0, 2.26, g + .030), "pintura_negra", b=.05, g=.02, hund=.012, k=-.06, n=0, fondo=.0, junta=None)
    for a in (75, 105, 255, 285): O += ventana(.60, .78, .16, K(a, 2.42, g), "pintura_negra", b=.075, g=.022, hund=.012, k=-.10, n=28, fondo=.07, junta="hollin")
    # carenados de los motores de aborto (4), con dos toberas cada uno
    zs = [.66, .9, 1.25, 1.65, 2.05, 2.45, 2.75, 2.98]; W = [.40, .46, .47, .43, .37, .28, .19, .06]; H = [.205, .228, .225, .195, .150, .095, .050, .004]; n = 12
    S = [[(interp(C, z) - .02 + (h + .02) * max(0.0, math.sin(math.pi * i / n)) ** .62, -w * math.cos(math.pi * i / n), z) for i in range(n + 1)] for z, w, h in zip(zs, W, H)]
    base = [[(interp(C, .66) - .03 + .10 * math.sin(math.pi * i / n), -W[0] * .8 * math.cos(math.pi * i / n), .80) for i in range(n + 1)], S[0]]
    for q, a in enumerate((45, 135, 225, 315)):
        O += [poner(loft([list(s) for s in S], "librea", False, suave=50), Rot(a)), poner(loft(base, "inconel", False, suave=30), Rot(a))]; O.append(pern([mc(interp(C, z) + g, a + s * math.degrees(math.asin((w + .03) / (interp(C, z) + g))), z) for z, w in list(zip(zs, W))[:7] for s in (-1, 1)], .010, mt="aluminio_cepillado"))
        for j, s in enumerate((-1, 1)):
            t = 24; B_ = Rot(a) @ marco((interp(C, .66) + .105, s * .19, .655), (math.sin(gr(t)), s * .08, -math.cos(gr(t))), (0, 1, 0)); O += tobera(.045, .112, .24, "niobio", 20, 6, B_ @ Tr(0, 0, -.20)); eng.append((f"aborto{2*q+j}", tuple(B_ @ Vector((0, 0, .04))), qm(B_), .224))
        O.append(torno("l", [(.112, .0), (.150, .0), (.150, .012), (.112, .012)], "inconel", 20)); quitar(O.pop())
    # hombro, tapa y aro de acople
    O.append(torno("h", [(1.345, 3.50), (1.36, 3.505), (1.36, 3.54), (1.325, 3.55), (1.27, 3.74), (1.17, 3.95), (1.03, 4.13), (.88, 4.26), (.76, 4.32), (.70, 4.34), (.70, L - .02), (.695, L), (.55, L), (.55, L - .13), (0, L - .13)], ["aluminio", "aluminio", "aluminio", "librea", "librea", "librea", "librea", "librea", "aluminio", "aluminio", "aluminio", "aluminio", "goma", "pintura_gris"], 72, suave=30, mascaras=[0] * 4 + [0, 0, 0, 0, 1, 1, 1, 0, 0, 0, 0]))
    S2 = [(1.325, 3.55), (1.27, 3.74), (1.17, 3.95), (1.03, 4.13), (.88, 4.26)]; O.append(repetir(nervio(S2, 3.56, 4.25, .02, .006, "aluminio_cepillado"), [Rot(45 * i + 22.5) for i in range(8)], 20)); O += [pern_circ(.655, L, 24, .010), toro("j", .60, .014, "goma_roja", L, 56, 8), repetir(bl((.07, .07, .09), "titanio", (.715, 0, 4.40), .010), [Rot(30 * i + 15) for i in range(12)]), disco(.34, .03, "aluminio", 32, z=L - .13), bl((.406, .06, .06), "aluminio_negro", (0, 0, L - .07), .012), toro("v", .20, .016, "aluminio", L - .05, 28, 8)]
    # maniobra: racimos de 3 arriba de cada carenado
    n = 0
    for a in (60, 120, 240, 300):
        O.append(losa(tramo(C, 3.08, 3.36), a - 6, a + 6, .020, "inconel", 4, .008, g))
        for s, t in ((-1, 0), (1, 0), (0, 1)): o, e = boca_rcs(K(a + s * 3.1, 3.17 + .11 * t, g + .018), .042, (0 if t else 14, s * 24), "niobio", sal=.028); O += o; eng.append((f"tob{n}", *e)); n += 1
    # umbilical, agarraderas, camaras y antenas
    O += [losa(tramo(C, .52, .98), 174, 186, .05, "pintura_gris_osc", 5, .025, 0)] + [c for i in range(6) for c in conector(.036, "aluminio_oro" if i != 2 else "plastico_naranja", K(177 + 3 * (i % 3), .67 + .16 * (i // 3), .050))]
    for s in (-1, 1): O += asa(.9, .055, .013, "aluminio", K(s * 18.6, 1.85, g) @ Rot(90), n=2)
    O += [poner(torno("c", [(.05, -.02), (.05, .06), (.036, .07), (.036, .05), (0, .05)], ["aluminio", "aluminio", "aluminio", "vidrio_oscuro"], 16, suave=30), K(12, 3.2, g) @ Rot(-20, "X")), disco(.09, .012, "plastico_blanco", 24, M=K(-12, 3.24, g)), disco(.09, .012, "plastico_blanco", 24, M=K(180, 3.2, g))]
    O += [cap_calc("hollin_0", C, 250, .85, .8, 0, .020), cap_calc("hollin_1", C, 290, .80, .7, 0, .020), cap_calc("negro_chorreado_1", C, 285, 2.95, .5, 180, .020), cap_calc("negro_chorreado_0", C, 255, 2.95, .45, 180, .020), cap_calc("quemadura_1", C, 200, 1.35, .6, 0, .020), cap_calc("quemadura_0", C, 338, .75, .30, 0, .020)]
    O += [cap_calc("explosivo", C, 64, .82, .16, 0, .020), cap_calc("explosivo", C, -64, .82, .16, 0, .020), cap_calc("no_pisar", C, -27, 1.12, .07, 0, .020), cap_calc("placa_general", C, 27, 1.16, .12, 0, .020), cap_calc("serie_5", C, -78, 1.55, .11, 0, .020), cinta(.34, .08, "cinta_plata", K(120, 1.30, .018) @ Rot(80), sem=5), cinta(.26, .07, "mli_ambar", K(-90, 1.25, .018) @ Rot(-15), sem=6)]
    return [armar("capsula_siete", O, pila(L, *eng), extra=dict(borde=.37), ao=.55)]

# =========================================================== NAVE GIGANTE Y MODULO LUNAR ===========================================================
def ojiva(R, z0, H, n=30):
    """Proa de radio R desde z0 hasta z0+H: arranca tangente al cilindro y termina en punta redondeada."""
    t = [1 - (1 - i / n) ** 1.7 for i in range(n + 1)]; return [(R * max(0.0, 1 - q * q) ** .72, z0 + H * q) for q in t]

@P.pieza("cabina_nave")
def cabina_nave():
    D, L = medidas("cabina_nave"); R = D / 2; zb = 4.6; C = [(R, 0), (R, 1.8), (R, zb)] + ojiva(R, zb, L - zb)[1:]; f = lambda z: min(1, max(0, z / L)); O = []; r = random.Random(9); nz = lambda z: math.degrees(math.atan2(interp(C, z - .15) - interp(C, z + .15), .30)); K = lambda a, z, fu=0.0: mc(interp(C, z), a, z, nz(z), fu)
    O.append(lin(torno("c", C, "librea_inox", 96, suave=60))); O.append(torno("i", [(R - .0006, .0), (R - .10, .0), (R - .10, .5)], "inox_usado", 96)); O.append(zc(torno("m", [(0, 1.25), (1.6, 1.12), (3.0, .72), (R - .085, .085)][::1], "inox_usado", 96, suave=60), 0)); O[-1].data.flip_normals()
    O += [zc(torno("j", [(R - .03, .02), (R - .001, .02), (R - .001, .10), (R - .03, .10)], "inox_usado", 96, suave=30), 0), zc(pern([Rot(5 * i) @ Tr(R - .06, 0, .0) @ Rot(180, "X") for i in range(72)], .018), 0)]
    zr = [1.83, 3.66, 5.49, 7.32, 9.0, 10.6, 12.1, 13.5, 14.8, 15.9]   # anillos soldados
    for z in zr: q = interp(C, z); O.append(zc(torno("w", [(q + .001, z - .035), (q + .007, z - .02), (q + .009, z), (interp(C, z + .02) + .007, z + .02), (interp(C, z + .035) + .001, z + .035)], "inox_pulido", 96, suave=50), f(z)))
    for k, z in enumerate([0] + zr[:-1]):
        z1 = zr[k]; n = 3
        for i in range(n): a = 20 + 120 * i / 2 * 1.0 + (k % 2) * 28 - (k % 3) * 9; O.append(lin(poner(nervio(C, z + .04, z1 - .04, .05, .006, "inox_pulido", .001, .5), Rot(a))))
    # escudo de losetas del lado -Y con borde dentado, pano reparado y losetas cambiadas
    PL = [(q, z) for q, z in C if z < 15.6]; PL = tramo(C, 0.02, 15.55); O.append(lin(losa(PL, -178, -2, .055, "losetas", 56, .02, .004))); O.append(lin(torno("n", [(interp(C, z) + .057, z) for z in (15.50, 15.8, 16.1)] + [(q + .055, z + .012) for q, z in C if 16.2 < z < L - .02] + [(0, L + .045)], "losetas", 48, suave=60, ang=(math.pi, TAU))))
    h = .30
    for k in range(1, 50):
        z = .02 + h * k
        if z > 15.2: break
        for s, a0 in ((0, -2), (1, -178)):
            if r.random() < .55: w = math.degrees(h * r.choice((1, 1, 2)) / interp(C, z)); q = losa(tramo(C, z, z + h * .97), a0 if s == 0 else a0 - w, a0 + w if s == 0 else a0, .052, "losetas", 2, .02, .004); O.append(zc(q, f(z)))
    for k in range(44): z = r.uniform(.4, 14.5); a = r.uniform(-172, -8); w = math.degrees(.30 / interp(C, z)); O.append(zc(losa(tramo(C, z, z + .29), a, a + w, .0035 + .0001 * k, r.choice(("pintura_gris_osc", "pintura_gris", "hollin", "losetas_blancas", "ablativo_quemado", "pintura_gris_osc")), 2, .002, .060), f(z)))
    # gran ventanal panoramico del lado +Y: costillas, panos y zocalo
    zv = [8.05, 9.35, 10.65, 11.9, 13.05]; aw = [(46, 134), (46, 134), (49, 131), (54, 126)]; O.append(zc(losa(tramo(C, 7.82, 13.28), 42.5, 137.5, .07, "pintura_negra", 24, .05, .0), f(10.5)))
    for j in range(4):
        n = (9, 9, 8, 6)[j]; a0, a1 = aw[j]; da = (a1 - a0) / n
        for i in range(n): O.append(zc(losa(tramo(C, zv[j] + .05, zv[j + 1] - .05), a0 + da * i + .55, a0 + da * (i + 1) - .55, .02, "vidrio_oscuro" if (i, j) not in ((2, 1), (6, 2)) else "vidrio_edificio", 3, .008, .068), f(10.5)))
        for i in range(n + 1): O.append(zc(poner(nervio(C, zv[j], zv[j + 1], .10 if i in (0, n) else .065, .05, "librea_inox", .069, .6), Rot(a0 + da * i)), f(10.5)))
    for j, z in enumerate(zv): a0, a1 = aw[min(j, 3)] if j < 4 else aw[3]; a0, a1 = (min(a0, aw[j - 1][0]), max(a1, aw[j - 1][1])) if j else (a0, a1); O.append(zc(losa(tramo(C, z - .05, z + .05), a0 - .8, a1 + .8, .055, "librea_inox", 20, .015, .068), f(10.5)))
    O.append(zc(pern([K(a, z, .072) for z in (7.9, 13.2) for a in range(45, 136, 5)], .022), f(10.5)))
    # ojos de buey por cubierta, puerta de carga de tripulacion, plataforma y barandas
    for z, A in ((3.1, (14, 26, 150, 162)), (5.75, (18, 34, 50, 130, 146, 162)), (7.15, (58, 74, 90, 106, 122))):
        for a in A: O += ventana_red(.24, "inox_usado", "vidrio_oscuro", 16, .05, K(a, z, .012))
    O.append(zc(losa(tramo(C, .55, 3.35), 72, 108, .035, "inox_usado", 12, .02, .002), f(2))); O.append(zc(losa(tramo(C, .70, 3.20), 75, 105, .035, "librea_inox", 12, .015, .030), f(2))); O += [zc(q, f(2)) for q in ventana_red(.30, "inox_usado", "vidrio_oscuro", 16, .06, K(84, 2.35, .062)) + ventana_red(.30, "inox_usado", "vidrio_oscuro", 16, .06, K(96, 2.35, .062))]
    O += [zc(q, f(2)) for s in (-1, 1) for q in asa(1.6, .10, .022, "pintura_amarilla", K(90 + s * 21, 1.9, .012) @ Rot(90), n=2)]; O += [zc(bl((1.5, .10, .10), "pintura_amarilla", M=K(90, 3.62, .05), b=.02), f(2)), zc(bl((.9, .045, .24), "chapa_diamante", M=K(90, .47, .09), b=.008), f(2)), zc(repetir(bl((.03, .13, .17), "pintura_amarilla", b=.005), [K(90, .47, .055) @ Tr(s * .34, -.08) for s in (-1, 1)]), f(2))]
    # argollas de izaje, antenas, venteos y puertos frios
    for a in (30, 150): O += [zc(poner(torno("g", [(.20, -.02), (.20, .05), (.15, .08), (.11, .08), (.11, .02), (0, .02)], ["inox_usado"] * 3 + ["hollin"] * 2, 28, suave=30), K(a, 14.3, .0)), f(14.3))]
    for a in (8, 172): O += [zc(q, f(6.6)) for q in (bl((.55, .85, .05), "plastico_blanco", M=K(a, 6.5, .02), b=.02), bl((.38, .30, .05), "plastico_blanco", M=K(a, 5.0, .02), b=.02))]
    for a in (16, 164): O += [zc(q, f(1.0)) for i in range(3) for q in boca_rcs(K(a + 4 * i - 4, 1.0, .0), .065, (0, 0), "inox_usado", (.24, .24), .03)[0]]
    O += [zc(cap_calc("negro_chorreado_0", C, 30, 13.75, .9, 180, .006), f(14)), zc(cap_calc("hollin_1", C, 12, 2.6, 1.6, 0, .006), f(2.6)), zc(cap_calc("quemadura_1", C, 166, 9.6, 1.2, 0, .012), f(9.6)), zc(cap_calc("salida", C, 66, 1.3, .22, 0, .008), f(2)), zc(cap_calc("izar", C, 30, 14.85, .16, 0, .008), f(14.6)), zc(cap_calc("serie_7", C, 114, 1.3, .20, 0, .008), f(2)), zc(cap_calc("rasponazo_0", C, 60, 4.4, .6, 0, .006), f(4.4))]
    O += [zc(losa(tramo(C, 4.0, 4.75), 116, 126, .006, "inox_pulido", 4, .003, .001), f(4.4)), zc(rem_cil(R + .006, 4.05, 12, .012, "inox_usado", 116.5, 125.5), f(4.4)), zc(rem_cil(R + .006, 4.70, 12, .012, "inox_usado", 116.5, 125.5), f(4.4))]
    return [armar("cabina_nave", O, pila(L), f, L, ao=1.2)]

def casco_convexo(pts, mt, suave=20, mats=None):
    """Poliedro facetado: envolvente convexa de los puntos. mats(normal, centro) -> material por cara."""
    bm = bmesh.new()
    for p in pts: bm.verts.new(p)
    r = bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bmesh.ops.dissolve_limit(bm, angle_limit=gr(1), verts=bm.verts, edges=bm.edges); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.verts.ensure_lookup_table(); bm.verts.index_update()
    vs = [v.co.copy() for v in bm.verts]; fs = [tuple(v.index for v in f.verts) for f in bm.faces]; mt = [mats(f.normal.copy(), f.calc_center_median()) for f in bm.faces] if mats else mt; bm.free(); return obj("poliedro", vs, fs, mt, suave=suave)
def en_cara(pts, sube=(0, 0, 1)):
    """Marco en el centro de un poligono 3D (normal por regla de la mano derecha) y contorno 2D en ese marco."""
    p = [Vector(q) for q in pts]; c = sum(p, Vector()) / len(p); n = (p[1] - p[0]).cross(p[2] - p[0]); M = marco(c, n, sube); I = M.inverted(); return M, [tuple((I @ q).xy) for q in p]
def encoger(C, k):
    c = sum((Vector(p) for p in C), Vector((0, 0))) / len(C); return [tuple(c + (Vector(p) - c) * k) for p in C]

@P.pieza("cabina_alunizaje")
def cabina_alunizaje():
    D, L = medidas("cabina_alunizaje"); R = D / 2; O = []; eng = []; r = random.Random(4)
    # plataforma octogonal envuelta en manta
    oc = [tuple(pol(R, 45 * i + 22.5).xy) for i in range(8)]; O.append(plancha(oc, .026, "aluminio", .004, 0)); O.append(plancha(encoger(oc, .985), .26, "hollin", 0, .026)); O.append(plancha(oc, .030, "aluminio_negro", .006, .286)); la = 2 * R * math.sin(gr(22.5))
    for i in range(8): O.append(caja_mli((la * .955, .252, .05), ("mli_oro", "mli_ambar", "mli_oro", "mli_negro", "mli_oro", "mli_ambar", "mli_oro", "mli_oro")[i], n=9, rho=.02, amp=.016, sem=i + 2, M=marco(pol(R * math.cos(gr(22.5)) - .022, 45 * i, .157), pol(1, 45 * i))))
    O.append(pern([Tr(*(Vector(oc[i]).lerp(Vector(oc[(i + 1) % 8]), t) * .975), .316) for i in range(8) for t in (.06, .28, .5, .72, .94)], .012)); O.append(torno("p", [(0, .318), (.62, .318), (.70, .322), (.70, .40), (.60, .46)], "titanio", 40, suave=30)); z0 = .318
    # cabina: frente facetado, cuerpo medio y compartimento trasero
    xf = 1.42; F_ = [(xf, y, z) for y in (-.46, .46) for z in (.42, 2.02)] + [(1.02, s * y, z) for s in (-1, 1) for y, z in ((1.16, .72), (1.16, 1.78), (.62, 2.36), (.62, .42))]
    def mf(n, c): return "aluminio_negro" if n.x > .95 else "pintura_gris" if n.x > .3 and c.z > 1 else "mli_negro" if n.x > .3 else "aluminio"
    O.append(casco_convexo(F_ + [(.98, s * y, z) for s in (-1, 1) for y, z in ((1.16, .72), (1.16, 1.78), (.62, 2.36), (.62, .42))], None, 15, mf))
    oct_ = [(1.13, .74), (1.13, 1.76), (.60, 2.33), (-.60, 2.33), (-1.13, 1.76), (-1.13, .74), (-.60, .42), (.60, .42)]
    def seccion(x, e=1.0, dz=0): return [(x, y * e, 1.37 + (z - 1.37) * e + dz) for y, z in oct_]
    O.append(casco_convexo(seccion(1.0) + seccion(-.45), None, 15, lambda n, c: "mli_plata" if n.z > .9 else "aluminio" if n.z > .2 else "mli_negro" if abs(n.y) > .9 else "mli_ambar"))
    for x in (.62, .15, -.32): c = seccion(x, 1.012); O.append(tubo("costilla", c, .016, "aluminio", 6, cerrado=True))
    for a, c in zip(oct_, oct_[1:] + oct_[:1]):   # chapas remachadas
        O.append(remaches([Matrix.Translation(Vector((x, a[0] * 1.004, 1.37 + (a[1] - 1.37) * 1.004))) @ marco((0, 0, 0), (0, a[0], a[1] - 1.37)) for x in [i * .09 - .40 for i in range(16)]], .007))
    O.append(caja_mli((.95, 1.55, 1.20), "mli_ambar", (-.95, 0, 1.08), n=9, rho=.08, amp=.028, sem=7)); O += [bl((.035, 1.40, 1.05), "aluminio", (-1.44, 0, 1.08), .008)] + [q for i in range(6) for q in caja_elec(.40, .28, .09, ("aluminio_negro", "aluminio", "pintura_blanca", "aluminio_negro", "aluminio_oro", "aluminio_negro")[i], 2, M=marco((-1.458, -.45 + .45 * (i % 3), .82 + .50 * (i // 3)), (-1, 0, 0)), raro=1 if i == 1 else None)]
    # tanques laterales asimetricos con carenado de manta
    for s, y, q in ((1, 1.42, .62), (-1, 1.36, .56)):
        O.append(poner(arrugar(torno("t", [(q * math.sin(gr(a)), -q * math.cos(gr(a)) * 1.0) for a in range(0, 181, 12)], "mli_oro" if s > 0 else "mli_negro", 28, suave=60), .020, .16, 3 + s), Tr(-.02, s * y, 1.12))); O.append(poner(torno("f", [(q * 1.01, -.03), (q * 1.035, -.02), (q * 1.035, .02), (q * 1.01, .03)], "aluminio", 28, suave=30), Tr(-.02, s * y, 1.12) @ Rot(90, "Y"))); O += [barra("p", (.30 * k, s * (y + .15), .78), (.55 * k, s * (y + .25), z0), .018, "aluminio", 8) for k in (-1, 1)]; O += cano([(.10, s * (y - .1), 1.12 + q), (.10, s * (y - .1), 1.95), (.10, s * .95, 2.02), (.10, s * .80, 2.02)], .018, "inox_usado")
    for s in (-1, 1): O += tanque_esf(.235, "titanio", Tr(-1.02, s * .56, 1.90) @ Rot(90, "Y"), 28); O += tanque_esf(.15, "inox_usado", Tr(-.62, s * .92, 2.08), 20) + [bl((.12, .09, .05), "aluminio", (-.450, s * .92, 2.08), .006)]; O.append(bl((.30, .30, .12), "aluminio", (-1.02, s * .56, 1.70), .02))
    # ventanas triangulares y escotilla frontal con porche
    for s in (-1, 1):
        a, b, c, d = (xf, s * .46, 2.02), (xf, s * .46, .42), (1.02, s * 1.16, .72), (1.02, s * 1.16, 1.78); T = [Vector(a).lerp(Vector(d), .10) + Vector((0, 0, -.10)), Vector(a).lerp(Vector(d), .92) + Vector((0, 0, -.05)), Vector(a).lerp(Vector(b), .50).lerp(Vector(c).lerp(Vector(d), .45), .30)]; T = T if s < 0 else T[::-1]; M, q = en_cara(T); n_ = M.to_3x3() @ Vector((0, 0, 1))
        if n_.x < 0: T = T[::-1]; M, q = en_cara(T)
        red = lambda k: [p for i in range(3) for p in ((Vector(encoger(q, k)[i]).lerp(Vector(encoger(q, k)[i - 1]), .14)).to_tuple(), (Vector(encoger(q, k)[i]).lerp(Vector(encoger(q, k)[(i + 1) % 3]), .14)).to_tuple())]
        O += [marco2d(red(1.0), red(.72), .07, "aluminio_negro", .006, -.03, M), marco2d(red(1.08), red(.96), .035, "goma", 0, -.03, M), plancha(red(.74), .006, "vidrio_oscuro", 0, .008, M), pern([M @ Tr(x, y, .040) for x, y in borde(red(.86), 15)], .009)]; O.append(marco2d(encoger(red(.60), 1.0), encoger(red(.585), 1.0), .001, "pintura_blanca", 0, .015, M))
    Fx = lambda y, z, d=0: marco((xf + d, y, z), X); O += escotilla(.74, .74, .06, Fx(0, .845), "pintura_gris", .035, .02, 0, 0, 24, lado=1); O += [marco2d(rect_red(.86, .66, .05), rect_red(.70, .50, .04), .02, "aluminio", .004, 0, Fx(0, 1.62)), caja_mli((.68, .48, .05), "mli_negro", n=6, amp=.01, sem=5, M=Fx(0, 1.62, .01)), bl((.30, .10, .045), "pintura_gris_osc", M=Fx(-.12, 1.30, .02), b=.008)]
    O += [bl((.66, .80, .030), "chapa_diamante", (xf + .33, 0, .375), .006)] + [tubo("b", [(xf + .02, s * .39, .39), (xf + .02, s * .39, .86), (xf + .60, s * .39, .86), (xf + .62, s * .39, .39)], .015, "pintura_amarilla", 8, curva=.10) for s in (-1, 1)] + [barra("b", (xf + .02, s * .39, .62), (xf + .61, s * .39, .62), .010, "pintura_amarilla", 6) for s in (-1, 1)]
    # techo: tunel de acople, radar de encuentro, antena orientable, balizas
    O += [torno("t", [(.50, 2.32), (.50, 2.36), (.445, 2.375), (.445, L - .03), (.42, L), (.33, L), (.33, L - .10), (0, L - .10)], ["aluminio", "aluminio", "aluminio", "aluminio", "aluminio", "goma", "pintura_gris"], 48, suave=30), pern_circ(.385, L, 16, .008), bl((.22, .05, .04), "aluminio_negro", (0, 0, L - .081), .008), bl((.42, .34, .10), "aluminio", (1.05, 0, 2.38), .02)]
    dp = lambda q, F, M, mt="pintura_blanca", n=36: [poner(torno("d", paraboloide(q, F, 0, 7), "pintura_gris", n, suave=60), M), poner(torno("d", [(a, z - .006) for a, z in paraboloide(q, F, 0, 7)][::-1], mt, n, suave=60), M), poner(torno("d", [(q, q * q / 4 / F - .006), (q + .006, q * q / 4 / F - .004), (q + .006, q * q / 4 / F + .004), (q, q * q / 4 / F)], "aluminio", n), M), poner(torno("d", [(.0, F * .92), (.03, F * .90), (.035, F * .98), (0, F)], "aluminio", 12, suave=40), M)] + [barra("d", M @ pol(q * .8, a, (q * .8) ** 2 / 4 / F), M @ Vector((0, 0, F * .94)), .005, "aluminio", 5) for a in (90, 210, 330)]
    Mr = marco((1.24, 0, 2.42), (.92, 0, .38)); O += dp(.29, .22, Mr); O += [poner(disco(.07, .10, "pintura_blanca", 16, z=-.10), Mr), tubo("y", [(1.12, -.15, 2.40), (1.15, -.225, 2.44), (1.17, -.09, 2.42)], .018, "aluminio", 8), tubo("y", [(1.12, .15, 2.40), (1.15, .225, 2.44), (1.17, .09, 2.42)], .018, "aluminio", 8)]
    Ms = marco((.30, -1.62, 2.28), (.45, -.45, .78)); O += dp(.31, .24, Ms); O += [tubo("b", [(.30, -.92, 1.95), (.30, -1.40, 2.05), (.29, -1.59, 2.22)], .026, "aluminio", 10, curva=.1), esf(.055, "aluminio_negro", (.29, -1.585, 2.235), 14)]
    for s, x in ((1, -.30), (-1, -.42)): O += [disco(.05, .10, "aluminio", 12, z=2.32, M=Tr(x, s * .52, 0)), barra("a", (x, s * .52, 2.40), (x - .05, s * .86, 2.74), .007, "aluminio_oro", 6)]
    O += [poner(torno("l", [(.05, 0), (.05, .06), (.04, .075), (.028, .075), (.028, .065), (0, .065)], ["aluminio"] * 4 + ["espejo"], 16, suave=30), Fx(.30, 1.98, -.02))]
    # racimos de maniobra en sus brazos
    n = 0
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        c = Vector((sx * 1.02 + .0, sy * 1.56, 1.76)); ra = Vector((.78 if sx > 0 else -.38, sy * 1.02, 1.62)); O += [barra("r", ra + Vector((0, 0, d)), c, .020, "aluminio", 8) for d in (.12, -.42)] + [barra("r", ra + Vector((-sx * .3, 0, -.1)), c, .016, "aluminio", 8), bl((.17, .17, .17), "pintura_gris", tuple(c), .03)]
        for d in ((0, 0, 1), (0, 0, -1), (sx, 0, 0), (0, sy, 0)): B_ = marco(c + Vector(d) * .085, d); O += tobera(.022, .062, .125, "niobio", 16, 5, B_ @ Tr(0, 0, .035)); eng.append((f"tob{n}", tuple(B_ @ Vector((0, 0, .16))), qm(B_), .124)); n += 1
        O.append(poner(plancha(rect_red(.52, .52, .10), .010, "inconel", .002), marco((c.x, c.y, .56), (sx * .12, sy * .30, 1)))); O += [barra("d", (c.x + a * .18, c.y - sy * .12, .598 - sx * a * .0216), (c.x + a * .14, c.y - sy * .30, z0), .008, "aluminio", 6) for a in (-1, 1)]
    # cableado, parches y calcomanias
    O += mazo([(.70, 1.10, .75), (.55, 1.20, .55), (.45, 1.28, .33)], .022, n=3, curva=.08) + mazo([(-.60, .84, .55), (-.75, 1.05, .45), (-.80, 1.10, .33)], .018, n=3, curva=.08)
    O += [cinta(.24, .07, "cinta_plata", marco((.40, -1.146, 1.25), (0, -1, 0)) @ Rot(15), sem=2), cinta(.30, .06, "mli_ambar", marco(pol(R * math.cos(gr(22.5)) + .012, -45, .18), pol(1, -45)) @ Rot(-10), sem=4), cinta(.22, .06, "cinta_plata", marco(pol(R * math.cos(gr(22.5)) + .012, 0, .13), pol(1, 0)) @ Rot(6), sem=6)]
    O += [calm("serie_0", Fx(.32, 1.30), .07), calm("no_pisar", marco((xf + .60, 0, .391), Z, (-1, 0, 0)), .05), calm("empujar", Fx(-.20, 1.02, .036), .035), calm("polvo_gris", marco((xf + .35, .05, .391), Z), .45), calm("polvo_gris", Fx(.05, .60, .036), .30), calm("inspeccion", Fx(-.33, 1.12), .035), calm("quemadura_0", marco((.60, 1.146, 1.45), (0, 1, 0)), .30)]
    return [armar("cabina_alunizaje", O, pila(L, *eng), ao=.5)]

# =========================================================== MODULOS HABITABLES ===========================================================
def fondo_modulo(R, z, s, boca=.72, prof=.70, mc_="mli_plata", mesc="librea", ventanilla=.13, sem=0):
    """Extremo de modulo dentro del faldon: cono presurizado con manta, aro de acople, escotilla redonda, cables y barandas. s=-1 abajo, 1 arriba."""
    O = [torno("f", [(R - .035, 0), (R - .16, 0), (R - .16, .05), (R - .045, .07), (R - .045, prof)], ["aluminio", "aluminio", "aluminio", "pintura_gris"], 64, suave=30)]; cono = [(R - .05, prof), (R - .22, prof * .86), (boca + .24, .20), (boca + .14, .13)]
    O.append(arrugar(torno("c", [cono[0]] + [(cono[1][0] + (cono[2][0] - cono[1][0]) * i / 5, cono[1][1] + (cono[2][1] - cono[1][1]) * i / 5) for i in range(6)] + [cono[3]], mc_, 48, suave=70), .014, .14, sem)); O.append(torno("a", [(boca + .16, .16), (boca + .16, .055), (boca + .12, .03), (boca + .05, .03), (boca + .05, .0), (boca - .04, .0), (boca - .06, .02), (boca - .06, .10), (0, .10)], ["aluminio", "aluminio", "aluminio", "aluminio", "aluminio_oro", "aluminio", "goma", "pintura_blanca"], 56, suave=30))
    O += [pern_circ(boca + .085, .03, 32, .010, abajo=True), pern_circ(boca + .005, .0, 16, .009, abajo=True, fase=11), repetir(bl((.10, .07, .05), "titanio", (boca + .10, 0, .012), .010), [Rot(90 * i + 45) for i in range(4)])]
    B_ = marco((0, 0, .10), (0, 0, -1)); O += [disco(boca * .80, .035, mesc, 40, .01, M=B_), disco(boca * .30, .05, "aluminio", 28, M=B_ @ Tr(0, 0, .03)), pern([B_ @ Rot(20 * i) @ Tr(boca * .74, 0, .035) for i in range(18)], .008)] + [repetir(bl((boca * .46, .05, .022), "aluminio", (boca * .53, 0, .045), .006), [B_ @ Rot(45 * i) for i in range(8)]), tubo("m", [B_ @ Vector((-.16, -.10, .07)), B_ @ Vector((-.16, -.10, .11)), B_ @ Vector((.16, -.10, .11)), B_ @ Vector((.16, -.10, .07))], .012, "pintura_amarilla", 8, curva=.03)]
    if ventanilla: O += ventana_red(ventanilla, "titanio", "vidrio_oscuro", 10, .02, B_ @ Tr(0, 0, .05))
    c0, c1 = cono[1], cono[2]; pc = lambda a, t, e=.02: marco((lambda q: q)(Vector((math.cos(gr(a)) * (c0[0] + (c1[0] - c0[0]) * t), math.sin(gr(a)) * (c0[0] + (c1[0] - c0[0]) * t), c0[1] + (c1[1] - c0[1]) * t))), (math.cos(gr(a)) * .5, math.sin(gr(a)) * .5, -.85)) @ Tr(0, 0, e)
    for a in (20, 110, 200, 290): O += asa(.42, .06, .014, "pintura_amarilla", pc(a, .55, .004), n=0)
    for a in (65, 245): O += caja_elec(.36, .26, .12, "pintura_blanca" if a < 90 else "aluminio_negro", 3, M=pc(a, .5), raro=1)
    for a in (150, 160, 335): O.append(tubo("w", [pc(a, t, .035).to_translation() for t in (.05, .3, .6, .95)], .016, "hollin" if a != 160 else "plastico_naranja", 6))
    O.append(cinta(.30, .09, "mli_ambar", pc(130, .4, .022) @ Rot(30), sem=sem + 1)); O.append(cinta(.24, .10, "cinta_plata", pc(310, .7, .022) @ Rot(-20), sem=sem + 2))
    O = plano(O); M = Tr(0, 0, z) if s < 0 else Tr(0, 0, z) @ Rot(180, "X"); poner(O, M); return O

def modulo(D, L, f, n=12, zs=None, seg=8, salta=(), raros=None, a=.15, junta="pintura_gris_osc", mt="librea", tornillo="aluminio_cepillado"):
    """Casco: dos aros al diametro exacto y paneles protectores entre ellos (radio exterior = D/2)."""
    R = D / 2; O = []; g = .022
    for z0, z1 in ((0, a), (L - a, L)): O.append(torno("a", [(R - .035, z0), (R - .004, z0), (R, z0 + .004), (R, z1 - .004), (R - .004, z1), (R - .035, z1)], "aluminio", 96, suave=30)); O.append(pern_cil(R - .002, (z0 + z1) / 2, 60, .011))
    C = [(R - g, a - .01), (R - g, L - a + .01)]; O.append(lin(torno("c", C, junta, 64))); zs = zs or [a, L * .36, L * .64, L - a]; h = 360 / n
    for k in range(len(zs) - 1):
        G = {}
        for i in range(n):
            if (k, i) not in salta: G.setdefault((raros or {}).get((k, i), mt), []).append(Rot(h * i))
        for m, Ms in G.items(): O.append(lin(repetir(losa([(R - g, zs[k] + .008), (R - g, zs[k + 1] - .008)], .25, h - .25, g, m, seg, .008), Ms, 30)))
        for z in (zs[k] + .05, zs[k + 1] - .05): O.append(zc(pern([mc(R - .001, h * i + d, z) for i in range(n) for d in (1.6, h * .35, h * .65, h - 1.6) if (k, i) not in salta], .009, mt=tornillo), f(z)))
    return O
@conjunto
def munon(R, a, z, r=.06, l=.20): return [poner(torno("m", [(r * 1.9, -.03), (r * 1.9, .03), (r * 1.2, .06), (r, .07), (r, l - .01), (r - .01, l), (0, l)], ["aluminio", "aluminio", "aluminio", "titanio", "titanio", "titanio"], 24, suave=30), mc(R, a, z))]
@conjunto
def caja_ext(R, a, z, w, h, d, mt="librea", con=2, M=None, sem=0):
    """Unidad exterior recambiable: caja sobre base, con asa, tornillos cautivos y cables al casco."""
    M = M or mc(R, a, z); O = [bl((w * 1.08, h * 1.06, .05), "aluminio", M=M @ Tr(0, 0, 0), b=.008), bl((w, h, d), mt, M=M @ Tr(0, 0, d / 2 + .02), b=.02), bl((w * .86, h * .86, .012), mt, M=M @ Tr(0, 0, d + .022), b=.004), pern_rect(w * .92, h * .92, 2, 2, .010, "titanio", d + .02, M)] + asa(w * .5, .05, .010, "pintura_amarilla", M @ Tr(0, h * .22, d + .026))
    for i in range(con): O += conector(.022, "aluminio_oro" if (i + sem) % 3 else "plastico_rojo", M @ Tr(-w * .3 + w * .6 * i / max(1, con - 1), -h / 2, d * .5) @ Rot(90, "X")); O.append(cable(M @ Vector((-w * .3 + w * .6 * i / max(1, con - 1), -h / 2 - .06, d * .5)), M.to_3x3() @ Vector((0, -1, 0)), M @ Vector((-w * .1 + w * .3 * i / max(1, con - 1), -h / 2 - .30, -.01)), M.to_3x3() @ Vector((0, .3, 1)), .012, "hollin", .6, 7))
    return O

@P.pieza("habitat")
def habitat():
    D, L = medidas("habitat"); R = D / 2; f = rampa(.75, L - .75); O = modulo(D, L, f, 12, raros={(0, 4): "pintura_crema", (2, 9): "pintura_crema", (1, 7): "pintura_gris"})
    O += [zc(q, 0) for q in fondo_modulo(R, 0, -1, sem=1)] + [zc(q, 1) for q in fondo_modulo(R, L, 1, sem=4)]
    for a, z in ((-45, 2.1), (-45, 4.9), (-15, 4.9), (135, 3.5), (165, 3.5)):   # ojos de buey con tapa abierta
        O += ventana_red(.24, "titanio", "vidrio_oscuro", 16, .055, mc(R, a, z)); M = mc(R, a, z) @ Tr(-.34, 0, .03) @ Rot(75, "Y") @ Tr(-.31, 0, 0); O += [disco(.30, .022, "aluminio", 32, M=M), disco(.22, .033, "pintura_gris", 28, z=.002, M=M), bl((.07, .16, .05), "aluminio", M=mc(R, a, z) @ Tr(-.33, 0, .02), b=.006)]
    for a, z, l in ((-28, 1.3, 1.0), (-28, 3.5, 1.4), (-28, 5.7, 1.0), (62, 2.4, 1.2), (62, 4.8, 1.2), (150, 1.6, 1.0), (262, 4.6, 1.4)): O += asa(l, .075, .016, "pintura_amarilla", mc(R, a, z) @ Rot(90), n=2)
    for a, z in ((5, 1.35), (5, 2.35), (-75, 3.3), (188, 2.6), (188, 4.4)): O += asa(.62, .075, .016, "pintura_amarilla", mc(R, a, z))
    O += caja_ext(R, 22, 2.0, .70, .80, .26, "librea", 3, sem=1) + caja_ext(R, 24, 4.4, .60, .60, .22, "pintura_gris", 2, sem=2) + caja_ext(R, 100, 5.4, .80, .60, .24, "librea", 2) + caja_ext(R, 262, 1.6, .60, .90, .25, "pintura_blanca", 2, sem=1)
    for a in (90, 270): O += munon(R, a, 1.0) + munon(R, a, L - 1.0)
    O += grampon(mc(R, -5, 3.6), .20)
    # radiadores de cuerpo, bandeja de cables, venteos, luces, antena
    for a0 in (203, 226): O.append(lin(losa([(R, .72), (R, L - .72)], a0, a0 + 20, .035, "pintura_blanca", 6, .012))); O.append(lin(repetir(nervio([(R + .035, .8), (R + .035, L - .8)], .8, L - .8, .05, .012, "pintura_blanca"), [Rot(a0 + 2.5 + 3 * i) for i in range(6)], 20)))
    O.append(lin(losa([(R, .35), (R, L - .35)], 44, 47.5, .05, "aluminio", 2, .015))); O += [zc(bl((.17, .10, .02), "aluminio_negro", M=mc(R + .05, 45.75, z), b=.004), f(z)) for z in (.9, 1.8, 2.7, 3.6, 4.5, 5.4, 6.1)]
    O += [tubo("t", [mc(R, 46, 2.0).to_translation() * 1.02, mc(R + .04, 36, 2.0).to_translation(), mc(R + .04, 33.5, 2.0).to_translation()], .02, "hollin", 6), poner(torno("v", [(.09, 0), (.09, .05), (.07, .055), (.07, .02), (0, .02)], ["titanio"] * 3 + ["hollin"], 20, suave=30), mc(R, 118, 2.2)), poner(torno("v", [(.09, 0), (.09, .05), (.07, .055), (.07, .02), (0, .02)], ["titanio"] * 3 + ["hollin"], 20, suave=30), mc(R, 118, 2.55))]
    for a, z in ((-60, 6.3), (75, .65)): O += [bl((.10, .10, .14), "aluminio", M=mc(R, a, z) @ Tr(0, 0, .06), b=.01), poner(torno("l", [(.08, 0), (.10, .10), (.085, .105), (.085, .09), (0, .08)], ["aluminio_negro"] * 3 + ["espejo"], 18, suave=35), mc(R, a, z) @ Tr(0, 0, .13) @ Rot(50, "X"))]
    O += [calc("no_pisar", R, 34, 3.3, .09), calc("placa_general", R, -58, 3.6, .14), calc("serie_9", R, -15, 5.75, .16), calc("negro_chorreado_0", R + .001, 118, 1.85, .55), calc("polvo_gris", R, 172, 2.2, .7), calc("salida", R, -45, 3.05, .10), cinta_cil(R, 75, 3.4, .55, .12, "cinta_plata", 80, sem=2), cinta_cil(R, -70, 1.2, .40, .10, "mli_ambar", 15, sem=5), losa([(R, 2.95), (R, 3.35)], 122, 134, .005, "aluminio", 4), rem_cil(R + .005, 3.0, 9, .007, "acero", 122.6, 133.4), rem_cil(R + .005, 3.3, 9, .007, "acero", 122.6, 133.4)]
    return [armar("habitat", O, pila(L), f, L, kmin=.5, ao=.7)]

@P.pieza("habitat_inflable")
def habitat_inflable():
    D, L = medidas("habitat_inflable"); R = D / 2; Ri = min(R * pieza_cat("habitat_inflable")["x"]["infla"], 2 * (R - .045) - .07); h = .42; f = rampa(h, L - h); O = []   # plegado, el motor dibuja el globo a media escala: entra justo dentro del paquete
    # nucleo rigido con la tela plegada alrededor
    for s, z in ((-1, 0), (1, L)): O += [zc(q, 0 if s < 0 else 1) for q in fondo_modulo(R, z, s, boca=.66, prof=.40, sem=2 + s)]; e = lambda q: z - s * q; O.append(zc(torno("a", sorted([(R - .05, e(0)), (R - .004, e(0)), (R, e(.004)), (R, e(.36)), (R - .02, e(.38)), (R - .10, e(.40))], key=lambda p: p[1]), "librea", 72, suave=30), 0 if s < 0 else 1)); O.append(zc(pern_cil(R - .002, e(.06), 36, .012), 0 if s < 0 else 1)); O.append(zc(pern_cil(R - .002, e(.32), 36, .012), 0 if s < 0 else 1))
    n = 22; m = 8; vs, fs = [], []; Z_ = [h - .06, h + .10, h + .45, L * .33, L * .5, L * .67, L - h - .45, L - h - .10, L - h + .06]; amp = [.0, .035, .045, .045, .045, .045, .045, .035, .0]; N = n * m
    for z, a, r0 in zip(Z_, amp, [R - .055, R - .02] + [R] * 5 + [R - .02, R - .055]):
        for i in range(N): t = i / m; u = t - math.floor(t); rr = r0 - a + a * (abs(math.sin(math.pi * u)) ** .6) * (1.0 + .12 * math.sin(i * 1.7 + z * 2)); an = TAU * (i + (.55 * m if a else 0) * (1 - abs(2 * u - 1)) * .5) / N; vs.append((rr * math.cos(an), rr * math.sin(an), z))
    for j in range(len(Z_) - 1):
        for i in range(N): fs.append((j * N + i, j * N + (i + 1) % N, (j + 1) * N + (i + 1) % N, (j + 1) * N + i))
    o = obj("tela", vs, fs, "tela_traje", suave=70); O.append(lin(o))
    for z in (L * .20, L * .35, L * .5, L * .65, L * .80): O.append(zc(torno("c", [(R - .010, z - .05), (R + .020, z - .045), (R + .020, z + .045), (R - .010, z + .05)], "kevlar", 72, suave=30), f(z))); O += [zc(bl((.05, .16, .12), "aluminio", M=Rot(a) @ Tr(R + .012, 0, z), b=.01), f(z)) for a in (20, 200)]
    O += [calc("no_abrir", R, -20, .20, .09), calc("alta_presion", R, 40, .20, .11), calc("retirar", R, -55, L - .20, .08), calc("placa_general", R, 5, L - .2, .13)]
    fija = armar("habitat_inflable", O, pila(L), f, L, kmin=.8, ao=.5)
    # globo inflado: tela acolchada entre cinchas
    nl, nm = 24, 4; N = nl * nm; zb = .425; q = [(R - .03, zb - .025), (R + .10, zb)]; cor = Ri - R - .10; ac = 1.05   # codo de cada extremo
    for i in range(1, 7): a = gr(90 * i / 6); q.append((R + .10 + cor * math.sin(a), zb + ac * (1 - math.cos(a)) ** .6))
    zc_ = [zb + ac + (L - 2 * (zb + ac)) * i / 6 for i in range(1, 6)]; q += [(Ri, z) for z in zc_]; q += [(a, L - b) for a, b in q[7::-1]]; A = []; vs, fs, uv = [], [], []; nz = len(q); arc = [0.0]
    sub = []   # dos subdivisiones por tramo entre cinchas horizontales
    for (r0, z0), (r1, z1) in zip(q, q[1:]): sub += [(r0, z0, 0), ((r0 + r1) / 2, (z0 + z1) / 2, 1)]
    sub.append((*q[-1], 0)); ns = len(sub)
    for i in range(1, ns): arc.append(arc[-1] + math.hypot(sub[i][0] - sub[i - 1][0], sub[i][1] - sub[i - 1][1]))
    for i, (r_, z, k) in enumerate(sub):
        g0 = min(1, (r_ - R) / .6) if r_ > R else 0; p, w = sub[max(0, i - 1)], sub[min(ns - 1, i + 1)]; t = Vector((w[0] - p[0], w[1] - p[1])).normalized()
        for j in range(N): u = (j % nm) / nm; b = g0 * (.060 * math.sin(math.pi * u) * (1.0 if k else .55) + (.025 if k else 0)) - .015 * g0; an = TAU * j / N; rr = r_ + t.y * b; vs.append((rr * math.cos(an), rr * math.sin(an), z - t.x * b))
    per = round(TAU * Ri)
    for i in range(ns - 1):
        for j in range(N): j2 = (j + 1) % N; fs.append((i * N + j, i * N + j2, (i + 1) * N + j2, (i + 1) * N + j)); uv.append(((per * j / N, arc[i]), (per * (j + 1) / N, arc[i]), (per * (j + 1) / N, arc[i + 1]), (per * j / N, arc[i + 1])))
    A.append(lin(obj("globo", vs, fs, "nylon_librea", uv, suave=70)))
    S = [Vector((a, b)) for a, b, k in sub]; W = .055; cu = []   # cinchas separadas segun la normal del perfil: arriba y abajo la tela queda casi horizontal
    for i in range(2, len(S) - 2): t = (S[i + 1] - S[i - 1]).normalized(); m = Vector((t.y, -t.x)); a, b = S[i] + m * .012, S[i] + m * .030; cu.append([(a.x, -W, a.y), (b.x, -W * .8, b.y), (b.x, W * .8, b.y), (a.x, W, a.y)])
    A.append(lin(repetir(loft(cu, "kevlar", False, suave=30), [Rot(360 * i / nl) for i in range(nl)], 30)))
    for i in range(3, len(q) - 3):   # las cinchas horizontales acompanan el abombado de la tela entre las verticales
        r_, z = q[i]; g0 = min(1, max(0, (r_ - R) / .6)); t = (Vector(q[i + 1]) - Vector(q[i - 1])).normalized(); m = Vector((t.y, -t.x)); p = Vector((r_, z)); o = torno("c", [tuple(p + t * a + m * b) for a, b in ((-.06, -.02), (-.055, .022), (.055, .022), (.06, -.02))], "kevlar", N, suave=30)
        for v in o.data.vertices: a = math.atan2(v.co.y, v.co.x); k = g0 * .034 * math.sin(math.pi * ((a / TAU * nl) % 1.0)); v.co += Vector((math.cos(a) * m.x * k, math.sin(a) * m.x * k, m.y * k))
        A.append(zc(o, f(z)))
    for a in (22.5 - 45, 142.5): O2 = ventana_red(.24, "aluminio", "vidrio_oscuro", 16, .035, mc(Ri + .022, a, L / 2)); A += O2 + [poner(torno("r", [(.31, -.10), (.46, -.06), (.44, .015), (.31, .035)], "tela_gris", 32, suave=50), mc(Ri + .022, a, L / 2))]
    for a in (-60, 45, 195): A += asa(1.0, .08, .016, "pintura_amarilla", mc(Ri + .020, a, L * .56) @ Rot(90), n=1)
    pa = lambda a, z, w, hh, mt, g, s_: zc(cinta_cil(Ri + .050, a, z, w, hh, mt, g, .006, s_), f(z)); A += [pa(7.5, L * .43, .62, .42, "tela_gris", 6, 3), pa(-37.5, L * .57, .50, .16, "cinta_plata", -25, 5), pa(97.5, L * .42, .55, .5, "tela_traje", 10, 6), pa(217.5, L * .58, .45, .3, "tela_gris", -8, 8)]
    A += [zc(calc("no_tocar", Ri + .052, -7.5, L * .575, .16), f(L * .575)), zc(calc("polvo_gris", Ri + .052, 67.5, L * .42, .7), f(L * .42)), zc(calc("serie_9", Ri + .052, -52.5, L * .43, .20), f(L * .43)), zc(calc("polvo_gris", Ri + .052, 172.5, L * .43, .8), f(L * .43))]
    return [fija, armar("habitat_inflable__globo", A, [], f, L, kmin=.8, ao=1.2)]

@P.pieza("laboratorio")
def laboratorio():
    D, L = medidas("laboratorio"); R = D / 2; f = rampa(.75, L - .75); r = random.Random(6); vent = {(1, 0), (1, 11)}   # ventanal de observacion en +X
    O = modulo(D, L, f, 12, [.15, 1.9, 4.1, L - .15], raros={(0, 2): "pintura_crema", (2, 6): "pintura_gris", (1, 5): "pintura_crema"}, salta=vent); O += [zc(q, 0) for q in fondo_modulo(R, 0, -1, sem=3)] + [zc(q, 1) for q in fondo_modulo(R, L, 1, sem=7)]
    Q = lambda q, z=3.0: zc(q, f(z)); O.append(Q(losa([(R - .022, 1.908), (R - .022, 4.092)], -29.75, 29.75, .030, "librea", 14, .008))); O.append(lin(losa([(R - .022, 1.908), (R - .022, 4.092)], -29.75, 29.75, .022, "librea", 14, .008)))
    B_ = mc(R + .004, 0, 3.0); O += [Q(q) for q in ventana_red(.52, "titanio", "vidrio_oscuro", 28, .10, B_) + [poner(torno("t", [(.60, .10), (.60, .14), (.56, .15), (.53, .12)], "aluminio", 40, suave=30), B_)]]
    T = B_ @ Tr(0, .74, .06) @ Rot(66, "X") @ Tr(0, .62, 0); O += [Q(q) for q in [disco(.60, .03, "aluminio", 40, M=T), disco(.50, .047, "pintura_gris", 36, z=.003, M=T), bl((.40, .12, .08), "aluminio", M=B_ @ Tr(0, .72, .04), b=.012)] + asa(.4, .05, .012, "pintura_amarilla", T @ Tr(0, .2, .05))]
    for a, z in ((-75, 4.9), (45, 4.9), (45, 1.2), (165, 3.0), (195, 3.0)): O += ventana_red(.20, "titanio", "vidrio_oscuro", 14, .05, mc(R, a, z))
    # plataforma de experimentos expuestos (lado -Y)
    z0 = 3.05; M = mc(R, -90, z0); G = lambda x, y, d: M @ Tr(x, y, d); O += [Q(q) for q in [bl((2.3, .06, .95), "aluminio", M=G(0, -.95, .47), b=.012), bl((2.3, .06, .95), "aluminio", M=G(0, .95, .47), b=.012)] + [bl((.06, 1.836, .944), "aluminio", M=G(s * 1.12, 0, .47), b=.012) for s in (-1, 1)] + [bl((2.2, 1.86, .04), "aluminio_cepillado", M=G(0, 0, .55))]]
    exp = [(-.78, .52, .44, .62, .30, "mli_oro"), (-.20, .52, .46, .60, .22, "aluminio_negro"), (.42, .50, .56, .64, .34, "librea"), (-.72, -.42, .60, .78, .16, "panel_solar_oro"), (.02, -.45, .52, .62, .40, "mli_plata"), (.70, -.42, .50, .74, .24, "aluminio_oro")]
    for i, (x, y, w, hh, d, m_) in enumerate(exp): O += [Q(caja_mli((w, hh, d), m_, n=6, amp=.012, sem=i, M=G(x, y, .57 + d / 2)) if m_.startswith("mli") else bl((w, hh, d), m_, M=G(x, y, .57 + d / 2), b=.012))]; O += [Q(pern([G(x + s * w * .4, y + t * hh * .4, .575 + d) for s in (-1, 1) for t in (-1, 1)], .009))] if not m_.startswith("mli") else []
    O += [Q(repetir(disco(.030, .012, ("cobre", "aluminio_oro", "titanio", "inconel", "vidrio_dorado", "pintura_negra")[k], 12), [G(-.95 + .11 * i, -.72 + .115 * j, .73) for i in range(5) for j in range(6) if (i * 2 + j) % 6 == k])) for k in range(6)]   # muestrario de materiales
    O += [Q(poner(torno("t", [(.13, 0), (.13, .30), (.16, .30), (.16, .46), (.145, .46), (.12, .30), (0, .28)], ["pintura_blanca"] * 4 + ["pintura_negra"] * 2, 24, suave=30), G(.02, -.45, .95) @ Rot(-25, "X"))), Q(poner(torno("t", [(.09, 0), (.09, .22), (.075, .22), (.075, .05), (0, .05)], ["aluminio_negro"] * 3 + ["vidrio_oscuro"], 20, suave=30), G(.42, .62, .91) @ Rot(20, "X"))), Q(aletas(.38, .50, .06, 9, .010, "aluminio_negro", G(-.20, .52, .79)))]
    for x, y in ((-.78, .1), (.4, .1), (.1, -.05)): O.append(Q(cable(G(x, y + .1, .58).to_translation(), M.to_3x3() @ Vector((0, -.5, 1)), G(x * .4, .02, .585).to_translation(), M.to_3x3() @ Vector((1, 0, .6)), .014, "hollin", .5, 8)))
    for s in (-1, 1): O += [Q(q) for q in asa(1.5, .07, .015, "pintura_amarilla", G(0, s * .985, .85) @ Rot(-90 * s, "X"), n=2)]
    # brazo chico plegado y esclusa de muestras
    J = [mc(R + .16, 128, 2.0).to_translation(), mc(R + .20, 104, 2.6).to_translation(), mc(R + .22, 118, 4.2).to_translation(), mc(R + .30, 100, 4.55).to_translation()]; O += [Q(q) for q in grampon(mc(R, 128, 2.0), .16) + [tubo("b", J[:2], .062, "librea", 14), tubo("b", J[1:3], .055, "librea", 14), tubo("b", J[2:], .040, "titanio", 12)] + [esf(.10, "pintura_gris", tuple(J[0]), 18), esf(.095, "pintura_gris", tuple(J[1]), 18), esf(.085, "pintura_gris", tuple(J[2]), 18), poner(disco(.07, .14, "aluminio", 16), marco(J[3], J[3] - J[2]))]]
    O += [Q(q, 1.3) for q in [disco(.36, .10, "aluminio", 32, M=mc(R, -30, 1.15)), disco(.30, .16, "librea", 32, M=mc(R, -30, 1.15)), pern([mc(R, -30, 1.15) @ Rot(30 * i) @ Tr(.33, 0, .10) for i in range(12)], .012)] + asa(.3, .06, .012, "pintura_amarilla", mc(R + .16, -30, 1.15))]
    for a, z, l in ((22, 1.1, .9), (-52, 1.1, .8), (70, 3.0, 1.2), (-40, 5.2, .8), (150, 1.4, .9), (230, 4.7, .9)): O += asa(l, .075, .016, "pintura_amarilla", mc(R, a, z) @ Rot(90), n=1)
    O += caja_ext(R, 80, 1.2, .7, .6, .24, "librea", 3) + caja_ext(R, 215, 1.5, .6, .8, .25, "pintura_gris", 2, sem=2); O.append(lin(losa([(R, .35), (R, L - .35)], 58, 61, .05, "aluminio", 2, .015)))
    for a in (90 + 58, 270 + 58): O += munon(R, a, .95) + munon(R, a, L - .95)
    O += [Q(calc("laser", R + .008, 20, 2.15, .12)), Q(calc("no_tocar", R + .008, -20, 2.15, .10)), Q(calm("placa_general", G(.78, -.95 - .031, .5) @ Rot(90, "X"), .13)), calc("serie_9", R, 5, 4.8, .16), calc("inspeccion", R, 30, 5.2, .10), calc("polvo_gris", R, -55, 4.75, .5), Q(calc("quemadura_0", R, 98, 3.4, .35)), cinta_cil(R, 100, 4.9, .5, .12, "cinta_plata", 20, sem=3), cinta_cil(R, -8, 1.3, .4, .10, "mli_ambar", 70, sem=9)]
    return [armar("laboratorio", O, pila(L), f, L, kmin=.6, ao=.7)]

@P.pieza("invernadero")
def invernadero():
    D, L = medidas("invernadero"); R = D / 2; f = rampa(.75, L - .75); r = random.Random(12); n = 12; z0, z1 = 1.05, L - 1.05; W = [i for i in range(12) if i not in (4, 5, 10)]   # paneles vidriados
    O = modulo(D, L, f, 12, [.15, z0, z1, L - .15], raros={(0, 3): "pintura_crema", (2, 8): "pintura_gris"}, salta={(1, i) for i in W}); O += [zc(q, 0) for q in fondo_modulo(R, 0, -1, sem=5)] + [zc(q, 1) for q in fondo_modulo(R, L, 1, sem=8)]
    c = [o for o in O if o.get("lin") and o.name.startswith("c")][0]; O.remove(c); quitar(c); O.append(torno("c", [(R - .022, .14), (R - .022, z0 + .03), (R - .20, z0 + .03)], "pintura_gris_osc", 64)); O.append(torno("c", [(R - .20, z1 - .03), (R - .022, z1 - .03), (R - .022, L - .14)], "pintura_gris_osc", 64)); O.append(lin(losa([(R - .03, z0), (R - .03, z1)], 120, 180, .006, "pintura_gris_osc", 8))); O.append(lin(losa([(R - .03, z0), (R - .03, z1)], 300, 330, .006, "pintura_gris_osc", 4)))
    # vidrios altos con travesanos; interior con torres de cultivo iluminadas
    fr = "librea"; zm = [z0, (2 * z0 + z1) / 3, (z0 + 2 * z1) / 3, z1]
    for i in W:
        O.append(lin(losa([(R - .045, z0), (R - .045, z1)], 30 * i + 1.5, 30 * i + 28.5, .010, "vidrio", 5, .002)))
        for a in (30 * i + 1.9, 30 * i + 28.1): O.append(lin(losa([(R - .06, z0 - .02), (R - .06, z1 + .02)], a - 1.9, a + 1.9, .062, fr, 2, .008)))
        for z in zm: O.append(zc(losa([(R - .06, z - .055), (R - .06, z + .055)], 30 * i + .2, 30 * i + 29.8, .064, fr, 6, .008), f(z)))
        for z in zm: O.append(zc(pern([mc(R + .003, 30 * i + d, z) for d in (3, 11, 19, 27)], .009, mt="aluminio_cepillado"), f(z)))
    O.append(lin(torno("n", [(.42, z0 - .3), (.42, z1 + .3)], "pintura_blanca", 24))); O.append(lin(repetir(tubo("t", [(.50, 0, z0 - .2), (.50, 0, z1 + .2)], .035, "plastico_azul", 8), [Rot(60 * i) for i in range(6)])))
    O += [zc(torno("d", [(.41, a), (R - .188, a), (R - .188, a + .040), (.41, a + .040)], "pintura_gris", 48, suave=30), v) for a, v in ((z0 - .006, 0), (z1 - .034, 1))]
    pisos = [z0 + .05 + (z1 - z0 - .1) * k / 5 for k in range(5)]; dz = (z1 - z0 - .1) / 5
    for k, z in enumerate(pisos):   # varillas que cuelgan cada pantalla del entrepiso de arriba
        za, zb = z + dz - .046, z + dz + (.006 if k < 4 else .024); O.append(zfun(repetir(barra("h", (1.2, 0, za), (1.2, 0, zb), .007, "acero", 6), [Rot(45 * i + 20) for i in range(8)]), lambda x, y, h_, m=(za + zb) / 2, a=f(z + dz / 2), b=f(z + dz * 1.5) if k < 4 else 1: a if h_ < m else b))
    for k, z in enumerate(pisos):
        G = [torno("b", [(.41, z), (R - .34, z), (R - .32, z + .02), (R - .32, z + .11), (R - .36, z + .11), (R - .36, z + .07), (.41, z + .07)], ["aluminio", "pintura_blanca", "pintura_blanca", "pintura_blanca", "pintura_blanca", "tierra"], 48, suave=30), torno("l", [(.8, z + dz - .045), (R - .5, z + dz - .045)][::-1], "pintura_blanca", 24), repetir(bl((.05, .60, .02), ("luz_calida", "led_rojo", "led_azul", "led_rojo", "luz_calida")[k], (0, 0, 0), .004), [Rot(45 * i + 9 * k) @ Tr(1.35, 0, z + dz - .0545) for i in range(8)])]
        ho, m_, gg = (("hojas", "tierra", .34), ("cultivo", "tierra", .26), ("hojas", "tierra", .40), ("hojas", "tierra", .22), ("cultivo", "tierra", .32))[k]; vs, fs = [], []; cnt = 26
        for q in range(cnt * 2):   # plantas: racimos de hojas
            a = TAU * q / cnt + r.uniform(-.06, .06); rr = 1.55 if q < cnt else 1.12; cx, cy = rr * math.cos(a), rr * math.sin(a); H = gg * r.uniform(.7, 1.15)
            for j in range(9):
                b = TAU * j / 9 + r.uniform(-.3, .3); l = H * r.uniform(.45, .8); w = l * .34; d = Vector((math.cos(b), math.sin(b), 0)); p = Vector((-math.sin(b), math.cos(b), 0)); base = Vector((cx, cy, z + .07)); mid = base + d * l * .55 + Vector((0, 0, H * r.uniform(.45, .95))); tip = base + d * l * 1.1 + Vector((0, 0, H * r.uniform(.3, .85))); i0 = len(vs); vs += [base, mid + p * w / 2, tip, mid - p * w / 2]; fs.append((i0, i0 + 1, i0 + 2, i0 + 3))
        G.append(obj("planta", vs, fs, "hojas" if k != 3 else "hojas_seco", suave=60)); O += [zc(q, f(z + dz / 2)) for q in G]
    for a, z, l in ((135, 3.0, 1.4), (165, 3.0, 1.4), (315, 3.0, 1.4)): O += asa(l, .075, .016, "pintura_amarilla", mc(R, a, z) @ Rot(90), n=2)
    O += caja_ext(R, 150, 2.1, .6, .7, .24, "librea", 3) + caja_ext(R, 150, 4.0, .7, .7, .24, "pintura_gris", 2, sem=1) + caja_ext(R, 315, 4.3, .5, .5, .2, "librea", 2)
    O += [q for i in range(2) for q in botella(.14, .95, ("plastico_azul", "pintura_verde")[i], mc(R + .19, 312 + 10 * i, 1.35) @ Rot(-90, "X") @ Tr(0, 0, -.1), 20)] + [zc(losa([(R, 1.62), (R, 1.72)], 304, 330, .35, "aluminio", 5, .02), f(1.7))]; O += cano([mc(R + .19, 312, 2.42).to_translation(), mc(R + .19, 312, 2.7).to_translation(), mc(R - .02, 312, 2.7).to_translation()], .018, "cobre")
    for a in (45 + 90, 225 + 90): O += munon(R, a, .75) + munon(R, a, L - .75)
    O += [calc("h2o", R, 306, 3.3, .14), calc("no_tocar", R, 45, .60, .10), calc("placa_general", R, -40, .60, .13), calc("serie_7", R, 15, L - .60, .15), calc("polvo_gris", R, -60, .62, .55), calc("negro_chorreado_1", R, 150, 3.35, .45), cinta_cil(R - .034, 40, 3.2, .8, .07, "cinta_plata", 38, sem=4), cinta_cil(R - .034, -12, 2.2, .5, .06, "mli_ambar", -30, sem=6), zc(cinta_cil(R, 200, L - .6, .4, .1, "cinta_plata", 10, sem=2), 1)]
    return [armar("invernadero", O, pila(L), f, L, kmin=.6, ao=.6)]

@P.pieza("cupula")
def cupula():
    D, L = medidas("cupula"); R = D / 2; O = []; zb, zt = .30, 1.16; rb, rt = 1.30, .70; q6 = lambda r_, z, e=0: [pol(r_, 60 * i + 30 + e, z) for i in range(6)]
    O += [lin(torno("b", [(R - .10, 0), (R - .004, 0), (R, .004), (R, .15), (R - .006, .156), (R - .035, .165), (R - .035, .235), (R - .06, .27), (1.22, zb), (1.12, zb)], ["aluminio", "aluminio", "librea", "aluminio", "aluminio", "mli_plata", "aluminio", "aluminio", "aluminio"], 96, suave=30)), pern_cil(R - .002, .075, 48, .011), torno("f", [(R - .10, 0), (R - .10, .05), (.62, .05), (.62, .0), (.55, .0), (.55, .06), (0, .06)], ["aluminio", "pintura_crema", "aluminio", "aluminio", "goma", "pintura_blanca"], 64, suave=30), lin(torno("i", [(1.12, zb), (1.16, .05)], "pintura_crema", 48))]
    # armazon hexagonal con seis vidrios trapezoidales
    B0, T0 = q6(rb, zb - .01), q6(rt, zt); inw = lambda p, k: Vector((p.x * k, p.y * k, p.z)); T = .055
    for i in range(6):
        a, b, c, d = B0[i], B0[(i + 1) % 6], T0[(i + 1) % 6], T0[i]; M, q = en_cara([a, b, c, d]); e1, e2 = trap_int(q, .085), trap_int(q, .125); O += [marco2d(q, e1, .06, "librea", .008, -.045, M), marco2d(trap_int(q, .070), e2, .05, "aluminio", .005, -.02, M), marco2d(trap_int(q, .120), trap_int(q, .135), .012, "goma", 0, .012, M), plancha(trap_int(q, .118), .014, "vidrio", 0, -.005, M), marco2d(e1, trap_int(q, .14), .02, "aluminio_negro", 0, -.045, M), pern([M @ Tr(x, y, .03) for x, y in borde(trap_int(q, .097), 26)], .0085)]
        # tapa abierta: bisagra en el borde de abajo, volcada hacia afuera
        n_ = M.to_3x3() @ Vector((0, 0, 1)); m0 = (a + b) / 2; eje = (b - a).normalized(); g = (64, 60, 64, 72, 58, 64)[i]; Rm = Matrix.Translation(m0 + n_ * .055 - (c + d - a - b).normalized() * -.01) @ Matrix.Rotation(gr(g), 4, eje) @ Matrix.Translation(-m0)
        tp = trap_int(q, .055); H_ = Rm @ M; mt_ = "librea" if i != 4 else "pintura_crema"; O += [plancha(tp, .030, "aluminio", .005, 0, H_), marco2d(tp, trap_int(q, .15), .018, mt_, .004, .030, H_), plancha(trap_int(q, .19), .022, mt_, .008, .030, H_), marco2d(trap_int(q, .10), trap_int(q, .125), .012, "goma", 0, -.012, H_)]
        for t in (.25, .75): p = a.lerp(b, t) + n_ * .03; O += [poner(torno("b", [(0, -.05), (.022, -.05), (.022, .05), (0, .05)], "titanio", 10, suave=30), marco(p, eje)), bl((.05, .05, .05), "aluminio", M=marco(p, n_), b=.008)]
        O += asa(.34, .045, .010, "pintura_amarilla", H_ @ Tr(0, .02, .05)); u_ = Vector(tp[0][:2]).lerp(Vector(tp[-1][:2]), .42); O.append(barra("t", tuple(a.lerp(b, .08) + n_ * .006), tuple(H_ @ Vector((u_.x * .95, u_.y, .012))), .009, "titanio", 8))
    # ventana superior redonda con su tapa
    O += [torno("t", [(rt * math.cos(gr(30)) + .02, zt - .02), (.64, zt + .015), (.56, zt + .05), (.54, zt + .11), (.50, zt + .125), (.44, zt + .125), (.42, zt + .10)], ["librea", "librea", "librea", "aluminio", "aluminio", "goma"], 60, suave=30), torno("v", [(.43, zt + .10), (0, zt + .10)], "vidrio", 40), pern_circ(.52, zt + .118, 24, .009), None]
    O.append(placa("h", [tuple(p.xy) for p in q6(rt + .004, 0)], .03, "librea", "XY", .004, [[tuple(pol(.55, 9 * i).xy) for i in range(40)]])); poner(O[-1], Tr(0, 0, zt)); H_ = Tr(-.55, 0, zt + .155) @ Rot(-171, "Y") @ Tr(.50, 0, 0)
    O += [disco(.47, .028, "aluminio", 40, M=H_), disco(.38, .022, "librea", 36, z=-.022, M=H_), toro_en(.42, .012, "goma", H_ @ Tr(0, 0, .03)), bl((.10, .26, .07), "aluminio", (-.545, 0, zt + .10), .01), poner(torno("b", [(0, -.15), (.022, -.15), (.022, .15), (0, .15)], "titanio", 10, suave=30), Tr(-.55, 0, zt + .13) @ Rot(90, "X"))]
    # interior visible: barandas, pantallas, apoyo
    O += asa(.7, .10, .014, "tela_azul", Tr(.0, -.80, .08) @ Rot(0)); O += asa(.7, .10, .014, "tela_azul", Tr(.0, .80, .08))
    for a in (100, 250): M = marco(pol(.86, a, .30), -pol(1, a, -.9)); O += [bl((.34, .24, .03), "plastico_negro", M=M, b=.008), bl((.30, .19, .002), "pantalla", M=M @ Tr(0, 0, .0165)), lin(barra("p", tuple(pol(.90, a, .045)), tuple(pol(.88, a, .308)), .014, "aluminio", 8))]
    for a in (30, 90, 150, 210, 270, 330): O += asa(.22, .045, .010, "pintura_amarilla", mc(R - .035, a, .20))
    O += [bl((.16, .12, .08), "aluminio_negro", M=mc(R - .03, 12, .20), b=.008)] + conector(.018, M=mc(R - .03, 12, .20) @ Tr(0, 0, .04)) + [calc("no_abrir", R, -45, .075, .06), calc("placa_general", R, -5, .075, .07), calc("serie_4", R, -70, .075, .06), calc("polvo_gris", R, 40, .08, .13), calc("quemadura_0", R, -28, .08, .12), cinta_cil(R, -58, .08, .22, .05, "mli_ambar", 4, sem=2)]
    return [armar("cupula", O, pila(L), rampa(.165, .235), L, ao=.35)]   # solo se estira el cuello bajo el armazon
def trap_int(q, d):
    """Contorno convexo 2D desplazado hacia adentro una distancia d."""
    n = len(q); q = [Vector(p) for p in q]; A = sum(q[i].x * q[(i + 1) % n].y - q[(i + 1) % n].x * q[i].y for i in range(n)); s = 1 if A > 0 else -1; O = []
    for i in range(n):
        a, b, c = q[i - 1], q[i], q[(i + 1) % n]; u, v = (b - a).normalized(), (c - b).normalized(); n1, n2 = Vector((-u.y, u.x)) * s, Vector((-v.y, v.x)) * s; m = (n1 + n2).normalized(); O.append(tuple(b + m * d / max(.2, m.dot(n1))))
    return O
def toro_en(R, r, mt, M, lados=40, sec=8): return poner(toro("j", R, r, mt, 0, lados, sec), M)

@P.pieza("esclusa")
def esclusa():
    D, L = medidas("esclusa"); R = D / 2; f = rampa(.24, L - .24); O = []; g = .014; salta = {(0, 11), (0, 0)}
    for z0, z1 in ((0, .10), (L - .10, L)): O += [torno("a", [(R - .05, z0), (R - .003, z0), (R, z0 + .003), (R, z1 - .003), (R - .003, z1), (R - .05, z1)], "aluminio", 72, suave=30), pern_cil(R - .001, (z0 + z1) / 2, 36, .008)]
    O.append(lin(torno("c", [(R - g, .09), (R - g, L - .09)], "pintura_gris_osc", 64))); O.append(lin(repetir(losa([(R - g, .106), (R - g, L - .106)], .4, 29.6, g, "librea", 6, .005), [Rot(30 * i) for i in range(12) if (0, i) not in salta], 30))); O.append(lin(losa([(R - g, .106), (R - g, L - .106)], -29.6, 29.6, g, "librea", 12, .005)))
    for z in (.135, L * .5, L - .135): O.append(zc(pern([mc(R - .0005, 30 * i + d, z) for i in range(12) for d in (2, 15, 28) if (0, i) not in salta], .006, mt="aluminio_cepillado"), f(z)))
    for z, s in ((0, -1), (L, 1)):   # tapas: aro de acople y escotilla interior
        M = marco((0, 0, z - s * .055), (0, 0, s)); O.append(torno("t", [(R - .05, z - s * .0), (R - .05, z - s * .07), (.60, z - s * .05), (.60, z), (.52, z), (.52, z - s * .055), (0, z - s * .055)] if s < 0 else [(R - .05, z), (R - .05, z - .07), (.60, z - .05), (.60, z), (.52, z), (.52, z - .055), (0, z - .055)], ["aluminio", "pintura_gris", "aluminio", "aluminio", "goma", "pintura_blanca"], 56, suave=30))
        if s < 0: O[-1].data.flip_normals()
        O += [disco(.44, .025, "librea", 36, M=M), disco(.13, .04, "aluminio", 24, M=M @ Tr(0, 0, .02)), repetir(bl((.24, .035, .018), "aluminio", (.27, 0, .032), .004), [M @ Rot(60 * i) for i in range(6)]), pern_circ(.56, z, 24, .008, abajo=s < 0)]
    # escotilla exterior con forma de D, ojo de buey, manija y marco amarillo
    B_ = mc(R, 0, L / 2); Dp = [(-.42, -.52), (-.36, -.60), (.36, -.60), (.42, -.52)] + [(.42 * math.cos(gr(a)), .18 + .42 * math.sin(gr(a))) for a in range(0, 181, 15)]; Q = lambda q: zc(q, .5); E_ = lambda k: [(x * k, -.09 + (y + .09) * k) for x, y in Dp]
    O += [Q(q) for q in (marco2d(E_(1.16), E_(1.0), .22, "aluminio", .008, -.16, B_), marco2d(E_(1.0), E_(.965), .19, "goma", 0, -.16, B_), plancha(E_(.96), .20, "librea", .010, -.14, B_), pern([B_ @ Tr(x, y, .060) for x, y in borde(E_(1.08), 34)], .010), marco2d(E_(1.235), E_(1.185), .012, "pintura_amarilla", 0, -.0, B_ @ Tr(0, 0, .012)))]; quitar(O.pop())
    O += [Q(q) for q in ventana_red(.105, "titanio", "vidrio_oscuro", 12, .02, B_ @ Tr(0, .20, .06)) + [disco(.075, .03, "aluminio", 24, M=B_ @ Tr(0, -.16, .06)), poner(tubo("m", [(-.20, 0, .055), (-.20, 0, .0), (.20, 0, .0), (.20, 0, .055)], .012, "pintura_amarilla", 8, curva=.03), B_ @ Tr(0, -.16, .100) @ Rot(35)), torno("e", [(.018, .06), (.018, .11), (0, .11)], "titanio", 10)]]; poner(O[-1], B_ @ Tr(0, -.16, 0))
    for t in (-.30, .20): O += [Q(bl((.11, .09, .05), "aluminio", M=B_ @ Tr(.46, t, .055), b=.008)), Q(poner(torno("b", [(0, -.07), (.02, -.07), (.02, .07), (0, .07)], "titanio", 10, suave=30), B_ @ Tr(.50, t, .085) @ Rot(90, "X")))]
    # barandas, estribo, luces, tablero con manometros
    for s in (-1, 1): O += [Q(q) for q in asa(1.0, .07, .014, "pintura_amarilla", mc(R, s * 39, L / 2) @ Rot(90), n=1)]
    O += asa(.55, .07, .014, "pintura_amarilla", mc(R, 0, L - .24)) + [zc(bl((.56, .20, .03), "chapa_diamante", M=mc(R, 0, .20) @ Tr(0, 0, .13) @ Rot(-90, "X"), b=.006), f(.2)), zc(repetir(bl((.03, .12, .12), "aluminio", b=.006), [mc(R, 0, .16) @ Tr(s * .22, 0, .05) for s in (-1, 1)]), f(.2))]
    for s in (-1, 1): O += [zc(q, 1) for q in (bl((.08, .06, .08), "aluminio", M=mc(R, s * 24, L - .22) @ Tr(0, 0, .03), b=.008), poner(torno("l", [(.045, 0), (.055, .06), (.045, .065), (.045, .055), (0, .05)], ["aluminio_negro"] * 3 + ["luz_blanca" if s > 0 else "espejo"], 16, suave=35), mc(R, s * 24, L - .22) @ Tr(0, 0, .07) @ Rot(55, "X")))]
    Tb = mc(R, -62, 1.25); O += [Q(q) for q in [bl((.34, .42, .07), "pintura_gris", M=Tb @ Tr(0, 0, .03), b=.01), bl((.30, .38, .006), "aluminio_negro", M=Tb @ Tr(0, 0, .068))] + [q for i, (x, y) in enumerate(((-.08, .11), (.08, .11), (-.08, -.02), (.08, -.02))) for q in manometro(.05, Tb @ Tr(x, y, .071), 210 - 60 * i)] + valvula(.016, "inox_usado", Tb @ Tr(-.08, -.13, .085)) + valvula(.016, "inox_usado", Tb @ Tr(.08, -.13, .085), mv="plastico_azul")]
    # botellas de gas y tuberias atras
    for i, (a, m_) in enumerate(((150, "plastico_azul"), (171, "pintura_blanca"), (189, "pintura_blanca"), (210, "pintura_verde"))):
        O += [Q(q) for q in botella(.125, 1.15, m_, mc(R + .15, a, .50) @ Rot(-90, "X"), 22)]; O += [Q(toro_en(.128, .010, "inox_usado", mc(R + .15, a, z) @ Rot(-90, "X"), 24, 6)) for z in (.75, 1.35)]
    O += [Q(losa([(R, z - .025), (R, z + .025)], 142, 218, .035, "aluminio", 8, .01)) for z in (.75, 1.35)]; c = [mc(R + .15, a, 1.76).to_translation() for a in (150, 171, 189, 210)]; O += [Q(q) for q in cano(c, .012, "inox_pulido")] + [Q(q) for q in cano([mc(R + .15, 180, 1.76).to_translation(), mc(R + .15, 180, 1.88).to_translation(), mc(R - .02, 180, 1.88).to_translation()], .012, "inox_pulido")]
    O += [Q(q) for q in caja_ext(R, 95, 1.45, .34, .40, .14, "librea", 2)] + [Q(q) for q in caja_ext(R, 265, .62, .30, .30, .12, "pintura_gris", 2, sem=1)]; O.append(lin(losa([(R, .16), (R, L - .16)], 121, 125, .03, "aluminio", 2, .01)))
    O += [Q(calm("no_abrir", B_ @ Tr(0, -.40, .061), .055)), Q(calm("empujar", B_ @ Tr(.22, -.02, .061), .035)), calc("gas_comprimido", R, 128, 1.75, .09), Q(calc("placa_general", R, 62, 1.35, .08)), calc("salida", R, 0, L - .165, .055), calc("peligro", R, 46, 1.95, .05), Q(calm("rasponazo_1", B_ @ Tr(-.18, -.30, .061), .18)), calc("oxido_chorreado_0", R, -62, .82, .30), cinta_cil(R, 72, .7, .26, .06, "cinta_plata", 70, sem=3), cinta_cil(R, -80, 1.8, .20, .05, "mli_ambar", 10, sem=6)]
    return [armar("esclusa", O, pila(L), f, L, kmin=.75, ao=.3)]
@conjunto
def manometro(r, M, aguja=200):
    """Reloj de presion: caja, esfera blanca, aguja y vidrio."""
    O = [torno("m", [(r * .9, 0), (r, r * .1), (r, r * .5), (r * .88, r * .56), (r * .86, r * .42)], ["aluminio_negro"] * 4, 20, suave=30), torno("m", [(r * .87, r * .40), (0, r * .40)], "pintura_blanca", 20), bl((r * .72, r * .08, r * .03), "pintura_roja", M=Tr(0, 0, r * .45) @ Rot(aguja) @ Tr(r * .26)), disco(r * .11, r * .1, "aluminio_negro", 10, z=r * .42), repetir(bl((r * .16, r * .05, r * .02), "pintura_negra"), [Rot(-45 + 30 * i) @ Tr(r * .72, 0, r * .42) for i in range(10)])]
    return poner(O, M)

@P.pieza("soporte_vital")
def soporte_vital():
    D, L = medidas("soporte_vital"); R = D / 2; O = []; r = random.Random(3)
    for z in (0, L - .035): O += [torno("p", [(.12, z), (R - .003, z), (R, z + .003), (R, z + .032), (R - .003, z + .035), (.12, z + .035), (.12, z)], "aluminio", 72, suave=30), pern_circ(R - .035, L if z else 0, 24, .008, abajo=not z)]
    O.append(lin(torno("t", [(.13, .03), (.13, L - .03)], "aluminio", 28))); O.append(lin(repetir(bl((.05, .05, L - .06), "aluminio", (R - .035, 0, L / 2), .006), [Rot(45 * i + 22.5) for i in range(8)])))   # al alargarla crecen los parantes; los equipos quedan sobre el piso
    for z in (.44, .80): O.append(torno("e", [(R - .06, z - .015), (R - .012, z - .015), (R - .012, z + .015), (R - .06, z + .015), (R - .06, z - .015)], "aluminio", 64, suave=30))
    S = lambda a, rr=.56, z=0: Rot(a) @ Tr(rr, 0, z)   # sector con +X hacia afuera
    # ocho sectores: agua, oxigeno, recuperador de orina, filtros de CO2, electrolizador, ventiladores, bombas, computadora
    O += botella(.175, .98, "pintura_azul", S(0, .56, .07), 32) + [disco(.120, .056, "aluminio", 24, M=S(0, .56, .030))]; O += [torno("c", [(.1742, z - .02), (.186, z - .018), (.186, z + .018), (.1742, z + .02)], "inox_usado", 32, suave=30) for z in (.34, .78)]; poner(O[-2:], S(0)); O += [barra("p", tuple(S(45, .56) @ Vector((x * .125, y * .125, .030))), tuple(S(45, .56) @ Vector((x * .112, y * .112, .20))), .010, "aluminio", 8) for x in (-1, 1) for y in (-1, 1)] + tanque_esf(.19, "pintura_verde", S(45, .56, .27), 28) + tanque_esf(.19, "titanio", S(45, .56, .85), 28)
    T = S(90, .60, 0); O += [poner(torno("d", [(0, -.24), (.155, -.24), (.165, -.23), (.165, .20), (.185, .21), (.185, .24), (.15, .25), (.10, .30), (0, .31)], ["aluminio_oro"] * 4 + ["aluminio"] * 4, 32, suave=30), T @ Tr(0, 0, .34)), poner(pern_circ(.175, .24, 14, .006), T @ Tr(0, 0, .34)), poner(caja_mli((.30, .34, .32), "manta", n=6, amp=.010, sem=4), T @ Tr(0, 0, .92))]
    for i in range(6): M = mc(R - .20, 127 + 17.6 * (i % 2), .20 + .30 * (i // 2)); O += [poner(torno("f", [(0, -.17), (.075, -.17), (.078, -.16), (.078, .10), (.085, .11), (.085, .14), (.07, .15), (0, .15)], ["pintura_verde" if i != 3 else "plastico_naranja"] * 4 + ["aluminio"] * 3, 24, suave=30), M), poner(bl((.10, .02, .02), "aluminio_negro", (0, 0, .16), .004), M)]
    T = S(180, .58, 0); q = [T @ Tr(0, 0, .12 + .0215 * i) for i in range(30)]; O += [repetir(bl((.30, .28, .014), "titanio", b=.002), q[::2]), repetir(bl((.27, .25, .014), "plastico_azul", b=.002), q[1::2])] + [bl((.34, .32, .03), "aluminio", M=T @ Tr(0, 0, z), b=.005) for z in (.09, .78)] + [bl((.245, .225, .67), "carbono_mate", M=T @ Tr(0, 0, .435)), bl((.20, .20, .050), "aluminio", M=T @ Tr(0, 0, .054), b=.004)] + [repetir(barra("b", (0, 0, .08), (0, 0, .83), .009, "titanio", 6), [T @ Tr(s * .155, t * .145) for s in (-1, 1) for t in (-1, 1)])]; O += caja_elec(.26, .24, .10, "aluminio_negro", 3, M=T @ Tr(0, 0, .7965), raro=1)
    for z in (.24, .66): T = mc(R - .10, 225, z + .02); O += [bl((.36, .36, .20), "pintura_blanca", M=T @ Tr(0, 0, -.12), b=.012), poner(torno("v", [(.165, -.03), (.165, .03), (.15, .035), (.145, -.01), (0, -.01)], ["aluminio"] * 3 + ["pintura_negra"], 32, suave=30), T), repetir(placa("p", [(.03, -.012), (.135, -.045), (.135, .030), (.03, .012)], .004, "plastico_negro", "XY"), [T @ Rot(72 * i) @ Rot(24, "X") @ Tr(0, 0, .012) for i in range(5)]), poner(disco(.035, .03, "aluminio_negro", 16), T), poner([toro("g", q_, .0025, "acero", .034, 28, 5) for q_ in (.05, .085, .12, .155)], T), poner(repetir(barra("g", (.03, 0, .034), (.16, 0, .034), .0025, "acero", 5), [Rot(90 * i + 45) for i in range(4)]), T)]
    T = S(270, .56, 0); O.append(bl((.022, .27, .655), "aluminio", M=T @ Tr(-.142, .0, .352), b=.004)); O += [poner(torno("b", [(0, 0), (.09, 0), (.10, .01), (.10, .20), (.115, .21), (.115, .25), (.075, .26), (.075, .33), (0, .33)], ["pintura_gris"] * 4 + ["aluminio"] * 4, 28, suave=30), T @ Tr(-.04, y, z) @ Rot(-90, "X") @ Tr(0, 0, -.16)) for y, z in ((0, .20), (0, .50))]; O += botella(.10, .38, "inox_pulido", T @ Tr(.06, -.10, .70), 24) + botella(.10, .38, "inox_usado", T @ Tr(.06, .12, .70), 24)
    T = mc(R - .055, 315, .30); O += caja_elec(.42, .42, .16, "aluminio_negro", 4, alet=0, M=T @ Tr(0, 0, -.14)); Tp = mc(R - .055, 315, .92); O += [bl((.44, .40, .10), "pintura_gris", M=Tp @ Tr(0, 0, -.05), b=.01), bl((.17, .11, .004), "pantalla", M=Tp @ Tr(-.09, .10, .002)), repetir(disco(.010, .012, "plastico_rojo", 8), [Tp @ Tr(.06 + .035 * i, .13, 0) for i in range(4)]), repetir(bl((.012, .03, .02), "titanio", b=.003), [Tp @ Tr(.06 + .035 * i, .075, .008) for i in range(4)])]; O += manometro(.05, Tp @ Tr(-.12, -.08, 0), 160) + manometro(.05, Tp @ Tr(0, -.08, 0), 220) + manometro(.05, Tp @ Tr(.12, -.08, 0), 90)
    # tuberias de colores entre sectores y mazos
    pp = lambda a, rr, z: tuple(pol(rr, a, z)); ca = lambda a0, a1, rr, z: [pp(a0 + (a1 - a0) * i / 6, rr, z) for i in range(7)]
    for pts, q, m in ((ca(8, 80, .73, 1.02), .014, "pintura_azul"), (ca(50, 128, .755, .56), .012, "pintura_verde"), (ca(150, 210, .76, .06), .016, "inox_pulido"), (ca(95, 172, .74, .10), .014, "cobre"), (ca(200, 262, .74, 1.05), .018, "aluminio"), (ca(278, 350, .75, .60), .014, "pintura_azul"), (ca(285, 356, .77, .10), .012, "inox_pulido")): O += cano(pts, q, m, .0, 10); O += valvula(q * 1.3, "laton", marco(pts[3], pol(1, (math.degrees(math.atan2(pts[3][1], pts[3][0]))))), mv=r.choice(("plastico_rojo", "plastico_azul", "plastico_rojo")))
    O += [tubo("m", ca(236, 304, .70, .84), .020, "hollin", 8), precintos(ca(236, 304, .70, .84), .020, 7), tubo("m", ca(20, 92, .70, .035 + .03), .016, "hollin", 8), precintos(ca(20, 92, .70, .065), .016, 7)]
    F = lambda a, rr, z, incl=0: mc(rr, a, z); O += [calm("h2o", F(0, .736, .62), .075), calm("flecha_blanca", F(0, .7365, .46), .06), calc("placa_general", R, 22.5, .0175, .024), calm("inspeccion", Tp @ Tr(.13, -.17, .001), .03), calm("alto_voltaje", T @ Tr(.0, .02, .022), .10), calm("polvo_gris", marco((.30, .20, L), Z), .22), calm("rasponazo_2", marco((-.40, -.30, L), Z), .16), calm("serie_3", marco((.0, .55, L), Z), .05), cinta(.16, .05, "cinta_plata", mc(.746, 4, .20) @ Rot(-20), sem=1), cinta(.18, .04, "mli_ambar", marco((-.25, .50, L), Z) @ Rot(25), sem=4)]
    return [armar("soporte_vital", O, pila(L), lambda z: 1.0 if z > L - .045 else 0.0, L, kmin=.96, ao=.25)]

# =========================================================== ACOPLE Y ABORTO ===========================================================
@P.pieza("puerto_acople")
def puerto_acople():
    D, L = medidas("puerto_acople"); R = D / 2; O = [lin(torno("b", [(R - .14, 0), (R - .003, 0), (R, .003), (R, .045), (R - .004, .049), (R - .045, .055), (.635, .075), (.635, .205), (.645, .215), (.645, .240), (.640, .246), (.470, .246), (.462, .235), (.462, .02)], ["aluminio", "aluminio", "librea", "aluminio", "aluminio", "aluminio", "librea", "aluminio", "aluminio_oro", "aluminio_oro", "aluminio_oro", "aluminio_oro", "pintura_gris"], 72, suave=30)), pern_circ(R - .024, .052, 36, .009), pern_circ(R - .03, 0, 36, .008, abajo=True)]
    for q, m in ((.600, "goma"), (.565, "goma_roja")): O.append(toro("j", q, .008, m, .247, 72, 8))
    O.append(repetir(bl((.030, .045, .022), "titanio", b=.004), [Rot(30 * i + 7) @ Tr(.505, 0, .252) for i in range(12)])); O.append(repetir(torno("g", [(.012, .24), (.012, .262), (.008, .275), (0, .277)], "acero", 12, suave=30), [Rot(a) @ Tr(.535, 0, 0) for a in (15, 195)])); O.append(repetir(torno("g", [(.016, .249), (.016, .252), (.010, .252), (.010, .247)], "acero", 12), [Rot(a) @ Tr(.535, 0, 0) for a in (105, 285)]))
    # aro de captura blando con tres petalos guia inclinados hacia adentro
    za = .318; O.append(torno("s", [(.500, za - .018), (.535, za - .018), (.540, za - .012), (.540, za + .010), (.532, za + .016), (.505, za + .016), (.498, za + .010), (.498, za - .012), (.500, za - .018)], "aluminio_cepillado", 72, suave=30))
    for i in range(3):
        a = 120 * i + 30; M = Rot(a) @ marco((.518, 0, za + .012), (1, 0, .30), Z); alto = lambda x: float(np.interp(abs(x), [.06, .10, .19, .215], [.165, .15, .055, .004])); hueco = lambda x: float(np.interp(abs(x), [.065, .10], [.11, .035]))
        sec = lambda x, y0, y1: [(x, y, w - .52 * (1 - math.cos(x / .52))) for y, w in ((y0, -.008), (y1, -.008), (y1, .008), (y0, .008))]   # chapa curvada con ventana, en cuatro franjas
        O += [poner(loft([sec(x, ya(x), yb(x)) for x in np.linspace(u, w, n)], "aluminio_cepillado", True, suave=30), M) for u, w, n, ya, yb in ((-.215, -.10, 7, lambda x: 0, alto), (-.10, .10, 11, lambda x: 0, lambda x: .035), (-.10, .10, 11, hueco, alto), (.10, .215, 7, lambda x: 0, alto))]; O.append(pern([M @ Tr(x, .022, -.52 * (1 - math.cos(x / .52)) + .008) for x in (-.16, -.055, .055, .16)], .006))
        O += [bl((.024, .06, .030), "titanio", M=Rot(a) @ Tr(.505, 0, za + .006), b=.005), bl((.05, .085, .03), "aluminio_negro", M=Rot(a + 60) @ Tr(.52, 0, za - .022), b=.006)]
    for i in range(6):   # atenuadores del aro
        a0, a1 = 60 * i + (12 if i % 2 else -12) + 30, 60 * i + 30; p0, p1 = pol(.585, a0 + (22 if i % 2 else -22), .185), pol(.520, a1, za - .02); m = p0.lerp(p1, .55); O += [zc(q, 1) for q in (barra("a", p0, m, .012, "aluminio_negro", 10), barra("a", m, p1, .0075, "titanio", 8), esf(.014, "titanio", p1, 10), esf(.016, "titanio", p0, 10))]
    # escotilla interior con cruz de punteria, conectores y mazo
    O += [zc(q, 0) for q in (torno("h", [(.462, .05), (.40, .05), (.395, .075), (.36, .085), (0, .085)], ["pintura_gris", "aluminio", "librea", "librea"], 56, suave=30), repetir(bl((.15, .03, .02), "aluminio", (.27, 0, .095), .005), [Rot(60 * i) for i in range(6)]), disco(.075, .04, "aluminio", 24, z=.085), toro("v", .13, .010, "pintura_amarilla", .150, 28, 8), bl((.26, .016, .012), "pintura_amarilla", (0, 0, .150)), bl((.016, .26, .012), "pintura_amarilla", (0, 0, .150)), torno("v", [(.014, .12), (.014, .155), (0, .155)], "titanio", 10))]
    O += [poner(bl((.13, .13, .012), "pintura_negra", b=.003), Tr(.27, -.12, .0905)), calm("mira", Tr(.27, -.12, .0970), .11)]
    for a in (75, 255): O += [bl((.05, .16, .03), "aluminio_negro", M=mc(.635, a, .14) @ Rot(90), b=.006)] + [c for i in range(3) for c in conector(.016, "aluminio_oro" if (i + a) % 4 else "plastico_rojo", mc(.65, a, .14) @ Tr(-.05 + .05 * i, 0, 0))]
    O += [tubo("m", [pol(.675, a, .062) for a in range(70, 256, 9)], .010, "hollin", 8), precintos([pol(.675, a, .062) for a in range(70, 256, 9)], .010, 12)] + caja_elec(.16, .10, .05, "aluminio_negro", 2, M=mc(.632, 330, .14), raro=1)
    O += [calc("no_tocar", .6352, -50, .135, .040), calc("placa_general", .6352, 10, .14, .055), calc("serie_2", R, -20, .026, .022), cal("inspeccion", pol(.41, 250, .0765 + .0), (0, 0, 1), .03), calm("rasponazo_1", Tr(-.20, -.25, .0855), .12), calc("oxido_0", R, -75, .027, .035), cinta_cil(.6352, -25, .14, .13, .035, "mli_ambar", 8, sem=2)]
    return [armar("puerto_acople", O, pila(L), rampa(.080, .200), L, kmin=.85, ao=.12)]

@P.pieza("puerto_acople_g")
def puerto_acople_g():
    D, L = medidas("puerto_acople_g"); R = D / 2; O = [lin(torno("b", [(R - .25, 0), (R - .004, 0), (R, .004), (R, .09), (R - .004, .094), (R - .075, .10), (1.20, .16), (1.20, .40), (1.225, .415), (1.225, .475), (1.215, .485), (.96, .485), (.945, .47), (.945, .08)], ["aluminio", "aluminio", "librea", "aluminio", "aluminio", "aluminio", "librea", "aluminio", "aluminio_oro", "aluminio", "aluminio_cepillado", "aluminio_oro", "pintura_gris"], 96, suave=30)), pern_circ(R - .038, .097, 48, .014), pern_circ(R - .05, 0, 48, .012, abajo=True)]
    for q, m in ((1.035, "goma"), (1.005, "goma_roja"), (.978, "goma")): O.append(toro("j", q, .010, m, .487, 96, 8))
    # 16 pernos motorizados, 4 garras de captura, 4 guias de alineacion y 4 cajas de control
    pm = [poner(torno("p", [(.036, 0), (.036, .02), (.024, .026), (.024, .034), (.013, .036), (.013, .075), (.008, .085), (0, .086)], ["aluminio", "aluminio", "aluminio", "aluminio", "titanio", "titanio", "titanio"], 14, suave=30), Tr(1.115, 0, .485)), bl((.09, .085, .19), "aluminio", (1.245, 0, .33), .010), poner(torno("m", [(.028, 0), (.028, .10), (.022, .11), (0, .11)], "aluminio_negro", 12, suave=30), Tr(1.255, 0, .13))]; O += [zc(q, 1) for q in plano(clones(pm, [Rot(22.5 * i + 11.25) for i in range(16)]))]
    for i in range(4):
        a = 90 * i + 45; gu = loft([[Rot(a) @ Vector((r_, y, z)) for r_, y in ((1.165, -w), (1.205, -w * .92), (1.205, w * .92), (1.165, w), (1.15, w * .8), (1.15, -w * .8))] for z, w, dr in ((.40, .20, 0), (.485, .20, 0), (.60, .15, 0), (.70, .085, 0))], "aluminio_cepillado", True, suave=30)
        for v in gu.data.vertices:
            if v.co.z > .49: k = 1 + (v.co.z - .485) * .30; v.co.x *= k; v.co.y *= k
        gu.data.update(); O += [gu, pern([Rot(a) @ Tr(1.206, y, z) @ Rot(90, "Y") for y in (-.12, 0, .12) for z in (.43, .51)], .010)]
        a = 90 * i; O += [bl((.10, .16, .10), "aluminio", M=Rot(a) @ Tr(1.10, 0, .53), b=.012), poner(placa("g", [(-.02, 0), (.05, 0), (.05, .05), (.0, .13), (-.09, .155), (-.10, .125), (-.03, .09)], .05, "titanio", "XZ", .006), Rot(a) @ Tr(1.09, 0, .50)), poner(disco(.022, .12, "titanio", 12, z=-.06), Rot(a) @ Tr(1.10, 0, .545) @ Rot(90, "X"))]
        a = 90 * i + 22.5 + 11.25; O += caja_elec(.30, .20, .12, "aluminio_negro" if i != 2 else "pintura_gris", 4, M=mc(1.20, a + 11.25, .27), raro=i if i < 3 else None) if i != 1 else caja_elec(.30, .20, .12, "aluminio_oro", 4, M=mc(1.20, a + 11.25, .27))
    # escotilla cuadrada de esquinas redondeadas
    n0 = len(O); q = rect_red(1.27, 1.27, .30, 8); O.append(placa("m", [tuple(pol(.95, 6 * i).xy) for i in range(60)], .05, "pintura_gris", "XY", 0, [rect_red(1.36, 1.36, .33, 8)])); poner(O[-1], Tr(0, 0, .16)); O += [marco2d(rect_red(1.38, 1.38, .34, 8), q, .05, "aluminio", .006, .17), marco2d(q, rect_red(1.23, 1.23, .28, 8), .04, "goma", 0, .165), plancha(rect_red(1.235, 1.235, .285, 8), .05, "librea", .008, .15), pern([Tr(x, y, .22) for x, y in borde(rect_red(1.33, 1.33, .32, 8), 36)], .010)]
    O += [repetir(bl((.34, .055, .035), "aluminio", (.36, 0, .217), .008), [Rot(45 * i) for i in range(8)]), disco(.13, .05, "aluminio", 28, z=.20), poner(tubo("m", [(-.22, 0, .065), (-.22, 0, .0), (.22, 0, .0), (.22, 0, .065)], .016, "pintura_amarilla", 8, curva=.04), Tr(0, 0, .282) @ Rot(20)), poner(torno("m", [(.022, .24), (.022, .30), (0, .30)], "titanio", 10), Matrix())]; O += ventana_red(.11, "titanio", "vidrio_oscuro", 12, .025, Tr(.0, .38, .20)); zc(O[n0:], 0)
    c = [pol(1.31, a, .12) for a in range(0, 360, 6)]; O += [tubo("m", c, .018, "hollin", 8, cerrado=True), precintos(c + c[:1], .018, 40)]; c = [pol(.90, a, .10 + .02) for a in range(0, 360, 8)]; O.append(tubo("m", [pol(.91, a, .22) for a in range(-150, 151, 8)], .014, "plastico_blanco", 8))
    O += [cal("placa_general", (-.38, -.40, .2005), Z, .09), cal("peligro", (.0, -.47, .2005), Z, .06), calc("no_tocar", R, -20, .047, .055), calc("serie_8", R, -60, .047, .05), cal("rasponazo_0", (.35, -.30, .2005), Z, .16, 30), cal("polvo_gris", (-.35, .25, .2005), Z, .22), calc("oxido_chorreado_1", R, 15, .05, .08), cinta_cil(R, -40, .05, .28, .055, "cinta_plata", 2, sem=3), calm("quemadura_0", Tr(1.075, .36, .4855), .10)]
    return [armar("puerto_acople_g", O, pila(L), rampa(.165, .395), L, kmin=.95, ao=.2)]

@P.pieza("torre_escape")
def torre_escape():
    D, L = medidas("torre_escape"); R = D / 2; f = lambda z: min(1, max(0, z / L)); O = []; eng = []; z1 = 2.72; r0, r1 = .485, .325
    O += [torno("a", [(R - .11, 0), (R - .003, 0), (R, .003), (R, .055), (R - .004, .059), (R - .03, .062), (R - .035, .11), (R - .075, .11), (R - .085, .06), (R - .11, .055), (R - .11, 0)], "aluminio", 56, suave=30), pern_circ(R - .02, .060, 24, .008), pern_circ(R - .055, 0, 24, .008, abajo=True)]
    # torre reticulada: patas y diagonales de titanio con envoltura aislante
    pa = lambda i, t: Vector((*(pol(r0 + (r1 - r0) * t, 90 * i + 45).xy), .10 + (z1 - .10) * t)); nv = [0, .34, .67, 1.0]; B1, B2 = [], []
    for i in range(4):
        O.append(lin(barra("p", pa(i, 0), pa(i, 1), .036, "titanio", 12))); O += [zc(poner([torno("b", [(.055, -.03), (.055, .05), (.040, .07)], "acero", 14, suave=30), disco(.075, .03, "aluminio", 16, z=-.05)], marco(pa(i, 0), pa(i, 1) - pa(i, 0))), 0)]
        for a, b in zip(nv, nv[1:]):
            B1 += [barra("d", pa(i, a), pa((i + 1) % 4, b), .020, "titanio", 8), barra("d", pa((i + 1) % 4, a), pa(i, b), .020, "titanio", 8)]
            O.append(zc(repetir(torno("n", [(.040, -.06), (.047, -.05), (.047, .05), (.040, .06)], "titanio", 12, suave=40), [marco(pa(i, b), pa(i, 1) - pa(i, 0))]), f(pa(i, b).z)))
        for b in nv[1:]: B2.append((barra("h", pa(i, b), pa((i + 1) % 4, b), .020, "titanio", 8), pa(i, b).z))
        q = [pa(i, .70 + .30 * k / 8) for k in range(9)]; O.append(lin(tubo("e", q, .042, "hollin" if i % 2 else "ablativo_quemado", 12))); O.append(lin(tubo("e", [pa(i, .06 + .5 * k / 6) for k in range(7)], .0405, "fibra_vidrio", 12)))
    O.append(lin(unir(B1))); O += [zc(b, f(z)) for b, z in B2]
    # faldon estructural y cuatro toberas inclinadas
    O += [zc(torno("f", [(.30, 2.66), (.375, 2.66), (.385, 2.67), (.385, 2.72), (.36, 2.74), (.33, 2.80), (.33, 3.20), (.40, 3.30), (.40, 3.36)], ["aluminio"] * 5 + ["ablativo_quemado", "titanio", "titanio"], 48, suave=30), f(3.0)), zc(pern_circ(.352, 2.74, 20, .009), f(3.0)), zc(torno("c", [(0, 2.68), (.30, 2.66)], "ablativo_quemado", 32), f(3.0))]
    for i in range(4):
        d = Vector((math.cos(gr(90 * i)) * .5, math.sin(gr(90 * i)) * .5, -.866)); p = pol(.345, 90 * i, 3.10); M = marco(p, d); T_ = tobera(.052, .150, .36, "carbono_carbono", 24, 8, M @ Tr(0, 0, .02)); O += [zc(q, f(3.0)) for q in T_ + [poner(torno("b", [(.12, -.17), (.118, -.05), (.095, .0), (.078, .03), (.066, .035)], ["titanio", "titanio", "titanio", "acero"], 24, suave=35), M), poner(pern([Rot(45 * k) @ Tr(.092, 0, .008) for k in range(8)], .008), M)]]; eng.append((f"fuego{i}", tuple(M @ Vector((0, 0, .38))), qm(M), .30))
    # motor: segmentos con juntas, canaleta de cables y letreros
    rc = .405; O.append(lin(torno("m", [(rc, 3.34), (rc, 6.30)], "librea", 56)))
    for z in (3.36, 4.34, 5.32, 6.28): O.append(zc(torno("j", [(rc, z - .06), (rc + .016, z - .05), (rc + .016, z + .05), (rc, z + .06)], "aluminio" if z in (3.36, 6.28) else "librea", 56, suave=30, mascaras=[1] * 4), f(z))); O.append(zc(pern_cil(rc + .015, z, 40, .008), f(z)))
    O.append(lin(losa([(rc, 3.42), (rc, 6.95)], 40, 51, .035, "librea", 3, .012))); O += [zc(bl((.10, .06, .008), "aluminio", M=mc(rc + .035, 45.5, z), b=.002), f(z)) for z in (3.7, 4.1, 4.6, 5.0, 5.6, 6.0)]
    # motor de separacion, seccion de cabeceo, aletas delanteras y aguja
    O += [zc(torno("s", [(rc, 6.33), (rc, 6.72), (.415, 6.73), (.415, 6.78), (.40, 6.79)], ["librea", "aluminio", "aluminio", "aluminio"], 56, suave=30), f(6.5)), zc(pern_cil(.414, 6.755, 32, .007), f(6.5))]
    for a in (90, 270): M = marco(pol(.36, a, 6.55), (math.cos(gr(a)) * .82, math.sin(gr(a)) * .82, -.57)); O += [zc(q, f(6.5)) for q in tobera(.025, .070, .13, "niobio", 18, 6, M) + [poner(torno("b", [(.12, -.10), (.105, .005), (.045, .02)], "titanio", 20, suave=35), M)]]
    O += [lin(torno("n", [(.40, 6.79), (.40, 7.26)], "librea", 56, mascaras=[1, 1])), zc(torno("n", [(.40, 7.26), (.405, 7.265), (.405, 7.30), (.40, 7.305)], "aluminio", 56, suave=30), f(7.28)), lin(torno("n", [(.40, 7.305), (.385, 7.52), (.34, 7.84), (.265, 8.17), (.175, 8.45), (.105, 8.62)], "librea", 56, suave=40)), zc(torno("q", [(.105, 8.62), (.11, 8.625), (.11, 8.65), (.075, 8.66), (.055, 8.72), (.050, 8.78), (.032, 8.80), (.024, 8.93), (.012, 8.975), (0, L)], ["aluminio", "aluminio", "aluminio", "inox_pulido", "inox_pulido", "inox_pulido", "aluminio_oro", "titanio", "titanio"], 24, suave=35), 1)]
    for a in (0, 180): O += [zc(q, f(7.0)) for q in (poner(placa("c", [(.36, 6.86), (.62, 6.90), (.66, 6.94), (.62, 7.12), (.36, 7.20)], .016, "librea", "XZ", .004), Rot(a) @ Rot(0)), poner(losa([(.40, 6.84), (.40, 7.22)], -16, 16, .008, "aluminio", 5, .003), Rot(a)), poner(disco(.03, .09, "titanio", 14, z=.37), Rot(a) @ Tr(0, 0, 7.02) @ Rot(90, "Y")))]
    for i in range(4): O.append(zc(poner(disco(.010, .004, "hollin", 10), marco(pol(.052, 90 * i, 8.75), pol(1, 90 * i))), 1))
    O += [zc(calc("explosivo", rc + .001, -45, 3.95, .16), f(3.95)), zc(calc("peligro", rc + .001, -45, 4.18, .09), f(4.1)), zc(calc("placa_motor", rc + .001, 0, 3.60, .13), f(3.6)), zc(calc("serie_4", rc + .001, -15, 5.75, .10), f(5.75)), zc(calc("hollin_1", rc + .001, 90, 3.62, .34), f(3.6)), zc(calc("hollin_0", rc + .001, -90, 3.60, .32), f(3.6)), zc(calc("negro_chorreado_0", rc + .001, -90, 6.36, .30), f(6.4)), zc(calc("rasponazo_0", rc + .001, -30, 4.80, .28), f(4.8))]
    O += [zc(cinta_cil(rc, -60, 5.05, .26, .07, "cinta_plata", 4, sem=2), f(5.05)), zc(losa([(rc, 5.50), (rc, 5.72)], -75, -48, .004, "aluminio", 5, .002), f(5.6)), zc(rem_cil(rc + .004, 5.53, 7, .005, "acero", -74, -49), f(5.6)), zc(rem_cil(rc + .004, 5.69, 7, .005, "acero", -74, -49), f(5.6))]
    return [armar("torre_escape", O, pila(L, *eng), f, L, kmin=.5, ao=.45)]

@P.pieza("escalera")
def escalera():
    D, L = medidas("escalera"); w = D - .05; f = lambda z: min(1, max(0, z / L + .5)); O = []; n = 10; h = L / n; x = .145   # repetible cada 3 m: el primer peldano queda a medio paso
    for s in (-1, 1): O.append(lin(bl((.055, .022, L), "aluminio", (x, s * w / 2, 0), .004)))
    zs = [-L / 2 + h * (i + .5) for i in range(n)]; pe = [torno("p", [(.0155, -w / 2 - .016), (.0155, w / 2 + .016)], "aluminio_cepillado", 12)]; poner(pe, Rot(90, "X")); O.append(repetir(pe[0], [Tr(x, 0, z) for z in zs], zs=[f(z) for z in zs]))
    O.append(repetir(torno("g", [(.0165, -w * .40), (.0178, -w * .395), (.0178, w * .395), (.0165, w * .40)], "goma", 12, suave=30), [Tr(x, 0, z) @ Rot(90, "X") for i, z in enumerate(zs) if i not in (3, 7)], zs=[f(z) for i, z in enumerate(zs) if i not in (3, 7)])); O.append(repetir(torno("t", [(.022, .0), (.022, .006), (.012, .009), (0, .009)], "acero", 8, suave=30), [Tr(x, s * (w / 2 + .011), z) @ Rot(-90 * s, "X") for z in zs for s in (-1, 1)], zs=[f(z) for z in zs for s in (-1, 1)]))
    for z in (-L * .4, 0, L * .4):   # soportes al casco
        for s in (-1, 1): O += [zc(bl((.012, .085, .13), "aluminio", (.002, s * w / 2, z), .003), f(z)), zc(viga("s", (.0, s * w / 2, z - .035), (x - .01, s * w / 2, z), .016, .035, "aluminio", .002), f(z)), zc(viga("s", (.0, s * w / 2, z + .035), (x - .01, s * w / 2, z), .0145, .035, "aluminio", .002), f(z)), zc(pern([cara(.008, s * w / 2 + dy, z + dz) for dy in (-.028, .028) for dz in (-.045, .045)], .007), f(z)), zc(pern([marco((x, s * (w / 2 + .011), z), (0, s, 0))], .010), f(z))]
    O.append(lin(tubo("v", [(x - .030, 0, zs[0] - .07), (x - .030, 0, zs[-1] + .07)], .0045, "acero", 6))); O += [zc(q, f(z)) for z in (zs[0], zs[-1]) for q in (poner(torno("c", [(.0, -.068), (.009, -.068), (.009, -.052), (.0045, -.050), (.0045, -.034), (.011, -.032), (.013, -.028), (.013, .028), (.011, .032), (.0045, .034), (.0045, .050), (.009, .052), (.009, .068), (0, .068)], "acero", 10, suave=30), Tr(x - .030, 0, z)), bl((.040, .020, .046), "acero", (x - .010, 0, z), .003))] + [zc(bl((.05, .05, .09), "plastico_rojo", (x - .03, 0, -L * .13), .008), f(-L * .13))]
    M = lambda z, s=1: marco((x + .0275, s * w / 2, z), X); O += [zc(bl((.0012, .020, .30), "pintura_amarilla", (x + .0278, s * w / 2, z), 0), f(z)) for s in (-1, 1) for z in (-L * .25, L * .25)]; O += [zc(calm("max_carga", cara(.0082, w / 2, -L * .4) @ Tr(0, 0, 0), .018), f(-L * .4)), zc(calm("polvo_gris", M(-.55), .015), f(-.55)), zc(calm("serie_0", M(.4) @ Rot(90), .012), f(.4)), zc(calm("oxido_1", cara(.0084, -w / 2, L * .4 - .02), .06), f(L * .4)), zc(bl((.0578, .0240, .044), "cinta_plata", (x, -w / 2, .9), .004), f(.9))]
    return [armar("escalera", O, [], f, L, .5, ao=.12)]

@P.pieza("asiento_exterior")
def asiento_exterior():
    D, L = medidas("asiento_exterior"); O = []; w = .46
    O += [bl((.016, .60, .86), "aluminio", (.002, 0, .05), .006), pern([cara(.010, s * .26, z) for s in (-1, 1) for z in (-.34, -.08, .18, .44)], .010)] + [tubo("m", [(.0, s * .20, z), (.10, s * .20, z)], .018, "aluminio", 10) for s in (-1, 1) for z in (-.02, .38)]
    # bastidor tubular
    for s in (-1, 1): O += [tubo("b", [(.12, s * .23, .53), (.10, s * .23, .02), (.12, s * .23, -.14), (.52, s * .23, -.10), (.60, s * .22, -.18), (.62, s * .20, -.50), (.70, s * .20, -.53)], .016, "pintura_gris", 10, curva=.07), barra("b", (.10, s * .23, .02), (.44, s * .23, -.105), .010, "pintura_gris", 8), tubo("ap", [(.11, s * .235, .20), (.42, s * .27, .17), (.44, s * .27, .10), (.40, s * .24, -.10)], .013, "pintura_gris", 10, curva=.05), bl((.30, .062, .030), "goma", (.28, s * .262, .205), .010)]
    O += [barra("t", (x, -.23, z), (x, .23, z), .012, "pintura_gris", 8) for x, z in ((.12, .50), (.102, .10), (.20, -.133), (.50, -.103), (.615, -.38))]
    # almohadones con gajos y costuras
    def almohadon(l, a, g, n, mt, M):
        vs, fs, uv = [], [], []; nu, nv = 10, n * 4
        for j in range(nv + 1):
            for i in range(nu + 1): u, v = -1 + 2 * i / nu, j / nv; e = (1 - abs(u) ** 6) * (1 - abs(2 * v - 1) ** 14); q = abs(math.sin(math.pi * v * n)) ** .45; vs.append((u * a / 2, (v - .5) * l, g * (.25 + .55 * e * (.72 + .28 * q) - .12 * e * (1 - abs(u)) ** 1.5)))
        for j in range(nv):
            for i in range(nu): k = j * (nu + 1) + i; fs.append((k, k + 1, k + nu + 2, k + nu + 1)); uv.append([(vs[t][0], vs[t][1]) for t in fs[-1]])
        b = len(vs); C_ = list(range(nu + 1)) + [j * (nu + 1) + nu for j in range(1, nv + 1)] + [nv * (nu + 1) + i for i in range(nu - 1, -1, -1)] + [j * (nu + 1) for j in range(nv - 1, 0, -1)]
        for c in C_: x, y, z = vs[c]; vs.append((x * .97, y * .985, -g * .12))
        for i in range(len(C_)): i2 = (i + 1) % len(C_); fs.append((C_[i2], C_[i], b + i, b + i2)); uv.append(((0, 0), (.03, 0), (.03, g), (0, g)))
        fs.append(tuple(range(b, b + len(C_)))[::-1]); uv.append([(vs[t][0], vs[t][1]) for t in fs[-1]]); return poner(obj("al", vs, fs, mt, uv, suave=60), M)
    Me = marco((.118, 0, .27), (1, 0, .06), Z); Ma = marco((.315, 0, -.105), (.03, 0, 1), (-1, 0, 0)); O += [almohadon(.56, .42, .10, 4, "acolchado", Me), almohadon(.40, .42, .11, 3, "acolchado", Ma), almohadon(.17, .30, .09, 1, "acolchado", marco((.122, 0, .635), (1, 0, .02), Z)), barra("c", (.10, -.10, .50), (.105, -.10, .64), .010, "aluminio", 8), barra("c", (.10, .10, .50), (.105, .10, .64), .010, "aluminio", 8), bl((.02, .32, .18), "plastico_negro", (.106, 0, .635), .008)]
    # arnes de cinco puntos
    def correa(p, a=.045, mt="nylon_azul", nrm=None):
        S = []; P_ = [Vector(q) for q in p]
        for i, q in enumerate(P_): t = (P_[min(i + 1, len(P_) - 1)] - P_[max(i - 1, 0)]).normalized(); l = t.cross(Vector(nrm)).normalized(); n_ = l.cross(t).normalized(); S.append([q - l * a / 2, q + l * a / 2, q + l * a / 2 + n_ * .003, q - l * a / 2 + n_ * .003])
        return loft(S, mt, True, suave=30)
    c = Vector((.225, 0, .02)); O += [correa([(.13, s * .09, .52), (.200, s * .095, .45), (.213, s * .09, .28), (.218, s * .05, .10), tuple(c + Vector((0, s * .02, .03)))], nrm=(1, 0, 0)) for s in (-1, 1)] + [correa([(.13, s * .235, -.06), (.17, s * .19, -.015), tuple(c + Vector((0, s * .03, 0)))], nrm=(.7, 0, .7)) for s in (-1, 1)] + [correa([(.36, 0, -.02), (.28, 0, -.005), tuple(c + Vector((.0, 0, -.03)))], nrm=(.6, 0, .8))]
    Mc = marco(c + Vector((.004, 0, 0)), (1, 0, .3)); O += [disco(.036, .016, "inox_usado", 20, M=Mc), bl((.05, .012, .010), "plastico_rojo", M=Mc @ Tr(0, 0, .018) @ Rot(35), b=.002)] + [bl((.052, .035, .008), "inox_usado", M=marco((.2175, s * .068, .19), (1, 0, 0)), b=.002) for s in (-1, 1)]
    # apoyapies, palanca, botiquin y manija
    O += [bl((.17, .42, .012), "chapa_diamante", (.70, 0, -.535), .003), bl((.012, .42, .035), "aluminio", (.784, 0, -.522), .003)] + [bl((.012, .012, .10), "goma", (.70, s * .10, -.50), .003) for s in (-1, 1)] + [tubo("co", [(.66, s * .16, -.53), (.68, s * .16, -.46), (.70, s * .05, -.46), (.69, s * .04, -.53)], .009, "goma", 6, curva=.03) for s in (-1, 1)]
    O += [poner(torno("p", [(.024, 0), (.024, .02), (.012, .03), (.009, .10), (.018, .115), (.020, .165), (.012, .18), (0, .18)], ["goma"] * 3 + ["goma"] * 4, 14, suave=40), Tr(.41, -.27, .215) @ Rot(8, "Y")), bl((.07, .05, .05), "aluminio_negro", (.41, -.27, .195), .006)] + asa(.40, .06, .013, "pintura_amarilla", cara(.10, 0, .75) @ Tr(0, 0, 0)) + [barra("a", (.0, s * .18, .74), (.11, s * .18, .75), .012, "aluminio", 8) for s in (-1, 1)]
    O += [bl((.09, .16, .20), "plastico_naranja", (.055, -.33, .15), .012), bl((.02, .06, .03), "plastico_negro", (.105, -.33, .19), .004), bl((.07, .035, .22), "aluminio", (.045, .31, .10), .005)] + botella(.045, .30, "pintura_verde", Tr(.085, .33, -.02), 18)
    Mr = marco((.110, 0, .30), (-1, 0, 0)); O += [calm("max_carga", cara(.0105, 0, -.24), .06), calm("polvo_gris", marco((.70, .02, -.5285), Z), .15), calm("mano", marco((.232, .10, .30), (1, 0, .1)), .09), calm("serie_6", cara(.0105, -.18, .42), .025), calm("polvo_gris", marco((.33, .08, -.036), Z), .16), cinta(.11, .045, "cinta_plata", marco((.1985, -.13, .20), (1, 0, .06)) @ Rot(50), sem=2), cinta(.10, .06, "tela_naranja", marco((.35, -.12, -.034), Z) @ Rot(15), sem=7)]
    return [armar("asiento_exterior", O, ao=.14)]

if __name__ == "__main__": P.main()

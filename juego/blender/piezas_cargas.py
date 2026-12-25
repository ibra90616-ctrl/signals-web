#!/usr/bin/env python3
"""Paquete "cargas": cubesat, dispensador, satelites, telescopio espacial, rovers, modulo de base, planta ISRU, perforadora, estacion
cientifica, contenedor y bandera. Usa el KIT de piezas_avionica.py y las piezas comunes de piezas_tripulacion.py y piezas_aterrizaje.py.
Uso: python3 piezas_cargas.py  |  python3 piezas_cargas.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_aterrizaje import *   # trae tambien piezas_avionica (KIT) y piezas_tripulacion
P = Paquete("cargas")
X = (1, 0, 0); Y = (0, 1, 0); Z = (0, 0, 1)

# =========================================================== comunes de satelites ===========================================================
def adaptador(D, h, rt, mt="librea", n=12, lados=64, venas=True):
    """Cono de union con el lanzador: base al diametro exacto, piel pintable con costillas y banda de sujecion arriba."""
    R = D / 2; e = D * .012; C = [(R - e, .034), (rt + e, h - .02)]; inc = math.degrees(math.atan2(C[0][0] - C[1][0], C[1][1] - C[0][1])); O = [torno("a", [(R - e * 4, .0), (R - .003, 0), (R, .003), (R, .026), (R - .003, .029), (R - e, .034)], "aluminio", lados, suave=30), torno("c", C, mt, lados), torno("c", [(q - .006, z) for q, z in C][::-1], "aluminio", lados), pern_cil(R - .001, .0145, n * 3, D * .004)]
    O += [torno("b", [(rt - e, h - .030), (rt + e * 1.9, h - .026), (rt + e * 2.4, h - .018), (rt + e * 2.4, h - .004), (rt + e * 1.9, h), (rt - e, h)], "aluminio", lados, suave=30), repetir(bl((D * .030, D * .034, .034), "titanio", (rt + e * 2.2, 0, h - .013), .004), [Rot(120 * i + 20) for i in range(3)]), repetir(barra("t", (rt + e * 2.8, -D * .05, h - .012), (rt + e * 2.8, D * .05, h - .012), .004, "acero", 6), [Rot(120 * i + 20) for i in range(3)])]
    if venas: O += [repetir(nervio(C, .045, h - .035, D * .012, D * .006, mt, 0), [Rot(360 * (i + .5) / n) for i in range(n)], 20), pern([mc(interp(C, z), 360 * i / n + d, z, inc) for i in range(n) for d in (6, -6) for z in (.048, h - .042)], D * .0028)]
    return O
def ala_sat(id, w, h, tramos, xh, z, nx=2, nz=3, sem=0, t=.022, yh=None, solo=False, **k):
    """Dos alas simetricas con tramos encadenables. Bisagra en el canto -Y para que plegadas apoyen planas contra las caras +-X."""
    O, e = tramo_solar(w, h, t=t, nx=nx, nz=nz, sem=sem, **k); y = -w / 2 if yh is None else yh; eng = [("panel" if solo else "panel0", (xh, y, z))] + ([] if solo else [("panel1", (-xh, y, z), qm(Rot(180, "Y")))]); return eng, armar(id + "__panel", O, e, ao=.12)
def mecanismo_ala(xh, y, z, h, lado=1):
    """Accionador del ala: caja con eje, dos orejas y cable en rulo."""
    s = lado; O = [bl((.05, .10, h * .30), "aluminio", (s * (xh - .030), y + .02, z), .006), cil_eje(.022, h * .40, "titanio", Tr(s * xh, y, z), 14)] + [bl((.075, .032, .05), "aluminio", (s * (xh - .022), y + .012, z + q * h * .36), .006) for q in (-1, 1)]; O.append(tubo("m", [(s * (xh - .04), y + .06, z - h * .10), (s * (xh - .01), y + .05, z - h * .06), (s * (xh + .004), y + .024, z)], .007, "hollin", 6, curva=.02)); return O
def reflector_p(R, F, frente="pintura_blanca", dorso="carbono_mate", M=None, n=48, cost=8, patas=3, sub=True, bocina=True, h0=0.0):
    """Reflector parabolico que mira a +Z con vertice en el origen: costillas, tripode, subreflector y bocina."""
    pf = paraboloide(R, F, 0, 8); t = max(.004, R * .012); zf = lambda r: r * r / 4 / F; O = [torno("r", [(r, z + t) for r, z in pf][::-1], frente, n, suave=60), torno("r", pf, dorso, n, suave=60), torno("b", [(R, pf[-1][1]), (R + t, pf[-1][1] + t * .2), (R + t, pf[-1][1] + t * 1.2), (R, pf[-1][1] + t)], "aluminio", n, suave=40)]
    if cost: c = [(R * k, zf(R * k)) for k in (.14, .4, .7, .97)]; O.append(repetir(placa("c", [(r, z + t * .3) for r, z in c] + [(r, z - R * (.13 - .11 * (r / R))) for r, z in c[::-1]], t * .9, dorso, "XZ"), [Rot(360 * i / cost) for i in range(cost)])); O.append(torno("m", [(0, -R * .16), (R * .16, -R * .15), (R * .16, R * .0)], "aluminio", 20, suave=30))
    if sub:
        zs = F * .84; rs = R * .15; O += [torno("s", [(0, zs - rs * .45), (rs * .5, zs - rs * .32), (rs, zs), (rs, zs + rs * .12), (rs * .5, zs + rs * .3), (0, zs + rs * .32)], [frente, frente, "aluminio", "aluminio", "aluminio"], 24, suave=40)]
        O += [repetir(barra("p", (R * .72, 0, zf(R * .72) + t), (rs * .9, 0, zs + rs * .1), R * .011, "carbono", 6), [Rot(360 * i / patas + 30) for i in range(patas)], 60)]
    if bocina: rb = R * .075; O.append(torno("f", [(rb * 1.1, t), (rb * 1.1, rb * 2), (rb * .75, rb * 2.4), (rb * .75, rb * 3.6), (rb * 1.25, rb * 5.2), (rb * 1.1, rb * 5.2), (rb * .6, rb * 3.6), (0, rb * 3.4)], ["aluminio", "aluminio", "aluminio_oro", "aluminio_oro", "aluminio_oro", "hollin", "hollin"], 18, suave=35))
    return poner(O, M) if M is not None else O
def horquilla(p, d, r, l, mt="aluminio"):
    """Cardan corto entre un punto de apoyo y una antena que mira a d."""
    p = Vector(p); return [torno_en([(r * 1.7, 0), (r * 1.7, r * .5), (r, r * .8), (r, l * .55), (r * 1.4, l * .6), (r * 1.4, l), (0, l)], ["aluminio", "aluminio", "aluminio_oro", mt, mt, mt], marco(p, d), 20)]
def rastreador(M, r=.06, l=.20):
    """Rastreador de estrellas con parasol negro."""
    return poner([bl((r * 2.2, r * 2.0, r * 1.3), "aluminio", (0, 0, r * .65), r * .1), torno("p", [(r * .75, r * 1.3), (r * .8, r * 1.8), (r * .62, r * 2.0), (r * 1.1, l), (r * 1.02, l), (r * .55, r * 2.1), (0, r * 1.9)], ["aluminio_negro", "mli_negro", "mli_negro", "pintura_negra", "hollin", "vidrio_oscuro"], 22, suave=35)], M)
def propulsorcito(M, r=.02): return tobera(r * .28, r, r * 2.2, "inconel", 14, 5, M @ Tr(0, 0, r * .8)) + [bl((r * 3.2, r * 3.2, r * .7), "aluminio", M=M @ Tr(0, 0, r * .2), b=r * .2)]
def osr(w, h, nx, nz, M, sem=0, marco_=True):
    """Radiador de espejitos (OSR): grilla de losetas espejadas con algunas cambiadas."""
    r = random.Random(sem); a, b = w / nx, h / nz; G = {}
    for i in range(nx):
        for j in range(nz): G.setdefault(r.choices(("espejo", "pintura_blanca", "pintura_crema"), (22, 2, 1))[0], []).append(M @ Tr(-w / 2 + a * (i + .5), -h / 2 + b * (j + .5), .012 + r.uniform(0, .0008)))
    return ([bl((w + .03, h + .03, .020), "aluminio", M=M @ Tr(0, 0, .0), b=.003)] if marco_ else []) + [repetir(bl((a * .965, b * .965, .003), m, b=.0008), L_) for m, L_ in G.items()]
def helice_ant(r, h, vueltas, rh, mt="cobre", M=None, n=7, lados=4, mastil="plastico_blanco"):
    """Antena helicoidal: plato de masa, mastil dielectrico y conductor en espiral (se afina arriba)."""
    N = int(vueltas * n); p = [pol(r * (1 - .35 * i / N), 360 / n * i, r * .5 + (h - r * .5) * i / N) for i in range(N + 1)]; O = [torno("p", [(0, 0), (r * 1.45, 0), (r * 1.5, r * .1), (r * 1.5, r * .55), (r * 1.42, r * .55), (r * 1.42, r * .16), (0, r * .16)], "aluminio", 22, suave=30), torno("m", [(r * .30, r * .1), (r * .22, h), (0, h * 1.01)], mastil, 8, suave=40), tubo("h", p, rh, mt, lados)]
    O += [repetir(bl((r * .9, r * .10, r * .10), mastil, (r * .45, 0, 0)), [Rot(137 * k) @ Tr(0, 0, r * .8 + (h - r) * k / 6) for k in range(6)])]; return poner(O, M) if M is not None else O

# =========================================================== CUBESAT Y DISPENSADOR ===========================================================
def cubesat3u(antenas=True, sem=0):
    """Unidad de 10 x 10 x 34 cm centrada en el eje, z de 0 a .34."""
    a, L = .05, .34; O = []; F = lambda k: mc(a - .0042, 90 * k, L / 2)
    O.append(repetir(bl((.0085, .0085, L), "aluminio_negro", (a - .00425, a - .00425, L / 2), .001), [Rot(90 * k) for k in range(4)])); O.append(repetir(bl((.0095, .0095, .007), "aluminio", (a - .00425, a - .00425, 0), .0012), [Rot(90 * k) @ Tr(0, 0, z) for k in range(4) for z in (.0035, L - .0035)])); O += [bl((.088, .088, L - .014), "aluminio_negro", (0, 0, L / 2), .001)]
    for k in range(4):
        for u in range(3):
            z = -.108 + .108 * u; q = (k * 3 + u + sem) % 7
            if (k, u) == (3, 2): O += [bl((.082, .100, .0022), "aluminio_negro", M=F(k) @ Tr(0, z, .0012), b=.0005), torno_en([(.016, 0), (.016, .010), (.0135, .0105), (.0135, .004), (0, .004)], ["aluminio", "aluminio", "aluminio", "vidrio_oscuro"], F(k) @ Tr(-.012, z + .012, .0022), 24), bl((.018, .018, .0018), "plastico_blanco", M=F(k) @ Tr(.024, z - .030, .003), b=.0004)] + conector(.0052, "aluminio_oro", F(k) @ Tr(.025, z + .030, .002), 10); continue
            O += [bl((.082, .102, .0020), ("pintura_negra", "pintura_negra", "plastico_verde")[u] if k == 2 else "pintura_negra", M=F(k) @ Tr(0, z, .0010), b=.0004)] + [celdas(.0385, .070, "panel_solar", (sx * .0202, z - .008, .0023), .0385, F(k)) for sx in (-1, 1)]; O += [bl((.0345, .064, .0004), "vidrio_oscuro" if q == 3 else "panel_solar", M=F(k) @ Tr(sx * .0202, z - .008, .0025)) for sx in ((-1, 1) if q == 3 else ())] + [bl((.012, .006, .002), "aluminio_oro", M=F(k) @ Tr(-.028 + .028 * j, z + .038, .003)) for j in range(3)] + [bl((.006, .003, .0016), "hollin", M=F(k) @ Tr(-.014 + .028 * j, z + .044, .0028)) for j in range(2)]
        O.append(pern([F(k) @ Tr(x, y, .0016) for x in (-.0365, .0365) for y in (-.155, -.056, .052, .155)], .0017, mt="inox_usado"))
    # tapa superior: lente de la camara y antena de parche; inferior: contactos y resortes de separacion
    T = Tr(0, 0, L - .008); O += [bl((.083, .083, .004), "aluminio_negro", M=T, b=.0006), torno_en([(.0235, .002), (.0235, .0075), (.0205, .0078), (.0205, .003), (.014, .002), (0, .0035)], ["aluminio_negro", "aluminio", "aluminio_negro", "aluminio_negro", "vidrio_oscuro"], T @ Tr(-.010, -.008), 28), bl((.022, .022, .0025), "plastico_blanco", M=T @ Tr(.026, .026, .003), b=.0005), bl((.010, .010, .0012), "cobre", M=T @ Tr(.026, .026, .0045)), torno_en([(.0045, 0), (.0045, .004), (0, .0045)], ["aluminio_negro", "vidrio_oscuro"], T @ Tr(.030, -.030, .002), 12)]
    O += [bl((.083, .083, .004), "aluminio_negro", (0, 0, .008), .0006), repetir(torno("r", [(.0035, -.004), (.0035, .002), (0, .002)][::1], "laton", 8), [Rot(90 * k) @ Tr(.032, 0, .006) for k in range(2)]), bl((.034, .012, .003), "plastico_negro", (0, -.018, .0055), .0005)]
    if antenas:   # cuatro flejes de cinta metrica desplegados
        for k in range(4): w = .0035; S = [[(.043 + .150 * t, -w, .0165 + .0035 * abs(1) - .012 * t * t), (.043 + .150 * t, 0, .0165 - .012 * t * t), (.043 + .150 * t, w, .0165 + .0035 - .012 * t * t)] for t in (0, .25, .5, .75, 1)]; q = loft(S, "pintura_amarilla" if k != 2 else "acero", False, suave=60); q2 = copia(q); q2.data.flip_normals(); q2.data.transform(Tr(0, 0, -.0003)); O += [poner(o, Rot(90 * k)) for o in (q, q2, bl((.008, .012, .008), "plastico_negro", (.044, 0, .0165), .001))]
    return O

@P.pieza("cubesat")
def cubesat():
    D, L = medidas("cubesat"); O = cubesat3u(); xh, y = .0515, -.046
    F = lambda k: mc(.05 - .0042, 90 * k, L / 2); O += [calm("peg_marte", F(1) @ Tr(0, .052, .0036), .0062), calm("serie_0", F(2) @ Tr(-.012, .159, .0022), .005), calm("cinta_4", F(2) @ Tr(0, -.056, .0036) @ Rot(3), .009), calm("retirar", F(3) @ Tr(.0, .066, .0026), .010), cinta(.030, .009, "mli_ambar", F(1) @ Tr(-.020, -.056, .0032) @ Rot(-14), g=.0003, sem=2), calm("mano", F(0) @ Tr(.012, -.10, .0032), .030)]
    O += [cil_eje(.0022, .020, "titanio", Tr(s * xh, y, L / 2 + q), 8) for s in (-1, 1) for q in (-.11, .11)] + [bl((.006, .008, .016), "aluminio", (s * (xh - .003), y + .003, L / 2 + q), .001) for s in (-1, 1) for q in (-.11, .11)]
    # ala: tramos de 9 cm con celdas grandes
    w, h, t = .092, .320, .0022; r = random.Random(4); G = marco((w / 2, -t / 2, 0), (0, -1, 0)); A = [bl((w - .004, t, h), "pintura_negra", (w / 2, 0, 0), .0005)] + [celdas(.0405, .071, "panel_solar", (sx * .0212, -h / 2 + .043 + .078 * j, .0003), .0405, G) for sx in (-1, 1) for j in range(4)] + [bl((.036, .064, .0003), "vidrio_edificio", M=G @ Tr(.0212, -h / 2 + .043 + .078, .0004))] + [bl((.010, .004, .001), "aluminio_oro", M=G @ Tr(-.03 + .02 * j, h / 2 - .006, .0005)) for j in range(4)]
    B_ = marco((w / 2, t / 2, 0), (0, 1, 0)); A += [bl((.070, .003, .0012), "aluminio", M=B_ @ Tr(0, q, .0006)) for q in (-.12, .12)] + [bl((.050, .070, .0008), "circuito", M=B_ @ Tr(0, .055, .0004)), bl((.060, .0022, .0009), "cobre", M=B_ @ Tr(0, -.02, .0005)), bl((.060, .0022, .0009), "cobre", M=B_ @ Tr(0, -.03, .0005))] + [bl((.020, .012, .002), "hollin", M=B_ @ Tr(.02, .08, .001), b=.0004), calm("inspeccion", B_ @ Tr(-.012, -.08, .0005), .010)] + [cil_eje(.0020, .018, "titanio", Tr(x, 0, q), 8) for x, q in ((0, -.09), (0, .09), (w, -.07), (w, .07))]
    return [armar("cubesat", O, pila(L, ("panel0", (xh, y, L / 2)), ("panel1", (-xh, y, L / 2), qm(Rot(180, "Y")))), extra=dict(tramos=2, dobla=90), ao=.03), armar("cubesat__panel", A, [("sig", (w, 0, 0)), ("sol", (w / 2, -t / 2, 0), qz((0, -1, 0)))], ao=.02)]

@P.pieza("dispensador_cubesats")
def dispensador_cubesats():
    D, L = medidas("dispensador_cubesats"); R = D / 2; f = lambda z: min(1, max(0, z / L)); O = []; eng = []; rc = .125
    for z in (0, L - .03): O += [aro(R - .07, R, z, z + .03, "aluminio", 64, .004), pern_cil(R - .001, z + .015, 24, .0055, fase=7.5), repetir(bl((R - .07 - rc, .035, .026), "aluminio", ((R - .07 + rc) / 2, 0, z + .015), .004), [Rot(60 * i) for i in range(6)])]
    O += [lin(torno("n", [(rc, .004), (rc, L - .004)], "librea", 40)), lin(torno("n", [(rc - .006, .004), (rc - .006, L - .004)][::-1], "aluminio", 40)), pern_circ(R - .035, L, 24, .007)]
    O.append(lin(repetir(bl((.032, .032, L - .05), "aluminio", (R - .040, 0, L / 2), .005), [Rot(60 * i + 0) for i in range(6)])))
    # dos pisos de seis lanzadores radiales con tapa a resorte
    bw, bh, bl_ = .148, .148, .335; r = random.Random(5); k = 0
    for j, z in enumerate((.170, L - .170)):
        for i in range(6):
            a = 60 * i + 30; M = mc(R - .022, a, z); q = []; mt = "aluminio_negro" if (i + j) % 5 else "aluminio"; abierta = (j, i) == (1, 5); vacia = (j, i) == (0, 0)
            q += [bl((bw, .006, bl_), mt, M=M @ Tr(0, s * bh / 2, -bl_ / 2 - .008), b=.001) for s in (-1, 1)] + [bl((.006, bh, bl_), mt, M=M @ Tr(s * bw / 2, 0, -bl_ / 2 - .008), b=.001) for s in (-1, 1)] + [bl((bw, bh, .006), mt, M=M @ Tr(0, 0, -bl_ - .006), b=.001)] + [marco2d(rect_red(bw + .012, bh + .012, .006, 2), rect_red(bw - .014, bh - .014, .003, 1), .010, "aluminio", .001, -.012, M)]
            q += [bl((.010, bh * .8, .016), mt, M=M @ Tr(s * bw / 2 + s * .004, 0, -.05 - .06 * u), b=.002) for s in (-1, 1) for u in range(5)]; T = M @ Tr(-bw / 2, 0, .004) @ Rot(-118 if abierta else 0, "Y"); q += [bl((bw, bh, .008), "librea" if not abierta else "aluminio", M=T @ Tr(bw / 2, 0, 0), b=.002), bl((bw * .62, bh * .62, .003), "librea", M=T @ Tr(bw / 2, 0, .005), b=.001), cil_eje(.006, bh * .8, "titanio", M @ Tr(-bw / 2 - .004, 0, .002) @ Rot(90, "X"), 10), tubo("r", [M @ Vector((-bw / 2 - .004 + .008 * math.cos(u * .9), -.030 + .0024 * u, .002 + .008 * math.sin(u * .9))) for u in range(26)], .0013, "acero", 4)]
            q += [bl((.018, .040, .018), "titanio", M=M @ Tr(bw / 2 - .002, 0, .006), b=.003)] + [c for c in conector(.0065, "plastico_rojo" if (i, j) == (2, 1) else "aluminio_oro", M @ Tr(bw / 2 - .002, .045, .004), 8)]
            if abierta: q.append(bl((bw - .016, bh - .016, .004), "hollin", M=M @ Tr(0, 0, -.30))); q += [poner(o, M @ Tr(0, 0, -.245)) for o in cubesat3u(False, 2)]
            q.append(cable(M @ Vector((bw / 2 - .002, .045, .020)), M.to_3x3() @ Vector((1, .5, .6)), pol(rc + .002, a + 26, z), pol(1, a + 26), .0035, "hollin", .35, 8)); O.append(zc(q, f(z))); eng.append((f"sale{k}", tuple(M @ Vector((0, 0, .02))), qm(M))); k += 1
    O += [zc(caja_elec(.16, .13, .05, "aluminio_negro", 4, M=mc(rc, 0, L / 2), raro=2), .5), zc(tubo("m", [pol(rc + .012, a, L / 2) for a in range(0, 360, 12)], .008, "hollin", 6, cerrado=True), .5)]
    m = lambda i, j: mc(R - .022, 60 * i + 30, (.170, L - .170)[j]) @ Tr(0, 0, .0067); O += [zc(calm(n_, m(i, j) @ Tr(0, y), h), f((.170, L - .170)[j])) for n_, i, j, y, h in (("explosivo", 5, 0, .01, .060), ("retirar", 0, 0, 0, .028), ("serie_9", 0, 1, 0, .026), ("inspeccion", 1, 0, -.01, .026), ("num_3", 1, 1, 0, .06), ("peg_cohete", 4, 0, 0, .075), ("cinta_1", 3, 1, 0, .024), ("num_7", 2, 1, 0, .06))]
    O += [zc(cinta(.10, .022, "mli_ambar", mc(R - .022, 330, .170) @ Tr(0, .050, .0066) @ Rot(8), sem=1), f(.17)), calc("placa_general", R + .0003, 60, .015, .018)]
    return [armar("dispensador_cubesats", O, pila(L, *eng), f, L, ao=.12)]

# =========================================================== SATELITES ===========================================================
@P.pieza("satelite_com")
def satelite_com():
    D, L = medidas("satelite_com"); O = adaptador(D, .30, .66); hx, hy, z0, z1 = .78, .74, .36, 3.12; zc_ = (z0 + z1) / 2; h = z1 - z0
    # cuerpo: manta dorada adelante y atras, radiadores de espejos en +-X, cubiertas de panal
    O += [caja_mli((2 * hx - .04, 2 * hy, h), "mli_oro", (0, 0, zc_), n=16, rho=.05, amp=.022, sem=2)] + [bl((2 * hx, 2 * hy - .04, .035), "aluminio", (0, 0, z), .006) for z in (z0 + .005, z1 + .005)] + [torno("t", [(.60, .28), (.60, z0)], "carbono", 40)]
    for s in (-1, 1): O += osr(2 * hy - .10, h - .16, 6, 11, marco((s * (hx + .004), 0, zc_), (s, 0, 0)), 3 + s); O += [tubo("c", [(s * (hx + .022), y, z0 + .06), (s * (hx + .022), y, z1 - .06)], .012, "aluminio", 6) for y in (-.49, 0, .245)]
    wp, hp = 1.38, 2.35; eng, ala = ala_sat("satelite_com", wp, hp, 4, hx + .062, 1.80, 3, 3, 7); O += [o for s in (-1, 1) for o in mecanismo_ala(hx + .062, -wp / 2, 1.80, 1.5, s)]
    # motor de apogeo y propulsores de actitud
    O += tobera(.030, .155, .30, "niobio", 32, 9, Tr(0, 0, .335) @ Rot(180, "X")) + [torno("c", [(.05, .33), (.09, .36), (.09, .44)], "titanio", 20)]; O += [c for sx in (-1, 1) for sy in (-1, 1) for c in propulsorcito(marco((sx * (hx - .06), sy * (hy - .06), z0 - .012), (sx * .5, sy * .5, -1)), .030)]
    # antena principal sobre la cubierta de Tierra, dos reflectores laterales, bocinas y omnis
    dg = Vector((0, -.20, 1)).normalized(); pv = Vector((0, .04, 3.42)); O += horquilla((0, .04, z1 + .02), Z, .085, .30) + reflector_p(.93, .66, "pintura_blanca", "carbono_mate", marco(pv + dg * .12, dg), 60, 12, 4)
    for s in (-1, 1):
        d = Vector((0, s * .90, .44)).normalized(); p = Vector((0, s * (hy + .015), 2.28)); O += horquilla(p, (0, s, 0), .060, .15) + reflector_p(.56, .40, "aluminio" if s > 0 else "pintura_blanca", "carbono_mate", marco(p + Vector((0, s * .175, 0)) + d * .085, d), 48, 8, 3)
    for i, (x, y) in enumerate(((-.62, -.55), (-.62, .55), (.62, .56), (.62, -.56))): O += [torno_en([(.055, 0), (.055, .05), (.030, .07), (.030, .13), (.085 - .02 * (i % 2), .33), (.078 - .02 * (i % 2), .33), (.024, .12), (0, .12)], ["aluminio", "aluminio", "aluminio_oro", "aluminio_oro", "aluminio_oro", "hollin", "hollin"], Tr(x, y, z1 + .02) @ Rot((-6, 5, 0, 8)[i], "X"), 22), tubo("g", [(x, y, z1 + .06), (x * .75, y * .8, z1 + .05), (x * .4, y * .5, z1 + .05)], .014, "cobre", 6, curva=.06)]
    O += [barra("o", (.30, .62, z1), (.30, .62, L - .16), .012, "carbono", 8), torno_en([(.020, 0), (.020, .10), (.010, .16), (0, .16)], "plastico_blanco", Tr(.30, .62, L - .16), 12)] + rastreador(marco((-.30, .60, z1 + .02), (-.25, .5, 1)), .060, .21) + rastreador(marco((-.10, .62, z1 + .02), (.25, .5, 1)), .060, .21)
    for a, b, m in (((-.45, -.45), (.16, .12, .08), "aluminio_negro"), ((.40, -.40), (.20, .16, .10), "mli_negro"), ((.10, .35), (.18, .12, .07), "aluminio")): O.append(bl(b, m, (*a, z1 + .02 + b[2] / 2), .006))
    # equipos, costuras de cinta, conector umbilical, remiendos y rotulos en las caras de manta
    FY = lambda s, x, z, e=0: marco((x, s * (hy + .006 + e), z), (0, s, 0)); O += [cinta(w, .045, "mli_ambar", FY(s, x, z, .006) @ Rot(g), sem=i) for i, (s, x, z, w, g) in enumerate(((-1, 0, 1.05, 1.4, 0), (-1, 0, 1.75, 1.4, 0), (1, 0, 1.05, 1.4, 0), (1, 0, 1.75, 1.4, 0), (-1, -.40, 1.40, .62, 90), (1, .32, 1.40, .62, 90)))]
    O += [bl((.34, .22, .05), "aluminio", M=FY(-1, .42, .68, .01), b=.006)] + [c for i in range(6) for c in conector(.026, "plastico_rojo" if i == 4 else "aluminio_oro", FY(-1, .42 - .10 + .10 * (i % 3), .68 - .05 + .10 * (i // 3), .035))] + [disco(.045, .05, "laton", 16, M=FY(-1, x, .62, .0)) for x in (-.45, -.32)] + [cinta(.22, .13, "cinta_plata", FY(1, -.36, .74, .008) @ Rot(17), sem=9), cinta(.15, .09, "mli_plata", FY(-1, -.50, 2.75, .010) @ Rot(-28), sem=8)]
    O += [calm("umbilical", FY(-1, .42, .68, .0355) @ Tr(0, -.098), .018), calm("retirar", FY(-1, -.38, .74, .02), .045), calm("placa_general", FY(1, .45, .62, .016), .11), calm("alto_voltaje", FY(1, .10, .64, .016), .11), calc("serie_0", interp([(1.17, .034), (.68, .28)], .15) + .003, -90, .15, .075, 0, R2=.68, z2=.28)]
    return [armar("satelite_com", O, pila(L, *eng), extra=dict(tramos=4, dobla=90), ao=.55), ala]

@P.pieza("satelite_tierra")
def satelite_tierra():
    D, L = medidas("satelite_tierra"); O = adaptador(D, .19, .37, n=10); ri = .455; z0, z1 = .225, 1.04; h = z1 - z0; zc_ = (z0 + z1) / 2; F = lambda i, x=0, y=0, z=0: mc(ri, 60 * i, zc_) @ Tr(x, y, z)
    hexag = [tuple(pol(ri / math.cos(gr(30)), 60 * i + 30).xy) for i in range(6)]; O += [plancha(hexag, .024, "aluminio", .003, z) for z in (z0, z1 - .024)] + [plancha([(x * .93, y * .93) for x, y in hexag], h - .03, "carbono_mate", 0, z0 + .015)]
    for i in range(6): O.append(caja_mli((ri * 1.06, h - .06, .045), ("mli_negro", "mli_plata", "mli_negro", "mli_negro", "mli_plata", "mli_negro")[i], n=8, rho=.016, amp=.007, sem=i, M=F(i, 0, 0, -.018)))
    O.append(repetir(bl((.030, .040, h - .05), "aluminio", (ri / math.cos(gr(30)) - .012, 0, zc_), .004), [Rot(60 * i + 30) for i in range(6)]))
    # telescopio: tubo con manta negra, parasol cortado al sesgo, difragmas, espejo y araña del secundario
    Rt = .395; zt = 1.98; n = 48; O += [torno("t", [(.30, z1 - .01), (.33, z1 + .03), (Rt + .02, z1 + .06), (Rt + .02, z1 + .09), (Rt, z1 + .10)], "aluminio", n, suave=30), arrugar(torno("t", [(Rt, z1 + .095 + (.62) * i / 7) for i in range(8)], "mli_negro", n, suave=60), .008, .09, 2), torno("a", [(Rt, 1.735), (Rt + .014, 1.740), (Rt + .014, 1.775), (Rt, 1.780)], "aluminio", n, suave=30)]
    cor = lambda a, r: (r * math.cos(a), r * math.sin(a), zt - .16 * math.sin(a) - .02); S = lambda r, m, inv: loft([[(r * math.cos(TAU * k / n), r * math.sin(TAU * k / n), 1.76) for k in range(n + 1)], [cor(TAU * k / n, r) for k in range(n + 1)]][::-1 if inv else 1], m, False, suave=60)
    O += [S(Rt, "librea", False), S(Rt - .014, "pintura_negra", True), loft([[cor(TAU * k / n, r) for k in range(n + 1)] for r in (Rt, Rt - .014)], "aluminio", False), torno("i", [(Rt - .014, 1.20), (Rt - .014, 1.78)][::-1], "pintura_negra", n)] + [torno("d", [(Rt - .014, z), (Rt - .058, z + .002), (Rt - .014, z + .006)], "hollin", n, suave=20) for z in (1.42, 1.56, 1.70)]
    pf = paraboloide(.345, .62, .055, 8); O += [torno("m", [(r, z + 1.24) for r, z in pf][::-1], "espejo", n, suave=60), torno("m", [(Rt - .014, 1.235), (.345, 1.288)], "hollin", n), torno("b", [(.055, 1.24), (.050, 1.46), (.044, 1.46), (.044, 1.24)], "pintura_negra", 20, suave=30), torno("s", [(0, 1.735), (.075, 1.738), (.085, 1.75), (.085, 1.80), (.06, 1.83), (0, 1.835)], ["espejo", "pintura_negra", "pintura_negra", "mli_negro", "mli_negro"], 24, suave=35)] + [repetir(bl((Rt - .095, .006, .050), "carbono_mate", ((Rt + .070) / 2, 0, 1.775)), [Rot(120 * i + 90) for i in range(3)])]
    # tapa de la boca abierta, rastreadores, antenas y propulsores
    H = marco((0, Rt + .022, zt - .17), (0, 1, .20), Z); O += [cil_eje(.014, .20, "titanio", marco((0, Rt + .020, zt - .165), X), 12), disco(Rt * .93, .018, "aluminio", 40, M=H @ Tr(0, -Rt * .92 - .02, .012)), torno_en([(0, .032), (Rt * .85, .031), (Rt * .85, .030)][::-1], "mli_plata", H @ Tr(0, -Rt * .92 - .02), 40)]; O[-1].data.flip_normals()
    O += rastreador(marco((Rt * math.cos(gr(35)), Rt * math.sin(gr(35)), 1.42), (.8, .55, .62)), .045, .17) + rastreador(marco((Rt * math.cos(gr(145)), Rt * math.sin(gr(145)), 1.42), (-.8, .55, .62)), .045, .17)
    w, hp = .74, .78; eng, ala = ala_sat("satelite_tierra", w, hp, 3, ri + .045, zc_, 2, 2, 3, t=.018); O += [o for s in (-1, 1) for o in mecanismo_ala(ri + .045, -w / 2, zc_, .55, s)]
    for s, i in ((-1, 5), (1, 4)): d = Vector((s * .30, -.65, -.35)).normalized(); p = F(i, 0, -.22, .01).to_translation(); O += horquilla(p, pol(1, 60 * i), .028, .075) + reflector_p(.115, .085, "aluminio", "carbono_mate", marco(p + pol(.095, 60 * i) + d * .03, d), 28, 0, 3)
    O += caja_elec(.26, .19, .075, "aluminio_negro", 3, alet=8, M=F(4, 0, .13, .006)) + caja_elec(.22, .16, .06, "pintura_blanca", 2, M=F(1, .02, .10, .006), raro=1) + [bl((.36, .28, .012), "pintura_blanca", M=F(1, 0, -.17, .010), b=.003), bl((.30, .22, .012), "aluminio", M=F(2, 0, 0, .010), b=.003), pern_rect(.27, .19, 3, 2, .005, z=.016, M=F(2))]
    O += [c for i in (1, 2, 4, 5) for c in propulsorcito(marco(pol(ri + .02, 60 * i, z0 - .004), pol(.45, 60 * i, -1)), .018)] + tobera(.014, .055, .11, "niobio", 22, 6, Tr(0, 0, z0 - .01) @ Rot(180, "X")) + [torno_en([(.032, 0), (.036, .008), (.036, .022), (0, .024)], ["aluminio", "aluminio", "plastico_blanco"], Tr(*pol(.40, 90, z1)), 18), helper_quad(Tr(*pol(.41, -90, z1)), .018, .09)]
    O += [calm("laser", F(2, .08, .02, .0165), .07), calm("placa_general", F(2, -.05, .02, .0165), .06), cinta(.22, .04, "mli_ambar", F(5, -.05, .20, .010) @ Rot(-20), sem=1), cinta(.13, .07, "cinta_plata", F(1, .14, -.31, .010) @ Rot(5), sem=4), calc("no_tocar", Rt + .0006, -70, 1.87, .030), calc("serie_3", Rt + .0006, -112, 1.86, .05), cinta_cil(Rt + .008, -40, 1.33, .20, .05, "mli_ambar", 70, sem=6), calc("polvo_gris", .56, -60, .10, .09, 0, R2=.40, z2=.17)]
    return [armar("satelite_tierra", O, pila(L, *eng), extra=dict(tramos=3, dobla=90), ao=.28), ala]
def helper_quad(M, r, h):
    """Antena cuadrifilar: cuatro hilos en media vuelta sobre una base."""
    q = tubo("q", [pol(r * (1 if i else .3) if i < 9 else 0, 22 * i, h * i / 9) for i in range(10)], r * .10, "cobre", 4); return poner(unir([repetir(q, [Rot(90 * i) for i in range(4)], 60), torno("b", [(r * 1.3, 0), (r * 1.3, r * .5), (0, r * .5)], "aluminio", 14, suave=30)]), M)

@P.pieza("satelite_meteo")
def satelite_meteo():
    D, L = medidas("satelite_meteo"); O = adaptador(D, .25, .54); hx, hy, z0, z1 = .58, .56, .30, 1.74; h = z1 - z0; zc_ = (z0 + z1) / 2
    O += [caja_mli((2 * hx, 2 * hy, h), "mli_plata", (0, 0, zc_), n=12, rho=.04, amp=.016, sem=5), torno("t", [(.48, .23), (.48, z0)], "carbono", 40)] + [bl((2 * hx + .02, 2 * hy + .02, .03), "aluminio", (0, 0, z), .005) for z in (z0, z1)]
    F = lambda n_, x=0, y=0, z=0: marco({"x": (hx, 0, zc_), "-x": (-hx, 0, zc_), "y": (0, hy, zc_), "-y": (0, -hy, zc_)}[n_], {"x": X, "-x": (-1, 0, 0), "y": Y, "-y": (0, -1, 0)}[n_]) @ Tr(x, y, z + .012)
    # radiometro de microondas: tambor giratorio con reflector inclinado sobre patas de carbono
    O += [torno("d", [(.30, z1), (.30, z1 + .05), (.36, z1 + .07), (.36, z1 + .09)], "aluminio_negro", 40, suave=30), arrugar(torno("d", [(.40, z1 + .09), (.42, z1 + .12), (.42, z1 + .20), (.42, z1 + .28), (.42, z1 + .36), (.40, z1 + .39)], "mli_negro", 44, suave=50), .007, .08, 3), torno("d", [(.40, z1 + .39), (0, z1 + .39)], "aluminio", 40)]
    d = Vector((-.80, 0, -.36)).normalized(); c = Vector((.46, 0, z1 + .84)); Mr = marco(c, d); O += reflector_p(.66, .62, "aluminio_oro", "carbono_mate", Mr, 60, 10, sub=False, bocina=False); zt = z1 + .39
    for y in (-.32, 0, .32): O.append(barra("p", (.18, y * .8, zt), tuple(Mr @ Vector((y, -.40 if y else -.02, (y * y + .16) / 2.48 - .004 if y else -.10))), .014, "carbono", 8))
    O += [barra("p", (-.20, s * .24, zt), tuple(Mr @ Vector((s * .50, .20, .11))), .012, "carbono", 8) for s in (-1, 1)]
    for i, (y, r) in enumerate(((-.17, .040), (-.06, .055), (.07, .045), (.17, .032))): O.append(torno_en([(r * .5, 0), (r * .5, .06), (r, .17), (r * .9, .17), (r * .4, .05), (0, .05)], ["aluminio_oro", "aluminio_oro", "aluminio_oro", "hollin", "hollin"], marco((-.10 + .02 * i, y, zt), (.50, 0, .85)), 18))
    O += [bl((.16, .22, .09), "mli_oro", (-.24, .0, zt + .045), .01), torno_en([(.09, 0), (.09, .012), (.075, .014), (0, .014)], ["aluminio", "aluminio", "espejo"], marco((-.30, .26, zt + .10), (.6, -.1, .5)), 22), barra("q", (-.30, .26, zt), (-.30, .26, zt + .10), .010, "aluminio", 6)]
    # camara principal (+Y): parasol rectangular, espejo de barrido y radiador frio
    M = F("y", -.06, .20); O += [bl((.66, .62, .20), "mli_oro", M=M @ Tr(0, 0, .10), b=.02), marco2d(rect_red(.44, .36, .02), rect_red(.38, .30, .012), .16, "aluminio_negro", .002, .19, M @ Tr(-.04, .06)), bl((.38, .30, .004), "hollin", M=M @ Tr(-.04, .06, .195)), bl((.30, .20, .012), "espejo", M=M @ Tr(-.04, .06, .27) @ Rot(35, "X"), b=.002), plancha([(-.25, -.02), (.25, -.02), (.21, .24), (-.21, .24)], .008, "mli_negro", 0, 0, M @ Tr(-.04, .25, .345) @ Rot(-28, "X"))] + osr(.60, .15, 6, 2, M @ Tr(0, -.215, .200), 4)
    M = F("y", .0, -.42); O += caja_elec(.30, .20, .10, "aluminio_negro", 3, alet=9, M=M @ Tr(-.25, 0)) + caja_elec(.26, .20, .09, "pintura_blanca", 2, M=M @ Tr(.18, 0), raro=0)
    # sondeador de barrido (-Y), pluma del magnetometro (-X), antena de bajada y seguidores
    M = F("-y", .12, .26); O += [bl((.50, .30, .16), "aluminio", M=M @ Tr(0, 0, .08), b=.01), poner(torno("s", [(0, -.21), (.13, -.21), (.13, .21), (0, .21)], "aluminio_negro", 28, suave=30), M @ Tr(0, 0, .19) @ Rot(90, "Y")), bl((.20, .075, .10), "espejo", M=M @ Tr(0, 0, .285), b=.004), bl((.24, .11, .05), "aluminio_oro", M=M @ Tr(0, 0, .275), b=.006)]
    p = F("-y", -.28, -.22, .0).to_translation(); d = Vector((-.25, -.85, .35)).normalized(); O += horquilla(p, (0, -1, 0), .038, .12) + reflector_p(.27, .19, "pintura_blanca", "carbono_mate", marco(p + Vector((0, -.15, 0)) + d * .05, d), 36, 6, 3); O += rastreador(F("-y", .42, -.10), .045, .16) + rastreador(F("-y", .42, .06 - .32) @ Rot(20, "X"), .045, .16)
    O += [cercha((-hx - .09, .30, .42), (-hx - .09, .30, 2.62), .085, .006, "carbono", 16, rd=.0035), torno_en([(.05, 0), (.05, .10), (.03, .12), (.03, .17), (0, .18)], ["mli_oro", "mli_oro", "aluminio", "aluminio"], Tr(-hx - .09, .30, 2.62), 16), bl((.12, .13, .10), "aluminio", (-hx - .04, .30, .42), .01), bl((.10, .12, .05), "aluminio", (-hx - .04, .30, 1.45), .008)] + osr(.62, 1.10, 4, 7, F("-x", .20, .0, .002), 8) + conector(.02, "aluminio_oro", F("-x", -.42, -.55)) + conector(.02, "plastico_rojo", F("-x", -.34, -.55))
    w, hp = 1.02, 1.28; eng, ala = ala_sat("satelite_meteo", w, hp, 4, hx + .058, zc_ - .06, 2, 3, 5, solo=True); O += mecanismo_ala(hx + .058, -w / 2, zc_ - .06, 1.0, 1); O += [bl((.012, .60, .86), "pintura_blanca", M=Tr(hx + .012, .12, zc_ + .02), b=.003), bl((.012, .20, .28), "pintura_crema", M=Tr(hx + .016, .26, zc_ + .22), b=.003)]
    O += tobera(.018, .080, .17, "niobio", 24, 7, Tr(0, 0, .27) @ Rot(180, "X")) + [c for sx in (-1, 1) for sy in (-1, 1) for c in propulsorcito(marco((sx * (hx - .05), sy * (hy - .05), z0 - .014), (sx * .4, sy * .4, -1)), .022)]
    O += [calm("inspeccion", F("y", .23, .50 - .28, .206) @ Tr(0, 0, 0), .035), calm("placa_general", F("-y", -.36, .50, .012), .08), cinta(.30, .06, "mli_ambar", F("-y", -.30, .20, .008) @ Rot(15), sem=2), cinta(.20, .12, "mli_oro", F("-y", .30, -.50, .010) @ Rot(-8), sem=6), cinta(.24, .05, "cinta_plata", F("y", .40, .10, .010) @ Rot(84), sem=7), calc("serie_5", .80, -90, .13, .055, 0, R2=.56, z2=.23), calm("no_tocar", F("-y", .12, .26, .0) @ Tr(0, -.12, .163), .022)]
    return [armar("satelite_meteo", O, pila(L, *eng), extra=dict(tramos=4, dobla=90), ao=.4), ala]

@P.pieza("satelite_navegacion")
def satelite_navegacion():
    D, L = medidas("satelite_navegacion"); O = adaptador(D, .23, .47); hx, hy, z0, z1 = .55, .54, .28, 1.30; h = z1 - z0; zc_ = (z0 + z1) / 2
    O += [caja_mli((2 * hx, 2 * hy, h), "mli_negro", (0, 0, zc_), n=12, rho=.035, amp=.014, sem=6), torno("t", [(.42, .21), (.42, z0)], "carbono", 40), bl((2 * hx + .02, 2 * hy + .02, .03), "aluminio", (0, 0, z0), .005)]
    F = lambda s, x=0, y=0, z=0: marco((0, s * hy, zc_), (0, s, 0)) @ Tr(x, y, z + .010)
    for s in (-1, 1): O += osr(.80, .66, 6, 5, marco((s * (hx + .004), .02, zc_), (s, 0, 0)), 12 + s)
    # granja de helices: cuatro internas, ocho externas y mastil central de enlace
    oc = [tuple(pol(.74, 45 * i + 22.5).xy) for i in range(8)]; O += [plancha(oc, .035, "aluminio", .005, z1 + .015), plancha([(x * .97, y * .97) for x, y in oc], .006, "mli_oro", 0, z1 + .049), pern([Tr(*pol(.70, 45 * i + d, z1 + .055)) for i in range(8) for d in (8, 22.5, 37)], .006)]; q = Tr(0, 0, z1 + .054)
    for i in range(4): O += helice_ant(.062, .62, 9, .0042, "cobre", q @ Tr(*pol(.215, 90 * i + 45)) @ Rot(31 * i))
    for i in range(8): O += helice_ant(.062, .62, 9, .0042, "cobre" if i != 5 else "laton", q @ Tr(*pol(.535, 45 * i)) @ Rot(57 * i))
    O += helice_ant(.034, L - z1 - .06, 17, .0030, "laton", q, n=6); O += [tubo("c", [pol(.215, 90 * i + 45, z1 + .062), pol(.32, 90 * i + 60, z1 + .062), pol(.45, 90 * i + 80, z1 + .062), pol(.535, 90 * i + 90, z1 + .062)], .006, "cobre", 5) for i in range(4)]
    # caras: reflector laser, relojes atomicos, electronica, antena S
    M = F(-1, -.22, .14); O += [plancha(rect_red(.40, .34, .02), .02, "aluminio", .002, 0, M), repetir(torno("e", [(.026, 0), (.026, .008), (.022, .010), (0, .003)], ["aluminio_negro", "aluminio_negro", "espejo"], 12, suave=30), [M @ Tr(-.15 + .06 * i + .03 * (j % 2), -.13 + .052 * j, .020) for i in range(6) for j in range(6) if i < 5 or j % 2 == 0])]
    O += caja_elec(.30, .22, .13, "aluminio_oro", 3, M=F(-1, .27, .22), mcon="aluminio_negro") + caja_elec(.30, .22, .13, "aluminio_oro", 3, M=F(-1, .27, -.12), mcon="aluminio_negro", raro=1) + [bl((.30, .16, .015), "pintura_blanca", M=F(-1, -.24, -.28), b=.003)] + conector(.022, "aluminio_oro", F(-1, -.16, -.28, .01)) + conector(.022, "aluminio_oro", F(-1, -.24, -.28, .01)) + conector(.022, "plastico_rojo", F(-1, -.32, -.28, .01))
    O += caja_elec(.42, .30, .11, "aluminio_negro", 4, alet=12, M=F(1, -.20, .18)) + caja_elec(.26, .26, .09, "pintura_blanca", 2, M=F(1, .27, .20)) + rastreador(F(1, .30, -.20) @ Rot(-15, "X"), .048, .17) + rastreador(F(1, .10, -.20) @ Rot(-15, "X"), .048, .17) + [helper_quad(F(1, -.26, -.24), .035, .17)]
    w, hp = .96, .92; eng, ala = ala_sat("satelite_navegacion", w, hp, 3, hx + .058, zc_, 3, 2, 9); O += [o for s in (-1, 1) for o in mecanismo_ala(hx + .058, -w / 2, zc_, .72, s)]
    O += tobera(.020, .095, .19, "niobio", 26, 7, Tr(0, 0, .25) @ Rot(180, "X")) + [c for sx in (-1, 1) for sy in (-1, 1) for c in propulsorcito(marco((sx * (hx - .05), sy * (hy - .05), z0 - .014), (sx * .4, sy * .4, -1)), .022)]
    O += [calm("radiacion", F(-1, .27, .22, .1305), .075), calm("placa_general", F(1, .27, .20, .0905), .065), calm("serie_2", F(1, -.20, .36, .010), .035), calm("cinta_6", F(-1, -.24, -.40, .008), .05), cinta(.26, .05, "mli_ambar", F(-1, .05, .42, .006) @ Rot(5), sem=2), cinta(.18, .10, "mli_plata", F(1, .38, -.02, .008) @ Rot(35), sem=5), cinta(.22, .05, "cinta_plata", F(1, -.02, -.42, .006) @ Rot(-12), sem=3), calc("serie_9", .71, -90, .12, .05, 0, R2=.49, z2=.21)]
    return [armar("satelite_navegacion", O, pila(L, *eng), extra=dict(tramos=3, dobla=90), ao=.3), ala]

# --------------------------------------------------------------- pila de satelites planos
def chata(sem=0, arriba=True):
    """Satelite plano recogido: chasis de 3,06 x 1,62 m, base en z=0, alto .205 (postes de apilado incluidos)."""
    w, d = 3.06, 1.62; O = [bl((w, d, .100), "aluminio", (0, 0, .062), .010), bl((w * .985, d * .97, .012), "aluminio_negro", (0, 0, .116), .003)]; O += [bl((w * .90, d * .93, .010), ("panel_solar_oro", "panel_solar", "panel_solar_oro", "panel_solar")[i], (0, 0, .128 + .0125 * i), .002) for i in range(4)] + [bl((w * .90, .05, .056), "carbono_mate", (0, s * d * .30, .150), .004) for s in (-1, 1)]
    O.append(repetir(torno("p", [(0, 0), (.040, 0), (.046, .006), (.046, .194), (.036, .204), (0, .205)], "titanio", 14, suave=30), [Tr(sx * (w / 2 - .055), sy * (d / 2 - .055)) for sx in (-1, 1) for sy in (-1, 1)]))
    for s in (-1, 1):   # cantos largos: huecos con equipos, conectores, ventanas de laser
        N = marco((0, s * d / 2, .062), (0, s, 0)); O += [bl((.62, .070, .012), "pintura_blanca", M=N @ Tr(-.98, 0, .004), b=.003), bl((.50, .066, .004), "hollin", M=N @ Tr(-.18, 0, .001)), bl((.30, .052, .030), "aluminio_oro", M=N @ Tr(-.22, 0, .006), b=.004), bl((.70, .072, .008), "pintura_blanca" if s > 0 else "mli_negro", M=N @ Tr(.60, 0, .004), b=.002)] + [torno_en([(.026, 0), (.026, .016), (.021, .018), (.018, .006), (0, .006)], ["aluminio_negro", "aluminio_negro", "hollin", "vidrio_dorado"], N @ Tr(x, .0, .008), 14) for x in (1.10, 1.17)] + [c for x in (.02, .08) for c in conector(.012, "aluminio_oro", N @ Tr(x, 0, .003), 8)]
    N = marco((-w / 2, .28, .062), (-1, 0, 0)); O += [torno_en([(.046, 0), (.046, .018), (.036, .020), (.034, .008), (.022, .008), (.020, .018), (0, .018)], ["inox_usado", "pintura_crema", "hollin", "cobre", "hollin", "hollin"], N, 20), bl((.46, .066, .010), "pintura_blanca", M=N @ Tr(.50, 0, .002), b=.002)]
    N = marco((w / 2, 0, .062), X); O += [bl((.60, .070, .010), "pintura_blanca", M=N @ Tr(-.30, 0, .002), b=.002), bl((.38, .066, .004), "hollin", M=N @ Tr(.34, 0, .001)), poner(torno("k", [(0, -.15), (.022, -.14), (.026, -.12), (.026, .12), (.022, .14), (0, .15)], "carbono", 12, suave=50), N @ Tr(.34, 0, .004) @ Rot(90, "Y"))]
    return plano(O)
@P.pieza("satelite_plano")
def satelite_plano():
    D, L = medidas("satelite_plano"); n = int(pieza_cat("satelite_plano")["x"]["n"]); O = adaptador(D, .20, 1.50, n=16, lados=72); z0 = .285; pz = (L - .115 - z0) / n; r = random.Random(7); k = pz / .205
    O += [bl((3.10, .16, .10), "aluminio", (0, s * .60, .235), .008) for s in (-1, 1)] + [bl((.16, 1.55, .10), "aluminio", (s * 1.36, 0, .234), .008) for s in (-1, 1)] + [bl((2.6, .10, .06), "aluminio_negro", (0, 0, .222), .006)]
    Ms = [Tr(r.uniform(-.004, .004), r.uniform(-.004, .004), z0 + pz * i) @ Rot(180 * (i % 2)) @ Matrix.Diagonal((1, 1, k, 1)) for i in range(n)]; O += clones(chata(), Ms)
    for i, x, m, w_ in ((3, .4, "cinta_plata", .22), (9, -.6, "mli_ambar", .18), (16, .9, "cinta_plata", .16)): O.append(cinta(w_, .05, m, Ms[i] @ marco((x, .8105, .062), Y) @ Tr(0, 0, .009), sem=i))
    # cuatro tensores con sus trabas y yugos de sujecion arriba
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * .42, sy * .885; O += [barra("t", (x, y, .20), (x, y, L - .06), .017, "acero", 10), bl((.09, .10, .12), "titanio", (x, sy * .86, .245), .010), bl((.08, .15, .07), "titanio", (x, sy * .84, L - .055), .010), torno_en([(.030, 0), (.030, .10), (.020, .115), (0, .115)], ["pintura_roja"] * 3, Tr(x, y, L - .18), 14), torno_en([(.026, 0), (.026, .02), (0, .022)], "acero", Tr(x, y, L - .022), 6)] + [bl((.05, .10, .018), "aluminio", (x, sy * .855, z0 + pz * i), .003) for i in (6, 12, 18)]
    O += [bl((.12, 1.78, .055), "aluminio", (sx * .42, 0, L - .075), .010) for sx in (-1, 1)] + [bl((.80, .10, .045), "aluminio", (0, sy * .35, L - .075), .008) for sy in (-1, 1)] + caja_elec(.24, .16, .06, "aluminio_negro", 3, M=Tr(0, 0, L - .115), raro=1); O += mazo([(.10, -.08, L - .09), (.42, -.40, L - .035), (.42, -.70, L - .035), (.46, -.90, L - .12), (.46, -.90, 2.4), (.46, -.90, .30)], .012, "hollin", 22, .06, 6)
    N = lambda i, s, x: Ms[i] @ marco((x, s * .8105, .062), (0, s, 0)); O += [calm("num_2", N(1, -1, .60) @ Tr(-.04, 0, .0085), .055), calm("num_2", N(1, -1, .60) @ Tr(.01, 0, .0085), .055), calm("serie_2", N(8, 1, -.98) @ Tr(0, 0, .0105), .035), calm("inspeccion", N(14, 1, -.98) @ Tr(0, 0, .0105), .040), calm("retirar", marco((-.42, .9112, .250), Y), .032), calc("placa_general", 1.665, -90, .12, .075, 0, R2=1.50, z2=.20), calc("humedad_1", 1.665, -50, .12, .10, 0, R2=1.50, z2=.20)]
    pila_ = armar("satelite_plano", O, pila(L), ao=.35)
    # uno suelto y desplegado (malla independiente): antenas abajo, ala vertical en acordeon
    U = poner(chata(3), Tr(0, 0, -.062)); w, d = 3.06, 1.62; B_ = Tr(0, 0, -.052) @ Rot(180, "X"); U += [o for o in (repetir(bl((.68, .72, .016), "pintura_blanca", b=.004), [B_ @ Tr(x, y, .006) for x in (-1.08, -.36, .36) for y in (-.38, .38)]), repetir(bl((.62, .66, .004), "pintura_crema", b=.002), [B_ @ Tr(-.36, .38, .017)]))]
    U += reflector_p(.21, .15, "aluminio", "carbono_mate", B_ @ Tr(1.08, .36, .075) @ Rot(18, "Y"), 30, 0, 3) + reflector_p(.21, .15, "aluminio", "carbono_mate", B_ @ Tr(1.08, -.36, .075) @ Rot(-14, "X"), 30, 0, 3) + horquilla(B_ @ Vector((1.08, .36, 0)), (0, 0, -1), .03, .07) + horquilla(B_ @ Vector((1.08, -.36, 0)), (0, 0, -1), .03, .07)
    ns, hs, wp = 9, .84, 2.70; A, sg = [], []
    for i in range(ns):
        s = 1 if i % 2 else -1; q = [bl((wp, .010, hs - .012), "panel_solar_oro", (0, 0, hs / 2), .002)] + [celdas((wp - .10) / 4 - .03, hs - .07, "panel_solar", ((j - 1.5) * (wp - .10) / 4, 0, .0056), .125, marco((0, 0, hs / 2), (0, -1, 0))) for j in range(4)] + [bl((wp, .016, .018), "carbono", (0, 0, z), .003) for z in (.006, hs - .006)]; A += [poner(o, Tr(0, .55 + (0 if i % 2 else .045), .105 + hs * .998 * i) @ Rot(s * 3.1, "X")) for o in q]
    U += A + [bl((.10, .10, .16), "titanio", (sx * .9, .56, .06), .008) for sx in (-1, 1)] + [barra("m", (sx * (wp / 2 + .012), .57, .09), (sx * (wp / 2 + .012), .57, .10 + hs * ns), .012, "carbono", 6) for sx in (-1, 1)] + [bl((.20, .004, .30), "vidrio_edificio", (.62, .535, 3.05)), cinta(.24, .07, "mli_ambar", marco((-.5, .5735, 2.2), Y) @ Rot(30), sem=4)]
    U += [calm("peg_espacio", marco((-.98, -.8225, 0), (0, -1, 0)), .055), calm("serie_9", marco((.60, .8190, 0), Y), .045)]; uno = armar("satelite_plano_uno", U, [("sol", (0, .55, 4.0), qz((0, -1, 0)))], ao=.3); return [pila_, uno]

# --------------------------------------------------------------- telescopio espacial
@P.pieza("telescopio_espacial")
def telescopio_espacial():
    D, L = medidas("telescopio_espacial"); R = D / 2; Rf = 1.55; zf = 11.20; O = []; r = random.Random(9)
    # faldon trasero con manta plateada remendada, puertas de instrumentos y mamparo con anclajes
    O += [torno("a", [(R - .10, 0), (R - .004, 0), (R, .004), (R, .10), (R - .004, .104), (R - .05, .11)], "aluminio", 80, suave=30), pern_cil(R - .001, .052, 48, .012), torno("m", [(R - .10, .0), (R - .10, .06), (0, .06)], ["aluminio", "pintura_gris"], 64), arrugar(torno("m", [(R - .045, .11 + 2.89 * i / 26) for i in range(27)], "mli_plata", 96, suave=60), .020, .22, 4)]
    for z in (.62, 1.80, 2.94): O.append(torno("b", [(R - .05, z - .035), (R - .018, z - .030), (R - .018, z + .030), (R - .05, z + .035)], "aluminio", 80, suave=30)); O.append(pern_cil(R - .019, z, 36, .008, fase=5))
    for a0 in (-78, 12, 102, 192): O += [losa([(R - .035, .70), (R - .035, 1.72)], a0, a0 + 48, .022, "mli_plata" if a0 != 12 else "aluminio", 12, .006), losa([(R - .035, 1.88), (R - .035, 2.86)], a0 + 4, a0 + 44, .022, "pintura_blanca" if a0 == 102 else "aluminio", 12, .006)] + asa(.34, .07, .014, "pintura_amarilla", mc(R - .013, a0 + 8, 1.2) @ Rot(90)) + asa(.34, .07, .014, "pintura_amarilla", mc(R - .013, a0 + 40, 1.2) @ Rot(90)) + [pern([mc(R - .013, a0 + a, z) for a in (2, 13, 24, 35, 46) for z in (.76, 1.66)], .012), pern([mc(R - .013, a0 + a, z) for a in (6, 18, 30, 42) for z in (1.94, 2.80)], .012)]
    for i in range(3): O += poner([torno("p", [(.10, .06), (.10, -.02), (.05, -.05), (.05, -.12), (.07, -.13), (.07, -.15), (0, -.15)][::-1], "titanio", 18, suave=30)], Tr(*pol(1.35, 120 * i + 30, 0)) @ Tr(0, 0, .16))
    O += [bl((.50, .34, .05), "aluminio", (0, .9, .045), .008)] + [c for i in range(8) for c in conector(.035, "aluminio_oro" if i != 5 else "plastico_rojo", Tr(-.18 + .12 * (i % 4), .83 + .14 * (i // 4), .02) @ Rot(180, "X"))]
    # anillo de equipos: doce bahias con puerta
    C = [(R - .03, 3.02), (R - .03, 4.50)]; O += [torno("c", C, "hollin", 72)] + revestir(C, [(3.04, 4.48, 12, 0)], .030, "aluminio", .8, 6, .010, 0, (), {(0, i): ("pintura_blanca", "mli_plata", "mli_oro")[i % 3] for i in (1, 4, 6, 9, 11)}, .012)
    for i in range(12): O += [bl((.34, .05, .02), "aluminio_negro", M=mc(R, 30 * i + 15, 3.76) @ Tr(.28, 0, .002) @ Rot(90), b=.005), pern([mc(R, 30 * i + a, z) for a in (2.4, 15, 27.6) for z in (3.12, 4.40)], .012)] + (asa(.42, .07, .014, "pintura_amarilla", mc(R, 30 * i + 15, 4.18)) if i % 2 else [bl((.46, .30, .012), "pintura_blanca", M=mc(R, 30 * i + 15, 3.42), b=.004)])
    O += [torno("t", [(R - .02, 4.49), (R - .01, 4.52), (R - .06, 4.60), (Rf + .10, 4.78), (Rf + .03, 4.80), (Rf, 4.90)], ["aluminio", "aluminio", "mli_plata", "aluminio", "aluminio"], 80, suave=30)]
    # tubo delantero: tramo con manta y tramo pintado, barandas, barras de torque, soportes
    O += [arrugar(torno("m", [(Rf, 4.88 + 1.92 * i / 18) for i in range(19)], "mli_plata", 84, suave=60), .016, .20, 8), torno("f", [(Rf, 6.80), (Rf, zf - .10)], "librea", 72)]; O += [torno("b", [(Rf - .01, z - .03), (Rf + .022, z - .025), (Rf + .022, z + .025), (Rf - .01, z + .03)], "aluminio", 72, suave=30) for z in (4.92, 6.80, 8.25, 9.70)] + [rem_cil(Rf, z, 72, .008, "aluminio") for z in (7.5, 9.0, 10.4)] + [torno("b", [(Rf, zf - .12), (Rf + .035, zf - .10), (Rf + .035, zf - .01), (Rf + .02, zf), (Rf - .03, zf)], "aluminio", 72, suave=30)]
    for a in (-60, -25, 60, 118, 205, 330 - 20): O += asa(1.9, .085, .016, "pintura_amarilla", mc(Rf, a, 7.85) @ Rot(90), n=3)
    for a in (38, 142, 218, 322): O += [poner(torno("q", [(0, -1.15), (.035, -1.13), (.035, 1.13), (0, 1.15)], "aluminio_negro", 12, suave=40), mc(Rf, a, 9.55, 0, .13) @ Rot(90, "X"))] + [bl((.06, .05, .16), "aluminio", M=mc(Rf, a, 9.55 + q) @ Tr(0, 0, .06), b=.006) for q in (-.9, 0, .9)]
    # interior: pared negra con difragmas, espejo primario con tubo central, araña y secundario
    Ri = Rf - .035; O += [torno("i", [(Ri, 4.6), (Ri, zf)][::-1], "pintura_negra", 72)] + [torno("d", [(Ri, z), (Ri - .10, z + .004), (Ri, z + .012)], "hollin", 64, suave=20) for z in (6.6, 7.4, 8.2, 9.0, 9.8, 10.6)]; pf = paraboloide(1.32, 3.4, .20, 10); O += [torno("e", [(q, z + 5.2) for q, z in pf][::-1], "espejo", 72, suave=60), torno("e", [(Ri, 5.30), (1.32, 5.335)], "hollin", 64), torno("t", [(.20, 5.2), (.18, 6.5), (.165, 6.5), (.165, 5.2)], "pintura_negra", 32, suave=30)]
    O += [torno("s", [(0, 9.08), (.20, 9.09), (.23, 9.12), (.23, 9.42), (.16, 9.52), (0, 9.54)], ["espejo", "pintura_negra", "pintura_negra", "mli_negro", "mli_negro"], 36, suave=35), repetir(bl((Ri - .22, .018, .14), "carbono_mate", ((Ri + .22) / 2, 0, 9.32)), [Rot(90 * i + 45) for i in range(4)])]
    # alas: brazo, accionador y tramos; antenas de alta ganancia plegadas contra el tubo
    w, h = 1.62, 4.60; xh, zp = 1.90, 7.55; eng, ala = ala_sat("telescopio_espacial", w, h, 2, xh, zp, 3, 5, 6, t=.035); xs = math.sqrt(Rf ** 2 - (w / 2) ** 2)
    for s in (-1, 1): O += [cil_eje(.075, xh - xs + .10, "titanio", marco((s * (xs + xh) / 2, -w / 2, zp), X), 20), bl((.10, .22, .30), "aluminio", (s * (xs + .06), -w / 2, zp), .012), bl((.08, .14, .60), "aluminio", (s * (xh - .045), -w / 2 + .02, zp), .010), torno_en([(.10, -.09), (.12, -.07), (.12, .07), (.10, .09)], "aluminio_oro", marco((s * (xs + .20), -w / 2, zp), X), 24)] + [bl((.07, .05, .07), "aluminio", (s * (xh - .03), -w / 2 + .01, zp + q * h * .36), .008) for q in (-1, 1)] + [barra("m", (s * (xh - .03), -w / 2 + .02, zp - h * .36), (s * (xh - .03), -w / 2 + .02, zp + h * .36), .022, "titanio", 10)]
    for s in (-1, 1):
        p = Vector((0, s * Rf, 5.75)); d = Vector((0, s, .10)).normalized(); O += horquilla(p, (0, s, 0), .075, .16) + reflector_p(.62, .46, "pintura_blanca", "carbono_mate", marco(p + Vector((0, s * .27, 0)), d), 48, 10, 3) + [cil_eje(.045, 1.05, "aluminio", Tr(.0, s * (Rf + .09), 5.15), 12), bl((.12, .14, .12), "aluminio", (0, s * (Rf + .06), 4.98), .01)]
    for a in (90 - 32, 90 + 32): O += rastreador(mc(Rf + .02, a, 5.45, 25), .10, .34)
    O += clones(poner([bl((.12, .12, .05), "aluminio", b=.006), torno_en([(.04, 0), (.04, .03), (0, .04)], ["aluminio_negro", "espejo"], Tr(0, 0, .025), 14)], Matrix()), [mc(Rf, a, 10.85) for a in (15, 105, 195, 285)])
    # arreglos hechos en orbita: mantas nuevas, cinta, impactos de micrometeoritos, rotulos
    O += [cinta_cil(Rf + .012, -48, 5.9, 1.05, .70, "mli_oro", 3, sem=1, g=.006), cinta_cil(Rf + .012, -105, 5.4, .60, .55, "mli_ambar", -6, sem=2, g=.006), cinta_cil(R - .030, -30, .38, .8, .34, "mli_plata", 4, sem=3, g=.02), cinta_cil(Rf, -84, 8.95, .50, .16, "cinta_plata", 38, sem=4), cinta_cil(Rf, 172, 8.9, .60, .30, "mli_plata", -12, sem=5)]
    O += [calc("quemadura_1", Rf + .001, -44, 9.25, .16), calc("quemadura_0", Rf + .001, 20, 7.3, .22), calc("flecha", Rf + .001, -52, 8.72, .10, 90), calc("no_tocar", Rf + .001, -72, 10.72, .10), calc("serie_9", Rf + .001, -35, 10.72, .20), calc("placa_general", R + .002, -15, 3.42, .14), calc("umbilical", R - .012, -54, .82, .05), calc("humedad_1", Rf + .001, 230, 7.6, 1.0), calc("rasponazo_0", R - .012, 36, 1.55, .12), calc("num_4", R + .002, -75, 3.44, .16), calc("num_5", R + .002, -45, 3.95, .16)]
    fija = armar("telescopio_espacial", O, pila(L, *eng, ("tapa", (0, Rf + .045, zf + .03), qm(Rot(-108, "X")))), extra=dict(tramos=2, dobla=90, cierra=108), ao=.9)
    # tapa de la boca: cerrada queda plana en z=0 creciendo hacia -Y; el enganche la muestra abierta
    c = Tr(0, -(Rf + .045), 0); T = [poner(o, c) for o in (torno("d", [(0, .0), (Rf + .02, .0), (Rf + .045, .012), (Rf + .045, .055), (Rf + .02, .068)], ["pintura_negra", "aluminio", "aluminio", "aluminio"], 64, suave=30), arrugar(torno("d", [(Rf + .02 - (Rf + .02) * i / 9, .068 + .02 * math.sin(math.pi / 2 * i / 9)) for i in range(10)], "mli_plata", 64, suave=60), .012, .25, 2), repetir(bl((Rf * 1.9, .05, .04), "aluminio_negro", (0, 0, -.018), .004), [Rot(60 * i) for i in range(3)]))]
    T += [cil_eje(.045, .9, "titanio", marco((0, 0, .02), X), 16)] + [bl((.12, .34, .05), "aluminio", (q, -.14, .075), .010) for q in (-.32, .32)] + [cinta(.55, .30, "mli_ambar", Tr(.4, -1.9, .096) @ Rot(20), g=.006, sem=3), cal("quemadura_1", (-.5, -1.2, .104), Z, .20)]; q = armar("telescopio_espacial__tapa", T, ao=.3)
    return [fija, ala, q]

if __name__ == "__main__": P.main()

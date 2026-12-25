#!/usr/bin/env python3
"""Paquete "aterrizaje": paracaidas (cajas y copas abiertas), patas, airbag, escudos termicos, pasador de captura, rueda, y el
equipo de tierra (lanzador de agua, varilla, riel, brazo de sujecion y mastil umbilical). Usa el KIT de piezas_avionica.py.
Uso: python3 piezas_aterrizaje.py  |  python3 piezas_aterrizaje.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_tripulacion import *   # trae tambien el KIT de piezas_avionica
P = Paquete("aterrizaje")
X = (1, 0, 0); Z = (0, 0, 1)

# =========================================================== COPAS ABIERTAS (diametro nominal 1 m, vertice de lineas en el origen) ===========================================================
UVC = 8.0   # las copas se escalan mucho: la trama de la tela va mas apretada
def tela(filas, mt="nylon_librea", masc=0.0, suave=80):
    """Pano de tela a partir de filas de puntos (borde superior -> inferior)."""
    m = len(filas[0]); vs = [p for f in filas for p in f]; fs, uv = [], []; v = [0.0]; c = m // 2
    for a, b in zip(filas, filas[1:]): v.append(v[-1] + (Vector(b[c]) - Vector(a[c])).length)
    us = []
    for f in filas:
        u = [0.0]
        for a, b in zip(f, f[1:]): u.append(u[-1] + (Vector(b) - Vector(a)).length)
        us.append([x - u[-1] / 2 for x in u])
    for i in range(len(filas) - 1):
        for j in range(m - 1): fs.append((i * m + j, (i + 1) * m + j, (i + 1) * m + j + 1, i * m + j + 1)); uv.append(((us[i][j] * UVC, v[i] * UVC), (us[i + 1][j] * UVC, v[i + 1] * UVC), (us[i + 1][j + 1] * UVC, v[i + 1] * UVC), (us[i][j + 1] * UVC, v[i] * UVC)))
    return obj("tela", vs, fs, mt, uv, mascara=[masc] * len(vs), suave=suave)
def gajo_f(perf, n, comba, fest=.0):
    """Devuelve f(i, s, t, sep) = punto del gajo i: s = 0 apice .. 1 borde, t = 0..1 a lo ancho. comba(s) = globo entre costuras; fest = festoneado del borde."""
    K = len(perf) - 1
    def f(i, s, t, sep=0.0):
        q = min(max(s, 0), 1) * K; k = min(int(q), K - 1); e = q - k; r = perf[k][0] * (1 - e) + perf[k + 1][0] * e; z = perf[k][1] * (1 - e) + perf[k + 1][1] * e; dr, dz = perf[k + 1][0] - perf[k][0], perf[k + 1][1] - perf[k][1]; l = math.hypot(dr, dz); nr, nz = -dz / l, dr / l
        w = 4 * t * (1 - t); b = comba(s) * w + sep; a = TAU * (i + t) / n; rr = r * math.cos(math.pi / n) / math.cos(math.pi / n * (2 * t - 1)) * (1 - w * .0) + nr * b; return (rr * math.cos(a), rr * math.sin(a), z + nz * b + fest * w * max(0, s - .82) / .18)
    return f
def lineas(n, rs, zs, r=.0010, lados=3, conf=.030, fase=0.0):
    """Lineas de suspension: del borde a la confluencia, y de ahi al vertice (origen)."""
    a = Vector((rs, 0, zs)); c = a * (conf / a.length); c = Vector((c.x * .25, 0, conf)); return [repetir(tubo("l", [a, c, (0, 0, 0)], [r, r, r * .8], "cuerda", lados, tapas=False), [Rot(fase + 360 * i / n) for i in range(n)], 80), torno("n", [(r * 3.5, conf * .25), (r * 5.5, conf * .5), (r * 6.5, conf * .95), (r * 5.5, conf * 1.15)], "kevlar", 10, suave=60), toro_xz(.008, .0016, "inox_usado", (0, 0, .002))]
def toro_xz(R, r, mt, c): return poner(toro("g", R, r, mt, 0, 14, 6), Tr(*c) @ Rot(90, "X"))
def parche(f, i, s0, s1, t0, t1, mt="nylon_naranja", sep=.0022, giro=0): return tela([[f(i, s0 + (s1 - s0) * a / 2, t0 + (t1 - t0) * b / 2 + giro * (a - 1), sep) for b in range(3)] for a in range(3)], mt)
def cinta_radial(f, n, w=.0035, mt="nylon_blanco", ns=10, s0=0.0, s1=1.0, sep=.0012):
    """Cintas de refuerzo cosidas en cada costura."""
    P_ = [Vector(f(0, s0 + (s1 - s0) * k / ns, 0, sep)) for k in range(ns + 1)]; return repetir(tela([[tuple(p + Vector((0, -w / 2, 0))), tuple(p + Vector((0, w / 2, 0)))] for p in P_], mt), [Rot(360 * i / n) for i in range(n)], 80)
def aro_tela(f, n, s, w=.006, mt="nylon_blanco", m=4, sep=.0014): return tela([[f(i, s + d, j / m, sep) for i in range(n) for j in range(m)] + [f(0, s + d, 0, sep)] for d in (-w / 2, w / 2)], mt)

@P.pieza("copa_redonda")
def copa_redonda():
    n = 24; R = .335; h = .245; zc_ = .905; perf = [(R * math.sin(gr(a)), zc_ + h * math.cos(gr(a))) for a in [6 + 94 * k / 12 for k in range(13)]]; f = gajo_f(perf, n, lambda s: .016 * math.sin(math.pi * min(1, .12 + .80 * s)) + .004 * s, .012); O = []
    for i in range(n): O.append(tela([[f(i, k / 12, j / 5) for j in range(6)] for k in range(13)], masc=float(i % 2)))
    O += [cinta_radial(f, n), aro_tela(f, n, .012, .016), aro_tela(f, n, .985, .022)] + lineas(n, perf[-1][0], perf[-1][1]); O.append(repetir(barra("v", (-perf[0][0], 0, perf[0][1]), (perf[0][0], 0, perf[0][1]), .0008, "cuerda", 3), [Rot(15 * i) for i in range(12)], 80))
    O += [parche(f, 3, .42, .56, .25, .8, "nylon_naranja"), parche(f, 14, .62, .72, .15, .7, "nylon_blanco", giro=.03), parche(f, 9, .30, .40, .1, .9, "nylon_azul"), parche(f, 20, .75, .90, .3, .75, "nylon_rojo", giro=-.02), parche(f, 17, .5, .57, .35, .7, "cinta_plata")]
    return [Pieza("copa_redonda", plano(O), [], ao=.25)]

@P.pieza("copa_cintas")
def copa_cintas():
    n = 20; R = .315; h = .235; zc_ = .90; perf = [(R * math.sin(gr(a)) * (1 - .05 * k / 14), zc_ + h * math.cos(gr(a))) for k, a in enumerate([8 + 88 * k / 14 for k in range(15)])]; f = gajo_f(perf, n, lambda s: .006 * s, 0); O = []; nb = 13
    for b in range(nb):   # cintas horizontales con aire entre medio
        s0, s1 = (b + .10) / nb, (b + .80) / nb
        for k in (0, 1):
            O.append(repetir(tela([[f(0, s, j / 3) for j in range(4)] for s in (s0, s1)], masc=float((k + (b in (4, 5, 11, 12))) % 2)), [Rot(360 * i / n) for i in range(k, n, 2)], 80))
    O += [cinta_radial(f, n, .0065, "kevlar", 12), cinta_radial(f, n, .0025, "kevlar", 8, .15, 1, .0010)] + lineas(n, perf[-1][0], perf[-1][1], .0012); poner(O[-4], Rot(9)); O += [repetir(barra("v", (-perf[0][0], 0, perf[0][1]), (perf[0][0], 0, perf[0][1]), .0011, "kevlar", 3), [Rot(18 * i) for i in range(10)], 80), aro_tela(f, n, .99, .03, "kevlar"), aro_tela(f, n, .012, .02, "kevlar")]
    O += [parche(f, 4, 5.08 / nb, 5.82 / nb, .2, .8, "nylon_blanco"), parche(f, 11, 9.08 / nb, 9.82 / nb, .1, .6, "nylon_naranja"), parche(f, 16, 7.08 / nb, 8.82 / nb, .3, .7, "kevlar"), parche(f, 7, 11.08 / nb, 11.82 / nb, .3, .9, "nylon_azul")]
    return [Pieza("copa_cintas", plano(O), [], ao=.2)]

@P.pieza("copa_dgb")
def copa_dgb():
    n = 24; R = .330; zd = .80; perf = [(R * math.sin(gr(a)) / math.sin(gr(80)), zd + .150 * (math.cos(gr(a)) - math.cos(gr(80)))) for a in [6 + 74 * k / 9 for k in range(10)]]; f = gajo_f(perf, n, lambda s: .010 * math.sin(math.pi * min(1, .1 + .85 * s)), .004); O = []; zb0, zb1 = zd - .045, zd - .165
    cod = "110100101100011101001011" * 4; g = gajo_f([(R * .985, zb0), (R * 1.0, (zb0 + zb1) / 2), (R * .97, zb1)], n, lambda s: .009, 0)   # disco, ranura y banda, con dibujo de gajos para medir el inflado
    for i in range(n):
        an = [0, .34, .67, 1.0]
        for q in range(3): s0, s1 = an[q], an[q + 1]; O.append(tela([[f(i, s0 + (s1 - s0) * k / 3, j / 4) for j in range(5)] for k in range(4)], masc=float(cod[(i * (q + 1) + q * 7) % 48] == "1")))
        O.append(tela([[g(i, k / 2, j / 4) for j in range(5)] for k in range(3)], masc=float(cod[(i * 3 + 5) % 48] == "1")))
    O += [cinta_radial(f, n, .0035, "kevlar", 9), cinta_radial(g, n, .0035, "kevlar", 2), aro_tela(f, n, .012, .02), aro_tela(f, n, .985, .025), aro_tela(g, n, .03, .06), aro_tela(g, n, .97, .06)]; O.append(repetir(barra("l", (perf[-1][0], 0, perf[-1][1]), (R * .985, 0, zb0), .0010, "cuerda", 3), [Rot(360 * i / n) for i in range(n)], 80)); O += lineas(n, R * .97, zb1); O.append(repetir(barra("v", (-perf[0][0], 0, perf[0][1]), (perf[0][0], 0, perf[0][1]), .0008, "cuerda", 3), [Rot(15 * i) for i in range(12)], 80))
    O += [parche(f, 5, .45, .58, .2, .75, "nylon_blanco"), parche(f, 13, .70, .82, .3, .9, "nylon_naranja", giro=.03), parche(g, 21, .2, .75, .2, .6, "nylon_blanco")]
    return [Pieza("copa_dgb", plano(O), [], ao=.22)]

@P.pieza("copa_cruz")
def copa_cruz():
    ro = .345; W = .36; Lt = 1.10; z0 = .60; ca = lambda v: ro * (math.cos(v / ro) - 1); O = []; ns = 4   # cuatro brazos y cuadro central; cada pano se comba entre lineas
    def brazo(u, v, sep=0.0):
        th = max(0, v - W / 2 * .55) / ro * 1.02; r = min(v, W / 2 * .55) + ro * math.sin(th); z = ro * (math.cos(th) - 1); t = (u / W + .5) * ns; b = .010 * abs(math.sin(math.pi * t)) * min(1, v / W * 1.4) + sep; y = ro * 1.15 * math.sin(u / ro / 1.15); zz = ro * 1.15 * (math.cos(u / ro / 1.15) - 1) * math.cos(th)
        return Vector((r + math.sin(th) * b - .0, y * (1 - .10 * v / Lt), z0 + ro + z + zz + math.cos(th) * b - (1 - math.cos(th)) * 0))
    for k in range(4):
        for s in range(ns):
            fl = [[tuple(brazo(-W / 2 + W * (s + j / 4) / ns, W / 2 + (Lt / 2 - W / 2) * i / 8)) for j in range(5)] for i in range(9)]; o = tela(fl, masc=float(k % 2 == 0 if s in (0, 3) else k % 2)); O.append(poner(o, Rot(90 * k)))
        for s in range(ns + 1): u = -W / 2 + W * s / ns; q = [brazo(u, W / 2 + (Lt / 2 - W / 2) * i / 8, .0012) for i in range(9)]; O.append(poner(tela([[tuple(p + Vector((0, -.002, 0))), tuple(p + Vector((0, .002, 0)))] for p in q], "kevlar"), Rot(90 * k)))
        q = [brazo(-W / 2 + W * j / 16, Lt / 2 - .004, .0014) for j in range(17)]; q2 = [brazo(-W / 2 + W * j / 16, Lt / 2 - .016, .0014) for j in range(17)]; O.append(poner(tela([[tuple(p) for p in q2], [tuple(p) for p in q]], "nylon_blanco"), Rot(90 * k)))
        for s in range(ns + 1): p = brazo(-W / 2 + W * s / ns, Lt / 2); O.append(poner(tubo("l", [p, Vector((p.x * .010, p.y * .010, .030)), (0, 0, 0)], [.0010, .0010, .0008], "cuerda", 3, tapas=False), Rot(90 * k)))
    cen = lambda u, v, sep=0: Vector((u, v, z0 + ro + (brazo(0, abs(u)).z - z0 - ro if abs(u) > W / 2 * .55 else 0) + (brazo(0, abs(v)).z - z0 - ro if abs(v) > W / 2 * .55 else 0) + ro * 1.15 * (math.cos(v / ro / 1.15) - 1) * (abs(u) / W * 2) ** 2 * .8 + ro * 1.15 * (math.cos(u / ro / 1.15) - 1) * (abs(v) / W * 2) ** 2 * .8 + sep))
    e = lambda k: -W / 2 + W * k / 12
    O.append(tela([[tuple(cen(e(i) * .985, e(j) * .985, .004)) for j in range(13)] for i in range(13)], masc=1.0)); O += [tela([[tuple(cen(e(i) * .985, w + d, .0055)) for d in (.003, -.003)] for i in range(13)], "kevlar") for w in (-W / 2 * .97, 0, W / 2 * .97)] + [tela([[tuple(cen(w + d, e(i) * .985, .0055)) for d in (-.003, .003)] for i in range(13)], "kevlar") for w in (-W / 2 * .97, 0, W / 2 * .97)]
    pa = lambda k, u, v, a, b, mt: poner(tela([[tuple(brazo(u + a * i / 2, v + b * j / 2, .0025)) for i in range(3)] for j in range(3)], mt), Rot(90 * k)); O += [pa(0, .02, .30, .06, .07, "nylon_naranja"), pa(2, -.12, .36, .07, .05, "nylon_blanco"), pa(3, .05, .25, .05, .08, "nylon_azul")]
    O += [torno("n", [(.0035, .008), (.0055, .015), (.0065, .028), (.0055, .034)], "kevlar", 10, suave=60), toro_xz(.008, .0016, "inox_usado", (0, 0, .002))]
    return [Pieza("copa_cruz", plano(O), [], ao=.22)]

@P.pieza("copa_bolsa")
def copa_bolsa():
    n = 8; R = .375; h = .215; zc_ = .835; perf = [(max(.0005, R * math.sin(gr(a))), zc_ + h * math.cos(gr(a))) for a in [0 + 92 * k / 10 for k in range(11)]]; f = gajo_f(perf, n, lambda s: .030 * s, .045); O = []
    vs = [[f(i, k / 10, j / 5) for i in range(n) for j in range(5)] + [f(0, k / 10, 0)] for k in range(11)]; O.append(suelda(arrugar(tela(vs, "bolsa_plastica", suave=60), .012, .07, 3.0), .0008)); r = random.Random(2)   # bolsa de residuos cortada en octogono
    p0 = Vector(f(0, 1, 0)); O += [repetir(tubo("l", [p0 + Vector((-.004, 0, .010)), p0, Vector((.004, 0, .035)), (0, 0, 0)], [.0016] * 4, "cuerda", 4, tapas=False), [Rot(45 * i) for i in range(n)], 80), torno("n", [(.005, .010), (.009, .016), (.010, .032), (.007, .040)], "cinta_aislante", 10, suave=60)]
    for i in range(n): a = Vector(f(i, .90, .02, .004)); d = (a - Vector(f(i, 1, 0, .004))).normalized(); nr = Vector((math.cos(TAU * i / n), math.sin(TAU * i / n), .15)); O.append(cinta(.060, .024, ("cinta_plata", "cinta_plata", "cinta_aislante", "cinta_plata", "cinta_plata", "cinta_aislante", "cinta_plata", "cinta_plata")[i], marco(Vector(f(i, .955, .0, .010)), nr) @ Rot(90 + r.uniform(-10, 10)), sem=i))   # refuerzos de cinta donde ata cada hilo
    T = marco(Vector(f(6, .55, .5, .012)), Vector(f(6, .55, .5)) - Vector((0, 0, zc_ - .05))); O += [cinta(.13, .045, "cinta_plata", T @ Rot(25), sem=11), cinta(.09, .030, "cinta_aislante", marco(Vector(f(2, .70, .4, .014)), Vector(f(2, .70, .4)) - Vector((0, 0, zc_ - .05))) @ Rot(-40), sem=12)]
    T = marco(Vector(f(0, .60, .5, .014)), Vector(f(0, .60, .5)) - Vector((0, 0, zc_ - .05))); O += [plancha(rect_red(.10, .075, .01), .0010, "plastico_verde", 0, .0, T), calm("flecha_blanca", T @ Tr(0, 0, .0012) @ Rot(90), .05)]
    return [Pieza("copa_bolsa", plano(O), [], ao=.25)]

@P.pieza("copa_cinta")
def copa_cinta():
    n = 40; w = .10; O = []; q = [(.026 * math.sin(z * 21 + .4) * min(1, z * 5) + .012 * math.sin(z * 47), .020 * math.sin(z * 9 + 1) * z, z) for z in [.075 + .905 * i / n for i in range(n + 1)]]   # cinta larga que ondea: crece hacia +Z desde el hilo
    ang = [14 * math.sin(z * 13) + 30 * z for _, _, z in q]; F_ = [[tuple(Vector((x, y, z)) + Rot(a) @ Vector((0, s * w / 2, 0)) + Vector((.004 * abs(s) * math.sin(z * 80), 0, 0))) for s in (-1, -.5, 0, .5, 1)] for (x, y, z), a in zip(q, ang)]; k = 5
    for i in range(0, n, k): O.append(tela(F_[i:i + k + 1], masc=float((i // k) % 2)))
    a, b = Vector(F_[0][0]), Vector(F_[0][-1]); O += [barra("p", a, b, .0028, "carbono", 8), tubo("l", [a, (0, 0, .040), b], .0009, "cuerda", 4), barra("l", (0, 0, .040), (0, 0, 0), .0011, "cuerda", 4), toro_xz(.006, .0013, "inox_usado", (0, 0, .0))]
    for i, (s, mt) in enumerate(((.30, "cinta_plata"), (.72, "cinta_aislante"))): j = int(s * n); c = Vector(F_[j][2]); n_ = Rot(ang[j]) @ Vector((1, 0, 0)); O.append(cinta(.055, .018, mt, marco(c + n_ * .0015, n_) @ Rot(40 - 70 * i), sem=i))
    return [Pieza("copa_cinta", plano(O), [], ao=.10)]

# =========================================================== CAJAS DE PARACAIDAS ===========================================================
def bota(D, L, f, zt, mt="librea", masc=True, n=24, aros=(), domo=.4):
    """Bote cilindrico de pared estirable con aros y pernos: base a D exacto. zt = altura de la union con la tapa."""
    R = D / 2; O = [torno("b", [(0, 0), (R - .004, 0), (R, .004), (R, .030), (R - .004, .034), (R - .022, .038)], ["aluminio_cepillado", "aluminio", "aluminio", "aluminio", "aluminio"], 56, suave=30), pern_circ(R - .012, .034, n, D * .010), lin(torno("w", [(R - .022, .036), (R - .022, zt - .03)], mt, 56))]
    O += [torno("a", [(R - .022, zt - .034), (R - .004, zt - .030), (R, zt - .026), (R, zt - .004), (R - .003, zt)], "aluminio", 56, suave=30)]
    for z in aros: O.append(torno("a", [(R - .022, z - .014), (R - .012, z - .010), (R - .012, z + .010), (R - .022, z + .014)], mt, 56, suave=30, mascaras=[1] * 4 if masc else None))
    return O

@P.pieza("paracaidas_piloto")
def paracaidas_piloto():
    D, L = medidas("paracaidas_piloto"); R = D / 2; zt = .56; f = rampa(.05, zt - .05); O = bota(D, L, f, zt, aros=(.16, .43)); rw = R - .022
    O += [torno("t", [(R - .002, zt), (R - .002, zt + .022), (R - .008, zt + .028), (R - .06, zt + .075), (R * .52, zt + .112), (R * .28, zt + .126), (.05, zt + .130), (.05, L), (0, L)], ["aluminio", "aluminio", "librea", "librea", "librea", "librea", "aluminio", "aluminio"], 56, suave=35, mascaras=[1] * 9), pern([mc(R - .002, 15 * i, zt + .011) for i in range(24)], .0055)]
    for a in (0, 120, 240):   # pernos explosivos de la tapa con su cableado
        O += [bl((.075, .085, .038), "aluminio", M=mc(R - .010, a, zt) @ Tr(0, 0, .012), b=.006), poner([torno("e", [(.014, -.055), (.014, .055), (.010, .060), (0, .060)], "titanio", 12, suave=30), torno("e", [(.010, .058), (.010, .075), (0, .075)], "plastico_amarillo", 10)], mc(R + .026, a, zt) @ Rot(-90, "X"))]; c = [mc(R + .026, a, zt - .055).to_translation(), mc(R + .024, a, zt - .10).to_translation(), mc(rw + .010, a + 5, .40).to_translation(), mc(rw + .010, a + 10, .20).to_translation(), mc(rw + .010, 60, .10).to_translation()]; O.append(lin(tubo("c", c, .0045, "plastico_naranja", 6, curva=.03)))
    O += caja_elec(.15, .10, .045, "aluminio_negro", 2, M=mc(rw, 60, .115), raro=1)
    O += [losa([(rw, .09), (rw, .30)], 170, 200, .012, "aluminio", 5, .004), rem_cil(rw + .012, .10, 6, .004, "acero", 171, 199), rem_cil(rw + .012, .29, 6, .004, "acero", 171, 199)]
    O += [zc(calc("explosivo", rw + .001, -45, .30, .10), .5), zc(calc("peligro", rw + .001, -45, .215, .045), .4), zc(calc("retirar", rw + .001, 20, .30, .055), .5), zc(calc("placa_general", rw + .001, -90, .30, .065), .5), zc(calc("rasponazo_2", rw + .001, -12, .25, .09), .45), zc(calc("polvo_gris", rw + .001, 110, .28, .16), .5), cinta_cil(rw, -72, .47, .13, .030, "mli_ambar", 5, sem=3), cal("serie_2", (.12, -.10, zt + .112), (.3, -.25, 1), .022), tubo("s", [(0, -.03, L), (.0, -.03, L + .018), (0, .03, L + .018), (0, .03, L)], .006, "inox_usado", 8, curva=.012)]
    return [armar("paracaidas_piloto", O, pila(L, ("copa", (0, 0, L))), f, L)]

@P.pieza("paracaidas_principal")
def paracaidas_principal():
    D, L = medidas("paracaidas_principal"); R = D / 2; zt = .775; f = rampa(.06, zt - .05); O = bota(D, L, f, zt, aros=(.10, .70), n=36); rw = R - .022
    # tres vanos con la bolsa naranja atada con cordon a la vista
    for k in range(3):
        a = 120 * k + 60; w = 32; O.append(lin(losa([(rw - .004, .135), (rw + .004, .15), (rw + .004, .645), (rw - .004, .665)], a - w, a + w, .012, "tela_naranja", 12, .004))); m = 9
        for s in (-1, 1): O.append(lin(losa([(rw, .13), (rw, .67)], a + s * w - 2.2, a + s * w + 2.2, .024, "aluminio", 2, .006)))
        for z in (.135, .665): O.append(zc(losa([(rw, z - .015), (rw, z + .015)], a - w - 2, a + w + 2, .024, "aluminio", 12, .006), f(z)))
        oj = [(s, .165 + (.635 - .165) * i / (m - 1)) for i in range(m) for s in (-1, 1)]; O.append(repetir(torno("o", [(.0045, .003), (.0055, .004), (.0095, .003), (.0100, 0)], "laton", 10, suave=40), [mc(rw + .017, a + s * 6, z) for s, z in oj], 40, zs=[f(z) for s, z in oj]))
        for i in range(m - 1):
            z, z2 = oj[2 * i][1], oj[2 * i + 2][1]
            for s in (-1, 1): p = [mc(rw + .021 + (.004 if s > 0 else 0), a + s * 6 * (1 - 2 * t), z + (z2 - z) * t).to_translation() for t in (0, .5, 1)]; O.append(zc(tubo("n", p, .0040, "cuerda", 5), f((z + z2) / 2)))
        O.append(zc(losa([(rw + .016, .390), (rw + .016, .420)], a - w, a + w, .003, "kevlar", 10, .001), f(.4))); O.append(zc(bl((.05, .045, .010), "inox_usado", M=mc(rw + .021, a + 16, .405), b=.002), f(.4)))
        O += [zc(calc("no_abrir", rw + .017, a - 19, .53, .055), f(.53)), zc(calc(("polvo_gris", "polvo_gris", "aceite_1")[k], rw + .017, a + 18, .25, .13), f(.25))]
        # tapa de cada vano: sector con bisagra, manija y pernos
        t0, t1 = 120 * k + 1.2, 120 * k + 118.8; pt = [tuple(pol(q, b).xy) for q, b in [(.085, t0 + 6), *[(R - .012, t0 + (t1 - t0) * i / 16) for i in range(17)], (.085, t1 - 6)]]; O.append(plancha(pt, .052, "librea", .010, zt - .006)); pt2 = [tuple(pol(q, b).xy) for q, b in [(.13, t0 + 14), *[(R - .065, t0 + 8 + (t1 - t0 - 16) * i / 12) for i in range(13)], (.13, t1 - 14)]]; q = plancha(pt2, .020, "librea", .006, zt + .044); mascara(q, 1.0); O.append(q)
        O += [pern([Tr(*pol(R - .038, t0 + 5 + (t1 - t0 - 10) * i / 6, zt + .046)) for i in range(7)], .008)] + asa(.15, .035, .008, "pintura_amarilla", Tr(*pol(.29, 120 * k + 60, zt + .064)) @ Rot(120 * k + 60 + 90)) + [bl((.06, .10, .05), "aluminio", M=mc(R - .008, 120 * k + 60, zt + .012) @ Rot(90) @ Tr(0, 0, .010), b=.008), poner(torno("e", [(.014, -.05), (.014, .05), (0, .05)], "titanio", 12), mc(R + .030, 120 * k + 60, zt + .012))]
        O.append(cal(("alta_presion", "peligro", "serie_9")[k] if k else "explosivo", pol(.36, 120 * k + 32, zt + .0642), Z, .07, 120 * k + 32 + 90))
    # herraje central donde confluyen los tiros, y tiros de kevlar por las juntas
    O += [torno("h", [(.080, zt - .02), (.080, zt + .06), (.055, zt + .075), (.055, L - .02), (.045, L), (0, L)], ["titanio", "titanio", "titanio", "titanio", "titanio"], 28, suave=30), pern_circ(.068, zt + .064, 9, .006)]
    for k in range(3): a = 120 * k; O += [tubo("t", [pol(.075, a, zt + .055), pol(.12, a, zt + .062), pol(R - .05, a, zt + .055), pol(R - .006, a, zt + .02), pol(R - .008, a, zt - .06)], .013, "kevlar", 8, curva=.03), suelto(repetir(bl((.05, .055, .012), "aluminio", b=.003), [mc(rw, a, z) @ Tr(0, 0, .012) for z in (.20, .60)])), lin(tubo("t", [mc(rw + .012, a, .09).to_translation(), mc(rw + .012, a, zt - .05).to_translation()], .012, "kevlar", 8))]
    O += [zc(calc("placa_general", rw + .001, 0 - 14, .42, .085), f(.42)), zc(calc("izar", rw + .001, 134, .4, .05), f(.4)), zc(calc("oxido_chorreado_0", rw + .001, -108, .52, .16), f(.52)), cinta_cil(rw + .016, 45, .57, .20, .05, "cinta_plata", 8, sem=2)]
    return [armar("paracaidas_principal", O, pila(L, ("copa", (0, 0, L))), f, L, kmin=.5)]

@P.pieza("paracaidas_nariz")
def paracaidas_nariz():
    D, L = medidas("paracaidas_nariz"); R = D / 2; f = lambda z: min(1, max(0, z / L)); C = [(R, 0), (R, .03)] + [(R * max(0, 1 - ((z - .03) / (L - .03)) ** 1.75) ** .72, z) for z in [.03 + (L - .03) * (1 - (1 - i / 22) ** 1.5) for i in range(1, 23)]]; O = []; zl = .40; q = lambda z: interp(C, z); inc = lambda z: math.degrees(math.atan2(q(z - .02) - q(z + .02), .04)); K = lambda a, z, e=0: mc(q(z), a, z, inc(z), e)
    lo, hi = tramo(C, 0, zl - .012), [p for p in tramo(C, zl + .012, L)]; O += [lin(torno("n", lo, "librea", 72, suave=50)), lin(torno("n", [(q(zl) - .018, zl - .012), (q(zl) - .018, zl + .012)], "goma", 72)), lin(torno("n", [(q(zl - .012) - .02, zl - .012), lo[-1]], "aluminio", 72)), lin(torno("n", [(hi[0][0] - .02, hi[0][1])] + hi, ["aluminio"] + ["librea"] * (len(hi) - 1), 72, suave=50, mascaras=[1] * (len(hi) + 1)))]
    O += [zc(torno("i", [(R - .0005, 0), (R - .05, 0), (R - .05, .05)], "aluminio", 72, suave=30), 0), zc(torno("d", [(R - .046, .02), (.25, .10), (0, .12)][::-1], "aluminio", 72), 0), zc(pern_cil(R - .001, .018, 36, .008), 0)]
    # cuatro pestillos con perno, boca de mortero, venteos, uniones de la tapa y punta metalica
    for a in (0, 90, 180, 270): O += [zc(o, f(zl)) for o in (bl((.075, .15, .022), "aluminio", M=K(a, zl, .006), b=.006), poner(torno("e", [(.013, -.055), (.013, .055), (0, .055)], "titanio", 12), K(a, zl, .026) @ Rot(-90, "X")), pern([K(a, zl, .017) @ Tr(s * .024, t * .055) for s in (-1, 1) for t in (-1, 1)], .006))]
    O += [zc(o, f(.60)) for o in (losa(tramo(C, .53, .69), 25, 65, .006, "librea", 8, .003, .001), pern([K(a, z, .008) for a in (27, 36, 45, 54, 63) for z in (.545, .675)], .0055))]; O += [zc(rem_cil(q(z), z, 64, .0035, "aluminio", incl=inc(z)), f(z)) for z in (.065, zl - .035, zl + .035, .60)]
    O += [zc(torno("p", [(q(.955) + .002, .955), (q(.965) + .004, .965), (q(.985) + .003, .985), (0, L + .002)], "titanio", 28, suave=50), .97)]
    for a in (45, 225): O += [zc(poner(torno("v", [(.032, 0), (.030, .008), (.020, .010), (.020, .002), (0, .002)], ["aluminio"] * 3 + ["hollin"], 18, suave=35), K(a, .22)), f(.22))]
    O += [zc(losa(tramo(C, .14, .32), -70, -45, .004, "aluminio", 5, .002), f(.23)), zc(pern([K(a, z, .004) for a in (-68, -57.5, -47) for z in (.155, .305)], .005), f(.23))]
    g = lambda n_, a, z, h, e=.002: zc(calc(n_, q(z) + e, a, z, h, 0, R2=q(z + .08) + e, z2=z + .08), f(z)); O += [g("explosivo", -25, .20, .09), g("no_abrir", 20, .22, .05), g("retirar", 75, .24, .05), g("placa_general", 112, .20, .07), g("negro_chorreado_1", 45, .12, .16), g("rasponazo_0", -100, .55, .20), g("serie_6", -20, .52, .05), g("quemadura_1", -150, .68, .20), zc(cinta(.16, .045, "cinta_plata", K(-35, .47, .001) @ Rot(-12), sem=5), f(.47))]
    return [armar("paracaidas_nariz", O, pila(L, ("copa", (0, 0, zl))), f, L, kmin=.5)]

@P.pieza("paracaidas_supersonico")
def paracaidas_supersonico():
    D, L = medidas("paracaidas_supersonico"); R = D / 2; f = rampa(.24, .70); O = [torno("b", [(.20, 0), (R - .003, 0), (R, .003), (R, .026), (R - .003, .029), (R - .05, .034), (.24, .034), (.20, .03), (.20, 0)], "aluminio", 64, suave=30), pern_circ(R - .024, .030, 24, .0085), torno("p", [(0, .012), (.21, .012)], "titanio", 40)]; O[-1].data.flip_normals(); rt = .255
    # tubo de mortero sobre estructura conica, tapa expulsable y collar de tiros
    O += [torno("t", [(.10, .05), (.20, .06), (rt, .12), (rt, .205)], ["titanio", "titanio", "titanio"], 48, suave=35), lin(torno("t", [(rt, .20), (rt, .735)], "librea", 48)), torno("c", [(rt, .725), (rt + .022, .730), (rt + .022, .765), (rt + .006, .772)], "aluminio", 48, suave=30), torno("l", [(rt + .012, .772), (rt + .015, .776), (rt + .015, .800), (rt + .002, .812), (rt * .74, .845), (rt * .40, .864), (.05, .870), (.05, L - .012), (.04, L), (0, L)], ["aluminio", "aluminio", "mli_oro", "mli_oro", "mli_oro", "mli_oro", "titanio", "titanio", "titanio"], 48, suave=35), pern_circ(rt + .008, .802, 18, .0055)]
    O.append(repetir(placa("n", [(rt - .004, .10), (R - .035, .034), (R - .035, .055), (rt - .004, .30)], .008, "aluminio", "XZ", .001, [[(rt + .03, .11), (R - .11, .075), (rt + .03, .20)]]), [Rot(30 * i) for i in range(12)]))
    O += [lin(repetir(bl((.010, .022, .44), "aluminio", (rt + .003, 0, .47), .002), [Rot(60 * i + 30) for i in range(6)]))]
    for i in range(7): z = .335 + .026 * i; O.append(zc(tubo("k", [pol(rt + .016 + .003 * math.sin(a * .15 + i), a, z + .004 * math.sin(a * .08 + i * 2)) for a in range(0, 360, 10)], .0125, "kevlar" if i % 3 else "nylon_blanco", 8, cerrado=True), .45))   # tiro triple enrollado
    for a in (0, 120, 240): O += [zfun(tubo("k", [pol(rt + .018, a + 8, .50), pol(rt + .035, a, .60), pol(rt + .036, a, .715), pol(rt + .030, a, .75)], .012, "kevlar", 8, curva=.04), lambda x, y, z: .45 + .55 * min(1, max(0, (z - .50) / .20))), zc(losa([(rt + .012, .315), (rt + .012, .525)], a + 26, a + 33, .024, "nylon_naranja", 2, .006), .45), bl((.05, .055, .09), "titanio", M=mc(rt + .02, a, .745) @ Tr(0, 0, .012), b=.008), zfun(tubo("k", [pol(rt + .018, a - 14, .33), pol(rt + .06, a - 20, .22), pol(R - .06, a - 24, .075)], .012, "kevlar", 8, curva=.05), lambda x, y, z: .45 * min(1, max(0, (z - .075) / .255))), bl((.06, .05, .05), "titanio", M=Tr(*pol(R - .055, a - 24, .055)) @ Rot(a - 24), b=.008)]
    O += [poner(torno("g", [(.050, 0), (.050, .11), (.040, .125), (.018, .13), (.018, .15), (0, .15)], ["pintura_gris", "aluminio", "aluminio", "laton", "laton"], 20, suave=30), Tr(*pol(R - .10, 55, .034))), tubo("g", [pol(R - .10, 55, .18), pol(R - .10, 55, .21), pol(rt + .01, 55, .23)], .010, "inox_usado", 8, curva=.02)] + caja_elec(.13, .09, .05, "aluminio_negro", 2, M=Tr(*pol(R - .085, -65, .034)) @ Rot(25), raro=1) + [cable(pol(R - .05, -65, .06), pol(1, -65, .3), pol(rt + .004, -40, .27), pol(1, -40, .2), .006, "plastico_naranja", .6)]
    O += [zc(calc("explosivo", rt + .001, -35, .625, .10), .85), zc(calc("no_pisar", rt + .001, 28, .64, .04), .85), zc(calc("placa_general", rt + .001, 80, .62, .065), .85), zc(calc("polvo_rojo", rt + .001, -75, .62, .18), .85), cal("polvo_rojo", pol(R - .10, 10, .0345), Z, .14), cinta_cil(rt, -8, .60, .10, .03, "mli_ambar", 60, sem=2), cinta(.09, .03, "cinta_plata", marco((.10, -.09, .856), (.15, -.14, 1)) @ Rot(30), sem=4), cal("serie_8", (-.03, -.16, .848), (-.03, -.22, 1), .018)]
    return [armar("paracaidas_supersonico", O, pila(L, ("copa", (0, 0, L))), f, L)]

# =========================================================== PATAS ===========================================================
# Convencion: la malla movil se arma recogida (a lo largo de +Z, cara exterior +X) y se gira 'abre' grados sobre Y para guardarla desplegada.
# x.pliega = giro sobre Y (grados) que hay que aplicarle a la malla desplegada para recogerla.
def cil_eje(r, h, mt, M=None, lados=16, b=None): o = disco(r, h, mt, lados, b, -h / 2); return poner(o, M) if M is not None else o   # cilindro centrado, eje Z local
def telescopio(a, b, r0, r1, m0="inox_usado", m1="titanio", k=.55, lados=16):
    """Amortiguador entre a y b: camisa con casquillo y vastago brillante."""
    a, b = Vector(a), Vector(b); L = (b - a).length; M = marco(a, b - a); return [poner(torno("c", [(0, 0), (r0 * .8, 0), (r0, r0 * .2), (r0, L * k - r0 * .3), (r0 * 1.14, L * k - r0 * .25), (r0 * 1.14, L * k), (r1 * 1.15, L * k + r0 * .15)], m0, lados, suave=30), M), poner(torno("v", [(r1, L * k * .9), (r1, L)], m1, lados), M)]

@P.pieza("pata_ligera")
def pata_ligera():
    D, L = medidas("pata_ligera"); ab = pieza_cat("pata_ligera")["x"]["abre"]; zh = -L / 2 + .16; xh = .055; O = []
    O += [bl((.014, .26, .30), "aluminio", (.003, 0, zh + .03), .004), pern([cara(.010, s * .108, zh + z) for s in (-1, 1) for z in (-.09, .03, .15)], .0075)]
    for s in (-1, 1): O.append(poner(placa("o", [(0, -.085), (.045, -.075), (.085, -.03), (.088, .02), (.06, .055), (0, .13)], .012, "aluminio", "XZ", .002, [[tuple(Vector((xh, 0)) + pol(.013, 30 * i).xy) for i in range(12)]]), Tr(0, s * .062, zh)))
    O += [cil_eje(.0125, .170, "titanio", marco((xh, 0, zh), (0, 1, 0)), 12), pern([marco((xh, s * .078, zh), (0, s, 0)) for s in (-1, 1)], .015, mt="acero"), tubo("r", [(xh + .021, -.0575, zh)] + [(xh + .021 * math.cos(k * .7), -.045 + k * .0021, zh + .021 * math.sin(k * .7)) for k in range(14)], .0035, "acero", 5), tubo("r", [(xh + .021, .0575, zh)] + [(xh + .021 * math.cos(k * .7), .045 - k * .0021, zh + .021 * math.sin(k * .7)) for k in range(14)], .0035, "acero", 5)]
    O += [bl((.012, .09, .11), "aluminio", (.003, 0, zh + .98), .003), poner(placa("g", [(0, -.02), (.09, -.012), (.10, .012), (.07, .016), (.062, .004), (0, .018)], .03, "aluminio_negro", "XZ", .002), Tr(0, 0, zh + .98)), pern([cara(.009, s * .03, zh + .98 + t * .038) for s in (-1, 1) for t in (-1, 1)], .006), bl((.03, .05, .04), "plastico_naranja", (.02, 0, zh + .93), .004)]
    O += [calm("retirar", cara(.0102, 0, zh + .125), .028), calm("serie_3", cara(.0102, 0, zh - .095), .014), calm("rasponazo_1", cara(.0102, .06, zh + .02), .07), calm("oxido_1", cara(.0104, -.10, zh - .08), .05), cable((.02, .02, zh + .905), (0, 0, -1), (.004, .10, zh + .30), (0, 0, 1), .004, "hollin", .4, 8)]
    fija = armar("pata_ligera", O, [("pata", (xh, 0, zh))], extra=dict(pliega=-ab), ao=.08)
    l = 1.12; A = []; w0, w1 = .050, .030   # tubo de carbono con herrajes, montante y pie articulado
    A += [bl((.045, .10, .13), "aluminio", (0, 0, .045), .008), cil_eje(.022, .11, "titanio", marco((0, 0, 0), (0, 1, 0)), 14), torno("t", [(.030, .09), (.030, .11), (.027, .115)], "aluminio", 20, suave=30), torno("t", [(.026, .10), (.026, .52), (.024, l - .10)], "carbono", 20), torno("t", [(.026, .50), (.030, .505), (.030, .545), (.026, .55)], "aluminio", 20, suave=30), torno("t", [(.024, l - .13), (.029, l - .125), (.029, l - .05), (.020, l - .03)], "aluminio", 20, suave=30)]
    for s in (-1, 1): A.append(barra("m", (0, s * .046, .07), (0, s * .010, .52), .008, "titanio", 8)); A.append(bl((.03, .012, .045), "aluminio", (0, s * .0448, .075), .002))
    A += [cinta_eje(.0262, .30, .05, "cinta_plata"), torno("c", [(.0246, .70), (.0264, .703), (.0264, .735), (.0246, .738)], "cinta_aislante", 16)]; poner(A, Rot(ab, "Y")); u = Rot(ab, "Y") @ Vector((0, 0, l)); c = Vector((u.x, 0, u.z))
    zp = c.z - .075; A += [esf(.026, "titanio", tuple(c), 16), torno_en([(.016, 0), (.016, .045), (.030, .06)][::-1], "aluminio", Tr(c.x, 0, zp + .012), 16)]; A[-1].data.flip_normals()
    A += [torno_en([(0, .0), (.085, .0), (.105, .008), (.112, .018), (.108, .020), (.085, .013), (.045, .016), (.030, .030), (.0152, .050)], ["goma", "goma", "goma", "aluminio", "aluminio", "aluminio", "aluminio", "aluminio"], Tr(c.x, 0, zp - .012), 28), repetir(bl((.05, .005, .014), "aluminio", (.062, 0, .010), .001), [Tr(c.x, 0, zp) @ Rot(60 * i) for i in range(6)])]
    A += [cal("polvo_gris", (c.x + .06, .02, zp + .0075), (.1, 0, 1), .06), calm("flecha", Rot(ab, "Y") @ marco((.0275, 0, .62), X, Z), .020)]
    return [fija, armar("pata_ligera__pata", A, [("pie", (c.x, 0, zp - .012))], ao=.08)]
def cinta_eje(r, z, h, mt, lados=16): return torno("c", [(r, z), (r + .0012, z + .001), (r + .0012, z + h), (r, z + h + .001)], mt, lados, suave=30)
def torno_en(p, mt, M, lados=24, suave=35): return poner(torno("t", p, mt, lados, suave=suave), M)

def vista_mediana(P_):
    """Conjunto desplegado con el tirante estirado entre 'anclaje' y 'tirante'."""
    L = armado(P_[:2]); f = P_[0]; m = P_[1]; e = {a[0]: Vector(a[1]) for a in f.e}; a, b = e["anclaje"], e["pata"] + Vector(next(q[1] for q in m.e if q[0] == "tirante")); t = copia(P_[2].o); t.data.transform(marco(a, b - a) @ Matrix.Diagonal((1, 1, (b - a).length, 1))); return [("pata_mediana (armada)", L[0][1] + [t]), ("__tirante", [P_[2]])]
@P.pieza("pata_mediana", vista_mediana)
def pata_mediana():
    D, L = medidas("pata_mediana"); ab = pieza_cat("pata_mediana")["x"]["abre"]; zh = -L / 2 + .42; xh = .16; za = zh + 2.35; O = []; r = random.Random(3)
    # fija: herrajes de la bisagra, anclaje del tirante, traba superior y lineas de gas
    for s in (-1, 1):
        y = s * .70; O += [bl((.04, .34, .62), "titanio", (.006, y, zh), .010), pern([cara(.026, y + a, zh + b) for a in (-.13, .13) for b in (-.26, -.13, 0, .13, .26)], .018, mt="acero")]
        for q in (-.075, .075): O.append(poner(placa("o", [(0, -.24), (.10, -.21), (.235, -.06), (.245, .04), (.18, .12), (0, .26)], .035, "titanio", "XZ", .005), Tr(0, y + q, zh)))
        O += [cil_eje(.045, .24, "acero", marco((xh, y, zh), (0, 1, 0)), 18), pern([marco((xh, y + q * .12, zh), (0, q, 0)) for q in (-1, 1)], .038, mt="acero")]
    O += [bl((.05, .62, .56), "titanio", (.004, 0, za), .012), pern([cara(.029, a, za + b) for a in (-.25, -.08, .08, .25) for b in (-.22, .22)] + [cara(.029, a, za) for a in (-.25, .25)], .018, mt="acero")] + [poner(placa("o", [(0, -.20), (.09, -.15), (.15, -.03), (.15, .05), (.09, .14), (0, .20)], .035, "titanio", "XZ", .005), Tr(0, q, za)) for q in (-.13, .13)] + [cil_eje(.035, .34, "acero", marco((.10, 0, za), (0, 1, 0)), 16)]
    zt = zh + 7.75; O += [bl((.05, .40, .34), "aluminio", (.004, 0, zt), .010), poner(placa("g", [(0, -.05), (.24, -.03), (.28, .02), (.25, .07), (.20, .05), (.19, .02), (0, .06)], .07, "titanio", "XZ", .006), Tr(0, 0, zt)), cil_eje(.05, .22, "inox_usado", marco((.09, .12, zt), Z), 16), pern([cara(.029, a, zt + b) for a in (-.16, .16) for b in (-.13, .13)], .014)]
    O += botella(.13, .95, "carbono", marco((.15, .46, zh + .85), Z), 24) + [bl((.12, .30, .05), "aluminio", (.05, .46, zh + z), .008) for z in (1.08, 1.55)] + cano([(.15, .46, zh + 1.86), (.15, .46, zh + 2.02), (.10, .22, zh + 2.05), (.10, .16, za - .12)], .016, "inox_pulido"); O += valvula(.03, "inox_usado", marco((.12, .34, zh + 2.035), X), mv="plastico_azul"); O += cano([(.05, -.42, zh + .55), (.05, -.42, zt - .10), (.05, -.10, zt - .10)], .014, "inox_pulido"); O += [bl((.06, .07, .05), "aluminio", (.03, -.42, zh + z), .006) for z in (1.2, 2.6, 4.2, 5.8, 7.0)]
    O += [calm("no_pisar", cara(.0291, 0, za + .13), .05), calm("alta_presion", marco((.281, .46, zh + 1.32), X), .07), calm("oxido_chorreado_1", cara(.0265, .70, zh - .20), .20), calm("quemadura_0", cara(.0265, -.70, zh + .1), .30), calm("aceite_1", cara(.030, .05, za - .15), .22), calm("placa_general", cara(.0291, 0, zt + .12), .05)]
    fija = armar("pata_mediana", O, [("pata", (xh, 0, zh)), ("anclaje", (.10, 0, za))], extra=dict(pliega=-ab), ao=.45)
    # movil: viga cajon en A de carbono, abierta por dentro (cara que mira arriba al desplegar)
    l = 8.05; est = [(-.18, .60, .05), (.10, .88, .13), (.9, .90, .235), (2.6, .74, .30), (4.6, .55, .285), (6.4, .38, .21), (7.5, .28, .145), (l, .20, .10)]; n = 14; A = []
    def sec(z, w, h, e, x0): return [(x0 + (h - e) * max(0, math.sin(math.pi * i / n)) ** .55, -(w - e) * math.cos(math.pi * i / n), z) for i in range(n + 1)]
    A.append(loft([sec(z, w, h, 0, -.02) for z, w, h in est], "librea", False, suave=45)); inn = loft([sec(z, w, h, .035, -.02) for z, w, h in est], "carbono", False, suave=45); inn.data.flip_normals(); A.append(inn)
    for s in (0, n): A.append(loft([[sec(z, w, h, 0, -.02)[s], sec(z, w, h, .035, -.02)[s]] if s == 0 else [sec(z, w, h, .035, -.02)[s], sec(z, w, h, 0, -.02)[s]] for z, w, h in est], "carbono_mate", False)); A[-1].data.flip_normals()
    for t in (0, -1): a, b = sec(*est[t], 0, -.02), sec(*est[t], .035, -.02); o = obj("t", a + b[::-1], [tuple(range(2 * (n + 1)))], "carbono_mate"); A.append(o); arreglar_normales(o)
    E_ = lambda z: [np.interp(z, [e[0] for e in est], [e[k] for e in est]) for k in (1, 2)]
    for z in (.35, 1.1, 1.9, 2.8, 3.7, 4.6, 5.5, 6.4, 7.2): w, h = E_(z); c = sec(z, w - .02, h - .01, .03, -.02); A.append(placa("c", [(p[0], p[1]) for p in c], .022, "carbono_mate", "XY", 0)); poner(A[-1], Tr(0, 0, z))
    for z, w in ((1.5, .62), (3.2, .50)): pass
    A += [viga("d", (.02, s * (E_(.4)[0] - .12), .4), (.02, s * .06, 5.15), .05, .09, "carbono", .006) for s in (-1, 1)]; A += [bl((.10, .30, .34), "titanio", (.035, 0, 5.25), .012)] + [bl((.12, .035, .26), "titanio", (-.02, s * .085, 5.25), .010) for s in (-1, 1)] + [cil_eje(.032, .22, "acero", marco((-.045, 0, 5.25), (0, 1, 0)), 14)]
    for s in (-1, 1): A += [bl((.13, .10, .40), "titanio", (.015, s * .70, .06), .012), cil_eje(.062, .115, "titanio", marco((0, s * .70, 0), (0, 1, 0)), 20)]
    for z in (.55, 2.2, 3.9, 5.6, 7.1): w, h = E_(z); c = sec(z, w, h, -.006, -.02); A.append(pern([marco(c[i], Vector((c[i][0] + .3, c[i][1] * .7, 0))) for i in range(1, n)], .012, mt="titanio"))
    A += [loft([[Vector(p) + Vector((.004, 0, 0)) for p in sec(z, w * 1.025, h * 1.016, 0, -.02)] for z, w, h in ((zq, *E_(zq)) for zq in (6.9, 7.4, 7.9))], "ablativo_quemado", False, suave=45)]   # punta tostada por el frenado
    A += [cinta(.55, .16, "cinta_plata", marco((E_(3.1)[1] - .018, .12, 3.1), X) @ Rot(62), sem=2), loft([[Vector(p) + Vector((.003, 0, 0)) for p in sec(z, w * 1.002, h * 1.002, 0, -.02)][3:8] for z, w, h in ((zq, *E_(zq)) for zq in (1.35, 1.75, 2.15))], "pintura_crema", False)]
    A += [calm("serie_1", marco((E_(4.2)[1] - .016, 0, 4.2), X) @ Rot(90), .20), calm("no_pisar", marco((E_(1.0)[1] - .016, .25, 1.0), (1, .15, 0)), .09), calm("rasponazo_0", marco((E_(5.7)[1] - .014, .05, 5.7), X) @ Rot(80), .40), calm("hollin_1", marco((E_(6.6)[1] - .012, 0, 6.6), X), .60)]
    A = plano(A); poner(A, Rot(ab, "Y")); u = Rot(ab, "Y") @ Vector((.02, 0, l + .02)); O2 = []
    zp = u.z - .30; O2 += [poner(torno("y", [(.055, -.06), (.095, -.05), (.095, .10), (.13, .16)][::-1], "titanio", 18, suave=30), Tr(u.x, 0, u.z - .06)), esf(.10, "titanio", (u.x, 0, u.z - .10), 20), torno_en([(0, 0), (.24, 0), (.30, .015), (.33, .045), (.33, .060), (.26, .055), (.14, .085), (.105, .16), (.085, .22)], ["goma", "goma", "goma", "aluminio", "aluminio", "aluminio", "aluminio", "aluminio"], Tr(u.x, 0, zp), 36), repetir(bl((.18, .014, .06), "aluminio", (.18, 0, .085), .003), [Tr(u.x, 0, zp) @ Rot(45 * i) for i in range(8)]), torno_en([(.125, .10), (.135, .105), (.135, .19), (.125, .195)], "aluminio_oro", Tr(u.x, 0, zp), 24)]
    O2[0].data.flip_normals(); O2.append(cal("polvo_gris", (u.x + .20, .05, zp + .0615), (.05, 0, 1), .18)); t = Rot(ab, "Y") @ Vector((-.045, 0, 5.25)); movil = armar("pata_mediana__pata", A + O2, [("pie", (u.x, 0, zp)), ("tirante", tuple(t))], ao=.5)
    # tirante telescopico de 1 m sobre +Z: zona = z, el motor lo estira hasta la distancia real
    T = []; ff = lambda z: min(1, max(0, z)); et = [(0, .36, .125, "titanio"), (.30, .70, .098, "inox_usado"), (.64, 1.0, .072, "inox_pulido")]
    for z0, z1, q, m in et: T.append(lin(torno("t", [(q, z0 + .03 if z0 == 0 else z0), (q, z1 - (.05 if z1 == 1 else 0))], m, 28)))
    for z, q, q2 in ((.36, .125, .098), (.70, .098, .072)): T.append(zc(torno("c", [(q, z - .035), (q + .014, z - .030), (q + .014, z + .004), (q2 + .006, z + .014), (q2, z + .016)], "aluminio", 28, suave=30), z)); T.append(zc(pern_cil(q + .013, z - .013, 10, .009), z))
    T += [zc(torno("o", [(0, -.02), (.09, -.02), (.125, .03), (.125, .05)], "titanio", 28, suave=30), 0), zc(cil_eje(.075, .15, "titanio", Rot(90, "X"), 20), 0), zc(torno("o", [(.072, .94), (.072, .97), (.05, 1.0), (0, 1.02)], "titanio", 28, suave=30), 1), zc(cil_eje(.065, .13, "titanio", Tr(0, 0, 1) @ Rot(90, "X"), 20), 1), zc(calc("alta_presion", .1255, 0, .20, .05), .2), zc(calc("oxido_chorreado_2", .1255, 1.6 * 57, .19, .10), .2), zc(cinta_eje(.1252, .10, .02, "cinta_aislante", 28), .1)]
    tir = Pieza("pata_mediana__tirante", plano(_zonas(T, ff)), [("abajo", (0, 0, 0)), ("arriba", (0, 0, 1))], largo=1.0, ao=.12, extra=dict(zonas=dict(abajo=0, arriba=1))); return [fija, movil, tir]
def _zonas(L, f):
    for o in plano(L):
        if not o.get("zf"): zona(o, (lambda x, y, z: f(z)) if o.get("lin") else (lambda x, y, z, k=f(sum(v.co.z for v in o.data.vertices) / len(o.data.vertices)): k))
    return L

def vista_pesada(P_): p = Vector(P_[0].e[0][1]); return [(P_[0].n + " (recogida)", [P_[0], (P_[1], tuple(p + Vector((0, 0, P_[0].x["extiende"]))))]), (P_[0].n + " (abajo)", [P_[0], (P_[1], tuple(p))])]
@P.pieza("pata_pesada", vista_pesada)
def pata_pesada():
    D, L = medidas("pata_pesada"); ex = pieza_cat("pata_pesada")["x"]["extiende"]; h = L / 2; O = []; x = .20; xc = .315   # xc: eje del cilindro, delante del alma de la viga
    # caja guia con rieles, tapa de inox, trabas y acumuladores
    O += [bl((.04, D, L), "inox_usado", (.004, 0, 0), .008)] + [bl((.40, .05, L * .985), "inox_usado", (.20, s * (D / 2 - .06), 0), .008) for s in (-1, 1)] + [bl((.045, .236, L * .97), "librea_inox", (.385, s * (D / 2 - .156), 0), .008) for s in (-1, 1)] + [bl((.045, D * .97, .30), "librea_inox", (.385, 0, h - .18), .008), bl((.38, D * .86, .05), "inox_usado", (.19, 0, h - .03), .006)]
    for s in (-1, 1):
        O += [bl((.05, .098, L * .95), "acero_oscuro", (x, s * .3685, -.02), .004)] + [bl((.05, .10, .22), "titanio", (.345, s * .40, z), .008) for z in (-h + .16, -.30, .45)]; O += [pern([cara(.4075, s * (D / 2 - .245 + .18 * i), z) for i in (0, 1) for z in [-h + .10 + .275 * k for k in range(9)]], .014, mt="acero")]
        O += [viga("n", (.03, s * (D / 2 - .012), z), (.36, s * (D / 2 - .012), z - .22), .03, .06, "inox_usado", .004) for z in (-.55, .25, 1.0)]
    O += [torno_en([(.043, -.62), (.066, -.62), (.070, -.612), (.070, -.535), (.062, -.525), (.062, 1.060), (.070, 1.070), (.070, h - .052), (0, h - .052)], ["aluminio", "aluminio", "aluminio", "acero_estructura", "acero_estructura", "titanio", "titanio", "titanio"], Tr(xc, 0, 0), 28)] + [bl((.018, .52, .065), "inox_usado", (.3545, 0, z), .003) for z in (-.30, .45)] + [pern([cara(.3630, s * .205, z) for s in (-1, 1) for z in (-.30, .45)], .012, mt="acero")]
    for s, m in ((1, "pintura_roja"), (-1, "acero_estructura")): O += botella(.060, .33, m, marco((.105, s * .405, h - .165), (0, -s, 0)), 20) + cano([(.105, s * .038, h - .165), (.20, s * .038, h - .165), (.262, s * .026, h - .165)], .012, "inox_pulido", curva=.02)
    O += caja_elec(.20, .16, .07, "aluminio_negro", 2, M=cara(.4075, 0, h - .20), raro=1)
    O += [calm("rayas_ancho", cara(.4082, s * (D / 2 - .155), -h + .06), .07) for s in (-1, 1)] + [calm("peligro", cara(.4082, -(D / 2 - .155), .72), .07), calm("no_pisar", cara(.4082, (D / 2 - .155), .72), .045), calm("aceite_0", cara(.4085, .345, -.55), .19), calm("oxido_chorreado_0", cara(.4085, -.345, -.20), .35), calm("hollin_1", cara(.4085, -.345, -h + .26), .21), calm("quemadura_0", cara(.4085, .345, -h + .28), .19), calm("serie_8", cara(.4082, .33, h - .10), .05)]
    fija = armar("pata_pesada", O, [("pata", (x, 0, 0))], extra=dict(extiende=ex), ao=.3)
    # movil: viga H, vastago y pie con nucleo aplastable. Se arma recogida y queda modelada bajada (extiende metros); recogida, el motor la sube x.extiende
    A = [bl((.045, .50, 2.05), "inox_usado", (0, 0, -.12), .006)] + [bl((.20, .045, 2.05), "titanio", (0, s * .27, -.12), .008) for s in (-1, 1)] + [bl((.20, .497, .05), "titanio", (0, 0, -1.118), .006)] + [bl((.145, .497, .05), "titanio", (-.0275, 0, z), .006) for z in (-.55, .15, .878)] + [repetir(torno("a", [(.05, -.026), (.075, -.026), (.075, .026), (.05, .026)], "titanio", 20, suave=30), [Tr(0, 0, z) @ Rot(90, "Y") for z in (-.85, -.20, .52)])]
    A += [bl((.23, .05, .16), "goma", (0, s * .285, z), .008) for s in (-1, 1) for z in (.72, -.35)]; A += [torno_en([(0, -.715), (.0425, -.715), (.0425, 1.070), (0, 1.070)], "inox_pulido", Tr(xc - x, 0, 0), 20), bl((.165, .13, .075), "titanio", (.0825, 0, -.700), .010), pern([marco((.115, s * .065, -.700), (0, s, 0)) for s in (-1, 1)], .020, mt="acero")]
    zp = -h - .235; Tp = Tr(0, 0, zp); A += [torno_en([(0, 0), (.36, 0), (.42, .02), (.44, .055), (.44, .085), (.40, .10), (.20, .125), (.17, .15)], ["acero_oscuro", "acero_oscuro", "acero_oscuro", "inox_usado", "inox_usado", "inox_usado", "inox_usado"], Tp, 40), torno_en([(.155, .12), (.165, .125), (.165, .150), (.155, .155), (.165, .160), (.165, .185), (.155, .190), (.165, .195), (.165, .22), (.155, .225)], "aluminio_oro", Tp, 28), bl((.26, .56, .095), "titanio", (0, 0, zp + .2675), .010), repetir(bl((.22, .02, .06), "inox_usado", (.27, 0, .125), .004), [Tp @ Rot(45 * i) for i in range(8)])]
    A += [calm("polvo_gris", marco((.0, .33, zp + .108), (0, .15, 1)), .16), calm("rasponazo_1", marco((.024, 0, .60), X), .22), calm("aceite_2", marco((.0235, .08, -.30), X), .26), calm("max_carga", marco((.0235, 0, -.90), X), .05), cinta(.20, .06, "cinta_plata", marco((.0235, -.10, .10), X) @ Rot(25), sem=3)]
    return [fija, armar("pata_pesada__pata", [poner(q, Tr(0, 0, -ex)) for q in plano(A)], [("pie", (0, 0, zp - ex))], ao=.25)]

@P.pieza("pata_lunar")
def pata_lunar():
    D, L = medidas("pata_lunar"); zh = L / 2 - .22; xh = .28; O = []; fi = 152.0   # el puntal principal queda a 28 grados de la vertical; para plegarla se gira +28 (cuelga contra el cuerpo)
    O += [bl((.03, .62, .46), "aluminio", (.004, 0, zh), .008), pern([cara(.020, a, zh + b) for a in (-.26, 0, .26) for b in (-.18, .18)], .014)] + [poner(placa("o", [(0, -.18), (.12, -.17), (.34, -.05), (.35, .05), (.26, .09), (0, .20)], .03, "aluminio", "XZ", .004, [[tuple(p) for p in ((.06, -.10), (.17, -.05), (.17, .04), (.06, .11))]]), Tr(0, s * .14, zh)) for s in (-1, 1)] + [cil_eje(.032, .36, "titanio", marco((xh, 0, zh), (0, 1, 0)), 16)]
    bajo = [Vector((.10, s * .80, -.62)) for s in (-1, 1)]; O += [bl((.03, .26, .30), "aluminio", (.004, s * .80, -.62), .008) for s in (-1, 1)] + [pern([cara(.020, s * .80 + a, -.62 + b) for s in (-1, 1) for a in (-.09, .09) for b in (-.11, .11)], .012)] + [poner(placa("o", [(0, -.10), (.09, -.05), (.14, 0), (.09, .05), (0, .10)], .022, "aluminio", "XZ", .003), Tr(0, s * .80 + q, -.62)) for s in (-1, 1) for q in (-.045, .045)]
    O += [caja_mli((.10, .44, .30), "mli_oro", (.03, 0, zh - .40), n=6, amp=.010, sem=3), calm("retirar", cara(.0202, .0, zh + .215), .04), calm("serie_2", cara(.0202, .22, zh), .03), calm("oxido_1", cara(.0204, -.80, -.70), .09), cinta(.18, .05, "mli_ambar", cara(.0835, .03, zh - .42) @ Rot(20), sem=1)] + [tubo("m", [(.03, .20, zh - .20), (.05, .45, zh - .55), (.045, .72, -.36), (.040, .745, -.51)], .012, "hollin", 8, curva=.12), bl((.034, .062, .045), "aluminio", (.036, .745, -.555), .005)] + conector(.018, "aluminio_oro", marco((.040, .745, -.533), Z))
    fija = armar("pata_lunar", O, [("pata", (xh, 0, zh))], extra=dict(pliega=180 - fi), ao=.3)
    d = Vector((math.sin(gr(fi)), 0, math.cos(gr(fi)))); l = 2.55; pie = d * l; A = []; Md = marco((0, 0, 0), d, (0, 1, 0)); B0 = Vector((-xh, 0, -zh))
    # puntal principal: camisa envuelta en manta dorada, vastago con nido de abeja y rotula
    ca = arrugar(torno("c", [(.10, .16 + .115 * i) for i in range(11)], "mli_oro", 24, suave=70), .010, .09, 2); A += [poner(o, Md) for o in (cil_eje(.075, .22, "titanio", Rot(90, "Y"), 20), torno("c", [(.0, .02), (.07, .03), (.105, .07), (.105, .16), (.10, .17)], "aluminio", 24, suave=30), ca, torno("c", [(.10, 1.30), (.118, 1.31), (.118, 1.41), (.095, 1.43), (.080, 1.44)], "aluminio", 24, suave=30), torno("v", [(.078, 1.40), (.078, 2.20)], "aluminio_cepillado", 24), torno("v", [(.0785, 1.62), (.088, 1.625), (.088, 1.70), (.0785, 1.705)], "aluminio_oro", 24, suave=30), torno("v", [(.078, 2.18), (.095, 2.20), (.095, 2.30), (.06, 2.38)], "aluminio", 24, suave=30), torno("p", [(.101, .60), (.108, .605), (.108, .66), (.101, .665)], "kevlar", 24), torno("p", [(.101, 1.02), (.108, 1.025), (.108, 1.06), (.101, 1.065)], "cinta_plata", 24))]
    A.append(esf(.075, "titanio", tuple(d * 2.42), 20))
    # puntales secundarios (dos, con amortiguador) y riostras altas
    n0 = d * 1.36
    for s, b in zip((-1, 1), bajo):
        q = b + B0; A += telescopio(q, n0 + Vector((0, s * .09, 0)), .062, .042, "mli_ambar", "aluminio_cepillado", .60); A += [esf(.055, "titanio", tuple(q), 14), esf(.05, "titanio", tuple(n0 + Vector((0, s * .10, 0))), 14), barra("r", d * .30 + Vector((0, s * .10, 0)), q.lerp(n0, .45) + Vector((0, 0, .05)), .018, "aluminio", 8)]
    # plato de apoyo con pelo de contacto doblado por el uso y polvo pegado
    zp = pie.z - .06; Tp = Tr(pie.x, 0, zp); Rp = .46; A += [torno_en([(0, .0), (.20, .004), (.34, .018), (.42, .050), (Rp, .115), (Rp + .012, .118), (Rp + .012, .130), (Rp - .004, .130), (.41, .070), (.32, .042), (.15, .035), (.13, .055), (.11, .15), (.0, .16)], ["regolito", "aluminio", "aluminio", "aluminio", "aluminio", "aluminio", "aluminio", "mli_oro", "mli_oro", "mli_oro", "aluminio", "aluminio", "titanio"], Tp, 44), repetir(bl((.20, .012, .05), "aluminio", (.23, 0, .065), .003), [Tp @ Rot(60 * i + 15) for i in range(6)])]
    A += [tubo("s", [Vector((pie.x + Rp - .02, .06, zp + .09)), Vector((pie.x + Rp + .08, .08, zp + .05)), Vector((pie.x + Rp + .32, .20, zp + .010)), Vector((pie.x + Rp + .75, .46, zp + .012))], .010, "aluminio", 6, curva=.06), poner(disco(.035, .012, "aluminio", 12), marco((pie.x + Rp + .76, .465, zp + .014), (.8, .5, .1)))]
    r = random.Random(5)
    for i in range(9): a = r.uniform(0, 360); q = r.uniform(.20, .36); o = esf(1, "regolito", (0, 0, 0), 8); o.data.transform(Tr(*(Vector((pie.x, 0, zp + .045 + (q - .15) * .06)) + pol(q, a))) @ Matrix.Diagonal((.05 * r.uniform(.6, 1.4), .05 * r.uniform(.6, 1.4), .016, 1))); A.append(o)
    A += [cal("polvo_gris", (pie.x - .30, .12, zp + .052), (0, 0, 1), .16), None, cinta_cil_en(Md, .102, 40, .82, .16, .05, "cinta_plata", 20, 4)]
    return [fija, armar("pata_lunar__pata", A, [("pie", (pie.x, 0, zp))], ao=.3)]
def cinta_cil_en(M, *a): return poner(cinta_cil(a[0], a[1], a[2], a[3], a[4], a[5], a[6], sem=a[7]), M)

def vista_doble(P_): return [(P_[0].n + " (guardado)", [P_[0]]), (P_[0].n + " (abierto)", [P_[0], P_[1]])]

# =========================================================== AIRBAG ===========================================================
@P.pieza("airbag", vista_doble)
def airbag():
    D, L = medidas("airbag"); R = D / 2; f = rampa(.07, L - .07); O = []
    for z in (0, L - .03): O += [aro(R - .11, R, z, z + .03, "aluminio", 64, .004), pern_cil(R - .001, z + .015, 24, .006, fase=7.5)]
    O += [pern_circ(R - .055, L, 24, .008), lin(repetir(bl((.055, .055, L - .056), "aluminio", (R - .034, 0, L / 2), .005), [Rot(60 * i) for i in range(6)]))]; pf = [(R - .075, .032), (R - .034, .060), (R - .016, .12), (R - .012, L / 2), (R - .016, L - .12), (R - .034, L - .060), (R - .075, L - .032)]
    for i in range(6):   # bolsas plegadas y atadas entre los parantes
        o = losa([(q, z) for q, z in pf], 60 * i + 3.2, 60 * i + 56.8, .008, "nylon_librea", 14, .003, -.004); arrugar(o, .006, .07, i, (1, 1, 0)); mascara(o, float(i % 2)); O.append(lin(o)); c = 60 * i + 30
        O.append(lin(losa([(q + .004, z) for q, z in pf[1:-1]], c - 4.6, c + 4.6, .005, "kevlar", 3, .002))); zz = [.075 + (L - .15) * k / 5 for k in range(6)]; O.append(lin(repetir(torno("o", [(.003, .003), (.004, .005), (.0085, .003), (.009, 0)], "laton", 8, suave=40), [mc(interp(pf, z) + .008, c + s * 3.2, z) for z in zz for s in (-1, 1)], 40)))
        for k in range(5):
            for s in (-1, 1): O.append(lin(barra("n", mc(interp(pf, zz[k]) + .013 + .003 * (s > 0), c + s * 3.2, zz[k]).to_translation(), mc(interp(pf, zz[k + 1]) + .013 + .003 * (s > 0), c - s * 3.2, zz[k + 1]).to_translation(), .0034, "cuerda", 5)))
        O.append(zc(losa([(R - .006, .104), (R - .006, .134)], 60 * i + 4, 60 * i + 56, .004, "kevlar", 10, .001), .4)); O.append(zc(bl((.040, .046, .009), "inox_usado", M=mc(R - .001, 60 * i + 12, .119), b=.002), .4))
        t = [tuple(pol(.075, 60 * i + a).xy) for a in (54, 30, 6)] + [tuple(pol(R - .108, 60 * i + 1.2 + 57.6 * k / 6).xy) for k in range(7)]; O.append(plancha(t, .006, "kevlar", 0, .004)); O.append(tubo("c", [pol(.08, 60 * i, .003), pol(R - .115, 60 * i, .003)], .0055, "cuerda", 6))   # tapa inferior de tela: se abre en petalos
    O += [disco(.085, .016, "aluminio", 24, z=-.0), torno("p", [(R - .108, .014), (0, .014)], "isorejilla", 48), torno("p", [(R - .11, .005), (R - .11, .022)][::-1], "aluminio", 48)]
    # generadores de gas acostados, colector y valvulas pirotecnicas
    for k in range(3):
        a = 120 * k + 30; T = Tr(*pol(.27, a, .092)) @ Rot(a) @ Rot(90, "X") @ Tr(0, 0, -.15); O += botella(.066, .29, ("carbono", "carbono", "pintura_vieja")[k], T, 22); O += [bl((.05, .032, .070), "aluminio", M=Tr(*pol(.27, a, .051)) @ Rot(a) @ Tr(0, s * .08), b=.004) for s in (-1, 1)]
        O += cano([pol(.315, a + 37, .092), pol(.30, a + 50, .092), pol(.12, a + 56, .10), pol(.075, a + 56, .10)], .009, "inox_pulido"); O += [cable(pol(.32, a + 33, .10), (0, 0, 1), pol(.05, a + 60, .135), (0, 0, 1), .004, "plastico_naranja", .35, 8)]
    O += [torno("m", [(.085, .014), (.085, .085), (.075, .095), (.075, .125), (.060, .135), (0, .135)], ["aluminio", "aluminio", "inox_usado", "inox_usado", "inox_usado"], 24, suave=30)] + clones(conector(.013, "aluminio_oro", Tr(.05, 0, .134)), [Rot(120 * i + 90) for i in range(3)])
    O += [cal("explosivo", pol(.42, 72, .0145), Z, .07, -20), cal("placa_general", pol(.41, -50, .0145), Z, .05, 40), zc(calc("retirar", R - .0045, 40 + 8, .285, .045), .75), zc(calc("polvo_gris", R - .0045, -14, .22, .15), .5), zc(calc("serie_4", R - .0045, 17, .285, .025), .75), zc(cinta_cil(R - .006, -47, .27, .10, .035, "cinta_plata", 12, sem=1), .7)]
    fija = armar("airbag", O, pila(L, ("globo", (0, 0, 0))), f, L, ze=dict(globo=0), ao=.2)
    # inflado: seis almohadas que cuelgan del aro, cosidas entre si, con refuerzos y suela
    G = []; h = .80; rb = .345; q = 13; pr = [(max(0, rb * (1 - abs(2 * t - 1) ** 3.0) ** .42), -h + h * t) for t in [i / q for i in range(q + 1)]]; pr[0] = (0, -h); pr[-1] = (0, 0)
    for i in range(6):
        T = Tr(*pol(.655, 60 * i + 30, .035)) @ Rot(60 * i + 30) @ Rot(-7, "Y"); o = torno("g", pr, "nylon_librea", 26, suave=70, mascaras=[float(i % 2)] * (q + 1)); arrugar(o, .014, .16, i * 1.7)
        t_ = tramo_pts(pr, 1, q - 1); t_ = [(a[0] + (b[0] - a[0]) * k / 3, a[1] + (b[1] - a[1]) * k / 3) for a, b in zip(t_, t_[1:]) for k in range(3)][2:] + t_[-1:]; G.append(poner(cenir(repetir(tela([[(r_ + .006, -.012, z), (r_ + .006, .012, z)] for r_, z in t_[::-1]], "kevlar"), [Rot(45 * k + 22) for k in range(8)], 60), o, .004), T)); faja = cenir(torno("b", [(interp(pr, z) + .009, z) for z in (-.47, -.44, -.41, -.38)], "kevlar", 26, suave=60), o, .007); poner(o, T); G.append(o)
        G += [poner(torno("s", [(0, -h - .018)] + [(q_, -h + h * (1 - (1 - (q_ / rb) ** (1 / .42)) ** (1 / 3)) / 2 - .017) for q_ in (.09, .16, .21, .25)] + [(.258, -h * .905)], "goma", 22, suave=60), T), poner(faja, T), poner(torno("v", [(.10, -.012), (.10, .006), (.055, .012), (.055, .028), (0, .028)], ["aluminio", "aluminio", "goma", "goma"], 18, suave=30), T)]
        a = (15, 160, 40, 200, -30, 100)[i]; k = ("nylon_naranja", "nylon_blanco", "cinta_plata", "nylon_azul", "nylon_blanco", "nylon_naranja")[i]; z = (-.24, -.56, -.30, -.60, -.55, -.22)[i]; G.append(poner(cinta_cil(interp(pr, z) + .010, a, z, .15, .11, k, 9, sem=i), T)); G.append(poner(calc("polvo_rojo" if i % 2 else "polvo_gris", rb + .014, a + 60, -.64, .20), T))
    G += [torno("c", [(0, -.63), (.20, -.61), (.32, -.535), (.375, -.41), (.355, -.28), (.24, -.19), (0, -.16)], "nylon_librea", 24, suave=70), tubo("v", [(0, 0, -.18), (0, 0, .01)], .05, "tela_gris", 10)]; G[-1]["libre"] = 1   # la manga de inflado entra al estuche
    return [fija, armar("airbag__globo", G, [("suelo", (0, 0, -h + .035))], ao=.35)]
def tramo_pts(p, a, b): return p[a:b + 1]

# =========================================================== ESCUDOS TERMICOS ===========================================================
def todo_lin(O, chico=.05):
    """Todo se estira en proporcion a la altura, salvo la tornilleria y las piezas de menos de 'chico' metros de alto, que quedan rigidas."""
    for o in plano(O):
        c = [v.co.z for v in o.data.vertices]
        if not o.get("zf") and max(c) - min(c) > chico: lin(o)
    return O

@P.pieza("escudo_ablativo")
def escudo_ablativo():
    D, L = medidas("escudo_ablativo"); R = D / 2; Rc = 1.2 * D; f = lambda z: min(1, max(0, z / L)); zr = lambda r: Rc - math.sqrt(Rc * Rc - r * r); r_ = random.Random(8); O = []
    pf = [(r, zr(r)) for r in [1.70 * i / 14 for i in range(15)]] + [(1.80, .358), (1.88, .406), (1.94, .455), (1.98, .505), (R, .552), (R, L)]; O.append(torno("b", [(q - .010 * (q > 1.7), z + .010) for q, z in pf[:-1]], "goma_roja", 72, suave=50))   # silicona roja en las juntas
    rs = (.30, .74, 1.20, 1.66); F = [(zr(rs[i]), zr(rs[i + 1]), (6, 12, 20)[i], (0, 7, 4)[i]) for i in range(3)]; c = torno("c", [(0, 0), (.10, zr(.1)), (.20, zr(.2)), (.288, zr(.288)), (.288, zr(.288) + .012)], "ablativo_quemado", 36, suave=40); O.append(c); foco = Vector((.35, -.62, 0))   # punto de estancamiento corrido por el angulo de ataque: alrededor todo tostado
    def mt(k, i):
        n, fase, q = ((6, 0, .52), (12, 7, .97), (20, 4, 1.43), (24, 0, 1.85))[k]
        if (k, i) in ((1, 8), (2, 17), (2, 3)): return "ablativo"
        return "ablativo_quemado" if (pol(q, fase + 360 * (i + .5) / n) - foco).length < 1.30 + r_.uniform(-.16, .16) else "ablativo"
    rar = {(k, i): mt(k, i) for k, (a, b, n, _) in enumerate(F) for i in range(n)}; O += revestir(pf, F, .020, "ablativo", .5, 6, .004, -.020, (), rar, .0004)
    O += revestir(pf, [(zr(1.668), .540, 24, 0)], .020, "ablativo", .5, 4, .004, -.020, (), {(0, i): mt(3, i) for i in range(24)}, .002)
    for i in range(6): a = 60 * i + 14; O.append(poner(torno("t", [(0, -.0015), (.050, -.0015), (.055, .001), (.055, .012)], ("ablativo", "ablativo_quemado")[i % 2], 18, suave=40), Tr(*pol(1.43, a, zr(1.43))) @ Rot(a) @ Rot(-math.degrees(math.asin(1.43 / Rc)), "Y")))
    O += [torno("r", [(R - .012, .540), (R, .546), (R, .590), (R - .004, L), (R - .10, L), (R - .10, L - .03)], ["titanio", "titanio", "titanio", "aluminio", "aluminio"], 96, suave=30), pern_cil(R - .002, .568, 48, .010), pern_circ(R - .05, L, 48, .011, fase=3.75)]
    # cara de atras: cuba de carbono con nervios, aro, zapatas de separacion y cableado de sensores
    cu = [(R - .10, L - .03), (1.84, .52), (1.40, .37), (.90, .27), (.45, .225), (0, .215)]; zc2 = lambda r: np.interp(r, [q for q, _ in cu[::-1]], [z for _, z in cu[::-1]]); O.append(torno("c", cu, "carbono_mate", 72, suave=50))
    O.append(repetir(placa("n", [(.42, zc2(.42) - .01), (.42, zc2(.42) + .07), (.9, zc2(.9) + .10), (1.4, zc2(1.4) + .10), (1.84, L - .015), (R - .105, L - .015), (R - .105, .50), (1.40, .355), (.90, .26)], .014, "carbono", "XZ", 0), [Rot(30 * i) for i in range(12)])); O += [torno("a", [(q, zc2(q) - .01), (q, zc2(q) + h_), (q + .05, zc2(q) + h_), (q + .05, zc2(q + .05) - .01)][::-1], "carbono", 72, suave=30) for q, h_ in ((.40, .09), (1.36, .115))]
    for i in range(6): a = 60 * i + 15; M = Tr(*pol(1.62, a, zc2(1.62))); O += [poner(torno("z", [(.13, -.03), (.13, .05), (.10, .08), (.085, L - zc2(1.62) - .012), (.075, L - zc2(1.62)), (.04, L - zc2(1.62)), (.04, L - zc2(1.62) - .02), (0, L - zc2(1.62) - .02)], ["titanio"] * 6 + ["hollin"], 24, suave=30), M), poner(pern_circ(.112, .066, 6, .010), M)]
    O += [disco(.30, .035, "aluminio", 36, z=.215)] + clones(conector(.026, "aluminio_oro"), [Tr(*pol(.17, 60 * i, .250)) for i in range(5)]) + conector(.026, "plastico_rojo", Tr(*pol(.17, 300, .250))); O += [tubo("s", [pol(.17, 72 * i + 20, .30), pol(.36, 72 * i + 22, .33), pol(.75, 72 * i + 24, .28), pol(1.25, 72 * i + 25, .355), pol(1.48, 72 * i + 25, .44)], .009, "hollin", 6, curva=.08) for i in range(5)] + [repetir(bl((.05, .035, .022), "aluminio_negro", b=.003), [Tr(*pol(q, 72 * i + 24.3, zc2(q) + .010)) @ Rot(72 * i + 24) for i in range(5) for q in (.75, 1.15)])]
    O += [cal("placa_general", pol(.85, 95, zc2(.85) + .004), (0, -.15, 1), .12, 5), cal("no_pisar", pol(1.15, 164, zc2(1.15) + .006), (.2, 0, 1), .10, 74), cal("izar", pol(R - .05, 45, L + .001), Z, .035, -45), calc("serie_7", R + .0005, -60, .568, .026), cinta(.30, .07, "mli_ambar", Tr(*pol(1.12, -35, zc2(1.12) + .009)) @ Rot(35) @ Rot(-14, "Y"), sem=4), calrev("quemadura_0", pf, 1.30, 150, 1.0), calrev("quemadura_1", pf, 1.42, 62, .75), calrev("quemadura_0", pf, 1.60, 235, .55, 70), calrev("negro_chorreado_0", pf, 1.60, 105, .62), calrev("negro_chorreado_1", pf, 1.62, 10, .60), calrev("rasponazo_2", pf, 1.05, 28, .16)]
    todo_lin(O); return [armar("escudo_ablativo", O, pila(L), f, L, extra=dict(borde=.552), ao=.45)]

@P.pieza("escudo_losetas")
def escudo_losetas():
    D, L = medidas("escudo_losetas"); R = D / 2; f = lambda z: min(1, max(0, z / L)); nc, nf = 22, 20; pa = 180 / nc; dz = L / nf; h0 = .012; h1 = .058; r_ = random.Random(4); O = []; Rm = R + h1; ku, kv = .3 / gr(pa), .24 / dz
    # chapa de acero con espigas, manta aislante y losetas hexagonales en la misma grilla que la textura
    O += [lin(losa([(R - .004, 0), (R - .004, L)], -180, 0, .010, "inox_usado", 66, .001)), lin(losa([(R + .006, .004), (R + .006, L - .004)], -179.3, -.7, .006, "manta", 66, .002))]
    ys, yl = .0731 / .24 * dz, .1669 / .24 * dz; HEX = [(.5, -ys), (.5, ys), (0, yl), (-.5, ys), (-.5, -ys), (0, -yl)]; G = {}
    def loseta(i, j, hueco=.018, alto=h1, bis=.10):
        """Hexagono curvado sobre el cilindro; en los bordes z=0 y z=L queda cortado recto para que calce con otro panel."""
        cz = j * dz; cu = i + .5 * (j % 2); rec = [(u, max(-cz, min(L - cz, z))) for u, z in HEX]; rec = [p for k, p in enumerate(rec) if (Vector(p) - Vector(rec[k - 1])).length > 1e-5]
        if len(rec) < 3: return
        V, n = [], len(rec); c0 = sum((Vector(p) for p in rec), Vector((0, 0))) / n
        for e, h in ((1 - hueco * 2, h0), (1 - hueco * 2, alto - .006), (1 - hueco * 2 - bis, alto)):
            for u, z in rec: q = c0 + (Vector((u, z)) - c0) * e; z2 = q.y if 0 < cz + z < L else z; a = gr(-180 + (cu + q.x) * pa); V.append(((R + h) * math.cos(a), (R + h) * math.sin(a), cz + z2, (cu + q.x) * .3, (cz + z2) * kv))
        F_ = [tuple(range(2 * n, 3 * n))] + [(k * n + q, k * n + (q + 1) % n, (k + 1) * n + (q + 1) % n, (k + 1) * n + q) for k in (0, 1) for q in range(n)]; return V, F_
    falta = {(15, 7), (16, 7), (4, 14)}; hund = {(8, 3), (13, 12)}
    for j in range(nf + 1):
        for i in range(nc + (0 if j % 2 else 1)):
            if j % 2 == 0 and i in (0, nc): continue
            if (i, j) in falta: continue
            q = loseta(i, j, alto=h1 - (.010 if (i, j) in hund else r_.uniform(0, .002)))
            if q: m = "losetas"; v = r_.random(); m = "losetas_blancas" if v < .012 else "pintura_gris_osc" if v < .035 else "ablativo_quemado" if v < .05 else m; G.setdefault(m, []).append(q)
    for m, Q in G.items():
        vs, fs, uv = [], [], []
        for V, F_ in Q:
            o = len(vs); vs += [v[:3] for v in V]
            for c in F_: fs.append(tuple(o + k for k in c)); uv.append(tuple((V[k][3], V[k][4]) for k in c))
        O.append(lin(obj("t", vs, fs, m, uv, suave=20)))
    O.append(suelto(repetir(torno("e", [(.007, 0), (.007, .030), (0, .030)], "titanio", 8), [mc(R + h0 - .004, -180 + (i + .5 * (j % 2) + u) * pa, j * dz + v) for i, j in falta for u, v in ((.2, -.05), (-.2, -.05), (0, .08))])))
    O += [lin(losa([(R - .006, 0), (R - .006, L)], a0, a0 + 1.3, .034, "inox_usado", 1, .004)) for a0 in (-181.2, -.1)] + [zc(losa([(R - .05, z), (R - .05, z + .05)], -179, -1, .05, "inox_usado", 48, .004), v) for z, v in ((.0, 0), (L - .05, 1))]   # listones laterales y aros de empalme por dentro
    O += [zc(calc(n_, Rm + .004, a, z, h, g), f(z)) for n_, a, z, h, g in (("marcador_1", -62, 1.62, .09, 4), ("marcador_3", -118, 3.36, .08, -3), ("polvo_gris", -140, .9, .8, 0), ("polvo_gris", -48, 3.6, .9, 0))]; O += [zc(cinta_cil(Rm + .001, -132, 1.95, .34, .07, "mli_ambar", 24, sem=2), f(1.95))]
    return [armar("escudo_losetas", O, pila(L), f, L, ao=.3)]

def calrev(nombre, perf, r0, ang, alto, giro=0.0, fuera=.003, nu=8, nv=6):
    """Calcomania sobre cualquier superficie de revolucion: centrada en el radio r0 del perfil; 'arriba' sigue el perfil."""
    P_ = [Vector((r, z)) for r, z in perf]; L_ = [0.0]
    for a, b in zip(P_, P_[1:]): L_.append(L_[-1] + (b - a).length)
    s0 = next(L_[i] + (L_[i + 1] - L_[i]) * (r0 - P_[i].x) / (P_[i + 1].x - P_[i].x) for i in range(len(P_) - 1) if min(P_[i].x, P_[i + 1].x) - 1e-9 <= r0 <= max(P_[i].x, P_[i + 1].x) + 1e-9 and abs(P_[i + 1].x - P_[i].x) > 1e-9); w = alto * B._calco_uv(nombre)[4]; c, q = math.cos(gr(giro)), math.sin(gr(giro))
    def f(a, b):
        x, y = (a - .5) * w, (b - .5) * alto; X_, S = x * c - y * q, min(max(s0 + x * q + y * c, 0), L_[-1]); i = max(k for k in range(len(P_) - 1) if L_[k] <= S + 1e-9); t = (P_[i + 1] - P_[i]).normalized(); p = P_[i] + t * (S - L_[i]) + Vector((t.y, -t.x)) * fuera; an = gr(ang) + X_ / r0; return (p.x * math.cos(an), p.x * math.sin(an), p.y)
    return B._calco_malla(nombre, nu, nv, f)
def corona(perf, n, amp, mt, fase=0.0, masc=None):
    """Tela plegada en acordeon alrededor del eje: perfil de revolucion con pliegues radiales (n) de profundidad amp en el medio y nula en los bordes."""
    m = len(perf); vs, fs, uv = [], [], []; N = 2 * n; arc = [0.0]
    for a, b in zip(perf, perf[1:]): arc.append(arc[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for i, (r, z) in enumerate(perf):
        t = Vector((perf[min(i + 1, m - 1)][0] - perf[max(i - 1, 0)][0], perf[min(i + 1, m - 1)][1] - perf[max(i - 1, 0)][1])).normalized(); w = math.sin(math.pi * i / (m - 1)) ** .5
        for k in range(N): d = amp * w * ((k % 2) * 2 - 1 + .35 * math.sin(k * 1.7 + i)); a = TAU * (k + .25 * math.sin(k * .9) + .5 * w * math.sin(i * 1.1)) / N + fase; vs.append(((r + t.y * d) * math.cos(a), (r + t.y * d) * math.sin(a), z - t.x * d))
    rm = max(r for r, _ in perf)
    for i in range(m - 1):
        for k in range(N): k2 = (k + 1) % N; fs.append((i * N + k, i * N + k2, (i + 1) * N + k2, (i + 1) * N + k)); u = TAU * rm / N * 1.6; uv.append(((u * k, arc[i]), (u * (k + 1), arc[i]), (u * (k + 1), arc[i + 1]), (u * k, arc[i + 1])))
    return obj("corona", vs, fs, mt, uv, mascara=None if masc is None else [masc] * len(vs), suave=50)

@P.pieza("escudo_inflable", vista_doble)
def escudo_inflable():
    D, L = medidas("escudo_inflable"); R = D / 2; f = lambda z: min(1, max(0, z / L)); O = []; na = [(0, 0), (.35, .020), (.70, .085), (1.05, .195), (1.40, .322), (1.75, .450), (2.10, .578)]
    O += [torno("n", na[:4], "ablativo_quemado", 64, suave=50), torno("n", [(1.05, .183), (1.08, .188), (1.10, .213)], "titanio", 64, suave=30), torno("n", [(q, z) for q, z in na[3:]], "tela_gris", 64, suave=50)]; O += revestir([(q, z - .0) for q, z in na], [(.0205, .083, 6, 0), (.087, .192, 12, 8)], .012, "ablativo", .8, 6, .003, .0, (), {(0, 2): "ablativo_quemado", (1, 3): "ablativo_quemado", (1, 4): "ablativo_quemado", (1, 9): "carbono_carbono"}, .0003)
    O.append(repetir(tubo("c", [pol(q, 0, z - .006) for q, z in na[3:]], .010, "kevlar", 5), [Rot(15 * i) for i in range(24)], 60))   # costuras de los gajos
    pk = [(2.08, .56), (2.36, .52), (2.70, .60), (2.90, .78), (2.93, .96), (2.86, 1.12), (2.78, 1.19)]; O.append(corona(pk, 54, .030, "tela_gris")); O.append(corona([(2.46, .73), (2.73, .82), (2.83, .95), (2.77, 1.18)], 30, .02, "nylon_librea", .05, 1.0))   # paquete plegado
    cor = [(2.12, .535), (2.36, .475), (2.72, .555), (2.945, .76), (2.975, .96), (2.92, 1.16), (2.90, 1.21)]; O.append(repetir(loft([[(q, -.035, z), (q + .006, 0, z - .002), (q, .035, z)] for q, z in cor], "kevlar", False, suave=60), [Rot(15 * i + 7.5) for i in range(24)], 60)); O.append(repetir(bl((.10, .13, .035), "titanio", b=.008), [mc(2.975, 15 * i + 7.5, .90, 4) for i in range(24)])); O.append(repetir(torno("b", [(.018, -.055), (.018, .055), (0, .055)], "plastico_naranja", 8), [mc(2.975, 15 * i + 7.5, .90, 4) @ Tr(0, 0, .030) @ Rot(90, "Y") for i in range(24)]))
    O += [torno("r", [(2.72, 1.17), (R - .01, 1.18), (R, 1.19), (R, L - .006), (R - .006, L), (2.72, L), (2.72, 1.17)], "aluminio", 96, suave=30), pern_cil(R - .002, 1.25, 48, .012), pern_circ(2.90, L, 48, .013, fase=3.75), torno("t", [(2.72, 1.19), (2.30, 1.02), (0, .98)], "aluminio", 64, suave=30)]
    # interior: botellas de inflado, colector, valvulas y aviónica
    for i in range(6):
        a = 60 * i; O += tanque_esf(.27, ("titanio", "carbono", "titanio", "mli_oro", "titanio", "carbono")[i], Tr(*pol(1.75, a, 1.24)), 28, boca=False); O += [repetir(viga("p", (.24, 0, -.04), (.40, 0, -.25), .03, .03, "aluminio", .004), [Tr(*pol(1.75, a, 1.24)) @ Rot(a + 45 + 90 * j) for j in range(4)])]; O += cano([pol(1.48, a, 1.24), pol(1.15, a, 1.24), pol(1.05, a, 1.16), pol(.86, a, 1.10)], .024, "inox_pulido"); O += valvula(.045, "inox_usado", Tr(*pol(1.28, a, 1.245)) @ Rot(a), mv="plastico_rojo" if i != 3 else "plastico_azul"); O += cano([pol(2.02, a + 8, 1.14), pol(2.25, a + 14, 1.10), pol(2.55, a + 15, 1.16), pol(2.72, a + 15, 1.24)], .030, "tela_gris", tuercas=(True, True))
    O += [toro("c", .80, .055, "inox_pulido", 1.10, 40, 10)] + [repetir(bl((.10, .06, .09), "aluminio", (.80, 0, 1.03), .008), [Rot(60 * i + 30) for i in range(6)])] + caja_elec(.52, .38, .16, "aluminio_negro", 4, alet=7, M=Tr(0, .05, .985), raro=2) + [cable((-.12 + .08 * i, -.16, 1.05), (0, -1, .1), pol(1.5, 250 + 25 * i, 1.002), (0, 0, 1), .012, "hollin", .3, 8) for i in range(4)]
    O += [cal("alta_presion", pol(2.52, 30, 1.107), (-.35 * .87, -.35 * .5, 1), .16, -60), cal("explosivo", (.55, -.62, .984), (0, 0, 1), .16, 30), cal("placa_general", (-.60, -.35, .984), Z, .16, -10), zc(calc("retirar", R + .001, -38, 1.30, .07), 1), zc(calc("hollin_0", R + .001, -90, 1.29, .18), 1), zc(cinta_cil(2.935, -31, .94, .17, .09, "cinta_plata", 14, sem=6), f(.96)), cal("quemadura_0", (.55, -.75, .150), (.25, -.30, -1), .55)]
    for q in plano(O):   # solo crece la pared del aro: la nariz, el paquete y los equipos quedan abajo y la falda inflada calza con cualquier largo
        if q.name.split(".")[0] == "r" and max(v.co.z for v in q.data.vertices) > L - .001: lin(q)
        elif not q.get("cal"): zc(q, 1 if min(v.co.z for v in q.data.vertices) > L - .02 else 0)
    fija = armar("escudo_inflable", O, pila(L, ("globo", (0, 0, 0))), rampa(1.20, L - .01), L, ze=dict(globo=0), kmin=.86, ao=.5)
    # inflado: ocho toros apilados sobre un cono de 70 grados, correas y manta termica flexible por delante. Diametro 18 m
    G = []; ca, sa = math.cos(gr(20)), math.sin(gr(20)); t = .46; pas = .855; ce = [(2.62 + pas * ca * i, .985 + pas * sa * i) for i in range(7)]; ult = (18 / 2 - .30, ce[-1][1] + .30 + .06)
    for i, (r, z) in enumerate(ce): o = toro("t", r, t, "nylon_librea", z, 96, 14); mascara(o, float(i % 2)); G.append(o)
    G.append(toro("t", ult[0], .30, "nylon_librea", ult[1], 96, 10)); g_ = t + .05; fr = [(1.90, .485)] + [(r + sa * g_, z - ca * g_) for r, z in ce] + [(ult[0] + sa * .33, ult[1] - ca * .33), (ult[0] + .30, ult[1] - .10), (ult[0] + .30, ult[1] + .06), (ult[0] + .18, ult[1] + .27)]; G.append(torno("m", fr, "tela_gris", 96, suave=60)); fi = [(q - .02, z + .045) for q, z in fr][::-1]; G.append(torno("m", fi, "kevlar", 96, suave=60))
    G.append(repetir(tubo("c", [pol(q, 0, z - .012) for q, z in fr], .016, "kevlar", 5, tapas=False), [Rot(15 * i) for i in range(24)], 60))
    tr_ = [(ce[0][0] - t - .02, ce[0][1] + .05)] + [(r - sa * (t + .012), z + ca * (t + .012)) for r, z in ce] + [(ult[0] - sa * .31, ult[1] + ca * .31), (ult[0] + .31, ult[1] + .02)]; G.append(repetir(loft([[(q, -.045, z), (q, .045, z)] for q, z in tr_], "kevlar", False, suave=70), [Rot(7.5 * i + 3.75) for i in range(48)], 70))   # correas radiales por detras
    G.append(repetir(loft([[(ce[i][0] + t * math.cos(gr(b)) * 1.045, s * .03, ce[i][1] + t * math.sin(gr(b)) * 1.045) for s in (-1, 1)] for i, b in ((k // 6, 160 - (k % 6) * 28) for k in range(42))], "nylon_naranja", False, suave=70), [Rot(30 * i) for i in range(12)], 70))
    for i in range(6): a = 60 * i + 15; G += [tubo("m", [pol(2.55, a, 1.42), pol(2.95, a, 1.62), pol(3.6, a, 1.86), pol(4.4, a, 2.12)], .035, "tela_gris", 8, curva=.12), poner(torno("b", [(.09, -.02), (.09, .03), (.05, .05), (.05, .11), (0, .11)], "aluminio", 14, suave=30), Tr(*pol(4.4, a, 2.03)))]
    for k, (i, a, m) in enumerate(((1, 20, "nylon_naranja"), (3, 130, "nylon_blanco"), (5, 215, "nylon_azul"), (4, -40, "cinta_plata"), (2, 300, "nylon_blanco"))): r, z = ce[i]; G.append(cinta(.60, .32, m, marco(pol(r - .17 * t, a, z + t * .99), pol(-.2, a, 1.0)) @ Rot(a + 90 + 9 * k), g=.004, sem=k))
    G += [calrev(n_, fr, q, a, h, g, .012) for n_, q, a, h, g in (("quemadura_0", 4.2, -80, 1.6, 0), ("quemadura_1", 6.0, -30, 1.8, 40), ("quemadura_0", 5.2, 60, 2.2, 90), ("aceite_2", 3.9, 170, 1.7, 0), ("negro_chorreado_0", 6.6, 215, 2.0, 0), ("polvo_gris", 7.4, 110, 1.6, 0))]
    return [fija, armar("escudo_inflable__globo", G, ao=1.0)]

# =========================================================== PASADOR Y RUEDA ===========================================================
@P.pieza("pasador_captura")
def pasador_captura():
    D, L = medidas("pasador_captura"); h = L / 2; O = [bl((.05, D * .92, L * .96), "inox_usado", (.008, 0, 0), .010), bl((.022, D * .70, L * .74), "titanio", (.040, 0, 0), .006), pern([cara(.033, y, z) for y, z in pts_rect(D * .81, L * .85, 6, 5)], .013, mt="acero")]
    for s in (-1, 1): O += [poner(placa("n", [(.04, -.22), (.10, -.215), (.34, -.115), (.34, .115), (.10, .215), (.04, .22)], .030, "titanio", "XZ", .004, [[tuple(Vector((.135, z)) + pol(.045, 30 * i).xy) for i in range(12)] for z in (-.115, .115)]), Tr(0, s * .125, 0)), poner(placa("n", [(.04, -.29), (.075, -.28), (.31, -.125), (.31, .125), (.075, .28), (.04, .29)], .022, "titanio", "XY", .003), Tr(0, 0, s * .118))]
    T = marco((0, 0, 0), X); O += [poner(torno("p", [(.125, .33), (.135, .335), (.135, .375), (.125, .385), (.088, .39), (.088, .60), (.092, .605), (.092, .61)], ["titanio", "titanio", "titanio", "titanio", "inox_usado", "inox_usado", "inox_usado"], 36, suave=30), T), poner(torno("b", [(.092, .60), (.118, .612), (.126, .640), (.120, .672), (.095, .690), (.055, .698), (0, .700)], "titanio", 36, suave=50), T), poner(torno("g", [(.119, .614), (.124, .622), (.124, .636), (.1265, .640)], "goma", 36, suave=40), T), poner(torno("c", [(.0885, .40), (.0915, .403), (.0915, .44), (.0885, .443)], "laton", 36, suave=30), T), poner(pern_circ(.112, .384, 10, .009, mt="acero"), T)]
    # zapata de apoyo con caras pulidas por el roce, bloqueo hidraulico y mangueras
    O += [bl((.15, .19, .028), "inox_pulido", (.505, 0, -.092), .006), bl((.15, .19, .020), "inox_usado", (.505, 0, .090), .006)] + telescopio((.055, .20, -.20), (.30, .145, -.035), .030, .017, "aluminio_negro", "inox_pulido", .62, 14) + telescopio((.055, -.20, -.20), (.30, -.145, -.035), .030, .017, "aluminio_negro", "inox_pulido", .62, 14) + [esf(.026, "titanio", (.30, s * .145, -.035), 12) for s in (-1, 1)] + [bl((.05, .075, .075), "acero", (.050, s * .20, -.205), .008) for s in (-1, 1)]
    O += [cable((.06, s * .20, -.13), (.6, 0, 1), (.045, s * .11, .235), (.8, 0, .5), .010, "goma", .6, 10) for s in (-1, 1)] + [c for s in (-1, 1) for c in conector(.017, "inox_usado", cara(.050, s * .11, .235))] + caja_elec(.10, .075, .045, "aluminio_negro", 2, M=cara(.050, 0, .238), raro=0)
    O += [calm("max_carga", cara(.0525, .0, -.255), .040), calm("rayas", cara(.0525, .0, -.196), .036), calm("rasponazo_0", marco((.505, 0, -.1065), (0, 0, -1), X), .055), calm("rasponazo_1", marco((.42, -.0905, -.0), (0, -1, 0)), .035), calm("quemadura_0", cara(.0345, -.20, .13), .20), calm("oxido_chorreado_0", cara(.0345, .285, -.12), .22), calm("serie_3", cara(.0525, -.17, .262), .018), calm("izar", marco((.20, -.1405, .0), (0, -1, 0)), .028)]
    return [armar("pasador_captura", O, [("apoyo", (.505, 0, -.106))], ao=.12)]

@P.pieza("rueda_rover")
def rueda_rover():
    D, L = medidas("rueda_rover"); xr = .385; zr_ = -.015; O = [bl((.022, .22, .26), "aluminio", (.004, 0, .11), .004), pern([cara(.015, a, .11 + b) for a in (-.088, .088) for b in (-.105, 0, .105)], .0075)]
    # soporte, brazo acodado con tubo de titanio, muñon del motor y resorte de torsion
    O += [poner(placa("o", [(0, -.09), (.05, -.075), (.105, -.02), (.108, .025), (.085, .05), (0, .09)], .014, "aluminio", "XZ", .002), Tr(0, s * .050, .11)) for s in (-1, 1)] + [cil_eje(.013, .125, "titanio", marco((.078, 0, .115), (0, 1, 0)), 12), cil_eje(.028, .084, "aluminio_oro", marco((.078, 0, .115), (0, 1, 0)), 18)] + [tubo("r", [(.112, -.044, .115)] + [(.078 + .034 * math.cos(k * .8), -.032 + .0032 * k, .115 + .034 * math.sin(k * .8)) for k in range(21)] + [(.078 + .034 * math.cos(16), .044, .115 + .034 * math.sin(16))], .0042, "acero", 5)]
    O += [tubo("b", [(.078, 0, .115), (.155, 0, .085), (.175, 0, .02), (.20, 0, zr_)], .021, "aluminio_cepillado", 14, curva=.05), poner(torno("m", [(.030, -.055), (.046, -.05), (.050, -.035), (.050, .045), (.058, .050), (.058, .062), (.030, .066)], ["aluminio", "aluminio", "mli_oro", "aluminio", "aluminio", "aluminio"], 24, suave=30), marco((.215, 0, zr_), X)), poner(aletas(.07, .05, .010, 6, .0025, "aluminio_negro"), marco((.205, 0, zr_ + .050), Z))]
    O += [cable((.19, .035, zr_ + .035), (-.3, .6, .8), (.012, .07, .19), (1, .2, .6), .0055, "hollin", .5, 12), cable((.19, .030, zr_ + .035), (-.3, .8, .5), (.012, .055, .19), (1, .1, .8), .004, "plastico_naranja", .5, 12)] + conector(.011, "aluminio_oro", cara(.014, .064, .19)); c = [Vector(p) for p in bez((.19, .035, zr_ + .035), (-.3, .6, .8), (.012, .07, .19), (1, .2, .6), .5, 12)]; O.append(precintos(c[2:-2], .009, 3))
    O += [calm("serie_5", cara(.0155, -.02, .222), .012), calm("no_tocar", cara(.0155, 0, .005), .012), calm("polvo_rojo", cara(.0157, -.06, .03), .07), cinta(.045, .016, "mli_ambar", marco((.165, -.0215, .055), (0, -1, 0)) @ Rot(-60), sem=2)]
    q = marco((xr, 0, zr_), (0, 0, 1), (0, 1, 0)); fija = armar("rueda_rover", O, [("rueda", (xr, 0, zr_), qm(Rot(-90)))], ao=.12)
    return [fija, armar("rueda_rover__rueda", rueda_malla(.262, .205, polvo="marte_suelo"), [], ao=.12)]

def rueda_malla(R, w, polvo="regolito", n=24, chevron=True):
    """Rueda de malla metalica con tacos de titanio en espiga, aro interior y masa conica. Eje = Y local, centro en el origen."""
    r0 = R * .62; m = 7; sec = [(r0 + (R - r0) * (1 - abs(2 * t - 1) ** 2.4) ** .55, -w / 2 * .94 + w * .94 * t) for t in [i / m for i in range(m + 1)]]; sec[0] = (r0, -w * .47); sec[-1] = (r0, w * .47); O = [uvx(torno("m", sec, "rejilla", 48, suave=60), 1.15 / R)]
    O.append(torno("i", [(R * .80, -w * .20), (R * .82, -w * .16), (R * .82, w * .16), (R * .80, w * .20)], "titanio", 40, suave=40)); O.append(repetir(tubo("v", [(r0 * .98, 0, -w * .435), (R * .815, 0, -w * .165)], R * .012, "acero", 5), [Rot(15 * i) @ (Matrix() if s > 0 else Rot(180, "X")) for i in range(24) for s in (-1, 1)], 60))
    at = lambda t: (interp([(q, z) for q, z in sec], t)); ta = []   # tacos en V remachados a la malla
    for s in (-1, 1):
        S = []
        for k in range(5): y = s * w * (.02 + .40 * k / 4); a = 6.5 * (1 - k / 4) - 2; q = interp(sec, y) + R * .004; d = R * .020; S.append([(q * math.cos(gr(a - 1.9)), q * math.sin(gr(a - 1.9)), y), ((q + d) * math.cos(gr(a - 1.5)), (q + d) * math.sin(gr(a - 1.5)), y), ((q + d) * math.cos(gr(a + 1.5)), (q + d) * math.sin(gr(a + 1.5)), y), (q * math.cos(gr(a + 1.9)), q * math.sin(gr(a + 1.9)), y)])
        ta.append(repetir(loft(S if s > 0 else S[::-1], "titanio", False, suave=25), [Rot(360 * i / n) for i in range(n)], 25))
    O += ta; r = random.Random(int(R * 1000)); zz = np.linspace(-w * .43, w * .43, 13); t = torno("p", [(interp(sec, z) + R * .006, z) for z in zz], polvo, 120, suave=60); bm = bmesh.new(); bm.from_mesh(t.data); bmesh.ops.delete(bm, geom=[c for c in bm.faces if noise.noise(c.calc_center_median() / (R * .16)) + .35 * noise.noise(c.calc_center_median() / (R * .06)) < .34], context="FACES"); bm.to_mesh(t.data); bm.free(); O.append(arrugar(t, R * .010, R * .1, 3))   # polvo apelmazado entre los tacos
    # llanta: disco conico con ventanas y masa
    for s in (-1, 1): O.append(torno("l", [(r0 * 1.05, s * w * .44), (r0 * 1.05, s * w * .49), (r0 * .95, s * w * .50), (r0 * .95, s * w * .42)] if s > 0 else [(r0 * .95, s * w * .42), (r0 * .95, s * w * .50), (r0 * 1.05, s * w * .49), (r0 * 1.05, s * w * .44)][::1], "aluminio", 40, suave=30))
    O.append(repetir(placa("r", [(R * .16, -w * .05), (r0 * .97, w * .42), (r0 * .97, w * .49), (R * .16, w * .10)], R * .10, "aluminio", "XZ", .002), [Rot(60 * i) for i in range(6)])); O.append(repetir(placa("r", [(R * .16, w * .02), (r0 * .97, -w * .49), (r0 * .97, -w * .42), (R * .16, w * .10)], R * .06, "aluminio", "XZ", .002), [Rot(60 * i + 30) for i in range(6)]))
    O += [torno("h", [(0, -w * .34), (R * .13, -w * .34), (R * .19, -w * .26), (R * .19, w * .12), (R * .15, w * .20), (R * .15, w * .30), (R * .11, w * .34), (0, w * .34)], ["titanio", "titanio", "aluminio", "aluminio", "aluminio_oro", "aluminio_oro", "aluminio_oro"], 28, suave=30), pern_circ(R * .13, w * .30, 6, R * .022), torno("t", [(r0 * .95, w * .43), (r0 * .95, -w * .43)], "aluminio", 40)]
    O += [calm("rasponazo_1", Tr(R * .36, 0, w * .31) @ Rot(-22, "Y"), R * .10)]; return poner(plano(O), Rot(-90, "X"))

# =========================================================== EQUIPO DE TIERRA ===========================================================
def barra_z(a, b, r, mt, f, lados=6):
    """Barra cuyos extremos siguen cada uno a su nudo cuando la torre se estira (no engorda ni se deforma)."""
    return _extremos(barra("b", a, b, r, mt, lados), a, b, f)
def viga_z(a, b, w, h, mt, f, bis=0.0): return _extremos(viga("v", a, b, w, h, mt, bis), a, b, f)
def _extremos(o, a, b, f):
    a, b = Vector(a), Vector(b); d = b - a; m = d.length_squared / 2; za, zb = f(a.z), f(b.z); return zfun(o, lambda x, y, z: za if (Vector((x, y, z)) - a).dot(d) < m else zb)
def torre(cx, cy, lado, zs, f, rl, rd, ml, mh, md, lados=8, caras=(0, 1, 2, 3), cart=None, doble=False):
    """Columna de celosia cuadrada: montantes, travesanos por nudo y diagonales. zs = alturas de los nudos."""
    e = lado / 2; C = [Vector((cx + x * e, cy + y * e, 0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; at = lambda k, z: C[k % 4] + Vector((0, 0, z)); O = []
    for k in range(4): O.append(viga_z(at(k, zs[0]), at(k, zs[-1]), rl * 2, rl * 2, ml, f, rl * .2))
    for z in zs: O.append(zc(unir([viga("t", at(k, z), at(k + 1, z), rd * 2, rd * 2, mh) for k in range(4)]), f(z)))
    for i, (a, b) in enumerate(zip(zs, zs[1:])):
        for k in caras:
            p, q = (k, k + 1) if (i + k) % 2 else (k + 1, k); O.append(barra_z(at(p, a), at(q, b), rd * .8, md, f, 6))
            if doble: O.append(barra_z(at(q, a), at(p, b), rd * .8, md, f, 6))
    if cart:   # cartelas atornilladas en los nudos
        n_ = [Vector((0, -1, 0)), Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((-1, 0, 0))]; Ms, zz, Mp, zp = [], [], [], []
        for z in zs:
            for k in range(4):
                for j, s_ in ((k, 1), (k - 1, -1)): M = marco(at(k, z) + n_[j] * rl * 1.02, n_[j]); Ms.append(M @ Tr(s_ * lado * .07, 0)); zz.append(f(z)); Mp += [M @ Tr(s_ * lado * (.07 + u * .035), v * lado * .045, .0066) for u in (-1, 1) for v in (-1, 1)]; zp += [f(z)] * 4
        O += [repetir(bl((lado * .16, lado * .20, .014), cart, b=.003), Ms, zs=zz), repetir(hexa(lado * .014 + .004, lado * .010 + .003, "oxidado"), Mp, 20, zs=zp)]
    return O
@conjunto
def cocodrilo(M, mt="cobre"): return poner([bl((.004, .008, .030), mt, (0, .0035, .018), .001, Rot(9, "X")), bl((.004, .008, .030), mt, (0, -.0035, .018), .001, Rot(-9, "X")), torno("r", [(.004, -.002), (.004, .002)], "acero", 8)], M)

@P.pieza("lanzador_agua")
def lanzador_agua():
    D, L = medidas("lanzador_agua"); tl = pieza_cat("lanzador_agua")["x"]["tubo"]; rp, rf, z0 = .0132, .0172, .0175; O = []; pvc = "plastico_blanco"
    tu = lambda a, b, r=rp, m=pvc: barra("t", a, b, r, m, 18); ac = lambda p, d, l=.036, r=rf, m=pvc: poner(torno("f", [(rp, -l / 2), (r, -l / 2), (r, l / 2), (rp, l / 2)], m, 20, suave=30), marco(p, d))
    # bastidor de PVC en H con tes, tapas y un tapon cambiado
    O += [tu((-.125, 0, z0), (.125, 0, z0))] + [tu((s * .125, -.128, z0), (s * .125, .128, z0)) for s in (-1, 1)] + [ac((s * .125, 0, z0), (0, 1, 0), .062) for s in (-1, 1)] + [ac((s * .100, 0, z0), X, .026) for s in (-1, 1)] + [ac((0, 0, z0), X, .070), ac((0, 0, z0 + .026), Z, .030)]
    for sx, sy, m in ((1, 1, pvc), (1, -1, "plastico_gris"), (-1, -1, pvc)): O.append(poner(torno("t", [(rp - .0003, -.020), (rf, -.020), (rf, .008), (rf - .004, .013), (0, .014)], m, 20, suave=30), marco((sx * .125, sy * .128, z0), (0, sy, 0))))
    # subida, reduccion, tubo de lanzamiento con junta torica
    O += [tu((0, 0, z0), (0, 0, .150)), torno("r", [(rp, .128), (rf, .130), (rf, .164), (.0145, .170), (.0145, .178), (.0108, .180)], "plastico_gris", 20, suave=30), torno("l", [(.0103, .17), (.0103, L + tl - .003), (.0092, L + tl), (.0078, L + tl), (.0078, L + tl - .03)], pvc, 20, suave=35), torno("l", [(.0078, L + tl - .02), (0, L + tl - .02)], "hollin", 12), toro("j", .0106, .0016, "goma", .2625, 20, 8), torno("s", [(.0103, L - .006), (.0158, L - .006), (.0158, L), (.0103, L)], "goma", 20, suave=30)]
    # traba: corona de precintos plasticos con collar corredizo y cordel de disparo
    for i in range(10): a = 36 * i + 9; m = ("plastico_negro", "plastico_blanco")[i in (2, 3, 7)]; O.append(poner(unir([bl((.0016, .0046, .102), m, (.0186, 0, .2165)), bl((.0062, .0068, .0056), m, (.0172, 0, .2690), .0008)]), Rot(a)))
    O += [torno("a", [(.0190, .166), (.0206, .1665), (.0206, .1775), (.0190, .178)], "inox_usado", 24, suave=30), bl((.010, .008, .009), "oxidado", M=mc(.0225, -65, .172), b=.001), torno("c", [(.0205, .190), (.0205, .236), (.0262, .236), (.0268, .234), (.0268, .192), (.0262, .190), (.0205, .190)], pvc, 28, suave=30)]
    for s in (-1, 1): O += [poner(toro("o", .0042, .0012, "acero", 0, 12, 5), marco((s * .0315, 0, .213), (0, 1, 0))), barra("t", (s * .0262, 0, .213), (s * .029, 0, .213), .0014, "acero", 6), tubo("h", [(s * .0315, 0, .210), (s * .046, 0, .045), (s * .040, -.030, .020), (0, -.080, .010)], .0013, "nylon_naranja", 5, curva=.02), poner(toro("o", .0045, .0013, "acero", 0, 12, 5), marco((s * .046, 0, .040), X))]
    O += [tubo("h", [(0, -.080, .010), (.012, -.150, .003), (-.018, -.220, .003), (.004, -.290, .004), (.0, -.318, .012)], .0015, "nylon_naranja", 5, curva=.03), poner(torno("m", [(0, -.042), (.0085, -.040), (.0095, -.02), (.0075, 0), (.0095, .02), (.0085, .040), (0, .042)], "madera_vieja", 14, suave=50), marco((0, -.322, .0105), X))]
    # valvula, manguera e inflador de pie con manometro
    O += [ac((-.125, .134, z0), (0, 1, 0), .020), poner(torno("h", [(0, 0), (rf * .94, 0), (rf * .94, .009), (.0085, .011), (.0085, .020), (0, .020)], "laton", 6, suave=20), marco((-.125, .1425, z0), (0, 1, 0)))] + valvula(.0125, "laton", marco((-.125, .160, z0), (0, 0, 1)) @ Rot(90), mv="plastico_azul"); O += [barra("n", (-.125, .172, z0), (-.125, .190, z0), .0052, "laton", 10), tubo("m", [(-.125, .180, z0), (-.130, .235, .012), (-.200, .262, .0065), (-.300, .225, .0065), (-.345, .160, .012), (-.352, .108, .040)], .0056, "goma", 8, curva=.05), torno_en([(.0060, -.006), (.0068, -.005), (.0068, .005), (.0060, .006)], "inox_usado", marco((-.1255, .186, z0), (0, 1, 0)), 12)]
    B_ = Tr(-.36, .0, 0); O += poner([tubo("b", [(-.042, -.105, .004), (.042, -.105, .004), (.042, .120, .004), (-.042, .120, .004)], .0040, "acero_estructura", 8, curva=.016, cerrado=False), tubo("b", [(-.042, .120, .004), (-.042, -.105, .004)], .0040, "acero_estructura", 8), bl((.090, .050, .003), "pintura_roja", (0, .098, .008), .001), bl((.090, .030, .003), "pintura_roja", (0, -.092, .008), .001)], B_)
    ci = [Vector((-.36, .092, .026)), Vector((-.36, -.045, .072))]; O += [poner(torno("c", [(0, 0), (.012, 0), (.021, .003), (.0235, .010), (.0235, .098), (.021, .103), (.004, .104)], ["aluminio", "aluminio", "aluminio", "pintura_roja", "aluminio", "aluminio"], 22, suave=35), marco(ci[0], ci[1] - ci[0])), barra("v", ci[0].lerp(ci[1], .6), ci[0].lerp(ci[1], 1.10), .0055, "acero", 10), bl((.016, .014, .024), "acero", (-.36, -.058, .081), .002)]
    O += poner([bl((.066, .058, .006), "pintura_roja", (0, 0, 0), .002), aletas(.056, .050, .003, 6, .004, "goma", Tr(0, 0, .003))], Tr(-.36, -.058, .092) @ Rot(-16, "X")) + [viga("p", (-.36 + s * .036, -.072, .088), (-.36 + s * .041, .108, .012), .003, .016, "acero_estructura", .001) for s in (-1, 1)] + [tubo("r", [(-.36 + .017 * math.cos(k * .9), .02 - .0022 * k, .052 + .00076 * k + .017 * math.sin(k * .9)) for k in range(35)], .0014, "acero", 5)]
    O += manometro(.021, Tr(-.36, .114, .042) @ Rot(-52, "X"), 150) + [barra("n", (-.36, .089, .026), (-.36, .112, .040), .0045, "laton", 8)]
    # huellas: cinta en una union, abrazadera oxidada, estacas, rotulos a mano
    O += [torno_en([(rf + .0004, -.014), (rf + .0016, -.013), (rf + .0016, .012), (rf + .0004, .014)], "cinta_plata", marco((.060, 0, z0), X), 18), torno_en([(.0060, -.012), (.0068, -.011), (.0068, .011), (.0060, .012)], "cinta_aislante", marco((-.255, .2435, .0068), (1, .35, 0)), 10)]
    for x, y in ((.125, -.075), (-.125, .070)): O += [tubo("e", [(x - .019, y, .001), (x - .019, y, .031), (x - .010, y, .0365), (x + .010, y, .0365), (x + .019, y, .031), (x + .019, y, .001)], .0022, "oxidado", 6, curva=.006)]
    O += [calc("cinta_3", .0137, -90, .095, .011, 90), poner(calc("polvo_rojo", rp + .0003, 60, .05, .030), Tr(.125, 0, z0) @ Rot(-90, "X")), poner(calc("polvo_gris", rp + .0003, 70, -.06, .040), Tr(-.125, 0, z0) @ Rot(-90, "X")), calm("alta_presion", Tr(-.36, .099, .0097), .012), calc("rasponazo_1", .0270, -40, .214, .016)]
    return [armar("lanzador_agua", O, pila(L), extra=dict(tubo=tl, rtubo=.0103), ao=.05)]

@P.pieza("varilla_guia")
def varilla_guia():
    D, L = medidas("varilla_guia"); f = rampa(.24, L - .03); O = []; za = .158
    # varilla de acero en dos tramos con acople, y punta redondeada
    O += [lin(torno("v", [(.0024, .06), (.0024, .24), (.0024, L - .004), (.0014, L - .0005), (0, L)], "inox_usado", 10, suave=40)), zc(torno("a", [(.0024, .598), (.0030, .600), (.0030, .624), (.0024, .626)], "laton", 10, suave=30), f(.61))]
    # tripode plastico gastado, cabezal inclinable con mariposa y plato antichispa quemado
    for i in range(3):
        a = 120 * i + 60; m = ("plastico_naranja", "plastico_naranja", "plastico_amarillo")[i]; S = []
        for q, z, w, h in ((.020, .084, .024, .020), (.060, .070, .022, .018), (.115, .032, .020, .014), (.140, .007, .022, .012), (.150, .006, .022, .010)): S.append([tuple(Rot(a) @ Vector((q, u * w / 2, z + v * h / 2))) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        O += [loft(S, m, suave=30), poner(disco(.0125, .005, "goma", 14), Tr(*pol(.1405, a, 0))), pern([Tr(*pol(.028, a, .0935)) @ Rot(a) @ Rot(18, "Y")], .0035, mt="acero")]
    O += [torno("h", [(0, .064), (.020, .064), (.026, .068), (.026, .092), (.020, .098), (.012, .100), (.012, .112), (0, .112)], ["plastico_naranja"] * 5 + ["plastico_negro"] * 2, 24, suave=30), esf(.0125, "plastico_negro", (0, 0, .114), 16), bl((.006, .034, .010), "plastico_negro", (.018, 0, .108), .002), barra("m", (.004, 0, .108), (.024, 0, .108), .0022, "acero", 8)]
    O += [torno("p", [(.0026, .1405), (.050, .1405), (.0555, .1435), (.0560, .1450), (.0545, .1446), (.049, .1418), (.0026, .1418)], "acero", 36, suave=35), torno("q", [(.030, .1420), (.0026, .1420)], "hollin", 28), torno("t", [(.0026, .1418), (.0070, .1422), (.0070, za - .002), (.0060, za), (.0026, za)], "plastico_blanco", 16, suave=30)]
    # pinzas de encendido con su cable gastado, capuchon de seguridad colgado y llave
    for s, m in ((-1, "plastico_rojo"), (1, "plastico_negro")): O += cocodrilo(Tr(s * .012, -.018, .1465) @ Rot(-s * 25) @ Rot(68, "X")) + [bl((.007, .010, .022), m, M=Tr(s * .012, -.018, .1465) @ Rot(-s * 25) @ Rot(68, "X") @ Tr(0, 0, -.012), b=.002), tubo("c", [(s * .016, -.030, .140), (s * .024, -.062, .135), (s * .020, -.090, .060), (s * .010, -.120, .004), (s * .016, -.170, .0025), (s * .004, -.215, .0025)], .0016, m, 5, curva=.02)]; O[-1]["libre"] = 1
    O += [torno_en([(.0030, 0), (.0062, .002), (.0062, .024), (.0050, .030), (0, .032)], "plastico_rojo", Tr(.0, .064, .046) @ Rot(170, "X"), 12), tubo("c", [(0, .024, .092), (0, .052, .080), (0, .063, .048)], .0009, "cuerda", 4, curva=.02), poner(plancha([(-.007, 0), (.007, 0), (.007, -.050), (0, -.043), (-.007, -.050)], .0006, "nylon_rojo"), Tr(0, .0665, .018) @ Rot(80, "Y") @ Rot(90, "X"))]
    O += [cinta_cil(.0262, 100, .080, .040, .012, "cinta_aislante", 4, sem=1), cal("quemadura_0", (-.020, .022, .1427), Z, .055), cal("hollin_0", (.018, -.010, .1427), Z, .060), cal("oxido_1", (.030, .026, .1428), Z, .030), calc("precaucion", .0264, -62, .080, .015), calc("marcador_1", .0264, 178, .080, .010), zc(torno("c", [(.0025, .86), (.0029, .861), (.0029, .884), (.0025, .885)], "cinta_plata", 8), f(.87))]
    return [armar("varilla_guia", O, pila(L, ("apoyo", (0, 0, za))), f, L, extra=dict(radio=.0024), ze=dict(apoyo=0), ao=.05)]

def perfil_t(h=.02, w=.0041, lab=.0045, cav=.0098, fondo=.0128, w2=.0055):
    """Seccion de perfil de aluminio ranurado en T."""
    lado = [(h, -h + .0015), (h, -w), (h - lab, -w), (h - lab, -cav), (h - fondo, -w2), (h - fondo, w2), (h - lab, cav), (h - lab, w), (h, w), (h, h - .0015)]; C = []
    for k in range(4): a = gr(90 * k); C += [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in lado]
    return C
@P.pieza("riel_lanzamiento")
def riel_lanzamiento():
    D, L = medidas("riel_lanzamiento"); f = rampa(1.22, L - .06); O = []; h = .02; C = perfil_t(); zp = .44; xp = -.062
    zs = (.30, 1.22, L - .06, L); O += [lin(loft([[(x, y, z) for x, y in C] for z in zs], "aluminio", True, (True, True), 25))]
    # poste de tubo cuadrado abisagrado a la base, con abrazaderas al riel
    pv = .250; O += [bl((.075, .075, .98), "pintura_vieja", (xp - .0125, 0, .70), .006), bl((.078, .078, .006), "oxidado", (xp - .0125, 0, 1.192), .002)]
    for z in (.40, .72, 1.12): O += [bl((.012, .15, .085), "acero_estructura", (-.0265, 0, z), .003), pern([cara(-.0200, s * .058, z + t * .026) for s in (-1, 1) for t in (-1, 1)], .009, mt="acero")] + [bl((.020, .013, .070), "aluminio", (-.010, s * .0275, z), .002) for s in (-1, 1)]
    for s in (-1, 1): O += [poner(placa("o", [(-.075, 0), (.055, 0), (.050, .16), (.020, .215), (-.035, .215), (-.065, .16)], .012, "acero_estructura", "XZ", .002), Tr(xp - .012, s * .050, .095))]
    O += [cil_eje(.016, .150, "acero", marco((xp - .0125, 0, pv), (0, 1, 0)), 16), pern([marco((xp - .0125, s * .070, pv), (0, s, 0)) for s in (-1, 1)], .024, mt="acero"), poner(torno("p", [(0, -.085), (.007, -.083), (.007, .085), (.012, .086), (.012, .100), (0, .102)], "acero", 10, suave=30), marco((xp + .012, 0, .150), (0, 1, 0))), poner(toro("a", .022, .0025, "acero", 0, 16, 6), Tr(xp + .012, .116, .150) @ Rot(90, "Y"))]
    # base de cuatro patas con nivelacion, placa y deflector de llama
    O += [bl((.30, .20, .012), "acero_estructura", (xp - .01, 0, .090), .003), pern([Tr(xp - .01 + a * .13, b * .082, .096) for a in (-1, 0, 1) for b in (-1, 1)], .011, mt="acero")]
    for i, a in enumerate((45, 135, 225, 315)):
        c, e = Vector((xp - .01, 0, .064)) + pol(.06, a), pol(.455, a, .064); O += [viga("p", c, e, .050, .050, ("pintura_amarilla", "pintura_amarilla", "pintura_vieja", "pintura_amarilla")[i], .004), bl((.056, .056, .010), "oxidado", M=Tr(*pol(.455, a, .064)) @ Rot(a), b=.002), barra("t", pol(.445, a, .010), pol(.445, a, .145), .0085, "acero", 10), disco(.042, .012, "acero_estructura", 20, M=Tr(*pol(.445, a, 0))), poner(torno("w", [(.016, 0), (.016, .013), (0, .013)], "acero", 6, suave=20), Tr(*pol(.445, a, .089))), bl((.012, .070, .008), "acero", M=Tr(*pol(.445, a, .145)) @ Rot(a + 20 * i), b=.002)]
    O += [poner(placa("d", [(-.20, -.17), (.20, -.17), (.20, .17), (-.20, .17)], .007, "acero", "XY", .001), Tr(.150, 0, .205) @ Rot(42, "Y")), poner(disco(.12, .0006, "hollin", 32), Tr(.150, 0, .2088) @ Rot(42, "Y"))] + [viga("r", (.060, s * .12, .265), (xp + .09, s * .080, .100), .024, .008, "acero_estructura", .002) for s in (-1, 1)] + [viga("r", (.280, s * .12, .082), (xp + .13, s * .080, .092), .024, .008, "acero_estructura", .002) for s in (-1, 1)]
    O += [cal("quemadura_1", (.128, .02, .2305), (.669, 0, .743), .30), cal("oxido_0", (.235, -.08, .1335), (.669, 0, .743), .16)]
    # tensor trasero, tope, nivel de burbuja, transportador y vientos
    a, b = Vector((xp - .056, 0, 1.02)), Vector((-.330, 0, .098)); O += telescopio(b, a, .017, .010, "acero_estructura", "acero", .55, 12) + [bl((.050, .040, .035), "acero_estructura", (xp - .060, 0, 1.03), .004), bl((.045, .24, .010), "acero_estructura", (-.330, 0, .092), .002), cil_eje(.024, .05, "laton", marco(b.lerp(a, .56), a - b), 6)]
    O += [bl((.010, .030, .030), "acero", (h + .003, 0, zp - .015), .002), pern([cara(h + .008, 0, zp - .015)], .008, mt="acero"), poner(plancha([(0, 0), (.085, 0)] + [(.085 * math.cos(gr(q)), .085 * math.sin(gr(q))) for q in (15, 30, 45, 60, 75, 90)], .003, "aluminio"), marco((xp - .02, -.0585, pv), (0, -1, 0)) @ Rot(45)), poner(torno("n", [(0, 0), (.016, 0), (.016, .010), (.013, .012), (0, .013)], ["aluminio", "aluminio", "aluminio", "plastico_verde"], 18, suave=30), Tr(xp - .10, .055, .096))]
    zv = 2.35; O += [zc(bl((.066, .066, .040), "aluminio_negro", (-.004, 0, zv), .004), f(zv))]
    for g in (125, 235): p, q = Vector((0, 0, zv)) + pol(.036, g), pol(.470, g + (10 if g < 180 else -10), .125); O += [zc(bl((.014, .014, .046), "acero", (q.x, q.y, q.z - .020), .002), f(q.z)), barra_z(q, p, .0022, "acero", f, 5), cil_eje(.006, .085, "laton", marco(Vector(q) + (p - q).normalized() * .12, p - q), 8)]; O[-1]["zf"] = 1; zfun(O[-1], lambda x, y, z: (z - q.z) / (p.z - q.z) * f(zv))
    for s, m in ((-1, "plastico_rojo"), (1, "plastico_negro")): O += [tubo("c", [(.045 + .01 * s, .022 * s, .40), (.07, .05 * s, .33), (.02, .115, .16 + .01 * s), (-.10, .16 + .012 * s, .02), (-.16, .30, .004), (-.10 + .02 * s, .46, .004)], .0035, m, 6, curva=.05)]; O[-1]["libre"] = 1; O += clones(cocodrilo(Matrix()), [Tr(.045 + .01 * s, .022 * s, .405) @ Rot(20 * s, "X") @ Matrix.Scale(1.5, 4)])
    O += [tubo("t", [(xp - .012, -.040, .30), (xp - .02, -.09, .13), (-.14, -.24, .03), (-.17, -.36, .06)], .0035, "plastico_verde", 6, curva=.05), torno_en([(.006, -.02), (.006, .085), (0, .088)], "cobre", Tr(-.17, -.36, .0), 8)]
    # huellas: calcos y remiendos
    fy = lambda z, y=-h - .0004: marco((0, y, z), (0, -1, 0)); O += [zc(calm("regla", fy(z), .27), f(z)) for z in (1.60,)]
    O += [calm("precaucion", marco((xp - .0125, -.0380, .90), (0, -1, 0)), .055), calm("max_carga", marco((xp - .0125, -.0380, .80), (0, -1, 0)), .022), calm("oxido_chorreado_1", marco((xp - .0125, -.0380, 1.10), (0, -1, 0)), .15), calm("oxido_chorreado_0", marco((xp - .0125, .0380, 1.02), (0, 1, 0)), .16), calm("serie_7", marco((xp - .0505, 0, .60), (-1, 0, 0)), .018), zc(calm("cinta_1", fy(3.1) @ Rot(90), .034), f(3.1)), zc(calco("negro_chorreado_1", (h + .0006, 0, .72), X, .34, 0, ancho=h * 1.8), 0)]
    return [armar("riel_lanzamiento", O, pila(L, ("apoyo", (h + .008, 0, zp))), f, L, kmin=.5, extra=dict(cara=h), ze=dict(apoyo=0), ao=.2)]

# --------------------------------------------------------------- torres de lanzamiento
def manguera_corr(pts, r, mt, n, curva=.3, lados=12):
    """Manguera metalica corrugada: tubo con anillos."""
    p = tubo("m", pts, r, mt, lados, curva=curva, seg=8); q = [Vector(v) for v in pts]; Q = []
    for i in range(len(q)):   # misma curva que tubo() para repartir los anillos
        if 0 < i < len(q) - 1:
            a, b, c = q[i - 1], q[i], q[i + 1]; d1, d2 = a - b, c - b; k = min(curva, d1.length * .49, d2.length * .49); p1, p2 = b + d1.normalized() * k, b + d2.normalized() * k; Q += [(p1 * (1 - t) + b * t) * (1 - t) + (b * (1 - t) + p2 * t) * t for t in [j / 8 for j in range(9)]]
        else: Q.append(q[i])
    return [p, repetir(torno("a", [(r * .98, -r * .30), (r * 1.13, -r * .12), (r * 1.13, r * .12), (r * .98, r * .30)], mt, lados, suave=60), reparto(Q, n), 60)]
@conjunto
def reflector(M, w=.34, mt="pintura_vieja"):
    """Proyector de obra: caja con aletas, vidrio y horquilla; alumbra hacia +Z local."""
    O = [bl((w, w * .72, w * .28), mt, (0, 0, -w * .14), w * .04), bl((w * .86, w * .58, .008), "luz_calida", (0, 0, .002)), marco2d(rect_red(w * 1.02, w * .74, w * .04, 2), rect_red(w * .86, w * .58, w * .03, 2), w * .06, "aluminio_negro", 0, -w * .01), aletas(w * .8, w * .6, w * .10, 7, w * .015, "aluminio_negro", Tr(0, 0, -w * .28) @ Rot(180, "X"))]
    O += [bl((w * .03, w * .10, w * .62), "acero_estructura", (s * w * .56, 0, -w * .36), .002) for s in (-1, 1)] + [bl((w * 1.15, w * .10, w * .03), "acero_estructura", (0, 0, -w * .67), .002)]; return poner(O, M)

@P.pieza("abrazadera")
def abrazadera():
    D, L = medidas("abrazadera"); f = rampa(-L + .50, -.62); xc, la = .84, .56; e = la / 2; O = []; n = 6; zs = [-L + .12 + (L - .12 + .16) * i / n for i in range(n + 1)]
    # columna de celosia que crece hacia abajo
    O += torre(xc, 0, la, zs, f, .032, .020, "pintura_vieja", "acero_estructura", "acero_estructura", cart="acero_estructura", doble=False)
    # pie: placa, cartelas, bulones y mortero
    O += [bl((1.02, 1.02, .05), "hormigon", (xc, 0, -L + .020), .015), bl((.84, .84, .035), "acero_estructura", (xc, 0, -L + .062), .005), pern([Tr(xc + a * .36, b * .36, -L + .080) for a in (-1, 1) for b in (-1, 1)] + [Tr(xc + a * .36, 0, -L + .080) for a in (-1, 1)] + [Tr(xc, a * .36, -L + .080) for a in (-1, 1)], .026, mt="oxidado")]
    O.append(repetir(placa("c", [(0, 0), (.12, 0), (.12, .03), (.03, .24), (0, .24)], .014, "oxidado", "XZ", 0), [Tr(xc + a * (e + .030), b * e, -L + .078) @ Rot(0 if a > 0 else 180) for a in (-1, 1) for b in (-1, 1)] + [Tr(xc + a * e, b * (e + .030), -L + .078) @ Rot(90 * b) for a in (-1, 1) for b in (-1, 1)]))
    # cabezal: dos vigas cajon en voladizo, riostras y plataforma
    for s in (-1, 1): O += [bl((1.10, .085, .15), "pintura_amarilla", (.61, s * .235, 0), .008), viga("r", (.60, s * .235, -.60), (.20, s * .235, -.075), .055, .055, "pintura_vieja", .004), poner(placa("c", [(-.12, -.075), (.12, -.075), (.055, -.21), (-.055, -.21)], .012, "acero_estructura", "XZ", 0), Tr(.24, s * .285, 0)), poner(placa("c", [(-.13, .10), (.13, .10), (.13, -.16), (-.13, -.16)], .012, "acero_estructura", "XZ", .002), Tr(.62, s * .285, -.0)), pern([marco((.62 + a * .095, s * .291, b), (0, s, 0)) for a in (-1, 1) for b in (-.12, -.03, .06)], .014, mt="oxidado")]
    O += [bl((.07, .40, .10), "pintura_amarilla", (x, 0, 0), .006) for x in (.22, 1.12)] + [bl((.60, .60, .010), "chapa_diamante", (.86, 0, .082), 0)]
    # mordaza: horquilla, zapatas de goma basculantes y cilindro que las abre
    for s in (-1, 1):
        O += [bl((.24, .070, .110), "acero_estructura", (.145, s * .165, 0), .010), bl((.034, .16, .26), "acero", (.034, s * .165, 0), .008), bl((.030, .15, .245), "goma", (.004, s * .165, 0), .010), cil_eje(.026, .15, "acero", marco((.105, s * .165, 0), Z), 14), pern([marco((.105, s * .165, .075), Z)], .026, mt="oxidado")]
        O += telescopio((.60, s * .10, .02), (.20, s * .13, .01), .038, .021, "pintura_roja", "inox_pulido", .60, 16) + [cil_eje(.03, .07, "acero", marco((.60, s * .10, .02), Z), 12)]
    # umbilical: pluma con placa de conexion rapida, mangueras con escarcha y cables colgando
    O += [viga("b", (xc - e, 0, .16), (xc - e, 0, .62), .07, .07, "pintura_vieja", .005), viga("b", (xc - e + .035, 0, .58), (.16, 0, .46), .06, .07, "pintura_vieja", .005), viga("b", (xc - e, 0, .30), (.32, 0, .485), .035, .035, "acero_estructura", .003), bl((.05, .30, .26), "aluminio", (.115, 0, .43), .008), pern([cara(.141, a, .43 + b) for a in (-.12, .12) for b in (-.10, .10)], .011)]
    O += [poner(torno("q", [(.062, 0), (.066, .01), (.066, .05), (.052, .058), (.052, .105), (.040, .11), (0, .11)], ["inox_usado", "inox_usado", "laton", "inox_usado", "goma", "goma"], 22, suave=30), marco((.095, .07, .45), (-1, 0, 0)))] + [c for y, z, m in ((-.075, .49, "aluminio_oro"), (-.075, .42, "aluminio_oro"), (-.01, .37, "plastico_rojo")) for c in conector(.026, m, marco((.09, y, z), (-1, 0, 0)))]
    O += manguera_corr([(.14, .07, .45), (.26, .07, .44), (.36, .10, .16), (.46, .13, .10), (.62, .14, .20), (.66, .15, -.30)], .042, "inox_usado", 34, .14) + mazo([(.14, -.06, .45), (.25, -.06, .43), (.38, -.10, .22), (.50, -.12, .14), (.62, -.14, .18), (.66, -.15, -.30)], .020, "hollin", 9, .12)
    ff = lambda z: 0 if z < -L / 2 else 1
    for y, r, m, q0 in ((.15, .042, "pintura_blanca", .34), (-.15, .020, "hollin", .085), (-.21, .013, "galvanizado", .065)): O.append(zfun(barra("c", (.66, y, -L + q0), (.66, y, -.28), r, m, 14), lambda x, yy, z: f(-L + .34) if z < -L / 2 else 1.0))
    O += [bl((.075, .070, .10), "galvanizado", (.66, -.225, -.25), .006), pern([marco((.66 + a, -.261, -.25 + b), (0, -1, 0)) for a in (-.026, .026) for b in (-.038, .038)], .005)] + clones(conector(.013, "aluminio_oro"), [marco((.66, -.225, -.20), Z)])
    for z in zs[1:-1]: O.append(zc(bl((.03, .46, .05), "galvanizado", (.62, -.02, z), .003), f(z))); O.append(zc(torno_en([(.042, -.02), (.050, -.02), (.050, .02), (.042, .02)], "oxidado", Tr(.66, .15, z), 14), f(z)))
    O += [torno_en([(.042, -.06), (.070, -.055), (.070, -.035), (.044, -.03)], "inox_usado", Tr(.66, .15, -.27), 16), torno_en([(.0425, -L + .33), (.075, -L + .335), (.075, -L + .36), (.0425, -L + .365)], "inox_usado", Tr(.66, .15), 16)]; O += cano([(.66, .15, -L + .36), (.66, .15, -L + .20), (.66, .56, -L + .20)], .042, "pintura_blanca", .08, 12); O += valvula(.055, "inox_usado", marco((.66, .36, -L + .20), Z) @ Rot(90), mv="plastico_rojo")
    # tablero, baliza, proyector y huellas
    O += zc(caja_elec(.30, .40, .16, "pintura_gris", 3, M=marco((xc, -e - .036, -L + 1.05), (0, -1, 0)), raro=1) + [bl((la + .064, .032, .036), "galvanizado", (xc, -e - .021, -L + 1.05 + q), .003) for q in (-.13, .13)], f(-L + 1.05))
    O += [torno_en([(.055, 0), (.055, .03), (.045, .035), (.045, .10), (.025, .125), (0, .13)], ["aluminio_negro", "aluminio_negro", "led_ambar", "led_ambar", "led_ambar"], Tr(xc + e, e, zs[-1] + .032), 18)]; O += reflector(marco((xc - .04, -e - .06, .30), (-.80, -.25, -.45)), .20) + [barra("m", (xc + .073, -.285, .085), (xc + .073, -.305, .364), .014, "acero_estructura", 8), bl((.08, .05, .010), "acero_estructura", (xc + .073, -.272, .091), .002)]
    O += [calm("rayas_ancho", marco((.42, s * .2782, 0), (0, s, 0)), .10) for s in (-1, 1)] + [calm("peligro", marco((.90, -.2782, .0), (0, -1, 0)), .065), calm("max_carga", marco((.90, .2782, .0), (0, 1, 0)), .075), calm("oxido_chorreado_0", marco((.62, -.2915, -.09), (0, -1, 0)), .22), zc(poner(calco_cil("oxido_chorreado_2", .0325, gr(-90), -.95, .30, ancho=.08), Tr(xc - e, -e)), f(-.95)), cal("aceite_1", (xc - .30, .30, -L + .0802), Z, .24), cal("oxido_0", (xc + .30, -.28, -L + .0802), Z, .26), zc(calm("alto_voltaje", marco((xc, -e - .2005, -L + 1.10), (0, -1, 0)), .13), f(-L + 1.05)), zc(calm("extintor", marco((xc + .0, -e - .2005, -L + .95), (0, -1, 0)), .04), f(-L + 1.05)), zc(poner(calco_cil("lox", .0435, gr(180), -1.6, .045), Tr(.66, .15)), f(-1.6)), calm("rasponazo_0", cara(.0515, .165, .08) @ Rot(180, "Y"), .03)]
    return [armar("abrazadera", O, [("luz", (xc - .04, -e - .06, .30), qz((-.80, -.25, -.45))), ("vapor", (.10, .07, .45), qz((-1, 0, 0))), ("pie", (xc, 0, -L))], f, L, 1.0, .4, ze=dict(luz=1, vapor=1, pie=0), ao=.5)]

@P.pieza("mastil_umbilical")
def mastil_umbilical():
    D, L = medidas("mastil_umbilical"); f = rampa(-L + 3.4, -3.2); xc, la = 3.35, 2.0; e = la / 2; O = []; r = random.Random(6); nb = 10; paso = (L - .55) / nb; zs = [-L + .55 + paso * i for i in range(nb + 1)]; zs[-1] = 0.0; sup = [0.0, 2.4, 4.8]
    O += torre(xc, 0, la, zs, f, .085, .045, "acero_rojo", "acero_estructura", "acero_estructura", cart="acero_estructura", doble=False); O += torre(xc, 0, la, sup, lambda z: 1.0, .075, .040, "acero_rojo", "acero_estructura", "acero_estructura", cart="acero_estructura")
    # plataformas con baranda en cuatro niveles
    def plataforma(z, w=1.62, hueco=True):
        q = []; W = w; g = [(-W, -W), (W, -W), (W, W), (-W, W)]; h_ = [(-.62, -.62), (.62, -.62), (.62, .62), (-.62, .62)]; q.append(poner(placa("p", g, .012, "rejilla", "XY", 0, [h_]), Tr(xc, 0, z + .066)))
        for a in range(4):
            q.append(bl((2 * W, .06, .14), "acero_estructura", M=Tr(xc, 0, z) @ Rot(90 * a) @ Tr(0, W - .03, 0)))
            if a == 1: L_ = [(-W + .03, -W * .42), (W * .42, W - .03)]   # paso hacia el brazo (cara -X)
            else: L_ = [(-W + .03, W - .03)]
            for x0, x1 in L_:
                for h2 in (.55, 1.08): q.append(barra("b", (x0, W - .03, h2 + .07), (x1, W - .03, h2 + .07), .021, "pintura_amarilla", 6))
                m = max(1, round((x1 - x0) / .9)); q += [barra("b", (x0 + (x1 - x0) * i / m, W - .03, .07), (x0 + (x1 - x0) * i / m, W - .03, 1.15), .021, "pintura_amarilla", 6) for i in range(m + 1)]; q.append(bl((x1 - x0, .008, .10), "pintura_amarilla", ((x0 + x1) / 2, W - .02, .12))); [poner(o, Tr(xc, 0, z) @ Rot(90 * a)) for o in q[-(2 + m + 1 + 1):]]
        return zc(unir(q), f(z))
    niv = [zs[2], zs[4], zs[6], zs[8], 0.0, 4.8]; O += [plataforma(z) for z in niv]
    # escalera marinera con jaula en la cara de atras (+X)
    xe = xc + e + .30; O += [_extremos(barra("e", (xe, s * .23, -L + .49), (xe, s * .23, 5.9), .028, "pintura_amarilla", 6), (xe, 0, -L + .49), (xe, 0, 5.9), f) for s in (-1, 1)]; rz = [-L + .8 + .32 * i for i in range(int((L + 4.6) / .32))]; O.append(repetir(barra("p", (xe, -.23, 0), (xe, .23, 0), .014, "pintura_amarilla", 5), [Tr(0, 0, z) for z in rz], 60, zs=[f(z) for z in rz]))
    jz = [-L + 3.2 + 1.3 * i for i in range(int((L + 1.6) / 1.3))]; O.append(repetir(tubo("j", [(xe, -.23, 0), (xe + .22, -.36, 0), (xe + .60, -.30, 0), (xe + .72, 0, 0), (xe + .60, .30, 0), (xe + .22, .36, 0), (xe, .23, 0)], .013, "pintura_amarilla", 4, curva=.12, seg=2), [Tr(0, 0, z) for z in jz], 60, zs=[f(z) for z in jz])); O += [_extremos(barra("j", (xe + a, b, jz[0]), (xe + a, b, jz[-1]), .010, "pintura_amarilla", 4), (0, 0, jz[0]), (0, 0, jz[-1]), f) for a, b in ((.70, 0), (.58, -.29), (.58, .29))]
    # lineas criogenicas y bandeja de cables en la cara +Y
    yl = e + .34; lin_ = ((xc - .72, .19, "espuma_blanca" if "espuma_blanca" in B._defs()["materiales"] else "pintura_blanca"), (xc - .24, .13, "inox_usado"), (xc + .12, .065, "pintura_azul"), (xc + .34, .055, "pintura_verde"))
    for x, r_, m in lin_: O.append(_extremos(barra("c", (x, yl, -L + 1.1), (x, yl, -.75), r_, m, 20), (0, 0, -L + 1.1), (0, 0, -.75), f))
    O += [_extremos(bl((.46, .10, L - 1.6), "galvanizado", (xc + .74, yl - .05, -L / 2 + .2), .01), (0, 0, -L + 1), (0, 0, -.6), f)] + [_extremos(barra("k", (xc + .56 + .072 * i, yl + .02, -L + 1.0), (xc + .56 + .072 * i, yl + .02, -.6), .030, ("hollin", "hollin", "plastico_gris", "hollin", "plastico_naranja", "hollin")[i], 7), (0, 0, -L + 1), (0, 0, -.6), f) for i in range(6)]
    for z in zs[1:-1]:
        q = [bl((2.05, .05, .09), "acero_estructura", (xc, yl - .22, z), .004), viga("s", (xc - .95, e, z), (xc - .95, yl - .2, z), .06, .06, "acero_estructura"), viga("s", (xc + .98, e, z), (xc + .98, yl - .2, z), .06, .06, "acero_estructura")]; q += [torno_en([(r_, -.035), (r_ + .025, -.035), (r_ + .025, .035), (r_, .035)], "galvanizado", Tr(x, yl, z), 16) for x, r_, _ in lin_] + [bl((r_ * 1.2, .22 - r_ * .2, .05), "galvanizado", (x, yl - .12, z)) for x, r_, _ in lin_] + [torno_en([(lin_[0][1], .20), (lin_[0][1] + .035, .21), (lin_[0][1] + .035, .27), (lin_[0][1], .28)], "inox_usado", Tr(xc - .72, yl, z + .4), 20)]; O.append(zc(unir(q), f(z)))
    # codos arriba y abajo
    O += [zc(o, 1) for x, r_, m in lin_ for o in ([tubo("c", [(x, yl, -.80), (x, yl, -.34), (x + (.12 if r_ > .18 else 0), .72, -.30)], r_, m, 16, curva=r_ * 2.2, seg=6)])] + [zc(o, 0) for x, r_, m in lin_ for o in (tubo("c", [(x, yl, -L + 1.15), (x, yl, -L + .42 + r_), (x, yl + 1.0, -L + .42 + r_)], r_, m, 16, curva=r_ * 2.2, seg=6), torno_en([(r_, -.03), (r_ * 1.5, -.03), (r_ * 1.5, .03), (r_, .03)], "acero_estructura", marco((x, yl + .97, -L + .42 + r_), (0, 1, 0)), 16))]
    # cajon de valvulas bajo la plataforma de arriba: ahi los canos de la torre se vuelven mangueras del brazo
    kv = xc - .19; q = [bl((1.30, 1.30, .50), "pintura_gris", (kv, .11, -.30), .02)] + [bl((.56, .022, .40), "pintura_gris_osc", (kv + s * .31, -.545, -.30), .006) for s in (-1, 1)] + [bl((.10, .03, .03), "acero", (kv + s * .10, -.565, -.30), .006) for s in (-1, 1)]
    q += [torno_en([(r_, 0), (r_ + .05, 0), (r_ + .05, .035), (r_, .035)], "acero_estructura", marco((x + (.12 if r_ > .18 else 0), .755, -.30), (0, 1, 0)), 18) for x, r_, _ in lin_] + [torno_en([(q_, 0), (q_ + .05, 0), (q_ + .05, .035), (q_, .035)], "acero_estructura", marco((kv - .645, y, z), (-1, 0, 0)), 18) for y, z, q_ in ((-.385, -.34, .115), (.295, -.31, .085), (0, -.115, .045))]
    q += [viga("s", (kv + s * .48, -e, -.59), (kv + s * .48, e, -.59), .08, .08, "acero_estructura") for s in (-1, 1)] + plano(valvula(.055, "inox_usado", marco((kv - .15, .11, -.03), Z), mv="plastico_rojo") + valvula(.045, "inox_usado", marco((kv + .30, .20, -.03), Z), mv="plastico_azul")) + [calm("alta_presion", marco((kv - .31, -.5565, -.24), (0, -1, 0)), .11), calm("oxido_chorreado_1", marco((kv + .40, -.5565, -.36), (0, -1, 0)), .22)]
    O += [zc(o, 1) for o in q]
    # brazo umbilical: caja reticulada con pasarela, bisagras, placa de conexion y mangueras colgantes
    x0, x1 = xc - e, .55; w = .42; na = 4
    for y in (-w, w):
        for z in (-.02, .86): O.append(viga("l", (x0, y, z), (x1, y, z), .075, .075, "pintura_vieja", .006))
        for i in range(na): a, b = x0 + (x1 - x0) * i / na, x0 + (x1 - x0) * (i + 1) / na; O += [barra("d", (a, y, -.02 if i % 2 else .86), (b, y, .86 if i % 2 else -.02), .024, "acero_estructura", 6), barra("m", (b, y, -.02), (b, y, .86), .024, "acero_estructura", 6)]
    O += [bl((x0 - x1, 2 * w, .010), "rejilla", ((x0 + x1) / 2, 0, .025))] + [viga("t", (x0 + (x1 - x0) * i / na, -w, z), (x0 + (x1 - x0) * i / na, w, z), .05, .05, "acero_estructura") for i in range(na + 1) for z in (-.02, .86)] + [cil_eje(.07, .16, "acero", marco((x0 - .02, s * w, z), Z), 16) for s in (-1, 1) for z in (-.02, .86)]
    O += [barra("t", (xc - e, s * .75, 4.79), (x1 + .25, s * w, .90), .022, "acero_estructura", 6) for s in (-1, 1)] + [cil_eje(.045, .30, "laton", marco(Vector((xc - e, s * .75, 4.79)).lerp(Vector((x1 + .25, s * w, .90)), .30), Vector((x1 + .25 - xc + e, 0, -3.8))), 8) for s in (-1, 1)]
    O += [bl((.09, 1.02, 1.02), "acero_estructura", (.47, 0, .40), .015), bl((.06, .92, .92), "aluminio", (.395, 0, .40), .010), pern([cara(.360, a, .40 + b) @ Rot(180, "Y") for a, b in pts_rect(.82, .82, 3, 3)], .020), bl((.07, .74, .11), "goma", (.0, 0, -.14), .02), bl((.34, .50, .08), "acero_estructura", (.20, 0, -.14), .01), telescopio((.42, .0, -.14 + .22), (.16, 0, -.115), .045, .025, "pintura_roja", "inox_pulido", .6, 14)]
    qd = ((-.24, .60, .13, "inox_usado"), (.22, .60, .10, "inox_usado"), (-.26, .20, .055, "aluminio_oro"), (0, .22, .055, "plastico_rojo"), (.26, .20, .055, "aluminio_oro"))
    for y, z, q, m in qd[:2]: O.append(poner(torno("q", [(q * 1.25, 0), (q * 1.25, .05), (q, .06), (q, .22), (q * 1.12, .23), (q * 1.12, .30), (q * .86, .32), (q * .86, .37), (0, .37)], [m, m, m, "laton", "laton", m, "goma", "goma"], 26, suave=30), marco((.365, y, z), (-1, 0, 0))))
    for y, z, q, m in qd[2:]: O += conector(q, m, marco((.365, y, z), (-1, 0, 0)), 14)
    O += manguera_corr([(.47, -.24, .60), (.95, -.24, .56), (1.25, -.26, -.62), (1.75, -.30, -.95), (2.20, -.35, -.45), (2.62, -.40, -.30)], .115, "inox_usado", 46, .50, 14) + manguera_corr([(.47, .22, .60), (.90, .22, .56), (1.20, .22, -.45), (1.75, .24, -.78), (2.20, .28, -.35), (2.62, .30, -.30)], .085, "inox_usado", 50, .50, 12) + mazo([(.47, 0, .22), (.85, 0, .20), (1.20, 0, -.28), (1.75, 0, -.50), (2.25, 0, -.20), (2.62, 0, -.10)], .045, "hollin", 12, .4)
    # remate: pararrayos, balizas, proyectores y pluma de servicio
    O += [barra("p", (xc + e, -e, 4.73), (xc + e, -e, 9.6), .055, "fibra_vidrio", 12), barra("p", (xc + e, -e, 9.6), (xc + e, -e, 11.4), .016, "cobre", 8), torno_en([(.055, 9.5), (.09, 9.52), (.09, 9.62), (.02, 9.68)], "aluminio", Tr(xc + e, -e), 14), viga("g", (xc - .80, -.2, 4.8), (xc - .80, -.2, 6.6), .14, .14, "pintura_amarilla", .01), bl((.30, .30, .020), "acero_estructura", (xc - .80, -.2, 4.886), .004), viga("g", (xc - .75, -.2, 6.5), (.75, -.2, 6.9), .11, .15, "pintura_amarilla", .01), viga("g", (xc - .80, -.2, 5.6), (1.70, -.2, 6.66), .07, .07, "pintura_amarilla", .006), barra("g", (.85, -.2, 6.8), (.85, -.2, 5.7), .010, "acero", 5), bl((.10, .12, .20), "pintura_roja", (.85, -.2, 5.6), .02), poner(toro("g", .055, .014, "acero", 0, 14, 6), Tr(.85, -.2, 5.43) @ Rot(90, "X")), cil_eje(.11, .34, "acero", marco((xc - .80, -.02, 5.5), (0, 1, 0)), 16)]
    luces = []
    for i, (x, y, z, d) in enumerate(((xc - 1.66, -1.3, 6.05, (-.75, .25, -.6)), (xc - 1.66, 1.3, 6.05, (-.75, -.25, -.6)), (xc - 1.66, -1.3, zs[6] + 1.32, (-.85, .3, -.25)), (xc - 1.66, 1.3, zs[6] + 1.32, (-.85, -.3, -.25)))): Mr = marco((x, y, z), d); p = Mr @ Vector((0, 0, -.42 * .665)); q = reflector(Mr, .42) + [barra("m", (p.x, p.y, z - 1.25), tuple(p), .03, "acero_estructura", 8), bl((.16, .16, .014), "acero_estructura", (p.x, p.y, z - 1.243), .003)]; zc(q, f(z)); O += q; luces.append((f"luz{i}", (x, y, z), qz(d)))
    for x, y, z in ((xc - e, -e, 5.0), (xc + e, e, 5.0)): O += [torno_en([(.09, 0), (.09, .05), (.075, .06), (.075, .20), (.04, .25), (0, .26)], ["aluminio_negro", "aluminio_negro", "led_rojo", "led_rojo", "led_rojo"], Tr(x, y, z - .1), 16)]
    # pie: zapata, anclajes, tablero, bomba y carteles
    O += [bl((3.3, 3.3, .50), "hormigon", (xc, 0, -L + .25), .05), pern([Tr(xc + a * e + c * .17, b * e + d * .17, -L + .56) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1) for d in (-1, 1)], .040, mt="oxidado")] + [bl((.50, .50, .05), "acero_estructura", (xc + a * e, b * e, -L + .525), .006) for a in (-1, 1) for b in (-1, 1)]
    O += [bl((.85, .45, 1.55), "pintura_gris", (xc, -e - .20, -L + 1.30), .02), bl((.36, .012, 1.36), "pintura_gris", (xc - .20, -e - .432, -L + 1.30), .004), bl((.36, .012, 1.36), "pintura_crema", (xc + .20, -e - .432, -L + 1.30), .004)] + asa(.14, .04, .009, "acero", marco((xc - .06, -e - .438, -L + 1.30), (0, -1, 0)) @ Rot(90)) + [torno_en([(.035, 0), (.035, .02), (.025, .03), (0, .032)], m, marco((xc + .12 + .08 * i, -e - .438, -L + 1.75), (0, -1, 0)), 12) for i, m in enumerate(("led_verde", "led_rojo", "led_ambar"))]
    O += [bl((.70, .55, .16), "acero_estructura", (xc + .1, 0, -L + .58), .01), poner(torno("b", [(0, -.42), (.18, -.40), (.20, -.34), (.20, .10), (.24, .12), (.24, .30), (.16, .36), (0, .37)], ["pintura_azul"] * 3 + ["acero_estructura"] * 4, 24, suave=30), marco((xc + .05, 0, -L + .90), X)), repetir(bl((.40, .014, .035), "pintura_azul", b=.002), [marco((xc - .14, 0, -L + .90), X) @ Rot(a) @ Tr(0, 0, 0) @ Rot(90, "X") @ Rot(90, "Y") @ Tr(0, .205, 0) for a in range(0, 360, 30)])]
    fy = lambda x, z, y=-e: marco((x, y, z), (0, -1, 0)); O += [zc(o, 0) for o in (calm("alto_voltaje", fy(xc - .20, -L + 1.72, -e - .4385), .20), calm("prohibido_fumar", fy(xc + .20, -L + 1.40, -e - .4385), .095), calm("casco_obligatorio", fy(xc + .20, -L + 1.15, -e - .4385), .10), calm("oxido_chorreado_1", fy(xc - .20, -L + .95, -e - .4385), .50), cal("aceite_0", (xc - .9, -1.2, -L + .501), Z, .8), cal("aceite_2", (xc + 1.0, .9, -L + .501), Z, .7), calm("rayas_ancho", fy(xc - 1.0, -L + .30, -1.6502), .22), calm("rayas_ancho", fy(xc + 1.0, -L + .30, -1.6502), .22), calm("rayas_ancho", marco((xc - 1.6502, 0, -L + .30), (-1, 0, 0)), .22))]
    ct = [poner(bl((.024, 1.30, .62), "pintura_blanca", b=.004), Tr(xc - 1.6315, 0, z - .24)) for z in (niv[1], niv[3])]; O += [zc(o, f(z)) for o, z in zip(ct, (niv[1], niv[3]))]; O += [zc(calm(n_, marco((xc - 1.6445, 0, z - .24), (-1, 0, 0)), h), f(z)) for n_, z, h in (("plataforma_1", niv[1], .26), ("zona_carga", niv[3], .24))]
    O += [zc(calc("lh2" if i else "lox", q, 90, z, .30, 0), f(z)) for i, (x, q, z) in enumerate(((0, .193, zs[3] + 1.4), (0, .133, zs[5] + 1.4)))]; [poner(o, Tr(x, yl, 0)) for o, x in zip(O[-2:], (xc - .72, xc - .24))]
    O += [calm("peligro", marco((.3645, 0, .80), (-1, 0, 0)), .10), calm("rayas", marco((.3645, 0, -.005), (-1, 0, 0)), .055), zc(poner(calco_cil("oxido_chorreado_0", .086, gr(-90), zs[7] - .5, .9, ancho=.24), Tr(xc - e, -e)), f(zs[7] - .5)), zc(poner(calco_cil("oxido_chorreado_2", .086, gr(-90), zs[4] - .5, .8, ancho=.22), Tr(xc + e, -e)), f(zs[4] - .5)), zc(poner(calco_cil("oxido_chorreado_1", .086, gr(180), zs[5] - .6, .9, ancho=.24), Tr(xc - e, e)), f(zs[5] - .6))]
    return [armar("mastil_umbilical", O, luces + [("vapor", (.05, -.24, .60), qz((-1, 0, 0))), ("pie", (xc, 0, -L))], f, L, 1.0, .5, ze=dict(vapor=1, pie=0), ao=1.6)]

if __name__ == "__main__": P.main()

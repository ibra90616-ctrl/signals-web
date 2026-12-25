"""Bases de la Luna y de Marte -> datos/modelos/bases.imp: pista con balizas, modulo tapado con bolsas de regolito, paneles, antenas, huellas, cables y vehiculos.

Lo que lleva suelo encima viene en dos versiones (_luna y _marte); el resto sirve para las dos. Los modulos parados son los de cargas.imp y tripulacion.imp.
Uso: bases.py | bases.py tris [id...] | bases.py ao id...
"""
import sys, os
os.environ.setdefault("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/bases")
from centro import *
import centro as C
B, _u = C.B, C._u
UP = np.array((0, 0, 1.)); NF, NA, NI, ND = (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0); V3 = lambda *a: np.array(a, float); C.ALZA = .015
SUELO = {"luna": ("regolito", "regolito_sinter", "regolito_sinter", "tela_gris", "polvo_gris"), "marte": ("marte_suelo", "marte_huella", "marte_hormigon", "gabardina", "polvo_rojo")}
def letras(M, *a, **k): C.letras(M, *a, **k) if M.q < 2 else None

# ================================================================= pista y suelo
def pista(M, w):
    """Pista de 30 m hecha con placas de suelo cocido, marcas gastadas, quemaduras y ocho balizas con su panelcito. Tapa en z = 0,06."""
    s, h, pl, _, pv = SUELO[w]; R = M.rnd; z = .06; M._poli([(15.2 * math.cos(a), 15.2 * math.sin(a)) for a in np.arange(48) * TAU / 48], .035, 1, h); M.torno([(16.6, -.12), (15.9, .05), (15.2, .06), (15.0, .03)], s, 48, bd=0)
    anillos = [(0, 1.5, 1)] + [(1.5 + 1.93 * i, 1.5 + 1.93 * (i + 1), max(6, round(TAU * (2.4 + 1.93 * i) / 2.3))) for i in range(7)]
    if M.q == 2: M._poli([(15 * math.cos(a), 15 * math.sin(a)) for a in np.arange(28) * TAU / 28], z, 1, pl)
    else:
        M._poli([(1.47 * math.cos(a), 1.47 * math.sin(a)) for a in np.arange(12) * TAU / 12], z, 1, pl)
        for r0, r1, n in anillos[1:]:
            f = R.random(); g0, g1 = .03 / r0, .03 / r1
            for i in range(n):
                a0, a1 = TAU * (i + f) / n, TAU * (i + 1 + f) / n; dz = [z + R.uniform(-.012, .008) for _ in range(4)]; q = [(r * math.cos(a), r * math.sin(a)) for r, a in ((r0 + .025, a0 + g0), (r1 - .025, a0 + g1), (r1 - .025, a1 - g1), (r0 + .025, a1 - g0))]; b = R.uniform(0, 5)
                M.cuad(*[(x, y, zz) for (x, y), zz in zip(q, dz)], pl if R.random() > .06 else h, uv=[(x + b, y + 2 * b) for x, y in q], n=UP, bd=.35)
    circulo(M, (0, 0), 10.2, .35, "linea_blanca", z + .018, 48, roto=.22); circulo(M, (0, 0), 3.0, .25, "linea_amarilla", z + .018, 28, roto=.25); [linea(M, (r0 * math.cos(a), r0 * math.sin(a)), (r1 * math.cos(a), r1 * math.sin(a)), .3, "linea_blanca", z + .018, .3) for a in np.arange(4) * TAU / 4 + TAU / 8 for r0, r1 in ((3.4, 5.6), (8.0, 9.9))]
    M.numero(1, (0, -12.2, z), UP, 2.0, sep=.022); [M.calco(n, (x, y, z), UP, t, g, sep=e) for n, x, y, t, g, e in (("quemadura_0", .3, -.2, 8.5, 20, .026), ("quemadura_1", -3.2, 2.6, 4.2, 100, .03), ("hollin_0", 3.4, 3.0, 5.2, 60, .034), (pv, -5, -6, 6, 0, .026), (pv, 7, -4, 5, 80, .026), (pv, 1, 9, 6, 30, .026))]
    for i in range(8):   # balizas: patas, luz ambar y un panel del tamano de una bandeja
        with M.en((15.9 * math.cos(TAU * (i + .5) / 8), 15.9 * math.sin(TAU * (i + .5) / 8), .0), rz=360 * (i + .5) / 8 + 90):
            [M.barra((.24 * math.cos(t), .24 * math.sin(t), 0), (.03 * math.cos(t), .03 * math.sin(t), .5), .012, "aluminio", 5) for t in (.5, 2.6, 4.7)]; M.cil((0, 0, .45), (0, 0, .62), .055, "plastico_viejo_naranja", 12, bd=.6); M.cil((0, 0, .62), (0, 0, .72), .05, "led_ambar", 12); M.cil((0, 0, .72), (0, 0, .75), .056, "aluminio", 12); M.cuad((-.16, -.08, .4), (.16, -.08, .4), (.16, -.24, .25), (-.16, -.24, .25), "panel_solar", n=(0, -1, 1), doble=True)
    [M.col((-x, -y, -.5), (x, y, z)) for x, y in ((15, 6.2), (6.2, 15), (10.6, 10.6))]   # tres cajas cruzadas: el octogono donde apoyan las patas
def berma(M, w, L=26.0, H=2.0):
    """Terraplen de 26 m que frena el polvo de los motores; el lado empinado mira a -Y."""
    s = SUELO[w][0]; k = (16, 8, 4)[M.q]; pf = [(-4.6, -.25), (-3.6, .15), (-1.3, H * .8), (-.3, H), (.7, H * .92), (3.2, H * .35), (6.2, .06), (7.4, -.25)]; f = lambda i, j: .16 * math.sin(i * 1.9 + j * 2.3) + .1 * math.sin(i * .7 + j)
    M.loft([[(L * (i / k - .5), y + f(i, j) * 1.4, (z + f(i + 3, j) * (.9 if 1 < j < 6 else .1)) * min(1, 1.5 * math.sin(math.pi * (i + .02) / (k + .04)) ** .6) - (.25 if i in (0, k) else 0)) for j, (y, z) in enumerate(pf)][::-1] for i in range(k + 1)], s, cerrado=False, liso=70, bd=0)
    for i in range(14): M.esfera((M.rnd.uniform(-L * .46, L * .46), M.rnd.choice((-4.3, -3.4, 6.0, 4.6)) + M.rnd.uniform(-.6, .6), .05), M.rnd.uniform(.12, .34), "roca_luna" if w == "luna" else "roca_marte", 8, esc=(1.2, .9, .7))
    M.col((-L * .45, -2.4, 0), (L * .45, 2.2, 1.35)); M.col((-L * .42, -1.0, 0), (L * .42, .9, H))
def huellas(M, w, curva=False, L=12.0, R=12.0):
    """Dos huellas de rodado (trocha 1,9 m): 12 m a lo largo de X o un cuarto de vuelta de radio 12 (centro en el origen, de +X a +Y)."""
    m = SUELO[w][1]; n = (60, 14, 5)[M.q]; b = .21
    for s in (-1, 1):
        F = (lambda t, d: ((R + s * .95 + d) * math.cos(t * math.pi / 2), (R + s * .95 + d) * math.sin(t * math.pi / 2))) if curva else (lambda t, d: (L * (t - .5), s * .95 + d + .02 * math.sin(t * 9 + s)))
        S = [[(*F(i / n, d), z + (.007 if M.q == 0 and i % 2 and abs(d) < b else 0)) for d, z in ((-b - .1, .004), (-b - .03, .035), (-b, .012), (0, .012), (b, .012), (b + .03, .035), (b + .1, .004))] for i in range(n + 1)]; M.loft(S if curva else [q[::-1] for q in S], m, cerrado=False, liso=25, bd=0)
def pisadas(M, w, L=6.0):
    """Sendero de pisadas de 6 m a lo largo de X."""
    m = SUELO[w][1]; R = M.rnd; y = 0
    for i in range(18):
        x = -L / 2 + (i + .5) * L / 18; s = -1 if i % 2 else 1; y += R.uniform(-.05, .05)
        with M.en((x, y + s * .13, 0), rz=R.uniform(-14, 14)):
            q = [(-.16, -.045), (-.1, -.06), (.05, -.07), (.14, -.06), (.17, 0), (.14, .06), (.05, .07), (-.1, .06), (-.16, .045), (-.175, 0)]; M._poli(q, .012, 1, m); o = [(a * 1.22, c * 1.35) for a, c in q]; [M.cuad((*q[k], .012), (*q[(k + 1) % 10], .012), (*o[(k + 1) % 10], .003), (*o[k], .003), m, n=UP) for k in range(10)] if M.q == 0 else None; [M.caja((a - .012, -.05, .012), (a + .012, .05, .018), m, sin="z", bd=0) for a in (-.12, -.07, -.02, .03, .08, .13)] if M.q == 0 else None

# ================================================================= modulos
def modulo_tapado(M, w):
    """Vivienda acostada (eje X, 9 m) bajo un arco de bolsas de suelo contra la radiacion: esclusa en -X, boca de pasillo en +X (z = 1,3), dos ventanas a -Y."""
    s, h, pl, ts, pv = SUELO[w]; R = M.rnd; zc, r, L = 1.75, 2.1, 4.5; A = 2.62; pb, na, az = "pintura_blanca", "pintura_naranja", "pintura_azul"
    with M.gasto(.6):
        for e in (-1, 1): M.torno([(0, L + .42), (.95, L + .4), (1.55, L + .27), (1.95, L + .02), (r, L - .35), (r, L - 1.4)][::-1], pb, 32, c=(0, 0, zc), eje=(e, 0, 0), arista=50); M.torno([(r + .03, L - .5), (r + .06, L - .45), (r + .06, L - .3), (r + .02, L - .24)], az, 32, c=(0, 0, zc), eje=(e, 0, 0))
    # arco de bolsas: hileras trabadas, cada bolsa con su panza
    ar = 2 * A; n = (15, 11, 0)[M.q]; hz = 0.35
    if M.q == 2: M.loft([[(x, -(A + .28) * math.cos(t), max(-.1, hz + (A + .28) * 1.02 * math.sin(t))) for x in (L - .6, -L + .6)] for t in np.linspace(-.12, math.pi + .12, 11)], ts, cerrado=False, liso=60, bd=0); [M.poli3([(e * (L - .6), -(A + .28) * math.cos(t), max(-.1, hz + (A + .28) * math.sin(t))) for t in np.linspace(-.12, math.pi + .12, 11)][::(1 if e < 0 else -1)], ts) for e in (-1, 1)]
    else:
        for j in range(n):
            t = -.1 + (math.pi + .2) * (j + .5) / n; d = (math.pi + .2) * (A + .2) / n; k = 11 + j % 2; ll = 2 * (L - .62) / 11
            for i in range(k):
                x0 = -(L - .62) + (i - .5 * (j % 2)) * ll; x1 = min(L - .62, x0 + ll); x0 = max(-(L - .62), x0)
                if x1 - x0 < .2: continue
                xm = (x0 + x1) / 2; vent = -1 < (j - 2.6) < 1.8 and min(abs(xm - 1.6), abs(xm + 1.6)) < .62 and t < 1.2
                if vent: continue
                e, u = (x1 - x0) / 2 - .012, d / 2 * .98; F = np.eye(4); T_, N_ = np.array((0, math.sin(t), math.cos(t))), np.array((0, -math.cos(t), math.sin(t))); F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = (1, 0, 0), -T_ * -1, np.cross((1, 0, 0), T_), np.array((xm, 0, hz)) + N_ * A
                sg = 1 if F[:3, 2] @ N_ > 0 else -1; F[:3, 1] *= sg; F[:3, 2] = np.cross(F[:3, 0], F[:3, 1]); hh = .3 * R.uniform(.88, 1.12)
                with M.en(M=F, rz=R.uniform(-2.5, 2.5)):
                    ca = lambda k_, z: [(-e * k_ + .0, -u * k_, z), (0, -u * (k_ + .02), z - .01), (e * k_, -u * k_, z), (e * k_, u * k_, z), (0, u * (k_ + .02), z - .01), (-e * k_, u * k_, z)]
                    M.loft([ca(.93, 0), ca(1.0, hh * .5), ca(.9, hh * .86), ca(.62, hh)], ts if R.random() > .07 else ("tela_naranja" if w == "luna" else "tela_gris"), liso=80, tapas=(False, True), bd=0)
        M.loft([[(x, -(A - .02) * math.cos(t), max(-.1, hz + (A - .02) * math.sin(t))) for x in (L - .66, -L + .66)] for t in np.linspace(-.12, math.pi + .12, 13)], "aluminio", cerrado=False, liso=60, bd=.3)
        for e in (-1, 1): F = [(e * (L - .64), -(A + .02) * math.cos(t), max(-.1, hz + (A + .02) * math.sin(t))) for t in np.linspace(-.12, math.pi + .12, 19)]; M.poli3(F[::(1 if e < 0 else -1)], "aluminio_negro" if e < 0 else "aluminio", bd=.3); M.tubo(F, .06, "aluminio", 6, bd=.6)
        [M.cuad((x - .7, -A + .05, 1.0), (x + .7, -A + .05, 1.0), (x + .7, -A * .82, 2.35), (x - .7, -A * .82, 2.35), pb, n=(0, -1, .2)) for x in (-1.6, 1.6)]
    for x in (-1.6, 1.6): M.torno([(.0, .0), (.36, 0), (.36, .3), (.52, .32), (.52, .42), (.34, .44), (.3, .1), (0, .1)][::1], [pb, pb, "aluminio", "aluminio", "aluminio", "hollin", "vidrio_dorado"], 22, c=(x, -A + .12, 1.62), eje=(0, -1, .22), arista=30, bd=.6)
    # esclusa en -X
    xe = -L - 1.75
    with M.gasto(.7): M.torno([(1.12, 0), (1.2, .06), (1.2, 1.5), (1.05, 1.6)][::1], pb, 24, c=(xe, 0, 1.45), eje=(1, 0, 0)); M.torno([(0, -.02), (1.12, -.02), (1.12, .0)][::-1], "aluminio", 24, c=(xe, 0, 1.45), eje=(1, 0, 0))
    M.caja((xe - .1, -.55, .5), (xe - .015, .55, 2.35), "pintura_gris", ch=.03, bd=.8); M.torno([(0, 0), (.17, 0), (.2, .02), (.2, .06), (0, .07)], "vidrio_dorado", 16, c=(xe - .1, 0, 1.95), eje=(-1, 0, 0)); M.toro((xe - .16, 0, 1.3), .16, .02, na, 18, 6, eje=(1, 0, 0)); M.barra((xe - .1, 0, 1.3), (xe - .17, 0, 1.3), .025, "acero", 8); [M.tubo([(xe - .02, y, .75), (xe - .2, y, .8), (xe - .2, y, 2.0), (xe - .02, y, 2.05)], .02, na, 6, codo=.05) for y in (-.72, .72)]
    [M.caja((xe - .5 - i * .32, -.6, .36 - i * .14), (xe - .1 - i * .32, .6, .39 - i * .14), "rejilla", bd=.6) for i in range(3)]; [M.viga((xe - .1, y, .4), (xe - 1.2, y, .02), .05, .07, "aluminio") for y in (-.6, .6)]; [M.barra((xe - .2 - .75 * t, y, .3 - .28 * t), (xe - .2 - .75 * t, y, 1.35 - .28 * t), .018, na, 6) for t in (0, 1) for y in (-.62, .62)]; [M.barra((xe - .2, y, 1.35), (xe - .95, y, 1.07), .018, na, 6) for y in (-.62, .62)]
    M.caja((xe - .06, .78, 2.3), (xe + .1, 1.02, 2.46), "pintura_gris", ch=.01); M.cuad((xe - .065, .8, 2.32), (xe - .065, 1.0, 2.32), (xe - .065, 1.0, 2.44), (xe - .065, .8, 2.44), "luz_calida", n=(-1, 0, 0)); M.luz((xe - .12, .9, 2.36), (-1, 0, -1), .5); M.torno([(1.205, .5), (1.205, .72)], na, 24, c=(xe, 0, 1.45), eje=(1, 0, 0)); M.torno([(1.206, .78), (1.206, .84)], az, 24, c=(xe, 0, 1.45), eje=(1, 0, 0)); M.calco("puerta_3", (xe - .101, -.33, 1.05), NI, .16); M.calco("acceso", (xe - .101, .3, .85), NI, .14)
    for x in (xe + .4, xe + 1.3): [M.viga((x, y, .55), (x, y * 1.4, 0), .08, .08, "aluminio", bd=.6) for y in (-.7, .7)]
    # boca del pasillo en +X, cano de aire y caja electrica
    M.torno([(.98, 0), (.98, .32), (.86, .34)], "aluminio", 24, c=(L + .3, 0, 1.3), eje=(1, 0, 0), bd=.6); M.torno([(0, .335), (.86, .335)][::-1], "hollin", 24, c=(L + .3, 0, 1.3), eje=(1, 0, 0)); M.caja((L - .5, -1.95, .1), (L - .05, -1.3, 1.5), "pintura_gris", ch=.02, bd=.6); M.calco("alto_voltaje", (L - .27, -1.951, 1.1), NF, .2); M.tubo([(L - .25, -1.7, 1.5), (L - .25, -1.7, 1.9), (L + .1, -1.2, 2.1), (L + .2, -.9, 2.1)], .05, "mli_plata", 7, codo=.15)
    M.barra((-3.4, 0, A + hz + .3), (-3.4, 0, A + hz + 2.6), .025, "aluminio", 6); yagi(M, (-3.4, 0, A + hz + 2.3), (1, -.6, .3), .9); M.cil((2.6, .3, A + hz + .2), (2.6, .3, A + hz + .75), .14, pb, 14); M.torno([(.24, 0), (.24, .06), (0, .14)], "aluminio", 14, c=(2.6, .3, A + hz + .75))
    [M.calco(n_, p, k, a_, g, sep=.012) for n_, p, k, a_, g in ((pv, (xe - .1, .1, .75), NI, .7, 0), ("oxido_chorreado_0", (L - .27, -1.951, .6), NF, .3, 0))]; M.loft([[(x, y, z) for x, z in ((-L + .3, -.06), (-L * .5, .32), (0, .22), (L * .5, .36), (L - .3, -.06))][::-1] for y, z_ in ((-A - .28, 0),)] + [[(-L, -A - 1.4, -.06), (-L * .5, -A - 1.5, -.05), (0, -A - 1.3, -.05), (L * .5, -A - 1.6, -.05), (L, -A - 1.4, -.06)][::-1]], s, cerrado=False, liso=70, bd=0) if M.q < 2 else None
    M.col((-L, -A - .3, 0), (L, A + .3, 1.8)); M.col((-L, -A * .75, 1.8), (L, A * .75, 2.9)); M.col((xe - .1, -1.2, 0), (-L, 1.2, 2.7))
def pasillo(M):
    """Pasillo presurizado de tela, 6 m a lo largo de X, eje a 1,3 m de alto y 0,95 de radio."""
    L, r = 3.0, .84; n = 20 if M.q == 0 else 1; pr = [(r + (.1 if i % 2 else 0) * (n > 1) + (.07 if n == 1 else 0), -L + .12 + (2 * L - .24) * i / (2 * n)) for i in range(2 * n + 1)]; M.torno(pr, "tela_gris", 24, c=(0, 0, 1.3), eje=(1, 0, 0), arista=50, bd=.4); [M.torno([(1.0, x - .12), (1.02, x - .08), (1.02, x + .08), (1.0, x + .12), (.8, x + .12)], "aluminio", 24, c=(0, 0, 1.3), eje=(1, 0, 0), bd=.6) for x in (-L + .1, L - .1)]
    for x in (-1.5, 1.5): [M.viga((x, y, .62), (x, y * 1.5, 0), .06, .06, "aluminio", bd=.6) for y in (-.55, .55)]; M.caja((x - .05, -.7, .56), (x + .05, .7, .64), "aluminio"); M.torno([(.98, x - .04), (.98, x + .04)], "pintura_naranja", 24, c=(0, 0, 1.3), eje=(1, 0, 0))
    M.tubo([(-L, -.5, .42), (0, -.62, .3), (L, -.5, .42)], .035, "mli_plata", 6); M.tubo([(-L, -.6, .5), (0, -.72, .36), (L, -.6, .5)], .02, "plastico_viejo_naranja", 5); M.col((-L, -.95, 0), (L, .95, 2.25))

# ================================================================= energia y comunicaciones
def paneles_fila(M, w):
    """Fila de 12 m de paneles solares sobre caballetes, mirando a -Y, con polvo y una placa rota."""
    pv = SUELO[w][4]; al = "aluminio"; a = 30 * RAD; c, s = math.cos(a), math.sin(a); f = lambda x, t, e=0: V3(x, -1.05 + 2.3 * c * t - e * s, .5 + 2.3 * s * t + e * c)
    for i in range(5):
        x0 = -5.9 + i * 2.38; x1 = x0 + 2.3; d = M.rnd.uniform(-.012, .012); q = [f(x0, 0, d), f(x1, 0, -d), f(x1, 1, d), f(x0, 1, -d)]; M.cuad(*q, "panel_solar" if i != 3 else "panel_solar_oro", uv=[(0, 0), (2.3, 0), (2.3, 2.3), (0, 2.3)], n=(0, -s, c), bd=.3); M.cuad(*[p - V3(0, -s, c) * .03 for p in q], "manta", n=(0, s, -c)); [M.viga(q[k], q[(k + 1) % 4], .045, .05, al, (0, -s, c), False, bd=.6) for k in range(4)]
        M.calco(pv, f((x0 + x1) / 2 + M.rnd.uniform(-.5, .5), .22), (0, -s, c), 1.1, M.rnd.uniform(-10, 10), sep=.012); M.calco("humedad_1", f(x0 + .8, .7), (0, -s, c), .7, sep=.014) if i % 2 else None
    for x in (-5.0, -1.7, 1.7, 5.0): M.viga(f(x, .02, -.08), f(x, .98, -.08), .05, .06, al, (0, -s, c), bd=.6); M.viga((x, -.95, 0), f(x, .06, -.1), .05, .05, al, bd=.6); M.viga((x, .95, 0), f(x, .94, -.1), .05, .05, al, bd=.6); M.barra((x, -.9, .25), (x, .92, .9), .016, al, 5); [M.caja((x - .16, y - .16, 0), (x + .16, y + .16, .02), al) for y in (-.95, .95)]
    M.tubo([f(-5.9, .5, -.1), (-6.0, .1, .5), (-6.05, .3, .03), (-6.6, .9, .02)], .018, "plastico_viejo_negro", 5, codo=.1); M.caja((-6.2, .1, .02), (-5.95, .5, .4), "pintura_gris", ch=.01); M.calco("alto_voltaje", (-6.075, .099, .25), NF, .12); M.col((-5.95, -1.1, 0), (6.0, 1.0, 1.6))
def torre_base(M):
    """Mastil de comunicaciones de 15 m con riendas, faros y tablero al pie."""
    C.mastil(M, (0, 0, 0), 15.0, .62, "aluminio", None, 2, 3); M.caja((-.6, -.6, 0), (.6, .6, .08), "aluminio", ch=.01, bd=.6)
    for i in range(3): t = TAU * i / 3 + .5; c, s = math.cos(t), math.sin(t); [M.tubo([(.2 * c, .2 * s, z), (6.5 * c, 6.5 * s, .05)], .008 if M.q == 0 else .015, "acero", 4, tapas=False, bd=0) for z in (8.0, 14.2)]; M.cil((6.5 * c, 6.5 * s, 0), (6.6 * c, 6.6 * s, .3), .03, "pintura_naranja", 6)
    yagi(M, (0, 0, 12.6), (-.6, -.7, .2), 1.6); [C.reflector(M, (s * .34, -.3, 11.2), (s * .5, -1, -.75), .42, luz=s < 0) for s in (-1, 1)]
    with M.en((0, -1.0, 0)): C.tablero(M, .7, 1.3, .4, "pintura_gris", 1)
    M.col((-.35, -.35, 0), (.35, .35, 15))
def antena_base(M):
    """Parabola de 3 m sobre tripode, apuntando a la Tierra, con su caja de equipo."""
    C.plato_chico(M, (0, 0, .9), 1.5, (.35, -1, 1.1), 1.3, "pintura_blanca"); [M.viga((0, 0, 1.0), (1.25 * math.cos(t), 1.25 * math.sin(t), 0), .06, .06, "aluminio", bd=.6) for t in (.5, 2.6, 4.7)]; [M.cil((1.25 * math.cos(t), 1.25 * math.sin(t), 0), (1.25 * math.cos(t), 1.25 * math.sin(t), .03), .16, "aluminio", 12) for t in (.5, 2.6, 4.7)]
    M.caja((1.5, -.35, .1), (2.2, .35, .85), "mli_oro", ch=.03); M.caja((1.45, -.4, .85), (2.25, .4, .9), "pintura_blanca", ch=.01); M.tubo([(1.5, 0, .4), (.9, .1, .05), (.1, .1, .6), (.05, 0, 1.4)], .02, "plastico_viejo_negro", 5, codo=.15); M.calco("peg_planeta", (1.85, -.401, .87), NF, .001) if M.q > 5 else None; M.col((-.5, -.5, 0), (.5, .5, 2.4)); M.col((1.45, -.4, 0), (2.25, .4, .9))
def cables_base(M, L=12.0):
    """12 m de cables a lo largo de X sobre caballetes bajos."""
    X = [-L / 2 + L * i / 4 for i in range(5)]
    for x in X: M.barra((x, -.22, 0), (x, 0, .3), .012, "aluminio", 5); M.barra((x, .22, 0), (x, 0, .3), .012, "aluminio", 5); M.viga((x, -.16, .26), (x, .16, .26), .03, .025, "aluminio")
    for k, (y, r, m) in enumerate(((-.1, .022, "plastico_viejo_negro"), (0, .016, "plastico_viejo_naranja"), (.09, .028, "mli_plata"))): n = 32 if M.q == 0 else 8; M.tubo([(-L / 2 + L * i / n, y + .02 * math.sin(i * 1.3 + k), .285 + r - .13 * abs(math.sin(math.pi * 4 * i / n)) * (1 + .2 * k)) for i in range(n + 1)], r, m, 6 if M.q == 0 else 3, tapas=False, bd=.2)

# ================================================================= vehiculos y utileria
def rueda_metal(M, p, R=.62, w=.42, s=1):
    with M.en(p, ry=90 * s): M.torno([(R * .9, -w / 2), (R, -w * .38), (R, w * .38), (R * .9, w / 2), (R * .84, w * .4), (R * .84, -w * .4), (R * .9, -w / 2)], "acero_oscuro", 26, arista=30, bd=.6); M.torno([(0, w * .12), (R * .25, w * .12), (R * .3, w * .02), (R * .84, w * .16)][::-1], "aluminio", 20, bd=.7); M.cil((0, 0, w * .05), (0, 0, w * .3), R * .16, "pintura_naranja", 12); [M.viga((R * .97 * math.cos(t), R * .97 * math.sin(t), -w * .44), (R * .97 * math.cos(t), R * .97 * math.sin(t), w * .44), .03, .045, "acero_oscuro", (math.cos(t), math.sin(t), 0), bd=.7) for t in np.arange(22) * TAU / 22] if M.q < 2 else None
def camion_base(M):
    """Rover presurizado de seis ruedas y 6 m de largo, frente -Y: el mas viejo de la base, remendado y lleno de polvo."""
    pb, na, az, al = "pintura_blanca", "pintura_naranja", "pintura_azul", "aluminio"; se = lambda y, w, z0, z1, r=.28: [(x, y, z + (z0 + z1) / 2) for x, z in sRR(2 * w, z1 - z0, r, 3)]
    with M.gasto(.7): M.loft([se(-2.75, .72, 1.35, 2.2, .2), se(-2.62, .98, 1.12, 2.62), se(-2.1, 1.1, .98, 3.0), se(1.9, 1.12, .98, 3.05), se(2.25, 1.02, 1.05, 2.9), se(2.35, .8, 1.25, 2.6)][::1], pb, liso=40, tapas=(True, True), bd=.6)
    for x0, x1 in ((-.86, -.05), (.05, .86)): M.poli3([(x0, -2.72, 1.75), (x1, -2.72, 1.75), (x1 * .93, -2.42, 2.72), (x0 * .93, -2.42, 2.72)], "vidrio_dorado"); [M.viga(a, b, .05, .05, "aluminio_negro", (0, -1, .3), bd=.6) for a, b in (((x0, -2.73, 1.75), (x1, -2.73, 1.75)), ((x0 * .93, -2.43, 2.72), (x1 * .93, -2.43, 2.72)), ((x0, -2.73, 1.75), (x0 * .93, -2.43, 2.72)), ((x1, -2.73, 1.75), (x1 * .93, -2.43, 2.72)))]
    for s in (-1, 1):
        x = s * 1.115; M.caja((x - .02, -1.5, 1.95), (x + .012 * s, -.75, 2.55), "aluminio_negro", ch=.01); M.caja((x, -1.44, 2.0), (x + .018 * s, -.81, 2.5), "vidrio_dorado"); M.caja((x - .01, -2.0, 1.52), (x + .008 * s, 2.0, 1.66), na, bd=.6); M.caja((x - .01, -2.0, 1.44), (x + .008 * s, 2.0, 1.48), az, bd=.6)
        M.caja((x - .02, .1, 1.15), (x + .03 * s, .95, 2.7), "pintura_gris" if s > 0 else pb, ch=.02, bd=.8) ; M.toro((x + .05 * s, .52, 1.95), .13, .016, na, 16, 5, eje=(1, 0, 0)); M.calco("acceso", (x + .031 * s, .3, 1.35), (s, 0, 0), .16); letras(M, "TORTUGA", (x + .013 * s, 1.45 if s > 0 else 1.45, 2.3), (s, 0, 0), .2, az, .003, ancho=.8)
        [rueda_metal(M, (s * 1.18, y, .62), s=s) for y in (-1.75, .05, 1.75)]; [(M.viga((s * .5, y, .95), (s * 1.0, y, .62), .1, .1, "pintura_gris_osc", bd=.7), M.cil((s * .75, y - .12, 1.0), (s * .95, y - .12, .68), .045, "acero", 8)) for y in (-1.75, .05, 1.75)]; [M.loft([[(s * .98, 1.0, 0), (s * 1.42, 1.0, 0)][::-s] and [(xx, y0 + .72 * math.cos(t), .62 + .74 * math.sin(t)) for xx in ((s * .98, s * 1.42) if s < 0 else (s * 1.42, s * .98))] for t in np.linspace(.5, math.pi - .5, 6)], "pintura_gris", cerrado=False, liso=50, bd=.7) for y0 in (-1.75, .05, 1.75)]
        M.caja((s * .5 - .09, -2.95, 1.42), (s * .5 + .09, -2.72, 1.6), al, ch=.01); M.cil((s * .5, -2.96, 1.51), (s * .5, -2.94, 1.51), .07, "luz_blanca", 14); [M.calco(n, (x + .01 * s, y, z), (s, 0, 0), h, g, sep=.014) for n, y, z, h, g in (("polvo_gris", -.6, 1.2, .5, 0), ("rasponazo_0", -1.2, 1.75, .3, 8), ("polvo_rojo", 1.3, 1.2, .5, 0), ("peg_estrella", -1.75, 2.2, .2, -9))]
    M.luz((-.5, -3.0, 1.5), (0, -1, -.25), .5)
    M.caja((-.75, -2.6, .72), (.75, 2.3, 1.05), "pintura_gris_osc", ch=.02, bd=.6); M.caja((-.95, -2.9, .85), (.95, -2.68, 1.05), "acero_oscuro", ch=.02, bd=.8); M.caja((-.6, 2.3, 1.2), (.6, 2.62, 2.35), "mli_plata", ch=.03); [M.caja((x - .3, 2.6, 1.25), (x + .3, 2.72, 2.4), "traje_blanco", ch=.05) for x in (-.36, .36)]; [M.torno([(0, 0), (.16, 0), (.19, .05), (.16, .12), (0, .17)], "vidrio_dorado", 14, c=(x, 2.7, 2.55), eje=(0, 1, 0)) for x in (-.36, .36)]
    M.cuad((-.95, -1.2, 3.12), (.95, -1.2, 3.12), (.95, 1.0, 3.12), (-.95, 1.0, 3.12), "panel_solar", n=UP); M.cuad((-.95, -1.2, 3.1), (.95, -1.2, 3.1), (.95, 1.0, 3.1), (-.95, 1.0, 3.1), "manta", n=(0, 0, -1)); [M.viga((x, -1.2, 3.1), (x, 1.0, 3.1), .04, .06, al) for x in (-.95, 0, .95)]; M.calco("polvo_gris", (.2, 0, 3.125), UP, 1.6, sep=.01); [M.caja((-.8 + i * .55, 1.15, 3.04), (-.33 + i * .55, 1.75, 3.3 + .06 * (i % 2)), m, ch=.02, bd=.7) for i, m in enumerate((al, na, "tela_gris"))]; M.barra((.8, 1.9, 3.0), (.85, 1.95, 4.6), .012, al, 5); C.plato_chico(M, (-.7, -1.75, 3.0), .32, (.2, -.6, 1), .35); M.calco("cinta_plata_0", (-.4, 1.122 * 0 - 2.0, 3.02), UP, .3, 20, sep=.01)
    neumatico(M, (.0, 2.95, 1.15), .5, .3, (0, 1, 0), "acero_oscuro", "aluminio", 22) if False else rueda_metal(M, (0, 2.0, 3.42), .55, .36) if False else None; [M.caja((s * 1.1, .3, .35 + .3 * i), (s * 1.42, .75, .38 + .3 * i), "rejilla") for s in (1,) for i in (0,)]; M.col((-1.15, -2.8, 0), (1.15, 2.7, 3.1)); M.col((-1.45, -2.4, 0), (1.45, 2.4, 1.3))
def etapa_vieja(M):
    """Etapa de descenso del primer aterrizaje, abandonada: cuerpo octogonal con mantas rotas, cuatro patas y la tobera hundida en el suelo."""
    o = lambda r, z: [(r * math.cos(TAU * (i + .5) / 8), r * math.sin(TAU * (i + .5) / 8), z) for i in range(8)]; M.loft([o(1.95, 1.25), o(2.1, 1.4), o(2.1, 2.7), o(2.0, 2.8)], "mli_ambar", liso=0, tapas=(True, True), bd=.3, mats=lambda i, j: ("mli_negro" if j in (1, 4) else "mli_oro" if j == 6 else None) if i == 1 else None); M._poli([(x * .8, y * .8) for x, y, _ in o(2.0, 0)], 2.81, 1, "aluminio_negro"); M.calco("quemadura_0", (0, 0, 2.812), UP, 2.6, sep=.01)
    M.torno([(.75, .02), (.62, .5), (.4, .95), (.25, 1.28)], "niobio", 26, bd=.7); M.torno([(.72, .03), (.6, .5), (.38, .95), (.22, 1.26)][::-1], "hollin", 26)
    for i in range(4):
        with M.en(rz=90 * i):
            p = V3(3.3, 0, .09); [M.barra(V3(1.95, y, 2.55), p + (-.1, 0, .25), .05, "aluminio", 8) for y in (-.0,)]; [M.barra((1.9, y, 1.4), (2.75, 0, .95), .035, "mli_negro", 7) for y in (-.7, .7)]; M.barra((2.62, 0, 1.45), p + (-.1, 0, .25), .035, "mli_oro", 8); M.torno([(0, -.02), (.42, -.02), (.48, .05), (.46, .07), (.12, .04), (0, .12)], "aluminio", 22, c=p - (0, 0, .07), bd=.7)
            M.caja((1.2, -1.35, 1.6), (1.62, -.95, 2.4), "pintura_blanca" if i % 2 else "mli_plata", ch=.02) if i != 1 else None
    [M.barra((2.05 + .1 * t, y, 2.6 - 2.35 * t), (2.05 + .1 * t, y, 2.6 - 2.35 * t - .01), .01, "aluminio", 4) for t in (0,) for y in (0,)]; [M.barra((2.12, y, .4), (2.12, y, 2.75), .018, "aluminio", 6) for y in (-.22, .22)]; [M.barra((2.12, -.22, .5 + i * .27), (2.12, .22, .5 + i * .27), .014, "aluminio", 5) for i in range(9)]
    trapo(M, (-2.2, .6, 1.2), (.7, .9), .02, 90, "mli_oro", True) if M.q == 0 else None; M.caja((2.14, -.2, 1.75), (2.16, .2, 2.05), "acero"); M.calco("peg_cohete", (2.161, 0, 1.9), ND, .22, sep=.003); M.col((-1.9, -1.9, 0), (1.9, 1.9, 2.8))
def cajones_base(M):
    """Pila de carga: valijas de aluminio, tubos de gas, rueda de repuesto, herramientas y una lona."""
    al, na = "aluminio", "plastico_viejo_naranja"
    for (x, y, z), t, g, m in (((-.9, .1, 0), (1.1, .8, .7), 4, al), ((.35, .0, 0), (1.0, .8, .6), -6, "pintura_blanca"), ((-.8, .1, .7), (.8, .6, .45), 14, na), ((.4, .05, .6), (.7, .55, .4), -12, al), ((1.45, -.3, 0), (.6, .5, .5), 25, na), ((-.3, -1.0, 0), (.9, .5, .35), -3, "pintura_azul")):
        with M.en((x, y, z), rz=g): w, d, h = [v / 2 for v in t]; M.caja((-w, -d, .03), (w, d, 2 * h), m, ch=.03, bd=.7); [M.caja((s * w * .55 - .03, -d - .008, 0), (s * w * .55 + .03, d + .008, 2 * h + .008), "aluminio_negro") for s in (-1, 1)]; [M.caja((s * w * .55 - .05, -d - .02, h * 1.3), (s * w * .55 + .05, -d - .006, h * 1.3 + .07), "acero", ch=.004) for s in (-1, 1)]; M.calco("serie_%d" % M.rnd.randint(0, 9), (0, -d, h * 1.35), NF, min(.1, h * .3)); M.calco("polvo_gris", (0, -d, h * .5), NF, h * .9)
    [C.garrafa(M, (-1.9 + i * .3, .35, 0), m, 1.25, .12) for i, m in enumerate(("pintura_celeste", "pintura_verde", "pintura_blanca"))]; M.caja((-2.05, .2, .5), (-1.15, .23, .56), al); rueda_metal(M, (1.5, .75, .32), .55, .36, 1) if False else None
    with M.en((1.7, .6, .18), rx=12): M.torno([(.5, -.15), (.55, -.12), (.55, .12), (.5, .15), (.46, .1), (.46, -.1), (.5, -.15)], "acero_oscuro", 22, bd=.6); M.torno([(.46, .02), (.15, .05), (0, .05)], al, 20, bd=.6)
    [M.barra((-.6 + i * .12, .52, .0), (-.55 + i * .1, .5, 1.6), .014, m, 6) for i, m in enumerate((al, na, "madera"))]; M.caja((-.66, .5, -.02), (-.5, .52, .22), "acero", ch=.004); M.col((-1.5, -.4, 0), (.95, .55, 1.1))
def tanques_base(M):
    """Dos tanques de propelente acostados con manta termica, sobre patines, conectados por mangueras."""
    for s, m in ((-1, "mli_plata"), (1, "pintura_blanca")):
        y = s * 1.35; M.torno([(0, -2.6), (.55, -2.5), (.92, -2.2), (1.05, -1.75), (1.05, 1.75), (.92, 2.2), (.55, 2.5), (0, 2.6)], m, 28, c=(0, y, 1.45), eje=(1, 0, 0), arista=40, bd=.5); [M.torno([(1.07, x - .05), (1.07, x + .05)], "pintura_naranja" if s > 0 else "aluminio", 28, c=(0, y, 1.45), eje=(1, 0, 0)) for x in (-1.3, 1.3)]; [M.viga((x, y - .8, .3), (x, y + .8, .3), .12, .3, "aluminio", UP, bd=.6) for x in (-1.3, 1.3)]; [M.viga((-2.4, y + t * .75, .08), (2.4, y + t * .75, .08), .16, .14, "acero_oscuro", UP, bd=.7) for t in (-1, 1)]; M.tubo([(-2.55, y, 1.2), (-3.0, y, 1.0), (-3.1, y * .4, .25), (-3.6, 0, .05)], .05, "mli_plata", 7, codo=.2)
        M.calco("lox" if s < 0 else "ch4", (-.2, y - 1.06 if s < 0 else y - 1.055, 1.5), NF, .5, sep=.02); M.calco("polvo_gris", (.8, y - 1.0, 1.05), _u((0, -1, -.3)), .8, sep=.04)
    M.caja((-3.9, -.5, 0), (-3.3, .5, .9), "pintura_gris", ch=.03, bd=.7); C.manometro(M, (-3.6, -.5, .65), r=.07); M.calco("peligro", (-3.6, -.501, .3), NF, .2); M.col((-2.6, -2.4, 0), (2.6, 2.4, 2.5)); M.col((-3.9, -.5, 0), (-3.3, .5, .9))
def bandera_base(M):
    """Bandera propia de la base, sin pais: azul oscuro, franja naranja y un circulo blanco, tiesa y descolorida."""
    al = "aluminio"; M.barra((0, 0, -.1), (0, 0, 2.9), .02, al, 8); M.barra((0, 0, 2.86), (1.5, 0, 2.86), .011, al, 6); n = (12, 6, 2)[M.q]; y = lambda t, v: .05 * math.sin(t * 8 + v * 1.4) * (1 - .4 * v) * min(1, t * 5); P = lambda t, v, e=0: (.02 + 1.46 * t, y(t, v) + e, 2.85 - .95 * v)
    for e, o in ((-.003, 1), (.003, -1)): M.loft([[P(i / n, v, e) for i in range(n + 1)][::o] for v in (1, .72, .62, .3, 0)], "algodon_azul", cerrado=False, liso=80, bd=0, mats=lambda i, j: "nylon_naranja" if i == 1 else None)
    [M._add(np.array([[P(.42, .32, e), P(.42 + .13 * math.cos(a), .32 + .2 * math.sin(a), e), P(.42 + .13 * math.cos(a + TAU / 14), .32 + .2 * math.sin(a + TAU / 14), e)][::(1 if e > 0 else -1)] for a in np.arange(14) * TAU / 14]), np.broadcast_to(np.array((0, 1.0 if e > 0 else -1.0, 0)), (14, 3, 3)), np.zeros((14, 3, 2)), "algodon_blanco", 0) for e in (-.007, .007)]

MODELOS = [Modelo(f"{n}_{w}", (lambda f, w: lambda M: f(M, w))(f, w), ao, um, muestras=mu, semilla=se) for w in ("luna", "marte") for n, f, ao, um, mu, se in (("pista", pista, .5, (.06, .4), 16, 3), ("berma", berma, 1.5, (.1, .6), 16, 4), ("huellas", huellas, .2, (.005, .05), 8, 5), ("huellas_curva", lambda M, w: huellas(M, w, True), .2, (.005, .05), 8, 6), ("pisadas", pisadas, .1, (.005, .05), 8, 7), ("modulo_tapado", modulo_tapado, 1.2, (.05, .35), 32, 8), ("paneles_fila", paneles_fila, .8, (.03, .25), 32, 9))] + [
    Modelo("pasillo", pasillo, .8, (.03, .25), muestras=32, semilla=11), Modelo("torre_base_com", torre_base, 1.0, (.03, .2), muestras=24, semilla=12), Modelo("antena_base", antena_base, .8, (.03, .2), muestras=32, semilla=13), Modelo("cables_base", cables_base, .2, (.01, .06), muestras=16, semilla=14),
    Modelo("camion_base", camion_base, .8, (.03, .25), muestras=32, semilla=15), Modelo("etapa_vieja", etapa_vieja, .9, (.03, .25), muestras=32, semilla=16), Modelo("cajones_base", cajones_base, .5, (.02, .15), muestras=32, semilla=17), Modelo("tanques_base", tanques_base, .9, (.04, .3), muestras=32, semilla=18), Modelo("bandera_base", bandera_base, .3, (.01, .1), muestras=16, semilla=19),
]
if __name__ == "__main__": principal("bases", MODELOS)

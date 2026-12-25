"""Complemento de la plataforma de gigantes -> datos/modelos/gigante.imp: tanques verticales, bastidor de canos, muro de proteccion, antorcha y pisos por modulos.

La plataforma, la mesa y la torre de captura son las de plataformas.imp. Uso: gigante.py | gigante.py tris [id...] | gigante.py ao id...
"""
import sys, os
os.environ.setdefault("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/gigante")
from centro import *
import centro as C
B, _u = C.B, C._u
UP = np.array((0, 0, 1.)); NF, NA, NI, ND = (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0); V3 = lambda *a: np.array(a, float); C.ALZA = .02

def tanque_vertical(M, R=4.6, H=33.0, m="inox_usado", virola=1.83, letra="lox", techo="domo"):
    """Tanque de propelente parado, hecho de virolas soldadas, con escalera, baranda arriba, bajadas de cano y base de hormigon. Frente -Y."""
    n = 40; z0 = 1.1; w = .012; M.torno([(R + 1.5, 0), (R + 1.5, .35), (R + .5, .4), (R + .5, .8), (R + .1, .85)], ["hormigon"] * 4, 28, arista=20, bd=.5); M.cil((0, 0, .5), (0, 0, z0 + .1), R - .15, "acero_estructura", 28)
    k = int(H / virola); pr = []   # cada virola entra y sale un poco: se lee la soldadura y el abollado del borde
    for i in range(k): a, b = z0 + H * i / k, z0 + H * (i + 1) / k; pr += [(R - w, a), (R, a + .06), (R + .5 * w, (a + b) / 2), (R, b - .06), (R - w, b)] if M.q == 0 else [(R, a), (R, b)] if i in (0, k - 1) else []
    top = z0 + H; dom = [(R * math.cos(t), top + R * .52 * math.sin(t)) for t in np.linspace(.05, math.pi / 2, 9 if M.q == 0 else 4)] if techo == "domo" else [(R - .1, top + .1), (.6, top + R * .26), (.0, top + R * .27)]
    M.torno(pr + dom, m, n, arista=28, bd=.35); M.cil((0, 0, top + R * (.5 if techo == "domo" else .24)), (0, 0, top + R * .52 + 1.2), .28, m, 14); M.tubo([(0, 0, top + R * .52 + .7), (1.6, 0, top + R * .52 + .7), (2.0, 0, top + R * .52 + 2.4)], .14, m, 10, codo=.4)
    # anclajes, cinchos y placas
    for i in range(16 if M.q == 0 else 8): t = TAU * i / (16 if M.q == 0 else 8); c, s = math.cos(t), math.sin(t); M.viga((c * (R + .06), s * (R + .06), .8), (c * (R + .06), s * (R + .06), 1.9), .3, .12, "acero_estructura", (c, s, 0), bd=.7)
    [M.cil((0, 0, z), (0, 0, z + .3), R + .05, "pintura_blanca" if m != "pintura_blanca" else "pintura_azul", n, tapas="") for z in (z0 + H * .62,)]
    # escalera con jaula y plataformas
    a = -60 * RAD; c, s = math.cos(a), math.sin(a)
    with M.en((c * (R + .02), s * (R + .02), 0), rz=-60 + 90):
        with M.en((0, -.1, .4), rz=0): gatera(M, top + .6 - .4)
    for z in (top + .05,):
        M.torno([(R - .2, z), (R + 1.0, z), (R + 1.0, z + .08), (R - .2, z + .08)], "rejilla", n, arista=10); P = [((R + .95) * math.cos(TAU * i / 24), (R + .95) * math.sin(TAU * i / 24), z + .08) for i in range(25)]; baranda(M, P, paso=2.4)
        for i in range(12): t = TAU * i / 12; M.viga(((R + .0) * math.cos(t), (R + .0) * math.sin(t), z - .8), ((R + .95) * math.cos(t), (R + .95) * math.sin(t), z - .02), .06, .08, "acero_estructura", UP, False)
    # canos: carga por abajo, venteo por afuera, caja de instrumentos
    cano(M, [(1.2, -R + .3, .9), (1.2, -R - 1.4, .9), (1.2, -R - 1.4, 1.5), (1.2, -R - 4.0, 1.5)], .22, "inox_usado", .3, 12, bridas=((0, .8), (2, .15), (2, .98))); valvula(M, (1.2, -R - 2.6, 1.5), .22, (0, 1, 0), (0, 0, 1)); cano(M, [(-1.0, -R + .3, .8), (-1.0, -R - 1.1, .8), (-1.0, -R - 1.1, 1.2), (-1.0, -R - 4.0, 1.2)], .13, "galvanizado", .25, 10)
    M.tubo([(-R * .72, -R * .72 - .12, 1.0), (-R * .72 - .05, -R * .72 - .18, top + .2), (-R * .5, -R * .5, top + R * .3)], .09, "galvanizado", 8, codo=.4); [M.caja((-R * .72 - .16, -R * .72 - .32, z), (-R * .72 + .1, -R * .72 + .1, z + .08), "acero_estructura") for z in np.arange(3, top, 4.5)]
    with M.en((-2.6, -R - .9, 0)): tablero(M, 1.0, 1.6, .4, "pintura_gris", 2)
    # marcas y vejez
    M.calco_cil(letra, R + .5 * w, -90, z0 + H * .74, 2.6, sep=.03); M.calco_cil("peligro", R + .5 * w, -84, 2.9, .9, sep=.03); M.calco_cil("prohibido_fumar", R + .5 * w, -100, 2.9, .8, sep=.03)
    for i in range(9): M.calco_cil(("oxido_chorreado_0", "oxido_chorreado_1", "negro_chorreado_0", "oxido_chorreado_2", "humedad_0")[i % 5], R + .5 * w, 40 * i + 13, z0 + H * (.93 if i % 5 != 4 else .15) - 1.4, M.rnd.uniform(2.2, 4.2), sep=.03)
    M.barra((R * .6, 0, top + R * .4), (R * .6, 0, top + R * .4 + 3.2), .03, "galvanizado", 6); M.luz((c * (R + .4), s * (R + .4), top + 2.0), (c, s, -1.2), .5); M.cil((0, .3, top + R * .52 + 1.2), (0, .3, top + R * .52 + 1.45), .1, "led_rojo", 10)
    M.col((-R * .78, -R * .78, 0), (R * .78, R * .78, top)); M.col((-R, -R * .4, 0), (R, R * .4, top)); M.col((-R * .4, -R, 0), (R * .4, R, top)); M.col((-R - 1.0, -R - 1.0, 0), (R + 1.0, R + 1.0, .4))
def bastidor_canos(M, L=12.0, H=3.6):
    """12 m de bastidor de canos a lo largo de X: dos porticos, canos aislados y desnudos, bandeja de cables y pasarela."""
    ae = "acero_estructura"
    for x in (-L / 4, L / 4):
        for y in (-1.5, 1.5): M.vigaI((x, y, 0), (x, y, H + 1.2), .22, .2, ae, (1, 0, 0)); M.caja((x - .3, y - .3, -.2), (x + .3, y + .3, .12), "hormigon", sin="z", bd=.6)
        [M.vigaI((x, -1.9, z), (x, 1.9, z), .22, .18, ae, UP, True) for z in (H - .11, H + 1.1)]; [M.vigaL((x, s * 1.5, H - 1.1), (x, s * .5, H - .2), .08, ae) for s in (-1, 1)]
    for y, z, r, m in ((-1.15, H + .24, .22, "inox_usado"), (-.5, H + .2, .18, "manta"), (.1, H + .3, .28, "aluminio"), (.75, H + .14, .12, "pintura_azul"), (1.15, H + .12, .1, "pintura_amarilla"), (-.9, H + 1.36, .14, "galvanizado"), (-.45, H + 1.32, .1, "pintura_roja")):
        M.cil((-L / 2, y, z), (L / 2, y, z), r, m, 14, tapas="", bd=.4); [M.cil((x, y, z), (x + .05, y, z), r * 1.05, "acero", 14, tapas="") for x in (-4.4, -1.2, 1.9, 5.0)] if m in ("aluminio", "manta") else [brida(M, (x, y, z), (1, 0, 0), r, "acero") for x in (-L / 2 + .05,)]
    C.bandeja(M, (-L / 2, .6, H + 1.24), (L / 2, .6, H + 1.24), .6); M.calco("flecha", (-2.0, -1.15 - .225, H + .24), NF, .16, sep=.012); M.calco("lox", (-1.2, -1.375, H + .24), NF, .18, sep=.012); M.calco("ch4", (3.6, -1.375, H + .24), NF, .18, sep=.012)
    [M.calco("oxido_chorreado_%d" % (i % 3), (x, y, 1.6), NF, .9, sep=.012) for i, (x, y) in enumerate(((-3.0, -1.61), (3.0, -1.61)))]; [M.col((x - .15, y - .15, 0), (x + .15, y + .15, H + 1.2)) for x in (-L / 4, L / 4) for y in (-1.5, 1.5)]; M.col((-L / 2, -1.6, H - .2), (L / 2, 1.6, H + 1.5))
def muro_berma(M, L=24.0, H=5.0):
    """Muro de proteccion de 24 m: bloques de hormigon del lado de la plataforma (-Y) y talud de tierra atras."""
    n = 8; R = M.rnd
    for j in range(3):
        for i in range(n + (j % 2)):
            a = -L / 2 + (i - .5 * (j % 2)) * 3; x0, x1 = max(-L / 2, a), min(L / 2, a + 3); d = R.uniform(-.05, .05); M.caja((x0 + .015, -.75 + d, j * 1.6), (x1 - .015, .75, j * 1.6 + 1.59), "hormigon_claro" if R.random() < .7 else "hormigon", sin="zY", ch=.0, paso=1.6, bd=.6)
            if R.random() < .3: M.calco(R.choice(("oxido_chorreado_0", "humedad_0", "negro_chorreado_0")), ((x0 + x1) / 2, -.75 + d, j * 1.6 + 1.0), NF, 1.1, sep=.03)
    M.caja((-L / 2, -.75, 4.78), (L / 2, .75, 4.8), "hormigon", sin="z"); k = 12 if M.q == 0 else 6; pf = [(.75, 4.6), (2.4, 4.3), (6.0, 1.7), (9.5, .1), (10.4, -.3)]; M.loft([[(-L / 2 + L * i / k, y + .3 * math.sin(i * 2.1 + y), z + .22 * math.sin(i * 1.3 + y * 1.7) * (0 < j < 4)) for j, (y, z) in enumerate(pf)][::-1] for i in range(k + 1)], "arena", cerrado=False, liso=60, bd=0)
    [M.poli3([(s * L / 2, y, z) for y, z in ([(.75, -.3), *pf][:: (1 if s < 0 else -1)])], "arena") for s in (-1, 1)]; M.caja((-2.2, -.79, 2.2), (2.2, -.76, 3.4), "pintura_blanca", bd=.6); letras(M, "ZONA DE GIGANTES", (0, -.792, 2.95), NF, .42, "pintura_azul", .01, ancho=4.0); letras(M, "PELIGRO / DANGER", (0, -.792, 2.5), NF, .3, "pintura_roja", .01, ancho=3.4)
    M.col((-L / 2, -.8, 0), (L / 2, .75, 4.8)); M.col((-L / 2, .75, 0), (L / 2, 3.4, 3.2)); M.col((-L / 2, 3.4, 0), (L / 2, 6.2, 1.4))
def antorcha(M, H=46.0):
    """Antorcha para quemar el metano que sobra: caño con tensores y tanque separador al pie."""
    g = "galvanizado"; M.cil((0, 0, 0), (0, 0, .5), 1.3, "hormigon", 20); M.cil((0, 0, .5), (0, 0, H * .5), .42, g, 14, cortes=[.05, .5]); M.cil((0, 0, H * .5), (0, 0, H), .3, g, 12); [M.cil((0, 0, z), (0, 0, z + .16), .5, "acero", 14) for z in (.5, H * .25, H * .5, H * .75)]; M.cil((0, 0, H), (0, 0, H + 2.2), .46, "titanio_quemado", 14, tapas=""); M.cil((0, 0, H + .2), (0, 0, H + 2.1), .4, "hollin", 14); [M.barra((.55 * math.cos(t), .55 * math.sin(t), H - 1), (.55 * math.cos(t), .55 * math.sin(t), H + 2.4), .04, "titanio_quemado", 5) for t in (0, 2.1, 4.2)]
    for i in range(3):
        for z, r in ((H * .5, 14), (H - 2, 20)): t = TAU * i / 3 + .5; c, s = math.cos(t), math.sin(t); M.tubo(curva_cable((.3 * c, .3 * s, z), (r * c, r * s, .3), .8, 6), .014 if M.q == 0 else .03, "acero", 4, tapas=False, bd=0); M.caja((r * c - .5, r * s - .5, -.2), (r * c + .5, r * s + .5, .35), "hormigon", sin="z", bd=.6)
    with M.en((0, -.5, .5)): gatera(M, H - 2, jaula=False)
    M.torno([(0, -2.6), (.5, -2.55), (.9, -2.2), (.9, 2.2), (.5, 2.55), (0, 2.6)], "pintura_blanca", 20, c=(3.2, 0, 1.6), eje=(0, 1, 0), bd=.5); [M.caja((2.5, y - .15, 0), (3.9, y + .15, 1.0), "hormigon", bd=.6) for y in (-1.5, 1.5)]; cano(M, [(2.3, .4, 1.6), (.3, .4, 1.6)], .2, g, .3, 10); cano(M, [(3.2, 2.4, 1.6), (3.2, 5.0, 1.6), (3.2, 5.0, .3)], .2, g, .3, 10); M.calco("ch4", (3.2, -.4, 2.51), UP, .5); M.calco("inflamable", (4.11, 0, 1.6), ND, .6, sep=.02); M.luz((0, -.6, 6), (0, -.6, -1), .5); [M.cil((.45, 0, z), (.45, 0, z + .2), .1, "led_rojo", 8) for z in (H * .5 + .3, H - .4)]; M.col((-.5, -.5, 0), (.5, .5, H)); M.col((2.2, -2.7, 0), (4.2, 2.7, 2.5))

# ================================================================= pisos por modulos (z = 0,05; se apoyan en el terreno aplanado)
def losa_24(M, m="hormigon_losas"):
    """Playa de hormigon de 24 x 24 m."""
    z = .05; M.plano("z", 1, z, -12, -12, 12, 12, m, 4); [M.caja((-12, s * 12 - .15, -.2), (12, s * 12 + .15, z + .002), "hormigon", sin="z", paso=6, bd=.5) for s in (-1, 1)]; [M.caja((s * 12 - .15, -12, -.2), (s * 12 + .15, 12, z + .002), "hormigon", sin="z", paso=6, bd=.5) for s in (-1, 1)]
    [mancha(M, (M.rnd.uniform(-9, 9), M.rnd.uniform(-9, 9), z), "aceite", M.rnd.uniform(.8, 2.0)) for _ in range(5)]; [M.calco("humedad_%d" % (i % 2), (M.rnd.uniform(-8, 8), M.rnd.uniform(-8, 8), z), UP, M.rnd.uniform(2, 4), M.rnd.uniform(0, 360), sep=.012) for i in range(4)]
def camino_24(M):
    """Camino de asfalto de 24 x 7 m a lo largo de X."""
    z = .05; M.plano("z", 1, z, -12, -3.5, 12, 3.5, "asfalto_viejo", 4); [linea(M, (-12, s * 3.3), (12, s * 3.3), .14, "linea_blanca", z + .012, .3) for s in (-1, 1)]; [linea(M, (x, 0), (x + 3, 0), .14, "linea_amarilla", z + .012, .35) for x in (-10.5, -4.5, 1.5, 7.5)]; [M.parche((-12, s * 3.5, z), (12, s * 3.5, z), (12, s * 4.6, -.1), (-12, s * 4.6, -.1), "grava", 6, n=(0, 0, 1)) for s in (-1, 1)]
    [mancha(M, (M.rnd.uniform(-10, 10), M.rnd.uniform(-2.5, 2.5), z), "aceite", M.rnd.uniform(.6, 1.4)) for _ in range(3)]
def camino_curva(M, R=15.5):
    """Cuarto de vuelta del camino: centro en el origen, eje a 15,5 m, de +X a +Y."""
    z = .05; n = 10 if M.q == 0 else 5; p = lambda r, i, h=z: (r * math.cos(math.pi / 2 * i / n), r * math.sin(math.pi / 2 * i / n), h)
    for i in range(n): M.parche(p(R - 3.5, i), p(R + 3.5, i), p(R + 3.5, i + 1), p(R - 3.5, i + 1), "asfalto_viejo", 4, n=(0, 0, 1)); [M.cuad(p(r - .07, i, z + .012), p(r + .07, i, z + .012), p(r + .07, i + 1, z + .012), p(r - .07, i + 1, z + .012), q, n=(0, 0, 1)) for r, q in ((R - 3.3, "linea_blanca"), (R + 3.3, "linea_blanca"), (R, "linea_amarilla")) if q == "linea_blanca" or i % 2]; [M.cuad(p(R + s * 3.5, i), p(R + s * 3.5, i + 1), p(R + s * 4.6, i + 1, -.1), p(R + s * 4.6, i, -.1), "grava", n=(0, 0, 1)) for s in (-1, 1)]

MODELOS = [
    Modelo("tanque_vertical", tanque_vertical, 4.0, (.12, .7), muestras=32, semilla=3), Modelo("tanque_vertical_b", lambda M: tanque_vertical(M, 6.2, 27.0, "pintura_blanca", 2.7, "ch4", "cono"), 4.0, (.12, .7), muestras=32, semilla=4),
    Modelo("bastidor_canos", bastidor_canos, 1.5, (.08, .4), muestras=32, semilla=5), Modelo("muro_berma", muro_berma, 3.0, (.1, .8), muestras=32, semilla=6), Modelo("antorcha", antorcha, 3.0, (.05, .3), muestras=32, semilla=7),
    Modelo("losa_24", losa_24, 1.0, (.1, .6), muestras=16, semilla=8), Modelo("camino_24", camino_24, 1.0, (.1, .6), muestras=16, semilla=9), Modelo("camino_curva", camino_curva, 1.0, (.1, .6), muestras=16, semilla=10),
]
if __name__ == "__main__": principal("gigante", MODELOS)

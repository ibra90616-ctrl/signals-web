"""Ciudad -> datos/modelos/ciudad.imp: lo que se repite por miles en las calles del mundo real y el trafico.

Objetos de calle (calle_*), de aeropuerto (pista_*) y vehiculos (trafico_*). Metros, +Z arriba, origen en el piso y en el centro de la base.
  calle_*, pista_*  +X mira a la calle (o hacia donde alumbra la caja de luces). Buzon, gabinete y parquimetro se usan desde la vereda, -X. En el puesto
                    y el kiosco +X es el lado de los clientes; el totem de informacion tiene las pantallas hacia +Y y -Y; la bici va a lo largo de X.
                    Lo que se repite en hilera (barrera, valla, andamio) corre a lo largo de Y, igual que los cables de postes y torres.
  trafico_*         +Y adelante, +X derecha, origen en el medio entre ejes. Las ruedas van aparte, en los enganches rueda_*.
Las partes con otro nombre (__luz, __rojo, __luz_freno...) comparten el origen de la pieza: se dibujan encima cuando estan prendidas.

Cada malla se dibuja cuatro veces, una por nivel de detalle (M.nv de 0 a 3), asi un cano o un cable de lejos engorda en vez de desaparecer; solo la
chapa de los autos en el ultimo nivel sale de decimar. La oclusion se mide al final con herramientas/oclusion.py, que necesita numba (ver medir_oclusion).

Uso: ciudad.py                construye y exporta todo, con su oclusion si hay numba en el PYTHONPATH
     ciudad.py oclusion       solo vuelve a medir la oclusion de ciudad.imp
     ciudad.py solo id...     paquete de prueba (ciudad_prueba.imp en la carpeta temporal) con esas mallas
     ciudad.py ver id...      hoja de contacto; AZ, EL, NV y CELDA en el entorno
     ciudad.py foto id...     de cerca, sobre un piso; V="acimut,altura,distancia,x,y,z;..." (hacia donde mira), LENTE y NV en el entorno
     ciudad.py tris [id...]   triangulos por nivel, enganches y medidas
"""
import sys, os, functools
os.environ.setdefault("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/ciudad")
from centro import *
import centro as C
from barrio import follaje, CELDAS
B = C.B; _u, _uu, _uvn, _marco, marco_pared, letras = C._u, C._uu, C._uvn, C._marco, C.marco_pared, C.letras
UP = np.array((0, 0, 1.)); CALLE, VEREDA = (1, 0, 0), (-1, 0, 0)
V3 = lambda *a: np.array(a, float)

# ================================================================= caja de herramientas
class Masa(C.Masa):
    """La Masa de centro con cuatro niveles de detalle (nv) y segundo color de pintura: el material 'librea.1' es 'librea' con la mascara en 1."""
    def __init__(s, nv=0, umbral=0.0, semilla=7): super().__init__(min(nv, 2), umbral, semilla); s.nv = nv; s.gr = (1, 1.1, 1.6, 2.6)[nv]; s.fijo = False   # fijo: los lados de los redondos son los pedidos, sin achicar
    def nl(s, n): return n if s.nv == 0 or s.fijo else max(5 if n > 6 else 4, int(n * .6 + .5)) if s.nv == 1 else max(4, int(n * .34 + .5)) if s.nv == 2 else 4 if n > 8 else 3
    def k(s, *v): """El valor que toca en este nivel (el ultimo vale para los que siguen)."""; return v[min(s.nv, len(v) - 1)]
    @contextmanager
    def hasta(s, k):
        a = s.on; s.on = a and s.nv <= k
        try: yield s
        finally: s.on = a
    @contextmanager
    def desde(s, k):
        a = s.on; s.on = a and s.nv >= k
        try: yield s
        finally: s.on = a
    def mi(s, m):
        if m.endswith(".1") and m not in B._mats: q = mat(m[:-2]).copy(); B._mats[m] = q; b = next(n for n in q.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); [q.node_tree.links.remove(l) for l in list(b.inputs["Base Color"].links)]; b.inputs["Base Color"].default_value = (.55, .04, .03, 1)
        return super().mi(m)
    def _malla_bl(s, nombre, L, mats, calcos=()):
        o = super()._malla_bl(nombre, L, mats, calcos); q = [i for i, m in enumerate(mats) if m.endswith(".1")]
        if q: me = o.data; n = len(me.polygons); mi, lt = np.empty(n, np.int32), np.empty(n, np.int32); me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_total", lt); B._attr(me, "mascara", np.repeat(np.isin(mi, q), lt).astype(np.float32))   # cada esquina tiene su vertice
        return o
    def cano(s, pts, r, m, n=8, **k): """Tubo que engorda de lejos."""; s.tubo(pts, r * s.gr if not isinstance(r, (list, tuple, np.ndarray)) else [x * s.gr for x in r], m, n, **k)
    def varilla(s, a, b, r, m, n=6): """Barra sin tapas que engorda de lejos."""; s.cil(a, b, r * s.gr, m, n, tapas="")
    def placa(s, p, normal, pts, e, m, ml=None, atras=None, agujeros=()):
        """Chapa de contorno libre con la cara de adelante en p. pts: (derecha, arriba) vistos de frente."""
        with s.en(M=marco_pared(p, normal)): s.losa(pts, -e, 0, m, ml or m, agujeros, "+" if atras else "+-"); s._poli(pts, -e, -1, atras, agujeros) if atras and s.on else None

def arco(c, r, a0, a1, n): """Puntos de un arco en grados."""; return [(c[0] + r * math.cos((a0 + (a1 - a0) * i / n) * RAD), c[1] + r * math.sin((a0 + (a1 - a0) * i / n) * RAD)) for i in range(n + 1)]
def curva(P, n):
    """Pasa una curva suave (Catmull-Rom) por los puntos: n tramos entre cada par."""
    P = [np.asarray(p, float) for p in P]; Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; r = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]
        for j in range(n): t = j / n; r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return r + [P[-1]]
def poligono(n, r, giro=0.0): return [(r * math.cos((giro + 360 * i / n) * RAD), r * math.sin((giro + 360 * i / n) * RAD)) for i in range(n)]
def romo(P, r, k=3):
    """Redondea las puntas de un contorno."""
    O = []; n = len(P)
    for i in range(n):
        a, b, c = (np.asarray(P[(i + j) % n], float) for j in (-1, 0, 1)); d1, d2 = _u(a - b), _u(c - b); an = math.acos(float(np.clip(d1 @ d2, -1, 1))); t = r / math.tan(an / 2); ce = b + _u(d1 + d2) * r / math.sin(an / 2); p, q = b + d1 * t - ce, b + d2 * t - ce; w = math.pi - an
        O += [tuple(ce + (p * math.sin((1 - f) * w) + q * math.sin(f * w)) / math.sin(w)) for f in np.linspace(0, 1, k + 1)]
    return O

class Modelo:
    """Una malla del paquete: f(M) la dibuja en el nivel M.nv. um: lo que mida menos que eso desaparece en los niveles 1, 2 y 3."""
    def __init__(s, nombre, f, um=(.03, .09, .25), lod=3, semilla=7, extra=None): s.n, s.f, s.um, s.lod, s.sem, s.x = nombre, f, um, lod, semilla, extra
    def masa(s, nv=0): M = Masa(nv, (0, *s.um)[nv], s.sem); s.f(M); return M
    def pieza(s, nv=None):
        """nv: solo ese nivel, para mirarlo."""
        M = [s.masa(k) for k in (range(s.lod + 1) if nv is None else (nv,))]
        while len(M) > 1 and M[-1].tris() >= M[-2].tris(): M.pop()
        O = [m.objeto(s.n if i == 0 else f"{s.n}_lod{i}") for i, m in enumerate(M)]; m = M[0]; p = Pieza(s.n, [O[0]], m.e, None, cajas=m.cajas, ao=0, extra=dict(s.x or {}), lod_obj=O[1:]); p.calcos = m.obj_calcos(s.n) if m.nv == 0 else None
        for o in O[1:]: o.hide_viewport = o.hide_render = True
        p.tris = [q.tris() for q in M]; return p

BL = "epoxi_blanco"   # blanco fijo: pintura_blanca, papel y etiqueta toman el color del objeto (en un auto azul la patente salia azul)

# ================================================================= alumbrado
def anclaje(M, r, lado=.32, m="galvanizado", h=.02):
    """Placa de base con bulones y el faldon que tapa la union; abajo sigue un dado de hormigon para que no flote en la vereda en pendiente."""
    a = lado / 2; M.caja((-a * 1.25, -a * 1.25, -.25), (a * 1.25, a * 1.25, .004), "hormigon", sin="z"); M.caja((-a, -a, .004), (a, a, h), m, sin="z")
    with M.hasta(0):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = V3(x * a * .74, y * a * .74, h); M.cil(p, p + UP * .025, .017, "acero_oscuro", 6, tapas="1"); M.cil(p + UP * .025, p + UP * .05, .008, "acero_oscuro", 5, tapas="1")
    M.torno([(r * 1.55, h), (r * 1.5, h + .05), (r * 1.06, h + .11)], m, 12)
def tapa_registro(M, r, z, lado=(-1, 0), h=.3, w=.1, m="galvanizado"):
    """Tapita de la bornera en la columna, con su tornillo."""
    with M.en(rz=math.degrees(math.atan2(lado[1], lado[0]))): M.caja((r * .9, -w / 2, z - h / 2), (r + .007, w / 2, z + h / 2), m, ch=.005, bd=.6); M.cil((r + .006, 0, z - h * .38), (r + .013, 0, z - h * .38), .011, "acero_oscuro", 6, tapas="1")

FAROL = dict(t=(1.5, 0, 7.955), ry=-4)
def led_calle(M, m="pintura_gris_osc"):
    """Artefacto LED: cuerpo chato con aletas, vidrio abajo y fotocelula arriba. Nace en el origen y crece hacia +X."""
    S = lambda x, w, z0, z1: [(x, -w, (z0 + z1) / 2), (x, -w * .93, z0), (x, w * .93, z0), (x, w, (z0 + z1) / 2), (x, w * .9, z1 - .012), (x, w * .66, z1), (x, -w * .66, z1), (x, -w * .9, z1 - .012)]
    if M.nv > 1: M.caja((.06, -.14 * M.gr * .8, -.035), (.72, .14 * M.gr * .8, .035 * M.gr), m); return
    M.loft([S(-.04, .046, -.04, .045), S(.1, .056, -.038, .046), S(.17, .13, -.036, .05), S(.27, .15, -.036, .05), S(.6, .148, -.036, .036), S(.7, .11, -.03, .02)], m, tapas=(True, True), liso=34, bd=.3)
    with M.hasta(0):
        for i in range(7): y = (i - 3) * .031; M.caja((.23, y - .004, .03), (.585, y + .004, .066), m, sin="z")
        M.cil((.14, 0, .045), (.14, 0, .1), .034, "plastico_gris", 9, tapas="1", r1=.03)
    M.caja((.235, -.122, -.041), (.655, .122, -.034), "aluminio_negro", sin="Z"); M.cuad((.25, -.108, -.0415), (.64, -.108, -.0415), (.64, .108, -.0415), (.25, .108, -.0415), "optica", n=(0, 0, -1))
def placa_luz(M, x0, x1, w, z, m, b=.012):
    """Placa prendida, un poco abombada para que se vea de costado."""
    P = [(x0, -w), (x1, -w), (x1, w), (x0, w)]; k = .9; c = (x0 + x1) / 2; Q = [(c + (x - c) * k, y * k, z - b) for x, y in P]; P = [(x, y, z) for x, y in P]; M.cuad(*Q, m, n=(0, 0, -1)); [M.cuad(P[i], P[(i + 1) % 4], Q[(i + 1) % 4], Q[i], m, n=(P[i][0] + P[(i + 1) % 4][0] - 2 * c, P[i][1] + P[(i + 1) % 4][1], -.2)) for i in range(4)]
def farol(M):
    """Columna de alumbrado de 8 m, de un solo cano que se afina y se dobla sobre la calle."""
    g = "galvanizado"; R, z0 = 1.42, 6.5; A = np.linspace(0, 86, M.k(9, 5, 3, 2)); P = [(0, 0, .01), (0, 0, M.k(2.2, 3, 3, 3))] + [(R * (1 - math.cos(a * RAD)), 0, z0 + R * math.sin(a * RAD)) for a in A] + [(1.56, 0, 7.955)]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(P), axis=0), axis=1))]); M.cano(P, list(.086 - .05 * L / L[-1]), g, 12, tapas=False)
    anclaje(M, .086); tapa_registro(M, .082, .68)
    with M.hasta(1): M.torno([(.038, 0), (.042, .01), (.042, .07), (.038, .08)], g, 10, c=(1.44, 0, 7.945), eje=(1, 0, .07))
    with M.en(**FAROL): led_calle(M); M.eng("luz", (.445, 0, -.05), (0, 0, -1), .4)
    M.col((-.1, -.1, 0), (.1, .1, 6.8)); M.col((-.2, -.2, 0), (.2, .2, .1))
def farol_luz(M):
    with M.en(**FAROL): placa_luz(M, .25, .64, .108, -.0435, "luz_blanca")

FAROL_B = dict(t=(1.42, 0, 6.72), ry=-9)
def farol_b(M):
    """Farol pobre sobre un poste de luz de hormigon: brazo de cano atado con zunchos a 6,7 m, artefacto viejo de vapor de sodio con la tulipa amarillenta
    y, arriba, la misma cruceta que calle_poste, porque los cables pasan de uno al otro."""
    r = lambda z: .15 - .055 * z / 7; M.cil((0, 0, -.3), (0, 0, 8.4), .152 * (1 + .2 * (M.gr - 1)), "hormigon", 14, r1=.084 * M.gr ** .5, tapas="1", cortes=[.12, .5]); cruceta(M, "madera_vieja", .13, M.gr ** .6, 8.4)
    P = curva([(.02, 0, 5.98), (.2, 0, 6.14), (.55, 0, 6.5), (1.0, 0, 6.68), (1.5, 0, 6.735)], M.k(3, 2, 1)); M.cano(P, .027, "galvanizado", 8); M.cano([(.09, 0, 6.42), (.4, 0, 6.37)], .016, "galvanizado", 6, tapas=False)
    with M.hasta(1):
        for z in (6.06, 6.42): M.cil((0, 0, z - .025), (0, 0, z + .025), r(z) + .008, "galvanizado", 14); M.caja((-.03, r(z) - .01, z - .02), (.03, r(z) + .045, z + .02), "galvanizado")
    with M.en(**FAROL_B):
        S = lambda x, w, z0, z1: [(x, -w, z0), (x, w, z0), (x, w * .96, (z0 + z1) / 2), (x, w * .6, z1), (x, -w * .6, z1), (x, -w * .96, (z0 + z1) / 2)]
        if M.nv < 2: M.loft([S(-.02, .045, -.045, .045), S(.12, .07, -.05, .06), S(.24, .125, -.045, .095), S(.46, .135, -.045, .095), S(.62, .1, -.045, .06), S(.68, .055, -.04, .02)], "pintura_gris", tapas=(True, True), liso=40, bd=.6)
        else: M.caja((-.02, -.12 * M.gr * .7, -.05), (.66, .12 * M.gr * .7, .06 * M.gr), "pintura_gris")
        T = lambda x, w, z: [(x, -w, -.045), (x, -w * .72, z), (x, w * .72, z), (x, w, -.045)]; M.loft([T(.2, .07, -.05), T(.26, .112, -.1), T(.46, .12, -.12), T(.59, .08, -.09), T(.62, .05, -.048)], "plastico_viejo_blanco", cerrado=False, liso=50, bd=0) if M.nv < 2 else None
        M.cil((.17, 0, .06), (.17, 0, .125), .036, "plastico_viejo_azul", 9, tapas="1"); M.eng("luz", (.42, 0, -.13), (0, 0, -1), .4)
    with M.hasta(1):   # el cable baja por afuera, dentro de un cano gris; papeles pegados
        M.cano([(.13, .06, 5.95), (.1, .13, 5.7), (0, .152, 5.3), (0, .158, 4.2), (0, .163, 2.9)], .008, "goma", 5, tapas=False); M.cano([(0, .165, 2.95), (0, .172, -.05)], .019, "plastico_gris", 7, tapas=False); [M.cil((0, 0, z - .012), (0, 0, z + .012), r(z) + .004, "acero_oscuro", 14, tapas="") for z in (.5, 2.6, 4.4)]
        for a0, a1, z0, z1, m in ((150, 262, 1.42, 1.74, "papel"), (205, 290, 1.1, 1.36, "plastico_viejo_amarillo"), (20, 95, 1.5, 1.78, "papel")): M.torno([(r(z0) + .006, z0), (r(z1) + .006, z1)], m, 6, ang=(a0, a1), bd=0)
    M.col((-.15, -.15, 0), (.15, .15, 8.4))
def farol_b_luz(M):
    with M.en(**FAROL_B): T = lambda x, w, z: [(x, -w, -.046), (x, -w * .74, z - .003), (x, w * .74, z - .003), (x, w, -.046)]; M.loft([T(.198, .072, -.05), T(.258, .115, -.1), T(.46, .123, -.12), T(.592, .083, -.09), T(.622, .052, -.048)], "luz_calida", cerrado=False, liso=50, bd=0)

def farol_plaza(M):
    """Farola de plaza de hierro fundido, con farol de seis vidrios opalinos."""
    m = "pintura_negra"; M.caja((-.24, -.24, -.25), (.24, .24, .03), "hormigon", sin="z", bd=.5); M.torno([(.185, .03), (.185, .1), (.165, .13), (.155, .36), (.12, .41)], m, 8, arista=20, bd=.7)
    M.torno([(.12, .41), (.06, .8), (.045, 2.5), (.1, 2.87)], m, 8, arista=60) if M.nv > 2 else M.torno([(.12, .41), (.098, .46), (.082, .66), (.1, .69), (.1, .72), (.068, .76), (.056, .82), (.043, 2.42), (.062, 2.45), (.062, 2.49), (.044, 2.53), (.036, 2.76), (.052, 2.8), (.105, 2.865), (.105, 2.88)], m, 12, arista=46, bd=.6)
    with M.hasta(1): M.cil((0, -.25, 2.62), (0, .25, 2.62), .011, m, 6); [M.esfera((0, s * .26, 2.62), .021, m, 8) for s in (-1, 1)]; [M.torno([(r, z - .012), (r + .012, z), (r, z + .012)], m, 12, bd=.8) for r, z in ((.052, 1.1), (.047, 1.9))]
    h = [(.1, 2.885), (.175, 3.27)]; M.torno(h, "plastico_blanco", 6, arista=20, bd=0); r2, z2 = h[1]
    if M.nv < 2: [M.varilla((r0 * math.cos(a), r0 * math.sin(a), z0), (r2 * math.cos(a), r2 * math.sin(a), z2), .009, m, 5) for r0, z0 in h[:1] for a in np.arange(6) * TAU / 6]
    M.torno([(r2 + .002, z2 - .012), (.205, z2 - .006), (.205, z2 + .012), (.17, z2 + .04), (.075, z2 + .135), (.05, z2 + .15), (.05, z2 + .18), (.062, z2 + .19), (.03, z2 + .22), (.026, z2 + .25), (.012, z2 + .28), (0, z2 + .33)], m, 6 if M.nv < 1 else 6, arista=30, bd=.6)
    M.eng("luz", (0, 0, 3.08), (0, 0, -1), .34); M.col((-.19, -.19, 0), (.19, .19, .7)); M.col((-.06, -.06, .7), (.06, .06, 3.5))
def farol_plaza_luz(M): M.torno([(.103, 2.888), (.177, 3.262)], "luz_calida", 6, arista=20, bd=0)

# ================================================================= semaforo
CABEZAL = ((V3(.115, 0, 2.4), .2, False), (V3(.062, -4.3, 5.5), .3, True))   # apoyo de atras, diametro de la lente, si lleva pantalla de contraste
def _visera(M, d, z, L):
    """Visera de chapa doblada: larga arriba, corta a los costados, abierta abajo."""
    n = M.k(10, 6, 4); r = d / 2 + .012; A = np.linspace(-38, 218, n + 1) * RAD; f = lambda a: L * (.42 + .58 * max(0, .5 + .5 * math.sin(a)) ** .8); q = lambda a, e, x: (x, (r + e) * math.cos(a), z + (r + e) * math.sin(a)); m = "plastico_negro"
    M.loft([[q(a, .003, 0) for a in A], [q(a, .003, f(a)) for a in A]], m, cerrado=False, liso=60, bd=.6); M.loft([[q(a, 0, f(a)) for a in A], [q(a, 0, 0) for a in A]], m, cerrado=False, liso=60, bd=0)
    with M.hasta(0): M.loft([[q(a, .003, f(a)) for a in A], [q(a, 0, f(a)) for a in A]], m, cerrado=False, liso=60, bd=1)
def _lente(M, d, z, x, m, n=16): M.torno([(d / 2, 0), (d * .33, d * .07), (0, d * .1)], m, n, c=(x, 0, z), eje=(1, 0, 0), arista=60, bd=0)
def cabezal(M, c, d, pantalla):
    """Tres modulos con su lente apagada; la cara de atras queda en c y las luces miran a +X."""
    w, h, e, m = d * .6, d * 1.2, d * .62, "plastico_negro"
    with M.en(c):
        for i, l in ((1, "pintura_bordo"), (0, "cuero_marron"), (-1, "pintura_musgo")):
            z = i * h; M.caja((0, -w, z - h / 2 + .003), (e, w, z + h / 2 - .003), "pintura_gris_osc", ch=.012, bd=.5); M.torno([(d / 2 + .017, 0), (d / 2 + .013, .008), (d / 2, .008), (d / 2 - .004, -.004)], m, 16, c=(e, 0, z), eje=(1, 0, 0)) if M.nv < 2 else None; _lente(M, d, z, e + .001, l)
            with M.en((e - .002, 0, 0)): _visera(M, d, z, d * .85) if M.nv < 3 else None
        with M.hasta(0): [M.caja((e * .35, s * w - .012, z - .025), (e * .5, s * w + .012, z + .025), "acero") for s in (-1, 1) for z in (-h, 0, h)]
        if pantalla: a, b = w + d * .42, h * 1.5 + d * .4; M.placa((e * .42, 0, 0), CALLE, romo([(-a, -b), (a, -b), (a, b), (-a, b)], d * .16, 2) if M.nv < 2 else sR(2 * a, 2 * b), .006, "pintura_negra", atras="aluminio"); t = d * .1; [M.cuad((e * .42 + .002 * M.gr, y0, z0), (e * .42 + .002 * M.gr, y1, z0), (e * .42 + .002 * M.gr, y1, z1), (e * .42 + .002 * M.gr, y0, z1), "plastico_amarillo", n=CALLE) for y0, z0, y1, z1 in ((-a + d * .16, b - t, a - d * .16, b), (-a + d * .16, -b, a - d * .16, -b + t), (-a, -b + d * .16, -a + t, b - d * .16), (a - t, -b + d * .16, a, b - d * .16))]
def semaforo(M):
    """Columna con mensula sobre la calzada: un cabezal a la altura del peaton y otro en la punta."""
    m = "acero_estructura"; g = M.gr; M.cil((0, 0, .02), (0, 0, 5.95), .108 * g ** .5, m, 14, r1=.082 * g ** .5, tapas="", cortes=[.05, .5]); M.torno([(.082, 5.94), (.09, 5.96), (.07, 6.0), (0, 6.03)], m, 12); anclaje(M, .108, .4, m, .025); tapa_registro(M, .102, .75, (0, 1), .32, .11, m)
    P = curva([(0, -.06, 5.52), (0, -.6, 5.6), (0, -2.2, 5.78), (0, -4.5, 5.86)], M.k(3, 2, 1)); n = len(P); M.cano(P, [.068 - .03 * i / (n - 1) for i in range(n)], m, 10)
    with M.hasta(1): M.cil((0, 0, 5.4), (0, 0, 5.64), .1, m, 14); M.cil((0, -.085, 5.525), (0, -.13, 5.53), .098, m, 12); [M.cil((.075 * math.cos(a), -.13, 5.53 + .075 * math.sin(a)), (.075 * math.cos(a), -.15, 5.53 + .075 * math.sin(a)), .012, "acero_oscuro", 6, tapas="1") for a in np.arange(6) * TAU / 6] if M.nv == 0 else None
    for c, d, p in CABEZAL: cabezal(M, c, d, p)
    for z in (2.12, 2.68): M.caja((.06, -.03, z - .015), (.13, .03, z + .015), m); M.cil((0, 0, z - .02), (0, 0, z + .02), .108, "galvanizado", 14, tapas="01") if M.nv < 2 else None
    for z in (5.62, 5.98): M.caja((-.05, -4.33, z - .02), (.065, -4.27, z + .02), "galvanizado") if M.nv < 2 else None
    M.caja((-.055, -4.34, 5.6), (-.04, -4.26, 6.0), "galvanizado") if M.nv < 2 else None
    M.cano([(0, -4.36, 5.8), (.02, -4.42, 5.7), (.05, -4.4, 5.55), (.07, -4.34, 5.5)], .009, "goma", 5, tapas=False) if M.nv < 1 else None
    with M.hasta(2): M.caja((.09, -.055, 1.02), (.15, .055, 1.24), "plastico_amarillo", ch=.012); M.cil((.15, 0, 1.1), (.162, 0, 1.1), .026, "acero", 12, tapas="1"); M.placa((.1515, 0, 1.18), CALLE, poligono(4, .035, 45), .002, "plastico_negro") if M.nv == 0 else None
    M.col((-.12, -.12, 0), (.12, .12, 6))
def semaforo_luz(i, m):
    def f(M):
        for c, d, _ in CABEZAL:
            with M.en(c): _lente(M, d, i * d * 1.2, d * .62 + .003, m, 16)
    return f

# ================================================================= senales
def poste_senal(M, h=2.5, r=.03):
    M.cil((0, 0, -.2), (0, 0, h), r * M.gr ** .7, "galvanizado", 10, tapas=""); M.torno([(r, h - .012), (r + .004, h - .01), (r + .004, h + .008), (0, h + .014)], "plastico_negro", 8) if M.nv < 2 else None; M.torno([(.11, -.05), (.105, .012), (r + .01, .03)], "hormigon", 10); M.col((-.05, -.05, 0), (.05, .05, h))
def agarres(M, z, x, r=.03):
    """Abrazaderas entre el cano y la chapa."""
    with M.hasta(1): [(M.caja((-r - .004, -r - .006, q - .018), (x, r + .006, q + .018), "galvanizado"), M.cil((-r - .003, 0, q), (-r - .016, 0, q), .008, "acero_oscuro", 6, tapas="1")) for q in z]
def senal_octogonal(texto, ancho):
    def f(M):
        """Octogono rojo de 75 cm con la palabra en relieve; la cara mira a la calle (+X)."""
        zc, x = 2.18, .016 + .03 * M.gr ** .7; poste_senal(M); agarres(M, (zc - .22, zc + .22), x - .002); O = lambda r: poligono(8, r / math.cos(22.5 * RAD), 22.5); M.placa((x, 0, zc), CALLE, O(.375), .003, "pintura_roja", "aluminio", "aluminio"); e = M.k(.0008, .002, .005, .01)
        a, b = O(.362), O(.342)
        with M.en(M=marco_pared((x + e, 0, zc), CALLE)): [M.cuad((*a[i], 0), (*a[(i + 1) % 8], 0), (*b[(i + 1) % 8], 0), (*b[i], 0), BL, n=(0, 0, 1), bd=.2) for i in range(8)]
        q, M.q = M.q, 0 if M.nv < 2 else 1   # de cerca las letras van redondas
        if M.nv < 3: letras(M, texto, (x, 0, zc), CALLE, .24, BL, M.k(.0016, .003, .006), ancho=.6, estirar=ancho, bd=.1); M.q = q
        else: M.q = q; M.cuad((x + e, -.25, zc - .06), (x + e, .25, zc - .06), (x + e, .25, zc + .06), (x + e, -.25, zc + .06), BL, n=CALLE)
        with M.hasta(0): [M.cil((x, 0, zc + s * .315), (x + .003, 0, zc + s * .315), .009, "galvanizado", 6, tapas="1") for s in (-1, 1)]
    return f
def ceda(M):
    """Ceda el paso: triangulo con la punta para abajo."""
    zc, x = 2.12, .016 + .03 * M.gr ** .7; poste_senal(M, 2.52); T = lambda r, q, k: romo([(0, -r), (r * .866, r * .5), (-r * .866, r * .5)], q, k); agarres(M, (zc - .14, zc + .18), x - .002); k = M.k(4, 2, 1, 1); M.placa((x, 0, zc), CALLE, T(.5, .045, k), .003, "pintura_roja", "aluminio", "aluminio")
    with M.en(M=marco_pared((x + M.k(.0008, .002, .005, .01), 0, zc), CALLE)): M._poli(T(.315, .02, k), 0, 1, BL) if M.on else None
    with M.hasta(0): [M.cil((x, 0, zc + q), (x + .003, 0, zc + q), .009, "galvanizado", 6, tapas="1") for q in (-.14, .18)]

# ================================================================= mobiliario de vereda
def pletina(M, P, w, e, m, lado=(0, 1, 0), bd=.5, tapas=(True, True), liso=40):
    """Planchuela doblada que sigue los puntos P; w: ancho a lo largo de 'lado', e: espesor."""
    P = [np.asarray(p, float) for p in P]; l = np.asarray(lado, float); S = []; n = len(P)
    for i in range(n):
        d = _u((_u(P[i] - P[i - 1]) if i else 0) + (_u(P[(i + 1) % n] - P[i]) if i < n - 1 else 0)); k = _u(np.cross(d, l)); g = 1.0
        if 0 < i < n - 1: g = 1 / max(.5, float(_u(P[i] - P[i - 1]) @ d))
        S.append([P[i] - l * w / 2 - k * e / 2 * g, P[i] + l * w / 2 - k * e / 2 * g, P[i] + l * w / 2 + k * e / 2 * g, P[i] - l * w / 2 + k * e / 2 * g])
    M.loft(S, m, liso=liso, tapas=tapas, bd=bd)
def recortar(P, x0, x1, y0, y1):
    """Poligono convexo recortado contra un rectangulo."""
    for k, s, c in ((0, 1, x0), (0, -1, x1), (1, 1, y0), (1, -1, y1)):
        O = []
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]; u, v = (a[k] - c) * s, (b[k] - c) * s
            if u >= 0: O.append(a)
            if u * v < 0: t = u / (u - v); O.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        P = O
        if not P: break
    return P
def franjas(M, p, normal, w, h, paso, ms, e=.001, giro=1, bd=.2):
    """Franjas en diagonal a 45 grados, de borde a borde, sobre una tabla de w x h centrada en p."""
    with M.en(M=marco_pared(p, normal)):
        n = int((w + h) / paso) + 2; x = -(n // 2 + 1) * paso
        for i in range(n + 3): a = x + i * paso; q = recortar([(a, -h / 2), (a + paso, -h / 2), (a + paso + h * giro, h / 2), (a + h * giro, h / 2)], -w / 2, w / 2, -h / 2, h / 2); M._poli(q, e, 1, ms[i % len(ms)], bd=bd) if len(q) > 2 and M.on else None
def banco(M):
    """Banco de plaza de listones con patas de hierro fundido; se sienta uno mirando a +X."""
    m, h, L = "madera", "pintura_negra", .9; A = V3(-.13, 0, .46); r = 1 / math.hypot(.22, 1); d = V3(-.22 * r, 0, r)   # respaldo inclinado
    for y in M.k((-.72, 0, .72), (-.72, 0, .72), (-.72, .72)):
        F = [(.27, y, 0), (.235, y, .1), (.25, y, .28), (.225, y, .4), (.1, y, .415), (-.05, y, .405), (-.135, y, .45), A + d * .2 + (0, y, 0) - (.02, 0, 0), A + d * .42 + (0, y, 0) - (.02, 0, 0)]; pletina(M, F if M.nv < 2 else F[:4:3], .05 * M.gr, .022 * M.gr, h); pletina(M, [(-.06, y, .4), (-.15, y, .25), (-.215, y, .1), (-.265, y, 0)][::(1 if M.nv < 1 else 3)], .05 * M.gr, .024 * M.gr, h)
        with M.hasta(1): pletina(M, [(.255, y, .29), (.1, y, .235), (-.05, y, .235), (-.165, y, .28)], .04, .014, h); [M.caja((x - .045, y - .045, 0), (x + .045, y + .045, .014), h) for x in (.275, -.265)]
        if y: pletina(M, [(.245, y, .4), (.29, y, .52), (.265, y, .625), (.17, y, .65), (0, y, .645), A + d * .235 + (0, y, 0)], .055 * M.gr, .016 * M.gr, h) if M.nv < 2 else None
    n = M.k(5, 5, 1, 1)
    for i in range(n): x = .205 - i * .083 if n > 1 else .04; w, z = (.034, .437 - .012 * math.sin(i / 4 * math.pi)) if n > 1 else (.2, .43); M.caja((x - w, -L, z), (x + w, L, z + .034), m, ch=.006, bd=.4)
    n = M.k(4, 4, 1, 1)
    for i in range(n):
        s = .1 + i * .095 if n > 1 else .24; c = A + d * s; w = .036 if n > 1 else .18; M.extru([(-.016, -w), (.016, -w), (.016, w), (-.016, w)] if M.nv else [(-.016, -w + .006), (-.01, -w), (.01, -w), (.016, -w + .006), (.016, w - .006), (.01, w), (-.01, w), (-.016, w - .006)], c + (0, L, 0), c - (0, L, 0), m, d, liso=0, bd=.35)
    with M.hasta(0):
        for y in (-.72, 0, .72): [M.cil((.205 - i * .083, y, .47 - .012 * math.sin(i / 4 * math.pi)), (.205 - i * .083, y, .4735 - .012 * math.sin(i / 4 * math.pi)), .009, "acero", 6, tapas="1") for i in range(5)]
    M.col((-.27, -.9, 0), (.29, .9, .47)); M.col((-.27, -.9, .47), (-.12, .9, .9))

def rotulo(M, t, p, alto, m, ancho=None, fino=False):
    """Palabra plana en el plano XY del marco: solo la cara de adelante de las letras, centrada en p. fino: con las curvas bien redondas."""
    if not M.on: return
    k = 4 if fino else 1
    if (t, k) not in C._letras: q = Masa(); q.q = 0 if fino else 1; letras(q, t, (0, 0, 0), (0, 0, 1), 1, m)
    P, N, w = C._letras[t, k]; e = alto if ancho is None else min(alto, ancho / w); Q = P[N[:, 2] > .5] * (e, e, 0) + np.asarray(p, float); n = np.broadcast_to((0, 0, 1.), Q.shape); M._add(Q, n, _uvn(Q, n), m, 0)
AFICHES = ("pintura_azul", "pintura_bordo", "pintura_celeste", BL, "plastico_amarillo", "pintura_celeste")
def afiche(M, p, normal, w, h, tipo=0, e=.001):
    """Afiche inventado: 0 concierto de noche, 1 cafe, 2 playa, 3 cuadro de horarios de la parada, 4 pancho y 5 gaseosa (apaisados y sin letras). Las figuras van en anchos de afiche desde su centro."""
    with M.en(M=marco_pared(p, normal)):
        q = lambda x0, y0, x1, y1, m, z=1: M.cuad((x0 * w, y0 * h, z * e), (x1 * w, y0 * h, z * e), (x1 * w, y1 * h, z * e), (x0 * w, y1 * h, z * e), m, n=(0, 0, 1))
        g = lambda P, m, z=2, c=(0, 0): M._poli([(c[0] * w + x * w, c[1] * h + y * w) for x, y in P], z * e, 1, m); o = lambda r, n=20, ry=None: [(x, y * (ry or r) / r) for x, y in poligono(M.k(n, n // 2), r)]; T = lambda t, y, a, m, an=.8, x=0, z=4: rotulo(M, t, (x * w, y * h, z * e), a * h, m, an * w, True) if M.nv < 1 else q(x - an * .36, y - a * .36, x + an * .36, y + a * .3, m, 4)
        q(-.5, -.5, .5, .5, AFICHES[tipo])
        with M.hasta(1):
            L = lambda y, x0, x1, m: q(x0, y, x1, y + .011, m, 4)   # letra chica
            if tipo == 0:
                am = "plastico_amarillo"; g(o(.27, 28), am, 2, (.10, .13)); M._poli([(x * w, y * h) for x, y in ((-.5, -.5), (.5, -.5), (.5, -.13), (.38, -.13), (.38, -.03), (.25, -.03), (.25, -.17), (.12, -.17), (.12, .03), (.06, .03), (.03, .10), (0, .03), (-.06, .03), (-.06, -.11), (-.20, -.11), (-.20, -.04), (-.34, -.04), (-.34, -.15), (-.5, -.15))], 3 * e, 1, "pintura_negra")
                T("JAZZ", .375, .17, "pintura_crema"); T("21 . 22 . 23", -.31, .055, am, .7); [L(y, -.36, x, "pintura_crema") for y, x in ((-.385, .36), (-.415, .22), (-.445, .30))]
                if M.nv < 1: [q(x, y, x + .025, y + .013, am, 4) for x, y in ((-.02, -.02), (.05, -.02), (.05, -.07), (-.02, -.12), (.29, -.07), (.33, -.12), (.29, -.17), (-.29, -.09), (-.25, -.14), (-.13, -.15), (.42, -.18), (.18, -.21), (-.44, -.2))]
            elif tipo == 1:
                c = (0, -.05); g(o(.36, 30), "plastico_amarillo", 2, c); g([(x, y - .175) for x, y in o(.27, 20, .042)], "pintura_bordo", 3, c); ar = [(.17 + r * math.cos(a), -.03 + r * math.sin(a)) for r, A in ((.095, np.linspace(-1.5, 1.5, M.k(8, 5))), (.055, np.linspace(1.5, -1.5, M.k(8, 5)))) for a in A]; g(ar, BL, 3.6, c); g([(-.2, .07), (-.15, -.13), (-.08, -.17), (.08, -.17), (.15, -.13), (.2, .07)], BL, 4, c); g([(x, y + .07) for x, y in o(.2, 20, .046)], "pintura_gris", 5, c); g([(x, y + .068) for x, y in o(.178, 20, .034)], "cuero_marron", 6, c)
                if M.nv < 1:
                    for x in (-.07, .06): S = [(x + .03 * math.sin(k * 1.1), .13 + k * .028) for k in range(6)]; g([(a - .011 * (1 - abs(k - 2.5) / 4), b) for k, (a, b) in enumerate(S)][::-1] + [(a + .011 * (1 - abs(k - 2.5) / 4), b) for k, (a, b) in enumerate(S)], "pintura_gris", 5, c)
                T("CAFE", .37, .15, "pintura_crema"); [L(y, -x, x, "pintura_crema") for y, x in ((-.36, .34), (-.39, .26))]; g(o(.085, 16), "plastico_rojo", 5, (.33, -.27)); T("2x1", -.27, .05, BL, .13, .33, 6); T("ABIERTO", -.44, .045, "plastico_naranja", .5)
            elif tipo == 2:
                g(o(.15, 24), "plastico_amarillo", 2, (-.2, .13)); M._poli([(x * w, y * h) for x, y in ((-.02, -.09), (.5, -.09), (.5, .08), (.38, .035), (.28, .07), (.13, -.02))], 2 * e, 1, "pintura_verde"); q(-.5, -.29, .5, -.085, "pintura_azul", 3); M._poli([(x * w, y * h) for x, y in ((-.5, -.5), (.5, -.5), (.5, -.25), (.1, -.285), (-.22, -.27), (-.5, -.30))], 4 * e, 1, "pintura_arena")
                c = (-.08, -.16); g([(-.02, .02), (-.02, .29), (-.17, .02)], BL, 5, c); g([(0, .02), (.12, .02), (0, .24)], "plastico_naranja", 5, c); g([(-.19, -.005), (-.14, -.055), (.1, -.055), (.16, -.005)], "plastico_rojo", 5, c)
                T("VERANO", .37, .14, BL, .84); q(-.5, -.5, .5, -.40, BL, 5); [q(-.4, y, x, y + .011, "pintura_azul", 6) for y, x in ((-.435, .4), (-.465, .1))]
                if M.nv < 1: [q(x, y, x + a, y + .006, "pintura_celeste", 4) for x, y, a in ((-.44, -.13, .12), (.2, -.15, .16), (-.38, -.21, .1), (.12, -.22, .2), (.36, -.19, .1))]
            elif tipo == 4:
                gi = lambda P: [(x * .966 - y * .259, x * .259 + y * .966) for x, y in P]; cap = lambda a, b, y=0: gi(arco((a - b, y), b, -90, 90, M.k(6, 3)) + arco((b - a, y), b, 90, 270, M.k(6, 3))); g(o(.30, 22), "plastico_rojo", 2); g(cap(.33, .105, .03), "carton", 3); g(cap(.385, .045, .012), "pintura_bordo", 4); g(cap(.32, .072, -.052), "carton", 5)
                S = [(-.29 + k * .0725, .012 + (.024 if k % 2 else -.012)) for k in range(9)]; g(gi([(x, y - .011) for x, y in S] + [(x, y + .011) for x, y in S[::-1]]), "plastico_amarillo", 6)
            elif tipo == 5:
                g(o(.28, 22), BL, 2); g([(-.085, -.24), (.085, -.24), (.12, .09), (-.12, .09)], "plastico_rojo", 3); g([(-.0977, -.12), (.0977, -.12), (.1093, -.01), (-.1093, -.01)], BL, 4); g([(-.137, .09), (.137, .09), (.125, .128), (-.125, .128)], "pintura_gris", 4); g([(.0, .128), (.028, .128), (.072, .28), (.044, .28)], "pintura_azul", 4)
            else:
                q(-.5, .40, .5, .5, "pintura_azul", 2); T("BUS 27", .45, .055, BL, .6); q(-.4, .305, .4, .315, "plastico_rojo", 2); [g(o(.022, 10), "plastico_rojo", 3, (x, .31)) for x in np.linspace(-.4, .4, 6)] if M.nv < 1 else None
                for k in range(M.k(9, 4)): y = .22 - k * .62 / M.k(9, 4); q(-.42, y - .014, -.24, y + .014, "pintura_azul", 2); [q(x, y - .008, x + .11, y + .008, "pintura_gris_osc", 2) for x in ((-.18, -.03, .12, .27) if M.nv < 1 else (-.18, .1))]
def parada(M):
    """Refugio de colectivo de 3,6 m abierto hacia la calle: techo en voladizo, fondo de vidrio, banco y panel de publicidad."""
    g, a, g2 = "pintura_gris_osc", "aluminio", M.gr; X, H = -.6, 2.3; Y = M.k((-1.74, -.58, .58, 1.74), (-1.74, -.58, .58, 1.74), (-1.74, 1.74), (-1.74, 1.74)); w = .035 * M.k(1, 1, 1.3, 2)
    for y in Y:
        M.caja((X - w, y - w, 0), (X + w, y + w, H - .02), g, sin="zZ"); M.caja((X - .07, y - .07, 0), (X + .07, y + .07, .012), g, sin="z") if M.nv < 1 else None
        with M.hasta(1): M.placa((0, y + .014, 0), (0, 1, 0), [(-.7, H + .1), (-.7, H + .07), (-X - .02, H - .2), (-X + .1, H - .2), (-X + .1, H + .02)], .028, g, atras=g)
    f = lambda x: H + .02 + .1 * max(0, (x + .78) / 1.6) ** 1.6; xs = np.linspace(-.8, .85, M.k(7, 4, 2, 2)); S = [[(x, 1.86, f(x)), (x, 1.86, f(x) + .055 * M.k(1, 1, 1.4, 2)), (x, -1.86, f(x) + .055 * M.k(1, 1, 1.4, 2)), (x, -1.86, f(x))] for x in xs]; M.loft(S, "plastico_blanco", tapas=(True, True), liso=30, bd=0, mats=lambda i, j: (g, "plastico_blanco", g, BL)[j])
    with M.hasta(1): z = f(.85); M.caja((.84, -1.87, z - .03), (.875, 1.87, z + .1), g, ch=.008); M.caja((-.83, -1.87, H - .01), (-.8, 1.87, H + .1), g); M.caja((-.25, -1.2, f(-.2) - .035), (-.12, 1.2, f(-.2) + .01), a, sin="Z"); M.cuad((-.235, -1.17, f(-.2) - .036), (-.135, -1.17, f(-.2) - .036), (-.135, 1.17, f(-.2) - .036), (-.235, 1.17, f(-.2) - .036), "optica", n=(0, 0, -1))
    # vidrios con su banda esmerilada, sostenidos por grampas
    for y0, y1 in (((-1.7, -.62), (-.54, .54), (.62, 1.7)) if M.nv < 2 else ((-1.7, 1.7),)):
        M.caja((X - .005, y0, .22), (X + .005, y1, 2.12), "vidrio", sin="yYzZ")
        with M.hasta(1): M.cuad((X + .0065, y0 + .03, 1.36), (X + .0065, y1 - .03, 1.36), (X + .0065, y1 - .03, 1.44), (X + .0065, y0 + .03, 1.44), "vidrio_lechoso", n=CALLE); M.cuad((X - .0065, y0 + .03, 1.36), (X - .0065, y1 - .03, 1.36), (X - .0065, y1 - .03, 1.44), (X - .0065, y0 + .03, 1.44), "vidrio_lechoso", n=VEREDA)
        with M.hasta(0): [M.caja((X - .014, y - .03, z - .03), (X + .014, y + .03, z + .03), a) for y in (y0, y1) for z in (.42, 1.9)]; M.caja((X - .008, y0, .205), (X + .008, y1, .225), a); M.caja((X - .008, y0, 2.115), (X + .008, y1, 2.135), a)
    M.caja((X + .03, 1.735, .22), (.12, 1.745, 2.12), "vidrio", sin="xXzZ") if M.nv < 3 else None; M.caja((.1, 1.705, 0), (.17, 1.775, H - .0), g, sin="zZ") if M.nv < 2 else None
    # panel de publicidad de dos caras
    M.caja((-.56, -1.81, .28), (.56, -1.67, 2.16), g, ch=.012); M.caja((-.3, -1.79, 0), (.3, -1.69, .29), g, sin="zZ")
    for s, t in ((-1, 2), (1, 0)): afiche(M, (0, -1.74 + s * .0705, 1.22), (0, s, 0), 1.0, 1.7, t, .0008 * g2 * g2)
    # banco de listones y poste con la chapa de la parada
    for i in range(M.k(4, 4, 1, 1)): x = -.45 + i * .095; M.caja((x, -1.2, .43), (x + (.082 if M.nv < 2 else .36), 1.15, .462), "madera", ch=.006, bd=.4)
    with M.hasta(1): [(M.caja((-.44, y - .02, .39), (-.08, y + .02, .43), g), M.caja((-.3, y - .03, 0), (-.22, y + .03, .4), g, sin="zZ"), M.caja((-.38, y - .08, 0), (-.14, y + .08, .01), g)) for y in (-.85, .8)]; M.caja((X + .012, .12, 1.0), (X + .035, .5, 1.78), a, ch=.005); afiche(M, (X + .0355, .31, 1.42), CALLE, .33, .66, 3)
    M.caja((.8, 1.35, 2.3), (.83, 1.8, 2.75) if M.nv < 2 else (.86, 1.8, 2.8), "pintura_azul", ch=.004)
    with M.hasta(1):
        for s in (-1, 1):   # pictograma de un colectivo
            with M.en(M=marco_pared((.815 + s * .0155, 1.575, 2.525), (s, 0, 0))): M._poli(romo([(-.12, -.1), (.12, -.1), (.12, .13), (-.12, .13)], .03, 2), .001, 1, BL); M.cuad((-.095, .02, .002), (.095, .02, .002), (.095, .09, .002), (-.095, .09, .002), "pintura_azul", n=(0, 0, 1)); [M.cuad((x - .02, y, .002), (x + .02, y, .002), (x + .02, y + .025, .002), (x - .02, y + .025, .002), "pintura_azul" if y > -.1 else BL, n=(0, 0, 1)) for x in (-.075, .075) for y in (-.07, -.125)]
    M.col((X - .05, -1.8, 0), (X + .05, 1.8, H)); M.col((-.56, -1.81, 0), (.56, -1.67, H)); M.col((-.45, -1.2, 0), (-.07, 1.15, .46)); M.col((-.83, -1.87, H), (.87, 1.87, H + .15))

def hidrante_(M):
    """Hidrante: boca grande a la calle y dos chicas a los costados, con sus tapas y cadenas."""
    a, b = "pintura_roja", "aluminio"; M.torno([(.16, -.06), (.16, .03), (.105, .036), (.1, .06), (.1, .1), (.135, .105), (.135, .13), (.102, .137), (.1, .5), (.122, .52), (.122, .55), (.104, .562), (.098, .62), (.066, .69), (.032, .715), (.03, .73)], a, 18, arista=30, bd=.55); M.cil((0, 0, .73), (0, 0, .775), .023, b, 5, tapas="1", bd=.6)
    with M.hasta(0): [M.cil((.12 * math.cos(t), .12 * math.sin(t), z), (.12 * math.cos(t), .12 * math.sin(t), z + .016), .011, "oxidado", 6, tapas="1") for t in np.arange(8) * TAU / 8 for z in (.13,)]
    for d, r, l in (((1, 0, 0), .078, .1), ((0, 1, 0), .052, .085), ((0, -1, 0), .052, .085)):
        p = V3(0, 0, .41) + V3(*d) * .08; q = lambda x: p + V3(*d) * x; M.cil(p, q(l), r * .85, a, 14, tapas=""); M.torno([(r * .86, l - .012), (r * 1.04, l - .008), (r * 1.04, l + .03), (r * .9, l + .038), (0, l + .042)], b, 14, c=p, eje=d, arista=30, bd=.6); M.cil(q(l + .038), q(l + .068), .018, b, 5, tapas="1", bd=.7) if M.nv < 2 else None
    with M.hasta(0): [M.cano([(.03, s * .1, .36), (.05, s * .125, .3), (.02, s * .16, .345)], .0045, "acero", 4, tapas=False) for s in (1, -1)]; M.calco("oxido_chorreado_0", (-.09, .06, .3), (-1, .6, 0), .22, sep=.012)
    M.col((-.15, -.15, 0), (.17, .15, .77))
def cesto(M):
    """Cesto de vereda de planchuelas verticales con balde adentro, aro de tapa y basura asomando."""
    m = "pintura_verde"; R, r, H = .285, .235, .86; n = M.k(22, 14, 0, 0); f = lambda z: r + (R - r) * (z / H) ** 1.5
    M.torno([(f(z) - .018, z) for z in (.05, .4, H - .02)], "plastico_negro" if n else m, 14, bd=0); M.torno([(r + .012, .03), (r + .012, .075), (r - .02, .075)], m, 16, bd=.7); M.cil((0, 0, 0), (0, 0, .05), .13, "pintura_negra", 10, tapas="")
    for i in range(n):
        a = i * TAU / n; c, s = math.cos(a), math.sin(a); w = .019 * (1 if M.nv < 1 else 1.4); S = [[((f(z) + e) * c - q * s, (f(z) + e) * s + q * c, z) for q, e in ((-w, .006), (w, .006), (w, 0), (-w, 0))] for z in ((.07, .35, .62, H) if M.nv < 1 else (.07, H))]; M.loft(S, m, liso=30, bd=.45)
    M.torno([(R - .06, H), (R + .012, H), (R + .02, H + .012), (R + .02, H + .045), (R + .004, H + .062), (R - .05, H + .075), (R - .085, H + .06), (R - .085, H - .05)], m, 20, arista=40, bd=.6); [M.torno([(f(z) + .007, z - .012), (f(z) + .012, z), (f(z) + .007, z + .012)], m, 18, bd=.6) for z in (.3, .6)] if M.nv < 2 else None
    # bolsa dada vuelta sobre el borde y papeles
    M.torno([(R - .083, H - .06), (R - .083, H + .066), (R - .05, H + .082), (R - .01, H + .07)][::-1], "plastico_negro", 16, arista=60, bd=0) if M.nv < 2 else None; M.cil((0, 0, H - .09), (0, 0, H - .085), R - .085, "hollin", 12, tapas="1")
    with M.hasta(1): M.torno([(0, -.09), (.032, -.09), (.04, .03), (.043, .03), (.043, .036), (0, .042)], ["plastico_rojo"] * 2 + ["plastico_blanco"] * 3, 9, c=(.05, .07, H - .02), eje=(.5, .3, 1)); M.esfera((-.09, .03, H - .06), .065, "papel", 7, (1, .8, .7)); M.esfera((.0, -.11, H - .07), .06, "carton_pintado", 6, (1.1, .8, .6)); M.cil((-.02, -.02, H - .05), (-.13, -.13, H + .02), .03, "pet_verde", 8) if M.nv < 1 else None
    M.col((-.3, -.3, 0), (.3, .3, H + .06))
def bolardo(M):
    """Bolardo de fundicion con aro reflectivo."""
    m = "pintura_negra"; M.torno([(.105, -.05), (.105, .02), (.085, .035), (.08, .11), (.066, .13), (.06, .16), (.055, .78), (.066, .79), (.066, .82), (.058, .83), (.056, .86), (.07, .875), (.074, .905), (.058, .945), (.025, .965), (0, .97)], m, 14, arista=38, bd=.65); M.torno([(.0585, .66), (.0585, .74)], "reflectante", 14, bd=0) if M.nv < 3 else None; M.col((-.07, -.07, 0), (.07, .07, .96))
def buzon_(M):
    """Buzon de correo de techo curvo: boca con tapa rebatible hacia la vereda, puerta de recoleccion hacia la calle."""
    m = "pintura_azul"; w, d, z0, zc = .26, .255, .16, .98; A = [(d * math.cos(a), zc + d * math.sin(a)) for a in np.linspace(0, math.pi, M.k(13, 8, 5, 4))]; P = [(-d, z0), (d, z0)] + A
    with M.en(rx=90): M.losa(P, -w, w, m, tapas="+-", liso=40, bd=.25) if M.nv > 0 else (M.losa(P, -w + .008, w - .008, m, tapas="", liso=40, bd=.2), [M.losa([(x * 1.012, z0 - .004 if z < z0 + .01 else z + (z - zc) * .012 if z > zc else z) for x, z in P], s - .012, s + .012, m, liso=40, bd=.75) for s in (-w + .004, w - .004)])
    [M.caja((sx * .2 - .022, sy * .2 - .022, 0), (sx * .2 + .022, sy * .2 + .022, z0 + .01), m, sin="zZ", bd=.7) for sx in (-1, 1) for sy in (-1, 1)] if M.nv < 2 else M.caja((-.2, -.2, 0), (.2, .2, z0), "pintura_negra", sin="zZ")
    with M.hasta(1):   # boca: tapa curva apenas abierta con manija
        B_ = [((d + .012) * math.cos(a), zc + (d + .012) * math.sin(a)) for a in np.linspace(112 * RAD, 176 * RAD, M.k(6, 3))]
        with M.en(rx=90): M.losa(B_ + [((x) * .955, zc + (z - zc) * .955) for x, z in B_[::-1]], -w + .035, w - .035, m, liso=40, bd=.7)
        M.cano([(-d * .93 - .02, -.12, zc + .02), (-d - .055, -.11, zc + .035), (-d - .055, .11, zc + .035), (-d * .93 - .02, .12, zc + .02)], .009, "acero", 6)
    with M.hasta(0): M.caja((d - .002, -w + .05, z0 + .08), (d + .008, w - .05, zc - .14), m, ch=.004, bd=.7); M.cil((d + .008, w - .1, .58), (d + .018, w - .1, .58), .016, "acero", 8, tapas="1"); [M.cil((d + .004, -w + .052, z - .04), (d + .004, -w + .052, z + .04), .009, m, 6) for z in (.34, .72)]; M.caja((-d - .003, -.12, .6), (-d, .12, .8), "aluminio", bd=.3); M.cuad((-d - .0036, -.105, .615), (-d - .0036, .105, .615), (-d - .0036, .105, .785), (-d - .0036, -.105, .785), "papel", n=VEREDA); [M.cuad((-d - .0042, -.09, z), (-d - .0042, x, z), (-d - .0042, x, z + .012), (-d - .0042, -.09, z + .012), "pintura_negra", n=VEREDA) for z, x in ((.755, .02), (.725, .08), (.7, .07), (.675, .085), (.65, .03))]; M.calco("rasponazo_1", (.0, w + .0125, .5), (0, 1, 0), .16, sep=.001)
    M.col((-d, -w, 0), (d, w, zc + d))
def gabinete(M):
    """Gabinete de vereda (tablero electrico o de telefonos): dos puertas hacia la vereda, rejillas, bisagras y calcomanias viejas."""
    m = "pintura_gris"; x, y, z0, z1 = .21, .6, .1, 1.36; M.caja((-x - .04, -y - .04, -.1), (x + .04, y + .04, z0), "hormigon", sin="z", bd=.5); M.caja((-x, -y, z0), (x, y, z1), m, ch=.012, bd=.4); M.loft([[(-x - .03, -y - .03, z1), (x + .03, -y - .03, z1), (x + .03, y + .03, z1), (-x - .03, y + .03, z1)], [(-x - .03, -y - .03, z1 + .03), (x + .03, -y - .03, z1 + .03), (x + .03, y + .03, z1 + .03), (-x - .03, y + .03, z1 + .03)], [(-.02, -y - .03, z1 + .07), (.02, -y - .03, z1 + .07), (.02, y + .03, z1 + .07), (-.02, y + .03, z1 + .07)]], m, tapas=(True, True), liso=0, bd=.6)
    with M.hasta(1):
        for s in (-1, 1):
            M.caja((-x - .014, s * .012 if s > 0 else -y + .03, z0 + .05), (-x + .002, y - .03 if s > 0 else -.012, z1 - .04), m, ch=.004, bd=.7)
            with M.hasta(0): [M.cil((-x - .012, s * (y - .03), z - .035), (-x - .012, s * (y - .03), z + .035), .009, "acero", 6) for z in (.3, .75, 1.18)]; [M.caja((-x - .02, s * .3 - .16, z), (-x - .013, s * .3 + .16, z + .012), m, sin="X", bd=.5) for z in (.2, .235, .27, 1.13, 1.165, 1.2)]
        M.caja((-x - .03, -.085, .7), (-x - .013, -.045, .86), "acero", ch=.004)
        with M.hasta(0): M.calco("alto_voltaje", (-x - .0145, .31, .86), VEREDA, .17); M.calco("peg_rayo", (-x - .0145, -.35, .62), VEREDA, .1, 12); M.calco("oxido_chorreado_0", (-x - .0145, -.2, .3), VEREDA, .22); M.calco("oxido_0", (x + .0005, .42, .24), CALLE, .16); M.calco("peg_estrella", (x + .0005, -.2, .95), CALLE, .09, -14); M.calco("saltado_1", (x + .0005, -.05, .5), CALLE, .2); M.calco("rasponazo_0", (.02, -y - .0005, .4), (0, -1, 0), .2); [M.caja((x - .001, s * .35 - .13, zz), (x + .006, s * .35 + .13, zz + .012), m, sin="x", bd=.5) for s in (-1, 1) for zz in (1.1, 1.135, 1.17, 1.205)]
    M.col((-x - .03, -y - .03, 0), (x + .03, y + .03, z1 + .07))
def contenedor(M):
    """Contenedor plastico de 1100 litros con cuatro ruedas, nervios y tapa curva; se abre hacia la vereda."""
    m, t = "pintura_verde", "plastico_gris"; q = lambda z, a, b, r=.07: [(x, y, z) for x, y in sRR(2 * a, 2 * b, r, M.k(3, 2, 1, 1))]
    M.loft([q(.22, .36, .5), q(.24, .38, .53), q(.9, .455, .635), q(1.06, .475, .655)], m, tapas=(True, False), liso=50, bd=.15); M.loft([q(1.04, .478, .658), q(1.05, .52, .69), q(1.13, .525, .695), q(1.14, .5, .67)], m, liso=40, bd=.4)
    n = M.k(9, 6, 3, 2); A = np.linspace(0, math.pi, n + 1); S = lambda y: [(-.5 * math.cos(a), y, 1.135 + .24 * math.sin(a) ** .8) for a in A]; Y = (-.68, -.66, .66, .68)   # tapa abovedada
    M.loft([[(x * k, y, 1.135 + (z - 1.135) * k) for x, _, z in S(y)] for y, k in zip(Y, (.94, 1, 1, .94))], t, cerrado=False, liso=60, bd=.2); [M.poli3([(x * .94, s * .68, 1.135 + (z - 1.135) * .94) for x, _, z in S(0)][::s], t, .1) for s in (-1, 1)]
    with M.hasta(1):
        for i in range(-2, 3): y = i * .235; [M.loft([[(s * (a - .01), y - w, z), (s * (a + .016), y - w * .7, z), (s * (a + .016), y + w * .7, z), (s * (a - .01), y + w, z)][::s] for z, a, w in ((.27, .383, .03), (.98, .463, .036))], m, tapas=(True, True), liso=0, bd=.35) for s in (-1, 1)]
        for s in (-1, 1): M.cil((0, s * .69, 1.09), (0, s * .765, 1.09), .026, "acero", 10, tapas="1"); M.torno([(.06, 0), (.055, .02), (.028, .03)], m, 10, c=(0, s * .685, 1.09), eje=(0, s, 0)); M.cano([(-.3, s * .695, 1.1), (-.29, s * .75, 1.1), (.29, s * .75, 1.1), (.3, s * .695, 1.1)], .013, m, 6)
        M.cano([(-.515, -.45, 1.17), (-.565, -.43, 1.185), (-.565, .43, 1.185), (-.515, .45, 1.17)], .013, t, 6)
    if M.nv > 2: M.caja((-.3, -.42, 0), (.3, .42, .24), "plastico_negro", sin="zZ")
    for x in (-.27, .27):
        for s in (-1, 1): y = s * .4; M.cil((x - .03, y - .025, .1), (x - .03, y + .025, .1), .1, "goma", 14) if M.nv < 3 else None; (M.cil((x - .03, y - .027, .1), (x - .03, y + .027, .1), .055, "plastico_gris", 10), [M.placa((x, y + g * .036, .16), (0, g, 0), [(-.05, .07), (g * .03 - .025, -.07), (g * .03 + .025, -.07), (.05, .07)], .004, "galvanizado", atras="galvanizado") for g in (-1, 1)], M.caja((x - .06, y - .05, .222), (x + .06, y + .05, .232), "galvanizado")) if M.nv < 1 else None
    with M.hasta(0): [M.cuad(*[(sx * (.4395 + (z - .75) * .13 + .001), sy * .52 + dy, z) for dy, z in ((-.05, .74), (.05, .74), (.05, .82), (-.05, .82))], "reflectante", n=(sx, 0, 0)) for sx in (-1, 1) for sy in (-1, 1)]; M.calco("negro_chorreado_0", (-.45, -.3, .72), (-1, 0, -.12), .4, sep=.012); M.calco("humedad_1", (.42, .1, .5), (1, 0, -.12), .5, sep=.012)
    M.col((-.5, -.68, 0), (.5, .68, 1.36))

# ================================================================= postes de electricidad
def aislador(M, p, k=1.0, m="azulejo"): M.torno([(.022 * k, 0), (.05 * k, .012), (.052 * k, .035), (.03 * k, .05), (.045 * k, .065), (.045 * k, .085), (.022 * k, .1), (0, .105)], m, 10, c=p, arista=50, bd=0) if M.nv < 2 else M.cil(p, V3(*p) + UP * .1, .04 * M.gr, m, 5, tapas="1")
def cruceta(M, m, y, k, z0):
    """Cabeza de poste: cruceta y tres aisladores (el del medio en la punta) con la garganta donde el simulador cuelga los cables: x = 0 y 0,85 a cada
    lado, a 8,55 m. Abajo, los pasantes de los cables de telefono."""
    M.viga((-1.0, y, 8.355), (1.0, y, 8.355), .09 * k, .115 * k, m, UP, bd=.6); [M.viga((s * .6, y + .05, 8.33), (s * .03, y - .03, 7.78), .008 * M.gr, .038 * M.gr, "oxidado", (0, 1, 0)) for s in (-1, 1)] if M.nv < 3 else None
    for i, x in enumerate((-.85, 0, .85)): q = y if x else 0; M.cil((x, q, z0 if not x else 8.4), (x, q, 8.445), .013, "galvanizado", 6, tapas="") if M.nv < 2 else None; aislador(M, (x, q, 8.44), 1.06); M.eng(f"cable{i}", (x, 0, 8.55))
    with M.hasta(1): [(M.varilla((-.18, 0, z), (.18, 0, z), .008, "galvanizado", 5), [M.caja((s * .16 - .018, -.035, z - .022), (s * .16 + .018, .035, z + .022), "acero_oscuro") for s in (-1, 1)] if M.nv < 1 else None) for z in (6.35, 6.19, 6.03)]
def poste(M):
    """Poste de madera: la linea corre a lo largo de Y, la cruceta va a lo largo de X y el transformador cuelga del lado -Y."""
    m, o, g = "madera_vieja", "oxidado", "galvanizado"; k = M.gr ** .6; H = 8.4; r = lambda z: .15 - .045 * z / H; M.cil((0, 0, -.4), (0, 0, H), .152 * k, m, 12, r1=.105 * k, cortes=[.05, .3, .6], tapas="1"); cruceta(M, m, .145, k, H)
    # transformador con sus aisladores, fusibles y puentes
    y = -.46; M.torno([(0, 0), (.2, 0), (.225, .02), (.225, .84), (.24, .85), (.24, .885), (.13, .94), (0, .95)], "pintura_gris", 16, c=(.02, y, 6.75), bd=.5)
    with M.hasta(1):
        for z in (6.97, 7.45): M.caja((-.05, y + .2, z - .05), (.09, -.08, z + .05), g); M.torno([(r(z) + .005, z - .025), (r(z) + .009, z), (r(z) + .005, z + .025)], g, 12)
        for s in (-1, 1): p = V3(.02 + s * .1, y - .02, 7.67); M.torno([(.026, 0), (.05, .03), (.026, .06), (.05, .09), (.026, .12), (.045, .15), (.014, .2), (0, .21)], "ladrillo_refractario", 9, c=p, bd=0); M.cano([p + (0, 0, .2), p + (s * .03, .05, .4), (.02 + s * .3, -.13, 8.1), (s * .85, .12, 8.47)], .006, "goma", 4, tapas=False)
        M.caja((-.42, .1, 7.92), (.44, .17, 7.99), m); [(M.cil((x, .19, 7.82), (x, .26, 8.1), .022, "ladrillo_refractario", 8), M.varilla((x, .29, 7.8), (x, .32, 8.06), .008, "cobre", 5)) for x in (-.32, .34)]
        M.cano([(.13, .02, 7.2), (.155, .02, 5), (.165, .02, .1)], .02, "plastico_gris", 6, tapas=False); [M.torno([(r(z) + .003, z - .01), (r(z) + .003, z + .01)], "acero_oscuro", 12) for z in (.8, 3.0, 5.2)]
        M.caja((-.05, .1, 5.05), (.08, .2, 5.41), "plastico_negro", ch=.01); M.toro((-.17, -.02, 5.62), .2, .017, "plastico_negro", 14, 5, eje=(1, .15, 0)); M.varilla((-.2, 0, 5.8), (.2, 0, 5.8), .014, g, 5)   # telefonia: caja y rollo de cable
    with M.hasta(0):
        [M.varilla((r(z) * math.cos(a), r(z) * math.sin(a), z), ((r(z) + .13) * math.cos(a), (r(z) + .13) * math.sin(a), z + .01), .009, o, 5) for a, z in ((1.2, 3.1), (4.3, 3.5), (1.2, 3.9), (4.3, 4.3), (1.2, 4.7), (4.3, 5.1))]; M.caja((r(2) - .003, -.05, 1.88), (r(2) + .004, .05, 2.02), "aluminio"); M.numero(417, (r(2) + .0045, 0, 1.95), CALLE, .055, sep=.001); M.calco("peg_rayo", (-.148, 0, 1.7), VEREDA, .14, sep=.008)
        for a, z, w, h, mm in ((185, 1.42, .2, .28, "papel"), (150, 1.2, .15, .2, "plastico_viejo_amarillo"), (20, 1.35, .2, .28, "papel")): da = w / r(z) / 2 / RAD; M.torno([(r(z) + .004, z - h / 2), (r(z) + .004, z + h / 2)], mm, 5, ang=(a - da, a + da), bd=0)
        M.cano([(.0, r(0) + .004, 0), (0, r(4.5) + .006, 4.5), (0, r(7.9) + .006, 7.9)], .005, "cobre", 4, tapas=False)
    M.col((-.15, -.15, 0), (.15, .15, 8.4))
def torre(M):
    """Torre reticulada de alta tension de 32 m; la linea corre a lo largo de Y y los brazos a lo largo de X. De lejos cada barra engorda
    para que la torre siga dibujada contra el cielo."""
    g = "galvanizado"; nv = M.nv; ga, gb = (.11, .16, .24, .42)[nv], (.055, .09, .15, .3)[nv]; ZB = {0: (0, 3.6, 7, 10, 12.7, 15.1, 17.2, 19.1, 21), 1: (0, 5.2, 10, 14, 17.6, 21), 2: (0, 7.6, 14.6, 21), 3: (0, 11.5, 21)}[nv]; ZC = {0: (21, 22.6, 24.2, 25.6, 27, 28.4, 29.8), 1: (21, 24.2, 27, 29.8), 2: (21, 25.4, 29.8), 3: (21, 29.8)}[nv]
    w = lambda z: 2.75 - (2.75 - .72) * (z / 21) ** .92 if z < 21 else .72 - .12 * (z - 21) / 8.8; E = ((-1, -1), (1, -1), (1, 1), (-1, 1)); P = lambda k, z: V3(E[k % 4][0] * w(z), E[k % 4][1] * w(z), z)
    def ele(a, b, s, m=g): M.cil(a, b, s * .62, m, 3, tapas="", bd=.1) if nv else M.extru([(0, 0), (s, 0), (s, s * .14), (s * .14, s * .14), (s * .14, s), (0, s)], a, b, m, (b[0] + 1e-3, b[1], 0) if abs(_u(V3(*b) - V3(*a))[2]) > .8 else UP, False, bd=.1) if s >= .09 else M.extru([(0, 0), (s, 0), (0, s)], a, b, m, (V3(*a) + V3(*b)) * (1, 1, 0) + (0, 0, .01), False, bd=.1)
    Z = list(ZB) + list(ZC[1:])
    for k in range(4):
        [ele(P(k, a), P(k, b), ga * (1 if a < 14 else .8)) for a, b in zip(Z[:-1], Z[1:])]
        for i, (a, b) in enumerate(zip(Z[:-1], Z[1:])):
            p, q, u, v = P(k, a), P(k + 1, a), P(k, b), P(k + 1, b); ele(p, v, gb); ele(q, u, gb) if nv < 3 or a < 21 else None
            if (i % 2 == 1 or b >= 21 or nv + i == 0) and nv < 3: ele(u, v, gb)
            if nv == 0 and a < 14:   # barras secundarias que acortan el pandeo de las patas
                t = w(a) / (w(a) + w(b)); c = p + (v - p) * t; m1, m2 = (p + u) / 2, (q + v) / 2; ele(m1, p + (v - p) * t * .52, gb * .8); ele(m2, q + (u - q) * t * .52, gb * .8); ele(m1, c + (u - c) * .48, gb * .8) if a < 10 else None; ele(m2, c + (v - c) * .48, gb * .8) if a < 10 else None
        M.caja(P(k, 0) - (.45, .45, .5), P(k, 0) + (.45, .45, .28), "hormigon", sin="z", bd=.5) if nv < 3 else None
        if nv == 0: ele((P(k, 7) + P(k + 1, 7)) / 2, (P(k + 1, 7) + P(k + 2, 7)) / 2, gb)
    n = 0
    for z, L in ((21, 3.9), (25.4 if nv > 1 else 25.6, 4.9), (29.8, 3.6)):   # brazos: dos cordones que se juntan en la punta y un tensor
        h = 1.75 if z < 29 else 1.5
        for s in (-1, 1):
            t = V3(s * L, 0, z + .12); a, b = V3(s * w(z), -w(z), z), V3(s * w(z), w(z), z); hz = min(z + h, 31.3); c, d = (V3(s * w(min(hz, 29.8)) * (1 if hz <= 29.8 else .55), y * w(min(hz, 29.8)) * (1 if hz <= 29.8 else .55), hz) for y in (-1, 1)); [ele(q, t, gb * 1.15) for q in ((a, b, c, d) if nv < 2 else (a, b, (c + d) / 2) if nv < 3 else ((a + b) / 2, (c + d) / 2))]
            if nv < 2:
                K = M.k((.33, .66), (.5,)); A = lambda q, f: q + (t - q) * f; f0 = 0
                for i, f in enumerate(K): ele(A(a, f), A(b, f), gb * .8); ele(A(a, f0), A(b, f), gb * .8); ele(A(c, f0), A(a, f), gb * .8); ele(A(d, f0), A(b, f), gb * .8); [ele(A(q, f), A(k, f), gb * .8) for q, k in ((a, c), (b, d)) if nv == 0]; f0 = f
            # cadena de aisladores
            H = 1.75; N = 9; e = t - (0, 0, .1)
            if nv == 0: M.varilla(e, e - (0, 0, H), .018, "acero_oscuro", 4); [M.torno([(.03, -.035), (.135, -.02), (.12, .012), (.035, .035)], "azulejo", 8, c=e - (0, 0, .22 + i * .15), arista=60, bd=0) for i in range(N)]; M.caja(e - (.035, .16, H + .06), e + (.035, .16, -H), "aluminio")
            else: M.cil(e, e - (0, 0, H), (.1, .13, .2)[nv - 1], "azulejo", 5, tapas="")
            M.eng(f"cable{n}", e - (0, 0, H + .03)); n += 1
    for s in ((-1, 1) if nv < 3 else (0,)):   # punta con el cable de guardia
        q = V3(0, 0, 32); [ele(V3(s * w(29.8) if s else x * w(29.8), y * w(29.8), 29.8), q, gb * 1.1) for x, y in (((1, -1), (1, 1)) if s else ((-1, -1), (1, 1)))]
    if nv < 1:   # escalera de pernos, cartel de peligro y corona antitrepado
        [M.varilla(P(1, z), P(1, z) + (.17, 0, 0), .011, g, 4) for z in np.arange(3.6, 20, .8)]; M.caja((-.3, -w(3.6) - .03, 3.35), (.3, -w(3.6) - .02, 3.75), "pintura_amarilla"); M.calco("alto_voltaje", (0, -w(3.6) - .031, 3.55), (0, -1, 0), .34, sep=.004); M.caja((-.3, w(3.6) + .02, 3.35), (.3, w(3.6) + .03, 3.75), "pintura_amarilla"); M.calco("alto_voltaje", (0, w(3.6) + .031, 3.55), (0, 1, 0), .34, sep=.004)
        for k in range(4): p = P(k, 4.6); [M.varilla(p + V3(*(V3(math.cos(a), math.sin(a), 0) * .1)), p + V3(math.cos(a), math.sin(a), 0) * .45 + (0, 0, .12), .008, "oxidado", 3) for a in np.arange(7) * TAU / 7]
    [M.col(P(k, 0) - (.45, .45, 0), P(k, 0) + (.45, .45, 3)) for k in range(4)]

# ================================================================= obra
def cono_(M):
    """Cono vial de 72 cm con dos bandas reflectivas."""
    M.losa(sRR(.38, .38, .05, 2) if M.nv < 2 else sR(.38, .38), 0, .034, "goma" if M.nv < 3 else "plastico_naranja", tapas="+", liso=50); f = lambda z: .14 - .152 * z; M.torno([(.15, .034), (.143, .05)] + [(f(z), z) for z in (.24, .37, .44, .54, .7)] + [(.026, .712), (.018, .7)], ["plastico_naranja", "plastico_naranja", "reflectante", "plastico_naranja", "reflectante", "plastico_naranja", "plastico_naranja", "plastico_naranja"], 16 if M.nv < 2 else 14, arista=50, bd=.3)
    M.calco("polvo_gris", (.12, 0, .14), (1, 0, .15), .13, sep=.004); M.col((-.17, -.17, 0), (.17, .17, .7))
def valla_(M):
    """Valla de obra de 1,8 m a lo largo de Y: dos tablas con franjas reflectivas sobre caballetes en A, balizas y bolsa de arena."""
    g, g2 = "galvanizado", M.gr; T = ((.86, .24), (.48, .24)) if M.nv < 3 else ((.68, .6),)
    for z, h in T:
        M.caja((-.013, -.9, z - h / 2), (.013, .9, z + h / 2), "plastico_blanco", bd=.3); [franjas(M, (s * .013, 0, z), (s, 0, 0), 1.8, h, .15 * M.k(1, 1, 1, 2), ("plastico_naranja", "reflectante"), .001 * g2) for s in (-1, 1)]
    for y in (-.68, .68):
        for s in (-1, 1): M.viga((s * .3, y, 0), (s * .022, y, 1.06), .03 * g2, .03 * g2, g, (0, 1, 0), tapas=M.nv < 1, bd=.6)
        with M.hasta(1): M.viga((-.2, y, .33), (.2, y, .33), .022, .03, g, UP); [M.caja((s * .3 - .035, y - .025, 0), (s * .3 + .035, y + .025, .02), "goma") for s in (-1, 1)]
        M.caja((-.035, y - .055, 1.05), (.035, y + .055, 1.12), "plastico_gris", ch=.008) if M.nv < 2 else None; M.cil((-.028, y, 1.2), (.028, y, 1.2), .085, "plastico_naranja", 14); [M.torno([(.078, 0), (.05, .014), (0, .02)], "plastico_amarillo", 14, c=(s * .028, y, 1.2), eje=(s, 0, 0), arista=60, bd=0) for s in (-1, 1)] if M.nv < 2 else None
    with M.hasta(1): S = [[(x, .68 + w * math.cos(q), max(.004, .055 + h * math.sin(q) * (1 if math.sin(q) > 0 else .8) + .008 * math.cos(3 * q + x * 9))) for q in np.arange(10) * TAU / 10] for x, w, h in ((-.3, .06, .008), (-.27, .085, .03), (-.21, .115, .055), (-.05, .13, .062), (.08, .125, .066), (.2, .115, .056), (.265, .08, .03), (.29, .055, .008))]; M.loft(S, "pintura_arena", tapas=(True, True), liso=70, bd=0)
    M.col((-.15, -.9, 0), (.15, .9, 1.1))
def barrera_(M):
    """Barrera de hormigon tipo New Jersey de 3 m a lo largo de Y, golpeada y con reflectores."""
    P = [(-.3, 0), (.3, 0), (.3, .075), (.17, .3), (.095, .81), (-.095, .81), (-.17, .3), (-.3, .075)]; L = 1.5
    if M.nv < 1: M.loft([[(x * k, y, .4 + (z - .4) * k if z > .05 else z) for x, z in P] for i, (y, k) in enumerate(((L, .94), (L - .03, 1), (.0, 1), (-L + .03, 1), (-L, .94)))], "hormigon", tapas=(True, True), liso=18, bd=.35)
    else: M.extru(P if M.nv < 3 else [P[0], P[1], P[4], P[5]], (0, L, 0), (0, -L, 0), "hormigon", UP, True, 0, 0, .25)
    with M.hasta(1):
        for s in (-1, 1): [M.caja((s * .3 - .055, y - .13, -.001), (s * .3 + .002 * s, y + .13, .055), "hollin") for y in (-.8, .8)]; [M.cuad((s * .138, y - .045, .55), (s * .138, y + .045, .55), (s * .126, y + .045, .63), (s * .126, y - .045, .63), "reflectante", n=(s, 0, .1)) for y in (-1.1, 0, 1.1)]
        [M.cano([(0, y - .1, .8), (0, y - .1, .87), (0, y + .1, .87), (0, y + .1, .8)], .011, "oxidado", 5) for y in (-.75, .75)]; [M.cano([(-.05, s * L * .99, z), (-.05, s * (L + .045), z), (.05, s * (L + .045), z), (.05, s * L * .99, z)], .01, "oxidado", 5) for s in (-1, 1) for z in (.25, .6)]
    with M.hasta(0):
        for s in (-1, 1): M.calco("rasponazo_%d" % (s + 1), (s * .152, .5 * s, .42), (s, 0, .15), .24, 3, sep=.006); M.calco("negro_chorreado_0", (s * .135, -.55, .56), (s, 0, .15), .5, sep=.008); M.calco("oxido_chorreado_1", (s * .13, .98 * s, .58), (s, 0, .15), .32, sep=.008); M.calco("saltado_1", (s * .165, -1.15 * s, .33), (s, 0, .15), .22, sep=.006)
    M.col((-.3, -L, 0), (.3, L, .3)); M.col((-.17, -L, .3), (.17, L, .81))

def andamio(M):
    """Pasarela de obra sobre la vereda: tramo de 3 m a lo largo de Y, 2,4 de ancho y 2,9 de alto. Los largueros y los tablones van de punta a punta y los
    marcos a 75 cm del medio, asi una hilera de tramos queda con un marco cada metro y medio."""
    g, t, k = "galvanizado", "madera_vieja", M.gr; X, L = 1.12, 1.5; YS = (-.75, .75)
    for y in YS:
        for s in (-1, 1):
            M.cil((s * X, y, .05), (s * X, y, 2.36), .027 * k, g, 8, tapas="")
            with M.hasta(1): M.caja((s * X - .16, y - .11, 0), (s * X + .16, y + .11, .035), t); M.caja((s * X - .07, y - .07, .035), (s * X + .07, y + .07, .047), "acero_oscuro"); M.varilla((s * X, y, 1.86), (s * (X - .46), y, 2.33), .018, g); [M.torno([(.03, z - .035), (.041, z - .02), (.041, z + .02), (.03, z + .035)], "acero_oscuro", 8, c=(s * X, y, 0)) for z in ((.55, 1.05, 2.24) if s > 0 else (2.24,))] if M.nv < 1 else None
        M.viga((-X - .06, y, 2.36), (X + .06, y, 2.36), .05 * k, .1, t if M.nv < 3 else g, UP)
    for s in (-1, 1):
        for z in ((.55, 1.05, 2.24) if s > 0 else (2.24,)): M.varilla((s * X, -L, z), (s * X, L, z), .021, g, 7)
        with M.hasta(1): [M.varilla((s * X, y, 1.66), (s * X, y + q * .55, 2.22), .016, g) for y in YS for q in (-1, 1)]
        M.caja((s * 1.2 - .01, -L, 2.36), (s * 1.2 + .01, L, 2.88), "pintura_verde", sin="yY", bd=.35)   # zocalo verde con su remate y sus parantes
        with M.hasta(1): M.caja((s * 1.2 - .035, -L, 2.88), (s * 1.2 + .035, L, 2.905), "madera_verde", sin="yY"); [M.caja((s * 1.165 - .025, y - .02, 2.42), (s * 1.165 + .025, y + .02, 2.88), t, sin="Zz") for y in (-1.12, -.37, .37, 1.12)]
        with M.hasta(0): [M.caja((s * 1.211 - .002, y - .003, 2.36), (s * 1.211 + .002, y + .003, 2.88), "hollin", sin="yYzZ") for y in (-.3, .9)]; [M.cil((s * 1.21, y, z), (s * 1.2145, y, z), .008, "acero", 5, tapas="1") for y in (-1.12, -.37, .37, 1.12) for z in (2.46, 2.8)]
    n = M.k(11, 11, 1, 1); w = 2.36 / n
    for i in range(n): x = -1.18 + i * w; q = .004 * math.sin(i * 5.1); M.caja((x + (.004 if n > 1 else 0), -L, 2.412 + q), (x + w - (.004 if n > 1 else 0), L, 2.452 + q), t, sin="yY", bd=.4)
    with M.hasta(1): M.cano([(.0, -L, 2.385), (0, 0, 2.375), (0, L, 2.385)], .009, "goma", 5, tapas=False); M.caja((-.05, -.09, 2.3), (.05, .09, 2.4), "plastico_gris", ch=.01); M.torno([(.07, 0), (.075, .02), (.055, .06), (0, .075)], "optica", 10, c=(0, 0, 2.3), eje=(0, 0, -1), bd=0)   # tortuga de luz y su cable
    with M.hasta(1): [M.torno([(.0285, z), (.0285, z + .1)], "reflectante" if i % 2 else "plastico_naranja", 8, c=(X, y, 0), bd=0) for y in YS for i, z in enumerate((.62, .72, .82, .92))]
    [M.col((s * X - .05, y - .05, 0), (s * X + .05, y + .05, 2.4)) for s in (-1, 1) for y in YS]; M.col((-1.2, -L, 2.36), (1.2, L, 2.9))

# ================================================================= vereda con vida
def sombrilla(M, p, R, h, n=8, volado=.11, m=("librea", "librea.1")):
    """Sombrilla de n gajos de dos colores, con panza entre varillas y volado en ondas. p: centro a la altura del borde; h: cuanto sube la punta."""
    q = M.k(3, 2, 1, 1); T = M.k((.04, .4, .75, 1), (.04, .6, 1), (.04, 1), (.04, 1)); c = V3(*p)
    def f(i, s, u, b=0.0): a = (i + s) * TAU / n; o = math.sin(math.pi * s); return c + V3(R * u * (1 - .035 * o * u) * math.cos(a), R * u * (1 - .035 * o * u) * math.sin(a), h * (1 - u ** 1.35) - .045 * o * u - b)
    for i in range(n):
        S = np.linspace(0, 1, q + 1); M.tela([[f(i, s, u) for s in S] for u in T], m[i % 2], .003, 60, bd=0)
        if volado and M.nv < 3: M.tela([[f(i, s, 1) for s in S], [f(i, s, 1, volado * (.72 + .28 * math.sin(math.pi * s))) for s in S]], m[i % 2], .003, 60, bd=0)
    M.torno([(.05, h - .03), (.045, h + .012), (.012, h + .03), (.014, h + .07), (0, h + .085)], "plastico_blanco", 8, c=c, bd=0) if M.nv < 2 else None
    with M.hasta(0):
        for i in range(n): a = i * TAU / n; d = V3(math.cos(a), math.sin(a), 0); e = lambda u: c + d * R * u + UP * (h * (1 - u ** 1.35) - .012); M.cano([e(.05), e(.5), e(.98)], .005, "acero", 4, tapas=False); M.varilla(c + UP * (h - .42) + d * .03, e(.48), .004, "acero", 3)
        M.cil(c + UP * (h - .46), c + UP * (h - .39), .032, "plastico_blanco", 8)
def sombrilla_cerrada(M, p, n=8, m=("librea", "librea.1")):
    """La misma, plegada: la tela cae en pliegues alrededor del cano y la ata una cinta. p: borde de abajo de la tela."""
    q = M.k(2, 2, 1, 1); L = [(0, .04, .108), (.09, .042, .122), (.38, .036, .07), (.48, .036, .066), (.80, .036, .09), (1.08, .03, .056), (1.22, .022, .028)]; L = L if M.nv < 1 else [L[i] for i in ((0, 1, 3, 4, 6) if M.nv < 2 else (0, 3, 4, 6))]; c = V3(*p)
    M.loft([[c + V3(e * math.cos(a), e * math.sin(a), z - (.03 if k and z < .2 else 0)) for i in range(n) for k in range(q) for a, e in (((i + k * .55 + z * .5) * TAU / n, ((a_, b_)[k] if q > 1 else (a_ + b_) / 2)),)] for z, a_, b_ in L], m[0], liso=50, tapas=(True, False), bd=0, mats=lambda i, j: m[j // q % 2])
    with M.hasta(1): M.torno([(.066, .41), (.075, .43), (.066, .45)], m[1], 10, c=c, bd=0); M.torno([(.03, 1.21), (.03, 1.235), (.012, 1.25), (.014, 1.29), (0, 1.305)], "plastico_blanco", 8, c=c, bd=0)
def rueda_rayos(M, p, r, g=.02, rayos=14, giro=0.0, aro="aluminio", n=24):
    """Rueda fina de rayos con el eje en X: carritos y bicicletas."""
    with M.en(p, ry=90):
        f, M.fijo = M.fijo, True; n = M.k(n, 16, 10, 8); g *= M.k(1, 1.1, 1.4, 1.9); M.torno([(r - g * 1.7, -g * .55), (r - g * .6, -g), (r, 0), (r - g * .6, g), (r - g * 1.7, g * .55)] if M.nv < 2 else [(r - g * 1.6, -g), (r, 0), (r - g * 1.6, g)], "goma", n, arista=60, bd=0); M.torno([(r - g * 1.6, g * .7), (r - g * 2.3, g * .5), (r - g * 2.3, -g * .5), (r - g * 1.6, -g * .7)] if M.nv < 2 else [(r - g * 1.6, g), (r - g * 1.6, -g)], aro if M.nv < 2 else "goma", n, arista=60, bd=0) if M.nv < 3 else None
        if M.nv < 2: M.cil((0, 0, -.045), (0, 0, .045), .016, "acero", 7); [M.torno([(.03, z - .002), (.03, z + .002)], "acero", 8) for z in (-.03, .03)] if M.nv < 1 else None
        for i in range(M.k(rayos, rayos // 2, 0, 0)): a = giro + i * TAU / rayos * M.k(1, 2); q = a + (.7 if i % 2 else -.7); M.varilla((.026 * math.cos(q), .026 * math.sin(q), .03 * (1 if i % 2 else -1)), ((r - g * 2.2) * math.cos(a), (r - g * 2.2) * math.sin(a), 0), .0016 * M.k(1, 1.6), "acero", 3)
        M.fijo = f
def frasco(M, p, m, h=.17, r=.028, tapa="plastico_blanco"): """Botella de aderezo."""; M.torno([(0, 0), (r, 0), (r, h * .66), (r * .45, h * .78), (r * .4, h * .84)], m, 8, c=p, arista=50, bd=0); M.torno([(r * .5, h * .82), (r * .4, h * .9), (0, h)], tapa, 6, c=p, bd=0)
def puesto(M):
    """Carrito de comida de la calle: los clientes del lado +X, el que vende del otro. Acero, plancha con salchichas, vitrina con panes, sombrilla y garrafa."""
    i, a = "inox_usado", "acero"; M.caja((-.36, -.78, .36), (.36, .78, .90), i, ch=.012, bd=.3); M.caja((-.41, -.83, .90), (.41, .83, .93), i, ch=.008, bd=.4); M.caja((.36, -.73, .42), (.368, .73, .85), "librea", sin="x", bd=.3)
    with M.hasta(1):
        for s in (-1, 1): M.caja((-.31, s * .784 - .004, .42), (.31, s * .784 + .004, .85), "librea", sin="y" if s > 0 else "Y", bd=.3)
        for y, k in ((-.44, 4), (.10, 5)): afiche(M, (.3685, y, .635), CALLE, .5, .33, k)   # corridos: la rueda no tapa ninguno
        M.caja((.41, -.80, .845), (.64, .80, .865), i, ch=.006, bd=.5); [M.viga((.37, y, .66), (.61, y, .845), .012, .025, a, (0, 1, 0)) for y in (-.62, .62)]
    for s in (-1, 1): rueda_rayos(M, (s * .425, .42, .29), .29, .024, 10, aro="pintura_roja", n=22); M.viga((s * .3, -.66, 0), (s * .3, -.66, .37), .035 * M.gr, .035 * M.gr, a, (0, 1, 0)); M.caja((s * .3 - .035, -.695, 0), (s * .3 + .035, -.625, .03), "goma") if M.nv < 1 else None
    with M.hasta(1): M.varilla((-.42, .42, .29), (.42, .42, .29), .013, a); M.cano([(-.27, -.80, .8), (-.27, -1.05, .87), (.27, -1.05, .87), (.27, -.80, .8)], .015, a, 7); [M.caja((-.365, y - .33, .42), (-.36, y + .33, .85), "aluminio_cepillado", sin="X", bd=.4) for y in (-.36, .36)]; [M.cano([(-.365, y, .72), (-.385, y, .72), (-.385, y, .6), (-.365, y, .6)], .006, a, 5) for y in (-.1, .1)] if M.nv < 1 else None
    # vitrina con dos estantes de panes
    F = lambda y: [(-.24, y, .93), (.34, y, .93), (.34, y, 1.0), (.17, y, 1.36), (-.24, y, 1.36)]; A, B_ = F(.12), F(.77)
    with M.hasta(1):
        M.poli3(A, "vidrio"); M.poli3(B_[::-1], "vidrio"); [M.cuad(A[j], B_[j], B_[j + 1], A[j + 1], "vidrio", n=(1, 0, .5)) for j in (1, 2)]; M.caja((-.25, .11, 1.355), (.19, .78, 1.372), i, ch=.004); [M.varilla(p, q, .006, a, 4) for G in (A, B_) for p, q in zip(G[1:], G[2:] + G[:1])]; [M.varilla(A[j], B_[j], .006, a, 4) for j in (2,)]
    M.caja((-.22, .14, 1.13), (.2, .75, 1.138), i) if M.nv < 1 else M.caja((-.2, .16, .93), (.2, .73, 1.3), "carton") if M.nv > 1 else None
    if M.nv < 2:
        for z, xs in ((.965, (-.1, .06, .22)), (1.17, (-.12, .03, .15))):
            for x in xs[::M.k(1, 2)]: [M.torno([(.056, 0), (.047, .032), (0, .052)], ("carton", "arcilla")[(j + int(x * 50)) % 3 == 0], 7, c=(x, .2 + j * .125, z - .027), arista=80, bd=0) for j in range(5)]
    # plancha
    M.caja((-.25, -.72, .93), (.22, -.06, .962), "hierro", ch=.005, bd=.5); M.caja((.225, -.74, .93), (.237, -.04, 1.1), i, bd=.5)
    with M.hasta(1): [M.cil((x - .075, -.66 + j * .075, .977), (x + .075, -.66 + j * .075, .977), .0135, ("arcilla", "pintura_bordo")[j % 3 == 1], 6) for x in (-.13, .08) for j in range(M.k(5, 3))]
    with M.hasta(0): [M.loft([[(x, y + w * .032 * math.cos(q), .964 + .036 * w * max(0, math.sin(q))) for q in np.linspace(0, TAU, 7)[:-1]] for x, w in ((-.2, .4), (-.17, 1), (-.06, 1), (-.03, .4))], "carton", tapas=(True, True), liso=70, bd=0) for y in (-.26, -.18, -.1)]; [M.varilla((.02, -.2 + s * .02, .97), (.2, -.13 + s * .006, 1.0), .004, a, 4) for s in (-1, 1)]
    with M.hasta(1): frasco(M, (.52, -.5, .865), "plastico_rojo"); frasco(M, (.52, -.42, .865), "plastico_amarillo"); frasco(M, (.5, -.33, .865), "plastico_blanco", tapa="plastico_verde"); M.caja((.46, .2, .865), (.56, .34, .97), a, ch=.008); M.caja((.47, .24, .972), (.55, .3, .99), BL); [M.cil((.52, .52 + j * .075, .865), (.52, .52 + j * .075, .985), .031, m, 8, tapas="1") for j, m in enumerate(("plastico_rojo", "pintura_verde", "plastico_naranja"))]
    # sombrilla, garrafa con su manguera y heladerita
    M.cil((-.03, .03, .5), (-.03, .03, 2.52), .019 * M.gr, "aluminio", 8, tapas=""); sombrilla(M, (-.03, .03, 2.13), 1.25, .44)
    M.torno([(.13, 0), (.13, .03), (.145, .05), (.145, .36), (.12, .43), (.05, .47), (.05, .5)], "pintura_naranja", 12, c=(-.05, -.955, 0), bd=.5); M.torno([(.085, .44), (.085, .56)], "pintura_naranja", 10, ang=(20, 340), c=(-.05, -.955, 0)) if M.nv < 1 else None
    with M.hasta(1): M.cil((-.05, -.955, .49), (-.05, -.955, .54), .018, "laton", 6); M.cano([(-.05, -.94, .52), (-.02, -.88, .5), (.02, -.86, .4), (.05, -.78, .45)], .008, "goma_roja", 5, tapas=False)
    M.caja((-.2, .92, 0), (.2, 1.42, .31), "plastico_azul", ch=.015, bd=.4); M.caja((-.215, .905, .31), (.215, 1.435, .37), "plastico_blanco", ch=.015, bd=.4)
    M.col((-.41, -.83, 0), (.64, .83, 1.0)); M.col((-.24, .12, 1), (.34, .77, 1.37)); M.col((-.2, .92, 0), (.2, 1.42, .37))
REV = ("plastico_rojo", "pintura_celeste", "plastico_amarillo", BL, "pintura_azul", "plastico_naranja", "pintura_crema", "pintura_bordo", "plastico_rosa", "pintura_verde", "pintura_negra", "plastico_azul")
def revista(M, p, normal, w, h, i, inc=0.0):
    """Tapa de revista: fondo, titulo y foto como bloques de color."""
    with M.en(M=marco_pared(p, normal)), M.en(rx=-inc):
        q = lambda x0, y0, x1, y1, m, z: M.cuad((x0 * w, y0 * h, z), (x1 * w, y0 * h, z), (x1 * w, y1 * h, z), (x0 * w, y1 * h, z), m, n=(0, 0, 1)); q(-.5, -.5, .5, .5, REV[i * 7 % 12], .004 * M.gr)
        with M.hasta(0): q(-.44, .24, .44, .42, REV[(i * 7 + 3 + i % 3) % 12], .0055); q(-.3 - .1 * (i % 2), -.42, .3 + .1 * (i % 3 > 0), .12, REV[(i * 5 + 6) % 12], .0055)
def toldo(M, x0, z0, x1, z1, y0, y1, n, m=("librea", "librea.1"), volado=.13):
    """Toldo de lona a franjas con volado en ondas."""
    w = (y1 - y0) / n; k = M.k(3, 2, 1, 1)
    for i in range(n):
        S = [y0 + w * (i + s) for s in np.linspace(0, 1, k + 1)]; Q = ((x0, z0), ((x0 + x1) / 2, (z0 + z1) / 2 - .02), (x1, z1)) if M.nv < 2 else ((x0, z0), (x1, z1)); M.tela([[(x, y, z) for y in S] for x, z in Q], m[i % 2], .003, 60, bd=0); M.tela([[(x1, y, z1) for y in S], [(x1 + .01, y, z1 - volado * (.7 + .3 * math.sin(math.pi * (y - S[0]) / w))) for y in S]], m[i % 2], .003, 60, bd=0) if M.nv < 3 else None
    [M.poli3(q, m[0]) for s, y in ((-1, y0), (1, y1)) for q in ([(x0, y, z0), (x1, y, z1), (x0, y, z1)], [(x0, y, z1), (x1, y, z1), (x0, y, z0)])] if M.nv < 2 else None
def flores(M, p, R, h, n, ms=(("flor2", "flor_roja"), ("flor", "pasto_hoja"), ("flor2", "pasto_hoja")), r=.034, domo=.35, dz=.03):
    """Flores de una maceta o de un balde: tarjetas chicas que miran arriba y afuera, a la altura h, mas bajas hacia el borde."""
    if not M.on: return
    g, D = M.rnd, {}; n, r = max(4, n // M.k(1, 2, 4, 6)), r * M.k(1, 1.35, 1.9, 2.4)
    for i in range(n):
        q = math.sqrt((i + .5) / n); a = i * 2.39996 + g.uniform(-.2, .2); d = V3(math.cos(a), math.sin(a), 0); c = V3(*p) + d * R * q + UP * (h * (1 - domo * q * q) + g.uniform(-dz, dz)); k = _u(UP + d * q * 1.1 + V3(g.uniform(-.3, .3), g.uniform(-.3, .3), 0)); x = _u(np.cross(k, (0, 1, .1))) * r * g.uniform(.8, 1.15); y = np.cross(k, x); z, m = ms[i % len(ms)]; u0, v0, u1, v1 = CELDAS["pasto_matas"][z]; P, N, U = D.setdefault(m, ([], [], [])); P.append([c - x - y, c + x - y, c + x + y, c - x + y]); N.append([k] * 4); U.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    um, M.um2 = M.um2, 0; [M._add(np.array(P), np.array(N), np.array(U, float), m, 0) for m, (P, N, U) in D.items()]; M.um2 = um
def kiosco(M):
    """Puesto de diarios, revistas y flores de 2,4 x 1,6 x 2,5 m: mostrador y toldo hacia los clientes (+X), afiche del lado de la calle."""
    m, X, Y = "pintura_verde", .78, 1.2; M.caja((-X - .04, -Y - .04, -.12), (X + .04, Y + .04, .07), "hormigon", sin="z", bd=.5); M.caja((-X, -Y, .07), (-X + .05, Y, 2.26), m, sin="zZ", bd=.3); [M.caja((-X, s * (Y - .025) - .025, .07), (X, s * (Y - .025) + .025, 2.26), m, sin="zZ", bd=.3) for s in (-1, 1)]; M.caja((X - .05, -Y, .07), (X, Y, .93), m, sin="z", bd=.3); M.caja((X - .05, -Y, 2.05), (X, Y, 2.26), m, sin="Z", bd=.3)
    M.caja((X - .34, -Y + .05, .93), (X + .1, Y - .05, .962), "madera", ch=.006, bd=.5); M.caja((-X - .13, -Y - .13, 2.26), (X + .13, Y + .13, 2.40), m, ch=.015, bd=.4); M.loft([[(sx * a, sy * b, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for a, b, z in ((X + .07, Y + .07, 2.40), (.62, 1.04, 2.455), (.2, .62, 2.51))], m, tapas=(False, True), liso=0, bd=.4)
    with M.hasta(1): [M.caja((sx * X - .045, sy * Y - .045, .07), (sx * X + .045, sy * Y + .045, 2.26), m, sin="zZ", bd=.5) for sx in (-1, 1) for sy in (-1, 1)]; M.caja((-X - .136, -Y - .136, 2.315), (X + .136, Y + .136, 2.335), "laton", sin="zZ"); M.caja((-X - .01, -.55, .55), (-X + .002, .55, 2.05), "aluminio", ch=.004); afiche(M, (-X - .0105, 0, 1.3), VEREDA, 1.0, 1.4, 1, .0015); [M.torno([(.03, 2.5), (.045, 2.54), (.03, 2.58), (0, 2.6)], "laton", 8, c=(0, y, 0)) for y in (-.6, .6)]
    # adentro: estantes con revistas y una caja con golosinas
    M.cuad((-X + .3, -Y + .05, .93), (-X + .3, Y - .05, .93), (-X + .3, Y - .05, 2.06), (-X + .3, -Y + .05, 2.06), "pintura_gris_osc", n=CALLE); M.cuad((-X + .3, -Y + .05, 2.05), (X - .05, -Y + .05, 2.05), (X - .05, Y - .05, 2.05), (-X + .3, Y - .05, 2.05), "pintura_crema", n=(0, 0, -1))
    n, w = M.k(8, 8, 4, 4), 2.24
    for j, z in enumerate((1.12, 1.45, 1.78)): [revista(M, (-X + .31, -Y + .08 + w * (i + .5) / n, z), CALLE, w / n * .86, .29, i + j * 5) for i in range(n)]; M.caja((-X + .3, -Y + .05, z - .17), (-X + .34, Y - .05, z - .155), "madera") if M.nv < 1 else None
    with M.hasta(1): [M.caja((.52 + .02 * (i % 2), y, .962), (.7, y + .13, 1.02 + .03 * (i % 3)), REV[(i * 5 + 2) % 12]) for i, y in enumerate((-1.05, -.88, -.71, .42, .6, .78))]; M.caja((-.05, -.18, .96), (.12, .16, 1.12), "plastico_viejo_gris"); M.varilla((X - .02, -Y + .05, 2.03), (X - .02, Y - .05, 2.03), .004, "acero", 4); [revista(M, (X - .015, -.96 + i * .32, 1.885), CALLE, .21, .27, i + 3) for i in range(7)]
    # diarios y revistas afuera: frente bajo el mostrador y los dos costados
    n = M.k(9, 9, 5, 0)
    for j, z in enumerate((.66, .30)): [revista(M, (X + .035, -Y + .14 + 2.12 * (i + .5) / n, z), (1, 0, .25), 2.12 / n * .84, .27, i * 3 + j * 4 + 1) for i in range(n)]; M.caja((X, -Y + .08, z - .165), (X + .075, Y - .08, z - .13), "madera", ch=.004) if M.nv < 2 else None
    n = M.k(5, 5, 3, 0)
    for s in (-1, 1): [revista(M, (-.58 + 1.16 * (i + .5) / n, s * (Y + .03), z), (0, s, .2), 1.16 / n * .84, .27, i * 5 + j * 3 + (s > 0) * 7) for j, z in enumerate((1.72, 1.36, 1.0, .64)) for i in range(n)]; [M.caja((-.6, s * (Y + .03) - .03, z - .165), (.6, s * (Y + .03) + .03, z - .14), "madera") for z in (1.72, 1.36, 1.0, .64)] if M.nv < 2 else None
    toldo(M, X + .01, 2.24, X + .72, 2.06, -Y + .04, Y - .04, 10)
    with M.hasta(1): [M.varilla((X, s * 1.12, 1.8), (X + .70, s * 1.12, 2.05), .009, "acero", 5) for s in (-1, 1)]; M.caja((.1, -.6, 2.02), (.18, .6, 2.05), "optica")
    # baldes de flores a los costados del frente
    for s in (-1, 1):
        for x, y, h in ((1.02, .98, .34), (1.3, 1.06, .28)): M.torno([(.1, 0), (.134, h - .02), (.142, h - .02), (.142, h), (.13, h)], "galvanizado", 12, c=(x, s * y, 0), bd=.6); M.cil((x, s * y, h - .05), (x, s * y, h - .04), .128, "tierra", 8, tapas="1"); follaje(M, (x, s * y, h - .06), "mirto", .36, 9, "hojas_arbusto_claro", .75); flores(M, (x, s * y, h), .15, .27, 16, ((("flor2", "flor_roja"),), (("flor", "pasto_hoja"),), (("flor2", "pasto_hoja"),), (("flor2", "flor_roja"), ("flor2", "pasto_hoja")))[(s > 0) * 2 + (h < .3)], .042)
    M.col((-X, -Y, 0), (X + .05, Y, 2.4))
def silla_bar(M):
    """Silla plegable de bar: listones de madera sobre planchuela negra; se sienta uno mirando a +X, con la cadera en el origen."""
    h, m = "pintura_negra", "madera"; e, w = .009 * M.gr, .024 * M.gr
    for y in (-.19, .19): M.viga((.2, y, 0), (-.13, y, .46), e, w, h, (0, 1, 0)); M.viga((-.13, y, .46), (-.24, y, .86), e, w, h, (0, 1, 0)); M.viga((-.25, y * .92, 0), (.19, y * .92, .44), e, w, h, (0, 1, 0)); M.viga((-.17, y * .92, .435), (.21, y * .92, .435), e, w, h, UP) if M.nv < 1 else None
    with M.hasta(1): [M.varilla((x, -.18, z), (x, .18, z), .007, h, 5) for x, z in ((.135, .09), (-.19, .06))]
    n = M.k(6, 6, 1, 1); q = .4 / n; [M.caja((-.19 + i * q + (.005 if n > 1 else 0), -.2, .445), (-.19 + (i + 1) * q - (.005 if n > 1 else 0), .2, .459), m, ch=.003 if M.nv < 1 else 0, bd=.4) for i in range(n)]
    d = V3(-.265, 0, .964); [M.extru([(-.006, -.034), (.006, -.034), (.006, .034), (-.006, .034)] if M.nv < 2 else [(-.006, -.1), (.006, -.1), (.006, .1), (-.006, .1)], V3(-.212, .2, .775) + d * s, V3(-.212, -.2, .775) + d * s, m, d, liso=0, bd=.4) for s in ((.045, -.05) if M.nv < 2 else (0,))]
def mesa_cafe(M, sombra=False):
    """Mesa redonda de cafe con dos sillas enfrentadas en x = -0,62 y 0,62, como sienta el simulador a la gente. Sombrilla plegada o abierta."""
    h = "pintura_negra"; M.torno([(0, .71), (.34, .71), (.352, .716), (.352, .736), (.345, .742), (0, .742)], ["aluminio"] * 4 + ["madera"], 24, arista=40, bd=.5); M.cil((0, 0, .02), (0, 0, .71), .024 * M.gr, h, 8, tapas="")
    for s in (-1, 1):
        with M.en((s * .62, .02 * s, 0), rz=(4 if s < 0 else 183)): silla_bar(M)
    with M.hasta(1):   # pocillos, servilletas y la carta
        for x, y in ((-.17, .08), (.18, -.07)): M.torno([(.062, .01), (.055, .002), (0, .001)], "azulejo", 10, c=(x, y, .742), bd=0); M.torno([(.02, .004), (.034, .02), (.036, .055), (.031, .055), (.028, .04)], "azulejo", 10, c=(x, y, .742), bd=0); M.cil((x, y, .782), (x, y, .785), .031, "cuero_marron", 8, tapas="1"); M.torno([(.012, -.003), (.018, 0), (.012, .003)], "azulejo", 6, c=(x + .042, y, .772), eje=(0, 1, 0), bd=0) if M.nv < 1 else None
        M.caja((-.05, .13, .742), (.05, .2, .82), "acero", ch=.006); M.caja((-.04, .14, .822), (.04, .19, .835), BL); [M.cuad((-.02, -.2 + s * .035, .742), (.12, -.2 + s * .035, .742), (.12, -.2, .9), (-.02, -.2, .9), "pintura_bordo" if s < 0 else "pintura_crema", n=(0, s, .2), doble=True) for s in (-1, 1)]
    M.cil((0, 0, .06), (0, 0, 2.5 if sombra else 2.44), .02 * M.gr, "aluminio", 8, tapas=""); M.torno([(.25, 0), (.25, .05), (.22, .07), (.05, .08), (.04, .3), (.028, .3)], "hormigon", 16, bd=.5); sombrilla(M, (0, 0, 2.12), 1.02, .38, 8, .1) if sombra else sombrilla_cerrada(M, (0, 0, 1.2))
    M.col((-.35, -.35, .7), (.35, .35, .75)); [M.col((s * .62 - .2, -.2, 0), (s * .62 + .2, .2, .46)) for s in (-1, 1)]
def mesa_cafe_s(M): mesa_cafe(M, True)
BANDERA = V3(.062, 0, 8.02)   # medio del borde que va contra el mastil
def mastil(M):
    """Mastil de aluminio de 9 m con bola dorada, driza y cornamusa. La bandera cuelga del enganche 'bandera'."""
    k = M.gr ** .7; M.torno([(.42, -.2), (.42, .1), (.39, .14), (.14, .16)], "hormigon", 16, arista=30, bd=.5); M.torno([(.13, .16), (.13, .18), (.085, .2), (.078, .3)], "aluminio", 14, bd=.5); M.cil((0, 0, .16), (0, 0, 8.93), .07 * k, "aluminio", 14, r1=.034 * k, tapas="1", cortes=[.03, .5]); M.esfera((0, 0, 9.02), .085 * M.gr ** .5, "laton", 12)
    with M.hasta(1): M.torno([(.045, 8.86), (.055, 8.88), (.055, 8.92), (.03, 8.94)], "aluminio", 10); M.cil((.05, -.012, 8.88), (.05, .012, 8.88), .025, "acero", 8); [M.cano([(.055 + d, 0, 8.88), (.066 + d * .3, 0, 5), (.082 + d * .3, 0, 1.3)], .0045, "nylon_blanco", 4, tapas=False) for d in (0, .02)]; M.cano([(.07, 0, 1.2), (.105, 0, 1.22), (.105, 0, 1.38), (.07, 0, 1.4)], .009, "aluminio", 5)
    with M.hasta(0): M.toro((.095, 0, 1.3), .05, .008, "nylon_blanco", 10, 4, eje=(1, .2, 0)); [M.cil((.27 * math.cos(a), .27 * math.sin(a), .14), (.27 * math.cos(a), .27 * math.sin(a), .165), .016, "acero", 6, tapas="1") for a in np.arange(4) * TAU / 4 + .5]
    M.eng("bandera", BANDERA); M.col((-.08, -.08, 0), (.08, .08, 9)); M.col((-.42, -.42, 0), (.42, .42, .15))
def mastil_bandera(M):
    """Bandera de 2,4 x 1,5 m en el plano XZ, con su propio origen en el medio del borde del mastil. u: 0 en el mastil, 1 en la punta; v: 0 abajo, 1 arriba.
    Se lee al derecho desde -Y; de una sola cara, porque el material ya se ve de los dos lados."""
    nx, nz = M.k((24, 12), (12, 6), (6, 3), (3, 2)); u, v = np.meshgrid(np.arange(nx + 1) / nx, np.arange(nz + 1) / nz, indexing="ij"); G, W = np.stack([u * 2.4, u * 0, (v - .5) * 1.5], -1), np.stack([u, v], -1); Q = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, A.shape[-1]); P = Q(G); M._add(P, np.broadcast_to((0, -1., 0), P.shape), Q(W), "nylon_librea", 0)
def bolsas(M):
    """Seis bolsas de basura atadas, una blanca, y un par de cajas de carton desarmadas."""
    def bolsa(x, y, r, h, m, f, inc=(0, 0), z=0.0):
        n = M.k(11, 8, 6, 5); Z = M.k((0, .06, .25, .5, .72, .88, .96), (0, .1, .45, .8, .96), (0, .3, .75, 1), (0, .4, 1)); R_ = lambda q: (.62 + .42 * math.sin(min(1, q * 1.5 + .12) * math.pi * .62)) if q < .7 else (.62 + .42) * max(.13, 1 - ((q - .7) / .27) ** 1.5 * .87) * .98; S = []
        for q in Z: S.append([(x + r * R_(q) * (1 + .13 * math.sin(3 * a + f + q * 4) + .07 * math.sin(7 * a + f * 2 - q * 6)) * math.cos(a) + inc[0] * q, y + r * R_(q) * (1 + .11 * math.sin(2 * a + f * 3) + .08 * math.sin(6 * a + f - q * 7)) * math.sin(a) + inc[1] * q, z + h * q * (1 + .05 * math.sin(3 * a + f))) for a in np.arange(n) * TAU / n])
        M.loft(S, m, liso=75, tapas=(False, True), bd=0)
        if M.nv < 2: c = V3(x + inc[0], y + inc[1], z + h * .95); M.torno([(r * .13, -.02), (r * .10, .01), (r * .15, .03)], m, 6, c=c, bd=0); [M.tela([[c + V3(d * .02, -.02, .02), c + V3(d * .02, .02, .02)], [c + V3(d * .07, -.045 * (1 + .3 * d), .10), c + V3(d * .07, .04, .085)]], m, .002, bd=0) for d in (-1, 1)] if M.nv < 1 else None
    N = "plastico_negro"; bolsa(-.30, -.22, .30, .52, N, .3, (.05, .05)); bolsa(.22, -.33, .27, .46, N, 1.7, (-.04, .06)); bolsa(.30, .22, .29, .50, N, 2.9, (-.06, -.03)); bolsa(-.26, .32, .26, .42, "plastico_viejo_blanco", 4.1, (.05, -.05)); bolsa(.0, .02, .27, .44, N, 5.2, (.02, -.05), .34); bolsa(.02, .62, .22, .36, N, .9, (-.02, -.08))
    with M.hasta(2):
        with M.en((-.52, .18, .02), rz=14, ry=-72): M.caja((0, -.22, 0), (.52, .22, .035), "carton", ch=0, bd=.3); M.caja((.02, -.2, .037), (.45, .19, .062), "carton", bd=.3) if M.nv < 1 else None
        with M.en((.52, -.12, 0), rz=-20): M.caja((-.14, -.17, 0), (.14, .17, .2), "carton", sin="Z", bd=.3); M.cuad((-.13, -.16, .1), (.13, -.16, .1), (.13, .16, .1), (-.13, .16, .1), "papel", n=UP); [M.cuad((s * .14, -.17, .2), (s * .14, .17, .2), (s * .22, .17, .26), (s * .22, -.17, .26), "carton", n=UP, doble=True) for s in (-1, 1)] if M.nv < 2 else None
    M.col((-.5, -.5, 0), (.5, .7, .5))

def gira(p, eje, g):
    """Matriz que gira g grados alrededor de un eje que pasa por p."""
    p, e = V3(*p), _u(V3(*eje)); a = g * RAD; K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K; F = np.eye(4); F[:3, :3] = R; F[:3, 3] = p - R @ p; return F
BICI = dict(A=(0, -.525, .335), F=(0, .525, .335), P=(0, -.10, .285), D=(0, -.275, .80), E=(0, .285, .845), H=(0, .325, .715))   # ejes de atras y de adelante, pedalier, cano de asiento, cabeza arriba y abajo
def bici(M, m, pedal=60.0, giro=0.0, canasto=False):
    """Bicicleta urbana: +Y adelante, origen en el piso en el medio entre ejes. pedal: altura en grados del pie derecho, que va adelante; giro: del manubrio."""
    a, g, n = "aluminio", "acero", "plastico_negro"; A, F, P, D, E, H = (V3(*BICI[k]) for k in "AFPDEH"); r = A[2]; ej = _u(E - H); rueda_rayos(M, A, r, .02, 18, 10)
    M.cano([P, D + (0, .0, .02)], .0155, m, 8, tapas=False); M.cano([P, H + (0, -.004, .02)], .019, m, 8, tapas=False); M.cano([D - (0, 0, .035), E - ej * .03], .0155, m, 8, tapas=False); M.cano([H - ej * .015, E + ej * .015], .021, m, 9)
    with M.hasta(2): [(M.cano([P + (s * .032, -.03, 0), A + (s * .06, 0, 0)], .0095, m, 6, tapas=False), M.cano([D + (s * .014, 0, -.045), A + (s * .06, 0, 0)], .008, m, 6, tapas=False)) for s in (-1, 1)]
    q = _u(D - P); S = D + q * .115; M.cano([D - q * .02, S], .013, a, 7, tapas=False); S = S + (0, -.02, .03); M.loft([[S + V3(w * math.cos(t), y, h * math.sin(t) * (1 if math.sin(t) > 0 else .7)) for t in np.arange(M.k(10, 6, 4, 4)) * TAU / M.k(10, 6, 4, 4)] for y, w, h in ((-.125, .035, .018), (-.10, .078, .032), (-.03, .082, .033), (.05, .036, .026), (.13, .018, .016))[::-M.k(1, 1, 2)]], "cuero_negro", tapas=(True, True), liso=70, bd=0)
    # plato, cadena, palancas y pedales
    with M.hasta(1):
        M.cil(P - (.05, 0, 0), P + (.05, 0, 0), .02, g, 8); M.torno([(.055, .037), (.09, .037), (.09, .041), (.055, .041)], g, 20, c=(0, P[1], P[2]), eje=(1, 0, 0), bd=0); M.torno([(0, .036), (.038, .036), (.038, .044), (0, .044)], g, 10, c=(0, A[1], A[2]), eje=(1, 0, 0), bd=0); [M.varilla(P + (.039, 0, s * .088), A + (.039, 0, s * .036), .0042, "acero_oscuro", 4) for s in (-1, 1)]; [M.viga(P + (.041, .058 * math.cos(b), .058 * math.sin(b)), P + (.041, 0, 0), .004, .014, g) for b in np.arange(5) * TAU / 5] if M.nv < 1 else None
        for s in (1, -1): b = (pedal if s > 0 else pedal + 180) * RAD; K = P + V3(s * .068, .17 * math.cos(b), .17 * math.sin(b)); M.viga(P + (s * .055, 0, 0), K, .013, .022, a, (1, 0, 0)); M.caja(K + (s * .055 - .045, -.045, -.01), K + (s * .055 + .045, .045, .01), n, ch=.003 if M.nv < 1 else 0)
    guarda = lambda c, a0, a1: M.tela([[c + V3(x, (r + .016 - abs(x) * .25) * math.cos(b * RAD), (r + .016 - abs(x) * .25) * math.sin(b * RAD)) for x in (.026, 0, -.026)] for b in np.linspace(a0, a1, M.k(9, 6))], n, .0025, 60, bd=0) if M.nv < 2 else None
    guarda(A, 55, 190)
    with M.hasta(0): [M.varilla(A + (s * .062, 0, .0), A + (s * .06, -.03, .385), .0045, g, 4) for s in (-1, 1)]; [M.varilla(D + (x, -.02, -.055 + .0), A + (x * 1.0, -.16, .385), .005, g, 4) for x in (-.055, 0, .055)]; M.caja(A + (-.03, -.375, .06), A + (.03, -.362, .1), "plastico_rojo")
    with M.en(M=gira(H, ej, giro)):   # todo lo que dobla con el manubrio
        rueda_rayos(M, F, r, .02, 18, 25); guarda(F, 20, 165); G = H - ej * .03
        for s in (-1, 1): M.cano([G + (0, 0, 0), G + (s * .045, 0, -.01), G + (s * .052, .03, -.16), F + (s * .055, 0, 0)] if M.nv < 2 else [G, F + (s * .045, 0, 0)], .0115, m, 7, tapas=False)
        T = E + ej * .16; M.cano([E, T], .0135, a, 7, tapas=False); T = T + (0, .055, .008); M.cano([E + ej * .15, T], .014, a, 7)
        M.cano([T + V3(s * x, y, z) for s, L in ((-1, ((.31, -.115, .03), (.2, -.045, .035), (.09, 0, .008))), (1, ((.09, 0, .008), (.2, -.045, .035), (.31, -.115, .03)))) for x, y, z in L], .0115, a, 7)
        for s in (-1, 1):
            u = T + V3(s * .215, -.055, .034); v = T + V3(s * .325, -.125, .029); M.cano([u, v], .0165, "goma", 7)
            with M.hasta(0): M.varilla(u + V3(-s * .02, .015, -.005), v + V3(-s * .03, .055, -.02), .0045, g, 4); M.cano([u + V3(-s * .02, .02, 0), T + V3(s * .06, .09, .03), E + (s * .01, .06, 0), E + (0, -.05, -.02)], .0028, n, 4, tapas=False)
        with M.hasta(1): M.torno([(0, -.03), (.024, -.02), (.028, .02), (.02, .024)], n, 9, c=H + ej * .1 + (0, .06, 0), eje=(0, 1, -.1), bd=0); M.cil(H + ej * .1 + (0, .078, 0), H + ej * .1 + (0, .085, 0), .021, "optica", 9, tapas="1")
        if canasto and M.nv < 3:
            c = T + V3(0, .045, -.2); X, Y, Z = .18, .25, .215; W = [(-X * .85, .02, 0), (X * .85, .02, 0), (X * .85, Y * .9, 0), (-X * .85, Y * .9, 0)]; V = [(-X, 0, Z), (X, 0, Z), (X, Y, Z), (-X, Y, Z)]; W, V = [c + V3(*q) for q in W], [c + V3(*q) for q in V]; [M.cuad(W[i], W[(i + 1) % 4], V[(i + 1) % 4], V[i], "rejilla", n=((0, -1, 0), (1, 0, 0), (0, 1, 0), (-1, 0, 0))[i]) for i in range(4)]; M.cuad(*W, "rejilla", n=UP); M.cano([*V, V[0]], .005, g, 4, tapas=False)
def bici_atada(M):
    """Bicicleta atada a un soporte en U, a lo largo de X."""
    g = "galvanizado"; y = -.10; M.cano([(-.36, y, -.05), (-.36, y, .55), (-.27, y, .74), (-.12, y, .8), (.12, y, .8), (.27, y, .74), (.36, y, .55), (.36, y, -.05)] if M.nv < 2 else [(-.36, y, 0), (-.36, y, .78), (.36, y, .78), (.36, y, 0)], .024, g, 9, tapas=False); [M.torno([(.07, 0), (.07, .008), (.026, .012)], g, 10, c=(x, y, 0)) for x in (-.36, .36)] if M.nv < 2 else None
    with M.en((.02, .05, 0), rz=-90):
        with M.en(ry=4.5): bici(M, "librea", 38, -26, True)
    with M.hasta(1): M.cano([(-.02, -.12, .52), (.07, -.14, .46), (.16, -.06, .47), (.17, .06, .55), (.1, .1, .62), (-.02, .06, .63), (-.06, -.06, .58), (-.02, -.12, .52)], .010, "plastico_azul", 6, tapas=False); M.caja((-.05, -.155, .49), (.02, -.115, .55), "acero_oscuro", ch=.004)
    M.col((-.86, -.12, 0), (.88, .16, .85))
def parquimetro(M):
    """Parquimetro de pago: pantalla, botones y ranuras del lado de la vereda (-X), panel solar y chapa con la P arriba."""
    c, g = "pintura_gris_osc", "acero"; k = M.gr ** .5; M.caja((-.17, -.18, -.1), (.17, .18, .03), "hormigon", sin="z"); M.caja((-.12, -.14, .03), (.12, .14, 1.12), c, ch=.018 if M.nv < 2 else 0, bd=.5)
    with M.en(rx=90): M.losa([(-.155, 1.12), (.14, 1.12), (.14, 1.60), (-.02, 1.60), (-.155, 1.30)], -.165, .165, "pintura_azul", bd=.5)
    M.cil((.06, 0, 1.6), (.06, 0, 1.98), .02 * k, g, 8, tapas="1"); M.caja((.05 - .006 * k, -.13, 1.72), (.07 + .006 * k, .13, 1.98), "pintura_azul", ch=.004 if M.nv < 1 else 0)
    with M.hasta(1):
        for s, x in ((1, .0765), (-1, .0435)): texto_chapa(M, (x, 0, 1.85), (s, 0, 0), "P", .2, BL)
        n = _u(V3(-.30, 0, .135)); p = V3(-.0875, 0, 1.45)
        with M.en(M=marco_pared(p, n)): M.caja((-.14, -.12, -.01), (.14, .14, .003), "aluminio_negro", sin="z"); M.cuad((-.115, .0, .0035), (.115, .0, .0035), (.115, .12, .0035), (-.115, .12, .0035), "pantalla", n=(0, 0, 1)); [M.cil((x, y, .003), (x, y, .009), .014, m, 8, tapas="1") for x, y, m in ((-.1, -.03, "plastico_verde"), (-.06, -.03, "plastico_blanco"), (-.02, -.03, "plastico_blanco"), (-.1, -.075, "plastico_rojo"), (-.06, -.075, "plastico_blanco"), (-.02, -.075, "plastico_blanco"))]; M.caja((.03, -.045, .003), (.12, -.03, .008), g); M.caja((.06, -.095, .003), (.068, -.06, .008), g)
        M.caja((-.123, -.1, .68), (-.119, .1, .84), "hollin"); M.cuad((-.14, -.09, .70), (-.14, .09, .70), (-.121, .09, .83), (-.121, -.09, .83), "vidrio", n=VEREDA); M.caja((-.124, -.12, .12), (-.119, .12, .6), c, ch=.002); M.cil((-.124, .09, .4), (-.13, .09, .4), .012, g, 8, tapas="1"); M.caja((-.1235, -.09, .92), (-.12, .09, 1.06), BL, sin="X")
        with M.en((.05, 0, 1.62), ry=12): M.caja((-.14, -.16, 0), (.12, .16, .018), "aluminio"); M.caja((-.13, -.15, .018), (.11, .15, .0195), "vidrio_oscuro", sin="z")
    M.col((-.15, -.16, 0), (.14, .16, 1.6))
def bola_hojas(M, c, R, n=26, m="hojas_arbusto"):
    """Arbusto recortado en bola: carozo con la textura de hojas y tarjetas que le rompen el contorno."""
    if not M.on: return
    c, R, k = V3(*c), V3(*R), M.k(4, 3, 2, 2); u0, v0, u1, v1 = CELDAS["hojas_arbusto"]["bola"]; g = np.linspace(-1, 1, k + 1); P, N, U = [], [], []
    for e in range(6):
        a, b = np.meshgrid(np.tan(g * TAU / 8), np.tan(g * TAU / 8), indexing="ij"); s = np.ones_like(a) * (1 if e % 2 else -1); q = np.stack([(s, a, b), (b, s, a), (a, b, s)][e // 2], -1); q /= np.linalg.norm(q, axis=-1, keepdims=True); f = q * R * (1 + .035 * np.sin(q[..., :1] * 9 + 2 * q[..., 1:2]) * np.cos(q[..., 2:] * 8)); no = _uu(q / R); I = np.stack(np.meshgrid(np.linspace(.17, .83, k + 1), np.linspace(.22, .8, k + 1), indexing="ij"), -1); I = np.stack([u0 + (u1 - u0) * I[..., 0], v0 + (v1 - v0) * I[..., 1]], -1); A = lambda G: np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:], G[:-1, 1:]], 2).reshape(-1, 4, G.shape[-1]); Q, V, W = A(f + c), A(no), A(I); o = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]); d = (o * V[:, 0]).sum(1) < 0; Q[d], V[d], W[d] = Q[d][:, ::-1], V[d][:, ::-1], W[d][:, ::-1]; P.append(Q); N.append(V); U.append(W)
    n = n // M.k(1, 2, 4, 99); T = M.k(1, 1.25, 1.6); X, Y, Z = [], [], []
    for i in range(n):
        z = 1 - 1.62 * (i + .5) / n; a = i * 2.39996; d = V3(math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z); p = c + d * R * .97; k_ = _u(d + V3(*(M.rnd.uniform(-.55, .55) for _ in range(3)))); x = _u(np.cross(k_, UP if abs(k_[2]) < .9 else CALLE)); g_ = M.rnd.uniform(-.5, .5); y = np.cross(k_, x); x, y = x * math.cos(g_) + y * math.sin(g_), y * math.cos(g_) - x * math.sin(g_); h = R.mean() * .56 * T * M.rnd.uniform(.85, 1.15); X.append([p - x * h - y * h, p + x * h - y * h, p + x * h + y * h, p - x * h + y * h]); Y.append([_u(d + k_ * .4)] * 4); Z.append([(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    um, M.um2 = M.um2, 0; M._add(np.concatenate(P + ([np.array(X)] if n else [])), np.concatenate(N + ([np.array(Y)] if n else [])), np.concatenate(U + ([np.array(Z, float)] if n else [])), m, 0); M.um2 = um
def macetero(M):
    """Maceta grande de hormigon con un arbusto recortado en bola y flores al pie."""
    h = "hormigon_claro"; sq = lambda a, z: [(x * a, y * a, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; cr = lambda a, z, b=.03: [(x * a - (x * b if i else 0), y * a - (0 if i else y * b), z) for x, y, o in ((-1, -1, (0, 1)), (1, -1, (1, 0)), (1, 1, (0, 1)), (-1, 1, (1, 0))) for i in o]
    M.loft([(cr if M.nv < 2 else sq)(a, z) for a, z in ((.39, 0), (.41, .02), (.455, .47), (.495, .48), (.50, .5), (.50, .57), (.49, .585), (.44, .585), (.44, .53))[::M.k(1, 1, 2)]], h, liso=0, bd=.5); M.cuad(*sq(.45, .54), "tierra", n=UP)
    M.cil((0, 0, .5), (0, 0, .8), .03, "corteza", 6, tapas="") if M.nv < 2 else None; bola_hojas(M, (0, 0, 1.0), (.41, .41, .42), 30)
    with M.hasta(2):
        for i, (x, y) in enumerate(((-.29, -.29), (.29, -.29), (.29, .29), (-.29, .29), (0, -.35), (.35, 0), (0, .35), (-.35, 0))): follaje(M, (x, y, .53), "mirto", .2, M.k(5, 5, 3), "hojas_arbusto_claro", 1.0) if M.nv < 2 else None; flores(M, (x, y, .56), .13, .12, 11, ((("flor2", "flor_roja"), ("flor2", "flor_roja"), ("flor", "pasto_hoja")), (("flor2", "pasto_hoja"), ("flor", "pasto_hoja"), ("flor2", "pasto_hoja")))[i % 2], .034, .3)
    M.col((-.5, -.5, 0), (.5, .5, .58)); M.col((-.3, -.3, .58), (.3, .3, 1.4))
TOTEM = (.6, 2.0, 1.5, .1535)   # media pantalla, alto, centro y a cuanto del medio
def cabina_info(M):
    """Totem de informacion de 2,75 m con una pantalla de 1,2 x 2 m hacia +Y y otra hacia -Y (la malla __pantalla, siempre dibujada)."""
    n, a = "aluminio_negro", "aluminio"; w, h, z, y = TOTEM; M.caja((-.78, -.26, -.15), (.78, .26, .05), "hormigon_claro", sin="z", ch=.01 if M.nv < 1 else 0); M.caja((-.70, -.135, .05), (.70, .135, 2.68), n, ch=.012 if M.nv < 2 else 0, bd=.3)
    for s in (-1, 1): M.caja((-.68, s * .143 - .008, .42), (.68, s * .143 + .008, 2.6), "vidrio_oscuro", sin="y" if s > 0 else "Y", bd=0)
    for s in (-1, 1): M.caja((s * .715 - .022, -.158, .05), (s * .715 + .022, .158, 2.70), a, ch=.008 if M.nv < 2 else 0, bd=.4)
    M.caja((-.737, -.158, 2.68), (.737, .158, 2.75), a, ch=.01 if M.nv < 2 else 0, bd=.4)
    with M.hasta(1):
        for s in (-1, 1): M.caja((-.69, s * .14 - .006, .10), (.69, s * .14 + .006, .38), "librea", bd=.4)
    with M.hasta(0):
        for s in (-1, 1): [M.caja((-.3 + i * .05, s * .1465 - .001, .16), (-.27 + i * .05, s * .1465 + .001, .3), "hollin") for i in range(13)]; M.cil((0, s * .151, 2.555), (0, s * .154, 2.555), .012, "optica", 10, tapas="1"); M.cil((.45, s * .146, .25), (.45, s * .15, .25), .014, "acero", 8, tapas="1")
        M.cil((.5, 0, 2.75), (.5, 0, 2.86), .012, "plastico_negro", 6, tapas="1"); M.caja((-.45, -.09, 2.75), (-.2, .09, 2.79), "plastico_gris", ch=.01)
    M.col((-.74, -.16, 0), (.74, .16, 2.75))
def cabina_info_pantalla(M):
    w, h, z, y = TOTEM; [M.cuad((s * w, s * y, z - h / 2), (-s * w, s * y, z - h / 2), (-s * w, s * y, z + h / 2), (s * w, s * y, z + h / 2), "pantalla", uv=[(0, 0), (1, 0), (1, 1), (0, 1)], n=(0, s, 0), bd=0) for s in (1, -1)]
LETRERO = (.42, .095, (2.90, 2.69))   # medio largo, medio alto y altura de las dos chapas
def letrero_calle(M):
    """Nombres de las dos calles de la esquina, en blanco: la chapa de arriba a lo largo de X (se lee desde +Y y -Y) y la de abajo a lo largo de Y."""
    g = "galvanizado"; k = M.gr ** .7; w, h, Z = LETRERO; M.cil((0, 0, -.3), (0, 0, 2.60), .03 * k, g, 10, tapas="1"); M.cil((0, 0, .0), (0, 0, .03), .055, "hormigon", 8, tapas="1") if M.nv < 2 else None
    for z, rz in zip(Z, (0, 90)):
        with M.en((0, 0, z), rz=rz), M.en(rx=90):   # aca X es el largo, Y el alto y Z la cara
            q = [(-w, -h), (w, -h), (w, h), (-w, h)]; M.losa(romo(q, .022, 2) if M.nv < 1 else q, -.003 * k, .003 * k, "pintura_verde", "aluminio", bd=.4); f = lambda e: [(x - math.copysign(e, x), y - math.copysign(e, y)) for x, y in q]
            with M.hasta(1): [M._poli(romo(f(.010), .016, 2), s * (.003 * k + .0006), s, BL, [romo(f(.018), .010, 2)]) for s in (-1, 1)]
    with M.hasta(1): M.caja((-.05, -.012, Z[1] - h - .05), (.05, .012, Z[1] - h + .02), "acero_oscuro", ch=.003); M.caja((-.012, -.05, Z[1] - h - .05), (.012, .05, Z[1] - h + .02), "acero_oscuro"); M.caja((-.05, -.010, Z[1] + h - .015), (.05, .010, Z[0] - h + .015), "acero_oscuro"); M.caja((-.010, -.05, Z[1] + h - .015), (.010, .05, Z[0] - h + .015), "acero_oscuro"); M.torno([(.031, 1.2), (.034, 1.21), (.034, 1.24), (.031, 1.25)], "acero", 10)
    M.col((-.04, -.04, 0), (.04, .04, 3)); M.col((-w, -.02, Z[0] - h), (w, .02, Z[0] + h)); M.col((-.02, -w, Z[1] - h), (.02, w, Z[1] + h))

# ================================================================= aeropuerto
def pista_luz(M):
    """Baliza elevada de borde de pista: base, cuello fusible, columna amarilla y campana de vidrio."""
    M.torno([(.14, -.03), (.14, .012), (.1, .02), (.03, .03), (.024, .06), (.019, .075), (.019, .085), (.026, .1), (.024, .19), (.055, .205), (.066, .215), (.066, .24), (.056, .245)], ["acero_estructura"] * 4 + ["aluminio"] * 3 + ["pintura_amarilla"] * 5, 14, arista=35, bd=.5); M.torno([(.056, .245), (.057, .285), (.048, .325), (.026, .347), (0, .352)], "optica", 14, arista=60, bd=0)
    M.cano([(.024, 0, .16), (.05, .01, .12), (.05, .02, .02)], .006, "goma", 5, tapas=False) if M.nv < 1 else None; [M.cil((.115 * math.cos(a), .115 * math.sin(a), .012), (.115 * math.cos(a), .115 * math.sin(a), .024), .009, "acero", 6, tapas="1") for a in np.arange(6) * TAU / 6] if M.nv < 1 else None; M.eng("luz", (0, 0, .295), UP, .1)
def pista_luz_luz(M): M.torno([(.058, .25), (.059, .286), (.05, .327), (.027, .35), (0, .355)], "luz_blanca", 14 if M.nv < 1 else 10, arista=60, bd=0)
PAPI = (-.27, 0, .27)
def pista_papi(M):
    """Caja de luces de aproximacion: tres proyectores que miran a +X, sobre patas fusibles."""
    m = "plastico_naranja"; z0, z1 = .3, .58; M.caja((-.42, -.46, z0), (.4, .46, z1), m, ch=.015, bd=.3); M.caja((-.46, -.49, z1 - .005), (.5, .49, z1 + .022), m, ch=.008, bd=.4); M.caja((.401, -.42, z0 + .035), (.408, .42, z1 - .035), "pintura_negra", sin="x")
    for y in PAPI: M.torno([(.088, 0), (.088, .03), (.074, .034), (.072, .012)], "aluminio", 16, c=(.402, y, .44), eje=(1, 0, 0), bd=.4) if M.nv < 2 else None; M.torno([(.074, .014), (.04, .022), (0, .025)], "optica", 16, c=(.402, y, .44), eje=(1, 0, 0), arista=60, bd=0)
    for x, y in ((-.33, -.38), (-.33, .38), (.32, -.38), (.32, .38)): M.cil((x, y, .02), (x, y, z0), .02 * M.gr ** .5, "aluminio", 8, tapas=""); (M.torno([(.026, .06), (.017, .075), (.026, .09)], "pintura_amarilla", 8, c=(x, y, 0)), M.cil((x, y, 0), (x, y, .015), .07, "acero_estructura", 10, tapas="1"), M.cil((x, y, z0 - .03), (x, y, z0 - .005), .035, "acero", 6)) if M.nv < 1 else None
    M.caja((-.6, -.62, -.1), (.55, .62, .006), "hormigon", sin="z")
    with M.hasta(0): M.cano([(-.3, .1, z0), (-.3, .12, .12), (-.4, .2, .02)], .014, "goma", 6, tapas=False); M.calco("precaucion", (-.05, -.4605, .44), (0, -1, 0), .1); [M.caja((-.425, y - .03, .41), (-.415, y + .03, .47), "acero", ch=.003) for y in (-.3, .3)]
    M.col((-.46, -.49, 0), (.5, .49, .6))
def pista_papi_luz(m):
    def f(M): [M.torno([(.073, .016), (.04, .0245), (0, .0275)], m, 16, c=(.402, y, .44), eje=(1, 0, 0), arista=60, bd=0) for y in PAPI]
    return f
def pista_manga(M):
    """Manga de viento de 3 m, cinco anillos naranja y blanco, inflada hacia +X en su mastil de 6 m."""
    M.caja((-.3, -.3, -.2), (.3, .3, .03), "hormigon", sin="z"); g = M.gr; z = 5.62; M.cil((0, 0, .03), (0, 0, 5.95), .055 * g ** .7, BL, 12, r1=.038 * g ** .7, tapas="1"); [M.cil((0, 0, a), (0, 0, a + .95), .0565 - .0029 * a, "plastico_naranja", 12, r1=.0535 - .0029 * a, tapas="") for a in (.8, 2.7, 4.6)] if M.nv < 3 else None; anclaje(M, .055, .24, "galvanizado", .045) if M.nv < 1 else None
    with M.hasta(1): M.cil((0, 0, 5.25), (0, 0, 6.0), .05, "acero", 10); [M.varilla((.04, 0, q), (.3, 0, z + .3 * s), .009, "acero", 5) for s, q in ((1, 5.93), (-1, 5.3))]; [M.varilla((.04, 0, z), (.3, s * .3, z), .009, "acero", 5) for s in (-1, 1)]; M.toro((.3, 0, z), .3, .01, "acero", 18, 5, eje=(1, 0, 0)); M.torno([(.04, 6.0), (.04, 6.03), (.036, 6.09), (.02, 6.12), (0, 6.125)], "plastico_rojo", 10)
    n = M.k(18, 12, 8, 6); X = np.linspace(0, 2.9, M.k(16, 11, 6, 6)); S, SI = [], []
    for i, x in enumerate(X):
        t = x / 2.9; r = .3 - .13 * t; c = V3(.3 + x * (1 - .02 * t), .02 * math.sin(3 * t), z - .22 * t ** 2.2); f = lambda a, e: c + V3(0, (r + e + .012 * t * math.sin(3 * a + 5 * t)) * math.cos(a), (r + e + .012 * t * math.sin(2 * a + 9 * t)) * math.sin(a)); A = np.arange(n) * TAU / n; S.append([f(a, 0) for a in A]); SI.append([f(a, -.004) for a in A[::-1]])
    mm = lambda i, j: "nylon_naranja" if int((X[i] + X[i + 1]) / 2 / .581) % 2 == 0 else "nylon_blanco"; M.loft(S, "nylon_naranja", liso=70, mats=mm, bd=0); M.loft(SI, "nylon_naranja", liso=70, mats=mm, bd=0)
    M.col((-.06, -.06, 0), (.06, .06, 5.9))
def pista_cartel(M):
    """Cartel bajo de calle de rodaje, de dos caras: un tercio negro con filete amarillo y el resto amarillo con una flecha. Sin letras."""
    a, n = "pintura_amarilla", "pintura_negra"; w, h, zc, x = 1.0, .36, .62, .11; M.caja((-x, -w, zc - h), (x, w, zc + h), "aluminio", ch=.02, bd=.4)
    for s in (-1, 1):
        M.caja((s * (x - .001), -w + .035, zc - h + .035), (s * (x + .004), w - .035, zc + h - .035), a, sin="x" if s > 0 else "X", bd=.1)
        with M.en(M=marco_pared((s * (x + .004), 0, zc), (s, 0, 0))):
            e = .001 * M.gr * M.gr; q = lambda x0, y0, x1, y1, m, k=1: M.cuad((x0, y0, e * k), (x1, y0, e * k), (x1, y1, e * k), (x0, y1, e * k), m, n=(0, 0, 1)); q(-.94, -.305, -.32, .305, n)
            if M.nv < 3: [q(*c, a, 2) for c in ((-.9, -.27, -.36, -.24), (-.9, .24, -.36, .27), (-.9, -.24, -.87, .24), (-.39, -.24, -.36, .24))]
            M._poli([(-.1, -.055), (.42, -.055), (.42, -.2), (.74, 0), (.42, .2), (.42, .055), (-.1, .055)], e, 1, n) if M.on else None
    for y in (-.72, 0, .72): M.cil((0, y, .02), (0, y, zc - h), .03 * M.gr ** .5, "pintura_amarilla", 8, tapas=""); (M.torno([(.04, .07), (.026, .09), (.04, .11)], "aluminio", 8, c=(0, y, 0)), M.cil((0, y, 0), (0, y, .018), .09, "acero_estructura", 10, tapas="1")) if M.nv < 1 else None
    M.caja((-.25, -1.05, -.1), (.25, 1.05, .005), "hormigon", sin="z"); M.col((-x, -w, 0), (x, w, zc + h))

# ================================================================= vehiculos: ruedas
def rueda(M):
    """Rueda de auto de 64 cm: cubierta con canales, llanta de aleacion de cinco rayos dobles, disco de freno y pinza. Cara de afuera a +X."""
    R, w, r = .32, .1, .208; n = M.k(30, 24, 16, 10); M.fijo = True
    with M.en(ry=90):   # se arma con el eje en Z
        if M.nv > 2: M.torno([(R * .97, -w), (R, -w * .3), (R, w * .3), (R * .97, w), (r, w * .8)], "goma", n, arista=40, bd=0); M.torno([(r, w * .8), (0, w * .7)], "aluminio", n, bd=0); return
        cub = [(r, -w * .86), (r + .03, -w * .98), (R * .9, -w), (R * .975, -w * .86), (R, -w * .66)]; ca = M.k([(R, -.034), (R - .009, -.031), (R - .009, -.023), (R, -.02), (R, .02), (R - .009, .023), (R - .009, .031), (R, .034)], []); M.torno((cub if M.nv < 2 else [cub[0], cub[2], cub[4]]) + ca + [(a, -b) for a, b in (cub if M.nv < 2 else [cub[0], cub[2], cub[4]])[::-1]], "goma", n, arista=40, bd=0)
        M.torno([(r + .004, w * .84), (r - .004, w * .9), (r - .014, w * .82), (r - .022, w * .55), (r - .03, -w * .7)], "aluminio", n, arista=40, bd=.2); M.torno([(0, -w * .62), (r, -w * .62)], "hollin", n, bd=0); M.torno([(r, -w * .8), (r * .6, -w * .72), (0, -w * .72)][::-1], "hollin", M.k(16, 10), bd=0)
        if M.nv > 1: M.torno([(r * .9, w * .5), (r * .3, w * .5), (0, w * .64)], "aluminio", n, arista=60, bd=0); [M.cuad(*[((r * q) * math.cos(a + d), (r * q) * math.sin(a + d), w * .54) for q, d in ((.42, -.2), (.86, -.3), (.86, .3), (.42, .2))], "hollin", n=UP) for a in np.arange(5) * TAU / 5 + TAU / 10]; return
        M.torno([(.142, -.008), (.142, .004), (.06, .004)], "acero", M.k(24, 14), arista=30, bd=0); M.torno([(.07, 0), (.068, .03), (0, .03)], "hierro", 10, bd=0) if M.nv < 1 else None
        with M.hasta(0): M.losa([(r_ * math.cos(a), r_ * math.sin(a)) for r_, a in ((.09, 2.2), (.155, 2.1), (.163, 2.35), (.163, 2.75), (.155, 3.0), (.09, 2.9))], -.03, .03, "pintura_gris_osc", bd=0)
        for i in range(5):
            for s in (-1, 1):   # dos brazos por rayo que nacen juntos en la maza y se abren hacia el aro
                S = []
                for q, d, an, z, h in ((.05, .16, .017, w * .52, .03), (.105, .13, .0125, w * .62, .026), (r - .02, .175, .0135, w * .74, .018)) if M.nv < 1 else ((.05, .16, .018, w * .52, .03), (r - .02, .175, .015, w * .74, .02)):
                    a = i * TAU / 5 + s * d; c, e = V3(math.cos(a), math.sin(a), 0), V3(-math.sin(a), math.cos(a), 0); S.append([c * q - e * an + UP * (z - h), c * q - e * an * .8 + UP * z, c * q + e * an * .8 + UP * z, c * q + e * an + UP * (z - h)])
                M.loft([k[::-1] for k in S], "aluminio", cerrado=False, liso=25, bd=.2)
        M.torno([(.066, .02), (.064, w * .5), (.05, w * .58), (.034, w * .56), (.03, w * .62), (0, w * .65)], ["aluminio"] * 3 + ["aluminio_negro"] * 2, M.k(15, 8), arista=30, bd=.2); [M.cil((.047 * math.cos(a), .047 * math.sin(a), w * .5), (.047 * math.cos(a), .047 * math.sin(a), w * .6), .007, "acero_oscuro", 6, tapas="1") for a in np.arange(5) * TAU / 5 + .6] if M.nv < 1 else None; M.cil((r - .013, 0, w * .7), (r - .022, 0, w * .98), .003, "goma", 5) if M.nv < 1 else None
def rueda_g(M):
    """Rueda de omnibus y camion de 96 cm: llanta de chapa blanca con ventanas, diez tuercas y maza."""
    R, w, r = .48, .14, .295; n = M.k(34, 26, 16, 10); M.fijo = True
    with M.en(ry=90):
        if M.nv > 2: M.torno([(R * .97, -w), (R, -w * .3), (R, w * .3), (R * .97, w), (r, w * .8)], "goma", n, arista=40, bd=0); M.torno([(r, w * .8), (.12, w * .15), (0, w * .4)], "pintura_vieja", n, bd=0); return
        cub = [(r, -w * .88), (r + .03, -w * .98), (R * .88, -w), (R * .96, -w * .9), (R, -w * .72)]; cub = cub if M.nv < 2 else cub[::2]; ca = [(R + d, a * .05 + b) for a in (-1, 0, 1) for b, d in ((-.007, 0), (-.005, -.013), (.005, -.013), (.007, 0))] if M.nv < 1 else []; M.torno(cub + ca + [(a, -b) for a, b in cub[::-1]], "goma", n, arista=40, bd=0); M.torno([(0, -w * .6), (r, -w * .6)], "hollin", M.k(16, 12, 8), bd=0)
        m = "pintura_vieja"; M.torno([(r + .006, w * .86), (r - .004, w * .94), (r - .016, w * .84), (r - .03, w * .3), (r - .05, w * .08), (.2, w * .02), (.15, w * .12), (.1, w * .12)] if M.nv < 2 else [(r, w * .8), (r - .04, w * .1), (.12, w * .1), (0, w * .3)], m, n, arista=35, bd=.5)
        if M.nv > 1: M.torno([(.13, w * .12), (.1, w * .55), (0, w * .6)], "pintura_gris_osc", 8, bd=.2); return
        [M._poli([(.218 * math.cos(a) + .02 * math.cos(q), .218 * math.sin(a) + .02 * math.sin(q)) for q in np.arange(M.k(9, 6)) * TAU / M.k(9, 6)], w * .06, 1, "hollin") for a in np.arange(8) * TAU / 8]; [M.cil((.128 * math.cos(a), .128 * math.sin(a), w * .1), (.128 * math.cos(a), .128 * math.sin(a), w * .32), .013, "acero", 6, tapas="1", bd=.4) for a in np.arange(10) * TAU / 10] if M.nv < 1 else None
        M.torno([(.098, w * .1), (.092, w * .5), (.08, w * .6), (.045, w * .62), (.04, w * .72), (0, w * .74)], "pintura_gris_osc", M.k(18, 10), arista=30, bd=.4)

# ================================================================= vehiculos: carroceria
class Casco:
    """Carroceria de chapa suave. Se parte de una jaula de control con forma de caja sobre caja (cuerpo y cabina) y Blender la subdivide hasta
    la superficie limite: de ahi salen los cuatro niveles con las mismas normales, sin uniones en T, y la malla fina donde se apoyan por
    rayos las juntas, las opticas y las molduras.
      i columnas (0 en el medio, nx en el costado), j estaciones de adelante hacia atras, k filas de abajo hacia arriba; la cintura es kb
      y la cabina va de la estacion c0 a la c1.
      lado(j, k) -> (x, y, z) del costado; centro(j, k) -> (y, z) de la linea media; mat(cara, a, b) -> material de cada celda o None (hueco),
      con cara L costado (j, k), F frente y T cola (i, k), A capot y tapa (i, j), R techo (i, j); pliegue(p, q) -> dureza de cada arista."""
    NIV = 4
    def __init__(s, nx, J, kb, K, c0, c1, lado, centro, mat_, pliegue=None, fx=None, exp=2.2, vueltas=7):
        fx = fx or [i / nx for i in range(nx + 1)]; V, ix, F, Q = [], {}, [], []
        def v(i, j, k):
            q = (i, j, k)
            if q not in ix:
                a = abs(i); x, y, z = lado(j, k)
                if a < nx: cy, cz = centro(j, k); f = fx[a]; w = f ** exp; x, y, z = f * x, cy + (y - cy) * w, cz + (z - cz) * w
                ix[q] = len(V); V.append((math.copysign(x, i) if i else 0.0, y, z))
            return ix[q]
        def cara(c, a, b, q, inv, cl): m = mat_(c, a, b); F.append([v(*p) for p in (q[::-1] if inv else q)]); Q.append((m, inv, cl, q))
        for k in range(K):
            for j in range(J):
                if k < kb or c0 <= j < c1:
                    for s_ in (1, -1): cara("L", j, k, [(s_ * nx, j, k), (s_ * nx, j + 1, k), (s_ * nx, j + 1, k + 1), (s_ * nx, j, k + 1)], s_ > 0, ("j", j, "k", k))
            for i in range(-nx, nx): a = i if i >= 0 else -i - 1; [cara(c, a, k, [(i, j, k), (i + 1, j, k), (i + 1, j, k + 1), (i, j, k + 1)], c == "F", ("i", a, "k", k)) for c, j in (("F", 0 if k < kb else c0), ("T", J if k < kb else c1))]
        for j in range(J):
            for i in range(-nx, nx): a = i if i >= 0 else -i - 1; t = c0 <= j < c1; h = K if t else kb; cara("R" if t else "A", a, j, [(i, j, h), (i + 1, j, h), (i + 1, j + 1, h), (i, j + 1, h)], True, ("i", a, "j", j))
        ok = [n for n, q in enumerate(Q) if q[0]]; F = [F[n] for n in ok]; Q = [Q[n] for n in ok]; us = sorted({p for f in F for p in f}); re = {p: n for n, p in enumerate(us)}; F = [[re[p] for p in f] for f in F]; inv = {n: q for q, n in ix.items()}; keys = [inv[p] for p in us]; D = np.array([V[p] for p in us]); s.Q = Q; n = 1 << s.NIV
        me = bpy.data.meshes.new("jaula"); me.from_pydata(D.tolist(), [], F); me.polygons.foreach_set("use_smooth", np.ones(len(F), bool)); U = []
        for f, (m, iv, cl, q) in enumerate(Q): e = [(0, 0), (1, 0), (1, 1), (0, 1)]; U += [(2 * f + a, b) for a, b in (e[::-1] if iv else e)]
        me.uv_layers.new(name="UV").data.foreach_set("uv", np.array(U, np.float32).ravel()); cr = me.attributes.new("crease_edge", "FLOAT", "EDGE"); ab = lambda p: (abs(p[0]), p[1], p[2]); an = {}
        for f in F:   # una celda angosta al lado de una larga se plegaria sobre si misma: ese borde se endurece segun la proporcion
            for a in range(4): p, q = f[a], f[(a + 1) % 4]; an.setdefault((min(p, q), max(p, q)), []).append(np.linalg.norm((D[f[(a + 2) % 4]] + D[f[(a + 3) % 4]] - D[p] - D[q]) / 2))
        du = lambda p, q: (lambda h: max(0, min(1, (max(h) / max(min(h), 1e-6) - 2) / 1.5)) if len(h) > 1 else 0)(an[min(p, q), max(p, q)]); cr.data.foreach_set("value", np.array([max(du(*e.vertices), pliegue(*sorted((ab(keys[e.vertices[0]]), ab(keys[e.vertices[1]])))) if pliegue else 0) for e in me.edges], np.float32))
        o = bpy.data.objects.new("jaula", me); bpy.context.collection.objects.link(o); mo = o.modifiers.new("s", "SUBSURF"); mo.uv_smooth = "NONE"; mo.use_limit_surface = True; mo.quality = 5; mo.boundary_smooth = "ALL"; lv = np.array([l.vertex_index for l in me.loops]); G = np.array(U, float)
        def limite(niv):
            mo.levels = mo.render_levels = niv; me.update(); bpy.context.view_layer.update(); r = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); nl = len(r.loops); w = np.empty(nl * 2, np.float32); r.uv_layers.active.data.foreach_get("uv", w); vi = np.empty(nl, np.int32); r.loops.foreach_get("vertex_index", vi); co = np.empty(len(r.vertices) * 3, np.float32); r.vertices.foreach_get("co", co); return r, w.reshape(-1, 2).astype(float), vi, co.reshape(-1, 3).astype(float)
        X = D.copy()
        for _ in range(vueltas):   # corre la jaula para que la superficie pase por los puntos pedidos y no por adentro
            me.vertices.foreach_set("co", X.astype(np.float32).ravel()); r, w, vi, co = limite(1); q = np.isclose(w % 1, 0).all(1) & (np.abs(w[:, 1] - .5) > .4); f = (w[q, 0] // 2).astype(int); u = w[q, 0] - 2 * f; b = w[q, 1]; c = np.where(b < .5, u, 3 - u).round().astype(int); iv = np.array([p[1] for p in Q])[f]; L = np.empty_like(X); L[lv[f * 4 + np.where(iv, 3 - c, c)]] = co[vi[q]]; bpy.data.meshes.remove(r); X = X + (D - L) * .9
        me.vertices.foreach_set("co", X.astype(np.float32).ravel()); r, w, vi, co = limite(s.NIV); r.polygons.foreach_set("use_smooth", np.ones(len(r.polygons), bool)); r.set_sharp_from_angle(angle=24 * RAD); cn = np.empty(len(r.loops) * 3, np.float32); r.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3).astype(float); w = w.reshape(-1, 4, 2); vi = vi.reshape(-1, 4); f = (w[:, :, 0].mean(1) // 2).astype(int); a = np.rint((w[:, :, 0] - 2 * f[:, None]) * n).astype(int); b = np.rint(w[:, :, 1] * n).astype(int); a0, b0 = a.min(1), b.min(1); c = (a - a0[:, None]) + 2 * (b - b0[:, None])
        s.P, s.N = np.empty((len(F), n, n, 4, 3)), np.empty((len(F), n, n, 4, 3)); I = (f[:, None], a0[:, None], b0[:, None], c); s.P[I] = co[vi]; s.N[I] = cn.reshape(-1, 4, 3); s.co, s.vi = co, vi; bpy.data.meshes.remove(r); quitar(o); from mathutils.bvhtree import BVHTree; s.bvh = BVHTree.FromPolygons(co.tolist(), vi.tolist()); s.ja = n; s.ma, s.tr, s.ce = {}, {}, {}
    def celdas(s, dens):
        """Cuadros de la mitad derecha con las divisiones pedidas: dens(eje, indice) -> 1, 2, 4... Devuelve {material: (P, N)}."""
        R = {}; n = s.ja
        for f, (m, iv, (e1, i1, e2, i2), q) in enumerate(s.Q):
            if min(p[0] for p in q) < 0: continue
            nu, nv = min(n, dens(e1, i1)), min(n, dens(e2, i2)); a, b = np.meshgrid(np.arange(nu) * (n // nu), np.arange(nv) * (n // nv), indexing="ij"); a, b = a.ravel(), b.ravel(); a1, b1 = a + n // nu - 1, b + n // nv - 1; k = [(a, b, 0), (a1, b, 1), (a1, b1, 3), (a, b1, 2)]; k = k[::-1] if iv else k; R.setdefault(m, []).append((np.stack([s.P[f, x, y, c] for x, y, c in k], 1), np.stack([s.N[f, x, y, c] for x, y, c in k], 1)))
        return {m: tuple(np.concatenate([x[i] for x in L]) for i in (0, 1)) for m, L in R.items()}
    def malla(s, nv):
        """Chapa de un nivel, las dos mitades: (P, N, material) por cuadro; el nivel 3 es de triangulos, decimado con las normales finas."""
        if nv in s.ma: return s.ma[nv]
        R = s.celdas(dens(s.d, min(nv, 2))); P, N = (np.concatenate([x[i] for x in R.values()]) for i in (0, 1)); K = np.concatenate([np.full(len(p), i) for i, (p, _) in enumerate(R.values())]); s.ms = list(R); P, N, K = np.concatenate([P, (P * (-1, 1, 1))[:, ::-1]]), np.concatenate([N, (N * (-1, 1, 1))[:, ::-1]]), np.concatenate([K, K])
        if nv == 3:
            bm = bmesh.new(); vs = [bm.verts.new(p) for p in P.reshape(-1, 3)]
            for i, k in enumerate(K): bm.faces.new([vs[i * 4 + c] for c in range(4)]).material_index = int(k)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-4); me = bpy.data.meshes.new("lejos"); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new("lejos", me); bpy.context.collection.objects.link(o); [me.materials.append(mat(m)) for m in s.ms]; d = o.modifiers.new("d", "DECIMATE"); d.ratio = min(1, s.d.get("lejos", 230) / sum(len(p.vertices) - 2 for p in me.polygons)); d.use_symmetry = True; d.symmetry_axis = "X"; d.use_collapse_triangulate = True; aplicar(o); me = o.data; me.calc_loop_triangles(); from scipy.spatial import cKDTree
            T = np.array([t.vertices[:] for t in me.loop_triangles]); K = np.array([t.material_index for t in me.loop_triangles]); V = np.array([v.co[:] for v in me.vertices]); P = V[T]; g = _uu(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); FP, FN = s.P.reshape(-1, 3), s.N.reshape(-1, 3); _, j = cKDTree(FP).query(P.reshape(-1, 3), 24); N = FN[j]; w = (N * np.repeat(g, 3, 0)[:, None]).sum(-1).argmax(1); N = N[np.arange(len(N)), w].reshape(-1, 3, 3); quitar(o)
        s.ma[nv] = (P, N, K); return s.ma[nv]
    def dibujar(s, M, cambia=None):
        P, N, K = s.malla(M.nv); cambia = cambia or {}
        for i, m in enumerate(s.ms): q = K == i; M._add(P[q], N[q], _uvn(P[q], N[q]), cambia.get(m, m), 0) if q.any() else None
    def calcar(s, M, C_, m, e):
        """Recorta la propia chapa del nivel con cada celda (abajo0, abajo1, arriba1, arriba0, mirada0, mirada1) y la despega e: asi lo que va
        encima copia la superficie facetada y nunca se cruza con ella."""
        if not M.on or not C_: return
        nv = M.nv
        if nv not in s.tr:   # los mismos triangulos que va a escribir el exportador
            P, N, _ = s.malla(nv); s.tr[nv] = (P, N) if P.shape[1] == 3 else tuple(np.concatenate([A[:, [0, 1, 2]], A[:, [0, 2, 3]]]) for A in (P, N)); T = s.tr[nv][0]; s.ce[nv] = (T.mean(1), np.linalg.norm(T - T.mean(1)[:, None], axis=2).max(1), _uu(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])))
        T, N = s.tr[nv]; c, r, g = s.ce[nv]; e *= (.7, 1.3, 3, 5)[nv]; O3, N3 = [], []
        for b0, b1, t1, t0, d0, d1 in C_:
            Q = np.array([b0, b1, t1, t0]); o = Q.mean(0); dm = _u(d0 + d1); ii = np.nonzero((np.linalg.norm(c - o, axis=1) < r + np.linalg.norm(Q - o, axis=1).max() + .03) & (g @ dm > .12))[0]; pl = []
            for p, q, d in ((b0, b1, dm), (b1, t1, d1), (t1, t0, dm), (t0, b0, d0)):
                k = np.cross(d, q - p); h = np.linalg.norm(k)
                if h > 1e-9: k = k / h; pl.append((k, k @ p))
            if pl and pl[0][0] @ (o - b0) < 0: pl = [(-k, -h) for k, h in pl]
            for i in ii:
                P = [(T[i, j], N[i, j]) for j in range(3)]
                for k, h in pl:
                    w = [float(k @ p) - h for p, _ in P]
                    if max(w) <= 1e-7: P = []; break
                    if min(w) >= 0: continue
                    R = []
                    for j in range(len(P)):
                        u, v = w[j], w[(j + 1) % len(P)]; x, y = P[j], P[(j + 1) % len(P)]
                        if u >= 0: R.append(x)
                        if u * v < 0: f = u / (u - v); R.append((x[0] + (y[0] - x[0]) * f, x[1] + (y[1] - x[1]) * f))
                    P = R
                    if len(P) < 3: break
                if len(P) < 3: continue
                for j in range(1, len(P) - 1):
                    a, b, z = P[0], P[j], P[j + 1]
                    if np.linalg.norm(np.cross(b[0] - a[0], z[0] - a[0])) > 2e-8: O3.append((a[0], b[0], z[0])); N3.append((a[1], b[1], z[1]))
        if O3: P, N = np.array(O3), _uu(np.array(N3)); P = P + N * e; M._add(P, N, _uvn(P, N), m, 0)
    # ---- apoyar cosas sobre la chapa
    def pega(s, p, n):
        """Punto de la carroceria que se ve desde la direccion n al mirar hacia p, con su normal."""
        p, n = np.asarray(p, float), _u(n); h = s.bvh.ray_cast(Vector(p + n * 1.2), Vector(-n), 2.6)
        if h[0] is None: h = s.bvh.find_nearest(Vector(p))
        k = np.array(h[1]); return np.array(h[0]), k if k @ n > 0 else -k
    def linea(s, P, n, paso=.1, suave=False):
        """Polilinea apoyada: P puntos aproximados; n direccion desde donde se mira, una sola o una por punto."""
        P = [np.asarray(p, float) for p in P]; ns = [np.asarray(n, float)] * len(P) if np.ndim(n) == 1 else [np.asarray(q, float) for q in n]
        if suave: P, ns = curva(P, 4), curva(ns, 4)
        A, D = [], []
        for i in range(len(P) - 1): k = max(1, math.ceil(np.linalg.norm(P[i + 1] - P[i]) / paso - 1e-6)); [(A.append(P[i] + (P[i + 1] - P[i]) * q / k), D.append(ns[i] + (ns[i + 1] - ns[i]) * q / k)) for q in range(k)]
        A.append(P[-1]); D.append(ns[-1]); return [s.pega(a, d) for a, d in zip(A, D)]
    def cinta(s, M, P, n, w, m, e=.0016, suave=False, cerrada=False):
        """Tira finita sobre la chapa: juntas, burletes, molduras. n None: P ya es una linea apoyada."""
        if not M.on: return
        L = s.linea(P, n, 9 if not suave else .1 * M.gr, suave) if n is not None else P[::M.k(1, 2, 4, 4)] + ([P[-1]] if (len(P) - 1) % M.k(1, 2, 4, 4) else []); X, N = np.array([a for a, _ in L]), np.array([b for _, b in L]); k = len(X); C_ = []; ii = range(k - 1 + bool(cerrada)); d = [_u(X[(i + 1) % k] - X[i]) for i in ii]; S = []
        for i in range(k):
            p, q = d[i - 1] if i or cerrada else d[0], d[i] if i < len(d) else d[-1]; z = _u(np.cross(N[i], _u(p + q))); S.append(z * w / 2 / max(.4, float(z @ _u(np.cross(N[i], q)))))
        for i in ii: j = (i + 1) % k; C_.append((X[i] - S[i], X[j] - S[j], X[j] + S[j], X[i] + S[i], N[i], N[j]))
        s.calcar(M, C_, m, e)
    def pano(s, M, arriba, abajo, n, m, e=.002):
        """Parche entre dos bordes (listas de puntos aproximados con la misma cantidad) sobre la chapa: opticas, parrillas, tomas de aire."""
        if not M.on: return
        ns = [np.asarray(n, float)] * len(arriba) if np.ndim(n) == 1 else [np.asarray(q, float) for q in n]; T, B_ = ([s.pega(p, d)[0] for p, d in zip(L, ns)] for L in (arriba, abajo)); ns = [_u(q) for q in ns]
        if M.nv < 3: s.calcar(M, [(B_[i], B_[i + 1], T[i + 1], T[i], ns[i], ns[i + 1]) for i in range(len(T) - 1)], m, e); return
        for i in range(len(T) - 1): k = ns[i] + ns[i + 1]; d = _u(k) * (.02 + e * 3); M.cuad(B_[i] + d, B_[i + 1] + d, T[i + 1] + d, T[i] + d, m, n=k, bd=0)   # de lejos, sin recortar y bien despegado
    def filo(s, nodos, m="vidrio_oscuro", pasos=4):
        """Linea exacta por las aristas de la jaula que unen esos nodos (i, j, k), con la normal de la cara del material m."""
        L = []; n = s.ja
        for p, q in zip(nodos[:-1], nodos[1:]):
            f = sorted((x for x, (_, _, _, c) in enumerate(s.Q) if p in c and q in c), key=lambda x: s.Q[x][0] != m)[0]; c = s.Q[f][3]; uv = ((0, 0), (1, 0), (1, 1), (0, 1)); a, b = np.array(uv[c.index(p)]) * n, np.array(uv[c.index(q)]) * n
            for h in range(pasos + (q == nodos[-1])): u, v = (np.rint(a + (b - a) * h / pasos)).astype(int); x, y = min(u, n - 1), min(v, n - 1); L.append((s.P[f, x, y, (u - x) + 2 * (v - y)], s.N[f, x, y, (u - x) + 2 * (v - y)]))
        return L
    def marco(s, p, n):
        """Matriz con Z hacia afuera de la chapa, para apoyar piezas sueltas (manijas, faros)."""
        a, k = s.pega(p, n); return marco_pared(a, k)

def llaves(L): """Funcion suave que pasa por las llaves [(x, valor)...]."""; from scipy.interpolate import PchipInterpolator; L = sorted(L); f = PchipInterpolator([a for a, _ in L], [b for _, b in L]); a, b = L[0][0], L[-1][0]; return lambda x: float(f(min(max(x, a), b)))
def turismo(d):
    """Casco de un auto a partir de su ficha. Y: estaciones del costado, de adelante hacia atras (los guardabarros ocupan ja, ja + 1 y ja + 2);
    W: medio ancho segun y; filas: [(llaves de z, retiro respecto de W)...] hasta la cintura; cab: [(y, z, x) por estacion] de cada fila de
    la cabina; linea media: frente, capot, parabrisas, techo, luneta, tapa y cola, en ese orden, como quien dibuja el perfil de costado."""
    Y, W, c0, c1, kb = d["Y"], llaves(d["W"]), d["c0"], d["c1"], len(d["filas"]) - 1; J, K = len(Y) - 1, kb + len(d["cab"]); Z = [llaves(z) for z, _ in d["filas"]]; D = [llaves(q) if isinstance(q, (list, tuple)) else (lambda y, q=q: q) for _, q in d["filas"]]; YB = d.get("YB", {}); ar = {}
    for ja, ye in zip(d["ja"], d["ejes"]):
        R, zr = d["arco"], d["r"]; g = lambda z: math.degrees(math.asin(max(-1, min(1, (z - zr) / R)))); a0, a1 = g(Z[0](ye)), g(Z[1](ye))
        for (j, k), a in zip(((0, 0), (0, 1), (0, 2), (0, 3), (1, 3), (2, 3), (2, 2), (2, 1), (2, 0)), (a0, a1, 20, 54, 90, 126, 160, 180 - a1, 180 - a0)): ar[ja + j, k] = (ye + R * math.cos(a * RAD), zr + R * math.sin(a * RAD))
    def lado(j, k):
        if (j, k) in ar: y, z = ar[j, k]; return W(y) - D[k](y) * .4 + .006, y, z
        if k <= kb: y = YB.get((j, k), YB.get(j, Y[j]) if k == kb else (YB.get(j, Y[j]) + Y[j]) / 2 if k == kb - 1 else Y[j]); return W(y) - D[k](y), y, Z[k](y)
        y, z, x = d["cab"][k - kb - 1][j - c0]; return x, y, z
    ce = {}; L = d["perfil"]; ce.update({(0, k): p for k, p in enumerate(L[0])}); ce.update({(j + 1, kb): p for j, p in enumerate(L[1])}); ce.update({(c0, kb + 1 + n): p for n, p in enumerate(L[2])}); ce.update({(c0 + n, K): p for n, p in enumerate(L[3])})
    if c1 < J: ce.update({(c1, K - 1 - n): p for n, p in enumerate(L[4])}); ce.update({(c1 + n, kb): p for n, p in enumerate(L[5])}); ce.update({(J, kb - 1 - n): p for n, p in enumerate(L[6])})
    else: ce.update({(J, K - 1 - n): p for n, p in enumerate(L[4])})
    huecos = {(j, k) for ja in d["ja"] for j in (ja, ja + 1) for k in (0, 1, 2)}; m = d["mat"]
    return Casco(2, J, kb, K, c0, c1, lado, lambda j, k: ce[j, k], lambda c, a, b: None if c == "L" and (a, b) in huecos else m(c, a, b), d.get("pliegue"), d.get("fx", (0, .56, 1)), d.get("exp", 2.3), d.get("vueltas", 7))

P_, VD, PN = "librea_auto", "vidrio_oscuro", "plastico_negro"
LD, FR, CO, AR = (1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)
def dens(d, nv):
    """Divisiones de cada celda de la jaula por nivel."""
    n = d["n"]; return lambda e, i: max(1, n[e][i] >> nv)
def texto_chapa(M, p, n, t, alto, m, ancho=None):
    """Texto pintado sobre una chapa."""
    with M.en(M=marco_pared(p, n)): rotulo(M, t, (0, 0, .0012), alto, m, ancho)
def pon_patente(M, F, atras, k=1.0):
    """Donde va la patente (F: marco con Z hacia afuera): el juego le pinta a cada auto la suya, con el formato del lugar (gfx/patentes.cpp). k: tamano (las de moto son mas chicas)."""
    F = np.asarray(F, float); M.eng("patente_t" if atras else "patente_d", F[:3, 3], Matrix(F[:3, :3].tolist()).to_quaternion(), k)
def patente(M, c, p, n): pon_patente(M, c.marco(p, n), n[1] < 0)
def chapa_patente(w, h, tornillos):
    """La chapa sola: portapatente negro, canto de aluminio, la cara (UV de 0 a 1, para que el juego la pinte entera) y los tornillos."""
    def f(M):
        k = M.k(4, 2, 0, 0); r = .011; rr = lambda a, b, r: [(sx * (a / 2 - r) + r * math.cos((q + 90 * i / max(k, 1)) * RAD), sy * (b / 2 - r) + r * math.sin((q + 90 * i / max(k, 1)) * RAD)) for sx, sy, q in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for i in range(k + 1)] if k else [(a / 2, b / 2), (-a / 2, b / 2), (-a / 2, -b / 2), (a / 2, -b / 2)]
        if M.nv < 2: M.losa(rr(w + .016, h + .016, .015), -.024, .0042, PN, tapas="+", bd=.2); M.losa(rr(w, h, r), .0042, .0066, "aluminio", tapas="", bd=0)
        X = [-w / 2 + r - r * math.cos(90 * i / k * RAD) for i in range(k + 1)] if k else [-w / 2]; X = X + [-x for x in X[::-1]]; Y = [h / 2 - r + r * math.sqrt(max(0, 1 - ((x + w / 2 - r) / r) ** 2)) if x < -w / 2 + r - 1e-9 else h / 2 - r + r * math.sqrt(max(0, 1 - ((x - w / 2 + r) / r) ** 2)) if x > w / 2 - r + 1e-9 else h / 2 for x in X] if k else [h / 2] * 2
        P = np.array([[(a, -p, .0066), (b, -q, .0066), (b, q, .0066), (a, p, .0066)] for a, b, p, q in zip(X, X[1:], Y, Y[1:])]); N = np.zeros_like(P); N[..., 2] = 1; M._add(P, N, P[..., :2] / (w, h) + .5, "patente", 0)
        with M.hasta(0): [M.torno([(.0068, .0062), (.0064, .0088), (.0035, .0100), (0, .0102)], "acero", 9, c=(x, y, 0), bd=.2) for x, y in tornillos]
    return f
def espejo_(M, p, k=1.0, m=P_, s=1):
    """Retrovisor: carcasa de chapa, pie negro y luna mirando atras."""
    with M.en(p, esc=(s, 1, 1)):
        E = [(.0, .035, .03, 0), (.04, .055, .05, 0), (.13, .07, .066, .0), (.2, .062, .06, -.008), (.235, .035, .035, -.018)] if M.nv < 2 else [(.0, .04, .035, 0), (.12, .07, .066, 0), (.23, .045, .045, -.01)]; n = M.k(10, 8, 4, 4); A = np.arange(n) * TAU / n + (TAU / 8 if n == 4 else 0); S = [[(x * k, dy + b * k * (max(-.62, math.cos(a))), .055 + h * k * math.sin(a) * (1 if math.sin(a) > 0 else .85)) for a in A] for x, b, h, dy in E]; M.loft(S, m, tapas=(True, True), liso=70, bd=0)
        with M.hasta(1):
            M.loft([[(x, y, z) for x, y in ((-.06, -.03), (.03 + z * .5, -.03), (.03 + z * .5, .035), (-.06, .035))] for z in (-.03, .04)], PN, liso=0, bd=0)
            G = np.array([[(x * k, dy - .62 * b * k - .0025, .055 + h * k * q) for q in (-.60, 0, .70)] for x, b, h, dy in ((.05, .057, .052, 0), (.09, .0635, .059, 0), (.13, .07, .066, 0), (.2, .062, .06, -.008), (.222, .05, .048, -.013))]); H = _uu(np.stack([(G[..., 0] - .135 * k) * 1.1, np.full(G.shape[:2], -1.0), (G[..., 2] - .055) * 2.6], -1))   # la luna copia la espalda de la carcasa y es apenas convexa: cielo arriba, calle abajo
            Q = lambda A: np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 4, 3); M._add(Q(G), Q(H), _uvn(Q(G), Q(H)), "espejo", 0)
def manija(M, c, y, z, m=P_, w=.15):
    with M.hasta(1):
        with M.en(M=c.marco((.9, y, z), LD)): M.caja((-w / 2 - .008, -.02, -.002), (w / 2 + .008, .02, .0015), PN, sin="z") if M.nv < 1 else None; M.loft([[(x, .013 * h, .004), (x, .012 * h, .004 + e), (x, -.010 * h, .004 + e), (x, -.013 * h, .004)] for x, h, e in ((-w / 2, .8, .006), (-w * .36, 1, .022), (w * .36, 1, .022), (w / 2, .8, .006))], m, cerrado=False, liso=45, bd=0)
def punta_escape(M, c, x, z, r=.034):
    """Punta del cano de escape: nace adentro y asoma lo justo del paragolpes."""
    y = c.pega((x, c.d["y"][0], z), CO)[0][1]; M.torno([(r * .77, 0), (r * .8, -.05), (r, -.05), (r, .32)], "inox", 10, c=(x, y, z), eje=(0, 1, 0), bd=0)
def lente(M, c, p, n, r, m="optica", aro="cromado", e=.004):
    """Proyector redondo de una optica."""
    a, k = c.pega(p, n); k = _u(k * .6 + _u(n) * .4); M.torno([(r * 1.16, 0), (r * 1.12, .006), (r, .004)], aro, M.k(14, 8, 6), c=a + k * e, eje=k, bd=0) if M.nv < 1 and aro else None; M.torno([(r, .002), (r * .6, .009), (0, .012)], m, M.k(14, 8, 6), c=a + k * e, eje=k, arista=70, bd=0)
def pasarruedas(M, c, d, borde=P_, moldura=None):
    """Hueco de cada rueda: canto de chapa doblado hacia adentro, bovedilla negra y fondo; moldura: franja de plastico alrededor."""
    R, zr = d["arco"], d["r"]; n = M.k(18, 10, 6, 4); z0 = llaves(d["filas"][0][0])
    for y in d.get("arcos", d["ejes"]):
        zb = z0(y) + .002; a0 = math.asin((zb - zr) / R); A = np.linspace(a0, math.pi - a0, n + 1); al = lambda a, e: max(zb, zr + (R + e) * math.sin(a))   # de canto a canto: mas abajo ya no hay chapa
        L = [c.pega((1.2, y + (R + .007) * math.cos(a), al(a, .007)), LD) for a in A] if M.nv < 3 else None; w = min(p[0] for p, _ in L) if L else .85
        for s in (1, -1):
            with M.en(esc=(s, 1, 1)):
                q = lambda a, x, e=0: (x, y + (R + e) * math.cos(a), al(a, e))
                if M.nv < 2: M.loft([[q(a, w - .035, -.012), q(a, L[i][0][0] - .001, 0), q(a, L[i][0][0] + .0005, .007)] for i, a in enumerate(A)], borde if not moldura else moldura, cerrado=False, liso=75, bd=0)
                M.loft([[q(a, .5), q(a, w - .015)] for a in A], "hollin", cerrado=False, liso=60, bd=0) if M.nv < 3 else None
                P = [q(a, .5) for a in A]; M.poli3(P[::-1] if np.cross(np.subtract(P[1], P[0]), np.subtract(P[2], P[1]))[0] < 0 else P, "hollin")
                if moldura and M.nv < 3: S = [[q(a, L[i][0][0] + .0005, .005) for i, a in enumerate(A)], *[[tuple(p + k * h) for p, k in (c.pega((1.2, y + (R + e) * math.cos(a), al(a, e)), LD) for a in A)] for e, h in ((.012, .012), (.06, .012), (.068, .0))]]; M.loft(np.swapaxes(np.array(S), 0, 1).tolist(), moldura, cerrado=False, liso=50, bd=0)
def fondo(M, d, W=.76, z=.21):
    """Piso negro: tapa la carroceria por abajo sin invadir las ruedas ni asomar por las puntas."""
    R = d["arco"] + .015; y0, y1 = d["y"]; E = d["ejes"]
    if M.nv > 2: M.caja((-W * .7, y0 + .3, z - .02), (W * .7, y1 - .3, z + .02), "hollin", bd=0); return
    [M.caja((-W, b + R, z - .02), (W, a - R, z), "hollin", bd=0) for a, b in zip(E[:-1], E[1:])]; M.caja((-.5, E[-1] - R, z - .015), (.5, E[0] + R, z + .02), "hollin", bd=0)
    for a, b, s in ((E[0] + R, y1, 1), (E[-1] - R, y0, -1)): h = abs(b - a); M.losa([(-W, a), (-W * .93, a + s * h * .45), (-W * .6, b - s * .16), (W * .6, b - s * .16), (W * .93, a + s * h * .45), (W, a)][::-s], z - .02, z, "hollin", bd=0) if h > .25 else None
def juntas(M, c, L, w=.0056, e=.0016, m="hollin"):
    """Cortes entre chapas: [(puntos, direccion, espejar, suave)]."""
    with M.hasta(1):
        for P, n, esp, *su in L:
            for s in ((1, -1) if esp else (1,)): Q = [(p[0] * s, *p[1:]) for p in P]; ns = [(q[0] * s, *q[1:]) for q in n] if np.ndim(n) == 2 else (n[0] * s, *n[1:]); c.cinta(M, Q, ns, w * M.k(1, 1.6), m, e, bool(su and su[0]))
def arco_junta(y, r, a0, a1, zr=.33, n=5): return [(.95, y + r * math.cos((a0 + (a1 - a0) * i / n) * RAD), zr + r * math.sin((a0 + (a1 - a0) * i / n) * RAD)) for i in range(n + 1)]
def burletes(M, c, L, w=.016, m=PN, e=.0018):
    """Gomas de los vidrios por las aristas de la jaula: [(nodos, espejar)]."""
    with M.hasta(2):
        for N, esp in L:
            for s in ((1, -1) if esp else (1,)): c.cinta(M, c.filo([(i * s, j, k) for i, j, k in N]), None, w * M.k(1, 1.2, 1.8), m, e)
def repisa(M, c, j, w=.07, k=5):
    """Rejilla negra al pie del parabrisas, sin llegar a los guardabarros."""
    with M.hasta(2): c.cinta(M, c.filo([(i, j, k) for i in (2, 1, 0, -1, -2)])[2:-2], None, w, PN, .003)
def optica(M, c, o, m, e=.002, esp=(1, -1)):
    """Parche de optica de los dos lados. o: (borde de arriba, borde de abajo, direcciones)."""
    for s in esp: q = lambda L: [(p[0] * s, *p[1:]) for p in L]; c.pano(M, q(o[0]), q(o[1]), q(o[2]), m, e)
def dentro(o, a, b, c=0.0, d=1.0):
    """Sub parche de una optica: tramo a..b a lo largo y c..d de abajo hacia arriba."""
    T, B_, D = (np.array(x, float) for x in o); n = len(T) - 1; g = lambda L, t: np.array([np.interp(t * n, range(n + 1), L[:, i]) for i in range(3)]); ts = np.linspace(a, b, max(2, int((b - a) * n * 2) + 1)); lo = [g(B_, t) for t in ts]; hi = [g(T, t) for t in ts]; return [l + (h - l) * d for l, h in zip(lo, hi)], [l + (h - l) * c for l, h in zip(lo, hi)], [g(D, t) for t in ts]

def faros(M, c, d):
    """Opticas delanteras oscuras con proyectores, linea de luz diurna y giro ambar; de lejos, un parche claro."""
    f = d["faro"]; optica(M, c, f, VD if M.nv < 2 else "optica")
    if M.nv < 2: a, b = d.get("diurna", (.06, .18)); optica(M, c, dentro(f, .06, .97, a, b), "optica", .0036); [lente(M, c, (s * x, y, z), (s * .35, 1, 0), q) for s in (-1, 1) for x, y, z, q in d["lentes"]]; optica(M, c, dentro(f, .8, .95, .45, .75), "plastico_naranja", .0034)
def traseras(M, c, d):
    """Opticas traseras rojas con franja oscura, marcha atras blanca y giro ambar."""
    f = d["trasera"]; optica(M, c, f, "plastico_rojo"); v = d.get("tr", ((.05, .95, .42, .58), (.1, .34, .1, .34), (.4, .62, .1, .34)))
    if M.nv < 2: [optica(M, c, dentro(f, *q), m, .0036) for q, m in zip(v, (VD, "optica", "plastico_naranja"))]
def luz_pos(n):
    def f(M):
        d = FICHAS[n]; c = casco(n); a, b = d.get("diurna", (.06, .18)); optica(M, c, dentro(d["faro"], .06, .97, a - .02, b + .02), "luz_blanca", .0056); [lente(M, c, (s * x, y, z), (s * .35, 1, 0), q * .95, "luz_blanca", None, .008) for s in (-1, 1) for x, y, z, q in d["lentes"][:1]]; optica(M, c, dentro(d["trasera"], *d.get("tr_pos", (.04, .96, .62, .92))), "led_rojo", .0056)
        if n == "taxi": M.caja((-.236, -.0785, 1.505), (.236, .0785, 1.6), "luz_calida", sin="zZxX")
    return f
def luz_freno(n):
    def f(M): d = FICHAS[n]; c = casco(n); optica(M, c, dentro(d["trasera"], *d.get("tr_freno", (.36, .96, .12, .56))), "led_rojo", .0066); c.pano(M, *d["tercera"], "led_rojo", .004)
    return f
def tomas(P, y, n=FR): """Parche del frente: (x abajo, z abajo, x arriba, z arriba)."""; x0, z0, x1, z1 = P; return [(-x1, y, z1), (0, y, z1 + .004), (x1, y, z1)], [(-x0, y, z0), (0, y, z0), (x0, y, z0)], n
def rejas(M, c, y, L, m="cromado", w=.011, n=FR): """Listones que siguen la curva del frente: [(z, medio ancho)]."""; [c.cinta(M, [(-x, y, z), (0, y, z), (x, y, z)], n, w, m, .004) for z, x in L]
def limpia(M, c, L):
    with M.hasta(1): [c.cinta(M, P, (0, .5, 1), .016, PN, .012) for P in L]
def aleta(M, y, z): """Antena de aleta."""; M.loft([[(x * w, y + dy, z - .012 + q * h) for x, q in ((-.022, 0), (.022, 0), (.006, 1), (-.006, 1))] for dy, w, h in ((.06, .4, .014), (0, .8, .034), (-.07, .8, .052), (-.085, .5, .046))], P_, tapas=(True, True), liso=40, bd=0) if M.nv < 2 else None
def tapa_nafta(M, c, y, z, n=LD):
    with M.hasta(0): c.cinta(M, [(.95 * n[0], y + .062 * math.cos(a) * (1 if abs(math.cos(a)) < .8 else .97), z + .058 * math.sin(a)) for a in np.linspace(0, TAU, 17)], n, .0045, "hollin", .0016)
def caja_auto(M, n, d, cambia=None, moldura=None, W=.76, z=.21):
    """Lo comun a todos: casco, ruedas, pasarruedas y piso."""
    c = casco(n); c.dibujar(M, cambia); ruedas(M, [(a, y) for a, y in zip(d.get("eje_n", "DT"), d["ejes"])], d["x"], d["r"]); pasarruedas(M, c, d, (cambia or {}).get(P_, P_), moldura); fondo(M, d, W, z); return c
def manijas(M, c, L, m=P_):
    for y, z in L:
        manija(M, c, y, z, m)
        with M.en(esc=(-1, 1, 1)): manija(M, c, y, z, m)

def mat_sedan(c, a, b):
    if c == "L" and b == 5: return {5: VD, 6: PN, 7: VD}.get(a, P_)
    if c in "FT" and b == 5: return VD
    return PN if b == 0 and c in "LFT" else P_
def pliegue_sedan(p, q):
    (i, j, k), (i2, j2, k2) = p, q
    if k == k2 == 5 and i == i2 == 2: return .62 if 4 <= min(j, j2) < 9 else .5   # cintura, canto del capot y de la tapa
    if k == k2 == 5 and j == j2: return .75 if j == 4 else .6 if j in (9, 11) else .5 if j == 0 else 0
    if k == k2 == 4 and i == i2 == 2 and 2 <= min(j, j2) < 10: return .5
    if k == k2 == 1: return .5
    return 0
SEDAN = dict(ejes=(1.35, -1.35), r=.33, arco=.385, x=.79, y=(-2.32, 2.30), ja=(1, 8), c0=4, c1=9, mat=mat_sedan, pliegue=pliegue_sedan, n=dict(j=[4, 4, 4, 2, 4, 2, 1, 2, 4, 4, 4], k=[1, 2, 2, 4, 2, 4, 2], i=[4, 4]),
    Y=[2.00, 1.735, 1.35, .965, .87, .68, -.14, -.225, -.965, -1.35, -1.735, -2.10], YB={8: -1.12, 9: -1.63, 10: -1.80},
    W=[(2.00, .78), (1.735, .875), (1.35, .905), (.87, .905), (0, .90), (-.965, .908), (-1.35, .912), (-1.735, .89), (-2.10, .80)],
    filas=[([(2.0, .19), (.98, .18), (-.98, .185), (-2.1, .26)], .12), ([(2.0, .25), (.98, .245), (-.98, .25), (-2.1, .33)], .04), ([(2.0, .40), (.98, .42), (-.98, .43), (-2.1, .48)], .004), ([(2.0, .55), (1.72, .63), (.98, .66), (-.98, .69), (-1.72, .72), (-2.1, .73)], .012),
           ([(2.0, .67), (1.72, .76), (1.35, .81), (.87, .83), (-1.0, .87), (-2.1, .92)], 0), ([(2.0, .745), (1.72, .83), (1.35, .89), (.98, .925), (.87, .935), (-1.06, .985), (-1.62, 1.01), (-2.1, 1.025)], [(2.0, .035), (.98, .05), (-1.5, .055), (-2.1, .05)])],
    cab=[[(.16, 1.355, .665), (-.03, 1.375, .655), (-.21, 1.385, .652), (-.295, 1.385, .652), (-.98, 1.342, .655), (-1.12, 1.32, .665)], [(.10, 1.405, .58), (-.05, 1.42, .575), (-.22, 1.43, .572), (-.30, 1.43, .572), (-.90, 1.402, .575), (-1.04, 1.38, .585)]],
    perfil=[[(2.17, .19), (2.26, .25), (2.30, .39), (2.295, .54), (2.26, .67), (2.165, .77)], [(1.84, .875), (1.50, .94), (1.25, .98), (1.17, .995)], [(.37, 1.385)], [(.28, 1.43), (.08, 1.455), (-.21, 1.47), (-.31, 1.47), (-.86, 1.44), (-1.06, 1.415)], [(-1.13, 1.38)], [(-1.76, 1.09), (-1.95, 1.085), (-2.235, 1.07)], [(-2.28, .94), (-2.31, .74), (-2.32, .49), (-2.29, .34), (-2.20, .27)]],
    faro=([(.34, 2.26, .675), (.56, 2.2, .715), (.74, 2.02, .765), (.83, 1.83, .80)], [(.37, 2.29, .60), (.58, 2.22, .61), (.77, 2.04, .65), (.85, 1.88, .715)], [(.1, 1, .1), (.4, 1, .1), (1, .9, 0), (1, .3, 0)]),
    trasera=([(.27, -2.3, .99), (.52, -2.27, .995), (.74, -2.12, .995), (.84, -1.90, .99)], [(.30, -2.31, .90), (.54, -2.28, .875), (.76, -2.13, .865), (.85, -1.96, .90)], [(.1, -1, .1), (.35, -1, 0), (1, -.9, 0), (1, -.25, 0)]))
@functools.lru_cache(None)
def casco(n):
    b = next(k for k, q in FICHAS.items() if q is FICHAS[n])
    if b != n: return casco(b)   # el taxi y la patrulla usan la chapa del sedan; la ambulancia, la del furgon
    c = turismo(FICHAS[n]); c.d = FICHAS[n]; return c
SEDAN.update(lentes=((.5, 2.2, .66, .036), (.625, 2.2, .675, .036)), tercera=([(-.17, -1.16, 1.36), (.17, -1.16, 1.36)], [(-.17, -1.19, 1.345), (.17, -1.19, 1.345)], (0, -.5, 1)))
def sedan(M, n="sedan", cambia=None):
    """Sedan mediano inventado de 4,62 m. Tambien es la base del taxi y de la patrulla."""
    d = SEDAN; p = (cambia or {}).get(P_, P_); c = caja_auto(M, "sedan", d, cambia); faros(M, c, d); traseras(M, c, d)
    c.pano(M, *tomas((.30, .55, .335, .665), 2.3), PN); c.pano(M, *tomas((.56, .285, .50, .43), 2.3), PN)
    with M.hasta(1): rejas(M, c, 2.3, ((.585, .30), (.612, .312), (.639, .32))); rejas(M, c, 2.3, ((.672, .335),), "cromado", .016); rejas(M, c, 2.3, ((.325, .54), (.365, .53), (.4, .515)), "plastico_gris", .012); [(c.pano(M, [(s * .615, 2.2, .445), (s * .725, 2.08, .45)], [(s * .58, 2.2, .325), (s * .76, 2.06, .335)], (s * .6, 1, 0), PN), lente(M, c, (s * .665, 2.12, .39), (s * .6, 1, 0), .03, aro=None)) for s in (-1, 1)]
    patente(M, c, (0, 2.3, .475), FR); patente(M, c, (0, -2.32, .80), CO); c.pano(M, [(-.52, -2.3, .43), (0, -2.33, .44), (.52, -2.3, .43)], [(-.58, -2.27, .30), (0, -2.3, .30), (.58, -2.27, .30)], CO, PN)
    with M.hasta(1): [c.pano(M, [(s * .62, -2.24, .47), (s * .74, -2.15, .47)], [(s * .62, -2.24, .43), (s * .74, -2.15, .43)], (s * .5, -1, 0), "plastico_rojo") for s in (-1, 1)]; rejas(M, c, -2.3, ((.917, .24),), "cromado", .022, CO); punta_escape(M, c, .44, .285)
    juntas(M, c, [([(.9, .86, .925), (.9, .845, .72), (.9, .865, .45), (.9, .90, .30), (.9, .86, .268)], LD, 1), ([(.9, .86, .268), (.9, -.93, .275)], LD, 1), ([(.9, -.185, .955), (.9, -.185, .272)], LD, 1), ([(.9, -1.10, .98), (.9, -1.045, .86)] + arco_junta(-1.35, .455, 50, 12) + [(.9, -.915, .32), (.9, -.93, .275)], LD, 1),
        ([(.70, 2.10, .79), (.765, 1.74, .85), (.785, 1.35, .9), (.785, .96, .94)], (.25, 0, 1), 1, 1), ([(-.70, 2.10, .77), (-.4, 2.17, .77), (0, 2.19, .77), (.4, 2.17, .77), (.70, 2.10, .77)], (0, .8, 1), 0, 1), ([(.9, 1.745, .58), (.9, 1.80, .66), (.86, 1.865, .715)], (1, .1, 0), 1),
        ([(.655, -1.66, 1.06), (.70, -1.95, 1.05), (.665, -2.12, 1.04)], AR, 1, 1), ([(.27, -2.29, .895), (.255, -2.3, .70), (.0, -2.31, .695), (-.255, -2.3, .70), (-.27, -2.29, .895)], CO, 0), ([(.85, -1.745, .66), (.86, -1.85, .75), (.85, -1.955, .885)], LD, 1), ([(.255, -2.3, .70), (.5, -2.28, .70), (.74, -2.12, .72), (.86, -1.85, .75)], [(0, -1, 0), (.3, -1, 0), (1, -.9, 0), (1, 0, 0)], 1)]); tapa_nafta(M, c, -1.6, .87)
    burletes(M, c, [([(2, 5, 5), (2, 5, 6), (2, 6, 6)], 1), ([(2, 7, 6), (2, 8, 6), (2, 8, 5)], 1), ([(2, 4, 5), (2, 4, 6)], 1), ([(2, 4, 6), (1, 4, 6), (0, 4, 6), (-1, 4, 6), (-2, 4, 6)], 0), ([(2, 9, 5), (2, 9, 6)], 1), ([(2, 9, 6), (1, 9, 6), (0, 9, 6), (-1, 9, 6), (-2, 9, 6)], 0), ([(2, 9, 5), (1, 9, 5), (0, 9, 5), (-1, 9, 5), (-2, 9, 5)], 0)]); burletes(M, c, [([(2, 5, 5), (2, 6, 5), (2, 7, 5), (2, 8, 5)], 1)], .013, "cromado", .003); repisa(M, c, 4)
    limpia(M, c, [[(.12, 1.13, 1.02), (.39, 1.06, 1.05), (.66, .98, 1.05)], [(-.56, 1.13, 1.02), (-.25, 1.13, 1.05), (.05, 1.12, 1.03)]]); aleta(M, -.84, 1.455) if n == "sedan" else None; manijas(M, c, ((-.03, .835), (-.83, .835)), p)
    with M.hasta(2): [espejo_(M, (s * .865, .66, .945), .95, p, s) for s in (1, -1)]
    M.col((-.9, -2.3, .2), (.9, 2.28, .95)); M.col((-.7, -1.5, .95), (.7, .9, 1.46)); return c
def taxi(M):
    """El mismo sedan con damero en las puertas y cartel en el techo. Va en librea_auto: el juego elige el color de los taxis de cada pais."""
    c = sedan(M, "taxi"); w, y = .085, np.arange(.80, -1.02, -.085)
    if M.nv < 2: [c.pano(M, [(s * .95, a, z + w / 2), (s * .95, a - w, z + w / 2)], [(s * .95, a, z - w / 2), (s * .95, a - w, z - w / 2)], (s, 0, 0), "pintura_negra") for s in (1, -1) for i, a in enumerate(y) for z in ((.655,) if i % 2 else (.57,))]
    else: [c.pano(M, [(s * .95, .8, .7), (s * .95, -1.0, .7)], [(s * .95, .8, .52), (s * .95, -1.0, .52)], (s, 0, 0), "pintura_gris_osc") for s in (1, -1)]
    S = lambda x: [(x, -.085, 1.485), (x, .085, 1.485), (x, .076, 1.6), (x, .05, 1.625), (x, -.05, 1.625), (x, -.076, 1.6)]; M.loft([S(-.24), S(.24)], "plastico_blanco", tapas=(True, True), liso=30, bd=0); M.caja((-.27, -.095, 1.462), (.27, .095, 1.488), PN)
    with M.hasta(1): [letras(M, "TAXI", (0, s * .0815, 1.543), (0, s, .078), .1, "pintura_negra", .0014, .001, .36, 1.1, bd=0) for s in (1, -1)]
def patrulla(M):
    """Sedan policial sin escudos ni leyendas: franja azul con filete reflectante, defensa delantera y barra de luces roja y azul en el techo."""
    c = sedan(M, "patrulla")
    for s in (1, -1): fr = lambda z0, z1, m, e: c.pano(M, [(s * .95, y, z1) for y in (1.98, .9, 0, -.9, -2.0)], [(s * .95, y, z0) for y in (1.98, .9, 0, -.9, -2.0)], (s, 0, 0), m, e); fr(.545, .745, "pintura_azul", .0012); fr(.515, .535, "plastico_amarillo", .0012) if M.nv < 2 else None; fr(.755, .769, "plastico_amarillo", .0012) if M.nv < 2 else None
    with M.hasta(1):
        c.pano(M, [(-.34, 1.95, .86), (.34, 1.95, .86)], [(-.40, 1.25, .98), (.40, 1.25, .98)], AR, "pintura_azul", .0012); [M.viga((s * .27, 2.335, .30), (s * .27, 2.30, .80), .05, .03, PN, FR) for s in (-1, 1)]; M.cano([(-.40, 2.29, .79), (-.30, 2.345, .80), (.30, 2.345, .80), (.40, 2.29, .79)], .017, PN, 6); M.cano([(-.27, 2.345, .56), (.27, 2.345, .56)], .015, PN, 6)
        M.torno([(0, -.05), (.04, -.04), (.058, .0), (.058, .012)], "cromado", 10, c=(-.79, .82, 1.06), eje=(0, 1, 0), bd=0); M.torno([(.055, .012), (0, .02)], "optica", 10, c=(-.79, .82, 1.06), eje=(0, 1, 0), bd=0); M.varilla((-.79, .80, 1.02), (-.72, .74, .98), .009, PN, 4)
        M.varilla((.35, -1.55, 1.05), (.35, -1.62, 1.62), .004, PN, 4)
    barra_luces(M, (0, -.02, 1.452), .56, .14, ("plastico_rojo", "optica", "plastico_azul"))
BARRA = lambda y, z, h, e=0.0: [(y * .98 + e, z), (y + e, z + h * .3), (y * .9 + e, z + h * .85), (y * .6 + e, z + h + e), (-y * .6 - e, z + h + e), (-y * .9 - e, z + h * .85), (-y - e, z + h * .3), (-y * .98 - e, z)]
def barra_luces(M, p, w, d, ms, h=.105):
    """Barra de luces: zocalo negro sobre dos patas y tapas de color. ms: materiales de izquierda, medio y derecha."""
    with M.en(p):
        if M.nv > 2: [M.caja((a, -d, .03), (b, d, .06 + h), m, sin="z", bd=0) for m, a, b in zip(ms, (-w, -w * .2, w * .2), (-w * .2, w * .2, w))]; return
        M.caja((-w, -d, .035), (w, d, .068), PN, sin="", bd=0); [M.caja((s * w * .84 - .03, -d * .7, -.03), (s * w * .84 + .03, d * .7, .04), PN, bd=0) for s in (-1, 1)] if M.nv < 2 else None
        for m, a, b in zip(ms, (-w, -w * .2, w * .2), (-w * .2, w * .2, w)): M.loft([[(x, y, z) for y, z in BARRA(k * d, .068, h * k)] for x, k in ((a, .78 if a == -w else 1), (a + (.05 if a == -w else .003), 1), (b - (.05 if b == w else .003), 1), (b, .78 if b == w else 1))], m, tapas=(True, True), liso=30, bd=0)
def balizas(p, w, d, m, a, h=.105, otras=()):
    """Tapa prendida de un lado de la barra (a = -1 izquierda, 1 derecha), apenas mas grande; otras: cajas sueltas (min, max)."""
    def f(M):
        with M.en(p): x0, x1 = sorted((a * w * 1.004, a * w * .2)); M.loft([[(x, y, z) for y, z in BARRA(k * d, .066, h * k, .004)] for x, k in ((x0, .80 if a < 0 else 1), (x0 + (.05 if a < 0 else .003), 1), (x1 - (.05 if a > 0 else .003), 1), (x1, .80 if a > 0 else 1))], m, tapas=(True, True), liso=30, bd=0)
        [M.caja(u, v, m, bd=0) for u, v in otras]
    return f
def ruedas(M, ejes, x, r): [M.eng("rueda_" + a + l, (s * x, y, r), None, r) for a, y in ejes for l, s in (("d", 1), ("i", -1))]

def mat_suv(c, a, b):
    if c == "L" and b == 5: return {5: VD, 6: PN, 7: VD, 8: PN, 9: VD}.get(a, P_)
    if c in "FT" and b == 5: return VD
    return PN if b < 2 and c in "LFT" else P_
def pliegue_suv(p, q):
    (i, j, k), (i2, j2, k2) = p, q
    if k == k2 == 5 and i == i2 == 2: return .6 if min(j, j2) >= 4 else .55
    if k == k2 == 5 and j == j2: return .7 if j == 4 else .55 if j == 0 else .4
    if k == k2 == 4 and i == i2 == 2 and 1 <= min(j, j2) < 10: return .5
    if k == k2 == 2 and i == i2 == 2: return .5
    if k == k2 == 7 and j == j2 == 11: return .5
    return .5 if k == k2 == 1 else 0
SUV = dict(ejes=(1.34, -1.34), r=.36, arco=.425, x=.80, y=(-2.32, 2.285), ja=(1, 8), c0=4, c1=11, mat=mat_suv, pliegue=pliegue_suv, n=dict(j=[4, 4, 4, 2, 4, 2, 1, 2, 4, 4, 4], k=[1, 2, 2, 4, 2, 4, 2], i=[4, 4]),
    Y=[1.98, 1.765, 1.34, .915, .83, .62, -.20, -.29, -.915, -1.34, -1.765, -2.10], YB={4: .84, 8: -1.04, 9: -1.15, 10: -1.76},
    W=[(1.98, .81), (1.765, .905), (1.34, .93), (.83, .93), (0, .925), (-.915, .93), (-1.34, .935), (-1.765, .92), (-2.10, .83)],
    filas=[([(1.98, .27), (.98, .25), (-.98, .255), (-2.1, .33)], .10), ([(1.98, .33), (.98, .315), (-.98, .32), (-2.1, .40)], .03), ([(1.98, .50), (.98, .47), (-.98, .48), (-2.1, .55)], .004), ([(1.98, .69), (1.72, .74), (.98, .76), (-.98, .78), (-1.72, .80), (-2.1, .82)], .014),
           ([(1.98, .82), (1.72, .91), (1.35, .95), (.87, .955), (-1.0, .985), (-2.1, 1.02)], 0), ([(1.98, .915), (1.72, .985), (1.35, 1.025), (.98, 1.045), (.84, 1.05), (-1.04, 1.10), (-1.7, 1.125), (-2.1, 1.14)], [(1.98, .035), (.98, .05), (-2.1, .05)])],
    cab=[[(.24, 1.545, .715), (.05, 1.56, .71), (-.25, 1.575, .705), (-.335, 1.575, .705), (-1.0, 1.565, .70), (-1.10, 1.56, .70), (-1.62, 1.515, .695), (-1.86, 1.485, .695)], [(.19, 1.605, .635), (.03, 1.62, .63), (-.26, 1.635, .627), (-.34, 1.635, .627), (-1.0, 1.625, .625), (-1.1, 1.62, .625), (-1.66, 1.585, .62), (-1.93, 1.555, .62)]],
    perfil=[[(2.14, .27), (2.235, .33), (2.28, .50), (2.285, .70), (2.265, .85), (2.165, .955)], [(1.84, 1.04), (1.50, 1.085), (1.23, 1.11), (1.15, 1.12)], [(.44, 1.575)], [(.35, 1.635), (.14, 1.662), (-.25, 1.68), (-.33, 1.68), (-1.0, 1.67), (-1.1, 1.665), (-1.70, 1.63), (-2.02, 1.60)], [(-2.03, 1.525), (-2.235, 1.13), (-2.27, .99), (-2.29, .80), (-2.32, .54), (-2.30, .40), (-2.21, .33)]],
    faro=([(.40, 2.26, .865), (.58, 2.2, .895), (.76, 2.0, .935), (.86, 1.80, .955)], [(.42, 2.27, .79), (.60, 2.21, .775), (.79, 2.02, .80), (.875, 1.86, .87)], [(.1, 1, .1), (.4, 1, .1), (1, .9, 0), (1, .3, 0)]), diurna=(.8, .94),
    trasera=([(.40, -2.25, 1.09), (.56, -2.22, 1.10), (.76, -2.08, 1.11), (.86, -1.86, 1.115)], [(.40, -2.27, .96), (.57, -2.25, .93), (.78, -2.10, .92), (.88, -1.95, .97)], [(.1, -1, .1), (.35, -1, 0), (1, -.9, 0), (1, -.25, 0)]),
    lentes=((.545, 2.2, .832, .038), (.665, 2.2, .848, .034)), tercera=([(-.2, -1.99, 1.575), (.2, -1.99, 1.575)], [(-.2, -2.0, 1.555), (.2, -2.0, 1.555)], (0, -1, .3)))
def suv(M):
    """Camioneta familiar inventada de 4,6 m, con molduras negras, barras de techo y porton."""
    d = SUV; c = caja_auto(M, "suv", d, None, PN, .78, .29); faros(M, c, d); traseras(M, c, d); c.pano(M, *tomas((.33, .60, .37, .845), 2.3), PN); c.pano(M, *tomas((.60, .36, .54, .52), 2.3), PN)
    with M.hasta(1): rejas(M, c, 2.3, ((.645, .335), (.695, .345), (.745, .352), (.795, .36)), "plastico_gris", .02); rejas(M, c, 2.3, ((.852, .375), (.594, .335)), "cromado", .014); [c.cinta(M, [(s * .335, 2.3, .594), (s * .375, 2.3, .852)], FR, .014, "cromado", .007) for s in (-1, 1)]; rejas(M, c, 2.3, ((.40, .58), (.44, .57), (.48, .555)), "plastico_gris", .012); rejas(M, c, 2.28, ((.345, .56),), "aluminio", .035); [(c.pano(M, [(s * .665, 2.2, .65), (s * .785, 2.02, .665)], [(s * .60, 2.2, .485), (s * .845, 1.98, .495)], (s * .6, 1, 0), PN), lente(M, c, (s * .715, 2.1, .585), (s * .6, 1, 0), .036, aro=None)) for s in (-1, 1)]
    patente(M, c, (0, 2.3, .555), FR); patente(M, c, (0, -2.3, .86), CO); c.pano(M, [(-.70, -2.2, .50), (0, -2.33, .52), (.70, -2.2, .50)], [(-.66, -2.2, .38), (0, -2.3, .37), (.66, -2.2, .38)], CO, PN); rejas(M, c, -2.3, ((.41, .5),), "aluminio", .035, CO) if M.nv < 2 else None
    with M.hasta(1): [c.pano(M, [(s * .66, -2.22, .60), (s * .80, -2.1, .60)], [(s * .66, -2.22, .56), (s * .80, -2.1, .56)], (s * .5, -1, 0), "plastico_rojo") for s in (-1, 1)]; rejas(M, c, -2.27, ((.985, .3),), "cromado", .024, CO); [punta_escape(M, c, s * .5, .34) for s in (-1, 1)]
    juntas(M, c, [([(.95, .84, 1.04), (.95, .80, .85), (.95, .79, .60), (.95, .80, .42), (.95, .76, .335)], LD, 1), ([(.95, .76, .335), (.95, -.87, .345)], LD, 1), ([(.95, -.245, 1.075), (.95, -.245, .34)], LD, 1), ([(.95, -1.10, 1.10), (.95, -1.04, .95)] + arco_junta(-1.34, .52, 50, 14, .36) + [(.95, -.835, .42), (.95, -.87, .345)], LD, 1),
        ([(.74, 2.06, .95), (.80, 1.76, 1.0), (.82, 1.35, 1.03), (.82, .95, 1.06)], (.25, 0, 1), 1, 1), ([(-.74, 2.06, .95), (-.4, 2.16, .95), (0, 2.18, .955), (.4, 2.16, .95), (.74, 2.06, .95)], (0, .8, 1), 0, 1), ([(.93, 1.80, .74), (.92, 1.84, .84), (.9, 1.86, .88)], LD, 1), ([(.40, -2.3, .72), (0, -2.32, .715)], CO, 1), ([(.39, -2.27, .955), (.40, -2.3, .72)], CO, 1), ([(.93, -1.81, .80), (.92, -1.90, .84), (.9, -1.94, .96)], LD, 1), ([(.40, -2.3, .72), (.60, -2.27, .74), (.80, -2.1, .79), (.92, -1.88, .83)], [(0, -1, 0), (.3, -1, 0), (1, -.9, 0), (1, 0, 0)], 1)]); tapa_nafta(M, c, -1.62, .98)
    burletes(M, c, [([(2, 5, 5), (2, 5, 6), (2, 6, 6), (2, 7, 6), (2, 8, 6), (2, 9, 6), (2, 10, 6), (2, 10, 5)], 1), ([(2, 4, 5), (2, 4, 6)], 1), ([(2, 4, 6), (1, 4, 6), (0, 4, 6), (-1, 4, 6), (-2, 4, 6)], 0), ([(2, 11, 5), (2, 11, 6)], 1), ([(2, 11, 6), (1, 11, 6), (0, 11, 6), (-1, 11, 6), (-2, 11, 6)], 0), ([(2, 11, 5), (1, 11, 5), (0, 11, 5), (-1, 11, 5), (-2, 11, 5)], 0)]); burletes(M, c, [([(2, 5, 5), (2, 6, 5), (2, 7, 5), (2, 8, 5), (2, 9, 5), (2, 10, 5)], 1)], .013, "cromado", .003); repisa(M, c, 4)
    limpia(M, c, [[(.12, 1.10, 1.15), (.39, 1.04, 1.18), (.68, .95, 1.18)], [(-.58, 1.08, 1.15), (-.25, 1.1, 1.18), (.05, 1.09, 1.16)]]); aleta(M, -1.62, 1.635); manijas(M, c, ((-.09, .945), (-.90, .955)))
    with M.hasta(2):   # barras de techo sobre dos apoyos
        for s in (1, -1): P = [(s * .60, y, z) for y, z in ((.02, 1.63), (-.06, 1.685), (-.3, 1.70), (-1.0, 1.692), (-1.52, 1.665), (-1.62, 1.60))]; M.cano(P, .016, "aluminio_negro", 7); [M.caja((s * .60 - .016, y - .04, 1.61), (s * .60 + .016, y + .04, z), "goma") for y, z in ((-.12, 1.69), (-1.46, 1.67))] if M.nv < 2 else None; espejo_(M, (s * .885, .60, 1.06), 1.08, P_, s)
    M.col((-.92, -2.3, .25), (.92, 2.27, 1.08)); M.col((-.74, -2.1, 1.08), (.74, .9, 1.68))

def mat_hatch(c, a, b):
    if c == "L" and b == 5: return {5: VD, 6: PN, 7: VD}.get(a, P_)
    if c in "FT" and b == 5: return VD
    return PN if b == 0 and c in "LFT" else P_
HATCH = dict(ejes=(1.275, -1.275), r=.31, arco=.365, x=.745, y=(-1.93, 2.08), ja=(1, 8), c0=4, c1=11, mat=mat_hatch, pliegue=pliegue_suv, n=dict(j=[4, 4, 4, 2, 4, 2, 1, 2, 4, 4, 4], k=[1, 2, 2, 4, 2, 4, 2], i=[4, 4]),
    Y=[1.80, 1.64, 1.275, .91, .84, .62, -.22, -.30, -.91, -1.275, -1.64, -1.76], YB={4: .86, 8: -1.02, 9: -1.20, 10: -1.52},
    W=[(1.80, .755), (1.64, .825), (1.275, .86), (.84, .865), (0, .86), (-.91, .868), (-1.275, .872), (-1.64, .845), (-1.76, .80)],
    filas=[([(1.8, .19), (.98, .18), (-.98, .185), (-1.76, .27)], .11), ([(1.8, .25), (.98, .245), (-.98, .25), (-1.76, .34)], .035), ([(1.8, .40), (.98, .42), (-.98, .43), (-1.76, .49)], .004), ([(1.8, .57), (1.6, .63), (.98, .66), (-.98, .69), (-1.76, .74)], .012),
           ([(1.8, .70), (1.6, .78), (1.275, .83), (.87, .845), (-1.0, .885), (-1.76, .94)], 0), ([(1.8, .79), (1.6, .865), (1.275, .915), (.95, .945), (.86, .95), (-1.02, 1.0), (-1.4, 1.03), (-1.76, 1.06)], [(1.8, .035), (.98, .05), (-1.76, .05)])],
    cab=[[(.17, 1.375, .635), (-.02, 1.39, .63), (-.26, 1.40, .625), (-.34, 1.40, .625), (-.90, 1.375, .625), (-1.10, 1.36, .62), (-1.36, 1.335, .615), (-1.50, 1.315, .615)], [(.12, 1.43, .555), (-.04, 1.445, .55), (-.27, 1.455, .547), (-.35, 1.455, .547), (-.90, 1.43, .547), (-1.10, 1.415, .545), (-1.39, 1.39, .54), (-1.58, 1.37, .54)]],
    perfil=[[(1.95, .19), (2.04, .25), (2.075, .40), (2.075, .56), (2.05, .70), (1.96, .82)], [(1.66, .92), (1.40, .975), (1.20, 1.01), (1.13, 1.02)], [(.37, 1.405)], [(.28, 1.455), (.06, 1.478), (-.27, 1.492), (-.35, 1.492), (-.90, 1.467), (-1.10, 1.455), (-1.42, 1.425), (-1.66, 1.40)], [(-1.665, 1.345), (-1.85, 1.05), (-1.885, .93), (-1.91, .74), (-1.93, .49), (-1.91, .34), (-1.82, .27)]],
    faro=([(.40, 2.03, .755), (.55, 1.97, .80), (.70, 1.80, .86), (.79, 1.58, .905)], [(.42, 2.05, .665), (.57, 1.99, .66), (.73, 1.82, .70), (.81, 1.66, .79)], [(.1, 1, .1), (.4, 1, .1), (1, .9, 0), (1, .3, 0)]),
    trasera=([(.45, -1.86, 1.03), (.58, -1.82, 1.04), (.72, -1.72, 1.045), (.80, -1.56, 1.05)], [(.47, -1.90, .87), (.59, -1.87, .84), (.75, -1.74, .83), (.83, -1.62, .90)], [(.1, -1, .1), (.35, -1, 0), (1, -.9, 0), (1, -.25, 0)]),
    lentes=((.565, 1.95, .735, .042),), tercera=([(-.16, -1.63, 1.385), (.16, -1.63, 1.385)], [(-.16, -1.64, 1.368), (.16, -1.64, 1.368)], (0, -1, .3)))
def hatch(M):
    """Auto chico inventado de 4 m, cinco puertas."""
    d = HATCH; c = caja_auto(M, "hatch", d, None, None, .72); faros(M, c, d); traseras(M, c, d); c.pano(M, *tomas((.36, .665, .37, .735), 2.08), PN); c.pano(M, *tomas((.52, .28, .42, .53), 2.08), PN)
    with M.hasta(1): rejas(M, c, 2.08, ((.745, .375),), "cromado", .014); rejas(M, c, 2.08, ((.32, .50), (.365, .49), (.41, .47)), "plastico_gris", .012); [(c.pano(M, [(s * .575, 1.99, .47), (s * .685, 1.86, .48)], [(s * .53, 1.99, .335), (s * .73, 1.83, .345)], (s * .6, 1, 0), PN), lente(M, c, (s * .625, 1.92, .41), (s * .6, 1, 0), .032, aro=None)) for s in (-1, 1)]
    patente(M, c, (0, 2.08, .485), FR); patente(M, c, (0, -1.92, .60), CO); c.pano(M, [(-.52, -1.88, .43), (0, -1.94, .44), (.52, -1.88, .43)], [(-.56, -1.86, .31), (0, -1.92, .31), (.56, -1.86, .31)], CO, PN)
    with M.hasta(1): [c.pano(M, [(s * .60, -1.84, .47), (s * .72, -1.76, .47)], [(s * .60, -1.84, .435), (s * .72, -1.76, .435)], (s * .5, -1, 0), "plastico_rojo") for s in (-1, 1)]; rejas(M, c, -1.88, ((.90, .11),), PN, .03, CO); punta_escape(M, c, -.44, .285, .028)
    juntas(M, c, [([(.9, .86, .94), (.9, .82, .75), (.9, .815, .50), (.9, .85, .32), (.9, .81, .268)], LD, 1), ([(.9, .81, .268), (.9, -.86, .275)], LD, 1), ([(.9, -.26, .975), (.9, -.26, .272)], LD, 1), ([(.9, -1.05, 1.0), (.9, -.99, .86)] + arco_junta(-1.275, .435, 50, 12, .31) + [(.9, -.85, .32), (.9, -.86, .275)], LD, 1),
        ([(.69, 1.88, .84), (.745, 1.6, .885), (.76, 1.25, .93), (.76, .95, .96)], (.25, 0, 1), 1, 1), ([(-.69, 1.88, .84), (-.38, 1.95, .83), (0, 1.97, .83), (.38, 1.95, .83), (.69, 1.88, .84)], (0, .8, 1), 0, 1), ([(.86, 1.655, .58), (.85, 1.67, .68), (.84, 1.675, .78)], LD, 1), ([(.455, -1.89, .86), (.46, -1.92, .52), (0, -1.935, .515)], CO, 1), ([(.86, -1.655, .66), (.84, -1.66, .80), (.83, -1.64, .89)], LD, 1), ([(.56, -1.66, 1.38), (.62, -1.72, 1.28), (.72, -1.80, 1.07)], CO, 1)]); tapa_nafta(M, c, -1.42, .90)
    burletes(M, c, [([(2, 5, 5), (2, 5, 6), (2, 6, 6), (2, 7, 6), (2, 8, 6), (2, 8, 5)], 1), ([(2, 4, 5), (2, 4, 6)], 1), ([(2, 4, 6), (1, 4, 6), (0, 4, 6), (-1, 4, 6), (-2, 4, 6)], 0), ([(2, 11, 5), (2, 11, 6)], 1), ([(2, 11, 6), (1, 11, 6), (0, 11, 6), (-1, 11, 6), (-2, 11, 6)], 0), ([(2, 11, 5), (1, 11, 5), (0, 11, 5), (-1, 11, 5), (-2, 11, 5)], 0), ([(2, 5, 5), (2, 6, 5), (2, 7, 5), (2, 8, 5)], 1)]); repisa(M, c, 4)
    limpia(M, c, [[(.12, 1.09, 1.05), (.36, 1.03, 1.08), (.62, .95, 1.08)], [(-.54, 1.08, 1.05), (-.25, 1.09, 1.08), (.04, 1.08, 1.06)]]); aleta(M, -1.3, 1.435); manijas(M, c, ((-.10, .85), (-.88, .865)))
    with M.hasta(2): [espejo_(M, (s * .825, .62, .96), .95, P_, s) for s in (1, -1)]
    M.col((-.86, -1.9, .2), (.86, 2.05, .98)); M.col((-.66, -1.75, .98), (.66, .9, 1.49))

def mat_van(c, a, b):
    if b == 5: return VD if c == "F" or c == "L" and a == 3 else P_
    return PN if b == 0 and c in "LFT" or b == 1 and (c in "FT" or c == "L" and a in (0, 9)) else P_
def pliegue_van(p, q):
    (i, j, k), (i2, j2, k2) = p, q
    if k == k2 == 5: return .85 if j == j2 == 2 else .3 if i == i2 == 2 and min(j, j2) >= 2 else .35
    if k == k2 == 2: return .5
    if j == j2 == 10 and (i == i2 == 2 or k == k2 == 8): return .45
    return .4 if j == j2 == 2 and i == i2 == 2 and max(k, k2) <= 6 else 0
VAN = dict(ejes=(1.65, -1.65), r=.35, arco=.42, x=.85, y=(-2.72, 2.62), ja=(1, 7), c0=2, c1=10, mat=mat_van, pliegue=pliegue_van, n=dict(j=[4, 4, 4, 4, 1, 2, 2, 4, 4, 2], k=[1, 2, 2, 2, 2, 4, 2, 4], i=[4, 4]),
    Y=[2.30, 2.08, 1.65, 1.22, .42, .32, -.74, -1.22, -1.65, -2.08, -2.58], YB={1: 2.04, 2: 1.80, 3: 1.63},
    W=[(2.30, .90), (2.08, .965), (1.65, .985), (1.2, .99), (-1.65, .99), (-2.2, .985), (-2.58, .955)],
    filas=[([(2.3, .30), (0, .28), (-2.58, .36)], .10), ([(2.3, .36), (0, .34), (-2.58, .42)], .03), ([(2.3, .56), (0, .54), (-2.58, .58)], 0), ([(2.3, .80), (1.2, .82), (-2.58, .84)], 0), ([(2.3, .98), (1.65, 1.02), (-2.58, 1.04)], .004), ([(2.3, 1.08), (2.04, 1.14), (1.80, 1.19), (1.4, 1.22), (.4, 1.24), (-2.58, 1.25)], [(2.3, .05), (1.8, .03), (1.2, .018), (-2.58, .016)])],
    cab=[[(1.10, 1.78, .925), (.98, 1.80, .932), (.42, 1.81, .94), (.32, 1.81, .94), (-.74, 1.81, .945), (-1.22, 1.81, .945), (-1.65, 1.81, .945), (-2.08, 1.81, .942), (-2.60, 1.79, .915)], [(.94, 2.10, .87), (.84, 2.12, .878), (.42, 2.15, .89), (.32, 2.15, .89), (-.74, 2.16, .895), (-1.22, 2.16, .895), (-1.65, 2.16, .895), (-2.08, 2.155, .892), (-2.57, 2.13, .865)],
         [(.80, 2.265, .75), (.72, 2.29, .76), (.42, 2.32, .775), (.32, 2.325, .775), (-.74, 2.335, .78), (-1.22, 2.335, .78), (-1.65, 2.335, .78), (-2.08, 2.325, .778), (-2.47, 2.30, .755)]],
    perfil=[[(2.46, .30), (2.56, .36), (2.61, .56), (2.62, .80), (2.58, .99), (2.46, 1.13)], [(2.22, 1.24), (2.00, 1.31)], [(1.22, 1.93), (1.04, 2.17)], [(.86, 2.335), (.74, 2.375), (.42, 2.41), (.32, 2.415), (-.74, 2.43), (-1.22, 2.43), (-1.65, 2.425), (-2.08, 2.41), (-2.53, 2.37)], [(-2.65, 2.17), (-2.68, 1.82), (-2.70, 1.27), (-2.71, 1.06), (-2.72, .85), (-2.725, .59), (-2.71, .43), (-2.62, .36)]],
    faro=([(.50, 2.55, 1.02), (.68, 2.47, 1.06), (.84, 2.30, 1.095), (.93, 2.12, 1.12)], [(.53, 2.58, .84), (.71, 2.5, .81), (.88, 2.33, .84), (.95, 2.20, .92)], [(.1, 1, .1), (.35, 1, .1), (1, .9, 0), (1, .35, 0)]), diurna=(.05, .16), lentes=((.62, 2.5, .935, .055), (.755, 2.4, .955, .045)),
    trasera=([(.80, -2.69, 1.60), (.915, -2.62, 1.60), (.96, -2.50, 1.59)], [(.80, -2.71, .98), (.93, -2.64, .98), (.975, -2.52, .98)], [(.15, -1, 0), (1, -.9, 0), (1, -.2, 0)]), tr=((.0, 1, .47, .53), (.08, .92, .04, .2), (.08, .92, .25, .43)), tr_pos=(.06, .94, .57, .76), tr_freno=(.06, .94, .8, .97),
    tercera=([(-.2, -2.6, 2.262), (.2, -2.6, 2.262)], [(-.2, -2.6, 2.238), (.2, -2.6, 2.238)], (0, -1, .4)))
def van(M, n="van", cambia=None):
    """Furgon inventado de 5,3 m y techo alto: ventanillas solo adelante, corrediza a la derecha y dos puertas atras."""
    d = VAN; p = (cambia or {}).get(P_, P_); c = caja_auto(M, "van", d, cambia, None, .84, .32); faros(M, c, d); traseras(M, c, d); c.pano(M, *tomas((.47, .84, .455, 1.02), 2.62), PN); c.pano(M, *tomas((.50, .385, .56, .52), 2.6), "hollin")
    with M.hasta(1): rejas(M, c, 2.62, ((.875, .465), (.985, .455)), "cromado", .012); rejas(M, c, 2.62, ((.905, .46), (.93, .46), (.955, .46)), "plastico_gris", .01); rejas(M, c, 2.6, ((.42, .5), (.455, .52), (.49, .54)), "plastico_gris", .012); [(c.pano(M, [(s * .64, 2.5, .53), (s * .79, 2.38, .53)], [(s * .64, 2.5, .40), (s * .79, 2.38, .40)], (s * .5, 1, 0), "hollin"), lente(M, c, (s * .715, 2.45, .465), (s * .5, 1, 0), .038, aro=None)) for s in (-1, 1)]
    patente(M, c, (0, 2.61, .70), FR); patente(M, c, (0, -2.72, .50), CO); [c.pano(M, [(s * .1, -2.7, 1.79), (s * .4, -2.7, 1.795), (s * .70, -2.67, 1.78)], [(s * .1, -2.7, 1.33), (s * .4, -2.7, 1.33), (s * .70, -2.68, 1.33)], CO, VD) for s in (-1, 1)]
    with M.hasta(1): [c.cinta(M, [(s * x, -2.7, z) for x, z in ((.1, 1.33), (.70, 1.33), (.70, 1.785), (.1, 1.79))], CO, .016, PN, .0024, cerrada=True) for s in (-1, 1)]; [c.pano(M, [(s * .60, -2.68, .545), (s * .74, -2.66, .545)], [(s * .60, -2.68, .505), (s * .74, -2.66, .505)], (s * .2, -1, 0), "plastico_rojo") for s in (-1, 1)]
    for s in (1, -1):   # moldura de goma de los costados y riel de la corrediza
        [c.cinta(M, [(s, a, .72), (s, b, .72)], (s, 0, 0), .11, PN, .006) for a, b in ((1.20, -1.20), (-2.10, -2.50))] if M.nv < 3 else None
    juntas(M, c, [([(1, 1.60, 1.20), (1, 1.33, 1.02), (1, 1.18, .74), (1, 1.17, .42), (1, 1.10, .36)], LD, 1), ([(1, 1.10, .36), (1, .37, .355), (1, .37, 1.83)], LD, 1), ([(1, .44, 1.83), (1, .44, .36)], LD, 1), ([(1, .37, 2.10), (1, -.78, 2.105), (1, -.78, .35), (1, .37, .355)], LD, 1), ([(1, .37, 1.83), (1, .37, 2.10)], LD, 1), ([(1, -.95, 1.20), (1, -2.42, 1.20), (1, -2.42, 2.0), (1, -.95, 2.0), (1, -.95, 1.20)], LD, 1),
        ([(-.86, 2.27, 1.13), (-.5, 2.45, 1.12), (0, 2.5, 1.12), (.5, 2.45, 1.12), (.86, 2.27, 1.13)], (0, .8, 1), 0, 1), ([(.90, 2.28, 1.10), (.93, 2.02, 1.15), (.9, 1.84, 1.24)], (.6, 0, 1), 1), ([(0, -2.7, 2.215), (0, -2.72, .60)], CO, 0), ([(-.78, -2.66, 2.20), (0, -2.66, 2.215), (.78, -2.66, 2.20)], CO, 0), ([(.785, -2.66, 2.20), (.785, -2.7, .60), (0, -2.72, .60)], CO, 1), ([(1, 2.24, .585), (1, 2.05, .59)], LD, 1)])
    with M.hasta(1):
        c.cinta(M, [(1, -.80, 1.245), (1, -2.36, 1.245)], LD, .035, "hollin", .002); c.cinta(M, [(1, -.80, 1.262), (1, -2.36, 1.262)], LD, .012, p, .010); [c.cinta(M, [(s, 1.27, 1.225), (s, .90, 1.80)], (s, 0, 0), .035, PN, .0024) for s in (-1, 1)]
        for s in (-1, 1):   # bisagras y manija de atras
            for z in (.80, 1.22, 2.02):
                with M.en(M=c.marco((s * .785, -2.68, z), CO)): M.caja((-.05, -.022, 0), (.05, .022, .018), p, ch=.005, bd=0)
        with M.en(M=c.marco((.055, -2.7, 1.10), CO)): M.caja((-.035, -.10, 0), (.035, .10, .02), PN, ch=.006, bd=0)
        with M.en(M=c.marco((.06, -2.7, .86), CO)): M.caja((-.03, -.06, 0), (.03, .06, .012), PN, bd=0)
    burletes(M, c, [([(2, 3, 5), (2, 3, 6), (2, 4, 6), (2, 4, 5), (2, 3, 5)], 1), ([(2, 2, 5), (2, 2, 6)], 1), ([(2, 2, 6), (1, 2, 6), (0, 2, 6), (-1, 2, 6), (-2, 2, 6)], 0)], .02); repisa(M, c, 2, .08); limpia(M, c, [[(.12, 1.94, 1.36), (.45, 1.86, 1.41), (.76, 1.70, 1.42)], [(-.66, 1.82, 1.34), (-.30, 1.88, 1.41), (.05, 1.89, 1.39)]]); tapa_nafta(M, c, -1.0, .96, (-1, 0, 0)); manijas(M, c, ((.60, 1.03),), PN); manija(M, c, .24, 1.03, PN)
    with M.hasta(2):   # espejos altos sobre dos brazos
        for s in (1, -1):
            with M.en((s * .955, 1.40, 1.33), esc=(1, .9, 1.75)): espejo_(M, (0, 0, 0), 1.0, PN, s)
    M.col((-.98, -2.7, .3), (.98, 2.6, 1.2)); M.col((-.94, -2.68, 1.2), (.94, 1.2, 2.42)); return c

def ambulancia(M):
    """El furgon hecho ambulancia, sin cruces ni leyendas: franja roja y amarilla, un pulso en el costado, ventanilla esmerilada y luces en el techo."""
    c = van(M, "ambulancia")
    for s in (1, -1):
        fr = lambda z0, z1, m, e, ys=(2.4, 1.6, .8, 0, -.9, -1.8, -2.62): c.pano(M, [(s, y, z1) for y in ys], [(s, y, z0) for y in ys], (s, 0, 0), m, e); fr(.875, .985, "pintura_roja", .0011); fr(1.075, 1.175, "plastico_amarillo", .0011)
        with M.hasta(2): fr(1.36, 1.98, "aluminio", .0030, (-.90, -1.42)); fr(1.385, 1.955, "vidrio_lechoso", .0046, (-.925, -1.395))
        with M.hasta(1): fr(1.30, 1.34, "pintura_roja", .0011, (-1.50, -2.5)); c.cinta(M, [(s, y, z) for y, z in ((.18, 1.62), (-.10, 1.62), (-.16, 1.70), (-.22, 1.48), (-.30, 1.93), (-.39, 1.36), (-.46, 1.66), (-.52, 1.62), (-.72, 1.62))] if s < 0 else [(s, y, z) for y, z in ((-1.55, 1.66), (-1.75, 1.66), (-1.81, 1.74), (-1.87, 1.52), (-1.95, 1.97), (-2.04, 1.40), (-2.11, 1.70), (-2.17, 1.66), (-2.35, 1.66))], (s, 0, 0), .028, "pintura_roja", .0014)
    c.pano(M, [(-.5, 2.55, 1.10), (0, 2.58, 1.12), (.5, 2.55, 1.10)], [(-.5, 2.6, 1.03), (0, 2.62, 1.03), (.5, 2.6, 1.03)], (0, 1, .3), "pintura_roja", .0012)
    c.pano(M, [(-.75, -2.7, 1.20), (0, -2.73, 1.20), (.75, -2.7, 1.20)], [(-.75, -2.7, 1.08), (0, -2.73, 1.08), (.75, -2.7, 1.08)], CO, "plastico_amarillo", .0011); c.pano(M, [(-.75, -2.7, 1.0), (0, -2.73, 1.0), (.75, -2.7, 1.0)], [(-.75, -2.7, .88), (0, -2.73, .88), (.75, -2.7, .88)], CO, "pintura_roja", .0011)
    barra_luces(M, (0, .42, 2.392), .70, .15, ("plastico_rojo", "optica", "plastico_blanco"), .12)
    for s, m in ((-1, "plastico_rojo"), (1, "plastico_blanco")): [M.caja(*q, m, ch=.006 if M.nv < 1 else 0, bd=0) for q in LADOS[s]] if M.nv < 3 else None
    with M.hasta(1): M.caja((-.35, -1.5, 2.40), (.35, -.9, 2.50), "plastico_blanco", ch=.03 if M.nv < 1 else 0, bd=0); M.varilla((.5, -.3, 2.40), (.5, -.38, 2.85), .004, PN, 4)
LADOS = {s: [(tuple(np.minimum(a, b)), tuple(np.maximum(a, b))) for a, b in (((s * .62, -2.60, 2.29), (s * .80, -2.48, 2.35)), ((s * .885, -2.20, 2.12), (s * .935, -2.02, 2.17)), ((s * .885, .10, 2.13), (s * .935, .28, 2.18)))] for s in (-1, 1)}
def mat_bus(c, a, b):
    if c in "LF" and b == 5 or c == "F" and b == 6: return VD
    if b == 0 and c in "LFT": return PN
    if c == "L" and b == 1: return "pintura_gris_osc"
    if c == "T" or c == "L" and a == 7: return BL
    return P_
def pliegue_bus(p, q):
    (i, j, k), (i2, j2, k2) = p, q
    if k == k2 and i == i2 == 2: return {5: .3, 6: .3, 7: .2, 1: .5}.get(k, 0)
    if k == k2 and j == j2 and j in (0, 8): return {1: .5, 7: .45, 8: .3}.get(k, 0)
    return .35 if j == j2 == 8 and i == i2 == 2 else 0
_R = lambda z, x, d=0.0: [(5.42 - d, z, x - .035)] + [(y, z + .01, x) for y in (3.51, 2.95, 2.39, 0, -2.39, -2.95, -3.51)] + [(-6.10 + d * .7, z, x - .022)]
BUS = dict(ejes=(2.95, -2.95), r=.48, arco=.56, x=1.07, y=(-6.33, 5.67), ja=(1, 5), c0=0, c1=8, mat=mat_bus, pliegue=pliegue_bus, lejos=250, n=dict(j=[4, 4, 4, 1, 1, 4, 4, 2], k=[1, 2, 2, 1, 1, 2, 2, 4], i=[4, 4]),
    Y=[5.42, 3.51, 2.95, 2.39, 0, -2.39, -2.95, -3.51, -6.10], W=[(5.42, 1.235), (4.9, 1.265), (3.5, 1.275), (-5.6, 1.275), (-6.10, 1.25)],
    filas=[([(5.42, .30), (-6.1, .32)], .05), ([(5.42, .37), (-6.1, .39)], .008), ([(5.42, .64), (-6.1, .64)], 0), ([(5.42, 1.0), (3.51, 1.02), (-6.1, 1.04)], 0), ([(5.42, 1.09), (3.51, 1.13), (-6.1, 1.14)], 0), ([(5.42, 1.17), (3.51, 1.22), (-6.1, 1.24)], .002)],
    cab=[_R(2.42, 1.264, .05), _R(2.68, 1.247, .09), _R(2.93, 1.11, .2)],
    perfil=[[(5.55, .30), (5.64, .37), (5.67, .64), (5.67, 1.0), (5.668, 1.09), (5.665, 1.17)], [], [(5.60, 2.46), (5.55, 2.76)], [(5.36, 3.0), (3.51, 3.055), (2.95, 3.06), (2.39, 3.06), (0, 3.06), (-2.39, 3.06), (-2.95, 3.06), (-3.51, 3.055), (-6.05, 3.0)], [(-6.28, 2.70), (-6.31, 2.42), (-6.33, 1.24), (-6.33, 1.14), (-6.33, 1.04), (-6.33, .64), (-6.30, .39), (-6.22, .32)]],
    faro=([(.66, 5.6, .86), (.88, 5.56, .87), (1.08, 5.48, .88), (1.20, 5.33, .885)], [(.70, 5.6, .67), (.90, 5.56, .67), (1.09, 5.48, .67), (1.21, 5.36, .69)], [(.1, 1, 0), (.3, 1, 0), (.8, 1, 0), (1, .5, 0)]), diurna=(.06, .16), lentes=((.83, 5.55, .775, .058), (.985, 5.5, .775, .058)),
    trasera=([(1.0, -6.3, 1.75), (1.12, -6.27, 1.75), (1.215, -6.17, 1.75)], [(1.0, -6.3, .92), (1.12, -6.27, .92), (1.215, -6.17, .92)], [(.1, -1, 0), (.3, -1, 0), (1, -.9, 0)]), tr=((0, 1, .48, .52), (.12, .88, .05, .2), (.12, .88, .26, .44)), tr_pos=(.12, .88, .56, .74), tr_freno=(.12, .88, .79, .96), tercera=([(-.3, -6.28, 2.63), (.3, -6.28, 2.63)], [(-.3, -6.28, 2.595), (.3, -6.28, 2.595)], CO))
PUERTAS = ((4.98, 3.74), (.66, -.62))
def colectivo(M):
    """Omnibus urbano inventado de 12 m, piso bajo, dos puertas a la derecha. Zocalo gris y cola blanca; el resto, en librea_auto."""
    d = BUS; c = caja_auto(M, "colectivo", d, None, PN, 1.18, .34); faros(M, c, d); traseras(M, c, d)
    # frente: parabrisas partido, cartel de ruta, parrilla y paragolpes
    with M.hasta(2): c.pano(M, [(-.98, 5.5, 2.74), (0, 5.55, 2.76), (.98, 5.5, 2.74)], [(-1.0, 5.52, 2.50), (0, 5.6, 2.51), (1.0, 5.52, 2.50)], FR, PN); c.cinta(M, [(-1.17, 5.4, 2.455), (-.6, 5.55, 2.475), (0, 5.6, 2.48), (.6, 5.55, 2.475), (1.17, 5.4, 2.455)], FR, .03, PN, .003)
    with M.hasta(1): letras(M, "27", (.55, 5.562, 2.63), (0, 1, .15), .17, "led_ambar", .002, 0, .3, bd=0); c.cinta(M, [(0, 5.66, 1.20), (0, 5.6, 2.46)], FR, .022, PN, .003); c.pano(M, *tomas((.50, .69, .52, .84), 5.67), PN); rejas(M, c, 5.67, ((.725, .5), (.765, .505), (.805, .51)), "plastico_gris", .016); rejas(M, c, 5.67, ((.335, .8),), "hollin", .02); c.cinta(M, [(-1.22, 5.4, .575), (-.6, 5.6, .575), (0, 5.67, .575), (.6, 5.6, .575), (1.22, 5.4, .575)], FR, .008, "hollin", .002); limpia(M, c, [[(-.10, 5.64, 1.24), (-.55, 5.6, 1.32), (-1.02, 5.5, 1.75)], [(1.02, 5.52, 1.24), (.55, 5.6, 1.32), (.08, 5.6, 1.72)]])
    patente(M, c, (0, 5.67, .475), FR); patente(M, c, (0, -6.33, .52), CO)
    # puertas de dos hojas y ventanas: todo recortado de la misma chapa
    for a, b in PUERTAS:
        m = (a + b) / 2; g = .055; c.pano(M, [(1.3, a, 2.5), (1.3, b, 2.5)], [(1.3, a, .39), (1.3, b, .39)], LD, "aluminio", .0025)
        for y0, y1 in ((a - g, m + .02), (m - .02, b + g)): c.pano(M, [(1.3, y0, 2.40), (1.3, y1, 2.40)], [(1.3, y0, .50), (1.3, y1, .50)], LD, VD, .0055)
        with M.hasta(1): c.cinta(M, [(1.3, m, 2.5), (1.3, m, .39)], LD, .014, "goma", .008); c.pano(M, [(1.3, a, .39), (1.3, b, .39)], [(1.3, a, .35), (1.3, b, .35)], LD, "pintura_amarilla", .004)
    V = lambda L, s: [c.cinta(M, [(s * 1.3, y, 1.235), (s * 1.3, y, 2.42)], (s, 0, 0), .055, PN, .0022) for y in L]
    with M.hasta(2): V((3.62, 2.1, .76, -.74, -2.1, -3.45, -4.8), 1); V((4.55, 3.45, 2.1, .72, -.72, -2.1, -3.45, -4.8), -1)
    with M.hasta(1): [c.cinta(M, [(s * 1.3, a, 2.08), (s * 1.3, b, 2.08)], (s, 0, 0), .028, PN, .0022) for s, L in ((1, ((3.55, 2.13), (-.8, -2.07), (-3.48, -4.77))), (-1, ((3.42, 2.13), (.69, -.69), (-2.13, -3.42)))) for a, b in L]; c.pano(M, [(1.3, 3.56, 2.38), (1.3, 2.72, 2.38)], [(1.3, 3.56, 2.16), (1.3, 2.72, 2.16)], LD, PN, .004); letras(M, "27", (1.278, 3.38, 2.27), LD, .13, "led_ambar", .002, 0, .22, bd=0)
    # cola: luneta chica, tapa del motor con rejilla y tomas de aire
    c.pano(M, [(-1.0, -6.27, 2.36), (0, -6.3, 2.38), (1.0, -6.27, 2.36)], [(-1.0, -6.28, 1.92), (0, -6.3, 1.92), (1.0, -6.28, 1.92)], CO, VD); c.pano(M, [(-.80, -6.3, 1.56), (0, -6.33, 1.56), (.80, -6.3, 1.56)], [(-.80, -6.3, 1.24), (0, -6.33, 1.24), (.80, -6.3, 1.24)], CO, PN)
    with M.hasta(1): rejas(M, c, -6.33, tuple((1.275 + i * .05, .78) for i in range(6)), "plastico_gris", .018, CO); letras(M, "27", (-.62, -6.318, 1.76), CO, .15, "led_ambar", .002, 0, .28, bd=0); c.pano(M, [(-1.3, -4.1, 1.05), (-1.3, -5.6, 1.05)], [(-1.3, -4.1, .74), (-1.3, -5.6, .74)], (-1, 0, 0), PN); [c.cinta(M, [(-1.3, -4.14, z), (-1.3, -5.56, z)], (-1, 0, 0), .016, "plastico_gris", .004) for z in (.79, .84, .89, .94, .99)]
    H = [([(1.3, y, 1.20), (1.3, y, .37)], LD, 1) for y in (2.2, -1.2, -2.2)]; juntas(M, c, H + [([(1.3, -4.4, 1.2), (1.3, -4.4, .39)], LD, 0), ([(1.3, -5.4, 1.2), (1.3, -5.4, .39)], LD, 0), ([(-1.3, .7, 1.20), (-1.3, .7, .37)], (-1, 0, 0), 0), ([(1.3, 5.2, .64), (1.3, 3.66, .64)], LD, 1), ([(1.3, 2.24, .64), (1.3, -2.24, .64)], LD, 1), ([(1.3, -3.66, .64), (1.3, -6.0, .64)], LD, 1), ([(-.88, -6.3, .70), (-.88, -6.3, 1.80), (0, -6.33, 1.80)], CO, 0), ([(.88, -6.3, .70), (.88, -6.3, 1.80), (0, -6.33, 1.80)], CO, 0), ([(-.88, -6.3, .70), (0, -6.33, .70), (.88, -6.3, .70)], CO, 0)], .007)
    # techo: equipo de aire, escotillas; espejos colgados de las esquinas; luces de galibo
    Q = lambda y, w, z: [(x, y, zz) for x, zz in ((-w, 3.0), (w, 3.0), (w * .97, z - .05), (w * .86, z), (-w * .86, z), (-w * .97, z - .05))]; M.loft([Q(1.5, .80, 3.12), Q(1.36, .86, 3.27), Q(-.86, .86, 3.27), Q(-1.0, .80, 3.12)], "plastico_blanco", tapas=(True, True), liso=35, bd=0)
    with M.hasta(1): [M.cil((x, y, 3.265), (x, y, 3.285), .24, "plastico_negro", 14, tapas="1") for y in (.9, -.4) for x in (-.4, .4)]; [M.caja((-.42, y - .4, 3.03), (.42, y + .4, 3.11), "plastico_blanco", ch=.02, bd=0) for y in (3.4, -3.9)]; [c.pano(M, [(s * x, 5.4, 2.90), (s * (x + .09), 5.4, 2.90)], [(s * x, 5.4, 2.87), (s * (x + .09), 5.4, 2.87)], (0, 1, .4), "plastico_naranja", .006) for s in (-1, 1) for x in (.82,)]
    with M.hasta(2):
        for s in (1, -1): M.cano(curva([(s * 1.10, 5.44, 2.56), (s * 1.26, 5.72, 2.60), (s * 1.36, 5.84, 2.45), (s * 1.37, 5.82, 2.26)], M.k(3, 2, 1)), .022, PN, 7); M.caja((s * 1.37 - .105, 5.775, 1.74), (s * 1.37 + .105, 5.865, 2.26), PN, ch=.03, bd=0); M.cuad((s * 1.37 - .09, 5.773, 1.77), (s * 1.37 + .09, 5.773, 1.77), (s * 1.37 + .09, 5.773, 2.23), (s * 1.37 - .09, 5.773, 2.23), "espejo", n=CO)
    M.col((-1.27, -6.3, .3), (1.27, 5.6, 3.05))
def mat_pickup(c, a, b):
    if c == "A" and a is not None and b >= 8: return None   # la caja va abierta
    if c == "L" and b == 5: return {5: VD, 6: PN, 7: VD}.get(a, P_)
    if c in "FT" and b == 5: return VD
    return PN if b == 0 and c in "LFT" or b == 1 and c in "FT" else P_
def pliegue_pickup(p, q):
    (i, j, k), (i2, j2, k2) = p, q
    if k == k2 == 5 and i == i2 == 2: return .8 if min(j, j2) >= 8 else .6 if min(j, j2) >= 4 else .55
    if k == k2 == 5 and j == j2: return .7 if j == 4 else .55 if j == 0 else .8
    if j == j2 == 12: return .75 if i == i2 == 2 else .3
    if j == j2 == 8 and min(k, k2) >= 5: return .6 if i == i2 == 2 else .4
    if k == k2 == 4 and i == i2 == 2 and 1 <= min(j, j2) < 12: return .5
    return .5 if k == k2 == 1 or k == k2 == 2 and i == i2 == 2 else 0
PICKUP = dict(ejes=(1.61, -1.61), r=.38, arco=.45, x=.81, y=(-2.80, 2.56), ja=(1, 9), c0=4, c1=8, mat=mat_pickup, pliegue=pliegue_pickup, lejos=250, n=dict(j=[4, 4, 4, 1, 2, 4, 1, 4, 1, 4, 4, 4], k=[1, 2, 2, 4, 2, 4, 2], i=[4, 4]),
    Y=[2.26, 2.06, 1.61, 1.16, 1.06, .86, .02, -.07, -.98, -1.16, -1.61, -2.06, -2.74], YB={4: 1.03},
    W=[(2.26, .83), (2.06, .915), (1.61, .945), (1.0, .94), (0, .935), (-1.16, .94), (-1.61, .945), (-2.06, .94), (-2.74, .915)],
    filas=[([(2.26, .34), (1.1, .33), (-1.1, .34), (-2.74, .44)], .10), ([(2.26, .40), (1.1, .39), (-1.1, .40), (-2.74, .50)], .03), ([(2.26, .57), (1.1, .54), (-1.1, .56), (-2.74, .62)], .004), ([(2.26, .78), (2.0, .82), (1.1, .84), (-1.1, .86), (-2.74, .88)], .010),
           ([(2.26, .93), (2.0, 1.01), (1.61, 1.045), (1.0, 1.055), (-1.0, 1.07), (-2.74, 1.08)], 0), ([(2.26, 1.02), (2.0, 1.085), (1.61, 1.12), (1.06, 1.14), (.0, 1.155), (-1.0, 1.165), (-2.74, 1.175)], [(2.26, .035), (1.1, .05), (-.9, .05), (-1.1, .022), (-2.74, .020)])],
    cab=[[(.46, 1.64, .725), (.28, 1.655, .72), (-.03, 1.67, .715), (-.115, 1.67, .715), (-.86, 1.645, .705)], [(.40, 1.70, .645), (.25, 1.715, .64), (-.04, 1.73, .637), (-.12, 1.73, .637), (-.80, 1.705, .63)]],
    perfil=[[(2.42, .34), (2.51, .40), (2.555, .57), (2.56, .78), (2.545, .95), (2.45, 1.06)], [(2.12, 1.145), (1.80, 1.185), (1.45, 1.20), (1.36, 1.205)], [(.66, 1.67)], [(.56, 1.73), (.36, 1.757), (-.03, 1.775), (-.11, 1.775), (-.84, 1.75)], [(-.93, 1.66)], [(-1.03, 1.165), (-1.16, 1.165), (-1.61, 1.17), (-2.06, 1.17), (-2.77, 1.175)], [(-2.78, 1.08), (-2.785, .88), (-2.79, .62), (-2.80, .50), (-2.72, .44)]],
    faro=([(.44, 2.53, .985), (.62, 2.47, 1.01), (.79, 2.27, 1.045), (.88, 2.06, 1.06)], [(.46, 2.54, .87), (.64, 2.48, .86), (.82, 2.28, .88), (.90, 2.12, .95)], [(.1, 1, .1), (.4, 1, .1), (1, .9, 0), (1, .3, 0)]), diurna=(.06, .18), lentes=((.585, 2.45, .935, .042), (.71, 2.35, .955, .036)),
    trasera=([(.79, -2.78, 1.135), (.88, -2.74, 1.135), (.925, -2.60, 1.135)], [(.79, -2.79, .82), (.89, -2.75, .82), (.94, -2.60, .82)], [(.2, -1, 0), (1, -.9, 0), (1, -.2, 0)]), tr=((0, 1, .46, .53), (.08, .92, .04, .20), (.08, .92, .25, .42)), tr_pos=(.06, .94, .57, .76), tr_freno=(.06, .94, .80, .97), tercera=([(-.16, -.9, 1.722), (.16, -.9, 1.722)], [(-.16, -.9, 1.702), (.16, -.9, 1.702)], (0, -1, .35)))
def pickup(M):
    """Camioneta de doble cabina inventada de 5,35 m con la caja abierta, estribos y barra cromada."""
    d = PICKUP; c = caja_auto(M, "pickup", d, None, PN, .79, .36); faros(M, c, d); traseras(M, c, d); c.pano(M, *tomas((.35, .66, .40, .965), 2.56), PN); c.pano(M, *tomas((.60, .425, .54, .59), 2.56), PN)
    with M.hasta(1): rejas(M, c, 2.56, ((.735, .375), (.80, .385), (.865, .392)), "plastico_gris", .024); rejas(M, c, 2.56, ((.972, .41), (.655, .365)), "cromado", .024); [c.cinta(M, [(s * .365, 2.56, .655), (s * .41, 2.56, .972)], FR, .022, "cromado", .006) for s in (-1, 1)]; rejas(M, c, 2.56, ((.465, .575), (.51, .56), (.555, .545)), "plastico_gris", .014); [(c.pano(M, [(s * .675, 2.46, .70), (s * .80, 2.30, .715)], [(s * .61, 2.46, .54), (s * .835, 2.285, .553)], (s * .55, 1, 0), PN), lente(M, c, (s * .735, 2.4, .63), (s * .5, 1, 0), .038, aro=None)) for s in (-1, 1)]
    patente(M, c, (0, 2.56, .60), FR); juntas(M, c, [([(.96, 1.04, 1.13), (.96, 1.0, .92), (.96, .99, .66), (.96, 1.0, .48), (.96, .96, .405)], LD, 1), ([(.96, .96, .405), (.96, -.90, .415)], LD, 1), ([(.96, -.025, 1.13), (.96, -.025, .41)], LD, 1), ([(.96, -.955, 1.14), (.96, -.945, .62), (.96, -.90, .415)], LD, 1), ([(.96, -1.02, 1.15), (.96, -1.02, .44)], LD, 1),
        ([(.76, 2.33, 1.05), (.82, 2.03, 1.10), (.84, 1.61, 1.13), (.83, 1.16, 1.15)], (.25, 0, 1), 1, 1), ([(-.76, 2.33, 1.05), (-.4, 2.44, 1.055), (0, 2.46, 1.06), (.4, 2.44, 1.055), (.76, 2.33, 1.05)], (0, .8, 1), 0, 1), ([(.775, -2.78, 1.16), (.775, -2.79, .60)], CO, 1), ([(-.775, -2.79, .60), (0, -2.8, .60), (.775, -2.79, .60)], CO, 0)]); tapa_nafta(M, c, -1.18, .98, (-1, 0, 0))
    burletes(M, c, [([(2, 5, 5), (2, 5, 6), (2, 6, 6), (2, 7, 6), (2, 8, 6)], 1), ([(2, 4, 5), (2, 4, 6)], 1), ([(2, 4, 6), (1, 4, 6), (0, 4, 6), (-1, 4, 6), (-2, 4, 6)], 0)]); burletes(M, c, [([(2, 5, 5), (2, 6, 5), (2, 7, 5), (2, 8, 5)], 1)], .013, "cromado", .003); repisa(M, c, 4)
    limpia(M, c, [[(.12, 1.32, 1.23), (.40, 1.25, 1.26), (.70, 1.15, 1.26)], [(-.60, 1.29, 1.23), (-.26, 1.32, 1.26), (.05, 1.31, 1.24)]]); manijas(M, c, ((.09, 1.01), (-.82, 1.02)), "cromado")
    # caja: piso, costados de adentro, pasarruedas, cantos de plastico y porton
    X = lambda y: llaves(d["W"])(y) - .020; YS = (-1.03, -1.6, -2.2, -2.72)[::M.k(1, 1, 1, 3)]; g = "pintura_gris_osc"; M.caja((-.76, -2.73, .74), (.76, -1.02, .76), g, bd=0); [M.loft([[(s * .76, y, .75), (s * .76, y, 1.155)][::-s] for y in YS], g, cerrado=False, liso=60, bd=0) for s in (-1, 1)]
    M.cuad((-.77, -1.02, .75), (.77, -1.02, .75), (.77, -1.02, 1.16), (-.77, -1.02, 1.16), g, n=CO); M.cuad((-.77, -2.72, .75), (.77, -2.72, .75), (.77, -2.72, 1.16), (-.77, -2.72, 1.16), P_, n=FR); [M.caja((s * .66 - .11, -2.02, .75), (s * .66 + .10, -1.20, .97), g, ch=.04 if M.nv < 2 else 0, bd=0) for s in (-1, 1)] if M.nv < 3 else None
    [M.loft([[(s * .735, y, 1.150), (s * .735, y, 1.192), (s * (X(y) - .012), y, 1.192), (s * (X(y) + .006), y, 1.178), (s * (X(y) + .006), y, 1.150)][::-s] for y in YS], PN, tapas=(True, True), liso=0, bd=0) for s in (-1, 1)]; M.caja((-.775, -2.795, 1.150), (.775, -2.71, 1.186), PN, bd=0); M.caja((-.775, -1.045, 1.150), (.775, -.985, 1.182), PN, bd=0)
    with M.hasta(1):
        [M.caja((x - .02, -2.70, .76), (x + .02, -1.04, .772), g, bd=0) for x in np.linspace(-.48, .48, 7)] if M.nv < 1 else None; c.pano(M, [(-.24, -2.79, 1.06), (.24, -2.79, 1.06)], [(-.24, -2.79, .94), (.24, -2.79, .94)], CO, PN); M.caja((-.12, -2.80, .985), (.12, -2.79, 1.03), "cromado", bd=0)
        P = [(s * x, y, z) for s, L in ((-1, ((.70, -1.62, 1.17), (.69, -1.22, 1.62), (.60, -1.16, 1.70))), (1, ((.60, -1.16, 1.70), (.69, -1.22, 1.62), (.70, -1.62, 1.17)))) for x, y, z in L]; M.cano(P, .032, "cromado", 9, tapas=False); [M.cano([(s * .70, -1.12, 1.17), (s * .665, -1.16, 1.60)], .026, "cromado", 8, tapas=False) for s in (-1, 1)]
        for s in (-1, 1): M.cano([(s * .86, 1.10, .37), (s * .93, 1.0, .355), (s * .93, -1.0, .355), (s * .86, -1.10, .37)], .036, "aluminio_negro", 8); [M.caja((s * .93 - .045, a, .385), (s * .93 + .035, b, .396), "goma", bd=0) for a, b in ((.25, .75), (-.70, -.20))]
    # paragolpes trasero cromado con escalon y patente
    M.loft([[(x, y, z) for y, z in ((-2.74 + k, .46), (-2.865 + k, .48), (-2.875 + k, .62), (-2.76 + k, .645))][::-1] for x, k in ((-.90, .10), (-.80, .01), (-.28, 0), (.28, 0), (.80, .01), (.90, .10))[M.k(0, 0, 0, 1)::M.k(1, 1, 1, 3)]], "cromado", tapas=(True, True), liso=30, bd=0); M.caja((-.26, -2.868, .642), (.26, -2.72, .652), PN, bd=0) if M.nv < 3 else None
    pon_patente(M, marco_pared((0, -2.874, .55), CO), True)
    with M.hasta(2): [espejo_(M, (s * .895, .83, 1.17), 1.2, P_, s) for s in (1, -1)]
    M.varilla((-.80, 1.22, 1.14), (-.80, 1.10, 1.75), .004, PN, 4) if M.nv < 2 else None
    M.col((-.93, -2.8, .3), (.93, 2.5, 1.15)); M.col((-.72, -1.0, 1.15), (.72, .95, 1.77))

def mat_cabina(c, a, b):
    if c == "F" and b == 5 or c == "L" and b == 5 and a in (1, 2): return VD
    if c == "F" and b < 3 or c == "L" and a == 0 and b < 3 or b == 0: return "pintura_gris_osc"
    return P_
def pliegue_cabina(p, q):
    (i, j, k), (i2, j2, k2) = p, q
    if j == j2 == 4: return .8 if i == i2 == 2 or k == k2 == 8 else 0
    if k == k2 == 3 and j == j2 == 0: return .6
    if k == k2 == 3 and i == i2 == 2 and max(j, j2) <= 1: return .6
    if k == k2 == 5: return .5 if i == i2 == 2 else .35
    return .5 if k == k2 == 1 else 0
CAMION = dict(ejes=(2.30, -2.30), arcos=(2.30,), r=.48, arco=.56, x=1.0, y=(1.66, 3.66), ja=(1,), c0=0, c1=4, mat=mat_cabina, pliegue=pliegue_cabina, lejos=170, n=dict(j=[4, 4, 4, 1], k=[1, 2, 2, 2, 2, 4, 2, 2], i=[4, 4]),
    Y=[3.44, 2.86, 2.30, 1.74, 1.66], YB={1: 3.16, 2: 2.62, 3: 2.02}, W=[(3.44, 1.085), (3.1, 1.13), (2.3, 1.145), (1.66, 1.145)],
    filas=[([(3.44, .40), (1.66, .42)], .05), ([(3.44, .47), (1.66, .49)], .010), ([(3.44, .74), (1.66, .74)], 0), ([(3.44, 1.0), (1.66, 1.02)], 0), ([(3.44, 1.28), (1.66, 1.30)], 0), ([(3.44, 1.56), (3.1, 1.58), (1.66, 1.60)], .004)],
    cab=[[(3.32, 2.20, 1.055), (3.02, 2.24, 1.075), (2.56, 2.25, 1.08), (2.02, 2.25, 1.08), (1.66, 2.24, 1.07)], [(3.21, 2.47, 1.0), (2.96, 2.51, 1.02), (2.54, 2.52, 1.025), (2.02, 2.52, 1.025), (1.66, 2.50, 1.015)], [(3.06, 2.62, .86), (2.90, 2.645, .875), (2.52, 2.655, .88), (2.02, 2.655, .88), (1.67, 2.64, .87)]],
    perfil=[[(3.56, .40), (3.625, .47), (3.65, .74), (3.645, 1.0), (3.62, 1.28), (3.585, 1.56)], [], [(3.445, 2.25), (3.33, 2.53)], [(3.17, 2.675), (2.92, 2.70), (2.52, 2.712), (2.02, 2.712), (1.65, 2.695)], [(1.64, 2.50), (1.64, 2.24), (1.64, 1.60), (1.64, 1.30), (1.64, 1.02), (1.64, .74), (1.64, .49), (1.64, .42)]],
    faro=([(.66, 3.62, .90), (.85, 3.57, .90), (1.0, 3.48, .90), (1.09, 3.34, .895)], [(.68, 3.62, .66), (.86, 3.57, .66), (1.01, 3.48, .66), (1.10, 3.34, .68)], [(.1, 1, 0), (.3, 1, 0), (.8, 1, 0), (1, .5, 0)]), diurna=(.06, .16), lentes=((.79, 3.55, .79, .062), (.945, 3.5, .79, .05)))
CAJA = (1.20, -5.44, 1.56, 1.10, 3.32)   # medio ancho, y de atras, y de adelante, piso y techo de la caja
COLAS = lambda s: [((s * .80, -5.495, .80), (s * 1.06, -5.44, .94))]
def camion(M):
    """Camion de reparto inventado de 9,1 m: cabina adelantada en librea_auto, bastidor a la vista y caja cerrada de 7 m con dos puertas atras."""
    d = CAMION; c = casco("camion"); c.dibujar(M); ruedas(M, [("D", 2.30), ("T", -2.30)], d["x"], d["r"]); pasarruedas(M, c, d, P_, None); faros(M, c, d); f = "pintura_gris_osc"; n = "aluminio_negro"; M.caja((-1.06, 2.88, .42), (1.06, 3.40, .46), "hollin", bd=0); M.caja((-.5, 1.70, .60), (.5, 3.40, .64), "hollin", bd=0)
    # frente: parrilla, paragolpes, patente, juntas, limpiaparabrisas y visera
    c.pano(M, *tomas((.62, 1.02, .66, 1.30), 3.65), PN); c.pano(M, *tomas((.46, .56, .46, .74), 3.65), "hollin"); patente(M, c, (0, 3.65, .82), FR)
    with M.hasta(1): rejas(M, c, 3.64, tuple((1.065 + i * .062, .60) for i in range(4)), "plastico_gris", .022); rejas(M, c, 3.63, ((1.325, .68),), "cromado", .022); rejas(M, c, 3.65, ((.60, .45), (.65, .45), (.70, .45)), "plastico_gris", .014); [lente(M, c, (s * .74, 3.6, .56), (s * .3, 1, 0), .046, aro=None) for s in (-1, 1)]; limpia(M, c, [[(.10, 3.6, 1.62), (.50, 3.57, 1.66), (.96, 3.42, 1.72)], [(-.86, 3.45, 1.62), (-.42, 3.58, 1.66), (.02, 3.6, 1.70)]])
    juntas(M, c, [([(1.2, 3.30, 1.52), (1.2, 3.17, 1.36), (1.2, 2.97, 1.05), (1.2, 2.95, .98)], LD, 1), ([(1.2, 1.80, 2.36), (1.2, 1.80, 1.0)], LD, 1), ([(1.2, 3.22, 2.36), (1.2, 1.80, 2.37)], LD, 1), ([(-1.05, 3.45, 1.0), (-.6, 3.6, 1.0), (0, 3.65, 1.0), (.6, 3.6, 1.0), (1.05, 3.45, 1.0)], FR, 0), ([(-1.02, 3.44, 1.44), (0, 3.6, 1.44), (1.02, 3.44, 1.44)], FR, 0)])
    burletes(M, c, [([(2, 1, 5), (2, 1, 6), (2, 2, 6), (2, 3, 6), (2, 3, 5), (2, 2, 5), (2, 1, 5)], 1), ([(2, 0, 5), (2, 0, 6)], 1), ([(2, 0, 6), (1, 0, 6), (0, 0, 6), (-1, 0, 6), (-2, 0, 6)], 0), ([(2, 0, 5), (1, 0, 5), (0, 0, 5), (-1, 0, 5), (-2, 0, 5)], 0)], .024); manijas(M, c, ((1.98, 1.36),), PN)
    with M.hasta(1):
        c.cinta(M, [(1.2, 2.58, 1.60), (1.2, 2.58, 2.24)], LD, .018, PN, .003); c.cinta(M, [(-1.2, 2.58, 1.60), (-1.2, 2.58, 2.24)], (-1, 0, 0), .018, PN, .003); [M.cano([(s * 1.15, 3.24, 1.66), (s * 1.185, 3.28, 1.74), (s * 1.185, 3.22, 2.16), (s * 1.12, 3.19, 2.22)], .013, PN, 6) for s in (-1, 1)]
        [M.caja((s * 1.13 - .12, 2.92, .50), (s * 1.13 + .03, 3.30, .53), "aluminio", bd=.3) for s in (-1, 1)]; [c.pano(M, [(s * 1.12, 3.33, 1.22), (s * 1.16, 3.18, 1.22)], [(s * 1.12, 3.33, 1.10), (s * 1.16, 3.18, 1.10)], (s, .4, 0), "plastico_naranja", .004) for s in (-1, 1)]
    with M.hasta(2):   # espejos y deflector del techo
        for s in (-1, 1): M.cano([(s * 1.12, 3.24, 2.28), (s * 1.30, 3.36, 2.30), (s * 1.34, 3.36, 2.18)], .016, PN, 6); M.cano([(s * 1.13, 3.27, 1.70), (s * 1.30, 3.36, 1.70), (s * 1.34, 3.36, 1.78)], .016, PN, 6) if M.nv < 2 else None; M.caja((s * 1.35 - .10, 3.325, 1.72), (s * 1.35 + .10, 3.41, 2.24), PN, ch=.028 if M.nv < 2 else 0, bd=0); M.cuad((s * 1.35 - .085, 3.323, 1.75), (s * 1.35 + .085, 3.323, 1.75), (s * 1.35 + .085, 3.323, 2.21), (s * 1.35 - .085, 3.323, 2.21), "espejo", n=CO)
    S = lambda y, z, w, b: [(-w, y, b), (w, y, b), (w * .97, y, z - .05), (w * .86, y, z), (-w * .86, y, z), (-w * .97, y, z - .05)]; M.loft([S(2.86, 2.74, .84, 2.66), S(2.60, 2.95, .90, 2.66), S(2.20, 3.17, .95, 2.66), S(1.80, 3.27, .98, 2.66)][::M.k(1, 1, 1, 3)], P_, tapas=(True, True), liso=30, bd=0)
    # bastidor: largueros, travesanos, tanques, guardabarros, barras laterales, eje y rueda interior
    for s in (-1, 1): M.caja((s * .43 - .035, -5.38, .80), (s * .43 + .035, 1.80, 1.02), n, bd=.2)
    with M.hasta(2):
        M.caja((.62, .35, .52), (1.08, 1.50, .92), "aluminio", ch=.06 if M.nv < 2 else 0, bd=.3); M.caja((-1.08, .75, .55), (-.62, 1.45, .92), f, ch=.02 if M.nv < 1 else 0, bd=.3); M.torno([(0, 0), (.15, .03), (.16, .06), (.16, .94), (.15, .97), (0, 1.0)], n, 12, c=(-.84, -.35, .72), eje=(0, 1, 0), bd=.3)
        for s in (-1, 1): G = np.linspace(12, 168, M.k(9, 6, 4)); M.tela([[(s * 1.17, -2.30 + .60 * math.cos(a * RAD), .48 + .60 * math.sin(a * RAD)), (s * .66, -2.30 + .60 * math.cos(a * RAD), .48 + .60 * math.sin(a * RAD))][::s] for a in G], PN, .006, 60, bd=0); M.cil((s * .56, -2.30, .48), (s * .82, -2.30, .48), .475, "goma", M.k(22, 14, 9), tapas="01", bd=0)
        for s in (-1, 1): [M.caja((s * 1.14 - .018, a, z), (s * 1.14 + .018, b, z + .10), "aluminio", bd=.4) for a, b in ((-1.55, .20), (-5.10, -3.05)) for z in (.52, .76)]
        M.cil((-.56, -2.30, .48), (.56, -2.30, .48), .075, f, 8, tapas=""); M.torno([(0, -.16), (.12, -.13), (.19, -.05), (.19, .05), (.12, .13), (0, .16)], f, 12, c=(0, -2.30, .48), eje=(0, 1, 0), bd=.3); M.varilla((0, -2.2, .52), (0, 1.75, .74), .045, f, 7)
    with M.hasta(1): [M.caja((-.40, y - .03, .84), (.40, y + .03, .98), n, bd=0) for y in (-5.1, -3.6, -1.0, .2)]; [M.caja((s * 1.10 - .02, y - .025, .60), (s * 1.10 + .02, y + .025, 1.08), n, bd=0) for s in (-1, 1) for y in (-1.45, .10, -5.0, -3.15)]; [M.caja((s * .90 - .24, -3.02, .28), (s * .90 + .24, -3.005, .86), "goma", bd=0) for s in (-1, 1)]; M.caja((-.35, 1.0, .55), (.35, 2.7, .95), n, ch=.05, bd=0); [M.viga((s * .43, -3.0, .74), (s * .43, -1.6, .74), .07, .07, n, UP) for s in (-1, 1)]
    # caja
    w, y0, y1, z0, z1 = CAJA; b, al = BL, "aluminio"; M.caja((-w + .02, y0 + .02, z0), (w - .02, y1 - .02, z1 - .015), b, bd=.15); e = .045 * M.gr ** .4
    with M.hasta(2):
        [M.caja((sx * (w - e / 2) - e / 2, y - e / 2, z0 - .04), (sx * (w - e / 2) + e / 2, y + e / 2, z1), al, bd=.4) for sx in (-1, 1) for y in (y0 + e / 2, y1 - e / 2)]; [M.caja((sx * (w - .02) - .022, y0 + e, a), (sx * (w - .02) + .022, y1 - e, a + h), al, sin="yY", bd=.4) for sx in (-1, 1) for a, h in ((z0 - .04, .13), (z1 - .09, .09))]
        [M.caja((-w + e, y - .022, a), (w - e, y + .022, a + h), al, sin="xX", bd=.4) for y in (y0 + .022, y1 - .022) for a, h in ((z0 - .04, .13), (z1 - .09, .09))]
    M.caja((-w + .02, y0 + .02, z0 - .035), (w - .02, y1 - .02, z0), n, sin="Z", bd=0)
    for s in (-1, 1):   # franjas de los costados en el color de la cabina y cinta reflectante
        K = [(-3.9, -2.9), (-2.6, -2.2)]; x = s * (w - .02 + .0012 * M.gr ** 2); [M.poli3([(x, a - .55, z0 + .09), (x, b_ - .55, z0 + .09), (x, b_ + .55, z1 - .09), (x, a + .55, z1 - .09)][::s], P_) for a, b_ in K]
        with M.hasta(1): [M.caja((s * (w + .0025) - .001, y0 + .08 + i * .62, z0 - .012), (s * (w + .0025) + .001, y0 + .08 + i * .62 + .30, z0 + .038), "reflectante" if i % 2 else "plastico_rojo", bd=0) for i in range(11)]; [M.caja((s * (w - .0195) - .001, y - .004, z0 + .09), (s * (w - .0195) + .001, y + .004, z1 - .09), "hollin", bd=0) for y in (-3.7, -1.94, -.18)] if M.nv < 1 else None; [M.caja((s * (w + .012) - .012, y - .035, z), (s * (w + .012) + .012, y + .035, z + .035), "plastico_naranja", bd=0) for y in (1.3, -1.9, -5.1) for z in (z1 - .06,)]
    # puertas de atras con cuatro barras de cierre, defensa y luces
    with M.hasta(1):
        yb = y0 + .0185; M.caja((-.006, yb - .002, z0 + .09), (.006, yb + .002, z1 - .09), "hollin", bd=0)
        for s in (-1, 1):
            for x in (.22, .82): M.cil((s * x, y0 - .008, z0 + .02), (s * x, y0 - .008, z1 - .03), .013, "acero", 7, tapas=""); [M.caja((s * x - .035, y0 - .022, z - .03), (s * x + .035, y0 + .02, z + .03), "acero", bd=.4) for z in (z0 + .03, z0 + .62, z1 - .65, z1 - .04)]; M.caja((s * x - .02, y0 - .034, z0 + .50), (s * x + .30, y0 - .020, z0 + .54), "acero", bd=.4)
            [M.caja((s * (w - .10) - .07, y0 - .008, z - .035), (s * (w - .10) + .07, y0 + .02, z + .035), "acero", bd=.4) for z in (z0 + .28, (z0 + z1) / 2, z1 - .28)]; [M.caja((s * (.30 + i * .24) - .10, y0 - .0015, z0 - .012), (s * (.30 + i * .24) + .10, y0 + .001, z0 + .038), "reflectante" if i % 2 else "plastico_rojo", bd=0) for i in range(4)]; M.caja((s * 1.0 - .05, y0 - .012, z1 - .07), (s * 1.0 + .05, y0, z1 - .03), "plastico_rojo", bd=0)
    M.caja((-1.12, y0 - .05, .50), (1.12, y0 + .02, .66), f, ch=.01 if M.nv < 1 else 0, bd=.3); [M.caja((s * .60 - .04, y0 - .02, .60), (s * .60 + .04, y0 + .10, 1.02), f, bd=.3) for s in (-1, 1)] if M.nv < 3 else None; M.caja((-1.10, y0 - .02, .78), (1.10, y0 + .03, .96), f, bd=.3)
    for s in (-1, 1):
        for a, b_ in COLAS(s): a, b_ = np.minimum(a, b_), np.maximum(a, b_); M.caja(a, b_, "plastico_rojo", ch=.008 if M.nv < 1 else 0, bd=0); M.caja((a[0] if s > 0 else b_[0] - .05, a[1] - .002, a[2] + .01), (a[0] + .05 if s > 0 else b_[0], a[1] + .004, b_[2] - .01), "optica", bd=0) if M.nv < 2 else None; M.caja((min(s * 1.0, s * 1.05), a[1] - .002, a[2] + .01), (max(s * 1.0, s * 1.05), a[1] + .004, b_[2] - .01), "plastico_naranja", bd=0) if M.nv < 2 else None
    pon_patente(M, marco_pared((0, y0 - .021, .87), CO), True)
    M.col((-1.14, 1.66, .4), (1.14, 3.6, 2.7)); M.col((-w, y0, z0), (w, y1, z1)); M.col((-1.1, y0, .5), (1.1, 1.6, z0))
def camion_luz(freno):
    def f(M):
        if not freno: d = CAMION; c = casco("camion"); optica(M, c, dentro(d["faro"], .06, .97, .04, .18), "luz_blanca", .0056); [lente(M, c, (s * x, y, z), (s * .3, 1, 0), q * .95, "luz_blanca", None, .008) for s in (-1, 1) for x, y, z, q in d["lentes"][:1]]; w, y0, y1, z0, z1 = CAJA; [M.caja((s * 1.0 - .045, y0 - .0145, z1 - .066), (s * 1.0 + .045, y0 - .01, z1 - .034), "led_rojo", bd=0) for s in (-1, 1)]; [M.caja((s * (w + .025) - .002, y - .03, z1 - .056), (s * (w + .025) + .002, y + .03, z1 - .029), "led_ambar", bd=0) for s in (-1, 1) for y in (1.3, -1.9, -5.1)]
        for s in (-1, 1):
            for a, b in COLAS(s): x0, x1 = sorted((s * .86, s * .99)); z = (a[2] + b[2]) / 2; M.caja((x0, a[1] - .004, z + .005 if not freno else a[2] + .01), (x1, a[1], b[2] - .01 if not freno else z - .005), "led_rojo", bd=0)
    return f

# ================================================================= vehiculos: moto y bicicleta con quien las maneja
def dos_huesos(a, c, l1, l2, polo):
    """Codo o rodilla entre a y c, doblado hacia 'polo'."""
    a, c = V3(*a), V3(*c); v = c - a; L = min(float(np.linalg.norm(v)), (l1 + l2) * .995); e = _u(v); k = (l1 * l1 - l2 * l2 + L * L) / (2 * L); p = V3(*polo); p = _u(p - e * (p @ e)); return a + e * k + p * math.sqrt(max(0, l1 * l1 - k * k))
def jinete(M, cad, hom, cab, manos, pies, ropa, mano="piel_media", codo=(1, -.35, -.55), rod=(.35, 1, .35), ancho=1.0, punta=0.0):
    """Persona sentada manejando, mirando a +Y. cad, hom, cab: (y, z) de la cadera, los hombros y el medio de la cabeza; manos: (x, y, z) de la derecha;
    pies: tobillo derecho y tobillo izquierdo. ropa: materiales de arriba, abajo, zapato y suela."""
    ar, ab, za, su = ropa; C_, H_ = V3(0, *cad), V3(0, *hom); L = np.linalg.norm(H_ - C_); e = _u(H_ - C_); fr = V3(0, e[2], -e[1]); n = M.k(14, 9, 6, 5); A = np.arange(n) * TAU / n + (TAU / 4 if n % 2 else TAU / n / 2)
    def aro(t, w, d, o=0.0, atras=1.0): c = C_ + e * t * L + fr * (o - .030 * math.sin(math.pi * min(1, max(0, t)))); return [c + V3(w * ancho * math.copysign(abs(math.cos(a)) ** .82, math.cos(a)), 0, 0) + fr * d * (1 if math.sin(a) > 0 else atras) * math.copysign(abs(math.sin(a)) ** .9, math.sin(a)) for a in A]
    M.loft([aro(-.20, .105, .10, -.01), aro(-.13, .165, .125, -.01), aro(.05, .176, .125, 0), aro(.2, .160, .11, .005)][::M.k(1, 1, 3)], ab, liso=75, tapas=(True, False), bd=0)
    M.loft([aro(.02, .184, .134, 0), aro(.10, .182, .132, .005), aro(.38, .166, .118, .012), aro(.68, .188, .122, .018, 1.05), aro(.90, .196, .108, .004, 1.1), aro(1.02, .150, .082, -.006), aro(1.10, .068, .060, .004), aro(1.16, .060, .056, .010)][::M.k(1, 1, 2)], ar, liso=75, tapas=(True, True), bd=0)
    k = V3(0, *cab); M.cano([H_ + e * .035, k + (0, -.012, -.07)], .052, mano if ropa[1] != ropa[0] else ar, 8, tapas=False) if M.nv < 3 else None
    for s in (1, -1):
        S = H_ + V3(s * .165 * ancho, 0, .0) + e * -.012; W = V3(manos[0] * s, *manos[1:]); E = dos_huesos(S, W, .285, .262, (s * codo[0], codo[1], codo[2])); v = _u(W - E); W_ = W - v * .055
        h_ = _u(E - S); P = [S + V3(-s * .085, 0, -.008), S + V3(-s * .030, 0, .010), S + h_ * .022 + V3(s * .004, 0, .004), S + h_ * .075, S + (E - S) * .6, E - h_ * .03, E + v * .03, E + (W_ - E) * .55, W_]; R = [.052, .061, .066, .064, .055, .050, .049, .044, .036]; q = M.k(1, 1, 2, 4); M.cano(P[::q], [x / M.gr ** .6 for x in R[::q]], ar, 9, tapas=False)
        with M.hasta(2), M.en(M=C._marco(W - v * .035, W + v * .05)[0]): M.esfera((0, 0, .03), .047, mano, 9, (.82, .95, 1.25))
        J = C_ + V3(s * .088, .01, .0); T = V3(s * abs(pies[0][0] if s > 0 else pies[1][0]), *(pies[0][1:] if s > 0 else pies[1][1:])); G = dos_huesos(J, T, .435, .425, (s * rod[0], rod[1], rod[2])); u, w = _u(G - J), _u(T - G)
        P = [J - V3(s * .03, .05, .0), J + u * .04, J + (G - J) * .55, G - u * .035, G + w * .045, G + (T - G) * .4, G + (T - G) * .8, T + w * .01]; R = [.088, .096, .080, .064, .060, .063, .048, .050]; P, R = [(q[0:] if M.nv < 2 else q[1::2] if M.nv < 3 else [q[1], q[3], q[7]]) for q in (P, R)]; M.cano(P, [x / M.gr ** .6 for x in R], ab, 10, tapas=False)
        # zapato: se achata hacia la punta
        g = punta * RAD; f = V3(s * .10, math.cos(g), -math.sin(g)); f = _u(f); x = _u(np.cross(f, UP)); z = np.cross(x, f); o = T - z * .078; sec = lambda d, w_, h, b=0.0: [o + f * d + x * a_ * w_ + z * h_ for a_, h_ in ((-1, b), (1, b), (1, h * .45), (.72, h * .92), (0, h), (-.72, h * .92), (-1, h * .45))]
        if M.nv > 2: M.loft([[o + f * d + x * a_ * .044 + z * h_ for a_, h_ in ((-1, 0), (1, 0), (1, h), (-1, h))][::-1] for d, h in ((-.08, .09), (.18, .035))], za, tapas=(True, True), liso=0, bd=0); continue
        M.loft([sec(*q_)[::-1] for q_ in ((-.085, .030, .07, .012), (-.06, .038, .10), (.0, .041, .105), (.07, .045, .072), (.14, .047, .05, .004), (.185, .034, .036, .014))[::M.k(1, 1, 2)]], za, tapas=(True, True), liso=65, bd=0)
        with M.hasta(0): M.loft([[o + f * d + x * a_ * w_ + z * h_ for a_, h_ in ((-1, -.016 + b), (1, -.016 + b), (1, .004 + b), (-1, .004 + b))][::-1] for d, w_, b in ((-.088, .033, .008), (-.04, .042, 0), (.07, .049, 0), (.14, .050, .002), (.19, .034, .014))], su, tapas=(True, True), liso=0, bd=0)
def casco_moto(M, p, m, inc=8):
    """Casco integral con visera oscura."""
    n = M.k(20, 14, 8, 6); A = np.arange(n) * TAU / n + TAU / n / 2; Z = ((-.138, .080, .078, .080), (-.128, .102, .140, .100), (-.086, .118, .165, .122), (-.040, .127, .164, .140), (.0, .130, .158, .148), (.040, .129, .149, .150), (.074, .119, .130, .140), (.106, .088, .096, .108), (.122, .046, .050, .058))[::M.k(1, 1, 2, 4)]
    with M.en(p, rx=-inc):
        S = [[(w * math.cos(a), (f if math.sin(a) > 0 else b) * math.sin(a), z) for a in A] for z, w, f, b in Z]; vis = lambda i, j: VD if -.045 < (Z[i][0] + Z[i + 1][0]) / 2 < .062 and math.sin((A[j] + A[(j + 1) % n]) / 2 if j < n - 1 else 0) > .30 else m; M.loft(S, m, liso=60, tapas=(True, True), mats=vis, bd=0)
        with M.hasta(1): [M.cil((s * .122, .035, .008), (s * .136, .035, .008), .020, PN, 8, tapas="1") for s in (-1, 1)]; M.cuad((-.030, .1650, -.100), (.030, .1650, -.100), (.028, .1672, -.070), (-.028, .1672, -.070), "hollin", n=FR)
def cabeza_casco(M, p, piel, pelo, m):
    """Cabeza con casco de bicicleta y anteojos."""
    n = M.k(16, 10, 7, 5); A = np.arange(n) * TAU / n + (TAU / n / 2 if n % 2 == 0 else TAU / 4); Z = ((-.118, .030, .052, .010), (-.100, .046, .080, .030), (-.055, .064, .092, .058), (-.012, .073, .094, .088), (.030, .076, .096, .098), (.075, .072, .088, .094), (.105, .050, .06, .07))[::M.k(1, 1, 2, 2)]
    with M.en(p):
        S = [[(w * math.cos(a), (f if math.sin(a) > 0 else b) * math.sin(a), z) for a in A] for z, w, f, b in Z]; M.loft(S, piel, liso=70, tapas=(True, True), mats=lambda i, j: pelo if math.sin((A[j] + A[(j + 1) % n]) / 2 if j < n - 1 else (A[0] + A[-1]) / 2 + math.pi) < -.15 and Z[i][0] > -.07 else piel, bd=0)
        with M.hasta(1): M.loft([[(-.010, .088, .012), (.010, .088, .012), (0, .096, .014)], [(-.016, .088, -.034), (.016, .088, -.034), (0, .122, -.030)]][::-1], piel, tapas=(True, True), liso=50, bd=0); [M.esfera((s * .076, -.005, -.010), .026, piel, 7, (.35, .75, 1.15)) for s in (-1, 1)]; M.loft([[((w + .004) * math.cos(a), (f + .006) * math.sin(a), z) for a in np.linspace(.62, math.pi - .62, 9)] for z, w, f in ((-.004, .074, .095), (.028, .076, .097))], VD, cerrado=False, liso=60, bd=0)
        k = M.k(18, 12, 8, 6); A2 = np.arange(k) * TAU / k + TAU / k / 2; Q = ((.040, .098, .128, .124), (.062, .101, .134, .130), (.100, .090, .118, .122), (.134, .058, .078, .088), (.146, .020, .026, .034))[::M.k(1, 1, 2, 2)]; H = [[(w * math.cos(a), (f if math.sin(a) > 0 else b) * math.sin(a) - .006, z - .012 * math.sin(a)) for a in A2] for z, w, f, b in Q]; M.loft(H, m, liso=50, tapas=(True, True), mats=(lambda i, j: PN if 1 <= i <= 2 and j % 3 == 1 else m) if M.nv < 2 else None, bd=0)
        with M.hasta(0): [M.cano([(s * .088, .02, .045), (s * .078, .02, -.05), (s * .03, .045, -.122)], .004, PN, 4, tapas=False) for s in (-1, 1)]
def ciclista(M):
    """Bicicleta con su ciclista; las ruedas van puestas (sin enganches). La campera toma el color que elige el juego."""
    bici(M, "pintura_negra", 48, 0); P = V3(*BICI["P"]); b = lambda g: P + V3(0, .17 * math.cos(g * RAD) - .115, .17 * math.sin(g * RAD) + .095); d, i = b(48), b(228)
    jinete(M, (-.285, 1.01), (-.075, 1.475), (.005, 1.675), (.285, .20, 1.045), ((.125, d[1], d[2]), (.125, i[1], i[2])), ("nylon_librea", "jean_osc", "cuero_blanco", "goma"), "piel_media", punta=6); cabeza_casco(M, (0, .012, 1.672), "piel_media", "pelo_castano", "plastico_blanco")
    e = _u(V3(0, .21, .465)); f = V3(0, e[2], -e[1]); c = V3(0, -.285, 1.01) + e * .16 - f * .135; S = lambda t, w, a, z: [c + e * t + V3(x * w, 0, 0) - f * y for x, y in ((-1, -.02), (1, -.02), (1.0, a * .7), (.8, a), (-.8, a), (-1.0, a * .7))]   # mochila
    M.loft([S(.0, .115, .07, 0), S(.03, .14, .13, 0), S(.28, .145, .145, 0), S(.36, .12, .11, 0), S(.385, .08, .06, 0)][::-M.k(1, 1, 2)], "tela_gris", tapas=(True, True), liso=35, bd=0)
    with M.hasta(1): M.loft([[p - f * .004 for p in S(t, w, a, 0)[2:6]] for t, w, a in ((.17, .10, .165), (.05, .10, .165))], "tela_azul", cerrado=False, liso=0, bd=0); [M.cano([V3(0, -.285, 1.01) + e * z + f * y + V3(s * .115, 0, 0) for z, y in ((.17, -.10), (.20, .07), (.32, .137), (.43, .122), (.525, .060), (.572, -.005), (.53, -.09), (.45, -.13))], .012, PN, 5, tapas=False) for s in (-1, 1)]
    M.col((-.3, -.85, .3), (.3, .85, 1.0)); M.col((-.24, -.45, 1.0), (.24, .2, 1.8))
def ciclista_luz(M): M.torno([(.024, 0), (.016, .008), (0, .011)], "luz_blanca", 8, c=(0, .367, .8 + .015), eje=(0, 1, 0), bd=0); M.caja((-.031, -.905, .394), (.031, -.8995, .436), "led_rojo", bd=0)
MOTO = dict(A=(0, -.70, .31), F=(0, .70, .31), faro=(0, .585, .955), cola=(0, -.905, .858))
def moto(M):
    """Moto de calle con quien la maneja; las ruedas van puestas (sin enganches). Tanque, cola y casco en librea_auto."""
    A, F = V3(*MOTO["A"]), V3(*MOTO["F"]); nr, al, n_ = "aluminio_negro", "aluminio", "pintura_negra"; r = .31; f_, M.fijo = M.fijo, True
    for c, w in ((A, .066), (F, .052)):   # cubiertas, llantas de cinco rayos y discos
        with M.en(c, ry=90):
            k = M.k(26, 18, 12, 8); M.torno([(r - .078, -w * .7), (r - .034, -w), (r - .010, -w * .6), (r, 0), (r - .010, w * .6), (r - .034, w), (r - .078, w * .7)][::M.k(1, 1, 2, 3)], "goma", k, arista=60, bd=0); M.torno([(r - .072, w * .72), (r - .098, w * .55), (r - .098, -w * .55), (r - .072, -w * .72)], n_, k, arista=40, bd=.2) if M.nv < 3 else None
            if M.nv < 2: M.cil((0, 0, -w * 1.1), (0, 0, w * 1.1), .036, nr, 9); [M.viga((.03 * math.cos(a), .03 * math.sin(a), 0), ((r - .095) * math.cos(a + .25), (r - .095) * math.sin(a + .25), 0), .024, .030, n_, UP) for a in np.arange(5) * TAU / 5]; [M.torno([(.145, z + .002), (.145, z - .002), (.10, z - .002), (.10, z + .002), (.145, z + .002)][::-1], "acero", M.k(20, 12), bd=0) for z in ((-w - .006, w + .006) if c is F else (-w - .006,))]
            else: M.torno([(0, .01), (r - .075, .01)][::-1], "hollin", k, bd=0); M.torno([(0, -.01), (r - .075, -.01)], "hollin", k, bd=0)
    M.fijo = f_
    # horquilla, guardabarros, optica, tablero y manubrio
    T0, T1 = F + (0, 0, 0), V3(0, .405, 1.0); d = _u(T1 - T0)
    for s in (-1, 1):
        o = V3(s * .098, 0, 0); M.cano([T0 + o - d * .03, T0 + o + d * .30 if M.nv < 3 else T1 + o], .027, nr, 8); M.cano([T0 + o + d * .28, T1 + o], .0195, "cromado", 8) if M.nv < 3 else None
        with M.hasta(1): M.caja(T0 + o * .86 + (-.013, -.085, .10), T0 + o * .86 + (.013, -.02, .18), nr, ch=.004 if M.nv < 1 else 0); M.torno([(0, -.018), (.022, -.018), (.022, .012), (0, .014)], "acero", 8, c=T0 + o + (s * .012, 0, 0), eje=(s, 0, 0), bd=0)
    [M.caja(T1 + (-.125, -.03, z - .012), T1 + (.125, .035, z + .012), nr, ch=.005 if M.nv < 1 else 0) for z in (-.17, -.005)] if M.nv < 2 else None
    G = lambda c, w, a0, a1, R, m: M.tela([[c + V3(x * w, (R - abs(x) ** 2 * .022) * math.cos(b * RAD), (R - abs(x) ** 2 * .022) * math.sin(b * RAD)) for x in (1, .5, 0, -.5, -1)] for b in np.linspace(a0, a1, M.k(9, 6, 4))], m, .003, 60, bd=0) if M.nv < 3 else None
    G(F, .068, 42, 150, r + .028, P_); G(A, .075, 60, 168, r + .035, PN)
    FA = V3(*MOTO["faro"]); el = lambda y, w, h, dz=0.0: [(w * math.copysign(abs(math.cos(a)) ** .75, math.cos(a)), y, FA[2] + dz + h * math.copysign(abs(math.sin(a)) ** .75, math.sin(a))) for a in np.arange(M.k(14, 9, 6, 4)) * TAU / M.k(14, 9, 6, 4) + (.785 if M.nv > 2 else 0)]; M.loft([el(FA[1], .088, .070), el(FA[1] - .035, .105, .086), el(FA[1] - .10, .098, .080), el(FA[1] - .15, .05, .045)][::M.k(1, 1, 1, 3)], P_, tapas=(False, True), liso=50, bd=0); M.loft([el(FA[1] - .004, .086, .068), el(FA[1] + .010, .055, .042)][::-1], "optica", tapas=(True, False), liso=60, bd=0)
    with M.hasta(1): M.cuad((-.052, FA[1] + .0115, FA[2] - .006), (.052, FA[1] + .0115, FA[2] - .006), (.052, FA[1] + .0115, FA[2] + .003), (-.052, FA[1] + .0115, FA[2] + .003), PN, n=FR); M.loft([[(x, y, z) for x, y, z in ((-.09, .47, 1.055), (.09, .47, 1.055), (.075, .435, 1.12), (-.075, .435, 1.12))], [(x, y, z) for x, y, z in ((-.09, .445, 1.045), (.09, .445, 1.045), (.075, .415, 1.108), (-.075, .415, 1.108))]], PN, tapas=(True, True), liso=0, bd=0); M.cuad((.065, .4125, 1.105), (-.065, .4125, 1.105), (-.075, .4415, 1.052), (.075, .4415, 1.052), VD, n=(0, -1, .5)); M.loft([[(.085, .56, 1.035), (-.085, .56, 1.035)], [(.07, .475, 1.15), (-.07, .475, 1.15)]], VD, cerrado=False, liso=0, bd=0); M.loft([[(-.085, .558, 1.033), (.085, .558, 1.033)], [(-.07, .473, 1.148), (.07, .473, 1.148)]], VD, cerrado=False, liso=0, bd=0)
    B0 = [(.375, .235, 1.085), (.24, .275, 1.088), (.12, .355, 1.055), (.05, .375, 1.03)][::M.k(1, 1, 1, 4)]; M.cano([(-x, y, z) for x, y, z in B0] + B0[::-1], .0125, nr, 7)
    for s in (-1, 1):
        a, b = V3(s * .255, .27, 1.088), V3(s * .385, .232, 1.085); M.cano([a, b], .019, "goma", 8) if M.nv < 3 else None
        with M.hasta(1):
            M.varilla(a + V3(-s * .02, .02, 0), b + V3(-s * .005, .055, -.006), .006, al, 4); M.caja(a + V3(-s * .035 - .018, -.02, -.018), a + V3(-s * .035 + .018, .028, .022), PN); M.cano([a + V3(-s * .03, .01, .015), (s * .27, .30, 1.17), (s * .30, .285, 1.235)], .006, nr, 5, tapas=False)
            with M.en((s * .325, .285, 1.262), rz=-s * 12): M.loft([[(x * w, y, z * h) for x, z in ((-1, -.7), (.8, -1), (1, .5), (.6, 1), (-.7, 1), (-1, .5))] for y, w, h in ((.02, .035, .02), (.012, .055, .035), (-.008, .058, .037))], PN, tapas=(True, True), liso=40, bd=0); M.cuad((-.048, -.0095, -.024), (.044, -.0095, -.029), (.046, -.0095, .026), (-.048, -.0095, .026), "espejo", n=CO)
            M.cano([(s * .10, .50, .90), (s * .19, .50, .90)], .008, PN, 5); M.esfera((s * .20, .50, .90), .024, "plastico_naranja", 8, (1, 1.2, .8)); M.cano([(s * .06, -.80, .79), (s * .17, -.83, .79)], .008, PN, 5); M.esfera((s * .18, -.83, .79), .024, "plastico_naranja", 8, (1, 1.2, .8))
    # motor: carter, cilindro con aletas, escape
    M.caja((-.135, -.24, .235), (.135, .14, .47), nr, ch=.03 if M.nv < 2 else 0, bd=.4); [M.torno([(.105, 0), (.10, .028), (.03, .034), (0, .034)], al, 14, c=(s * .13, -.06, .35), eje=(s, 0, 0), bd=.3) for s in (-1, 1)] if M.nv < 2 else None
    with M.en((0, .045, .46), rx=-24): M.caja((-.075, -.075, 0), (.075, .075, .24), nr, bd=.3); [M.caja((-.11, -.105, .03 + i * .032), (.11, .105, .04 + i * .032), al, bd=.6) for i in range(5)] if M.nv < 1 else M.caja((-.105, -.10, .03), (.105, .10, .19), al) if M.nv < 2 else None
    M.cano(curva([(.045, .20, .60), (.055, .30, .50), (.075, .27, .30), (.11, .10, .215), (.135, -.16, .225), (.15, -.38, .275)], M.k(3, 2, 1, 1)), .020, "inox_usado", 8, tapas=False) if M.nv < 3 else None; M.torno(*(([(.024, -.02), (.047, .03), (.052, .06), (.052, .40), (.046, .45), (.030, .455), (.028, .40), (0, .40)], ["acero_oscuro"] * 2 + ["inox"] * 2 + ["acero_oscuro"] * 3) if M.nv < 3 else ([(.055, 0), (.055, .44)], "inox")), 12, c=(.155, -.42, .285), eje=(.05, -1, .28), bd=.3)
    # cuadro, basculante, amortiguadores, cadena y pedalines
    for s in (-1, 1):
        M.cano([(s * .035, .37, .92), (s * .10, .10, .74), (s * .125, -.24, .60), (s * .115, -.25, .34)], .019, n_, 7, tapas=False) if M.nv < 3 else None; M.cano([(s * .03, .38, .84), (s * .075, .24, .50), (s * .09, .16, .27), (s * .09, -.24, .23)], .015, n_, 6, tapas=False) if M.nv < 2 else None; M.viga((s * .105, -.22, .35), A + (s * .098, -.02, 0), .024, .042, n_, UP); M.cano([(s * .10, -.20, .70), (s * .075, -.80, .80)], .013, n_, 6, tapas=False) if M.nv < 2 else None
        with M.hasta(1): M.cano([(s * .135, -.60, .37), (s * .115, -.45, .735)], .014, "cromado", 6); M.cano([(s * .131, -.57, .44), (s * .118, -.475, .68)], .026, "pintura_roja", 8); M.cano([(s * .11, -.10, .32), (s * .235, -.10, .32)], .013, al, 6); M.caja((s * .185 - .045, -.125, .322), (s * .185 + .045, -.075, .338), "goma"); M.caja(A + (s * .098 - .016, -.035, -.03), A + (s * .098 + .016, .02, .03), al); M.torno([(0, -.01), (.016, -.01), (.016, .02), (0, .024)], "acero", 6, c=A + (s * .115, 0, 0), eje=(s, 0, 0), bd=0)
    with M.hasta(1): [M.viga((-.078, -.13, .35 + z), A + (-.078, 0, z * .95), .012, .012, "acero_oscuro", UP) for z in (-.055, .055)]; M.torno([(.05, -.004), (.068, -.004), (.068, .004), (.05, .004)], "acero_oscuro", 14, c=A + (-.078, 0, 0), eje=(1, 0, 0), bd=0); M.caja((-.10, -.24, .52), (.10, -.02, .68), PN, ch=.015 if M.nv < 1 else 0)
    # tanque, cachas, asiento y cola
    q = M.k(14, 10, 6, 4); el2 = lambda y, w, z0, z1, k=.8: [(w * math.copysign(abs(math.cos(a)) ** k, math.cos(a)), y, (z0 + z1) / 2 + (z1 - z0) / 2 * math.copysign(abs(math.sin(a)) ** k, math.sin(a))) for a in np.arange(q) * TAU / q + TAU / q / 2]
    M.loft([el2(.36, .055, .86, .955), el2(.30, .115, .80, .995), el2(.17, .150, .755, 1.025), el2(.04, .140, .74, 1.01), el2(-.08, .098, .74, .935), el2(-.16, .075, .74, .865)][::M.k(1, 1, 1, 2)], P_, tapas=(True, True), liso=65, bd=0)
    with M.hasta(1): M.torno([(.038, 0), (.036, .012), (0, .014)], "cromado", 12, c=(0, .15, 1.022), eje=(0, .12, 1), bd=0); [M.loft([[(s * x, y, z) for y, z, x in q_][::s] for q_ in (((.36, .90, .075), (.27, .955, .13), (.13, .90, .152), (.20, .78, .150)), ((.42, .88, .115), (.33, .90, .158), (.17, .84, .165), (.25, .74, .160)))], P_, tapas=(False, True), liso=20, bd=0) for s in (1, -1)]
    M.loft([el2(-.10, .085, .775, .865, .7), el2(-.17, .118, .765, .865, .7), el2(-.36, .142, .765, .862, .7), el2(-.50, .135, .785, .895, .7), el2(-.68, .120, .81, .925, .7), el2(-.80, .075, .83, .925, .7)][::M.k(1, 1, 1, 2)], "cuero_negro", tapas=(True, True), liso=60, bd=0)
    M.loft([el2(-.20, .125, .66, .775, .6), el2(-.42, .138, .69, .785, .6), el2(-.64, .125, .745, .835, .6), el2(-.82, .098, .795, .905, .6), el2(-.90, .070, .825, .895, .6)][::M.k(1, 1, 2, 2)], P_, tapas=(True, True), liso=50, bd=0); y, z = MOTO["cola"][1:]; M.caja((-.062, y - .006, z - .028), (.062, y + .012, z + .028), "plastico_rojo", ch=.006 if M.nv < 1 else 0, bd=0)
    with M.hasta(1):
        M.loft([[(x, -.80, .80), (x, -.86, .78), (x, -1.0, .575), (x, -.99, .565), (x, -.84, .73)] for x in (-.05, .05)], PN, tapas=(True, True), liso=0, bd=0)
        pon_patente(M, marco_pared((0, -.985, .635), (0, -1, .55)), True, .62)
        M.cano([(-.10, -.62, .86), (-.10, -.84, .93), (.10, -.84, .93), (.10, -.62, .86)], .010, nr, 6, tapas=False)
    jinete(M, (-.30, .925), (-.135, 1.395), (-.055, 1.60), (.325, .255, 1.095), ((.175, -.165, .425), (.175, -.165, .425)), ("cuero_negro", "jean", "cuero_marron", "goma"), "cuero_negro", (1, -.4, -.35), (.16, 1, .3), 1.06, 4); casco_moto(M, (0, -.045, 1.60), P_)
    M.col((-.2, -1.0, .2), (.2, 1.0, 1.0)); M.col((-.27, -.5, .9), (.27, .1, 1.74))
def moto_pos(M): FA = V3(*MOTO["faro"]); M.loft([[(w * math.copysign(abs(math.cos(a)) ** .75, math.cos(a)), FA[1] + y, FA[2] + h * math.copysign(abs(math.sin(a)) ** .75, math.sin(a))) for a in np.arange(M.k(14, 8)) * TAU / M.k(14, 8)] for y, w, h in ((.003, .080, .062), (.018, .050, .038))][::-1], "luz_blanca", tapas=(True, False), liso=60, bd=0); y, z = MOTO["cola"][1:]; M.caja((-.056, y - .0085, z - .006), (.056, y, z + .022), "led_rojo", bd=0)
def moto_freno(M): y, z = MOTO["cola"][1:]; M.caja((-.058, y - .010, z - .025), (.058, y, z + .0), "led_rojo", bd=0)

FICHAS = dict(sedan=SEDAN, taxi=SEDAN, patrulla=SEDAN, suv=SUV, hatch=HATCH, van=VAN, ambulancia=VAN, colectivo=BUS, pickup=PICKUP, camion=CAMION)

MODELOS = [
    *[q for n, f in (("sedan", sedan), ("taxi", taxi), ("suv", suv), ("hatch", hatch), ("van", van), ("colectivo", colectivo), ("pickup", pickup), ("patrulla", patrulla), ("ambulancia", ambulancia)) for q in (Modelo("trafico_" + n, f, (.015, .05, .1)), Modelo(f"trafico_{n}__luz_pos", luz_pos(n), (0, 0, 0), 2), Modelo(f"trafico_{n}__luz_freno", luz_freno(n), (0, 0, 0), 2))], *[Modelo(f"trafico_{n}__baliza_{l}", balizas(p, w, d, m, a, h, o), (0, 0, 0), 2) for n, p, w, d, h, L in (("patrulla", (0, -.02, 1.452), .56, .14, .105, (("a", "led_rojo", -1, ()), ("b", "led_azul", 1, ()))), ("ambulancia", (0, .42, 2.392), .70, .15, .12, (("a", "led_rojo", -1, LADOS[-1]), ("b", "luz_fria", 1, LADOS[1])))) for l, m, a, o in L],
    Modelo("trafico_camion", camion, (.02, .06, .12)), Modelo("trafico_camion__luz_pos", camion_luz(False), (0, 0, 0), 2), Modelo("trafico_camion__luz_freno", camion_luz(True), (0, 0, 0), 0),
    Modelo("trafico_moto", moto, (.012, .035, .06)), Modelo("trafico_moto__luz_pos", moto_pos, (0, 0, 0), 1), Modelo("trafico_moto__luz_freno", moto_freno, (0, 0, 0), 0), Modelo("trafico_bici", ciclista, (.008, .03, .05)), Modelo("trafico_bici__luz_pos", ciclista_luz, (0, 0, 0), 0),
    Modelo("patente_corta", chapa_patente(.305, .152, [(x, y) for x in (-.089, .089) for y in (-.060, .060)]), (0, 0, 0), 2), Modelo("patente_media", chapa_patente(.400, .130, [(x, .047) for x in (-.105, .105)]), (0, 0, 0), 2), Modelo("patente_larga", chapa_patente(.520, .112, []), (0, 0, 0), 2),
    Modelo("trafico_rueda", rueda, (.01, .02, .03)), Modelo("trafico_rueda_g", rueda_g, (.01, .02, .03)),
    Modelo("calle_farol", farol, (.05, .12, .2)), Modelo("calle_farol__luz", farol_luz, lod=0), Modelo("calle_farol_b", farol_b, (.05, .12, .2)), Modelo("calle_farol_b__luz", farol_b_luz, lod=0), Modelo("calle_farol_plaza", farol_plaza, (.03, .08, .16)), Modelo("calle_farol_plaza__luz", farol_plaza_luz, lod=0),
    Modelo("calle_semaforo", semaforo, (.03, .1, .25)), *[Modelo("calle_semaforo__" + n, semaforo_luz(i, m), (0, 0, 0), 2) for n, i, m in (("rojo", 1, "led_rojo"), ("amarillo", 0, "led_ambar"), ("verde", -1, "led_verde"))],
    Modelo("calle_pare_alto", senal_octogonal("ALTO", .78), (.02, .06, .1)), Modelo("calle_pare_pare", senal_octogonal("PARE", .78), (.02, .06, .1)), Modelo("calle_pare_stop", senal_octogonal("STOP", .78), (.02, .06, .1)), Modelo("calle_ceda", ceda, (.02, .06, .1)),
    Modelo("calle_banco", banco, (.03, .09, .15)), Modelo("calle_parada", parada, (.03, .1, .3)), Modelo("calle_hidrante", hidrante_, (.02, .05, .06)), Modelo("calle_cesto", cesto, (.02, .06, .12)), Modelo("calle_bolardo", bolardo, (.01, .03, .06)), Modelo("calle_buzon", buzon_, (.03, .06, .15)),
    Modelo("calle_gabinete", gabinete, (.04, .1, .2)), Modelo("calle_contenedor", contenedor, (.04, .1, .2)), Modelo("calle_poste", poste, (.03, .1, .2)), Modelo("calle_torre", torre, (.05, .1, .3)), Modelo("calle_cono", cono_, (.01, .03, .05)), Modelo("calle_valla", valla_, (.03, .08, .1)), Modelo("calle_barrera", barrera_, (.03, .1, .2)),
    Modelo("calle_puesto", puesto, (.03, .1, .25)), Modelo("calle_kiosco", kiosco, (.03, .1, .25)), Modelo("calle_mesa_cafe", mesa_cafe, (.02, .06, .1)), Modelo("calle_mesa_cafe_s", mesa_cafe_s, (.02, .06, .1)), Modelo("calle_mastil", mastil, (.02, .06, .1)), Modelo("calle_mastil__bandera", mastil_bandera, (0, 0, 0)),
    Modelo("calle_andamio", andamio, (.03, .06, .1)), Modelo("calle_bolsas", bolsas, (.02, .06, .1)), Modelo("calle_bici", bici_atada, (.01, .03, .05)), Modelo("calle_parquimetro", parquimetro, (.02, .06, .1)), Modelo("calle_maceta", macetero, (.02, .06, .1)),
    Modelo("calle_cabina_info", cabina_info, (.03, .06, .1)), Modelo("calle_cabina_info__pantalla", cabina_info_pantalla, (0, 0, 0), 0), Modelo("calle_letrero_calle", letrero_calle, (.02, .06, .1)),
    Modelo("pista_luz", pista_luz, (.01, .02, .02)), Modelo("pista_luz__luz", pista_luz_luz, (0, 0, 0), 1), Modelo("pista_papi", pista_papi, (.03, .05, .06)), Modelo("pista_papi__luz", pista_papi_luz("luz_blanca"), (0, 0, 0), 1), Modelo("pista_papi__luz_roja", pista_papi_luz("led_rojo"), (0, 0, 0), 1),
    Modelo("pista_manga", pista_manga, (.03, .08, .2)), Modelo("pista_cartel", pista_cartel, (.03, .05, .06)),
]

# ================================================================= main
_ru = {}
def armado(n, D, nv=None):
    """La pieza con sus partes, para mirarla: (titulo, [piezas])."""
    p = D[n].pieza(nv); L = [p]
    if n.startswith("trafico"):   # ruedas en sus enganches y un color de pintura para la foto
        c = os.environ.get("COLOR", "a31b1f"); c = [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
        for m in ("librea_auto", "librea"): b = next(q for q in mat(m).node_tree.nodes if q.type == "BSDF_PRINCIPLED"); [mat(m).node_tree.links.remove(l) for l in list(b.inputs["Base Color"].links)]; b.inputs["Base Color"].default_value = (*c, 1)
        for e in D[n].masa(0).e:
            if e[0].startswith("rueda"): g = e[3] > .4; k = "trafico_rueda_g" if g else "trafico_rueda"; o = B.copia((_ru.get((k, nv)) or _ru.setdefault((k, nv), D[k].pieza(nv))).o); s = e[3] / (.48 if g else .32); o.data.transform(Matrix.Translation(e[1]) @ Matrix.Rotation(math.pi * (e[1][0] < 0), 4, "Z") @ Matrix.Scale(s, 4)); L.append(o); o.hide_viewport = o.hide_render = False
    if os.environ.get("LUCES", "1") != "0":
        for k in D:
            if k.startswith(n + "__"):
                q = D[k].pieza(); L.append(q); e = next((e for e in D[n].masa(0).e if e[0] == k.split("__")[1]), None)
                if k.endswith("__bandera") and e: q.o.data.transform(Matrix.Translation(e[1]))
    return (n, L)
def medir_oclusion():
    """Lo mismo que herramientas/oclusion.py -p, con dos cuidados: las ruedas sueltas van sin piso, porque su z = 0 es el eje, y los rayos salen a 6 mm de la
    cara, porque las tapas de revista, los afiches y las patentes son capas a 1,5 mm una de otra y la de atras salia negra."""
    import re; sys.path.insert(0, os.path.join(B.RAIZ, "herramientas"))
    try: import oclusion as O
    except ImportError as e: return print(f"[ciudad] SIN OCLUSION ({e}): PYTHONPATH=<donde este numba> python3 blender/ciudad.py oclusion")
    f = os.path.join(B.RAIZ, "datos", "modelos", "ciudad.imp"); t0 = time.time(); O.TELAS = re.compile(""); J, cab, S = O.leer(f); s = iter(S)
    for m in J["mallas"]:
        d, piso = None, 0.0 if O.ALTO.match(m["n"]) or m["n"].startswith("trafico_rueda") else .7
        for _ in m["lod"]: V, I = next(s); d = d or O.distancia(V["p"]); V["c"][:, 0] = np.round(O.oclusion(V, I, J["materiales"], d, piso=piso) * 255)
    b = cab + b"".join(O.flujo(V, 36) + O.flujo(I, 4) for V, I in S); open(f + ".tmp", "wb").write(b); os.replace(f + ".tmp", f); print(f"[ciudad] oclusion media {np.mean([V['c'][:, 0].mean() for V, _ in S]) / 255:.2f}, {len(b) / 1e6:.2f} MB, {time.time() - t0:.0f}s")
def main():
    a = sys.argv[1:]; D = {m.n: m for m in MODELOS}; os.makedirs(TMP, exist_ok=True); limpiar(); t0 = time.time(); ids = [n for q in a[1:] for n in D if n == q or q.endswith("*") and n.startswith(q[:-1])]
    if not a: exportar("ciudad", [m.pieza() for m in MODELOS]); medir_oclusion()
    elif a[0] == "oclusion": medir_oclusion()
    elif a[0] == "solo": exportar(os.path.relpath(os.path.join(TMP, "ciudad_prueba"), os.path.join(B.RAIZ, "datos", "modelos")), [D[n].pieza() for n in ids])
    elif a[0] == "ver":
        nv = os.environ.get("NV"); L = [armado(n, D, int(nv) if nv else None) for n in ids if "__" not in n]; ang = [float(x) for x in os.environ.get("AZ", "35").split(",")]; f = os.path.join(TMP, os.environ.get("SAL", "ver") + ".jpg")
        for i, g in enumerate(ang): hoja(L, f if len(ang) == 1 else f.replace(".jpg", f"_{i}.jpg"), cols=min(int(os.environ.get("COLS", 6)), len(L)), celda=int(os.environ.get("CELDA", 300)), az=g, el=float(os.environ.get("EL", 16)))
        print(f)
    elif a[0] == "foto":
        from PIL import Image
        nv = os.environ.get("NV"); L = [q for n in ids for q in armado(n, D, int(nv) if nv else None)[1]]; x = 0; f = os.path.join(TMP, os.environ.get("SAL", "foto") + ".jpg"); V = [[float(c) for c in v.split(",")] for v in os.environ.get("V", "35,10,4,0,0,1").split(";")]; C_ = []; T = Masa(); T.caja((-30, -30, -.3), (30, 30, 0), "hormigon", bd=0); T = T.objeto("piso"); w, h = (int(c) for c in os.environ.get("RES", "640x480").split("x"))
        for i, (az, el, d, *m) in enumerate(V): az, el = az * RAD, el * RAD; foto(L + [T], f + f".{i}.jpg", [m[0] + d * math.cos(az) * math.cos(el), m[1] + d * math.sin(az) * math.cos(el), m[2] + d * math.sin(el)], m, float(os.environ.get("LENTE", 35)), (w, h), 16, (4, 45, float(os.environ.get("SOL", 60)))); C_.append(Image.open(f + f".{i}.jpg").copy()); os.remove(f + f".{i}.jpg")
        k = int(os.environ.get("COLS", min(3, len(C_)))); H = Image.new("RGB", (w * k, h * -(-len(C_) // k))); [H.paste(q, (i % k * w, i // k * h)) for i, q in enumerate(C_)]; H.save(f, quality=90); print(f)
    elif a[0] == "tris":
        for n in ids or D: M = [D[n].masa(q) for q in range(D[n].lod + 1)]; b = np.concatenate([k[0].reshape(-1, 3) for k in M[0].b4 + M[0].b3]); print(f"{n:28s}", "/".join(str(m.tris()) for m in M), b.min(0).round(2).tolist(), "..", b.max(0).round(2).tolist(), " ".join(f"{e[0]}({', '.join('%.2f' % c for c in e[1])})" for e in M[0].e))
    print(f"total {time.time() - t0:.0f}s")
if __name__ == "__main__": main()

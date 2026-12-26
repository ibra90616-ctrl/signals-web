#!/usr/bin/env python3
"""Paquete "tripulacion2": capsula esferica, capsula de campana y modulo orbital de la primera epoca, con forro termico cosido.
Usa el KIT de piezas_avionica.py y las partes de naves de piezas_tripulacion.py.
Uso: python3 piezas_tripulacion2.py  |  python3 piezas_tripulacion2.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_tripulacion import *
import piezas_tripulacion as PT, piezas_avionica as PA, piezas_motores as PM, ignis_bl
P = Paquete("tripulacion2"); V = lambda x, y, z: Vector((x, y, z))

# ---------------------------------------------------------------- versiones livianas de los herrajes (misma silueta, la mitad de triangulos)
def pern(Ms, r=.01, h=None, mt="titanio", lados=5):
    """Cabezas de tornillo de cinco lados (13 triangulos cada una) en los marcos Ms, con Z hacia afuera."""
    h = h or r * .9; k = lados; vs = [(q * math.cos(TAU * i / k), q * math.sin(TAU * i / k), z) for q, z in ((r, -.001), (r * .84, h)) for i in range(k)]; fs = [(i, (i + 1) % k, k + (i + 1) % k, k + i) for i in range(k)] + [tuple(range(k, 2 * k))]; return repetir(obj("h", vs, fs, mt, suave=20), Ms, 20)
PT.pern = PA.pern = pern
def disco(r, h, mt, lados=16, b=None, z=0.0, M=None):
    """Disco con borde achaflanado, sin la cara que apoya."""
    b = min(h * .3, r * .22) if b is None else b; o = torno("d", [(r, z), (r, z + h - b), (r - b, z + h), (0, z + h)], mt, lados, suave=30); return poner(o, M) if M is not None else o
def cub(tam, mt, c=(0, 0, 0), M=None): return bl(tam, mt, c, 0, M)
def conector(r=.012, mt="aluminio_oro", M=None, lados=7, mb="aluminio_cepillado"):
    """Conector circular: brida cuadrada, tuerca y capuchon; sale hacia +Z local (largo 2,7 r)."""
    O = [cub((r * 2.7, r * 2.7, r * .4), mb, (0, 0, r * .2)), torno("c", [(r * 1.05, r * .3), (r * 1.0, r * 1.45), (r * .62, r * 2.6), (0, r * 2.7)], mt, lados, suave=28)]; return poner(O, M) if M is not None else O
PA.conector = PT.conector = conector

# ---------------------------------------------------------------- superficies de revolucion con forro cosido
class Forma:
    """Perfil [(r, z)] de abajo hacia arriba. Da puntos, normales y marcos sobre la superficie."""
    def __init__(s, perfil): s.p = [Vector(q) for q in perfil]; s.s = [0.0]; [s.s.append(s.s[-1] + (b - a).length) for a, b in zip(s.p, s.p[1:])]; s.L = s.s[-1]
    def en(s, t):
        """(r, z) y tangente a la distancia t medida a lo largo del perfil."""
        i = max(0, min(len(s.p) - 2, int(np.searchsorted(s.s, t, "right")) - 1)); k = (t - s.s[i]) / max(1e-9, s.s[i + 1] - s.s[i]); d = lambda j: (s.p[min(j + 1, len(s.p) - 1)] - s.p[max(j - 1, 0)]).normalized(); return s.p[i].lerp(s.p[i + 1], k), d(i).lerp(d(i + 1), min(1, max(0, k))).normalized()
    def de(s, z):
        """Distancia sobre el perfil a la que se llega a la altura z (perfil creciente en z)."""
        return float(np.interp(z, [q.y for q in s.p], s.s))
    def pt(s, t, az, f=0.0): q, d = s.en(t); r, z = q.x + d.y * f, q.y - d.x * f; a = gr(az); return Vector((r * math.cos(a), r * math.sin(a), z))
    def marco(s, t, az, giro=0.0, f=0.0):
        """Marco apoyado en la superficie: Z hacia afuera, Y hacia arriba sobre el perfil, X hacia la derecha mirando de afuera."""
        q, d = s.en(t); a = gr(az); n = Vector((d.y * math.cos(a), d.y * math.sin(a), -d.x)); y = Vector((d.x * math.cos(a), d.x * math.sin(a), d.y)); x = y.cross(n); M = Matrix((x, y, n)).transposed().to_4x4(); M.translation = s.pt(t, az, f); return M @ Rot(giro)

def forrar(F, filas, n, mt, amp=.007, col=3, fase=0.0, raros=None, arr=.0025, sem=1, paso=.13, trama=1.0, sub=0):
    """Forro termico de una pieza: gajos inflados entre costuras. filas = distancias sobre el perfil donde hay costura horizontal; n gajos por fila;
    sub = colchones por lado dentro de cada pano. Deja en F.h(t, az) la altura del forro, para apoyar encima cintas, hilos y parches."""
    raros = raros or {}; T = []
    def h(t, az):
        k = max(0, min(len(filas) - 2, int(np.searchsorted(filas, t + 1e-6, "right")) - 1)); v = min(1, max(0, (t - filas[k]) / (filas[k + 1] - filas[k]))); u = ((az - fase) / 360 * n + 1e-7) % 1.0; q = amp * (1 - abs(2 * u - 1) ** 3) * (1 - abs(2 * v - 1) ** 4)
        if sub: g = lambda x: 1 - abs(2 * ((x * sub + 1e-7) % 1.0) - 1) ** 2.4; q *= .42 + .58 * g(u) * g(v)
        return q + (noise.noise(F.pt(t, az, 0) * 6 + Vector((sem * 3.1, 0, sem))) * arr * min(1, q / amp * 3) if q > amp * .02 else 0)
    for k, (a, b) in enumerate(zip(filas, filas[1:])): m = max(2, round((b - a) / paso)); m = max(2 * sub, m + m % 2) if sub else m; T += [(a + (b - a) * j / m, k) for j in range(m)]
    T.append((filas[-1], len(filas) - 2)); N = n * col; vs, fs, uv, ms = [], [], [], []; rm = max(q.x for q in F.p); F.h, F.T, F.A = h, [t for t, _ in T], [fase + 360 * i / N for i in range(N + 1)]
    for t, k in T: vs += [F.pt(t, fase + 360 * i / N, h(t, fase + 360 * i / N)) for i in range(N)]
    for j in range(len(T) - 1):
        for i in range(N): i2 = (i + 1) % N; fs.append((j * N + i, j * N + i2, (j + 1) * N + i2, (j + 1) * N + i)); a, b = (TAU * rm * q / N for q in (i, i + 1)); uv.append(tuple((x * trama, y * trama) for x, y in ((a, T[j][0]), (b, T[j][0]), (b, T[j + 1][0]), (a, T[j + 1][0])))); ms.append(raros.get((T[j][1], i // col), mt))
    return obj("forro", vs, fs, ms, uv, suave=60)

def salteo(o, filas, m):
    """Marca las cintas y cuales de sus filas (m vertices cada una) se pueden sacar de lejos: 11 una de cada dos, 12 una de cada cuatro mas, 10 nunca."""
    ignis_bl._attr(o.data, "cinta", [10 if j in (0, filas - 1) else 11 if j % 2 else 12 if j % 4 else 10 for j in range(filas) for _ in range(m)]); return o
def malla_h(F, C, mt, e=.002, uv=None):
    """Lamina apoyada sobre el forro: C = filas de puntos (t, az); una sola cara, separada 'e' de la tela."""
    m = len(C[0]); vs = [F.pt(t, a, F.h(t, a) + e) for q in C for t, a in q]; fs = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(len(C) - 1) for i in range(m - 1)]
    o = obj("cinta", vs, fs, mt, [[uv(*C[k // m][k % m]) for k in f] for f in fs] if uv else None, suave=60); p = o.data.polygons[len(fs) // 2]
    if p.normal.dot(F.marco(F.de(p.center.z), math.degrees(math.atan2(p.center.y, p.center.x))).to_3x3() @ Vector((0, 0, 1))) < 0: o.data.flip_normals()
    return salteo(o, len(C), m)
def hilo(F, a, b, w, mt, e=.002, lado=0.0, cada=1):
    """Cinta o hilo pegado al forro de a = (t, az) a b, vertical u horizontal, corrido 'lado' metros hacia el costado."""
    vert = abs(a[1] - b[1]) < 1e-6; g = lambda t, x: math.degrees(x / F.en(t)[0].x)
    if vert: q = [a[0]] + [t for t in F.T if a[0] + .01 < t < b[0] - .01] + [b[0]]; return malla_h(F, [[(t, a[1] + g(t, lado + s * w / 2)) for s in (-1, 1)] for t in q], mt, e, lambda t, az: (math.radians(az - a[1]) * F.en(t)[0].x, t))
    q = [a[1]] + [x for x in F.A[::cada] + [y + 360 for y in F.A[1::cada]] if a[1] + .5 < x < b[1] - .5] + [b[1]]; return malla_h(F, [[(a[0] + lado + s * w / 2, x) for s in (1, -1)] for x in q], mt, e, lambda t, az: (math.radians(az) * F.en(t)[0].x, t))
def parche(F, t, az, w, q, giro, mt, e=.003, nx=4, ny=3):
    """Remiendo rectangular que copia los bultos del forro."""
    co, se = math.cos(gr(giro)), math.sin(gr(giro)); f = lambda x, y: (t + x * se + y * co, az + math.degrees((x * co - y * se) / F.en(t + x * se + y * co)[0].x)); return malla_h(F, [[f(w * (i / nx - .5), q * (j / ny - .5)) for i in range(nx + 1)] for j in range(ny + 1)], mt, e, lambda a, b: ((b - az) * gr(1) * F.en(t)[0].x, a - t))

def cinta_en(F, P_, w, g, mt, n=None, uvk=1.0):
    """Fleje apoyado sobre la superficie: P_ = [(t, az)] a lo largo de su eje; w ancho, g altura. Tres caras (la de abajo no se ve)."""
    Q = []
    for (t0, a0), (t1, a1) in zip(P_, P_[1:]): m = n or max(1, round(math.hypot(t1 - t0, gr(a1 - a0) * F.en((t0 + t1) / 2)[0].x) / .13)); Q += [(t0 + (t1 - t0) * j / m, a0 + (a1 - a0) * j / m) for j in range(m)]
    Q.append(P_[-1]); C = [F.pt(t, a) for t, a in Q]; vs, fs, uv = [], [], []; s = 0.0
    for i, (t, a) in enumerate(Q):
        N = F.marco(t, a).to_3x3() @ Vector((0, 0, 1)); d = (C[min(i + 1, len(C) - 1)] - C[max(i - 1, 0)]).normalized(); x = d.cross(N).normalized() * w / 2; s += (C[i] - C[i - 1]).length if i else 0; vs += [C[i] - x - N * .004, C[i] - x + N * g, C[i] + x + N * g, C[i] + x - N * .004]; uv.append(s)
    for i in range(len(C) - 1):
        for k, (u0, u1) in enumerate(((0, g), (g, g + w), (g + w, 2 * g + w))): a = 4 * i + k; fs.append((a, a + 1, a + 5, a + 4)); 
    U = [((q0 * uvk, u0 * uvk), (q0 * uvk, u1 * uvk), (q1 * uvk, u1 * uvk), (q1 * uvk, u0 * uvk)) for q0, q1 in zip(uv, uv[1:]) for u0, u1 in ((0, g), (g, g + w), (g + w, 2 * g + w))]
    o = obj("fleje", vs, fs, mt, U, suave=30); arreglar_normales_hacia(o, F); return salteo(o, len(C), 4)
def arreglar_normales_hacia(o, F):
    """Da vuelta las caras del fleje si quedaron mirando para adentro."""
    me = o.data; p = me.polygons[1]; c = p.center; q = F.pt(F.de(c.z), 0); n = Vector((c.x, c.y, 0)).normalized() * F.en(F.de(c.z))[1].y - Vector((0, 0, F.en(F.de(c.z))[1].x))
    if p.normal.dot(n) < 0: me.flip_normals()
    me.update()

def tubo_sup(F, P_, r, mt, alto=.0, lados=5, curva=.05, seg=2, tapas=True, paso=.16):
    """Cable o cano que sigue la superficie: cada punto es un Vector libre o (t, az) apoyado sobre el casco."""
    Q = []
    for i, q in enumerate(P_):
        if isinstance(q, Vector): Q.append(q); continue
        if i and not isinstance(P_[i - 1], Vector):
            (t0, a0), (t1, a1) = P_[i - 1], q; m = max(1, round(math.hypot(t1 - t0, gr(a1 - a0) * F.en((t0 + t1) / 2)[0].x) / paso)); Q += [F.pt(t0 + (t1 - t0) * j / m, a0 + (a1 - a0) * j / m, r + alto) for j in range(1, m)]
        Q.append(F.pt(q[0], q[1], r + alto))
    return [tubo("cable", Q, r, mt, lados, curva=curva if len(Q) < 6 else 0, seg=seg, tapas=tapas)]

def fleje(T, w, g, mt, n, curvo=.0):
    """Cinta metalica libre (antena de fleje) por los puntos T, con la cara mirando hacia n."""
    T = [Vector(q) for q in T]; n = Vector(n); vs, fs = [], []
    for i, p in enumerate(T): d = (T[min(i + 1, len(T) - 1)] - T[max(i - 1, 0)]).normalized(); x = d.cross(n).normalized(); m = x.cross(d).normalized(); vs += [p - x * w / 2, p - m * (g + curvo), p + x * w / 2, p + m * (g - curvo)]
    for i in range(len(T) - 1): fs += [(4 * i + k, 4 * i + (k + 1) % 4, 4 * i + 4 + (k + 1) % 4, 4 * i + 4 + k) for k in range(4)]
    k = 4 * (len(T) - 1); fs += [(3, 2, 1, 0), (k, k + 1, k + 2, k + 3)]; o = obj("fleje", vs, fs, mt, suave=25); arreglar_normales(o); return [o]

def costura(F, P_, mt="cinta_plata", w=.022, g=.0022):
    """Cinta finita que tapa una costura: una sola cara."""
    o = cinta_en(F, P_, w, g, mt); bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for i, f in enumerate(bm.faces) if i % 3 != 1], context="FACES"); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

@conjunto
def tapa_redonda(M, R, r, mt, ma="aluminio", n=30, rb=.010, alto=.016, curva=1.1, gajos=0, mc_=None, lados=44):
    """Tapa redonda sobre un casco de radio 'curva': aro de union con su corona de pernos y tapa abombada. Marco M en la superficie, Z hacia afuera."""
    f = lambda q: math.sqrt(curva * curva - q * q) - curva; a = R - r; P_ = [(R, f(R) - .012), (R, f(R) + alto * .75), (R - .006, f(R) + alto), (r + .005, f(r) + alto), (r, f(r) + alto * .7), (r, f(r) - .004)]
    C = [(r * k, f(r * k) + alto * .55) for k in (.992, .95, .7, .4, 0)]; C[0] = (C[0][0], f(r) + alto * .1); O = [torno("ar", P_, ma, lados, suave=30), torno("tp", C, mt, lados, suave=40)]
    O.append(pern([Rot(360 / n * i) @ Tr((R + r) / 2, 0, f((R + r) / 2) + alto - .001) for i in range(n)], rb))
    for i in range(gajos): O.append(poner(tubo("cs", [(q, 0, f(q) + alto * .55 + .001) for q in (r * .97, r * .7, r * .4, r * .1)], .0035, mc_ or "cinta_plata", 4, tapas=False), Rot(360 / gajos * i + 15)))
    return poner(O, M)

# =============================================================== CAPSULA ESFERICA ===============================================================
@P.pieza("capsula_esfera")
def capsula_esfera():
    D, L = medidas("capsula_esfera"); R = 1.110; cz = L / 2; ra = .47; O = []; r = random.Random(5)
    F = Forma([(R * math.cos(gr(b)), cz + R * math.sin(gr(b))) for b in np.linspace(-66.5, 66.5, 39)]); lat = lambda b: gr(b + 66.5) * R; E = lambda az, el, giro=0.0, f=0.0: F.marco(lat(el), az, giro, f)
    # ---- forro en gajos con sus costuras encintadas
    filas = [lat(b) for b in (-66.5, -38, 0, 38, 66.5)]; O.append(forrar(F, filas, 20, "mli_plata", .010, trama=.6, raros={(1, 3): "cinta_plata", (2, 11): "aluminio", (0, 8): "aluminio", (2, 17): "cinta_plata", (3, 5): "cinta_plata"}))
    for k in range(20): O.append(costura(F, [(lat(-66), 18 * k), (lat(66), 18 * k)]))
    for b in (-38, 38): O.append(costura(F, [(lat(b), a) for a in range(0, 361, 10)], w=.026, g=.003))
    # ---- aros de apoyo de arriba y abajo, con su fondo
    for s in (0, 1):
        z = lambda q: L - q if s else q; pf = [(.40, .016), (.40, 0), (ra, 0), (ra, .03), (.452, .045), (.452, .125), (.50, .150)]; q = torno("ap", [(a, b) for a, b in pf] if not s else [(a, L - b) for a, b in reversed(pf)], "aluminio", 48, suave=30); O.append(q)
        q = torno("fo", [(0, .03), (.2, .03), (.215, .016), (.401, .016)] if not s else [(.401, L - .016), (.215, L - .016), (.2, L - .03), (0, L - .03)], "aluminio_cepillado", 40, suave=30); O.append(q); O.append(pern([Rot(18 * i + 9) @ Tr(ra - .001, 0, z(.018)) @ Rot(90, "Y") for i in range(20)], .008))
        O.append(pern([Rot(30 * i) @ Tr(.30, 0, z(.016)) @ (Matrix() if s else Rot(180, "X")) for i in range(12)], .007))
    O += [disco(.028, .026, "aluminio_oro", 12, M=Rot(120 * i + 40) @ Tr(.12, 0, L - .03)) for i in range(3)]
    O += [disco(.05, .028, "titanio", 16, z=L - .031), disco(.03, .012, "laton", 10, z=L - .012)]
    # ---- cuatro flejes que la abrazan, con tensor y traba en cada punta
    for k in range(4):
        a = 45 + 90 * k; O.append(cinta_en(F, [(lat(-65), a), (lat(65), a)], .062, .0165, "inox_usado")); O.append(cinta_en(F, [(lat(-65), a), (lat(65), a)], .016, .0190, "goma"))
        for s in (-1, 1): O.append(bl((.092, .075, .035), "titanio", M=E(a, 60 * s, 0, .020), b=.006)); O.append(pern([E(a, 60 * s, 0, .0375) @ Tr(x, y, 0) for x in (-.032, .032) for y in (-.022, .022)], .0075))
        M = E(a, 44, 0, .017); O += [cub((.075, .05, .03), "titanio", (0, y, .014), M) for y in (-.085, .085)] + [barra("tn", M @ Vector((x, -.075, .017)), M @ Vector((x, .075, .017)), .007, "inox_pulido", 6) for x in (-.02, .02)]; O.append(poner(hexa(.013, .05, "laton"), M @ Tr(-.02, -.025, .017) @ Rot(-90, "X")))
        O.append(poner(caja("rt", (.030, .11, .0015), "plastico_rojo"), M @ Tr(.050, -.13, .009) @ Rot(8))) if k in (0, 2) else None
    # ---- tres tapas redondas de un metro
    H = [(0, 4, "librea", 30, 0), (92, 17, "mli_plata", 24, 8), (181, -5, "aluminio_cepillado", 30, 0)]; Mt = []
    for i, (a, e, mt, n, g) in enumerate(H): M = E(a, e, 0, .004); Mt.append(M); O += tapa_redonda(M, .50, .435, mt, "aluminio" if i != 2 else "titanio", n, .0095, curva=R, gajos=g)
    f = lambda q: math.sqrt(R * R - q * q) - R + .0088; en = lambda M, x, y, giro=0.0, d=0.0: M @ Tr(x, y, f(math.hypot(x, y)) + d) @ Rot(math.degrees(math.atan2(x, R)), "Y") @ Rot(-math.degrees(math.atan2(y, R)), "X") @ Rot(giro)
    M = Mt[0]   # escotilla: palanca, valvula de igualacion, agarraderas y ojo de buey chico
    O += [disco(.055, .012, "aluminio", 20, M=en(M, .02, -.02)), bl((.20, .034, .011), "pintura_roja", (.05, 0, .016), .004, en(M, .02, -.02, -25)), disco(.018, .012, "titanio", 10, z=.014, M=en(M, .02, -.02))]
    O += asa(.20, .014, .008, "inox_usado", en(M, -.27, .05, 90)) + asa(.20, .014, .008, "inox_usado", en(M, .29, .05, 90)); O += [disco(.03, .012, "titanio", 14, M=en(M, .0, .26)), disco(.012, .017, "laton", 8, M=en(M, .0, .26))]
    M = Mt[1]   # paracaidas: cordon de corte y dos detonadores con sus cables
    O.append(poner(torno("cc", [(.395, f(.395) - .002), (.395, f(.395) + .010), (.415, f(.415) + .010), (.415, f(.415) - .002)], "goma_roja", 40, suave=30), M))
    for s in (-1, 1): q = en(M, s * .30, -.20, 0, .001); O += [bl((.07, .05, .012), "titanio", M=q @ Tr(0, 0, .005), b=.003), disco(.014, .016, "laton", 8, M=q), *tubo_sup(F, [en(M, x * s, y, 0, .017).translation for x, y in ((.30, -.20), (.335, -.33), (.32, -.42), (.22, -.52), (.10, -.60))], .005, "plastico_negro")]
    M = Mt[2]   # tecnica: registros chicos y conectores de prueba
    for x, y, q in ((-.18, .13, .085), (.17, .15, .065), (.0, -.20, .105)): m = en(M, x, y); O += [disco(q, .007, "aluminio", 22, M=m)]; O.append(pern([m @ Rot(360 / 8 * i) @ Tr(q * .84, 0, .0065) for i in range(8)], .0055))
    for x in (-.05, .0, .05): O += [disco(.017, .014, "laton", 10, M=en(M, x + .02, .0)), disco(.012, .018, "plastico_negro", 8, M=en(M, x + .02, .0))]
    # ---- ventanilla con visor de orientacion: vidrio central, corona de ocho mirillas y parasol
    M = E(270, -14, 0, .004); O.append(poner(torno("vm", [(.185, -.035), (.185, .012), (.172, .022), (.118, .022), (.110, .014), (.110, -.012)], "titanio", 36, suave=30), M)); O.append(poner(torno("vv", [(.111, .001), (0, .001)], "vidrio_oscuro", 24), M)); O.append(pern([M @ Rot(30 * i + 15) @ Tr(.178, 0, .017) for i in range(12)], .007))
    O.append(repetir(torno("vi", [(.0175, .0245), (0, .0245)], "vidrio_oscuro", 8), [M @ Rot(45 * i) @ Tr(.145, 0, 0) for i in range(8)])); O.append(repetir(torno("mi", [(.0225, .020), (.0225, .026), (.0165, .026)], "laton", 8, suave=30), [M @ Rot(45 * i) @ Tr(.145, 0, 0) for i in range(8)])); O += [barra("rt", M @ Vector(a), M @ Vector(b), .0016, "laton", 4) for a, b in (((-.108, 0, .004), (.108, 0, .004)), ((0, -.108, .004), (0, .108, .004)))]
    # ---- peine umbilical: soporte, tres filas de conectores y mazos que bajan al modulo de servicio
    M = E(283, 33, 0, .010); O += [bl((.30, .22, .030), "aluminio_negro", (0, 0, .012), .006, M), bl((.26, .17, .05), "titanio", (0, 0, .045), .008, M)]; O.append(pern([M @ Tr(x, y, .026) for x in (-.138, .138) for y in (-.09, 0, .09)], .008))
    for j, y in enumerate((-.055, 0, .055)):
        for i in range(5): O += conector(.0145, "aluminio_oro" if (i + j) % 4 else "aluminio_negro", M @ Tr(-.092 + .046 * i, y, .069))
    for i, x in enumerate((-.092, -.046, 0, .046, .092)):
        p0 = M @ Vector((x, -.055, .104)); O += tubo_sup(F, [p0, M @ Vector((x, -.075, .125)), M @ Vector((x * .9, -.125, .10)), (lat(18), 281.5 + x * 45), (lat(-1), 292 + x * 28), (lat(-30), 293 + x * 26), (lat(-52), 291 + x * 26), (lat(-63), 290 + x * 26)], .0085, ("plastico_negro", "tela_gris", "plastico_negro", "nylon_naranja", "plastico_negro")[i], .012)
    for b in (-8, -26, -45): m = E(292.6, b, 0, .016); O += [bl((.10, .022, .024), "inox_usado", (0, 0, .006), .004, m)]; O.append(pern([m @ Tr(x, 0, .017) for x in (-.042, .042)], .006))
    # ---- antenas de fleje plegadas hacia arriba y abajo, y sensores
    for a, e, g in ((20, 42, 52), (160, 42, -52), (208, 42, 48), (328, 42, -48), (112, -40, 74), (248, -40, -74)):
        s = 1 if e > 0 else -1; M = E(a, e, 0, .008); u = M.to_3x3(); n, y, x = u @ V(0, 0, 1), u @ V(0, s, 0), u @ V(1, 0, 0); d = (y * math.cos(gr(g)) + x * math.sin(gr(g))).normalized(); O += [cub((.07, .09, .035), "aluminio_negro", (0, 0, .014), M), disco(.02, .02, "laton", 8, z=.03, M=M)]
        O += fleje([M.translation + n * (.044 + .10 * q + (.55 if e > 0 else .75) * q * q) + d * q for q in (0, .1, .2, .31, .42)], .020, .0016, "laton", n)
    for a, e in ((62, -20), (120, -30), (232, 22), (318, -28)): M = E(a, e, 0, .006); O += [disco(.055, .012, "aluminio", 16, M=M), disco(.026, .020, "titanio", 10, M=M)]; O.append(pern([M @ Rot(60 * i) @ Tr(.043, 0, .0115) for i in range(6)], .005))
    # ---- remiendos, calcos y huellas de uso
    for a, e, w, h, g in ((63, 26, .16, .11, 6), (118, 44, .12, .09, -12), (226, -28, .19, .10, 9), (312, 14, .13, .12, -5), (36, -47, .15, .09, 14)): m = E(a, e, g, .0085); O.append(cinta_en(F, [(lat(e) - h / 2, a), (lat(e) + h / 2, a)], w, .0105, "cinta_plata"))
    A = Mt[0]; O += [calm("acceso", en(A, 0, .345), .055), calm("mano", en(A, .13, -.17), .07), calm("no_abrir", en(Mt[1], 0, .20), .06), calm("explosivo", en(Mt[1], 0, -.06), .13), calm("placa_general", en(Mt[2], -.17, -.07), .075), calm("serie_3", en(Mt[2], .2, -.03), .04), calm("num_3", en(A, -.02, -.28), .13)]
    O += [calm("umbilical", E(283, 46.5, 0, .012), .035), calm("precaucion", E(62, -6, 0, .012), .10), calm("rasponazo_1", E(128, -16, 20, .012), .16), calm("rasponazo_0", E(232, 2, -30, .012), .16), calm("humedad_0", E(318, -44, 0, .012), .22), calm("aceite_1", en(Mt[2], .08, -.33), .12), calm("polvo_gris", E(28, -30, 0, .012), .30)]
    return [armar("capsula_esfera", [o for o in O if o], pila(L), ao=.30, extra=dict(_pareja=.045))]

# =============================================================== CAPSULA DE CAMPANA ===============================================================
def sup(F, t, az): return lambda x, y, h=0.0: F.pt(t + y, az + math.degrees(x / F.en(t + y)[0].x), h)
@conjunto
def tapa_oval(F, t, az, a, b, mt, ma="aluminio", n=26, rb=.008, lados=40, k=.875, cordon=None):
    """Tapa ovalada que sigue la curva del casco: marco con pernos y tapa apenas abombada; 'cordon' = color del cordon de corte."""
    q = sup(F, t, az); el = lambda e, h: [q(a * e * math.cos(TAU * i / lados), b * e * math.sin(TAU * i / lados), h) for i in range(lados)]; O = []
    for nm, m, R in (("mar", ma, ((1, -.005), (1, .014), (.985, .018), (k + .015, .018), (k, .008))), ("tap", mt, ((k, .008), (k - .012, .021), (.72, .026), (.36, .029)))) + ((("cor", cordon, ((k + .004, .017), (k + .012, .026), (k + .032, .026), (k + .040, .017))),) if cordon else ()):
        vs = [p for e, h in R for p in el(e, h)]; fs = [(j * lados + i, j * lados + (i + 1) % lados, (j + 1) * lados + (i + 1) % lados, (j + 1) * lados + i) for j in range(len(R) - 1) for i in range(lados)]
        if nm == "tap": fs.append(tuple((len(R) - 1) * lados + i for i in range(lados)))
        us = [[(vs[i].x * .7 + vs[i].y * .7, vs[i].z) for i in f] for f in fs]; O.append(obj(nm, vs, fs, m, us, suave=35))
    c = (1 + k + (.05 if cordon else 0)) / 2; M_ = []
    for i in range(n): w = TAU * (i + .5) / n; y = b * c * math.sin(w); x = a * c * math.cos(w); M_.append(F.marco(t + y, az + math.degrees(x / F.en(t + y)[0].x), 0, .0175))
    O.append(pern(M_, rb)); return O
@conjunto
def boca(M, r=.036, incl=(0, 0), sal=.014, lados=14):
    """Tobera de maniobra al ras, con su labio y garganta oscura (+Z local = hacia donde sale el gas)."""
    N = M @ Rot(incl[0], "X") @ Rot(incl[1], "Y"); return [poner(torno("t", [(r * 1.22, -r * 1.3), (r * 1.22, sal * .8), (r * 1.12, sal), (r, sal), (r * .5, sal - r * 1.1), (0, sal - r * 1.1)], ["inconel", "titanio_quemado", "inconel", "tobera_negra", "hollin"], lados, suave=35), N)], (tuple(N @ Vector((0, 0, sal))), qm(N), r * 2)
def costurar(F, filas, n, fase, mt="tela_gris", w=.026, hl="cuerda", a=.0046, sep=.0095, cada=2, saltar=()):
    """Todas las costuras de un forro: cinta en el fondo del pliegue y dos hileras de hilo a los costados."""
    O = []; h = 360 / n; J = [((filas[0], h * k + fase), (filas[-1], h * k + fase), 1) for k in range(n)] + [((t, fase), (t, fase + 360), cada) for i, t in enumerate(filas[1:-1]) if i + 1 not in saltar]
    for p, q, c in J: O.append(hilo(F, p, q, w, mt, .0022, 0, c)); O += [hilo(F, p, q, a, hl, .0036, s * sep, c) for s in (-1, 1)]
    return O
def cordonera(F, t0, t1, az, w=.024, paso=.05, r=.0032, m="cuerda"):
    """Cordon cruzado en zigzag que ata dos panos del forro, con sus ojales."""
    n = max(2, round((t1 - t0) / paso)); A = [(t0 + (t1 - t0) * i / n, w if i % 2 else -w) for i in range(n + 1)]; g = lambda t, x: az + math.degrees(x / F.en(t)[0].x); return [tubo("cable", [F.pt(t, g(t, x), F.h(t, g(t, x)) + .0065) for t, x in A], r, m, 3, tapas=False), repetir(torno("h", [(.0075, -.003), (.0055, .0065), (0, .0065)], "laton", 5, suave=20), [F.marco(t, g(t, x * 1.12), 0, F.h(t, g(t, x * 1.12))) for t, x in A], 20)]

VERDE = "pintura_musgo"
@P.pieza("capsula_campana")
def capsula_campana():
    D, L = medidas("capsula_campana"); R = D / 2; O = []; eng = []; th = math.tan(gr(7)); r0, z0, z1, ro = 1.072, .232, 1.40, .84; r1 = r0 - (z1 - z0) * th; xc, zc_ = r1 - ro * math.cos(gr(7)), z1 - ro * math.sin(gr(7)); aT = math.degrees(math.acos((.437 - xc) / ro))
    F = Forma([(r0 - (z - z0) * th, z) for z in np.linspace(z0, z1, 7)[:-1]] + [(xc + ro * math.cos(gr(a)), zc_ + ro * math.sin(gr(a))) for a in np.linspace(7, aT, 17)]); ls = F.de(z1); lt = F.L; zt = F.p[-1].y; E = lambda t, az, giro=0.0, f=0.0: F.marco(t, az, giro, f); H = F.de
    # ---- escudo de base apenas curvo, sin quemar, y aro de union con el modulo de servicio
    O += [torno("esc", [(0, 0), (.35, .015), (.65, .052), (.88, .100), (1.00, .138), (1.060, .165)], "ablativo", 60, suave=40), torno("aro", [(1.060, .165), (1.088, .176), (1.098, .190), (1.100, .200), (1.100, .222), (1.092, .230), (1.078, .234), (1.070, .240)], ["fibra_vidrio"] * 2 + ["aluminio"] * 5, 60, suave=30)]
    O.append(pern([Rot(10 * i + 5) @ Tr(1.0985, 0, .211) @ Rot(90, "Y") for i in range(36)], .0068, .0014)); O.append(pern([Rot(60 * i) @ Tr(q, 0, .001 + .135 * (q / 1.0) ** 2.1) @ Rot(180, "X") for i in range(6) for q in (.55, .93)], .016))
    # ---- forro termico verde oscuro en panos, con cintas, pespuntes y cordoneras
    filas = [.012, .40, .80, ls, ls + (lt - ls) * .52, lt - .01]; n = 14; h = 360 / n; raros = {(0, 2): "tela_gris", (1, 9): "acolchado", (2, 5): "tela_gris", (0, 12): "acolchado", (3, 11): "tela_gris", (2, 0): "acolchado"}
    O.append(forrar(F, filas, n, VERDE, .015, 6, fase=h / 2, raros=raros, arr=.007, sem=2, paso=.10, sub=2)); O += costurar(F, filas, n, h / 2)
    for k, a, b in ((1, .05, .38), (5, .44, .78), (9, .05, .78), (12, .84, ls - .03)): O += cordonera(F, a, b, h * k + h / 2)
    # ---- aro de arriba con brida para el modulo orbital y escotilla hundida
    O += [torno("ar", [(.430, zt - .012), (.452, zt - .004), (.452, zt + .040), (.436, zt + .050), (.436, L - .034), (.468, L - .026), (.468, L), (.385, L), (.385, L - .075)], ["aluminio"] * 8, 52, suave=30), torno("jt", [(.386, L - .066), (.374, L - .052), (.362, L - .066)], "goma_roja", 40), torno("tp", [(.376, L - .078), (.366, L - .058), (.30, L - .046), (.17, L - .036), (0, L - .032)], "librea", 40, suave=40)]
    O.append(pern([Rot(15 * i) @ Tr(.4675, 0, L - .013) @ Rot(90, "Y") for i in range(24)], .0075, .004)); O.append(pern([Rot(30 * i + 15) @ Tr(.342, 0, L - .054) for i in range(12)], .009, .006))
    O += [torno("vo", [(.082, L - .020), (.095, L - .014), (.108, L - .020), (.095, L - .026), (.082, L - .020)], "aluminio_negro", 20, suave=50), disco(.026, .026, "titanio", 10, z=L - .035)] + [barra("ra", (.024 * math.cos(gr(a)), .024 * math.sin(gr(a)), L - .020), (.09 * math.cos(gr(a)), .09 * math.sin(gr(a)), L - .020), .006, "aluminio", 5) for a in (30, 150, 270)] + [disco(.030, .018, "aluminio", 12, z=L - .043, M=Rot(40) @ Tr(.22, 0)), disco(.013, .026, "laton", 8, z=L - .043, M=Rot(40) @ Tr(.22, 0))]
    O += [bl((.055, .05, .030), "titanio", M=Rot(90 * i + 45) @ Tr(.463, 0, zt + .018), b=.005) for i in range(4)] + [barra("rt", Rot(90 * i + 45) @ Vector((.470, -.055, zt + .024)), Rot(90 * i + 45) @ Vector((.470, .055, zt + .024)), .007, "inox_pulido", 6) for i in range(4)]
    # ---- dos ventanillas con collar de sacrificio alrededor
    for a in (0, 180):
        M = E(H(1.06), a, 0, .004); O += [poner(torno("co", [(.228, -.014), (.222, .016), (.190, .026), (.180, .026), (.176, .010)], "ablativo_quemado", 32, suave=30), M), poner(torno("ve", [(.178, -.004), (.178, .022), (.170, .032), (.126, .032), (.118, .022), (.118, .004)], "titanio", 32, suave=30), M), poner(torno("vi", [(.120, .008), (0, .008)], "vidrio_oscuro", 24), M), poner(torno("jg", [(.121, .013), (.112, .011), (.111, .007)], "goma", 28), M)]
        O.append(pern([M @ Rot(30 * i + 15) @ Tr(.148, 0, .0315) for i in range(12)], .0075)); O.append(pern([M @ Rot(45 * i) @ Tr(.206, 0, .021) for i in range(8)], .006, None, "hollin"))
    # ---- periscopio: caja con dos lentes, una mira al frente y otra hacia abajo
    M = E(H(1.06), 270, 0, .004); O += [bl((.27, .37, .018), "aluminio", (0, 0, .006), .005, M), bl((.185, .27, .070), "aluminio_negro", (0, .005, .045), .012, M), bl((.150, .10, .022), "titanio", (0, .075, .088), .006, M)]; O.append(pern([M @ Tr(x, y, .015) for x in (-.118, .118) for y in (-.165, -.055, .055, .165)], .008))
    O += [poner(torno("le", [(.050, .078), (.050, .093), (.043, .098), (.036, .096), (.036, .086), (0, .086)], ["titanio"] * 4 + ["vidrio_oscuro"], 20, suave=30), M @ Tr(0, -.045, 0)), poner(torno("le", [(.026, 0), (.026, .012), (.020, .014), (.020, .008), (0, .008)], ["titanio"] * 3 + ["vidrio_oscuro"], 14, suave=30), M @ Tr(0, .075, .096)), bl((.03, .06, .04), "titanio", (.105, -.03, .034), .004, M)] + conector(.012, "aluminio_oro", M @ Tr(.105, -.075, .026) @ Rot(90, "X"))
    # ---- tapas ovaladas de los paracaidas: principal grande y reserva chica, a los costados de la escotilla
    for a, w, q, t, m, n_ in ((319, .40, .255, ls + .36, "acolchado", 30), (205, .335, .215, ls + .33, "acolchado", 26)):
        O += tapa_oval(F, t, a, w, q, m, n=n_, cordon="goma_roja"); s = sup(F, t, a)
        for x in (-1, 1): g = F.marco(t - q * .55, a + math.degrees(x * w * .95 / F.en(t)[0].x), 0, .006); O += [bl((.055, .045, .030), "titanio", (0, 0, .010), .004, g), disco(.012, .034, "laton", 7, M=g @ Tr(0, 0, .010))]
        O += [calm("explosivo", F.marco(t + .10, a, 0, .032), .11), calm("no_abrir", F.marco(t - .06, a, 0, .032), .055)]
    # ---- toberas chicas de peroxido: cuatro arriba para cabeceo y guinada, dos pares tangenciales abajo para el rolido
    for a in (38, 128, 231, 309): M = E(H(1.30), a, 0, .012); O += [bl((.15, .15, .016), "inconel", (0, 0, 0), .004, M), bl((.095, .10, .024), "titanio", (0, .004, .014), .008, M)]; O.append(pern([M @ Tr(x, y, .008) for x in (-.06, .06) for y in (-.06, .06)], .0065)); q, g = boca(M @ Tr(0, .004, .014), .031, (-24, 0), .028); O += q; eng.append((f"tob{len(eng)}", *g))
    for a in (64, 244):
        M = E(H(.61), a, 0, .012); O += [bl((.30, .15, .016), "inconel", (0, 0, 0), .004, M), bl((.120, .090, .050), "titanio", (0, 0, .027), .012, M)]; O.append(pern([M @ Tr(x, y, .008) for x in (-.135, .135) for y in (-.06, .06)] + [M @ Tr(0, y, .008) for y in (-.06, .06)], .0065))
        for s in (-1, 1): q, g = boca(M @ Tr(s * .050, 0, .026), .024, (0, s * 78), .020); O += q; eng.append((f"tob{len(eng)}", *g))
    # ---- placa umbilical con mazos hacia la base
    M = E(H(.78), 105, 0, .006); O += [bl((.32, .24, .020), "aluminio_negro", (0, 0, .007), .004, M), bl((.27, .18, .028), "titanio", (0, 0, .028), .006, M)]; O.append(pern([M @ Tr(x, y, .016) for x in (-.147, .147) for y in (-.10, 0, .10)], .008))
    for j, y in enumerate((-.055, 0, .055)):
        for i in range(5): O += conector(.0125, "aluminio_oro" if (i + 2 * j) % 5 else "aluminio_negro", M @ Tr(-.096 + .048 * i, y, .041))
    for i, x in enumerate((-.096, -.048, 0, .048, .096)): O += tubo_sup(F, [M @ Vector((x, -.055, .062)), M @ Vector((x, -.082, .064)), M @ Vector((x * 1.02, -.135, .040)), (H(.56), 105 + x * 60), (H(.40), 105 + x * 60), (H(.27), 105 + x * 60), F.pt(H(.24), 105 + x * 60, .008)], .009, ("plastico_negro", "nylon_naranja", "plastico_negro", "tela_gris", "plastico_negro")[i], .004)
    m = E(H(.38), 105, 0, .006); O.append(bl((.26, .024, .026), "inox_usado", (0, 0, .010), .004, m))
    # ---- valvulas de ventilacion, antenas de ranura y agarraderas para la recuperacion
    for a in (86, 98): M = E(ls + .60, a, 0, .004); O += [disco(.046, .018, "aluminio", 14, M=M), disco(.026, .034, "titanio", 10, M=M)]; O.append(pern([M @ Rot(60 * i) @ Tr(.036, 0, .0175) for i in range(6)], .005))
    for a, t in ((347, H(.42)), (167, H(.42))): M = E(t, a, 0, .005); O += [bl((.36, .055, .014), "fibra_vidrio", (0, 0, .003), .004, M), bl((.30, .010, .004), "laton", (0, 0, .0115), 0, M)]; O.append(pern([M @ Tr(x, 0, .0095) for x in (-.166, .166)], .007))
    for a in (152, 22): O += asa(.24, .042, .010, "pintura_amarilla", E(ls + .52, a, 0, .004))
    # ---- remiendos, calcos y huellas de manejo
    O += [parche(F, t, a, w, q, g, m) for a, t, w, q, g, m in ((288, H(.50), .20, .12, 7, "cinta_plata"), (208, H(.86), .15, .11, -10, "tela_gris"), (22, H(1.22), .17, .10, 6, "cinta_plata"), (140, H(.98), .20, .14, -6, "tela_gris"), (325, H(.76), .13, .10, 12, "cinta_plata"), (252, ls + .22, .15, .10, -8, "tela_gris"))]
    c = lambda nm, z, a, alto, giro=0.0, f=.0150: calm(nm, E(z if z > 2 else H(z), a, giro, f), alto)
    O += [c("acceso", 1.33, 283, .060), c("precaucion", .70, 303, .10), c("no_tocar", .775, 283, .060), c("num_7", .76, 214, .17), c("corrosivo", .74, 236, .060), c("umbilical", .965, 105, .045, 0, .0155), c("no_pisar", .60, 18, .075), c("placa_general", .58, 262, .075), c("serie_5", .38, 262, .050), c("mano", .84, 24, .08), c("rasponazo_0", .46, 300, .20, 30), c("rasponazo_2", 1.02, 58, .20, -20), c("humedad_1", .52, 190, .26), c("polvo_gris", .40, 330, .32), c("polvo_gris", .42, 140, .34), c("izar", 1.30, 158, .06)]
    return [armar("capsula_campana", [o for o in O if o], pila(L, *eng), ao=.30, extra=dict(_pareja=.045, borde=round(z0, 3)))]

# =============================================================== MODULO ORBITAL ===============================================================
@conjunto
def pasamanos(F, P_, alto=.040, r=.0095, mt="pintura_amarilla", postes=1):
    """Baranda que sigue la curva del casco: barra a altura constante, puntas que bajan al pie y postes intermedios."""
    Q = []
    for i, ((t0, a0), (t1, a1)) in enumerate(zip(P_, P_[1:])): m = max(1, round(math.hypot(t1 - t0, gr(a1 - a0) * F.en((t0 + t1) / 2)[0].x) / .16)); Q += [(t0 + (t1 - t0) * j / m, a0 + (a1 - a0) * j / m) for j in range(m)]
    Q.append(P_[-1]); O = [tubo("asa", [F.pt(*Q[0], .004)] + [F.pt(t, a, alto) for t, a in Q] + [F.pt(*Q[-1], .004)], r, mt, 6, curva=alto * .45, seg=2)]; M_ = [F.marco(*Q[0]), F.marco(*Q[-1])] + [F.marco(*Q[round((len(Q) - 1) * (i + 1) / (postes + 1))]) for i in range(postes)]
    O.append(repetir(disco(r * 2.6, .016, "aluminio", 9), M_)); O.append(repetir(torno("p", [(r * .7, .01), (r * .7, alto)], mt, 5), M_[2:])) if postes else None; return O
@conjunto
def ojo_buey(F, t, az, r=.12, tapa=1, e=.012):
    """Ventanilla redonda con su tapa protectora abierta al costado (tapa = +1 derecha, -1 izquierda)."""
    M = F.marco(t, az, 0, e); K = lambda x: F.marco(t, az + math.degrees(x / F.en(t)[0].x), 0, e); O = [poner([torno("ve", [(r * 1.55, -.012), (r * 1.55, .018), (r * 1.48, .027), (r * 1.06, .027), (r, .018), (r, .002)], "titanio", 28, suave=30), torno("vi", [(r * 1.01, .006), (0, .006)], "vidrio_oscuro", 24), torno("jg", [(r * 1.01, .011), (r * .94, .009), (r * .93, .005)], "goma", 24), pern([Rot(30 * i + 15) @ Tr(r * 1.27, 0, .0265) for i in range(12)], .0072)], M)]
    N = K(tapa * r * 3.05); O += [disco(r * 1.38, .016, "aluminio", 26, z=-.004, M=N), poner(torno("jt", [(r * 1.22, .010), (r * 1.20, .016), (r * 1.10, .016), (r * 1.08, .010)], "goma_roja", 24), N)]; N = K(tapa * r * 1.62); O += [bl((r * .60, r * .5, .024), "titanio", (0, 0, .010), .004, N), poner(torno("bi", [(.009, -r * .34), (.009, r * .34)], "inox_pulido", 7), N @ Tr(0, 0, .026) @ Rot(90, "X"))]; return plano(O)
@P.pieza("modulo_orbital")
def modulo_orbital():
    D, L = medidas("modulo_orbital"); R = 1.060; O = []; a0 = math.acos(.462 / R); a1 = math.acos(.545 / R); zb0 = .080 + R * math.sin(a0); zb1 = L - .080 - R * math.sin(a1); f = rampa(zb0, zb1)
    F = Forma([(R * math.cos(g), zb0 + R * math.sin(g)) for g in np.linspace(-a0, 0, 15)] + [(R, z) for z in np.linspace(zb0, zb1, 6)[1:-1]] + [(R * math.cos(g), zb1 + R * math.sin(g)) for g in np.linspace(0, a1, 15)]); E = lambda t, az, giro=0.0, h=0.0: F.marco(t, az, giro, h); t0, t1, tf = R * a0, R * a0 + zb1 - zb0, F.L; tm = (t0 + t1) / 2
    # ---- forro acolchado: dos medias esferas y el tramo recto, con cintas, hilo y cordoneras
    filas = [.012, t0 * .52, t0, t1, t1 + (tf - t1) * .53, tf - .012]; n = 14; h = 360 / n; raros = {(0, 1): "tela_gris", (1, 6): "acolchado", (2, 0): "tela_gris", (2, 8): "acolchado", (3, 12): "acolchado", (3, 4): "tela_gris", (4, 9): "acolchado", (1, 11): "tela_gris", (4, 2): "tela_gris"}
    O.append(lin(forrar(F, filas, n, VERDE, .016, 6, raros=raros, arr=.008, sem=5, paso=.145, sub=2))); C = costurar(F, filas, n, 0); O += [lin(q) for q in C[:3 * n]] + [zc(q, 0 if i < 6 else 1) for i, q in enumerate(C[3 * n:])]
    for k, a, b in ((2, .10, t0 * .5), (6, t1 + .04, t1 + .50), (9, t0 * .56, t0 - .02), (13, t1 + .03, t1 + .52)): O += cordonera(F, a, b, h * k)
    # ---- brida de abajo (se une a la capsula) con sus trabas pirotecnicas
    O += [torno("ab", [(.40, .016), (.40, 0), (.468, 0), (.468, .026), (.440, .034), (.440, .066), (.478, .080), (.478, .098), (.466, .104)], "aluminio", 52, suave=30), torno("fo", [(0, .030), (.30, .030), (.315, .016), (.401, .016)], "aluminio_cepillado", 36, suave=30), pern([Rot(15 * i + 7) @ Tr(.4675, 0, .013) @ Rot(90, "Y") for i in range(24)], .0075, .004), disco(.05, .018, "titanio", 14, z=.0, M=Tr(0, 0, .030) @ Rot(180, "X"))]
    for i in range(6): M = Rot(60 * i + 30) @ Tr(.446, 0, .050) @ Rot(90, "Y"); O += [bl((.030, .085, .050), "titanio", (0, 0, .018), .005, M), poner(torno("pi", [(.014, -.055), (.014, .040), (.009, .046), (.009, .062), (0, .062)], ["inox_usado"] * 3 + ["laton"], 9, suave=30), M @ Tr(0, .04, .026) @ Rot(-90, "X"))]
    # ---- puerto de acople de arriba: aro con ocho trabas y cono receptor
    zt = L - .080; O += [torno("aa", [(.548, zt - .022), (.566, zt - .012), (.566, zt + .012), (.545, zt + .022), (.545, L - .030), (.580, L - .022), (.580, L), (.515, L), (.512, L - .034), (.455, L - .034)], "aluminio", 50, suave=30), torno("jt", [(.503, L - .034), (.497, L - .024), (.485, L - .024), (.479, L - .034)], "goma_roja", 44), torno("co", [(.456, L - .034), (.440, L - .024), (.425, L - .030), (.300, L - .125), (.120, L - .262), (.105, L - .275), (.105, L - .320), (0, L - .320)], ["aluminio", "aluminio", "aluminio_cepillado", "aluminio_cepillado", "titanio", "titanio", "aluminio_negro"], 44, suave=30)]
    O += [torno("an", [(q + .008, L - a), (q + .004, L - a + .010), (q - .006, L - a + .002)], "titanio", 36, suave=30) for q, a in ((.300, .125), (.205, .197))] + [pern([Rot(12 * i) @ Tr(.5795, 0, L - .011) @ Rot(90, "Y") for i in range(30)], .0072, .004), pern([Rot(30 * i + 15) @ Tr(.438, 0, L - .026) for i in range(12)], .008, .005)]
    for i in range(8): M = Rot(45 * i + 22.5) @ Tr(.490, 0, L - .034); O += [cub((.042, .060, .020), "titanio", (0, 0, .009), M), cub((.022, .026, .010), "inox_pulido", (-.004, 0, .023), M)]
    for i, a in enumerate((8, 98, 188, 278)): O += conector(.017, "aluminio_oro" if i % 2 else "aluminio_negro", Rot(a) @ Tr(.545, 0, L - .052) @ Rot(90, "Y"))
    # ---- escotilla ovalada al costado: marco con pernos, bisagras, volante y valvula de igualacion (todo un conjunto: al estirar el modulo se mueve entero)
    aE = 292; S = lambda x, y, giro=0.0, e=0.0: E(tm + y, aE + math.degrees(x / F.en(tm + y)[0].x), giro, e); a, b = .355, .430; H = tapa_oval(F, tm, aE, a, b, "librea", n=30, rb=.0085, lados=44, k=.86); M = S(-.02, -.02, 0, .028)
    H += poner([torno("vo", [(.072, .022), (.084, .029), (.096, .022), (.084, .015), (.072, .022)], "aluminio_negro", 20, suave=50), torno("ej", [(.030, -.004), (.026, .012), (.018, .026), (0, .026)], "titanio", 12, suave=30)] + [barra("ra", (0, 0, .020), (.080 * math.cos(gr(g)), .080 * math.sin(gr(g)), .022), .006, "aluminio", 5) for g in (30, 150, 270)], M)
    for y in (-.20, .20): M = S(a * .95 * math.sqrt(1 - (y / b) ** 2), y, 0, .014); H += [bl((.105, .060, .022), "titanio", (-.010, 0, .006), .005, M), poner(torno("bi", [(.011, -.040), (.011, .040)], "inox_pulido", 8), M @ Tr(.018, 0, .018) @ Rot(90, "X"))]
    M = S(-.155, -.18, 0, .028); H += [disco(.034, .010, "aluminio", 14, M=M), disco(.016, .018, "laton", 8, M=M)] + asa(.20, .030, .0085, "inox_usado", S(-.175, .08, 90, .027)) + [pern([S(x, y, 0, .024) for x, y in ((-.05, .30), (.05, .30), (0, -.33))], .009)]; O += junto(H)
    # ---- ventanilla con tapa abierta, valvulas y luces
    O += ojo_buey(F, t1 + .12, 232, .115, 1); O += ojo_buey(F, tm, 72, .115, -1)
    for a_ in (150, 163): M = E(t0 - .30, a_, 0, .010); O += [disco(.050, .018, "aluminio", 14, M=M), disco(.030, .032, "titanio", 10, M=M), pern([M @ Rot(60 * i) @ Tr(.040, 0, .0175) for i in range(6)], .0055)]
    for a_, t in ((262, tf - .27), (322, tf - .27)):
        M = E(t, a_, 0, .010); u = (V(math.cos(gr(a_)), math.sin(gr(a_)), .55)).normalized(); O += junto([bl((.090, .075, .014), "aluminio", (0, 0, .004), .003, M), barra("so", M @ Vector((0, 0, .005)), M @ Vector((0, 0, .070)), .013, "aluminio", 7), poner(torno("lu", [(.022, -.045), (.030, -.040), (.044, .010), (.048, .012), (.048, .026), (.040, .026), (.040, .016), (0, .016)], ["aluminio_negro"] * 5 + ["aluminio", "espejo"], 14, suave=35), marco(M @ Vector((0, 0, .098)), u))])
    # ---- barandas: dos al lado de la escotilla, una arriba y dos que suben hasta el puerto
    for x in (-.475, .475): d = math.degrees(x / R); O += pasamanos(F, [(t0 + .02, aE + d), (t1 - .02, aE + d)])
    O += pasamanos(F, [(t1 + .28, aE - 17), (t1 + .28, aE + 17)], postes=1); O += pasamanos(F, [(t1 + .30, 205), (tf - .20, 205)]); O += pasamanos(F, [(t1 + .12, 345), (tf - .20, 345)], postes=2); O += pasamanos(F, [(t0 - .55, 250), (t0 - .08, 250)])
    # ---- conducto de cables de punta a punta, con abrazaderas y dos cables sueltos al lado
    aC = 128; O += [lin(cinta_en(F, [(.09, aC), (t0, aC), (t1, aC), (tf - .11, aC)], .085, .034, "aluminio"))]
    for t in (.20, t0 * .55, t0 - .05, t1 + .05, t1 + .52, tf - .20): M = E(t, aC, 0, .034); O += [junto([bl((.135, .030, .012), "titanio", (0, 0, .001), .003, M), *[bl((.022, .030, .036), "titanio", (s * .056, 0, -.017), .003, M) for s in (-1, 1)], pern([M @ Tr(s * .056, 0, .001) for s in (-1, 1)], .0065)])]
    O += junto([bl((.20, .15, .045), "aluminio_negro", (0, 0, .020), .008, E(tf - .32, 146, 0, .012))] + [q for i in range(3) for q in conector(.013, "aluminio_oro", E(tf - .32, 146, 0, .012) @ Tr(-.06 + .06 * i, -.075, .022) @ Rot(90, "X"))])
    for i, m in enumerate(("nylon_naranja", "plastico_negro", "plastico_negro")): x = 140 - i * 2.2; O += [lin(o) for o in tubo_sup(F, [E(tf - .32, 146, 0, .012) @ Vector((-.06 + .06 * i, -.112, .022)), (tf - .56, x + 1), (t1, x), (t0, x), (t0 * .5, x), (.05, x), F.pt(.0, x, .012)], .0085, m, .016)]
    # ---- antenas: plato de encuentro en su brazo, plaqueta, bocina y cuatro flejes
    M = E(t1 + .40, 30, 0, .010); b0 = M.translation; u = V(math.cos(gr(30)), math.sin(gr(30)), 0); b1 = u * .900 + V(0, 0, L - .325); N = marco(b1, (u + V(0, 0, 1.1)).normalized())
    O += junto([bl((.16, .12, .020), "aluminio", (0, 0, .006), .004, M), pern([M @ Tr(x, y, .016) for x in (-.06, .06) for y in (-.04, .04)], .008), barra("br", b0, b1, .016, "titanio", 8)] + [barra("br", M @ Vector((x, -.04, .01)), b0.lerp(b1, .72), .008, "titanio", 6) for x in (-.06, .06)] + [poner(torno("pl", [(0, .030)] + [(r_, z + .030) for r_, z in paraboloide(.155, .085, .04, 4)] + [(.160, .106), (.155, .112)] + [(r_, z + .036) for r_, z in paraboloide(.150, .085, 0, 4)][::-1], ["fibra_vidrio"] * 12, 28, suave=45), N), poner(torno("bo", [(.030, -.03), (.030, .034), (0, .034)], "aluminio_negro", 12, suave=30), N), poner(torno("al", [(.006, .036), (.006, .115), (.019, .120), (.019, .134), (0, .136)], ["inox_usado", "laton", "laton", "laton"], 8, suave=30), N)])
    M = E(t1 + .55, 178, 0, .010); O += junto([bl((.26, .26, .020), "aluminio", (0, 0, .085), .005, M), bl((.235, .235, .010), "fibra_vidrio_verde", (0, 0, .097), .003, M)] + [cub((.085, .085, .003), "cobre", (x, y, .103), M) for x in (-.055, .055) for y in (-.055, .055)] + [barra("so", M @ Vector((x, y, -.01)), M @ Vector((x, y, .08)), .010, "titanio", 6) for x in (-.09, .09) for y in (-.09, .09)])
    M = E(t1 + .58, 100, 0, .010); O += junto([bl((.11, .11, .024), "aluminio", (0, 0, .008), .005, M), poner(torno("bc", [(.022, .012), (.022, .060), (.056, .150), (.060, .150), (.060, .146)], ["aluminio_oro"] * 4, 14, suave=30), M), poner(torno("bc", [(.054, .148), (.018, .066), (0, .066)], "aluminio_negro", 14), M)])
    for a_, g in ((64, -38), (246, 34), (340, -30), (158, 36)):
        M = E(tf - .16, a_, 0, .010); w = M.to_3x3(); nn, y, x = w @ V(0, 0, 1), w @ V(0, 1, 0), w @ V(1, 0, 0); d = (V(math.cos(gr(a_)), math.sin(gr(a_)), 0) * .8 + V(0, 0, 1) * .2 + x * math.sin(gr(g)) * .8).normalized(); O += junto([cub((.060, .070, .030), "aluminio_negro", (0, 0, .012), M), disco(.017, .016, "laton", 8, z=.026, M=M)] + fleje([M.translation + nn * (.040 + .035 * k) + d * k * .42 for k in (0, .25, .55, .8)], .018, .0015, "laton", nn))
    # ---- remiendos, calcos y huellas de manejo
    O += [parche(F, t, a_, w, q_, g, m) for a_, t, w, q_, g, m in ((262, t0 - .20, .20, .13, 8, "cinta_plata"), (322, t0 - .33, .16, .11, -9, "tela_gris"), (200, tm - .05, .19, .12, 5, "cinta_plata"), (106, t0 - .22, .18, .13, -7, "tela_gris"), (18, tm + .1, .14, .10, 10, "cinta_plata"), (222, t0 - .52, .15, .10, -6, "tela_gris"))]
    c = lambda nm, t, a_, alto, giro=0.0, e=.017: calm(nm, E(t, a_, giro, e), alto); O += [calm("acceso", S(.0, .235, 0, .0275), .050), calm("mano", S(.13, -.19, 0, .0275), .075), calm("num_2", S(-.02, -.245, 0, .0275), .11)]
    O += [c("no_tocar", t1 + .38, 178 + 13, .055), c("precaucion", t1 + .12, 30, .10), c("placa_general", tm + .02, 262, .080), c("serie_6", tm - .12, 262, .050), c("venteo", t0 - .20, 156, .050), c("no_pisar", t0 - .48, 292, .075), c("umbilical", tm, 163, .05), c("rasponazo_1", t0 - .30, 204, .20, 25), c("rasponazo_0", tm - .1, 340, .18, -15), c("humedad_0", t0 - .62, 232, .26), c("polvo_gris", t0 - .60, 318, .32), c("polvo_gris", t0 - .55, 60, .34), c("humedad_1", t1 + .06, 212, .20)]
    return [armar("modulo_orbital", [o for o in O if o], pila(L), f, L, kmin=.84, ao=.30, extra=dict(_pareja=.045, _piso={VERDE: .72, "tela_gris": .72, "acolchado": .72, "cuerda": .72}))]

# ---------------------------------------------------------------- niveles de detalle propios
def _decimado(c, r, fijo=None, k=50):
    """Decima; los vertices de 'fijo' (bordes entre telas de distinto material) casi no se mueven, asi los remiendos conservan la forma."""
    if r > .97: return c
    m = c.modifiers.new("d", "DECIMATE"); m.ratio = r; m.use_collapse_triangulate = True
    if fijo is not None: g = c.vertex_groups.new(name="libre"); g.add([int(i) for i in np.flatnonzero(~fijo)], 1.0, "REPLACE"); m.vertex_group = "libre"; m.vertex_group_factor = k
    aplicar(c); c.vertex_groups.clear(); return c
def _saltear(c, pasada):
    """Saca de las cintas las filas marcadas por 'salteo'."""
    bm = bmesh.new(); bm.from_mesh(c.data); s = bm.verts.layers.float["cinta"]; E = [e for e in bm.edges if 10.5 < e.verts[0][s] < 10.5 + pasada and abs(e.verts[0][s] - e.verts[1][s]) < .1]; bmesh.ops.dissolve_edges(bm, edges=E, use_verts=True, use_face_split=False)
    bm.to_mesh(c.data); bm.free(); c.data.update(); return c
def niveles_nave(ps, muestras, det=False):
    """Oclusion y dos niveles (~45 % y ~16 %). El forro se decima cuidando el borde de cada tela, las cintas pierden filas y se separan un poco para que no las tape, los tornillos se van y el resto se decima parejo."""
    for p in ps:
        o = p.o; me = o.data; piso = p.x.pop("_piso", None); pareja = p.x.pop("_pareja", 0); ignis_bl.hornear_ao(o, p.ao, muestras)
        if pareja: ignis_bl.parejar_ao(o, p.ao, pareja, chicas=.015)
        if piso: ignis_bl.piso_ao(o, piso)
        p.ao = 0; me.calc_loop_triangles(); n = len(me.loop_triangles); S = max(o.dimensions); l, d, t, _ = PM._partes(me); nv = len(me.vertices)
        v = np.empty(nv, np.float32); me.attributes["cinta"].data.foreach_get("value", v); cinta = np.zeros(len(d), bool); cinta[l[v > 5]] = True
        k = np.array([len(q.vertices) for q in me.polygons]); pm = np.repeat([q.material_index for q in me.polygons], k); pv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", pv); lo = np.full(nv, 999); hi = np.full(nv, -1); np.minimum.at(lo, pv, pm); np.maximum.at(hi, pv, pm); borde = lo != hi
        hilo_ = np.zeros(len(d), bool); mc = [i for i, q in enumerate(me.materials) if q and q.name.split(".")[0] == "cuerda"]; hilo_[l[pv[np.isin(pm, mc)]]] = True; hilo_ &= cinta; forro = np.zeros(len(d), bool); forro[t.argmax()] = True; L = []
        for nivel, (meta, corte, rf, alza) in enumerate(((.45, .0125, .58, .003), (.16, .05, .28, .014)), 1):
            viva = (d >= corte * S) | forro; R = [_decimado(PM._solo(o, forro[l]), rf, borde[forro[l]])]; q = cinta & viva & ~(hilo_ if nivel == 2 else False) & ~forro
            if q.any():
                c = _saltear(PM._solo(o, q[l]), nivel - 1); mm = c.data; N = np.empty(len(mm.vertices) * 3, np.float32); mm.vertices.foreach_get("normal", N); V_ = np.empty_like(N); mm.vertices.foreach_get("co", V_); mm.vertices.foreach_set("co", V_ + N * alza); mm.update(); R.append(c)
            tri = lambda c: sum(len(f.vertices) - 2 for f in c.data.polygons); usados = sum(map(tri, R)); q = viva & ~forro & ~cinta; chico = q & (t <= 12); q &= ~chico
            if chico.any(): R.append(PM._solo(o, chico[l])); usados += int(t[chico].sum())
            if q.any(): R.append(_decimado(PM._solo(o, q[l]), max(.08, (meta * n - usados) / t[q].sum()), borde[q[l]], 4))
            if det: print(f"   {p.n:18s} nivel {nivel}: forro {tri(R[0])}  cintas y chico {usados - tri(R[0])}  resto {t[q].sum()} x {max(.08, (meta * n - usados) / t[q].sum()):.2f}")
            c = unir(R, "lod"); ignis_bl._afinar(c, o); L.append(c)
        if p.calcos: d_ = copia(p.calcos); q = d_.data.color_attributes.get("AO") or d_.data.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); q.data.foreach_set("color", [1.0] * (4 * len(d_.data.loops))); L[0] = unir([L[0], d_], "lod")
        for c in L:
            for k in list(c.users_collection): k.objects.unlink(c)
        p.lod_obj = L
    return ps

def principal():
    if sys.argv[1:2] == ["ver"]: return P.main()
    limpiar(); ids = sys.argv[1:]; ps = [p for i in (ids or P.f) for p in P.hacer(i)]; m = int(os.environ.get("AO", "32")); exportar("prueba_" + P.n if ids else P.n, niveles_nave(ps, m, "DET" in os.environ), blend=None if ids else P.n, ao_muestras=m)

if __name__ == "__main__": principal()

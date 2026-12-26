#!/usr/bin/env python3
"""Motores de propelentes que se encienden solos al tocarse (paquete 'motores4'). Usa las herramientas de piezas_motores.py.
Uso:  piezas_motores4.py              exporta el paquete
      piezas_motores4.py ver id1 id2…  [giros=0,90 az=35 el=16 cols=3 celda=420 m=12 sal=archivo.jpg]
"""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import piezas_motores as PM, ignis_bl
from piezas_motores import *

PM.TMP = os.environ.get("HOJAS", tempfile.gettempdir()) + "/"
PM.hornear_ao = ignis_bl.hornear_ao   # la version que tiene en cuenta el tizne de hollin_en
V3 = lambda x, y, z: Vector((x, y, z))

# ---------------------------------------------------------------- versiones livianas de las herramientas (menos lados y tramos, misma silueta)
def podar(P, tol):
    """Saca los puntos del perfil que apartan la curva menos de 'tol' (Douglas-Peucker)."""
    if len(P) < 3: return list(P)
    a, b = Vector(P[0]).to_2d(), Vector(P[-1]).to_2d(); d = (b - a).normalized(); q = [abs((Vector(p).to_2d() - a).x * d.y - (Vector(p).to_2d() - a).y * d.x) for p in P]; i = max(range(1, len(P) - 1), key=lambda k: q[k])
    return podar(P[:i + 1], tol)[:-1] + podar(P[i:], tol) if q[i] > tol else [P[0], P[-1]]

class Campana(Tobera):
    """Tobera con los perfiles podados: solo quedan los puntos que hacen falta para la curva."""
    def __init__(s, *a, tol=.003, **k): super().__init__(*a, **k); s.q = podar(s.p, tol); s._q = [z for _, z in s.q]
    def interior(s, bandas, lados=64, uv=1.0, arriba=24):
        """Cara interna. De la garganta para arriba lleva menos lados. Devuelve una lista."""
        zc = min(s._q, key=lambda z: (round(s.r(z), 4), abs(z - s.zg))); rr = lambda z, n: s.r(z) * (1.012 if n == arriba and z == zc else 1); P = sorted({z for z in s._q} | {z for z, _ in bandas if z < s.zi - .001}, reverse=True); O = []  # la de arriba nace apenas mas ancha: no queda rendija
        for Q, n in (([z for z in P if z >= zc], arriba), ([z for z in P if z <= zc], lados)): O.append(uvk(torno("i", [(rr(z, n), z) for z in Q], [next((m for z, m in bandas if (a + b) / 2 <= z), bandas[-1][1]) for a, b in zip(Q, Q[1:])], n), uv))
        return O
    def ext(s, z0, z1, t0, t1=None, n=None):
        v = s._z; s._z = [z for z in s._q]; r = s.r; s.r = lambda z: float(np.interp(z, v, s._r))
        try: return super().ext(z0, z1, t0, t1)
        finally: s._z = v; del s.r

PARED = {}   # contorno (z, radio) y lados de la ultima pared de cada nombre, para que costuras y cordones le sigan los mismos puntos
def pared(T, z0, z1, t0, t1, bandas, lados=64, n="c1"):
    """Cara externa de la campana entre z0 y z1; bandas = [(z hasta donde llega, material)] de abajo hacia arriba."""
    v = (T._z, T._r); Z = sorted({z for z in T._q if z0 < z < z1} | {z for z, _ in bandas if z0 < z < z1}); T._z, T._r = Z, [T.r(z) for z in Z]
    r = lambda z: float(np.interp(z, *v)); T.r = r
    try: P = Tobera.ext(T, z0, z1, t0, t1)
    finally: T._z, T._r = v; del T.r
    PARED[n] = (sorted((z, r) for r, z in P), lados)
    return torno(n, P, [next((m for z, m in bandas if (a[1] + b[1]) / 2 <= z), bandas[-1][1]) for a, b in zip(P, P[1:])], lados)

def bulones(p, eje, R, n, r, m="titanio", h=None, fase=0, raros=(), otro="laton", faltan=(), lados=None):
    """Corona de cabezas de cinco lados (13 triangulos cada una); las chicas, de cuatro (10)."""
    h = h or r; lados = lados or (5 if r > .0074 else 4); vs, fs, ms = [], [], []; k = lados
    for i in range(n):
        if i in faltan: continue
        a = gr(fase + 360 / n * i); c = Vector((R * math.cos(a), R * math.sin(a), 0)); b = len(vs); g = i * 37 % 72
        vs += [c + Vector((q * math.cos(gr(g + 360 / k * j)), q * math.sin(gr(g + 360 / k * j)), z)) for q, z in ((r, 0), (r * .86, h)) for j in range(k)]; fs += [(b + j, b + (j + 1) % k, b + k + (j + 1) % k, b + k + j) for j in range(k)] + [tuple(range(b + k, b + 2 * k))]; ms += [otro if i in raros else m] * (k + 1)
    return poner(obj("b", vs, fs, ms, suave=20), eje_m(p, eje))

def union(p, eje, r, R=None, e=None, n=8, m="inox_usado", mp="titanio", lados=None, raros=()):
    """Par de bridas de cano: disco con ranura y una corona de bulones."""
    R = R or r * 1.42 + .004; lados = lados or (12 if r < .032 else 14 if r < .06 else 16); e = e or max(.15 * r, .0035); p, d = Vector(p), Vector(eje).normalized(); return [tp(p, d, [(r * .98, -e), (R, -e), (R, -e * .12), (R - e * .5, 0), (R, e * .12), (R, e), (r * .98, e)] if R > .16 else [(r * .98, -e), (R, -e), (R, e), (r * .98, e)], m, lados, 30), bulones(p + d * e, d, (R + r) / 2, n, min((R - r) * .3, r * .2 + .0015), mp, raros=raros)]

def brida_g(r, z, w, h, n, rb, m="inox_usado", mp="titanio", lados=44, raros=(), abajo=True, m2=None):
    """Bridas grandes de la camara con esparragos arriba y tuercas abajo."""
    P = [(r, z - h / 2), (r + w, z - h / 2), (r + w, z), (r + w * .93, z), (r + w * .93, z + h / 2), (r, z + h / 2)]
    return [torno("bi", P, [m] * 2 + [m2 or m] * 3, lados, suave=25), bulones((0, 0, z + h / 2), Z, r + w * .55, n, rb, mp, rb * 1.3, raros=raros)] + ([bulones((0, 0, z - h / 2), -Z, r + w * .55, n, rb, mp, lados=4)] if abajo else [])

def tub(P, r, m="inox_usado", lados=10, cod=1.6, seg=3, sold=True, bri="", n=8, ms=None, mb="inox_usado", tapas=False):
    """Cano con codos y un cordon de soldadura al comienzo de cada codo."""
    Q, marcas = redondo(P, r * cod, seg); O = Grupo([tubo("t", Q, r, m, lados, tapas=tapas)]); O.Q = Q
    if sold: O += [tp(p, d, [(r * .97, -r * .1), (r * 1.09, 0), (r * .97, r * .1)], ms or ("inox_usado" if m == "inconel" else "inconel"), lados, 80) for p, d in marcas[::2]]
    if "a" in bri: O += union(Q[0], Q[1] - Q[0], r, n=n, m=mb)
    if "z" in bri: O += union(Q[-1], Q[-2] - Q[-1], r, n=n, m=mb)
    O.p = Q[-1]; O.d = (Q[-1] - Q[-2]).normalized(); return O

def fina(P, r, m="inox_pulido", lados=6, cod=3.0, seg=2, tuercas="az", mt="inox_usado"):
    """Linea fina con tuerca hexagonal en las puntas."""
    Q, _ = redondo(P, r * cod, seg); O = Grupo([tubo("l", Q, r, m, lados, tapas=False)]); O.Q = Q
    for c, a, b in (("a", 0, 1), ("z", -1, -2)):
        if c in tuercas: O.append(tp(Q[a], Q[b] - Q[a], [(r, 0), (r * 1.8, 0), (r * 1.7, r * 2.3)], mt, 6, 20))
    return O

def ronda(R, a, b, zm, r=.006, m="inox_pulido", r0=None, paso=28, largo=False, grapas=1):
    """Linea fina que sale de la pared en a=(rumbo, z), rodea a la altura zm y entra en b=(rumbo, z). R y r0: numero o funcion de z."""
    f = R if callable(R) else (lambda z: R); g = r0 if callable(r0) else (lambda z: f(z) - r * 5 if r0 is None else r0); d = (b[0] - a[0] + 180) % 360 - 180
    if largo: d -= math.copysign(360, d)
    n = max(1, round(abs(d) / paso)); P = [pol(g(a[1]), *a), pol(f(a[1]), *a)] + [pol(f(zm), a[0] + d * i / n, zm) for i in range(n + 1)] + [pol(f(b[1]), *b), pol(g(b[1]), *b)]; P = [p for i, p in enumerate(P) if i == 0 or (p - P[i - 1]).length > r * 1.2]
    O = fina(P, r, m)
    for i in range(grapas): p, t = en(O.Q, (i + 1) / (grapas + 1)); u = Vector((p.x, p.y, 0)).normalized(); O.append(bloque(p - u * r * 1.5, (r * 4, r * 3.2, r * 2.6), "inox_usado", u, t))
    return O

def enchufe(p, eje, r, m="aluminio_cepillado", lados=7):
    """Conector de cable: tuerca y capuchon."""
    return [tp(p, eje, [(r * 1.3, 0), (r * 1.2, r * 1.7), (r * .6, r * 3.2), (0, r * 3.2)], [m, "goma", "goma"], lados, 30)]

def valv(p, eje, r, act, m="aluminio", ma="aluminio_cepillado", la=None, n=6, bri=True):
    """Valvula principal sobre una linea de radio r, con bridas y actuador perpendicular."""
    p, d, a = Vector(p), Vector(eje).normalized(), Vector(act); a = (a - d * a.dot(d)).normalized(); la = la or r * 4
    O = Grupo([tp(p - d * r * 1.8, d, [(r, 0), (r * 1.45, r * .7), (r * 1.55, r * 1.3), (r * 1.55, r * 2.3), (r * 1.45, r * 2.9), (r, r * 3.6)], m, 12, 40), tp(p, a, [(r * .8, r * 1.1), (r * .8, r * 1.8), (r * 1.15, r * 1.8), (r * 1.15, r * 2.1), (r * .92, r * 2.15), (r * .92, la), (r * .5, la + r * .3), (0, la + r * .3)], ma, 10), bulones(p + a * r * 2.1, a, r * 1.04, 5, r * .11)])
    if bri: O += [q for s in (-1, 1) for q in union(p + d * r * 1.8 * s, d * s, r, n=n)]
    return O + enchufe(p + a * (la + r * .3), a, r * .26)

def valvita(p, eje, r, act, m="inox_usado", ma="aluminio_negro", la=None):
    """Valvula chica de linea fina: cuerpo hexagonal y solenoide."""
    p, d, a = Vector(p), Vector(eje).normalized(), Vector(act); a = (a - d * a.dot(d)).normalized(); la = la or r * 6
    return [tp(p - d * r * 2, d, [(0, 0), (r * 1.7, 0), (r * 1.7, r * 4), (0, r * 4)], m, 6, 20), tp(p, a, [(r * .9, r), (r * .9, r * 2), (r * 1.6, r * 2), (r * 1.6, la), (r * .7, la + r * .5), (0, la + r * .5)], ma, 8, 30)]

def ojal(p, eje, r, e, m="inox_usado"): a = Vector(eje).normalized(); return tp(Vector(p) - a * e / 2, a, [(r * .4, 0), (r, 0), (r, e), (r * .4, e)], m, 8, 30)

def horquilla(p, pas, hacia, w, h, e, sep, m="acero_estructura"):
    """Dos orejas con pasador; el pasador queda a la distancia h de p."""
    M_ = marco(p, pas, hacia); c = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(gr(t)), h + w / 2 * math.sin(gr(t))) for t in (0, 45, 90, 135, 180)]; ej = Vector(pas).normalized(); q = M_ @ Vector((0, 0, h))
    return [poner(placa("o", c, e, m, "YZ"), M_ @ Matrix.Translation((s * sep / 2, 0, 0))) for s in (-1, 1)] + [tp(q - ej * (sep / 2 + e * 1.1), ej, [(0, 0), (w * .22, 0), (w * .22, sep + e * 2.2), (0, sep + e * 2.2)], "titanio", 6, 20)]

def piston(a, b, r, f=.5, entra_=.35, m="aluminio", mv="inox_pulido", pas=None, lado=None, electrico=False):
    """Actuador del cardan entre a (fijo) y b (motor): devuelve (cuerpo, vastago)."""
    a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; pas = Vector(pas or d.orthogonal()); pas = (pas - d * pas.dot(d)).normalized(); lado = Vector(lado) if lado else pas.cross(d); lado = (lado - d * lado.dot(d)).normalized(); lc = L * f; i = r * 1.3; h = lc - i
    C = Grupo([ojal(a, pas, r * .8, r * .8), tp(a + d * i, d, [(0, 0), (r * 1.15, 0), (r * 1.15, r * .55), (r * .95, r * .6), (r * .95, h - r * .6), (r * 1.15, h - r * .55), (r * 1.15, h), (r * .4, h)], [m, "inox_usado", m, m, m, "inox_usado", "inox_usado"], 14)]); q = a + d * (i + h * .5) + lado * r * 1.15
    C += [barra("t", a + d * (i + r * .5) + v, a + d * (lc - r * .5) + v, r * .1, "inox_usado", 4) for v in (pas * r * 1.03, -pas * r * 1.03)] + [tp(a + d * r * .5, d, [(r * .45, 0), (r * .45, r)], "inox_usado", 8)]
    if electrico: C += [tp(q - d * h * .28, d, [(0, 0), (r * .6, 0), (r * .66, r * .1), (r * .66, h * .52), (r * .5, h * .56), (0, h * .56)], "aluminio_negro", 12), bloque(q + d * h * .34, (r * 1.3, r * .9, r * .7), m, lado, d)] + enchufe(q + lado * r * .62, lado, r * .2)
    else: C += [bloque(q, (r * .8, r * 1.1, h * .42), m, lado, d), tp(q + lado * r * .35 - d * r * .8, d, [(0, 0), (r * .3, 0), (r * .3, r * 1.6), (0, r * 1.6)], "aluminio_negro", 8, 30)] + enchufe(q + lado * r * .4 + d * h * .12, lado, r * .18)
    return C, Grupo([tubo("v", [a + d * lc * (1 - entra_), b - d * r * .8], r * .42, mv, 10, tapas=False), tp(b - d * r * 1.7, d, [(r * .42, 0), (r * .58, 0), (r * .58, r * 1.05), (r * .3, r * 1.1)], "inox_usado", 10), ojal(b, pas, r * .8, r * .8)])

def onda(p, eje, r, h, n=4, m="inox_pulido", amp=.14, lados=16):
    """Fuelle de pliegues en zigzag, con un aro en cada punta."""
    q = h / n; P = [(r, 0)]
    for i in range(n): P += [(r * (1 + amp), q * (i + .5)), (r, q * (i + 1))]
    return tp(p, eje, P, m, lados, 75)

def entra(F, M, x, y, zp, L, r, h=.12, m="aluminio", mb="inox_pulido", n=8, baja=.06, sube=.08, lados=16):
    """Linea de alimentacion que cruza el plano del cardan: arriba bridas y fuelle fijos, abajo la camisa movil. Devuelve el punto movil de abajo."""
    q = r * 1.1; z = zp - r * .25; M += [tp((x, y, zp - baja), Z, [(r, 0), (r, baja + sube)], mb, lados)]
    F += [onda((x, y, z), Z, q, h, max(3, round(h / r * 1.4)), mb, .13, lados), tp((x, y, z), Z, [(r * 1.01, 0), (r * 1.36, 0), (r * 1.36, r * .16), (q, r * .16)], "inox_usado", lados, 30), tp((x, y, z + h), Z, [(r, 0), (r, L - z - h)], m, lados)]
    F += union((x, y, z + h), Z, r, n=n, lados=lados) + [tp((x, y, L - r * .32), Z, [(r, 0), (r * 1.4 + .004, 0), (r * 1.4 + .004, r * .32), (r * .8, r * .32), (r * .8, -r * .4)], ["inox_usado"] * 3 + ["hollin"], lados, 30), bulones((x, y, L - r * .32), -Z, r * 1.23, n, r * .1 + .002)]
    return Vector((x, y, zp - baja))

def cruceta(F, M, zp, s, arriba, abajo, m="inox_usado", mc="inox_pulido"):
    """Cardan: plato y horquilla de arriba fijos (pasador en X), horquilla y plato de abajo moviles (pasador en Y), cruz al medio."""
    e = s * .17; p = Vector((0, 0, zp))
    for G, h, k, v in ((F, arriba, 1, X), (M, abajo, -1, Y)):
        G += [tp(p + Z * k * h, -Z * k, [(0, 0), (s * .76, 0), (s * .76, e), (s * .3, e)], m, 20, 30), bulones(p + Z * k * (h - e), -Z * k, s * .62, 8, s * .05)]
        c = [(-s * .27, h * k), (s * .27, h * k)] + [(s * .25 * math.cos(gr(t)), -k * s * .25 * math.sin(gr(t))) for t in (0, 60, 120, 180)]; G += [poner(placa("o", c, e, m, "YZ" if k > 0 else "XZ"), Matrix.Translation(p + v * q * s * .36)) for q in (-1, 1)]
    M.append(bloque(p, (s * .48, s * .48, s * .34), mc))
    for v in (X, Y): M.append(tp(p - v * s * .54, v, [(0, 0), (s * .12, 0), (s * .12, s * 1.08), (0, s * 1.08)], mc, 10, 30))

def marco_t(z0, r0, L, R, r, m="acero_estructura", n=4, abre=22, w=.08, h=.05, fase=45, tor=16, tr=.009, lados=32):
    """Marco de empuje fijo: aro de montaje en z = L y pares de tubos hasta el asiento del cardan (z0, r0)."""
    return Grupo([torno("ba", [(R - w / 2, L - h), (R + w * .1, L - h), (R + w * .1, L - h * .35), (R + w / 2, L - h * .35), (R + w / 2, L), (R - w / 2, L), (R - w / 2, L - h)], m, lados, suave=25), bulones((0, 0, L - h * .35), -Z, R + w * .32, tor, tr, raros=(5, 6))] + [barra("p", pol(r0, fase + 360 / n * k + s * .6, z0), pol(R - w * .2, fase + 360 / n * k + s, L - h * .6), r, m, 8) for k in range(n) for s in (-abre, abre)])

def caja_l(p, tam, m="aluminio_negro", x=(1, 0, 0), z=(0, 0, 1), con=3, lado=-1):
    """Caja electronica: cuerpo, tapa con cuatro tornillos y conectores en un canto."""
    M_ = marco(p, x, z); a, b, c = tam; R = M_.to_3x3(); e = min(tam); O = [poner(caja("c", (a, b, c * .84), m, (0, 0, -c * .08), e * .06, 1), M_), poner(caja("c", (a * .95, b * .95, c * .16), m, (0, 0, c * .42)), M_), fila_tornillos([M_ @ Vector((i * a * .42, j * b * .42, c / 2)) for i in (-1, 1) for j in (-1, 1)], R @ Z, e * .05, "titanio")]
    for i in range(con): O += enchufe(M_ @ Vector((lado * a / 2, b * ((i + .5) / con - .5) * .86, -c * .08)), R @ Vector((lado, 0, 0)), min(b / con * .28, c * .26))
    return O

def haz(P, r, k=2, ms=("plastico_negro",), n=2, atar=2, ma="plastico_blanco", lados=4):
    """Mazo de cables sujeto con precintos finos."""
    O = mazo(P, r, k, ms, n, 0, ma, lados=lados); c = r * (2.1 if k < 3 else 2.3)
    for i in range(atar): p, t = en(O.Q, (i + .5) / atar); O.append(tp(p, t, [(c, -r * .7), (c, r * .7)], ma, 7))
    return O

def sonda(p, eje, r):
    """Sensor de presion o temperatura con su cable."""
    return [tp(p, eje, [(r * 1.5, 0), (r * 1.5, r * 1.3), (r, r * 1.3), (r * .9, r * 4), (r * .6, r * 5.6), (0, r * 5.6)], ["inox_usado", "inox_usado", "laton", "plastico_negro", "plastico_negro"], 6, 30)]

def tiznar(M, zb, fuera=.8, dentro=.55, cen=(0, 0)):
    """Hollin de la campana: por fuera trepa desde la boca hasta 'zb' en lenguas desparejas; por dentro corre en vetas a lo largo."""
    an = lambda x, y: math.atan2(y - cen[1], x - cen[0]); n = lambda a: .5 + .5 * math.sin(3 * a + 1.3 * math.sin(5 * a + .7) + .9 * math.sin(11 * a))
    for o in M:
        k = o.name.split(".")[0]
        if k == "i": hollin_en(o, lambda x, y, z: dentro * (.35 + .65 * n(an(x, y))) + .3 * max(0, 1 - z / (zb * .5)))
        elif k in ("c0", "c1", "c2", "c3", "c4", "c5", "h", "co", "cv", "lb"): hollin_en(o, lambda x, y, z: fuera * max(0, 1 - z / (zb * (.55 + .6 * n(an(x, y) + z)))) ** 1.3)

# ---------------------------------------------------------------- partes propias de esta familia
def caracol(p, eje, R, r0, r1, m, hacia, lado, sal=.05, vuelta=320, lados=8, n=12):
    """Voluta de eje cualquiera cuya salida apunta a 'hacia' y queda del lado 'lado' del eje."""
    hacia, lado = Vector(hacia).normalized(), Vector(lado).normalized(); mejor = None
    for z in (False, True):
        for g in range(0, 360, 5):
            s = -1 if z else 1; a = gr(vuelta) * s; B = eje_m((0, 0, 0), eje, g).to_3x3(); d = B @ Vector((-math.sin(a) * s, math.cos(a) * s, 0)); q = B @ Vector((math.cos(a), math.sin(a), 0)); c = d.dot(hacia) + .5 * q.dot(lado)
            if mejor is None or c > mejor[0] + 1e-6: mejor = (c, z, g)
    return voluta(p, eje, R, r0, r1, m, giro=mejor[2], sal=sal, vuelta=vuelta, zurda=mejor[1], lados=lados, n=n)

def aro_eje(p, eje, R, r0, r1, m, hacia=None, lados=24, sec=8):
    """Colector toroidal alrededor de un eje cualquiera; la seccion crece hacia 'hacia'."""
    M_ = eje_m(p, eje); a = 0
    if hacia is not None: q = M_.to_3x3().inverted() @ Vector(hacia); a = math.degrees(math.atan2(q.y, q.x))
    return poner(colector(R, 0, r0, r1, a, m, lados, sec), M_)

def botella(p, eje, r, h, m="inox_usado", lados=18, mf="titanio_quemado", cos=True):
    """Botella de fondos redondos con boca en cada punta y (cos) cordones de soldadura."""
    d = r * .6; k = [(r * math.sin(gr(a)), d * (1 - math.cos(gr(a)))) for a in (0, 25, 50, 90)]; perf = k + [(q, h - z) for q, z in reversed(k)]
    e = Vector(eje).normalized(); p = Vector(p); return [tp(p, e, perf, m, lados, 50)] + [tp(p + e * z, e, [(r * .99, -r * .05), (r * 1.02, 0), (r * .99, r * .05)], mf, lados, 80) for z in (d, h - d) if cos] + [tp(p - e * r * .2, e, [(0, 0), (r * .2, 0), (r * .2, r * .3)], "inox_usado", 8), tp(p + e * (h - r * .1), e, [(r * .2, 0), (r * .2, r * .3), (0, r * .3)], "inox_usado", 8)]

def marca(p, eje, r, m, w=.02, lados=12):
    """Cinta de color que identifica el propelente de un cano."""
    r = r / math.cos(math.pi / lados) + .0006; return tp(p, eje, [(r, -w / 2), (r, w / 2)], m, lados)

def zuncho(p, eje, r, w=.012, m="inox_usado", lados=18): return tp(p, eje, [(r, -w), (r * 1.03 + .002, -w), (r * 1.03 + .002, w), (r, w)], m, lados, 30)

def cinta_t(Q, t0, t1, r, m="cinta_plata", lados=10): return vendaje(Q, t0, t1, r, m, lados)

def costuras(n, z0, z1, m="titanio_quemado", fase=12, a=.0042, h=.0028, p="c1"):
    """Soldaduras verticales de la chapa: un lomo de dos caras por tramo, sobre una columna de la pared 'p' y con sus mismos puntos, para que no se hunda en ninguna parte."""
    C, lados = PARED[p]; zs, rs = [q[0] for q in C], [q[1] for q in C]; Zs = [z0] + [z for z in zs if z0 + .006 < z < z1 - .006] + [z1]; O = []
    for k in range(n):
        w = TAU * round((360 / n * k + fase) / 360 * lados) / lados; u, t = Vector((math.cos(w), math.sin(w), 0)), Vector((-math.sin(w), math.cos(w), 0)); vs = []
        for z in Zs: r = float(np.interp(z, zs, rs)); vs += [u * (r - .0006) - t * a + Z * z, u * (r + h) + Z * z, u * (r - .0006) + t * a + Z * z]
        O.append(obj("cv", vs, [f for i in range(0, 3 * len(Zs) - 3, 3) for f in ((i, i + 1, i + 4, i + 3), (i + 1, i + 2, i + 5, i + 4))], m, suave=80))
    return O

def anillo_c(T, z, e, w, h, m="titanio", lados=56, inc=0.0):
    """Aro de refuerzo de la campana, de tres caras."""
    c, s_ = math.cos(inc), math.sin(inc); r = T.r(z) + e - .001; return torno("h", [(r + x * c - y * s_, z + x * s_ + y * c) for x, y in ((0, -w / 2), (h, -w / 2), (h, w / 2), (0, w / 2))], m, lados, suave=30)

def cordones(zs, m="titanio_quemado", a=.004, p="c1"):
    """Soldaduras circulares: siguen la pendiente y llevan los mismos lados que la pared 'p'."""
    C, lados = PARED[p]; r = lambda z: float(np.interp(z, [q[0] for q in C], [q[1] for q in C])); return [torno("co", [(r(z - 2 * a) - .0008, z - 2 * a), (r(z) + a * .8, z), (r(z + 2 * a) - .0008, z + 2 * a)], m, lados, suave=80) for z in zs]

def boquilla_escape(p, d, r, R, h, m="inconel", mi="hollin", lados=16):
    """Punta abierta de un cano de escape: campanita con espesor e interior oscuro."""
    e = r * .06; return [tp(p, d, [(r, 0), (r * 1.02, h * .28), (r * 1.03, h * .42), (R, h), (R - e, h)], [m, "titanio_quemado", m, "tobera_negra"], lados, 40), tp(p, d, [(R - e, h), (r * .94, h * .3), (r * .94, -h * .4), (0, -h * .4)], mi, lados, 40)]


# ---------------------------------------------------------------- oclusion y niveles de detalle
def _meridianos(c, paso):
    """Pared de revolucion con un meridiano de cada 'paso': las bandas de color y los aros quedan enteros (decimada, quedarian en zigzag). Devuelve False si la malla no es pareja."""
    co = np.empty(len(c.data.vertices) * 3, np.float32); c.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); r = np.hypot(co[:, 0], co[:, 1]); a = np.degrees(np.arctan2(co[:, 1], co[:, 0])) % 360; v = np.sort(a[r > 1e-3])
    if len(v) < 40: return False
    n = int((np.diff(v) > 1).sum()) + (v[0] + 360 - v[-1] > 1); q = (a - v[0]) * n / 360; k = np.round(q)
    if n < 24 or n % paso or np.abs(q - k)[r > 1e-3].max() > .1: return False
    k = np.where(r > 1e-3, k.astype(int) % n, 0); bm = bmesh.new(); bm.from_mesh(c.data); bmesh.ops.dissolve_edges(bm, edges=[e for e in bm.edges if k[e.verts[0].index] == k[e.verts[1].index] and k[e.verts[0].index] % paso], use_verts=True, use_face_split=False)
    bm.to_mesh(c.data); bm.free(); c.data.update(); sombreado(c, 42); return True
def aligerar4(o, S, corte, meta, rmin, lejos=False, fino=44):
    """Como PM.aligerar, pero las paredes de revolucion pierden meridianos en vez de decimarse: de lejos todas, a media distancia solo las muy pesadas (las otras van enteras)."""
    l, d, t, h = PM._partes(o.data); viva = d >= corte; pared = viva & (d > .5 * S) & (t <= 3000); gorda = pared & (t > 1300); chapa = viva & ~pared & (h < .0035 * S) & (t <= 400) & ((d > .1 * S) | (fino > 12)); simple = viva & ~pared & ~chapa & (t <= fino); R = []; n = 0
    tri = lambda c: sum(len(f.vertices) - 2 for f in c.data.polygons)
    for k in np.flatnonzero(pared if lejos else gorda):
        c = PM._solo(o, l == k)
        if (lejos and t[k] > 300 and _meridianos(c, 4)) or _meridianos(c, 2): R.append(c); n += tri(c); pared[k] = viva[k] = False
        else:
            quitar(c)
            if not lejos: pared[k] = False   # irregular y pesada: con el resto
    resto = viva & ~(pared | chapa | simple)
    for q, r in ((pared & (t <= 300), .5 if lejos else 1), (pared & (t > 300), .3 if lejos else 1), (chapa | simple, 1)):
        if q.any(): R.append(PM._decimar(PM._solo(o, q[l]), r)); n += tri(R[-1])
    if resto.any(): R.append(PM._decimar(PM._solo(o, resto[l]), max(rmin, (meta - n) / t[resto].sum())))
    return unir(R, "lod") if R else copia(o)
def niveles4(ps, muestras, lado=.05, det=False):
    """Oclusion con las esquinas tapadas corregidas (un cano que nace y muere adentro de una brida ya no sale negro), hollin encima, y dos niveles de ~45 % y ~16 %."""
    for p in ps:
        o = p.o; me = o.data; PM._ao0(o, p.ao, muestras); ignis_bl.parejar_ao(o, p.ao, lado, chicas=.012); t = me.attributes.get("tizne"); p.ao = 0
        if t is not None:
            v = np.empty(len(me.vertices), np.float32); t.data.foreach_get("value", v); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); ca = me.color_attributes["AO"]
            a = np.empty(len(me.loops) * 4, np.float32); ca.data.foreach_get("color", a); a = a.reshape(-1, 4); a[:, :3] *= (1 - .72 * v[vi])[:, None]; ca.data.foreach_set("color", a.ravel())
        PM.promediar_ao(o); n = PM.triangulos(p); S = max(o.dimensions); L = []
        for meta, intentos in ((.45, ((.012, .30, False, 24), (.018, .26, False, 12), (.026, .22, False, 12), (.034, .20, False, 12))), (.16, ((.04, .10, True, 12), (.055, .08, True, 12), (.07, .07, True, 8)))):
            mejor = None
            for corte, rmin, lejos, fino in intentos:
                c = aligerar4(o, S, corte * S, meta * n, rmin, lejos, fino); k = sum(len(f.vertices) - 2 for f in c.data.polygons)
                if det: print(f"   {p.n:28s} meta {meta:.2f} corte {corte} -> {k / n:.3f}")
                if mejor is None or k < mejor[0]: mejor and quitar(mejor[1]); mejor = (k, c)
                else: quitar(c)
                if k <= meta * n * 1.05: break
            k, c = mejor
            L.append(c)
        if p.calcos:
            d = copia(p.calcos); q = d.data.color_attributes.get("AO") or d.data.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); q.data.foreach_set("color", [1.0] * (4 * len(d.data.loops)))
            for v in d.data.vertices: v.co += v.normal * .005   # la pared decimada sobresale unos milimetros y se comia los carteles
            L[0] = unir([L[0], d], "lod")
        for c in L:
            for k in list(c.users_collection): k.objects.unlink(c)
        p.lod_obj = L
    return ps

# ================================================================ CARANCHO: inyector radial, tobera de chapa, turbobomba horizontal
def _cabezal_carancho(id, T, dz, F, M, z_esc=None):
    """Camara ancha y corta, turbobomba acostada de un solo eje y bastidor en H. Las alturas son las del motor corto (L = 2,9) mas dz."""
    D, L = medidas(id); H = lambda z: z + dz; P = lambda x, y, z: V3(x, y, z + dz); zp = H(2.4); za = 2.0
    # ---- camisa de la garganta, cuerpo del inyector radial con sus dos colectores, tapa abombada
    M += brida_g(T.r(H(.86)) + .008, H(.86), .048, .044, 20, .0085, raros=(3, 4), lados=48)
    M += [torno("cg", [(max(r, T.r(H(z)) + .012), H(z)) for r, z in ((.300, .884), (.262, .93), (.2375, 1.065), (.236, 1.10), (.246, 1.19), (.288, 1.30), (.29, 1.365))], ["inox_usado", "inconel", "titanio_quemado", "inconel", "inox_usado", "inox_usado"], 36)]
    M += [tp((0, 0, H(z)), Z, [(r - .001, -.007), (r + .0035, 0), (r - .001, .007)], "titanio_quemado", 36, 80) for z, r in ((1.19, .246), (1.335, .29))]
    M += [torno("iy", [(.29, H(1.365)), (.318, H(1.37)), (.318, H(1.602))], "inox_usado", 44, suave=25)]
    M += [colector(.336, H(1.435), .030, .046, 90, "inox_usado", 32, 8), colector(.336, H(1.542), .026, .04, 270, "inox_pulido", 32, 8)]
    M += brida_g(.285, H(1.635), .06, .066, 20, .0105, raros=(5, 6, 14), lados=44)
    M += [torno("ta", [(.298, H(1.665)), (.288, H(1.705)), (.245, H(1.742)), (.17, H(1.770)), (.08, H(1.784)), (.08, H(1.80)), (0, H(1.80))], "inox_usado", 32), bulones((0, 0, H(1.80)), Z, .064, 6, .009)]
    # ---- turbobomba de un eje sobre X: escape, turbina, bomba de combustible, bomba de oxidante, engranajes y bombita de agua
    E = lambda q, m, n=20: tp(P(0, 0, za), X, q, m, n, 32)
    M += [E([(.09, -.418), (.15, -.412), (.166, -.398), (.166, -.325), (.15, -.305), (.08, -.285), (.08, -.235)], ["inconel"] * 5 + ["titanio_quemado", "acero_oscuro"]),
          E([(.08, -.235), (.116, -.228), (.116, -.152), (.146, -.13), (.148, -.066), (.13, -.05), (.088, -.04), (.088, -.012)], "aluminio_cepillado"),
          E([(.088, -.012), (.132, -.004), (.156, .012), (.156, .086), (.12, .112), (.12, .228), (.1, .24), (.062, .246), (.062, .264), (.09, .268), (.09, .336), (.046, .356), (.046, .4), (0, .405)], ["aluminio"] * 7 + ["acero_oscuro"] + ["inox_usado"] * 5)]
    M += [bulones(P(x, 0, za), X * s, R, n, .0066, raros=ra) for x, s, R, n, ra in ((-.412, -1, .142, 12, (2,)), (-.228, -1, .1, 10, ()), (-.008, -1, .112, 10, (7,)), (.236, 1, .088, 8, ()), (.336, 1, .076, 8, (1,)))]
    M += [aro_eje(P(-.36, 0, za), X, .15, .026, .038, "inconel", Z)]
    v1 = caracol(P(-.095, 0, za), X, .108, .02, .042, "aluminio_cepillado", (0, 0, -1), (0, -1, 0)); v2 = caracol(P(.05, 0, za), X, .112, .022, .046, "aluminio", (0, 0, -1), (0, 1, 0)); M += v1 + v2
    # ---- descargas: bomba -> valvula -> colector del inyector
    q1 = [v1.p, v1.p + v1.d * .035, P(-.075, -.43, 1.815), P(-.05, -.435, 1.565), P(.02, -.35, 1.542)]; c1 = tub(q1, .039, bri="a", n=6)
    q2 = [v2.p, v2.p + v2.d * .035, P(.045, .43, 1.815), P(.03, .435, 1.46), P(-.04, .352, 1.435)]; c2 = tub(q2, .043, bri="a", n=6)
    M += c1 + c2 + valv(P(-.062, -.433, 1.69), q1[2] - q1[3], .037, (-1, -.1, 0), "imprimacion", la=.15) + valv(P(.038, .433, 1.66), q2[2] - q2[3], .041, (1, .1, 0), "aluminio", la=.15)
    # ---- entradas desde los tanques, con fuelle a la altura del cardan
    for x, r, m in ((-.19, .066, "aluminio_cepillado"), (.17, .074, "aluminio")):
        q = entra(F, M, x, 0, zp, L, r, .15, "aluminio", baja=.17, sube=.08); M += [tp(q, -Z, [(r, 0), (r * 1.3, .09), (r * 1.3, .14)], m, 20)] + union(q, Z, r, n=8, lados=18)
    M += [marca(P(x, 0, 2.21), Z, r, c, .022, 16) for x, r, c in ((-.19, .066, "plastico_rojo"), (.17, .074, "plastico_azul"))] + [marca(en(q.Q, .42)[0], en(q.Q, .42)[1], r, c) for q, r, c in ((c1, .039, "plastico_rojo"), (c2, .043, "plastico_azul"))]
    # ---- generador de gas sobre la turbina: combustible, oxidante y agua para enfriar
    g = P(-.372, 0, 2.165); M += [tp(g, Z, [(.036, -.02), (.036, .02), (.056, .055), (.056, .152), (.074, .154), (.074, .182), (.046, .188), (.04, .212), (0, .222)], ["titanio_quemado", "titanio_quemado", "inconel"] + ["inox_usado"] * 5, 14), bulones(g + Z * .182, Z, .063, 8, .006, raros=(2,)), tp(g + Z * .1, Z, [(.055, -.006), (.06, 0), (.055, .006)], "titanio_quemado", 16, 80)]
    M += fina([P(-.078, -.3, 1.89), P(-.078, -.3, 1.95), P(-.27, -.3, 2.05), P(-.33, -.16, 2.3), P(-.36, -.05, 2.3)], .009) + fina([P(.045, .3, 1.89), P(.045, .3, 1.96), P(-.25, .3, 2.06), P(-.34, .16, 2.32), P(-.365, .045, 2.32)], .009, "cobre")
    M += valvita(P(-.17, -.3, 1.998), (-.19, 0, .1), .010, (0, -1, .2)) + valvita(P(-.1, .3, 2.01), (-.29, 0, .1), .010, (0, 1, .2))
    # ---- agua: tanquecito, bombita y regulador
    w = pol(.42, -40); w = P(w.x, w.y, 1.76); M += botella(w, Z, .098, .4, "titanio", 16, cos=False) + [zuncho(w + Z * z, Z, .098, m="acero_estructura") for z in (.1, .3)]
    M += [barra("so", w + Z * z + pol(.095, 140), pol(.3, -40 + s, H(1.7)), .009, "acero_estructura", 5) for z, s in ((.1, -16), (.1, 16), (.3, 0))]
    M += fina([w - Z * .02, w - Z * .07, P(.44, -.13, 1.69), P(.475, 0, 1.78), P(.475, 0, za), P(.4, 0, za)], .013) + fina([P(.30, .06, 2.055), P(.30, .15, 2.13), P(.1, .235, 2.2), P(-.25, .24, 2.2), P(-.36, .05, 2.26)], .008)
    M += [tp(P(.345, .2, 1.86), Z, [(0, 0), (.036, 0), (.036, .07), (.025, .08), (.025, .1), (.032, .105), (.032, .17), (0, .18)], ["aluminio_negro"] * 3 + ["laton"] * 4, 12)] + fina([P(.345, .2, 1.86), P(.345, .2, 1.80), P(.2, .4, 1.80), P(.085, .43, 1.8)], .008) + [barra("so", P(.32, .19, 1.9), P(.2, .165, 2.0), .008, "acero_estructura", 5)]
    # ---- escape de turbina: fuelle, cano gordo y boquilla
    xe = -.492; M += tub([P(-.405, 0, za), P(xe, 0, za), P(xe, 0, za - .106)], .08, "inconel", 16, 1.1, 4, sold=False) + [onda(P(xe, 0, za - .105), -Z, .081, .075, 4, "inox_usado")] + union(P(xe, 0, za - .19), Z, .08, R=.106, n=10, lados=18)
    if z_esc is None: ze = H(.72); Q = [P(xe, 0, za - .2), V3(xe, 0, ze)]; M += [tp(P(xe, 0, za - .18), -Z, [(.079, 0), (.079, .50), (.079, .52), (.079, H(za) - .18 - ze)], ["inconel", "titanio_quemado", "inconel"], 18)] + boquilla_escape(Q[1], -Z, .079, .096, .1)
    else: c = tub([P(xe, 0, za - .18), P(xe, 0, 1.12), V3(-.612, 0, H(.72)), V3(-.735, 0, z_esc)], .079, "inconel", 16, 2.2, 3); M += c + boquilla_escape(c.p, c.d, .079, .1, .12); Q = c.Q
    M += [cinta_t(Q, .1, .32, .0795, "tela_gris", 14)] + abraz(P(xe, 0, 1.31), Z, .08, "inox_usado", (0, 1, 0)) + [barra("so", P(xe + .06, s * .05, 1.31), pol(.285, 180 - s * 22, H(1.33)), .009, "inox_usado", 5) for s in (-1, 1)]
    # ---- bastidor en H sobre la camara y cardan
    M += [viga("hb", P(-.14, y, 2.262), P(.14, y, 2.262), .03, .055, "acero_estructura") for y in (-.15, .15)] + [bloque(P(0, 0, 2.274), (.15, .28, .026), "acero_estructura")]
    for sy in (-1, 1):
        for sx in (-1, 1):
            for a in (28, 58): b = pol(.322, 90 * sy + sx * sy * -a, H(1.692)); M += [barra("pa", P(sx * .122, sy * .15, 2.245), b, .0155, "acero_estructura", 7), bloque(b - Z * .012, (.05, .05, .028), "acero_estructura", b)]
    M += [barra("so", P(x, s * (.1 if x > 0 else .088), za - (.09 if x > 0 else .078)), P(x * .9, s * .13, 1.765), .013, "inox_usado", 5) for x in (-.19, .17) for s in (-1, 1)]
    cruceta(F, M, zp, .19, .11, .11); F += marco_t(zp + .125, .075, L, .42, .017, abre=14, h=.045, tr=.0088) + [cil((0, 0, zp + .11), Z, .1, .022, "acero_estructura", 20)]
    for k in (45, 135):
        a, b = pol(.445, k, L - .105), pol(.415, k, H(1.71)); t = pol(1, k + 90); c, s = piston(a, b, .038, pas=t, lado=pol(1, k)); F += c; M += s
        F += horquilla(a + Z * .06, t, -Z, .055, .06, .011, .045); M += horquilla(pol(.335, k, H(1.655)), t, pol(1, k) + Z * .7, .06, .097, .011, .045)
    # ---- equipo electrico, sensores, calcos y precintos
    e = pol(.415, 228, H(1.93)); M += caja_l(e, (.16, .2, .07), "aluminio_negro", Z, pol(1, 228)) + [barra("so", e - Z * .06 - pol(.03, 228), pol(.25, 228 + s, H(1.72)), .009, "acero_estructura", 5) for s in (-8, 8)] + [barra("so", e - pol(.03, 228) + Z * .05, P(-.17, -.156, 2.0), .009, "acero_estructura", 5)]
    M += haz([pol(.42, 226, H(1.84)), pol(.43, 220, H(1.74)), pol(.4, 205, H(1.66)), pol(.385, 160, H(1.62)), pol(.39, 120, H(1.6)), P(.02, .5, 1.7)], .0065, 2, ("plastico_negro", "pintura_gris_osc")) + haz([pol(.42, 232, H(1.84)), pol(.45, 240, H(1.75)), P(-.13, -.46, 1.7)], .006, 2) + haz([pol(.42, 230, H(2.004)), pol(.43, 226, H(2.2)), pol(.42, 222, zp), pol(.43, 222, L - .12), pol(.42, 222, L - .04)], .006, 2, atar=4)
    for k, z in ((20, 1.4), (150, 1.29), (300, 1.5)): M += sonda(pol(.287 if z < 1.36 else .316, k, H(z)), pol(1, k), .008)
    M += ronda(.345, (12, H(1.37)), (72, H(1.33)), H(1.35), .006, "cobre", .3) + ronda(lambda z: float(np.interp(z - dz, (1.11, 1.19, 1.30, 1.365), (.236, .246, .288, .29))) + .021, (205, H(1.325)), (345, H(1.32)), H(1.15), .006, "inox_pulido", .27, 34, grapas=2)
    M += [calco_cil("placa_motor", .2905, gr(248), H(1.338), .042), calco_cil("h2o", .0985, gr(0), H(1.98), .075), calco("alta_presion", P(.17, -.1205, za), (0, -1, 0), .045)]; poner(M[-2], Matrix.Translation((w.x, w.y, 0)) @ Matrix.Rotation(gr(-40), 4, "Z"))
    M += tarjeta(P(.172, .114, 1.909), .032, "plastico_rojo", (0, 1, 0)) + tarjeta(P(-.051, -.488, 1.715), .03, "plastico_rojo", (0, -1, 0)) + precinto(c2.Q, .45, .044, "plastico_rojo")
    hollin_en([o for o in M if o.name.split(".")[0] in ("p", "v", "br") and max(v.co.z for v in o.data.vertices) < H(1.9)], lambda x, y, z: .8 * max(0, min(1, (H(1.0) - z) / .35)) if x < -.38 else 0)
    return zp

def _garganta_carancho(T, M):
    """Lo que se ve por la boca: tapa y orificios radiales del inyector."""
    M += [torno("ti", [(T.rc, T.zi), (T.rc * .9, T.zi + .06), (T.rc * .5, T.zi + .11), (0, T.zi + .12)], "inconel", 28), agujeritos([(pol(T.rc - .001, 15 * k + 7.5 * (j % 2), T.zi - .035 - .04 * j), -pol(1, 15 * k + 7.5 * (j % 2))) for k in range(24) for j in range(2)], .006, lados=5)]

def motor_carancho():
    id = "motor_carancho"; T = Campana(1.05, .162, 1.12, .25, .18, .31, an=33, ae=10, n=24); F, M = Grupo(), Grupo(); e = .008
    M += T.interior([(.012, "hollin"), (.515, "inconel"), (.535, "titanio_quemado"), (.84, "inconel"), (1.3, "ablativo_quemado"), (9, "hollin")], 64); _garganta_carancho(T, M)
    M += [pared(T, 0, .842, e, .01, [(.50, "inconel"), (.524, "niobio"), (.556, "titanio_quemado"), (9, "inconel")]), torno("lb", [(T.re, 0), (T.re + e, 0)], "hollin", 64)]
    M += [anillo_c(T, .024, e, .022, .04, "inox_usado", 64)] + cordones((.27, .50)) + costuras(4, .05, .83); tiznar(M, .55)
    zp = _cabezal_carancho(id, T, 0, F, M)
    M += [calco_t(T, "hollin_1", 25, .19, .34, e), calco_t(T, "hollin_0", 205, .18, .32, e), calco_t(T, "serie_4", 285, .25, .06, e), calco_t(T, "cuidado_caliente", 70, .25, .06, e)]
    return cerrar(id, F, M, zp)

def motor_carancho_v():
    id = "motor_carancho_v"; dz = .6; T = Campana(1.8, .162, 1.12 + dz, .25, .18, .31, an=38, ae=11, n=28, tol=.0062); F, M = Grupo(), Grupo(); e = .005; zj = .86 + dz
    M += T.interior([(.012, "hollin"), (.985, "inconel"), (1.01, "titanio_quemado"), (zj, "inconel"), (1.3 + dz, "ablativo_quemado"), (9, "hollin")], 56); _garganta_carancho(T, M)
    M += [pared(T, 0, zj - .017, e, .009, [(1.1, "inconel"), (1.13, "niobio"), (1.17, "titanio_quemado"), (9, "inconel")], 56), torno("lb", [(T.re, 0), (T.re + e, 0)], "hollin", 56)]
    M += [anillo_c(T, z, e, w, h, "titanio", n, g) for z, w, h, n, g in ((.026, .026, .042, 56, 0), (.42, .016, .028, 40, .35), (.80, .016, .026, 36, .5))] + cordones((1.1,)) + costuras(3, .06, zj - .04); tiznar(M, .8)
    zp = _cabezal_carancho(id, T, dz, F, M, .98)
    M += [calco_t(T, "hollin_1", 25, .27, .46, e), calco_t(T, "hollin_0", 205, .25, .44, e), calco_t(T, "serie_4", 285, .46, .08, e), calco_t(T, "no_tocar", 70, .46, .08, e)]
    return cerrar(id, F, M, zp)

# ================================================================ CICLO CERRADO: turbobomba al costado con precamara, codo grueso de gas caliente y munones de giro
def _munones(F, M, zp, rb, yb, L, R, r, fases, ra=.028):
    """Cintura de empuje con dos munones sobre Y y sus apoyos fijos, colgados del aro de montaje con tubos. rb = radio de la camara ahi."""
    M += [torno("ce", [(rb, zp - .055), (rb + .05, zp - .055), (rb + .05, zp - .012), (rb + .036, zp - .006), (rb + .036, zp + .006), (rb + .05, zp + .012), (rb + .05, zp + .055), (rb, zp + .055)], "titanio", 36, suave=25)]
    for s in (-1, 1):
        q = V3(0, s * (rb + .03), zp); M += [tp(q, Y * s, [(ra * 2.1, 0), (ra * 2.1, .03), (ra * 1.25, .045), (ra, .05), (ra, yb - rb + .035)], "inox_pulido", 16, 30), bulones(q + Y * s * .03, Y * s, ra * 1.7, 6, .0075)]
        c = V3(0, s * yb, zp); F += [tp(c - Y * .032, Y, [(ra * 1.02, 0), (ra * 2.0, 0), (ra * 2.0, .064), (ra * 1.02, .064)], "acero_estructura", 16, 30), bloque(c + Z * ra * 2.3, (.12, .06, .05), "acero_estructura"), bulones(c + Y * s * .032, Y * s, ra * 1.55, 6, .006)]
        for k, dx in zip(fases, (.045, -.045, -.05)): F += [barra("p", c + V3(dx, 0, ra * 2.2), pol(R, 90 * s - (90 - k) * s if s > 0 else -k, L - .035), r, "acero_estructura", 8)]
    F += [torno("ba", [(R - .04, L - .045), (R + .02, L - .045), (R + .02, L - .016), (R + .036, L - .016), (R + .036, L), (R - .04, L), (R - .04, L - .045)], "acero_estructura", 40, suave=25), bulones((0, 0, L - .016), -Z, R + .028, 16, .0065, raros=(3,))]

def motor_malambo():
    id = "motor_malambo"; D, L = medidas(id); T = Campana(1.43, .140, 1.46, .215, .24, .30, an=33, ae=8, n=24, tol=.0035); F, M = Grupo(), Grupo(); zp = 1.90; e = .011; x0 = .485; P = lambda x, y, z: V3(x0 + x, y, z)
    M += T.interior([(.012, "hollin"), (.60, "inconel"), (.62, "titanio_quemado"), (9, "tobera_canales")], 60)
    M += [torno("ti", [(T.rc, T.zi), (0, T.zi)], "cobre", 24), agujeritos([(pol(T.rc * k / 5.6, 360 / (6 * k) * j + 9 * k, T.zi - .002), -Z) for k in range(1, 6) for j in range(6 * k)], .007, lados=4)]
    # ---- camisa lisa con aros de refuerzo; colector de combustible a media campana
    M += [pared(T, 0, 1.22, e, .014, [(.58, "inox_usado"), (1.10, "inconel"), (1.13, "titanio_quemado"), (9, "inconel")], 60), pared(T, 1.22, 2.0, .014, .032, [(1.39, "inconel"), (1.42, "titanio_quemado"), (1.49, "niobio"), (1.525, "titanio_quemado"), (1.62, "inconel"), (9, "inox_usado")], 40, "c2"), torno("lb", [(T.re, 0), (T.re + e, 0)], "hollin", 60)]
    M += [anillo_c(T, .02, e, .030, .044, "inox_usado", 60)] + [anillo_c(T, z, e, .018, .024, "inox_usado", 44, .3) for z in (.20, .39, .78, .96)] + [anillo_c(T, z, .014, .018, .022, "inox_usado", 36, .5 if z < 1.3 else 0) for z in (1.13, 1.27)] + [anillo_c(T, z, .026, .02, .018, "inox_usado", 36) for z in (1.70, 1.80)]
    Rc = T.r(.58) + e + .020; M += [colector(Rc, .58, .022, .038, -8, "inox_usado", 40, 8), torno("co", [(T.r(.52) + e, .52), (T.r(.545) + e + .014, .545), (T.r(.615) + e + .014, .615), (T.r(.64) + e, .64)], "inox_usado", 48, suave=30)]; tiznar(M, .6)
    # ---- cabeza: brida, cupula y codo de gas caliente que baja de la turbina
    M += brida_g(.243, 2.022, .046, .05, 20, .0095, raros=(4, 5), lados=40) + [torno("cb", [(.262, 2.045), (.262, 2.10), (.245, 2.145), (.19, 2.185), (.125, 2.205), (.125, 2.235)], ["inox_usado", "inox_usado", "inconel", "inconel", "titanio_quemado"], 36)]
    zc = 2.47; M += tub([(0, 0, 2.235), (0, 0, zc), (x0 - .11, 0, zc)], .118, "inconel", 16, 1.75, 5, bri="a", n=12) + union((x0 - .165, 0, zc), X, .118, n=12) + [tp((0, 0, 2.30), Z, [(.1185, -.02), (.1185, .02)], "titanio_quemado", 16), cinta_t([V3(.19, 0, zc), V3(.30, 0, zc)], 0, 1, .1185, "tela_gris", 16)]
    # ---- turbobomba vertical: bomba de combustible abajo, oxidante, turbina y precamara arriba
    E = lambda q, m, n=20: tp((x0, 0, 0), Z, [(r, z) for r, z in q], m, n, 32)
    M += [E([(.066, 1.44), (.115, 1.46), (.132, 1.49), (.132, 1.60), (.105, 1.635), (.085, 1.66), (.085, 1.70)], "aluminio_cepillado"),
          E([(.085, 1.70), (.128, 1.712), (.128, 1.735), (.152, 1.76), (.156, 1.80), (.156, 1.90), (.128, 1.945), (.098, 1.965), (.098, 2.05)], ["inox_usado", "inox_usado"] + ["aluminio"] * 6),
          E([(.098, 2.05), (.15, 2.06), (.15, 2.09), (.16, 2.10), (.178, 2.125), (.178, 2.20), (.155, 2.235), (.150, 2.30), (.150, 2.335), (.155, 2.35), (.155, 2.585), (.13, 2.61)], ["inox_usado"] * 3 + ["inconel"] * 4 + ["titanio_quemado", "inconel", "inconel", "inconel"]),
          E([(.13, 2.605), (.148, 2.612), (.148, 2.64), (.122, 2.648), (.122, 2.662), (.122, 2.680), (.122, 2.76), (.140, 2.765), (.140, 2.79), (.112, 2.795), (.085, 2.825), (.03, 2.838), (.03, 2.86), (0, 2.86)], ["inox_usado"] * 3 + ["inconel", "titanio_quemado", "inconel"] + ["inox_usado"] * 7)]
    M += [bulones((x0, 0, z), Z * s, R_, n, .0068, raros=ra) for z, s, R_, n, ra in ((1.7065, -1, .108, 12, (3,)), (2.055, -1, .127, 12, ()), (2.64, 1, .138, 14, (6, 7)), (2.79, 1, .128, 12, (1,)))] + [E([(.099, z), (.106, z + .008), (.099, z + .016)], "inox_usado", 16) for z in (1.985, 2.01)]
    v1 = caracol((x0, 0, 1.545), Z, .120, .018, .036, "aluminio_cepillado", (.25, -1, 0), (1, 0, 0), .03); v2 = caracol((x0, 0, 1.845), Z, .145, .022, .045, "aluminio", (.2, 1, 0), (1, 0, 0), .03); M += v1 + v2 + [aro_eje((x0, 0, 2.165), Z, .172, .018, .018, "inconel", None, 24, 6)]
    # ---- oxidante: bomba -> valvula -> precamara (pasa casi todo)
    q = [v2.p, v2.p + v2.d * .05, P(.055, .225, 1.96), P(.055, .235, 2.62), P(.015, .11, 2.715)]; c1 = tub(q, .043, bri="a", n=6); M += c1 + valv(P(.055, .232, 2.30), Z, .042, (.35, 1, 0), "aluminio", la=.14) + union(P(.055, .234, 2.5), Z, .043, n=6) + [marca(P(.055, .234, 2.12), Z, .043, "plastico_azul", .022)]
    # ---- combustible: bomba -> valvula -> colector de la campana; ramal fino a la precamara
    q = [v1.p, v1.p + v1.d * .05, P(.045, -.215, 1.40), P(.115, -.17, .95), V3(Rc + .012, -.09, .60)]; c2 = tub(q, .036, bri="a", n=6); M += c2 + valv(en(c2.Q, .52)[0], en(c2.Q, .52)[1], .036, (.62, -1, 0), "imprimacion", la=.13) + [marca(*en(c2.Q, .33), .036, "plastico_rojo", .022)]
    p, d = en(c2.Q, .2); M += fina([p, p + V3(.02, -.06, .02), P(.07, -.255, 1.62), P(.07, -.255, 2.55), P(.02, -.12, 2.70)], .013) + valvita(P(.07, -.255, 2.05), Z, .013, (.5, -1, 0)) + abraz(P(.07, -.255, 1.80), Z, .013, "inox_usado", (-1, 1, 0))
    # ---- entradas con fuelle a la altura de los munones
    a = entra(F, M, .30, .395, zp + .17, L, .072, .15, "aluminio", n=8, baja=.05, sube=.07); M += tub([a, V3(.30, .395, 1.985), V3(.34, .34, 1.93), P(-.05, .11, 1.93)], .072, "aluminio", 14, 1.0, 4) + [marca((.30, .395, 2.42), Z, .072, "plastico_azul", .024, 16)]; F.append(M.pop())
    b = entra(F, M, .30, -.395, zp + .17, L, .060, .14, "aluminio_cepillado", n=8, baja=.05, sube=.07); M += tub([b, V3(.30, -.395, 1.42), V3(.37, -.24, 1.31), P(0, 0, 1.31), P(0, 0, 1.445)], .060, "aluminio_cepillado", 14, 1.2, 4) + union(P(0, 0, 1.43), Z, .062, n=8) + union((.30, -.395, 1.78), Z, .060, n=8) + [marca((.30, -.395, 2.42), Z, .060, "plastico_rojo", .024, 16)]; F.append(M.pop())
    # ---- soportes de la turbobomba a la camara, munones y actuador (gira en un solo plano)
    for y in (-.10, .10): M += [barra("so", P(-.10, y * .9, 1.72), pol(T.r(1.62) + .025, math.degrees(math.atan2(y, .26)), 1.64), .014, "inox_usado", 6), barra("so", P(-.12, y * .9, 2.075), V3(.27, y * 1.3, 2.03), .014, "inox_usado", 6)]
    _munones(F, M, zp, .245, .405, L, .665, .021, (66, 112, 150)); a, b = V3(-.62, 0, L - .14), V3(-.40, 0, 1.27); c, s = piston(a, b, .046, pas=Y, lado=(-1, 0, .1), f=.52); F += c + horquilla(a + Z * .097, Y, -Z, .07, .097, .012, .055); M += s + horquilla(V3(-(T.r(1.27) + .03), 0, 1.27), Y, -X, .08, .40 - T.r(1.27) - .03, .013, .055)
    F += [barra("p", pol(.665, 180 + g, L - .035), V3(-.03, sg * .405, zp + .07), .017, "acero_estructura", 7) for g, sg in ((14, -1), (-14, 1))]
    # ---- generadores chicos para presurizar los tanques, lineas finas, sensores y electricidad
    for k, zz in ((222, 2.10), (262, 2.12)):
        g = pol(.335, k, zz); M += [tp(g, Z, [(0, 0), (.022, .004), (.034, .02), (.034, .115), (.043, .118), (.043, .138), (.02, .15), (0, .15)], ["titanio_quemado"] * 2 + ["inconel"] * 5, 12, 35), barra("so", g + Z * .05, pol(.26, k, zz - .03), .010, "inox_usado", 5)] + fina([g + Z * .02, g + pol(.05, k + 40) + Z * -.02, pol(.42, k + 14, zz + .2), pol(.44, k + 14, L - .22), pol(.64, k + 10, L - .042)], .009, "cobre" if k < 240 else "inox_pulido")
    M += ronda(.315, (330, 2.09), (205, 2.10), 2.125, .0065, "inox_pulido", .26, 30, grapas=2) + ronda(lambda z: T.r(z) + .055, (20, 1.45), (150, 1.42), 1.50, .006, "cobre", lambda z: T.r(z) + .02, 34)
    for k, z in ((120, 1.78), (200, 1.66), (300, 1.76)): M += sonda(pol(T.r(z) + .02, k, z), pol(1, k), .009)
    g = pol(.36, 158, 2.12); M += caja_l(g, (.17, .19, .075), "aluminio_negro", Z, pol(1, 158)) + [barra("so", g + Z * z - pol(.03, 158), pol(.27, 158, z * .6 + 2.05), .010, "acero_estructura", 5) for z in (-.05, .05)]
    n_ = V3(-.585, -.686, -.44); w_ = V3(-.113, -.136, 1.531); M += sonda(w_, n_, .010) + haz([g - Z * .09, pol(.37, 162, 1.97), pol(.35, 190, 1.74), pol(.28, 212, 1.57), w_ + n_ * .085, w_ + n_ * .05], .0065) + haz([g - Z * .085 + pol(.03, 70), pol(.36, 130, 1.99), pol(.36, 80, 2.09), P(-.05, .19, 2.10), P(.03, .19, 2.24)], .006) + haz([g + Z * .08, pol(.42, 160, 2.3), pol(.5, 158, 2.55), pol(.60, 158, L - .16), pol(.655, 158, L - .04)], .006, 2, atar=4)
    M += [calco_cil("placa_motor", .158, 0, 2.47, .05), calco_t(T, "serie_7", 200, .30, .07, e), calco_t(T, "cuidado_caliente", 100, .29, .07, e), calco_t(T, "hollin_1", 30, .24, .42, e), calco_t(T, "hollin_0", 235, .22, .40, e), calco("alta_presion", P(.1235, 0, 2.70), (1, 0, 0), .05)]; poner(M[-6], Matrix.Translation((x0, 0, 0)) @ Matrix.Rotation(gr(20), 4, "Z"))
    M += tarjeta(V3(.582, .284, 2.217), .034, "plastico_rojo", (1, .4, 0)) + tarjeta(V3(.645, -.280, 1.081), .032, "plastico_rojo", (1, -.3, 0)) + precinto(c1.Q, .30, .044, "plastico_rojo")
    return cerrar(id, F, M, zp)

def motor_chacarera():
    id = "motor_chacarera"; D, L = medidas(id); T = Campana(1.48, .082, 1.28, .135, .14, .13, an=40, ae=12, n=26, tol=.0045); F, M = Grupo(), Grupo(); zp = 2.10; e = .007
    # la turbobomba va recostada siguiendo la campana: P(x, y, s) = punto en su marco (s a lo largo del eje, x hacia afuera)
    ct = V3(.36, 0, 1.996); W = Matrix.Translation(ct) @ Matrix.Rotation(-gr(20), 4, "Y"); B = W.to_3x3(); u, w = B @ Z, B @ X; P = lambda x, y, s: W @ V3(x, y, s)
    M += T.interior([(.012, "hollin"), (.62, "titanio"), (.64, "titanio_quemado"), (.8, "inconel"), (9, "tobera_canales")], 60)
    M += [torno("ti", [(T.rc, T.zi), (0, T.zi)], "cobre", 24), agujeritos([(pol(T.rc * k / 4.6, 360 / (6 * k) * j + 9 * k, T.zi - .002), -Z) for k in range(1, 5) for j in range(6 * k)], .006, lados=4)]
    # ---- faldon de chapa sin camisa abajo, colector, camisa doble con aros arriba
    M += [pared(T, 0, .66, e, e, [(.52, "titanio"), (.545, "niobio"), (.575, "titanio_quemado"), (9, "inconel")], 60), pared(T, .66, 1.54, .015, .02, [(.83, "inconel"), (9, "inox_usado")], 40, "c2"), torno("lb", [(T.re, 0), (T.re + e, 0)], "hollin", 60)]
    M += [anillo_c(T, .02, e, .026, .042, "titanio", 60)] + [anillo_c(T, z, e, .014, .024, "titanio", 48, .45) for z in (.19, .35, .50)] + [anillo_c(T, z, .015, .016, .02, "inox_usado", 36, .7) for z in (.90, 1.03, 1.15)]
    Rc = T.r(.70) + .036; M += [colector(Rc, .70, .020, .034, -22, "inox_usado", 40, 8), torno("co", [(T.r(.625) + e, .625), (T.r(.66) + .022, .655), (T.r(.76) + .026, .765), (T.r(.785) + .014, .785)], "inox_usado", 48, suave=30)] + costuras(3, .05, .61, fase=40); tiznar(M, .5)
    # ---- cabeza, cupula y codo de gas caliente
    M += [torno("cg", [(.105, 1.31), (.13, 1.36), (.158, 1.43), (.160, 1.55)], ["titanio_quemado", "inconel", "inox_usado"], 32)] + brida_g(.150, 1.572, .046, .046, 16, .0088, raros=(4,), lados=36) + [torno("cb", [(.172, 1.595), (.172, 1.625), (.155, 1.665), (.11, 1.695), (.079, 1.705), (.079, 1.725)], ["inox_usado", "inconel", "inconel", "inconel", "titanio_quemado"], 32)]
    zx = ct.z - math.tan(gr(20)) * ct.x; c = tub([(0, 0, 1.72), (0, 0, zx), P(-.11, 0, 0)], .075, "inconel", 16, 1.32, 6, bri="a", n=10); M += c + union(P(-.145, 0, 0), w, .075, n=10) + [cinta_t(c.Q, .74, .93, .0755, "tela_gris", 14)]
    # ---- turbobomba: combustible abajo, oxidante, turbina con la salida de gas y precamara
    E = lambda q, m, n=20: poner(tp((0, 0, 0), Z, q, m, n, 32), W)
    M += [E([(.045, -.638), (.058, -.632), (.10, -.618), (.118, -.592), (.118, -.475), (.095, -.448), (.075, -.435), (.075, -.415)], "aluminio_cepillado"),
          E([(.075, -.415), (.112, -.408), (.112, -.383), (.134, -.355), (.140, -.32), (.140, -.23), (.112, -.19), (.085, -.17), (.085, -.128)], ["inox_usado", "inox_usado"] + ["aluminio"] * 6),
          E([(.085, -.128), (.132, -.122), (.132, -.098), (.120, -.092), (.120, .090), (.136, .096), (.136, .118), (.098, .124), (.084, .134), (.084, .198), (.106, .202), (.106, .224), (.08, .229), (.056, .250), (.02, .258), (.02, .274), (0, .274)], ["inox_usado"] * 3 + ["inconel", "inox_usado", "inox_usado", "inox_usado", "titanio_quemado", "inconel"] + ["inox_usado"] * 7)]
    M += [bulones(P(0, 0, z), u * s, R_, n, .0062, raros=ra) for z, s, R_, n, ra in ((-.4115, -1, .095, 10, (3,)), (-.098, 1, .127, 12, ()), (.118, 1, .121, 12, (6,)), (.224, 1, .096, 10, (1,)))] + [E([(.086, z), (.092, z + .007), (.086, z + .014)], "inox_usado", 16) for z in (-.16, -.144)]
    v1 = caracol(P(0, 0, -.535), u, .106, .015, .030, "aluminio_cepillado", (0, -1, 0), w, .03); v2 = caracol(P(0, 0, -.275), u, .127, .019, .037, "aluminio", (0, 1, 0), w, .03); M += v1 + v2
    # ---- oxidante: bomba -> valvula -> precamara
    q = [v2.p, v2.p + v2.d * .045, P(.13, .20, -.27), P(.06, .205, .162), P(.02, .075, .162)]; c = tub(q, .035, bri="a", n=6); M += c + valv(P(.095, .2025, -.055), P(.06, .205, .162) - P(.13, .20, -.27), .034, B @ V3(.5, 1, 0), "aluminio", la=.115) + [marca(P(.074, .204, .08), u, .035, "plastico_azul", .018)]
    # ---- combustible: bomba -> valvula -> colector; ramal fino a la precamara
    q = [v1.p, v1.p + v1.d * .045, P(.125, -.17, -.545), V3(.615, -.215, 1.12), pol(Rc + .006, -22, .735)]; c2 = tub(q, .030, bri="a", n=6); M += c2 + valv(*en(c2.Q, .50), .030, (.4, -1, 0), "imprimacion", la=.115) + [marca(*en(c2.Q, .74), .030, "plastico_rojo", .02)]
    p, d = en(c2.Q, .2); M += fina([p, p + V3(.0, -.045, .03), P(.09, -.215, -.40), P(.07, -.175, .165), P(.02, -.075, .165)], .010) + valvita(P(.08, -.195, -.12), P(.07, -.175, .165) - P(.09, -.215, -.40), .011, B @ V3(.6, -1, 0))
    # ---- entradas desde los tanques: el oxidante entra al costado entre las dos bombas, el combustible por la punta de abajo
    cruza = lambda Q, z: next((p.lerp(q, (p.z - z) / (p.z - q.z)), (q - p).normalized()) for p, q in zip(Q, Q[1:]) if p.z >= z > q.z)   # punto y direccion del cano a la altura z
    a = entra(F, M, .10, .44, zp, L, .055, .13, "aluminio", n=8, baja=.05, sube=.07, lados=14); c = tub([a, V3(.12, .43, 1.635), P(.005, .06, -.392)], .055, "aluminio", 14, 1.7, 4); M += c + union(*cruza(c.Q, 1.90), .055, n=8) + [marca(*cruza(c.Q, 1.80), .055, "plastico_azul", .022, 14), cinta_t(c.Q, .62, .80, .0555, "cinta_plata", 12)]
    b = entra(F, M, .10, -.44, zp, L, .046, .12, "aluminio_cepillado", n=8, baja=.05, sube=.07, lados=14); c = tub([b, V3(.13, -.42, 1.40), V3(.42, -.24, 1.27), P(0, 0, -.80), P(0, 0, -.63)], .046, "aluminio_cepillado", 12, 1.5, 4); M += c + union(*cruza(c.Q, 1.92), .046, n=8) + union(P(0, 0, -.665), u, .047, n=8) + [marca(*cruza(c.Q, 1.80), .046, "plastico_rojo", .022, 12)]
    # ---- empuje: castillete alrededor del codo, cardan en cruz, marco fijo y dos actuadores
    cruceta(F, M, zp, .15, .09, .09); M += [bloque((0, 0, zp - .101), (.13, .27, .022), "acero_estructura")]; F += marco_t(zp + .10, .065, L, .50, .016, abre=14, h=.042, tr=.0085) + [cil((0, 0, zp + .088), Z, .085, .022, "acero_estructura", 18)]
    for sx in (-1, 1):
        for sy in (-1, 1): M += [barra("pa", (sx * .048, sy * .118, zp - .105), (sx * .10, sy * .165, 1.60), .0135, "acero_estructura", 7), bloque((sx * .10, sy * .166, 1.604), (.045, .045, .022), "acero_estructura", (sx * .10, sy * .165, 0))]
    M += [barra("so", P(-.10, s * .06, -.21), V3(.165, s * .085, 1.60), .012, "inox_usado", 5) for s in (-1, 1)] + [barra("so", P(-.09, s * .06, -.50), V3(T.r(1.20) + .02, s * .07, 1.20), .011, "inox_usado", 5) for s in (-1, 1)]
    for k in (135, 225):
        a, b = pol(.47, k, L - .095), pol(.335, k, 1.655); tt = pol(1, k + 90); cu, va = piston(a, b, .034, pas=tt, lado=pol(1, k)); F += cu + horquilla(a + Z * .055, tt, -Z, .05, .055, .010, .040); M += va + horquilla(pol(.19, k, 1.585), tt, pol(.145, k) + Z * .07, .055, .161, .010, .040)
    # ---- generador chico de presurizacion, lineas finas, sensores y electricidad
    g = pol(.27, 292, 1.66); M += [tp(g, Z, [(0, 0), (.018, .003), (.028, .016), (.028, .095), (.037, .098), (.037, .114), (.016, .124), (0, .124)], ["titanio_quemado"] * 2 + ["inconel"] * 5, 12, 35), barra("so", g + Z * .03, pol(.19, 292, 1.595), .009, "inox_usado", 5)] + fina([g + Z * .01, g + pol(.045, 330) - Z * .02, pol(.34, 300, 1.75), pol(.37, 296, 2.10), pol(.45, 292, L - .05)], .008, "cobre")
    M += ronda(.205, (318, 1.615), (205, 1.62), 1.65, .006, "inox_pulido", .165, 30, grapas=2) + ronda(lambda z: T.r(z) + .046, (30, .97), (170, .95), 1.0, .0055, "cobre", lambda z: T.r(z) + .012, 34, grapas=2)
    for k, z in ((95, 1.47), (200, 1.44), (250, 1.50)): M += sonda(pol(.158, k, z), pol(1, k), .008)
    g = pol(.315, 180, 1.86); M += caja_l(g, (.15, .17, .065), "aluminio_negro", Z, -X) + [barra("so", g + V3(.02, s * .05, -.06), pol(.185, 180 - s * 16, 1.60), .009, "acero_estructura", 5) for s in (-1, 1)] + [barra("so", g + V3(.03, s * .05, .05), V3(-.05, s * .11, zp - .10), .009, "acero_estructura", 5) for s in (-1, 1)]
    M += haz([g - Z * .08, V3(-.32, .02, 1.70), pol(.245, 150, 1.62), pol(.235, 100, 1.635), V3(.12, .26, 1.70), P(.09, .24, -.12)], .006) + haz([g - Z * .078 - Y * .03, V3(-.33, -.05, 1.68), pol(.25, 215, 1.56), pol(.207, 250, 1.507)], .0055) + haz([g + Z * .07, V3(-.36, .0, 2.02), V3(-.42, .02, 2.18), V3(-.46, .02, L - .05)], .006, atar=3)
    M += [calco_t(T, "serie_2", 130, .33, .07, e), calco_t(T, "no_tocar", 250, .33, .07, e), calco_t(T, "hollin_1", 340, .24, .40, e), calco_t(T, "hollin_0", 190, .22, .36, e)] + poner([calco_cil("placa_motor", .1405, gr(-62), -.275, .045)], W)
    M += tarjeta(P(.13, .225, -.16), .030, "plastico_rojo", (.3, 1, 0)) + tarjeta(en(c2.Q, .62)[0] + V3(.0168, -.0252, 0), .028, "plastico_rojo", (.4, -1, 0)) + precinto(c2.Q, .33, .031, "plastico_rojo")
    return cerrar(id, F, M, zp)

# ================================================================ A PRESION: camara ablativa chica, valvulas dobles, aro de cardan y campana enorme de chapa fina
def motor_vidala():
    id = "motor_vidala"; D, L = medidas(id); T = Campana(2.47, .156, 2.42, .235, .20, .22, an=37, ae=9, n=30, tol=.007); F, M = Grupo(), Grupo(); zp = 3.27; e = .006; zj = 2.06; zi = T.zi; Ra = .47
    M += T.interior([(.014, "hollin"), (1.09, "titanio"), (1.12, "titanio_quemado"), (1.95, "pintura_gris_osc"), (2.0, "niobio"), (zj, "titanio_quemado"), (9, "ablativo_quemado")], 72)
    M += [torno("ti", [(T.rc, zi), (0, zi)], "inconel", 24), agujeritos([(pol(T.rc * k / 5.6, 360 / (6 * k) * j + 9 * k, zi - .002), -Z) for k in range(1, 6) for j in range(6 * k)], .007, lados=4), torno("dv", [(.079, zi), (.079, zi - .06), (.085, zi - .06), (.085, zi)], "inox_usado", 16)] + [bloque(pol(.155, 72 * k + 9, zi - .03), (.15, .008, .06), "inox_usado", pol(1, 72 * k + 9)) for k in range(5)]
    # ---- campana: titanio abajo, niobio arriba, juntas soldadas y tres aros finos
    M += [pared(T, 0, zj - .02, e, e + .001, [(1.02, "titanio"), (1.05, "titanio_quemado"), (1.09, "niobio"), (1.86, "pintura_gris_osc"), (1.89, "niobio"), (1.925, "titanio_quemado"), (9, "inconel")], 72), torno("lb", [(T.re, 0), (T.re + e, 0)], "hollin", 72)]
    M += [anillo_c(T, z, e, w, h, m, n, g) for z, w, h, m, n, g in ((.022, .034, .034, "titanio", 72, 0), (.52, .020, .020, "titanio", 60, .25), (1.09, .040, .016, "titanio", 56, .4), (1.56, .018, .018, "titanio", 48, .5))] + cordones((.28, .80, 1.33), a=.005) + costuras(4, .05, 1.06, fase=20) + costuras(3, 1.12, zj - .03, fase=50); tiznar(M, .75, .7)
    # ---- camara forrada en fibra con zunchos; brida de la campana con escuadras; brida y cupula del inyector
    r = T.r(zj) + e; M += brida_g(r, zj, .045, .042, 28, .0095, raros=(5, 6, 17), lados=48) + [nervios(14, [(r + .025, zj + .02), (r + .040, zj + .02), (.350, 2.20), (.335, 2.20)], .006, "titanio", 7)]
    M += [torno("cg", [(r + .022, zj + .02), (.352, 2.16), (.326, 2.29), (.314, 2.42), (.314, 2.62), (.322, 2.78), (.322, zi - .012)], ["titanio", "fibra_vidrio", "fibra_vidrio", "fibra_vidrio", "fibra_vidrio", "inox_usado"], 44)] + [tp((0, 0, z), Z, [(q - .001, -.014), (q + .006, -.014), (q + .006, .014), (q - .001, .014)], "titanio", 40, 30) for z, q in ((2.27, .330), (2.44, .314), (2.70, .318))]
    M += brida_g(.300, zi + .012, .056, .050, 24, .0100, raros=(3,), lados=44) + [torno("cb", [(.322, zi + .037), (.318, zi + .075), (.262, zi + .110), (.17, zi + .126), (.09, zi + .130), (.09, zi + .150)], "aluminio", 32)] + [nervios(8, [(.10, zi + .135), (.17, zi + .122), (.312, zi + .072), (.312, zi + .040), (.10, zi + .09)], .010, "aluminio", 11)]
    # ---- bloque de valvulas dobles: ocho esferas, cuatro cilindros de nitrogeno
    zb = zi + .225; M += [bloque((0, 0, zb), (.48, .20, .13), "aluminio", b=.010), bloque((0, 0, zb + .075), (.40, .15, .024), "aluminio_cepillado"), fila_tornillos([(x, y, zb + .087) for x in (-.18, 0, .18) for y in (-.062, .062)], Z, .007, "titanio")]
    for i, x in enumerate((-.175, -.075, .075, .175)):
        for s in (-1, 1): M += [tp((x, s * .10, zb), Y * s, [(.043, 0), (.043, .030), (.034, .037), (.013, .037), (.013, .052), (0, .052)], ["inox_usado"] * 3 + ["laton"] * 2, 12, 30), bulones((x, s * .1305, zb), Y * s, .0385, 5, .0045, lados=4)]
    for sx in (-1, 1):
        for sy in (-1, 1): M += [tp((sx * .24, sy * .054, zb + .005), X * sx, [(.028, 0), (.028, .018), (.041, .022), (.041, .135), (.030, .147), (0, .147)], ["inox_usado", "inox_usado"] + ["aluminio_negro"] * 3, 14, 30)] + enchufe((sx * .387, sy * .054, zb + .005), X * sx, .010)
    M += tub([(.115, 0, zb - .06), (.115, 0, zi + .06)], .040, "inox_usado", 12, sold=False) + [cil((0, 0, zi + .14), Z, .055, .06, "inox_usado", 14)]
    # ---- entradas a la altura del cardan; arriba filtros y valvula de mezcla
    for x, r, m, c in ((.115, .054, "aluminio", "plastico_azul"), (-.115, .046, "aluminio_cepillado", "plastico_rojo")):
        q = entra(F, M, x, 0, zp, L, r, .13, m, n=8, baja=.07, sube=.07, lados=14); M += union((x, 0, zb + .095), Z, r, n=8); F += [tp((x, 0, 3.60), Z, [(r, -.02), (r * 1.42, .01), (r * 1.42, .12), (r, .15)], "inox_usado", 14, 40), marca((x, 0, 3.51), Z, r, c, .022, 14)]
    F += [bloque((.205, 0, 3.665), (.07, .12, .10), "aluminio_negro")] + enchufe((.24, .03, 3.665), X, .012) + enchufe((.24, -.03, 3.665), X, .012)
    # ---- cardan: aro alrededor de las valvulas; munones en Y sobre la camara y en X hacia el marco
    F += [torno("an", [(Ra - .028, zp - .048), (Ra + .028, zp - .048), (Ra + .028, zp + .048), (Ra - .028, zp + .048), (Ra - .028, zp - .048)], "imprimacion", 40, suave=25)] + [bloque((s * Ra, 0, zp), (.075, .13, .112), "imprimacion", b=.006) for s in (-1, 1)] + [bloque((0, s * Ra, zp), (.13, .075, .112), "imprimacion", b=.006) for s in (-1, 1)]
    for s in (-1, 1):
        c = V3(s * (Ra + .105), 0, zp); F += [tp((s * (Ra - .05), 0, zp), X * s, [(0, 0), (.030, 0), (.030, .17), (.022, .18), (0, .18)], "inox_pulido", 14, 30), bloque(c - X * s * .02, (.045, .13, .15), "acero_estructura", b=.005), bulones(c + X * s * .0025, X * s, .046, 6, .007)]
        F += [barra("p", c + V3(-s * .02, sy * .045, .06), pol(.84, (0 if s > 0 else 180) + sy * g * s, L - .035), .020, "acero_estructura", 8) for g in (14, 44) for sy in (-1, 1)]
        c = V3(0, s * (Ra - .085), zp); M += [tp((0, s * (Ra - .11), zp), Y * s, [(0, 0), (.030, 0), (.030, .155), (.022, .165), (0, .165)], "inox_pulido", 14, 30), bloque(c, (.12, .05, .13), "titanio", b=.005)] + [barra("so", c + V3(k * .04, 0, -.05), pol(.335, 90 * s + k * s * -34, zi + .04), .016, "titanio", 7) for k in (-1, 1)] + [bloque(pol(.335, 90 * s + k * 34, zi + .045), (.05, .06, .026), "titanio", pol(1, 90 * s + k * 34)) for k in (-1, 1)]
    F += [torno("ba", [(.80, L - .048), (.86, L - .048), (.86, L - .018), (.90, L - .018), (.90, L), (.80, L), (.80, L - .048)], "acero_estructura", 48, suave=25), bulones((0, 0, L - .018), -Z, .88, 20, .0095, raros=(5, 6))]
    # ---- dos actuadores electricos de tornillo
    for k in (117, 207):
        a, b = pol(.80, k, L - .15), pol(.53, k, 2.44); t = pol(1, k + 90); c, s = piston(a, b, .056, f=.50, pas=t, lado=pol(1, k), electrico=True); F += c + horquilla(a + Z * .104, t, -Z, .08, .104, .014, .065); M += s + horquilla(pol(.318, k, 2.44), t, pol(1, k), .10, .212, .014, .065, "titanio")
    # ---- dos botellas de nitrogeno con su regulador
    for k, s in ((28, 1), (332, -1)):
        g = pol(.50, k, 2.62); M += [bola(g, .125, "titanio", 20), poner(torno("eq", [(.1245, -.010), (.1295, -.004), (.1295, .004), (.1245, .010)], "titanio_quemado", 24), Matrix.Translation(g)), tp(g + Z * .118, Z, [(.022, 0), (.022, .03), (.012, .034), (.012, .05), (0, .05)], "inox_usado", 8), tp(g - Z * .118, -Z, [(.020, 0), (.020, .02), (0, .02)], "inox_usado", 8)]
        M += [barra("so", g + pol(.118, k + 180 + v) + Z * z, pol(.318, k + v * .5, 2.62 + z * 2.2), .010, "titanio", 5) for v, z in ((-42, .035), (42, .035), (0, -.06))]
        q = pol(.44, k + s * 22, zi + .06); M += fina([g + Z * .16, g + Z * .20, q, V3(.30, s * .16, zb - .02), V3(.285, s * .085, zb + .005)], .008) + valvita(mezcla(g + Z * .20, q, .55), q - g - Z * .2, .010, Z) + ronda(.375, (k + s * 40, 2.80), (180 - s * 40, zi - .02), 2.80, .006, "inox_pulido", .32, 30)
    # ---- electronica, mazos, sensores, lineas de purga
    g = pol(.415, 162, 2.60); M += caja_l(g, (.24, .24, .08), "aluminio_negro", Z, pol(1, 162), con=4) + [barra("so", g + Z * z - pol(.03, 162), pol(.318, 162 + v, 2.60 + z * .8), .010, "titanio", 5) for z in (-.08, .08) for v in (-9, 9)] + [calco("alto_voltaje", g + pol(.0415, 162), pol(1, 162), .07)]
    M += haz([g - Z * .13, pol(.42, 165, 2.40), pol(.44, 185, 2.30), pol(.46, 204, 2.38), pol(.50, 206, 2.50)], .007) + haz([g - Z * .13 + pol(.04, 72), pol(.42, 150, 2.36), pol(.44, 128, 2.30), pol(.50, 119, 2.40)], .007) + haz([g + Z * .116, pol(.42, 160, 2.82), pol(.40, 158, 2.96), V3(-.41, .10, zb + .02), V3(-.42, .06, zb + .005)], .0065) + haz([g + Z * .116 + pol(.03, 252), pol(.44, 170, 2.85), pol(.62, 166, 3.10), pol(.74, 164, 3.45), pol(.80, 162, L - .05)], .0065, atar=4)
    M += ronda(lambda z: T.r(z) + .05, (300, 1.98), (75, 1.96), 1.93, .007, "cobre", lambda z: T.r(z) + .012, 26, grapas=3)
    for k, z in ((60, 2.36), (250, 2.56), (345, 2.34)): M += sonda(pol(.3135, k, z), pol(1, k), .009)
    M += [calco_t(T, "hollin_1", 40, .36, .62, e), calco_t(T, "hollin_0", 200, .34, .58, e), calco_t(T, "serie_4", 130, .72, .11, e), calco_t(T, "no_tocar", 318, .72, .12, e), calco_t(T, "fragil", 228, .74, .14, e), calco_t(T, "rasponazo_2", 85, .80, .26, e)]
    M += [calco_cil("hipergolico", .3145, gr(295), 2.55, .10), calco_cil("placa_motor", .3145, gr(262), 2.53, .065), calco_cil("n2", .1252, 0, 0, .07)]; poner(M[-1], Matrix.Translation(pol(.50, 28, 2.655)) @ Matrix.Rotation(gr(20), 4, "Z"))
    M += tarjeta(V3(.19, .155, zb - .01), .040, "plastico_rojo", Y) + tarjeta(V3(-.19, -.155, zb - .01), .040, "plastico_rojo", -Y) + tarjeta(pol(.63, 332, 2.60) + V3(-.007, .004, 0), .034, "plastico_rojo", pol(1, 332))
    return cerrar(id, F, M, zp)

# ================================================================ GENERADOR DE GAS Y CAJA DE ENGRANAJES: una turbina, dos bombas en ejes separados
def _turbobomba_caja(M, W, k=1.0):
    """Turbobomba con caja de engranajes. Marco propio: x hacia afuera (turbina), +y bomba de oxidante, -y bomba de combustible. Devuelve los puntos de union."""
    B = W.to_3x3(); P = lambda x, y, z: W @ (V3(x, y, z) * k); A, Y_ = B @ X, B @ Y; E = lambda p, d, q, m, n=16: tp(P(*p), B @ Vector(d), [(r * k, h * k) for r, h in q], m, n, 32); q_ = lambda *v: tuple(c * k for c in v)
    # caja fundida con tapas atornilladas, carter de aceite y bombita de lubricacion
    M += [bloque(P(0, 0, 0), q_(.155, .23, .26), "aluminio", A, Z, b=.014 * k), bloque(P(0, 0, -.150), q_(.11, .17, .05), "aluminio_cepillado", A, Z), bloque(P(0, 0, .142), q_(.09, .15, .03), "aluminio_cepillado", A, Z), E((-.01, .06, -.17), (0, 0, -1), [(.03, 0), (.03, .05), (.018, .056), (0, .056)], "aluminio_negro", 10)]
    M += [E((.076, y, z), (1, 0, 0), [(r, 0), (r, .012), (0, .012)], "aluminio_cepillado", 14) for y, z, r in ((.062, -.075, .042), (-.062, -.075, .036))] + [bulones(P(.088, y, z), A, r * k * .8, 5, .0055 * k) for y, z, r in ((.062, -.075, .042), (-.062, -.075, .036))]
    # bomba de oxidante (+y) y bomba de combustible (-y)
    M += [E((0, .112, 0), (0, 1, 0), [(.075, 0), (.121, .004), (.121, .021), (.107, .022), (.128, .038), (.133, .056), (.133, .116), (.108, .146), (.074, .162), (.074, .185)], ["inox_usado"] * 3 + ["aluminio"] * 6), E((0, -.112, 0), (0, -1, 0), [(.066, 0), (.105, .004), (.105, .019), (.092, .020), (.110, .034), (.115, .050), (.115, .100), (.094, .128), (.062, .142), (.062, .165)], ["inox_usado"] * 3 + ["aluminio_cepillado"] * 6)]
    M += [bulones(P(0, .1332, 0), Y_, .1145 * k, 8, .0062 * k, raros=(2,)), bulones(P(0, -.1312, 0), -Y_, .0988 * k, 7, .0058 * k)]
    v2 = caracol(P(0, .198, 0), Y_, .122 * k, .020 * k, .040 * k, "aluminio", Z, -A, .035); v1 = caracol(P(0, -.186, 0), -Y_, .105 * k, .017 * k, .033 * k, "aluminio_cepillado", -Z, -A, .035); M += v1 + v2
    # turbina, toro de gas y brida del escape
    M += [E((.075, 0, .02), (1, 0, 0), [(.070, 0), (.121, .007), (.121, .023), (.106, .024), (.128, .039), (.140, .052), (.140, .100), (.122, .124), (.105, .130), (.094, .134), (.094, .165)], ["inox_usado"] * 3 + ["inconel"] * 5 + ["titanio_quemado", "inconel"], 18), bulones(P(.0982, 0, .02), A, .1135 * k, 9, .0062 * k, raros=(4,)), aro_eje(P(.150, 0, .02), A, .134 * k, .018 * k, .028 * k, "inconel", Z, 20, 7)]
    # generador de gas parado sobre la turbina, con sus dos valvulitas, y cartucho de arranque
    g = (.150, 0, .175); M += [E(g, (0, 0, 1), [(.030, -.02), (.030, .02), (.046, .045), (.046, .140), (.062, .142), (.062, .166), (.040, .172), (.034, .194), (0, .200)], ["titanio_quemado", "inconel", "inconel"] + ["inox_usado"] * 5, 14), bulones(P(g[0], 0, g[2] + .166), Z, .052 * k, 7, .0055 * k, raros=(2,)), E((g[0], 0, g[2] + .09), (0, 0, 1), [(.045, -.005), (.050, 0), (.045, .005)], "titanio_quemado", 14)]
    d = V3(.25, -.75, .62).normalized(); M += [tp(P(.150, -.085, .125), B @ d, [(r * k, h * k) for r, h in ((.024, 0), (.024, .035), (.042, .045), (.042, .215), (.047, .218), (.047, .236), (.028, .246), (0, .246))], ["inox_usado", "inox_usado", "pintura_negra", "inox_usado", "inox_usado", "pintura_roja", "pintura_roja"], 14, 30)] + enchufe(P(.150, -.085, .125) + (B @ d) * .246 * k, B @ d, .009)
    return dict(P=P, A=A, Y=Y_, ox=v2, co=v1, eox=P(0, .297, 0), eco=P(0, -.277, 0), esc=P(.240, 0, .02), gg=P(g[0], 0, g[2] + .12), k=k)

def _generador(M, t, c1, c2, r=.009):
    """Lineas finas de las descargas al generador de gas, con su valvulita cada una."""
    P, k, A, Y_ = t["P"], t["k"], t["A"], t["Y"]; g = t["gg"]
    for v, s, m in ((t["ox"], 1, "cobre"), (t["co"], -1, "inox_pulido")):
        q = v.p + v.d * .02; f = fina([q, q + Y_ * s * .055 * k + A * .01, P(.075, s * .27, .16), P(.110, s * .20, .33), P(.150, s * .10, .30), g + Y_ * s * .040 * k], r, m); M += f + valvita(*en(f.Q, .50), r * 1.15, A)

def motor_zorzal():
    id = "motor_zorzal"; D, L = medidas(id); T = Campana(1.64, .117, 1.50, .19, .17, .17, an=36, ae=10, n=26, tol=.004); F, M = Grupo(), Grupo(); zp = 2.12; zj = .86; zi = T.zi; e = .006; es = .022
    M += T.interior([(.02, "ablativo_quemado"), (zj, "ablativo_quemado"), (9, "tobera_canales")], 60)
    M += [torno("ti", [(T.rc, zi), (0, zi)], "aluminio_cepillado", 24), agujeritos([(pol(T.rc * k / 5.6, 360 / (6 * k) * j + 9 * k, zi - .002), -Z) for k in range(1, 6) for j in range(6 * k)], .006, lados=4)]
    # ---- faldon ablativo: liso, oscuro y grueso, con un zuncho fino a media altura y otro en la boca
    M += [pared(T, 0, zj - .024, es, es + .004, [(9, "ablativo_quemado")], 60), torno("lb", [(T.re, 0), (T.re + es, 0)], "ablativo_quemado", 60), anillo_c(T, .034, es, .050, .007, "titanio", 60), anillo_c(T, .44, es + .002, .030, .005, "titanio", 48, .3)]
    r = T.r(zj) + .012; M += brida_g(r, zj, .052, .046, 24, .0085, raros=(5, 6, 19), lados=48)
    # ---- campana de tubos con bandas, colector abajo y garganta reforzada
    M += [uvk(pared(T, zj + .020, zi - .012, .016, .012, [(9, "tobera_canales")], 52, "c2"), .5)]
    M += [anillo_c(T, z, .015 if z < 1.6 else .0118, .024, .010, "titanio", 40 if z < 1.2 else 32, g) for z, g in ((1.055, .5), (1.13, .5), (1.205, .5), (1.28, .5), (1.35, .5), (1.725, 0), (1.785, 0))] + [torno("cg", [(T.r(1.45) + .012, 1.45), (T.r(1.47) + .030, 1.47), (.150, 1.50), (T.r(1.535) + .030, 1.535), (T.r(1.56) + .012, 1.56)], "inox_usado", 28, suave=40)]
    Rc = T.r(.95) + .047; M += [colector(Rc, .95, .022, .036, -35, "inox_usado", 40, 8), torno("co", [(T.r(.90) + .012, .90), (Rc - .010, .915), (Rc - .010, .985), (T.r(1.00) + .018, 1.00)], "inox_usado", 44, suave=30)]; tiznar(M, .45, .55, .5)
    # ---- cabeza: brida, cupula del oxidante, cardan en cruz y marco
    M += brida_g(.200, zi + .012, .052, .050, 18, .0100, raros=(3, 4), lados=36) + [torno("cb", [(.226, zi + .037), (.222, zi + .075), (.190, zi + .115), (.130, zi + .140), (.092, zi + .146), (.092, zi + .166)], "aluminio", 32), nervios(8, [(.095, zi + .150), (.13, zi + .136), (.222, zi + .070), (.222, zi + .040), (.095, zi + .11)], .010, "aluminio", 11)]
    cruceta(F, M, zp, .19, .115, .115); F += marco_t(zp + .13, .085, L, .64, .020, abre=17, w=.09, h=.052, tr=.0095, lados=40) + [cil((0, 0, zp + .115), Z, .105, .022, "acero_estructura", 20)]
    # ---- turbobomba al costado
    W = Matrix.Translation((.44, 0, 1.655)); t = _turbobomba_caja(M, W); P = t["P"]
    M += [barra("so", P(-.07, s * .095, .10), pol(.244, s * 24, zi + .012), .014, "acero_estructura", 6) for s in (-1, 1)] + [barra("so", P(-.07, s * .08, -.12), V3(T.r(1.31) + .02, s * .07, 1.31), .013, "acero_estructura", 6) for s in (-1, 1)]
    # oxidante: bomba -> valvula -> cupula
    v = t["ox"]; q = [v.p, v.p + Z * .05, V3(v.p.x, v.p.y, zi + .105), pol(.16, math.degrees(math.atan2(v.p.y, v.p.x)), zi + .105)]; c1 = tub(q, .038, bri="a", n=6, cod=1.3); M += c1 + valv(V3(v.p.x, v.p.y, 1.80), Z, .034, (.1, 1, 0), "aluminio", la=.13) + [marca(*en(c1.Q, .80), .038, "plastico_azul", .02)]
    # combustible: bomba -> valvula -> colector de los tubos
    v = t["co"]; q = [v.p, v.p - Z * .05, V3(v.p.x + .01, v.p.y - .01, 1.40), pol(Rc + .06, -35, 1.13), pol(Rc + .006, -35, .985)]; c2 = tub(q, .034, bri="a", n=6); pv, dv = en(c2.Q, .43); av = V3(.2, -1, 0); av = (av - dv * av.dot(dv)).normalized(); vc = pv + av * .165; M += c2 + valv(pv, dv, .034, av, "imprimacion", la=.13) + [marca(*en(c2.Q, .72), .034, "plastico_rojo", .02)]; _generador(M, t, c1, c2)
    # ---- entradas con fuelle a la altura del cardan
    for (x, y), r_, m, c, pe, s in (((.44, .385), .055, "aluminio", "plastico_azul", t["eox"], 1), ((.44, -.360), .046, "aluminio_cepillado", "plastico_rojo", t["eco"], -1)):
        a = entra(F, M, x, y, zp, L, r_, .14, m, n=8, baja=.05, sube=.07, lados=14); M += tub([a, V3(x, y, pe.z), pe - Y * s * .01], r_, m, 14, 1.25, 4) + union(pe, Y * s, r_, n=8) + union((x, y, 1.93), Z, r_, n=8) + [marca((x, y, 1.84), Z, r_ + .0006, c, .022, 14)]
    # ---- escape de la turbina: enfriador de aceite, rotula y tobera orientable para el rolido
    xe = .765; q = [t["esc"] - X * .006, V3(xe, 0, t["esc"].z), V3(xe, 0, 1.19)]; ce = tub(q, .058, "inconel", 14, 1.2, 4, bri="a", n=8); M += ce + [tp(t["esc"] - X * .002, X, [(.0945 * t["k"], 0), (.057, .0005)], "inconel", 18), tp((xe, 0, 1.33), Z, [(.058, -.012), (.078, .004), (.078, .150), (.058, .166)], "inox_usado", 16, 40), cinta_t(ce.Q, .44, .54, .0585, "tela_gris", 12)]
    M += [tp((xe, 0, 1.135), Z, [(.0522, 0), (.072, .002), (.072, .022), (.066, .027), (.072, .032), (.072, .052), (.056, .054)], ["titanio", "titanio", "inox_pulido", "inox_pulido", "titanio", "titanio"], 18, 30), bulones((xe, 0, 1.187), Z, .065, 8, .005), bulones((xe, 0, 1.137), -Z, .065, 8, .005)]
    d = V3(-.02, .34, -1).normalized(); p0 = V3(xe, 0, 1.14); p1 = p0 - Z * .055; M += tub([p0, p1, p1 + d * .10], .052, "inconel", 14, 1.4, 3, sold=False) + boquilla_escape(p1 + d * .095, d, .052, .076, .115)
    M += [bloque((xe - .02, -.085, 1.147), (.03, .05, .016), "titanio"), bloque((xe - .055, -.085, 1.36), (.05, .035, .035), "titanio"), tp((xe - .045, -.095, 1.345), -Z, [(0, 0), (.017, 0), (.017, .105), (.008, .108)], "aluminio", 10, 30), barra("t", (xe - .045, -.095, 1.24), (xe - .030, -.095, 1.15), .006, "inox_pulido", 6)]
    M += fina([(xe - .076, -.03, 1.46), (xe - .13, -.05, 1.46), P(.02, -.05, -.24), P(.0, -.05, -.17)], .007, "cobre") + fina([(xe - .076, .03, 1.37), (xe - .15, .05, 1.37), P(.0, .10, -.26), P(-.03, .09, -.17)], .007, "cobre")
    # ---- actuadores del cardan
    for k in (135, 225):
        a, b = pol(.655, k, L - .13), pol(.46, k, 1.31); tt = pol(1, k + 90); c, s = piston(a, b, .042, pas=tt, lado=pol(1, k), f=.46); F += c + horquilla(a + Z * .082, tt, -Z, .06, .082, .012, .050); r_ = T.r(1.31) + .02; M += s + horquilla(pol(r_ - .001, k, 1.31), tt, pol(1, k), .075, .461 - r_, .012, .050)
    # ---- electronica, mazos, lineas finas y sensores
    g = pol(.325, 180, 1.70); M += caja_l(g, (.20, .20, .075), "aluminio_negro", Z, -X) + [barra("so", g + V3(.02, s * .06, z), V3(-T.r(1.70) - .01, s * .05, 1.70 + z), .010, "acero_estructura", 5) for s in (-1, 1) for z in (-.06, .06)]
    M += haz([g - Z * .11, V3(-.33, .03, 1.50), pol(.29, 140, 1.46), pol(.30, 80, 1.50), V3(.25, .20, 1.56), P(-.05, .125, -.10)], .0065) + haz([g - Z * .105 - Y * .04, V3(-.34, -.06, 1.48), pol(.30, 225, 1.42), pol(.34, 275, 1.41), vc + av * .045 - X * .06, vc + av * .03, vc], .006) + haz([g + Z * .096, V3(-.37, .0, 1.96), V3(-.47, .02, 2.25), V3(-.60, .02, 2.55), V3(-.64, .02, L - .05)], .0065, atar=4)
    M += ronda(.262, (330, zi - .02), (205, zi - .02), zi - .045, .0065, "inox_pulido", .20, 30, grapas=2) + ronda(lambda z: T.r(z) + .055, (60, 1.10), (165, 1.12), 1.165, .006, "cobre", lambda z: T.r(z) + .02, 30, grapas=2)
    for k, z in ((60, zi - .08), (150, zi - .09), (290, zi - .08)): M += sonda(pol(T.r(z) + .012, k, z), pol(1, k), .008)
    M += [calco_t(T, "hollin_1", 25, .24, .42, es), calco_t(T, "hollin_0", 200, .22, .40, es), calco_t(T, "serie_4", 285, .60, .08, es), calco_t(T, "cuidado_caliente", 110, .60, .085, es), calco_t(T, "fragil", 235, .58, .10, es), calco_t(T, "rasponazo_1", 330, .30, .14, es), calco("placa_motor", P(.0778, 0, -.02) - V3(0, 0, .0), X, .001)][:-1]
    M += [calco("placa_motor", P(0, -.0, .1575), Z, .05), calco("aceite_1", P(.0785, .0, -.10), X, .07)]
    M += tarjeta(V3(.272, .305, 1.789), .032, "plastico_rojo", Y) + tarjeta(V3(.366, -.360, 1.361), .032, "plastico_rojo", -Y) + precinto(c2.Q, .62, .035, "plastico_rojo")
    return cerrar(id, F, M, zp)

def motor_yunta():
    id = "motor_yunta"; D, L = medidas(id); T = Campana(1.1, .1945, 1.06, .285, .24, .32, an=30, ae=11, n=22, tol=.004); F, G, M = Grupo(), Grupo(), Grupo(); zi = T.zi; zp = 2.075; xc = .72; e = .006
    # ================ una camara con su turbobomba (marco propio: +X = hacia afuera del motor); la otra es la misma malla girada media vuelta
    M += T.interior([(.02, "hollin"), (9, "tobera_canales")], 50) + [torno("ti", [(T.rc, zi), (0, zi)], "aluminio_cepillado", 28), agujeritos([(pol(T.rc * k / 4.7, 360 / (6 * k) * j + 9 * k, zi - .002), -Z) for k in range(1, 5) for j in range(6 * k)], .010, lados=4)]
    M += [bloque(pol(.165, 60 * k + 7, zi - .04), (.23, .010, .08), "inox_usado", pol(1, 60 * k + 7)) for k in range(6)]
    # ---- tubos con bandas, colector de retorno en la boca, colector de entrada
    M += [uvk(pared(T, .012, zi - .012, .014, .012, [(9, "tobera_canales")], 50), .5), torno("lb", [(T.re, 0), (T.re + .02, 0)], "hollin", 50), colector(T.re - .002, .030, .028, None, 0, "inox_usado", 44, 6)]
    M += [anillo_c(T, z, .014, .030, .011, "titanio", n, g) for z, n, g in ((.13, 38, .2), (.25, 38, .25), (.37, 38, .3), (.49, 36, .35), (.61, 36, .4), (.90, 28, .5), (1.34, 28, 0), (1.47, 28, 0))]
    M += [torno("cg", [(T.r(1.0) + .012, 1.0), (T.r(1.03) + .034, 1.025), (.236, 1.06), (T.r(1.11) + .034, 1.115), (T.r(1.14) + .012, 1.14)], "inox_usado", 28, suave=40)]
    Rc = T.r(.76) + .056; M += [colector(Rc, .76, .030, .046, 101, "inox_usado", 36, 7), torno("co", [(T.r(.695) + .013, .695), (Rc - .012, .715), (Rc - .012, .805), (T.r(.825) + .014, .825)], "inox_usado", 36, suave=30)]; tiznar(M, .5, .8, .6)
    # ---- cabeza: brida, cupula y plato del cardan
    M += brida_g(.297, zi + .015, .060, .056, 20, .0110, raros=(4, 5), lados=40) + [torno("cb", [(.330, zi + .043), (.325, zi + .090), (.285, zi + .140), (.20, zi + .175), (.12, zi + .185), (.12, zi + .205)], "aluminio", 32), nervios(8, [(.125, zi + .190), (.20, zi + .172), (.326, zi + .080), (.326, zi + .046), (.125, zi + .14)], .012, "aluminio", 11)]
    cruceta(G, M, zp, .24, .135, zp - zi - .205)
    # ---- turbobomba con caja de engranajes
    k = 1.12; W = Matrix.Translation((-.30, .60, 1.56)) @ Matrix.Rotation(gr(90), 4, "Z"); t = _turbobomba_caja(M, W, k); P = t["P"]
    M += [barra("so", P(-.07, s * .095, z), pol(.345, r_, zz), .016, "acero_estructura", 6) for s, z, r_, zz in ((1, .10, 128, zi + .03), (-1, .10, 104, zi + .03))] + [barra("so", P(-.07, s * .07, -.12), pol(T.r(1.33) + .02, r_, 1.33), .015, "acero_estructura", 6) for s, r_ in ((1, 132), (-1, 108))]
    v = t["ox"]; az = math.degrees(math.atan2(v.p.y, v.p.x)); zc = zi + .110; q = [v.p, v.p + Z * .05, V3(v.p.x, v.p.y, zc), pol(.25, az, zc)]; c1 = tub(q, .052, bri="a", n=8, cod=1.35); M += c1 + valv(pol(.485, az, zc), pol(1, az), .046, (0, 0, 1), "aluminio", la=.17) + [marca(pol(.36, az, zc), pol(1, az), .052, "plastico_azul", .026, 14)]
    v = t["co"]; q = [v.p, v.p - Z * .05, V3(v.p.x, v.p.y, .90), pol(Rc, 101, .775)]; c2 = tub(q, .045, bri="a", n=8); M += c2 + valv(V3(v.p.x, v.p.y, 1.24), Z, .044, (.6, 1, 0), "imprimacion", la=.17) + [marca(V3(v.p.x, v.p.y, 1.05), Z, .045, "plastico_rojo", .026)]; _generador(M, t, c1, c2, .011)
    # ---- entradas
    for x, r_, m, c, pe, s in ((-.745, .072, "aluminio", "plastico_azul", t["eox"], -1), (.105, .060, "aluminio_cepillado", "plastico_rojo", t["eco"], 1)):
        a = entra(G, M, x, .60, zp, L, r_, .17, m, n=6, baja=.05, sube=.08, lados=12); M += tub([a, V3(x, .60, pe.z), pe - X * s * .01], r_, m, 12, 1.2, 4) + union(pe, X * s, r_, n=6, lados=14) + union((x, .60, 1.86), Z, r_, n=6, lados=14) + [marca((x, .60, 1.75), Z, r_ + .0006, c, .026, 12)]
    # ---- escape de la turbina hacia el costado: fuelle, enfriador y cano hasta casi la boca
    ye = .985; q = [t["esc"], V3(-.30, ye, t["esc"].z), V3(-.30, ye, .62), V3(-.30, ye + .035, .36)]; ce = tub(q, .072, "inconel", 13, 1.2, 4, bri="a", n=8); M += ce + [onda((-.30, ye, 1.40), -Z, .073, .085, 3, "inox_usado", .14, 13), tp((-.30, ye, 1.02), Z, [(.072, -.014), (.096, .004), (.096, .190), (.072, .208)], "inox_usado", 16, 40), cinta_t(ce.Q, .62, .74, .0725, "tela_gris", 12)] + union((-.30, ye, .80), Z, .072, n=5) + boquilla_escape(ce.p, ce.d, .072, .092, .12, lados=14)
    M += abraz((-.30, ye, .70), Z, .073, "inox_usado", (0, -1, 0)) + [barra("so", (-.30 + s * .05, ye - .07, .70), pol(T.r(.61) + .010, 108 + s * -14, .61), .013, "acero_estructura", 6) for s in (-1, 1)] + fina([(-.30 - .09, ye - .03, 1.17), (-.46, ye - .10, 1.17), P(.02, .10, -.26), P(0, .09, -.17)], .009, "cobre") + fina([(-.30 + .09, ye - .03, 1.06), (-.16, ye - .10, 1.06), P(.02, -.08, -.28), P(0, -.05, -.17)], .009, "cobre")
    # ---- actuadores: uno hacia afuera y otro hacia el costado libre
    for a, b, kk in ((V3(.385, 0, L - .15), V3(.475, 0, zi + .012), 0), (V3(.02, -.77, L - .15), V3(0, -.480, zi + .012), -90)):
        tt = pol(1, kk + 90); c, s = piston(a, b, .046, pas=tt, lado=pol(1, kk), f=.50); G += c + horquilla(a + Z * .097, tt, -Z, .07, .097, .013, .056); M += s + horquilla(pol(.345, kk, zi + .012), tt, pol(1, kk), .075, .13, .013, .056)
    # ---- equipo electrico, mazos, lineas y sensores de cada camara
    g = pol(.445, -45, 1.46); M += caja_l(g, (.20, .20, .08), "aluminio_negro", Z, pol(1, -45), con=2) + [barra("so", g + Z * z - pol(.02, -45), pol(.305, -45 + s * 12, 1.46 + z), .011, "acero_estructura", 5) for s in (-1, 1) for z in (-.06, .06)]
    M += haz([g - Z * .11, pol(.42, -50, 1.24), pol(.40, 0, 1.18), pol(.42, 50, 1.22), V3(.02, .47, 1.26), V3(-.02, .50, 1.27)], .008) + haz([g + Z * .096, pol(.46, -42, 1.70), pol(.48, 10, 1.76), pol(.50, 60, 1.74), V3(-.06, .55, 1.80), P(.02, .02, .160)], .0075) + haz([g + Z * .096 + pol(.03, 45), pol(.50, -50, 1.74), pol(.62, -62, 2.10), pol(.76, -75, 2.6), pol(.78, -80, L - .06)], .0075, atar=4)
    M += ronda(.375, (20, zi - .02), (-110, zi - .02), zi - .06, .0085, "inox_pulido", .29, 30, grapas=2) + ronda(lambda z: T.r(z) + .060, (-20, 1.00), (-150, 1.02), .96, .008, "cobre", lambda z: T.r(z) + .02, 30, grapas=2)
    for kk, z in ((-10, 1.38), (-100, 1.37), (170, 1.46)): M += sonda(pol(T.r(z) + .014, kk, z), pol(1, kk), .010)
    es = .0195; M += [calco_t(T, "serie_1", 300, .43, .07, es), calco_t(T, "cuidado_caliente", 335, .31, .075, es), calco_t(T, "rasponazo_0", 150, .31, .10, es), calco("placa_motor", P(0, 0, .1575), Z, .055), calco("aceite_1", P(.0785, 0, -.10), P(1, 0, 0) - P(0, 0, 0), .08), calco("alto_voltaje", g + pol(.0415, -45), pol(1, -45), .06)]
    M += tarjeta(V3(-.543, .704, 1.880), .038, "plastico_rojo", Y) + tarjeta(V3(.017, .634, 1.227), .036, "plastico_rojo", Y) + precinto(c2.Q, .60, .046, "plastico_rojo")
    # ================ marco de canos comun a las dos camaras
    for s in (0, 180): F += poner([copia(o) for o in G], Matrix.Rotation(gr(s), 4, "Z") @ Matrix.Translation((xc, 0, 0)))
    for o in G: quitar(o)
    zs = zp + .135; F += [torno("ba", [(1.10, L - .056), (1.17, L - .056), (1.17, L - .020), (1.22, L - .020), (1.22, L), (1.10, L), (1.10, L - .056)], "acero_estructura", 44, suave=25), bulones((0, 0, L - .020), -Z, 1.195, 9, .0105, raros=(5, 6))]
    for s in (0, 180):
        c = pol(xc, s, zs + .035); F += [bloque(c, (.30, .26, .07), "acero_estructura", b=.008)] + [barra("p", c + pol(.09, s + a, .0), pol(1.125, s + az_, L - .034), .026, "acero_estructura", 7) for a, az_ in ((12, 14), (-12, -14), (60, 58), (-60, -58), (120, 92), (-120, -92))]
    F += [barra("p", (-xc + .13, y, zs + .035), (xc - .13, y, zs + .035), .026, "acero_estructura", 8) for y in (-.085, .085)] + [barra("p", (s * .30, .085 * s, zs + .035), pol(1.125, 90 * s, L - .034), .018, "acero_estructura", 6) for s in (-1, 1)]
    g = V3(0, 0, zs + .13); F += caja_l(g, (.34, .20, .11), "pintura_gris_osc", X, Z, con=4) + enchufe(g + V3(.17, -.03, -.01), X, .014) + caja_l(g + V3(0, 0, .0985), (.22, .16, .09), "aluminio_negro", X, Z, con=2, lado=1) + [calco("placa_general", g + V3(0, -.1008, 0), -Y, .07)]
    for s in (-1, 1): F += haz([V3(-.21 * s, .03 * s, zs + .12), V3(-.32 * s, .05 * s, zs + .06), V3(-.42 * s, .14 * s, zs + .10), V3(-.44 * s, .60 * s, zs + .52), V3(-.55 * s, .995 * s, L - .054)], .009)
    poner(M, Matrix.Translation((0, 0, -zp))); a = Pieza(id, recortar(F, L), [("arriba", (0, 0, L)), ("abajo", (0, 0, 0)), ("pivote0", (xc, 0, zp)), ("pivote1", (-xc, 0, zp), Quaternion((0, 0, 1), math.pi))], ao=.45)
    return [a, Pieza(id + "__campana", M, [("fuego", (0, 0, -zp), None, 1.1)], ao=.30)]

# ================================================================ vista y exportacion
HECHOS = {k: v for k, v in list(globals().items()) if k.startswith("motor_") and callable(v) and v.__module__ == __name__}
PAQUETES = {"motores4": [i for i in ("motor_yunta", "motor_zorzal", "motor_carancho", "motor_carancho_v", "motor_malambo", "motor_chacarera", "motor_vidala") if i in HECHOS]}

def paquete(n):
    a = int(os.environ.get("AO", "22")); exportar(n, niveles4(solo_piezas([p for i in PAQUETES[n] for p in HECHOS[i]()]), a), blend=n, ao_muestras=a)

if __name__ == "__main__":
    ar = sys.argv[1:]; op = dict(a.split("=") for a in ar if "=" in a); ar = [a for a in ar if "=" not in a]; limpiar()
    if ar and ar[0] == "ver": ver(ar[1:] or PAQUETES["motores4"], op, HECHOS)
    else: paquete("motores4")

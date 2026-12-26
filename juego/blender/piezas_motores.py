#!/usr/bin/env python3
"""Motores de cohete (paquetes 'motores' y 'motores2').

Cada motor se arma en coordenadas globales (salida de la tobera en z=0, cara de montaje en z=L) en dos grupos: F = lo que queda fijo a la
estructura y M = lo que pivota con el cardan. `cerrar` los convierte en las mallas `id` e `id__campana` (esta ultima con el pivote en el origen).
Uso:  piezas_motores.py               exporta los dos paquetes
      piezas_motores.py motores2      exporta solo ese paquete
      piezas_motores.py ver id1 id2…  [az=35 el=16 cols=3 celda=420 sal=archivo.jpg]
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ignis_bl
from ignis_bl import *
from bisect import bisect_right

TMP = "/tmp/claude-0/s/832086539575/scratchpad/bl/motores/"
gr = math.radians

# ================================================================ herramientas
class Grupo(list):
    """Lista de objetos con datos de armado: Q = camino del tubo, p/d = punto y direccion de salida."""
    Q = None; p = None; d = None

def pol(r, a, z=0.0): return Vector((r * math.cos(gr(a)), r * math.sin(gr(a)), z))
def eje_m(p, eje=(0, 0, 1), giro=0): return Matrix.Translation(Vector(p)) @ Vector(eje).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(gr(giro), 4, "Z")
def marco(p, x, z):
    """Matriz con X local = x y Z local = z (se ortogonaliza)."""
    z = Vector(z).normalized(); x = Vector(x); x = (x - z * x.dot(z)).normalized(); y = z.cross(x)
    return Matrix(((x.x, y.x, z.x, p[0]), (x.y, y.y, z.y, p[1]), (x.z, y.z, z.z, p[2]), (0, 0, 0, 1)))
def poner(o, M):
    for q in (o if isinstance(o, (list, tuple)) else [o]): q.data.transform(M); q.data.update()
    return o
def girar(objs, a, c=(0, 0, 0)): return poner(objs, Matrix.Translation(Vector(c)) @ Matrix.Rotation(gr(a), 4, "Z") @ Matrix.Translation(-Vector(c)))

def tp(p, eje, perfil, m, lados=20, suave=35, giro=0, **k):
    """Pieza torneada sobre cualquier eje: perfil [(r, h)] desde p hacia 'eje'."""
    return poner(torno("p", perfil, m, lados, suave=suave, **k), eje_m(p, eje, giro))
def cil(p, eje, r, h, m, lados=20, b=0.0, **k):
    return tp(p, eje, [(0, 0), (r, 0), (r, h), (0, h)] if b <= 0 else [(0, 0), (r - b, 0), (r, b), (r, h - b), (r - b, h), (0, h)], m, lados, **k)
def bola(p, r, m, lados=20, esc=(1, 1, 1)): return esfera("e", r, m, tuple(p), lados, esc)
def hexa(p, eje, r, h, m): return cil(p, eje, r, h, m, 6, suave=20)

def bloque(p, tam, m, x=(1, 0, 0), z=(0, 0, 1), b=0.0, seg=1):
    """Caja centrada en p con ejes propios."""
    return poner(caja("c", tam, m, bisel=b, seg=seg), marco(p, x, z))

def tornillos(p, eje, R, n, r, m="acero_oscuro", h=None, fase=0.0, raros=(), otro="laton", faltan=(), arco=360):
    """Cabezas hexagonales en circulo (16 triangulos cada una). raros: indices cambiados por pernos de otro tono; faltan: ausentes."""
    h = h or r * .9; vs, fs, ms = [], [], []; pas = arco / n if arco >= 360 else arco / max(1, n - 1)
    for i in range(n):
        if i in faltan: continue
        a = gr(fase + pas * i); cx, cy = R * math.cos(a), R * math.sin(a); b = len(vs); g = (i * 37 % 60)
        for z in (0, h):
            for k in range(6): q = gr(60 * k + g); vs.append((cx + r * math.cos(q), cy + r * math.sin(q), z))
        fs += [(b + k, b + (k + 1) % 6, b + 6 + (k + 1) % 6, b + 6 + k) for k in range(6)] + [tuple(range(b + 6, b + 12))]; ms += [otro if i in raros else m] * 7
    return poner(obj("b", vs, fs, ms, suave=20), eje_m(p, eje))

def fila_tornillos(pts, eje, r, m="acero_oscuro", h=None, raros=(), otro="laton", faltan=()):
    """Cabezas hexagonales en puntos sueltos, todas hacia 'eje'."""
    h = h or r * .9; vs, fs, ms = [], [], []; R = Vector(eje).to_track_quat("Z", "Y").to_matrix()
    for i, p in enumerate(pts):
        if i in faltan: continue
        b = len(vs); g = i * 37 % 60
        for z in (0, h):
            for k in range(6): q = gr(60 * k + g); vs.append(Vector(p) + R @ Vector((r * math.cos(q), r * math.sin(q), z)))
        fs += [(b + k, b + (k + 1) % 6, b + 6 + (k + 1) % 6, b + 6 + k) for k in range(6)] + [tuple(range(b + 6, b + 12))]; ms += [otro if i in raros else m] * 7
    return obj("b", vs, fs, ms, suave=20)

# ---------------------------------------------------------------- caminos
def redondo(P, rad, seg=4):
    """Polilinea con codos de arco circular. Devuelve (puntos, [(punto, tangente)] de inicio/fin de cada codo)."""
    P = [Vector(p) for p in P]; Q = [P[0]]; marcas = []
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; u, v = a - b, c - b; lu, lv = u.length, v.length; u, v = u / lu, v / lv; fi = math.pi - u.angle(v)
        if fi < .03 or rad <= 0: Q.append(b); continue
        t = min(rad * math.tan(fi / 2), lu * (.5 if i > 1 else .96), lv * (.5 if i < len(P) - 2 else .96)); R = t / math.tan(fi / 2)
        cen = b + (u + v).normalized() * (R / math.cos(fi / 2)); A, B = b + u * t - cen, b + v * t - cen; n = max(2, round(seg * fi / (math.pi / 2)))
        for s in range(n + 1): w = s / n; Q.append(cen + A * (math.sin((1 - w) * fi) / math.sin(fi)) + B * (math.sin(w * fi) / math.sin(fi)))
        marcas += [(b + u * t, -u), (b + v * t, v)]
    Q.append(P[-1]); return Q, marcas

def suave_cr(P, n=5):
    """Curva Catmull-Rom por los puntos (mangueras y cables)."""
    P = [Vector(p) for p in P]; E = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]; Q = []
    for i in range(1, len(E) - 2):
        a, b, c, d = E[i - 1:i + 3]
        for k in range(n): t = k / n; Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return Q + [P[-1]]

def _acum(Q):
    s = [0.0]
    for i in range(1, len(Q)): s.append(s[-1] + (Q[i] - Q[i - 1]).length)
    return s
def en(Q, t):
    """Punto y tangente a la fraccion t del camino."""
    s = _acum(Q); x = max(0, min(1, t)) * s[-1]; i = min(max(bisect_right(s, x) - 1, 0), len(Q) - 2); f = (x - s[i]) / max(s[i + 1] - s[i], 1e-9)
    return Q[i].lerp(Q[i + 1], f), (Q[i + 1] - Q[i]).normalized()
def tramo(Q, t0, t1):
    s = _acum(Q); a, b = t0 * s[-1], t1 * s[-1]; return [en(Q, t0)[0]] + [q for q, x in zip(Q, s) if a + 1e-4 < x < b - 1e-4] + [en(Q, t1)[0]]

# ---------------------------------------------------------------- tuberia
def cordon(p, d, r, m="acero_oscuro", lados=12, e=.1):
    """Cordon de soldadura alrededor de un tubo de radio r."""
    w = r * e * 1.5; return tp(p, d, [(r * .99, -w), (r * (1 + e), 0), (r * .99, w)], m, lados, 80)

def tornillos_par(p, d, R, n, r, sep, m="acero_oscuro"):
    """Dos coronas de pernos enfrentadas a +-sep del punto p."""
    p, d = Vector(p), Vector(d).normalized(); return [tornillos(p + d * sep, d, R, n, r, m), tornillos(p - d * sep, -d, R, n, r, m)]
def anillo_lineal(n, tam, k, paso, m):
    """k placas iguales en fila sobre X (aletas de caja)."""
    return unir([caja(n, tam, m, ((i - (k - 1) / 2) * paso, 0, 0)) for i in range(k)])

def brida(p, eje, r, n=8, m="inox_usado", mp="acero_oscuro", R=None, e=None, lados=None, raros=(), fase=0, dos=False):
    """Par de bridas atornilladas en la union de un tubo de radio r; el plano de junta pasa por p."""
    R = R or r * 1.5 + .003; e = e or max(.16 * r, .0025); g = e * .16; lados = lados or (24 if R > .09 else 18 if R > .04 else 14); rb = min((R - r) * .3, r * .22 + .001)
    O = Grupo([tp(p, eje, [(r * .97, -e), (R, -e), (R, -g), (R - 2.5 * g, 0), (R, g), (R, e), (r * .97, e)] if R > .13 else [(r * .97, -e), (R, -e), (R, e), (r * .97, e)], m, lados, 30)])
    O.append(tornillos(Vector(p) + Vector(eje).normalized() * e, eje, (R + r) / 2, n, rb, mp, fase=fase, raros=raros))
    if dos: O.append(tornillos(Vector(p) - Vector(eje).normalized() * e, -Vector(eje), (R + r) / 2, n, rb, mp, fase=fase))
    return O

def cano(P, r, m="inconel", lados=12, cod=2.0, seg=4, sold=True, bri="", n=8, mb="inox_usado", mp="acero_oscuro", ms="acero_oscuro", tapas=False):
    """Tubo rigido con codos de arco, cordones de soldadura en cada codo y bridas en los extremos ('a' inicio, 'z' final)."""
    Q, marcas = redondo(P, r * cod, seg); O = Grupo([tubo("t", Q, r, m, lados, tapas=tapas)]); O.Q = Q
    if sold: O += [cordon(p, d, r, ms, lados) for p, d in marcas]
    if "a" in bri: O += brida(Q[0], Q[1] - Q[0], r, n, mb, mp)
    if "z" in bri: O += brida(Q[-1], Q[-2] - Q[-1], r, n, mb, mp)
    O.p = Q[-1]; O.d = (Q[-1] - Q[-2]).normalized(); return O

def racor(p, eje, r, m="acero"):
    """Tuerca de union de tubo chico."""
    p, d = Vector(p), Vector(eje).normalized(); return [hexa(p, d, r * 1.75, r * 1.8, m), cil(p + d * r * 1.8, d, r * 1.35, r * 1.1, m, 8)]

def linea(P, r, m="inox_pulido", lados=8, cod=3.0, seg=3, rac=True, mr="acero"):
    """Linea fina rigida con tuercas en los extremos."""
    Q, _ = redondo(P, r * cod, seg); O = Grupo([tubo("l", Q, r, m, lados, tapas=False)]); O.Q = Q
    if rac: O += racor(Q[0], Q[1] - Q[0], r, mr) + racor(Q[-1], Q[-2] - Q[-1], r, mr)
    return O

def manguera(P, r, m="cinta_plata", lados=8, n=5, rac=True, mr="acero"):
    Q = suave_cr(P, n); O = Grupo([tubo("m", Q, r, m, lados, tapas=False)]); O.Q = Q
    if rac: O += racor(Q[0], Q[1] - Q[0], r * .85, mr) + racor(Q[-1], Q[-2] - Q[-1], r * .85, mr)
    return O

def fuelle(p, eje, r, h, n=5, m="inox_pulido", amp=.13, lados=20):
    """Fuelle corrugado (junta flexible) desde p hacia 'eje'."""
    P = []
    for i in range(n): a = h * i / n; q = h / n; P += [(r, a), (r * (1 + amp * .8), a + q * .22), (r * (1 + amp), a + q * .5), (r * (1 + amp * .8), a + q * .78)]
    return tp(p, eje, P + [(r, h)], m, lados, 70)

def fuelle_en(p, eje, r, h, n, lados=20, m="inox_pulido"): return [fuelle(p, eje, r, h, n, m, .1, lados), cordon(p, eje, r, "inox_usado", lados, .1), cordon(Vector(p) + Vector(eje).normalized() * h, eje, r, "inox_usado", lados, .1)]

def abraz(Q, t, r, m="acero", lug=(0, 0, 1)):
    """Abrazadera con oreja y tornillo sobre un camino."""
    p, d = en(Q, t) if isinstance(Q, list) else (Vector(Q), Vector(t)); w = max(r * .35, .004); lug = Vector(lug); lug = lug - d * lug.dot(d)
    lug = (lug if lug.length > .05 else d.orthogonal()).normalized()
    return [tp(p, d, [(r, -w), (r * 1.16, -w), (r * 1.16, w), (r, w)], m, 12), bloque(p + lug * r * 1.35, (r * .5, r * .5, w * 1.7), m, d.cross(lug), d), hexa(p + lug * r * 1.35 + d.cross(lug) * r * .25, d.cross(lug), r * .2, r * .14, "acero_oscuro")]

def vendaje(Q, t0, t1, r, m="cinta_plata", lados=10):
    """Cinta envuelta en espiral sobre un tramo del tubo."""
    T = tramo(Q, t0, t1); s = _acum(T)[-1]; n = max(4, min(14, int(s / max(r * .9, .004)))); P, R = [], []
    for i in range(n): a, b = en(T, i / n)[0], en(T, (i + .9) / n)[0]; P += [a, b]; R += [r * 1.05, r * 1.13]
    return tubo("v", P, R, m, lados)

def precinto(Q, t, r, m="plastico_blanco"):
    p, d = en(Q, t); w = max(r * .16, .0015); u = d.orthogonal().normalized()
    return [tp(p, d, [(r, -w), (r * 1.12, -w), (r * 1.12, w), (r, w)], m, 8), bloque(p + u * r * 1.2, (r * .4, w * 3, w * 3.4), m, u, d)]

def cable(P, r, m="plastico_negro", lados=6, n=5): Q = suave_cr(P, n); O = Grupo([tubo("k", Q, r, m, lados, tapas=False)]); O.Q = Q; return O

def mazo(P, r, k=4, ms=("plastico_negro",), n=4, atar=5, ma="plastico_blanco", vuelta=1.2, lados=5):
    """Mazo de k cables trenzados flojos con precintos."""
    Q = suave_cr(P, n); O = Grupo(); O.Q = Q; T = [(Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized() for i in range(len(Q))]; u = T[0].orthogonal().normalized(); U = [u]
    for i in range(1, len(Q)): u = T[i - 1].rotation_difference(T[i]) @ u; u = (u - T[i] * u.dot(T[i])).normalized(); U.append(u)
    c = r * (1.05 / math.sin(math.pi / k) if k > 2 else 1.0) if k > 1 else 0; s = _acum(Q)
    for j in range(k):
        C = []
        for i, q in enumerate(Q): a = TAU * (j / k + vuelta * s[i] / max(s[-1], 1e-6)); C.append(q + (U[i] * math.cos(a) + T[i].cross(U[i]) * math.sin(a)) * c)
        O.append(tubo("k", C, r, ms[j % len(ms)], lados, tapas=False))
    for i in range(atar): O += precinto(Q, (i + .5) / atar, c + r * 1.02, ma)
    return O

# ---------------------------------------------------------------- componentes
def sensor(p, eje, r, m="laton", cab="plastico_negro"):
    p, d = Vector(p), Vector(eje).normalized()
    return [hexa(p, d, r * 1.5, r * 1.3, "acero"), cil(p + d * r * 1.3, d, r, r * 3, m, 8), cil(p + d * r * 4.3, d, r * .75, r * 1.6, cab, 6)]

def conector(p, eje, r, m="aluminio_cepillado"):
    """Conector circular tipo militar con capuchon."""
    p, d = Vector(p), Vector(eje).normalized(); return [cil(p, d, r * 1.25, r * .5, m, 12), cil(p + d * r * .5, d, r, r * 1.5, m, 12), tp(p + d * r * 2, d, [(r * .95, 0), (r * .8, r * .4), (r * .5, r * 1.5), (0, r * 1.5)], "goma", 8)]

def caja_e(p, tam, m="aluminio_negro", x=(1, 0, 0), z=(0, 0, 1), con=3, tap=True, lado=-1):
    """Caja electronica: tapa atornillada en +Z local y conectores en el lado 'lado' de X local."""
    M = marco(p, x, z); a, b, c = tam; e = min(tam); O = [poner(caja("c", (a, b, c * .84), m, (0, 0, -c * .08), e * .05, 1), M), poner(caja("c", (a * .97, b * .97, c * .16), m, (0, 0, c * .42), e * .04, 1), M)]; R = M.to_3x3()
    if tap: O.append(fila_tornillos([M @ Vector((sx * a * .43, sy * b * .43, c / 2)) for sx in (-1, 1) for sy in (-1, 0, 1)], R @ Vector((0, 0, 1)), e * .035, "acero"))
    for i in range(con): O += conector(M @ Vector((lado * a / 2, b * ((i + .5) / con - .5) * .86, -c * .08)), R @ Vector((lado, 0, 0)), min(b / con * .28, c * .26))
    return O

def valvula(p, eje, r, act, m="aluminio", ma="aluminio_cepillado", la=None, bri=True, n=8):
    """Valvula principal: cuerpo con bridas sobre la linea (radio r) y actuador perpendicular hacia 'act'."""
    p, d, a = Vector(p), Vector(eje).normalized(), Vector(act); a = (a - d * a.dot(d)).normalized(); la = la or r * 4.2; O = Grupo()
    O.append(tp(p - d * r * 1.9, d, [(r, 0), (r * 1.1, r * .3), (r * 1.45, r * .8), (r * 1.55, r * 1.4), (r * 1.55, r * 2.4), (r * 1.45, r * 3), (r * 1.1, r * 3.5), (r, r * 3.8)], m, 20, 40))
    if bri:
        for s in (-1, 1): O += brida(p + d * r * 1.9 * s, d, r, n, "acero")
    O.append(tp(p, a, [(r * .8, r * 1.1), (r * .8, r * 1.9), (r * 1.15, r * 1.9), (r * 1.15, r * 2.15), (r * .95, r * 2.15), (r * .95, la), (r * 1.1, la), (r * 1.1, la + r * .25), (r * .4, la + r * .4), (0, la + r * .4)], ma, 16))
    O.append(tornillos(p + a * r * 2.15, a, r * 1.05, 6, r * .1)); O += conector(p + a * (la + r * .4), a, r * .28); O += racor(p + a * la * .8 + d * r * .9, d, r * .16)
    return O

def orejas(p, pas, hacia, w, h, e, sep, m="acero", perno=True, base=True):
    """Horquilla: dos orejas con pasador a lo largo de 'pas'; crece desde p hacia 'hacia'; el centro del pasador queda a distancia h."""
    M = marco(p, pas, hacia); c = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(gr(t)), h + w / 2 * math.sin(gr(t))) for t in range(0, 181, 30)]; O = Grupo(); ej = Vector(pas).normalized()
    for s in (-1, 1): O.append(poner(placa("o", c, e, m, "YZ"), M @ Matrix.Translation((s * sep / 2, 0, 0))))
    if base: O.append(poner(caja("b", (sep + e * 2.2, w * 1.15, e * 1.1), m, (0, 0, e * .5)), M))
    O.p = M @ Vector((0, 0, h))
    if perno: O.append(cil(O.p - ej * (sep / 2 + e), ej, w * .2, sep + e * 2, "acero_oscuro", 10)); O += [hexa(O.p + ej * s * (sep / 2 + e * .5), ej * s, w * .32, e * .5, "acero") for s in (-1, 1)]
    return O

def ojo(p, eje_pas, r, e, m="acero"):
    """Rotula en el extremo de una barra."""
    a = Vector(eje_pas).normalized(); return tp(Vector(p) - a * e / 2, a, [(r * .45, 0), (r * .85, 0), (r, e * .2), (r, e * .8), (r * .85, e), (r * .45, e)], m, 14)

def actuador(a, b, r, f=.55, solape=.3, m="aluminio", mv="inox_pulido", pas=None, electrico=False, lado=None):
    """Actuador de cardan entre a (fijo, arriba) y b (motor). Devuelve (cuerpo, vastago): el vastago entra en el cuerpo y puede ir en la malla movil."""
    a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; pas = Vector(pas) if pas else d.orthogonal(); pas = (pas - d * pas.dot(d)).normalized(); lado = Vector(lado) if lado else pas.cross(d); lado = (lado - d * lado.dot(d)).normalized()
    C, S = Grupo(), Grupo(); lc = L * f; i, j = r * 1.6, lc
    C += [ojo(a, pas, r * .75, r * .8), cil(a + d * r * .5, d, r * .45, i - r * .4, "acero", 10)]
    C.append(tp(a + d * i, d, [(0, 0), (r * 1.1, 0), (r * 1.15, r * .1), (r * 1.15, r * .55), (r * .95, r * .6), (r * .95, j - i - r * .7), (r * 1.15, j - i - r * .65), (r * 1.15, j - i - r * .1), (r * 1.05, j - i), (r * .4, j - i)], [m, m, "acero", m, m, m, "acero", m, "acero"], 18))
    for k in range(4): q = (pas * math.cos(gr(45 + 90 * k)) + lado * math.sin(gr(45 + 90 * k))) * r * 1.02; C.append(barra("t", a + d * (i + r * .5) + q, a + d * (j - r * .5) + q, r * .09, "acero", 6))
    q = a + d * (i + (j - i) * .45) + lado * r * 1.2
    if electrico: C += [cil(q - d * (j - i) * .22, d, r * .62, (j - i) * .5, "aluminio_negro", 14, r * .06), bloque(q + d * (j - i) * .34, (r * 1.5, r * .9, r * .7), m, lado, d, r * .06)] + conector(q + lado * r * .6, lado, r * .18)
    else: C += [bloque(q, (r * .8, r * 1.1, (j - i) * .4), m, lado, d, r * .05), cil(q + lado * r * .3 - d * r * .7, d, r * .28, r * 1.4, "aluminio_negro", 10)] + conector(q + lado * r * .4 + d * r * .2, lado, r * .16)
    S += [tubo("v", [a + d * lc * (1 - solape), b - d * r * .9], r * .42, mv, 12), cil(b - d * r * 1.6, d, r * .55, r * 1.0, "acero", 12), ojo(b, pas, r * .75, r * .8)]
    return C, S

def actuador_vaina(F, M, k, R, zp, L, b, r, m="aluminio", mm="aluminio_negro", motor=1):
    """Actuador electrico para cardanes amplios: la vaina fija cuelga de la cara de montaje y termina justo en el plano del pivote;
    el vastago (movil) entra por abajo, asi nunca se separa aunque el motor gire mucho. b = punto de amarre en el motor (rumbo k)."""
    a = pol(R, k, zp); u, t = pol(1, k), pol(1, k + 90); h = L - zp; Z_ = Vector((0, 0, 1)); b = Vector(b); d = (a - b).normalized()
    F += [tp(a, Z_, [(r * .75, 0), (r * 1.12, 0), (r * 1.12, r * .3), (r, r * .36), (r, h - r * .5), (r * 1.5, h - r * .4), (r * 1.5, h)], ["inox_usado"] * 3 + [m] * 3, 20), tp(a, Z_, [(r * .75, r * 1.2), (r * .75, 0)], "goma", 16), tornillos(a + Z_ * (h - r * .4), -Z_, r * 1.26, 6, r * .12)]
    q = a + t * motor * r * 1.55 + Z_ * h * .52; F += [cil(q - Z_ * h * .38, Z_, r * .62, h * .72, mm, 16, r * .08), bloque(a + t * motor * r * .8 + Z_ * h * .3, (r * 1.7, r * 1.0, h * .3), m, t, Z_, r * .06)] + conector(q + u * r * .5, u, r * .2)
    M += [tubo("v", [a + d * min(h * .55, r * 4), b + d * r * .8], r * .46, "inox_pulido", 14), cil(b + d * r * .7, d, r * .62, r * 1.2, "inox_usado", 14), ojo(b, t, r * .8, r * .85)]
    return a

def cardan(p, s, m="acero", mc="inox_pulido", n=8, arriba=None, abajo=None):
    """Cruceta de cardan: horquilla superior (fija) sobre X, inferior (movil) sobre Y. s = ancho; arriba/abajo = distancia a las placas."""
    p = Vector(p); F, M = Grupo(), Grupo(); hu, hd = arriba or s * .75, abajo or s * .75; e = s * .17; sep = s * .72
    F += orejas(p + Vector((0, 0, hu)), (1, 0, 0), (0, 0, -1), s * .5, hu, e, sep, m, perno=False, base=False); F += [cil(p + Vector((0, 0, hu)), (0, 0, -1), s * .74, e, m, 28, e * .15), tornillos(p + Vector((0, 0, hu - e)), (0, 0, -1), s * .62, n, s * .045)]
    M += orejas(p - Vector((0, 0, hd)), (0, 1, 0), (0, 0, 1), s * .5, hd, e, sep, m, perno=False, base=False); M += [cil(p - Vector((0, 0, hd)), (0, 0, 1), s * .7, e, m, 28, e * .15), tornillos(p - Vector((0, 0, hd - e)), (0, 0, 1), s * .58, n, s * .045)]
    M.append(bloque(p, (s * .5, s * .5, s * .36), mc, b=s * .05))
    for ej in ((1, 0, 0), (0, 1, 0)): q = Vector(ej); M += [cil(p - q * s * .52, q, s * .11, s * 1.04, mc, 14), hexa(p + q * s * .46, q, s * .15, s * .07, "acero_oscuro"), hexa(p - q * s * .46, -q, s * .15, s * .07, "acero_oscuro")]
    return F, M

def voluta(p, eje, R, r0, r1, m="aluminio", giro=0, sal=.1, rs=None, vuelta=320, zurda=False, lados=12, n=26, sale=None):
    """Caracol de bomba: tubo espiral de seccion creciente con salida tangencial. 'sale' = rumbo de la salida (grados, solo eje vertical)."""
    rs = rs or r1; s = -1 if zurda else 1; P, rr = [], []
    if sale is not None: giro = (sale - s * (vuelta + 90)) * (1 if Vector(eje).z > 0 else -1)
    for i in range(n + 1): t = i / n; a = gr(vuelta) * t * s; r = r0 + (r1 - r0) * t; q = R + r * .7; P.append(Vector((q * math.cos(a), q * math.sin(a), 0))); rr.append(r)
    a = gr(vuelta) * s; T = Vector((-math.sin(a), math.cos(a), 0)) * s; P += [P[-1] + T * sal * .5, P[-1] + T * sal]; rr += [(r1 + rs) / 2, rs]
    M = eje_m(p, eje, giro); O = Grupo([poner(tubo("v", P, rr, m, lados), M)]); O.p = M @ P[-1]; O.d = (M.to_3x3() @ T).normalized(); return O

def colector(R, z, r0, r1=None, ang=0, m="inconel", lados=48, sec=12, cen=(0, 0)):
    """Colector toroidal alrededor de Z; con r1 la seccion crece hacia el rumbo 'ang' (donde entra la linea)."""
    r1 = r1 or r0; P, rr = [], []
    for i in range(lados): a = TAU * i / lados; k = (1 + math.cos(a - gr(ang))) / 2; r = r0 + (r1 - r0) * k; P.append((cen[0] + (R + r - r0) * math.cos(a), cen[1] + (R + r - r0) * math.sin(a), z)); rr.append(r)
    return tubo("co", P, rr, m, sec, cerrado=True)

def colector_en(p, R, r0, r1, ang, m, lados=32, sec=10): return [colector(R, p[2], r0, r1, ang, m, lados, sec, (p[0], p[1]))]
def nervios(n, contorno, esp, m, fase=0, bisel=0.0): return anillo(placa("n", contorno, esp, m, "XZ", bisel), n, 0, gr(fase))

def tarjeta(p, r, m="plastico_amarillo", hacia=(1, 0, 0)):
    """Etiqueta de inspeccion colgada de un alambre."""
    p = Vector(p); h = Vector(hacia).normalized(); q = p - Vector((0, 0, r * 2.2)); return [tubo("a", [p, p + h * r * .3 - Vector((0, 0, r * .7)), q + Vector((0, 0, r * 1.0))], r * .05, "acero_oscuro", 4), bloque(q, (r * .06, r * 1.0, r * 2.0), m, h, (.12 * h.y, -.12 * h.x, 1))]

# ---------------------------------------------------------------- camara de empuje
class Tobera:
    """Contorno interior: campana parabolica (Rao) de z=0 (salida) a la garganta, convergente y camara hasta el inyector."""
    def __init__(s, de, rt, Ln, rc, Lconv, Lcil, an=33, ae=8, n=22, z0=0.0):
        re = de / 2; s.re, s.rt, s.rc = re, rt, rc; n = max(10, round(n * .62))
        for _ in range(60):
            N = (rt + .382 * rt * (1 - math.cos(gr(an))), .382 * rt * math.sin(gr(an))); m1, m2 = math.tan(gr(an)), math.tan(gr(ae)); xq = (re - m2 * Ln - N[0] + m1 * N[1]) / (m1 - m2)
            if xq > Ln * .62: an += 1.5
            elif xq < N[1] + Ln * .08: an -= 1.5; ae = max(2, ae - .5)
            else: break
        rq = N[0] + m1 * (xq - N[1]); t = [(rt + .382 * rt * (1 - math.cos(gr(an) * i / 4)), .382 * rt * math.sin(gr(an) * i / 4)) for i in range(4)]
        for i in range(n + 1): w = (i / n) ** 1.25; t.append(((1 - w) ** 2 * N[0] + 2 * w * (1 - w) * rq + w * w * re, (1 - w) ** 2 * N[1] + 2 * w * (1 - w) * xq + w * w * Ln))
        c = [(rt + (rc - rt) * (1 - math.cos(math.pi * i / 7)) / 2, Ln + Lconv * i / 7) for i in range(1, 8)]
        s.p = [(r, z0 + Ln - x) for r, x in reversed(t)] + [(r, z0 + z) for r, z in c] + ([(rc, z0 + Ln + Lconv + Lcil)] if Lcil > 0 else []); s.zg, s.zc, s.zi = z0 + Ln, z0 + Ln + Lconv, z0 + Ln + Lconv + Lcil; s._z = [q[1] for q in s.p]; s._r = [q[0] for q in s.p]
    def r(s, z): return float(np.interp(z, s._z, s._r))
    def ext(s, z0, z1, t0, t1=None, n=None):
        """Contorno exterior entre z0 y z1 con espesor t0→t1 medido perpendicular a la pared."""
        t1 = t0 if t1 is None else t1; Z = [z0] + [z for z in s._z if z0 + 1e-4 < z < z1 - 1e-4] + [z1]; o = []
        for z in Z: h = 1e-3 * s.zi; g = (s.r(z + h) - s.r(z - h)) / (2 * h) if z0 < z < z1 or z > 2 * h else 0; o.append((s.r(z) + mezcla(t0, t1, (z - z0) / max(z1 - z0, 1e-9)) * math.sqrt(1 + g * g), z))
        return o
    def interior(s, bandas, lados=64, uv=1.0):
        """Cara interna; bandas = [(z hasta donde llega, material)] desde la salida hacia arriba."""
        P = s.p[::-1]; ms = []
        for a, b in zip(P, P[1:]): zm = (a[1] + b[1]) / 2; ms.append(next((m for z, m in bandas if zm <= z), bandas[-1][1]))
        return uvk(torno("i", P, ms, lados), uv)
    def inyector(s, m="cobre", tipo="anillos", lados=32):
        """Placa inyectora vista desde abajo."""
        z, r = s.zi, s.rc; O = [torno("iy", [(0, z), (r, z)][::1], m, lados)]; k = r / 9
        for j in range(1, 5):
            R = r * (.18 + .2 * j - .05); O.append(torno("ia", [(R - k * .35, z), (R - k * .3, z - k * .3), (R + k * .3, z - k * .3), (R + k * .35, z)][::1], "acero_oscuro" if j % 2 else m, 24))
        if tipo == "aguja": O.append(torno("ag", [(0, z - r * .55), (r * .2, z - r * .55), (r * .26, z - r * .48), (r * .2, z - r * .4), (r * .2, z)], "inconel", 20))
        return O

def uvk(o, k, kv=None):
    """Escala las UV (motores chicos: la textura de canales es demasiado gruesa a escala 1)."""
    if k == 1 and kv is None: return o
    uv = o.data.uv_layers.active; a = np.empty(len(o.data.loops) * 2, np.float32); uv.data.foreach_get("uv", a); a = a.reshape(-1, 2); a *= (k, kv or k); uv.data.foreach_set("uv", a.reshape(-1)); return o

def pared_tubos(perfil, nt, m, amp=None, sub=4, suave=62, ms=None):
    """Campana de tubos soldados: la pared exterior ondula de verdad. perfil de abajo hacia arriba."""
    n = nt * sub; vs, fs, uvs, mts = [], [], [], []; arc = [0.0]
    for i in range(1, len(perfil)): arc.append(arc[-1] + math.hypot(perfil[i][0] - perfil[i - 1][0], perfil[i][1] - perfil[i - 1][1]))
    for r, z in perfil:
        q = (amp or .8) * math.pi * r / nt
        for k in range(n): a = TAU * k / n; w = r + q * math.sin(math.pi * (k % sub) / sub) ** .7; vs.append((w * math.cos(a), w * math.sin(a), z))
    U = max(1, round(TAU * max(r for r, _ in perfil)))
    for i in range(len(perfil) - 1):
        for k in range(n):
            k2 = (k + 1) % n; fs.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k)); u0, u1 = U * k / n, U * (k + 1) / n; uvs.append(((u0, arc[i]), (u1, arc[i]), (u1, arc[i + 1]), (u0, arc[i + 1])))
            if ms: mts.append(ms[i])
    return obj("pt", vs, fs, mts if ms else m, uvs, suave=suave)

def aro(r, z, w, h, m="acero", lados=64, inc=0.0, te=False):
    """Anillo rigidizador (hatband): w = saliente radial, h = alto. te: perfil en T. inc: pendiente dr/dz de la pared."""
    a = r - w * .25; q = h / 2
    P = [(a - inc * q, z - q), (r + w - inc * q, z - q), (r + w + inc * q, z + q), (a + inc * q, z + q)] if not te else [(a, z - h * .14), (r + w * .75, z - h * .14), (r + w * .75, z - q), (r + w, z - q), (r + w, z + q), (r + w * .75, z + q), (r + w * .75, z + h * .14), (a, z + h * .14)]
    return torno("h", P, m, lados, suave=25)

def labio(re, e, h, m="acero", lados=64, z0=0.0):
    """Borde de salida: une cara interna y externa. Radio interior exacto re en z=z0."""
    return torno("lb", [(re, z0), (re + e, z0), (re + e, z0 + h), (re + e * .3, z0 + h)], m, lados, suave=25)

# ---------------------------------------------------------------- hollin suave (por vertice, sobre la oclusion horneada)
def hollin_en(o, f):
    """f(x,y,z) -> 0..1 : cuanto se tizna. Se multiplica sobre la AO al exportar (el motor convierte AO baja en mugre)."""
    for q in (o if isinstance(o, (list, tuple)) else [o]): ignis_bl._attr(q.data, "tizne", [max(0, min(1, f(*v.co))) for v in q.data.vertices])
    return o
TIZNE = dict(rp1_lox=.55, etoh_lox=.38, ch4_lox=.36, mmh_nto=.30, h2o2=.18, n2h4=.18, lh2_lox=.16, lh2=.10)   # cuanto ensucia cada propelente la boca de la tobera. Medido en el juego: con .55 la boca queda 14 % mas oscura a la sombra, y al sol casi igual
SE_OXIDAN = ("acero", "acero_oscuro", "hierro", "oxidado", "oxido")   # el juego les convierte la sombra en oxido: tiznados saldrian naranjas
def tiznar_bocas(objs, bocas, k, alto=.6):
    """Velo de hollin de un motor usado. Por fuera trepa desde cada boca en lenguas desparejas y se pierde a 'alto' diametros; por dentro corre en vetas a lo largo de la pared. bocas: [(x, y, z, diametro)]."""
    if k <= 0: return objs
    n = lambda a: .5 + .5 * math.sin(3 * a + 1.3 * math.sin(5 * a + .7) + .9 * math.sin(11 * a))
    for o in objs:
        dentro = o.name.split(".")[0] == "i"; V = [v.co for v in o.data.vertices]
        if min((v.z for v in V), default=1e9) > max(b[2] + b[3] * alto for b in bocas): continue
        def f(x, y, z):
            q = 0.0
            for i, (bx, by, bz, d) in enumerate(bocas):
                t = (z - bz) / d; dx, dy = x - bx, y - by; w = math.hypot(dx, dy)
                if t < -.1 or w > .72 * d or (t > alto and not dentro): continue
                a = math.atan2(dy, dx) + 1.7 * i
                q = max(q, k * (.15 + .45 * n(a)) + .4 * k * max(0, 1 - t / .35) if dentro else k * max(0, 1 - t / (alto * (.4 + .6 * n(a + 1.5 * t)))) ** 1.2 * min(1, (.72 - w / d) / .12))
            return q
        hollin_en(o, f)
    return objs
_ao0 = ignis_bl.hornear_ao
def poner_tizne(o, salvo=()):
    """Pasa a la oclusion ya horneada el hollin que dejo hollin_en. salvo: materiales que quedan limpios."""
    me = o.data; t = me.attributes.get("tizne")
    if t is None: return
    v = np.empty(len(me.vertices), np.float32); t.data.foreach_get("value", v); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); m = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", m); n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", n)
    v = v[vi] * np.array([0.0 if q and q.name.split(".")[0] in salvo else 1.0 for q in me.materials] or [1.0], np.float32)[np.repeat(m, n)]
    ca = me.color_attributes["AO"]; a = np.empty(len(me.loops) * 4, np.float32); ca.data.foreach_get("color", a); a = a.reshape(-1, 4); a[:, :3] *= (1 - .72 * v)[:, None]; ca.data.foreach_set("color", a.reshape(-1))
def _hornear(o, dist, muestras=48, suelo=False): r = _ao0(o, dist, muestras, suelo); poner_tizne(o); return r
ignis_bl.hornear_ao = _hornear

# ---------------------------------------------------------------- cierre y vista
def recortar(objs, L):
    """Nada sobresale de la cara de montaje: se quitan los pernos que quedarian metidos en la etapa de arriba y se aplana lo demas."""
    for o in objs:
        me = o.data; hi = [v.index for v in me.vertices if v.co.z > L + 2e-4]
        if not hi: continue
        if o.name.startswith("b") and not o.name.startswith(("ba", "br", "bi", "bt", "bl")) and len(me.vertices) % 12 == 0:
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > L + 2e-4], context="VERTS"); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS"); bm.to_mesh(me); bm.free()
        for v in me.vertices: v.co.z = min(v.co.z, L)
        me.update()
    return [o for o in objs if len(o.data.polygons) or quitar(o)]

def zona_motor(objs, zg):
    """Estirado del motor a medida: solo se alarga la campana (0 en la salida, 1 de la garganta para arriba); lo chico viaja sin deformarse."""
    for o in objs:
        z = [v.co.z for v in o.data.vertices]; a, b = min(z), max(z); t = min(1.0, max(0.0, (a + b) / 2 / zg)); ignis_bl._attr(o.data, "zona", t if b - a < .16 else [min(1.0, max(0.0, q / zg)) for q in z])

def cerrar(id, F, M=None, zp=None, fuego=None, ao=None, extra_f=(), extra_m=(), lods=(.45, .16), zg=None):
    """Arma las Piezas del motor. fuego: [(nombre, pos global, diametro)]; zp: altura del pivote; zg: garganta (solo el motor de largo variable)."""
    D, L = medidas(id); x = pieza_cat(id)["x"]; fuego = fuego or [("fuego", (0, 0, 0), x["de"])]; ao = ao or max(.02, .22 * D); base = [("arriba", (0, 0, L)), ("abajo", (0, 0, 0))]; F = recortar(F, L)
    if id in HECHOS: tiznar_bocas(F + (M or []), [(*p, d) for _, p, d in fuego], TIZNE.get(x["prop"], 0))   # solo los motores de este archivo: los paquetes que toman prestado 'cerrar' ponen su propio hollin
    if M is None: return [Pieza(id, F, base + [(n, tuple(p), None, d) for n, p, d in fuego] + list(extra_f), ao=ao, lods=lods)]
    if zg: zona_motor(F, zg); zona_motor(M, zg)
    k = dict(largo=L if zg else 0.0); poner(M, Matrix.Translation((0, 0, -zp))); a = Pieza(id, F, base + [("pivote", (0, 0, zp))] + list(extra_f), ao=ao, lods=lods, extra=dict(zonas=dict(arriba=1, abajo=0, pivote=0)) if zg else None, **k)
    b = Pieza(id + "__campana", M, [(n, (p[0], p[1], p[2] - zp), None, d) for n, p, d in fuego] + list(extra_m), ao=ao, lods=lods, extra=dict(zonas={n: 0 for n, *_ in fuego}) if zg else None, **k); return [a, b]

def por_pared(T, az, z0, z1, sep, n=8, giro=0):
    """Puntos que bajan (o suben) pegados a la campana: radio de la pared + sep, con giro opcional en grados."""
    return [pol(T.r(mezcla(z0, z1, i / n)) + sep, az + giro * i / n, mezcla(z0, z1, i / n)) for i in range(n + 1)]

def barrido(P, sec, m, ref=None, lados=16, tapas=False, suave=50):
    """Tubo de seccion eliptica: sec = [(semieje hacia afuera, semieje tangencial)] por punto; ref = funcion(p) -> direccion 'afuera' (radial)."""
    P = [Vector(p) for p in P]; n = len(P); vs, fs, uvs = [], [], []; ref = ref or (lambda p: Vector((p.x, p.y, 0))); s = _acum(P); U = TAU * max(max(q) for q in sec)
    for i in range(n):
        t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); u = ref(P[i]); u = (u - t * u.dot(t)).normalized(); w = t.cross(u); a, b = sec[i]
        for k in range(lados): q = TAU * k / lados; vs.append(P[i] + u * math.cos(q) * a + w * math.sin(q) * b)
    for i in range(n - 1):
        for k in range(lados): k2 = (k + 1) % lados; fs.append((i * lados + k, i * lados + k2, (i + 1) * lados + k2, (i + 1) * lados + k)); uvs.append(((s[i], U * k / lados), (s[i], U * (k + 1) / lados), (s[i + 1], U * (k + 1) / lados), (s[i + 1], U * k / lados)))
    if isinstance(m, list): m = [m[i] for i in range(n - 1) for _ in range(lados)]
    elif tapas:
        for f in (tuple(range(lados))[::-1], tuple(range((n - 1) * lados, n * lados))): fs.append(f); uvs.append([(vs[j][0], vs[j][1]) for j in f])
    return obj("br", vs, fs, m, uvs, suave=suave)

def calco_t(T, n, ang, z, alto, sep=.0, giro=0.0, ancho=None):
    """Calcomania sobre la campana (cono local). sep = espesor de la pared en ese lugar; ang en grados."""
    h = T.zg * .01; g = (T.r(z + h) - T.r(z - h)) / (2 * h); r = lambda q: T.r(q) + sep * math.sqrt(1 + g * g); return calco_cil(n, r(z), gr(ang), z, alto, giro, ancho, R2=r(z + alto * .4), z2=z + alto * .4, sep=max(.0008, T.re * .003))

def rodeo(R, a, b, zm, r=.008, m="inox_pulido", r0=None, paso=16, largo=False, lados=8, grapas=2, rac=True):
    """Linea fina que sale de la pared en a=(rumbo, z), rodea el motor a la altura zm y entra en b=(rumbo, z).
    R y r0 = radio de paso y radio de la pared (numero o funcion de z). largo: da la vuelta por el lado largo."""
    f = R if callable(R) else (lambda z: R); g = (r0 if callable(r0) else (lambda z: r0)) if r0 is not None else (lambda z: f(z) - r * 5); d = (b[0] - a[0] + 180) % 360 - 180
    if largo: d -= math.copysign(360, d)
    sube = lambda k, z0, z1: [pol(f(mezcla(z0, z1, t)), k, mezcla(z0, z1, t)) for t in ((.33, .67) if callable(R) and abs(z1 - z0) > r * 20 else ())]; n = max(1, int(abs(d) / paso))
    P = [pol(g(a[1]), *a), pol(f(a[1]), *a)] + sube(a[0], a[1], zm) + [pol(f(zm), a[0] + d * i / n, zm) for i in range(n + 1)] + sube(a[0] + d, zm, b[1]) + [pol(f(b[1]), *b), pol(g(b[1]), *b)]
    P = [p for i, p in enumerate(P) if i == 0 or (p - P[i - 1]).length > r * 1.2]; O = linea(P, r, m, lados, rac=rac)
    for i in range(grapas):
        p, t = en(O.Q, (i + 1) / (grapas + 1)); u = Vector((p.x, p.y, 0)).normalized(); O.append(bloque(p - u * r * 1.2, (r * 3.4, r * 3.2, r * 2.4), "acero_oscuro", u, t))
    return O

def ralear(p, k): return [q for i, q in enumerate(p) if i % k == 0 or i == len(p) - 1]
def z_de(T, r):
    """Altura de la campana donde el radio interior vale r (entre la salida y la garganta)."""
    a, b = 0.0, T.zg
    for _ in range(40): c = (a + b) / 2; a, b = (c, b) if T.r(c) > r else (a, c)
    return (a + b) / 2

def brida_iny(rc, z, w, h, n, r, m="inox_usado", mp="acero_oscuro", lados=48, m2=None, raros=()):
    """Par de bridas grandes camara-inyector con esparragos arriba y abajo; el plano medio esta en z."""
    g = h * .06; P = [(rc, z - h / 2), (rc + w - h * .05, z - h / 2), (rc + w, z - h * .44), (rc + w, z - g), (rc + w - g * 2, z - g), (rc + w - g * 2, z + g), (rc + w, z + g), (rc + w, z + h * .44), (rc + w - h * .05, z + h / 2), (rc, z + h / 2)]
    return Grupo([torno("bi", P, [m] * 4 + [m2 or m] * 5, lados, suave=25), tornillos((0, 0, z + h / 2), (0, 0, 1), rc + w * .55, n, r, mp, r * 1.4, raros=raros), tornillos((0, 0, z - h / 2), (0, 0, -1), rc + w * .55, n, r, mp)])

def serpentin(R, z0, z1, vueltas, r, m, lados=8, por=24):
    """Tubo en helice alrededor de la camara. R: numero o funcion de z."""
    f = R if callable(R) else (lambda z: R); n = int(vueltas * por); return tubo("s", [pol(f(mezcla(z0, z1, i / n)), 360 * vueltas * i / n, mezcla(z0, z1, i / n)) for i in range(n + 1)], r, m, lados)

def entrada(F, M, p, zp, L, r, h=.12, m="aluminio", mb="inox_pulido", n=10, baja=.06, sube=.08, fijo=None):
    """Linea de alimentacion que cruza el plano del cardan: arriba bridas y fuelle fijos, abajo la camisa movil que se desliza dentro del fuelle.
    p = (x, y). La parte movil arranca en zp - baja; devuelve ese punto."""
    x, y = p; Z = Vector((0, 0, 1)); q = r * 1.13; lados = 24 if r > .05 else 16
    M += [tp((x, y, zp - baja), Z, [(r, 0), (r, baja + sube)], mb, lados)]
    F += [fuelle((x, y, zp - r * .3), Z, q, h, max(4, int(h / r * 2.4)), mb, .12, lados), tp((x, y, zp - r * .3), Z, [(r * 1.01, 0), (r * 1.38, 0), (r * 1.38, r * .17), (q, r * .17)], "inox_usado", lados)]
    if fijo is None: F += cano([(x, y, zp - r * .3 + h), (x, y, L - r * .1)], r, m, lados, bri="a", n=n); F += brida((x, y, L - r * .16), Z, r, n)
    return Vector((x, y, zp - baja))

def bastidor(z0, r0, L, R, r, m="acero_estructura", n=4, abre=22, w=.08, h=.05, fase=45, tor=24, tr=.009):
    """Marco de empuje fijo: aro de montaje en z=L y pares de tubos hasta el asiento del cardan (z0, r0)."""
    O = Grupo([torno("ba", [(R - w / 2, L - h), (R + w * .1, L - h), (R + w * .1, L - h * .45), (R + w / 2, L - h * .25), (R + w / 2, L), (R - w / 2, L), (R - w / 2, L - h)], m, 48, suave=25), tornillos((0, 0, L - h * .25), (0, 0, -1), R + w * .32, tor, tr, raros=(5, 6))])
    for k in range(n):
        for s in (-abre, abre): a, b = pol(r0, fase + 360 / n * k + s * .6, z0), pol(R - w * .2, fase + 360 / n * k + s, L - h * .6); O.append(barra("p", a, b, r, m, 10))
    return O

# ================================================================ motores
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

def _cabezal_forja(T, dz, F, M, zp, az_fuel=118, z_col=None, vacio=False):
    """Camara, turbobomba de un eje, generador de gas y tuberia de la familia Forja. dz: desplazamiento respecto del motor de base."""
    zc = T.zc; H = lambda z: z + dz; rc = T.rc
    M += [torno("k", [(rc + .026, H(1.42)), (rc + .026, H(1.72))], "inconel", 48)] + brida_iny(rc + .015, H(1.765), .06, .09, 28, .0095, raros=(3, 4, 17))
    M += [torno("d", [(rc + .03, H(1.81)), (rc + .02, H(1.86)), (rc - .03, H(1.93)), (.115, H(1.97)), (.1, H(2.02)), (.1, H(2.12)), (.13, H(2.13)), (0, H(2.13))], "aluminio", 48), nervios(8, [(.09, H(2.09)), (rc + .012, H(1.885)), (rc + .0, H(1.86)), (.09, H(1.94))], .012, "aluminio", 22)]
    M += [cordon((0, 0, H(z)), Z, rc + .026, "titanio_quemado", 48, .02) for z in (1.44, 1.57)]
    f, m = cardan((0, 0, zp), .2, arriba=.16, abajo=zp - H(2.13)); F += f; M += m
    # turbobomba vertical en rumbo 0
    bx = .372; zb = H(1.26); B = lambda z: Vector((bx, 0, zb + z))
    M.append(tp(B(0), Z, [(.074, -.02), (.1, -.02), (.1, .0), (.128, .02), (.134, .05), (.134, .13), (.12, .155), (.078, .165), (.07, .2), (.07, .25), (.105, .262), (.112, .28), (.112, .4), (.1, .42), (.088, .43), (.088, .5), (.112, .51), (.118, .53), (.118, .68), (.104, .705), (.09, .76), (.08, .86), (.078, .93)],
                ["acero_oscuro"] * 2 + ["inconel"] * 5 + ["inox_usado"] * 4 + ["aluminio"] * 11, 28))
    M += [colector(.118, zb + .115, .03, .042, -90, "inconel", 28, 10, (bx, 0))]
    v1 = voluta(B(.34), Z, .075, .02, .042, "aluminio", sale=112, sal=.12, n=20); v2 = voluta(B(.605), Z, .08, .024, .05, "aluminio", sale=172, sal=.05, n=20); M += v1 + v2
    M += brida(B(.0), Z, .098, 14, e=.012, R=.122) + brida(B(.465), Z, .088, 14, "aluminio", R=.122, e=.012) + brida(B(.72), Z, .1, 14, "aluminio", R=.13, e=.011) + brida(B(.93), Z, .078, 12, R=.112, e=.013)
    M.append(poner(nervios(8, [(.068, .165), (.112, .165), (.108, .26), (.068, .26)], .007, "inox_usado"), Matrix.Translation((bx, 0, zb))))
    # LOX al domo con su valvula; RP-1 al colector de la campana
    p = v2.p; M += cano([p, p + v2.d * .06, Vector((.11, p.y, p.z + .015)), Vector((.0, p.y * .6, H(1.93)))], .05, "inox_usado", 14, 1.3, bri="a", n=10) + valvula(p + v2.d * .1, v2.d, .046, (0, 1, .25), "aluminio", la=.17)
    z_col = z_col or T.zg - .3; p = v1.p; g = [p, p + v1.d * .07, pol(.345, 78, H(1.52)), pol(.335, 100, H(1.34)), pol(.29, az_fuel - 4, H(1.12)), pol(T.r(z_col) + .075, az_fuel, z_col + .03)]; c1 = cano(g, .042, "inox_usado", 14, 1.8, bri="a", n=10)
    M += c1 + valvula(pol(.3355, 97, H(1.37)), g[3] - g[2], .04, pol(1, 60, .2), "aluminio", la=.15) + [vendaje(c1.Q, .55, .72, .042, "cinta_plata")]
    # generador de gas con sus dos lineas
    gg = Vector((.27, -.265, H(1.36))); M += [tp(gg, Z, [(0, 0), (.03, .0), (.052, .03), (.055, .06), (.055, .2), (.075, .205), (.075, .235), (.05, .24), (.04, .275), (.018, .285), (0, .285)], ["titanio_quemado"] * 4 + ["inox_usado"] * 3 + ["inconel"] * 3, 20), tornillos(gg + Z * .235, Z, .065, 10, .006), cordon(gg + Z * .1, Z, .055, "acero_oscuro", 20, .05)]
    M += cano([gg + Z * .02, gg - Z * .05, Vector((bx - .01, -.235, H(1.31))), Vector((bx, -.15, zb + .115))], .034, "titanio_quemado", 12, 1.4)
    M += linea([gg + Vector((.02, 0, .28)), gg + Vector((.03, -.0, .36)), Vector((.38, -.21, H(1.78))), B(.6) + Vector((0, -.11, 0))], .012, "inox_pulido", 8) + linea([gg + Vector((-.045, -.03, .22)), gg + Vector((-.09, -.06, .24)), gg + Vector((-.06, -.07, .4)), B(.38) + Vector((-.02, -.11, 0))], .012, "laton", 8)
    M += valvula(gg + Vector((.055, -.0, .40)), (.2, .1, 1), .011, (.3, -1, 0), "inox_usado", "aluminio_negro", .07, bri=False)
    # soportes de la turbobomba a la camara
    for z in (1.5, 1.74): M += [bloque(((bx + rc) / 2 - .02, s * .05, H(z)), (bx - rc - .05, .012, .05), "inox_usado", b=.003) for s in (-1, 1)]
    # cableado, lineas finas y sensores
    M += caja_e(pol(.27, 165, H(1.6)), (.13, .17, .06), "aluminio_negro", pol(1, 75), pol(1, 165), 3)
    M += mazo([pol(.29, 150, H(1.55)), pol(.3, 130, H(1.45)), pol(.33, 105, H(1.62)), pol(.27, 70, H(1.88)), Vector((.18, .16, H(1.98)))], .007, 4, ("plastico_negro", "plastico_negro", "pintura_gris_osc")) + mazo([pol(.29, 185, H(1.68)), pol(.25, 215, H(1.9)), pol(.24, 265, H(1.95)), pol(.3, 300, H(1.86)), Vector((.24, -.28, H(1.7)))], .006, 3)
    M += rodeo(rc + .07, (205, H(1.5)), (292, H(1.52)), H(1.66), .008, "cobre", rc + .02) + rodeo(rc + .055, (55, H(1.47)), (190, H(1.62)), H(1.52), .007, "inox_pulido", rc + .02) + rodeo(rc + .1, (30, H(1.66)), (310, H(1.6)), H(1.45), .0065, "inox_pulido", rc + .02, largo=True, grapas=4)
    for k, z in ((60, 1.66), (250, 1.62), (335, 1.5), (140, 1.49)): M += sensor(pol(rc + .024, k, H(z)), pol(1, k), .009)
    M += tarjeta(pol(.36, 100, H(1.25)), .035, "plastico_rojo", pol(1, 100)) + [calco_cil("placa_motor", rc + .026, gr(250), H(1.62), .07), calco_cil("inspeccion", rc + .026, gr(20), H(1.5), .035)]
    # entradas de baja presion
    entrada(F, M, (bx, 0), zp, medidas("motor_forja_v" if vacio else "motor_forja")[1], .078, .16, baja=zp - H(2.19), sube=.09, n=12); a = pol(.4, -58); q = entrada(F, M, (a.x, a.y), zp, medidas("motor_forja_v" if vacio else "motor_forja")[1], .058, .15, baja=.14)
    M += cano([q, Vector((a.x, a.y, H(1.9))), Vector((.40, -.2, zb + .47)), B(.465) + Vector((.0, -.08, 0))], .057, "aluminio", 16, 1.5) + brida(q, Z, .057, 10); return B

def motor_forja():
    id = "motor_forja"; D, L = medidas(id); T = Tobera(.94, .1175, 1.2, .2, .22, .36); zp = 2.3; F, M = Grupo(), Grupo()
    M += [T.interior([(.09, "hollin"), (.62, "tobera_canales"), (1.1, "tobera_negra"), (1.5, "hollin"), (9, "tobera_cobre")])] + T.inyector(tipo="aguja")
    M += [torno("c1", T.ext(.0, .11, .012), "titanio_quemado", 64), torno("c2", T.ext(.11, .94, .012, .014), "tobera_canales", 64), torno("c3", T.ext(.94, 1.42, .03, .026), "inconel", 48)]
    M += [aro(T.r(z) + .012, z, w, h, m, inc=-g) for z, w, h, m, g in ((.022, .022, .044, "inox_usado", 0), (.11, .006, .014, "acero_oscuro", .28), (.24, .012, .02, "inconel", .3), (.4, .012, .02, "inconel", .33), (.57, .012, .02, "inconel", .4), (.74, .012, .02, "inconel", .45))]
    M += [colector(T.r(.9) + .05, .9, .034, .05, 118, "inconel"), torno("cs", [(T.r(.94) + .012, .94), (T.r(.94) + .05, .93), (T.r(.96) + .048, .97), (T.r(.99) + .02, 1.0)], "inconel", 48)]
    B = _cabezal_forja(T, 0, F, M, zp, z_col=.9); bx = .372
    # escape de turbina: baja pegado a la campana, tiznado en la punta
    q = [B(-.02), Vector((bx + .002, 0, 1.12))] + [Vector((T.r(z) + .012 + s, 0, z)) for z, s in ((.96, .19), (.82, .15), (.7, .105), (.58, .078), (.48, .066), (.4, .062))]; se = [(.074, .074), (.074, .074), (.072, .076), (.064, .084), (.055, .092), (.05, .096), (.048, .098), (.047, .1)]
    M += [barrido(q, se, ["inconel"] * 3 + ["titanio_quemado"] + ["tobera_negra"] + ["hollin"] * 2, lambda p: X, 20), barrido([q[-1], q[-1] + (q[-2] - q[-1]) * .9], [(.043, .096), (.043, .094)], "hollin", lambda p: X, 20)]
    M.append(poner(torno("bo", [(.94, -.012), (1.08, -.012), (1.08, .012), (.94, .012)], "acero_oscuro", 20), marco(q[-1], X, Z) @ Matrix.Diagonal((.047, .1, 1, 1)))); M += abraz(Vector((bx, 0, 1.13)), Z, .077, "inox_usado", (0, 1, 0)); M += [bloque((T.r(.7) + .06, s * .07, .7), (.09, .01, .04), "inox_usado") for s in (-1, 1)]
    # bastidor y actuadores
    F += bastidor(zp + .17, .085, L, .24, .019) + [cil((0, 0, zp + .155), Z, .115, .03, "inox_usado", 28, .004)]
    for k in (128, 218):
        a, b = pol(.4, k, L - .09), pol(T.rc + .1, k, 1.6); t = pol(1, k + 90); c, s = actuador(a, b, .042, .52, .4, "aluminio", "inox_pulido", t, lado=pol(1, k)); F += c; M += s
        F += [barra("q", a, pol(.27, k + g, L - .025), .015, "acero_estructura", 8) for g in (-14, 0, 14)] + orejas(a + Z * .07, t, -Z, .06, .07, .012, .05, "acero_estructura"); M += orejas(pol(T.rc + .02, k, 1.6), t, pol(1, k), .06, .08, .012, .05, "inconel")
    M += [calco_t(T, "hollin_1", 0, .17, .3, .014), calco_t(T, "hollin_0", 150, .15, .26, .014), calco_t(T, "serie_4", 215, .48, .075, .014), calco_t(T, "cuidado_caliente", 60, .48, .08, .014)]
    return cerrar(id, F, M, zp)

def motor_forja_v():
    id = "motor_forja_v"; D, L = medidas(id); dz = 1.48; T = Tobera(3.2, .1245, 1.2 + dz, .2, .22, .36, an=42, ae=9, n=26); zp = 2.3 + dz; F, M = Grupo(), Grupo(); zx = 2.12; e = .006
    M += [T.interior([(.06, "hollin"), (zx, "niobio"), (T.zg - .1, "tobera_negra"), (T.zg + .3, "hollin"), (9, "tobera_cobre")], 96)] + T.inyector(tipo="aguja")
    # extension de niobio: chapa fina en tres tramos soldados, costuras verticales y aros en T
    M += [torno("e1", T.ext(0, .75, .004, e), "niobio", 96), torno("e2", T.ext(.75, 1.5, e), "niobio", 96), torno("e3", T.ext(1.5, zx, e, .008), "titanio_quemado", 96), torno("c", T.ext(zx, T.zg - .22, .02, .024), "tobera_canales", 64), torno("c3", T.ext(T.zg - .22, T.zc, .034, .026), "inconel", 48)]
    M += [aro(T.r(z) + e, z, w, h, m, 96, te=t) for z, w, h, m, t in ((.03, .036, .055, "titanio", True), (.38, .02, .03, "titanio", True), (.75, .024, .035, "titanio", True), (1.12, .02, .03, "titanio", True), (1.5, .024, .035, "titanio", True))]
    for k in range(8): M.append(tubo("cv", por_pared(T, 45 * k + 12, .06, zx - .1, e, 10), .0045, "titanio_quemado", 4))
    # colector del escape de turbina que alimenta la pelicula de la extension
    R = T.r(zx) + .1; M += [colector(R, zx + .02, .06, .11, 0, "inconel", 64, 12), torno("fa", [(T.r(zx) + .005, zx - .1), (R - .02, zx - .07), (R + .0, zx - .03)], "inconel", 64)] + brida_iny(T.r(zx) + .01, zx - .11, .045, .034, 48, .008, lados=96)
    M.append(nervios(24, [(T.r(zx + .16) + .015, zx + .16), (T.r(zx + .07) + .0, zx + .07), (R - .02, zx + .06)], .006, "inconel"))
    B = _cabezal_forja(T, dz, F, M, zp, z_col=T.zg - .3, vacio=True); bx = .372
    M += [colector(T.r(T.zg - .3) + .045, T.zg - .3, .03, .042, 118, "inconel")]
    q = [B(-.02), Vector((bx + .01, 0, B(-.12).z)), Vector((R + .05, 0, zx + .38)), Vector((R + .11, 0, zx + .1))]; M += cano(q, .082, "inconel", 18, 1.6, bri="a", n=14, ms="titanio_quemado"); M.append(vendaje(redondo(q, .13)[0], .32, .62, .082, "kevlar", 18))
    F += bastidor(zp + .17, .085, L, .24, .019, h=.04)
    for k in (128, 218):
        a, b = pol(.52, k, L - .07), pol(T.rc + .1, k, T.zg + .32); t = pol(1, k + 90); c, s = actuador(a, b, .045, .42, .45, "aluminio", "inox_pulido", t, lado=pol(1, k), electrico=True); F += c; M += s
        F += [barra("q", a, pol(.27, k + g, L - .02), .015, "acero_estructura", 8) for g in (-18, 0, 18)] + orejas(a + Z * .06, t, -Z, .06, .06, .012, .05, "acero_estructura"); M += orejas(pol(T.rc + .02, k, T.zg + .32), t, pol(1, k), .06, .08, .012, .05, "inconel")
    M += [calco_t(T, "hollin_1", 20, .3, .55, e), calco_t(T, "hollin_0", 170, .28, .5, e), calco_t(T, "serie_4", 215, 1.25, .13, e), calco_t(T, "no_tocar", 60, 1.25, .1, e), calco_t(T, "quemadura_0", 5, 1.75, .5, .009), calco_t(T, "fragil", 300, 1.25, .12, e)]
    return cerrar(id, F, M, zp)

def motor_brasa():
    id = "motor_brasa"; D, L = medidas(id); T = Tobera(.72, .0465, .86, .085, .075, .13, an=40, ae=7); zp = 1.235; zi = T.zi; zx = .5; F, M = Grupo(), Grupo(); e = .0035
    M += [T.interior([(.03, "hollin"), (zx, "niobio"), (.8, "tobera_negra"), (9, "ablativo_quemado")], 72)] + T.inyector(tipo="aguja")
    M += [torno("e1", T.ext(0, .27, e), "niobio", 72), torno("e2", T.ext(.27, zx, e, .004), "titanio_quemado", 72)] + brida_iny(T.r(zx) + .002, zx + .004, .022, .02, 24, .0045, "titanio", lados=64) + [torno("c", T.ext(zx, T.zg - .05, .014, .024), "inconel", 48), torno("k", T.ext(T.zg - .05, zi, .024, .022), "inox_usado", 40)]
    M += [aro(T.r(z) + e, z, w, .016, "titanio", 72, te=True) for z, w in ((.012, .013), (.14, .009), (.27, .011), (.39, .009))] + [cordon((0, 0, z), Z, T.r(z) + .023, "titanio_quemado", 40, .03) for z in (.86, .95)]
    # intercambiador de helio: serpentin alrededor de la garganta
    f = lambda z: T.r(z) + .024 + .009; M += [serpentin(f, .575, .72, 6, .0085, "titanio", 8, 22)]; M += linea([pol(f(.575), 0, .575), pol(.2, 0, .575), pol(.225, 0, .7), pol(.225, 8, 1.12)], .0085, "titanio") + linea([pol(f(.72), 0, .72), pol(.15, -8, .73), pol(.17, -20, .86), pol(.16, -22, 1.1)], .0085, "titanio")
    for k in (30, 150, 270): M += [viga("g", pol(f(.565) + .010, k, .565), pol(f(.73) + .010, k, .73), .014, .005, "acero_oscuro"), bloque(pol(f(.565), k, .562), (.024, .012, .006), "acero_oscuro", pol(1, k)), bloque(pol(f(.735), k, .735), (.024, .012, .006), "acero_oscuro", pol(1, k))]
    # inyector, domo y aguja central
    M += brida_iny(T.rc + .02, zi + .005, .034, .036, 20, .0055, raros=(4,)) + [colector(T.rc + .045, zi - .045, .016, .02, 180, "inox_usado", 40, 10), torno("d", [(.105, zi + .02), (.1, zi + .045), (.07, zi + .06), (.045, zi + .065), (.045, zi + .1), (.055, zi + .102), (.055, zi + .112), (0, zi + .112)], "aluminio", 40), tornillos((0, 0, zi + .058), Z, .058, 10, .004)]
    fz, m = cardan((0, 0, zp), .1, arriba=.055, abajo=zp - zi - .112); F += fz + bastidor(zp + .055, .04, L, .15, .011, n=3, w=.045, h=.025, tor=16, tr=.0055); M += m
    # valvulas principales a cada lado
    for k, mm in ((0, "aluminio"), (180, "imprimacion")):
        q = entrada(F, M, pol(.235, k)[:2], zp, L, .026, .055, baja=.07, n=8); w = [q, pol(.235, k, zi - .045 + (.07 if k == 0 else 0)), pol(.08 if k == 0 else .13, k, zi - .045 + (.075 if k == 0 else 0))]; M += cano(w, .025, "inox_usado", 12, 1.5) + valvula(pol(.235, k, zi + .055), Z, .023, pol(1, k + 78), mm, la=.085, n=6)
    for k in (80, 170):
        a, c = pol(.21, k, L - .035), pol(T.rc + .06, k, .93); t = pol(1, k + 90); u, v = actuador(a, c, .024, .5, .4, "aluminio", "inox_pulido", t, lado=pol(1, k), electrico=True); F += u; M += v
        F += [barra("q", a, pol(.15, k + g, L - .012), .009, "acero_estructura", 8) for g in (-20, 20)]; M += orejas(pol(T.rc + .02, k, .93), t, pol(1, k), .034, .042, .007, .03, "inconel")
    M += caja_e(pol(T.rc + .052, 225, .99), (.085, .1, .04), "aluminio_negro", pol(1, 315), pol(1, 225), 3) + mazo([pol(.14, 240, 1.0), pol(.19, 275, 1.03), pol(.2, 320, 1.1), pol(.25, 345, 1.09)], .004, 3) + mazo([pol(.14, 212, 1.0), pol(.17, 200, 1.05), pol(.23, 192, 1.11)], .004, 3)
    M += rodeo(T.rc + .05, (40, .95), (130, 1.02), .985, .004, "cobre", T.rc + .02) + rodeo(T.rc + .06, (300, .92), (60, .92), .97, .004, "inox_pulido", T.rc + .02)
    for k, z in ((110, .98), (320, 1.0), (20, .9)): M += sensor(pol(T.rc + .02, k, z), pol(1, k), .005)
    M += [vendaje([pol(.235, 0, 1.0), pol(.235, 0, 1.055)], 0, 1, .026, "cinta_plata"), calco_t(T, "hollin_1", 60, .09, .16, e), calco_t(T, "hollin_0", 200, .08, .15, e), calco_t(T, "serie_4", 315, .33, .034, e), calco_cil("placa_motor", T.rc + .023, gr(130), .96, .045), calco_t(T, "rasponazo_1", 100, .2, .08, e)] + tarjeta(pol(.15, 150, .5), .022, "plastico_rojo", pol(1, 150))
    return cerrar(id, F, M, zp)

def _cabezal_ascua(F, M, z0, L):
    """Dos bombas con motor electrico aletado montadas sobre la camara. z0 = plano del inyector."""
    k = (L - z0) / .385; H = lambda h: z0 + h * k; P = lambda x, y, h: Vector((x * k, y * k, H(h))); zp = H(.332)
    M += brida_iny(.055 * k, H(.003), .024 * k, .026 * k, 16, .0032 * k, raros=(2,)) + [torno("d", [(.05 * k, H(.016)), (.046 * k, H(.028)), (.026 * k, H(.04)), (.017 * k, H(.043)), (.017 * k, H(.058)), (0, H(.058))], "inconel", 32)]
    c = [(.128 * math.cos(gr(a)) if abs(math.cos(gr(a))) > .3 else .128 * math.cos(gr(a)), .062 * math.sin(gr(a))) for a in range(0, 360, 12)]
    M += [poner(placa("p", [(x * k, y * k) for x, y in c], .007 * k, "aluminio_negro", "XY", .0012 * k, [[(.03 * k * math.cos(gr(a)), .03 * k * math.sin(gr(a))) for a in range(0, 360, 20)]]), Matrix.Translation((0, 0, H(z)))) for z in (.072, .286)]
    for x in (-1, 1):
        cx = .066 * x; b = Vector((cx * k, 0, 0))
        for y in (-1, 1): M += [barra("t", P(.055 * x * .75, .055 * y * .75, .014), P(.062 * x * .8, .052 * y, .07), .004 * k, "inox_usado", 8), barra("t", P(.012 * x, .05 * y, .076), P(.012 * x, .05 * y, .284), .0035 * k, "inox_usado", 8)]
        # bomba
        M += [tp(P(cx, 0, .045), Z, [(0, 0), (.017 * k, 0), (.02 * k, .012 * k), (.036 * k, .024 * k), (.044 * k, .034 * k), (.044 * k, .056 * k), (.05 * k, .058 * k), (.05 * k, .066 * k), (0, .066 * k)], "aluminio" if x > 0 else "inconel", 28), tornillos(P(cx, 0, .111), -Z, .046 * k, 12, .0028 * k)]
        v = voluta(P(cx, 0, .09), Z, .034 * k, .007 * k, .014 * k, "aluminio" if x > 0 else "inconel", sale=(100 if x > 0 else -80), sal=.02 * k, n=18, lados=10); M += v
        # motor electrico: carcasa con aletas longitudinales y tapas
        M += [tp(P(cx, 0, .112), Z, [(.04 * k, 0), (.051 * k, 0), (.051 * k, .012 * k), (.047 * k, .014 * k), (.047 * k, .146 * k), (.051 * k, .148 * k), (.051 * k, .16 * k), (.046 * k, .166 * k), (.02 * k, .169 * k), (0, .169 * k)], ["aluminio_cepillado"] * 3 + ["aluminio_negro"] + ["aluminio_cepillado"] * 5, 32), tornillos(P(cx, 0, .278), Z, .045 * k, 8, .0028 * k)]
        M.append(poner(nervios(26, [(.046 * k, .128 * k), (.0565 * k, .130 * k), (.0565 * k, .256 * k), (.046 * k, .258 * k)], .0016 * k, "aluminio_negro"), Matrix.Translation((cx * k, 0, z0))))
        # caja de bornes y tres cables de fase naranjas
        M += [bloque(P(cx, -.062, .235), (.042 * k, .018 * k, .032 * k), "aluminio_cepillado", b=.002 * k)]
        for i in (-1, 0, 1): M += [cil(P(cx + .012 * i, -.07, .235), (0, -1, 0), .0058 * k, .009 * k, "laton", 8)] + cable([P(cx + .012 * i, -.078, .235), P(cx + .012 * i, -.096, .245), P(cx + .011 * i, -.103, .29), P(cx * .9 + .010 * i, -.102, .33), P(cx * .9 + .010 * i, -.1, .366)], .0052 * k, "plastico_naranja", 10)
        M += precinto([P(cx * .92, -.103, .29), P(cx * .9, -.102, .33)], .5, .0175 * k, "plastico_negro"); F += [bloque(P(cx * .9, -.1, .374), (.046 * k, .024 * k, .022 * k), "aluminio_negro", b=.002 * k)]
        # alimentacion de baja presion
        y = .098 * x; q = entrada(F, M, (P(cx * .55, y, 0).x, P(cx * .55, y, 0).y), zp, L, .0155 * k, .026 * k, baja=.03 * k, sube=.02 * k, n=6); M += cano([q, P(cx * .55, y, .06), P(cx, y * .6, .036), P(cx, 0, .036), P(cx, 0, .05)], .0155 * k, "inox_pulido", 12, 1.6)
        if x > 0: M += cano([v.p, v.p + v.d * .012 * k, P(.02, .075, .075), P(.0, .03, .056), P(0, 0, .056)], .0105 * k, "inconel", 10, 1.5, bri="a", n=6) + valvula(P(.036, .078, .08), Vector((-1, .15, -.1)), .009 * k, (0, .4, 1), "aluminio", la=.034 * k, bri=False)
        else: M.p = v.p; M.d = v.d
    f, m = cardan((0, 0, zp), .05 * k, arriba=.032 * k, abajo=zp - H(.29)); F += f + [cil((0, 0, L), -Z, .062 * k, .009 * k, "aluminio_negro", 32, .001), tornillos((0, 0, L - .009 * k), -Z, .055 * k, 12, .0028 * k)]; M += m
    F.append(poner(placa("tr", [(-.12 * k, -.115 * k), (.12 * k, -.115 * k), (.12 * k, -.085 * k), (.05 * k, 0), (.085 * k, .115 * k), (-.085 * k, .115 * k), (-.05 * k, 0), (-.12 * k, -.085 * k)], .008 * k, "aluminio_negro", "XY", .0015 * k), Matrix.Translation((0, 0, L - .004 * k))))
    M += caja_e(P(0, .058, .2), (.03 * k, .06 * k, .014 * k), "aluminio_cepillado", (0, 0, 1), (0, 1, 0), 2) + mazo([P(.0, .066, .165), P(.03, .075, .14), P(.05, .072, .1), P(.055, .06, .03), P(.05, .035, -.05)], .0022 * k, 3, ("plastico_negro", "plastico_negro", "plastico_naranja"))
    M += [calco("alto_voltaje", P(cx * k * 0 + .066 * s_, -.0715, .213), (0, -1, 0), .02 * k) for s_ in (1,)] + [calco("placa_motor", P(-.066, -.0575, .165), (0, -1, 0), .024 * k)]
    return zp, k, H, P

def motor_ascua():
    id = "motor_ascua"; D, L = medidas(id); T = Tobera(.17, .0245, .185, .05, .05, .1, an=32); F, M = Grupo(), Grupo(); e = .006
    M += [T.interior([(.012, "hollin"), (.08, "tobera_canales"), (.16, "tobera_negra"), (.21, "hollin"), (9, "tobera_cobre")], 48, 3)] + T.inyector()
    M += [uvk(torno("c", T.ext(0, .03, e * .7, e), "titanio_quemado", 48), 3), uvk(torno("c1", T.ext(.03, T.zg - .02, e, .007), "tobera_canales", 48), 3), torno("c2", T.ext(T.zg - .02, T.zi, .009, .007), "inconel", 40)]
    zp, k, H, P = _cabezal_ascua(F, M, T.zi, L)
    M += [colector(T.r(.036) + .011, .036, .0075, .011, 180, "inconel", 40, 10), torno("lb", [(T.re, 0), (T.re + .009, 0), (T.re + .009, .009), (T.re + .004, .011)], "inox_usado", 48), aro(T.r(.09) + e, .09, .003, .006, "inconel", 48), aro(T.r(.135) + e, .135, .003, .006, "inconel", 48)]
    c = cano([M.p, M.p + M.d * .014, P(-.05, -.085, .06), P(-.1, -.05, -.02), pol(T.r(.12) + .032, 200, .13), pol(T.r(.036) + .02, 183, .06), pol(T.r(.036) + .014, 180, .036)], .0095 * k, "inox_usado", 10, 1.8, bri="a", n=6); M += c + abraz(c.Q, .55, .0095 * k) + [vendaje(c.Q, .62, .8, .0095 * k, "cinta_plata")]
    M += rodeo(.066, (60, .3), (150, .26), .28, .0022, "cobre", .055) + rodeo(.07, (250, .3), (330, .25), .27, .0022, "inox_pulido", .055)
    for q, z in ((20, .29), (110, .3), (300, .26)): M += sensor(pol(.057, q, z), pol(1, q), .0032)
    M += [calco_t(T, "hollin_1", 60, .035, .06, e), calco_t(T, "hollin_0", 250, .03, .055, e), calco_t(T, "serie_4", 330, .075, .013, e), calco_t(T, "caliente", 90, .08, .018, e)] + tarjeta(P(.128, 0, .07), .012, "plastico_rojo")
    return cerrar(id, F, M, zp)

def motor_ascua_v():
    id = "motor_ascua_v"; D, L = medidas(id); T = Tobera(.92, .03, 1.12, .056, .05, .1, an=42, ae=8, n=26); F, M = Grupo(), Grupo(); e = .003; zx = .93
    M += [T.interior([(.025, "hollin"), (zx, "titanio"), (1.08, "tobera_negra"), (1.15, "hollin"), (9, "tobera_cobre")], 80)] + T.inyector()
    M += [torno("e1", T.ext(0, .3, e), "titanio", 80), torno("e2", T.ext(.3, .62, e), "titanio", 80), torno("e3", T.ext(.62, zx, e, .004), "titanio_quemado", 80), uvk(torno("c1", T.ext(zx, T.zg - .02, .007, .009), "tobera_canales", 48), 3), torno("c2", T.ext(T.zg - .02, T.zi, .01, .008), "inconel", 40)]
    M += [aro(T.r(z) + e, z, w, h, "inox_usado", 80, te=True) for z, w, h in ((.012, .014, .022), (.15, .008, .014), (.3, .01, .016), (.46, .008, .014), (.62, .01, .016), (.78, .008, .014))] + brida_iny(T.r(zx) + .003, zx, .018, .014, 24, .0036, lados=56) + [tubo("cv", por_pared(T, 60 * i + 10, .025, zx - .03, e, 9), .0022, "titanio_quemado", 4) for i in range(6)]
    zp, k, H, P = _cabezal_ascua(F, M, T.zi, L)
    M += [colector(T.r(zx + .035) + .018, zx + .035, .009, .013, 180, "inconel", 40, 10)]
    c = cano([M.p, M.p + M.d * .014, P(-.05, -.085, .05), P(-.098, -.05, -.03), pol(.105, 195, 1.06), pol(T.r(zx + .035) + .022, 182, zx + .06), pol(T.r(zx + .035) + .018, 180, zx + .035)], .0095 * k, "inox_usado", 10, 1.8, bri="a", n=6); M += c + abraz(c.Q, .5, .0095 * k)
    M += rodeo(.075, (60, 1.24), (150, 1.2), 1.22, .0025, "cobre", .06) + rodeo(.08, (250, 1.24), (330, 1.18), 1.2, .0025, "inox_pulido", .06)
    for q, z in ((20, 1.23), (110, 1.24), (300, 1.2)): M += sensor(pol(.063, q, z), pol(1, q), .0034)
    M += [calco_t(T, "hollin_1", 60, .1, .19, e), calco_t(T, "hollin_0", 250, .09, .17, e), calco_t(T, "serie_4", 330, .38, .045, e), calco_t(T, "fragil", 75, .38, .05, e), calco_t(T, "quemadura_1", 180, .74, .16, e), calco_t(T, "rasponazo_2", 20, .24, .1, e)]
    return cerrar(id, F, M, zp)

def motor_coloso():
    id = "motor_coloso"; D, L = medidas(id); T = Tobera(3.66, .4575, 3.72, .52, .5, .42, an=30, ae=9, n=24); zp = 5.34; zi = T.zi; zx = z_de(T, 1.43); F, M = Grupo(), Grupo(); e = .035
    M += [T.interior([(.12, "hollin"), (zx, "tobera_negra"), (zx + .9, "tobera_canales"), (T.zg - .35, "tobera_negra"), (T.zg + .4, "hollin"), (9, "tobera_cobre")], 80)] + T.inyector(lados=40)
    # extension de doble pared: tejuelas por dentro, omegas por fuera
    M += [torno("x", T.ext(0, zx - .05, e), "inconel", 96)] + [aro(T.r(z) + e, z, .045 if i else .06, .06 if i else .1, "inox_usado" if i != 4 else "imprimacion", 96, inc=-.25) for i, z in enumerate((.05, .2, .35, .5, .65, .8, .95, 1.08))]
    for i in range(1, 7): z = zx * i / 7; r = T.r(z); M.append(torno("tj", [(r - .001, z + .02), (r - .012, z), (r + .004, z - .004)][::1], "acero_oscuro", 72))
    # pared de tubos con zunchos
    pt = ralear(T.ext(zx, T.zg - .1, .002), 2); M += [pared_tubos(pt, 132, "inox_usado", .7, 3), pared_tubos(ralear(T.ext(T.zg - .1, zi - .02, .002), 2), 75, "inconel", .6, 3)]
    zz = [1.62, 1.86, 2.1, 2.34, 2.57, 2.79, 3.0, 3.2, 3.38]; M += [aro(T.r(z) + .02, z, .035, .05, "inconel" if i != 5 else "titanio", 64, inc=-(T.r(z - .05) - T.r(z + .05)) * 10 * .9) for i, z in enumerate(zz)] + [aro(T.r(z) + .03, z, .045, .075, "inconel", 64) for z in (3.62, 3.82, 4.06, 4.3)]
    # colector del escape de turbina envolviendo la campana
    R = T.r(zx) + .11; M += [colector(R, zx + .04, .085, .2, 0, "inconel", 72, 14), torno("fa", [(T.r(zx) + e + .01, zx - .16), (T.r(zx) + .11, zx - .15), (R + .02, zx - .06)], "inconel", 96), torno("fb", [(R, zx + .11), (T.r(zx + .2) + .03, zx + .2)], "inconel", 96)] + brida_iny(T.r(zx - .16) + .02, zx - .17, .075, .06, 72, .011, lados=96, raros=(8, 9))
    for k in range(0, 360, 20): M.append(poner(placa("cr", [(T.r(zx + .34) + .02, zx + .34), (R + .02, zx + .13), (T.r(zx + .12) + .02, zx + .12)], .016, "inconel", "XZ"), Matrix.Rotation(gr(k + 10), 4, "Z")))
    # inyector, colector de RP-1 y domo de LOX
    M += [torno("cj", [(.6, zi - .2), (.63, zi - .17), (.63, zi - .02)], "inox_usado", 64), colector(.68, zi - .13, .1, m="inox_usado", lados=56)] + brida_iny(.6, zi + .06, .15, .17, 44, .02, "inox_usado", raros=(2, 3, 19, 30), lados=64)
    M += [torno("do", [(.7, zi + .14), (.68, zi + .2), (.63, zi + .3), (.52, zi + .4), (.36, zi + .46), (.27, zi + .48), (.27, zi + .5), (0, zi + .5)], ["aluminio"] * 5 + ["inox_usado"] * 2, 64), nervios(12, [(.26, zi + .5), (.52, zi + .44), (.67, zi + .3), (.69, zi + .2), (.6, zi + .22), (.3, zi + .4)], .028, "aluminio", 15, .004)]
    f, m = cardan((0, 0, zp), .46, arriba=.2, abajo=zp - zi - .5, n=12); F += f + [cil((0, 0, zp + .2), Z, .3, .05, "inox_usado", 40, .008)] + bastidor(zp + .22, .22, L, .62, .05, r"acero_estructura", 4, 24, .16, .09, tor=32, tr=.018); M += m
    # ---- turbobomba: LOX arriba, RP-1 al medio, turbina abajo
    bx = 1.24; zb = 3.42; B = lambda z, y=0, x=0: Vector((bx + x, y, zb + z))
    M.append(tp(B(0), Z, [(.24, -.04), (.3, -.03), (.36, .02), (.4, .1), (.42, .2), (.42, .38), (.36, .42), (.26, .45), (.25, .6), (.36, .64), (.39, .68), (.39, .98), (.33, 1.02), (.3, 1.06), (.3, 1.1), (.38, 1.14), (.4, 1.18), (.4, 1.42), (.35, 1.5), (.27, 1.55), (.25, 1.6), (.25, 1.76)],
                ["inconel"] * 6 + ["inox_usado"] * 3 + ["aluminio"] * 12, 40))
    M += [colector(.42, zb + .3, .09, .14, -100, "inconel", 40, 12, (bx, 0)), poner(nervios(14, [(.24, .42), (.38, .42), (.35, .66), (.24, .66)], .02, "inox_usado"), Matrix.Translation(B(0)))]
    for z, r, w, n in ((.4, .36, .07, 28), (.66, .36, .05, 24), (1.08, .3, .11, 24), (1.52, .3, .06, 20), (1.74, .25, .06, 20)): M += brida(B(z), Z, r, n, "inox_usado" if n != 24 else "aluminio", R=r + w, e=.022, lados=36, raros=(3, 11))
    vf = voluta(B(.83), Z, .3, .07, .125, "aluminio", sale=135, sal=.14, n=26, lados=14); vl = voluta(B(1.3), Z, .31, .075, .14, "aluminio", sale=140, sal=.12, n=26, lados=14); M += vf + vl
    # salidas gemelas: dos lineas de LOX al domo y dos de RP-1 al colector, cada una con su valvula
    zl = zi + .27; q = [vl.p, vl.p + vl.d * .2, Vector((.62, .86, zl)), pol(.95, 98, zl), pol(.6, 98, zl)]; M += cano(q, .135, "inox_usado", 18, 1.25, 4, bri="a", n=14); M += valvula(q[2].lerp(q[1], .32), q[2] - q[1], .128, (.2, .5, 1), "aluminio", la=.42, n=14)
    q = [B(1.3, -.36), B(1.3, -.5, -.08), Vector((.7, -.9, zl)), pol(.95, -98, zl), pol(.6, -98, zl)]; M += cano(q, .135, "inox_usado", 18, 1.25, 4, n=14); M += valvula(q[2].lerp(q[1], .35), q[2] - q[1], .128, (.2, -.5, 1), "aluminio", la=.42, n=14)
    q = [vf.p, vf.p + vf.d * .12, pol(.98, 62, zi - .3), pol(.9, 66, zi - .13), pol(.68, 66, zi - .13)]; M += cano(q, .11, "inox_usado", 16, 1.2, 4, bri="a", n=12); M += valvula(pol(.98, 62, zi - .3).lerp(q[1], .4), q[2] - q[1], .1, (.6, .8, -.3), "imprimacion", la=.34, n=12)
    q = [B(.83, -.34), B(.83, -.5, -.05), pol(1.0, -62, zi - .3), pol(.9, -66, zi - .13), pol(.68, -66, zi - .13)]; M += cano(q, .11, "inox_usado", 16, 1.2, 4, n=12); M += valvula(q[2].lerp(q[1], .4), q[2] - q[1], .1, (.6, -.8, -.3), "aluminio", la=.34, n=12)
    # generador de gas (esferico) y su linea
    g = Vector((.98, -.74, 3.72)); M += [bola(g, .17, "inconel", 28), tp(g, (-.1, -.55, .8), [(.15, .06), (.19, .1), (.19, .15), (.12, .17), (.1, .26), (0, .27)], "inox_usado", 24), tornillos(g + Vector((-.1, -.55, .8)).normalized() * .15, (-.1, -.55, .8), .17, 14, .012)] + cano([g, g + Vector((.12, .0, -.14)), Vector((bx - .06, -.62, zb + .3)), Vector((bx - .06, -.48, zb + .3))], .1, "titanio_quemado", 16, 1.2)
    M += linea([g + Vector((-.05, -.13, .2)), g + Vector((-.06, -.2, .5)), B(1.2, -.62), B(1.25, -.42)], .034, "inox_pulido", 10) + linea([g + Vector((.08, -.12, .16)), g + Vector((.16, -.16, .3)), B(.75, -.6), B(.8, -.42)], .034, "inox_usado", 10); M += valvula(g + Vector((-.055, -.19, .42)), Z, .032, (-1, -.6, 0), "aluminio", la=.16, bri=False)
    # escape: intercambiador de calor corrugado y codo al colector
    q = [B(-.02), Vector((bx + .01, 0, 3.2)), Vector((bx + .04, 0, 2.95)), Vector((1.43, 0, 2.2)), Vector((R + .1, 0, 1.75)), Vector((R + .11, 0, zx + .1))]; Q, _ = redondo(q, .5, 5); M += [barrido(Q, [(.25, .25)] * (len(Q) - 3) + [(.22, .25), (.2, .27), (.19, .28)], "inconel", lambda p: X, 28)] + brida(B(-.06), Z, .25, 24, R=.33, e=.02, lados=36)
    a, d = Vector((bx + .05, 0, 2.93)), Vector((.39, 0, -.73)).normalized(); M += [tp(a, d, [(.25, 0), (.31, .02), (.31, .06)] + [(r, .09 + .055 * i + dz) for i in range(9) for r, dz in ((.325, 0), (.325, .024), (.305, .03), (.305, .05))] + [(.31, .6), (.31, .64), (.25, .66)], "inox_usado", 32, 30)]
    M += fuelle_en(B(-.1), -Z, .262, .16, 4, 28) + [tp(Q[-6], (Q[-5] - Q[-6]), [(.262, 0), (.262, .2)], "mli_plata", 24)] + linea([a + d * .1 + Vector((.1, .3, 0)), Vector((1.6, .52, 3.2)), B(.9, .62, .25), B(1.6, .55, .1), Vector((bx - .1, .42, 5.02))], .04, "inox_pulido", 10) + linea([a + d * .56 + Vector((.1, .3, 0)), Vector((1.7, .55, 2.7)), B(.4, .72, .2), B(1.5, .66, .0), Vector((bx - .2, .52, 5.02))], .04, "inox_usado", 10)
    # entradas: una de LOX al centro de la bomba y dos de RP-1 a los lados
    entrada(F, M, (bx, 0), zp, L, .25, .16, baja=zp - zb - 1.78, sube=.14, n=20)
    for y in (-1, 1): q = entrada(F, M, (bx + .16, y * .66), zp, L, .15, .15, baja=.2, sube=.12, n=14); M += cano([q, Vector((bx + .16, y * .66, zb + 1.02)), B(.83, y * .5, .05), B(.83, y * .3, 0)], .145, "aluminio", 18, 1.3, n=14)
    # actuadores hidraulicos sobre sus brazos
    for k in (135, 225):
        a, b = pol(1.28, k, L - .14), pol(1.12, k, 4.0); t = pol(1, k + 90); c, s = actuador(a, b, .1, .5, .4, "aluminio", "inox_pulido", t, lado=pol(1, k)); F += c; M += s
        F += [barra("q", a, pol(.66, k + g, L - .05), .04, "acero_estructura", 10) for g in (-18, 0, 18)] + orejas(a + Z * .13, t, -Z, .15, .13, .03, .12, "acero_estructura"); M += orejas(b - pol(.12, k), t, pol(1, k), .15, .12, .03, .12, "inox_usado")
        for zz_, rr in ((4.3, .62), (3.72, .56)): M += [barra("br", pol(1.0, k + g * .5, 4.0), pol(rr, k + g, zz_), .04, "inox_usado", 10) for g in (-14, 14)]
    # plomeria menor, mazos y caja de empalmes
    M += rodeo(.86, (120, zi - .25), (300, 4.05), 4.35, .022, "inox_pulido", .6, grapas=4, largo=True) + rodeo(.8, (165, 4.2), (30, 4.0), 4.12, .018, "cobre", .56, grapas=3) + rodeo(.92, (200, zi + .1), (275, zi - .1), zi - .02, .024, "inox_usado", .72) + rodeo(.78, (250, 3.9), (110, 3.95), 3.88, .016, "inox_pulido", .5, grapas=3) + rodeo(.84, (150, zi + .06), (215, 4.2), 4.46, .02, "laton", .66)
    M += caja_e(pol(.79, 180, 4.36), (.42, .5, .16), "pintura_gris", (0, 0, 1), pol(1, 180), 5) + mazo([pol(.86, 188, 4.1), pol(.9, 210, 3.9), pol(.95, 240, 4.0), pol(1.05, 285, 4.3), Vector((.75, -.9, 4.65)), Vector((.95, -.55, 4.95))], .016, 5, ("plastico_negro", "goma", "pintura_gris_osc"), atar=9) + mazo([pol(.86, 172, 4.1), pol(.88, 150, 3.96), pol(.92, 115, 4.1), pol(1.0, 80, 4.05), Vector((.8, .55, 3.95))], .014, 4, atar=7)
    for k, z in ((80, 4.38), (200, 4.5), (330, 4.42), (100, 3.98), (290, 4.2)): M += sensor(pol(T.r(z) + .03, k, z), pol(1, k), .02)
    for s_, z in ((1, 4.55), (-1, 4.55), (1, 3.75), (-1, 3.75)): M += [barra("so", Vector((bx - .3, s_ * .25, z)), pol(.55, s_ * 12, z + .02), .035, "inox_usado", 10)]
    M += [calco_t(T, "hollin_1", 25, .55, 1.0, e), calco_t(T, "hollin_0", 200, .5, .95, e), calco_t(T, "hollin_1", 310, .5, .9, e), calco_t(T, "serie_4", 60, .87, .17, e + .0), calco_t(T, "quemadura_0", 18, 1.02, .5, e), calco_cil("no_pisar", R + .14, gr(90), zx + .04, .16), calco("placa_motor", pol(.8725, 180, 4.36), pol(1, 180), .13, math.pi / 2), calco_t(T, "oxido_chorreado_1", 120, .7, .6, e)] + tarjeta(pol(1.13, 135, 3.95), .09, "plastico_rojo", pol(1, 135))
    return cerrar(id, F, M, zp)

def motor_boyero():
    id = "motor_boyero"; D, L = medidas(id); T = Tobera(1.49, .1434, 1.78, .21, .24, .2, an=34, ae=8, n=24); zp = 3.14; zi = T.zi; F, M = Grupo(), Grupo(); e = .016; zm = .93
    M += [T.interior([(.07, "hollin"), (.8, "tobera_canales"), (1.6, "tobera_negra"), (2.0, "hollin"), (9, "tobera_cobre")], 72)] + T.inyector()
    M += [torno("c0", T.ext(0, .16, e), "titanio_quemado", 72), torno("c1", T.ext(.16, zm, e), "inox_usado", 72), torno("c2", T.ext(zm, 1.45, .024, .03), "tobera_canales", 64), torno("c3", T.ext(1.45, zi - .02, .042, .045), "inconel", 56)]
    M += [aro(T.r(z) + e, z, w, h, m, 72, inc=-.3) for z, w, h, m in ((.03, .025, .06, "inox_usado"), (.16, .008, .02, "acero_oscuro"), (.33, .02, .03, "inox_usado"), (.52, .02, .03, "inox_usado"), (.7, .02, .03, "inox_usado"))] + [aro(T.r(z) + .024, z, .018, .026, "inconel", 64, inc=-.45) for z in (1.08, 1.2, 1.31, 1.41)] + [cordon((0, 0, z), Z, T.r(z) + .044, "titanio_quemado", 56, .02) for z in (1.62, 1.83, 2.05)]
    M += [colector(T.r(zm) + .065, zm, .05, .07, 28, "inox_usado", 64, 12), torno("fa", [(T.r(.84) + e, .84), (T.r(.84) + .05, .85), (T.r(zm) + .05, zm - .04)], "inox_usado", 64), torno("fb", [(T.r(zm) + .05, zm + .045), (T.r(1.02) + .03, 1.03)], "inox_usado", 64)]
    # cabezal de la camara: brida pesada y codo de gas caliente que baja de la turbina
    M += brida_iny(T.rc + .045, zi + .03, .075, .12, 30, .013, raros=(7, 8, 21)) + [torno("d", [(.275, zi + .09), (.262, zi + .14), (.21, zi + .2), (.165, zi + .23), (.155, zi + .27)], "inconel", 48)]
    bx = .515; zb = 1.42; B = lambda z, y=0, x=0: Vector((bx + x, y, zb + z)); q = [Vector((0, 0, zi + .22)), Vector((0, 0, zi + .47)), Vector((.2, 0, zi + .47)), B(1.27), ]
    M += cano(q, .15, "inconel", 24, 1.25, 7, ms="titanio_quemado") + brida((0, 0, zi + .27), Z, .152, 16, R=.215, e=.02, lados=36) + [vendaje(redondo(q, .19, 7)[0], .28, .62, .152, "mli_plata", 24)]
    # patas de empuje que rodean el codo hasta el cardan
    for k in (45, 135, 225, 315): M += [barra("pe", pol(.27, k, zi + .09), pol(.12, k, zp - .19), .026, "acero_estructura", 10), bloque(pol(.268, k, zi + .11), (.07, .07, .05), "acero_estructura", pol(1, k), b=.006)]
    M.append(cil((0, 0, zp - .215), Z, .165, .035, "acero_estructura", 36, .006)); f, m = cardan((0, 0, zp), .26, arriba=.17, abajo=.18, n=10); M += m; F += f + [cil((0, 0, zp + .165), Z, .16, .03, "inox_usado", 32, .004)] + bastidor(zp + .185, .12, L, .33, .026, w=.1, h=.06, tor=28, tr=.011)
    # turbobomba: prequemador arriba, turbina, bomba de LOX, bomba de RP-1 y etapa de refuerzo
    M.append(tp(B(0), Z, [(0, 0), (.07, 0), (.1, .02), (.115, .05), (.115, .12), (.095, .14), (.095, .17), (.15, .19), (.16, .22), (.16, .44), (.14, .47), (.11, .49), (.11, .56), (.17, .58), (.185, .62), (.185, .9), (.16, .93), (.13, .95), (.13, 1.0), (.2, 1.02), (.21, 1.06), (.21, 1.2), (.19, 1.24), (.175, 1.26), (.175, 1.46), (.15, 1.54), (.09, 1.58), (0, 1.58)],
                ["inox_usado"] * 6 + ["acero_oscuro"] + ["aluminio"] * 5 + ["inox_usado"] + ["aluminio"] * 5 + ["inox_usado"] + ["inconel"] * 8, 36))
    M += [colector(.205, zb + 1.13, .04, .05, 180, "inconel", 32, 10, (bx, 0))]
    for z, r, w, n in ((.155, .1, .035, 14), (.52, .12, .06, 20), (.975, .14, .07, 22), (1.24, .18, .045, 24), (1.47, .17, .045, 20)): M += brida(B(z), Z, r, n, R=r + w, e=.015, lados=32, raros=(5, 6))
    M += [cordon(B(1.36), Z, .175, "titanio_quemado", 32, .03), poner(nervios(12, [(.1, .5), (.165, .5), (.17, .6), (.1, .6)], .01, "inox_usado"), Matrix.Translation(B(0)))]
    vk = voluta(B(.09), Z, .085, .02, .035, "inox_usado", sale=60, sal=.06, n=20, lados=10); vf = voluta(B(.33), Z, .12, .035, .06, "aluminio", sale=95, sal=.08, n=22); vl = voluta(B(.76), Z, .135, .04, .075, "aluminio", sale=-95, sal=.08, n=24); M += vk + vf + vl
    # LOX: bomba -> prequemador (arriba) con valvula principal
    q = [vl.p, vl.p + vl.d * .1, B(1.0, -.36), B(1.72, -.24), B(1.72, 0), B(1.56)]; M += cano(q, .06, "inox_usado", 16, 1.35, bri="a", n=12) + valvula(B(1.25, -.315), q[3] - q[2], .056, (.4, -1, 0), "laton", la=.2, n=10)
    # RP-1: bomba -> colector de la campana, y refuerzo -> prequemador
    q = [vf.p, vf.p + vf.d * .06, pol(.5, 52, 1.55), pol(.5, 44, 1.32), pol(T.r(zm) + .13, 30, 1.08), pol(T.r(zm) + .08, 28, zm)]; c = cano(q, .052, "inox_usado", 16, 1.5, bri="a", n=10); M += c + valvula(pol(.5, 46, 1.38), q[3] - q[2], .048, pol(1, 75), "imprimacion", la=.18, n=10) + [vendaje(c.Q, .62, .78, .052, "cinta_plata")]
    M += cano([vk.p, vk.p + vk.d * .05, B(.4, .27, .05), B(1.2, .26, .06), B(1.42, .17, .02)], .024, "inox_pulido", 10, 2, bri="az", n=6) + valvula(B(.95, .262, .058), Z, .022, (.3, 1, 0), "aluminio", la=.1, n=6)
    # bombas de refuerzo y entradas
    zq = zp - .12; q = entrada(F, M, pol(.6, -62)[:2], zp, L, .1, .17, baja=.12, sube=.1, n=14); p = Vector((q.x, q.y, 0)); M += [tp(Vector((q.x, q.y, 2.68)), Z, [(.09, 0), (.13, .02), (.14, .05), (.14, .2), (.125, .23), (.1, .3), (.1, .34)], "aluminio", 28)] + brida((q.x, q.y, 2.72), Z, .135, 18, R=.17, e=.012, lados=28) + brida((q.x, q.y, 2.88), Z, .135, 18, R=.17, e=.012, lados=28) + cano([Vector((q.x, q.y, 2.69)), Vector((q.x, q.y, 2.3)), B(.76, -.3, -.02), B(.76, -.14)], .09, "inox_usado", 18, 1.4)
    q = entrada(F, M, pol(.58, 62)[:2], zp, L, .075, .15, baja=.12, sube=.1, n=12); M += [tp(Vector((q.x, q.y, 2.7)), Z, [(.07, 0), (.1, .02), (.105, .04), (.105, .16), (.09, .2), (.075, .26), (.075, .32)], "imprimacion", 24)] + brida((q.x, q.y, 2.74), Z, .1, 14, R=.13, e=.01) + cano([Vector((q.x, q.y, 2.71)), Vector((q.x, q.y, 1.95)), B(.36, .26, -.02), B(.33, .1)], .068, "inox_usado", 16, 1.4)
    # actuadores
    for k in (130, 230):
        a, b = pol(.62, k, L - .1), pol(.4, k, 2.12); t = pol(1, k + 90); c, s = actuador(a, b, .055, .44, .4, "aluminio", "inox_pulido", t, lado=pol(1, k)); F += c; M += s
        F += [barra("q", a, pol(.36, k + g, L - .03), .02, "acero_estructura", 8) for g in (-20, 0, 20)] + orejas(a + Z * .085, t, -Z, .08, .085, .016, .065, "acero_estructura"); M += orejas(pol(.25, k, 2.12), t, pol(1, k), .09, .15, .016, .065, "inox_usado")
    # ampollas de encendido, lineas, mazos
    for i, z in enumerate((2.42, 2.55)): c = pol(.3, 160 + 12 * i, z); M += [cil(c - pol(.09, 250), pol(1, 250), .024, .18, ("inox_pulido", "laton")[i], 14, .008)] + abraz(c, pol(1, 250), .024, "inox_usado", (0, 0, -1))
    M += rodeo(.33, (150, 1.95), (320, 2.05), 1.9, .011, "inox_pulido", .25, grapas=3) + rodeo(.36, (110, 2.1), (20, 2.0), 2.0, .009, "cobre", .25) + rodeo(.4, (260, 2.15), (100, 1.85), 1.75, .011, "inox_usado", .22, largo=True, grapas=4) + rodeo(.31, (200, 1.9), (250, 2.18), 2.08, .008, "laton", .25)
    M += caja_e(pol(.31, 180, 2.0), (.2, .24, .08), "pintura_gris_osc", (0, 0, 1), pol(1, 180), 4) + mazo([pol(.34, 184, 1.86), pol(.38, 205, 1.75), pol(.42, 245, 1.8), pol(.5, 285, 2.0), pol(.52, 300, 2.25)], .009, 4, ("plastico_negro", "goma"), atar=6) + mazo([pol(.34, 176, 1.86), pol(.36, 150, 1.78), pol(.42, 105, 1.75), pol(.5, 65, 1.7), pol(.56, 48, 1.62)], .008, 4, atar=6)
    for k, z in ((95, 2.12), (215, 2.1), (280, 1.86), (340, 1.7)): M += sensor(pol(T.r(z) + .043, k, z), pol(1, k), .012)
    for z in (1.98, 2.17): M += [bloque(((bx + .2) / 2 - .02, s_ * .09, z), (.2, .02, .07), "inox_usado", b=.004) for s_ in (-1, 1)]
    M += [calco_t(T, "hollin_1", 40, .27, .5, e), calco_t(T, "hollin_0", 170, .25, .46, e), calco_t(T, "hollin_0", 290, .24, .4, e), calco_t(T, "serie_4", 210, .61, .09, e), calco_t(T, "cuidado_caliente", 330, .61, .09, e), calco_cil("placa_motor", T.rc + .046, gr(140), 2.12, .07), calco_t(T, "oxido_chorreado_0", 100, .78, .26, e)] + tarjeta(pol(.5, 46, 1.27), .05, "plastico_rojo", pol(1, 46))
    return cerrar(id, F, M, zp)

def motor_gemelo():
    id = "motor_gemelo"; D, L = medidas(id); T = Tobera(1.45, .1208, 1.7, .185, .22, .2, an=35, ae=8, n=22); zp = 2.56; zi = T.zi; xc = .775; F, M = Grupo(), Grupo(); e = .015; zm = .86
    # ---- una camara (local: +X = hacia afuera del motor), montada en su cardan de fuelle
    M += [T.interior([(.07, "hollin"), (.75, "tobera_canales"), (1.5, "tobera_negra"), (1.9, "hollin"), (9, "tobera_cobre")], 64)] + T.inyector()
    M += [torno("c0", T.ext(0, .14, e), "titanio_quemado", 64), torno("c1", T.ext(.14, zm, e), "inox_usado", 64), torno("c2", T.ext(zm, 1.4, .022, .028), "tobera_canales", 56), torno("c3", T.ext(1.4, zi - .02, .038, .04), "inconel", 48)]
    M += [aro(T.r(z) + e, z, w, h, m, 64, inc=-.3) for z, w, h, m in ((.03, .024, .06, "inox_usado"), (.14, .008, .02, "acero_oscuro"), (.31, .02, .03, "inox_usado"), (.48, .02, .03, "inox_usado"), (.65, .02, .03, "inox_usado"))] + [aro(T.r(z) + .022, z, .017, .025, "inconel", 56, inc=-.45) for z in (1.0, 1.13, 1.25, 1.36)]
    M += [colector(T.r(zm) + .06, zm, .042, .06, 90, "inox_usado", 56, 12), torno("fa", [(T.r(.78) + e, .78), (T.r(.78) + .045, .79), (T.r(zm) + .045, zm - .035)], "inox_usado", 56), torno("fb", [(T.r(zm) + .045, zm + .04), (T.r(.94) + .028, .95)], "inox_usado", 56)]
    M += brida_iny(T.rc + .04, zi + .025, .07, .11, 28, .012, raros=(4, 5)) + [torno("d", [(.25, zi + .08), (.24, zi + .13), (.2, zi + .19), (.15, zi + .23), (.15, zi + .3)], "inconel", 44)] + brida((0, 0, zi + .29), Z, .15, 18, R=.2, e=.016, lados=32) + [tp((0, 0, zi + .3), Z, [(.142, 0), (.142, zp + .06 - zi - .3)], "inox_pulido", 28)]
    # anillo de cardan alrededor del fuelle: dos brazos moviles sobre Y
    M += [torno("ac", [(.225, zp - .045), (.275, zp - .045), (.285, zp - .035), (.285, zp + .035), (.275, zp + .045), (.225, zp + .045), (.225, zp - .045)], "acero_estructura", 48, suave=30)]
    for y in (-1, 1): M += [viga("br", (0, y * .3, zi + .06), (0, y * .3, zp + .035), .1, .035, "acero_estructura", .005), bloque((0, y * .27, zi + .07), (.12, .09, .05), "acero_estructura", b=.005), cil((0, y * .21, zp), (0, y, 0), .035, .13, "inox_pulido", 18), hexa((0, y * .335, zp), (0, y, 0), .042, .02, "acero_oscuro")]
    # refrigeracion: linea de RP-1 con fuelle propio
    q = [Vector((-.06, .47, zp + .05)), Vector((-.06, .47, 1.75)), Vector((.0, .52, 1.3)), Vector((.0, T.r(zm) + .15, 1.05)), Vector((0, T.r(zm) + .07, zm))]; c = cano(q, .042, "inox_usado", 14, 1.5); M += c + valvula((-.06, .47, 2.1), Z, .04, (-.5, 1, 0), "imprimacion", la=.15, n=8) + [vendaje(c.Q, .5, .62, .042, "cinta_plata")]
    for k in (48, -48): t = pol(1, k + 90); b = pol(.37, k, 1.86); M += orejas(pol(.22, k, 1.86), t, pol(1, k), .08, .15, .014, .06, "inox_usado"); M += actuador(pol(.5, k, 3.32), b, .05, .5, .38, pas=t, lado=pol(1, k))[1]
    M += rodeo(.28, (150, 1.78), (290, 1.95), 1.86, .01, "inox_pulido", .22, grapas=3) + rodeo(.3, (20, 1.98), (75, 1.75), 1.9, .008, "cobre", .22) + rodeo(.33, (200, 2.02), (100, 1.7), 1.72, .009, "inox_usado", .2) + mazo([pol(.26, 170, 2.0), pol(.3, 195, 1.86), pol(.32, 230, 1.8), pol(.3, 268, 1.92), pol(.26, 280, 2.1)], .007, 4) + caja_e(pol(.265, 175, 1.9), (.12, .16, .05), "aluminio_negro", (0, 0, 1), pol(1, 175), 3)
    for k, z in ((10, 1.96), (120, 1.98), (245, 1.72)): M += sensor(pol(T.r(z) + .038, k, z), pol(1, k), .011)
    M += [calco_t(T, "hollin_1", 20, .25, .46, e), calco_t(T, "hollin_0", 160, .24, .44, e), calco_t(T, "serie_4", 0, .56, .08, e), calco_t(T, "cuidado_caliente", 270, .56, .08, e), calco_t(T, "quemadura_0", 215, .4, .35, e), calco_cil("inspeccion", T.rc + .041, gr(330), 1.97, .05)]
    # ---- parte fija: codos de gas caliente, turbobomba central, bombas de refuerzo y bastidor
    B = lambda z, x=0, y=0: Vector((x, y, z)); zh = 3.0
    for x in (-1, 1):
        c = Vector((xc * x, 0, 0)); F += cano([B(zh, .2 * x), B(zh, xc * x), B(zp + .1, xc * x)], .15, "inconel", 24, 1.2, 7, ms="titanio_quemado") + fuelle_en(B(zp + .1, xc * x), -Z, .158, .15, 6, 28, "inox_pulido") + brida(B(zp + .13, xc * x), Z, .15, 18, R=.205, e=.016, lados=32) + brida(B(zh, .36 * x), X, .15, 18, R=.205, e=.016, lados=32) + [tp(B(zh, .4 * x), X * x, [(.152, 0), (.17, .01), (.17, .1), (.152, .11)], "mli_plata", 28)]
        for s in (-1, 1): F += [viga("by", c + Vector((s * .3, 0, zp - .035)), c + Vector((s * .3, 0, zh + .1)), .035, .1, "acero_estructura", .005), cil(c + Vector((s * .21, 0, zp)), (s, 0, 0), .035, .13, "inox_pulido", 18), hexa(c + Vector((s * .335, 0, zp)), (s, 0, 0), .042, .02, "acero_oscuro")]
        F += [torno("pc", [(.36, zh + .1), (.36, zh + .13), (.18, zh + .13)], "acero_estructura", 40), torno("pi", [(.18, zh + .1), (.36, zh + .1)], "acero_estructura", 40)][:0] + [mover(cil((0, 0, zh + .1), Z, .37, .035, "acero_estructura", 44, .006), (xc * x, 0, 0)), mover(torno("cf", [(.34, zh + .135), (.2, L - .05), (.2, L)][::1], "acero_estructura", 40), (xc * x, 0, 0)), mover(torno("cb", [(.2, L - .06), (.27, L - .06), (.27, L), (0, L)], "acero_estructura", 44), (xc * x, 0, 0)), mover(tornillos((0, 0, L - .06), -Z, .245, 24, .012), (xc * x, 0, 0)), mover(nervios(8, [(.34, zh + .13), (.365, zh + .13), (.262, L - .06), (.2, L - .06)], .012, "acero_estructura"), (xc * x, 0, 0))]
        for k in (48, -48):
            k2 = k if x > 0 else k + 180; a, b = c + pol(.5, k2, 3.32), c + pol(.37, k2, 1.86); t = pol(1, k2 + 90); F += actuador(a, b, .05, .5, .38, pas=t, lado=pol(1, k2))[0] + orejas(a + Z * .08, t, -Z, .08, .08, .014, .06, "acero_estructura") + [barra("q", a + Z * .07, c + pol(.27, k2 + g, L - .04), .02, "acero_estructura", 8) for g in (-24, 24)]
    F += [viga("tr", (-xc + .2, y * .16, L - .03), (xc - .2, y * .16, L - .03), .05, .06, "acero_estructura", .005) for y in (-1, 1)]
    F.append(tp(B(1.32), Z, [(0, 0), (.08, 0), (.11, .02), (.13, .05), (.13, .14), (.105, .16), (.105, .2), (.18, .22), (.195, .25), (.195, .5), (.17, .53), (.13, .55), (.13, .62), (.2, .64), (.215, .68), (.215, 1.0), (.18, 1.04), (.15, 1.06), (.15, 1.12), (.23, 1.14), (.25, 1.18), (.25, 1.36), (.22, 1.42), (.2, 1.46), (.2, 1.9), (.17, 1.98), (.1, 2.02), (0, 2.02)],
                ["inox_usado"] * 6 + ["acero_oscuro"] + ["aluminio"] * 5 + ["inox_usado"] + ["aluminio"] * 5 + ["inox_usado"] + ["inconel"] * 8, 40))
    F += [colector(.24, 2.58, .045, .045, 0, "inconel", 36, 10), cordon(B(3.1), Z, .2, "titanio_quemado", 36, .03), cordon(B(2.84), Z, .2, "titanio_quemado", 36, .03), poner(nervios(12, [(.12, .56), (.2, .56), (.2, .67), (.12, .67)], .012, "inox_usado"), Matrix.Translation(B(1.32)))]
    for z, r, w, n in ((1.5, .11, .045, 16), (1.9, .14, .07, 22), (2.41, .16, .085, 24), (2.76, .21, .05, 28), (3.24, .19, .05, 24)): F += brida(B(z), Z, r, n, R=r + w, e=.017, lados=36, raros=(5, 6))
    v1 = voluta(B(1.41), Z, .095, .022, .04, "inox_usado", sale=20, sal=.05, n=20, lados=10); v2 = voluta(B(1.69), Z, .15, .04, .07, "aluminio", sale=100, sal=.05, n=24); v3 = voluta(B(2.16), Z, .165, .05, .09, "aluminio", sale=-80, sal=.06, n=26); F += v1 + v2 + v3
    q = [v3.p, v3.p + v3.d * .1, B(2.4, .28, -.5), B(3.42, .2, -.36), B(3.46, 0, -.1), B(3.3)]; F += cano(q, .07, "inox_usado", 16, 1.35, bri="a", n=12) + valvula(q[2].lerp(q[3], .4), q[3] - q[2], .066, (.3, -1, 0), "laton", la=.24, n=12)
    # RP-1: de la bomba a los dos fuelles laterales
    m0 = Vector((0, .42, 2.02)); F += cano([v2.p, v2.p + v2.d * .06, Vector((v2.p.x + .02, .42, 1.8)), m0, Vector((0, .42, 2.86))], .058, "inox_usado", 16, 1.3, bri="a", n=10) + [bola((0, .42, 2.86), .085, "inox_usado", 20)]
    for x in (-1, 1): p = Vector((xc * x - .06 * x, .47 * x, 0)); F += cano([Vector((.05 * x, .42, 2.86)), Vector((p.x - .1 * x, .42 if x > 0 else .42, 2.92)), Vector((p.x, p.y if x > 0 else .42, 2.88)), Vector((p.x, p.y, 2.8 if x < 0 else 2.76)), Vector((p.x, p.y, zp + .1))], .045, "inox_usado", 12, 1.4) + fuelle_en(Vector((p.x, p.y, zp + .12)), -Z, .05, .13, 6, 16)
    F += cano([v1.p, v1.p + v1.d * .05, B(1.7, .33, .16), B(3.05, .27, .2), B(3.12, .2, .06)], .026, "inox_pulido", 10, 2, bri="az", n=6)
    # bombas de refuerzo con sus entradas desde el tanque
    for x, y, r, mm, tgt in ((0, -.72, .13, "aluminio", B(2.16, 0, -.2)), (0, .78, .095, "imprimacion", B(1.69, 0, .15))):
        F += cano([(x, y, L), (x, y, 3.05)], r, "aluminio", 24, bri="a", n=16) + fuelle_en(Vector((x, y, 3.3)), Z, r * 1.06, r * 1.2, 5, 24) + [tp((x, y, 2.55), Z, [(r * .9, 0), (r * 1.4, .02), (r * 1.5, .05), (r * 1.5, .3), (r * 1.3, .36), (r, .46), (r, .52)], mm, 32)] + brida((x, y, 2.6), Z, r * 1.45, 20, R=r * 1.45 + .04, e=.012, lados=32) + brida((x, y, 2.83), Z, r * 1.45, 20, R=r * 1.45 + .04, e=.012, lados=32) + brida((x, y, L - .02), Z, r, 16)
        F += cano([(x, y, 2.56), (x, y, tgt.z), tgt], r * .9, "inox_usado", 18, 1.3)
    # botellones de helio y equipo de control sobre el bastidor
    for x in (-1, 1): F += [bola((x * .36, -.36 * x - .0, 3.36), .105, "titanio", 24), cil((x * .36, -.36 * x, 3.46), Z, .02, .03, "inox_usado", 10), torno("zz", [(.107, 3.35), (.112, 3.35), (.112, 3.37), (.107, 3.37)], "acero_oscuro", 24)][:2] + linea([(x * .36, -.36 * x, 3.49), (x * .36, -.36 * x, 3.55), (x * .2, -.3 * x, 3.55), (x * .1, -.2 * x, 3.3)], .01)
    F += caja_e((-.3, .3, 2.3), (.26, .3, .1), "pintura_gris_osc", (0, 0, 1), (-.7, .7, 0), 5) + mazo([(-.33, .33, 2.14), (-.4, .4, 1.95), (-.2, .5, 1.85), (.1, .4, 2.2), (.2, .3, 2.6)], .011, 4, ("plastico_negro", "goma"), atar=6) + mazo([(-.36, .3, 2.14), (-.42, .1, 1.9), (-.36, -.25, 2.0), (-.15, -.4, 2.3), (-.1, -.3, 2.8)], .011, 4, atar=6) + mazo([(-.33, .35, 2.46), (-.42, .46, 2.75), (-.5, .42, 3.1), (-.6, .3, 3.3)], .01, 3)
    F += linea([(.21, -.02, 2.0), (.36, -.05, 2.05), (.36, -.1, 2.7), (.26, -.08, 2.9)], .014, "cobre") + linea([(-.2, -.06, 1.62), (-.34, -.1, 1.7), (-.34, -.12, 2.6), (-.25, -.06, 2.66)], .014) + [calco("placa_motor", Vector((-.3, .3, 2.3)) + Vector((-.7, .7, 0)).normalized() * .0508, (-.7, .7, 0), .08), calco_cil("no_tocar", .2, gr(-60), 3.0, .05), calco_cil("alta_presion", .216, gr(60), 2.18, .06), calco_cil("quemadura_1", .2, gr(135), 2.95, .22)] + tarjeta(Vector((0, .42, 1.95)), .06, "plastico_rojo", Y)
    tiznar_bocas(M, [(0, 0, 0, 1.45)], TIZNE["rp1_lox"]); poner(M, Matrix.Translation((0, 0, -zp))); a = Pieza(id, recortar(F, L), [("arriba", (0, 0, L)), ("abajo", (0, 0, 0)), ("pivote0", (xc, 0, zp)), ("pivote1", (-xc, 0, zp), Quaternion((0, 0, 1), math.pi))], ao=.45)
    return [a, Pieza(id + "__campana", M, [("fuego", (0, 0, -zp), None, 1.45)], ao=.35)]

def motor_cuarteto():
    id = "motor_cuarteto"; D, L = medidas(id); T = Tobera(.72, .0826, .88, .155, .14, .2, an=33, ae=8, n=18); zi = T.zi; R4 = .545; F = Grupo(); e = .01; zm = .27
    # ---- una camara, copiada cuatro veces (local +X = hacia afuera)
    C = Grupo([T.interior([(.05, "hollin"), (.4, "tobera_canales"), (.8, "tobera_negra"), (1.0, "hollin"), (9, "tobera_cobre")], 40)] + T.inyector(lados=24))
    C += [torno("c0", T.ext(0, .1, e), "titanio_quemado", 40), torno("c1", T.ext(.1, zm, e), "inox_usado", 40), torno("c2", T.ext(zm, .74, .014, .018), "tobera_canales", 40), torno("c3", ralear(T.ext(.74, zi - .02, .024, .026), 2), "inconel", 36)]
    C += [aro(T.r(z) + e, z, w, h, m, 40, inc=-.3) for z, w, h, m in ((.016, .014, .032, "inox_usado"), (.1, .006, .012, "acero_oscuro"), (.18, .012, .018, "inox_usado"))] + [aro(T.r(z) + .015, z, .011, .016, "inconel", 40, inc=-.45) for z in (.42, .55, .67)] + [colector(T.r(zm) + .04, zm, .028, .04, 0, "inox_usado", 40, 9), torno("fb", [(T.r(zm) + .03, zm + .028), (T.r(.33) + .018, .335)], "inox_usado", 40)]
    C += brida_iny(T.rc + .024, zi + .008, .042, .062, 16, .0085, raros=(3,), lados=36) + [torno("d", [(.19, zi + .04), (.185, zi + .07), (.15, zi + .11), (.09, zi + .135), (.066, zi + .14), (.066, zi + .2)], "inox_usado", 36), torno("cu", [(T.rc + .03, 1.1), (T.rc + .055, 1.105), (T.rc + .055, 1.145), (T.rc + .03, 1.15)], "acero_estructura", 36)]
    P = []
    for k in range(4):
        a = 45 + 90 * k; G = [copia(o) for o in C]; poner(G, Matrix.Translation(pol(R4, a)) @ Matrix.Rotation(gr(a), 4, "Z")); P += G
    quitar(*C); F += P; zl = 1.66
    # ---- cruz de LOX: del centro a la tapa de cada camara
    F += [bola((0, 0, zl), .13, "inox_usado", 28), tp((0, 0, zl), Z, [(.075, .1), (.075, .22)], "inox_usado", 24)] + brida((0, 0, zl + .18), Z, .075, 12)
    for k in range(4):
        a = 45 + 90 * k; F += cano([pol(.1, a, zl), pol(R4, a, zl), pol(R4, a, zi + .2)], .058, "inox_usado", 16, 1.35) + brida(pol(R4, a, zi + .2), Z, .064, 12) + [vendaje([pol(.2, a, zl), pol(.34, a, zl)], .1, .9, .058, "cinta_plata")] * (k == 2)
    # ---- anillo de RP-1 y bajadas a los colectores de campana y a los vernieres
    zr = 1.45; F.append(colector(.86, zr, .042, .042, 0, "inox_usado", 64, 12))
    for k in range(4):
        a = 45 + 90 * k; rm = R4 + T.r(zm) + .075; F += cano([pol(.88, a, zr - .02), pol(.95, a, 1.2), pol(.95, a, .5), pol(rm, a, zm)], .034, "inox_usado", 12, 1.8) + valvula(pol(.95, a, .98), Z, .031, pol(1, a + 80), "aluminio" if k != 1 else "imprimacion", la=.12, n=8)
        F += cano([pol(.86, 90 * k, zr - .02), pol(.86, 90 * k, 1.1), pol(.80, 90 * k, .92), pol(.74, 90 * k, .74), pol(.76, 90 * k, .62)], .02, "inox_pulido", 10, 2) + linea([pol(.3, 90 * k, zl), pol(.62, 90 * k, 1.5), pol(.7, 90 * k + 4, 1.1), pol(.715, 90 * k + 4, .66)], .016, "cobre" if k != 3 else "inox_pulido")
    # ---- turbobomba central
    B = lambda z, x=0, y=0: Vector((x, y, z)); zb = 1.82
    F.append(tp(B(zb), Z, [(.07, 0), (.1, .01), (.12, .03), (.135, .06), (.135, .2), (.12, .22), (.09, .235), (.09, .27), (.14, .285), (.15, .31), (.15, .46), (.13, .485), (.1, .495), (.1, .53), (.17, .545), (.185, .57), (.185, .66), (.16, .69), (.1, .72), (0, .72)], ["aluminio"] * 6 + ["acero_oscuro"] + ["aluminio"] * 5 + ["inox_usado"] + ["inconel"] * 6, 36))
    v1 = voluta(B(zb + .13), Z, .1, .025, .045, "aluminio", sale=15, sal=.06, n=20); v2 = voluta(B(zb + .38), Z, .11, .028, .055, "aluminio", sale=200, sal=.05, n=20); F += v1 + v2 + [colector(.185, zb + .61, .025, .038, -40, "inconel", 32, 10)]
    for z, r, w, n in ((.01, .08, .04, 14), (.25, .1, .045, 18), (.51, .11, .06, 18), (.68, .16, .035, 16)): F += brida(B(zb + z), Z, r, n, R=r + w, e=.012, lados=28, raros=(2,))
    F += cano([v1.p, v1.p + v1.d * .08, pol(.72, 40, 1.75), pol(.86, 36, zr + .02)], .044, "inox_usado", 14, 1.4, bri="a", n=10) + valvula(pol(.6, 41, 1.8), pol(1, 38, -.2), .04, (0, 0, 1), "imprimacion", la=.15, n=8)
    F += cano([v2.p, v2.p + v2.d * .03, B(2.08, -.25, -.16), B(1.9, -.22, -.08), B(1.86, -.05, 0)], .05, "inox_usado", 14, 1.2, bri="a", n=10)
    # ---- generador de gas de peroxido (esfera con lecho catalitico) y escape
    g = pol(.42, -40, 2.36); F += [bola(g, .085, "titanio_quemado", 24), cil(g + Z * .06, Z, .06, .12, "inox_usado", 20, .008), tornillos(g + Z * .18, Z, .048, 8, .006)] + brida(g + Z * .1, Z, .06, 10) + cano([g - pol(.07, -40), pol(.22, -40, zb + .61)], .032, "titanio_quemado", 12) + linea([g + Z * .19, g + Z * .26, pol(.5, -12, 2.6), pol(.52, 5, 2.3)], .011, "inox_pulido")
    F += [tp(pol(.5, 12, 1.92), Z, [(0, 0), (.05, .01), (.085, .05), (.085, .3), (.05, .345), (0, .355)], "titanio", 24)] + abraz(pol(.5, 12, 2.02), Z, .086, "inox_usado", pol(1, 102)) + abraz(pol(.5, 12, 2.18), Z, .086, "inox_usado", pol(1, 102))
    q = [pol(.15, 235, zb + .61), pol(.45, 235, zb + .61), pol(.86, 247, 2.1), pol(.96, 250, 1.75), pol(.98, 251, 1.28)]; c = redondo(q, .15, 5)[0]; F += [tubo("ex", tramo(c, 0, .74), .085, "inconel", 18, tapas=False), tubo("ex2", tramo(c, .74, 1.0), .085, "hollin", 18, tapas=False), cordon(*en(c, .74), .085, "titanio_quemado", 18, .05), poner(torno("in", [(.08, .2), (.08, 0), (.092, 0), (.092, .012), (.085, .012)], ["hollin", "acero_oscuro", "acero_oscuro", "acero_oscuro"], 18), eje_m(c[-1], c[-2] - c[-1]))] + brida(pol(.42, 235, zb + .61), pol(1, 235), .087, 14) + abraz(pol(.955, 249.6, 1.8), Z, .09, "inox_usado", pol(1, 160))
    # ---- entradas de baja presion
    F += cano([B(L, .34, -.05), B(2.62, .34, -.05), B(2.5, .27, .0), B(zb + .4, .27, .0), B(zb + .38, .1, 0)], .075, "aluminio", 20, 1.2) + brida(B(L - .015, .34, -.05), Z, .075, 14) + cano([B(L, -.3, .28), B(1.72, -.3, .28), B(1.72, 0, .06), B(1.84, 0, 0)], .06, "aluminio", 18, 1.4) + brida(B(L - .012, -.3, .28), Z, .06, 12) + fuelle_en(B(2.3, -.3, .28), Z, .064, .12, 6, 20) + fuelle_en(B(2.56, .34, -.05), Z, .079, .08, 4, 20)
    # ---- bastidor tubular: de los collarines de las camaras al aro de montaje
    F += [torno("ba", [(.86, L - .07), (.95, L - .07), (.95, L - .03), (1.0, L - .02), (1.0, L), (.86, L), (.86, L - .07)], "acero_estructura", 72, suave=25), tornillos((0, 0, L - .02), -Z, .975, 36, .01, raros=(9,)), torno("pl", [(0, L - .035), (.86, L - .035), (.86, L - .02), (0, L - .02)][:2] + [(.86, L - .02), (.86, L - .035)][:0], "aluminio", 48)][:2]
    for k in range(4):
        a = 45 + 90 * k; c = pol(R4, a)
        for s_ in (-1, 1):
            F += [barra("t", c + pol(.2, a + 90 * s_, 1.14), pol(.91, a + s_ * 30, L - .05), .021, "acero_estructura", 10), barra("t", c + pol(.2, a + 90 * s_, 1.13), pol(.72, a + s_ * 45, .8), .016, "acero_estructura", 8), bloque(c + pol(.205, a + 90 * s_, 1.13), (.05, .06, .06), "acero_estructura", pol(1, a), b=.005)]
        F += [barra("t", c + pol(.2, a, 1.14), pol(.91, a, L - .05), .021, "acero_estructura", 10), barra("v", pol(.72, 90 * k, .8), pol(.72, 90 * k, 1.12), .016, "acero_estructura", 8), barra("cx", c + pol(.21, a + 135, 1.135), pol(R4, a + 90) + pol(.21, a + 90 - 135 + 180 - 180, 1.135), .018, "acero_estructura", 8)]
        # munon fijo del vernier
        F += [cil(pol(.655, 90 * k, .62), pol(1, 90 * k), .048, .115, "acero_estructura", 20, .006), bloque(pol(.715, 90 * k, .72), (.1, .06, .16), "acero_estructura", pol(1, 90 * k), b=.006), tornillos(pol(.655, 90 * k, .62), -pol(1, 90 * k), .036, 6, .005)]
        t = pol(1, 90 * k + 90); u, v = actuador(pol(.66, 90 * k, 1.02) - t * .02, pol(.66, 90 * k, .66) + t * .075, .022, .6, .3, pas=pol(1, 90 * k), lado=-pol(1, 90 * k)); F += u + v
    # ---- cableado y detalles
    F += caja_e((.0, -.62, 1.86), (.3, .34, .1), "pintura_gris_osc", (0, 0, 1), (0, -1, 0), 5) + mazo([(.02, -.66, 1.68), (.15, -.72, 1.6), (.45, -.66, 1.55), (.72, -.3, 1.5), (.78, 0, 1.4)], .01, 4, ("plastico_negro", "goma"), atar=6) + mazo([(-.05, -.66, 1.68), (-.25, -.7, 1.58), (-.6, -.5, 1.56), (-.75, -.1, 1.52), (-.72, .1, 1.5)], .01, 4, atar=6) + mazo([(0, -.62, 2.04), (.05, -.5, 2.2), (.05, -.25, 2.3), (.05, -.2, 2.42)], .008, 3)
    F += [barra("s", (x, -.62, 1.86 + .0), (x * 2.2, -.45, 1.62), .012, "acero_estructura", 6) for x in (-.12, .12)]
    for k in range(4): c = Matrix.Translation(pol(R4, 45 + 90 * k)); F += poner([calco_t(T, ("hollin_1", "hollin_0")[k % 2], (k * 77) % 360, .13, .24, e), calco_t(T, "num_%d" % (k + 1), 45 + 90 * k + 28, .215, .07, e)], c)
    F += [calco("placa_motor", (0, -.6708, 1.86), (0, -1, 0), .09), calco_t(T, "quemadura_1", 200, .2, .2, e)][:1] + tarjeta(pol(.95, 135, .9), .05, "plastico_rojo", pol(1, 135))
    # ---- vernier: cuelga de un munon radial (local +X) y oscila en el plano tangencial
    V = Tobera(.17, .032, .19, .05, .045, .09, an=30, n=12, z0=-.4); W = Grupo([V.interior([(-.38, "hollin"), (-.3, "tobera_canales"), (-.2, "tobera_negra"), (9, "hollin")], 32, 2)] + V.inyector(lados=20))
    W += [torno("c", V.ext(-.4, -.24, .006, .007), "tobera_canales", 36), torno("k", V.ext(-.24, V.zi - .01, .012), "inconel", 32), aro(V.r(-.392) + .005, -.392, .008, .016, "inox_usado", 36), aro(V.r(-.33) + .005, -.33, .006, .01, "inconel", 36), colector(V.r(-.29) + .018, -.29, .012, .016, 90, "inox_usado", 32, 8)] + brida_iny(V.rc + .012, V.zi + .003, .02, .03, 12, .0045, lados=28)
    W += [torno("d", [(.062, V.zi + .018), (.055, V.zi + .035), (.03, V.zi + .045), (.03, 0)], "inox_usado", 28), cil((-.09, 0, 0), X, .034, .16, "inox_usado", 20, .004), cil((-.09, 0, 0), -X, .026, .05, "inox_pulido", 16), hexa((.07, 0, 0), X, .024, .014, "acero_oscuro"), bloque((-.055, .04, .02), (.02, .1, .04), "inox_usado", b=.003)]
    W += linea([(.02, .03, .0), (.02, .1, -.02), (.02, .115, -.2), (0, .1, -.29), (0, .075, -.29)], .009, "inox_pulido") + linea([(-.02, -.03, 0), (-.02, -.075, -.01), (-.02, -.08, -.04), (0, -.05, -.05)], .009, "cobre") + sensor((.045, -.03, V.zi - .03), (.8, -.6, 0), .006) + [poner(calco_t(V, "hollin_1", 30, -.35, .07, .006), Matrix())]
    F = recortar(F, L); tiznar_bocas(F, [(*pol(R4, 45 + 90 * k), .72) for k in range(4)], TIZNE["rp1_lox"]); tiznar_bocas(W, [(0, 0, -.4, .17)], TIZNE["rp1_lox"])
    a = Pieza(id, F, [("arriba", (0, 0, L)), ("abajo", (0, 0, 0))] + [(f"fuego{k}", tuple(pol(R4, 45 + 90 * k)), None, .72) for k in range(4)] + [(f"vernier{k}", tuple(pol(.86, 90 * k, .62)), Quaternion((0, 0, 1), gr(90 * k))) for k in range(4)], ao=.3)
    return [a, Pieza(id + "__vernier", W, [("fuego", (0, 0, -.4), None, .17)], ao=.06)]

def _cabezal_centella(T, L, F, M, zp=None):
    """Cabezal integrado de flujo completo: turbobomba de LOX coaxial arriba, turbobomba de metano al costado, conductos fundidos."""
    zg = T.zg; H = lambda h: zg + h; suav = lambda p, n=4: [(max(q.x, 0), q.y) for q in suave_cr([Vector((r, z, 0)) for r, z in p], n)]
    M.append(torno("k", suav([(T.rt + .035, H(0)), (T.rt + .055, H(.05)), (T.rc + .03, H(.17)), (T.rc + .035, H(.25)), (.245, H(.31)), (.27, H(.36)), (.265, H(.43)), (.225, H(.5)), (.215, H(.57)), (.255, H(.63)), (.285, H(.7)), (.28, H(.77)), (.235, H(.83)), (.2, H(.87)), (.205, H(.91)), (.24, H(.95)), (.235, H(1.0)), (.17, H(1.05)), (.13, H(1.08)), (0, H(1.08))]), "inconel", 56, suave=50))
    M += brida_iny(.225, H(.535), .05, .05, 26, .009, "inconel", raros=(6,)) + brida_iny(.19, H(.89), .045, .04, 22, .008, "inconel", lados=44)
    # bomba de metano
    bx = .455; B = lambda h, x=0, y=0: Vector((bx + x, y, H(h))); M.append(tp(B(0), Z, suav([(0, -.12), (.06, -.115), (.085, -.07), (.09, .0), (.135, .06), (.16, .12), (.155, .19), (.12, .25), (.115, .31), (.15, .36), (.175, .43), (.17, .51), (.135, .57), (.125, .63), (.15, .68), (.155, .74), (.125, .8), (.095, .86), (.088, .92)]), "inox_usado", 36, 50))
    M += brida(B(.28), Z, .118, 18, "inconel", R=.16, e=.014, lados=32) + brida(B(.6), Z, .13, 18, "inconel", R=.17, e=.014, lados=32, raros=(7,)) + brida(B(.92), Z, .088, 14, R=.125, e=.014, lados=28)
    # conducto de gas rico en combustible hacia la camara, gordo y corto
    M.append(barrido(suave_cr([B(.44, -.05), B(.44, -.17), Vector((.2, 0, H(.40))), Vector((.1, 0, H(.40)))], 4), [(.12, .15)] * 13, "inconel", lambda p: Z, 24)); M.append(barrido(suave_cr([B(.13, -.04), B(.13, -.15), Vector((.18, 0, H(.17)))], 4), [(.06, .1)] * 9, "inconel", lambda p: Z, 20))
    # linea de metano a la campana, pegada a la pared
    zm = T.p[0][1] + .3 * zg; q = [B(-.05), B(-.2, .0, .0)] + [pol(T.r(z) + .1, 0, z) for z in np.linspace(H(-.34), zm + .1, 5)] + [pol(T.r(zm) + .05, 0, zm)]; M += [tubo("mt", redondo(q, .14, 5)[0], .05, "inox_usado", 16, tapas=False)]
    M += [torno("cm", suav([(T.r(zm - .11) + .014, zm - .11), (T.r(zm - .05) + .035, zm - .05), (T.r(zm) + .05, zm), (T.r(zm + .05) + .04, zm + .05), (T.r(zm + .13) + .016, zm + .13)], 4), "inox_usado", 72, suave=60)]
    # lineas de alta presion integradas y encendedores de antorcha
    M += cano([Vector((0, .17, H(.95))), Vector((0, .36, H(.95))), Vector((0, .36, H(.7))), Vector((0, .24, H(.7)))], .036, "inconel", 14, 1.5) + cano([Vector((.05, -.2, H(.72))), Vector((.12, -.36, H(.72))), B(.72, -.05, -.24), B(.72, 0, -.1)], .03, "inconel", 14, 1.6)
    for k in (118, 242): M += [cil(pol(.24, k, H(.4)), pol(1, k, .5), .02, .1, "inox_usado", 12, .003), cil(pol(.24, k, H(.4)) + pol(1, k, .5).normalized() * .1, pol(1, k, .5), .013, .05, "laton", 10)] + conector(pol(.24, k, H(.4)) + pol(1, k, .5).normalized() * .15, pol(1, k, .5), .009)
    M += valvula(Vector((0, .36, H(.83))), Z, .034, (.35, 1, 0), "inox_usado", "aluminio_negro", .13, bri=False)
    # un solo mazo de cables con pocos sensores
    M += cable([pol(.3, 125, H(.5)), pol(.31, 150, H(.47)), pol(.3, 200, H(.47)), pol(.3, 235, H(.5))], .008, "plastico_negro", 8, 6) + cable([pol(.3, 150, H(.47)), pol(.31, 158, H(.7)), pol(.27, 165, H(.9)), pol(.2, 172, H(1.04))], .008, "plastico_negro", 8, 6) + caja_e(pol(.3, 180, H(.68)), (.1, .13, .035), "aluminio_negro", (0, 0, 1), pol(1, 180), 2)
    for k, h in ((70, .22), (300, .24), (200, .76)): M += sensor(pol(T.rc + .032 if h < .3 else .285, k, H(h)), pol(1, k), .009)
    M += [calco_cil("placa_motor", .283, gr(262), H(.735), .06), calco_cil("inspeccion", T.rc + .034, gr(210), H(.24), .035)]
    return bx, H, B

def motor_centella():
    id = "motor_centella"; D, L = medidas(id); T = Tobera(1.3, .111, 1.62, .165, .18, .1, an=35, ae=8, n=24); zp = 2.88; F, M = Grupo(), Grupo(); e = .014
    M += [T.interior([(.05, "hollin"), (.7, "tobera_canales"), (1.45, "tobera_negra"), (1.75, "hollin"), (9, "tobera_cobre")], 80)] + T.inyector(lados=28)
    M += [torno("c0", T.ext(0, .1, e), "titanio_quemado", 80), torno("c1", T.ext(.1, 1.2, e, .016), "inox_usado", 80), torno("c2", T.ext(1.2, 1.63, .02, .036), "inconel", 56), aro(T.r(.025) + e, .025, .022, .05, "inox_usado", 80, inc=-.2)] + [cordon((0, 0, z), Z, T.r(z) + e, "acero_oscuro", 80, .006) for z in (.1, .85, 1.2)]
    bx, H, B = _cabezal_centella(T, L, F, M)
    # entradas: metano sobre su bomba, LOX por detras con codo
    entrada(F, M, (bx, 0), zp, L, .088, .11, baja=zp - H(.93), sube=.12, n=14, fijo=1); F += cano([(bx, 0, zp + .085), (bx, 0, L)], .092, "inox_usado", 24, sold=False) + brida((bx, 0, L - .02), Z, .092, 14)
    q = entrada(F, M, (-.36, 0), zp, L, .1, .11, baja=.05, sube=.12, n=14, fijo=1); F += cano([(-.36, 0, zp + .08), (-.36, 0, L)], .105, "inox_usado", 24, sold=False) + brida((-.36, 0, L - .02), Z, .105, 14); M += cano([q, (-.36, 0, H(.97)), (-.15, 0, H(.97))], .1, "inconel", 22, 1.05, 6)
    f, m = cardan((0, 0, zp), .24, arriba=.14, abajo=zp - H(1.08), n=10); M += m; F += f + [cil((0, 0, zp + .14), Z, .15, .025, "inox_usado", 32, .004), torno("bt", [(.15, zp + .16), (.24, L - .03), (.29, L - .025), (.29, L), (0, L)], "acero_estructura", 44, suave=25), tornillos((0, 0, L - .025), -Z, .265, 20, .011)]
    for k in (128, 232): b = pol(.37, k, H(.36)); actuador_vaina(F, M, k, .47, zp, L, b, .052, motor=1 if k < 180 else -1); M += orejas(pol(.25, k, H(.36)), pol(1, k + 90), pol(1, k), .08, .12, .014, .05, "inconel")
    M += [calco_t(T, "hollin_1", 25, .21, .4, e), calco_t(T, "hollin_0", 165, .2, .36, e), calco_t(T, "hollin_0", 285, .18, .3, e), calco_t(T, "serie_4", 215, .74, .09, e), calco_t(T, "ch4", 14, .95, .07, .016), calco_t(T, "quemadura_0", 330, .98, .3, e)]
    return cerrar(id, F, M, zp)

def motor_centella_v():
    id = "motor_centella_v"; D, L = medidas(id); T = Tobera(2.36, .1125, 3.12, .165, .18, .1, an=40, ae=7, n=28); F = Grupo(); e = .012
    F += [T.interior([(.08, "hollin"), (1.5, "tobera_canales"), (2.85, "tobera_negra"), (3.25, "hollin"), (9, "tobera_cobre")], 96)] + T.inyector(lados=28)
    F += [torno("c0", T.ext(0, .16, e), "titanio_quemado", 96), torno("c1", T.ext(.16, 1.3, e), "inox_usado", 96), torno("c2", T.ext(1.3, 2.62, e, .016), "tobera_canales", 80), torno("c3", T.ext(2.62, 3.13, .02, .036), "inconel", 56)]
    F += [aro(T.r(z) + e, z, w, h, "inox_usado", 96, te=True) for z, w, h in ((.035, .036, .06), (.36, .03, .045), (.68, .03, .045), (1.3, .03, .045), (1.62, .026, .04), (1.94, .026, .04), (2.26, .024, .036))] + [cordon((0, 0, z), Z, T.r(z) + e, "acero_oscuro", 96, .004) for z in (.16, .52, 2.62)]
    bx, H, B = _cabezal_centella(T, L, F, F)
    # soportes de la campana: anillo de amarre y seis bielas a la camara
    zq = 2.26
    for k in range(6): F += [barra("bi", pol(T.r(zq) + .03, 60 * k + 18 + s, zq + .015), pol(T.rc + .06, 60 * k + 18, H(.22)), .013, "titanio", 8) for s in (-7, 7)] + [bloque(pol(T.rc + .045, 60 * k + 18, H(.22)), (.05, .06, .05), "inconel", pol(1, 60 * k + 18), b=.005)]
    F += cano([B(.93), (bx, 0, L)], .092, "inox_usado", 24, sold=False) + brida((bx, 0, L - .02), Z, .092, 14) + fuelle_en(B(1.12), Z, .097, .14, 6, 24)
    F += cano([(-.36, 0, L), (-.36, 0, H(.97)), (-.15, 0, H(.97))], .1, "inconel", 22, 1.05, 6) + brida((-.36, 0, L - .02), Z, .1, 14) + fuelle_en((-.36, 0, H(1.2)), Z, .105, .14, 6, 24)
    # montaje rigido: cono y tripode
    F += [torno("bt", [(.13, H(1.07)), (.17, H(1.1)), (.2, H(1.3)), (.27, L - .03), (.32, L - .025), (.32, L), (0, L)], "acero_estructura", 48, suave=25), tornillos((0, 0, L - .025), -Z, .295, 24, .011), nervios(8, [(.17, H(1.1)), (.23, H(1.1)), (.31, L - .025), (.25, L - .025)], .012, "acero_estructura", 22)]
    for k in (60, 180 + 60, 300): F += [barra("tr", pol(.24, k + s, H(.42)), pol(.3, k + s * .6, L - .03), .02, "acero_estructura", 10) for s in (-16, 16)]
    F += [calco_t(T, "hollin_1", 25, .36, .64, e), calco_t(T, "hollin_0", 165, .34, .62, e), calco_t(T, "hollin_1", 275, .33, .5, e), calco_t(T, "serie_4", 330, .98, .14, e), calco_t(T, "fragil", 80, .98, .13, e), calco_t(T, "rasponazo_0", 215, .85, .22, e), calco_t(T, "ch4", 14, 2.44, .08, .016)]
    return cerrar(id, F)

def motor_helios():
    id = "motor_helios"; D, L = medidas(id); T = Tobera(2.3, .1384, 2.82, .225, .22, .14, an=38, ae=6, n=26); zp = 4.06; zi = T.zi; F, M = Grupo(), Grupo(); e = .03; zj = 2.4
    # ---- campana de tubos con zunchos en T, colector de salida y bajadas de hidrogeno
    M += [T.interior([(.08, "hollin"), (1.3, "tobera_canales"), (2.5, "tobera_negra"), (2.95, "hollin"), (9, "tobera_cobre")], 80)] + T.inyector(lados=32)
    M += [pared_tubos(ralear(T.ext(.07, zj, .004), 2), 126, "inox_usado", .7, 3)] + [aro(T.r(z) + .024, z, .05, .062, "inconel" if i != 6 else "titanio", 72, te=True) for i, z in enumerate((.2, .44, .69, .95, 1.22, 1.5, 1.78, 2.05, 2.28))]
    M += [colector(T.r(.045) + .038, .045, .036, m="inconel", lados=72, sec=10), torno("lb", [(T.re, 0), (T.re + .03, 0), (T.re + .03, .012)], "inox_usado", 72)] + brida_iny(T.r(zj) + .01, zj + .03, .07, .075, 36, .011, "inconel", raros=(8, 9), lados=56)
    M += [torno("mcc", T.ext(zj + .05, zi - .02, .05, .05), "inconel", 48)] + [aro(T.r(z) + .05, z, .02, .03, "inox_usado", 48, inc=-g) for z, g in ((2.54, .6), (2.68, .5), (2.84, 0), (2.98, 0))] + [colector(T.r(2.5) + .1, 2.52, .05, .065, 200, "inconel", 48, 12)]
    for k in (62, 182, 300):
        q = [pol(T.r(2.52) + .1, k, 2.52), pol(T.r(2.3) + .16, k, 2.42)] + por_pared(T, k, 2.2, .3, .115, 9) + [pol(T.r(.08) + .1, k, .16), pol(T.r(.045) + .04, k, .045)]; M += [tubo("ba", redondo(q, .15, 3)[0], .043, "inox_usado", 12, tapas=False)]
        M += [x for z in (.44, .95, 1.5, 2.05) for x in abraz(pol(T.r(z) + .115, k, z), pol(T.r(z - .1), k, z - .1) - pol(T.r(z + .1), k, z + .1), .044, "acero_oscuro", pol(1, k + 90))[:2]]
    for i in range(4): M += [tubo("dr", redondo([pol(T.r(2.5) + .06, 100 + i * 2.5, 2.52)] + por_pared(T, 100 + i * 2.2, 2.3, .03, .098, 10, -3 + i), .1, 2)[0], .011, ("inox_pulido", "cobre", "inox_usado", "inox_pulido")[i], 6, tapas=False)]
    # ---- cabezal: colector de gas caliente con inyector principal al centro
    M += [torno("hg", [(.275, zi - .1), (.36, zi - .06), (.4, zi + .02), (.4, zi + .14), (.36, zi + .2)], "inconel", 48)] + brida_iny(.33, zi + .235, .075, .07, 32, .012, "inconel", raros=(4, 5), lados=48) + [torno("do", [(.38, zi + .27), (.37, zi + .33), (.31, zi + .42), (.2, zi + .48), (.15, zi + .53), (.13, zi + .62), (.17, zi + .66), (0, zi + .66)], ["inox_usado"] * 7, 48), nervios(10, [(.12, zi + .63), (.17, zi + .53), (.33, zi + .43), (.375, zi + .32), (.3, zi + .36), (.12, zi + .48)], .02, "inox_usado", 9, .003)]
    f, m = cardan((0, 0, zp), .3, arriba=.17, abajo=zp - zi - .66, n=10); M += m; F += f + [cil((0, 0, zp + .17), Z, .2, L - zp - .17, "acero_estructura", 40), torno("mp", [(.2, L - .035), (.4, L - .03), (.4, L), (0, L)], "acero_estructura", 48, suave=25), tornillos((0, 0, L - .03), -Z, .36, 24, .013)] + [poner(nervios(8, [(.19, zp + .18), (.22, zp + .18), (.39, L - .03), (.19, L - .03)], .016, "acero_estructura"), Matrix())]
    # ---- las dos turbobombas de alta: combustible (180) y oxidante (0), cada una con su prequemador arriba
    fx, ox = -.72, .7; Bf = lambda z, r=0, a=0: Vector((fx, 0, 0)) + pol(r, a, z); Bo = lambda z, r=0, a=0: Vector((ox, 0, 0)) + pol(r, a, z)
    M.append(tp(Bf(2.42), Z, [(0, 0), (.09, 0), (.14, .02), (.17, .06), (.17, .1), (.235, .12), (.25, .15), (.25, .24), (.235, .27), (.25, .3), (.25, .4), (.235, .43), (.25, .46), (.25, .57), (.22, .61), (.18, .64), (.2, .68), (.245, .74), (.255, .82), (.255, .98), (.24, 1.02), (.24, 1.15), (.21, 1.24), (.15, 1.31), (.08, 1.34), (0, 1.34)], ["aluminio"] * 15 + ["inconel"] * 10, 40))
    M.append(tp(Bo(2.46), Z, [(0, 0), (.07, 0), (.11, .02), (.12, .06), (.12, .14), (.17, .17), (.2, .2), (.2, .28), (.22, .3), (.22, .44), (.19, .48), (.15, .52), (.15, .58), (.19, .62), (.21, .68), (.21, .86), (.195, .9), (.195, 1.04), (.17, 1.12), (.12, 1.18), (.06, 1.2), (0, 1.2)], ["inox_usado"] * 12 + ["inconel"] * 9, 40))
    for B, l in ((Bf, ((2.55, .17, .08, 26), (3.02, .22, .06, 24), (3.42, .245, .06, 28))), (Bo, ((2.62, .13, .065, 20), (2.95, .19, .05, 22), (3.34, .2, .055, 26)))):
        for z, r, w, n in l: M += brida(B(z), Z, r, n, "inconel" if z > 3.2 else "inox_usado", R=r + w, e=.018, lados=36, raros=(2, 11))
    M += [cordon(Bf(z), Z, .255, "titanio_quemado", 36, .02) for z in (3.27, 3.38)] + [cordon(Bo(z), Z, .21, "titanio_quemado", 36, .02) for z in (3.17, 3.3)]
    for y in (-.13, .13): M.append(barrido([(fx + .15, y, zi + .06), (fx + .3, y, zi + .06), (-.3, y * .9, zi + .06)], [(.105, .1)] * 3, "inconel", lambda p: Z, 20))
    M.append(barrido([(ox - .12, 0, zi + .06), (ox - .25, 0, zi + .06), (.3, 0, zi + .06)], [(.11, .15)] * 3, "inconel", lambda p: Z, 24)); M += brida((-.45, 0, zi + .06), X, .13, 16, "inconel", R=.2, e=.018, lados=32) + brida((.44, 0, zi + .06), X, .14, 16, "inconel", R=.2, e=.018, lados=32)
    # inyectores de los prequemadores y sus valvulas
    M += [tornillos(Bf(3.655), Z, .16, 16, .011), tornillos(Bo(3.575), Z, .14, 14, .01), cil(Bf(3.75), Z, .05, .08, "inox_usado", 16), cil(Bo(3.64), Z, .045, .08, "inox_usado", 16)]
    # ---- bombas de baja (arriba) con entradas flexibles desde el tanque
    pf, po = pol(.86, 222), pol(.84, -42); q = entrada(F, M, (pf.x, pf.y), zp, L, .15, .12, baja=.08, sube=.13, n=18); M += [tp(Vector((pf.x, pf.y, 3.56)), Z, [(0, 0), (.08, 0), (.13, .02), (.19, .06), (.205, .1), (.205, .22), (.17, .28), (.15, .34), (.15, .43)], "aluminio", 32), colector(.17, 3.7, .045, .07, 160, "aluminio", 28, 10, (pf.x, pf.y))] + brida((pf.x, pf.y, 3.86), Z, .155, 18, R=.21, e=.016, lados=32) + brida((pf.x, pf.y, 3.62), Z, .15, 16, R=.215, e=.014, lados=32)
    q = entrada(F, M, (po.x, po.y), zp, L, .15, .12, baja=.08, sube=.13, n=18); M += [tp(Vector((po.x, po.y, 3.6)), Z, [(0, 0), (.09, 0), (.15, .03), (.17, .07), (.17, .2), (.15, .25), (.15, .39)], "inox_usado", 32), colector(.15, 3.71, .04, .06, 40, "inox_usado", 28, 10, (po.x, po.y))] + brida((po.x, po.y, 3.87), Z, .155, 18, R=.21, e=.016, lados=32)
    # ---- grandes conductos articulados que rodean el motor (aislados)
    q = [pol(.86, 222, 3.6), pol(.86, 222, 3.35), pol(.98, 236, 3.1), pol(1.02, 214, 2.62), pol(.98, 196, 2.42), pol(.86, 184, 2.36), Bf(2.36), Bf(2.46)]; Q = redondo(q, .16, 5)[0]; M += [tubo("lh", Q, .1, "espuma_naranja", 18, tapas=False)]
    for t in (.24, .5, .78): p, d = en(Q, t); M += [tp(p - d * .075, d, [(.1, 0), (.135, .015), (.135, .03), (.115, .04), (.125, .055), (.115, .07), (.125, .085), (.115, .1), (.135, .12), (.135, .135), (.1, .15)], "inox_usado", 24)] + tornillos_par(p, d, .122, 10, .008, .06)
    q = [pol(.84, -42, 3.62), pol(.84, -42, 3.38), pol(.98, -30, 3.1), pol(1.03, -14, 2.7), pol(.98, -6, 2.4), Bo(2.34), Bo(2.47)]; Q = redondo(q, .15, 5)[0]; M += [tubo("lo", Q, .082, "inox_usado", 18, tapas=False)]
    for t in (.28, .62): p, d = en(Q, t); M += [tp(p - d * .065, d, [(.082, 0), (.115, .012), (.115, .026), (.095, .036), (.105, .05), (.095, .065), (.105, .08), (.095, .094), (.115, .104), (.115, .118), (.082, .13)], "inconel", 24)]
    # ---- alta presion: hidrogeno a la campana (valvula principal), oxidante al domo, prequemadores
    q = [Bf(2.62, .2, 130), Bf(2.62, .38, 130), pol(.86, 146, 2.5), pol(.6, 158, 2.5), pol(T.r(2.52) + .12, 168, 2.52)]; M += cano(q, .06, "inox_usado", 14, 1.4, bri="a", n=10) + valvula(q[2], q[3] - q[1], .056, pol(1, 140, -.3), "aluminio", "pintura_gris", .24, n=10)
    q = [Bo(2.83, .18, 60), Bo(2.83, .36, 60), pol(.8, 38, 3.2), pol(.62, 48, 3.56), pol(.36, 60, 3.54), pol(.2, 62, 3.5)]; M += cano(q, .066, "inox_usado", 16, 1.4, bri="a", n=12) + valvula(q[2].lerp(q[3], .45), q[3] - q[2], .062, pol(1, 30, .2), "aluminio", "pintura_gris", .26, n=12) + [bola(pol(.84, 34, 3.02), .11, "inox_pulido", 24)] + cano([pol(.84, 34, 3.1), pol(.82, 37, 3.24)], .035, "inox_usado", 10)
    q = [Bo(2.54, .1, 100), Bo(2.54, .26, 100), Bo(2.7, .32, 95), Bo(3.5, .3, 95), Bo(3.8, .16, 95), Bo(3.72)]; M += cano(q, .03, "inox_pulido", 12, 1.8) + valvula(Bo(3.3, .306, 95), Z, .027, pol(1, 95), "aluminio", "pintura_gris", .15, n=8)
    q = [Bo(2.54, .1, 140), Bo(2.56, .28, 140), Vector((.2, .62, 2.75)), Vector((-.35, .62, 3.3)), Bf(3.9, .22, 75), Bf(3.88), Bf(3.8)]; M += cano(q, .027, "inox_pulido", 12, 1.8) + valvula(q[2].lerp(q[3], .55), q[3] - q[2], .025, (0, 1, .3), "aluminio", "pintura_gris", .15, n=8)
    q = [pol(T.r(2.52) + .13, 205, 2.52), pol(.66, 214, 2.62), Vector((-.6, -.42, 3.1)), Vector((-.35, -.5, 3.5)), Bf(3.72, .16, -70)]; M += cano(q, .04, "inox_usado", 12, 1.6)
    # ---- controlador del motor con sus mazos, y manto aislante en el turbo de hidrogeno
    M += caja_e((.06, -.62, 2.98), (.42, .6, .26), "aluminio_negro", (0, 0, 1), (0, -1, 0), 6) + [poner(anillo_lineal("al", (.012, .5, .04), 9, .04, "aluminio_negro"), marco((.06, -.765, 2.98), (0, 0, 1), (0, -1, 0)))] + [barra("so", (.06 + x, -.49, 2.82), (.06 + x * .6, -.3, 2.98), .02, "inox_usado", 8) for x in (-.22, .22)] + [barra("so", (.06 + x, -.49, 3.14), (.06 + x * .6, -.34, 3.24), .02, "inox_usado", 8) for x in (-.22, .22)]
    M += mazo([(-.1, -.66, 2.76), (-.3, -.74, 2.6), pol(.86, 214, 2.86), pol(.98, 200, 3.05), Bf(3.2, .3, 200)], .012, 5, ("plastico_negro", "goma", "pintura_gris_osc"), atar=6) + mazo([(.2, -.66, 2.76), (.42, -.7, 2.58), (.72, -.4, 2.62), Bo(2.9, .3, -50), Bo(3.2, .28, -40)], .012, 5, ("plastico_negro", "goma"), atar=6) + mazo([(.12, -.66, 3.2), (.14, -.6, 3.4), (.3, -.45, 3.62), (.25, -.2, 3.72), (.1, .3, 3.66), pol(.5, 60, 3.6)], .01, 4, atar=7) + mazo([(0, -.66, 3.2), (-.05, -.6, 3.42), (-.3, -.46, 3.6), (-.42, -.2, 3.7), (-.42, .2, 3.68), (-.3, .5, 3.5), (-.2, .62, 3.2)], .01, 4, atar=8)
    M += [tp(Bf(2.52), Z, [(.256, .03), (.262, .04), (.262, .5), (.256, .51)], "manta", 36)][:0] + [vendaje([Bf(2.7), Bf(2.86)], 0, 1, .252, "mli_plata", 32)]
    # plomeria fina
    R1 = lambda z: max(.42, T.r(z) + .14); M += rodeo(.47, (80, zi + .1), (130, 2.9), 3.05, .012, "inox_pulido", .3) + rodeo(.5, (100, 3.3), (250, 3.25), 2.92, .014, "inox_usado", .36, grapas=4) + rodeo(.46, (275, 3.28), (330, 2.8), 2.86, .011, "cobre", .28) + rodeo(.53, (70, 2.7), (290, 2.66), 2.74, .013, "inox_pulido", .3, largo=True, grapas=5) + rodeo(.44, (120, 3.45), (40, 3.36), 3.62, .01, "laton", .36) + rodeo(.56, (110, 2.55), (20, 2.6), 2.62, .012, "inox_pulido", .36, grapas=3)
    M += linea([Bf(3.1, .25, 90), Bf(3.1, .34, 90), Bf(3.6, .34, 90), Bf(3.6, .22, 90)], .012, "inox_pulido") + linea([Bf(2.7, .25, 240), Bf(2.7, .35, 240), Bf(3.3, .35, 235), Bf(3.3, .25, 235)], .012, "cobre") + linea([Bo(2.76, .2, -80), Bo(2.76, .3, -80), Bo(3.45, .3, -70), Bo(3.45, .19, -70)], .012, "inox_pulido") + linea([Bo(3.1, .2, 30), Bo(3.1, .31, 30), Bo(3.55, .31, 20), pol(.7, 5, 3.75), pol(.3, 10, 3.72)], .011, "inox_usado")
    for k, z in ((50, 3.27), (150, 3.3), (240, 3.36), (320, 3.3)): M += sensor(pol(.4 if z < 3.35 else .38, k, z), pol(1, k), .012)
    for k in (92, 268 + 0): b = pol(.5, k, 3.02); M += orejas(pol(.27, k, 3.02), pol(1, k + 90), pol(1, k), .1, .23, .02, .07, "inox_usado")
    actuador_vaina(F, M, 92, .62, zp, L, pol(.5, 92, 3.02), .062); actuador_vaina(F, M, 180 - 8, 1.08, zp, L, pol(1.02, 176, 3.2), .055, motor=-1); M += orejas(Bf(3.2) - pol(.2, 0), Y, -X, .1, .1, .02, .07, "inox_usado")
    M += [calco_t(T, "hollin_1", 40, .32, .2, .05)][:0] + [calco("placa_motor", (.02, -.7505, 2.79), (0, -1, 0), .09), calco_cil("lh2", 1, 0, 0, .1)][:1] + [poner(calco_cil("lh2", .253, gr(200), 3.32, .07), Matrix.Translation((fx, 0, 0))), poner(calco_cil("lox", .222, gr(-35), 2.83, .07), Matrix.Translation((ox, 0, 0))), poner(calco_cil("quemadura_1", .256, gr(150), 3.32, .24), Matrix.Translation((fx, 0, 0)))] + tarjeta(pol(.62, 158, 2.44), .06, "plastico_rojo", pol(1, 158))
    return cerrar(id, F, M, zp)

def motor_baguala():
    id = "motor_baguala"; D, L = medidas(id); T = Tobera(2.43, .262, 2.95, .37, .36, .32, an=33, ae=10, n=24); zp = 4.5; zi = T.zi; zj = 2.42; F, M = Grupo(), Grupo()
    # ---- campana ablativa gruesa: cinta de silice/fenolica con sobrebobinado de fibra
    M += [T.interior([(zj, "ablativo_quemado"), (2.9, "tobera_negra"), (3.2, "hollin"), (9, "tobera_cobre")], 80)] + T.inyector(lados=40)
    w = lambda z: .05 + .035 * (z / zj) ** 2; E = [(T.r(z) + w(z), z) for z in np.linspace(0, zj, 13)]
    M += [torno("ab", E[:8], "fibra_vidrio", 80), torno("ab2", E[7:], "pintura_crema", 80), torno("lb", [(T.re, 0), (T.re + .05, 0)], "ablativo_quemado", 80)] + [aro(T.r(z) + w(z) - .004, z, .012, h, m, 80, inc=-.34) for z, h, m in ((.05, .08, "carbono_mate"), (.42, .06, "fibra_vidrio_verde"), (.84, .06, "fibra_vidrio_verde"), (1.27, .06, "fibra_vidrio_verde"), (1.7, .05, "fibra_vidrio_verde"), (2.1, .05, "fibra_vidrio_verde"))]
    # ---- camara regenerativa con nervaduras y brida de campana
    M += brida_iny(T.r(zj) + .05, zj + .03, .1, .09, 48, .013, raros=(7, 8), lados=72) + [torno("c", T.ext(zj + .07, zi - .04, .035, .04), "inconel", 64)] + [aro(T.r(z) + .036, z, .026, .034, "inconel", 64, inc=-g) for z, g in ((2.62, .6), (2.76, .5), (2.89, .3), (3.04, 0), (3.2, -.3))] + [colector(T.r(2.52) + .09, 2.56, .06, .08, 60, "inconel", 56, 12), colector(.45, zi - .12, .065, .085, 20, "inconel", 48, 12)]
    M += brida_iny(.42, zi + .03, .1, .12, 36, .015, raros=(3, 20)) + [torno("do", [(.5, zi + .09), (.49, zi + .15), (.42, zi + .26), (.28, zi + .34), (.2, zi + .37), (.18, zi + .46), (.24, zi + .5), (0, zi + .5)], "aluminio", 56), nervios(12, [(.17, zi + .48), (.27, zi + .36), (.46, zi + .24), (.495, zi + .14), (.38, zi + .2), (.18, zi + .32)], .024, "aluminio", 15, .003)]
    f, m = cardan((0, 0, zp), .36, arriba=.2, abajo=zp - zi - .5, n=12); M += m; F += f + [cil((0, 0, zp + .2), Z, .24, .04, "inox_usado", 40, .006)] + bastidor(zp + .23, .19, L, .52, .042, w=.14, h=.08, tor=32, tr=.015)
    # ---- turbobombas: hidrogeno (0) y oxigeno (180)
    hx, ox = .8, -.76; Bh = lambda z, r=0, a=0: Vector((hx, 0, 0)) + pol(r, a, z); Bo = lambda z, r=0, a=0: Vector((ox, 0, 0)) + pol(r, a, z)
    M.append(tp(Bh(2.72), Z, [(.15, 0), (.2, .02), (.27, .06), (.29, .1), (.29, .24), (.26, .28), (.18, .3), (.18, .38), (.27, .4), (.29, .44), (.29, .6), (.27, .63), (.29, .66), (.29, .84), (.25, .9), (.2, .96), (.17, 1.06), (.165, 1.2)], ["inconel"] * 6 + ["inox_usado"] * 2 + ["aluminio"] * 9, 40))
    M.append(tp(Bo(2.86), Z, [(.11, 0), (.16, .02), (.22, .05), (.24, .09), (.24, .2), (.2, .24), (.14, .26), (.14, .33), (.22, .35), (.24, .39), (.24, .6), (.2, .66), (.16, .72), (.15, .84), (.15, .94)], ["inconel"] * 5 + ["inox_usado"] * 2 + ["aluminio"] * 7, 40))
    vh = voluta(Bh(3.2), Z, .22, .06, .1, "espuma_blanca", sale=110, sal=.12, n=24, lados=14); vh2 = voluta(Bh(3.46), Z, .22, .05, .09, "aluminio", sale=250, sal=.02, n=22); vo = voluta(Bo(3.34), Z, .18, .055, .095, "aluminio", sale=-70, sal=.12, n=24); M += vh + vh2 + vo + [colector(.27, 2.92, .055, .085, -110, "inconel", 36, 12, (hx, 0)), colector(.22, 3.0, .05, .075, -60, "inconel", 32, 12, (ox, 0))]
    for B, l in ((Bh, ((2.73, .16, .1, 24), (3.06, .2, .07, 26), (3.62, .23, .06, 24), (3.9, .165, .06, 18))), (Bo, ((2.87, .13, .08, 20), (3.16, .16, .06, 22), (3.55, .16, .07, 20), (3.78, .15, .055, 16)))):
        for z, r, w_, n in l: M += brida(B(z), Z, r, n, R=r + w_, e=.02, lados=36, raros=(4, 5))
    # generador de gas entre las dos turbinas (atras) con conductos a ambas
    g = pol(.72, -90, 3.02); M += [tp(g - Z * .2, Z, [(0, 0), (.06, 0), (.12, .04), (.14, .1), (.14, .38), (.19, .39), (.19, .45), (.12, .46), (.1, .53), (.04, .56), (0, .56)], ["inconel"] * 4 + ["inox_usado"] * 3 + ["inconel"] * 3, 28), tornillos(g + Z * .25, Z, .165, 14, .011), cordon(g + Z * .05, Z, .14, "acero_oscuro", 28, .03)]
    M += cano([g - Z * .12, g + Vector((.3, .0, -.12)), Vector((hx - .1, -.62, 2.92)), Vector((hx - .1, -.3, 2.92))], .09, "inconel", 16, 1.4, ms="titanio_quemado") + cano([g - Z * .1 , g + Vector((-.3, .0, -.1)), Vector((ox + .1, -.56, 3.0)), Vector((ox + .1, -.24, 3.0))], .075, "inconel", 16, 1.4, ms="titanio_quemado") + [vendaje([Vector((hx - .12, -.55, 2.92)), Vector((hx - .12, -.36, 2.92))], 0, 1, .092, "kevlar", 16)][:0]
    M += linea([g + Vector((.05, 0, .36)), g + Vector((.05, -.05, .55)), Vector((.6, -.55, 3.6)), Bh(3.5, .28, -100)], .03, "inox_pulido", 10) + linea([g + Vector((-.05, 0, .36)), g + Vector((-.05, -.05, .5)), Vector((-.55, -.5, 3.5)), Bo(3.4, .22, -90)], .028, "inox_usado", 10) + valvula(g + Vector((.05, -.045, .5)), Z, .027, (-.3, -1, 0), "aluminio", la=.14, bri=False)
    # ---- escapes de turbina: bajan por los costados de la campana
    for B, r, x, z0, lim in ((Bh, .155, 1, 2.72, 1.42), (Bo, .115, -1, 2.86, 1.5)):
        c = lambda z: Vector((x * (T.r(z) + w(z) + .03 + r), 0, z)); q = [B(z0), B(z0 - .16), c(2.05) + Vector((x * .03, 0, 0)), c(1.75), c(lim)]; Q = redondo(q, .4, 4)[0]; M += [tubo("ex", tramo(Q, 0, .62), r, "inconel", 24, tapas=False), tubo("ex", tramo(Q, .62, 1), r, "hollin", 24, tapas=False), cordon(*en(Q, .62), r, "titanio_quemado", 24, .04), poner(torno("in", [(r * .95, .3), (r * .95, 0), (r * 1.06, 0), (r * 1.06, .025), (r, .025)], ["hollin", "acero_oscuro", "acero_oscuro", "acero_oscuro"], 24), eje_m(Q[-1], Q[-2] - Q[-1]))] + abraz(en(Q, .66)[0], en(Q, .66)[1], r * 1.02, "inox_usado", Y) + [bloque(Vector((x * (T.r(1.62) + w(1.62) + .02), 0, 1.62)), (.09, .16, .06), "inox_usado", b=.006)] + fuelle_en(B(z0 - .03), -Z, r * 1.03, .12, 5, 24)
    # ---- alta presion: H2 aislado con espuma a la campana, O2 al domo
    q = [vh.p, vh.p + vh.d * .14, pol(.95, 52, 2.95), pol(.8, 58, 2.6), pol(T.r(2.56) + .15, 60, 2.56)]; c = cano(q, .1, "espuma_blanca", 18, 1.3, sold=False); M += c + valvula(q[1].lerp(q[2], .55), q[2] - q[1], .1, pol(1, 40, .2), "aluminio", la=.36, n=14) + brida(vh.p, vh.d, .1, 14)
    q = [vo.p, vo.p + vo.d * .1, pol(.86, 236, 3.62), pol(.6, 244, zi + .24), pol(.3, 244, zi + .24)]; M += cano(q, .095, "inox_usado", 18, 1.3, bri="a", n=14) + valvula(q[2].lerp(q[1], .4), q[2] - q[1], .09, pol(1, 230, .3), "aluminio", la=.32, n=14)
    # ---- entradas aisladas
    q = entrada(F, M, (hx, 0), zp, L, .165, .16, m="espuma_blanca", baja=zp - 3.93, sube=.12, n=16); q = entrada(F, M, (ox, 0), zp, L, .15, .16, baja=zp - 3.81, sube=.12, n=16); M += [tp((hx, 0, 3.96), Z, [(.168, 0), (.2, .02), (.2, .36), (.168, .38)], "espuma_blanca", 32)]
    for k in (128, 232):
        a, b = pol(.95, k, L - .13), pol(.72, k, 3.45); t = pol(1, k + 90); c, s = actuador(a, b, .08, .42, .4, "aluminio", "inox_pulido", t, lado=pol(1, k)); F += c; M += s
        F += [barra("q", a, pol(.56, k + g_, L - .04), .03, "acero_estructura", 10) for g_ in (-20, 0, 20)] + orejas(a + Z * .11, t, -Z, .12, .11, .024, .1, "acero_estructura"); M += orejas(pol(.45, k, 3.45), t, pol(1, k), .13, .27, .024, .1, "inox_usado")
    # ---- electronica, mazos, lineas
    M += caja_e(pol(.6, 90, 3.2), (.34, .42, .14), "pintura_blanca", (0, 0, 1), pol(1, 90), 5) + [bloque(pol(.5, 90, 3.2), (.2, .1, .2), "inox_usado")] + mazo([pol(.64, 88, 3.0), pol(.72, 70, 2.86), pol(.9, 40, 3.0), Bh(3.3, .36, 60), Bh(3.7, .28, 60)], .013, 5, ("plastico_negro", "goma"), atar=6) + mazo([pol(.64, 92, 3.0), pol(.7, 115, 2.85), pol(.72, 150, 2.95), Bo(3.2, .32, 100), Bo(3.6, .24, 90)], .013, 5, ("plastico_negro", "goma"), atar=6) + mazo([pol(.62, 90, 3.4), pol(.6, 110, 3.7), pol(.56, 160, 3.92), pol(.56, 210, 3.95), pol(.6, 240, 3.9)], .011, 4, atar=6)
    M += rodeo(.56, (110, 3.32), (200, 3.15), 3.0, .016, "inox_pulido", .42, grapas=3) + rodeo(.6, (300, 3.3), (60, 3.2), 3.42, .014, "cobre", .42, grapas=3) + rodeo(.58, (320, 3.1), (140, 2.95), 2.86, .015, "inox_usado", .36, largo=True, grapas=4)
    for k, z in ((75, 3.36), (160, 3.4), (285, 3.38), (330, 3.0)): M += sensor(pol(T.r(z) + .036, k, z), pol(1, k), .016)
    M += [calco_t(T, "hollin_1", 30, .22, .5, .062), calco_t(T, "hollin_0", 160, .24, .4, .062), calco_t(T, "serie_4", 60, .64, .16, .055), calco_t(T, "no_tocar", 240, .64, .13, .055), calco_t(T, "quemadura_0", 5, 1.12, .6, .06), calco_t(T, "quemadura_1", 178, 1.2, .5, .06), poner(calco_cil("lh2", .294, gr(20), 3.47, .1), Matrix.Translation((hx, 0, 0))), calco("placa_motor", pol(.6712, 90, 3.29), pol(1, 90), .1)] + tarjeta(pol(.95, 52, 2.85), .08, "plastico_rojo", pol(1, 52))
    return cerrar(id, F, M, zp)

def motor_nevada():
    id = "motor_nevada"; D, L = medidas(id); T = Tobera(2.0, .19, 2.1, .27, .22, .2, an=36, ae=8, n=24); zp = 3.0; zi = T.zi; F, M = Grupo(), Grupo(); zm = 1.0; zf = 1.24
    # ---- campana de tubos soldados con zunchos; el colector de escape de turbina la parte en dos
    M += [T.interior([(.06, "hollin"), (1.0, "tobera_canales"), (1.85, "tobera_negra"), (2.2, "hollin"), (9, "tobera_cobre")], 72)] + T.inyector(lados=32)
    M += [pared_tubos(ralear(T.ext(.05, zm - .08, .004), 2), 120, "inox_usado", .7, 3), pared_tubos(ralear(T.ext(zm + .1, zi - .04, .004), 2), 120, "inox_usado", .7, 3), labio(1.0, .034, .055, "inconel", 72)]
    M += [aro(T.r(z) + .022, z, .032, .04, m, 64, inc=-g) for z, m, g in ((.2, "inox_usado", .25), (.4, "inox_usado", .3), (.6, "aluminio", .35), (.78, "inox_usado", .4), (1.42, "inconel", .5), (1.6, "inconel", .55), (1.78, "inconel", .6), (1.95, "inconel", .6), (2.12, "inox_usado", 0), (2.28, "inox_usado", 0))]
    M += [colector(T.r(zm) + .1, zm, .062, .092, 228, "inconel", 64, 12), torno("fa", [(T.r(zm - .14) + .022, zm - .14), (T.r(zm) + .05, zm - .075)], "inconel", 64), torno("fb", [(T.r(zm) + .05, zm + .075), (T.r(zm + .13) + .02, zm + .13)], "inconel", 64), colector(T.r(zf) + .062, zf, .042, .058, 38, "inox_usado", 56, 12)]
    # ---- cabezal: brida, domo de LOX con costillas y cojinete de cardan
    M += brida_iny(T.rc + .05, zi + .02, .075, .09, 30, .012, raros=(4, 17)) + [torno("d", [(.33, zi + .065), (.32, zi + .12), (.25, zi + .2), (.15, zi + .24), (.13, zi + .28)], "aluminio", 48), nervios(10, [(.13, zi + .27), (.2, zi + .235), (.32, zi + .13), (.24, zi + .13), (.13, zi + .19)], .016, "aluminio", 18, .002)]
    f, m = cardan((0, 0, zp), .28, arriba=.16, abajo=zp - zi - .28, n=10); M += m; F += f + [cil((0, 0, zp + .16), Z, .17, .03, "inox_usado", 36, .005)] + bastidor(zp + .18, .14, L, .4, .03, w=.11, h=.06, tor=28, tr=.012)
    hx, ox = .68, -.62; Bh = lambda z, r=0, a=0: Vector((hx, 0, 0)) + pol(r, a, z); Bo = lambda z, r=0, a=0: Vector((ox, 0, 0)) + pol(r, a, z)
    # ---- turbobomba axial de hidrogeno (larga y fina, con la carcasa de estatores zunchada)
    M.append(tp(Bh(1.62), Z, [(.1, 0), (.15, .01), (.19, .04), (.2, .08), (.2, .2), (.17, .23), (.12, .25), (.12, .3), (.16, .32), (.185, .36), (.185, .46), (.16, .49), (.15, .52), (.15, .82), (.165, .84), (.165, .9), (.13, .96), (.115, 1.02), (.11, 1.1)], ["inconel"] * 6 + ["inox_usado"] * 2 + ["aluminio"] * 10, 36))
    M += [mover(aro(.15, 1.62 + z, .014, .02, "aluminio", 36), (hx, 0, 0)) for z in (.56, .62, .68, .74, .8)] + [mover(nervios(12, [(.14, 1.62 + .52), (.158, 1.62 + .52), (.158, 1.62 + .82), (.14, 1.62 + .82)], .008, "aluminio"), (hx, 0, 0))]
    # ---- turbobomba centrifuga de LOX
    M.append(tp(Bo(1.92), Z, [(.09, 0), (.15, .01), (.18, .04), (.18, .13), (.15, .16), (.11, .18), (.11, .24), (.17, .26), (.19, .3), (.19, .42), (.16, .47), (.12, .52), (.105, .6), (.1, .74)], ["inconel"] * 5 + ["inox_usado"] * 2 + ["aluminio"] * 6, 36))
    vh = voluta(Bh(2.03), Z, .15, .045, .075, "aluminio", sale=75, sal=.08, n=24, lados=12); vo = voluta(Bo(2.28), Z, .145, .045, .075, "aluminio", sale=-55, sal=.08, n=24, lados=12); M += vh + vo + [colector(.19, 1.76, .035, .05, 120, "inconel", 32, 10, (hx, 0)), colector(.175, 2.0, .035, .05, 90, "inconel", 32, 10, (ox, 0))]
    for B, l in ((Bh, ((1.86, .13, .06, 22), (2.13, .16, .05, 24), (2.48, .155, .045, 24), (2.71, .11, .05, 16))), (Bo, ((2.13, .12, .055, 20), (2.41, .16, .045, 22), (2.65, .1, .05, 14)))):
        for z, r, w, n in l: M += brida(B(z), Z, r, n, R=r + w, e=.014, lados=32, raros=(3, 4))
    # ---- generador de gas colgado de la turbina de hidrogeno
    g = pol(.78, -34, 1.62); M += [tp(g - Z * .12, Z, [(0, 0), (.05, 0), (.085, .03), (.095, .07), (.095, .24), (.13, .25), (.13, .29), (.085, .3), (.06, .35), (0, .36)], ["inconel"] * 4 + ["inox_usado"] * 3 + ["inconel"] * 2, 26), tornillos(g + Z * .17, Z, .113, 12, .008), cordon(g + Z * .04, Z, .096, "titanio_quemado", 26, .05)] + cano([g + Z * .02, g + Vector((-.02, .2, .02)), Bh(1.76, .2, -70)], .05, "inconel", 14, ms="titanio_quemado")
    M += linea([g + Z * .23, g + Vector((.02, -.03, .4)), Bh(2.16, .26, -60), Bh(2.05, .2, -60)], .018, "inox_pulido", 8) + linea([g + Vector((-.05, 0, .2)), g + Vector((-.09, -.06, .32)), pol(.62, -80, 2.2), pol(.58, -120, 2.38), Bo(2.3, .22, -100)], .017, "inox_usado", 8) + valvula(g + Vector((.012, -.022, .33)), Z, .017, (.6, -1, 0), "aluminio", la=.09, bri=False)
    # ---- cruce: escape de la turbina de H2 rodea la campana, mueve la turbina de LOX y termina en el colector
    q = [Bh(1.63), Bh(1.5)] + [pol(T.r(1.5) + .2, a, 1.47) for a in range(-28, -146, -14)] + [Bo(1.6, .02, -60), Bo(1.93)]; Q = suave_cr(q, 3); M += [tubo("cr", Q, .075, "inconel", 18, tapas=False)] + [x for t in (.2, .5, .8) for x in [cordon(*en(Q, t), .075, "titanio_quemado", 18, .05)]] + fuelle_en(en(Q, .34)[0], en(Q, .34)[1], .078, .1, 6, 20) + fuelle_en(en(Q, .66)[0], en(Q, .66)[1], .078, .1, 6, 20)
    q = [Bo(2.0, .22, 130), Bo(2.0, .34, 140), pol(1.0, 196, 1.62), pol(T.r(zm) + .17, 210, 1.22), pol(T.r(zm) + .16, 226, zm + .02)]; c = cano(q, .078, "inconel", 18, 1.6, bri="a", n=14, ms="titanio_quemado"); M += c + [tp(en(c.Q, .2)[0], en(c.Q, .2)[1], [(.078, 0), (.115, .02), (.115, .22), (.078, .24)], "inox_usado", 24)] + brida(en(c.Q, .2)[0], en(c.Q, .2)[1], .08, 14)
    # ---- alta presion: H2 al colector de tubos, O2 al domo; las dos valvulas principales
    q = [vh.p, vh.p + vh.d * .07, pol(.78, 40, 1.9), pol(.83, 39, 1.5), pol(T.r(zf) + .14, 38, zf + .02)]; M += cano(q, .058, "inox_usado", 16, 1.4, bri="a", n=12) + valvula(pol(.8, 39.5, 1.74), q[3] - q[2], .054, pol(1, 60), "aluminio", la=.24, n=12) + [vendaje(redondo(q, .08)[0], .72, .84, .058, "cinta_plata", 14)]
    q = [vo.p, vo.p + vo.d * .08, pol(.52, 250, 2.42), pol(.45, 250, zi + .17), pol(.2, 250, zi + .17)]; M += cano(q, .06, "inox_usado", 16, 1.3, bri="a", n=12) + valvula(q[2].lerp(q[1], .35), q[2] - q[1], .056, pol(1, 255, .3), "aluminio", la=.24, n=12)
    # ---- entradas de baja presion
    entrada(F, M, (hx, 0), zp, L, .115, .14, baja=zp - 2.73, sube=.1, n=14); entrada(F, M, (ox, 0), zp, L, .1, .14, baja=zp - 2.67, sube=.1, n=14)
    # ---- tanque esferico de arranque, abrazado por flejes
    c = pol(.66, 92, 2.02); R = .275; M += [esfera("st", R, "titanio", tuple(c), 36), poner(torno("eq", [(R - .002, -.02), (R + .009, -.012), (R + .009, .012), (R - .002, .02)], "titanio_quemado", 36), Matrix.Translation(c)), cil(c + Z * R * .98, Z, .035, .05, "inox_usado", 14)] + [poner(torno("fl", [(R + .003, -.018), (R + .008, -.018), (R + .008, .018), (R + .003, .018)], "inox_usado", 36), Matrix.Translation(c) @ Matrix.Rotation(gr(90), 4, "X") @ Matrix.Rotation(gr(g_), 4, "Y")) for g_ in (32, -32)]
    M += [barra("so", c + pol(R * .95, 92 + s * 118, dz), pol(T.r(2.02 + dz * 1.2) + .03, 92 + s * 26, 2.02 + dz * 1.25), .016, "inox_usado", 8) for s in (-1, 1) for dz in (-.1, .14)] + linea([c + Z * (R + .05), c + Z * (R + .12), pol(.6, 50, 2.36), Bh(1.98, .24, 110), Bh(1.8, .2, 110)], .02, "inox_pulido", 8) + valvula(c + Vector((.02, 0, R + .1)), (.4, -.2, .4), .016, (0, 1, .4), "aluminio", la=.08, bri=False)
    # ---- caja de control electrico y paquete de instrumentos
    M += caja_e(pol(.6, 268, 2.05), (.32, .36, .15), "pintura_gris_osc", (0, 0, 1), pol(1, 268), 5) + caja_e(pol(.53, 308, 2.0), (.2, .22, .1), "pintura_crema", (0, 0, 1), pol(1, 308), 3) + [barra("sb", pol(.5, 268 + s, 2.05 + z), pol(T.r(2.05 + z) + .03, 268 + s * .5, 2.05 + z), .014, "inox_usado", 6) for s in (-13, 13) for z in (-.1, .1)]
    M += mazo([pol(.62, 270, 1.86), pol(.72, 285, 1.78), pol(.82, 320, 1.9), Bh(2.2, .27, -60), Bh(2.55, .24, -40)], .01, 5, ("plastico_negro", "goma"), atar=6) + mazo([pol(.62, 264, 1.86), pol(.7, 245, 1.76), pol(.74, 215, 1.85), Bo(2.2, .3, 220), Bo(2.5, .22, 200)], .01, 5, ("plastico_negro", "goma"), atar=6) + mazo([pol(.62, 268, 2.24), pol(.52, 262, 2.45), pol(.44, 225, 2.52), pol(.43, 170, 2.5), pol(.46, 120, 2.48)], .009, 4, atar=6)
    M += rodeo(.4, (60, zi - .1), (200, 2.42), 2.36, .011, "inox_pulido", .3) + rodeo(.43, (300, 2.42), (30, 2.3), 2.3, .01, "cobre", .3) + rodeo(.46, (240, 2.3), (70, 2.24), 2.2, .012, "inox_usado", .3, largo=True, grapas=4)
    for k in (-52, -128): a, b = pol(.66, k, L - .1), pol(.5, k, 2.2); t = pol(1, k + 90); c, s = actuador(a, b, .055, .44, .4, "aluminio", "inox_pulido", t, lado=pol(1, k)); F += c; M += s; F += [barra("q", a, pol(.43, k + g_, L - .03), .02, "acero_estructura", 8) for g_ in (-20, 0, 20)] + orejas(a + Z * .083, t, -Z, .08, .083, .016, .065, "acero_estructura"); M += orejas(pol(.3, k, 2.2), t, pol(1, k), .09, .2, .016, .065, "inox_usado")
    for k, z in ((20, 2.36), (145, 2.4), (285, 2.38)): M += sensor(pol(T.rc + .02, k, z), pol(1, k), .012)
    M += [calco_t(T, "hollin_1", 30, .3, .4, .036), calco_t(T, "hollin_0", 200, .3, .4, .036), poner(calco_cil("lh2", .187, gr(-10), 2.03, .07), Matrix.Translation((hx, 0, 0))), poner(calco_cil("lox", .192, gr(195), 2.28, .06), Matrix.Translation((ox, 0, 0))), calco("placa_motor", pol(.6755, 268, 2.13), pol(1, 268), .08), calco_t(T, "serie_4", 340, .5, .1, .036), calco_t(T, "cuidado_caliente", 120, .5, .09, .036)] + tarjeta(pol(.8, 39.5, 1.62), .06, "plastico_rojo", pol(1, 39))
    return cerrar(id, F, M, zp)

def motor_boreal():
    id = "motor_boreal"; D, L = medidas(id); T = Tobera(2.14, .064, 3.1, .1, .1, .15, an=42, ae=7, n=28); zp = 3.84; zi = T.zi; F, M = Grupo(), Grupo(); zj = 2.4; e = .008
    # ---- extension enorme de carbono en tres conos (A fijo, B y C desplegables) con sus anillos de union
    M += [T.interior([(zj, "carbono_carbono"), (2.85, "tobera_canales"), (3.02, "tobera_negra"), (3.16, "hollin"), (9, "tobera_cobre")], 88)] + T.inyector(lados=24)
    M += [torno("x0", T.ext(0, .1, e), "hollin", 88), torno("x1", T.ext(.1, 1.02, e), "carbono_carbono", 88), torno("x2", T.ext(1.02, 1.84, e, .012), "carbono_mate", 80), torno("x3", T.ext(1.84, zj, .012), "carbono_carbono", 72)]
    M += [aro(T.r(z) + .006, z, w, h, m, 80, inc=-g) for z, w, h, m, g in ((.012, .012, .024, "carbono_mate", .15), (1.02, .02, .05, "carbono_mate", .3), (1.84, .022, .05, "titanio", .4), (zj, .034, .05, "titanio", .55))] + [tornillos((0, 0, z + h), Z, T.r(z) + w, n, .006) for z, h, w, n in ((1.02, .025, .014, 48), (1.84, .025, .016, 44), (zj, .025, .022, 40))] + [cordon((0, 0, z), Z, T.r(z) + e, "carbono_mate", 88, .003) for z in (.36, .7, 1.4)]
    # ---- campana corta de tubos con colectores
    M += [pared_tubos(ralear(T.ext(zj + .03, zi - .02, .003), 2), 90, "inox_usado", .7, 3), colector(T.r(2.52) + .034, 2.52, .026, .036, 30, "inox_usado", 56, 10), colector(T.rc + .035, zi - .05, .022, .03, 60, "inox_usado", 36, 10)] + [aro(T.r(z) + .01, z, .014, .02, "inconel", 48, inc=-.5) for z in (2.66, 2.79, 2.91, 3.0)]
    # ---- cabezal de la camara con encendedor de chispa y cono del cardan
    M += brida_iny(T.rc + .02, zi + .01, .045, .055, 20, .008, raros=(6,), lados=40) + [torno("d", [(.165, zi + .037), (.16, zi + .07), (.12, zi + .12), (.075, zi + .14), (.06, zi + .16), (.06, zi + .2), (.1, zi + .24)], "aluminio", 40), nervios(8, [(.06, zi + .2), (.07, zi + .14), (.158, zi + .075), (.11, zi + .07), (.05, zi + .12)], .01, "aluminio", 10)]
    f, m = cardan((0, 0, zp), .2, arriba=.11, abajo=zp - zi - .24, n=8); M += m; F += f + [cil((0, 0, zp + .11), Z, .11, .02, "titanio", 28, .003)] + bastidor(zp + .125, .09, L, .24, .018, "titanio", w=.07, h=.035, tor=20, tr=.008)
    # ---- turbobomba con caja de engranajes: dos cuerpos en paralelo unidos por una tapa lobulada
    P = lambda x, y, z: Vector((x, y, z)); c1, c2 = Vector((.4, 0, 3.24)), Vector((.4, 0, 2.99)); lob = []
    for c, r, a0, a1 in ((c1, .125, -25, 205), (c2, .1, 155 + 0, 385)): lob += [(c.x + r * math.cos(gr(a)), c.z + r * math.sin(gr(a))) for a in np.linspace(a0, a1, 12)]
    M += [mover(placa("gb", lob, .1, "aluminio", "XZ", .008), (0, -.02, 0)), fila_tornillos([(x + (.4 - x) * .1, -.07, z + (3.12 - z) * .07) for x, z in lob[1::2]], (0, -1, 0), .0075, raros=(3,)), mover(placa("gt", [(x + (.4 - x) * .22, z + (3.12 - z) * .16) for x, z in lob], .02, "aluminio", "XZ", .004), (0, -.075, 0))]
    M.append(tp(c1 + Y * .03, Y, [(0, 0), (.115, 0), (.115, .03), (.09, .04), (.09, .07), (.135, .08), (.14, .1), (.14, .15), (.11, .17), (.11, .19), (.135, .2), (.135, .25), (.1, .28), (.065, .3), (.06, .36)], "aluminio", 32)); M.append(tp(c1 - Y * .07, -Y, [(.05, 0), (.075, .0), (.085, .02), (.085, .1), (.06, .13), (0, .135)], "inconel", 28))
    M.append(tp(c2 + Y * .03, Y, [(0, 0), (.085, 0), (.085, .02), (.07, .03), (.07, .05), (.1, .06), (.105, .08), (.105, .12), (.075, .15), (.05, .17), (.045, .24)], "inox_usado", 28))
    vh = voluta(c1 + Y * .22, Y, .11, .02, .038, "aluminio", giro=200, sal=.05, n=20, lados=10); vo = voluta(c2 + Y * .13, Y, .085, .018, .034, "inox_usado", giro=30, sal=.05, n=20, lados=10); M += vh + vo
    M += tornillos_par(c1 + Y * .175, Y, .125, 18, .006, .012) + tornillos_par(c2 + Y * .045, Y, .078, 14, .005, .01) + [tornillos(c1 - Y * .17, -Y, .07, 10, .006)]
    M += [barra("sp", c1 + Vector((-.1, y, z)), pol(T.rc + .035, a, zi - .03 + z), .012, "titanio", 8) for y, z, a in ((-.05, .04, -25), (.05, .04, 25))] + [barra("sp", c2 + Vector((-.08, y, 0)), pol(T.r(2.95) + .02, a, 2.95), .012, "titanio", 8) for y, a in ((-.04, -14), (.04, 14))]
    # ---- circuito expansor: bomba -> camisa inferior -> camisa superior -> turbina -> inyector
    q = [vh.p, vh.p + vh.d * .04, P(.62, .3, 3.0), P(.6, .32, 2.7), pol(T.r(2.52) + .06, 30, 2.52)]; M += cano(q, .032, "inox_usado", 14, 1.8, bri="a", n=8) + [vendaje(redondo(q, .06)[0], .5, .72, .032, "mli_plata", 12)]
    q = [pol(T.rc + .06, 60, zi - .05), pol(.24, 66, zi - .05), P(.1, .3, 3.12), P(.2, -.24, 3.52), P(.4, -.24, 3.5), c1 - Y * .2 + Z * .1, c1 - Y * .13 + Z * .06]; q = [pol(T.rc + .05, -60, zi - .05), pol(.27, -58, zi - .05), P(.22, -.32, 3.32), P(.38, -.3, 3.32), c1 + Vector((0, -.2, .07)), c1 + Vector((0, -.12, .06))]; M += cano(q, .03, "inox_usado", 14, 1.6, bri="a", n=8) + [cordon(*en(redondo(q, .05)[0], .3), .031, "titanio_quemado", 14, .1)]
    q = [c1 + Vector((-.04, -.13, .06)), c1 + Vector((-.08, -.18, .16)), P(.2, -.12, zi + .1), pol(.13, -40, zi + .1)]; M += cano(q, .03, "inox_usado", 14, 1.4) + valvula(q[1].lerp(q[2], .5), q[2] - q[1], .027, (0, -.3, 1), "aluminio", la=.12, n=8)
    # LOX: bomba -> valvula reguladora de mezcla -> domo
    q = [vo.p, vo.p + vo.d * .04, P(.2, .36, 3.12), P(.12, .34, zi + .13), P(.05, .1, zi + .14)]; M += cano(q, .028, "inox_usado", 14, 1.6, bri="a", n=8) + valvula(q[2].lerp(q[3], .35), q[3] - q[2], .026, (-.3, 1, 0), "laton", la=.12, n=8)
    # entradas
    q = entrada(F, M, (.34, .42), zp, L, .06, .1, baja=.08, sube=.06, n=10); M += cano([q, P(.34, .42, 3.5), P(.39, .42, 3.25), c1 + Y * .38], .058, "aluminio", 16, 1.3) + brida((.34, .42, zp - .1), Z, .06, 10)
    q = entrada(F, M, (.02, .42), zp, L, .046, .1, baja=.08, sube=.06, n=10); M += cano([q, P(.02, .42, 3.45), P(.2, .5, 3.0), P(.4, .42, 2.99), c2 + Y * .26], .044, "inox_usado", 14, 1.4) + brida((.02, .42, zp - .1), Z, .046, 10)
    # ---- mecanismo de despliegue: tres husillos de bolas con cadena de correas
    rh = T.r(zj) + .11; zt = 3.42
    for i, k in enumerate((75, 195, 315)):
        b = pol(rh, k, zj + .02); t = pol(rh, k, zt); M += [barra("hu", b, t, .013, "inox_pulido", 10), tp(b - Z * .05, Z, [(0, 0), (.028, .005), (.03, .04), (.03, .1), (.016, .12)], "aluminio", 16), bloque(pol(rh - .05, k, zj + .02), (.12, .05, .03), "titanio", pol(1, k), b=.004), tp(t - Z * .02, Z, [(.02, 0), (.045, 0), (.045, .012), (.036, .014), (.036, .03), (.045, .032), (.045, .044), (0, .044)], "aluminio", 20), bloque(t - Z * .05, (.08, .06, .03), "titanio", pol(1, k), b=.004)]
        M += [barra("br", t - Z * .05, pol(T.r(zi) + .05, k + s, zi - .03), .011, "titanio", 8) for s in (-24, 24)] + [barra("br", pol(rh, k, 2.9), pol(T.r(2.86) + .012, k, 2.86), .008, "titanio", 6), abraz(pol(rh, k, 2.9), Z, .014, "titanio", pol(1, k))[0]]
    B_ = [pol(rh + .001, k, zt + .001) for k in (75, 195, 315)]; M += [tubo("co", [a.lerp(b, .06), a.lerp(b, .94)], .006, "goma", 6) for a, b in ((B_[0], B_[1]), (B_[1], B_[2]))] + [cil(B_[1] + Vector((0, 0, .03)), Z, .036, .14, "aluminio_negro", 18, .005)] + conector(B_[1] + Z * .17, Z, .012)
    # ---- cajas de encendido, electrovalvulas, mazos
    M += caja_e(pol(.24, 150, 3.2), (.16, .15, .07), "pintura_blanca", (0, 0, 1), pol(1, 150), 2) + [barra("sc", pol(.2, 150 + s, 3.2), pol(T.r(3.2) + .02, 150 + s * .4, 3.2), .009, "titanio", 6) for s in (-14, 14)] + cable([pol(.24, 146, 3.12), pol(.26, 130, 3.06), pol(.22, 110, 3.16), pol(.15, 100, zi + .02)], .009, "cinta_plata", 8)
    for i, k in enumerate((235, 252, 269)): c = pol(.23, k, 3.27); M += [cil(c, Z, .021, .09, ("inox_usado", "aluminio", "inox_usado")[i], 12, .003), bloque(c - Z * .012, (.05, .05, .03), "aluminio", pol(1, k), b=.003)] + conector(c + Z * .09, Z, .008) + linea([c - Z * .03, pol(.25, k, 3.17), pol(.3, k - 12, 3.08), pol(T.r(2.9) + .03, k - 14, 2.92)], .006, ("inox_pulido", "cobre", "inox_pulido")[i])
    M += [barra("sv", pol(.2, 236, 3.25), pol(.2, 268, 3.25), .008, "titanio", 6), barra("sv", pol(.2, 252, 3.25), pol(T.rc + .03, 252, 3.25), .01, "titanio", 6)]
    M += mazo([pol(.26, 154, 3.12), pol(.34, 175, 2.98), pol(.36, 215, 2.95), pol(.34, 250, 3.02), pol(.34, 285, 3.1), c1 + Vector((-.06, -.2, .04))], .006, 4, atar=6) + mazo([pol(.25, 156, 3.29), pol(.27, 170, 3.45), pol(.24, 182, 3.56), pol(.13, 185, zp - .2), pol(.07, 185, zp - .16)], .005, 4, atar=4) + rodeo(.2, (20, 3.05), (170, 3.08), 3.1, .007, "inox_pulido", .1) + rodeo(.23, (290, 3.1), (100, 3.0), 3.04, .006, "cobre", .1)
    for k in (128, 232): a, b = pol(.4, k, L - .06), pol(.28, k, 3.3); t = pol(1, k + 90); c, s = actuador(a, b, .034, .5, .36, "aluminio", "inox_pulido", t, True, lado=pol(1, k)); F += c; M += s; F += [barra("q", a, pol(.25, k + g_, L - .02), .011, "titanio", 8) for g_ in (-22, 0, 22)] + orejas(a + Z * .05, t, -Z, .05, .05, .01, .042, "titanio"); M += orejas(pol(T.rc + .03, k, 3.3), t, pol(1, k), .06, .15, .01, .042, "titanio")
    M += [calco_t(T, "hollin_1", 30, .2, .34, e), calco_t(T, "hollin_0", 210, .2, .3, e), calco_t(T, "fragil", 60, 1.42, .16, .011), calco_t(T, "serie_4", 180, 1.42, .16, .011), calco_t(T, "no_tocar", 300, 1.42, .13, .011), calco_t(T, "rasponazo_1", 120, .8, .22, e), calco("placa_motor", c1 + Vector((0, -.0855, -.12)), (0, -1, 0), .04)] + tarjeta(P(.6, .32, 2.8), .045, "plastico_rojo", X)
    return cerrar(id, F, M, zp)

def motor_nucleo():
    id = "motor_nucleo"; D, L = medidas(id); T = Tobera(1.95, .0563, 2.6, .43, .42, .1, an=44, ae=8, n=28); zp = 5.98; zi = T.zi; F, M = Grupo(), Grupo(); zj = .95; e = .012
    # ---- tobera: falda de carbono y campana de tubos con zunchos
    M += [T.interior([(zj, "carbono_carbono"), (2.2, "tobera_canales"), (2.55, "tobera_negra"), (9, "grafito")], 80)] + [torno("pc", [(0, zi), (T.rc, zi)], "grafito", 40)]
    M += [torno("x0", T.ext(0, .1, e), "hollin", 80), torno("x1", T.ext(.1, zj, e, .016), "carbono_mate", 80)] + [aro(T.r(z) + .01, z, w, h, m, 80, inc=-.3) for z, w, h, m in ((.02, .02, .04, "carbono_mate"), (.48, .012, .03, "carbono_mate"), (zj - .03, .045, .04, "titanio"))] + [tornillos((0, 0, zj - .05), -Z, T.r(zj) + .036, 48, .008)]
    M += [pared_tubos(ralear(T.ext(zj + .07, 2.52, .004), 2), 110, "inox_usado", .7, 3), colector(T.r(zj + .04) + .045, zj + .04, .036, .055, 35, "inox_usado", 64, 12)] + [aro(T.r(z) + .018, z, .028, .036, "inconel" if i != 2 else "aluminio", 60, inc=-.6) for i, z in enumerate((1.2, 1.42, 1.64, 1.86, 2.06, 2.24, 2.4))]
    # garganta y convergente macizos, con las tomas de gas caliente para la turbina
    M += [torno("cv", [(T.rt + .03, 2.5), (T.rt + .05, 2.55), (T.rt + .06, 2.62), (.16, 2.7), (.3, 2.84), (.42, 2.93), (.5, 3.0), (.53, 3.05), (.53, 3.1)], "inconel", 56), nervios(14, [(T.rt + .04, 2.58), (.17, 2.69), (.44, 2.93), (.52, 3.02), (.47, 3.02), (.2, 2.84), (T.rt + .04, 2.74)][:0] or [(.1, 2.6), (.19, 2.62), (.47, 2.9), (.52, 3.0), (.4, 2.94), (.14, 2.7)], .016, "inconel", 12, .002)] + brida_iny(.5, 3.14, .1, .08, 40, .013, raros=(9, 10), lados=64)
    # ---- reactor: vasija con doce tambores de control que asoman del reflector
    z0, z1 = 3.18, 4.72; M += [torno("va", [(.5, z0), (.5, z1)], "aluminio", 64)] + brida_iny(.49, z1 + .035, .11, .07, 40, .013, raros=(22,), lados=64)
    for k in range(12):
        a = 30 * k + 15; c = pol(.475, a); giro = (a + 180 + 38 * (1 if k % 5 else 1.4)); M += [tp(c + Z * (z0 + .05), Z, [(0, 0), (.09, 0), (.118, .02), (.118, .07), (.108, .08), (.108, z1 - z0 - .2), (.118, z1 - z0 - .19), (.118, z1 - z0 - .13), (.09, z1 - z0 - .11), (0, z1 - z0 - .11)], ["inox_usado"] * 4 + ["aluminio"] + ["inox_usado"] * 4, 24)]
        M.append(mover(torno("ab", [(.1105, z0 + .16), (.1105, z1 - .2)], "grafito", 8, ang=(gr(a - 58 + 8 * (k % 3)), gr(a + 34 + 8 * (k % 3)))), c))
        # accionador del tambor sobre la brida superior
        d = pol(.545, a, z1 + .07); M += [tp(d, Z, [(.052, 0), (.052, .02), (.042, .03), (.042, .13), (.05, .14), (.05, .2), (.03, .22), (0, .22)], ["inox_usado"] * 2 + ["aluminio_negro" if k != 4 else "aluminio"] * 5, 16)] + conector(d + Z * .22, Z, .013) + [bloque(d + pol(.05, a, .08), (.03, .05, .06), "aluminio", pol(1, a))]
    M += [aro(.592, z, .012, .05, "titanio" if i != 1 else "inox_usado", 72) for i, z in enumerate((3.5, 3.95, 4.4))] + [bloque(pol(.612, 7 + 120 * i, z), (.05, .09, .06), "acero_oscuro", pol(1, 7 + 120 * i), b=.004) for i, z in enumerate((3.5, 3.95, 4.4))]
    M.append(tubo("mz", [pol(.6, a, z1 + .34) for a in range(0, 360, 10)], .016, "plastico_negro", 8, cerrado=True)); M += [cable([pol(.545, 30 * k + 15, z1 + .325), pol(.57, 30 * k + 12, z1 + .37), pol(.6, 30 * k + 6, z1 + .345)], .008, "goma", 5, 3)[0] for k in range(12)]
    # domo superior de la vasija
    M += [torno("do", [(.58, z1 + .07), (.5, z1 + .08), (.46, z1 + .14), (.36, z1 + .23), (.2, z1 + .29), (.12, z1 + .3)], "aluminio", 56)]
    # ---- blindaje de sombra: disco grueso enchapado con orejas de izaje
    zs = 5.06; M += [torno("bl", [(.1, zs), (.6, zs), (.655, zs + .04), (.67, zs + .07), (.67, zs + .3), (.655, zs + .33), (.58, zs + .37), (.1, zs + .37)], ["acero_oscuro", "acero_oscuro", "inox_usado", "pintura_crema", "inox_usado", "inox_usado", "inox_usado"], 64), tornillos((0, 0, zs + .37), Z, .5, 28, .012, raros=(5, 6)), tornillos((0, 0, zs + .37), Z, .3, 16, .012)] + [bloque(pol(.685, a, zs + .18), (.05, .1, .12), "acero_estructura", pol(1, a), b=.006) for a in (20, 140, 260)] + [ojo(pol(.72, a, zs + .18), pol(1, a + 90), .045, .03, "acero_estructura") for a in (20, 140, 260)]
    M += [barra("pa", pol(.5, 60 * k, z1 + .07), pol(.52, 60 * k + 30 * s, zs + .02), .02, "titanio", 8) for k in range(6) for s in (-1, 1)]
    # ---- bastidor de empuje: del borde del blindaje al cardan
    M += [barra("tr", pol(.6, 45 + 90 * k + s * 24, zs + .34), pol(.13, 45 + 90 * k + s * 12, zp - .2), .03, "titanio", 10) for k in range(4) for s in (-1, 1)] + [bloque(pol(.6, 45 + 90 * k + s * 24, zs + .37), (.09, .09, .05), "titanio", pol(1, 45 + 90 * k), b=.006) for k in range(4) for s in (-1, 1)]
    f, m = cardan((0, 0, zp), .32, arriba=.17, abajo=.18, n=12); M += m; F += f + [cil((0, 0, zp + .17), Z, .19, .03, "inox_usado", 36, .005)] + bastidor(zp + .19, .15, L, .5, .034, w=.12, h=.07, tor=32, tr=.013)
    # ---- turbobomba, linea de hidrogeno a la tobera, sangrado de gas caliente y escape de turbina
    tx = .36; B = lambda z, r=0, a=0: Vector((tx, 0, 0)) + pol(r, a, z); M.append(tp(B(5.45), Z, [(.05, 0), (.09, .01), (.12, .03), (.12, .1), (.08, .12), (.08, .15), (.12, .16), (.135, .18), (.135, .26), (.1, .3), (.075, .34), (.07, .4)], ["inconel"] * 4 + ["inox_usado"] * 2 + ["aluminio"] * 5, 32)); M += brida(B(5.585), Z, .085, 16, R=.135, e=.012, lados=28) + brida(B(5.72), Z, .1, 16, R=.155, e=.01, lados=28) + colector_en(B(5.5), .115, .025, .035, -40, "inconel", 28)
    v = voluta(B(5.67), Z, .105, .028, .05, "aluminio", sale=35, sal=.06, n=22, lados=12); M += v
    q = [v.p, v.p + v.d * .1, pol(.86, 33, 5.5), pol(.86, 34, 1.3), pol(T.r(zj + .04) + .16, 35, zj + .06)]; c = cano(q, .05, "inox_usado", 14, 1.8, bri="a", n=10); M += c + valvula(pol(.86, 33.5, 4.98), Z, .046, pol(1, 60), "aluminio", la=.2, n=10) + [vendaje(c.Q, .3, .36, .05, "cinta_plata", 14), vendaje(c.Q, .62, .74, .05, "mli_plata", 14)]
    for z in (4.4, 3.5, 2.4, 1.8): r0 = .6 if z > 3 else T.r(z) + .03; M += [barra("sp", pol(r0, 34, z), pol(.86, 34, z), .014, "inox_usado", 8)] + abraz(pol(.86, 34, z), Z, .052, "inox_usado", pol(1, 124))[:2]
    q = [pol(.33, -38, 2.88), pol(.62, -38, 2.98), pol(.74, -38, 3.2), pol(.74, -36, 5.3), pol(.6, -24, 5.5), B(5.5, .13, -40)]; c = cano(q, .036, "inconel", 12, 2, ms="titanio_quemado"); M += c + valvula(pol(.74, -37, 4.7), Z, .034, pol(1, -70), "inox_usado", la=.16, n=8) + [vendaje(c.Q, .08, .2, .037, "cinta_plata", 12)] + brida(q[0], (0.8, -.6, .3), .037, 8)
    for s, a in ((1, 150), (-1, 215)): q = [B(5.46, .02, 180), Vector((.1, .05 * s, 5.44)), pol(.45, a, 5.5), pol(.8, a, 5.35), pol(.82, a, 5.0)]; M += cano(q, .04, "inconel", 12, 1.5, ms="titanio_quemado") + [tp(pol(.82, a, 5.0), -Z, [(.04, 0), (.05, .02), (.05, .06), (.03, .09), (.045, .14), (.075, .21)], "inconel", 20), tp(pol(.82, a, 4.79), Z, [(.075, 0), (.03, .12), (0, .13)], "hollin", 20)] + abraz(pol(.82, a, 5.06), Z, .042, "inox_usado", -pol(1, a))
    # entrada de hidrogeno aislada
    entrada(F, M, (tx, 0), zp, L, .075, .13, m="aluminio", baja=zp - 5.84, sube=.1, n=12)
    for k in (110, 250): a, b = pol(.62, k, L - .1), pol(.52, k, zs + .42); t = pol(1, k + 90); c, s = actuador(a, b, .05, .5, .36, "aluminio", "inox_pulido", t, True, lado=pol(1, k)); F += c; M += s; F += [barra("q", a, pol(.52, k + g_, L - .03), .018, "acero_estructura", 8) for g_ in (-14, 0, 14)] + orejas(a + Z * .077, t, -Z, .08, .077, .015, .06, "acero_estructura"); M += orejas(pol(.52, k, zs + .36), t, Z, .08, .06, .015, .06, "titanio")
    # ---- instrumentacion nuclear, mazos, etiquetas
    M += [cil(pol(.66, a, 3.62), Z, .03, .5, "aluminio", 14, .006) for a in (90, 270)] + [x for a in (90, 270) for z in (3.7, 4.0) for x in abraz(pol(.66, a, z), Z, .031, "acero_oscuro", -pol(1, a))] + caja_e(pol(.58, 180, 5.62), (.24, .3, .1), "pintura_gris_osc", (0, 0, 1), pol(1, 180), 4)[:0]
    M += mazo([pol(.66, 90, 4.13), pol(.67, 86, 4.5), pol(.72, 78, 4.9), pol(.74, 78, 5.3), pol(.5, 90, 5.5), pol(.2, 100, 5.72), pol(.12, 110, 5.8)], .01, 4, ("plastico_negro", "goma"), atar=8) + mazo([pol(.6, 200, z1 + .35), pol(.72, 196, z1 + .4), pol(.75, 190, 5.2), pol(.6, 180, 5.5), pol(.25, 170, 5.7), pol(.12, 170, 5.8)], .012, 5, ("plastico_negro", "goma", "pintura_gris_osc"), atar=7)
    M += rodeo(.62, (160, 3.05), (300, 3.05), 2.98, .012, "inox_pulido", .5, grapas=3) + linea([pol(.53, 300, 3.06), pol(.7, 300, 3.1), pol(.7, 300, 4.9), pol(.72, 296, 5.3), pol(.5, 290, 5.45)], .012, "cobre")
    M += [calco_cil("radiacion", .671, gr(75), zs + .19, .17), calco_cil("radiacion", .671, gr(255), zs + .19, .17), calco_cil("peligro", .671, gr(200), zs + .19, .13), calco_cil("no_tocar", .671, gr(320), zs + .19, .1), calco_t(T, "hollin_1", 50, .22, .4, .014), calco_t(T, "hollin_0", 230, .2, .36, .014), calco_t(T, "serie_4", 330, .66, .14, .014), calco("placa_motor", pol(.708, 20, zs + .2), pol(1, 20), .07)][:7] + tarjeta(pol(.86, 33.5, 4.8), .07, "plastico_rojo", pol(1, 33))
    return cerrar(id, F, M, zp)

def motor_alba():
    id = "motor_alba"; D, L = medidas(id); T = Tobera(1.3, .0713, 1.42, .125, .1, .12, an=40, ae=8, n=24); zp = 1.93; zi = T.zi; F, M = Grupo(), Grupo(); zj = .98; e = .004
    # ---- campana de niobio irradiada, con costillas y zona azulada
    M += [T.interior([(.05, "hollin"), (zj, "niobio"), (1.36, "tobera_canales"), (9, "tobera_cobre")], 72)] + T.inyector(lados=28)
    M += [torno("x0", T.ext(0, .05, e), "hollin", 72), torno("x1", T.ext(.05, .5, e), "niobio", 72), torno("x2", T.ext(.5, .74, e), "titanio_quemado", 72), torno("x3", T.ext(.74, zj, e, .008), "niobio", 72)] + [aro(T.r(z) + e, z, w, h, "niobio", 72, inc=-g) for z, w, h, g in ((.012, .012, .022, .2), (.2, .014, .012, .3), (.4, .014, .012, .35), (.6, .014, .012, .45), (.79, .014, .012, .5))]
    # ---- brida, camara regenerativa con colector y abrazaderas
    r = T.r(zj); M += brida_iny(r, zj + .015, .05, .04, 40, .0075, raros=(6, 7, 20), lados=64) + [torno("c", T.ext(zj + .03, zi - .02, .016, .024), "inox_usado", 48), colector(T.r(1.05) + .034, 1.05, .022, .034, 40, "inox_usado", 48, 10)] + [aro(T.r(z) + .02, z, .012, .018, "inox_usado", 48, inc=-g) for z, g in ((1.16, .7), (1.26, .6), (1.34, .4))] + [cordon((0, 0, z), Z, T.r(z) + .023, "titanio_quemado", 40, .02) for z in (1.42, 1.53)]
    # ---- inyector con patas y anillo del cardan
    M += brida_iny(T.rc + .03, zi + .015, .05, .06, 24, .009, raros=(3,), lados=48) + [torno("d", [(.2, zi + .045), (.195, zi + .08), (.16, zi + .12), (.09, zi + .14), (.06, zi + .15), (.06, zi + .17), (0, zi + .17)], "aluminio", 40), nervios(8, [(.05, zi + .17), (.09, zi + .165), (.19, zi + .09), (.13, zi + .1), (.05, zi + .13)], .012, "aluminio", 5)]
    f, m = cardan((0, 0, zp), .2, arriba=.11, abajo=zp - zi - .17, n=8); M += m; F += f + [cil((0, 0, zp + .11), Z, .11, .018, "titanio", 28, .003)]
    F += [torno("ba", [(.4, L - .035), (.44, L - .035), (.44, L - .02), (.475, L - .015), (.475, L), (.4, L), (.4, L - .035)], "acero_estructura", 48, suave=25), tornillos((0, 0, L - .015), -Z, .457, 28, .007, raros=(9,))] + [barra("p", pol(.09, 45 + 90 * k + s * 14, zp + .125), pol(.42, 45 + 90 * k + s * 24, L - .025), .015, "titanio", 10) for k in range(4) for s in (-1, 1)]
    # manto termico plateado entre el cardan y las valvulas
    # ---- paquete de valvulas de bola en serie-paralelo (lo mas reconocible del costado)
    vx = .33; b = lambda x, y, z: Vector((vx + x, y, z)); M += [bloque(b(0, 0, 1.72), (.16, .34, .2), "aluminio", b=.012), bloque(b(.0, 0, 1.845), (.13, .28, .06), "aluminio_cepillado", b=.008), bloque(b(-.1, 0, 1.7), (.06, .2, .1), "acero_estructura", b=.006)]
    for y in (-.1, .1):
        for z in (1.675, 1.77): M += [cil(b(.08, y, z), X, .042, .05, "inox_usado", 20, .004), tornillos(b(.13, y, z), X, .032, 6, .004), cil(b(.13, y, z), X, .014, .012, "laton", 10)]
        M += [cil(b(0, y * 1.7, 1.72), (0, 1 if y > 0 else -1, 0), .05, .1, "aluminio_negro", 20, .006)] + conector(b(0, y * 1.7 + (.1 if y > 0 else -.1), 1.72), (0, 1 if y > 0 else -1, 0), .012)
    M += [tornillos(b(0, 0, 1.875), Z, .05, 6, .006), fila_tornillos([b(x, y, 1.875) for x in (-.05, .05) for y in (-.12, .12)], Z, .006)] + [barra("so", b(-.05, s * .12, 1.64), pol(T.r(1.55) + .025, s * 28, 1.55), .012, "inox_usado", 8) for s in (-1, 1)]
    # lineas del paquete al inyector y al colector
    q = [b(-.02, .08, 1.625), b(-.02, .08, 1.5), pol(.36, 38, 1.3), pol(T.r(1.05) + .08, 40, 1.06)]; c = cano(q, .022, "inox_pulido", 12, 1.8); M += c + brida(q[0] - Z * .02, Z, .023, 6) + [vendaje(c.Q, .5, .68, .022, "cinta_plata")]
    q = [b(-.06, -.08, 1.8), b(-.13, -.08, 1.8), Vector((.08, -.05, zi + .13))]; M += cano(q, .022, "inox_pulido", 12, 1.5)
    # ---- esfera de nitrogeno con regulador
    g = pol(.36, 165, 1.6); M += [bola(g, .13, "titanio", 30), poner(torno("eq", [(.1295, -.01), (.1345, -.005), (.1345, .005), (.1295, .01)], "titanio_quemado", 30), Matrix.Translation(g)), cil(g + Z * .125, Z, .018, .03, "inox_usado", 12), cil(g - Z * .155, Z, .02, .03, "inox_usado", 12)] + [barra("so", g + pol(.12, 165 + s * 105, 0), pol(.16, 165 + s * 30, 1.58), .01, "titanio", 8) for s in (-1, 1)] + [barra("so", g - Z * .13, pol(T.r(1.32) + .03, 165, 1.32), .01, "titanio", 8)]
    M += linea([g + Z * .155, g + Z * .2, pol(.3, 130, 1.83), pol(.3, 80, 1.85), b(-.02, .17, 1.845), b(-.02, .14, 1.845)], .008, "inox_pulido") + valvula(pol(.31, 120, 1.832), pol(1, 30), .009, Z, "aluminio", la=.06, bri=False)
    # ---- entradas con fuelle
    for (x, y), t, k in (((.33, .24), b(0, .1, 1.87), 1), ((.33, -.24), b(0, -.1, 1.87), -1)): q = entrada(F, M, (x, y), zp + .05, L, .03, .07, baja=.02, sube=.05, n=8); M += cano([q + Z * .01, q - Z * .035, b(0, .1 * k, q.z - .045), b(0, .1 * k, 1.87)], .03, "inox_usado", 12, 1.1)
    # ---- actuadores electricos
    for k in (100, 235): p1, p2 = pol(.4, k, L - .055), pol(.3, k, 1.38); t = pol(1, k + 90); c, s = actuador(p1, p2, .036, .52, .36, "aluminio", "inox_pulido", t, True, lado=pol(1, k)); F += c; M += s; F += orejas(p1 + Z * .05, t, -Z, .05, .05, .01, .045, "titanio"); M += orejas(pol(T.r(1.38) + .02, k, 1.38), t, pol(1, k), .06, .3 - T.r(1.38) - .02, .01, .045, "titanio")
    # ---- controlador, mazos, calefactores
    M += caja_e(pol(.27, 292, 1.62), (.2, .2, .08), "aluminio_negro", (0, 0, 1), pol(1, 292), 3) + [barra("so", pol(.24, 292 + s, 1.6), pol(.14, 292 + s * .6, 1.6), .01, "titanio", 6) for s in (-14, 14)] + mazo([pol(.27, 290, 1.51), pol(.3, 270, 1.42), pol(.28, 230, 1.5), pol(.26, 195, 1.66), pol(.2, 185, 1.78)], .006, 4, atar=5) + mazo([pol(.27, 296, 1.51), pol(.33, 320, 1.46), b(-.04, -.24, 1.58), b(0, -.26, 1.7)], .006, 4, ("plastico_negro", "goma"), atar=4) + mazo([pol(.26, 292, 1.73), pol(.24, 300, 1.86), pol(.3, 305, 1.98), pol(.38, 308, 2.1), pol(.41, 308, L - .03)], .005, 3, atar=4)
    M += rodeo(.2, (60, 1.4), (200, 1.45), 1.36, .006, "inox_pulido", .12) + rodeo(.22, (300, 1.5), (150, 1.4), 1.44, .005, "cobre", .14, largo=True)
    for k, z in ((75, 1.6), (210, 1.55), (330, 1.35)): M += sensor(pol(T.r(z) + .022, k, z), pol(1, k), .007)
    M += [calco_t(T, "hollin_1", 40, .15, .28, e), calco_t(T, "hollin_0", 200, .14, .26, e), calco_t(T, "serie_4", 130, .3, .08, e), calco_t(T, "cuidado_caliente", 300, .3, .07, e), calco_t(T, "rasponazo_0", 340, .32, .14, e), calco("hipergolico", b(.0805, 0, 1.72), X, .07), calco("placa_motor", pol(.3108, 292, 1.66), pol(1, 292), .045)] + tarjeta(b(.09, .13, 1.64), .035, "plastico_rojo", X)
    return cerrar(id, F, M, zp)

def motor_seda():
    id = "motor_seda"; D, L = medidas(id); T = Tobera(1.5, .109, 1.42, .17, .13, .17, an=37, ae=9, n=24); zp = 1.56; zi = T.zi; F, M = Grupo(), Grupo(); zj = .98
    # ---- extension de niobio irradiada (fina) y camara ablativa corta y gorda
    M += [T.interior([(.05, "hollin"), (zj, "niobio"), (9, "ablativo_quemado")], 72)] + T.inyector("inox_usado", "aguja", 32); e = .004
    M += [torno("x0", T.ext(0, .05, e), "hollin", 72), torno("x1", T.ext(.05, .62, e), "niobio", 72), torno("x2", T.ext(.62, zj, e, .007), "titanio_quemado", 72)] + [aro(T.r(z) + e, z, w, h, "niobio", 72, inc=-g) for z, w, h, g in ((.012, .014, .024, .2), (.24, .016, .014, .3), (.46, .016, .014, .4), (.68, .016, .014, .5), (.86, .016, .014, .55))]
    r = T.r(zj); M += brida_iny(r, zj + .015, .055, .045, 40, .008, raros=(12, 13), lados=64); rb = .33
    M += [torno("ca", [(r + .03, zj + .035), (rb - .01, 1.12), (rb, 1.18), (rb, 1.5), (rb - .01, 1.56), (rb - .05, 1.66), (.245, zi - .03)], ["titanio", "titanio", "fibra_vidrio", "titanio", "titanio", "titanio"], 60)] + [aro(rb, z, .012, .03, "titanio", 60) for z in (1.19, 1.49)] + [nervios(16, [(r + .02, zj + .04), (r + .05, zj + .04), (rb + .012, 1.16), (rb - .01, 1.16)], .008, "titanio", 11)] + [aro(rb, 1.34, .006, .05, "cinta_plata", 60)]
    # ---- inyector de aguja con motor regulador de caudal
    M += brida_iny(.2, zi + .012, .075, .055, 26, .009, raros=(5,), lados=48) + [torno("d", [(.25, zi + .04), (.245, zi + .07), (.2, zi + .1), (.11, zi + .12), (.085, zi + .14), (.085, zi + .2), (.105, zi + .21), (.105, zi + .235), (.07, zi + .245), (.055, zi + .3), (.055, zi + .37), (.03, zi + .39), (0, zi + .39)], ["aluminio"] * 4 + ["inox_usado"] * 4 + ["aluminio_negro"] * 4, 40), nervios(8, [(.08, zi + .13), (.09, zi + .115), (.24, zi + .06), (.2, zi + .05), (.08, zi + .08)], .012, "aluminio", 8)] + conector((0, 0, zi + .39), Z, .014)
    # brazo articulado que mueve los reguladores junto con la aguja
    M += [viga("br", (-.24, 0, zi + .225), (.24, 0, zi + .225), .03, .05, "titanio", .004)] + [x for s in (-1, 1) for x in orejas((s * .235, 0, zi + .14), Y, Z, .04, .085, .007, .035, "titanio")]
    for s, mm in ((-1, "inox_usado"), (1, "aluminio")):
        p = Vector((s * .235, 0, zi + .1)); M += [tp(p - Z * .1, Z, [(.02, -.03), (.04, 0), (.055, .02), (.055, .11), (.04, .13), (.03, .15), (.03, .17)], mm, 22)] + brida(p - Z * .03, Z, .052, 12, R=.072, e=.007) + cano([p + Vector((s * .05, 0, -.05)), p + Vector((s * .15, 0, -.05)), Vector((s * .385, .12, zi + .05)), Vector((s * .385, .14, zi - .06))], .027, "inox_pulido", 12, 1.4)
        M += cano([p - Z * .12, p - Z * .17, Vector((s * .16, -.05, zi - .0)), Vector((s * .14, -.04, zi + .1))][:0] or [p + Vector((-s * .05, 0, -.03)), Vector((s * .1, 0, zi + .07))], .024, "inox_usado", 12)
        # valvula de corte y linea que baja hasta el fuelle
        M += valvula(Vector((s * .385, .135, zi - .02)), Z, .026, (0, 1, 0), "aluminio" if s > 0 else "imprimacion", la=.12, n=8) + cano([(s * .385, .14, zi - .07), (s * .385, .14, zp + .02)], .027, "inox_pulido", 12)
        F += fuelle_en((s * .385, .14, zp + .07), -Z, .03, .1, 6, 16) + cano([(s * .385, .14, zp - .03), (s * .385, .14, zp - .1), (s * .52, .1, zp - .1), (s * .52, .1, L - .02)], .027, "aluminio", 12, 1.4) + brida((s * .52, .1, L - .014), Z, .027, 8)
    # ---- cardan de anillo alrededor de la camara (pivote en el plano de la garganta)
    ra = rb + .055; M += [torno("an", [(ra - .018, zp - .03), (ra + .018, zp - .03), (ra + .02, zp - .02), (ra + .02, zp + .02), (ra + .018, zp + .03), (ra - .018, zp + .03), (ra - .018, zp - .03)], "titanio", 56, suave=30)] + [cil((s * (rb - .03), 0, zp), (s, 0, 0), .026, .09, "inox_pulido", 16) for s in (-1, 1)] + [cil((0, s * (ra - .02), zp), (0, s, 0), .026, .09, "inox_pulido", 16) for s in (-1, 1)] + [hexa((0, s * (ra + .066), zp), (0, s, 0), .032, .016, "acero_oscuro") for s in (-1, 1)]
    F += [x for s in (-1, 1) for x in [bloque((0, s * (ra + .045), zp), (.09, .022, .11), "acero_estructura", b=.006)] + [barra("pt", (0, s * (ra + .045), zp), pol(.56, 90 * s + g, L - .025), .02, "acero_estructura", 10) for g in (-38, 0, 38)]]
    F += [torno("ba", [(.52, L - .04), (.57, L - .04), (.57, L - .022), (.61, L - .016), (.61, L), (.52, L), (.52, L - .04)], "acero_estructura", 56, suave=25), tornillos((0, 0, L - .016), -Z, .59, 32, .008, raros=(9,))]
    # ---- actuadores del cardan (tornillo electrico)
    for k in (0 - 28, 180 + 28): p1, p2 = pol(.545, k, L - .062), pol(.43, k, 1.27); t = pol(1, k + 90); c, s = actuador(p1, p2, .036, .54, .36, "aluminio", "inox_pulido", t, True, lado=pol(1, k)); F += c; M += s; F += orejas(p1 + Z * .05, t, -Z, .05, .05, .01, .045, "acero_estructura"); M += orejas(pol(rb, k, 1.27), t, pol(1, k), .06, .43 - rb, .01, .045, "titanio")
    # ---- cables, lineas, cintas
    M += caja_e(pol(.27, 270, zi + .1), (.15, .2, .07), "pintura_gris_osc", (0, 0, 1), pol(1, 270), 3) + mazo([pol(.28, 268, zi + .02), pol(.35, 262, zi - .06), pol(.37, 230, zi - .1), pol(.4, 195, zi - .02), pol(.36, 170, zi + .06)], .006, 4, atar=5) + mazo([pol(.28, 274, zi + .02), pol(.35, 280, zi - .08), pol(.36, 310, zi - .1), pol(.42, 340, zi - .04), pol(.41, 12, zi + .02)], .006, 4, ("plastico_negro", "goma"), atar=5) + mazo([pol(.27, 270, zi + .18), pol(.2, 275, zi + .3), pol(.08, 280, zi + .42), (0, 0, zi + .43)], .005, 3, atar=3)
    M += rodeo(.36, (120, 1.4), (240, 1.36), 1.28, .007, "inox_pulido", .33) + rodeo(.365, (300, 1.42), (60, 1.38), 1.42, .006, "cobre", .33)
    for k, z in ((45, 1.4), (150, 1.25)): M += sensor(pol(rb, k, z), pol(1, k), .008)
    M += [calco_t(T, "hollin_1", 50, .16, .3, e), calco_t(T, "hollin_0", 220, .14, .26, e), calco_t(T, "serie_4", 140, .34, .09, e), calco_t(T, "fragil", 320, .34, .08, e), calco_t(T, "rasponazo_2", 20, .36, .14, e), calco_cil("hipergolico", rb + .001, gr(75), 1.4, .08), calco_cil("placa_motor", rb + .001, gr(258), 1.42, .06), calco_cil("quemadura_1", rb + .001, gr(190), 1.28, .16)] + tarjeta(Vector((.385, .14, zi - .1)), .035, "plastico_rojo", Y)
    return cerrar(id, F, M, zp)

def motor_despegue_lunar():
    id = "motor_despegue_lunar"; D, L = medidas(id); T = Tobera(.79, .0585, .7, .1, .07, .1, an=36, ae=9, n=20); zi = T.zi; F = Grupo()
    # ---- cuerpo ablativo de una sola pieza envuelto en fibra
    F += [T.interior([(.03, "hollin"), (9, "ablativo_quemado")], 64)] + T.inyector("inox_usado", lados=28)
    F += [torno("x0", T.ext(0, .06, .016), "ablativo_quemado", 64), torno("x1", T.ext(.06, .4, .016, .03), "fibra_vidrio", 64), torno("x2", T.ext(.4, zi - .02, .03, .05), "fibra_vidrio_verde", 56)] + [aro(T.r(z) + w, z, .005, h, m, 64, inc=-g) for z, w, h, m, g in ((.012, .015, .022, "titanio", .2), (.16, .02, .03, "carbono_mate", .3), (.29, .024, .03, "carbono_mate", .35), (.42, .036, .03, "carbono_mate", .6), (.55, .042, .03, "cinta_plata", .6))]
    F += [aro(T.r(z) + .045, z, .008, .022, "titanio", 48) for z in (.71, .8)] + [bloque(pol(T.r(z) + .062, a, z), (.022, .03, .022), "acero_oscuro", pol(1, a), b=.002) for z, a in ((.71, 200), (.8, 215))]
    F += brida_iny(T.rc + .03, zi + .01, .055, .045, 24, .0075, raros=(4, 5), lados=48) + [torno("d", [(.175, zi + .032), (.17, zi + .055), (.13, zi + .08), (.06, zi + .09), (0, zi + .09)], "aluminio", 40)]
    # ---- paquete de cuatro valvulas de bola y actuadores hidraulicos
    zc = zi + .155; F += [bloque((0, 0, zc), (.26, .16, .1), "aluminio", b=.008), bloque((0, 0, zc + .06), (.2, .11, .03), "aluminio_cepillado", b=.005)]
    for x in (-1, 1):
        for y in (-1, 1): F += [cil((x * .07, y * .08, zc), (0, y, 0), .036, .05, "inox_usado", 20, .004), tornillos((x * .07, y * .13, zc), (0, y, 0), .028, 6, .0035), hexa((x * .07, y * .13, zc), (0, y, 0), .014, .01, "laton" if x * y > 0 else "acero_oscuro")]
        F += [cil((x * .13, 0, zc), (x, 0, 0), .034, .11, "aluminio_negro", 20, .005)] + conector((x * .24, 0, zc), (x, 0, 0), .01) + brida((x * .055, 0, zc + .085), Z, .021, 6) + valvula((x * .055, 0, zc + .13), Z, .02, (x * .2, 1 if x > 0 else -1, 0), "aluminio" if x < 0 else "imprimacion", la=.08, bri=False)
        F += cano([(x * .055, 0, zc + .16), (x * .055, 0, L - .05), (x * .2, 0, L - .05), (x * .2, 0, L - .01)], .02, "inox_pulido", 12, 1.0) + brida((x * .2, 0, L - .007), Z, .02, 6)
    F += cano([(.05, -.05, zc - .05), (.05, -.05, zi + .085)], .018, "inox_usado", 10) + cano([(-.05, .05, zc - .05), (-.05, .05, zi + .085)], .018, "inox_usado", 10)
    # ---- montaje fijo: cuatro bipodes del cinturon de la camara al aro
    F += [torno("ba", [(.3, L - .028), (.34, L - .028), (.34, L - .015), (.365, L - .012), (.365, L), (.3, L), (.3, L - .028)], "acero_estructura", 48, suave=25), tornillos((0, 0, L - .012), -Z, .353, 24, .0055, raros=(9,))]
    for k in range(4): a = 45 + 90 * k; F += [bloque(pol(.185, a, zi + .01), (.05, .06, .05), "titanio", pol(1, a), b=.004)] + [barra("p", pol(.195, a + s * 4, zi + .02), pol(.32, a + s * 26, L - .02), .011, "titanio", 10) for s in (-1, 1)]
    # ---- lineas, mazos
    F += linea([(-.05, .04, zc + .075), (-.05, .1, zc + .11), (.0, .19, zc + .05), (.06, .19, zi + .03), (.06, .17, zi - .03)], .006, "inox_pulido") + linea([(.09, -.07, zc + .05), (.1, -.17, zc + .05), (-.05, -.2, zc), (-.09, -.18, zi - .02)], .005, "cobre")
    F += mazo([(.25, .0, zc), (.27, .05, zc - .05), (.2, .15, zi - .02), (.03, .23, zi - .06), (-.12, .2, zi)], .0045, 4, atar=5) + mazo([(-.25, .0, zc), (-.28, -.05, zc + .05), (-.24, -.18, L - .1), (-.2, -.24, L - .02)], .0045, 4, ("plastico_negro", "goma"), atar=4)
    for k, z in ((20, .76), (150, .76)): F += sensor(pol(T.r(z) + .047, k, z), pol(1, k), .006)
    F += [calco_t(T, "hollin_1", 40, .1, .18, .017), calco_t(T, "hollin_0", 210, .1, .17, .017), calco_t(T, "serie_4", 130, .225, .055, .023), calco_t(T, "cuidado_caliente", 300, .225, .05, .023), calco_t(T, "quemadura_0", 350, .3, .2, .026), calco_cil("inspeccion", T.rc + .05, gr(80), .75, .04), calco("hipergolico", (0, -.0802, zc + .01), (0, -1, 0), .04)] + tarjeta((.055, .03, zc + .12), .025, "plastico_rojo", Y)
    return cerrar(id, F)

def agujeritos(PN, r, m="hollin", lados=6):
    """Perforaciones pintadas: discos oscuros apenas por encima de la chapa. PN = [(punto, normal)]."""
    vs, fs = [], []
    for p, n in PN:
        q = Vector(n).to_track_quat("Z", "Y").to_matrix(); b = len(vs); vs += [Vector(p) + q @ Vector((r * math.cos(TAU * k / lados), r * math.sin(TAU * k / lados), r * .05)) for k in range(lados)]; fs.append(tuple(range(b, b + lados)))
    return obj("ag", vs, fs, m, suave=20)

def helices(R, z0, z1, n, giro, r, m, por=14, lados=5):
    """n nervios helicoidales sobre una pared de revolucion R(z) (piel impresa en 3D)."""
    return unir([tubo("h", [pol(R(mezcla(z0, z1, i / por)), 360 / n * k + giro * i / por, mezcla(z0, z1, i / por)) for i in range(por + 1)], r, m, lados, tapas=False) for k in range(n)])

def motor_guardian():
    id = "motor_guardian"; D, L = medidas(id); T = Tobera(.285, .0475, .27, .085, .08, .1, an=34, ae=8, n=18); zi = T.zi; F = Grupo(); e = .008
    # ---- camara impresa en inconel de una sola pieza: piel lisa, celosia helicoidal y colector abultado
    F += [T.interior([(.015, "hollin"), (.2, "tobera_canales"), (.3, "hollin"), (9, "tobera_cobre")], 48, 3)] + T.inyector("inconel", lados=28)
    pz = np.linspace(0, zi - .01, 40); capas = [(T.r(z) + e + .0014 * (i % 2), z) for i, z in enumerate(np.linspace(.03, .4, 48))]
    F += [labio(T.re, .011, .03, "inconel", 48), torno("k", capas, "inconel", 48, suave=20), torno("c", T.ext(.4, zi - .015, e, .012), "inconel", 48), helices(lambda z: T.r(z) + e + .001, .05, .24, 14, 40, .0028, "inconel"), helices(lambda z: T.r(z) + e + .001, .05, .24, 14, -40, .0028, "inconel"), helices(lambda z: T.r(z) + .012, .3, .43, 12, 36, .0026, "inconel", 8), helices(lambda z: T.r(z) + .012, .3, .43, 12, -36, .0026, "inconel", 8)]
    F += [colector(T.r(.245) + .014, .245, .013, .02, 20, "inconel", 48, 10), colector(T.r(.045) + .007, .045, .007, .007, 0, "inconel", 48, 8)] + [torno("t", [(T.r(.02) + e, .012), (T.r(.02) + e + .001, .035)], "titanio_quemado", 48)]
    F += brida_iny(T.rc + .01, zi + .008, .035, .036, 20, .006, raros=(4,), lados=44) + [torno("d", [(.118, zi + .025), (.115, zi + .045), (.09, zi + .062), (.05, zi + .07), (0, zi + .07)], "inconel", 40)] + [nervios(8, [(.04, zi + .068), (.112, zi + .04), (.112, zi + .02), (.04, zi + .03)], .006, "inconel", 11)]
    # ---- dos valvulas principales de apertura rapida, bloque comun y actuadores
    zc = zi + .16; F += [bloque((0, 0, zi + .095), (.17, .085, .06), "aluminio", b=.006), bloque((0, 0, zc + .1), (.19, .1, .03), "aluminio", b=.004)]
    for x, m in ((-1, "aluminio"), (1, "imprimacion")):
        F += valvula((x * .052, 0, zc + .02), Z, .021, (x, 0, 0), m, "aluminio_cepillado", la=.075, n=8) + cano([(x * .052, 0, zi + .11), (x * .052, 0, zc - .02)], .022, "inox_usado", 12, sold=False)
        F += cano([(x * .052, 0, zc + .11), (x * .052, 0, L - .13), (x * .095, 0, L - .13 + .06), (x * .095, 0, L - .008)], .022, "inox_pulido", 14, 1.4) + brida((x * .095, 0, L - .006), Z, .022, 8, e=.005) + fuelle_en((x * .095, 0, L - .06), Z, .024, .035, 5, 16)
        F += [cil((x * .052, -.075, zc + .0), Z, .02, .1, "aluminio_negro" if x < 0 else "inox_usado", 16, .003)] + conector((x * .052, -.075, zc + .1), Z, .008) + [bloque((x * .052, -.045, zc + .05), (.03, .03, .05), "aluminio", b=.003)]
    # rotura-disco y lineas de purga
    F += linea([(.052, .02, zi + .1), (.052, .08, zi + .1), pol(.125, 60, zi - .03), pol(T.r(.3) + .03, 50, .3), pol(T.r(.245) + .034, 40, .25)], .007, "inox_pulido") + linea([(-.052, .02, zc + .06), (-.052, .075, zc + .06), (-.03, .085, zi + .12), (.0, .09, zi + .02)], .0045, "cobre") + cano([(.03, -.03, zi + .08), (.03, -.075, zi + .06), pol(.13, -70, zi - .04), pol(.115, -62, .31), pol(T.r(.245) + .03, -60, .25)], .013, "inconel", 10, 1.8)
    # ---- montaje: brida cuadrada con cuatro patas y placa
    F += [torno("ba", [(.12, L - .022), (.165, L - .022), (.18, L - .012), (.18, L), (.12, L), (.12, L - .022)], "acero_estructura", 44, suave=25), tornillos((0, 0, L - .012), -Z, .167, 16, .006, raros=(3,))] + [barra("p", pol(.118, a + s * 10, zi + .02), pol(.148, a + s * 24, L - .015), .009, "titanio", 8) for a in (45, 135, 225, 315) for s in (-1, 1)]
    F += mazo([(-.055, -.08, zc + .13), (-.02, -.12, zc + .16), (.05, -.11, zc + .1), (.1, -.08, zc + .0), pol(.13, -20, zi)], .003, 4, atar=5) + mazo([(.055, -.08, zc + .13), (.03, -.13, zc + .2), (.0, -.14, L - .08), (-.02, -.14, L - .015)], .003, 4, ("plastico_negro", "goma"), atar=4)
    for k in (100, 200): F += sensor(pol(T.rc + .012, k, zi - .05), pol(1, k), .005)
    F += [calco_t(T, "hollin_1", 30, .06, .11, .0125), calco_t(T, "hollin_0", 190, .055, .1, .0125), calco_t(T, "quemadura_1", 300, .1, .1, .013), calco("hipergolico", (0, -.0432, zi + .095), (0, -1, 0), .032), calco("placa_motor", (0, .0432, zi + .095), (0, 1, 0), .03), calco_t(T, "serie_4", 110, .155, .03, .013)] + tarjeta((-.075, -.06, zc), .02, "plastico_rojo", (-1, 0, 0))
    return cerrar(id, F)

def motor_vernier():
    id = "motor_vernier"; D, L = medidas(id); T = Tobera(.097, .0198, .1, .034, .035, .075, an=31, n=16); zi = T.zi; zp = .345; F, M = Grupo(), Grupo(); e = .0032
    M += [T.interior([(.008, "hollin"), (.07, "tobera_canales"), (.12, "hollin"), (9, "tobera_cobre")], 32, 4)] + T.inyector(lados=20)
    M += [torno("t", T.ext(0, .014, e), "titanio_quemado", 32), pared_tubos(T.ext(.014, .185, .0022), 34, "inox_usado", .7, 3)] + [aro(T.r(z) + e, z, .003, .006, "inox_usado", 32, inc=-g) for z, g in ((.006, .3), (.035, .4), (.065, .5), (.09, .2), (.16, 0))] + [colector(T.r(.05) + .0095, .05, .0055, .008, 0, "inox_usado", 32, 8)]
    M += brida_iny(T.rc + .004, zi + .002, .015, .016, 12, .0032, raros=(4,), lados=32) + [torno("d", [(.049, zi + .01), (.046, zi + .02), (.03, zi + .03), (.018, zi + .034), (.018, zp - .034)], "inox_usado", 28)]
    # ---- cruceta de cardan con juntas rotativas: el propelente entra por el eje X
    f, m = cardan((0, 0, zp), .066, arriba=.062, abajo=.042, n=6); F += f; M += m
    F += [cil((0, 0, zp + .06), Z, .04, .012, "inox_usado", 24, .002), torno("co", [(.036, zp + .07), (.03, zp + .085), (.03, L - .03), (.05, L - .016), (.09, L - .014), (.09, L), (0, L)], "acero_estructura", 32, suave=25), tornillos((0, 0, L - .014), -Z, .077, 12, .0045, raros=(5,)), nervios(6, [(.029, L - .06), (.032, L - .06), (.08, L - .0145), (.029, L - .0145)], .005, "acero_estructura", 15)]
    for s, mm in ((1, "inox_pulido"), (-1, "cobre")):
        F += [cil((s * .044, 0, zp), (s, 0, 0), .0115, .02, "laton" if s > 0 else "inox_usado", 16, .0015)] + cano([(s * .058, 0, zp), (s * .072, 0, zp), (s * .072, 0, L - .035), (s * .072, 0, L - .012)][:2] + [(s * .078, 0, zp + .03), (s * .072, 0, L - .012)], .0065, mm, 10, 1.4) + valvula((s * .0745, 0, zp + .08), Z, .0062, (0, s, 0), "aluminio" if s > 0 else "laton", la=.03, n=6)
        M += linea([(s * .02, s * .016, zp - .012), (s * .04, s * .03, zp - .03), (s * .052, s * .026, .2), (s * .054, s * .012, .09), (s * (T.r(.05) + .016), 0, .052)] if s > 0 else [(s * .02, s * .016, zp - .012), (s * .036, s * .028, zp - .03), (s * .036, s * .03, zi + .03), (s * .024, s * .02, zi + .026)], .0048, mm, 8)
    # ---- dos actuadores con vaina fija y fuelle de goma
    for k in (55, 215): b = pol(.052, k, .225); actuador_vaina(F, M, k, .062, zp, L - .012, b, .0105, motor=1); M += orejas(pol(T.rc + .004, k, .225), pol(1, k + 90), pol(1, k), .014, .015, .003, .012, "inox_usado")
    M += cable([pol(.036, 120, .2), pol(.05, 130, .23), pol(.045, 140, .29), pol(.02, 140, zp - .01)], .0022, "plastico_negro") + sensor(pol(T.rc + .004, 120, .19), pol(1, 120), .0035) + cable([pol(.036, 290, .18), pol(.048, 295, .22), pol(.04, 300, .29), pol(.018, 300, zp - .01)], .0025, "cinta_plata")
    M += [calco_t(T, "hollin_1", 30, .024, .044, e + .001), calco_t(T, "hollin_0", 200, .024, .04, e + .001), calco_cil("peg_" if False else "inspeccion", .0495, gr(80), zi + .003, .009)] + tarjeta((.078, 0, zp + .06), .012, "plastico_rojo", X); F += [calco_cil("serie_4", .0304, gr(-90), L - .055, .012)]
    return cerrar(id, F, M, zp, ao=.05)

def _monopropelente(id, T, rb, zb, S, xl=False):
    """Camara de lecho catalitico con barrera termica, valvula de empuje y placa de montaje. rb, zb: radio y tope del lecho; S = escala de herrajes."""
    D, L = medidas(id); F = Grupo(); zi = T.zi
    F += [T.interior([(.05 * T.zg, "hollin"), (T.zg * .8, "niobio"), (T.zg * 1.02, "titanio_quemado"), (9, "hollin")], 48, 3), torno("iy", [(0, zi), (T.rc, zi)], "rejilla", 24)]
    t = .0014 * S; F += [torno("n0", T.ext(0, T.zg * .06, t), "hollin", 48), torno("n1", T.ext(T.zg * .06, T.zg * .55, t), "niobio", 48), torno("n2", T.ext(T.zg * .55, T.zg * .8, t), "titanio_quemado", 48), torno("n3", T.ext(T.zg * .8, zi, t, t * 2), "inconel", 40)] + [aro(T.r(z * T.zg) + t, z * T.zg, .0022 * S, .004 * S, "niobio", 48, inc=-.35) for z in (.015, .3, .55)]
    # lecho catalitico: cilindro con brida, zuncho calefactor y malla
    F += [torno("le", [(T.rc + t * 2, zi - .001 * S), (rb, zi + .004 * S), (rb, zb - .004 * S), (rb * .8, zb), (0, zb)], ["inconel", "titanio_quemado", "inconel", "inconel"], 36)] + brida_iny(rb, zi + .012 * S, .009 * S, .011 * S, 12, .0024 * S, lados=36) + [aro(rb, mezcla(zi, zb, q), .0022 * S, .009 * S, m, 36) for q, m in ((.55, "cinta_plata"), (.8, "inox_usado"))]
    k0 = mezcla(zi, zb, .55); F += cable([pol(rb + .002 * S, 40, k0), pol(rb + .012 * S, 44, k0 + .006 * S), pol(rb + .014 * S, 60, zb + .02 * S), pol(rb + .004 * S, 75, zb + .05 * S)], .0016 * S, "cinta_plata", 6) + sensor(pol(rb, 200, k0), pol(1, 200), .0022 * S)
    return F, D, L, zi, t

def motor_gota():
    id = "motor_gota"; T = Tobera(.13, .0084, .15, .019, .018, .006, an=38, ae=9, n=20); rb = .026; zb = .222; F, D, L, zi, t = _monopropelente(id, T, rb, zb, 1.0); zv = .262
    # barrera termica: tubitos de alimentacion y separadores en V, de acero fino
    F += [cil((0, 0, zb - .001), Z, .0045, zv - zb, "inox_pulido", 10)] + [barra("s", pol(.021, 60 * k, zb - .002), pol(.026, 60 * k + 30 * s, zv - .003), .0018, "inox_usado", 6) for k in range(6) for s in (-1, 1)] + [serpentin(.0095, zb + .002, zv - .004, 2.2, .0014, "inox_pulido", 6, 16)]
    F += [torno("pl", [(0, zv - .004), (.034, zv - .004), (.034, zv), (0, zv)], "aluminio", 36, suave=25), tornillos((0, 0, zv), Z, .029, 6, .003, raros=(2,))]
    # valvula de empuje (solenoide doble) y entrada
    F += [bloque((0, 0, zv + .0125), (.034, .034, .025), "aluminio", b=.002), cil((0, 0, zv + .025), Z, .0135, .026, "inox_usado", 20, .002), cil((0, 0, zv + .051), Z, .0055, L - zv - .051, "inox_pulido", 12), hexa((0, 0, zv + .051), Z, .0085, .006, "inox_usado")] + conector((.017, .006, zv + .012), X, .0045) + conector((.017, -.008, zv + .012), X, .0035)
    # brida de montaje en el tope: aro con tres patas
    F += [torno("ba", [(.05, L - .008), (.074, L - .008), (.08, L - .005), (.08, L), (.05, L), (.05, L - .008)], "aluminio", 40, suave=25), tornillos((0, 0, L - .005), -Z, .068, 9, .0032, raros=(4,))] + [barra("p", pol(.031, 120 * k + 60 + s * 8, zv - .002), pol(.062, 120 * k + 60 + s * 20, L - .006), .0032, "aluminio", 8) for k in range(3) for s in (-1, 1)]
    F += mazo([(.028, .006, zv + .012), (.042, .01, zv + .02), (.045, .03, L - .02), (.04, .042, L - .003)], .0015, 3, atar=4) + cable([(.028, -.008, zv + .012), (.04, -.016, zv + .01), (.035, -.02, zb - .0), pol(rb + .002, -35, zi + .03)], .0016, "cinta_plata")
    F += [calco_t(T, "hollin_1", 30, .032, .055, t), calco_t(T, "hollin_0", 190, .03, .05, t), calco("placa_motor", (0, .0171, zv + .012), (0, 1, 0), .013), calco("no_abrir", (0, -.0171, zv + .012), (0, -1, 0), .009)] + tarjeta((-.024, 0, zv + .004), .0085, "plastico_rojo", -X)
    return cerrar(id, F, ao=.03)

def motor_gota_xl():
    id = "motor_gota_xl"; T = Tobera(.29, .0173, .33, .042, .036, .012, an=38, ae=9, n=22); rb = .06; zb = .475; F, D, L, zi, t = _monopropelente(id, T, rb, zb, 2.0); zv = .535
    F += [cil((0, 0, zb - .001), Z, .0095, zv - zb, "inox_pulido", 14)] + [barra("s", pol(.05, 45 * k, zb - .003), pol(.056, 45 * k + 22 * s, zv - .006), .0032, "inox_usado", 6) for k in range(8) for s in (-1, 1)] + [serpentin(.02, zb + .004, zv - .008, 2.4, .0024, "inox_pulido", 6, 18)]
    F += [torno("pl", [(0, zv - .008), (.072, zv - .008), (.072, zv), (0, zv)], "aluminio", 40, suave=25), tornillos((0, 0, zv), Z, .063, 10, .005, raros=(2,)), nervios(10, [(.0605, zi + .035), (.064, zi + .035), (.064, zb - .02), (.0605, zb - .02)], .003, "inconel", 9)]
    # valvula reguladora con motor paso a paso y valvula de corte
    F += [bloque((0, 0, zv + .03), (.075, .06, .06), "aluminio", b=.004), cil((-.0375, 0, zv + .032), -X, .024, .012, "inox_usado", 20, .002), cil((-.049, 0, zv + .032), -X, .021, .055, "aluminio_negro", 20, .003), fila_tornillos([(x, .0302, zv + z) for x in (-.03, .03) for z in (.008, .052)], Y, .0035)] + conector((-.104, 0, zv + .032), -X, .006) + [cil((.0375, .0, zv + .03), X, .016, .045, "inox_usado", 18, .002), cil((.082, 0, zv + .03), X, .011, .012, "laton", 10)] + conector((.06, .016, zv + .03), Y, .005)
    F += [cil((0, 0, zv + .06), Z, .011, L - zv - .06, "inox_pulido", 14)] + brida((0, 0, zv + .072), Z, .011, 6) + linea([(.02, -.03, zv + .045), (.02, -.05, zv + .045), (.05, -.05, zv + .01), (.055, -.03, zb - .02)], .003, "cobre")
    F += [torno("ba", [(.11, L - .015), (.148, L - .015), (.16, L - .009), (.16, L), (.11, L), (.11, L - .015)], "aluminio", 44, suave=25), tornillos((0, 0, L - .009), -Z, .14, 12, .005, raros=(4,))] + [barra("p", pol(.066, 90 * k + 45 + s * 9, zv - .004), pol(.13, 90 * k + 45 + s * 20, L - .011), .006, "aluminio", 8) for k in range(4) for s in (-1, 1)]
    F += mazo([(-.112, 0, zv + .032), (-.13, .02, zv + .05), (-.1, .07, L - .03), (-.09, .085, L - .004)], .0026, 4, atar=4) + cable([(.06, .04, zv + .03), (.05, .06, zv + .04), (-.02, .06, zv + .06), (-.08, .07, zv + .07)], .003, "plastico_negro") + valvula((0, 0, zv + .092), Z, .0095, (.2, -1, 0), "imprimacion", la=.036, bri=False)[:3]
    F += [calco_t(T, "hollin_1", 30, .07, .12, t), calco_t(T, "hollin_0", 190, .07, .11, t), calco_t(T, "serie_4", 110, .12, .022, t), calco("placa_motor", (.002, .0302, zv + .03), Y, .03), calco("no_abrir", (0, -.0302, zv + .03), -Y, .018), calco_t(T, "cuidado_caliente", 280, .12, .022, t)] + tarjeta((-.05, -.03, zv + .01), .016, "plastico_rojo", -Y)
    return cerrar(id, F, ao=.06)

def motor_suspiro():
    id = "motor_suspiro"; D, L = medidas(id); zp = .4; F, M = Grupo(), Grupo(); Rg = .275; dom = lambda r: .022 * (1 - (r / Rg) ** 2)  # abombado hacia adentro de la rejilla
    # ---- rejilla aceleradora: celdas hexagonales reales, con el plasma apagado detras
    p = .0205; vs, fs = [], []; n = int(Rg / p) + 2
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            x, y = p * (i + j / 2), p * j * .8660254
            if math.hypot(x, y) > Rg - p * .55: continue
            b = len(vs)
            for r in (p / math.sqrt(3) * 1.002, p * .345):
                for k in range(6): a = gr(60 * k + 30); u, v = x + r * math.cos(a), y + r * math.sin(a); vs.append((u, v, dom(math.hypot(u, v))))
            for k in range(6): u, v, w = vs[b + 6 + k]; vs.append((u, v, w + .005))
            fs += [(b + k, b + 6 + k, b + 6 + (k + 1) % 6, b + (k + 1) % 6) for k in range(6)] + [(b + 6 + k, b + 12 + k, b + 12 + (k + 1) % 6, b + 6 + (k + 1) % 6) for k in range(6)]
    M += [obj("rj", vs, fs, "aluminio_cepillado", suave=30), torno("pl", [(0, .032), (Rg * .6, .026), (Rg, .008)], "pintura_azul", 40)]
    M += [torno("ma", [(Rg - .012, dom(Rg - .012) - .0005), (Rg, -.0005 + .0005), (Rg + .012, 0), (Rg + .016, .004), (Rg + .016, .02), (Rg + .004, .026)], "titanio", 56, suave=30), tornillos((0, 0, .001), -Z, Rg + .006, 24, .0035, "inox_pulido", .002)]
    # ---- pantalla de plasma: carcasa troncoconica perforada
    pr = [(Rg + .014, .024), (.3, .045), (.3, .205), (.2, .31), (.185, .32), (0, .32)]; M += [torno("ca", pr, ["titanio", "aluminio_cepillado", "titanio", "titanio", "aluminio"], 56, suave=22), aro(.3, .045, .006, .012, "titanio", 56), aro(.3, .2, .006, .012, "titanio", 56)]
    M += [nervios(12, [(.2, .31), (.3, .204), (.304, .207), (.204, .316)], .004, "titanio", 15), nervios(12, [(.06, .319), (.186, .319), (.204, .309), (.206, .313), (.188, .325), (.06, .328)], .004, "titanio", 15), agujeritos([(pol(.3002, 360 / 60 * (i + .5 * (j % 2)), z), pol(1, 360 / 60 * (i + .5 * (j % 2)))) for j, z in enumerate((.062, .075, .152, .165, .178)) for i in range(60)], .0042, "hollin"), agujeritos([(pol(.25, 360 / 40 * i + 4, .2582) + pol(.0004, 360 / 40 * i + 4, .0004), pol(1, 360 / 40 * i + 4, .952)) for i in range(40)], .0045, "hollin")]
    M += [tornillos((0, 0, .32), Z, .175, 12, .004)]
    # ---- catodo neutralizador apuntando al haz
    c = pol(.292, 40, .035); d = (pol(.12, 40, -.1) - c).normalized(); M += [tp(c + d * .03, -d, [(0, 0), (.006, 0), (.006, .002), (.0125, .003), (.0125, .05), (.017, .052), (.017, .07), (.01, .075), (.01, .11), (0, .11)], ["hollin", "titanio_quemado", "titanio"] + ["inox_usado"] * 6, 18), bloque(c - d * .035 + pol(.0, 40), (.03, .045, .03), "titanio", pol(1, 40), -d, .002)] + manguera([c - d * .08, c - d * .12 + Z * .01, pol(.31, 48, .2), pol(.27, 60, .29), pol(.15, 70, .335)], .004, "cinta_plata", 6)
    # ---- aisladores y lineas de xenon, terminales de alta tension
    for k in (150, 210): M += [tp(pol(.12, k, .322), Z, [(.007, 0), (.013, .002), (.009, .007), (.013, .012), (.009, .017), (.013, .022), (.009, .027), (.013, .032), (.007, .036), (.004, .037)], "fibra_vidrio", 14)] + linea([pol(.12, k, .355), pol(.12, k, .372), pol(.07, k, .378), pol(.045, k, zp)], .0032, "inox_pulido", 6)
    for i, k in enumerate((80, 100, 120)): M += [tp(pol(.15, k, .321), Z, [(.006, 0), (.011, .002), (.008, .006), (.011, .01), (.008, .014), (.008, .02), (0, .02)], "goma_roja", 12)] + cable([pol(.15, k, .34), pol(.14, k, .365), pol(.09, 95, .375), pol(.045, 95, zp + .005)], .0035, "goma_roja" if i != 1 else "plastico_negro", 6)
    # ---- cardan: anillo y tres patas a la placa de montaje
    M += [torno("an", [(.302, .1), (.316, .1), (.318, .104), (.318, .128), (.316, .132), (.302, .132)], "aluminio", 56, suave=30)] + [bloque(pol(.29, a, .118), (.03, .04, .026), "titanio", pol(1, a), b=.002) for a in (60, 180, 300)] + [barra("pa", pol(.245, a + s * 5, .268), pol(.035, a + s * 14, zp - .012), .006, "titanio", 8) for a in (0, 120, 240) for s in (-1, 1)] + [bloque(pol(.247, a, .265), (.03, .07, .012), "titanio", pol(1, a, -1.05), pol(1.05, a, 1), b=.002) for a in (0, 120, 240)]
    f, m = cardan((0, 0, zp), .09, arriba=.055, abajo=.028, n=6, m="titanio"); F += f; M += m
    F += [torno("pm", [(.04, zp + .05), (.05, zp + .06), (.2, L - .02), (.27, L - .016), (.27, L), (0, L)], "aluminio", 48, suave=25), nervios(9, [(.045, zp + .052), (.055, zp + .052), (.25, L - .017), (.18, L - .017)], .005, "aluminio", 10), tornillos((0, 0, L - .016), -Z, .255, 18, .0045, raros=(7,))]
    for k in (30, 150): actuador_vaina(F, M, k, .21, zp, L - .014, pol(.24, k, .31), .015, motor=1 if k < 90 else -1); M += orejas(pol(.225, k, .293), pol(1, k + 90), Z, .022, .017, .004, .016, "titanio")
    F += caja_e(pol(.12, 270, L - .062), (.09, .14, .035), "aluminio_negro", (1, 0, 0), (0, -.35, -1), 3) + mazo([pol(.13, 250, L - .06), pol(.11, 235, zp + .06), pol(.05, 230, zp + .035), (0, -.01, zp + .02)], .0032, 3, atar=3)
    M += [calco("alto_voltaje", pol(.2815, 200, .213), Vector((math.cos(gr(200)), math.sin(gr(200)), .7)), .05), calco("placa_motor", pol(.2815, 320, .213), Vector((math.cos(gr(320)), math.sin(gr(320)), .7)), .035), calco_cil("no_tocar", .3185, gr(270), .116, .022)] + tarjeta(pol(.32, 40, .11), .018, "plastico_rojo", pol(1, 40)); F += [calco_cil("serie_4", .2705, gr(80), L - .008, .011)]
    return cerrar(id, F, M, zp, ao=.08)

def servo(p, eje, z, k=1.0, m="plastico_negro"):
    """Servo de aeromodelismo con brazo y biela: el accionador tipico de un motor casero."""
    M_ = marco(p, eje, z); return [poner(caja("s", (.02 * k, .038 * k, .036 * k), m, (0, 0, 0), .0015 * k, 1), M_), poner(caja("o", (.021 * k, .054 * k, .003 * k), m, (0, 0, .009 * k)), M_), poner(caja("e", (.0205 * k, .03 * k, .012 * k), "etiqueta", (.0003 * k, 0, -.006 * k)), M_), tp(M_ @ Vector((0, .01 * k, .018 * k)), z, [(.006 * k, 0), (.006 * k, .005 * k), (0, .005 * k)], "plastico_blanco", 12), poner(caja("b", (.004 * k, .03 * k, .002 * k), "plastico_blanco", (0, .02 * k, .0235 * k)), M_)]

def an(p, eje, r, a="plastico_azul", b="plastico_rojo"):
    """Conexion tipo AN anodizada: tuerca y casquillo de dos colores."""
    p, d = Vector(p), Vector(eje).normalized(); return [hexa(p, d, r * 1.9, r * 1.3, b), cil(p + d * r * 1.3, d, r * 1.5, r * 1.2, a, 12), hexa(p + d * r * 2.5, d, r * 1.75, r * 1.0, a), cil(p + d * r * 3.5, d, r * 1.35, r * 1.4, a, 12, r * .15)]

def manometro(p, eje, r, m="laton"):
    p, d = Vector(p), Vector(eje).normalized(); return [tp(p, d, [(0, 0), (r * .9, 0), (r, r * .1), (r, r * .55), (r * .9, r * .62), (r * .86, r * .5)], "acero", 24), tp(p + d * r * .5, d, [(r * .87, 0), (0, 0)], "etiqueta", 24), tp(p + d * r * .52, d, [(r * .1, 0), (r * .1, r * .04), (0, r * .04)], "acero_oscuro", 8), bloque(p + d * r * .53 + d.orthogonal().normalized() * r * .3, (r * .05, r * .6, r * .02), "pintura_roja", d.cross(d.orthogonal().normalized()), d)]

def motor_pavesa():
    id = "motor_pavesa"; D, L = medidas(id); T = Tobera(.098, .0245, .078, .042, .035, .085, an=30, ae=10, n=14); zi = T.zi; zp = .345; F, M = Grupo(), Grupo(); e = .0045
    # ---- tobera de cobre torneada con brida, camara de acero soldada y chaqueta con la entrada de alcohol
    M += [T.interior([(.012, "hollin"), (.1, "cobre"), (9, "hollin")], 36, 4)] + T.inyector("laton", lados=24)
    M += [torno("t", T.ext(0, .016, e), "hollin", 36), torno("n", T.ext(.016, .07, e, .006), "cobre", 36), torno("bt", [(T.r(.07) + .006, .07), (.056, .071), (.058, .073), (.058, .082), (.056, .084), (.05, .084)], "cobre", 36, suave=25), torno("cb", [(.05, .0845), (.058, .085), (.058, .094), (.05, .0945)], "acero", 36, suave=25), tornillos((0, 0, .0945), Z, .0535, 10, .0036, raros=(2, 3, 7), otro="inox_pulido"), tornillos((0, 0, .071), -Z, .0535, 10, .0036, raros=(5,), otro="inox_pulido")]
    M += [torno("ca", [(.05, .094), (.05, zi - .012)], "oxidado", 36), cordon((0, 0, .0965), Z, .05, "acero_oscuro", 36, .035), cordon((0, 0, zi - .014), Z, .05, "acero_oscuro", 36, .035), cordon((0, 0, .148), Z, .05, "titanio_quemado", 36, .03), torno("co", [(.0502, .106), (.056, .109), (.056, .124), (.0502, .127)], "acero", 36), torno("az", [(.0505, .149), (.0505, .172)], "titanio_quemado", 36)]
    # ---- cabeza: brida con pernos disparejos, tapa con manguitos soldados
    M += brida_iny(.046, zi + .004, .019, .02, 12, .0042, "acero", "acero_oscuro", 36, "aluminio", raros=(1, 6, 7)) + [torno("d", [(.055, zi + .0145), (.052, zi + .02), (.03, zi + .024), (0, zi + .024)], "aluminio", 32), hexa((0, 0, zi + .024), Z, .017, .02, "laton"), cil((0, 0, zi + .044), Z, .011, .012, "inox_usado", 14), cordon((0, 0, zi + .025), Z, .017, "acero_oscuro", 16, .1)]
    # cardan chico comprado (rotula) y placa de montaje de aluminio cortada a mano
    f, m = cardan((0, 0, zp), .05, arriba=.032, abajo=zp - zi - .056, n=4); F += f; M += m
    pl = [(.08 * math.cos(gr(a)), .08 * math.sin(gr(a))) for a in range(0, 360, 12)]; F += [mover(placa("pl", pl, .008, "aluminio", "XY", 0, [[(x + .009 * math.cos(gr(t)), y + .009 * math.sin(gr(t))) for t in range(0, 360, 45)] for x, y in ((.05, 0), (-.05, .02), (0, -.055))]), (0, 0, L - .004)), cil((0, 0, zp + .031), Z, .02, L - zp - .038, "acero", 16), tornillos((0, 0, L - .008), -Z, .069, 6, .0045, raros=(2, 4), otro="inox_pulido")] + [mover(placa("ga", [(.018, L - .008), (.045, L - .008), (.018, zp + .035)], .004, "acero"), (0, 0, 0))][:1] + [girar(mover(placa("ga", [(.018, L - .008), (.045, L - .008), (.018, zp + .035)], .004, "acero"), (0, 0, 0)), 180)]
    # ---- LOX: valvula de bola con servo, manguera trenzada, conexiones AN
    v = Vector((.052, .034, .372)); F += [cil(v - Z * .03, Z, .0125, .05, "laton", 16, .001), hexa(v - Z * .036, Z, .0145, .012, "laton"), hexa(v + Z * .014, Z, .0145, .012, "laton"), cil(v + Z * .026, Z, .008, L - .008 - v.z - .026, "inox_pulido", 10), cil(v, Y, .006, .02, "acero", 10)] + servo(v + Vector((.004, .036, 0)), X, Y) + [bloque(v + Vector((-.012, .03, 0)), (.003, .05, .045), "aluminio"), precinto([v + Vector((0, .02, -.02)), v + Vector((0, .02, .02))], .5, .012, "plastico_naranja")[0]]
    q0 = v - Z * .036; q1 = Vector((.0, 0, zi + .056)); M += an((0, .03, zi + .021), (0, .45, 1), .0055) + manguera([Vector((.004, .044, zi + .05)), Vector((.024, .056, zi + .078)), Vector((.048, .044, zp - .014)), Vector((.052, .035, zp - .004))], .0062, "inox_usado", 8, 4, False); F += an(q0, -Z, .0058)
    # ---- alcohol: segunda valvula, manguera que baja a la chaqueta
    v = Vector((-.056, -.03, .372)); F += [cil(v - Z * .03, Z, .011, .05, "inox_usado", 16, .001), hexa(v - Z * .036, Z, .0135, .012, "inox_usado"), hexa(v + Z * .014, Z, .0135, .012, "inox_usado"), cil(v + Z * .026, Z, .007, L - .008 - v.z - .026, "inox_pulido", 10)] + servo(v + Vector((-.003, -.034, 0)), X, -Y, m="plastico_azul") + [bloque(v + Vector((.012, -.03, 0)), (.003, .05, .045), "aluminio")] + an(v - Z * .036, -Z, .0052)
    M += an(pol(.056, 215, .1165), pol(1, 215), .005) + manguera([pol(.082, 215, .1165), pol(.1, 214, .135), pol(.088, 212, .2), pol(.07, 208, .28), Vector((-.056, -.03, zp - .004))], .0058, "inox_usado", 8, 5, False) + [cil(pol(.05, 215, .1165), pol(1, 215), .0085, .008, "acero", 12)]
    M += an(pol(.03, 100, zi + .021), pol(.7, 100, 1), .0042) + manguera([pol(.045, 100, zi + .042), pol(.062, 95, zi + .045), pol(.075, 80, zi + .01), pol(.074, 70, .15), pol(.063, 66, .117)], .0048, "goma", 8, 5, False) + [cil(pol(.05, 66, .1165), pol(1, 66), .007, .012, "acero", 12)] + abraz(pol(.0735, 72, .17), Z, .0055, "inox_pulido", pol(1, 160))
    # ---- bujia, transductor, sensor de temperatura con cinta
    M += [hexa(pol(.05, 320, .185), pol(1, 320), .009, .006, "acero"), cil(pol(.056, 320, .185), pol(1, 320), .0062, .02, "fibra_vidrio", 10, .001), cil(pol(.076, 320, .185), pol(1, 320), .006, .012, "goma", 10, .001)] + cable([pol(.084, 320, .185), pol(.098, 318, .2), pol(.085, 312, .27), pol(.05, 305, zp - .01), pol(.03, 300, zp - .002)], .0034, "goma_roja") + sensor(pol(.05, 150, .182), pol(1, 150), .005) + cable([pol(.072, 150, .182), pol(.085, 148, .2), pol(.07, 145, .28), pol(.04, 142, zp - .006)], .002, "plastico_negro")
    M += [aro(.0503, .163, .0022, .012, "cinta_plata", 36), aro(.0503, .197, .003, .006, "inox_pulido", 36), bloque(pol(.056, 262, .197), (.008, .012, .008), "inox_pulido", pol(1, 262))] + cable([pol(.0515, 20, .163), pol(.054, 24, .19), pol(.062, 40, zi + .03), pol(.045, 60, zp - .02), pol(.03, 62, zp - .005)], .0016, "plastico_amarillo")
    k = 262; p1, p2 = pol(.062, k, L - .02), pol(.062, k, .197 + .02); a = actuador_vaina(F, M, k, .058, zp, L - .008, pol(.06, k, .2), .0085)
    F += cable([(.056, .078, .36), (.03, .085, .385), (-.02, .07, .39), (-.045, .04, L - .012)], .002, "plastico_naranja") + cable([(-.06, -.08, .36), (-.03, -.085, .385), (.02, -.07, .395), (.04, -.04, L - .012)], .002, "plastico_naranja")
    M += [calco_cil("marcador_2", .0505, gr(100), .205, .02), calco_cil("quemadura_1", .0505, gr(10), .16, .045), calco_t(T, "hollin_1", 40, .02, .036, e), calco_t(T, "hollin_0", 200, .02, .034, e), calco_cil("oxido_chorreado_0", .0505, gr(250), .13, .035)] + tarjeta(pol(.06, 100, zi + .02), .012, "plastico_rojo", pol(1, 100)); F += [calco("lox", (.0645, .07, .362), (1, 0, 0), .009)]
    return cerrar(id, F, M, zp, ao=.045)

def motor_geiser():
    id = "motor_geiser"; D, L = medidas(id); T = Tobera(.115, .0257, .09, .048, .035, .012, an=30, ae=10, n=14); zi = T.zi; F = Grupo(); e = .0045; z1 = .285
    # ---- tobera soldada, lecho de mallas de plata entre bridas
    F += [T.interior([(.015, "inox_usado"), (.11, "titanio_quemado"), (9, "inox_usado")], 40, 4), torno("re", [(0, zi), (T.rc, zi)], "rejilla", 24), torno("t", T.ext(0, .02, e), "titanio_quemado", 40), torno("n", T.ext(.02, zi - .004, e), "inox_usado", 40), cordon((0, 0, .098), Z, .031, "acero_oscuro", 32, .05), cordon((0, 0, .055), Z, T.r(.055) + e, "titanio_quemado", 36, .03)]
    F += brida_iny(.05, zi + .004, .028, .02, 12, .0048, "inox_usado", "acero_oscuro", 40, raros=(1, 6, 7)) + [torno("le", [(.06, zi + .013), (.06, z1 - .01)], "inox_usado", 40), torno("az", [(.0604, zi + .02), (.0604, zi + .05)], "titanio_quemado", 40), torno("az2", [(.0604, zi + .05), (.0604, zi + .066)], "laton", 40)] + brida_iny(.05, z1, .028, .022, 12, .0048, "inox_usado", "acero_oscuro", 40, "aluminio", raros=(3, 9)) + [barra("ti", pol(.0885, 30 * k + 15, zi + .004), pol(.0885, 30 * k + 15, z1), .0028, "acero_oscuro", 6) for k in range(0, 12, 2)][:0]
    F += [barra("ti", pol(.0715, 45 + 90 * k, zi + .014), pol(.0715, 45 + 90 * k, z1 - .011), .004, "galvanizado", 8) for k in range(4)] + [cordon((0, 0, zi + .0155), Z, .06, "acero_oscuro", 40, .03), cordon((0, 0, z1 - .0125), Z, .06, "acero_oscuro", 40, .03), torno("d", [(.064, z1 + .0115), (.05, z1 + .02), (.026, z1 + .026), (.018, z1 + .034)], "inox_usado", 32), cordon((0, 0, z1 + .033), Z, .018, "titanio_quemado", 20, .08)]
    # ---- valvula de bola industrial con palanca y cilindro neumatico
    zv = .362; F += [hexa((0, 0, z1 + .03), Z, .023, .016, "laton"), tp((0, 0, zv - .032), Z, [(.017, 0), (.017, .008), (.024, .014), (.027, .032), (.024, .05), (.017, .056), (.017, .064)], "laton", 24), hexa((0, 0, zv + .03), Z, .023, .014, "laton"), cil((0, 0, zv), Y, .009, .036, "inox_usado", 12), hexa((0, .036, zv), Y, .008, .006, "acero_oscuro"), bloque((.026, .0335, zv), (.075, .003, .014), "acero", b=.001), bloque((.05, .0335, zv), (.034, .006, .017), "goma_roja", b=.002)]
    F += [cil((.054, .0335, zv + .012), Z, .0028, .02, "inox_pulido", 8), cil((.054, .0335, zv + .028), Z, .011, .042, "aluminio_cepillado", 18, .001), hexa((.054, .0335, zv + .07), Z, .0118, .006, "aluminio")] + racor((.054, .0445, zv + .06), Y, .003, "laton") + cable([(.054, .052, zv + .06), (.05, .068, zv + .05), (.0, .076, zv + .06), (-.04, .06, L - .012)], .0026, "plastico_azul", 6) + [barra("so", (.054, .03, zv + .066), (.054, .0, L - .008), .003, "acero", 6)]
    # ---- entrada y placa de montaje con largueros de varilla roscada
    F += [cil((0, 0, zv + .044), Z, .0165, L - zv - .044, "inox_pulido", 16), mover(placa("pl", [(.09 * math.cos(gr(a)), .09 * math.sin(gr(a))) for a in range(0, 360, 10)], .009, "aluminio", "XY", 0, [[(.026 * math.cos(gr(t)), .026 * math.sin(gr(t))) for t in range(0, 360, 30)]] + [[(x + .008 * math.cos(gr(t)), y + .008 * math.sin(gr(t))) for t in range(0, 360, 45)] for x, y in ((.055, -.02), (-.05, -.035))]), (0, 0, L - .0045))]
    for k in range(4): a = 45 + 90 * k; F += [barra("v", pol(.0715, a, z1 + .011), pol(.0715, a, L - .009), .0036, "galvanizado", 8), hexa(pol(.0715, a, z1 + .011), Z, .0068, .006, "laton" if k == 2 else "galvanizado"), hexa(pol(.0715, a, L - .009), -Z, .0068, .006, "galvanizado"), hexa(pol(.0715, a, zi - .006), -Z, .0068, .005, "galvanizado")]
    # ---- manometro, transductor, termocuplas, manguera de purga, abrazadera de manguera
    F += cano([(-.02, -.0, z1 + .046), (-.052, 0, z1 + .046), (-.052, 0, zv + .014)], .0042, "cobre", 8) + manometro((-.052, 0, zv + .034), (-.6, -.75, .1), .022) + [hexa((-.052, 0, zv + .012), Z, .007, .014, "laton")]
    F += sensor(pol(.06, 200, .2), pol(1, 200), .0055) + cable([pol(.084, 200, .2), pol(.098, 198, .215), pol(.09, 190, .29), pol(.08, 180, .38), pol(.06, 175, L - .01)], .0022, "plastico_negro") + sensor(pol(.06, 330, .23), pol(1, 330), .004, "inox_pulido", "plastico_amarillo") + cable([pol(.078, 330, .23), pol(.092, 332, .25), pol(.086, 338, .31), pol(.082, 345, L - .01)], .0018, "plastico_amarillo")
    F += an(pol(.06, 80, .165), pol(1, 80), .0042) + manguera([pol(.082, 80, .165), pol(.098, 82, .18), pol(.09, 95, .26), pol(.082, 110, .36), pol(.07, 120, L - .01)], .005, "inox_usado", 8, 5, False) + [aro(.0605, .243, .0024, .011, "inox_pulido", 40), bloque(pol(.067, 262, .243), (.01, .014, .01), "inox_pulido", pol(1, 262)), aro(.0605, .185, .0014, .018, "cinta_plata", 40)]
    F += [precinto([pol(.086, 188, .29), pol(.086, 188, .3)], .5, .006, "plastico_naranja")[0], calco_cil("marcador_0", .0605, gr(290), .215, .022), calco_t(T, "quemadura_1", 40, .035, .05, e), calco_t(T, "quemadura_0", 210, .04, .05, e), calco_cil("oxido_chorreado_1", .0605, gr(140), .225, .05), calco("corrosivo", (.03, .0372, zv), Y, .012)][:5] + tarjeta((.02, -.02, zv), .013, "plastico_amarillo", -Y)
    return cerrar(id, F, ao=.05)

def motor_propio():
    id = "motor_propio"; D, L = medidas(id); T = Tobera(1.1, .11, 1.3, .165, .17, .15, an=35, ae=8, n=24); zp = 2.22; zi = T.zi; F, M = Grupo(), Grupo(); e = .012; zm = .52
    # ---- campana lisa con chaqueta pintable, colector unico y costuras prolijas
    M += [T.interior([(.05, "hollin"), (.6, "tobera_canales"), (1.12, "tobera_negra"), (1.4, "hollin"), (9, "tobera_cobre")], 80)] + T.inyector(lados=32)
    M += [torno("c0", T.ext(0, .09, e), "titanio_quemado", 80), torno("c1", T.ext(.09, zm - .1, e), "inox_usado", 80), torno("c2", T.ext(zm + .1, 1.0, .016, .018), "librea_mate", 80), torno("c3", T.ext(1.0, zi - .02, .02, .034), "inconel", 56), aro(T.r(.02) + e, .02, .018, .04, "inox_usado", 80, inc=-.2)] + [aro(T.r(z) + e, z, .013, .022, "inox_usado", 80, inc=-.3) for z in (.2, .31)] + [aro(T.r(1.0) + .02, 1.0, .012, .03, "inox_usado", 64, inc=-.55), cordon((0, 0, .09), Z, T.r(.09) + e, "acero_oscuro", 80, .004), cordon((0, 0, 1.18), Z, T.r(1.18) + .03, "acero_oscuro", 48, .015)]
    M += [torno("cm", [(p.x, p.y) for p in suave_cr([Vector((T.r(z) + w, z, 0)) for z, w in ((zm - .1, .013), (zm - .05, .034), (zm, .058), (zm + .05, .046), (zm + .1, .018))], 4)], "inox_usado", 80, suave=60)]
    # ---- cabezal limpio
    M += brida_iny(T.rc + .035, zi + .02, .055, .075, 26, .0105, raros=(6,)) + [torno("d", [(.24, zi + .055), (.235, zi + .1), (.19, zi + .17), (.12, zi + .2), (.105, zi + .23), (.105, zi + .3), (.14, zi + .32), (0, zi + .32)], "aluminio", 44), nervios(8, [(.1, zi + .22), (.13, zi + .195), (.232, zi + .11), (.17, zi + .1), (.1, zi + .15)], .014, "aluminio", 22, .002)]
    f, m = cardan((0, 0, zp), .24, arriba=.14, abajo=zp - zi - .32, n=10); M += m; F += f + [torno("bt", [(.0, zp + .14), (.13, zp + .14), (.15, zp + .155), (.235, L - .03), (.29, L - .025), (.29, L), (0, L)], "acero_estructura", 48, suave=25), nervios(8, [(.145, zp + .155), (.17, zp + .155), (.285, L - .026), (.23, L - .026)], .012, "acero_estructura", 22), tornillos((0, 0, L - .025), -Z, .264, 16, .011, raros=(4,))]
    # ---- turbobomba vertical carenada, generador de gas y escape
    bx = .4; B = lambda z, r=0, a=0: Vector((bx, 0, 0)) + pol(r, a, z); M.append(tp(B(1.22), Z, [(0, 0), (.06, 0), (.095, .02), (.1, .05), (.1, .1), (.085, .12), (.085, .15), (.13, .17), (.14, .2), (.14, .31), (.12, .34), (.095, .355), (.095, .39), (.13, .41), (.14, .44), (.14, .56), (.115, .6), (.085, .66), (.08, .74)], ["inconel"] * 6 + ["aluminio"] * 5 + ["inox_usado"] + ["aluminio"] * 6, 36))
    for z, r, w, n in ((1.355, .09, .045, 16), (1.592, .1, .045, 18), (1.95, .082, .045, 14)): M += brida(B(z), Z, r, n, R=r + w, e=.013, lados=32, raros=(3,))
    vf = voluta(B(1.475), Z, .11, .03, .05, "aluminio", sale=70, sal=.06, n=22, lados=12); vo = voluta(B(1.72), Z, .11, .032, .055, "aluminio", sale=-75, sal=.06, n=22, lados=12); M += vf + vo
    q = [vf.p, vf.p + vf.d * .06, pol(.58, 40, 1.3), pol(T.r(.8) + .13, 30, .9), pol(T.r(zm) + .07, 26, zm + .02)]; c = cano(q, .046, "inox_usado", 16, 1.8, bri="a", n=10); M += c + valvula(pol(.585, 40.5, 1.33), q[2] - q[1], .042, pol(1, 80), "aluminio", la=.18, n=10) + [vendaje(c.Q, .62, .72, .046, "cinta_plata", 14)]
    q = [vo.p, vo.p + vo.d * .06, pol(.42, -62, 1.82), pol(.36, -64, zi + .135), pol(.17, -64, zi + .135)]; M += cano(q, .05, "inox_usado", 16, 1.3, bri="a", n=10) + valvula(q[2].lerp(q[1], .4), q[2] - q[1], .046, pol(1, -70, .2), "aluminio", la=.19, n=10)
    M += cano([B(1.24), B(1.1), pol(.52, -8, .98), pol(T.r(.6) + .15, -12, .6), pol(T.r(.42) + .13, -13, .36)], .062, "inconel", 18, 1.8, ms="titanio_quemado")[:1]; Qx = redondo([B(1.24), B(1.1), pol(T.r(.95) + .22, -6, .95), pol(T.r(.6) + .13, -12, .6), pol(T.r(.36) + .1, -13, .36)], .11, 5)[0]; quitar(M.pop())
    M += [tubo("ex", tramo(Qx, 0, .72), .062, "inconel", 18, tapas=False), tubo("ex", tramo(Qx, .72, 1), .062, "hollin", 18, tapas=False), cordon(*en(Qx, .72), .062, "titanio_quemado", 18, .05), cordon(*en(Qx, .3), .062, "titanio_quemado", 18, .05), poner(torno("in", [(.057, .2), (.057, 0), (.066, 0), (.066, .014), (.062, .014)], ["hollin", "acero_oscuro", "acero_oscuro", "acero_oscuro"], 18), eje_m(Qx[-1], Qx[-2] - Qx[-1]))] + abraz(Qx, .6, .063, "inox_usado", pol(1, 78)) + [barra("so", en(Qx, .6)[0], pol(T.r(en(Qx, .6)[0].z) + .01, -11, en(Qx, .6)[0].z), .014, "inox_usado", 8)]
    g = B(1.27, .19, -100); M += [tp(g - Z * .06, Z, [(0, 0), (.03, 0), (.052, .02), (.055, .05), (.055, .15), (.075, .155), (.075, .18), (.05, .185), (.035, .21), (0, .215)], ["inconel"] * 4 + ["inox_usado"] * 3 + ["inconel"] * 2, 22), tornillos(g + Z * .12, Z, .065, 10, .006)] + cano([g + pol(.03, 80), B(1.28, .08, -100)], .035, "inconel", 12) + linea([g + Vector((.01, 0, .155)), g + Vector((.02, -.02, .26)), B(1.7, .22, -95), B(1.75, .16, -90)], .012, "inox_pulido") + linea([g + Vector((-.02, -.02, .15)), g + Vector((-.05, -.03, .22)), B(1.52, .2, -130), B(1.49, .14, -130)], .012, "inox_usado")
    # ---- entradas y actuadores
    entrada(F, M, (bx, 0), zp, L, .078, .12, baja=zp - 1.96, sube=.1, n=12); q = entrada(F, M, (-.34, 0), zp, L, .078, .12, baja=.1, sube=.1, n=12); M += cano([q, (-.34, 0, 1.96), (-.34, .3, 1.68), (.1, .42, 1.62), B(1.6, .16, 100), B(1.62, .1, 100)][:5], .062, "inox_usado", 14, 1.4)
    for k in (128, 232): b = pol(.36, k, 1.55); actuador_vaina(F, M, k, .45, zp, L, b, .045, motor=1 if k < 180 else -1); F += [viga("br", pol(.27, k, L - .02), pol(.45, k, L - .02), .07, .04, "acero_estructura", .004)]; M += orejas(pol(T.rc + .035, k, 1.55), pol(1, k + 90), pol(1, k), .07, .36 - T.rc - .035, .012, .05, "inox_usado")
    # ---- controlador y mazos ordenados
    M += caja_e(pol(.34, 180, 1.36), (.16, .22, .06), "aluminio_negro", (0, 0, 1), pol(1, 180), 3) + [barra("so", pol(.31, 180 + s, 1.36), pol(T.r(1.36) + .03, 180 + s, 1.36), .012, "inox_usado", 6) for s in (-15, 15)] + mazo([pol(.35, 182, 1.27), pol(.37, 200, 1.2), pol(.38, 260, 1.2), pol(.42, 310, 1.25), B(1.4, .16, -150)], .006, 4, atar=7) + mazo([pol(.35, 178, 1.27), pol(.37, 160, 1.18), pol(.39, 100, 1.18), pol(.48, 60, 1.25), pol(.54, 44, 1.36)], .006, 4, ("plastico_negro", "goma"), atar=7)
    M += rodeo(.26, (100, 1.72), (215, 1.72), 1.68, .008, "inox_pulido", .2, grapas=3) + rodeo(.28, (290, 1.7), (60, 1.68), 1.62, .007, "cobre", .2)
    for k, z in ((90, 1.52), (270, 1.52)): M += sensor(pol(T.rc + .035, k, z), pol(1, k), .009)
    M += [calco_t(T, "hollin_1", 30, .17, .32, e), calco_t(T, "hollin_0", 190, .16, .3, e), calco_t(T, "serie_4", 215, .255, .06, e), calco_t(T, "saltado_1", 140, .78, .14, .018), calco_t(T, "rasponazo_0", 300, .7, .14, .018), calco("placa_motor", pol(.3706, 180, 1.4), pol(1, 180), .05), calco_t(T, "cuidado_caliente", 330, .255, .05, e), poner(calco_cil("ch4", .1405, gr(20), 1.47, .045), Matrix.Translation((bx, 0, 0)))] + tarjeta(pol(.58, 40, 1.22), .045, "plastico_rojo", pol(1, 40))
    return cerrar(id, F, M, zp, zg=T.zg)

def loft(S, m, lados=20, suave=50):
    """Conducto que cambia de seccion: S = [(z, semieje x, semieje y, exponente)] (2 = elipse, 8 = rectangulo redondeado). m puede ser lista por tramo."""
    vs, fs, uv, ms = [], [], [], []
    for z, a, b, n in S:
        for k in range(lados): t = TAU * (k + .5) / lados; c, s = math.cos(t), math.sin(t); r = (abs(c / a) ** n + abs(s / b) ** n) ** (-1 / n); vs.append((r * c, r * s, z))
    for i in range(len(S) - 1):
        for k in range(lados): k2 = (k + 1) % lados; fs.append((i * lados + k, i * lados + k2, (i + 1) * lados + k2, (i + 1) * lados + k)); uv.append(((k * .02, S[i][0]), (k * .02 + .02, S[i][0]), (k * .02 + .02, S[i + 1][0]), (k * .02, S[i + 1][0]))); ms.append(m[i] if isinstance(m, list) else m)
    return obj("lo", vs, fs, ms, uv, suave=suave)

def motor_aeropua():
    id = "motor_aeropua"; D, L = medidas(id); F = Grupo(); zl = .95; n = 24
    # ---- tapon curvo: rampa de tubos con zunchos, truncada abajo con sangrado de base
    Pt = [(q.x, q.y) for q in suave_cr([Vector(p) for p in ((.55, 0, 0), (.6, .08, 0), (.71, .2, 0), (.87, .36, 0), (1.05, .54, 0), (1.21, .72, 0), (1.32, .87, 0), (1.352, .965, 0))], 2)]; rp = lambda z: float(np.interp(z, [q[1] for q in Pt], [q[0] for q in Pt]))
    F += [pared_tubos(Pt, 132, "inox_usado", .7, 3, ms=["hollin"] * 1 + ["inox_usado"] * (len(Pt) - 5) + ["titanio_quemado"] * 2 + ["tobera_cobre"] * 1)] + [torno("lb", [(.54, .012), (.575, 0), (.575, .03)], "inconel", 56)]
    F += [torno("ba", [(0, .035), (.4, .035), (.545, .012)], "hollin", 56), nervios(12, [(.06, .034), (.53, .012), (.53, .004), (.06, .02)], .012, "inconel"), agujeritos([(pol(r, 360 / k * (i + .5), .0345 if r < .4 else .024), -Z) for r, k in ((.12, 12), (.2, 18), (.28, 24), (.36, 36)) for i in range(k)], .013, "acero_oscuro"), torno("bb", [(0, .02), (.055, .02), (.065, .035)], "inconel", 24)]
    F += [aro(rp(z) + .012, z, .006, .02, "inconel", 72, inc=.9) for z in (.16, .34)]
    # ---- anillo de camaras chicas: garganta redonda, salida rectangular
    I = [(0, .068, .176, 8), (.06, .062, .158, 8), (.12, .05, .118, 5), (.17, .037, .07, 3), (.205, .027, .034, 2.2), (.225, .024, .024, 2), (.255, .034, .034, 2), (.29, .056, .056, 2), (.32, .062, .062, 2), (.43, .062, .062, 2)]
    E = [(z, a + (.008 if z < .1 else .012), b + (.007 if z < .1 else .012), q) for z, a, b, q in I]; tau = 7; Mm = Matrix.Translation((1.426, 0, zl)) @ Matrix.Rotation(gr(tau), 4, "Y")
    G = [loft(I[::-1], ["tobera_cobre", "tobera_cobre", "hollin", "hollin", "hollin", "tobera_negra", "tobera_canales", "tobera_canales", "tobera_canales"], 16), loft([(z, a, b, q) for z, a, b, q in E], ["titanio_quemado", "inconel", "inconel", "inconel", "inconel", "inconel", "inox_usado", "inox_usado", "inox_usado"], 16), tp((0, 0, .43), -Z, [(0, 0), (.062, 0)], "hollin", 12)]
    G += [loft([(-.001, .068, .176, 8), (-.001, .078, .186, 8), (.018, .078, .186, 8), (.018, .07, .176, 8)], "inox_usado", 16, 25), tp((0, 0, .2), Z, [(.05, 0), (.062, .0), (.062, .012), (.05, .012)], "inox_usado", 12), tp((0, 0, .405), Z, [(.07, 0), (.1, 0), (.1, .045), (.085, .045), (.075, .065), (.045, .085), (.025, .09), (.025, .12)], "inox_usado", 16), tornillos((0, 0, .45), Z, .092, 8, .008)]
    G = [poner(anillo(o, n), Matrix()) for o in poner(G, Mm)]; F += G
    F += [torno("lp", [(1.5, zl), (1.518, zl + .004), (1.525, zl + .03), (1.525, zl + .06), (1.5, zl + .065)], "inconel", 96, suave=30), torno("cu", [(1.352, .965), (1.352, 1.03), (1.3, 1.06)], "inconel", 72)]
    q = lambda x, z: Mm @ Vector((x, 0, z))
    # ---- colectores toroidales de LOX (afuera, arriba) y LH2 (adentro, aislado) con una bajada por camara
    a, b = q(0, .55), q(-.075, .36); zo, ro = 1.625, 1.4; zh, rh = 1.24, 1.2; F += [colector(ro, zo, .05, .068, 200, "inox_usado", 80, 12), colector(rh, zh, .06, .08, 20, "espuma_blanca", 80, 12)]
    F += [anillo(tubo("lo", redondo([q(0, .5), q(0, .6), Vector((ro, 0, zo))], .04, 3)[0], .019, "inox_usado", 8, tapas=False), n), anillo(tubo("lh", redondo([Vector((rh, 0, zh)), Vector((rh + .09, 0, zh + .04)), q(-.06, .36)], .04, 3)[0], .017, "inox_pulido", 8, tapas=False), n)]
    # valvulitas de control de empuje, una por medio, y encendedores
    vv = [cil((ro + .045, 0, zo - .02), X, .024, .05, "aluminio", 12, .003), hexa((ro + .095, 0, zo - .02), X, .014, .012, "laton")]; F += [anillo(o, n // 2, 0, gr(15) * 0) for o in vv] + [anillo(poner(bloque((0, .1, .44), (.05, .035, .04), "aluminio_negro", b=.004), Mm), n)]
    F += [tubo("mz", [pol(1.5, k * 5, 1.44 + .012 * math.sin(k * 1.3)) for k in range(72)], .014, "plastico_negro", 6, cerrado=True)] + [anillo(cable([pol(1.5, 0, 1.44), pol(1.53, 2, 1.41), Mm @ Vector((.02, .1, .44))], .006, "goma", 5, 3)[0], n)]
    # ---- cubierta estructural del tapon con nervaduras radiales
    F += [torno("cb", [(1.3, 1.06), (.9, 1.08), (0, 1.08)], "aluminio", 64), nervios(24, [(.3, 1.078), (1.29, 1.058), (1.29, 1.075), (.3, 1.12)], .012, "aluminio"), torno("cc", [(.88, 1.08), (.88, 1.125), (.905, 1.125), (.905, 1.078)], "aluminio", 64, suave=25)]
    # ---- empuje: aro superior y bielas cruzadas
    rb = 1.12; F += [torno("am", [(rb - .06, L - .07), (rb + .05, L - .07), (rb + .05, L - .035), (rb + .1, L - .025), (rb + .1, L), (rb - .06, L), (rb - .06, L - .07)], "acero_estructura", 80, suave=25), tornillos((0, 0, L - .025), -Z, rb + .076, 48, .012, raros=(9, 10))] + [barra("bi", pol(1.27, 30 * k + s * 3, 1.07), pol(rb, 30 * k + s * 12, L - .06), .024, "titanio", 10) for k in range(12) for s in (-1, 1)] + [bloque(pol(1.26, 30 * k, 1.075), (.08, .2, .04), "acero_estructura", pol(1, 30 * k), b=.006) for k in range(12)]
    # ---- turbobombas sobre la cubierta
    hx, ox = .56, -.54; Bh = lambda z, r=0, a=0: Vector((hx, 0, 0)) + pol(r, a, z); Bo = lambda z, r=0, a=0: Vector((ox, 0, 0)) + pol(r, a, z)
    F.append(tp(Bh(1.06), Z, [(.17, 0), (.2, .02), (.21, .05), (.21, .15), (.18, .18), (.13, .2), (.13, .25), (.19, .27), (.21, .31), (.21, .45), (.18, .49), (.17, .52), (.17, .62), (.14, .68), (.13, .74), (.13, .84)], ["inconel"] * 5 + ["inox_usado"] * 2 + ["aluminio"] * 8, 36)); F.append(tp(Bo(1.06), Z, [(.15, 0), (.17, .02), (.18, .05), (.18, .14), (.15, .17), (.11, .19), (.11, .24), (.18, .26), (.2, .3), (.2, .43), (.17, .48), (.13, .54), (.12, .62), (.12, .84)], ["inconel"] * 5 + ["inox_usado"] * 2 + ["aluminio"] * 6, 36))
    vh = voluta(Bh(1.44), Z, .17, .05, .08, "aluminio", sale=60, sal=.06, n=24, lados=12); vo = voluta(Bo(1.42), Z, .155, .045, .072, "aluminio", sale=240, sal=.06, n=24, lados=12); F += vh + vo + [colector(.2, 1.17, .04, .06, 180, "inconel", 32, 10, (hx, 0)), colector(.17, 1.16, .035, .055, 0, "inconel", 32, 10, (ox, 0))]
    for B, l in ((Bh, ((1.285, .135, .06, 22), (1.6, .17, .045, 24), (L - .02, .13, .055, 18))), (Bo, ((1.275, .115, .06, 20), (1.53, .16, .045, 22), (L - .02, .12, .05, 16)))):
        for z, r, w, k in l: F += brida(B(z), Z, r, k, R=r + w, e=.016, lados=32, raros=(3, 4))
    F += cano([vh.p, vh.p + vh.d * .08, pol(.98, 38, 1.44), pol(rh, 30, 1.3), pol(rh, 24, zh)], .075, "espuma_blanca", 16, 1.3, sold=False) + brida(vh.p, vh.d, .072, 12) + cano([vo.p, vo.p + vo.d * .08, pol(.95, 222, 1.5), pol(1.2, 208, 1.62), pol(ro, 202, zo)], .062, "inox_usado", 16, 1.3, bri="a", n=12)
    F += valvula(pol(1.04, 34.5, 1.41), pol(1.2, 30, 1.3) - pol(.98, 38, 1.44), .07, (0, 0, 1), "aluminio", la=.26, n=12)
    # ---- generador de gas al centro, con escape que baja por el tapon
    F += [tp((0, .3, 1.14), Z, [(0, 0), (.07, 0), (.11, .03), (.12, .08), (.12, .3), (.16, .31), (.16, .36), (.1, .37), (.07, .43), (0, .44)], ["inconel"] * 4 + ["inox_usado"] * 3 + ["inconel"] * 2, 28), tornillos((0, .3, 1.5), Z, .14, 12, .01), cordon((0, .3, 1.25), Z, .12, "titanio_quemado", 28, .04)] + cano([(.06, .3, 1.19), (.3, .22, 1.18), Bh(1.17, .19, 140)], .06, "inconel", 14, ms="titanio_quemado") + cano([(-.06, .3, 1.19), (-.3, .2, 1.17), Bo(1.16, .16, 40)], .052, "inconel", 14, ms="titanio_quemado")
    F += [tp((0, 0, 1.08), Z, [(.24, 0), (.24, .02), (.2, .03), (.19, .12), (.15, .18), (0, .2)], "inconel", 36), tornillos((0, 0, 1.1), Z, .222, 20, .009)] + cano([(.15, 0, 1.17), Bh(1.16, .2, 180)], .085, "inconel", 16) + cano([(-.15, 0, 1.17), Bo(1.15, .16, 0)], .075, "inconel", 16)
    F += linea([(.03, .3, 1.58), (.03, .3, 1.68), (.25, .26, 1.68), Bh(1.52, .2, 130)], .022, "inox_pulido") + linea([(-.03, .3, 1.58), (-.03, .3, 1.64), (-.24, .26, 1.64), Bo(1.5, .18, 60)], .02, "inox_usado")
    # ---- controladores redundantes, botella de helio, mazos y plomeria
    for k in (262, 292): F += caja_e(pol(.62, k, 1.3), (.24, .3, .12), "pintura_gris_osc" if k < 270 else "aluminio_negro", (0, 0, 1), pol(1, k), 4) + [bloque(pol(.6, k, 1.12), (.12, .26, .08), "aluminio", pol(1, k))]
    F += [bola(pol(.74, 110, 1.27), .17, "titanio", 28), poner(torno("eq", [(.169, -.012), (.176, -.006), (.176, .006), (.169, .012)], "titanio_quemado", 28), Matrix.Translation(pol(.74, 110, 1.27)))] + linea([pol(.74, 110, 1.44), pol(.74, 110, 1.52), pol(.5, 100, 1.55), (.0, .42, 1.4), (0, .4, 1.36)], .012, "inox_pulido") + [tp(pol(.74, 110, 1.08), Z, [(.13, 0), (.13, .02), (.11, .06)], "aluminio", 24)]
    F += mazo([pol(.66, 262, 1.18), pol(.8, 255, 1.15), pol(1.0, 240, 1.2), pol(1.2, 235, 1.42), pol(1.49, 232, 1.44)], .012, 5, ("plastico_negro", "goma"), atar=6) + mazo([pol(.66, 292, 1.18), pol(.82, 300, 1.15), pol(1.05, 315, 1.2), pol(1.2, 318, 1.42), pol(1.49, 320, 1.44)], .012, 5, ("plastico_negro", "goma"), atar=6) + mazo([pol(.62, 275, 1.42), pol(.45, 280, 1.62), (.2, -.2, 1.7), Bh(1.66, .22, -130)], .01, 4, atar=4)
    F += rodeo(.95, (150, 1.1), (200, 1.1), 1.2, .014, "cobre", .86) + rodeo(1.0, (60, 1.09), (130, 1.09), 1.18, .016, "inox_pulido", .9, grapas=3)
    F += [calco("placa_motor", pol(.6812, 262, 1.38), pol(1, 262), .1), calco("alto_voltaje", pol(.6812, 292, 1.36), pol(1, 292), .09), poner(calco_cil("lox", .2008, gr(200), 1.42 + .0, .001), Matrix.Translation((ox, 0, 0)))][:2] + [calco("serie_4", Mm @ Vector((.0, 0, 0)), X, .01)][:0] + tarjeta(pol(1.02, 36, 1.3), .07, "plastico_rojo", pol(1, 36))
    for k, nm in ((37.5, "num_1"), (127.5, "num_7"), (217.5, "inspeccion")): R_ = Matrix.Rotation(gr(k), 4, "Z"); F.append(poner(calco(nm, Mm @ Vector((.0745, 0, .37)), (1, 0, .12), .055), R_))
    a = Pieza(id, recortar(F, L), [("arriba", (0, 0, L)), ("abajo", (0, 0, 0)), ("fuego", (0, 0, zl), None, pieza_cat(id)["x"]["de"])], ao=.5); return [a]

# ================================================================ vista y exportacion
HECHOS = {k: v for k, v in list(globals().items()) if k.startswith("motor_") and callable(v)}

def cielo():
    """Fondo con degrade para juzgar metales (solo para las hojas de revision)."""
    w = bpy.context.scene.world; w.use_nodes = True; nt = w.node_tree; bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    if bg.inputs[0].is_linked: return
    tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Generated"], sp.inputs[0]); r = nt.nodes.new("ShaderNodeValToRGB"); mp = nt.nodes.new("ShaderNodeMapRange"); mp.inputs[1].default_value = -1
    nt.links.new(sp.outputs[2], mp.inputs[0]); nt.links.new(mp.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].position = 0; e[0].color = (.10, .09, .08, 1); e[1].position = 1; e[1].color = (.35, .55, .95, 1)
    for p, c in ((.46, (.16, .15, .13, 1)), (.5, (.75, .78, .8, 1)), (.62, (.62, .75, .95, 1))): q = e.new(p); q.color = c
    lp = nt.nodes.new("ShaderNodeLightPath"); mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); ab = [i for i in mx.inputs if i.type == "RGBA"]; nt.links.new(r.outputs[0], ab[0]); ab[1].default_value = (.36, .41, .47, 1); nt.links.new(next(o for o in mx.outputs if o.type == "RGBA"), bg.inputs[0])

def armado(ps):
    """(titulo, partes) con las mallas moviles colocadas en sus enganches."""
    a = ps[0]; partes = [a]; sub = {p.n.split("__")[1]: p for p in ps[1:]}
    for e in a.e:
        n = e[0].rstrip("0123456789"); m = sub.get({"pivote": "campana"}.get(n, n)); q = e[2] if len(e) > 2 and e[2] is not None else None
        if m: partes.append((m, e[1], tuple(q.to_euler())) if q else (m, e[1]))
    return a.n, partes

def girado(h, a):
    """El mismo conjunto girado 'a' grados alrededor de Z (para mirarlo de varios lados en una hoja)."""
    R = Matrix.Rotation(gr(a), 4, "Z"); o = []
    for p in h[1]:
        p = p if isinstance(p, tuple) else (p, (0, 0, 0)); M = R @ Matrix.Translation(p[1]) @ (Euler(p[2]).to_matrix().to_4x4() if len(p) > 2 else Matrix()); o.append((p[0], tuple(M.translation), tuple(M.to_euler())))
    return f"{h[0]} {a}", o

def triangulos(p): return sum(len(f.vertices) - 2 for f in p.o.data.polygons)

def ver(ar, op, hechos=None):
    """Hoja de revision: ver id1 id2 … [giros=0,90,180] [az= el= cols= celda= m= sal=]."""
    t0 = time.time(); H = []
    for i in ar:
        ps = (hechos or HECHOS)[i](); h = armado(ps); H += [girado(h, float(a)) for a in op["giros"].split(",")] if "giros" in op else [h]
        for p in ps: q = np.array([v.co for v in p.o.data.vertices]); print(p.n, triangulos(p), "tri", q.min(0).round(3), q.max(0).round(3))
    print("modelado", round(time.time() - t0, 1), flush=True); cielo(); hoja(H, TMP + op.get("sal", "x.jpg"), int(op.get("cols", 3)), int(op.get("celda", 420)), int(op.get("m", 12)), float(op.get("az", 35)), float(op.get("el", 16))); print("total", round(time.time() - t0, 1))

PAQUETES = {
    "motores": ["motor_pavesa", "motor_geiser", "motor_ascua", "motor_ascua_v", "motor_brasa", "motor_forja", "motor_forja_v", "motor_coloso", "motor_boyero", "motor_gemelo", "motor_cuarteto", "motor_vernier", "motor_guardian"],
    "motores2": ["motor_centella", "motor_centella_v", "motor_helios", "motor_baguala", "motor_nevada", "motor_boreal", "motor_alba", "motor_seda", "motor_despegue_lunar", "motor_gota", "motor_gota_xl", "motor_suspiro", "motor_nucleo", "motor_aeropua", "motor_propio"]}

def solo_piezas(ps):
    """Borra de la escena los objetos sueltos que no quedaron en ninguna pieza (para que el .blend salga limpio)."""
    usados = {o.name for p in ps for o in [p.o, p.calcos] + (p.lod_obj or []) if o}; quitar(*[o for o in list(bpy.data.objects) if o.name not in usados]); return ps

def promediar_ao(o):
    """El horneado sortea rayos en cada esquina por separado: se promedian las que comparten vertice y normal (menos grano y menos vertices repetidos)."""
    me = o.data; ca = me.color_attributes["AO"]; n = len(me.loops); a = np.empty(n * 4, np.float32); ca.data.foreach_get("color", a); a = a.reshape(-1, 4); vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi); cn = np.empty(n * 3, np.float32); me.corner_normals.foreach_get("vector", cn)
    q = np.rint(cn.reshape(-1, 3) * 60).astype(np.int64) + 64; k = ((vi.astype(np.int64) << 24) | (q[:, 0] << 16) | (q[:, 1] << 8) | q[:, 2]); _, g = np.unique(k, return_inverse=True); g = g.ravel(); m = np.bincount(g, a[:, 0]) / np.bincount(g); a[:, :3] = m[g][:, None]; ca.data.foreach_set("color", a.ravel().astype(np.float32))

def _partes(me):
    """Partes sueltas de una malla: (etiqueta por vertice, diagonal, triangulos, espesor medio 2V/A de cada parte)."""
    nv = len(me.vertices); e = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", e); a, b = e[::2], e[1::2]; l = np.arange(nv)
    while True:
        m = np.minimum(l[a], l[b]); q = l.copy(); np.minimum.at(q, a, m); np.minimum.at(q, b, m); q = q[q]
        if (q == l).all(): break
        l = q
    _, l = np.unique(l, return_inverse=True); l = l.ravel(); k = int(l.max()) + 1; co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64); lo = np.full((k, 3), 1e9); hi = -lo; np.minimum.at(lo, l, co); np.maximum.at(hi, l, co)
    me.calc_loop_triangles(); tv = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("vertices", tv); tv = tv.reshape(-1, 3); g = l[tv[:, 0]]; c = ((lo + hi) / 2)[g]; p, q, r = (co[tv[:, i]] - c for i in range(3)); n = np.cross(q - p, r - p)
    V = np.abs(np.bincount(g, np.einsum("ij,ij->i", p, n) / 6, k)); A = np.bincount(g, np.linalg.norm(n, axis=1) / 2, k); return l, np.linalg.norm(hi - lo, axis=1), np.bincount(g, minlength=k), 2 * V / np.maximum(A, 1e-12)
def _solo(o, quedan):
    """Copia de o con los vertices marcados."""
    c = copia(o); bm = bmesh.new(); bm.from_mesh(c.data); bmesh.ops.delete(bm, geom=[v for v, q in zip(bm.verts, quedan) if not q], context="VERTS"); bm.to_mesh(c.data); bm.free(); c.data.update(); return c
def _decimar(c, r):
    if r < .95: m = c.modifiers.new("d", "DECIMATE"); m.ratio = r; m.use_collapse_triangulate = True; aplicar(c); sombreado(c, 42)
    return c
def aligerar(o, S, corte, meta, rmin, lejos=False, fino=44):
    """Version para lejos: se van las partes mas chicas que 'corte' (tornillos, remaches); las paredes y las chapas pegadas quedan intactas
    (decimadas se clavarian unas en otras) y el resto se decima hasta llegar a 'meta' triangulos."""
    l, d, t, h = _partes(o.data); viva = d >= corte; pared = viva & (d > .5 * S) & (t <= (3000 if lejos else 1300)); chapa = viva & ~pared & (h < .0035 * S) & (t <= 400) & ((d > .1 * S) | (fino > 12)); simple = viva & ~pared & ~chapa & (t <= fino); resto = viva & ~(pared | chapa | simple); R = []; n = 0
    for q, r in ((pared & (t <= 300), .5 if lejos else 1), (pared & (t > 300), .3 if lejos else 1), (chapa | simple, 1)):
        if q.any(): R.append(_decimar(_solo(o, q[l]), r)); n += r * t[q].sum()
    if resto.any(): R.append(_decimar(_solo(o, resto[l]), max(rmin, (meta - n) / t[resto].sum())))
    return unir(R, "lod") if R else copia(o)

def niveles(ps, muestras, corrige=False):
    """Oclusion y niveles de detalle propios (300 y 110 pixeles de pantalla). Las copias no quedan en el .blend.
    corrige: la oclusion va en tres pasos: horneada, corregida donde las esquinas tapadas por una brida o un cordon dejaban la cara entera negra, y recien encima el hollin. Lo piden los motores; piezas_estructura usa esta misma funcion sin pedirlo y sale como siempre."""
    for p in ps:
        propios = p.lod_obj
        if p.ao > 0:
            for o in [p.o] + (propios or []):
                _ao0(o, p.ao, muestras)
                if corrige: t = max(o.dimensions); ignis_bl.parejar_ao(o, p.ao, min(.05, .03 * t), chicas=min(.012, .008 * t)); poner_tizne(o, SE_OXIDAN)
                promediar_ao(o)
            p.ao = 0
        n = previo = triangulos(p); L = list(propios or []); S = max(p.o.dimensions) if n else 0
        if not propios and n >= 200 and p.lods:
            for nivel, intentos in enumerate((((.008, .38, False, 44), (.018, .38, False, 12), (.03, .38, False, 12)), ((.04, .12, True, 12),))):
                for corte, rmin, lejos, fino in intentos:  # si sacando solo lo diminuto casi no baja, se prueba con un corte mayor
                    c = aligerar(p.o, S, corte * S, p.lods[min(nivel, len(p.lods) - 1)] * n, rmin, lejos, fino); k = sum(len(f.vertices) - 2 for f in c.data.polygons)
                    if 12 <= k <= .8 * previo: L.append(c); previo = k; break
                    quitar(c)
                if nivel == 0 and not L and n <= 3000: L.append(copia(p.o))  # tan liviana que a media distancia va entera
        if L and p.calcos:
            d = copia(p.calcos); q = d.data.color_attributes.get("AO") or d.data.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); q.data.foreach_set("color", [1.0] * (4 * len(d.data.loops))); L[0] = unir([L[0], d], "lod")
        for c in L:
            for k in list(c.users_collection): k.objects.unlink(c)
        p.lod_obj = L or None; p.lods = p.lods if L else ()
    return ps

def paquete(n):
    a = int(os.environ.get("AO", "22")); exportar(n, niveles(solo_piezas([p for i in PAQUETES[n] for p in HECHOS[i]()]), a, corrige=True), blend=n, ao_muestras=a)

if __name__ == "__main__":
    ar = sys.argv[1:]; op = dict(a.split("=") for a in ar if "=" in a); ar = [a for a in ar if "=" not in a]; limpiar()
    if ar and ar[0] == "ver": ver(ar[1:], op)
    else:
        for n in ar or list(PAQUETES): limpiar(); paquete(n)

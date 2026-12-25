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

def fila_tornillos(pts, eje, r, m="acero_oscuro", h=None, raros=(), otro="laton"):
    """Cabezas hexagonales en puntos sueltos, todas hacia 'eje'."""
    h = h or r * .9; vs, fs, ms = [], [], []; R = Vector(eje).to_track_quat("Z", "Y").to_matrix()
    for i, p in enumerate(pts):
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

def brida(p, eje, r, n=8, m="inox_usado", mp="acero_oscuro", R=None, e=None, lados=None, raros=(), fase=0, dos=False):
    """Par de bridas atornilladas en la union de un tubo de radio r; el plano de junta pasa por p."""
    R = R or r * 1.5 + .003; e = e or max(.16 * r, .0025); g = e * .16; lados = lados or (24 if R > .06 else 16); rb = min((R - r) * .3, r * .22 + .001)
    O = Grupo([tp(p, eje, [(r * .97, -e), (R, -e), (R, -g), (R - 2.5 * g, 0), (R, g), (R, e), (r * .97, e)], m, lados, 30)])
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

def nervios(n, contorno, esp, m, fase=0, bisel=0.0): return anillo(placa("n", contorno, esp, m, "XZ", bisel), n, 0, gr(fase))

def tarjeta(p, r, m="plastico_amarillo", hacia=(1, 0, 0)):
    """Etiqueta de inspeccion colgada de un alambre."""
    p = Vector(p); h = Vector(hacia).normalized(); q = p - Vector((0, 0, r * 2.2)); return [tubo("a", [p, p + h * r * .3 - Vector((0, 0, r * .7)), q + Vector((0, 0, r * 1.0))], r * .05, "acero_oscuro", 4), bloque(q, (r * .06, r * 1.0, r * 2.0), m, h, (.12 * h.y, -.12 * h.x, 1))]

# ---------------------------------------------------------------- camara de empuje
class Tobera:
    """Contorno interior: campana parabolica (Rao) de z=0 (salida) a la garganta, convergente y camara hasta el inyector."""
    def __init__(s, de, rt, Ln, rc, Lconv, Lcil, an=33, ae=8, n=22, z0=0.0):
        re = de / 2; s.re, s.rt, s.rc = re, rt, rc
        for _ in range(60):
            N = (rt + .382 * rt * (1 - math.cos(gr(an))), .382 * rt * math.sin(gr(an))); m1, m2 = math.tan(gr(an)), math.tan(gr(ae)); xq = (re - m2 * Ln - N[0] + m1 * N[1]) / (m1 - m2)
            if xq > Ln * .62: an += 1.5
            elif xq < N[1] + Ln * .08: an -= 1.5; ae = max(2, ae - .5)
            else: break
        rq = N[0] + m1 * (xq - N[1]); t = [(rt + .382 * rt * (1 - math.cos(gr(an) * i / 4)), .382 * rt * math.sin(gr(an) * i / 4)) for i in range(4)]
        for i in range(n + 1): w = (i / n) ** 1.25; t.append(((1 - w) ** 2 * N[0] + 2 * w * (1 - w) * rq + w * w * re, (1 - w) ** 2 * N[1] + 2 * w * (1 - w) * xq + w * w * Ln))
        c = [(rt + (rc - rt) * (1 - math.cos(math.pi * i / 9)) / 2, Ln + Lconv * i / 9) for i in range(1, 10)]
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
_ao0 = ignis_bl.hornear_ao
def _hornear(o, dist, muestras=48, suelo=False):
    r = _ao0(o, dist, muestras, suelo); me = o.data; t = me.attributes.get("tizne")
    if t is None: return r
    v = np.empty(len(me.vertices), np.float32); t.data.foreach_get("value", v); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    ca = me.color_attributes["AO"]; a = np.empty(len(me.loops) * 4, np.float32); ca.data.foreach_get("color", a); a = a.reshape(-1, 4); a[:, :3] *= (1 - .72 * v[vi])[:, None]; ca.data.foreach_set("color", a.reshape(-1)); return r
ignis_bl.hornear_ao = _hornear

# ---------------------------------------------------------------- cierre y vista
def cerrar(id, F, M=None, zp=None, fuego=None, ao=None, extra_f=(), extra_m=(), lods=(.45, .16)):
    """Arma las Piezas del motor. fuego: [(nombre, pos global, diametro)]; zp: altura del pivote."""
    D, L = medidas(id); x = pieza_cat(id)["x"]; fuego = fuego or [("fuego", (0, 0, 0), x["de"])]; ao = ao or max(.02, .22 * D); base = [("arriba", (0, 0, L)), ("abajo", (0, 0, 0))]
    if M is None: return [Pieza(id, F, base + [(n, tuple(p), None, d) for n, p, d in fuego] + list(extra_f), ao=ao, lods=lods)]
    poner(M, Matrix.Translation((0, 0, -zp))); a = Pieza(id, F, base + [("pivote", (0, 0, zp))] + list(extra_f), ao=ao, lods=lods)
    b = Pieza(id + "__campana", M, [(n, (p[0], p[1], p[2] - zp), None, d) for n, p, d in fuego] + list(extra_m), ao=ao, lods=lods); return [a, b]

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
    r = lambda q: T.r(q) + sep; return calco_cil(n, r(z), gr(ang), z, alto, giro, ancho, R2=r(z + alto * .4), z2=z + alto * .4, sep=max(.0008, T.re * .003))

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

if __name__ == "__main__":
    ar = sys.argv[1:]; op = dict(a.split("=") for a in ar if "=" in a); ar = [a for a in ar if "=" not in a]; limpiar()
    if ar and ar[0] == "ver": ver(ar[1:], op)

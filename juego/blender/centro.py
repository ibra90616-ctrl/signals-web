"""Centro espacial: edificios, equipos y vehiculos de exterior (paquete 'centro').

La primera mitad del archivo es la caja de herramientas que tambien importan interiores.py y plataformas.py:
Masa (acumulador de geometria con materiales, enganches, colisionadores, calcomanias y nivel de detalle), el horneado de
oclusion por muestras retiradas de la esquina, los renders de revision y el utileria comun (barandas, escaleras, canos, tachos...).

Uso:  centro.py                 construye y exporta todo el paquete
      centro.py ao id1 id2 ...  hornea y deja en cache la oclusion de esas mallas (para partir el trabajo en tandas)
      centro.py ver id1 id2 ... hoja de contacto de esos ids
      centro.py foto id az el dist [lod]   un render grande
      centro.py tris [ids]      triangulos por nivel de detalle
"""
import sys, os, math, random, time, hashlib, tempfile
from contextlib import contextmanager
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ignis_bl as B
from ignis_bl import *

TMP = os.environ.get("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/centro")
RAD = math.pi / 180

# ================================================================= Masa: acumulador de geometria
def _u(v):
    v = np.asarray(v, float); n = np.linalg.norm(v); return v / n if n > 1e-12 else v
def _uu(v): return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def _marco(p0, p1, arriba=None):
    """Matriz con Z de p0 a p1 y Y lo mas cerca posible de 'arriba'. Devuelve (M, largo)."""
    p0 = np.asarray(p0, float); d = np.asarray(p1, float) - p0; L = float(np.linalg.norm(d)); z = d / max(L, 1e-12)
    a = _u((0, 0, 1) if arriba is None else arriba)
    if abs(z @ a) > .9995: a = np.array((0., 1, 0)) if abs(z[1]) < .9 else np.array((1., 0, 0))
    x = _u(np.cross(a, z)); M = np.eye(4); M[:3, 0] = x; M[:3, 1] = np.cross(z, x); M[:3, 2] = z; M[:3, 3] = p0; return M, L

def _T(t=(0, 0, 0), rz=0, rx=0, ry=0, esc=None):
    M = np.array(Matrix.Translation(t) @ Euler((rx * RAD, ry * RAD, rz * RAD)).to_matrix().to_4x4())
    if esc is not None: M = M @ np.diag((*((esc,) * 3 if isinstance(esc, (int, float)) else esc), 1.0))
    return M

# caras del cubo: eje, signo, eje u, signo u, eje v  (u x v = normal hacia afuera; mismas UV que caja_uv)
_CUBO = [(0, -1, 1, -1, 2), (0, 1, 1, 1, 2), (1, -1, 0, 1, 2), (1, 1, 0, -1, 2), (2, -1, 0, -1, 1), (2, 1, 0, 1, 1)]
_LET = "xXyYzZ"
def _cubo():
    P, N = np.zeros((6, 4, 3)), np.zeros((6, 4, 3))
    for i, (k, s, u, su, v) in enumerate(_CUBO):
        N[i, :, k] = s; P[i, :, k] = (s + 1) / 2
        for j, (a, b) in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): P[i, j, u] = a if su > 0 else 1 - a; P[i, j, v] = b
    return P, N
_CP, _CN = _cubo()
def _uvcaja(P, i): k, s, u, su, v = _CUBO[i]; return np.stack([P[..., u] * su, P[..., v]], -1)
def _uvn(P, N):
    """UV por caja segun la normal media de cada cara."""
    n = np.asarray(N).mean(1); a = np.abs(n).argmax(1); sg = np.sign(n[np.arange(len(n)), a]); sg[sg == 0] = 1; U = np.empty((*P.shape[:2], 2))
    for k, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): q = a == k; g = (sg[q] if k != 1 else -sg[q])[:, None]; U[q, :, 0] = P[q][:, :, i] * g; U[q, :, 1] = P[q][:, :, j]
    return U
VETA = ("madera", "madera_vieja", "piso_madera")
def _veta(U, N, d):
    """Las tablas corren a lo largo de la dimension mayor de cada cara (en el atlas la veta va con V)."""
    n = np.asarray(N).mean(1); a = np.abs(n).argmax(1); w = np.array([d[1] > d[2], d[0] > d[2], d[0] > d[1]])[a]; U = U.copy(); U[w] = U[w][..., ::-1]; return U
def _chaflan():
    """Plantilla del cubo achaflanado: por esquina (sx,sy,sz) y eje k, la coordenada k va al ras y las otras retiradas."""
    E = [(sx, sy, sz) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]; Q, QN, T3, TN = [], [], [], []
    def nor(k, s): n = [0, 0, 0]; n[k] = s; return n
    def orden(c, n):
        pts = [np.array([E[e][j] * (1.0 if j == k else .8) for j in range(3)]) for e, k in c]; m = sum(pts) / len(pts); n = _u(n); a = _u(pts[0] - m); b = np.cross(n, a)
        return sorted(range(len(c)), key=lambda i: math.atan2((pts[i] - m) @ b, (pts[i] - m) @ a))
    for k in range(3):
        for s in (-1, 1): c = [(i, k) for i, e in enumerate(E) if e[k] == s]; o = orden(c, nor(k, s)); Q.append([c[i] for i in o]); QN.append([nor(k, s)] * 4)
    for k1 in range(3):
        for k2 in range(k1 + 1, 3):
            for s1 in (-1, 1):
                for s2 in (-1, 1):
                    c = [(i, k) for i, e in enumerate(E) if e[k1] == s1 and e[k2] == s2 for k in (k1, k2)]; n = np.array(nor(k1, s1)) + np.array(nor(k2, s2)); o = orden(c, n); Q.append([c[i] for i in o]); QN.append([nor(c[i][1], E[c[i][0]][c[i][1]]) for i in o])
    for i, e in enumerate(E): c = [(i, k) for k in range(3)]; o = orden(c, e); T3.append([c[j] for j in o]); TN.append([nor(c[j][1], e[c[j][1]]) for j in o])
    E = np.array(E, float); q, t = np.array(Q), np.array(T3); I = np.eye(3)
    return E[q[..., 0]], I[q[..., 1]], np.array(QN, float), E[t[..., 0]], I[t[..., 1]], np.array(TN, float)
_CH = _chaflan()
def _convexo(p):
    s = 0
    for i in range(len(p)):
        a, b, c = p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]; k = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(k) < 1e-12: continue
        if s and k * s < 0: return False
        s = s or k
    return True

# secciones de perfiles laminados (x = ancho, y = alto), antihorarias
def sI(h, b, tw=None, tf=None):
    tw = tw or max(.008, h * .035); tf = tf or max(.01, h * .055); a, c, w, y = b / 2, h / 2, tw / 2, h / 2 - tf
    return [(-a, -c), (a, -c), (a, -y), (w, -y), (w, y), (a, y), (a, c), (-a, c), (-a, y), (-w, y), (-w, -y), (-a, -y)]
def sC(h, b, t=.01): c = h / 2; return [(0, -c), (b, -c), (b, -c + t), (t, -c + t), (t, c - t), (b, c - t), (b, c), (0, c)]
def sL(a, t=.01): return [(0, 0), (a, 0), (a, t), (t, t), (t, a), (0, a)]
def sR(w, h): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
def sP(r, n, f=0.0): return [(r * math.cos(TAU * (i + f) / n), r * math.sin(TAU * (i + f) / n)) for i in range(n)]
def sRR(w, h, r, k=3):
    """Rectangulo de puntas redondeadas."""
    P = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): P += [(cx + r * math.cos((a + 90 * i / k) * RAD), cy + r * math.sin((a + 90 * i / k) * RAD)) for i in range(k + 1)]
    return P

SIN_AO = ("vidrio", "vidrio_edificio", "rejilla", "calco", "bolsa_plastica", "pet", "pet_verde", "pet_azul", "agua_tanque", "agua_chorro", "agua_espuma", "agua_fuente")

class Masa:
    """Cada cara guarda sus propias esquinas (posicion, normal, UV en metros, desgaste de arista): el sombreado es exacto y no hay que unir
    miles de objetos. q = nivel de detalle que se construye (0 completo, 1 medio, 2 lejano): lo que mida menos que 'umbral' (media
    geometrica de sus dos lados mayores) se descarta solo, los cilindros pierden lados y los chaflanes desaparecen."""
    def __init__(s, q=0, umbral=0.0, semilla=7):
        s.q, s.um2 = q, umbral * umbral; s.b4, s.b3, s.bc = [], [], []; s.mats = []; s.on = True; s.bd = .22
        s.e, s.cajas = [], []; s.rnd = random.Random(semilla); s.T = np.eye(4); s._mat(); s.nluz = 0; s._jc = None; s.uk = 1.0; s.uo = (0.0, 0.0); s.cq = q == 0
    # ---- estado
    def _mat(s): R = s.T[:3, :3]; d = np.linalg.det(R); s.Ri = np.linalg.inv(R); s.esp = d < 0; s.rig = abs(abs(d) - 1) < 1e-6; s.idt = np.allclose(s.T, np.eye(4), atol=1e-12)
    @contextmanager
    def en(s, t=(0, 0, 0), rz=0, rx=0, ry=0, esc=None, M=None):
        """Sistema local: traslada y gira (grados)."""
        a = s.T; s.T = a @ (M if M is not None else _T(t, rz, rx, ry, esc)); s._mat()
        try: yield s
        finally: s.T = a; s._mat()
    @contextmanager
    def hasta(s, k):
        """Lo que se dibuje adentro solo existe en los niveles 0..k."""
        a = s.on; s.on = a and s.q <= k
        try: yield s
        finally: s.on = a
    @contextmanager
    def desde(s, k):
        a = s.on; s.on = a and s.q >= k
        try: yield s
        finally: s.on = a
    @contextmanager
    def gasto(s, v):
        """Cuanto se pela la pintura (canal de borde, 0..1)."""
        a = s.bd; s.bd = v
        try: yield s
        finally: s.bd = a
    @contextmanager
    def uv(s, k=1.0, o=(0.0, 0.0)):
        """Escala y corrimiento de las UV (en metros) de lo que se dibuje adentro."""
        a = s.uk, s.uo; s.uk, s.uo = k, o
        try: yield s
        finally: s.uk, s.uo = a
    def nl(s, n): return n if s.q == 0 else max(5 if n > 6 else 4, int(n * (.6 if s.q == 1 else .34) + .5))
    def mi(s, m):
        if m not in s.mats: s.mats.append(m)
        return s.mats.index(m)
    def p(s, v): return s.T[:3, :3] @ np.asarray(v, float) + s.T[:3, 3]
    # ---- entrada de caras
    def _add(s, P, N, U, m, b=None):
        if not s.on or len(P) == 0: return
        if s.um2 > 0:
            q = P.reshape(-1, 3); e = np.sort(q.max(0) - q.min(0))
            if e[2] * e[1] < s.um2: return
        if s.uk != 1.0 or s.uo != (0.0, 0.0): U = U * s.uk + np.array(s.uo)
        if not s.idt:
            P = P @ s.T[:3, :3].T + s.T[:3, 3]; N = N @ s.Ri
            if not s.rig: N = _uu(N)
            if s.esp: P, N, U = P[:, ::-1], N[:, ::-1], U[:, ::-1]; b = b[:, ::-1] if isinstance(b, np.ndarray) else b
        # Desgaste: un numero es para la cara entera y se comprime (desde .7 el motor le saca la mitad de la pintura); los chaflanes mandan matrices y van tal cual.
        b = s.bd if b is None else b; b = min(b, .42 + max(0, b - .42) * .28) if np.ndim(b) == 0 else b
        c = P.shape[1]; G = np.broadcast_to(np.asarray(b, np.float32), P.shape[:2]); (s.b4 if c == 4 else s.b3).append((P, N, U, np.full(len(P), s.mi(m)), G))
    def tris(s): return sum(len(b[0]) for b in s.b4) * 2 + sum(len(b[0]) for b in s.b3)
    # ---- enganches, luces, colisionadores
    def eng(s, n, p, r=None, tam=None):
        if s.q: return
        q = None; R = Matrix(s.T[:3, :3].tolist()).to_quaternion()
        if r is not None: q = R @ (r if isinstance(r, Quaternion) else Vector((0, 0, 1)).rotation_difference(Vector(r)))
        elif abs(R.w) < .99999: q = R
        s.e.append((n, tuple(float(c) for c in s.p(p)), q, *(() if tam is None else (tam,))))
    def luz(s, p, d=(0, 0, -1), tam=.3):
        """Enganche luzN: +Z local = hacia donde alumbra, tamano = ancho del artefacto."""
        if s.q == 0: s.eng(f"luz{s.nluz}", p, d, tam); s.nluz += 1
    def col(s, a, b):
        """Colisionador solido (caja) en coordenadas locales."""
        if not s.cq or not s.on: return
        e = np.array([s.p((x, y, z)) for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])]); s.cajas.append((tuple(round(float(c), 3) for c in e.min(0)), tuple(round(float(c), 3) for c in e.max(0))))
    # ---- cajas y planos
    def caja(s, a, b, m, sin="", paso=None, ch=0.0, col=False, bd=None):
        """Caja entre dos esquinas. sin: caras que no se dibujan (x X y Y z Z, mayuscula = lado positivo). paso: tamano maximo de cuadricula
        (numero o por eje) para que la oclusion tenga donde apoyarse. ch: chaflan (solo nivel 0)."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        if col: s.col(a, b)
        if not s.on: return
        lo, hi = np.minimum(a, b), np.maximum(a, b); d = hi - lo; w = s.bd if bd is None else bd
        if ch > 0 and s.q == 0 and not sin:
            ch = min(ch, d.min() * .45); c, h = (lo + hi) / 2, d / 2; e, k, n, e3, k3, n3 = _CH; P = c + e * (h - ch * (1 - k)); V = (lambda P, n: _veta(_uvn(P, n), n, d)) if m in VETA else _uvn; s._add(P, n, V(P, n), m, np.where(np.arange(18)[:, None] < 6, w * .6, min(1, w * 3.2))); P = c + e3 * (h - ch * (1 - k3)); s._add(P, n3, V(P, n3), m, np.full((1, 1), min(1, w * 3.2))); return
        cs = [i for i in range(6) if _LET[i] not in sin]
        if paso is None: P = lo + _CP[cs] * d; U = np.stack([_uvcaja(P[j], i) for j, i in enumerate(cs)]); s._add(P, _CN[cs], _veta(U, _CN[cs], d) if m in VETA else U, m, w); return
        pa = (paso,) * 3 if isinstance(paso, (int, float)) else paso; f = (1.0, 2.2, 5.0)[min(s.q, 2)]; X = [np.linspace(lo[j], hi[j], max(1, math.ceil(d[j] / (pa[j] * f) - 1e-6)) + 1) if pa[j] else np.array((lo[j], hi[j])) for j in range(3)]
        for i in cs: k, sg, u, su, v = _CUBO[i]; s._reja(k, sg, hi[k] if sg > 0 else lo[k], u, su, v, X[u], X[v], m, w)
    def _reja(s, k, sg, c, u, su, v, A, C, m, bd=None, hueco=None):
        A = A if su > 0 else A[::-1]; i, j = np.meshgrid(np.arange(len(A) - 1), np.arange(len(C) - 1), indexing="ij"); i, j = i.ravel(), j.ravel()
        if hueco:
            ma, mc = (A[i] + A[i + 1]) / 2, (C[j] + C[j + 1]) / 2; ok = np.ones(len(i), bool)
            for h in hueco: ok &= ~((ma > min(h[0], h[2])) & (ma < max(h[0], h[2])) & (mc > min(h[1], h[3])) & (mc < max(h[1], h[3])))
            i, j = i[ok], j[ok]
        P = np.zeros((len(i), 4, 3)); P[:, :, k] = c; P[:, :, u] = np.stack([A[i], A[i + 1], A[i + 1], A[i]], 1); P[:, :, v] = np.stack([C[j], C[j], C[j + 1], C[j + 1]], 1); N = np.zeros_like(P); N[:, :, k] = sg
        s._add(P, N, np.stack([P[..., u] * su, P[..., v]], -1), m, bd)
    def bloque(s, c, t, m, **k): c, t = np.asarray(c, float), np.asarray(t, float) / 2; s.caja(c - t, c + t, m, **k)
    def plano(s, k, sg, c, a0, b0, a1, b1, m, paso=None, huecos=(), bd=0.0):
        """Rectangulo perpendicular al eje k ('x','y','z') en la coordenada c, mirando hacia sg, con huecos (a0,b0,a1,b1) en los otros dos ejes
        (en orden x,y,z). La cuadricula respeta los bordes de los huecos."""
        k = "xyz".index(k); _, _, u, su, v = next(q for q in _CUBO if q[0] == k and q[1] == sg); paso = (paso or 1e9) * (1.0, 2.2, 5.0)[min(s.q, 2)]
        def cortes(lo, hi, extra):
            q = sorted({lo, hi, *[min(max(e, lo), hi) for e in extra]}); o = [q[0]]
            for i in range(1, len(q)): n = max(1, math.ceil((q[i] - q[i - 1]) / paso - 1e-6)); o += [q[i - 1] + (q[i] - q[i - 1]) * j / n for j in range(1, n + 1)]
            return np.array(o)
        s._reja(k, sg, c, u, su, v, cortes(a0, a1, [e for h in huecos for e in (h[0], h[2])]), cortes(b0, b1, [e for h in huecos for e in (h[1], h[3])]), m, bd, list(huecos))
    def pared(s, eje, c, esp, a0, a1, z0, z1, m, mout=None, huecos=(), paso=None, col=True, canto=None):
        """Muro de espesor 'esp' centrado en la coordenada c del eje ('x' o 'y'). m: material de la cara que mira al origen, mout: la de afuera.
        huecos: (a0, z0, a1, z1). Agrega jambas, tapas y colisionadores por pano."""
        sg = 1 if c < 0 else -1; h = esp / 2; canto = canto or m; P = (lambda a, w, z: (c + w, a, z)) if eje == "x" else (lambda a, w, z: (a, c + w, z)); V = (lambda a, z: (0, a, z)) if eje == "x" else (lambda a, z: (a, 0, z))
        s.plano(eje, sg, c + sg * h, a0, z0, a1, z1, m, paso, huecos); s.plano(eje, -sg, c - sg * h, a0, z0, a1, z1, mout or m, paso, huecos)
        def borde(u0, v0, u1, v1, n):
            k = max(1, math.ceil(math.hypot(u1 - u0, v1 - v0) / (paso * (1, 2.2, 5)[min(s.q, 2)]))) if paso else 1
            for i in range(k): f, g = i / k, (i + 1) / k; a, b, d, e = u0 + (u1 - u0) * f, v0 + (v1 - v0) * f, u0 + (u1 - u0) * g, v0 + (v1 - v0) * g; s.cuad(P(a, -h, b), P(a, h, b), P(d, h, e), P(d, -h, e), canto, n=V(*n))
        for a, z, a2, zz in huecos:
            w = max(z, z0); borde(a, w, a, zz, (1, 0)); borde(a2, w, a2, zz, (-1, 0))
            if zz < z1 - 1e-6: borde(a, zz, a2, zz, (0, -1))
            if z > z0 + 1e-6: borde(a, w, a2, w, (0, 1))
        borde(a0, z0, a0, z1, (-1, 0)); borde(a1, z0, a1, z1, (1, 0)); x = a0
        for a, _, a2, zz in sorted(huecos):
            if zz >= z1 - 1e-6:
                if a > x + 1e-6: borde(x, z1, a, z1, (0, 1))
                x = max(x, a2)
        if a1 > x + 1e-6: borde(x, z1, a1, z1, (0, 1))
        if col and s.q == 0:
            x = a0
            for a, z, a2, zz in sorted(huecos):
                if a > x + .01: s.col(P(x, -h, z0), P(a, h, z1))
                if z > z0 + .05: s.col(P(a, -h, z0), P(a2, h, z))
                if zz < z1 - .01: s.col(P(a, -h, zz), P(a2, h, z1))
                x = max(x, a2)
            if a1 > x + .01: s.col(P(x, -h, z0), P(a1, h, z1))
    # ---- caras sueltas
    def cuad(s, a, b, c, d, m, uv=None, n=None, doble=False, bd=0.0):
        """Cuadrilatero. n: hacia donde tiene que mirar (corrige el orden)."""
        if not s.on: return
        P = np.array([a, b, c, d], float); N = _u(np.cross(P[2] - P[0], P[3] - P[1]))
        if n is not None and N @ np.asarray(n, float) < 0: P = P[::-1]; N = -N; uv = uv[::-1] if uv is not None else None
        NN = np.broadcast_to(N, (1, 4, 3)); U = np.array(uv, float)[None] if uv is not None else _uvn(P[None], NN); s._add(P[None], NN, U, m, bd)
        if doble: s._add(P[None, ::-1] - N * .0008, -NN, U[:, ::-1], m, bd)
    def tri(s, a, b, c, m, n=None, bd=0.0):
        if not s.on: return
        P = np.array([a, b, c], float); N = _u(np.cross(P[1] - P[0], P[2] - P[0]))
        if n is not None and N @ np.asarray(n, float) < 0: P = P[::-1]; N = -N
        NN = np.broadcast_to(N, (1, 3, 3)); s._add(P[None], NN, _uvn(P[None], NN), m, bd)
    def parche(s, a, b, c, d, m, paso=2.0, n=None, bd=0.0, uv0=(0, 0), giro=False):
        """Cuadrilatero grande (rampa, talud) subdividido; UV en metros a lo largo de ab (u) y ad (v)."""
        if not s.on: return
        a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d))
        if n is not None and np.cross(c - a, d - b) @ np.asarray(n, float) < 0: a, b, c, d = b, a, d, c
        f = paso * (1, 2.2, 5)[min(s.q, 2)]; lu, lv = max(np.linalg.norm(b - a), np.linalg.norm(c - d)), max(np.linalg.norm(d - a), np.linalg.norm(c - b)); nu, nv = max(1, math.ceil(lu / f - 1e-6)), max(1, math.ceil(lv / f - 1e-6)); x, y = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); G = (a * ((1 - x) * (1 - y))[..., None] + b * (x * (1 - y))[..., None] + c * (x * y)[..., None] + d * ((1 - x) * y)[..., None]); W = np.stack([x * lu + uv0[0], y * lv + uv0[1]], -1); W = W[..., ::-1] if giro else W
        Q = lambda A: np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 4, A.shape[-1]); P = Q(G); N = _uu(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1])); s._add(P, np.repeat(N[:, None], 4, 1), Q(W), m, bd)
    def _poli(s, pts, z, sg, m, agujeros=(), bd=0.0):
        """Poligono 2D (XY local) triangulado a la altura z mirando a +-Z."""
        L = [list(pts)] + [list(a) for a in agujeros]; F = np.array([p[:2] for l in L for p in l], float)
        if len(L) == 1 and _convexo(L[0]): I = [(0, i, i + 1) for i in range(1, len(F) - 1)]
        else: I = _tesela([[(p[0], p[1], 0) for p in l] for l in L])
        I = np.array(I); q = F[I]; e1, e2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; ar = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]; ok = np.abs(ar) > 1e-10; I, ar = I[ok], ar[ok]
        if len(I) == 0: return
        I = np.where((ar * sg > 0)[:, None], I, I[:, ::-1]); P = np.concatenate([F[I], np.full((*I.shape, 1), float(z))], -1); N = np.zeros_like(P); N[..., 2] = sg; s._add(P, N, P[..., :2] * (sg, 1), m, bd)
    def losa(s, pts, z0, z1, m, ml=None, agujeros=(), tapas="+-", bd=None, liso=0):
        """Placa horizontal de contorno libre entre z0 y z1."""
        if not s.on: return
        for t, z, sg in (("+", z1, 1), ("-", z0, -1)):
            if t in tapas: s._poli(pts, z, sg, m, agujeros, 0.0 if bd is None else bd)
        for i, l in enumerate([list(pts)] + [list(a) for a in agujeros]): q = np.array(l, float); r = np.roll(q, -1, 0); ar = np.sum(q[:, 0] * r[:, 1] - r[:, 0] * q[:, 1]); s._lados(q if (ar > 0) == (i == 0) else q[::-1], z0, z1, ml or m, bd, liso)
    def poli3(s, P, m, bd=0.0):
        """Poligono plano 3D (convexo o no), normal segun el orden de los puntos."""
        if not s.on: return
        P = np.asarray(P, float); n = _u(np.cross(P, np.roll(P, -1, 0)).sum(0)); I = np.array(_tesela([P]) if len(P) > 3 else [(0, 1, 2)]); q = P[I]; w = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) @ n; ok = np.abs(w) > 1e-12; I, w = I[ok], w[ok]
        if len(I): I = np.where((w > 0)[:, None], I, I[:, ::-1]); q = P[I]; N = np.broadcast_to(n, q.shape); s._add(q, N, _uvn(q, N), m, bd)
    def _lados(s, q, z0, z1, m, bd=None, liso=0):
        n = len(q); r = np.roll(q, -1, 0); d = r - q; L = np.linalg.norm(d, axis=1); ok = L > 1e-9; u1 = np.cumsum(L); u0 = u1 - L; nn = np.stack([d[:, 1], -d[:, 0]], 1) / np.maximum(L, 1e-9)[:, None]; Na, Nb = nn.copy(), nn.copy()
        if liso: pr = np.roll(nn, 1, 0); c = (nn * pr).sum(1) > math.cos(liso * RAD); md = _uu(nn + pr); Na[c] = md[c]; c2 = np.roll(c, -1); Nb[c2] = np.roll(md, -1, 0)[c2]
        P = np.zeros((n, 4, 3)); P[:, 0, :2] = q; P[:, 1, :2] = r; P[:, 2, :2] = r; P[:, 3, :2] = q; P[:, :2, 2] = z0; P[:, 2:, 2] = z1; N = np.zeros((n, 4, 3)); N[:, 0, :2] = Na; N[:, 3, :2] = Na; N[:, 1, :2] = Nb; N[:, 2, :2] = Nb
        U = np.zeros((n, 4, 2)); U[:, 0, 0] = u0; U[:, 3, 0] = u0; U[:, 1, 0] = u1; U[:, 2, 0] = u1; U[:, :2, 1] = z0; U[:, 2:, 1] = z1; s._add(P[ok], N[ok], U[ok], m, bd)
    # ---- barras, canos y revoluciones
    def extru(s, sec, p0, p1, m, arriba=None, tapas=True, liso=0, cortes=0.0, bd=None):
        """Perfil 2D (antihorario, Y local hacia 'arriba') de p0 a p1. cortes>0 agrega un anillo a esa distancia de cada punta (oclusion)."""
        if not s.on: return
        M, L = _marco(p0, p1, arriba)
        if L < 1e-6: return
        with s.en(M=M):
            zs = [0, L] if not cortes or L < cortes * 3 or s.q else [0, cortes, L - cortes, L]; q = np.array(sec, float)
            for i in range(len(zs) - 1): s._lados(q, zs[i], zs[i + 1], m, bd, liso)
            if tapas: s._poli(sec, 0, -1, m); s._poli(sec, L, 1, m)
    def viga(s, p0, p1, w, h, m, arriba=None, tapas=True, cortes=0.0, bd=None): s.extru(sR(w, h), p0, p1, m, arriba, tapas, 0, cortes, bd)
    def vigaI(s, p0, p1, h, b, m, arriba=None, tapas=False, cortes=0.0):
        if s.q == 0 or (s.q == 1 and h >= .5): s.extru(sI(h, b), p0, p1, m, arriba, tapas, 0, cortes)
        else: s.extru(sR(b * .8, h), p0, p1, m, arriba, False)
    def vigaC(s, p0, p1, h, b, m, arriba=None, t=.012): s.extru(sC(h, b, t) if s.q == 0 else [(0, -h / 2), (b, -h / 2), (b, h / 2), (0, h / 2)], p0, p1, m, arriba, False)
    def vigaL(s, p0, p1, a, m, arriba=None, t=.01): s.extru(sL(a, t) if s.q == 0 else [(0, 0), (a, 0), (0, a)], p0, p1, m, arriba, False)
    def cil(s, p0, p1, r, m, n=12, r1=None, tapas="01", bd=None, cortes=None):
        """Cilindro o cono truncado entre dos puntos. cortes: anillos extra para la oclusion (distancia a cada punta, o lista de fracciones)."""
        if not s.on: return
        n = s.nl(n); r1 = r if r1 is None else r1; M, L = _marco(p0, p1)
        if L < 1e-7: return
        a = np.arange(n + 1) * TAU / n; c, d = np.cos(a), np.sin(a); per = TAU * max(r, r1); rep = max(1, round(per)) if per > .5 else per; u = np.arange(n + 1) * rep / n; k = (r - r1) / L; q = 1 / math.hypot(1, k); i = np.arange(n); j = i + 1; o = 0 * c
        A, D, H = np.stack([c * r, d * r, o], 1), np.stack([c * r1, d * r1, o + L], 1), np.stack([c * q, d * q, o + k * q], 1); W0, W1 = np.stack([u, o], 1), np.stack([u, o + L], 1); b = s.bd * .4 if bd is None else bd
        with s.en(M=M):
            if r1 < 1e-7: s._add(np.stack([A[i], A[j], D[i]], 1), np.stack([H[i], H[j], _uu(H[i] + H[j])], 1), np.stack([W0[i], W0[j], (W1[i] + W1[j]) / 2], 1), m, b)
            else:
                fr = [0, 1] if not cortes or s.q > 1 else [0, *([cortes / L, 1 - cortes / L] if isinstance(cortes, (int, float)) and cortes < L * .45 else cortes if not isinstance(cortes, (int, float)) else []), 1]
                for f, g in zip(fr[:-1], fr[1:]): a0, a1, w0, w1 = A + (D - A) * f, A + (D - A) * g, W0 + (W1 - W0) * f, W0 + (W1 - W0) * g; s._add(np.stack([a0[i], a0[j], a1[j], a1[i]], 1), np.stack([H[i], H[j], H[j], H[i]], 1), np.stack([w0[i], w0[j], w1[j], w1[i]], 1), m, b)
            if "0" in tapas and r > 0: s._poli(A[:-1, :2], 0, -1, m)
            if "1" in tapas and r1 > 1e-7: s._poli(D[:-1, :2], L, 1, m)
    def barra(s, p0, p1, r, m, n=6): s.cil(p0, p1, r, m, n, tapas="")
    def tubo(s, pts, r, m, n=8, codo=0.0, seg=4, tapas=True, bd=None, cerrado=False):
        """Cano a lo largo de una polilinea con codos redondeados (codo = radio de giro). r puede ser una lista por punto si codo = 0."""
        if not s.on: return
        P = [np.asarray(p, float) for p in pts]; n = s.nl(n); seg = (seg, max(2, seg // 2), 1, 1)[s.q]
        if codo > 0 and len(P) > 2:
            Q = [P[0]]
            for i in range(1, len(P) - 1):
                b = P[i]; d1, d2 = P[i - 1] - b, P[i + 1] - b; l1, l2 = np.linalg.norm(d1), np.linalg.norm(d2); u1, u2 = d1 / max(l1, 1e-9), d2 / max(l2, 1e-9); an = math.acos(float(np.clip(u1 @ u2, -1, 1)))
                if an > math.pi - .02 or an < .02: Q.append(b); continue
                t = min(codo / math.tan(an / 2), l1 * .49, l2 * .49); rr = t * math.tan(an / 2); ce = b + _u(u1 + u2) * rr / math.sin(an / 2); a, e = b + u1 * t - ce, b + u2 * t - ce; w = math.pi - an
                for k in range(seg + 1): f = k / seg; Q.append(ce + (a * math.sin((1 - f) * w) + e * math.sin(f * w)) / math.sin(w))
            Q.append(P[-1]); P = Q
        P = np.array(P); m_ = len(P); d = np.diff(np.concatenate([P, P[:1]]), axis=0); L = np.linalg.norm(d, axis=1); d = d / np.maximum(L, 1e-9)[:, None]; T = _uu(d + np.roll(d, 1, 0))
        if not cerrado: T[0] = d[0]; T[-1] = d[-2]
        u = _u(np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0))); an = np.arange(n + 1) * TAU / n; C, S = np.cos(an)[:, None], np.sin(an)[:, None]; A = []; R = list(r) if isinstance(r, (list, tuple, np.ndarray)) else [r] * m_
        for i in range(m_): u = _u(u - T[i] * (u @ T[i])); A.append(u * C + np.cross(T[i], u) * S)
        A = np.array(A); V = P[:, None] + A * np.array(R)[:, None, None]
        if not cerrado:
            for i in range(1, m_ - 1):  # inglete: compensa el ancho en los codos vivos
                c = max(.4, float(d[i - 1] @ T[i]))
                if c < .999: lat = _u(np.cross(_u(np.cross(d[i - 1], d[i])), T[i])); V[i] = P[i] + (A[i] + lat * ((A[i] @ lat)[:, None]) * (1 / c - 1)) * R[i]
        ac = np.concatenate([[0], np.cumsum(L)]); va = np.arange(n + 1) / n * TAU * float(max(R)); q, nn, uu = [], [], []; k = np.arange(n)
        for i in range(m_ - 1 + bool(cerrado)):
            j = (i + 1) % m_; vj, aj = V[j], A[j]; x, y = 0 * va + ac[i], 0 * va + ac[i + 1]
            if cerrado and j == 0: sh = int(np.argmin(np.linalg.norm(A[0][:-1] - A[-1][0], axis=1))); ix = (np.arange(n + 1) + sh) % n; vj, aj = V[0][ix], A[0][ix]
            q.append(np.stack([V[i][k], V[i][k + 1], vj[k + 1], vj[k]], 1)); nn.append(np.stack([A[i][k], A[i][k + 1], aj[k + 1], aj[k]], 1)); W0, W1 = np.stack([x, va], 1), np.stack([y, va], 1); uu.append(np.stack([W0[k], W0[k + 1], W1[k + 1], W1[k]], 1))
        s._add(np.concatenate(q), np.concatenate(nn), np.concatenate(uu), m, s.bd * .4 if bd is None else bd)
        if tapas and not cerrado:
            t = np.array([(0, a, a + 1) for a in range(1, n - 1)])
            for i, sg in ((0, -1), (-1, 1)): F = V[i][:-1][t if sg > 0 else t[:, ::-1]]; s._add(F, np.broadcast_to(T[i] * sg, F.shape), np.stack([F @ A[i][0], F @ A[i][n // 4]], -1), m, 0)
    def torno(s, perfil, m, n=32, ang=(0, 360), arista=32, c=(0, 0, 0), eje=(0, 0, 1), bd=None):
        """Revolucion alrededor de 'eje' por c. perfil [(r,z)] subiendo = cara hacia afuera. m: material o lista por tramo."""
        if not s.on: return
        P = [(max(0., r), z) for r, z in perfil]; k = len(P); full = abs(ang[1] - ang[0] - 360) < 1e-6; n = s.nl(n); a = (ang[0] + (ang[1] - ang[0]) * np.arange(n + 1) / n) * RAD; C, S = np.cos(a), np.sin(a); d = [(P[i + 1][0] - P[i][0], P[i + 1][1] - P[i][1]) for i in range(k - 1)]; L = [math.hypot(*x) for x in d]; nr = [(x[1] / max(l, 1e-9), -x[0] / max(l, 1e-9)) for x, l in zip(d, L)]
        per = abs(a[-1] - a[0]) * max(r for r, _ in P); rep = max(1, round(per)) if per > .5 and full else per; u = np.arange(n + 1) * rep / n; arc = np.concatenate([[0], np.cumsum(L)]); i = np.arange(n); j = i + 1; ca = math.cos(arista * RAD); Mz, _ = _marco((0, 0, 0), eje); Mz[:3, 3] = c; b = s.bd * .5 if bd is None else bd
        nor = lambda x: np.stack([C * x[0], S * x[0], 0 * C + x[1]], 1)
        def med(t, w):  # normal en la junta entre los tramos t y w
            if 0 <= w < k - 1 and L[w] > 1e-9 and nr[w][0] * nr[t][0] + nr[w][1] * nr[t][1] > ca: v = (nr[t][0] + nr[w][0], nr[t][1] + nr[w][1]); h = math.hypot(*v) or 1; return (v[0] / h, v[1] / h)
            return nr[t]
        with s.en(M=Mz):
            for t in range(k - 1):
                if L[t] < 1e-9: continue
                (r0, z0), (r1, z1) = P[t], P[t + 1]; N0, N1 = nor(med(t, t - 1)), nor(med(t, t + 1)); A, D = np.stack([C * r0, S * r0, 0 * C + z0], 1), np.stack([C * r1, S * r1, 0 * C + z1], 1); W0, W1 = np.stack([u, 0 * u + arc[t]], 1), np.stack([u, 0 * u + arc[t + 1]], 1); mm = m if isinstance(m, str) else m[t]
                if r0 < 1e-7 and r1 < 1e-7: continue
                if r0 < 1e-7: s._add(np.stack([A[i], D[j], D[i]], 1), np.stack([N0[i], N1[j], N1[i]], 1), np.stack([W0[i], W1[j], W1[i]], 1), mm, b)
                elif r1 < 1e-7: s._add(np.stack([A[i], A[j], D[i]], 1), np.stack([N0[i], N0[j], N1[i]], 1), np.stack([W0[i], W0[j], W1[i]], 1), mm, b)
                else: s._add(np.stack([A[i], A[j], D[j], D[i]], 1), np.stack([N0[i], N0[j], N1[j], N1[i]], 1), np.stack([W0[i], W0[j], W1[j], W1[i]], 1), mm, b)
    def esfera(s, c, r, m, n=16, esc=None, desde=0, hasta_=180, eje=(0, 0, 1)):
        k = max(3, s.nl(n) // 2); M, _ = _marco((0, 0, 0), eje); M[:3, 3] = c; M = M @ np.diag((*(esc or (1, 1, 1)), 1.0))
        with s.en(M=M): s.torno([(r * math.sin((desde + (hasta_ - desde) * i / k) * RAD), -r * math.cos((desde + (hasta_ - desde) * i / k) * RAD)) for i in range(k + 1)], m, n, arista=75)
    def toro(s, c, R, r, m, n=24, k=8, eje=(0, 0, 1), ang=(0, 360)):
        M, _ = _marco((0, 0, 0), eje); M[:3, 3] = c; full = ang[1] - ang[0] >= 359.9; q = s.nl(n)
        with s.en(M=M): s.tubo([(R * math.cos((ang[0] + (ang[1] - ang[0]) * i / q) * RAD), R * math.sin((ang[0] + (ang[1] - ang[0]) * i / q) * RAD), 0) for i in range(q + (not full))], r, m, k, cerrado=full)
    def loft(s, secs, m, cerrado=True, liso=40, tapas=(False, False), bd=None, mats=None):
        """Superficie por secciones (m x k x 3) con sombreado por angulo. mats: funcion (i, j) -> material por celda."""
        if not s.on: return
        V = np.asarray(secs, float); a, k = V.shape[:2]; kk = k if cerrado else k - 1; j1 = np.arange(kk); j2 = (j1 + 1) % k; Q = np.stack([V[:-1][:, j1], V[:-1][:, j2], V[1:][:, j2], V[1:][:, j1]], 2)
        fn = np.cross(Q[..., 2, :] - Q[..., 0, :], Q[..., 3, :] - Q[..., 1, :]); ar = np.linalg.norm(fn, axis=-1, keepdims=True); fu = fn / np.maximum(ar, 1e-12); N = np.repeat(fu[:, :, None], 4, 2).copy(); co = math.cos(liso * RAD)
        if liso:
            ac = np.zeros_like(N)
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    I = np.arange(a - 1) + di; J = np.arange(kk) + dj; vi = (I >= 0) & (I < a - 1); vj = np.ones(kk, bool) if cerrado else (J >= 0) & (J < kk); f = fu[np.clip(I, 0, a - 2)][:, J % kk]; w = ar[np.clip(I, 0, a - 2)][:, J % kk]; ok = ((f * fu).sum(-1, keepdims=True) > co) & vi[:, None, None] & vj[None, :, None]
                    for c, (ei, ej) in enumerate(((-1, -1), (-1, 1), (1, 1), (1, -1))):
                        if di in (0, ei) and dj in (0, ej): ac[:, :, c] += np.where(ok, f * w, 0)
            N = _uu(ac)
        W = np.concatenate([V, V[:, :1]], 1) if cerrado else V; ju = np.concatenate([np.zeros((a, 1)), np.cumsum(np.linalg.norm(np.diff(W, axis=1), axis=-1), 1)], 1); jv = np.repeat(np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=-1).mean(1))])[:, None], kk, 1)
        U = np.stack([np.stack([ju[:-1, :-1], jv[:-1]], -1), np.stack([ju[:-1, 1:], jv[:-1]], -1), np.stack([ju[1:, 1:], jv[1:]], -1), np.stack([ju[1:, :-1], jv[1:]], -1)], 2); ok = ar[..., 0] > 1e-10; b = s.bd * .4 if bd is None else bd
        if mats is None: s._add(Q[ok], N[ok], U[ok], m, b)
        else:
            G = np.array([[s.mi(mats(i, j) or m) for j in range(kk)] for i in range(a - 1)])
            for g in np.unique(G): t = ok & (G == g); s._add(Q[t], N[t], U[t], s.mats[g], b)
        if tapas[0]: s.poli3(V[0][::-1], m)
        if tapas[1]: s.poli3(V[-1], m)
    def tela(s, G, m, sep=.0016, liso=80, bd=None):
        """Tela de dos caras: la segunda es la misma grilla traspuesta (mira para el otro lado y parte cada cuadro por la MISMA diagonal) y va 'sep' por detras. Con las filas al reves las diagonales se cruzan y una cara atraviesa a la otra."""
        s.loft(G, m, cerrado=False, liso=liso, bd=bd); V = np.asarray(G, float); N = _uu(np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0))); s.loft(np.swapaxes(V - N * sep, 0, 1), m, cerrado=False, liso=liso, bd=bd)
    # ---- copias
    def pegar(s, o, t=(0, 0, 0), rz=0, rx=0, ry=0, esc=None, M=None):
        """Agrega otra Masa ya construida con una transformacion."""
        if not s.on: return
        if o._jc is None: o._jc = [tuple(np.concatenate([b[i] for b in L]) for i in range(5)) for L in (o.b4, o.b3) if L]
        with s.en(t, rz, rx, ry, esc, M):
            u, s.um2 = s.um2, 0
            for P, N, U, k, b in o._jc:
                for g in np.unique(k): q = k == g; s._add(P[q], N[q], U[q], o.mats[g], b[q])
            s.um2 = u
            for c in o.bc: s._addc(*c)
            for c in o.cajas: s.col(*c)
            for e in (o.e if s.q == 0 else ()):
                if e[0].startswith("luz"): s.luz(e[1], tuple((e[2] or Quaternion()) @ Vector((0, 0, 1))), e[3] if len(e) > 3 else .3)
    def hija(s, um=None): return Masa(s.q, math.sqrt(s.um2) if um is None else um, s.rnd.randint(0, 9999))
    # ---- calcomanias
    def _addc(s, P, N, U):
        if not s.on: return
        q = P.reshape(-1, 3); e = np.sort(q.max(0) - q.min(0))
        if s.q > 1 or (s.um2 and e[2] * e[1] < s.um2 * 9): return
        P = P @ s.T[:3, :3].T + s.T[:3, 3]; N = _uu(N @ s.Ri)
        if s.esp: P, N, U = P[:, ::-1], N[:, ::-1], U[:, ::-1]
        s.bc.append((P, N, U))
    def calco(s, n, p, normal, alto, giro=0, ancho=None, sep=None):
        """Calcomania plana de datos/calcos.json (giro en grados, antihorario)."""
        if not s.on: return
        u0, v0, u1, v1, r = B._calco_uv(n); w = ancho or alto * r; k = _u(normal); up = np.array((0, 0, 1.)) if abs(k[2]) < .95 else np.array((0, 1., 0)); x = _u(np.cross(up, k)); y = np.cross(k, x); c, q = math.cos(giro * RAD), math.sin(giro * RAD); X, Y = x * c + y * q, y * c - x * q
        o = np.asarray(p, float) + k * (sep if sep is not None else max(.0008, min(.03, alto * .004))); P = np.array([[o + X * (a * w / 2) + Y * (b * alto / 2) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]]); s._addc(P, np.broadcast_to(k, P.shape), np.array([[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]]))
    def calco_cil(s, n, R, ang, z, alto, giro=0, ancho=None, sep=None, dentro=False):
        """Calcomania curvada sobre un cilindro de radio R alrededor del Z local (ang en grados)."""
        if not s.on: return
        u0, v0, u1, v1, r = B._calco_uv(n); w = ancho or alto * r; e = (sep if sep is not None else max(.0008, R * .0016)) * (-1 if dentro else 1); c, q = math.cos(giro * RAD), math.sin(giro * RAD); nu = max(2, math.ceil((abs(w * c) + abs(alto * q)) / R / (6 * RAD))); nv = nu if giro % 180 else 1; sg = -1 if dentro else 1; P, N, U = [], [], []
        def f(a, b): x, y = (a - .5) * w * sg, (b - .5) * alto; t = ang * RAD + (x * c - y * q) / R; return (math.cos(t), math.sin(t), z + x * q + y * c)
        for j in range(nv):
            for i in range(nu): e4 = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]; g = [f(*x) for x in e4]; P.append([(a * (R + e), b * (R + e), h) for a, b, h in g]); N.append([(a * sg, b * sg, 0) for a, b, _ in g]); U.append([(u0 + (u1 - u0) * a, v0 + (v1 - v0) * b) for a, b in e4])
        s._addc(np.array(P), np.array(N, float), np.array(U))
    def numero(s, n, p, normal, alto, giro=0, sep=None):
        """Numero de varias cifras con las calcomanias num_*."""
        t = str(n); w = [alto * B._calco_uv("num_" + c)[4] for c in t]; k = _u(normal); up = np.array((0, 0, 1.)) if abs(k[2]) < .95 else np.array((0, 1., 0)); x = _u(np.cross(up, k)); X = x * math.cos(giro * RAD) + np.cross(k, x) * math.sin(giro * RAD); g = alto * .06; a = -(sum(w) + g * (len(t) - 1)) / 2
        for c, l in zip(t, w): s.calco("num_" + c, np.asarray(p, float) + X * (a + l / 2), normal, alto, giro, sep=sep); a += l + g
    # ---- objetos de la biblioteca
    def tomar(s, o, t=(0, 0, 0), rz=0, rx=0, ry=0, esc=None, M=None, bd=None):
        """Absorbe un objeto de Blender hecho con ignis_bl (chaflanes, booleanas, subdivision)."""
        me = o.data; bm = bmesh.new(); bm.from_mesh(me); ng = [f for f in bm.faces if len(f.verts) > 4]
        if ng: bmesh.ops.triangulate(bm, faces=ng); bm.to_mesh(me)
        bm.free(); nl, nv, nf = len(me.loops), len(me.vertices), len(me.polygons); co, vi, cn, uv, lt, ls, mi = np.empty(nv * 3, np.float32), np.empty(nl, np.int32), np.empty(nl * 3, np.float32), np.empty(nl * 2, np.float32), *(np.empty(nf, np.int32) for _ in range(3)); me.vertices.foreach_get("co", co); me.loops.foreach_get("vertex_index", vi); me.corner_normals.foreach_get("vector", cn); me.uv_layers.active.data.foreach_get("uv", uv)
        for a, v in (("loop_total", lt), ("loop_start", ls), ("material_index", mi)): me.polygons.foreach_get(a, v)
        g = _bordes_bib(me, co.reshape(-1, 3), vi) / 255.0 if bd is None else np.full(nl, bd); co = co.reshape(-1, 3)[vi].astype(float); cn = cn.reshape(-1, 3).astype(float); uv = uv.reshape(-1, 2).astype(float); ms = [x.name.split(".")[0] for x in me.materials]
        with s.en(t, rz, rx, ry, esc, M):
            for c in (3, 4):
                for k in np.unique(mi): f = ls[(lt == c) & (mi == k)]; i = f[:, None] + np.arange(c); s._add(co[i], cn[i], uv[i], ms[k], g[i])
        quitar(o)
    # ---- salida a Blender
    def _malla_bl(s, nombre, L, mats, calcos=()):
        d = {c: [b for b in L if b[0].shape[1] == c] for c in (4, 3)}; mats = list(mats)
        if calcos: mats.append("calco"); d[4] = d[4] + [(P, N, U, np.full(len(P), len(mats) - 1), np.zeros(P.shape[:2], np.float32)) for P, N, U in calcos]
        nq, nt = (sum(len(b[0]) for b in d[c]) for c in (4, 3)); J = lambda i, c: np.concatenate([b[i].reshape(-1, c) for k in (4, 3) for b in d[k]]).astype(np.float32); P, N, U, G = J(0, 3), J(1, 3), J(2, 2), J(4, 1); K = np.concatenate([b[3] for k in (4, 3) for b in d[k]]).astype(np.int32); nl, nf = len(P), nq + nt
        me = bpy.data.meshes.new(nombre); me.vertices.add(nl); me.vertices.foreach_set("co", P.ravel()); me.loops.add(nl); me.loops.foreach_set("vertex_index", np.arange(nl, dtype=np.int32)); me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32))
        for m in mats: me.materials.append(mat_v(m))
        me.polygons.foreach_set("material_index", K); me.polygons.foreach_set("use_smooth", np.ones(nf, bool)); me.update(calc_edges=True); me.uv_layers.new(name="UV").data.foreach_set("uv", U.ravel()); me.attributes.new("borde", "FLOAT", "CORNER").data.foreach_set("value", G.ravel()); me.normals_split_custom_set(N); o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o); return o
    def objeto(s, nombre): return s._malla_bl(nombre, s.b4 + s.b3, s.mats, s.bc if s.q else ())
    def obj_calcos(s, nombre): return s._malla_bl(nombre + "_calcos", [], [], s.bc) if s.bc else None

def _tesela(L):
    from mathutils.geometry import tessellate_polygon
    return tessellate_polygon([[Vector(p) for p in l] for l in L])

def mat_v(n):
    """Material de la biblioteca; a la rejilla se le agrega el recorte que hace el motor."""
    nuevo = n not in B._mats; m = mat(n)
    if nuevo and n == "rejilla":
        nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); im = [q for q in nt.nodes if q.type == "TEX_IMAGE" and q.image and q.image.name.startswith("rejilla_m")]
        if im: sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(im[0].outputs["Color"], sp.inputs["Color"]); g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .35; nt.links.new(sp.outputs["Blue"], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs["Alpha"])
    return m

# el canal de borde sale del atributo 'borde' (por esquina) cuando la malla lo trae
_bordes_bib = getattr(B, "_bordes_bib", B._bordes); B._bordes_bib = _bordes_bib
def _bordes_masa(me, co, vi):
    a = me.attributes.get("borde")
    if a is None or a.domain != "CORNER": return _bordes_bib(me, co, vi)
    q = np.empty(len(vi), np.float32); a.data.foreach_get("value", q); return (np.clip(q, 0, 1) * 255).astype(np.uint8)
B._bordes = _bordes_masa

# ================================================================= oclusion
_CACHE = os.environ.get("IGNIS_CACHE", os.path.join(tempfile.gettempdir(), "ignis_ao"))
ALZA = 0.0  # cuanto se despega la muestra de la cara: con ~2 cm las chapitas y molduras apoyadas encima no dejan negra a la cara de abajo
def oclusion(o, dist, muestras=48, suelo=None, retiro=.35):
    """Oclusion por esquina medida un poco adentro de cada cara (no en la arista, que siempre da negro) y promediada entre esquinas
    coincidentes de igual normal. En las caras mucho mas grandes que 'dist', y en las que tienen todas las esquinas metidas dentro de otra
    pieza, pesa ademas una muestra del centro: si no, una viga con las puntas adentro de las columnas quedaria negra entera. Los vidrios, rejillas y calcomanias no tapan. Cache por contenido."""
    me = o.data; nl, nf = len(me.loops), len(me.polygons); P, N, ls, lt, mi = np.empty(nl * 3, np.float32), np.empty(nl * 3, np.float32), *(np.empty(nf, np.int32) for _ in range(3)); me.vertices.foreach_get("co", P); me.corner_normals.foreach_get("vector", N); P, N = P.reshape(-1, 3), N.reshape(-1, 3)
    for a, v in (("loop_total", lt), ("loop_start", ls), ("material_index", mi)): me.polygons.foreach_get(a, v)
    nom = [m.name.split(".")[0] for m in me.materials]; tapa = np.array([not (n in SIN_AO or n.startswith(("luz_", "led_"))) for n in nom])[mi]
    def escribir(a): (me.color_attributes.get("AO") or me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER")).data.foreach_set("color", np.repeat(a.astype(np.float32)[:, None], 4, 1).ravel())
    C = np.add.reduceat(P, ls) / lt[:, None]; fn = np.repeat(_uu(np.add.reduceat(N, ls)), lt, 0); al = np.maximum.reduceat(np.abs(((P - np.repeat(C, lt, 0)) * fn).sum(1)), ls); al[al < 4e-4] = 0  # alabeo: cuanto se aparta la cara de su plano medio
    rc = np.linalg.norm(P - np.repeat(C, lt, 0), axis=1); gr = np.minimum.reduceat(rc, ls) > 1.6 * dist  # caras grandes
    h = hashlib.md5(); [h.update(x) for x in (np.round(P, 3).tobytes(), np.round(N, 2).tobytes(), tapa.tobytes(), repr((dist, muestras, suelo, retiro, 4, *((ALZA,) if ALZA else ()))).encode())]; f = os.path.join(_CACHE, h.hexdigest() + ".npy")
    if os.path.exists(f): escribir(np.load(f).astype(np.float32) / 255); return True
    d = np.repeat(C, lt, 0) - P; L = np.linalg.norm(d, axis=1); Pp = P + d * np.minimum(.33, retiro * dist / np.maximum(L, 1e-6))[:, None] + fn * (max(2e-4, dist * 3e-4, ALZA) + 1.4 * np.repeat(al, lt))[:, None]; Pc = np.repeat(C, lt, 0) + (P - np.repeat(C, lt, 0)) * .12 + (Pp - P - d * np.minimum(.33, retiro * dist / np.maximum(L, 1e-6))[:, None])
    def malla(n, V, q):
        V = V[np.repeat(q, lt)]; l = lt[q]; m = bpy.data.meshes.new(n); m.vertices.add(len(V)); m.vertices.foreach_set("co", V.astype(np.float32).ravel()); m.loops.add(len(V)); m.loops.foreach_set("vertex_index", np.arange(len(V), dtype=np.int32)); m.polygons.add(len(l)); m.polygons.foreach_set("loop_start", (np.cumsum(l) - l).astype(np.int32)); m.update(calc_edges=True); m.materials.append(bpy.data.materials.get("gris_ao") or bpy.data.materials.new("gris_ao")); x = bpy.data.objects.new(n, m); bpy.context.collection.objects.link(x); return x
    a, b = malla("ao_a", Pp, np.ones(nf, bool)), malla("ao_b", P, tapa); s = bpy.context.scene; otros = [(q, q.hide_render) for q in bpy.data.objects if q not in (a, b)]; ps = None
    for q, _ in otros: q.hide_render = True
    if suelo is not None: g = 4000.0; ps = obj("piso", [(-g, -g, suelo), (g, -g, suelo), (g, g, suelo), (-g, g, suelo)], [(0, 1, 2, 3)], "hormigon")
    s.cycles.samples = muestras; s.render.bake.target = "VERTEX_COLORS"; s.world.light_settings.distance = dist
    def hornear(o_):
        ca = o_.data.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); o_.data.color_attributes.active_color = ca; bpy.context.view_layer.update()
        for q in list(s.objects): q.select_set(False)
        o_.select_set(True); bpy.context.view_layer.objects.active = o_; bpy.ops.object.bake(type="AO"); v = np.empty(len(o_.data.loops) * 4, np.float32); o_.data.color_attributes["AO"].data.foreach_get("color", v); return v.reshape(-1, 4)[:, 0]
    v = hornear(a); osc = (np.maximum.reduceat(v, ls) < .12) & (np.minimum.reduceat(rc, ls) > .03); q = gr | osc
    if q.any():
        c = malla("ao_c", Pc, q); a.hide_render = True; vc = hornear(c); lg = lt[q]; mc = np.repeat(np.add.reduceat(vc, np.cumsum(lg) - lg) / lg, lg); quitar(c); k = np.repeat(q, lt); w = np.maximum(np.clip((rc[k] / dist - 1.6) / 3.5, 0, .8), .85 * np.repeat(osc, lt)[k]); v[k] += (mc - v[k]) * w
    for q, r in otros: q.hide_render = r
    quitar(a, b); quitar(ps) if ps else None
    k = np.concatenate([np.round(P * 500), np.round(N * 12)], 1).astype(np.int64); _, inv, n = np.unique(k, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1); v = np.clip((np.bincount(inv, v) / n)[inv], 0, 1); v[np.repeat(np.array([x == "calco" or x.startswith(("luz_", "led_")) for x in nom])[mi], lt)] = 1
    os.makedirs(_CACHE, exist_ok=True); np.save(f, np.round(v * 255).astype(np.uint8)); escribir(v); return False

# ================================================================= modelos, main y renders de revision
class Modelo:
    """Descripcion de una malla del paquete: f(M) la dibuja en el nivel de detalle que pida M.q."""
    def __init__(s, nombre, f, ao=3.0, umbral=(.3, 1.1), suelo=0.0, muestras=48, extra=None, casco=None, lod=2, semilla=7): s.n, s.f, s.ao, s.um, s.suelo, s.mu, s.x, s.casco, s.lod, s.sem = nombre, f, ao, (0.0, *umbral), suelo, muestras, extra, casco, lod, semilla
    def masa(s, q=0): M = Masa(q, s.um[q], s.sem); s.f(M); return M
    def pieza(s, final=True, q=0):
        """final=False: solo el nivel q y sin oclusion (para mirar)."""
        t = time.time(); M = [s.masa(k) for k in (range(s.lod + 1) if final else (q,))]; O = [m.objeto(s.n if i == 0 else f"{s.n}_lod{i}") for i, m in enumerate(M)]; usado = True
        if final:
            for i, o in enumerate(O): usado &= oclusion(o, s.ao, s.mu if i == 0 else s.mu // 2, s.suelo)
            for o in O[1:]: o.hide_viewport = o.hide_render = True
        m = M[0]; p = Pieza(s.n, [O[0]], m.e, s.casco, cajas=m.cajas, ao=0, extra=dict(s.x or {}), lod_obj=O[1:]); p.calcos = m.obj_calcos(s.n) if m.q == 0 else None
        if p.calcos: p.calcos.parent = p.o
        b = np.concatenate([k[0].reshape(-1, 3) for k in m.b4 + m.b3]); print(f"  {s.n}: {'/'.join(str(k.tris()) for k in M)} tris, {len(m.cajas)} cajas, {m.nluz} luces, {len(m.bc)} calcos, {b.min(0).round(2).tolist()} .. {b.max(0).round(2).tolist()}, {time.time() - t:.0f}s{' (cache)' if final and usado else ''}", flush=True); return p

def foto(piezas, archivo, ojo, mira, lente=20, res=(1100, 700), muestras=20, sol=(3.5, 40, 140), fondo=(.5, .6, .75), aire=.8, luces=None, exp=0.0, ao=False, orto=None):
    """Render con la camara donde uno quiera (sirve adentro). sol: (potencia, elevacion, acimut desde donde viene). luces: W de cada enganche luzN."""
    f = float(os.environ.get("ESC", 1)); res = (int(res[0] * f), int(res[1] * f)); muestras = int(os.environ.get("MU", muestras)); s = bpy.context.scene; L = piezas if isinstance(piezas, (list, tuple)) else [piezas]; V = [q for p in L for q in ((p.o, p.calcos) if isinstance(p, Pieza) else (p,)) if q]; tmp = []
    for q in bpy.data.objects: q.hide_render = q not in V
    def pon(n, d, l=(0, 0, 0), dir=(0, 0, -1)): o = bpy.data.objects.new(n, d); o.location = l; o.rotation_euler = Vector(dir).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o); tmp.append(o); return o
    cam = pon("cam", bpy.data.cameras.new("cam"), ojo, Vector(mira) - Vector(ojo)); cam.data.lens = lente; cam.data.clip_start = .02; cam.data.clip_end = 9000; s.camera = cam
    if orto: cam.data.type = "ORTHO"; cam.data.ortho_scale = orto
    if sol: e, a = sol[1] * RAD, sol[2] * RAD; li = pon("sol", bpy.data.lights.new("sol", "SUN"), dir=(-math.cos(a) * math.cos(e), -math.sin(a) * math.cos(e), -math.sin(e))); li.data.energy = sol[0]; li.data.angle = .01
    for p in (L if luces else ()):
        for e in getattr(p, "e", []):
            if e[0].startswith("luz"): d = (e[2] if len(e) > 2 and e[2] is not None else Quaternion()) @ Vector((0, 0, 1)); l = pon("l", bpy.data.lights.new("l", "SPOT"), Vector(p.o.location) + Vector(e[1]) + d * .06, d); l.data.energy = luces; l.data.spot_size = 2.7; l.data.spot_blend = .8; l.data.shadow_soft_size = (e[3] if len(e) > 3 else .3) * .4; l.data.color = (1, .95, .88)
    if ao:
        m = bpy.data.materials.get("ver_ao")
        if m is None: m = bpy.data.materials.new("ver_ao"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); a = nt.nodes.new("ShaderNodeVertexColor"); a.layer_name = "AO"; e = nt.nodes.new("ShaderNodeEmission"); w = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(a.outputs["Color"], e.inputs["Color"]); nt.links.new(e.outputs[0], w.inputs["Surface"])
        bpy.context.view_layer.material_override = m
    w = s.world; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*fondo, 1); bg.inputs[1].default_value = aire; s.render.resolution_x, s.render.resolution_y = res; s.cycles.samples = muestras; s.cycles.use_denoising = not ao; s.view_settings.view_transform = "Raw" if ao else "AgX"; s.view_settings.exposure = exp; s.render.filepath = archivo; s.render.image_settings.file_format = "JPEG"; s.cycles.max_bounces = 5
    B._radio_borde(.006); t = time.time(); bpy.ops.render.render(write_still=True); bpy.context.view_layer.material_override = None; s.view_settings.exposure = 0
    for q in tmp: bpy.data.objects.remove(q)
    for q in bpy.data.objects: q.hide_render = False
    print(f"  {archivo} {time.time() - t:.0f}s", flush=True)

def principal(paquete, modelos, fotos=None):
    """main comun de los tres archivos. fotos: {id: funcion(pieza)} con encuadres propios (interiores)."""
    a = sys.argv[1:]; D = {m.n: m for m in modelos}; os.makedirs(TMP, exist_ok=True); limpiar(); t0 = time.time()
    if not a: exportar(paquete, [m.pieza() for m in modelos], blend=paquete)
    elif a[0] == "ao":
        for n in a[1:] or D: limpiar(); D[n].pieza()
    elif a[0] == "ver": L = [D[n].pieza(False) for n in (a[1:] or D)]; hoja(L, os.path.join(TMP, "ver.jpg"), cols=min(3, len(L)), celda=560 if len(L) < 3 else 420); print(os.path.join(TMP, "ver.jpg"))
    elif a[0] == "foto" and fotos and a[1] in fotos: fotos[a[1]](D[a[1]].pieza(False), a[2:])
    elif a[0] == "foto": n = lambda i, d: float(a[i]) if len(a) > i else d; vista_previa(D[a[1]].pieza(False, int(n(5, 0))), os.path.join(TMP, a[1] + ".jpg"), n(4, 1.6), n(2, -60), n(3, 15), (1200, 900), 16)
    elif a[0] == "tris":
        for n in a[1:] or D: M = [D[n].masa(q) for q in range(D[n].lod + 1)]; print(n, [m.tris() for m in M], len(M[0].cajas), "cajas")
    print(f"total {time.time() - t0:.0f}s")

# ================================================================= utileria comun (usada, no nueva)
MOVIL = "pintura_amarilla"
def curva_cable(p0, p1, flecha, n=8):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); return [p0 + (p1 - p0) * t - np.array((0, 0, 4 * flecha * t * (1 - t))) for t in np.linspace(0, 1, n + 1)]
def cable(M, p0, p1, flecha=.3, r=.012, m="goma", n=8, lados=5): M.tubo(curva_cable(p0, p1, flecha, n if M.q == 0 else max(2, n // 2)), r, m, lados, tapas=False, bd=0)
def reticulado(M, p0, p1, w0, w1, n, rc, rd, m, h0=None, h1=None, arriba=None, sec=4, lados=6, horiz=True, tipo="z", md=None):
    """Mastil de celosia que se afina de w0 a w1 en n panos (sec 3 o 4). rc: cordones, rd: diagonales. h0/h1: alto si no es cuadrado."""
    F, L = _marco(p0, p1, arriba); h0 = h0 or w0; h1 = h1 or w1; md = md or m
    C = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)] if sec == 4 else [(-.5, -.2887), (.5, -.2887), (0, .5774)]
    with M.en(M=F):
        P = lambda k, z: np.array((C[k % sec][0] * mezcla(w0, w1, z / L), C[k % sec][1] * mezcla(h0, h1, z / L), z))
        for k in range(sec): M.cil(P(k, 0), P(k, L), rc, m, lados, tapas="", r1=rc * (.6 + .4 * w1 / max(w0, w1)))
        Z = np.linspace(0, L, n + 1); a = max(4, lados - 2)
        for i in range(n + 1):
            for k in range(sec):
                if horiz: M.barra(P(k, Z[i]), P(k + 1, Z[i]), rd * 1.1, md, a)
                if i == n: continue
                if tipo == "x": M.barra(P(k, Z[i]), P(k + 1, Z[i + 1]), rd, md, a); M.barra(P(k + 1, Z[i]), P(k, Z[i + 1]), rd, md, a)
                elif tipo == "k": c = (P(k, Z[i + 1]) + P(k + 1, Z[i + 1])) / 2; M.barra(P(k, Z[i]), c, rd, md, a); M.barra(P(k + 1, Z[i]), c, rd, md, a)
                else: q = i % 2 if sec == 4 else 0; M.barra(P(k + q, Z[i]), P(k + 1 - q, Z[i + 1]), rd, md, a)
def cercha(M, p0, p1, alto, n, m, sc=(.2, .2), sd=(.12, .12), arriba=(0, 0, 1), alto2=None, extremos=True, lat=None):
    """Cercha plana tipo Warren con montantes; p0-p1 = cordon inferior. alto2: altura en el centro (dos aguas)."""
    p0, p1, u = np.asarray(p0, float), np.asarray(p1, float), _u(arriba); f = lambda t: alto if alto2 is None else mezcla(alto, alto2, 1 - abs(2 * t - 1)); I = lambda t: p0 + (p1 - p0) * t; S = lambda t: I(t) + u * f(t); M.viga(p0, p1, *sc, m, u, False)
    for a, b in (((0, 1),) if alto2 is None else ((0, .5), (.5, 1))): M.viga(S(a), S(b), *sc, m, u, False)
    for i in range(n + 1):
        t = i / n
        if extremos or 0 < i < n: M.viga(I(t), S(t), *sd, m, p1 - p0, False)
        if i < n: q = (i + .0, i + 1.0) if (i % 2 == 0) == (i < n / 2 or alto2 is None) else (i + 1.0, i + .0); M.viga(I(q[0] / n), S(q[1] / n), *sd, m, p1 - p0, False)
def baranda(M, pts, m=MOVIL, alto=1.1, paso=1.8, zoc=True, r=.021, n=6, medios=1, viejo=.12, postes=True):
    """Baranda sobre una polilinea a nivel del piso, con algun tramo abollado."""
    P = [np.asarray(p, float) for p in pts]; z = np.array((0, 0, 1.))
    with M.gasto(.6):
        for a, b in zip(P[:-1], P[1:]):
            L = np.linalg.norm(b - a); k = max(1, round(L / paso)); d = (b - a) / max(L, 1e-9); s = np.cross(d, z); g = M.rnd.random() < viejo * min(1, L / 4); t0 = M.rnd.uniform(.25, .75); h = M.rnd.uniform(.04, .11) * M.rnd.choice((-1, 1))
            for i in range(k + 1) if postes else ():
                t = i / k; q = s * h * .8 * max(0, 1 - abs(t - t0) * L / 1.6) if g else 0; M.cil(a + (b - a) * t, a + (b - a) * t + z * alto + q, r * .95, m, n, tapas="")
            for j in range(medios + 1):
                zz = alto * (1 - j / (medios + 1)); c = [a + z * zz, b + z * zz]
                if g and M.q == 0: w = min(.4, .9 / L); c = [c[0]] + [a + (b - a) * min(.97, max(.03, t0 + e * w)) + z * (zz - abs(h) * .3 * f) + s * h * f * (1 - j * .35) for e, f in ((-1, .05), (-.4, .75), (0, 1), (.45, .7), (1, .05))] + [c[1]]
                M.tubo(c, r, m, n, tapas=j == 0)
            if zoc: M.extru(sR(.008, .12), a + z * .07, b + z * .07, m, z, False)
def escalera(M, ancho, alto, n, huella=.26, m="acero_estructura", mp="chapa_diamante", mb=MOVIL, lados=(1, 1), col=True, zanca=.26, abajo=False, cada=1):
    """Tramo recto: arranca en el origen local y sube hacia +Y. Colisionador por escalon."""
    h = alto / n; L = n * huella; ang = np.array((0, L, alto)) / math.hypot(L, alto)
    for sx in (-1, 1): x = sx * (ancho / 2 + .012); M.poli3([(x, -.05, 0), (x, huella * .9, 0), (x, L, alto - zanca), (x, L, alto + .02), (x, L - huella * .3, alto + .02), (x, -.05, h * .7)][::sx], m, M.bd); M.poli3([(x - sx * .02, y, z) for _, y, z in [(x, -.05, 0), (x, huella * .9, 0), (x, L, alto - zanca), (x, L, alto + .02), (x, L - huella * .3, alto + .02), (x, -.05, h * .7)]][::-sx], m, M.bd)
    for i in range(n):
        y, z = i * huella, (i + 1) * h
        if M.q < 2: M.caja((-ancho / 2, y - .02, z - .035), (ancho / 2, y + huella - .005, z), mp, bd=.5); M.caja((-ancho / 2, y - .024, z - .04), (ancho / 2, y + .02, z + .002), mb, sin="xXZY", bd=.9) if M.q == 0 else None
        if col and i % cada == 0: M.col((-ancho / 2, y, max(0, z - .5) if not abajo else 0), (ancho / 2, y + huella * cada, z + h * (cada - 1)))
    if M.q == 2: M.cuad((-ancho / 2, 0, 0), (ancho / 2, 0, 0), (ancho / 2, L, alto), (-ancho / 2, L, alto), mp, n=(0, -1, 1), doble=True)
    for sx, si in ((-1, lados[0]), (1, lados[1])):
        if si: baranda(M, [(sx * ancho / 2, huella * .5, h), (sx * ancho / 2, L, alto)], mb, 1.0, 1.1, False)
def gatera(M, alto, jaula=True, m=MOVIL, w=.42, sep=.18, d0=2.3):
    """Escalera marinera: el plano queda en y=0 (separada 'sep' de la pared que esta en +Y); uno sube por el lado -Y."""
    with M.gasto(.6):
        for x in (-w / 2, w / 2):
            M.viga((x, 0, 0), (x, 0, alto + 1.0), .012, .06, m, (0, 1, 0), False)
            for k in range(max(1, int(alto / 2.4))): M.viga((x, 0, 1.2 + k * 2.4), (x, sep, 1.2 + k * 2.4), .04, .008, m)
        with M.hasta(1):
            for k in range(int(alto / .3)): M.barra((-w / 2, 0, .3 + k * .3), (w / 2, 0, .3 + k * .3), .012, "acero", 5)
        if jaula and alto > 3:
            A = [i * 180 / 6 for i in range(7)]; k = max(2, round((alto - d0 + 1) / .9)); R = .36; q = lambda a, z: (R * 1.0 * math.cos((180 + a) * RAD), -.02 - .72 * math.sin(a * RAD) * .98, z)
            for i in range(k + 1): z = d0 + (alto + 1.0 - d0) * i / k; M.tubo([(-w / 2, 0, z)] + [q(a, z) for a in A] + [(w / 2, 0, z)], .012, m, 4, tapas=False)
            for a in A[::1 if M.q == 0 else 3]: M.barra(q(a, d0), q(a, alto + 1.0), .01, m, 4)
def brida(M, p, eje, r, m="acero", e=None, n=16, pernos=0):
    e = e or max(.02, r * .16); k = _u(eje); p = np.asarray(p, float); M.cil(p - k * e, p + k * e, r * 1.45 if r < .3 else r + .13, m, n)
    if pernos and M.q == 0:
        F, _ = _marco(p, p + k); R = r * 1.22 if r < .3 else r + .07
        for i in range(pernos): a = TAU * i / pernos; q = F[:3, :3] @ np.array((R * math.cos(a), R * math.sin(a), 0)) + p; M.cil(q - k * e * 1.45, q + k * e * 1.45, max(.008, r * .09 if r < .3 else .022), "acero_oscuro", 6)
def cano(M, pts, r, m, codo=None, n=12, bridas=(), mb=None, extremos=True, pernos=0):
    """Cano industrial: codos amplios y bridas en las puntas (extremos) y en las fracciones 'bridas' de cada tramo recto."""
    M.tubo(pts, r, m, n, codo=r * 2.6 if codo is None else codo, tapas=extremos)
    P = [np.asarray(p, float) for p in pts]; mb = mb or m
    if extremos: brida(M, P[0], P[1] - P[0], r, mb, pernos=pernos); brida(M, P[-1], P[-1] - P[-2], r, mb, pernos=pernos)
    for i, t in bridas: brida(M, P[i] + (P[i + 1] - P[i]) * t, P[i + 1] - P[i], r, mb, pernos=pernos)
def valvula(M, p, r, eje=(1, 0, 0), sube=(0, 0, 1), m="pintura_azul", mv="pintura_roja", volante=True, largo=2.4):
    """Valvula esclusa con volante; se intercala en un cano de radio r."""
    p, k, u = np.asarray(p, float), _u(eje), _u(sube); L = r * largo; brida(M, p - k * L, k, r, m, pernos=8 if r > .08 else 0); brida(M, p + k * L, k, r, m, pernos=8 if r > .08 else 0); M.cil(p - k * L, p + k * L, r * 1.12, m, 14, tapas=""); M.esfera(p, r * 1.55, m, 14); M.cil(p, p + u * r * 2.4, r * .8, m, 12); brida(M, p + u * r * 2.4, u, r * .8, m, pernos=6 if r > .08 else 0); M.cil(p + u * r * 2.4, p + u * r * 4.6, r * .16, "acero", 8)
    if volante:
        q = p + u * r * 4.3; R = max(.09, r * 1.35); M.toro(q, R, R * .09, mv, 20, 6, eje=u); x = _u(np.cross(u, k))
        for a in range(3): d = k * math.cos(a * 2.094) + x * math.sin(a * 2.094); M.barra(q, q + d * R, R * .06, mv, 5)
        M.cil(q - u * R * .12, q + u * R * .12, R * .2, mv, 8)
    else: M.caja(p + u * r * 2.5 - np.array((r, r, 0)) * 1.1, p + u * r * 4.4 + np.array((r, r, 0)) * 1.1, "pintura_gris", ch=r * .15)
def manometro(M, p, d=(0, -1, 0), r=.05): p, d = np.asarray(p, float), _u(d); M.cil(p, p + d * r * .7, r, "laton", 16); M.cil(p + d * r * .7, p + d * r * .75, r * .86, "papel", 16); M.barra(p + d * r * .8, p + d * r * .8 + np.array((r * .4, 0, r * .4)), r * .05, "plastico_negro", 4)
def tablero(M, w=.8, h=1.9, d=.45, m="pintura_gris", puertas=1, cano_=0.0, cartel="alto_voltaje"):
    """Gabinete electrico: apoya en z=0, frente -Y, fondo en y=0."""
    M.caja((-w / 2, -d, 0), (w / 2, 0, h), m, ch=.012); M.caja((-w / 2 + .02, -d + .03, -.001), (w / 2 - .02, -.02, .08), "pintura_negra"); k = w / puertas
    for i in range(puertas):
        x = -w / 2 + k * (i + .5); M.caja((x - k / 2 + .025, -d - .016, .12), (x + k / 2 - .025, -d + .002, h - .06), m, ch=.006); M.caja((x + k * .32, -d - .04, h * .5), (x + k * .32 + .03, -d - .014, h * .5 + .14), "acero_oscuro", ch=.005)
        with M.hasta(0):
            for j in range(6): M.caja((x - k * .28, -d - .02, h * .16 + j * .035), (x + k * .28, -d - .015, h * .16 + j * .035 + .014), "pintura_negra", sin="YxXz")
        if i == 0 and cartel: M.calco(cartel, (x, -d - .0165, h * .76), (0, -1, 0), min(.24, k * .3))
    M.calco("oxido_chorreado_%d" % M.rnd.randint(0, 2), (w * M.rnd.uniform(-.3, .3), -d - .017, h - .3), (0, -1, 0), .45)
    if cano_: M.tubo([(w * .25, -d / 2, h), (w * .25, -d / 2, cano_)], .025, "galvanizado", 8); M.tubo([(w * .1, -d / 2, h), (w * .1, -d / 2, cano_)], .018, "galvanizado", 8)
def reflector(M, p, d, tam=.5, m="pintura_gris_osc", emis="luz_fria", luz=True, soporte=(0, 0, -1)):
    """Proyector LED apuntando hacia d, con lira."""
    p, d, u = np.asarray(p, float), _u(d), _u(soporte); F, _ = _marco(p, p + d, -u); w = tam / 2
    with M.en(M=F):
        M.caja((-w, -w * .7, -tam * .16), (w, w * .7, 0), m, ch=tam * .03); M.cuad((-w * .9, -w * .6, .002), (w * .9, -w * .6, .002), (w * .9, w * .6, .002), (-w * .9, w * .6, .002), emis, n=(0, 0, 1))
        with M.hasta(0):
            for i in range(7): M.caja((-w * .85 + i * w * .28, -w * .6, -tam * .26), (-w * .85 + i * w * .28 + tam * .02, w * .6, -tam * .15), m, sin="Z")
        for x in (-w * 1.08, w * 1.08): M.caja((x - .006, -w * .85, -tam * .12), (x + .006, w * .1, -tam * .04), "acero_oscuro")
        M.caja((-w * 1.09, -w * .88, -tam * .12), (w * 1.09, -w * .84, -tam * .04), "acero_oscuro")
        if luz: M.luz((0, 0, .03), (0, 0, 1), tam)
def tubo_luz(M, p, largo=1.5, rz=0, cadena=0.0, ancho=.16, emis="luz_fria", luz=True, un_tubo=False):
    """Artefacto fluorescente de dos tubos colgado; p = centro de la cara de arriba. un_tubo: el otro esta quemado."""
    with M.en(p, rz=rz):
        L = largo / 2; M.extru([(-ancho / 2, -.06), (-ancho * .3, -.02), (ancho * .3, -.02), (ancho / 2, -.06), (ancho * .52, -.055), (ancho * .32, 0), (-ancho * .32, 0), (-ancho * .52, -.055)], (-L, 0, 0), (L, 0, 0), "pintura_blanca", bd=.4)
        for i, y in enumerate((-ancho * .24, ancho * .24)): M.cil((-L + .04, y, -.045), (L - .04, y, -.045), .014, "plastico_blanco" if un_tubo and i else emis, 8, tapas="")
        for x in (-L + .02, L - .02): M.caja((x - .015, -ancho * .36, -.065), (x + .015, ancho * .36, -.02), "plastico_blanco")
        for x in (-L * .7, L * .7) if cadena else (): M.barra((x, 0, 0), (x, 0, cadena), .004, "acero", 4)
        if luz: M.luz((0, 0, -.08), (0, 0, -1), largo)
def campana(M, p, r=.28, cadena=.6, emis="luz_fria", luz=True):
    """Campana industrial de gran altura; p = boca."""
    with M.en(p):
        M.torno([(r, 0), (r * .96, .02), (r * .62, r * .55), (r * .34, r * .8), (r * .34, r * 1.3), (0, r * 1.32)], "pintura_gris_osc", 20, arista=20); M.torno([(0, r * .3), (r * .55, r * .3), (r * .93, .012)][::-1], "aluminio", 20, bd=0); M.cil((0, 0, r * .12), (0, 0, r * .16), r * .7, emis, 16); M.barra((0, 0, r * 1.3), (0, 0, r * 1.3 + cadena), .012, "acero_oscuro", 5)
        if luz: M.luz((0, 0, -.02), (0, 0, -1), r * 2)
def matafuego(M, p, rz=0, cartel=True):
    """Matafuego colgado de la pared (pared en +Y local)."""
    with M.en(p, rz=rz):
        M.torno([(0, 0), (.075, .0), (.085, .02), (.085, .42), (.06, .48), (.025, .5), (.025, .53), (0, .53)], "pintura_roja", 16, c=(0, -.1, 0)); M.caja((-.03, -.13, .53), (.03, -.07, .575), "acero_oscuro", ch=.006); M.caja((-.012, -.2, .57), (.012, -.07, .585), "pintura_negra"); M.tubo([(.03, -.1, .55), (.11, -.1, .52), (.115, -.1, .2)], .011, "goma", 6, codo=.05); M.cil((.115, -.1, .2), (.115, -.1, .1), .014, "plastico_negro", 8, r1=.022); M.caja((-.05, -.02, .3), (.05, 0, .36), "acero_oscuro")
        if cartel: M.calco("extintor", (0, -.004, .95), (0, -1, 0), .17); M.caja((-.28, -.004, .85), (.28, 0, 1.05), "pintura_blanca")
def tacho(M, p, m="pintura_azul", rz=0, tapa=True, volcado=False, oxido=True, r=.29, h=.88, n=24):
    """Tambor de 200 litros con aros, abollado y manchado."""
    with M.en(p if not volcado else (p[0], p[1], p[2] + r), rz=rz, rx=0 if not volcado else 90):
        a = [(0, .01), (r, .0), (r, h * .32), (r + .012, h * .345), (r, h * .37), (r, h * .64), (r + .012, h * .665), (r, h * .69), (r, h), (r - .024, h - .03)] if n <= 16 else [(0, .012), (r - .02, .012), (r - .015, 0), (r, .012), (r, h * .31), (r + .012, h * .325), (r + .012, h * .345), (r, h * .36), (r, h * .64), (r + .012, h * .655), (r + .012, h * .675), (r, h * .69), (r, h - .012), (r - .006, h), (r - .02, h - .004), (r - .024, h - .03)]; M.torno(a + ([(0, h - .03)] if tapa else [(r - .024, .05), (0, .05)]), m, n, arista=50, bd=.5)
        if tapa and n > 12: M.cil((r * .6, 0, h - .03), (r * .6, 0, h - .012), .035, "acero", 10); M.cil((-r * .65, 0, h - .03), (-r * .65, 0, h - .016), .018, "acero", 8)
        if oxido: M.calco_cil("oxido_%d" % M.rnd.randint(0, 1), r + .001, M.rnd.uniform(0, 360), h * .18, .3); M.calco_cil("oxido_chorreado_%d" % M.rnd.randint(0, 2), r + .001, M.rnd.uniform(0, 360), h * .8, .3); M.calco_cil("rasponazo_%d" % M.rnd.randint(0, 2), r + .001, M.rnd.uniform(0, 360), h * .5, .1)
def pallet(M, p, rz=0, w=1.2, d=1.0, m="madera_vieja"):
    with M.en(p, rz=rz):
        for i in range(3): x = (i - 1) * (w / 2 - .05); M.caja((x - .05, -d / 2, .022), (x + .05, d / 2, .12), m, sin="zZ")
        for i in range(7): y = -d / 2 + .05 + i * (d - .1) / 6; M.caja((-w / 2, y - .046, .12), (w / 2, y + .046, .142), m)
        for y in (-d / 2 + .05, 0, d / 2 - .05): M.caja((-w / 2, y - .05, 0), (w / 2, y + .05, .022), m)
def cajon(M, p, t=(1.2, .9, .8), rz=0, m="contrachapado", ml="madera", calco="fragil", col=False):
    """Cajon de madera con listones."""
    w, d, h = t
    with M.en(p, rz=rz):
        if col: M.col((-w / 2, -d / 2, 0), (w / 2, d / 2, h))
        M.caja((-w / 2 + .02, -d / 2 + .02, .08), (w / 2 - .02, d / 2 - .02, h - .01), m, bd=.3); b = .09
        for x in (-w / 2, w / 2):
            for y in (-d / 2, d / 2): M.caja((x, y, .06), (x - math.copysign(b, x), y - math.copysign(.022, y), h), ml); M.caja((x, y - math.copysign(.022, y), .06), (x - math.copysign(.022, x), y - math.copysign(b, y), h), ml)
        for z in (.06, h - b):
            for y in (-d / 2, d / 2): M.caja((-w / 2 + b, y, z), (w / 2 - b, y - math.copysign(.022, y), z + b), ml)
            for x in (-w / 2, w / 2): M.caja((x, -d / 2 + b, z), (x - math.copysign(.022, x), d / 2 - b, z + b), ml)
        for y in (-d / 2 + .1, d / 2 - .1): M.caja((-w / 2, y - .05, 0), (w / 2, y + .05, .06), ml)
        for sg in (-1, 1): M.viga((-w / 2 + b * .6, sg * (d / 2 - .012), .1), (w / 2 - b * .6, sg * (d / 2 - .012), h - .06), .02, b * .9, ml, (0, sg, 0), False) if w > .8 else None
        if calco: M.calco(calco, (w * .14, -d / 2 + .019, h * .66), (0, -1, 0), min(.15, h * .18), M.rnd.uniform(-3, 3)); M.calco("este_lado_arriba", (-w * .2, d / 2 - .019, h * .55), (0, 1, 0), min(.16, h * .2)); M.calco("serie_%d" % M.rnd.randint(0, 9), (w / 2 - .019, 0, h * .55), (1, 0, 0), .1)
def carton(M, p, t=(.45, .35, .32), rz=0, abierta=False, golpe=.03, cinta=True):
    """Caja de carton machucada: esquinas corridas, solapas y cinta."""
    w, d, h = t; R = M.rnd; g = lambda: R.uniform(-golpe, golpe)
    with M.en(p, rz=rz):
        c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]; S = []
        for z, k in ((0, .3), (h * .5, 1), (h, .8)): S.append([(x + g() * k + (.012 if z == h * .5 and golpe else 0) * (1 if x > 0 else -1), y + g() * k, z - (abs(g()) * .6 if z == h else 0)) for x, y in c])
        M.loft(S, "carton", liso=0, tapas=(True, not abierta), bd=.7)
        if abierta:
            T = S[-1]; M.poli3([(x * .97, y * .97, .02) for x, y in c], "carton"); [M.cuad((T[i][0], T[i][1], T[i][2]), (T[(i + 1) % 4][0], T[(i + 1) % 4][1], T[(i + 1) % 4][2]), (c[(i + 1) % 4][0], c[(i + 1) % 4][1], .02), (c[i][0], c[i][1], .02), "carton", n=(-(c[i][0] + c[(i + 1) % 4][0]), -(c[i][1] + c[(i + 1) % 4][1]), 0)) for i in range(4)]
            for i in range(4): a, b = np.array(T[i]), np.array(T[(i + 1) % 4]); o = _u(np.array((a[0] + b[0], a[1] + b[1], 0))); l = (d if i % 2 == 0 else w) * .48; e = o * l * R.uniform(.6, .95) + np.array((0, 0, l * R.uniform(-.7, .3))); M.cuad(a, b, b + e, a + e, "carton", n=(0, 0, 1), doble=True)
        elif cinta: M.caja((-w / 2 - .003, -.025, h * .8), (w / 2 + .003, .025, h + .004), "cinta_plata" if R.random() < .3 else "carton_pintado", sin="z")
        if R.random() < .5: M.calco(R.choice(("fragil", "este_lado_arriba", "barras", "serie_1", "izar")), (0, -d / 2 - .014, h * .55), (0, -1, 0), min(.09, h * .25), R.uniform(-5, 5))
def garrafa(M, p, m="pintura_verde", h=1.45, r=.115, capuchon=True, mh=None):
    """Cilindro de gas comprimido."""
    with M.en(p): M.torno([(0, .0), (r * .9, 0), (r, .02), (r, h - r * 1.5), (r * .93, h - r * .9), (r * .72, h - r * .4), (r * .42, h - r * .05), (r * .36, h), (r * .36, h + .04)], [m] * 4 + [mh or m] * 4, 18, arista=40, bd=.5); M.torno([(r * .55, h), (r * .55, h + .14), (r * .42, h + .19), (0, h + .195)], "acero_oscuro", 12) if capuchon else (M.cil((0, 0, h + .02), (0, 0, h + .11), .022, "laton", 8), M.cil((0, 0, h + .08), (.06, 0, h + .08), .014, "laton", 8), M.cil((0, 0, h + .12), (0, 0, h + .14), .03, "aluminio", 10)); M.calco_cil("gas_comprimido", r, M.rnd.uniform(200, 340), h * .62, .13)
def neumatico(M, p, R=.32, w=.2, eje=(0, 0, 1), m="goma", llanta=None, n=24):
    """Cubierta con dibujo de tacos; p = centro. llanta: material del disco."""
    F, _ = _marco((0, 0, 0), eje); F[:3, 3] = p; r = R * .62; a = w / 2
    with M.en(M=F):
        M.torno([(r, -a * .72), (R * .8, -a), (R * .95, -a * .9), (R, -a * .7), (R, a * .7), (R * .95, a * .9), (R * .8, a), (r, a * .72), (r * 1.02, a * .4), (r * 1.02, -a * .4), (r, -a * .72)], m, n, arista=42, bd=.15)
        if M.q == 0 and R > .2:
            for i in range(max(16, int(R * 64))):
                for sg in (-1, 1):
                    with M.en(rz=360 * (i + .25 * sg) / max(16, int(R * 64))): M.caja((R - .004, -R * .045, sg * a * .08), (R + R * .028, R * .045, sg * a * .78), m, sin="x", bd=.05)
        if llanta: M.torno([(0, -a * .1), (r * .28, -a * .1), (r * .3, -a * .22), (r * .78, -a * .3), (r * .9, -a * .62), (r * 1.01, -a * .7)][::-1], llanta, n, bd=.4); M.torno([(0, a * .3), (r * .3, a * .3), (r * .32, a * .12), (r * .74, a * .05), (r * .88, a * .62), (r * 1.01, a * .72)], llanta, n, bd=.4); [M.cil((r * .52 * math.cos(TAU * i / 6), r * .52 * math.sin(TAU * i / 6), a * .05), (r * .52 * math.cos(TAU * i / 6), r * .52 * math.sin(TAU * i / 6), a * .22), r * .05, "acero", 6) for i in range(6)]
def puerta(M, p, rz=0, w=.95, h=2.1, m="pintura_gris", marco="pintura_blanca", vidrio=False, cartel=None, e=.05, dos=False, antipanico=True, izq=False):
    """Puerta aplicada sobre un muro (muro en +Y local, frente -Y); p = centro del umbral."""
    with M.en(p, rz=rz):
        W = w * (2 if dos else 1); a = .07
        for x in (-W / 2 - a, W / 2): M.caja((x, -e * 1.2, 0), (x + a, .01, h + a), marco, ch=.006)
        M.caja((-W / 2, -e * 1.2, h), (W / 2, .01, h + a), marco, ch=.006); M.caja((-W / 2 - a, -e * 1.6, 0), (W / 2 + a, .0, .015), "aluminio")
        for i in range(2 if dos else 1):
            x0 = -W / 2 + i * w + .004; x1 = x0 + w - .008; sg = (1 if i == 0 else -1) if dos else (-1 if izq else 1); xh = x1 - .09 if sg > 0 else x0 + .09
            if vidrio: v = (x0 + w * .3, h * .55, x1 - w * .3, h * .85); M.plano("y", -1, -e, x0, .015, x1, h, m, None, [v], .3); M.caja((v[0], -e * .6, v[1]), (v[2], -e * .5, v[3]), "vidrio_oscuro", sin="xXzZY"); [M.caja(q0, q1, m) for q0, q1 in (((v[0] - .02, -e - .008, v[1] - .02), (v[2] + .02, -e, v[1])), ((v[0] - .02, -e - .008, v[3]), (v[2] + .02, -e, v[3] + .02)), ((v[0] - .02, -e - .008, v[1]), (v[0], -e, v[3])), ((v[2], -e - .008, v[1]), (v[2] + .02, -e, v[3])))]
            else: M.caja((x0, -e, .015), (x1, 0, h), m, sin="Y", bd=.4)
            M.caja((x0 + .02, -e - .003, .03), (x1 - .02, -e, .26), "acero", sin="Y")
            if antipanico: M.caja((x0 + .06, -e - .06, 1.0), (x1 - .06, -e - .03, 1.05), "acero", ch=.008); M.caja((x0 + .06, -e - .035, .99), (x0 + .11, -e, 1.06), "acero_oscuro"); M.caja((x1 - .11, -e - .035, .99), (x1 - .06, -e, 1.06), "acero_oscuro")
            else: M.cil((xh, -e, 1.02), (xh, -e - .05, 1.02), .012, "acero", 8); M.caja((min(xh, xh - sg * .12), -e - .062, 1.008), (max(xh, xh - sg * .12), -e - .045, 1.032), "acero", ch=.004); M.caja((xh - .022, -e - .006, .94), (xh + .022, -e, 1.1), "acero")
            M.calco("rasponazo_%d" % M.rnd.randint(0, 2), ((x0 + x1) / 2, -e - .004, .45), (0, -1, 0), .18); M.calco("mano", (xh - sg * .1, -e - .002, 1.3), (0, -1, 0), .17, M.rnd.uniform(-20, 20))
        if cartel: M.calco(cartel, (0 if not dos else -w / 2, -e - .002, h * (.7 if not vidrio else .33)), (0, -1, 0), .16)
def linea(M, p0, p1, w, m="linea_amarilla", z=.004, roto=.35):
    """Linea de piso gastada: tramos de largo desparejo con cortes y faltantes."""
    p0, p1 = np.asarray(p0, float)[:2], np.asarray(p1, float)[:2]; L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; n = np.array((-d[1], d[0])); x = 0.0; R = M.rnd; e = max(w * 6, min(6, L * .22))
    while x < L - w * .3:
        l = min(L - x, e * R.uniform(.5, 1.5)); hw = w / 2 * (R.uniform(.82, 1) if R.random() < roto else 1); s0, s1 = R.uniform(-.3, .3) * w, R.uniform(-.3, .3) * w; a, b = p0 + d * x, p0 + d * (x + l)
        if R.random() > roto * .22: M.cuad((*(a - n * hw), z), (*(b - n * hw + d * min(s1, L - x - l)), z), (*(b + n * hw), z), (*(a + n * hw + d * max(0, s0)), z), m, n=(0, 0, 1))
        x += l + (R.uniform(.05, .5) * w * 2 if R.random() < roto else .012)
def circulo(M, c, R, w, m="linea_amarilla", z=.004, n=48, ang=(0, 360), roto=.1):
    """Circulo pintado en el piso, con faltantes."""
    n = M.nl(n)
    for i in range(n):
        a0, a1 = (ang[0] + (ang[1] - ang[0]) * i / n) * RAD, (ang[0] + (ang[1] - ang[0]) * (i + 1) / n) * RAD; g = M.rnd.random()
        if g < roto * .6: continue
        if g < roto * 1.5: a1 = a0 + (a1 - a0) * .7
        q = lambda r, a: (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z); M.cuad(q(R - w / 2, a0), q(R + w / 2, a0), q(R + w / 2, a1), q(R - w / 2, a1), m, n=(0, 0, 1))
def peligro(M, p0, p1, w, normal=(0, 0, 1), paso=None, sep=.004, ms=("linea_amarilla", "linea_negra")):
    """Franja de rayas inclinadas entre p0 y p1 (eje de la franja), pegada a la superficie de normal dada."""
    p0, p1, k = np.asarray(p0, float), np.asarray(p1, float), _u(normal); L = np.linalg.norm(p1 - p0); d = (p1 - p0) / L; n = np.cross(k, d); paso = (paso or w * 1.6) * (1, 2, 4)[M.q]; N = max(1, round(L / paso)); h = L / N / 2; o = p0 + k * sep; I = [min(w, h * 1.0)] * 1; sk = I[0]
    for i in range(N):
        for j, m in enumerate(ms): a = (2 * i + j) * h; q = [(a, -w / 2), (min(L, a + h), -w / 2), (min(L, a + h + sk), w / 2), (min(L, a + sk), w / 2)]; q[0] = (max(0, a), -w / 2); M.cuad(*[o + d * x + n * y for x, y in q], m, n=k)
    M.tri(o - n * w / 2, o + d * sk + n * w / 2, o + n * w / 2, ms[1], n=k)
def mancha(M, p, tipo="aceite", tam=.6, normal=(0, 0, 1), sep=None):
    n = {"aceite": 3, "hollin": 2, "humedad": 2, "quemadura": 2, "oxido": 2, "oxido_chorreado": 3, "negro_chorreado": 2, "rasponazo": 3, "saltado": 3}[tipo]; M.calco(f"{tipo}_{M.rnd.randrange(n)}", p, normal, tam, M.rnd.uniform(0, 360) if abs(normal[2]) > .5 and tipo not in ("hollin",) else 0, sep=sep)
def bolardo(M, p, h=1.0, r=.085):
    with M.en(p): M.torno([(r, 0), (r, h - r * .6), (r * .8, h - r * .2), (0, h)], "pintura_amarilla", 14, arista=50, bd=.7); [M.cil((0, 0, z), (0, 0, z + .1), r + .002, "pintura_negra", 14, tapas="") for z in (h * .35, h * .65)]; M.cil((0, 0, 0), (0, 0, .015), r * 1.8, "oxidado", 12)
def bandeja(M, p0, p1, w=.4, m="galvanizado", cables=4, arriba=(0, 0, 1), h=.08, paso=.5):
    """Bandeja portacables tipo escalera con cables desparejos."""
    F, L = _marco(p0, p1, arriba)
    with M.en(M=F):
        for x in (-w / 2, w / 2): M.viga((x, h / 2, 0), (x, h / 2, L), .012, h, m, (0, 1, 0), False)
        with M.hasta(0): [M.viga((-w / 2, .01, z), (w / 2, .01, z), .02, .03, m, (0, 1, 0), False) for z in np.arange(paso / 2, L, paso)]
        with M.desde(1): M.cuad((-w / 2, .01, 0), (w / 2, .01, 0), (w / 2, .01, L), (-w / 2, .01, L), m, doble=True)
        for i in range(cables if M.q < 2 else 0): x = (i + .5) / cables * w * .86 - w * .43; r = M.rnd.choice((.012, .017, .024)); mm = M.rnd.choice(("goma", "goma", "plastico_gris", "plastico_naranja", "plastico_azul")); M.tubo([(x + M.rnd.uniform(-.02, .02), .02 + r + M.rnd.uniform(0, .015), z) for z in np.linspace(0, L, max(2, int(L / 2.5) + 1))], r, mm, 5, tapas=False, bd=0)
def aire(M, p, t=(2.4, 1.6, 1.3), rz=0, vent=2, m="pintura_blanca"):
    """Equipo de aire acondicionado de techo."""
    w, d, h = t
    with M.en(p, rz=rz):
        for x in (-w * .4, w * .4): M.caja((x - .05, -d / 2, 0), (x + .05, d / 2, .15), "galvanizado")
        M.caja((-w / 2, -d / 2, .15), (w / 2, d / 2, h), m, ch=.03); n = 9
        with M.hasta(0):
            for sg in (-1, 1): [M.caja((-w * .44, sg * (d / 2 + .004), .25 + i * (h - .45) / n), (w * .1, sg * (d / 2), .25 + i * (h - .45) / n + .05), "pintura_gris_osc") for i in range(n)]
        for i in range(vent): x = (i - (vent - 1) / 2) * w / vent; r = min(w / vent, d) * .4; M.torno([(r, h), (r + .03, h), (r + .03, h + .12), (r, h + .12), (r - .02, h + .02), (0, h + .02)], ["pintura_gris"] * 4 + ["pintura_negra"], 18, c=(x, 0, 0)); [M.cuad(*[(x + a * math.cos(k * 1.2566 + b) , a * math.sin(k * 1.2566 + b), h + z) for a, b, z in ((r * .12, 0, .05), (r * .9, .15, .04), (r * .9, .75, .09), (r * .12, .9, .08))], "plastico_gris", n=(0, 0, 1)) for k in range(5)]; M.toro((x, 0, h + .12), r * .66, .006, "acero", 16, 4); M.toro((x, 0, h + .12), r * .33, .006, "acero", 12, 4); [M.barra((x - r * math.cos(a), -r * math.sin(a), h + .12), (x + r * math.cos(a), r * math.sin(a), h + .12), .006, "acero", 4) for a in (0, .785, 1.57, 2.356)]
        M.calco("oxido_chorreado_%d" % M.rnd.randint(0, 2), (w * .3, -d / 2 - .001, h * .62), (0, -1, 0), h * .6)
def trapo(M, p, t=(.36, .28), alto=.04, rz=0, m="tela_gris", colgado=False, n=11):
    """Trapo arrugado: grilla de tela con pliegues y borde irregular. colgado: cae hacia -Y desde el borde y=0 (sobre un canto)."""
    R = M.rnd; F = [(R.uniform(4, 11), R.uniform(4, 11), R.uniform(0, 6), R.uniform(.3, 1)) for _ in range(5)]; n = max(4, n // (1, 2, 3)[M.q]); w, d = t; G = []
    for j in range(n + 1):
        f = []
        for i in range(n + 1):
            u, v = i / n - .5, j / n - .5; k = 1 + .08 * math.sin(7 * v + F[0][2]) + .06 * math.sin(11 * u + F[1][2]); h = alto * .5 * max(0, 1.0 + sum(a * math.sin(x * u + y * v + q) for x, y, q, a in F) / 2.0) * (1 - (2 * max(abs(u), abs(v))) ** 6 * .8) + .0015
            if colgado: y = -d * (v + .5); f.append((u * w * k + .02 * math.sin(9 * v + F[2][2]), .03 - .035 * (v > -.5) + .02 * math.sin(14 * u + F[3][2] + v * 3) * (v + .5) - .012, y + .012 * math.sin(6 * u)))
            else: f.append((u * w * k + .05 * w * math.sin(5 * v + 1), v * d * k + .05 * d * math.sin(6 * u), h))
        G.append(f)
    with M.en(p, rz=rz): M.tela(G, m)
def rollo(M, p, R=.05, r=.038, h=.045, m="cinta_plata", eje=(0, 0, 1), mi="carton"):
    """Rollo de cinta."""
    F, _ = _marco((0, 0, 0), eje); F[:3, 3] = p
    with M.en(M=F): M.torno([(r, 0), (R, 0), (R, h), (r, h)], m, 20, arista=20); M.torno([(r, h), (r, 0)], mi, 20)
def manguera(M, p, R=.28, vueltas=5, r=.013, m="plastico_naranja", eje=(0, 0, 1), cola=None):
    """Manguera o cable enrollado; vueltas apiladas con desorden."""
    F, _ = _marco((0, 0, 0), eje); F[:3, 3] = p; k = 16 if M.q == 0 else 9
    with M.en(M=F): P = [(R * (1 + .07 * math.sin(i * .7) + .03 * math.sin(i * 2.3)) * math.cos(TAU * i / k), R * (1 + .06 * math.cos(i * .9)) * math.sin(TAU * i / k), r + r * 1.5 * i / k + r * .5 * math.sin(i * 1.7)) for i in range(int(k * vueltas))]; M.tubo(P + ([tuple(np.linalg.inv(F)[:3, :3] @ (np.asarray(c, float) - np.asarray(p, float))) for c in cola] if cola else []), r, m, 6, bd=0)
def plato_chico(M, p, R=.6, d=(0, -1, .8), alto=.8, m="pintura_blanca"):
    """Antena parabolica chica fija de techo."""
    p, d = np.asarray(p, float), _u(d); M.cil(p, p + (0, 0, alto), R * .07, "galvanizado", 10); M.caja(p - (R * .35, R * .35, 0), p + (R * .35, R * .35, .02), "galvanizado"); c = p + np.array((0, 0, alto)) + d * R * .1; F, _ = _marco(c, c + d)
    with M.en(M=F): f = lambda r: r * r / R * .5; q = [(R * i / 5, f(R * i / 5)) for i in range(6)]; M.torno(q, m, 22, arista=60); M.torno([(r, z + .012) for r, z in q][::-1], m, 22, arista=60); M.torno([(R, f(R)), (R + .012, f(R) + .006), (R, f(R) + .012)], m, 22); M.barra((0, -R * .95, f(R)), (0, 0, R * .95), R * .02, "galvanizado", 5); M.barra((R * .8, R * .5, f(R)), (0, 0, R * .95), R * .015, "galvanizado", 5); M.barra((-R * .8, R * .5, f(R)), (0, 0, R * .95), R * .015, "galvanizado", 5); M.cil((0, 0, R * .8), (0, 0, R * 1.02), R * .07, "plastico_gris", 10)

# ================================================================= equipos grandes compartidos (taller, ensamblaje, patio)
def estanteria(M, n=3, largo=2.7, prof=1.05, niveles=(.15, 1.75, 3.35, 4.95), alto=6.2, carga=.8, tipos="CKTBP", col=True):
    """Rack de pallets de n modulos a lo largo de X, centrado, fondo en y=0 y frente a -Y. Algunas vigas golpeadas."""
    R = M.rnd; L = n * largo; mp, mv = "pintura_azul", "pintura_naranja"
    for i in range(n + 1):
        x = -L / 2 + i * largo
        with M.gasto(.6):
            for y in (-.05, -prof + .05): M.extru([(-.045, -.035), (.045, -.035), (.045, .035), (.02, .035), (.02, -.015), (-.02, -.015), (-.02, .035), (-.045, .035)][::1] if M.q == 0 else sR(.09, .07), (x, y, 0), (x, y, alto), mp, (0, -1 if y < -.1 else 1, 0)); M.caja((x - .08, y - .07, 0), (x + .08, y + .07, .012), "acero_oscuro")
            k = 7
            for j in range(k): z0, z1 = .2 + j * (alto - .4) / k, .2 + (j + 1) * (alto - .4) / k; M.viga((x, -.06 if j % 2 else -prof + .06, z0), (x, -prof + .06 if j % 2 else -.06, z1), .035, .025, mp, (1, 0, 0), False)
            M.caja((x - .06, -prof - .09, 0), (x + .06, -prof - .02, .4), "pintura_amarilla", ch=.01)
    for i in range(n):
        x0 = -L / 2 + i * largo + .045; x1 = x0 + largo - .09; xm = (x0 + x1) / 2
        for j, z in enumerate(niveles):
            g = R.random() < .12
            if j:
                for y in (-.05, -prof + .05): M.extru(sR(.045, .12), (x0, y, z - .06), (xm, y - (.03 if g and y < -.1 else 0), z - .06 - (.025 if g else .006)), mv, None, False, bd=.7); M.extru(sR(.045, .12), (xm, y - (.03 if g and y < -.1 else 0), z - .06 - (.025 if g else .006)), (x1, y, z - .06), mv, None, False, bd=.7)
                M.caja((x0, -prof + .03, z - .006), (x1, -.03, z + .002), "rejilla")
            for sx in (-1, 1):
                if R.random() > carga: R.random(); continue
                t = R.choice(tipos); x = xm + sx * largo * .24 + R.uniform(-.03, .03); g = R.uniform(-3, 3); y = -prof / 2 - R.uniform(-.02, .06); z_ = z if j else 0.0
                with M.en((x, y, z_ + .004), rz=g):
                    pallet(M, (0, 0, 0), 0, 1.15, .98); z2 = .142; hm = (niveles[j + 1] - z - .4) if j < len(niveles) - 1 else 1.4
                    if t == "C": [carton(M, ((a - .5) * .56, (b - .5) * .46, z2 + c * .36), (.54, .44, .35), R.uniform(-3, 3), golpe=.02) for c in range(2 if hm < 1.1 else 3) for a in range(2) for b in range(2) if R.random() < .93]
                    elif t == "K": cajon(M, (0, 0, z2), (1.1, .92, min(hm, R.uniform(.6, 1.1))), 0, calco=R.choice(("fragil", "izar", "este_lado_arriba")))
                    elif t == "T": [tacho(M, ((a - .5) * .58, (b - .5) * .46 * 1.05, z2), R.choice(("pintura_azul", "pintura_azul", "oxidado", "pintura_negra", "pintura_vieja")), n=16, oxido=b == 0, r=.24, h=.8) for a in range(2) for b in range(2) if b == 0 or R.random() < .7]
                    elif t == "B": M.caja((-.52, -.44, z2), (.52, .44, z2 + .8), R.choice(("plastico_azul", "plastico_gris")), ch=.03); [M.caja((-.53, -.45, z2 + .1 + q * .2), (.53, .45, z2 + .13 + q * .2), "plastico_gris") for q in range(4)]
                    else: [M.cil((-.56, -.36 + q * .12, z2 + .07 + (q % 2) * .1), (.56 + R.uniform(-.05, .3), -.36 + q * .12, z2 + .07 + (q % 2) * .1), .055, R.choice(("acero", "aluminio", "oxidado", "galvanizado")), 10) for q in range(7)]
    if col: M.col((-L / 2 - .05, -prof - .05, 0), (L / 2 + .05, 0, alto)); 
    M.numero(R.randint(1, 9), (-L / 2, -prof + .013, alto - .5), (0, -1, 0), .12); M.calco("max_carga", (0, -prof + .024, niveles[1] - .06), (0, -1, 0), .09)
def andamio(M, n=3, w=2.0, d=1.35, h=2.0, m="aluminio", ruedas=True, tablon="contrachapado"):
    """Torre de andamio movil de n cuerpos: plataforma arriba con baranda, escalera interior y diagonales."""
    z0 = .32 if ruedas else .05; H = z0 + n * h
    for x in (-w / 2, w / 2):
        for y in (-d / 2, d / 2):
            M.barra((x, y, z0 - .1), (x, y, H + 1.05), .025, m, 8)
            if ruedas: M.cil((x - .025, y, .1), (x + .025, y, .1), .1, "goma", 14); M.barra((x, y, .1), (x, y, z0), .018, "acero", 6); M.caja((x - .05, y - .03, .12), (x + .05, y + .03, .2), "acero")
        for k in range(n * 4 + 2): M.barra((x, -d / 2, z0 + .1 + k * h / 4), (x, d / 2, z0 + .1 + k * h / 4), .02, m, 6)
    for k in range(n):
        z = z0 + k * h
        for y in (-d / 2, d / 2): a = -1 if (k + (y > 0)) % 2 else 1; M.barra((a * w / 2, y, z + .1), (-a * w / 2, y, z + h), .016, m, 5); M.barra((-w / 2, y, z + .1), (w / 2, y, z + .1), .02, m, 6)
    for z in ([H] if n < 3 else [z0 + h * (n // 2), H]):
        M.caja((-w / 2 + .03, -d / 2 + .02, z - .03), (w / 2 - (.55 if z < H else .03), d / 2 - .02, z + .012), tablon, bd=.6); [M.caja((-w / 2 + .03, y - .03, z - .07), (w / 2 - .03, y + .03, z - .03), m) for y in (-d / 2 + .04, d / 2 - .04)]
    for z in (H + .5, H + 1.02): [M.barra((-w / 2, y, z), (w / 2, y, z), .02, m, 6) for y in (-d / 2, d / 2)]
    for y in (-d / 2, d / 2): M.caja((-w / 2, y - .01, H + .01), (w / 2, y + .01, H + .16), "pintura_amarilla")
    with M.en((w / 2 - .35, -d / 2 + .12, z0 + .1), rx=-8): [M.barra((x, 0, 0), (x, 0, n * h), .016, m, 5) for x in (-.2, .2)]; [M.barra((-.2, 0, .3 + i * .3), (.2, 0, .3 + i * .3), .012, m, 4) for i in range(int(n * h / .3))]
    M.col((-w / 2, -d / 2, 0), (w / 2, d / 2, z0 + .2)); M.col((-w / 2, -d / 2, H - .1), (w / 2, d / 2, H)); M.calco("inspeccion", (-w / 2 - .026, 0, z0 + 1.35), (-1, 0, 0), .11, 4)
def banco_trabajo(M, w=2.4, d=.8, h=.9, cosas=True, tope="madera_vieja", rz=0):
    """Banco metalico con cajonera, tapa gastada y trastos; fondo en y=0, frente -Y."""
    R = M.rnd; m = "pintura_azul"
    with M.uv(.5, (R.random(), R.random())): M.caja((-w / 2, -d, h - .05), (w / 2, 0, h), tope, ch=.004, bd=.8)
    for x in (-w / 2 + .05, w / 2 - .05):
        for y in (-d + .05, -.05): M.caja((x - .03, y - .03, 0), (x + .03, y + .03, h - .05), m, bd=.7)
        M.caja((x - .015, -d + .08, .12), (x + .015, -.08, .18), m)
    M.caja((-w / 2 + .05, -.09, .12), (w / 2 - .05, -.06, .18), m); M.caja((-w / 2 + .08, -d + .1, .16), (w / 2 - .08, -.1, .18), "chapa_diamante"); M.caja((-w / 2 + .06, -d + .04, h - .32), (-w / 2 + .62, -.06, h - .05), m, ch=.004); [M.caja((-w / 2 + .08, -d + .022, h - .3 + i * .125), (-w / 2 + .6, -d + .04, h - .19 + i * .125), "pintura_gris", ch=.003) for i in range(2)]; [M.caja((-w / 2 + .25, -d + .005, h - .245 + i * .125), (-w / 2 + .43, -d + .022, h - .235 + i * .125), "acero") for i in range(2)]
    M.col((-w / 2, -d, 0), (w / 2, 0, h)); M.calco("aceite_%d" % R.randint(0, 2), (R.uniform(-.5, .5) * w * .6, -d / 2, h), (0, 0, 1), .3, sep=.0015); M.calco("quemadura_%d" % R.randint(0, 1), (R.uniform(-.4, .4) * w, -d * .6, h), (0, 0, 1), .12, sep=.0015)
    if not cosas: return
    x = -w / 2 + .2
    while x < w / 2 - .25:
        t = R.randint(0, 6); y = -R.uniform(.25, d - .3)
        with M.en((x, y, h), rz=R.uniform(-25, 25)):
            if t == 0: M.caja((-.14, -.1, 0), (.14, .1, .16), R.choice(("plastico_rojo", "plastico_azul", "pintura_gris")), ch=.012); M.tubo([(-.06, 0, .16), (-.06, 0, .2), (.06, 0, .2), (.06, 0, .16)], .008, "plastico_negro", 6)
            elif t == 1: [M.cil((R.uniform(-.1, .1), R.uniform(-.12, .12), 0), ((i - 1) * .07, .0, R.uniform(.08, .2)), .025, R.choice(("aluminio", "acero", "laton")), 10) for i in range(3)]
            elif t == 2: trapo(M, (0, 0, 0), (.3, .24), .04, 0, R.choice(("tela_gris", "tela_naranja", "tela_azul")), n=7)
            elif t == 3: M.caja((-.15, -.11, 0), (.15, .11, .02), "papel"); M.calco("marcador_%d" % R.randint(0, 4), (0, 0, .02), (0, 0, 1), .05); M.barra((-.05, -.05, .025), (.09, .02, .025), .004, "plastico_azul", 5)
            elif t == 4: rollo(M, (0, 0, 0), .05, .037, .045, R.choice(("cinta_plata", "cinta_aislante"))); M.barra((-.1, .1, .01), (.12, .13, .01), .008, "acero", 6)
            elif t == 5: M.caja((-.12, -.09, 0), (.12, .09, .1), "carton", ch=.003)
            else: M.cil((0, 0, 0), (0, 0, .2), .09, "aluminio", 14); M.calco_cil("salpicadura_blanca", .0905, 270, .12, .08)
        x += R.uniform(.28, .5)
def puente_grua(M, luz_, x=0.0, e=1.0, carro=0.0, gancho=5.0, m="pintura_amarilla", tn="20", cabina=False, izaje=True):
    """Puente grua birriel: las vigas cruzan en Y de -luz_/2 a luz_/2; z=0 = cabeza del riel. e escala las secciones."""
    a, H, B_ = 1.35 * e, 1.15 * e, .42 * e; Y = luz_ / 2
    for sx in (-1, 1):
        X = x + sx * a; M.caja((X - B_ / 2, -Y + .6 * e, .15 * e), (X + B_ / 2, Y - .6 * e, .15 * e + H), m, paso=(None, 2.5 * e, .6 * e), bd=.3); n = max(4, int(luz_ / (2.2 * e)))
        with M.hasta(0): [M.caja((X + sx * B_ / 2, y - .015 * e, .2 * e), (X + sx * (B_ / 2 + .06 * e), y + .015 * e, .1 * e + H), m) for y in np.linspace(-Y + 1.5 * e, Y - 1.5 * e, n)]
        M.caja((X - .05 * e, -Y + .7 * e, .15 * e + H), (X + .05 * e, Y - .7 * e, .24 * e + H), "acero")
        with M.en((X + sx * (B_ / 2 + .35 * e), 0, .15 * e + H * .75)): M.caja((-.35 * e, -Y + .8 * e, -.04), (.35 * e, Y - .8 * e, 0), "chapa_diamante"); baranda(M, [(sx * .33 * e, -Y + .8 * e, 0), (sx * .33 * e, Y - .8 * e, 0)], "pintura_amarilla", 1.05, 2.2 * max(1, e * .8))
        M.calco("oxido_chorreado_%d" % M.rnd.randint(0, 2), (X + sx * (B_ / 2 + .002), Y * M.rnd.uniform(-.7, .7), .15 * e + H * .7), (sx, 0, 0), H * .7)
    for sy in (-1, 1):
        y = sy * (Y - .25 * e); M.caja((x - a - 1.1 * e, y - .22 * e, .12 * e), (x + a + 1.1 * e, y + .22 * e, .72 * e), m, ch=.04 * e)
        for sx in (-1, 1): X = x + sx * (a + .7 * e); M.cil((X, y - .09 * e, .2 * e), (X, y + .09 * e, .2 * e), .2 * e, "acero", 16); M.caja((X + sx * .4 * e, y - .1 * e, .3 * e), (X + sx * .52 * e, y + .1 * e, .5 * e), "goma", ch=.02 * e); M.cil((X, y - sy * .22 * e, .5 * e), (X, y - sy * .7 * e, .5 * e), .13 * e, "pintura_gris", 12)
        peligro(M, (x - a - 1.05 * e, y + sy * .22 * e, .42 * e), (x + a + 1.05 * e, y + sy * .22 * e, .42 * e), .4 * e, (0, sy, 0))
    yc = carro; zt = .24 * e + .15 * e + H
    with M.en((x, yc, zt)):  # carro
        for sx in (-1, 1): M.caja((sx * a - .14 * e, -1.1 * e, 0), (sx * a + .14 * e, 1.1 * e, .3 * e), "pintura_gris_osc", ch=.02 * e); [M.cil((sx * a - .08 * e, q * .8 * e, .0), (sx * a + .08 * e, q * .8 * e, .0), .16 * e, "acero", 14) for q in (-1, 1)]
        for q in (-1, 1): M.caja((-a, q * .85 * e - .12 * e, .05 * e), (a, q * .85 * e + .12 * e, .3 * e), "pintura_gris_osc")
        M.cil((-.75 * e, 0, .55 * e), (.65 * e, 0, .55 * e), .34 * e, "acero_oscuro", 20); M.torno([((.34 + .035 * (i % 2)) * e, (-.7 + i * .055) * e) for i in range(25)], "acero", 18, c=(0, 0, .55 * e), eje=(1, 0, 0), arista=70); M.cil((.7 * e, 0, .55 * e), (1.15 * e, 0, .55 * e), .3 * e, "pintura_azul", 16); M.caja((-1.2 * e, -.3 * e, .3 * e), (-.8 * e, .3 * e, .9 * e), "pintura_gris", ch=.03 * e); M.caja((.75 * e, .45 * e, .3 * e), (1.2 * e, .95 * e, 1.0 * e), "pintura_gris", ch=.03 * e); baranda(M, [(-a, -1.05 * e, .3 * e), (a, -1.05 * e, .3 * e)], "pintura_amarilla", .95, 1.5, False)
        if izaje:
            zb = -gancho; [M.barra((q * .12 * e, w * .1 * e, .3 * e), (q * .1 * e, w * .1 * e, zb + .5 * e), .014 * e, "acero_oscuro", 5) for q in (-1, 1) for w in (-1, 1)]
            M.caja((-.2 * e, -.13 * e, zb + .15 * e), (.2 * e, .13 * e, zb + .75 * e), "pintura_amarilla", ch=.04 * e); [M.cil((q * .08 * e - .03 * e, 0, zb + .5 * e), (q * .08 * e + .03 * e, 0, zb + .5 * e), .22 * e, "acero_oscuro", 16) for q in (-1, 1)]; peligro(M, (-.17 * e, -.131 * e, zb + .3 * e), (.17 * e, -.131 * e, zb + .3 * e), .2 * e, (0, -1, 0), sep=.003); M.barra((0, 0, zb + .15 * e), (0, 0, zb), .05 * e, "acero", 10)
            M.tubo([(.16 * e * math.sin(t) * (1 if t < 2.8 else .95), 0, zb - .2 * e + .2 * e * math.cos(t) * (1 if t < 2.6 else .9)) for t in np.linspace(0, 4.6, 15)], [.05 * e] * 10 + [.045 * e, .04 * e, .032 * e, .025 * e, .012 * e], "pintura_roja", 8); M.numero(tn, (0, -.1315 * e, zb + .58 * e), (0, -1, 0), .13 * e)
    M.numero(tn, (x + a + B_ / 2 + .003, 1.2 * e, .15 * e + H * .5), (1, 0, 0), H * .5); M.numero(tn, (x - a - B_ / 2 - .003, 1.2 * e, .15 * e + H * .5), (-1, 0, 0), H * .5); M.calco("max_carga", (x + a + B_ / 2 + .003, -1.6 * e, .15 * e + H * .5), (1, 0, 0), H * .42)
def cono(M, p, h=.72, caido=False, rz=0):
    """Cono vial con bandas reflectivas, sucio y algo torcido."""
    with M.en(p, rz=rz or M.rnd.uniform(0, 360), rx=0 if not caido else 78):
        e = h / .72; t = M.rnd.uniform(-.02, .02) * e; f = lambda z: .135 * e - .112 * z / .72
        M.losa(sRR(.38 * e, .38 * e, .05 * e, 2), 0, .035 * e, "goma", liso=50); Z = [.03, .2, .32, .42, .52, .7]; S = [[(t * (z / .7) ** 2 + (.135 - .15 * z) * e * math.cos(a), (.135 - .15 * z) * e * math.sin(a), z * e) for a in np.arange(M.nl(16)) * TAU / M.nl(16)] for z in Z]; M.loft(S, "plastico_naranja", liso=60, tapas=(False, True), mats=lambda i, j: "plastico_blanco" if i in (1, 3) else None, bd=.5); M.calco("polvo_gris", (0, -.12 * e, .14 * e), (0, -1, .15), .12) if not caido else None
def montacargas(M, h_unas=.12):
    """Autoelevador de 3 t, frente -Y (unas), con anos de golpes."""
    m, g = "pintura_naranja", "pintura_gris_osc"
    for sx in (-1, 1): neumatico(M, (sx * .5, -.62, .35), .35, .22, (sx, 0, 0), llanta="pintura_blanca", n=22); neumatico(M, (sx * .46, .92, .27), .27, .18, (sx, 0, 0), llanta="pintura_blanca", n=20)
    with M.gasto(.75):
        M.caja((-.42, -1.0, .2), (.42, 1.0, .5), g, ch=.02); M.caja((-.58, -.22, .34), (.58, .6, .62), m, ch=.05); M.caja((-.55, .02, .6), (.55, .95, 1.02), m, ch=.06); M.caja((-.5, -.75, .56), (.5, -.2, .6), "goma"); M.caja((-.52, -.95, .5), (.52, -.72, 1.05), m, ch=.05)
        S = []
        for z, w, y0, y1 in ((.26, .5, .85, 1.3), (.34, .58, .72, 1.42), (.9, .6, .66, 1.46), (1.02, .56, .7, 1.42), (1.06, .48, .78, 1.34)): S.append([(x_ * w, y_, z) for x_, y_ in ((-1, y0), (1, y0), (1, y0 + (y1 - y0) * .62), (.8, y1 - .05), (.45, y1), (-.45, y1), (-.8, y1 - .05), (-1, y0 + (y1 - y0) * .62))])
        M.loft(S, g, tapas=(True, True), liso=35, bd=.6)
    M.caja((-.24, .1, 1.02), (.24, .6, 1.14), "goma", ch=.03)
    with M.en((0, .6, 1.12), rx=-10): M.caja((-.23, -.03, 0), (.23, .08, .5), "goma", ch=.03)
    M.tubo([(0, -.72, 1.0), (0, -.45, 1.22)], .025, "acero_oscuro", 8); M.toro((0, -.44, 1.23), .17, .014, "plastico_negro", 20, 6, eje=(0, .55, .83)); [M.barra((0, -.44, 1.225), (.165 * math.cos(a), -.44 + .165 * math.sin(a) * .83, 1.225 - .165 * math.sin(a) * -.55), .009, "plastico_negro", 5) for a in (.5, 2.6, 4.7)]; [M.barra((.26 + i * .05, -.7, 1.02), (.26 + i * .05, -.6, 1.2), .007, "acero", 5) or M.esfera((.26 + i * .05, -.6, 1.21), .018, "plastico_negro", 8) for i in range(3)]
    for sx in (-1, 1): M.tubo([(sx * .5, -.86, 1.0), (sx * .47, -.5, 2.08), (sx * .47, .55, 2.12), (sx * .5, .92, 1.0)], .028, g, 8, codo=.12); M.viga((sx * .47, -.5, 2.1), (sx * .47, .55, 2.13), .05, .05, g)
    [M.viga((-.47, y, 2.1 + (y + .5) * .03), (.47, y, 2.1 + (y + .5) * .03), .02, .05, g) for y in np.linspace(-.5, .55, 9)]
    with M.en((0, 1.12, 1.24)): M.cil((-.36, 0, 0), (.36, 0, 0), .16, "pintura_gris", 18); M.esfera((-.36, 0, 0), .16, "pintura_gris", 14, esc=(.45, 1, 1)); M.esfera((.36, 0, 0), .16, "pintura_gris", 14, esc=(.45, 1, 1)); [M.toro((x, 0, 0), .165, .012, "acero", 18, 4, eje=(1, 0, 0)) for x in (-.2, .2)]; M.cil((.42, 0, 0), (.52, 0, 0), .02, "laton", 8); M.calco("inflamable", (0, .161, .02), (0, 1, 0), .16)
    with M.gasto(.8):  # mastil
        for sx in (-1, 1): M.extru(sC(.13, .06, .014), (sx * .33, -1.14, .08), (sx * .33, -1.14, 2.15), g, (0, 1, 0)); M.extru(sC(.1, .05, .012), (sx * .27, -1.14, .1), (sx * .27, -1.14, 2.02), "acero_oscuro", (0, 1, 0)); M.cil((sx * .2, -1.1, .12), (sx * .2, -1.1, 1.9), .025, "acero", 8)
        for z in (.35, 1.15, 2.08): M.caja((-.34, -1.1, z - .05), (.34, -1.05, z + .05), g)
        [M.viga((sx * .08, -1.12, .4), (sx * .08, -1.12, 2.0), .03, .012, "acero_oscuro") for sx in (-1, 1)]; z = h_unas
        for q in (.1, .48): M.caja((-.5, -1.28, z + q), (.5, -1.2, z + q + .09), g)
        for sx in (-1, 0, 1): M.barra((sx * .48, -1.24, z + .5), (sx * .48, -1.24, z + 1.15), .014, g, 6); 
        [M.barra((x, -1.24, z + .57), (x, -1.24, z + 1.15), .01, g, 5) for x in (-.24, .24)]; M.barra((-.49, -1.24, z + 1.15), (.49, -1.24, z + 1.15), .014, g, 6)
        for sx in (-1, 1): M.caja((sx * .27 - .055, -1.33, z - .02), (sx * .27 + .055, -1.28, z + .6), "acero_oscuro"); M.loft([[(sx * .27 - w, y, z - .02), (sx * .27 + w, y, z - .02), (sx * .27 + w, y, z + t), (sx * .27 - w, y, z + t)] for y, w, t in ((-1.3, .055, .025), (-2.1, .055, .02), (-2.42, .04, -.005))][::-1], "acero", tapas=(True, True), liso=20, bd=.9)
    for sx in (-1, 1): M.cil((sx * .43, -.9, 1.92), (sx * .43, -.98, 1.92), .06, "luz_calida", 12); M.cil((sx * .43, -.84, 1.92), (sx * .43, -.965, 1.92), .07, "plastico_negro", 12, tapas="0")
    M.cil((.3, .5, 2.14), (.3, .5, 2.26), .05, "plastico_naranja", 12); M.calco("max_carga", (0, -.951, .8), (0, -1, 0), .16); M.numero(7, (.581, .2, .48), (1, 0, 0), .16); M.numero(7, (-.581, .2, .48), (-1, 0, 0), .16); M.calco("precaucion", (.551, .5, .82), (1, 0, 0), .13); M.calco("rasponazo_0", (.0, 1.462, .6), (0, 1, 0), .3); M.calco("negro_chorreado_0", (-.552, .55, .8), (-1, 0, 0), .3); M.calco("velocidad_20", (.25, 1.462, .78), (0, 1, 0), .15); M.calco("oxido_1", (-.3, 1.462, .55), (0, 1, 0), .25)
    M.col((-.62, -1.3, 0), (.62, 1.46, 1.1))

# ================================================================= vehiculos y equipos rodantes
def carroceria(M, E, m, pozos=(), liso=30, mp="pintura_negra", bd=.5):
    """Casco de chapa por secciones: E = [(y, [(x,z) medio perfil de abajo-centro a arriba-centro])]. pozos: (y, z, r, media_trocha, ancho)
    de los guardabarros, que se cortan de verdad en el nivel cercano."""
    V, F = [], []; k = len(E[0][1])
    for y, h in E: V += [(x, y, z) for x, z in h] + [(-x, y, z) for x, z in h[::-1] if x > 1e-6]
    n = len(V) // len(E); [F.append((i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)) for i in range(len(E) - 1) for j in range(n)]; F += [tuple(range(n)), tuple(range((len(E) - 1) * n, len(E) * n))[::-1]]
    o = obj("carr", V, F, m, suave=liso); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); sombreado(o, liso)
    for y, z, r, x, w in pozos if M.q == 0 else ():
        for sx in (-1, 1): c = cilindro("poz", r, 0, w, mp, 24); mover(c, (0, 0, -w / 2)); mover(c, (sx * x, y, z), (0, math.pi / 2, 0)); q = o.modifiers.new("b", "BOOLEAN"); q.operation = "DIFFERENCE"; q.object = c; q.solver = "EXACT"; q.material_mode = "TRANSFER"; aplicar(o); quitar(c)
    if M.q == 0 and pozos: caja_uv(o); sombreado(o, liso)
    M.tomar(o, bd=bd * .35)
def liviano(M, f, t=(0, 0, 0), rz=0, q=1, um=.12, sem=5, **k):
    """Pega un equipo construido en un nivel mas liviano (para decorar escenas grandes). Conserva colisionadores."""
    a = Masa(max(M.q, q), max(math.sqrt(M.um2), um), sem); a.cq = M.q == 0; f(a, **k); M.pegar(a, t, rz)
def camioneta(M, m="pintura_blanca"):
    """Pick-up vieja de servicio, frente -Y, 5,3 m."""
    g = "pintura_gris_osc"; W = .96
    P = lambda w, zb, zt, c=.03, zm=.86: [(0, zb), (w - .07, zb), (w, zb + .09), (w + .012, zm), (w, zm + .02), (w - .012, zt - .07), (w - .075, zt), (0, zt + c)]
    carroceria(M, [(-2.62, P(W - .06, .52, .98)), (-2.55, P(W - .01, .47, 1.05)), (-2.2, P(W, .45, 1.08)), (-1.25, P(W, .45, 1.13)), (-1.0, P(W, .45, 1.14, .0)), (.52, P(W, .45, 1.14, .0)), (.58, P(W - .01, .45, 1.13, .0))], m, [(-1.72, .36, .47, .86, .42)])
    carroceria(M, [(.62, P(W, .5, 1.12, .0)), (2.5, P(W, .5, 1.12, .0)), (2.56, P(W - .02, .52, 1.1, .0))], m, [(1.62, .36, .47, .86, .42)])
    with M.gasto(.6): M.caja((-.8, .7, 1.119), (.8, 2.48, 1.124), "pintura_negra", bd=0); [M.caja((sx * .8 - .02 * (sx > 0) * 0, .64, 1.1), (sx * (W + .005), 2.54, 1.16), m, ch=.012) for sx in (-1, 1)]; M.caja((-W, .62, 1.1), (W, .72, 1.16), m, ch=.012); M.caja((-W, 2.47, 1.1), (W, 2.56, 1.16), m, ch=.012)
    # cabina: volumen de vidrio, techo y parantes
    zc, zt = 1.13, 1.74; A = lambda z: (z - zc) / (zt - zc); yf = lambda z: mezcla(-1.02, -.38, A(z)); yb = lambda z: mezcla(.54, .42, A(z)); wx = lambda z: mezcla(W - .06, W - .2, A(z)); an = lambda z, d=0: [(-wx(z) + d, yf(z) + d, z), (wx(z) - d, yf(z) + d, z), (wx(z) - d, yb(z) - d, z), (-wx(z) + d, yb(z) - d, z)]
    M.loft([an(zc - .02, .02), an(zt, .02)], "vidrio_oscuro", liso=0, bd=0); M.loft([an(zt - .03, -.01), an(zt + .02, 0), an(zt + .055, .06), an(zt + .075, .2)], m, tapas=(False, True), liso=50, bd=.4)
    for i, (a, b) in enumerate(((an(zc - .01), an(zt)),)):
        for k in range(4): M.viga(a[k], b[k], .075, .075, m, (0, 1, 0) if k < 2 else (0, 1, 0), False)
        for sx in (0, 1): p, q = np.array(a[0 if sx == 0 else 1]), np.array(b[0 if sx == 0 else 1]); r, s_ = np.array(a[3 if sx == 0 else 2]), np.array(b[3 if sx == 0 else 2]); M.viga(p + (r - p) * .78, q + (s_ - q) * .66, .06, .11, m, (0, 1, 0), False)
        [M.viga(b[k] , b[(k + 1) % 4], .07, .06, m, (0, 0, 1), False) for k in range(4)]; [M.viga(np.array(a[k]) + (0, 0, .015), np.array(a[(k + 1) % 4]) + (0, 0, .015), .05, .035, "goma", (0, 0, 1), False) for k in range(4)]
    M.caja((-.5, -.95, 1.12), (-.12, -.6, 1.2), "pintura_negra"); [M.barra((x, -1.06, 1.165), (x + .42, -.86, 1.35), .007, "goma", 4) for x in (-.65, .0)]; M.toro((-.38, -.5, 1.3), .17, .013, "plastico_negro", 14, 5, eje=(0, .8, .6))
    # frente
    M.caja((-.86, -2.66, .72), (.86, -2.6, .97), g, ch=.012); [M.caja((-.52, -2.675, .745 + i * .045), (.52, -2.655, .765 + i * .045), "aluminio") for i in range(5)]; M.caja((-.02, -2.675, .74), (.02, -2.655, .955), "aluminio")
    for sx in (-1, 1): M.caja((sx * .55, -2.675, .75), (sx * .82, -2.64, .94), "aluminio", ch=.01); M.caja((sx * .57, -2.682, .765), (sx * .8, -2.67, .925), "vidrio" if sx < 0 else "plastico_blanco", ch=.004); M.caja((sx * .83, -2.66, .77), (sx * .925, -2.56, .92), "plastico_naranja", ch=.008); M.caja((sx * .78, 2.55, .72), (sx * .95, 2.585, 1.0), "plastico_rojo", ch=.008); M.caja((sx * .78, 2.587, .8), (sx * .95, 2.591, .86), "plastico_blanco")
    with M.gasto(.9): M.caja((-.97, -2.8, .46), (.97, -2.64, .66), g, ch=.025); M.caja((-.95, 2.58, .5), (.95, 2.72, .66), "acero", ch=.02); M.caja((-.26, -2.812, .5), (.26, -2.8, .62), "pintura_blanca"); M.numero(218, (0, -2.813, .56), (0, -1, 0), .08); M.barra((0, 2.7, .56), (0, 2.86, .56), .025, "acero", 8); M.esfera((0, 2.86, .62), .03, "acero", 10)
    M.caja((-.72, 2.556, .74), (.72, 2.57, 1.06), m, ch=.006); M.caja((-.12, 2.57, .96), (.12, 2.578, 1.02), "plastico_negro")
    # ruedas, guardabarros, bajos
    for y in (-1.72, 1.62):
        for sx in (-1, 1): neumatico(M, (sx * .84, y, .355), .355, .225, (sx, 0, 0), llanta="acero", n=26); M.toro((sx * (W + .004), y, .36), .475, .022, "plastico_negro", 26, 5, eje=(sx, 0, 0), ang=(-14, 194) if sx > 0 else (-14, 194))
        M.barra((-.75, y, .355), (.75, y, .355), .05, "acero_oscuro", 8)
    [M.viga((x, -2.4, .42), (x, 2.5, .46), .08, .12, "pintura_negra") for x in (-.42, .42)]; M.barra((.5, .4, .33), (.55, 2.6, .36), .03, "oxidado", 8); M.caja((-.35, -2.3, .3), (.35, -.4, .46), "hollin", ch=.03); M.caja((.45, .55, .32), (.75, 1.0, .52), "pintura_negra", ch=.03)
    # lineas de puertas, manijas, molduras, espejos
    for sx in (-1, 1):
        x = sx * (W + .011); [M.caja((x - .003, y - .004, .5), (x + .003, y + .004, 1.12), "pintura_negra", bd=0) for y in (-1.02, .3)]; M.caja((x - .003, -1.02, .5), (x + .003, .3, .507), "pintura_negra", bd=0); M.caja((x - .008, .08, .95), (x + .014, .24, .985), "acero", ch=.006); M.caja((x - .006, -1.2, .66), (x + .008, .56, .7), "goma"); M.caja((x - .004, .66, .66), (x + .008, 1.1, .7), "goma"); M.caja((x - .004, 2.14, .66), (x + .008, 2.5, .7), "goma"); M.barra((sx * .9, -.88, 1.16), (sx * 1.1, -.92, 1.26), .012, "plastico_negro", 6); M.caja((sx * 1.04, -.97, 1.2), (sx * 1.24, -.9, 1.44), "plastico_negro", ch=.015); M.caja((sx * 1.06, -.899, 1.22), (sx * 1.22, -.896, 1.42), "espejo")
        M.calco("peg_cohete", (x + sx * .002, -.36, .88), (sx, 0, 0), .28, 0); M.numero(218, (x + sx * .002, 1.62, .98), (sx, 0, 0), .14); M.calco("polvo_rojo", (x + sx * .002, -.6, .58), (sx, 0, 0), .32); M.calco("rasponazo_1", (x + sx * .003, .95, .86), (sx, 0, 0), .14, 4); M.calco("oxido_%d" % (sx > 0), (x + sx * .003, 2.3, .62), (sx, 0, 0), .2); M.calco("oxido_0", (x + sx * .003, .42, .56), (sx, 0, 0), .16); M.calco("polvo_rojo", (x + sx * .002, 2.25, .75), (sx, 0, 0), .3)
    # caja: carga, arco y baliza
    for sx in (-1, 1): M.tubo([(sx * .84, .7, 1.14), (sx * .8, .7, 1.86), (sx * .8, 2.3, 1.86), (sx * .84, 2.42, 1.14)], .022, g, 8, codo=.1)
    for y in (.72, 1.5, 2.28): M.barra((-.8, y, 1.86), (.8, y, 1.86), .02, g, 8)
    [M.barra((x, .3, 1.9), (x, 2.7, 1.9), .025, "aluminio", 6) for x in (-.55, -.15)]; [M.barra((-.55, .5 + i * .3, 1.9), (-.15, .5 + i * .3, 1.9), .014, "aluminio", 5) for i in range(8)]; M.caja((-.78, .74, 1.12), (.78, 1.12, 1.4), "chapa_diamante", ch=.015); M.caja((-.05, .73, 1.28), (.05, .745, 1.34), "acero"); cono(M, (.45, 1.6, 1.124)); cono(M, (.45, 1.6, 1.18)); carton(M, (-.3, 2.0, 1.124), (.55, .45, .35), 14); manguera(M, (.4, 2.12, 1.124), .22, 5, .015, "plastico_naranja")
    M.caja((-.5, -.08, 1.82), (.5, .1, 1.86), g); M.caja((-.48, -.07, 1.86), (.48, .09, 1.95), "plastico_naranja", ch=.02); M.tubo([(.88, -1.2, 1.14), (.9, -1.1, 1.95)], .004, "acero", 4); M.calco("mano", (.3, 2.572, .86), (0, 1, 0), .18, 12); M.calco("polvo_rojo", (0, 2.573, .82), (0, 1, 0), .3); M.calco("peg_marte", (-.22, 2.573, .92), (0, 1, 0), .1, -5); M.calco("saltado_1", (-.3, -1.9, 1.125), (0, -.05, 1), .5)
    M.col((-.97, -2.8, 0), (.97, .58, 1.8)); M.col((-.97, .58, 0), (.97, 2.72, 1.3))
def cabina_camion(M, m="pintura_blanca", W=1.24, y0=-1.0, y1=1.0, z0=.95, z1=2.95, mv="vidrio_oscuro"):
    """Cabina adelantada de camion pesado: frente en y0. Techo en z1."""
    zb = z0 + (z1 - z0) * .47; P = lambda w, y, z: [(-w, y), (w, y)]
    S = lambda y, w, zt: [(0, z0), (w - .05, z0), (w, z0 + .06), (w, zb), (w - .03, zt - .16), (w - .1, zt - .04), (w - .2, zt), (0, zt + .02)]
    carroceria(M, [(y0 + .02, S(0, W - .06, zb - .0)), (y0, S(0, W - .02, zb + .02))][:0] + [(y0, S(0, W - .05, z1 - .28)), (y0 + .1, S(0, W, z1 - .1)), (y0 + .45, S(0, W, z1)), (y1 - .08, S(0, W, z1)), (y1, S(0, W - .04, z1 - .05))], m, liso=32)
    M.caja((-W + .13, y0 - .012, zb + .02), (W - .13, y0 + .05, z1 - .38), mv, ch=.03); M.caja((-W + .09, y0 - .008, zb - .02), (W - .09, y0 + .03, z1 - .34), "goma", ch=.03); [M.barra((x, y0 - .02, zb + .0), (x + .55, y0 - .02, zb + .3), .01, "goma", 4) for x in (-.8, -.05)]
    for sx in (-1, 1):
        x = sx * W; M.caja((x - sx * .02, y0 + .28, zb + .02), (x + sx * .006, y0 + 1.12, z1 - .3), mv, ch=.004); M.caja((x - sx * .02, y0 + .25, zb - .01), (x + sx * .003, y0 + 1.15, z1 - .27), "goma"); [M.caja((x - .003, y - .005, z0 + .1), (x + .003, y + .005, z1 - .2), "pintura_negra", bd=0) for y in (y0 + .2, y0 + 1.2)]; M.caja((x - .01, y0 + 1.0, zb - .22), (x + sx * .03, y0 + 1.16, zb - .17), "plastico_negro", ch=.008); M.tubo([(x, y0 + .15, z1 - .3), (x + sx * .22, y0 + .02, z1 - .3), (x + sx * .22, y0 + .02, zb + .05), (x, y0 + .15, zb + .05)], .016, "plastico_negro", 6, codo=.06); M.caja((x + sx * .12, y0 - .06, zb + .15), (x + sx * .34, y0 + .02, z1 - .42), "plastico_negro", ch=.03); M.caja((x + sx * .14, y0 + .021, zb + .17), (x + sx * .32, y0 + .024, z1 - .44), "espejo"); M.barra((x + sx * .03, y0 + 1.24, z0 + .25), (x + sx * .03, y0 + 1.24, zb + .5), .014, "acero", 6); M.calco("polvo_rojo", (x + sx * .005, y0 + .6, z0 + .25), (sx, 0, 0), .5); M.calco("oxido_1", (x + sx * .006, y0 + 1.4, z0 + .14), (sx, 0, 0), .26)
    M.caja((-W + .02, y0 - .1, z0 - .42), (W - .02, y0 + .3, z0 + .12), "pintura_gris_osc", ch=.05, bd=.8); M.caja((-.7, y0 - .02, z0 + .18), (.7, y0 + .02, zb - .22), "pintura_negra", ch=.01); [M.caja((-.68, y0 - .035, z0 + .22 + i * .085), (.68, y0 - .015, z0 + .26 + i * .085), m) for i in range(int((zb - z0 - .44) / .085))]
    for sx in (-1, 1): M.caja((sx * .74, y0 - .115, z0 - .25), (sx * 1.12, y0 - .09, z0 - .02), "aluminio", ch=.02); [M.cil((sx * x, y0 - .125, z0 - .135), (sx * x, y0 - .1, z0 - .135), .085, "vidrio", 16) for x in (.84, 1.02)]; M.caja((sx * 1.13, y0 - .1, z0 - .25), (sx * 1.215, y0 - .02, z0 - .05), "plastico_naranja", ch=.01)
    M.caja((-.28, y0 - .112, z0 - .3), (.28, y0 - .1, z0 - .17), "pintura_blanca"); M.numero(M.rnd.randint(100, 999), (0, y0 - .113, z0 - .235), (0, -1, 0), .1); M.cil((-.6, y0 + .6, z1), (-.6, y0 + .6, z1 + .16), .07, "plastico_naranja", 12); M.cil((.6, y0 + .6, z1), (.6, y0 + .6, z1 + .16), .07, "plastico_naranja", 12)
def camion_cisterna(M):
    """Camion cisterna de tres ejes para propelente, frente -Y, 9,6 m."""
    m = "pintura_blanca"
    with M.en((0, -3.75, 0)): cabina_camion(M, m)
    for x in (-.43, .43): M.viga((x, -4.4, .92), (x, 4.65, .92), .09, .24, "pintura_negra", None, True)
    for y, d in ((-3.35, 0), (2.1, 1), (3.45, 1)):
        for sx in (-1, 1): [neumatico(M, (sx * x, y, .52), .52, .3, (sx, 0, 0), llanta="acero" if x > .9 else None, n=26) for x in ((1.05,) if not d else (1.08, .73))]
        M.barra((-1, y, .52), (1, y, .52), .08, "acero_oscuro", 8); M.esfera((0, y, .52), .2, "acero_oscuro", 10)
        if d: [M.tubo([(sx * 1.1, y - .62, .9), (sx * 1.1, y - .45, 1.13), (sx * 1.1, y, 1.2), (sx * 1.1, y + .45, 1.13), (sx * 1.1, y + .62, .9)], .02, "plastico_negro", 5, codo=.2) or M.loft([[(sx * 1.24, y + .64 * math.cos(a), .56 + .64 * math.sin(a)), (sx * .56, y + .64 * math.cos(a), .56 + .64 * math.sin(a))][::sx] for a in np.linspace(.45, 2.7, 8)][::-1], "plastico_negro", cerrado=False, liso=50) for sx in (-1, 1)]
    for sx in (-1, 1): M.loft([[(sx * 1.25, -3.35 + .66 * math.cos(a), .52 + .66 * math.sin(a)), (sx * .7, -3.35 + .66 * math.cos(a), .52 + .66 * math.sin(a))][::sx] for a in np.linspace(.1, 3.04, 10)][::-1], "pintura_negra", cerrado=False, liso=50); M.tubo([(sx * 1.24, -3.35 + .67 * math.cos(a), .52 + .67 * math.sin(a)) for a in np.linspace(.1, 3.04, 10)], .03, "plastico_negro", 6); M.caja((sx * .85, -4.62, .42), (sx * 1.22, -4.05, .98), "pintura_gris_osc", ch=.03); [M.caja((sx * 1.12, -4.5, z), (sx * 1.27, -4.12, z + .03), "chapa_diamante") for z in (.45, .78)]
    R, zc = 1.13, 2.28; Pf = [(0, -2.52), (.55, -2.47), (.95, -2.34), (R, -2.1), (R, 4.35), (.95, 4.6), (.55, 4.72), (0, 4.77)]; M.torno(Pf, m, 44, c=(0, 0, zc), eje=(0, 1, 0), arista=50, bd=.4); [M.torno([(R, y - .05), (R + .012, y - .045), (R + .012, y + .045), (R, y + .05)], "acero", 44, c=(0, 0, zc), eje=(0, 1, 0)) for y in (-2.0, -.4, 1.2, 2.8, 4.25)]; M.torno([(R + .004, .35), (R + .004, .75)], "pintura_naranja", 44, c=(0, 0, zc), eje=(0, 1, 0)); M.torno([(R + .004, .8), (R + .004, .95)], "pintura_azul", 44, c=(0, 0, zc), eje=(0, 1, 0))
    for y in (-1.6, .6, 2.1, 3.9): M.caja((-.75, y - .07, 1.02), (.75, y + .07, 1.32), "pintura_negra"); [M.viga((sx * .5, y, 1.04), (sx * .95, y, 1.68), .12, .1, "pintura_negra", (0, 1, 0)) for sx in (-1, 1)]
    # pasarela superior, bocas, escalera, tablero de valvulas
    M.caja((-.42, -1.9, zc + R + .02), (.42, 4.2, zc + R + .05), "rejilla"); [M.viga((sx * .42, -1.9, zc + R + .03), (sx * .42, 4.2, zc + R + .03), .04, .06, "pintura_amarilla") for sx in (-1, 1)]; baranda(M, [(.42, -1.9, zc + R + .05), (.42, 4.2, zc + R + .05)], "pintura_amarilla", .9, 1.5, False)
    for y in (-.9, 1.0, 2.9): M.cil((0, y, zc + R), (0, y, zc + R + .16), .26, "acero", 20); M.cil((0, y, zc + R + .16), (0, y, zc + R + .2), .3, "acero", 20); [M.cil((.27 * math.cos(a), y + .27 * math.sin(a), zc + R + .15), (.27 * math.cos(a), y + .27 * math.sin(a), zc + R + .235), .016, "acero_oscuro", 6) for a in np.arange(8) * TAU / 8]; M.tubo([(-.14, y + .4, zc + R), (-.14, y + .4, zc + R + .3), (-.28, y + .4, zc + R + .3)], .03, "acero", 8, codo=.05)
    with M.en((-.5, 4.86, .9), rz=180): gatera(M, 2.5, False, "acero", .4, .1)
    M.caja((-.75, 4.35, .55), (.75, 4.9, 1.35), "aluminio", ch=.015); M.caja((-.68, 4.9, .62), (.68, 4.905, 1.28), "pintura_gris"); [cano(M, [(x, 4.85, .95), (x, 5.02, .95)], .055, "acero", pernos=8) or valvula(M, (x, 4.6, 1.42), .04, (1, 0, 0), (0, 0, 1), "laton") for x in (-.45, 0, .45)]; [manometro(M, (x, 4.905, 1.2), (0, 1, 0), .055) for x in (-.22, .22)]; M.caja((-1.2, 4.72, .5), (1.2, 4.84, .72), "pintura_gris_osc", ch=.02); [M.caja((sx * .85, 4.84, .54), (sx * 1.15, 4.87, .68), "plastico_rojo", ch=.008) for sx in (-1, 1)]; [M.caja((sx * .6, -1.9, .5), (sx * 1.18, .9, 1.0), "pintura_gris" if sx < 0 else "aluminio", ch=.03) for sx in (-1, 1)]; M.cil((-.95, -2.2, .72), (-.95, -2.75, .72), .28, "acero_oscuro", 18); M.tubo([(-.6, -2.62, 1.0), (-1.1, -2.62, 1.1), (-1.1, -2.62, 3.1), (-1.1, -2.5, 3.25)], .06, "hollin", 10, codo=.1)
    [manguera(M, (sx * 1.02, 1.2, .78), .22, 4, .035, "goma", (sx, 0, 0)) for sx in (1,)]
    # avisos
    F = _marco((0, 0, zc), (0, 1, zc), (0, 0, 1))[0]
    with M.en(M=F):
        for a, g in ((180, 90), (0, -90)): M.calco_cil("lox", R + .002, a - 8 * (1 if a else -1), 2.1, .5, g); M.calco_cil("inflamable", R + .002, a - 6 * (1 if a else -1), 3.6, .42, g); M.calco_cil("negro_chorreado_0", R + .002, a - 28 * (1 if a else -1), 1.0, .8, g); M.calco_cil("oxido_chorreado_1", R + .002, a - 25 * (1 if a else -1), 2.9, .7, g); M.calco_cil("velocidad_20", R + .002, a - 5 * (1 if a else -1), -1.2, .3, g); M.calco_cil("polvo_rojo", R + .002, a + 25 * (1 if a else -1), 3.4, .6, g); M.calco_cil("rasponazo_2", R + .002, a + 3 * (1 if a else -1), -.2, .3, g)
    M.calco("no_abrir", (-.2, 4.9055, .75), (0, 1, 0), .09)
    M.col((-1.25, -4.85, 0), (1.25, -2.7, 3.0)); M.col((-1.2, -2.7, 0), (1.2, 4.95, 3.5))
def barrera(M):
    """Defensa de hormigon tipo Jersey de 2,4 m, golpeada, con franja naranja gastada."""
    P = [(-.3, 0), (.3, 0), (.3, .07), (.18, .28), (.1, .82), (-.1, .82), (-.18, .28), (-.3, .07)]; L = 1.2
    M.extru(P, (-L, 0, 0), (L, 0, 0), "hormigon", (0, 0, 1), True, 0, .12, .25); X = [-L + .02, -.55, -.5, .05, .1, .62, .66, L - .02]
    for sg in (-1, 1):
        for i, m in ((0, "pintura_naranja"), (2, "pintura_blanca"), (4, "pintura_naranja"), (6, "pintura_blanca")): a, b = X[i], X[i + 1]; q = lambda x, z: (x, sg * (mezcla(.18, .1, (z - .28) / .54) + .003), z); M.cuad(q(a, .5), q(b, .5), q(b, .7), q(a, .7), m, n=(0, sg, .1), bd=.9)
        [M.caja((x - .11, sg * .3 - .05, -.001), (x + .11, sg * .3 + .001 * sg, .05), "hollin") for x in (-.7, .7)]; M.calco("rasponazo_%d" % (sg + 1), (.3, sg * .165, .36), (0, sg, .15), .22, 3, sep=.004); M.calco("negro_chorreado_0", (-.4, sg * .15, .5), (0, sg, .15), .5, sep=.006); M.calco("oxido_chorreado_1", (.9, sg * .14, .55), (0, sg, .15), .3, sep=.006); M.calco("saltado_1", (-.75, sg * .185, .27), (0, sg, .15), .25, sep=.004)
    [M.tubo([(x, 0, .8), (x, 0, .87), (x + .16, 0, .87), (x + .16, 0, .8)], .012, "oxidado", 6, codo=.03) for x in (-.65, .5)]; [M.tubo([(sx * L, -.05, z), (sx * (L + .06), -.05, z), (sx * (L + .06), .05, z), (sx * L, .05, z)], .009, "oxidado", 5) for sx in (-1, 1) for z in (.25, .6)]; M.col((-L, -.3, 0), (L, .3, .84))
def generador(M):
    """Grupo electrogeno cabinado sobre trailer, 4,2 m, frente -Y (tablero)."""
    m = "pintura_amarilla"; W, D, z0, z1 = 2.0, .72, .62, 2.25
    M.viga((-2.0, -.5, .5), (2.0, -.5, .5), .1, .16, "pintura_negra"); M.viga((-2.0, .5, .5), (2.0, .5, .5), .1, .16, "pintura_negra"); [M.viga((x, -.55, .5), (x, .55, .5), .1, .12, "pintura_negra") for x in (-1.9, -.6, .7, 1.9)]; M.viga((-2.0, -.45, .5), (-3.05, 0, .5), .1, .12, "pintura_negra"); M.viga((-2.0, .45, .5), (-3.05, 0, .5), .1, .12, "pintura_negra"); M.toro((-3.14, 0, .5), .08, .02, "acero", 14, 6); M.barra((-2.75, 0, .02), (-2.75, 0, .75), .035, "acero", 8); M.cil((-2.75, 0, 0), (-2.75, 0, .03), .1, "acero_oscuro", 12)
    with M.gasto(.5): M.caja((-W, -D, z0), (W, D, z1), m, ch=.05); M.caja((-W - .012, -D - .012, z0 - .02), (W + .012, D + .012, z0 + .09), "pintura_gris_osc"); M.caja((-W - .02, -D - .02, z1 - .02), (W + .02, D + .02, z1 + .03), "pintura_gris", ch=.012)
    for sy in (-1, 1):
        y = sy * (D + .006); X = (-1.9, -1.0, -.1, .8) if sy > 0 else (-1.0, -.1, .8)
        for x in X: M.caja((x, y - .006, z0 + .16), (x + .82, y + .006, z1 - .12), m, ch=.004, bd=.6); M.caja((x + .68, y - .01, 1.36), (x + .76, y + sy * .02, 1.5), "acero_oscuro", ch=.005); [M.cil((x + .03, y, z), (x + .03, y, z + .12), .012, "acero", 6) for z in (.95, 1.8)]
        for x in (-1.0, .8): [M.caja((x + .1, y - .002, z0 + .28 + i * .07), (x + .62, y + sy * .022, z0 + .32 + i * .07), "pintura_gris_osc", sin="") for i in range(8)]
    M.caja((-1.92, -D - .02, z0 + .2), (-1.1, -D + .0, z1 - .15), "pintura_gris", ch=.008); M.caja((-1.8, -D - .024, 1.62), (-1.45, -D - .018, 1.9), "pantalla"); [manometro(M, (-1.34 + i * .11, -D - .02, 1.8), r=.042) for i in range(2)]; [M.cil((-1.78 + i * .13, -D - .02, 1.48), (-1.78 + i * .13, -D - .05, 1.48), .022, q, 10) for i, q in enumerate(("led_verde", "plastico_rojo", "plastico_negro", "led_ambar", "plastico_negro"))]; [M.cil((-1.75 + i * .16, -D - .02, 1.1), (-1.75 + i * .16, -D - .09, 1.1), .05, q, 12) for i, q in enumerate(("plastico_rojo", "plastico_azul", "plastico_negro", "plastico_verde"))]; [M.tubo([(-1.75 + i * .16, -D - .08, 1.1), (-1.75 + i * .16, -D - .2, .95), (-1.7 + i * .17, -D - .22, .03), (-1.3 + i * .2, -D - .6 - i * .05, .025), (.4 + i * .3, -D - .9 - i * .08, .025)], .022, "goma", 6, codo=.12) for i in range(3)]
    M.tubo([(1.2, .2, z1), (1.2, .2, z1 + .35), (1.35, .2, z1 + .5)], .06, "hollin", 12, codo=.06); M.cil((1.2, .2, z1 + .02), (1.2, .2, z1 + .25), .13, "oxidado", 14); [M.toro((x, 0, z1 + .06), .06, .014, "acero", 12, 5, eje=(0, 1, 0)) for x in (-1.6, 1.6)]; M.caja((W, -.6, z0 + .2), (W + .02, .6, z1 - .15), "pintura_negra"); [M.caja((W + .01, -.6, z0 + .22 + i * .08), (W + .035, .6, z0 + .26 + i * .08), "pintura_gris") for i in range(16)]
    for sy in (-1, 1): [neumatico(M, (x, sy * .86, .34), .34, .2, (0, sy, 0), llanta="pintura_blanca", n=22) for x in (.05, .78)]; M.loft([[(.42 + x, sy * .74, z), (.42 + x, sy * .99, z)][::sy] for x, z in ((-.85, .55), (-.72, .74), (.72, .74), (.85, .55))], "pintura_negra", cerrado=False, liso=20); M.loft([[(.42 + x, sy * .99, z - .004), (.42 + x, sy * .74, z - .004)][::sy] for x, z in ((-.85, .55), (-.72, .74), (.72, .74), (.85, .55))], "pintura_negra", cerrado=False, liso=20)
    M.calco("alto_voltaje", (-1.2, -D - .021, 1.35), (0, -1, 0), .17); M.calco("cuidado_caliente", (1.62, -D - .013, 1.95), (0, -1, 0), .12); M.numero(12, (1.72, -D - .013, 1.5), (0, -1, 0), .22); M.calco("oxido_chorreado_0", (.3, -D - .014, 1.9), (0, -1, 0), .5); M.calco("negro_chorreado_0", (1.3, D + .014, 1.8), (0, 1, 0), .7); M.calco("oxido_1", (-1.5, D + .014, .85), (0, 1, 0), .35); M.calco("rasponazo_0", (-.5, D + .014, 1.3), (0, 1, 0), .25); M.calco("hollin_0", (1.3, .2, z1 + .031), (0, 0, 1), .8); M.calco("peg_rayo", (-.55, -D - .014, 1.85), (0, -1, 0), .16, 8); M.calco("aceite_2", (.5, -1.1, 0), (0, 0, 1), .7, sep=.004); M.col((-W, -D, 0), (W, D, z1))

def contenedor(M, L=6.06, m="pintura_azul", puertas=True, num=None, viejo=True, W=2.44, H=2.59):
    """Contenedor maritimo a lo largo de X, centrado, apoyado en z=0. Chapa corrugada de verdad en el nivel cercano."""
    a, b = L / 2, W / 2; e = .12
    with M.gasto(.75):
        for sx in (-1, 1):
            for sy in (-1, 1): M.caja((sx * a, sy * b, 0), (sx * (a - e), sy * (b - e), H), m); [M.caja((sx * (a + .004), sy * (b + .004), z), (sx * (a - .178), sy * (b - .162), z + .118), "acero_oscuro") for z in (0, H - .118)]
        for sy in (-1, 1): M.caja((-a + e, sy * b, 0), (a - e, sy * (b - .1), .16), m); M.caja((-a + e, sy * b, H - .1), (a - e, sy * (b - .08), H), m)
        for sx in (-1, 1): M.caja((sx * a, -b + e, 0), (sx * (a - .1), b - e, .16), m); M.caja((sx * a, -b + e, H - .11), (sx * (a - .1), b - e, H), m)
        def corr(n, f, z0, z1):  # onda trapecial
            P = []; k = n * 4 + 1
            for i in range(k): P.append((i / (k - 1), .036 if i % 4 in (1, 2) else 0))
            if M.q: P = [(0, .018), (1, .018)]
            return [[f(t, d, z) for z in (z0, z1)] for t, d in P]
        n = int(L / .28); [M.loft(corr(n, lambda t, d, z: (mezcla(-a + e, a - e, t) * sy, sy * -(b - .012 - d), z), .16, H - .1)[::1], m, cerrado=False, liso=0, bd=.4) for sy in (1, -1)]; M.loft(corr(8, lambda t, d, z: (-(a - .012 - d), mezcla(b - e, -b + e, t), z), .16, H - .11), m, cerrado=False, liso=0, bd=.4)
        M.plano("z", 1, H - .03, -a + .08, -b + .08, a - .08, b - .08, m, 1.5); M.plano("z", -1, .1, -a, -b, a, b, "madera_vieja")
        if puertas:
            for sy in (-1, 1):
                M.caja((a - .06, sy * .01, .17), (a - .012, sy * (b - e - .005), H - .115), m); [M.barra((a + .012, sy * y, .12), (a + .012, sy * y, H - .08), .017, "galvanizado", 6) for y in (.25, .85)]; [M.caja((a - .012, sy * y - .04, z), (a + .035, sy * y + .04, z + .05), "galvanizado") for y in (.25, .85) for z in (.3, 1.0, H - .5)]; M.barra((a + .035, sy * .25, 1.05), (a + .035, sy * .6, 1.02), .011, "galvanizado", 5); [M.cil((a - .02, sy * (b - e), z), (a - .02, sy * (b - e), z + .12), .025, "acero_oscuro", 6) for z in (.35, 1.2, 2.1)]
        else: M.loft(corr(8, lambda t, d, z: (a - .012 - d, mezcla(-b + e, b - e, t), z), .16, H - .11), m, cerrado=False, liso=0, bd=.4)
    num = num or M.rnd.randint(100, 999); [M.numero(num, (sy * -(a - .75), -sy * (b + .001), H - .45), (0, -sy, 0), .22, sep=.004) for sy in (-1, 1)]; M.numero(num, (a + .02, .55, H - .42), (1, 0, 0), .16) if puertas else None
    if viejo: [M.calco("oxido_chorreado_%d" % M.rnd.randint(0, 2), (M.rnd.uniform(-a + .5, a - .5), -sy * (b + .001), H * .72), (0, -sy, 0), 1.0, sep=.004) for sy in (-1, 1) for _ in range(2)]; [M.calco("oxido_%d" % M.rnd.randint(0, 1), (M.rnd.uniform(-a + .5, a - .5), -sy * (b + .001), .45), (0, -sy, 0), .55, sep=.004) for sy in (-1, 1)]; M.calco("rasponazo_1", (M.rnd.uniform(-a + .6, a - .6), -(b + .001), 1.2), (0, -1, 0), .5, 4, sep=.005)
    M.col((-a, -b, 0), (a, b, H))
def carrete(M, p, R=.9, w=.8, lleno=.75, m="goma", rz=0, parado=True):
    """Carrete de cable de madera."""
    with M.en((p[0], p[1], p[2] + (R if parado else w / 2)), rz=rz, rx=90 if parado else 0):
        for sz in (-1, 1): M.torno([(0, sz * w / 2 - .03), (R, sz * w / 2 - .03), (R, sz * w / 2 + .03), (0, sz * w / 2 + .03)], "madera_vieja", 20, arista=20); M.torno([(R + .004, sz * w / 2 - .02), (R + .004, sz * w / 2 + .02)], "oxidado", 20) if R > .6 else None; [M.cil((R * .3 * math.cos(a), R * .3 * math.sin(a), sz * (w / 2 + .03)), (R * .3 * math.cos(a), R * .3 * math.sin(a), sz * (w / 2 + .05)), .025, "oxidado", 6) for a in np.arange(4) * TAU / 4]
        r = R * lleno; k = min(5, max(3, int(w / .11))); M.torno([(r + .025 * (i % 2), -w / 2 + .03 + (w - .06) * i / (2 * k)) for i in range(2 * k + 1)], m, 16, arista=70, bd=0); M.torno([(.06, w / 2 + .031), (.0, w / 2 + .032)], "hollin", 10)
    M.col((p[0] - R, p[1] - max(w / 2, R * .5), p[2]), (p[0] + R, p[1] + max(w / 2, R * .5), p[2] + 2 * R)) if parado else None
def tijera(M, alto=6.0, m="pintura_naranja"):
    """Plataforma elevadora de tijera, 2,5 x 1,2 m."""
    [neumatico(M, (sx * .9, sy * .52, .2), .2, .16, (0, sy, 0), llanta="pintura_blanca", n=18) for sx in (-1, 1) for sy in (-1, 1)]; M.caja((-1.2, -.42, .16), (1.2, .42, .62), m, ch=.03, bd=.7); M.caja((-.8, -.6, .3), (.8, .6, .58), "pintura_gris_osc", ch=.03); n = max(3, int((alto - 1) / 1.1)); h = (alto - .72) / n
    for i in range(n):
        z = .66 + i * h
        for sy in (-1, 1): a, b = (-1, 1) if i % 2 else (1, -1); M.viga((a * 1.05, sy * .36, z), (b * 1.05, sy * .36, z + h), .05, .1, m, None, False); M.viga((b * 1.05, sy * .3, z), (a * 1.05, sy * .3, z + h), .05, .1, m, None, False)
        [M.barra((x, -.38, z), (x, .38, z), .03, "acero", 6) for x in (-1.05, 0, 1.05)]
    M.caja((-1.25, -.58, alto - .08), (1.25, .58, alto), "chapa_diamante"); baranda(M, [(-1.22, -.56, alto), (1.22, -.56, alto), (1.22, .56, alto), (-1.22, .56, alto), (-1.22, -.56, alto)], m, 1.1, 1.2); M.caja((.95, -.66, alto + .75), (1.15, -.5, alto + 1.05), "pintura_gris_osc", ch=.02); M.calco("precaucion", (0, -.601, .44), (0, -1, 0), .16); M.numero(3, (-1.0, -.4215, .4), (0, -1, 0), .2); M.col((-1.25, -.6, 0), (1.25, .6, .7)); M.col((-1.25, -.58, alto - .1), (1.25, .58, alto))
def torre_escalera(M, w, l, z0, z1, tramo=3.75, ancho=1.1, m="pintura_gris_osc", mb=MOVIL, n=20, col=True, descanso=None, primera=0):
    """Escalera en U dentro de un rectangulo w (X) x l (Y) centrado: tramos paralelos a Y con descansos en las puntas. Liviana, con
    colisionador por escalon. Devuelve la altura de cada descanso."""
    k = round((z1 - z0) / tramo); h = tramo / n; d = descanso or (l - 0.0) * .19; L = l - 2 * d; hu = L / n; Z = []
    for i in range(k):
        sx = 1 if (i + primera) % 2 == 0 else -1; z = z0 + i * tramo; x0, x1 = sorted((sx * .04, sx * (.04 + ancho))); sy = 1 if (i + primera) % 2 == 0 else -1; ya, yb = -sy * L / 2, sy * L / 2
        for j in range(n):
            y = ya + sy * j * hu; zz = z + (j + 1) * h; a, b = sorted((y - sy * .02, y + sy * hu))
            if M.q < 2: M.caja((x0, a, zz - .03), (x1, b, zz), "chapa_diamante", sin="xX" + ("z" if M.q else "") + ("Y" if sy > 0 else "y"), bd=.8)
            if col: M.col((x0, a, zz - .3), (x1, b, zz))
        for x in (x0, x1): M.viga((x, ya, z + .04), (x, yb, z + tramo - .04), .03, .24, m, None, False)
        if M.q == 2: M.cuad((x0, ya, z), (x1, ya, z), (x1, yb, z + tramo), (x0, yb, z + tramo), m, n=(0, 0, 1), doble=True)
        xr = sx * (.04 + ancho); [M.barra((x, ya, z + q), (x, yb, z + tramo + q), .02, mb, 5) for x in (xr, sx * .05) for q in ((1.0, .55) if x == xr else (1.0,))]; [M.barra((x, mezcla(ya, yb, t), z + tramo * t), (x, mezcla(ya, yb, t), z + tramo * t + 1.0), .02, mb, 5) for x in (xr,) for t in (0, .33, .66, 1)]
        zz = z + tramo; ye = sy * l / 2; a, b = sorted((yb, ye)); M.caja((-ancho - .04, a, zz - .06), (ancho + .04, b, zz), "chapa_diamante"); M.col((-ancho - .04, a, zz - .2), (ancho + .04, b, zz)); e = ancho + .04; [M.tubo([(-e, yb, zz + q), (-e, ye, zz + q), (e, ye, zz + q), (e, yb, zz + q)], .02, mb, 4, tapas=False) for q in (1.0, .5)]; [M.barra((x, y, zz), (x, y, zz + 1.0), .02, mb, 4) for x, y in ((-e, yb), (-e, ye), (0, ye), (e, ye), (e, yb))]; Z.append(zz)
    return Z

# ================================================================= alrededores de la plataforma: tanques, torre de agua, farola, valla
def calco_esf(M, n, c, R, az, el, alto, giro=0, ancho=None, sep=None):
    """Calcomania adaptada a una esfera de centro c: az y el en grados; 'arriba' = hacia el polo."""
    if not M.on: return
    u0, v0, u1, v1, r = B._calco_uv(n); w = ancho or alto * r; e = sep if sep is not None else max(.002, R * .0022); nu, nv = max(2, math.ceil(w / R / .07)), max(2, math.ceil(alto / R / .07)); C, S = math.cos(giro * RAD), math.sin(giro * RAD); a0, e0 = az * RAD, el * RAD
    k = np.array((math.cos(e0) * math.cos(a0), math.cos(e0) * math.sin(a0), math.sin(e0))); x = np.array((-math.sin(a0), math.cos(a0), 0)); y = np.cross(k, x); P, N, U = [], [], []; c = np.asarray(c, float)
    def f(a, b): p, q = (a - .5) * w, (b - .5) * alto; X, Y = p * C - q * S, p * S + q * C; d = math.hypot(X, Y); t = d / R; v = k * math.cos(t) + ((x * X + y * Y) / d * math.sin(t) if d > 1e-9 else 0); return v
    for j in range(nv):
        for i in range(nu): g = [(i / nu, j / nv), ((i + 1) / nu, j / nv), ((i + 1) / nu, (j + 1) / nv), (i / nu, (j + 1) / nv)]; V = [f(*q) for q in g]; P.append([c + v * (R + e) for v in V]); N.append(V); U.append([(u0 + (u1 - u0) * a, v0 + (v1 - v0) * b) for a, b in g])
    M._addc(np.array(P), np.array(N), np.array(U))
def pararrayo_chico(M, p, h=1.6): M.barra(p, np.asarray(p, float) + (0, 0, h), .012, "cobre", 5); M.cil(p, np.asarray(p, float) + (0, 0, .12), .035, "acero", 8)
def tanque_horizontal(M):
    """Tanque criogenico de 4 x 20 m sobre cunas, a lo largo de X; tablero de valvulas en la punta -X y baranda arriba."""
    R, zc, L = 2.0, 3.35, 7.9; m = "pintura_blanca"; el = [(R * math.cos(a), L + 1.98 * .0 + (10 - L) * math.sin(a)) for a in np.linspace(0, math.pi / 2, 9)]; P = [(r, -x) for r, x in el[::-1]] + [(R, -4.1), (R, 0), (R, 4.1)] + el
    M.plano("z", 1, .25, -10.6, -2.9, 10.6, 2.9, "hormigon", 1.2); [M.plano(e, s_, s_ * c, a0, -.3, a1, .25, "hormigon", 2.4) for e, c, a0, a1 in (("x", 10.6, -2.9, 2.9), ("y", 2.9, -10.6, 10.6)) for s_ in (-1, 1)]; M.col((-10.6, -2.9, -.3), (10.6, 2.9, .25)); [mancha(M, (x, y, .25), t, e, sep=.004) for t, x, y, e in (("oxido", -5.5, -2.2, 1.2), ("humedad", 3, 2.0, 2.2), ("aceite", -8.6, -1.6, 1.0), ("humedad", -9, 1.6, 1.8), ("oxido", 5.9, 2.1, 1.1))]
    M.torno(P, m, 56, c=(0, 0, zc), eje=(1, 0, 0), arista=50, bd=.35)
    for x in (-7.9, -4.1, 0, 4.1, 7.9): M.torno([(R, x - .05), (R + .012, x - .035), (R + .012, x + .035), (R, x + .05)], "acero_estructura" if abs(x) > 5 else m, 56, c=(0, 0, zc), eje=(1, 0, 0), arista=20)
    M.torno([(R + .005, -6.9), (R + .005, -6.3)], "pintura_azul", 56, c=(0, 0, zc), eje=(1, 0, 0)); M.torno([(R + .005, -6.22), (R + .005, -6.06)], "pintura_naranja", 56, c=(0, 0, zc), eje=(1, 0, 0)); a0 = 20; M.torno([(R + .006, 1.0), (R + .006, 3.0)], "pintura_vieja", 14, ang=(-62, -14), c=(0, 0, zc), eje=(1, 0, 0)); M.torno([(R + .006, -3.2), (R + .006, -1.9)], "pintura_gris", 10, ang=(150, 186), c=(0, 0, zc), eje=(1, 0, 0))
    for x in (-5.6, 5.6):  # cunas: hormigon, chapa y pernos
        c = [(-1.95, .25), (1.95, .25), (1.85, 1.1)] + [(1.0 * (R + .06) * math.sin(a), zc - (R + .06) * math.cos(a)) for a in np.linspace(1.0, -1.0, 13)] + [(-1.85, 1.1)]; M.extru([(y, z) for y, z in c], (x - .32, 0, 0), (x + .32, 0, 0), "hormigon", (0, 0, 1), bd=.4); M.torno([(R + .055, x - .42), (R + .055, x + .42)], "oxidado", 18, ang=(-90 - 58, -90 + 58), c=(0, 0, zc), eje=(1, 0, 0)); [M.caja((x - .4, y - .2, .25), (x + .4, y + .2, .29), "oxidado") for y in (-1.6, 1.6)]; [M.cil((x + a * .33, y, .29), (x + a * .33, y, .38), .025, "acero_oscuro", 6) for a in (-1, 1) for y in (-1.6, 1.6)]; M.calco("negro_chorreado_0", (x, -1.905, .95), (0, -1, .1), .7, sep=.012); M.col((x - .4, -1.95, 0), (x + .4, 1.95, 2.0))
    M.col((-9.9, -1.5, 1.5), (9.9, 1.5, zc + 1.9)); M.col((-8, -2.0, 2.4), (8, 2.0, 4.4))
    # pasarela, bocas de hombre, venteos
    zt = zc + R; M.caja((-7.2, -.55, zt + .1), (7.4, .55, zt + .14), "rejilla"); [M.viga((-7.2, y, zt + .1), (7.4, y, zt + .1), .05, .1, MOVIL) for y in (-.55, .55)]; [M.caja((x - .04, -.5, zt - .1), (x + .04, .5, zt + .08), "acero_oscuro") for x in (-6.5, -3.2, 0, 3.2, 6.5)]; baranda(M, [(-7.2, -.55, zt + .14), (-7.2, .55, zt + .14), (7.4, .55, zt + .14), (7.4, -.0, zt + .14)]); baranda(M, [(-7.2, -.55, zt + .14), (6.4, -.55, zt + .14)]); M.col((-7.2, -.55, zt), (7.4, .55, zt + .14))
    for x in (-2.0, 3.4): M.cil((x, 0, zt - .1), (x, 0, zt + .38), .33, m, 24); M.cil((x, 0, zt + .38), (x, 0, zt + .46), .42, "acero", 24); M.cil((x, 0, zt + .46), (x, 0, zt + .52), .42, "acero", 24); [M.cil((x + .37 * math.cos(a), .37 * math.sin(a), zt + .34), (x + .37 * math.cos(a), .37 * math.sin(a), zt + .58), .018, "acero_oscuro", 6) for a in np.arange(12) * TAU / 12]
    for x, h, r in ((.4, 2.2, .055), (1.1, 1.7, .04), (1.7, 2.6, .07)): cano(M, [(x, 0, zt - .05), (x, 0, zt + h), (x, .3 if r < .06 else -.4, zt + h + .25)], r, "inox_usado", bridas=[(0, .4)]); valvula(M, (x, 0, zt + .72), r, (0, 0, 1), (1, 0, 0), "inox_usado", volante=r < .06) if r > .045 else None
    with M.en((7.62, 0, .25), rz=90): gatera(M, zt - .1, True)
    # punta de valvulas (-X): multiple, reguladores, indicadores y salida
    xf = -9.55; [M.viga((xf - .5, y, .25), (xf - .5, y, 2.6), .08, .08, "galvanizado") for y in (-1.3, 1.3)]; M.viga((xf - .5, -1.3, 2.3), (xf - .5, 1.3, 2.3), .08, .08, "galvanizado"); M.viga((xf - .5, -1.3, 1.1), (xf - .5, 1.3, 1.1), .08, .08, "galvanizado"); M.caja((xf - .56, -.65, 1.35), (xf - .5, .65, 2.2), "pintura_blanca", bd=.5); [manometro(M, (xf - .56, y, 1.95), (-1, 0, 0), .085) for y in (-.4, 0, .4)]; M.calco("placa_tanque", (xf - .561, .3, 1.6), (-1, 0, 0), .2); M.calco("no_abrir", (xf - .561, -.3, 1.6), (-1, 0, 0), .12)
    for i, (y, r, z) in enumerate(((-1.0, .11, .8), (-.45, .08, .75), (.45, .08, .7), (1.0, .13, .85))): mm = "inox_usado" if i != 1 else "cobre"; cano(M, [(-8.75, y, 2.0), (-8.75, y, z), (xf - .95, y, z)], r, mm, bridas=[(1, .75)], pernos=8 if r > .1 else 0); valvula(M, (xf - .3, y, z), r, (1, 0, 0), (0, 0, 1), "inox_usado" if i % 2 else "pintura_azul", "pintura_roja" if i != 2 else "pintura_verde"); M.caja((xf - .35 - .06, y - .05, .25), (xf - .35 + .06, y + .05, z - r), "acero_oscuro")
    cano(M, [(xf - .95, 1.0, .85), (xf - .95, 2.4, .85), (xf - .95, 2.4, .5), (9.9, 2.4, .5)], .13, "inox_usado", bridas=[(2, q) for q in (.2, .4, .6, .8)]); M.eng("salida", (9.95, 2.4, .5), (1, 0, 0), .26); [M.caja((x - .06, 2.3, .25), (x + .06, 2.5, .37), "oxidado") for x in (-7, -3, 1, 5, 9)]; M.torno([(.15, 0), (.17, .02), (.17, .7), (.15, .72)], "cinta_plata", 14, c=(-4.2, 2.4, .5), eje=(1, 0, 0))
    M.tubo([(-8.2, -1.72, 2.6), (-8.2, -2.15, 2.6), (-8.2, -2.15, .25)], .03, "galvanizado", 7, codo=.1); M.tubo([(-3.4, -2.03, 2.0), (-3.4, -2.12, 2.0), (-3.4, -2.12, 4.6), (-3.4, -1.75, 4.6)], .025, "inox_usado", 8, codo=.05); M.caja((-3.5, -2.18, 2.1), (-3.3, -2.08, 4.45), "aluminio"); M.caja((-3.46, -2.184, 2.2), (-3.34, -2.18, 4.35), "plastico_blanco"); M.caja((-3.46, -2.186, 2.2), (-3.34, -2.183, 3.5), "plastico_rojo")
    # vaporizadores de aletas al costado
    for k in range(4):
        x = 2.2 + k * .55; M.cil((x, -2.45, .6), (x, -2.45, 2.7), .05, "aluminio", 8); [M.viga((x, -2.45, .7), (x, -2.45, 2.6), .012, .42, "aluminio", (math.cos(a), math.sin(a), 0), False) for a in np.arange(4) * math.pi / 4]
        if k < 3: M.tubo([(x, -2.45, 2.7 if k % 2 == 0 else .6), (x, -2.45, 2.85 if k % 2 == 0 else .45), (x + .55, -2.45, 2.85 if k % 2 == 0 else .45), (x + .55, -2.45, 2.7 if k % 2 == 0 else .6)], .03, "cobre", 8, codo=.1)
    [M.viga((x, -2.45, .25), (x, -2.45, .62), .06, .06, "galvanizado") for x in (2.2, 3.85)]; M.col((1.95, -2.7, .25), (4.1, -2.2, 2.8))
    F = _marco((0, 0, zc), (1, 0, zc), (0, 0, 1))[0]
    with M.en(M=F):  # local: X=+Y mundo, Y=arriba, Z=+X mundo
        for a, g in ((180, 90), (0, -90)): M.calco_cil("lox", R + .003, a, -1.0 * (1 if a else 1), 1.15, g); s_ = 1 if a else -1; M.calco_cil("negro_chorreado_0", R + .003, a - 38 * s_, 3.0, 1.6, g); M.calco_cil("oxido_chorreado_0", R + .003, a - 30 * s_, -5.6, 1.6, g); M.calco_cil("oxido_chorreado_2", R + .003, a - 32 * s_, 5.4, 1.5, g); M.calco_cil("negro_chorreado_1", R + .003, a - 40 * s_, .4, 1.8, g); M.calco_cil("no_tocar", R + .003, a + 12 * s_, 6.6, .3, g); M.calco_cil("alta_presion", R + .003, a + 14 * s_, -7.4, .35, g); M.calco_cil("serie_3", R + .003, a + 16 * s_, 3.8, .22, g); M.calco_cil("rasponazo_0", R + .003, a + 22 * s_, 1.2, .5, g)
    M.viga((-10.3, -2.6, .25), (-10.3, -2.6, 2.4), .06, .06, "galvanizado"); M.caja((-10.36, -3.1, 1.75), (-10.33, -2.1, 2.35), "pintura_blanca", bd=.6); M.calco("prohibido_fumar", (-10.361, -2.6, 2.05), (-1, 0, 0), .33); M.calco("oxido_chorreado_0", (-10.3605, -2.86, 2.2), (-1, 0, 0), .3); pararrayo_chico(M, (7.3, -.5, zt + 1.2), 1.4); reflector(M, (-7.25, -.3, zt + 1.35), (-1, 0, -.7), .34)

def esfera_propelente(M):
    """Esfera de 20 m de diametro sobre doce patas, con escalera que la rodea, plataforma arriba y tuberias."""
    R, zc, m = 10.0, 13.2, "pintura_blanca"; c = (0, 0, zc); n = 12
    M.torno([(12.6, -.4), (12.6, .12), (0, .12)], "hormigon", 48, arista=20); M.torno([(13.9, -.4), (13.9, .9), (13.6, .9), (13.6, .05), (12.6, .05)], "hormigon", 48, arista=20, bd=.5)
    M.esfera(c, R, m, 72); [M.toro(c, R + .0, .022, m, 72, 4, eje=e) for e in ((1, 0, 0), (0, 1, 0), (1, 1, 0), (1, -1, 0))]; [M.toro((0, 0, zc + h), math.sqrt(R * R - h * h), .022, m, 72, 4) for h in (-5.2, 5.2)]; M.toro((0, 0, zc), R + .0, .05, m, 72, 5)
    # chapas repintadas de otro tono
    for a0, a1, t0, t1, mm in ((200, 224, 62, 84, "pintura_vieja"), (292, 316, 96, 118, "pintura_gris"), (20, 38, 78, 98, "pintura_vieja")): M.torno([((R + .014) * math.sin(t * RAD), zc - (R + .014) * math.cos(t * RAD)) for t in np.linspace(t0, t1, 8)], mm, 9, ang=(a0, a1), arista=60)
    # patas, zapatas, riostras
    for i in range(n):
        a = TAU * (i + .5) / n; x, y = math.cos(a), math.sin(a); q = lambda r, z: (r * x, r * y, z); M.cil(q(9.72, .5), q(9.72, zc + .3), .46, m, 20, tapas="1", cortes=[.14, .4, .62, .8]); M.cil(q(9.72, zc + .3), q(9.72, zc + .55), .46, m, 20, r1=.25); M.cil(q(9.72, .12), q(9.72, .62), .74, "hormigon", 16); M.cil(q(9.72, .62), q(9.72, .67), .66, "oxidado", 16); M.cil(q(9.72, .67), q(9.72, 1.15 + .3 * M.rnd.random()), .463, "oxidado", 20, tapas=""); [M.cil(np.array(q(9.72, .66)) + (.56 * math.cos(b), .56 * math.sin(b), 0), np.array(q(9.72, .78)) + (.56 * math.cos(b), .56 * math.sin(b), 0), .035, "acero_oscuro", 6) for b in np.arange(6) * TAU / 6] if M.q == 0 else None
        b = TAU * (i + 1.5) / n; q2 = lambda r, z: (r * math.cos(b), r * math.sin(b), z); M.barra(q(9.72, 1.6), q2(9.72, 10.6), .055, "acero_estructura", 6); M.barra(q2(9.72, 1.6), q(9.72, 10.6), .055, "acero_estructura", 6); mm = (np.array(q(9.72, 6.1)) + q2(9.72, 6.1)) / 2; M.cil(mm - np.array((x, y, 0)) * .05, mm + np.array((x, y, 0)) * .05, .22, "acero_estructura", 12)
        M.col(np.array(q(9.72, 0)) - (.46, .46, 0), np.array(q(9.72, zc)) + (.46, .46, 0))
        with M.en(q(9.72, 0)): M.calco_cil("oxido_chorreado_%d" % (i % 3), .463, math.degrees(a), 2.4, 1.6); (M.calco_cil("rayas_ancho", .464, math.degrees(a), 1.75, .3, 0, 1.2) if i % 3 == 0 else None)
    M.col((-6, -6, 7.2), (6, 6, zc + 8)); M.col((-8.6, -8.6 * .5, zc - 4), (8.6, 8.6 * .5, zc + 4)); M.col((-4.3, -8.6, zc - 4), (4.3, 8.6, zc + 4))
    # escalera helicoidal
    z, f, a, PT = .12, None, -62 * RAD, []; esc = []
    r = R + 1.25
    while z < zc - .01: PT.append((a, r, z)); z += .2; a += .29 / r
    ph = 0.0; rr = R + 1.25
    while ph < 76 * RAD:
        d = .2 / (R * math.cos(ph)); rad = .2 * math.tan(ph); t = math.sqrt(max(.0, .29 ** 2 - rad ** 2)); 
        if rad > .27: d = .27 / (R * math.sin(ph)); t = .08
        k = min(1, ph / (18 * RAD)); r = (R + mezcla(1.25, 1.1, k)) * math.cos(ph); z = zc + (R + mezcla(0, .25, k)) * math.sin(ph); PT.append((a, r, z)); a += t / max(r, .5); ph += d
    P = np.array([(r * math.cos(a), r * math.sin(a), z) for a, r, z in PT]); T = np.gradient(P, axis=0); T[:, 2] = 0; T = _uu(T); Lt = np.stack([T[:, 1], -T[:, 0], 0 * T[:, 0]], 1); w = .5; E0, E1 = P - Lt * w, P + Lt * w; paso = (1, 2, 5)[M.q]
    for i in range(0, len(P), paso): F = np.eye(4); F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = Lt[i] * -1, -T[i] * 1, (0, 0, 1), P[i]; F[:3, 1] = np.cross(F[:3, 2], F[:3, 0]); _huella(M, F, w, .155 * min(paso, 2)); (M.col(P[i] - (.42, .42, .2), P[i] + (.42, .42, 0)) if M.q == 0 else None)
    g = (6, 8, 16)[M.q]; S = lambda E, dz: [E[i] + (0, 0, dz) for i in list(range(0, len(E), g)) + [len(E) - 1]]
    for E in (E0, E1): M.tubo(S(E, -.12), .055, "acero_estructura", 5, bd=.4); [M.tubo(S(E, h), .024, MOVIL, 5, bd=.6) for h in (1.0, .5)]; [M.barra(E[i], E[i] + (0, 0, 1.0), .02, MOVIL, 5) for i in range(0, len(E), 6 if M.q == 0 else 14)]
    for i in range(8, len(P), 14):  # mensulas a la esfera o a las patas
        p = P[i]; d = np.array((*_u(p[:2]), 0)); (M.barra(E0[i] - (0, 0, .15), np.array(c) + _u(p - c + np.array((0, 0, -.8))) * (R - .05), .04, "acero_estructura", 5) if p[2] > zc - 3 else None)
    for z in (3.3, 6.6, 9.9): i = int((z - .12) / .2); p = P[i]; b = math.atan2(p[1], p[0]); k = round(b / (TAU / n) - .5); q = np.array((9.72 * math.cos(TAU * (k + .5) / n), 9.72 * math.sin(TAU * (k + .5) / n), z - .3)); M.viga(q, p - (0, 0, .15), .1, .12, "acero_estructura"); j = min(len(P) - 1, i + 8); M.viga(q, P[j] - (0, 0, .15), .1, .12, "acero_estructura")
    # plataforma de arriba y venteos
    zt = zc + R; pe = P[-1]; M.cil((0, 0, zt + .32), (0, 0, zt + .38), 2.6, "chapa_diamante", 24); M.toro((0, 0, zt + .3), 2.6, .06, MOVIL, 24, 5); [M.barra((2.4 * math.cos(q), 2.4 * math.sin(q), zt + .32), (2.3 * math.cos(q), 2.3 * math.sin(q), zt - .3), .05, "acero_estructura", 6) for q in np.arange(8) * TAU / 8]; ae = math.degrees(math.atan2(pe[1], pe[0])); B_ = [(2.55 * math.cos(q * RAD), 2.55 * math.sin(q * RAD), zt + .38) for q in np.linspace(ae + 16, ae + 344, 17)]; baranda(M, B_, MOVIL, 1.1, 1.6); M.col((-2.2, -2.2, zt), (2.2, 2.2, zt + .38))
    M.cil((0, 0, zt + .1), (0, 0, zt + 1.0), .45, m, 20); M.cil((0, 0, zt + 1.0), (0, 0, zt + 1.1), .6, "acero", 20); M.cil((0, 0, zt + 1.1), (0, 0, zt + 1.2), .6, "acero", 20); [M.cil((.53 * math.cos(q), .53 * math.sin(q), zt + .95), (.53 * math.cos(q), .53 * math.sin(q), zt + 1.28), .025, "acero_oscuro", 6) for q in np.arange(12) * TAU / 12]
    for q, h, r in ((1.0, 3.6, .12), (2.4, 2.6, .08), (4.0, 2.2, .1)): x, y = 1.35 * math.cos(q), 1.35 * math.sin(q); cano(M, [(x, y, zt + .1), (x, y, zt + h), (x * 1.5, y * 1.5, zt + h + .3)], r, "inox_usado", bridas=[(0, .35)], pernos=8); valvula(M, (x, y, zt + .95), r, (0, 0, 1), (math.cos(q), math.sin(q), 0), "pintura_azul")
    pararrayo_chico(M, (0, 0, zt + 1.2), 3.2); reflector(M, (*(np.array(B_[8][:2]) * 1.0), zt + 1.7), (B_[8][0], B_[8][1], -3.2), .5); reflector(M, (*(np.array(B_[2][:2]) * 1.0), zt + 1.7), (B_[2][0], B_[2][1], -3.2), .5)
    # fondo: salida con valvulas y tren de caneria hacia -Y
    zb = zc - R; M.cil((0, 0, zb + .3), (0, 0, zb - .5), .55, m, 20); cano(M, [(0, 0, zb - .4), (0, 0, 1.35), (0, -14.6, 1.35)], .32, "inox_usado", 1.0, 18, bridas=[(1, .3), (1, .62), (1, .86)], pernos=12); valvula(M, (0, -2.6, 1.35), .32, (0, 1, 0), (0, 0, 1), "pintura_azul", volante=False, largo=1.6); valvula(M, (0, -6.4, 1.35), .32, (0, 1, 0), (0, 0, 1), "inox_usado", "pintura_roja", largo=1.5); M.eng("salida", (0, -14.65, 1.35), (0, -1, 0), .64); cano(M, [(.4, .1, zb - .1), (.95, .1, 1.0), (.95, -14.6, 1.0)], .11, "cobre", .3, 12, bridas=[(1, .4), (1, .8)]); valvula(M, (.95, -5.2, 1.0), .11, (0, 1, 0), (0, 0, 1), "laton"); cano(M, [(-.4, 0, zb - .1), (-1.0, 0, 1.0), (-1.0, -14.6, 1.0)], .16, "pintura_gris", .4, 12, bridas=[(1, .5)]); valvula(M, (-1.0, -8.0, 1.0), .16, (0, 1, 0), (0, 0, 1), "pintura_gris", "pintura_amarilla")
    for y in (-4.6, -8.6, -12.2): M.caja((-1.4, y - .1, .1), (1.4, y + .1, .22), "acero_estructura"); [M.caja((x - .07, y - .07, .1), (x + .07, y + .07, 1.0 if abs(x) < .5 else .84), "acero_estructura") for x in (-1.0, 0, .95)]
    M.col((-1.3, -14.6, 0), (1.2, 1, 1.7))
    with M.en((4.2, -11.5, .12), rz=20): tablero(M, .9, 1.9, .4, cartel="inflamable"); M.col((-.45, -.4, 0), (.45, 0, 1.9))
    with M.en((-4.4, -12.0, .12), rz=0): M.viga((0, 0, 0), (0, 0, 2.3), .07, .07, "galvanizado"); M.caja((-.6, -.05, 1.5), (.6, -.02, 2.4), "pintura_blanca"); M.calco("prohibido_fumar", (0, -.051, 2.15), (0, -1, 0), .28); M.calco("casco_obligatorio", (0, -.051, 1.75), (0, -1, 0), .3)
    # letras y chorreaduras
    for az in (-90, 118, 200): calco_esf(M, "lh2", c, R, az, 12, 4.2)
    for i, (az, el, al) in enumerate(((-128, 38, 7), (-60, 46, 6), (-20, 40, 7), (35, 42, 6), (92, 38, 8), (135, 44, 6), (205, 40, 7))): calco_esf(M, "negro_chorreado_%d" % (i % 2), c, R, az, el - 14, al)
    for i in range(8): calco_esf(M, "oxido_chorreado_%d" % (i % 3), c, R, 15 + i * 45 + 7, -4, 3.0)
    [calco_esf(M, "humedad_%d" % (i % 2), c, R, az, el, 5) for i, (az, el) in enumerate(((-100, -34), (20, -38), (140, -32), (-75, 62)))]; calco_esf(M, "inflamable", c, R, -58, 8, 1.6); [mancha(M, (x, y, .12), t, e, sep=.008) for t, x, y, e in (("oxido", 0, -3.2, 1.6), ("humedad", -3, 2, 5), ("humedad", 5, 4, 4), ("aceite", 1.4, -6, 1.2))]
def _huella(M, F, w, d):
    """Escalon rectangular en un marco propio."""
    with M.en(M=F): M.caja((-w, -d, -.035), (w, d, 0), "chapa_diamante", bd=.8)

def torre_agua(M):
    """Torre de agua de 45 m para el diluvio: tanque de 13 m sobre ocho patas arriostradas, bajada central y valvulas abajo."""
    m, n = "pintura_blanca", 8; zt0, Rt, ztop = 30.5, 6.5, 41.0; rp = lambda z: mezcla(9.2, 6.35, min(1, z / zt0))
    M.torno([(11.4, -.5), (11.4, .15), (0, .15)], "hormigon", 40, arista=20); M.col((-8, -8, -.5), (8, 8, .15)); M.col((-11.2, -4.5, -.5), (11.2, 4.5, .15)); M.col((-4.5, -11.2, -.5), (4.5, 11.2, .15))
    # tanque: fondo eliptico, cuerpo, techo conico
    fondo = [(Rt * math.sin(t), zt0 - 3.4 * math.cos(t)) for t in np.linspace(.13, math.pi / 2, 9)]; M.torno([(.85, zt0 - 3.4)] + fondo + [(Rt, ztop - 1.0)], m, 56, arista=45, bd=.4); M.torno([(Rt, ztop - 1.0), (Rt + .35, ztop - .95), (Rt + .35, ztop - .8), (Rt * .98, ztop - .7), (Rt * .5, ztop + .75), (.7, ztop + 1.5), (.7, ztop + 1.9), (0, ztop + 2.1)], m, 56, arista=25); [M.torno([(Rt, z - .05), (Rt + .025, z - .03), (Rt + .025, z + .03), (Rt, z + .05)], m, 56) for z in (zt0, zt0 + 2.6, zt0 + 5.2, zt0 + 7.8)]; M.torno([(Rt + .012, zt0 + 5.4), (Rt + .012, zt0 + 7.0)], "epoxi_azul", 56); M.torno([(Rt + .012, zt0 + 7.1), (Rt + .012, zt0 + 7.5)], "pintura_naranja", 56); M.torno([(Rt + .014, zt0 + 2.8), (Rt + .014, zt0 + 5.0)], "pintura_vieja", 8, ang=(196, 226)); M.torno([(Rt + .014, zt0 + .3), (Rt + .014, zt0 + 2.4)], "pintura_gris", 8, ang=(302, 328))
    # patas y riostras
    Z = [.6, 10.4, 20.4, zt0 + .3]
    for i in range(n):
        a, b = TAU * (i + .5) / n, TAU * (i + 1.5) / n; q = lambda z, t: (rp(z) * math.cos(t), rp(z) * math.sin(t), z); M.cil(q(.6, a), q(zt0 + .4, a), .42, m, 16, tapas="", cortes=[.06, .3, .75, .93]); M.cil((*q(0, a)[:2], .1), (*q(0, a)[:2], .75), .95, "hormigon", 14); M.cil((*q(.3, a)[:2], .75), (*q(.3, a)[:2], .82), .75, "oxidado", 14); M.cil(q(.8, a), q(1.5 + .4 * M.rnd.random(), a), .426, "oxidado", 16, tapas=""); M.cil(q(zt0 + .4, a), q(zt0 + 1.9, a), .42, m, 16, r1=.2)
        for k in range(3):
            if k: M.vigaI(q(Z[k], a), q(Z[k], b), .4, .3, m); M.cil(np.array(q(Z[k], a)) - (0, 0, .35), np.array(q(Z[k], a)) + (0, 0, .35), .47, m, 14)
            z0, z1 = Z[k] + .4, Z[k + 1] - .4; M.barra(q(z0, a), q(z1, b), .045, "acero", 6); M.barra(q(z0, b), q(z1, a), .045, "acero", 6); c = (np.array(q((z0 + z1) / 2, a)) + q((z0 + z1) / 2, b)) / 2; d = np.array((*_u(c[:2]), 0)); M.cil(c - d * .04, c + d * .04, .2, "acero_oscuro", 10)
        x, y, _ = q(0, a); M.col((x - .5, y - .5, 0), (x + .5, y + .5, 12)); M.numero(i + 1, np.array(q(2.6, a)) + np.array((math.cos(a), math.sin(a), 0)) * .432, (math.cos(a), math.sin(a), 0), .4) if i % 2 == 0 else None
        with M.en((*q(6, a)[:2], 6.0)): M.calco_cil("oxido_chorreado_%d" % (i % 3), .455, math.degrees(a), 2.0, 2.0)
    # bajada central, valvulas y salida hacia -Y
    M.torno([(1.25, .15), (1.25, .5), (.95, .55), (.95, 2.6), (.85, 3.2), (.85, zt0 - 3.3)], m, 28, arista=30); [M.torno([(.85, z - .08), (1.02, z - .08), (1.02, z + .08), (.85, z + .08)], "acero_estructura", 28, arista=20) for z in (5, 12, 19, 25)]; M.torno([(.856, 9), (.856, 11.5)], "oxidado", 14, ang=(200, 330)); M.col((-1, -1, 0), (1, 1, zt0)); [M.barra((.9 * math.cos(a), .9 * math.sin(a), 10.4), (rp(10.4) * math.cos(a), rp(10.4) * math.sin(a), 10.4), .05, "acero", 6) for a in (np.arange(8) + .5) * TAU / 8]
    cano(M, [(0, -.8, 1.55), (0, -12.4, 1.55)], .62, "pintura_azul", bridas=[(0, .1), (0, .44), (0, .72)], pernos=16, n=22); valvula(M, (0, -3.6, 1.55), .62, (0, 1, 0), (0, 0, 1), "pintura_azul", volante=False, largo=1.1); valvula(M, (0, -7.8, 1.55), .62, (0, 1, 0), (0, 0, 1), "pintura_azul", "pintura_roja", largo=1.1); M.eng("salida", (0, -12.45, 1.55), (0, -1, 0), 1.24); [M.caja((-.75, y - .2, .1), (.75, y + .2, 1.0), "hormigon") for y in (-2.0, -5.8, -9.8, -11.6)]; M.col((-.9, -12.4, 0), (.9, -.8, 2.3)); cano(M, [(1.2, 0, 1.1), (4.5, 0, 1.1), (4.5, -12.4, 1.1)], .2, "pintura_gris", bridas=[(0, .6), (1, .4), (1, .8)], pernos=8); valvula(M, (4.5, -4, 1.1), .2, (0, 1, 0), (0, 0, 1), "pintura_gris"); [M.caja((4.35, y - .1, .1), (4.65, y + .1, .9), "hormigon") for y in (-2, -6.5, -11)]; M.col((4.2, -12.4, 0), (4.8, 0, 1.4))
    with M.en((-4.5, -7.2, .15), rz=0): M.caja((-1.4, -1.2, 0), (1.4, 1.2, 2.5), "bloque"); M.caja((-1.6, -1.4, 2.5), (1.6, 1.4, 2.66), "hormigon"); puerta(M, (0, -1.2, 0), 0, .9, 2.0, "pintura_azul", antipanico=False); M.col((-1.4, -1.2, 0), (1.4, 1.2, 2.66)); M.calco("h2o", (.95, -1.201, 1.7), (0, -1, 0), .3); M.calco("oxido_chorreado_1", (-1.0, -1.202, 2.0), (0, -1, 0), .9); M.calco("alto_voltaje", (1.4 + .001, 0, 1.7), (1, 0, 0), .35)
    # balcon, escalera marinera y techo
    zb = zt0 + .2; M.torno([(Rt, zb - .06), (Rt + 1.2, zb - .06), (Rt + 1.2, zb), (Rt, zb)], ["pintura_gris", MOVIL, "chapa_diamante"], 56, arista=20); [M.barra(((Rt + 1.1) * math.cos(a), (Rt + 1.1) * math.sin(a), zb - .06), (Rt * .99 * math.cos(a), Rt * .99 * math.sin(a), zb - 1.0), .045, "acero_estructura", 5) for a in np.arange(24) * TAU / 24]; baranda(M, [((Rt + 1.15) * math.cos(a), (Rt + 1.15) * math.sin(a), zb) for a in np.linspace(0, TAU, 33 if M.q == 0 else 17)], MOVIL, 1.1, 2.0, viejo=.06)
    a = TAU * 1.5 / n; x0, y0 = rp(.6) * math.cos(a), rp(.6) * math.sin(a); d = np.array((math.cos(a), math.sin(a), 0)); L = zb; F = np.eye(4); u = _u(np.array(((rp(zt0) - rp(.6)) * d[0], (rp(zt0) - rp(.6)) * d[1], zt0 - .6))); F[:3, 2] = u; F[:3, 1] = _u(np.cross(u, np.cross(-d, u)) * 1.0); F[:3, 1] = _u(-d - u * (-d @ u)); F[:3, 0] = np.cross(F[:3, 1], F[:3, 2]); F[:3, 3] = np.array((x0, y0, .5)) + d * .62
    with M.en(M=F): gatera(M, 29.6, True, "pintura_amarilla", .45, .22, 2.6)
    with M.en(((Rt + .1) * math.cos(a), (Rt + .1) * math.sin(a), zb), rz=math.degrees(a) + 90): 
        with M.en((0, -.2, 0)): gatera(M, ztop - zb - .6, True, "pintura_amarilla", .45, .2, 2.4)
    baranda(M, [(1.9 * math.cos(q), 1.9 * math.sin(q), ztop + 1.0) for q in np.linspace(0, TAU, 11)], MOVIL, 1.0, 1.4, False); pararrayo_chico(M, (0, 0, ztop + 2.0), 2.0); M.barra((.3, 0, ztop + 1.8), (.3, 0, ztop + 2.8), .03, "acero", 6); M.esfera((.3, 0, ztop + 2.9), .14, "led_rojo", 10); [reflector(M, ((Rt + 1.1) * math.cos(q), (Rt + 1.1) * math.sin(q), zb + 1.35), (math.cos(q), math.sin(q), -2.4), .5) for q in (-1.9, -1.2)]
    # letras y chorreaduras
    for q in (-90, 35, 150): M.calco_cil("h2o", Rt + .012, q, zt0 + 3.9, 2.4)
    for i in range(12): M.calco_cil(("negro_chorreado_%d" % (i % 2)) if i % 3 else ("oxido_chorreado_%d" % (i // 3 % 3)), Rt + .02, i * 30 + 13 * (i % 2), zt0 + 8.2 - 1.6 * (i % 2), 3.2 + .8 * (i % 3))
    for i in range(8): M.calco_cil("oxido_chorreado_%d" % (i % 3), Rt + .02, (i + .5) * 45, zt0 + 1.6, 1.6)
    [mancha(M, (x, y, .15), t, e, sep=.01) for t, x, y, e in (("humedad", 2, -5, 5), ("humedad", -4, 3, 6), ("oxido", 1.4, -3.6, 1.6), ("oxido", -1.3, -8, 1.4), ("humedad", 5.5, -8, 4))]

def farola(M):
    """Farola de 12 m con dos brazos: columna octogonal galvanizada, base oxidada, una pegatina."""
    M.losa(sRR(.9, .9, .06), -.4, .12, "hormigon", liso=0, bd=.5); M.caja((-.24, -.24, .12), (.24, .24, .15), "oxidado"); [M.cil((x, y, .15), (x, y, .23), .02, "acero_oscuro", 6) for x in (-.18, .18) for y in (-.18, .18)]; Z = [(.13, .15), (.125, .6), (.075, 11.6), (.07, 11.75)]
    M.torno([(r, z) for r, z in Z] + [(0, 11.78)], ["oxidado", "galvanizado", "galvanizado", "galvanizado"], 8 if M.q else 8, arista=20); M.torno([(.16, .15), (.14, .3), (.129, .32)], "oxidado", 8, arista=20); M.caja((-.07, -.137, .75), (.07, -.10, 1.15), "galvanizado", ch=.008); M.cil((.05, -.135, .95), (.05, -.142, .95), .01, "acero_oscuro", 6)
    for sx in (-1, 1):
        M.tubo([(0, 0, 11.35), (sx * .5, 0, 11.75), (sx * 1.5, 0, 11.9)], .032, "galvanizado", 8, codo=.4)
        with M.en((sx * 1.85, 0, 11.93), ry=sx * -4): S = lambda x, w, z0, z1: [(x, -w, z0), (x, w, z0), (x, w * .8, z1), (x, -w * .8, z1)]; M.loft([S(-.42, .09, -.05, .04), S(-.3, .15, -.06, .07), S(.2, .16, -.06, .08), S(.42, .1, -.055, .03)], "pintura_gris", tapas=(True, True), liso=30, bd=.4); M.cuad((-.26, -.115, -.063), (.36, -.115, -.063), (.36, .115, -.063), (-.26, .115, -.063), "luz_calida", n=(0, 0, -1)); M.caja((-.3, -.14, -.07), (-.27, .14, -.055), "aluminio"); M.luz((.05, 0, -.09), (0, 0, -1), .6); M.calco("negro_chorreado_0", (-.1, -.158, .0), (0, -1, .2), .1)
    with M.en((0, 0, 0)): M.calco("peg_rayo", (0, -.122, 1.9), (0, -1, 0), .16, 4); M.calco("oxido_chorreado_1", (0, -.124, 1.35), (0, -1, 0), .4); M.calco("alto_voltaje", (0, -.1385, .97), (0, -1, 0), .09); M.calco("peg_planeta", (.0, .12, 1.6), (0, 1, 0), .1, -10)
    M.col((-.2, -.2, 0), (.2, .2, 11.7)); M.col((-.45, -.45, -.4), (.45, .45, .12))

def valla(M):
    """Tramo de 3 m (x de -1,5 a 1,5) de malla olimpica con puas; se encadena por los postes."""
    g = "galvanizado"; H = 2.35
    with M.gasto(.5):
        for x in (-1.5, 1.5): M.cil((x, 0, -.3), (x, 0, H), .035, g, 9, tapas=""); M.cil((x, 0, -.3), (x, 0, .06), .13, "hormigon", 10, r1=.11); M.barra((x, 0, H), (x, -.32, H + .36), .02, g, 6); M.cil((x, 0, H - .03), (x, 0, H + .03), .044, g, 9); M.cil((x, 0, .06), (x, 0, .2), .0365, "oxidado", 9, tapas="")
        M.tubo([(-1.5, 0, H - .06), (0, 0, H - .066), (1.5, 0, H - .06)], .02, g, 6, tapas=False); M.barra((-1.5, 0, .1), (1.5, 0, .1), .006, "oxidado", 4)
    # malla en rombos: la rejilla girada 45 grados, con una panza suave
    k = math.sqrt(.5) * 1.0; X = np.linspace(-1.5, 1.5, 7 if M.q == 0 else 2); Zs = (.06, .7, 1.4, H - .06) if M.q == 0 else (.06, H - .06); f = lambda x, z: -.022 * math.cos(x * math.pi / 3) * math.sin(z * 1.2) * (1 if M.q == 0 else 0) - .012
    for i in range(len(X) - 1 if M.q < 2 else 0):   # de lejos la malla se ve como una pared negra: quedan los postes, los canos y las puas
        for j in range(len(Zs) - 1): c = [(X[i], Zs[j]), (X[i + 1], Zs[j]), (X[i + 1], Zs[j + 1]), (X[i], Zs[j + 1])]; M.cuad(*[(x, f(x, z), z) for x, z in c], "rejilla", uv=[((x + z) * k, (z - x) * k) for x, z in c], n=(0, -1, 0))
    for i, t in enumerate((.25, .62, 1.0)):
        y, z = -.32 * t, H + .36 * t; M.tubo([(-1.5, y, z), (-.4, y - .004, z - .02), (.6, y + .004, z - .025), (1.5, y, z)], .0035, "oxidado" if i == 1 else g, 4, tapas=False, bd=0)
        with M.hasta(0): [M.barra((x - .02, y - .02 * s_, z - .02 - .018), (x + .02, y + .02 * s_, z - .02 + .018), .0018, g, 3) for x in np.arange(-1.4, 1.45, .14) for s_ in (-1, 1)]
    [M.barra((x, -.0, z), (x, -.045, z), .004, g, 4) for x in (-1.5, 1.5) for z in (.4, .9, 1.4, 1.9)]; M.tubo([(.35, -.03, 1.2), (.5, -.05, 1.32), (.62, -.03, 1.18), (.48, -.05, 1.1), (.36, -.03, 1.24)], .003, "oxidado", 4, tapas=False); M.col((-1.5, -.06, 0), (1.5, .06, H + .3))

# ================================================================= utileria de edificios
def marco_pared(p, normal):
    """Matriz con X hacia la derecha, Y hacia arriba y Z saliendo de la pared."""
    k = _u(normal); up = np.array((0, 0, 1.)) if abs(k[2]) < .95 else np.array((0, 1., 0)); x = _u(np.cross(up, k)); F = np.eye(4); F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = x, np.cross(k, x), k, p; return F
_letras = {}
def letras(M, texto, p, normal, alto, m, esp=.08, sep=0.0, ancho=None, estirar=1.0, bd=.5):
    """Letras corporeas centradas en p (la cara de atras queda a 'sep' de la pared). ancho: ajusta el tamano para que el texto ocupe eso."""
    if not M.on: return
    k = (texto, 4 if M.q == 0 else 1)
    if k not in _letras:
        c = bpy.data.curves.new("letras", "FONT"); c.body = texto; c.size = 1.0; c.extrude = .5; c.resolution_u = k[1]; c.space_character = 1.06; c.offset = .012; o = bpy.data.objects.new("letras", c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles()
        V = np.array([v.co[:] for v in me.vertices]); I = np.array([t.vertices[:] for t in me.loop_triangles]); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me); P = V[I]; lo, hi = V.min(0), V.max(0); P[..., 0] -= (lo[0] + hi[0]) / 2; h = max(q for q in (.69,)); P[..., 1] -= h / 2; N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ok = np.linalg.norm(N, axis=1) > 1e-9; P, N = P[ok], _uu(N[ok]); fondo = N[:, 2] < -.9; _letras[k] = (P[~fondo] / h, N[~fondo], (hi[0] - lo[0]) / h)
    P, N, w = _letras[k]; e = alto if ancho is None else min(alto, ancho / w / estirar)
    with M.en(M=marco_pared(p, normal)): Q = P * np.array((e * estirar, e, esp * .69)) + np.array((0, 0, sep + esp / 2)); n = np.repeat(N[:, None], 3, 1); M._add(Q, n, _uvn(Q, n), m, bd)
    return e * w * estirar
def ventanal(M, p, normal, ancho, alto, nx, nz, m="vidrio_edificio", marco="aluminio", mw=.07, md=.09, otros=(), fondo=.0, chueco=.006):
    """Pano vidriado con parantes; p = esquina inferior izquierda vista de frente. Cada vidrio refleja apenas distinto. otros: {(i, j): material}."""
    if not M.on: return
    otros = dict(otros); dx, dz = ancho / nx, alto / nz
    with M.en(M=marco_pared(p, normal)):
        if M.q == 2 and not otros: M._add(np.array([[(0, 0, fondo), (ancho, 0, fondo), (ancho, alto, fondo), (0, alto, fondo)]], float), np.array([[(0, 0, 1.)] * 4]), np.array([[(0, 0), (ancho, 0), (ancho, alto), (0, alto)]], float), m, 0)
        else:
            G = {}
            for i in range(nx):
                for j in range(nz): G.setdefault(otros.get((i, j), m), []).append((i, j, M.rnd.gauss(0, chueco), M.rnd.gauss(0, chueco)))
            for mm, L in G.items(): P = np.array([[(i * dx, j * dz, fondo), ((i + 1) * dx, j * dz, fondo), ((i + 1) * dx, (j + 1) * dz, fondo), (i * dx, (j + 1) * dz, fondo)] for i, j, _, _ in L]); N = _uu(np.array([[(a, b, 1.)] * 4 for _, _, a, b in L])); M._add(P, N, P[..., :2], mm, 0)
        with M.hasta(1):
            for i in range(nx + 1): M.caja((i * dx - mw / 2, 0, fondo - .02), (i * dx + mw / 2, alto, fondo + md), marco, sin="zyY")
            for j in range(nz + 1): M.caja((0, j * dz - mw / 2, fondo - .02), (ancho, j * dz + mw / 2, fondo + md * .8), marco, sin="zxX")
def vano(M, p, normal, w, h, prof, m, bd=.4):
    """Las cuatro caras del hueco de una ventana hundida 'prof'; p = esquina inferior izquierda en la cara de afuera."""
    with M.en(M=marco_pared(p, normal)): e = -prof; M.cuad((0, 0, e), (w, 0, e), (w, 0, 0), (0, 0, 0), m, n=(0, 1, 0), bd=bd); M.cuad((0, h, e), (w, h, e), (w, h, 0), (0, h, 0), m, n=(0, -1, 0), bd=bd); M.cuad((0, 0, e), (0, 0, 0), (0, h, 0), (0, h, e), m, n=(1, 0, 0), bd=bd); M.cuad((w, 0, e), (w, 0, 0), (w, h, 0), (w, h, e), m, n=(-1, 0, 0), bd=bd)
def celosia_aire(M, p, normal, ancho, alto, m="pintura_gris", paso=.28, prof=.22):
    """Rejilla de ventilacion de lamas inclinadas; p = centro."""
    if not M.on: return
    n = max(3, int(alto / (paso * (1 if M.q == 0 else 2.2))))
    with M.en(M=marco_pared(p, normal)):
        a, h = ancho / 2, alto / 2; M.cuad((-a, -h, .012), (a, -h, .012), (a, h, .012), (-a, h, .012), "hollin", n=(0, 0, 1)); t = max(.05, paso * .3); M.caja((-a - t, -h - t, 0), (-a, h + t, prof), m, sin="z"); M.caja((a, -h - t, 0), (a + t, h + t, prof), m, sin="z"); M.caja((-a, h, 0), (a, h + t, prof), m, sin="zxX"); M.caja((-a, -h - t, 0), (a, -h, prof), m, sin="zxX")
        with M.hasta(1):
            for i in range(n): y = -h + alto * (i + .5) / n; d = alto / n; M.cuad((-a, y - d * .5, prof * .95), (a, y - d * .5, prof * .95), (a, y + d * .42, .03), (-a, y + d * .42, .03), m, n=(0, 1, 1), bd=.3)
def cortina_metalica(M, p, normal, w, h, m="galvanizado", abierta=0.0, marco="pintura_gris", fondo="hollin", raya=True):
    """Porton de enrollar visto de afuera; p = centro del umbral. abierta: fraccion levantada."""
    with M.en(M=marco_pared(p, normal)):
        a = w / 2; z0 = h * abierta; M.caja((-a - .18, 0, 0), (-a, h + .5, .16), marco, sin="zy", bd=.6); M.caja((a, 0, 0), (a + .18, h + .5, .16), marco, sin="zy", bd=.6); M.caja((-a, h, 0), (a, h + .5, .34), marco, sin="zxX", bd=.5)
        n = max(4, int((h - z0) / (.22 if M.q == 0 else .7))) if M.q < 2 else 1; Z = np.linspace(z0, h, n + 1); S = [[(-a, z, .04 + (.035 if i % 2 else 0)), (a, z, .04 + (.035 if i % 2 else 0))] for i, z in enumerate(Z)]; M.loft(S, m, cerrado=False, liso=0, bd=.3)
        if z0 > 0: M.cuad((-a, 0, .02), (a, 0, .02), (a, z0, .02), (-a, z0, .02), fondo, n=(0, 0, 1)); M.caja((-a, z0 - .08, .02), (a, z0, .1), "goma")
        if raya: [peligro(M, (s_ * (a + .09), 0, .16), (s_ * (a + .09), min(2.2, h * .5), .16), .18, (0, 0, 1), paso=.3, sep=.005) for s_ in (-1, 1)]
def bajada(M, p, z0, z1, normal, r=.09, m="pintura_blanca", cada=5.0):
    """Cano de desague pluvial con embudo, abrazaderas y codo abajo."""
    k = _u(normal); q = np.asarray((p[0], p[1], 0), float) + k * (r + .05); M.tubo([q + (0, 0, z1), q + (0, 0, z0 + .35), q + k * .3 + (0, 0, z0 + .12)], r, m, 8, codo=r * 1.6); M.caja(q + (-r * 1.8, -r * 1.8, z1 - .1), q + (r * 1.8, r * 1.8, z1 + .35), m); [M.cil(q + (0, 0, z), q + (0, 0, z + .06), r * 1.25, "oxidado", 8) for z in np.arange(z0 + 2, z1 - 1, cada)]
def farolito(M, p, normal, luz=True, tam=.28):
    """Aplique de pared con visera."""
    with M.en(M=marco_pared(p, normal)): t = tam; M.caja((-t / 2, -t * .4, 0), (t / 2, t * .4, t * .22), "pintura_gris_osc"); M.poli3([(-t * .5, t * .4, t * .2), (-t * .5, -t * .3, t * .75), (t * .5, -t * .3, t * .75), (t * .5, t * .4, t * .2)], "pintura_gris_osc"); M.cuad((-t * .42, -t * .32, t * .24), (t * .42, -t * .32, t * .24), (t * .42, -t * .3, t * .72), (-t * .42, -t * .3, t * .72), "luz_calida", n=(0, -1, .1)); M.luz((0, -t * .4, t * .6), (0, -1, .45), t) if luz else None
def mural(M, p, normal, R):
    """Mural propio del juego: un planeta naranja con un cohete que lo cruza y su orbita."""
    with M.en(M=marco_pared(p, normal)):
        c = lambda x, y, r, n=40, a=1.0, g=0.0: [(x + r * math.cos(t) * math.cos(g) - r * a * math.sin(t) * math.sin(g), y + r * math.cos(t) * math.sin(g) + r * a * math.sin(t) * math.cos(g)) for t in np.arange(M.nl(n)) * TAU / M.nl(n)]; pol = lambda q, z, m: M._poli(q, z, 1, m, (), .0); pol(c(0, 0, R, 56), .06, "pintura_naranja")
        for x, y, r, a, g in ((-.38, .42, .24, .6, .5), (.45, -.38, .3, .5, -.3), (-.55, -.3, .16, .7, .2), (.1, -.72, .18, .45, 0), (.62, .3, .12, .8, 0)): pol(c(x * R, y * R, r * R, 20, a, g), .07, "pintura_roja")
        n = M.nl(64); g = .42; E = lambda t, k: ((k * 1.42 * R * math.cos(t)) * math.cos(g) - (k * .36 * R * math.sin(t)) * math.sin(g), (k * 1.42 * R * math.cos(t)) * math.sin(g) + (k * .36 * R * math.sin(t)) * math.cos(g))
        for i in range(n):
            t0, t1 = TAU * i / n, TAU * (i + 1) / n
            if math.sin((t0 + t1) / 2) > 0 and abs(math.cos((t0 + t1) / 2)) < .66: continue  # pasa por detras
            a, b, d, e = E(t0, 1), E(t1, 1), E(t1, .94), E(t0, .94); M.cuad((*a, .085), (*b, .085), (*d, .085), (*e, .085), "pintura_azul", n=(0, 0, 1))
        with M.en((.02 * R, .1 * R, 0), rz=-28, esc=(R, R, 1)):
            pol([(-.15, -.62), (.15, -.62), (.17, .1), (.15, .42), (.08, .68), (0, .86), (-.08, .68), (-.15, .42), (-.17, .1)], .1, "pintura_blanca"); [pol([(s_ * .14, -.62), (s_ * .16, -.2), (s_ * .42, -.62), (s_ * .42, -.86)][::s_], .1, "pintura_azul") for s_ in (-1, 1)]; pol(c(0, .36, .085, 18), .11, "pintura_azul"); pol([(-.16, -.3), (.16, -.3), (.165, -.2), (-.165, -.2)], .11, "pintura_naranja"); pol([(-.11, -.66), (0, -1.25), (.11, -.66)], .1, "pintura_amarilla"); pol([(-.06, -.66), (0, -.98), (.06, -.66)], .11, "pintura_blanca")
def fachada(M, eje, c, sg, cols, filas, paso=8.0, huecos=()):
    """Pared de chapa por franjas: cols [(a0, a1, material)], filas [(z0, z1, material o None)] (None = el de la columna)."""
    for z0, z1, mf in filas:
        for a0, a1, mc in cols:
            h = [(max(q[0], a0), max(q[1], z0), min(q[2], a1), min(q[3], z1)) for q in huecos if q[0] < a1 - 1e-6 and q[2] > a0 + 1e-6 and q[1] < z1 - 1e-6 and q[3] > z0 + 1e-6]
            if any(q[0] <= a0 + 1e-6 and q[2] >= a1 - 1e-6 and q[1] <= z0 + 1e-6 and q[3] >= z1 - 1e-6 for q in h): continue
            M.plano(eje, sg, c, a0, z0, a1, z1, mf or mc, paso, h)

def edificio_ensamblaje(M):
    """El gigante: 130 x 110 x 175 m, porton de 40 x 150 abierto. El hueco interior (+-57,5 x +-47,5 x 168) deja lugar para 'ensamblaje_interior' con el mismo origen."""
    R = M.rnd; X, YF, YB, H = 60.0, -53.0, 52.0, 170.0; W_, G_, Z_, N_ = "chapa_blanca", "chapa_gris", "chapa_azul", "pintura_naranja"
    F = [(0, 6, "hormigon"), (6, 150, None), (150, 151.4, N_), (151.4, 162, Z_), (162, H, W_)]; nf = (0, -1, 0)
    fachada(M, "y", YF, -1, [(-X, -50, Z_), (-50, -48.8, N_), (-48.8, 0, W_), (0, 48.8, W_), (48.8, 50, N_), (50, X, Z_)], F, 8, [(-20, 0, 20, 150)])
    CL = [(YF, -43, Z_), (-43, -41.8, N_), (-41.8, 40.8, W_), (40.8, 42, N_), (42, YB, Z_)]; [fachada(M, "x", s_ * X, s_, CL, F, 8) for s_ in (-1, 1)]; fachada(M, "y", YB, 1, [(-X, -50, Z_), (-50, -48.8, N_), (-48.8, 48.8, W_), (48.8, 50, N_), (50, X, Z_)], F, 8)
    # juntas horizontales cada 7,5 m y pilastras
    for z in np.arange(13.5, 168, 7.5):
        if abs(z - 151) < 2: continue
        for a, b in ((-X, -25), (25, X)): M.caja((a, YF - .05, z - .16), (b, YF, z + .16), "pintura_gris", sin="YxX")
        M.caja((-X, YB, z - .16), (X, YB + .05, z + .16), "pintura_gris", sin="yxX"); [M.caja((min(s_ * X, s_ * (X + .05)), YF, z - .16), (max(s_ * X, s_ * (X + .05)), YB, z + .16), "pintura_gris", sin="yY" + ("x" if s_ > 0 else "X")) for s_ in (-1, 1)]
    pz = (None, None, 16)
    for x in (-59.3, -49.4, 49.4, 59.3): M.caja((x - .7, YF - 1.0, 0), (x + .7, YF, H + .4), "pintura_azul", sin="Yz", paso=pz, bd=.5)
    for y in (YF + .7, -42.4, -28, -14, 14, 28, 41.4, YB - .7):
        for s_ in (-1, 1): m = "pintura_azul" if abs(y) > 40 else "pintura_blanca"; a, b = sorted((s_ * X, s_ * (X + 1.0))); M.caja((a, y - .7, 0), (b, y + .7, H + .4), m, sin="z" + ("x" if s_ > 0 else "X"), paso=pz, bd=.5)
    for x in (-59.3, -49.4, -36, -18, 0, 18, 36, 49.4, 59.3): M.caja((x - .7, YB, 0), (x + .7, YB + 1.0, H + .4), "pintura_azul" if abs(x) > 40 else "pintura_blanca", sin="yz", paso=pz, bd=.5)
    # portal: pilones, dintel, tunel
    for s_ in (-1, 1):
        a, b = sorted((s_ * 20, s_ * 25)); M.caja((a, -55, 0), (b, -47.5, 156), "hormigon", sin="zY", paso=(None, None, 10), bd=.5); M.caja((a + .6, -55.12, 7), (b - .6, -55, 148), Z_, sin="Yz", paso=(None, None, 10)); peligro(M, ((a + b) / 2, -55, 0), ((a + b) / 2, -55, 6), 5.0, nf, paso=1.3, sep=.02); peligro(M, (s_ * 20, -52, 0), (s_ * 20, -52, 5), 4.0, (-s_, 0, 0), paso=1.3, sep=.02)
        with M.hasta(1): [M.caja((s_ * 22.5 - 1.6, -55.16, z), (s_ * 22.5 + 1.6, -55.1, z + .5), N_) for z in np.arange(22, 148, 15)]
        reflector(M, (s_ * 22.5, -56.2, 17), (-s_ * .5, -1, -1.3), 1.6); M.viga((s_ * 22.5, -55, 17.6), (s_ * 22.5, -56.3, 17.6), .15, .15, "acero_estructura"); [bolardo(M, (s_ * x, -57.2, 0), 1.3, .16) for x in (19.4, 21.6, 24.6)]
    M.caja((-25, -55, 150), (25, -47.5, 157), "hormigon", sin="Y", paso=(8, None, None), bd=.5); M.caja((-24.2, -55.12, 151), (24.2, -55, 156.2), Z_, sin="Y", paso=(8, None, None)); letras(M, "ENSAMBLAJE", (0, -55.12, 153.6), nf, 4.0, "pintura_blanca", .35, ancho=42); peligro(M, (-20, -55, 150.5), (20, -55, 150.5), 1.0, nf, paso=2.0, sep=.03)
    [M.plano("x", -s_, s_ * 20, -47.6, 0, -47.4, 150, "hormigon") for s_ in (-1, 1)]
    # adentro: caja oscura con plataformas y luces (queda contenida en el modelo del interior)
    Q = "pintura_gris_osc"; [M.plano("x", -s_, s_ * 57.5, -47.5, -.05, 47.5, 168, Q, 24) for s_ in (-1, 1)]; M.plano("y", -1, 47.5, -57.5, -.05, 57.5, 168, Q, 24); M.plano("y", 1, -47.5, -57.5, -.05, 57.5, 168, Q, 24, [(-20, -.05, 20, 150)]); M.plano("z", 1, -.05, -57.5, -47.5, 57.5, 47.5, "hormigon", 12); M.plano("z", -1, 168, -57.5, -47.5, 57.5, 47.5, "pintura_negra", 24)
    for i in range(1, 10):
        for s_ in (-1, 1): a, b = sorted((s_ * 30.5, s_ * 49.5)); z = 15 * i; M.caja((a, -16.5, z - .3), (b, 16.5, z - .05), "pintura_gris"); M.caja((s_ * 30.5 - .06, -16.5, z - .3), (s_ * 30.5 + .06, 16.5, z - .02), "pintura_amarilla"); M.cuad((s_ * 38 - .5, -8, z - .31), (s_ * 38 + .5, -8, z - .31), (s_ * 38 + .5, 8, z - .31), (s_ * 38 - .5, 8, z - .31), "luz_fria", n=(0, 0, -1))
    [M.cuad((x - 1, y - 1, 152.7), (x + 1, y - 1, 152.7), (x + 1, y + 1, 152.7), (x - 1, y + 1, 152.7), "luz_fria", n=(0, 0, -1)) for x in (-36, -12, 12, 36) for y in (-30, 0, 30)]; [M.caja((-50, y - 1.5, 146), (50, y + 1.5, 149.4), "pintura_amarilla", bd=.5) for y in (-31.2, 31.2)]
    # umbral con rieles
    M.caja((-26, -57.2, -1.2), (26, -47.5, -.02), "hormigon", sin="z", paso=(6, None, None)); [M.caja((s_ * 8.5 + q - .3, -57.2, -.03), (s_ * 8.5 + q + .3, -47.5, -.015), "hollin") or M.caja((s_ * 8.5 + q - .07, -57.2, -.03), (s_ * 8.5 + q + .07, -47.5, -.01), "acero") for s_ in (-1, 1) for q in (-.75, .75)]
    # franjas vidriadas y celosias
    for s_ in (-1, 1):
        for y in (-23, -2, 19): ot = {(R.randint(0, 1), R.randint(0, 13)): R.choice(("chapa_gris", "vidrio_oscuro", "pintura_vieja")) for _ in range(3)}; ventanal(M, (s_ * (X + .06), y + (0 if s_ > 0 else 4), 40), (s_, 0, 0), 4, 105, 2, 14, marco="pintura_gris", mw=.22, md=.2, otros=ot)
        for y in (-35, -21, -7, 7, 21, 35): celosia_aire(M, (s_ * X, y, 166), (s_, 0, 0), 7, 3.6, "pintura_gris", .5, .4)
    for x in (31, -23): ot = {(R.randint(0, 3), R.randint(0, 15)): R.choice(("chapa_gris", "vidrio_oscuro", "chapa_blanca")) for _ in range(4)}; ventanal(M, (x, YB + .06, 24), (0, 1, 0), 8, 120, 3, 16, marco="pintura_gris", mw=.25, md=.2, otros=ot)
    [celosia_aire(M, (x, YB, 166), (0, 1, 0), 8, 3.6, "pintura_gris", .5, .4) for x in (-27, -9, 9, 27)]; [celosia_aire(M, (x, YF, 166), nf, 8, 3.6, "pintura_gris", .5, .4) for x in (-37, 37)]
    # chapas cambiadas, mural, numero
    def pa(a, z, m, cara, w=5.0, h=7.18):
        P = {"f": lambda u, v: (u, YF - .035, v), "b": lambda u, v: (u, YB + .035, v), "d": lambda u, v: (X + .035, u, v), "i": lambda u, v: (-X - .035, u, v)}[cara]
        with M.uv(.3 if m == "pintura_vieja" else 1.0, (R.random() * 2, 0)): M.cuad(P(a, z + .16), P(a + w, z + .16), P(a + w, z + .16 + h), P(a, z + .16 + h), m, n={"f": nf, "b": (0, 1, 0), "d": (1, 0, 0), "i": (-1, 0, 0)}[cara])
    ya = set()
    for i in range(46):
        c = "fbdi"[i % 4]; a = {"f": lambda: R.choice((-45.0, -40.0, -35.0, -30.0, 25.6, 30.6, 35.6, 40.6)), "b": lambda: R.choice((-48, -43, -41, -17, -12, -7, 1, 6, 11, 37, 42)), "d": lambda: R.choice((-41, -35, -27, -13, -8, 5, 10, 29, 35)), "i": lambda: R.choice((-41, -35, -27, -13, -8, 5, 10, 29, 35))}[c](); z = 13.5 + 7.5 * R.randint(0, 17)
        if (c, a, z) in ya or (c == "f" and 88 < z < 135): continue
        ya.add((c, a, z)); pa(a, z, R.choice((G_, G_, "pintura_vieja", "pintura_blanca", Z_)), c)
    mural(M, (37.4, YF - .05, 113), nf, 9.2); [M.caja((37.4 - q, YF - .19, z - .05), (37.4 + q, YF - .165, z + .05), "hollin", sin="Y", bd=0) for z in np.arange(13.5, 168, 7.5) if abs(z - 113) < 8.8 for q in (math.sqrt(9.2 ** 2 - (z - 113) ** 2),)]; letras(M, "01", (-37, YF - .05, 113), nf, 13, "pintura_azul", .2, estirar=1.15)
    # chorreaduras y manchas grandes
    def ch(n, a, z, al, c): P, k = {"f": ((a, YF - .05, z), nf), "b": ((a, YB + .05, z), (0, 1, 0)), "d": ((X + .05, a, z), (1, 0, 0)), "i": ((-X - .05, a, z), (-1, 0, 0))}[c]; M.calco(n, P, k, al, sep=.03)
    for c in "fbdi":
        for k in range(9): a = R.choice((-1, 1)) * R.uniform(27, 47) if c == "f" else R.uniform(-46, 46) if c == "b" else R.uniform(-40, 40); al = R.uniform(9, 17); ch(R.choice(("negro_chorreado_0", "negro_chorreado_1", "oxido_chorreado_0", "oxido_chorreado_2")), a, (149 if k < 5 else R.uniform(40, 130)) - al / 2, al, c)
        for k in range(4): a = R.choice((-1, 1)) * R.uniform(28, 57) if c == "f" else R.uniform(-45, 45); ch("humedad_%d" % (k % 2), a, 3.0, 5.5, c) if c in "fb" else None
    for s_ in (-1, 1): [M.calco("negro_chorreado_%d" % (i % 2), (s_ * 22.5, -55.14, 140 - 31 * i), nf, 12, sep=.03) for i in range(4)]; M.calco("rasponazo_0", (s_ * 22.6, -55.02, 2.2), nf, 2.4, 6 * s_, sep=.04); M.calco("saltado_1", (s_ * 23.4, -55.02, 4.4), nf, 2.2, sep=.04)
    # puertas de personal en el frente
    for x, n_ in ((-31, "puerta_3"), (31, "sector_a"), (43, None), (-45, None)):
        puerta(M, (x, YF, .15), 0, 1.0, 2.2, "pintura_azul", cartel="salida" if n_ else None, dos=n_ is not None); M.caja((x - 1.6, YF - 1.5, 0), (x + 1.6, YF, .15), "hormigon", sin="zY"); M.col((x - 1.6, YF - 1.5, 0), (x + 1.6, YF, .15)); M.caja((x - 1.5, YF - 1.3, 2.9), (x + 1.5, YF, 3.0), "pintura_gris", sin="Y"); farolito(M, (x, YF, 3.5), nf, n_ is not None, .45); M.calco(n_, (x, YF - .01, 4.75), nf, 1.0, sep=.02) if n_ else None
    [M.calco(n_, (x, YF - .01, z), nf, h, sep=.02) for n_, x, z, h in (("casco_obligatorio", -27.4, 2.2, 1.3), ("prohibido_fumar", 27.6, 2.2, .8), ("velocidad_20", -27.4, 4.2, 1.3), ("personal", 34, 1.9, .5))]
    for x in (-41, -56, 40, 56): bajada(M, (x, YF), 0, 149, nf, .14, "pintura_gris", 15)
    for s_ in (-1, 1): [bajada(M, (s_ * X, y), 24, 149, (s_, 0, 0), .14, "pintura_gris", 15) for y in (-33, 33)]
    # techo
    M.plano("z", 1, H, -X, YF, X, YB, "hormigon_arido", 12)
    for a, b in (((-X - .1, YF - .1, H), (X + .1, YF + .5, H + 1.3)), ((-X - .1, YB - .5, H), (X + .1, YB + .1, H + 1.3)), ((-X - .1, YF + .5, H), (-X + .5, YB - .5, H + 1.3)), ((X - .5, YF + .5, H), (X + .1, YB - .5, H + 1.3))): M.caja(a, b, "pintura_blanca", sin="z", bd=.5)
    M.caja((-34, -18, H), (34, 24, 174.4), G_, sin="z", paso=(8, 8, None)); M.caja((-34.4, -18.4, 174.4), (34.4, 24.4, 174.8), "pintura_azul", bd=.5); [celosia_aire(M, (x, -18, 172.2), nf, 6, 2.6, "pintura_gris", .4, .3) for x in (-26, -13, 13, 26)]; puerta(M, (0, -18, H), 0, 1.2, 2.2, "pintura_gris")
    for x, y, s_ in ((-48, -30, 1), (-48, -16, 1.2), (47, -34, 1.1), (48, 6, 1), (-47, 34, 1), (46, 36, 1.2)):
        with M.en((x, y, H), rz=R.choice((0, 90)), esc=1.9 * s_): liviano(M, aire, um=.1, p=(0, 0, 0))
    for x, y in ((-X + .8, YF + .8), (X - .8, YF + .8), (-X + .8, YB - .8), (X - .8, YB - .8)): reticulado(M, (x, y, H), (x, y, H + 4.4), .9, .5, 3, .05, .03, "pintura_roja", sec=4, lados=4); M.esfera((x, y, H + 4.8), .4, "led_rojo", 12); M.barra((x, y, H + 4.8), (x, y, H + 7.5), .04, "cobre", 5)
    for x, y, r in ((-42, 12, 1.0), (-42, 16, 1.0), (42, -14, .8)): M.torno([(r, 0), (r, 2.6), (r * 1.25, 2.8), (r * 1.25, 3.2), (0, 3.7)], "galvanizado", 18, c=(x, y, H))
    M.caja((-16, 30, H), (16, 40, H + .9), "pintura_gris"); [M.cil((x, 35, H + .9), (x, 35, H + 1.9), .9, "galvanizado", 14) for x in (-12, -4, 4, 12)]; M.caja((-1, YF + 2, H), (1, -18, H + .12), "rejilla", sin="zxXyY"); [M.caja((s_ * 1.0 - .05, YF + 2, H), (s_ * 1.0 + .05, -18, H + .14), "acero_estructura") for s_ in (-1, 1)]; M.tubo([(-34, 10, H + .5), (-41, 10, H + .5), (-41, -32, H + .5)], .3, "galvanizado", 10, codo=.8); [mancha(M, (x, y, H), t, e, sep=.03) for t, x, y, e in (("humedad", -30, -36, 14), ("humedad", 28, -30, 16), ("humedad", 46, 24, 12), ("aceite", -46, 4, 6), ("oxido", 40, -14, 5), ("humedad", -20, 44, 12), ("humedad", 10, 44, 10))]; plato_chico(M, (20, 12, 174.8), 1.6, (.5, -1, .9), 1.4)
    # anexos laterales con oficinas y portones
    for s_ in (-1, 1):
        a, b = sorted((s_ * X, s_ * 65)); k = (s_, 0, 0); xs = s_ * 65; T = 24.5; HV = [(-30, 0, -24.6, 5.6), (-8, 0, -2.6, 5.6), (14, 0, 19.4, 5.6)] if s_ > 0 else [(-14, 0, -8.6, 5.6), (24, 0, 29.4, 5.6)]; fv = [6.4 + 4.4 * i for i in range(4)]
        fachada(M, "x", xs, s_, [(-36, 40, W_)], [(0, 6.0, "bloque"), (6.0, 6.35, N_), (6.35, T, None)], 6, HV + [(-34, z, 38, z + 2.1) for z in fv]); [M.plano("y", q, y, a, 0, b, T, "chapa_gris", 6) for q, y in ((-1, -36), (1, 40))]; M.plano("z", 1, T, a, -36, b, 40, "hormigon", 8)
        for z in fv:
            ot = {(R.randint(0, 35), 0): R.choice(("contrachapado", "vidrio_oscuro", "tela_gris", "vidrio_oscuro")) for _ in range(5)}; ventanal(M, (xs - s_ * .3, -34 if s_ > 0 else 38, z), k, 72, 2.1, 36, 1, marco="aluminio", mw=.09, md=.1, otros=ot); vano(M, (xs, -34 if s_ > 0 else 38, z), k, 72, 2.1, .3, "pintura_gris"); [M.calco("negro_chorreado_%d" % R.randint(0, 1), (xs, R.uniform(-32, 36), z - .75), k, 1.5, sep=.02) for _ in range(6)]
        for i, (y0, _, y1, h) in enumerate(HV): cortina_metalica(M, (xs - s_ * .35, (y0 + y1) / 2, 0), k, y1 - y0, h, ("pintura_gris", "pintura_vieja", "pintura_azul")[i % 3], (.0, .45, .0)[i % 3]); M.numero(i + 1, (xs, y1 + 1.6, 4.2), k, 1.6, sep=.02); farolito(M, (xs, (y0 + y1) / 2, 6.9), k, i == 0, .5); [bolardo(M, (xs + s_ * .7, y, 0), 1.0, .1) for y in (y0 - .35, y1 + .35)]
        for y in (-20, 6, 34): puerta(M, (xs, y, .15), 90 if s_ > 0 else -90, 1.0, 2.15, "pintura_naranja" if y == 6 else "pintura_gris", cartel="personal"); M.caja((min(xs, xs + s_ * 1.4), y - 1.0, 0), (max(xs, xs + s_ * 1.4), y + 1.0, .15), "hormigon"); farolito(M, (xs, y, 2.9), k, False, .36)
        q0 = a + (.15 if s_ < 0 else 4.85); baranda(M, [(q0, -35.8, T), (q0, 39.8, T)], MOVIL, 1.1, 4, False)
        for y in (-30, -12, 8, 30): aire(M, (s_ * 62.6, y, T), (2.2, 3.0, 1.6), 0)
        for y, r in ((-26, .55), (20, .7)): M.tubo([(s_ * 62.6, y, T), (s_ * 62.6, y, T + 3.2), (s_ * 61.2, y, T + 3.2), (s_ * 61.2, y, 38)], r, "galvanizado", 14, codo=.8); [M.cil((s_ * 61.2, y, z), (s_ * 61.2, y, z + .12), r * 1.08, "galvanizado", 14) for z in (30, 34)]; M.cil((s_ * 61.2, y, 38), (s_ * 61.2, y, 38.3), r * 1.4, "galvanizado", 14)
        [M.calco("humedad_%d" % (i % 2), (xs, y, 1.6), k, 3.0, sep=.02) for i, y in enumerate((-33, -17.6, 2.4, 30.6))]; M.col((a, -36, 0), (b, 40, T)); [bajada(M, (xs, y), 0, T, k, .1, "pintura_blanca", 6) for y in (-35.4, 11, 39.4)]
    # escalera de escape atras, canerias y cartel
    with M.en((41.5, 53.6, 0), rz=90):
        torre_escalera(M, 2.6, 9.0, 0, 52.5, 3.75, 1.15); [M.viga((sx * 1.4, y, 0), (sx * 1.4, y, 55), .25, .25, "pintura_gris", (0, 1, 0), False) for sx in (-1, 1) for y in (-4.6, 4.6)]; [M.viga((sx * 1.4, -4.6, z - .15), (sx * 1.4, 4.6, z - .15), .14, .2, "pintura_gris", None, False) for sx in (-1, 1) for z in np.arange(3.75, 55, 3.75)]
    [cano(M, [(-41 - i * 1.1, YB + .7, 0), (-41 - i * 1.1, YB + .7, 120 - 12 * i)], r, m, bridas=[(0, q) for q in (.1, .3, .5, .7, .9)]) for i, (r, m) in enumerate(((.32, "pintura_roja"), (.2, "pintura_azul"), (.24, "galvanizado")))]; cortina_metalica(M, (9, YB, 0), (0, 1, 0), 6, 6, "pintura_gris"); puerta(M, (-9, YB, .1), 180, 1.0, 2.2, "pintura_azul", cartel="salida")
    for x in (-33, -28.5, -24): tacho(M, (x, YB + 1.4, 0), R.choice(("pintura_azul", "oxidado")), n=12)
    for s_ in (-1, 1): a, b = sorted((s_ * 20, s_ * X)); M.col((a, -55 if s_ else 0, 0), (b, -47.5, H)); M.col((min(s_ * 57.5, s_ * 60), YF, 0), (max(s_ * 57.5, s_ * 60), YB, H))
    M.col((-X, 47.5, 0), (X, YB, H)); M.col((-20, -55, 150), (20, -47.5, H)); M.col((-X, YF, 168), (X, YB, H)); M.eng("porton", (0, -55, 0), nf, 40.0)

def aire_pared(M, p, normal, m="plastico_blanco"):
    """Equipo de aire tipo split colgado de una pared, con su mancha de goteo."""
    with M.en(M=marco_pared(p, normal)): M.caja((-.42, -.3, .06), (.42, .3, .38), m, ch=.02, bd=.3); M.cuad((-.3, -.24, .384), (.2, -.24, .384), (.2, .24, .384), (-.3, .24, .384), "pintura_negra", n=(0, 0, 1)); M.torno([(.03, .386), (.21, .392), (.22, .386)], "plastico_gris", 12, c=(-.05, 0, 0)); [M.caja((x - .02, -.36, 0), (x + .02, -.3, .36), "oxidado") for x in (-.3, .3)]; M.tubo([(.42, -.2, .2), (.5, -.2, .1), (.5, -1.1, .05)], .02, "plastico_negro", 5, codo=.04)
    M.calco("negro_chorreado_%d" % M.rnd.randint(0, 1), np.asarray(p, float) - (0, 0, .85), normal, 1.1, sep=.006)
def mastil(M, p, h, w=.5, m="pintura_roja", n=None, platos=0, latigos=3):
    """Mastil de celosia triangular con antenas, balizas y riendas opcionales."""
    x, y, z = p; n = n or max(3, int(h / 1.1)); reticulado(M, p, (x, y, z + h), w, w * .6, n, .025, .014, m, sec=3, lados=5); M.esfera((x, y, z + h + .16), .12, "led_rojo", 10); M.barra((x, y, z + h), (x, y, z + h + 1.6), .016, "acero", 5)
    for i in range(platos): a = M.rnd.uniform(0, TAU); d = np.array((math.cos(a), math.sin(a), .05)); q = np.array((x, y, z + h * (.45 + .2 * i))) + d * w * .7; M.torno([(.0, 0), (.22, .05), (.42, .16), (.5, .3)], "pintura_blanca", 18, c=q, eje=d); M.torno([(.5, .3), (.42, .17), (.0, .01)], "pintura_gris", 18, c=q + d * .004, eje=d); M.barra(q, q + d * .42, .018, "acero", 5)
    for i in range(latigos): a = i * 2.2 + 1; q = np.array((x + w * .6 * math.cos(a), y + w * .6 * math.sin(a), z + h * (.62 + .1 * i))); M.barra((x, y, q[2]), q, .015, "acero", 5); M.barra(q, q + (0, 0, 1.8 + .5 * i), .02, "plastico_blanco", 6)
def yagi(M, p, d, L=1.6, m="aluminio"):
    """Antena de varillas."""
    p, d = np.asarray(p, float), _u(d); l = _u(np.cross((0, 0, 1), d)); M.barra(p, p + d * L, .014, m, 5); [M.barra(p + d * L * t - l * (.32 - .16 * t), p + d * L * t + l * (.32 - .16 * t), .007, m, 4) for t in np.linspace(.04, .97, 9)]
def cantero(M, a, b, m="hormigon"):
    """Cantero bajo con tierra y pasto seco."""
    x0, y0 = a; x1, y1 = b; M.caja((x0, y0, 0), (x1, y1, .42), m, sin="z", ch=.0, bd=.5); M.plano("z", 1, .425, x0 + .12, y0 + .12, x1 - .12, y1 - .12, "tierra"); M.col((x0, y0, 0), (x1, y1, .42))
    with M.hasta(1): [mata(M, (M.rnd.uniform(x0 + .3, x1 - .3), M.rnd.uniform(y0 + .3, y1 - .3), .42), M.rnd.uniform(.2, .6)) for _ in range(int((x1 - x0) * (y1 - y0) * 3.2))]
def mata(M, p, h=.4, n=9, m="hojas_seco"):
    """Mata de pasto seco: hojas finas que se abren y se doblan."""
    if not M.on: return
    n = n if M.q == 0 else n // 2; P = []
    for _ in range(n): a = M.rnd.uniform(0, TAU); d = np.array((math.cos(a), math.sin(a), 0)); l = np.array((-d[1], d[0], 0)) * h * .035 * (1 if M.q == 0 else 2); o = np.asarray(p, float) + d * M.rnd.uniform(0, .06); k = M.rnd.uniform(.1, .55); t = M.rnd.uniform(.6, 1.0) * h; c = o + d * k * t * .4 + (0, 0, t * .6); e = o + d * k * t * 1.3 + (0, 0, t); P += [(o - l, o + l, c + l * .8), (o - l, c + l * .8, c - l * .8), (c - l * .8, c + l * .8, e)]
    P = np.array(P); N = _uu(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))[:, None] * .4 + np.array((0, 0, .8)); N = np.broadcast_to(_uu(N), P.shape); u, M.um2 = M.um2, 0; M._add(P, N, P[..., :2], m, 0); M.um2 = u

def centro_control(M):
    """Centro de control de 50 x 28 x 14 m: planta baja retirada, sala de control vidriada e inclinada arriba, antenas en el techo."""
    R = M.rnd; X, YF, YB = 25.0, -14.0, 14.0; Z1, Z2, Z3 = 4.4, 8.4, 13.2; nf = (0, -1, 0); W_, H_, A_ = "estuco", "hormigon", "pintura_azul"
    M.caja((-X - 2.2, YF - 3.4, -.4), (X + 2.2, YB + 2.0, .15), "hormigon", sin="z", paso=(6, 6, None)); M.col((-X - 2.2, YF - 3.4, -.4), (X + 2.2, YB + 2.0, .15)); g = .15
    # planta baja: retirada 3 m, revestida en ladrillo, con hall vidriado
    y0 = YF + 3.2; HB = [(-22.5, 1.2, -9.5, 3.4), (-5.2, g, 5.2, 3.9), (9.5, 1.2, 22.5, 3.4)]; M.plano("y", -1, y0, -X + 1.2, g, X - 1.2, Z1, "ladrillo", 2.4, HB); [M.plano("x", s_, s_ * (X - 1.2), y0, g, YB, Z1, "ladrillo", 2.4) for s_ in (-1, 1)]; M.plano("y", 1, YB, -X + 1.2, g, X - 1.2, Z1 - .35, "ladrillo", 2.4)
    for a, z, b, zz in (HB[0], HB[2]): ventanal(M, (a, y0 + .18, z), nf, b - a, zz - z, 9, 1, otros={(R.randint(0, 8), 0): "vidrio_oscuro", (4, 0): "tela_gris"}); M.caja((a - .1, y0 - .12, z - .12), (b + .1, y0 + .2, z), H_, bd=.5); M.plano("z", -1, zz, a, y0, b, y0 + .2, H_)
    ventanal(M, (-5.2, y0 + .5, g), nf, 10.4, 3.75, 7, 2, mw=.09, md=.12, otros={(3, 0): "vidrio_oscuro"}); [M.plano("x", -s_, s_ * 5.2, y0, g, y0 + .5, 3.9, H_) for s_ in (-1, 1)]; M.plano("z", -1, 3.9, -5.2, y0, 5.2, y0 + .5, H_)
    for s_ in (-1, 1): M.caja((s_ * .72 - .66, y0 + .36, g + .02), (s_ * .72 + .66, y0 + .42, 2.35), "vidrio_edificio", bd=0); [M.caja((s_ * .72 + q - .04, y0 + .33, g), (s_ * .72 + q + .04, y0 + .45, 2.4), "aluminio") for q in (-.66, .66)]; M.caja((s_ * .72 - .66, y0 + .33, 2.33), (s_ * .72 + .66, y0 + .45, 2.42), "aluminio"); M.barra((s_ * .2, y0 + .27, .7), (s_ * .2, y0 + .27, 1.7), .02, "inox_usado", 8)
    M.calco("personal", (1.5, y0 + .3, 1.5), nf, .2); M.calco("empujar", (-.42, y0 + .355, 1.25), nf, .07); M.calco("peg_marte", (.95, y0 + .355, 1.0), nf, .16, 8)
    for x in (-23, -15.4, -7.6, 7.6, 15.4, 23): M.caja((x - .35, YF + .1, g), (x + .35, YF + .8, Z1), H_, sin="zZ", paso=(None, None, 1.2), bd=.6); M.caja((x - .42, YF + .03, g), (x + .42, YF + .87, g + .3), "hormigon", bd=.6); M.col((x - .35, YF + .1, 0), (x + .35, YF + .8, Z1)); M.calco("humedad_%d" % R.randint(0, 1), (x, YF + .1, .8), nf, 1.2, sep=.006)
    # primer piso: faja de ventanas corrida; losa volada
    M.caja((-X - .04, YF - .04, Z1 - .35), (X + .04, YB + .04, Z1), H_, paso=(3, 3, None), bd=.4); fv = (Z1 + 1.1, Z1 + 3.1)
    fachada(M, "y", YF, -1, [(-X, X, W_)], [(Z1, Z2, None)], 3, [(-X + 1.2, fv[0], X - 1.2, fv[1])]); [fachada(M, "x", s_ * X, s_, [(YF, YB, W_)], [(Z1, Z2, None)], 3, [(YF + 1.2, fv[0], 4.0, fv[1])]) for s_ in (-1, 1)]; fachada(M, "y", YB, 1, [(-X, X, W_)], [(Z1, Z2, None)], 3, [(-20, fv[0], 20, fv[1])])
    ot = {(i, 0): m for i, m in ((3, "tela_gris"), (4, "tela_gris"), (11, "contrachapado"), (17, "vidrio_oscuro"), (24, "tela_gris"), (30, "vidrio_oscuro"))}; ventanal(M, (-X + 1.2, YF + .22, fv[0]), nf, 2 * X - 2.4, 2.0, 34, 1, otros=ot); ventanal(M, (20, YB - .22, fv[0]), (0, 1, 0), 40, 2.0, 28, 1, otros={(5, 0): "tela_gris", (13, 0): "vidrio_oscuro", (14, 0): "tela_gris"}); [ventanal(M, (s_ * (X - .22), YF + 1.2 if s_ > 0 else 4.0, fv[0]), (s_, 0, 0), 2.8 - YF, 2.0, 12, 1, otros={(R.randint(0, 11), 0): "tela_gris"}) for s_ in (-1, 1)]
    vano(M, (-X + 1.2, YF, fv[0]), nf, 2 * X - 2.4, 2.0, .24, "pintura_gris"); vano(M, (20, YB, fv[0]), (0, 1, 0), 40, 2.0, .24, "pintura_gris"); [vano(M, (s_ * X, YF + 1.2 if s_ > 0 else 4.0, fv[0]), (s_, 0, 0), 2.8 - YF, 2.0, .24, "pintura_gris") for s_ in (-1, 1)]
    M.caja((-X - .06, YF - .1, fv[0] - .12), (X + .06, YF + .06, fv[0]), "aluminio", bd=.4); M.caja((-X, YF - .02, Z2 - .55), (X, YF + .1, Z2 - .3), "pintura_naranja", sin="Y"); [M.caja((min(s_ * X, s_ * (X + .02)), YF, Z2 - .55), (max(s_ * X, s_ * (X + .02)), YB, Z2 - .3), "pintura_naranja") for s_ in (-1, 1)]
    # segundo piso: sala de control, frente vidriado que se inclina hacia afuera, puntas azules
    M.caja((-X - .5, YF - 1.0, Z2 - .3), (X + .5, YB + .04, Z2), H_, paso=(3, 3, None), bd=.4); xs = 18.0; yv, yz = YF - .6, YF - 2.0; zz0, zz1 = Z2 + .5, Z3 - .7
    nv = 18; dx = 2 * xs / nv; ot = {5: "vidrio_oscuro", 12: "vidrio_oscuro"}; n0 = _u((0, -(zz1 - zz0), -(yv - yz)))
    for j in range(2):
        f0, f1 = j / 2, (j + 1) / 2
        for i in range(nv if M.q < 2 else 1):
            a, b = (-xs + i * dx, -xs + (i + 1) * dx) if M.q < 2 else (-xs, xs); P = np.array([[(a, mezcla(yv, yz, f0), mezcla(zz0, zz1, f0)), (b, mezcla(yv, yz, f0), mezcla(zz0, zz1, f0)), (b, mezcla(yv, yz, f1), mezcla(zz0, zz1, f1)), (a, mezcla(yv, yz, f1), mezcla(zz0, zz1, f1))]]); n_ = _u(n0 + np.array((R.gauss(0, .006), 0, R.gauss(0, .006)))); M._add(P, np.broadcast_to(n_, P.shape), np.array([[(a, 0), (b, 0), (b, 2), (a, 2)]], float), ot.get(i, "vidrio_edificio") if j == 0 or i != 8 else "contrachapado", 0)
    with M.hasta(1): [M.viga((-xs + i * dx, yv - .03, zz0), (-xs + i * dx, yz - .03, zz1), .08 if i % 3 else .16, .14, "aluminio", (0, -1, 0), False) for i in range(nv + 1)]; [M.viga((-xs, mezcla(yv, yz, f) - .05, mezcla(zz0, zz1, f)), (xs, mezcla(yv, yz, f) - .05, mezcla(zz0, zz1, f)), .12, .1, "aluminio") for f in (.0, .5, 1.0)]
    M.caja((-xs, yv, Z2), (xs, yv + .3, zz0), A_, sin="zY", paso=(3, None, None)); M.cuad((-xs, yz, zz1), (xs, yz, zz1), (xs, yz - .3, zz1), (-xs, yz - .3, zz1), H_, n=(0, 0, -1)); M.caja((-X - .5, yz - .5, zz1), (X + .5, YB + .04, Z3), "pintura_blanca", paso=(3, 3, None), bd=.4); M.caja((-X - .55, yz - .56, zz1 + .2), (X + .55, yz - .5, zz1 + .42), "pintura_naranja", sin="Y")
    for s_ in (-1, 1):
        a, b = sorted((s_ * xs, s_ * X)); S = [[(x, yv, Z2), (x, yz, zz1), (x, YB, zz1), (x, YB, Z2)] for x in (s_ * xs, s_ * X)]; M.cuad((a, yv, Z2), (b, yv, Z2), (b, yz, zz1), (a, yz, zz1), "chapa_azul", n=n0); M.poli3(S[1] if s_ < 0 else S[1][::-1], "chapa_azul"); M.poli3(S[0] if s_ > 0 else S[0][::-1], "chapa_azul"); ventanal(M, (s_ * (X + .04), -9.5 if s_ > 0 else 6, Z2 + 1.3), (s_, 0, 0), 12, 1.8, 8, 1, otros={(R.randint(0, 7), 0): "tela_gris"})
    fachada(M, "y", YB, 1, [(-X, X, W_)], [(Z2, zz1, None)], 3); [ventanal(M, (x + 4, YB + .04, Z2 + 1.3), (0, 1, 0), 8, 1.6, 6, 1, otros={(2, 0): "tela_gris"}) for x in (-14, 14)]
    [M.barra((x, YF - .85, Z2 + 1.05), (x, YF - .85, Z2), .02, "galvanizado", 5) for x in np.arange(-X, X + .1, 2.5)]; [M.barra((-X, YF - .85, Z2 + q), (X, YF - .85, Z2 + q), .02, "galvanizado", 5) for q in (.55, 1.05)]
    letras(M, "CENTRO DE CONTROL", (0, YF - .06, Z1 + .56), nf, .72, "pintura_azul", .1, .02); zm = mezcla(Z2, zz1, .54); ym = mezcla(yv, yz, (zm - Z2) / (zz1 - Z2)); nl = _u((0, -(zz1 - Z2), yz - yv)); letras(M, "01", (21.5, ym, zm), nl, 1.8, "pintura_blanca", .12, .02); mural(M, (-21.5, ym, zm), nl, 1.5)
    # marquesina de entrada, escalones, macetas, farolitos
    M.caja((-4.2, YF - 3.0, 3.3), (4.2, YF + 1.0, 3.55), "pintura_azul", bd=.6); M.caja((-4.24, YF - 3.04, 3.36), (4.24, YF - 3.0, 3.48), "pintura_naranja"); [M.cil((s_ * 3.8, YF - 2.6, g), (s_ * 3.8, YF - 2.6, 3.3), .07, "acero", 10) or M.col((s_ * 3.8 - .1, YF - 2.7, 0), (s_ * 3.8 + .1, YF - 2.5, 3.3)) for s_ in (-1, 1)]; [M.cuad((x - .5, YF - 1.4, 3.296), (x + .5, YF - 1.4, 3.296), (x + .5, YF - .9, 3.296), (x - .5, YF - .9, 3.296), "luz_calida", n=(0, 0, -1)) for x in (-2, 2)]; M.luz((0, YF - 1.2, 3.25), (0, 0, -1), 1.0); [M.caja((x - .6, YF + 1.3, Z1 - .42), (x + .6, YF + 1.6, Z1 - .35), "luz_fria" if i != 2 else "plastico_gris") for i, x in enumerate((-19.2, -11.4, 11.4, 19.2))]; M.luz((-15, YF + 1.5, Z1 - .5), (0, 0, -1), 1.0); M.luz((15, YF + 1.5, Z1 - .5), (0, 0, -1), 1.0)
    cantero(M, (-22, YF - 3.0), (-9, YF - 1.6)); cantero(M, (9, YF - 3.0), (22, YF - 1.6)); M.caja((-7.5, YF - 2.4, .55), (-5.2, YF - 1.9, .62), "madera_vieja"); [M.caja((x - .06, YF - 2.35, .15), (x + .06, YF - 1.95, .55), "hormigon") for x in (-7.2, -5.5)]; M.col((-7.5, YF - 2.4, 0), (-5.2, YF - 1.9, .62)); M.cil((5.6, YF - 2.2, .15), (5.6, YF - 2.2, .95), .24, "pintura_gris", 14); M.cil((5.6, YF - 2.2, .95), (5.6, YF - 2.2, 1.0), .26, "acero", 14)
    # escalera metalica lateral (+X) hasta los tres niveles y puerta en cada uno
    with M.en((X + 2.0, 8.3, 0)):
        torre_escalera(M, 2.6, 6.2, .15, Z2, (Z2 - .15) / 4, 1.1, "acero_estructura", n=12); torre_escalera(M, 2.6, 6.2, Z2, Z3 + .0, (Z3 - Z2) / 2, 1.1, "acero_estructura", n=13); [M.viga((sx * 1.32, y, 0), (sx * 1.32, y, 13.4), .14, .14, "acero_estructura", (0, 1, 0), False) for sx in (-1, 1) for y in (-3.2, 3.2)]
    for z in (Z1, Z2, Z3): M.caja((X, 5.3, z - .1), (X + .9, 6.3, z - .02), "chapa_diamante"); M.col((X, 5.3, z - .2), (X + .9, 6.3, z - .02)); [M.viga((X, y, z - .16), (X + 2.0, y, z - .16), .08, .12, "acero_estructura") for y in (5.35, 6.25)]
    for z in (Z1, Z2): puerta(M, (X, 5.8, z), 90, .95, 2.05, "pintura_gris", cartel="salida"); farolito(M, (X, 5.8, z + 2.6), (1, 0, 0), False)
    puerta(M, (-9, YB, g), 180, 1.0, 2.1, "pintura_azul", cartel="salida"); puerta(M, (12, YB, g), 180, 1.0, 2.1, "pintura_gris", cartel="alto_voltaje", dos=True); farolito(M, (-9, YB, 2.8), (0, 1, 0)); cortina_metalica(M, (3, YB, g), (0, 1, 0), 3.2, 3.0, "pintura_vieja", .12); celosia_aire(M, (17.6, YB, 2.2), (0, 1, 0), 3.2, 2.0)
    for x, z in ((-17, Z1 + .55), (-6, Z1 + .55), (9, Z1 + .55), (19, Z1 + .55), (-19.4, Z2 + .7), (5, Z2 + .7)): aire_pared(M, (x, YB, z), (0, 1, 0))
    for x in (-24.4, -1.5, 24.4): bajada(M, (x, YB), g, zz1, (0, 1, 0), .06, "pintura_blanca", 3)
    for s_ in (-1, 1): bajada(M, (s_ * X, -11.5), Z1, zz1, (s_, 0, 0), .06, "pintura_blanca", 3)
    [tacho(M, (x, YB + 1.1, g), m, n=16) for x, m in ((-13.2, "pintura_azul"), (-12.5, "pintura_verde"), (-11.8, "oxidado"))]; M.tubo([(20.6, YB + .12, .15), (20.6, YB + .12, Z3)], .05, "galvanizado", 7); 
    with M.en((22.6, YB, g), rz=180): tablero(M, 1.0, 1.9, .4, "pintura_gris", 2)
    # desgaste
    for i in range(16): x = R.uniform(-X + 1.5, X - 1.5); M.calco(R.choice(("negro_chorreado_0", "negro_chorreado_1", "oxido_chorreado_1")), (x, YF, fv[0] - .52), nf, .8, sep=.008) if abs(x) > 6.4 else None
    for s_ in (-1, 1): [M.calco("negro_chorreado_%d" % (i % 2), (s_ * X, R.uniform(-12, 12), Z2 - 1.0), (s_, 0, 0), 1.6, sep=.008) for i in range(4)]; M.calco("humedad_0", (s_ * (X - 1.2), 2, 1.0), (s_, 0, 0), 1.9, sep=.008); M.calco("humedad_1", (s_ * X, -9, Z1 + .6), (s_, 0, 0), 1.0, sep=.008)
    [M.calco("humedad_%d" % (i % 2), (x, YB, 1.0), (0, 1, 0), 1.7, sep=.008) for i, x in enumerate((-20, -4, 8, 22.8))]; [M.calco("negro_chorreado_%d" % (i % 2), (x, YB, Z2 - .9), (0, 1, 0), 1.7, sep=.008) for i, x in enumerate((-22, -12, 0, 13, 22))]; M.cuad((-16.5, YB + .006, Z2 + .2), (-10.4, YB + .006, Z2 + .2), (-10.4, YB + .006, Z2 + 1.1), (-16.5, YB + .006, Z2 + 1.1), "pintura_gris", n=(0, 1, 0)); M.calco("prohibido_fumar", (6.6, y0 - .001, 1.9), nf, .32); M.calco("acceso", (-6.7, y0 - .001, 2.0), nf, .3); [mancha(M, (x, y, .15), t, e, sep=.006) for t, x, y, e in (("humedad", -4, YF - 1, 2.4), ("aceite", 4, YB + 1.1, 1), ("humedad", 14, YF + 1.6, 3), ("rasponazo", 1, YF - 2, 2))]
    # techo
    M.plano("z", 1, Z3 + .002, -X - .2, yz - .2, X + .2, YB - .2, "hormigon_arido", 4)
    for a, b in (((-X - .5, yz - .5, Z3), (X + .5, yz - .25, Z3 + .55)), ((-X - .5, YB - .25, Z3), (X + .5, YB, Z3 + .55)), ((-X - .5, yz - .25, Z3), (-X - .25, YB - .25, Z3 + .55)), ((X + .25, yz - .25, Z3), (X + .5, YB - .25, Z3 + .55))): M.caja(a, b, "pintura_blanca", sin="z", bd=.6)
    M.caja((-4, 5, Z3), (3, 11, Z3 + 2.7), W_, sin="z", paso=(2, 2, 1.4)); M.caja((-4.2, 4.8, Z3 + 2.7), (3.2, 11.2, Z3 + 2.86), H_); puerta(M, (-1, 5, Z3), 0, .9, 2.05, "pintura_gris"); M.calco("oxido_chorreado_2", (1.8, 5, Z3 + 1.9), nf, 1.4, sep=.006)
    M.esfera((-13, 3, Z3 + 2.6), 2.1, "pintura_blanca", 28); M.torno([(1.5, 0), (1.5, 1.0), (1.35, 1.1)], "pintura_gris", 24, c=(-13, 3, Z3)); M.torno([(2.11, -.05), (2.13, 0), (2.11, .05)], "pintura_gris", 28, c=(-13, 3, Z3 + 2.6)); calco_esf(M, "negro_chorreado_0", (-13, 3, Z3 + 2.6), 2.1, -70, 20, 1.6); calco_esf(M, "negro_chorreado_1", (-13, 3, Z3 + 2.6), 2.1, 40, 24, 1.6)
    plato_chico(M, (9.5, -6, Z3), 1.7, (.35, -1, .8), 1.5); plato_chico(M, (-6, -9.5, Z3), 1.1, (-.7, -.6, .9), 1.0); plato_chico(M, (19.6, 8.6, Z3), 1.25, (.9, .2, .8), 1.1, "pintura_gris"); mastil(M, (15.5, 7, Z3), 9.0, .7, "pintura_roja", 9, 2, 3); yagi(M, (15.5, 7, Z3 + 7.2), (-1, -.4, .05)); yagi(M, (15.5, 7, Z3 + 6.4), (.3, -1, 0)); [cable(M, (15.5, 7, Z3 + 8.2), q, .25, .012, "acero", 5, 3) for q in ((22, 12, Z3), (9.6, 12.4, Z3), (16.5, -1, Z3))]
    for x, y, r_ in ((-20.6, -8, 0), (-20.6, 9, 90), (4.6, -1.5, 0), (21, -4, 90)): aire(M, (x, y, Z3), (2.4, 1.7, 1.4), r_)
    M.caja((5.9, -.9, Z3 + .35), (12.6, -.2, Z3 + .95), "galvanizado"); M.tubo([(-3.4, 8, Z3 + 2), (-7, 8, Z3 + 2), (-7, 8, Z3 + .1)], .12, "galvanizado", 8, codo=.3); [M.cil((x, y, Z3), (x, y, Z3 + .8), .12, "galvanizado", 10) or M.cil((x, y, Z3 + .8), (x, y, Z3 + .95), .2, "galvanizado", 10) for x, y in ((-9, -2), (13, -10), (-16, -5), (2, -11))]; [mancha(M, (x, y, Z3 + .002), t, e, sep=.01) for t, x, y, e in (("humedad", -8, 6, 5), ("humedad", 8, 4, 6), ("oxido", 21, -2, 2), ("humedad", -18, 0, 5), ("aceite", 4.6, -3, 1.4))]
    M.col((-X + 1.2, y0, 0), (X - 1.2, YB, Z1)); M.col((-X - .5, YF - 1.6, Z1 - .35), (X + .5, YB, Z3 + .5))

def etapa_acostada(M, r=1.85, L=36.0, m="pintura_blanca"):
    """Etapa de cohete sobre cunas con ruedas, a lo largo de X (motores hacia -X), centrada en el origen."""
    zc = r + 1.15; c = (0, 0, zc); X = (1, 0, 0); t = lambda P, mm, n=40, **k: M.torno(P, mm, n, c=c, eje=X, **k); a, b = -L / 2, L / 2
    t([(0, a - .1), (r * .9, a - .1), (r, a)], "acero_oscuro"); t([(r, a), (r, a + 1.6)], "pintura_negra"); t([(r, a + 1.6), (r, -2.0)], m); t([(r, -2.0), (r, -1.3)], "pintura_naranja"); t([(r, -1.3), (r, b - 5.2)], m); t([(r, b - 5.2), (r, b)], "carbono"); t([(r, b), (r - .12, b), (r - .12, b - 2.4), (0, b - 2.4)], "aluminio"); t([(r + .004, 4), (r + .004, 7.5)], "pintura_gris", 10, ang=(200, 262)); t([(r + .004, -12), (r + .004, -9)], "pintura_vieja", 10, ang=(-80, -14))
    for i in range(9): q = TAU * i / 8; y, z = (0, 0) if i == 8 else (r * .64 * math.cos(q), r * .64 * math.sin(q)); M.torno([(.2, 0), (.24, -.25), (.36, -.7), (.45, -1.15)], "tobera_canales", 18, c=(a - .1, y, zc + z), eje=X); M.torno([(.43, -1.15), (.34, -.7), (.18, -.2), (0, -.18)], "hollin", 18, c=(a - .1, y, zc + z), eje=X)
    M.viga((a + 1.0, 0, zc + r + .06), (b - 5.4, 0, zc + r + .06), .34, .16, "pintura_gris"); [M.torno([(r, x - .03), (r + .015, x), (r, x + .03)], m, 40, c=c, eje=X) for x in np.arange(a + 4, b - 6, 4.2)]; F = _marco(c, np.array(c) + X, (0, 0, 1))[0]
    with M.en(M=F):
        for g, s_ in ((180, 1), (0, -1)): M.calco_cil("peg_cohete", r + .004, g, 9.5, 1.5, 90 * s_); M.calco_cil("hollin_%d" % (g // 180), r + .004, g + 18, a + 4.6, 3.4, 90 * s_); M.calco_cil("negro_chorreado_0", r + .004, g + 35 * s_, -5, 1.4, 90 * s_); M.calco_cil("rasponazo_1", r + .004, g - 20 * s_, 2, .6, 90 * s_); M.calco_cil("inspeccion", r + .004, g + 8 * s_, -3.4, .5, 90 * s_)
    for x in (a + 5, a + 14, b - 14, b - 7):  # cunas
        M.torno([(r + .02, x - .3), (r + .16, x - .3), (r + .16, x + .3), (r + .02, x + .3)], ["pintura_amarilla", "pintura_amarilla", "pintura_amarilla"], 20, ang=(-160, -20), c=c, eje=X, arista=20, bd=.7); M.caja((x - .3, -r * .92, .5), (x + .3, r * .92, .78), "pintura_amarilla", bd=.7); [M.viga((x, y, .7), (x, y * 1.02, zc - math.sqrt(max(0, (r + .1) ** 2 - (y * 1.02) ** 2))), .3, .22, "pintura_amarilla", (1, 0, 0)) for y in (-r * .8, -r * .35, r * .35, r * .8)]; [neumatico(M, (x + q, y, .27), .27, .16, (0, 1, 0), "goma", "pintura_gris", 14) for y in (-r * .86, r * .86) for q in (-.34, .34)]
    M.col((a - 1.3, -r, .4), (b, r, zc + r))
def tubo_led(M, p, L=1.4, eje="x", emis="luz_fria"): x, y, z = p; w, h = (L / 2, .1) if eje == "x" else (.1, L / 2); M.caja((x - w, y - h, z), (x + w, y + h, z + .1), "pintura_blanca", sin="z"); M.cuad((x - w, y - h, z), (x + w, y - h, z), (x + w, y + h, z), (x - w, y + h, z), emis, n=(0, 0, -1))

def hangar_horizontal(M):
    """Hangar de integracion horizontal de 100 x 42 x 26 m: porton corredizo de siete hojas a medio abrir hacia -Y y una etapa adentro."""
    R = M.rnd; X, Y, ZE, ZC = 50.0, 21.0, 18.6, 26.0; nf = (0, -1, 0); W_, A_ = "chapa_blanca", "acero_estructura"; zp, xp = 16.2, 35.0; pend = lambda y: ZC - (ZC - ZE) * abs(y) / Y
    # piso, vereda y rieles del porton
    M.plano("z", 1, .02, -X, -Y, X, Y, "epoxi_gris", 5); M.caja((-X - 1.2, -Y - 3.4, -.4), (X + 1.2, Y + 1.2, .012), "hormigon", sin="z", paso=(9, 9, None)); [M.caja((-xp - 12, -Y + .25 + .55 * k, .0), (xp + 12, -Y + .33 + .55 * k, .035), "acero") for k in range(3)]; M.caja((-xp - 12, -Y - .1, .0), (xp + 12, -Y + 1.7, .024), "hollin", sin="z", bd=0); M.col((-X - 1.2, -Y - 3.4, -.4), (X + 1.2, Y + 1.2, .02))
    # paredes
    fr = [(0, 2.6, "bloque"), (2.6, 17.0, None), (17.0, 17.3, "pintura_naranja"), (17.3, ZE, "chapa_azul")]; fachada(M, "y", -Y, -1, [(-X, -xp, W_), (-xp, xp, W_), (xp, X, W_)], fr, 5, [(-xp, 0, xp, zp)]); fachada(M, "y", Y, 1, [(-X, X, W_)], fr, 5); [M.plano("y", -s_, s_ * (Y - .25), -X, 0, X, ZE, "chapa_gris", 6, [(-xp, 0, xp, zp)] if s_ < 0 else ()) for s_ in (-1, 1)]
    for s_ in (-1, 1):
        k = (s_, 0, 0); fachada(M, "x", s_ * X, s_, [(-Y, Y, W_)], fr, 5); M.poli3([(s_ * X, -Y, ZE), (s_ * X, Y, ZE), (s_ * X, 0, ZC)][::s_], "chapa_azul"); M.poli3([(s_ * (X - .25), -Y, 0), (s_ * (X - .25), Y, 0), (s_ * (X - .25), Y, ZE), (s_ * (X - .25), 0, ZC - .1), (s_ * (X - .25), -Y, ZE)][::-s_], "chapa_gris")
        [celosia_aire(M, (s_ * X, y, 20.4), k, 4.5, 2.4, "pintura_gris", .3) for y in (-6, 6)]; [M.cil((s_ * (X - .1), y, 13.8), (s_ * (X + .3), y, 13.8), 1.35, "galvanizado", 24, tapas="") or M.cil((s_ * (X + .02), y, 13.8), (s_ * (X + .03), y, 13.8), 1.33, "hollin", 24) or [M.viga((s_ * (X + .16), y, 13.8), (s_ * (X + .16), y + 1.3 * math.cos(a), 13.8 + 1.3 * math.sin(a)), .05, .34, "aluminio", (.6, -math.sin(a), math.cos(a)), False) for a in np.arange(6) * TAU / 6] or M.cil((s_ * (X + .1), y, 13.8), (s_ * (X + .34), y, 13.8), .2, "pintura_gris", 12) for y in (-11, 11)]; ventanal(M, (s_ * (X + .04), -16 * s_, 8.0), k, 32, 2.0, 16, 1, "vidrio_edificio", "aluminio", otros={(R.randint(0, 15), 0): R.choice(("chapa_gris", "vidrio_oscuro", "contrachapado")) for _ in range(3)})
        puerta(M, (s_ * X, 12 * s_, .02), 90 * s_, 1.0, 2.15, "pintura_azul", cartel="salida"); farolito(M, (s_ * X, 12 * s_, 2.75), k); cortina_metalica(M, (s_ * X, -6 * s_, .02), k, 4.6, 5.0, "pintura_gris" if s_ > 0 else "pintura_vieja", 0 if s_ > 0 else .18); farolito(M, (s_ * X, -6 * s_, 6.0), k, False, .4); M.numero(2, (s_ * X, 2, 13), k, 4.4, sep=.02); [M.calco("humedad_%d" % (i % 2), (s_ * X, y, 1.4), k, 2.6, sep=.012) for i, y in enumerate((-18, -11, 5.6, 17))]; [M.calco(R.choice(("negro_chorreado_0", "oxido_chorreado_0", "negro_chorreado_1")), (s_ * X, y, 15), k, 4, sep=.012) for y in (-17, -8.5, 3, 15)]; bajada(M, (s_ * X, -20.4), 0, ZE, k, .09, "pintura_blanca", 4)
        with M.en((s_ * X, 8.4 * s_, .02), rz=90 * s_): tablero(M, 1.0, 1.9, .4, "pintura_gris", 2)
    # techo a dos aguas con faja translucida, chapas cambiadas, cumbrera ventilada y canaletas
    XC = [-X - .6, -45, -41.5, -30, -26.5, -15, -11.5, 0, 3.5, 15, 18.5, 30, 33.5, 45, X + .6]
    for s_ in (-1, 1):
        n = (0, s_ * (ZC - ZE), Y); ye = s_ * (Y + .5); ze = pend(Y + .5)
        for i in range(len(XC) - 1):
            a, b = XC[i], XC[i + 1]; tr = b - a < 4 and 0 < i < len(XC) - 2 and i % 2 == 1; M.parche((a, ye, ze), (b, ye, ze), (b, s_ * .5, pend(.5)), (a, s_ * .5, pend(.5)), "plastico_blanco" if tr else "chapa_gris", 7, n=n)
        for k in range(9): x, t = R.uniform(-46, 42), R.randint(0, 2); y0, y1 = mezcla(1.0, Y, t / 3), mezcla(1.0, Y, (t + 1) / 3); M.cuad((x, s_ * y0, pend(y0) + .05), (x + 3.0, s_ * y0, pend(y0) + .05), (x + 3.0, s_ * y1, pend(y1) + .05), (x, s_ * y1, pend(y1) + .05), R.choice(("chapa_blanca", "chapa_azul", "pintura_vieja", "oxidado")), n=n)
        M.plano("y", s_, ye, -X - .6, ze - .3, X + .6, ze, "pintura_blanca", 10); M.caja((-X - .6, min(ye, ye + s_ * .22), ze - .2), (X + .6, max(ye, ye + s_ * .22), ze - .02), "galvanizado", bd=.6); [bajada(M, (x, s_ * Y), 0, ZE - .3, (0, s_, 0), .1, "pintura_blanca", 4) for x in ((-49, -36.4, 36.4, 49) if s_ < 0 else (-49, -25, 0, 25, 49))]
        M.parche((-X - .6, ye, ze - .3), (X + .6, ye, ze - .3), (X + .6, 0, ZC - .3), (-X - .6, 0, ZC - .3), "chapa_blanca", 9, n=(0, -s_ * (ZC - ZE), -Y)); [M.viga((sx * (X + .6), ye, ze - .12), (sx * (X + .6), 0, ZC - .12), .08, .36, "pintura_blanca", (0, 0, 1)) for sx in (-1, 1)]
    M.caja((-X + 4, -.9, ZC - .35), (X - 4, .9, ZC + .5), "galvanizado", sin="z"); M.losa([(-X + 3.6, -1.3), (X - 3.6, -1.3), (X - 3.6, 1.3), (-X + 3.6, 1.3)], ZC + .5, ZC + .58, "pintura_azul"); [M.cil((x, y, pend(y) - .2), (x, y, pend(y) + .5), .32, "galvanizado", 14) or M.esfera((x, y, pend(y) + .85), .5, "aluminio", 12, esc=(1, 1, .8)) for x in (-37, -20, 24, 40) for y in (-9, 9)]
    # estructura: porticos, correas, luces
    for x in (-49, -39, -29.4, -19.6, -9.8, 0, 9.8, 19.6, 29.4, 39, 49):
        for s_ in (-1, 1):
            if not (s_ < 0 and abs(x) < xp): M.vigaI((x, s_ * (Y - .75), .02), (x, s_ * (Y - .75), ZE - .9), .8, .35, A_, (0, 1, 0)); M.caja((x - .3, s_ * (Y - .75) - .55, .02), (x + .3, s_ * (Y - .75) + .55, .07), "oxidado"); M.col((x - .25, s_ * (Y - .75) - .45, 0), (x + .25, s_ * (Y - .75) + .45, 8))
            M.vigaI((x, s_ * (Y - .6), ZE - .75), (x, 0, ZC - 1.0), .9, .32, A_, (0, 0, 1))
        for y in (-13, 0, 13): M.caja((x - .35 + 4.9, y - .35, pend(y) - 2.7), (x + .35 + 4.9, y + .35, pend(y) - 2.45), "pintura_gris_osc") if x < 45 else None; (M.cuad((x + 4.6, y - .3, pend(y) - 2.71), (x + 5.2, y - .3, pend(y) - 2.71), (x + 5.2, y + .3, pend(y) - 2.71), (x + 4.6, y + .3, pend(y) - 2.71), "luz_fria" if (x, y) not in ((-19.6, 13), (29.4, 0)) else "plastico_gris", n=(0, 0, -1)), M.barra((x + 4.9, y, pend(y) - 2.45), (x + 4.9, y, pend(y) - .4), .02, "acero", 4)) if x < 45 else None
    [M.viga((-X + .3, s_ * y, pend(y) - .5), (X - .3, s_ * y, pend(y) - .5), .1, .22, A_, None, False) for s_ in (-1, 1) for y in (4, 8.5, 13, 17.5)]; [M.luz((x, 0, 22.6), (0, 0, -1), 1.2) for x in (-24.7, 4.9, 24.7)]; M.viga((-xp - 13, -Y + .8, zp + .35), (xp + 13, -Y + .8, zp + .35), 1.7, .7, A_)
    # hojas del porton: tres por lado, corridas y superpuestas
    for s_ in (-1, 1):
        for k, x0 in enumerate((25.2, 22.0, 15.0)):
            a, b = sorted((s_ * x0, s_ * (x0 + 10))); y = -Y + .29 + .55 * k; m = ("chapa_gris", W_, "chapa_azul")[(k + (s_ > 0)) % 3]
            M.plano("y", -1, y - .16, a, .12, b, zp - .1, m, 5, [(a + 1.2, 11.4, b - 1.2, 13.2)]); M.plano("y", 1, y + .16, a, .12, b, zp - .1, "chapa_gris", 6); [M.plano("x", q, x, y - .16, .12, y + .16, zp - .1, "pintura_gris") for q, x in ((-1, a), (1, b))]; ventanal(M, (a + 1.2, y - .1, 11.4), nf, 7.6, 1.8, 5, 1, otros={(2, 0): "contrachapado"} if (s_, k) == (1, 1) else {(4, 0): "vidrio_oscuro"} if k == 0 else {}); vano(M, (a + 1.2, y - .16, 11.4), nf, 7.6, 1.8, .06, "pintura_gris"); M.caja((a, y - .19, 3.0), (b, y - .16, 3.35), "pintura_naranja"); [M.caja((x - .09, y - .2, .12), (x + .09, y - .16, zp - .1), "pintura_gris", bd=.6) for x in (a + .09, (a + b) / 2, b - .09)]; M.caja((a, y - .2, .1), (b, y + .2, .32), "pintura_gris_osc", bd=.7); peligro(M, (a, y - .16, .34), (b, y - .16, .34), .5, nf, paso=.6, sep=.012) if k == 2 else None
            M.calco("negro_chorreado_%d" % (k % 2), (a + 3, y - .165, 13.2), nf, 4.5, sep=.012); M.calco("oxido_chorreado_%d" % k, (a + 7.4, y - .165, 9.8), nf, 3.2, sep=.012); M.calco("rasponazo_%d" % k, (a + 5, y - .165, 1.7), nf, 1.0, 3, sep=.012); M.col((a, y - .2, 0), (b, y + .2, zp))
    letras(M, "HANGAR 2", (-42.5, -Y, 12.2), nf, 2.0, "pintura_azul", .15, .02, ancho=13); mural(M, (42.6, -Y - .01, 10.2), nf, 3.7); [M.calco("zona_carga", (x, -Y - 2.0, .012), (0, 0, 1), .9, sep=.006) for x in (-10, 10)]; peligro(M, (-xp, -Y - .7, .012), (xp, -Y - .7, .012), .7, sep=.006, paso=.9)
    for x in (-40.4, 39): puerta(M, (x, -Y, .02), 0, 1.0, 2.15, "pintura_gris" if x < 0 else "pintura_naranja", cartel="salida"); farolito(M, (x, -Y, 2.8), nf)
    M.calco("casco_obligatorio", (-38.2, -Y, 1.9), nf, .9, sep=.012); M.calco("velocidad_20", (37.0, -Y, 2.2), nf, .9, sep=.012); [bolardo(M, (x, -Y - 1.4, 0), 1.0, .1) for x in (-36.4, -35.4, 35.4, 36.4)]; [M.calco("humedad_%d" % (i % 2), (x, -Y, 1.4), nf, 2.8, sep=.012) for i, x in enumerate((-47, 47.4))]; [M.calco("negro_chorreado_%d" % (i % 2), (x, -Y, 15.0), nf, 4.4, sep=.012) for i, x in enumerate((-46.5, -37.6, 37.4, 48))]
    # fondo (+Y): ventanas altas, puertas, tableros
    ventanal(M, (40, Y + .04, 11.6), (0, 1, 0), 80, 2.2, 36, 1, otros={(R.randint(0, 35), 0): R.choice(("chapa_gris", "vidrio_oscuro", "vidrio_oscuro", "contrachapado")) for _ in range(6)}); cortina_metalica(M, (-12.5, Y, .02), (0, 1, 0), 5, 5.4, "pintura_azul"); [puerta(M, (x, Y, .02), 180, 1.0, 2.15, "pintura_gris", cartel="salida") for x in (-34, 18)]; [farolito(M, (x, Y, 2.8), (0, 1, 0), x > 0) for x in (-34, 18)]; [aire_pared(M, (x, Y, 5.6), (0, 1, 0)) for x in (24, 26, 36)]; aire(M, (32, Y + 2.0, 0), (3.2, 2.2, 2.0)); M.tubo([(32, Y + 1.6, 2.0), (32, Y + 1.6, 8.6), (32, Y - .3, 8.6)], .5, "galvanizado", 14, codo=.7); [M.calco(R.choice(("humedad_0", "humedad_1")), (x, Y, 1.4), (0, 1, 0), 2.8, sep=.012) for x in (-44, -28, -4, 10, 40)]; [M.calco(R.choice(("negro_chorreado_0", "oxido_chorreado_2", "negro_chorreado_1")), (x, Y, 9.4), (0, 1, 0), 4, sep=.012) for x in (-38, -22, -6, 8, 30)]
    # adentro
    with M.en((4, 5.5, .02)): etapa_acostada(M)
    with M.en((-31, 6.5, .02), rz=0):
        P = [(1.9, 0), (2.6, 1.6), (2.6, 7.2), (2.2, 9.2), (1.3, 11.2), (.5, 12.1), (0, 12.3)]; M.torno(P, "pintura_blanca", 36, c=(-6, 0, 3.4), eje=(1, 0, 0), arista=30); M.cil((-6.01, 0, 3.4), (-6, 0, 3.4), 1.9, "aluminio", 36); [M.torno([(2.64, x - .2), (2.76, x - .2), (2.76, x + .2), (2.64, x + .2)], "pintura_amarilla", 16, ang=(-155, -25), c=(-6, 0, 3.4), eje=(1, 0, 0), arista=20) or M.caja((-6 + x - .2, -2.2, 0), (-6 + x + .2, 2.2, .5), "pintura_amarilla", bd=.7) or [M.caja((-6 + x - .15, y - .15, .5), (-6 + x + .15, y + .15, 1.7 - .5 * (abs(y) < 1.5)), "pintura_amarilla") for y in (-1.7, -1.0, 1.0, 1.7)] for x in (2.6, 6.6)]; M.col((-6, -2.6, 0), (6.3, 2.6, 6)); M.calco("fragil", (0, -2.61, 3.4), nf, .8)
    [linea(M, a, b, .15, "linea_amarilla", .026) for a, b in (((-46, -14), (46, -14)), ((-46, -14), (-46, 14)), ((-46, 14), (46, 14)), ((46, 14), (46, -14)))]; [mancha(M, (x, y, .02), t, e, sep=.008) for t, x, y, e in (("aceite", -12, -8, 2.4), ("aceite", 18, -10, 1.8), ("rasponazo", 4, -16, 4), ("humedad", -30, -6, 4), ("aceite", 34, 4, 2), ("hollin", 0, -Y - 1.6, 3), ("rasponazo", -8, -Y - 1.8, 3), ("aceite", 9, -Y - 1.4, 1.6))]
    for x, y, rz in ((36, 14.5, 0), (-44, 16.5, 0)): liviano(M, estanteria, (x, y + 2, .02), rz, um=.12, n=3)
    [liviano(M, banco_trabajo, (x, 18.4, .02), 0, um=.08, w=2.6, sem=int(x + 60)) for x in (-24, -20, 10)]; [cajon(M, (x, y, .02), t, g, col=True) for x, y, t, g in ((40, -8, (2.6, 1.8, 1.8), 8), (43.4, -7, (1.8, 1.5, 1.4), -12), (-42, -9, (2.4, 1.6, 1.5), 82))]; [tacho(M, (x, y, .02), m, n=16) for x, y, m in ((-39, -16, "pintura_azul"), (-38.3, -16.3, "oxidado"), (38, 17.6, "pintura_roja"))]; liviano(M, tijera, (22, -2.6, .02), 20, um=.08, alto=5.5)
    with M.en((0, 0, 13.0), rz=0):
        M.vigaI((-X + .5, 18.6, -.5), (X - .5, 18.6, -.5), .9, .4, "pintura_amarilla"); liviano(M, puente_grua, (-17, 0, 0), 0, um=.12, luz_=37.2, carro=5.5, gancho=4.4, m="pintura_amarilla", tn="20")
    M.vigaI((-X + .5, -18.6, 12.5), (X - .5, -18.6, 12.5), .9, .4, "pintura_amarilla")
    for a, b in (((-X, -Y - .05, 0), (-xp, -Y + .3, ZE)), ((xp, -Y - .05, 0), (X, -Y + .3, ZE)), ((-xp, -Y - .05, zp), (xp, -Y + 1.6, ZE)), ((-X, Y - .3, 0), (X, Y, ZE)), ((-X, -Y, 0), (-X + .3, Y, ZE)), ((X - .3, -Y, 0), (X, Y, ZE))): M.col(a, b)
    for i in range(6): y0, y1 = Y * i / 6, Y * (i + 1) / 6; [M.col((-X, min(s_ * y0, s_ * y1), pend(y1) - .3), (X, max(s_ * y0, s_ * y1), pend(y0))) for s_ in (-1, 1)]
    M.eng("porton", (0, -Y, 0), nf, 30.0)

def revoque(M, p, normal, r, m="ladrillo", n=13):
    """Revoque caido: mancha irregular que deja ver el ladrillo, con el borde del revoque marcado."""
    with M.en(M=marco_pared(p, normal)):
        n = M.nl(n); q = [(r * M.rnd.uniform(.62, 1.0) * math.cos(a) * 1.25, r * M.rnd.uniform(.6, 1.0) * math.sin(a)) for a in np.arange(n) * TAU / n]; M._poli([(x * 1.09, y * 1.12) for x, y in q], .004, 1, "yeso"); M._poli(q, .008, 1, m)
def oficinas(M):
    """Edificio de oficinas de cuatro pisos, 48 x 18 x 17 m: esqueleto de hormigon a la vista, antepechos de color gastados, aires colgados y tanque de agua."""
    R = M.rnd; X, Y, hp, NP = 24.0, 9.0, 3.9, 4; H = hp * NP; C_, E_ = "hormigon", "estuco"; g = .15; nf = (0, -1, 0)
    M.caja((-X - 1.6, -Y - 2.6, -.4), (X + 1.6, Y + 1.6, g), "hormigon", sin="z", paso=(5, 5, None)); M.col((-X - 1.6, -Y - 2.6, -.4), (X + 1.6, Y + 1.6, g))
    # esqueleto
    for s_ in (-1, 1):
        for i in range(9): x = -X + .3 + i * (2 * X - .6) / 8; M.caja((x - .3, s_ * Y - .3, g), (x + .3, s_ * Y + .3, H + .1), C_, sin="zZ", paso=(None, None, 1.95), bd=.55); M.caja((x - .33, s_ * Y - .33, g), (x + .33, s_ * Y + .33, g + .5), "pintura_gris", bd=.7)
        for k in range(1, NP + 1): M.caja((-X, s_ * Y - .22, k * hp - .32), (X, s_ * Y + .22, k * hp), C_, sin="xX", paso=(3, None, None), bd=.5)
    # panos entre columnas
    paneles = ("pintura_azul", "pintura_azul", "pintura_azul", "chapa_azul", "pintura_vieja", "pintura_azul", "pintura_naranja", "pintura_gris")
    for s_ in (-1, 1):
        k_ = (0, s_, 0); yf = s_ * (Y - .06); yv = s_ * (Y - .2); P = lambda x, z, e=0: (x, yf + s_ * e, z)
        for i in range(8):
            a = -X + .6 + i * (2 * X - .6) / 8; b = a + (2 * X - .6) / 8 - .6
            for k in range(NP):
                z0 = k * hp + (g if k == 0 else 0); z1 = (k + 1) * hp - .32
                if k == 0 and i == 3 and s_ < 0:
                    ventanal(M, (a, yv, z0), k_, b - a, z1 - z0, 4, 2, mw=.09, md=.12); [M.caja((x - .035, yv - .16, z0), (x + .035, yv - .06, 2.4), "aluminio") for x in ((a + b) / 2 - .9, (a + b) / 2, (a + b) / 2 + .9)]; [M.barra(((a + b) / 2 + q, yv - .22, .8), ((a + b) / 2 + q, yv - .22, 1.8), .02, "inox_usado", 8) for q in (-.14, .14)]; M.calco("empujar", ((a + b) / 2 + .45, yv - .12, 1.3), k_, .07); M.calco("peg_huella", ((a + b) / 2 - .5, yv - .12, 1.25), k_, .18); vano(M, (a, yf, z0), k_, b - a, z1 - z0, .14, C_); continue
                za = z0 + (1.05 if k else .95); m = R.choice(paneles) if (i + k * 3) % 4 else "pintura_azul"; ot = {}
                with M.uv(.36 if m == "pintura_vieja" and k else 1.0, (R.random() * 2, R.random() * 2) if k else (0, 0)): M.plano("y", s_, yf, a, z0, b, za, m if k else "ladrillo", 2.0, bd=.35)
                for j in range(4):
                    if R.random() < .16: ot[(j, 0)] = R.choice(("vidrio_oscuro", "vidrio_oscuro", "contrachapado"))
                x0 = a if s_ < 0 else b; ventanal(M, (x0, yv, za + .06), k_, b - a, z1 - za - .06, 4, 1, otros=ot, chueco=.012); vano(M, (x0, yf, za + .06), k_, b - a, z1 - za - .06, .14, C_); M.caja((a - .04, min(yf, yf + s_ * .1), za), (b + .04, max(yf, yf + s_ * .1), za + .06), C_, bd=.6)
                if R.random() < .55:  # persiana americana a distinta altura
                    h = R.uniform(.35, 1.3); j = R.randint(0, 3); w = (b - a) / 4; c = a + j * w; n = R.choice((1, 2)); d = min(b, c + n * w); M.cuad((c + .05, yv + s_ * .012, z1 - h), (d - .05, yv + s_ * .012, z1 - h * R.uniform(.86, 1)), (d - .05, yv + s_ * .012, z1 - .04), (c + .05, yv + s_ * .012, z1 - .04), R.choice(("tela_gris", "plastico_blanco", "pintura_crema")), n=k_)
                if k and R.random() < (.34 if s_ < 0 else .55): aire_pared(M, (R.uniform(a + .7, b - .7), yf, z0 + .55), k_, R.choice(("plastico_blanco", "pintura_vieja", "pintura_crema")))
                elif R.random() < .45: M.calco(R.choice(("negro_chorreado_0", "negro_chorreado_1", "oxido_chorreado_1")), (R.uniform(a + .6, b - .6), yf, za - .42), k_, .85, sep=.006)
        [M.calco("humedad_%d" % (i % 2), (-X + 3.2 + i * 6, yf, .75), k_, 1.3, sep=.006) for i in range(8) if not (i == 3 and s_ < 0)]; [M.calco("negro_chorreado_%d" % (i % 2), (-X + .3 + i * (2 * X - .6) / 8, s_ * (Y + .3), H - 1.6), k_, 3.0, .0, .55, sep=.006) for i in range(9)]
    # testeros ciegos con mural, cartel, revoque caido y ventanas de pasillo
    for s_ in (-1, 1):
        k_ = (s_, 0, 0); xs = s_ * (X - .02); H4 = [(-1.0, z * hp + 1.0, 1.0, z * hp + 3.0) for z in range(1, NP)]; M.plano("x", s_, xs, -Y, g, Y, H, E_, 2.6, H4); [ventanal(M, (xs - s_ * .16, -1.0 * s_, h[1]), k_, 2.0, 2.0, 2, 2, otros={(R.randint(0, 1), 0): "vidrio_oscuro"}) or vano(M, (xs, -1.0 * s_, h[1]), k_, 2.0, 2.0, .16, C_) for h in H4]; [M.caja((min(xs, xs + s_ * .06), -Y, k * hp - .32), (max(xs, xs + s_ * .06), Y, k * hp), C_, bd=.5) for k in range(1, NP + 1)]; puerta(M, (xs, 0, g), 90 * s_, 1.0, 2.1, "pintura_gris", cartel="salida"); farolito(M, (xs, 0, 2.9), k_); [revoque(M, (xs, y, z), k_, r) for y, z, r in ((-6.4 * s_, 1.3, .9), (5.6 * s_, 5.6, .7), (7.4 * s_, 9.8, .55), (-3.6, 13.0, .5))]; [M.calco(n_, (xs, y, z), k_, h, sep=.012) for n_, y, z, h in (("negro_chorreado_0", 3.4, 13.0, 3.6), ("negro_chorreado_1", -7.6, 12.6, 4.2), ("humedad_0", 6, 1.2, 2.2), ("humedad_1", -4, .9, 1.6), ("oxido_chorreado_0", -2.2, 7.4, 1.8))]
    mural(M, (X, -5.0, 10.0), (1, 0, 0), 2.6); letras(M, "03", (-X, 5.2, 10.4), (-1, 0, 0), 3.0, "pintura_azul", .15, .02)
    # entrada: marquesina, cartel, banco, bicicletero, canteros, buzon
    xe = -X + .3 + 3.5 * (2 * X - .6) / 8; M.caja((xe - 3.4, -Y - 2.4, 3.2), (xe + 3.4, -Y + .1, 3.42), C_, bd=.6); M.caja((xe - 3.44, -Y - 2.44, 3.25), (xe + 3.44, -Y - 2.4, 3.38), "pintura_naranja"); [M.cil((xe + q, -Y - 2.0, g), (xe + q, -Y - 2.0, 3.2), .06, "acero", 10) for q in (-3, 3)]; letras(M, "OFICINAS", (xe, -Y - 2.3, 3.42 + .34), nf, .62, "pintura_azul", .08, ancho=6); M.cuad((xe - .5, -Y - 1.4, 3.196), (xe + .5, -Y - 1.4, 3.196), (xe + .5, -Y - 1.0, 3.196), (xe - .5, -Y - 1.0, 3.196), "luz_calida", n=(0, 0, -1)); M.luz((xe, -Y - 1.2, 3.15), (0, 0, -1), .9); mancha(M, (xe, -Y - 1.0, g), "humedad", 2.0, sep=.006)
    cantero(M, (-X, -Y - 2.4), (xe - 4.4, -Y - 1.2)); cantero(M, (xe + 5.2, -Y - 2.4), (12.5, -Y - 1.2)); [M.tubo([(14.5 + i * .8, -Y - 2.0, g), (14.5 + i * .8, -Y - 2.0, .95), (14.5 + i * .8, -Y - 1.3, .95), (14.5 + i * .8, -Y - 1.3, g)], .024, "galvanizado", 8, codo=.2) for i in range(6)]; M.caja((20.2, -Y - 1.9, .6), (22.6, -Y - 1.4, .67), "madera_vieja"); [M.caja((x - .06, -Y - 1.86, g), (x + .06, -Y - 1.44, .6), C_) for x in (20.5, 22.3)]; M.col((20.2, -Y - 1.9, 0), (22.6, -Y - 1.4, .67)); tacho(M, (19.4, -Y - 1.6, g), "pintura_verde", n=16, h=.8, r=.24)
    # techo: pretil, tanque de agua, casilla, aires, antenas
    M.plano("z", 1, H + .02, -X, -Y, X, Y, "hormigon", 3)
    for a, b in (((-X, -Y - .22, H), (X, -Y + .05, H + .95)), ((-X, Y - .05, H), (X, Y + .22, H + .95)), ((-X - .04, -Y + .05, H), (-X + .22, Y - .05, H + .95)), ((X - .22, -Y + .05, H), (X + .04, Y - .05, H + .95))): M.caja(a, b, E_, sin="z", paso=(6, 6, None), bd=.6)
    M.caja((-3.4, -2.6, H), (2.4, 3.2, H + 2.6), E_, sin="z", paso=(2, 2, 1.3)); M.caja((-3.6, -2.8, H + 2.6), (2.6, 3.4, H + 2.75), C_); puerta(M, (-1.8, -2.6, H + .02), 0, .85, 2.0, "pintura_vieja", antipanico=False); revoque(M, (1.2, -2.6, H + 1.6), nf, .45); [M.viga((x, y, H), (x, y, H + 1.6), .2, .2, C_) for x in (6.4, 9.6) for y in (-1.6, 1.6)]; M.caja((6.0, -2.0, H + 1.6), (10.0, 2.0, H + 1.8), C_); M.torno([(1.6, 0), (1.72, .1), (1.72, 1.9), (1.55, 2.25), (.35, 2.6), (.35, 2.75), (0, 2.8)], "pintura_blanca", 28, c=(8, 0, H + 1.8)); [M.torno([(1.72, z - .03), (1.75, z), (1.72, z + .03)], "pintura_gris", 28, c=(8, 0, H + 1.8)) for z in (.6, 1.3)]
    with M.en((8, 0, H + 1.8)): M.calco_cil("h2o", 1.724, -90, 1.0, .5); M.calco_cil("oxido_chorreado_1", 1.724, -40, 1.2, 1.2); M.calco_cil("negro_chorreado_0", 1.724, -130, 1.1, 1.4)
    with M.en((9.85, -.6, H), rz=90): gatera(M, 3.6, False, "galvanizado")
    M.tubo([(6.6, 0, H + 1.8), (5.2, 0, H + 1.8), (5.2, 0, H + .15), (2.4, 0, H + .15)], .05, "galvanizado", 8, codo=.12); [aire(M, (x, y, H), (2.4, 1.7, 1.4), r_) for x, y, r_ in ((-13, 1, 0), (-17.5, -2, 90), (16, 3, 0))]; M.tubo([(-11.6, 1, H + .7), (-6, 1, H + .7), (-6, 1, H + .02)], .28, "galvanizado", 12, codo=.5); mastil(M, (20, -4, H), 6.0, .5, "galvanizado", 6, 0, 2); yagi(M, (20, -4, H + 5.2), (-1, -.3, .1)); plato_chico(M, (-21, 5.5, H), .8, (.4, -1, .8), .9); plato_chico(M, (13, -5.6, H), .6, (.4, -1, .8), .8, "pintura_gris"); cable(M, (20, -4, H + 5), (2.4, 3, H + 2.7), .8, .012, "goma", 8, 3); [M.cil((x, y, H), (x, y, H + .9), .08, "galvanizado", 10) or M.cil((x, y, H + .9), (x, y, H + 1.0), .14, "galvanizado", 10) for x, y in ((-9, 6), (4.4, -6), (18, 6.4), (-20, -6))]; [mancha(M, (x, y, H + .02), t, e, sep=.008) for t, x, y, e in (("humedad", -8, -4, 5), ("humedad", 14, 0, 6), ("oxido", -13, -1, 1.6), ("humedad", 21, 5, 4))]
    # fondo: salida de emergencia, medidores, tachos; bajadas
    [tacho(M, (x, Y + 1.0, g), m, n=16) for x, m in ((9.2, "pintura_verde"), (9.9, "pintura_azul"), (10.6, "pintura_verde"))]; [bajada(M, (-X + .3 + i * (2 * X - .6) / 8, s_ * (Y + .3)), g, H - .1, (0, s_, 0), .055, "pintura_blanca", 3.9) for i, s_ in ((0, 1), (4, 1), (8, 1), (1, -1), (7, -1))]
    with M.en((-X + 13.4, Y + .3, g), rz=180): tablero(M, .9, 1.7, .35)
    M.col((-X, -Y - .3, 0), (X, Y + .3, H)); M.col((-3.6, -2.8, H), (2.6, 3.4, H + 2.7)); M.col((6, -2, H), (10, 2, H + 4.6))

def caseta(M):
    """Garita de guardia: panel sandwich gastado, ventanas corridas, escritorio con el termo y el mate, y barrera levantada."""
    g = .16; W, D, H = 1.7, 1.35, 2.72; nf = (0, -1, 0); P_, K_ = "pintura_blanca", "pintura_azul"; e = .06
    M.caja((-W - .5, -D - .55, -.3), (W + 2.0, D + .4, g), "hormigon", sin="z", paso=.8, bd=.6); M.col((-W - .5, -D - .55, -.3), (W + 2.0, D + .4, g)); M.plano("z", 1, g + .012, -W, -D, W, D, "goma", 1.0)
    zv0, zv1 = 1.12, 2.22
    for s_ in (-1, 1):  # paredes con vano (frente y fondo) y parantes
        h = [(-W + .16, zv0, W - .16, zv1)] if s_ < 0 else [(-W + .16, zv0, .2, zv1)]; M.pared("y", s_ * (D - e / 2), e, -W, W, g, H, "pintura_crema", P_, h, .7, col=False); a, z, b, zz = h[0]; M.cuad((a, s_ * (D - e / 2), z), (b, s_ * (D - e / 2), z), (b, s_ * (D - e / 2), zz), (a, s_ * (D - e / 2), zz), "vidrio", n=(0, s_, 0), doble=True); [M.caja((x - .025, s_ * D - .05 * (s_ > 0) - .03, z), (x + .025, s_ * D + .03 * (s_ > 0) + .03, zz), "aluminio") for x in np.linspace(a, b, 4)]
    M.pared("x", -W + e / 2, e, -D + e, D - e, g, H, "pintura_crema", P_, [(-D + .16, zv0, D - .16, zv1)], .7, col=False); M.cuad((-W + e / 2, -D + .16, zv0), (-W + e / 2, D - .16, zv0), (-W + e / 2, D - .16, zv1), (-W + e / 2, -D + .16, zv1), "vidrio", n=(-1, 0, 0), doble=True); M.caja((-W - .02, -.025, zv0), (-W + .08, .025, zv1), "aluminio"); M.pared("x", W - e / 2, e, -D + e, D - e, g, H, "pintura_crema", P_, [(.1, g, 1.0, 2.2), (-D + .16, zv0, -.1, zv1)], .7, col=False); M.cuad((W - e / 2, -D + .16, zv0), (W - e / 2, -.1, zv0), (W - e / 2, -.1, zv1), (W - e / 2, -D + .16, zv1), "vidrio", n=(1, 0, 0), doble=True)
    with M.en((W, .1, g), rz=90 - 68): M.caja((0, -.04, .01), (.88, .0, 2.03), K_, ch=.006, bd=.7); M.caja((.2, -.046, 1.15), (.7, .006, 1.8), "vidrio_oscuro"); M.barra((.78, -.09, .95), (.78, -.09, 1.1), .012, "acero", 8); M.calco("personal", (.45, -.042, .85), nf, .14); M.calco("peg_ojo", (.42, -.0475, 1.42), nf, .14, 7)
    for a, b in (((-W - .003, -D - .004, .5), (W + .003, D + .004, .62)),): [M.caja((a[0], y - .004, a[2]), (b[0], y + .004, b[2]), "pintura_naranja") for y in (-D, D)]; [M.caja((x - .004, a[1], a[2]), (x + .004, .1 if x > 0 else b[1], b[2]), "pintura_naranja") for x in (-W, W)]
    M.caja((-W - .35, -D - .5, H), (W + .35, D + .3, H + .1), K_, ch=.015, bd=.6); M.caja((-W - .3, -D - .45, H - .03), (W + .3, D + .25, H), "pintura_blanca"); M.caja((-W - .36, -D - .51, H + .02), (W + .36, -D - .495, H + .075), "pintura_naranja"); farolito(M, (0, -D, H - .22), nf, True, .2); tubo_led(M, (0, .1, H - .14), 1.1); M.luz((0, .1, H - .2), (0, 0, -1), .8); aire(M, (-.6, .3, H + .1), (1.0, .7, .5), 0, 1); M.barra((1.3, .9, H + .1), (1.3, .9, H + 1.7), .014, "acero", 6); yagi(M, (1.3, .9, H + 1.5), (.3, -1, .05), .8)
    # adentro: mostrador, silla, monitor, termo y mate, cuaderno, radio
    M.caja((-W + .06, -D + .07, .92), (W - .1, -D + .62, .96), "madera", ch=.006); [M.viga((x, -D + .55, g), (x, -D + .55, .92), .04, .04, "acero_oscuro") for x in (-W + .2, W - .25)]; M.caja((-.95, -D + .18, .96), (-.55, -D + .42, .975), "plastico_negro"); M.caja((-1.0, -D + .28, 1.0), (-.5, -D + .32, 1.32), "plastico_negro", ch=.006); M.cuad((-.98, -D + .321, 1.02), (-.52, -D + .321, 1.02), (-.52, -D + .321, 1.3), (-.98, -D + .321, 1.3), "pantalla", n=(0, 1, 0)); M.torno([(.05, 0), (.055, .02), (.055, .24), (.04, .28), (.042, .33), (0, .335)], "acero", 16, c=(.35, -D + .33, .96)); M.torno([(.0, 0), (.035, .005), (.045, .04), (.04, .085), (.036, .085), (.03, .06), (0, .06)], "madera_vieja", 14, c=(.56, -D + .4, .96)); M.barra((.565, -D + .4, 1.0), (.6, -D + .37, 1.13), .004, "acero", 5); M.caja((.75, -D + .2, .96), (1.05, -D + .5, .978), "papel"); M.caja((.05, -D + .16, .96), (.2, -D + .26, 1.02), "plastico_negro"); M.barra((.18, -D + .2, 1.02), (.18, -D + .2, 1.22), .004, "plastico_negro", 5)
    M.cil((-.2, .05, .62), (-.2, .05, .68), .22, "goma", 16); M.barra((-.2, .05, .28), (-.2, .05, .62), .025, "acero", 8); [M.barra((-.2, .05, .3), (-.2 + .26 * math.cos(a), .05 + .26 * math.sin(a), g + .03), .015, "plastico_negro", 6) for a in np.arange(5) * TAU / 5]; M.caja((-.4, .24, .85), (.0, .29, 1.25), "goma", ch=.02); M.caja((-W + .1, .75, g), (-W + .55, D - .1, 1.0), "pintura_gris", ch=.008, bd=.6); M.calco("cinta_2", (-W + .32, .749, .8), nf, .05); M.caja((.5, D - .072, 1.3), (1.0, D - .062, 1.75), "contrachapado"); [M.caja((.54 + i * .15, D - .076, 1.36 + .06 * (i % 2)), (.66 + i * .15, D - .072, 1.6), "papel") for i in range(3)]
    # desgaste y carteles
    M.calco("velocidad_20", (-1.25, -D, .86), nf, .42); M.calco("peg_cohete", (1.2, -D, .86), nf, .22, -6); M.calco("oxido_chorreado_0", (.5, -D, .85), nf, .5); M.calco("negro_chorreado_0", (-.4, -D, .9), nf, .42); M.calco("rasponazo_1", (.1, -D, .4), nf, .16); M.calco("humedad_0", (-W, .4, .5), (-1, 0, 0), .6); M.calco("oxido_chorreado_2", (-W, -.6, .8), (-1, 0, 0), .5); M.calco("saltado_0", (W, -.7, .6), (1, 0, 0), .4); M.calco("personal", (-.7, D, .8), (0, 1, 0), .14); M.calco("oxido_1", (1.0, D, .5), (0, 1, 0), .5); M.calco("peg_corazon", (-W, 1.0, .85), (-1, 0, 0), .12, 10); [M.caja((s_ * W - .03 + (0 if s_ < 0 else -.0), y - .03, g), (s_ * W + .03, y + .03, g + .25 + .1 * (s_ > 0)), "oxidado") for s_ in (-1, 1) for y in (-D + .02, D - .02)]
    with M.en((W + .9, -D + .15, g)):  # barrera
        M.caja((-.17, -.2, 0), (.17, .2, 1.02), "pintura_naranja", ch=.02, bd=.7); M.caja((-.19, -.22, 1.02), (.19, .22, 1.06), "pintura_gris_osc"); M.calco("alto_voltaje", (0, -.2, .7), nf, .14); M.calco("serie_4", (0, -.2, .42), nf, .06); M.cil((0, -.32, .86), (0, -.2, .86), .1, "acero_oscuro", 14)
        with M.en((0, -.28, .86), ry=-76):
            M.caja((-.55, -.02, -.06), (-.1, .02, .06), "acero_oscuro"); M.caja((-.75, -.07, -.14), (-.5, .07, .14), "pintura_vieja", ch=.01)
            for i in range(9): a = .1 + i * .5; M.caja((a, -.022, -.05 + .002 * i), (a + .5, .022, .05 - .002 * i), "pintura_roja" if i % 2 else "pintura_blanca", sin="xX", bd=.5)
            M.cil((4.6, -.03, 0), (4.6, .03, 0), .07, "led_rojo", 12)
        M.col((-.2, -.35, 0), (.2, .22, 1.06))
    for a, b in (((-W, -D, 0), (W, -D + .08, H)), ((-W, D - .08, 0), (W, D, H)), ((-W, -D, 0), (-W + .08, D, H)), ((W - .08, -D, 0), (W, .1, H)), ((W - .08, 1.0, 0), (W, D, H)), ((-W - .35, -D - .5, H), (W + .35, D + .3, H + .1)), ((-W, -D, .5), (W, -D + .62, .96))): M.col(a, b)

def bomba(M, m="pintura_azul", viejo=False):
    """Bomba centrifuga con motor electrico sobre bancada (a lo largo de Y, aspiracion hacia +Y a z=1,05, impulsion hacia arriba)."""
    M.caja((-.75, -2.5, 0), (.75, 1.5, .32), "hormigon", ch=.03, bd=.6); [M.viga((x, -2.3, .4), (x, 1.2, .4), .12, .16, "acero_estructura") for x in (-.42, .42)]; [M.viga((-.42, y, .4), (.42, y, .4), .1, .12, "acero_estructura") for y in (-2.2, -.9, .2, 1.1)]; z = 1.05; [M.torno([(q, -2.403), (q + .034, -2.403)][::-1], "hollin", 24, c=(0, 0, z), eje=(0, 1, 0)) for q in (.1, .16, .22)]
    mm = "pintura_gris" if viejo else m; M.cil((0, -2.15, z), (0, -.75, z), .46, mm, 28); M.torno([(.46, -2.15), (.42, -2.34), (.3, -2.4), (0, -2.4)][::-1], "pintura_gris_osc", 24, c=(0, 0, z), eje=(0, 1, 0)); M.torno([(.46, -.75), (.36, -.6), (.12, -.56), (.12, -.4)], mm, 24, c=(0, 0, z), eje=(0, 1, 0))
    with M.hasta(1): [M.viga((.48 * math.cos(a), -2.05, z + .48 * math.sin(a)), (.48 * math.cos(a), -.85, z + .48 * math.sin(a)), .02, .07, mm, (math.cos(a), 0, math.sin(a)), False) for a in np.arange(20) * TAU / 20 if not .9 < a < 1.3]
    M.caja((.3, -1.7, z + .28), (.66, -1.2, z + .62), mm, ch=.02); M.tubo([(.5, -1.45, z + .3), (.72, -1.45, z - .1), (.72, -1.45, .04), (.72, -3.4, .04)], .035, "goma", 8, codo=.12); [M.caja((x - .09, y - .12, .48), (x + .09, y + .12, z - .36), mm) for x in (-.32, .32) for y in (-1.9, -1.0)]
    M.torno([(.26, -.52), (.26, .02)], "pintura_naranja", 16, ang=(-20, 200), c=(0, 0, z), eje=(0, 1, 0)); [M.cuad((s_ * .26, -.52, z - .08), (s_ * .26, .02, z - .08), (s_ * .26, .02, .5), (s_ * .26, -.52, .5), "pintura_naranja", n=(s_, 0, 0), doble=True) for s_ in (-1, 1)]; M.cil((0, -.56, z), (0, .1, z), .06, "acero", 10)
    M.torno([(.14, .0), (.2, .1), (.2, .3), (.5, .36), (.56, .46), (.56, .8), (.5, .9), (.3, .94), (.26, 1.1), (.26, 1.36)], mm, 28, c=(0, 0, z), eje=(0, 1, 0), arista=25); brida(M, (0, 1.36, z), (0, 1, 0), .26, pernos=8 if M.q == 0 else 0); M.cil((-.32, .63, z + .1), (-.32, .63, z + .95), .2, mm, 18); brida(M, (-.32, .63, z + .95), (0, 0, 1), .2, pernos=8 if M.q == 0 else 0); [M.caja((x - .1, .5, .48), (x + .1, .78, z - .38), mm) for x in (-.3, .3)]; manometro(M, (.2, .92, z + .3), (0, 1, 0), .07); M.calco("placa_motor", (-.468, -1.4, z), (-1, 0, 0), .16); M.calco("flecha_roja", (0, -1.0, z + .465), (0, 0, 1), .2, 90) if M.q == 0 else None; mancha(M, (.2, .5, .32), "aceite", .8, sep=.004); M.calco("oxido_chorreado_%d" % M.rnd.randint(0, 2), (-.5, -1.9, z - .1), (-1, 0, 0), .4, sep=.03); M.col((-.75, -2.5, 0), (.75, 1.5, 1.7))
def planta_bombas(M):
    """Planta de bombeo de 20 x 14 m bajo un tinglado: cuatro bombas, colectores de aspiracion e impulsion, tanque pulmon y tableros."""
    R = M.rnd; X, Y, g = 10.0, 7.0, .3; M.caja((-X, -Y, -.4), (X, Y, g), "hormigon", sin="z", paso=(2, 2, None), bd=.5); M.col((-X, -Y, -.4), (X, Y, g)); peligro(M, (-X, -Y + .15, g), (X, -Y + .15, g), .3, paso=.5, sep=.005); [mancha(M, (x, y, g), t, e, sep=.006) for t, x, y, e in (("humedad", -3, 2.5, 3.5), ("oxido", -6.6, 4.4, 1.6), ("humedad", 4, -5.0, 3), ("aceite", 1.2, -4.4, 1.6), ("aceite", -2.2, -4.0, 1.2), ("oxido", 5.2, 4.2, 1.4), ("humedad", -7.4, -1.8, 2.8))]; M.caja((-5.4, -5.0, g - .03), (6.4, -4.7, g + .004), "rejilla", sin="zxXyY"); M.caja((-5.4, -5.02, g - .02), (6.4, -4.68, g + .002), "hollin", sin="zxXyY", bd=0)
    XB = [-3.9, -1.1, 1.7, 4.5]; ya, yi, za, zi = 5.0, 2.6, .3 + 1.05, 3.05
    cano(M, [(-8.6, ya, za), (6.4, ya, za)], .48, "pintura_verde", bridas=[(0, q) for q in (.13, .36, .55, .74)], pernos=12, n=22); brida(M, (6.42, ya, za), (1, 0, 0), .48, pernos=12); M.eng("entrada", (-X + .2, ya, za), (-1, 0, 0), .96); cano(M, [(-X + .2, ya, za), (-8.6, ya, za)], .48, "pintura_verde", n=22); valvula(M, (-8.7, ya, za), .48, (1, 0, 0), (0, 0, 1), "pintura_verde", "pintura_roja", largo=1.3)
    cano(M, [(-5.2, yi, zi), (X - 1.2, yi, zi), (X - 1.2, yi, 1.0), (X - 1.2, -Y - .0, 1.0)], .36, "pintura_azul", .55, 20, bridas=[(0, .3), (0, .56), (2, .5)], pernos=12); brida(M, (-5.2, yi, zi), (-1, 0, 0), .36, pernos=10); valvula(M, (X - 1.2, -2.4, 1.0), .36, (0, 1, 0), (0, 0, 1), "pintura_azul", "pintura_roja", largo=1.4); M.eng("salida", (X - 1.2, -Y - .05, 1.0), (0, -1, 0), .72); [M.caja((X - 1.45, y - .12, g), (X - .95, y + .12, .7), "hormigon") for y in (-5.6, -.6)]; [M.viga((x, yi, g), (x, yi, zi - .36), .16, .16, "acero_estructura") or M.caja((x - .2, yi - .2, g), (x + .2, yi + .2, g + .03), "oxidado") for x in (-4.9, .3, 6.0)]; [M.caja((x - .3, ya - .3, g), (x + .3, ya + .3, za - .44), "hormigon") for x in (-7.4, -2.5, .3, 5.8)]; M.col((-X, ya - .5, 0), (6.5, ya + .5, za + .5)); M.col((X - 1.6, -Y, 0), (X - .8, yi, 1.4))
    for i, x in enumerate(XB):
        with M.en((x, -1.6, g)): bomba(M, "pintura_azul", i == 2)
        z = g + 1.05; cano(M, [(x, -.24, z), (x, ya - .4, z)], .24, "pintura_verde", bridas=[(0, .82)], pernos=8, n=16); valvula(M, (x, 1.55, z), .24, (0, 1, 0), (0, 0, 1), "pintura_verde", "pintura_amarilla" if i % 2 else "pintura_roja"); cano(M, [(x - .32, -.97, z + 1.0), (x - .32, -.97, zi), (x - .32, yi, zi)], .19, "pintura_azul", .3, 14, bridas=[(1, .75)], pernos=8); valvula(M, (x - .32, .3, zi), .19, (0, 1, 0), (0, 0, 1), "pintura_azul"); M.numero(i + 1, (x, -4.105, .16 + g), (0, -1, 0), .26, sep=.004)
    # tanque pulmon
    M.cil((-7.7, -2.2, g), (-7.7, -2.2, g + .25), 1.65, "hormigon", 28); M.torno([(1.5, 0), (1.5, 4.0), (1.32, 4.5), (.75, 4.85), (0, 4.95)], "pintura_blanca", 32, c=(-7.7, -2.2, g + .25), arista=40, bd=.4); [M.torno([(1.5, z - .03), (1.53, z), (1.5, z + .03)], "pintura_blanca", 32, c=(-7.7, -2.2, g + .25)) for z in (1.35, 2.7)]; M.torno([(1.505, .0), (1.505, .22)], "oxidado", 32, c=(-7.7, -2.2, g + .25)); M.torno([(1.504, 3.0), (1.504, 3.3)], "pintura_naranja", 32, c=(-7.7, -2.2, g + .25)); cano(M, [(-7.7, -.75, 1.0), (-7.7, ya - .4, 1.0)], .2, "pintura_verde", bridas=[(0, .3)]); valvula(M, (-7.7, 1.6, 1.0), .2, (0, 1, 0), (0, 0, 1), "pintura_verde"); cano(M, [(-7.7, -2.2, g + 5.1), (-7.7, -2.2, g + 5.7), (-7.2, -2.2, g + 5.9)], .08, "galvanizado"); M.col((-9.2, -3.7, 0), (-6.2, -.7, 5.2))
    with M.en((-7.7, -2.2, g + .25)): M.calco_cil("h2o", 1.502, -95, 2.3, .7); M.calco_cil("oxido_chorreado_0", 1.505, -40, 2.5, 1.5); M.calco_cil("negro_chorreado_1", 1.505, -140, 3.4, 1.5); M.calco_cil("placa_tanque", 1.504, -62, 1.3, .22)
    with M.en((-9.15, -2.2, g + .25), rz=-90): gatera(M, 4.2, False, "galvanizado")
    # tinglado
    for x in (-5.6, .3, 6.9):
        for y in (-4.6, 4.2 if x != .3 else 4.2): M.vigaI((x, y, g), (x, y, 4.6 + (.5 if y > 0 else 0)), .22, .16, "pintura_gris", (0, 1, 0)); M.caja((x - .2, y - .2, g), (x + .2, y + .2, g + .04), "oxidado"); M.col((x - .12, y - .12, 0), (x + .12, y + .12, 4.6))
        M.vigaI((x, -5.6, 4.62), (x, 5.2, 5.3), .28, .14, "pintura_gris")
    [M.viga((-6.6, y, 4.62 + (y + 5.6) * .063 + .2), (7.9, y, 4.62 + (y + 5.6) * .063 + .2), .07, .12, "galvanizado", None, False) for y in (-5.4, -2.7, 0, 2.7, 5.0)]; XT = [-6.8, -2.0, 1.0, 5.2, 8.1]
    for i, m_ in enumerate(("chapa_gris", "oxidado", "chapa_gris", "chapa_azul")): a, b = XT[i], XT[i + 1]; q = lambda x, y, e=0: (x, y, 4.62 + (y + 5.6) * .063 + .29 + e); M.parche(q(a, -5.9), q(b, -5.9), q(b, 5.5), q(a, 5.5), m_, 2.4, n=(0, 0, 1)); M.parche(q(a, -5.9, -.03), q(b, -5.9, -.03), q(b, 5.5, -.03), q(a, 5.5, -.03), "chapa_gris", 2.4, n=(0, 0, -1))
    M.caja((-6.8, -6.0, 4.55), (8.1, -5.85, 4.8), "galvanizado", bd=.6); bajada(M, (-5.6, -4.72), g, 4.5, (0, -1, 0), .05, "galvanizado", 2); [tubo_luz(M, (x, -1.6, 4.55), 1.3, 0, .25, luz=x < 0) for x in (-2.6, 3.1)]
    # tableros, baranda, manguera, matafuego, cables
    for i, (y, m_) in enumerate(((-3.6, "pintura_gris"), (-2.4, "pintura_gris"), (-1.2, "pintura_vieja"))):
        with M.en((7.55, y, g), rz=-90): tablero(M, 1.05, 2.0, .5, m_, 2, 2.0 if i == 1 else 0)
    bandeja(M, (7.4, -4.2, 3.4), (-5.4, -4.2, 3.4), .35, cables=4, paso=1.5); [cable(M, (x, -4.2, 3.4), (x + .5, -3.05, g + 1.62), .28, .02, "goma", 7, 5) for x in XB]; baranda(M, [(-X + .15, -Y + .5, g), (-X + .15, Y - .15, g), (X - .15, Y - .15, g), (X - .15, -Y + 3.6, g)], MOVIL, 1.05, 2.0, False); matafuego(M, (-5.72, -4.6, 1.2), -90); manguera(M, (6.0, -5.9, g + .02), .34, 4, .025, "plastico_naranja", cola=[(5.4, -5.5, g + .02), (4.7, -5.9, g + .02), (3.6, -5.4, g + .02), (2.7, -5.7, g + .02)]); tacho(M, (-9.2, -5.9, g), "pintura_azul", n=20); tacho(M, (-8.5, -6.2, g), "oxidado", n=20); trapo(M, (-8.5, -6.2, g + .87), (.4, .3), .03, 20, "tela_naranja")
    with M.en((-6.2, -Y + .25, g)): M.viga((0, 0, 0), (0, 0, 2.2), .06, .06, "galvanizado"); M.caja((-.55, -.05, 1.35), (.55, -.02, 2.2), "pintura_blanca"); M.calco("casco_obligatorio", (0, -.051, 1.98), (0, -1, 0), .28); M.calco("personal", (0, -.051, 1.56), (0, -1, 0), .22)

RANT = 6.0
def antena_rastreo(M):
    """Pedestal de la antena de 12 m; el plato es una malla aparte que se cuelga del enganche 'plato' (+Z local = hacia donde apunta)."""
    H = 9.4; C_ = "hormigon"; M.losa(sP(5.4, 8, .5), -.5, .35, C_, "hormigon", bd=.5); M.col((-5, -5, -.5), (5, 5, .35)); m = "pintura_blanca"
    M.torno([(2.35, .35), (2.35, .6), (2.1, .62), (1.95, 1.2), (1.45, 5.9), (1.45, 6.3)], ["hormigon", "hormigon", "oxidado", m, m], 32, arista=20, bd=.5); [M.cil((2.22 * math.cos(a), 2.22 * math.sin(a), .6), (2.22 * math.cos(a), 2.22 * math.sin(a), .74), .035, "acero_oscuro", 6) for a in np.arange(24) * TAU / 24]; [M.torno([(r, z - .04), (r + .035, z), (r, z + .04)], m, 32) for z, r in ((2.6, 1.805), (4.2, 1.635))]
    M.torno([(1.45, 6.3), (1.62, 6.34), (1.62, 6.75), (1.2, 6.8), (1.05, 7.0), (.95, 8.2), (.95, 8.6), (.78, 9.2), (.4, 9.36), (0, 9.4)], ["acero", "acero", "acero", "pintura_gris", "pintura_gris", "pintura_naranja", "pintura_gris", "pintura_gris", "pintura_gris"], 32, arista=25, bd=.6); [M.cil((1.52 * math.cos(a), 1.52 * math.sin(a), 6.75), (1.52 * math.cos(a), 1.52 * math.sin(a), 6.83), .04, "acero_oscuro", 6) for a in np.arange(20) * TAU / 20]
    # balcon, gatera y puerta
    zb = 5.55; M.losa(sP(2.55, 16), zb - .05, zb, "chapa_diamante", MOVIL, [sP(1.52, 16)]); [M.barra((2.4 * math.cos(a), 2.4 * math.sin(a), zb - .05), (1.56 * math.cos(a), 1.56 * math.sin(a), zb - .9), .04, "acero_estructura", 5) for a in np.arange(8) * TAU / 8]; baranda(M, [(2.5 * math.cos(a), 2.5 * math.sin(a), zb) for a in np.linspace(-62 * RAD, 242 * RAD, 14)], MOVIL, 1.05, 1.4); M.col((-1.9, -1.9, zb - .1), (1.9, 1.9, zb)); M.col((-1.4, -1.4, 0), (1.4, 1.4, 8.6)); M.col((-2.1, -1, 0), (2.1, 1, 3)); M.col((-1, -2.1, 0), (1, 2.1, 3))
    with M.en((0, -2.62, .35)): gatera(M, zb - .35, False)
    [M.viga((x, -2.62, z), (x * .9, -1.62 - (5.4 - z) * .09, z), .05, .05, "acero") for x in (-.21, .21) for z in (1.6, 3.4, 5.0)]
    with M.en((1.98, 0, .35), rx=0, rz=90):
        with M.en((0, 0, 0), rx=-6): puerta(M, (0, .02, .1), 0, .8, 1.8, "pintura_azul", antipanico=False, cartel="alto_voltaje")
    # equipos en la base
    with M.en((-3.4, 1.4, .35), rz=90): M.caja((-1.2, -.7, .1), (1.2, .7, 2.1), "pintura_crema", ch=.02, bd=.5); M.caja((-1.24, -.74, 2.1), (1.24, .74, 2.18), "pintura_azul"); [M.caja((x - .5, -.712, .3), (x + .5, -.7, 1.95), "pintura_crema", ch=.004) or M.barra((x + .4, -.75, 1.0), (x + .4, -.75, 1.25), .014, "acero", 6) for x in (-.58, .58)]; celosia_aire(M, (0, .7, 1.4), (0, 1, 0), 1.2, .8, "pintura_gris", .12, .06); M.calco("alto_voltaje", (-.7, -.713, 1.55), (0, -1, 0), .2); M.calco("oxido_chorreado_0", (.5, -.714, .7), (0, -1, 0), .7); M.calco("peg_planeta", (.7, -.714, 1.5), (0, -1, 0), .2, 12); M.col((-1.2, -.7, 0), (1.2, .7, 2.2))
    M.tubo([(-3.4, .2, .5), (-2.6, .2, .5), (-1.9, .15, .5), (-1.72, .1, 3.0), (-1.45, .1, 5.4)], .07, "goma", 8, codo=.15); M.tubo([(-3.4, .5, .47), (-2.6, .45, .47), (-1.95, .4, .47), (-1.74, .35, 3.0), (-1.47, .3, 5.4)], .045, "plastico_azul", 8, codo=.15); [M.caja((-1.95 + z * .087, -.02, z), (-1.75 + z * .087, .55, z + .05), "galvanizado") for z in (1.6, 2.8, 4.0, 5.0)]; reflector(M, (2.3, 1.2, zb + 1.2), (.7, .4, -1.2), .34); farolito(M, (0, 2.0, 2.6), (0, 1, .1), False)
    F = lambda z: 1.95 - (z - 1.2) * .1064
    for i, a in enumerate((-55, -20, 40, 80, 130, 160, 215)): q, z = a * RAD, 4.6 - .7 * (i % 3); M.calco(("oxido_chorreado_%d" % (i % 3)) if i % 2 else "negro_chorreado_%d" % (i % 4 // 2), ((F(z) + .045) * math.cos(q), (F(z) + .045) * math.sin(q), z), (math.cos(q), math.sin(q), .106), 1.3, ancho=.5, sep=.0)
    M.calco("radiacion", (F(2.2) * math.cos(-1.1), F(2.2) * math.sin(-1.1), 2.2), (math.cos(-1.1), math.sin(-1.1), .106), .4, sep=.04); [mancha(M, (x, y, .35), t, e, sep=.005) for t, x, y, e in (("humedad", 1, -3.4, 2), ("oxido", -1.6, -2.2, 1.0), ("aceite", 3.2, 1.2, .9))]; M.eng("plato", (0, 0, H), (0, 0, 1), RANT * 2)
def antena_plato(M):
    """Reflector de 12 m: +Z es el eje de apuntado; el origen es el cruce de los ejes de giro."""
    R, z0, f, m = RANT, 2.5, 4.6, "pintura_blanca"; par = lambda r: z0 + r * r / (4 * f); n = 48; rr = [0, .5, 1.2, 2.2, 3.4, 4.7, R]
    M.torno([(r, par(r)) for r in rr[::-1]], m, n, arista=80, bd=.1); M.torno([(R, par(R)), (R + .05, par(R) - .02), (R + .02, par(R) - .1), (R, par(R) - .1)], m, n, bd=.5); M.torno([(r, par(r) - .05) for r in rr[1:]], "pintura_gris", n, arista=80)
    with M.hasta(0): [M.cuad(*[(r * math.cos(a) - e * math.sin(a), r * math.sin(a) + e * math.cos(a), par(r) + .006) for r, e in ((r0, -.012), (r1, -.012), (r1, .012), (r0, .012))], "pintura_gris", n=(0, 0, 1)) for a in np.arange(24) * TAU / 24 for r0, r1 in zip(rr[1:-1], rr[2:])]
    q = lambda r, a, z: (r * math.cos(a), r * math.sin(a), z)
    for i in range(16):  # costillas de celosia por detras
        a = TAU * (i + .5) / 16; P = [(r, par(r) - .07) for r in (1.0, 2.2, 3.4, 4.7, 5.9)]; Q = [(1.0, 1.7), (2.2, 1.95), (3.4, 2.4), (4.7, 3.2)]
        for (r0, a0), (r1, a1) in zip(Q[:-1], Q[1:]): M.barra(q(r0, a, a0), q(r1, a, a1), .035, m, 5)
        M.barra(q(*Q[-1][:1], a, Q[-1][1]), q(5.9, a, P[-1][1]), .035, m, 5); [M.barra(q(Q[k][0], a, Q[k][1]), q(P[k + 1][0], a, P[k + 1][1]), .022, m, 4) or M.barra(q(Q[k][0], a, Q[k][1]), q(P[k][0], a, P[k][1]), .022, m, 4) for k in range(4)]
        b = TAU * (i + 1.5) / 16; [M.barra(q(r, a, z), q(r, b, z), .025, m, 4) for r, z in Q[1:]]
    M.torno([(0, 1.3), (1.0, 1.3), (1.15, 1.45), (1.15, 2.2), (.9, 2.5)], "pintura_gris", 28, arista=30, bd=.6)
    for s_ in (-1, 1):  # horquilla y contrapesos
        with M.en(M=marco_pared((s_ * 1.12, 0, 0), (s_, 0, 0))): M.losa([(-.5, -2.1), (.5, -2.1), (.62, -.5), (.75, .2), (.62, 1.6), (-.62, 1.6), (-.75, .2), (-.62, -.5)], 0, .24, "pintura_blanca", bd=.6); M.cil((0, 0, .24), (0, 0, .42), .42, "pintura_naranja", 20); M.cil((0, 0, .42), (0, 0, .47), .3, "acero", 16); [M.cil((.36 * math.cos(b), .36 * math.sin(b), .42), (.36 * math.cos(b), .36 * math.sin(b), .46), .03, "acero_oscuro", 6) for b in np.arange(8) * TAU / 8]
        a, b = sorted((s_ * 1.02, s_ * 1.92)); M.caja((a, -.62, -2.9), (b, .62, -1.9), "pintura_gris_osc", ch=.04, bd=.7); M.calco("max_carga", (s_ * 1.921, 0, -2.4), (s_, 0, 0), .3); M.calco("oxido_chorreado_1", (s_ * 1.92, .4, -2.2), (s_, 0, 0), .5, sep=.004); M.barra((s_ * 1.12, .55, -.4), (s_ * .85, 1.9, 1.75), .05, "pintura_gris", 6); M.barra((s_ * 1.12, -.55, -.4), (s_ * .85, -1.9, 1.75), .05, "pintura_gris", 6)
    M.caja((-1.12, -.5, 1.3), (1.12, .5, 1.6), "pintura_gris")
    # cuadripode y alimentador
    zf = z0 + f - .5; [M.tubo([q(3.6, a, par(3.6)), q(.42, a, zf + .1)], .05, m, 7) for a in np.arange(4) * TAU / 4 + TAU / 8]; M.torno([(0, zf - .35), (.22, zf - .3), (.34, zf - .02), (.34, zf + .5), (.2, zf + .75), (0, zf + .78)], "pintura_blanca", 20, arista=30); M.torno([(0, zf - .36), (.2, zf - .31)], "pintura_negra", 20); M.torno([(.55, z0 + .06), (.4, z0 + 1.0), (.16, z0 + 1.35), (.12, z0 + 1.75), (.2, z0 + 1.95), (0, z0 + 1.95)], ["pintura_gris", "pintura_gris", "cobre", "aluminio", "pintura_negra"], 20); M.esfera(q(0, 0, zf + .86), .07, "led_rojo", 8); M.tubo([q(3.6, TAU / 8, par(3.6) + .05), q(.44, TAU / 8, zf + .16)], .02, "goma", 5)
    [M.calco("negro_chorreado_%d" % (i % 2), q(3.9, a, par(3.9)), (-math.cos(a) * .42, -math.sin(a) * .42, 1), 1.7, math.degrees(a) + 90, ancho=.7, sep=.04) for i, a in enumerate((.5, 1.7, 2.9, 4.1, 5.4))]; [M.calco("humedad_%d" % (i % 2), q(2.2, a, par(2.2)), (-math.cos(a) * .24, -math.sin(a) * .24, 1), 1.2, sep=.05) for i, a in enumerate((1.1, 3.6))]

def camara_seguimiento(M):
    """Montura de seguimiento optico: teleobjetivo grande, buscador e infrarrojo sobre un pedestal motorizado; mira hacia -Y a 25 grados."""
    g = .12; M.losa(sRR(4.4, 3.8, .2), -.3, g, "hormigon", "hormigon", bd=.5); M.col((-2.2, -1.9, -.3), (2.2, 1.9, g)); m = "pintura_blanca"; gr = "pintura_gris"
    M.torno([(.62, g), (.62, g + .05), (.5, g + .07), (.42, g + .14), (.34, 1.35), (.46, 1.42), (.46, 1.56), (.4, 1.6)], ["oxidado", "oxidado", "oxidado", m, "acero", "acero", "acero"], 28, arista=25, bd=.5); [M.cil((.55 * math.cos(a), .55 * math.sin(a), g + .05), (.55 * math.cos(a), .55 * math.sin(a), g + .11), .025, "acero_oscuro", 6) for a in np.arange(10) * TAU / 10]; M.col((-.45, -.45, 0), (.45, .45, 2.4))
    M.caja((-.3, -.05, .55), (.3, .42, 1.1), gr, ch=.02, bd=.6); M.calco("alto_voltaje", (.301, .2, .85), (1, 0, 0), .16)
    # horquilla en acimut
    M.caja((-.72, -.34, 1.6), (.72, .34, 1.86), gr, ch=.03, bd=.6)
    for s_ in (-1, 1):
        with M.en(M=marco_pared((s_ * .6, 0, 1.86), (s_, 0, 0))): M.losa([(-.3, 0), (.3, 0), (.24, .6), (.13, .84), (-.13, .84), (-.24, .6)], 0, .13, gr, bd=.6); M.cil((0, .62, .13), (0, .62, .24), .17, "pintura_naranja", 20); M.cil((0, .62, .24), (0, .62, .27), .1, "acero", 12)
    ze = 2.48
    with M.en((0, 0, ze), rx=-25):  # todo lo que apunta (hacia -Y local)
        M.caja((-.6, -.2, -.14), (.6, .2, .14), gr, ch=.02); M.caja((-.5, -.75, .14), (.5, .75, .2), gr, ch=.01)
        M.torno([(.0, .95), (.2, .95), (.24, .9), (.24, .35), (.29, .3), (.29, -.95), (.33, -1.0), (.33, -1.75), (.3, -1.75), (.3, -1.2), (0, -1.15)][::-1], ["vidrio_edificio", "pintura_negra", m, m, m, m, "pintura_naranja", m, "plastico_negro", "plastico_negro"][::-1][:10], 32, c=(-.1, 0, .52), eje=(0, 1, 0), arista=30, bd=.4)
        M.caja((-.24, .95, .38), (.04, 1.35, .66), "plastico_negro", ch=.015); M.tubo([(-.1, 1.35, .5), (-.1, 1.5, .42), (.1, 1.2, .0), (.2, .3, -.3)], .014, "goma", 6, codo=.08); M.torno([(.11, .5), (.11, -.8), (.13, -.82), (.13, -1.1), (.12, -1.1), (.12, -.9), (0, -.88)][::-1], ["vidrio_edificio", "plastico_negro", m, m, m, m][:6], 20, c=(.36, 0, .36), eje=(0, 1, 0)); M.cil((.36, .5, .36), (.36, .72, .36), .07, "plastico_negro", 14); M.caja((.24, -.6, .56), (.48, .2, .8), "pintura_gris_osc", ch=.02); M.cil((.36, -.6, .68), (.36, -.66, .68), .085, "vidrio_oscuro", 16); [M.torno([(.29, y - .03), (.315, y - .03), (.315, y + .03), (.29, y + .03)], gr, 28, c=(-.1, 0, .52), eje=(0, 1, 0)) for y in (-.5, .1)]
        M.caja((-.3, .75, -.4), (.3, 1.05, .1), "pintura_gris_osc", ch=.03, bd=.7); M.eng("camara", (-.1, -1.8, .52), (0, -1, 0), .5); M.calco("peg_ojo", (-.391, -.35, .55), (-1, 0, .1), .2); M.calco("peg_estrella", (-.40, .0, .5), (-1, 0, .1), .12, 14); M.calco("oxido_chorreado_1", (-.12, -.7, .812), (0, 0, 1), .3, 90, sep=.006); M.calco("rasponazo_0", (.0, -1.4, .84), (.2, 0, 1), .12, sep=.006)
    # asiento del operador, consola, cables, cajon, bolsas de arena
    M.tubo([(.4, .3, 1.45), (.75, .95, 1.3), (.75, .95, .95)], .035, gr, 8, codo=.2); M.caja((.53, .75, .92), (.97, 1.15, .99), "goma", ch=.02); M.caja((.55, 1.13, 1.0), (.95, 1.18, 1.4), "goma", ch=.02); M.tubo([(.3, .5, 1.7), (.62, .7, 1.62), (.62, .7, 1.5)], .02, gr, 6, codo=.1); M.caja((.42, .55, 1.5), (.82, .72, 1.78), "plastico_negro", ch=.01); M.cuad((.45, .722, 1.53), (.79, .722, 1.53), (.79, .722, 1.75), (.45, .722, 1.75), "pantalla", n=(0, 1, 0)); cajon(M, (-1.6, 1.0, g), (.9, .6, .55), 8, "contrachapado", col=True); M.caja((-1.95, -.9, g), (-1.35, -.35, g + .75), gr, ch=.02, bd=.6); M.calco("peg_rayo", (-1.65, -.901, .5), (0, -1, 0), .16); M.col((-1.95, -.9, 0), (-1.35, -.35, .9))
    [cable(M, (-1.5, -.5 + q, g + .5), (-.35, .1 + q * .4, .3), .22, .016, c, 8, 5) for q, c in ((0, "goma"), (.08, "plastico_azul"), (.16, "plastico_naranja"))]; manguera(M, (1.5, -1.0, g), .3, 4, .018, "goma", cola=[(1.95, -.7, g + .02), (1.75, .1, g + .02), (1.95, .8, g + .02), (1.2, 1.1, g + .02), (.45, .5, g + .03)]); [M.esfera((x, y, g + .08), .24, "tela_naranja", 12, esc=(1, .62, .36), eje=(math.sin(a), 0, 1)) for x, y, a in ((.3, -.85, .0), (-.35, -.8, .1), (.85, -.2, 0), (-.82, .25, .1))]
    M.barra((1.6, 1.3, g), (1.6, 1.3, 3.1), .025, "aluminio", 8); n = 8; P = [(1.6 + 1.15 * math.cos(a), 1.3 + 1.15 * math.sin(a), 2.75) for a in np.arange(n) * TAU / n]; [M.tri(P[i], P[(i + 1) % n], (1.6, 1.3, 3.15), "tela_azul" if i % 2 else "plastico_blanco", n=(0, 0, 1)) or M.tri(P[i], P[(i + 1) % n], (1.6, 1.3, 3.14), "tela_azul", n=(0, 0, -1)) for i in range(n)]; M.cil((1.6, 1.3, g), (1.6, 1.3, g + .1), .28, "hormigon", 14)
    [mancha(M, (x, y, g), t, e, sep=.004) for t, x, y, e in (("oxido", .5, -.3, .8), ("aceite", -.5, .6, .5), ("humedad", 1.2, .4, 1.2))]

def transportador(M):
    """Transportador modular de 40 x 20 m: 28 lineas de ejes por 8 filas de bogies, grupos motrices en las puntas y cubierta reforzada. 'base' = centro de la cubierta."""
    R = M.rnd; X, Y, zd = 20.0, 10.0, 2.6; nl, nf = 28, 8; Az, Am = "pintura_azul", "pintura_amarilla"; dx = 2 * (X - 1.6) / nl; dy = 2 * Y / nf
    # bogies: detalle solo en el contorno
    for i in range(nl):
        x = -X + 1.6 + (i + .5) * dx
        for j in range(nf):
            y = -Y + (j + .5) * dy; borde = j in (0, nf - 1) or i in (0, nl - 1); giro = R.uniform(-3, 3) if borde else 0
            if M.q == 2 and not borde: continue
            with M.en((x, y, 0), rz=giro):
                for s_ in (-1, 1):
                    c = (0, s_ * .52, .42)
                    if borde and M.q == 0: M.torno([(.16, -.17), (.32, -.165), (.42, -.12), (.42, .12), (.32, .165), (.16, .17)], ["pintura_gris", "goma", "goma", "goma", "pintura_gris"], 13, c=c, eje=(0, 1, 0), arista=40); M.cil((0, s_ * .52 + s_ * .1, .42), (0, s_ * .52 + s_ * .19, .42), .17, "pintura_gris", 10)
                    else: M.torno([(.0, -.17), (.42, -.17), (.42, .17), (0, .17)], ["goma"] * 3, 9 if M.q < 2 else 7, c=c, eje=(0, 1, 0), arista=20)
                if borde or M.q < 1: M.caja((-.1, -.3, .3), (.1, .3, .54), Am, bd=.7); M.viga((0, 0, .45), (.42, 0, .98), .34, .16, Am); M.viga((.42, 0, .98), (0, 0, 1.36), .36, .18, Am) if borde else None
                if borde: M.barra((-.05, 0, .55), (.1, 0, 1.3), .06, "acero", 8); M.cil((-.02, 0, 1.0), (.1, 0, 1.4), .09, Az, 10); M.cil((0, 0, 1.36), (0, 0, 1.5), .4, "pintura_gris_osc", 16 if M.q == 0 else 8)
    # largueros de los modulos y cubierta
    for j in range(nf): y = -Y + (j + .5) * dy; M.caja((-X + 1.6, y - .5, 1.5), (X - 1.6, y + .5, 1.98), Az, sin="zZ", paso=(4, None, None), bd=.6)
    [M.caja((x - .18, -Y + .15, 1.62), (x + .18, Y - .15, 1.96), "pintura_gris_osc", sin="Z") for x in np.linspace(-X + 2.2, X - 2.2, 8)]; M.plano("z", -1, 1.98, -X, -Y, X, Y, "pintura_gris_osc", 4); XJ = [-X, -13.4, -6.7, 0, 6.7, 13.4, X]
    M.plano("z", 1, zd, -X, -Y, X, Y, "chapa_diamante", 2.5)
    for s_ in (-1, 1): M.plano("y", s_, s_ * Y, -X, 1.98, X, zd, Az, 2.5, bd=.8); M.plano("x", s_, s_ * X, -Y, 1.98, Y, zd, Az, 2.5, bd=.8); M.caja((-X - .05, min(s_ * Y, s_ * (Y + .08)), 2.44), (X + .05, max(s_ * Y, s_ * (Y + .08)), 2.62), Am, bd=.8); M.caja((min(s_ * X, s_ * (X + .08)), -Y - .08, 2.44), (max(s_ * X, s_ * (X + .08)), Y + .08, 2.62), Am, bd=.8)
    with M.hasta(1):
        for x in XJ[1:-1]: M.caja((x - .035, -Y, zd - .01), (x + .035, Y, zd + .004), "hollin", sin="zxXyY", bd=0); [M.caja((x - .5, y - .16, zd), (x + .5, y + .16, zd + .035), "pintura_gris_osc", bd=.8) for y in (-8, -4, 0, 4, 8)]
        [M.caja((-X, y - .03, zd - .01), (X, y + .03, zd + .004), "hollin", sin="zxXyY", bd=0) for y in (-5, 0, 5)]
    for s_ in (-1, 1): peligro(M, (-X + .3, s_ * (Y - .28), zd), (X - .3, s_ * (Y - .28), zd), .4, paso=.6, sep=.006); [M.caja((-X + 1 + i * 4.75, min(s_ * Y, s_ * (Y + .012)), 2.05), (-X + 1.02 + i * 4.75, max(s_ * Y, s_ * (Y + .012)), 2.4), "hollin") for i in range(9)]; letras(M, "TRANSPORTADOR 01" if s_ < 0 else "TRANSPORTADOR 01", (0, s_ * Y, 2.21), (0, s_, 0), .36, "pintura_blanca", .02, .004)
    # refuerzos y apoyos en el centro, circulo de posicion
    for a in np.arange(8) * TAU / 8 + TAU / 16: x, y = 5.6 * math.cos(a), 5.6 * math.sin(a); M.caja((x - .6, y - .6, zd), (x + .6, y + .6, zd + .06), "acero", bd=.8); [M.cil((x + p * .48, y + q * .48, zd + .06), (x + p * .48, y + q * .48, zd + .11), .04, "acero_oscuro", 6) for p in (-1, 1) for q in (-1, 1)]
    circulo(M, (0, 0), 6.8, .16, "linea_blanca", zd + .005, 64, roto=.25); circulo(M, (0, 0), 1.0, .08, "linea_roja", zd + .005, 28, roto=.1); M.calco("mira", (0, 0, zd), (0, 0, 1), 1.2, sep=.007); M.eng("base", (0, 0, zd), None, 12.0); [linea(M, (x * .5, 0), (x, 0), .14, "linea_blanca", zd + .005, .3) for x in (-15.5, 15.5)]; [linea(M, (0, y * .75), (0, y), .14, "linea_blanca", zd + .005, .3) for y in (-9.2, 9.2)]
    # grupos motrices y cabinas en las puntas
    for s_ in (-1, 1):
        for y in (-4.6, 4.6):
            a, b = sorted((s_ * (X + .1), s_ * (X + 1.75))); M.caja((a, y - 2.2, .75), (b, y + 2.2, 2.35), Am if y * s_ > 0 else "pintura_naranja", ch=.05, bd=.6); [celosia_aire(M, (s_ * (X + 1.75), y + q, 1.6), (s_, 0, 0), 1.3, .9, "pintura_gris_osc", .12, .06) for q in (-1.15, .75)]; M.caja((a + .1, y - 1.9, .5), (b - .1, y + 1.9, .75), "pintura_gris_osc"); M.tubo([(s_ * (X + .9), y - 1.7, 2.35), (s_ * (X + .9), y - 1.7, 3.0), (s_ * (X + 1.1), y - 1.7, 3.15)], .07, "oxidado", 10, codo=.12); M.calco("hollin_0", (s_ * (X + .9), y - 1.2, 2.352), (0, 0, 1), .9, 90, sep=.005); M.calco("caliente", (s_ * (X + 1.752), y + 1.75, 2.05), (s_, 0, 0), .22); M.calco("oxido_chorreado_1", (s_ * (X + 1.752), y - .2, 1.3), (s_, 0, 0), .8); M.calco("inflamable", (s_ * (X + 1.752), y + 1.75, 1.7), (s_, 0, 0), .24); M.col((a, y - 2.2, .4), (b, y + 2.2, 2.4)); [M.tubo([(s_ * (X + .3), y + q, 2.2), (s_ * (X - .2), y + q, 1.75), (s_ * (X - 3.0), y + q * 1.2, 1.7)], .035, "goma", 6, codo=.2) for q in (-.3, 0, .3)]
        # cabina
        y = s_ * -8.6; a, b = sorted((s_ * (X + .1), s_ * (X + 1.7))); M.caja((a, y - .9, .8), (b, y + .9, 1.35), "pintura_blanca", ch=.04, bd=.6); [M.caja((x - .05, yy - .05, 1.35), (x + .05, yy + .05, 2.75), "pintura_blanca", bd=.6) for x in (a + .08, b - .08) for yy in (y - .82, y + .82)]; M.caja((a - .03, y - .95, 2.75), (b + .03, y + .95, 2.87), "pintura_blanca", ch=.03); M.caja((a + .06, y - .8, 1.35), (b - .06, y + .8, 2.75), "vidrio_oscuro", bd=0); M.cil((s_ * (X + .9), y, 2.87), (s_ * (X + .9), y, 3.05), .09, "led_ambar", 12); [reflector(M, (s_ * (X + 1.85), y + q, 1.1), (s_, 0, -.25), .24, luz=q > 0) for q in (-.6, .6)]; M.calco("peg_llama", (s_ * (X + 1.701), y, 1.08), (s_, 0, 0), .3); M.col((a, y - .9, .5), (b, y + .9, 2.9))
    # barandas removibles, escaleras, faros, cajas, desgaste
    for s_ in (-1, 1):
        for x0, x1 in ((-19.6, -8.4), (8.4, 19.6)): baranda(M, [(x0, s_ * (Y - .1), zd), (x1, s_ * (Y - .1), zd)], MOVIL, 1.05, 2.8, False)
        with M.en((s_ * 7.2, s_ * (Y + .16), .45), rz=180 if s_ > 0 else 0): gatera(M, zd - .45, False, w=.5, sep=.05)
        for x in (-12.5, 12.5): M.caja((x - .9, s_ * (Y + .06) - .06, 1.0), (x + .9, s_ * (Y + .06) + .06, 1.5), "pintura_gris", ch=.01); M.calco("num_%d" % (1 + (x > 0) + 2 * (s_ > 0)), (x, s_ * (Y + .121), 1.25), (0, s_, 0), .32)
        for x in (-X + .4, X - .4): M.cil((x, s_ * (Y - .4), zd), (x, s_ * (Y - .4), zd + .8), .035, "acero", 8); M.cil((x, s_ * (Y - .4), zd + .8), (x, s_ * (Y - .4), zd + 1.0), .09, "led_ambar", 12)
    M.caja((-17.6, 5.4, zd), (-15.4, 7.0, zd + 1.0), "pintura_gris", ch=.03, bd=.6); M.calco("retirar", (-16.5, 5.399, zd + .55), (0, -1, 0), .24); rollo(M, (-14.4, 6.6, zd), .45, .22, .3, "cuerda", mi="madera"); M.caja((15.0, -7.4, zd), (17.4, -6.2, zd + .16), "madera_vieja"); M.caja((15.3, -7.3, zd + .16), (17.1, -6.4, zd + .32), "madera_vieja"); cable(M, (-15.4, 5.6, zd + .3), (-6.8, 3.5, zd + .05), .0, .03, "goma", 6)
    for _ in range(22): x, y = R.uniform(-X + 1, X - 1), R.uniform(-Y + 1, Y - 1); t = R.choice(("aceite", "rasponazo", "oxido", "saltado", "humedad", "rasponazo")); mancha(M, (x, y, zd), t, R.uniform(.8, 2.4), sep=.009) if math.hypot(x, y) > 2 else None
    for s_ in (-1, 1): [M.calco("negro_chorreado_%d" % (i % 2), (R.uniform(-18, 18), s_ * (Y + .001), 2.2), (0, s_, 0), .42, sep=.004) for i in range(8)]
    M.caja((6.72, -9.3, zd), (13.38, -5.02, zd + .012), "pintura_gris", sin="z", bd=.8); M.calco("no_pisar", (10, -7.4, zd + .012), (0, 0, 1), .7, 4, sep=.004); mancha(M, (8.2, -6.4, zd + .012), "oxido", 1.6, sep=.004)
    M.col((-X, -Y, 1.4), (X, Y, zd)); M.col((-X + 1.5, -Y + .1, 0), (X - 1.5, Y - .1, 1.5))

def grua_movil(M):
    """Grua todo terreno de cinco ejes: estabilizadores afuera, contrapeso, y pluma telescopica levantada a 58 grados (gancho a la vista)."""
    N, B_, G_ = "pintura_naranja", "pintura_blanca", "pintura_gris_osc"; W = 1.42; yf, yb = -6.6, 6.2; ej = [-5.0, -3.3, .6, 2.6, 4.3]
    # chasis y ruedas (levantadas apenas: apoya en los gatos)
    M.caja((-.75, yf + 1.5, .95), (.75, yb, 1.5), G_, ch=.03, bd=.6); up = .1
    for y in ej:
        M.barra((-1.1, y, .72 + up), (1.1, y, .72 + up), .13, "acero_oscuro", 10); [neumatico(M, (s_ * 1.12, y, .72 + up), .7, .46, (s_, 0, 0), "goma", "pintura_blanca", 20) for s_ in (-1, 1)]
    for s_ in (-1, 1):
        a, b = sorted((s_ * .75, s_ * W))
        for y0, y1 in ((-2.45, -.35), (1.42, 1.78), (3.42, 3.5), (5.12, yb)): M.caja((a, y0, .8), (b, y1, 1.6), N if y0 != 1.42 else G_, ch=.03, bd=.6)
        M.caja((a, -4.58, 1.62), (b, yb, 1.7), "chapa_diamante", bd=.8)
        M.caja((min(s_ * W, s_ * (W + .012)), -2.4, 1.05), (max(s_ * W, s_ * (W + .012)), -.4, 1.25), B_); M.calco("max_carga", (s_ * (W + .001), -1.4, 1.42), (s_, 0, 0), .2, sep=.003); M.calco("oxido_chorreado_0", (s_ * (W + .001), 5.6, 1.3), (s_, 0, 0), .5, sep=.003); [M.caja((s_ * W - .03, y - .1, 1.36), (s_ * W + .03, y + .1, 1.44), "led_ambar") for y in (-2.2, 5.4)]
    # cabina de manejo
    with M.en((0, 0, 0)):
        S = lambda z, y0, y1, w: [(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)]; M.loft([S(.75, yf + .1, -5.75, 1.36), S(.9, yf, -5.75, 1.42), S(1.62, yf - .04, -5.0, 1.42), S(1.75, yf - .03, -4.6, 1.42), S(2.55, yf + .5, -4.62, 1.32), S(2.7, yf + .75, -4.75, 1.22)], N, liso=20, tapas=(True, True), bd=.5)
        M.cuad((-1.24, yf - .0, 1.82), (1.24, yf - .0, 1.82), (1.18, yf + .46, 2.5), (-1.18, yf + .46, 2.5), "vidrio_edificio", n=(0, -1, .5)); [M.cuad((s_ * 1.424, -6.35, 1.82), (s_ * 1.424, -5.0, 1.82), (s_ * 1.336, -5.0, 2.5), (s_ * 1.336, -5.98, 2.5), "vidrio_edificio", n=(s_, 0, .1)) for s_ in (-1, 1)]; M.caja((-1.3, yf - .12, .72), (1.3, yf + .12, 1.02), G_, ch=.03); M.caja((-.8, yf - .06, 1.2), (.8, yf - .02, 1.5), G_); [M.caja((s_ * 1.0 - .2, yf - .09, 1.2), (s_ * 1.0 + .2, yf - .03, 1.42), "vidrio") or M.caja((s_ * 1.0 - .19, yf - .05, 1.21), (s_ * 1.0 + .19, yf - .02, 1.41), "aluminio") for s_ in (-1, 1)]; [M.tubo([(s_ * 1.36, yf + .3, 2.2), (s_ * 1.72, yf + .1, 2.2), (s_ * 1.72, yf + .1, 1.85)], .02, G_, 6, codo=.06) or M.caja((s_ * 1.72 - .1, yf + .06, 1.7), (s_ * 1.72 + .1, yf + .12, 2.1), "plastico_negro", ch=.01) for s_ in (-1, 1)]; [M.barra((x, yf - .015, 1.86), (x + .5, yf + .16, 2.12), .012, "plastico_negro", 4) for x in (-.8, .2)]; M.cil((-.7, -5.3, 2.72), (-.7, -5.3, 2.92), .08, "led_ambar", 12); M.calco("peg_turbo", (0, yf - .043, 1.6), (0, -1, 0), .17); M.col((-1.42, yf - .1, .4), (1.42, -4.6, 2.75))
    M.caja((-1.2, -4.45, 1.7), (1.2, -3.0, 2.15), G_, ch=.03, bd=.6); celosia_aire(M, (0, -3.0, 1.95), (0, 1, 0), 1.6, .3, G_, .08, .03); M.tubo([(1.1, -3.6, 2.1), (1.1, -3.6, 2.9), (1.1, -3.45, 3.05)], .08, "oxidado", 10, codo=.1)
    # estabilizadores
    for y in (-2.75, 5.0):
        for s_ in (-1, 1): M.caja((min(0, s_ * 2.3), y - .2 + .24 * s_, 1.02), (max(0, s_ * 2.3), y + .0 + .24 * s_, 1.42), G_, bd=.7); M.caja((min(s_ * 2.2, s_ * 3.5), y - .16 + .24 * s_, 1.07), (max(s_ * 2.2, s_ * 3.5), y - .04 + .24 * s_, 1.37), "pintura_amarilla", bd=.8); c = (s_ * 3.5, y - .1 + .24 * s_); M.cil((*c, .62), (*c, 1.7), .13, "pintura_amarilla", 14); M.cil((*c, .2), (*c, .65), .085, "acero", 12); M.cil((*c, .1), (*c, .2), .3, "acero_oscuro", 16); [M.caja((c[0] - .55, c[1] - .55 + k * .37, 0), (c[0] + .55, c[1] - .2 + k * .37, .1), "madera_vieja") for k in range(3)]; peligro(M, (s_ * 2.35, y - .164 + .24 * s_, 1.08), (s_ * 3.3, y - .164 + .24 * s_, 1.08), .26, (0, -1, 0), paso=.2, sep=.003) if M.q == 0 else None; M.col((c[0] - .5, c[1] - .5, 0), (c[0] + .5, c[1] + .5, 1.7)); M.col((min(0, s_ * 3.5), y - .2 + .24 * s_, 1.0), (max(0, s_ * 3.5), y + .24 * s_, 1.42))
    # superestructura giratoria (girada 0: pluma hacia -Y pasando sobre la cabina)
    yc = 1.6; M.cil((0, yc, 1.7), (0, yc, 1.95), .95, "acero_oscuro", 32); M.torno([(.95, 1.78), (1.02, 1.8), (1.02, 1.86), (.95, 1.88)], "acero", 32, c=(0, yc, 0))
    with M.en((0, yc, 1.95), rz=0):
        M.caja((-1.0, -1.3, 0), (1.0, 2.6, .35), G_, ch=.03, bd=.6)
        for s_ in (-1, 1):
            with M.en(M=marco_pared((s_ * .5, 0, 0), (s_, 0, 0))): P = [(-.9, .35), (2.5, .35), (2.5, 1.05), (1.75, 1.62), (1.2, 1.62), (.4, .95), (-.9, .62)]; M.losa(P if s_ > 0 else [(-x, z) for x, z in P][::-1], 0, .13, N, bd=.6)
        M.caja((-1.38, 2.45, .3), (1.38, 3.5, 1.5), "pintura_gris", ch=.06, bd=.7); [M.caja((-1.39, 2.44, z), (1.39, 3.51, z + .03), "hollin") for z in (.68, 1.08)]; letras(M, "20 T", (0, 3.5, .5), (0, 1, 0), .24, B_, .02); peligro(M, (-1.3, 3.5, 1.12), (1.3, 3.5, 1.12), .32, (0, 1, 0), paso=.3, sep=.004); M.cil((-.42, 2.0, .85), (.42, 2.0, .85), .3, "acero", 20); M.cil((-.4, 2.0, .85), (.4, 2.0, .85), .36, "cuerda", 20, tapas=""); M.caja((.62, 1.0, .35), (1.35, 2.4, 1.3), N, ch=.03, bd=.6); celosia_aire(M, (1.35, 1.7, .85), (1, 0, 0), 1.0, .6, G_, .1, .03)
        # cabina de operador
        S = lambda z, y0, y1: [(-1.42, y0, z), (-.62, y0, z), (-.62, y1, z), (-1.42, y1, z)]; M.loft([S(.0, -1.75, .2), S(.55, -2.05, .2), S(1.75, -1.7, .2), S(1.85, -1.5, .1)], N, liso=20, tapas=(True, True), bd=.5); M.cuad((-1.38, -2.052, .62), (-.66, -2.052, .62), (-.66, -1.73, 1.7), (-1.38, -1.73, 1.7), "vidrio_edificio", n=(0, -1, .3)); M.cuad((-1.424, -1.9, .65), (-1.424, .05, .65), (-1.424, .05, 1.68), (-1.424, -1.6, 1.68), "vidrio_edificio", n=(-1, 0, 0)); M.cuad((-1.36, -1.55, 1.853), (-.68, -1.55, 1.853), (-.68, -.4, 1.853), (-1.36, -.4, 1.853), "vidrio_edificio", n=(0, 0, 1))
        # pluma: pivote arriba-atras, levantada 58 grados hacia -Y
        an = 58.0; piv = np.array((0, 1.45, 1.3)); d = np.array((0, -math.cos(an * RAD), math.sin(an * RAD))); u = np.array((0, math.sin(an * RAD), math.cos(an * RAD))); M.cil(piv - (.55, 0, 0), piv + (.55, 0, 0), .14, "acero", 16); sec = lambda h: [(-h * .4, -h * .32), (-h * .2, -h * .5), (h * .2, -h * .5), (h * .4, -h * .32), (h * .4, h * .5), (-h * .4, h * .5)]; T = [(0, 10.2, .92), (9.6, 16.6, .78), (16.0, 22.4, .65), (21.8, 27.6, .53)]
        for i, (a, b, h) in enumerate(T): p0, p1 = piv + d * (a - (.6 if i == 0 else 0)), piv + d * b; M.extru(sec(h), p0, p1, N if i == 0 else B_ if i % 2 == 0 else "pintura_vieja" if i == 1 else B_, u, cortes=1.2, bd=.5); M.extru(sec(h * 1.1), piv + d * (b - .35), piv + d * b, G_, u, bd=.7)
        cb = piv + d * 27.6
        for s_ in (-1, 1): M.poli3([cb - d * .1 - u * .26 + (s_ * .2, 0, 0), cb + d * .75 - u * .42 + (s_ * .2, 0, 0), cb + d * .85 + u * .1 + (s_ * .2, 0, 0), cb + d * .1 + u * .5 + (s_ * .2, 0, 0)][::s_], N); M.poli3([cb - d * .1 - u * .26 + (s_ * .18, 0, 0), cb + d * .75 - u * .42 + (s_ * .18, 0, 0), cb + d * .85 + u * .1 + (s_ * .18, 0, 0), cb + d * .1 + u * .5 + (s_ * .18, 0, 0)][::-s_], N)
        pq = cb + d * .55 - u * .15; M.cil(pq - (.16, 0, 0), pq + (.16, 0, 0), .27, "acero_oscuro", 18); pr = cb + d * .2 + u * .3; M.cil(pr - (.16, 0, 0), pr + (.16, 0, 0), .2, "acero_oscuro", 16)
        # cilindro de elevacion, cable, gancho
        q0 = np.array((0, -.75, .5)); q1 = piv + d * 6.4 - u * .5; w = _u(q1 - q0); L = np.linalg.norm(q1 - q0); M.cil(q0, q0 + w * L * .58, .21, N, 20); M.cil(q0 + w * L * .58, q1, .13, "acero", 16); M.caja(q0 - (.4, .25, .25), q0 + (.4, .25, .2), G_, ch=.02); M.caja(q1 - (.36, .2, .15), q1 + (.36, .2, .15), G_)
        for x in (-.08, .08): M.barra(np.array((x, 2.0, 1.2)), piv + d * 9.8 + u * .55 + (x, 0, 0), .012, "acero_oscuro", 4); M.barra(piv + d * 9.8 + u * .55 + (x, 0, 0), pr + u * .2 + (x, 0, 0), .012, "acero_oscuro", 4)
        zg = 9.0; hx = pq - np.array((0, .27, 0)); [M.barra((x, hx[1], hx[2]), (x, hx[1], zg + .6), .012, "acero_oscuro", 4) for x in (-.1, .1)]; M.caja((-.2, hx[1] - .22, zg), (.2, hx[1] + .22, zg + .8), "pintura_amarilla", ch=.05, bd=.7); peligro(M, (-.19, hx[1] - .22, zg + .15), (.19, hx[1] - .22, zg + .15), .5, (0, -1, 0), paso=.14, sep=.004) if M.q == 0 else None; M.tubo([(0, hx[1], zg), (0, hx[1], zg - .22), (.0, hx[1] + .2, zg - .4), (0, hx[1] + .12, zg - .66), (0, hx[1] - .14, zg - .66), (0, hx[1] - .2, zg - .46)], .055, "acero", 10, codo=.12); M.eng("gancho", (0, hx[1], zg - .62), (0, 0, -1), .3)
        s2 = piv + d * 5.2
        for s_ in (-1, 1): F = marco_pared(piv + d * 5.0 + np.array((s_ * .37, 0, 0)), (s_, 0, 0)); g_ = -an if s_ < 0 else an; M.calco("max_carga", piv + d * 3.2 + (s_ * .369, 0, 0), (s_, 0, 0), .45, -g_ if s_ > 0 else -g_, sep=.004); M.calco("oxido_chorreado_2", piv + d * 8 + (s_ * .369, 0, 0), (s_, 0, 0), .7, sep=.004); M.calco("peg_cuadros", piv + d * 6.2 + (s_ * .369, 0, 0), (s_, 0, 0), .4, -g_, sep=.004)
        M.col((-1.42, -2.0, 0), (1.42, 3.5, 1.9))
    M.col((-W, yf, .5), (W, yb, 1.7)); [mancha(M, (x, y, 1.7), t, e, sep=.004) for t, x, y, e in (("aceite", -1.05, 0, .5), ("oxido", 1.05, 3.6, .5))]

# ================================================================= lista de mallas del paquete
MODELOS = [
    Modelo("edificio_ensamblaje", edificio_ensamblaje, 6.0, (1.1, 4.2), muestras=40), Modelo("centro_control", centro_control, 3.0, (.16, .7), muestras=40), Modelo("hangar_horizontal", hangar_horizontal, 4.0, (.3, 1.3), muestras=40), Modelo("oficinas", oficinas, 2.5, (.16, .7), muestras=40),
    Modelo("torre_agua", torre_agua, 3.0, (.4, 1.4)), Modelo("esfera_propelente", esfera_propelente, 3.0, (.3, 1.0)), Modelo("tanque_horizontal", tanque_horizontal, 1.2, (.2, .7)), Modelo("planta_bombas", planta_bombas, 1.2, (.14, .6)),
    Modelo("antena_rastreo", antena_rastreo, 1.5, (.1, .4)), Modelo("antena_rastreo__plato", antena_plato, 1.2, (.1, .4), None), Modelo("camara_seguimiento", camara_seguimiento, .6, (.05, .2)),
    Modelo("farola", farola, .5, (.08, .3)), Modelo("valla", valla, .4, (.04, .3)), Modelo("caseta", caseta, .8, (.05, .22)), Modelo("generador", generador, .6, (.08, .3)),
    Modelo("camioneta", camioneta, .5, (.06, .22)), Modelo("camion_cisterna", camion_cisterna, .8, (.09, .32)), Modelo("montacargas", montacargas, .5, (.05, .2)), Modelo("transportador", transportador, 1.2, (.2, .8)), Modelo("grua_movil", grua_movil, 1.0, (.12, .5)),
    Modelo("cono", lambda M: cono(M, (0, 0, 0), rz=.01), .25, (.02, .1)), Modelo("barrera", barrera, .4, (.05, .2)),
]
if __name__ == "__main__": principal("centro", MODELOS)

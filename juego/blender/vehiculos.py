#!/usr/bin/env python3
"""Vehiculos que maneja el jugador (paquete "vehiculos"): auto_zorzal, sedan deportivo compacto, y avion_chimango, monomotor de ala alta de cuatro plazas.
Los dos son inventados. Ejes, enganches y nombres de partes: VEHICULOS.md.

La chapa no se arma con cajas: cada carroceria es una superficie continua (secciones con aristas empalmadas, interpoladas con curvas suaves) que despues se
recorta en paneles como en una fabrica, con su luz de junta, el canto redondeado y la pestana hacia adentro. Las normales salen de la superficie fina, asi que
el reflejo corre parejo aunque el recorte deje triangulos feos.

Uso:  vehiculos.py                      construye y exporta el paquete (sin oclusion: despues se mide con herramientas/oclusion.py vehiculos.imp)
      vehiculos.py ver [auto|avion]     hoja de contacto armada
      vehiculos.py tris                 triangulos por malla"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import centro as C
from centro import *
from scipy.interpolate import CubicSpline, PchipInterpolator, UnivariateSpline
from scipy.spatial import cKDTree
from scipy import sparse
from scipy.sparse.linalg import spsolve
from scipy.sparse.csgraph import connected_components
from mathutils.geometry import delaunay_2d_cdt

TMP = os.environ.get("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/vehiculos")
_n, _nn = C._u, C._uu
V3 = lambda *a: np.array(a, float)
def paso(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def cruz(a, b): return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]

# ================================================================= superficies: rejillas, recortes y cantos
class Masa(C.Masa):
    """La Masa de centro con segundo color de pintura: 'librea_auto.1' es 'librea_auto' con la mascara en 1."""
    def mi(s, m):
        if m.endswith(".1") and m not in B._mats: q = mat(m[:-2]).copy(); B._mats[m] = q; b = next(n for n in q.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); [q.node_tree.links.remove(l) for l in list(b.inputs["Base Color"].links)]; b.inputs["Base Color"].default_value = (.03, .03, .035, 1)
        return super().mi(m)
    def _malla_bl(s, nombre, L, mats, calcos=()):
        o = super()._malla_bl(nombre, L, mats, calcos); q = [i for i, m in enumerate(mats) if m.endswith(".1")]
        if q: me = o.data; n = len(me.polygons); mi, lt = np.empty(n, np.int32), np.empty(n, np.int32); me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("loop_total", lt); B._attr(me, "mascara", np.repeat(np.isin(mi, q), lt).astype(np.float32))   # cada esquina tiene su vertice
        return o
    def malla(s, M, m, bd=.12, dado=False):
        """Agrega una Malla. dado: por el reves."""
        if M is None: return
        for k in (4, 3):
            t = (M.Q[:, 3] >= 0) if k == 4 else (M.Q[:, 3] < 0)
            if t.any(): i = M.Q[t][:, :k]; i = i[:, ::-1] if dado else i; s._add(M.V[i], M.N[i] * (-1 if dado else 1), M.W[i], m, bd)
    def chapa(s, M, m="librea_auto", mc=None, bd=.06, **k):
        """Panel de chapa rematado: luz de junta, canto redondeado y pestana."""
        P, c = cantear(M, **k); s.malla(P, m, bd); s.malla(c, mc or m, bd * 2); return P, c

class Malla:
    """Malla de trabajo. V puntos, N normales, W coordenadas de recorte (metros sobre la superficie), Q caras (cuarta esquina -1 en los triangulos),
    b numero de corte que dejo a ese punto en un borde (0 = ninguno)."""
    def __init__(s, V, N, W, Q, b=None): s.V, s.N, s.W, s.Q = np.asarray(V, float), np.asarray(N, float), np.asarray(W, float), np.asarray(Q, int).reshape(-1, 4); s.b = np.zeros(len(s.V), int) if b is None else np.asarray(b, int)
    def copia(s): return Malla(s.V.copy(), s.N.copy(), s.W.copy(), s.Q.copy(), s.b.copy())
    def limpia(s):
        """Saca los puntos que no usa ninguna cara."""
        u = np.zeros(len(s.V), bool); u[s.Q[s.Q >= 0]] = True; k = np.cumsum(u) - 1; Q = np.where(s.Q >= 0, k[s.Q], -1); return Malla(s.V[u], s.N[u], s.W[u], Q, s.b[u])
    def bordes(s):
        """Aristas de una sola cara, en el sentido de la cara."""
        E = {}
        for q in s.Q:
            q = q[q >= 0]
            for a, b in zip(q, np.roll(q, -1)): E[(a, b)] = E.get((a, b), 0) + 1
        return [e for e in E if (e[1], e[0]) not in E]
def unir_m(L, tol=2e-5):
    """Junta mallas y suelda los puntos que coinciden (y miran parecido)."""
    L = [m for m in L if m is not None and len(m.Q)]; n = np.cumsum([0] + [len(m.V) for m in L]); V, N, W, b = (np.concatenate([getattr(m, k) for m in L]) for k in "VNWb"); Q = np.concatenate([np.where(m.Q >= 0, m.Q + o, -1) for m, o in zip(L, n)])
    p = cKDTree(V).query_pairs(tol, output_type="ndarray"); p = p[(N[p[:, 0]] * N[p[:, 1]]).sum(1) > .5]; _, inv = connected_components(sparse.coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), shape=(len(V),) * 2), directed=False); _, i = np.unique(inv, return_index=True); B_ = np.zeros(len(i), int); np.maximum.at(B_, inv, b); Q = np.where(Q >= 0, inv[Q], -1)
    A = np.zeros((len(i), 3)); np.add.at(A, inv, N); m = Malla(V[i], _nn(A), W[i], Q, B_); m.Q = m.Q[np.array([len(set(q[q >= 0])) >= 3 for q in m.Q])]
    for i in np.flatnonzero(m.Q[:, 3] >= 0):   # cuadros con dos esquinas soldadas: quedan triangulos
        if len(set(m.Q[i])) == 3: m.Q[i] = list(dict.fromkeys(m.Q[i].tolist())) + [-1]
    return m
def rejilla(P, N, W, dentro=None):
    """Malla de cuadros a partir de una rejilla (a, b, 3). La normal ya viene calculada; dentro: mascara (a-1, b-1) de los cuadros que existen."""
    a, b = P.shape[:2]; I = np.arange(a * b).reshape(a, b); Q = np.stack([I[:-1, :-1], I[1:, :-1], I[1:, 1:], I[:-1, 1:]], -1); Q = Q[dentro] if dentro is not None else Q.reshape(-1, 4); p = P.reshape(-1, 3); n = N.reshape(-1, 3)
    f = np.cross(p[Q[:, 2]] - p[Q[:, 0]], p[Q[:, 3]] - p[Q[:, 1]]); Q = np.where(((f * n[Q].sum(1)).sum(1) < 0)[:, None], Q[:, ::-1], Q); return Malla(p, n, W.reshape(-1, 2), Q[np.linalg.norm(f, axis=1) > 1e-9]).limpia()
def normales(P, signo=1):
    """Normales de una rejilla fina, pesadas por area."""
    e1 = P[1:, 1:] - P[:-1, :-1]; e2 = P[:-1, 1:] - P[1:, :-1]; f = np.cross(e1, e2) * signo; N = np.zeros_like(P)
    for i in (0, 1):
        for j in (0, 1): N[i:P.shape[0] - 1 + i, j:P.shape[1] - 1 + j] += f
    return _nn(N)
def _dentro(P, S):
    """Par o impar: que puntos (n,2) caen adentro del conjunto de segmentos S (m,2,2)."""
    r = np.zeros(len(P), bool); a, b = S[:, 0], S[:, 1]
    for i in range(0, len(P), 4000):
        p = P[i:i + 4000]; y = p[:, None, 1]; c = (a[None, :, 1] > y) != (b[None, :, 1] > y); d = np.where(np.abs(b[:, 1] - a[:, 1]) < 1e-15, 1e-15, b[:, 1] - a[:, 1]); x = a[None, :, 0] + (y - a[None, :, 1]) * (b - a)[None, :, 0] / d[None]; r[i:i + 4000] = ((c & (p[:, None, 0] < x)).sum(1) % 2) == 1
    return r
def _lejos(P, S):
    """Distancia de cada punto al segmento mas cercano."""
    r = np.full(len(P), 1e9); a, d = S[:, 0], S[:, 1] - S[:, 0]; l = np.maximum((d * d).sum(1), 1e-18)
    for i in range(0, len(P), 4000): p = P[i:i + 4000, None]; t = np.clip(((p - a) * d).sum(-1) / l, 0, 1); r[i:i + 4000] = np.sqrt((((p - a - t[..., None] * d) ** 2).sum(-1)).min(1))
    return r
_corte = [0]
def recortar(M, K, alzar, delta=.012, abierto=False):
    """Parte la malla en dos con el contorno K (puntos en las coordenadas W): devuelve (adentro, afuera). Los cuadros que el corte no toca quedan como estaban; la franja
    tocada se vuelve a triangular con el contorno como arista. Los puntos viejos a menos de delta del corte se descartan: sin astillas, y despues el canto se puede correr.
    alzar(w) -> (P, N): lleva puntos nuevos a la superficie. K puede salirse de la malla: esa parte no cuenta."""
    _corte[0] += 1; nc = _corte[0]; K = np.asarray(K, float); S = np.stack([K, np.roll(K, -1, 0)], 1); W = M.W; Q = M.Q; q3 = np.where(Q >= 0, Q, Q[:, :1]); D = _lejos(W, S); I = _dentro(W, S)
    toca = (D[q3] < delta).any(1) | (I[q3].any(1) & ~I[q3].all(1))
    # cuadros atravesados sin que ninguna esquina quede cerca
    lo, hi = W[q3].min(1) - 1e-6, W[q3].max(1) + 1e-6; T = np.linspace(0, 1, 5)[:-1]; kk = (S[:, :1] + (S[:, 1:] - S[:, :1]) * T[None, :, None]).reshape(-1, 2)
    for i in np.flatnonzero(~toca): toca[i] = bool(((kk >= lo[i]) & (kk <= hi[i])).all(1).any())
    if not toca.any(): return (M, Malla(M.V[:0], M.N[:0], W[:0], Q[:0])) if I[q3].all() else (Malla(M.V[:0], M.N[:0], W[:0], Q[:0]), M)
    ent = ~toca & I[q3].all(1); afu = ~toca & ~I[q3].any(1); R = Malla(M.V, M.N, W, Q[toca], M.b); E = R.bordes(); usados = sorted({i for e in E for i in e} | {i for i in np.unique(q3[toca]) if D[i] >= delta}); ix = {v: k for k, v in enumerate(usados)}
    nb = len(usados); P2 = [Vector(W[i]) for i in usados] + [Vector(p) for p in K]; A = [(ix[a], ix[b]) for a, b in E] + ([(nb + i, nb + (i + 1) % len(K)) for i in range(len(K))])
    v2, _, f2, ov, _, _ = delaunay_2d_cdt(P2, A, [], 0, 1e-7, True); v2 = np.array([p[:] for p in v2]); f2 = np.array([f for f in f2 if len(f) == 3]); ce = v2[f2].mean(1); ES = np.array([[W[a], W[b]] for a, b in E]); f2 = f2[_dentro(ce, ES)]; ce = v2[f2].mean(1); a2 = cruz(v2[f2[:, 1]] - v2[f2[:, 0]], v2[f2[:, 2]] - v2[f2[:, 0]]); f2 = f2[np.abs(a2) > 1e-9]; ce = v2[f2].mean(1); ad = _dentro(ce, S)
    n0 = len(M.V); mapa = np.full(len(v2), -1); nue = []
    for i, o in enumerate(ov):
        v = [k for k in o if k < nb]
        if v: mapa[i] = usados[v[0]]
        else: mapa[i] = n0 + len(nue); nue.append(i)
    V, N, W2, b = M.V, M.N, W, M.b.copy(); cor = np.zeros(len(v2), bool)
    for i, o in enumerate(ov): cor[i] = any(k >= nb for k in o)
    sobre = _lejos(v2, S) < 1e-6; b[mapa[sobre & (mapa < n0) & (mapa >= 0)]] = nc
    if nue: p, n = alzar(v2[nue]); V, N, W2, b = np.concatenate([V, p]), np.concatenate([N, n]), np.concatenate([W, v2[nue]]), np.concatenate([b, np.where(sobre[nue], nc, 0)])
    # sentido de los triangulos: el mismo que tenian los cuadros en el plano de recorte
    s0 = np.sign(np.median(cruz(W[q3[:, 1]] - W[q3[:, 0]], W[q3[:, 2]] - W[q3[:, 0]]))); T3 = f2.copy(); a2 = cruz(v2[f2[:, 1]] - v2[f2[:, 0]], v2[f2[:, 2]] - v2[f2[:, 0]]); m = np.sign(a2) != s0; T3[m] = T3[m][:, ::-1]; T3 = np.concatenate([mapa[T3], np.full((len(T3), 1), -1)], 1)
    return Malla(V, N, W2, np.concatenate([Q[ent], T3[ad]]), b).limpia(), Malla(V, N, W2, np.concatenate([Q[afu], T3[~ad]]), b).limpia()
def lazos(E):
    """Encadena aristas dirigidas en caminos o lazos."""
    sig = {}; pre = {}
    for a, b in E: sig.setdefault(a, []).append(b); pre[b] = a
    R = []
    while sig:
        ini = next((a for a in sig if a not in pre), None); ini = next(iter(sig)) if ini is None else ini; c = [ini]
        while c[-1] in sig:
            a = c[-1]; b = sig[a].pop(0)
            if not sig[a]: del sig[a]
            pre.pop(b, None); c.append(b)
            if b == ini: break
        R.append(c)
    return R
def cantear(M, luz=.0035, r=.0025, fondo=.014, filtro=None, k=1, angulo=90, saque=0.0):
    """Remata los bordes de un panel: lo achica media luz de junta, redondea el canto y baja una pestana. Devuelve (panel, canto), el canto como malla aparte (puede ir de
    otro material). filtro(P) elige que puntos del borde se rematan (por defecto todos menos los del plano de simetria). angulo: cuanto dobla el canto; saque: cuanto se abre la pestana hacia afuera."""
    E = [e for e in M.bordes() if not (abs(M.V[e[0], 0]) < 1e-6 and abs(M.V[e[1], 0]) < 1e-6)]
    if filtro is not None: f = filtro(M.V); E = [e for e in E if f[e[0]] and f[e[1]]]
    V = M.V.copy(); PV, PN, PW, PQ = [], [], [], []; o = 0
    for c in lazos(E):
        cer = c[0] == c[-1]; c = np.array(c[:-1] if cer else c); n = len(c)
        if n < 2: continue
        P, N = M.V[c], M.N[c]; d = np.diff(np.concatenate([P, P[:1]]) if cer else P, axis=0); L = np.linalg.norm(d, axis=1); d = d / np.maximum(L, 1e-12)[:, None]; m = len(d)
        nm = N if cer else N[:-1]; nm = _nn(nm + np.roll(N, -1, 0)[:m]); f = _nn(np.cross(d, nm))   # hacia afuera del panel, por tramo
        a, b = (np.roll(f, 1, 0), f) if cer else (np.concatenate([f[:1], f]), np.concatenate([f, f[-1:]])); t = a + b; q = (t * t).sum(1); t = t * (2 / np.maximum(q, 1.2))[:, None]; t = np.where((np.linalg.norm(t, axis=1) > 1.55)[:, None], _nn(t) * 1.55, t)
        for j in range(n):
            if abs(P[j, 0]) < 1e-6 and not cer and j in (0, n - 1): t[j, 0] = 0; t[j] = _n(t[j])
        t -= N * (t * N).sum(1)[:, None]; e = luz / 2 + r; b0 = P - t * e; V[c] = b0; u = _nn(t); A = []; ar = np.radians(np.linspace(0, angulo, k + 1))
        for g in ar: A.append((b0 + t * (r * math.sin(g)) - N * (r * (1 - math.cos(g))), N * math.cos(g) + u * math.sin(g)))
        g = ar[-1]; p, w = A[-1]; ba = -N * math.sin(g) + u * math.cos(g)
        if fondo > 0: A.append((p + ba * fondo + t * saque, w))
        pf = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array([x[0] for x in A]), axis=0), axis=-1).mean(1))]); s_ = np.concatenate([[0], np.cumsum(L)])[:n]; h = len(A)
        for (p, w), z in zip(A, pf): PV.append(p); PN.append(w); PW.append(np.stack([s_, 0 * s_ + z], 1))
        I = o + np.arange(n * h).reshape(h, n); j0 = np.arange(n if cer else n - 1); j1 = (j0 + 1) % n
        for i in range(h - 1): PQ.append(np.stack([I[i][j1], I[i][j0], I[i + 1][j0], I[i + 1][j1]], 1))
        o += n * h
    P = Malla(V, M.N, M.W, M.Q, M.b); return (P, Malla(np.concatenate(PV), np.concatenate(PN), np.concatenate(PW), np.concatenate(PQ))) if PV else (P, None)

def redondear(K, r, n=3):
    """Redondea las puntas de un poligono 2D. r: radio o lista por vertice."""
    K = [np.asarray(p, float) for p in K]; m = len(K); R = list(r) if isinstance(r, (list, tuple)) else [r] * m; O = []
    for i in range(m):
        a, b, c = K[i - 1], K[i], K[(i + 1) % m]; u, v = a - b, c - b; lu, lv = np.linalg.norm(u), np.linalg.norm(v); u, v = u / lu, v / lv; an = math.acos(float(np.clip(u @ v, -1, 1)))
        if R[i] <= 0 or an > math.pi - .03: O.append(b); continue
        t = min(R[i] / math.tan(an / 2), lu * .48, lv * .48); p, q = b + u * t, b + v * t
        for k in range(n + 1): s_ = k / n; O.append((p * (1 - s_) + b * s_) * (1 - s_) + (b * (1 - s_) + q * s_) * s_)
    return np.array(O)
def densificar(K, h, cerrado=True):
    """Agrega puntos para que ningun tramo pase de h."""
    K = np.asarray(K, float); O = []; m = len(K)
    for i in range(m if cerrado else m - 1): a, b = K[i], K[(i + 1) % m]; n = max(1, math.ceil(np.linalg.norm(b - a) / h - 1e-6)); O += [a + (b - a) * j / n for j in range(n)]
    if not cerrado: O.append(K[-1])
    return np.array(O)
def curva(P, h, cerrado=False, liso=True):
    """Curva suave que pasa por los puntos (2D o 3D), muestreada cada h metros."""
    P = np.asarray(P, float)
    if cerrado: P = np.concatenate([P, P[:1]])
    if len(P) < 3: return densificar(P, h, False)
    s = np.concatenate([[0], np.cumsum(np.sqrt(np.linalg.norm(np.diff(P, axis=0), axis=1)))]); f = CubicSpline(s, P, bc_type="periodic" if cerrado else "natural"); x = np.linspace(0, s[-1], 40 * len(P)); Y = f(x); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Y, axis=0), axis=1))]); n = max(2, math.ceil(l[-1] / h)); r = f(np.interp(np.linspace(0, l[-1], n + 1), l, x)); return r[:-1] if cerrado else r

def secciones(Q, t, c, m, k):
    """Superficie por secciones con aristas empalmadas. Q (u, J, 3): vertices del poligono de cada estacion, de abajo hacia arriba; t (u, J): largo del empalme a cada lado del vertice; c (u, J-1): panza de cada
    tramo (positiva hacia afuera); m: divisiones de cada tramo; k: divisiones de cada empalme. Devuelve (P, donde empieza cada tramo, donde termina)."""
    J = Q.shape[1]; Tu = np.gradient(Q, axis=0); d = np.diff(Q, axis=1); L = np.linalg.norm(d, axis=2); d = d / np.maximum(L, 1e-9)[..., None]; w = _nn(np.cross(d, _nn((Tu[:, :-1] + Tu[:, 1:]) / 2)))
    t = t.copy(); t[:, 0] = t[:, -1] = 0; t[:, 1:-1] = np.minimum(t[:, 1:-1], np.minimum(L[:, :-1], L[:, 1:]) * .47); A = Q[:, :-1] + d * t[:, :-1, None]; B_ = Q[:, 1:] - d * t[:, 1:, None]; Mi = (A + B_) / 2 + w * (2 * c)[..., None]; ta, tb = _nn(Mi - A), _nn(B_ - Mi); O, i0, i1 = [], [], []; n = 0
    for j in range(J - 1):
        if j and k[j]:
            a, b, u, v = B_[:, j - 1], A[:, j], tb[:, j - 1], ta[:, j]; ch = np.linalg.norm(b - a, axis=1); an = np.arccos(np.clip((u * v).sum(1), -1, 1)); h = (ch / 3 / np.cos(an / 4) ** 2)[:, None]
            for q in range(1, k[j]): s = q / k[j]; O.append(a * (1 - s) ** 3 + (a + u * h) * 3 * s * (1 - s) ** 2 + (b - v * h) * 3 * s * s * (1 - s) + b * s ** 3); n += 1
        i0.append(n)
        for q in range(0 if (j == 0 or k[j]) else 1, m[j] + 1): s = q / m[j]; O.append(A[:, j] * (1 - s) ** 2 + Mi[:, j] * 2 * s * (1 - s) + B_[:, j] * s * s); n += 1
        i1.append(n - 1)
        if j and not k[j]: i0[-1] = n - 1 - m[j]
    return np.stack(O, 1), i0, i1

class Piel:
    """Superficie de referencia: rejilla fina con sus normales y coordenadas de recorte separables (u, v en metros)."""
    def __init__(s, P, N, u, v): s.P, s.N, s.u, s.v = P, N, u, v; s.G = np.stack(np.meshgrid(u, v, indexing="ij"), -1)
    def __call__(s, w):
        """Punto y normal en las coordenadas de recorte w (n, 2)."""
        w = np.asarray(w, float).reshape(-1, 2); a, b = s.P.shape[:2]; i = np.interp(w[:, 0], s.u, np.arange(a)); j = np.interp(w[:, 1], s.v, np.arange(b)); i0, j0 = np.minimum(i.astype(int), a - 2), np.minimum(j.astype(int), b - 2); f, g = (i - i0)[:, None], (j - j0)[:, None]
        B_ = lambda A: A[i0, j0] * (1 - f) * (1 - g) + A[i0 + 1, j0] * f * (1 - g) + A[i0 + 1, j0 + 1] * f * g + A[i0, j0 + 1] * (1 - f) * g
        return B_(s.P), _nn(B_(s.N))
    def en(s, p, ejes=(0, 1, 2), region=None):
        """Coordenadas de recorte de los puntos p, dados solo en los ejes pedidos: (1, 2) = visto de costado, (0, 2) = de frente. region: mascara (u, v) de la rejilla donde buscar."""
        ejes = list(ejes); p = np.asarray(p, float).reshape(-1, len(ejes)); a, b = s.P.shape[:2]; R = np.ones((a, b), bool) if region is None else np.broadcast_to(region, (a, b)); I = np.argwhere(R); X = s.P[R][:, ejes]; _, k = cKDTree(X).query(p); I = I[k]; w = np.stack([s.u[I[:, 0]], s.v[I[:, 1]]], 1); h = 1e-3
        for _ in range(6):   # Newton sobre la superficie
            q = s(w)[0][:, ejes]; Ju = (s(w + (h, 0))[0][:, ejes] - s(w - (h, 0))[0][:, ejes]) / (2 * h); Jv = (s(w + (0, h))[0][:, ejes] - s(w - (0, h))[0][:, ejes]) / (2 * h); e = p - q; a11, a12, a22 = (Ju * Ju).sum(1) + 1e-9, (Ju * Jv).sum(1), (Jv * Jv).sum(1) + 1e-9; r1, r2 = (Ju * e).sum(1), (Jv * e).sum(1); D = np.maximum(a11 * a22 - a12 * a12, 1e-12)
            w = w + np.clip(np.stack([(a22 * r1 - a12 * r2) / D, (a11 * r2 - a12 * r1) / D], 1), -.03, .03); w[:, 0] = np.clip(w[:, 0], s.u[0], s.u[-1]); w[:, 1] = np.clip(w[:, 1], s.v[0], s.v[-1])
        return w

def membrana(K, zK, sK, z0, paso_=.015, pega=.004, margen=.045):
    """Techo de un contorno K visto de arriba (mitad derecha, x >= 0): z = z0(x, y) + correccion. En el contorno la correccion lleva a la altura zK y a la pendiente sK (dz/dx, dz/dy) del panel vecino (donde zK
    es nan manda z0); adentro es la mas suave posible, asi que se conserva el modelado de z0. Devuelve una Piel con u = x, v = y."""
    x = np.arange(0, K[:, 0].max() + margen + paso_, paso_); y = np.arange(K[:, 1].min() - margen, K[:, 1].max() + margen + paso_, paso_); X, Y = np.meshgrid(x, y, indexing="ij"); G = np.stack([X, Y], -1).reshape(-1, 2); S = np.stack([K, np.roll(K, -1, 0)], 1); ad = _dentro(np.where(G[:, :1] < 1e-9, G + (1e-6, 0), G), S); ex = z0(G[:, 0], G[:, 1])
    d, i = cKDTree(K).query(G); cerca = np.isfinite(zK[i]) & (d < margen); w = np.where(cerca, zK[i] + ((G - K[i]) * np.nan_to_num(sK[i])).sum(1) - ex, 0.0); a, b = X.shape; ix = np.arange(a * b).reshape(a, b); libre = ad.copy(); num = np.full(a * b, -1); num[libre] = np.arange(libre.sum()); I, J = np.meshgrid(np.arange(a - 1), np.arange(1, b - 1), indexing="ij"); I, J = I.ravel(), J.ravel(); e = lambda i_, j_: ix[np.abs(i_), j_]   # x < 0 es el espejo
    F, Cc, D, r, f = [], [], [], np.zeros(0), 0
    for t, c in (((e(I, J), e(I + 1, J), e(I - 1, J)), (-2, 1, 1)), ((e(I, J), e(I, J + 1), e(I, J - 1)), (-2, 1, 1)), ((e(I + 1, J + 1), e(I - 1, J - 1), e(I + 1, J - 1), e(I - 1, J + 1)), (.354, .354, -.354, -.354))):
        T = np.stack(t, 1); ok = (num[T] >= 0).any(1); T = T[ok]; Co = np.broadcast_to(np.array(c, float), T.shape); q = num[T] >= 0; fi = f + np.broadcast_to(np.arange(len(T))[:, None], T.shape); F.append(fi[q]); Cc.append(num[T][q]); D.append(Co[q]); r = np.concatenate([r, -np.where(q, 0, Co * w[T]).sum(1)]); f += len(T)
    n = int(libre.sum()); F.append(f + np.arange(n)); Cc.append(np.arange(n)); D.append(np.full(n, pega)); r = np.concatenate([r, np.zeros(n)]); f += n
    A = sparse.csr_matrix((np.concatenate(D), (np.concatenate(F), np.concatenate(Cc))), shape=(f, n)); z = w.copy(); z[libre] = spsolve((A.T @ A).tocsc(), A.T @ r); P = np.stack([X, Y, (z + ex).reshape(a, b)], -1); gx, gy = np.gradient(P[..., 2], x, y); gx[0] = 0; return Piel(P, _nn(np.stack([-gx, -gy, np.ones_like(gx)], -1)), x, y)
def tapa(K, piel, h=.05, delta=None, lineas=()):
    """Malla de triangulos y cuadros adentro del contorno K (coordenadas de recorte de la piel): rejilla pareja de paso h recortada contra K. lineas: columnas extra en x."""
    a, b = K.min(0) - h * .5, K.max(0) + h * .5; x = np.unique(np.concatenate([np.linspace(max(0, a[0]), b[0], max(2, math.ceil((b[0] - max(0, a[0])) / h) + 1)), lineas])); y = np.linspace(a[1], b[1], max(2, math.ceil((b[1] - a[1]) / h) + 1)); W = np.stack(np.meshgrid(x, y, indexing="ij"), -1); p, n = piel(W.reshape(-1, 2)); M = rejilla(p.reshape(*W.shape[:2], 3), n.reshape(*W.shape[:2], 3), W); return recortar(M, K, piel, delta or h * .35)[0]

# ================================================================= AUTO: superficies
# La mitad derecha del auto es una sola piel que da la vuelta: columnas desde el centro del frente, por la esquina y el costado, hasta el centro de la cola; filas desde el zocalo hasta el borde de los
# techos (capo, parabrisas, techo, luneta, baul). Cada fila se define por puntos en algunas columnas y se interpola suave; entre filas hay tramos con panza y aristas empalmadas.
COL = np.cumsum([0, .22, .20, .165, .145, .155, .18, .20, .24, .24, .18, .17, .25, .30, .35, .35, .35, .27, .22, .21, .20, .22, .145, .15, .18, .20, .20])
FILAS = [   # {columna: (x, y, z)}
    {0: (0, 2.06, .172), 2: (.42, 2.035, .172), 3: (.57, 1.985, .172), 4: (.69, 1.90, .172), 5: (.765, 1.80, .172), 6: (.795, 1.70, .172), 8: (.80, 1.34, .165), 10: (.80, .92, .166), 12: (.80, .5, .167), 14: (.80, -.15, .169), 16: (.80, -.85, .171), 17: (.80, -1.12, .173), 18: (.80, -1.34, .178), 20: (.79, -1.74, .212), 21: (.755, -1.90, .228), 22: (.68, -2.02, .235), 24: (.40, -2.10, .24), 26: (0, -2.12, .24)},
    {0: (0, 2.125, .195), 2: (.43, 2.098, .195), 3: (.595, 2.04, .195), 4: (.728, 1.94, .195), 5: (.812, 1.82, .20), 6: (.85, 1.705, .205), 8: (.868, 1.34, .202), 10: (.862, .92, .202), 12: (.860, .5, .203), 14: (.860, -.15, .205), 16: (.861, -.85, .208), 17: (.864, -1.12, .210), 18: (.868, -1.34, .216), 20: (.848, -1.73, .25), 21: (.80, -1.90, .268), 22: (.712, -2.035, .28), 24: (.41, -2.155, .285), 26: (0, -2.175, .285)},
    {0: (0, 2.178, .30), 2: (.44, 2.150, .30), 3: (.612, 2.093, .30), 4: (.752, 1.985, .305), 5: (.838, 1.845, .31), 6: (.875, 1.71, .315), 8: (.897, 1.34, .312), 10: (.888, .92, .312), 12: (.885, .5, .313), 14: (.885, -.15, .315), 16: (.888, -.85, .318), 17: (.892, -1.12, .324), 18: (.898, -1.34, .345), 20: (.878, -1.735, .40), 21: (.835, -1.91, .42), 22: (.742, -2.065, .43), 24: (.42, -2.205, .435), 26: (0, -2.228, .435)},
    {0: (0, 2.208, .47), 2: (.445, 2.178, .475), 3: (.622, 2.12, .485), 4: (.763, 2.006, .50), 5: (.847, 1.86, .515), 6: (.880, 1.72, .53), 8: (.898, 1.34, .57), 10: (.879, .92, .585), 12: (.872, .5, .59), 14: (.871, -.15, .60), 16: (.878, -.85, .61), 18: (.900, -1.34, .625), 20: (.886, -1.74, .64), 21: (.845, -1.922, .65), 22: (.752, -2.085, .655), 24: (.425, -2.225, .66), 26: (0, -2.25, .66)},
    {0: (0, 2.172, .655), 2: (.44, 2.140, .662), 3: (.605, 2.085, .674), 4: (.74, 1.982, .692), 5: (.825, 1.855, .712), 6: (.862, 1.735, .735), 7: (.882, 1.575, .765), 8: (.893, 1.34, .798), 10: (.886, .92, .832), 12: (.884, .5, .852), 14: (.884, -.15, .873), 16: (.888, -.85, .893), 18: (.896, -1.34, .905), 19: (.891, -1.55, .908), 20: (.873, -1.75, .905), 21: (.825, -1.92, .90), 22: (.73, -2.055, .897), 24: (.42, -2.168, .90), 26: (0, -2.19, .90)},
    {0: (0, 2.150, .688), 2: (.435, 2.116, .697), 3: (.593, 2.06, .712), 4: (.72, 1.96, .733), 5: (.80, 1.84, .757), 6: (.834, 1.727, .783), 7: (.852, 1.573, .815), 8: (.860, 1.34, .850), 10: (.862, .92, .884), 12: (.863, .5, .903), 14: (.862, -.15, .923), 16: (.862, -.85, .943), 18: (.860, -1.34, .958), 19: (.852, -1.55, .962), 20: (.83, -1.74, .966), 21: (.777, -1.905, .985), 22: (.69, -2.03, 1.01), 24: (.40, -2.135, 1.035), 26: (0, -2.158, 1.04)},
    {0: (0, 2.130, .706), 2: (.425, 2.095, .716), 3: (.573, 2.038, .732), 4: (.69, 1.942, .754), 5: (.755, 1.83, .778), 6: (.783, 1.72, .805), 7: (.795, 1.57, .836), 8: (.80, 1.34, .868), 10: (.808, .92, .908), 12: (.813, .5, .933), 14: (.810, -.15, .956), 16: (.80, -.85, .982), 18: (.788, -1.34, .998), 19: (.775, -1.55, 1.0), 20: (.752, -1.73, 1.0), 21: (.71, -1.882, 1.012), 22: (.64, -2.0, 1.028), 24: (.385, -2.11, 1.05), 26: (0, -2.135, 1.056)},
    {0: (0, 2.108, .721), 2: (.41, 2.072, .731), 3: (.548, 2.018, .748), 4: (.65, 1.927, .769), 5: (.702, 1.82, .793), 6: (.725, 1.715, .819), 7: (.735, 1.565, .849), 8: (.742, 1.34, .880), 9: (.754, 1.10, .912), 10: (.757, .92, .950), 11: (.730, .75, 1.035), 12: (.664, .5, 1.192), 13: (.606, .2, 1.342), 14: (.594, -.15, 1.393), 15: (.594, -.5, 1.390), 16: (.583, -.85, 1.347), 17: (.575, -1.12, 1.262), 18: (.588, -1.34, 1.172), 19: (.622, -1.55, 1.085), 20: (.655, -1.73, 1.026), 21: (.642, -1.858, 1.026), 22: (.59, -1.97, 1.038), 24: (.37, -2.085, 1.056), 26: (0, -2.108, 1.060)},
    {0: (0, 2.075, .737), 2: (.395, 2.04, .748), 3: (.518, 1.99, .763), 4: (.605, 1.907, .784), 5: (.648, 1.81, .808), 6: (.667, 1.71, .833), 7: (.678, 1.56, .861), 8: (.688, 1.34, .891), 9: (.700, 1.10, .925), 10: (.700, .92, .968), 11: (.670, .75, 1.058), 12: (.606, .5, 1.213), 13: (.547, .2, 1.364), 14: (.533, -.15, 1.415), 15: (.533, -.5, 1.412), 16: (.523, -.85, 1.370), 17: (.516, -1.12, 1.285), 18: (.530, -1.34, 1.194), 19: (.564, -1.55, 1.105), 20: (.598, -1.73, 1.042), 21: (.587, -1.85, 1.037), 22: (.543, -1.945, 1.046), 24: (.355, -2.045, 1.058), 26: (0, -2.068, 1.060)}]
#        empalme de cada fila (largo a cada lado) por columna, y panza de cada tramo
EMP = [{0: 0}, {0: .018, 8: .02, 26: .02}, {0: .05, 6: .045, 10: .04, 16: .04, 20: .035, 26: .04}, {0: .08, 6: .10, 10: .14, 17: .14, 20: .06, 22: .018, 26: .018}, {0: .03, 5: .026, 8: .018, 18: .018, 21: .026, 26: .035}, {0: .05, 7: .05, 10: .028, 18: .03, 21: .05, 26: .022}, {0: .05, 8: .05, 11: .014, 16: .014, 17: .035, 18: .06, 20: .05, 26: .02}, {0: .05, 8: .05, 11: .034, 14: .036, 18: .034, 20: .05, 26: .02}, {0: 0}]
PAN = [{0: .004}, {0: .007, 26: .008}, {0: .003, 6: .002, 10: -.003, 17: -.003, 20: .003, 26: .006}, {0: .006, 5: .004, 8: 0, 10: -.006, 16: -.006, 18: 0, 21: .004, 26: .004}, {0: .0004, 8: .001, 18: .001, 22: .001, 26: -.007}, {0: .0003, 8: .001, 18: .002, 21: .0006, 26: .0004}, {0: .0002, 8: .0008, 10: .003, 12: .013, 16: .013, 18: .008, 20: .0015, 26: .0002}, {0: .0002, 10: .0008, 14: .002, 18: .001, 26: .0002}]
def tenso(X, Y, u, lam=2e-7, signo=None):
    """Curva pareja por los puntos (X, Y) evaluada en la grilla uniforme u: minimos cuadrados con castigo a la variacion de curvatura, asi los milimetros de error de los puntos tecleados no se ven en el reflejo.
    signo: +1 / -1 por componente = simetria par / impar en los dos extremos (la carroceria cruza el plano x = 0 a escuadra)."""
    Y = np.asarray(Y, float); Y = Y[:, None] if Y.ndim == 1 else Y; n = len(u); h = u[1] - u[0]; O = np.zeros((n, Y.shape[1])); j = np.clip(((X - u[0]) / h).astype(int), 0, n - 2); f = (X - u[0]) / h - j; m = len(X); w = np.where((np.arange(m) == 0) | (np.arange(m) == m - 1), 30.0, 1.0)
    for c in range(Y.shape[1]):
        sg = 0 if signo is None else signo[c]; F, C_, D = [], [], []; k = 0
        for i in range(-1 if sg else 1, n - 1 if sg else n - 2):   # tercera diferencia centrada entre i y i+1
            for d, q in ((-1, -1.), (0, 3.), (1, -3.), (2, 1.)):
                g = i + d
                if g < 0: g, q = -g, q * sg
                if g > n - 1: g, q = 2 * (n - 1) - g, q * sg
                F.append(k); C_.append(g); D.append(q * math.sqrt(lam * h) / h ** 3)
            k += 1
        F = np.concatenate([F, k + np.arange(m), k + np.arange(m)]); C_ = np.concatenate([C_, j, j + 1]); D = np.concatenate([D, (1 - f) * w, f * w]); A = sparse.csr_matrix((D, (F, C_)), shape=(k + m, n)); O[:, c] = spsolve((A.T @ A).tocsc(), A.T @ np.concatenate([np.zeros(k), Y[:, c] * w]))
    return O
def _col(d, u):
    """Valores dados por columna, llevados a la grilla u (tres coordenadas: curva pareja; numeros sueltos: interpolacion monotona)."""
    k = sorted(d); X = COL[k]; Y = np.array([d[i] for i in k], float)
    if len(k) == 1: return np.broadcast_to(Y[0], (*np.shape(u), *np.shape(Y[0]))).copy()
    return PchipInterpolator(X, Y)(u) if Y.ndim == 1 else tenso(X, Y, u, signo=(-1, 1, 1))
EJE, RR, AW = 1.34, .322, .368     # distancia de los ejes al centro, radio de la rueda, radio del pasarruedas
MD, KD = (1, 1, 2, 3, 1, 1, 3, 1), (0, 1, 2, 2, 2, 2, 2, 2)     # divisiones de cada tramo y de cada empalme en el nivel 0
class PielLado(Piel):
    """La piel del costado. Junto a la boca de cada pasarruedas sobresale un labio que se apaga en cinco centimetros (se calcula en cada punto: no depende de la rejilla)."""
    LAB, ANCHO, ALTO = .013, .052, .0095
    def __call__(s, w):
        P, N = super().__call__(w); y, z = P[:, 1], P[:, 2]; ye = np.where(y > 0, EJE, -EJE); g = np.stack([0 * y, y - ye, np.maximum(z - RR, 0)], 1); r = np.linalg.norm(g, axis=1); d = r - AW; q = (P[:, 0] > .6) & (d < s.ANCHO)
        if q.any(): t = np.clip((d - s.LAB) / (s.ANCHO - s.LAB), 0, 1); h = s.ALTO * (1 - t * t * (3 - 2 * t)) * q; dh = -s.ALTO * 6 * t * (1 - t) / (s.ANCHO - s.LAB) * q; g = g / np.maximum(r, 1e-6)[:, None] * dh[:, None]; P = P + N * h[:, None]; N = _nn(N - (g - N * (g * N).sum(1)[:, None]))
        return P, N
    def cols(s, a, b): return ((s.u >= COL[a] - 1e-6) & (s.u <= COL[b] + 1e-6))[:, None]
    def lat(s, P): """Puntos vistos de costado (y, z)."""; return s.en(P, (1, 2), s.cols(4, 22))
    def fre(s, P): """Puntos vistos de frente (x, z)."""; return s.en(P, (0, 2), s.cols(0, 5))
    def tra(s, P): """Puntos vistos de atras (x, z)."""; return s.en(P, (0, 2), s.cols(21, 26))
    def mix(s, P): """Puntos sueltos: ('l', y, z), ('f', x, z), ('t', x, z) o ('u', columna, fila)."""; F = dict(l=s.lat, f=s.fre, t=s.tra); return np.array([(np.interp(p[1], np.arange(27), COL), s.fila(p[2])) if p[0] == "u" else F[p[0]]([p[1:]])[0] for p in P])
    def fila(s, j):
        """Coordenada v de la fila j (con decimales: entre filas)."""
        c = [0.0] + [s.v[(s.i1[k - 1] + s.i0[k]) // 2] for k in range(1, 8)] + [s.v[-1]]; return np.interp(j, np.arange(9), c)
def piel_lado(fu=.012, f=4):
    """La piel del costado en fino, y las filas de la malla del nivel 0 (indices de v)."""
    n = int(round(COL[-1] / fu)); u = np.linspace(0, COL[-1], n + 1); Q = np.stack([_col(r, u) for r in FILAS], 1); Q[[0, -1], :, 0] = 0; t = np.stack([_col(e, u) for e in EMP], 1); c = np.stack([_col(p, u) for p in PAN], 1)
    P, i0, i1 = secciones(Q, t, c, [m * f for m in MD], [k * f for k in KD]); P[[0, -1], :, 0] = 0; N = normales(P); N *= np.sign(N[n // 2, P.shape[1] // 3, 0]); N[[0, -1], :, 0] = 0; N = _nn(N)
    L = np.linalg.norm(np.diff(P, axis=1), axis=2); v = np.concatenate([[0], np.cumsum(np.maximum(np.percentile(L, 60, axis=0), 2e-4))]); S = PielLado(P, N, u, v); S.i0, S.i1, S.fil = i0, i1, np.arange(0, P.shape[1], f); return S
def contorno_techo(S, y0, y1, frente, n=None):
    """Borde de arriba de la piel entre dos y (por el costado), con altura y pendiente: (xy, z, pendiente)."""
    b = S.P[:, -1]; N = S.N[:, -1]; i = np.flatnonzero((b[:, 1] <= y0) & (b[:, 1] >= y1)) if not frente else np.flatnonzero(b[:, 1] >= y1) if frente > 0 else np.flatnonzero(b[:, 1] <= y0); return b[i, :2], b[i, 2], -N[i, :2] / np.maximum(N[i, 2:], .15), i
def _cierre(S, L, a, b):
    """Contorno cerrado: borde de la piel + curva libre (de a hacia b, sin altura impuesta)."""
    xy, z, s, _ = L; lib = curva([a, *b], .015); n = len(lib); return np.concatenate([xy, lib[1:-1] if n > 2 else lib]), np.concatenate([z, np.full(max(0, n - 2) if n > 2 else n, np.nan)]), np.concatenate([s, np.full((max(0, n - 2) if n > 2 else n, 2), np.nan)])
_ygr = np.linspace(2.3, -2.4, 471)[::-1]
def _perfil(P, lam=3e-7): P = np.array(P); o = np.argsort(P[:, 0]); y = tenso(P[o, 0], P[o, 1], _ygr[(_ygr >= P[:, 0].min() - 1e-9) & (_ygr <= P[:, 0].max() + 1e-9)], lam)[:, 0]; x = _ygr[(_ygr >= P[:, 0].min() - 1e-9) & (_ygr <= P[:, 0].max() + 1e-9)]; return CubicSpline(x, y, bc_type="natural", extrapolate=True)
Z_CAPO = _perfil([(2.2, .690), (2.075, .737), (1.95, .780), (1.8, .820), (1.6, .863), (1.34, .908), (1.1, .940), (.9, .962)])
Z_CASA = _perfil([(1.2, .884), (1.1, .939), (.95, 1.0205), (.8, 1.102), (.65, 1.1835), (.5, 1.264), (.35, 1.341), (.2, 1.401), (.05, 1.428), (-.15, 1.440), (-.45, 1.4375), (-.7, 1.4215), (-.9, 1.391), (-1.1, 1.334), (-1.3, 1.256), (-1.5, 1.170), (-1.7, 1.080), (-1.9, .990)])
Z_BAUL = _perfil([(-1.5, 1.078), (-1.7, 1.064), (-1.85, 1.057), (-1.98, 1.057), (-2.068, 1.060), (-2.2, 1.064)])
def z_capo(x, y): xc = .37 + (2.05 - y) * .155; return Z_CAPO(y) - .042 * x * x + .0065 * (1 - paso(-.035, .035, np.abs(x) - xc)) * paso(2.06, 1.8, y)
def z_casa(x, y): a = .27 * paso(.05, .45, y) - .2 * paso(-.7, -1.2, y); c = .088 * paso(.55, .1, y) * paso(-1.35, -.85, y) + .03 * paso(-.9, -1.3, y); return Z_CASA(y + a * x * x) - c * x * x
def z_baul(x, y): return Z_BAUL(y) - .05 * x * x
def superficies():
    """Las cuatro pieles de la carroceria: costado, capo, casa (parabrisas, techo y luneta en una sola superficie) y tapa del baul."""
    S = piel_lado(); A = contorno_techo(S, 9, .985, 1); capo = membrana(*_cierre(S, A, A[0][-1], [(.6, 1.012), (.35, 1.075), (0, 1.10)]), z_capo)
    A = contorno_techo(S, 1.06, -1.72, 0); casa = membrana(*_cierre(S, A, A[0][-1], [(.45, -1.76), (.2, -1.80), (0, -1.81), (0, 1.12), (.2, 1.115), (.45, 1.09), A[0][0]]), z_casa)
    A = contorno_techo(S, -1.60, -9, -1); baul = membrana(*_cierre(S, A, (0, A[0][-1][1]), [(0, -1.70), (.3, -1.675), A[0][0]]), z_baul); return S, capo, casa, baul

# ================================================================= AUTO: recorte en paneles
def boca(S, ye, off):
    """Contorno de un pasarruedas corrido 'off' hacia afuera, de abajo-adelante a abajo-atras, en coordenadas de recorte."""
    R = AW + off; i = S.cols(5, 21)[:, 0]; za, zb = (np.interp(y, S.P[i, 0, 1][::-1], S.P[i, 0, 2][::-1]) for y in (ye + R, ye - R)); a = np.linspace(0, math.pi, 25)
    P = [(ye + R, z) for z in np.linspace(za, RR, 5)[:-1]] + [(ye + R * math.cos(t), RR + R * math.sin(t)) for t in a] + [(ye - R, z) for z in np.linspace(RR, zb, 5)[1:]]; w = S.lat(P); w[[0, -1], 1] = 0; return w
def trazo(S, P, h=.045, liso=True):
    """Curva abierta por puntos mixtos (ver PielLado.mix), en coordenadas de recorte."""
    w = S.mix(P); return curva(w, h) if liso else densificar(w, h, False)
def lazo(*T): return np.concatenate([np.asarray(t, float).reshape(-1, 2) for t in T])
def recto(S, P, r, h=.05, vista="lat", n=4): """Poligono de puntas redondeadas dibujado en proyeccion (costado, frente o atras)."""; return getattr(S, vista)(densificar(redondear(P, r, n), h))
def base_lado(S):
    """Malla de partida del costado: columnas y filas parejas, mas una corona de cuadros alrededor de cada pasarruedas."""
    k = COL; paso_ = [(0, .078), (k[2], .065), (k[3], .050), (k[6], .055), (k[8], .095), (k[19], .095), (k[20], .055), (k[21], .045), (k[23], .065), (k[26], .078)]; u = [0.0]
    while u[-1] < k[26] - 1e-9: u.append(u[-1] + np.interp(u[-1], *zip(*paso_)))
    u = np.array(u) * k[26] / u[-1]; W = np.stack(np.meshgrid(u, S.v[S.fil], indexing="ij"), -1); p, n = S(W.reshape(-1, 2)); M = rejilla(p.reshape(*W.shape[:2], 3), n.reshape(*W.shape[:2], 3), W); L = []; d = [0, .013, .026, .039, .052]
    for ye in (EJE, -EJE):
        G = np.stack([boca(S, ye, o) for o in d], 1); K = G[:, -1]; _, M = recortar(M, lazo(K, (K[-1, 0], -.05), (K[0, 0], -.05)), S); p, n = S(G.reshape(-1, 2)); L.append(rejilla(p.reshape(*G.shape[:2], 3), n.reshape(*G.shape[:2], 3), G))
    return unir_m([M, *L])

def paneles(S, capo, casa, baul):
    """Corta las pieles en los paneles de chapa, vidrios y huecos. Todo en la mitad derecha; devuelve {nombre: Malla} sin rematar (los cantos se hacen despues)."""
    M = base_lado(S); R = {}; f = S.fila; U = COL; fin = U[-1] + .05; ab, ar = -.05, S.v[-1] + .05
    def saca(n, K):
        nonlocal M; R[n], M = recortar(M, K, S)
    # capo: por delante baja hasta la parrilla y las opticas, despues corre por el borde de arriba del guardabarros
    b = curva([(0, f(4.6)), (U[2], f(4.6)), (.597, f(4.62)), (.632, f(5.05)), (.675, f(6.0)), (.73, f(7.0)), (.80, f(7.7)), (.885, f(8.0))], .045); saca("capo_l", lazo((-.05, f(4.6)), b, (b[-1, 0], ar), (-.05, ar)))
    # optica delantera: el borde de adentro pasa por el hueco del capo
    arr = curva([(.40, f(5.0)), (.55, f(4.95)), (.635, f(4.66)), (U[5], f(4.5)), (U[6], f(4.42)), (U[7] - .035, f(4.24))], .035); aba = trazo(S, [("l", 1.60, .772), ("l", 1.68, .725), ("l", 1.77, .683), ("l", 1.87, .655), ("f", .69, .636), ("f", .55, .628), ("f", .425, .632)], .035); saca("faro", lazo(arr, aba[1:]))
    # paragolpe delantero, con parrilla, toma de abajo y las dos laterales
    bajo = trazo(S, [("l", 1.725, .725), ("l", 1.705, .665), ("l", 1.665, .60), ("l", 1.60, .545)], .04); ub = bajo[-1, 0]; saca("paragolpe_D", lazo(bajo, (ub, ab), (-.05, ab), (-.05, f(4.9)), (.45, f(4.9)), (.50, f(4.3))))
    M0 = M; M = R["paragolpe_D"]; saca("parrilla", recto(S, [(-.03, .654), (.375, .648), (.43, .53), (.335, .350), (-.03, .335)], [0, .022, .05, .045, 0], .05, "fre")); saca("toma", recto(S, [(-.03, .288), (.505, .290), (.565, .262), (.525, .205), (-.03, .203)], [0, .015, .02, .02, 0], .05, "fre"))
    w = redondear(S.mix([("f", .575, .500), ("f", .735, .525), ("l", 1.845, .520), ("l", 1.815, .345), ("f", .72, .315), ("f", .60, .325)]), [.025, .05, .03, .04, .05, .03], 4); saca("anti", densificar(w, .035)); R["paragolpe_D"], M = M, M0
    # zocalo
    zo = S.lat(densificar([(EJE - .30, .246), (-EJE + .30, .256)], .11, False)); saca("zocalo", lazo(zo, (zo[-1, 0], ab), (zo[0, 0], ab)))
    # puertas (contornos vistos de costado)
    pil = curva([(.79, .957), (.70, 1.016), (.60, 1.081), (.5, 1.1425), (.35, 1.2275), (.2, 1.293), (.05, 1.331), (-.15, 1.349), (-.33, 1.3505)], .075); cen = curva([(-.33, 1.3505), (-.352, 1.18), (-.363, .95), (-.358, .60), (-.348, .27)], .085)
    pd = np.concatenate([[(.765, .27), (.782, .45), (.793, .65), (.798, .83)], pil, cen[1:]]); K = redondear(pd, [.03, .3, .3, .06, .012] + [0] * (len(pil) - 2) + [.02] + [0] * (len(cen) - 2) + [.025], 4); saca("puerta_d", S.lat(densificar(K, .085)))
    te = curva([(-.33, 1.3505), (-.5, 1.346), (-.7, 1.323), (-.85, 1.291), (-1.0, 1.239), (-1.1, 1.195), (-1.175, 1.15)], .07); tr = curva([(-1.198, 1.09), (-1.196, 1.0), (-1.18, .91), (-1.135, .80), (-1.065, .70), (-.995, .60), (-.940, .48), (-.908, .36), (-.90, .27)], .06)
    c2 = cen[::-1]; K = redondear(np.concatenate([c2[:-1], te, tr]), [.025] + [0] * (len(c2) - 2) + [.02] + [0] * (len(te) - 2) + [.03, .03] + [0] * (len(tr) - 2) + [.03], 4); saca("puerta_Td", S.lat(densificar(K, .085)))
    # optica trasera y tapa del baul (la tapa se lleva la mitad de adentro de la optica)
    arr = trazo(S, [("t", .335, .945), ("t", .45, .953), ("t", .60, .955), ("t", .73, .950), ("l", -1.93, .943), ("l", -1.84, .932), ("l", -1.725, .905)], .04); aba = trazo(S, [("l", -1.735, .885), ("l", -1.82, .845), ("l", -1.93, .815), ("t", .72, .802), ("t", .58, .800), ("t", .45, .805), ("t", .345, .815)], .04); saca("tras", lazo(arr, aba))
    ub = np.interp(.558, S.P[::-1, -1, 0][:80], S.u[::-1][:80]); cb = curva([(ub, S.v[-1] + 1e-4), *S.tra([(.560, 1.030), (.548, .96), (.535, .87), (.527, .79)])], .045); K = lazo((fin, ar), (ub, ar), cb, S.tra(densificar(redondear([(.527, .79), (.520, .712), (0, .706)], [0, .03, 0], 4), .05, False))[1:], (fin, S.tra([(0, .706)])[0, 1])); saca("baul_l", K); M0 = M; M = R.pop("tras"); saca("tras_b", K); R["tras"] = M; M = R["baul_l"]
    saca("patente", recto(S, [(-.03, .935), (.268, .935), (.268, .800), (-.03, .800)], [0, .018, .018, 0], .05, "tra")); R["baul_l"], M = M, M0
    # paragolpe trasero: arriba apoya contra la tapa y la optica
    co = trazo(S, [("l", -1.80, .875), ("l", -1.795, .815), ("l", -1.755, .70), ("l", -1.70, .61), ("l", -1.63, .55)], .04); K = lazo(co, (co[-1, 0], ab), (fin, ab), (fin, f(3.5)), S.tra([(.30, .75), (.50, .76), (.508, .812), (.56, .83), (.72, .835)]), S.lat([(-1.90, .86)])); saca("paragolpe_T", K)
    # guardabarros delantero y panel lateral (parante, techo y guardabarros trasero en una pieza)
    K = lazo(S.lat([(.60, .60), (.60, .93), (.75, .945), (.80, .952), (.86, .957)]), [(np.interp(.985, S.P[::-1, -1, 1], S.u[::-1]), S.v[-1] + 1e-4)], (0, ar), (0, ab), S.lat([(.77, .20)])[0] * (1, 0) + (0, ab), S.lat([(.768, .262), (.75, .30)])); saca("aleta", K); R["cuarto"] = M
    # techos: el borde del capo y del baul usa los mismos puntos que la parte que baja, asi sueldan
    vm = S.v[-1]; bor = lambda *n: np.array(sorted({tuple(np.round(p, 9)) for k in n for p, w in zip(R[k].V[:, :2], R[k].W) if abs(w[1] - vm) < 1e-7}, key=lambda p: S.en([p], (0, 1), S.cols(0, 26) & (np.arange(len(S.v)) > len(S.v) - 3)[None])[0, 0]))
    def pega(n, T):   # suelda la tapa con la parte que baja: los puntos del borde comun toman la posicion exacta de la piel
        m = R[n]; q = np.flatnonzero(np.abs(m.W[:, 1] - vm) < 1e-7); d, i = cKDTree(m.V[q][:, :2]).query(T.V[:, :2]); j = d < 3e-4; T.V[j], T.N[j] = m.V[q[i[j]]], m.N[q[i[j]]]; return unir_m([m, T])
    A = bor("capo_l"); B_ = bor("aleta"); B_ = B_[(B_[:, 1] < A[-1, 1] - .01) & (B_[:, 1] > .99)]; K = lazo(A, B_, curva([B_[-1] + (-.004, -.02), (.6, 1.012), (.35, 1.075), (0, 1.10)], .05)); R["capo"] = pega("capo_l", tapa(K, capo, .085, .014))
    A = bor("baul_l"); B_ = bor("cuarto"); B2 = B_[(B_[:, 1] > A[0, 1] + .01) & (B_[:, 1] < -1.70)]; K = lazo(B2, A, curva([(0, -1.775), (.3, -1.752), (.5, -1.722), B2[0] + (-.012, -.008)], .05)); R["baul"] = pega("baul_l", tapa(K, baul, .080, .014))
    L = B_[(B_[:, 1] < .985) & (B_[:, 1] > -1.70)]; cf = lambda y0, a, x: np.stack([x, y0 - a * x * x], 1)
    ip, il = np.argmin(np.abs(L[:, 1] - .195)), np.argmin(np.abs(L[:, 1] + .985)); y0 = lambda a, p: p[1] + a * p[0] ** 2
    de = cf(1.052, (1.052 - .925) / .688 ** 2, np.linspace(0, np.interp(.925, L[::-1, 1], L[::-1, 0]), 14)); P1 = L[(L[:, 1] < .92) & (np.arange(len(L)) < ip)]; h1 = cf(L[ip, 1] + .055, .055 / L[ip, 0] ** 2, np.linspace(L[ip, 0], 0, 12)); K = lazo(de, P1, h1); R["parabrisas"] = tapa(K, casa, .095, .018)
    h2 = cf(L[il, 1] - .03, -.03 / L[il, 0] ** 2, np.linspace(L[il, 0], 0, 12)); R["techo"] = tapa(lazo(h1[::-1], L[ip + 1:il], h2), casa, .10, .018); P1 = L[(np.arange(len(L)) > il) & (L[:, 1] > -1.655)]; K = lazo(h2[::-1], P1, cf(-1.735, -.075 / .59 ** 2, np.linspace(P1[-1, 0] - .004, 0, 12))); R["luneta"] = tapa(K, casa, .095, .018); return R

# ================================================================= AUTO: utileria
def contorno3(M, cual=0):
    """Borde de una malla como lazo de puntos y normales, antihorario visto de afuera. Si toca el plano x = 0 lo completa con la mitad espejada."""
    L = sorted(lazos([e for e in M.bordes() if not (abs(M.V[e[0], 0]) < 1e-6 and abs(M.V[e[1], 0]) < 1e-6)]), key=lambda l: -len(l))[cual]; P, N = M.V[l_ := np.array(L)], M.N[l_]
    if L[0] == L[-1]: return P[:-1], N[:-1]
    e = V3(-1, 1, 1); return np.concatenate([P, (P[::-1] * e)[1:-1]]), np.concatenate([N, (N[::-1] * e)[1:-1]])
def anillos(P, D, perfil, cerrado=True):
    """Copias de un lazo: cada (adentro, fondo) lo corre hacia el centro del hueco y a lo largo de D (hacia el interior del auto)."""
    P = np.asarray(P, float); D = np.broadcast_to(_nn(np.asarray(D, float)), P.shape); T = _nn(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if cerrado else _nn(np.gradient(P, axis=0)); I = _nn(np.cross(T, D)); return np.stack([P + I * a + D * f for a, f in perfil])
def hueco(A, P, D, perfil, m, liso=40, cerrado=True, fondo=None, bd=.05):
    """Paredes de un hueco (o moldura) siguiendo un lazo. fondo: material de la tapa plana del final."""
    G = anillos(P, D, perfil, cerrado); A.loft(G, m, cerrado=cerrado, liso=liso, bd=bd)
    if fondo: A.poli3(G[-1], fondo)
    return G
def espejar(A, *n):
    """Repite del otro lado lo que se dibuje con la funcion que sigue."""
    for f in (1, -1):
        with A.en(esc=(f, 1, 1)): yield f
def cordon(A, P, sec, m, arriba=None, cerrado=False, liso=40, tapas=False, bd=.05):
    """Perfil 2D (a: a lo largo de 'arriba', b: hacia afuera a la derecha) barrido por los puntos P. arriba: vector o uno por punto."""
    P = np.asarray(P, float); T = _nn(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if cerrado else _nn(np.gradient(P, axis=0)); U = np.broadcast_to(np.asarray((0, 0, 1) if arriba is None else arriba, float), P.shape); L = _nn(np.cross(T, U)); U = np.cross(L, T); G = np.stack([P + L * b + U * a for a, b in sec], 1); G = np.concatenate([G, G[:1]]) if cerrado else G; A.loft(G, m, cerrado=True, liso=liso, tapas=(tapas, tapas), bd=bd)
def cerca(P, tol=.004): """Filtro para cantear: solo los bordes pegados a estos puntos."""; t = cKDTree(np.asarray(P, float)); return lambda V: t.query(V)[0] < tol
def lejos(P, tol=.004): f = cerca(P, tol); return lambda V: ~f(V)
def hundir(M, d): """Corre una malla por su normal (d > 0 hacia adentro)."""; return Malla(M.V - M.N * d, M.N, M.W, M.Q, M.b)
def voltear(M):
    """La misma malla mirando para el otro lado."""
    Q = M.Q.copy(); t = Q[:, 3] < 0; Q[t, 1], Q[t, 2] = M.Q[t, 2], M.Q[t, 1]; Q[~t] = M.Q[~t][:, ::-1]; return Malla(M.V, -M.N, M.W, Q, M.b)
def parte(M, f):
    """Las caras cuyo centro cumple f(u, v)."""
    q = np.where(M.Q >= 0, M.Q, M.Q[:, :1]); c = M.W[q].mean(1); return Malla(M.V, M.N, M.W, M.Q[f(c[:, 0], c[:, 1])], M.b).limpia()
def borde_w(M, cual=0): L = sorted(lazos(M.bordes()), key=lambda l: -len(l))[cual]; return M.W[np.array(L[:-1] if L[0] == L[-1] else L)]
def correr(K, a):
    """Contorno cerrado corrido a metros hacia adentro, sin los rulos de las puntas."""
    K = np.asarray(K, float); s = np.sign(cruz(K, np.roll(K, -1, 0)).sum()); d = _nn(np.roll(K, -1, 0) - K); e = _nn(d + np.roll(d, 1, 0)); n = np.stack([-e[:, 1], e[:, 0]], 1) * s; Q = K + n * (a / np.maximum((e * d).sum(1), .5))[:, None]; return Q[_lejos(Q, np.stack([K, np.roll(K, -1, 0)], 1)) > abs(a) * .97]
def aliviar(P, tol=.0008, h=.17):
    """Indices de un lazo cerrado que alcanzan para seguirlo con error menor a tol."""
    n = len(P); o = [0]; i = 0
    while i < n - 1:
        j = i + 2
        while j <= n:
            a, b = P[i], P[j % n]; q = P[[k % n for k in range(i + 1, j)]]; d = b - a; l = np.linalg.norm(d); t = np.clip(((q - a) @ d) / max(l * l, 1e-12), 0, 1)
            if l > h or np.linalg.norm(q - a - t[:, None] * d, axis=1).max() > tol: break
            j += 1
        i = j - 1
        if i < n: o.append(i)
    return np.array(o)
AFUERA = V3(1, 0, 0)
FRANJA = ((.336, .358), (.3655, .3715))     # dos filetes del segundo color, bajos, de un pasarruedas al otro
def franja(A, S, M, bd=.06):
    """Agrega un panel del costado con los filetes de segundo color cortados en la chapa."""
    y = S(M.W)[0][:, 1]; a, b = y.min() - .02, y.max() + .02
    for z0, z1 in FRANJA: K = S.lat(densificar([(b, z0), (a, z0), (a, z1), (b, z1)], .24)); q, M = recortar(M, K, S, .0035); A.malla(q, "librea_auto.1", bd)
    A.malla(M, "librea_auto", bd)
def rumbo_puerta(P):
    """Hacia adentro del auto en el contorno de una puerta: horizontal en la chapa, inclinado como el vidrio de la cintura para arriba."""
    a = 24 * RAD * paso(.90, 1.02, P[:, 2]); return np.stack([-np.cos(a), 0 * a, -np.sin(a)], 1)

# ================================================================= AUTO: puertas
VIDRIO_D = [(.590, .963), (.30, .982), (0, .990), (-.288, 1.001), (-.272, 1.320), (-.12, 1.3195), (.05, 1.300), (.2, 1.2625), (.35, 1.197), (.5, 1.1125), (.590, 1.056)]
VIDRIO_T = [(-.392, 1.004), (-.65, 1.012), (-.900, 1.020), (-.900, 1.247), (-.80, 1.274), (-.65, 1.301), (-.5, 1.3165), (-.378, 1.321)]
VIDRIO_C = [(-.938, 1.021), (-1.150, 1.027), (-1.158, 1.080), (-1.140, 1.1325), (-1.06, 1.178), (-.938, 1.2335)]
def puerta(S, D, vidrios, manija):
    """Una puerta derecha completa, en coordenadas del auto: chapa, marco negro, vidrios, manija, canto y tapizado."""
    A = Masa(); f = S.fila; vb = f(6) + .004; P0, _ = contorno3(D); ar = S.v[-1] + .1; u = D.W[:, 0]; mar, cha = recortar(D, [(u.min() - .1, vb), *[(x, vb) for x in np.arange(u.min(), u.max(), .095)], (u.max() + .1, vb), (u.max() + .1, ar), (u.min() - .1, ar)], S)
    # manija: hueco con fondo curvo y barra
    y0, y1, zm = manija; K = recto(S, [(y0, zm + .027), (y1, zm + .031), (y1, zm - .025), (y0, zm - .027)], .025, .03); h, cha = recortar(cha, K, S, .006); P, N = contorno3(h); chp, c = cantear(cha, .0036, .0026, .013, lejos(P)); c2 = cantear(chp, 0, .003, 0, cerca(P)); franja(A, S, c2[0]); A.malla(c, PINT, .12); A.malla(c2[1], PINT, .08)
    hueco(A, P - N * .003, -N, [(.003, 0), (.006, .008), (.013, .017), (.022, .021)], PINT, 60, fondo=PINT, bd=.05)
    p, n = S(S.lat([(y0 + .016, zm), (y0 - .006, zm + .0005), ((y0 + y1) / 2, zm + .002), (y1 + .006, zm + .0035), (y1 - .016, zm + .004)])); q = curva(p + n * np.array([.006, .014, .0215, .0145, .006])[:, None], .026); m_ = len(q); t = np.linspace(-1, 1, m_); an = .0128 * (1 - .28 * np.abs(t) ** 5); es = .0072 * (1 - .22 * np.abs(t) ** 6); T = _nn(np.gradient(q, axis=0)); X = _nn(np.cross(T, (0, 0, 1.))); X *= np.sign(X @ AFUERA)[:, None]; Z = np.cross(X, T); Z *= np.sign(Z[:, 2])[:, None]
    ss = [(math.copysign(abs(math.cos(a)) ** .75, math.cos(a)), math.copysign(abs(math.sin(a)) ** .75, math.sin(a))) for a in np.arange(10) * TAU / 10]; A.loft(np.stack([q + Z * (an * b)[:, None] + X * (es * a)[:, None] for a, b in ss], 1), PINT, liso=70, tapas=(True, True), bd=.1); cordon(A, q[2:-2] + X[2:-2] * .0066 - Z[2:-2] * .006, [(-.002, 0), (.002, 0), (.0022, .0016), (-.0022, .0016)], "cromado", Z[2:-2])
    # marco de las ventanillas y vidrios
    G = []
    for v in vidrios: K = S.lat(densificar(redondear(v, .016, 2), .075)); g, mar = recortar(mar, K, S, .008); G.append(g)
    B_ = np.concatenate([contorno3(g)[0] for g in G]); q, c = cantear(mar, .0036, .0022, .026, lejos(B_)); q, c2 = cantear(q, 0, .0018, .011, cerca(B_)); A.malla(q, NEGRO, .02); A.malla(c, "plastico_negro", .05); A.malla(c2, "goma", .02)
    for g in G: A.malla(hundir(g, .0052), "vidrio", 0)
    # cara de adentro del marco y union con el vidrio
    q = hundir(mar, .0275); A.malla(q, DURO, 0, dado=True)
    for g in G: P, N = contorno3(g); hueco(A, P - N * .0275, N, [(-.0005, 0), (.0012, .006), (.0012, .0218)], "goma", 60)
    # moldura de la cintura: burlete y filete cromado
    w = np.array(sorted([tuple(x) for x in mar.W[np.abs(mar.W[:, 1] - vb) < 1e-7]])); w = w[(w[:, 0] > w[0, 0] + .004) & (w[:, 0] < w[-1, 0] - .004)]; p, n = S(w); up = np.broadcast_to(V3(-.42, 0, .91), p.shape); cordon(A, p[::-1] + n[::-1] * .0005, [(-.006, -.006), (.012, -.006), (.012, .004), (.009, .0062), (-.001, .0062), (-.006, .003)], "goma", up, tapas=True); cordon(A, p[::-1] + n[::-1] * .0062, [(-.0008, -.001), (.0088, -.001), (.0072, .0022), (.0008, .0022)], "cromado", up, tapas=True)
    # canto de la puerta: del filo de la chapa hacia adentro
    q = P0; d = rumbo_puerta(q); k = .058 - .031 * paso(.93, 1.0, q[:, 2]); G_ = np.stack([anillos(q, d, [(a, 0)])[0] + d * (b0 + (k - .012) * b1)[:, None] for a, b0, b1 in ((.0062, .011, 0), (.0115, .013, .12), (.0125, .012, .9), (.0165, .012, 1))]); A.loft(G_[::-1], PINT, liso=40, bd=.12); return A, P0
PINT, NEGRO = "librea_auto", "vidrio_oscuro"

# ================================================================= AUTO: frente, cola y techos
def barras_h(A, S, M, zs, prof, alto, m, corte=.13, vista="fre", quiebre=.0, dn=.014):
    """Aletas horizontales de una toma de aire: siguen la curva del frente y terminan contra las paredes del hueco."""
    P, _ = contorno3(M); Q = P[:, [0, 2]]; Sg = np.stack([Q, np.roll(Q, -1, 0)], 1)
    for z in zs:
        a, b = Sg[:, 0], Sg[:, 1]; c = (a[:, 1] > z) != (b[:, 1] > z); x = np.sort(a[c, 0] + (z - a[c, 1]) / (b[c, 1] - a[c, 1]) * (b[c, 0] - a[c, 0]))
        for x0, x1 in zip(x[::2], x[1::2]):
            n = max(2, math.ceil((x1 - x0) / corte)); X = np.linspace(x0 - .002, x1 + .002, n + 1); p, _ = getattr(S, "__call__")(getattr(S, vista)(np.stack([np.abs(X), 0 * X + z], 1))); sg = 1 if vista == "fre" else -1; p[:, 0] = X; p[:, 2] = z; p[:, 1] -= sg * dn
            sec = [(-alto * .5, prof), (-alto * .30, 0), (alto * .30, 0), (alto * .5, prof)]; G = np.stack([p + V3(0, -sg * b, a + quiebre * b) for a, b in sec], 1); A.loft(G if sg < 0 else G[:, ::-1], m, cerrado=False, liso=50, bd=.05)
def patente(A, p, n, k=1.0):
    """Donde va la patente: el juego pone la chapa con el formato del pais donde se maneja (gfx/patentes.cpp). k: tamano, para que entre en su hueco."""
    A.eng("patente_d" if n[1] > 0 else "patente_t", tuple(float(x) for x in p), Matrix(marco_pared(p, n)[:3, :3].tolist()).to_quaternion(), k)

def paragolpe_del(S, R):
    A = Masa(); M = R["paragolpe_D"]; arco = S(boca(S, EJE, 0))[0]
    # el labio de abajo es de plastico negro
    vb = S.fila(1.12); lab, piel = recortar(M, [(-.1, -.1), (-.1, vb), *[(x, vb) for x in np.arange(0, COL[6], .05)], (COL[6], vb), (COL[6], -.1)], S)
    for f in espejar(A):
        q, c = cantear(piel, 0, .004, .02, cerca(arco, .02)); q2, c2 = cantear(q, .0036, .0026, .014, lejos(np.concatenate([arco, piel.V[np.abs(piel.W[:, 1] - vb) < 1e-7]]), .008)); A.malla(q2, PINT, .06)
        for x in (c, c2): A.malla(x, PINT, .12)
        A.malla(lab, "plastico_negro", .1); q = hundir(lab, .003); A.malla(q, "plastico_negro", .1, dado=True)
    ad = V3(0, -1, 0)
    # parrilla: marco cromado, fondo oscuro y aletas
    P, N = contorno3(R["parrilla"]); P = P[aliviar(P, .0008, .10)]; hueco(A, P, ad, [(-.0065, .003), (-.006, -.0015), (-.001, -.0052), (.005, -.0045), (.0085, .0015), (.0085, .009)], "cromado", 50); G = hueco(A, P, ad, [(.0085, .006), (.010, .030), (.012, .062)], "plastico_negro", fondo="aluminio_negro")
    barras_h(A, S, R["parrilla"], np.arange(.362, .645, .0245), .026, .0085, "plastico_negro", quiebre=-.16, dn=.013)
    for x in (-.29, -.145, 0, .145, .29): zt, zb = .640, .345 + max(0, abs(x) - .30) * .9; y = [S(S.fre([(abs(x), z)]))[0][0, 1] - .030 for z in np.linspace(zb, zt, 4)]; cordon(A, [(x, a, z) for a, z in zip(y, np.linspace(zb, zt, 4))], [(-.003, -.012), (.003, -.012), (.003, .004), (-.003, .004)], "plastico_negro", V3(1, 0, 0))
    y = S(S.fre([(0, .470)]))[0][0, 1]; n = _n(V3(0, 1, .02)); A.bloque((0, y - .020, .455), (.30, .05, .05), "plastico_negro", ch=.006); patente(A, (0, y + .0075, .452), n, .90)
    # emblema inventado: un ala estilizada
    y = S(S.fre([(0, .600)]))[0][0, 1]
    with A.en(M=marco_pared((0, y - .006, .597), (0, 1, .05))):
        A.torno([(.034, -.012), (.034, .002), (.0325, .0045), (.030, .005), (.0285, .0025), (0, .0025)], ["cromado"] * 4 + [NEGRO], 28)
        for k in (0, 1, 2): A.losa([(-.021 + .004 * k, .010 - .0095 * k), (.021 - .003 * k, .015 - .0095 * k), (.016 - .003 * k, .0085 - .0095 * k), (-.018 + .004 * k, .0045 - .0095 * k)], .0025, .0055, "cromado")
    # toma de abajo y tomas laterales con antiniebla
    P, N = contorno3(R["toma"]); hueco(A, P, ad, [(.001, .010), (.004, .030), (.006, .070)], "plastico_negro", fondo="aluminio_negro"); barras_h(A, S, R["toma"], (.228, .252, .275), .020, .0075, "plastico_negro", quiebre=.1, dn=.016)
    for f in espejar(A):
        P, N = contorno3(R["anti"]); P = P[aliviar(P, .0008, .10)]; d = _nn(V3(-.42, -.9, 0)); G = hueco(A, P, d, [(-.005, .003), (-.0045, -.001), (0, -.0032), (.004, -.002), (.007, .003), (.010, .018), (.020, .046)], NEGRO, 50, fondo="plastico_negro"); c = G[-1].mean(0)
        barras_h(A, S, R["anti"], (.352, .378, .404, .430, .456, .482), .022, .0065, NEGRO, quiebre=-.12, dn=.020)
        c = S(S.fre([(.668, .418)]))[0][0] + d * .012; antiniebla(A, c, _n(V3(.30, .95, 0)))
        # gancho de remolque (solo a la derecha): tapita
        if f > 0: P, _ = S(S.fre([(.50 + .021 * math.cos(a), .435 + .021 * math.sin(a)) for a in np.arange(14) * TAU / 14])); A.loft(np.stack([P + V3(0, e, 0) for e in (-.001, .0006)]), PINT); A.poli3(P + V3(0, .0006, 0), PINT)
    return A
def antiniebla(A, c, d):
    """Antiniebla redondo: aro, reflector y vidrio."""
    with A.en(M=marco_pared(c, d)): A.torno([(.047, -.045), (.047, .002), (.044, .0055), (.0395, .0055), (.038, .001)], "cromado", 28); A.torno([(.038, .001), (.034, -.018), (.020, -.034), (.0085, -.039), (.0085, -.024), (0, -.0225)], "optica", 20, arista=60); A.torno([(.0385, .0028), (.022, .0050), (0, .0056)], "vidrio", 20)
def suave_m(M):
    """Recalcula las normales de una malla deformada, conservando el lado al que miraba."""
    q = np.where(M.Q >= 0, M.Q, M.Q[:, 2:3]); f = np.cross(M.V[q[:, 2]] - M.V[q[:, 0]], M.V[q[:, 3]] - M.V[q[:, 1]]); f *= np.sign((f * M.N[q].mean(1)).sum(1))[:, None]; N = np.zeros_like(M.V)
    for i in range(4): np.add.at(N, q[:, i], f)
    return Malla(M.V, _nn(N), M.W, M.Q, M.b)
def caja_optica(A, M, d, perfil, m, mf):
    """Carcasa de una optica: paredes desde el borde de la cubierta y un fondo que copia la curva de la cubierta. Devuelve el fondo."""
    P, N = contorno3(M); G = hueco(A, P, d, perfil, m, 50); F = M.copia(); F.V = F.V + _n(d) * perfil[-1][1]; t, i = cKDTree(M.V).query(P); F.V[i] = G[-1]; F = suave_m(F); A.malla(F, mf, .03); return F
def guia(A, p, n, w, h, m, dn=0.0, tapas=True):
    """Guia de luz: barra de seccion redondeada que sigue los puntos p con normales n (hacia afuera)."""
    cordon(A, p + n * dn, [(-w / 2, -h), (-w / 2, h * .15), (-w * .22, h * .75), (w * .22, h * .75), (w / 2, h * .15), (w / 2, -h)] if tapas else [(-w / 2, 0), (-w / 2, h * .15), (-w * .22, h * .75), (w * .22, h * .75), (w / 2, h * .15), (w / 2, 0)], m, np.cross(n, _nn(np.gradient(p, axis=0))), liso=60, tapas=tapas, bd=0)
def tramo(P, a, b, h=.02):
    """Pedazo de un lazo entre los puntos mas cercanos a a y b, por el camino corto, remuestreado cada h."""
    i, j = (int(np.argmin(np.linalg.norm(P - np.asarray(q, float), axis=1))) for q in (a, b)); n = len(P); c1 = np.array([(i + k) % n for k in range((j - i) % n + 1)]); c2 = np.array([(i - k) % n for k in range((i - j) % n + 1)]); q = P[c1 if len(c1) <= len(c2) else c2]; s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); t = np.linspace(0, s[-1], max(2, math.ceil(s[-1] / h)) + 1); return np.stack([np.interp(t, s, q[:, k]) for k in range(3)], 1)
def faros(A, L, S, R):
    """Las dos opticas delanteras (van en el cuerpo) y sus cascaras de luz."""
    d = _n(V3(-.36, -.92, -.10)); M = R["faro"]; P, N = contorno3(M); E = S(S.mix([("f", .432, .636), ("l", 1.625, .786), ("l", 1.80, .672)]))[0]; BA = L["luz_baja"]; PO = L["luz_pos"]
    I1 = anillos(P, d, [(.0135, 0)])[0]; low = tramo(I1, E[0], E[1], .042); nlo = S(S.en(low, (0, 1, 2), S.cols(0, 8)))[1]
    for f in espejar(A):
        A.malla(cantear(M, .0036, .0015, .006)[0], "vidrio", 0); caja_optica(A, M, d, [(.0018, .0015), (.003, .004), (.006, .016), (.011, .046)], NEGRO, "plastico_negro"); hueco(A, P, d, [(-.0005, .0045), (.0045, .0045)], "plastico_negro")
        for x, z, r in ((.655, .673, .0275), (.553, .660, .0235)):
            c = S(S.fre([(x, z)]))[0][0] + d * .036
            with A.en(M=marco_pared(c, (.10, 1, -.01))): A.torno([(r * 1.16, -.012), (r * 1.16, .012), (r * 1.10, .016), (r * 1.02, .0165), (r * .93, .004)], "cromado", 20); A.torno([(r * .93, .003), (r * .84, .0115), (r * .50, .0207), (0, .0236)], NEGRO, 20, arista=60); A.torno([(r * 1.5, -.013), (r * 1.16, -.004)], "optica", 20)
        guia(A, low, nlo, .0095, .008, "plastico_blanco", -.018)
        up = tramo(I1, S(S.mix([("f", .47, .674)]))[0][0], S(S.mix([("l", 1.72, .757)]))[0][0], .045); nu = S(S.en(up, (0, 1, 2), S.cols(0, 8)))[1]; cordon(A, up - nu * .015, [(-.0015, -.002), (.0015, -.002), (.0015, .002), (-.0015, .002)], "cromado", np.cross(nu, _nn(np.gradient(up, axis=0))))
        # reflectores escalonados del lado de afuera (giro)
        for k in range(5): y = 1.79 - k * .031; z0, z1 = np.interp(y, (1.60, 1.70, 1.80), (.765, .722, .690)) + .012, np.interp(y, (1.6, 1.7, 1.8), (.790, .768, .752)) - .010; q = S(S.lat([(y + .012, z0), (y - .014, z0), (y - .014, z1), (y + .012, z1)]))[0]; q = q + d * np.array([.030, .018, .018, .030])[:, None]; A.cuad(*q, "optica", n=(1, .3, 0)); A.cuad(q[1], q[1] + d * .016, q[2] + d * .016, q[2], "plastico_negro", n=(0, -1, 0))
    for f in espejar(BA):
        c = S(S.fre([(.655, .673)]))[0][0] + d * .036; r = .0275
        with BA.en(M=marco_pared(c, (.10, 1, -.01))): BA.torno([(r * .93, .0042), (r * .84, .0127), (r * .50, .0219), (0, .0248)], "luz_fria", 20, arista=60)
    for f in espejar(PO): guia(PO, low, nlo, .0108, .0088, "luz_fria", -.0178, False)
    for n, f in (("luz_guino_d", 1), ("luz_guino_i", -1)):
        with L[n].en(esc=(f, 1, 1)):
            for k in range(5): y = 1.79 - k * .031; z0, z1 = np.interp(y, (1.60, 1.70, 1.80), (.765, .722, .690)) + .013, np.interp(y, (1.6, 1.7, 1.8), (.790, .768, .752)) - .011; q = S(S.lat([(y + .011, z0), (y - .013, z0), (y - .013, z1), (y + .011, z1)]))[0]; L[n].cuad(*(q + d * np.array([.0285, .0165, .0165, .0285])[:, None]), "led_ambar", n=(1, .3, 0))
    return S(S.fre([(.655, .673)]))[0][0]

def pilotos(A, T, L, S, R):
    """Opticas traseras: la mitad de afuera va en el cuerpo (A), la de adentro en la tapa del baul (T). Cascaras de luz en L."""
    d = _n(V3(-.25, .96, -.02)); per = [(.0018, .0015), (.003, .004), (.005, .014), (.008, .034)]
    for K, H in (("tras", A), ("tras_b", T)):
        M = R[K]; P, N = contorno3(M); dd = d if K == "tras" else V3(0, 1, 0)
        for f in espejar(H): H.malla(cantear(M, .0036, .0015, .006)[0], "vidrio", 0); caja_optica(H, M, dd, per, "plastico_negro", "plastico_rojo"); hueco(H, P, dd, [(-.0005, .0045), (.0045, .0045)], "plastico_negro")
    # guias de luz: dos lineas que cruzan las dos mitades, con el corte de la tapa en el medio
    zu, zd = (lambda x: np.interp(x, (.34, .45, .60, .74), (.929, .936, .938, .934))), (lambda x: np.interp(x, (.34, .45, .58, .72), (.832, .823, .818, .820)))
    def linea(g, x0, x1, lat):
        X = np.linspace(x0, x1, 9); q = S.tra(np.stack([X, g(X)], 1)); return np.concatenate([q, S.lat(lat)]) if lat else q
    for g, lat in ((zu, [(-1.93, .926), (-1.86, .916), (-1.79, .905)]), (zd, [(-1.935, .832), (-1.87, .851), (-1.80, .877)])):
        for H, x0, x1, la, dd in ((T, .356, .508, None, V3(0, 1, 0)), (A, .552, .735, lat, d)):
            w = curva(linea(g, x0, x1, la), .045); p, n = S(w); q = p + dd * .016
            for f in espejar(H): guia(H, q, n, .0085, .010, "plastico_rojo")
            for k, ho in (("luz_pos", 0), ("luz_freno", .0012)):
                for f in espejar(L[k]): guia(L[k], q + n * .0010, n, .0098, .010 + ho, "led_rojo", ho * .5, False)
    # freno (bloque del medio, afuera), giro (franja ambar) y marcha atras (bloque de la tapa)
    def bloque(H, x0, x1, z0, z1, m, nx, luz, dd, dl=.0012):
        X = np.linspace(x0, x1, nx + 1)
        for i in range(nx):
            a, b = X[i] + .0015, X[i + 1] - .0015; q = S(S.tra([(a, z0), (b, z0), (b, z1), (a, z1)]))[0] + dd * .021; c = q.mean(0) + dd * .010
            for f in espejar(H): [H.tri(q[k], q[(k + 1) % 4], c, m, n=(0, -1, 0)) for k in range(4)]
            for l, lados in luz:
                for f in lados:
                    with L[l].en(esc=(f, 1, 1)): L[l].cuad(*(q - dd * dl), "led_rojo" if l == "luz_freno" else "led_ambar" if "guino" in l else "luz_fria", n=(0, -1, 0))
    bloque(A, .556, .735, .862, .905, "plastico_rojo", 7, [("luz_freno", (1, -1))], d); bloque(A, .556, .735, .838, .856, "plastico_naranja", 7, [("luz_guino_d", (1,)), ("luz_guino_i", (-1,))], d); bloque(T, .360, .505, .845, .905, "optica", 6, [("luz_marcha", (1, -1))], V3(0, 1, 0))
def tapa_baul(S, R, L):
    T = Masa(); M = R["baul"]; hp = contorno3(R["patente"])[0]; hl = contorno3(R["tras_b"])[0]
    for f in espejar(T): q, c = cantear(M, .0036, .0026, .016, lejos(np.concatenate([hp, hl]), .006)); q2, c2 = cantear(q, .0036, .0022, .012, cerca(hl, .006)); q3, c3 = cantear(q2, 0, .003, 0, cerca(hp, .006)); T.malla(q3, PINT, .06); [T.malla(x, PINT, .12) for x in (c, c2, c3)]
    # nicho de la patente, manija con luces y filete
    ad = V3(0, 1, 0); hueco(T, hp + ad * .003, ad, [(.003, 0), (.007, .010), (.010, .022)], PINT, 50, fondo=PINT); n = _n(V3(0, -1, .10)); pl = S(S.tra([(0, .866)]))[0][0]; patente(T, pl + V3(0, .0165, 0), n, .86)
    X = np.linspace(-.275, .275, 21); p, nn_ = S(S.tra(np.stack([np.abs(X), 0 * X + .9415], 1))); p[:, 0] = X; nn_[:, 0] *= np.sign(X + 1e-9); cordon(T, p[::-1], [(-.010, -.012), (.007, -.006), (.008, .001), (.004, .0065), (-.004, .0068), (-.010, .0025)], "cromado", tapas=True)
    for x in (-.11, .11): T.bloque((x, pl[1] + .0045, .9285), (.050, .013, .004), "vidrio_lechoso"); L["luz_pos"].bloque((x, pl[1] + .0045, .9262), (.046, .010, .0006), "luz_calida")
    # cara de adentro: contratapa de chapa y alfombra
    q = hundir(M, .020); 
    for f in espejar(T): T.malla(q, PINT, .1, dado=True)
    return T
def paragolpe_tra(S, R):
    A = Masa(); M = R["paragolpe_T"]; arco = S(boca(S, -EJE, 0))[0]; K = recto(S, [(-.03, .415), (.49, .415), (.575, .335), (.60, .15), (-.03, .15)], [0, .03, .03, 0, 0], .05, "tra"); K = np.where((K[:, 1:] < 1e-3), K - (0, .05), K); dif, piel = recortar(M, K, S)
    pk = S(K)[0]
    for f in espejar(A):
        q, c = cantear(piel, 0, .004, .02, cerca(arco, .02)); q2, c2 = cantear(q, .0036, .0026, .014, lejos(np.concatenate([arco, pk]), .008)); q3, c3 = cantear(q2, .001, .003, .012, cerca(pk, .008)); A.malla(q3, PINT, .06); [A.malla(x, PINT, .12) for x in (c, c2, c3)]
        # difusor: panel negro apenas hundido, con derivas
        A.malla(hundir(dif, .005), "plastico_negro", .1)
        for x in (.0,) * (f > 0) + (.13, .26):
            zz = np.linspace(.385, .245, 6); p = S(S.tra(np.stack([0 * zz + x, zz], 1)))[0]; G = np.stack([p + V3(a, b, 0) for a, b in ((-.004, .012), (-.003, -.030), (0, -.034), (.003, -.030), (.004, .012))], 1); G[:, 1:4, 1] += np.linspace(.024, 0, 6)[:, None]; A.loft(G, "plastico_negro", cerrado=False, liso=50); A.poli3(G[0][::-1], "plastico_negro"); A.poli3(G[-1], "plastico_negro")
        # salida de escape: boca trapezoidal cromada
        c = S(S.tra([(.415, .318)]))[0][0]; sec = np.array(sRR(.150, .066, .026, 4)); sec[:, 0] += .10 * sec[:, 1]
        def anillo(e, dy): return np.stack([c[0] + sec[:, 0] * (1 + e / .06), c[1] + 0 * sec[:, 0] + dy, c[2] + sec[:, 1] * (1 + e / .028)], 1)
        G = [anillo(.000, .05), anillo(.000, -.020), anillo(-.0012, -.0235), anillo(-.0032, -.0235), anillo(-.0044, -.020), anillo(-.0044, .06)]; A.loft(np.stack(G), "cromado", liso=50); A.poli3(G[-1], "hollin")
        # reflectante y sensor de estacionamiento
        X = np.linspace(.585, .750, 8); b, u = S(S.tra(np.stack([X, .432 + (X - .585) * .05], 1))), S(S.tra(np.stack([X, .457 + (X - .585) * .04], 1))); A.loft(np.stack([b[0], b[0] + b[1] * .0022, u[0] + u[1] * .0022, u[0]]), "plastico_rojo", cerrado=False, liso=0)
        for x in (.22, .60): k, n = S(S.tra([(x, .545)])); A.cil(k[0] - n[0] * .001, k[0] + n[0] * .0012, .0095, PINT, 16)
    return A

# ================================================================= AUTO: cuerpo
CORTE_B = [(1.3505, -.33), (1.18, -.352), (.95, -.363), (.60, -.358), (.27, -.348)]     # corte entre puertas: (z, y)
def y_corte(z): return PchipInterpolator(*zip(*CORTE_B[::-1]))(np.clip(z, .27, 1.3505))
def quicio(A, P):
    """Marco del hueco de una puerta en la carroceria: baja desde el filo de la chapa, hace el escalon donde cierra la puerta y termina en el burlete. Devuelve el ultimo anillo."""
    P = P[aliviar(P, .0016, .26)]; d = rumbo_puerta(P); al = paso(.93, 1.0, P[:, 2]); k = .066 - .032 * al; b = (np.abs(P[:, 1] - y_corte(P[:, 2])) < .016) & (P[:, 2] > .285) & (P[:, 2] < 1.34); f0 = np.where(b, k, .012)
    G = np.stack([anillos(P, d, [(a, 0)])[0] + d * q[:, None] for a, q in ((-.002, f0), (-.0022, k), (.022, k + .004), (.027, k + .034 - .022 * al))]); A.loft(G, PINT, liso=40, bd=.05, mats=lambda i, j: PINT if i < 1 else "plastico_negro"); q = anillos(P, d, [(.0215, 0)])[0] + d * (k - .001)[:, None]; r = .0055; cordon(A, q, [(r * math.cos(t), r * math.sin(t)) for t in np.arange(4) * TAU / 4], "goma", d, cerrado=True, liso=95); return G[-1]
def banda(M, piel, an):
    """Franja del borde de un vidrio: parte la malla con el contorno corrido an(P) hacia adentro (se calcula visto de arriba)."""
    P, _ = contorno3(M); K = P[:, :2]; T = _nn(np.roll(K, -1, 0) - np.roll(K, 1, 0)); I = np.stack([-T[:, 1], T[:, 0]], 1); Q = K + I * an(P)[:, None]; Q = Q[Q[:, 0] > -.03]; return recortar(M, Q, piel, .008)
def linea_techo(S, y0, y1, h=.05):
    """Puntos y normales del borde de arriba de la piel entre dos y (de adelante hacia atras)."""
    b = S.P[:, -1]; i = np.flatnonzero((b[:, 1] < y0) & (b[:, 1] > y1)); u = S.u[i]; n = max(2, math.ceil((u[-1] - u[0]) / h)); return S(np.stack([np.linspace(u[0], u[-1], n + 1), np.full(n + 1, S.v[-1])], 1))
def junta(A, p, n, w, hondo, m="goma", cerrado=False): cordon(A, p - n * hondo, [(-w / 2, -.006), (w / 2, -.006), (w / 2, -.0006), (w * .25, .0012), (-w * .25, .0012), (-w / 2, -.0006)], m, np.cross(n, _nn(np.gradient(p, axis=0))), cerrado, 60)
def cuerpo_chapa(A, S, R, casa, P1, P2):
    """Chapa fija del auto: guardabarros, laterales, zocalos, techo, juntas y pasarruedas."""
    ad, at = S(boca(S, EJE, 0))[0], S(boca(S, -EJE, 0))[0]
    for f in espejar(A):
        for k, arco in (("aleta", ad), ("cuarto", at)):
            M = R[k]
            if k == "cuarto" and f > 0:   # tapa de nafta, solo a la derecha
                K = recto(S, [(-1.505, .858), (-1.640, .862), (-1.632, .735), (-1.515, .742)], .032, .03); t, M = recortar(M, K, S, .008); A.chapa(t, PINT, luz=.003, r=.002, fondo=.010); A.malla(hundir(t, .011), "plastico_negro", 0)
            q, c = cantear(M, 0, .004, .022, cerca(arco, .02)); q2, c2 = cantear(q, .0036, .0026, .014, lejos(arco, .02)); franja(A, S, q2) if k == "aleta" else A.malla(q2, PINT, .06); [A.malla(x, PINT, .12) for x in (c, c2)]
        q, c = cantear(R["zocalo"], .002, .003, .016); A.malla(q, "plastico_negro", .1); A.malla(c, "plastico_negro", .15); A.anillos = quicio(A, P1), quicio(A, P2)
        # pasarruedas por adentro
        for ye, xi in ((EJE, .47), (-EJE, .585)):
            t = np.radians(np.linspace(-9, 189, 20)); G = np.stack([np.stack([0 * t + x, ye + r * np.cos(t), RR + r * np.sin(t)], 1) for x, r in ((.884, .3705), (.86, .378), (.74, .384), (xi + .02, .386), (xi, .368), (xi, .001))]); A.loft(G, "plastico_negro", cerrado=False, liso=50, bd=.1)
    # techo y su canaleta
    for f in espejar(A): A.chapa(R["techo"], PINT, luz=.0085, r=.003, fondo=.010); p, n = linea_techo(S, .20, -.99, .06); junta(A, p, n, .0125, .0022)
def cristales(S, R, casa):
    """Parabrisas y luneta (mallas aparte, en coordenadas del auto) con banda negra, y los burletes que quedan en el cuerpo."""
    PB, LU, J = Masa(), Masa(), Masa()
    for A, k, w in ((PB, "parabrisas", (.045, .026, .045)), (LU, "luneta", (.030, .034, .050))):
        M = R[k]; aba = (lambda y: paso(.88, .95, y)) if k == "parabrisas" else (lambda y: paso(-1.60, -1.66, y)); arr = (lambda y: paso(.36, .26, y)) if k == "parabrisas" else (lambda y: paso(-1.13, -1.03, y)); an = lambda P: w[1] + (w[0] - w[1]) * aba(P[:, 1]) + (w[2] - w[1]) * arr(P[:, 1]); _, b = banda(M, casa, an)
        for f in espejar(A):
            q, c = cantear(M, .007, .001, .0035); A.malla(q, "vidrio", 0); A.malla(c, NEGRO, 0); A.malla(hundir(b, .0022), NEGRO, 0); A.malla(hundir(b, .0045), "plastico_negro", 0, dado=True)
            if k == "luneta":   # hilos del desempanador
                for i in range(9): y = -1.16 - i * .052; X = np.linspace(0, .50 + i * .006, 8); w_ = np.stack([X, y + .075 / .59 ** 2 * X * X], 1); p, n = casa(w_); p = p - n * .0024; A.loft(np.stack([p - V3(0, .0011, 0), p + V3(0, .0011, 0)]), "cobre", cerrado=False, liso=0)
        P, N = contorno3(M); junta(J, P[::2], N[::2], .010, .0012, cerrado=True)
    return PB, LU, J
def torpedo_ext(A, S, R, casa, capo):
    """Rejilla plastica al pie del parabrisas, brazos y escobillas."""
    X = np.linspace(0, .685, 14); yh = np.interp(X, (0, .35, .6, .69), (1.10, 1.075, 1.012, .985)); yg = 1.052 - (1.052 - .925) / .688 ** 2 * X * X; zh = capo(np.stack([X, yh], 1))[0][:, 2]; zg = casa(np.stack([X, yg], 1))[0][:, 2]
    fil = [(yh + .035, zh - .050), (yh + .004, zh - .044), (yh - .004, zh - .030), (yh * .55 + yg * .45, zh * .5 + zg * .5 - .024), (yg + .008, zg - .010), (yg - .004, zg - .0085), (yg - .03, zg - .002)]; G = np.stack([np.stack([X, y, z], 1) for y, z in fil]); G = np.concatenate([G[:, :0:-1] * V3(-1, 1, 1), G], 1); A.loft(G[:, ::-1], "plastico_negro", cerrado=False, liso=35, bd=.1)
    for i in range(3, len(X) - 1):   # ranuras de la toma de aire
        for s in (1, -1): a, b = (G[2, len(X) - 1 + s * i] * (1 - t) + G[3, len(X) - 1 + s * i] * t for t in (.25, .95)); A.viga(a + V3(0, 0, .001), b + V3(0, 0, .001), .009, .004, "goma", tapas=False)
    # limpiaparabrisas: brazo, pivote y escobilla apoyada en el vidrio
    for x0, x1, xp in ((-.545, .045, -.585), (.075, .565, .035)):
        x = np.linspace(x0, x1, 12); y = 1.052 - (1.052 - .925) / .688 ** 2 * x * x - .032 - .022 * (x - x0) / (x1 - x0); w_ = np.stack([np.abs(x), y], 1); p, n = casa(w_); p[:, 0] = x; n[:, 0] *= np.sign(x); cordon(A, p + n * .001, [(-.0010, 0), (.0010, 0), (.0014, .0095), (-.0014, .0095)], "goma", np.cross(n, _nn(np.gradient(p, axis=0))), tapas=True); cordon(A, p + n * .009, [(-.007, .0005), (.0065, 0), (.0045, .0052), (-.0015, .0080), (-.0062, .0038)], "plastico_negro", np.cross(n, _nn(np.gradient(p, axis=0))), tapas=True)
        yp = 1.052 - (1.052 - .925) / .688 ** 2 * xp * xp + .018; zp = casa(np.array([[abs(xp), yp]]))[0][0, 2]; b = V3(xp, yp, zp + .012); m = p[6] + n[6] * .020; A.cil(b - V3(0, 0, .03), b + V3(0, .001, .008), .0165, "plastico_negro", 16); q = curva([b + V3(0, 0, .010), b + V3((m - b)[0] * .28, -.018, .021), b * .4 + m * .6 + V3(0, 0, .011), m], .05); A.loft(np.stack([np.stack([q[:, 0], q[:, 1] + s * np.linspace(.0125, .0065, len(q)), q[:, 2] + h], 1) for s, h in ((1, -.003), (.7, .0035), (-.7, .0035), (-1, -.003))], 1)[:, ::-1], "plastico_negro", liso=40, tapas=(True, True)); A.bloque(m - n[6] * .006, (.045, .013, .014), "plastico_negro")
def antena(A, casa):
    """Aleta de tiburon atras en el techo."""
    o, n = casa(np.array([[0, -.845]])); o = o[0]; G = []
    for t, w, h in ((0, .5, .2), (.08, .8, .12), (.30, 1, .52), (.58, .98, .88), (.80, .84, 1.0), (.93, .55, .92), (1.0, .28, .70)):
        y = .070 - .165 * t; z = float(casa(np.array([[0, o[1] + y]]))[0][0, 2]) - .003; b, H = .027 * w, .052 * h; G.append([(b, o[1] + y, z), (b * .92, o[1] + y, z + H * .16), (b * .50, o[1] + y, z + H * .55), (b * .20, o[1] + y, z + H * .93), (0, o[1] + y, z + H), (-b * .20, o[1] + y, z + H * .93), (-b * .50, o[1] + y, z + H * .55), (-b * .92, o[1] + y, z + H * .16), (-b, o[1] + y, z)])
    A.loft(np.array(G)[:, ::-1], PINT, cerrado=False, liso=60); A.poli3(np.array(G[-1]), PINT); A.poli3(np.array(G[0])[::-1], PINT)
def espejo_ext(S, L):
    """Espejo derecho en coordenadas del auto."""
    A = Masa(); c = V3(.968, .672, 1.018); n = 24
    def sec(y, w, h, dx=0, dz=0, e=2.6): t = np.arange(n) * TAU / n + TAU / (2 * n); x, z = np.cos(t), np.sin(t); return np.stack([c[0] + dx + w * np.sign(x) * np.abs(x) ** (2 / e) * (1 - .10 * z), 0 * t + y - .10 * (np.cos(t) * w), c[2] + dz + h * np.sign(z) * np.abs(z) ** (2 / e)], 1)
    ys = [(.1000, .012, .007), (.0970, .032, .019), (.0905, .058, .036), (.074, .084, .051), (.045, .1005, .0605), (.010, .107, .0645), (-.026, .1085, .0655), (-.036, .1080, .0650)]; G = np.stack([sec(c[1] + y, w, h) for y, w, h in ys]); A.loft(G, PINT, liso=70, mats=lambda i, j: "plastico_negro" if 13 <= j <= 22 else PINT, bd=.08); A.poli3(G[0][::-1], PINT)
    H = [sec(c[1] - .036, .1080, .0650), sec(c[1] - .0385, .1045, .0615), sec(c[1] - .0330, .1015, .0590)]; A.loft(np.stack(H), "plastico_negro", liso=30); g = sec(c[1] - .0335, .1015, .0590); A.poli3(g, "espejo")
    # luz de giro en el borde de adelante: lente finita que envuelve la carcasa
    P = np.stack([[(c[0] + w * abs(math.cos(t)) ** (2 / 2.6) * (1 - .10 * math.sin(t)), c[1] + y - .10 * math.cos(t) * w, c[2] + h * math.copysign(abs(math.sin(t)) ** (2 / 2.6), t)) for t in (-.085, .055)] for y, w, h in ((.090, .060, .037), (.074, .084, .051), (.056, .096, .058), (.036, .1030, .0617), (.010, .107, .0645))]); T = _nn(np.gradient(P.mean(1), axis=0)); N = _nn(np.cross((0, 0, 1), T)); N *= np.sign(N[-1, 0]); luz = lambda M, a, m: M.loft((P + N[:, None] * a)[:, ::-1], m, cerrado=False, liso=70, bd=0)
    luz(A, .0012, "plastico_naranja")
    for l, f in (("d", 1), ("i", -1)):
        with L["luz_guino_" + l].en(esc=(f, 1, 1)): luz(L["luz_guino_" + l], .0022, "led_ambar")
    # pie: del triangulo de la ventanilla a la carcasa
    p0, n0 = S(S.lat([(.665, .985)])); a = p0[0] - n0[0] * .004; b = c + V3(-.075, -.005, -.047); R_ = []
    for t in np.linspace(0, 1, 6): m = a * (1 - t) + b * t + V3(0, 0, -.014 * math.sin(math.pi * t)); w, h = .045 - .010 * t, .026 - .011 * t; R_.append([m + V3(0, w * math.cos(k), h * math.sin(k)) for k in np.arange(12) * TAU / 12])
    A.loft(np.array(R_)[:, ::-1], "plastico_negro", liso=60)
    return A

# ================================================================= AUTO: ruedas
def rueda_auto():
    """Rueda de 17 pulgadas: cubierta con dibujo, llanta de cinco pares de rayos con cara torneada, disco y bulones. Eje X, cara de afuera hacia +X."""
    A = Masa(); X = lambda r, a, x: np.stack([np.broadcast_to(x, np.shape(a)), r * np.cos(a), r * np.sin(a)], -1)
    # cubierta: 46 tacos; los surcos de los hombros son gajos angostos con el perfil mas bajo
    n = 38; a = np.sort(np.concatenate([np.arange(n) * TAU / n, np.arange(n) * TAU / n + .026])); a = np.append(a, TAU + a[0]); su = np.append(np.tile([1, 0], n), 1).astype(float)
    pf = [(.2275, .1010), (.2360, .1090), (.2700, .1125), (.3000, .1080), (.3135, .0970), (.3185, .0830), (.3195, .0640), (.3130, .0610), (.3130, .0530), (.3200, .0500), (.3216, .0050)]; pf = pf + [(r, -x) for r, x in pf[::-1]]; hom = [0, 0, 0, .0020, .0062, .0065, .0055, 0, 0, 0, 0]; hom += hom[::-1]
    # el surco del hombro sale cortado a pico: gajo hundido con sus paredes (dos anillos por borde seria mas caro que lo que se ve)
    G = np.stack([X((r - h * su), a, x) for (r, x), h in zip(pf, hom)], 1); A.loft(G[:, ::-1], "goma", cerrado=False, liso=32, bd=0)
        # llanta: labio, garganta y cara interna
    A.torno([(.2100, .0700), (.2150, .0950), (.2215, .1035), (.2280, .1045), (.2305, .0985)][::-1], ["aluminio_cepillado"] * 4, 48, arista=40, eje=(1, 0, 0), bd=.1)
    A.torno([(.2300, -.1045), (.2180, -.1040), (.2050, -.0700), (.1960, -.0350), (.1960, .0300), (.2100, .0700)][::-1], "aluminio_negro", 36, arista=50, eje=(1, 0, 0), bd=.05)
    # rayos: cinco pares en V, cara torneada clara y costados oscuros
    rs = np.array([.044, .074, .115, .165, .2095]); xf = np.interp(rs, (.044, .062, .085, .115, .150, .182, .2095), (.0700, .0692, .0672, .0672, .0708, .0770, .0862)); an = np.interp(rs, (.044, .085, .150, .182, .2095), (.0150, .0112, .0098, .0108, .0165)); co = np.interp(rs, (.044, .085, .2095), (.0135, .0175, .0350)); gr = np.interp(rs, (.044, .115, .2095), (.050, .040, .034))
    for k in range(5):
        for s in (1, -1):
            t0 = math.pi / 2 + k * TAU / 5; e = V3(0, math.cos(t0), math.sin(t0)); u = V3(0, -math.sin(t0), math.cos(t0)); S_ = []
            for r, x, w, c, g in zip(rs, xf, an, co, gr): b = e * r + u * (s * c); S_.append([b + u * p + V3(q, 0, 0) for p, q in ((-w * .95, x - g), (-w * 1.02, x - .006), (-w * .80, x), (w * .80, x), (w * 1.02, x - .006), (w * .95, x - g))])
            A.loft(np.array(S_)[:, ::-1], "aluminio_negro", cerrado=False, liso=30, bd=.05, mats=lambda i, j: "aluminio_cepillado" if j == 2 else "aluminio_negro")
    # maza, tapa con emblema y cinco bulones hundidos
    A.torno([(.0620, .020), (.0640, .058), (.0625, .0665), (.0590, .0695), (.0330, .0700), (.0325, .0660), (.0305, .0660)], ["aluminio_negro", "aluminio_negro", "aluminio_cepillado", "aluminio_cepillado", "aluminio_negro", "aluminio_negro"], 30, arista=40, eje=(1, 0, 0), bd=.05); A.torno([(.0305, .0650), (.0300, .0705), (.0280, .0725), (.0255, .0728), (.0245, .0712), (0, .0712)], ["cromado"] * 4 + [NEGRO], 24, arista=40, eje=(1, 0, 0), bd=.03)
    with A.en(M=marco_pared((.0711, 0, 0), (1, 0, 0))):
        for k in (0, 1, 2): A.losa([(-.0145 + .003 * k, .0075 - .007 * k), (.0145 - .002 * k, .011 - .007 * k), (.011 - .002 * k, .006 - .007 * k), (-.0125 + .003 * k, .0035 - .007 * k)], .000, .0018, "cromado", tapas="+")
    for k in range(5):
        t = math.pi / 2 + (k + .5) * TAU / 5; c = V3(.0705, .0465 * math.cos(t), .0465 * math.sin(t)); A.torno([(.0098, -.0005), (.0092, -.0030), (.0086, -.0180), (0, -.0180)], "aluminio_negro", 10, c=c, eje=(1, 0, 0), bd=0); A.cil(c - V3(.018, 0, 0), c - V3(.0045, 0, 0), .0066, "inox_pulido", 6, tapas="1")
    t = math.pi / 2 + .31; v = V3(.080, .2030 * math.cos(t), .2030 * math.sin(t)); A.cil(v - V3(.03, 0, 0), v + V3(.006, 0, 0), .0036, "goma", 8); A.cil(v + V3(.006, 0, 0), v + V3(.013, 0, 0), .0042, "plastico_negro", 8)
    # disco ventilado con su campana
    A.torno([(.0700, .045), (.0720, .0245), (.0900, .0240), (.1500, .0235), (.1500, .0140), (.1420, .0135), (.1420, .0065), (.1500, .0060), (.1500, -.0030), (.0700, -.0030)][::-1], ["acero", "acero_oscuro", "acero_oscuro", "acero_oscuro", "acero_oscuro", "acero_oscuro", "acero", "acero", "acero_oscuro"], 32, arista=30, eje=(1, 0, 0), bd=0)
    return A
def pinza_auto():
    """Pinza de freno de la rueda derecha: abraza el disco por atras."""
    A = Masa(); m = "pintura_roja"; t = np.radians(np.linspace(148, 206, 6)); X = lambda r, x: np.stack([0 * t + x, r * np.cos(t), r * np.sin(t)], 1); fin = .0065 * np.array([1.6, .2, 0, 0, .2, 1.6])
    G = np.stack([X(.098 + fin, .0560), X(.112, .0600), X(.140, .0600), X(.156 - fin, .0560), X(.1655 - fin, .0440), X(.1655 - fin, -.0250), X(.156 - fin, -.0380), X(.100 + fin, -.0400), X(.098 + fin, -.0070), X(.153, -.0070), X(.153, .0280), X(.098 + fin, .0280)], 1); A.loft(G, m, liso=35, tapas=(True, True), bd=.15)
    for a in (160, 194): p = V3(.0595, .126 * math.cos(a * RAD), .126 * math.sin(a * RAD)); A.cil(p - V3(.004, 0, 0), p + V3(.0025, 0, 0), .0165, m, 14, bd=.1); A.cil(p, p + V3(.0045, 0, 0), .0075, "acero_oscuro", 6)
    for a in (150, 204): p = V3(.012, .162 * math.cos(a * RAD), .162 * math.sin(a * RAD)); A.cil(p + V3(-.045, 0, 0), p + V3(.030, 0, 0), .0085, "acero_oscuro", 10)
    A.tubo([(-.030, .150 * math.cos(3.0), .150 * math.sin(3.0)), (-.070, -.150, .05), (-.110, -.120, .11), (-.150, -.06, .16)], .006, "goma", 8, .03); return A

# ================================================================= AUTO: interior
XC, OJO = -.37, V3(-.37, -.10, 1.135)        # eje del conductor y sus ojos
CV, AV = V3(-.37, .335, .858), 24 * RAD      # centro del volante e inclinacion de la columna
EV = V3(0, -math.cos(AV), math.sin(AV))      # eje del volante, hacia el conductor
CR, AR = V3(-.37, .652, .891), 17.5 * RAD   # centro del tablero de relojes e inclinacion de la placa
ER, UR = V3(0, -math.cos(AR), math.sin(AR)), V3(0, math.sin(AR), math.cos(AR))
RELOJ = dict(vel=(CR + V3(-.0735, 0, 0), .0545), rpm=(CR + V3(.0735, 0, 0), .0545))
FORRO, TAPIZ, CUERO, DURO = "cuerda", "tela_asiento", "cuero_negro", "grafito"      # DURO: plastico mate del tablero. plastico_tablero tiene rugosidad .45, justo donde el motor deja de leer la pantalla: sale manchado
_plan = {}
def planas(A, texto, p, n, alto, m, sep=.0004, ancho=None, arriba=None, res=1):
    """Letras y numeros planos (solo la cara): para esferas de relojes, botones y carteles chicos."""
    k = (texto, res)
    if k not in _plan:
        c = bpy.data.curves.new("letras", "FONT"); c.body = texto; c.size = 1; c.resolution_u = res; c.offset = .008; o = bpy.data.objects.new("letras", c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles(); V = np.array([v.co[:] for v in me.vertices]); I = np.array([t.vertices[:] for t in me.loop_triangles]); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me); P = V[I]; q = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 2]; P = P[np.abs(q) > 1e-9]; q = q[np.abs(q) > 1e-9]; P[q < 0] = P[q < 0][:, ::-1]; P[..., 0] -= (V[:, 0].min() + V[:, 0].max()) / 2; P[..., 1] -= .345; _plan[k] = P / .69
    P = _plan[k]; F = marco_pared(p, n)
    if arriba is not None: F[:3, 1] = _n(arriba); F[:3, 0] = np.cross(F[:3, 1], F[:3, 2])
    with A.en(M=F): k = alto if not ancho else min(alto, ancho / np.ptp(P[..., 0])); Q = P * (k, alto, 0) + V3(0, 0, sep); N = np.zeros_like(Q); N[..., 2] = 1; A._add(Q, N, Q[..., :2].copy(), m, 0)
def esfera_reloj(A, c, r, e, u, marcas, numeros, unidad, cero=135, fondo=-135, r_num=.70, h=.0072, roja=None, m="esmalte_blanco", aro="cromado", fino=1.0, chico=.0048):
    """Esfera de instrumento: c centro, e hacia el que mira, u arriba. marcas: [(fraccion, largo, ancho)]; numeros: [(fraccion, texto)]. Angulos en grados, positivos antihorarios desde las 12."""
    F = np.eye(4); F[:3, 2] = e; F[:3, 1] = u; F[:3, 0] = np.cross(u, e); F[:3, 3] = c; ang = lambda f: (90 + cero + (fondo - cero) * f) * RAD
    n = 40 if r > .05 else 32 if r > .03 else 20
    with A.en(M=F):
        A.torno([(r * 1.045, -.006), (r * 1.045, .0050), (r * 1.005, .0068), (r * .965, .0050), (r * .955, .0002)], aro, n, arista=50, bd=0); A.torno([(r * .955, .0002), (0, .0002)], "plastico_negro", n, bd=0)
        for f, l, w in marcas: a = ang(f); d, t = V3(math.cos(a), math.sin(a), 0), V3(-math.sin(a), math.cos(a), 0); z = V3(0, 0, .0006); r1 = r * .915; A.cuad(*(z + d * x + t * y for x, y in ((r1 - l, -w / 2), (r1, -w / 2), (r1, w / 2), (r1 - l, w / 2))), m, n=(0, 0, 1))
        if roja: X = [ang(roja[0] + (roja[1] - roja[0]) * i / 8) for i in range(9)]; [A.cuad(*(V3(q * math.cos(a), q * math.sin(a), .0008) for a, q in ((X[i], r * .935), (X[i + 1], r * .935), (X[i + 1], r * .895), (X[i], r * .895))), "pintura_roja", n=(0, 0, 1)) for i in range(8)]
    x = np.cross(u, e)
    for f, t in numeros: a = ang(f); planas(A, t, c + (x * math.cos(a) + u * math.sin(a)) * r * r_num, e, h, m, .0006, arriba=u)
    if unidad: planas(A, unidad, c - u * r * .42, e, chico, m, .0006, arriba=u)
def aguja_reloj(L, e, u, m="pintura_roja", w=.0024, cola=.22, cubo=.0068, z=.0032):
    """Aguja apuntando a las 12 con su eje en el origen, en los ejes del vehiculo."""
    A = Masa(); F = np.eye(4); F[:3, 2] = e; F[:3, 1] = u; F[:3, 0] = np.cross(u, e)
    with A.en(M=F): A.loft(np.array([[(-w * k, y, z), (0, y, z + .0012), (w * k, y, z), (0, y, z - .0006)] for y, k in ((-L * cola, .75), (0, .75), (L * .97, .26), (L, .05))])[:, ::-1], m, liso=20, tapas=(True, True), bd=0); A.torno([(cubo, .001), (cubo, z + .0022), (cubo * .8, z + .0034), (0, z + .0036)], "plastico_negro", 20, bd=0)
    return A
def relojes_auto(A):
    """Los dos relojes, la pantalla del medio y la placa."""
    F = np.eye(4); F[:3, 2] = ER; F[:3, 1] = UR; F[:3, 0] = np.cross(UR, ER); F[:3, 3] = CR
    with A.en(M=F):
        A.losa(sRR(.292, .150, .05, 5), -.010, -.0002, "plastico_negro", tapas="+"); A.losa(sRR(.043, .070, .005, 2), -.0002, .0012, NEGRO); z = .0016
        for i in range(8): A._poli([(-.0165, -.030 + i * .0046), (-.0125, -.030 + i * .0046), (-.0125, -.0268 + i * .0046), (-.0165, -.0268 + i * .0046)], z, 1, "pantalla" if i < 6 else "plastico_gris"); A._poli([(.0125, -.030 + i * .0046), (.0165, -.030 + i * .0046), (.0165, -.0268 + i * .0046), (.0125, -.0268 + i * .0046)], z, 1, "pantalla" if i < 4 else "plastico_gris")
        A._poli([(-.017, .0130), (.017, .0130), (.017, .0135), (-.017, .0135)], z, 1, "pantalla")
    P = lambda x, y: CR + np.cross(UR, ER) * x + UR * y + ER * .0012
    planas(A, "14:25", P(0, .0230), ER, .0085, "pantalla", arriba=UR); planas(A, "21°C", P(0, .0015), ER, .0048, "pantalla", arriba=UR); planas(A, "048213", P(0, -.0085), ER, .0040, "pantalla", arriba=UR); planas(A, "km", P(0, -.0155), ER, .0034, "pantalla", arriba=UR)
    c, r = RELOJ["vel"]; esfera_reloj(A, c, r, ER, UR, [(i / 24, .0072 if i % 2 == 0 else .0042, .0015 if i % 2 == 0 else .0009) for i in range(25)], [(i / 12, str(i * 20)) for i in range(13)], "km/h", h=.0058)
    c, r = RELOJ["rpm"]; esfera_reloj(A, c, r, ER, UR, [(i / 32, .0078 if i % 4 == 0 else .0050 if i % 2 == 0 else .0032, .0016 if i % 4 == 0 else .0009) for i in range(33)], [(i / 8, str(i)) for i in range(9)], "x1000 rpm", h=.0082, roja=(6.5 / 8, 1))
def piel_tablero(casa):
    """Superficie del tablero: u = x, v = largo del perfil desde el pie del parabrisas hasta abajo."""
    x = np.linspace(-.745, .745, 150); a = np.abs(x); al = np.maximum(a - .58, 0) / .165; yf = 1.034 - .255 * x * x; zv = casa(np.stack([np.minimum(a, .69), yf], 1))[0][:, 2]; dy = .035 * al ** 2; n = len(x); f = lambda y, z: np.stack([x, np.broadcast_to(y, n), np.broadcast_to(z, n)], 1)
    Q = np.stack([f(yf, zv - .015), f(yf - .060, .929 - .010 * (a / .7) ** 2), f(.655 + dy, .944), f(.585 + dy, .917), f(.600 + dy, .803), f(.624 + dy, .786), f(.672 + dy, .560), f(.80, .455)], 1); t = np.tile([0, .02, .035, .014, .006, .007, .05, 0], (n, 1)); c = np.tile([0, .004, .003, .002, 0, .004, 0], (n, 1)); P, i0, i1 = secciones(Q, t, c, [4, 8, 6, 8, 2, 12, 6], [0, 6, 8, 6, 3, 3, 8]); N = normales(P); N *= np.sign(N[75, 12, 2]); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[75], axis=0), axis=1))]); D = Piel(P, N, x, v); D.i0, D.i1 = i0, i1; return D
def tablero_auto(A, casa):
    D = piel_tablero(casa); m_ = lambda a, b: (a + b) // 2; fil = sorted({*D.i0, *D.i1, *(m_(a, b) for a, b in zip(D.i1[1:], D.i0[2:])), *(m_(D.i0[k], D.i1[k]) for k in (1, 2, 3, 5)), len(D.v) - 1}); X = np.linspace(-.745, .745, 27); W = np.stack(np.meshgrid(X, D.v[fil], indexing="ij"), -1); p, n = D(W.reshape(-1, 2)); M = rejilla(p.reshape(*W.shape[:2], 3), n.reshape(*W.shape[:2], 3), W)
    fr = lambda P: D.en(P, (0, 2), np.arange(len(D.v)) > D.i0[2]); K = lambda P, r, h=.06: fr(densificar(redondear(P, r, 3), h)); rect = lambda x0, z0, x1, z1, r: K([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], r)
    def saca(k):
        nonlocal M; q, M = recortar(M, k, D, .006); return q
    v0, v1 = D.en([(XC, .745)], (0, 1), (np.arange(len(D.v)) < D.i1[1]) & (np.arange(len(D.v)) > D.i0[1]))[0, 1], fr([(XC, .800)])[0, 1]; saca(np.array([(XC - .162, v0), (XC + .162, v0), (XC + .162, v1), (XC - .162, v1)]))   # boca de los relojes
    # ventilaciones, franja de aluminio y guantera
    for x0, x1 in ((-.700, -.590), (.590, .700), (-.128, -.006), (.006, .128)):
        q = saca(rect(x0, .822, x1, .886, .012)); P, N = contorno3(q); d = V3(0, 1, 0); hueco(A, P, d, [(-.004, .001), (-.0035, -.0025), (0, -.0035), (.003, -.0018), (.004, .003), (.006, .040)], NEGRO, 40, fondo="plastico_negro")
        for i in range(4): z = .834 + i * .0135; y = D(fr([((x0 + x1) / 2, z)]))[0][0, 1] + .010; A.extru([(-.0012, -.011), (.0012, -.011), (.0016, .011), (-.0016, .011)], (x0 + .005, y, z), (x1 - .005, y, z), "plastico_negro", (0, 0, 1), False)
        for x in np.linspace(x0 + .02, x1 - .02, 4): y = D(fr([(x, .854)]))[0][0, 1] + .024; A.bloque((x, y, .854), (.002, .018, .056), "plastico_negro")
        A.bloque(((x0 + x1) / 2, D(fr([((x0 + x1) / 2, .854)]))[0][0, 1] + .004, .854), (.012, .014, .010), "cromado")
    fr_ = [saca(rect(-.575, .812, -.545, .830, .004)), saca(rect(.142, .830, .578, .856, .006)), saca(rect(-.194, .830, -.142, .856, .006))][1:]
    for q in fr_: A.malla(q, "aluminio_cepillado", 0)
    g = saca(rect(.165, .585, .640, .772, .018)); A.chapa(g, DURO, luz=.0035, r=.003, fondo=.012, bd=0); p, n = D(fr([(.40, .745)])); A.bloque(p[0] + n[0] * .002, (.085, .012, .016), NEGRO, ch=.003); A.chapa(M, DURO, luz=.0035, r=.003, fondo=.012, bd=0, filtro=lambda V: (np.abs(np.abs(V[:, 0]) - .745) > 1e-4) & (V[:, 1] < .79)); A.malla(hundir(g, .013), "plastico_negro", 0)
    # laterales del tablero
    for s in (1, -1): P = D(np.stack([np.full(len(fil), s * .745), D.v[fil]], 1))[0]; A.poli3(np.concatenate([P, [[s * .745, .90, .455]]])[::s], DURO)
    # visera de los relojes
    t = np.linspace(0, math.pi, 21); U = lambda y, a, h, z0=.806: np.stack([XC + a * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** (2 / 3.0), 0 * t + y + .0 * t, z0 + h * np.abs(np.sin(t)) ** (2 / 2.6)], 1)
    inc = lambda G, k: G + np.stack([0 * t, (G[:, 2] - .806) * k, 0 * t], 1); L = [inc(U(.700, .158, .176), .2), inc(U(.615, .158, .172), .10), inc(U(.560, .158, .172), .10), inc(U(.549, .161, .176), .10), inc(U(.547, .166, .182), .10), inc(U(.553, .1705, .187), .10), inc(U(.62, .173, .186), .10), inc(U(.72, .176, .170), .12), inc(U(.86, .182, .085), .0)]
    A.loft(np.stack(L), DURO, cerrado=False, liso=45, bd=0); a = L[0][[0, -1]], L[4][[0, -1]]; z = .806; A.losa([(XC - .168, .55), (XC + .168, .55), (XC + .168, .72), (XC - .168, .72)], z - .014, z, DURO); relojes_auto(A)
    # pantalla central apoyada sobre el tablero
    F = C._T((.0, .575, .957), rz=-6, rx=80)
    with A.en(M=F):
        A.losa(sRR(.262, .152, .010, 4), -.014, -.001, "plastico_negro"); A.losa(sRR(.258, .148, .008, 4), -.001, .0004, NEGRO); A.bloque((0, -.03, -.03), (.10, .08, .04), "plastico_negro"); B2 = lambda x0, y0, x1, y1, m="pantalla", z=.0008: A._poli([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], z, 1, m)
        for x in (-.107, -.107 + .0428, -.107 + .0856, -.107 + .1284, -.107 + .1712, .107): A._poli([(x + .0085 * q, -.060 + .0085 * r) for q, r in sP(1, 12)], .0008, 1, "plastico_gris" if x != -.107 else "pantalla")
        B2(-.122, -.046, .122, -.0454, "plastico_gris")   # mapa: calles y recorrido
        for x0, y0, x1, y1, w in ((-.122, -.02, .02, -.012, .0022), (-.122, .025, .02, .036, .0022), (-.095, -.045, -.085, .055, .0022), (-.045, -.045, -.037, .055, .0022), (.0, -.045, .004, .055, .0014), (-.122, .003, .02, .010, .0012), (-.07, -.045, -.062, .055, .0012)): d = _n(V3(x1 - x0, y1 - y0, 0)); u = V3(-d[1], d[0], 0) * w / 2; a, b = V3(x0, y0, .0008), V3(x1, y1, .0008); A.cuad(a - u, b - u, b + u, a + u, "plastico_gris", n=(0, 0, 1))
        for a, b in (((-.066, -.045), (-.0605, .012)), ((-.0605, .012), (-.041, .0135)), ((-.041, .0135), (-.0375, .055))): a, b = V3(*a, .0011), V3(*b, .0011); d = _n(b - a); u = V3(-d[1], d[0], 0) * .0016; A.cuad(a - u, b - u, b + u, a + u, "pantalla", n=(0, 0, 1))
        A._poli([(-.0605, .020), (-.0665, .004), (-.0545, .004)], .0013, 1, "esmalte_blanco"); B2(.026, -.040, .0265, .052, "plastico_gris")
        for i, w in enumerate((.075, .060, .068)): B2(.036, .038 - i * .010, .036 + w, .0412 - i * .010, "esmalte_blanco" if i == 0 else "plastico_gris")
        B2(.036, .000, .118, .0012, "plastico_gris"); B2(.036, .000, .078, .0012); B2(-.122, .058, .122, .0586, "plastico_gris")
        for k, x in enumerate((.055, .077, .099)): A._poli([(x + (.006 if k == 1 else .0045) * q, -.020 + (.006 if k == 1 else .0045) * r) for q, r in (sP(1, 14) if k == 1 else ((-.7, -1), (1, 0), (-.7, 1)) if k == 2 else ((.7, -1), (.7, 1), (-1, 0)))], .0008, 1, "pantalla")
    p = (F @ np.array([.095, .0655, .001, 1]))[:3]; planas(A, "14:25", p, F[:3, 2], .007, "esmalte_blanco", arriba=F[:3, 1]); return D
def trama(A, i, j, k=1.0):
    """Cambia la proyeccion de la textura de todo lo dibujado: plana en los ejes i, j."""
    for L in (A.b3, A.b4):
        for n, b in enumerate(L): L[n] = (b[0], b[1], np.stack([b[0][..., i], b[0][..., j]], -1) * k, *b[3:])
def volante_auto():
    """Volante de tres rayos con el centro en el origen y el eje hacia el conductor."""
    A = Masa(); U = V3(0, math.sin(AV), math.cos(AV)); F = np.eye(4); F[:3, 0] = (1, 0, 0); F[:3, 1] = U; F[:3, 2] = EV
    with A.en(M=F):
        # aro: seccion ovalada, chato abajo, con los apoyos de los pulgares
        n = 48; t = np.arange(n + 1) * TAU / n; d = np.abs((t - 1.5 * math.pi + math.pi) % TAU - math.pi); R = np.minimum(.1720, .1585 / np.maximum(np.cos(np.minimum(d, 1.2)), .3)); g = 1 + .16 * np.exp(-((np.abs((t - math.pi / 2 + math.pi) % TAU - math.pi) - 1.02) / .16) ** 2); s = np.arange(10) * TAU / 10
        G = np.stack([np.stack([(R + .0138 * g * math.cos(a)) * np.cos(t), (R + .0138 * g * math.cos(a)) * np.sin(t), .0158 * g * math.sin(a)], 1) for a in s], 1); A.loft(G, CUERO, liso=60, bd=.02)
        # maza con la tapa de la bolsa de aire
        c = lambda w, h, z, k=0.0, e=.72: [(w * math.copysign(abs(math.cos(a)) ** e, math.cos(a)) * (1 + k * math.sin(a)), h * math.copysign(abs(math.sin(a)) ** e, math.sin(a)) - .006, z) for a in np.arange(24) * TAU / 24]
        A.loft(np.array([c(.050, .044, -.050), c(.060, .052, -.028), c(.074, .060, -.008), c(.0745, .0605, .010, .10), c(.0705, .0570, .0185, .10), c(.0690, .0555, .0180, .10)]), DURO, liso=50); L_ = [c(.0685, .0550, .0170, .10), c(.0665, .0530, .0212, .10), c(.050, .040, .0262, .10), c(.022, .020, .0280, .10)]; Z = Masa(); Z.loft(np.array(L_), CUERO, liso=60, bd=0); Z.poli3(L_[-1], CUERO); trama(Z, 0, 1); A.pegar(Z)
        with A.en(t=(0, -.004, .0272)):
            A.torno([(.0165, -.002), (.0165, .0012), (.0150, .0022), (.0136, .0012), (0, .0012)], ["cromado"] * 3 + [NEGRO], 24, bd=0)
            for k in (0, 1, 2): A.losa([(-.0098 + .002 * k, .0050 - .0046 * k), (.0098 - .0014 * k, .0074 - .0046 * k), (.0074 - .0014 * k, .0042 - .0046 * k), (-.0084 + .002 * k, .0024 - .0046 * k)], .0010, .0026, "cromado", tapas="+")
        # rayos: dos horizontales con mandos y el de abajo partido, con placas de aluminio
        def rayo(P, m): A.loft(np.array([[tuple(p + V3(*q)) for q in Q] for p, Q in P]), m, liso=45, bd=.02)
        for f in (1, -1):
            with A.en(esc=(f, 1, 1)):
                def sec(x, y, h, z0, z1): r = min(h, z1 - z0) * .22; return (V3(x, y, 0), [(0, -h + r, z0), (0, h - r, z0), (0, h, z0 + r), (0, h, z1 - r), (0, h - r, z1), (0, -h + r, z1), (0, -h, z1 - r), (0, -h, z0 + r)])
                rayo([sec(x, y, h, a, b) for x, y, h, a, b in ((.058, .004, .030, -.012, .0125), (.085, .008, .0235, -.013, .0085), (.120, .012, .0185, -.0125, .0040), (.150, .014, .0175, -.0105, .0025), (.166, .015, .0200, -.0095, .0020))], DURO)
                A.loft(np.array([[(x, y - h, z + .0004), (x, y + h, z + .0004), (x, y + h * .86, z + .0022), (x, y - h * .86, z + .0022)] for x, y, h, z in ((.0745, .0075, .0215, .0090), (.100, .010, .0180, .0063), (.128, .0125, .0150, .0036), (.147, .014, .0135, .0027))])[:, ::-1] , "aluminio_cepillado", liso=30, tapas=(True, True), bd=0)
                A.losa([(.0800, -.0070), (.1080, -.0040), (.1080, .0215), (.0800, .0230)], .0085, .0113, NEGRO); A.torno([(.0072, 0), (.0068, .0022), (0, .0024)], "plastico_negro", 14, c=(.0940, .0085, .0113), bd=0)
                for x, y in ((.0940, .0185), (.0940, -.0015)): A.bloque((x, y, .0118), (.007, .0014, .0006), "esmalte_blanco")
                for x, y in ((.0845, .0085), (.1035, .0085)): A.bloque((x, y, .0118), (.0014, .006, .0006), "esmalte_blanco")
                rayo([(V3(x, y, 0), [(-w, 0, z0), (w, 0, z0), (w, 0, z1), (-w, 0, z1)]) for x, y, w, z0, z1 in ((.030, -.052, .016, -.012, .013), (.034, -.090, .0105, -.012, .006), (.040, -.128, .0090, -.010, .002), (.045, -.156, .0125, -.009, .002))][::-1], "aluminio_cepillado")
                # levas de cambio detras de los rayos
                A.losa([(.088, -.004), (.128, .000), (.134, .040), (.120, .056), (.100, .046)], -.0215, -.0175, "aluminio_negro")
    return A
def mandos_auto(A):
    """Columna, palancas de luces y limpiaparabrisas, arranque y pedales."""
    U = V3(0, math.sin(AV), math.cos(AV)); F = np.eye(4); F[:3, 0] = (1, 0, 0); F[:3, 1] = U; F[:3, 2] = EV; F[:3, 3] = CV
    with A.en(M=F):
        c = lambda w, h, z, dy=0: [(w * math.copysign(abs(math.cos(a)) ** .62, math.cos(a)), h * math.copysign(abs(math.sin(a)) ** .62, math.sin(a)) + dy, z) for a in np.arange(20) * TAU / 20]
        G = [c(.044, .040, -.036, -.006), c(.052, .046, -.042, -.006), c(.056, .052, -.080, -.010), c(.060, .058, -.130, -.016), c(.066, .060, -.330, -.030)]; A.loft(np.array(G[::-1]), DURO, liso=45, bd=0); A.poli3(G[0], DURO); A.cil((0, -.004, -.040), (0, -.004, -.02), .022, "plastico_negro", 16)
        for f in (1, -1):   # palancas con su anillo y puntera
            a, b, e = V3(f * .046, .010, -.066), V3(f * .150, .036, -.050), V3(f * .188, .044, -.044); q = [a, b, e]; A.loft(np.array([[p + V3(0, r * math.cos(t), r * k * math.sin(t)) for t in np.arange(8) * TAU / 8] for p, r, k in ((a, .0085, .8), (b, .0070, .8), (b + V3(f * .003, .001, 0), .0088, .85), (e, .0098, .85), (e + V3(f * .007, .001, 0), .0070, .8))][::f]), "plastico_negro", liso=50, tapas=(True, True), bd=0)
            for k in (0, 1, 2): x = f * (.158 + .009 * k); A.bloque((x, .0385 + .0022 * k, -.0398), (.0045, .0050, .0006), "esmalte_blanco")
    # boton de arranque en el tablero, a la derecha del volante
    p = V3(-.172, .603, .775); A.torno([(.0165, -.004), (.0165, .003), (.0150, .0042), (.0128, .0030), (0, .0030)], ["cromado"] * 3 + ["plastico_negro"], 24, c=p + V3(0, .012, 0), eje=(0, -1, .12), bd=0); planas(A, "START", p + V3(0, .0088, .003), (0, -1, .12), .0042, "esmalte_blanco"); planas(A, "STOP", p + V3(0, .0088, -.0035), (0, -1, .12), .0042, "esmalte_blanco")
    # pedales: chapa de goma con resaltes, brazo y eje
    for x, w, h, y, z, ro in ((-.500, .062, .056, .800, .335, 24), (-.392, .070, .056, .800, .335, 24), (-.272, .048, .135, .835, .285, 30)):
        with A.en(t=(x, y, z), rx=-ro):
            with A.en(M=marco_pared((0, 0, 0), (0, -1, 0))): A.losa(sRR(w, h, .008, 3), -.006, .004, "goma")
            for k in range(5): zz = h * (-.36 + .18 * k); A.bloque((0, -.0052, zz), (w * .80, .0024, h * .055), "aluminio_cepillado")
            q = [(0, .006, -h * .1), (0, .030, h * .3), (.004, .060, .10), (.008, .070, .20)] if h < .1 else [(0, .006, .02), (0, .035, .06), (.010, .055, .15)]; A.tubo(q, .0065, "acero_oscuro", 6, .05)
    with A.en(t=(-.592, .800, .315), rx=-32): A.bloque((0, 0, 0), (.075, .012, .20), "goma", ch=.003)
    A.cil((-.56, .885, .505), (-.20, .885, .505), .011, "acero_oscuro", 10)
# ----------------------------------------------------------------- asientos
def almohadon(A, F, W, perfil, fx, costura=(), k=9, panel=.17, m1=CUERO, m2=TAPIZ, dorso=DURO, bd=.02):
    """Cuerpo tapizado de seccion cerrada. F(t) -> (centro, ancho dir, espesor dir) a lo largo del largo; W(t): medio ancho; perfil(t) -> (espesor, alto del costado, redondez); fx: puntos t. costura: t donde
    una costura cruza el pano del medio. El pano central es de tela y los costados de cuero; en la union hay un canal de costura."""
    T = sorted({*fx, *(c + d for c in costura for d in (-.012, 0, .012))}); G = []; pu = [-1, -.975, -.88, -.70, -.52, -.505, -.49, 0]; pu = pu + [-x for x in pu[-2::-1]]
    for t in T:
        c, x, n = F(t); w = W(t); e, h, r = perfil(t); hun = .0045 if any(abs(t - q) < 1e-9 for q in costura) else 0; S = []
        for u in pu:
            a = abs(u); lat = paso(.50, .82, a); z = e * .5 + h * lat - (e * .5 + h) * (max(0, a - .80) / .20) ** 2.6 * .62; z -= .0050 if abs(a - .505) < .001 else 0; z -= hun if a < .50 else 0; z += .010 * (1 - (a / .49) ** 2) * (a < .49) * r; S.append(c + x * (w * u) + n * z)
        for u in (.96, .55, -.55, -.96): S.append(c + x * (w * u) - n * (e * .5 * (1 - .25 * abs(u) ** 6)))
        G.append(S)
    G = np.array(G); nm = len(pu); A.loft(G, m1, liso=62, bd=bd, mats=lambda i, j: m2 if 5 <= j < nm - 6 else m1 if j < nm - 1 or j == G.shape[1] - 1 else dorso); return G
def butaca(A, x0, m1=CUERO, m2=TAPIZ):
    """Asiento de adelante: base con correderas, almohadon, respaldo con costados, apoyacabezas con sus dos varillas."""
    with A.en(t=(x0, 0, 0)):
        X = V3(1, 0, 0); cur = lambda t, *q: np.interp(t, *zip(*q))
        # almohadon: de adelante (t = 0) hacia atras
        P = curva([(.318, .345), (.330, .385), (.300, .418), (.20, .418), (.05, .392), (-.10, .372), (-.20, .372)], .01); s = np.linspace(0, 1, len(P)); Tg = _nn(np.gradient(P, axis=0))
        F = lambda t: (V3(0, np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])), X, _n(V3(0, np.interp(t, s, Tg[:, 1]), -np.interp(t, s, Tg[:, 0]))))
        almohadon(A, F, lambda t: cur(t, (0, .235), (.10, .250), (.5, .262), (1, .258)), lambda t: (cur(t, (0, .030), (.12, .10), (1, .12)), cur(t, (0, .006), (.15, .026), (.5, .046), (1, .044)), 1), (0, .05, .11, .18, .38, .60, .84, 1), (.28, .50, .72), m1=m1, m2=m2)
        # respaldo: de abajo hacia arriba
        P = curva([(-.165, .385), (-.205, .50), (-.262, .66), (-.322, .82), (-.372, .945), (-.398, 1.005), (-.418, 1.022)], .01); s2 = np.linspace(0, 1, len(P)); Tg2 = _nn(np.gradient(P, axis=0))
        F = lambda t: (V3(0, np.interp(t, s2, P[:, 0]), np.interp(t, s2, P[:, 1])), X, _n(V3(0, np.interp(t, s2, Tg2[:, 1]), -np.interp(t, s2, Tg2[:, 0]))))
        G = almohadon(A, F, lambda t: cur(t, (0, .235), (.2, .258), (.45, .268), (.70, .255), (.86, .205), (.95, .165), (1, .135)), lambda t: (cur(t, (0, .11), (.3, .125), (.7, .105), (.92, .085), (1, .040)), cur(t, (0, .030), (.25, .058), (.55, .060), (.8, .028), (1, .004)), 1), (0, .08, .16, .34, .53, .73, .83, .91, .96, 1), (.25, .44, .63), m1=m1, m2=m2); A.poli3(G[-1][::-1], m1)
        # apoyacabezas
        c0, d = V3(0, -.436, 1.128), _n(V3(0, -.19, .98)); f = np.cross(X, d); sec = lambda h, w, e, dy=0: [c0 + d * h + f * dy + X * (w * math.copysign(abs(math.cos(a)) ** .6, math.cos(a))) - f * (e * math.copysign(abs(math.sin(a)) ** .8, math.sin(a))) for a in np.arange(14) * TAU / 14]
        L = [sec(-.088, .085, .018), sec(-.082, .108, .034), sec(-.045, .126, .047), sec(.010, .130, .052), sec(.055, .122, .046, .004), sec(.082, .100, .032, .008), sec(.090, .080, .018, .010)]; A.loft(np.array(L), m1, liso=70, bd=0); A.poli3(L[-1], m1); A.poli3(L[0][::-1], m1)
        for q in (-.062, .062): a = c0 + X * q - d * .085; A.barra(a, a - d * .075, .0062, "cromado", 8); A.torno([(.0125, 0), (.012, .006), (.007, .007)], "plastico_negro", 12, c=a - d * .036, eje=d, bd=0)
        # base, correderas, regulacion
        A.bloque((0, .045, .305), (.44, .40, .075), "plastico_negro", ch=.012)
        for q in (-.185, .185): A.viga((q, -.20, .232), (q, .30, .232), .042, .030, "acero_oscuro"); [A.bloque((q, y, .255), (.030, .035, .060), "acero_oscuro") for y in (-.15, .24)]
        s = 1 if x0 < 0 else -1
        with A.en(M=marco_pared((-s * .243, .05, .345), (-s, 0, 0))): A.losa(redondear([(-.20, -.040), (.17, -.040), (.20, .0), (.14, .040), (-.20, .046)], .022, 3), 0, .018, DURO); A.losa(sRR(.090, .020, .008, 2), .018, .027, "plastico_negro"); A.cil((s * .12, .004, .018), (s * .12, .004, .034), .024, "plastico_negro", 16)
        A.tubo([(-.14, .335, .262), (-.14, .372, .262), (.14, .372, .262), (.14, .335, .262)], .008, "acero_oscuro", 6, .02)
def banqueta(A, m1=CUERO, m2=TAPIZ):
    """Asiento de atras de tres plazas: almohadon corrido, respaldo con dos plazas marcadas y tres apoyacabezas."""
    X = V3(1, 0, 0); cur = lambda t, *q: np.interp(t, *zip(*q))
    def pieza(P, W, per, fx, cos, pu, mat_, dorso):
        P = curva(P, .01); s = np.linspace(0, 1, len(P)); Tg = _nn(np.gradient(P, axis=0)); G = []
        for t in sorted({*fx, *(c + d for c in cos for d in (-.012, 0, .012))}):
            c = V3(0, np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])); n = _n(V3(0, np.interp(t, s, Tg[:, 1]), -np.interp(t, s, Tg[:, 0]))); w = W(t); e, h = per(t); hun = .0045 if any(abs(t - q) < 1e-9 for q in cos) else 0; S = []
            for u in pu:
                a = abs(u) * .64; plz = math.exp(-((a - .335) / .13) ** 2); z = e - h * plz - e * 1.1 * (max(0, abs(u) - .94) / .06) ** 2; z -= .005 if min(abs(a - q) for q in (.150, .520)) < .0012 else 0; z -= hun if .152 < a < .518 else 0; S.append(c + X * (w * u) + n * z)
            G.append(S)
        A.loft(np.array(G)[:, ::-1], m1, cerrado=False, liso=62, bd=.02, mats=lambda i, j: mat_(abs(pu[::-1][j] + pu[::-1][j + 1]) * .32)); return np.array(G)
    pu = sorted({x * f / .64 for x in (0, .145, .150, .155, .24, .335, .43, .515, .520, .525, .60, .625, .64) for f in (1, -1)}); mt = lambda a: m2 if .152 < a < .518 else m1
    pieza([(-.515, .205), (-.510, .33), (-.530, .405), (-.60, .425), (-.75, .405), (-.90, .385), (-1.02, .385)], lambda t: cur(t, (0, .655), (1, .640)), lambda t: (cur(t, (0, .02), (.25, .04), (1, .045)), cur(t, (0, 0), (.3, .008), (.7, .026), (1, .028))), (0, .12, .22, .32, .60, .86, 1), (.48, .72), pu, mt, DURO)
    esp = pieza([(-.945, .395), (-.985, .52), (-1.045, .69), (-1.105, .855), (-1.150, .955), (-1.185, .985), (-1.225, .985)], lambda t: cur(t, (0, .625), (.6, .620), (1, .585)), lambda t: (cur(t, (0, .06), (.75, .05), (1, .012)), cur(t, (0, .028), (.5, .030), (.85, .006), (1, 0))), (0, .14, .41, .61, .80, .88, .94, 1), (.30, .52, .70), pu, mt, DURO)
    for x, w, h in ((-.335, .115, .085), (.335, .115, .085), (0, .10, .060)):   # apoyacabezas
        c0, d = V3(x, -1.196, .985 + h), _n(V3(0, -.22, .97)); f = np.cross(X, d); sec = lambda q, k, e: [c0 + d * q + X * (k * math.copysign(abs(math.cos(a)) ** .6, math.cos(a))) - f * (e * math.copysign(abs(math.sin(a)) ** .8, math.sin(a))) for a in np.arange(14) * TAU / 14]
        L = [sec(-h, w * .80, .020), sec(-h * .8, w * .96, .036), sec(0, w, .044), sec(h * .6, w * .95, .036), sec(h, w * .72, .014)]; A.loft(np.array(L), m1, liso=70, bd=0); A.poli3(L[-1], m1); A.poli3(L[0][::-1], m1)
    # hebillas entre almohadon y respaldo
    for x, r in ((-.17, 8), (-.05, -6), (.17, -8)):
        with A.en(t=(x, -.935, .455), rx=-20, ry=r): A.bloque((0, 0, 0), (.028, .016, .055), "plastico_negro", ch=.003); A.bloque((0, .002, .0285), (.019, .010, .005), "plastico_rojo")
    return esp
def cinto(A, P, ancho=.047, m="tela_gris", n=(1, 0, 0), esp=.0018):
    """Cinta de cinturon de seguridad: P puntos, n hacia donde mira la cara."""
    P = np.asarray(P, float); T = _nn(np.gradient(P, axis=0)); N = np.broadcast_to(np.asarray(n, float), P.shape); L = _nn(np.cross(T, N)); N = np.cross(L, T); A.loft(np.stack([P + L * a + N * b for a, b in ((-ancho / 2, 0), (ancho / 2, 0), (ancho / 2, esp), (-ancho / 2, esp))], 1), m, liso=30, tapas=(True, True), bd=0)
def consola(A):
    """Consola central: del tablero al apoyabrazos, con palanca de cambios, freno de mano, posavasos y climatizador."""
    X = lambda y, w, zb, zt, r=.018, k=0: [V3(-w, y, zb), V3(-w - .004, y, zt - r - .02), V3(-w + r * .25, y, zt - r * .3), V3(-w + r, y, zt), V3(0, y, zt + k), V3(w - r, y, zt), V3(w - r * .25, y, zt - r * .3), V3(w + .004, y, zt - r - .02), V3(w, y, zb)]
    G = [X(y, w, .20, z, .018, k) for y, w, z, k in ((.70, .112, .640, 0), (.655, .110, .610, 0), (.600, .106, .555, 0), (.545, .102, .522, 0), (.47, .099, .506, 0), (.30, .096, .500, 0), (.090, .094, .500, 0), (.056, .094, .5015, 0), (-.345, .092, .500, 0))]; A.loft(np.array(G), DURO, cerrado=False, liso=45, bd=.02); A.poli3([(-.092, -.345, .20), (.092, -.345, .20), (.096, -.345, .462), (.088, -.345, .4946), (.074, -.345, .50), (-.074, -.345, .50), (-.088, -.345, .4946), (-.096, -.345, .462)], DURO)
    # placa negra brillante de la palanca con marco de aluminio
    pl = lambda e, y0, y1, z: [(-.074 + e, y0 + e), (.074 - e, y0 + e), (.074 - e, y1 - e), (-.074 + e, y1 - e)]
    A.losa(redondear(pl(-.004, .10, .485, 0), .014, 4), .4985, .5030, "aluminio_cepillado", tapas="+"); A.losa(redondear(pl(0, .10, .485, 0), .012, 4), .5030, .5046, NEGRO, tapas="+")
    # fuelle de cuero, vastago y pomo
    y0 = .385; f = lambda r, z, e, dy: [(r * math.copysign(abs(math.cos(a)) ** e, math.cos(a)), y0 + dy + r * 1.12 * math.copysign(abs(math.sin(a)) ** e, math.sin(a)), z) for a in np.arange(20) * TAU / 20]
    A.loft(np.array([f(.056, .5046, .5, 0), f(.056, .5085, .5, 0), f(.050, .5100, .5, 0)]), "aluminio_cepillado", liso=30, bd=0); L = [f(.050, .5095, .5, 0), f(.047, .522, .55, 0), f(.040, .5255, .6, -.001), f(.0395, .5355, .65, -.002), f(.0315, .5405, .7, -.003), f(.0305, .5500, .8, -.004), f(.0215, .5570, .9, -.005), f(.0165, .5700, 1, -.006), f(.0125, .5830, 1, -.007)]; A.loft(np.array(L), CUERO, liso=75, bd=0)
    A.cil((0, y0 - .007, .575), (0, y0 - .014, .625), .0075, "cromado", 12); f2 = lambda r, z, dy: [(r * math.cos(a), y0 - .014 + dy + r * 1.12 * math.sin(a), z) for a in np.arange(18) * TAU / 18]; L = [f2(.0110, .612, 0), f2(.0135, .618, 0), f2(.0165, .634, -.001), f2(.0232, .656, -.002), f2(.0252, .676, -.003), f2(.0225, .692, -.003), f2(.0165, .699, -.003)]; A.loft(np.array(L), CUERO, liso=70, bd=0, mats=lambda i, j: "aluminio_cepillado" if i == 0 else CUERO); A.poli3(L[-1], NEGRO)
    c = V3(0, y0 - .017, .6993)
    for x, t in ((-.0085, "1"), (0, "3"), (.0085, "5")): planas(A, t, c + V3(x, .0095, 0), (0, 0, 1), .0040, "esmalte_blanco", arriba=(0, 1, 0))
    for x, t in ((-.0085, "2"), (0, "4"), (.0085, "R")): planas(A, t, c + V3(x, -.0095, 0), (0, 0, 1), .0040, "esmalte_blanco", arriba=(0, 1, 0))
    for x in (-.0085, 0, .0085): A.bloque(c + V3(x, 0, .0004), (.0007, .011, .0003), "esmalte_blanco")
    A.bloque(c + V3(0, 0, .0004), (.017, .0007, .0003), "esmalte_blanco")
    # posavasos y botones
    for y in (.245, .160): A.torno([(.0405, .0046), (.0400, .0062), (.0375, .0062), (.0365, .0040), (.0350, -.055), (0, -.057)], ["aluminio_cepillado"] * 3 + ["plastico_negro"] * 2, 22, c=(0, y, .5), bd=0)
    for i, x in enumerate((-.062, .062)):
        for k in range(3): A.bloque((x, .335 - .030 * k, .5058), (.016, .022, .0036), "plastico_negro", ch=.0012); A.bloque((x, .335 - .030 * k, .5078), (.0065, .0012, .0004), "esmalte_blanco" if (i, k) != (0, 0) else "led_ambar")
    # freno de mano
    a, b = V3(.050, .075, .505), V3(.050, -.115, .572); A.bloque((.050, .062, .5045), (.036, .07, .010), "goma", ch=.004); d = _n(b - a); u = np.cross(V3(1, 0, 0), d); A.loft(np.array([[p + V3(1, 0, 0) * (r * k * math.cos(t)) + u * (r * math.sin(t)) for t in np.arange(12) * TAU / 12] for p, r, k in ((a, .010, .8), (a + d * .045, .012, .85), (a + d * .070, .0165, .85), (b - d * .03, .0175, .85), (b, .0145, .85))])[:, ::-1], CUERO, liso=60, tapas=(True, True), bd=0); A.cil(b, b + d * .010, .0085, "cromado", 14)
    # apoyabrazos
    A.loft(np.array([[V3(x * k, y, z) for x, z in ((.070, zb), (.074, zt - .014), (.066, zt - .003), (.040, zt), (-.040, zt), (-.066, zt - .003), (-.074, zt - .014), (-.070, zb))] for y, k, zb, zt in ((.020, .92, .512, .545), (.012, 1, .508, .566), (-.05, 1, .508, .576), (-.28, 1, .508, .578), (-.335, 1, .508, .570), (-.345, .92, .512, .548))]), CUERO, liso=62, tapas=(True, True), bd=.02)
    # climatizador en el frente del tablero: placa, dos perillas y botones
    with A.en(M=marco_pared((0, .6005, .735), (0, -1, .28))):
        A.losa(sRR(.250, .082, .010, 3), -.03, .0035, "plastico_negro", tapas="+"); A.losa(sRR(.244, .076, .008, 3), .0035, .0045, NEGRO, tapas="+")
        for x in (-.088, .088): A.torno([(.0235, .004), (.0230, .0065), (.0200, .0072), (.0190, .0200), (.0175, .0215), (0, .0215)], ["cromado", "cromado", "plastico_negro", "plastico_negro", "aluminio_cepillado"], 20, c=(x, 0, 0), bd=0); A.bloque((x, .0165, .0218), (.0016, .007, .0006), "esmalte_blanco")
        for i in range(6): x = -.046 + .0184 * i; A.bloque((x, -.020, .0056), (.0155, .015, .0024), "plastico_negro"); A.bloque((x, -.020, .0070), (.0065, .0014, .0004), "esmalte_blanco" if i != 4 else "led_ambar")
        A._poli([(-.052, -.004), (.052, -.004), (.052, .028), (-.052, .028)], .0050, 1, "plastico_negro")
    n = _n(V3(0, -1, .28)); u = _n(V3(0, .28, 1)); q = V3(0, .6005, .735) + n * .0054; planas(A, "21.5", q + V3(-.028, 0, 0) + u * .012, n, .0135, "pantalla", arriba=u); planas(A, "21.5", q + V3(.028, 0, 0) + u * .012, n, .0135, "pantalla", arriba=u)

# ----------------------------------------------------------------- tapizados
def forro_puerta(A, S, D, tras):
    """Tapizado interior de una puerta derecha (coordenadas del auto): bolsillo, pano de tela, apoyabrazos, moldura, manija, parlante y botones."""
    K = correr(borde_w(D), .0195); vb = S.fila(6) - .001; ym = (-.62 if tras else .2); T = [(.28, .064, 0, 0), (.335, .066, 0, 0), (.347, .068, .026, 0), (.40, .068, .034, 0), (.462, .068, .036, 0), (.478, .068, .032, 0), (.486, .068, .006, 0), (.500, .067, 0, 0), (.575, .066, 0, 0), (.640, .068, 0, .002), (.660, .070, 0, .036), (.674, .070, 0, .056), (.704, .070, 0, .060), (.716, .070, 0, .052), (.728, .069, 0, .010), (.745, .068, 0, 0), (.803, .066, 0, 0), (.823, .065, 0, 0), (.885, .063, 0, 0), (.925, .058, 0, 0)]
    tv = np.array([S.lat([(ym, q[0])])[0, 1] for q in T] + [vb - .012, vb]); B_ = np.array([q[1:] for q in T] + [(.051, 0, 0), (.041, 0, 0)]); tv[0] = min(tv[0], K[:, 1].min() - .01)
    ma = (lambda y: paso(-.45, -.52, y) * paso(-1.08, -1.0, y)) if tras else (lambda y: paso(.62, .50, y) * paso(-.30, -.24, y)); mp = (lambda y: paso(-.46, -.50, y) * paso(-.86, -.80, y)) if tras else (lambda y: paso(.64, .58, y) * paso(-.16, -.08, y))
    def f0(w): P, _ = S(w); d = np.stack([np.interp(w[:, 1], tv, B_[:, k]) for k in range(3)], 1); P[:, 0] -= d[:, 0] + d[:, 1] * mp(P[:, 1]) + d[:, 2] * ma(P[:, 1]); return P
    def f(w): h = 2e-3; w = np.asarray(w, float).reshape(-1, 2); n = np.cross(f0(w + (h, 0)) - f0(w - (h, 0)), f0(w + (0, h)) - f0(w - (0, h))); n = _nn(n); return f0(w), n * -np.sign(n[:, :1])
    u = np.linspace(K[:, 0].min() - .01, K[:, 0].max() + .01, max(6, math.ceil(np.ptp(K[:, 0]) / .125))); W = np.stack(np.meshgrid(u, tv, indexing="ij"), -1); p, n = f(W.reshape(-1, 2)); M = rejilla(p.reshape(*W.shape[:2], 3), n.reshape(*W.shape[:2], 3), W); M, _ = recortar(M, K, f, .010); q, c = cantear(M, 0, .004, .030); A.malla(c, DURO, 0); L = lambda z: float(np.interp(z, [q[0] for q in T], tv[:len(T)]))
    for a, b, m in ((-1, L(.500), DURO), (L(.500), L(.640), TAPIZ), (L(.640), L(.728), CUERO), (L(.728), L(.803), TAPIZ), (L(.803), L(.823), "acero_oscuro"), (L(.823), 9, DURO)): A.malla(parte(q, lambda u, v: (v > a) & (v < b)), m, 0)
    P = lambda y, z: f(S.lat([(y, z)]))[0][0]; y0 = -.50 if tras else .455
    # manija de abrir, botones de los vidrios, tirador y parlante
    p = P(y0, .772)
    with A.en(M=marco_pared(p, (-1, 0, .02))): A.losa(sRR(.118, .040, .016, 4), -.004, .0022, "cromado", tapas="+"); A.losa(sRR(.110, .032, .013, 4), .0022, .0030, NEGRO, tapas="+"); A.loft(np.array([[(x, h, z), (x, h * .4, z + .004), (x, -h * .4, z + .004), (x, -h, z)] for x, h, z in ((-.046, .009, .003), (-.030, .0095, .009), (.015, .0095, .011), (.040, .008, .010))])[:, ::-1], "cromado", liso=60, tapas=(True, True), bd=0)
    nb = 1 if tras else 4; yb = y0 - .115; p = P(yb, .714); A.bloque(p + (.004, 0, .0035), (.046, .115 if nb > 1 else .055, .006), NEGRO, ch=.0015)
    for i in range(nb): A.bloque(p + ((.011 if i % 2 else -.006) if nb > 1 else .004, (.018 if i < 2 else -.022) if nb > 1 else 0, .0085), (.0135, .026, .0055), "plastico_negro", ch=.0012)
    if not tras: A.bloque(p + (.004, .046, .0080), (.022, .014, .004), "plastico_negro", ch=.001)
    c = P(-.575 if tras else .585, .415 if tras else .425); r = .056 if tras else .072
    with A.en(M=marco_pared(c + (.004, 0, 0), (-1, 0, .03))): A.torno([(r * 1.10, -.012), (r * 1.10, .003), (r * 1.02, .006), (r * .96, .002), (r * .66, .0055), (r * .62, .0025), (r * .34, .0070), (0, .0060)], "plastico_negro", 18, arista=20, bd=0)
def forros_auto(A, S, R, casa, G1, G2):
    """Todo lo que cierra la cabina por adentro: parantes, largueros del techo, techo, zocalos, piso, bandeja. G1, G2: ultimo anillo del marco de cada puerta derecha."""
    e = .046; K1, K2 = correr(borde_w(R["puerta_d"]), .0275), correr(borde_w(R["puerta_Td"]), .0275); I = lambda w, d: (lambda q: q[0] - q[1] * d)(S(w)); vm = S.v[-1]; u8 = lambda y: np.interp(y, S.P[::-1, -1, 1], S.u[::-1])
    def arriba(K, y):   # punto de la parte de arriba del contorno de la puerta en ese y
        P = S(K)[0]; q = P[:, 2] > .955; o = np.argsort(P[q, 1]); return np.interp(y, P[q, 1][o], K[q, 0][o]), np.interp(y, P[q, 1][o], K[q, 1][o])
    Y = [.90, .86, .80, .74, .68, .60, .50, .40, .30, .20, .08, -.05, -.18, -.296, -.33, -.364, -.48, -.62, -.76, -.88, -.98, -1.06, -1.12, -1.150, -1.166, -1.19, -1.28, -1.40, -1.52, -1.64]
    def largo(y):
        e = .046 - .017 * paso(.10, .32, y); q8 = np.array([[u8(y), vm]]); P8 = S(q8)[0][0]; n8 = casa([[P8[0], P8[1]]])[1][0]; U = P8 - n8 * e; Uo = P8 - n8 * .010
        if y > .725: zb = .935 if y > .8 else .945; w = S.lat([(y, zb)])
        elif y > -.31: w = np.array([arriba(K1, y)])
        elif y > -.35: a, b = arriba(K1, -.300), arriba(K2, -.360); t = (y + .30) / -.06; w = np.array([[a[0] * (1 - t) + b[0] * t, a[1] * (1 - t) + b[1] * t]])
        elif y > -1.167: w = np.array([arriba(K2, y)])
        else: w = S.lat([(y, .985)])
        a = I(w, e)[0]; o = I(w, .016)[0]; m = (a + U) / 2; h = _n(V3(-1, 0, -.75)); return [o, a, a * .8 + U * .2 + h * .009, m + h * .013, a * .2 + U * .8 + h * .009, U, Uo]
    G = np.array([largo(y) for y in Y])
    for f in espejar(A): A.loft(G, FORRO, cerrado=False, liso=50, bd=0)
    # techo tapizado
    xr = lambda y: np.interp(y, S.P[::-1, -1, 1], S.P[::-1, -1, 0]); s = np.array([0, .25, .5, .72, .88, 1.0]); s = np.concatenate([-s[:0:-1], s]); T = np.linspace(0, 1, 9); fil = []
    for t in T: x = s * (xr(.195) * (1 - t) + xr(-.985) * t); y = (.236 - .055 / .547 ** 2 * x * x) * (1 - t) + (-1.004 + .03 / .53 ** 2 * x * x) * t; x = s * xr(y); p, n = casa(np.stack([np.abs(x), y], 1)); p[:, 0] = x; n[:, 0] *= np.sign(x); fil.append((p, n))
    def bor(k, d, dy): P = fil[k][0]; p, n = casa(np.stack([np.abs(P[:, 0]), P[:, 1] + dy], 1)); return p * (0, 1, 1) - n * d * (np.sign(P[:, :1]) * (1, 0, 0) + (0, 1, 1)) + P * (1, 0, 0)
    G = np.stack([bor(0, .0105, .068), bor(0, e - .008, .012), *[p - n * e for p, n in fil], bor(-1, e - .008, -.010), bor(-1, .0105, -.046)]); A.loft(G[:, ::-1], FORRO, cerrado=False, liso=50, bd=0)
    ztec = lambda x, y: float(casa([[abs(x), y]])[0][0, 2]) - e
    # parante del medio: arriba tela, abajo plastico, con el pasacinta
    e1 = G1[(G1[:, 1] < -.25) & (G1[:, 2] > .31) & (G1[:, 2] < 1.30)]; e2 = G2[(G2[:, 1] > -.46) & (G2[:, 2] > .31) & (G2[:, 2] < 1.30)]; en_z = lambda E, z: (lambda o: V3(np.interp(z, E[o, 2], E[o, 0]), np.interp(z, E[o, 2], E[o, 1]), z))(np.argsort(E[:, 2])); med = {}
    for zz, m in (((.297, .40, .55, .70, .85, .93, .985), DURO), ((.985, 1.05, 1.12, 1.20, 1.27, 1.32), FORRO)):
        L = []
        for z in zz: a, b = en_z(e1, z), en_z(e2, z); h = _n(V3(-1, 0, -.42 * paso(.9, 1.0, z))); med[z] = (a + b) / 2 + h * .030; L.append([a - h * .012 + V3(0, .001, 0), a + h * .010 + V3(0, .001, 0), a + h * .022 - V3(0, .010, 0), (a + b) / 2 + h * .030, b + h * .022 + V3(0, .010, 0), b + h * .010 - V3(0, .001, 0), b - h * .012 - V3(0, .001, 0)])
        for f in espejar(A): A.loft(np.array(L)[::-1], m, cerrado=False, liso=55, bd=0, tapas=(False, False))
    for f in espejar(A):
        c = med[1.12] + V3(-.002, 0, .02)
        with A.en(M=marco_pared(c, (-1, 0, -.42))): A.losa(sRR(.052, .070, .010, 3), 0, .008, "plastico_negro", tapas="+"); A.losa(sRR(.056, .012, .005, 3), .008, .017, "cromado", tapas="+")
        cinto(A, [c + V3(-.016, 0, -.004), c + V3(-.018, .004, -.05), V3(.742, -.330, .80), V3(.735, -.325, .50), V3(.730, -.320, .325)], n=(-1, 0, -.1)); A.bloque((.728, -.320, .318), (.02, .06, .035), "plastico_negro", ch=.004); A.bloque(c + V3(-.030, .010, -.26), (.012, .055, .034), "cromado"); A.bloque(c + V3(-.031, .010, -.232), (.016, .058, .030), "plastico_negro", ch=.003)
        # zocalo con chapa de aluminio, parante de la bisagra y costado de los pies
        L = [[(x0 + .010, y, .285), (x0, y, .297), (x0 - .010, y, .307), (x0 - .060, y, .306), (x0 - .082, y, .294), (.690, y, .200)] for y, x0 in ((.752, .787), (.40, .784), (-.33, .784), (-.60, .785), (-.93, .788))]; A.loft(np.array(L)[:, ::-1], DURO, cerrado=False, liso=50, bd=0); A.losa(redondear([(.732, -.15), (.768, -.15), (.768, .58), (.732, .58)], .006, 2), .305, .3085, "aluminio_cepillado", tapas="+")
        fr = G1[(G1[:, 1] > .60) & (G1[:, 2] > .31) & (G1[:, 2] < .945)]; L = []
        for z in (.297, .45, .62, .80, .90, .945): a = en_z(fr, z); L.append([a + V3(.012, .001, 0), a + V3(-.008, .001, 0), a + V3(-.018, .012, 0), V3(.742, .800, z), V3(.730, 1.02, z)])
        A.loft(np.array(L), DURO, cerrado=False, liso=50, bd=0); A.cuad((.690, .752, .20), (.690, 1.02, .20), (.732, 1.02, .30), (.742, .79, .30), DURO, n=(-1, 0, .2))
        # costado de la butaca trasera
        tr = G2[(G2[:, 1] < -.80) & (G2[:, 2] > .31) & (G2[:, 2] < .99)]; L = []
        for z in (.297, .40, .52, .64, .76, .88, .985): a = en_z(tr, z); L.append([a + V3(.012, -.001, 0), a + V3(-.008, -.001, 0), a + V3(-.020, -.012, 0), V3(.700, min(a[1] - .05, -.95), z), V3(.600, min(a[1] - .10, -1.05), z)])
        A.loft(np.array(L)[::-1], DURO, cerrado=False, liso=50, bd=0)
        # piso alfombrado con tunel y cubrealfombras
        L = [[(.695, y, max(.30, z)), (.690, y, z), (.40, y, z - .004), (.150, y, z), (.128, y, max(.22, z)), (.112, y, max(.36, z)), (0, y, max(.375, z))] for y, z in ((1.02, .62), (.985, .42), (.80, .205), (.74, .200), (.20, .198), (-.50, .198), (-.52, .30))]; A.loft(np.array(L), "alfombra", cerrado=False, liso=40, bd=0)
        for y0, y1 in ((.18, .74), (-.47, -.16)): q = [(.40 + x, (y0 + y1) / 2 + y) for x, y in sRR(.44, y1 - y0, .05, 4)]; A.losa(q, .196, .2045, "goma", tapas="+"); q = [(.40 + x, (y0 + y1) / 2 + y) for x, y in sRR(.42, y1 - y0 - .02, .042, 4)]; A.losa(q, .2045, .2062, "alfombra", tapas="+")
    # bandeja trasera, parlantes y cierre contra la luneta
    X = np.linspace(-.64, .64, 9); yb = -1.735 + .075 / .59 ** 2 * X * X; zb = casa(np.stack([np.abs(X), np.maximum(yb, -1.74)], 1))[0][:, 2]; G = np.stack([np.stack([X, 0 * X - 1.205, 0 * X + .950], 1), np.stack([X, 0 * X - 1.212, 0 * X + .972], 1), np.stack([X, 0 * X - 1.45, 0 * X + .980], 1), np.stack([X, yb + .035, 0 * X + .986], 1), np.stack([X, yb + .006, zb - .012], 1)]); A.loft(G, "alfombra", cerrado=False, liso=40, bd=0); A.bloque((0, -1.640, 1.002), (.300, .060, .034), "plastico_negro", ch=.006); A.bloque((0, -1.6695, 1.003), (.270, .004, .017), "plastico_rojo")
    for x in (-.40, .40): A.torno([(.085, 0), (.083, .006), (.076, .007), (.070, .004), (.050, .006), (.048, .004), (.026, .0065), (.024, .0045), (0, .007)], "plastico_negro", 18, c=(x, -1.44, .980), bd=0)
    return ztec
def cielo_auto(A, casa, ztec):
    """Lo que cuelga del techo: espejo, parasoles, luz de cabina, manijas."""
    # espejo retrovisor con su pie pegado al vidrio
    p, n = casa([[0, .355]]); p, n = p[0], n[0]; c = V3(0, .285, 1.302); A.torno([(.020, -.004), (.019, .006), (.010, .016), (0, .017)], "plastico_negro", 16, c=p - n * .008, eje=-n, bd=0); A.barra(p - n * .020, c + V3(0, .012, .010), .0068, "plastico_negro", 8)
    e = _n(OJO - c); e = _n(e + _n(V3(0, -1, .10))); F = marco_pared(c, e)
    with A.en(M=F):
        o = lambda k, z: [(q[0] * k, q[1] * (1 - (1 - k) * 2.2), z) for q in sRR(.238, .062, .024, 4)]; L = [o(.80, .024 - .045), o(.94, .034 - .045), o(1, .046 - .045), o(1, .0500 - .045), o(.985, .0515 - .045), o(.975, .0505 - .045)]; A.loft(np.array(L), "plastico_negro", liso=60, bd=0); A.poli3(np.array(L[0])[::-1], "plastico_negro"); A.poli3(np.array(L[-1]), "espejo")
    # parasoles
    for x in (-.375, .375):
        with A.en(t=(x, .118, ztec(x, .118) - .012), rx=-9.5, ry=-6 * np.sign(x) * -1):
            q = sRR(.40, .150, .030, 4); A.loft(np.array([[(a * k, b * k2, z) for a, b in q] for k, k2, z in ((.985, .96, -.009), (1, 1, -.004), (1, 1, .004), (.985, .96, .009))]), FORRO, liso=60, tapas=(True, True), bd=0); A.bloque((-.05, -.01, -.0095), (.10, .055, .003), "plastico_gris", ch=.001)
        A.barra((x - np.sign(x) * .205, .185, ztec(x, .185) - .006), (x + np.sign(x) * .195, .185, ztec(x, .185) - .012), .0045, "plastico_gris", 6)
    # luz de cabina y lentes
    z = ztec(0, .10); A.loft(np.array([[(x * k, .10 + y * k, z + h) for x, y in sRR(.215, .105, .022, 4)] for k, h in ((1, .010), (1, -.006), (.95, -.012), (.90, -.013))])[::-1], "plastico_gris", liso=50, bd=0, tapas=(True, False)); [A.losa([(x + a, .098 + b) for a, b in sRR(.072, .058, .010, 3)], z - .0155, z - .012, "vidrio_lechoso", tapas="-") for x in (-.052, .052)]; [A.bloque((x, .098, z - .0145), (.013, .034, .004), "plastico_negro") for x in (-.008, .008)]
    z = ztec(0, -.62); A.losa([(a, -.62 + b) for a, b in sRR(.150, .070, .016, 4)], z - .010, z + .01, "vidrio_lechoso", tapas="-")
    # manijas de agarre
    for x, y in ((.575, .02), (.572, -.72), (-.572, -.72)): z = ztec(abs(x) - .06, y) - .030; s = np.sign(x); A.tubo([(x + s * .008, y + .085, z - .002), (x - s * .020, y + .070, z - .026), (x - s * .024, y, z - .034), (x - s * .020, y - .070, z - .026), (x + s * .008, y - .085, z - .002)], .0078, FORRO, 6, .02)

# ================================================================= AUTO: lo que esta debajo de la chapa
def bajo_tapa(A, M, prof=.020, m=PINT):
    """Canaleta alrededor del hueco de una tapa (capo o baul) con su burlete. Devuelve el ultimo anillo."""
    P, N = contorno3(M); i = aliviar(P, .0018, .26); P, N = P[i], N[i]; d = -N; G = np.stack([anillos(P, d, [(a, 0)])[0] + d * q for a, q in ((-.0022, .011), (-.0022, prof), (.024, prof + .004), (.028, prof + .030))]); A.loft(G, m, liso=40, bd=.04); q = anillos(P, d, [(.016, 0)])[0] + d * (prof - .003); r = .0055; cordon(A, q, [(r * math.cos(t), r * math.sin(t)) for t in np.arange(4) * TAU / 4], "goma", d, cerrado=True, liso=95); return G[-1]
def vano_motor(A, R):
    """Motor a la vista cuando se abre el capo: delantales, torretas, tapa del motor, bateria, depositos y radiador."""
    G = bajo_tapa(A, R["capo"]); G = G[aliviar(G, .004, .20)]; c = V3(0, 1.52, 0); L = [G, G - V3(0, 0, .06), np.stack([G[:, 0] * .94, c[1] + (G[:, 1] - c[1]) * .96, 0 * G[:, 0] + .50], 1), np.stack([G[:, 0] * .90, c[1] + (G[:, 1] - c[1]) * .93, 0 * G[:, 0] + .28], 1)]; A.loft(np.array(L), "pintura_negra", liso=40, bd=.05); A.poli3(np.array(L[-1]), "plastico_negro")
    for f in espejar(A): A.torno([(.105, -.10), (.100, .020), (.085, .032), (.055, .034), (.050, .026), (.022, .026), (.020, .040), (0, .042)], ["pintura_negra"] * 4 + ["acero_oscuro"] * 3, 18, c=(.545, 1.34, .775), bd=.08); A.viga((.43, 1.98, .48), (.43, 1.12, .52), .07, .10, "pintura_negra")
    # tapa del motor con nervios y tapon de aceite
    q = [(.02 + x, 1.50 + y) for x, y in sRR(.58, .44, .05, 4)]; o = lambda k, z: [(.02 + (x - .02) * k, 1.50 + (y - 1.50) * k, z) for x, y in q]; A.loft(np.array([o(1.02, .60), o(1.02, .735), o(.98, .752), o(.93, .757)]), "plastico_negro", liso=45, tapas=(False, True), bd=.1); A.losa([(.02 + x, 1.50 + y) for x, y in sRR(.30, .20, .02, 3)], .757, .764, "aluminio_negro", tapas="+")
    for k in (-3, -2, 2, 3): A.bloque((.02 + .075 * k, 1.50, .760), (.018, .34, .012), "plastico_negro", ch=.004)
    planas(A, "ZORZAL 1.8", (.02, 1.52, .7645), (0, 0, 1), .034, "aluminio_cepillado", arriba=(0, -1, 0)); planas(A, "16V", (.02, 1.46, .7645), (0, 0, 1), .026, "pintura_roja", arriba=(0, -1, 0)); A.torno([(.030, 0), (.030, .016), (.024, .020), (.010, .020), (.009, .028), (0, .028)], "plastico_amarillo", 18, c=(.20, 1.63, .755), bd=.05)
    # bateria, caja de fusibles, filtro de aire con su manguera, depositos
    A.bloque((-.44, 1.76, .60), (.17, .24, .19), "plastico_negro", ch=.006); A.bloque((-.44, 1.76, .702), (.172, .242, .018), "plastico_gris", ch=.004); [A.cil((-.40, 1.68 + d, .71), (-.40, 1.68 + d, .735), .010, m, 10) for d, m in ((0, "plastico_rojo"), (.16, "aluminio_negro"))]; A.tubo([(-.40, 1.68, .735), (-.36, 1.60, .74), (-.25, 1.55, .70)], .007, "plastico_rojo", 6, .04); A.bloque((-.47, 1.56, .64), (.13, .12, .14), "plastico_negro", ch=.008)
    A.bloque((.44, 1.80, .62), (.22, .22, .16), "plastico_negro", ch=.014); A.tubo([(.40, 1.70, .66), (.34, 1.58, .72), (.36, 1.42, .70), (.26, 1.36, .66)], .036, "goma", 12, .06, seg=3); A.torno([(.060, -.10), (.062, .02), (.050, .045), (.022, .052), (.022, .070), (0, .072)], ["plastico_blanco"] * 3 + ["plastico_azul"] * 2, 20, c=(.50, 1.60, .70), bd=.03); A.torno([(.045, -.08), (.045, .02), (.024, .035), (.024, .052), (0, .054)], ["plastico_blanco"] * 2 + ["plastico_negro"] * 2, 16, c=(-.36, 1.115, .80), bd=.03)
    A.torno([(.115, 0), (.115, .05), (.09, .08), (.03, .085)], "pintura_negra", 24, c=(-.38, 1.09, .70), eje=(0, 1, 0), bd=.05); A.bloque((.02, 2.0, .55), (.74, .045, .32), "aluminio_negro", ch=.006); A.bloque((.02, 1.985, .722), (.78, .07, .022), "plastico_negro", ch=.005); A.tubo([(.25, 1.97, .70), (.22, 1.86, .72), (.10, 1.76, .70)], .019, "goma", 10, .05); A.bloque((.02, 1.45, .45), (.62, .48, .30), "aluminio", ch=.02)
def baulera(A, R):
    """Interior del baul: canaleta, alfombra, pasarruedas y piso."""
    bajo_tapa(A, R["baul"]); z0, z1 = .455, .945; q = lambda k, z: [(x * k, -1.70 + y * k, z) for x, y in sRR(1.04, .74, .05, 3)]; A.loft(np.array([q(.97, z0), q(1, z0 + .02), q(1, .66), q(1, z1)])[:, ::-1], "alfombra", liso=50, bd=0); A.poli3(np.array(q(.97, z0)), "alfombra")
    A.cuad((-.56, -1.30, .952), (.56, -1.30, .952), (.56, -1.76, .962), (-.56, -1.76, .962), "alfombra", n=(0, 0, -1)); A.bloque((0, -2.075, .682), (1.02, .055, .022), "plastico_negro", ch=.005)
    for f in espejar(A): A.loft(np.array([[(.53, -1.34 + r * math.cos(a), .322 + r * math.sin(a)) for a in np.linspace(0, math.pi, 9)] if k == 0 else [(.42, -1.34 + r * .94 * math.cos(a), .322 + r * .94 * math.sin(a)) for a in np.linspace(0, math.pi, 9)] for k, r in ((0, .40), (1, .40))]), "alfombra", cerrado=False, liso=60, bd=0)
def bajos(A, esc):
    """Piso plano, silenciador y caños, brazos y amortiguadores."""
    z = .166; m = "plastico_negro"
    for f in espejar(A):
        for p in ([(0, 2.02), (0, 1.05), (.46, 1.05), (.46, 1.80), (.62, 1.86), (.52, 1.97)], [(0, 1.05), (0, .10), (.79, .10), (.79, .93), (.62, .96), (.46, 1.05)], [(0, .10), (0, -.86), (.62, -.86), (.79, -.93), (.79, .10)], [(0, -.86), (0, -1.55), (.44, -1.55), (.44, -.95), (.62, -.86)]): A._poli(p, z, -1, m)
        for x in (.16, .52): A.viga((x, .90, z - .004), (x, -.84, z - .004), .05, .012, m)
        # suspension: brazo, amortiguador y maza
        for y, xi in ((EJE, .40), (-EJE, .42)):
            A.viga((xi, y + .10, .235), (.655, y, .225), .05, .035, "acero_oscuro"); A.viga((xi, y - .10, .235), (.655, y, .225), .05, .035, "acero_oscuro"); A.cil((.640, y - .02, .25), (.565, y - .02, .66), .026, "acero_oscuro", 8); A.torno([(.052, 0), (.060, .02), (.050, .05), (.060, .08), (.050, .11), (.060, .14), (.050, .17), (.060, .20), (.045, .22)], "pintura_negra", 9, c=(.598, y - .02, .46), eje=_n(V3(-.075, 0, .41)), bd=0); A.cil((.60, y, RR), (.688, y, RR), .055, "acero_oscuro", 14)
        A.tubo([(.20, -1.90, .262), (.33, -1.98, .275), (.415, esc[1] + .16, esc[2]), (.415, esc[1] + .02, esc[2])], .027, "inox_pulido", 8, .05)
    A.loft(np.array([[(x, y, .262 + zz) for x, zz in sRR(.62 * k, .150 * k2, .06, 3)] for y, k, k2 in ((-1.74, .93, .86), (-1.76, 1, 1), (-1.93, 1, 1), (-1.95, .93, .86))]), "inox_usado", liso=50, tapas=(True, True), bd=.1); A.tubo([(0, -1.74, .27), (0, -1.60, .27), (.06, -1.40, .225), (.06, -.90, .215)], .030, "inox_usado", 10, .08); A.viga((-.52, -1.34, .24), (.52, -1.34, .24), .10, .07, "acero_oscuro"); A.poli3([(-.60, -1.55, .30), (.60, -1.55, .30), (.60, -2.05, .34), (-.60, -2.05, .34)][::-1], "plastico_negro")

# ================================================================= AUTO: armado
def cascaras(P):
    """Numero de cascara de cada cara: las que comparten un lado y lo recorren al reves una de la otra (o sea, miran para el mismo lado). P: lista de caras (k, 3)."""
    n = np.array([len(q) for q in P]); X = np.concatenate(P); _, v = np.unique(np.round(X * 2e4).astype(np.int64), axis=0, return_inverse=True); v = v.reshape(-1).astype(np.int64); a0 = np.cumsum(n) - n; c = np.repeat(np.arange(len(P)), n); j = np.arange(len(X)); sig = np.where(j + 1 < a0[c] + n[c], j + 1, a0[c]); K = v.max() + 1; ida, vta = v * K + v[sig], v[sig] * K + v; o = np.argsort(ida); q = np.minimum(np.searchsorted(ida[o], vta), len(o) - 1); ok = (ida[o][q] == vta) & (v != v[sig])
    return connected_components(sparse.coo_matrix((np.ones(ok.sum()), (c[ok], c[o][q][ok])), shape=(len(P),) * 2), directed=False)[1]
def orientar(O, ojos, centro, H, semilla=5):
    """Deja todas las caras mirando hacia donde se las ve (el motor da vuelta la normal de lo que se ve por atras, pero la oclusion y el desgaste no). Tira rayos desde los ojos y desde afuera contra el
    vehiculo armado y en cada cascara gana el lado que mas se ve; en lo que casi no se ve (dentro de una toma, bajo el capo) gana el lado que tiene mas espacio libre adelante."""
    from mathutils.bvhtree import BVHTree
    cu = next(iter(O)); e = {q[0]: V3(*q[1]) for q in O[cu][0].e}; rnd = np.random.default_rng(semilla); D = {}; centro, H = V3(*centro), V3(*H); R = np.linalg.norm(H) * 2.2
    for k, (M, _) in O.items():
        for L in (M.b4, M.b3):
            for i, (P, N, U, m, G) in enumerate(L):   # primero, que el orden de las esquinas y la normal digan lo mismo
                g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) + (np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 0]) if P.shape[1] == 4 else 0); t = (g * N.sum(1)).sum(1) < 0; L[i] = tuple(np.where(t.reshape(-1, *[1] * (q.ndim - 1)), q[:, ::-1], q) for q in (P, N, U)) + (m, np.where(t[:, None], G[:, ::-1], G))
        L = M.b4 + M.b3; q = k[len(cu) + 2:]; P = [f for q_ in L for f in q_[0]]; D[k] = (P, _nn(np.concatenate([q_[1].sum(1) for q_ in L])), np.concatenate([np.array([M.mats[j] != "vidrio" for j in q_[3]]) for q_ in L]), cascaras(P), V3(0, 0, 0) if k == cu else e.get(q, e.get({"rueda": "rueda_Dd", "pinza": "rueda_Dd", "aguja": "aguja_vel"}.get(q), V3(0, 0, 0))))
    I = [(k, i) for k in D if "__luz_" not in k and not k.endswith("disco") for i in np.flatnonzero(D[k][2])]; P = [D[k][0][i] + D[k][4] for k, i in I]; n = np.cumsum([0] + [len(q) for q in P]); B_ = BVHTree.FromPolygons(np.concatenate(P).tolist(), [tuple(range(a, b)) for a, b in zip(n[:-1], n[1:])]); T = {k: np.zeros((D[k][3].max() + 1, 2)) for k in D}
    esf = lambda n: _nn(rnd.normal(size=(n, 3))); a = centro + esf(60000) * R; b = _nn(centro + (rnd.random((60000, 3)) * 2 - 1) * H - a); a, b = np.concatenate([a, *(np.tile(V3(*q), (10000, 1)) for q in ojos)]), np.concatenate([b, esf(10000 * len(ojos))])
    for o, d in zip(a, b):
        h = B_.ray_cast(o.tolist(), d.tolist())[2]
        if h is not None: k, i = I[h]; T[k][D[k][3][i], int(D[k][1][i] @ d > 0)] += 1
    for k, (P, N, op, c, t) in D.items():     # los vidrios no se tocan: ya salen mirando afuera, y de ese lado reflejan
        A_ = np.array([np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) for q in P]); o = np.argsort(c, kind="stable"); z = np.searchsorted(c[o], np.arange(c.max() + 2))
        n, w = T[k].sum(1), T[k].min(1)
        for j in np.flatnonzero((np.bincount(c, op) > 0) & ~((n >= 3) & (w <= n * .2) | (n >= 12) & (w <= n * .42))):
            q = o[z[j]:z[j + 1]]; T[k][j] = 0
            for i in q if len(q) < 9 else rnd.choice(q, 8, False, (A_[q] + 1e-12) / (A_[q] + 1e-12).sum()):
                p = P[i].mean(0) + t; d = esf(12); d *= np.sign(d @ N[i])[:, None]; d = _nn(d + N[i])
                for s in (0, 1):
                    for u in d * (1 - 2 * s): h = B_.ray_cast((p + u * 3e-5).tolist(), u.tolist())[3]; T[k][j, s] += 1.0 if h is None else min(h, 1.0)
        f = (T[k][:, 1] > T[k][:, 0])[c]; i = 0
        for L in (O[k][0].b4, O[k][0].b3):
            for j, (P, N, U, m, G) in enumerate(L): t = f[i:i + len(P)]; i += len(P); L[j] = tuple(np.where(t.reshape(-1, *[1] * (w.ndim - 1)), w[:, ::-1] * g, w) for w, g in ((P, 1), (N, -1), (U, 1))) + (m, np.where(t[:, None], G[:, ::-1], G))
        O[k][0]._jc = None
    return O
def giro(e): return Vector((0, 0, 1)).rotation_difference(Vector([float(x) for x in e]))
def auto_zorzal():
    """Arma el sedan completo. Devuelve {nombre de malla: (Masa, extra de Pieza)} con los enganches ya puestos en el cuerpo."""
    S, capo, casa, baul = superficies(); R = paneles(S, capo, casa, baul); L = {k: Masa() for k in ("luz_baja", "luz_freno", "luz_pos", "luz_marcha", "luz_guino_i", "luz_guino_d")}; A = Masa(); O = {}
    def suelta(nombre, M, p, eje=None, tam=None, **k):   # parte con su bisagra en p
        Q = Masa(); Q.pegar(M, t=-V3(*p)); Q.e += [(e[0], tuple(float(a - b) for a, b in zip(e[1], p)), *e[2:]) for e in M.e if e[0].startswith("patente_")]; O["auto_zorzal__" + nombre] = (Q, k); A.eng(nombre, tuple(p), giro(eje) if eje is not None else None, tam)
    # puertas: la izquierda es la derecha espejada
    PU = []
    for n, k, vid, man, tras, y in (("puerta_", "puerta_d", [VIDRIO_D], (-.105, -.300, .800), False, .742), ("puerta_T", "puerta_Td", [VIDRIO_T, VIDRIO_C], (-.835, -1.020, .822), True, -.385)):
        D, P = puerta(S, R[k], vid, man); forro_puerta(D, S, R[k], tras); PU.append(P); h = V3(.835, y, .60)
        for l, f in (("d", 1), ("i", -1)): Q = Masa(); Q.pegar(D, t=(-f * h[0], -h[1], -h[2]), esc=(f, 1, 1)); O[f"auto_zorzal__{n}{l}"] = (Q, {}); A.eng(n + l, (f * h[0], h[1], h[2]), giro((0, 0, 1)))
    cuerpo_chapa(A, S, R, casa, *PU); G1, G2 = A.anillos
    T = tapa_baul(S, R, L); pilotos(A, T, L, S, R); faro = faros(A, L, S, R); PT = paragolpe_tra(S, R); PD = paragolpe_del(S, R); PB, LU, J = cristales(S, R, casa); A.pegar(J); torpedo_ext(A, S, R, casa, capo); antena(A, casa)
    C_ = Masa()
    for f in espejar(C_): C_.chapa(R["capo"], PINT, luz=.0036, r=.0026, fondo=.016); C_.malla(hundir(R["capo"], .017), PINT, .05, dado=True)
    E = espejo_ext(S, L)
    # cabina
    tablero_auto(A, casa); mandos_auto(A); butaca(A, -.37); butaca(A, .37); banqueta(A); consola(A); zt = forros_auto(A, S, R, casa, G1, G2); L["luz_freno"].cuad((.134, -1.6728, .9955), (-.134, -1.6728, .9955), (-.134, -1.6728, 1.0105), (.134, -1.6728, 1.0105), "led_rojo", n=(0, -1, 0)); cielo_auto(A, casa, zt); vano_motor(A, R); baulera(A, R); esc = S(S.tra([(.415, .318)]))[0][0]; bajos(A, esc)
    # partes sueltas y enganches
    suelta("capo", C_, (0, 1.045, .958), (1, 0, 0)); suelta("baul", T, (0, -1.735, 1.020), (1, 0, 0)); suelta("paragolpe_D", PD, (0, 1.95, .45)); suelta("paragolpe_T", PT, (0, -2.0, .50)); suelta("parabrisas", PB, (0, .65, 1.17)); suelta("luneta", LU, (0, -1.38, 1.22))
    for l, f in (("d", 1), ("i", -1)): p = V3(f * .800, .665, .985); Q = Masa(); Q.pegar(E, t=(-p[0], -p[1], -p[2]), esc=(f, 1, 1)); O["auto_zorzal__espejo_" + l] = (Q, {}); A.eng("espejo_" + l, tuple(p))
    A.eng("volante", tuple(CV), giro(EV)); O["auto_zorzal__volante"] = (volante_auto(), dict(lods=(.29, .1))); O["auto_zorzal__aguja"] = (aguja_reloj(.0440, ER, UR), {}); [A.eng("aguja_" + k, tuple(RELOJ[k][0]), giro(ER)) for k in ("vel", "rpm")]
    O["auto_zorzal__rueda"] = (rueda_auto(), dict(lods=(.29, .1))); O["auto_zorzal__pinza"] = (pinza_auto(), {})
    for n, x, y in (("Di", -.77, EJE), ("Dd", .77, EJE), ("Ti", -.775, -EJE), ("Td", .775, -EJE)): A.eng("rueda_" + n, (x, y, RR), None, RR)
    A.eng("ojo", tuple(OJO)); A.eng("ojo_acomp", (-OJO[0], OJO[1], OJO[2])); tr = S(S.tra([(.64, .885)]))[0][0]
    for l, f in (("i", -1), ("d", 1)): A.eng("faro_" + l, (f * faro[0], faro[1] + .01, faro[2]), giro(_n(V3(0, 1, -.02)))); A.eng("tras_" + l, (f * tr[0], tr[1] - .01, tr[2]), giro((0, -1, 0)))
    A.eng("escape", (esc[0], esc[1] - .03, esc[2]), giro((0, -1, 0)))
    for k, M in L.items(): O["auto_zorzal__" + k] = (M, {})
    return orientar({"auto_zorzal": (A, {}), **O}, [(-.37, -.10, 1.135), (.37, -.10, 1.135), (0, -.75, 1.05), (-.30, .35, 1.05), (.30, .30, .75), (-.35, .35, .62)], (0, 0, .65), (1.0, 2.3, .75))
def piezas_de(O):
    """De Masas a Piezas del paquete."""
    r = []
    for n, (M, k) in O.items():
        if not M.tris(): continue
        r.append(Pieza(n, [M.objeto(n)], enganches=M.e, ao=0, **k))
    return r

# ================================================================= AVION: superficies del fuselaje
# Medio fuselaje (x >= 0) por secciones: centro de la panza, esquina de abajo, costado, esquina de arriba y centro del lomo, a lo largo de y. El capo del motor es otra piel que nace en el parallamas.
FY = [1.00, .86, .66, .46, .20, -.20, -.60, -1.17, -1.60, -1.95, -2.60, -3.40, -4.20, -4.90, -5.34]
FUS = dict(zb=[-.505, -.545, -.580, -.600, -.612, -.615, -.608, -.565, -.500, -.435, -.330, -.215, -.120, -.050, -.010], wb=[.350, .400, .440, .458, .468, .470, .462, .418, .350, .300, .228, .158, .102, .066, .046], xm=[.492, .512, .530, .543, .552, .552, .543, .492, .425, .370, .288, .206, .138, .090, .064], zm=[-.060, -.055, -.050, -.045, -.040, -.035, -.030, -.010, .020, .040, .062, .086, .108, .119, .122], xt=[.430, .446, .464, .476, .482, .482, .474, .424, .345, .280, .196, .138, .092, .058, .040], zt=[.196, .206, .420, .690, .716, .716, .710, .680, .565, .440, .305, .252, .228, .213, .207], zc=[.282, .300, .545, .796, .812, .812, .802, .750, .640, .508, .366, .306, .274, .254, .243])
FIRE, COLA, PROP, ZP = 1.00, -5.34, 2.135, -.050      # parallamas, fin del cono de cola, plano de la helice y altura de su eje
class PielFus(Piel):
    def lat(s, P): """Puntos vistos de costado (y, z)."""; return s.en(P, (1, 2))
    def sup(s, P, alto=True): """Puntos vistos de arriba o de abajo (x, y)."""; m = len(s.v) // 2; return s.en(P, (0, 1), (np.arange(len(s.v)) > m if alto else np.arange(len(s.v)) < m)[None])
def piel_fuselaje():
    from scipy.ndimage import gaussian_filter1d
    y = np.linspace(FIRE, COLA, 442); f = lambda k, s: gaussian_filter1d(PchipInterpolator(FY[::-1], FUS[k][::-1])(y), s, mode="nearest"); zb, wb, xm, zm = f("zb", 7), f("wb", 7), f("xm", 7), f("zm", 7); xt, zt, zc = f("xt", 3), f("zt", 2.2), f("zc", 2.2); q = lambda x, z: np.stack([x, y, z], 1); al = zt - zb
    Q = np.stack([q(0 * y, zb), q(wb, zb + .012 * al), q(xm, zm), q(xt, zt), q(0 * y, zc)], 1); t = np.stack([0 * y, .165 * al, .20 * al, .085 * al + .012, 0 * y], 1); l_ = np.linalg.norm(np.diff(Q, axis=1), axis=2); tl = np.minimum(t[:, 1:-1], np.minimum(l_[:, :-1], l_[:, 1:]) * .47); re = l_.copy(); re[:, 1:] -= tl; re[:, :-1] -= tl; c = re * (.012, .045, .040, 0); c[:, 3] = (zc - zt) * (1 - tl[:, 2] / l_[:, 3]) * .25; c[:, 0] = .003 * al     # panza de cada tramo en proporcion a lo que queda entre empalmes
    P, i0, i1 = secciones(Q, t, c, [10, 14, 22, 10], [0, 12, 12, 10]); P[:, [0, -1], 0] = 0; N = normales(P); N *= np.sign(N[200, 40, 0]); N[:, [0, -1], 0] = 0; N = _nn(N)
    L = np.linalg.norm(np.diff(P, axis=1), axis=2); v = np.concatenate([[0], np.cumsum(np.maximum(np.percentile(L, 70, axis=0), 3e-4))]); S = PielFus(P, N, -y, v); S.i0, S.i1 = i0, i1; return S
def piel_capo(F):
    """Capo del motor: u = angulo alrededor del eje (de la panza al lomo), v = del parallamas al cono de la helice."""
    C0 = F.P[0]; z0 = -.10; a0 = np.arctan2(C0[:, 2] - z0, C0[:, 0]); r0 = np.hypot(C0[:, 0], C0[:, 2] - z0); th = np.linspace(-math.pi / 2, math.pi / 2, 181); R0 = np.interp(th, a0, r0); z1 = -.118; A_, B_ = .405, .325; n = 2.9; R1 = ((np.abs(np.cos(th)) / A_) ** n + (np.abs(np.sin(th)) / B_) ** n) ** (-1 / n)
    pt = lambda y, R, zc: np.stack([R * np.cos(th), np.broadcast_to(y, len(th)), zc + R * np.sin(th)], 1); ra, yr, rr = .192, 1.925, .125; T = np.linspace(0, 1, 27); L = [pt(FIRE + (yr - FIRE) * k, R0 * (1 - k ** 1.5) + R1 * k ** 1.5, z0 * (1 - k) + z1 * k) for k in T]
    for a in np.linspace(0, math.pi / 2, 15)[1:]: L.append(pt(yr + rr * math.sin(a), R1 - rr * .86 * (1 - math.cos(a)), z1))     # trompa redondeada
    for k in np.linspace(0, 1, 13)[1:]: L.append(L[40] * (1 - k) + pt(2.064, np.full(len(th), ra + .010), ZP) * k + V3(0, .010 * k * (1 - k), 0))
    for a in np.linspace(0, math.pi / 2, 6)[1:]: L.append(pt(2.064 - .010 * (1 - math.cos(a)), np.full(len(th), ra + .010 - .010 * math.sin(a)), ZP))
    for k in (.3, .65, 1): L.append(pt(2.054 - .11 * k, np.full(len(th), ra), ZP))
    P = np.stack(L, 1); P[[0, -1], :, 0] = 0; N = normales(P); N *= np.sign(N[90, 5, 0]); N[[0, -1], :, 0] = 0; N = _nn(N); v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[90], axis=0), axis=1))]); S = Piel(P, N, (th + math.pi / 2) * .42, v); S.tr = [0, 26, 40, 52, 57, 60]; return S
def filo_plano(S, y0, z0, k, y1, h=.03):
    """Corte de la piel del lomo hacia el costado con el plano z = z0 + k (y - y0): sale liso por mas que la piel tenga quiebres. Devuelve puntos de recorte hasta llegar a y1."""
    G = S.P[..., 2] - (z0 + k * (S.P[..., 1] - y0)); w = []
    for j in range(len(S.v) - 1, 0, -1):
        i = np.flatnonzero((G[:-1, j] < 0) & (G[1:, j] >= 0))
        if not len(i): break
        i = i[0]; f = -G[i, j] / (G[i + 1, j] - G[i, j]); u = S.u[i] + f * (S.u[i + 1] - S.u[i])
        if -u < y1: break
        w.append((u, S.v[j]))
    w = np.array(w); p = S(w)[0]; l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); x = np.linspace(0, l[-1], max(3, int(l[-1] / h) + 1)); from_ = lambda a: np.interp(x, l, np.convolve(np.pad(a, 3, "edge"), np.ones(7) / 7, "valid")); return np.stack([from_(w[:, 0]), from_(w[:, 1])], 1)
def malla_piel(S, us, vs): W = np.stack(np.meshgrid(us, vs, indexing="ij"), -1); p, n = S(W.reshape(-1, 2)); return rejilla(p.reshape(*W.shape[:2], 3), n.reshape(*W.shape[:2], 3), W)
def filas_v(S, div, esq=2): """Filas de la malla: bordes de cada tramo de la seccion, sus divisiones y las de cada esquina."""; return S.v[sorted({int(round(a + (b - a) * k / d)) for a, b, d in [*zip(S.i0, S.i1, div), *((a, b, esq) for a, b in zip(S.i1, S.i0[1:]))] for k in range(d + 1)})]

# ----------------------------------------------------------------- chapa remachada
def remaches(A, P, N, m, r=.0038, h=.0012):
    """Remaches de cabeza redonda: piramides de tres caras con normales de domo."""
    P, N = np.asarray(P, float), _nn(np.asarray(N, float)); a = np.where(np.abs(N[:, 1:2]) < .9, V3(0, 1, 0), V3(1, 0, 0)); X = _nn(np.cross(a, N)); Y = np.cross(N, X); D = [(math.cos(q), math.sin(q)) for q in (.5, .5 + TAU / 3, .5 + 2 * TAU / 3)]; B_ = [P + (X * c + Y * t) * r - N * .0002 for c, t in D]; Nb = [_nn((X * c + Y * t) * .8 + N * .6) for c, t in D]; T = P + N * h
    for k in range(3): q = (k + 1) % 3; G = np.stack([B_[k], B_[q], T], 1); A._add(G, np.stack([Nb[k], Nb[q], N], 1), G[..., :2].copy(), m, 0)
def costura(A, f, w, m, filas=(-.011,), cada=.055, junta=True, h=.09, ancho=.0022):
    """Union de chapas sobre una superficie f(w) -> (P, N): linea oscura fina y filas de remaches a cada lado (distancias en metros)."""
    w = densificar(np.asarray(w, float), h, False); p, n = f(w); T = _nn(np.gradient(p, axis=0)); L = _nn(np.cross(T, n))
    if junta: A.loft(np.stack([p + L * a + n * .0004 for a in (-ancho / 2, ancho / 2)]), "pintura_gris_osc", cerrado=False, liso=80, bd=0)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); k = max(1, int(s[-1] / cada)); x = (np.arange(k) + .5) * s[-1] / k; ix = lambda Z: np.stack([np.interp(x, s, Z[:, j]) for j in range(3)], 1)
    for d in filas: remaches(A, ix(p) + ix(L) * d, ix(n), m)
def rotulo(A, f, texto, y0, z0, alto, m, lado, ancho=None, sep=.0014):
    """Letras pintadas sobre el costado del fuselaje; lado +1 derecha, -1 izquierda. Se leen derechas de los dos lados."""
    M = Masa(); planas(M, texto, (0, 0, 0), (0, 0, 1), alto, m, ancho=ancho, arriba=(0, 1, 0), res=4); P = np.concatenate([b[0] for b in M.b3])
    for _ in range(12):   # parte por la mitad el lado mas largo hasta que ninguno pase de 3 cm
        l_ = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); k = l_.argmax(1); g = l_.max(1) > .035
        if not g.any(): break
        i = np.flatnonzero(g); a, b, c = P[i, k[i]], P[i, (k[i] + 1) % 3], P[i, (k[i] + 2) % 3]; m_ = (a + b) / 2; P = np.concatenate([P[~g], np.stack([a, m_, c], 1), np.stack([m_, b, c], 1)])
    q = P.reshape(-1, 3); p, n = f(np.stack([y0 + q[:, 0] * lado, z0 + q[:, 1]], 1)); p = p + n * sep; e = V3(lado, 1, 1); G = (p * e).reshape(-1, 3, 3); H = (n * e).reshape(-1, 3, 3); A._add(G, H, P[..., :2].copy(), m, 0)

# ----------------------------------------------------------------- ala y empenajes
def naca(x, m=.02, p=.4, t=.12):
    """Perfil NACA de cuatro cifras: (arriba, abajo) en fraccion de cuerda."""
    x = np.asarray(x, float); yt = 5 * t * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); yc = np.where(x < p, m / p ** 2 * (2 * p * x - x * x), m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x * x)) if m else 0 * x; return yc + yt, yc - yt
ALA = dict(y=.05, z=.78, b=11.0, c0=1.63, c1=1.13, med=2.75, die=1.7, i0=1.5, i1=-1.5)
def cuerda(s): return np.interp(abs(s), [0, ALA["med"], 5.5], [ALA["c0"], ALA["c0"], ALA["c1"]])
def marco_ala(s):
    """Seccion del ala en la envergadura s: borde de ataque, direccion de la cuerda (hacia atras) y normal, con diedro y torsion."""
    c = cuerda(s); a = RAD * np.interp(abs(s), [0, 5.5], [ALA["i0"], ALA["i1"]]); d = V3(0, -math.cos(a), -math.sin(a)); u = V3(0, -math.sin(a), math.cos(a)); cu = V3(s, ALA["y"], ALA["z"] + abs(s) * math.tan(ALA["die"] * RAD)); return cu - d * (c * .25), d, u, c
def punto_ala(s, x, arriba): o, d, u, c = marco_ala(s); a, b = naca(x); z = (a if arriba else b); return o + d * (c * x) + u * (c * z)
TB = np.array([0, .003, .010, .022, .042, .072, .115, .17, .24, .32, .40, .49, .58, .67, .76, .85, .925, 1]); TC = np.array([0, .006, .022, .055, .11, .19, .30, .43, .58, .74, .88, 1])     # repartos de la cuerda: ala y cola
AY = ((.62, 2.732, .742, .800), (2.748, 5.06, .752, .764))      # flap y aleron: envergadura desde y hasta, fraccion de cuerda donde empieza y labio de arriba
def lazo_fijo(mc, xu, xl, m=.02, t=.12, T=TB, k=(0, 0, 1)):
    """Perfil cerrado de la parte fija: por abajo desde xl hasta el borde de ataque, por arriba hasta xu, y la cueva de la superficie movil. k: recorte de adelante, de atras y espesor (puntas)."""
    o, d, u, c = mc; X = np.concatenate([xl * T[::-1], xu * T[1:]]); n = len(T); z = np.concatenate([naca(xl * T[::-1], m, .4, t)[1], naca(xu * T[1:], m, .4, t)[0]])
    if xu < .995: a, b = naca(xu, m, .4, t)[0], naca(xl, m, .4, t)[1]; X = np.append(X, [xu, xl - .014 / c, xl - .014 / c]); z = np.append(z, [a - .0035 / c, a * .72 + b * .28, b * .72 + a * .28])
    if k[2] < 1: me = sum(naca(np.clip(X, 0, 1), m, .4, t)) / 2; z = me + (z - me) * k[2]
    X = k[0] + X * (1 - k[0] - k[1]); return o + d * (X[:, None] * c) + u * (z[:, None] * c)
def lazo_movil(mc, x0, labio=0, m=.02, t=.12, n=5, k=(0, 1)):
    """Perfil de una superficie movil: nariz redonda en x0, borde de fuga en 1. labio: hasta donde la tapa la chapa de arriba. k: recorte de atras y espesor. Devuelve (lazo, centro de la nariz en 3D)."""
    o, d, u, c = mc; z = lambda x: naca(np.clip(x, 0, 1), m, .4, t); xc = x0
    for _ in range(12): a, b = z(xc); r = (a - b) / 2 * (.80 if labio else .97); xc = x0 + r
    a, b = z(xc); zc = b + r if labio else (a + b) / 2; an = np.radians(np.linspace(-90, -270, 7)); lo = np.linspace(1, xc, n)[:-1]; P = [(x, z(x)[1]) for x in lo] + [(xc + r * math.cos(q), zc + r * math.sin(q)) for q in an]; hi = ([labio + .010] if labio else []) + list(np.linspace(labio + .010 if labio else xc, 1, n)[1:])
    if labio: P.append((labio - .012, z(labio)[0] - .010 / c))
    P = np.array(P + [(x, z(x)[0]) for x in hi]); P[:, 1] = zc + (P[:, 1] - zc) * k[1]; P[:, 0] = np.where(P[:, 0] > xc, xc + (P[:, 0] - xc) * (1 - k[0]), P[:, 0]); f = lambda x, y: o + d * (np.asarray(x)[..., None] * c) + u * (np.asarray(y)[..., None] * c); return f(P[:, 0], P[:, 1]), f(np.array(xc), np.array(zc)), xc
def piel_perfil(mc, m=.02, t=.12):
    """Superficie de un perfil: w = (envergadura, fraccion de cuerda; negativa = por abajo) -> (P, N)."""
    def P(s, a): o, d, u, c = mc(s); return o + d * (c * abs(a)) + u * (c * float(naca(min(1, abs(a)), m, .4, t)[0 if a >= 0 else 1]))
    def f(w):
        w = np.asarray(w, float).reshape(-1, 2); e = 2e-3; p = np.array([P(*q) for q in w]); da = np.array([P(q[0], q[1] + (e if abs(q[1]) + e < 1 or q[1] < 0 else 0)) - P(q[0], q[1] - (e if q[1] - e > -1 else 0)) for q in w]); ds = np.array([P(q[0] + e, q[1]) - P(q[0] - e, q[1]) for q in w]); return p, _nn(np.cross(da, ds))
    return f
def nervios(A, f, S, a0, a1, m, w=.0065, h=.0032, O=(0, 0, 0)):
    """Costillas marcadas en la chapa de una superficie movil, a lo largo de la cuerda."""
    fn = lambda v: v if callable(v) else (lambda s: v); a0, a1 = fn(a0), fn(a1)
    for s in S:
        for lado in (1, -1):
            x0, x1 = a0(s), a1(s); a = np.array([x0, x0 + (x1 - x0) * .08, x0 + (x1 - x0) * .92, x1]) * lado; p, n = f(np.stack([np.full(4, s), a], 1)); q = f(np.stack([np.full(4, s + .01), a], 1))[0] - f(np.stack([np.full(4, s - .01), a], 1))[0]; e = _nn(q) * w; t = n * np.array([0, h, h, 0])[:, None]; G = np.stack([p + e, p + t, p - e] if lado > 0 else [p - e, p + t, p + e], 1) - V3(*O); A.loft(G, m, cerrado=False, liso=80, bd=0)
def tramo_ala(s0, s1, h=.115): return np.linspace(s0, s1, max(2, math.ceil((s1 - s0) / h) + 1))
def ala(A):
    """Ala derecha fija: centro sobre la cabina, huecos del flap y del aleron, y puntera. Con costuras, remaches y tapa de nafta."""
    f = piel_perfil(marco_ala); (a0, a1, ax, al), (b0, b1, bx, bl) = AY
    for s0, s1, xu, xl, m, tp in ((0, a0 - .02, 1, 1, "librea", (False, True)), (a0 - .02, (a1 + b0) / 2, al, ax - .006, "librea", (True, True)), ((a1 + b0) / 2, b1 + .02, bl - .006, bx - .006, "librea", (True, True)), (b1 + .02, 5.37, 1, 1, "librea.1", (True, False))): A.loft(np.array([lazo_fijo(marco_ala(s), xu, xl) for s in tramo_ala(s0, s1)]), m, liso=40, tapas=tp, bd=.04)
    q = lambda k: math.sqrt(max(0, 1 - k * k)); A.loft(np.array([lazo_fijo(marco_ala(5.37 + .13 * k), 1, 1, k=(.13 * (1 - q(k)), .05 * (1 - q(k)), max(.01, q(k)))) for k in (0, .3, .55, .75, .9, .98, 1)]), "librea.1", liso=70, tapas=(False, True), bd=.04)
    x9 = lambda s: .735 if s < b1 else .985
    for lado in (1, -1):
        for s, fi in ((.62, (.012,)), (1.15, (0,)), (1.68, (-.012, .012)), (2.21, (0,)), (2.74, (-.012, .012)), (3.32, (0,)), (3.90, (-.012, .012)), (4.48, (0,)), (5.08, (-.012,))): costura(A, f, [(s, lado * a) for a in np.linspace(.035, x9(s), 10)], "librea", fi, .107, len(fi) == 2 or s < 1, .3)
        for a, fi in ((.28, (-.012, .012)), (.60, (0,)), (.075, (.012,))): costura(A, f, [(s, lado * a) for s in np.linspace(.62, 5.06, 22)], "librea", fi, .116, a != .60, .3)
    p, n = f([(1.36, .185)]); p, n = p[0], n[0]     # tapa de nafta
    A.torno([(.062, -.004), (.062, .0012), (.043, .0016), (.043, .0030), (.038, .0050), (0, .0056)], ["pintura_roja", "pintura_roja", "aluminio", "aluminio", "aluminio"], 24, c=p, eje=n, bd=0)
    with A.en(M=marco_pared(p, n)): A.bloque((0, 0, .008), (.050, .010, .006), "aluminio", ch=.002)
    planas(A, "NAFTA 100", p - V3(0, .085, .001) + n * .002, n, .020, "pintura_roja", arriba=(0, 1, 0)); planas(A, "NO PISAR", f([(.98, .70)])[0][0] + n * .003, f([(.98, .70)])[1][0], .024, "pintura_gris_osc", arriba=(0, 1, 0))
    for s, a in ((1.36, .115), (3.35, .50), (4.45, .50), (1.95, .50)): p, n = f([(s, -a)]); A.torno([(.055, 0), (.055, .0010), (0, .0014)], "librea", 18, c=p[0], eje=n[0], bd=0); q = np.arange(6) * TAU / 6; remaches(A, p[0] + np.stack([np.cos(q), np.sin(q), 0 * q], 1) * .046 + n[0] * .0012, np.repeat(n, 6, 0), "aluminio", .0045)     # tapas de inspeccion
    p, n = f([(2.62, -.30)]); A.toro(p[0] + n[0] * .018, .014, .0032, "acero", 12, 5, eje=(0, 1, 0))      # amarre
def luces_ala(A, L, lado):
    """Luz de posicion y estroboscopica de la puntera (en el lado derecho; el izquierdo se espeja cambiando el color)."""
    M = L["luz_nav_" + ("d" if lado > 0 else "i")]; E = dict(esc=(lado, 1, 1))
    with A.en(**E), M.en(**E), L["luz_destello"].en(**E): _luces_ala(A, M, L["luz_destello"], lado)
def _luces_ala(A, LN, LD, lado):
    c = marco_ala(5.44); p = c[0] + c[1] * (.17 * c[3]) + c[2] * .012; col, led = (("plastico_verde", "led_verde") if lado > 0 else ("plastico_rojo", "led_rojo")); X = V3(1, 0, 0); b = p + X * .050
    A.torno([(.034, -.05), (.033, -.004), (.030, .002)], "aluminio", 16, c=b, eje=(1, .35, 0), bd=0); do = lambda R, e: [(R * math.cos(q), .002 + R * 1.15 * math.sin(q) + e) for q in np.linspace(0, math.pi / 2, 5)]; A.torno(do(.028, 0), col, 16, c=b, eje=(1, .35, 0), bd=0); LN.torno(do(.0290, .0004), led, 16, c=b, eje=(1, .35, 0), bd=0)
    b2 = c[0] + c[1] * (.42 * c[3]) + c[2] * .015 + X * .050; A.torno([(.030, -.05), (.029, -.003), (.026, .002)], "aluminio", 14, c=b2, eje=(1, 0, 0), bd=0); A.torno(do(.024, 0), "vidrio_lechoso", 14, c=b2, eje=(1, 0, 0), bd=0); LD.torno(do(.0250, .0004), "luz_blanca", 14, c=b2, eje=(1, 0, 0), bd=0)
def flap_av(): return movil_ala(*AY[0], .105)
def aleron_av(): return movil_ala(*AY[1], .118)
def movil_ala(s0, s1, x0, labio, paso_n):
    """Flap o aleron derecho con la bisagra en el origen. Devuelve (Masa, centro de la bisagra, eje hacia +X)."""
    fl = labio - x0 > .03; A = Masa(); lz = lambda s: lazo_movil(marco_ala(s), x0, labio if fl else 0); a, b = lz(s0), lz(s1); baja = V3(0, -.012, -.050) if fl else V3(0, 0, 0); ha, hb = a[1] + baja, b[1] + baja; H = (ha + hb) / 2; e = _n(hb - ha); A.loft(np.array([lz(s)[0] for s in tramo_ala(s0, s1, .12)]) - H, "librea", liso=48, tapas=(True, True), bd=.05); f = piel_perfil(marco_ala); xc = max(a[2], b[2]) + (.075 if fl else .035); nervios(A, f, np.arange(s0 + paso_n * .7, s1 - .03, paso_n), xc, .965, "librea", O=H)
    if fl:   # brazos y rodillos en los rieles
        for s in (s0 + .06, (s0 + s1) / 2, s1 - .06): c = lazo_movil(marco_ala(s), x0, labio)[1] - H; A.viga(c + V3(0, .0, -.028), c + V3(0, -.02, .030), .006, .05, "aluminio"); A.cil(c + V3(-.012, .012, -.012), c + V3(.012, .012, -.012), .012, "acero", 10)
    return A, H, e
def montante(A):
    """Montante derecho de seccion aerodinamica, con carenados y herrajes en las dos puntas."""
    f = piel_perfil(marco_ala); p0 = V3(.468, .500, -.535); q, n = f([(2.58, -.285)]); p1 = q[0] - n[0] * .004; e = _n(p1 - p0); d = _n(V3(0, -1, 0) - e * (-e[1])); u = np.cross(d, e); x = np.array([0, .02, .08, .20, .36, .56, .78, 1]); z = .30 * 5 * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); S = np.concatenate([np.stack([x[::-1], -z[::-1]], 1), np.stack([x[1:-1], z[1:-1]], 1)]) - (.32, 0); l = np.linalg.norm(p1 - p0); G = []
    for t in np.concatenate([[0, .02, .045, .075], np.linspace(.11, .89, 13), [.925, .955, .98, 1]]): k = 1 + .55 * (1 - paso(0, .075, min(t, 1 - t))); G.append(p0 + e * (l * t) + d * (S[:, :1] * .125 * (1 + (k - 1) * .6)) + u * (S[:, 1:] * .125 * k))
    A.loft(np.array(G), "librea", liso=60, tapas=(True, True), bd=.04)
    for p, s in ((p0, -1), (p1, 1)): A.bloque(p + e * (s * .012), (.075, .17, .020), "librea", ch=.006); [A.torno([(.009, 0), (.009, .004), (0, .005)], "acero", 6, c=p - e * (s * .0) + V3(0, y, 0) - V3(0, 0, s * .0) + e * (-s * .001) + u * .03, eje=u, bd=0) for y in (-.05, .05)]

# ----------------------------------------------------------------- cola
BE, BT = -5.14, .155      # bisagra del elevador (y, z)
def marco_est(s): k = abs(s) / 1.70; a, b = -4.42 - .28 * k, -5.60 + .14 * k; return V3(s, a, BT), V3(0, -1, 0), V3(0, 0, 1), a - b
def y_tim(z): return -5.36 - .157 * (z + .02)
def marco_fin(z): a, b = -4.213 - .736 * z, -5.78 - .057 * (z + .02); return V3(0, a, z), V3(0, -1, 0), V3(-1, 0, 0), a - b
def cola_fija(A, F, L):
    """Estabilizador, deriva con aleta dorsal, baliza, antena en V y remate del cono de cola."""
    g = piel_perfil(marco_est, 0, .095); xh = lambda s: (marco_est(s)[0][1] - BE) / marco_est(s)[3]; fx = lambda mc, y, d=0: (mc[0][1] - y) / mc[3] - d / mc[3]; q = lambda k: math.sqrt(max(0, 1 - k * k))
    for f in espejar(A):
        A.loft(np.array([lazo_fijo(marco_est(s), x := fx(marco_est(s), BE, -.018), x, 0, .095, TC) for s in tramo_ala(0, 1.49)]), "librea", liso=44, tapas=(False, True), bd=.04)
        for l in (1, -1):
            for s, fi in ((.14, (.010,)), (.58, (0,)), (1.02, (-.011, .011)), (1.46, (-.010,))): costura(A, g, [(s, l * a) for a in np.linspace(.04, xh(s) - .03, 7)], "librea", fi, .075, len(fi) == 2, .3)
            costura(A, g, [(s, l * (xh(s) - .06)) for s in np.linspace(.14, 1.47, 9)], "librea", (0,), .08, False, .3); costura(A, g, [(s, l * .10) for s in np.linspace(.14, 1.47, 9)], "librea", (.011,), .08, True, .3)
    h = lambda z: lazo_fijo(marco_fin(z), x := fx(marco_fin(z), y_tim(z), -.018), x, 0, .085, TC); hc = lambda z, k=0: lazo_fijo(marco_fin(z), x := fx(marco_fin(z), y_tim(z) + .13, -.016), x, 0, .085, TC, (.10 * (1 - q(k)), .0, max(.02, q(k)))); A.loft(np.array([h(z) for z in tramo_ala(.15, 1.150)]), "librea", liso=44, tapas=(False, True), bd=.04); A.loft(np.array([hc(z) for z in (1.150, 1.25, 1.335)] + [hc(1.335 + .035 * k, k) for k in (.4, .7, .9, 1)]), "librea.1", liso=60, tapas=(True, True), bd=.04)
    g = piel_perfil(marco_fin, 0, .085)
    for l in (1, -1):
        for z, fi in ((.36, (0,)), (.66, (-.011, .011)), (.96, (0,)), (1.14, (-.010,))): costura(A, g, [(z, l * a) for a in np.linspace(.05, fx(marco_fin(z), y_tim(z), .03), 7)], "librea", fi, .07, len(fi) == 2, .3)
        costura(A, g, [(z, l * fx(marco_fin(z), y_tim(z), .05)) for z in np.linspace(.28, 1.13, 8)], "librea", (0,), .075, False, .3)
    # aleta dorsal
    zc = lambda y: float(np.interp(-y, F.u, F.P[:, -1, 2])); Y = np.linspace(-3.02, -4.74, 18); T = PchipInterpolator([3.02, 3.45, 3.9, 4.25, 4.5, 4.74], [0, .035, .085, .155, .255, .395]); G = []
    for y in Y: b, t = zc(y) - .012, max(.004, float(T(-y))) + zc(y) - .001; w = float(np.interp(-y, [3.02, 4.0, 4.74], [.010, .034, .047])); r = .0085; G.append([(w, y, b), (w * .62 + r * .3, y, b + (t - b) * .34), (r * 1.15, y, b + (t - b) * .80), (r * .8, y, t - r * .5), (0, y, t), (-r * .8, y, t - r * .5), (-r * 1.15, y, b + (t - b) * .80), (-w * .62 - r * .3, y, b + (t - b) * .34), (-w, y, b)])
    A.loft(np.array(G), "librea", cerrado=False, liso=50, bd=.04)
    # baliza roja, antenas de navegacion, cierre del cono, luz de cola y gancho
    b = V3(0, -5.305, 1.364); A.torno([(.034, -.02), (.034, .008), (.030, .012)], "plastico_negro", 20, c=b, bd=0); do = lambda R, h0, e=0: [(R + e, h0)] + [(( R + e) * math.cos(a), h0 + .018 + (R + e) * math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)]; A.torno(do(.027, .012), "plastico_rojo", 18, c=b, bd=0); L["luz_baliza"].torno(do(.027, .012, .001), "led_rojo", 16, c=b, bd=0)
    for f in espejar(A): A.tubo([(.012, -5.20, 1.30), (.050, -5.22, 1.31), (.42, -5.44, 1.335)], .0035, "acero", 6, .02); A.torno([(.012, -.006), (.010, .010), (.005, .014)], "plastico_negro", 10, c=(.020, -5.205, 1.301), eje=(1, 0, 0), bd=0)
    A.poli3(np.concatenate([F.P[-1][::-1], (F.P[-1] * (-1, 1, 1))[1:-1]]), "librea"); A.torno([(.021, -.02), (.021, .010), (.017, .014)], "plastico_negro", 16, c=(0, COLA, -.030), eje=(0, -1, 0), bd=0); A.torno([(.017, .012)] + [(.017 * math.cos(a), .014 + .022 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)], "vidrio_lechoso", 16, c=(0, COLA, -.030), eje=(0, -1, 0), bd=0); L["luz_cola"].torno([(.018, .012)] + [(.018 * math.cos(a), .0145 + .0225 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)], "luz_blanca", 14, c=(0, COLA, -.030), eje=(0, -1, 0), bd=0)
    A.viga((0, -5.02, -.038), (0, -5.10, -.075), .008, .022, "acero"); A.toro((0, -5.115, -.088), .016, .004, "acero", 14, 6, eje=(1, 0, 0))
def elevador_av():
    """Las dos mitades del elevador con sus cuernos de balance, caño que las une y compensador en la derecha. Bisagra en el origen."""
    A = Masa(); H = V3(0, BE, BT); g = piel_perfil(marco_est, 0, .095); x0 = lambda s: (marco_est(s)[0][1] - BE - .022) / marco_est(s)[3]; q = lambda k: math.sqrt(max(0, 1 - k * k))
    def lz(s):
        P = lazo_movil(marco_est(s), x0(s), 0, 0, .095)[0]; P[:, 0] += .075 * (1 - (s - .10) / 1.40) * np.clip((BE - P[:, 1]) / .46, 0, 1); return P - H
    def cu(s, k=0): m = marco_est(s); x = .30; return lazo_movil(m, x, 0, 0, .095, 7, (.06 * (1 - q(k)), max(.02, q(k))))[0] - H + V3(0, -.05 * (1 - q(k)), 0)
    for f in espejar(A):
        A.loft(np.array([lz(s) for s in tramo_ala(.10, 1.50, .12)]), "librea", liso=48, tapas=(True, True), bd=.05); A.loft(np.array([cu(s) for s in (1.50, 1.58, 1.655)] + [cu(1.655 + .045 * k, k) for k in (.4, .7, .9, 1)]), "librea.1", liso=60, tapas=(True, True), bd=.05)
        nervios(A, g, np.arange(.30, 1.48, .095), lambda s: x0(s) + .075, .955, "librea", O=H)
    A.cil((-.13, 0, 0), (.13, 0, 0), .017, "aluminio", 12)
    # compensador
    for l in (1, -1):
        w = lambda s, a: g([(s, l * a)])[0][0] - H; n = V3(0, 0, l)
        for a, b in (((.36, .80), (1.02, .80)), ((.36, .80), (.36, .985)), ((1.02, .80), (1.02, .985))): p, r = w(*a), w(*b); t = _n(np.cross(_n(r - p), n)) * .0022; A.cuad(p - t + n * .0008, r - t + n * .0008, r + t + n * .0008, p + t + n * .0008, "pintura_gris_osc", n=n)
    p = g([(.62, -.80)])[0][0] - H; A.barra(p + V3(0, .16, -.006), p + V3(0, -.012, -.030), .0032, "acero", 6); A.viga(p + V3(0, -.012, 0), p + V3(0, -.012, -.034), .005, .016, "aluminio"); return A
def timon_av():
    """Timon de direccion con cuerno arriba; abajo se ensancha para seguir el cono de cola. Bisagra en el origen, a la altura del eje del elevador."""
    A = Masa(); z0 = .60; H = V3(0, y_tim(z0) - .030, z0); e = _n(V3(0, -.157, 1)); g = piel_perfil(marco_fin, 0, .085); x0 = lambda z: (marco_fin(z)[0][1] - y_tim(z) - (-.004)) / marco_fin(z)[3]; q = lambda k: math.sqrt(max(0, 1 - k * k)); t = lambda z: .085 * (1 + .95 * (1 - paso(.10, .30, z)))
    lz = lambda z: lazo_movil(marco_fin(z), x0(z), 0, 0, t(z))[0] - H; cu = lambda z, k=0: lazo_movil(marco_fin(z), x0(z) - .13 / marco_fin(z)[3], 0, 0, .085, 7, (.05 * (1 - q(k)), max(.02, q(k))))[0] - H
    A.loft(np.array([lz(z) for z in np.concatenate([[.004, .03, .07, .11, .16, .22], tramo_ala(.30, 1.150, .115)])]), "librea", liso=48, tapas=(True, True), bd=.05); A.loft(np.array([cu(z) for z in (1.150, 1.25, 1.335)] + [cu(1.335 + .035 * k, k) for k in (.4, .7, .9, 1)]), "librea.1", liso=60, tapas=(True, True), bd=.05); nervios(A, g, np.arange(.36, 1.13, .095), lambda z: x0(z) + .075, .955, "librea", O=H); return A, H, e

# ----------------------------------------------------------------- fuselaje
PU_AV = [(.450, -.475), (.500, -.440), (.532, -.10), (.545, .215), (.392, .660), (-.448, .668), (-.478, .20), (-.474, -.16), (-.420, -.40), (-.330, -.475)]     # puerta (y, z) vista de costado
VE_AV = [(.482, .252), (.348, .636), (-.402, .642), (-.428, .252)]
VT_AV = [(-.540, .252), (-.530, .640), (-.960, .628), (-1.120, .560), (-1.205, .430), (-1.170, .268)]
BANDA_AV = [[(1.93, -.063), (1.86, -.044), (1.6, .003), (1.0, .022), (.3, -.018), (-.7, -.012), (-2.0, .072), (-3.4, .152), (-4.5, .196), (-5.4, .212)], [(-5.4, .166), (-4.5, .136), (-3.4, .068), (-2.0, -.040), (-.7, -.150), (.3, -.165), (1.0, -.130), (1.6, -.092), (1.86, -.070), (1.93, -.065)]]
FILO_AV = [[(1.90, -.0955), (1.6, -.1135), (1.0, -.152), (.3, -.187), (-.7, -.171), (-2.0, -.060), (-3.4, .050), (-4.5, .118), (-5.4, .149)], [(-5.4, .123), (-4.5, .092), (-3.4, .018), (-2.0, -.096), (-.7, -.210), (.3, -.226), (1.0, -.190), (1.6, -.1415), (1.90, -.0970)]]
def pintada(A, f, M, bd=.05, m="librea"):
    """Panel del avion con la banda de segundo color cortada. f: puntos vistos de costado -> coordenadas de recorte y superficie."""
    lat, S = f
    for a, b in (BANDA_AV, FILO_AV):
        y = S(M.W)[0][:, 1]; y0, y1 = y.min() - .05, y.max() + .05; q = [curva(k, .06) for k in (a, b)]; q[0] = q[0][(q[0][:, 0] > y0) & (q[0][:, 0] < y1)]; q[1] = q[1][(q[1][:, 0] > y0) & (q[1][:, 0] < y1)]
        if min(len(q[0]), len(q[1])) < 2: continue
        d, M = recortar(M, lat(np.concatenate(q)), S, .006); A.malla(d, m + ".1", bd)
    A.malla(M, m, bd)
def esquinas(K, R, n=5):
    """Redondea solo algunas puntas de una linea de puntos: R = [(indice, radio)]. Trabaja con las rectas de cada lado, sin los puntos que quedan adentro del radio."""
    K = np.asarray(K, float); O = []; q = 0
    for i, r in R:
        b = K[i]; a = K[:i][np.linalg.norm(K[:i] - b, axis=1) > r * 1.02][-1]; j = i + 1 + int(np.flatnonzero(np.linalg.norm(K[i + 1:] - b, axis=1) > r * 1.02)[0]); c = K[j]; p, e = b + _n2(a - b) * r, b + _n2(c - b) * r; k0 = next(k for k in range(q, len(K)) if np.allclose(K[k], a)); O += [*K[q:k0 + 1]] + [(p * (1 - t) + b * t) * (1 - t) + (b * (1 - t) + e * t) * t for t in np.linspace(0, 1, n + 1)]; q = j
    return np.array([*O, *K[q:]])
def _n2(a): return np.asarray(a, float) / max(1e-12, float(np.linalg.norm(a)))
def paneles_av(F):
    """Recorte del fuselaje: parabrisas, puerta, ventanilla de atras, luneta y chapa."""
    us = np.concatenate([np.linspace(-1.0, -.4, 10), np.linspace(-.4, .6, 10)[1:], np.linspace(.6, 2.0, 14)[1:], np.linspace(2.0, -COLA, 30)[1:]]); M = malla_piel(F, us, filas_v(F, (4, 5, 7, 3), 3)); R = {}; vm = F.v[-1] + .05; s, l = F.sup, F.lat
    def saca(n, K):
        nonlocal M; R[n], M = recortar(M, K, F, .010)
    pie = filo_plano(F, .845, .300, .235, .600); a, b, c = pie[-1], l([(.436, .676)])[0], s([(0, .450)])[0]; post = l(curva([(.592, F(pie[-1:])[0][0, 2]), (.530, .420), (.436, .676)], .05)); arr = curva(np.concatenate([[b], s([(.36, .432), (.20, .446), (0, .450)])]), .05)
    saca("parabrisas", lazo((pie[0, 0], vm), pie[:-1], esquinas(lazo(pie[-3:-1], post, arr[1:]), [(2, .030), (1 + len(post), .070)]), (c[0], vm)))
    saca("puerta", l(densificar(redondear(PU_AV, [.05, .10, .2, .03, .05, .05, .3, .3, .2, .10], 4), .085))); saca("vent", l(densificar(redondear(VT_AV, [.05, .05, .1, .12, .10, .05], 4), .07)))
    sup = s([(0, -1.222), (.20, -1.224), (.315, -1.238)]); cos_ = l(densificar(redondear([(-1.262, .655), (-1.292, .560), (-1.60, .470), (-1.88, .398), (-1.955, .440)], [0, .05, .2, .06, 0], 4), .07, False)); fon = s([(.215, -1.972), (.12, -1.985), (0, -1.990)]); saca("luneta", lazo((1.222, vm), sup, cos_, fon, (1.990, vm))); R["chapa"] = M; return R
def marco_vidrio(A, P, N, ancho=.020, m="goma", hondo=.012):
    """Burlete en el borde de una ventana de avion y su planchuela con tornillos."""
    i = aliviar(P, .0012, .12); P, N = P[i], N[i]; A.loft(anillos(P, -N, [(-.006, .002), (-.0055, -.0022), (.004, -.0022), (.006, -.0002), (.0062, hondo)]), m, liso=45, bd=0)
def fuselaje_av(A, F, R):
    la = (F.lat, F)
    for f in espejar(A):
        M = R["chapa"]; bp = contorno3(R["puerta"])[0]; q, c = cantear(M, .002, .003, .018, cerca(bp, .004)); pintada(A, la, q); A.malla(c, "librea", .1)
        for k in ("vent", "parabrisas", "luneta"):
            g = R[k]; A.malla(hundir(g, .004), "vidrio", 0)
        P, N = contorno3(R["vent"]); marco_vidrio(A, P, N)
        # marco del hueco de la puerta
        i = aliviar(bp, .0015, .2); P = bp[i]; N = contorno3(R["puerta"])[1][i]; A.loft(anillos(P, -N, [(-.001, .012), (-.001, .020), (.016, .024), (.018, .040)]), "librea", liso=40, bd=.05); q_ = anillos(P, -N, [(.010, .0205)])[0]; cordon(A, q_, [(.004 * math.cos(t), .004 * math.sin(t)) for t in np.arange(4) * TAU / 4], "goma", -N, cerrado=True, liso=95)
    for k in ("parabrisas", "luneta"): P, N = contorno3(R[k]); marco_vidrio(A, P, N, m="goma")
    # remaches y uniones de chapa
    l = F.lat; vm = F.v[-1]
    for f in espejar(A):
        z_ = lambda y, z0, z1: l([(y, z) for z in np.linspace(z0, z1, 10)])
        for y, a, b, fi in ((.62, -.52, .20, (-.012,)), (-.500, -.50, .235, (-.012, .012)), (-1.235, -.44, .60, (-.012, .012)), (-2.03, -.36, .42, (-.012, .012)), (-2.62, -.27, .31, (-.012,)), (-3.22, -.19, .27, (-.012, .012)), (-3.82, -.12, .24, (-.012,)), (-4.40, -.06, .23, (-.012, .012))): costura(A, F, z_(y, a, b), "librea", fi)
        for z, y0, y1, fi in ((-.36, .95, -1.20, (.012,)), (.02, -.56, -2.0, (.0,)), (.10, -2.05, -4.95, (.0,)), (-.10, -1.26, -2.6, (.0,))): costura(A, F, l([(y, z) for y in np.linspace(y0, y1, 12)]), "librea", fi, junta=z == -.36)
        costura(A, F, [(u, F.v[F.i1[0]] * .97) for u in np.linspace(-.95, 5.0, 24)], "librea", (.012,)); costura(A, F, [(u, vm * .982) for u in np.linspace(2.05, 5.0, 14)], "librea", (0,), junta=False)
        P, N = contorno3(R["puerta"]); i = np.arange(0, len(P)); q = anillos(P, N, [(.016, 0)])[0]; w = l(q[:, 1:]); p, n = F(w); S_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([p, p[:1]]), axis=0), axis=1))]); x = np.arange(0, S_[-1], .048); pp = np.stack([np.interp(x, S_, np.append(p[:, j], p[0, j])) for j in range(3)], 1); nn = np.stack([np.interp(x, S_, np.append(n[:, j], n[0, j])) for j in range(3)], 1); remaches(A, pp, nn, "librea")
    # tapa del equipaje, solo a la izquierda
    with A.en(esc=(-1, 1, 1)): K = densificar(redondear([(-1.335, .255), (-1.335, -.215), (-1.755, -.165), (-1.755, .255)], .05, 3), .08); w = l(np.concatenate([K, K[:1]])); costura(A, F, w, "librea", (.014,), ancho=.004); p, n = F(l([(-1.55, .215)])); A.bloque(p[0] + n[0] * .002, (.010, .085, .022), "aluminio_cepillado", ch=.003); costura(A, F, l([(-1.42, .262), (-1.67, .262)]), "aluminio", (0,), junta=False, cada=.02)
def puerta_av(F, R):
    """Puerta derecha del avion en coordenadas del avion: chapa, ventana, manija, bisagras y tapizado."""
    A = Masa(); la = (F.lat, F); D = R["puerta"]; K = F.lat(densificar(redondear(VE_AV, [.055, .055, .06, .05], 4), .075)); g, M = recortar(D, K, F, .008); bp = contorno3(D)[0]; q, c = cantear(M, .003, .003, .014, cerca(bp, .004)); pintada(A, la, q); A.malla(c, "librea", .1); A.malla(hundir(g, .004), "vidrio", 0); P, N = contorno3(g); marco_vidrio(A, P, N)
    q = anillos(P, N, [(.022, 0)])[0]; w = F.lat(q[:, 1:]); p, n = F(w); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([p, p[:1]]), axis=0), axis=1))]); x = np.arange(0, s[-1], .055); remaches(A, *(np.stack([np.interp(x, s, np.append(Z[:, j], Z[0, j])) for j in range(3)], 1) for Z in (p, n)), "librea")
    # manija exterior, cerradura y bisagras
    p, n = F(F.lat([(-.360, .165)])); p, n = p[0], n[0]
    with A.en(M=marco_pared(p, n)): A.losa(sRR(.135, .040, .012, 3), -.004, .0015, "aluminio_negro", tapas="+"); A.loft(np.array([[(x, h, z), (x, h * .5, z + .004), (x, -h * .5, z + .004), (x, -h, z)] for x, h, z in ((-.058, .010, .002), (-.040, .011, .012), (.030, .011, .014), (.050, .010, .006))])[:, ::-1], "aluminio_cepillado", liso=60, tapas=(True, True), bd=.05)
    for z in (-.36, .10): p, n = F(F.lat([(.530 if z > 0 else .508, z)])); A.cil(p[0] + n[0] * .006 - V3(0, 0, .032), p[0] + n[0] * .006 + V3(0, 0, .032), .0075, "aluminio", 10); A.bloque(p[0] + n[0] * .002 - V3(0, .028, 0), (.006, .045, .055), "librea", ch=.001)
    # tapizado: chapa interior con bolsillo, apoyabrazos, manija y marco
    K = correr(borde_w(D), .012); K2 = F.lat(densificar(redondear([(.496, .240), (.355, .650), (-.410, .656), (-.442, .240)], [.06, .06, .065, .055], 4), .09)); f = lambda w: (lambda q: (q[0] - q[1] * .034, q[1]))(F(w)); y0, y1 = D.V[:, 1].min(), D.V[:, 1].max(); us = np.linspace(-y1 - .02, -y0 + .02, 11); vv = F.v; j = np.flatnonzero((vv > K[:, 1].min() - .03) & (vv < K[:, 1].max() + .03)); vs = vv[np.unique(np.linspace(j[0], j[-1], 13).astype(int))]; T = malla_piel(F, us, vs); T = Malla(T.V - T.N * .034, T.N, T.W, T.Q); T, _ = recortar(T, K, f, .010); _, T = recortar(T, K2, f, .008); T = voltear(T); q, c = cantear(T, 0, .003, .024); zc = lambda u, v: f(np.stack([u, v], 1))[0][:, 2]; A.malla(parte(q, lambda u, v: zc(u, v) < -.10), "tela_gris", 0); A.malla(parte(q, lambda u, v: zc(u, v) >= -.10), "plastico_gris", 0); A.malla(c, "plastico_gris", 0)
    P, N = contorno3(g); A.loft(anillos(P[aliviar(P, .001, .12)], -N[aliviar(P, .001, .12)], [(-.018, .030), (-.004, .031), (.0, .028), (.0, .006)]), "plastico_gris", liso=40, bd=0)
    pi = lambda y, z, d=.034: (lambda q: q[0][0] - q[1][0] * d)(F(F.lat([(y, z)]))); a, b = pi(.12, .03, .055), pi(-.33, .02, .055); A.loft(np.array([[a * (1 - t) + b * t + V3(*o) for o in ((.024, 0, -.03), (-.018, 0, -.026), (-.026, 0, -.008), (-.024, 0, .012), (.024, 0, .016))] for t in (0, .03, .5, .97, 1)]), "cuero_marron", liso=50, tapas=(True, True), bd=0)
    p = pi(-.30, .150, .036); A.torno([(.018, 0), (.017, .010), (.010, .013), (0, .013)], "aluminio", 14, c=p, eje=(-1, 0, 0), bd=0); A.viga(p + V3(-.015, .012, 0), p + V3(-.020, -.105, -.004), .014, .007, "aluminio_cepillado")
    return A

# ----------------------------------------------------------------- motor, helice y tren
def capo_motor(A, F, L):
    """Capo del motor con sus dos tomas de aire, faro doble en el menton, salida de aire abajo, tapa de aceite, tornillos y lo que se ve adentro."""
    K = piel_capo(F); vs = K.v[[0, 3, 6, 9, 12, 15, 18, 21, 24, 26, 29, 32, 35, 38, 40, 42, 44, 46, 48, 50, 52, 54, 57, 60]]; M = malla_piel(K, np.linspace(K.u[0], K.u[-1], 27), vs); tr = (np.arange(len(K.v)) > 27)[None] & (np.arange(len(K.v)) < 53)[None]; fr = lambda P: K.en(P, (0, 2), tr); lat = lambda P: K.en(P, (1, 2), (np.arange(len(K.v)) < 40)[None])
    toma = fr(curva([(.2235, -.050), (.226, -.115), (.252, -.150), (.302, -.150), (.340, -.108), (.349, -.040), (.330, .024), (.280, .050), (.236, .032)], .016, True)); T, M = recortar(M, toma, K, .006)
    y1 = fr(curva([(.0, -.393), (.078, -.391), (.116, -.370), (.128, -.333), (.116, -.297), (.078, -.277), (.0, -.275)], .016)); y1[0, 0] = -.05; y1[-1, 0] = -.05; ME, M = recortar(M, y1, K, .006)
    sal = lazo((-.05, -.05), (.150, -.05), esquinas([(.150, -.02), (.150, .155), (-.05, .175)], [(1, .05)], 4), (-.05, .175)); _, M = recortar(M, sal, K, .008); bt, bm = contorno3(T), contorno3(ME)
    for f in espejar(A):
        P, c = cantear(M, .001, .007, .030, lambda V: V[:, 1] > FIRE + .002, 2); pintada(A, (lat, K), P); A.malla(c, "librea", .08)
        # conductos de las tomas, con el motor atras
        i = aliviar(bt[0], .0008, .06); Q = bt[0][i]; G = np.stack([Q + V3(0, -.006, 0), Q * (.94, 1, .94) + V3(.016, -.030, -.003), Q * (.80, 0, .80) + V3(.052, 1.80, -.012), Q * (.80, 0, .80) + V3(.052, 1.62, -.012)]); A.loft(G, "aluminio_negro", liso=50, bd=0); A.poli3(G[-1], "hollin")
        ce = V3(.268, 1.735, -.060); per = [(.030, -.13)]; [per.extend([(.052, x), (.076, x + .0025), (.076, x + .0055), (.052, x + .0080)]) for x in np.arange(-.10, .062, .0185)]; A.torno(per + [(.050, .070), (.030, .078), (0, .080)], "aluminio", 12, c=ce, eje=(1, 0, 0), bd=.1); A.tubo([ce + V3(.055, .03, -.02), ce + V3(.075, .05, -.05), ce + V3(.02, .06, -.085)], .006, "goma", 6, .02); A.barra(ce + V3(-.05, .062, .060), ce + V3(.06, .062, .060), .009, "aluminio_cepillado", 8)
        # union con el parallamas y union de las dos mitades
        costura(A, K, [(u, .012) for u in np.linspace(.17, K.u[-1], 20)], "librea", (), .1); W = lat([(y, z) for y, z in zip(np.linspace(1.0, 1.96, 14), np.linspace(.035, .020, 14))]); costura(A, K, W, "librea", (), .1)
        for w, n in ((np.stack([np.linspace(.22, K.u[-1] - .03, 9), np.full(9, .034)], 1), 9), (W[1:-1:2] + (.018, 0), 6)): p, q = K(w); [A.torno([(.0085, -.0005), (.0070, .0024), (0, .0026)], "aluminio", 8, c=a, eje=b, bd=0) for a, b in zip(p, q)]
        # rejillas de respiracion al costado
        for j in range(5): p, n = K(lat([(1.16 + j * .045, -.245)])); p, n = p[0], n[0]; t = _n(np.cross((0, 0, 1), n)); z = np.cross(n, t); A.loft(np.array([[p + z * a + t * (.012 * q_) - n * .001, p + z * a * .92 + n * .010 * q_ + t * .004, p + z * a - t * .010] for a, q_ in ((-.070, .1), (-.055, 1), (.055, 1), (.070, .1))])[:, ::-1], "librea", cerrado=False, liso=60, bd=.05)
    # faros del menton
    P, N = bm; i = aliviar(P, .0008, .05); P = P[i]; y0 = 1.968; G = np.stack([P + V3(0, -.006, 0), np.stack([P[:, 0] * .97, np.full(len(P), y0 + .012), -.333 + (P[:, 2] + .333) * .95], 1), np.stack([P[:, 0] * .97, np.full(len(P), y0), -.333 + (P[:, 2] + .333) * .95], 1)]); A.loft(G, "aluminio_negro", liso=50, bd=0); A.poli3(G[-1], "aluminio_negro")
    for x in (-.060, .060):
        c = V3(x, y0 + .004, -.333); A.torno([(.052, -.002), (.052, .008), (.048, .011), (.046, .008)], "cromado", 24, c=c, eje=(0, 1, 0), bd=0); A.torno([(.046, .007), (.040, -.006), (.026, -.018), (.010, -.024), (.010, -.010), (.006, -.006), (0, -.005)], ["optica"] * 4 + ["vidrio_lechoso"] * 2, 24, c=c, eje=(0, 1, 0), bd=0); A.torno([(.046, .008), (.030, .0125), (0, .0145)], "vidrio", 20, c=c, eje=(0, 1, 0), bd=0); L["luz_aterriza"].torno([(.0455, .0095), (.030, .0140), (0, .0160)], "luz_fria", 20, c=c, eje=(0, 1, 0), bd=0)
    # tapon oscuro detras del cono, parallamas, tapa de aceite, escape
    A.torno([(.192, 1.944), (.060, 1.944), (.050, 2.06), (0, 2.06)], ["aluminio_negro", "acero_oscuro", "acero_oscuro"], 28, c=(0, 0, ZP), eje=(0, 1, 0), bd=0); C0 = F.P[2] * (.985, 1, .985); A.poli3(np.concatenate([C0, (C0[::-1] * (-1, 1, 1))[1:-1]]) - V3(0, .004, 0), "acero_oscuro")
    w0 = [K.en([(x, y)], (0, 1), (K.P[..., 2] > .10) & (np.arange(len(K.v)) < 30)[None])[0] for x, y in ((.13, 1.22), (.285, 1.23), (.275, 1.37), (.125, 1.37))]; R_ = densificar(redondear(w0, .02, 3), .05); costura(A, K, np.concatenate([R_, R_[:1]]), "librea", (), .1, ancho=.0035); p, n = K([(w0[0] + w0[1]) / 2]); A.barra(p[0] + n[0] * .004 - V3(.055, 0, -.012), p[0] + n[0] * .004 + V3(.055, 0, -.018), .0045, "aluminio", 6); p, n = K([(w0[2] + w0[3]) / 2 + (0, -.022)]); A.torno([(.012, -.001), (.012, .002), (.009, .0035), (0, .0035)], "aluminio", 14, c=p[0], eje=n[0], bd=0)
    e0 = [V3(.085, 1.42, -.36), V3(.085, 1.18, -.44), V3(.085, 1.10, -.52), V3(.085, 1.06, -.625)]; q = curva(e0, .03); T_ = _nn(np.gradient(q, axis=0)); X = V3(1, 0, 0); ar = np.arange(14) * TAU / 14; an = lambda p, t, R: [p + (X * math.cos(a) + np.cross(t, X) * math.sin(a)) * R for a in ar]; A.loft(np.array([an(p, t, .030) for p, t in zip(q, T_)] + [an(q[-1], T_[-1], .0265), an(q[-1] - T_[-1] * .10, T_[-1], .0260)])[:, ::-1], "acero_oscuro", liso=60, bd=.1); A.poli3(np.array(an(q[-1] - T_[-1] * .10, T_[-1], .0260)), "hollin"); A.toro(q[-6], .031, .003, "acero", 14, 6, eje=T_[-6]); A.escape = (q[-1], T_[-1])
    A.loft(np.array([[(x, 1.36, -.40), (x, 1.02, -.42)] for x in (-.17, .17)])[::-1], "hollin", cerrado=False, bd=0)     # fondo oscuro sobre la salida de aire
def helice_av():
    """Bipala metalica con su cono. Origen en el plano de la helice; palas a lo largo de X. Gira en sentido horario vista desde la cabina (positivo alrededor de +Y)."""
    A = Masa(); r = np.array([.10, .15, .20, .27, .35, .44, .53, .62, .71, .79, .86, .91, .945, .96, .965]); cu = PchipInterpolator([.10, .20, .35, .55, .75, .90, .945, .96, .965], [.070, .100, .134, .142, .128, .108, .090, .062, .022])(r); es = PchipInterpolator([.10, .20, .35, .55, .75, .965], [.040, .026, .0165, .0120, .0090, .0055])(r); an = np.minimum(np.arctan2(1.42, TAU * r), 52 * RAD); x = np.array([0, .03, .12, .28, .48, .72, .92, 1]); al = np.array([.18, .55, .86, 1, .93, .64, .26, .10]); G = []
    for R, c, t, a in zip(r, cu, es, an):
        k = max(0, (.19 - R) / .09); S = np.concatenate([np.stack([x, al * (1 - k * .5)], 1), np.stack([x[::-1], np.array([.02, 0, 0, 0, 0, 0, .06, .10]) - k * .5 * al[::-1]], 1)]); q = (S[:, 0] - .42) * c; h = (S[:, 1] - .3) * t      # q: del borde de ataque al de fuga; h: hacia adelante (lomo)
        d, n = V3(0, -math.sin(a), math.cos(a)), V3(0, math.cos(a), math.sin(a)); G.append(V3(R, 0, 0) + q[:, None] * d + h[:, None] * n)
    G = np.array(G); m = lambda i, j: "pintura_roja" if i >= 11 else "esmalte_blanco" if i == 10 else "pintura_negra" if j >= 8 else "aluminio"; D = np.cross(G[5, 4] - G[5, 2], G[6, 3] - G[5, 3]); G = G if D[1] > 0 else G[:, ::-1]; m2 = m if D[1] > 0 else (lambda i, j: m(i, (14 - j) % 16))
    for a in (0, 180):
        with A.en(ry=a): A.loft(G, "aluminio", liso=38, bd=.10, mats=m2); A.poli3(G[-1], "pintura_roja")
    y = np.array([-.052, -.045, .0, .05, .10, .15, .20, .24, .27, .29, .298, .300]); R = np.array([.176, .180, .181, .175, .160, .139, .110, .081, .054, .029, .010, 0]); A.torno(list(zip(R, y)), ["librea.1"] * 11, 30, arista=30, eje=(0, 1, 0), bd=.04); A.torno([(0, -.055), (.150, -.055), (.176, -.052)], "aluminio", 36, eje=(0, 1, 0), bd=.05)
    for a in np.arange(12) * TAU / 12 + .26: d = V3(math.cos(a), 0, math.sin(a)); A.torno([(.0055, -.001), (.0052, .0012), (0, .0018)], "aluminio", 8, c=d * .1806 + V3(0, -.018, 0), eje=d, bd=0)
    for s_ in (1, -1): A.loft(np.array([[V3(s_ * (.168 + .006 * k), .0 + (.050 + .004 * k) * math.cos(a), (.040 + .004 * k) * math.sin(a)) for a in np.arange(14) * TAU / 14] for k in (0, 1)])[:, ::-s_ or 1], "plastico_negro", liso=60, bd=0)
    return A
def disco_av():
    """Disco liso para la helice girando rapido: dos caras, del cono a la punta."""
    A = Masa(); A.torno([(.965, .001), (.185, .001)], "vidrio", 48, eje=(0, 1, 0), bd=0); A.torno([(.185, -.001), (.965, -.001)], "vidrio", 48, eje=(0, 1, 0), bd=0); return A
def rueda_av(R, w, nariz=False):
    """Rueda de avion con eje X; cara de afuera hacia +X. Cubierta de tres canales, llanta partida con bulones y disco de freno adentro."""
    A = Masa(); h = w / 2; r = R * .50; per = [(r, -h * .62), (r + .010, -h * .74), (R * .72, -h * .98), (R * .86, -h * .97), (R * .955, -h * .74)]
    for c in (-.40, 0, .40): per += [(R * (.985 if c else .995), c * h * 1.0 - .009), (R * (.985 if c else .995) - .007, c * h - .005), (R * (.985 if c else .995) - .007, c * h + .005), (R * (.985 if c else .995), c * h + .009)]
    per += [(R * .955, h * .74), (R * .86, h * .97), (R * .72, h * .98), (r + .010, h * .74), (r, h * .62)]; A.torno(per, "goma", 30, arista=42, eje=(1, 0, 0), bd=.1); [A.torno([(R * q, s * h * .985), (R * q + .003, s * (h * .985 + .0014)), (R * q + .006, s * h * .985)][::s], "goma", 30, eje=(1, 0, 0), bd=0) for s in (1, -1) for q in (.74,)]
    f = [(r, h * .60), (r + .006, h * .70), (r - .004, h * .72), (r - .012, h * .52), (r * .80, h * .34), (r * .52, h * .30), (r * .46, h * .52), (r * .40, h * .66), (r * .30, h * .70), (0, h * .70)]; A.torno(f, ["esmalte_blanco"] * 6 + ["aluminio"] * 3, 26, arista=35, eje=(1, 0, 0), bd=.1); A.torno([(0, -h * .5), (r * .5, -h * .5), (r * .8, -h * .34), (r - .012, -h * .52), (r - .004, -h * .72), (r + .006, -h * .70), (r, -h * .60)], "esmalte_blanco", 26, arista=35, eje=(1, 0, 0), bd=.1)
    for a in np.arange(6) * TAU / 6: d = V3(0, math.cos(a), math.sin(a)); A.torno([(.0075, 0), (.0075, .006), (.004, .0066), (0, .0066)], "acero", 6, c=d * r * .66 + V3(h * .315, 0, 0), eje=(1, 0, 0), bd=0); e = V3(0, math.cos(a + .52), math.sin(a + .52)); A.torno([(.014, .0004), (0, .0004)], "hollin", 12, c=e * r * .67 + V3(h * .326, 0, 0), eje=(1, 0, 0), bd=0)
    A.torno([(.012, 0), (.011, .010), (.004, .013), (0, .013)], "aluminio_negro", 14, c=(h * .70, 0, 0), eje=(1, 0, 0), bd=0); A.barra(V3(h * .50, 0, r - .016), V3(h * .66, 0, r - .030), .004, "goma", 6)
    if not nariz: d0 = -h - .012; A.torno([(.045, d0 + .004), (R * .60, d0 + .004), (R * .60, d0 - .004), (.045, d0 - .004)], "inox_usado", 28, arista=30, eje=(1, 0, 0), bd=.1); A.torno([(.050, -h * .45), (.050, d0)][::-1], "acero_oscuro", 20, eje=(1, 0, 0), bd=0)
    return A
def tren_fijo(A):
    """Patas principales con su carenado, frenos y estribo; y la parte quieta de la pata de nariz."""
    for f in espejar(A):
        P = curva([(.30, -.285, -.545), (.52, -.310, -.690), (.88, -.352, -.945), (1.05, -.374, -1.058), (1.155, -.380, -1.098)], .02); T = _nn(np.gradient(P, axis=0)); x = np.array([0, .03, .10, .24, .42, .64, .84, 1]); z = .34 * 5 * (.2969 * np.sqrt(x) - .1260 * x - .3516 * x ** 2 + .2843 * x ** 3 - .1036 * x ** 4); S = np.concatenate([np.stack([x[::-1], -z[::-1]], 1), np.stack([x[1:-1], z[1:-1]], 1)]) - (.34, 0); G = []
        for k in np.unique(np.concatenate([np.linspace(0, 1, 15), [.05, .10]])): i = int(round(k * (len(P) - 1))); d = _n(V3(0, -1, 0) - T[i] * (-T[i, 1])); u = np.cross(d, T[i]); c = .155 - .070 * k + .10 * (1 - paso(0, .16, k)); h = 1.0 + .5 * (1 - paso(0, .16, k)); G.append(P[i] + d * (S[:, :1] * c) + u * (S[:, 1:] * c * h * .92))
        A.loft(np.array(G), "librea", liso=60, tapas=(False, True), bd=.05); A.cil(P[-1] - V3(.03, 0, 0), (1.205, -.380, -1.10), .020, "acero_oscuro", 14); A.torno([(.040, 0), (.040, .010), (.030, .014), (.020, .014)], "aluminio", 18, c=(1.140, -.38, -1.10), eje=(1, 0, 0), bd=.1)
        c = V3(1.27 - .0775 - .012, -.38, -1.10); d = _n(V3(0, .80, .42)); q = np.cross((1, 0, 0), d)      # pinza de freno sobre el disco
        with A.en(M=np.block([[np.stack([q, d, V3(-1, 0, 0) * -1 * np.sign(np.cross(q, d)[0])], 1), (c + d * .112)[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]])): A.bloque((0, 0, 0), (.095, .050, .052), "aluminio", ch=.006); A.cil((-.022, 0, -.034 * np.sign(np.cross(q, d)[0])), (-.022, 0, -.024), .017, "aluminio", 14); A.cil((.022, 0, -.034 * np.sign(np.cross(q, d)[0])), (.022, 0, -.024), .017, "aluminio", 14)
        A.tubo([c + d * .10 + V3(-.03, 0, 0), c + V3(-.055, .05, .10), P[int(len(P) * .86)] + V3(0, .040, .012), P[int(len(P) * .5)] + V3(0, .056, .010), P[int(len(P) * .12)] + V3(0, .09, .02)], .0045, "goma", 6, .04)
        i = int(len(P) * .30); A.bloque(P[i] + V3(.02, .0, .040), (.13, .115, .006), "goma", ch=.002); A.bloque(P[i] + V3(.02, .0, .028), (.05, .07, .022), "librea", ch=.002)
    a, b = V3(0, 1.10, -.55), V3(0, 1.30, -1.14); e = _n(b - a); A.cil(a - e * .08, a + e * .27, .036, "esmalte_blanco", 20); A.torno([(.036, 0), (.044, .004), (.044, .030), (.036, .034)], "aluminio", 20, c=a + e * .235, eje=e, bd=.1); A.torno([(.036, 0), (.043, .004), (.043, .022), (.036, .026)], "aluminio", 20, c=a + e * .045, eje=e, bd=.1)
    for z in (.0, .10): A.viga(a + e * z, a + e * z + V3(0, -.115, .010), .10, .018, "acero_oscuro")
    for x in (-1, 1): A.barra(a + e * .22 + V3(x * .045, .0, 0), V3(x * .13, 1.0, -.50), .006, "acero", 8); A.barra(a + e * .25 + V3(x * .040, -.02, 0), V3(x * .085, 1.0, -.545), .0045, "acero", 6)
EN = (V3(0, 1.10, -.55), V3(0, 1.30, -1.14))      # eje de la pata de nariz: pasa por el eje de la rueda, asi doblar no la corre
def nariz_av():
    """Parte que dobla de la pata de nariz: vastago cromado, tijera y horquilla. Origen sobre el eje de giro, donde sale del cilindro."""
    A = Masa(); a, b = EN; e = _n(b - a); O = a + e * .27; q = lambda t, y=0, x=0: a + e * t + V3(x, 0, 0) + np.cross(e, (1, 0, 0)) * y - O; L_ = np.linalg.norm(b - a); A.cil(q(.262), q(.42), .0265, "cromado", 20); A.torno([(.030, 0), (.034, .004), (.034, .050), (.026, .062), (0, .062)], "aluminio", 20, c=q(.385), eje=e, bd=.1); s_ = np.sign(np.cross(e, (1, 0, 0))[1]) * -1
    for x in (-.022, .022): A.viga(q(.262, s_ * .030, x), q(.335, s_ * .095, x), .008, .024, "aluminio"); A.viga(q(.418, s_ * .030, x), q(.335, s_ * .095, x), .008, .024, "aluminio")
    A.cil(q(.335, s_ * .095, -.034), q(.335, s_ * .095, .034), .008, "acero", 10); A.cil(q(.262, s_ * .032, -.034), q(.262, s_ * .032, .034), .008, "acero", 10); A.cil(q(.418, s_ * .032, -.034), q(.418, s_ * .032, .034), .008, "acero", 10)
    for x in (-1, 1): P = [q(.420, 0, x * .010), q(.424, 0, x * .060), q(.440, 0, x * .083), q(.470, 0, x * .088), q(L_ - .02, 0, x * .086), q(L_ + .022, 0, x * .085)]; w = [.050, .052, .050, .046, .042, .036]; n = np.cross(e, (1, 0, 0)); P = np.array(P); T = _nn(np.gradient(P, axis=0)); A.loft(np.array([[p + n * u * k + np.cross(t, n) * v for u, v in ((-.5, -.005), (.5, -.005), (.5, .005), (-.5, .005))] for p, k, t in zip(P, w, T)]), "esmalte_blanco", liso=35, tapas=(True, True), bd=.1)
    A.cil(q(L_, 0, -.098), q(L_, 0, .098), .010, "acero", 12); [A.torno([(.017, 0), (.017, .010), (.008, .012), (0, .012)], "acero", 6, c=q(L_, 0, x * .092), eje=(x, 0, 0), bd=0) for x in (-1, 1)]; return A, O, -e

# ----------------------------------------------------------------- cabina del avion
OA = V3(-.28, .02, .55); PP = V3(0, .600, .080); EP, UP = V3(0, -math.cos(6 * RAD), math.sin(6 * RAD)), V3(0, math.sin(6 * RAD), math.cos(6 * RAD))      # ojo del piloto y marco del tablero
MP = np.block([[np.stack([V3(1, 0, 0), UP, EP], 1), PP[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]); tp = lambda x, y, z=0.0: PP + V3(x, 0, 0) + UP * y + EP * z
IN = dict(vel=(-.376, .104), horizonte=(-.280, .104), alt=(-.184, .104), viraje=(-.376, .007), rumbo=(-.280, .007), vert=(-.184, .007), rpm=(-.158, -.089)); RI = .0395
YV = (.395, .068)      # volantes: y de la maza y altura sobre el tablero (hacia abajo)
SA, SB, GRIS = "cuero_marron", "tela_gris", "plastico_gris"
def arco(A, c, e, u, r0, r1, a0, a1, m, n=10, z=.0007):
    """Sector de corona pintado en una esfera, entre dos angulos (grados desde las 12, antihorario)."""
    x = np.cross(u, e); a = np.radians(90 + np.linspace(a0, a1, n + 1)); P = lambda r, k: c + (x * math.cos(a[k]) + u * math.sin(a[k])) * r + e * z
    for k in range(n): q = [P(r0, k), P(r1, k), P(r1, k + 1), P(r0, k + 1)]; A.cuad(*(q if a1 > a0 else q[::-1]), m, n=tuple(e))
def instrumentos(A):
    """Los seis clasicos, el cuentavueltas y los chicos de motor, con sus tornillos. Las agujas van aparte."""
    C_ = {k: tp(*v, .001) for k, v in IN.items()}; es = lambda k, *a, **q: esfera_reloj(A, C_[k], RI, EP, UP, *a, aro="aluminio_negro", **q)
    es("vel", [(i / 32, .0064 if i % 4 == 0 else .0048 if i % 2 == 0 else .0030, .0012 if i % 2 == 0 else .0007) for i in range(33)], [(i / 8, str(i * 20)) for i in range(1, 9)], "NUDOS", 0, -320, .66, .0058, chico=.0040); g = lambda v: -2.0 * v
    for a, b, m, q, w in ((33, 85, "esmalte_blanco", .80, .84), (47, 129, "pintura_verde", .925, .965), (129, 158, "pintura_amarilla", .925, .965), (157.4, 159.0, "pintura_roja", .84, .97)): arco(A, C_["vel"], EP, UP, RI * w * .955, RI * q * .955, g(a), g(b), m, 14 if b - a > 20 else 1, .0009)
    es("alt", [(i / 50, .0062 if i % 5 == 0 else .0036, .0013 if i % 5 == 0 else .0007) for i in range(50)], [(i / 10, str(i)) for i in range(10)], "PIES", 0, -360, .66, .0080, chico=.0036); c = C_["alt"]; X = V3(1, 0, 0)
    with A.en(M=marco_pared(c + X * .0165 + EP * .0004, EP)): A._poli([(-.0060, -.0030), (.0060, -.0030), (.0060, .0030), (-.0060, .0030)], .0003, 1, "pintura_gris_osc")
    planas(A, "1013", c + X * .0165 + EP * .0006, EP, .0032, "esmalte_blanco", arriba=UP); planas(A, "ALT", c + UP * .0135, EP, .0040, "esmalte_blanco", .0006, arriba=UP)
    es("vert", [(i / 40, .0062 if i % 10 == 0 else .0048 if i % 5 == 0 else .0030, .0012 if i % 5 == 0 else .0007) for i in range(41)], [(i / 8, str(abs(i - 4) * 5)) for i in range(9) if i not in (0,)], "", 260, -80, .64, .0062); planas(A, "SUBE", C_["vert"] + UP * .0110 - X * .006, EP, .0036, "esmalte_blanco", .0006, arriba=UP); planas(A, "BAJA", C_["vert"] - UP * .0110 - X * .006, EP, .0036, "esmalte_blanco", .0006, arriba=UP); planas(A, "x100 PIES/MIN", C_["vert"] + X * .0125, EP, .0024, "esmalte_blanco", .0006, ancho=.017, arriba=UP)
    es("rpm", [(i / 35, .0064 if i % 5 == 0 else .0036, .0013 if i % 5 == 0 else .0007) for i in range(36)], [(i / 7, str(i * 5)) for i in range(8)], "RPM x100", 125, -125, .66, .0066, chico=.0036); g = lambda v: 125 - 250 * v / 3500; arco(A, C_["rpm"], EP, UP, RI * .92, RI * .885, g(2100), g(2700), "pintura_verde", 8, .0009); arco(A, C_["rpm"], EP, UP, RI * .92, RI * .80, g(2690), g(2725), "pintura_roja", 1, .0009)
    # coordinador de viraje: avioncito y bolita
    c = C_["viraje"]; es("viraje", [], [], "", 0, 0)
    with A.en(M=np.block([[MP[:3, :3], c[:, None]], [MP[3:]]])):
        for a in (0, -22, 180, 202):
            with A.en(rz=a): A.cuad((.0250, -.0011, .0008), (.0340, -.0011, .0008), (.0340, .0011, .0008), (.0250, .0011, .0008), "esmalte_blanco", n=(0, 0, 1))
        A.losa([(-.0235, .0012), (-.0235, -.0006), (-.004, -.0022), (.004, -.0022), (.0235, -.0006), (.0235, .0012), (.0030, .0028), (.0012, .0088), (-.0012, .0088), (-.0030, .0028)], .0022, .0034, "esmalte_blanco", tapas="+", bd=0)
        A.losa(sRR(.036, .0085, .0040, 3), .0004, .0012, "esmalte_blanco", tapas="+"); [A.cuad((x - .0004, -.0042, .0014), (x + .0004, -.0042, .0014), (x + .0004, .0042, .0014), (x - .0004, .0042, .0014), "pintura_negra", n=(0, 0, 1)) for x in (-.0048, .0048)]; A.torno([(.0036, .0013), (.0026, .0026), (0, .0032)], "pintura_negra", 14, bd=0)
    planas(A, "I", c + V3(-.0265, 0, 0) - UP * .0125, EP, .0046, "esmalte_blanco", .0008, arriba=UP); planas(A, "D", c + V3(.0265, 0, 0) - UP * .0125, EP, .0046, "esmalte_blanco", .0008, arriba=UP); planas(A, "2 MIN", c - UP * .0265, EP, .0036, "esmalte_blanco", .0008, arriba=UP)
    # marco del horizonte: aro con escala de inclinacion y avioncito fijo; el disco va aparte, atras
    c = C_["horizonte"]
    with A.en(M=np.block([[MP[:3, :3], c[:, None]], [MP[3:]]])):
        A.torno([(RI * 1.045, -.006), (RI * 1.045, .0050), (RI * 1.005, .0068), (RI * .965, .0050), (RI * .955, .0022), (RI * .86, .0018), (RI * .855, -.0070)], ["aluminio_negro"] * 4 + ["plastico_negro"] * 2, 40, arista=50, bd=0)
        for a in (0, 10, 20, 30, 60, 90, -10, -20, -30, -60, -90): w, l = (.0009, .0040) if a in (0, 30, 60, 90, -30, -60, -90) else (.0006, .0026); q = (90 + a) * RAD; d, t = V3(math.cos(q), math.sin(q), 0), V3(-math.sin(q), math.cos(q), 0); r0 = RI * .868; A.cuad(*(V3(0, 0, .0026) + d * x + t * y for x, y in ((r0, -w), (r0 + l, -w), (r0 + l, w), (r0, w))), "esmalte_blanco", n=(0, 0, 1))
        for f in (1, -1): A.cuad(*((V3(x * f, y, .0002) for x, y in (((.0075, -.0009), (.0225, -.0009), (.0225, .0009), (.0075, .0009)) if f > 0 else ((.0225, -.0009), (.0075, -.0009), (.0075, .0009), (.0225, .0009))))), "pintura_naranja", n=(0, 0, 1))
        A.torno([(.0017, 0), (0, .0008)], "pintura_naranja", 10, bd=0); A._poli([(-.0016, -.0335), (.0016, -.0335), (.0006, -.0050), (-.0006, -.0050)], .0000, 1, "plastico_negro")
    # rumbo: aro con el indice; la tarjeta gira aparte
    c = C_["rumbo"]
    with A.en(M=np.block([[MP[:3, :3], c[:, None]], [MP[3:]]])):
        A.torno([(RI * 1.045, -.006), (RI * 1.045, .0050), (RI * 1.005, .0068), (RI * .965, .0050), (RI * .955, .0002)], "aluminio_negro", 40, arista=50, bd=0); A.torno([(RI * .955, .0002), (0, .0002)], "plastico_negro", 32, bd=0); A._poli([(-.0024, RI * .95), (0, RI * .84), (.0024, RI * .95)], .0040, 1, "pintura_naranja"); A.losa([(-.0009, -.014), (.0009, -.014), (.0009, -.003), (.0100, -.0045), (.0100, -.0025), (.0009, .0030), (.0009, .0125), (0, .0150), (-.0009, .0125), (-.0009, .0030), (-.0100, -.0025), (-.0100, -.0045), (-.0009, -.003)], .0036, .0044, "pintura_naranja", tapas="+")
    # tornillos y perillas de ajuste
    for k, c in C_.items(): [A.torno([(.0030, -.0002), (.0020, .0014), (0, .0016)], "acero", 6, c=c + (V3(1, 0, 0) * x + UP * y) * .0365, eje=EP, bd=0) for x in (-1, 1) for y in (-1, 1)]
    for k, x in (("alt", -1), ("horizonte", 1), ("rumbo", -1), ("rumbo", 1)): A.torno([(.0055, -.001), (.0055, .010), (.0048, .0125), (0, .0125)], "plastico_negro", 12, c=C_[k] + (V3(x, 0, 0) - UP) * .0290, eje=EP, bd=0)
    # chicos de motor: nafta, aceite, amperimetro y vacio
    for (x, y), t, v in zip(((.200, .128), (.262, .128), (.324, .128), (.200, .062), (.262, .062), (.324, .062)), ("NAFTA I", "NAFTA D", "ACEITE °C", "ACEITE BAR", "AMP", "VACIO"), (.72, .66, .45, .60, .52, .55)):
        c = tp(x, y, .001); esfera_reloj(A, c, .0235, EP, UP, [(i / 8, .0046 if i % 4 == 0 else .0030, .0009) for i in range(9)], [(0, "0" if t[0] != "A" else "-"), (1, "1" if t[0] == "N" else "+")], "", 60, -60, .62, .0044, aro="aluminio_negro"); planas(A, t, c - UP * .0095, EP, .0034, "esmalte_blanco", .0006, arriba=UP); arco(A, c, EP, UP, .0235 * .93, .0235 * .86, -5, -50, "pintura_verde", 5, .0009); a = (90 + 60 - 120 * v) * RAD; d = V3(1, 0, 0) * math.cos(a) + UP * math.sin(a); n = np.cross(EP, d); o = c - UP * .002 + EP * .0014; A.cuad(o - n * .0010 - d * .004, o + d * .0165 - n * .0002, o + d * .0165 + n * .0002, o + n * .0010 - d * .004, "esmalte_blanco", n=tuple(EP)); A.torno([(.0030, .0008), (.0030, .0020), (0, .0024)], "plastico_negro", 10, c=c - UP * .002, eje=EP, bd=0)
def equipos(A):
    """Columna de radios: audio, navegador con mapa, dos comunicaciones y respondedor."""
    x0, w = .055, .165
    with A.en(M=MP):
        A.bloque((x0, .017, .001), (w + .014, .312, .004), "plastico_negro")
        def caja(y, h): A.bloque((x0, y, .006), (w, h, .012), "aluminio_negro", ch=.0022, bd=0)
        def perilla(x, y, r=.0075, l=.014): A.torno([(r * 1.25, .011), (r * 1.2, .0125), (r, .013), (r * .96, .012 + l), (r * .8, .0135 + l), (0, .0135 + l)], "plastico_negro", 10, c=(x, y, 0), bd=0); A.cuad((x - .0005, y + r * .15, .0137 + l), (x + .0005, y + r * .15, .0137 + l), (x + .0005, y + r * .75, .0137 + l), (x - .0005, y + r * .75, .0137 + l), "esmalte_blanco", n=(0, 0, 1))
        def vent(x, y, a, h): A._poli([(x - a / 2, y - h / 2), (x + a / 2, y - h / 2), (x + a / 2, y + h / 2), (x - a / 2, y + h / 2)], .0124, 1, "plastico_negro")
        caja(.157, .030); [A.bloque((x0 - .060 + i * .0150, .157, .0130), (.0110, .0095, .0040), "plastico_gris", ch=.001) for i in range(8)]; [A._poli([(x0 - .0628 + i * .0150, .1606), (x0 - .0572 + i * .0150, .1606), (x0 - .0572 + i * .0150, .1614), (x0 - .0628 + i * .0150, .1614)], .0152, 1, "led_verde" if i in (0, 3) else "plastico_negro") for i in range(8)]; perilla(x0 + .069, .157, .0060)
        caja(.079, .120); vent(x0 - .004, .082, .124, .098); z = .0128      # navegador
        for P, e_, m in (([(-.050, -.030), (-.022, -.004), (-.008, .020), (.030, .036)], .0016, "led_rojo"), ([(-.060, .018), (-.030, .024), (.004, .010), (.040, .016)], .0007, "pantalla"), ([(-.044, -.044), (-.012, -.030), (.020, -.034), (.044, -.020)], .0007, "pantalla"), ([(.010, -.044), (.016, -.010), (.006, .022), (.012, .044)], .0006, "pantalla")):
            q = np.array(P) + (x0 - .006, .082); [A.cuad(*(V3(*(p + o), z) for p, o in ((a, -n), (b, -n), (b, n), (a, n))), m, n=(0, 0, 1)) for a, b in zip(q[:-1], q[1:]) for n in [np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a) * e_ / 2]]
        c = np.array([x0 - .016, .072]); A._poli([tuple(c + q) for q in ((-.0055, -.0010), (-.0008, .0004), (-.0008, -.0040), (.0008, -.0040), (.0008, .0004), (.0055, -.0010), (.0010, .0030), (0, .0058), (-.0010, .0030))], z + .0002, 1, "esmalte_blanco"); [perilla(x0 + sx * .0735, .036, .0068) for sx in (-1, 1)]; [A.bloque((x0 + .0715, .118 - i * .0135, .0128), (.0120, .0080, .0032), "plastico_gris", ch=.001) for i in range(5)]
        for i, (y, fr) in enumerate(((-.007, ("118.10", "121.50")), (-.056, ("113.30", "110.90")))): caja(y, .046); vent(x0 - .004, y + .004, .104, .026); [perilla(x0 + sx * .068, y - .004, .0078) for sx in (-1, 1)]; [A.bloque((x0 - .036 + j * .0215, y - .0165, .0128), (.0140, .0052, .0030), "plastico_gris", ch=.001) for j in range(4)]
        caja(-.104, .046); vent(x0 - .010, -.099, .070, .022); [A.bloque((x0 - .058 + j * .0155, -.1205, .0128), (.0115, .0060, .0030), "plastico_gris", ch=.001) for j in range(8)]; perilla(x0 + .062, -.099, .0080)
    e = EP * .0128
    for y, fr in ((-.003, ("118.10", "121.50")), (-.052, ("113.30", "110.90"))): [planas(A, t, tp(x0 - .004 + sx * .026, y) + e, EP, .0125, "led_ambar", arriba=UP, ancho=.042) for sx, t in zip((-1, 1), fr)]
    planas(A, "1200", tp(x0 - .010, -.099) + e, EP, .0135, "led_ambar", arriba=UP); planas(A, "ALT", tp(x0 + .033, -.094) + e, EP, .0050, "led_verde", arriba=UP); planas(A, "095°  104 kt  12.4 nm", tp(x0 - .004, .126) + e, EP, .0062, "pantalla", arriba=UP, ancho=.112); planas(A, "CHM", tp(x0 + .026, .108) + e, EP, .0055, "led_verde", arriba=UP); planas(A, "NAV", tp(x0 - .054, .040) + e, EP, .0055, "pantalla", arriba=UP)
def tablero_av(A, F):
    """Tablero completo: placa, visera, instrumentos, radios, guantera, llaves, mandos de potencia, aireadores y compas."""
    X = V3(1, 0, 0); hz = [(IN["horizonte"][0] + .0365 * math.cos(a), IN["horizonte"][1] + .0365 * math.sin(a)) for a in np.arange(28) * TAU / 28]; con = [(-.500, -.138), (.500, -.138)] + [(x, .188 - .046 * (x / .48) ** 4) for x in (.50, .47, .43, .38, .30, .0, -.30, -.38, -.43, -.47, -.50)]      # arriba sigue la caida de la visera
    with A.en(M=MP):
        A.losa(con, -.005, 0, GRIS, "plastico_negro", agujeros=[hz], tapas="+", bd=0); A.losa(redondear([(-.434, -.044), (-.136, -.044), (-.136, .156), (-.434, .156)], .02, 3), .0, .0006, "plastico_negro", agujeros=[hz], tapas="+", bd=0)
        A.losa(redondear([(.158, .026), (.366, .026), (.366, .160), (.158, .160)], .012, 3), 0, .0008, "plastico_negro", tapas="+", bd=0)
        # guantera con su cerradura
        A.losa(redondear([(.160, -.128), (.386, -.128), (.386, .008), (.160, .008)], .012, 3), 0, .006, GRIS, "plastico_negro", tapas="+", bd=0); A.torno([(.011, .005), (.011, .008), (.008, .0095), (0, .0095)], "aluminio", 16, c=(.273, -.012, 0), bd=0)
        # paquete de abajo: llaves, fusibles y mandos
        A.losa(redondear([(-.470, -.212), (.470, -.212), (.470, -.140), (-.470, -.140)], .012, 3), -.004, .012, "plastico_negro", bd=0)
        for i, (x, m) in enumerate(((-.330, "plastico_rojo"), (-.312, "plastico_rojo"), (-.285, "plastico_blanco"), (-.262, "plastico_blanco"), (-.239, "plastico_blanco"), (-.216, "plastico_blanco"), (-.193, "plastico_blanco"))):
            A.bloque((x, -.170, .0125), (.0165, .030, .002), "aluminio_negro")
            with A.en(t=(x, -.170, .0145), rx=9 if i in (0, 1, 2, 5) else -9): A.bloque((0, 0, .001), (.0125, .0250, .0065), m, ch=.0015)
        for i in range(9): c = (-.330 + i * .0170, -.200, 0); A.torno([(.0048, .012), (.0048, .0128), (.0036, .0132), (.0034, .0185), (0, .0190)], ["aluminio", "aluminio", "plastico_negro", "plastico_negro"], 8, c=c, bd=0)
        A.torno([(.0150, .012), (.0150, .0150), (.0110, .0165), (.0110, .0200), (0, .0200)], "aluminio", 20, c=(-.405, -.172, 0), bd=0); A.bloque((-.405, -.172, .0290), (.0035, .010, .020), "aluminio"); A.bloque((-.405, -.172, .0450), (.0040, .022, .020), "plastico_negro", ch=.001); A.tubo([(-.405, -.180, .046), (-.402, -.196, .050), (-.400, -.232, .044)], .0012, "aluminio", 5, .004); A.losa([(-.411, -.262), (-.389, -.262), (-.386, -.232), (-.414, -.232)], .042, .0455, "cuero_marron")      # llave con llavero
        # mezcla (roja) y calor al carburador; el acelerador va aparte
        for x, m, l, r in ((.092, "plastico_rojo", .040, .0145), (-.030, "plastico_negro", .034, .0110)): A.torno([(.0130, .012), (.0130, .0170), (.0090, .0190), (.0055, .0190)], "aluminio", 16, c=(x, -.176, 0), bd=0); A.cil((x, -.176, .012), (x, -.176, .012 + l), .0036, "cromado", 10); A.torno([(.0050, .010 + l), (r, .013 + l), (r * 1.04, .018 + l), (r * .92, .026 + l), (r * .5, .0285 + l), (0, .0290 + l)], m, 18, c=(x, -.176, 0), bd=0)
        A.torno([(.0160, .012), (.0160, .0180), (.0110, .0205), (.0060, .0205)], "aluminio", 20, c=(.032, -.176, 0), bd=0)
        # flaps: ranura con topes y su perilla con forma de ala
        A.losa(redondear([(.150, -.208), (.205, -.208), (.205, -.143), (.150, -.143)], .006, 2), .012, .0145, "aluminio_negro", tapas="+", bd=0); A.losa(redondear([(.166, -.203), (.173, -.203), (.173, -.148), (.166, -.148)], .003, 2), .0145, .0150, "hollin", tapas="+"); A.viga((.1695, -.156, .010), (.1695, -.156, .040), .0045, .0045, "aluminio"); A.losa([(.1560, -.1625), (.1600, -.1500), (.1860, -.1530), (.1860, -.1575)], .036, .046, "plastico_blanco", bd=0)
    for i in range(4): planas(A, ("0", "10", "20", "30")[i], tp(.190, -.154 - i * .0145, .0148), EP, .0052, "esmalte_blanco", arriba=UP)
    L_ = lambda t, x, y, h=.0040, z=.0122, m="esmalte_blanco", **k: planas(A, t, tp(x, y, z), EP, h, m, arriba=UP, **k); L_("MASTER", -.321, -.151); L_("BOMBA", -.285, -.151, .0032); L_("BALIZA", -.262, -.151, .0032); L_("ATERR", -.239, -.151, .0032); L_("NAV", -.216, -.151, .0032); L_("DESTELLO", -.193, -.151, .0032, ancho=.018); L_("MAGNETOS", -.405, -.150, .0036); L_("ACELERADOR", .032, -.150, .0036); L_("MEZCLA", .092, -.150, .0036); L_("CALOR CARB", -.030, -.150, .0036); L_("FLAPS", .178, -.1475, .0034, .0148)
    L_("CH-417", .262, .176, .0110, .0004, ancho=.07); L_("PROHIBIDO FUMAR", .400, .100, .0050, .0004, ancho=.055); L_("VNE 160  VA 99  VFE 85", -.285, .170, .0052, .0004); instrumentos(A); equipos(A)
    # bujes de los volantes
    for f in (1, -1): A.torno([(.027, 0), (.027, .004), (.020, .012), (.0135, .014)], "plastico_negro", 20, c=tp(f * .280, -YV[1], 0), eje=(0, -1, 0), bd=0)
    # aireadores de la esquina
    for f in (1, -1): c = tp(f * .432, -.088, 0); A.torno([(.034, 0), (.034, .006), (.028, .010), (.026, .002), (0, .001)], ["plastico_negro"] * 3 + ["hollin"], 18, c=c, eje=EP, bd=0); [A.viga(c + EP * .005 - X * math.sqrt(max(1e-6, .026 ** 2 - y * y)) + UP * y, c + EP * .005 + X * math.sqrt(max(1e-6, .026 ** 2 - y * y)) + UP * y, .001, .007, "plastico_negro", arriba=UP) for y in (-.017, -.0085, 0, .0085, .017)]
    # visera: del borde curvo hasta el pie del parabrisas
    pie = F(filo_plano(F, .845, .300, .235, .600))[0]; xs = np.array([0, .10, .20, .28, .35, .41, .455, .480]); y1 = np.interp(xs, pie[:, 0], pie[:, 1]) - .013; z1 = np.interp(xs, pie[:, 0], pie[:, 2]) - .001; cae = .046 * (xs / .48) ** 4; G = []
    for x, a, b, d in zip(xs, y1, z1, cae): y0 = .546 + .012 * (x / .48) ** 3; G.append([(x, .612, .262 - d), (x, y0 + .020, .255 - d), (x, y0 + .004, .258 - d), (x, y0, .266 - d), (x, y0 + .005, .276 - d), (x, y0 + .022, .2835 - d), (x, y0 + (a - y0) * .45, .292 - d * .9), (x, y0 + (a - y0) * .75, (b + .292 - d) / 2 + .002), (x, a, b)])
    for f in espejar(A): A.loft(np.array(G), DURO, cerrado=False, liso=60, bd=0)
    # compas sobre la visera
    c = V3(0, .640, .342); A.bloque(c - V3(0, 0, .047), (.036, .040, .012), "plastico_negro", ch=.003); A.bloque(c - V3(0, 0, .034), (.014, .016, .024), "plastico_negro"); A.loft(np.array([[(x * k, c[1] + y, c[2] + z * k2) for x, z in sRR(.074, .058, .014, 3)] for y, k, k2 in ((-.032, .92, .92), (-.028, 1, 1), (.020, 1, 1), (.030, .80, .80))]), "plastico_negro", liso=50, bd=0); A.poli3([(x * .80, c[1] + .030, c[2] + z * .80) for x, z in sRR(.074, .058, .014, 3)][::-1], "plastico_negro"); ve = sRR(.052, .027, .005, 3)
    with A.en(M=marco_pared(c - V3(0, .032, 0), (0, -1, 0))):
        A.losa([(x * .92, y * .92) for x, y in sRR(.074, .058, .014, 3)], -.050, 0, "plastico_negro", agujeros=[ve], tapas="+", bd=0); A._poli(ve, -.050, 1, "hollin"); A.torno([(.0045, 0), (.0045, .0010), (.0025, .0016), (0, .0016)], "aluminio", 10, c=(-.027, -.021, 0), bd=0); A.torno([(.0045, 0), (.0045, .0010), (.0025, .0016), (0, .0016)], "aluminio", 10, c=(.027, -.021, 0), bd=0)      # los dos tornillos con que se lo corrige
        A.losa([(-.0005, -.0135), (.0005, -.0135), (.0005, .0135), (-.0005, .0135)], -.0022, -.0012, "pintura_naranja", tapas="+", bd=0)      # linea de fe
def rosa_compas():
    """La rosa que flota adentro del compas: se lee del lado del piloto, que es el de atras, asi que los numeros crecen hacia la izquierda. Eje hacia arriba, con el norte mirando a -Y."""
    A = Masa(); r, h = .0235, .0118; A.torno([(0, -h), (r, -h), (r, h), (0, h)], "plastico_negro", 48, bd=0)
    for k in range(36):
        a = (-90 - k * 10) * RAD; d = V3(math.cos(a), math.sin(a), 0); s = V3(-d[1], d[0], 0); l = .0062 if k % 3 == 0 else .0042; P = lambda x, z: tuple(d * (r + .00035) + s * x + V3(0, 0, z)); A.cuad(P(-.00036, -h + .0006), P(.00036, -h + .0006), P(.00036, -h + l), P(-.00036, -h + l), "esmalte_blanco", n=tuple(d))
        a2 = a - 5 * RAD; d2 = V3(math.cos(a2), math.sin(a2), 0); s2 = V3(-d2[1], d2[0], 0); P2 = lambda x, z: tuple(d2 * (r + .00035) + s2 * x + V3(0, 0, z)); A.cuad(P2(-.00024, -h + .0006), P2(.00024, -h + .0006), P2(.00024, -h + .0030), P2(-.00024, -h + .0030), "esmalte_blanco", n=tuple(d2))
        if k % 3 == 0: planas(A, ("N", "3", "6", "E", "12", "15", "S", "21", "24", "O", "30", "33")[k // 3], tuple(d * r + V3(0, 0, .0035)), tuple(d), .0098 if k % 9 == 0 else .0082, "esmalte_blanco", .0007, arriba=(0, 0, 1))
    return A
def volante_av():
    """Volante del avion: columna, maza y dos cuernos. Centro en la maza, eje hacia el piloto (-Y)."""
    A = Masa(); A.cil((0, .010, 0), (0, .430, 0), .0125, "cromado", 16); A.torno([(.021, -.040), (.024, -.034), (.024, -.012), (.018, -.004)], "plastico_negro", 18, eje=(0, -1, 0), bd=0)
    sec = lambda P, a, b: [(lambda p, t, n: [p + n * (a_ * math.cos(q)) + V3(0, 1, 0) * (b_ * math.sin(q)) for q in np.arange(12) * TAU / 12])(p, t, _n(np.cross(t, (0, 1, 0)))) for p, t, a_, b_ in zip(P, _nn(np.gradient(P, axis=0)), a, b)]
    for f in (1, -1):
        P = curva([(.0, 0, -.004), (.055, 0, -.012), (.105, -.004, -.018), (.140, -.010, .006), (.149, -.016, .045), (.146, -.020, .085), (.134, -.022, .112)], .019); P[:, 0] *= f; s_ = np.linspace(0, 1, len(P)); G = np.array(sec(P, np.interp(s_, [0, .3, .5, .62, .9, 1], [.018, .0125, .0125, .0150, .0150, .0100]), np.interp(s_, [0, .3, .5, .62, .9, 1], [.016, .0115, .0120, .0165, .0165, .0120]))); G = G[:, ::-1] if f < 0 else G; A.loft(G, "plastico_negro", liso=62, bd=0); A.poli3(G[-1], "plastico_negro")
        for k in (.62, .75, .88): i = int(round(k * (len(P) - 1))) - 1; t = _n(P[i + 1] - P[i]); A.toro(P[i], .0158, .0014, "plastico_negro", 12, 3, eje=t)
    c = lambda w, h, y: [(w * math.copysign(abs(math.cos(a)) ** .7, math.cos(a)), y, h * math.copysign(abs(math.sin(a)) ** .7, math.sin(a)) - .004) for a in np.arange(20) * TAU / 20]; Q = [c(.036, .027, .014), c(.044, .034, .004), c(.044, .034, -.014), c(.038, .028, -.022), c(.0, .0, -.0235)]; A.loft(np.array(Q[:4]), "plastico_negro", liso=50, bd=0); A.poli3(Q[3], "plastico_negro"); A.poli3(Q[0][::-1], "plastico_negro"); A.torno([(.0150, -.0005), (.0145, .0012), (.0, .0014)], "aluminio", 20, c=(0, -.0220, -.004), eje=(0, -1, 0), bd=0); planas(A, "CH", (0, -.0236, -.004), (0, -1, 0), .011, "pintura_negra", arriba=(0, 0, 1))
    A.torno([(.0068, -.002), (.0066, .0040), (.0, .0048)], "plastico_rojo", 14, c=(-.137, -.0365, .100), eje=(0, -1, .1), bd=0); A.bloque((.137, -.0360, .098), (.0085, .006, .020), "plastico_gris", ch=.002); return A
def acelerador_av():
    """Acelerador de embolo: origen en la tapa del tablero, tirado hacia el piloto (ralenti)."""
    A = Masa(); A.cil((0, .120, 0), (0, -.082, 0), .0042, "cromado", 12); A.torno([(.0065, .076), (.0185, .082), (.0200, .088), (.0195, .095), (.0140, .101), (0, .1025)], "plastico_negro", 22, eje=(0, -1, 0), bd=0); A.torno([(.0075, .1021), (0, .1029)], "plastico_gris", 14, eje=(0, -1, 0), bd=0); return A
def tarjeta_rumbo():
    """Rosa del indicador de rumbo, con el norte a las 12. Origen en el centro."""
    A = Masa(); R = RI * .945; u, e = UP, EP; X = V3(1, 0, 0); A.torno([(R, .0010), (0, .0010)], "plastico_negro", 40, eje=tuple(EP), bd=0)
    for i in range(72): a = (90 - i * 5) * RAD; d = X * math.cos(a) + u * math.sin(a); t = np.cross(e, d); l, w = (.0054, .00055) if i % 2 == 0 else (.0030, .00035); A.cuad(*(e * .0014 + d * x + t * y for x, y in ((R - l, -w), (R, -w), (R, w), (R - l, w))), "esmalte_blanco", n=tuple(e))
    for i in range(12): a = -i * 30; d = X * math.cos((90 + a) * RAD) + u * math.sin((90 + a) * RAD); planas(A, ("N", "3", "6", "E", "12", "15", "S", "21", "24", "O", "30", "33")[i], d * R * .72, e, .0068 if i % 3 == 0 else .0056, "esmalte_blanco", .0014, arriba=d)
    return A
def disco_horizonte():
    """Cielo y tierra del horizonte artificial, con escala de cabeceo. Origen en el centro; va detras del marco."""
    A = Masa(); R = .0455; X = V3(1, 0, 0); P = lambda x, y, z=0.0: X * x + UP * y + EP * z; n = 20
    for s, m in ((1, "pintura_celeste"), (-1, "cuero_marron")): q = [P(R * math.cos(s * math.pi * k / n), R * math.sin(s * math.pi * k / n)) for k in range(n + 1)]; A.poli3(q if s > 0 else q[::-1], "plastico_azul" if s > 0 else m)
    A.cuad(P(-R, -.0006, .0003), P(R, -.0006, .0003), P(R, .0006, .0003), P(-R, .0006, .0003), "esmalte_blanco", n=tuple(EP))
    for k in (-20, -10, 10, 20): y = k * .00075; w = .0085 if k % 20 else .012; A.cuad(P(-w, y - .00035, .0004), P(w, y - .00035, .0004), P(w, y + .00035, .0004), P(-w, y + .00035, .0004), "esmalte_blanco", n=tuple(EP)); [planas(A, str(abs(k)), P(sx * (w + .0045), y), EP, .0038, "esmalte_blanco", .0004, arriba=UP) for sx in (-1, 1)]
    for k in (-15, -5, 5, 15): y = k * .00075; A.cuad(P(-.004, y - .00025, .0004), P(.004, y - .00025, .0004), P(.004, y + .00025, .0004), P(-.004, y + .00025, .0004), "esmalte_blanco", n=tuple(EP))
    A.poli3([P(-.0022, .0290, .0004), P(.0022, .0290, .0004), P(0, .0330, .0004)], "pintura_naranja"); return A
def forro_av(A, F, R):
    """Revestimiento de la cabina: costados, parantes, marcos de ventana, techo, piso, parallamas y baulera."""
    d = .036; f = lambda w: (lambda q: (q[0] - q[1] * d, q[1]))(F(w)); vm = F.v[-1]; vf = filas_v(F, (3, 5, 7, 3)); vs = vf[vf > F.v[F.i1[0]] - .02]; us = np.concatenate([np.linspace(-.97, -.42, 7), np.linspace(-.42, .56, 8)[1:], np.linspace(.56, 1.30, 8)[1:], np.linspace(1.30, 2.02, 8)[1:]]); T = malla_piel(F, us, vs); T = Malla(T.V - T.N * d, T.N, T.W, T.Q)
    alto = F.lat([(y, .655) for y in np.linspace(.62, -1.13, 14)]); _, T = recortar(T, lazo((-1.10, alto[0, 1]), alto, (1.13, vm + .06), (-1.10, vm + .06)), f, .010)
    for k, a in (("puerta", 0), ("vent", -.026), ("parabrisas", -.010), ("luneta", -.016)): _, T = recortar(T, correr(borde_w(R[k]), a) if a else borde_w(R[k]), f, .010)
    T = voltear(T); zc = lambda u, v: f(np.stack([u, v], 1))[0][:, 2]; bajo = lambda u, v: zc(u, v) < .16
    for q in espejar(A):
        A.malla(parte(T, lambda u, v: bajo(u, v) & (u < 1.32)), SB, 0); A.malla(parte(T, lambda u, v: ~bajo(u, v) & (u < 1.32)), GRIS, 0); A.malla(parte(T, lambda u, v: u >= 1.32), FORRO, 0)
        P, N = contorno3(R["vent"]); i = aliviar(P, .001, .12); A.loft(anillos(P[i], -N[i], [(-.030, .0350), (-.024, .0400), (-.010, .0405), (.0, .036), (.0, .006)]), "plastico_blanco", liso=40, bd=0)
    for k in ("parabrisas", "luneta"): P, N = contorno3(R[k]); i = aliviar(P, .001, .12); A.loft(anillos(P[i], -N[i], [(-.016, .034), (-.011, .0395), (-.002, .0385), (.002, .032), (.002, .006)]), "plastico_blanco", liso=40, bd=0)
    # techo tapizado, por debajo del ala
    Y = [.446, .425, .395, .355, .30, .20, .08, -.06, -.20, -.34, -.48, -.62, -.76, -.90, -1.04, -1.14, -1.215]; zm = lambda y: float(np.interp(y, [-1.215, -1.0, .24, .33, .395, .446], [.688, .692, .692, .706, .742, .782])); t = np.array([0, .16, .32, .48, .62, .75, .86, .95, 1.02]); G = []
    for y in Y: x = f(F.lat([(min(y, .40), .655)]))[0][0, 0] + .004; z0 = .650 + .024 * paso(.36, .446, y); G.append(np.stack([x * t, np.full(9, y) - .012 * t ** 2 * (y > .42), z0 + (zm(y) - z0) * (1 - np.minimum(t, 1) ** 3.2)], 1)); q = G[-1]; q[:-2, 2] = np.minimum(q[:-2, 2], F(F.sup(q[:-2, :2]))[0][:, 2] - .016)
    for q in espejar(A): A.loft(np.array(G)[:, ::-1], FORRO, cerrado=False, liso=60, bd=0)
    A.torno([(.052, .0), (.052, -.006), (.046, -.012), (.040, -.012)][::-1], "plastico_blanco", 24, c=(0, -.30, .692), bd=0); A.torno([(0, -.018), (.030, -.0165), (.040, -.012)], "vidrio_lechoso", 24, c=(0, -.30, .692), bd=0)     # luz de techo
    A.torno([(0, -.0045), (.046, -.0045), (.050, -.002), (.050, .002)], "plastico_negro", 24, c=(0, -.52, .692), bd=0); [A.torno([(r_, -.0050), (r_ + .0022, -.0060), (r_ + .0044, -.0050)], "plastico_gris", 24, c=(0, -.52, .692), bd=0) for r_ in (.010, .019, .028, .037)]
    for q in espejar(A):     # viseras de sol y tomas de aire de la raiz del ala
        with A.en(t=(.235, .372, .688), rx=7): A.losa(sRR(.300, .120, .020, 3), -.009, 0, "plastico_gris", bd=0); A.barra((-.13, .060, -.002), (.15, .060, -.002), .0045, "aluminio", 8); A.bloque((.0, .060, .008), (.030, .020, .020), "plastico_negro", ch=.003)
        A.torno([(.030, .006), (.030, -.004), (.026, -.008), (.020, -.006)][::-1], "plastico_negro", 20, c=(.412, .350, .655), eje=(.35, -.25, 1), bd=0); A.esfera((.412, .350, .655), .021, "plastico_gris", 10)
    # piso, baulera y mamparas
    sx = lambda y, z, k=.030: float(f(F.lat([(y, z)]))[0][0, 0]) + .010; Yp = [.80, .60, .40, 0, -.40, -.80, -1.10, -1.36]; a, b = sx(.80, -.49), sx(.94, -.44); A.cuad((-a, .80, -.475), (a, .80, -.475), (b, .945, -.444), (-b, .945, -.444), "alfombra", n=(0, -.25, 1)); A.losa([(-sx(y, -.49), y) for y in Yp] + [(sx(y, -.49), y) for y in Yp[::-1]], -.490, -.475, "alfombra", tapas="+", bd=0)
    Yb = [-1.36, -1.60, -1.80, -1.965]; A.losa([(-sx(y, -.30), y) for y in Yb] + [(sx(y, -.30), y) for y in Yb[::-1]], -.33, -.310, "alfombra", tapas="+", bd=0); a, b = sx(-1.36, -.40), sx(-1.36, -.48); A.cuad((b, -1.36, -.477), (-b, -1.36, -.477), (-a, -1.36, -.308), (a, -1.36, -.308), "alfombra", n=(0, 1, 0)); A.barra((-a, -1.362, -.309), (a, -1.362, -.309), .006, "aluminio", 6)
    i = int(np.argmin(np.abs(-F.u + 1.935))); C0 = F.P[i] * (.955, 1, .945); C0 = C0[C0[:, 2] > -.315]; m = np.concatenate([[(0, 0, -.315)], [(C0[0, 0], 0, -.315)], C0]); m[:, 1] = -1.900 - (m[:, 2] + .31) * .11; A.poli3(np.concatenate([m[1:], (m[1:-1] * (-1, 1, 1))[::-1]])[::-1], "tela_gris"); [A.tubo([(x, -1.885, -.30), (x * .7, -1.915, -.06), (x, -1.945, .14)], .004, "goma", 5, .05) for x in (-.16, 0, .16)]
    C0 = F.P[int(np.argmin(np.abs(-F.u - .955)))] * (.94, 1, .97); C0 = C0[C0[:, 2] > -.505]; C0 = np.concatenate([[(C0[0, 0], C0[0, 1], -.505)], C0]); A.poli3(np.concatenate([C0, (C0[:-1] * (-1, 1, 1))[::-1]]), "acolchado")
    # soporte de los umbrales de la puerta
    for q in espejar(A): A.viga((sx(.45, -.485) - .016, .50, -.463), (sx(-.40, -.485) - .016, -.42, -.463), .020, .026, "aluminio")
def asientos_av(A):
    """Dos butacas sobre rieles, asiento doble de atras y cinturones."""
    for f in (-1, 1):
        with A.en(t=(f * .280, .120, -.585), esc=(.80, 1, 1)): butaca(A, f * 1e-9, SA, SB)
        for q in (-.140, .140):
            A.viga((f * .28 + q, -.34, -.469), (f * .28 + q, .46, -.469), .022, .012, "aluminio"); [A.torno([(.0045, 0), (0, .0002)], "hollin", 6, c=(f * .28 + q, y, -.4628), bd=0) for y in np.arange(-.30, .44, .06)]
            for y in (-.02, .34): A.barra((f * .28 + q, y, -.463), (f * .28 + q, y - .02, -.352), .0095, "acero_oscuro", 8); A.bloque((f * .28 + q, y, -.455), (.030, .040, .020), "plastico_negro")
            A.barra((f * .28 + q, -.04, -.40), (f * .28 + q, .33, -.44), .006, "acero_oscuro", 6)
        # cinturon: del parante de atras de la puerta a la cadera, cinta de la cintura y hebilla
        a, b = V3(f * .462, -.485, .585), V3(f * .470, -.300, -.250); cinto(A, curva([a, (f * .455, -.44, .30), (f * .468, -.34, -.05), b], .06), .045, n=(-f, 0, .05)); A.bloque(a + (-f * .004, 0, .010), (.012, .055, .040), "plastico_negro", ch=.003); A.bloque(b + (0, .0, -.02), (.014, .040, .050), "acero", ch=.002)
        P = curva([(f * .470, -.26, -.235), (f * .440, -.20, -.150), (f * .36, -.120, -.122), (f * .28, -.09, -.118)], .03); cinto(A, P, .045, n=(0, .5, 1)); A.bloque(P[-1] + (-f * .018, 0, .008), (.060, .048, .014), "acero", ch=.002, bd=.1); P = curva([(f * .090, -.26, -.235), (f * .120, -.20, -.150), (f * .19, -.120, -.122), (f * .245, -.09, -.118)], .03); cinto(A, P, .045, n=(0, .5, 1))
    with A.en(t=(0, -.090, -.585), esc=(.70, 1, 1)):      # la espalda del respaldo se ve por la luneta: va cerrada
        G = banqueta(A, SA, SB)[[0, 1, 3, 5, 7, 9, 11, 13, -1]]; c, h = (G[:, 0] + G[:, -1]) / 2, (G[:, -1] - G[:, 0]) / 2; n = _nn(np.cross(h, np.gradient(c, axis=0))); n *= np.sign(n[:, 1:2]); E_ = np.stack([c + h * k - n * d for k, d in ((-1, 0), (-.97, .034), (-.55, .050), (.55, .050), (.97, .034), (1, 0))], 1); A.loft(np.concatenate([E_, [[c[-1] + h[-1] * k + V3(0, 0, .018 * (1 - k * k)) for k in (-1, -.97, -.55, .55, .97, 1)]]]), GRIS, cerrado=False, liso=50, bd=0)
    A.bloque((0, -.90, -.428), (.70, .52, .094), "plastico_gris", ch=.01, bd=0)
def pedestal_av(A):
    """Consola baja con la rueda del compensador, selector de nafta, microfono y los pedales."""
    A.loft(np.array([[(x, y, z) for x, y in ((-.070, .66), (-.070, .505 + k), (-.058, .492 + k), (.058, .492 + k), (.070, .505 + k), (.070, .66))] for z, k in ((-.477, .03), (-.30, .0), (-.135, .055))]), GRIS, liso=30, bd=0)
    c = V3(-.022, .520, -.235); per = [(.0, -.013), (.030, -.013), (.036, -.008), (.062, -.008), (.068, -.013), (.076, -.013), (.080, -.009), (.080, .009), (.076, .013), (.068, .013), (.062, .008), (.036, .008), (.030, .013), (0, .013)]; A.torno(per, "plastico_negro", 28, c=c, eje=(1, 0, 0), bd=0); [A.bloque(c + V3(0, -.0805 * math.cos(a), .0805 * math.sin(a)), (.020, .006, .006), "plastico_negro") for a in np.radians(np.arange(-80, 81, 16))]
    A.bloque((.036, .4925, -.235), (.018, .003, .100), "plastico_negro"); A.bloque((.036, .4905, -.228), (.014, .003, .003), "esmalte_blanco"); planas(A, "NARIZ ABAJO", (.020, .4905, -.168), (0, -1, .05), .0060, "esmalte_blanco", ancho=.055); planas(A, "NARIZ ARRIBA", (.020, .4905, -.302), (0, -1, .05), .0060, "esmalte_blanco", ancho=.055)
    # selector de nafta en el piso
    with A.en(t=(0, .300, -.475)): A.losa(sRR(.150, .170, .03, 4), 0, .012, "plastico_negro", bd=0); A.torno([(.052, .012), (.052, .0135), (0, .0135)], "aluminio", 28, bd=0); A.losa([(-.012, -.016), (.012, -.016), (.009, .040), (0, .050), (-.009, .040)], .014, .036, "plastico_rojo", bd=0); A.torno([(.018, .013), (.018, .034), (.014, .038), (0, .038)], "plastico_rojo", 16, bd=0)
    for t, x, y in (("AMBOS", 0, .366), ("IZQ", -.056, .300), ("DER", .056, .300), ("CERRADO", 0, .232)): planas(A, t, (x, y, -.4630), (0, 0, 1), .0085, "esmalte_blanco", arriba=(0, 1, 0))
    # microfono con su cable
    A.bloque((.086, .560, -.200), (.026, .050, .072), "plastico_negro", ch=.006); A.tubo(curva([(.086, .560, -.236), (.094, .545, -.330), (.120, .50, -.360), (.112, .46, -.280), (.088, .52, -.170)], .02), .0042, "goma", 6)
    # pedales de timon y freno
    A.cil((-.385, .845, -.445), (.385, .845, -.445), .013, "acero_oscuro", 12); [A.bloque((x, .845, -.465), (.03, .06, .05), "acero_oscuro") for x in (-.365, 0, .365)]
    for x0 in (-.28, .28):
        for q in (-.088, .088):
            p = V3(x0 + q, .775, -.335)
            F_ = marco_pared(p, (0, -1, .42))
            with A.en(M=F_): A.losa(sRR(.082, .118, .012, 3), -.005, .003, "aluminio", bd=.05); [A.bloque((0, y, .0045), (.070, .010, .005), "goma") for y in (-.044, -.022, 0, .022, .044)]; A.bloque((0, .070, -.004), (.050, .024, .010), "aluminio", ch=.002)
            A.barra(p + V3(0, .010, -.045), V3(x0 + q, .845, -.445), .010, "acero_oscuro", 8); A.barra(p + V3(0, .012, .030), V3(x0 + q, .955, -.300), .006, "acero", 6)
def detalles_av(A, F):
    """Antenas, pitot, toma estatica, matricula, estribos y demas cosas sueltas del exterior."""
    fl = lambda w: F(F.lat(w)); tx = lambda *a, **k: rotulo(A, fl, *a, **k)
    for l in (1, -1): tx("CH-417", -2.44, -.172, .150, "librea.1", l)
    for l in (1, -1): p, n = fl([(-1.42, -.085)]); A.torno([(.020, 0), (.020, .0008), (.003, .0010), (.002, -.002), (0, -.002)], ["aluminio"] * 3 + ["hollin"], 18, c=p[0] * (l, 1, 1), eje=n[0] * (l, 1, 1), bd=0)     # toma estatica
    # antenas de comunicaciones y navegador sobre el ala, respondedor en la panza
    f = piel_perfil(marco_ala)
    for x, y in ((.30, -.52), (-.30, -.52)): z = f([(.30, .60)])[0][0][2]; b = V3(x, y, z - .006); G = [[b + V3(sx * w * k, -c * q - h * .34, h) for sx, c in ((0, -.5), (1, -.1), (1, .3), (0, .5), (-1, .3), (-1, -.1))] for h, w, k, q in ((0, .011, 1, .115), (.05, .009, 1, .100), (.22, .006, 1, .075), (.40, .004, 1, .046), (.415, .002, 1, .030))]; A.loft(np.array(G), "plastico_blanco", liso=50, bd=0); A.poli3(G[-1], "plastico_blanco"); A.losa([(x + dx * .045, y + dy * .085) for dx, dy in ((-.6, -1), (.6, -1), (1, -.5), (1, .6), (.5, 1), (-.5, 1), (-1, .6), (-1, -.5))], z - .012, z + .003, "plastico_negro", bd=0)
    z = f([(.0, .45)])[0][0][2]; A.torno([(.060, -.010), (.058, .006), (.046, .015), (.026, .020), (0, .0215)], "plastico_blanco", 24, c=(0, -.27, z), bd=0)
    p, n = F(F.sup([(.10, -.95)], False)); b = p[0]; A.loft(np.array([[b + V3(sx * w, -c * q, -h) for sx, c in ((0, -.5), (1, 0), (0, .5), (-1, 0))] for h, w, q in ((-.004, .005, .075), (.06, .004, .055), (.075, .002, .040))])[:, ::-1], "plastico_negro", liso=50, bd=0)
    # drenajes, gancho y estribos
    for x, y in ((.16, .30), (-.16, .30), (0, -1.45)): p, n = F(F.sup([(abs(x) + .001, y)], False)); p = p[0] * (np.sign(x) or 1, 1, 1); A.cil(p + V3(0, 0, .01), p - V3(0, 0, .022), .006, "aluminio", 8)
    for l in (1, -1): p, n = fl([(-.62, .180)]); p, n = p[0] * (l, 1, 1), n[0] * (l, 1, 1); A.tubo([p + V3(0, .055, 0), p + n * .038 + V3(0, .050, 0), p + n * .038 - V3(0, .050, 0), p - V3(0, .055, 0)], .0065, "librea", 8, .012)      # manija para subir
    # tubo pitot y ventilacion bajo el ala izquierda; toma de perdida en el borde de ataque
    with A.en(esc=(-1, 1, 1)):
        p, n = f([(3.05, -.10)]); p = p[0]; q = p + V3(0, .02, -.105); A.loft(np.array([[p + (q - p) * k + V3(sx * .007, c * (.030 - .008 * k), 0) for sx, c in ((0, 1), (1, .3), (1, -.5), (0, -1), (-1, -.5), (-1, .3))] for k in (-.08, 0, 1.04)])[:, ::-1], "librea", liso=50, bd=0); A.cil(q - V3(0, .035, 0), q + V3(0, .175, 0), .0085, "cromado", 14, tapas="0"); A.torno([(.0085, 0), (.0060, .022), (.0040, .024), (.0036, .004), (0, .004)], ["cromado", "cromado", "cromado", "hollin"], 14, c=q + V3(0, .175, 0), eje=(0, 1, 0), bd=0)
        p, n = f([(2.45, -.20)]); A.tubo([p[0] + V3(0, 0, .01), p[0] + V3(0, 0, -.045), p[0] + V3(0, .055, -.050)], .0070, "aluminio", 8, .015); p, n = f([(1.95, -.006)])
        with A.en(M=marco_pared(p[0], n[0])): A.losa(sRR(.060, .020, .004, 2), -.002, .0015, "aluminio", tapas="+", bd=0); A._poli([(-.022, -.004), (.022, -.004), (.022, .004), (-.022, .004)], .0019, 1, "hollin")
def avion_chimango():
    """Arma el avion completo: mismas reglas que auto_zorzal()."""
    F = piel_fuselaje(); R = paneles_av(F); A = Masa(); O = {}; L = {k: Masa() for k in ("luz_nav_i", "luz_nav_d", "luz_cola", "luz_baliza", "luz_destello", "luz_aterriza")}; n0 = "avion_chimango__"
    def suelta(n, M, p, eje=None, tam=None, **k): O[n0 + n] = (M, k); A.eng(n, tuple(float(x) for x in p), giro(eje) if eje is not None else None, tam)
    def par(M):   # la misma pieza del lado izquierdo
        Q = Masa(); Q.pegar(M, esc=(-1, 1, 1)); return Q
    fuselaje_av(A, F, R)
    for f in espejar(A): ala(A); montante(A)
    for f in (1, -1): luces_ala(A, L, f)
    cola_fija(A, F, L); capo_motor(A, F, L); tren_fijo(A); detalles_av(A, F); forro_av(A, F, R); tablero_av(A, F); asientos_av(A); pedestal_av(A)
    # superficies moviles: eje a lo largo de la bisagra hacia +X; el timon hacia abajo para que positivo sea borde de fuga a la izquierda
    for n, fn in (("flap", flap_av), ("aleron", aleron_av)): M, H, e = fn(); suelta(n + "_d", M, H, e); suelta(n + "_i", par(M), H * (-1, 1, 1), e * (1, -1, -1))
    suelta("elevador", elevador_av(), (0, BE, BT), (1, 0, 0)); M, H, e = timon_av(); suelta("timon", M, H, -e)
    suelta("helice", helice_av(), (0, PROP, ZP), (0, 1, 0)); suelta("disco", disco_av(), (0, PROP, ZP), (0, 1, 0)); M, H, e = nariz_av(); suelta("nariz", M, H, e)
    W = rueda_av(.22, .155); suelta("rueda_d", W, (1.27, -.38, -1.10), (1, 0, 0), .22, lods=(.29, .1)); suelta("rueda_i", par(W), (-1.27, -.38, -1.10), (1, 0, 0), .22, lods=(.29, .1)); suelta("rueda_N", rueda_av(.18, .125, True), tuple(EN[1]), (1, 0, 0), .18, lods=(.29, .1))
    # puertas: bisagra por los dos goznes
    a, b = (F(F.lat([q]))[0][0] + F(F.lat([q]))[1][0] * .006 for q in ((.508, -.36), (.530, .10))); h, e = (a + b) / 2, _n(b - a); P = puerta_av(F, R)
    for l, f in (("d", 1), ("i", -1)): Q = Masa(); Q.pegar(P, t=(-f * h[0], -h[1], -h[2]), esc=(f, 1, 1)); suelta("puerta_" + l, Q, h * (f, 1, 1), e * (f, 1, 1))
    # mandos e instrumentos
    for l, f in (("i", -1), ("d", 1)): suelta("volante_" + l, volante_av(), (f * .280, YV[0], tp(0, -YV[1])[2]), (0, -1, 0))
    suelta("acelerador", acelerador_av(), tp(.032, -.176, .014)); k = lambda n, dz=0.0: tp(*IN[n], .001 + dz); g = lambda L_, w, c, **q: aguja_reloj(RI * L_, EP, UP, "esmalte_blanco", w, .20, c, **q)
    suelta("aguja_vel", g(.80, .0017, .0046), k("vel"), EP); suelta("aguja_alt2", g(.50, .0030, .0052, z=.0018), k("alt"), EP); suelta("aguja_alt", g(.86, .0015, .0044, z=.0046), k("alt"), EP); suelta("aguja_vert", g(.80, .0017, .0046), k("vert"), EP); suelta("aguja_rpm", g(.80, .0018, .0050), k("rpm"), EP); suelta("aguja_rumbo", tarjeta_rumbo(), k("rumbo"), EP); suelta("horizonte", disco_horizonte(), k("horizonte", -.0090), EP); suelta("brujula", rosa_compas(), (0, .6335, .342), (0, 0, 1))
    for l, f in (("ojo", 1), ("ojo_acomp", -1)): A.eng(l, tuple(OA * (f, 1, 1)))
    A.eng("faro", (0, 1.99, -.333), giro(_n(V3(0, 1, -.14)))); q, e = A.escape; A.eng("escape", tuple(q), giro(e)); u = punto_ala(5.5, .35, True)
    for l, f in (("i", -1), ("d", 1)): A.eng("punta_" + l, (f * 5.5, float(u[1]), float(u[2]) - .02))
    A.eng("cola", (0, -5.115, -.104))
    for k_, M in L.items(): O[n0 + k_] = (M, {})
    return orientar({"avion_chimango": (A, {}), **O}, [(-.28, .02, .55), (.28, .02, .55), (-.20, -.75, .45), (.20, -.75, .45), (0, .25, .25), (0, .35, -.15), (0, -1.55, .20)], (0, -1.2, .10), (5.6, 4.4, 1.4))

# ================================================================= principal
def armado(P, cuerpo):
    """Lista para hoja(): cada parte en su enganche (la rueda, espejada del lado izquierdo)."""
    e = {q[0]: q[1] for p in P if p.n == cuerpo for q in p.e}; r = []
    for p in P:
        k = p.n[len(cuerpo) + 2:] if p.n != cuerpo else ""
        if k == "rueda": r += [(p, e[q], (0, 0, 0 if e[q][0] > 0 else math.pi)) for q in e if q.startswith("rueda_")]
        elif k == "pinza": r += [(p, e[q]) for q in ("rueda_Dd", "rueda_Td")]
        elif k == "aguja": r += [(p, e[q]) for q in e if q.startswith("aguja_")]
        elif not k.startswith("luz_") and k != "disco": r.append((p, e.get(k, (0, 0, 0))))
    return r
def construir(cual=""):
    limpiar(); P = []
    if cual in ("", "auto"): P += piezas_de(auto_zorzal())
    if cual in ("", "avion") and "avion_chimango" in globals(): P += piezas_de(avion_chimango())
    return P
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "solo": exportar("vehiculos", construir(a[1] if len(a) > 1 else ""))
    elif a[0] == "ver":
        os.makedirs(TMP, exist_ok=True); P = construir(a[1] if len(a) > 1 else ""); cu = [n for n in ("auto_zorzal", "avion_chimango") if any(p.n == n for p in P)]; hoja([(n, armado([p for p in P if p.n.startswith(n)], n)) for n in cu], TMP + "/hoja.jpg", cols=len(cu), celda=900)
    elif a[0] == "tris":
        for p in construir(): print(f"{p.n:36s} {sum(len(q.vertices) - 2 for q in p.o.data.polygons):7d}")

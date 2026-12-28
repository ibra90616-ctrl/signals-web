"""Esculturas por campos de distancia: se describe la figura con formas que se funden (cuerpos, telas con pliegues, manos),
se saca la piel con "redes de superficie" y se reduce con Blender a la cantidad de triangulos que pida cada nivel de detalle.
Las normales salen del campo original, asi una malla liviana conserva los pliegues finos.

Convencion de las figuras: +Y es el frente, +X su mano DERECHA, Z arriba, en metros."""
import math
import numpy as np
import bpy, bmesh

F = np.float32
def _v(*a): return np.array(a, F)

# ---------------------------------------------------------------- formas (P: n x 3 -> n distancias)
def largo(q): return np.sqrt(np.einsum("ij,ij->i", q, q))
def funde(a, b, k):
    """Union suave: k = ancho de la soldadura."""
    if k <= 0: return np.minimum(a, b)
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * F(.25)
def resta(a, b, k=0.0): return -funde(-a, b, k)
def cruza(a, b, k=0.0): return -funde(-a, -b, k)
def elip(P, c, r, R=None):
    q = P - _v(*c)
    if R is not None: q = q @ np.asarray(R, F)
    r = _v(*r); k0 = largo(q / r); k1 = largo(q / (r * r)); return k0 * (k0 - 1) / np.maximum(k1, F(1e-6))
def capsula(P, a, b, ra, rb=None):
    a, b = _v(*a), _v(*b); rb = ra if rb is None else rb; d = b - a; q = P - a; t = np.clip(q @ d / max(float(d @ d), 1e-9), 0, 1); return largo(q - t[:, None] * d) - (F(ra) + F(rb - ra) * t)
def cadena(P, pts, rs, k=.0):
    """Capsulas encadenadas (brazos, dedos)."""
    d = None
    for i in range(len(pts) - 1): e = capsula(P, pts[i], pts[i + 1], rs[i], rs[i + 1]); d = e if d is None else funde(d, e, k)
    return d
def caja(P, c, h, r=0.0, R=None):
    q = P - _v(*c)
    if R is not None: q = q @ np.asarray(R, F)
    q = np.abs(q) - (_v(*h) - F(r)); return largo(np.maximum(q, 0)) + np.minimum(q.max(1), 0) - F(r)
def base(x=None, y=None, z=None):
    """Matriz con esas direcciones por columnas (se completa y se hace ortogonal)."""
    v = [None if q is None else np.asarray(q, float) for q in (x, y, z)]; k = [i for i in range(3) if v[i] is not None]
    a = v[k[0]] / np.linalg.norm(v[k[0]])
    if len(k) > 1: b = v[k[1]] - a * (v[k[1]] @ a); b /= np.linalg.norm(b)
    else: b = np.cross(a, (0, 0, 1.) if abs(a[2]) < .9 else (1., 0, 0)); b /= np.linalg.norm(b); k.append((k[0] + 1) % 3)
    o = 3 - k[0] - k[1]; c = np.cross(a, b) * (1 if (k[0] + 1) % 3 == k[1] else -1); M = np.zeros((3, 3)); M[:, k[0]], M[:, k[1]], M[:, o] = a, b, c; return M
def giro(rx=0, ry=0, rz=0):
    a, b, c = (math.radians(q) for q in (rx, ry, rz)); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X
def curva(z, t):
    """Interpola una tabla [(z, v...)] con pasos suaves."""
    t = np.asarray(t, float); i = np.clip(np.searchsorted(t[:, 0], z) - 1, 0, len(t) - 2); f = np.clip((z - t[i, 0]) / (t[i + 1, 0] - t[i, 0]), 0, 1); m = np.gradient(t[:, 1:], t[:, 0], axis=0); h = (t[i + 1, 0] - t[i, 0])[:, None]; f = f[:, None]; f2, f3 = f * f, f * f * f
    return ((2 * f3 - 3 * f2 + 1) * t[i, 1:] + (f3 - 2 * f2 + f) * h * m[i] + (3 * f2 - 2 * f3) * t[i + 1, 1:] + (f3 - f2) * h * m[i + 1]).astype(F)
def paso(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# ---------------------------------------------------------------- telas
def _azar(i, s): q = np.sin(i * 12.9898 + s * 78.233) * 43758.5453; return (q - np.floor(q)).astype(F)
def onda(u, s=0):
    """Ruido suave de una dimension (0..1)."""
    i = np.floor(u); f = (u - i).astype(F); f = f * f * (3 - 2 * f); return _azar(i, s) * (1 - f) + _azar(i + 1, s) * f
def pliegues(u, s=0, filo=.55):
    """Pliegues de tela a lo largo de u (uno por unidad): lomos redondos y valles angostos, cada uno con su alto. Devuelve 0 (valle) .. 1 (lomo)."""
    w = u + F(.34) * (onda(u * F(.73), s + 5) - F(.5)) * 2; i = np.floor(w); f = w - i; t = np.abs(2 * f - 1); return (_azar(i, s) * F(.55) + F(.45)) * np.power(np.maximum(1 - t * t, 0), F(filo)).astype(F)

# ---------------------------------------------------------------- del campo a la malla
_AR = [((0, 0, 0), (1, 0, 0)), ((0, 1, 0), (1, 1, 0)), ((0, 0, 1), (1, 0, 1)), ((0, 1, 1), (1, 1, 1)), ((0, 0, 0), (0, 1, 0)), ((1, 0, 0), (1, 1, 0)), ((0, 0, 1), (0, 1, 1)), ((1, 0, 1), (1, 1, 1)), ((0, 0, 0), (0, 0, 1)), ((1, 0, 0), (1, 0, 1)), ((0, 1, 0), (0, 1, 1)), ((1, 1, 0), (1, 1, 1))]
def piel(f, lo, hi, h, margen=2.2):
    """Superficie f = 0 dentro de la caja, con celdas de h metros: vertices y cuadrados. Primero una grilla 4 veces mas gruesa para no calcular donde no hay nada."""
    lo = np.asarray(lo, float); n = np.ceil((np.asarray(hi, float) - lo) / (4 * h)).astype(int); N = n * 4 + 1; X = [lo[i] + h * np.arange(N[i]) for i in range(3)]
    def cubo(ix, iy, iz): return np.stack([X[0][ix], X[1][iy], X[2][iz]], -1).astype(F)
    g = np.stack(np.meshgrid(*[np.arange(0, N[i], 4) for i in range(3)], indexing="ij"), -1).reshape(-1, 3); C = np.concatenate([f(cubo(*g[a:a + 400000].T)) for a in range(0, len(g), 400000)]).reshape(tuple(n + 1)); act = np.zeros(tuple(n), bool); lim = 4 * h * 1.8 * margen / 2
    for a in np.ndindex(2, 2, 2): act |= np.abs(C[a[0]:n[0] + a[0], a[1]:n[1] + a[1], a[2]:n[2] + a[2]]) < lim
    D = np.repeat(np.repeat(np.repeat(C[:-1, :-1, :-1], 4, 0), 4, 1), 4, 2); E = np.empty(tuple(N), F); E[:-1, :-1, :-1] = D; E[-1], E[:, -1], E[:, :, -1] = 1, 1, 1; E[E == 0] = 1e-3
    b = np.argwhere(act) * 4; o = np.stack(np.meshgrid(*[np.arange(5)] * 3, indexing="ij"), -1).reshape(-1, 3); M = np.zeros(tuple(N), bool)
    for q in range(0, len(b), 60000): k = (b[q:q + 60000, None] + o).reshape(-1, 3); M[k[:, 0], k[:, 1], k[:, 2]] = True
    k = np.argwhere(M)
    for a in range(0, len(k), 300000): w = k[a:a + 300000]; E[w[:, 0], w[:, 1], w[:, 2]] = f(cubo(*w.T))
    S = E < 0; m = N - 1; c = np.zeros(tuple(m), np.uint8)
    for a in np.ndindex(2, 2, 2): c += S[a[0]:m[0] + a[0], a[1]:m[1] + a[1], a[2]:m[2] + a[2]]
    id_ = np.argwhere((c > 0) & (c < 8)); num = np.full(tuple(m), -1, np.int64); num[id_[:, 0], id_[:, 1], id_[:, 2]] = np.arange(len(id_)); ac, cu = np.zeros((len(id_), 3)), np.zeros(len(id_))
    for a, e in _AR: a, e = np.array(a), np.array(e); i, j = id_ + a, id_ + e; da, de = E[i[:, 0], i[:, 1], i[:, 2]], E[j[:, 0], j[:, 1], j[:, 2]]; q = (da < 0) != (de < 0); t = da[q] / (da[q] - de[q]); ac[q] += a + t[:, None] * (e - a); cu[q] += 1
    V = lo + h * (id_ + ac / cu[:, None]); Q = []
    for e in range(3):
        u, v = (e + 1) % 3, (e + 2) % 3; s0 = [slice(None)] * 3; s1 = [slice(None)] * 3; s0[e] = slice(0, -1); s1[e] = slice(1, None); q = np.argwhere(S[tuple(s0)] != S[tuple(s1)]); q = q[(q[:, u] > 0) & (q[:, v] > 0) & (q[:, u] < m[u]) & (q[:, v] < m[v])]; de = S[q[:, 0], q[:, 1], q[:, 2]]; ce = []
        for du, dv in ((-1, -1), (0, -1), (0, 0), (-1, 0)): w = q.copy(); w[:, u] += du; w[:, v] += dv; ce.append(num[w[:, 0], w[:, 1], w[:, 2]])
        ce = np.stack(ce, 1); ce[~de] = ce[~de][:, ::-1]; Q.append(ce[(ce >= 0).all(1)])
    return V, np.concatenate(Q)
def normales(f, V, e):
    V = V.astype(F); G = np.zeros_like(V)
    for i in range(3): d = np.zeros(3, F); d[i] = e; G[:, i] = f(V + d) - f(V - d)
    return G / np.maximum(np.linalg.norm(G, axis=1, keepdims=True), 1e-9)
def reduce_a(V, Q, n):
    """Deja la malla en unos n triangulos (colapso de aristas de Blender). Devuelve vertices y triangulos."""
    me = bpy.data.meshes.new("esc"); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(F).ravel()); k = Q.shape[1]; me.loops.add(len(Q) * k); me.loops.foreach_set("vertex_index", Q.astype(np.int32).ravel()); me.polygons.add(len(Q)); me.polygons.foreach_set("loop_start", (np.arange(len(Q)) * k).astype(np.int32)); me.update(calc_edges=True); me.validate()
    o = bpy.data.objects.new("esc", me); bpy.context.collection.objects.link(o); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1.0, n / max(len(Q) * (2 if k == 4 else 1), 1)); m.use_collapse_triangulate = True; g = bpy.context.evaluated_depsgraph_get(); w = bpy.data.meshes.new_from_object(o.evaluated_get(g)); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    w.calc_loop_triangles(); T = np.empty(len(w.loop_triangles) * 3, np.int32); w.loop_triangles.foreach_get("vertices", T); A = np.empty(len(w.vertices) * 3, F); w.vertices.foreach_get("co", A); bpy.data.meshes.remove(w); return A.reshape(-1, 3), T.reshape(-1, 3)
def suelta(V, Q, chico=.004):
    """Saca los pedazos sueltos que midan menos que una fraccion del total (migas del campo)."""
    n = len(V); p = np.arange(n)
    for _ in range(200):
        a = p.copy()
        for i in range(Q.shape[1]): m = np.minimum(p[Q[:, i]], p[Q[:, (i + 1) % Q.shape[1]]]); np.minimum.at(p, Q[:, i], m); np.minimum.at(p, Q[:, (i + 1) % Q.shape[1]], m)
        p = p[p]
        if (p == a).all(): break
    c = np.bincount(p, minlength=n); ok = c[p] > chico * n; return Q[ok[Q[:, 0]]]

class Escultura:
    """Una figura y sus niveles de detalle ya calculados. campo(P) -> distancias; mat: nombre, o funcion(centros, normales) -> lista de (mascara, material)."""
    _hechas = {}
    def __init__(s, nombre, campo, lo, hi, h, tri=(22000, 6000, 1500, 320), mat="hormigon_claro", lejos=None): s.n, s.f, s.lo, s.hi, s.h, s.tri, s.mat, s.g = nombre, campo, lo, hi, h, tri, mat, lejos or campo   # lejos: otra version sin telas finas, para las grillas gruesas
    def nivel(s, q):
        if s.n not in Escultura._hechas:
            V, Q = piel(s.f, s.lo, s.hi, s.h, 3.6); Q = suelta(V, Q); L = []; A, T = V, Q
            for i, n in enumerate(s.tri):   # los de lejos salen de una grilla mas gruesa: el colapso de aristas no baja mucho cuando hay grietas finas
                if i > 1: k = s.h * (3.2 if i == 2 else 7); A, T = piel(s.g, s.lo, s.hi, k, 3.6); T = suelta(A, T, .02)
                A, T = reduce_a(A, T, n); L.append((A, T, normales(s.f if i < 2 else s.g, A, s.h * (.9 if i < 2 else 2.5)), normales(s.f, A, np.abs(np.subtract(s.hi, s.lo)).max() * .035)))   # la segunda normal, de lejos: sin pliegues
            Escultura._hechas[s.n] = L; print(f"    escultura {s.n}: {len(Q)*2} -> {[len(l[1]) for l in L]} triangulos", flush=True)
        return Escultura._hechas[s.n][min(q, len(s.tri) - 1)]
    def en(s, M, bd=0.0):
        """La agrega a una Masa (centro.py) en el nivel que esa Masa este dibujando."""
        V, T, N, G = s.nivel(M.q); P, NN = V[T].astype(float), N[T].astype(float); fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); mal = (NN * (fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12))[:, None]).sum(-1) < .05; g = np.repeat((fn / np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12))[:, None], 3, 1); NN[mal] = g[mal]
        n = NN.mean(1); a = (np.abs(G[T].mean(1)) * (1, 1, .62)).argmax(1); U = np.empty((len(P), 3, 2))   # de que lado se proyecta la piedra lo dice la forma grande: cada costura parte vertices, y siguiendo los pliegues se triplicaban
        for k, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): w = a == k; U[w, :, 0] = P[w][:, :, i]; U[w, :, 1] = P[w][:, :, j]
        um, M.um2 = M.um2, 0
        for m, nom in ([(np.ones(len(P), bool), s.mat)] if isinstance(s.mat, str) else s.mat(P.mean(1), n)):
            if m.any(): M._add(P[m], NN[m], U[m], nom, bd)
        M.um2 = um

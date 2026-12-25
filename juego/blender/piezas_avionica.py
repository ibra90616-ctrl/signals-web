#!/usr/bin/env python3
"""Paquete "avionica": avionica y energia. Tambien define el KIT de detalles (marcos, pernos, conectores, paneles curvos, manta
termica, toberas, remiendos, calcomanias...) que importan piezas_tripulacion, piezas_aterrizaje y piezas_cargas.
Uso: python3 piezas_avionica.py                      construye y exporta el paquete
     python3 piezas_avionica.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]   hoja de contacto (carpeta HOJAS)"""
import sys, os, tempfile, functools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ignis_bl import *
import ignis_bl as B
from mathutils import noise
from mathutils.bvhtree import BVHTree

# ============================================================ KIT ============================================================
gr = math.radians
def plano(L):
    r = []
    for o in (L if isinstance(L, (list, tuple)) else [L]):
        if isinstance(o, (list, tuple)): r += plano(o)
        elif o is not None: r.append(o)
    return r

def marco(p=(0, 0, 0), n=(0, 0, 1), up=(0, 0, 1)):
    """Matriz: +Z local = normal n, +Y local = arriba, +X local = derecha mirando la cara desde afuera."""
    n = Vector(n).normalized(); up = Vector(up).normalized()
    if abs(n.dot(up)) > .995: up = Vector((0, 1, 0)) if abs(n.y) < .9 else Vector((1, 0, 0))
    x = up.cross(n).normalized(); return Matrix.Translation(p) @ Matrix((x, n.cross(x), n)).transposed().to_4x4()

def Tr(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def Rot(g, eje="Z"): return Matrix.Rotation(gr(g), 4, eje)
def qz(d, up="Y"): return Vector(d).to_track_quat("Z", up)
def qm(M): return M.to_quaternion()
def pol(r, a, z=0.0): return Vector((r * math.cos(gr(a)), r * math.sin(gr(a)), z))
def mc(R, ang, z, incl=0.0, fuera=0.0):
    """Marco sobre un cilindro (o cono de semiangulo incl, en grados) de radio R: normal hacia afuera, arriba = +Z."""
    a, i = gr(ang), gr(incl); n = Vector((math.cos(a) * math.cos(i), math.sin(a) * math.cos(i), math.sin(i))); return marco(Vector((R * math.cos(a), R * math.sin(a), z)) + n * fuera, n)

def poner(o, M):
    for q in plano(o): q.data.transform(M); q.data.update()
    return o

def _leer(col, attr, n, t): a = np.empty(n, t); col.foreach_get(attr, a); return a
def repetir(o, Ms, suave=35, borrar=True, zs=None):
    """Una sola malla con el objeto repetido en cada matriz (rapido, conserva UV, materiales y mascara). zs: zona por copia."""
    me = o.data; Ms = list(Ms); n = len(Ms); nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
    co = _leer(me.vertices, "co", nv * 3, np.float32).reshape(-1, 3); vi = _leer(me.loops, "vertex_index", nl, np.int32); ls = _leer(me.polygons, "loop_start", nf, np.int32); mi = _leer(me.polygons, "material_index", nf, np.int32)
    A = np.array([[list(f) for f in M] for M in Ms], np.float32); k = np.arange(n)[:, None]; W = np.einsum("nij,vj->nvi", A[:, :3, :3], co) + A[:, None, :3, 3]; m2 = bpy.data.meshes.new(o.name)
    m2.vertices.add(nv * n); m2.vertices.foreach_set("co", W.reshape(-1).astype(np.float32)); m2.loops.add(nl * n); m2.loops.foreach_set("vertex_index", (vi[None] + k * nv).reshape(-1).astype(np.int32))
    m2.polygons.add(nf * n); m2.polygons.foreach_set("loop_start", (ls[None] + k * nl).reshape(-1).astype(np.int32)); m2.polygons.foreach_set("material_index", np.tile(mi, n))
    for m in me.materials: m2.materials.append(m)
    m2.update(calc_edges=True); uv = m2.uv_layers.new(name="UV")
    if me.uv_layers.active: uv.data.foreach_set("uv", np.tile(_leer(me.uv_layers.active.data, "uv", nl * 2, np.float32), n))
    a = me.attributes.get("mascara")
    if a: B._attr(m2, "mascara", np.tile(_leer(a.data, "value", nv, np.float32), n))
    if zs is not None: B._attr(m2, "zona", np.repeat(np.asarray(zs, np.float32), nv))
    q = bpy.data.objects.new(o.name, m2); bpy.context.collection.objects.link(q); sombreado(q, suave)
    if zs is not None: q["zf"] = 1
    for k in ("cal", "cu", "cv", "cta", "tn", "tl"):
        if o.get(k): q[k] = o[k]
    if borrar: quitar(o)
    return q
def clones(L, Ms, suave=35, zs=None): Ms = list(Ms); return [repetir(o, Ms, suave, zs=zs) for o in plano(L)]
def radial(L, n, fase=0.0, suave=35): return clones(L, [Rot(fase + 360 * i / n) for i in range(n)], suave)
def dup(L):
    O = [copia(o) for o in plano(L)]; g = {}
    for o in O:   # la copia es otro conjunto rigido
        if o.get("grp"): _ng[0] += 0 if o["grp"] in g else 1; o["grp"] = g.setdefault(o["grp"], _ng[0])
    return O

# ---- zonas de estirado
def lin(o):
    """Marca la pared que se estira (zona por vertice). Lo demas recibe zona constante segun su centro."""
    for q in plano(o): q["lin"] = 1
    return o
def zc(o, v):
    for q in plano(o): B._attr(q.data, "zona", v); q["zf"] = 1
    return o
def zfun(o, f):
    for q in plano(o): zona(q, f); q["zf"] = 1
    return o
def rampa(z0, z1): return lambda z: min(1.0, max(0.0, (z - z0) / (z1 - z0)))
_ng = [0]
def junto(O):
    """Conjunto rigido: al estirar la pieza estos objetos comparten la zona (la del centro del conjunto) y no se separan."""
    _ng[0] += 1
    for q in plano(O):
        if isinstance(q, bpy.types.Object): q["grp"] = _ng[0]   # algunas funciones devuelven tambien medidas
    return O
def conjunto(fn):
    """Decorador: lo que arma la funcion (caja + conectores + tapa...) es un conjunto rigido."""
    return functools.wraps(fn)(lambda *a, **k: junto(fn(*a, **k)))
def suelto(O):
    """Objeto repetido a lo largo de la pieza: al estirar, cada copia se corre por su cuenta sin deformarse."""
    for q in plano(O): q["isl"] = 1
    return O
def _islas(me, co):
    """Numero de cuerpo suelto de cada vertice (los vertices repetidos en el mismo lugar cuentan como uno)."""
    ix = np.unique(np.round(co / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel(); e = ix[_leer(me.edges, "vertices", len(me.edges) * 2, np.int32).reshape(-1, 2)]; r = np.arange(ix.max() + 1)
    while True:
        m = np.minimum(r[e[:, 0]], r[e[:, 1]]); q = r.copy(); np.minimum.at(q, e[:, 0], m); np.minimum.at(q, e[:, 1], m); q = q[q]
        if (q == r).all(): return r[ix]
        r = q
def _pegado(o): return o.name.split(".")[0] in ("cinta", "parche") or any(m and m.name.split(".")[0] == "calco" for m in o.data.materials)
def zonificar(objs, f):
    """Reparte la capa 'zona': pared lin = f(z) por vertice; conjunto rigido = f(centro); suelto = por copia; calcomanias y cintas = la del objeto que tienen debajo."""
    D = []; G = {}; Z = {}
    for o in objs:
        co = _leer(o.data.vertices, "co", len(o.data.vertices) * 3, np.float32).reshape(-1, 3); lo, hi = co.min(0), co.max(0); D.append((o, co, lo, hi))
        if o.get("grp") and not o.get("zf") and not o.get("lin"): g = G.setdefault(o["grp"], [1e9, -1e9]); g[0] = min(g[0], lo[2]); g[1] = max(g[1], hi[2])
    for o, co, lo, hi in D:
        if o.get("zf"): z = _leer(o.data.attributes["zona"].data, "value", len(co), np.float32); Z[o] = float(z[0]) if np.ptp(z) < 1e-5 else None; continue
        if _pegado(o) and not o.get("lin"): continue
        if o.get("lin"): zona(o, lambda x, y, z: f(z)); Z[o] = None
        elif o.get("isl"):
            i = _islas(o.data, co); a = np.full(i.max() + 1, 1e9); b = -a; np.minimum.at(a, i, co[:, 2]); np.maximum.at(b, i, co[:, 2]); v = np.array([f(q) if q < 1e8 else 0 for q in (a + b) / 2]); B._attr(o.data, "zona", v[i]); Z[o] = None
        else: a, b = G[o["grp"]] if o.get("grp") else (lo[2], hi[2]); Z[o] = f((a + b) / 2); B._attr(o.data, "zona", Z[o])
    A = {}
    for o, co, lo, hi in D:
        if o in Z: continue
        m = co.mean(0); c = Vector(co[np.argmin(((co - m) ** 2).sum(1))]); mejor = (.02, None)
        for q, _, l, h in D:
            if q is o or q not in Z or _pegado(q) or (np.array(c) < l - .015).any() or (np.array(c) > h + .015).any(): continue
            if q not in A: A[q] = BVHTree.FromPolygons([v.co for v in q.data.vertices], [tuple(p.vertices) for p in q.data.polygons])
            d = A[q].find_nearest(c, mejor[0])[3]
            if d is not None and d < mejor[0]: mejor = (d, q)
        v = Z.get(mejor[1]); B._attr(o.data, "zona", f(c.z) if v is None else v)

# ---- calcomanias, cintas y parches: se apoyan sobre lo que tienen debajo
_cm = B._calco_malla
def _calco_malla(n, nu, nv, f):
    o = _cm(n, nu, nv, f); o["cal"], o["cu"], o["cv"] = n, nu, nv; return o   # cada calcomania recuerda su dibujo y su reticula
if _cm.__module__ == B.__name__: B._calco_malla = _calco_malla
class Fondo:
    """Superficie de la pieza (sin calcomanias) para medir a que distancia queda lo que se le pega. Crece con cada cinta que se asienta."""
    def __init__(s, objs): s.t = []; s.mas(objs)
    def mas(s, objs):   # con los mismos triangulos que dibujan Blender y el motor (en telas con relieve la otra diagonal difiere centimetros)
        vs, fs, k = [], [], 0
        for o in objs: me = o.data; me.calc_loop_triangles(); n = len(me.vertices); vs += _leer(me.vertices, "co", n * 3, np.float32).reshape(-1, 3).tolist(); fs += (_leer(me.loop_triangles, "vertices", len(me.loop_triangles) * 3, np.int32).reshape(-1, 3) + k).tolist(); k += n
        if fs: s.t.append(BVHTree.FromPolygons(vs, fs, all_triangles=True))
    def mide(s, P, N, h, up=None):
        """Distancia (hacia adentro) de cada punto a la superficie; nan si no hay nada debajo."""
        up = up or min(.05, max(.006, .3 * h)); dn = min(.30, max(.03, .8 * h)); r = np.full(len(P), np.nan)
        for i, (p, n) in enumerate(zip(P, N)):
            t = [q for q in (A.ray_cast(Vector(p) + Vector(n) * up, -Vector(n), up + dn)[3] for A in s.t) if q is not None]
            if t: r[i] = min(t) - up
        return r
def _nivel(d, w):
    """El escalon mas poblado de una lista de distancias: (lo mas alto del escalon, cantidad)."""
    q = np.sort(d[np.isfinite(d)])
    if not len(q): return 0.0, 0
    k = np.searchsorted(q, q + w, side="right") - np.arange(len(q)); i = int(np.argmax(k - np.minimum(3, np.abs(q) / (4 * w)))); return float(q[i]), int(k[i])
def _cuadratica(U, V, d, w):
    """Superficie cuadratica robusta d(u, v): ignora pernos y cables. Devuelve (funcion, puntos que la siguen)."""
    ok = np.isfinite(d)
    if ok.sum() < 12: return None, 0
    X = lambda u, v: np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], -1); a, b = X(U[ok], V[ok]), d[ok]; p = np.ones(len(b))
    for _ in range(25): c = np.linalg.lstsq(a * p[:, None], b * p, rcond=None)[0]; e = np.abs(b - a @ c); p = 1 / np.sqrt(np.maximum(e, w * .15))
    e = b - a @ c; k = np.abs(e) < w; m = float(e[k].min()) if k.any() else 0.0; return (lambda u, v: X(u, v) @ c + m), int(k.sum())
_MANCHAS = {"polvo", "oxido", "hollin", "aceite", "humedad", "negro", "quemadura", "rasponazo", "saltado"}; _KM = 9; _g = (np.arange(_KM) + .5) / _KM; _U, _V = [q.ravel() for q in np.meshgrid(_g, _g)]
def _bil(F, u, v):
    """Interpolacion bilineal de una reticula F[fila, columna, ...] con u, v en 0..1."""
    nv, nu = F.shape[0] - 1, F.shape[1] - 1; x, y = np.clip(u, 0, 1) * nu, np.clip(v, 0, 1) * nv; i, j = np.minimum(x.astype(int), nu - 1), np.minimum(y.astype(int), nv - 1); x, y = [(q - w).reshape(q.shape + (1,) * (F.ndim - 2)) for q, w in ((x, i), (y, j))]
    return (F[j, i] * (1 - x) + F[j, i + 1] * x) * (1 - y) + (F[j + 1, i] * (1 - x) + F[j + 1, i + 1] * x) * y
def _cuadros(D): Q = np.pad(D, 1, mode="edge"); n, m = D.shape; return np.stack([Q[1 + i:n + 1 + i, 1 + j:m + 1 + j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
def _apoyar(A, G, e, que="", corta=False):
    """Apoya en A la reticula G[fila, columna, xyz], que mira hacia afuera, a la distancia e. Fondo parejo: la baja entera; curvo: superficie cuadratica; tela o relieve: lo sigue.
    Las manchas (corta) se recortan donde no hay nada debajo; los rotulos y cintas se corren al lugar apoyado mas cercano. -> (puntos, normales, u, v, columnas, filas, celdas utiles)"""
    K = _KM; nv, nu = G.shape[0] - 1, G.shape[1] - 1; al = np.linalg.norm(G[-1, 0] - G[0, 0]); an = np.linalg.norm(np.diff(G[0], axis=0), axis=1).sum(); h = min(al, an); w = max(.0015, .012 * h); tol = min(.02, max(.004, .05 * h))
    def nor(u, v): t = 1e-3; u, v = np.clip(u, t, 1 - t), np.clip(v, t, 1 - t); q = np.cross(_bil(G, u + t, v) - _bil(G, u - t, v), _bil(G, u, v + t) - _bil(G, u, v - t)); return q / np.maximum(np.linalg.norm(q, axis=-1, keepdims=True), 1e-12)
    ka, kc = [min(24, max(9, round(6 * q / h))) for q in (an, al)]
    def probar(X):
        """Mide con la reticula corrida X metros en su plano: (funcion de altura, parte en el aire, bajada media, si es pareja)."""
        P, N = _bil(G, _U, _V) + X, nor(_U, _V); d = A.mide(P, N, h); hay = np.isfinite(d).mean()
        if hay < .5: t = A.mide(P, N, h, .07); d = t if np.isfinite(t).mean() > hay + .2 else d   # habia quedado enterrada
        q0, k0 = _nivel(d, w); par = k0 >= .72 * K * K
        if par: fn = lambda u, v: np.full(u.shape, q0)
        else:
            fn, k1 = _cuadratica(_U, _V, d, max(w, .0025)); q0 = float(np.nanmedian(d)) if np.isfinite(d).any() else 0.0
            if k1 < .60 * K * K or (np.nan_to_num(d, nan=9.0) - fn(_U, _V) < -.0012).mean() > .06:   # relieve: se mide mas fino y se sigue, sin bajar a los huecos ni trepar a lo que sobresale mucho
                par = None; x, y = np.meshgrid((np.arange(ka) + .5) / ka, (np.arange(kc) + .5) / kc); D = A.mide(_bil(G, x.ravel(), y.ravel()) + X, nor(x.ravel(), y.ravel()), h); D = np.clip(np.where(np.isfinite(D), D, q0), q0 - .5 * h, q0 + .4 * h).reshape(kc, ka); D = np.median(_cuadros(D), axis=0)
                fn = lambda u, v: _bil(D, (u * ka - .5) / (ka - 1), (v * kc - .5) / (kc - 1))
        return fn, float((np.nan_to_num(d, nan=9.0) - fn(_U, _V) > tol).mean()), q0, par
    X = np.zeros(3); fn, ha, q0, par = probar(X); a, c = nu, nv; f = lambda: f"en el aire {ha:.0%}, a {q0 * 1000:.0f} mm, {an * 1000:.0f} x {al * 1000:.0f} mm, centro ({', '.join(f'{x:.3f}' for x in G.mean((0, 1)))})"
    if ha > .06 and not corta:
        i, j = (G[0, -1] - G[0, 0]) / max(np.linalg.norm(G[0, -1] - G[0, 0]), 1e-9), (G[-1, 0] - G[0, 0]) / max(al, 1e-9); mejor = None
        for m, p, q in sorted((math.hypot(p, q), p, q) for p in np.linspace(-1, 1, 9) for q in np.linspace(-1, 1, 9)):
            t = i * p * .8 * h + j * q * .8 * h; r = probar(t)
            if abs(r[2] - q0) < .02 + .1 * h and r[1] < .04: mejor = t, r; break
        if mejor: X, (fn, ha, q0, par) = mejor
        elif ha > .12: print(f"    {que}: {f()}")
    if par is None: a, c = [max(t, min(20, max(8, round(8 * q / h)))) for t, q in ((nu, an), (nv, al))]
    elif not par and max(nu, nv) < 8: a, c = max(nu, min(10, max(4, round(5 * an / h)))), max(nv, min(10, max(4, round(5 * al / h))))
    if corta and ha > .03: a, c = max(a, min(16, round(9 * an / h))), max(c, min(16, round(9 * al / h)))
    u, v = [q.ravel() for q in np.meshgrid(np.linspace(0, 1, a + 1), np.linspace(0, 1, c + 1))]; n = nor(u, v); P = _bil(G, u, v) + X - n * (fn(u, v) - e)[:, None]
    if par is None:   # donde la tela todavia la atraviesa se levantan los vertices vecinos, lo justo
        q, nn = P.reshape(c + 1, a + 1, 3).copy(), n.reshape(c + 1, a + 1, 3); S_ = [(.5, .5), (0, .5), (.5, 0), (1, .5), (.5, 1), (.25, .25), (.75, .75), (.25, .75), (.75, .25), (0, 0), (1, 1)]
        for _ in range(5):
            dd = np.zeros((c, a))
            for x, y in S_:
                g = lambda F: ((F[:-1, :-1] * (1 - x) + F[:-1, 1:] * x) * (1 - y) + (F[1:, :-1] * (1 - x) + F[1:, 1:] * x) * y).reshape(-1, 3)
                t = A.mide(g(q), g(nn), h, .035).reshape(c, a); dd = np.maximum(dd, np.clip(np.where(np.isfinite(t), e * .6 - t, 0), 0, .2 * h))
            if dd.max() < 2e-4: break
            r = np.zeros((c + 1, a + 1))
            for k, m in ((0, 0), (0, 1), (1, 0), (1, 1)): r[k:c + k, m:a + m] = np.maximum(r[k:c + k, m:a + m], dd)
            q += nn * r[..., None]
        P = q.reshape(-1, 3)
    if not (corta and ha > .03): return P, n, u, v, a, c, None
    x, y = [(q.ravel() + .5) / t for q, t in zip(np.meshgrid(np.arange(a), np.arange(c)), (a, c))]; t = A.mide(_bil(G, x, y), nor(x, y), h); return P, n, u, v, a, c, (np.nan_to_num(t, nan=9.0) - fn(x, y) < tol).reshape(c, a)
def _datos(o): a = o.data.attributes.get("zona"); n = len(o.data.vertices); return _leer(o.data.vertices, "co", n * 3, np.float32).reshape(-1, 3).astype(float), _leer(a.data, "value", n, np.float32) if a else None
def _hereda(q, o, zz):
    for k in ("lin", "zf", "grp", "isl"):
        if o.get(k): q[k] = o[k]
    if zz: B._attr(q.data, "zona", [float(x) for x in zz])
    return q
def asentar(id, objs):
    """Las funciones de dibujo dejan cada calcomania o cinta a la altura teorica; aca baja (o sube) hasta la chapa real, y si el fondo es curvo o blando se adapta a el. Avisa lo que queda sin apoyo."""
    C = [o for o in objs if o.get("cal")]; T = [o for o in objs if o.get("cta") and o not in C]; S = {}; hechas = []
    if not C and not T: return objs
    A = Fondo([o for o in objs if o not in C and o not in T])
    for o in T:   # cintas en orden de apilado: cada una pasa a ser fondo de las siguientes
        co, zo = _datos(o); s_ = o["cta"]; m = 20 if s_ < 0 else 6 * (s_ + 1); vs, fs, zz = [], [], []
        for b in range(0, len(co), m):
            q = co[b:b + m]; ix = np.array([[14 - j, 15 + j] for j in range(5)]) if s_ < 0 else (m // 2 + np.arange(m // 2)).reshape(3, -1); G = q[ix]; n = np.cross(G[0, -1] - G[0, 0], G[-1, 0] - G[0, 0]); g = float(np.median([(x - y) @ (n / np.linalg.norm(n)) for x, y in zip(q[m // 2:], q[:m // 2])])); g = min(max(g, .0008), .02)
            P, N, u, v, a, c, _ = _apoyar(A, G, g + .0004, f"cinta {o.data.materials[0].name} en {id}"); k = len(vs); W = a + 1; B_ = list(range(W)) + [W * j + a for j in range(1, c + 1)] + [W * c + i for i in range(a - 1, -1, -1)] + [W * j for j in range(c - 1, 0, -1)]; F = [(j * W + i, j * W + i + 1, (j + 1) * W + i + 1, (j + 1) * W + i) for j in range(c) for i in range(a)]; t = len(P)
            P = np.concatenate([P, P[B_] - N[B_] * (g + .0010)]); F += [(B_[(i + 1) % len(B_)], B_[i], t + i, t + (i + 1) % len(B_)) for i in range(len(B_))]; vs += [tuple(p) for p in P.tolist()]; fs += [tuple(k + i for i in f) for f in F]
            if zo is not None: y = _bil(zo[b:b + m][ix], u, v); zz += list(y) + list(y[B_])
        S[o] = _hereda(obj(o.name.split(".")[0], vs, fs, o.data.materials[0].name, suave=35), o, zz); A.mas([S[o]])
    for o in C:
        n, nu, nv = o["cal"], o["cu"], o["cv"]; co, zo = _datos(o); G = co.reshape(-1, nv + 1, nu + 1, 3); vs, fs, uv, zz = [], [], [], []; u0, v0, u1, v1, _ = B._calco_uv(n)
        for b, g in enumerate(G):
            h = min(np.linalg.norm(g[-1, 0] - g[0, 0]), np.linalg.norm(g[0, -1] - g[0, 0])); m = g.mean((0, 1)); t = sum(np.linalg.norm(m - y) < .5 * (h + x) for y, x in hechas); hechas.append((m, h)); e = min(.002, max(.0004, .004 * h)) + .0002 * min(4, t)
            P, N, u, v, a, c, ok = _apoyar(A, g, e, f"calcomania {n} en {id}", n.split("_")[0] in _MANCHAS); k = len(vs); vs += [tuple(p) for p in P.tolist()]; zz += list(_bil(zo.reshape(-1, nv + 1, nu + 1)[b], u, v)) if zo is not None else []
            for j in range(c):
                for i in range(a):
                    if ok is not None and not ok[j, i]: continue
                    t = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); fs.append(tuple(k + y * (a + 1) + x for x, y in t)); uv.append([(u0 + (u1 - u0) * x / a, v0 + (v1 - v0) * y / c) for x, y in t])
        S[o] = _hereda(obj("calco_" + n, vs, fs, "calco", uv, suave=80), o, zz)
    r = [S.get(o, o) for o in objs]
    for o in S: quitar(o)
    return r

_CABLE = {"hollin", "goma", "tela_gris", "plastico_negro", "plastico_blanco", "plastico_naranja", "plastico_azul", "plastico_rojo", "plastico_verde"}
_ESF = [Vector((math.sqrt(1 - z * z) * math.cos(i * 2.39996), math.sqrt(1 - z * z) * math.sin(i * 2.39996), z)) for i, z in ((i, 1 - (2 * i + 1) / 220) for i in range(220))]; conexiones = []
class Cuerpos:
    """Los objetos de una pieza por separado: si una punta toca algo, si esta adentro de un macizo, y que tiene enfrente."""
    def __init__(s, objs): s.o = objs; s.c = [_datos(o)[0] for o in objs]; s.lo, s.hi = [np.array([getattr(c, k)(0) if len(c) else (9e9,) * 3 for c in s.c]).reshape(-1, 3) for k in ("min", "max")]; s.a = {}
    def arbol(s, i):
        if i not in s.a: me = s.o[i].data; me.calc_loop_triangles(); s.a[i] = BVHTree.FromPolygons(s.c[i].tolist(), _leer(me.loop_triangles, "vertices", len(me.loop_triangles) * 3, np.int32).reshape(-1, 3).tolist(), all_triangles=True)
        return s.a[i]
    def cerca(s, p, d, menos): return [i for i in np.flatnonzero(((s.lo - d <= p) & (s.hi + d >= p)).all(1)) if i != menos]
    def toca(s, Q, d, menos): return any(s.arbol(i).find_nearest(Vector(q), d)[0] is not None for i in s.cerca(Q.mean(0), d + float(np.ptp(Q, 0).max()), menos) for q in Q)
    def dentro(s, p, menos):
        for i in s.cerca(p, 1e-4, menos):
            if s.o[i].get("tn"): continue
            n = 0
            for d in (_ESF[37], _ESF[101], _ESF[163]):
                q = Vector(p); k = 0
                while k < 80:
                    h = s.arbol(i).ray_cast(q, d, 40)[0]
                    if h is None: break
                    k += 1; q = h + d * 1e-5
                n += k % 2
            if n > 1: return True
        return False
    def rayo(s, p, d, l, I): return min(((h[3], i, h[0], h[1]) for i, h in ((i, s.arbol(i).ray_cast(p, d, l)) for i in I) if h[0] is not None), key=lambda t: t[0], default=None)
def _puntas(o, co):
    """(indice, centro, tangente hacia afuera, radio, anillo) de cada extremo de un tubo, o de cada copia si esta repetido."""
    n, l = o["tn"], o["tl"]; r = []
    for b in range(0, len(co) - n * l + 1, n * l):
        for i, j in ((0, 1), (n - 1, n - 2)): A, Z = co[b + i * l:b + (i + 1) * l], co[b + j * l:b + (j + 1) * l]; p = A.mean(0); t = p - Z.mean(0); r.append((b + i * l, p, Vector(t).normalized(), float(np.linalg.norm(A[0] - p)), np.vstack((A, p[None]))))
    return r
def es_lateral(id):
    """La pieza se pega al costado del cohete: x = 0 es el fuselaje."""
    try: return "__" not in id and pieza_cat(id).get("rad") == 1
    except KeyError: return False
def conectar(id, objs, lim=.11):
    """Un cable que termina a pocos centimetros de la pieza se prolonga en curva hasta la superficie firme mas cercana y entra por un prensacable."""
    I = [i for i, o in enumerate(objs) if o.get("tn") and not o.get("libre") and o.data.materials[0].name.split(".")[0] in _CABLE]
    if not I: return objs
    K = Cuerpos([o for o in objs if not o.get("cal") and not o.get("cta")]); lado = es_lateral(id); nuevos = []
    for o in (objs[i] for i in I):
        k = K.o.index(o); zo = _datos(o)[1]
        for v, p, t, r, Q in _puntas(o, K.c[k]):
            if lado and p[0] < .007 or K.toca(Q, .0012 + .06 * r, k) or K.dentro(p, k): continue   # en las laterales, x = 0 es el fuselaje
            P = Vector(p); J = K.cerca(p, lim, k); c = []; mt = o.data.materials[0].name; h = K.rayo(P, t, r * 3 + .004, J)
            if not h: h = min(((x[3], i, x[0]) for i, x in ((i, K.arbol(i).find_nearest(P, r * 1.6 + .003)) for i in J) if x[0] is not None and (x[0] - P).dot(t) > -.2 * r), key=lambda x: x[0], default=None)
            if h:   # quedo a un pelo de lo que tiene al lado: sigue derecho
                x = _tubo("cable", [P - t * r * .3, h[2] + (h[2] - P).normalized() * r * .4], r * .985, mt, o["tl"]); nuevos.append(_hereda(x, o, [zo[v]] * len(x.data.vertices) if zo is not None else None)); conexiones.append((id, tuple(round(float(y), 3) for y in p), round(h[0] * 1000), round(r * 1000, 1), "recto a " + K.o[h[1]].name)); continue
            for d in _ESF:
                h = K.rayo(P, d, lim, J)
                if h: c.append((h[0] * (1.7 - .7 * d.dot(t)), d, h))
            for _, d, (l, i, q, n) in sorted(c, key=lambda x: x[0]):
                if n.dot(d) > 0: n = -n
                if n.dot(d) > -.35 or n.dot(t) > .8: continue
                M = marco(q, n); ok = 0
                for a in range(6): h = K.arbol(i).ray_cast(M @ (pol(r * 2.1, 60 * a) + Vector((0, 0, r * 2))), -n, r * 2.7); ok += h[0] is not None and abs(h[1].dot(n)) > .8 and h[3] > r * 1.3
                if ok < 6: continue
                g = min(1.0, l / (r * 2.6)); e = q + n * r * 1.9 * g; pts = bez(P - t * r * .4, t, e, n, .45, 8) + [q - n * r * .3]
                w = [_tubo("cable", pts, r * .985, mt, 6 if o["tl"] < 8 else 8), poner(torno("prensa", [(r * 2.05, 0), (r * 2.05, r * .45 * g), (r * 1.7, r * .55 * g), (r * 1.7, r * 1.3 * g), (r * 1.3, r * 1.7 * g), (r * 1.0, r * 1.7 * g)], "aluminio_negro", 10, suave=30), M)]
                nuevos += [_hereda(x, o, [zo[v]] * len(x.data.vertices) if zo is not None else None) for x in w]; conexiones.append((id, tuple(round(float(x), 3) for x in p), round(l * 1000), round(r * 1000, 1), K.o[i].name)); break
            else: conexiones.append((id, tuple(round(float(x), 3) for x in p), -1, round(r * 1000, 1), "")); print(f"  aviso {id}: cable suelto en ({p[0]:.3f}, {p[1]:.3f}, {p[2]:.3f})")
    return objs + nuevos

# ---- nada flota: lo que quedo a unos milimetros de su apoyo se arrima solo
SUELO = {"lanzador_agua", "varilla_guia", "riel_lanzamiento", "estacion_cientifica", "bandera"}; arrimes = []   # piezas apoyadas en el piso (z = 0 cuenta como apoyo)
def arrimar(id, objs, lim=.036):
    """Arma el grafo de contactos entre todos los cuerpos y corre cada grupo suelto lo justo hasta tocar a su vecino mas cercano. Avisa lo que queda lejos
    o es demasiado grande para moverlo."""
    C = []; pega = []
    for o in objs:
        if o.get("cal") or o.get("cta") or _pegado(o): pega.append(o); continue
        if not o.data.polygons: continue
        me = o.data; co = _datos(o)[0]; me.calc_loop_triangles(); tr = _leer(me.loop_triangles, "vertices", len(me.loop_triangles) * 3, np.int32).reshape(-1, 3); ix = _islas(me, co)
        s = np.argsort(ix, kind="stable"); it = ix[tr[:, 0]]; st = np.argsort(it, kind="stable"); loc = np.zeros(len(co), int); T_ = dict(zip(np.unique(it), np.split(st, np.flatnonzero(np.diff(it[st])) + 1)))
        for v in np.split(s, np.flatnonzero(np.diff(ix[s])) + 1):
            t = T_.get(ix[v[0]])
            if t is not None: loc[v] = np.arange(len(v)); C.append([o, v, co[v], loc[tr[t]]])
    N = len(C)
    if N < 2: return objs
    lo, hi = np.array([c[2].min(0) for c in C]), np.array([c[2].max(0) for c in C]); tam = float(np.linalg.norm(hi.max(0) - lo.min(0))); tol = max(.0012, .0004 * tam); A = {}; macizo = {}; pa = list(range(N)); mov = np.zeros((N, 3))
    def ar(i):
        if i not in A: A[i] = BVHTree.FromPolygons(C[i][2].tolist(), C[i][3].tolist(), all_triangles=True)
        return A[i]
    def f(x):
        while pa[x] != x: pa[x] = pa[pa[x]]; x = pa[x]
        return x
    def toca(i, j):
        if len(C[i][2]) > len(C[j][2]): i, j = j, i
        if ar(i).overlap(ar(j)): return True
        for a, b, n in ((i, j, 80), (j, i, 80)):
            q = C[a][2]; q = q[((q >= lo[b] - tol) & (q <= hi[b] + tol)).all(1)]
            if any(ar(b).find_nearest(Vector(p), tol)[0] is not None for p in q[np.linspace(0, len(q) - 1, min(n, len(q))).astype(int)]): return True
        if j not in macizo:   # cerrado: cada arista con sus dos caras
            t = np.unique(np.round(C[j][2] / 2e-5).astype(np.int64), axis=0, return_inverse=True)[1].ravel()[C[j][3]]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]; e = np.sort(t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1); macizo[j] = bool(len(e)) and not (np.unique(e, axis=0, return_counts=True)[1] % 2).any()
        if not macizo[j]: return False
        n = 0
        for d in (_ESF[37], _ESF[101], _ESF[163]):   # adentro de un macizo
            q = Vector(C[i][2][0]); k = 0
            while k < 60:
                h = ar(j).ray_cast(q, d, 60)[0]
                if h is None: break
                k += 1; q = h + d * 1e-5
            n += k % 2
        return n > 1
    lado = es_lateral(id); b = np.flatnonzero(lo[:, 0] <= .0075) if lado else np.flatnonzero(lo[:, 2] <= .004) if id in SUELO else []
    for i in b[1:]: pa[f(i)] = f(b[0])
    vol = np.prod(np.maximum(hi - lo, 1e-4), axis=1)
    for i in np.argsort(-vol):
        J = np.flatnonzero(((lo <= hi[i] + tol) & (hi >= lo[i] - tol)).all(1))
        for j in J[np.argsort(-vol[J])]:
            if f(i) != f(j) and toca(i, j): pa[f(j)] = f(i)
    G = {}
    for i in range(N): G.setdefault(f(i), []).append(i)
    if len(G) < 2: return objs
    caja_ = lambda g: (lo[g].min(0), hi[g].max(0)); medida = lambda g: float(np.linalg.norm(np.subtract(*caja_(g)))); m = f(b[0]) if len(b) else max(G, key=lambda k: np.prod(np.maximum(np.ptp(caja_(G[k]), axis=0), 1e-3)) * len(G[k]))
    def hueco(g):
        """Distancia al vecino mas cercano: (d, corrimiento, cuerpo vecino o -1 si es el fuselaje)."""
        a, b_ = caja_(g); s = set(g); mejor = (lim * 1.02, None, None); P_ = np.concatenate([C[i][2] for i in g]); mu = lambda q, n: q[np.linspace(0, len(q) - 1, min(len(q), n)).astype(int)] if len(q) else q
        if lado and a[0] < mejor[0]: mejor = (float(a[0]), np.array((-a[0] + .002, 0, 0)), -1)
        for r in (.012, lim * 1.02):
            for j in np.flatnonzero(((lo <= b_ + r) & (hi >= a - r)).all(1)):
                if j in s: continue
                for p in mu(P_[((P_ >= lo[j] - min(r, mejor[0])) & (P_ <= hi[j] + min(r, mejor[0]))).all(1)], 500):
                    h = ar(j).find_nearest(Vector(p), min(r, mejor[0]))
                    if h[0] is not None and h[3] < mejor[0]: mejor = (h[3], np.array(h[0]) - p, j)
                q = C[j][2]; q = mu(q[((q >= a - r) & (q <= b_ + r)).all(1)], 300)
                for i in (g if len(g) < 40 else sorted(g, key=lambda i: -vol[i])[:40]):
                    for p in q[((q >= lo[i] - r) & (q <= hi[i] + r)).all(1)]:
                        h = ar(i).find_nearest(Vector(p), min(r, mejor[0]))
                        if h[0] is not None and h[3] < mejor[0]: mejor = (h[3], p - np.array(h[0]), j)
            if mejor[1] is not None and mejor[0] <= r: break
        return mejor
    def correr(g, v):
        for i in g: C[i][2] = C[i][2] + v; lo[i] += v; hi[i] += v; mov[i] += v; A.pop(i, None)
    apoyo = []   # calcomanias y cintas: siguen al cuerpo que tienen debajo
    for o in pega:
        c = _datos(o)[0]; q = Vector(c[np.argmin(((c - c.mean(0)) ** 2).sum(1))]); x = min(((h[3], i) for i, h in ((i, ar(i).find_nearest(q, .02)) for i in np.flatnonzero(((lo - .02 <= q) & (hi + .02 >= q)).all(1))) if h[0] is not None), default=None)
        apoyo.append(x[1] if x else None)
    H = {k: hueco(g) for k, g in G.items() if k != m}; cab = lambda o: o.get("tn") and o.data.materials[0].name.split(".")[0] in _CABLE   # las puntas de los cables las resuelve conectar()
    while H:
        k = min(H, key=lambda k: H[k][0]); d, v, j = H[k] = hueco(G[k])
        if d > min((h[0] for h in H.values())) + 1e-6: continue
        if v is None: break
        o = m if j == -1 else f(j); q = k; chico = medida(G[k]) < .45 * tam
        if o != m and medida(G[o]) < medida(G[k]): q, v, chico = o, -v, medida(G[o]) < .45 * tam
        x = C[max(G[q], key=lambda i: vol[i])][0]; n_ = x.name.split(".")[0]
        if d > tol and n_ != "losa" and not cab(x):
            if chico: correr(G[q], v * (1 + .0008 / max(d, 1e-5))); arrimes.append((id, n_, x.data.materials[0].name, round(d * 1000, 1), len(G[q]), tuple(np.round(sum(caja_(G[q])) / 2, 3).tolist())))
            else: print(f"  aviso {id}: {n_} ({x.data.materials[0].name}, {len(G[q])} cuerpos) queda a {d * 1000:.1f} mm de su apoyo en {np.round(sum(caja_(G[q])) / 2, 2).tolist()}")
        r_ = m if o == m else o; z = k if r_ == o else o; pa[z] = r_; G[r_] = G[r_] + G.pop(z); H.pop(z, None)
        if r_ != m: H[r_] = hueco(G[r_])
    for k in H: x = C[max(G[k], key=lambda i: vol[i])][0]; medida(G[k]) > .02 and not cab(x) and print(f"  aviso {id}: {x.name.split('.')[0]} ({x.data.materials[0].name}, {len(G[k])} cuerpos) flota en {np.round(sum(caja_(G[k])) / 2, 2).tolist()}")
    for o in {c[0] for i, c in enumerate(C) if mov[i].any()}:
        a = _datos(o)[0].copy()
        for i, c in enumerate(C):
            if c[0] is o: a[c[1]] = c[2]
        o.data.vertices.foreach_set("co", a.astype(np.float32).ravel()); o.data.update()
    for o, i in zip(pega, apoyo):
        if i is not None and mov[i].any(): o.data.transform(Matrix.Translation(mov[i])); o.data.update()
    return objs

def armar(id, objs, eng=None, f=None, largo=0.0, ancla=None, kmin=None, **k):
    """Pieza lista: f(z) = zona de estirado. 'ancla' = zona del origen (la altura que no se mueve): 0 la base, .5 pieza lateral centrada, 1 crece hacia abajo.
    Datos para el motor, con los nombres de los otros paquetes: x.zonas = zona de cada enganche; x.centrada = 1 si z' = z s + (zona - 1/2) dz; x.ancla solo si es
    otra; x.kmin = proporcion L / (Ldef D/Ddef) debajo de la cual los herrajes se encimarian (ahi conviene achatar en Z por k/kmin y despues estirar)."""
    objs = asentar(id, conectar(id, arrimar(id, plano(objs)))); x = dict(k.pop("extra", {})); eng = list(eng or []); zs = {"abajo": 0, "arriba": 1, **k.pop("ze", {})}
    if f:
        zz = [v.co.z for o in objs for v in o.data.vertices]; zz = np.linspace(min(zz), max(zz), 500)
        zonificar(objs, f)
        ze = {e[0]: round(float(zs[e[0]] if e[0] in zs else f(e[1][2])), 3) for e in eng}
        if ze: x["zonas"] = ze
        if ancla == .5: x["centrada"] = 1
        elif ancla: x["ancla"] = ancla
        if kmin is None: kmin = max(.3, 1 - .9 / (float(max(np.diff([f(z) for z in zz]) / np.diff(zz))) * largo))   # el tramo que se comprime conserva al menos un decimo
        x["kmin"] = round(kmin, 2)
    if "ao" not in k: v = np.array([c for o in objs for c in o.bound_box], np.float32); k["ao"] = float(np.clip(np.linalg.norm(v.max(0) - v.min(0)) * .16, .02, 1.6))
    return Pieza(id, objs, eng, largo=largo if f else 0.0, extra=x, **k)
def pila(L, *otros): return [("abajo", (0, 0, 0)), ("arriba", (0, 0, L))] + list(otros)

# ---- cuerpos basicos
def bl(tam, mt, c=(0, 0, 0), b=0.0, M=None):
    """Bloque achaflanado (44 triangulos)."""
    x, y, z = [t / 2 for t in tam]
    if b <= 0: o = caja("b", tam, mt)
    else:
        b = min(b, x * .9, y * .9, z * .9); vs = []; S = (-1, 1); i = lambda a, s, d, k: ((a > 0) * 4 + (s > 0) * 2 + (d > 0)) * 3 + k
        for a in S:
            for s in S:
                for d in S: vs += [(a * x, s * (y - b), d * (z - b)), (a * (x - b), s * y, d * (z - b)), (a * (x - b), s * (y - b), d * z)]
        fs = []; Q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for a in S: fs += [[i(a, s, d, 0) for s, d in Q], [i(s, a, d, 1) for s, d in Q], [i(s, d, a, 2) for s, d in Q]]
        for a in S:
            for s in S: fs += [[i(a, s, -1, 0), i(a, s, -1, 1), i(a, s, 1, 1), i(a, s, 1, 0)], [i(a, -1, s, 0), i(a, -1, s, 2), i(a, 1, s, 2), i(a, 1, s, 0)], [i(-1, a, s, 1), i(-1, a, s, 2), i(1, a, s, 2), i(1, a, s, 1)]]
        for a in S:
            for s in S:
                for d in S: fs.append([i(a, s, d, 0), i(a, s, d, 1), i(a, s, d, 2)])
        out = []
        for f in fs:
            p = [Vector(vs[k]) for k in f]; m = sum(p, Vector()) / len(p); out.append(f if (p[1] - p[0]).cross(p[2] - p[0]).dot(m) > 0 else f[::-1])
        o = obj("b", vs, out, mt, suave=30)
    o.data.transform(Matrix.Translation(c))
    if M is not None: o.data.transform(M)
    o.data.update(); return o

def disco(r, h, mt, lados=24, b=None, z=0.0, M=None):
    """Disco/cilindro cerrado con borde achaflanado, base en z."""
    b = min(h * .3, r * .22) if b is None else b; o = torno("d", [(0, z), (r, z), (r, z + h - b), (r - b, z + h), (0, z + h)], mt, lados, suave=30); return poner(o, M) if M is not None else o
def aro(r0, r1, z0, z1, mt, lados=64, b=0.0):
    """Anillo macizo de seccion rectangular."""
    p = [(r0, z0), (r1 - b, z0), (r1, z0 + b), (r1, z1 - b), (r1 - b, z1), (r0, z1), (r0, z0)] if b else [(r0, z0), (r1, z0), (r1, z1), (r0, z1), (r0, z0)]
    return torno("a", p, mt, lados, suave=30)
def esf(r, mt, c=(0, 0, 0), lados=24, esc=(1, 1, 1)): return esfera("e", r, mt, c, lados, esc)

def hexa(r, h, mt): return torno("h", [(r, 0), (r, h * .75), (r * .82, h), (0, h)], mt, 6, suave=20)
def pern(Ms, r=.008, h=None, mt="titanio"): return repetir(hexa(r, h or r * .8, mt), list(Ms), 20)
def pern_circ(R, z, n, r=.01, mt="titanio", fase=0.0, abajo=False): return pern([Rot(fase + 360 * i / n) @ Tr(R, 0, z) @ (Rot(180, "X") if abajo else Matrix()) for i in range(n)], r, mt=mt)
def pern_cil(R, z, n, r=.01, mt="titanio", fase=0.0, a1=360.0): return pern([mc(R, fase + a1 * i / n, z) for i in range(n)], r, mt=mt)
def pts_rect(w, h, nx, ny): return [(-w / 2 + w * i / nx, s * h / 2) for i in range(nx + 1) for s in (-1, 1)] + [(s * w / 2, -h / 2 + h * j / ny) for j in range(1, ny) for s in (-1, 1)]
def pern_rect(w, h, nx, ny, r=.006, mt="titanio", z=0.0, M=None): M = M if M is not None else Matrix(); return pern([M @ Tr(x, y, z) for x, y in pts_rect(w, h, nx, ny)], r, mt=mt)
def remaches(Ms, r=.005, mt="aluminio"): return repetir(torno("r", [(r, 0), (r * .6, r * .5), (0, r * .62)], mt, 5, suave=60), Ms, 60)
def rem_cil(R, z, n, r=.005, mt="aluminio", a0=0.0, a1=360.0, incl=0.0): return remaches([mc(R, a0 + (a1 - a0) * (i + .5) / n, z, incl) for i in range(n)], r, mt)

def interp(perfil, z):
    for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
        if z0 <= z <= z1 and z1 > z0: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return perfil[0][0] if z < perfil[0][1] else perfil[-1][0]
def tramo(perfil, z0, z1): return [(interp(perfil, z0), z0)] + [p for p in perfil if z0 + 1e-4 < p[1] < z1 - 1e-4] + [(interp(perfil, z1), z1)]

def losa(perfil, a0, a1, g, mt, seg=8, b=None, fuera=0.0):
    """Placa curva sobre una superficie de revolucion: perfil [(r,z)] de abajo hacia arriba, angulos en grados, grosor g, canto en bisel b."""
    P = [Vector((r, z)) for r, z in perfil]; n = len(P); b = g if b is None else b; N = []
    for i in range(n): t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); N.append(Vector((t.y, -t.x)))
    P = [p + q * fuera for p, q in zip(P, N)]; Q = [p + q * g for p, q in zip(P, N)]; Q[0] += (Q[1] - Q[0]).normalized() * b; Q[-1] += (Q[-2] - Q[-1]).normalized() * b
    A0, A1 = gr(a0), gr(a1); rm = max(p.x for p in P); da = b / max(rm, 1e-3); vs = []; m = seg + 1; arc = [0.0]
    for i in range(1, n): arc.append(arc[-1] + (P[i] - P[i - 1]).length)
    for F, x0, x1 in ((P, A0, A1), (Q, A0 + da, A1 - da)):
        for p in F:
            for k in range(m): a = x0 + (x1 - x0) * k / seg; vs.append((p.x * math.cos(a), p.x * math.sin(a), p.y))
    o = m * n; fs = []; uv = []; U = lambda i, k: (rm * (A0 + (A1 - A0) * k / seg), arc[i])
    for i in range(n - 1):
        for k in range(seg): fs.append((o + i * m + k, o + i * m + k + 1, o + (i + 1) * m + k + 1, o + (i + 1) * m + k)); uv.append((U(i, k), U(i, k + 1), U(i + 1, k + 1), U(i + 1, k)))
    def canto(a, c, ua, uc): fs.append((a, c, c + o, a + o)); uv.append((ua, uc, (uc[0], uc[1] + g), (ua[0], ua[1] + g)))
    for k in range(seg): canto(k, k + 1, U(0, k), U(0, k + 1)); canto((n - 1) * m + k + 1, (n - 1) * m + k, U(n - 1, k + 1), U(n - 1, k))
    for i in range(n - 1): canto((i + 1) * m, i * m, U(i + 1, 0), U(i, 0)); canto(i * m + seg, (i + 1) * m + seg, U(i, seg), U(i + 1, seg))
    return obj("losa", vs, fs, mt, uv, suave=30)

def arrugar(o, amp, esc=.15, sem=0.0, ejes=(1, 1, 1)):
    """Ondula la superficie a lo largo de sus normales (manta termica, telas, chapa golpeada)."""
    me = o.data; q = Vector((sem * 7.3, sem * 3.1, sem * 5.7)); D = []
    for v in me.vertices: p = v.co / esc + q; D.append(v.normal * ((noise.noise(p) + .5 * noise.noise(p * 2.3)) * amp))
    for v, d in zip(me.vertices, D): v.co += Vector((d.x * ejes[0], d.y * ejes[1], d.z * ejes[2]))
    me.update(); return o
def cenir(q, o, g=.004):
    """Apoya una cinta o un refuerzo sobre la tela ya arrugada 'o' (los dos en el mismo marco, radial al eje Z), a distancia g."""
    A = BVHTree.FromPolygons([v.co for v in o.data.vertices], [tuple(p.vertices) for p in o.data.polygons])
    for v in q.data.vertices:
        r = math.hypot(v.co.x, v.co.y)
        if r < 1e-5: continue
        d = Vector((v.co.x / r, v.co.y / r, 0)); h = A.ray_cast(Vector((0, 0, v.co.z)) + d * (r + .3), -d, .6)
        if h[0]: v.co = h[0] + h[1] * (g if h[1].dot(d) > 0 else -g)
    q.data.update(); return q

def caja_mli(tam, mt="mli_oro", c=(0, 0, 0), n=5, rho=None, amp=None, esc=None, sem=0.0, M=None, suave=50):
    """Caja envuelta en manta termica: cantos blandos y caras onduladas."""
    h = [t / 2 for t in tam]; m = min(h); rho = min(rho or m * .16, m * .8); amp = m * .035 if amp is None else amp; esc = esc or max(h) * .55; G = []
    for e in h: k = max(2, round(n * e / max(h))); G.append([-e] + [-(e - rho) + 2 * (e - rho) * i / k for i in range(k + 1)] + [e])
    D, vs, fs = {}, [], []
    def V(p):
        k = tuple(round(c * 1e5) for c in p)
        if k not in D: D[k] = len(vs); vs.append(Vector(p))
        return D[k]
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            for i in range(len(G[u]) - 1):
                for j in range(len(G[w]) - 1):
                    q = []
                    for a, d in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): p = [0, 0, 0]; p[ax] = s * h[ax]; p[u] = G[u][a]; p[w] = G[w][d]; q.append(V(p))
                    fs.append(q if s > 0 else q[::-1])
    out = []
    for p in vs:
        q = Vector([max(-(e - rho), min(e - rho, a)) for a, e in zip(p, h)]); d = (p - q).normalized(); r = q + d * rho; f = r / esc + Vector((sem * 7.7, sem * 3.3, sem)); out.append(r + d * (noise.noise(f) + .5 * noise.noise(f * 2.7)) * amp)
    o = obj("mli", out, fs, mt, suave=suave); o.data.transform(Matrix.Translation(c))
    if M is not None: o.data.transform(M)
    o.data.update(); return o

def loft(secs, mt, cerrado=True, tapas=(True, True), suave=40):
    """Une secciones (listas de puntos 3D con igual cantidad). cerrado: cada seccion es un lazo."""
    m = len(secs[0]); vs = [p for s in secs for p in s]; fs, uv = [], []; mm = m if cerrado else m - 1; U = [0.0]; W = [0.0]; g = max(secs, key=lambda s: sum((Vector(s[(i + 1) % m]) - Vector(s[i])).length for i in range(m)))
    for i in range(1, m + 1): U.append(U[-1] + (Vector(g[i % m]) - Vector(g[i - 1])).length)
    for i in range(1, len(secs)): W.append(W[-1] + max((Vector(a) - Vector(b)).length for a, b in zip(secs[i], secs[i - 1])))
    for i in range(len(secs) - 1):
        for k in range(mm): k2 = (k + 1) % m; fs.append((i * m + k, i * m + k2, (i + 1) * m + k2, (i + 1) * m + k)); uv.append(((U[k], W[i]), (U[k + 1], W[i]), (U[k + 1], W[i + 1]), (U[k], W[i + 1])))
    if cerrado:
        for t, f in ((tapas[0], tuple(range(m))[::-1]), (tapas[1], tuple(range((len(secs) - 1) * m, len(secs) * m)))):
            if t: fs.append(f); uv.append([(U[j % m], 0) for j in f])
    o = obj("loft", vs, fs, mt, uv, suave=suave)
    if cerrado and all(tapas): arreglar_normales(o); sombreado(o, suave)
    return o
def suelda(o, d=1e-5):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

# ---- plomeria y electricidad
_tubo = B.tubo
def tubo(nombre, puntos, r, material, lados=12, curva=0.0, cerrado=False, tapas=True, seg=6, zonas=None):
    """El tubo de la biblioteca, con sus anillos anotados para que conectar() encuentre las puntas."""
    o = _tubo(nombre, puntos, r, material, lados, curva, cerrado, tapas, seg, zonas)
    if not cerrado: o["tn"], o["tl"] = len(puntos) if curva <= 0 or len(puntos) < 3 else 2 + (len(puntos) - 2) * (seg + 1), lados
    return o
def bez(p0, n0, p1, n1, t=.5, n=10):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).length * t; a, b = p0 + Vector(n0).normalized() * d, p1 + Vector(n1).normalized() * d
    return [p0 * (1 - s) ** 3 + a * 3 * s * (1 - s) ** 2 + b * 3 * s * s * (1 - s) + p1 * s ** 3 for s in (i / n for i in range(n + 1))]
def cable(p0, n0, p1, n1, r=.004, mt="hollin", t=.5, n=10, lados=6): return tubo("cable", bez(p0, n0, p1, n1, t, n), r, mt, lados)
def reparto(pts, n, f0=.5):
    """n marcos repartidos a lo largo de una polilinea (Z local = tangente)."""
    P = [Vector(p) for p in pts]; L = [0.0]; M = []
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    for i in range(n): s = L[-1] * (i + f0) / n; k = max(j for j in range(len(P) - 1) if L[j] <= s + 1e-9); t = (s - L[k]) / max(1e-9, L[k + 1] - L[k]); M.append(marco(P[k].lerp(P[k + 1], t), P[k + 1] - P[k]))
    return M
def precintos(pts, r, n, mt="cuerda"):
    """Ataduras de un mazo de cables."""
    return repetir(torno("p", [(r * 1.0, -r * .35), (r * 1.22, -r * .3), (r * 1.22, r * .3), (r * 1.0, r * .35)], mt, 8, suave=60), reparto(pts, n), 60)
@conjunto
def mazo(pts, r, mt="hollin", n=6, curva=0.0, lados=8, sujeta="cuerda"): return [tubo("mazo", pts, r, mt, lados, curva=curva)] + ([precintos(pts, r, n, sujeta)] if n else [])
def tuerca(M, r, mt="inox_usado"): return repetir(torno("t", [(r * .7, -r * .9), (r * 1.55, -r * .9), (r * 1.7, -r * .7), (r * 1.7, r * .5), (r * 1.4, r * .8), (r * .9, r * .9)], mt, 6, suave=25), M, 25)
@conjunto
def cano(pts, r, mt="aluminio", curva=None, lados=10, tuercas=(True, True), mtu="aluminio_negro"):
    """Tuberia rigida con codos y tuercas en las puntas."""
    P = [Vector(p) for p in pts]; curva = r * 3 if curva is None else curva; M = []
    if tuercas[0]: M.append(marco(P[0] + (P[1] - P[0]).normalized() * r * .86, P[1] - P[0]))
    if tuercas[1]: M.append(marco(P[-1] + (P[-2] - P[-1]).normalized() * r * .86, P[-2] - P[-1]))
    return [tubo("cano", P, r, mt, lados, curva=curva, seg=4)] + ([tuerca(M, r, mtu)] if M else [])
@conjunto
def conector(r=.012, mt="aluminio_oro", M=None, lados=10, mb="aluminio_cepillado"):
    """Conector circular con brida cuadrada, tuerca y cubierta; sale hacia +Z local (largo 2,7 r)."""
    O = [bl((r * 2.7, r * 2.7, r * .4), mb, (0, 0, r * .2), r * .12), torno("c", [(r * 1.05, r * .3), (r * 1.05, r * 1.35), (r * .8, r * 1.5), (r * .66, r * 2.4), (r * .4, r * 2.7), (0, r * 2.7)], mt, lados, suave=28)]
    return poner(O, M) if M is not None else O
@conjunto
def valvula(r=.02, mt="inox_usado", M=None, volante=True, mv="plastico_rojo"):
    O = [esf(r, mt, lados=12), poner(torno("v", [(r * .5, -r * 1.6), (r * .5, r * 1.6)], mt, 10), Rot(90, "Y")), torno("v", [(r * .45, 0), (r * .45, r * 1.7), (r * .7, r * 1.8), (r * .7, r * 2.4), (r * .34, r * 2.4), (r * .30, r * 2.82), (0, r * 2.86)], "aluminio_negro", 8, suave=30)]
    if volante: O.append(poner(toro("v", r * 1.1, r * .16, mv, 0, 16, 6), Tr(0, 0, r * 2.7))); O.append(bl((r * 2.1, r * .25, r * .16), mv, (0, 0, r * 2.7)))
    return poner(O, M) if M is not None else O
def aletas(w, h, alto, n, esp, mt, M=None):
    """Disipador: n aletas a lo largo de Y local sobre el plano z=0."""
    o = repetir(bl((esp, h, alto), mt, (0, 0, alto / 2)), [Tr(-w / 2 + w * (i + .5) / n, 0, 0) for i in range(n)]); return poner(o, M) if M is not None else o
@conjunto
def caja_elec(w, h, d, mt="aluminio_negro", con=2, rc=None, alet=0, pies=True, tapa=None, mcon="aluminio_oro", M=None, lado=-1, raro=None):
    """Caja electronica: chasis, tapa atornillada, patas de montaje, conectores en el canto y opcion de disipador. Base z=0, crece +Z.
    raro: indice de un conector reemplazado (otro material)."""
    k = min(w, h, d); b = k * .05; O = [bl((w, h, d * .9), mt, (0, 0, d * .45), b), bl((w * .94, h * .94, d * .1), tapa or mt, (0, 0, d * .93), b * .5)]; rp = min(k * .05, .006)
    O.append(pern([Tr(x, y, d * .98) for x, y in pts_rect(w * .84, h * .84, 2 if w > h * 1.3 else 1, 2 if h > w * 1.3 else 1)], rp, mt="inox_usado"))
    if pies: O += [repetir(bl((w * .16, h + k * .3, d * .06), mt, (0, 0, d * .03 - .0004), b * .3), [Tr(s * w * .34, 0, 0) for s in (-1, 1)]), pern([Tr(s * w * .34, t * (h / 2 + k * .085), d * .06) for s in (-1, 1) for t in (-1, 1)], rp * 1.2)]
    rc = rc or min(d * .24, w / max(con, 1) * .3)
    for i in range(con): O += conector(rc, "aluminio_negro" if i == raro else mcon, Tr(-w / 2 + w * (i + .5) / con, lado * h / 2, d * .45) @ Rot(-90 * lado, "X"))
    if alet: O.append(aletas(w * .9, h * .86, d * .22, alet, w * .9 / alet * .28, mt, Tr(0, 0, d * .97)))
    return poner(O, M) if M is not None else O
@conjunto
def asa(l, alto, r, mt="pintura_amarilla", M=None, pies=True, n=0):
    """Pasamanos: barra a lo largo de X local separada 'alto' del plano z=0."""
    z0 = r * .3 if pies else 0; O = [tubo("asa", [(-l / 2, 0, z0), (-l / 2, 0, alto), (l / 2, 0, alto), (l / 2, 0, z0)], r, mt, 8, curva=alto * .5, seg=3)]
    if pies: O.append(repetir(disco(r * 2.2, r * 1.2, "aluminio", 10), [Tr(s * l / 2) for s in (-1, 1)]))
    if n: O.append(repetir(torno("p", [(r * .8, 0), (r * .8, alto)], mt, 6), [Tr(-l / 2 + l * (i + 1) / (n + 1)) for i in range(n)]))
    return poner(O, M) if M is not None else O
@conjunto
def tobera(rg, rs, L, mt="niobio", lados=16, n=7, M=None):
    """Campana chica: garganta en z=0, salida en z=L (el gas sale hacia +Z). Interior oscuro visible."""
    p = [(rg + (rs - rg) * (1 - (1 - i / n) ** 1.8), L * i / n) for i in range(n + 1)]; g = rs * .05
    O = [torno("t", [(r + g, z) for r, z in p] + [(rs, L)], mt, lados, suave=50), torno("t", p[::-1] + [(0, 0)], "hollin", lados, suave=50), torno("t", [(rg * .9, -L * .28), (rg * 1.5, -L * .24), (rg * 1.5, -L * .06), (rg + g, 0)], mt, lados, suave=35)]
    return poner(O, M) if M is not None else O
@conjunto
def tanque_esf(r, mt="titanio", M=None, lados=32, banda=True, boca=True):
    O = [esf(r, mt, lados=lados)]
    if banda: O.append(torno("b", [(r * .985, -r * .035), (r * 1.015, -r * .03), (r * 1.015, r * .03), (r * .985, r * .035)], mt, lados))
    if boca: O += [torno("b", [(r * .16, r * .95), (r * .16, r * 1.03), (r * .1, r * 1.05), (r * .1, r * 1.14), (0, r * 1.14)], "inox_usado", 12, suave=30), torno("b", [(0, -r * 1.12), (r * .1, -r * 1.12), (r * .1, -r * 1.02), (r * .16, -r * 1.0), (r * .16, -r * .95)], "inox_usado", 12, suave=30)]
    return poner(O, M) if M is not None else O
@conjunto
def botella(r, L, mt="carbono", M=None, lados=24, valv=True, mb="aluminio"):
    """Botella a presion con domos: base en z=0, boca arriba."""
    n = 6; d = r * .62; p = [(r * math.sin(math.pi / 2 * i / n), d - d * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)] + [(r * math.cos(math.pi / 2 * i / n), L - d + d * math.sin(math.pi / 2 * i / n)) for i in range(n)] + [(r * .2, L)]
    O = [torno("b", p, mt, lados, suave=50), torno("b", [(r * .24, L - d * .06), (r * .24, L + r * .06), (r * .15, L + r * .1), (r * .15, L + r * .3), (0, L + r * .3)], mb, 12, suave=30)]
    if valv: O.append(bl((r * .5, r * .3, r * .22), "laton", (0, 0, L + r * .34), r * .04))
    return poner(O, M) if M is not None else O
@conjunto
def ventana_red(r, mt="aluminio", vid="vidrio_oscuro", n=12, alto=None, M=None, lados=32, ancho=.28):
    """Ojo de buey: marco atornillado con vidrio hundido, base en z=0."""
    h = alto or r * .22; w = r * (1 + ancho); O = [torno("v", [(w * 1.02, -h), (w, 0), (w, h * .75), (w - h * .25, h), (r * 1.03, h), (r, h * .8), (r, h * .25)], mt, lados, suave=30), torno("v", [(r, h * .3), (0, h * .3)], vid, lados), pern([Rot(360 * i / n) @ Tr((w + r) / 2 * .995, 0, h) for i in range(n)], r * .05)]
    return poner(O, M) if M is not None else O
def rect_red(w, h, r, n=4):
    """Contorno rectangular de esquinas redondeadas (antihorario)."""
    P = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): P += [(cx + r * math.cos(gr(a + 90 * i / n)), cy + r * math.sin(gr(a + 90 * i / n))) for i in range(n + 1)]
    return P
def marco2d(ext, inte, g, mt, bisel=0.0, z=0.0, M=None):
    o = placa("m", ext, g, mt, "XY", bisel, [inte] if inte else ()); o.data.transform(Tr(0, 0, z + g / 2)); o.data.update(); return poner(o, M) if M is not None else o
def plancha(cont, g, mt, bisel=0.0, z=0.0, M=None): return marco2d(cont, None, g, mt, bisel, z, M)

# ---- remiendos, suciedad pegada y calcomanias
def cinta(w, h, mt="mli_ambar", M=None, g=.0012, sem=0, fuera=.0004):
    """Trozo de cinta o parche pegado a mano: puntas desparejas."""
    r = random.Random(sem); n = 4; P = [(-w / 2 + r.uniform(-.05, .05) * h, -h / 2 + h * i / n) for i in range(n + 1)][::-1] + [(w / 2 + r.uniform(-.05, .08) * h, -h / 2 + h * i / n) for i in range(n + 1)]
    vs = [(x, y, 0) for x, y in P] + [(x * .995, y * .99, g) for x, y in P]; m = len(P); o = obj("cinta", vs, [tuple(range(m, 2 * m))] + [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)], mt, suave=20); o.data.transform(Rot(r.uniform(-4, 4))); o.data.transform(Tr(0, 0, fuera)); o.data.update(); o["cta"] = -1
    return poner(o, M) if M is not None else o
def cinta_cil(R, ang, z, w, h, mt="mli_ambar", giro=0.0, g=.0015, sem=0, incl=0.0, seg=6):
    """Parche curvado sobre un cilindro (o cono de semiangulo incl); ang y giro en grados."""
    r = random.Random(sem); gg = gr(giro + r.uniform(-3, 3)); vs, fs = [], []; m = seg + 1; si, ci = math.sin(gr(incl)), math.cos(gr(incl)); J = [[r.uniform(-.02, .02) * h for _ in range(2)] for _ in range(3)]
    for e in (0, 1):
        for j in range(3):
            for i in range(m):
                x = (-w / 2 + w * i / seg) * (1 - .006 * e) + (J[j][0] if i == 0 else J[j][1] if i == seg else 0); y = (-h / 2 + h * j / 2) * (1 - .02 * e); X, Y = x * math.cos(gg) - y * math.sin(gg), x * math.sin(gg) + y * math.cos(gg)
                q = R - Y * si + (.0006 + g * e) * ci; a = gr(ang) + X / R; vs.append((q * math.cos(a), q * math.sin(a), z + Y * ci + g * e * si))
    o = 3 * m
    for j in range(2):
        for i in range(seg): fs.append((o + j * m + i, o + j * m + i + 1, o + (j + 1) * m + i + 1, o + (j + 1) * m + i))
    L = list(range(m)) + [m + seg] + list(range(2 * m + seg, 2 * m - 1, -1)) + [m]
    for a, b in zip(L, L[1:] + L[:1]): fs.append((a, b, b + o, a + o))
    p = obj("parche", vs, fs, mt, suave=25); p["cta"] = seg; return p
def cal(nombre, p, n, alto, giro=0.0): return calco(nombre, tuple(p), tuple(n), alto, gr(giro))
def calm(nombre, M, alto, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Calcomania en el plano local XY de un marco (x derecha, y arriba)."""
    M = M @ Tr(x, y, z) @ Rot(giro); w = alto * B._calco_uv(nombre)[4]; e = max(.0004, alto * .004); return B._calco_malla(nombre, 1, 1, lambda a, b: M @ Vector(((a - .5) * w, (b - .5) * alto, e)))
def calc(nombre, R, ang, z, alto, giro=0.0, R2=None, z2=None): return calco_cil(nombre, R, gr(ang), z, alto, gr(giro), R2=R2, z2=z2)
def texto(s, alto, mt, M=None, res=1, g=.0006):
    """Letras de molde como malla plana (rotulos cortos que no estan en el atlas de calcomanias)."""
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = alto * 1.4; c.resolution_u = res; c.align_x = "CENTER"; c.align_y = "CENTER"; o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    q = obj("t", [v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons], mt, suave=20); bpy.data.meshes.remove(me); q.data.transform(Tr(0, 0, g)); return poner(q, M) if M is not None else q

def celdas(w, h, mt="panel_solar", c=(0, 0, 0), paso=.125, M=None):
    """Rectangulo de celdas solares en el plano XY con la trama de la textura ajustada a un numero entero de celdas."""
    a, b = max(1, round(w / paso)) * paso, max(1, round(h / paso)) * paso; o = obj("celdas", [(c[0] - w / 2, c[1] - h / 2, c[2]), (c[0] + w / 2, c[1] - h / 2, c[2]), (c[0] + w / 2, c[1] + h / 2, c[2]), (c[0] - w / 2, c[1] + h / 2, c[2])], [(0, 1, 2, 3)], mt, [((0, 0), (a, 0), (a, b), (0, b))]); return poner(o, M) if M is not None else o

def cercha(a, b, lado, r, mt, n, tri=True, lados=6, rd=None, up=(0, 0, 1)):
    """Viga reticulada triangular o cuadrada entre a y b (barras rectas, diagonales alternadas)."""
    a, b = Vector(a), Vector(b); L = (b - a).length; k = 3 if tri else 4; R = lado / (2 * math.sin(math.pi / k)); C = [(R * math.cos(TAU * i / k + math.pi / k), R * math.sin(TAU * i / k + math.pi / k)) for i in range(k)]; O = []; rd = rd or r * .6; h = L / n
    O.append(repetir(barra("c", (0, 0, 0), (0, 0, L), r, mt, lados), [Tr(x, y) for x, y in C], 60)); D = []
    for i in range(n):
        for j in range(k): p, q = C[j], C[(j + 1) % k]; D.append(barra("d", (*(p if i % 2 else q), i * h), (*(q if i % 2 else p), (i + 1) * h), rd, mt, 5))
    for i in range(0, n + 1):
        for j in range(k): D.append(barra("t", (*C[j], i * h), (*C[(j + 1) % k], i * h), rd, mt, 5))
    O.append(unir(D)); return poner(O, marco(a, b - a, up))

def tramo_solar(w, h, t=.022, nx=3, nz=2, dorso="panel_solar_oro", sem=0, bis=(-.36, .36), canto="aluminio", rb=.011, daño=3, larguero="carbono"):
    """Tramo de ala solar: bisagra (eje Z) en el origen, crece hacia +X hasta w, celdas hacia -Y. Devuelve (objetos, enganches)."""
    r = random.Random(sem); e = max(.008, w * .010); y = -t / 2; O = [lin(bl((w - 2 * e, t, h), canto, (w / 2, 0, 0), min(.003, t * .2)))]; F = marco((w / 2, y, 0), (0, -1, 0)); g = min(w, h) * .012; mx, mz = w * .022 + e, h * .018; cw, ch = (w - 2 * mx - g * (nx - 1)) / nx, (h - 2 * mz - g * (nz - 1)) / nz
    O.append(lin(bl((w - 2 * mx + g, h - 2 * mz + g, .0012), "panel_solar_oro", M=F @ Tr(0, 0, .0002)))); paso = .125 if max(cw, ch) > .3 else max(cw, ch) / 3
    for i in range(nx):
        for j in range(nz): O.append(lin(celdas(cw, ch, c=(-w / 2 + mx + cw / 2 + i * (cw + g), -h / 2 + mz + ch / 2 + j * (ch + g), .0014), paso=paso, M=F)))
    a, b = cw / max(1, round(cw / paso)), ch / max(1, round(ch / paso))   # celdas cambiadas: otro tono, alineadas a la trama
    for k in range(daño): i, j, u, v = r.randrange(nx), r.randrange(nz), r.randrange(max(1, round(cw / paso))), r.randrange(max(1, round(ch / paso))); O.append(bl((a * .94, b * .94, .0006), ("vidrio_edificio", "vidrio_oscuro", "vidrio_edificio")[k % 3], M=F @ Tr(-w / 2 + mx + i * (cw + g) + a * (u + .5), -h / 2 + mz + j * (ch + g) + b * (v + .5), .0018)))
    G = marco((w / 2, t / 2, 0), (0, 1, 0)); O.append(lin(bl((w - 2 * mx, h - 2 * mz, .001), dorso, M=G @ Tr(0, 0, .0002)))); O += [bl((w - 2 * e, h * .035, t * .7), larguero, M=G @ Tr(0, s * h * .30, t * .35), b=.002) for s in (-1, 1)]
    O += [bl((w - 2 * e, h * .016, .0016), "mli_ambar", M=G @ Tr(0, h * (.08 + .035 * k), .0015)) for k in range(3)]; O.append(bl((w * .06, h * .16, t * .5), "aluminio_negro", M=G @ Tr(w * .42, h * .115, t * .25), b=.002))
    O.append(suelto(repetir(disco(.018, .004, "titanio", 12), [M @ Tr(sx * w * .30, sy * h * .30, z) for M, z in ((F, .0016), (G, t * .7)) for sx in (-1, 1) for sy in (-1, 1)])))
    for q in bis:   # bisagras con resorte
        z = q * h; O += junto([torno("b", [(0, z - .045), (rb, z - .045), (rb, z + .045), (0, z + .045)], "titanio", 10, suave=30), bl((e * 2 + .05, t * .5, .035), "aluminio", (e + .022, t * .2, z - .024), .002), poner(torno("b", [(0, z - .03), (rb * .8, z - .03), (rb * .8, z + .03), (0, z + .03)], "aluminio", 10, suave=30), Tr(w - e * .2, t * .2, 0)), bl((.05, t * .5, .032), "aluminio", (w - e - .02, t * .2, z + .020), .002)])
    return O, [("sig", (w, 0, 0)), ("sol", (w / 2, y, 0), qz((0, -1, 0)))]

def tramo_radiador(w, h, t=.03, n=8, sem=0, bis=(-.36, .36)):
    """Tramo de radiador plegable: blanco por las dos caras, con conductos y colectores. Bisagra en el origen, crece hacia +X."""
    r = random.Random(sem); e = .02; O = [lin(bl((w - 2 * e, t * .5, h), "pintura_blanca", (w / 2, 0, 0), .003))]; zs = [-h / 2 + h * (i + .5) / n for i in range(n)]
    for s in (-1, 1): O.append(suelto(repetir(loft([[(x, s * t * .25, -.018), (x, s * t * .5, -.008), (x, s * t * .5, .008), (x, s * t * .25, .018)] for x in (e + .05, w - e - .05)], "pintura_blanca", False, suave=20), [Tr(0, 0, z) for z in zs])))
    O += [lin(tubo("c", [(x, 0, -h / 2 + .02), (x, 0, h / 2 - .02)], t * .62, "aluminio", 10)) for x in (e + .035, w - e - .035)]; O.append(suelto(repetir(disco(t * .75, .012, "aluminio_negro", 6, z=-.006), [Tr(x, 0, s * (h / 2 - .02)) for x in (e + .035, w - e - .035) for s in (-1, 1)])))
    for k in range(3): i, j = r.randrange(n - 1), r.uniform(.2, .7); O.append(bl((w * .16, t * (.53 + .03 * k), h / n * .92), "pintura_crema", (w * j, 0, (zs[i] + zs[i + 1]) / 2), .001))
    for q in bis:
        z = q * h; O += junto([torno("b", [(0, z - .05), (.014, z - .05), (.014, z + .05), (0, z + .05)], "titanio", 10, suave=30), bl((.07, t * .57, .04), "aluminio", (.036, 0, z - .03), .003), bl((.05, t * .57, .035), "aluminio", (w - e - .018, 0, z + .024), .003)])
        O.append(tubo("m", [(w - e - .035, t * .4, z * .55), (w - .01, t * 1.9, z * .55 + .02), (w + .02, t * 1.9, z * .55 + .04), (w + e + .035, t * .4, z * .55 + .06)], .012, "inox_usado", 8, curva=.03))
    return O, [("sig", (w, 0, 0)), ("cara", (w / 2, -t / 2, 0), qz((0, -1, 0)))]

# ---- paquete: registro de piezas, hojas de contacto y exportacion
class Paquete:
    def __init__(s, nombre): s.n = nombre; s.f = {}; s.v = {}
    def pieza(s, id, vista=None):
        def d(f): s.f[id] = f; s.v[id] = vista; return f
        return d
    def hacer(s, id): r = s.f[id](); return list(r) if isinstance(r, (list, tuple)) else [r]
    def main(s):
        a = sys.argv[1:]; limpiar()
        if a and a[0] == "ver":
            o = dict(x.split("=") for x in a[1:] if "=" in x); ids = [x for x in a[1:] if "=" not in x] or list(s.f); it = []
            for i in ids:
                t = time.time(); P = s.hacer(i); print(f"  {i:22s} " + " ".join(f"{p.n.split('__')[-1] if k else 'fija'}:{tris(p.o)}" for k, p in enumerate(P)) + f"  {time.time()-t:.1f}s", flush=True); it += P[:1] if "solo" in o else s.v[i](P) if s.v[i] else armado(P)
            recorte_rejilla(); f = os.path.join(os.environ.get("HOJAS", tempfile.gettempdir()), o.get("sal", s.n) + ".jpg"); n = int(o.get("cols", min(len(it), 4))); hoja(it, f, cols=n, celda=int(o.get("celda", 300)), muestras=int(o.get("m", 12)), az=float(o.get("az", 35)), el=float(o.get("el", 16))); print(f)
        else:
            P = []
            for i in (a or s.f): P += s.hacer(i)
            exportar(s.n if not a else "prueba_" + s.n, P, blend=s.n if not a else None, ao_muestras=int(os.environ.get("AO", "32")))
def recorte_rejilla():
    """Solo para las hojas: agujerea el material 'rejilla' igual que el motor."""
    for m in bpy.data.materials:
        if m.name.split(".")[0] != "rejilla" or not m.use_nodes: continue
        nt = m.node_tree; sp = [n for n in nt.nodes if n.type == "SEPARATE_COLOR"]; b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
        if sp and b: k = nt.nodes.new("ShaderNodeMath"); k.operation = "GREATER_THAN"; k.inputs[1].default_value = .5; nt.links.new(sp[0].outputs["Blue"], k.inputs[0]); nt.links.new(k.outputs[0], b[0].inputs["Alpha"])
def uvx(o, k):
    """Escala las UV (tramas mas finas en piezas chicas)."""
    for q in plano(o):
        u = q.data.uv_layers.active.data; a = np.empty(len(u) * 2, np.float32); u.foreach_get("uv", a); u.foreach_set("uv", a * k)
    return o
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def armado(P):
    """Conjunto para las hojas: coloca cada sub-malla en su enganche (y encadena los tramos por 'sig')."""
    m = P[0]; sub = {p.n.split("__")[1]: p for p in P[1:] if p.n.startswith(m.n + "__")}; L = [m]; usados = set()
    try: alas = pieza_cat(m.n).get("x", {}).get("alas")
    except KeyError: alas = None
    alas = m.x.get("tramos") or alas or 1; mat4 = lambda e: Matrix.Translation(e[1]) @ (e[2].to_matrix().to_4x4() if len(e) > 2 and e[2] else Matrix())
    def add(p, M, k=1):
        L.append((p, tuple(M.to_translation()), tuple(M.to_euler()))); s = [e for e in p.e if e[0] == "sig"]
        if s and k < alas: add(p, M @ mat4(s[0]), k + 1)
    for e in m.e:
        n = e[0].rstrip("0123456789"); g = m.x.get("gajos", 1)
        if n in sub:
            usados.add(n)
            for j in range(g): add(sub[n], mat4(e) @ Rot(360 * j / g))
    for n, p in sub.items():
        if n not in usados: L.append(p)
    return [(m.n, L)] + [x for x in P[1:] if not x.n.startswith(m.n + "__")]

# ========================================================== AVIONICA ==========================================================
P = Paquete("avionica")

X = (1, 0, 0); Z = (0, 0, 1)
def cara(x=0.0, y=0.0, z=0.0, giro=0.0): return marco((x, y, z), X) @ Rot(giro)   # plano lateral: X local = +Y, Y local = +Z, Z local = hacia afuera (+X)

@P.pieza("nucleo_sonda")
def nucleo_sonda():
    D, L = medidas("nucleo_sonda"); R = D / 2; f = rampa(.04, L - .04); O = []; rh = .535; ri = rh * math.cos(gr(30)); h = L - .044
    for z in (0, L - .022):   # cubiertas de panal con aro de union al diametro exacto
        O.append(torno("d", [(.17, z), (R, z), (R, z + .022), (.17, z + .022), (.17, z)], "aluminio", 64, suave=30)); O.append(rem_cil(R, z + .011, 48, .0035, "aluminio_negro"))
        O.append(pern([Rot(60 * i + a) @ Tr(R - .03, 0, z + .022 if z else 0) @ (Matrix() if z else Rot(180, "X")) for i in range(6) for a in (22, 30, 38)], .008))
    O.append(torno("t", [(.17, .01), (.17, L - .01)][::-1], "carbono_mate", 32)); O.append(torno("t", [(.175, .02), (.175, L - .02)], "carbono_mate", 32))
    lin(O[-2:]); O.append(repetir(lin(bl((.036, .036, L - .04), "aluminio", (rh - .01, 0, L / 2), .005)), [Rot(60 * i + 30) for i in range(6)])); lin(O[-1])
    for i in range(6): O.append(lin(caja_mli((ri * 1.03, h, .05), ("mli_oro", "mli_oro", "mli_negro", "mli_oro", "mli_plata", "mli_oro")[i], n=8, rho=.018, amp=.007, sem=i, M=mc(ri - .03, 60 * i, L / 2))))
    F = lambda i, x=0, y=0, z=0: mc(ri, 60 * i, L / 2) @ Tr(x, y, z)
    # caras: 0 electronica, 5 rastreador + antena, 4 radiador, 1 bateria, 2 registro, 3 umbilical
    O += caja_elec(.30, .20, .085, "aluminio_negro", 4, alet=9, M=F(0, -.05, .05), raro=2); O += caja_elec(.13, .10, .06, "aluminio_oro", 2, M=F(0, .165, -.09), mcon="aluminio_negro")
    O.append(bl((.44, .30, .02), "aluminio", M=F(5, 0, 0, .006), b=.004)); O.append(repetir(bl((.064, .064, .003), "pintura_blanca", b=.001), [F(5, -.175 + .07 * a, -.105 + .07 * b, .0175) for a in range(6) for b in range(4) if (a, b) not in ((4, 1), (1, 3))])); O.append(repetir(bl((.064, .064, .003), "espejo", b=.001), [F(5, -.175 + .07 * a, -.105 + .07 * b, .0175) for a, b in ((4, 1), (1, 3))]))
    O += caja_elec(.34, .24, .07, "pintura_blanca", 2, M=F(1), mcon="plastico_naranja"); O.append(plancha(rect_red(.30, .24, .03), .008, "aluminio", .002, .004, F(2))); O.append(pern_rect(.27, .21, 5, 4, .006, z=.012, M=F(2)))
    O.append(bl((.20, .16, .03), "aluminio_negro", M=F(3, 0, .04, .012), b=.006))
    for a in range(3):
        for b in range(2): O += conector(.021, "aluminio_oro" if (a, b) != (1, 0) else "plastico_rojo", F(3, -.06 + .06 * a, .01 + .06 * b, .027))
    O += conector(.03, "inox_usado", F(4, .12, -.08, .0)); T = F(4, -.07, .03, .02) @ Rot(-20, "X"); O += [poner(torno("s", [(.04, 0), (.04, .05), (.062, .13), (.058, .13), (.036, .05), (0, .045)], "pintura_negra", 24, suave=30), T), poner(torno("s", [(.05, -.02), (.05, .02), (.041, .025)], "mli_oro", 16), T)]
    c = [pol(R - .052, a, .045) for a in range(0, 361, 10)]; O.append(zc(tubo("m", c[:-1], .010, "hollin", 8, cerrado=True), 0)); O.append(zc(precintos(c, .010, 24), 0))
    for a, x, v in ((0, -.16, f(L / 2 + .05)), (0, -.02, f(L / 2 + .05)), (60, -.08, .5), (180, .05, f(L / 2 + .04)), (240, .1, f(L / 2 - .08))): p = mc(ri, a, .12) @ Tr(x, 0, .02); q = pol(R - .052, a + math.degrees(math.atan2(x, ri)), .05); O.append(zfun(cable(p.to_translation(), (0, 0, -1), q, (0, 0, 1), .006, "plastico_blanco" if a == 60 else "hollin", .4, 6), lambda x_, y_, z, v=v: v * min(1, max(0, (z - .06) / .055))))
    # huellas: cinta sobre la manta, parche, etiqueta y polvo
    O += [cinta(.16, .035, "mli_ambar", F(4, .10, .13, .004) @ Rot(12), sem=1), cinta(.10, .035, "cinta_plata", F(5, -.17, -.17, .004) @ Rot(80), sem=2), cinta(.13, .04, "mli_ambar", F(2, .13, -.15, .004), sem=5)]
    O += [calm("placa_general", F(1, 0, -.02, .0705), .075), calm("umbilical", F(3, 0, -.075, .005), .024), cal("no_pisar", (.40, -.18, L), Z, .05, -30), cal("serie_9", (.30, -.36, L), Z, .035, -60), calm("inspeccion", F(0, .165, -.09, .0605), .03), calm("rasponazo_0", F(2, 0, .03, .0125), .10)]
    return [armar("nucleo_sonda", O, pila(L), f, L, kmin=0.65)]

@P.pieza("computadora_vuelo")
def computadora_vuelo():
    D, L = medidas("computadora_vuelo"); w, h = D * .92, .235; O = [bl((D, .262, .014), "aluminio", (0, 0, .007), .003), bl((w, h, L - .0235), "aluminio_negro", (0, 0, L / 2), .006), bl((D * .96, .25, .012), "aluminio_negro", (0, 0, L - .006), .004)]
    O.append(pern_rect(D * .88, .222, 4, 3, .0042, z=L)); O.append(pern([Tr(s * D * .455, y, .014) for s in (-1, 1) for y in (-.10, 0, .10)], .006))
    for s in (-1, 1): O.append(repetir(bl((.016, .0045, L - .044), "aluminio_negro", b=.001), [Tr(s * (w / 2 + .006), -h / 2 + .018 + i * .0154, L / 2) for i in range(14)]))
    N = (0, -1, 0); F = lambda x, z, d=0: marco((x, -h / 2 - d, z), N)
    O.append(bl((w * .97, .008, L - .042), "pintura_gris_osc", (0, -h / 2 - .003, L / 2), .002))
    for i, (x, r) in enumerate(((-.125, .017), (-.078, .017), (-.031, .017), (.022, .021), (.084, .026))): O += conector(r, ("aluminio_oro", "aluminio_oro", "aluminio_negro", "aluminio_oro", "inox_usado")[i], F(x, .062, .007), 12)
    for i, m in enumerate(("led_verde", "led_verde", "led_ambar", "led_rojo")): O.append(poner(torno("l", [(.0055, 0), (.0055, .003), (.0035, .003), (.0035, .006), (0, .0065)], ["aluminio", "aluminio", m, m], 10), F(-.125 + .02 * i, .142, .007)))
    O.append(bl((.062, .004, .030), "plastico_negro", (.052, -h / 2 - .0085, .137), .0015)); O.append(bl((.054, .001, .023), "pantalla", (.052, -h / 2 - .0108, .137)))
    for x in (.105, .128): O += [poner(torno("i", [(.006, 0), (.006, .005), (.0025, .006), (.0032, .018), (0, .02)], "inox_usado", 8), F(x, .137, .007) @ Rot(-22, "X"))]
    for s in (-1, 1): O += asa(.105, .032, .0042, "aluminio_negro", F(s * (w / 2 - .012), .1, .006) @ Rot(90))
    for i, x in enumerate((-.125, -.078, .022, .084)): O.append(cable((x, -h / 2 - (.050 if i < 2 else .061 if i == 2 else .074), .062), N, (x * 1.0 + .05, -.02 - h / 2, -.0 + .012), (.4, -1, .1), .0065 if i < 3 else .011, "hollin" if i != 1 else "tela_gris", .55, 8))
    T = Tr(0, 0, L); O += [calm("placa_general", T @ Tr(-.07, .02), .070), calm("barras", T @ Tr(.09, .06), .030), calm("inspeccion", T @ Tr(.085, -.02) @ Rot(-6), .032), calm("alto_voltaje", F(.128, .100, .0072), .020), calm("serie_0", F(-.095, .118, .0072), .010), cinta(.09, .024, "mli_ambar", T @ Tr(.13, -.10) @ Rot(35), sem=4), cinta(.05, .02, "cinta_plata", marco((w / 2 + .0085, .06, .15), X) @ Rot(20), sem=8)]
    O.append(pern([T @ Tr(-D * .44, -.111)], .0048, mt="laton"))
    return [armar("computadora_vuelo", O, pila(L))]

@P.pieza("anillo_instrumentos")
def anillo_instrumentos():
    D, L = medidas("anillo_instrumentos"); R = D / 2; f = rampa(.07, L - .07); O = []; ri = R - .012
    O.append(lin(torno("p", [(R, 0), (R, .05), (R, .0501), (R, L - .0501), (R, L - .05), (R, L)], "librea", 96, mascaras=[1, 1, 0, 0, 1, 1]))); O.append(lin(torno("p", [(ri, L), (ri, 0)], "imprimacion", 96)))
    for z0, z1 in ((0, .014), (L - .014, L)): O.append(aro(R - .085, R - .001, z0, z1, "aluminio", 96)); O.append(aro(R - .085, R - .073, z0 + (.014 if z0 == 0 else -.03), z1 + (.03 if z0 == 0 else -.014), "aluminio", 96)); O.append(pern_circ(R - .045, z1 if z0 == 0 else z0, 48, .010, abajo=z0 > 0))
    for z in (.03, L - .03): O.append(rem_cil(R, z, 96, .0045))
    O.append(lin(repetir(bl((.03, .012, L - .03), "aluminio", (ri - .016, 0, L / 2)), [Rot(15 * i) for i in range(24)])))
    r = random.Random(4); In = lambda a, z, d=0.0: marco(pol(ri - .035 - d, a, z), -pol(1, a))
    for i in range(24):   # placas frias con cajas mirando hacia adentro
        a = 15 * i + 7.5
        if i in (5, 17): O += tanque_esf(.145, "titanio" if i == 5 else "carbono", Tr(*pol(ri - .19, a, L / 2)), 24); O.append(bl((.14, .06, .056), "aluminio", M=In(a, L / 2, -.005), b=.004)); continue
        O.append(bl((.456, L - .10, .016), "aluminio", M=In(a, L / 2), b=.003)); k = r.randrange(6); mt = r.choice(("aluminio_negro", "aluminio_negro", "aluminio_oro", "pintura_gris", "pintura_blanca", "aluminio_negro")); M = In(a, L / 2, .008)
        if k == 0: O += caja_elec(.32, .28, .16, mt, 4, alet=10, M=M, raro=r.choice((None, 1, 2)))
        elif k == 1: O += caja_elec(.17, .30, .12, mt, 2, M=M @ Tr(-.09)); O += caja_elec(.14, .16, .10, "aluminio_oro", 2, M=M @ Tr(.1, .06)); O += caja_elec(.14, .10, .05, "pintura_gris", 1, M=M @ Tr(.1, -.1))
        elif k == 2: O += caja_elec(.30, .20, .10, mt, 3, M=M @ Tr(0, .05)); O.append(poner(torno("v", [(.05, 0), (.05, .02), (.035, .03), (.035, .07), (0, .07)], "inox_usado", 20, suave=30), M @ Tr(.06, -.11))); O.append(poner(torno("v", [(.05, 0), (.05, .02), (.035, .03), (.035, .07), (0, .07)], "inox_usado", 20, suave=30), M @ Tr(-.07, -.11)))
        elif k == 3: O += caja_elec(.34, .24, .09, mt, 5, alet=0, M=M); O.append(calm("alto_voltaje", M @ Tr(-.1, 0, .091), .07))
        elif k == 4: O.append(poner(torno("g", [(.125, 0), (.125, .05), (.115, .07), (.115, .12), (.06, .15), (0, .15)], "aluminio_oro", 32, suave=35), M)); O.append(poner(pern_circ(.12, .05, 12, .005), M)); O += conector(.018, M=M @ Tr(.05, 0, .15))
        else: O += caja_elec(.14, .32, .14, mt, 2, alet=5, M=M @ Tr(-.1)); O += caja_elec(.16, .32, .08, "aluminio_negro", 3, M=M @ Tr(.09), raro=1)
        for z, w in ((.055, .012), (L - .06, .009)):
            q = pol(ri - .10, a + r.uniform(-3, 3), z); O.append(cable(pol(ri - .13, a, L / 2 - .14 if z < .1 else L / 2 + .14), (0, 0, -1 if z < .1 else 1), q, (0, 0, 1 if z < .1 else -1), .007, r.choice(("hollin", "plastico_blanco", "hollin", "tela_gris")), .5, 6))
    for z, rr in ((.050, .020), (L - .055, .015)): c = [pol(ri - .10, a, z + .004 * math.sin(a * .3)) for a in range(0, 360, 5)]; O.append(tubo("m", c, rr, "hollin" if z < .1 else "tela_gris", 8, cerrado=True)); O.append(precintos(c + c[:1], rr, 60))
    # exterior: puerta, umbilical, antenas de hoja, venteos y remiendos
    pf = [(R, .11), (R, L - .11)]; O.append(losa([(R, .09), (R, L - .09)], -52, -40, .008, "librea", 6, .004)); O.append(pern([mc(R + .008, a, z) for a in (-51.2, -48.7, -46, -43.3, -40.8) for z in (.105, L - .105)] + [mc(R + .008, a, z) for a in (-51.2, -40.8) for z in (.18, .25, .32)], .007))
    O.append(losa([(R, .13), (R, L - .13)], -8, 2, .014, "aluminio_negro", 6, .006))
    for i in range(5): O += conector(.026, ("aluminio_oro", "inox_usado", "aluminio_oro", "aluminio_oro", "plastico_rojo")[i], mc(R + .014, -6.6 + i * 1.85, .21 + .08 * (i % 2)))
    for a in (-25, 65, 155, 245): O.append(loft([[tuple(mc(R, a, L / 2) @ Vector((x * e * .012, (y - .5) * .13 * e + (1 - e) * -.02, w))) for x, y in ((-1, .25), (-1, .6), (0, 1), (1, .6), (1, .25), (0, 0))] for w, e in ((-.004, 1), (.06, .85), (.12, .55))], "pintura_blanca", suave=30))
    for a in (20, 110, 200, 290): O.append(repetir(bl((.10, .012, .008), "pintura_negra", b=.003), [mc(R, a, .19 + .03 * i) for i in range(5)]))
    O += [losa([(R, .16), (R, .31)], 28, 34, .003, "aluminio", 4), rem_cil(R + .003, .172, 7, .004, "inox_usado", 28.3, 33.7), rem_cil(R + .003, .298, 7, .004, "inox_usado", 28.3, 33.7), cinta_cil(R, -62, .33, .22, .05, "cinta_plata", 8, sem=2)]
    O += [calc("umbilical", R, -3, .41, .035), calc("placa_general", R, -34, .25, .11), calc("no_pisar", R, 48, .4, .06), calc("rayas", R, -46, .055, .03), calc("oxido_chorreado_1", R, -3, .06, .12), calc("negro_chorreado_0", R, -46, .06, .14), calc("serie_9", R, 80, .3, .08), calc("rasponazo_0", R, -20, .17, .10)]
    return [armar("anillo_instrumentos", O, pila(L), f, L, kmin=0.65)]

@P.pieza("imu")
def imu():
    D, L = medidas("imu"); O = [bl((.012, D * .98, L * .98), "aluminio", (.003, 0, 0), .003), bl((.062, .150, .108), "aluminio_oro", (.040, 0, 0), .010)]
    O.append(poner(torno("c", [(.048, 0), (.048, .012), (.045, .016), (.031, .018), (.031, .022), (0, .022)], "aluminio_negro", 32, suave=30), cara(.071, 0, .004))); O.append(pern([cara(.0885, 0, .004) @ Rot(45 * i) @ Tr(.038, 0, 0) for i in range(8)], .0030))
    O.append(pern([cara(.009, s * .088, t * .058) for s in (-1, 1) for t in (-1, 1)], .0055)); O.append(pern([cara(.071, s * .066, t * .044) for s in (-1, 1) for t in (-1, 1)], .0035))
    for s in (-1, 1): O += conector(.012, "aluminio_oro" if s < 0 else "aluminio_negro", marco((.040, s * .042, -.054), (0, 0, -1), X))
    O += [cable((.040, -.042, -.084), (0, 0, -1), (.004, -.075, -.066), (1, 0, .2), .0055, t=.9), tubo("m", bez((.0085, .098, .02), X, (.03, .075, .03), (0, 1, 0), .6, 8), .003, "cobre", 6)]
    O += [calm("inspeccion", cara(.071, .052, -.030, 3), .011), calm("serie_2", cara(.071, -.050, .040), .006), calm("mira", cara(.0932, 0, .004), .044), calm("flecha", cara(.071, -.060, -.008, 90), .008), cinta(.030, .010, "mli_ambar", cara(.071, .058, .012, 80), sem=3), calm("rasponazo_1", cara(.0095, -.02, -.061), .010)]
    return [armar("imu", O)]

@P.pieza("receptor_gps")
def receptor_gps():
    D, L = medidas("receptor_gps"); O = [bl((.006, D, L * .62), "aluminio", (.001, 0, 0), .0012), bl((.026, D * .78, L), "pintura_azul", (.016, 0, 0), .003), pern([cara(.004, s * .0535, t * .011) for s in (-1, 1) for t in (-1, 1)], .0032)]
    O += [bl((.006, .040, .040), "plastico_blanco", (.031, .016, 0), .001), bl((.0012, .026, .026), "inox_pulido", (.0346, .016, 0)), poner(torno("p", [(.0015, 0), (.0015, .001), (0, .0012)], "laton", 8), cara(.0352, .020, .003)), pern([cara(.029, s * .042, t * .025) for s in (-1, 1) for t in (-1, 1)], .0022)]
    for i in range(3): O.append(poner(torno("s", [(.0040, 0), (.0040, .003), (.0032, .003), (.0032, .010), (.0012, .010), (.0012, .008), (0, .008)], "laton", 8, suave=30), marco((.018, -.030 + .016 * i, L / 2), Z)))
    O.append(poner(torno("t", [(.0046, .002), (.0046, .012), (.0025, .014), (.0025, .02)], "inox_usado", 6, suave=30), marco((.018, -.030, L / 2), Z))); O.append(cable((.018, -.030, L / 2 + .018), Z, (.002, -.054, .030), (0, .5, 1), .0024, "plastico_negro", .8)); O.append(poner(torno("l", [(.002, 0), (.002, .0012), (0, .0016)], "led_verde", 8), cara(.029, -.036, .018)))
    O += [texto("GPS", .010, "pintura_blanca", cara(.029, -.021, .006)), calm("barras", cara(.029, -.021, -.009), .009), calm("inspeccion", cara(.029, -.021, -.021, 2), .006), cinta(.026, .008, "mli_ambar", cara(.029, .036, -.024, -12), sem=2, g=.0006)]
    return [armar("receptor_gps", O)]

@P.pieza("rastreador_estrellas")
def rastreador_estrellas():
    D, L = medidas("rastreador_estrellas"); z0 = -.055; d = Vector((math.cos(gr(38)), 0, math.sin(gr(38)))); O = [bl((.012, D * .92, .19), "aluminio", (.002, 0, z0), .003), pern([cara(.008, s * .070, z0 + t * .080) for s in (-1, 1) for t in (-1, 0, 1)], .006)]
    O += caja_elec(.125, .13, .070, "aluminio_negro", 2, pies=False, M=cara(.008, 0, z0), raro=1); M = marco(Vector((.075, 0, z0 + .005)), d, (0, 1, 0))
    O.append(poner(torno("t", [(.046, -.01), (.046, .030), (.040, .036), (.040, .060), (.050, .064), (.050, .072)], "aluminio", 32, suave=30), M)); b0, b1, zb, zt = .042, .083, .072, .205
    O += [poner(torno("p", [(b0, zb - .010), (b1, zt), (b1 + .004, zt), (b1 + .004, zt + .004)], "pintura_blanca", 32, suave=30), M), poner(torno("p", [(b1 + .004, zt + .004), (b1 - .003, zt + .004), (b0 - .004, zb), (.030, zb - .004)], "pintura_negra", 32, suave=30), M)]
    for k in (.3, .55, .8): r = b0 + (b1 - b0) * k - .003; O.append(poner(torno("v", [(r, zb + (zt - zb) * k), (r - .009, zb + (zt - zb) * k - .001)], "pintura_negra", 32), M)); O.append(poner(torno("v", [(r - .009, zb + (zt - zb) * k - .001), (r, zb + (zt - zb) * k - .003)], "pintura_negra", 32), M))
    O.append(poner(torno("l", [(.032, .066), (.024, .073), (.012, .077), (0, .078)], "vidrio_oscuro", 24, suave=80), M)); O.append(poner(arrugar(torno("m", [(.049, .0), (.053, .012), (.052, .03), (.047, .055), (.044, .062)], "mli_oro", 24, suave=70), .003, .02), M)); O.append(poner(pern_circ(.045, .072, 6, .003), M))
    O.append(cable((.040, -.031, z0 - .078), (0, 0, -1), (.004, -.060, z0 - .088), (1, 0, 0), .005, t=.9)); O += [cinta(.05, .016, "mli_ambar", M @ Rot(-90) @ Tr(0, 0, 0) @ marco((0, -.0535, .030), (0, -1, 0)), sem=1)]
    O += [calm("no_tocar", cara(.078, 0, z0 + .045), .010), calm("placa_general", marco((.045, -.0625, z0), (0, -1, 0)), .034), calm("inspeccion", cara(.0085, .0, z0 - .080), .013), calm("quemadura_0", M @ marco((0, -.066, .145), (0, -1, .30)), .05)]
    return [armar("rastreador_estrellas", O)]

@P.pieza("radar_altimetro")
def radar_altimetro():
    D, L = medidas("radar_altimetro"); O = [bl((.014, D * .8, L * .92), "aluminio", (.003, 0, 0), .004), pern([cara(.010, y, s * .085) for y in (-.18, -.06, .06, .18) for s in (-1, 1)], .008), bl((.10, .30, .15), "pintura_blanca", (.058, 0, .02), .008), aletas(.27, .13, .018, 11, .010, "pintura_blanca", cara(.108, 0, .02))]
    for i in range(4): O += conector(.016, "aluminio_oro" if i != 2 else "inox_usado", marco((.06, -.105 + .07 * i, .095), Z))
    c = [(.06, -.105, .135), (.06, -.10, .15), (.03, -.02, .115), (.012, .10, .108), (.004, .15, .10)]; O.append(tubo("m", c, .010, "hollin", 8, curva=.03))
    for sx, sy in ((0, -1), (0, 1), (1, -1), (1, 1)):   # cuatro antenas planas que miran hacia abajo, abiertas en abanico
        p = Vector((.135 + .165 * sx, sy * .148, -.062)); n = Vector((.34 * (sx * 2 - 1) + .12, sy * .36, -1)); M = marco(p, n, X); r = .082
        O += [poner(torno("a", [(0, -.020), (r * .5, -.020), (r * .55, -.012), (r, -.010), (r, .008), (r - .004, .012), (r - .004, .009), (0, .009)], ["aluminio", "aluminio", "aluminio", "aluminio", "aluminio", "pintura_blanca", "pintura_blanca"], 32, suave=30), M)]
        for q in (.022, .040, .058): O.append(poner(aro(q, q + .004, .009, .0105, "plastico_gris", 32), M))
        O += [bl((.034, .034, .024), "aluminio_oro", M=M @ Tr(0, 0, -.032), b=.003), tubo("g", [M @ Vector((0, 0, -.045)), M @ Vector((0, 0, -.075)), Vector((.07 + .02 * sx, sy * .10, .012 + .02 * sx))], .011, "aluminio_oro", 4, curva=.03)]
        O += [barra("b", (.024 + .062 * sx, sy * .159, .055), p + Vector((-.02, 0, .018)), .008, "aluminio", 8), disco(.0125, .026, "acero", 12, M=marco((.024 + .062 * sx, sy * .146, .055), (0, sy, 0)))]
    O += [bl((.24, .02, .012), "aluminio", (.21, s * .148, -.036), .003) for s in (-1, 1)]
    O += [calm("atencion", marco((.058, -.15, .035), (0, -1, 0)), .024), calm("placa_general", marco((.058, -.15, -.015), (0, -1, 0)), .038), calm("polvo_gris", marco((.058, .15, .02), (0, 1, 0)), .085), calm("rasponazo_2", cara(.0105, 0, -.088), .020), cinta(.07, .02, "mli_ambar", marco((.058, -.15, .083), (0, -1, 0)) @ Rot(-7), sem=6)]
    return [armar("radar_altimetro", O)]

@P.pieza("transmisor")
def transmisor():
    D, L = medidas("transmisor"); O = caja_elec(D * .92, L * .86, .075, "aluminio_negro", 3, .0085, 12, M=cara(0, 0, 0), raro=2); y = L * .43
    for i, s in enumerate((-.06, .0, .06)): O.append(poner(torno("n", [(.011, 0), (.011, .004), (.0085, .004), (.0085, .016), (.006, .016), (.006, .012), (.0015, .012), (.0015, .015), (0, .015)], "laton", 12, suave=30), marco((.034, s, y), Z)))
    for s, m in ((-.06, "plastico_azul"), (.06, "plastico_negro")): O += [poner(torno("n", [(.0105, .006), (.0105, .020), (.006, .024), (.0045, .036)], "inox_usado", 8, suave=30), marco((.034, s, y), Z)), cable((.034, s, y + .032), Z, (.006, s * 1.45, y - .004), (0, 0, 1), .0042, m, .9)]
    O += [bl((.022, .034, .020), "aluminio_oro", (.034, 0, y + .020), .002), poner(torno("l", [(.003, 0), (.003, .002), (0, .003)], "led_verde", 8), marco((.052, -.092, y), Z))]
    N = marco((.036, -D * .46, 0), (0, -1, 0)); O += [calm("cuidado_caliente", N @ Tr(0, .028, 0), .014), calm("placa_general", N @ Tr(0, -.008, 0), .038), calm("inspeccion", marco((.036, D * .46, 0), (0, 1, 0)), .018), calm("rasponazo_0", N @ Tr(.0, -.04, 0), .012), cinta(.045, .014, "mli_ambar", marco((.058, .062, y), Z, X) @ Rot(30), sem=5)]
    return [armar("transmisor", O)]

@P.pieza("antena_latigo")
def antena_latigo():
    D, L = medidas("antena_latigo"); f = rampa(.12, L - .03); O = [bl((.008, D * .9, .075), "aluminio", (.001, 0, .0), .002), pern([cara(.005, s * .018, t * .027) for s in (-1, 1) for t in (-1, 1)], .0042), bl((.034, .030, .012), "aluminio", (.018, 0, -.012), .002), bl((.026, .006, .024), "aluminio", (.014, 0, -.028), .001)]; x = .026
    O.append(poner(torno("b", [(.0, -.030), (.006, -.030), (.006, -.022), (.012, -.018), (.012, -.006), (.013, -.006), (.013, .004), (.009, .008), (.011, .012), (.008, .017), (.010, .021), (.007, .027), (.007, .034), (.0035, .036)], ["laton", "laton", "laton", "laton", "aluminio", "plastico_negro", "plastico_negro", "plastico_negro", "plastico_negro", "plastico_negro", "plastico_negro", "inox_usado", "inox_usado"], 16, suave=30), Tr(x, 0, 0)))
    O.append(tubo("r", [(x + .0055 * math.cos(a * .9), .0055 * math.sin(a * .9), .036 + a * .0011) for a in range(0, 52)], .0014, "inox_usado", 5)); O.append(torno("v", [(.0024, .036), (.0024, .095)], "inox_usado", 6)); poner(O[-1], Tr(x, 0, 0))
    v = lin(torno("v", [(.0042, .090), (.0042, .118), (.0028, .124), (.0026, .36), (.0018, .64), (.0012, L - .012)], ["inox_usado", "inox_usado", "fibra_vidrio", "fibra_vidrio", "inox_usado"], 8, suave=40)); O += [poner(v, Tr(x, 0, 0)), poner(esf(.0036, "plastico_rojo", (0, 0, L - .010), 12), Tr(x, 0, 0)), poner(torno("c", [(.0032, .358), (.0036, .362), (.0036, .378), (.003, .382)], "cinta_aislante", 8), Tr(x, 0, 0))]
    O += [cable((x, 0, -.030), (0, 0, -1), (.0, .015, -.045), (1, .3, 0), .0024, "plastico_negro", 1.1), bl((.030, .0012, .012), "etiqueta", (x + .0175, 0, .19), .0004), calm("serie_6", cara(.0055, 0, .028), .005), calm("oxido_1", cara(.0055, .008, -.022), .022)]
    return [armar("antena_latigo", O, [], f, L, 0.0)]

@P.pieza("antena_parche")
def antena_parche():
    D, L = medidas("antena_parche"); f = rampa(-L / 2 + .02, L / 2 - .02); a = D * .94; O = [lin(bl((.010, D, L), "aluminio", (.016, 0, 0), .003)), lin(bl((.006, a, a), "fibra_vidrio_verde", (.0235, 0, 0), .001))]; n = 4; p = a / n
    O.append(suelto(repetir(poner(disco(.011, .014, "aluminio", 12), Rot(90, "Y")), [Tr(-.002, s * D * .4, t * L * .4) for s in (-1, 1) for t in (-1, 1)]))); O.append(suelto(pern([cara(.021, s * D * .478, t * L * .478) for s in (-1, 0, 1) for t in (-1, 0, 1) if s or t], .0045)))
    q = []; e = .0272
    for i in range(n):
        for j in range(n): q.append((-a / 2 + p * (i + .5), -a / 2 + p * (j + .5)))
    O.append(lin(repetir(bl((p * .62, p * .62, .0007), "cobre"), [cara(e - .0005, y, z) for y, z in q])))
    w = .0022; O.append(lin(repetir(bl((w, p * .38, .0005), "cobre"), [cara(e - .0005, y, z - p * .5) for y, z in q if z > -a / 2 + p])))   # el cobre impreso se estira entero: las pistas no se cortan
    O += [lin(bl((p * (n - 1), w, .0005), "cobre", M=cara(e - .00055, 0, -a / 2 + p * j))) for j in range(1, n)]
    O.append(lin(bl((w * 1.6, a * .74, .0005), "cobre", M=cara(e - .0004, 0, -a * .12)))); O.append(poner(torno("c", [(.007, 0), (.007, .003), (.003, .004), (0, .0045)], "laton", 12), cara(e, 0, -a / 2 + p * .5 + .012)))
    O += conector(.010, "laton", marco((.014, .04, -L / 2), (0, 0, -1), X)); O.append(cable((.014, .04, -L / 2 - .026), (0, 0, -1), (0, .085, -L / 2 + .01), (.6, 0, -1), .0042, "plastico_azul", 1.0))
    O += [calm("no_tocar", cara(e, a * .28, -a * .485), .008), calm("serie_3", cara(.0212, -D * .33, L * .4855), .006), cinta(.055, .018, "mli_ambar", cara(.0265, -a * .43, a * .42, 40), sem=7), calm("saltado_1", cara(e, a * .25, a * .25), .10), calm("rasponazo_1", cara(e, -a * .2, -a * .1, 25), .05)]
    return [armar("antena_parche", O, [], f, L, .5, .5)]

def paraboloide(R, F, r0=0.0, n=8): return [(r0 + (R - r0) * i / n, (r0 + (R - r0) * i / n) ** 2 / (4 * F)) for i in range(n + 1)]

@P.pieza("antena_parabolica")
def antena_parabolica():
    D, L = medidas("antena_parabolica"); R = D / 2; F = D * .36; zv = .17; piv = Vector((.42, 0, .02))
    O = [bl((.03, .34, .42), "aluminio", (.006, 0, 0), .008), pern([cara(.021, s * .14, z) for s in (-1, 1) for z in (-.17, -.06, .06, .17)], .012), poner(torno("m", [(.13, 0), (.13, .05), (.105, .07), (.105, .16), (.12, .17), (.12, .20), (.06, .21), (0, .21)], ["aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio", "aluminio", "aluminio"], 32, suave=30), cara(.02))]
    O.append(poner(pern_circ(.112, .20, 10, .006), cara(.02))); O += [bl((.03, .30, .10), "aluminio", (.245, 0, .02), .008)] + [bl((.22, .024, .11), "aluminio", (.355, s * .145, .02), .010) for s in (-1, 1)]
    O += [poner(torno("e", [(0, -.02), (.05, -.02), (.05, .035), (.035, .045), (0, .045)], "aluminio_negro", 20, suave=30), marco(piv + Vector((0, s * .16, 0)), (0, s, 0))) for s in (-1, 1)]; O += caja_elec(.12, .10, .06, "aluminio_negro", 2, M=marco((.09, -.10, .11), (0, -1, 0)) @ Tr(0, 0, 0))
    O += mazo([(.03, .09, -.15), (.12, .13, -.12), (.26, .15, -.10), (.36, .12, -.06), (.42, .06, -.02)], .011, n=6, curva=.05); O += [calm("placa_general", marco((.355, -.158, .02), (0, -1, 0)), .05), calm("oxido_0", cara(.0215, .1, -.12), .10), calm("serie_7", cara(.0212, 0, .19), .02)]
    fija = armar("antena_parabolica", O, [("plato", tuple(piv), qz((math.cos(gr(28)), 0, math.sin(gr(28)))))])
    pf = paraboloide(R, F, 0, 10); t = .012; A = [torno("r", [(r, z + zv + t) for r, z in pf][::-1], "pintura_blanca", 72, suave=60), torno("r", [(r, z + zv) for r, z in pf], "pintura_gris", 72, suave=60), torno("b", [(R, pf[-1][1] + zv), (R + .012, pf[-1][1] + zv + .002), (R + .012, pf[-1][1] + zv + .016), (R, pf[-1][1] + zv + t)], "aluminio", 72, suave=40)]
    A += [torno("c", [(0, -.045), (.075, -.045), (.075, .05), (.12, .09), (.26, .135), (.26, zv + .27 ** 2 / 4 / F)], ["aluminio", "aluminio", "aluminio", "pintura_blanca", "aluminio"], 32, suave=30), pern_circ(.245, .1295, 12, .007, abajo=True), poner(disco(.045, .27, "inox_usado", 20, .004, -.135), Rot(90, "X"))]
    def costilla(): c = [(r, zv + r * r / 4 / F) for r in (.12, .3, .45, .6, R)]; return placa("c", [(r, z) for r, z in c] + [(r, z - .02 - .085 * (1 - (r / R) ** 1.6)) for r, z in c[::-1]], .010, "aluminio", "XZ")
    A.append(radial(costilla(), 12)[0]); A.append(torno("a", [(.52, zv + .52 ** 2 / 4 / F - .034), (.535, zv + .535 ** 2 / 4 / F - .036), (.535, zv + .535 ** 2 / 4 / F)], "aluminio", 48))
    zs = zv + F * .86; A += [torno("s", [(0, zs - .045), (.03, zs - .038), (.075, zs - .012), (.095, zs), (.095, zs + .008), (.05, zs + .02), (.05, zs + .05), (0, zs + .055)], ["pintura_blanca"] * 4 + ["aluminio"] * 3, 32, suave=40), torno("f", [(.045, zv), (.045, zv + .10), (.036, zv + .11), (.036, zv + .17), (.052, zv + .23), (.047, zv + .23), (.030, zv + .17), (0, zv + .16)], ["pintura_blanca", "aluminio_oro", "aluminio_oro", "aluminio_oro", "aluminio_oro", "hollin", "hollin"], 24, suave=35)]
    for k in range(4): a = 45 + 90 * k; b = pol(.62, a, zv + .62 ** 2 / 4 / F + t); A += [tubo("p", [b, pol(.085, a, zs + .012)], .0085, "carbono", 8), disco(.022, .008, "aluminio", 10, M=marco(b, -pol(.5, a, -1)))]
    A += [cable(pol(.03, 45, zs + .055), (0, 0, 1), pol(.10, 45, zs + .02), (1, 1, 0), .005, "hollin", .6), caja_mli((.15, .11, .07), "mli_oro", (.15, .0, .075), sem=3)]
    A += [calco("polvo_gris", pol(.45, 200, zv + .45 ** 2 / 4 / F + t + .012), (.35, .12, 1), .28), cal("rasponazo_1", pol(.5, 320, zv + .5 ** 2 / 4 / F + t + .006), (-.36, .30, 1), .12, 30), cal("no_tocar", pol(.60, 270, zv + .6 ** 2 / 4 / F + t + .003), (0, .55, 1), .045), cinta(.10, .035, "cinta_plata", marco(pol(.52, 75, zv + .52 ** 2 / 4 / F + t + .001), -pol(.48, 75, -1)) @ Rot(30), sem=3)]
    return [fija, armar("antena_parabolica__plato", A)]

@P.pieza("antena_desplegable")
def antena_desplegable():
    D, L = medidas("antena_desplegable"); R = D / 2; F = D * .37; zv = .34; piv = Vector((.72, 0, .05)); n = 18
    O = [bl((.04, .52, .62), "aluminio", (.008, 0, 0), .01), pern([cara(.028, s * .22, z) for s in (-1, 1) for z in (-.26, -.09, .09, .26)], .016), poner(torno("m", [(.20, 0), (.20, .08), (.16, .11), (.16, .30), (.185, .32), (.185, .37), (.08, .39), (0, .39)], ["aluminio", "aluminio", "mli_plata", "aluminio", "aluminio", "aluminio", "aluminio"], 40, suave=30), cara(.028)), poner(pern_circ(.172, .37, 12, .009), cara(.028))]
    O += [bl((.05, .46, .18), "aluminio", (.43, 0, .05), .012)] + [bl((.34, .04, .17), "aluminio", (.60, s * .225, .05), .014) for s in (-1, 1)] + [poner(torno("e", [(0, -.03), (.08, -.03), (.08, .05), (.055, .07), (0, .07)], "aluminio_negro", 24, suave=30), marco(piv + Vector((0, s * .245, 0)), (0, s, 0))) for s in (-1, 1)]
    O += caja_elec(.2, .16, .1, "pintura_blanca", 3, M=marco((.17, -.16, .15), (0, -1, 0)), raro=0); O += mazo([(.04, .15, -.25), (.2, .23, -.2), (.42, .295, -.13), (.55, .305, -.02), (.61, .275, .045)], .018, n=9, curva=.08)
    O += [calm("placa_general", marco((.60, -.246, .05), (0, -1, 0)), .08), calm("retirar", cara(.0285, 0, -.27), .05), cinta(.16, .05, "mli_ambar", marco((.22, -.155, -.08), (.1, -1, -.4)) @ Rot(20), sem=1)]
    fija = armar("antena_desplegable", O, [("plato", tuple(piv), qz((math.cos(gr(22)), 0, math.sin(gr(22)))))])
    g = lambda r: zv + r * r / 4 / F; A = [torno("h", [(0, -.07), (.13, -.07), (.13, .08), (.30, .14), (.30, zv - .02), (.27, zv + .01), (0, zv + .01)], ["aluminio", "aluminio", "mli_oro", "mli_oro", "aluminio", "aluminio"], 36, suave=30), pern_circ(.28, zv + .004, 18, .008), poner(disco(.075, .44, "inox_usado", 24, .006, -.22), Rot(90, "X"))]
    rr = [.27 + (R - .27) * i / 7 for i in range(8)]; vs, fs, uv = [], [], []; m = 6   # malla entre costillas, con borde festoneado y leve concavidad entre nervios
    for k in range(n):
        for j in range(m + 1):
            t = j / m; a = 360 * (k + t) / n; c = 4 * t * (1 - t)
            for i, r in enumerate(rr): q = r * (1 - .055 * c * (i / 7) ** 3); vs.append(tuple(pol(q, a, g(q) + .006 + .010 * c * (i / 7)))); 
    q = len(rr)
    for k in range(n):
        for j in range(m):
            for i in range(q - 1): b = (k * (m + 1) + j) * q + i; fs.append((b, b + 1, b + 1 + q, b + q)); uv.append([(vs[v][0], vs[v][1]) for v in fs[-1]])
    A.append(obj("malla", vs, fs, "rejilla", uv, suave=60))
    A.append(repetir(tubo("c", [(r, 0, g(r) - .004) for r in rr], [.017 - .009 * i / 7 for i in range(8)], "aluminio_oro", 8), [Rot(360 * k / n) for k in range(n)], 60)); A.append(repetir(bl((.05, .034, .04), "aluminio", (.285, 0, g(.285) - .006), .005), [Rot(360 * k / n) for k in range(n)])); A.append(repetir(disco(.014, .03, "aluminio", 8, z=-.012), [Rot(360 * k / n) @ Tr(R, 0, g(R)) for k in range(n)]))
    b0, b1 = [pol(R, 360 * k / n, g(R) + .004) for k in range(n)], []
    for k in range(n): p, s = b0[k], b0[(k + 1) % n]; b1 += [p.lerp(s, t) * (1 - .055 * 4 * t * (1 - t)) + Vector((0, 0, g(R) * .055 * 4 * t * (1 - t) * .3)) for t in (i / 6 for i in range(6))]
    A.append(tubo("cu", b1, .004, "kevlar", 5, cerrado=True)); A.append(repetir(barra("t", (.29, 0, .17), (R * .72, 0, g(R * .72) - .01), .0028, "kevlar", 4), [Rot(360 * k / n) for k in range(n)], 60))
    zs = zv + F * .84; A += [torno("s", [(0, zs - .11), (.10, zs - .09), (.24, zs - .03), (.29, zs), (.29, zs + .015), (.2, zs + .05), (.1, zs + .09), (0, zs + .1)], ["pintura_blanca"] * 4 + ["aluminio", "mli_oro", "mli_oro"], 36, suave=45), torno("f", [(.17, zv), (.15, zv + .22), (.10, zv + .25), (.10, zv + .42), (.15, zv + .58), (.14, zv + .58), (.09, zv + .42), (0, zv + .4)], ["mli_oro", "aluminio", "pintura_blanca", "pintura_blanca", "aluminio", "hollin", "hollin"], 32, suave=35)]
    for k in range(4): a = 45 + 90 * k; A += [tubo("p", [pol(.24, a, zv + .01), pol(.26, a, zs - .02)], .014, "carbono", 8), disco(.03, .015, "aluminio", 10, M=Tr(*pol(.24, a, zv + .008)))]
    A += [cinta(.2, .07, "mli_ambar", marco(pol(.302, 300, .24), pol(1, 300)) @ Rot(15), sem=9), cal("serie_8", pol(.302, 340, .23), pol(1, 340), .03), cinta(.16, .16, "cinta_plata", marco(pol(1.5, 100, g(1.5) + .024), pol(-.44, 100, 1)) @ Rot(20), sem=12)]
    return [fija, armar("antena_desplegable__plato", A)]

@P.pieza("caja_negra")
def caja_negra():
    D, L = medidas("caja_negra"); N = (0, -1, 0); O = [bl((.012, D * .96, L * .98), "aluminio", (.002, 0, 0), .003), pern([cara(.008, s * .085, t * .108) for s in (-1, 1) for t in (-1, 0, 1)], .0058), bl((.085, D * .80, .105), "pintura_naranja", (.052, 0, -.058), .008), bl((.09, D * .84, .010), "pintura_naranja", (.053, 0, -.003), .003)]
    c = marco((.060, -.076, .056), N) @ Rot(180, "Y"); O.append(poner(torno("m", [(0, 0), (.044, 0), (.050, .006), (.050, .040), (.052, .040), (.052, .052), (.050, .052), (.050, .100), (.052, .100), (.052, .112), (.050, .112), (.050, .146), (.044, .152), (0, .152)], ["pintura_naranja"] * 4 + ["pintura_blanca"] + ["pintura_naranja"] * 3 + ["pintura_blanca"] + ["pintura_naranja"] * 4, 32, suave=35), c)); O.append(poner(pern_circ(.036, .152, 8, .004), c))
    O += [bl((.03, .014, .05), "pintura_naranja", (.018, s * .05, .03), .003) for s in (-1, 1)]; O.append(poner(torno("u", [(0, 0), (.013, 0), (.014, .002), (.014, .010), (.0125, .012), (.0125, .078), (.014, .080), (.014, .088), (0, .090)], ["inox_usado"] * 3 + ["pintura_verde"] * 3 + ["inox_usado"] * 2, 16, suave=30), marco((.108, -.045, -.022), (0, 1, 0)))); O += [bl((.012, .012, .034), "inox_usado", (.100, y, -.022), .002) for y in (-.022, .024)]
    for i in range(2): O += conector(.013, "inox_usado" if i else "aluminio_oro", marco((.055, .022 + .036 * i, -.110), (0, 0, -1), X))
    O += asa(.09, .024, .004, "aluminio_negro", cara(.094, .0, -.068) @ Tr(0, 0, 0)); O += [calm("no_abrir", marco((.052, -.0805, -.05), N), .019), calm("placa_general", marco((.052, -.0805, -.088), N), .028), calm("inspeccion", cara(.0945, .045, -.045, 4), .012), calm("rasponazo_2", cara(.0945, -.03, -.095), .018), calm("quemadura_0", marco((.052, .0805, -.05), (0, 1, 0)), .07), calm("saltado_0", cara(.0945, .02, -.02), .05)]
    return [armar("caja_negra", O)]

@P.pieza("terminacion_vuelo")
def terminacion_vuelo():
    D, L = medidas("terminacion_vuelo"); f = rampa(-L / 2 + .03, L / 2 - .03); O = []; N = (0, -1, 0); y = -.045   # carga lineal en V a lo largo del tanque
    perfil = [(0.0, y - .016), (.004, y - .018), (.020, y - .004), (.024, y), (.020, y + .004), (.004, y + .018), (0.0, y + .016), (.009, y)]; O.append(lin(loft([[(a, b, z) for a, b in perfil] for z in (-L / 2, L / 2)], "cobre", suave=25)))
    zs = [-L / 2 + .05 + (L - .10) * i / 6 for i in range(7)]; zs = [z for z in zs if abs(z) > .09]; O.append(repetir(bl((.010, .058, .022), "aluminio", (.024, y, 0), .002), [Tr(0, 0, z) for z in zs], zs=[f(z) for z in zs])); O.append(repetir(pern([Tr(.029, y + s * .022, 0) @ Rot(90, "Y") for s in (-1, 1)], .004), [Tr(0, 0, z) for z in zs], zs=[f(z) for z in zs]))
    for z, s in ((-L / 2, -1), (L / 2, 1)): O.append(bl((.034, .048, .036), "aluminio_negro", (.014, y, z - s * .016), .004))
    O += caja_elec(.155, .16, .080, "pintura_blanca", 0, M=cara(0, .012, 0)); O += [conector(.013, "aluminio_oro", marco((.04, -.02 + .034 * i, -.080), (0, 0, -1), X)) for i in range(3)]; O.append(poner(torno("s", [(.024, 0), (.024, .006), (.012, .008), (.012, .026), (.015, .030), (0, .031)], ["inox_usado", "inox_usado", "plastico_rojo", "plastico_rojo", "plastico_rojo"], 16, suave=30), cara(.081, .055, .035)))
    O += [tubo("d", [(.03, .0, .088), (.03, -.01, .11), (.022, y, .12), (.02, y, .14)], .0045, "plastico_naranja", 6, curva=.02), tubo("d", [(.045, .02, .088), (.045, .0, .125), (.022, y, .15), (.02, y, .17)], .0045, "plastico_naranja", 6, curva=.02)]
    cinta_ = []
    for i in range(13): t = i / 12; cinta_.append([(.108 + .010 * math.sin(t * 7), .055 + s * .011 + .006 * math.sin(t * 5), .035 - .19 * t) for s in (-1, 1)])
    O.append(obj("cinta", [p for r in cinta_ for p in r], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(12)], "nylon_rojo", suave=60)); O.append(lin(tubo("c", [(.006, .07, -L / 2 + .02), (.006, .07, -.085)], .006, "hollin", 8)))
    O += [calm("explosivo", cara(.0805, -.022, .036), .050), calm("peligro", cara(.0805, -.004, -.014), .026), calm("rayas", cara(.0805, .012, -.058), .020), calm("retirar", cara(.1195, .055, -.075, 90), .020), calm("serie_1", marco((.04, -.0665, .05), N), .010), calm("oxido_chorreado_0", cara(.0808, .055, .0), .05), cinta(.034, .016, "mli_ambar", cara(.030, y, .30, 5), sem=3)]
    return [armar("terminacion_vuelo", O, [], f, L, .5)]

@P.pieza("camara_bordo")
def camara_bordo():
    D, L = medidas("camara_bordo"); w = D / 2; O = []; h0 = .098; S = []; n = 13   # carenado: boca abajo, cola afilada hacia arriba
    prof = [(-L / 2, .86, .80), (-L / 2 + .012, .97, .94), (-L / 2 + .04, 1.0, 1.0), (.0, .93, .88), (.06, .74, .60), (.10, .52, .33), (L / 2 - .008, .26, .10), (L / 2, .16, .02)]
    for z, a, b in prof: S.append([(-.004, -w * a, z)] + [(h0 * b * math.sin(math.pi * i / n) ** .8, -w * a * math.cos(math.pi * i / n), z) for i in range(1, n)] + [(-.004, w * a, z)])
    O.append(loft(S, "librea", False, suave=50)); a, b = prof[0][1:]; b0 = S[0]; b1 = [(max(x - .009, -.004), y * .90, z) for x, y, z in b0]; b2 = [(x, y, z + .045) for x, y, z in b1]; O += [loft([b1, b0], "aluminio", False), loft([b2, b1], "plastico_negro", False, suave=60)]
    O.append(obj("f", b2, [tuple(range(len(b2)))], "plastico_negro")); M = marco((.040, 0, -L / 2 + .030), (.10, 0, -1), X); O += [poner(torno("l", [(.034, -.03), (.034, .004), (.036, .006), (.036, .018), (.030, .021), (.028, .010), (.020, .008)], ["aluminio_negro", "aluminio_negro", "aluminio", "aluminio_negro", "plastico_negro", "plastico_negro"], 28, suave=30), M), poner(torno("v", [(.026, .008), (.017, .012), (0, .0145)], "vidrio_oscuro", 24, suave=80), M), poner(torno("l", [(.003, 0), (.003, .002), (0, .003)], "led_rojo", 8), marco((.02, .052, -L / 2 + .044), (0, 0, -1)))]
    O.append(bl((.007, D * 1.10, L * .62), "aluminio", (-.0005, 0, -.04), .002)); O.append(pern([cara(.003, s * w * 1.045, z) for s in (-1, 1) for z in (-.115, -.065, -.015, .035)], .0045)); O.append(tubo("c", [(.006, 0, L / 2 - .02), (.006, 0, L / 2 + .02), (-.004, .0, L / 2 + .045)], .0055, "hollin", 8, curva=.02))
    p = Vector((h0 * .895, 0, -.03)); O += [cal("serie_6", (h0 * .985, 0, -.075), (1, 0, .05), .012), cal("no_tocar", (h0 * .945, 0, -.025), (1, 0, .18), .010), cal("negro_chorreado_1", (h0 * .5, -w * .81, -.05), (.55, -1, .1), .09, 180), cal("saltado_2", (h0 * .97, .01, -.10), (1, .05, 0), .05), cinta(.045, .014, "cinta_plata", marco((h0 * .70, 0, .045), (1, 0, .72)) @ Rot(8), sem=4)]
    return [armar("camara_bordo", O, [("camara", (.042, 0, -L / 2 + .008), qz((.10, 0, -1)))])]

@P.pieza("baliza_luz")
def baliza_luz():
    D, L = medidas("baliza_luz"); r = D / 2; M = cara(); O = [poner(torno("b", [(r, -.004), (r, .010), (r - .003, .013), (r * .84, .013), (r * .84, .020), (r * .80, .022)], ["aluminio", "aluminio", "aluminio", "goma", "goma"], 32, suave=30), M), pern([M @ Rot(60 * i) @ Tr(r * .91, 0, .0125) for i in range(6)], .0032)]
    p = [(r * .78, .020)]   # domo con anillos de Fresnel
    for i in range(5): z = .022 + i * .0055; e = r * (.78 - .018 * i); p += [(e, z), (e - .0025, z + .003), (e, z + .0045)]
    p += [(r * .62, .054), (r * .42, .063), (r * .2, .067), (0, .068)]; O.append(poner(torno("d", p, ["plastico_rojo"] + ["plastico_rojo", "plastico_rojo", "led_rojo"] * 5 + ["plastico_rojo", "plastico_rojo", "led_rojo"], 32, suave=25), M))
    for i in range(4): O.append(poner(tubo("g", [(r * .93, 0, .012), (r * .93, 0, .055), (r * .5, 0, .076), (0, 0, .079)], .0018, "inox_usado", 6, curva=.02), M @ Rot(45 + 90 * i)))
    O += [poner(toro("g", r * .93, .0016, "inox_usado", .042, 32, 6), M), cable((.006, -r * .8, -r * .5), (0, -1, -.4), (-.004, -r * .8, -r * 1.05), (1, 0, 0), .0032, t=.6)]
    O += [calm("rasponazo_1", M @ Tr(0, -r * .915, .0131), .006), calm("oxido_1", M @ Tr(r * .65, r * .65, .0131), .010)]
    return [armar("baliza_luz", O, [("luz", (.045, 0, 0), qz(X))])]

@P.pieza("foco")
def foco():
    D, L = medidas("foco"); d = Vector((.42, 0, -1)).normalized(); c = Vector((.125, 0, .005)); M = marco(c, d, (0, 1, 0)); w = .19; O = [bl((.010, .16, .12), "acero_estructura", (.001, 0, .02), .003), pern([cara(.006, s * .062, .02 + t * .042) for s in (-1, 1) for t in (-1, 1)], .0065)]
    for s in (-1, 1): O.append(poner(placa("y", [(0, -.03), (.10, -.03), (.14, -.012), (.14, .018), (.10, .03), (0, .06)], .006, "acero_estructura", "XZ", .0015), Tr(0, s * (w / 2 + .014), .0))); O.append(pern([marco((c.x, s * (w / 2 + .017), c.z), (0, s, 0))], .012, mt="aluminio_negro"))
    O += [bl((.17, w, .040), "aluminio_negro", M=M @ Tr(0, 0, .018), b=.006), bl((.185, w * 1.06, .016), "pintura_gris_osc", M=M @ Tr(0, 0, .046), b=.004), aletas(.17, w * .96, .045, 13, .004, "aluminio_negro", M @ Rot(180, "X") @ Tr(0, 0, .002)), bl((.150, w * .86, .004), "plastico_negro", M=M @ Tr(0, 0, .0535))]
    q = [(-.054 + .036 * i, -.054 + .036 * j) for i in range(4) for j in range(4)]; O += [repetir(torno("r", [(.0165, .0055), (.0145, .0035), (.0085, .0)], "espejo", 12, suave=60), [M @ Tr(x, y, .0555) for x, y in q]), repetir(torno("l", [(.0092, 0), (.0072, .004), (0, .0058)], "luz_blanca", 10, suave=60), [M @ Tr(x, y, .0558) for x, y in q])]
    O.append(pern_rect(.170, w * .98, 3, 3, .0042, z=.054, M=M)); O.append(cable(M @ Vector((-.06, 0, -.03)), M.to_3x3() @ Vector((-1, 0, -1)), (.004, .05, .09), (1, 0, .4), .0055, t=.7)); O += conector(.012, M=M @ Tr(-.06, 0, 0) @ Rot(-120, "Y"))
    O += [calm("quemadura_1", M @ Tr(.05, .05, .0545), .06), calm("oxido_chorreado_0", cara(.0065, 0, .0), .08), calm("serie_4", cara(.0065, 0, .070), .010), cinta(.05, .018, "cinta_plata", M @ Tr(.07, -.08, .0545) @ Rot(45), sem=1)]
    return [armar("foco", O, [("luz", tuple(M @ Vector((0, 0, .07))), qz(d))])]

# =========================================================== ENERGIA ===========================================================
@P.pieza("bateria_litio")
def bateria_litio():
    D, L = medidas("bateria_litio"); w, h = D, D * .80; O = [bl((w, h, .012), "aluminio", (0, 0, .006), .003)]; r = random.Random(2); T = Tr(0, 0, L); N = (0, -1, 0)
    for z in (.022, .142): O.append(bl((w * .955, h * .93, .013), "plastico_negro", (0, 0, z), .002))
    q = [(-.1225 + .035 * i, -.0875 + .035 * j) for i in range(8) for j in range(6)]; r.shuffle(q)
    for k, m in ((slice(0, 40), "plastico_azul"), (slice(40, 45), "plastico_verde"), (slice(45, 48), "plastico_rojo")): O.append(repetir(torno("c", [(.0160, .028), (.0160, .136)], m, 12), [Tr(x, y) for x, y in q[k]]))
    O.append(repetir(bl((.262, .011, .0012), "aluminio_oro", (0, 0, .1493)), [Tr(0, -.0875 + .035 * j) for j in range(6)])); O.append(repetir(bl((.012, .024, .0012), "aluminio_oro", (0, 0, .1497)), [Tr(-.1225 + .035 * i, -.070 + .07 * j) for i in range(8) for j in range(3) if (i + j) % 2]))
    O += [bl((.21, .155, .003), "circuito", (-.01, .006, .172)), repetir(barra("p", (0, 0, .15), (0, 0, .172), .004, "laton", 6), [Tr(-.01 + s * .095, .006 + t * .068) for s in (-1, 1) for t in (-1, 1)])]
    O += [repetir(bl((.024, .024, .005), "plastico_negro", (0, 0, .176), .001), [Tr(-.07, .03), Tr(-.02, .04), Tr(.03, -.02)]), repetir(torno("k", [(.0065, .173), (.0065, .189), (.0045, .190), (0, .190)], "aluminio", 10), [Tr(.05 + .016 * i, .05) for i in range(3)]), bl((.05, .03, .018), "aluminio_negro", (-.075, -.035, .183), .002), aletas(.05, .03, .006, 6, .004, "aluminio_negro", Tr(-.075, -.035, .191))]
    O.append(repetir(bl((.018, .018, L - .0135), "aluminio", (0, 0, L / 2), .003), [Tr(s * (w / 2 - .010), t * (h / 2 - .010)) for s in (-1, 1) for t in (-1, 1)])); O.append(marco2d(rect_red(w, h, .012), rect_red(w * .74, h * .70, .02), .008, "aluminio", .0015, L - .008)); O.append(pern([T @ Tr(s * (w / 2 - .010), t * (h / 2 - .010)) for s in (-1, 1) for t in (-1, 1)], .0055))
    for z in (.052, .112): O.append(tubo("f", [(x, y, z) for x, y in rect_red(w * .945, h * .925, .012, 2)], .0022, "inox_pulido", 4, cerrado=True))
    F = lambda x, z: marco((x, -h / 2 + .004, z), N); O.append(bl((.17, .012, .078), "pintura_gris", (.045, -h / 2 + .002, .082), .003))
    O += [poner([disco(.021, .010, "plastico_naranja", 20), disco(.0165, .030, "plastico_naranja", 20), disco(.007, .036, "laton", 10)], F(.095, .085) @ Tr(0, 0, .004)), conector(.011, "aluminio_oro", F(.045, .100) @ Tr(0, 0, .004)), poner([disco(.013, .006, "aluminio", 16), bl((.022, .007, .014), "plastico_rojo", (0, 0, .012), .002)], F(.0, .100) @ Tr(0, 0, .004))]
    O.append(tubo("hv", [(.095, -h / 2 - .035, .085), (.095, -h / 2 - .055, .09), (.135, -h / 2 - .045, .17), (.128, -h / 2 + .02, .200), (.115, -.05, .185), (.115, -.0525, .152)], .0075, "plastico_naranja", 8, curva=.03))
    O += [calm("alto_voltaje", F(.018, .066) @ Tr(0, 0, .0045), .030), calm("placa_general", F(-.105, .085) @ Tr(0, 0, -.0) @ Tr(0, 0, .0), .036), calm("inspeccion", T @ Tr(-.055, -.102), .013), calm("serie_1", T @ Tr(.06, -.102), .009), cinta(.075, .016, "mli_ambar", T @ Tr(-.128, .02) @ Rot(86), sem=2), cinta(.07, .0115, "cinta_plata", marco((-.06, -h / 2 + .0085, .142), N) @ Rot(3), sem=6)]
    O.append(bl((.066, .004, .046), "pintura_blanca", (-.105, -h / 2 + .0015, .085), .001))
    return [armar("bateria_litio", O, pila(L))]

@P.pieza("bateria_anillo")
def bateria_anillo():
    D, L = medidas("bateria_anillo"); R = D / 2; f = rampa(.03, L - .03); ri = .34; O = [aro(ri, R, 0, .016, "aluminio", 64), aro(.690, R, L - .016, L, "aluminio", 64), aro(ri, .385, L - .016, L, "aluminio", 48), pern_circ(R - .022, L, 30, .0075), pern_circ(R - .022, 0, 30, .0075, abajo=True)]; n = 10
    O.append(repetir(bl((.32, .035, .012), "aluminio", (.535, 0, L - .008), .002), [Rot(36 * i) for i in range(n)])); O.append(lin(repetir(bl((.03, .03, L - .02), "aluminio", (R - .035, 0, L / 2), .004), [Rot(36 * i) for i in range(n)])))
    a = gr(15.5); C = [(.375, -.375 * math.tan(a)), (.700, -.700 * math.tan(a)), (.700, .700 * math.tan(a)), (.375, .375 * math.tan(a))]
    for i in range(n):
        g = 36 * i + 18; m = {3: "pintura_gris", 9: "pintura_crema"}.get(i, "pintura_blanca"); b = placa("m", C, L - .06, m, "XY", .008); b.data.transform(Rot(g) @ Tr(0, 0, L / 2 - .008)); b.data.update(); O.append(lin(b)); M = marco(pol(.700, g, L / 2 - .008), pol(1, g))
        O += [bl((.30, .17, .006), "aluminio", M=M @ Tr(0, 0, .002), b=.002), pern([M @ Tr(x * .138, y * .073, .005) for x in (-1, 0, 1) for y in (-1, 1)], .0045), bl((.10, .012, .012), "aluminio_negro", M=M @ Tr(0, -.052, .024), b=.003)] + [bl((.012, .012, .022), "aluminio_negro", M=M @ Tr(s * .044, -.052, .012)) for s in (-1, 1)]
        O += conector(.013, "aluminio_oro" if i != 3 else "plastico_verde", M @ Tr(-.105, -.028, .005)); O.append(poner(disco(.016, .016, "plastico_naranja", 14), M @ Tr(.10, .035, .005))); O.append(poner(disco(.016, .016, "plastico_naranja", 14), M @ Tr(-.10, .035, .005)))
        O.append(calm("alto_voltaje", M @ Tr(0, .024, .0055), .062)); t = Rot(g) @ Tr(0, 0, L - .038)
        O += [poner(disco(.013, .018, "laton", 10), t @ Tr(.44, s * .075)) for s in (-1, 1)] + [zc(bl((.03, .13, .006), "cobre", M=Rot(36 * i) @ Tr(.445, 0, L - .022), b=.001), 1.0)]; O.append(zc(repetir(bl((.20, .010, .004), m, (.58, 0, L - .037), .001), [Rot(g + d) for d in (-9, -4.5, 0, 4.5, 9)]), 1.0))
    c = [pol(.737, k, .245 + .006 * math.sin(k * .52)) for k in range(0, 360, 6)]; O += [zc(tubo("hv", c, .0095, "plastico_naranja", 8, cerrado=True), .85), zc(tubo("ref", [pol(.736, k, .036) for k in range(0, 360, 6)], .010, "aluminio", 8, cerrado=True), 0)]
    O += caja_elec(.17, .15, .10, "pintura_gris_osc", 2, M=marco(pol(.385, 200, L / 2), -pol(1, 200)), raro=0); O += [calc("placa_general", .7065, 54, .115, .058), calc("serie_9", .7065, 126, .10, .03), calc("oxido_chorreado_2", .7065, -18, .12, .09), calc("rasponazo_0", .7065, -54, .15, .05), cinta_cil(.7065, -54, .20, .09, .028, "mli_ambar", 6, sem=1), cinta_cil(.7065, 18, .075, .07, .03, "cinta_plata", -8, sem=4)]
    return [armar("bateria_anillo", O, pila(L), f, L, kmin=0.65)]

@P.pieza("panel_fijo")
def panel_fijo():
    D, L = medidas("panel_fijo"); f = rampa(-L / 2 + .03, L / 2 - .03); O = [lin(bl((.014, D, L), "aluminio", (.034, 0, 0), .003)), lin(bl((.0012, D * .965, L * .982), "panel_solar_oro", (.0414, 0, 0)))]; nx, nz = 2, 4; g = .010; cw, ch = (D * .94 - g) / nx, (L * .965 - g * 3) / nz; e = .0422
    for i in range(nx):
        for j in range(nz): O.append(lin(celdas(cw, ch, paso=.0925, M=cara(e, -D * .47 + cw / 2 + i * (cw + g), -L * .4825 + ch / 2 + j * (ch + g)))))
    a, b = cw / 3, ch / 3
    for k, (i, j, u, v) in enumerate(((0, 1, 2, 0), (1, 3, 0, 2), (1, 0, 1, 1), (0, 1, 1, 0))): O.append(bl((a * .95, b * .95, .0007), ("vidrio_edificio", "vidrio_oscuro")[k % 2], M=cara(e + .0002, -D * .47 + i * (cw + g) + a * (u + .5), -L * .4825 + j * (ch + g) + b * (v + .5))))
    for j in range(nz): z = -L * .4825 + ch / 2 + j * (ch + g); O.append(suelto(repetir(bl((.016, .006, .0008), "inox_pulido"), [cara(e + .0003, 0, z + t * ch * .30) for t in (-1, 0, 1)])))
    ps = [(s * D * .40, t * L * .42) for s in (-1, 1) for t in (-1, 0, 1)]; O.append(repetir(poner(disco(.016, .036, "aluminio", 12, .002, -.008), Rot(90, "Y")), [Tr(0, y, z) for y, z in ps], zs=[f(z) for y, z in ps])); O.append(repetir(hexa(.0055, .004, "titanio"), [cara(.041, s * D * .485, z) for s in (-1, 1) for z in (-L * .45, -L * .15, L * .15, L * .45)], zs=[f(z) for s in (-1, 1) for z in (-L * .45, -L * .15, L * .15, L * .45)]))
    O += [bl((.022, .11, .035), "aluminio_negro", (.040, .10, -L / 2 - .004), .003), tubo("c", [(.036, .07, -L / 2 - .020), (.036, .06, -L / 2 - .05), (.0, .02, -L / 2 - .055), (-.004, .02, -L / 2 - .03)], .0055, "hollin", 6, curva=.02)]; O.append(tubo("c", [(.036, .13, -L / 2 - .020), (.036, .14, -L / 2 - .045), (.0, .16, -L / 2 - .05), (-.004, .16, -L / 2 - .03)], .0055, "plastico_rojo", 6, curva=.02))
    O += [calm("no_tocar", cara(.0420, -.18, -L * .4915), .010), calm("quemadura_0", cara(e + .0004, .12, .20), .07), calm("rasponazo_1", cara(e + .0004, -.10, -.32, 30), .07), cinta(.09, .024, "mli_ambar", cara(e, -D * .46, .37, 88), sem=4), calm("serie_2", marco((.034, -D / 2, .3), (0, -1, 0)) @ Rot(90), .008)]
    return [armar("panel_fijo", O, [("sol", (.043, 0, 0), qz(X))], f, L, .5, .5)]

def centro(O, z=.30):
    """Herrajes del soporte central de un ala: rigidos (zona 1/2) aunque el ala crezca hacia arriba y hacia abajo."""
    for o in plano(O):
        c = [v.co.z for v in o.data.vertices]
        if not o.get("lin") and not o.get("zf") and abs(min(c) + max(c)) / 2 < z: zc(o, .5)
    return O
def abre(f, z0, z1): return lambda x, y, z: .5 + (1 if z > 0 else -1) * (f(z1) - .5) * min(1, max(0, (abs(z) - z0) / (z1 - z0)))   # rigido hasta z0; en z1 coincide con la zona f

@P.pieza("panel_ala")
def panel_ala():
    D, L = medidas("panel_ala"); f = rampa(-L / 2 + .03, L / 2 - .03); xb = .62
    O = [bl((.028, .30, .36), "aluminio", (.006, 0, 0), .006), pern([cara(.020, s * .12, z) for s in (-1, 1) for z in (-.15, -.05, .05, .15)], .009), poner(torno("s", [(.105, 0), (.105, .035), (.088, .045), (.088, .13), (.098, .14), (.098, .17), (.055, .18), (.055, .23), (.075, .235), (.075, .26), (0, .26)], ["aluminio", "aluminio", "mli_plata", "aluminio", "aluminio", "aluminio", "titanio", "aluminio", "aluminio", "aluminio"], 28, suave=30), cara(.02)), poner(pern_circ(.087, .17, 8, .005), cara(.02))]
    O += caja_elec(.13, .10, .055, "aluminio_negro", 2, M=marco((.10, -.105, .06), (0, -1, 0)), raro=1); O.append(bl((.05, .10, .16), "aluminio", (.30, 0, 0), .008))
    for s in (-1, 1): O.append(zfun(tubo("y", [(.29, 0, s * .055), (xb - .02, 0, s * L * .43)], .020, "carbono", 10), abre(f, .06, L * .43))); O.append(bl((.06, .045, .07), "aluminio", (xb - .025, 0, s * L * .43), .008))
    O += [lin(tubo("t", [(xb - .02, 0, -L * .47), (xb - .02, 0, L * .47)], .017, "carbono", 10)), zfun(tubo("t", [(.45, 0, -L * .215), (.45, 0, L * .215)], .011, "carbono", 8), abre(f, .06, L * .43))]
    for q in (-.36, .36): O += [bl((.035, .016, .034), "aluminio", (xb - .010, .006, q * L + .022), .002), tubo("r", [(xb - .014, .012, q * L - .052)] + [(xb + .010 * math.cos(k * .9), .020 + .010 * math.sin(k * .9), q * L - .05 + k * .0025) for k in range(30)] + [(xb - .012, .012, q * L + .025)], .0022, "inox_usado", 4), barra("t", (xb, .020, q * L - .058), (xb, .020, q * L + .034), .0055, "titanio", 8)]
    O += zfun(mazo([(.10, -.02, .10), (.24, -.075, .07), (.33, -.05, .10), (.45, -.026, L * .20), (xb - .03, -.022, L * .40), (xb + .0, -.02, L * .30)], .009, n=9, curva=.05), abre(f, .10, L * .43))
    O += [calm("placa_general", cara(.0205, 0, -.14), .036), calm("serie_7", cara(.0205, 0, .16), .014), cinta(.10, .03, "mli_ambar", marco((.105, -.0885, -.045), (0, -1, -.4)) @ Rot(15), sem=7)]
    A, e = tramo_solar(D, L, .024, 3, 3, sem=1); A += [calm("quemadura_0", marco((D * .62, -.0140, L * .22), (0, -1, 0)), .10), calm("no_tocar", marco((D * .5, .0125, -L * .45), (0, 1, 0)), .03), cinta(.20, .05, "mli_ambar", marco((D * .30, .0128, -L * .12), (0, 1, 0)) @ Rot(20), sem=3), calm("serie_3", marco((D * .85, .0130, .05), (0, 1, 0)), .03)]
    centro(O); return [armar("panel_ala", O, [("panel", (xb + .004, 0, 0))], f, L, .5), armar("panel_ala__panel", A, e, f, L, .5)]

@P.pieza("panel_abanico")
def panel_abanico():
    D, L = medidas("panel_abanico"); R = D / 2; xh = R + .34; N = (0, -1, 0)
    O = [bl((.04, .44, .56), "aluminio", (.008, 0, 0), .008), pern([cara(.028, s * .18, z) for s in (-1, 1) for z in (-.23, -.08, .08, .23)], .013), poner(torno("s", [(.17, 0), (.17, .05), (.14, .07), (.14, .17), (.155, .18), (.155, .22), (.07, .23), (0, .23)], ["aluminio", "aluminio", "mli_plata", "aluminio", "aluminio", "aluminio", "aluminio"], 32, suave=30), cara(.028)), poner(pern_circ(.135, .22, 10, .007), cara(.028))]
    O += cercha((.25, .0, 0), (xh - .10, .0, 0), .22, .013, "carbono", 9); O += caja_elec(.18, .14, .08, "pintura_blanca", 3, M=marco((.13, -.14, .06), N), raro=1)
    O += [poner(torno("h", [(0, -.14), (.14, -.14), (.15, -.13), (.15, -.02), (.18, -.01), (.18, .02), (.12, .03), (.12, .09), (.09, .10), (0, .10)], ["aluminio", "aluminio", "mli_oro", "aluminio", "aluminio", "aluminio", "titanio", "aluminio", "aluminio"], 32, suave=30), marco((xh, -.05, 0), N)), poner(pern_circ(.165, .02, 12, .006), marco((xh, -.05, 0), N)), poner(torno("h", [(0, 0), (.05, 0), (.05, .06), (.035, .075), (0, .075)], "aluminio_negro", 20, suave=30), marco((xh, -.15, 0), N))]
    O += mazo([(.06, -.10, -.18), (.2, -.16, -.12), (.32, -.05, -.10), (1.4, -.02, -.085), (xh - .2, -.02, -.08), (xh - .06, .05, -.05)], .012, n=14, curva=.06); O += [calm("placa_general", cara(.0285, 0, .22), .05), calm("retirar", marco((.13, -.2215, .06), N), .036), cinta(.09, .040, "mli_ambar", marco((.12, -.10, -.10), (0, -1, -1)) @ Rot(10), sem=8)]
    fija = armar("panel_abanico", O, [("panel", (xh, -.09, 0), qm(marco((0, 0, 0), N)))], extra=dict(gajos=12))
    t = math.tan(gr(15)); r0, r1 = .20, R - .015; A = [placa("s", [(r0, -r0 * t), (r1, -r1 * t), (r1, r1 * t), (r0, r0 * t)], .005, "panel_solar_oro", "XY")]; n = 9; h = (r1 - .10 - .34) / n; rnd = random.Random(5)
    for i in range(n):
        a, b = .34 + h * i + .008, .34 + h * (i + 1) - .008; k = max(1, round(2 * b * t / .42)); ya, yb = a * t - .028, b * t - .028
        for c in range(k): u0, u1 = -1 + 2 * c / k, -1 + 2 * (c + 1) / k; q = [(a, ya * u0 + .006), (b, yb * u0 + .006), (b, yb * u1 - .006), (a, ya * u1 - .006)]; A.append(obj("c", [(x, y, .0032) for x, y in q], [(0, 1, 2, 3)], "panel_solar" if (i, c) not in ((7, 1), (3, 0)) else "vidrio_edificio", [[(x, y) for x, y in q]]))
    A += [poner(bl((r1 - .12, .030, .036), "carbono", ((r1 + .12) / 2, 0, -.021), .004), Rot(-15)), bl((.026, 2 * r1 * t - .02, .022), "carbono", (r1 - .02, 0, -.012), .003), bl((.010, 2 * 1.3 * t - .03, .010), "aluminio", (1.3, 0, -.007)), bl((.010, 2 * 1.95 * t - .03, .010), "aluminio", (1.95, 0, -.007))]
    A += [disco(.022, .020, "titanio", 10, z=-.004, M=Rot(-15) @ Tr(r1 - .03)), placa("p", [(.12, -.115 * t), (.26, -.255 * t), (.26, .255 * t), (.12, .115 * t)], .012, "aluminio", "XY", .002), tubo("w", [(.25, .03, -.006), (r1 - .3, .16, -.006)], .004, "mli_ambar", 4)]
    A += [calco("quemadura_1", (1.75, .12, .0036), Z, .14), cinta(.16, .05, "mli_ambar", Tr(1.1, -.08, .0034) @ Rot(35), sem=2), calco("serie_5", (1.6, 0, -.0028), (0, 0, -1), .04)]
    return [fija, armar("panel_abanico__panel", A, [("sol", (1.4, 0, .003), qz(Z))], ao=.12)]

@P.pieza("panel_gigante")
def panel_gigante():
    D, L = medidas("panel_gigante"); W = pieza_cat("panel_gigante")["x"]["rollo"]; H = D / 2; xr = .34; N = (0, -1, 0); xs = .52
    O = [bl((.05, .52, L), "aluminio", (.010, 0, 0), .010), pern([cara(.035, s * .22, z * L) for s in (-1, 1) for z in (-.44, -.22, 0, .22, .44)], .014)] + [bl((.26, .05, .10), "aluminio", (.15, s * .17, z * L), .010) for s in (-1, 1) for z in (-.36, .36)]
    O += [bl((.09, .11, D * .94), "carbono", (.24, s * .235, 0), .012) for s in (-1, 1)]; O += [bl((.075, .40, .06), "aluminio", (.24, 0, z), .008) for z in (-H * .62, 0, H * .62)]
    O.append(torno("m", [(0, -H + .11), (.075, -H + .11), (.075, H - .11), (0, H - .11)], "aluminio", 24, suave=30)); O.append(torno("r", [(.075, -H * .925), (.165, -H * .925), (.168, -H * .90), (.168, H * .90), (.165, H * .925), (.075, H * .925)], ["mli_ambar", "mli_ambar", "panel_solar_oro", "mli_ambar", "mli_ambar"], 40, suave=30)); poner(O[-2:], Tr(xr, 0, 0))
    for s in (-1, 1):
        O.append(poner(torno("t", [(0, 0), (.21, 0), (.225, .012), (.225, .035), (.21, .047), (.10, .05), (.10, .09), (0, .09)], "aluminio", 36, suave=30), marco((xr, 0, s * (H - .115)), (0, 0, s)))); O.append(poner(pern_circ(.195, .047, 12, .008), marco((xr, 0, s * (H - .115)), (0, 0, s)))); O.append(bl((.20, .47, .07), "aluminio", (.27, 0, s * (H - .10)), .012))
        O += [bl((.30, .13, .15), "aluminio_negro", (xr + .02, .235, s * H * .78), .010), poner(torno("b", [(.062, 0), (.062, .03), (.050, .032), (.046, .06)], "aluminio", 20, suave=30), cara(xr + .17, .235, s * H * .78))]
    O += [poner(torno("d", [(0, 0), (.07, 0), (.07, .10), (.055, .12), (.055, .17), (0, .17)], ["aluminio_oro"] * 3 + ["aluminio_negro"] * 2, 24, suave=30), marco((xr, 0, H - .03), Z)), tubo("s", [(xr + .165, -.05, -H * .92), (xr + .165, -.05, H * .92)], .018, "aluminio", 10)]; O += caja_elec(.30, .24, .10, "pintura_blanca", 4, M=marco((.24, -.295, .3), N), raro=3); O += mazo([(.03, -.15, -.3), (.16, -.30, -.25), (.24, -.31, .05), (.24, -.30, .17)], .015, n=6, curva=.06)
    O += [calm("rayas", marco((.24, -.2905, -H * .55), N) @ Rot(90), .05), calm("no_pisar", marco((.24, -.2905, -.55), N) @ Rot(90), .05), calm("placa_general", cara(.0355, 0, -.30), .10), calm("serie_0", marco((.24, -.2905, H * .55), N) @ Rot(90), .035), poner(cinta_cil(.168, 4, -1.1, .3, .06, "mli_ambar", 12, sem=3), Tr(xr)), poner(cinta_cil(.168, 0, .75, .24, .06, "cinta_plata", -7, sem=9), Tr(xr))]
    fija = armar("panel_gigante", O, [("panel", (xs, 0, 0))]); Wd = D * .92; F = lambda x, z=0, y=0: marco((x, -.004 - y, z), N); n = W; A = []
    A.append(obj("manta", [(x, .010 * math.sin(x * 1.7), s * Wd / 2) for x in [W * i / (n * 2) for i in range(n * 2 + 1)] for s in (-1, 1)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n * 2)] , "panel_solar_oro", suave=60)); d = copia(A[0]); d.data.flip_normals(); d.data.transform(Tr(0, .004, 0)); A.append(d); rnd = random.Random(8)
    for i in range(n):
        for j in range(4):
            w, h = .90, Wd / 4 - .05; x = i + .5; z = -Wd / 2 + (j + .5) * Wd / 4; y = -.0025 + min(.010 * math.sin(x0 * 1.7) for x0 in (i + .05, i + .5, i + .95)) - .001; a = round(w / .125) * .125; b = round(h / .125) * .125; A.append(obj("c", [(x + p * w / 2, y, z + q * h / 2) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [(0, 1, 2, 3)], "panel_solar" if rnd.random() > .05 else "vidrio_edificio", [((0, 0), (a, 0), (a, b), (0, b))]))
    A = [zfun(o, lambda x, y, z: min(1, max(0, x / W))) for o in A]; K = lambda o, v: zc(o, v)
    for s in (-1, 1): A.append(zfun(tubo("b", [(x, .115, s * H * .78) for x in (0, W * .33, W * .66, W)], .042, "carbono", 12), lambda x, y, z: min(1, max(0, x / W))))
    for i in range(1, n + 1): A.append(K(bl((.03, .02, Wd), "aluminio" if i == n else "carbono", (i if i < n else W, .016, 0), .003), i / n)); A += [K(bl((.03, .085, .04), "aluminio", (i if i < n else W, .065, s * H * .78), .004), i / n) for s in (-1, 1)] if i % 3 == 0 else []
    A.append(K(bl((.09, .10, Wd + .06), "aluminio", (W + .02, .05, 0), .010), 1)); A.append(K(repetir(disco(.05, .03, "aluminio_oro", 14), [marco((W + .065, .115, s * H * .78), X) for s in (-1, 1)]), 1)); A += [K(calm("quemadura_0", F(7.3, .5, .012), .35), 7.3 / W), K(calm("rayas", marco((W + .0655, .05, 0), X) @ Rot(90), .05), 1), K(cinta(.4, .1, "mli_ambar", F(4.02, -.9, .012) @ Rot(70), sem=4), 4.02 / W), K(cinta(.5, .12, "cinta_plata", marco((11.5, .026, .8), (0, 1, 0)) @ Rot(10), sem=5), 11.5 / W)]
    p = Pieza("panel_gigante__panel", plano(A), [("sol", (W / 2, -.005, 0), qz(N))], largo=float(W), ao=.25, extra=dict(eje="x", zonas=dict(sol=.5))); return [fija, p]

@P.pieza("rtg")
def rtg():
    D, L = medidas("rtg"); R = D / 2; f = rampa(.12, L - .12); O = [torno("c", [(0, .012), (.105, .012), (.140, .030), (.148, .030), (.148, .062), (.128, .070), (.128, .115), (.1281, .1151), (.128, L - .115), (.128, L - .070), (.148, L - .062), (.148, L - .030), (.140, L - .030), (.100, L - .010), (.060, L - .006), (.060, L), (0, L)], ["titanio"] * 3 + ["aluminio", "titanio", "pintura_blanca", "pintura_blanca", "pintura_blanca", "pintura_blanca", "titanio", "aluminio", "aluminio", "titanio", "titanio", "aluminio", "aluminio"], 40, suave=30)]; lin(O[0])
    a = placa("a", [(.126, .085), (.20, .085), (R - .012, .125), (R - .002, .15), (R - .002, L - .15), (R - .012, L - .125), (.20, L - .085), (.126, L - .085)], .007, "pintura_blanca", "XZ", .001); O.append(repetir(lin(a), [Rot(45 * i) for i in range(8)])); lin(O[-1]); O.append(lin(repetir(bl((.006, .030, L - .31), "pintura_blanca", (R - .003, 0, L / 2), .001), [Rot(45 * i) for i in range(8)])))
    for z in (.046, L - .046): O.append(pern([Rot(15 * i) @ Tr(.139, 0, z + (.016 if z > .3 else -.016)) @ (Matrix() if z > .3 else Rot(180, "X")) for i in range(24)], .0055))
    for s in (-1, 1): O.append(lin(repetir(tubo("t", [(.137, s * .030, .10), (.137, s * .030, L - .10)], .0075, "inox_pulido", 8), [Rot(45 * i) for i in range(8)])))
    for z in (.098, L - .098): O.append(toro("m", .139, .009, "inox_pulido", z, 40, 8))
    O += [torno("p", [(.10, 0), (.175, 0), (.175, .010), (.10, .014)], "aluminio", 32, suave=30), repetir(bl((.05, .035, .012), "aluminio", (.185, 0, .006), .002), [Rot(90 * i + 22.5) for i in range(4)]), pern([Rot(90 * i + 22.5) @ Tr(.193, 0, .012) for i in range(4)], .007)]
    O += conector(.018, "aluminio_oro", mc(.146, 22.5, .046)); O += conector(.018, "aluminio_negro", mc(.146, -22.5, .046)); O += lin(cano([pol(.139, -67.5, L - .098), pol(.20, -67.5, L - .098), pol(.20, -67.5, .16), pol(.139, -67.5, .098)], .0075, "inox_pulido", tuercas=(False, False))); O += valvula(.014, "inox_usado", mc(.205, -67.5, L * .55), False)
    M = lambda i, z, s=-1: marco(pol(.235, 45 * i, z) + pol(.0036, 45 * i + 90 * s), pol(1, 45 * i + 90 * s)); O += [calm("radiacion", M(0, L * .56), .085), calm("placa_general", M(0, L * .33), .060), calm("cuidado_caliente", M(7, L * .55, 1), .045), calm("radiacion", M(3, L * .55), .085), calm("quemadura_0", M(7, .16, -1), .12), calm("quemadura_1", M(1, L - .17, -1), .11), calm("serie_5", M(6, L * .4, 1), .018), cinta(.07, .02, "mli_ambar", M(5, L * .7) @ Rot(20), sem=1)]
    return [armar("rtg", O, pila(L), f, L, kmin=0.55)]

@P.pieza("celda_combustible")
def celda_combustible():
    D, L = medidas("celda_combustible"); R = D / 2; f = rampa(.495, .938); O = [disco(R, .016, "aluminio", 48, .003), disco(R, .016, "aluminio", 48, .003, L - .016), pern_circ(R - .012, L, 12, .005, fase=15)]; zp = [.505 + .0162 * i for i in range(27)]
    O.append(lin(repetir(bl((.020, .020, L - .02), "aluminio", (R - .016, 0, L / 2), .004), [Rot(45 + 90 * i) for i in range(4)]))); w, h = .255, .215
    for k, m in ((0, "carbono_mate"), (1, "aluminio_oro"), (2, "inox_pulido")): O.append(lin(repetir(bl((w + (.012 if k == 1 else 0), h + (.012 if k == 2 else 0), .0125), m, b=.001), [Tr(0, 0, z) for z in zp[k::3]])))
    for z in (.475, zp[-1] + .030): O.append(bl((w + .05, h + .05, .036), "aluminio", (0, 0, z), .005))
    O.append(lin(bl((w - .012, h - .012, zp[-1] - zp[0] + .036), "carbono_mate", (0, 0, (zp[0] + zp[-1]) / 2)))); O += [bl((.70 * D, .014, .030), "aluminio", (0, -.1295, .30 + q), .002) for q in (-.035, .035)]
    q = [(sx * (w / 2 + .012), sy * h * .34) for sx in (-1, 1) for sy in (-1, 0, 1)] + [(sx * w * .28, sy * (h / 2 + .013)) for sx in (-1, 1) for sy in (-1, 1)]; O.append(lin(repetir(barra("t", (0, 0, .47), (0, 0, zp[-1] + .075), .0055, "titanio", 6), [Tr(x, y) for x, y in q]))); O.append(repetir(hexa(.011, .010, "titanio"), [Tr(x, y, zp[-1] + .048) for x, y in q])); O.append(repetir(tubo("r", [(.009 * math.cos(k), .009 * math.sin(k), zp[-1] + .058 + k * .0012) for k in range(13)], .002, "inox_usado", 4), [Tr(x, y) for x, y in q]))
    for s, m in ((-1, "plastico_naranja"), (1, "plastico_negro")): O += [bl((.03, .05, .012), "cobre", (s * .15, 0, zp[-1] + .03), .002) , zfun(tubo("p", [(s * .165, 0, zp[-1] + .032), (s * .185, -.01, zp[-1] + .01), (s * .178, -.06, .75), (s * .172, -.09, .47)] + ([(-.045, -.160, .395)] if s < 0 else [(.105, -.158, .345), (.047, -.165, .322)]), .0115, m, 8, curva=.05), lambda x, y, z: f(z))]
    # seccion de accesorios: bomba, condensador, acumuladores, valvulas
    O += [poner([torno("b", [(0, 0), (.040, 0), (.046, .006), (.046, .075), (.052, .078), (.052, .092), (.034, .098), (.034, .125), (0, .128)], ["pintura_gris"] * 4 + ["aluminio"] * 4, 24, suave=30)], marco((-.11, -.09, .10), X)), bl((.11, .09, .13), "aluminio", (.09, .08, .10), .006), aletas(.11, .13, .016, 12, .003, "aluminio", marco((.09, .125, .10), (0, 1, 0)))]
    O += botella(.042, .20, "titanio", Tr(-.11, .08, .06), 20); O += botella(.034, .17, "pintura_verde", Tr(.115, -.04, .05), 20); O += caja_elec(.15, .13, .06, "aluminio_negro", 3, M=marco((-.02, -.135, .30), (0, -1, 0)), raro=1)
    for pts, r, m in (([(-.11, .08, .285), (-.11, .08, .36), (-.06, .02, .38), (-.06, .02, .46)], .008, "inox_pulido"), ([(.115, -.04, .245), (.115, -.04, .33), (.06, .02, .36), (.06, .02, .46)], .008, "inox_pulido"), ([(.010, -.09, .10), (.09, -.09, .10), (.16, .02, .10), (.16, .02, .40), (.10, .06, .41), (.10, .06, .46)], .011, "aluminio"), ([(.09, .08, .165), (.09, .08, .25), (-.02, .09, .30), (-.10, .06, .42), (-.10, .06, .46)], .010, "aluminio"), ([(-.11, .08, .06), (-.11, .08, .035), (-.02, .12, .035), (.05, .10, .05)], .006, "cobre")): O += cano(pts, r, m)
    O += valvula(.018, "laton", marco((.16, .02, .24), X)); O += valvula(.015, "inox_usado", marco((-.075, .035, .372), (-1, 0, 0)), mv="plastico_azul"); O.append(poner(caja_mli((.02, .20, .30), "manta", n=6, amp=.006, sem=2), Tr(-.165, .02, .72))); O.append(cinta(.18, .03, "mli_ambar", marco((-.1785, .02, .80), (-1, 0, 0)), sem=5))
    Ny = (0, -1, 0); O += [calm("placa_general", marco((0, -(h + .05) / 2, .475), Ny), .034), calm("lh2", marco((.115, -.0745, .14), Ny), .020), calm("alto_voltaje", marco((-.02, -.1995, .30), Ny), .034), calm("polvo_gris", marco((.02, .05, .0165), Z), .13), calm("h2o", marco((-.11, .1225, .14), (0, 1, 0)), .02), calm("inspeccion", marco((0, -(h + .05) / 2, zp[-1] + .03), Ny), .018)]
    return [armar("celda_combustible", O, pila(L), f, L)]

@P.pieza("reactor")
def reactor():
    D, L = medidas("reactor"); R = D / 2; z0, z1 = .10, 2.12; r1 = .37; f = rampa(z0 + .06, z1 - .06); C = [(R - .03, z0), (r1, z1)]; inc = math.degrees(math.atan((R - .03 - r1) / (z1 - z0))); rz = lambda z: interp(C, z); r = random.Random(3)
    O = [torno("b", [(R - .10, 0), (R, 0), (R, .05), (R - .02, .07), (R - .02, .10), (R - .10, .10)], "aluminio", 64, suave=30), pern_circ(R - .055, .10, 36, .010), lin(torno("i", C[::-1], "carbono_mate", 48)), aro(r1 - .05, r1 + .035, z1 - .02, z1 + .05, "aluminio", 48, .006), pern_circ(r1 + .01, z1 + .05, 24, .008)]
    n = 24
    for i in range(n): O.append(lin(losa([(rz(z), z) for z in (z0 + .01, (z0 + z1) / 2, z1 - .03)], 15 * i + .9, 15 * i + 14.1, .010, "carbono_carbono" if i not in (4, 21) else "aluminio_negro", 2, .004)))
    O.append(lin(repetir(tubo("hp", [(rz(z0) + .008, 0, z0 + .005), (rz(z1) + .012, 0, z1)], .013, "titanio", 8), [Rot(15 * i) for i in range(n)], 60)))
    for z in (.62, 1.18, 1.72): O.append(zc(torno("a", [(rz(z - .012) + .010, z - .012), (rz(z) + .026, z - .010), (rz(z) + .026, z + .010), (rz(z + .012) + .010, z + .012)], "aluminio", 48, suave=30), f(z)))
    O.append(lin(repetir(barra("v", (R - .034, 0, .09), (r1 + .012, 0, z1), .012, "titanio", 8), [Rot(60 * i + 7) for i in range(6)]))); O.append(torno("c", [(.10, z1 + .02), (.34, z1 + .02), (.34, z1 + .04), (.10, z1 + .04)], "aluminio", 32, suave=30))
    # convertidores de ciclo cerrado alrededor del eje
    s = [torno("s", [(0, 2.17), (.055, 2.17), (.062, 2.18), (.062, 2.36), (.074, 2.365), (.074, 2.385), (.046, 2.39), (.046, 2.47), (.036, 2.49), (0, 2.49)], ["aluminio"] * 5 + ["aluminio", "titanio_quemado", "titanio_quemado", "titanio_quemado"], 20, suave=30), pern([Rot(60 * k) @ Tr(.068, 0, 2.385) for k in range(6)], .005)]; O += clones(s, [Rot(45 * i + 22.5) @ Tr(.25, 0, 0) for i in range(8)])
    for rr, z, t, m in ((.25, 2.505, .022, "titanio_quemado"), (.25, 2.43, .016, "titanio_quemado"), (.335, 2.20, .018, "inox_usado")): O.append(toro("m", rr, t, m, z, 48, 10))
    O += radial(cano([(.25, 0, 2.52), (.25, 0, 2.60), (.40, 0, 2.66), (.375, 0, 2.98), (.20, 0, 3.02), (.16, 0, 3.08)], .015, "titanio_quemado", .05, 8, (False, False)), 4, 22.5); O += radial(cano([(.335, 0, 2.20), (.40, 0, 2.20), (r1 + .02, 0, 2.05)], .014, "inox_usado", .04, 8, (False, True)), 6, 10)
    O += [torno("e", [(0, 2.60), (.345, 2.60), (.365, 2.62), (.365, 2.66), (.300, 2.95), (.285, 2.97), (0, 2.97)], ["aluminio", "aluminio", "aluminio", "pintura_gris", "aluminio", "aluminio"], 48, suave=30), repetir(bl((.05, .02, .06), "aluminio", (.355, 0, 2.70), .004), [Rot(90 * i) for i in range(4)]), repetir(barra("p", (.388, 0, z1 + .03), (.350, 0, 2.64), .010, "titanio", 8), [Rot(60 * i + 40) for i in range(6)]), pern_circ(.325, 2.60, 0 + 16, .008, abajo=True)]
    O += [torno("n", [(0, 3.0), (.165, 3.0), (.165, 3.30), (.15, 3.32), (0, 3.32)], "titanio_quemado", 32, suave=30)] + clones([torno("t", [(0, 3.01), (.047, 3.01), (.050, 3.015), (.050, 3.285), (.047, 3.29), (.014, 3.292), (.014, 3.335), (.020, 3.337), (.020, 3.352), (0, 3.352)], ["aluminio"] * 5 + ["titanio", "aluminio", "aluminio", "aluminio"], 16, suave=30), bl((.006, .034, .25), "hollin", (.0475, 0, 3.15))], [Rot(36 * i) @ Tr(.185, 0, 0) @ Rot(r.uniform(-60, 60)) for i in range(10)])
    O += [aro(.0, .255, L - .026, L, "aluminio", 40), repetir(barra("p", (.225, 0, 2.97), (.235, 0, L - .02), .009, "titanio", 8), [Rot(36 * i + 18) for i in range(10)]), pern_circ(.235, L, 10, .007, fase=18)]
    K = lambda n, a, z, h: calc(n, rz(z) + .0125, a, z, h, R2=rz(z + .3) + .0125, z2=z + .3); O += [K("radiacion", -52.5, 1.45, .17), K("cuidado_caliente", -37.5, .85, .06), K("placa_general", 22.5, .36, .10), calc("radiacion", .336, -20, 2.80, .11, R2=.300, z2=2.95), calc("peligro", .336, 25, 2.80, .06, R2=.300, z2=2.95), K("quemadura_1", 7.5, 1.9, .2), K("serie_4", -52.5, .30, .04), cal("oxido_0", pol(r1 + .036, -30, z1 + .015), pol(1, -30), .06)]
    O += [zc(cinta_cil(rz(1.0) + .0105, -22.5, 1.0, .15, .05, "mli_ambar", 0, sem=2, incl=inc), f(1.0)), bl((.10, .13, .07), "aluminio_negro", M=mc(.352, 65, 2.20), b=.006)] + conector(.02, M=mc(.352, 65, 2.20) @ Tr(0, 0, .034))
    return [armar("reactor", O, pila(L), f, L)]

@P.pieza("radiador_fijo")
def radiador_fijo():
    D, L = medidas("radiador_fijo"); f = rampa(-L / 2 + .10, L / 2 - .10); O = [lin(bl((.016, D, L), "pintura_blanca", (.045, 0, 0), .004))]; n = 9; ys = [-D / 2 + D * (i + .5) / n for i in range(n)]
    O.append(lin(repetir(loft([[(.053, -.020, z), (.064, -.010, z), (.064, .010, z), (.053, .020, z)] for z in (-L / 2 + .085, L / 2 - .085)], "pintura_blanca", False, suave=20), [Tr(0, y) for y in ys])))
    for s in (-1, 1): O += [tubo("c", [(.066, -D / 2 + .03, s * (L / 2 - .055)), (.066, D / 2 - .03, s * (L / 2 - .055))], .021, "aluminio", 14), repetir(disco(.026, .018, "aluminio_negro", 6, z=-.009), [marco((.066, t * (D / 2 - .03), s * (L / 2 - .055)), (0, 1, 0)) for t in (-1, 1)]), repetir(bl((.030, .016, .056), "aluminio", (.058, 0, s * (L / 2 - .055)), .003), [Tr(0, y) for y in (-.35, 0, .35)])]
    for s, y in ((-1, .30), (1, -.30)): O += cano([(.066, y, s * (L / 2 - .055)), (.066, y, s * (L / 2 + .035)), (.0, y, s * (L / 2 + .035)), (-.02, y, s * (L / 2 + .035))], .013, "inox_pulido", tuercas=(True, False)); O += valvula(.018, "inox_usado", marco((.066, y, s * (L / 2 + .012)), X), s > 0, "plastico_azul")
    q = [(s * D * .42, t * L * .40) for s in (-1, 1) for t in (-1, 0, 1)]; O.append(repetir(bl((.05, .06, .05), "fibra_vidrio", (.016, 0, 0), .005), [Tr(0, y, z) for y, z in q], zs=[f(z) for y, z in q])); O.append(repetir(hexa(.007, .005, "titanio"), [cara(.053, y, z) for y, z in q], zs=[f(z) for y, z in q]))
    for i, z, h in ((1, .22, .30), (6, -.25, .36), (4, .48, .18)): O.append(zc(bl((.0175, D / n * .97, h), "pintura_crema", (.0455, (ys[i] + ys[i + 1]) / 2, z), .001), f(z)))
    O += [calm("flecha", cara(.0535, (ys[0] + ys[1]) / 2, .42, 90), .028), calm("flecha_roja", cara(.0535, (ys[7] + ys[8]) / 2, .42, -90), .028), calm("polvo_gris", cara(.0538, (ys[2] + ys[3]) / 2, -.52), .10), calm("negro_chorreado_1", cara(.0538, (ys[5] + ys[6]) / 2, .55), .20), cinta(.09, .03, "mli_ambar", cara(.0535, (ys[3] + ys[4]) / 2, .1, 88), sem=2), calm("placa_general", cara(.0535, (ys[4] + ys[5]) / 2, -.40), .042)]
    return [armar("radiador_fijo", O, [("cara", (.064, 0, 0), qz(X))], f, L, .5, .45)]

@P.pieza("radiador_ala")
def radiador_ala():
    D, L = medidas("radiador_ala"); f = rampa(-L / 2 + .05, L / 2 - .05); xb = .50; N = (0, -1, 0)
    O = [bl((.035, .40, .46), "aluminio", (.008, 0, 0), .008), pern([cara(.0255, s * .165, z) for s in (-1, 1) for z in (-.19, -.065, .065, .19)], .011), poner(torno("j", [(.13, 0), (.13, .04), (.105, .05), (.105, .15), (.12, .16), (.12, .19), (.07, .20), (.07, .24), (0, .24)], ["aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio", "aluminio", "titanio", "aluminio"], 32, suave=30), cara(.025)), poner(pern_circ(.108, .19, 10, .006), cara(.025))]
    for s in (-1, 1): O += [zfun(tubo("y", [(.24, 0, s * .05), (xb - .03, 0, s * L * .40)], .026, "aluminio", 10), abre(f, .06, L * .40)), bl((.07, .06, .08), "aluminio", (xb - .035, 0, s * L * .40), .008), zfun(tubo("m", [(.21, s * .055, s * .03), (.30, s * .07, s * .09), (xb - .06, s * .06, s * L * .17), (xb + .01, .055, s * L * .20), (xb + .055, .014, s * L * .20 + .03)], .015, "inox_usado", 8, curva=.05), abre(f, .09, L * .20))]
    O += [lin(tubo("t", [(xb - .03, 0, -L * .45), (xb - .03, 0, L * .45)], .022, "aluminio", 10)), bl((.09, .13, .15), "aluminio", (.255, 0, 0), .010)]
    for q in (-.36, .36): O.append(bl((.05, .02, .04), "aluminio", (xb - .012, 0, q * L + .034), .003))
    O += botella(.055, .24, "titanio", marco((.12, -.16, -.13), Z), 20); O += cano([(.12, -.16, .118), (.12, -.16, .20), (.12, -.052, .20), (.12, -.030, .094)], .009, "inox_pulido"); O += valvula(.018, "inox_usado", marco((.12, -.115, .20), Z), True, "plastico_rojo"); O += caja_elec(.14, .11, .06, "aluminio_negro", 2, M=marco((.13, .13, .0), (0, 1, 0)))
    O += [calm("placa_general", cara(.0260, 0, -.185), .045), calm("alta_presion", marco((.12, -.2155, -.02), N), .028), calm("oxido_1", cara(.026, .13, .13), .08), cinta(.065, .03, "mli_ambar", marco((.255, -.0655, .02), N) @ Rot(-12), sem=6)]
    A, e = tramo_radiador(D, L, .034, 8, sem=4); A += [calm("serie_9", marco((D * .5, -.0095, 0), N), .034), calm("polvo_gris", marco((D * .28, -.0176, -L * .19), N), .28), calm("negro_chorreado_0", marco((D * .74, -.0176, L * .2), N), .36), cinta(.12, .04, "mli_ambar", marco((D * .62, -.0092, -L * .25), N), sem=2), calm("rasponazo_0", marco((D * .4, .0176, L * .19), (0, 1, 0)), .12)]
    centro(O); return [armar("radiador_ala", O, [("panel", (xb + .004, 0, 0))], f, L, .5), armar("radiador_ala__panel", A, e, f, L, .5)]

if __name__ == "__main__": P.main()

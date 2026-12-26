"""Vegetacion y piedras sueltas -> datos/modelos/vegetacion.imp

pasto_a..d, helecho, arbusto_a..c, palmera_a..c (sabal), palmito_a..b, pino_a..c, roble_a..c, tronco y roca_<mundo>_a..d.

Convenciones
* Origen en la base, +Z arriba, metros; todo esta enterrado unos centimetros para que no flote en el terreno irregular.
* Cuatro niveles de detalle armados aparte (no por decimacion): el ultimo son pocos racimos grandes con la misma silueta.
* Hojas: tarjetas con recorte (atlas de herramientas/texturas/plantas.py). La normal mira hacia afuera de la copa, no hacia donde mira
  la tarjeta: asi la copa se sombrea como un volumen y no como papelitos. La cara de adelante es siempre la de afuera.
* Oclusion: no se hornea con rayos; se integra la densidad de hojas alrededor de cada vertice (el interior de la copa queda oscuro).
* Canal 'zona' (0..1): cuanto se mueve con el viento (0 base del tronco, 1 punta de hoja). Las piezas comunes no lo usan con largo 0.
* Las rocas se hacen con una forma analitica muy fina que despues se decima; los cuatro niveles salen de la misma forma.

Uso: vegetacion.py            exporta todo
     vegetacion.py tris [id]  triangulos por nivel
     vegetacion.py solo id…   exporta un paquete de prueba (vegetacion_prueba.imp en TMP) con esas mallas
"""
import sys, os, math, time
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from centro import *
import centro as C
B = C.B
sys.path.insert(0, os.path.join(B.RAIZ, "herramientas", "texturas"))
from plantas import CELDAS
_u, _uu = C._u, C._uu
UP = np.array((0, 0, 1.))
def suave(a, b, x): t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def celda(capa, n): return CELDAS[capa][n]
def perp(v, w): """Versor perpendicular a v lo mas parecido a w."""; w = w - v * (w * v).sum(-1, keepdims=True); return _uu(w)

# ================================================================= malla de una planta
class Planta:
    """Triangulos y cuadrilateros sueltos con normal, uv, material, flexion y oclusion por esquina."""
    def __init__(s, q, sem): s.q, s.g, s.F, s.vol, s.mats = q, np.random.default_rng(sem), [], [], []; s.centro, s.radio = np.zeros(3), np.ones(3)
    def caras(s, P, N, U, m, flex=0.0, ao=None):
        P = np.asarray(P, float)
        if len(P) == 0: return
        if m not in s.mats: s.mats.append(m)
        k = P.shape[:2]; s.F.append((P, np.broadcast_to(N, P.shape), np.asarray(U, float), s.mats.index(m), np.broadcast_to(np.asarray(flex, float), k), None if ao is None else np.broadcast_to(np.asarray(ao, float), k)))
    def tris(s): return sum(len(f[0]) * (f[0].shape[1] - 2) for f in s.F)
    # ---- madera
    def tubo(s, P, R, m, n, tam=1.0, flex=(0, 0), punta=False, giro=0.0, ao=None, base=None):
        """Rama por los puntos P con radios R. flex: valor en la base y en la punta. base: funcion (angulo, i) -> factor de radio."""
        P, R = np.asarray(P, float), np.asarray(R, float); k = len(P)
        if k < 2: return
        d = _uu(np.diff(P, axis=0)); T = np.concatenate([d[:1], _uu(d[:-1] + d[1:]) if k > 2 else d[:0], d[-1:]]); u = _u(np.cross(T[0], (0, 0, 1) if abs(T[0][2]) < .9 else (1, 0, 0))); an = np.arange(n + 1) * TAU / n + giro; A = []
        for i in range(k): u = _u(u - T[i] * (u @ T[i])); A.append(u * np.cos(an)[:, None] + np.cross(T[i], u) * np.sin(an)[:, None])
        A = np.array(A); rr = R[:, None] * (np.array([[base(a, i) for a in an[:-1]] + [base(an[0], i)] for i in range(k)]) if base else 1); V = P[:, None] + A * rr[..., None]; c = TAU * R.max(); rep = max(1, round(c / tam)); es = rep / c * tam if c < tam else 1.0; v = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]) / tam * min(es, 2.6); uu = np.arange(n + 1) / n * rep
        N = A.copy()
        if base:   # normal de la superficie abollada
            du = np.roll(V[:, :-1], -1, 1) - np.roll(V[:, :-1], 1, 1); dv = np.gradient(V[:, :-1], axis=0); nn = _uu(np.cross(du, dv)); nn = np.where((nn * A[:, :-1]).sum(-1, keepdims=True) < 0, -nn, nn); N = np.concatenate([nn, nn[:, :1]], 1)
        f = np.linspace(flex[0], flex[1], k); J = np.arange(n); I = np.arange(k - 1)[:, None]; q = lambda Z: np.stack([Z[I, J], Z[I, J + 1], Z[I + 1, J + 1], Z[I + 1, J]], 2).reshape(-1, 4, Z.shape[-1])
        UV = np.stack([np.broadcast_to(uu, (k, n + 1)), np.broadcast_to(v[:, None], (k, n + 1))], -1); s.caras(q(V), q(N), q(UV) * tam, m, q(np.broadcast_to(f[:, None, None], (k, n + 1, 1)))[..., 0], ao)
        if punta:   # tapa conica
            t = P[-1] + T[-1] * R[-1] * 1.5; w = V[-1]; s.caras(np.stack([w[:-1], w[1:], np.broadcast_to(t, w[:-1].shape)], 1), np.stack([N[-1][:-1], N[-1][1:], np.broadcast_to(T[-1], w[:-1].shape)], 1), np.stack([UV[-1][:-1], UV[-1][1:], UV[-1][:-1] + (0, .05)], 1) * tam, m, f[-1], ao)
    # ---- hojas
    def afuera(s, P): """Direccion hacia afuera de la copa (gradiente del elipsoide)."""; return _uu((P - s.centro) / s.radio ** 2 + 1e-9)
    def tarjetas(s, O, X, Y, c, m, blando=.75, arriba=.15, flex=(.35, 1.0), espejo=True, vol=True, giros=False, ao=None, frente=None, medio=False, pliegue=0.0):
        """n tarjetas: O borde de abajo al medio (o centro si medio), X ancho, Y alto. blando: cuanto manda la normal de la copa."""
        O, X, Y = (np.atleast_2d(np.asarray(a, float)) for a in (O, X, Y)); n = len(O); X, Y = np.broadcast_to(X, (n, 3)), np.broadcast_to(Y, (n, 3)); B0 = O - Y / 2 if medio else O; ce = B0 + Y / 2; af = s.afuera(ce); g = _uu(np.cross(X, Y)); fr = af if frente is None else np.broadcast_to(frente, g.shape); inv = (g * fr).sum(1) < 0
        X = np.where(inv[:, None], -X, X); g = np.where(inv[:, None], -g, g); P = np.stack([B0 - X / 2, B0 + X / 2, B0 + X / 2 + Y, B0 - X / 2 + Y], 1)
        c = np.broadcast_to(np.asarray(c, float), (n, 4)); u0, v0, u1, v1 = c.T; U = np.stack([np.stack([u0, v0], 1), np.stack([u1, v0], 1), np.stack([u1, v1], 1), np.stack([u0, v1], 1)], 1)
        if espejo: e = s.g.random(n) < .5; U[e] = U[e][:, [1, 0, 3, 2]]
        if giros: r = s.g.integers(0, 4, n); U = np.stack([U[i][(np.arange(4) + r[i]) % 4] for i in range(n)])
        if pliegue:   # dos mitades dobladas por el nervio del medio: de canto no desaparece y no se lee como una placa
            h = g * (np.linalg.norm(X, axis=1) * pliegue)[:, None]; a, b = (P[:, 0] + P[:, 1]) / 2 + h, (P[:, 2] + P[:, 3]) / 2 + h * .35; ua, ub = (U[:, 0] + U[:, 1]) / 2, (U[:, 2] + U[:, 3]) / 2; P = np.concatenate([np.stack([P[:, 0], a, b, P[:, 3]], 1), np.stack([a, P[:, 1], P[:, 2], b], 1)]); U = np.concatenate([np.stack([U[:, 0], ua, ub, U[:, 3]], 1), np.stack([ua, U[:, 1], U[:, 2], ub], 1)]); g = _uu(np.cross(P[:, 1] - P[:, 0], P[:, 3] - P[:, 0]))
        N = _uu(s.afuera(P) * blando + g[:, None] * (1 - blando) + UP * arriba); s.caras(P, N, U, m, np.array([flex[0], flex[0], flex[1], flex[1]]) if not medio else (flex[0] + flex[1]) / 2, ao)
        if vol: s.vol.append((ce, np.linalg.norm(X, axis=1) * np.linalg.norm(Y, axis=1)))
    def lamina(s, G, U, m, flex, N=None, ao=None, doblar=None):
        """Grilla de puntos G (a x b x 3) con uv U (a x b x 2): hojas grandes curvas. N opcional por punto."""
        G, U = np.asarray(G, float), np.asarray(U, float)
        if N is None: du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = _uu(np.cross(dv, du))
        a, b = G.shape[:2]; q = lambda Z: np.stack([Z[:-1, :-1], Z[:-1, 1:], Z[1:, 1:], Z[1:, :-1]], 2).reshape(-1, 4, Z.shape[-1]); por = lambda z: q(np.broadcast_to(np.asarray(z, float).reshape(-1, 1) if np.ndim(z) == 1 else z, (a, b))[..., None].astype(float))[..., 0]; s.caras(q(G), q(N), q(U), m, por(flex), None if ao is None else por(ao))
    # ---- oclusion por volumen
    def ocluir(s, vol=None, paso=.5, k=.30, piso=.22, suelo=.5, gama=1.0):
        """Luz de cielo que llega a cada vertice atravesando la densidad de hojas. suelo: cuanto cuentan las direcciones de abajo."""
        vol = vol or s.vol; P = np.concatenate([f[0].reshape(-1, 3) for f in s.F]); a = np.ones(len(P))
        if vol:
            c = np.concatenate([v[0] for v in vol]); w = np.concatenate([v[1] for v in vol]); lo = c.min(0) - 2 * paso; di = np.ceil((c.max(0) + 2 * paso - lo) / paso).astype(int) + 1; rho = np.zeros(di); np.add.at(rho, tuple(((c - lo) / paso + .5).astype(int).T), w / paso ** 3); rho = ndi.gaussian_filter(rho, .8, mode="constant")
            n = 26; z = 1 - 2 * (np.arange(n) + .5) / n; ph = np.arange(n) * 2.399963; D = np.stack([np.sqrt(1 - z * z) * np.cos(ph), np.sqrt(1 - z * z) * np.sin(ph), z], 1); W = np.where(z > 0, .35 + .65 * z, suelo * .35); W /= W.sum(); L = np.linalg.norm(di * paso); m = max(4, int(min(L, 14) / (paso * 1.1))); a = np.zeros(len(P))
            for d, ww in zip(D, W):
                T = np.zeros(len(P))
                for j in range(m): T += ndi.map_coordinates(rho, ((P + d * (j + .6) * paso * 1.1 - lo) / paso).T, order=1, mode="constant")
                a += ww * np.exp(-k * T * paso * 1.1)
        a = piso + (1 - piso) * np.clip(a, 0, 1) ** gama; i = 0
        for j, f in enumerate(s.F):
            n = f[0].shape[0] * f[0].shape[1]; v = a[i:i + n].reshape(f[0].shape[:2]); i += n; s.F[j] = (*f[:5], v if f[5] is None else f[5] * v)
    def objeto(s, nombre):
        d = {c: [f for f in s.F if f[0].shape[1] == c] for c in (4, 3)}; nq, nt = (sum(len(f[0]) for f in d[c]) for c in (4, 3)); J = lambda i, c: np.concatenate([f[i].reshape(-1, c) for k in (4, 3) for f in d[k]]).astype(np.float32); P, N, U = J(0, 3), J(1, 3), J(2, 2); K = np.concatenate([np.full(len(f[0]), f[3]) for k in (4, 3) for f in d[k]]).astype(np.int32); nl, nf = len(P), nq + nt; P = np.round(P, 3); N = _uu(np.round(_uu(N) * 48) / 48).astype(np.float32)
        me = bpy.data.meshes.new(nombre); me.vertices.add(nl); me.vertices.foreach_set("co", P.ravel()); me.loops.add(nl); me.loops.foreach_set("vertex_index", np.arange(nl, dtype=np.int32)); me.polygons.add(nf); me.polygons.foreach_set("loop_start", np.concatenate([np.arange(nq) * 4, nq * 4 + np.arange(nt) * 3]).astype(np.int32))
        for m in s.mats: me.materials.append(mat_hoja(m))
        me.polygons.foreach_set("material_index", K); me.polygons.foreach_set("use_smooth", np.ones(nf, bool)); me.update(calc_edges=True); me.uv_layers.new(name="UV").data.foreach_set("uv", U.ravel()); me.attributes.new("zona", "FLOAT", "POINT").data.foreach_set("value", np.clip(J(4, 1), 0, 1).ravel()); me.attributes.new("borde", "FLOAT", "CORNER").data.foreach_set("value", np.zeros(nl, np.float32))
        A = np.concatenate([(np.ones(f[0].shape[:2]) if f[5] is None else f[5]).ravel() for k in (4, 3) for f in d[k]]).astype(np.float32); me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER").data.foreach_set("color", np.repeat(np.clip(A, 0, 1)[:, None], 4, 1).ravel()); me.normals_split_custom_set(N); o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o); return o

def mat_hoja(n):
    """Material de la biblioteca con el recorte enlazado (para verlo igual en Blender)."""
    nuevo = n not in B._mats; m = B.mat(n)
    if nuevo and "recorte" in B._defs()["materiales"][n].get("marcas", []):
        nt = m.node_tree; b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); im = [q for q in nt.nodes if q.type == "TEX_IMAGE" and q.image and q.image.filepath.endswith("_m.jpg")]
        if im: sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(im[0].outputs["Color"], sp.inputs["Color"]); g = nt.nodes.new("ShaderNodeMath"); g.operation = "GREATER_THAN"; g.inputs[1].default_value = .5; nt.links.new(sp.outputs["Blue"], g.inputs[0]); nt.links.new(g.outputs[0], b.inputs["Alpha"])
    return m

class Vegetal:
    """Una planta del paquete: f(q, g) devuelve la Planta del nivel q; las copas comparten el volumen de hojas del nivel 0."""
    def __init__(s, nombre, f, sem=1, tronco=None, **ocl): s.n, s.f, s.sem, s.tronco, s.ocl = nombre, f, sem, tronco, ocl
    def niveles(s):
        L = []; vol = None
        for q in range(4):
            p = Planta(q, s.sem); s.f(p); vol = vol or p.vol; p.ocluir(vol, **s.ocl); L.append(p)
        return L
    def pieza(s):
        t = time.time(); L = s.niveles(); O = [p.objeto(s.n if i == 0 else f"{s.n}_lod{i}") for i, p in enumerate(L)]
        for o in O[1:]: o.hide_viewport = o.hide_render = True
        P = np.concatenate([f[0].reshape(-1, 3) for f in L[0].F]); print(f"  {s.n}: {'/'.join(str(p.tris()) for p in L)} tris, {P.min(0).round(2).tolist()} .. {P.max(0).round(2).tolist()}, {time.time() - t:.1f}s", flush=True)
        r = s.tronco; return Pieza(s.n, [O[0]], [], [] if r is None else None, cajas=[] if r is None else [((-r[0], -r[0], -.1), (r[0], r[0], r[1]))], ao=0, extra={}, lod_obj=O[1:])

# ================================================================= esqueletos de arbol
def colonizar(g, semillas, A, paso, muere, vueltas=90, terco=.35, ruido=.22, tropismo=(0, 0, 0)):
    """Crecimiento hacia puntos de atraccion. semillas: lista de polilineas unidas al nodo 0 del tronco. Devuelve nodos y padres."""
    N, Pa = [], []
    for pts, padre in semillas:
        for i, p in enumerate(pts): N.append(np.asarray(p, float)); Pa.append(len(N) - 2 if i else padre)
    D = [np.zeros(3) if Pa[i] < 0 else _u(N[i] - N[Pa[i]]) for i in range(len(N))]; A = np.asarray(A, float); tr = np.asarray(tropismo, float)
    for _ in range(vueltas):
        if len(A) == 0: break
        T = cKDTree(np.array(N)); d, i = T.query(A); viv = d > muere; A, d, i = A[viv], d[viv], i[viv]
        if len(A) == 0: break
        nuevo = 0
        for k in np.unique(i):
            q = A[i == k]; v = _u(_uu(q - N[k]).mean(0) + D[k] * terco + g.normal(size=3) * ruido + tr); p = N[k] + v * paso
            if min(np.linalg.norm(p - N[j]) for j in (k, *[c for c in range(max(0, len(N) - 40), len(N))])) < paso * .45: continue
            N.append(p); Pa.append(int(k)); D.append(v); nuevo += 1
        if not nuevo: break
    return np.array(N), np.array(Pa)
def radios(N, Pa, rp, e=2.35):
    """Radio por nodo: la suma de los hijos (regla de Leonardo). Devuelve radio y cantidad de hijos."""
    n = len(N); r = np.zeros(n); h = np.bincount(Pa[Pa >= 0], minlength=n)
    for i in range(n - 1, -1, -1):
        r[i] = r[i] ** (1 / e) if h[i] else rp
        if Pa[i] >= 0: r[Pa[i]] += r[i] ** e
    return r, h
def cadenas(N, Pa, r):
    """Parte el arbol en ramas continuas: cada nodo sigue por su hijo mas grueso."""
    H = [[] for _ in N]
    for i, p in enumerate(Pa):
        if p >= 0: H[p].append(i)
    C_ = []; pila = [i for i, p in enumerate(Pa) if p < 0]; pila = [(i, None) for i in pila]
    while pila:
        i, p = pila.pop(); c = [p, i] if p is not None else [i]
        while H[c[-1]]: h = sorted(H[c[-1]], key=lambda j: -r[j]); pila += [(j, c[-1]) for j in h[1:]]; c.append(h[0])
        C_.append(c)
    return C_
def simplificar(P, R, tol):
    """Douglas-Peucker sobre la polilinea, con mas tolerancia donde la rama es gruesa."""
    k = np.zeros(len(P), bool); k[[0, -1]] = True; pila = [(0, len(P) - 1)]
    while pila:
        a, b = pila.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; l = max(np.linalg.norm(d), 1e-9); q = P[a + 1:b] - P[a]; t = np.clip(q @ d / l ** 2, 0, 1); e = np.linalg.norm(q - t[:, None] * d, axis=1); i = int(e.argmax())
        if e[i] > tol: k[a + 1 + i] = True; pila += [(a, a + 1 + i), (a + 1 + i, b)]
    return k
def madera(p, N, Pa, r, m, rmin, tol, lados, tam=1.0, H=10.0, tope=None):
    for c in cadenas(N, Pa, r):
        R = r[c].copy(); P = N[c]
        if len(c) > 1 and Pa[c[1]] == c[0] and r[c[0]] > r[c[1]] * 1.25: R[0] = min(R[0] * .7, R[1] * 1.35)   # una rama que nace de otra gruesa
        ok = R >= rmin
        if ok.sum() < 2: continue
        n = int(np.nonzero(ok)[0].max()) + 1; P, R = P[:n], R[:n]; k = simplificar(P, R, tol); P, R = P[k], R[k]; g = R.max(); nl = lados[0] if g > .16 else lados[1] if g > .06 else lados[2]; f = lambda z: float(np.clip((np.linalg.norm(z[:2]) + max(0, z[2] - 2)) / H * .6, 0, .6)); p.tubo(P, R, m, nl, tam, (f(P[0]), f(P[-1])))
def agrupar(g, P, k, vueltas=9):
    """k-medias corto: racimos para los niveles lejanos."""
    c = P[g.choice(len(P), k, replace=False)].copy()
    for _ in range(vueltas):
        i = cKDTree(c).query(P)[1]
        for j in range(k):
            q = P[i == j]
            if len(q): c[j] = q.mean(0)
    return c, i
def copa_lejana(p, hojas, k, esc, cel, mats, cruz=1, giro=.55, plano=1.0):
    """Racimos grandes que reemplazan a las hojas del nivel 0 (hojas: centros)."""
    g = p.g; c, i = agrupar(g, hojas, k); t = np.array([math.sqrt(max(((hojas[i == j] - c[j]) ** 2).sum(1).mean(), .02)) if (i == j).any() else .3 for j in range(k)]); af = p.afuera(c)
    for z in range(cruz):
        n = _uu(af + g.normal(size=(k, 3)) * giro) if z == 0 else _uu(np.cross(af, g.normal(size=(k, 3)))); y = perp(n, UP + g.normal(size=(k, 3)) * .5); x = np.cross(y, n); e = (t * esc * g.uniform(.88, 1.14, k))[:, None]; s = g.random(k)
        for mi, (m, a, b) in enumerate(mats):
            w = (s >= a) & (s < b)
            if w.any(): p.tarjetas(c[w], x[w] * e[w], y[w] * e[w] * plano, cel, m, .85, .2, (.6, .8), giros=plano == 1.0, medio=True)

def relleno(p, ce, R, k, esc, cel, m, ao=.62):
    """Hojarasca oscura adentro de la copa, para los niveles lejanos: vista desde arriba no se transparenta el suelo."""
    i = np.arange(k) + .5; z = 1 - 1.15 * i / k; a = i * 2.399963; h = np.sqrt(np.clip(1 - z * z, 0, 1)); d = np.stack([np.cos(a) * h, np.sin(a) * h, z], 1); c = ce + d * np.asarray(R); n = _uu(d * .6 + UP * .7 + p.g.normal(size=(k, 3)) * .2); x = _uu(np.cross(UP + p.g.normal(size=(k, 3)) * .4, n)); e = esc * p.g.uniform(.85, 1.15, k)[:, None]; p.tarjetas(c, x * e, np.cross(n, x) * e, cel, m, .9, .2, (.4, .5), vol=False, giros=True, medio=True, ao=ao)

# ================================================================= roble de Virginia
def roble(H, W, sem, tr=1.7, limbos=5, musgo=70, incl=(0, 0), r0=.40):
    """Copa ancha y baja sobre ramas gruesas que serpentean casi horizontales. H alto, W ancho de copa."""
    HR = ("hojas_roble", "hojas_roble_claro")
    def f(p):
        g = p.g; q = p.q; gs = np.random.default_rng(sem); a = W / 2; z0 = tr + .75; ce = np.array((incl[0], incl[1], z0 + (H - z0) * .36)); p.centro = ce - (0, 0, 1.0); p.radio = np.array((a, a * .92, (H - z0) * .66))
        # puntos de atraccion: cascara de la copa con lobulos, abierta por abajo
        A = []; lob = _uu(gs.normal(size=(9, 3)) * (1, 1, .6));
        while len(A) < 620:
            v = _u(gs.normal(size=3) * (1, 1, .9)); z = 1 + .16 * float((np.clip(lob @ v, 0, 1) ** 8).max()) - .08; ra = gs.uniform(.50, 1.0) ** .5 * z; e = v * ra * np.array((a, a * .92, (H - ce[2]) if v[2] > 0 else ce[2] - z0 + .5));
            if v[2] < 0 and np.hypot(*e[:2]) < a * .38: continue
            A.append(ce + e)
        # tronco corto y limbos
        T = [(0, 0, -.15), (.03, .02, .45), (.02 + incl[0] * .1, .05 + incl[1] * .1, 1.05), (.05 + incl[0] * .2, .02 + incl[1] * .2, tr)]; S = [(T, -1)]; az = gs.random() * TAU
        for i in range(limbos):
            an = az + i * TAU / limbos + gs.normal() * .25; L = gs.uniform(.30, .44) * a; el = gs.uniform(.25, .85) if i else 1.25; pt = []; b = np.array(T[-1], float); d = np.array((math.cos(an) * math.cos(el), math.sin(an) * math.cos(el), math.sin(el))); m = 7
            for j in range(m): d = _u(d + gs.normal(size=3) * (.16, .16, .13) + (0, 0, .05 if j < 3 else -.02)); b = b + d * L / m * (1.5 if i else 1.2); pt.append(b)
            S.append((pt, 3 if i % 2 else 2))
        N, Pa = colonizar(gs, S, A, .42, 1.05, 60, .45, .26); r, h = radios(N, Pa, .011); k = r0 / r[2]; r = np.maximum(r * min(1, k) if k < 1 else r * k ** np.clip(np.log(r / .011) / math.log(r[2] / .011), 0, 1), .009); r[0] = r[1] * 1.55; r[1] *= 1.16
        lad = ((10, 7, 4), (7, 5, 3), (5, 4, 3), (4, 3, 3))[q]; madera(p, N, Pa, r, "corteza2", (.012, .035, .085, .17)[q], (.035, .08, .16, .5)[q], lad, 1.0, H)
        if q == 0:   # raices que asoman
            for i in range(7): an = i * TAU / 7 + gs.random() * .5; c, s_ = math.cos(an), math.sin(an); l = gs.uniform(.7, 1.3); p.tubo([(c * r[1] * .6, s_ * r[1] * .6, .34), (c * (r[1] + .16), s_ * (r[1] + .16), .10), (c * (r[1] + l * .6), s_ * (r[1] + l * .6), .015), (c * (r[1] + l), s_ * (r[1] + l), -.07)], [.13, .11, .07, .03], "corteza2", 5)
        # ramitas con hojas en todo lo fino
        d = np.array([_u(N[i] - N[Pa[i]]) if Pa[i] >= 0 else UP for i in range(len(N))]); fin = np.nonzero((r < .034) & (N[:, 2] > z0 - .5))[0]; w = np.where(h[fin] == 0, 3.0, 1.0); n = int(210 * a * (H - z0) / 28); gg = np.random.default_rng(sem + 1); n = min(2900, int(n * 2.9)); ix = fin[gg.choice(len(fin), n, p=w / w.sum())]; O = N[ix] - d[ix] * .1 + gg.normal(size=(n, 3)) * (.20, .20, .15); af = p.afuera(O); Y = _uu(d[ix] * .55 + af * .55 + gg.normal(size=(n, 3)) * .55 + (0, 0, .12)); es = gg.uniform(.78, 1.22, n)[:, None]
        ho = O + Y * es * .45; p.vol.append((ho, es[:, 0] ** 2))
        if q == 0:
            nr = _uu(af * .9 + UP * .25 + gg.normal(size=(n, 3)) * .75); X = np.cross(Y, perp(Y, nr)); t = gg.random(n); c = np.where(t[:, None] < .5, celda("hojas_roble", "rama"), np.where(t[:, None] < .8, celda("hojas_roble", "rama2"), celda("hojas_roble", "copa"))); cl = gg.random(n) + np.clip((ho[:, 2] - ce[2]) / H, -.2, .5) * .5
            for m, w in ((HR[0], cl < .72), (HR[1], cl >= .72)): p.tarjetas(O[w], X[w] * es[w], Y[w] * es[w], c[w], m, .72, .15, (.45, .95), vol=False)
        else: k, e = ((900, 3.7), (270, 4.4), (31, 4.7))[q - 1]; copa_lejana(p, ho, min(k, n // 2), e, celda("hojas_roble", "copa"), ((HR[0], 0, .72), (HR[1], .72, 1)), (1, 1, 2)[q - 1]); u = (40, 15, 4)[q - 1]; relleno(p, ce, (a * .56, a * .52, (H - ce[2]) * .55), u, a * (.52, .80, 1.25)[q - 1], celda("hojas_roble", "copa"), HR[0])
        # musgo colgando de las ramas de abajo
        nm = int(musgo * (1, .8, .30, 0)[q])
        if nm:
            gm = np.random.default_rng(sem + 2); c = np.nonzero((r < .16) & (r > .012) & (N[:, 2] < ce[2] + (H - ce[2]) * .35) & (N[:, 2] > 2.0))[0]; j = c[gm.choice(len(c), musgo)][:nm]; l = np.minimum(gm.uniform(.55, 1.45, nm), N[j][:, 2] - 1.3) * (1, 1.1, 1.7, 1)[q]; an = gm.random(nm) * TAU; X = np.stack([np.cos(an), np.sin(an), an * 0], 1) * (gm.uniform(.28, .5, nm) * (1, 1.1, 1.8, 1)[q])[:, None]; Y = np.stack([an * 0, an * 0, l], 1); c = np.where(gm.random(nm)[:, None] < .6, celda("hojas_roble", "musgo"), celda("hojas_roble", "musgo2")); top = N[j] - (0, 0, .01); p.tarjetas(top - Y, X, Y, c, "musgo", .5, .1, (1.0, .35), vol=False)
            if q == 0: X2 = np.stack([-np.sin(an), np.cos(an), an * 0], 1) * .34; p.tarjetas(top - Y * .92, X2, Y * .92, c, "musgo", .5, .1, (1.0, .35), vol=False)
    return f

# ================================================================= pino de Florida
def pino(H, sem, copa=.48, R=2.5, r0=.21, curva=.35, secas=7):
    """Fuste recto y pelado; copa abierta de ramas que suben en la punta, con copetes de agujas largas."""
    HP = ("hojas_pino", "hojas_pino_claro")
    def f(p):
        q = p.q; g = np.random.default_rng(sem); an0 = g.random() * TAU; k = 15; z = np.linspace(0, 1, k); ex = lambda t: np.stack([np.cos(an0) * curva * np.sin(t * 2.4) * t + .05 * np.sin(t * 9), np.sin(an0) * curva * np.sin(t * 2.4) * t + .04 * np.sin(t * 7 + 1), t * H], -1); P = ex(z); P[0][2] = -.15; r = r0 * (1 - z) ** .72 * (1 - .12 * z) + .012; r[0] *= 1.35; r[1] *= 1.02; z1 = 1 - copa; p.centro = np.array((*ex(np.array(1 - copa * .5))[:2], H * (1 - copa * .55))); p.radio = np.array((R, R, H * copa * .55))
        s = (np.arange(k), [0, 2, 5, 8, 11, 14], [0, 4, 9, 14], [0, 8, 14])[q]; p.tubo(P[s], r[s], "corteza_pino", (10, 7, 5, 3)[q], 1.0, (0, .3), punta=q == 0)
        T = []   # copetes: posicion, direccion, tamano
        n = int(H * copa / .36); az = g.random() * TAU
        for i in range(n):
            t = z1 + copa * (i + .5 + g.normal() * .25) / n * .985; u = (t - z1) / copa; m = 3 if u < .85 else 2
            for j in range(m):
                az += 2.399 + g.normal() * .4; L = R * (math.sin(math.pi * min(1, (.16 + u * .80)) ** .85) ** .8 * .95 + .10) * g.uniform(.62, 1.12); el = mezcla(-.05, .95, u) + g.normal() * .12; b = ex(np.array(min(t, .995))); d = np.array((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el))); pt = [b]; nn = 5
                for v in range(nn): d = _u(d + g.normal(size=3) * .10 + (0, 0, .02 + .13 * v / nn)); pt.append(pt[-1] + d * L / nn)
                pt = np.array(pt); rb = .013 + .021 * L / R * (1.3 - u * .5); rr = np.linspace(rb, .008, nn + 1)
                if q < 2: ss = (np.arange(nn + 1), [0, 2, 5])[q]; p.tubo(pt[ss], rr[ss], "corteza_rama", (4, 3)[q], 1.0, (.2, .7))
                elif q == 2 and L > R * .7: p.tubo(pt[[0, 5]], np.array((rb * 1.5, .012)), "corteza_rama", 3, 1.0, (.2, .7))
                T.append((pt[-1], d, 1.0)); ns = int(round(1.5 + 3.6 * L / R))
                for v in range(ns):   # ramitas laterales
                    w = .36 + .60 * (v + g.random() * .6) / ns; c = min(nn - 1, int(w * nn)); b2 = mezcla(pt[c], pt[c + 1], w * nn - c); lado = _u(np.cross(pt[c + 1] - pt[c], UP)) * (1 if v % 2 else -1); d2 = _u(_u(pt[c + 1] - pt[c]) * .8 + lado * .75 + UP * g.uniform(.1, .7) + g.normal(size=3) * .15); l2 = L * g.uniform(.14, .32); e2 = b2 + d2 * l2
                    if q == 0: p.tubo([b2, e2], [.010, .006], "corteza_rama", 3, 1.0, (.5, .8))
                    T.append((e2, _u(d2 + UP * .25), g.uniform(.82, 1.05)))
        T.append((P[-1], UP, 1.1)); O, D, E = np.array([t[0] for t in T]), np.array([t[1] for t in T]), np.array([t[2] for t in T]); n = len(T); gg = np.random.default_rng(sem + 1); t = gg.random(n); ce = O + D * .12; p.vol.append((np.repeat(ce, 3, 0) + gg.normal(size=(3 * n, 3)) * .14, np.repeat(E ** 2 * .22, 3)))
        if q <= 1:
            b = _uu(np.cross(D, gg.normal(size=(n, 3)))); nc = (3, 2)[q]; ta = (E * (.80, .92)[q])[:, None]
            for i in range(nc):
                a = i * math.pi / nc; X = b * math.cos(a) + np.cross(D, b) * math.sin(a)
                for m, w in ((HP[0], t < .68), (HP[1], t >= .68)): p.tarjetas((O - D * .30 * E[:, None])[w], (X * ta)[w], (D * ta)[w], celda("hojas_pino", "rama"), m, .62, .22, (.6, 1), vol=False)
            if q == 0: X = b; Y = np.cross(D, b); w = t < .9; p.tarjetas((O + D * .10)[w], X[w] * .78, Y[w] * .78, celda("hojas_pino", "copete"), HP[0], .55, .22, (.8, .9), vol=False, giros=True, medio=True, frente=D[w])
        else: k_, e = ((150, 3.5), (34, 3.1))[q - 2]; copa_lejana(p, np.repeat(ce, 2, 0) + gg.normal(size=(2 * n, 3)) * .16, min(k_, n), e, celda("hojas_pino", "copa"), ((HP[0], 0, .68), (HP[1], .68, 1)), (2, 2)[q - 2], .8)
        # munones y ramas secas en el fuste, pinas
        for i in range(secas):
            t = g.uniform(.22, z1 + .04); a = g.random() * TAU; l = g.uniform(.12, .9); d = _u((math.cos(a), math.sin(a), g.uniform(-.25, .45))); b = ex(np.array(t));
            if q == 0: p.tubo([b, b + d * l * .55, b + d * l + (0, 0, -.06 * l)], [.022, .014, .006], "madera_vieja", 4, 1.0, (0, .1))
            elif q == 1 and l > .5: p.tubo([b, b + d * l], [.02, .008], "madera_vieja", 3, 1.0)
        if q == 0:
            j = gg.choice(n, 16); c = O[j] - D[j] * .22 + gg.normal(size=(16, 3)) * .05; an = gg.random(16) * TAU; X = np.stack([np.cos(an), np.sin(an), an * 0], 1) * .075; p.tarjetas(c, X, np.tile((0, 0, -.115), (16, 1)), celda("hojas_pino", "pina"), "hojas_pino", .2, .1, (.7, .7), vol=False); p.tarjetas(c, np.cross(X, UP), np.tile((0, 0, -.115), (16, 1)), celda("hojas_pino", "pina"), "hojas_pino", .2, .1, (.7, .7), vol=False)
            j = gg.choice(n, 26); an = gg.random(26) * TAU; X = np.stack([np.cos(an), np.sin(an), an * 0], 1) * .36; Y = np.tile((0, 0, .52), (26, 1)); p.tarjetas(O[j] - D[j] * .28 - Y, X, Y, celda("hojas_pino", "seca"), "hojas_pino", .4, .1, (1, .5), vol=False)
    return f

# ================================================================= palmas
def _abanico(p, b, d, L, W, cel, m, nl, na, cae, pliegue, giro, flex=(.55, 1.0), blando=.45, hastula=.10):
    """Hoja en abanico: b nacimiento, d direccion de salida, cae: cuanto se dobla hacia abajo (rad), pliegue: V a lo largo del nervio."""
    u0, v0, u1, v1 = cel; lado = _u(np.cross(d, UP) if abs(d[2]) < .97 else np.array((math.cos(giro), math.sin(giro), 0))); lado = _u(lado * math.cos(giro * .35) + np.cross(d, lado) * math.sin(giro * .35)); t = np.linspace(0, 1, nl + 1); e = np.array(b, float); D = np.array(d, float); G, UV, NN = [], [], []; w = np.linspace(-1, 1, na + 1)
    for i in range(nl + 1):
        no = _u(np.cross(lado, D)); no = no if no[2] > -.2 or i else no; f = pliegue * (1 - .35 * t[i]); x = w * W / 2; cu = np.abs(w) ** 1.6 * W * .5 * (.10 + .30 * t[i]) * cae; G.append(e + lado * (x * math.cos(f))[:, None] + no * (np.abs(x) * math.sin(f))[:, None] - UP * cu[:, None]); UV.append(np.stack([mezcla(u0, u1, (w + 1) / 2), np.full(na + 1, mezcla(v0, v1, t[i]))], 1)); NN.append(np.broadcast_to(no, (na + 1, 3)))
        if i < nl: a = cae / nl * (.55 + .9 * t[i]); ho = _u(D * (1, 1, 0) + 1e-6); D = _u(D * math.cos(a) + _u(np.cross(lado, D)) * -math.sin(a) if False else D + (-UP) * a * max(.25, math.hypot(D[0], D[1])) * 1.0); e = e + D * L / nl; lado = _u(lado - D * (lado @ D))
    G = np.array(G); du = np.gradient(G, axis=0); dv = np.gradient(G, axis=1); N = _uu(np.cross(dv, du)); sg = np.sign((N * np.array(NN)).sum(-1, keepdims=True).mean()) or 1; N = N * sg
    if sg < 0: G, UV, N = G[:, ::-1], np.array(UV)[:, ::-1], N[:, ::-1]
    N = _uu(N * (1 - blando) + p.afuera(G) * blando + UP * .12); p.lamina(G, UV, m, mezcla(flex[0], flex[1], t), N); c = G.reshape(-1, 3).mean(0); p.vol.append((np.array([c, G[nl // 2, 0], G[nl // 2, -1]]), np.full(3, L * W * .28))); return G
def palmera(H, sem, r0=.17, curva=.5, n=34, secas=10, botas=0, flores=2, largo=1.55):
    """Sabal: tronco gris derecho o apenas curvo y copa redonda de hojas en abanico con el nervio recurvado."""
    HP = ("hojas_palma", "hojas_palma_clara")
    def f(p):
        q = p.q; g = np.random.default_rng(sem); an0 = g.random() * TAU; k = 13; z = np.linspace(0, 1, k); ex = lambda t: np.stack([np.cos(an0) * curva * t ** 1.7 + .05 * np.sin(t * 8), np.sin(an0) * curva * t ** 1.7 + .04 * np.sin(t * 6 + 1), t * H], -1); P = ex(z); P[0][2] = -.12; r = r0 * (1 + .05 * np.sin(z * 17 + sem) - .10 * z); r[0] *= 1.5; r[1] *= 1.10; r[-1] *= 1.12; s = (np.arange(k), [0, 1, 4, 8, 12], [0, 6, 12], [0, 12])[q]; p.centro = P[-1] + (0, 0, .15); p.radio = np.array((2.4, 2.4, 2.1)); p.tubo(P[s], r[s], "corteza_palma", (12, 8, 6, 4)[q], 1.0, (0, .22)); T = _u(P[-1] - P[-2])
        if q == 0:   # raicillas en la base y munones cruzados de hojas viejas
            for i in range(12): a = i * TAU / 12 + g.random() * .4; c, s_ = math.cos(a), math.sin(a); p.tubo([(c * r0 * 1.1, s_ * r0 * 1.1, .17), (c * r0 * 1.7, s_ * r0 * 1.7, .04), (c * r0 * 2.2, s_ * r0 * 2.2, -.05)], [.028, .024, .014], "corteza_palma", 4)
        for i in range(botas if q == 0 else botas // 3 if q == 1 else 0):   # botas: base de la hoja partida en V
            t = 1 - (i + .5) / botas * .30 if q == 0 else 1 - (i * 3 + .5) / botas * .30; a = i * 2.399963 * (1 if q == 0 else 3); b = ex(np.array(t)); c = np.array((math.cos(a), math.sin(a), 0)); l = np.array((-math.sin(a), math.cos(a), 0)); w = .055; h = g.uniform(.20, .30); e = b + c * (r0 * .9); m1, m2 = b + c * (r0 * 1.28) + UP * h * .55 - l * w * 1.5, b + c * (r0 * 1.28) + UP * h * .55 + l * w * 1.5
            for m_, sg in ((m1, -1), (m2, 1)): A = e + l * w * .1 * sg - UP * .05; B_ = e + l * w * sg; D_ = m_ + UP * h * .35 + c * .02; C_ = m_ - l * sg * w * .5; F = np.array([[A, B_, m_ + l * sg * w * .3, C_], [C_, m_ + l * sg * w * .3, D_, D_ - l * sg * .02]]); fn = _uu(np.cross(F[:, 1] - F[:, 0], F[:, 3] - F[:, 0])); fn = np.where((fn * c).sum(1, keepdims=True) < 0, -fn, fn); p.caras(F, _uu(fn * .6 + c * .5)[:, None], np.array([[(0, 0), (.05, 0), (.05, .15), (0, .15)], [(0, .15), (.05, .15), (.05, .3), (0, .3)]]), "madera_vieja", .2)
        b = P[-1]; nl, na = ((4, 4), (2, 2), (1, 2), (1, 2))[q]; j0 = (n, n, int(n * .8), 15)[q]
        for i in range(j0):
            u = (i + .5) / j0; a = i * 2.399963 + g.normal() * .15; el = math.pi / 2 * mezcla(.93, -.42, u ** .85) + g.normal() * .07; d = np.array((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))); lp = mezcla(.75, 1.35, min(1, u * 1.6)) * g.uniform(.9, 1.1); es = (1, 1, 1.06, 1.5)[q]; o = b + d * .10 + T * mezcla(.12, -.15, u); pt = [o]; dd = d
            for v in range(3): dd = _u(dd - UP * .10 * max(.2, math.cos(el))); pt.append(pt[-1] + dd * lp / 3)
            cl = HP[1] if u < .25 or g.random() < .2 else HP[0]
            if q == 0:   # peciolo de seccion triangular
                pt_ = np.array(pt); ld = _u(np.cross(dd, UP + 1e-3)); hh = _u(np.cross(ld, dd)); u0, v0, u1, v1 = celda("hojas_palma", "tallo"); w = np.array([.034, .024, .019, .014])[:, None]
                for A_, B_, nn in ((-ld, ld, hh * .8), (ld, -hh * .7, ld - hh * .4), (-hh * .7, -ld, -ld - hh * .4)): G = np.stack([pt_ + A_ * w, pt_ + B_ * w], 1); p.lamina(G, np.stack([np.stack([np.full(4, u0), np.linspace(v0, v1, 4)], 1), np.stack([np.full(4, u1), np.linspace(v0, v1, 4)], 1)], 1), "hojas_palma", np.linspace(.25, .55, 4), np.broadcast_to(_u(nn), G.shape))
            elif q < 3: x = _u(np.cross(dd, UP + 1e-3)) * .045; G = np.array([[pt[0] - x, pt[0] + x], [pt[-1] - x, pt[-1] + x]]); u0, v0, u1, v1 = celda("hojas_palma", "tallo"); p.lamina(G, [[(u0, v0), (u1, v0)], [(u0, v1), (u1, v1)]], "hojas_palma", [.25, .55], np.broadcast_to(_u(UP + d * .3), G.shape))
            L = largo * g.uniform(.88, 1.1) * es * mezcla(.86, 1.0, min(1, u * 3)); _abanico(p, pt[-1] - dd * .10, dd, L, L * 1.02, celda("hojas_palma", "sabal"), cl if g.random() > .04 + .12 * (u > .8) else "hojas_palma_seca", nl, na, mezcla(.45, 1.25, u) * g.uniform(.8, 1.2), g.uniform(.35, .62), g.normal())
        for i in range((secas, secas, secas * 2 // 3, 3)[q]):   # hojas viejas colgando contra el tronco
            a = i * 2.399963 + 1; c = np.array((math.cos(a), math.sin(a), 0)); l = g.uniform(1.25, 1.75) * (1, 1, 1.15, 1.35)[q]; to = b + c * (r0 * 1.3 + .12) + (0, 0, g.uniform(-.25, .15)); Y = UP * l - c * .28 * g.uniform(.2, 1.2); w = l * .55; X = np.array((-math.sin(a), math.cos(a), 0)) * w; p.tarjetas([to - Y], [X], [Y], celda("hojas_palma", "seca"), "hojas_palma", .55, 0, (.8, .3))
            if q < 2: p.tarjetas([to - Y * .96], [c * w * .8], [Y * .96], celda("hojas_palma", "seca"), "hojas_palma", .55, 0, (.8, .3))
        for i in range(flores if q < 2 else 0): a = i * 2.2 + 2; c = np.array((math.cos(a), math.sin(a), 0)); d = _u(c + UP * .35); o = b + c * .15; l = 1.9; X = np.array((-math.sin(a), math.cos(a), 0)) * .62; p.lamina([[o - X * .3, o + X * .3], [o + d * l * .5 - X * .5, o + d * l * .5 + X * .5], [o + d * l * .85 - UP * .30 - X * .5, o + d * l * .85 - UP * .30 + X * .5]], [[(.80, 0), (1, 0)], [(.80, .19), (1, .19)], [(.80, .38), (1, .38)]], "hojas_palma", [.4, .8, 1])
    return f
def palmito(n, sem, R=.75, alto=.55, sec=.15, brazos=1):
    """Saw palmetto: abanicos tiesos que salen de un tronco acostado."""
    def f(p):
        q = p.q; g = np.random.default_rng(sem); p.centro = np.array((0, 0, .05)); p.radio = np.array((R * 1.3, R * 1.3, alto * 1.6)); m = (n, n, n * 2 // 3, 8)[q]; an0 = g.random() * TAU; foc = [np.array((math.cos(an0 + i * TAU / brazos), math.sin(an0 + i * TAU / brazos), 0)) * (R * .55 if brazos > 1 else 0) for i in range(brazos)]
        for i, c in enumerate(foc):
            if q < 2: d = np.array((math.cos(an0 + i * 2.1 + 2.5), math.sin(an0 + i * 2.1 + 2.5), 0)); L = g.uniform(.5, .9); p.tubo([c + (0, 0, .16), c + d * .14 + (0, 0, .09), c + d * L * .6 + (0, 0, .035), c + d * L + (0, 0, -.06)], [.075, .08, .07, .05], "corteza_palma", (7, 5)[q], .7)
        for i in range(m):
            c = foc[i % brazos]; u = (i // brazos + .5) / (m / brazos); a = i * 2.399963 + g.normal() * .2; el = mezcla(1.35, .18, u ** .8) + g.normal() * .08; d = np.array((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))); lp = alto * mezcla(1.0, .85, u) * g.uniform(.75, 1.2); o = c + (0, 0, .13) + d * .05; e = o + d * lp; dd = _u(d - UP * .10); ks = g.random() < sec; m_ = "hojas_palma" if not ks else "hojas_palma_seca"; W = R * g.uniform(.86, 1.12) * (1, 1, 1.12, 1.7)[q]
            if q < 2: x = _u(np.cross(d, UP)) * .011; h = _u(np.cross(x, d)) * .009; u0, v0, u1, v1 = celda("hojas_palma", "tallo"); T = [(o - x, e - x * .6, h, 0), (o + x, e + x * .6, h, 1)]; p.lamina([[o - x, o + h, o + x], [e - x * .6, e + h * .6, e + x * .6]], [[(u0, v0), ((u0 + u1) / 2, v0), (u1, v0)], [(u0, v1), ((u0 + u1) / 2, v1), (u1, v1)]], m_, [.15, .6])
            nl, na = ((3, 4), (2, 2), (1, 2), (1, 2))[q]; u0, v0, u1, v1 = celda("hojas_palma", "palmito2" if g.random() < sec * 1.4 else "palmito"); k = .26; _abanico(p, e - dd * W * k, dd, W, W, (u0, v0, u1, v1), m_, nl, na, .30 * g.uniform(.4, 1.5), g.uniform(.15, .45), g.normal() * .8, (.5, 1.0), .35)
    return f

# ================================================================= pasto, yuyos y helecho
def _briznas(p, O, A, L, W, dobla, cel, mats, seg, flex=1.0, aire=.65):
    """Briznas de geometria: O base, A acimut hacia donde caen, L largo, W ancho, dobla: inclinacion final (rad)."""
    n = len(O); t = np.linspace(0, 1, seg + 1); ho = np.stack([np.cos(A), np.sin(A), A * 0], 1); la = np.stack([-np.sin(A), np.cos(A), A * 0], 1); th0 = dobla * .15; c = O.copy(); pts = [c]; N = []
    for i in range(seg): th = th0 + (dobla - th0) * ((i + .5) / seg) ** 1.2; d = ho * np.sin(th)[:, None] + UP * np.cos(th)[:, None]; c = c + d * (L / seg)[:, None]; pts.append(c)
    for i in range(seg + 1): th = th0 + (dobla - th0) * t[i] ** 1.2; N.append(_uu((-ho * np.cos(th)[:, None] + UP * np.sin(th)[:, None]) * (1 - aire) + UP * aire + ho * .12))
    wf = lambda x: 1 - max(0, (x - .25) / .75) ** 1.7; cel = np.asarray(cel, float); u0, v0, u1, v1 = cel.T;
    for i in range(seg):
        a, b = wf(t[i]), wf(t[i + 1]); P0, P1 = pts[i], pts[i + 1]; va, vb = mezcla(v0, v1, t[i]), mezcla(v0, v1, t[i + 1]); um = (u0 + u1) / 2; ua, ub = (u1 - u0) / 2 * .9, (u1 - u0) / 2 * .9; aoa, aob = .42 + .58 * suave(0, .55, t[i]), .42 + .58 * suave(0, .55, t[i + 1]); fa, fb = flex * t[i] ** 1.6, flex * t[i + 1] ** 1.6; wa, wb = la * (W * a / 2)[:, None], la * (W * b / 2)[:, None]
        for m in np.unique(mats):
            k = np.asarray(mats) == m; s_ = lambda *z: np.stack([q_[k] for q_ in z], 1); U = lambda x, y: np.stack([x, y], 1)
            if i < seg - 1: p.caras(s_(P0 - wa, P0 + wa, P1 + wb, P1 - wb), s_(N[i], N[i], N[i + 1], N[i + 1]), s_(U(um - ua, va), U(um + ua, va), U(um + ub, vb), U(um - ub, vb)), m, [fa, fa, fb, fb], [aoa, aoa, aob, aob])
            else: p.caras(s_(P0 - wa, P0 + wa, P1), s_(N[i], N[i], N[i + 1]), s_(U(um - ua, va), U(um + ua, va), U(um, vb)), m, [fa, fa, fb], [aoa, aoa, aob])
def _mata_tarjetas(p, n, h, w, cel, m, radio=.0, dz=-.02):
    """n tarjetas de mata paradas en cruz (lejos)."""
    g = p.g; a = np.arange(n) * math.pi / n + g.random() * 3; c = np.stack([np.cos(a), np.sin(a), a * 0], 1); O = np.stack([-np.sin(a), np.cos(a), a * 0], 1) * radio * np.where(np.arange(n) % 2, 1, -1)[:, None] + (0, 0, dz); P = np.stack([O - c * w / 2, O + c * w / 2, O + c * w / 2 + (0, 0, h), O - c * w / 2 + (0, 0, h)], 1); u0, v0, u1, v1 = cel; U = np.tile([[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], (n, 1, 1)); p.caras(P, _uu(UP + np.stack([-np.sin(a), np.cos(a), a * 0], 1)[:, None] * .15), U, m, [0, 0, .8, .8], [.45, .45, 1, 1])
def pasto(tipo, sem):
    H, n, W, ab, ra, tiras = {"a": (.25, 46, .0085, 1.05, .10, (0, 1, 2, 1, 0, 3)), "b": (.44, 44, .0095, 1.0, .09, (0, 1, 3, 4, 2, 8, 5)), "c": (.38, 52, .0062, .95, .07, (5, 6, 7, 6, 4, 5, 3)), "d": (.20, 26, .0085, 1.2, .13, (0, 1, 2, 3))}[tipo]
    def f(p):
        q = p.q; g = np.random.default_rng(sem); seca = tipo == "c"; lej = celda("pasto_matas", "mata_seca" if seca else "mata"); ml = "pasto_hoja" if tipo != "b" else "pasto_hoja_claro"
        if q >= 2: _mata_tarjetas(p, (3, 2)[q - 2], H * 1.22, H * 1.5, lej, ml, .03); return
        k = (n, n // 2)[q]; O = np.concatenate([g.normal(size=(n, 2)) * ra * .5, np.full((n, 1), -.02)], 1)[:k]; A = np.arctan2(O[:, 1], O[:, 0]) + g.normal(size=k) * .7; L = H * g.uniform(.55, 1.12, n)[:k] * 1.12; dob = ab * g.uniform(.35, 1.25, n)[:k]; ti = np.array([celda("pasto_matas", f"hoja{tiras[i % len(tiras)]}") for i in range(k)]); mt = np.where(g.random(n)[:k] < .7, "pasto_hoja", "pasto_hoja_claro"); _briznas(p, O, A, L, W * g.uniform(.75, 1.3, n)[:k] * (1, 1.7)[q], dob, ti, mt, (3, 2)[q])
        if tipo in "bc":   # espigas
            for i in range((4, 3)[q]): a = g.random() * TAU; x = np.array((math.cos(a), math.sin(a), 0)); h = H * g.uniform(1.15, 1.45); o = np.array((*g.normal(size=2) * .03, -.02)); ti_ = x * h * g.uniform(.05, .22) + UP * h; w = np.array((-math.sin(a), math.cos(a), 0)) * h * .11; u0, v0, u1, v1 = celda("pasto_matas", "espiga"); G = [[o - w, o + w], [o + ti_ * .5 - w - x * .01, o + ti_ * .5 + w - x * .01], [o + ti_ - w, o + ti_ + w]]; vm = (v0 + v1) / 2; p.lamina(G, [[(u0, v0), (u1, v0)], [(u0, vm), (u1, vm)], [(u0, v1), (u1, v1)]], "pasto_hoja", [0, .5, 1], np.broadcast_to(_u(UP + x * .2), (3, 2, 3)), [.5, .9, 1])
        if tipo in "ad":   # sombreritos de agua, yuyos de hoja ancha y flores
            for i in range({"a": (3, 1), "d": (9, 5)}[tipo][q]):
                o = np.array((*g.normal(size=2) * ra * .8, 0)); h = g.uniform(.05, .13); r = g.uniform(.022, .040); nn = _u((*g.normal(size=2) * .25, 1)); x = _u(np.cross(nn, (0, 1, 0))) * r; y = np.cross(nn, x); c = o + UP * h; u0, v0, u1, v1 = celda("pasto_matas", "redonda"); p.caras([[c - x - y, c + x - y, c + x + y, c - x + y]], nn, [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], "pasto_hoja", .5, .95)
        if tipo == "d":
            for i in range((7, 4)[q]): a = i * 2.4 + g.random(); el = g.uniform(.35, 1.1); x = np.array((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))); o = np.array((*g.normal(size=2) * .035, -.01)); h = H * g.uniform(.8, 1.5); w = _u(np.cross(x, UP)) * h * .16; no = _u(np.cross(w, x)); no = no * np.sign(no[2]); u0, v0, u1, v1 = celda("pasto_matas", "yuyo"); m = o + x * h * .5; e = o + x * h - UP * h * .10; p.lamina([[o - w, o + w], [m - w, m + w], [e - w, e + w]], [[(u0, v0), (u1, v0)], [(u0, .75), (u1, .75)], [(u0, v1), (u1, v1)]], "pasto_hoja", [0, .5, 1], np.broadcast_to(_u(no + UP * .6), (3, 2, 3)), [.5, .85, 1])
            for i in range((6, 4)[q]): o = np.array((*g.normal(size=2) * ra * .9, 0)); h = H * g.uniform(.8, 1.35); c = o + UP * h + np.array((*g.normal(size=2) * .02, 0)); nn = _u((*g.normal(size=2) * .35, 1)); r = .016 if i % 3 else .013; x = _u(np.cross(nn, (0, 1, 0))) * r; y = np.cross(nn, x); u0, v0, u1, v1 = celda("pasto_matas", "flor" if i % 3 else "flor2"); p.caras([[c - x - y, c + x - y, c + x + y, c - x + y]], nn, [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], "pasto_hoja", .9, 1.0); z = celda("pasto_matas", "hoja0"); w = np.array((.0016, 0, 0)); p.caras([[o - w, o + w, c]], UP, [[(z[0], z[1]), (z[2], z[1]), (z[0], z[3])]], "pasto_hoja", [0, 0, .9], [.5, .5, 1])
    return f
def cesped(sem, alto=.080, seco=.10):
    """Manchon de cesped de unos 75 cm: briznas cortas y tupidas que tapan casi todo el piso. Se pone uno cada medio metro (src/sim/dispersion.cpp)."""
    def f(p):
        q = p.q; g = np.random.default_rng(sem); n = 420; k = (n, 210, 88, 30)[q]; an = g.random(n) * TAU; r = .375 * np.sqrt(g.random(n)) * (1 + .16 * np.sin(3 * an + sem) + .10 * np.sin(5 * an + 2 * sem)); O = np.stack([r * np.cos(an), r * np.sin(an), np.full(n, -.012)], 1)[:k]; A = (g.random(n) * TAU)[:k]
        L = (alto * g.uniform(.50, 1.30, n) * (1.08 - .5 * r))[:k] * (1, 1.04, 1.12, 1.20)[q]; dob = g.uniform(.20, 1.35, n)[:k]; W = (.0060 * g.uniform(.70, 1.35, n))[:k] * (1, 1.45, 2.5, 5.0)[q]; s = g.random(n)[:k]; ti = np.array([celda("pasto_matas", f"hoja{(6 if s[i] < seco * .5 else 5) if s[i] < seco else (0, 1, 2, 1, 3, 0)[i % 6]}") for i in range(k)]); mt = np.where(g.random(n)[:k] < .66, "pasto_hoja", "pasto_hoja_claro"); _briznas(p, O, A, L, W, dob, ti, mt, (2, 1, 1, 1)[q], aire=.72)
        for i in range((9, 4, 0, 0)[q]):   # trebol y yuyitos entre el pasto
            o = np.array((*g.normal(size=2) * .16, 0)); h = alto * g.uniform(.45, .95); rr = g.uniform(.009, .017); nn = _u((*g.normal(size=2) * .25, 1)); x = _u(np.cross(nn, (0, 1, 0))) * rr; y = np.cross(nn, x); c = o + UP * h; u0, v0, u1, v1 = celda("pasto_matas", "redonda"); p.caras([[c - x - y, c + x - y, c + x + y, c - x + y]], nn, [[(u0, v0), (u1, v0), (u1, v1), (u0, v1)]], "pasto_hoja", .5, .95)
    return f
def mantillo(sem, ramas=4, pinas=1):
    """Lo que hay tirado en un metro de piso de bosque: agujas y hojas secas acostadas, ramitas y alguna pina. Queda apoyado: nada pasa de unos 10 cm."""
    def f(p):
        q = p.q; g = np.random.default_rng(sem); U = lambda x, y: np.stack([x, y], 1); cel = lambda ids: np.array([celda("pasto_matas", f"hoja{i}") for i in ids]).T
        def lugar(n): r, a = .54 * np.sqrt(g.random(n)), g.random(n) * TAU; return np.stack([r * np.cos(a), r * np.sin(a)], 1)
        def ejes(A, e): return np.stack([np.cos(A) * np.cos(e), np.sin(A) * np.cos(e), np.sin(e)], 1), np.stack([-np.sin(A), np.cos(A), A * 0], 1)
        n = 190; k = (n, 84, 34, 12)[q]; C0, A, L, W, e, h = lugar(n)[:k], (g.random(n) * TAU)[:k], g.uniform(.07, .20, n)[:k] * (1, 1.1, 1.3, 1.7)[q], (.0030 * g.uniform(.7, 1.6, n))[:k] * (1, 1.8, 4, 11)[q], np.clip(g.normal(size=n) * .10, -.04, .45)[:k], (g.random(n) ** 2 * .022 + .002)[:k]   # agujas
        d, la = ejes(A, e); O = np.concatenate([C0, (h + np.abs(np.sin(e)) * L / 2)[:, None]], 1); a, b = O - d * (L / 2)[:, None], O + d * (L / 2)[:, None]; w = la * (W / 2)[:, None]; u0, v0, u1, v1 = cel(5 + i % 4 for i in range(k)); vm = v0 + (v1 - v0) * .6; no = np.cross(d, la); p.caras(np.stack([a - w, a + w, b + w * .5, b - w * .5], 1), _uu(no * np.sign(no[:, 2:]) + UP * .5)[:, None], np.stack([U(u0, v0), U(u1, v0), U(u1, vm), U(u0, vm)], 1), "pasto_hoja", 0, .8)
        n = 46; k = (n, 24, 10, 0)[q]
        if k:   # hojas anchas dobladas por el nervio
            C0, A, L, r2, e, lad, h, fo = lugar(n)[:k], (g.random(n) * TAU)[:k], g.uniform(.050, .105, n)[:k] * (1, 1.12, 1.5, 1)[q], g.uniform(.17, .25, n)[:k], (g.normal(size=n) * .20)[:k], (g.normal(size=n) * .32)[:k], (g.random(n) ** 1.6 * .028 + .008)[:k], g.uniform(.05, .22, n)[:k]
            d, la = ejes(A, e); no = np.cross(d, la); no *= np.sign(no[:, 2:]); s_ = la * np.cos(lad)[:, None] + no * np.sin(lad)[:, None]; nn = _uu(np.cross(d, s_)); nn *= np.sign(nn[:, 2:]); W = L * r2; z = h + np.abs(np.sin(e)) * L / 2 + np.abs(np.sin(lad)) * W; O = np.concatenate([C0, z[:, None]], 1); ba, pu = O - d * (L / 2)[:, None], O + d * (L / 2)[:, None] + nn * (L * .06)[:, None]; al = nn * (W * fo * 2.2)[:, None]; iz, de = O - s_ * W[:, None] + al - d * (L * .06)[:, None], O + s_ * W[:, None] + al - d * (L * .06)[:, None]
            u0, v0, u1, v1 = cel((8, 6, 5, 7, 8)[i % 5] for i in range(k)); um, vm = (u0 + u1) / 2, (v0 + v1) / 2; f1, f2 = _uu(nn + s_ * (fo * 1.6)[:, None]), _uu(nn - s_ * (fo * 1.6)[:, None]); tr = np.stack([ba, iz, pu], 1), np.stack([ba, pu, de], 1); p.caras(tr[0], f1[:, None], np.stack([U(um, v0), U(u0, vm), U(um, v1)], 1), "pasto_hoja", 0, .9); p.caras(tr[1], f2[:, None], np.stack([U(um, v0), U(um, v1), U(u1, vm)], 1), "pasto_hoja", 0, .9)
        for i in range((ramas, ramas, ramas // 2, 0)[q]):   # ramitas caidas
            c = np.array((*lugar(1)[0] * .7, .012)); a = g.random() * TAU; l = g.uniform(.22, .62); r = g.uniform(.004, .010) * (1, 1.1, 1.6)[q]; m = (4, 3, 2)[q]; t = np.linspace(-.5, .5, m); x = np.array((math.cos(a), math.sin(a), 0)); y = np.array((-math.sin(a), math.cos(a), 0)); cu = g.normal() * .16; P = c + x * (t * l)[:, None] + y * (cu * l * (t * t - .12))[:, None] + UP * (g.uniform(0, .05) * (t + .5))[:, None]; p.tubo(P, np.linspace(r, r * .45, m), "corteza_rama", (4, 3, 3)[q], 1.0, (0, 0), ao=.8)
            if q == 0: b = P[2]; e_ = b + x * l * .22 + y * l * g.choice((-1, 1)) * .18 + UP * .02; p.tubo([b, (b + e_) / 2 + UP * .006, e_], [r * .55, r * .45, r * .25], "corteza_rama", 3, 1.0, (0, 0), ao=.8)
        for i in range((pinas, pinas, 0, 0)[q]):
            c = np.array((*lugar(1)[0] * .6, .026)); a = g.random() * TAU; x = np.array((math.cos(a), math.sin(a), .12)); t = np.array((0, .12, .35, .65, .9, 1.)) if q == 0 else np.array((0, .3, .75, 1.)); p.tubo(c + x * (t * .085)[:, None], (np.array((.004, .020, .026, .021, .011, .003)) if q == 0 else np.array((.005, .025, .018, .003))), "corteza_pino", (7, 5)[q], 1.0, (0, 0), ao=.75)
    return f
def helecho(sem, n=36, L=.74):
    def f(p):
        q = p.q; g = np.random.default_rng(sem); p.centro = np.array((0, 0, -.1)); p.radio = np.array((L, L, L * .8)); m = (n, 22, 12, 7)[q]; seg = (5, 3, 2, 2)[q]
        for i in range(m):
            u = (i + .5) / m; a = i * 2.399963 + g.normal() * .15; el = mezcla(1.40, .42, u ** .9) + g.normal() * .10; l = L * g.uniform(.75, 1.1) * mezcla(.72, 1.0, min(1, u * 2)); d = np.array((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))); la = np.array((-math.sin(a), math.cos(a), 0)); c = np.array((math.cos(a) * .03, math.sin(a) * .03, -.02)); w = l * .150 * (1, 1.35, 1.9, 2.4)[q]; G, U, F = [], [], []; u0, v0, u1, v1 = celda("hojas_arbusto", "helecho2" if u > .80 or g.random() < .1 else "helecho"); t = np.linspace(0, 1, seg + 1); na = 3 if q < 2 else 2; ww = np.linspace(-1, 1, na)
            for j in range(seg + 1): no = _u(np.cross(la, d)); no = no * (1 if no[2] > 0 or el > 1.2 and j == 0 else 1); G.append(c + la * (ww * w)[:, None] + no * (np.abs(ww) * w * .28)[:, None]); U.append(np.stack([mezcla(u0, u1, (ww + 1) / 2), np.full(na, mezcla(v0, v1, t[j]))], 1)); d = _u(d - UP * (.55 + .8 * t[j]) * (1.7 / seg) * (.4 + .6 * math.cos(el))); c = c + d * l / seg
            G = np.array(G); du, dv = np.gradient(G, axis=0), np.gradient(G, axis=1); N = _uu(np.cross(dv, du)); sg = -1 if N[..., 2].mean() < 0 else 1; G, U, N = (G, np.array(U), N) if sg > 0 else (G[:, ::-1], np.array(U)[:, ::-1], -N[:, ::-1]); p.lamina(G, U, "hojas_arbusto", t ** 1.3, _uu(N * .6 + UP * .5), (.45 + .55 * suave(0, .5, t))[:, None]); p.vol.append((G[seg // 2:seg // 2 + 1, na // 2], np.array([l * w])))
    return f

# ================================================================= arbustos
def arbusto(tipo, sem):
    """a: mirto de cera (2,5 m, varios tallos); b: mata baja y cerrada; c: hoja ancha con flores."""
    H, R, tallos, n, esc, cel, seco = {"a": (2.55, 1.10, 9, 500, .44, "mirto", .12), "b": (1.0, .66, 8, 420, .27, "rama2", .2), "c": (1.6, .92, 8, 380, .36, "ancha", .06)}[tipo]; CA = "hojas_roble" if tipo == "b" else "hojas_arbusto"; MA = (CA, CA + "_claro")   # b: encina enana del matorral costero
    def f(p):
        q = p.q; g = np.random.default_rng(sem); ce = np.array((0, 0, H * .52)); p.centro = ce - (0, 0, H * .25); p.radio = np.array((R, R, H * .62)); O, D = [], []
        for i in range(tallos):
            a = i * TAU / tallos + g.normal() * .3; el = g.uniform(.85, 1.35); d = np.array((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))); pt = [np.array((math.cos(a) * .06, math.sin(a) * .06, -.08))]; L = H * g.uniform(.75, .98); k = 6
            for j in range(k): d = _u(d + g.normal(size=3) * .13 + (0, 0, .03)); pt.append(pt[-1] + d * L / k)
            pt = np.array(pt); rr = np.linspace(.020 * H / 1.6 + .006, .006, k + 1)
            if q < 2: s = (np.arange(k + 1), [0, 3, 6])[q]; p.tubo(pt[s], rr[s] * (1, 1.2)[q], "corteza2", (4, 3)[q], 1.0, (0, .5))
            m = n // tallos
            for j in range(m):   # ramitas repartidas por el tallo, con mas hojas hacia afuera
                t = g.uniform(.16 if tipo == "b" else .26, 1.0) ** .8; c = min(k - 1, int(t * k)); b = mezcla(pt[c], pt[c + 1], t * k - c); v = _u(g.normal(size=3) * (1, 1, .55) + (0, 0, .35) + _u((b - ce) * (1, 1, .5)) * .8); l = R * g.uniform(.05, .55) * (1.1 - .5 * t); e = b + v * l; O.append(e); D.append(v)
                if q == 0 and l > R * .3 and j % 3 == 0: p.tubo([b, e], [.006, .003], "corteza2", 3, 1.0, (.3, .7))
        O, D = np.array(O), np.array(D); O[:, 2] = np.maximum(O[:, 2], .06 * H); N_ = len(O); gg = np.random.default_rng(sem + 1); es = esc * gg.uniform(.75, 1.2, N_)[:, None]; ho = O + D * es * .4; p.vol.append((ho, es[:, 0] ** 2)); t = gg.random(N_)
        if q < 2:
            w0 = np.ones(N_, bool) if q == 0 else np.arange(N_) % 2 == 0; Y = _uu(D + UP * .25 + gg.normal(size=(N_, 3)) * .25); af = p.afuera(O); X = np.cross(Y, perp(Y, _uu(af + gg.normal(size=(N_, 3)) * .8))); e = es * (1, 1.42)[q]
            for m, w in ((MA[0], t < .7), (MA[1], t >= .7)): w = w & w0; p.tarjetas(O[w], X[w] * e[w], Y[w] * e[w], celda(CA, cel), m, .68, .18, (.45, 1.0), vol=False, giros=cel == "bola", pliegue=.16 if q == 0 else 0)
        else: k, e = ((46, 3.7), (11, 3.9))[q - 2]; copa_lejana(p, ho, k, e, celda(CA, "copa" if tipo == "b" else "bola"), ((MA[0], 0, .7), (MA[1], .7, 1)), (1, 2)[q - 2])
        if tipo == "c" and q < 3:   # flores rojas y rosadas
            m = (18, 14, 9)[q]; j = gg.choice(N_, 18)[:m]; af = p.afuera(ho[j]); c = ho[j] + af * .20; nn = _uu(af + gg.normal(size=(m, 3)) * .4 + UP * .2); x = _uu(np.cross(nn, gg.normal(size=(m, 3)))) * (.085, .10, .16)[q]; p.tarjetas(c, x, np.cross(nn, x), celda("pasto_matas", "flor2"), "flor_roja", .3, .2, (.9, .9), vol=False, medio=True)
    return f

# ================================================================= rocas
def _icos(n):
    """Icoesfera: vertices y triangulos (20 * 4^n)."""
    t = (1 + 5 ** .5) / 2; V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]; F = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]); V = _uu(np.array(V, float))
    for _ in range(n):
        E = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1); e, i = np.unique(E, axis=0, return_inverse=True); i = i.reshape(-1); m = len(V) + i.reshape(3, -1).T; V = np.concatenate([V, _uu(V[e[:, 0]] + V[e[:, 1]])]); a, b, c = F.T; x, y, z = m.T; F = np.concatenate([np.stack(k, 1) for k in ((a, x, z), (x, b, y), (z, y, c), (x, y, z))])
    return V, F
class Ruido:
    """Ruido de valor suave en 3D sobre una grilla que repite; fbm(P, octavas)."""
    def __init__(s, sem, n=32): s.n = n; s.g = np.random.default_rng(sem).uniform(-1, 1, (n, n, n))
    def __call__(s, P):
        i = np.floor(P).astype(int); f = P - i; f = f * f * f * (f * (f * 6 - 15) + 10); r = 0
        for c in range(8): o = np.array([(c >> k) & 1 for k in range(3)]); w = np.where(o, f, 1 - f).prod(1); j = (i + o) % s.n; r = r + w * s.g[j[:, 0], j[:, 1], j[:, 2]]
        return r
    def fbm(s, P, k=4, gan=.5, lac=2.03): return sum(gan ** i * s(P * lac ** i + i * 7.3) for i in range(k))
class Piedra:
    """Forma: distancia al centro como minimo suave de planos de fractura, mas ruido; escala por eje, corte plano y capas."""
    def __init__(s, sem, tam, planos=16, dur=22, rug=.05, redondo=.0, capas=0.0, corte=None, lajas=0, ap=(0, 0, 0)): g = np.random.default_rng(sem); s.tam = np.array(tam, float); s.N = _uu(g.normal(size=(planos, 3)) * (1, 1, .85)); s.D = g.uniform(.72, 1.0, planos); s.dur, s.rug, s.red, s.cap, s.corte, s.g, s.r = dur, rug, redondo, capas, corte, g, Ruido(sem + 9); s.off = g.uniform(0, 20, 3)
    def __call__(s, V):
        c = np.clip(V @ s.N.T, 1e-3, None) / s.D; r = 1 / (c ** s.dur).sum(1) ** (1 / s.dur); r = np.minimum(r, 1.6); r = r * (1 - s.red) + s.red; r = r * (1 + s.rug * 1.8 * s.r.fbm(V * 1.7 + s.off, 3) + s.rug * .7 * s.r.fbm(V * 6.5 + s.off, 3, .55)); P = V * r[:, None]
        if s.cap: z = P[:, 2] * 7 + s.r.fbm(V * 1.2 + 3, 2) * .7; e = (z % 1); k = np.clip((e - .5) * 7, -.5, .5) + .5; P[:, :2] *= (1 + s.cap * (k - .5) * (.6 + .4 * np.sin(np.floor(z) * 2.7)))[:, None]
        if s.corte is not None: n, d, b = s.corte; n = _u(n); h = P @ n - d; P = P - np.where(h > 0, h * b, 0)[:, None] * n
        return P * s.tam
def roca(partes, mat_, tris=1380, tam_uv=1.0, sem=1, hundir=.10, sub=5, angulo=38):
    """partes: lista de (Piedra, posicion, giro (x, y, z)). Une las piezas finas, las decima por nivel y hornea la oclusion."""
    def f(n):
        O = []
        for k, (pi, pos, gi) in enumerate(partes): V, F = _icos(sub if len(partes) < 3 else 4); P = pi(V); o = B.obj(f"{n}_{k}", P.tolist(), [tuple(x) for x in F.tolist()], mat_, suave=0); o.data.transform(Matrix.Translation(pos) @ Euler(gi).to_matrix().to_4x4()); O.append(o)
        return B.unir(O, n)
    f.tris, f.mat, f.uv, f.hundir, f.angulo = tris, mat_, tam_uv, hundir, angulo; return f
class Roca:
    def __init__(s, nombre, f, ao=.5, ver=True): s.n, s.f, s.ao = nombre, f, ao
    def pieza(s):
        t = time.time(); b = s.f(s.n); z = np.array([v.co.z for v in b.data.vertices]); P0 = np.array([v.co[:] for v in b.data.vertices]); h = P0[:, 2].max() - P0[:, 2].min(); b.data.transform(Matrix.Translation((0, 0, -P0[:, 2].min() - h * s.f.hundir))); nt = len(b.data.polygons); O = []
        for i, k in enumerate((s.f.tris, s.f.tris // 4, s.f.tris // 14, max(20, s.f.tris // 60))):
            o = B.copia(b); m = o.modifiers.new("d", "DECIMATE"); m.ratio = min(1, k / nt); m.use_collapse_triangulate = True; B.aplicar(o); o.name = s.n if i == 0 else f"{s.n}_lod{i}"; me = o.data
            # se descartan las caras enterradas
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[c for c in bm.faces if max(v.co.z for v in c.verts) < -.03 - h * s.f.hundir * .25], context="FACES"); bm.to_mesh(me); bm.free()
            me.update(); pl = Planta(i, 0); pl.caras(*esquinas(me, s.f.uv, s.f.angulo), s.f.mat); q = pl.objeto(o.name + "_"); n_ = o.name; B.quitar(o); q.name = n_; O.append(q)
        B.quitar(b)
        for i, o in enumerate(O): C.oclusion(o, s.ao, 48 if i == 0 else 24, 0.0)
        for o in O[1:]: o.hide_viewport = o.hide_render = True
        P = np.array([v.co[:] for v in O[0].data.vertices]); lo, hi = P.min(0), P.max(0); c, d = (lo + hi) / 2, (hi - lo) / 2; print(f"  {s.n}: {'/'.join(str(len(o.data.polygons)) for o in O)} tris, {lo.round(2).tolist()} .. {hi.round(2).tolist()}, {time.time() - t:.1f}s", flush=True)
        cj = [((c[0] - d[0] * .78, c[1] - d[1] * .78, -.1), (c[0] + d[0] * .78, c[1] + d[1] * .78, hi[2] * .86))]; return Pieza(s.n, [O[0]], [], None, cajas=cj, ao=0, extra={}, lod_obj=O[1:])
def esquinas(me, tam, ang):
    """Triangulos sueltos de una malla: posiciones, normales (promedio de las caras vecinas que se apartan menos de ang) y uv en
    metros proyectadas por el eje dominante de cada cara."""
    n = len(me.polygons); N, A, P, vi = np.empty(n * 3, np.float32), np.empty(n, np.float32), np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loops), np.int32); me.polygons.foreach_get("normal", N); me.polygons.foreach_get("area", A); me.vertices.foreach_get("co", P); me.loops.foreach_get("vertex_index", vi); N, P = N.reshape(-1, 3).astype(float), P.reshape(-1, 3).astype(float)
    fi = np.repeat(np.arange(n), 3); o = np.argsort(vi, kind="stable"); ini = np.concatenate([[0], np.nonzero(np.diff(vi[o]))[0] + 1, [len(o)]]); S = np.zeros((len(vi), 3)); co = math.cos(ang * RAD)
    for a, b in zip(ini[:-1], ini[1:]): l = o[a:b]; f = fi[l]; M = N[f] @ N[f].T > co; S[l] = (M * A[f][None]) @ N[f]
    a = np.abs(N).argmax(1); sg = np.repeat(np.sign(N[np.arange(n), a]), 3); a = np.repeat(a, 3)[:, None]; q = P[vi]; U = np.where(a == 0, np.stack([q[:, 1] * sg, q[:, 2]], 1), np.where(a == 1, np.stack([-q[:, 0] * sg, q[:, 2]], 1), np.stack([q[:, 0] * sg, q[:, 1]], 1)))
    return q.reshape(-1, 3, 3), _uu(S).reshape(-1, 3, 3), U.reshape(-1, 3, 2)

def _suelta(g, k, r, tam, **kw):
    """Racimo de k piedras repartidas en un radio r."""
    L = []
    for i in range(k): a = i * 2.4 + g.random(); d = r * math.sqrt((i + .3) / k) if i else 0; e = tam * (1 if i == 0 else g.uniform(.28, .75)); L.append((Piedra(int(g.integers(9999)), (e * g.uniform(.8, 1.15), e * g.uniform(.7, 1.0), e * g.uniform(.55, .8)), **kw), (math.cos(a) * d, math.sin(a) * d, e * .30), tuple(g.uniform(-.4, .4, 2)) + (g.random() * 6.28,)))
    return L
def _losa(sem, tam, z, giro=(0, 0, 0), pos=(0, 0), **kw): return (Piedra(sem, tam, **{**dict(planos=13, dur=30, rug=.035), **kw}), (*pos, z), giro)
G_ = np.random.default_rng
ROCAS = [
    Roca("roca_tierra_a", roca([(Piedra(11, (.85, .68, .62), 15, 14, .07, .25), (0, 0, .45), (.1, .05, .3))], "roca", 1400, 1.0, hundir=.27), .6),
    Roca("roca_tierra_b", roca([_losa(12, (1.05, .78, .26), .2, (.12, -.06, .5), rug=.06, capas=.05), _losa(13, (.55, .42, .2), .12, (-.1, .1, 2.0), (.95, .45), rug=.06)], "roca", 1300, 1.0, hundir=.16), .5),
    Roca("roca_tierra_c", roca(_suelta(G_(14), 6, .62, .30, planos=14, dur=12, rug=.06, redondo=.3), "roca", 1200, .8, hundir=.20), .3),
    Roca("roca_luna_a", roca([(Piedra(21, (.74, .62, .60), 15, 26, .05), (0, 0, .42), (.2, -.15, .4))], "roca_luna", 1400, 1.0, hundir=.24), .6),
    Roca("roca_luna_b", roca([(Piedra(22, (.95, .80, .50), 14, 9, .06, .45), (0, 0, .30), (.05, .08, 1.0))], "roca_luna", 1300, 1.0, hundir=.22), .6),
    Roca("roca_luna_c", roca([(Piedra(23, (.80, .74, .82), 17, 26, .05, corte=((1, .15, .1), .10, .97)), (-.10, 0, .56), (.05, -.10, .2)), (Piedra(24, (.62, .70, .66), 17, 26, .05, corte=((-1, .1, -.05), .08, .97)), (.62, .05, .30), (-.1, .32, .1))], "roca_luna", 1480, 1.0, hundir=.30), .7),
    Roca("roca_luna_d", roca(_suelta(G_(25), 8, .75, .26, planos=14, dur=20, rug=.06), "roca_luna", 1400, .8, hundir=.20), .3),
    Roca("roca_marte_a", roca([(Piedra(31, (.72, .60, .50), 14, 24, .07), (0, 0, .34), (.15, .1, .4))], "roca_marte", 1400, 1.0, hundir=.22), .6),
    Roca("roca_marte_b", roca([(Piedra(32, (.80, .50, .36), 9, 34, .025), (0, 0, .24), (.05, -.08, .7))], "roca_marte", 1100, 1.0, hundir=.20), .5),
    Roca("roca_marte_c", roca([_losa(33, (1.15, .85, .30), .16, (.10, .05, .2), capas=.12, rug=.05), _losa(34, (.8, .62, .16), .42, (.16, .02, .9), (-.18, .10), capas=.08), _losa(35, (.42, .32, .10), .10, (-.3, .2, 1.8), (1.05, -.5))], "roca_marte", 1480, 1.2), .6),
    Roca("roca_marte_d", roca(_suelta(G_(36), 9, .80, .24, planos=13, dur=22, rug=.07), "roca_marte", 1400, .8, hundir=.20), .3),
    Roca("roca_venus_a", roca([_losa(41, (1.45, 1.05, .15), .10, (.03, -.02, .3), dur=36), _losa(42, (.75, .60, .12), .09, (-.02, .04, 1.1), (1.70, .35), dur=36), _losa(43, (.55, .72, .11), .08, (.03, .03, 2.2), (-.35, -1.40), dur=36)], "roca_venus", 1400, 1.6, hundir=.2, angulo=30), .4),
    Roca("roca_venus_b", roca([_losa(44, (1.10, .85, .15), .10, (.02, .03, .1), dur=36), _losa(45, (.90, .66, .13), .33, (.20, -.05, .8), (.22, -.12), dur=36), _losa(46, (.50, .42, .09), .13, (-.35, .15, 1.9), (-1.05, .55), dur=36)], "roca_venus", 1450, 1.6, angulo=30), .5),
    Roca("roca_venus_c", roca([_losa(50 + i, (float(e) * a, float(e) * b, .045 + .03 * c), .05, (float(rx), float(ry), float(i)), (math.cos(i * 2.4) * .85 * math.sqrt(i / 9), math.sin(i * 2.4) * .85 * math.sqrt(i / 9)), dur=30, rug=.05) for i, (e, a, b, c, rx, ry) in enumerate(zip(G_(47).uniform(.18, .42, 9), G_(48).uniform(.8, 1.3, 9), G_(49).uniform(.6, 1.0, 9), G_(50).random(9), G_(51).normal(0, .12, 9), G_(52).normal(0, .12, 9)))], "roca_venus", 1400, 1.2, hundir=.18, angulo=30), .25),
    Roca("roca_mercurio_a", roca([(Piedra(61, (.78, .66, .58), 13, 28, .06), (0, 0, .40), (.1, .2, .9))], "roca_mercurio", 1400, 1.0, hundir=.30), .6),
    Roca("roca_mercurio_b", roca([(Piedra(62, (.90, .60, .74), 16, 24, .05, corte=((.9, .3, .2), .16, .96)), (-.18, 0, .50), (0, -.14, .3)), (Piedra(63, (.46, .60, .50), 14, 24, .05, corte=((-1, 0, .1), .10, .96)), (.70, -.06, .22), (.1, .5, .2)), (Piedra(64, (.22, .18, .14), 12, 24, .06), (.55, .85, .08), (0, .2, 1))], "roca_mercurio", 1480, 1.0, hundir=.26), .7),
    Roca("roca_mercurio_c", roca(_suelta(G_(65), 8, .72, .27, planos=13, dur=24, rug=.06), "roca_mercurio", 1400, .8, hundir=.20), .3),
]

# ================================================================= tronco caido
class Tronco:
    n = "tronco"
    def niveles(s):
        L = []; R = Ruido(77)
        for q in range(4):
            p = Planta(q, 5); g = np.random.default_rng(5); k = (15, 8, 4, 3)[q]; n = (16, 10, 7, 5)[q]; t = np.linspace(0, 1, k); l = 3.7; P = np.stack([(t - .5) * l, .10 * np.sin(t * 3.2), .13 + .04 * np.cos(t * 5) - .04 * t], 1); r = np.interp(t, [0, .08, .5, 1], [.27, .235, .21, .165]); bs = lambda a, i: 1 + .13 * float(R(np.array([[math.cos(a) * 1.3 + 5, math.sin(a) * 1.3 + 5, t[i] * 7]]))[0]) + .05 * float(R(np.array([[math.cos(a) * 4 + 9, math.sin(a) * 4 + 9, t[i] * 22]]))[0]); p.tubo(P, r, "corteza2", n, 1.0, (0, 0), base=bs)
            for e, sg in ((0, -1), (k - 1, 1)):   # puntas partidas: corona de astillas y madera podrida hundida
                an = np.arange(n + 1) * TAU / n; d = _u(P[e] - P[1 if e == 0 else k - 2]); u = _u(np.cross(d, UP)); w = np.cross(d, u); ri = np.array([r[e] * bs(a, e) for a in an[:-1]] + [r[e] * bs(an[0], e)]); c = P[e]; bo = c + (u * np.cos(an)[:, None] + w * np.sin(an)[:, None]) * ri[:, None] * .97; ast = np.array([g.uniform(-.02, .13) for _ in an]); ast[-1] = ast[0]; pu = bo * 1 + d * ast[:, None] - (bo - c) * .12; ho = c - d * .06 + (bo - c) * .45
                for A, B_, m in ((bo, pu, "corteza2"), (pu, ho, "madera_vieja")): F = np.stack([A[:-1], A[1:], B_[1:], B_[:-1]], 1); fn = _uu(np.cross(F[:, 2] - F[:, 0], F[:, 3] - F[:, 1])); s2 = np.sign((fn * (d if m != "corteza2" else (A[:-1] - c))).sum(1, keepdims=True)); p.caras(F, (fn * np.where(s2 == 0, 1, s2))[:, None], np.stack([F[..., 1] + F[..., 0] * .3, F[..., 2]], -1), m, 0, .8)
                F = np.stack([ho[:-1], ho[1:], np.broadcast_to(c - d * .10, ho[1:].shape)], 1); p.caras(F, d, np.stack([F[..., 1], F[..., 2]], -1), "madera_vieja", 0, [.5, .5, .3])
            for i in range((5, 3, 0, 0)[q]): z = (.18, .42, .60, .78, .9)[i]; b = np.array([np.interp(z, t, P[:, c]) for c in range(3)]); a = (.7, 2.2, 1.3, 2.7, .4)[i]; d = _u((g.normal() * .3 + .3, math.cos(a), abs(math.sin(a)))); ll = (.26, .10, .46, .07, .16)[i]; e = b + d * (.18 + ll) + np.array((.05, 0, .02)) * (1 if i % 2 else -1) * ll * 2; rr = (.052, .046, .058, .04, .036)[i]; p.tubo([b + d * .10, b + d * (.18 + ll * .5), e], [rr * 1.15, rr, rr * .84], "corteza2", (7, 4)[q], 1.0); m = (7, 4)[q]; an = np.arange(m + 1) * TAU / m; u = _u(np.cross(d, (1, .2, .1))); w = np.cross(d, u); bo = e + (u * np.cos(an)[:, None] + w * np.sin(an)[:, None]) * rr * .84; ti = np.array([g.uniform(.0, .075) for _ in an]); ti[-1] = ti[0]; pu = bo + d * ti[:, None] - (bo - e) * .25; F = np.stack([bo[:-1], bo[1:], pu[1:], pu[:-1]], 1); p.caras(F, _uu(np.repeat((bo - e)[:-1, None], 4, 1)), F[..., [0, 2]], "madera_vieja", 0, .8); F = np.stack([pu[:-1], pu[1:], np.broadcast_to(e + d * .01, pu[1:].shape)], 1); p.caras(F, d, F[..., [0, 1]], "madera_vieja", 0, [.8, .8, .5])
            if q < 2:   # hongos de repisa, helechito y pasto al pie
                for i in range((9, 5)[q]): z = .28 + .055 * i; b = np.array([np.interp(z, t, P[:, c]) for c in range(3)]); a = .55 + .35 * math.sin(i * 2.7); d = np.array((0, -math.cos(a), math.sin(a))); c = b + d * .195; rr = g.uniform(.035, .075); th = np.linspace(-1.45, 1.45, 6 if q == 0 else 4); bo = c + np.stack([np.sin(th) * rr, -np.cos(th) * rr, np.zeros_like(th)], 1) + (0, .01, 0); F = np.stack([np.broadcast_to(c + (0, .03, .010), bo[1:].shape), bo[:-1], bo[1:]], 1); p.caras(F, _u((0, -.35, 1)), F[..., :2] * 2, "estuco", 0, .9); p.caras(F[:, ::-1] - (0, 0, .012), _u((0, -.3, -1)), F[..., :2] * 2, "carton", 0, .5)
            m = (16, 8, 0, 0)[q]
            if m: x = g.uniform(-1.8, 1.8, m); O = np.stack([x, np.where(np.arange(m) % 2, .24, -.24) + g.normal(size=m) * .05, np.full(m, -.03)], 1); _briznas(p, O, g.random(m) * TAU, g.uniform(.16, .34, m), np.full(m, .009), g.uniform(.4, 1.2, m), np.array([celda("pasto_matas", f"hoja{(5, 1, 3, 6)[i % 4]}") for i in range(m)]), np.full(m, "pasto_hoja"), 2)
            L.append(p)
        return L
    def pieza(s):
        L = s.niveles(); O = [p.objeto(s.n if i == 0 else f"{s.n}_lod{i}") for i, p in enumerate(L)]; print(f"  {s.n}: {'/'.join(str(p.tris()) for p in L)} tris", flush=True)
        for i, (o, p) in enumerate(zip(O, L)):   # oclusion por rayos (contra el piso) multiplicada por la propia
            pr = np.empty(len(o.data.loops) * 4, np.float32); o.data.color_attributes["AO"].data.foreach_get("color", pr); C.oclusion(o, .5, 48 if i == 0 else 24, 0.0); a = np.empty_like(pr); ca = o.data.color_attributes["AO"]; ca.data.foreach_get("color", a); ca.data.foreach_set("color", a * pr)
        for o in O[1:]: o.hide_viewport = o.hide_render = True
        return Pieza(s.n, [O[0]], [], None, cajas=[((-1.85, -.22, -.1), (1.85, .26, .40))], ao=0, extra={}, lod_obj=O[1:])

PLANTAS = [Vegetal(f"pasto_{t}", pasto(t, 100 + i), 100 + i, piso=.9) for i, t in enumerate("abcd")] + [
    Vegetal("helecho", helecho(110), 110, paso=.15, k=.8, piso=.35),
    Vegetal("arbusto_a", arbusto("a", 120), 120, (.12, 1.0), paso=.25, k=.42), Vegetal("arbusto_b", arbusto("b", 121), 121, paso=.16, k=.42), Vegetal("arbusto_c", arbusto("c", 122), 122, paso=.2, k=.42),
    Vegetal("palmera_a", palmera(6.4, 130, .165, .35, 32, 9, 0, 2), 130, (.17, 6), paso=.35, k=.42), Vegetal("palmera_b", palmera(8.6, 131, .155, 1.1, 30, 6, 48, 0), 131, (.16, 8), paso=.35, k=.42), Vegetal("palmera_c", palmera(4.4, 132, .185, .12, 38, 16, 84, 3, 1.65), 132, (.19, 4), paso=.35, k=.42),
    Vegetal("palmito_a", palmito(19, 140, .72, .52, .10), 140, paso=.2, k=.6, piso=.3), Vegetal("palmito_b", palmito(34, 141, .80, .66, .22, 3), 141, paso=.22, k=.6, piso=.3),
    Vegetal("pino_a", pino(15.2, 150, .46, 2.6, .20, .30), 150, (.2, 8), paso=.45, k=.8), Vegetal("pino_b", pino(17.6, 151, .40, 2.9, .235, .55, 9), 151, (.23, 9), paso=.45, k=.8), Vegetal("pino_c", pino(12.2, 152, .58, 2.2, .155, .22, 5), 152, (.16, 6), paso=.45, k=.8),
    Vegetal("roble_a", roble(9.6, 15.5, 160, 1.7, 5, 80), 160, (.42, 2.2), paso=.6, k=.42), Vegetal("roble_b", roble(8.2, 13.0, 161, 1.5, 4, 40, (.5, .2), .34), 161, (.36, 2.0), paso=.55, k=.42), Vegetal("roble_c", roble(11.8, 18.5, 162, 2.1, 6, 120, (-.4, .3), .50), 162, (.52, 2.4), paso=.7, k=.40)]
TODO = PLANTAS + [Tronco()] + ROCAS
CESPED = [Vegetal(f"cesped_{t}", cesped(170 + i, h, s), 170 + i, piso=.9) for i, (t, h, s) in enumerate((("a", .080, .08), ("b", .066, .16), ("c", .096, .12)))] + [Vegetal(f"mantillo_{t}", mantillo(180 + i, r, k), 180 + i, piso=.9) for i, (t, r, k) in enumerate((("a", 3, 1), ("b", 6, 0)))]   # van en un paquete aparte: python3 vegetacion.py cesped

if __name__ == "__main__":
    a = sys.argv[1:]; D = {m.n: m for m in TODO + CESPED}; limpiar(); t0 = time.time(); os.makedirs(C.TMP, exist_ok=True)
    if a and a[0] == "tris":
        for n in a[1:] or [m.n for m in PLANTAS]: print(n, [p.tris() for p in D[n].niveles()])
    elif a and a[0] == "solo": exportar("../../" + os.path.relpath(os.path.join(os.environ.get("PRUEBA", C.TMP), "vegetacion_prueba"), B.RAIZ), [D[n].pieza() for n in a[1:]])
    elif a and a[0] == "cesped": exportar("cesped", [m.pieza() for m in CESPED], blend="cesped")
    else: exportar("vegetacion", [m.pieza() for m in TODO], blend="vegetacion")
    print(f"total {time.time() - t0:.0f}s")

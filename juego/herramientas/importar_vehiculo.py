#!/usr/bin/env python3
"""Convierte un auto (o avion) ajeno en .glb a un paquete del juego, segun una receta. Ver VEHICULOS.md.
Uso: importar_vehiculo.py modelo.glb receta.json salida.imp [-v]        (despues: revisar_modelos.py salida.imp)
La receta (herramientas/recetas/<id>.json) dice como se llaman las cosas en ese modelo:
  malla       nombre de la malla del cuerpo (auto_<id>)
  ejes        filas de la matriz que lleva los ejes del modelo a los del juego (+X derecha, +Y adelante, +Z arriba); escala, corre: factor y metros que se suman despues
  materiales  {material del modelo: material del juego}; el que falta corta el programa
  partes      {parte: {nodos: [...], quita: [materiales], centro | bisagra: [x, y, z], eje: [x, y, z], mueve: [x, y, z]}}; la parte "" es el cuerpo; mueve: metros que se corre la parte entera, en ejes del juego (subir el volante). Los puntos y ejes van en los ejes del MODELO
  sueltas     [{parte, de: parte, mat: [...], caja: [[..], [..]], centro, eje}] (en ejes del juego; parte "-" descarta): cascaras del cuerpo que se apartan en una pieza propia. caja, en ejes del juego: entra la cascara cuyo centro cae adentro
  luces       [{parte, de, mat: [...], caja, como: material del juego, alza: metros}]: copia de una optica, un pelo por delante, que se dibuja cuando esa luz esta prendida
  enganches   {nombre: {p, d, s}} sueltos, en ejes del juego
  triangulos  {parte: cuantos en el nivel 0}; hoja: lado maximo de un triangulo de chapa (m), para que se pueda abollar
  textura     {material del modelo: [metros por u, metros por v]}: usa sus coordenadas de textura; el resto se proyecta
  oclusion    canal del atributo _AO del modelo que trae la luz ambiente (si no trae, se mide despues con oclusion.py); cabina: materiales de adentro, a los que les entra luz por los vidrios
Todo lo que hace es geometria: no cambia la forma mas que para sacar triangulos que no se notan (el error queda escrito al final)."""
import json, math, os, struct, sys, zlib
import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oclusion import VT
from cambiar_malla import armar
from espejos import orienta
import ctypes as ct
import meshoptimizer as mo   # pip install meshoptimizer
from meshoptimizer._loader import lib
_s = lib.meshopt_simplifyWithAttributes; _s.restype = ct.c_size_t; _s.argtypes = [ct.c_void_p, ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_float, ct.c_uint, ct.c_void_p]   # la envoltura de Python pasa mal el error
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}; TY = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

# ---------- Leer el .glb ----------
def leer_glb(f):
    """[{nodo, mat, P, N, U, A, I}] en los ejes del modelo, con todas las transformaciones aplicadas. Entiende EXT_meshopt_compression y KHR_mesh_quantization."""
    b = open(f, "rb").read(); assert b[:4] == b"glTF", "no es un .glb"; i = 12; J = B = None
    while i < len(b):
        n, t = struct.unpack("<II", b[i:i + 8]); q = b[i + 8:i + 8 + n]; i += 8 + n
        if t == 0x4E4F534A: J = json.loads(q)
        elif t == 0x004E4942: B = q
    mal = set(J.get("extensionsRequired", [])) - {"EXT_meshopt_compression", "KHR_meshopt_compression", "KHR_mesh_quantization", "KHR_materials_clearcoat", "KHR_texture_transform"}; assert not mal, f"no se leer {mal}"; ya = {}
    def vista(k):
        if k not in ya:
            v = J["bufferViews"][k]; e = v.get("extensions", {}); e = e.get("EXT_meshopt_compression") or e.get("KHR_meshopt_compression")
            if not e: ya[k] = (np.frombuffer(B, np.uint8, v["byteLength"], v.get("byteOffset", 0)), v.get("byteStride", 0))
            else:
                s = np.frombuffer(B, np.uint8, e["byteLength"], e.get("byteOffset", 0)); n, p = e["count"], e["byteStride"]
                if e["mode"] == "ATTRIBUTES":
                    a = np.ascontiguousarray(mo.decode_vertex_buffer(n, p, s)).view(np.uint8).reshape(-1)[:n * p].copy(); fi = e.get("filter", "NONE")
                    if fi != "NONE": a = filtro(a, fi, n, p)
                else: a = np.asarray((mo.decode_index_buffer if e["mode"] == "TRIANGLES" else mo.decode_index_sequence)(n, 4, s)).astype(np.uint16 if p == 2 else np.uint32).view(np.uint8)   # siempre de a 4: con 2 la biblioteca de Python los devuelve pegados
                ya[k] = (a, p)
        return ya[k]
    def acc(k, crudo=False):
        a = J["accessors"][k]; t = np.dtype(TY[a["componentType"]]); n, m = a["count"], NC[a["type"]]; s, p = vista(a["bufferView"]); o = a.get("byteOffset", 0); p = p or t.itemsize * m; assert "sparse" not in a
        q = np.lib.stride_tricks.as_strided(s[o:], (n, t.itemsize * m), (p, 1)).copy().view(t).reshape(n, m); return q if crudo else np.maximum(q.astype(np.float64) / np.iinfo(t).max, -1) if a.get("normalized") else q.astype(np.float64)
    def local(n):
        if "matrix" in n: return np.array(n["matrix"], float).reshape(4, 4).T
        x, y, z, w = n.get("rotation", [0, 0, 0, 1]); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", [1, 1, 1])); M[:3, 3] = n.get("translation", [0, 0, 0]); return M
    R = []
    def baja(k, M, padre):
        n = J["nodes"][k]; M = M @ local(n); nom = n.get("name") or padre or f"nodo{k}"
        if "mesh" in n:
            for p in J["meshes"][n["mesh"]]["primitives"]:
                if p.get("mode", 4) != 4: continue
                at = p["attributes"]; P = acc(at["POSITION"]) @ M[:3, :3].T + M[:3, 3]; I = acc(p["indices"], True).reshape(-1, 3).astype(np.int64) if "indices" in p else np.arange(len(P)).reshape(-1, 3)
                if np.linalg.det(M[:3, :3]) < 0: I = I[:, ::-1]
                N = un(acc(at["NORMAL"]) @ np.linalg.inv(M[:3, :3])) if "NORMAL" in at else None; ao = next((at[c] for c in ("_AO", "_ao") if c in at), None)
                R.append(dict(nodo=nom, mat=J["materials"][p["material"]].get("name", "") if "material" in p else "", P=P, N=N, U=acc(at["TEXCOORD_0"]) if "TEXCOORD_0" in at else None, A=acc(ao) if ao is not None else None, I=I))
        for h in n.get("children", []): baja(h, M, nom)
    for k in J["scenes"][J.get("scene", 0)]["nodes"]: baja(k, np.eye(4), None)
    return R
def filtro(a, f, n, p):
    if f == "OCTAHEDRAL":
        t = np.int8 if p == 4 else np.int16; q = a.view(t).reshape(n, 4).astype(np.float64); mx = np.iinfo(t).max; u = q[:, 2:3]; x, y = q[:, 0:1] / u, q[:, 1:2] / u; z = 1 - np.abs(x) - np.abs(y); k = np.maximum(-z, 0); v = un(np.concatenate([x - np.where(x >= 0, k, -k), y - np.where(y >= 0, k, -k), z], 1)); o = np.empty((n, 4), t); o[:, :3] = np.rint(v * mx); o[:, 3] = q[:, 3]; return o.view(np.uint8).reshape(-1)
    if f == "EXPONENTIAL": q = a.view(np.int32); return np.ldexp(((q << 8) >> 8).astype(np.float64), q >> 24).astype(np.float32).view(np.uint8)
    raise SystemExit("filtro desconocido: " + f)

# ---------- Mallas: P, N, U (metros), A, m (material de cada vertice), I ----------
def junta(L):
    o = np.cumsum([0] + [len(q["P"]) for q in L]); k = [c for c in ("P", "N", "U", "A", "m")]; return {**{c: np.concatenate([q[c] for q in L]) for c in k}, "I": np.concatenate([q["I"] + a for q, a in zip(L, o)])} if L else None
def limpia(M, I=None):
    """Saca los vertices que no se usan y las caras sin area; deja los indices en orden de cache."""
    I = M["I"] if I is None else I; p = M["P"][I]; I = I[np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) > 1e-12]; d = np.empty(I.size, np.uint32); mo.optimize_vertex_cache(d, I.reshape(-1).astype(np.uint32), vertex_count=len(M["P"])); _, pr = np.unique(d, return_index=True); o = d[np.sort(pr)]; nu = np.zeros(len(M["P"]), np.int64); nu[o] = np.arange(len(o)); return {**{c: M[c][o] for c in ("P", "N", "U", "A", "m")}, "I": nu[d].reshape(-1, 3)}
def cascaras(M):
    _, z = np.unique(np.round(M["P"] * 2e4).astype(np.int64), axis=0, return_inverse=True); T = z.reshape(-1)[M["I"]]; n = T.max() + 1; return connected_components(sparse.coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), shape=(n, n)), directed=False)[1][T[:, 0]]
def elige(M, mats, caja):
    """Que triangulos son de esos materiales y de cascaras con el centro dentro de la caja."""
    s = np.isin(M["m"][M["I"][:, 0]], mats)
    if caja is None or not s.any(): return s
    q = {**M, "I": M["I"][s]}; c = cascaras(q); X = q["P"][q["I"]]; lo = np.full((c.max() + 1, 3), 9e9); hi = -lo; np.minimum.at(lo, c, X.min(1)); np.maximum.at(hi, c, X.max(1)); ce = (lo + hi) / 2; ok = ((ce >= caja[0]) & (ce <= caja[1])).all(1); s[np.flatnonzero(s)[~ok[c]]] = False; return s
def aligera(M, n, peso=.35, err=.02):
    """Baja a unos n triangulos cuidando la forma, las normales y los bordes entre materiales. Los vertices que quedan son los del modelo: la luz no cambia."""
    if len(M["I"]) <= n: return M, 0.
    I = np.ascontiguousarray(M["I"].reshape(-1), np.uint32); d = np.empty(I.size, np.uint32); e = np.zeros(1, np.float32); P = np.ascontiguousarray(M["P"], np.float32); at = np.ascontiguousarray(np.concatenate([M["N"], M["A"][:, None]], 1), np.float32); w = np.array([peso] * 3 + [peso * .3], np.float32)
    k = _s(d.ctypes.data, I.ctypes.data, I.size, P.ctypes.data, len(P), 12, at.ctypes.data, 16, w.ctypes.data, 4, None, n * 3, err, mo.SIMPLIFY_ERROR_ABSOLUTE | mo.SIMPLIFY_PRUNE, e.ctypes.data); return limpia(M, d[:k].reshape(-1, 3).astype(np.int64)), float(e[0])
def parte_largos(M, mats, h):
    """Divide los lados de mas de h metros en la chapa, igual de los dos lados de cada borde (no quedan grietas): lo que no tiene vertices no se puede abollar."""
    for _ in range(4):
        P, I = M["P"], M["I"]; s = np.isin(M["m"][I[:, 0]], mats); _, z = np.unique(np.round(P * 2e4).astype(np.int64), axis=0, return_inverse=True); z = z.reshape(-1); E = np.stack([I, np.roll(I, -1, 1)], -1); L = np.linalg.norm(P[E[..., 0]] - P[E[..., 1]], axis=-1); K = np.sort(z[E], -1); K = K[..., 0] * (z.max() + 1) + K[..., 1]; lar = np.unique(K[(L > h) & s[:, None]]); c = np.isin(K, lar)
        if not len(lar): break
        a = np.sort(E, -1); ka = a[..., 0] * len(P) + a[..., 1]; u, iu = np.unique(ka[c], return_inverse=True); x, y = u // len(P), u % len(P); nv = len(P); R = {q: np.concatenate([M[q], (M[q][x] + M[q][y]) / 2]) for q in ("P", "U", "A")}; R["N"] = np.concatenate([M["N"], un(M["N"][x] + M["N"][y])]); R["m"] = np.concatenate([M["m"], M["m"][x]]); md = np.full(c.shape, -1); md[c] = nv + iu.reshape(-1); T = [I[~c.any(1)]]
        for j in np.flatnonzero(c.any(1)):
            v, e = list(I[j]), list(md[j]); n = sum(q >= 0 for q in e)
            if n == 3: T.append(np.array([[v[0], e[0], e[2]], [e[0], v[1], e[1]], [e[2], e[1], v[2]], [e[0], e[1], e[2]]]))
            elif n == 1: k = next(q for q in range(3) if e[q] >= 0); a_, b_, c_ = v[k], v[(k + 1) % 3], v[(k + 2) % 3]; T.append(np.array([[a_, e[k], c_], [e[k], b_, c_]]))
            else: k = next(q for q in range(3) if e[q] < 0); a_, b_, c_ = v[k], v[(k + 1) % 3], v[(k + 2) % 3]; p, q = e[(k + 1) % 3], e[(k + 2) % 3]; T.append(np.array([[a_, b_, p], [a_, p, q], [q, p, c_]]))
        M = {**R, "I": np.concatenate(T)}
    return M
def proyecta(M, lisos):
    """Coordenadas de textura en metros para lo que tiene grano y no las trae: se proyecta por el eje al que mira cada cara (los vertices de los cantos se duplican)."""
    P, I = M["P"], M["I"]; f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); e = np.abs(f).argmax(1); e = np.where(np.isin(M["m"][I[:, 0]], lisos) | ~np.isnan(M["U"][I[:, 0], 0]), 3, e); k = I * 4 + e[:, None]; u, iu = np.unique(k, return_inverse=True); v, e = u // 4, u % 4; R = {c: M[c][v].copy() for c in ("P", "N", "U", "A", "m")}
    for a, (x, y) in enumerate(((1, 2), (0, 2), (0, 1))): q = e == a; R["U"][q] = R["P"][q][:, (x, y)]
    R["U"] = np.nan_to_num(R["U"]); R["I"] = iu.reshape(-1, 3); return R
def vertices(M):
    V = np.zeros(len(M["P"]), VT); I = M["I"]; P, U = M["P"], M["U"]; d1, d2 = P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]; u1, u2 = U[I[:, 1]] - U[I[:, 0]], U[I[:, 2]] - U[I[:, 0]]; r = u1[:, 0] * u2[:, 1] - u2[:, 0] * u1[:, 1]; mal = np.abs(r) < 1e-14; r = np.where(mal, 1, r)[:, None]; w = np.linalg.norm(np.cross(d1, d2), axis=1)[:, None]
    t = np.where(mal[:, None], 0, un((d1 * u2[:, 1:] - d2 * u1[:, 1:]) / r)) * w; b = np.where(mal[:, None], 0, un((d2 * u1[:, :1] - d1 * u2[:, :1]) / r)) * w; T, B = np.zeros_like(P), np.zeros_like(P)
    for k in range(3): np.add.at(T, I[:, k], t); np.add.at(B, I[:, k], b)
    N = M["N"]; T = T - N * (T * N).sum(1, keepdims=True); ma = np.linalg.norm(T, axis=1) < 1e-9; T[ma] = np.cross(N[ma], np.where(np.abs(N[ma][:, :1]) < .9, [[1., 0, 0]], [[0, 1., 0]])); T = un(T); V["p"] = np.round(P, 5) + 0.; V["n"] = octa(N); V["t"] = octa(T); V["uv"] = np.round(U, 4) + 0.; V["c"][:, 0] = np.clip(np.rint(M["A"] * 255), 0, 255); V["m"] = M["m"]; V["f"] = ((np.cross(N, T) * B).sum(1) < 0).astype(np.uint8); return V
def octa(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-12); x, y = n[:, 0].copy(), n[:, 1].copy(); s = n[:, 2] < 0; a, b = (1 - np.abs(y)) * np.where(x >= 0, 1, -1), (1 - np.abs(x)) * np.where(y >= 0, 1, -1); x[s] = a[s]; y[s] = b[s]; return np.clip(np.rint(np.stack([x, y], 1) * 32767), -32767, 32767).astype(np.int16)
def casco(P, n=26):
    c = (P.min(0) + P.max(0)) / 2; i = np.arange(n); z = 1 - 2 * (i + .5) / n; a = i * 2.399963; r = np.sqrt(1 - z * z); D = np.concatenate([np.stack([r * np.cos(a), r * np.sin(a), z], 1), [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (.7, .7, -.1), (-.7, .7, -.1), (.7, -.7, -.1), (-.7, -.7, -.1)]]); return [[round(float(x), 4) for x in P[k]] for k in sorted(set(((P - c) @ D.T).argmax(0).tolist()))]
def giro(e):
    """Cuaternion (x, y, z, w) que lleva +Z a e."""
    e = un(np.array(e, float)); q = np.array([-e[1], e[0], 0, 1 + e[2]]) if e[2] > -.99999 else np.array([1., 0, 0, 0]); return [round(float(x), 9) for x in q / np.linalg.norm(q)]

def main():
    ar = [a for a in sys.argv[1:] if a[0] != "-"]; f, rec, sal = ar; K = json.load(open(rec)); MJ = json.load(open(os.path.join(RAIZ, "datos", "materiales.json")))["materiales"]; E = np.array(K.get("ejes", [[1, 0, 0], [0, 1, 0], [0, 0, 1]]), float); esc = K.get("escala", 1); mov = np.array(K.get("corre", [0, 0, 0]), float); assert abs(np.linalg.det(E) - 1) < 1e-6, "los ejes espejan el modelo"
    punto = lambda p: E @ np.array(p, float) * esc + mov; mats = []; S = leer_glb(f); falta = {q["mat"] for q in S} - set(K["materiales"]); assert not falta, f"faltan en la receta: {falta}"
    def mi(n):
        assert n in MJ, f"no existe el material {n}"
        if n not in mats: mats.append(n)
        return mats.index(n)
    src = []; cab = set(K.get("cabina", [])); ca = K.get("oclusion", 0); texm = K.get("textura", {})
    for j, q in enumerate(S): # todo a los ejes del juego; el material de origen se guarda como numero (los bordes entre materiales se cuidan aunque terminen iguales)
        P = q["P"] @ E.T * esc + mov; I = q["I"]; g = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]])
        if q["N"] is None: N = np.zeros_like(P); [np.add.at(N, I[:, k], g) for k in range(3)]; N = un(N)
        else: N = q["N"] @ E.T
        t = (g * N[I].sum(1)).sum(1) < 0; I = np.where(t[:, None], I[:, ::-1], I); A = np.ones(len(P)) if q["A"] is None else np.clip(q["A"][:, ca], 0, 1); A = A ** .62 if q["mat"] in cab else A; U = np.full((len(P), 2), np.nan)
        if q["mat"] in texm and q["U"] is not None: U = q["U"] * np.array(texm[q["mat"]], float)
        src.append(dict(nodo=q["nodo"], P=P, N=N, U=U, A=A, m=np.full(len(P), j), I=I))
    nm = [q["mat"] for q in S]; num = lambda L: [j for j, n in enumerate(nm) if n in L]; T = {}; cuerpo = K["malla"]; eng = []
    for n, r in K["partes"].items():
        L = [q for q in src if q["nodo"] in r["nodos"] and nm[q["m"][0]] not in r.get("quita", [])]; assert L, f"nada para la parte {n}"; T[n] = [junta(L), None]; c = r.get("bisagra", r.get("centro"))
        if c == "medio": X = T[n][0]["P"]; T[n][1] = (X.min(0) + X.max(0)) / 2
        elif c: T[n][1] = punto(c)
        if r.get("junto"): T[n][1] = T[r["junto"]][1]
        if n and not r.get("sin_enganche"): eng.append(dict(n=n, p=[round(float(x), 5) for x in T[n][1] + np.array(r.get("mueve", (0, 0, 0)), float)], **({"r": giro(E @ np.array(r["eje"], float))} if "eje" in r else {}), **({"s": r["s"]} if "s" in r else {})))
    for r in K.get("luces", []):
        M = T[r["de"]][0]; s = elige(M, num(r["mat"]), r.get("caja")); assert s.any(), f"luz vacia: {r}"; q = limpia(M, M["I"][s]); q["P"] = q["P"] + q["N"] * r.get("alza", .001); q["m"] = np.full(len(q["P"]), 100000 + mi(r["como"])); q["A"] = np.ones(len(q["P"])); q["U"] = np.zeros((len(q["P"]), 2)); a = T.setdefault(r["parte"], [None, np.zeros(3)]); a[0] = junta([x for x in (a[0], q) if x])
    for r in K.get("sueltas", []):
        M = T[r["de"]][0]; s = elige(M, num(r["mat"]), r.get("caja")); assert s.any(), f"nada para {r}"; q = limpia(M, M["I"][s]); T[r["de"]][0] = {**M, "I": M["I"][~s]}
        if r["parte"] == "-": continue # se descarta
        if r["parte"] in T: T[r["parte"]][0] = junta([T[r["parte"]][0], q]); continue
        c = np.array(r["centro"], float) if "centro" in r else (q["P"].min(0) + q["P"].max(0)) / 2; T[r["parte"]] = [q, c]; eng.append(dict(n=r["parte"], p=[round(float(x), 5) for x in c], **({"r": giro(r["eje"])} if "eje" in r else {})))
    for n, r in K.get("enganches", {}).items(): eng.append(dict(n=n, p=r["p"], **({"r": giro(r["d"])} if "d" in r else {}), **({"s": r["s"]} if "s" in r else {})))
    par, J = [], []; lis = lambda: [k for k, n in enumerate(mats) if MJ[n]["capa"] == "liso"]
    for n, (M, c) in T.items():
        ori = len(M["I"]); M = limpia(M); M, e = aligera(M, K["triangulos"].get(n, 10**9)); M = dict(M); M["m"] = np.array([k - 100000 if k >= 100000 else mi(K["materiales"][nm[k]]) for k in range(len(nm))] + [0], np.int64)[M["m"]] if (M["m"] < 100000).all() else np.where(M["m"] >= 100000, M["m"] - 100000, 0)
        if n in K.get("chapa", {}): M = parte_largos(M, [mats.index("librea_auto")], K["chapa"][n])
        if c is not None: M["P"] = M["P"] - c
        lo = []
        for k, q in enumerate(K.get("niveles", [0, .36, .11])):
            if k: L, _ = aligera(M, int(len(M["I"]) * q), .15 / k)
            else: L = M
            if k and (len(L["I"]) < 12 or len(L["I"]) > .8 * lo[-1][1].size / 3): continue
            L = proyecta(L, lis()); lo.append((vertices(L), L["I"].reshape(-1).astype(np.uint32), q))
        par += [(v, i) for v, i, _ in lo]; J.append(dict(n=cuerpo + ("__" + n if n else ""), largo=0.0, lod=[dict(v=len(v), i=len(i), e=e_) for v, i, e_ in lo], enganches=eng if n == "" else [], casco=casco(M["P"]), cajas=[], x=K["partes"].get(n, {}).get("x", {})))
        print(f"  {n or 'cuerpo':14s} {ori:7d} -> {' '.join(str(i.size // 3).rjust(6) for _, i, _ in lo)} triangulos, {len(lo[0][0]):6d} vertices, error {e * 1000:.2f} mm")
    ne = orienta(dict(materiales=mats, mallas=J), par, cuerpo, K.get("curva_espejos", 1.5)) if any(e["n"] == "ojo" for e in eng) else 0; print(f"  espejos orientados hacia el que maneja: {ne}")
    b = armar(dict(materiales=mats, mallas=J), par); open(sal, "wb").write(b); print(f"{os.path.basename(sal)}: {len(J)} mallas, {sum(i.size // 3 for (v, i), l in zip(par, [k for m in J for k in m['lod']]) if l['e'] == 0)} triangulos en el nivel 0, {len(b) / 1e6:.2f} MB; materiales: {' '.join(mats)}")
if __name__ == "__main__": main()

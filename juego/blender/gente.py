#!/usr/bin/env python3
"""Paquete "gente": los peatones de la multitud. Personas livianas (3 a 4,5 mil triangulos de cerca) con esqueleto suave: una sola malla por persona, hecha de cascaras
de ropa, piel y pelo que se mueven juntas porque el peso de cada vertice sale nada mas que de su posicion.

Las formas salen de los mismos campos de distancia que personas.py. Se modela con los brazos abiertos 38 grados (asi la manga no se pega al costado) y al terminar se
bajan a los 12 grados de la postura de reposo. Ejes: metros, +Y adelante, +X derecha de la persona, +Z arriba, origen en el piso entre los pies.
Lo que lleva cada vertice: zona = hueso A | hueso B << 4; emision (canal A) = peso de A; mascara (canal B) = region * 40 / 255; oclusion en el canal R.
Uso: gente.py                      hace lo que falte y exporta datos/modelos/gente.imp
     gente.py hacer id...          construye y guarda cada persona en la carpeta temporal (GENTE_TMP)
     gente.py exportar [id...]     junta las guardadas en el paquete
     gente.py ver id...            hojas de revision: parada, caminando y sentada
     gente.py caras id...          caras de cerca
     gente.py cerca id...          desde dos metros, en perspectiva
     gente.py lejos id...          los cuatro niveles
     gente.py tris [id...]         triangulos por nivel"""
import sys, os, math, time, tempfile, random, hashlib, json
os.environ.setdefault("HILOS", "2"); os.environ.setdefault("NUMBA_NUM_THREADS", os.environ["HILOS"]); os.environ.setdefault("VEJEZ", "0")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personas as P
import ignis_bl as B
from personas import np, bpy, bmesh, Campo, Vector, Matrix, TAU, HUESOS, LADOS, _u, _rx, _ry, _rz, _Mm, _l
TMP = os.environ.get("GENTE_TMP", os.path.join(tempfile.gettempdir(), "ignis_gente")); os.makedirs(os.path.join(TMP, "campos"), exist_ok=True)
A_MOD, A_REP = math.radians(38), math.radians(12)   # apertura de los brazos: al modelar y en reposo
CAD_, TOR_, CAB_, BRI, BRD, ANI, AND, MAI, MAD, MUI, MUD, PII, PID, PEI, PED = range(15)
PROPIO, ARRIBA, ABAJO, PELO, PIEL, ACC, EXT = range(7)   # regiones que tine el juego
PELAJE = "pelo_canoso"   # el pelo mas neutro que hay: el color lo pone el juego

def paso(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mover(C, Q=None, t=(0, 0, 0)):
    """Copia rigida de un campo: p' = Q p + t."""
    D = C.copia(); Q = np.eye(3) if Q is None else np.asarray(Q, float); t = np.asarray(t, float)
    for f in D.F: f[2:5] = Q @ f[2:5] + t; f[5:8] = Q @ f[5:8] + t; f[8:17] = (f[8:17].reshape(3, 3) @ Q.T).reshape(-1)
    return D
def union(cs, k=.0):
    U = Campo()
    for i, c in enumerate(cs): U.mas(c, "+", k if i else 0.0)
    return U
def dentro(C, m=.004): return lambda P_: -C(P_) - m   # > 0 donde un punto queda tapado por C
class Varios(Campo):
    """Union seca de varios campos (el mas cercano manda), sin limite de anidado: sirve para la silueta de los niveles lejanos."""
    def __init__(s, cs): super().__init__(); s.cs = cs
    def __call__(s, P_): P_ = np.asarray(P_, float).reshape(-1, 3); return np.min([c(P_) for c in s.cs], axis=0)
    def grad(s, P_, e=6e-4):
        P_ = np.asarray(P_, float).reshape(-1, 3); j = np.argmin([c(P_) for c in s.cs], axis=0); G = np.zeros(P_.shape)
        for i, c in enumerate(s.cs):
            if (j == i).any(): G[j == i] = c.grad(P_[j == i], e)
        return G
    def malla(s, h, lo=None, hi=None, L=1.5):
        L_ = [c.limites() for c in s.cs]; lo = np.min([a for a, _ in L_], axis=0) - 1.37 * h; n = tuple(int(x) for x in np.ceil((np.max([b for _, b in L_], axis=0) - lo) / h).astype(int) + 3); D = None
        from scipy.ndimage import gaussian_filter
        for c in s.cs: d = P._grilla(lo, n, h, *c.prog, 8, L); D = d if D is None else np.minimum(D, d)
        V, Q = P._redes(gaussian_filter(D, .9), lo, h); return np.array(V), np.array(Q, np.int64), None   # apenas suavizado: se cierran las rendijas que de lejos no se ven

# ================================================================ esqueleto, pesos y poses ================================================================
class Gente:
    """Una persona de la multitud: esqueleto en el mundo, cascaras que la forman y las mallas terminadas de sus cuatro niveles."""
    def __init__(s, id, H, hombro=.178, cadera=.090, cab=1.0, baja=0.0, tinte=None, esc=1.0, lejos=(360, 92), **rasgo):
        X = P.nueva("gente_" + id, H, hombro, cadera, cab, 1.0, rasgo, baja); s.id, s.H, s.k, s.E = id, H, X.k, X.E; J = np.zeros((15, 3)); J[0] = (0, 0, .902 * s.k)
        for i, (h, pa) in enumerate(HUESOS):
            if i: J[i] = J[pa] + np.asarray(X.E[h], float)
        s.J0 = J; s.Jm = s._abrir(A_MOD); s.J = s._abrir(A_REP); s.R = X.R; s.R["o"] = np.asarray(X.R["o"], float) + J[CAB_]; s.ojos = np.asarray(X.x["cabeza"]["ojos"], float) + J[CAB_]
        s.capas = []; s.tinte = tinte or {}; s.hombro = hombro; s.esc = esc; s.lejos = lejos; s.cintura = id[0] == "m"
    def _abrir(s, a):
        J = s.J0.copy()
        for i, (h, sg) in enumerate(LADOS):
            Q = _ry(-sg * a)
            for j in (5 + i, 7 + i): J[j] = J[3 + i] + Q @ (s.J0[j] - s.J0[3 + i])
        return J
    def brazo(s, i, C, z=0.0): return mover(C, _ry(-LADOS[i][1] * A_MOD), s.Jm[3 + i] + _ry(-LADOS[i][1] * A_MOD) @ np.array((0, 0, z)))   # del marco del brazo al mundo
    def torso(s, C): return mover(C, None, s.J[TOR_])
    def poner(s, nombre, C, h, tris, base, pinta=(), **k): s.capas.append(dict(n=nombre, C=C, h=h, tris=tris, base=base, pinta=list(pinta), **k)); return C
    def fijo(s, nombre, *niveles, clase="cuerpo", C2=None, mat2=None, **k):
        """Agrega mallas ya hechas: una lista de (V, F, normales, uv, materiales) para el nivel 0 y otra para el 1. C2 y mat2: como se ve de lejos."""
        s.capas.append(dict(n=nombre, fijo=[[q for q in L if q is not None] for L in niveles], clase=clase, C2=C2, mat2=mat2, **k))

CON_BRAZOS = ("cuerpo", "falda", "saco")
def _brazo(G, V):
    """Lado (0 izquierdo, 1 derecho) y cuanto pertenece cada punto al brazo: 0 en el torso, 1 pasado el hombro. El borde sube derecho por el hombro y baja entre la manga y el costado."""
    k = G.k; S = G.Jm[4]; ax = np.abs(V[:, 0]); d = (ax - (S[0] - .014 * k)) - np.maximum(0, S[2] - .060 * k - V[:, 2]) * math.tan(math.radians(19)); return (V[:, 0] > 0).astype(int), paso(-.040 * k, .044 * k, d) * (V[:, 2] > G.J[0][2] * .6)
def pesos(G, V, clase="cuerpo"):
    """Huesos A y B y peso de A de cada punto de la postura de modelado. clase: cuerpo, saco (el faldon sigue a medias a las piernas), pelo, tronco (sin brazos), falda, o un hueso (rigido)."""
    V = np.asarray(V, float); n = len(V); k = G.k; J = G.Jm; z = V[:, 2]; ax = np.abs(V[:, 0]); A, B_, w = np.zeros(n, int), np.zeros(n, int), np.ones(n)
    if isinstance(clase, int): return A + clase, B_ + clase, w
    def pon(q, a, b, v): A[q] = np.broadcast_to(a, (n,))[q]; B_[q] = np.broadcast_to(b, (n,))[q]; w[q] = np.broadcast_to(v, (n,))[q]
    pon(np.ones(n, bool), TOR_, CAD_, paso(J[1][2] - .055 * k, J[1][2] + .075 * k, z))   # cintura
    if clase == "pelo": pon(z > J[2][2] - .16 * k, CAB_, TOR_, paso(J[2][2] - .075 * k, J[2][2] + .075 * k, z)); return A, B_, w
    cu = paso(J[2][2] - .012 * k, J[2][2] + .080 * k, z); pon((cu > 0) & (ax < .13 * k), CAB_, TOR_, cu * (.40 if clase == "tronco" else 1))   # cuello
    if clase in CON_BRAZOS:
        i, b = _brazo(G, V); q = b > 0; pon(q, BRI + i, TOR_, b)
        S = J[3 + i]; Q = np.stack([_ry(-LADOS[j][1] * A_MOD) @ (0, 0, -1.) for j in (0, 1)])[i]; t = ((V - S) * Q).sum(1); e = b >= .999; co = paso(.285 * k - .050 * k, .285 * k + .046 * k, t); mu = paso(.535 * k - .026 * k, .535 * k + .022 * k, t)
        pon(e & (co > 0), ANI + i, BRI + i, co); pon(e & (mu > 0), MAI + i, ANI + i, mu)
    zc = J[MUD][2]; i = (V[:, 0] > 0).astype(int); lej = (z < zc + .062 * k) & (np.abs(_brazo(G, V)[1]) < .5 if clase in CON_BRAZOS else True)
    if clase != "falda":
        f = paso(zc + .060 * k, zc - .062 * k, z); x1 = np.interp(z, [zc - .115 * k, zc - .080 * k, zc + .02 * k], [.001, .018 * k, .062 * k]); g = paso(0, 1, ax / x1) * (np.interp(V[:, 1], [-.09 * k, .07 * k], [.45, .85]) if clase == "saco" else 1); pon(lej, MUI + i, CAD_, f * g)
        zr = J[PID][2]; ro = paso(zr + .062 * k, zr - .056 * k, z); pon(lej & (ro > 0), PII + i, MUI + i, ro); zt = J[PED][2]; to = paso(zt + .030 * k, zt - .026 * k, z); pon(lej & (to > 0), PEI + i, PII + i, to)
    else:   # falda: de costado sigue a su muslo, en el medio promedia los dos y arriba se queda con la cadera
        f = paso(zc + .062 * k, zc - .070 * k, z); g = paso(0, .088 * k, ax); pon(lej, MUI + i, CAD_, f * g); pon(lej & (z < zc - .070 * k), MUI + i, MUD - i, .5 + .5 * g)
        zr = J[PID][2]; ro = paso(zr + .07 * k, zr - .09 * k, z) * .80; pon(lej & (ro > 0) & (g >= .999), PII + i, MUI + i, ro); pon(lej & (z < zr - .01 * k) & (g < .999), PII + i, PID - i, .5 + .5 * g)
    return A, B_, w
def bajar(G, V, clase="cuerpo"):
    """De la postura de modelado (brazos a 38 grados) a la de reposo (12 grados)."""
    V = np.asarray(V, float)
    if clase not in CON_BRAZOS and not (isinstance(clase, int) and clase in (3, 4, 5, 6, 7, 8)): return V.copy()
    if isinstance(clase, int): i = np.full(len(V), (clase - 3) % 2); b = np.ones(len(V))
    else: i, b = _brazo(G, V)
    a = b * (A_MOD - A_REP) * np.where(i == 1, 1, -1); S = G.Jm[3 + i]; D = V - S; c, s = np.cos(a), np.sin(a); return np.stack([D[:, 0] * c + D[:, 2] * s, D[:, 1], -D[:, 0] * s + D[:, 2] * c], 1) + S
def bajar_normales(G, V, N, clase, e=8e-4):
    u = _u(np.cross(N, np.where(np.abs(N[:, 2:]) < .9, (0, 0, 1.), (1., 0, 0)))); v = np.cross(N, u); f = lambda q: bajar(G, q, clase); return _u(np.cross(f(V + u * e) - f(V - u * e), f(V + v * e) - f(V - v * e)))
def pose_huesos(G, s):
    """Matrices 4x4 que llevan de reposo a la pose: las cuentas de poseWalk y drawPerson, con los brazos que ya nacen abiertos 12 grados."""
    J = G.J; O = [np.zeros(3)] * 15; Q = [np.eye(3)] * 15; O[0] = J[0].copy(); Q[0] = _rz(s["twist"] * .5) @ _ry(s["side"])
    for i, (h, pa) in enumerate(HUESOS):
        if i == 0: continue
        k = 1 if h.endswith("_d") else 0; o = -1 if k else 1
        if h == "torso": j = _rz(-s["twist"]) @ _ry(-s["side"] * 1.5) @ _rx(-s["lean"])
        elif h == "cabeza": j = _rz(s["twist"] * .5 - s["headYaw"]) @ _rx(s["headPitch"])
        elif h.startswith("brazo"): j = _rx(s["arm"][k]) @ _ry(o * (s["armAb"][k] - A_REP))
        elif h.startswith("antebrazo"): c = _ry(o * A_REP); j = c @ _rx(s["elbow"][k]) @ c.T   # el codo dobla alrededor del ancho del brazo
        elif h.startswith("mano"): c = _ry(o * A_REP); j = c @ _rx(s["wrist"][k]) @ c.T
        elif h.startswith("muslo"): j = _rx(s["hip"][k]) @ _ry(o * s["hipAb"][k])
        elif h.startswith("pierna"): j = _rx(-s["knee"][k])
        else: j = _ry(-o * s["hipAb"][k]) @ _rx(s["ankle"][k])
        Q[i] = Q[pa] @ j; O[i] = O[pa] + Q[pa] @ (J[i] - J[pa])
    M = np.tile(np.eye(4), (15, 1, 1))
    for i in range(15): M[i, :3, :3] = Q[i]; M[i, :3, 3] = O[i] - Q[i] @ J[i]
    return M

# ================================================================ de campos a cascaras livianas ================================================================
def fina(C, h, lo=None, hi=None):
    """Malla fina de un campo, guardada en la carpeta temporal para no repetirla mientras se modela."""
    cl = hashlib.md5(b"".join(a.tobytes() for c in getattr(C, "cs", [C]) for a in c.prog) + repr((h, None if lo is None else tuple(np.round(lo, 5)), None if hi is None else tuple(np.round(hi, 5)))).encode()).hexdigest(); f = os.path.join(TMP, "campos", cl + ".npz")
    if os.path.exists(f): z = np.load(f); return z["V"].astype(float), z["F"]
    V, Q, _ = C.malla(h, lo, hi); V, F = _sanar(V, np.concatenate([Q[:, (0, 1, 2)], Q[:, (0, 2, 3)]])); F = F.astype(np.int32); np.savez(f, V=V.astype(np.float32), F=F); return V, F
def _sanar(V, F):
    """Separa los puntos por donde dos partes apenas se tocan (aristas con cuatro caras), que frenan al decimado."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = len(F); a, b = F.reshape(-1), np.roll(F, -1, 1).reshape(-1); ia = np.arange(3 * m); ib = ia // 3 * 3 + (ia % 3 + 1) % 3; cl = np.minimum(a, b).astype(np.int64) * len(V) + np.maximum(a, b); o = np.argsort(cl, kind="stable"); c = cl[o]; ini = np.nonzero(np.r_[True, c[1:] != c[:-1]])[0]; ct = np.diff(np.r_[ini, len(c)]); q = ini[ct == 2]; e, g = o[q], o[q + 1]; X, Y = [], []
    for i, k in zip(ini[ct > 2], ct[ct > 2]):
        L = o[i:i + k]; p0, p1 = V[cl[L[0]] // len(V)], V[cl[L[0]] % len(V)]; t = _u(p1 - p0); u = _u(np.cross(t, (.3, .5, .8))); v = np.cross(t, u); r = V[F[L // 3, (L % 3 + 2) % 3]] - p0; an = np.arctan2(r @ v, r @ u); po = a[L] < b[L]
        for j in np.nonzero(po)[0]:
            ne = np.nonzero(~po)[0]
            if len(ne): X.append(L[j]); Y.append(L[ne[np.argmin((an[j] - an[ne]) % TAU)]])
    e, g = np.r_[e, np.array(X, int)], np.r_[g, np.array(Y, int)]; lo, hi = np.minimum(a, b), np.maximum(a, b); ca = lambda x, w: np.where(a[x] == w, ia[x], ib[x]); r = np.r_[ca(e, lo[e]), ca(e, hi[e])]; z = np.r_[ca(g, lo[g]), ca(g, hi[g])]; k, l = connected_components(coo_matrix((np.ones(len(r)), (r, z)), (3 * m, 3 * m)), False); W = np.zeros((k, 3)); W[l] = V[F.reshape(-1)]; return W, l.reshape(m, 3)
def _media(V, F):
    """Se queda con la mitad derecha (x > 0), cortada justo en el medio."""
    V, F, _ = P.cortar(V, F, lambda q: q[:, 0], np.zeros(len(F), np.int64)); F = F[V[F].mean(1)[:, 0] > 0]; return P.usados(V, F)
def _espejar(V, F):
    E = np.sort(np.concatenate([F[:, (0, 1)], F[:, (1, 2)], F[:, (2, 0)]]), 1); E, k = np.unique(E, axis=0, return_counts=True); bo = np.unique(E[k == 1]); bo = bo[V[bo, 0] < .005]; V = V.copy(); V[bo, 0] = 0; n = len(V); ix = np.arange(n) + n; ix[bo] = bo; return P.usados(np.concatenate([V, V * (-1, 1, 1)]), np.concatenate([F, ix[F][:, ::-1]]))
def alisar(V, F, n):
    """Suaviza n pasadas lo que hay en los puntos de una malla (cada uno al promedio de sus vecinos)."""
    from scipy.sparse import csr_matrix, diags
    i, j = F.reshape(-1), np.roll(F, -1, 1).reshape(-1); A = csr_matrix((np.ones(2 * len(i)), (np.r_[i, j], np.r_[j, i])), (len(V), len(V))); A.data[:] = 1; A = diags(1 / np.maximum(np.asarray(A.sum(1)).reshape(-1), 1)) @ A
    for _ in range(n): V = A @ V
    return V
def sacar(V, F, L, n=14, isla=2.5e-4):
    """Borra lo que queda tapado (alguna f > 0). La cuenta se suaviza sobre la malla: el borde sale parejo, sin islas ni agujeritos que se coman los triangulos."""
    if not L: return V, F
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    q = np.max([g(V) for g in L], axis=0); q = (alisar(np.clip(q, -.004, .004), F, n) > 0) & (q > -.003) if n else q > 0; V, F = P.usados(V, F[~q[F].all(1)])
    if not len(F): return V, F
    l = connected_components(coo_matrix((np.ones(len(F) * 2), (F[:, (0, 1)].reshape(-1), F[:, (1, 2)].reshape(-1))), (len(V), len(V))), False)[1][F[:, 0]]; a = np.bincount(l, np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2); return P.usados(V, F[a[l] > min(isla, a.max() * .5)])
def _abanicos(V, F, filo):
    """Numero de abanico de cada esquina: las esquinas de un punto comparten normal salvo que las separe un filo de mas de 'filo' grados."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    m = len(F); T = V[F]; n = _u(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); a, b = F.reshape(-1), np.roll(F, -1, 1).reshape(-1); fa = np.repeat(np.arange(m), 3); ia = np.arange(3 * m); ib = fa * 3 + (ia % 3 + 1) % 3
    lo, hi = np.minimum(a, b), np.maximum(a, b); cl = lo.astype(np.int64) * len(V) + hi; o = np.argsort(cl, kind="stable"); c = cl[o]; q = np.nonzero(c[1:] == c[:-1])[0]; e, g = o[q], o[q + 1]; ok = (n[fa[e]] * n[fa[g]]).sum(1) > math.cos(math.radians(filo)); e, g = e[ok], g[ok]
    ca = lambda x, v: np.where(a[x] == v, ia[x], ib[x]); r = np.concatenate([ca(e, lo[e]), ca(e, hi[e])]); s = np.concatenate([ca(g, lo[g]), ca(g, hi[g])]); return connected_components(coo_matrix((np.ones(len(r)), (r, s)), (3 * m, 3 * m)), False)[1].reshape(m, 3), n
def _bari(n): W = np.array([(a + 1 / 3, b + 1 / 3, n - 1 - a - b + 1 / 3) for a in range(n) for b in range(n - a)] + [(a + 2 / 3, b + 2 / 3, n - 2 - a - b + 2 / 3) for a in range(n - 1) for b in range(n - 1 - a)], float); return W / n
def _medios(V, F, g): p = np.zeros((g.max() + 1, 3)); p[g.reshape(-1)] = V[F.reshape(-1)]; return p   # el punto de cada abanico
def normales(C, V, F, e, filo=52, liso=.12):
    """Normales por esquina: las que mejor reproducen, interpoladas adentro de cada triangulo, el relieve del campo (los pliegues siguen ahi aunque la malla sea gruesa)."""
    from scipy.sparse import csr_matrix, identity
    from scipy.sparse.linalg import splu
    g, n = _abanicos(V, F, filo); W = _bari(3); m, q = len(F), len(W); S = np.einsum("qj,mjd->mqd", W, V[F]).reshape(-1, 3); S = C.pegar(S, 3, .02); t = C.normal(S, e); fn = np.repeat(n, q, 0); c = (t * fn).sum(1); p = np.clip((c - .25) / .35, 0, 1) + 1e-4
    ar = np.repeat(np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1), q); p = p * ar / max(ar.mean(), 1e-12); k = g.max() + 1; fi = np.repeat(np.arange(m * q), 3); co = np.repeat(g, q, 0).reshape(-1); w = np.tile(W, (m, 1)).reshape(-1); A = csr_matrix((w, (fi, co)), (m * q, k)); D = csr_matrix((np.repeat(p, 3) * w, (fi, co)), (m * q, k))
    N0 = np.zeros((k, 3)); np.add.at(N0, g.reshape(-1), np.repeat(n * np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1)[:, None], 3, 0)); N0 = _u(N0); L = liso * q / 3; N0 = N0 if liso < .5 else _u(C.normal(_medios(V, F, g), e) * .9 + N0 * .1); X = splu((A.T @ D + L * identity(k)).tocsc()).solve(D.T @ t + L * N0); X = _u(X); r = X[g]; ba = (r * n[:, None]).sum(-1, keepdims=True); return _u(r + n[:, None] * np.maximum(0, .12 - ba))
def uv_cuerpo(G, falda=False):
    """Tela en metros alrededor de cada tramo del cuerpo: torso, mangas, cadera y piernas; lo que mira para arriba va en planta."""
    k = G.k
    def cil(V, F, c, eje, r, cost): return P.uv_cil(r, c, eje, cost)(V, F, None)
    def f(V, F, N):
        T = V[F]; c = T.mean(1); n = _u(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); i, b = _brazo(G, c); O = cil(V, F, (0, 0, 0), (0, 0, 1), .15 * k, (0, -1, 0)); zc = G.Jm[MUD][2]
        for j, (_, s) in enumerate(LADOS):
            q = (b > .5) & (i == j)
            if q.any(): e = _ry(-s * A_MOD) @ np.array((0, 0, 1.)); O[q] = cil(V, F[q], G.Jm[3 + j], e, .053 * k, (-s, 0, 0))
            q = (c[:, 2] < zc - .07 * k) & (i == j) & (not falda)
            if q.any(): O[q] = cil(V, F[q], (G.Jm[MUI + j][0], 0, 0), (0, 0, 1), .070 * k, (-s, 0, 0))
        q = (np.abs(n[:, 2]) > .80) & (b < .5); O[q] = T[q][:, :, :2]; return O
    return f
def uv_plana(V, F, N): return V[F][:, :, (0, 2)] * (1, 1)
def recortar(V, F, f, mi, otras, fx, tira=.22, solo=None):
    """Como cortar de personas.py, pero si la curva f = 0 pasa cerca de un punto lo corre hasta ella en vez de partir el triangulo: salen menos triangulos y ninguna aguja. fx: puntos que ya estan sobre una curva."""
    V, fx = V.copy(), fx.copy(); n = len(V); d = np.asarray(f(V), float).copy(); d[np.abs(d) < 1e-7] = 0; E = np.sort(np.stack([F, np.roll(F, -1, 1)], -1), -1); cl = E[..., 0].astype(np.int64) * n + E[..., 1]; T, ct = np.unique(cl, return_counts=True); bo = np.zeros(n, bool); q = T[ct == 1]; bo[q // n] = bo[q % n] = True; h = np.min([g(V) for g in otras], axis=0) if otras else np.ones(n); vivo = (h[F].max(1) > 0) & (True if solo is None else solo)
    def cruces():
        s = np.sign(d); x = (s[F] * np.roll(s[F], -1, 1) < 0) & vivo[:, None]; U = np.unique(cl[x]); P0, P1 = V[U // n], V[U % n]; d0, d1 = d[U // n], d[U % n]; s0 = d0 > 0; lo, hi = np.zeros(len(U)), np.ones(len(U)); t = d0 / (d0 - d1)
        for _ in range(6): v = f(P0 + (P1 - P0) * t[:, None]); g = (v > 0) == s0; lo, d0 = np.where(g, t, lo), np.where(g, v, d0); hi, d1 = np.where(g, hi, t), np.where(g, d1, v); t = lo + (hi - lo) * np.clip(d0 / np.where(np.abs(d0 - d1) < 1e-12, 1e-12, d0 - d1), .05, .95)
        return U, P0, P1, t
    U, P0, P1, t = cruces()
    if not len(U): return V, F, mi, fx
    L = np.linalg.norm(P1 - P0, axis=1); eb = np.isin(U, q); w = np.concatenate([U // n, U % n]); u = np.concatenate([t, 1 - t]); ok = (u < tira) & ~fx[w] & (~bo[w] | np.tile(eb, 2)); D = np.where(ok, u * np.tile(L, 2), 9); o = np.argsort(D, kind="stable"); w_, i = np.unique(w[o], return_index=True); i = o[i]; k = D[i] < 9; w_, i = w_[k], i[k]; e = i % len(U); V[w_] = P0[e] + (P1[e] - P0[e]) * t[e, None]; d[w_] = 0; fx[w_] = True; U, P0, P1, t = cruces()
    if not len(U): return V, F, mi, fx
    V = np.concatenate([V, P0 + (P1 - P0) * np.clip(t, .02, .98)[:, None]]); fx = np.concatenate([fx, np.ones(len(U), bool)]); ix = np.minimum(np.searchsorted(U, cl), len(U) - 1); hay = U[ix] == cl; c = hay.sum(1); R, M = [F[c == 0]], [mi[c == 0]]; ar = lambda k: np.arange(k.sum())
    k = c == 1; j = hay[k].argmax(1); G = F[k]; i = ar(k); a, b, e = G[i, j], G[i, (j + 1) % 3], G[i, (j + 2) % 3]; p = n + ix[k][i, j]; R += [np.stack([a, p, e], 1), np.stack([p, b, e], 1)]; M += [mi[k]] * 2
    k = c >= 2; j = (~hay[k]).argmax(1); G = F[k]; i = ar(k); b, e, a = G[i, j], G[i, (j + 1) % 3], G[i, (j + 2) % 3]; r, p = n + ix[k][i, (j + 1) % 3], n + ix[k][i, (j + 2) % 3]; R += [np.stack([a, p, r], 1)]; M += [mi[k]]; z = np.linalg.norm(V[p] - V[e], axis=1) < np.linalg.norm(V[b] - V[r], axis=1); R += [np.where(z[:, None], np.stack([p, b, e], 1), np.stack([p, b, r], 1)), np.where(z[:, None], np.stack([p, e, r], 1), np.stack([b, e, r], 1))]; M += [mi[k]] * 2
    return V, np.concatenate(R), np.concatenate(M), fx
def _pintar(V, F, base, pinta):
    M = [base]; mi = np.zeros(len(F), np.int64); fx = np.zeros(len(V), bool)
    for fn, mm in pinta:
        if mm not in M: M.append(mm)
        fs = list(fn) if isinstance(fn, (list, tuple)) else [fn]
        for i, g in enumerate(fs): V, F, mi, fx = recortar(V, F, g, mi, fs[:i] + fs[i + 1:], fx)
        c = V[F].mean(1); mi = np.where(np.min([g(c) for g in fs], axis=0) > 0, M.index(mm), mi)
    return V, F, [M[i] for i in mi], fx
def podar(V, F, lab, nt, pe=None, duro=8.0, largo=1e-9, tope=9.0):
    """Baja a nt triangulos juntando cada vez el par de puntos que menos cambia la forma. Los bordes entre etiquetas distintas y los de los agujeros solo se acortan a lo largo de si mismos: nunca se corren."""
    import heapq
    F = np.asarray(F); V = np.asarray(V, float); n = len(V); T = F.tolist(); lab = [int(x) for x in lab]; inc = [set() for _ in range(n)]; vive = len(T)
    for i, t in enumerate(T):
        for v in t: inc[v].add(i)
    a = V[F]; nn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); ar = np.linalg.norm(nn, axis=1) / 2; nn = nn / np.maximum(2 * ar, 1e-15)[:, None]; p = np.concatenate([nn, -(nn * a[:, 0]).sum(1)[:, None]], 1); K = p[:, :, None] * p[:, None] * ar[:, None, None]; Q = np.zeros((n, 4, 4)); [np.add.at(Q, F[:, e], K) for e in range(3)]; E = {}
    for i, t in enumerate(T):
        for x in range(3): u, v = t[x], t[(x + 1) % 3]; E.setdefault((min(u, v), max(u, v)), []).append(i)
    for (u, v), ts in E.items():
        if len(ts) == 2 and lab[ts[0]] == lab[ts[1]]: continue
        d = V[v] - V[u]; L = float(d @ d)
        for t in ts: m = np.cross(d, nn[t]); m = m / max(np.linalg.norm(m), 1e-12); q = np.array((*m, -m @ V[u])); q = np.outer(q, q) * L * duro; Q[u] += q; Q[v] += q
    if pe is not None: Q *= (1 + 25 * np.clip(pe(V), 0, 1))[:, None, None]
    X = [tuple(v) for v in V.tolist()]; ve = lambda u: {w for t in inc[u] for w in T[t]} - {u}; ver_ = [0] * n
    def cruz(a, b, c): ux, uy, uz, vx, vy, vz = b[0] - a[0], b[1] - a[1], b[2] - a[2], c[0] - a[0], c[1] - a[1], c[2] - a[2]; return uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
    def tipo(u, w):
        ts = [t for t in inc[u] if t in inc[w]]
        if len(ts) == 2: x, y = sorted((lab[ts[0]], lab[ts[1]])); return None if x == y else (x, y)
        return (lab[ts[0]], -2 if abs(X[u][0]) + abs(X[w][0]) < 1e-6 else -1) if len(ts) == 1 else (-9, u, w)   # el borde del medio de una mitad es otro borde: no se junta con los demas
    def costo(u, v):
        vu = ve(u); bo = [t for t in (tipo(u, w) for w in vu) if t is not None]
        if bo and (len(bo) != 2 or bo[0] != bo[1] or tipo(u, v) is None): return None
        if len(vu & ve(v)) != len(inc[u] & inc[v]): return None
        for t in inc[u]:
            if v in T[t]: continue
            q = [X[w] for w in T[t]]; b = [X[v if w == u else w] for w in T[t]]; m, k = cruz(*q), cruz(*b); lm, lk = math.sqrt(m[0] ** 2 + m[1] ** 2 + m[2] ** 2), math.sqrt(k[0] ** 2 + k[1] ** 2 + k[2] ** 2); L, L0 = [max(sum((x[i][j] - x[i - 1][j]) ** 2 for j in range(3)) for i in range(3)) for x in (b, q)]
            if m[0] * k[0] + m[1] * k[1] + m[2] * k[2] < .35 * lm * lk or lk < .07 * L and lk * L0 < .8 * lm * L: return None   # ni dar vuelta un triangulo ni hacer agujas nuevas
        h = np.array((*X[v], 1.0)); return float(h @ (Q[u] + Q[v]) @ h) + largo * sum((X[u][j] - X[v][j]) ** 2 for j in range(3))
    H = []
    def meter(u, v):
        c = costo(u, v)
        if c is not None: heapq.heappush(H, (c, u, v, ver_[u], ver_[v]))
    for u, v in E: meter(u, v); meter(v, u)
    while vive > nt and H:
        c, u, v, a, b = heapq.heappop(H)
        if c > tope: break
        if ver_[u] != a or ver_[v] != b or not inc[u]: continue
        for t in list(inc[u]):
            if v in T[t]:
                for w in T[t]: inc[w].discard(t)
                vive -= 1
            else: T[t] = [v if w == u else w for w in T[t]]; inc[v].add(t)
        inc[u] = set(); Q[v] += Q[u]; ver_[u] += 1; z = ve(v); toca = z | {v}
        for w in toca: ver_[w] += 1
        for w in toca:
            for x in ve(w):
                if x in toca and x < w: continue
                meter(w, x); meter(x, w)
    q = sorted({t for i in inc for t in i}); V, F = P.usados(V, np.array([T[t] for t in q])); return V, F, np.array([lab[t] for t in q])
def cascara(G, c, nivel):
    """Una cascara en un nivel: (V, F, normales por esquina, uv, [(material, region)] por cara), en la postura de modelado."""
    nt = c["tris"][nivel]; C = c["C"]; sim = c.get("sim"); pe = c.get("peso")
    if not nt: return None
    V, F = fina(C, c["h"], c.get("lo"), c.get("hi")); m = 5 * max(c["tris"])
    if sim: V, F = _media(V, F)
    for g in [*c.get("corta", ()), *(c.get("corta1", ()) if nivel else ())]: V, F, _, _ = recortar(V, F, g, np.zeros(len(F), np.int64), [], np.zeros(len(V), bool)); T = V[F]; c_ = T.mean(1); V, F = P.usados(V, F[(g(c_) < 0) | (g(c_ + 1e-3 * _u(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))) < g(c_))])   # solo la pared que mira al hueco: la tela de afuera queda aunque sea finita
    V, F = sacar(V, F, [lambda V, g=g: g(V) - .0045 * nivel for g in (nivel and c.get("tapa1")) or c.get("tapa") or ()], c.get("suave", 14)); V, F = P._decimar(V, F, "piel", m, None) if len(F) > m * 1.5 else (V, F)   # en el nivel 1 se saca menos de lo tapado: los bordes gruesos no caen justo donde caian los finos
    nt = nt / (2 if sim else 1); V = alisar(V, F, c["alisa"]) if nivel and "alisa" in c else V; V, F = P._decimar(V, F, "piel", nt * (c.get("poda", 1) if nivel else 1), pe, c.get("fp", 3e-5)); pi = c["pinta"] if nivel == 0 else c.get("pinta1", c["pinta"]); V, F, M, fx = _pintar(V, F, c["base"], pi); V[fx] = C.pegar(V[fx], 3, .004) if c.get("pega") and fx.any() else V[fx]; q = np.array([m is not None for m in M])   # material None: agujero
    if not q.all(): V, F = P.usados(V, F[q]); M = [m for m in M if m is not None]
    if len(F) > nt * 1.02: ms = sorted(set(M)); V, F, l = podar(V, F, [ms.index(m) for m in M], nt, pe and (pe if nivel == 0 or "poda" not in c else lambda q: .14 * pe(q))); M = [ms[i] for i in l]
    if sim: V, F = _espejar(V, F); M = M * 2
    if nivel and "infla" in c: V = V + C.normal(V, .003) * c["infla"](V)[:, None]
    if not nivel and c.get("hunde0"): f = np.max([g(V) for g in c["hunde0"]], axis=0); V = V - C.normal(V, .003) * (.0032 * np.clip((f + .001) / .004, 0, 1))[:, None]   # el cuero cabelludo, un poco mas adentro que el pelo
    if nivel and c.get("tapa"): f = np.max([g(V) for g in c.get("hunde") or c["tapa"]], axis=0); V = V - C.normal(V, .003) * (c.get("hondo", .009) * np.clip((f + .003) / .008, 0, 1))[:, None]   # lo que queda abajo de otra prenda se hunde: una malla gruesa no lo deja asomar
    e = c.get("en") or .30 * float(np.median(np.linalg.norm(V[F[:, 1]] - V[F[:, 0]], axis=1))); N = normales(C, V, F, e, c.get("filo", 52), c.get("liso", .12)); U = (c.get("uv") or uv_cuerpo(G, c.get("clase") == "falda"))(V, F, None); return V, F, N, U, M
def apoyar(q, V, F, m, n=9):
    """Corre hacia adelante una pieza chata de la cara (ojo, ceja) hasta que ningun punto quede atras de la piel V, F."""
    T = V[F]; T = T[np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 1] > 0]; A, B_, C = T[:, 0], T[:, 1], T[:, 2]; d = (B_[:, 0] - A[:, 0]) * (C[:, 2] - A[:, 2]) - (C[:, 0] - A[:, 0]) * (B_[:, 2] - A[:, 2]); d = np.where(np.abs(d) < 1e-12, 1e-12, d); X = q[0].copy(); G_ = q[1]; W = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)] + [(n / 3,) * 3]) / n
    for _ in range(6):
        S = np.einsum("qj,mjd->mqd", W, X[G_]); p = S.reshape(-1, 3); u = ((p[:, None, 0] - A[:, 0]) * (C[:, 2] - A[:, 2]) - (C[:, 0] - A[:, 0]) * (p[:, None, 2] - A[:, 2])) / d; v = ((B_[:, 0] - A[:, 0]) * (p[:, None, 2] - A[:, 2]) - (p[:, None, 0] - A[:, 0]) * (B_[:, 2] - A[:, 2])) / d; y = np.where((u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6), A[:, 1] + u * (B_[:, 1] - A[:, 1]) + v * (C[:, 1] - A[:, 1]), -9).max(1); f = np.maximum(0, y + m - p[:, 1]).reshape(len(G_), -1)
        if f.max() < 1e-5: break
        s = np.zeros(len(X)); [np.maximum.at(s, G_[:, e], (f * (W[:, e] > 0)).max(1)) for e in range(3)]; X[:, 1] += s
    return (X, *q[1:])
def _siluetas(V, F, lo, hi, paso_=.004):
    """Sombras de una malla vista de frente, de costado y de tres cuartos."""
    from PIL import Image, ImageDraw
    R = []
    for a in (0, 90, 40): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); m = .75; q = np.stack([(V[:, 0] * c + V[:, 1] * s + m) / paso_, (hi - V[:, 2]) / paso_], 1)[F]; im = Image.new("1", (int(2 * m / paso_), int((hi - lo) / paso_) + 1)); d = ImageDraw.Draw(im); [d.polygon([tuple(p) for p in t], fill=1) for t in q.tolist()]; R.append(np.array(im))
    return R
def lejana(U, V0, F0, nt, cab):
    """Malla de nt triangulos de la union U: prueba varias maneras de simplificar y se queda con la que mejor conserva las siluetas."""
    lo, hi = V0[:, 2].min() - .02, V0[:, 2].max() + .02; S0 = _siluetas(V0, F0, lo, hi); me = None; ma = np.abs(V0[:, 0]).max(); z0 = V0[:, 2].min()
    for n0 in (5000, 2600, 1400):
        V1, F1 = P._decimar(V0, F0, "piel", n0) if n0 < len(F0) else (V0, F0)
        for a, b, c in ((.75, 0, 0), (.6, .4, .4), (.85, .3, .6), (.4, .6, .3), (.9, .6, .6), (0, 0, 0)) if nt < 200 else ((.75, 0, 0), (.6, .3, .3)):
            V, F = P._decimar(V1, F1, "piel", nt, lambda q: np.maximum(np.maximum(a * (q[:, 2] > cab + .02), b * paso(ma - .32, ma - .12, np.abs(q[:, 0]))), c * (q[:, 2] < z0 + .12)), 3e-5); e = sum((x ^ y).sum() / x.sum() for x, y in zip(S0, _siluetas(V, F, lo, hi)))
            if me is None or e < me[0]: me = (e, V, F)
    return me[1], me[2]
def muneco(G, V, cs, due):
    """Nivel 3: un muneco de anillos medidos sobre la malla fina: tronco y cabeza de cuatro lados, brazos y piernas de tres. Los codos, las rodillas y la silueta caen siempre en su lugar.
    due: de que cascara es cada punto de V. Devuelve tambien de que cascara es cada triangulo (-1: la que asome mas)."""
    k = G.k; J = G.Jm; S = J[4]; m = _Mm(G.R); P_, F, de = [], [], []; ca = {c["n"]: j for j, c in enumerate(cs)}; apar = [j for j, c in enumerate(cs) if c.get("clase") in (MAI, MAD) or c["n"] == "mochila"]; mano = np.isin(due, apar); br = _brazo(G, V)[1] > .5; T = V[~br & ~mano]; zc = J[MUD][2]; z0 = V[:, 2].min(); top = T[:, 2].max(); arr = ca.get("arriba", -1); arr = ca.get("chaleco", arr)
    def anillo(q): i = sum(map(len, P_)); P_.append(np.asarray(q, float)); return list(range(i, i + len(q)))
    def cara_(*t, d=-1): F.append(t); de.append(d)
    def banda(a, b, d=-1):   # a abajo y b arriba, los dos en contra del reloj vistos desde arriba
        for i in range(len(a)):
            j = (i + 1) % len(a)
            for t in ((a[i], a[j], b[j]), (a[i], b[j], b[i])):
                if len(set(t)) == 3: cara_(*t, d=d)
    def tapa(a, d=-1): cara_(a[0], a[1], a[2], d=d); cara_(a[0], a[2], a[3], d=d)
    def medir(Q, z, w=.012): q = Q[np.abs(Q[:, 2] - z) < w]; return q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max()
    def caja(z, e=.94, x=9, zx=None, zy=None, w=.012, sube=0.0):
        Q = T[np.abs(T[:, 0]) < x]; a, b = medir(Q, zx or z, w)[:2]; c, d = medir(Q, zy or z, w)[2:]; p, q = (a + b) / 2, (c + d) / 2; u, v = (b - a) / 2 * e, (d - c) / 2 * e; return anillo([(p - u, q - v, z), (p + u, q - v, z), (p + u, q + v, z + sube), (p - u, q + v, z + sube)])
    ruedo = lambda j: np.percentile(V[(due == j) & ~br & (np.abs(V[:, 0]) < .25), 2], .5); fal = [ruedo(j) for j, c in enumerate(cs) if c.get("clase") in ("falda", "saco") and (due == j).any()]; bajo = min(fal + [9]); lar = bajo < zc - .20 * k; zp = lambda *q: m.p(*q)[2]; cin = J[TOR_][2] + .05 * k
    gor = [ca[n] for n in ("gorra", "boina", "sombrero", "casco") if n in ca]; q = V[(due == gor[0]) & (np.abs(V[:, 0]) < .13)] if gor else None; fr = zp(0, 0, 38) if q is None else np.clip(np.percentile(q[q[:, 1] < np.median(q[:, 1]), 2], 4), zp(0, 0, 14), zp(0, 0, 44))   # la frente: donde empieza el pelo o el borde del gorro
    bor = np.clip(max([ruedo(j) for j in {ca[n] for n in ("arriba", "chaleco") if n in ca}] + [bajo if not lar and fal else 0]), zc - .095 * k, zc + .02 * k) if not lar else 0   # donde termina la prenda de arriba empieza la pierna
    suel = lar and arr >= 0 and cs[arr].get("clase") != "falda"   # una prenda suelta arriba de la pollera: el anillo del medio va justo en su ruedo
    L = [caja(bajo + .008), caja(np.clip(ruedo(arr), zc - .01 * k, cin - .03 * k) if suel else zc - .01 * k)] if lar else [caja(bor, zx=bor + .02, zy=bor + .02)]
    if lar or G.cintura: L.append(caja(cin))
    L += [caja(S[2] + .010 * k, .95, S[0] + .004 * k, zy=S[2] - .035 * k), caja(J[CAB_][2] + .022 * k, .90, .10), caja(zp(0, 0, -62), .90, .13), caja(fr, .92, .13, sube=.012), caja(top - .014, .92, zx=top - .022, zy=top - .022)]; n = len(L)
    for i, (a, b) in enumerate(zip(L, L[1:])): banda(a, b, arr if i <= n - 5 and not lar or lar and n - 6 - suel <= i <= n - 5 else -1)
    tapa(L[-1]); q = T[(T[:, 2] > zp(0, 0, 45)) & (T[:, 2] < zp(0, 0, 100))]; w = np.abs(q[:, 0]).max()
    if w > .118: z = q[np.abs(q[:, 0]).argmax(), 2]; y0, y1 = q[:, 1].min() * .92, q[:, 1].max() * .92; w *= .92; a = anillo([(-w, y0, z), (w, y0, z), (w, y1, z), (-w, y1, z)]); tapa(a); tapa(a[::-1])   # ala del sombrero
    for i, (_, s) in enumerate(LADOS):
        Q = T[(T[:, 0] * s > .002) & (T[:, 2] < zc)]; tri = lambda z, zm=None, e=1.06: (lambda a: anillo([((a[0] + a[1]) / 2, a[3] * e, z), ((a[0] + a[1]) / 2 - (a[1] - a[0]) / 2 * e, a[2] * e, z), ((a[0] + a[1]) / 2 + (a[1] - a[0]) / 2 * e, a[2] * e, z)]))(medir(Q, zm or z))
        L = [tri(bajo + .04, bajo - .02, .95)] if lar else [tri(bor + .03, zc - .15 * k, .88)]; zr = J[PID][2]; pi = ca.get("piernas", ca.get("abajo", -1)) if lar else -1
        if not lar or bajo > zr + .05: L.append(tri(zr))
        L.append(tri(J[PED][2] + .035 * k)); a = medir(Q, z0 + .02, .02); L.append(anillo([((a[0] + a[1]) / 2, a[3], z0), (a[0], a[2], z0), (a[1], a[2], z0)]))
        for b, a in zip(L, L[1:]): banda(a, b, ca.get("calzado", -1) if a is L[-1] else -1)
        u = _ry(-s * A_MOD) @ np.array((0, 0, -1.)); o = np.cross((0, s, 0), u) * -1; O = J[3 + i]; q = V[br & ~mano & (V[:, 0] * s > 0)] - O; q = np.stack([q @ o, q[:, 1], q @ u], 1); g = lambda a, y, t: O + o * a + u * t + np.array((0, y, 0)); fin = np.percentile(q[:, 2], 99.7)
        def aro(t, tm=None, mas=0.0): a0, a1, y0, y1 = medir(q, tm or t); a0 -= mas; return anillo([g(a1, (y0 + y1) / 2, t), *[g(a0, y, t) for y in ((y1, y0) if s > 0 else (y0, y1))]])
        A = aro(.0, .075 * k, .020); C = aro(.285 * k); a0, a1, y0, y1 = medir(q, fin - .09 * k); D = anillo([g((a0 + a1) / 2, y, fin - .02 * k) for y in ((y1, y0) if s > 0 else (y0, y1))]); banda(C, A); banda([D[0], D[0], D[1]], C); cara_(*A)
    for j in set(due[mano]):   # lo que lleva en la mano (una caja a plomo) o en la espalda
        c = cs[j]["clase"]; esp = c not in (MAI, MAD); i = 0 if esp else c - MAI; R = np.eye(3) if esp else _ry(-LADOS[i][1] * (A_MOD - .10)); O = np.zeros(3) if esp else J[MAI + i]; q = (V[due == j] - O) @ R; a, b = np.percentile(q, 1.5, 0), np.percentile(q, 98.5, 0); b[1] += .03 * esp; b[2] = b[2] if esp else q[np.abs(q[:, 1] - (a[1] + b[1]) / 2) > .058, 2].max(); C = [anillo(np.array([(x, y, z) for x, y in ((a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1]))]) @ R.T + O) for z in (a[2], b[2])]; banda(*C, d=j); tapa(C[1], j); tapa(C[0][::-1], j)
    return np.concatenate(P_), np.array(F), de
def oclusion(V, F, N, dist=.16, G_=40):
    """Oclusion por esquina medida adentro de los triangulos y ajustada a los vertices; lo que queda abajo de otra cascara no ensucia a lo que se ve."""
    from mathutils.bvhtree import BVHTree
    T = BVHTree.FromPolygons(V.tolist(), F.tolist()); W = _bari(2); m, q = len(F), len(W); S = np.einsum("qj,mjd->mqd", W, V[F]).reshape(-1, 3); Ns = _u(np.einsum("qj,mjd->mqd", W, N).reshape(-1, 3)); x = _u(np.cross(Ns, np.where(np.abs(Ns[:, 2:]) < .9, (0, 0, 1.), (1., 0, 0)))); y = np.cross(Ns, x); a = np.zeros(m * q)
    d = np.sqrt((np.arange(G_) + .5) / G_); an = np.arange(G_) * 2.39996; fn = np.repeat(_u(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])), q, 0); O = S + fn * 6e-4
    for i in range(m * q):
        g = i * 2.4; D = (x[i] * (d * np.cos(an + g))[:, None] + y[i] * (d * np.sin(an + g))[:, None] + Ns[i] * np.sqrt(1 - d * d)[:, None]).tolist(); o = Vector(O[i]); s = 0.0
        for r in D: h = T.ray_cast(o, r, dist)[3]; s += 1 if h is None else (h / dist) ** 1.5 * .8
        a[i] = s / G_
    return a.reshape(m, q), W
def ao_esquinas(a, W, V, F):
    """Lleva la oclusion de las muestras a los vertices (compartidos por posicion) por minimos cuadrados, sin contar lo que esta tapado del todo."""
    from scipy.sparse import csr_matrix, identity
    from scipy.sparse.linalg import splu
    m, q = a.shape; k = len(V); ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); p = np.repeat(ar / max(ar.mean(), 1e-12), q) * np.clip((a.reshape(-1) - .02) / .10, 1e-3, 1); fi = np.repeat(np.arange(m * q), 3); co = np.repeat(F, q, 0).reshape(-1); w = np.tile(W, (m, 1)).reshape(-1); A = csr_matrix((w, (fi, co)), (m * q, k)); D = csr_matrix((np.repeat(p, 3) * w, (fi, co)), (m * q, k)); me = np.zeros(k); c = np.zeros(k) + 1e-9; np.add.at(me, co, a.reshape(-1).repeat(3) * w * p.repeat(3)); np.add.at(c, co, w * p.repeat(3)); me /= c
    L = .05 * q / 3; return np.clip(splu((A.T @ D + L * identity(k)).tocsc()).solve(D.T @ a.reshape(-1) + L * me), 0, 1)[F]

def coser(q, V, F, zona, m=.004):
    """Apoya el borde libre de una prenda ya simplificada (donde zona > 0) a m de la de abajo V, F: de lejos la sisa de un chaleco no queda despegada de la manga."""
    from mathutils.bvhtree import BVHTree
    T = BVHTree.FromPolygons(V.tolist(), F.tolist()); X = q[0].copy(); G_ = q[1]; E = np.concatenate([G_[:, (0, 1)], G_[:, (1, 2)], G_[:, (2, 0)]]); s = set(map(tuple, E.tolist())); b = np.unique(np.array([e for e in s if (e[1], e[0]) not in s]).reshape(-1, 2)); z = np.max([g(X[b]) for g in zona], axis=0)
    for v in b[z > 0]: p, n, _, _ = T.find_nearest(tuple(X[v])); X[v] = np.array(p) + np.array(n) * m
    t = np.flatnonzero(np.isin(G_, b[z > 0]).any(1)); D = G_[t][:, ::-1]; w = np.cross(X[D[:, 1]] - X[D[:, 0]], X[D[:, 2]] - X[D[:, 0]]); e = np.zeros_like(X); [np.add.at(e, D[:, i], w) for i in range(3)]   # y el reves de la tela al lado del borde: el motor no dibuja las caras de espaldas
    return np.concatenate([X, X + _u(e) * .0015]), np.concatenate([G_, D + len(X)]), np.concatenate([q[2], -np.asarray(q[2])[t][:, ::-1]]), np.concatenate([q[3], np.asarray(q[3])[t][:, ::-1]]), list(q[4]) + [q[4][i] for i in t]
def construir(G):
    """Arma los cuatro niveles: 0 y 1 cascara por cascara, 2 y 3 desde la union de todos los campos."""
    G.niv = []; t0 = time.time()
    for nivel in (0, 1):
        R = []
        for c in G.capas:
            L = [cascara(G, c, nivel)] if "tris" in c else c["fijo"][min(nivel, len(c["fijo"]) - 1)]
            if c["n"] == "cara": piel = L[0]
            if nivel and "cose" in c: L = [coser(L[0], *ropa, c["cose"])]
            if c["n"] == "arriba": ropa = L[0][:2]
            if c["n"] == "cejas" or nivel and c["n"] == "ojos": L = [apoyar(q, piel[0], piel[1], _Mm(G.R).r(1.5 if q[4][0][0].startswith("iris") else .7 if nivel else .45), 9 if c["n"] == "cejas" else 2) for q in L]   # sobre la piel ya simplificada: las facetas no muerden la ceja
            for q in L:
                if q is not None: c.setdefault("nt", [0, 0])[nivel] += len(q[1])
                if q is not None and len(q[1]): R.append((c.get("piso", .22), c.get("clase", "cuerpo"), *q))
        G.niv.append(_juntar(G, R))
    cs = [c for c in G.capas if c.get("C2", c.get("C")) is not None and c.get("bulto", True)]; fs = [c.get("C2", c.get("C")) for c in cs]; U = Varios(fs); Vf, F0 = fina(U, .0075); V0, F0 = P._decimar(Vf, F0, "piel", 5000); W = _bari(3); due = lambda q: np.stack([f(q) for f in fs])
    for nt in G.lejos:
        pint = lambda c: () if nt < 200 or "base" not in c else [(list(f) if isinstance(f, (list, tuple)) else [f], m) for f, m in c.get("pinta2", [q for q in c["pinta"] if q[1] and q[1][1] in (PIEL, ARRIBA)])]; mu = lambda: U.pegar(np.einsum("qj,mjd->mqd", W, V[F]).reshape(-1, 3), 4, .02)
        if nt > 200:
            V, F = lejana(U, V0, F0, nt + 30, G.J[CAB_][2]); k = np.zeros(len(F), int); fx = np.zeros(len(V), bool)
            for j in range(len(fs)): V, F, k, fx = recortar(V, F, lambda q, j=j: (lambda d: np.delete(d, j, 0).min(0) - d[j])(due(U.pegar(q, 4, .02))), k, [], fx, .34)   # corta por el borde de cada prenda...
            S = mu(); k = due(S).argmin(0).reshape(len(F), -1); k = np.array([np.bincount(x).argmax() for x in k])   # cada triangulo es de la prenda que asoma en la mayor parte
            for j, c_ in enumerate(cs):   # ... y las aberturas y escotes por su curva
                for fn, mm in pint(c_):
                    for i, g in enumerate(fn): V, F, k, fx = recortar(V, F, g, k, fn[:i] + fn[i + 1:], fx, .30, k == j)
            S = mu()
        else: V, F, k = muneco(G, Vf, cs, due(Vf).argmin(0)); S = mu(); d = due(S).reshape(len(fs), len(F), -1); q = d.argmin(0); k = np.array([np.bincount(x).argmax() if y < 0 else y for x, y in zip(q, k)])
        S = S.reshape(len(F), -1, 3); M = []; ms = []
        for t, j in enumerate(k):
            c_ = cs[j]; m = c_["base"] if "base" in c_ else c_["mat2"]
            for fn, mm in pint(c_): m = mm if (np.min([g(S[t]) for g in fn], axis=0) > 0).mean() > .5 else m
            c = (m, "cuerpo" if m == ("piel", PIEL) or c_.get("clase", "cuerpo") in ("pelo", CAB_) else c_.get("clase", "cuerpo"));   # pelo, gorro y cara con los mismos pesos: no se abren al caminar
            j = next((i for i, x in enumerate(ms) if x[1:] == c), None)
            if j is None: j = len(ms); ms.append((c_, *c))
            M.append(j)
        if nt > 200: V, F, M = podar(V, F, M, nt, lambda q: .16 * np.maximum(q[:, 2] > G.J[CAB_][2] + .02, np.maximum(_brazo(G, q)[1] > .5, q[:, 2] < .12)), .5, 1.5e-4, 2.6e-5)
        R = []; N = normales(U, V, F, .02 if nt > 200 else .04, 75 if nt > 200 else 100)
        for i, (c_, m, cl) in enumerate(ms):
            q = np.asarray(M) == i
            if q.any(): v, f = P.usados(V, F[q]); R.append((0, cl, v, f, N[q], (c_.get("uv") or uv_cuerpo(G, cl == "falda"))(v, f, None), [m] * len(f)))
        G.niv.append(_juntar(G, R))
    for i, n in enumerate(G.niv):
        if i == 0: a, W = oclusion(n["V"], n["F"], n["N"]); n["ao"] = np.maximum(ao_esquinas(a, W, n["V"], n["Fp"]), n["piso"][:, None]); continue
        from scipy.spatial import cKDTree
        z = G.niv[0]; e = lambda m: np.concatenate([m["V"][m["F"]].reshape(-1, 3), m["N"].reshape(-1, 3) * .02], 1); d, j = cKDTree(e(z)).query(e(n), k=5); w = 1 / (d + 2e-3); n["ao"] = ((z["ao"].reshape(-1)[j] * w).sum(1) / w.sum(1)).reshape(-1, 3)
    if G.esc != 1:   # los chicos se modelan con cuerpo de 1,80 y se achican al final
        for n in G.niv: n["V"] = n["V"] * G.esc; n["U"] = n["U"] * G.esc
        G.J = G.J * G.esc; G.ojos = G.ojos * G.esc; G.H = G.H * G.esc
    G.seg = time.time() - t0; return G
def detalle(G): return " ".join(f"{c['n']}={'/'.join(str(x) for x in c.get('nt', ()))}" for c in G.capas)
def _juntar(G, R):
    """Pega las cascaras de un nivel: pesos por posicion, brazos abajo, y cada punto repetido una vez por region que toca."""
    V, F, N, U, M, A, B_, W, Z = [], [], [], [], [], [], [], [], []; o = 0
    for pi, cl, v, f, nn, uv, m in R:
        a, b, w = pesos(G, v, cl); r = np.array([q[1] for q in m]); cla = f.astype(np.int64) * 8 + r[:, None]; u, j = np.unique(cla, return_inverse=True); j = j.reshape(f.shape); vi = (u // 8).astype(int); nr = np.stack([bajar_normales(G, v[f[:, e]], nn[:, e], cl) for e in range(3)], 1) if len(f) else nn
        V.append(bajar(G, v, cl)[vi]); Z.append(np.full(len(f), float(pi))); A.append(a[vi]); B_.append(b[vi]); W.append(w[vi]); F.append(j + o); N.append(nr); U.append(uv); M += list(m); o += len(u)
    V = np.concatenate(V); F = np.concatenate(F); W = np.concatenate(W); A = np.concatenate(A); B_ = np.concatenate(B_); q = W < .5; A[q], B_[q] = B_[q].copy(), A[q].copy(); W[q] = 1 - W[q]; B_[W >= .998] = A[W >= .998]; W[W >= .998] = 1
    _, p = np.unique(np.round(V, 6), axis=0, return_inverse=True); return dict(V=V, F=F, Fp=p.reshape(-1)[F], N=np.concatenate(N), U=np.concatenate(U), M=M, A=A, B=B_, W=W, piso=np.concatenate(Z))

# ================================================================ guardar, leer y exportar ================================================================
def guardar(G):
    z = {}
    for i, n in enumerate(G.niv):
        ms = sorted(set(m for m, _ in n["M"])); z |= {f"{q}{i}": n[q] for q in ("V", "F", "N", "U", "A", "B", "W", "ao")}; z[f"m{i}"] = np.array([ms.index(m) for m, _ in n["M"]]); z[f"r{i}"] = np.array([r for _, r in n["M"]]); z[f"ms{i}"] = np.array(ms)
    np.savez_compressed(os.path.join(TMP, G.id + ".npz"), J=G.J, ojos=G.ojos, H=G.H, tinte=json.dumps({str(k): v for k, v in G.tinte.items()}), **z)
class Hecha:
    """Una persona leida de la carpeta temporal."""
    def __init__(s, id):
        z = np.load(os.path.join(TMP, id + ".npz")); s.id = id; s.J = z["J"]; s.ojos = z["ojos"]; s.H = float(z["H"]); s.tinte = {int(k): v for k, v in json.loads(str(z["tinte"])).items()}
        s.niv = [dict({q: z[f"{q}{i}"] for q in ("V", "F", "N", "U", "A", "B", "W", "ao")}, M=[(str(z[f"ms{i}"][m]), int(r)) for m, r in zip(z[f"m{i}"], z[f"r{i}"])]) for i in range(4)]
def objeto(nombre, n, tinte=None, V=None, N=None):
    """Objeto de Blender de un nivel con todos sus atributos. tinte: {region: color} para verlo como en el juego."""
    F = n["F"]; ms = sorted(set(n["M"])) if tinte is not None else sorted(set(m for m, _ in n["M"])); ix = {m: i for i, m in enumerate(ms)}; mi = [ix[m if tinte is not None else m[0]] for m in n["M"]]; V = n["V"] if V is None else V; o = P.rapido(nombre, V, F, [], None, n["U"]); me = o.data
    for m in ms: me.materials.append(tenir(m, tinte) if tinte is not None else B.mat(m))
    me.polygons.foreach_set("material_index", np.asarray(mi, np.int32)); me.normals_split_custom_set(np.asarray(n["N"] if N is None else N, np.float32).reshape(-1, 3).tolist()); r = np.zeros(len(V), int); r[F.reshape(-1)] = np.repeat([q for _, q in n["M"]], 3)
    B._attr(me, "zona", (n["A"] | (n["B"] << 4)) / 255); B._attr(me, "emision", (np.rint(n["W"] * 255) + .3) / 255); B._attr(me, "mascara", (r * 40 + .3) / 255); c = me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); c.data.foreach_set("color", np.repeat(n["ao"].reshape(-1, 1), 4, 1).astype(np.float32).reshape(-1)); me.color_attributes.active_color = c; return o
def exportar(ids):
    B.limpiar(); L = []
    for i in ids:
        h = Hecha(i); O = [objeto("gente_" + i if k == 0 else f"{i}_{k}", dict(n, V=np.round(n["V"] * 16384) / 16384, U=np.round(n["U"] * 4096) / 4096)) for k, n in enumerate(h.niv)]; en = [(f"h{j}", tuple(h.J[j])) for j in range(1, 15)] + [("ojos", tuple(h.ojos))]; L.append(B.Pieza("gente_" + i, [O[0]], en, casco=[], lods=(), ao=0, lod_obj=O[1:]))
    B.exportar("gente", L)

# ================================================================ vista previa ================================================================
_tin = {}
MEDIA = dict(fibra_vidrio=.80, tela=.60, nylon=.90, goma=.81, acero=.78, liso=.79, plastico=.80)   # brillo medio de cada textura
def tenir(m, tinte):
    """Material de la vista previa: el de siempre con el color de la region cambiado, como hace el juego."""
    k = (m[0], tinte.get(m[1]))
    if k in _tin: return _tin[k]
    b = B.mat(m[0])
    if k[1]:
        b = b.copy(); h = k[1]; li = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; f = 1 / MEDIA.get(B._defs()["materiales"][m[0]].get("capa", "liso"), .8); rgb = [min(1.5, li(int(h[i:i + 2], 16) / 255) * f) for i in (0, 2, 4)]
        for q in b.node_tree.nodes:
            if q.type == "MIX": q.inputs["B"].default_value = (*rgb, 1); break
    nt = b.node_tree if k[1] else b.node_tree; _tin[k] = b; return b
def con_ao(m):
    """Multiplica el color por la oclusion guardada en la malla."""
    nt = m.node_tree
    if nt.nodes.get("ao_"): return m
    p = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED"); e = p.inputs["Base Color"]; a = nt.nodes.new("ShaderNodeVertexColor"); a.name = "ao_"; a.layer_name = "AO"; x = nt.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs["Factor"].default_value = 1.0
    A_ = next(i for i in x.inputs if i.name == "A" and i.type == "RGBA"); C_ = next(i for i in x.inputs if i.name == "B" and i.type == "RGBA"); S_ = next(o for o in x.outputs if o.type == "RGBA")
    if e.links: nt.links.new(e.links[0].from_socket, A_)
    else: A_.default_value = e.default_value
    nt.links.new(a.outputs["Color"], C_); nt.links.new(S_, e); o = next(q for q in nt.nodes if q.type == "OUTPUT_MATERIAL"); g = nt.nodes.new("ShaderNodeNewGeometry"); t = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader"); s0 = o.inputs["Surface"].links[0].from_socket   # como en el motor: las caras de espaldas no se dibujan
    nt.links.new(g.outputs["Backfacing"], mx.inputs[0]); nt.links.new(s0, mx.inputs[1]); nt.links.new(t.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs["Surface"]); return m
def posar(h, n, s):
    """Vertices y normales de un nivel en una pose (mezcla lineal de dos huesos), con los pies en el piso."""
    M = pose_huesos(h, s); V, A, B_, w = n["V"], n["A"], n["B"], n["W"][:, None]; f = lambda i, v: np.einsum("nij,nj->ni", M[i, :3, :3], v); D = w * (f(A, V) + M[A, :3, 3]) + (1 - w) * (f(B_, V) + M[B_, :3, 3]); F = n["F"].reshape(-1); N = n["N"].reshape(-1, 3); wf = w[F]; N = _u(wf * f(A[F], N) + (1 - wf) * f(B_[F], N)); D[:, 2] -= D[:, 2].min(); return D, N.reshape(-1, 3, 3)
def escena(L, archivo, res, ancho=None, centro=(0, 0, .9), dist=None, fov=None, muestras=16, elev=4, az=0, sol=3.4, luz=(50, 0, -38)):
    """L: [(objeto, matriz)]. Ortografica de 'ancho' metros, o en perspectiva desde 'dist' metros con 'fov' grados."""
    e = bpy.context.scene; e.render.engine = "CYCLES"; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); e.collection.objects.link(cam); c = Vector(centro); a, b = math.radians(elev), math.radians(az); d = Vector((math.sin(b) * math.cos(a), -math.cos(b) * math.cos(a), math.sin(a)))
    if ancho: cam.data.type = "ORTHO"; cam.data.ortho_scale = ancho; cam.location = c + d * 14
    else: cam.data.angle = math.radians(fov); cam.location = c + d * dist
    cam.data.clip_start = .02; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); e.camera = cam; li = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); li.data.energy = sol; li.data.angle = .02; li.rotation_euler = [math.radians(x) for x in luz]; e.collection.objects.link(li)
    vis = {o.name for o, _ in L}
    for o, M in L: o.matrix_world = M
    for q in bpy.data.objects: q.hide_render = q.name not in vis and q not in (cam, li)
    w = e.world; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.56, .63, .72, 1); bg.inputs[1].default_value = .85; e.render.resolution_x, e.render.resolution_y = res; e.cycles.samples = muestras; e.cycles.use_denoising = True; e.view_settings.view_transform = "AgX"; e.view_settings.look = "None"; e.render.filepath = archivo; e.render.image_settings.file_format = "JPEG"; e.render.image_settings.quality = 90; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(cam); bpy.data.objects.remove(li)
def _vista(h, k, s=None, giro=0.0, t=(0, 0, 0), zmin=None):
    n = h.niv[k]; V, N = posar(h, n, s) if s else (None, None)
    if zmin is not None: q = n["V"][n["F"]][:, :, 2].min(1) > zmin; n = dict(n, F=n["F"][q], N=n["N"][q], U=n["U"][q], ao=n["ao"][q], M=[m for m, x in zip(n["M"], q) if x])
    o = objeto(f"{h.id}_v", n, h.tinte, V, N); [con_ao(m) for m in o.data.materials]; return o, Matrix.Translation(t) @ Matrix.Rotation(math.radians(giro), 4, "Z")
def camina(ph, v=1.35): return P.pose_paso(ph, v)
def ver(ids, archivo, k=0, res=None, muestras=14):
    """Una fila por persona: frente, tres cuartos, espalda, dos momentos del paso, sentada."""
    B.limpiar(); _tin.clear(); L = []; an, al = 1.0, 2.06
    for f, i in enumerate(ids):
        h = Hecha(i); y = -f * al
        for c, (s, g) in enumerate(((None, 180), (None, 145), (None, 0), (camina(.24), 125), (camina(.02), 100), (camina(.62), 30), (P.pose_sentado(), 130))): L.append(_vista(h, k, s, g, ((c - 3) * an, 0, y)))
    n = len(ids); escena(L, archivo, res or (1960, round(1960 * (al * n + .1) / 7.1)), ancho=7.1 if 7.1 >= al * n + .1 else al * n + .1, centro=(0, 0, .95 - (n - 1) * al / 2), muestras=muestras)
def caras(ids, archivo, cols=4, k=0, muestras=24):
    """Caras de cerca: de frente y tres cuartos."""
    B.limpiar(); _tin.clear(); L = []; a = .36; n = len(ids) * 2; fi = -(-n // cols)
    for q, i in enumerate(ids):
        h = Hecha(i)
        for g, gi in enumerate((180, 143)): j = q * 2 + g; L.append(_vista(h, k, None, gi, ((j % cols - (cols - 1) / 2) * a, 0, -(j // cols) * a - h.ojos[2] + .02), h.ojos[2] - .19))
    escena(L, archivo, (cols * 480, fi * 480), ancho=max(cols, fi) * a, centro=(0, 0, -(fi - 1) * a / 2), muestras=muestras)
def cerca(ids, archivo, muestras=20, giros=(172, 140, 20, 200), pasos=(None, .24, .12, None), res=(1600, 900), alto=1.55, dist=2.5):
    """Como se ven desde un auto: en perspectiva a unos dos metros, una al lado de la otra."""
    B.limpiar(); _tin.clear(); n = len(ids); L = [_vista(Hecha(i), 0, camina(p) if p is not None else None, g, ((q - (n - 1) / 2) * .72, 0, 0)) for q, (i, g, p) in enumerate(zip(ids, (giros * n)[:n], (pasos * n)[:n]))]; escena(L, archivo, res, centro=(0, 0, 1.0), dist=dist, fov=72, muestras=muestras, elev=9)
def lejos(ids, archivo, muestras=12):
    """Los cuatro niveles, uno al lado del otro, parados y caminando."""
    B.limpiar(); _tin.clear(); L = []
    for f, i in enumerate(ids):
        h = Hecha(i)
        for k in range(4): L += [_vista(h, k, None, 150, ((k * 2 - 3.5) * .86, 0, -f * 2.06)), _vista(h, k, camina(.24), 115, ((k * 2 - 2.5) * .86, 0, -f * 2.06))]
    n = len(ids); escena(L, archivo, (1960, round(1960 * (2.06 * n + .1) / 7.0)), ancho=max(7.0, 2.06 * n + .1), centro=(0, 0, .95 - (n - 1) * 1.03), muestras=muestras)

# ================================================================ tiras y tornos livianos ================================================================
def suaves(V, F, filo=50):
    """Normales por esquina de una malla suelta: suaves salvo en los filos."""
    g, n = _abanicos(V, F, filo); a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); N = np.zeros((g.max() + 1, 3)); np.add.at(N, g.reshape(-1), np.repeat(n * a[:, None], 3, 0)); return _u(N)[g]
def barrido(S, m, cerrada=False, filo=50, desde=None):
    """Malla entre secciones (n, k, 3) seguidas. m: (material, region), o uno por franja. desde: punto (o puntos) al que las caras dan la espalda."""
    S = np.asarray(S, float); n, k = S.shape[:2]; I = np.arange(n if cerrada else n - 1)[:, None]; J = np.arange(k - 1)[None]; g = lambda i, j: (i % n) * k + j; Q = np.stack([g(I, J), g(I, J + 1), g(I + 1, J + 1), g(I + 1, J)], -1).reshape(-1, 4); i, j = [x.reshape(-1) for x in np.broadcast_arrays(I, J)]; c = S.mean(1)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([c, c[:1]]), axis=0), axis=1))]); w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S[n // 2], axis=0), axis=1))]); uv = np.stack([np.stack([L[i], w[j]], -1), np.stack([L[i], w[j + 1]], -1), np.stack([L[i + 1], w[j + 1]], -1), np.stack([L[i + 1], w[j]], -1)], 1)
    ms = m if isinstance(m, list) else [m] * (k - 1); F = np.concatenate([Q[:, (0, 1, 2)], Q[:, (0, 2, 3)]]); U = np.concatenate([uv[:, (0, 1, 2)], uv[:, (0, 2, 3)]]); M = [ms[x] for x in j] * 2; return _cerrar(S.reshape(-1, 3), F, U, M, filo, desde)
def _cerrar(V, F, U, M, filo=50, desde=None):
    _, a, b = np.unique(np.round(V, 6), axis=0, return_index=True, return_inverse=True); V = V[a]; F = b.reshape(-1)[F]; T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); q = np.linalg.norm(n, axis=1) > 1e-10; F, U, n, T = F[q], U[q], n[q], T[q]; M = [x for x, y in zip(M, q) if y]
    s = np.sum(n * (T.mean(1) - np.asarray(desde, float))) if desde is not None else np.sum(T[:, 0] * n)   # sin 'desde' tiene que ser cerrada: manda el volumen
    if s < 0: F = F[:, ::-1]; U = U[:, ::-1]
    return V, F, suaves(V, F, filo), U, M
def torneado(perfil, m, lados, p=(0, 0, 0), z=(0, 0, 1), x=None, esc=(1, 1), filo=40, desde=None):
    """Torno liviano: perfil [(radio, altura)...] alrededor del eje z que pasa por p."""
    R = P.hacia(z, x); a = np.arange(lados) * TAU / lados; q = np.asarray(perfil, float); S = np.stack([q[None, :, 0] * np.cos(a)[:, None] * esc[0], q[None, :, 0] * np.sin(a)[:, None] * esc[1], np.broadcast_to(q[None, :, 1], (lados, len(q)))], -1) @ R.T + np.asarray(p, float); return barrido(S, m, True, filo, desde)
def cajita(p, h, m, R=None, afina=1.0, filo=30):
    """Caja de semilados h alrededor de p; afina: cuanto se achica la tapa de arriba."""
    R = np.eye(3) if R is None else np.asarray(R, float); c = np.array([(x * h[0] * (afina if z > 0 else 1), y * h[1] * (afina if z > 0 else 1), z * h[2]) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]) @ R.T + np.asarray(p, float); Q = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]); u = np.array([(0, 0), (1, 0), (1, 1), (0, 1)]) * 2 * np.median(h); return _cerrar(c, np.concatenate([Q[:, (0, 1, 2)], Q[:, (0, 2, 3)]]), np.concatenate([np.tile(u[[0, 1, 2]], (6, 1, 1)), np.tile(u[[0, 2, 3]], (6, 1, 1))]), [m] * 12, filo)
def _guia(C, P_, n, cerrada=False, curva=.07):
    """Camino de n tramos apoyado en el campo, mas cortos donde dobla."""
    P_ = np.asarray(P_, float); P_ = np.concatenate([P_, P_[:1]]) if cerrada else P_; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]); t = np.linspace(0, d[-1], 61); Q = C.pegar(np.stack([np.interp(t, d, P_[:, i]) for i in range(3)], 1), 8)
    T = np.diff(Q, axis=0); l = np.linalg.norm(T, axis=1); T = T / np.maximum(l, 1e-9)[:, None]; g = np.arccos(np.clip((T[1:] * T[:-1]).sum(1), -1, 1)); g = np.convolve(np.pad(g, 2), np.ones(5) / 5, "valid"); g = (np.concatenate([[0], g]) + np.concatenate([g, [0]])) / 2; d = np.concatenate([[0], np.cumsum(l + curva * g)]); t = np.linspace(0, d[-1], n + 1); L = C.pegar(np.stack([np.interp(t, d, Q[:, i]) for i in range(3)], 1), 4); return L[:-1] if cerrada else L
def sobre(C, P_, ancho, alto, m, n, cerrada=False, filo=50, hunde=.004, canto=.9):
    """Tira de tela apoyada en un campo: n tramos, tres caras (canto, frente, canto). ancho: numero o uno por punto de P_."""
    L = _guia(C, P_, n, cerrada); q = len(L); N = C.normal(L, .006); T = _u(np.roll(L, -1, 0) - np.roll(L, 1, 0)) if cerrada else _u(np.gradient(L, axis=0)); W = _u(np.cross(N, T)); a = np.broadcast_to(np.interp(np.linspace(0, 1, q), np.linspace(0, 1, np.size(ancho)), np.atleast_1d(np.asarray(ancho, float))) / 2, (q,))[:, None]
    b = [C.pegar(L + W * a * s, 3, .012) for s in (-1, 1)]; nb = [C.normal(x, .006) for x in b]; h = np.full((q, 1), float(alto)); j = np.arange(q if cerrada else q - 1); lo = lambda e: b[e] * canto + L * (1 - canto) + nb[e] * h
    for _ in range(5):   # donde la tela se curva, la cuerda entre dos puntos no tiene que quedar abajo
        d = np.max([np.maximum(0, .45 * alto - C((S := lo(e))[j] * t + S[(j + 1) % q] * (1 - t))) for e in (0, 1) for t in (.3, .5, .7)], axis=0); u = np.zeros(q); np.maximum.at(u, j, d); np.maximum.at(u, (j + 1) % q, d); h += u[:, None] * .7
    S = np.stack([b[0] - nb[0] * hunde, lo(0), lo(1), b[1] - nb[1] * hunde], 1); return barrido(S, m, cerrada, filo, L.mean(0) - N.mean(0) * .3 if not cerrada else L.mean(0))
def manto(C, F_, m, alto=.004, hunde=.003, filo=50):
    """Paño apoyado en un campo. F_: filas (n, k, 3) de puntos; el borde se hunde en la tela de abajo."""
    F_ = np.asarray(F_, float); n, k = F_.shape[:2]; q = C.pegar(F_.reshape(-1, 3), 8); N = C.normal(q, .006); q, N = q.reshape(n, k, 3), N.reshape(n, k, 3); S = q + N * alto; bo = lambda a, b: (a - b * hunde)[:, None]; S = np.concatenate([bo(q[:, 0], N[:, 0]), S, bo(q[:, -1], N[:, -1])], 1); q = np.concatenate([q[:, :1], q, q[:, -1:]], 1); N = np.concatenate([N[:, :1], N, N[:, -1:]], 1); S = np.concatenate([(q[0] - N[0] * hunde)[None], S, (q[-1] - N[-1] * hunde)[None]]); return barrido(S, m, False, filo, F_.reshape(-1, 3).mean(0) - N.reshape(-1, 3).mean(0) * .3)
def soga(P_, r, m, lados=5, cerrada=False, puntas=True):
    """Tubo liviano por los puntos P_."""
    P_ = np.asarray(P_, float); n = len(P_); r = np.broadcast_to(np.asarray(r, float), (n,)); T = _u(np.roll(P_, -1, 0) - np.roll(P_, 1, 0)) if cerrada else _u(np.gradient(P_, axis=0)); u = P.hacia(T[0])[:, 0]; S = []
    for i in range(n): u = _u(u - T[i] * (u @ T[i])); v = np.cross(T[i], u); a = np.arange(lados + 1) * TAU / lados; S.append(P_[i] + (np.cos(a)[:, None] * u + np.sin(a)[:, None] * v) * r[i])
    S = np.array(S)
    if not cerrada and puntas: S = np.concatenate([np.broadcast_to(P_[0], (1, lados + 1, 3)), S, np.broadcast_to(P_[-1], (1, lados + 1, 3))])
    return barrido(S, m, cerrada, 60)

# ================================================================ cuerpo y ropa ================================================================
def _campos(f, G, *a, **k):
    """Corre una funcion de ropa de personas.py y se queda solo con los campos que devuelve, sin hacer las mallas pesadas."""
    g = P.forma; P.forma = lambda *a, **k: []
    try: X = P.Persona("x", G.E); X.k = G.k; return f(X, *a, **k)
    finally: P.forma = g
def pantalon(G, an=1.0, ruedo=1.0, plg=1.0, sem=0, alto=.15):
    r = _campos(P.pantalon, G, "jean", None, sem, an, plg, False, bk=False, alto=alto, ruedo=ruedo); k = G.k; q = [mover(r["muslo_" + h], None, G.J[MUI + i]).mas(mover(r["pierna_" + h], None, G.J[PII + i]), "+", .014 * k) for i, (h, _) in enumerate(LADOS)]; return mover(r["cadera"], None, G.J[0]).mas(q[0].mas(q[1]), "+", .035 * k)
HOMBRE = [(-.150, .188, .126, .152), (-.10, .186, .133, .153), (-.03, .172, .134, .134), (.05, .165, .138, .122), (.14, .170, .134, .126), (.23, .176, .130, .132), (.30, .172, .116, .130), (.355, .150, .088, .112), (.395, .106, .068, .088, 0, -.012), (.43, .064, .056, .064, 0, -.020)]
MUJER = [(-.125, .177, .120, .138), (-.08, .171, .120, .133), (0, .151, .113, .112), (.08, .146, .114, .108), (.15, .152, .118, .114), (.22, .156, .116, .122), (.30, .150, .102, .120), (.355, .132, .080, .104), (.392, .096, .064, .084, 0, -.012), (.428, .060, .054, .062, 0, -.020)]
MUJER_E = MUJER[:-2] + [(.386, .094, .061, .082, 0, -.012), (.432, .042, .038, .046, 0, -.022)]; HOMBRE_E = HOMBRE[:-2] + [(.390, .106, .066, .086, 0, -.012), (.434, .046, .044, .050, 0, -.022)]   # los mismos con el cuello metido en la piel, para escotes y cuellos abiertos
NINO = [(-.135, .160, .114, .124), (-.08, .160, .118, .126), (0, .149, .119, .114), (.10, .146, .117, .110), (.20, .149, .113, .114), (.29, .144, .101, .112), (.345, .126, .079, .098), (.388, .088, .062, .078, 0, -.010), (.422, .058, .052, .060, 0, -.018)]
def escote(G, adelante=.345, ancho=.080, atras=.066):
    """Escote redondo: > 0 donde se ve la piel. adelante: hasta que altura baja la U del frente; ancho y atras: radios en planta alrededor del cuello, todo en unidades del cuerpo."""
    k = G.k; o = G.J[TOR_][2]
    def f(P_):
        x, y, z = np.abs(P_[:, 0]) / k, P_[:, 1] / k + .018, (P_[:, 2] - o) / k; u = np.minimum(y - .010, (z - adelante - np.minimum(1.3, x / ancho) ** 2.4 * (.425 - adelante)) * .8); e = ancho * (1 - np.sqrt((x / ancho) ** 2 + (y / np.where(y > 0, .085, atras)) ** 2)); return np.where(z > .28, np.maximum(u, e), -.05) * k
    return f
def _holgar(G, R, sobre, m):
    """Ensancha las filas (z, medio ancho, frente, fondo) desde la cintura para que la prenda quede m por fuera del campo 'sobre'."""
    k = G.k; a = np.arange(24) * TAU / 24; D = np.stack([np.cos(a), np.sin(a), 0 * a], 1); L = []
    for z, w, f, b, *r in R:
        if z < .06:
            q = sobre.salir(np.tile((0, 0, G.J[TOR_][2] + z * k), (24, 1)), D, .4) / k; q = q[:, :2]; w, f, b = max(w, np.abs(q[:, 0]).max() + m), max(f, q[:, 1].max() + m), max(b, -q[:, 1].min() + m); e = np.sqrt((q[:, 0] / (w - m * .6)) ** 2 + (q[:, 1] / np.where(q[:, 1] > 0, f - m * .6, b - m * .6)) ** 2).max(); w, f, b = [x * max(1, 1 + (e - 1) * .8) for x in (w, f, b)]
        L.append((z, w, f, b, *r))
    return L
def torso(G, filas, busto=0.0, barriga=0.0, eng=0.0, plg=1.0, sem=2, base=None, largo=None, hueco=0.0, sobre=None, aire=.007, extra=None):
    """Torso vestido: secciones en unidades del cuerpo desde la cintura, hombros, busto, panza y pliegues. largo: donde termina abajo; hueco: cuanto entra el ruedo; sobre: pantalon que tiene que quedar adentro."""
    k = G.k; h = G.hombro; base = base or (.156 if filas is MUJER else .181); T = Campo(); R = []
    for z, a, f, b, *r in filas: ba = barriga * math.exp(-((z - .01) / .11) ** 2); w = 1 + (h / base - 1) * float(paso(.05, .28, z) * (1 - paso(.36, .43, z))); R.append((z, a * w + ba * .35, f + ba, b + ba * .1, *r))
    if largo is not None: z0 = R[0][0]; R = [r for r in R if r[0] > largo + .02]; R = [(largo, *[np.interp(largo, [z0, R[0][0]], [filas[0][j], R[0][j]]) for j in (1, 2, 3)])] + R
    if sobre is not None: R = _holgar(G, R, sobre, aire - eng)
    T.loft(P.esc(k, R))
    for _, s in LADOS:
        T.cono((.048 * k * s, -.020 * k, .406 * k), ((h - .026) * k * s, -.012 * k, .351 * k), .047 * k, .047 * k, k=.04)
        if busto: T.elip((.062 * k * s, .080 * k, .205 * k), (.062 * k * busto, .052 * k * busto, .060 * k * busto), k=.035)
    if eng: T.engordar(eng * k)
    T.arruga((0, 0, R[0][0] * k + .07 * k), (.24, .22, .09), (5, 5, 20), .0100 * plg, 1, sem); T.arruga((0, 0, .12), (.25, .25, .15), (6, 6, 12), .007 * plg, 1, sem + 6)
    for _, s in LADOS: T.arruga((.15 * k * s, .03, .26 * k), (.07, .11, .10), (12, 9, 20), .008 * plg, 1, sem + 31 + s)
    if extra: extra(T)
    if hueco: z = R[0]; hu = ((0, 0, z[0] * k), ((z[1] + eng - .010) * k, (min(z[2], z[3]) + eng - .010) * k, hueco * k)); T.elip(*hu, "-", .004)
    T = mover(T, None, G.J[TOR_]); T.hueco = bola(np.array(hu[0]) + G.J[TOR_], hu[1]) if hueco else None; T.ruedo = z[0] * k + G.J[TOR_][2] if hueco else None; return T   # el hueco del ruedo queda anotado para poder cortarlo de lejos
def mangas(G, tipo="elastico", an=1.0, plg=1.0, sem=0, largo=.165, hombro=1.0, puno=.041):
    """Un campo por manga, en el mundo. tipo: corta, codo (arremangada), camisa, elastico o recta (saco)."""
    k = G.k; R = []; g = lambda *v: [x * an * k for x in v]
    for i, (q, s) in enumerate(LADOS):
        if tipo == "corta":
            C = Campo(); C.loft([(z * k, *g(a, f, b)) for z, a, f, b in ((-.21, .0545, .0590, .0590), (-.165, .0530, .0575, .0575), (-.10, .0510, .0550, .0550), (-.04, .0490, .0530, .0530), (0, .0470 * hombro, .0490 * hombro, .0490 * hombro))]); C.esfera((0, 0, 0), .0475 * an * hombro * k, k=.012); C.arruga((0, 0, -.10), (.10, .10, .08), (8, 8, 20), .008 * plg, 1, 53 + s + sem); C.plano((0, 0, -largo * k), (0, 0, -1), "-", .002); hu = ((0, 0, -largo * k), g(.047, .051, .022)); C.elip(*hu, "-", .003)
        else:
            C = P.tramo(.285 * k, .0480 * an * hombro * k, .0510 * an * k, [(.12, *g(.0525, .0570, .0570)), (.5, *g(.0525, .0560, .0560)), (.85, *g(.0510, .0530, .0530))]); C.arruga((0, .04, -.255 * k), (.08, .06, .08), (9, 9, 34), .0095 * plg, 1, 51 + s + sem); C.arruga((0, 0, -.13), (.10, .10, .12), (9, 9, 20), .0075 * plg, 1, 53 + s + sem)
            if tipo == "codo": D = P.tramo(.082 * k, .0500 * an * k, .0480 * an * k, [(.5, *g(.0495, .0510, .0510))], ext=-.004 * k); D.toro((0, 0, -.072 * k), .0445 * an * k, .0080 * k, k=.003); D.toro((0, 0, -.087 * k), .0435 * an * k, .0080 * k, k=.003); D.arruga((0, 0, -.05), (.08, .08, .05), (12, 12, 44), .004 * plg, 1, 3 + s + sem); hu = ((0, 0, -.098 * k), g(.041, .043, .016)); D.elip(*hu, "-", .003)
            else:
                if tipo == "elastico": D = P.tramo(.25 * k, .0505 * an * k, .034 * k, [(.12, *g(.050, .051, .050)), (.45, *g(.046, .048, .047)), (.74, *g(.0415, .043, .043)), (.80, .035 * k, .037 * k, .037 * k), (.92, .0320 * k, .0345 * k, .0345 * k)], ext=.006 * k); fo, zp = 1, -.256
                elif tipo == "camisa": D = P.tramo(.25 * k, .0505 * an * k, .037 * k, [(.12, *g(.050, .051, .050)), (.45, *g(.045, .047, .046)), (.72, *g(.040, .042, .042)), (.79, .0365 * k, .0390 * k, .0390 * k), (.92, .0355 * k, .0380 * k, .0380 * k)], ext=.012 * k); fo, zp = 1, -.262
                else: D = P.tramo(.25 * k, .0505 * an * k, puno * k, [(.12, *g(.0500, .0515, .0505)), (.45, *g(.0465, .0490, .0480)), (.75, (puno + .0030) * k, (puno + .0045) * k, (puno + .0040) * k), (.95, puno * k, (puno + .002) * k, (puno + .002) * k)], ext=.004 * k); fo, zp = .55, -.254
                D.arruga((0, .03, -.04), (.08, .06, .06), (9, 9, 34), .0085 * plg, 1, 61 + s + sem); D.arruga((0, 0, -.160 * k), (.08, .08, .050), (8, 8, 42), .0095 * plg * fo, 1, 63 + s + sem); hu = ((0, 0, zp * k - .004), (.031 * k, .034 * k, .018 * k)); D.elip(*hu, "-", .003)
            C.mas(mover(D, None, (0, 0, -.285 * k)), "+", .014 * k); hu = (np.array(hu[0]) + (0, 0, -.285 * k), hu[1])
        C = G.brazo(i, C); C.hueco = bola(*hu, .003, _ry(-s * A_MOD), G.Jm[3 + i]); R.append(C)   # el hueco del puño, anotado
    return R
def chaleco(G, sobre=None, eng=.013, largo=-.12, barriga=0.0, filas=None, sisa=(.052, .080, .088), sem=12, plg=.5, corre=.012, **a):
    """Torso sin mangas: el saco de un chaleco con las sisas abiertas."""
    k = G.k; V = torso(G, filas or HOMBRE, barriga=barriga, eng=eng, plg=plg, sem=sem, largo=largo, hueco=.04, sobre=sobre, aire=eng + .004, **a)
    for i, (_, s) in enumerate(LADOS): V.elip(G.Jm[3 + i] + np.array((corre * s, -.002, -.022)) * k, [x * k for x in sisa], "-", .008)
    return V
def bola(c, r, m=.003, Q=np.eye(3), o=(0, 0, 0)):
    """> 0 adentro de un elipsoide (y hasta m por fuera): para cortar justo en el borde la pared de un agujero ya tallado. Q y o: su marco en el mundo."""
    c, r = np.asarray(c, float), np.asarray(r, float)
    def f(V): q = ((V - o) @ Q - c) / r; a, b = np.linalg.norm(q, axis=1), np.linalg.norm(q / r, axis=1); return m - a * (a - 1) / np.maximum(b, 1e-9)
    return f
def sisas(G, sisa=(.052, .080, .088), corre=.012): return [bola(G.Jm[3 + i] + np.array((corre * s, -.002, -.022)) * G.k, np.array(sisa) * G.k) for i, (_, s) in enumerate(LADOS)]   # las mismas de chaleco
def bajo_sisa(G, tp, corre=.012, m=.052):
    """Recorte tp de la camisa que deja una franja de m por adentro de la sisa: de lejos no se tiene que ver el fondo entre el chaleco y la manga."""
    L = sisas(G, (.052 + m, .080 + m, .088 + m), corre); return lambda P_: np.where(np.max([g(P_) for g in L], axis=0) > 0, -1.0, tp(P_))
def cortar_piernas(G, A, z, an=1.0, hueco=.030):
    """Corta un pantalon a la altura z (unidades del cuerpo) y ahueca las bocas."""
    k = G.k; A.plano((0, 0, z * k), (0, 0, -1), "-", .003)
    for i, (_, s) in enumerate(LADOS): A.elip((G.J[MUI + i][0] + .004 * s, .004 * k, z * k), (.066 * an * k, .070 * an * k, hueco * k), "-", .003)
    return A
def vestir(T, M, k=.034): T.mas(M[0], "+", k).mas(M[1], "+", k); T.huecos = [c.hueco for c in (T, *M) if getattr(c, "hueco", None)]; return T
def brazos(G, an=1.0, e=1.0, g=1.20, cierra=(1.15, 1.15), abre=0.0, desnudo=True):
    """Piel de los dos brazos con sus manos, en un solo campo."""
    k = G.k; R = []
    for i, (q, s) in enumerate(LADOS):
        A = P.antebrazo_piel(k, s, an); A = P.brazo_piel(k, s, an).mas(mover(A, None, (0, 0, -.285 * k)), "+", .012) if desnudo else mover(A.engordar(-.0045 * k).plano((0, 0, -.200 * k), (0, 0, 1), "-"), None, (0, 0, -.285 * k)); M = P.mano_campo(s, .985 * k * e, g, abre, cierra[i]); f = 1 if desnudo else .80; M.loft([(-.012, .021 * k, .0285 * k, .0285 * k), (.012, .0215 * k * (f + 1) / 2, .0285 * k * (f + 1) / 2, .0285 * k * (f + 1) / 2), (.045, .0225 * k * f, .0285 * k * f, .0285 * k * f)], k=.008); R.append(G.brazo(i, A.mas(mover(M, None, (0, 0, -.535 * k)), "+", .006)))
    return R[0].mas(R[1])
def peso_mano(G): S = [(G.Jm[3 + i], _ry(-s * A_MOD) @ (0, 0, -1.)) for i, (_, s) in enumerate(LADOS)]; return lambda V: np.max([.12 + .85 * paso(.50 * G.k, .56 * G.k, (V - o) @ d) * (np.sign(V[:, 0]) == np.sign(o[0])) for o, d in S], axis=0)
def poner_brazos(G, tapas=(), tris=(500, 120), mr=("piel", PIEL), **a): C = brazos(G, **a); ig = len(set(a.get("cierra", (1, 1)))) == 1; return G.poner("brazos", C, .0026, tris, mr, tapa=[dentro(t, .009 if a.get("desnudo", True) else .003) for t in tapas], tapa1=[dentro(t, .0015) for t in tapas], sim=ig, peso=peso_mano(G), en=.0016)
def calzado(G, tipo="zapatilla", e=1.0):
    """Los dos zapatos en un campo; devuelve (campo, alto de la suela)."""
    k = G.k * e; z0 = -.082 * G.k; R = []; su = dict(zapatilla=.024, zapato=.013, bota=.020, chata=.009)[tipo]
    for i, (q, s) in enumerate(LADOS):
        C = Campo(); E_ = lambda c, r, **a: C.elip(tuple(x * k for x in c), tuple(x * k for x in r), **a)
        if tipo == "zapatilla": E_((0, -.024, -.036), (.036, .043, .050)); E_((-.002 * s, .055, -.045), (.039, .085, .040), k=.02); E_((-.007 * s, .130, -.056), (.0445, .062, .0285), k=.022); C.loft([(-.06 * k, .036 * k, .046 * k, .046 * k), (-.02 * k, .036 * k, .044 * k, .046 * k), (.006 * k, .037 * k, .040 * k, .047 * k)], k=.02); E_((0, .046, -.006), (.020, .012, .030), k=.008, rot=(38, 0, 0)); a, b, w, x0, y0 = .068, .198, .0500, .0405, .055
        elif tipo == "bota": E_((0, -.024, -.034), (.040, .047, .054)); E_((-.002 * s, .055, -.042), (.0425, .088, .045), k=.02); E_((-.007 * s, .134, -.050), (.0480, .064, .0350), k=.022); C.loft([(-.06 * k, .041 * k, .048 * k, .050 * k), (-.02 * k, .041 * k, .046 * k, .049 * k), (.05 * k, .042 * k, .044 * k, .049 * k)], k=.02); a, b, w, x0, y0 = .072, .202, .0530, .0430, .055
        elif tipo == "chata": E_((0, -.026, -.044), (.0315, .0400, .040)); E_((-.002 * s, .050, -.054), (.0335, .080, .0310), k=.02); E_((-.006 * s, .122, -.0655), (.0395, .066, .0175), k=.022); C.loft([(-.06 * k, .031 * k, .038 * k, .042 * k), (-.02 * k, .0310 * k, .038 * k, .040 * k), (.02 * k, .0305 * k, .036 * k, .038 * k)], k=.02); a, b, w, x0, y0 = .064, .186, .0420, .0350, .055
        else: E_((0, -.024, -.040), (.0345, .0430, .046)); E_((-.002 * s, .052, -.050), (.0365, .084, .0350), k=.02); E_((-.006 * s, .138, -.0615), (.0400, .072, .0215), k=.022); C.loft([(-.06 * k, .034 * k, .043 * k, .044 * k), (-.02 * k, .034 * k, .042 * k, .044 * k), (.000 * k, .035 * k, .039 * k, .045 * k)], k=.02); a, b, w, x0, y0 = .068, .212, .0435, .0375, .055
        C.abrir(); C.elip((0, (-a + .052) * k, z0), (x0 * k, .052 * k, .3)); C.elip((-.007 * s * k, (b - .098) * k, z0), (w * k, .098 * k, .3), k=.03 * k); C.plano((0, 0, z0 + su * k), (0, 0, 1), "-"); C.cerrar("+", .003); C.plano((0, 0, z0), (0, 0, -1), "-"); R.append(mover(C, _rz(-s * math.radians(5)), G.J[PEI + i]))
    return R[0].mas(R[1]), su * k
def uv_pies(G):
    def f(V, F, N):
        c = V[F].mean(1); O = np.zeros((len(F), 3, 2))
        for i, (_, s) in enumerate(LADOS):
            q = (c[:, 0] > 0) == (i == 1)
            if q.any(): O[q] = P.uv_cil(.045, (G.J[PEI + i][0], 0, G.J[PEI + i][2] * .45), (0, 1, 0), (0, 0, -1))(V, F[q], None)
        return O
    return f
def _empeine(G):
    """> 0 en la parte descubierta del pie de un zapato bajo."""
    k = G.k; return lambda V: V[:, 2] - np.interp(V[:, 1] / k, [-.075, -.045, .0, .07, .108, .128, .20], [.066, .056, .034, .030, .038, .080, .14]) * k
def poner_calzado(G, tipo="zapatilla", tapas=(), tris=(220, 64), mr=("cuero_blanco", ACC), suela="plastico_blanco", e=1.0, pinta=(), **a):
    C, su = calzado(G, tipo, e); pinta = [*pinta, (_empeine(G), ("piel", PIEL))] if tipo == "chata" else pinta; return G.poner("calzado", C, .0032, tris, mr, [(lambda V: su - V[:, 2] + .012 * paso(.14, .22, V[:, 1]), (suela, PROPIO)), *pinta], pinta1=[(lambda V: su - V[:, 2], (suela, PROPIO))], tapa=tapas_(tapas, .007), sim=True, uv=uv_pies(G), **a)
def piernas_piel(G, an=1.0):
    """Piernas desnudas hasta el tobillo."""
    k = G.k; g = lambda *v: [x * an * k for x in v]; R = []
    for i, (q, s) in enumerate(LADOS):
        A = P.tramo(.415 * k, .0790 * an * k, .0545 * an * k, [(.10, *g(.0780, .0810, .0830), .004 * k * s), (.30, *g(.0735, .0790, .0790), .004 * k * s, .002 * k), (.62, *g(.0620, .0665, .0640), .002 * k * s, .003 * k), (.86, *g(.0545, .0575, .0540), 0, .002 * k)]); D = Campo(); D.loft([(z * k, *g(a, f, b), x * k * s, y * k) for z, a, f, b, x, y in ((-.42, .0330, .040, .040, 0, 0), (-.385, .0310, .0370, .0370, 0, 0), (-.34, .0300, .0335, .0355, 0, 0), (-.28, .0360, .0340, .0430, 0, 0), (-.21, .0460, .0380, .0560, 0, 0), (-.14, .0525, .0430, .0640, 0, 0), (-.07, .0525, .0490, .0580, 0, 0), (0, .0545, .0560, .0530, 0, .002))]); D.elip((0, .038 * k, -.004 * k), g(.030, .024, .034), k=.02); D.elip((0, .046 * an * k, -.062 * k), g(.018, .012, .024), k=.02); A.mas(mover(D, None, (0, 0, -.415 * k)), "+", .014 * k); R.append(mover(A, None, G.J[MUI + i]))
    return R[0].mas(R[1])
def pollera(G, filas, ondas=(9, .010), sem=0, hueco=.05, plg=1.0, quiebre=.30):
    """Falda en el mundo: filas (altura, medio ancho, frente, fondo) en unidades del cuerpo desde el piso; ondas: (cantidad, alto) de los pliegues que crecen hacia abajo."""
    k = G.k; C = Campo(); C.loft(P.esc(k, filas)); z = min(filas)
    if ondas: C.onda(ondas[0], ondas[1] * k, (z[0] - .1) * k, (z[0] + .02) * k, quiebre * k, 1.0, .6 + sem)
    C.arruga((0, 0, (z[0] + .16) * k), (.3, .3, .25), (5, 5, 5), .010 * plg, 0, sem + 3); C.elip((0, 0, z[0] * k), ((z[1] - .014) * k, (min(z[2], z[3]) - .014) * k, hueco * k), "-", .004); return C
def cuello(T, G, m, a=.058, b=.058, c=(0, -.024), alto=.032, ala=.030, punta=.030, abre=10, n=(12, 7), sube=0.0):
    """Cuello de camisa apoyado en la tela: sube alrededor del cuello y se dobla hacia afuera, con puntas adelante."""
    k = G.k; O = G.J[TOR_]; L = []
    for nn, pocos in zip(n, (False, True)):
        A = np.radians(abre + (360 - 2 * abre) * np.arange(nn + 1) / nn); d = np.stack([np.sin(A), np.cos(A), np.zeros(nn + 1)], 1); w = np.minimum(np.arange(nn + 1), nn - np.arange(nn + 1)) / nn; p = np.maximum(0, 1 - w / .12); f = np.cos(A); Z = lambda P_: T.rayo(np.column_stack([P_[:, :2], np.full(len(P_), O[2] + .75)]), (0, 0, -1))[:, 2]
        P0 = np.column_stack([c[0] * k + a * k * d[:, 0], c[1] * k + b * k * d[:, 1], np.zeros(nn + 1)]); z0 = Z(P0); z0 = np.convolve(np.pad(z0, 1, mode="edge"), (.25, .5, .25), "valid"); h = alto * k * (1.05 - .22 * f); P1 = P0 + d * ((ala + punta * p)[:, None] * k) * (1, .9, 0) + np.column_stack([np.zeros(nn + 1), .010 * k * p, np.zeros(nn + 1)]); z1 = np.maximum(Z(P1), z0 + h - (.036 + .040 * p) * k); q = lambda P_, z: np.column_stack([P_[:, :2], z])
        S = [q(P0 - d * .002, z0 - .006), q(P0, z0 + h), q(P0 + d * .008, z0 + h - .001), q(P1 + d * (sube * pocos * .4), z1 + .006 + sube * pocos), q(P1 - d * .003, z1 - .004)]; S = np.stack([*(S[:2] + S[3:] if pocos else S), *([q(P0 + d * .005, z0 + h * .55)] if abre > 5 else [])], 1); L.append([barrido(S, m, False, 50, (c[0] * k, c[1] * k, O[2] + .36 * k))])
    G.fijo("cuello", *L); G.nuca = float((z0 + h)[nn // 2]) - .010   # hasta donde el cuello de la prenda tapa la nuca
def clase_de(G, V): return next((c.get("clase", "cuerpo") for c in G.capas if c.get("C") is V), "cuerpo")   # lo que va cosido a una prenda se mueve igual que ella
def cinto(G, z, ancho, mr=("cuero_blanco", ACC)): k = G.k; return (P.banda(G.J[TOR_][2] + z * k, ancho) + [lambda P_: .25 * k - P_[:, 0], lambda P_: .25 * k + P_[:, 0]], mr)   # cinturon pintado sobre la tela (sin tocar las mangas)
def abertura(G, z, w, y=.015):
    """Zona del frente entre dos bordes: medio ancho w (unidades del cuerpo) interpolado en las alturas z desde la cintura. Negativo = cerrado."""
    k = G.k; o = G.J[TOR_][2]; f = lambda P_: np.interp((P_[:, 2] - o) / k, z, w) * k; return [lambda P_: f(P_) - P_[:, 0], lambda P_: f(P_) + P_[:, 0], lambda P_: P_[:, 1] - y * k]
def frente(C, G, P_): """Puntos (x, z) en unidades del cuerpo desde la cintura, apoyados en el frente."""; P_ = np.asarray(P_, float) * G.k; o = G.J[TOR_][2]; return C.rayo(np.column_stack([P_[:, 0], np.full(len(P_), .5), P_[:, 1] + o]), (0, -1, 0))
def vista(G, V, w, m, z0=None, z1=.428, hondo=.024, n=10):
    """El dobladillo de adentro de una prenda abierta: tapa la rendija entre el borde y lo que va debajo. w: (alturas, medios anchos) de la abertura."""
    z0 = V.limites(0)[0][2] if z0 is None else z0; zz = np.linspace(z0, z1, n); L = []
    for s in (-1, 1):
        I = frente(V, G, np.stack([s * np.maximum(np.interp(zz, *w), .001), zz], 1)); I = I[np.abs(V(I)) < .003]
        if z1 > .4: q = V.rayo(np.column_stack([np.full(3, s * w[1][-1] * G.k), I[-1, 1] - np.array([.018, .036, .054]) * G.k, np.full(3, G.J[CAB_][2] + .12 * G.k)]), (0, 0, -1)); I = np.concatenate([I, q[(np.abs(V(q)) < .003) & (q[:, 1] > -.05 * G.k) & (q[:, 2] > I[-1, 2] - .01)]])   # arriba del hombro, casi plano, se lo busca desde el cielo
        N = V.normal(I, .008); L.append(barrido(np.stack([I + N * .0002, I - N * hondo], 1), m, False, 70, I.mean(0) + (s * .3, 0, 0)))
    G.fijo("vista", L, [], clase=clase_de(G, V))
def solapas(G, V, zb=.10, m=("traje_blanco", EXT), an=.040, w=None, alto=.005):
    """Solapas de saco: dos paños que acompañan la abertura del cuello hasta el boton."""
    k = G.k; L = []
    for n in (5, 3):
        R = []
        for s in (-1, 1):
            t = np.linspace(0, 1, n); z = zb + (.375 - zb) * t; x0 = np.array([np.interp(q, *w) for q in z]); b = an * np.interp(t, [0, .15, .72, .80, 1], [.15, .45, 1.0, .72, .60]); I = frente(V, G, np.stack([s * np.maximum(x0, .001), z], 1)); D = frente(V, G, np.stack([s * (x0 + b), z - .004], 1)); NI, ND = V.normal(I, .006), V.normal(D, .006); S = np.stack([I - NI * .006, I + NI * .003, D + ND * alto, D - ND * .003], 1); R.append(barrido(S, m, False, 45, I.mean(0) - (0, .3, 0)))
        L.append(R)
    G.fijo("solapas", *L, clase=clase_de(G, V))

# ================================================================ cabeza ================================================================
def _parpado(R, de=0.0, arriba=0.0):
    """Abertura del ojo, la misma almendra que personas.py: funciones > 0 adentro, para los dos lados. arriba: sube el arco de arriba esos milimetros."""
    m = _Mm(R); k = R["ojo"]; o = P.ojo_centro(R, 1); w, hu, hd = [x * m.e for x in (13.6 * k + de, 5.0 * k * R["abierto"] + de + arriba, 4.5 * k * R["abierto"] + de)]; ru, rd = (w * w + hu * hu) / (2 * hu), (w * w + hd * hd) / (2 * hd); a = math.radians(R["tilt"]); c, s = math.cos(a), math.sin(a)
    def loc(P_): x, z = np.abs(P_[:, 0]) - o[0], P_[:, 2] - o[2]; return x * c + z * s, -x * s + z * c
    def f(P_): x, z = loc(P_); return ru - np.sqrt(x * x + (z - hu + ru) ** 2)
    def g(P_): x, z = loc(P_); return rd - np.sqrt(x * x + (z + hd - rd) ** 2)
    return [f, g, lambda P_: P_[:, 1] - o[1]]
def _borde_ojo(R, a, mas=0.0):
    """Radio (mm) de la abertura del ojo en la direccion a (radianes; 0 = hacia la sien)."""
    k = R["ojo"]; w, hu, hd = 13.6 * k + mas, 5.0 * k * R["abierto"] + mas, 4.5 * k * R["abierto"] + mas; h = np.where(np.sin(a) >= 0, hu, hd); r = (w * w + h * h) / (2 * h); c = h - r; z = np.abs(np.sin(a)); return z * c + np.sqrt(np.maximum(0, z * z * c * c + r * r - c * c))
def _en_ojo(G, C, s, a, r, hondo):
    """Puntos del ojo s en polares (mm) apoyados sobre el parpado cerrado y corridos 'hondo' mm hacia adentro."""
    R = G.R; m = _Mm(R); o = P.ojo_centro(R, s); t = math.radians(R["tilt"]); x, z = r * np.cos(a), r * np.sin(a); x, z = x * math.cos(t) - z * math.sin(t), x * math.sin(t) + z * math.cos(t); q = np.stack([o[0] + s * x * m.e, np.full(len(x), o[1] + .05), o[2] + z * m.e], 1); q = C.rayo(q, (0, -1, 0)); q[:, 1] -= np.broadcast_to(hondo, (len(x),)) * m.e; return q
def cara(G, tapas=(), tris=(900, 236), labio="labios", iris="iris_marron", pestana=1.6, ceja=1.0, mira=(0, 0), oreja=(64, 20), mc=(PELAJE, PELO)):
    """Cabeza y cuello de piel con orejas, ojos, pestañas, cejas y boca. tapas: campos (pelo, ropa, gorros) que esconden partes."""
    R = G.R; m = _Mm(R); p = m.p; C0, _ = P.cabeza_campo(R, False); C = C0.copia(); fino = lambda x, f: x[1] == 1 and f[18] < {P.ESF: 2.5, P.ELI: 6, P.CAD: 0, P.CON: 0}.get(x[0], 0) * m.e or x[1] == 1 and x[0] == P.CON and f[21] < m.r(3) or x[1] == 1 and x[0] == P.CAD and np.concatenate(C.T)[x[2] + 3] < m.r(2); q = [i for i, (x, f) in enumerate(zip(C.I, C.F)) if x[0] != P.ALM and not fino(x, f)]; C.I = [C.I[i] for i in q]; C.F = [C.F[i] for i in q]; C._c = None; ce = p(0, 80, -25); do = lambda V: np.abs(V) * (1, 0, 0) + V * (0, 1, 1)   # C: con los parpados cerrados (el ojo se abre despues con un corte limpio) y sin los surcos finos que una malla liviana no puede mostrar
    f = lambda V: np.exp(-(np.linalg.norm((V - ce) / (m.e * np.array((50, 48, 60))), axis=1) ** 2) * .9); ojo = lambda V: np.exp(-((np.linalg.norm(do(V) - p(31, 80, 0), axis=1) / m.r(19)) ** 2)); ta, hu = [[(lambda V, t=t, d=d: np.minimum(-t(V), -t(V * (-1, 1, 1))) - d) for t, d in L] for L in (tapas, [(t, d if d <= .006 else .002) for t, d in tapas])]; nu = [lambda V: np.where(V[:, 1] < G.J[CAB_][1] - .01 * G.k, G.nuca - .010 - V[:, 2], -1)] if hasattr(G, "nuca") else []; lab = P.labios_2d(R)
    G.poner("cara", C, .0021, tris, ("piel", PIEL), [(lab, (labio, PROPIO)), (_parpado(R), None)], pinta1=[(lab, (labio, PROPIO))], hunde0=[dentro(t, 0) for t, m_ in tapas if m_ <= .006], sim=True, poda=3.6, tapa=ta, tapa1=[*ta, *nu], hunde=hu, peso=lambda V: np.clip(.10 + .90 * np.maximum(f(V), ojo(V)), 0, 1), en=.0020, filo=80, liso=1.2, pega=True, uv=P.uv_cil(m.r(80), p(0, -10, 0)), lo=(-1, -1, G.J[CAB_][2] - .06 * G.k), pinta2=())
    if oreja: O = Campo(); P.oreja(O, R, 1); O.plano(p(57, 0, 0), (-1, 0, 0), "-"); G.poner("orejas", O.mas(O.espejo()), .0015, oreja, ("piel", PIEL), sim=True, tapa=[*ta, dentro(C, .001)], uv=P.uv_cil(m.r(80), p(0, -10, 0)), en=.0015, bulto=False)
    L = [[], []]; k = R["ojo"]; A = np.radians([0, 18, 50, 90, 130, 162, 180, 198, 230, 270, 310, 342])
    for s in (-1, 1):   # lo que se ve del globo: pupila, iris y blanco, justo detras del borde de los parpados
        b = _borde_ojo(R, A); r1, r2 = np.minimum(2.7 * k, b), np.minimum(6.3 * k, b); c = np.array((mira[0], mira[1])) * k; S = [_en_ojo(G, C, s, A, r, h) for r, h in ((0 * b, .7), (r1, .7), (r2, .8), (b + .8, 1.0))]; S = np.stack(S, 1); L[0].append(barrido(S, [("plastico_negro", PROPIO), (iris, PROPIO), ("ojo", PROPIO)], True, 85, S.mean((0, 1)) - (0, .02, 0))); a = np.radians(np.arange(7) * 60 + 15); b = _borde_ojo(R, a); L[0].append(barrido(np.stack([_en_ojo(G, C, s, a, b * .86, 1.3), _en_ojo(G, C, s, a, b + 5.5, 1.5)], 1)[:6], ("piel", PIEL), True, 85, S.mean((0, 1)) - (0, .02, 0)))   # y un aro de piel atras, por si un corte grueso deja la abertura mas grande
        if pestana: a = np.radians(np.linspace(4, 176, 7)); g = pestana * (.25 + .75 * np.sin(a)) * (1.15 - .15 * np.cos(a) * -1); b = _borde_ojo(R, a); L[0].append(barrido(np.stack([_en_ojo(G, C, s, a, b - .3, .2), _en_ojo(G, C, s, a, b + g, -.9)], 1), ("pelo_negro", PROPIO), False, 85, S.mean((0, 1)) - (0, .02, 0)))
    for s in (-1, 1):
        for a, w, h, m_ in ((np.radians([0, 48, 132, 180, 228, 312]), .92, -.9, "ojo"), (np.radians([0, 90, 180, 270]), .62, -1.5, iris)): q = _en_ojo(G, C, s, a, np.where(np.sin(a) ** 2 > .8, 1.06, w) * _borde_ojo(R, a), h); n = len(a); L[1].append(_cerrar(q, np.array([(0, i, i + 1) for i in range(1, n - 1)]), np.zeros((n - 2, 3, 2)), [(m_, PROPIO)] * (n - 2), 85, q.mean(0) - (0, .02, 0)))
    G.fijo("ojos", *L, piso=.80); L = [[], []]; g = R["cejas_g"] * ceja; dz = R["cejas_z"]
    for s in (-1, 1) if ceja else ():
        K = C.pegar(np.array([p(10 * s, 95, 18.6 + dz), p(21 * s, 94, 20.2 + dz), p(34 * s, 88, 20.4 + dz), p(45 * s, 76, 17.8 + dz), p(53 * s, 64, 12.6 + dz)]), 8); w = m.r(7.6 * g) * np.array([.74, 1, .88, .56, .10])
        for i, ix in enumerate(((0, 1, 2, 3, 4), (0, 2, 4))): B_ = K[list(ix)]; N = C.normal(B_, .003); T = _u(np.gradient(B_, axis=0)); W = _u(np.cross(N, T)); W = W * np.sign(W[:, 2:]); a = w[list(ix), None] / 2; L[i].append(barrido(np.stack([C.pegar(B_ - W * a, 3) + N * m.r(.5), B_ + N * m.r(2.7), C.pegar(B_ + W * a, 3) + N * m.r(.5)], 1), mc, False, 80, B_.mean(0) - (0, .1, 0)))
    if ceja: G.fijo("cejas", *L, piso=.6)
    return C
def _tapa_pelo(G, piel, *t): return [dentro(piel, .0025), *[(lambda V, q=q: .0045 - q(V)) if hasattr(q, "copa") else dentro(q, .010) for q in t], *[lambda V: V[:, 1] - _Mm(G.R).p(0, 46, 0)[1] for q in t if hasattr(q, "copa")]]   # lo que queda bajo un gorro (tiene .copa) se saca con margen: la gorra liviana no tiene que dejar asomar pelo
def pelo(G, H, piel, tris=(620, 170), tapas=(), eje=(0, -30, 60), mr=(PELAJE, PELO), **a): m = _Mm(G.R); z = m.p(0, 0, 60)[2]; return G.poner("pelo", H, .0036, tris, mr, tapa=_tapa_pelo(G, piel, *tapas), clase="pelo", uv=P.uv_mechas(m.p(*eje)), en=.0030, filo=65, **({"peso": lambda V: .75 * paso(z - m.r(25), z + m.r(35), V[:, 2])} | a))
def hebras(H, R, L, sem=1, k=3.5, base=0.0):
    """Mechones que nacen en un punto de la cabeza, la rodean hasta otro y caen. L: [(desde (azimut, angulo), hasta (azimut, angulo), caida, grosor, volumen, pega, onda)...] en grados y milimetros;
    pega: cuanto se acerca la punta al cuello; onda: vaiven de la caida."""
    m = _Mm(R); e = m.e; S = P.craneo(R, base); co = m.p(*P.C_CRA); rg = random.Random(sem)
    for (a0, t0), (a1, t1), cae, g, vol, pega, onda in L:
        d0, d1 = P.dir_pelo(a0, t0), P.dir_pelo(a1, t1); w = max(.05, math.acos(max(-1, min(1, d0 @ d1)))); g *= rg.uniform(.9, 1.1); cae *= rg.uniform(.94, 1.06); D = np.array([(d0 * math.sin((1 - t) * w) + d1 * math.sin(t * w)) / math.sin(w) for t in (0, .22, .5, .78, 1)]); Q = S.salir([co] * 5, D, .2); N = S.normal(Q); f = (.62, .95, 1.08, 1.05, 1.0); v = (.70, 1.0, 1.05, 1.0, 1.0); P_ = [Q[i] + N[i] * e * (vol * v[i] - g * f[i] * .75) for i in range(5)]; G = [g * x for x in f]; o = _u(d1 * (1, 1, 0)); y = np.cross((0, 0, 1.), o); fa = rg.uniform(-.7, .7); B0 = P_[-1]
        if cae: P_ += [B0 + e * (np.array((0, 0, -cae * x)) - o * (pega * x ** 1.3) + (o * .8 + y * .6) * onda * math.sin(x * 5.2 + fa) * x ** .5) for x in (.28, .55, .8, 1.0)]; G += [g * x for x in (.98, .92, .76, .42)]
        H.cadena(P_, [x * e for x in G], "+", e * k, e * 6)
    return H
def _casquete(R, e=5.0, cara=(86, 72, 96), yc=119, zc=-29, nuca=-46):
    """Base del pelo: el craneo engordado, abierto en la cara y cortado en la nuca."""
    m = _Mm(R); H = P.craneo(R, e); H.elip(m.p(0, yc, zc), m.r(*cara), "-", m.r(4)); H.plano(m.p(0, -60, nuca), (0, .2, -1), "-", m.r(6)); return H
def melena(R, largo=165, raya=9, vol=12.0, onda=3.0, sem=3, n=11, g=13.5, frente=64, pega=6, cara=58):
    """Pelo suelto con raya: los mechones nacen en la raya, pasan por la sien y caen por los costados y la espalda. raya: grados de costado; cara: hasta donde se corre el mechon de adelante."""
    L = []
    for s in (-1, 1):
        for j in range(n):
            u = (j + .4) / n; t = np.interp(u, [0, .5, 1], [frente, 6, -46]); a0 = (raya if t > 0 else 180 + raya) + s * 4; a1 = s * np.interp(u, [0, .22, .5, 1], [cara, 78, 112, 176]); L.append(((a0, abs(t)), (a1, np.interp(u, [0, .22, .5, 1], [82, 92, 101, 107])), largo * np.interp(u, [0, .25, .6, 1], [.74, .84, .97, 1.0]), g * np.interp(u, [0, .2, 1], [.72, .95, 1.05]), vol, np.interp(u, [0, .3, 1], [2, pega, pega]), onda))
    L.append(((180, 20), (180, 107), largo, g * 1.3, vol, pega, onda)); return hebras(_casquete(R, nuca=-70), R, L, sem)

# ================================================================ pelos y sombreros ================================================================
def rodete(H, R, az=180, t=70, r=(33, 26, 30), sal=20):
    """Rodete apoyado en la direccion (az, t) de la cabeza."""
    m = _Mm(R); q = P.craneo(R, 0).salir([m.p(*P.C_CRA)], [P.dir_pelo(az, t)], .2)[0]; d = P.dir_pelo(az, t); H.elip(q + d * m.r(sal), m.r(*r), k=m.r(5), rot=P.hacia(d, (1, 0, 0))[:, [0, 2, 1]] * (1, 1, -1)); H.arruga(q + d * m.r(sal), m.r(40, 40, 40), (60, 60, 60), m.r(3), 1, 3); return H
def tirante(R, destino=(180, 74), n=26, sem=5, base=3.0, vol=8.5, gr=9.5, desde=0):
    """Pelo tirante hacia un punto (cola o rodete). desde: azimut minimo (con gorra solo importa lo de atras)."""
    H = _casquete(R, base, (88, 70, 92), 118, -30, -27); return P.peinado_a(H, R, destino, [a for a in np.linspace(-168, 168, n) if abs(a) > desde], vol, gr, 3.2, sem)
def rulos(R, vol=17, gr=15, n=80, sem=4, k=2.5):
    """Pelo enrulado: bolas repartidas sobre el craneo y una hilera en el nacimiento; con mucho volumen, un afro redondo."""
    m = _Mm(R); H = _casquete(R, vol * .45, (90, 78, 97), 124, -27, -34); S = P.craneo(R, 0); co = m.p(*P.C_CRA); rg = random.Random(sem); L = []
    for i in range(n):
        z = 1 - 1.55 * (i + .5) / n; az = i * 137.5; t = math.degrees(math.acos(max(-1, z))); a = abs((az + 180) % 360 - 180)
        if t < np.interp(a, *P.LINEA_PELO) - 14 * (a < 95): L.append((az, t, 1.0))
    for i, az in enumerate(np.arange(-88, 89, 1450 / (gr * 5.2))): L.append((az, np.interp(abs(az), *P.LINEA_PELO) - 6 + 4 * (i % 2), .80 + .16 * (i % 2)))
    for az, t, g in L: d = P.dir_pelo(az + rg.uniform(-3, 3), t); q = S.salir([co], [d], .2)[0]; g = g * gr * rg.uniform(.85, 1.12); H.esfera(q + d * m.r(vol * rg.uniform(.78, 1.0) - g * .45), m.r(g), k=m.r(k))
    return H
def gorra(G, mr=("algodon_blanco", ACC), alto=1.0, atras=False, tris=(190, 56), visera=True):
    """Gorra de visera. Devuelve su campo (con .copa, para aplastar el pelo de abajo)."""
    R = G.R; m = _Mm(R); p, r = m.p, m.r; K = P.craneo(R, 9.5); K.elip(p(0, 26, 62), r(68, 66, 62 * alto), k=r(20)); inc = P.INC; o = p(0, 0, 27); n = np.array((0, math.sin(inc), -math.cos(inc))); K.plano(o, n, "-", r(3)); K.copa = K.copia(); G.poner("gorra", K, .004, tris, mr, clase=CAB_, uv=P.uv_cil(r(85), p(0, 0, 0)), tapa=[lambda V: r(60) - np.linalg.norm(V - p(0, -8, 40), axis=1)]); L = []
    for nu, nv in ((8, 2), (4, 1)) if visera else ():
        S = np.zeros((nu + 1, nv + 1, 3))
        for i in range(nu + 1):
            t = -1 + 2 * i / nu; a = t * 1.16; d = _u(np.array((math.sin(a), math.cos(a), math.sin(inc) * math.cos(a) + .035))); b = K.salir([o + np.array((0, 0, r(4)))], [d])[0] - d * r(4); L_ = r(74) * max(0, math.cos(t * math.pi / 2)) ** .55
            for j in range(nv + 1): w = j / nv; S[i, j] = b + np.array((math.sin(a) * .20 * (1 - t * t * .4), .98, 0)) * L_ * w + np.array((0, 0, 1.)) * (-r(15) * (t * t) * (.35 + .65 * w) - r(13) * w * w * (1 - t * t) + math.tan(inc) * L_ * w * .35)
        th = np.array((0, 0, r(2.0))); S = np.concatenate([S + th, S[:, ::-1] - th], 1); L.append([barrido(S, mr, False, 45, S.mean((0, 1)))])
    if visera: G.fijo("visera", *L, clase=CAB_, C2=Campo().elip(p(0, 104, 24), r(56, 50, 9)), mat2=mr)
    return K
def boina(G, mr=("tela_gris", ACC), tris=(230, 60)):
    """Boina: disco blando echado apenas hacia un costado, con su vincha."""
    R = G.R; m = _Mm(R); p, r = m.p, m.r; K = P.craneo(R, 7); K.elip(p(5, -2, 86), r(108, 122, 34), k=r(16), rot=(-7, 6, 0)); o = p(0, 0, 44); n = np.array((0, math.sin(.20), -math.cos(.20))); K.plano(o, n, "-", r(4)); K.copa = K.copia(); K.arruga(p(0, 0, 90), r(120, 120, 60), (22, 22, 30), r(5), 1, 4); G.poner("boina", K, .004, tris, mr, clase=CAB_, uv=P.uv_caja(), tapa=[lambda V: r(56) - np.linalg.norm(V - p(0, -8, 44), axis=1)]); return K
def ala(K, G, o, inc, fuera, m, n=(16, 8), alza=(0, 0), grueso=3.0, baja=0.0):
    """Ala de sombrero o casco alrededor del campo K, en el plano que pasa por o inclinado 'inc'. fuera(coseno) -> ancho en mm; alza: cuanto sube a los costados y adelante."""
    r = _Mm(G.R).r; L = []
    for q in n:
        A = np.arange(q) * TAU / q; d = _u(np.stack([np.sin(A), np.cos(A), np.tan(inc) * np.cos(A)], 1)); b = K.salir(np.broadcast_to(o + (0, 0, r(4)), d.shape), d) - d * r(3) - (0, 0, r(3)); w = r(1) * np.array([fuera(c) for c in np.cos(A)])[:, None]; e = b + d * w + np.array((0, 0, 1.)) * (r(1) * (alza[0] * np.sin(A) ** 2 + alza[1] * np.maximum(0, np.cos(A)) - baja))[:, None]; th = np.array((0, 0, r(grueso) / 2)); L.append([barrido(np.stack([b + th, e + th * .6, e - th * .6, b - th], 1), m, True, 50, b.mean(0))])
    return L
def sombrero(G, mr=("algodon_blanco", ACC), cinta=("algodon_negro", PROPIO), tris=(170, 48)):
    """Sombrero de ala: copa hundida al medio, cinta y ala apenas levantada a los costados."""
    R = G.R; m = _Mm(R); p, r = m.p, m.r; K = P.craneo(R, 9); K.elip(p(0, -4, 78), r(74, 88, 62), k=r(14)); K.elip(p(0, 6, 150), r(20, 74, 20), "-", r(12)); inc = .10; o = p(0, 0, 34); K.plano(o, (0, math.sin(inc), -math.cos(inc)), "-", r(3)); K.copa = K.copia(); h = lambda V: (V[:, 2] - o[2]) - math.tan(inc) * (V[:, 1] - o[1])
    G.poner("sombrero", K, .004, tris, mr, [(lambda V: r(24) - h(V), cinta)], clase=CAB_, uv=P.uv_cil(r(85), p(0, 0, 0)), tapa=[lambda V: r(58) - np.linalg.norm(V - p(0, -8, 44), axis=1)]); G.fijo("ala", *ala(K, G, o, inc, lambda c: 56 + 8 * abs(c), mr, alza=(9, -9)), clase=CAB_, C2=Campo().cil(o + (0, 0, r(4)), r(146), r(7), 0, rot=(math.degrees(inc), 0, 0), esc=(.93, 1.06, 1)), mat2=mr); return K
def casco(G, mr=("plastico_amarillo", PROPIO), tris=(220, 56)):
    """Casco de obra con nervio y ala con visera corta."""
    R = G.R; m = _Mm(R); p, r = m.p, m.r; K = P.craneo(R, 17); K.elip(p(0, 2, 60), r(86, 104, 76), k=r(24)); o = p(0, 0, 32); K.plano(o, (0, math.sin(P.INC), -math.cos(P.INC)), "-", r(3)); K.copa = K.copia(); K.cadena([p(0, 86, 84), p(0, 48, 117), p(0, -4, 127), p(0, -58, 113), p(0, -96, 78)], r(13, 15, 15, 15, 13), "+", r(10), r(6)); G.poner("casco", K, .004, tris, mr, clase=CAB_, peso=lambda V: .8 * paso(p(0, 0, 80)[2], p(0, 0, 120)[2], V[:, 2]), uv=P.uv_caja(), tapa=[lambda V: r(66) - np.linalg.norm(V - p(0, -8, 44), axis=1)], filo=45); G.fijo("ala", *ala(K.copa, G, o, P.INC, lambda c: 11 + 40 * max(0, c) ** 1.6, mr, (14, 8), baja=4), clase=CAB_, C2=Campo().elip(p(0, 96, 34), r(60, 40, 9)), mat2=mr); return K
def lentes(G, m=("plastico_negro", PROPIO), ancho=48, alto=40, sol=False, y=101, dz=-3):
    """Anteojos livianos; sol: con cristales oscuros."""
    M = _Mm(G.R); p, L = M.p, []; n = 10; a = np.arange(n) * TAU / n
    for s in (-1, 1):
        c = np.array((33.5 * s, y, dz)); f = lambda e: np.array([p(c[0] + math.cos(t) * (ancho / 2 + e), y - .0042 * max(0, math.cos(t) * s * ancho / 2 + 8) ** 2 - .10 * max(0, -math.sin(t)) * alto / 2, c[2] + math.sin(t) * (alto / 2 + e)) for t in a]); at = np.array((0, M.r(3), 0))
        if sol: q = f(1.5); L += [barrido(np.stack([np.broadcast_to(q.mean(0) + (0, M.r(2), 0), q.shape), q, q - at], 1), [("vidrio_oscuro", PROPIO), m], True, 60, q.mean(0) - (0, .02, 0))]
        else: L += [barrido(np.stack([f(-1.6), f(1.6), f(1.6) - at], 1), m, True, 40, c * 0 + f(0).mean(0) - (0, .01, 0))]
        L += [soga([p((33.5 + ancho / 2) * s, y - 5.5, dz + 8), p(75 * s, 62, 5), p(74 * s, -4, 4)], M.r(1.7), m, 3)]
    L += [soga([p(-33.5 + ancho / 2 - 1, y - 1, dz + 6), p(0, y + 3, dz + 9), p(33.5 - ancho / 2 + 1, y - 1, dz + 6)], M.r(1.7), m, 3)]; G.fijo("lentes", L, [q for q in L if sol and len(q[1]) > 20], clase=CAB_, piso=.5)
def barba(G, C, alto=5.5, bigote=True, quijada=True, tris=(170, 0), mr=(PELAJE, PELO)):
    """Barba o bigote: una cascara de pelo. En el nivel 1 la barba es la piel de esa zona, pintada de pelo e inflada."""
    D = P.barba(G.R, C, alto, bigote, 3.5, quijada); c = next(c for c in G.capas if c["n"] == "cara")
    if quijada: c["pinta1"].append(((lambda V: -D(V) - .0012), mr)); c["infla"] = lambda V: np.clip(-D(V), 0, .006)
    else: c["tapa"].append(dentro(D, .0030)); tris = (56, 24)
    return G.poner("barba", D, .0026, tris, mr, tapa=[dentro(C, .0004)], clase=CAB_, sim=True, uv=P.uv_mechas(_Mm(G.R).p(0, 60, -48), (0, 0, 1), .03), en=.003, filo=70)

# ================================================================ bolsos y detalles ================================================================
def en_mano(G, i, C): return mover(C, _ry(-LADOS[i][1] * (A_MOD - .10)), G.Jm[MAI + i])   # C con la muñeca en el origen; queda a plomo cuando el brazo cuelga al caminar
def en_mano_malla(G, i, q): R = _ry(-LADOS[i][1] * (A_MOD - .10)); return (q[0] @ R.T + G.Jm[MAI + i], q[1], q[2] @ R.T, *q[3:])
def maletin(G, i=1, h=(.040, .200, .140), mr=("cuero_blanco", ACC)):
    """Maletin rigido colgado de la mano."""
    k = G.k; s = LADOS[i][1]; z = -.115 * k - .035 - h[2]; x = -.014 * k * s; C = Campo().caja((x, .005, z), h, .016); G.poner("maletin", en_mano(G, i, C), .006, (96, 20), mr, clase=MAI + i, uv=P.uv_caja(), filo=40, en=.004); t = z + h[2]; L = [soga([(x, -.058, t - .004), (x, -.050, t + .034), (x, .056, t + .034), (x, .064, t - .004)], .0075, mr, 4)] + [cajita((x + e * h[0], y, z + h[2] * .42), (.0035, .014, .020), ("laton", PROPIO)) for e in (-1, 1) for y in (-.10, .11)]; G.fijo("manija", [en_mano_malla(G, i, q) for q in L], [], clase=MAI + i)
def bolso(G, i=1, h=(.055, .150, .115), alto=.17, mr=("cuero_blanco", ACC), afina=.80):
    """Cartera o bolsa blanda colgada de la mano por dos asas."""
    k = G.k; s = LADOS[i][1]; z = -.112 * k - alto - h[2]; x = -.014 * k * s; C = Campo().loft([(z - h[2], h[1] * .92, h[0] * 1.0, h[0] * 1.0, 0, 0, 4), (z - h[2] * .5, h[1], h[0] * 1.12, h[0] * 1.12, 0, 0, 3.4), (z + h[2], h[1] * afina, h[0] * .34, h[0] * .34, 0, 0, 3)], rot=(0, 0, 90)); C.arruga((0, 0, z), (h[0] * 2.4, h[1] * 1.4, h[2] * 1.5), (9, 9, 14), .008, 1, 5); C = mover(C, None, (x, .004, 0)); t = z + h[2]; G.poner("bolso", en_mano(G, i, C), .006, (120, 26), mr, clase=MAI + i, uv=P.uv_caja(), filo=60, C2=en_mano(G, i, C.copia().mas(Campo().caja((x, .004, t + alto * .42), (.007, .048, alto * .5), .004)))); L = [soga([(x + e * .012, -h[1] * .48, t - .02), (x + e * .008, -.040, -.118 * k), (x + e * .008, .042, -.118 * k), (x + e * .012, h[1] * .48 + .008, t - .02)], .0055, mr, 3) for e in (-1, 1)]; G.fijo("asas", [en_mano_malla(G, i, q) for q in L], [en_mano_malla(G, i, q) for q in L[:1]], clase=MAI + i)
def mochila(G, T, an=.122, alto=.168, fondo=.062, y=-.180, z=.185, mr=("nylon_blanco", ACC), correa=.036, tris=(230, 60), cubo=False, sem=4):
    """Mochila pegada a la espalda, con correas sobre la ropa T. cubo: caja termica de reparto."""
    k = G.k; O = G.J[TOR_]; M = Campo()
    if cubo: M.caja((0, y * k, z * k), (an * k, fondo * k, alto * k), .022); M.surco((0, 0, (z + alto - .07) * k), (0, 0, 1), .006, .005)
    else: M.caja((0, y * k, z * k), (an * k, fondo * k, alto * k), .050 * k); M.elip((0, (y - .037) * k, (z + .015) * k), (an * .82 * k, .050 * k, alto * .9 * k), k=.03); M.abrir(); M.caja((0, (y - fondo - .008) * k, (z - .078) * k), (an * .75 * k, .038 * k, .070 * k), .024 * k); M.cerrar("+", .006); M.arruga((0, y, z * k), (.2, .15, .25), (9, 9, 12), .007, 1, sem); M.surco((0, -.2, (z + .088) * k), (0, .25, 1), .007, .006)
    M = mover(M, None, O); [c.setdefault("tapa", []).append(dentro(M, .012)) for c in G.capas if c.get("C") is T]; pi = [(P.banda(O[2] + (z - .03) * k, .05), ("reflectante", PROPIO))] if cubo else []; G.poner("mochila", M, .006, tris, mr, pi, pinta1=pi, clase=TOR_, tapa=[dentro(T, .008)], uv=P.uv_caja(), filo=40 if cubo else 60, bulto=True); L = [[], []]
    for s in (-1, 1):
        q = np.array([(.068 * s, -.15, z + alto - .035), (.080 * s, -.10, .385), (.092 * s, -.02, .425), (.098 * s, .06, .385), (.102 * s, .12, .28), (.112 * s, .12, .16), (.140 * s, .05, .055), (.128 * s, -.09, .035), (.092 * s, -.14, .045)]) * k + O
        for i, n in enumerate((11, 7)): L[i].append(sobre(T, q, correa * k, (.012, .019)[i], (mr[0], mr[1]), n, hunde=.007))
    G.fijo("correas", *L); return M
def botones(G, C, zs, m=("plastico_gris", PROPIO), r=.0065, x=0.0, sep=.003):
    """Botones: un rombo por boton, apoyado en el frente."""
    q = frente(C, G, [(x, z) for z in zs]); N = C.normal(q, .004); L = []
    for p, n in zip(q, N): u = _u(np.cross((0, 0, 1.), n)); v = np.cross(n, u); V = np.array([p + n * sep + u * r, p + n * sep + v * r, p + n * sep - u * r, p + n * sep - v * r]); L.append(_cerrar(V, np.array([(0, 1, 2), (0, 2, 3)]), np.zeros((2, 3, 2)) + np.array([(0, 0), (.01, 0), (.01, .01)]), [m] * 2, 50, p - n))
    G.fijo("botones", L, [], clase=clase_de(G, C))
def corbata(G, T, m=("algodon_bordo", PROPIO)): """Corbata con su nudo sobre la camisa T."""; h = frente(T, G, [(0, z) for z in (.374, .30, .22, .14, .05)]); q = frente(T, G, [(0, z) for z in (.404, .380, .352)]); G.fijo("corbata", [sobre(T, h, np.array([.026, .036, .048, .060, .066]) * G.k, .006, m, 4), sobre(T, q, np.array([.042, .036, .024]) * G.k, .013, m, 1, canto=.75)], [])   # de lejos va pintada sobre la pechera
def capucha(k):
    """Agrega la capucha caida a un torso (en su marco)."""
    def f(T):
        T.cadena([(-.040 * k, .070 * k, .372 * k), (-.066 * k, .040 * k, .400 * k), (-.080 * k, -.020 * k, .424 * k), (-.062 * k, -.082 * k, .432 * k), (0, -.110 * k, .428 * k), (.062 * k, -.082 * k, .432 * k), (.080 * k, -.020 * k, .424 * k), (.066 * k, .040 * k, .400 * k), (.040 * k, .070 * k, .372 * k)], [x * k for x in (.013, .019, .025, .030, .031, .030, .025, .019, .013)], "+", .014, .03); T.elip((0, -.122 * k, .345 * k), (.112 * k, .046 * k, .088 * k), k=.03, rot=(-12, 0, 0)); T.elip((0, -.145 * k, .290 * k), (.060 * k, .034 * k, .050 * k), k=.03, rot=(-14, 0, 0)); T.arruga((0, -.14, .33 * k), (.13, .06, .08), (9, 7, 24), .008, 1, 41); T.elip((0, -.055 * k, .462 * k), (.060 * k, .058 * k, .042 * k), "-", .010)
    return f
def cuello_alto(G, T, m, a=.066, b=.064, c=(0, -.022), alto=.040, abre=9, grueso=.008, n=(12, 7), cae=.010):
    """Cuello parado (campera, polo, sueter): anillo que sube alrededor del cuello, abierto adelante 'abre' grados."""
    k = G.k; O = G.J[TOR_]; L = []
    for nn in n:
        A = np.radians(abre + (360 - 2 * abre) * np.arange(nn + 1) / nn); d = np.stack([np.sin(A), np.cos(A), np.zeros(nn + 1)], 1); P0 = np.column_stack([c[0] * k + a * k * d[:, 0], c[1] * k + b * k * d[:, 1], np.zeros(nn + 1)]); z0 = T.rayo(np.column_stack([P0[:, :2], np.full(nn + 1, O[2] + .75)]), (0, 0, -1))[:, 2]; h = alto * k * (1.0 - .25 * np.cos(A)); q = lambda e, z: np.column_stack([(P0 + d * e)[:, :2], z]); S = [q(-grueso, z0 + h * .45), q(-grueso * .6, z0 + h), q(grueso * .5, z0 + h), q(cae + grueso * .5, z0 - .006)]; L.append([barrido(np.stack(S, 1), m, abre <= 0, 60, (c[0] * k, c[1] * k, O[2] + .40 * k))])
    G.fijo("cuello", *L)
def cierre(G, C, z0, z1, m=("plastico_gris", PROPIO), ancho=.012, n=7): G.fijo("cierre", [sobre(C, frente(C, G, [(0, z) for z in np.linspace(z1, z0, 8)]), ancho, .0058, m, n, hunde=.006)], [], clase=clase_de(G, C))
def bufanda(G, V, mr=("algodon_blanco", ARRIBA), tris=(210, 60), lado=1):
    """Bufanda: dos vueltas al cuello y una punta que cae adelante."""
    k = G.k; C = Campo(); C.toro((0, -.022 * k, .438 * k), .072 * k, .030 * k, esc=(1.02, 1.0, 1.15), rot=(-6, 4, 0)); C.toro((0, -.014 * k, .412 * k), .080 * k, .031 * k, k=.008, esc=(1.02, 1.04, 1.1), rot=(-8, -6, 0)); C.elip((.022 * k * lado, .092 * k, .362 * k), (.034 * k, .026 * k, .036 * k), k=.014); C.arruga((0, 0, .40 * k), (.14, .14, .08), (13, 13, 40), .009, 1, 3); C.loft(P.esc(k, [(.02, .044, .012, .010, .040 * lado, .132, 3), (.16, .040, .012, .010, .036 * lado, .142, 3), (.30, .034, .014, .012, .028 * lado, .126, 3), (.36, .026, .018, .018, .024 * lado, .096)]), k=.010); C.arruga((.03 * lado, .13, .15), (.05, .06, .20), (26, 10, 5), .006, 1, 7); C = mover(C, None, G.J[TOR_]); G.poner("bufanda", C, .0044, tris, mr, clase="tronco", uv=P.uv_caja(), infla=lambda V: np.full(len(V), .005)); [c.setdefault("tapa", []).append(dentro(C, .009)) for c in G.capas if c.get("C") is V]; return C

# ================================================================ las personas ================================================================
PERSONAS = {}
MUJ = P.SOFI | dict(boca=1.02, labio=.86, ceja=.50, ancho=.96, mand=.84, menton=.84, mejilla=1.0, edad=0, sonrisa=2.3)
HOM = P.NICO | dict(edad=0, sonrisa=2.0)
def persona(f): PERSONAS[f.__name__] = f; return f
def peso_hombros(G, v=.92, p=.55): S, W = G.Jm[4], G.Jm[8]; return lambda V: np.maximum(v * np.exp(-(((np.abs(V[:, 0]) - S[0] - .005) / .070) ** 2 + ((V[:, 2] - S[2] - .035) / .055) ** 2)), p * np.exp(-(((np.abs(V[:, 0]) - W[0]) / .05) ** 2 + ((V[:, 2] - W[2] - .02) / .05) ** 2)))   # hombros y puños conservan la forma
def tapado(C, ab=None, m=.006, borde=.012):
    """> 0 donde la prenda C esconde lo de adentro, salvo lo que se ve por la abertura ab."""
    return (lambda P_: -C(P_) - m) if ab is None else lambda P_: np.where(np.min([f(P_) for f in ab], axis=0) > -borde, -1.0, -C(P_) - m)
def tapas_(L, m): return [dentro(t, m) if isinstance(t, Campo) else t for t in L]
def poner_arriba(G, C, tris=(840, 250), mr=("algodon_blanco", ARRIBA), tapas=(), pinta=(), h=.0046, nombre="arriba", **a): return G.poner(nombre, C, h, tris, mr, pinta, tapa=tapas_(tapas, .005), **({"peso": peso_hombros(G), "corta1": getattr(C, "huecos", ())} | a))
def camisa_abajo(G, T, V, ab, tris=(190, 40), mr=("algodon_blanco", ARRIBA), nombre="camisa", pinta=(), **a):
    """Prenda T que se ve solo por la abertura ab de la de afuera V: se guarda nada mas que ese pedazo y el cuello."""
    k = G.k; return G.poner(nombre, T, .0046, tris, mr, pinta, hunde=[tapado(V, ab, .004)], tapa1=[tapado(V, ab, .004), lambda P_: .02 * k - P_[:, 1]], tapa=[tapado(V, [*ab[:2], lambda P_: np.where(P_[:, 2] > G.J[CAB_][2] - .12 * k, 0, ab[2](P_))], .004, .040), lambda P_: np.where(P_[:, 2] > G.J[CAB_][2] - .05 * k, -1, np.interp(P_[:, 2], [G.J[CAB_][2] - .17 * k, G.J[CAB_][2] - .10 * k], [.02 * k, -.05 * k]) - P_[:, 1])], bulto=False, **a)
def poner_abajo(G, C, tris=(620, 190), mr=("gabardina", ABAJO), tapas=(), pinta=(), h=.0046, **a): return G.poner("abajo", C, h, tris, mr, pinta, tapa=tapas_(tapas, .007), hunde=tapas_(tapas, .001) + [lambda V, z=t.ruedo: V[:, 2] - z + .022 for t in tapas if getattr(t, "ruedo", None)] or None, **a)   # de lejos, desde un poco antes del ruedo de la prenda de arriba va todo hundido

@persona
def m_remera():
    G = Gente("m_remera", 1.66, .156, .083, .985, tinte={1: "c65a4c", 2: "3b5277", 3: "4a2c1a", 4: "d9a282", 5: "e9e6df"}, **MUJ); A = pantalon(G, .97, .90, .55, 400)
    T = vestir(torso(G, MUJER_E, .95, plg=.8, hueco=.03, sobre=A), mangas(G, "corta", .95, .7, largo=.150)); es = [(escote(G, .358, .078, .059), ("piel", PIEL))]; poner_abajo(G, A, tapas=[T], mr=("jean", ABAJO)); poner_arriba(G, T, tapas=[A], pinta=es, poda=2.6, tapa1=[lambda V: np.full(len(V), -1.0)], infla=lambda V: .006 * (1 - paso(T.ruedo + .03, T.ruedo + .10, V[:, 2]))); poner_brazos(G, [T], an=.86, e=.93, g=1.14); poner_calzado(G, "zapatilla", [A], e=.97)
    H = melena(G.R, 165); C = cara(G, [(H, .006), (T, .012)]); pelo(G, H, C, tapas=[T]); return G
@persona
def m_oficina():
    G = Gente("m_oficina", 1.70, .158, .083, .985, tinte={1: "eef0ee", 2: "39404e", 3: "1f1613", 4: "c68e6b", 5: "7a3b2e", 6: "39404e"}, **(MUJ | dict(mejilla=1.02, nariz=.94, ojo=1.10, cejas_g=.86))); ab = abertura(G, [-.24, -.06, .04, .12, .22, .375], [.085, .046, .030, .032, .040, .056]); A = pantalon(G, .97, 1.02, .35, 300)
    T = torso(G, MUJER_E, .95, plg=.5, largo=-.10); V = vestir(torso(G, MUJER, .97, eng=.012, plg=.45, sem=5, largo=-.185, hueco=.05, sobre=A, aire=.013), mangas(G, "recta", .98, .7, 7, hombro=1.05, puno=.038)); poner_abajo(G, A, (520, 170), ("tela_gris", ABAJO), [tapado(V, ab, .007)]); camisa_abajo(G, T, V, ab, (170, 40), pinta=[(escote(G, .318, .070), ("piel", PIEL))])
    pe = [(ab, ("algodon_blanco", ARRIBA))]; poner_arriba(G, V, (860, 280), ("traje_blanco", EXT), [A], [(ab, None)], clase="saco", pinta1=pe, pinta2=pe); vista(G, V, ([-.24, -.06, .04, .12, .22, .375], [.085, .046, .030, .032, .040, .056]), ("traje_blanco", EXT), -.18); solapas(G, V, .06, an=.036, w=([-.24, -.06, .04, .12, .22, .375], [.085, .046, .030, .032, .040, .056]))
    poner_brazos(G, [V], (440, 110), desnudo=False, an=.88, e=.94, g=1.14, cierra=(1.15, 1.8)); poner_calzado(G, "chata", [A], mr=("cuero_blanco", ACC), suela="goma", e=.97); bolso(G, 1, (.052, .145, .100), .12)
    H = melena(G.R, 92, 14, 14, 1.5, 7, pega=1, cara=60); C = cara(G, [(H, .006), (T, .012)]); pelo(G, H, C, (580, 150), [V]); return G
@persona
def m_vestido():
    G = Gente("m_vestido", 1.64, .153, .084, .98, tinte={1: "d9a23c", 3: "7a4a26", 4: "e3b394", 5: "8a4b32"}, **(MUJ | dict(ancho=.98, mejilla=1.05, nariz=.86, ojo=1.14, sonrisa=2.6)))
    D = torso(G, MUJER_E, 1.0, plg=.6, largo=-.03).mas(pollera(G, [(.475, .212, .170, .186), (.60, .197, .154, .176), (.76, .183, .137, .158), (.88, .174, .123, .143), (.97, .157, .113, .121), (1.05, .146, .110, .107)], (9, .007), 3), "+", .03); D = vestir(D, mangas(G, "corta", .95, .7, 5, largo=.115))
    poner_arriba(G, D, (1080, 320), pinta=[(escote(G, .330, .084, .061), ("piel", PIEL)), cinto(G, .018, .030)], clase="falda", poda=2.2)
    L = piernas_piel(G, .90); G.poner("piernas", L, .0040, (300, 90), ("piel", PIEL), tapa=[dentro(D, .012), lambda V: V[:, 2] - .60 * G.k], sim=True); poner_brazos(G, [D], an=.84, e=.93, g=1.14); poner_calzado(G, "chata", mr=("cuero_blanco", ACC), suela="goma", e=.95)
    H = melena(G.R, 118, -10, 15, 9, 21, pega=2, cara=60); C = cara(G, [(H, .006), (D, .012)], iris="iris_claro"); pelo(G, H, C, tapas=[D]); return G
@persona
def m_abrigo():
    G = Gente("m_abrigo", 1.72, .160, .083, .985, tinte={1: "b5443a", 2: "2b2d33", 3: "b98a4e", 4: "ecc3a6", 5: "3a2a22", 6: "b59a78"}, **(MUJ | dict(mand=.88, menton=.88, nariz=.95, mejilla=.98))); k = G.k; A = pantalon(G, .95, .84, .35, 600)
    V = torso(G, MUJER, .85, eng=.018, plg=.4, sem=9, largo=-.05).mas(pollera(G, [(.40, .205, .172, .192), (.55, .199, .162, .184), (.75, .193, .150, .170), (.90, .187, .138, .156), (.99, .175, .131, .140), (1.07, .166, .129, .128)], (5, .008), 5), "+", .03); V = vestir(V, mangas(G, "recta", 1.12, .7, 3, hombro=1.08, puno=.043)); w = ([-.8, .13, .20, .30, .375], [-.004, -.004, .008, .030, .040])
    poner_abajo(G, A, (240, 108), tapas=[lambda V_: V_[:, 2] - .52 * k], poda=2.2); poner_arriba(G, V, (1080, 330), ("traje_blanco", EXT), pinta=[cinto(G, -.005, .044)], clase="falda"); solapas(G, V, .14, an=.050, w=([.13, .20, .30, .375], [.002, .008, .026, .040]))
    G.fijo("cruce", [sobre(V, frente(V, G, [(-.024, z) for z in np.linspace(-.032, -.34, 6)]), .012, .0045, ("traje_blanco", EXT), 5, hunde=.006)], [], clase="falda"); B_ = bufanda(G, V); botones(G, V, (.10, -.09, -.19, -.29), ("plastico_negro", PROPIO), .010, .045, .004); poner_brazos(G, [V], (440, 110), desnudo=False, an=.88, e=.94, g=1.14); poner_calzado(G, "bota", [A], suela="goma", e=.95)
    H = melena(G.R, 150, 6, 13, 4, 11, pega=8); C = cara(G, [(H, .006), (B_, .010)], iris="iris_claro"); pelo(G, H, C, tapas=[V, B_]); return G
@persona
def m_deporte():
    G = Gente("m_deporte", 1.68, .157, .082, .985, tinte={1: "8fa9b8", 2: "23262c", 3: "2a1a12", 4: "b87c57", 5: "f0f0ee"}, **(MUJ | dict(mand=.86, mejilla=.99, nariz=.96, nariz_a=1.0, labio=.98))); k = G.k; A = pantalon(G, .90, .70, .22, 500)
    T = vestir(torso(G, MUJER, .85, eng=.010, plg=.9, sem=4, largo=-.135, hueco=.03, sobre=A, aire=.014, extra=capucha(k)), mangas(G, "elastico", 1.05, .9, 4)); poner_abajo(G, A, (520, 150), ("nylon_blanco", ABAJO), [T]); poner_arriba(G, T, (900, 260), tapas=[A]); poner_brazos(G, [T], (440, 110), desnudo=False, an=.88, e=.93, g=1.14); poner_calzado(G, "zapatilla", [A], e=.98)
    H = tirante(G.R, (180, 60), base=5.5); P.cola(H, G.R, 180, 60, 225, 18); C = cara(G, [(H, .003), (T, .012)]); pelo(G, H, C, (600, 160), [T]); return G
@persona
def m_mayor():
    CA = (PELAJE, PROPIO); G = Gente("m_mayor", 1.57, .154, .086, .985, .012, tinte={1: "e4d7c5", 2: "5b4d5e", 4: "dcae90", 5: "4a3a35", 6: "8f6f86"}, **(MUJ | dict(mand=.95, menton=.95, mejilla=1.04, labio=.70, nariz=1.02, nariz_a=1.05, cuello=.90, ojo=1.02, abierto=.86, sonrisa=2.6))); k = G.k; w = ([-.2, -.02, .10, .22, .30, .375], [.060, .036, .026, .028, .038, .056]); ab = abertura(G, *w)
    F = pollera(G, [(.25, .212, .172, .186), (.45, .204, .165, .180), (.70, .196, .152, .172), (.88, .188, .140, .158), (.97, .176, .134, .144), (1.05, .164, .130, .132)], (8, .007), 7); T = torso(G, MUJER_E, 1.0, .022, plg=.5, largo=-.05); V = vestir(torso(G, MUJER, 1.0, .022, eng=.013, plg=.8, sem=5, largo=-.150, hueco=.04, sobre=F, aire=.012), mangas(G, "elastico", 1.06, 1.0, 9))
    G.poner("abajo", F, .0050, (460, 150), ("gabardina", ABAJO), clase="falda", tapa=[tapado(V, ab, .008)], hunde=[tapado(V, ab, .002), lambda P_: P_[:, 2] - V.ruedo + .016], hondo=.018); camisa_abajo(G, T, V, ab, (170, 40), pinta=[(escote(G, .350, .074), ("piel", PIEL))]); pe = [(ab, ("algodon_blanco", ARRIBA))]; poner_arriba(G, V, (880, 270), ("algodon_blanco", EXT), [F], [(ab, None)], clase="saco", pinta1=pe, pinta2=pe); vista(G, V, w, ("algodon_blanco", EXT), -.147)
    L = piernas_piel(G, .95); G.poner("piernas", L, .0040, (150, 44), ("piel", PIEL), tapa=[lambda V_: V_[:, 2] - .33 * k], sim=True); poner_brazos(G, [V], (430, 110), desnudo=False, an=.88, e=.93, g=1.14, cierra=(1.8, 1.15)); poner_calzado(G, "chata", mr=("cuero_blanco", ACC), suela="goma", e=.97); bolso(G, 0, (.055, .150, .130), .12, ("algodon_blanco", ACC))
    H = tirante(G.R, (180, 52), base=5, vol=11, gr=11); rodete(H, G.R, 180, 52, (34, 27, 31), 20); C = cara(G, [(H, .005), (T, .012)], pestana=.8, mc=CA); pelo(G, H, C, (560, 150), [V], mr=CA); lentes(G, ("laton", PROPIO)); return G
@persona
def m_mochila():
    G = Gente("m_mochila", 1.63, .153, .081, .985, tinte={1: "f0efe9", 2: "4a6a96", 3: "33201a", 4: "8a5a3e", 5: "d2553f", 6: "5f7a5c"}, **(MUJ | dict(ancho=.99, mejilla=1.06, nariz=.88, nariz_a=1.12, labio=1.15, ojo=1.14, menton=.80))); k = G.k; w = ([-.2, -.02, .10, .22, .375], [.070, .050, .044, .048, .058]); ab = abertura(G, *w); A = pantalon(G, .95, .84, .50, 100)
    T = torso(G, MUJER_E, .92, plg=.7, largo=-.115, sobre=A, hueco=.02); V = vestir(torso(G, MUJER, .92, eng=.016, plg=1.0, sem=8, largo=-.120, hueco=.03, sobre=A, aire=.022), mangas(G, "elastico", 1.10, 1.1, 8)); poner_abajo(G, A, tapas=[tapado(V, ab, .007)], mr=("jean", ABAJO)); camisa_abajo(G, T, V, ab, (190, 44), pinta=[(escote(G, .352, .078), ("piel", PIEL))])
    pe = [(ab, ("algodon_blanco", ARRIBA))]; poner_arriba(G, V, (820, 250), ("nylon_blanco", EXT), [A], [(ab, None)], pinta1=pe, pinta2=pe); vista(G, V, w, ("nylon_blanco", EXT), -.117); mochila(G, V); cuello_alto(G, V, ("nylon_blanco", EXT), alto=.034, abre=34); poner_brazos(G, [V], (430, 110), desnudo=False, an=.86, e=.92, g=1.14); poner_calzado(G, "zapatilla", [A], e=.96)
    H = rulos(G.R, 36, 26, 62, 4); C = cara(G, [(H, .006), (T, .012)]); pelo(G, H, C, (640, 190), [V], alisa=9, peso=None); return G
@persona
def h_remera():
    G = Gente("h_remera", 1.76, .180, .084, 1.02, .008, tinte={1: "5f7f6a", 2: "2f3d57", 3: "2a1c14", 4: "c98f6c", 5: "3a3d44"}, **HOM); A = pantalon(G, 1.0, .98, .60, 200)
    T = vestir(torso(G, HOMBRE, plg=1.0, hueco=.03, sobre=A), mangas(G, "corta", 1.02, largo=.175)); poner_abajo(G, A, tapas=[T], mr=("jean", ABAJO)); poner_arriba(G, T, tapas=[A]); poner_brazos(G, [T], an=1.0, e=1.0, g=1.05); poner_calzado(G, "zapatilla", [A])
    H = P.pelo_corto(G.R, .95, 1.0, 11); C = cara(G, [(H, .006), (T, .012)], pestana=.9); pelo(G, H, C, (520, 130)); return G
@persona
def h_traje():
    G = Gente("h_traje", 1.84, .183, .083, 1.03, .012, tinte={1: "eef0f2", 2: "2c3140", 3: "33241a", 4: "d6a184", 5: "3b2519", 6: "2c3140"}, **(HOM | dict(mand=1.06, menton=1.06, ceja=1.05, nariz=1.06, ojo=1.0, cuello=1.0))); w = ([-.24, .03, .095, .16, .375], [.040, -.004, -.004, .020, .062]); ab = abertura(G, *w); A = pantalon(G, 1.02, .98, .5, 700)
    T = torso(G, HOMBRE, plg=.5, largo=-.10); V = vestir(torso(G, HOMBRE, eng=.013, plg=.55, sem=5, largo=-.205, hueco=.05, sobre=A, aire=.014), mangas(G, "recta", 1.05, .75, 7, hombro=1.06)); poner_abajo(G, A, (520, 170), ("tela_gris", ABAJO), [tapado(V, ab, .007, .045)]); camisa_abajo(G, T, V, ab, (190, 54))
    va = abertura(G, [.095, .16, .375], [-.004, .020, .062]); pe = [(va, ("algodon_blanco", ARRIBA)), (abertura(G, [.09, .36], [.032, .022])[:2] + va, ("algodon_bordo", PROPIO))]; poner_arriba(G, V, (900, 280), ("traje_blanco", EXT), [A], [(ab, None)], clase="saco", pinta1=pe, pinta2=pe); vista(G, V, w, ("traje_blanco", EXT), .10, .428, .020, 6); solapas(G, V, .10, w=w); cuello(T, G, ("algodon_blanco", ARRIBA), .062, .060, (0, -.022), .030, .026, .022, .8); corbata(G, T)
    poner_brazos(G, [V], (440, 110), desnudo=False, cierra=(1.15, 1.75)); poner_calzado(G, "zapato", [A], suela="goma"); maletin(G)
    H = P.pelo_corto(G.R, .80, .6, 23, .9, -1); C = cara(G, [(H, .006), (T, .014)], pestana=.9, ceja=1.1); pelo(G, H, C, (520, 130)); return G

@persona
def h_camisa():
    G = Gente("h_camisa", 1.79, .181, .085, 1.01, .008, tinte={1: "a9c3d8", 2: "b49a74", 3: "3a2417", 4: "dba882", 5: "5a3a26"}, **(HOM | dict(mand=1.02, nariz=1.04, ojo=1.03, mejilla=.98))); A = pantalon(G, 1.0, .90, .40, 300); ab = abertura(G, [.24, .30, .40, .44], [-.004, .006, .036, .045])
    T = vestir(torso(G, HOMBRE_E, eng=.003, plg=.9, sem=9, hueco=.03, sobre=A), mangas(G, "codo", 1.06, 1.0, 3)); poner_abajo(G, A, tapas=[T]); poner_arriba(G, T, (900, 260), tapas=[A], pinta=[(ab, ("piel", PIEL))]); cuello(T, G, ("algodon_blanco", ARRIBA), .064, .060, (0, -.022), .028, .030, .026, 24); botones(G, T, (.215, .145, .075, .005, -.065), ("plastico_blanco", PROPIO), .006)
    poner_brazos(G, [T], g=1.18); poner_calzado(G, "zapato", [A], suela="goma"); H = P.pelo_corto(G.R, 1.15, .4, 31, 1, -1); C = cara(G, [(H, .006), (T, .014)], pestana=.9, iris="iris_claro"); pelo(G, H, C, (520, 130)); barba(G, C, 5); return G
@persona
def h_campera():
    G = Gente("h_campera", 1.77, .182, .085, 1.02, .010, tinte={1: "d8d6cf", 2: "3a4a63", 3: "2b1c14", 4: "b67f5c", 5: "8c2f2a", 6: "3f4a45"}, **(HOM | dict(ancho=1.02, mejilla=1.06, nariz_a=1.12, menton=1.0, labio=.85))); w = ([-.2, .07, .12, .20, .30, .375], [-.03, -.03, -.004, .022, .040, .052]); ab = abertura(G, *w); A = pantalon(G, 1.0, .94, .55, 800)
    T = torso(G, HOMBRE_E, plg=.5, largo=.02); V = vestir(torso(G, HOMBRE, eng=.016, plg=1.0, sem=11, largo=-.135, hueco=.03, sobre=A, aire=.022), mangas(G, "elastico", 1.10, 1.1, 6)); poner_abajo(G, A, tapas=[V], mr=("jean", ABAJO)); camisa_abajo(G, T, V, ab, (110, 30), pinta=[(escote(G, .366, .078), ("piel", PIEL))])
    pe = [(abertura(G, [.12, .20, .30, .375], [-.004, .022, .040, .052]), ("algodon_blanco", ARRIBA))]; poner_arriba(G, V, (900, 270), ("nylon_blanco", EXT), [A], [(ab[:2] + [lambda P_: P_[:, 1] - .015], None)], pinta1=pe, pinta2=pe); vista(G, V, w, ("nylon_blanco", EXT), .115, .428, .026, 6); cierre(G, V, -.125, .115); cuello_alto(G, V, ("nylon_blanco", EXT), alto=.042, abre=30); poner_brazos(G, [V], (440, 110), desnudo=False); poner_calzado(G, "zapatilla", [A], mr=("cuero_blanco", PROPIO))
    K = gorra(G); H = P.bajo_gorra(P.pelo_corto(G.R, .8, .2, 13), K, G.R); C = cara(G, [(H, .006), (K, .006), (T, .012)], pestana=.9); pelo(G, H, C, (300, 80), [K]); return G
@persona
def h_buzo():
    G = Gente("h_buzo", 1.75, .176, .083, 1.0, .004, tinte={1: "7d8791", 2: "6b6a4f", 3: "1c1412", 4: "8d5c3f", 5: "eceae4"}, **(HOM | dict(ancho=.99, mand=.92, menton=.90, nariz_a=1.18, labio=1.05, ojo=1.10, mejilla=1.0))); k = G.k; A = pantalon(G, 1.08, 1.02, .85, 900)
    for i, (_, s) in enumerate(LADOS): A.caja(((G.J[MUI + i][0] + .078 * k * s), -.008 * k, .665 * k), (.020 * k, .056 * k, .070 * k), .012 * k, k=.006)
    T = vestir(torso(G, HOMBRE, eng=.012, plg=1.1, sem=14, largo=-.140, hueco=.03, sobre=A, aire=.018, extra=capucha(k)), mangas(G, "elastico", 1.12, 1.15, 12)); poner_abajo(G, A, (700, 210), tapas=[T]); poner_arriba(G, T, (960, 270), tapas=[A])
    G.fijo("bolsillo", [manto(T, [frente(T, G, [(x * a, z) for x in np.linspace(-1, 1, 5)]) for z, a in ((-.090, .115), (-.025, .115), (.045, .075))], ("algodon_blanco", ARRIBA), .015, .006)] + [soga(frente(T, G, [(.030 * s, .345), (.034 * s, .28), (.033 * s, .215)]) + (0, .004, 0), .0032, ("algodon_blanco", PROPIO), 3) for s in (-1, 1)], []); poner_brazos(G, [T], (440, 110), desnudo=False); poner_calzado(G, "zapatilla", [A], e=1.03)
    H = rulos(G.R, 15, 17, 66, 9, 3); C = cara(G, [(H, .006), (T, .012)], pestana=1.0, labio="labios_osc"); pelo(G, H, C, (560, 140), alisa=4); return G
@persona
def h_mayor():
    CA = (PELAJE, PROPIO); G = Gente("h_mayor", 1.70, .174, .086, 1.02, .016, tinte={1: "dfe3e6", 2: "5a5348", 4: "d8a68a", 5: "4c4640", 6: "6b5a45"}, **(HOM | dict(mand=1.02, menton=1.0, mejilla=1.06, nariz=1.12, nariz_a=1.14, labio=.60, ojo=1.0, abierto=.88, cuello=.98, cejas_g=1.25))); w = ([.05, .10, .16, .28, .375], [-.03, -.004, .016, .040, .054]); ab = abertura(G, *w); A = pantalon(G, 1.04, 1.0, .5, 1100)
    T = vestir(torso(G, HOMBRE, barriga=.026, plg=.7, sem=16, largo=-.10), mangas(G, "camisa", 1.04, 1.0, 14)); V = chaleco(G, A, .012, -.125, .026); poner_abajo(G, A, mr=("tela_gris", ABAJO), tapas=[V]); poner_arriba(G, T, (640, 222), tapas=[tapado(V, ab, .004), A], tapa1=[bajo_sisa(G, tapado(V, ab, .004)), dentro(A, .005)], hunde=[tapado(V, ab, -.002), dentro(A, .001)], hondo=.019); pe = [(ab, ("algodon_blanco", ARRIBA))]; G.poner("chaleco", V, .0050, (420, 130), ("gabardina", EXT), [(ab, None)], tapa=[dentro(T, .008), dentro(A, .008)], pinta1=pe, pinta2=pe, suave=0, corta=sisas(G), cose=sisas(G, (.075, .105, .112)), corta1=[V.hueco], infla=lambda V: np.full(len(V), .003)); vista(G, V, w, ("gabardina", EXT), .10, .428, .018, 6); botones(G, V, (.08, .015, -.05), ("plastico_negro", PROPIO), .007)
    cuello(T, G, ("algodon_blanco", ARRIBA), .063, .060, (0, -.022), .028, .030, .026, .8); poner_brazos(G, [T], (440, 110), desnudo=False); poner_calzado(G, "zapato", [A], suela="goma"); K = boina(G);
    H = P.bajo_gorra(P.pelo_corto(G.R, .75, .1, 17), K, G.R); C = cara(G, [(H, .006), (K, .006), (T, .014)], pestana=.6, mc=CA); pelo(G, H, C, (300, 80), [K], mr=CA); barba(G, C, 6, True, False, mr=CA); lentes(G, ("plastico_negro", PROPIO), 47, 37); return G
@persona
def h_turista():
    G = Gente("h_turista", 1.80, .184, .087, 1.02, .012, tinte={1: "e0b45a", 2: "c3b091", 3: "8a5a30", 4: "e8a98c", 5: "e6dcc4"}, **(HOM | dict(ancho=1.03, mand=1.04, mejilla=1.10, nariz=1.04, cuello=1.0))); k = G.k; A = cortar_piernas(G, pantalon(G, 1.08, 1.0, .7, 1300), .52, 1.10); ab = abertura(G, [.20, .30, .40, .44], [-.004, .014, .044, .050])
    T = vestir(torso(G, HOMBRE_E, barriga=.034, eng=.012, plg=1.2, sem=18, largo=-.165, hueco=.05, sobre=A, aire=.020), mangas(G, "corta", 1.18, 1.2, 15, largo=.205)); poner_abajo(G, A, (440, 140), tapas=[T]); poner_arriba(G, T, (820, 240), tapas=[A], pinta=[(ab, ("piel", PIEL))]); cuello(T, G, ("algodon_blanco", ARRIBA), .066, .062, (0, -.022), .026, .034, .030, 26); botones(G, T, (.17, .09, .01, -.07, -.14), ("plastico_blanco", PROPIO), .007)
    L = piernas_piel(G, 1.04); me = [(lambda V: .165 * k - V[:, 2], ("algodon_blanco", PROPIO))]; G.poner("piernas", L, .0040, (270, 84), ("piel", PIEL), me, tapa=[dentro(A, .012), lambda V: V[:, 2] - .66 * k], tapa1=[dentro(A, .004), lambda V: V[:, 2] - .56 * k], sim=True); poner_brazos(G, [T], g=1.18, an=1.03); poner_calzado(G, "zapatilla", mr=("cuero_blanco", PROPIO), tapas=[L])
    N = ("plastico_negro", PROPIO); c = frente(T, G, [(0, .075)])[0] + (0, .034, 0); q = np.array([(.050, .24, .115), (.074, .22, .20), (.086, .16, .30), (.080, .06, .385), (.064, .004, .41)]) * k; tira = lambda n, h: [sobre(T, q * (s, 1, 1) + G.J[TOR_], (.022, .022, .022, .020, .009), h, N, n) for s in (-1, 1)]; G.fijo("camara", [*tira(6, .0045), cajita(c, (.062, .024, .040), N), torneado([(.030, 0), (.030, .034), (.024, .040), (.022, .034), (0, .030)], [N, N, N, ("vidrio_oscuro", PROPIO)], 10, c + (0, .022, -.003), (0, 1, 0))], [*tira(5, .0085), cajita(c, (.062, .040, .040), N)], C2=Campo().caja(c, (.062, .040, .044), .01), mat2=N, clase="tronco")
    K = sombrero(G); H = P.bajo_gorra(P.pelo_corto(G.R, .8, .2, 19), K, G.R); C = cara(G, [(H, .006), (K, .006), (T, .014)], pestana=.7); pelo(G, H, C, (210, 60), [K]); lentes(G, N, 50, 42, True); return G
@persona
def h_obrero():
    G = Gente("h_obrero", 1.76, .186, .087, 1.02, .012, tinte={1: "3f5674", 2: "4a4f57", 3: "2a1b13", 4: "a8704e", 5: "6b4a2e"}, **(HOM | dict(ancho=1.03, mand=1.06, menton=1.04, nariz=1.05, nariz_a=1.10))); k = G.k; o = G.J[TOR_][2]; A = pantalon(G, 1.06, 1.0, .8, 1500); w = ([-.3, .10, .142, .15, .24, .375], [-.03, -.03, -.004, .001, .026, .056]); ab = abertura(G, *w)
    T = vestir(torso(G, HOMBRE_E, barriga=.012, plg=.8, sem=20, largo=-.12, sobre=A, hueco=.02), mangas(G, "camisa", 1.06, 1.1, 18)); V = chaleco(G, A, .016, -.150, .012, sem=22, plg=.7, corre=.006); cu = abertura(G, [.27, .31, .40, .44], [-.004, .010, .038, .046]); poner_abajo(G, A, (560, 180), tapas=[V]); poner_arriba(G, T, (540, 206), tapas=[tapado(V, ab, .004), A], tapa1=[bajo_sisa(G, tapado(V, ab, .004), .006, .085), dentro(A, .005)], hondo=.019, pinta=[(cu, ("piel", PIEL))]); RE = ("reflectante", PROPIO); pe = [(ab, ("algodon_blanco", ARRIBA))]
    ho = [(P.banda(o + z * k, .050), RE) for z in (-.060, .115)]; ve = [([lambda P_, q=q: q * P_[:, 0] - .076 * k, lambda P_, q=q: .126 * k - q * P_[:, 0], lambda P_: P_[:, 2] - o - .115 * k], RE) for q in (-1, 1)]; G.poner("chaleco", V, .0050, (470, 190), ("chaleco_fluo", PROPIO), [*ho, *ve, (ab, None)], tapa=[dentro(T, .008), dentro(A, .008)], pinta1=[*ho, *pe], pinta2=pe, suave=0, poda=2, corta=sisas(G, corre=.006), cose=sisas(G, (.075, .105, .112), .006), corta1=[V.hueco], infla=lambda V: np.full(len(V), .003)); cierre(G, V, -.145, .152, ("plastico_negro", PROPIO), .010, 4); vista(G, V, w, ("chaleco_fluo", PROPIO), .16, .428, .020, 6); cuello(T, G, ("algodon_blanco", ARRIBA), .065, .061, (0, -.022), .028, .030, .026, 20, sube=.019)
    poner_brazos(G, [T], (440, 110), desnudo=False, g=1.24); poner_calzado(G, "bota", [A], suela="goma", e=1.02); K = casco(G); H = P.bajo_gorra(P.pelo_corto(G.R, .75, .1, 25), K, G.R); C = cara(G, [(H, .006), (K, .006), (T, .014)], pestana=.8); pelo(G, H, C, (240, 70), [K]); barba(G, C, 4.0); return G
@persona
def h_reparto():
    G = Gente("h_reparto", 1.74, .178, .084, 1.01, .008, tinte={1: "2f3338", 2: "2a3140", 3: "1f1512", 4: "c08a68", 5: "e0632c"}, **(HOM | dict(mand=.95, menton=.93, nariz=1.0, mejilla=1.04, labio=.8))); k = G.k; A = pantalon(G, .98, .80, .6, 1700)
    T = vestir(torso(G, HOMBRE, eng=.014, plg=1.0, sem=24, largo=-.135, hueco=.03, sobre=A, aire=.020), mangas(G, "elastico", 1.08, 1.0, 20)); poner_abajo(G, A, tapas=[T], mr=("algodon_gris", ABAJO)); poner_arriba(G, T, (880, 260), ("nylon_blanco", ARRIBA), [A]); cierre(G, T, -.125, .36); cuello_alto(G, T, ("nylon_blanco", ARRIBA), alto=.040, abre=10)
    mochila(G, T, .185, .195, .165, -.300, .215, cubo=True, tris=(110, 28), correa=.046); poner_brazos(G, [T], (440, 110), desnudo=False); poner_calzado(G, "zapatilla", [A], mr=("cuero_blanco", PROPIO), e=1.02); K = gorra(G); H = P.bajo_gorra(P.pelo_corto(G.R, .8, .2, 29), K, G.R); C = cara(G, [(H, .006), (K, .006), (T, .014)], pestana=.9); pelo(G, H, C, (300, 80), [K]); barba(G, C, 4.6); return G
NIN = P.NICO | dict(ancho=1.03, mand=.84, menton=.72, ceja=.45, nariz=.74, nariz_a=.90, puente=.76, labio=.70, boca=.88, mejilla=1.13, pomulo=.95, ojo=1.24, cuello=.62, nuez=0, cz=.89, oreja=.98, cejas_g=.72, cejas_z=2.0, sonrisa=2.4, edad=0)
@persona
def n_nena():
    G = Gente("n_nena", 1.80, .144, .070, 1.27, .038, esc=.725, tinte={1: "f0f1f2", 2: "2f4468", 3: "5a3620", 4: "e0ae8e", 5: "c84f73"}, **(NIN | dict(labio=.86, cejas_g=.62, mand=.82))); k = G.k
    F = pollera(G, [(.50, .215, .180, .196), (.62, .200, .165, .180), (.78, .182, .146, .158), (.92, .166, .128, .134), (1.0, .152, .121, .118), (1.06, .146, .118, .112)], (13, .011), 9, plg=.3, quiebre=.45); T = vestir(torso(G, NINO, plg=.8, sem=26, largo=-.055, hueco=.02, sobre=F, aire=.006, base=.146), mangas(G, "corta", .96, .8, 22, largo=.165, hombro=.98))
    G.poner("abajo", F, .0050, (560, 170), ("tela_gris", ABAJO), clase="falda", tapa=[dentro(T, .007)], hunde=[dentro(T, .001), lambda V: V[:, 2] - T.ruedo + .016], hondo=.018); poner_arriba(G, T, (680, 200), tapas=[F]); cuello(T, G, ("algodon_blanco", ARRIBA), .060, .057, (0, -.018), .024, .030, .022, .8); L = piernas_piel(G, .86); G.poner("piernas", L, .0040, (300, 90), ("piel", PIEL), [(lambda V: .405 * k - V[:, 2], ("algodon_blanco", PROPIO))], tapa=[lambda V: V[:, 2] - .62 * k], sim=True)
    mochila(G, T); poner_brazos(G, [T], an=.82, e=.94, g=1.14); poner_calzado(G, "zapato", tapas=[L], mr=("cuero_negro", PROPIO), suela="goma", e=.98); R = G.R; H = P.craneo(R, 0); H = tirante(R, (180, 20), 24, 5, vol=8, gr=10)
    for s in (-1, 1): P.cola(H, R, 118 * s, 78, 120, 13, 3 + s)
    C = cara(G, [(H, .003), (T, .012)], pestana=1.5); pelo(G, H, C, (680, 180), [T]); return G
@persona
def n_nene():
    G = Gente("n_nene", 1.80, .147, .070, 1.27, .038, esc=.75, tinte={1: "3f66a0", 2: "5b6066", 3: "3a2416", 4: "c58d6a", 5: "3d8f6a"}, **NIN); k = G.k; A = pantalon(G, .90, 1.0, .6, 300)
    T = vestir(torso(G, NINO, eng=.004, plg=.9, sem=28, hueco=.03, sobre=A, base=.146), mangas(G, "elastico", 1.0, .9, 24)); poner_abajo(G, A, (560, 170), ("gabardina", ABAJO), [T]); poner_arriba(G, T, (780, 230), tapas=[A]); cuello(T, G, ("algodon_blanco", PROPIO), .060, .057, (0, -.018), .026, .028, .022, .8); mochila(G, T, sem=6); poner_brazos(G, [T], (440, 110), desnudo=False, an=.84, e=.94, g=1.14); poner_calzado(G, "zapatilla", [A], mr=("cuero_blanco", PROPIO), e=1.02)
    H = P.pelo_corto(G.R, 1.12, 2.0, 11, 1.2); C = cara(G, [(H, .006), (T, .012)], pestana=1.0); pelo(G, H, C, (560, 150)); return G

# ================================================================ principal ================================================================
def hacer(i):
    t = time.time(); B.limpiar(); G = construir(PERSONAS[i]()); guardar(G); print(f"{i}: {' '.join(str(len(n['F'])) for n in G.niv)} triangulos, {' '.join(str(len(n['V'])) for n in G.niv[:2])} vertices, {G.H:.2f} m, {time.time() - t:.0f} s\n    {detalle(G)}", flush=True); return G
if __name__ == "__main__":
    a = sys.argv[1:]; que = a[0] if a else "todo"; ids = a[1:] or list(PERSONAS); hay = lambda i: os.path.exists(os.path.join(TMP, i + ".npz")); hoja = lambda n: os.path.join(os.environ.get("HOJAS", TMP), n + ".jpg"); nom = "_".join(ids[:4])
    if que in ("todo", "hacer"): [hacer(i) for i in ids if que == "hacer" or not hay(i)]
    if que in ("todo", "exportar"): exportar([i for i in ids if hay(i)])
    if que == "ver": ver(ids, hoja("ver_" + nom)); print(hoja("ver_" + nom))
    if que == "caras": caras(ids, hoja("caras_" + nom)); print(hoja("caras_" + nom))
    if que == "cerca": cerca(ids, hoja("cerca_" + nom)); print(hoja("cerca_" + nom))
    if que == "lejos": lejos(ids, hoja("lejos_" + nom)); print(hoja("lejos_" + nom))
    if que == "tris":
        for i in ids:
            if hay(i): h = Hecha(i); print(i, *[len(n["F"]) for n in h.niv], f"{h.H:.2f}")

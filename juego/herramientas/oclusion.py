#!/usr/bin/env python3
"""Vuelve a medir la oclusion ambiental de los modelos ya exportados (canal rojo de cada vertice) y la escribe en el mismo .imp. No toca la forma ni nada mas.
Uso: oclusion.py [-n] [-c] [-p] [-t] paquete.imp [paquete.imp ...]      (-n: solo cuenta lo que cambiaria; -t: solo aclara telas; -c: conserva lo que habia salvo donde daba cero, para los paquetes
que llevan hollin encima de la oclusion: motores, motores2 y motores4; -p: con el piso en z = 0, para lo que se apoya en el suelo: centro, plataformas, campo, barrio, bases, gigante)
Por que: Blender la mide justo en los vertices, y muchos quedan debajo de un cordon de soldadura, una cinta o una brida. Ahi da cero, y la chapa entera que cuelga
de esos vertices salia negra del lado de la sombra: el tanque_alli tenia 0,27 de promedio cuando a la vista casi todo es cielo abierto.
Como: se tiran rayos desde adentro de cada triangulo (mas puntos cuanto mas grande), se descartan los puntos enterrados en otra pieza (sus rayos dan contra el lado
de adentro) y cada vertice junta lo de sus triangulos, pesado por area. Los vertices que comparten lugar y miran igual reciben lo mismo: no queda ninguna costura.
La lejania cuenta: algo pegado tapa entero y a 'dist' ya no tapa nada. dist sale del tamano de la pieza. Necesita numba."""
import json, os, re, struct, sys, time, zlib
import numpy as np
from numba import njit, prange
VT = np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("uv", "<f4", 2), ("c", "u1", 4), ("m", "u1"), ("z", "u1"), ("f", "u1"), ("_", "u1")])
TELAS = re.compile(r"algodon|jean|gabardina|nylon|tela_|manta$|mosquitero")   # la ropa y las lonas son dos capas a 2 mm, y en las ondas una cruza a la otra: hay que medir desde afuera de las dos
CLAROS = ("vidrio", "rejilla", "calco", "bolsa_plastica", "pet", "pet_verde", "pet_azul", "agua_tanque")   # no tapan la luz

# ---------- Arbol de cajas ----------
@njit(cache=True)
def arbol(lo, hi, C, hoja=4):
    n = len(C); orden = np.arange(n); N = max(2 * n, 2); L = np.zeros((N, 3)); H = np.zeros((N, 3)); a = np.zeros(N, np.int32); b = np.zeros(N, np.int32)   # b > 0: hoja con b triangulos desde a; si no, hijos en a y a + 1
    pila = np.zeros((96, 3), np.int64); pila[0] = (0, 0, n); sp = 1; libres = 1
    while sp:
        sp -= 1; k, i, j = pila[sp]
        for e in range(3):
            l, h = 1e30, -1e30
            for q in range(i, j): l = min(l, lo[orden[q], e]); h = max(h, hi[orden[q], e])
            L[k, e] = l; H[k, e] = h
        if j - i <= hoja: a[k] = i; b[k] = j - i; continue
        # corte por el costo de superficie en 12 tramos del eje mas largo de los centros
        cl = np.full(3, 1e30); ch = np.full(3, -1e30)
        for q in range(i, j):
            for e in range(3): v = C[orden[q], e]; cl[e] = min(cl[e], v); ch[e] = max(ch[e], v)
        e = int(np.argmax(ch - cl)); an = ch[e] - cl[e]; m = (i + j) // 2
        if an > 0:
            B = 12; cn = np.zeros(B, np.int64); bl = np.full((B, 3), 1e30); bh = np.full((B, 3), -1e30)
            for q in range(i, j):
                t = orden[q]; s = min(B - 1, int((C[t, e] - cl[e]) / an * B)); cn[s] += 1
                for w in range(3): bl[s, w] = min(bl[s, w], lo[t, w]); bh[s, w] = max(bh[s, w], hi[t, w])
            mejor, corte = 1e30, -1
            for s in range(1, B):
                c = 0.0
                for (u, v) in ((0, s), (s, B)):
                    l0, l1, l2, h0, h1, h2, nn = 1e30, 1e30, 1e30, -1e30, -1e30, -1e30, 0
                    for w in range(u, v):
                        if cn[w]: nn += cn[w]; l0 = min(l0, bl[w, 0]); l1 = min(l1, bl[w, 1]); l2 = min(l2, bl[w, 2]); h0 = max(h0, bh[w, 0]); h1 = max(h1, bh[w, 1]); h2 = max(h2, bh[w, 2])
                    if nn: x, y, z = h0 - l0, h1 - l1, h2 - l2; c += nn * (x * y + y * z + z * x)
                    else: c = 1e30
                if c < mejor: mejor, corte = c, s
            if corte > 0:
                x = i; y = j - 1
                while x <= y:
                    if min(B - 1, int((C[orden[x], e] - cl[e]) / an * B)) < corte: x += 1
                    else: orden[x], orden[y] = orden[y], orden[x]; y -= 1
                if i < x < j: m = x
        a[k] = libres; b[k] = 0; pila[sp] = (libres, i, m); pila[sp + 1] = (libres + 1, m, j); sp += 2; libres += 2
    return L[:libres], H[:libres], a[:libres], b[:libres], orden

@njit(cache=True, fastmath=True)
def rayo(ox, oy, oz, dx, dy, dz, tm, L, H, a, b, A, E1, E2):
    """Lo primero que toca antes de tm: (distancia, triangulo) o (tm, -1)."""
    ix, iy, iz = 1 / (dx if abs(dx) > 1e-12 else 1e-12), 1 / (dy if abs(dy) > 1e-12 else 1e-12), 1 / (dz if abs(dz) > 1e-12 else 1e-12); pila = np.empty(96, np.int32); pila[0] = 0; sp = 1; r = -1
    while sp:
        sp -= 1; k = pila[sp]; x0 = (L[k, 0] - ox) * ix; x1 = (H[k, 0] - ox) * ix; y0 = (L[k, 1] - oy) * iy; y1 = (H[k, 1] - oy) * iy; z0 = (L[k, 2] - oz) * iz; z1 = (H[k, 2] - oz) * iz
        t0 = max(max(min(x0, x1), min(y0, y1)), max(min(z0, z1), 0.0)); t1 = min(min(max(x0, x1), max(y0, y1)), min(max(z0, z1), tm))
        if t0 > t1: continue
        if b[k]:
            for q in range(a[k], a[k] + b[k]):
                px = dy * E2[q, 2] - dz * E2[q, 1]; py = dz * E2[q, 0] - dx * E2[q, 2]; pz = dx * E2[q, 1] - dy * E2[q, 0]; det = E1[q, 0] * px + E1[q, 1] * py + E1[q, 2] * pz
                if abs(det) < 1e-18: continue
                f = 1 / det; sx, sy, sz = ox - A[q, 0], oy - A[q, 1], oz - A[q, 2]; u = f * (sx * px + sy * py + sz * pz)
                if u < 0 or u > 1: continue
                qx = sy * E1[q, 2] - sz * E1[q, 1]; qy = sz * E1[q, 0] - sx * E1[q, 2]; qz = sx * E1[q, 1] - sy * E1[q, 0]; v = f * (dx * qx + dy * qy + dz * qz)
                if v < 0 or u + v > 1: continue
                t = f * (E2[q, 0] * qx + E2[q, 1] * qy + E2[q, 2] * qz)
                if 0 < t < tm: tm = t; r = q
        else: pila[sp] = a[k]; pila[sp + 1] = a[k] + 1; sp += 2
    return tm, r

@njit(cache=True, parallel=True, fastmath=True)
def medir(P, Q, T, Ng, dist, eps, R, L, H, a, b, A, E1, E2, Nh, piso):
    """P: puntos; Q: triangulo de cada uno. Devuelve cuanta luz llega (0..1) y que parte de los rayos dio contra un lado de adentro."""
    n = len(P); luz = np.zeros(n, np.float32); dentro = np.zeros(n, np.float32)
    for i in prange(n):
        nx, ny, nz = Ng[Q[i]]; s = 1.0 if nz >= 0 else -1.0; w = -1 / (s + nz); v = nx * ny * w; ux, uy, uz = 1 + s * nx * nx * w, s * v, -s * nx; vx, vy, vz = v, s + ny * ny * w, -ny
        e_ = eps[i]; ox, oy, oz = P[i, 0] + nx * e_, P[i, 1] + ny * e_, P[i, 2] + nz * e_; g0 = (i * 0.7548776662466927) % 1.0; g1 = (i * 0.5698402909980532) % 1.0; oc = 0.0; ad = 0
        for k in range(R):
            c2 = (k + g0) / R; ra = c2 ** .5; an = 6.283185307 * ((k * 0.6180339887498949 + g1) % 1.0); x, y, z = ra * np.cos(an), ra * np.sin(an), (1 - c2) ** .5
            dx, dy, dz = ux * x + vx * y + nx * z, uy * x + vy * y + ny * z, uz * x + vz * y + nz * z; t, q = rayo(ox, oy, oz, dx, dy, dz, dist, L, H, a, b, A, E1, E2)
            tp = -oz / dz if piso > 0 and oz > 0 and dz < -1e-6 else 1e9; op = 1 - tp / piso if tp < piso else 0.0
            if q < 0: oc += op
            if q >= 0: oc += max(1 - t / dist, op); ad += (dx * Nh[q, 0] + dy * Nh[q, 1] + dz * Nh[q, 2]) > 0
        luz[i] = 1 - oc / R; dentro[i] = ad / R
    return luz, dentro

def distancia(X):
    """Hasta donde tapa: segun lo ancho de la pieza (la mediana de sus tres medidas), entre 1 cm y 3 m."""
    return float(np.clip(.9 * np.median(np.ptp(X, axis=0)), .01, 3.0))

ALTO = re.compile(r"torre_(tramo|cima|grua|brazo)|captura_|mesa_|erector$|cables_tramo|bajada_casa|.*__")   # van sobre otra cosa: su z = 0 no es el suelo
def oclusion(V, I, nom, dist, rayos=40, piso=0.0):
    """V, I: vertices y triangulos de un nivel. nom: nombre de cada material. Devuelve 0..1 por vertice."""
    X = V["p"].astype(np.float64); T = I.reshape(-1, 3).astype(np.int64); E1 = X[T[:, 1]] - X[T[:, 0]]; E2 = X[T[:, 2]] - X[T[:, 0]]; Ng = np.cross(E1, E2); a2 = np.linalg.norm(Ng, axis=1); ok = a2 > 1e-14; Ng = Ng / np.maximum(a2, 1e-30)[:, None]; area = a2 / 2
    claro = np.array([n in CLAROS for n in nom] or [False])[V["m"]][T[:, 0]]; luz = np.array([n == "calco" or n.startswith(("luz_", "led_")) for n in nom] or [False]); tapa = ok & ~claro
    if not tapa.any(): return np.ones(len(V), np.float32)
    # la cara mira para donde miran sus normales: un triangulo dado vuelta mediria para adentro
    n = V["n"].astype(np.float64) / 32767; z = 1 - np.abs(n).sum(1); neg = z < 0; q = n.copy(); q[neg] = (1 - np.abs(n[neg][:, ::-1])) * np.where(n[neg] >= 0, 1, -1); Nv = np.concatenate([q, z[:, None]], 1); Nv /= np.maximum(np.linalg.norm(Nv, axis=1, keepdims=True), 1e-9); vuelta = (Ng * Nv[T].sum(1)).sum(1) < 0; Nm = np.where(vuelta[:, None], -Ng, Ng)
    t = np.flatnonzero(tapa); A = X[T[t, 0]]; e1, e2 = E1[t], E2[t]; lo = np.minimum(A, np.minimum(A + e1, A + e2)); hi = np.maximum(A, np.maximum(A + e1, A + e2)); Lb, Hb, ab, bb, orden = arbol(lo, hi, (lo + hi) / 2)
    # puntos: uno en el medio de los triangulos chicos; en los grandes, una serie pareja de hasta 24
    m = np.flatnonzero(ok); largo = np.sqrt(np.maximum((E1[m] ** 2).sum(1), np.maximum((E2[m] ** 2).sum(1), ((E2[m] - E1[m]) ** 2).sum(1)))); k = np.clip(np.ceil(np.maximum(largo / dist * 2.5, area[m] / (.12 * dist * dist))), 1, 24).astype(np.int64); Q = np.repeat(m, k); j = np.arange(len(Q)) - np.repeat(np.cumsum(k) - k, k); kk = np.repeat(k, k)
    r1 = np.sqrt((j + .5) / kk); r2 = (j * 0.6180339887498949 + .5) % 1.0; b0, b1, b2 = 1 - r1, r1 * (1 - r2), r1 * r2; u = kk == 1; b0[u] = b1[u] = b2[u] = 1 / 3; W = np.stack([b0, b1, b2], 1); P = (X[T[Q]] * W[:, :, None]).sum(1); tela = np.array([bool(TELAS.match(n)) for n in nom] or [False])[V["m"]][T[Q, 0]]; eps = np.where(tela, max(2e-5, min(.006, dist * .02)), max(2e-5, dist * 4e-4))
    l, d = medir(P, Q, T, Nm, dist, eps, rayos, Lb, Hb, ab, bb, A[orden], e1[orden], e2[orden], Nm[t][orden], piso); peso = np.where(d > .55, 0.0, area[Q] / kk)   # enterrado: casi todo lo que ve es el lado de adentro de otra pieza
    # del punto a los vertices, con los que comparten lugar y miran igual
    cl = np.concatenate([np.round(X / max(1e-5, dist * 2e-4)), np.round(Nv * 8)], 1).astype(np.int64); _, inv = np.unique(cl, axis=0, return_inverse=True); inv = inv.reshape(-1); nv = int(inv.max()) + 1; num = np.zeros(nv); den = np.zeros(nv); w = W ** 1.5
    for c in range(3): g = inv[T[Q, c]]; num += np.bincount(g, l * peso * w[:, c], nv); den += np.bincount(g, peso * w[:, c], nv)
    r = np.where(den > 1e-12, num / np.maximum(den, 1e-12), .35)[inv]; r[luz[V["m"]]] = 1; return np.clip(r, 0, 1).astype(np.float32)

# ---------- Archivo ----------
def leer(f):
    b = open(f, "rb").read(); v, n, m = struct.unpack("<III", b[4:16]); assert b[:4] == b"IGMP" and v == 1, f; J = json.loads(zlib.decompress(b[16:16 + m])); i = 16 + m; S = []
    for M in J["mallas"]:
        for l in M["lod"]:
            q = []
            for n_, s in ((l["v"], 36), (l["i"], 4)): c, = struct.unpack("<I", b[i:i + 4]); q.append(np.cumsum(np.frombuffer(zlib.decompress(b[i + 4:i + 4 + c]), "u1").reshape(s, n_), axis=1, dtype="u1").T.copy()); i += 4 + c
            S.append((q[0].reshape(-1).view(VT).copy(), q[1].reshape(-1).view("<u4").copy()))
    return J, b[:16 + m], S
def flujo(a, s):
    b = np.frombuffer(a.tobytes(), "u1").reshape(-1, s).T; d = np.empty_like(b)
    if b.shape[1]: d[:, 0] = b[:, 0]; d[:, 1:] = b[:, 1:] - b[:, :-1]
    c = zlib.compress(d.tobytes(), 9); return struct.pack("<I", len(c)) + c

if __name__ == "__main__":
    arg = sys.argv[1:]; seco = "-n" in arg; cons = "-c" in arg; conp = "-p" in arg; soltela = "-t" in arg; t0 = time.time()
    for f in [a for a in arg if not a.startswith("-")]:
        J, cab, S = leer(f); s = iter(S); R = []
        for M in J["mallas"]:
            d = None
            for l in M["lod"]:
                V, I = next(s); d = d or distancia(V["p"]); o = oclusion(V, I, J["materiales"], d, piso=.7 if conp and not ALTO.match(M["n"]) else 0.0); v = V["c"][:, 0] / 255; o = np.where(v < .12, o * .85, v) if cons else o
                if soltela: tl = np.array([bool(TELAS.match(n)) for n in J["materiales"]] or [False])[V["m"]]; o = np.where(tl & (o > v + .06), o, v); q = tl & (o > v + .06); (q.sum() > 20 and print(f"   {M['n']:28s} {q.sum()} vertices de tela: {v[q].mean():.2f} -> {o[q].mean():.2f}"))
                R.append((M["n"], V["c"][:, 0].mean() / 255, float(o.mean()), d)); V["c"][:, 0] = np.round(o * 255)
        if not seco: b = cab + b"".join(flujo(V, 36) + flujo(I, 4) for V, I in S); open(f + ".tmp", "wb").write(b); os.replace(f + ".tmp", f)
        print(f"{os.path.basename(f):18s} {len(J['mallas'])} mallas, {sum(len(V) for V, _ in S)/1e3:.0f} mil vertices: oclusion media {np.mean([r[1] for r in R]):.2f} -> {np.mean([r[2] for r in R]):.2f}, {time.time()-t0:.0f} s", flush=True)

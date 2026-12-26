#!/usr/bin/env python3
"""Compresor propio para relieves (y cualquier cuadrado de N x N numeros, N potencia de dos): onda 9/7 + codificador de rango con contextos.
Con perdida, pero medida: el error queda por debajo de un par de tercios del paso. Donde el suelo es liso no guarda nada; donde hay montanas, solo lo que se nota.
Lo lee el juego en src/core/onda.cpp: las dos partes tienen que hacer exactamente las mismas cuentas con los contextos.
Cuadrado: codifica(a, paso) -> bytes; decodifica(b, N) -> float32. El flujo empieza con el paso (f4) y el promedio (f4)."""
import struct
import numpy as np, numba as nb

A, B, C, D, K = -1.586134342059924, -.052980118572961, .882911075530934, .443506852043971, 1.149604398860241
MENOR = 16   # la banda mas gruesa

@nb.njit(cache=True, fastmath=True)
def _ida(x, t, n):   # una fila: x -> graves | agudos
    h = n // 2
    for i in range(h): t[i] = x[2 * i]; t[h + i] = x[2 * i + 1]
    for i in range(h): t[h + i] += A * (t[i] + t[min(i + 1, h - 1)])
    for i in range(h): t[i] += B * (t[h + max(i - 1, 0)] + t[h + i])
    for i in range(h): t[h + i] += C * (t[i] + t[min(i + 1, h - 1)])
    for i in range(h): t[i] += D * (t[h + max(i - 1, 0)] + t[h + i])
    for i in range(h): x[i] = t[i] * K; x[h + i] = t[h + i] / K
@nb.njit(cache=True, fastmath=True)
def _vuelta(x, t, n):
    h = n // 2
    for i in range(h): t[i] = x[i] / K; t[h + i] = x[h + i] * K
    for i in range(h): t[i] -= D * (t[h + max(i - 1, 0)] + t[h + i])
    for i in range(h): t[h + i] -= C * (t[i] + t[min(i + 1, h - 1)])
    for i in range(h): t[i] -= B * (t[h + max(i - 1, 0)] + t[h + i])
    for i in range(h): t[h + i] -= A * (t[i] + t[min(i + 1, h - 1)])
    for i in range(h): x[2 * i] = t[i]; x[2 * i + 1] = t[h + i]
@nb.njit(parallel=True, cache=True, fastmath=True)
def _pasada(a, n, ida):   # filas y columnas de la esquina de n x n
    if ida:
        for y in nb.prange(n): _ida(a[y, :n], np.empty(n, np.float32), n)
    for c in nb.prange((n + 15) // 16):
        m = min(16, n - c * 16); q = np.empty((m, n), np.float32)
        for y in range(n):
            for i in range(m): q[i, y] = a[y, c * 16 + i]
        t = np.empty(n, np.float32)
        for i in range(m):
            if ida: _ida(q[i], t, n)
            else: _vuelta(q[i], t, n)
        for y in range(n):
            for i in range(m): a[y, c * 16 + i] = q[i, y]
    if not ida:
        for y in nb.prange(n): _vuelta(a[y, :n], np.empty(n, np.float32), n)
def onda(a):
    a = np.ascontiguousarray(a, np.float32).copy(); n = a.shape[0]
    while n > MENOR: _pasada(a, n, True); n //= 2
    return a
def desonda(a):
    a = a.copy(); n = MENOR * 2
    while n <= a.shape[0]: _pasada(a, n, False); n *= 2
    return a

# ---------- codificador de rango: cada decision con dos probabilidades (una aprende rapido y la otra despacio), promediadas ----------
NC = 4096   # contextos
@nb.njit(cache=True)
def _saca(e, o):   # e: [bajo, rango, guardado, cuantos 0xFF, posicion]
    if e[0] < 0xFF000000 or e[0] > 0xFFFFFFFF:
        ac = e[0] >> 32; first = e[2]
        if e[4] >= 0: o[e[4]] = (first + ac) & 255
        e[4] += 1
        while e[3] > 0: o[e[4]] = (255 + ac) & 255; e[4] += 1; e[3] -= 1
        e[2] = (e[0] >> 24) & 255
    else: e[3] += 1
    e[0] = (e[0] & 0x00FFFFFF) << 8
@nb.njit(cache=True)
def _pon(e, o, p, q, c, bit):
    b = (e[1] * ((int(p[c]) + int(q[c])) >> 1)) >> 16
    if bit == 0: e[1] = b; p[c] += (65536 - int(p[c])) >> 4; q[c] += (65536 - int(q[c])) >> 7
    else: e[0] += b; e[1] -= b; p[c] -= int(p[c]) >> 4; q[c] -= int(q[c]) >> 7
    while e[1] < 0x1000000: e[1] = (e[1] << 8) & 0xFFFFFFFF; _saca(e, o)
@nb.njit(cache=True)
def _lee(d, s, p, q, c):   # d: [codigo, rango, posicion]
    b = (d[1] * ((int(p[c]) + int(q[c])) >> 1)) >> 16
    if d[0] < b: d[1] = b; p[c] += (65536 - int(p[c])) >> 4; q[c] += (65536 - int(q[c])) >> 7; r = 0
    else: d[0] -= b; d[1] -= b; p[c] -= int(p[c]) >> 4; q[c] -= int(q[c]) >> 7; r = 1
    while d[1] < 0x1000000:
        d[1] = (d[1] << 8) & 0xFFFFFFFF; d[0] = ((d[0] << 8) & 0xFFFFFFFF) | (s[d[2]] if d[2] < len(s) else 0); d[2] += 1
    return r
@nb.njit(cache=True)
def _clase(e):   # vecindad -> 0..15
    if e < 6: return e
    if e < 8: return 6
    if e < 11: return 7
    if e < 15: return 8
    if e < 21: return 9
    if e < 30: return 10
    if e < 45: return 11
    if e < 70: return 12
    if e < 120: return 13
    if e < 240: return 14
    return 15
@nb.njit(cache=True)
def _recorre(q, N, menor, enc, e, o, s):
    """Las mismas vueltas para guardar (enc) y para leer. q: coeficientes enteros en el orden de la onda."""
    p = np.full(NC, 32768, np.uint16); r = np.full(NC, 32768, np.uint16)
    for y in range(menor):   # banda gruesa: diferencia con el de la izquierda (o el de arriba)
        for x in range(menor):
            pr = q[y, x - 1] if x else (q[y - 1, x] if y else 0); v = q[y, x] - pr if enc else 0; z = _entero(v, enc, e, o, s, p, r)
            if not enc: q[y, x] = pr + z
    n = menor; niv = 0
    while n < N:
        for b in range(3):   # 0: agudos en x; 1: agudos en y; 2: los dos
            x0 = 0 if b == 1 else n; y0 = 0 if b == 0 else n; hay = n > menor; px = x0 // 2; py = y0 // 2; bl = 8; m = n // bl; bk = np.zeros((m + 1, m + 2), np.uint8); fin = min(niv, 7)
            for j in range(m):
                for i in range(m):
                    # bloque de 8 x 8: primero, si esta vacio
                    X = x0 + i * bl; Y = y0 + j * bl; lleno = 0; pa = 0
                    if hay:
                        for v in range(4):
                            for u in range(4): pa += abs(q[py + j * 4 + v, px + i * 4 + u])
                        pa = 3 if pa > 7 else 2 if pa > 2 else 1 if pa > 0 else 0
                    if enc:
                        for v in range(bl):
                            for u in range(bl):
                                if q[Y + v, X + u] != 0: lleno = 1
                    c = 3000 + (bk[j, i + 1] + bk[j + 1, i] + bk[j, i + 2]) * 4 + pa + 16 * (2 if b == 2 else b)
                    if enc: _pon(e, o, p, r, c, lleno)
                    else: lleno = _lee(e, s, p, r, c)
                    bk[j + 1, i + 1] = lleno
                    if not lleno:
                        if not enc:
                            for v in range(bl):
                                for u in range(bl): q[Y + v, X + u] = 0
                        continue
                    for v in range(bl):
                        for u in range(bl):
                            x = X + u; y = Y + v; W = abs(q[y, x - 1]) if x > x0 else 0; N1 = abs(q[y - 1, x]) if y > y0 else 0; WW = abs(q[y, x - 2]) if x > x0 + 1 else 0; NN = abs(q[y - 2, x]) if y > y0 + 1 else 0
                            NW = abs(q[y - 1, x - 1]) if x > x0 and y > y0 else 0; NE = abs(q[y - 1, x + 1]) if y > y0 and x + 1 < x0 + n and (v > 0 and u < 7 or v == 0) else 0; pp = abs(q[(y - y0) // 2 + py, (x - x0) // 2 + px]) if hay else 0
                            otra = abs(q[y, x - n]) if b == 2 else (abs(q[y - n, x + n]) if b == 1 else 0)   # la banda ya leida del mismo nivel
                            if b == 0: t = 3 * N1 + 2 * W + NN + NW + NE + 2 * pp
                            elif b == 1: t = 3 * W + 2 * N1 + WW + NW + NE + 2 * pp + otra
                            else: t = 2 * W + 2 * N1 + NW + NE + pp + 2 * otra
                            k = _clase(t); c = 64 + b * 16 + k + 48 * fin; a = q[y, x]; g = abs(a)
                            if enc: _pon(e, o, p, r, c, 1 if g else 0)
                            else: g = _lee(e, s, p, r, c)
                            if g == 0:
                                if not enc: q[y, x] = 0
                                continue
                            # signo: el del vecino en la direccion en que la banda es lisa
                            vs = (q[y - 1, x] if y > y0 else 0) if b == 0 else (q[y, x - 1] if x > x0 else 0) if b == 1 else 0; c = 3100 + b * 3 + (0 if vs == 0 else 1 if vs > 0 else 2)
                            if enc: _pon(e, o, p, r, c, 1 if a < 0 else 0); sg = 0
                            else: sg = _lee(e, s, p, r, c)
                            i1 = 1; base = 600 + k * 16
                            while i1 < 15:
                                c = base + i1
                                if enc:
                                    mas = 1 if g > i1 else 0; _pon(e, o, p, r, c, mas)
                                else: mas = _lee(e, s, p, r, c)
                                if not mas: break
                                i1 += 1
                            if i1 == 15:
                                w = _natural(g - 15, enc, e, o, s, p, r, 900); g = 15 + w
                            elif not enc: g = i1
                            if not enc: q[y, x] = -g if sg else g
        n *= 2; niv += 1
@nb.njit(cache=True)
def _natural(v, enc, e, o, s, p, r, c0):   # exponencial de Golomb con contextos
    v += 1; n = 0
    if enc:
        while (v >> (n + 1)) > 0: n += 1
    i = 0
    while True:
        if enc: m = 1 if i < n else 0; _pon(e, o, p, r, c0 + min(i, 30), m)
        else: m = _lee(e, s, p, r, c0 + min(i, 30))
        if not m: break
        i += 1
    n = i; w = 1
    for j in range(n - 1, -1, -1):
        c = c0 + 32 + min(n, 15) * 4 + (min(n - 1 - j, 3))
        if enc: m = (v >> j) & 1; _pon(e, o, p, r, c, m)
        else: m = _lee(e, s, p, r, c)
        w = (w << 1) | m
    return w - 1
@nb.njit(cache=True)
def _entero(v, enc, e, o, s, p, r): u = _natural((v << 1) ^ (v >> 63) if enc else 0, enc, e, o, s, p, r, 1100); return (u >> 1) ^ -(u & 1)

def cuantiza(w, paso, red=.36): return (np.sign(w) * np.floor(np.abs(w) / paso + red)).astype(np.int64)
def codifica(a, paso, red=.36, pasos=None):
    """pasos: para dar otro paso a las bandas finas, lista de factores desde la mas fina ([1, .8, ...])."""
    N = a.shape[0]; assert N == a.shape[1] and N & (N - 1) == 0 and N >= MENOR * 2; m = float(a.mean()); w = onda(a - m); n = N; f = list(pasos or [])
    q = np.empty((N, N), np.int64); F = []
    while n > MENOR:
        k = f[len(F)] if len(F) < len(f) else (f[-1] if f else 1.); F.append(k); h = n // 2
        for y, x in ((slice(0, h), slice(h, n)), (slice(h, n), slice(0, h)), (slice(h, n), slice(h, n))): q[y, x] = cuantiza(w[y, x], paso * k, red)
        n = h
    k = F[-1]; q[:n, :n] = np.rint(w[:n, :n] / (paso * k)); e = np.array([0, 0xFFFFFFFF, 0, 0, -1], np.int64); o = np.zeros(N * N * 2 + 1024, np.uint8); _recorre(q, N, MENOR, True, e, o, o)
    for _ in range(5): _saca(e, o)
    return struct.pack("<ffI", paso, m, len(F)) + struct.pack(f"<{len(F)}f", *F) + o[:e[4]].tobytes()
def decodifica(b, N):
    paso, m, nf = struct.unpack_from("<ffI", b); F = struct.unpack_from(f"<{nf}f", b, 12); s = np.frombuffer(b, np.uint8)[12 + 4 * nf:].copy(); q = np.zeros((N, N), np.int64); d = np.array([int.from_bytes(bytes(s[:4]), "big"), 0xFFFFFFFF, 4], np.int64); _recorre(q, N, MENOR, False, d, s, s)
    w = q.astype(np.float32); w = np.sign(w) * np.where(np.abs(w) > 0, np.abs(w) - .02, 0).astype(np.float32); n = N
    for k in F:
        h = n // 2
        for y, x in ((slice(0, h), slice(h, n)), (slice(h, n), slice(0, h)), (slice(h, n), slice(h, n))): w[y, x] *= paso * k
        n = h
    w[:n, :n] = q[:n, :n] * (paso * F[-1]); return desonda(w) + m

def guardar_fotos(ruta, P, pasos, finos=None):
    """P: (capas, N, N, canales) en 0..255. pasos: uno por canal (con tres o mas, los tres primeros se guardan como luz, naranja-azul y verde-violeta). Devuelve lo que se va a leer."""
    P = np.asarray(P, np.float32); L, N, _, C = P.shape; b = [b"IGFO", struct.pack("<III", N, L, C)]; R = np.empty_like(P); tam = [0] * C
    for k in range(L):
        q = [P[k, ..., c] for c in range(C)]
        if C >= 3: r, v, a = q[:3]; q[:3] = [(r + 2 * v + a) / 4, (r - a) / 2, (2 * v - r - a) / 4]
        for c in range(C): d = codifica(q[c], pasos[c], pasos=(finos[c] if finos else None)); tam[c] += len(d); b.append(struct.pack("<I", len(d)) + d); q[c] = decodifica(d, N)
        if C >= 3: y, o, g = q[:3]; t = y - g; q[:3] = [t + o, y + g, t - o]
        R[k] = np.clip(np.stack(q, -1), 0, 255)
    open(ruta, "wb").write(b"".join(b)); e = np.sqrt(((R - P) ** 2).mean()); print(ruta.split("/")[-1], f"{L} x {N}: {sum(map(len, b))/1e3:.0f} KB (por canal {[round(t/1e3) for t in tam]}), error medio {e:.1f} de 255", flush=True); return R

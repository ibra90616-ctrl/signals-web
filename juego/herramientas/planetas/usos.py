#!/usr/bin/env python3
"""Que hay en cada lugar de la Tierra: agua, ciudad, arboles, cultivos, suelo desnudo y nieve, del mapa ESA WorldCover 2021 v200 (10 m por punto, CC BY 4.0, registro abierto de AWS).
Se lee la vista de 296 m de cada cuadro de 3 grados y se cuenta que parte de cada celda ocupa cada cosa. Deja en la carpeta: usos_agua.npy (18000 x 36000, una celda cada 0,01 grados) y usos_{ciudad,arbol,cultivo,desnudo,nieve,hay}.npy (9000 x 18000), de 0 a 255.
Uso: usos.py <carpeta>"""
import re, struct, sys, time, zlib, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np

BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/"; CLASES = {'ciudad': (50,), 'arbol': (10, 95), 'cultivo': (40,), 'desnudo': (60,), 'nieve': (70,)}
def pide(u, a=None, b=None):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"Range": f"bytes={a}-{b}"} if a is not None else {}), timeout=60).read()
        except Exception as e: err = e; time.sleep(1 + i)
    raise RuntimeError(f"{u}: {err}")
def lista():
    o = []; t = None
    while True:
        x = pide(BASE + "?list-type=2&max-keys=1000&prefix=v200/2021/map/" + ("&continuation-token=" + urllib.request.quote(t, safe="") if t else "")).decode(); o += re.findall(r"<Key>([^<]+_Map\.tif)</Key>", x); m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not m: return o
        t = m[1]
def cuadro(k, W=1125):
    h = pide(BASE + k, 0, 40959); p = struct.unpack("<I", h[4:8])[0]
    while p:
        n = struct.unpack_from("<H", h, p)[0]; t = {}
        for i in range(n):
            g, ty, c, v = struct.unpack_from("<HHII", h, p + 2 + i * 12)
            if g in (256, 322, 324, 325): t[g] = struct.unpack_from(f"<{c}I", h, v) if c > 1 else (v & 0xffff if ty == 3 else v,)
        if t[256][0] == W: break
        p = struct.unpack_from("<I", h, p + 2 + n * 12)[0]
    T = t[322][0]; of, sz = t[324], t[325]; nx = (W + T - 1) // T; a = min(o for o, z in zip(of, sz) if z); b = max(o + z for o, z in zip(of, sz)); d = pide(BASE + k, a, b - 1); M = np.zeros((nx * T, nx * T), np.uint8)
    for i, (o, z) in enumerate(zip(of, sz)):
        if z: y, x = i // nx * T, i % nx * T; M[y:y + T, x:x + T] = np.frombuffer(zlib.decompress(d[o - a:o - a + z]), np.uint8).reshape(T, T)
    return M[:W, :W]
def parte(m, n):   # promedio de una mascara sobre n x n celdas
    W = m.shape[0]; i = np.arange(W) * n // W; c = np.bincount(i, minlength=n); s = np.add.reduceat(np.add.reduceat(m.astype(np.float32), np.searchsorted(i, np.arange(n)), 0), np.searchsorted(i, np.arange(n)), 1); return np.rint(s / np.outer(c, c) * 255).astype(np.uint8)

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    F = sys.argv[1]; K = lista(); print(len(K), 'cuadros', flush=True); A = np.lib.format.open_memmap(F + '/usos_agua.npy', 'w+', np.uint8, (18000, 36000)); U = {n: np.lib.format.open_memmap(F + f'/usos_{n}.npy', 'w+', np.uint8, (9000, 18000)) for n in list(CLASES) + ['hay']}; t0 = time.time(); hechos = [0]
    def uno(k):
        m = re.search(r"_([NS])(\d\d)([EW])(\d\d\d)_Map", k); la = int(m[2]) * (1 if m[1] == 'N' else -1); lo = int(m[4]) * (1 if m[3] == 'E' else -1); M = cuadro(k); y, x = (90 - la - 3) * 100, (lo + 180) * 100; A[y:y + 300, x:x + 300] = parte(M == 80, 300); y //= 2; x //= 2
        for n, c in CLASES.items(): U[n][y:y + 150, x:x + 150] = parte(np.isin(M, c), 150)
        U['hay'][y:y + 150, x:x + 150] = parte(M > 0, 150); hechos[0] += 1
        if hechos[0] % 200 == 0: print(hechos[0], f'{time.time() - t0:.0f} s', flush=True)
    with ThreadPoolExecutor(40) as ex: list(ex.map(uno, K))
    for a in [A] + list(U.values()): a.flush()
    print('listo', f'{time.time() - t0:.0f} s', {n: round(float(np.asarray(a[::7, ::7]).mean() / 255), 4) for n, a in U.items()})

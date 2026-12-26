#!/usr/bin/env python3
"""Las luces de la noche, medidas: promedios mensuales del sensor VIIRS (NOAA-20, NOAA/EOG, datos de Estados Unidos de dominio publico, registro abierto de AWS "globalnightlight").
Baja la vista de un minuto de arco de varios meses y se queda con el valor del medio en cada punto: asi se van los incendios, los barcos y las auroras, y quedan las ciudades. Deja luces_viirs.npy (8401 x 21600, nW/cm2/sr en float16, de 75 N a 65 S).
Uso: luces.py <carpeta>     (necesita imagecodecs)"""
import re, struct, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, imagecodecs

B = "https://globalnightlight.s3.amazonaws.com/"; MESES = ["j01_202309_ops", "j01_202312_ops", "j01_202403_ops", "j01_202406_ops", "j01_202410_ops"]
def pide(u, a, b):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"Range": f"bytes={a}-{b}"} if a is not None else {}), timeout=90).read()
        except Exception as e: err = e; time.sleep(1 + i)
    raise RuntimeError(f"{u}: {err}")
def nivel(u, W):
    h = pide(u, 0, 65535); p = struct.unpack("<Q", h[8:16])[0]; base = 0
    while p:
        if p < base or p + 4096 > base + len(h): base = p; h = pide(u, p, p + 65535)
        q = p - base; n = struct.unpack_from("<Q", h, q)[0]; t = {}
        for i in range(n): g, ty, c, v = struct.unpack_from("<HHQQ", h, q + 8 + i * 20); t[g] = (ty, c, v)
        if t[256][2] == W: break
        p = struct.unpack_from("<Q", h, q + 8 + n * 20)[0]
    H, T, n = t[257][2] & 0xffffffff, t[322][2] & 0xffff, t[324][1]; of = np.frombuffer(pide(u, t[324][2], t[324][2] + 8 * n - 1), "<u8").astype(np.int64); sz = np.frombuffer(pide(u, t[325][2], t[325][2] + 8 * n - 1), "<u8").astype(np.int64); nx = (W + T - 1) // T; o = np.zeros(((H + T - 1) // T * T, nx * T), np.float16)
    a0, b0 = int(of[sz > 0].min()), int((of + sz).max()); P = 1 << 23   # los cuadros vienen salteados, pero el nivel entero esta junto: se baja de una vez, en pedazos
    with ThreadPoolExecutor(8) as ex: d = b"".join(ex.map(lambda a: pide(u, a, min(a + P, b0) - 1), range(a0, b0, P)))
    def cuadro(i):
        if sz[i]: x = np.frombuffer(imagecodecs.lzw_decode(d[of[i] - a0:of[i] - a0 + sz[i]]), "<f4").reshape(T, T); y0, x0 = int(i) // nx * T, int(i) % nx * T; o[y0:y0 + T, x0:x0 + T] = np.clip(x, 0, 6e4)
    with ThreadPoolExecutor(3) as ex: list(ex.map(cuadro, range(n)))
    return o[:H, :W]
if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    M = []
    for m in MESES:
        t = time.time(); x = pide(B + f"?list-type=2&prefix=composites/{m}/", None, None).decode(); k = [k for k in re.findall(r"<Key>([^<]+)</Key>", x) if k.endswith("avg_rade9.tif")]; print(m, k, flush=True)
        if k: M.append(nivel(B + k[0], 21600)); print(M[-1].shape, f"{time.time() - t:.0f} s, medio {float(np.nanmean(M[-1][::9, ::9].astype(np.float32))):.3f}", flush=True)
    H = M[0].shape[0]; o = np.empty(M[0].shape, np.float16)
    for a in range(0, H, 400): o[a:a + 400] = np.median(np.stack([m[a:a + 400] for m in M]).astype(np.float32), 0)
    np.save(sys.argv[1] + "/luces_viirs.npy", o); print("listo", o.shape, float(o.max()))

#!/usr/bin/env python3
"""Relieve global de la Tierra (incluye batimetria) desde los Terrain Tiles abiertos de AWS (formato terrarium).
Uso: tierra_dem.py <zoom> <carpeta>"""
import sys, os, io, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

def tile(z, x, y, intentos=6):
    u = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
    for i in range(intentos):
        try:
            d = urllib.request.urlopen(u, timeout=60).read()
            a = np.asarray(Image.open(io.BytesIO(d)).convert("RGB")).astype(np.float32)
            return a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
        except Exception as e:
            err = e; time.sleep(1 + i)
    raise RuntimeError(f"{u}: {err}")

if __name__ == "__main__":
    z = int(sys.argv[1]); n = 1 << z; t0 = time.time()
    out = np.zeros((n * 256, n * 256), np.int16)
    def uno(k):
        y, x = divmod(k, n)
        out[y*256:y*256+256, x*256:x*256+256] = np.rint(tile(z, x, y))
        if k % 512 == 0: print(k, n*n, f"{time.time()-t0:.0f}s", flush=True)
    with ThreadPoolExecutor(48) as ex: list(ex.map(uno, range(n * n)))
    os.makedirs(sys.argv[2], exist_ok=True)
    np.save(os.path.join(sys.argv[2], "tierra_merc.npy"), out)
    print("listo", out.shape, out.min(), out.max(), f"{time.time()-t0:.0f}s")

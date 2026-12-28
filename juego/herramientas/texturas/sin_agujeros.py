"""Saca de la textura de losas los agujeritos de encofrado (son de una pared de hormigon; en una vereda o en una plaza no van).
Cada agujero se tapa con un pedazo del medio de la misma losa, con el borde difuminado y el tono del lugar. Se corre una sola vez: PYTHONPATH=<PIL> python3 herramientas/texturas/sin_agujeros.py"""
import io
import numpy as np
from PIL import Image, JpegImagePlugin
CELDA, FILAS, COLUMNAS, R, BORDE = 128, (28.5, 97.0), (29.0, 97.5), 12.0, 7.0   # ocho por ocho losas de 128 pixeles, con cuatro agujeros cada una
for k in "cnm":
    f = "datos/texturas/mat/hormigon_losas_%s.jpg" % k; im = Image.open(f); tabla, sub = im.quantization, JpegImagePlugin.get_sampling(im); a = np.asarray(im.convert("RGB")).astype("f8"); o = a.copy(); n = a.shape[0]; azar = np.random.default_rng(4)
    for j in range(n // CELDA):
        for i in range(n // CELDA):
            for r in FILAS:
                for c in COLUMNAS:
                    y, x = j * CELDA + r, i * CELDA + c; m = int(R + BORDE) + 2; yy, xx = np.mgrid[int(y) - m:int(y) + m + 1, int(x) - m:int(x) + m + 1]; d = np.hypot(yy - y, xx - x); w = np.clip((R + BORDE - d) / BORDE, 0, 1); w = (w * w * (3 - 2 * w))[..., None]
                    dy = (1 if r < 64 else -1) * (26 + azar.integers(0, 10)); dx = (1 if c < 64 else -1) * (18 + azar.integers(0, 14)); ring = (d > R + BORDE - 3) & (d < R + BORDE + 1)
                    P, F = a[yy % n, xx % n], a[(yy + dy) % n, (xx + dx) % n]; F = F + (P[ring].mean(0) - F[ring].mean(0)); o[yy % n, xx % n] = o[yy % n, xx % n] * (1 - w) + F * w
    if k == "n": v = o / 127.5 - 1; v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6); o = (v + 1) * 127.5
    s = Image.fromarray(np.clip(np.round(o), 0, 255).astype("u1"))
    for cal in range(60, 97):   # la misma calidad que tenia
        b = io.BytesIO(); s.save(b, "JPEG", quality=cal, subsampling=sub, optimize=True)
        if Image.open(b).quantization == tabla: open(f, "wb").write(b.getvalue()); print(f, "calidad", cal, len(b.getvalue())); break

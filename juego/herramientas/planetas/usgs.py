#!/usr/bin/env python3
"""Lee mosaicos globales del USGS (TIFF sin comprimir, una fila por strip) por rangos HTTP
y los reduce al vuelo promediando bloques, sin guardar el original (hasta 12 GB) en disco.

Uso: usgs.py <nombre>      nombre en FUENTES
Datos: NASA / USGS Astrogeology, dominio publico.
"""
import sys, os, time, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np

BASE = "https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/"
# nombre: archivo, offset primera fila, filas, columnas, bandas, dtype, factor de reduccion
FUENTES = {
    "marte_dem":    ("Mars_MGS_MOLA_DEM_mosaic_global_463m.tif", 184973, 23040, 46080, 1, "<i2", 2),
    "marte_color":  ("Mars_Viking_ClrMosaic_global_925m.tif", 277367, 11530, 23059, 3, "u1", 1),
    "luna_dem":     ("Lunar_LRO_LOLA_Global_LDEM_118m_Mar2014.tif", 738233, 46080, 92160, 1, "<i2", 4),
    "luna_albedo":  ("Lunar_Clementine_UVVIS_750nm_Global_Mosaic_118m_v2.1.tif", 738071, 46080, 92160, 1, "u1", 4),
    "mercurio_dem":   ("Mercury_Messenger_USGS_DEM_Global_665m_v2.tif", 92981, 11520, 23040, 1, "<i2", 2),               # en medios metros; empieza en longitud 0
    "mercurio_albedo": ("Mercury_MESSENGER_MDIS_Basemap_LOI_Mosaic_Global_166m.tif", 738283, 46080, 92160, 1, "u1", 4),   # 750 nm con el Sol alto: se ve el tono del suelo y no las sombras
    "mercurio_color": ("Mercury_MESSENGER_MDIS_Basemap_MD3Color_Mosaic_Global_665m.tif", 277139, 11520, 23040, 3, "u1", 3), # 1000, 750 y 430 nm
    "venus_dem":      ("Venus_Magellan_Topography_Global_4641m_v02.tif", 33415, 4096, 8192, 1, "<i2", 1),
    "venus_radar":    ("Venus_Magellan_C3-MDIR_Global_Mosaic_2025m.tif", 75753, 9388, 18775, 1, "u1", 1),
}

def rango(url, a, b, intentos=6):
    for i in range(intentos):
        try:
            r = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}"})
            d = urllib.request.urlopen(r, timeout=90).read()
            if len(d) == b - a + 1:
                return d
        except Exception as e:
            err = e
        time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"fallo el rango {a}-{b}: {err}")

def bajar(nombre, salida, hilos=12):
    f, off, filas, cols, bandas, dt, k = FUENTES[nombre]
    dt = np.dtype(dt); url = BASE + f; fila = cols * dt.itemsize
    H, W = filas // k, cols // k
    out = np.zeros((bandas, H, W), dt)
    por = max(k, (12 << 20) // (fila * k) * k)          # bloque de ~12 MB multiplo de k filas
    trabajos = [(b, y, min(por, H * k - y)) for b in range(bandas) for y in range(0, H * k, por)]
    hecho = [0]; t0 = time.time(); lock = threading.Lock()
    def uno(t):
        b, y, n = t
        a = off + (b * filas + y) * fila
        d = np.frombuffer(rango(url, a, a + n * fila - 1), dt).reshape(n, cols)[:, :W * k]
        if k > 1:
            m = d.reshape(n // k, k, W, k).astype(np.float32).mean(axis=(1, 3))
            d = np.rint(m).astype(dt)
        out[b, y // k:(y + n) // k] = d
        with lock:
            hecho[0] += 1
            if hecho[0] % 40 == 0:
                print(f"{nombre}: {hecho[0]}/{len(trabajos)} {time.time()-t0:.0f}s", flush=True)
    with ThreadPoolExecutor(hilos) as ex:
        list(ex.map(uno, trabajos))
    np.save(salida, out[0] if bandas == 1 else out)
    print(nombre, "listo", out.shape, out.min(), out.max(), f"{time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__":
    os.makedirs(sys.argv[2], exist_ok=True)
    bajar(sys.argv[1], os.path.join(sys.argv[2], sys.argv[1] + ".npy"))

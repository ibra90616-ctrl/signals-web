#!/usr/bin/env python3
"""Detalle fino de las nubes a partir de fotos reales de satelite (banda roja, medio kilometro por pixel).
Fuente: NOAA GOES-R ABI L2 CMIP, canal 2, disco completo (dominio publico, registro abierto de datos de AWS).
De cada foto se toma un campo de nubes de un tipo, se lo proyecta a un plano local de 512 km, se le saca lo que ya
da el mapa del clima (todo lo mas grande que unos 50 km), se cierra para que se repita sin costura y se lo pasa a rango:
cada pixel guarda que parte del campo es mas oscura que el. Con eso, un umbral de 1 - c deja cubierta justo la fraccion c.
Salida: datos/planetas/nubes_detalle.jpg, una capa de 1024 x 1024 debajo de otra.

    python3 herramientas/planetas/nubes_detalle.py <carpeta para las descargas>        (h5py, numpy, scipy, Pillow)
"""
import os, re, sys, urllib.request
import numpy as np, h5py
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

SAL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'datos', 'planetas', 'nubes_detalle.jpg')
FOTO = {'este': ('noaa-goes16', 'ABI-L2-CMIPF/2023/250/16/', -75.2), 'oeste': ('noaa-goes18', 'ABI-L2-CMIPF/2023/200/20/', -137.0)}
N, KM, SOL = 1024, 512., 96.                       # pixeles y kilometros por capa; kilometros de solape para cerrarla
# nombre, foto, latitud y longitud del centro, y si las hebras se enderezan para que corran a lo largo de x
CAPAS = [('hileras del alisio', 'este', 14.5, -66.5, False), ('palomitas sobre la selva', 'este', -6., -53.5, False), ('celdas de estratocumulos', 'este', -13., -93.5, False),
         ('cumulos en racimos', 'oeste', 13., -155.5, False), ('tormentas y yunques', 'oeste', 4., -108., False), ('hebras y frentes', 'oeste', -24., -127., True)]

def baja(q, dir_):
    b, pre, _ = FOTO[q]; dst = os.path.join(dir_, q + '.nc')
    if os.path.exists(dst): return dst
    x = urllib.request.urlopen(f"https://{b}.s3.amazonaws.com/?list-type=2&max-keys=1000&prefix={pre}", timeout=60).read().decode(); k = [a for a in re.findall(r"<Key>([^<]+)</Key>", x) if '-M6C02_' in a][0]
    with urllib.request.urlopen(f"https://{b}.s3.amazonaws.com/{k}", timeout=120) as r, open(dst + '.tmp', 'wb') as f:
        while (c := r.read(1 << 20)): f.write(c)
    os.rename(dst + '.tmp', dst); return dst

def recorte(f, l0, lat, lon, km, px, rot):
    """Reflectancia en un plano local de km x km: x al este y filas de norte a sur, girado rot."""
    la, lo, R = np.radians(lat), np.radians(lon), 6371.; U = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]); E = np.array([-np.sin(lo), np.cos(lo), 0]); V = np.cross(U, E)
    s = (np.arange(px) + .5) / px * km - km / 2; X, Y = np.meshgrid(s, -s); c, q = np.cos(rot), np.sin(rot); X, Y = X * c - Y * q, X * q + Y * c
    a = np.hypot(X, Y) / R; k = np.where(a > 1e-9, np.sin(a) / np.maximum(a, 1e-9), 1) / R; P = U * np.cos(a)[..., None] + E * (X * k)[..., None] + V * (Y * k)[..., None]; la2 = np.arcsin(P[..., 2]); lo2 = np.arctan2(P[..., 1], P[..., 0])
    A, B, H = 6378137., 6356752.31414, 42164160.; fc = np.arctan((B / A) ** 2 * np.tan(la2)); rc = B / np.sqrt(1 - (1 - (B / A) ** 2) * np.cos(fc) ** 2); sx = H - rc * np.cos(fc) * np.cos(lo2 - np.radians(l0)); sy = -rc * np.cos(fc) * np.sin(lo2 - np.radians(l0)); sz = rc * np.sin(fc)
    y = np.arctan(sz / sx); x = np.arcsin(-sy / np.sqrt(sx ** 2 + sy ** 2 + sz ** 2)); v = f['CMI']; W = v.shape[0]; ix = x / 14e-6 + W / 2 - .5; iy = -y / 14e-6 + W / 2 - .5; x0, y0 = int(ix.min()) - 2, int(iy.min()) - 2
    a = v[y0:int(iy.max()) + 3, x0:int(ix.max()) + 3].astype(np.float32); a = np.where((a < 0) | (a > 30000), 0, a) * float(v.attrs['scale_factor'][0]); return map_coordinates(a, [iy - y0, ix - x0], order=1, mode='nearest')

def rumbo(a):
    """Angulo de las hebras (tensor de estructura)."""
    g = gaussian_filter(a, 3); gy, gx = np.gradient(g); return .5 * np.arctan2(2 * (gx * gy).mean(), (gx * gx - gy * gy).mean()) + np.pi / 2

def tesela(f, l0, la, lo, eje):
    km = KM + SOL; px = int(round(N * km / KM)); a = recorte(f, l0, la, lo, km, px, 0.)
    if eje: a = recorte(f, l0, la, lo, km, px, -rumbo(np.sqrt(np.clip(a, 0, 1.3))))
    a = np.sqrt(np.clip(a, 0, 1.3)); e = N / KM; s = int(round(SOL * e)); d = a - gaussian_filter(a, 24 * e, mode='nearest'); z = d / (np.sqrt(gaussian_filter(d * d, 34 * e, mode='nearest')) + .035)
    w = np.linspace(0, 1, s); w = w * w * (3 - 2 * w); c = np.sqrt(w * w + (1 - w) ** 2); b = z[:, :N].copy(); b[:, :s] = (z[:, N:N + s] * (1 - w) + z[:, :s] * w) / c; z = b; b = z[:N].copy(); b[:s] = (z[N:N + s] * (1 - w)[:, None] + z[:s] * w[:, None]) / c[:, None]; z = b
    r = np.empty(z.size, np.float32); r[np.argsort(z.ravel(), kind='stable')] = (np.arange(z.size) + .5) / z.size; return r.reshape(z.shape)

if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    F = {q: h5py.File(baja(q, sys.argv[1]), 'r') for q in FOTO}; o = np.concatenate([tesela(F[q], FOTO[q][2], la, lo, e) for _, q, la, lo, e in CAPAS])
    Image.fromarray((o * 255 + .5).astype(np.uint8)).save(SAL, quality=64, optimize=True); print(os.path.normpath(SAL), o.shape, os.path.getsize(SAL) // 1024, 'KB')

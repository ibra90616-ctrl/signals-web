#!/usr/bin/env python3
"""Materiales generados por codigo: suelos de Luna y Marte, compuestos, aislantes, protecciones termicas, tobera regenerativa...
Uso: procedurales.py <salida> [capa ...]"""
import sys, os, math
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageFile
ImageFile.MAXBLOCK = 1 << 25
N = 1024
rng = np.random.default_rng(7)
Y, X = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
def nor(a): a = a - a.min(); return a / max(a.max(), 1e-9)
def std(a): return (a - a.mean()) / max(a.std(), 1e-9)
def espectro(beta, semilla, lo=1, hi=N):
    """Ruido 1/f^beta que repite sin costura."""
    r = np.random.default_rng(semilla); f = np.fft.fft2(r.standard_normal((N, N))); k = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None]) * N; k[0, 0] = 1
    return std(np.fft.ifft2(f * k ** (-beta / 2) * ((k >= lo) & (k <= hi))).real)
def gauss(a, s): return ndi.gaussian_filter(a, s, mode="wrap")
def voronoi(n, semilla, k=2, torcer=0):
    from scipy.spatial import cKDTree
    Y_, X_ = Y + torcer * espectro(2.4, semilla + 500, 4, 60) if torcer else Y, X + torcer * espectro(2.4, semilla + 501, 4, 60) if torcer else X
    p = np.random.default_rng(semilla).random((n, 2)) * N; q = np.concatenate([p + (a * N, b * N) for a in (-1, 0, 1) for b in (-1, 0, 1)]); d, i = cKDTree(q).query(np.stack([Y_.ravel(), X_.ravel()], 1), k=k); return d.reshape(N, N, k), (i % n).reshape(N, N, k)
def normal(h, f):  # h en unidades de textura; OpenGL (Y hacia arriba de la imagen)
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * .5 * f; dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * .5 * f; n = np.stack([-dx, -dy, np.ones_like(h)], 2); return n / np.linalg.norm(n, axis=2, keepdims=True)
def hexa(h): return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
def craterlets(h, n, rmin, rmax, semilla, prof=.22, frescos=1.0):
    r_ = np.random.default_rng(semilla)
    for _ in range(n):
        r = rmin * (rmax / rmin) ** (r_.random() ** 2.2); cx, cy = r_.random(2) * N; R = int(r * 2.6) + 2; ys = (np.arange(-R, R + 1) + int(cy)) % N; xs = (np.arange(-R, R + 1) + int(cx)) % N
        yy, xx = np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1), indexing="ij"); d = np.hypot(yy, xx) / r; e = r_.random() * frescos; c = np.where(d < 1, (d ** 2 - 1) * prof, 0) + np.exp(-((d - 1.05) / .28) ** 2) * prof * .32; h[np.ix_(ys, xs)] += c * r * (.35 + .65 * e)
    return h
def piedras(h, n, rmin, rmax, semilla, alto=.75, exp=2.6):
    r_ = np.random.default_rng(semilla); m = np.zeros((N, N)); b = np.zeros((N, N))
    for _ in range(n):
        r = rmin * (rmax / rmin) ** (r_.random() ** exp); cx, cy = r_.random(2) * N; R = int(r * 1.6) + 2; ys = (np.arange(-R, R + 1) + int(cy)) % N; xs = (np.arange(-R, R + 1) + int(cx)) % N
        yy, xx = np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1), indexing="ij"); a = r_.random() * math.pi; s = r_.uniform(.6, 1); u = (xx * math.cos(a) + yy * math.sin(a)); v = (-xx * math.sin(a) + yy * math.cos(a)) / s
        th = np.arctan2(v, u); q = np.maximum.reduce([np.abs(u * math.cos(k) + v * math.sin(k)) for k in r_.random(5) * math.pi]); d = (np.hypot(u, v) * .45 + q * .55) / r; z = np.clip(1 - d ** 3, 0, 1) ** .6 * r * alto * r_.uniform(.6, 1); w = d < 1
        ix = np.ix_(ys, xs); H = h[ix]; nuevo = np.maximum(H, H * .3 + z); h[ix] = np.where(w, nuevo, H); m[ix] = np.maximum(m[ix], np.where(w, 1, 0)); b[ix] = np.where(w, r_.uniform(-1, 1), b[ix])
    return h, m, b
def guardar(sal, k, col, h, fuerza, rug, metal=0.0, ao=None, nrm=None):
    if ao is None: b = gauss(h, 7); s = max((h - b).std(), 1e-9); ao = np.clip(1 - np.maximum(b - h, 0) / s * .16, .3, 1)
    n = normal(h, fuerza) if nrm is None else nrm; col = np.broadcast_to(col, (N, N, 3)); rug = np.broadcast_to(rug, (N, N)); metal = np.broadcast_to(metal, (N, N)); ao = np.broadcast_to(ao, (N, N))
    S = lambda a, s, q: Image.fromarray(np.rint(np.clip(a, 0, 1) * 255).astype(np.uint8)).save(f"{sal}/{k}_{s}.jpg", quality=q, subsampling=0 if s != "c" else 2, optimize=True)
    S(col, "c", 89); S(n * .5 + .5, "n", 88); S(np.stack([rug, metal, ao], 2), "m", 84); print(k, "ok", flush=True)
def var(c, v, a=.08): return hexa(c)[None, None] * (1 + a * v[..., None])

def liso(o): guardar(o, "liso", np.array([.9, .9, .9]), espectro(1, 1, 60) * .02, 1, .5 + .02 * espectro(1.5, 2))
def regolito(o):
    h = espectro(2.6, 11, 2) * 5 + espectro(1.7, 12, 30) * 1.1; h = craterlets(h, 260, 5, 90, 13); h, m, b = piedras(h, 1500, 1.2, 13, 14); h += espectro(.9, 15, 120) * .45
    guardar(o, "regolito", var("b9b5ae", espectro(1.6, 16) * .7 + m * (b * 1.5 + 1.2) + espectro(.8, 17, 150) * .5, .055), h, .55, .93 - .1 * m)
def marte_suelo(o):
    w = np.sin((X + espectro(2.6, 21, 1, 12) * 26) / N * 2 * math.pi * 17 + espectro(2.4, 22, 1, 10) * 1.5); h = espectro(2.5, 23, 2) * 4 + w * 1.7 + espectro(1.5, 24, 40) * .8; h, m, b = piedras(h, 1100, 1.4, 15, 25); h += espectro(.9, 26, 140) * .35
    guardar(o, "marte_suelo", var("c98f63", espectro(1.8, 27) * .8 - w * .3 + m * (b * 1.6 - 2.2) + espectro(.8, 28, 150) * .5, .07) * (1 - .12 * m[..., None]), h, .55, .92 - .12 * m)
def marte_piedra(o):
    d, i = voronoi(170, 31, 2, 7); t = np.random.default_rng(3).random(170); junta = np.clip((d[..., 1] - d[..., 0]) / 9, 0, 1); h = junta * 9 + t[i[..., 0]] * 6 * junta + espectro(2.1, 32, 6) * 2.2
    guardar(o, "marte_piedra", var("a5744f", (t[i[..., 0]] - .5) * 1.6 + espectro(1.7, 33) * .8, .1) * (.62 + .38 * junta[..., None]) + (1 - junta[..., None]) * hexa("b98258") * .3, h, .6, .82 + .1 * (1 - junta))
def playa(o):
    d, i = voronoi(300, 41, 2, 5); a = d[..., 1] - d[..., 0]; g = np.clip(a / 5, 0, 1); t = np.random.default_rng(4).random(300); h = g * 7 + np.clip(1 - a / 26, 0, 1) * g * 3 + t[i[..., 0]] * 1.2 + espectro(1.8, 43, 20) * .5
    guardar(o, "playa", var("d3c3a4", espectro(1.9, 44) * .7 + (t[i[..., 0]] - .5) * .8, .05) * (.55 + .45 * g[..., None]), h, .6, .9)
def nieve(o): h = espectro(2.6, 51, 2) * 5 + espectro(1.2, 52, 60) * .6; guardar(o, "nieve", var("f1f5fa", espectro(2, 53), .015), h, .35, .62 + .08 * espectro(1, 54, 80))
def fibra_carbono(o):
    p = 32; u = (X // p + Y // p) % 4 < 2; f = np.where(u, np.sin(X * 2 * math.pi / 4), np.sin(Y * 2 * math.pi / 4)); lomo = np.where(u, np.cos(((Y % p) / p - .5) * math.pi), np.cos(((X % p) / p - .5) * math.pi)); h = lomo * 2.2 + f * .12
    guardar(o, "fibra_carbono", np.repeat((.115 + .05 * lomo + .015 * f + np.where(u, .02, 0))[..., None], 3, 2) * np.array([1, 1.01, 1.04]), h, .45, .36 + .08 * (1 - lomo), .0)
def fibra_vidrio(o):
    p = 16; u = (X // p + Y // p) % 2 == 0; lomo = np.where(u, np.cos(((Y % p) / p - .5) * math.pi), np.cos(((X % p) / p - .5) * math.pi)); guardar(o, "fibra_vidrio", var("e9ebdf", lomo - .6 + espectro(1.8, 61) * .5, .05), lomo * .8, .4, .42 + .1 * (1 - lomo))
def mli(o):
    """Manta multicapa arrugada (se tiñe de dorado o plata)."""
    h = np.zeros((N, N))
    for n, a, s in ((60, 26, 71), (190, 13, 72), (620, 6, 73), (2100, 2.4, 74)):
        d, i = voronoi(n, s, 3); r = np.random.default_rng(s).standard_normal((n, 3)); h += a * std((d[..., 1] - d[..., 0]) / (d[..., 2] + 1)) * .35 + a * .25 * ((X - N / 2) / N * 0 + r[i[..., 0], 0])* np.clip((d[..., 1] - d[..., 0]) / 12, 0, 1)
    h = gauss(h, 1.1); guardar(o, "mli", var("f2f2f2", espectro(1.5, 75), .02), h, .55, .2 + .06 * np.abs(espectro(1.6, 76)), 1.0)
def espuma(o): h = espectro(2.2, 81, 6, 90) * 3.2 + espectro(1.2, 82, 60) * .9; guardar(o, "espuma", var("f0f0f0", std(h) * .5 + espectro(1.7, 83) * .6, .07), h, .5, .86)
def losetas(o):
    """Losetas termicas hexagonales: 8 columnas por textura."""
    q = N / 8; ry = q * math.sqrt(3) / 2; f = round(N / ry / 2) * 2; ry = N / f; best = np.full((N, N), 1e9); seg = best.copy(); idx = np.zeros((N, N), int)
    for j in range(-1, f + 2):
        for i in range(-1, 10):
            cx = (i + .5 * (j % 2)) * q; cy = j * ry; d = np.hypot(X - cx, (Y - cy)); m = d < best; seg = np.where(m, best, np.minimum(seg, d)); idx = np.where(m, (j % f) * 8 + (i % 8), idx); best = np.where(m, d, best)
    b = seg - best; g = np.clip((b - 2.0) / 2.5, 0, 1); t = np.random.default_rng(9).random(f * 8 + 8)[idx]; h = g * 4 + t * .8 + espectro(1.3, 91, 40) * .1
    guardar(o, "losetas", np.repeat((np.where(g > .5, .10 + .03 * t, .045))[..., None], 3, 2) + .006 * espectro(1.8, 92)[..., None], h, .5, .55 + .12 * t + .2 * (1 - g), 0, .35 + .65 * g)
def ablativo(o):
    p = N / 24; ry = N / 28; j = np.round(Y / ry); cx = np.round(X / p - .5 * (j % 2)) + .5 * (j % 2); d = np.hypot((X - cx * p), (Y - j * ry) * 1.1) / p; c = np.clip((.5 - d) / .07, 0, 1); h = c * 1.6 + espectro(1.6, 95, 20) * .8
    guardar(o, "ablativo", var("a9713f", espectro(1.6, 96) * .9 + (c - .5) * .9, .1), h, .5, .9)
def nylon(o):
    r = ((X % 64) < 4) | ((Y % 64) < 4); h = np.sin(X * 2 * math.pi / 4) * np.sin(Y * 2 * math.pi / 4) * .25 + ndi.uniform_filter(r.astype(float), 3) * 1.2 + espectro(2.6, 101, 1, 20) * 3; guardar(o, "nylon", var("f4f4f4", -(r * .8) + espectro(2, 102) * .3, .04), h, .4, .62)
def canales(o):
    """Pared de tobera con canales de refrigeracion (verticales)."""
    p = 16; c = np.abs(np.cos(X / p * math.pi)); h = c ** .5 * 3.2; guardar(o, "canales", var("cfcfd2", (c - .6) * 1.2 + espectro(1.8, 105) * .5, .07), h, .45, .34 + .05 * espectro(1.6, 106), 1.0, .55 + .45 * c)
def placas(o):
    """Acero inoxidable en anillos soldados: 2 anillos por textura (4 m), chapa apenas ondulada."""
    r = N // 2; j = Y // r; sx = np.where(j == 0, X, (X + N // 2) % N); dh = np.minimum(Y % r, r - Y % r); dv = np.minimum(sx, N - sx); so = np.exp(-(dh / 2.2) ** 2) + np.exp(-(dv / 1.8) ** 2); zona = np.exp(-(np.minimum(dh, dv) / 11) ** 2)
    cep = ndi.uniform_filter1d(np.random.default_rng(130).standard_normal((N, N)), 90, axis=1, mode="wrap"); cep = std(cep); h = espectro(3.2, 131, 2, 14) * 5.5 + np.cos(Y / r * 2 * math.pi) * .8 + so * .9 + cep * .05
    guardar(o, "placas", var("dcdddf", cep * .35 + espectro(2, 132) * .5 - zona * 1.1 + so * .6, .045), h, .32, np.clip(.34 + .04 * cep + .05 * espectro(2.2, 133) + .16 * zona, .15, .8), 1.0, np.clip(1 - so * .12, 0, 1))
def azulejo(o): g = np.minimum(np.minimum(X % 128, 127 - X % 128), np.minimum(Y % 128, 127 - Y % 128)); m = np.clip((g - 2) / 3, 0, 1); guardar(o, "azulejo", np.repeat((.66 + .26 * m)[..., None], 3, 2), m * 2.5 + espectro(2.4, 110) * .1, .5, .85 - .7 * m)
def acolchado_blanco(o):
    """Manta termica flexible / tela de traje: puntadas cada 1/8."""
    q = N / 8; sx = np.abs((X / q) % 1 - .5) * 2; sy = np.abs((Y / q) % 1 - .5) * 2; a = (1 - sx ** 6) * (1 - sy ** 6); h = a * 9 + espectro(2.2, 115, 10, 120) * .8 + np.sin(X * math.pi / 2) * np.sin(Y * math.pi / 2) * .2; guardar(o, "manta", var("eeeeea", std(a) * .5 + espectro(1.8, 116) * .4, .04), h, .35, .85)
def cultivo(o):
    """Bandejas de invernadero: hojas."""
    d, i = voronoi(900, 120); t = np.random.default_rng(5).random(900)[i[..., 0]]; h = np.clip(1 - d[..., 0] / 26, 0, 1) * 8 + t * 4; guardar(o, "cultivo", np.stack([.18 + .2 * t, .38 + .28 * t, .1 + .06 * t], 2) * (.35 + .65 * np.clip(h / 8, 0, 1))[..., None], h, .5, .6)
T = dict(liso=liso, regolito=regolito, marte_suelo=marte_suelo, marte_piedra=marte_piedra, playa=playa, nieve=nieve, fibra_carbono=fibra_carbono, fibra_vidrio=fibra_vidrio, mli=mli, espuma=espuma, losetas=losetas, ablativo=ablativo, nylon=nylon, canales=canales, placas=placas, azulejo=azulejo, manta=acolchado_blanco, cultivo=cultivo)
if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for k in (sys.argv[2:] or T): T[k](sys.argv[1])

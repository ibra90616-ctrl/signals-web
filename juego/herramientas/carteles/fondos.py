"""Fondos pintados con numpy: tormenta, haz de luz, lluvia, estela de plasma, la Tierra de noche y al amanecer. Devuelven imagenes de w x h (RGB) o capas para sumar."""
import os
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, zoom
from comun import *

def ruido2(w, h, esc=4.0, oct=5, semilla=0, estira=1.0, rug=.5):
    """Ruido fractal suave 0..1. esc: cuantas manchas a lo ancho; estira > 1 las alarga en horizontal."""
    rg = np.random.default_rng(semilla); a = np.zeros((h, w), 'f4'); s = 0
    for o in range(oct):
        nx, ny = max(2, int(esc * 2 ** o / estira)) + 3, max(2, int(esc * 2 ** o * h / w)) + 3; g = rg.random((ny, nx)).astype('f4'); y, x = np.mgrid[0:h, 0:w].astype('f4'); a += map_coordinates(g, [y / h * (ny - 3) + 1, x / w * (nx - 3) + 1], order=3, mode='nearest') * rug ** o; s += rug ** o
    return np.clip(a / s, 0, 1)
def _c(h): return np.array(lineal(h), 'f4')
def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def tramas(t, P):
    """Degrade por tramos: P = [(t, color), ...]"""
    r = np.zeros(t.shape + (3,), 'f4'); r[:] = _c(P[0][1])
    for (a, ca), (b, cb) in zip(P, P[1:]): k = np.clip((t - a) / max(b - a, 1e-6), 0, 1)[..., None]; r = np.where((t >= a)[..., None], _c(ca) + (_c(cb) - _c(ca)) * k, r)
    return r
def imagen(a): return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
def sumar(a, b): return 255 - (255 - a) * (1 - np.clip(b, 0, 255) / 255)
def tormenta(w, h, x0, y0, semilla=3, haz=(168, -14), c=('#0a2430', '#123c4a', '#2c6a78', '#6fa8a8')):
    """Cielo cargado con los dos haces de un faro que sale de (x0, y0)."""
    n = ruido2(w, h, 2.2, 7, semilla, 1.7); m = ruido2(w, h, 1.6, 5, semilla + 9, 2.2); d = np.clip((n - .5) * 1.8 + .5 + (m - .5) * .8, 0, 1); y, x = np.mgrid[0:h, 0:w].astype('f4'); alt = 1 - y / h; a = tramas(np.clip(d * .85 + (1 - alt) * .18, 0, 1), [(0, c[0]), (.42, c[1]), (.74, c[2]), (1, c[3])]) * (1 - .55 * alt[..., None] ** 2); r = np.hypot(x - x0, y - y0) / w; g = np.degrees(np.arctan2(-(y - y0), x - x0)); L = np.zeros((h, w), 'f4')
    for ang, ab in ((haz[0], 7.5), (haz[1], 7.5)): dd = np.abs((g - ang + 180) % 360 - 180); L += np.exp(-(dd / ab) ** 2 * 1.5) * np.exp(-r * .85) * (.55 + .75 * n)
    L += .9 * np.exp(-(r / .16) ** 1.2); return sumar(a, L[..., None] * _c('#ffdf9a') * .95)
def lluvia(w, h, n=900, ang=78, largo=.07, k=.5, semilla=5, grosor=1.0, tam=None):
    """Capa de lluvia (0..1) para sumar."""
    from PIL import ImageDraw
    rg = np.random.default_rng(semilla); im = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(im); a = np.radians(ang); S = []
    for i in range(n): x, y = rg.uniform(-.2, 1.2) * w * 2, rg.uniform(-.1, 1.05) * h * 2; l = largo * h * 2 * rg.uniform(.4, 1.5); v = int(255 * k * rg.uniform(.15, 1) ** 1.6); d.line([x, y, x + l * np.cos(a), y + l * np.sin(a)], fill=v, width=max(1, round(grosor * rg.uniform(1, 2.6))))
    return np.asarray(im.resize((w, h), Image.BOX), 'f4') / 255
def estela(w, h, x0, y0, ang, radio, largo, semilla=4):
    """Plasma de un reingreso: sale del escudo en (x0, y0) hacia 'ang' (grados, 0 = derecha, 90 = arriba). Capa RGB para sumar."""
    y, x = np.mgrid[0:h, 0:w].astype('f4'); a = np.radians(ang); u = ((x - x0) * np.cos(a) - (y - y0) * np.sin(a)) / largo; v = ((x - x0) * np.sin(a) + (y - y0) * np.cos(a)) / radio; N = 900; T = ruido2(N, N, 3.2, 6, semilla, 5.0, .62); U = ruido2(N, N, 6, 5, semilla + 3, 9.0, .6)
    an = 1.02 + .55 * np.clip(u, 0, 2) ** .75; q = v / an; f1 = map_coordinates(T, [np.clip(q * .24 + .5, 0, 1) * (N - 1), np.clip(u * .55 + .08, 0, 1) * (N - 1)], order=1); f2 = map_coordinates(U, [np.clip(q * .30 + .5, 0, 1) * (N - 1), np.clip(u * .8 + .08, 0, 1) * (N - 1)], order=1); s = np.clip((f1 - .36) * 2.4, 0, 1) * .75 + np.clip((f2 - .42) * 3.0, 0, 1) * .55; borde = np.exp(-np.abs(q) ** 3.2 * 1.1); bordes = np.exp(-((np.abs(q) - .92) / .20) ** 2)
    k = np.clip(borde * (.18 + s) * .8 + bordes * (.35 + s) * .75, 0, 2) * np.exp(-np.clip(u, 0, 9) * 1.9) * suave(-.10, .06, u); t = np.clip(k * 1.05, 0, 1); fuego = tramas(t, [(0, '#000000'), (.22, '#5a0a1a'), (.46, '#e0320a'), (.70, '#ff9a1f'), (.88, '#ffe08a'), (1, '#ffffff')]); viol = np.exp(-((np.abs(q) - 1.25) / .35) ** 2) * np.exp(-np.clip(u, 0, 9) * 2.6) * suave(-.05, .10, u) * .55; return np.clip(fuego + viol[..., None] * _c('#9a4aff'), 0, 255)
def arco_choque(w, h, x0, y0, ang, radio, c=('#ffffff', '#ffb03a', '#ff3a0a')):
    """Onda de choque encendida delante del escudo (capa para sumar). ang: hacia donde sale la estela."""
    y, x = np.mgrid[0:h, 0:w].astype('f4'); a = np.radians(ang); u = ((x - x0) * np.cos(a) - (y - y0) * np.sin(a)) / radio; v = ((x - x0) * np.sin(a) + (y - y0) * np.cos(a)) / radio; f = u - .42 * v * v + .16; b = np.exp(-np.abs(v) ** 3 * .55); e1 = np.exp(-(f / .055) ** 2) * b; e2 = np.exp(-(f / .16) ** 2) * b; e3 = np.exp(-(np.minimum(f, 0) / .55) ** 2) * np.exp(-(np.maximum(f, 0) / .2) ** 2) * b; return e1[..., None] * _c(c[0]) * .95 + e2[..., None] * _c(c[1]) * .9 + e3[..., None] * _c(c[2]) * .65
def destello(w, h, x0, y0, r, c='#fff2d8', puntas=6, giro=12, k=1.0, fino=.012):
    """Sol o brillo con puntas (capa para sumar)."""
    y, x = np.mgrid[0:h, 0:w].astype('f4'); dx, dy = (x - x0) / r, (y - y0) / r; d = np.hypot(dx, dy) + 1e-4; t = np.arctan2(dy, dx) + np.radians(giro); p = np.abs(np.sin(t * puntas / 2)); L = np.exp(-(d / .16) ** 1.5) * 1.6 + np.exp(-(d / .55)) * .35 + np.exp(-(p * d / fino) ** 1.0) * np.exp(-d * 1.6) * .8; return np.clip(L, 0, 2)[..., None] * _c(c) * k

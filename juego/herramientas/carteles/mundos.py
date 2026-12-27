"""Mapas de la Tierra y la Luna para los afiches: abre las texturas del juego (datos/planetas/*.igf, seis caras de cubo) y las pasa a mapa plano.
Uso: mundos.py   (deja TMP/etiquetas/tierra_c.jpg, tierra_luces.jpg y luna_c.jpg; tarda un par de minutos)"""
import os, struct, sys
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from comun import *
os.environ.setdefault('NUMBA_CACHE_DIR', TMP + '/numba'); os.environ.setdefault('NUMBA_NUM_THREADS', '2')

def caras(ruta, chico=2):
    """Devuelve (6, N, N, C) en 0..255, achicado 'chico' veces."""
    sys.path.insert(0, RAIZ + '/herramientas/planetas'); from onda import decodifica
    b = open(ruta, 'rb').read(); assert b[:4] == b'IGFO'; N, L, C = struct.unpack_from('<III', b, 4); p = 16; R = []
    for k in range(L):
        q = []
        for c in range(C): n, = struct.unpack_from('<I', b, p); q.append(decodifica(b[p + 4:p + 4 + n], N)); p += 4 + n
        if C >= 3: y, o, g = q[:3]; t = y - g; q[:3] = [t + o, y + g, t - o]
        a = np.clip(np.stack(q, -1), 0, 255); R.append(a.reshape(N // chico, chico, N // chico, chico, C).mean((1, 3)))
    return np.stack(R)
def plano(P, W):
    H = W // 2; N = P.shape[1]; lon = ((np.arange(W) + .5) / W * 2 - 1) * np.pi; lat = (.5 - (np.arange(H) + .5) / H) * np.pi; lo, la = np.meshgrid(lon, lat); x, y, z = np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la); X, Y, Z = abs(x), abs(y), abs(z); o = np.zeros((H, W, P.shape[3]), 'f4')
    for f, m, s, t in ((0, (X >= Y) & (X >= Z) & (x > 0), -z / X, -y / X), (1, (X >= Y) & (X >= Z) & (x <= 0), z / X, -y / X), (2, (Y > X) & (Y >= Z) & (y > 0), x / Y, z / Y), (3, (Y > X) & (Y >= Z) & (y <= 0), x / Y, -z / Y), (4, (Z > X) & (Z > Y) & (z > 0), x / Z, -y / Z), (5, (Z > X) & (Z > Y) & (z <= 0), -x / Z, -y / Z)):
        i, j = (s[m] + 1) / 2 * N - .5, (t[m] + 1) / 2 * N - .5
        for c in range(P.shape[3]): o[m, c] = map_coordinates(P[f, ..., c], [j, i], order=1, mode='nearest')
    return np.clip(o, 0, 255).astype('u1')

def _mapa(n, zona=None, gris=False):
    """Textura plana en 0..1. zona = (lon0, lon1, lat0, lat1) recorta."""
    im = Image.open({'nubes': RAIZ + '/datos/planetas/tierra_nubes.jpg'}.get(n, f'{TMP}/etiquetas/{n}.jpg')); im = im.convert('L' if gris else 'RGB'); return np.asarray(im, 'f4') / 255
def _toma(M, lon, lat, orden=1):
    H, W = M.shape[:2]; u = (lon / (2 * np.pi) + .5) % 1 * W - .5; v = np.clip((.5 - lat / np.pi) * H - .5, 0, H - 1); f = lambda m: map_coordinates(m, [v, u], order=orden, mode='grid-wrap'); return f(M) if M.ndim == 2 else np.stack([f(M[..., c]) for c in range(3)], -1)
def planeta(w, h, alto, centro, sol, cabeceo, fov, giro=0.0, rumbo=0.0, luces=0.0, nubes=1.0, dia=1.0, aire=1.0, esp=.012, calido=1.0, corre=(0, 0), luna=0.0):
    """La Tierra vista desde 'alto' radios de altura sobre centro = (lon, lat). sol: direccion en los ejes de la camara (x derecha, y arriba, z hacia el que mira).
    cabeceo: 0 mira el horizonte, 90 mira hacia abajo. rumbo: hacia donde mira (0 norte). luna: cuanta luz de luna deja ver mares, tierra y nubes del lado de noche. Devuelve RGB en 0..1 (lineal ya revelado)."""
    y, x = np.mgrid[0:h, 0:w].astype('f4'); f = .5 * w / np.tan(np.radians(fov / 2)); X, Y = (x + .5 - w / 2 + corre[0] * w) / f, -(y + .5 - h / 2 + corre[1] * h) / f; g = np.radians(giro); X, Y = X * np.cos(g) - Y * np.sin(g), X * np.sin(g) + Y * np.cos(g); L = 1 / np.sqrt(1 + X * X + Y * Y); lo, la = np.radians(centro); up = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]); este = np.array([-np.sin(lo), np.cos(lo), 0]); norte = np.cross(up, este); r = np.radians(rumbo); ad = norte * np.cos(r) + este * np.sin(r); c = np.radians(cabeceo); F = ad * np.cos(c) - up * np.sin(c); R = np.cross(F, up); R /= np.linalg.norm(R); U = np.cross(R, F); O = up * (1 + alto)
    D = (F[None, None] + X[..., None] * R + Y[..., None] * U) * L[..., None]; S = sol[0] * R + sol[1] * U - sol[2] * F; S = S / np.linalg.norm(S); b = (D * O).sum(-1); q = b * b - (O @ O - 1); toca = (q > 0) & (b < 0); t = np.where(toca, -b - np.sqrt(np.maximum(q, 0)), 0); P = O + D * t[..., None]; lon, lat = np.arctan2(P[..., 1], P[..., 0]), np.arcsin(np.clip(P[..., 2], -1, 1)); mu = (P * S).sum(-1); rgb = np.zeros((h, w, 3), 'f4'); lin = lambda a: np.where(a <= .04045, a / 12.92, ((np.maximum(a, 0) + .055) / 1.055) ** 2.4)
    col = lin(_toma(_mapa('tierra_c'), lon, lat, 3)) * 1.5; N = _mapa('nubes', gris=True); nb = np.clip((_toma(N, lon, lat, 3) - .16) / .62, 0, 1) ** 1.15 * nubes; mar = np.clip((col[..., 2] - col[..., 0] * 1.15) * 60, 0, 1); V = -D; H_ = V + S; H_ /= np.linalg.norm(H_, axis=-1, keepdims=True); br = np.maximum((P * H_).sum(-1), 0) ** 90 * mar * (1 - nb); k = np.clip(mu * 1.05 + .03, 0, 1)[..., None]; tib = np.clip(1 - mu / .32, 0, 1)[..., None] * calido; luzsol = np.array([1, 1, 1]) * (1 - tib) + np.array([1.25, .62, .30]) * tib; som = np.clip(_toma(N, lon - .004, lat - .003, 1) - .3, 0, 1)[..., None] * .5 * nubes
    s_ = (col * (1 - som) * (1 - nb[..., None]) + np.array([.92, .95, 1.0]) * nb[..., None]) * k * luzsol * 2.1 * dia + (br[..., None] * luzsol * 1.6) * k
    if luna: s_ = s_ + (col * (1 - nb[..., None]) + .8 * nb[..., None]) * np.array([.42, .62, 1.05]) * luna * np.clip(.25 - mu, 0, .25)[..., None] * 4
    co = np.maximum((P * V).sum(-1), .03); via = np.clip(1 / co, 0, 14); azul = np.array([.10, .28, .85]); cal = np.array([.95, .36, .12]); lu = np.clip(mu * 2.2 + .25, 0, 1)[..., None]; w1 = np.clip(1 - np.abs(mu + .02) / .22, 0, 1)[..., None] * calido; hz = (1 - np.exp(-.055 * via * aire))[..., None]; s_ = s_ * (1 - hz * .55) + (azul * (1 - w1) + cal * w1) * hz * lu * 1.25
    if luces: E = _toma(_mapa('tierra_luces', gris=True), lon, lat, 1); e = np.clip((E - .17) / .62, 0, 1) ** 1.9 * np.clip(.10 - mu, 0, .16) / .16 * (1 - nb * .75); s_ = s_ + e[..., None] * np.array([1.0, .58, .22]) * luces + np.clip(e - .35, 0, 1)[..., None] * np.array([1, .9, .7]) * luces; s_ = s_ + np.array([.010, .018, .040]) * (1 - nb[..., None]) + nb[..., None] * np.array([.02, .028, .05])
    rgb = np.where(toca[..., None], s_, 0); m = np.sqrt(np.maximum((O @ O) - b * b, 1e-9)); hh = np.where(b < 0, m - 1, 9); Q = O + D * (-b)[..., None]; Q = Q / np.linalg.norm(Q, axis=-1, keepdims=True); mq = (Q * S).sum(-1); de = np.exp(-np.maximum(hh, 0) / (esp * aire)); il = np.clip(mq * 2.6 + .42, 0, 1); w2 = np.clip(1 - np.abs(mq + .06) / .30, 0, 1) * calido; capa = np.clip(1 - np.maximum(hh, 0) / (esp * aire * .9), 0, 1) ** 1.5; at = (azul * 1.2 + np.array([.12, .22, .10])) * (1 - w2 * .55)[..., None] + (cal * capa[..., None] * 1.6 + np.array([.9, .75, .45]) * (capa ** 3)[..., None]) * w2[..., None]; at = at * (de * il)[..., None] * 1.7 + np.array([.03, .09, .06]) * de[..., None] * .5; rgb = np.where(toca[..., None], rgb, at)
    a = 1 - np.exp(-rgb * 1.55); a = np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055); return np.clip(a, 0, 1), toca, D, S
def cielo_estrellado(w, h, n=900, semilla=2, tam=1.0):
    """Puntos con brillo desparejo (RGB en 0..1)."""
    rg = np.random.default_rng(semilla); a = np.zeros((h, w, 3), 'f4')
    for _ in range(n):
        x, y = rg.integers(2, w - 2), rg.integers(2, h - 2); k = .15 + .85 * rg.random() ** 6; c = np.array([(1, 1, 1), (.75, .86, 1), (1, .88, .7)][rg.integers(3)]); r = (.6 + 1.2 * k) * tam; R = int(3 * r + 1); yy, xx = np.mgrid[-R:R + 1, -R:R + 1]; g = np.exp(-(xx ** 2 + yy ** 2) / (r * r))[..., None] * k; y0, x0 = max(0, y - R), max(0, x - R); y1, x1 = min(h, y + R + 1), min(w, x + R + 1); a[y0:y1, x0:x1] += (g * c)[y0 - y + R:y1 - y + R, x0 - x + R:x1 - x + R]
    return np.clip(a, 0, 1)
if __name__ == '__main__':
    os.makedirs(TMP + '/etiquetas', exist_ok=True)
    for n in sys.argv[1:] or ('luna_c', 'tierra_luces', 'tierra_c'):
        a = plano(caras(f'{RAIZ}/datos/planetas/{n}.igf'), 4096); Image.fromarray(a[..., 0] if a.shape[2] == 1 else a).save(f'{TMP}/etiquetas/{n}.jpg', quality=93); print(n, a.shape, flush=True)

"""Mar de nubes con volumen (marcha de rayos en numba), para poner detras del avion, del libro que vuela y del cohete.   Uso: nubes.py [nombre ...]
mar_nubes(w, h, ...) -> imagen RGBA: la nube con su luz y, en la transparencia, cuanto tapa el cielo."""
import math
import numpy as np
from numba import njit, prange
from PIL import Image

@njit(cache=True)
def _azar(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; n ^= n >> 16; return (n & 0xffffff) / 16777216.0
@njit(cache=True)
def _valor(x, y, z, p, s):
    """Ruido suave que se repite cada p."""
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); u, v, w = x - i, y - j, z - k; u, v, w = u * u * u * (u * (u * 6 - 15) + 10), v * v * v * (v * (v * 6 - 15) + 10), w * w * w * (w * (w * 6 - 15) + 10); r = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2): r += _azar((i + a) % p, (j + b) % p, (k + c) % p, s) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return r
@njit(cache=True)
def _celda(x, y, z, p, s):
    """1 en el centro de cada burbuja, 0 lejos: da las cabezas redondas de los cumulos."""
    i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); m = 9.0
    for a in range(-1, 2):
        for b in range(-1, 2):
            for c in range(-1, 2):
                q, r, t = (i + a) % p, (j + b) % p, (k + c) % p; dx, dy, dz = i + a + _azar(q, r, t, s) - x, j + b + _azar(q, r, t, s + 1) - y, k + c + _azar(q, r, t, s + 2) - z; d = dx * dx + dy * dy + dz * dz
                if d < m: m = d
    return max(0.0, 1.0 - math.sqrt(m))
@njit(parallel=True, cache=True)
def _textura(n, p, s):
    """n^3, repetible: burbujas en tres tamanos con una base de ruido suave."""
    T = np.empty((n, n, n), 'f4')
    for i in prange(n):
        for j in range(n):
            for k in range(n):
                x, y, z = i / n * p, j / n * p, k / n * p; a = _celda(x, y, z, p, s) * .625 + _celda(2 * x, 2 * y, 2 * z, 2 * p, s + 5) * .25 + _celda(4 * x, 4 * y, 4 * z, 4 * p, s + 9) * .125; b = _valor(x, y, z, p, s + 20) * .55 + _valor(2 * x, 2 * y, 2 * z, 2 * p, s + 21) * .3 + _valor(4 * x, 4 * y, 4 * z, 4 * p, s + 22) * .15; T[i, j, k] = a * .62 + b * .5
    return T
@njit(cache=True, inline='always')
def _leer(T, n, x, y, z):
    x, y, z = x * n, y * n, z * n; i, j, k = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); u, v, w = x - i, y - j, z - k; i %= n; j %= n; k %= n; a, b, c = (i + 1) % n, (j + 1) % n, (k + 1) % n
    return ((T[i, j, k] * (1 - w) + T[i, j, c] * w) * (1 - v) + (T[i, b, k] * (1 - w) + T[i, b, c] * w) * v) * (1 - u) + ((T[a, j, k] * (1 - w) + T[a, j, c] * w) * (1 - v) + (T[a, b, k] * (1 - w) + T[a, b, c] * w) * v) * u
@njit(cache=True)
def _densidad(T, D, n, m, x, y, z, z0, z1, manto, fino, esc, borde):
    """z0..z1: altura de la capa. manto: cuanto del cielo cubre (0..1)."""
    h = (z - z0) / (z1 - z0)
    if h <= 0 or h >= 1: return 0.0
    c = _leer(T, n, x * .055 * esc + .31, y * .055 * esc + .17, .4); alto = min(1.0, max(.10, (c - .52) * 3.4 + manto)); g = min(1.0, h / .10) * max(0.0, 1 - (h / alto) ** 2) ** .5; s = _leer(T, n, x * .21 * esc, y * .21 * esc, z * .21 * esc)
    d = s * g * 1.5 - .62
    if d <= 0: return 0.0
    e = _leer(D, m, x * .95 * esc + .15 * s, y * .95 * esc, z * .95 * esc - .2 * s); d -= (1 - e) * fino * max(0.0, 1 - d * 2.2); return min(1.0, max(0.0, d) * borde)
@njit(parallel=True, cache=True)
def _marcha(w, h, T, D, n, m, ojo, F, R, U, tx, ty, sol, z0, z1, manto, fino, esc, borde, dens, lejos, C_sol, C_cielo, C_suelo, C_aire, bruma, pasos):
    O = np.zeros((h, w, 4), 'f4'); g1, g2 = .62, -.15
    for j in prange(h):
        for i in range(w):
            px, py = ((i + .5) / w * 2 - 1) * tx, (1 - (j + .5) / h * 2) * ty; dx, dy, dz = F[0] + R[0] * px + U[0] * py, F[1] + R[1] * px + U[1] * py, F[2] + R[2] * px + U[2] * py; q = math.sqrt(dx * dx + dy * dy + dz * dz); dx, dy, dz = dx / q, dy / q, dz / q
            if abs(dz) < 1e-5: dz = 1e-5
            a, b = (z0 - ojo[2]) / dz, (z1 - ojo[2]) / dz; t0, t1 = max(0.0, min(a, b)), min(lejos, max(a, b))
            if t1 <= t0: continue
            co = dx * sol[0] + dy * sol[1] + dz * sol[2]; t = t0; dt0 = .036; tr = 1.0; cr = cg = cb = 0.0; al = 0.0; bl = 0.0; az = _azar(i, j, 7, 3); t += az * dt0; k = 0
            while t < t1 and tr > .012 and k < pasos:
                dt = dt0 * (1 + t * .16); k += 1; x, y, z = ojo[0] + dx * t, ojo[1] + dy * t, ojo[2] + dz * t; d = _densidad(T, D, n, m, x, y, z, z0, z1, manto, fino * max(.25, 1 - t / lejos), esc, borde)
                if d <= .001: t += dt * 1.35; continue
                od = 0.0; s = .07
                for l in range(6):
                    s2 = s * 1.75; r = (s + s2) * .5; od += _densidad(T, D, n, m, x + sol[0] * r, y + sol[1] * r, z + sol[2] * r, z0, z1, manto, fino * .5, esc, borde) * (s2 - s); s = s2
                od *= dens; L = 0.0; ka = kb = kc = 1.0
                for o in range(4):   # la luz rebota adentro de la nube: varias octavas cada vez mas blandas
                    f1, f2 = g1 * kc, g2 * kc; ph = .7 * (1 - f1 * f1) / (1 + f1 * f1 - 2 * f1 * co) ** 1.5 + .3 * (1 - f2 * f2) / (1 + f2 * f2 - 2 * f2 * co) ** 1.5; L += ka * math.exp(-od * kb) * ph; ka *= .62; kb *= .38; kc *= .55
                hh = (z - z0) / (z1 - z0); am = .35 + .65 * min(1.0, hh * 1.6); e = math.exp(-d * dens * dt); w_ = tr * (1 - e); v = 1 - math.exp(-t * bruma)
                r_ = C_sol[0] * L * .62 + C_cielo[0] * am + C_suelo[0] * (1 - am); g_ = C_sol[1] * L * .62 + C_cielo[1] * am + C_suelo[1] * (1 - am); b_ = C_sol[2] * L * .62 + C_cielo[2] * am + C_suelo[2] * (1 - am)
                cr += w_ * (r_ * (1 - v) + C_aire[0] * v); cg += w_ * (g_ * (1 - v) + C_aire[1] * v); cb += w_ * (b_ * (1 - v) + C_aire[2] * v); tr *= e; t += dt
            A = 1 - tr
            if A > 1e-4: O[j, i, 0], O[j, i, 1], O[j, i, 2], O[j, i, 3] = cr / A, cg / A, cb / A, A
    return O
_TEX = {}
def mar_nubes(w, h, ojo=(0, 0, 1.5), cabeceo=-9, fov=52, sol=(-.45, .55, .55), z0=-1.0, z1=1.0, manto=.62, fino=.30, esc=1.0, borde=7.0, dens=9.0, lejos=34, luz=(1.0, .93, .82), k_luz=1.5, cielo=(.30, .43, .66), suelo=(.20, .27, .40), aire=(.70, .84, .98), bruma=.035, pasos=640, semilla=1, expo=1.0):
    """ojo: la camara (z = altura, la capa va de z0 a z1); mira hacia +y con 'cabeceo' grados. fov: campo vertical. sol: hacia donde esta el sol. Devuelve una imagen RGBA."""
    if semilla not in _TEX: _TEX[semilla] = (_textura(112, 4, semilla), _textura(48, 4, semilla + 50))
    T, D = _TEX[semilla]; a = math.radians(cabeceo); F = np.array([0, math.cos(a), math.sin(a)]); R = np.array([1.0, 0, 0]); U = np.array([0, -math.sin(a), math.cos(a)]); ty = math.tan(math.radians(fov / 2)); s = np.array(sol, float); s /= np.linalg.norm(s); f = lambda c, k=1.0: np.array(c, float) * k
    O = _marcha(w, h, T, D, T.shape[0], D.shape[0], np.array(ojo, float), F, R, U, ty * w / h, ty, s, z0, z1, manto, fino, esc, borde, dens, float(lejos), f(luz, k_luz), f(cielo), f(suelo), f(aire), bruma, pasos)
    c = O[..., :3] * expo; c = c / (1 + np.maximum(c - .80, 0)); c = np.clip(c, 0, 1) ** (1 / 1.12)   # hombro suave para no quemar los blancos
    return Image.fromarray((np.clip(np.concatenate([c, O[..., 3:]], -1), 0, 1) * 255 + .5).astype('u1'), 'RGBA')

FONDOS = {
    'nubes_dia': (1536, 768, dict(sol=(-.65, .6, .24), k_luz=1.5, dens=13, bruma=.06, expo=.9)),
    'nubes_feria': (768, 1536, dict(ojo=(3, 2, 1.35), cabeceo=13, fov=74, sol=(-.6, .75, .20), k_luz=1.5, dens=13, bruma=.05, expo=.95, manto=.56, luz=(1.0, .76, .56), cielo=(.36, .42, .66), suelo=(.26, .24, .42), aire=(1.0, .80, .70))),
    'nubes_alto': (768, 1536, dict(ojo=(9, 4, 1.45), cabeceo=16, fov=74, sol=(.6, .5, .42), k_luz=1.45, dens=12, bruma=.05, expo=.93, manto=.50))}
if __name__ == '__main__':
    import os, sys
    from comun import TMP
    for n in sys.argv[1:] or FONDOS: w, h, k = FONDOS[n]; os.makedirs(TMP + '/renders', exist_ok=True); mar_nubes(w, h, **k).save(f'{TMP}/renders/{n}.png'); print(n)

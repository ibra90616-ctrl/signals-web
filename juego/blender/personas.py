#!/usr/bin/env python3
"""Paquete "personas": astronauta con traje de paseo espacial y gente comun, articulados por piezas rigidas (esqueleto de src/game/person.cpp).
Cada persona X son 15 mallas con su articulacion en el origen: X (cadera), X__torso, X__cabeza, X__brazo_i/_d, X__antebrazo_i/_d, X__mano_i/_d,
X__muslo_i/_d, X__pierna_i/_d y X__pie_i/_d, unidas por enganches con el nombre del hijo. +Z arriba, +Y adelante, +X derecha de la persona.
Uso: personas.py                       construye y exporta todo
     personas.py exportar id...        exporta un paquete solo con esas personas
     personas.py ver id...             hoja de revision (frente, tres cuartos, perfil, espalda y poses) en la carpeta HOJAS
     personas.py tris id...            triangulos por pieza"""
import sys, os, math, time, tempfile, hashlib, random
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(tempfile.gettempdir(), "ignis_numba"))   # la primera vez compila unos segundos
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ignis_bl import *
import ignis_bl as B

# ============================================================ formas suaves por campo de distancia ============================================================
# Un Campo es una lista de primitivas (esferas, conos redondos, secciones apiladas...) que se suman, restan o cruzan con mezcla suave, mas
# deformaciones (arrugas, fuelles, costuras). Se evalua compilado con numba, se extrae la superficie en una grilla fina y Blender la decima.
import math, os, hashlib
import numpy as np
try: from numba import njit, prange
except ImportError:   # sin numba anda igual, muy lento
    prange = range
    def njit(*a, **k): return a[0] if a and callable(a[0]) else (lambda f: f)
ESF, ELI, CON, CAJ, TOR, CIL, PLA, LOF, ALM, CAD, FUE, ARR, OND, SUR, ABR, CIE, ENG = range(17)
NF = 32

@njit(cache=True, fastmath=True, inline="always")
def _smin(a, b, k):
    m = a if a < b else b
    if k <= 0: return m
    h = k - abs(a - b)
    return m if h <= 0 else m - h * h * .25 / k
@njit(cache=True, fastmath=True, inline="always")
def _smax(a, b, k): return -_smin(-a, -b, k)
@njit(cache=True, fastmath=True, inline="always")
def _paso(a, b, x):
    t = (x - a) / (b - a); t = 0. if t < 0 else 1. if t > 1 else t; return t * t * (3 - 2 * t)
@njit(cache=True, fastmath=True)
def _cono(x, y, z, bx, by, bz, r1, r2):
    l2 = bx * bx + by * by + bz * bz; rr = r1 - r2; a2 = l2 - rr * rr
    if a2 <= 1e-12:
        d1 = math.sqrt(x * x + y * y + z * z) - r1; d2 = math.sqrt((x - bx) ** 2 + (y - by) ** 2 + (z - bz) ** 2) - r2; return min(d1, d2)
    il = 1 / l2; h = x * bx + y * by + z * bz; w = h - l2; qx, qy, qz = x * l2 - bx * h, y * l2 - by * h, z * l2 - bz * h; x2 = qx * qx + qy * qy + qz * qz; y2 = h * h * l2; z2 = w * w * l2; k = (rr * rr if rr > 0 else -rr * rr) * x2
    if (z2 if w > 0 else -z2) * a2 > k: return math.sqrt(x2 + z2) * il - r2
    if (y2 if h > 0 else -y2) * a2 < k: return math.sqrt(x2 + y2) * il - r1
    return (math.sqrt(x2 * a2 * il) + h * rr) * il - r1
@njit(cache=True, fastmath=True, inline="always")
def _gr(ix, iy, iz, fx, fy, fz):
    h = (ix * 73856093) ^ (iy * 19349663) ^ (iz * 83492791); h = (h ^ (h >> 13)) * 1274126177; h = (h ^ (h >> 16)) & 15; u = fx if h < 8 else fy; v = fy if h < 4 else (fx if h == 12 or h == 14 else fz); return (u if (h & 1) == 0 else -u) + (v if (h & 2) == 0 else -v)
@njit(cache=True, fastmath=True)
def ruido(x, y, z):
    ix, iy, iz = int(math.floor(x)), int(math.floor(y)), int(math.floor(z)); x -= ix; y -= iy; z -= iz; u, v, w = x * x * x * (x * (x * 6 - 15) + 10), y * y * y * (y * (y * 6 - 15) + 10), z * z * z * (z * (z * 6 - 15) + 10)
    a = _gr(ix, iy, iz, x, y, z); a += u * (_gr(ix + 1, iy, iz, x - 1, y, z) - a); b = _gr(ix, iy + 1, iz, x, y - 1, z); b += u * (_gr(ix + 1, iy + 1, iz, x - 1, y - 1, z) - b)
    c = _gr(ix, iy, iz + 1, x, y, z - 1); c += u * (_gr(ix + 1, iy, iz + 1, x - 1, y, z - 1) - c); d = _gr(ix, iy + 1, iz + 1, x, y - 1, z - 1); d += u * (_gr(ix + 1, iy + 1, iz + 1, x - 1, y - 1, z - 1) - d)
    a += v * (b - a); c += v * (d - c); return a + w * (c - a)

@njit(cache=True, fastmath=True)
def _prim(t, x, y, z, F, i, T, o, m):
    if t == ESF: return math.sqrt(x * x + y * y + z * z) - F[i, 18]
    if t == ELI:
        a, b, c = F[i, 18], F[i, 19], F[i, 20]; x /= a; y /= b; z /= c; k0 = math.sqrt(x * x + y * y + z * z); k1 = math.sqrt((x / a) ** 2 + (y / b) ** 2 + (z / c) ** 2)
        return -min(a, b, c) if k1 < 1e-9 else k0 * (k0 - 1) / k1
    if t == CON: return _cono(x, y, z, F[i, 18], F[i, 19], F[i, 20], F[i, 21], F[i, 22])
    if t == CAJ:
        r = F[i, 21]; qx, qy, qz = abs(x) - F[i, 18] + r, abs(y) - F[i, 19] + r, abs(z) - F[i, 20] + r; e = max(qx, qy, qz); qx = max(qx, 0.); qy = max(qy, 0.); qz = max(qz, 0.); return math.sqrt(qx * qx + qy * qy + qz * qz) + min(e, 0.) - r
    if t == TOR: q = math.sqrt(x * x + y * y) - F[i, 18]; return math.sqrt(q * q + z * z) - F[i, 19]
    if t == CIL:
        r = F[i, 20]; qx = math.sqrt(x * x + y * y) - F[i, 18] + r; qz = abs(z) - F[i, 19] + r; e = max(qx, qz); qx = max(qx, 0.); qz = max(qz, 0.); return math.sqrt(qx * qx + qz * qz) + min(e, 0.) - r
    if t == PLA: return z
    if t == LOF:
        z0, z1, re = F[i, 18], F[i, 19], F[i, 20]; zc = z0 if z < z0 else z1 if z > z1 else z; u = (zc - z0) / (z1 - z0) * (m - 1); j = int(u)
        if j > m - 2: j = m - 2
        f = u - j; g = 1 - f; o += j * 6; a = T[o] * g + T[o + 6] * f; bf = T[o + 1] * g + T[o + 7] * f; bb = T[o + 2] * g + T[o + 8] * f; x -= T[o + 3] * g + T[o + 9] * f; y -= T[o + 4] * g + T[o + 10] * f; n = T[o + 5] * g + T[o + 11] * f
        b = bf if y > 0 else bb; x = abs(x) / a; y = abs(y) / b
        if abs(n - 2) < 1e-3: q = math.sqrt(x * x + y * y); gx, gy = x / a, y / b; d = -min(a, b) if q < 1e-6 else (q - 1) * q / math.sqrt(gx * gx + gy * gy)
        else:
            s = x ** n + y ** n
            if s < 1e-9: d = -min(a, b)
            else: q = s ** (1 / n); e = q ** (1 - n); gx, gy = e * x ** (n - 1) / a, e * y ** (n - 1) / b; d = (q - 1) / math.sqrt(gx * gx + gy * gy)
        q = max(abs(T[o + 6] - T[o]), abs(T[o + 7] - T[o + 1]) if b == bf else abs(T[o + 8] - T[o + 2])) * (m - 1) / (z1 - z0); d = max(d, -min(a, b)) / math.sqrt(1 + q * q); dz = z0 - z if z < z0 else z - z1 if z > z1 else 0.
        if dz > 0: d = max(d, 0.); d = math.sqrt(d * d + dz * dz)
        else: d = max(d, max(z0 - z, z - z1))
        return d - re
    if t == ALM:
        w, hu, hd = F[i, 18], F[i, 19], F[i, 20]; ru, rd = (w * w + hu * hu) / (2 * hu), (w * w + hd * hd) / (2 * hd); a = math.sqrt(x * x + (z - hu + ru) ** 2) - ru; b = math.sqrt(x * x + (z + hd - rd) ** 2) - rd; return max(a, b, abs(y) - F[i, 21])
    if t == CAD:
        d = 1e9; k = F[i, 18]
        for j in range(m - 1): p = o + j * 4; d = _smin(d, _cono(x - T[p], y - T[p + 1], z - T[p + 2], T[p + 4] - T[p], T[p + 5] - T[p + 1], T[p + 6] - T[p + 2], T[p + 3], T[p + 7]), k)
        return d
    return 1e9

@njit(cache=True, fastmath=True)
def _d1(px, py, pz, I, F, T):
    d = 1e9; s0 = s1 = s2 = 1e9; sp = 0
    for i in range(I.shape[0]):
        t = I[i, 0]; op = I[i, 1]; k = F[i, 0]
        if t == ABR:
            if sp == 0: s0 = d
            elif sp == 1: s1 = d
            else: s2 = d
            sp += 1; d = 1e9; continue
        if t == CIE:
            sp -= 1; e = d; d = s0 if sp == 0 else s1 if sp == 1 else s2
            d = _smin(d, e, k) if op == 0 else _smax(d, -e, k) if op == 1 else _smax(d, e, k); continue
        if t == ENG: d -= F[i, 18]; continue
        br = F[i, 1]
        if br < 1e8:
            ex, ey, ez = px - F[i, 2], py - F[i, 3], pz - F[i, 4]; lb = math.sqrt(ex * ex + ey * ey + ez * ez) - br
            if t >= FUE and t <= SUR:
                if lb > 0: continue
            elif op == 0:
                if lb > d + k and lb > 0: continue
            elif op == 1:
                if lb > 0 and lb > k - d: continue
        x0, y0, z0 = px - F[i, 5], py - F[i, 6], pz - F[i, 7]; x = F[i, 8] * x0 + F[i, 9] * y0 + F[i, 10] * z0; y = F[i, 11] * x0 + F[i, 12] * y0 + F[i, 13] * z0; z = F[i, 14] * x0 + F[i, 15] * y0 + F[i, 16] * z0
        if t < FUE:
            e = _prim(t, x, y, z, F, i, T, I[i, 2], I[i, 3]) * F[i, 17]; d = _smin(d, e, k) if op == 0 else _smax(d, -e, k) if op == 1 else _smax(d, e, k)
        elif t == FUE:
            a, b, f = F[i, 18], F[i, 19], F[i, 23]
            if z > a - f and z < b + f: d -= F[i, 21] * abs(math.sin(math.pi * (z - a) / F[i, 20])) ** F[i, 22] * _paso(a - f, a, z) * (1 - _paso(b, b + f, z))
        elif t == ARR:
            e = (x / F[i, 22]) ** 2 + (y / F[i, 23]) ** 2 + (z / F[i, 24]) ** 2
            if e < 7:
                s = F[i, 26]; q = ruido(x * F[i, 18] + s, y * F[i, 19] + s * 1.71, z * F[i, 20] + s * 2.37); md = int(F[i, 25])
                if md == 1: q = abs(q) * 2.2 - .45
                elif md == 2: q = .45 - abs(q) * 2.2
                elif md == 3: q = abs(q) * 1.6 - .5 + (abs(ruido(x * F[i, 18] * 2.1 + 7, y * F[i, 19] * 2.1 + s, z * F[i, 20] * 2.1)) - .25) * .9
                d -= F[i, 21] * q * math.exp(-e)
        elif t == OND:
            a, b, f = F[i, 20], F[i, 21], F[i, 22]
            if z > a - f and z < b + f:
                q = math.sin(F[i, 18] * math.atan2(y, x) + F[i, 24] + F[i, 25] * z); p = F[i, 23]
                if p != 1: q = (abs(q) ** p) * (1 if q > 0 else -1)
                d -= F[i, 19] * q * _paso(a - f, a + 1e-9, z) * (1 - _paso(b, b + f + 1e-9, z))
        elif t == SUR:
            if abs(x) < F[i, 20] and abs(y) < F[i, 21]: d += F[i, 19] * math.exp(-(z / F[i, 18]) ** 2)
    return d

@njit(cache=True, parallel=True, fastmath=True)
def evaluar(P, I, F, T):
    n = P.shape[0]; D = np.empty(n)
    for i in prange(n): D[i] = _d1(P[i, 0], P[i, 1], P[i, 2], I, F, T)
    return D
@njit(cache=True, parallel=True, fastmath=True)
def gradiente(P, I, F, T, e):
    n = P.shape[0]; G = np.empty((n, 3))
    for i in prange(n):
        x, y, z = P[i, 0], P[i, 1], P[i, 2]; a = _d1(x + e, y - e, z - e, I, F, T); b = _d1(x - e, y - e, z + e, I, F, T); c = _d1(x - e, y + e, z - e, I, F, T); d = _d1(x + e, y + e, z + e, I, F, T)
        G[i, 0] = (a - b - c + d) / (4 * e); G[i, 1] = (-a - b + c + d) / (4 * e); G[i, 2] = (-a + b - c + d) / (4 * e)
    return G
@njit(cache=True, parallel=True, fastmath=True)
def _grilla(lo, n, h, I, F, T, B, L):
    nx, ny, nz = n; D = np.empty((nx, ny, nz), np.float32); bx, by, bz = -(-nx // B), -(-ny // B), -(-nz // B); R = B * h * .8661 * L + h
    for q in prange(bx * by * bz):
        a, b, c = q // (by * bz), (q // bz) % by, q % bz; d = _d1(lo[0] + (a * B + B * .5 - .5) * h, lo[1] + (b * B + B * .5 - .5) * h, lo[2] + (c * B + B * .5 - .5) * h, I, F, T); lejos = abs(d) > R
        for i in range(a * B, min(nx, a * B + B)):
            for j in range(b * B, min(ny, b * B + B)):
                for k in range(c * B, min(nz, c * B + B)): D[i, j, k] = d if lejos else _d1(lo[0] + i * h, lo[1] + j * h, lo[2] + k * h, I, F, T)
    return D
@njit(cache=True)
def _redes(D, lo, h):
    """Superficie por 'surface nets': un vertice por celda cortada y un cuadrilatero por arista cortada."""
    nx, ny, nz = D.shape; V = []; Q = []; idx = np.full((nx, ny, nz), -1, np.int32)
    for i in range(nx - 1):
        for j in range(ny - 1):
            for k in range(nz - 1):
                s = 0
                for c in range(8): s += D[i + (c & 1), j + ((c >> 1) & 1), k + (c >> 2)] < 0
                if s == 0 or s == 8: continue
                x = y = z = 0.; m = 0
                for c in range(8):
                    for b in (1, 2, 4):
                        if c & b: continue
                        e = c | b; d0, d1 = D[i + (c & 1), j + ((c >> 1) & 1), k + (c >> 2)], D[i + (e & 1), j + ((e >> 1) & 1), k + (e >> 2)]
                        if (d0 < 0) == (d1 < 0): continue
                        t = d0 / (d0 - d1); x += (c & 1) + (t if b == 1 else 0); y += ((c >> 1) & 1) + (t if b == 2 else 0); z += (c >> 2) + (t if b == 4 else 0); m += 1
                idx[i, j, k] = len(V); V.append((lo[0] + (i + x / m) * h, lo[1] + (j + y / m) * h, lo[2] + (k + z / m) * h))
    for i in range(1, nx - 1):
        for j in range(1, ny - 1):
            for k in range(1, nz - 1):
                a = D[i, j, k] < 0
                if a != (D[i + 1, j, k] < 0): q = (idx[i, j - 1, k - 1], idx[i, j, k - 1], idx[i, j, k], idx[i, j - 1, k]); Q.append(q if a else (q[3], q[2], q[1], q[0]))
                if a != (D[i, j + 1, k] < 0): q = (idx[i - 1, j, k - 1], idx[i - 1, j, k], idx[i, j, k], idx[i, j, k - 1]); Q.append(q if a else (q[3], q[2], q[1], q[0]))
                if a != (D[i, j, k + 1] < 0): q = (idx[i - 1, j - 1, k], idx[i, j - 1, k], idx[i, j, k], idx[i - 1, j, k]); Q.append(q if a else (q[3], q[2], q[1], q[0]))
    return V, Q

def _rot(r):
    """Matriz 3x3 desde None, grados (x, y, z), o una matriz."""
    if r is None: return np.eye(3)
    r = np.asarray(r, float)
    if r.shape == (3, 3): return r
    a, b, c = np.radians(r); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X
def hacia(z, x=None):
    """Rotacion cuyo +Z local apunta a z (y +X lo mas parecido posible a x)."""
    z = np.asarray(z, float); z = z / np.linalg.norm(z); x = np.asarray(x if x is not None else ((1, 0, 0) if abs(z[0]) < .9 else (0, 1, 0)), float); x = x - z * (x @ z); x /= np.linalg.norm(x); return np.stack([x, np.cross(z, x), z], 1)

class Campo:
    def __init__(s): s.I, s.F, s.T, s.nt = [], [], [], 0; s._c = None
    def _fila(s, t, op, k, c, R, fs, p, br=1e9, bc=None, tab=None):
        f = np.zeros(NF); f[0] = k; f[1] = br; f[2:5] = c if bc is None else bc; f[5:8] = c; f[8:17] = np.asarray(R, float).T.reshape(-1) if not isinstance(R, tuple) else R[0].reshape(-1); f[17] = fs; f[18:18 + len(p)] = p; o = m = 0
        if tab is not None: tab = np.asarray(tab, float); o, m = s.nt, len(tab); s.T.append(tab.reshape(-1)); s.nt += tab.size
        s.I.append((t, {"+": 0, "-": 1, "&": 2}[op], o, m)); s.F.append(f); s._c = None; return s
    def _esc(s, R, e):
        """Inversa de rotacion*escala: coordenadas locales = E^-1 R^T (p - c)."""
        e = np.asarray(e, float); return (np.diag(1 / e) @ R.T,), float(e.min())
    def esfera(s, c, r, op="+", k=0.0): return s._fila(ESF, op, k, c, np.eye(3), 1, (r,), r)
    def elip(s, c, r, op="+", k=0.0, rot=None): return s._fila(ELI, op, k, c, _rot(rot), 1, r, max(r) * 1.02)
    def cono(s, a, b, ra, rb=None, op="+", k=0.0, chato=None):
        """Cono redondo de a a b. chato = (direccion, factor): achata en esa direccion."""
        a, b = np.asarray(a, float), np.asarray(b, float); rb = ra if rb is None else rb; bc = (a + b) / 2; br = np.linalg.norm(b - a) / 2 + max(ra, rb)
        if chato is None: return s._fila(CON, op, k, a, np.eye(3), 1, (*(b - a), ra, rb), br, bc)
        R = hacia(chato[0], b - a); M, fs = s._esc(R, (1, 1, chato[1])); return s._fila(CON, op, k, a, M, fs, (*(M[0] @ (b - a)), ra, rb), br, bc)
    def cadena(s, P, r, op="+", k=0.0, kk=0.0):
        P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), (len(P),)); bc = (P.min(0) + P.max(0)) / 2; br = (np.linalg.norm(P - bc, axis=1) + r).max(); return s._fila(CAD, op, k, (0, 0, 0), np.eye(3), 1, (kk,), br, bc, np.column_stack([P, r]))
    def caja(s, c, h, r=0.0, op="+", k=0.0, rot=None): return s._fila(CAJ, op, k, c, _rot(rot), 1, (*h, r), float(np.linalg.norm(h)))
    def toro(s, c, R, r, op="+", k=0.0, rot=None, esc=(1, 1, 1)): M, fs = s._esc(_rot(rot), esc); return s._fila(TOR, op, k, c, M, fs, (R, r), (R + r) * max(esc))
    def cil(s, c, R, h, r=0.0, op="+", k=0.0, rot=None, esc=(1, 1, 1)): M, fs = s._esc(_rot(rot), esc); return s._fila(CIL, op, k, c, M, fs, (R, h, r), math.hypot(R, h) * max(esc))
    def plano(s, c, n, op="-", k=0.0): return s._fila(PLA, op, k, c, hacia(-np.asarray(n, float)) if op == "-" else hacia(n), 1, ())
    def almendra(s, c, w, hu, hd, prof, op="-", k=0.0, rot=None): return s._fila(ALM, op, k, c, _rot(rot), 1, (w, hu, hd, prof), math.hypot(math.hypot(w, max(hu, hd)), prof))
    def loft(s, filas, op="+", k=0.0, c=(0, 0, 0), rot=None, re=0.0, m=65):
        """Secciones apiladas en Z local. filas: (z, medio ancho, frente, fondo[, x0, y0, n])."""
        from scipy.interpolate import PchipInterpolator
        A = np.array([(list(f) + [0, 0, 2][len(f) - 4:]) if len(f) < 7 else list(f) for f in filas], float); A = A[np.argsort(A[:, 0])]; z0, z1 = A[0, 0], A[-1, 0]; Z = np.linspace(z0, z1, m); B = PchipInterpolator(A[:, 0], A[:, 1:])(Z) if len(A) > 2 else np.array([[np.interp(z, A[:, 0], A[:, q]) for q in range(1, 7)] for z in Z])
        if re: B[:, :3] -= re; z0, z1 = z0 + re, z1 - re
        B[:, :3] = np.maximum(B[:, :3], 1e-4); R = _rot(rot); q = np.abs(B[:, 3]) + B[:, 0], np.abs(B[:, 4]) + np.maximum(B[:, 1], B[:, 2]); br = max(math.hypot(math.hypot(q[0].max(), q[1].max()), (z1 - z0) / 2) + re, 1e-3); return s._fila(LOF, op, k, c, R, 1, (z0, z1, re), br, np.asarray(c, float) + R @ np.array((0, 0, (z0 + z1) / 2)), B)
    # deformaciones: se aplican a todo lo anterior (o a lo que va del ultimo abrir)
    def fuelle(s, z0, z1, paso, alto, forma=.7, borde=.01, c=(0, 0, 0), rot=None): return s._fila(FUE, "+", 0, c, _rot(rot), 1, (z0, z1, paso, alto, forma, borde))
    def arruga(s, c, radios, frec, alto, modo=1, sem=0.0, rot=None): return s._fila(ARR, "+", 0, c, _rot(rot), 1, (*frec, alto, *radios, modo, sem + .37), max(radios) * 2.65)
    def onda(s, n, alto, z0, z1, borde=.01, forma=1.0, fase=0.0, giro=0.0, c=(0, 0, 0), rot=None): return s._fila(OND, "+", 0, c, _rot(rot), 1, (n, alto, z0, z1, borde, forma, fase, giro))
    def surco(s, c, normal, ancho, prof, ex=1e3, ey=1e3, x=None): return s._fila(SUR, "+", 0, c, hacia(normal, x), 1, (ancho, prof, ex, ey))
    def abrir(s): return s._fila(ABR, "+", 0, (0, 0, 0), np.eye(3), 1, ())
    def cerrar(s, op="+", k=0.0): return s._fila(CIE, op, k, (0, 0, 0), np.eye(3), 1, ())
    def engordar(s, e): return s._fila(ENG, "+", 0, (0, 0, 0), np.eye(3), 1, (e,))
    def mas(s, o, op="+", k=0.0):
        """Agrega otro campo entero como un grupo."""
        s.abrir(); b = s.nt
        for i, f in zip(o.I, o.F): s.I.append((i[0], i[1], i[2] + b if i[3] else 0, i[3])); s.F.append(f.copy())
        s.T += o.T; s.nt += o.nt; return s.cerrar(op, k)
    def copia(s): c = Campo(); c.I = list(s.I); c.F = [f.copy() for f in s.F]; c.T = list(s.T); c.nt = s.nt; return c
    def espejo(s):
        """Refleja todo en X."""
        c = s.copia(); S = np.diag((-1., 1, 1))
        for f in c.F: f[2] *= -1; f[5] *= -1; f[8:17] = (f[8:17].reshape(3, 3) @ S).reshape(-1)
        return c
    @property
    def prog(s):
        if s._c is None: s._c = (np.array(s.I, np.int64).reshape(-1, 4), np.array(s.F, float).reshape(-1, NF), np.concatenate(s.T) if s.T else np.zeros(1))
        return s._c
    def __call__(s, P): P = np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3)); return evaluar(P, *s.prog)
    def grad(s, P, e=6e-4): return gradiente(np.ascontiguousarray(np.asarray(P, float).reshape(-1, 3)), *s.prog, e)
    def normal(s, P, e=6e-4): g = s.grad(P, e); return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    def pegar(s, P, n=4, tope=None):
        """Lleva los puntos a la superficie siguiendo el gradiente."""
        P = np.asarray(P, float).reshape(-1, 3).copy()
        for _ in range(n):
            d = s(P); g = s.grad(P); q = d / np.maximum((g * g).sum(1), .05)
            if tope: q = np.clip(q, -tope, tope)
            P -= g * q[:, None]
        return P
    def rayo(s, O, D, n=90, lejos=3.0):
        """Primer cruce desde O en la direccion D (vectorizado); O tiene que estar afuera."""
        O = np.asarray(O, float).reshape(-1, 3); D = np.broadcast_to(np.asarray(D, float).reshape(-1, 3), O.shape); D = D / np.linalg.norm(D, axis=1, keepdims=True); t = np.zeros(len(O))
        for _ in range(n): t = np.minimum(t + np.clip(s(O + D * t[:, None]), -.02, .2) * .7, lejos)
        return O + D * t[:, None]
    def salir(s, O, D, lejos=.6, n=48):
        """Ultima salida (de adentro hacia afuera) a lo largo de un rayo: sirve para mallas en abanico desde un eje."""
        O = np.asarray(O, float).reshape(-1, 3); D = np.broadcast_to(np.asarray(D, float).reshape(-1, 3), O.shape); D = D / np.linalg.norm(D, axis=1, keepdims=True); t = np.linspace(0, lejos, n); P = O[:, None] + D[:, None] * t[None, :, None]; d = s(P.reshape(-1, 3)).reshape(len(O), n); ad = d < 0; j = np.where(ad.any(1), n - 1 - ad[:, ::-1].argmax(1), 0); j = np.minimum(j, n - 2); a, b = t[j], t[j + 1]
        for _ in range(14): m = (a + b) / 2; q = s(O + D * m[:, None]) < 0; a, b = np.where(q, m, a), np.where(q, b, m)
        return O + D * ((a + b) / 2)[:, None]
    def limites(s, margen=.01):
        lo, hi = np.full(3, 1e9), np.full(3, -1e9); prof = 0
        for i, f in zip(s.I, s.F):
            if i[0] == ABR: prof += 1
            elif i[0] == CIE: prof -= 1
            elif i[0] < FUE and i[1] == 0 and f[1] < 1e8: lo, hi = np.minimum(lo, f[2:5] - f[1]), np.maximum(hi, f[2:5] + f[1])
        return lo - margen, hi + margen
    def malla(s, h, lo=None, hi=None, L=1.5):
        """(vertices, cuadrilateros, normales) con celdas de h metros."""
        a, b = s.limites(); lo = a if lo is None else np.maximum(a, lo); hi = b if hi is None else np.minimum(b, hi); lo = np.asarray(lo, float) - 1.37 * h; n = np.ceil((np.asarray(hi) - lo) / h).astype(int) + 3; I, F, T = s.prog
        D = _grilla(lo, (int(n[0]), int(n[1]), int(n[2])), h, I, F, T, 8, L); V, Q = _redes(D, lo, h)
        if not len(V): raise ValueError("campo vacio")
        V, Q = np.array(V), np.array(Q, np.int64); return s.pegar(V, 2, .7 * h), Q, None

# ================================================================ de campos a mallas ================================================================
CACHE = os.environ.get("CACHE_PERSONAS")   # carpeta opcional para no volver a extraer formas que no cambiaron (al modelar)
CAL = float(os.environ.get("CAL_PERSONAS", "1"))   # >1: celdas mas grandes, para bocetos
_l = lambda c, attr, n, t: (lambda a: (c.foreach_get(attr, a), a)[1])(np.empty(n, t))
def _u(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

def rapido(nombre, V, F, mats, mi=None, uv=None, N=None, suave=None):
    """Objeto de Blender desde arreglos. F: (n, 3 o 4); mi: material por cara; uv: (n, k, 2); N: normales por vertice."""
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32); n, k = F.shape; me = bpy.data.meshes.new(nombre); me.vertices.add(len(V)); me.vertices.foreach_set("co", V.reshape(-1)); me.loops.add(n * k); me.loops.foreach_set("vertex_index", F.reshape(-1)); me.polygons.add(n); me.polygons.foreach_set("loop_start", np.arange(n, dtype=np.int32) * k)
    for m in ([mats] if isinstance(mats, str) else mats): me.materials.append(mat(m))
    if mi is not None: me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    me.uv_layers.new(name="UV"); me.update(calc_edges=True); o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    if uv is not None: me.uv_layers.active.data.foreach_set("uv", np.asarray(uv, np.float32).reshape(-1))
    else: caja_uv(o)
    me.polygons.foreach_set("use_smooth", [True] * n)
    if N is not None: me.normals_split_custom_set_from_vertices(np.asarray(N, np.float32))
    elif suave: sombreado(o, suave)
    return o

def cortar(V, F, f, mi, otras=()):
    """Corta los triangulos por la curva f = 0 (los cruces se afinan sobre la funcion), solo donde las 'otras' funciones son positivas. mi: material por cara, que se hereda."""
    d = np.asarray(f(V), float); d = np.where(np.abs(d) < 1e-9, 1e-9, d); s = d > 0; q = s[F]; E = np.sort(np.stack([F, np.roll(F, -1, 1)], -1), -1); x = q != np.roll(q, -1, 1)   # lado j: de F[j] a F[j + 1]
    if otras: h = np.min([g(V) for g in otras], axis=0); vivo = (h[F].max(1) > 0)[:, None] & x
    else: vivo = x
    if not vivo.any(): return V, F, mi
    n = len(V); cl = E[..., 0].astype(np.int64) * n + E[..., 1]; U = np.unique(cl[vivo]); P0, P1 = V[U // n], V[U % n]; d0, d1 = d[U // n], d[U % n]; s0 = d0 > 0; lo, hi = np.zeros(len(U)), np.ones(len(U)); t = d0 / (d0 - d1)
    for _ in range(5): v = f(P0 + (P1 - P0) * t[:, None]); g = (v > 0) == s0; lo, d0 = np.where(g, t, lo), np.where(g, v, d0); hi, d1 = np.where(g, hi, t), np.where(g, d1, v); t = lo + (hi - lo) * np.clip(d0 / np.where(np.abs(d0 - d1) < 1e-12, 1e-12, d0 - d1), .05, .95)
    V = np.concatenate([V, P0 + (P1 - P0) * np.clip(t, .02, .98)[:, None]]); ix = np.searchsorted(U, cl); ix = np.minimum(ix, len(U) - 1); hay = U[ix] == cl; c = hay.sum(1); R, M = [F[c == 0]], [mi[c == 0]]; ar = lambda k: np.arange(k.sum())
    k = c == 1; j = hay[k].argmax(1); G = F[k]; i = ar(k); a, b, e = G[i, j], G[i, (j + 1) % 3], G[i, (j + 2) % 3]; p = n + ix[k][i, j]; R += [np.stack([a, p, e], 1), np.stack([p, b, e], 1)]; M += [mi[k]] * 2
    k = c >= 2; j = (~hay[k]).argmax(1); G = F[k]; i = ar(k); b, e, a = G[i, j], G[i, (j + 1) % 3], G[i, (j + 2) % 3]; r, p = n + ix[k][i, (j + 1) % 3], n + ix[k][i, (j + 2) % 3]; R += [np.stack([a, p, r], 1), np.stack([p, b, e], 1), np.stack([p, e, r], 1)]; M += [mi[k]] * 3
    return V, np.concatenate(R), np.concatenate(M)
def banda(z, w, eje=2): return [lambda P: P[:, eje] - z + w / 2, lambda P: z + w / 2 - P[:, eje]]

def _decimar(V, F, m, nt, peso=None, fp=3e-5):
    o = rapido("d", V, F, m); d = o.modifiers.new("d", "DECIMATE"); d.ratio = min(1, nt / len(F)); d.use_collapse_triangulate = True
    if peso:
        w = 1 - np.clip(peso(V), 0, .97); g = o.vertex_groups.new(name="w"); w = np.round(w * 32)
        for a in np.unique(w): g.add(np.nonzero(w == a)[0].tolist(), float(a / 32), "REPLACE")
        d.vertex_group = "w"; d.vertex_group_factor = fp
    aplicar(o); me = o.data; me.calc_loop_triangles(); V = _l(me.vertices, "co", len(me.vertices) * 3, np.float32).reshape(-1, 3).astype(float); F = _l(me.loop_triangles, "vertices", len(me.loop_triangles) * 3, np.int32).reshape(-1, 3); quitar(o); return V, F
RECETAS = []   # como rehacer cada forma con menos triangulos, para los niveles de detalle: (campo, funcion(proporcion, margen) -> objeto)
def _meter(C, V, F, N, margen):
    """Cuanto hundir cada vertice para que la malla liviana quede entera adentro de la superficie de verdad: la sombra de un nivel de detalle
    (el juego usa uno mas liviano que el que se ve) no mancha asi a la malla fina."""
    n = 6; W = np.array([(a, b, n - a - b) for a in range(n + 1) for b in range(n + 1 - a)], float) / n; W2 = W / (W * W).sum(1, keepdims=True); p = np.zeros(len(V)); tope = np.maximum(.5 * np.max([-C(V - N * t) for t in (.003, .006, .010, .016, .025, .040)], axis=0), .0002)
    for _ in range(5):
        e = C(np.einsum("kj,njd->nkd", W, (V - N * p[:, None])[F]).reshape(-1, 3)).reshape(len(F), -1) * 1.1 + margen; q = np.zeros(len(V)); np.maximum.at(q, F.reshape(-1), np.maximum(e[..., None] * W2[None], 0).max(1).reshape(-1)); p = np.minimum(p + q, tope)
        if q.max() < 2e-4: break
    return p
def usados(V, F): k, j = np.unique(F, return_inverse=True); return V[k], j.reshape(F.shape)
def forma(C, h, tris, m, uv=None, lo=None, hi=None, peso=None, pinta=(), en=None, sim=False, L=1.5, nombre="f", fp=3e-5, pega=False):
    """Malla final de un campo: extrae con celdas de h metros, decima a 'tris' triangulos (peso(P) 0..1 protege detalle), corta por las
    curvas de 'pinta' = [(funcion o lista de funciones que tienen que dar > 0, material)...] y toma las normales del campo. uv: funcion (V, F, N) -> (n, 3, 2)."""
    h = h * CAL; I, Fp, T = C.prog; cl = hashlib.md5(b"4" + I.tobytes() + Fp.tobytes() + T.tobytes() + repr((h, tris, None if lo is None else tuple(lo), None if hi is None else tuple(hi), sim, L, fp, pega)).encode() + (peso(np.random.default_rng(1).uniform(-.3, .3, (400, 3))).tobytes() if peso else b"")).hexdigest(); f = os.path.join(CACHE, cl + ".npz") if CACHE else None
    if f and os.path.exists(f): z = np.load(f); V, F = z["V"], z["F"]
    else:
        V, Q, _ = C.malla(h, lo, hi, L); F = np.concatenate([Q[:, (0, 1, 2)], Q[:, (0, 2, 3)]]); nt = tris
        if sim: V, F, _ = cortar(V, F, lambda P: P[:, 0], np.zeros(len(F), np.int64)); F = F[V[F].mean(1)[:, 0] > 0]; V, F = usados(V, F); nt = tris / 2   # media cabeza: despues se refleja
        V, F = _decimar(V, F, m, nt, peso, fp)
        if sim:
            E = np.sort(np.concatenate([F[:, (0, 1)], F[:, (1, 2)], F[:, (2, 0)]]), 1); E, k = np.unique(E, axis=0, return_counts=True); bo = np.unique(E[k == 1]); bo = bo[V[bo, 0] < .004]; V[bo, 0] = 0; n = len(V); W = V * (-1, 1, 1); ix = np.arange(n) + n; ix[bo] = bo; V, F = usados(np.concatenate([V, W]), np.concatenate([F, ix[F][:, ::-1]]))
        V = C.pegar(V, 2, .5 * h) if pega else V
        if f: np.savez(f, V=V, F=F)
    def terminar(V, F, margen=None):
        mats, mi = [m], np.zeros(len(F), np.int64)
        for fn, mm in pinta:
            if mm not in mats: mats.append(mm)
            fs = list(fn) if isinstance(fn, (list, tuple)) else [fn]
            for i, g in enumerate(fs): V, F, mi = cortar(V, F, g, mi, fs[:i] + fs[i + 1:])
            c = V[F].mean(1); mi = np.where(np.min([g(c) for g in fs], axis=0) > 0, mats.index(mm), mi)
        e = en or max(6e-4, .22 * float(np.median(np.linalg.norm(V[F[:, 1]] - V[F[:, 0]], axis=1)))); N = C.normal(V, e); T = uv(V, F, N) if uv else None; return rapido(nombre, V if margen is None else V - N * _meter(C, V, F, N, margen)[:, None], F, mats, mi, T, N)
    def liviana(r, margen):
        g = os.path.join(CACHE, f"{cl}_{r}.npz") if CACHE else None
        if g and os.path.exists(g): z = np.load(g); v, t = z["V"], z["F"]
        else:
            v, t = _decimar(V, F, m, max(24, r * len(F)), peso, fp)
            if g: np.savez(g, V=v, F=t)
        return terminar(v, t, margen)
    return con_receta(terminar(V, F), C, liviana)

# ---------------------------------------------------------------- UV en metros
def uv_cil(r, c=(0, 0, 0), eje=(0, 0, 1), costura=(0, -1, 0), giro=0.0, esc=1.0):
    """Alrededor de un eje: u = angulo por radio medio, v = altura. La costura queda del lado 'costura'."""
    R = hacia(eje, -np.asarray(costura, float))
    def f(V, F, N):
        P = (V - np.asarray(c)) @ R; a = np.arctan2(P[:, 1], P[:, 0])[F]; b = P[F].mean(1); m = np.arctan2(b[:, 1], b[:, 0])[:, None]; a = m + (a - m + math.pi) % TAU - math.pi; u = np.stack([a * r, P[:, 2][F]], -1) * esc; k, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); return u @ np.array([[k, s], [-s, k]])
    return f
def uv_caja(esc=1.0, giro=0.0):
    def f(V, F, N):
        T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.abs(n).argmax(1); O = np.empty((len(F), 3, 2))
        for k, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))): q = a == k; s = np.sign(n[q, k]); s = -s if k == 1 else s; O[q, :, 0] = T[q][:, :, i] * s[:, None]; O[q, :, 1] = T[q][:, :, j]
        k, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); return (O * esc) @ np.array([[k, s], [-s, k]])
    return f
def uv_mechas(c, eje=(0, 0, 1), r=.09, costura=(0, 1, 0), v=.55):
    """Para pelo: u corre desde la coronilla hacia abajo (a lo largo de la mecha), v alrededor."""
    R = hacia(eje, -np.asarray(costura, float))
    def f(V, F, N):
        P = (V - np.asarray(c)) @ R; a = np.arctan2(P[:, 1], P[:, 0])[F]; b = P[F].mean(1); m = np.arctan2(b[:, 1], b[:, 0])[:, None]; a = m + (a - m + math.pi) % TAU - math.pi; t = np.arctan2(np.hypot(P[:, 0], P[:, 1]), P[:, 2])[F]; return np.stack([t * r, a * r * v], -1)
    return f

# ---------------------------------------------------------------- cosas apoyadas sobre un campo
def con_receta(o, C, f): o.data["receta"] = len(RECETAS); RECETAS.append((C, f)); return o
def _hundir(o, C, alto, margen):
    """Version liviana de algo apoyado a 'alto' sobre el campo: queda por dentro de la original."""
    me = o.data; V = _l(me.vertices, "co", len(me.vertices) * 3, np.float32).reshape(-1, 3).astype(float); me.calc_loop_triangles(); F = _l(me.loop_triangles, "vertices", len(me.loop_triangles) * 3, np.int32).reshape(-1, 3); N = C.normal(V, .003); me.vertices.foreach_set("co", (V - N * _meter(lambda P: C(P) - alto, V, F, N, margen)[:, None]).astype(np.float32).reshape(-1)); me.update(); return o
def _tira(S, m, cerrada, nombre="t", suave=40, u0=0.0):
    """Barrido de secciones (n, k, 3) abiertas."""
    S = np.asarray(S, float); n, k = S.shape[:2]; I = np.arange(n if cerrada else n - 1)[:, None]; J = np.arange(k - 1)[None]; g = lambda i, j: (i % n) * k + j; F = np.stack([g(I, J), g(I, J + 1), g(I + 1, J + 1), g(I + 1, J)], -1).reshape(-1, 4)
    c = S.mean(1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([c, c[:1]]), axis=0), axis=1))]) + u0; w = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(S[n // 2], axis=0), axis=1))]); i, j = np.broadcast_arrays(I, J); i, j = i.reshape(-1), j.reshape(-1); uv = np.stack([np.stack([L[i], w[j]], -1), np.stack([L[i], w[j + 1]], -1), np.stack([L[i + 1], w[j + 1]], -1), np.stack([L[i + 1], w[j]], -1)], 1); return rapido(nombre, S.reshape(-1, 3), F, m, None, uv, None, suave)
def remuestrear(P, paso, cerrada=False):
    P = np.asarray(P, float); P = np.concatenate([P, P[:1]]) if cerrada else P; d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(2, int(math.ceil(d[-1] / paso)) + 1); t = np.linspace(0, d[-1], n); Q = np.stack([np.interp(t, d, P[:, k]) for k in range(3)], 1); return Q[:-1] if cerrada else Q
def cinta(C, P, ancho, alto, m, cerrada=False, paso=.014, bisel=.25, hunde=.002, puntas=True, suave=35, n=None):
    """Cinta o costura de ancho x alto metros que sigue la linea P pegada a la superficie del campo."""
    P0, w0 = np.asarray(P, float), ancho
    def armar(paso, margen=None):
        P = C.pegar(remuestrear(P0, paso, cerrada), 5); k = len(P); T = _u(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if cerrada else _u(np.gradient(P, axis=0)); N = C.normal(P, .002) if n is None else np.broadcast_to(np.asarray(n, float), P.shape); B_ = _u(np.cross(N, T)); W = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, np.size(w0)), np.atleast_1d(np.asarray(w0, float))); S = []
        for x, y in ((-.5, -hunde), (-.5 + bisel * .5, alto), (.5 - bisel * .5, alto), (.5, -hunde)):
            q = C.pegar(P + B_ * (x * W)[:, None], 3, .01); S.append(q + C.normal(q, .002) * y)
        S = np.stack(S, 1)
        if puntas and not cerrada: S = np.concatenate([(S[:1] - N[:1, None] * (alto + hunde * 2)), S, (S[-1:] - N[-1:, None] * (alto + hunde * 2))])
        o = _tira(S[:, ::-1], m, cerrada, "cinta", suave); return o if margen is None else _hundir(o, C, alto, margen)
    return con_receta(armar(paso), C, lambda r, a: armar(paso / r ** .33, a))
def _marco_sup(C, c, n, arriba):
    n = _u(n); p = C.rayo([np.asarray(c, float) + n * .12], [-n])[0]; y = np.asarray(arriba, float); y = _u(y - n * (y @ n)); return p, np.cross(y, n), y, n
def parche(C, c, n, arriba, ancho, alto, m, grosor=.002, nu=6, nv=6, deforma=None, hunde=.002, suave=35, uvo=0.0):
    """Pano apoyado sobre el campo, centrado en c y mirando a n. deforma(u, v) -> (x, y) en metros cambia el contorno."""
    def armar(nu, nv, margen=None, n=n):
        p, x, y, n = _marco_sup(C, c, n, arriba); U = np.linspace(0, 1, nu + 1); W = np.linspace(0, 1, nv + 1); G = np.array([[deforma(u, v) if deforma else ((u - .5) * ancho, (v - .5) * alto) for u in U] for v in W]); Q = p + G[..., :1] * x + G[..., 1:] * y; S = C.rayo(Q.reshape(-1, 3) + n * .08, -n); lejos = (Q.reshape(-1, 3) + n * .08 - S) @ n > .08 + .55 * max(ancho, alto); S[lejos] = C.pegar(Q.reshape(-1, 3)[lejos] - n * .3 * ancho, 10) if lejos.any() else S[lejos]; Ns = C.normal(S, .003); S = (S + Ns * grosor).reshape(nv + 1, nu + 1, 3); Ns = Ns.reshape(nv + 1, nu + 1, 3)
        A = np.concatenate([S[:1], S, S[-1:]]); B_ = np.concatenate([Ns[:1], Ns, Ns[-1:]]); A = np.concatenate([A[:, :1], A, A[:, -1:]], 1); B_ = np.concatenate([B_[:, :1], B_, B_[:, -1:]], 1); H = np.zeros(A.shape[:2]); H[0] = H[-1] = 1; H[:, 0] = H[:, -1] = 1; A = A - B_ * (H * (grosor + hunde))[..., None]; b, a = A.shape[:2]; I, J = np.meshgrid(np.arange(b - 1), np.arange(a - 1), indexing="ij"); g = lambda i, j: i * a + j; F = np.stack([g(I, J), g(I, J + 1), g(I + 1, J + 1), g(I + 1, J)], -1).reshape(-1, 4); E = (A - p); UV = np.stack([E @ x, E @ y], -1).reshape(-1, 2) + uvo; o = rapido("parche", A.reshape(-1, 3), F, m, None, UV[F], None, suave); return o if margen is None else _hundir(o, C, grosor, margen)
    return con_receta(armar(nu, nv), C, lambda r, a: armar(max(2, round(nu * r ** .33)), max(1, round(nv * r ** .33)), a))
def calco_en(C, nombre, c, n, arriba, alto, giro=0.0, sep=.0012, nu=None, nv=None):
    """Calcomania apoyada sobre el campo."""
    p, x, y, n = _marco_sup(C, c, n, arriba); w = alto * B._calco_uv(nombre)[4]; k, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); nu = nu or max(2, math.ceil(w / .02)); nv = nv or max(2, math.ceil(alto / .02)); G = np.array([[((i / nu - .5) * w, (j / nv - .5) * alto) for i in range(nu + 1)] for j in range(nv + 1)]).reshape(-1, 2); X = p + (G[:, :1] * k - G[:, 1:] * s) * x + (G[:, :1] * s + G[:, 1:] * k) * y; S = C.rayo(X + n * .08, -n); S = S + C.normal(S, .003) * sep; return B._calco_malla(nombre, nu, nv, lambda a, b: Vector(S[round(b * nv) * (nu + 1) + round(a * nu)]))
def rehacer(o, f):
    """Anota en la receta de una forma un cambio hecho despues de extraerla."""
    k = o.data.get("receta")
    if k is not None: C, g = RECETAS[k]; o.data["receta"] = len(RECETAS); RECETAS.append((C, lambda r, a: f(g(r, a))))
    return o
def girar(o, M):
    for q in (o if isinstance(o, (list, tuple)) else [o]): assert q.data.get("receta") is None, "girar una forma: modelarla en su lugar"; q.data.transform(Matrix(np.asarray(M).tolist()) if not isinstance(M, Matrix) else M); q.data.update()
    return o
def en_marco(p, z=(0, 0, 1), x=None):
    """Matriz 4x4 con origen p y +Z local hacia z."""
    M = np.eye(4); M[:3, :3] = hacia(z, x); M[:3, 3] = p; return Matrix(M.tolist())

# ================================================================ esqueleto y poses ================================================================
HUESOS = [("", -1), ("torso", 0), ("cabeza", 1), ("brazo_i", 1), ("brazo_d", 1), ("antebrazo_i", 3), ("antebrazo_d", 4), ("mano_i", 5), ("mano_d", 6), ("muslo_i", 0), ("muslo_d", 0), ("pierna_i", 9), ("pierna_d", 10), ("pie_i", 11), ("pie_d", 12)]
LADOS = (("i", -1), ("d", 1))
def plano(L):
    r = []
    for o in (L if isinstance(L, (list, tuple)) else [L]):
        if isinstance(o, (list, tuple)): r += plano(o)
        elif o is not None: r.append(o)
    return r
NIVELES = ((.50, .60, .0007, .006), (.25, .42, .0020, .014), (.12, .28, .0050, .030))   # por nivel: proporcion de las formas, proporcion del resto, cuanto se hunde, tamano minimo de lo suelto
def _niveles(objs):
    """Mallas livianas de una pieza: las formas se rehacen desde su campo (los cortes de color quedan limpios) y lo demas se decima; todo un poco hundido."""
    es_calco = lambda o: any(m and m.name.startswith("calco") for m in o.data.materials); caras = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons); fo = [o for o in objs if o.data.get("receta") is not None]; otros = [o for o in objs if o.data.get("receta") is None]
    if sum(caras(o) for o in objs if not es_calco(o)) < 260: return []
    C = RECETAS[max(fo, key=caras).data["receta"]][0] if fo else None; R = []
    for k, (rf, rr, a, chico) in enumerate(NIVELES):
        L = [RECETAS[o.data["receta"]][1](rf, a) for o in fo]; q = [copia(o) for o in otros if not es_calco(o) and max(o.dimensions) > chico]; Z = [copia(o) for o in otros if es_calco(o)] if k == 0 else []
        if q:
            q = unir(q); n = caras(q)
            if n > 60: d = q.modifiers.new("d", "DECIMATE"); d.ratio = rr; d.use_collapse_triangulate = True; aplicar(q)
            L.append(q)
        for o in (L[len(fo):] + Z if C else []):   # lo apoyado baja junto con la forma sobre la que esta
            me = o.data; V = _l(me.vertices, "co", len(me.vertices) * 3, np.float32).reshape(-1, 3).astype(float); me.vertices.foreach_set("co", (V - C.normal(V, .002) * a).astype(np.float32).reshape(-1)); me.update()
        c = unir(L + Z, "lod")
        if "receta" in c.data: del c.data["receta"]
        R.append(c)
    return R
def hornear(piezas, muestras=48):
    """Oclusion de cada pieza una sola vez, y los niveles livianos la copian del punto mas cercano."""
    from scipy.spatial import cKDTree
    def esquinas(o): me = o.data; n = len(me.loops); v = _l(me.loops, "vertex_index", n, np.int32); return np.concatenate([_l(me.vertices, "co", len(me.vertices) * 3, np.float32).reshape(-1, 3)[v], _l(me.corner_normals, "vector", n * 3, np.float32).reshape(-1, 3) * .012], 1)
    for p in piezas:
        if p.ao <= 0: continue
        p.o.data.validate(clean_customdata=False); a = B.hornear_ao(p.o, p.ao, muestras); p.ao = 0
        if p.lod_obj:
            K = cKDTree(esquinas(p.o))
            for c in p.lod_obj: d, i = K.query(esquinas(c), k=4); w = 1 / (d + 1e-4); q = (a[i] * w).sum(1) / w.sum(1); me = c.data; z = me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); z.data.foreach_set("color", np.repeat(q[:, None], 4, 1).astype(np.float32).reshape(-1))
class Persona:
    """Objetos por hueso y posicion de cada articulacion respecto de la de su padre."""
    def __init__(s, nombre, E, extra=None): s.n = nombre; s.E = E; s.o = {h: [] for h, _ in HUESOS}; s.o["visor"] = []; s.x = extra or {}
    def poner(s, hueso, *o): s.o[hueso] += plano(list(o)); return s
    def piezas(s, livianas=True):
        r = []; s.t = {}
        for i, (h, _) in enumerate(HUESOS):
            en = [(k, tuple(s.E[k])) for k, p in HUESOS if p == i] + [(k, tuple(v)) for k, v in s.x.get(h, {}).items()]; L = _niveles(s.o[h]) if livianas else []; p = Pieza(s.n + ("__" + h if h else ""), s.o[h], en, lods=(), ao=s.x.get("ao", .10), lod_obj=L); s.t[h] = p; r.append(p)
        if s.o["visor"]: p = Pieza(s.n + "__cabeza__visor", s.o["visor"], [], lods=(.5, .22, .1), ao=0); s.t["visor"] = p; r.append(p)
        return r
def _rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def _ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def _rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def pose(**k): p = dict(lean=0, side=0, twist=0, headYaw=0, headPitch=0, hip=(0, 0), hipAb=(0, 0), knee=(0, 0), ankle=(0, 0), arm=(0, 0), armAb=(.09, .09), elbow=(.18, .18), wrist=(0, 0), rise=None); p.update(k); return p
def pose_parado(): return pose(lean=.02, arm=(.03, .03), elbow=(.2, .2), hipAb=(.045, .045), knee=(.03, .03))
def pose_paso(ph, v, g=9.8, traje=False):
    """Igual que poseWalk de person.cpp."""
    sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a)))); run = sm(1.9, 3.4, v); a = min(.78, max(0, .20 + .17 * v)) * (.8 if traje else 1); lope = sm(.8, 1.8, v) if g < 5 else 0; q0 = pose(lean=.03 + .05 * min(v, 5) + (.05 if traje else 0) + .1 * lope, twist=.09 * min(v, 2.5) / 2 * math.sin(ph * TAU), side=.025 * math.cos(ph * TAU)); L = {k: [] for k in ("hip", "knee", "ankle", "arm", "elbow", "armAb", "hipAb")}
    for i in range(2):
        q = ph * TAU + (math.pi if i else 0); s, c = math.sin(q), math.cos(q); sw = max(0, c); hip = a * s + .08 + .12 * run; knee = .10 + (.55 + .75 * run) * sw * sw * min(1, v) + .28 * run + .12 * lope; so = hip - knee; qa = q + math.pi
        for k, x in (("hip", hip), ("knee", knee), ("ankle", -so * (1 - .55 * max(0, -s) * min(1, v)) + .10 * max(0, s) * (1 - run)), ("arm", (.55 * a + .25 * run) * math.sin(qa) * (.6 if traje else 1) + .04 + .25 * lope), ("elbow", .25 + 1.15 * run + .12 * max(0, math.sin(qa)) + (.3 if traje else 0) + .4 * lope), ("armAb", .10 + (.14 if traje else 0) + .08 * run), ("hipAb", .06 if traje else .03)): L[k].append(x)
    q0.update(L); q0["headPitch"] = q0["lean"] * .7; return q0
def pose_flotando(t=0): w = [math.sin(t * .55 + i * 1.7) for i in range(2)]; f = lambda a, b: [a + b * x for x in w]; return pose(lean=.1, headPitch=.04, hip=f(.42, .05), knee=f(.72, .06), ankle=(-.35, -.35), hipAb=(.1, .1), arm=f(.62, .05), armAb=f(.30, .04), elbow=f(1.05, .06), wrist=(.1, .1), rise=0)
def pose_sentado(): return pose(lean=-.12, hip=(1.45, 1.45), knee=(1.35, 1.35), hipAb=(.08, .08), arm=(.55, .55), elbow=(.95, .95), armAb=(.14, .14), rise=0)
def pose_extrema(): return pose(lean=.2, headYaw=.8, headPitch=-.3, hip=(1.4, 1.4), knee=(1.57, 1.57), hipAb=(.05, .05), arm=(1.4, .3), elbow=(.1, 1.57), armAb=(.1, .8), rise=0)
def armar_pose(per, s):
    """Matrices 4x4 de las 15 mallas (y del visor) segun drawPerson."""
    P, Q = [np.zeros(3)], [_rz(s["twist"] * .5) @ _ry(s["side"])]
    for i, (h, pa) in enumerate(HUESOS):
        if i == 0: continue
        k = 1 if h.endswith("_d") else 0; o = -1 if k else 1
        if h == "torso": j = _rz(-s["twist"]) @ _ry(-s["side"] * 1.5) @ _rx(-s["lean"])
        elif h == "cabeza": j = _rz(s["twist"] * .5 - s["headYaw"]) @ _rx(s["headPitch"])
        elif h.startswith("brazo"): j = _rx(s["arm"][k]) @ _ry(o * s["armAb"][k])
        elif h.startswith("antebrazo"): j = _rx(s["elbow"][k])
        elif h.startswith("mano"): j = _rx(s["wrist"][k])
        elif h.startswith("muslo"): j = _rx(s["hip"][k]) @ _ry(o * s["hipAb"][k])
        elif h.startswith("pierna"): j = _rx(-s["knee"][k])
        else: j = _ry(-o * s["hipAb"][k]) @ _rx(s["ankle"][k])
        P.append(P[pa] + Q[pa] @ np.asarray(per.E[h], float)); Q.append(Q[pa] @ j)
    up = s["rise"]
    if up is None:
        up = -1e9
        for i in (13, 14):
            co = np.array([v.co[:] for v in per.t[HUESOS[i][0]].o.data.vertices]); lo, hi = co.min(0), co.max(0)
            for x in (lo[0], hi[0]):
                for y in (lo[1], hi[1]): up = max(up, -(P[i] + Q[i] @ np.array((x, y, lo[2])))[2])
    R = {}
    for i, (h, _) in enumerate(HUESOS): M = np.eye(4); M[:3, :3] = Q[i]; M[:3, 3] = P[i] + (0, 0, up); R[h] = M
    R["visor"] = R["cabeza"]; return R

# ================================================================ manos ================================================================
# Marco de la mano: muneca en el origen, dedos hacia -Z, pulgar hacia +Y, palma hacia el cuerpo (-X en la derecha). s = +1 derecha, -1 izquierda.
FALANGES = ((.0300, -.0915, (.0430, .0255, .0215), .0091, (10, 20, 12), 4.5), (.0098, -.0965, (.0470, .0295, .0235), .0094, (13, 23, 14), .5), (-.0108, -.0925, (.0435, .0275, .0235), .0088, (16, 26, 15), -3.5), (-.0300, -.0835, (.0335, .0205, .0205), .0077, (20, 28, 16), -8.0))
PULGAR = (((-.004, .020, -.026), .0135), ((-.014, .043, -.060), .0118), ((-.021, .053, -.091), .0102), ((-.027, .0565, -.117), .0083))
def dedos(s, e=1.0, g=1.0, abre=1.0, cierra=1.0, idx=None):
    """Lineas de los cinco dedos: [(puntos (4, 3), radios)] en metros."""
    R = []
    for i, (y, z, L, r, fl, ab) in enumerate(FALANGES):
        p = np.array((0., y * (1 + .10 * (abre - 1)), z)); P = [p]; a = 0; b = math.radians(ab * abre); c = (cierra if not hasattr(cierra, "__len__") else cierra[i])
        for l, q in zip(L, fl): a += math.radians(q * c); p = p + np.array((-math.sin(a) * math.cos(b), math.sin(b), -math.cos(a) * math.cos(b))) * l; P.append(p)
        R.append((np.array(P), np.array((r * 1.04, r, r * .93, r * .80)) * g))
    R.append((np.array([p for p, _ in PULGAR]), np.array([r for _, r in PULGAR]) * g)); return [(P * (s * e, e, e), r * e) for P, r in R]
def mano_campo(s, e=1.0, g=1.0, abre=1.0, cierra=1.0, muneca=(.0205, .0285), k=.007):
    """Campo de una mano desnuda o enguantada: palma, tenar, nudillos y cinco dedos."""
    C = Campo(); m = lambda x, y, z: (x * s * e, y * e, z * e); a, b = muneca; gp = 1 + (g - 1) * .55
    C.loft([(z * e, x * e * gp, y * e * gp, yy * e * gp, 0, 0, n) for z, x, y, yy, n in ((-.103, .0085, .036, .036, 2.6), (-.092, .0118, .0395, .0400, 2.6), (-.070, .0148, .0395, .0405, 2.5), (-.045, .0162, .0350, .0365, 2.4), (-.022, .0176, .0295, .0300, 2.2), (0, a, b, b, 2), (.03, a * .98, b * .98, b * .98, 2))])
    C.elip(m(-.0095, .0235, -.047), (.0155 * e * gp, .0190 * e * gp, .031 * e), k=.012 * e); C.elip(m(-.0085, -.024, -.046), (.0135 * e * gp, .0150 * e * gp, .034 * e), k=.012 * e); C.elip(m(-.026, .002, -.066), (.014 * e, .017 * e, .026 * e), "-", .012 * e)
    C.abrir()
    for i, (P, r) in enumerate(dedos(s, e, g, abre, cierra)):
        C.cadena(P, r, "+", 0.0, .003 * e)
        if i < 4:
            for j in (1, 2): d = _u(P[j] - P[j - 1]); C.esfera(P[j] + np.array((s, 0, 0)) * r[j] * .22, r[j] * 1.03, k=.004 * e)
    C.cerrar("+", k * e)
    for y, z, _, r, _, _ in FALANGES: C.esfera(m(.0045, y, z + .002), r * 1.05 * e * gp, k=.010 * e)
    return C
def mano_puntas(s, e=1.0, g=1.0, abre=1.0, cierra=1.0): return np.array([P[-1] for P, _ in dedos(s, e, g, abre, cierra)])

# ================================================================ cabezas ================================================================
# Marco de la cabeza (en milimetros de una cabeza adulta de 225 mm): origen entre los conductos de las orejas a la altura de los ojos;
# coronilla z = +114, base de la nariz -48, boca -67, menton -112, entrecejo y = +90, nuca -104. O_CAB: ese origen respecto de la base del cuello.
O_CAB = np.array((0, .030, .163))
def rasgos(**k):
    d = dict(e=1.0, ancho=1.0, mand=1.0, menton=1.0, nariz=1.0, nariz_a=1.0, puente=1.0, labio=.86, boca=1.06, ceja=1.0, mejilla=1.0, pomulo=1.0, ojo=1.06, edad=0.0, cuello=1.0, nuez=0.0, sonrisa=1.0, oreja=1.0, abierto=1.0, cz=1.0, cejas_z=0.0, cejas_g=1.0, tilt=5.0, o=O_CAB); d.update(k); return d
class _Mm:
    """Convierte medidas de cabeza (mm) a metros del marco del cuello."""
    def __init__(s, r): s.e = r["e"] * .001; s.o = np.asarray(r["o"], float); s.cz = r["cz"]
    def p(s, x, y, z): return s.o + s.e * np.array((x, y, z * s.cz if z < 0 else z))
    def r(s, *v): return tuple(q * s.e for q in v) if len(v) > 1 else v[0] * s.e
def cabeza_campo(R, orejas=True, cuello=True):
    """Campo de la piel de una cabeza con cuello; devuelve (campo, campo de los labios)."""
    m = _Mm(R); p, r = m.p, m.r; C = Campo(); A, J, N, NA = R["ancho"], R["mand"], R["nariz"], R["nariz_a"]; both = (-1, 1)
    C.elip(p(0, -8, 38), r(74, 96, 76)); C.elip(p(0, 36, 37), r(61, 51, 47), k=r(24)); C.elip(p(0, -42, 8), r(60, 57, 52), k=r(22))
    if cuello:
        g = R["cuello"]; C.loft([(z * m.e, a * g * m.e, f * g * m.e, b * g * m.e, 0, y * m.e) for z, a, f, b, y in ((-215, 40, 38, 40, -44), (-198, 57, 52, 50, -41), (-165, 57, 52, 55, -35), (-130, 54, 50, 55, -26), (-95, 54, 47, 57, -18), (-60, 54, 42, 62, -14), (-20, 52, 40, 64, -14), (10, 46, 36, 56, -14))], c=m.o, k=r(16))
        gg = min(1, g); mu = max(.35, min(1, 1.6 * g - .6))   # el musculo del cuello se nota menos en cuellos finos
        for s in both: C.cono(p((29.7 + 24.3 * g) * s, -20, -46), p(13 * s, 14 * g - 6, -186), *r(10 * mu, 8 * mu), k=r(14 + 10 * (1 - mu))); C.cono(p(18 * gg * s, -66 + 42 * (1 - gg), -56), p(44 * gg * s, -60 + 42 * (1 - gg), -185), *r(14 * g, 20 * g), k=r(30))
        if R["nuez"]: C.elip(p(0, 19 * g, -128), r(8, 9 * R["nuez"], 13), k=r(9))
    # cara
    C.elip(p(0, 35, -28), r(55 * A, 50, 60), k=r(20))
    for s in both:
        C.elip(p(44 * A * s, 48, -26), r(20 * A, 25 * R["pomulo"], 16), k=r(20)); C.cono(p(54 * A * s, 32, -22), p(58 * s, -4, -16), *r(9.5, 10), k=r(24))
        C.cono(p(47 * J * s, 5, -55), p(30 * J * s, 45, -86), *r(15, 13.5), k=r(22)); C.cono(p(30 * J * s, 45, -86), p(9 * J * s, 72, -97), *r(13.5, 13), k=r(18)); C.cono(p(54 * J * s, -2, -20), p(48 * J * s, 5, -55), *r(13, 14), k=r(22)); C.elip(p(47 * J * s, 22, -44), r(16, 26, 26), k=r(20))
        C.elip(p(34 * A * s, 56, -48), r(23 * R["mejilla"], 21 * R["mejilla"], 26), k=r(20))
    C.elip(p(0, 76, -97), r(20 * J, 14 * R["menton"], 15 * R["menton"]), k=r(20)); C.elip(p(0, 32, -78), r(40 * J, 44, 24), k=r(18)); C.elip(p(0, 70, -64), r(27, 22.5, 27), k=r(16))
    for s in both: C.cadena([p(7 * s, 83, 13), p(22 * s, 85.5, 19), p(39 * s, 77.5, 19.5), p(52 * s, 62, 11)], r(7 * R["ceja"], 7 * R["ceja"], 6.5 * R["ceja"], 6), k=r(14), kk=r(5))
    k = R["ojo"]
    for s in both: C.elip(p(31 * s, 97, -2), r(18.5 * k, 17, 13 * k), "-", r(15))
    # nariz
    C.cadena([p(0, 82 + (R["puente"] - 1) * 8, 7), p(0, 87.5 + (R["puente"] - 1) * 9, -10), p(0, 99 + (N - 1) * 14, -33)], r(7.2, 7.4, 8.4 * NA), k=r(12), kk=r(4)); C.elip(p(0, 105.5 + (N - 1) * 22, -39), r(8.8 * NA, 9.5, 7.8), k=r(6))
    for s in both: C.elip(p(10.6 * NA * s, 94.5 + (N - 1) * 10, -43.2), r(5.8 * NA, 10.0, 6.4), k=r(7))
    C.cono(p(0, 106 + (N - 1) * 20, -45.5), p(0, 94, -49), *r(3.3, 4), k=r(5))
    for s in both: C.elip(p(6.0 * NA * s, 101.5 + (N - 1) * 14, -50.3), r(3.0 * NA, 5.4, 3.6), "-", r(1.5), rot=(12, 0, -14 * s)); C.cadena([p(17.2 * NA * s, 91, -39), p(18.2 * NA * s, 88, -45), p(15.0 * NA * s, 90, -50)], r(1.2), "-", r(4), r(1))
    # boca
    L = R["labio"]; b = R["boca"]; q = 1.8 * R["sonrisa"]; Lb = Campo()
    sup = [(-23 * b, 79.5, -68.0 + q, 1.5), (-13 * b, 88.6, -65.3 + q * .3, 3.3 * L), (-4.6, 92.4, -62.6, 4.3 * L), (0, 92.6, -63.8, 4.2 * L), (4.6, 92.4, -62.6, 4.3 * L), (13 * b, 88.6, -65.3 + q * .3, 3.3 * L), (23 * b, 79.5, -68.0 + q, 1.5)]
    inf = [(-21.5 * b, 79.8, -69.4 + q, 1.5), (-11 * b, 88.0, -72.2, 4.2 * L), (0, 90.6, -73.4, 5.3 * L), (11 * b, 88.0, -72.2, 4.2 * L), (21.5 * b, 79.8, -69.4 + q, 1.5)]
    for lab in (sup, inf): C.cadena([p(*w[:3]) for w in lab], r(*[w[3] for w in lab]), k=r(3.6), kk=r(3)); Lb.cadena([p(*w[:3]) for w in lab], r(*[w[3] for w in lab]), kk=r(3))
    C.cadena([p(x * b, y, z) for x, y, z in ((-24.5, 84.5, -67.6 + q), (-12, 93.5, -68.0), (0, 97.0, -68.2), (12, 93.5, -68.0), (24.5, 84.5, -67.6 + q))], r(.9, .8, .7, .8, .9), "-", r(1.6), r(.5))
    for s in both: C.esfera(p(26 * b * s, 82, -67.5 + q), r(1.8), "-", r(6))
    C.cono(p(0, 99.5, -51), p(0, 98.5, -59), *r(2.2, 2.6), "-", r(4.5)); C.cadena([p(-14, 88, -82), p(0, 93, -83.5), p(14, 88, -82)], r(3.0), "-", r(10), r(3))
    if R["edad"]:   # pliegues suaves: linea de la risa, bolsas de los ojos, comisuras y frente
        def pliegue(P, prof, g=2.4, k_=4.5): Q = C.pegar(remuestrear(np.array(P), r(7)), 6); C.cadena(Q + C.normal(Q, r(2)) * r(g + k_ * .25 - prof * R["edad"]), [r(g)] * len(Q), "-", r(k_), r(1))
        for s in both: pliegue([p(17 * s, 93, -40), p(25 * s, 85.5, -53), p(30 * s, 77, -66)], 2.0); pliegue([p(20 * s, 84.5, -14), p(31 * s, 83, -17), p(41 * s, 75, -14)], 1.2); pliegue([p(27 * s, 80, -76), p(28 * s, 76, -88)], 1.3)
        for z in (33, 43, 53): pliegue([p(-34, 80 - (z - 32) * .3, z - 1), p(0, 91 - (z - 32) * .32, z + 1.5), p(34, 80 - (z - 32) * .3, z - 1)], .8, 1.8, 3.5)
    # parpados sobre el globo del ojo
    for s in both:
        o = ojo_centro(R, s); C.esfera(o, r(13.3 * k), k=r(6.5)); C.cadena([p((31 - 11.5 * k) * s, 80.5, 4 * k), p((31 - 5 * k) * s, 83.4, 8.6 * k), p((31 + 3 * k) * s, 83.3, 9.8 * k), p((31 + 10 * k) * s, 79.4, 7.6 * k), p((31 + 14 * k) * s, 74.5, 3.0 * k)], r(.9), "-", r(2.6), r(.5))
        C.almendra(o + (0, m.e * 6, 0), *r(13.6 * k, 5.0 * k * R["abierto"], 4.5 * k * R["abierto"]), r(19), "-", r(.9), (0, -R["tilt"] * s, 0))
    if orejas:
        for s in both: oreja(C, R, s)
    return C, Lb
def labios_2d(R):
    """Contorno pintado de los labios, visto de frente."""
    m = _Mm(R); b = R["boca"]; L = R["labio"]; q = 1.8 * R["sonrisa"]; X = lambda P: np.abs(P[:, 0]) / m.e / b; Z = lambda P: (P[:, 2] - m.o[2]) / m.e / m.cz
    return [lambda P: np.interp(X(P), [0, 4.4, 13, 24.5], [-67.6 + 6.3 * L, -67.0 + 7.6 * L, -66.6 + 4.6 * L, -67.4 + q]) - Z(P), lambda P: Z(P) - np.interp(X(P), [0, 6, 13, 20, 24.5], [-69.0 - 9.6 * L, -69.0 - 9.0 * L, -69.2 - 6.6 * L, -68.6 - 2.8 * L + q * .6, -67.4 + q]), lambda P: P[:, 1] - m.p(0, 70, 0)[1]]
def ojo_centro(R, s): m = _Mm(R); return m.p(31 * s, 70.4, -.4)
def oreja(C, R, s):
    m = _Mm(R); g = R["oreja"]; o = m.p(65 * s, -4, -14); a = math.radians(19); t = math.radians(14)   # marco: u atras, v arriba, w afuera
    w = np.array((math.cos(a) * s, math.sin(a) * 1.0, 0)); u = np.array((math.sin(a) * s, -math.cos(a), 0)); v = np.array((0, 0, 1.)); u, v = u * math.cos(t) - v * math.sin(t) * -1 * 0 + v * 0, v; v = v * math.cos(t) + u * math.sin(t); u = np.cross(v, w) * (1 if np.dot(np.cross(v, w), u) > 0 else -1)
    q = lambda x, y, z: o + m.e * g * (u * x + v * y + w * z); r = lambda *x: tuple(i * m.e * g for i in x) if len(x) > 1 else x[0] * m.e * g; M = np.stack([u, v, w], 1)
    if np.linalg.det(M) < 0: M = np.stack([-u, v, w], 1)
    C.elip(q(6, 3, 3.5), r(16.5, 27.5, 4.2), k=r(5), rot=M @ _rot((0, -10 * (1 if np.dot(M[:, 0], u) > 0 else -1), 0)))
    C.cadena([q(*c[:3]) for c in ((1, 0, 4, 1.8), (-5.5, 7, 4.5, 2.2), (-8, 15, 5, 2.5), (-6, 23, 6, 2.7), (0, 28.5, 7, 2.8), (8, 29.5, 8, 2.8), (15, 25.5, 9, 2.8), (19, 17, 10, 2.8), (19.5, 5, 10.5, 2.6), (17, -7, 9.5, 2.5), (11.5, -17, 7, 2.7))], r(1.8, 2.2, 2.5, 2.7, 2.8, 2.8, 2.8, 2.8, 2.6, 2.5, 2.7), k=r(2.5), kk=r(2)); C.elip(q(3.5, -23, 5), r(8, 8.5, 4), k=r(5), rot=M)
    C.elip(q(2.5, -1, 11), r(7.5, 10.5, 7.5), "-", r(3), rot=M); C.elip(q(3, 20, 11), r(5, 5, 5), "-", r(3), rot=M)
    C.cadena([q(5, 21, 7.5), q(11, 11, 9.5), q(11.5, -1, 9.5), q(6, -12, 7.5)], r(1.8, 2.2, 2.4, 2.4), k=r(3), kk=r(2)); C.elip(q(-7, -3, 5.5), r(3, 4.2, 3.2), k=r(3), rot=M)
def ojos(R, iris="iris_marron", pestana=1.0, mira=(0, 0)):
    """Globos con iris y pupila, y linea de pestanas."""
    O = []; m = _Mm(R); k = R["ojo"]; q = m.e * 12.2 * k
    for s in (-1, 1):
        c = ojo_centro(R, s); A = [0, 6, 12.5, 13.5, 25, 27, 29.5, 45, 62, 84]; P = [(q * math.sin(math.radians(a)) * 1.0, q * math.cos(math.radians(a)) + (q * .045 if a < 25 else q * .02 if a < 28 else 0)) for a in A][::-1]
        o = torno("ojo", P, ["ojo", "ojo", "ojo", "pelo_negro", iris, iris, "plastico_negro", "plastico_negro", "plastico_negro"], 18, suave=80); O.append(girar(o, en_marco(c, _u((mira[0] - .015 * s, 1, mira[1])))))
        if pestana:   # borde oscuro del parpado de arriba
            t = math.radians(R["tilt"]) * s; w, h = 13.6 * k, 5.0 * k * R["abierto"]; S = []
            for i in range(11):
                x = (-1 + 2 * i / 10) * w * .97; z = h * (1 - (x / w) ** 2); X, Z = x * math.cos(t) - z * math.sin(t) * -1 * 0 - 0, z + x * math.sin(t); X = x; d = np.array((X, 0, Z)) * m.e; y = math.sqrt(max(1e-9, (13.25 * k * m.e) ** 2 - d[0] ** 2 - d[2] ** 2)); n = _u(np.array((d[0], y, d[2]))); a = c + d + (0, y, 0); l = (1.0 + .9 * pestana * (.4 + .6 * (i / 10 if s > 0 else 1 - i / 10))) * m.e; S.append([a - n * .0012 + (0, 0, -.0004), a + n * l * .9 + (0, 0, -.0004), a + n * l + (0, 0, l * .55), a + n * .0001 + (0, 0, .0011)])
            S = np.array(S); O.append(_tira(np.concatenate([S, S[:, :1]], 1), "pelo_negro", False, "pestana", 60))
            if np.cross(S[1, 1] - S[0, 1], S[0, 2] - S[0, 1]) @ np.array((0, 1, 0)) > 0: O[-1].data.flip_normals()
    return O
def cejas(C, R, mt="pelo_castano", tris=150):
    """Cejas: tira fina apoyada en la piel, mas alta al medio y afinada en las puntas."""
    m = _Mm(R); p, r = m.p, m.r; O = []; g = R["cejas_g"]; dz = R["cejas_z"]
    for s in (-1, 1):
        L = remuestrear(np.array([p(10 * s, 95, 15 + dz), p(17 * s, 95, 17.5 + dz), p(27 * s, 92, 19.8 + dz), p(38 * s, 85, 20 + dz), p(47 * s, 74, 16.8 + dz), p(53 * s, 64, 12 + dz)]), r(4.2)); n = len(L); t = np.linspace(0, 1, n); w = r(7.4 * g) * np.interp(t, [0, .08, .3, .6, .85, 1], [.55, .86, 1, .78, .42, .06]); L = C.pegar(L, 6); T = _u(np.gradient(L, axis=0)); N = C.normal(L, .002); W = _u(np.cross(N, T)); W = W * np.sign(W[:, 2:]); S = []
        for j, (x, y) in enumerate(((-.5, -.5), (-.36, .75), (0, 1.25), (.36, .75), (.5, -.5))): q = C.pegar(L + W * (x * w)[:, None], 3, .01); S.append(q + C.normal(q, .002) * r(y)); S[-1] = S[-1] + W * (r(.45) * np.where(np.arange(n) % 2, 1, -1) * (1 if abs(x) > .3 else 0))[:, None]
        S = np.stack(S, 1); S = np.concatenate([S[:1] * .0 + (S[:1, 2:3] - N[:1, None] * r(1.8)), S, S[-1:] * 0 + (S[-1:, 2:3] - N[-1:, None] * r(1.8))]); O.append(_tira(S if s > 0 else S[:, ::-1], mt, False, "ceja", 70))
    return O
def piel_cabeza(R, piel="piel", labio="labios", tris=5000, fuera=None, C=None, Lb=None, h=.0017):
    """Malla de la cabeza. fuera: campo que tapa (pelo, gorra): lo que queda bien adentro se borra."""
    if C is None: C, Lb = cabeza_campo(R)
    m = _Mm(R); ce = m.p(0, 80, -25); f = lambda P: np.exp(-(np.linalg.norm((P - ce) / (m.e * np.array((52, 48, 62))), axis=1) ** 2) * .9); orj = lambda P: np.exp(-(np.minimum(np.linalg.norm(P - m.p(70, -6, -10), axis=1), np.linalg.norm(P - m.p(-70, -6, -10), axis=1)) / m.r(34)) ** 2 * .9) * .8
    o = forma(C, h, tris, piel, uv_caja(), peso=lambda P: np.clip(.10 + .95 * np.maximum(f(P), orj(P)), 0, 1), pinta=[(labios_2d(R), labio)], en=.0009, nombre="cara", sim=True)
    if fuera is not None: podar(o, lambda P: -fuera(P) - .004)
    return o
def podar(o, f):
    """Borra las caras con todos sus vertices donde f > 0 (quedan tapadas por otra cosa)."""
    me = o.data; V = _l(me.vertices, "co", len(me.vertices) * 3, np.float32).reshape(-1, 3).astype(float); d = f(V) > 0; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[q for q in bm.faces if all(d[v.index] for v in q.verts)], context="FACES"); bm.to_mesh(me); bm.free(); me.update(); return rehacer(o, lambda q: podar(q, f))

# ================================================================ pelo, gorras y anteojos ================================================================
C_CRA = (0, -8, 38)   # centro del craneo
def craneo(R, e=0.0):
    """Solo el craneo (sin cara), engordado e milimetros: base de pelo, gorras y cascos."""
    m = _Mm(R); p, r = m.p, m.r; K = Campo(); K.elip(p(*C_CRA), r(74 + e, 96 + e, 76 + e)); K.elip(p(0, 36, 37), r(61 + e, 51 + e, 47 + e), k=r(24)); K.elip(p(0, -42, 8), r(60 + e, 57 + e, 52 + e), k=r(22)); return K
def mechas(R, filas, vol=9, k=4.0, sem=1, base=None):
    """Campo de pelo hecho de mechas que bajan pegadas a la cabeza. filas: (azimut inicial, azimut final, desde, hasta, cantidad, grosor, cae, pega[, corre[, volumen[, desorden[, volumen en la punta]]]])
    con azimut 0 = frente, 90 = derecha, 180 = nuca y desde/hasta = angulo desde la coronilla (grados); cae: milimetros que cuelga despues; pega: cuanto se acerca
    la punta al cuello (negativo: se abre); corre: grados que se corre la punta alrededor de la cabeza."""
    m = _Mm(R); p, r = m.p, m.r; H = Campo(); H.mas(base) if base is not None else None; S = craneo(R, 0); rg = random.Random(sem); co = p(*C_CRA)
    for a0, a1, d0, d1, n, gr, cae, pega, *co_ in filas:
        for i in range(n):
            u = (i + .5) / n if n > 1 else .5; az = a0 + (a1 - a0) * u + rg.uniform(-.25, .25) * (a1 - a0) / n; g = gr * rg.uniform(.85, 1.15); de = co_[2] if len(co_) > 2 else 0; tr = (co_[0] if co_ else 0) + rg.uniform(-6, 6) * (2.5 if de else 1); L = cae * (rg.uniform(.45, 1.5) if de else rg.uniform(.82, 1.12)); vo = (co_[1] if len(co_) > 1 else vol) + (rg.uniform(-de, de) if de else 0); af = co_[3] if len(co_) > 3 else 1; T = np.linspace(d0, d1 + (rg.uniform(-2.2, 2.2) * de if de else 0), 5); P, G = [], []; f = lambda w: .55 + .9 * math.sin(math.pi * min(1, .25 + w * .55))
            for j, t in enumerate(T): w = j / 4 * (d1 - d0) / max(1, d1 - d0 + L); a = math.radians(az + tr * w * w); b = math.radians(t); d = np.array((math.sin(b) * math.sin(a), math.sin(b) * math.cos(a), math.cos(b))); q = S.salir([co], [d], .2)[0]; nn = S.normal([q])[0]; P.append(q + nn * m.e * (vo * (1 - (1 - af) * max(0, (w - .35) / .65) ** 1.3) - g * .75)); G.append(g * f(w))
            if L > 0:
                a = math.radians(az + tr); o = np.array((math.sin(a), math.cos(a), 0)); w0 = (d1 - d0) / max(1, d1 - d0 + L); B0 = P[-1]
                for w in (.34, .67, 1.0): P.append(B0 + m.e * (np.array((0, 0, -L * w)) - o * pega * w ** 1.4)); G.append(g * f(w0 + (1 - w0) * w))
            G[-1] = max(1.6, G[-1] * .32); H.cadena(P, [x * m.e for x in G], "+", m.e * k, m.e * 6)
    return H
def pelo_corto(R, v=1.0, fl=1.0, sem=11, nuca=1.0, lado=1):
    """Pelo corto con mechones peinados hacia un costado. v: volumen; fl: largo del flequillo."""
    m = _Mm(R); H = craneo(R, 3.0); H.elip(m.p(0, 116, -21), m.r(86, 71, 93), "-", m.r(4)); H.plano(m.p(0, -60, -30), (0, .35, -1), "-", m.r(4)); F = [(0, 360, 4, 50, 11, 12, 0, 0, 30 * lado, 11 * v, 3), (-54, 54, 12, 66 + 5.5 * fl, 15, 8, 1, 0, 26 * lado, 10.5 * v, 3, .85)]
    for s in (0, 1): g = (lambda a, b: (360 - b, 360 - a)) if s else (lambda a, b: (a, b)); F += [(*g(48, 70), 30, 84, 3, 8, 3 * fl, 1, -8 if s else 8, 8.5 * v, 1.6, .7), (*g(70, 112), 36, 99, 6, 8, 0, 0, 6 if s else -6, 8 * v, 1.4, .4), (*g(60, 74), 76, 98, 2, 5, 11, 2, 0, 4.5, .4)]
    F += [(110, 250, 34, 121, 15, 9, 3 * nuca, 1, 0, 9 * v, 1.8, .35), (125, 235, 95, 127, 9, 6, 3 * nuca, 1, 0, 4.4, .6, .5)]; return H.mas(mechas(R, F, 12, 1.8, sem), "+", m.r(1.5))

# ================================================================ ASTRONAUTA ================================================================
def aro(p, z, perfil, m, lados=32, x=None, suave=35):
    """Pieza torneada (r, altura) con el eje z apoyada en p."""
    return girar(torno("aro", perfil, m, lados, suave=suave), en_marco(p, z, x))
def anillo_metal(p, z, R, m="aluminio", e=.006, alto=.02, lados=36, esc=None):
    """Aro de union del traje: dos labios biselados con una garganta. esc: achatado en Y local."""
    h = alto / 2; o = torno("aro", [(R - .010, -h), (R + e, -h * .8), (R + e, -h * .15), (R + e * .3, 0), (R + e, h * .15), (R + e, h * .8), (R - .010, h)], m, lados, suave=30)
    if esc: mover(o, esc=(1, esc, 1))
    return girar(o, en_marco(p, z, (1, 0, 0) if abs(_u(z)[0]) < .9 else (0, 1, 0)))
def caja_en(p, z, x, tam, m, bisel=.004, dz=0.0, suave=35, seg=1): return girar(caja("c", tam, m, (0, 0, dz + tam[2] / 2), bisel, seg, suave=suave), en_marco(p, z, x))
def pernito(p, z, r, h, m="titanio", lados=5): return girar(torno("p", [(r, 0), (r * .9, h), (0, h)], m, lados, suave=30), en_marco(p, z))
def tobera_gas(p, d, r=.011, L=.026, m="inconel"):
    """Tobera chica de gas frio que apunta hacia d."""
    return girar(torno("t", [(r * .55, -.004), (r * .60, L * .3), (r, L), (0, L * .3)], [m, m, "hollin"], 8, suave=50), en_marco(p, d))

def astronauta():
    E = dict(torso=(0, -.005, .125), cabeza=(0, .012, .445), brazo_i=(-.232, -.012, .345), brazo_d=(.232, -.012, .345), antebrazo_i=(0, 0, -.285), antebrazo_d=(0, 0, -.285), mano_i=(0, 0, -.262), mano_d=(0, 0, -.262), muslo_i=(-.108, 0, -.015), muslo_d=(.108, 0, -.015), pierna_i=(0, 0, -.42), pierna_d=(0, 0, -.42), pie_i=(0, 0, -.405), pie_d=(0, 0, -.405))
    X = Persona("astronauta", E, dict(cabeza=dict(ojos=(0, .105, .150)), mano_i=dict(agarre=(.022, .01, -.105)), mano_d=dict(agarre=(-.022, .01, -.105)), ao=.12)); W, G, N, D = "traje_blanco", "traje_gris", "traje_naranja", "traje_polvo"
    # ------------------------------------------------------------ cadera
    C = Campo(); C.loft([(-.135, .04, .05, .05), (-.115, .085, .085, .09), (-.07, .150, .122, .138), (-.02, .184, .138, .152), (.04, .190, .140, .150), (.09, .180, .134, .138), (.14, .170, .128, .126)], re=.004)
    for q, s in LADOS: C.esfera((.108 * s, 0, -.018), .104, k=.035)
    C.fuelle(.055, .125, .0235, .007, .8, .01); C.arruga((0, .10, -.05), (.12, .08, .07), (6, 6, 26), .007, 2, 3); C.arruga((0, -.12, -.03), (.16, .08, .08), (9, 9, 20), .007, 1, 8); C.arruga((0, 0, 0), (.3, .3, .3), (11, 11, 11), .004, 0, 5)
    X.poner("", forma(C, .0042, 1260, W, uv_cil(.16)), anillo_metal((0, 0, .118), (0, 0, 1), .172, "aluminio", .007, .022, 38, .765))
    X.poner("", [cinta(C, [(x, .3, z) for x, z in ((0, .05), (0, -.02), (0, -.08), (0, -.12))], .014, .0022, W), cinta(C, [(0, -.3, z) for z in (.05, -.02, -.08, -.12)], .014, .0022, W)])
    X.poner("", cinta(C, [(.21 * math.cos(a), .16 * math.sin(a), .030) for a in np.linspace(0, TAU, 40, endpoint=False)], .038, .0035, G, True, .034))   # cinturon
    for q, s in LADOS:   # mosqueton, argolla y correas
        p = C.pegar([(.19 * s, .055, .028)])[0]; n = C.normal([p])[0]; X.poner("", caja_en(p, n, (0, 0, 1), (.034, .05, .010), "aluminio_negro", .003), girar(toro("d", .017, .0032, "titanio", 0, 12, 5), en_marco(p + n * .012 + (0, 0, -.022), n + np.array((0, 0, .5)))))
    p = C.pegar([(-.165, .115, .03)])[0]; n = C.normal([p])[0]   # cable de seguridad enrollado
    X.poner("", [aro(p - n * .004, n, [(.030, 0), (.030, .004), (.024, .006), (.024, .022), (.030, .024), (.030, .028), (.010, .030), (0, .030)], ["plastico_gris", "plastico_gris", "plastico_rojo", "plastico_rojo", "plastico_gris", "plastico_gris", "titanio"], 16), tubo("cs", [p + n * .014 + (.0, 0, -.022), p + n * .020 + (.01, .006, -.06), p + n * .016 + (.045, .012, -.075), p + n * .010 + (.085, .010, -.045), (-.06, .150, .012)], .0032, "cuerda", 5, .02, seg=3)])
    # ------------------------------------------------------------ torso rigido
    C = Campo(); C.loft([(-.03, .150, .112, .112), (0, .168, .126, .122), (.05, .178, .138, .130), (.12, .192, .150, .138), (.20, .205, .162, .146), (.28, .209, .166, .148), (.34, .202, .158, .144), (.39, .176, .142, .136), (.43, .146, .136, .134), (.45, .138, .132, .132)], re=.003)
    for q, s in LADOS: C.elip((.165 * s, -.012, .345), (.070, .094, .094), k=.05)
    C.arruga((0, .15, .08), (.22, .1, .06), (8, 8, 24), .006, 1, 2); C.arruga((0, 0, .2), (.4, .4, .4), (9, 9, 9), .005, 0, 1); C.arruga((0, .14, .33), (.2, .1, .06), (12, 5, 9), .004, 1, 4)
    T = C; X.poner("torso", forma(C, .0045, 1450, W, uv_cil(.18)), anillo_metal((0, 0, .008), (0, 0, 1), .172, "aluminio", .007, .020, 38, .765))
    X.poner("torso", aro((0, .012, .440), (0, 0, 1), [(.128, -.02), (.150, -.016), (.156, -.008), (.156, .004), (.150, .008), (.146, .012), (.122, .012), (.118, .004), (.02, -.004), (0, -.004)], ["aluminio"] * 6 + ["goma", "algodon_negro", "algodon_negro"], 36))
    for a in range(0, 360, 45): X.poner("torso", caja_en((.156 * math.cos(math.radians(a + 22)), .012 + .156 * math.sin(math.radians(a + 22)), .434), (math.cos(math.radians(a + 22)), math.sin(math.radians(a + 22)), 0), (0, 0, 1), (.010, .020, .007), "titanio", 0))
    for q, s in LADOS:   # aro de la sisa
        z = _u((.95 * s, .02, -.24)); X.poner("torso", anillo_metal((.196 * s, -.012, .342), z, .094, "aluminio", .007, .020, 30))
    # correas del arnes y costuras
    for q, s in LADOS: X.poner("torso", cinta(T, [(.200 * s, .02, .26), (.20 * s, .02, .15), (.18 * s, .02, .03)], .012, .002, W, paso=.03))
    X.poner("torso", [cinta(T, [(.24 * math.cos(a), .19 * math.sin(a), z0 + .0 * a) for a in np.linspace(math.radians(8), math.radians(172), 22)], .012, .002, W, paso=.028) for z0 in (.045, .125)])
    # caja de controles
    y0 = .150; O = []; q = Matrix.Translation((0, y0 + .012, .205)) @ Matrix.Rotation(math.radians(-6), 4, "X")   # local: x derecha, y afuera, z arriba
    O += [caja("m", (.216, .06, .150), "traje_gris", (0, .012, 0), .012, 2), caja("m", (.190, .050, .128), "plastico_gris", (0, .055, 0), .009, 2), caja("m", (.150, .012, .022), "plastico_negro", (0, .082, .046), .003, 1), caja("m", (.140, .004, .014), "pantalla", (0, .0885, .046), 0)]
    O += [caja("m", (.050, .006, .050), "aluminio", (-.058, .082, -.012), .002, 1), caja("m", (.050, .006, .050), "aluminio", (.058, .082, -.012), .002, 1)]
    for x, z, r, h, m in ((-.070, -.002, .008, .014, "plastico_negro"), (-.046, -.002, .008, .014, "plastico_negro"), (-.058, -.024, .010, .018, "plastico_rojo"), (.046, .0, .0055, .016, "titanio"), (.058, .0, .0055, .016, "titanio"), (.070, .0, .0055, .016, "titanio"), (.058, -.024, .011, .012, "plastico_negro")): O.append(girar(torno("k", [(r, 0), (r * .9, h), (0, h)], m, 10, suave=30), Matrix.Translation((x, .083, z)) @ Matrix.Rotation(-math.pi / 2, 4, "X")))
    O += [girar(torno("g", [(.019, 0), (.019, .008), (.016, .009), (.016, .006), (0, .006)], ["aluminio", "aluminio", "aluminio", "plastico_blanco"], 18, suave=30), Matrix.Translation((0, .078, -.012)) @ Matrix.Rotation(-math.pi / 2, 4, "X")), caja("m", (.0022, .0015, .013), "plastico_rojo", (.003, .0855, -.008), 0, rot=None), caja("m", (.014, .012, .010), "led_ambar", (-.088, .078, .046), 0), caja("m", (.012, .008, .008), "led_verde", (.088, .080, .046), 0)]
    O += [tubo("a", [(-.108, .040, .045), (-.122, .060, .045), (-.122, .060, -.045), (-.108, .040, -.045)], .0055, "pintura_amarilla", 7, .012, seg=3), tubo("a", [(.108, .040, .045), (.122, .060, .045), (.122, .060, -.045), (.108, .040, -.045)], .0055, "pintura_amarilla", 7, .012, seg=3), B.calco("precaucion", (.030, .0806, -.020), (0, 1, 0), .022), B.calco("serie_9", (0, .0806, -.052), (0, 1, 0), .011)]
    X.poner("torso", girar(O, q))
    for x, m in ((-.075, "plastico_azul"), (-.035, "aluminio"), (.035, "aluminio"), (.075, "plastico_rojo")): X.poner("torso", girar(torno("c", [(.013, 0), (.013, .012), (.010, .014), (.010, .024)], m, 14, suave=30), Matrix.Translation((x, y0 + .040, .132)) @ Matrix.Rotation(math.pi, 4, "X")))
    # mangueras: de la caja a la mochila por los costados
    for q, s in LADOS:
        X.poner("torso", tubo("mg", [(.075 * s, y0 + .040, .112), (.080 * s, y0 + .046, .070), (.130 * s, y0 + .010, .048), (.200 * s, .040, .070), (.216 * s, -.060, .100), (.200 * s, -.150, .125)], .0125, "goma" if s > 0 else "plastico_blanco", 8, .045, seg=3), tubo("mg", [(.035 * s, y0 + .040, .112), (.036 * s, y0 + .050, .058), (.120 * s, y0 + .000, .020), (.196 * s, .030, .036), (.212 * s, -.070, .060), (.200 * s, -.150, .075)], .0085, "traje_gris", 6, .045, seg=3))
        for t in ((.130, y0 + .010, .048), (.206, -.010, .085)): X.poner("torso", girar(torno("ab", [(.0118, -.008), (.0160, -.006), (.0160, .006), (.0118, .008)], "aluminio_negro", 9, suave=30), en_marco((t[0] * s, t[1], t[2]), (.7 * s, -.7, .15) if t[1] > .1 else (.05 * s, -1, .3))))
    X.poner("torso", calco_en(T, "peg_cohete", (-.098, .16, .345), (-.25, 1, .1), (0, 0, 1), .068, sep=.002), calco_en(T, "serie_5", (.092, .16, .345), (.25, 1, .1), (0, 0, 1), .017, sep=.0036), parche(T, (.092, .16, .345), (.25, 1, .1), (0, 0, 1), .098, .030, G, .0022, 5, 2))
    mochila(X); casco_astronauta(X); brazos_astronauta(X); piernas_astronauta(X); return X

def mochila(X):
    """Soporte vital con propulsores de gas frio a los costados (en el marco del torso)."""
    W, G = "traje_blanco", "traje_gris"; y1 = -.330; C = Campo(); C.caja((0, -.236, .238), (.258, .092, .312), .048); C.elip((0, -.300, .30), (.22, .040, .26), k=.05); C.caja((0, -.215, .545), (.15, .055, .03), .025, k=.05)
    C.arruga((0, -.33, .24), (.3, .1, .3), (8, 8, 8), .005, 0, 2); C.arruga((0, -.33, .50), (.3, .08, .05), (5, 5, 24), .005, 1, 4); C.arruga((0, -.33, .0), (.3, .08, .06), (5, 5, 22), .006, 1, 9)
    for z in (.105, .405): C.surco((0, -.3, z), (0, 0, 1), .005, .005)
    X.poner("torso", forma(C, .0055, 1200, "tela_traje", uv_caja()))
    b = lambda p, t, m, r=.004, seg=1: caja("m", t, m, p, r, seg); O = []
    # panel rigido de acceso, rejilla del sublimador, botellas de reserva
    O += [b((0, y1 - .012, .262), (.330, .030, .215), "plastico_blanco", .008, 2), b((0, y1 - .028, .262), (.300, .006, .186), "pintura_blanca", .002), b((-.078, y1 - .033, .300), (.110, .008, .080), "pintura_gris", .003), b((-.078, y1 - .0375, .300), (.094, .003, .064), "rejilla", 0), b((-.078, y1 - .0350, .300), (.096, .003, .066), "hollin", 0)]
    O += [b((.075, y1 - .033, .335), (.120, .007, .012), "plastico_negro", .002), b((.075, y1 - .033, .200), (.120, .008, .028), "pintura_gris", .003)] + [pernito((x, y1 - .031, z), (0, -1, 0), .0045, .003) for x in (-.142, 0, .142) for z in (.178, .346)] + [pernito((x, y1 - .031, z), (0, -1, 0), .0045, .003) for x in (-.142, .142) for z in (.262,)]
    for i, m in enumerate(("led_verde", "led_verde", "led_ambar")): O.append(b((.035 + .022 * i, y1 - .037, .335), (.010, .004, .006), m, .001))
    for x, m in ((.040, "plastico_azul"), (.075, "aluminio"), (.110, "plastico_rojo")): O.append(girar(torno("c", [(.011, 0), (.011, .010), (.008, .012), (.008, .018), (0, .018)], m, 14, suave=30), en_marco((x, y1 - .036, .200), (0, -1, 0))))
    O += [b((0, -.318, .012), (.400, .080, .130), G, .022, 2)]
    for z in (-.018, .044):
        o = torno("bo", [(0, -.215), (.018, -.213), (.026, -.203), (.028, -.19), (.028, .19), (.026, .203), (.018, .213), (0, .215)], "aluminio", 14, suave=50); O.append(girar(o, en_marco((0, -.352, z), (1, 0, 0))))
        O += [girar(torno("cb", [(.0275, -.006), (.0308, -.005), (.0308, .005), (.0275, .006)], "aluminio_negro", 14, suave=30), en_marco((x, -.352, z), (1, 0, 0))) for x in (-.13, 0, .13)]
    O += [tubo("v", [(.213, -.352, .044), (.232, -.352, .044), (.232, -.352, -.018), (.213, -.352, -.018)], .005, "cobre", 6, .010, seg=3), b((.232, -.352, .013), (.018, .018, .022), "laton", .003)]
    # correas con hebilla, manijas y antena
    Cm = Campo(); Cm.mas(C); Cm.caja((0, y1 - .012, .262), (.165, .015, .1075), .008)
    for s in (-1, 1): O += [cinta(Cm, [(.195 * s, -.17, .57), (.200 * s, -.30, .555), (.200 * s, -.36, .42), (.200 * s, -.36, .26), (.200 * s, -.36, .10)], .032, .003, G, paso=.032), b((.200 * s, y1 - .013, .430), (.044, .010, .030), "aluminio_negro", .003), b((.200 * s, y1 - .010, .150), (.044, .010, .030), "aluminio_negro", .003)]
    O += [tubo("as", [(.09 * s, -.255, .555), (.09 * s, -.255, .600), (-.09 * s, -.255, .600), (-.09 * s, -.255, .555)], .0085, "pintura_amarilla", 8, .025, seg=4) for s in (1,)]
    O += [aro((-.190, -.215, .545), (0, 0, 1), [(.016, 0), (.016, .012), (.008, .018), (.006, .035), (.0022, .038), (.0016, .175), (.004, .176), (.004, .184), (0, .185)], ["plastico_negro"] * 8, 7), aro((.190, -.215, .545), (0, 0, 1), [(.019, 0), (.019, .010), (.015, .012), (.014, .026), (.008, .034), (0, .036)], ["aluminio", "aluminio", "led_rojo", "led_rojo", "led_rojo"], 16)]
    # torres de propulsores
    for s in (-1, 1):
        x = .302 * s; O += [b((x, -.238, .225), (.078, .150, .400), "plastico_blanco", .014, 2), b((x, -.238, .446), (.070, .136, .050), "pintura_gris", .012, 1), b((x, -.238, .004), (.070, .136, .050), "pintura_gris", .012, 1), b((x + .038 * s, -.238, .225), (.010, .110, .30), "pintura_blanca", .003), b((x * .95, -.160, .225), (.05, .03, .30), "aluminio_negro", .004)]
        for z in (.360, .090): O += [b((x + .041 * s, -.238, z), (.010, .090, .012), "pintura_gris", .002)] + [pernito((x + .043 * s, -.238 + dy, z + dz), (s, 0, 0), .0038, .003) for dy in (-.045, .045) for dz in (.018, -.018)]
        # racimo del medio: cinco toberas; y dos mas en cada punta
        q = np.array((x + .048 * s, -.275, .225)); O += [b(tuple(q), (.034, .052, .052), "aluminio_negro", .006, 1), B.calco("rayas", (x + .0445 * s, -.205, .225), (s, 0, 0), .016, math.pi / 2)]
        O += [tobera_gas(q + np.array(d) * (.017 if d[0] else .026, .026, .026), d) for d in ((s, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        for zz, dz in ((.470, 1), (-.020, -1)): O += [tobera_gas((x, -.238 + dy, zz), (0, 0, dz), .010, .020) for dy in (-.035, .035)] + [tobera_gas((x + .034 * s, -.238, zz - dz * .025), (s, 0, 0), .010, .018), tobera_gas((x, -.305, zz - dz * .025), (0, -1, 0), .010, .018)]
        O += [tubo("cn", [(x - .005 * s, -.165, .435), (x - .045 * s, -.150, .50), (.200 * s, -.170, .52)], .006, "goma", 6, .03, seg=3)]
    X.poner("torso", O, calco_en(Cm, "peg_marte", (0, -.40, .475), (0, -1, .1), (0, 0, 1), .046), B.calco("placa_general", (.075, y1 - .0312, .268), (0, -1, 0), .058), B.calco("n2", (.302, -.3135, .33), (0, -1, 0), .030), B.calco("n2", (-.302, -.3135, .33), (0, -1, 0), .030), B.calco("gas_comprimido", (.302, -.3135, .13), (0, -1, 0), .036), B.calco("gas_comprimido", (-.302, -.3135, .13), (0, -1, 0), .036), B.calco("no_tocar", (-.078, y1 - .0312, .228), (0, -1, 0), .018))

def casco_astronauta(X):
    W = "plastico_blanco"; c = np.array((0, .008, .168))   # centro del casco en el marco del cuello
    C = Campo(); C.elip(c, (.172, .186, .188)); C.elip(c + (0, -.05, .01), (.160, .140, .172), k=.02); C.cil((0, .004, .012), .146, .022, .006, k=.03)
    V = Campo(); V.elip(c + (0, .012, -.004), (.158, .180, .160))
    # la abertura: marco por fuera del visor; adentro queda la cascara cortada
    S = C.copia(); S.abrir(); S.elip(c + (0, .12, .002), (.147, .16, .108)); S.cerrar("-", .010); X.poner("cabeza", forma(S, .0036, 1300, W, uv_caja()))
    X.poner("visor", forma(V, .005, 520, "vidrio_dorado", uv_caja(), lo=(-1, .015, -1)))
    # borde del visor
    I = []
    for t in np.linspace(0, TAU, 72, endpoint=False):   # donde el elipsoide de corte cruza la cascara
        d = np.array((.147 * math.cos(t), 0, .108 * math.sin(t))); f = np.linspace(0, 1.57, 160); L = c + (0, .12, .002) + d * np.cos(f)[:, None] - np.array((0, .16, 0)) * np.sin(f)[:, None]; I.append(L[np.argmax(C(L) < 0)])
    I = np.array(I); X.poner("cabeza", cinta(C, I, .015, .005, "aluminio_negro", True, .020))
    # parasol levantado, pivotes, luces, camara
    O = []
    for q, s in LADOS:
        p = np.array((.168 * s, .012, .172)); O += [aro(p, (s, 0, 0), [(.050, -.01), (.050, .008), (.046, .013), (.030, .014), (.028, .020), (.012, .020), (.010, .024), (0, .024)], [W, W, W, "pintura_gris", "aluminio", "aluminio", "titanio"], 20)] + [pernito(p + (.013 * s, .038 * math.cos(t), .038 * math.sin(t)), (s, 0, 0), .004, .003) for t in np.arange(6) * TAU / 6]
        z = _u((.10 * s, 1, .02)); k = np.array((.178 * s, .058, .262)); O += [caja_en(k - z * .075, z, (0, 0, 1), (.066, .050, .092), W, .010, suave=40), caja_en(k + z * .012, z, (0, 0, 1), (.058, .044, .012), "aluminio_negro", .005), caja_en(k - z * .085, z, (0, 0, 1), (.052, .040, .014), "pintura_gris", .004), caja_en(k + np.array((-.022 * s, -.030, -.045)), (0, 0, 1), (1, 0, 0), (.022, .050, .030), "aluminio", .004)]
        for dz in (-.0155, .0155): O += [aro(k + z * .022 + (0, 0, dz), z, [(.0135, 0), (.0135, .004), (.0105, .002)], "aluminio", 14), aro(k + z * .022 + (0, 0, dz), z, [(.011, .0015), (0, .0035)], "luz_fria", 14)]
    k = np.array((.0, .075, .352)); O += [caja_en(k + (0, 0, -.012), (0, .18, 1), (1, 0, 0), (.050, .075, .036), "plastico_negro", .007), aro(k + (0, .036, .003), (0, 1, -.12), [(.0135, 0), (.0135, .012), (.011, .013), (.010, .009), (0, .008)], ["aluminio_negro"] * 3 + ["vidrio_oscuro"], 14), caja_en(k + (.015, .030, .022), (0, .18, 1), (1, 0, 0), (.006, .006, .003), "led_rojo", .001)]
    # visera parasol: gajo de cascara un poco mas grande
    P = Campo(); P.elip(c, (.181, .195, .197)); n1, n2 = 18, 5; S1 = []
    for i in range(n1 + 1):
        az = math.radians(-78 + 156 * i / n1); L = []
        for j in range(n2 + 1): el = math.radians(mezcla(34 + 10 * abs(math.sin(az)) ** 2, 74, j / n2)); L.append((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))
        S1.append(L)
    S1 = np.array(S1); pe = P.salir(np.broadcast_to(c, (S1.reshape(-1, 3)).shape), S1.reshape(-1, 3), .3).reshape(S1.shape); pi = pe - S1 * .006; S1 = np.concatenate([pi[:, :1], pe, pi[:, -1:]], 1); O.append(_tira(np.concatenate([S1, S1[:, :1]], 1), W, False, "parasol", 40))
    for k in (0, -1): O.append(rapido("canto", np.concatenate([pe[k], pi[k]]), [(j, j + 1, n2 + 2 + j, n2 + 1 + j)[::1 if k else -1] for j in range(n2)], W))
    X.poner("cabeza", O, aro((0, .004, 0), (0, 0, 1), [(.128, -.008), (.147, -.008), (.153, -.004), (.153, .006), (.148, .010), (.148, .016), (.120, .016)], "aluminio", 36), aro((0, .004, -.012), (0, 0, 1), [(.0, -.03), (.09, -.028), (.120, -.01), (.120, .02)], "algodon_negro", 24), calco_en(C, "serie_7", (0, -.2, .235), (0, -1, .35), (0, 0, 1), .018), calco_en(C, "peg_estrella", (.0, -.2, .285), (0, -1, .7), (0, 0, 1), .040))

def bandera(C, c, n, arriba, alto, cols=("algodon_azul", "algodon_blanco", "traje_naranja")):
    """Bandera generica de tres franjas con estrella, cosida sobre el campo."""
    n = _u(n); y = np.asarray(arriba, float); y = _u(y - n * (y @ n)); w = alto * 1.5; O = [parche(C, c, n, arriba, w + .008, alto + .008, "algodon_blanco", .0010, 6, 4)]
    for i, m in enumerate(cols): O.append(parche(C, np.asarray(c) + y * alto * (1 / 3 - i / 3), n, arriba, w, alto / 3, m, .0019, 6, 2))
    O.append(calco_en(C, "peg_estrella", c, n, arriba, alto * .44, sep=.0026)); return O

def brazos_astronauta(X):
    W, G, N = "traje_blanco", "traje_gris", "traje_naranja"
    for q, s in LADOS:
        r = random.Random(5 + s); f = (0, 0, 1)
        # brazo: hombro con fuelles, rodamiento y codo
        C = Campo(); C.loft([(-.285, .075, .075, .075), (-.22, .076, .076, .076), (-.165, .080, .080, .080), (-.10, .084, .084, .084), (-.04, .087, .087, .087), (0, .087, .087, .087)]); C.esfera((0, 0, 0), .087, k=.01); C.esfera((0, 0, -.285), .0745, k=.01)
        C.fuelle(-.088, -.008, .0200, .0065, .75, .012); C.fuelle(-.292, -.212, .0200, .0055, .75, .012); C.arruga((0, 0, -.15), (.1, .1, .1), (13, 13, 16), .004, 0, 3 + s); C.arruga((0, .03, -.20), (.09, .09, .05), (6, 6, 34), .004, 1, 11 + s)
        X.poner("brazo_" + q, forma(C, .0034, 1000, W, uv_cil(.08, costura=(-s, 0, 0)), pinta=[(banda(-.170, .044), N)] if s > 0 else ()), anillo_metal((0, 0, -.118), f, .0855, "aluminio", .006, .018, 30), cinta(C, [(-.1 * s, 0, z) for z in (-.135, -.17, -.205)], .010, .0018, W, paso=.025))
        if s < 0: X.poner("brazo_" + q, bandera(C, (-.09, .0, -.168), (-1, .12, .05), (0, 0, 1), .046))
        else: X.poner("brazo_" + q, calco_en(C, "peg_planeta", (.09, .0, -.075), (1, .1, .1), (0, 0, 1), .052, sep=.004))
        # antebrazo: codo, manga y union de la muneca
        C = Campo(); C.loft([(-.262, .049, .049, .049), (-.225, .056, .056, .056), (-.17, .063, .064, .063), (-.11, .069, .070, .069), (-.05, .0725, .0725, .0725), (0, .0725, .0725, .0725)]); C.esfera((0, 0, 0), .0725, k=.01)
        C.fuelle(-.072, .006, .0200, .0055, .75, .012); C.arruga((0, 0, -.14), (.1, .1, .09), (12, 12, 18), .004, 0, 5 + s); C.arruga((0, .02, -.19), (.09, .09, .05), (6, 6, 36), .004, 1, 2 + s)
        X.poner("antebrazo_" + q, forma(C, .0032, 960, W, uv_cil(.066, costura=(-s, 0, 0))), aro((0, 0, -.245), f, [(.050, -.022), (.0635, -.017), (.0635, -.006), (.060, -.002), (.0635, .002), (.0635, .012), (.052, .018)], ["aluminio", "pintura_azul" if s < 0 else "pintura_roja", "aluminio", "aluminio", "aluminio", "aluminio"], 28))
        for a in range(0, 360, 60): X.poner("antebrazo_" + q, caja_en((.0635 * math.cos(math.radians(a)), .0635 * math.sin(math.radians(a)), -.238), (math.cos(math.radians(a)), math.sin(math.radians(a)), 0), f, (.012, .008, .004), "titanio", 0))
        X.poner("antebrazo_" + q, cinta(C, [(.08 * math.cos(a), .08 * math.sin(a), -.108) for a in np.linspace(0, TAU, 24, endpoint=False)], .024, .0028, G, True, .02), caja_en(C.pegar([(.05 * s, .06, -.108)])[0], (.6 * s, .8, 0), f, (.030, .026, .007), "aluminio_negro", .002))
        if s < 0:   # libreta de procedimientos
            p = C.pegar([(-.045, .055, -.170)])[0]; n = _u((-.62, .78, .06)); X.poner("antebrazo_" + q, caja_en(p - n * .003, n, (.78, .62, 0), (.074, .092, .007), G, .002), caja_en(p + n * .003, n, (.78, .62, 0), (.068, .085, .007), "papel", .0008), caja_en(p + n * .0098, n, (.78, .62, 0), (.068, .085, .0008), "papel", 0), B.calco("pizarra", tuple(p + n * .0108), tuple(n), .020), [aro(p + n * .008 + np.array((.78, .62, 0)) * dx * .0 + np.array((0, 0, .040)) + np.array((.78, .62, 0)) * dx, (.78, .62, 0), [(.0055, -.001), (.007, -.001), (.007, .001), (.0055, .001)], "titanio", 8) for dx in (-.024, 0, .024)])
        else:   # espejo de muneca
            p = C.pegar([(.050, .040, -.200)])[0]; n = _u((.7, .7, .15)); X.poner("antebrazo_" + q, caja_en(p, n, f, (.040, .055, .006), "aluminio_negro", .003), caja_en(p + n * .006, n, f, (.033, .047, .0012), "espejo", .0005))
        # guante
        C = mano_campo(s, 1.13, 1.30, 1.7, .85); C.loft([(-.062, .043, .043, .043), (-.035, .046, .046, .046), (0, .0475, .0475, .0475), (.02, .046, .046, .046)], k=.012); C.fuelle(-.050, .0, .0165, .0038, .75, .008)
        punta = mano_puntas(s, 1.13, 1.30, 1.7, .85); X.poner("mano_" + q, forma(C, .0024, 1150, W, uv_cil(.045, costura=(0, -1, 0)), pinta=[(lambda P, t=punta: .021 - np.min(np.linalg.norm(P[:, None] - t[None], axis=2), axis=1), "plastico_gris"), (lambda P: np.minimum(-(P[:, 0] * s) - .012 - .004 * np.sin(P[:, 1] * 260) * np.sin(P[:, 2] * 260), np.minimum(-.050 - P[:, 2], P[:, 2] + .13)), "traje_gris")]))
        Cg = C; X.poner("mano_" + q, cinta(Cg, [(.018 * s, .046, -.074), (.04 * s, .028, -.073), (.05 * s, 0, -.072), (.04 * s, -.028, -.071), (.015 * s, -.048, -.070)], .020, .0026, G, paso=.014), caja_en(Cg.pegar([(.05 * s, .0, -.072)])[0], (s, 0, .1), f, (.022, .030, .005), "aluminio", .0015))

def piernas_astronauta(X):
    W, G, N, D = "traje_blanco", "traje_gris", "traje_naranja", "traje_polvo"; f = (0, 0, 1); vuelta = lambda r, z, n=30: [(r * math.cos(a), r * math.sin(a), z) for a in np.linspace(0, TAU, n, endpoint=False)]
    polvo = lambda z0, sem, amp=.05: (lambda P: z0 - P[:, 2] + amp * np.array([ruido(*(p * 22 + sem)) + .6 * ruido(*(p * 60 + sem)) for p in P]))
    for q, s in LADOS:
        C = Campo(); C.loft([(-.42, .087, .088, .087), (-.36, .090, .092, .091), (-.28, .098, .101, .100), (-.18, .107, .110, .110), (-.08, .111, .112, .114), (0, .108, .108, .110)]); C.esfera((0, 0, 0), .108, k=.01); C.esfera((0, 0, -.42), .0865, k=.01)
        C.fuelle(-.112, -.018, .0235, .007, .75, .014); C.fuelle(-.428, -.348, .0200, .0055, .75, .012); C.arruga((0, 0, -.23), (.13, .13, .12), (10, 10, 13), .005, 0, 2 + s); C.arruga((0, .05, -.30), (.12, .12, .06), (5, 5, 28), .005, 1, 4 + s); C.arruga((0, -.06, -.16), (.12, .1, .06), (6, 6, 26), .005, 1, 7 + s)
        X.poner("muslo_" + q, forma(C, .0042, 1040, W, uv_cil(.1, costura=(-s, 0, 0)), pinta=[(banda(-.185, .046), N)] if s > 0 else ()), cinta(C, vuelta(.11, -.138), .020, .0035, "aluminio", True, .022), [cinta(C, [(.12 * s * k, 0, z) for z in (-.215, -.28, -.335)], .011, .002, W, paso=.025) for k in (-1, 1)])
        # bolsillo con solapa en el costado
        X.poner("muslo_" + q, parche(C, (.10 * s, .035, -.262), (.86 * s, .5, .06), f, .118, .125, W, .012, 5, 4), parche(C, (.10 * s, .035, -.213), (.86 * s, .5, .06), f, .124, .040, W, .0165, 5, 2), parche(C, (.10 * s, .035, -.242), (.86 * s, .5, .06), f, .024, .034, G, .019, 2, 3))
        # pierna
        C = Campo(); C.loft([(-.405, .071, .071, .071), (-.36, .074, .075, .076), (-.29, .080, .082, .085), (-.21, .087, .088, .095), (-.13, .089, .090, .097), (-.05, .086, .087, .088), (0, .084, .084, .084)]); C.esfera((0, 0, 0), .084, k=.01); C.esfera((0, 0, -.405), .069, k=.01)
        C.fuelle(-.085, .008, .0200, .0055, .75, .012); C.fuelle(-.412, -.352, .0175, .0045, .75, .01); C.arruga((0, 0, -.2), (.12, .12, .1), (11, 11, 13), .0045, 0, 9 + s); C.arruga((0, -.03, -.29), (.12, .12, .06), (6, 6, 30), .0045, 1, 3 + s)
        X.poner("pierna_" + q, forma(C, .004, 960, W, uv_cil(.08, costura=(-s, 0, 0)), pinta=[(polvo(-.335, 3 + s), "traje_sucio"), (polvo(-.385, 8 + s, .04), D)]), parche(C, (0, .09, -.045), (0, 1, .02), f, .112, .135, G, .0065, 6, 6, lambda u, v: ((u - .5) * .112 * (1 - .28 * (2 * v - 1) ** 4), (v - .5) * .135 * (1 - .16 * (2 * u - 1) ** 4))), cinta(C, vuelta(.09, -.150), .026, .003, G, True, .022), caja_en(C.pegar([(.08 * s, .03, -.15)])[0], (s, .35, 0), f, (.030, .030, .007), "aluminio_negro", .002), [cinta(C, [(.12 * s * k, 0, z) for z in (-.17, -.25, -.34)], .011, .002, W, paso=.02) for k in (-1, 1)])
        bota_astronauta(X, q, s, polvo)

def contorno_suela(L0, L1, w, talon=.80, punta=.94, dx=0.0, n=40):
    """Contorno de suela (x, y): talon en y = -L0, punta en y = L1, ancho w en el metatarso. dx: curva hacia adentro."""
    t = np.linspace(0, TAU, n, endpoint=False); y = np.where(np.cos(t) > 0, np.cos(t) * L1, np.cos(t) * L0); v = (y + L0) / (L0 + L1); a = w / 2 * np.interp(v, [0, .15, .42, .70, 1], [talon, talon, talon * .92, 1, punta]); x = np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .72 * a; return np.stack([x + dx * np.sin(np.clip(v, 0, 1) * math.pi * .9) * np.interp(v, [0, .5, 1], [0, .3, 1]), y], 1)

def capas(K, c, N_, mats, tapa=(True, False)):
    """Solido por capas de un contorno K (n, 2) escalado alrededor de c: N_ = [(escala, z)...]; materiales por tramo."""
    K = np.asarray(K, float); n = len(K); V = np.concatenate([np.column_stack([(K - c) * e + c, np.full(n, z)]) for e, z in N_]); F, mi = [], []; ms = []; a = np.sum(K[:, 0] * np.roll(K[:, 1], -1) - np.roll(K[:, 0], -1) * K[:, 1]) > 0
    for i, m in enumerate(mats):
        if m not in ms: ms.append(m)
        for k in range(n): j = (k + 1) % n; q = (i * n + k, i * n + j, (i + 1) * n + j, (i + 1) * n + k); F.append(q if a else q[::-1]); mi.append(ms.index(m))
    for lado, z in ((0, 0), (1, len(N_) - 1)):
        if not tapa[lado]: continue
        for k in range(1, n // 2): q = (z * n + k, z * n + k - 1 if k > 1 else z * n, z * n + (n - k + 1) % n, z * n + n - k); q = (z * n + (k - 1), z * n + k, z * n + n - k - 0, z * n + (n - k + 1) % n) if True else q; F.append(q[::-1] if (lado == 0) == a else q); mi.append(ms.index(mats[0 if lado == 0 else -1]))
    return rapido("capas", V, F, ms, mi, None, None, 35)

def bota_astronauta(X, q, s, polvo):
    W, G, D = "traje_blanco", "traje_gris", "traje_polvo"; C = Campo(); C.esfera((0, 0, 0), .068); C.loft([(-.075, .070, .075, .078), (-.03, .067, .069, .070), (.015, .066, .066, .066)], k=.02); C.elip((0, -.030, -.092), (.064, .078, .060), k=.035); C.elip((0, .060, -.090), (.066, .100, .052), k=.035); C.elip((0, .135, -.103), (.067, .080, .045), k=.03); C.caja((0, .045, -.122), (.062, .150, .022), .02, k=.02)
    C.arruga((0, .075, -.045), (.08, .05, .045), (5, 30, 30), .0045, 1, 5 + s); C.arruga((0, 0, -.06), (.12, .12, .05), (8, 8, 30), .004, 1, 6 + s); C.plano((0, 0, -.133), (0, 0, -1), "-", .004)
    X.poner("pie_" + q, forma(C, .0034, 780, W, uv_caja(), pinta=[(polvo(-.02, 12 + s, .06), "traje_sucio"), (polvo(-.085, 5 + s, .05), D)]))
    K = contorno_suela(.118, .226, .146, .84, .95, -.008 * s, 24); O = [capas(K, (0, .045), [(.90, -.160), (.965, -.158), (.985, -.148), (.985, -.144), (1.0, -.141), (1.0, -.118), (.965, -.106), (.90, -.104)], ["goma", "goma", "plastico_gris", "goma", "goma", "goma", "goma"])]
    for y in np.arange(-.092, .215, .028):   # tacos
        v = (y + .115) / .337; w = np.interp(v, [0, .06, .15, .42, .70, .9, .985], [.03, .075, .108, .102, .126, .108, .04]); O.append(caja("t", (w, .015, .010), "goma", (-.008 * s * math.sin(v * 2.8), y, -.163), 0))
    # correas y puntera de goma
    O += [cinta(C, [(.075, -.035, -.115), (.068, .02, -.075), (.045, .070, -.045), (0, .085, -.030), (-.045, .070, -.045), (-.068, .02, -.075), (-.075, -.035, -.115)], .026, .0035, G, paso=.014), cinta(C, [(.08 * math.cos(a), .08 * math.sin(a), -.018) for a in np.linspace(0, TAU, 26, endpoint=False)], .022, .0032, G, True, .028), caja_en(C.pegar([(.055 * s, .060, -.052)])[0], (.75 * s, .5, .6), (0, .7, -.6), (.026, .032, .007), "aluminio_negro", .002)]
    X.poner("pie_" + q, O)

# ================================================================ cuerpo y ropa de la gente ================================================================
def medidas(H=1.75, hombro=.178, cadera=.090, cab=1.0, torso=1.0):
    """Esqueleto de una persona de H metros. cab: escala de la cabeza respecto de la adulta (225 mm)."""
    alto_cab = (.163 + .114) * cab; k = (H - .022 * cab - alto_cab) / (.902 + .115 + .425 * torso); E = dict(torso=(0, 0, .115 * k), cabeza=(0, -.025 * k, .425 * k * torso))
    for q, s in LADOS: E["brazo_" + q] = (hombro * k * s, -.012 * k, .352 * k * torso); E["antebrazo_" + q] = (0, 0, -.285 * k); E["mano_" + q] = (0, 0, -.25 * k); E["muslo_" + q] = (cadera * k * s, 0, -.005 * k); E["pierna_" + q] = (0, 0, -.415 * k); E["pie_" + q] = (0, 0, -.40 * k)
    return k, E
def nueva(nombre, H=1.75, hombro=.178, cadera=.090, cab=1.0, torso=1.0, rasgo=None, baja=0.0):
    """baja: metros que se hunde la cabeza en los hombros (cuello mas corto)."""
    k, E = medidas(H + baja, hombro, cadera, cab, torso); o = O_CAB * cab - (0, 0, baja); R = rasgos(e=cab, o=o, **(rasgo or {})); X = Persona(nombre, E, dict(cabeza=dict(ojos=tuple(o + (0, .080 * cab, 0))), mano_i=dict(agarre=(.030 * k, .004, -.082 * k)), mano_d=dict(agarre=(-.030 * k, .004, -.082 * k)), ao=.09)); X.k = k; X.R = R; X.mm = hombro; return X
def esc(k, filas): return [tuple(x * k if i < 6 else x for i, x in enumerate(f)) for f in filas]
def tramo(L, R0, R1, medio=(), ext=0.0, C=None, kk=.012, off=0.0):
    """Tramo de brazo o pierna: eje de z = 0 a -L con esferas de radio R0 y R1 en las puntas y secciones (t, medio ancho, frente, fondo) en el medio. ext: alarga abajo."""
    C = C or Campo(); F = [(0, R0, R0, R0)] + [(-t * L, *v) for t, *v in medio] + ([(-L, R1, R1, R1)] if not ext else [(-L - ext, R1, R1, R1)]); C.loft(F); C.esfera((0, 0, 0), R0, k=kk)
    if not ext: C.esfera((0, 0, -L), R1, k=kk)
    return C

def zapatilla(X, q, s, k, m1="cuero_blanco", suela="plastico_blanco", piso="goma", m2="algodon_azul", cordon="algodon_blanco", alta=.0, media="algodon_blanco", tris=900):
    """Zapatilla de lona o cuero con suela de goma, puntera, cordones y media."""
    z0 = X.E["pie_d"][2] * 0 - .082 * k; C = Campo(); e = k; K = contorno_suela(.066 * e, .196 * e, .098 * e, .74, .90, -.010 * s * e, 30)
    C.elip((0, -.024 * e, -.036 * e), (.036 * e, .043 * e, .050 * e)); C.elip((-.002 * s * e, .055 * e, -.045 * e), (.039 * e, .085 * e, .040 * e), k=.02); C.elip((-.007 * s * e, .130 * e, -.058 * e), (.0445 * e, .062 * e, .0265 * e), k=.022); C.loft([(-.06 * e, .036 * e, .046 * e, .046 * e), (-.02 * e, .036 * e, .044 * e, .046 * e), ((.004 + alta) * e, .037 * e, .040 * e, .047 * e)], k=.02); C.elip((0, .046 * e, -.006 * e), (.020 * e, .012 * e, .030 * e), k=.008, rot=(38, 0, 0))
    C.cono((0, 0, .03 * e + alta), (0, -.002, -.010), .0325 * e, .031 * e, "-", .003); C.arruga((0, .085 * e, -.03 * e), (.05 * e, .035 * e, .03 * e), (8, 60, 20), .0022, 1, 4 + s); C.plano((0, 0, z0 + .012 * e), (0, 0, -1), "-", .003)
    puntera = [lambda P: P[:, 1] - .142 * e, lambda P: -.040 * e - P[:, 2]]; talon = [lambda P: -.040 * e - P[:, 1], lambda P: P[:, 2] + .055 * e]; franja = [lambda P: .013 * e - np.abs((P[:, 1] - .045 * e) + .55 * (P[:, 2] + .045 * e)), lambda P: np.abs(P[:, 0]) - .026 * e]
    X.poner("pie_" + q, forma(C, .0023, tris, m1, uv_caja(), pinta=[(puntera, suela), (talon, m2), (franja, m2)]))
    X.poner("pie_" + q, capas(K, (0, .06 * e), [(.93, z0), (.985, z0 + .004), (1.0, z0 + .007), (1.0, z0 + .019 * e), (.985, z0 + .026 * e), (.90, z0 + .028 * e)], [piso, piso, suela, suela, suela]), tubo("media", [(0, 0, -.03 * e), (0, 0, .05 * e)], .034 * e, media, 14))
    for i in range(5):   # cordones
        y = (.036 + .0135 * i) * e; z = -.012 * e - .0095 * i * e; w = (.017 + .0012 * i) * e; X.poner("pie_" + q, cinta(C, [(-w, y - .003, z), (0, y + .002, z + .01), (w, y - .003, z)], .0065 * e, .0022, cordon, paso=.009, puntas=False))
    return C
def bota(X, q, s, k, m="cuero_marron", suela="goma", cordon="algodon_mostaza", ojal="laton", tris=640, cana=.030, taco=.012, puntera=None):
    """Bota de trabajo con cana corta, taco, puntera y cordones cruzados."""
    z0 = -.082 * k; e = k; C = Campo(); K = contorno_suela(.070 * e, .200 * e, .105 * e, .78, .92, -.010 * s * e, 26); sg = z0 + .020 * e
    C.elip((0, -.024 * e, -.034 * e), (.039 * e, .046 * e, .054 * e)); C.elip((-.002 * s * e, .055 * e, -.042 * e), (.042 * e, .088 * e, .044 * e), k=.02); C.elip((-.007 * s * e, .134 * e, -.052 * e), (.0475 * e, .064 * e, .034 * e), k=.022); C.loft([(-.06 * e, .040 * e, .048 * e, .050 * e), (-.02 * e, .040 * e, .046 * e, .049 * e), (cana * e, .041 * e, .044 * e, .049 * e)], k=.02); C.elip((0, .046 * e, -.002 * e), (.022 * e, .013 * e, .036 * e), k=.008, rot=(34, 0, 0))
    C.arruga((0, .092 * e, -.02 * e), (.05 * e, .035 * e, .035 * e), (8, 55, 20), .0026, 1, 4 + s); C.arruga((0, .02 * e, .0), (.07 * e, .07 * e, .03 * e), (12, 12, 50), .0022, 1, 6 + s); C.plano((0, 0, sg - .003), (0, 0, -1), "-", .003); P = [([lambda P: P[:, 1] - .125 * e], puntera)] if puntera else []
    X.poner("pie_" + q, forma(C, .0024, tris, m, uv_caja(), pinta=P), capas(K, (0, .06 * e), [(.93, z0 + taco), (.985, z0 + taco + .001), (1.0, sg), (1.0, sg + .010 * e), (.965, sg + .013 * e), (.90, sg + .013 * e)], [suela] * 5))
    for y0, y1, w in ((-.068, .004, .060), (.050, .188, .088)):   # taco y media suela
        t = np.linspace(0, TAU, 18, endpoint=False); c = (y0 + y1) / 2 * e; h = (y1 - y0) / 2 * e; W = np.stack([np.sign(np.sin(t)) * np.abs(np.sin(t)) ** .6 * w / 2 * e - .010 * s * e * (y0 > 0), c + np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .7 * h], 1); X.poner("pie_" + q, capas(W, (0, c), [(.96, z0), (1.0, z0 + .002), (1.0, z0 + taco + .002)], [suela] * 2))
    for i in range(5):   # cordones
        y = (.034 + .0145 * i) * e; z = .012 * e - .0115 * i * e; w = (.016 + .0012 * i) * e; X.poner("pie_" + q, cinta(C, [(-w, y - .003, z), (0, y + .002, z + .01), (w, y - .003, z)], .0055 * e, .0024, cordon, paso=.010, puntas=False))
        if ojal: X.poner("pie_" + q, [aro(p, C.normal([p])[0], [(.0032, 0), (.0032, .0024), (0, .0024)], ojal, 6) for p in C.pegar([(-w * 1.12, y - .004, z), (w * 1.12, y - .004, z)])])
    return C

def pantalon(X, m="jean", costura="jean_osc", sem=0, an=1.0, plg=1.0, bolsillos=True, tris=(1100, 1000, 1000), cinto=None, alto=.15, ruedo=1.0, raya=False, bk=True):
    """Pantalon: cadera, muslos y piernas. an: holgura; plg: profundidad de los pliegues; ruedo: ancho abajo. Devuelve los campos."""
    k = X.k; dx = X.E["muslo_d"][0] - .079 * k; g = lambda *v: [x * an * k for x in v]; r = {}
    C = Campo(); C.loft([(z * k, a * an * k + dx * min(1, max(0, (.12 - z) / .12)), f * an * k, b * an * k) for z, a, f, b in ((-.115, .050, .040, .050), (-.085, .110, .078, .098), (-.045, .160, .094, .112), (0, .166, .098, .114), (.05, .156, .096, .106), (.10, .140, .092, .096), (alto, .134, .088, .090))])
    for q, s in LADOS: C.elip(((.086 * k + dx) * s, 0, -.008 * k), g(.0800, .0845, .0845), k=.03); C.elip(((.068 * k + dx) * s, -.050 * k, -.034 * k), g(.072, .074, .076), k=.03)
    C.arruga((0, .08, -.055), (.12, .06, .06), (9, 9, 30), .0085 * plg, 1, 3 + sem); C.arruga((0, -.10, -.075), (.13, .07, .05), (8, 8, 34), .0075 * plg, 1, 5 + sem); C.surco((0, -.1, -.05), (1, 0, 0), .006, .003); C.arruga((0, 0, 0), (.3, .3, .3), (13, 13, 13), .0025, 0, 5 + sem); r["cadera"] = C
    X.poner("", forma(C, .0036, tris[0], m, uv_cil(.13)))
    if bk: X.poner("", [parche(C, (.072 * k * s, -.13, -.012), (.35 * s, -1, .05), (0, 0, 1), .115 * k, .125 * k, m, .0025, 4, 4, lambda u, v: ((u - .5) * .112 * k * (1 - .10 * (1 - v)), (v - .5) * .125 * k - (.016 * k * (1 - abs(2 * u - 1)) if v < .01 else 0)), uvo=.3) for s in (-1, 1)])
    if cinto:   # cinto con hebilla y presillas
        z = .098 * k; X.poner("", cinta(C, [(.2 * math.cos(a), .15 * math.sin(a), z) for a in np.linspace(0, TAU, 34, endpoint=False)], .034 * k, .0035, cinto, True, .03), [cinta(C, [(x * k, y, z - .024 * k), (x * k, y, z), (x * k, y, z + .024 * k)], .010, .0062, m, paso=.024) for x, y in ((-.085, .2), (.085, .2), (-.10, -.2), (0, -.2), (.10, -.2))]); p = C.pegar([(0, .12, z)])[0]; X.poner("", caja_en(p + (0, .001, 0), (0, 1, 0), (1, 0, 0), (.046 * k, .040 * k, .0065), "laton", .002), caja_en(p + (0, .002, 0), (0, 1, 0), (1, 0, 0), (.030 * k, .025 * k, .0062), cinto, 0))
        if costura: X.poner("", cinta(C, [(.006, .2, .076 * k), (.006, .2, .03 * k), (.004, .2, -.02 * k), (0, .2, -.045 * k)], .005, .0015, costura, paso=.03), [cinta(C, [(x * s * k, .15, z_ * k) for x, z_ in ((.085, .078), (.100, .050), (.128, .028), (.150, .022))], .005, .0015, costura, paso=.03) for s in (-1, 1)])
    for q, s in LADOS:
        dz = dx * s * .5; C = tramo(.415 * k, .0820 * an * k, .0610 * an * k, [(.10, *g(.0835, .0870, .0880), .007 * k * s + dz), (.30, *g(.0800, .0850, .0850), .006 * k * s + dz, .002 * k), (.62, *g(.0690, .0735, .0710), .003 * k * s, .003 * k), (.86, *g(.0620, .0640, .0610), 0, .002 * k)]); C.arruga((0, -.05, -.375 * k), (.10, .07, .085), (7, 7, 30), .0095 * plg, 1, 11 + s + sem); C.arruga((0, .05, -.03), (.12, .08, .09), (6, 6, 24), .0085 * plg, 1, 12 + s + sem, (0, 28 * s, 0)); C.arruga((0, .05, -.40 * k), (.09, .06, .06), (12, 12, 24), .005 * plg, 2, 17 + s + sem); C.arruga((0, 0, -.2), (.2, .2, .3), (9, 9, 6), .0060 * plg, 0, 13 + s + sem)
        X.poner("muslo_" + q, forma(C, .0034, tris[1], m, uv_cil(.075, costura=(-s, 0, 0)))); r["muslo_" + q] = C
        if costura: X.poner("muslo_" + q, cinta(C, [(.1 * s, 0, z) for z in np.linspace(-.05, -.40 * k, 6)], .007, .0012, costura, paso=.05, puntas=False))
        b = an * ruedo; C = tramo(.40 * k, .0597 * an * k, .0545 * b * k, [(.12, *g(.0585, .0590, .0615)), (.30, *g(.0585, .0545, .0690)), (.60, .0560 * b * k, .0530 * b * k, .0610 * b * k), (.85, .0550 * b * k, .0570 * b * k, .0570 * b * k)], ext=-.022 * k); C.cono((0, .006, -.36 * k), (0, .012, -.40 * k), .049 * b * k, .052 * b * k, k=.012); C.arruga((0, .01, -.345 * k), (.12, .12, .085), (6, 6, 34), .0115 * plg, 1, 21 + s + sem); C.arruga((0, -.05, -.06), (.10, .07, .08), (7, 7, 28), .0085 * plg, 1, 24 + s + sem); C.arruga((0, 0, -.2), (.2, .2, .3), (9, 9, 7), .0060 * plg, 0, 23 + s + sem); C.plano((0, .004, -.392 * k), (0, -.06, -1), "-", .004); C.elip((0, .004, -.402 * k), (.047 * b * k, .050 * b * k, .03 * k), "-", .004)
        if raya: C.surco((0, .1, 0), (1, 0, 0), .004, -.003)
        X.poner("pierna_" + q, forma(C, .0034, tris[2], m, uv_cil(.06, costura=(-s, 0, 0)))); r["pierna_" + q] = C
        if costura: X.poner("pierna_" + q, cinta(C, [(.08 * s, 0, z) for z in np.linspace(-.03, -.37 * k, 6)], .007, .0012, costura, paso=.05, puntas=False))
    return r

def manos(X, piel="piel", e=1.0, g=1.0, tris=860, anillo=None):
    k = X.k * e
    for q, s in LADOS:
        C = mano_campo(s, .985 * k, g); C.loft([(-.012, .021 * k, .0285 * k, .0285 * k), (.045, .0225 * k, .0285 * k, .0285 * k)], k=.008); X.poner("mano_" + q, forma(C, .0016, tris, piel, uv_caja(), en=.0008))
        if anillo == q: L = dedos(s, .985 * k)[2]; d = _u(L[0][1] - L[0][0]); X.poner("mano_" + q, girar(toro("an", L[1][0] * 1.02, .0011, "laton", 0, 12, 5), en_marco(L[0][0] * .45 + L[0][1] * .55, d)))
def mangas(X, m, sem=0, an=1.0, plg=1.0, tris=(800, 760), puno="elastico", largo=1.0, boton_m="plastico_blanco", hombro=1.0):
    """Mangas largas: brazo y antebrazo. puno: elastico (buzo, campera) o camisa (con boton). Devuelve los campos."""
    k = X.k; g = lambda *v: [x * an * k for x in v]; r = {}
    for q, s in LADOS:
        C = tramo(.285 * k, .0510 * an * hombro * k, .0510 * an * k, [(.12, *g(.0540, .0585, .0585)), (.5, *g(.0525, .0560, .0560)), (.85, *g(.0510, .0530, .0530))]); C.arruga((0, .04, -.255 * k), (.08, .06, .08), (9, 9, 34), .0095 * plg, 1, 51 + s + sem); C.arruga((0, 0, -.13), (.10, .10, .12), (9, 9, 20), .0075 * plg, 1, 53 + s + sem); C.arruga((0, 0, -.04), (.08, .08, .05), (12, 12, 22), .005 * plg, 1, 54 + s + sem)
        X.poner("brazo_" + q, forma(C, .0032, tris[0], m, uv_cil(.055, costura=(-s, 0, 0)), en=.001)); r["brazo_" + q] = C
        if puno == "elastico": C = tramo(.25 * k, .0505 * an * k, .034 * k, [(.12, *g(.050, .051, .050)), (.45, *g(.046, .048, .047)), (.74, *g(.0415, .043, .043)), (.80, .035 * k, .037 * k, .037 * k), (.92, .0320 * k, .0345 * k, .0345 * k)], ext=.006 * k)
        else: C = tramo(.25 * k, .0505 * an * k, .037 * k, [(.12, *g(.050, .051, .050)), (.45, *g(.045, .047, .046)), (.72, *g(.040, .042, .042)), (.79, .0365 * k, .0390 * k, .0390 * k), (.92, .0355 * k, .0380 * k, .0380 * k)], ext=.012 * k)
        C.arruga((0, .03, -.04), (.08, .06, .06), (9, 9, 34), .0085 * plg, 1, 61 + s + sem); C.arruga((0, 0, -.160 * k), (.08, .08, .050), (8, 8, 42), .0095 * plg, 1, 63 + s + sem); C.surco((0, 0, -.80 * .25 * k), (0, 0, 1), .006, .003); C.elip((0, 0, -.272 * k), (.030 * k, .034 * k, .022 * k), "-", .003)
        X.poner("antebrazo_" + q, forma(C, .0030, tris[1], m, uv_cil(.045, costura=(-s, 0, 0)), en=.001)); r["antebrazo_" + q] = C
        if puno == "camisa": X.poner("antebrazo_" + q, boton(C, (.03 * s, -.04, -.232 * k), boton_m, .0052))
    return r
def antebrazo_piel(k, s, an=1.0):
    C = Campo(); C.loft(esc(k, [(z, x * an, f * an, b * an) for z, x, f, b in ((-.262, .0205, .0280, .0280), (-.235, .0225, .0285, .0285), (-.19, .0290, .0325, .0320), (-.12, .0385, .0400, .0385), (-.06, .0430, .0430, .0420), (0, .0420, .0420, .0430))])); C.esfera((0, 0, 0), .0425 * an * k, k=.01); C.elip((.012 * k * s, .010 * k, -.075 * k), (.032 * an * k, .034 * an * k, .070 * k), k=.015); return C
def brazo_piel(k, s, an=1.0):
    C = Campo(); C.loft(esc(k, [(z, x * an, f * an, b * an) for z, x, f, b in ((-.285, .0395, .0400, .0415), (-.23, .0400, .0425, .0420), (-.14, .0430, .0480, .0450), (-.05, .0460, .0490, .0470), (0, .0460, .0470, .0470))])); C.esfera((0, 0, -.285 * k), .0410 * an * k, k=.01); return C
def al_frente(C, P): P = np.asarray(P, float); return C.rayo(np.column_stack([P[:, 0], np.full(len(P), .4), P[:, 1]]), (0, -1, 0))   # puntos (x, z) apoyados adelante
def entre(w, *mas):
    """Zona |x| < w(P): una funcion por lado, para que el corte sea limpio aunque los triangulos sean grandes."""
    return [lambda P: w(P) - P[:, 0], lambda P: w(P) + P[:, 0], *mas]
def boton(C, p, m="plastico_blanco", r=.0055): p = C.pegar([p], 6)[0]; n = C.normal([p], .002)[0]; return aro(p - n * .0008, n, [(r, 0), (r, .0020), (r * .6, .0026), (0, .0022)], m, 8)
def tapada(S): S = np.asarray(S, float); c0, c1 = S[0].mean(0), S[-1].mean(0); return np.concatenate([np.broadcast_to(c0, (1,) + S.shape[1:]), S, np.broadcast_to(c1, (1,) + S.shape[1:])])
def cuello_camisa(T, k, m, a=.058, b=.058, c=(0, -.024), alto=.032, ala=.030, punta=.030, abre=10, n=26, tris=0):
    """Cuello de camisa apoyado en la tela: banda que sube alrededor del cuello y se dobla hacia afuera, con puntas adelante."""
    A = np.radians(abre + (360 - 2 * abre) * np.arange(n + 1) / n); d = np.stack([np.sin(A), np.cos(A), np.zeros(n + 1)], 1); w = np.minimum(np.arange(n + 1), n - np.arange(n + 1)) / n; p = np.maximum(0, 1 - w / .12); f = np.cos(A); Z = lambda P: T.rayo(np.column_stack([P[:, :2], np.full(len(P), .75)]), (0, 0, -1))[:, 2]
    P0 = np.column_stack([c[0] * k + a * k * d[:, 0], c[1] * k + b * k * d[:, 1], np.zeros(n + 1)]); z0 = np.convolve(np.pad(Z(P0), 2, mode="edge"), np.ones(5) / 5, "valid"); h = alto * k * (1.05 - .22 * f); R1 = (ala + punta * p)[:, None] * k; P1 = P0 + d * R1 * (1, .9, 0) + np.column_stack([np.zeros(n + 1), .010 * k * p, np.zeros(n + 1)]); z1 = np.maximum(Z(P1), z0 + h - (.036 + .040 * p) * k); q = lambda P, z: np.column_stack([P[:, :2], z])
    S = np.stack([q(P0, z0 - .012), q(P0 - d * .001, z0 + h * .5), q(P0 + d * .002, z0 + h), q(P0 + d * .0075, z0 + h - .001), q((P0 * .45 + P1 * .55), (z0 + h) * .45 + z1 * .55 + .006), q(P1, z1 + .0055), q(P1 - d * .002, z1 + .0015), q(P0 + d * .010, z0 + h * .45), q(P0 + d * .008, z0 - .012), q(P0, z0 - .012)], 1); return _tira(tapada(S)[:, ::-1], m, False, "cuello", 50)
def chaleco(X, T, m, camisa, borde=None, bandas=(), mb="reflectante", eng=.0125, bajo=-.108, abre=(.012, .068, .20, .40), tris=1700, sem=12, sisa=.078):
    """Chaleco: la tela T engordada, con sisas y abertura adelante (medio ancho abre[0] que crece abre[1] entre las alturas abre[2] y abre[3])."""
    k = X.k; V = T.copia(); V.engordar(eng); V.plano((0, 0, bajo * k), (0, 0, -1), "-", .004)
    for q, s in LADOS: V.cil((.172 * k * s, -.008 * k, .318 * k), sisa * k, .06 * k, .01, "-", .006, rot=(0, 90, 0), esc=(1.12, .86, 1))
    V.arruga((0, -.05, .05), (.3, .25, .15), (6, 6, 18), .007, 1, sem); w = lambda P: (abre[0] + abre[1] * np.clip((P[:, 2] / k - abre[2]) / (abre[3] - abre[2]), 0, 1)) * k; y = lambda P: P[:, 1] - .015 * k; pinta = [(b, mb) for b in bandas]
    if borde: pinta.append((entre(lambda P: w(P) + .011, y), borde))
    X.poner("torso", podar(forma(V, .0040, tris, m, uv_cil(.16), en=.0012, pinta=pinta + [(entre(w, y), camisa)]), lambda P: np.minimum(w(P) - np.abs(P[:, 0]), y(P)) + .0008)); return V
def placa(p, n, arriba, ancho, alto, m="papel", cal=None, foto=None, grosor=.0022):
    """Tarjeta plana (credencial, etiqueta) con calcomania abajo y foto arriba."""
    n = _u(n); y = np.asarray(arriba, float); y = _u(y - n * (y @ n)); x = np.cross(y, n); p = np.asarray(p, float); O = [caja_en(p, n, x, (ancho, alto, grosor), m, .0006)]
    if foto: O += [caja_en(p + y * alto * .16, n, x, (ancho * .52, alto * .44, grosor + .0005), foto[0], 0), girar(torno("ca", [(ancho * .13, 0), (ancho * .13, grosor + .0009), (0, grosor + .0010)], foto[1], 12), en_marco(p + y * alto * .20, n)), caja_en(p + y * alto * .02, n, x, (ancho * .34, alto * .13, grosor + .0009), foto[2], 0)]
    if cal: h = min(alto * .24, ancho * .86 / B._calco_uv(cal)[4]); w = h * B._calco_uv(cal)[4]; c = p - y * alto * .28 + n * (grosor + .0006); O.append(B._calco_malla(cal, 1, 1, lambda a, b: Vector(c + x * (a - .5) * w + y * (b - .5) * h)))
    return O
def casco_obra(X, R, mt="plastico_blanco", cal=None):
    """Casco de obra: copa con nervios, ala corrida con visera corta y arnes. Devuelve su campo."""
    m = _Mm(R); p, r = m.p, m.r; G = craneo(R, 17); G.elip(p(0, 2, 60), r(86, 104, 76), k=r(24)); o = p(0, 0, 30); n = np.array((0, math.sin(INC), -math.cos(INC))); G.plano(o, n, "-", r(3)); G.copa = G.copia(); G.cadena([p(0, 76, 82), p(0, 40, 121), p(0, -10, 130), p(0, -60, 117), p(0, -94, 78)], r(12, 14, 14, 14, 12), "+", r(8), r(4))
    for s in (-1, 1): G.cadena([p(26 * s, 66, 90), p(28 * s, 30, 124), p(28 * s, -20, 130), p(26 * s, -66, 108)], r(5, 6, 6, 5), "+", r(5), r(4))
    X.poner("cabeza", forma(G, .0030, 1100, mt, uv_caja(), en=.0010)); A = np.arange(40) * TAU / 40; d = _u(np.stack([np.sin(A), np.cos(A), np.tan(INC) * np.cos(A)], 1)); b = G.copa.salir(np.broadcast_to(o + (0, 0, m.r(5)), d.shape), d) - d * m.r(2); L = m.r(1) * (11 + 40 * np.maximum(0, np.cos(A)) ** 1.6); h = d * (1, 1, 0)
    q = lambda w, dz: b + h * (L * w)[:, None] + np.array((0, 0, 1.)) * (dz * m.e - m.e * 9 * w ** 2 * np.maximum(0, np.cos(A)) + np.tan(INC) * np.cos(A) * L * w)[:, None] * (1, 1, 1); S = np.stack([q(0, 2.5), q(.5, 1.8), q(1, 1.0), q(1.03, -1.2), q(.98, -2.4), q(.5, -1.6), q(0, -1.2)], 1); X.poner("cabeza", _tira(np.concatenate([S, S[:, :1]], 1)[::-1], mt, True, "ala", 45))
    if cal: X.poner("cabeza", calco_en(G.copa, cal, p(0, 100, 74), (0, 1, .15), (0, 0, 1), .036 * R["e"], sep=.0016))
    return G
def abanico(C, filas, nc, mats, patron, rad=.1, centro=(0, 0), dv=None, en=.0012, nombre="abanico"):
    """Malla regular en abanico alrededor del eje Z (para telas a cuadros): filas = [(z, elevacion en grados)...] de abajo hacia arriba; patron(i, j) -> material."""
    A = np.arange(nc) * TAU / nc; E = np.radians([e for _, e in filas]); ne = len(E); D = np.stack([np.cos(E)[:, None] * np.cos(A), np.cos(E)[:, None] * np.sin(A), np.broadcast_to(np.sin(E)[:, None], (ne, nc))], -1); O = np.zeros(D.shape); O[..., 0], O[..., 1] = centro; O[..., 2] = np.array([z for z, _ in filas])[:, None]
    P = C.salir(O.reshape(-1, 3), D.reshape(-1, 3), .5).reshape(ne, nc, 3); M = np.array([[patron(i, j) for j in range(nc)] for i in range(ne - 1)]); du = rad * TAU / nc; dv = dv or du
    def armar(fi, co, margen=None):   # filas y columnas que quedan
        n, m = len(fi), len(co); V = P[fi][:, co].reshape(-1, 3); I, J = np.meshgrid(np.arange(n - 1), np.arange(m), indexing="ij"); I, J = I.reshape(-1), J.reshape(-1); K = (J + 1) % m; F = np.stack([I * m + J, I * m + K, (I + 1) * m + K, (I + 1) * m + J], 1); x0, x1, y0, y1 = co[J] * du, np.append(co, nc)[J + 1] * du, fi[I] * dv, fi[I + 1] * dv; uv = np.stack([np.stack([x0, y0], -1), np.stack([x1, y0], -1), np.stack([x1, y1], -1), np.stack([x0, y1], -1)], 1); N = C.normal(V, en)
        if margen is not None: V = V - N * _meter(C, V, np.concatenate([F[:, (0, 1, 2)], F[:, (0, 2, 3)]]), N, margen)[:, None]
        return rapido(nombre, V, F, mats, M[fi[I], co[J]], uv, N)
    def liviana(r, margen):
        bf = np.nonzero((M[1:] != M[:-1]).any(1))[0] + 1; bc = np.nonzero((M != np.roll(M, 1, 1)).any(0))[0]; paso = 2 if r > .4 else 4 if r > .15 else ne; fi = np.unique(np.concatenate([[0, ne - 1], bf, np.arange(0, ne, paso)])); co = bc if len(bc) else np.unique(np.round(np.linspace(0, nc, max(8, round(nc * r ** .55)), endpoint=False)).astype(int)); return armar(fi, co, margen)
    return con_receta(armar(np.arange(ne), np.arange(nc)), C, liviana)
def visera(X, C, o, inc, largo, r0, caida, m, abre=66, grosor=3.2, nu=18, nv=5, hueso="cabeza", e=.001, sub=0.0, afina=.55):
    """Visera curva que sale del borde del campo C. largo(t) con t de -1 a 1, en mm."""
    S = np.zeros((nu + 1, nv + 1, 3))
    for i in range(nu + 1):
        t = -1 + 2 * i / nu; a = math.radians(abre) * t; d = _u(np.array((math.sin(a), math.cos(a), math.sin(inc) * math.cos(a) + sub))); b = C.salir([o], [d])[0] - d * e * r0; L = e * largo * max(0, math.cos(t * math.pi / 2)) ** afina
        for j in range(nv + 1): w = j / nv; S[i, j] = b + np.array((math.sin(a) * .20 * (1 - t * t * .4), .98, .0)) * L * w + np.array((0, 0, 1.)) * (-e * 15 * (t * t) * (.35 + .65 * w) - e * caida * w * w * (1 - t * t) + math.tan(inc) * L * w * .35)
    th = np.array((0, 0, e * grosor / 2)); X.poner(hueso, _tira(np.concatenate([S + th, S[:, ::-1] - th], 1)[::-1], m, False, "visera", 50))
def lentes(X, mt="plastico_negro", forma_="redondo", ancho=48, alto=40, r=1.5, vid="vidrio", y=101, dz=-3):
    """Anteojos: aros, puente, patillas y cristales."""
    R = X.R; m = _Mm(R); O = []
    for s in (-1, 1):
        c = np.array((33.5 * s, y, dz)); t = np.linspace(0, TAU, 20, endpoint=False); n = 2.0 if forma_ == "redondo" else 3.4; cu = lambda f, x: np.sign(f) * np.abs(f) ** (2 / n) * x; x, z = cu(np.cos(t), ancho / 2), cu(np.sin(t), alto / 2); P = np.stack([c[0] + x, c[1] - .0042 * (x * s + 8) ** 2 * (x * s > -8) - .10 * (z < 0) * -z, c[2] + z], 1); Q = np.array([m.p(*p) for p in P]); O.append(tubo("aro", Q.tolist(), m.r(r), mt, 6, cerrado=True)); V = np.concatenate([Q, [Q.mean(0) + (0, m.r(1.2), 0)]]); O.append(rapido("cristal", V, [(20, (i + 1) % 20, i) for i in range(20)], vid, None, None, None, 80))
        e = P[np.argmax(P[:, 0] * s + P[:, 2] * .25)]; O += [tubo("pat", [m.p(*(e + (0, 1, 1))).tolist(), m.p(e[0] + 7 * s, e[1] - 6, e[2] + 1).tolist(), m.p(75 * s, 30, 6).tolist(), m.p(73.5 * s, -6, 6).tolist(), m.p(71 * s, -22, -12).tolist()], m.r(1.5), mt, 5, .012, seg=2)]
    O.append(tubo("pu", [m.p(-33.5 + ancho / 2 - 1, y - 1, dz + 6).tolist(), m.p(0, y + 3.5, dz + 9).tolist(), m.p(33.5 - ancho / 2 + 1, y - 1, dz + 6).tolist()], m.r(1.5), mt, 6, .010, seg=2)); X.poner("cabeza", O)
def dir_pelo(az, t): a, b = math.radians(az), math.radians(t); return np.array((math.sin(b) * math.sin(a), math.sin(b) * math.cos(a), math.cos(b)))
LINEA_PELO = ([0, 30, 50, 70, 90, 120, 150, 180], [66, 68, 80, 92, 101, 113, 128, 134])   # donde nace el pelo: azimut -> angulo desde la coronilla
def peinado_a(H, R, destino, azs, vol=9, gr=8, k=3.5, sem=1, n=6, linea=LINEA_PELO, orejas=True):
    """Mechas que van desde el nacimiento del pelo hasta un punto (rodete, cola)."""
    m = _Mm(R); S = craneo(R, 0); co = m.p(*C_CRA); rg = random.Random(sem); d1 = dir_pelo(*destino)
    for az in azs:
        az = az + rg.uniform(-3, 3); a = abs((az + 180) % 360 - 180); d0 = dir_pelo(az, np.interp(a, *linea)); w = math.acos(max(-1, min(1, d0 @ d1))); g = gr * rg.uniform(.85, 1.15); D = np.array([(d0 * math.sin((1 - t) * w) + d1 * math.sin(t * w)) / math.sin(w) for t in np.linspace(0, 1, n)]); Q = S.salir([co] * n, D, .2); N = S.normal(Q); f = np.array([.45, .9, 1.05, 1.0, .95, .85])[:n]; v = np.interp(np.linspace(0, 1, n), [0, .25, 1], [.35, 1, 1]); H.cadena([Q[i] + N[i] * m.e * (vol * v[i] - g * f[i] * .75) for i in range(n)], [m.e * g * x for x in f], "+", m.e * k, m.e * 6)
    return H
def barba(R, C, alto=5, bigote=True, k=4, quijada=True):
    """Campo de barba corta: la piel engordada, limitada a mandibula, menton y bigote."""
    m = _Mm(R); p, r = m.p, m.r; B_ = C.copia(); B_.engordar(r(alto)); Z = Campo(); J = R["mand"]
    for s in (-1, 1) if quijada else (): Z.cadena([p(66 * s, 4, 6), p(62 * J * s, 8, -28), p(52 * J * s, 20, -66), p(34 * J * s, 58, -88), p(0, 84, -98)], r(13, 17, 22, 24, 26), k=r(6), kk=r(8)); Z.cadena([p(27 * s, 82, -84), p(29 * s, 82, -66), p(22 * s, 92, -56)], r(9, 7.5, 6), k=r(6), kk=r(4))
    if bigote: a = 1 if quijada else 1.35; Z.cadena([p(-23 * a, 92 - 24 * (a - 1), -58 - 20 * (a - 1)), p(-10 * a, 100, -53.5), p(10 * a, 100, -53.5), p(23 * a, 92 - 24 * (a - 1), -58 - 20 * (a - 1))], r(6.5, 7.5, 7.5, 6.5), k=r(4), kk=r(4))
    Z.elip(p(0, 100, -68.5), r(24 * R["boca"], 22, 7.5), "-", r(3)); B_.mas(Z, "&", r(k)); B_.arruga(p(0, 50, -70), r(90, 80, 70), (170, 170, 70), r(2.2), 0, 7); return B_

INC = math.radians(10.5)   # inclinacion del borde de las gorras
def bajo_gorra(H, G, R, holgura=1.6):
    """Aplasta el pelo para que quede dentro de la gorra por encima del borde."""
    m = _Mm(R); Z = Campo(); G = G.copa; Z.caja(m.p(0, 0, 27) + np.array((0, -math.sin(INC), math.cos(INC))) * m.r(150), (m.r(150),) * 3, rot=(math.degrees(INC), 0, 0)); g = G.copia(); g.engordar(-m.r(holgura)); Z.mas(g, "-", m.r(2)); return H.mas(Z, "-", m.r(2))
def gorra(X, R, mt, cal=None, vis=None, alto=1.0):
    """Gorra de visera con costuras y boton. Devuelve su campo."""
    m = _Mm(R); p, r = m.p, m.r; G = craneo(R, 9.5); G.elip(p(0, 26, 62), r(68, 66, 62 * alto), k=r(20)); inc = INC; o = p(0, 0, 27); n = np.array((0, math.sin(inc), -math.cos(inc))); G.plano(o, n, "-", r(3))
    G0 = G.copia(); G.copa = G0; G.elip(p(0, -112, 36), r(27, 34, 21), "-", r(2)); S0 = craneo(R, 9.0); X.poner("cabeza", cinta(S0, [p(x, -100, 23 - abs(x) * .02) for x in (-32, -16, 0, 16, 32)], r(11), r(2.2), vis or mt, paso=r(9)), caja_en(S0.pegar([p(9, -110, 23)])[0], (.08, -1, -.1), (1, 0, 0), (r(13), r(14), r(3.6)), "plastico_negro", r(1)))
    for a in (0, 60, 120): b = math.radians(a); G.surco(p(0, 4, 0), (math.cos(b), math.sin(b), 0), r(3.0), r(1.1))
    G.arruga(p(0, -40, 90), r(90, 70, 60), (18, 18, 24), r(2.2), 1, 3); X.poner("cabeza", forma(G, .0026, 860, mt, uv_cil(.085 * R["e"], m.p(0, 0, 0)), en=.0009)); top = G.salir([p(0, 4, 40)], [(0, 0, 1)])[0]; X.poner("cabeza", aro(top - (0, 0, .001), (0, 0, 1), [(.0075, 0), (.0065, .003), (0, .0042)], mt, 10))
    # visera
    nu, nv = 18, 5; S = np.zeros((nu + 1, nv + 1, 3)); y = _u((0, math.cos(inc), math.sin(inc)))
    for i in range(nu + 1):
        t = -1 + 2 * i / nu; a = t * 1.16; d = _u(np.array((math.sin(a), math.cos(a), math.sin(inc) * math.cos(a) + .035))); b = G.salir([o + np.array((0, 0, m.e * 4))], [d])[0] - d * m.r(3); L = m.r(74) * max(0, math.cos(t * math.pi / 2)) ** .55
        for j in range(nv + 1): w = j / nv; S[i, j] = b + np.array((math.sin(a) * .20 * (1 - t * t * .4), .98, .0)) * L * w + np.array((0, 0, 1.)) * (-m.r(15) * (t * t) * (.35 + .65 * w) - m.r(13) * w * w * (1 - t * t) + math.tan(inc) * L * w * .35)
    th = np.array((0, 0, m.r(1.6))); sec = np.concatenate([S + th, S[:, ::-1] - th], 1); X.poner("cabeza", _tira(sec[::-1], vis or mt, False, "visera", 50))
    if cal: X.poner("cabeza", calco_en(G, cal, p(0, 90, 74), (0, 1, .25), (0, 0, 1), .044 * R["e"], sep=.0014))
    return G

# ================================================================ VECINO A: el protagonista en el patio ================================================================
def vecino_a():
    X = nueva("vecino_a", 1.68, .160, .079, .995, rasgo=dict(mand=.93, menton=.88, ceja=.85, nariz=.92, mejilla=1.06, ojo=1.10, cuello=.80)); k = X.k; BZ = "algodon_rojo"
    pantalon(X, "jean", "jean_osc")
    for q, s in LADOS: zapatilla(X, q, s, k, tris=560)
    # ------------------------------------------------------------ buzo
    T = Campo(); T.loft(esc(k, [(-.130, .170, .120, .138, 0, 0, 2.4), (-.092, .186, .138, .151, 0, 0, 2.4), (-.045, .181, .133, .142, 0, 0, 2.2), (.02, .168, .124, .125), (.12, .162, .124, .121), (.22, .164, .124, .126), (.30, .160, .112, .124), (.355, .142, .086, .108), (.395, .104, .068, .088, 0, -.012), (.435, .064, .056, .066, 0, -.022)]))
    for q, s in LADOS: T.cono((.048 * k * s, -.020 * k, .406 * k), (.138 * k * s, -.012 * k, .358 * k), .048 * k, .052 * k, k=.04)
    T.arruga((0, .05, -.055 * k), (.22, .16, .035), (6, 6, 40), .007, 1, 2); T.arruga((0, -.08, -.035 * k), (.20, .12, .055), (6, 6, 32), .009, 1, 9); T.arruga((0, 0, .02), (.20, .2, .10), (9, 9, 22), .006, 1, 31)
    for q, s in LADOS: T.arruga((.145 * k * s, .03, .27 * k), (.06, .10, .09), (18, 12, 26), .007, 1, 33 + s)
    T.arruga((0, 0, .15), (.3, .3, .3), (11, 11, 9), .005, 0, 6); T.surco((0, 0, -.086 * k), (0, 0, 1), .007, .006)
    # capucha caida
    T.cadena([(-.040 * k, .070 * k, .372 * k), (-.066 * k, .040 * k, .400 * k), (-.080 * k, -.020 * k, .424 * k), (-.062 * k, -.082 * k, .432 * k), (0, -.110 * k, .428 * k), (.062 * k, -.082 * k, .432 * k), (.080 * k, -.020 * k, .424 * k), (.066 * k, .040 * k, .400 * k), (.040 * k, .070 * k, .372 * k)], [x * k for x in (.013, .019, .025, .030, .031, .030, .025, .019, .013)], "+", .014, .03)
    T.elip((0, -.122 * k, .345 * k), (.112 * k, .046 * k, .088 * k), k=.03, rot=(-12, 0, 0)); T.elip((0, -.145 * k, .290 * k), (.060 * k, .034 * k, .050 * k), k=.03, rot=(-14, 0, 0))
    T.arruga((0, -.14, .33 * k), (.13, .06, .08), (9, 7, 24), .008, 1, 41); T.elip((0, -.060 * k, .458 * k), (.058 * k, .055 * k, .038 * k), "-", .010)
    X.poner("torso", forma(T, .0040, 2700, BZ, uv_cil(.15), en=.0012))
    bol = lambda u, v: ((u - .5) * k * (.250 - .085 * max(0, (v - .35) / .65)), (v - .5) * .140 * k); X.poner("torso", parche(T, (0, .12, -.012 * k), (0, 1, 0), (0, 0, 1), .25 * k, .14 * k, BZ, .0065, 8, 5, bol, uvo=.2)); T2 = T.copia(); T2.engordar(.0055); X.poner("torso", [cinta(T2, [(s * k * (.118 - .040 * w), .2, (-.012 - .070 + .051 + .086 * w) * k) for w in (.02, .5, .98)], .0075, .0022, "algodon_bordo", paso=.03) for s in (-1, 1)])
    X.poner("torso", calco_en(T, "peg_cohete", (0, .12, .215 * k), (0, 1, .1), (0, 0, 1), .085, sep=.0014), calco_en(T, "peg_club", (0, -.13, .120 * k), (0, -1, 0), (0, 0, 1), .235 / B._calco_uv("peg_club")[4], sep=.0016, nu=10))
    for s in (-1, 1): P = T.pegar([(.030 * s * k, .11, .368 * k), (.036 * s * k, .13, .33 * k), (.040 * s * k, .13, .28 * k), (.041 * s * k, .13, .235 * k)], 6); X.poner("torso", tubo("cordon", (P + T.normal(P, .002) * .003).tolist(), .0026, "algodon_blanco", 6, .02, seg=2), aro(P[0] + T.normal(P[:1])[0] * .001, T.normal(P[:1])[0], [(.0055, 0), (.0055, .0015), (.003, .0018)], "aluminio", 10))
    mangas(X, BZ); manos(X, e=.97)
    # ------------------------------------------------------------ cabeza con gorra
    R = X.R; m = _Mm(R); G = gorra(X, R, "algodon_azul", "peg_estrella"); H = mechas(R, [(118, 242, 50, 100, 15, 8.5, 56, 18), (74, 118, 50, 100, 6, 7.5, 24, 3), (242, 286, 50, 100, 6, 7.5, 24, 3), (40, 74, 50, 96, 4, 6.5, 26, 9, 8), (286, 320, 50, 96, 4, 6.5, 26, 9, -8)], 8.0, 3.5, 3); bajo_gorra(H, G, R); po = forma(H, .0024, 1300, "pelo_castano", uv_mechas(m.p(*C_CRA)), en=.0009); podar(po, lambda P: -G(P) - .012)
    ta = Campo(); ta.mas(G); ta.mas(H); X.poner("cabeza", po, piel_cabeza(R, "piel", tris=3500, fuera=ta), ojos(R), cejas(cabeza_campo(R, False)[0], R)); return X

# ================================================================ VECINO B: senora mayor con delantal de jardin ================================================================
def vecino_b():
    X = nueva("vecino_b", 1.61, .157, .085, .985, rasgo=dict(ancho=1.02, mand=.97, menton=.92, ceja=.8, nariz=1.04, nariz_a=1.06, labio=.66, mejilla=1.08, ojo=1.02, edad=1.15, cuello=.86, sonrisa=1.7, tilt=2)); k = X.k; X.E["cabeza"] = (0, -.008 * k, .418 * k); BL, CO, DE = "algodon_blanco", "algodon_bordo", "algodon_verde"
    P = pantalon(X, "gabardina", None, 100, 1.04, .8, bk=False, tris=(900, 800, 800), raya=True)
    for q, s in LADOS: bota(X, q, s, k * .98, "cuero_marron", "goma", "cuero_marron", None, 480, .004, .008)
    # blusa y saco de punto
    T = Campo(); T.loft(esc(k, [(-.135, .180, .122, .142), (-.10, .186, .130, .150), (-.02, .176, .130, .138), (.06, .164, .128, .128), (.14, .160, .126, .128), (.22, .162, .124, .136), (.30, .156, .108, .136), (.355, .136, .084, .118, 0, -.004), (.392, .100, .066, .094, 0, -.010), (.428, .062, .054, .064, 0, -.012)]))
    for q, s in LADOS: T.cono((.046 * k * s, -.016 * k, .402 * k), (.134 * k * s, -.010 * k, .358 * k), .046 * k, .050 * k, k=.04); T.elip((.064 * k * s, .088 * k, .190 * k), (.066 * k, .056 * k, .066 * k), k=.04)
    T.arruga((0, .02, -.08 * k), (.22, .20, .05), (6, 6, 34), .006, 1, 2); T.arruga((0, 0, .15), (.3, .3, .3), (11, 11, 9), .004, 0, 6); T.arruga((0, .06, .09 * k), (.20, .12, .06), (7, 7, 26), .006, 1, 3)
    for q, s in LADOS: T.arruga((.142 * k * s, .03, .27 * k), (.05, .10, .08), (18, 12, 26), .005, 1, 33 + s)
    esc_v = entre(lambda P: .060 * k * np.clip((P[:, 2] - .185 * k) / (.24 * k), 0, 1) ** .8 + .001, lambda P: P[:, 1] - .01 * k); X.poner("torso", forma(T, .0040, 2000, CO, uv_cil(.15), en=.0012, pinta=[(esc_v, BL)]), cuello_camisa(T, k, BL, .058, .056, (0, -.014), .026, .028, .022))
    X.poner("torso", cinta(T, [(0, .2, z * k) for z in (.18, .08, -.02, -.12)], .022, .0025, CO, paso=.03), [boton(T, (0, .2, z * k), "laton", .0062) for z in (.165, .10, .035, -.03, -.095)])
    # delantal: pechera, tiras, bolsillo y falda partida que acompana a las piernas
    T2 = T.copia(); T2.engordar(.003); X.poner("torso", parche(T2, (0, .14, .125 * k), (0, 1, 0), (0, 0, 1), .205 * k, .230 * k, DE, .0040, 8, 7, lambda u, v: ((u - .5) * .205 * k * (1.12 - .24 * v), (v - .5) * .230 * k)), cinta(T2, [(.18 * math.cos(a), .16 * math.sin(a), .012 * k) for a in np.linspace(0, TAU, 36, endpoint=False)], .026, .0052, DE, True, .035), parche(T2, (0, .15, -.062 * k), (0, 1, 0), (0, 0, 1), .29 * k, .150 * k, DE, .0040, 10, 5)); X.poner("torso", [cinta(T2, [(.082 * s * k, .15, .235 * k), (.080 * s * k, .10, .32 * k), (.070 * s * k, .02, .40 * k), (.052 * s * k, -.08, .41 * k), (0, -.12, .395 * k)], .018, .0036, DE, paso=.025, puntas=False) for s in (-1, 1)], parche(T2, (0, .14, .17 * k), (0, 1, 0), (0, 0, 1), .100 * k, .070 * k, DE, .0075, 4, 3), calco_en(T2, "peg_corazon", (0, .15, .170 * k), (0, 1, .05), (0, 0, 1), .038, sep=.0092))
    p = T2.pegar([(0, -.15, .012 * k)])[0]; X.poner("torso", [tubo("mo", [(p + (0, -.004, 0)).tolist(), (p + (.030 * s, -.022, .018)).tolist(), (p + (.058 * s, -.012, .004)).tolist(), (p + (.034 * s, -.014, -.014)).tolist(), (p + (0, -.006, 0)).tolist()], .0055, DE, 6, .012, seg=2) for s in (-1, 1)], [tubo("mo", [(p + (0, -.006, 0)).tolist(), (p + (.016 * s, -.016, -.05)).tolist(), (p + (.026 * s, -.010, -.115 - .02 * s)).tolist()], .0050, DE, 6, .02, seg=2) for s in (-1, 1)], girar(esfera("n", .011, DE, (0, 0, 0), 8), en_marco(p + (0, -.008, 0))))
    C = P["cadera"].copia(); C.engordar(.004); X.poner("", parche(C, (0, .15, .015 * k), (0, 1, 0), (0, 0, 1), .32 * k, .200 * k, DE, .0060, 10, 5))
    for q, s in LADOS:
        C = P["muslo_" + q].copia(); C.engordar(.005); X.poner("muslo_" + q, parche(C, (-.004 * s, .12, -.135 * k), (.06 * s, 1, 0), (0, 0, 1), .176 * k, .275 * k, DE, .0060, 8, 7))
        if s > 0: X.poner("muslo_" + q, parche(C, (.02, .12, -.140 * k), (.22, 1, 0), (0, 0, 1), .115 * k, .120 * k, DE, .0150, 5, 4), girar(torno("pa", [(0, 0), (.0085, .002), (.0105, .03), (.0085, .07), (.0105, .095), (.007, .103), (0, .104)], "plastico_rojo", 10, suave=50), en_marco(C.pegar([(.028, .12, -.105 * k)])[0] + (0, .010, 0), (.12, .16, 1))))
    mangas(X, CO, 100, .97, .85, (700, 620)); manos(X, "piel_clara", .95, tris=800, anillo="i")
    # rodete canoso, anteojos y aros
    R = X.R; m = _Mm(R); H = craneo(R, 3.0); H.elip(m.p(0, 118, -30), m.r(88, 70, 92), "-", m.r(4)); H.plano(m.p(0, -60, -28), (0, .35, -1), "-", m.r(4)); peinado_a(H, R, (180, 50), list(np.linspace(-168, 168, 30)), 10, 9.5, 3.5, 5); c = m.p(0, -92, 92); H.elip(c, m.r(35, 25, 31), k=m.r(5), rot=(-35, 0, 0))
    for i in range(5): t = i * TAU / 5; H.cadena([c + m.e * np.array((30 * math.cos(t + a) * f, -14 - 9 * (1 - f) + 6 * math.sin(t + a) * f, 26 * math.sin(t + a) * f - 4)) for a, f in ((0, 1), (.7, .85), (1.4, .60), (2.2, .30))], m.r(6.5, 7.5, 7, 5), k=m.r(3), kk=m.r(4))
    H.arruga(m.p(0, 0, 40), m.r(120, 120, 120), (70, 70, 26), m.r(1.4), 0, 5); po = forma(H, .0024, 1500, "pelo_canoso", uv_mechas(c, (0, -.7, .7), .09, (0, 1, 0)), en=.0009); ta = Campo(); ta.mas(H); X.poner("cabeza", po, piel_cabeza(R, "piel_clara", tris=3900, fuera=ta), ojos(R, "iris_claro", .7), cejas(cabeza_campo(R, False)[0], R, "pelo_canoso")); lentes(X, "laton", "redondo", 47, 42, 1.3); X.poner("cabeza", [girar(esfera("a", m.r(3.2), "plastico_blanco", (0, 0, 0), 8), en_marco(m.p(74 * s, -2, -44))) for s in (-1, 1)]); return X

# ================================================================ VECINO C: chico del barrio (el juego lo achica a 0,72) ================================================================
NICO = dict(mand=.97, menton=.95, ceja=.92, nariz=.98, nariz_a=1.0, puente=.94, labio=.68, boca=1.0, mejilla=1.02, ojo=1.09, cuello=.94, nuez=.6, sonrisa=1.7, cejas_g=1.05)
def vecino_c():
    X = nueva("vecino_c", 1.80, .146, .070, 1.27, rasgo=NICO | dict(ancho=1.03, mand=.84, menton=.72, ceja=.55, nariz=.74, nariz_a=.90, puente=.76, labio=.66, boca=.86, mejilla=1.13, pomulo=.95, ojo=1.24, cuello=.62, nuez=0, cz=.89, oreja=.98, cejas_g=.72, cejas_z=2.0, sonrisa=2.0), baja=.038); k = X.k; TE = ["algodon_blanco", "algodon_azul"]; PI = "piel_media"
    P = pantalon(X, "jean", "jean_osc", 300, .90, 1.1, tris=(900, 800, 800), ruedo=1.02)
    for q, s in LADOS: zapatilla(X, q, s, k * 1.02, "algodon_rojo", "plastico_blanco", "goma", "algodon_blanco", "algodon_blanco", tris=560)
    X.poner("pierna_i", parche(P["pierna_i"], (0, .1, -.050), (0, 1, .02), (0, 0, 1), .080 * k, .095 * k, "algodon_rojo", .0030, 4, 4))   # rodillera cosida
    # remera a rayas
    T = Campo(); T.loft(esc(k, [(-.150, .160, .112, .128), (-.09, .162, .120, .130), (0, .150, .120, .114), (.10, .146, .118, .110), (.20, .149, .114, .114), (.29, .144, .102, .112), (.345, .124, .078, .098), (.385, .088, .062, .078, 0, -.010), (.42, .062, .054, .062, 0, -.018)]))
    for q, s in LADOS: T.cono((.046 * k * s, -.018 * k, .398 * k), (.122 * k * s, -.012 * k, .354 * k), .044 * k, .046 * k, k=.04)
    T.arruga((0, 0, -.07 * k), (.22, .20, .08), (5, 5, 20), .011, 1, 2); T.arruga((0, 0, .12), (.25, .25, .15), (6, 6, 12), .007, 1, 8)
    for q, s in LADOS: T.arruga((.13 * k * s, .03, .26 * k), (.07, .11, .10), (12, 9, 20), .008, 1, 33 + s)
    ce = .0205 * k; ra = lambda i, j: int(i % 4 == 3); F = [(-.146 * k, e) for e in (-82, -50, -22)] + [(-.146 * k + ce * i, 0) for i in range(22)]; F += [(F[-1][0], e) for e in (5, 10.5, 17, 24, 32, 41, 51, 63, 78)]; X.poner("torso", abanico(T, F, 38, TE, ra, .15 * k, (0, -.005 * k), ce))
    X.poner("torso", cinta(T, [(.071 * k * math.sin(a), -.018 * k + .068 * k * math.cos(a), .43 * k) for a in np.linspace(0, TAU, 28, endpoint=False)], .017 * k, .0036, "algodon_azul", True, .018), calco_en(T, "peg_cohete", (0, .13, .200 * k), (0, 1, .05), (0, 0, 1), .125, sep=.003))
    for q, s in LADOS:
        C = Campo(); C.loft(esc(k, [(-.20, .0530, .0570, .0570), (-.165, .0520, .0560, .0560), (-.10, .0500, .0540, .0540), (-.04, .0480, .0520, .0520), (0, .0465, .0480, .0480)])); C.esfera((0, 0, 0), .0465 * k, k=.012); C.arruga((0, 0, -.10), (.10, .10, .08), (8, 8, 20), .008, 1, 53 + s); F = [(-.160 * k + ce * i, 0) for i in range(8)] + [(0, e) for e in (20, 42, 64, 82)]
        X.poner("brazo_" + q, abanico(C, F, 16, TE, ra, .05 * k, (0, 0), ce), rapido("dobl", np.concatenate([C.salir([(0, 0, -.160 * k)] * 16, np.stack([np.cos(np.arange(16) * TAU / 16), np.sin(np.arange(16) * TAU / 16), np.zeros(16)], 1)), np.stack([.036 * k * np.cos(np.arange(16) * TAU / 16), .038 * k * np.sin(np.arange(16) * TAU / 16), np.full(16, -.140 * k)], 1)]), [(j, j + 16, (j + 1) % 16 + 16, (j + 1) % 16) for j in range(16)], "algodon_azul"), forma(brazo_piel(k, s, .86), .0030, 420, PI, uv_caja(), hi=(1, 1, -.09 * k))); X.poner("antebrazo_" + q, forma(antebrazo_piel(k, s, .86), .0030, 420, PI, uv_caja()))
    manos(X, PI, .94, tris=760)
    # mochila
    M = Campo(); M.caja((0, -.178 * k, .185 * k), (.122 * k, .062 * k, .168 * k), .050 * k); M.elip((0, -.215 * k, .20 * k), (.10 * k, .050 * k, .15 * k), k=.03); M.abrir(); M.caja((0, -.245 * k, .105 * k), (.092 * k, .040 * k, .072 * k), .026 * k); M.cerrar("+", .006); M.arruga((0, -.2, .15), (.2, .15, .25), (9, 9, 12), .006, 1, 4); M.surco((0, -.2, .275 * k), (0, .25, 1), .006, .005); MO = "nylon_naranja"
    X.poner("torso", forma(M, .0045, 900, MO, uv_caja(), en=.0014), [cinta(M, [(x * k, -.40, (.262 - .10 * abs(x / .12) ** 3) * k) for x in np.linspace(-.115, .115, 9)], .009, .003, "plastico_negro", paso=.03), cinta(M, [(x * k, -.40, .168 * k) for x in np.linspace(-.075, .075, 5)], .008, .003, "plastico_negro", paso=.03)], tubo("as", [(-.03 * k, -.165 * k, .345 * k), (-.026 * k, -.17 * k, .385 * k), (.026 * k, -.17 * k, .385 * k), (.03 * k, -.165 * k, .345 * k)], .006, "plastico_negro", 6, .012, seg=2), calco_en(M, "peg_planeta", (0, -.40, .105 * k), (0, -1, 0), (0, 0, 1), .105, sep=.002))
    X.poner("torso", [cinta(T, [(.070 * s * k, -.16, .325 * k), (.085 * s * k, -.09, .39 * k), (.094 * s * k, -.01, .42 * k), (.100 * s * k, .07, .37 * k), (.103 * s * k, .13, .27 * k), (.112 * s * k, .12, .15 * k), (.140 * s * k, .05, .05 * k), (.135 * s * k, -.06, .03 * k)], .036 * k, .007, MO, paso=.028) for s in (-1, 1)])
    # cabeza: pelo revuelto
    R = X.R; H = pelo_corto(R, 1.12, 2.2, 11, 1.3); po = forma(H, .0030, 2500, "pelo_negro", uv_mechas(_Mm(R).p(0, -30, 60)), en=.0010); ta = Campo(); ta.mas(H); X.poner("cabeza", po, piel_cabeza(R, PI, tris=3900, fuera=ta, h=.0021), ojos(R, pestana=.8), cejas(cabeza_campo(R, False)[0], R, "pelo_negro")); return X

# ================================================================ VECINO D: gorra y chaleco del club ================================================================
SOFI = dict(ancho=.98, mand=.90, menton=.87, ceja=.66, nariz=.90, nariz_a=.92, puente=.94, labio=1.0, boca=1.04, mejilla=1.05, ojo=1.12, cuello=.78, cejas_g=.80, cejas_z=1.2, tilt=6, sonrisa=1.7, edad=.22)
def cola(H, R, az, t, largo, gr=17, sem=3):
    """Cola de caballo que nace en (az, t) y cae por detras."""
    m = _Mm(R); c = m.p(*C_CRA); q = craneo(R, 0).salir([c], [dir_pelo(az, t)], .2)[0]; d = dir_pelo(az, 90); rg = random.Random(sem); e = m.e
    for i in range(7):
        a = i * TAU / 6; f = .62 if i < 6 else 0; o = np.array((math.cos(a), 0, math.sin(a))) * gr * f * e; b = np.array((math.cos(a), math.sin(a), 0)) * gr * f * e; L = largo * rg.uniform(.88, 1.06); H.cadena([q - d * 4 * e + o * .45, q + d * 14 * e + o * .8 + (0, 0, 3 * e), q + d * 30 * e + b * 1.1 + (0, 0, -12 * e), q + d * 31 * e + b * 1.25 + (0, 0, -L * .45 * e), q + d * 24 * e + b * 1.0 + (0, 0, -L * .8 * e), q + d * 20 * e + b * .35 + (0, 0, -L * e)], [e * gr * x for x in (.42, .52, .60, .58, .44, .12)], "+", e * 3, e * 6)
    return q, d
def torso_mujer(k):
    T = Campo(); T.loft(esc(k, [(-.125, .166, .112, .128), (-.08, .168, .118, .130), (0, .148, .112, .110), (.08, .146, .114, .108), (.15, .152, .118, .114), (.22, .156, .116, .122), (.30, .150, .102, .120), (.355, .132, .080, .104), (.392, .096, .064, .084, 0, -.012), (.428, .060, .054, .062, 0, -.020)]))
    for q, s in LADOS: T.cono((.046 * k * s, -.020 * k, .402 * k), (.132 * k * s, -.012 * k, .358 * k), .045 * k, .048 * k, k=.04); T.elip((.062 * k * s, .080 * k, .205 * k), (.062 * k, .052 * k, .060 * k), k=.035)
    T.arruga((0, 0, -.05 * k), (.22, .20, .07), (6, 6, 28), .006, 1, 2); T.arruga((0, 0, .13), (.3, .3, .2), (9, 9, 14), .005, 1, 6); return T
def vecino_d():
    X = nueva("vecino_d", 1.67, .156, .083, .985, rasgo=SOFI); k = X.k; CH, CA = "algodon_mostaza", "algodon_blanco"
    pantalon(X, "jean_osc", "jean", 400, .97, .95, cinto="cuero_marron", tris=(900, 850, 850), ruedo=.92)
    for q, s in LADOS: zapatilla(X, q, s, k * .97, "cuero_blanco", "plastico_blanco", "goma", "algodon_rojo", tris=560)
    T = torso_mujer(k)
    V = chaleco(X, T, CH, CA, "algodon_azul"); X.poner("torso", forma(T, .0040, 1500, CA, uv_cil(.15), en=.0012), cuello_camisa(T, k, CA, .056, .055, (0, -.022), .028, .028, .026), [boton(T, (0, .2, z * k), "plastico_blanco", .0048) for z in (.31, .24, .17)])
    for s in (-1, 1): X.poner("torso", parche(V, (.098 * s * k, .2, -.038 * k), (.3 * s, 1, 0), (0, 0, 1), .086 * k, .095 * k, CH, .0040, 5, 4), parche(V, (.098 * s * k, .2, .008 * k), (.3 * s, 1, 0), (0, 0, 1), .092 * k, .024 * k, "algodon_azul", .0060, 5, 2))
    X.poner("torso", calco_en(V, "peg_cohete", (.088 * k, .2, .235 * k), (.2, 1, .1), (0, 0, 1), .066, sep=.0016), calco_en(V, "peg_club", (0, -.2, .205 * k), (0, -1, 0), (0, 0, 1), .225 / B._calco_uv("peg_club")[4], sep=.0018, nu=10), parche(V, (-.086 * k, .2, .245 * k), (-.2, 1, .1), (0, 0, 1), .070, .026, CA, .0022, 4, 2), calco_en(V, "personal", (-.086 * k, .2, .245 * k), (-.2, 1, .1), (0, 0, 1), .015, sep=.0040))
    for q, s in LADOS:   # mangas arremangadas
        C = tramo(.285 * k, .0475 * k, .0480 * k, [(.12, .0500 * k, .0545 * k, .0545 * k), (.5, .0490 * k, .0525 * k, .0525 * k), (.85, .0480 * k, .0500 * k, .0500 * k)]); C.arruga((0, .03, -.235 * k), (.08, .07, .08), (9, 9, 30), .0085, 1, 51 + s); C.arruga((0, 0, -.11), (.10, .10, .12), (9, 9, 20), .0065, 1, 53 + s); X.poner("brazo_" + q, forma(C, .0032, 680, CA, uv_cil(.052, costura=(-s, 0, 0)), en=.001))
        D = tramo(.075 * k, .0470 * k, .0455 * k, [(.5, .0470 * k, .0485 * k, .0485 * k)], ext=-.004 * k); D.toro((0, 0, -.068 * k), .0425 * k, .0070 * k, k=.003); D.toro((0, 0, -.080 * k), .0418 * k, .0070 * k, k=.003); D.arruga((0, 0, -.05), (.08, .08, .05), (12, 12, 44), .004, 1, 3 + s); X.poner("antebrazo_" + q, forma(D, .0030, 560, CA, uv_cil(.05), en=.001), forma(antebrazo_piel(k, s, .90), .0030, 420, "piel", uv_caja()))
    manos(X, "piel", .93, tris=800)
    R = X.R; m = _Mm(R); G = gorra(X, R, "algodon_azul", "peg_cohete"); H = craneo(R, 3.0); H.elip(m.p(0, 118, -30), m.r(90, 70, 92), "-", m.r(4)); H.plano(m.p(0, -60, -26), (0, .35, -1), "-", m.r(4)); peinado_a(H, R, (180, 82), [a for a in np.linspace(-168, 168, 30) if abs(a) > 48], 8.0, 8.5, 3.5, 5); H.mas(mechas(R, [(62, 74, 60, 96, 2, 5, 34, 6), (286, 298, 60, 96, 2, 5, 34, 6)], 7, 3, 2)); bajo_gorra(H, G, R)
    q, d = cola(H, R, 180, 83, 150); H.arruga(m.p(0, -110, -20), m.r(60, 60, 100), (60, 60, 16), m.r(1.6), 0, 5); po = forma(H, .0024, 1700, "pelo_castano", uv_mechas(m.p(*C_CRA)), en=.0009); podar(po, lambda P: -G(P) - .012); X.poner("cabeza", po, girar(toro("go", m.r(12), m.r(3.4), "algodon_rojo", 0, 14, 6), en_marco(q + d * m.r(9), d)))
    ta = Campo(); ta.mas(G); ta.mas(H); X.poner("cabeza", piel_cabeza(R, "piel", tris=3700, fuera=ta), ojos(R, pestana=1.5), cejas(cabeza_campo(R, False)[0], R)); return X

# ================================================================ VECINO E: camisa a cuadros, barba y gorra ================================================================
def cuadros(n=2, a=0, b=0): return lambda i, j: ((i + a) // n % 2) + ((j + b) // n % 2)
def vecino_e():
    X = nueva("vecino_e", 1.80, .181, .082, 1.03, rasgo=dict(ancho=1.02, mand=1.08, menton=1.08, ceja=1.18, nariz=1.10, nariz_a=1.10, labio=.72, ojo=.98, edad=.35, cuello=1.02, nuez=.7, cejas_g=1.25, cejas_z=-1.5, oreja=1.05), baja=.014); k = X.k; TE = ["algodon_rojo", "algodon_bordo", "algodon_negro"]
    pantalon(X, "jean_osc", "jean", 200, 1.0, 1.1, cinto="cuero_marron", tris=(900, 900, 900))
    for q, s in LADOS: bota(X, q, s, k, "cuero_marron", "goma", "algodon_mostaza", "laton", 600)
    # camisa: malla regular para que los cuadros salgan parejos
    T = Campo(); T.loft(esc(k, [(-.150, .180, .124, .150), (-.10, .182, .132, .152), (-.03, .172, .134, .134), (.05, .165, .138, .122), (.14, .170, .134, .126), (.23, .176, .130, .132), (.30, .172, .116, .130), (.355, .150, .088, .112), (.395, .106, .068, .088, 0, -.012), (.43, .064, .056, .064, 0, -.020)]))
    for q, s in LADOS: T.cono((.048 * k * s, -.020 * k, .406 * k), (.156 * k * s, -.012 * k, .360 * k), .048 * k, .054 * k, k=.04)
    T.arruga((0, 0, -.06 * k), (.24, .22, .09), (5, 5, 20), .011, 1, 2); T.arruga((0, 0, .12), (.25, .25, .15), (6, 6, 12), .007, 1, 8)
    for q, s in LADOS: T.arruga((.15 * k * s, .03, .26 * k), (.07, .11, .10), (12, 9, 20), .009, 1, 33 + s)
    ce = .0218 * k; F = [(-.146 * k, e) for e in (-82, -50, -22)] + [(-.146 * k + ce * i, 0) for i in range(21)]; F += [(F[-1][0], e) for e in (4.5, 9, 14, 19.5, 25.5, 32, 39, 47, 56, 66, 78)]; X.poner("torso", abanico(T, F, 48, TE, cuadros(), .165 * k, (0, -.005 * k), ce)); X.poner("torso", cuello_camisa(T, k, "algodon_rojo", .061, .060), cinta(T, [(0, .2, z * k) for z in np.linspace(.385, -.14, 9)], .030, .0026, "algodon_rojo", paso=.045), [boton(T, (0, .2, z * k), "plastico_negro", .0055) for z in (.35, .27, .19, .11, .03, -.05)])
    bo = lambda u, v: ((u - .5) * .105 * k, (v - .5) * .110 * k - (.014 * k * (1 - abs(2 * u - 1)) if v < .01 else 0)); X.poner("torso", [(parche(T, (.082 * s * k, .15, .225 * k), (.2 * s, 1, 0), (0, 0, 1), .105 * k, .11 * k, "algodon_rojo", .0038, 4, 4, bo), parche(T, (.082 * s * k, .15, .272 * k), (.2 * s, 1, 0), (0, 0, 1), .110 * k, .036 * k, "algodon_bordo", .0062, 4, 2)) for s in (-1, 1)])
    p = T.pegar([(-.070 * k, .15, .285 * k)])[0]; X.poner("torso", girar(torno("lap", [(.004, -.05), (.004, .035), (.0045, .036), (.0045, .05), (0, .052)], ["plastico_amarillo", "plastico_amarillo", "plastico_negro", "plastico_negro"], 7, suave=40), en_marco(p + (0, .007, .012), (.05, .12, 1))))   # lapiz en el bolsillo
    for q, s in LADOS:
        C = tramo(.285 * k, .0530 * k, .0540 * k, [(.12, .0560 * k, .0610 * k, .0610 * k), (.5, .0550 * k, .0590 * k, .0590 * k), (.85, .0540 * k, .0560 * k, .0560 * k)]); C.arruga((0, .03, -.235 * k), (.09, .08, .09), (8, 8, 26), .009, 1, 51 + s); C.arruga((0, 0, -.11), (.10, .10, .12), (8, 8, 18), .0075, 1, 53 + s)
        F = [(-.285 * k, e) for e in (-80, -50, -22)] + [(-.285 * k + ce * i, 0) for i in range(14)] + [(0, e) for e in (20, 42, 64, 82)]; X.poner("brazo_" + q, abanico(C, F, 16, TE, cuadros(), .056 * k, (0, 0), ce))
        C = tramo(.090 * k, .0525 * k, .0500 * k, [(.5, .0530 * k, .0545 * k, .0540 * k)], ext=-.012 * k); C.arruga((0, 0, -.04), (.08, .08, .06), (9, 9, 30), .006, 1, 61 + s); F = [(-.070 * k + ce * i, 0) for i in range(4)] + [(-.0045 * k, e) for e in (0, 22, 44, 66, 82)]; X.poner("antebrazo_" + q, abanico(C, F, 16, TE, cuadros(2, 1), .054 * k, (0, 0), ce))
        D = Campo(); D.toro((0, 0, -.074 * k), .0490 * k, .0072 * k); D.toro((0, 0, -.087 * k), .0480 * k, .0075 * k, k=.004); D.cil((0, 0, -.080 * k), .046 * k, .012 * k, .003, k=.004); D.arruga((0, 0, -.08), (.08, .08, .04), (14, 14, 50), .003, 1, 3 + s); X.poner("antebrazo_" + q, forma(D, .0026, 420, "algodon_rojo", uv_cil(.05), en=.001), forma(antebrazo_piel(k, s), .0030, 420, "piel_media", uv_caja()))
    manos(X, "piel_media", 1.02, 1.08, 800); C = antebrazo_piel(k, -1); X.poner("antebrazo_i", cinta(C, [(.05 * math.cos(a), .05 * math.sin(a), -.222 * k) for a in np.linspace(0, TAU, 18, endpoint=False)], .018, .0028, "cuero_negro", True, .014), aro(C.pegar([(-.05, 0, -.222 * k)])[0], (-1, 0, 0), [(.0175, 0), (.0190, .003), (.0185, .009), (.016, .010), (0, .010)], ["acero_liso" if 0 else "aluminio", "aluminio", "aluminio", "algodon_negro"], 14))   # reloj
    # cabeza: gorra, barba y pelo corto
    R = X.R; m = _Mm(R); G = gorra(X, R, "algodon_verde", "peg_turbo"); H = mechas(R, [(115, 245, 50, 104, 15, 8.0, 34, 14), (70, 115, 50, 101, 6, 6.5, 14, 2), (245, 290, 50, 101, 6, 6.5, 14, 2)], 6.5, 3.5, 5); bajo_gorra(H, G, R); C, Lb = cabeza_campo(R); Cs = cabeza_campo(R, False)[0]; BB = barba(R, Cs, 6.5); H.mas(BB); po = forma(H, .0022, 2100, "pelo_negro", uv_mechas(m.p(*C_CRA)), en=.0009); podar(po, lambda P: -G(P) - .012)
    ta = Campo(); ta.mas(G); ta.mas(H); X.poner("cabeza", po, piel_cabeza(R, "piel_media", tris=3400, fuera=ta, C=C, Lb=Lb), ojos(R), cejas(Cs, R, "pelo_negro")); return X

# ================================================================ TECNICO: casco, chaleco reflectante y radio ================================================================
def tecnico():
    X = nueva("tecnico", 1.75, .180, .084, 1.0, rasgo=dict(ancho=1.05, mand=1.08, menton=1.02, ceja=1.10, nariz=1.04, nariz_a=1.22, puente=.96, labio=1.02, boca=1.08, mejilla=1.06, ojo=1.02, edad=.6, cuello=1.10, nuez=.5, sonrisa=1.8, cejas_g=1.35), baja=.010); k = X.k; CA, PI = "algodon_gris", "piel_oscura"
    pantalon(X, "gabardina", None, 700, 1.07, 1.0, cinto="cuero_marron", tris=(1000, 850, 850))
    for q, s in LADOS: bota(X, q, s, k * 1.02, "cuero_marron", "goma", "algodon_mostaza", "laton", 600)
    T = Campo(); T.loft(esc(k, [(-.145, .176, .128, .142), (-.09, .184, .142, .146), (-.02, .184, .150, .136), (.06, .180, .148, .130), (.14, .178, .138, .130), (.22, .180, .130, .136), (.30, .172, .114, .134), (.355, .150, .088, .114), (.395, .108, .070, .092, 0, -.012), (.432, .068, .060, .070, 0, -.022)]))
    for q, s in LADOS: T.cono((.048 * k * s, -.020 * k, .406 * k), (.150 * k * s, -.012 * k, .358 * k), .048 * k, .052 * k, k=.04)
    T.arruga((0, 0, -.08 * k), (.24, .22, .06), (6, 6, 30), .007, 1, 2); T.arruga((0, 0, .15), (.3, .3, .25), (9, 9, 12), .005, 1, 6)
    V = chaleco(X, T, "chaleco_fluo", CA, "nylon_naranja", [banda(-.040 * k, .048), banda(.085 * k, .048), *[[*banda(s * .108 * k, .048, 0), lambda P: P[:, 2] - .085 * k] for s in (-1, 1)]], bajo=-.112, abre=(.010, .072, .17, .40), tris=1900, sem=22)
    X.poner("torso", forma(T, .0042, 1200, CA, uv_cil(.16), en=.0012), cuello_camisa(T, k, CA, .066, .062, (0, -.020), .030, .032, .026), [boton(T, (0, .2, z * k), "plastico_gris", .0052) for z in (.33, .26, .19)])
    p, x, y, n = _marco_sup(V, (-.108 * k, .2, .200 * k), (-.25, 1, .12), (0, 0, 1)); X.poner("torso", caja_en(p, n, x, (.054, .094, .030), "plastico_negro", .006), caja_en(p + y * .012 + n * .026, n, x, (.036, .040, .006), "plastico_gris", .001), caja_en(p - y * .026 + n * .026, n, x, (.030, .016, .006), "pantalla", .001), tubo("ant", [(p + y * .045 + n * .016 - x * .016).tolist(), (p + y * .150 + n * .018 - x * .016).tolist()], .0042, "goma", 7), girar(torno("per", [(.007, 0), (.007, .010), (0, .011)], "plastico_gris", 8), en_marco(p + y * .046 + n * .016 + x * .012, y)))
    X.poner("torso", parche(V, (.108 * k, .2, .190 * k), (.25, 1, .12), (0, 0, 1), .078 * k, .080 * k, "chaleco_fluo", .0040, 4, 4), placa(V.pegar([(.108 * k, .2, .235 * k)])[0] + (0, .004, 0), (.25, 1, .1), (0, 0, 1), .062, .030, "plastico_blanco"), calco_en(V, "personal", (0, -.2, .225 * k), (0, -1, 0), (0, 0, 1), .20 / B._calco_uv("personal")[4], sep=.0018, nu=8))
    mangas(X, CA, 700, 1.04, 1.0, puno="camisa", boton_m="plastico_gris"); manos(X, PI, 1.03, 1.05, tris=800)
    R = X.R; m = _Mm(R); G = casco_obra(X, R, "plastico_blanco", "peg_cohete"); H = pelo_corto(R, .62, .2, 23); bajo_gorra(H, G, R); po = forma(H, .0026, 1100, "pelo_canoso", uv_mechas(m.p(0, -30, 60)), en=.0009); podar(po, lambda P: -G(P) - .012); C, Lb = cabeza_campo(R); bi = forma(barba(R, C, 4.5, True, 3, False), .0015, 480, "pelo_negro", uv_mechas(m.p(0, 60, -48), (0, 0, 1), .03), en=.0007); podar(bi, lambda P: -C(P) - .0015)
    ta = Campo(); ta.mas(G); ta.mas(H); X.poner("cabeza", po, bi, piel_cabeza(R, PI, "labios_osc", tris=3700, fuera=ta, C=C, Lb=Lb), ojos(R, pestana=.6), cejas(cabeza_campo(R, False)[0], R, "pelo_negro")); return X

# ================================================================ INGENIERA: camisa, anteojos y credencial ================================================================
def ingeniera():
    X = nueva("ingeniera", 1.69, .157, .083, .985, rasgo=SOFI | dict(edad=.4, mejilla=1.0)); k = X.k; CA = "algodon_celeste"
    pantalon(X, "algodon_negro", None, 600, .97, .85, bk=False, tris=(900, 850, 850), raya=True, ruedo=.96)
    for q, s in LADOS: bota(X, q, s, k * .97, "cuero_negro", "goma", "cuero_negro", None, 480, .002, .012)
    T = torso_mujer(k); ab = entre(lambda P: .032 * k * np.clip((P[:, 2] - .322 * k) / (.09 * k), 0, 1), lambda P: P[:, 1] - .01 * k)
    X.poner("torso", forma(T, .0040, 2100, CA, uv_cil(.15), en=.0012, pinta=[(ab, "piel")]), cuello_camisa(T, k, CA, .057, .056, (0, -.022), .028, .030, .030), cinta(T, al_frente(T, [(0, z * k) for z in np.linspace(.318, -.115, 20)]), .026, .0036, CA, paso=.022)); T2 = T.copia(); T2.engordar(.0036); X.poner("torso", [boton(T2, (0, .2, z * k), "plastico_blanco", .0050) for z in (.300, .235, .17, .105, .04, -.03, -.095)])
    X.poner("torso", parche(T, (.088 * k, .2, .215 * k), (.22, 1, .1), (0, 0, 1), .072 * k, .080 * k, CA, .0032, 4, 4)); p, x, y, n = _marco_sup(T, (.088 * k, .2, .262 * k), (.22, 1, .1), (0, 0, 1))
    for i, mt in ((-1, "plastico_azul"), (1, "plastico_negro")): X.poner("torso", tubo("la", [(p + x * .008 * i - y * .045 + n * .004).tolist(), (p + x * .008 * i + y * .014 + n * .006).tolist()], .0038, mt, 7), caja_en(p + x * .008 * i - y * .004 + n * .0095, n, x, (.0025, .030, .0015), "aluminio", 0))
    # cinta al cuello con credencial
    X.poner("torso", [cinta(T2, [(.050 * s * k, -.055, .425 * k), (.060 * s * k, -.01, .42 * k), (.066 * s * k, .055, .37 * k), (.058 * s * k, .098, .30 * k), (.044 * s * k, .118, .235 * k), (.026 * s * k, .122, .175 * k), (.004 * s * k, .118, .115 * k)], .013, .0024, "algodon_rojo", paso=.02) for s in (-1, 1)]); p = T2.rayo([(0, .3, .112 * k)], [(0, -1, 0)])[0] + (0, .006, 0); X.poner("torso", caja_en(p, (0, 1, 0), (1, 0, 0), (.016, .020, .005), "aluminio", .001), placa(p + (0, .001, -.056), (0, 1, .06), (0, 0, 1), .062, .092, "plastico_blanco", "personal", ("nylon_celeste", "piel", "pelo_castano"), .0030))
    mangas(X, CA, 600, .93, .9, puno="camisa"); manos(X, "piel", .93, tris=800)
    X.poner("antebrazo_i", toro("rel", .0345 * k, .0050, "cuero_negro", -.232 * k, 20, 6))
    R = X.R; m = _Mm(R); H = craneo(R, 3.0); H.elip(m.p(0, 118, -30), m.r(88, 70, 92), "-", m.r(4)); H.plano(m.p(0, -60, -26), (0, .35, -1), "-", m.r(4)); peinado_a(H, R, (180, 74), [a for a in np.linspace(-170, 170, 34)], 9.0, 8.5, 2.6, 5); H.mas(mechas(R, [(56, 68, 60, 96, 2, 5.5, 52, 9, 4), (292, 304, 60, 96, 2, 5.5, 52, 9, -4)], 7.5, 2.5, 2), "+", m.r(2)); q, d = cola(H, R, 180, 75, 165, 18); H.arruga(m.p(0, -110, -20), m.r(60, 60, 100), (60, 60, 16), m.r(1.6), 0, 5)
    po = forma(H, .0024, 2100, "pelo_castano", uv_mechas(m.p(0, -110, 30), (0, -1, .2)), en=.0009); ta = Campo(); ta.mas(H); X.poner("cabeza", po, girar(toro("go", m.r(13), m.r(3.4), "algodon_rojo", 0, 14, 6), en_marco(q + d * m.r(9), d)), piel_cabeza(R, "piel", tris=3900, fuera=ta), ojos(R, pestana=1.5), cejas(cabeza_campo(R, False)[0], R)); lentes(X, "plastico_negro", "cuadrado", 46, 35, 1.6); return X

# ================================================================ PILOTO: mono de vuelo azul con parches ================================================================
def piloto():
    X = nueva("piloto", 1.78, .173, .081, 1.0, rasgo=NICO, baja=.006); k = X.k; M, PI = "algodon_azul", "piel_media"; P = pantalon(X, M, None, 500, 1.04, 1.05, bk=False, tris=(900, 900, 850), ruedo=.95)
    for q, s in LADOS:
        bota(X, q, s, k, "cuero_negro", "goma", "cuero_negro", None, 560, .045, .010); C, D = P["muslo_" + q], P["pierna_" + q]; X.poner("muslo_" + q, parche(C, (.05 * s, .12, -.235 * k), (.70 * s, 1, 0), (0, 0, 1), .110 * k, .150 * k, M, .0040, 5, 5), parche(C, (.05 * s, .12, -.150 * k), (.70 * s, 1, 0), (0, 0, 1), .116 * k, .034 * k, M, .0065, 5, 2)); X.poner("pierna_" + q, parche(D, (.05 * s, .10, -.170 * k), (1.0 * s, 1, 0), (0, 0, 1), .066 * k, .140 * k, M, .0035, 4, 5), cinta(D, [(.055 * s, .12, z * k) for z in (-.105, -.16)], .008, .0060, "aluminio", paso=.03))
    T = Campo(); T.loft(esc(k, [(-.075, .158, .108, .118), (-.045, .161, .111, .121), (-.012, .171, .125, .135), (.05, .168, .128, .130), (.13, .170, .130, .128), (.22, .174, .128, .132), (.30, .168, .114, .130), (.355, .148, .088, .112), (.395, .106, .068, .090, 0, -.012), (.432, .066, .058, .068, 0, -.022)]))
    for q, s in LADOS: T.cono((.048 * k * s, -.020 * k, .406 * k), (.147 * k * s, -.012 * k, .358 * k), .048 * k, .051 * k, k=.04)
    T.arruga((0, 0, .005 * k), (.22, .20, .055), (7, 7, 34), .009, 1, 2); T.arruga((0, 0, .15), (.3, .3, .25), (9, 9, 12), .006, 1, 6)
    for q, s in LADOS: T.arruga((.145 * k * s, .03, .27 * k), (.06, .10, .09), (18, 12, 26), .006, 1, 33 + s)
    T2 = T.copia(); T2.engordar(.0024); ab = entre(lambda P: .046 * k * np.clip((P[:, 2] - .285 * k) / (.12 * k), 0, 1), lambda P: P[:, 1] - .01 * k); X.poner("torso", forma(T, .0040, 2300, M, uv_cil(.155), en=.0012, pinta=[(ab, "algodon_blanco")]), cuello_camisa(T, k, M, .065, .061, (0, -.020), .030, .032, .030)); zs = al_frente(T, [(0, z * k) for z in np.linspace(.280, -.03, 16)]); X.poner("torso", cinta(T, zs, .034, .0026, M, paso=.025), cinta(T2, zs, .008, .0024, "aluminio", paso=.025))
    X.poner("torso", cinta(T, [(.2 * math.cos(a), .15 * math.sin(a), -.046 * k) for a in np.linspace(0, TAU, 34, endpoint=False)], .040 * k, .0045, "algodon_negro", True, .03)); p = T.pegar([(0, .15, -.046 * k)])[0]; X.poner("torso", caja_en(p + (0, .002, 0), (0, 1, 0), (1, 0, 0), (.050 * k, .040 * k, .007), "plastico_negro", .002))
    for s in (-1, 1): X.poner("torso", cinta(T, [(.050 * s * k, .2, .225 * k), (.118 * s * k, .2, .180 * k)], .022, .0022, M, paso=.02), cinta(T2, [(.054 * s * k, .2, .222 * k), (.114 * s * k, .2, .183 * k)], .007, .0022, "aluminio", paso=.02))
    X.poner("torso", calco_en(T, "peg_planeta", (.090 * k, .2, .278 * k), (.2, 1, .2), (0, 0, 1), .062, sep=.0016), parche(T, (-.090 * k, .2, .272 * k), (-.2, 1, .2), (0, 0, 1), .092, .034, "algodon_negro", .0022, 5, 2), calco_en(T, "peg_estrella", (-.118 * k, .2, .272 * k), (-.2, 1, .2), (0, 0, 1), .026, sep=.0036), [cinta(T2, [((-.100 + i * .0) * k, .2, (.279 - .013 * i) * k), ((-.062 - .010 * i) * k, .2, (.279 - .013 * i) * k)], .0045, .0014, "algodon_blanco", paso=.02) for i in (0, 1)], calco_en(T, "peg_marte", (0, -.2, .235 * k), (0, -1, 0), (0, 0, 1), .150 / max(1, B._calco_uv("peg_marte")[4]), sep=.0018, nu=8, nv=6))
    r = mangas(X, M, 500, 1.02, 1.0); manos(X, PI, 1.0, tris=800); X.poner("brazo_i", bandera(r["brazo_i"], (-.05, 0, -.105 * k), (-1, .15, 0), (0, 0, 1), .040)); X.poner("brazo_d", calco_en(r["brazo_d"], "peg_cohete", (.05, 0, -.105 * k), (1, .15, 0), (0, 0, 1), .070, sep=.0018))
    R = X.R; H = pelo_corto(R, .86, .9, 17, .9); po = forma(H, .0024, 2300, "pelo_negro", uv_mechas(_Mm(R).p(0, -30, 60)), en=.0009); ta = Campo(); ta.mas(H); X.poner("cabeza", po, piel_cabeza(R, PI, tris=3900, fuera=ta), ojos(R, pestana=.7), cejas(cabeza_campo(R, False)[0], R, "pelo_negro")); return X

# ================================================================ principal ================================================================
PERSONAS = dict((f.__name__, f) for f in (astronauta, piloto, vecino_a, vecino_b, vecino_c, vecino_d, vecino_e, tecnico, ingeniera))
def construir(n, livianas=True): X = PERSONAS[n](); return X, X.piezas(livianas)
def triangulos(X):
    r = {}
    for h, p in X.t.items(): p.o.data.calc_loop_triangles(); r[h or "cadera"] = len(p.o.data.loop_triangles)
    return r
def hoja_persona(X, archivo, res=(1900, 1500), muestras=20):
    """Dos filas de revision: parado (frente, tres cuartos, perfil, espalda) y en movimiento (caminando, corriendo, sentado, flotando)."""
    tr = X.n in ("astronauta", "piloto"); F = [[(pose_parado(), 180), (pose_parado(), 140), (pose_parado(), 90), (pose_parado(), 0)], [(pose_paso(.15, 1.3, 9.8, tr), 110), (pose_paso(.17, 4.5, 9.8, tr), 100), (pose_sentado(), 125), (pose_flotando(), 60)]]; O = []; an = 1.15
    for f, L in enumerate(F):
        for c, (s, g) in enumerate(L):
            A = Matrix.Translation(((c - 1.5) * an, 0, -f * 2.12 + (.95 if s["rise"] == 0 else 0))) @ Matrix.Rotation(math.radians(g), 4, "Z")
            for h, M in armar_pose(X, s).items():
                for q in ((X.t[h].o, X.t[h].calcos) if h in X.t else ()):
                    if q: o = bpy.data.objects.new("v", q.data); bpy.context.collection.objects.link(o); o.matrix_world = A @ Matrix(M.tolist()); O.append(o)
    e = bpy.context.scene; cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); e.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = 4.75; cam.location = (0, -12, .02 + .9); cam.rotation_euler = (math.radians(86), 0, 0); cam.location = (0, -12, .84 - .06); e.camera = cam
    li = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); li.data.energy = 3.6; li.data.angle = .02; li.rotation_euler = (math.radians(50), 0, math.radians(-38)); e.collection.objects.link(li)
    for q in bpy.data.objects: q.hide_render = q not in O and q not in (cam, li)
    w = e.world; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.55, .62, .70, 1); bg.inputs[1].default_value = .8
    e.render.resolution_x, e.render.resolution_y = res; e.cycles.samples = muestras; e.cycles.use_denoising = True; e.view_settings.view_transform = "AgX"; e.render.filepath = archivo; e.render.image_settings.file_format = "JPEG"; bpy.ops.render.render(write_still=True)
    for q in O + [cam, li]: bpy.data.objects.remove(q)
    for q in bpy.data.objects: q.hide_render = False

if __name__ == "__main__":
    a = sys.argv[1:]; que = a[0] if a else "todo"; ids = a[1:] or list(PERSONAS); limpiar(); todas = []
    for n in ids:
        if que in ("ver", "tris"): limpiar()
        t = time.time(); X, P = construir(n, que in ("todo", "exportar")); T = triangulos(X); print(f"{n}: {sum(T.values())} triangulos, {time.time() - t:.0f}s " + " ".join(f"{k}={v}" for k, v in T.items()), flush=True); todas += P
        if que == "ver": d = os.environ.get("HOJAS", tempfile.gettempdir()); hoja_persona(X, os.path.join(d, f"personas_{n}.jpg")); print(os.path.join(d, f"personas_{n}.jpg"), flush=True)
    if que in ("todo", "exportar"):
        for p in todas:
            for o in p.lod_obj or []: o.hide_viewport = True   # para que en el archivo de Blender se vea solo la malla fina
        hornear(todas); exportar("personas", todas, blend="personas")

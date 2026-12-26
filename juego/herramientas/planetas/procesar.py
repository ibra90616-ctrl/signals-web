#!/usr/bin/env python3
"""Convierte los mosaicos globales en cubemaps del juego.
Uso: procesar.py <tierra|tierra_luces|luna|marte|mercurio|venus|estrellas> <carpeta_fuentes> <carpeta_salida>
Salidas, todas comprimidas con ondas (onda.py): <cuerpo>_h.bin (altura en metros), <cuerpo>_c.igf (albedo sRGB), tierra_agua.igf (cuanto de cada punto es agua), tierra_luces.igf (luces de la noche)"""
import sys, os, struct, math, json
import numpy as np, numba as nb
from scipy import ndimage as ndi
from PIL import Image
Image.MAX_IMAGE_PIXELS = None

@nb.njit(cache=True)
def direccion(f, s, t):  # s,t en [-1,1] (convencion de caras de OpenGL)
    if f == 0: v = (1.0, -t, -s)
    elif f == 1: v = (-1.0, -t, s)
    elif f == 2: v = (s, 1.0, t)
    elif f == 3: v = (s, -1.0, -t)
    elif f == 4: v = (s, -t, 1.0)
    else: v = (-s, -t, -1.0)
    l = math.sqrt(v[0]**2 + v[1]**2 + v[2]**2); return v[0]/l, v[1]/l, v[2]/l

@nb.njit(parallel=True, cache=True, fastmath=True)
def cara(src, f, N, borde, ss, esc=1.0):
    """src equirrectangular (H,W,C) lon -180..180, lat 90..-90. ss = supermuestreo."""
    H, W, C = src.shape; M = N + 2 * borde; out = np.zeros((M, M, C), np.float32)
    for j in nb.prange(M):
        for i in range(M):
            acc = np.zeros(C)
            for b in range(ss):
                for a in range(ss):
                    s = (i - borde + (a + .5) / ss) / N * 2 - 1; t = (j - borde + (b + .5) / ss) / N * 2 - 1
                    x, y, z = direccion(f, s, t); lon = math.atan2(y, x); lat = math.asin(max(-1.0, min(1.0, z)))
                    u = (lon / (2 * math.pi) + .5) * W - .5; v = (.5 - lat / math.pi) * H - .5
                    x0 = math.floor(u); y0 = math.floor(v); fx = u - x0; fy = v - y0; y1 = min(max(y0 + 1, 0), H - 1); y0 = min(max(y0, 0), H - 1); x1 = (x0 + 1) % W; x0 = x0 % W
                    for c in range(C): acc[c] += (src[y0, x0, c] * (1 - fx) + src[y0, x1, c] * fx) * (1 - fy) + (src[y1, x0, c] * (1 - fx) + src[y1, x1, c] * fx) * fy
            for c in range(C): out[j, i, c] = acc[c] * esc / (ss * ss)
    return out

@nb.njit(parallel=True, cache=True)
def merc_a_equi(m, H, W, norte, sur):
    n = m.shape[0]; o = np.zeros((H, W), np.float32)
    for j in nb.prange(H):
        lat = (.5 - (j + .5) / H) * math.pi; L = 85.0511 * math.pi / 180
        if abs(lat) >= L * .9995: o[j, :] = norte if lat > 0 else sur; continue
        y = (1 - math.log(math.tan(math.pi / 4 + lat / 2)) / math.pi) / 2 * n - .5; y0 = max(0, min(n - 2, int(math.floor(y)))); fy = min(1.0, max(0.0, y - y0))
        for i in range(W):
            x = (i + .5) / W * n - .5; x0 = int(math.floor(x)); fx = x - x0; a = x0 % n; b = (x0 + 1) % n
            o[j, i] = (m[y0, a] * (1 - fx) + m[y0, b] * fx) * (1 - fy) + (m[y0 + 1, a] * (1 - fx) + m[y0 + 1, b] * fx) * fy
    return o

def a_cubo(src, N, borde, ss): return np.stack([cara(src, f, N, borde, ss) for f in range(6)])

def srgb8(x): x = np.clip(x, 0, 1); return np.rint(np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055) * 255).astype(np.uint8)
def guardar_color(src, N, ss, ruta, pasos=(12, 18, 18)):
    from onda import guardar_fotos
    guardar_fotos(ruta + ".igf", np.stack([srgb8(cara(src, f, N, 0, ss, 1 / 65535)) for f in range(6)]), pasos)

def u16(x): return np.rint(np.clip(x, 0, 1) * 65535).astype(np.uint16)
def bandas(H, n=750): return [slice(a, min(H, a + n)) for a in range(0, H, n)]
def lin(h): return np.array([((int(h[i:i+2], 16) / 255 + .055) / 1.055) ** 2.4 for i in (0, 2, 4)], np.float32)
def ruido(H, W, esc, semilla):  # ruido suave periodico en longitud
    r = np.random.default_rng(semilla).standard_normal((H // esc + 3, W // esc)).astype(np.float32); r = np.concatenate([r, r[:, :3]], 1)
    yy = np.linspace(0, H / esc, H, endpoint=False); xx = np.linspace(0, W / esc, W, endpoint=False); return ndi.map_coordinates(r, np.meshgrid(yy, xx, indexing="ij"), order=1, mode="nearest").astype(np.float32)

def ruido_polar(H, W, esc, semilla):
    """Ruido en coordenadas polares planas: no se estira en los polos."""
    M = 2048; r = ndi.gaussian_filter(np.random.default_rng(semilla).standard_normal((M, M)).astype(np.float32), esc, mode="wrap"); r /= r.std(); o = np.empty((H, W), np.float32); lon = (np.arange(W) + .5) / W * 2 * np.pi
    for j in range(H):
        c = math.sin(abs((j + .5) / H - .5) * -math.pi + math.pi / 2); x = (c * np.cos(lon) * .5 + .5) * (M - 2); y = (c * np.sin(lon) * .5 + .5) * (M - 2); a, b = x.astype(int), y.astype(int); u, v = x - a, y - b
        o[j] = (r[b, a] * (1 - u) + r[b, a + 1] * u) * (1 - v) + (r[b + 1, a] * (1 - u) + r[b + 1, a + 1] * u) * v
    return o

@nb.njit(parallel=True, cache=True, fastmath=True)
def merc_a_cara(m, f, N, ss, norte, sur):
    """Cara del cubo sacada directo del mapa Mercator, promediando ss x ss muestras por punto."""
    n = m.shape[0]; o = np.empty((N, N), np.float32); L = 85.0511 * math.pi / 180
    for j in nb.prange(N):
        for i in range(N):
            ac = 0.0
            for b in range(ss):
                for a in range(ss):
                    x, y, z = direccion(f, (i + (a + .5) / ss) / N * 2 - 1, (j + (b + .5) / ss) / N * 2 - 1); lat = math.asin(max(-1.0, min(1.0, z)))
                    if abs(lat) >= L * .9995: ac += norte if lat > 0 else sur; continue
                    v = (1 - math.log(math.tan(math.pi / 4 + lat / 2)) / math.pi) / 2 * n - .5; u = (math.atan2(y, x) / (2 * math.pi) + .5) * n - .5; y0 = max(0, min(n - 2, int(math.floor(v)))); fy = min(1.0, max(0.0, v - y0)); x0 = int(math.floor(u)); fx = u - x0; p = x0 % n; q = (x0 + 1) % n
                    ac += (m[y0, p] * (1 - fx) + m[y0, q] * fx) * (1 - fy) + (m[y0 + 1, p] * (1 - fx) + m[y0 + 1, q] * fx) * fy
            o[j, i] = ac / (ss * ss)
    return o

def guardar_onda(caras, ruta, paso, pasos=None):
    """Relieve comprimido con onda.py: cabecera 'IGHO', puntos por cara y seis flujos con su largo adelante."""
    import onda
    b = [b"IGHO", struct.pack("<I", caras[0].shape[0])]; e = []
    for a in caras: c = onda.codifica(a, paso, pasos=pasos); e.append(float(np.sqrt(((onda.decodifica(c, a.shape[0]) - a) ** 2).mean()))); b.append(struct.pack("<I", len(c)) + c)
    open(ruta, "wb").write(b"".join(b)); print(os.path.basename(ruta), caras[0].shape[0], f"{os.path.getsize(ruta)/1e6:.2f} MB, error medio {np.mean(e):.1f} m", flush=True)

def fondo_liso(h):
    """El fondo del mar no se ve mas alla de 200 m: ahi solo queda la forma general, que no pesa nada."""
    g = ndi.gaussian_filter(np.minimum(h + 200, 0), 16); w = np.clip(ndi.gaussian_filter((h < -200).astype(np.float32), 8) * 2 - 1, 0, 1); return (np.maximum(h, -200) + g * w).astype(np.float32)

def tierra_altura(F, S, N=4096, paso=32):
    """F/m7.npy: relieve global en Mercator (tierra_dem.py, zoom 7: 32768 x 32768)."""
    m = np.load(F + "/m7.npy", mmap_mode="r"); m = np.ascontiguousarray(m); guardar_onda([fondo_liso(merc_a_cara(m, f, N, 3, -3500., 2750.)) for f in range(6)], S + "/tierra_h.bin", float(paso))

def tierra(F, S): tierra_altura(F, S); tierra_color(F, S)

# Las bandas 4, 3 y 2 del satelite (665, 560 y 490 nm) no son el rojo, verde y azul de la pantalla: esta matriz sale de integrar el espectro que pasa por ellas contra las curvas de vision (CIE 1931, luz de dia).
BANDAS = np.array([[-.192, .564, .629], [.265, .724, .011], [1.427, -.412, -.014]], np.float32)   # de (B2, B3, B4) a (R, V, A) lineales
def natural(c, nir):
    """c: reflectancia (B4, B3, B2). Color como lo ve el ojo; a la vegetacion se le devuelve el verde del verano, que el promedio del ano apaga."""
    r = np.maximum(np.stack([c[..., 2], c[..., 1], c[..., 0]], -1) @ BANDAS.T, .002); nd = (nir - c[..., 0]) / np.maximum(nir + c[..., 0], 1e-3); v = np.clip((nd - .34) / .42, 0, 1); v = (v * v * (3 - 2 * v) * .72 * np.clip((.16 - c[..., 1]) / .08, 0, 1))[..., None]
    return r * (1 - v) + (r @ np.array([.2126, .7152, .0722], np.float32))[..., None] * np.array([.76, 1.12, .50], np.float32) * v

def tierra_color(F, S, h=None):
    """Color y agua (cuarto canal: que parte de cada punto es agua, del mapa de usos.py). Donde el satelite no midio (mar abierto) el color sale de la profundidad."""
    H, W = 9000, 18000
    if h is None: m = np.load(F + "/tierra_merc.npy", mmap_mode="r"); h = merc_a_equi(m, H, W, -3500., 2750.); del m
    s2 = np.load(F + "/tierra_s2.npy", mmap_mode="r"); cb = np.load(F + "/tierra_s2_cob.npy", mmap_mode="r"); latT = (90 - (np.arange(H) + .5) / 50)[:, None]
    n = ruido_polar(H, W, 14, 1) * .55 + ruido_polar(H, W, 3, 2) * .3; g = ruido_polar(H, W, 4, 5) * .7; C = np.empty((H, W, 3), np.uint16); A = np.empty((2 * H, 2 * W, 1), np.uint8); M = 24; ua = np.load(F + "/usos_agua.npy", mmap_mode="r"); uh = np.load(F + "/usos_hay.npy", mmap_mode="r")
    for q in bandas(H):
        z = slice(max(q.start - M, 0), min(q.stop + M, H)); i = slice(q.start - z.start, q.stop - z.start)   # con margen, para los suavizados
        col = np.asarray(s2[z]).astype(np.float32) / 10000; cob = np.asarray(cb[z]).astype(np.float32) / 255; nir = col[..., 3]; col = col[..., :3]; lat = latT[z]; hh = h[z]; nn = n[z]; al = np.abs(lat)
        dat = cob > .35; a2 = np.asarray(ua[2 * z.start:2 * z.stop]); a2 = np.where(np.repeat(np.repeat(np.asarray(uh[z]) > 127, 2, 0), 2, 1), a2, np.repeat(np.repeat((hh <= 0).astype(np.uint8) * 255, 2, 0), 2, 1)); agua = a2.reshape(hh.shape[0], 2, W, 2).mean((1, 3), dtype=np.float32) / 255
        # mar: lo que devuelve el agua sola mas el fondo claro visto a traves de ella; mas verde y turbia lejos del tropico
        prof = ndi.gaussian_filter(np.maximum(-hh, 0), 1.2); f = np.clip((al - 28) / 24 + nn * .10, 0, 1)[..., None]; K = np.array([.62, .150, .085], np.float32) * (1 - f) + np.array([.75, .26, .25], np.float32) * f; Q = np.exp(-prof[..., None] * K)
        hondo = np.array([.0026, .0100, .0330], np.float32) * (1 - f) + np.array([.0036, .0138, .0258], np.float32) * f; fondo = np.array([.200, .235, .190], np.float32) * (1 - f) + np.array([.090, .110, .085], np.float32) * f; mar = hondo * (1 - Q) + fondo * Q
        ag = (agua > .5).astype(np.float32); cs = ndi.gaussian_filter(dat * ag, 5) / np.maximum(ndi.gaussian_filter(ag, 5), .02); ws = (np.clip((cs - .55) / .4, 0, 1) * dat)[..., None]   # el satelite solo cubre la costa, en bloques: manda donde la cobertura es pareja
        c = np.where((agua > .5)[..., None], mar * (1 - .85 * ws) + np.maximum(np.stack([col[..., 2], col[..., 1], col[..., 0]], -1) @ BANDAS.T, .002) * .80 * .85 * ws, np.where(dat[..., None], natural(col, nir), lin("6f6a52")))
        ant = np.clip((-60.5 - lat) / .8, 0, 1) * (hh > 0); hielo = np.clip((al + nn * 1.6 - np.where(lat > 0, 79.5, 66.5)) / 1.5, 0, 1) * (hh <= 0); grieta = np.clip(1 - np.abs(g[z]) * 9, 0, 1) * .55
        w = np.maximum(ant, hielo * (1 - grieta)).astype(np.float32)[..., None]; c = c * (1 - w) + np.array([.83, .86, .89], np.float32) * (1 + .04 * nn[..., None]) * w
        C[q] = u16(c[i]); A[2 * q.start:2 * q.stop, :, 0] = np.rint((a2 * np.repeat(np.repeat(1 - w[..., 0], 2, 0), 2, 1))[2 * i.start:2 * i.stop])
    del n, g
    P = np.empty((6, 4096, 4096, 4), np.uint8)
    for f in range(6): P[f, ..., :3] = srgb8(cara(C, f, 4096, 0, 2, 1 / 65535)); P[f, ..., 3] = np.rint(cara(A, f, 4096, 0, 3)[..., 0])
    np.save(F + "/tierra_caras.npy", P); del C, A, P; tierra_guarda(F, S)
def tierra_guarda(F, S):
    from onda import guardar_fotos
    P = np.load(F + "/tierra_caras.npy", mmap_mode="r"); guardar_fotos(S + "/tierra_c.igf", P[..., :3], (14, 18, 18)); guardar_fotos(S + "/tierra_agua.igf", P[..., 3:], (26,))

def tierra_luces(F, S, N=4096):
    """Luces de la noche (luces.py) en seis caras: octavas sobre 0,4 nW/cm2/sr, de 0 a 12. Por debajo es el brillo propio del aire."""
    from onda import guardar_fotos
    L = np.load(F + "/luces_viirs.npy", mmap_mode="r"); E = np.zeros((10800, 21600, 1), np.float32); E[900:900 + L.shape[0], :, 0] = np.nan_to_num(np.asarray(L).astype(np.float32), nan=0, posinf=0, neginf=0)
    P = np.stack([np.clip(np.log2(np.maximum(cara(E, f, N, 0, 2)[..., 0], .4) / .4) / 12, 0, 1) * 255 for f in range(6)]); guardar_fotos(S + "/tierra_luces.igf", P[..., None], (15,))

def marte(F, S):
    if not os.path.exists(S + "/marte_h.bin"):
        d = np.load(F + "/marte_dem.npy").astype(np.float32); y, x = np.unravel_index(d.argmax(), d.shape); print("Olympus lat", 90 - y / 64, "lon", x / 64 - 180, d.max())
        guardar_onda(list(a_cubo(d[..., None], 2048, 0, 4)[..., 0]), S + "/marte_h.bin", 40.); del d
    M = np.load(F + "/marte_color.npy", mmap_mode="r"); _, H, W = M.shape; C = np.empty((H, W, 3), np.uint16); osc, med, cla = lin("4a3a31"), lin("94613f"), lin("c98f5e")
    for q in bandas(H):
        m = np.asarray(M[:, q]).transpose(1, 2, 0).astype(np.float32) / 255; m[:, :4] = m[:, 4:8]
        L = m[..., 0] * .45 + m[..., 1] * .35 + m[..., 2] * .2; blanco = np.clip((m.min(2) - .52) / .2, 0, 1)
        t = np.clip((L - .16) / (.47 - .16), 0, 1.35)[..., None]
        c = np.where(t < .5, osc + (med - osc) * t * 2, med + (cla - med) * (t - .5) * 2); roj = np.clip((m[..., 0] - m[..., 2]) / .5, 0, 1)[..., None]; c = c * (1 - .12 * (1 - roj))
        C[q] = u16(c * (1 - blanco[..., None]) + np.array([.78, .76, .73], np.float32) * blanco[..., None])
    guardar_color(C, 4096, 2, S + "/marte_c")

def luna(F, S):
    d = np.load(F + "/luna_dem.npy").astype(np.float32) * .5; print("rango", d.min(), d.max())
    guardar_onda(list(a_cubo(d[..., None], 2048, 0, 4)[..., 0]), S + "/luna_h.bin", 40.); del d
    a = np.load(F + "/luna_albedo.npy")[::2, ::2].astype(np.float32); H, W = a.shape; lat = 90 - (np.arange(H) + .5) / H * 180
    ok = ((a > 5) & (a < 235)).astype(np.float32); ok = 1 - ndi.maximum_filter(1 - ok, 7)
    def bl(z, s): return ndi.gaussian_filter(z, (s, s), mode=("nearest", "wrap"))
    rel = bl(a * ok, 14) / np.maximum(bl(ok, 14), 1e-3); a = np.where(ok > .5, a, rel)
    b = H // 36
    for k in range(36):  # quita rayas verticales de orbita banda por banda
        q = slice(k * b, (k + 1) * b); p = np.median(a[q], 0); sm = ndi.uniform_filter1d(p, 260, mode="wrap"); hp = ndi.uniform_filter1d(p / np.maximum(sm, 1), 9, mode="wrap"); a[q] /= np.clip(hp, .85, 1.15)[None]
    suave = np.empty_like(a)  # hacia los polos manda el albedo de baja frecuencia (el sol rasante ensucia la medida)
    base = ndi.zoom(a, .125, order=1); base = bl(base, 9); suave = ndi.zoom(base, (H / base.shape[0], W / base.shape[1]), order=1)[:H, :W]
    for j in range(H):  # cerca del polo, promedio a lo largo de la longitud para no dejar rayos
        if abs(lat[j]) > 66: n = int(min(W // 2, 30 / max(math.cos(math.radians(lat[j])), .002))) | 1; suave[j] = ndi.uniform_filter1d(suave[j], n, mode="wrap"); a[j] = ndi.uniform_filter1d(a[j], max(1, n // 24) | 1, mode="wrap")
    w = np.clip((np.abs(lat) - 52) / 20, 0, 1)[:, None]; w = w * w * (3 - 2 * w); lim = np.clip(np.abs(lat) - 78, 0, 12)[:, None] / 12
    a = a * (1 - w) + (suave * .82 + np.clip(a, 20, 90) * .18) * w; a = a * (1 - lim) + 52 * lim
    al = np.clip(a / 255 * .78, .035, .5)[..., None]; mare = np.clip((.13 - al) / .08, 0, 1)
    c = al * (np.array([1.05, 1.0, .925], np.float32) * (1 - mare) + np.array([1.02, 1.0, .965], np.float32) * mare)
    guardar_color(u16(c), 4096, 1, S + "/luna_c")

def mediana(a, n): k = n; return ndi.median_filter(np.concatenate([a[:, -k:], a, a[:, :k]], 1), n, mode="nearest")[:, k:-k]
def rellenar(a, ok, vueltas=10):
    """Tapa huecos: promedio valido de una piramide (de grueso a fino) y relajacion dentro del hueco. a: (H, W), ok: mascara de dato valido."""
    P = [(np.where(ok, a, 0).astype(np.float32), ok.astype(np.float32))]
    while min(P[-1][0].shape) > 4:
        v, w = P[-1]; H, W = v.shape; H -= H % 2; W -= W % 2; f = lambda z: z[:H, :W].reshape(H // 2, 2, W // 2, 2).sum((1, 3)); sw = f(w); P.append((f(v * w) / np.maximum(sw, 1e-6) * (sw > 0), np.minimum(sw, 1)))
    v, w = P[-1]; g = np.where(w > 0, v, (v * w).sum() / max(w.sum(), 1e-6))
    for v, w in P[-2::-1]:
        H, W = v.shape; yy = (np.arange(H) + .5) / H * g.shape[0] - .5; xx = (np.arange(W) + .5) / W * g.shape[1] - .5; u = ndi.map_coordinates(g, np.meshgrid(yy, xx, indexing="ij"), order=1, mode="nearest"); g = np.where(w > 0, v, u).astype(np.float32); h = w <= 0
        if h.any():
            for _ in range(vueltas): b = ndi.uniform_filter(g, 3, mode=("nearest", "wrap")); g[h] = b[h]
    return g

def polos(a, lat, desde, hasta):  # cerca del polo el sol rasante ensucia la medida: queda el tono de baja frecuencia
    H, W = a.shape; bl = lambda z, s: ndi.gaussian_filter(z, (s, s), mode=("nearest", "wrap")); base = bl(ndi.zoom(a, .125, order=1), 7); suave = ndi.zoom(base, (H / base.shape[0], W / base.shape[1]), order=1)[:H, :W]
    for j in range(H):
        if abs(lat[j]) > 66: n = int(min(W // 2, 30 / max(math.cos(math.radians(lat[j])), .002))) | 1; suave[j] = ndi.uniform_filter1d(suave[j], n, mode="wrap")
    w = np.clip((np.abs(lat) - desde) / (hasta - desde), 0, 1)[:, None]; return a, suave, (w * w * (3 - 2 * w)).astype(np.float32)

def mercurio(F, S):
    d = np.load(F + "/mercurio_dem.npy").astype(np.float32) * .5; d = np.roll(d, d.shape[1] // 2, 1); y, x = np.unravel_index(d.argmin(), d.shape); print("minimo lat", 90 - y / 32, "lon", x / 32 - 180, d.min(), d.max())
    guardar_onda(list(a_cubo(d[..., None], 2048, 0, 3)[..., 0]), S + "/mercurio_h.bin", 40.); del d
    a = np.load(F + "/mercurio_albedo.npy").astype(np.float32); H, W = a.shape; lat = 90 - (np.arange(H) + .5) / H * 180; ok = (a > 0) & (a < 255) | (np.abs(lat) < 40)[:, None] & (a > 0)
    a = rellenar(a, ok, 8); a, sv, w = polos(a, lat, 50, 70); a = a * (1 - w) + (sv * .80 + np.clip(a, 30, 190) * .20) * w; lim = np.clip(np.abs(lat) - 80, 0, 8)[:, None] / 8; a = a * (1 - lim) + sv * lim; del sv
    # tono: diferencia entre 1000 y 430 nm del mosaico de tres colores (estirado banda por banda, asi que solo se usa el signo y la forma)
    m = np.load(F + "/mercurio_color.npy"); h, wd = m.shape[1:]; q = (m.min(0) > 0) & (np.abs(90 - (np.arange(h) + .5) / h * 180) < 72)[:, None]; t = (m[0].astype(np.float32) - m[2]) / (m.sum(0) / 3. + 40); t = ndi.gaussian_filter(rellenar(np.clip(t, -1, 1), q, 8), 1.6, mode=("nearest", "wrap")); print("tono", np.percentile(t, [2, 50, 98])); t = np.clip((t - np.median(t)) / .45, -1, 1)
    C = np.empty((H, W, 3), np.uint16); xx = (np.arange(W) + .5) / W * wd - .5
    for r in bandas(H):  # reflectancia: medio .105; llanuras claras ~.14, material oscuro ~.075, rayos frescos hasta ~.21
        yy = (np.arange(r.start, r.stop) + .5) / H * h - .5; k = ndi.map_coordinates(t, np.meshgrid(yy, xx, indexing="ij"), order=1, mode="nearest")[..., None]; al = (.105 * (.45 + .55 * a[r] / 97))[..., None]; C[r] = u16(al * np.array([1.105, 1.0, .855], np.float32) * (1 + k * np.array([.075, 0, -.115], np.float32)))
    del a; guardar_color(C, 4096, 2, S + "/mercurio_c")

def venus(F, S):
    v = np.load(F + "/venus_dem.npy").astype(np.float32); ok = v > -32768; v = rellenar(v, ok); H, W = v.shape; lat = 90 - (np.arange(H) + .5) / H * 180   # metros sobre 6051.0 km
    med = mediana(v, 5); dis = np.abs(v - med); loc = ndi.uniform_filter(dis, 15, mode=("nearest", "wrap")); malo = dis > np.maximum(140, 3.2 * loc); print("puntos corregidos %.2f %%" % (malo.mean() * 100)); v = np.where(malo, med, v)
    for j in range(H):  # el mosaico se estira en los polos: promedio a lo largo de la longitud
        c = math.cos(math.radians(lat[j])); n = int(min(W // 4, .7 / max(c, .003))) | 1
        if n > 1: v[j] = ndi.uniform_filter1d(v[j], n, mode="wrap")
    v = ndi.gaussian_filter(v, .7, mode=("nearest", "wrap")); hueco = ndi.gaussian_filter((~ok).astype(np.float32), 5, mode=("nearest", "wrap")); n = ruido_polar(H, W, 26, 31) * 170 + ruido_polar(H, W, 9, 32) * 80 + ruido_polar(H, W, 3, 33) * 35; v += n * hueco - 800; print("maximo", v.max(), "minimo", v.min())
    guardar_onda(list(a_cubo(v[..., None], 2048, 0, 2)[..., 0]), S + "/venus_h.bin", 40.)
    r = np.load(F + "/venus_radar.npy").astype(np.float32); h2, w2 = r.shape; 
    # huecos: valen 0, pero el remuestreo les dejo un borde de 1 a ~75; ademas hay lineas finas entre pasadas (se buscan con el cierre morfologico)
    malo = r < 76; malo |= ndi.grey_closing(r, 7, mode="nearest") - r > np.maximum(20, 3.4 * ndi.uniform_filter(np.abs(r - ndi.uniform_filter(r, 5, mode="nearest")), 31, mode="nearest")); malo = ndi.binary_dilation(malo, iterations=3)
    n = ruido_polar(h2, w2, 22, 41) * 11 + ruido_polar(h2, w2, 7, 42) * 7 + ruido_polar(h2, w2, 2.5, 43) * 5; b = rellenar(r, ~malo, 12); b += n * np.clip(ndi.gaussian_filter(malo.astype(np.float32), 2.5, mode=("nearest", "wrap")) * 1.4 - .2, 0, 1); print("radar rellenado %.1f %%" % (malo.mean() * 100)); b = mediana(b, 3) * .6 + b * .4
    b2 = ndi.gaussian_filter(b, 1.1, mode=("nearest", "wrap")); la = 90 - (np.arange(h2) + .5) / h2 * 180
    for j in range(h2):
        n = int(min(w2 // 4, .8 / max(math.cos(math.radians(la[j])), .003))) | 1
        if n > 1: b2[j] = ndi.uniform_filter1d(b2[j], n, mode="wrap")
    C = np.empty((h2, w2, 3), np.uint16); xx = (np.arange(w2) + .5) / w2 * W - .5
    for q in bandas(h2):  # basalto: rugoso y joven algo mas claro que las llanuras lisas; cumbres con escarcha metalica
        yy = (np.arange(q.start, q.stop) + .5) / h2 * H - .5; z = ndi.map_coordinates(v, np.meshgrid(yy, xx, indexing="ij"), order=1, mode="nearest"); t = np.clip((b2[q] - 98) / 72, 0, 1.25)[..., None]; c = np.array([.070, .062, .054], np.float32) * (1 - t) + np.array([.150, .135, .118], np.float32) * t
        e = np.clip((z - 3900 - 260 * (np.abs(la[q])[:, None] > 40)) / 1100, 0, 1)[..., None] * np.clip(t * 1.3, .2, 1); C[q] = u16(c * (1 - e) + np.array([.215, .208, .19], np.float32) * (.72 + .28 * np.clip(t, 0, 1)) * e)
    guardar_color(C, 4096, 2, S + "/venus_c")

def estrellas(F, S):
    j = json.load(open(F + "/../npmtest/package/data/stars.8.json")); o = []; e = math.radians(23.4392911)
    for f in j["features"]:
        ra, de = map(math.radians, f["geometry"]["coordinates"]); mag = float(f["properties"]["mag"])
        try: bv = float(f["properties"]["bv"])
        except Exception: bv = .6
        x, y, z = math.cos(de) * math.cos(ra), math.cos(de) * math.sin(ra), math.sin(de)
        if mag < 7.6: o.append((x, y * math.cos(e) + z * math.sin(e), -y * math.sin(e) + z * math.cos(e), mag, bv))   # ecuatorial -> ecliptica
    o.sort(key=lambda s: s[3]); a = np.array(o, "<f4"); open(S + "/estrellas.bin", "wb").write(struct.pack("<I", len(a)) + a.tobytes()); print("estrellas", len(a), a[0])

if __name__ == "__main__":
    os.makedirs(sys.argv[3], exist_ok=True); globals()[sys.argv[1]](sys.argv[2], sys.argv[3])

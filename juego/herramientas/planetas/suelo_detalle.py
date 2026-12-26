#!/usr/bin/env python3
"""Detalle fino del suelo de la Tierra, de fotos de satelite y relieve reales.
El mapa de color del planeta tiene un punto cada 2,4 km y el relieve, tambien. Lo que falta de ahi para abajo sale de dieciseis paisajes de verdad:
de cada uno se guarda un recorte 'lejos' (102 km, 100 m por punto: color y relieve) y otro 'cerca' (12,8 km, 12,5 m por punto: color). El juego los reparte por celdas (mosaico.glsl)
segun a que paisaje se parece cada lugar (paisaje.png, tambien de aca).
Color: cociente entre la foto y la misma foto borroneada, en logaritmo, asi se multiplica sobre cualquier color de base sin aclararlo ni oscurecerlo. Se le saca la sombra que traia de las laderas. Canal A: agua.
Fuentes: compuesto Sentinel-2 de ESA WorldCover 2021 (CC BY 4.0, contiene datos Copernicus Sentinel modificados) y Terrain Tiles de AWS.
Uso: suelo_detalle.py <carpeta de descargas> <datos/planetas> [lejos|cerca|clases ...]"""
import json, math, os, sys
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import onda, s2
from procesar import natural

N = 1024
# nombre, centro del recorte de lejos, centro del de cerca, de donde sale el relieve si no es el mismo
PAISAJE = [('dunas', (27.3, 7.85), (-24.35, 15.05), None), ('arena roja', (-22.6, 129.8), (-22.5, 129.7), None), ('desierto de roca', (26.05, 33.42), (26.45, 33.35), None), ('montana seca', (30.3, 68.6), (38.7, -116.3), None),
           ('alta montana', (51.4, -116.6), (-43.75, 170.25), None), ('campos chicos', (48.2, 1.6), (48.05, 1.45), None), ('campos en damero', (42.1, -94.2), (42.1, -94.35), None), ('riego circular', (37.7, -100.9), (37.6, -100.95), None),
           ('selva', (-9.55, -69.9), (-9.2, -69.5), (-.6, 21.5)), ('lagos boreales', (54.5, -75.5), (54.6, -75.4), None), ('sabana', (12.2, 14.95), (12.3, 14.8), None), ('estepa', (49.4, 70.3), (49.5, 70.), None),
           ('lomas con bosque', (40.6, -77.6), (40.7, -77.5), None), ('lomas cortadas', (36.7, 109.3), (36.8, 109.2), None), ('taiga con rios', (61., 75.5), (61.1, 75.2), None), ('ciudad', (32.85, -97.), (28.52, -81.4), None)]

def rellena(a, m):   # huecos sin dato: promedio de lo que hay alrededor
    if m.all(): return a
    w = m.astype(np.float32); o = a.copy()
    for s in (2, 6, 20, 60, 200): g = ndi.gaussian_filter(w, s); v = np.stack([ndi.gaussian_filter(np.where(m, a[..., c], 0), s) for c in range(a.shape[-1])], -1) / np.maximum(g, 1e-4)[..., None]; k = (~m) & (g > .02); o[k] = v[k]; m = m | k
    return o
def cierra(z, s):   # z: (N + s, N + s, ...) -> (N, N, ...) que se repite sin costura; el fundido conserva el contraste
    w = np.linspace(0, 1, s, dtype=np.float32); w = w * w * (3 - 2 * w); c = np.sqrt(w * w + (1 - w) ** 2); w = w.reshape(-1, *([1] * (z.ndim - 1))); c = c.reshape(w.shape)
    for e in (0, 1): z = np.moveaxis(z, e, 0); b = z[:N].copy(); b[:s] = (z[N:N + s] * (1 - w) + z[:s] * w) / c; z = np.moveaxis(b, 0, e)
    return z
def alto(a, s): return a - ndi.gaussian_filter(a, s, mode='nearest')

def limpia(ag, k, area, largo):
    """Los rios y lagos grandes ya estan en el mapa del planeta: aca solo quedan los chicos. k: km por punto."""
    e, n = ndi.label(ag > .5); fuera = np.zeros(n + 1, bool)
    for i, s in enumerate(ndi.find_objects(e), 1): fuera[i] = (e[s] == i).sum() * k * k > area or math.hypot(s[0].stop - s[0].start, s[1].stop - s[1].start) * k > largo
    m = ndi.binary_dilation(fuera[e], iterations=3); return np.where(m, 0, ag), ndi.gaussian_filter(m.astype(np.float32), 2)
def recorte(la, lo, km, sigma, h=None):
    """Devuelve (N, N, 3) en logaritmo y (N, N) de agua, cerrados."""
    s = N // 6; px = N + s; K = km * px / N; a = s2.fotos(la, lo, K, px); m = a[..., :3].min(-1) > .0005; a = rellena(a, m); c = natural(a[..., :3], a[..., 3])
    ndwi = (a[..., 1] - a[..., 3]) / np.maximum(a[..., 1] + a[..., 3], 1e-4); ag = np.clip((ndwi + .02) / .16, 0, 1) * (a[..., :3].max(-1) < .16) * (a[..., 3] < .13); ag = ndi.median_filter(ag.astype(np.float32), 5); L = np.log(np.maximum(c, .004)); D = np.stack([L[..., k] - np.log(ndi.gaussian_filter(np.exp(L[..., k]), sigma * N / km, mode='nearest')) for k in range(3)], -1); ag, m = limpia(ag, km / N, *((90, 38) if km > 50 else (1.2, 3)))
    if h is None: h = s2.relieve(la, lo, K, px)
    gy, gx = np.gradient(ndi.gaussian_filter(h, 1.), K * 1000 / px); X = np.stack([np.clip(gx, -1.2, 1.2), np.clip(gy, -1.2, 1.2)], -1).reshape(-1, 2); X = X - X.mean(0); lu = D.mean(-1).reshape(-1); f = (np.abs(lu) < 1.2)   # sombra de las laderas segun el Sol de la foto
    b, *_ = np.linalg.lstsq(X[f], lu[f], rcond=None); r2 = 1 - ((lu[f] - X[f] @ b) ** 2).mean() / (lu[f] ** 2).mean(); D = D - (X @ b).reshape(px, px, 1); D = np.clip(D - D.mean((0, 1)) + np.log(1 / np.maximum(np.exp(D - D.mean((0, 1))).mean((0, 1)), .1)), -2.6, 2.6) * (1 - m[..., None])
    return cierra(D, s), cierra(ag - .0, s).clip(0, 1), r2

def lejos_o_cerca(sal, cual):
    P = []; E = []; H = []
    for i, (n, le, ce, re) in enumerate(PAISAJE):
        la, lo = le if cual == 'lejos' else ce; km = 102.4 if cual == 'lejos' else 12.8; D, ag, r2 = recorte(la, lo, km, 1.3 if cual == 'lejos' else .12)
        if ag.mean() < .002: ag[:] = 0
        d = D.std(); R = float(np.clip(np.percentile(np.abs(D), 99.7), .25, 2.4)); E.append(round(R, 3)); P.append(np.concatenate([np.clip(127.5 + 127.5 * D / R, 0, 255), ag[..., None] * 255], -1)); t = f'{i:2d} {n:18s} contraste {d:.3f} rango {R:.2f} agua {ag.mean():.3f} sombra quitada {r2:.2f}'
        if cual == 'lejos': s = N // 6; h = s2.relieve(*(re or le), km * (N + s) / N, N + s); z = cierra(alto(h, 1.4 * N / km), s); H.append(z); t += f' relieve {z.std():.1f} m'
        print(t, flush=True)
    onda.guardar_fotos(f'{sal}/suelo_{cual}.igf', np.stack(P), (19, 26, 26, 70), [None, [1.6, 1.], [1.6, 1.], [1.]])
    J = json.load(open(f'{sal}/suelo.json')) if os.path.exists(f'{sal}/suelo.json') else {}; J['nombres'] = [p[0] for p in PAISAJE]; J[cual] = E
    if H:
        import struct
        b = [b'IGHO', struct.pack('<I', N)]; e = []
        for z in H: p = float(np.clip(z.std() * .40, 1.5, 28)); d = onda.codifica(z, p); e.append(len(d)); b.append(struct.pack('<I', len(d)) + d)
        open(f'{sal}/suelo_relieve.bin', 'wb').write(b''.join(b)); print('relieve', f'{sum(e)/1e3:.0f} KB', [round(x / 1e3) for x in e]); J['relieve'] = [round(float(z.std()), 2) for z in H]; J['lugar'] = [list(p[3] or p[1]) for p in PAISAJE]
    json.dump(J, open(f'{sal}/suelo.json', 'w'), separators=(',', ':'))

# Ejemplos de cada paisaje repartidos por el mundo (latitud, longitud): cada lugar del mapa toma el paisaje del ejemplo al que mas se parece en color, verdor, aspereza, contraste, lagos y latitud.
EJEMPLOS = [[(27.3, 7.85), (30.5, 7.5), (20, 50.5), (18.8, 47.5), (-24.7, 15.3), (38.6, 83.5), (26.5, 26), (25.5, -2.5), (25, 12.5), (40, 102.3), (28.3, 41), (17.5, 12.5), (19.5, 27.5)],
            [(-22.6, 129.8), (-25, 137), (-21, 124), (-20, 130), (-24, 126), (-28.5, 129), (-26, 20.5), (-23.5, 141)],
            [(26.2, 33.4), (23.5, 6.2), (21, 17.5), (29.5, 12.5), (20.5, 34), (24, 40), (29.3, 33.8), (-23.5, -69.5), (26, -11), (18.5, 8.7), (31.5, 41.5), (43, 104), (28, -9), (17, 53), (30, 20)],
            [(30.3, 68.6), (29.5, 52.5), (-32.7, -69.7), (38.7, -116.3), (25.2, -100.6), (31.5, -5.5), (35, 68), (-21, -67), (41, 79), (26.2, 62), (38.8, 41), (38.5, -109.5), (36.3, 82), (32, 88), (29.5, 57.5), (15.5, 44), (34.5, 98), (37, -118), (-14.5, -73)],
            [(51.4, -116.6), (46.3, 8.5), (43, 43), (28.3, 85.6), (36, 75.5), (-43.6, 170.6), (63, -151), (51.5, -125.5), (-49.3, -73.3), (60.5, -140), (49.8, 87.5), (61.6, 8), (55.5, 158.5), (48.5, -121.2), (42.1, 80), (78.5, 16), (70, -26), (68.3, -149), (67.5, -65), (30, 95)],
            [(48.2, 1.6), (52.5, 0), (52.5, 9.5), (45, 10.5), (49.5, 32), (27, 80), (36, 116), (44.3, 26), (47, 20.5), (38.5, 33), (41.5, -4.5), (52.3, 19.5), (31, 74), (33, -7.5), (30.8, 31), (9.3, 39), (24, 90), (15, 102), (12, 8.5), (33.5, 118), (-7.5, 112), (45.5, 126), (19, 100)],
            [(42.1, -94.2), (40.3, -89), (40.5, -86.3), (51, -105.5), (47.5, -99), (52.5, -112.5), (-34.6, -61.7), (-12.9, -55.9), (-31.5, 117.5), (53, 68), (47, 41), (45.6, 39.5), (49.8, -98), (-12.5, -45.8), (-17.2, -62.3), (-34, 146.5), (52, 52), (-32.5, -57)],
            [(37.7, -100.9), (34.2, -102), (40.8, -98.8), (40.3, -102.5)],
            [(-9.5, -69.9), (-4, -64), (-2, -56), (0, 21.5), (-1, 24), (-.5, 12), (1.5, 114.2), (-5.5, 142.5), (.5, 101.8), (4, -58.5), (4, -56), (8, -77.3), (17.2, -90), (26, 97), (-1.5, 120.5), (3, 15), (5, -77), (-3, -72), (12, 107), (13.8, -85)],
            [(54.5, -75.5), (53.5, -63), (50.5, -89), (56, -97), (62, 28), (64, 32.5), (62, -112), (63.5, -98), (65.5, 20), (48, -91.5), (58.5, -73), (48.5, -56), (67.5, 35), (60, -103), (72, 90)],
            [(12.2, 14.9), (12.3, -1.5), (8, 29), (-2.5, 35), (-15, 25), (-14, 38), (-10, -49), (-14, 18), (-20, 23), (-19, 29), (6.5, -69.5), (-15.5, 133), (7.5, 22), (-23, -61), (18, 76), (-6, 33), (-9, -41), (13.5, -6), (-19, 17), (-21, 144), (20, -99.5), (-24, 29)],
            [(49.4, 70.3), (47.5, 60), (46.5, 110), (-46, -69), (-41.5, -68), (42.5, -107.5), (47, -107.5), (46, 45), (43.8, 115), (34.5, -105), (35, 39.5), (-31.5, 22), (-31, 128), (-37, -66), (46, 70), (34, 1), (31.3, -103), (50, 113), (39, 64)],
            [(40.6, -77.6), (38.5, -80.5), (36, -93.5), (48.2, 8.3), (45, 3.3), (47.5, 25), (39.5, 140.7), (33.8, 133.5), (37.5, 128.5), (25.5, 114), (27, 110), (36, -82), (45.5, -69.5), (46.5, 136.5), (49, 13), (43, -6.5), (-42.5, 146), (-39, 175), (-33.5, 150.3), (-24.5, -48.7), (-41, -73), (44.5, -123.7), (21.5, 104.5), (28.3, 119.5), (19.5, 103), (54, 57.5), (15.3, -90.5), (44, 18), (32.5, -83), (57, -4.5), (23, 121)],
            [(36.7, 109.3), (37.5, 111), (36, 106), (43.7, -102.3), (47.7, -107), (10, 38)],
            [(61, 75.5), (58, 82), (63, 70), (63, 125), (66.3, -145.5), (62, 100), (65, -127), (63, 55), (52, 130), (64.5, -157), (58.5, -117), (62.5, 43), (70, 135), (68, 160), (57, 100)]]

def medidas(F, g, P, paso=1500, mg=60):
    """Lo que se mira de cada lugar, en cuadros de P x 2,2 km y suavizado a unos 50 km. Va por franjas de latitud, para no llenar la memoria."""
    from procesar import merc_a_equi
    c = np.load(F + '/tierra_s2.npy', mmap_mode='r'); cb = np.load(F + '/tierra_s2_cob.npy', mmap_mode='r'); H, W = cb.shape; h = merc_a_equi(np.load(F + '/tierra_merc.npy', mmap_mode='r'), H, W, -3500., 2750.).astype(np.float32); R = []; G = lambda x, s=12: ndi.gaussian_filter(x.astype(np.float32), s, mode=('nearest', 'wrap'), truncate=3.5)
    for q in range(0, H, paso):
        z = slice(max(q - mg, 0), min(q + paso + mg, H)); a = np.asarray(c[z]).astype(np.float32) / 1e4; ok = np.asarray(cb[z]) > 90; hh = h[z]; nir = a[..., 3]; ti = ok & (hh > 0); ag = ((a[..., 1] - nir) / np.maximum(a[..., 1] + nir, 1e-4) > .05) & (a[..., :3].max(-1) < .25); lago = G(ag & ti) / np.maximum(G(ti), 1e-3); ti &= ~ag; w = G(ti); d = np.maximum(w, 1e-3)
        lum = np.log(np.maximum(a[..., 1], .01)); lf = G(np.where(ti, lum, 0), 3) / np.maximum(G(ti, 3), 1e-3); r = ndi.maximum_filter(hh, 5) - ndi.minimum_filter(hh, 5); L = [a[..., k] for k in range(3)] + [(nir - a[..., 0]) / np.maximum(nir + a[..., 0], 1e-3), r, (lum - lf) ** 2]; o = np.stack([G(np.where(ti, x, 0)) / d for x in L] + [lago, w], -1); f = np.arange(P // 2, H, P); f = f[(f >= q) & (f < min(q + paso, H))] - z.start; R.append(o[f][:, P // 2::P])
    M = np.concatenate(R); B = [np.maximum(M[..., k], v) for k, v in enumerate((.01, .01, .005))]; br = B[1]; con = np.sqrt(M[..., 5]); lat = np.abs(90 - (np.arange(H // P) + .5) * P / 50)[:, None] * np.ones((1, W // P)); hay = M[..., 7] > .06
    X = np.stack([np.log(br) / .45, np.log(B[0] / br) / .16, np.log(B[2] / br) / .16, M[..., 3] / .13, np.log(np.maximum(M[..., 4], 6)) / .55, np.log(np.maximum(con, .02)) / .40, np.minimum(M[..., 6], .3) / .05, lat / 13], -1).astype(np.float32)
    j = ndi.distance_transform_edt(~hay, return_distances=False, return_indices=True)   # islas y polos: lo que haya mas cerca
    np.savez(g, X=X[j[0], j[1]], con=con[j[0], j[1]], br=br[j[0], j[1]], hay=hay, lat=lat)

def nevada(F, C=.5):
    """Altura desde la que hay nieve todo el ano, en una grilla de C grados: la que mejor separa la nieve permanente de lo demas en cada lugar; donde no hay montanas nevadas, la de los vecinos y al final la del clima."""
    import math; from scipy import ndimage as ndi; from procesar import merc_a_equi
    g = F + '/_nevada.npy'
    if os.path.exists(g): return np.load(g)
    s = np.load(F + '/usos_nieve.npy', mmap_mode='r'); hay = np.load(F + '/usos_hay.npy', mmap_mode='r'); H, W = s.shape; h = merc_a_equi(np.load(F + '/tierra_merc.npy', mmap_mode='r'), H, W, -3500., 2750.); n = int(H * C / 180); ny, nx, nb = H // n, W // n, 84; S = np.zeros((ny, nx, nb), np.float32); N = np.zeros_like(S); cx = np.arange(W) // n
    for j in range(ny):
        q = slice(j * n, j * n + n); v = s[q].astype(np.float32) / 255; ok = hay[q].astype(np.float32) / 255 * (h[q] > 1); k = (cx[None] * nb + np.clip(h[q] / 100, 0, nb - 1).astype(np.int64)).ravel(); S[j] = np.bincount(k, (v * ok).ravel(), nx * nb).reshape(nx, nb); N[j] = np.bincount(k, ((1 - v) * ok).ravel(), nx * nb).reshape(nx, nb)
    S = ndi.gaussian_filter(S, (.8, .8, 0), mode=('nearest', 'wrap', 'nearest')); N = ndi.gaussian_filter(N, (.8, .8, 0), mode=('nearest', 'wrap', 'nearest')); z = np.zeros((ny, nx, 1), np.float32)
    costo = np.concatenate([z, np.cumsum(S, 2)], 2) + np.concatenate([np.cumsum(N[..., ::-1], 2)[..., ::-1], z], 2); T = np.argmin(costo, 2) * 100.; w = S.sum(2) / (n * n); w = np.minimum(w, .05) * (T < nb * 100 - 50)   # sin nieve el minimo cae arriba de todo: no opina
    la = 90 - (np.arange(ny) + .5) * C; a = np.abs(la); base = np.interp(a - np.where(la < 0, 4, 0), [0, 20, 32, 45, 52, 60, 70, 80, 90], [5000, 5500, 5200, 3000, 2500, 1600, 900, 300, 0])[:, None] * np.ones((1, nx)); num, den = T * w, w.copy()
    for r, p in ((1.5, 1e-2), (4, 1e-3), (10, 1e-4)): num += p * ndi.gaussian_filter(T * w, r, mode=('nearest', 'wrap')); den += p * ndi.gaussian_filter(w, r, mode=('nearest', 'wrap'))
    T = (num + base * 2e-8) / (den + 2e-8); T[la < -60] = 0; T = ndi.gaussian_filter(T, .6, mode=('nearest', 'wrap')); np.save(g, T.astype(np.float32)); return T.astype(np.float32)

def clases(F, sal, M=256):
    """Mapa de paisajes: seis caras de M x M (R: paisaje, V: cuanto se marca el color, A: altura de las nieves permanentes / 32 m). F: carpeta con tierra_s2.npy, tierra_s2_cob.npy, tierra_merc.npy."""
    from PIL import Image; from scipy import ndimage as ndi; nv = nevada(F)
    P = 5; g = F + '/_medidas.npz'
    if not os.path.exists(g): medidas(F, g, P)
    z = np.load(g); X, con, br, hay, lat = (z[k] for k in ('X', 'con', 'br', 'hay', 'lat')); H, W = X.shape[0] * P, X.shape[1] * P
    ij = lambda la, lo: (min(int((90 - la) * 50 / P), H // P - 1), int((lo + 180) * 50 / P) % (W // P)); D = np.full((len(EJEMPLOS),) + lat.shape, 1e9, np.float32); LA = 90 - (np.arange(H // P) + .5) * P / 50; LO = (np.arange(W // P) + .5) * P / 50 - 180
    for k, E in enumerate(EJEMPLOS):
        for la, lo in E: D[k] = np.minimum(D[k], np.sqrt(((X - X[ij(la, lo)]) ** 2).sum(-1)))
    D[7][~((LA[:, None] > 31) & (LA[:, None] < 43) & (LO > -105) & (LO < -97))] = 1e9; D[1][~(LA < -14)] = 1e9; hielo = (br > .55) | (LA[:, None] < -60); K = np.argmin(D, 0); K = K.astype(np.uint8)
    cp = np.array([con[ij(*p[1])] for p in PAISAJE]); G = np.clip(con / cp[K], .30, 1.35); K[hielo] = 0; G[hielo] = .35; O = np.zeros((6 * M, M, 3), np.uint8); t = (np.arange(M) + .5) / M * 2 - 1; s_, t_ = np.meshgrid(t, t)
    for f in range(6): u = np.ones_like(s_); x, y, z = [(u, -t_, -s_), (-u, -t_, s_), (s_, u, t_), (s_, -u, -t_), (s_, -t_, u), (-s_, -t_, -u)][f]; la = np.degrees(np.arctan2(z, np.hypot(x, y))); lo = np.degrees(np.arctan2(y, x)); y = np.clip(((90 - la) * 50 / P).astype(int), 0, H // P - 1); x = ((lo + 180) * 50 / P).astype(int) % (W // P); O[f * M:f * M + M, :, 0] = K[y, x]; O[f * M:f * M + M, :, 1] = np.rint(G[y, x] / 1.35 * 255); O[f * M:f * M + M, :, 2] = np.clip(np.rint(ndi.map_coordinates(nv, [(90 - la) / 180 * nv.shape[0] - .5, (lo + 180) / 360 * nv.shape[1] - .5], order=1, mode='grid-wrap') / 32), 0, 255)
    Image.fromarray(O).save(sal + '/tierra_paisaje.png', optimize=True); t = hay & ~hielo; print('paisajes', {PAISAJE[k][0]: round(float((np.cos(np.radians(lat)) * (t & (K == k))).sum() / (np.cos(np.radians(lat)) * t).sum()), 3) for k in range(15)}, os.path.getsize(sal + '/tierra_paisaje.png'), 'bytes'); np.save(sal + '/_clases.npy', np.where(t, K, 255).astype(np.uint8)); np.save(sal + '/_gan.npy', G.astype(np.float32))

if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    s2.carpeta(sys.argv[1]); os.makedirs(sys.argv[2], exist_ok=True)
    for q in sys.argv[3:] or ['lejos', 'cerca']:
        if q.startswith('clases='): clases(q[7:], sys.argv[2])
        else: lejos_o_cerca(sys.argv[2], q)

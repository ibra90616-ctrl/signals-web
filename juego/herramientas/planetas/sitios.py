#!/usr/bin/env python3
"""Las zonas de la Tierra donde hay bases, con foto, costa y relieve de verdad: Florida, el sur de Texas y el desierto de Nevada.
El mapa del planeta tiene un punto cada 2,4 km. Alrededor de cada base se guardan recortes cada vez mas finos: 409,6 km a 200 m por punto, 51,2 km a 25 m y, en cada lugar, 12,8 km a 12,5 m.
Son planos tangentes: x al este, filas de sur a norte. El color sale con la misma receta que el del planeta (procesar.py), asi que en el borde se funden. Aparte va la distancia de cada punto a la orilla.
Fuentes: compuesto Sentinel-2 y mapa de cobertura de ESA WorldCover 2021 (CC BY 4.0, contiene datos Copernicus Sentinel modificados) y Terrain Tiles de AWS (en esta zona, relieve 3DEP del USGS).
Uso: sitios.py <carpeta de descargas> <carpeta con tierra_caras.npy> <salida> [solo_ver]
Salidas: sitios_c.igf y sitios_agua.igf (recortes de 2048 puntos), sitios_fc.igf y sitios_fagua.igf (los de 1024), sitios_h.bin (relieve) y sitios.json."""
import json, math, os, re, struct, sys, time, zlib
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from scipy import ndimage as ndi
import s2, usos
from procesar import BANDAS, natural, srgb8, direccion

ZONAS = [('florida', 28.51, -80.745), ('texas', 25.99, -97.16), ('nevada', 40.87, -119.10)]
LADOS = [409.6, 51.2]                 # km, a 2048 puntos por lado
FINOS = [('complejo', 28.590, -80.600, 0), ('patio', 28.5912, -80.8362, 0), ('club', 28.4069, -80.9615, 0), ('gigantes', 25.99, -97.16, 1)]   # 12,8 km a 1024 puntos
RELIEVE = {(2, 0): 9., (2, 1): 2.5}    # (zona, lado) -> paso de compresion en metros: donde hay montanas. A 1024 puntos por lado
VELO = [.016, .038, .0]                # lo que el satelite suma por el brillo del mar y la bruma: el rojo que mide a diez kilometros de la costa, donde el agua ya casi no devuelve nada
ORILLA = {409.6: 2400., 51.2: 240., 12.8: 240.}   # km de lado -> hasta que distancia de la orilla (m) se guarda cuanto falta para llegar a ella
SECO = {2: 1190.4}                    # zona -> altura del lago seco donde esta la base (m)

def cubo_en(P, la, lo):
    """Lee el mapa del planeta (seis caras) en esas latitudes y longitudes."""
    a, b = np.radians(la), np.radians(lo); d = np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1); N = P.shape[1]; o = np.zeros(la.shape + (P.shape[-1],), np.float32); m = np.argmax(np.abs(d), -1)
    for eje in range(3):
        for sg in (0, 1):
            q = (m == eje) & ((d[..., eje] < 0) == bool(sg))
            if not q.any(): continue
            x, y, z = (d[q][:, i] for i in range(3)); f = eje * 2 + sg; k = np.abs(d[q][:, eje])
            s, t = [(-z / k, -y / k), (z / k, -y / k), (x / k, z / k), (x / k, -z / k), (x / k, -y / k), (-x / k, -y / k)][f]; u, v = (s + 1) * .5 * N - .5, (t + 1) * .5 * N - .5
            for c in range(P.shape[-1]): o[q, c] = ndi.map_coordinates(P[f, ..., c].astype(np.float32), [v, u], order=1, mode='nearest')
    return o
def lineal(x): x = x / 255.; return np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)

_K = {}
def cobertura(lat, lon, km, px):
    """Clase de WorldCover en cada punto de una ventana cuatro veces mas fina que la pedida; devuelve la fraccion de agua, de ciudad y de arboles."""
    if not _K:
        f = s2.GUARDA + 'lista_wc.txt'
        if not os.path.exists(f): open(f, 'w').write('\n'.join(usos.lista()))
        for k in open(f).read().split(): m = re.search(r"_([NS])(\d\d)([EW])(\d\d\d)_Map", k); _K[(int(m[2]) * (1 if m[1] == 'N' else -1), int(m[4]) * (1 if m[3] == 'E' else -1))] = k
    M = 3; la, lo = s2.plano(lat, lon, km, px * M); o = np.zeros(la.shape, np.uint8); quiero = km / px / M
    for a in range(math.floor(la.min() / 3) * 3, math.floor(la.max() / 3) * 3 + 1, 3):
        for g in range(math.floor(lo.min() / 3) * 3, math.floor(lo.max() / 3) * 3 + 1, 3):
            m = (la >= a) & (la < a + 3) & (lo >= g) & (lo < g + 3); k = _K.get((a, g))
            if not m.any(): continue
            if not k: o[m] = 80; continue   # mar abierto
            o[m] = clase(k, a, g, la[m], lo[m], quiero)
    f = lambda c: np.isin(o, c).reshape(px, M, px, M).mean((1, 3), dtype=np.float32); return f((80, 0)), f((50,)), f((10, 95))
_V = {}
def vistas(k):
    if k not in _V:
        h = usos.pide(usos.BASE + k, 0, 262143); p = struct.unpack("<I", h[4:8])[0]; r = []
        while p:
            n = struct.unpack_from("<H", h, p)[0]; t = {}
            for i in range(n):
                g, ty, c, v = struct.unpack_from("<HHII", h, p + 2 + i * 12)
                if g in (256, 322, 324, 325):
                    if c > 1: z = h if v + 4 * c <= len(h) else None; t[g] = struct.unpack(f"<{c}I", h[v:v + 4 * c] if z else usos.pide(usos.BASE + k, v, v + 4 * c - 1))
                    else: t[g] = (v & 0xffff if ty == 3 else v,)
            r.append((t[256][0], t[322][0], t[324], t[325])); p = struct.unpack_from("<I", h, p + 2 + n * 12)[0]
        _V[k] = r
    return _V[k]
def clase(k, a, g, la, lo, quiero):
    W, T, of, sz = min((v for v in vistas(k) if 333.6 / v[0] <= quiero * 1.3), default=vistas(k)[0], key=lambda v: v[0]); nx = (W + T - 1) // T; y = np.clip(((a + 3 - la) / 3 * W).astype(int), 0, W - 1); x = np.clip(((lo - g) / 3 * W).astype(int), 0, W - 1); y0, y1, x0, x1 = y.min() // T, y.max() // T, x.min() // T, x.max() // T
    def bl(q):
        n = q[0] * nx + q[1]; f = s2.GUARDA + f'w{a}_{g}_{W}_{n}.npy'
        if os.path.exists(f): return np.load(f)
        v = np.frombuffer(zlib.decompress(usos.pide(usos.BASE + k, of[n], of[n] + sz[n] - 1)), np.uint8).reshape(T, T) if sz[n] else np.zeros((T, T), np.uint8); np.save(f, v); return v
    with ThreadPoolExecutor(12) as ex: G = list(ex.map(bl, [(j, i) for j in range(y0, y1 + 1) for i in range(x0, x1 + 1)]))
    c = x1 - x0 + 1; M = np.concatenate([np.concatenate(G[r * c:r * c + c], 1) for r in range(y1 - y0 + 1)], 0); return M[y - y0 * T, x - x0 * T]

def rellena(c, w):
    """Completa lo que falta (w = 0) con lo de alrededor, de fino a grueso y de vuelta. w: cuanto pesa cada punto."""
    P = [(c * w[..., None], w)]
    while P[-1][1].shape[0] > 4: a, b = P[-1]; n = b.shape[0] // 2; P.append((a.reshape(n, 2, n, 2, 3).mean((1, 3)), b.reshape(n, 2, n, 2).mean((1, 3))))
    r = P[-1][0].sum((0, 1), keepdims=True) / max(P[-1][1].sum(), 1e-9) * np.ones_like(P[-1][0])
    for a, b in reversed(P):
        n = b.shape[0]; a = np.stack([ndi.gaussian_filter(a[..., k], 1.1, mode='nearest') for k in range(3)], -1); b = ndi.gaussian_filter(b, 1.1, mode='nearest')
        if r.shape[0] < n: i = (np.arange(n) + .5) / 2 - .5; y, x = np.meshgrid(i, i, indexing='ij'); r = np.stack([ndi.map_coordinates(r[..., k], [y, x], order=1, mode='nearest') for k in range(3)], -1)
        k = np.clip(b / .02, 0, 1)[..., None]; r = r * (1 - k) + a / np.maximum(b, 1e-9)[..., None] * k
    return r.astype(np.float32)
def grano(n, km, semilla):
    """Ruido suave de varias escalas, de -1 a 1: lo que tiene de disparejo un suelo liso."""
    g = np.random.default_rng(semilla); o = np.zeros((n, n), np.float32); a = 1.; e = max(8, n // 16)
    while e >= 2: k = n // e + 3; z = g.standard_normal((k, k)).astype(np.float32); y, x = np.meshgrid(np.arange(n) / e + .5, np.arange(n) / e + .5, indexing='ij'); o += a * ndi.map_coordinates(z, [y, x], order=3, mode='nearest'); a *= .62; e //= 2
    return o / o.std() * .5
def suave(m, s): return ndi.gaussian_filter(m.astype(np.float32), s)
def chicos(m, menor):
    """Los pedazos de m que tienen menos de `menor` puntos."""
    l, n = ndi.label(m); c = np.bincount(l.ravel(), minlength=n + 1); c[0] = menor; return (c < menor)[l]
def relieve(lat, lon, km, px):
    h = s2.relieve(lat, lon, km, px).astype(np.float32); m = ndi.median_filter(h[::4, ::4], 9).repeat(4, 0).repeat(4, 1)[:px, :px]; return np.where(np.abs(h - m) > 900, m, h)   # puntos sueltos danados
def lecho(h, p, alto):
    """El fondo del lago seco: lo que esta a esa altura y es liso como una mesa."""
    g = suave(h, max(1., .10 / p)); y, x = np.gradient(g, p * 1000); m = (np.abs(g - alto) < 14) & (np.hypot(x, y) < .0035); m = ndi.binary_opening(m, iterations=max(1, int(.12 / p))); l, n = ndi.label(m); c = np.bincount(l.ravel()); c[0] = 0; m = np.isin(l, np.nonzero(c * p * p > 6)[0]); return ndi.binary_fill_holes(m)
def orilla(agua, p, D):
    """Distancia a la orilla en vez de fraccion de agua: 0,5 en la orilla, hacia 1 mar adentro y hacia 0 tierra adentro, con la raiz para tener mas detalle cerca. p: metros por punto; D: alcance (m)."""
    m = agua > .5; d = np.where(m, ndi.distance_transform_edt(m) - .5, .5 - ndi.distance_transform_edt(~m)); d = np.where((agua > .02) & (agua < .98), np.where(np.abs(d) < 1.2, agua - .5, d), d); d = ndi.gaussian_filter(d, .55) * p; s = np.clip(d / D, -1, 1); return .5 + .5 * np.sign(s) * np.sqrt(np.abs(s))
def mezcla_mar(k):
    """Cuanto manda el satelite en el mar de la zona, de 0 a 1, a 400 m por punto. Solo mide en cuadros cerca de tierra (y alrededor de cada boya): se va fundiendo con el color del planeta antes de que se corte. En lagunas y lagos, siempre."""
    lat, lon = min(((la, lo) for n, la, lo in ZONAS), key=lambda c: abs(c[0] - k[0]) + abs(c[1] - k[1])); px = 1024; p = LADOS[0] / px; B = s2.fotos(lat, lon, LADOS[0], px); mar = cobertura(lat, lon, LADOS[0], px)[0] > .5; hay = B[..., :3].max(-1) > .001; hay &= ~(chicos(hay, 150 / p / p) & mar)
    l, n = ndi.label(mar); i = np.arange(1, n + 1); abierto = np.isin(l, i[ndi.sum(~hay, l, i) * p * p > 300]) if n else mar; dn = ndi.distance_transform_edt(hay | ~abierto) * p; dt = ndi.distance_transform_edt(mar) * p; q = np.clip(dn / 6, 0, 1); return lat, lon, suave(np.where(abierto, q * q * (3 - 2 * q) * np.exp(-(dt / 6.) ** 2), 1.), 1.5)
def recorte(k):
    """Un recorte: (px, px, 3) color sRGB y (px, px) agua, de 0 a 255, con la fila 0 al sur."""
    lat, lon, km, px, seco, velo = k; P = np.load(CARAS, mmap_mode='r'); B = s2.fotos(lat, lon, km, px); la, lo = s2.plano(lat, lon, km, px); q = cubo_en(P, la, lo); base = lineal(q[..., :3]); agua = cobertura(lat, lon, km, px)[0]; hay = B[..., :3].max(-1) > .001; p = km / px
    sat = np.maximum(np.stack([B[..., 2], B[..., 1], B[..., 0]], -1) @ BANDAS.T, .002); tierra = natural(B[..., :3], B[..., 3]); Y = np.array([.2126, .7152, .0722], np.float32); lu = tierra @ Y
    if seco: # en el desierto solo quedan los lagos de verdad: grandes, oscuros y bien vistos
        l, n = ndi.label(agua > .4); i = np.arange(1, n + 1); bien = (ndi.sum(np.ones_like(lu), l, i) * p * p > 1.5) & (ndi.mean(hay, l, i) > .8) & (ndi.mean(np.where(hay, sat[..., 0], 0), l, i) < .06); agua = agua * suave(ndi.binary_dilation(np.isin(l, i[bien]), iterations=2), 1.)
    w = agua[..., None]; mar = agua > .5
    # tierra: el satelite toma por nubes lo muy claro (los lagos secos) y deja el hueco; se completa con lo mas claro de alrededor. Donde los agarro con agua de lluvia, tambien
    charco = (agua < .3) & (sat[..., 2] > sat[..., 0] * 1.04) & (lu > .10); charco = ndi.binary_dilation(charco, iterations=max(1, int(.15 / p))) & (agua < .3); ok = hay & ~mar & ~charco
    if seco: s = suave(~hay, .35 / p) > .02; ro, az = sat[..., 0], sat[..., 2]; ok &= ~(s & ((ro - az > .42 * (ro + az)) | (az > ro * .93) | (lu < .10))) & ~ndi.binary_dilation(~hay)   # al lado de los huecos el satelite deja restos de barro y de agua
    fa = ~ok & ~mar; t = np.zeros_like(lu)
    if fa.any(): r = rellena(tierra, ok * np.clip(lu / .30, .02, 2) ** (3 if seco else 1) + 1e-9); t = np.maximum(np.clip(suave(fa, max(1., .10 / p)) * 2, 0, 1), fa)[..., None]; tierra = tierra * (1 - t) + r * (1 + .05 * grano(px, km, 5)[..., None]) * t
    if seco: # el lecho, seco y parejo: arcilla clara, con lo que tiene de disparejo y las marcas de las orillas viejas
        h = relieve(lat, lon, km, px); m = lecho(h, p, seco); v = ok & m; c = np.median(tierra[v & (lu > np.percentile(lu[v], 70))], 0); c = c * .72 + (c @ Y) * .28; b = v & (lu > .55 * (c @ Y)); s = max(2., .45 / p); g = suave(lu * b, s) / np.maximum(suave(b, s), 1e-3); ondas = 1.05 * np.clip(np.where(suave(b, s) > .05, g / (c @ Y), .95), .82, 1.08); ondas = suave(ondas, s); f = np.where(b, np.clip(lu / np.maximum(g, .02), .90, 1.08), 1.); f = suave(f, .7); a = suave(m, max(1., .12 / p))[..., None]; a = np.clip(a * 1.6 - .3, 0, 1); a = a * a * (3 - 2 * a)
        tierra = tierra * (1 - a) + c * (ondas * (1 + (f - 1) * .8) * (1 + .035 * grano(px, km, 9)))[..., None] * a
    # mar: turbio y verdoso contra la costa, azul mar adentro (cuanto manda el satelite se calcula una vez por zona, asi los recortes de una misma zona coinciden)
    la1, lo1, K = mezcla_mar(k); a, b = np.radians(la1), np.radians(lo1); u = np.array([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)]); e = np.array([-np.sin(b), np.cos(b), 0]); nn = np.cross(u, e); a, b = np.radians(la), np.radians(lo); D = np.stack([np.cos(a) * np.cos(b), np.cos(a) * np.sin(b), np.sin(a)], -1); z = 6371. / (D @ u) / LADOS[0] * K.shape[0]; k = ndi.map_coordinates(K, [K.shape[0] / 2 - .5 - (D @ nn) * z, K.shape[0] / 2 - .5 + (D @ e) * z], order=1, mode='nearest')[..., None]
    lejos = rellena(base, (q[..., 3] > 251) + 1e-7) if mar.any() else base; bm = np.maximum(B[..., [2, 1, 0]] - velo, B[..., [2, 1, 0]] * .22) @ BANDAS.T; mar = np.maximum(bm, np.array([.0026, .0060, .0080], np.float32)) * .92 * k + lejos * (1 - k); return srgb8(tierra * (1 - w) + mar * w)[::-1], np.rint(np.clip(orilla(agua, p * 1000, ORILLA[km]), 0, 1) * 255).astype(np.uint8)[::-1]
def mete(G, F, km, kf):
    """El recorte fino, promediado, en el medio del ancho: asi los dos dicen lo mismo."""
    n = G.shape[0]; m = int(round(n * kf / km)); f = F.shape[0] // m; a = F.reshape(m, f, m, f, -1).astype(np.float32); a = (srgb8(lineal(a).mean((1, 3))) if F.ndim == 3 else np.rint(a.mean((1, 3)))[..., 0]).astype(np.float32); i = (n - m) // 2; x = np.abs((np.arange(m) + .5) / m * 2 - 1); w = 1 - np.clip((np.maximum(x[:, None], x[None]) - .80) / .18, 0, 1); w = w if F.ndim == 2 else w[..., None]
    G[i:i + m, i:i + m] = np.rint(G[i:i + m, i:i + m] * (1 - w) + a * w).astype(np.uint8)

if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    G, F, S = sys.argv[1:4]; CARAS = F + '/tierra_caras.npy'; s2.carpeta(G); t0 = time.time(); T = [(la, lo, km, 2048, SECO.get(z), VELO[z]) for z, (n, la, lo) in enumerate(ZONAS) for km in LADOS] + [(la, lo, 12.8, 1024, SECO.get(z), VELO[z]) for n, la, lo, z in FINOS]
    with ProcessPoolExecutor(3) as ex: R = list(ex.map(recorte, T))
    C, A = (np.stack([r[i] for r in R[:len(ZONAS) * 2]]) for i in (0, 1)); FC, FA = (np.stack([r[i] for r in R[len(ZONAS) * 2:]]) for i in (0, 1)); print(f'recortes: {time.time() - t0:.0f} s')
    for z in range(len(ZONAS)): mete(C[z * 2], C[z * 2 + 1], *LADOS)
    if len(sys.argv) > 4: np.savez(S + '/_sitios.npz', C=C, A=A, FC=FC, FA=FA); sys.exit()
    import onda
    onda.guardar_fotos(S + '/sitios_c.igf', C, (12, 20, 20), [None, [1.6, 1.], [1.6, 1.]]); onda.guardar_fotos(S + '/sitios_agua.igf', A[..., None], (30,)); onda.guardar_fotos(S + '/sitios_fc.igf', FC, (7, 14, 14), [None, [1.6, 1.], [1.6, 1.]]); onda.guardar_fotos(S + '/sitios_fagua.igf', FA[..., None], (30,)); hb = b''; J = []
    for z, (n, la, lo) in enumerate(ZONAS):
        for i, km in enumerate(LADOS):
            r = dict(zona=z, fino=0, capa=z * 2 + i, lat=la, lon=lo, km=km, orilla=ORILLA[km])
            if (z, i) in RELIEVE: b = onda.codifica(relieve(la, lo, km, 1024)[::-1].copy(), RELIEVE[z, i]); r.update(alto_en=len(hb), alto_b=len(b), alto_n=1024); hb += b; print(n, km, 'relieve', len(b))
            J.append(r)
    for i, (n, la, lo, z) in enumerate(FINOS): J.append(dict(zona=z, fino=1, capa=i, lat=la, lon=lo, km=12.8, orilla=ORILLA[12.8]))
    open(S + '/sitios_h.bin', 'wb').write(hb); open(S + '/sitios.json', 'w').write('{"recortes": [\n' + ',\n'.join(json.dumps(r) for r in J) + '\n]}\n')
    for f in ('sitios_c.igf', 'sitios_agua.igf', 'sitios_fc.igf', 'sitios_fagua.igf', 'sitios_h.bin'): print(f, os.path.getsize(S + '/' + f))
    print(f'{time.time() - t0:.0f} s')

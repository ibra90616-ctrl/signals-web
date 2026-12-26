"""Lee ventanas del compuesto anual Sentinel-2 de ESA WorldCover 2021 (bandas B4, B3, B2 y B8 a 10 m, CC BY 4.0, registro abierto de AWS) y del relieve de Terrain Tiles.
Todo se proyecta a un plano local cuadrado: x al este, filas de norte a sur. Los bloques bajados quedan guardados para no pedirlos dos veces."""
import functools, io, math, os, re, struct, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, imagecodecs
from PIL import Image
from scipy.ndimage import map_coordinates

BASE = "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/"; GUARDA = None
def carpeta(d):
    global GUARDA; GUARDA = os.path.join(d, ''); os.makedirs(GUARDA, exist_ok=True)
def pide(u, a=None, b=None):
    for i in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"Range": f"bytes={a}-{b}"} if a is not None else {}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404): return None
            err = e
        except Exception as e: err = e
        time.sleep(1 + i)
    raise RuntimeError(f"{u}: {err}")
@functools.lru_cache(None)
def lista():
    f = GUARDA + 'lista.txt'
    if not os.path.exists(f):
        o = []; t = None
        while True:
            x = pide(BASE + "?list-type=2&max-keys=1000&prefix=rgbnir/2021/" + ("&continuation-token=" + urllib.request.quote(t, safe="") if t else "")).decode(); o += re.findall(r"<Key>([^<]+\.tif)</Key>", x); m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
            if not m: break
            t = m[1]
        open(f, 'w').write('\n'.join(o))
    d = {}
    for k in open(f).read().split(): m = re.search(r"_([NS])(\d\d)([EW])(\d\d\d)_", k); d[(int(m[2]) * (1 if m[1] == 'N' else -1), int(m[4]) * (1 if m[3] == 'E' else -1))] = k
    return d
@functools.lru_cache(400)
def niveles(k):
    """Vistas del GeoTIFF: ancho, lado de bloque y donde esta cada bloque."""
    h = pide(BASE + k, 0, 262143); big = struct.unpack("<H", h[2:4])[0] == 43; p = struct.unpack("<Q", h[8:16])[0] if big else struct.unpack("<I", h[4:8])[0]; r = []
    while p and p + 8 < len(h):
        n, q, s = (struct.unpack_from("<Q", h, p)[0], p + 8, 20) if big else (struct.unpack_from("<H", h, p)[0], p + 2, 12); t = {}
        for i in range(n):
            e = q + i * s; tag, ty = struct.unpack_from("<HH", h, e); c = struct.unpack_from("<Q" if big else "<I", h, e + 4)[0]; v = e + (12 if big else 8); z = {3: 2, 4: 4, 16: 8}.get(ty, 1) * c; f = {3: "H", 4: "I", 16: "Q"}.get(ty)
            if z > (8 if big else 4): v = struct.unpack_from("<Q" if big else "<I", h, v)[0]
            if f and tag in (256, 257, 322, 323, 324, 325): t[tag] = struct.unpack(f"<{c}{f}", h[v:v + z] if v + z <= len(h) else pide(BASE + k, v, v + z - 1))
        if 322 in t: r.append((t[256][0], t[322][0], t[324], t[325]))
        p = struct.unpack_from("<Q" if big else "<I", h, q + n * s)[0]
    return r
def plano(lat, lon, km, px):
    s = (np.arange(px) + .5) / px * km - km / 2; X, Y = np.meshgrid(s, -s); R = 6371.; la, lo = math.radians(lat), math.radians(lon); U = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]); E = np.array([-math.sin(lo), math.cos(lo), 0]); V = np.cross(U, E)
    P = U * R + E * X[..., None] + V * Y[..., None]; P /= np.linalg.norm(P, axis=-1, keepdims=True); return np.degrees(np.arcsin(P[..., 2])), np.degrees(np.arctan2(P[..., 1], P[..., 0]))   # plano tangente: el mismo que usa el juego
def _junta(f, px, la, lo, orden=1):
    """Recorre los grados que toca la ventana y pide a f(a, g, m) lo que cae en cada uno."""
    o = np.zeros((px, px, 4), np.float32)
    for a in range(math.floor(la.min()), math.floor(la.max()) + 1):
        for g in range(math.floor(lo.min()), math.floor(lo.max()) + 1):
            m = (np.floor(la) == a) & (np.floor(lo) == g)
            if m.any(): v = f(a, g, m); o[m] = 0 if v is None else v
    return o
def fotos(lat, lon, km, px):
    """(px, px, 4) reflectancia B4, B3, B2, B8, de la vista mas gruesa que alcanza para ese tamano de pixel. 0 = sin dato."""
    la, lo = plano(lat, lon, km, px); quiero = km / px
    def uno(a, g, m):
        k = lista().get((a, g))
        if not k: return None
        L = niveles(k); W, tw, of, sz = min((l for l in L if 111.2 / l[0] <= quiero * 1.25), default=L[0], key=lambda l: l[0]); nx = (W + tw - 1) // tw; y = (a + 1 - la[m]) * W - .5; x = (lo[m] - g) * W - .5
        # un bloque de mas por lado para interpolar; las ventanas que cruzan de grado pierden medio pixel en la costura
        x0, x1 = max(0, int(x.min()) - 2) // tw, min(W - 1, int(x.max()) + 2) // tw; y0, y1 = max(0, int(y.min()) - 2) // tw, min(W - 1, int(y.max()) + 2) // tw
        def bl(q):
            j, i = q; n = j * nx + i; f = GUARDA + f's{a}_{g}_{W}_{n}.npy'
            if os.path.exists(f): return np.load(f)
            v = np.zeros((tw, tw, 4), np.uint16)
            if sz[n]: v = np.cumsum(np.frombuffer(imagecodecs.zlib_decode(pide(BASE + k, of[n], of[n] + sz[n] - 1)), "<u2").reshape(tw, tw, 4), axis=1, dtype=np.uint16)
            np.save(f, v); return v
        with ThreadPoolExecutor(12) as ex: G = list(ex.map(bl, [(j, i) for j in range(y0, y1 + 1) for i in range(x0, x1 + 1)]))
        c = x1 - x0 + 1; M = np.concatenate([np.concatenate(G[r * c:r * c + c], 1) for r in range(y1 - y0 + 1)], 0).astype(np.float32) / 1e4; return np.stack([map_coordinates(M[..., b], [y - y0 * tw, x - x0 * tw], order=1, mode='nearest') for b in range(4)], -1)
    return _junta(uno, px, la, lo)
@functools.lru_cache(4096)
def _terr(z, x, y):
    f = GUARDA + f't{z}_{x}_{y}.npy'
    if os.path.exists(f): return np.load(f)
    a = np.asarray(Image.open(io.BytesIO(pide(f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"))).convert("RGB")).astype(np.float32); a = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768; np.save(f, a); return a
def relieve(lat, lon, km, px, z=None):
    la, lo = plano(lat, lon, km, px); z = z or min(13, max(5, math.ceil(math.log2(40075 * math.cos(math.radians(lat)) / 256 / (km / px))))); n = 256 << z; x = (lo + 180) / 360 * n; r = np.radians(la); y = (1 - np.log(np.tan(r) + 1 / np.cos(r)) / np.pi) / 2 * n; x0, x1 = int(x.min() - 2) // 256, int(x.max() + 2) // 256; y0, y1 = int(y.min() - 2) // 256, int(y.max() + 2) // 256
    with ThreadPoolExecutor(24) as ex: G = list(ex.map(lambda k: _terr(z, k[1], k[0]), [(b, a) for b in range(y0, y1 + 1) for a in range(x0, x1 + 1)]))
    c = x1 - x0 + 1; M = np.concatenate([np.concatenate(G[i * c:i * c + c], 1) for i in range(y1 - y0 + 1)], 0); return map_coordinates(M, [y - y0 * 256 - .5, x - x0 * 256 - .5], order=1, mode='nearest')

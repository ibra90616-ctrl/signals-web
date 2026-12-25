#!/usr/bin/env python3
"""Color real de la Tierra (reflectancia sin nubes) desde el compuesto anual Sentinel-2 de ESA WorldCover 2021.
Cada tesela de 1 grado se lee solo en su vista reducida (750x750) y se promedia a 50 px por grado.
(c) ESA WorldCover project 2021 / contiene datos Copernicus Sentinel modificados (2021). CC BY 4.0
Uso: tierra_color.py <carpeta>"""
import sys, os, re, time, struct, zlib, threading, urllib.request
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import numpy as np, imagecodecs

B = "https://esa-worldcover-s2.s3.eu-central-1.amazonaws.com/"
PPD = 50

def get(u, a=None, b=None, n=6):
    for i in range(n):
        try:
            h = {"Range": f"bytes={a}-{b}"} if a is not None else {}
            return urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=60).read()
        except Exception as e:
            err = e; time.sleep(1 + i)
    raise RuntimeError(f"{u} {err}")

def listar():
    out = []; tok = None
    while True:
        u = B + "?list-type=2&max-keys=1000&prefix=rgbnir/2021/" + ("&continuation-token=" + urllib.request.quote(tok, safe="") if tok else "")
        x = get(u).decode()
        out += re.findall(r"<Key>([^<]+\.tif)</Key>", x)
        m = re.search(r"<NextContinuationToken>([^<]+)</NextContinuationToken>", x)
        if not m: return out
        tok = m.group(1)

def ifds(h):
    """Devuelve (ancho, alto, offset, bytes) del primer segmento de cada IFD. Soporta TIFF clasico y BigTIFF."""
    big = struct.unpack("<H", h[2:4])[0] == 43
    p = struct.unpack("<Q", h[8:16])[0] if big else struct.unpack("<I", h[4:8])[0]
    res = []
    while p and p + 8 < len(h):
        if big: n = struct.unpack_from("<Q", h, p)[0]; q = p + 8; sz = 20
        else:   n = struct.unpack_from("<H", h, p)[0]; q = p + 2; sz = 12
        t = {}
        for i in range(n):
            e = q + i * sz
            if e + sz > len(h): return res
            tag, ty = struct.unpack_from("<HH", h, e)
            cnt = struct.unpack_from("<Q" if big else "<I", h, e + 4)[0]
            vo = e + (12 if big else 8)
            size = {1:1,2:1,3:2,4:4,5:8,12:8,16:8}.get(ty, 1) * cnt
            if size > (8 if big else 4): vo = struct.unpack_from("<Q" if big else "<I", h, vo)[0]
            f = {3: "<H", 4: "<I", 16: "<Q"}.get(ty)
            if f and vo + 8 <= len(h): t[tag] = (struct.unpack_from(f, h, vo)[0], cnt)
        res.append((t.get(256, (0,))[0], t.get(257, (0,))[0], t.get(324, (0,))[0], t.get(325, (0,))[0], t.get(324, (0, 0))[1]))
        nx = q + n * sz
        p = struct.unpack_from("<Q" if big else "<I", h, nx)[0]
    return res

def decodificar(d):
    raw = imagecodecs.zlib_decode(d)
    a = np.frombuffer(raw, "<u2").reshape(-1, 1024, 4)          # segmento 1024x1024x4 con predictor 2
    a = np.cumsum(a, axis=1, dtype=np.uint16)[:750, :750, :].astype(np.float32)
    v = (a[..., :3].max(axis=2) > 0).astype(np.float32)
    k = 750 // PPD
    w = v.reshape(PPD, k, PPD, k).sum(axis=(1, 3))
    s = (a * v[..., None]).reshape(PPD, k, PPD, k, 4).sum(axis=(1, 3))
    return s / np.maximum(w, 1)[..., None], w / (k * k)

def main(sal):
    ks = listar(); print("teselas", len(ks), flush=True)
    W, H = 360 * PPD, 180 * PPD
    col = np.zeros((H, W, 4), np.uint16); cob = np.zeros((H, W), np.uint8)
    t0 = time.time(); hecho = [0]; lk = threading.Lock(); malos = []
    pool = ProcessPoolExecutor(3)
    def uno(k):
        try:
            m = re.search(r"_([NS])(\d\d)([EW])(\d\d\d)_", k)
            la = int(m[2]) * (1 if m[1] == "N" else -1); lo = int(m[4]) * (1 if m[3] == "E" else -1)
            h = get(B + k, 0, 65535)
            L = [i for i in ifds(h) if i[0] == 750 and i[1] == 750 and i[2]]
            if not L: raise RuntimeError("sin vista 750")
            c, w = pool.submit(decodificar, get(B + k, L[0][2], L[0][2] + L[0][3] - 1)).result()
            y = (90 - (la + 1)) * PPD; x = (lo + 180) * PPD
            col[y:y+PPD, x:x+PPD] = np.clip(np.rint(c), 0, 65535); cob[y:y+PPD, x:x+PPD] = np.rint(w * 255)
        except Exception as e:
            malos.append((k, repr(e)[:120]))
        with lk:
            hecho[0] += 1
            if hecho[0] % 1000 == 0: print(hecho[0], f"{time.time()-t0:.0f}s malos={len(malos)}", flush=True)
    with ThreadPoolExecutor(64) as ex: list(ex.map(uno, ks))
    np.save(os.path.join(sal, "tierra_s2.npy"), col); np.save(os.path.join(sal, "tierra_s2_cob.npy"), cob)
    print("listo", len(ks), "malos", len(malos), malos[:5], f"{time.time()-t0:.0f}s", flush=True)

if __name__ == "__main__": main(sys.argv[1])

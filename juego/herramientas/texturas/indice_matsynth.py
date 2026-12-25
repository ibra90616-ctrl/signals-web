#!/usr/bin/env python3
"""Indexa los materiales de MatSynth (nombre, categoria, licencia, origen) leyendo solo las columnas de texto por HTTP."""
import sys, io, json, time, urllib.request, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
U = "https://huggingface.co/datasets/gvecchio/MatSynth/resolve/main/data/"

class Remoto(io.RawIOBase):
    """Archivo remoto de solo lectura por rangos, con cache por bloques."""
    def __init__(s, url, blk=1 << 18):
        s.u = url; s.p = 0; s.B = blk; s.c = {}
        r = s._abrir(0, 0); s.n = int(r.headers["Content-Range"].split("/")[1]); r.read()
    def _abrir(s, a, b):
        for i in range(6):
            try: return urllib.request.urlopen(urllib.request.Request(s.u, headers={"Range": f"bytes={a}-{b}"}), timeout=90)
            except Exception as e: err = e; time.sleep(1 + 2 * i)
        raise err
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else (s.p + o if w == 1 else s.n + o); return s.p
    def rango(s, a, n): return s._abrir(a, a + n - 1).read()
    def readinto(s, b):
        d = s.read(len(b)); b[:len(d)] = d; return len(d)
    def read(s, k=-1):
        if k < 0: k = s.n - s.p
        k = min(k, s.n - s.p)
        if k > s.B * 4: d = s.rango(s.p, k); s.p += len(d); return d
        out = b""
        while k > 0:
            b = s.p // s.B
            if b not in s.c: s.c[b] = s._abrir(b * s.B, min(s.n, (b + 1) * s.B) - 1).read()
            o = s.p - b * s.B; d = s.c[b][o:o + k]; out += d; s.p += len(d); k -= len(d)
        return out

def uno(f):
    try:
        p = pq.ParquetFile(Remoto(U + f)); out = []
        for g in range(p.num_row_groups):
            for j, r in enumerate(p.read_row_group(g, columns=["name", "category", "metadata"], use_threads=False).to_pylist()):
                m = r["metadata"]
                out.append(dict(f=f, g=g, r=j, name=r["name"], cat=m["category"], lic=m["license"], src=m["source"], size=m["physical_size"], tags=m["tags"], desc=(m["description"] or "")[:120], auth=m["authors"], link=m["link"]))
        return out
    except Exception as e: print("fallo", f, repr(e)[:160], flush=True); return []

if __name__ == "__main__":
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 431
    fs = [f"train-{i:05d}-of-00431.parquet" for i in range(n)]
    with ThreadPoolExecutor(16) as ex: r = [x for l in ex.map(uno, fs) for x in l]
    json.dump(r, open(sys.argv[1], "w")); print(len(r), "materiales")

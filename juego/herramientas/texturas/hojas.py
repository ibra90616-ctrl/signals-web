#!/usr/bin/env python3
"""Hojas de contacto de materiales candidatos (solo color base) para elegir a ojo.
Uso: hojas.py <indice.json> <salida_prefijo> regex[,regex...]"""
import sys, io, json, re, math
from concurrent.futures import ThreadPoolExecutor
import pyarrow.parquet as pq
from PIL import Image, ImageDraw
Image.MAX_IMAGE_PIXELS = None
import indice_matsynth as M

def main(idx, out, pats):
    r = [x for x in json.load(open(idx)) if (x["lic"] or "").strip().upper() == "CC0"]
    pats = [re.compile("^(" + p + ")$") for p in pats.split(",")]
    c = [x for x in r if any(p.match(x["name"]) for p in pats)]
    por = {}
    for x in c: por.setdefault(x["f"], []).append(x)
    print(len(c), "candidatos en", len(por), "archivos", flush=True)
    T = {}
    def uno(f):
        try:
            p = pq.ParquetFile(M.Remoto(M.U + f)); col = p.read_row_group(0, columns=["basecolor"], use_threads=False).column(0)
            for x in por[f]:
                im = Image.open(io.BytesIO(col[x["r"]].as_py()["bytes"])); im.draft("RGB", (512, 512)) if im.format == "JPEG" else None
                T[x["name"]] = im.convert("RGB").reduce(8).resize((230, 230), Image.LANCZOS)
        except Exception as e: print("fallo", f, repr(e)[:100], flush=True)
    with ThreadPoolExecutor(4) as ex: list(ex.map(uno, por))
    n = sorted(T); N = 40
    for s in range(0, len(n), N):
        q = n[s:s + N]; W = 8; H = math.ceil(len(q) / W); im = Image.new("RGB", (W * 236, H * 250), (20, 20, 20)); d = ImageDraw.Draw(im)
        for i, k in enumerate(q):
            x, y = (i % W) * 236, (i // W) * 250; im.paste(T[k], (x + 3, y + 3)); d.text((x + 4, y + 234), k[:38], fill=(255, 255, 120))
        im.save(f"{out}_{s//N}.jpg", quality=86); print(f"{out}_{s//N}.jpg", len(q), flush=True)
main(*sys.argv[1:4])

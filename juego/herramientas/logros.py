#!/usr/bin/env python3
"""Arma lo que pide Steamworks para los logros a partir de datos/logros.json:
  <salida>/iconos/<ID>_ACHIEVED.png y <ID>_UNACHIEVED.png   (256 x 256; color y gris)
  <salida>/logros_definiciones.csv y logros_textos.csv      (para la pestana de importacion masiva de Steamworks)
  <salida>/estadisticas.csv                                 (se cargan a mano: son pocas)
Los dibujos salen de datos/iconos.json (Lucide, licencia ISC: creditos/lucide.txt).
Uso: logros.py [salida=tienda/logros] [--hoja revision.png]"""
import csv, json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
# grupo: (arriba, abajo, planeta, brillo, estrellas)
G = {'agua': (0x57b7ee, 0x0f4f8f, 0x2f7d3c, 0xd9f4ff, 0), 'modelismo': (0xf7a53c, 0xa8420f, 0x6b2a0b, 0xffe2b0, 0), 'potencia': (0xe8553c, 0x6e1020, 0x3a0a14, 0xffc7b0, 0), 'orbita': (0x4a63d6, 0x10143e, 0x2f8fd0, 0xc4d2ff, 60),
     'gigantes': (0x4c97a0, 0x12303a, 0x0c2028, 0xcdf3f5, 20), 'luna': (0x8d95ab, 0x23283a, 0xc9ccd4, 0xf1f4ff, 50), 'marte': (0xe8754a, 0x571a10, 0xb8492a, 0xffd2b8, 24), 'mundos': (0xeab545, 0x6d3d0c, 0xd98a2a, 0xfff0c2, 16), 'curiosos': (0x9350c8, 0x2a1048, 0x4c1f78, 0xeed2ff, 30)}
def rgb(h): return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], float)
def icono(lineas, grupo, semilla, N=256, K=4):
    S = N * K; y, x = np.mgrid[0:S, 0:S] / S; a, b, p, br, ne = G[grupo]; t = np.clip(y * 1.05 - .02, 0, 1)[..., None]; im = rgb(a) * (1 - t) + rgb(b) * t; im += (np.exp(-(((x - .5) / .42) ** 2 + ((y - .42) / .40) ** 2)) * 34)[..., None]
    az = np.random.default_rng(semilla)
    for _ in range(ne): cx, cy, r, k = az.uniform(.03, .97), az.uniform(.03, .78), az.uniform(.0022, .0052), az.uniform(.25, .9); d2 = (x - cx) ** 2 + (y - cy) ** 2; im += (np.exp(-d2 / (r * r)) * k * 230)[..., None]
    d = np.hypot(x - .5, y - 2.02) / 1.20; dentro = np.clip((1 - d) * S * 1.2 / 1.5, 0, 1)[..., None]; im = im * (1 - dentro) + (rgb(p) * np.clip(1.12 - (y - .82) * 2.4, .45, 1.1)[..., None]) * dentro; im += (np.exp(-np.clip(d - 1, 0, 9) * 42) * (d > 1) * 60)[..., None] * rgb(br) / 255   # horizonte del mundo
    im *= (1 - .42 * np.clip((np.hypot(x - .5, y - .5) - .42) / .34, 0, 1) ** 1.6)[..., None]; base = Image.fromarray(np.clip(im, 0, 255).astype('uint8'))
    e = .60 * S / 24; o = (S - 24 * e) / 2; w = 2.05 * e
    def trazo(col, gr, dx=0, dy=0):
        m = Image.new('L', (S, S), 0); q = ImageDraw.Draw(m)
        for l in lineas:
            P = [(o + l[i] * e + dx, o - .012 * S + l[i + 1] * e + dy) for i in range(0, len(l), 2)]; q.line(P, fill=255, width=int(gr), joint='curve') if len(P) > 1 else None
            for c in P: q.ellipse([c[0] - gr / 2, c[1] - gr / 2, c[0] + gr / 2, c[1] + gr / 2], fill=255)
        return m
    so = trazo(None, w * 1.35, 0, S * .012).filter(ImageFilter.GaussianBlur(S * .018)).point(lambda v: int(v * .62)); base.paste(Image.new('RGB', (S, S), (6, 8, 16)), (0, 0), so)
    m = trazo(None, w); luz = np.clip(1.04 - (y - .2) * .22, .86, 1)[..., None]; c = Image.fromarray(np.clip((rgb(0xffffff) * .82 + rgb(br) * .18) * luz, 0, 255).astype('uint8')); base.paste(c, (0, 0), m)
    ImageDraw.Draw(base, 'RGBA').rectangle([0, 0, S - 1, S - 1], outline=(255, 255, 255, 46), width=int(S * .012)); color = base.resize((N, N), Image.LANCZOS)
    g = np.asarray(color.convert('L'), float); mm = np.asarray(m.resize((N, N), Image.LANCZOS), float) / 255; g = 18 + g * .20; g = g * (1 - mm) + 128 * mm; gris = Image.fromarray(np.clip(np.stack([g * .97, g, g * 1.05], -1), 0, 255).astype('uint8')); return color, gris

def main():
    a = [v for v in sys.argv[1:]]; hoja = a.pop(a.index('--hoja') + 1) if '--hoja' in a else None; a = [v for v in a if v != '--hoja']; sal = a[0] if a else os.path.join(RAIZ, 'tienda', 'logros'); os.makedirs(sal + '/iconos', exist_ok=True)
    D = json.load(open(RAIZ + '/datos/logros.json', encoding='utf8')); I = json.load(open(RAIZ + '/datos/iconos.json')); L = D['logros']; E = {e['id']: e for e in D['estadisticas']}; ids = [q['id'] for q in L]
    assert len(set(ids)) == len(ids), 'hay un logro repetido'
    for q in L: assert q['icono'] in I, f"{q['id']}: no existe el icono {q['icono']}"; assert q['grupo'] in G, q['id']; assert len(q['n']) == len(q['d']) == 2 and all(q['n'] + q['d']) and q['cuando'], q['id']; assert ('meta' in q) == ('estadistica' in q) and (not q.get('meta') or q['estadistica'] in E), q['id']
    v = []
    for k, q in enumerate(L): c, g = icono(I[q['icono']], q['grupo'], k + 1); c.save(f"{sal}/iconos/{q['id']}_ACHIEVED.png", optimize=True); g.save(f"{sal}/iconos/{q['id']}_UNACHIEVED.png", optimize=True); v.append((c, g))
    def tabla(f, filas):
        with open(sal + '/' + f, 'w', encoding='utf-8', newline='') as h: csv.writer(h).writerows(filas)
    def barra(q):   # barra de avance solo cuando la estadistica es entera
        if 'meta' not in q or not E[q['estadistica']]['entero']: return ['', '', '']
        return [q['estadistica'], 0, int(q['meta'])]
    tabla('logros_definiciones.csv', [['api_name', 'setid', 'permission', 'spoiler', 'archived', 'progress_stat_name', 'progress_stat_min', 'progress_stat_max']] + [[q['id'], '', 'Client', 'true' if q.get('oculto') else 'false', 'false'] + barra(q) for q in L])
    tabla('logros_textos.csv', [['api_name', 'field', 'english', 'spanish', 'latam']] + [[q['id'], f, q[k][1], q[k][0], q[k][0]] for q in L for f, k in (('name', 'n'), ('description', 'd'))])
    tabla('estadisticas.csv', [['API Name', 'Type', 'Set By', 'Increment Only', 'Default', 'Display Name (English)', 'Nombre (español)']] + [[e['id'], 'INT' if e['entero'] else 'FLOAT', 'Client', 'yes', 0, e['n'][1], e['n'][0]] for e in D['estadisticas']])
    if hoja:
        W = 8; h = Image.new('RGB', (W * 260 // 2 * 2, ((len(v) + W - 1) // W) * 132), (24, 26, 30))
        for k, (c, g) in enumerate(v): x, y = (k % W) * 260, (k // W) * 132; h.paste(c.resize((128, 128), Image.LANCZOS), (x, y)); h.paste(g.resize((128, 128), Image.LANCZOS), (x + 130, y))
        h.save(hoja)
    print(f'{len(L)} logros, {len(E)} estadisticas, {sum(1 for q in L if q.get("oculto"))} ocultos -> {sal}')
main()

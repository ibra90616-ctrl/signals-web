#!/usr/bin/env python3
"""Dibuja el icono del juego (un cohete de agua que sale del patio hacia Marte) y lo guarda como .ico y .png.
Uso: icono_juego.py   (escribe recursos/windows/juego.ico, recursos/linux/delpatioamarte.png y recursos/icono-1024.png)"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
AQUI = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'recursos')
def mezcla(a, b, t): return a + (b - a) * t
def rgb(h): return np.array([(h >> 16) & 255, (h >> 8) & 255, h & 255], float)
def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def fondo(S, chico):
    y, x = np.mgrid[0:S, 0:S] / S; im = np.zeros((S, S, 3)); t = y[..., None]
    paradas = [(0, 0x0b1430), (.42, 0x24305c), (.68, 0x8a4a58), (.86, 0xf0914e), (1, 0xffc27a)]
    for (a, ca), (b, cb) in zip(paradas, paradas[1:]): m = (t >= a) & (t <= b); im = np.where(m, mezcla(rgb(ca), rgb(cb), np.clip((t - a) / (b - a), 0, 1)), im)
    if not chico:
        az = np.random.default_rng(7)
        for _ in range(46):
            cx, cy, r, k = az.uniform(.03, .97), az.uniform(.02, .5), az.uniform(.0012, .0034), az.uniform(.35, 1); d = np.hypot(x - cx, y - cy); im += (np.exp(-(d / r) ** 2) * k * 255)[..., None]
    cx, cy, R = (.60, .385, .325) if not chico else (.58, .40, .38); d = np.hypot(x - cx, y - cy) / R; dentro = 1 - suave(.992, 1.008, d)   # Marte
    nz = np.sqrt(np.clip(1 - d * d, 0, 1)); nx, ny = (x - cx) / R, (y - cy) / R; luz = np.clip(-nx * .62 - ny * .45 + nz * .64, 0, 1) ** .8; c = mezcla(rgb(0x5a1f16), rgb(0xff8a4c), luz[..., None])
    if not chico:
        u, v = nx / (nz + .55), ny / (nz + .55); banda = np.sin(u * 5.2 + np.sin(v * 7.3) * 1.3 + v * 3) * .5 + np.sin(u * 11 - v * 9 + np.sin(u * 6) * 1.1) * .28; c *= (1 - .16 * suave(-.1, .7, banda))[..., None]
        for a, b, r in ((-.35, .30, .13), (.22, -.42, .09), (.40, .22, .16), (-.12, -.20, .07), (-.55, -.25, .08), (.05, .58, .10)): q = np.hypot(nx - a, ny - b) / r; c *= (1 - .20 * (1 - suave(.75, 1, q)) + .10 * np.exp(-((q - 1.04) / .10) ** 2))[..., None]
        cas = suave(.80, .90, -ny + .05 * np.sin(nx * 14)) ; c = mezcla(c, rgb(0xffeade) * (.45 + .6 * luz)[..., None], cas[..., None] * .85)
    im = mezcla(im, c, dentro[..., None]); im += (np.exp(-np.clip(d - 1, 0, 9) * 9) * (d > 1) * 46)[..., None] * np.array([1, .55, .35]); return np.clip(im, 0, 255)

def capa(S): return Image.new('RGBA', (S, S), (0, 0, 0, 0))
def pinta(base, S, pts, color, a=255): c = capa(S); ImageDraw.Draw(c).polygon([(p[0] * S, p[1] * S) for p in pts], fill=tuple(int(v) for v in rgb(color)) + (a,)); base.alpha_composite(c)

def icono(n):
    chico = n <= 32; S = max(n * 4, 256) if n < 512 else n * 2; base = Image.fromarray(fondo(S, chico).astype('uint8')).convert('RGBA')
    ang = math.radians(24); ex = (math.cos(ang), math.sin(ang)); ey = (math.sin(ang), -math.cos(ang)); ox, oy = (.560, .435) if not chico else (.53, .46); K = .95 if not chico else 1.22   # eje del cohete: ey hacia la nariz
    P = lambda u, v: (ox + (ex[0] * u + ey[0] * v) * K, oy + (ex[1] * u + ey[1] * v) * K)
    def curva(f, a, b, m=40): return [f(a + (b - a) * i / m) for i in range(m + 1)]
    # chorro de agua
    ch = capa(S); d = ImageDraw.Draw(ch)
    for w, col, al in ((.112, 0x7fd0f5, 110), (.074, 0xb9e8ff, 190), (.034, 0xffffff, 255)): pts = [P(-.026, -.175), P(.026, -.175), P(w, -.60), P(-w, -.60)]; d.polygon([(p[0] * S, p[1] * S) for p in pts], fill=tuple(int(v) for v in rgb(col)) + (al,))
    base.alpha_composite(ch.filter(ImageFilter.GaussianBlur(S * .008)))
    # pasto del patio y cerca
    y0 = .845 if not chico else .87; loma = [(0, 1), (0, y0 + .035)] + [(i / 60, y0 + .035 - .06 * math.sin(math.pi * i / 60)) for i in range(61)] + [(1, 1)]
    if not chico:
        for i in range(11): x = .02 + i * .096; yb = y0 + .045 - .06 * math.sin(math.pi * min(max(x, 0), 1)); pinta(base, S, [(x, yb), (x, yb - .115), (x + .029, yb - .150), (x + .058, yb - .115), (x + .058, yb)], 0xf4f1ea)
        for dy in (.040, .088): pinta(base, S, [(i / 40, y0 + .040 - .06 * math.sin(math.pi * i / 40) - dy) for i in range(41)] + [(i / 40, y0 + .022 - .06 * math.sin(math.pi * i / 40) - dy) for i in range(40, -1, -1)], 0xdedad0)
    pinta(base, S, loma, 0x3f7d3a); pinta(base, S, [(a, b + .035) if b < .999 else (a, b) for a, b in loma], 0x2f6530)
    c = capa(S); ImageDraw.Draw(c).ellipse([(ox - ey[0] * .52 * K - .19) * S, (y0 - .055) * S, (ox - ey[0] * .52 * K + .19) * S, (y0 + .055) * S], fill=(226, 246, 255, 215)); base.alpha_composite(c.filter(ImageFilter.GaussianBlur(S * .016)))
    # sombra detras del cohete
    R, L0, L1 = .082, -.150, .165; cuerpo = [P(-.030, -.178), P(-.030, -.165)] + curva(lambda t: P(-R + (R - .030) * (1 - math.sin(t)), L0 + .045 * math.sin(t) * 1.0 - .012), 0, math.pi / 2, 12)[0:0] + [P(-R, L0 + .035), P(-R, L1), P(R, L1), P(R, L0 + .035), P(.030, -.165), P(.030, -.178)]
    nariz = [P(-R, L1)] + curva(lambda t: P(-R * math.cos(t) ** .75 if t < math.pi / 2 else 0, L1 + .165 * math.sin(t)), 0, math.pi / 2 - .001, 24) + curva(lambda t: P(R * math.cos(t) ** .75, L1 + .165 * math.sin(t)), math.pi / 2 - .001, 0, 24)
    aletas = [[P(-R, -.02), P(-R - .092, -.150), P(-R - .092, -.225), P(-R, -.120)], [P(R, -.02), P(R + .092, -.150), P(R + .092, -.225), P(R, -.120)]]
    so = capa(S); ds = ImageDraw.Draw(so); [ds.polygon([((p[0] + .012) * S, (p[1] + .016) * S) for p in q], fill=(5, 8, 20, 130)) for q in [cuerpo, nariz] + aletas]; base.alpha_composite(so.filter(ImageFilter.GaussianBlur(S * .012)))
    for q, col in zip(aletas, (0xc9301f, 0x9c2015)): pinta(base, S, q, col)
    # botella: blanco con el agua adentro, sombreado cilindrico
    yy, xx = np.mgrid[0:S, 0:S] / S; u = ((xx - ox) * ex[0] + (yy - oy) * ex[1]) / K; v = ((xx - ox) * ey[0] + (yy - oy) * ey[1]) / K; s = np.clip(u / R, -1, 1); luz = np.clip(.55 + .52 * np.sqrt(1 - s * s) * .75 - s * .34, 0, 1.12)
    agua = v < -.012 - s * .012; col = np.where(agua[..., None], rgb(0x46b4ee), rgb(0xf7f9fb)); col = np.where((np.abs(v - .105) < .017)[..., None], rgb(0xff7a1a), col); col = np.where((np.abs(v - .068) < .008)[..., None], rgb(0x1f2f52), col); col = np.clip(col * luz[..., None] + (np.exp(-((s + .45) / .13) ** 2) * 60)[..., None], 0, 255)
    for q, tinte in ((cuerpo, None), (nariz, 0xe23b26)):
        m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).polygon([(p[0] * S, p[1] * S) for p in q], fill=255); cc = col if tinte is None else np.clip(rgb(tinte) * luz[..., None] + (np.exp(-((s + .45) / .13) ** 2) * 70)[..., None], 0, 255); base.paste(Image.fromarray(cc.astype('uint8')).convert('RGBA'), (0, 0), m)
    pinta(base, S, [P(-.012, .02), P(.012, .02), P(.012, -.215), P(0, -.250), P(-.012, -.215)], 0xd63a26)   # aleta de frente
    # esquinas redondeadas y borde
    m = Image.new('L', (S, S), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, S - 1, S - 1], radius=S * (.205 if n > 32 else .17), fill=255); base.putalpha(m)
    if not chico: c = capa(S); ImageDraw.Draw(c).rounded_rectangle([S * .006, S * .006, S * .994, S * .994], radius=S * .2, outline=(255, 255, 255, 46), width=max(1, int(S * .010))); base.alpha_composite(c); base.putalpha(m)
    return base.resize((n, n), Image.LANCZOS)

if __name__ == '__main__':
    os.makedirs(AQUI + '/windows', exist_ok=True); os.makedirs(AQUI + '/linux', exist_ok=True); T = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256]; v = {n: icono(n) for n in T}
    v[256].save(AQUI + '/windows/juego.ico', format='ICO', sizes=[(n, n) for n in T], append_images=[v[n] for n in T if n != 256]); v[256].save(AQUI + '/linux/delpatioamarte.png'); icono(1024).save(AQUI + '/icono-1024.png'); print('icono listo:', ', '.join(map(str, T)))

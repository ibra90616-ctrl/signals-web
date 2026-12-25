#!/usr/bin/env python3
"""Atlas de calcomanias gastadas: advertencias, propelentes, series, placas, senales, pegatinas y manchas.
Escribe datos/texturas/calcos.png (RGBA) y datos/calcos.json  {nombre: [u0, v0, u1, v1, ancho/alto]} con v=0 abajo.
Uso: calcos.py [hoja_de_muestra.jpg]"""
import os, sys, math, json, random
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont, ImageFilter
AQ = os.path.dirname(os.path.abspath(__file__)); DAT = os.path.join(AQ, "..", "..", "datos"); T = 4096; PAD = 14
NEGRO, ROJO, BLANCO, AMAR, NARA, AZUL, VERDE, GRIS = (24, 24, 26), (186, 32, 24), (240, 238, 230), (240, 184, 20), (226, 96, 24), (28, 78, 150), (40, 120, 66), (150, 152, 156)
def F(n, t): return ImageFont.truetype(f"{AQ}/fuentes/{n}.ttf", int(t))
EST, COND, MANO, RUSO, SLAB, CARR, PIX, BRO, SEMI = "allerta-stencil", "barlow-condensed", "permanent-marker", "russo-one", "alfa-slab-one", "racing-sans-one", "press-start-2p", "caveat-brush", "barlow"
_n = np.random.default_rng(5)
def espectro(beta, sem, lo=1, N=1024):
    r = np.random.default_rng(sem); f = np.fft.fft2(r.standard_normal((N, N))); k = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None]) * N; k[0, 0] = 1
    a = np.fft.ifft2(f * k ** (-beta / 2) * (k >= lo)).real; return (a - a.mean()) / a.std()
R1, R2, R3 = espectro(2.0, 1, 3), espectro(1.1, 2, 20), espectro(3.0, 3, 2)
def ruido(R, w, h, sem, esc=1.0):
    r = np.random.default_rng(sem); H, W = max(2, int(h * esc)), max(2, int(w * esc)); y, x = r.integers(0, 1024, 2); a = R[np.ix_((np.arange(H) + y) % 1024, (np.arange(W) + x) % 1024)]
    return a if esc == 1 else np.asarray(Image.fromarray(a.astype(np.float32)).resize((w, h), Image.BICUBIC))
def rayones(w, h, n, sem, largo=.4):
    im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); r = random.Random(sem)
    for _ in range(n):
        x, y = r.uniform(0, w), r.uniform(0, h); a = r.gauss(.5, .5); l = r.uniform(.05, largo) * max(w, h); d.line([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l)], fill=r.randint(120, 255), width=r.choice([1, 1, 1, 2, 3]))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.5)), np.float32) / 255
def gastar(im, sem, f=.5):
    """Salta la tinta con ruido y rayones; f=0 intacto, 1 muy gastado."""
    w, h = im.size; a = np.asarray(im, np.float32).copy(); s = max(.25, min(1.0, 700 / max(w, h)))
    g = ruido(R1, w, h, sem, s) * .75 + ruido(R2, w, h, sem + 1, 1) * .45; u = 2.05 - 1.5 * f; k = np.clip((u - g) / .16, 0, 1); k *= 1 - np.clip(rayones(w, h, int(6 + 34 * f), sem) * 1.2, 0, 1) * min(1, f * 1.5)
    a[..., 3] *= k * (1 - .10 * f); t = 1 + .05 * ruido(R3, w, h, sem + 2, s); a[..., :3] = a[..., :3] * t[..., None]; return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
def lienzo(w, h, fondo=None): return Image.new("RGBA", (int(w), int(h)), (*fondo, 255) if fondo else (0, 0, 0, 0))
def texto(lineas, fuente, alto, color, fondo=None, marco=None, m=.18, inter=1.02, alin="c", esp=0):
    """Bloque de texto; alto = altura en px de cada renglon."""
    lineas = [lineas] if isinstance(lineas, str) else lineas; f = F(fuente, alto * 2); W = []; H = alto * 2 * inter
    for t in lineas: b = f.getbbox(t); W.append(b[2] - b[0] + esp * 2 * len(t))
    mg = alto * 2 * m; w, h = max(W) + mg * 2, H * len(lineas) + mg * 1.6; im = lienzo(w, h, fondo); d = ImageDraw.Draw(im)
    if marco: g = max(3, int(alto * .16)); d.rounded_rectangle([g, g, w - g, h - g], radius=int(alto * .2), outline=(*marco, 255), width=g)
    for i, t in enumerate(lineas):
        x = mg if alin == "i" else (w - W[i]) / 2; y = mg * .8 + H * (i + .5)
        if esp:
            for c in t: d.text((x, y), c, font=f, fill=(*color, 255), anchor="lm"); x += f.getlength(c) + esp * 2
        else: d.text((x, y), t, font=f, fill=(*color, 255), anchor="lm")
    return im.resize((max(1, int(w / 2)), max(1, int(h / 2))), Image.LANCZOS)
def ss(f, w, h):
    """Dibuja con 3x de supermuestreo: f(draw, escala)."""
    im = lienzo(w * 3, h * 3); f(ImageDraw.Draw(im), 3); return im.resize((w, h), Image.LANCZOS)
def triangulo(simbolo, t=256):
    def f(d, k):
        q = t * k; d.polygon([(q * .5, q * .06), (q * .97, q * .9), (q * .03, q * .9)], fill=(*NEGRO, 255)); d.polygon([(q * .5, q * .165), (q * .885, q * .855), (q * .115, q * .855)], fill=(*AMAR, 255)); simbolo(d, q)
    return ss(f, t, t)
def pt(q, L): return [(q * x, q * y) for x, y in L]
def s_rayo(d, q): d.polygon(pt(q, [(.54, .33), (.41, .60), (.50, .60), (.44, .82), (.61, .53), (.515, .53), (.60, .33)]), fill=NEGRO)
def s_explo(d, q):
    r = random.Random(3); P = []
    for i in range(22): a = i / 22 * math.tau; R = (.19 if i % 2 else .09) * (.8 + .4 * r.random()); P.append((.5 + R * math.cos(a), .64 + R * math.sin(a) * .95))
    d.polygon(pt(q, P), fill=NEGRO)
def s_fuego(d, q): d.polygon(pt(q, [(.50, .36), (.55, .46), (.59, .43), (.64, .60), (.60, .74), (.5, .78), (.4, .74), (.36, .60), (.42, .50), (.45, .55), (.46, .44)]), fill=NEGRO); d.polygon(pt(q, [(.51, .56), (.56, .66), (.53, .745), (.47, .745), (.45, .66)]), fill=AMAR); d.rectangle([q * .33, q * .795, q * .67, q * .825], fill=NEGRO)
def s_radio(d, q):
    c = (.5, .64); R = .19
    for k in range(3): d.pieslice([q * (c[0] - R), q * (c[1] - R), q * (c[0] + R), q * (c[1] + R)], 60 * (2 * k) + 0, 60 * (2 * k) + 60, fill=NEGRO)
    for r, col in ((.062, AMAR), (.04, NEGRO)): d.ellipse([q * (c[0] - r), q * (c[1] - r), q * (c[0] + r), q * (c[1] + r)], fill=col)
def s_laser(d, q):
    for i in range(12): a = i / 12 * math.tau; d.line(pt(q, [(.46, .64), (.46 + .13 * math.cos(a), .64 + .13 * math.sin(a))]), fill=NEGRO, width=int(q * .012))
    d.line(pt(q, [(.46, .64), (.74, .64)]), fill=NEGRO, width=int(q * .022)); d.ellipse([q * .42, q * .60, q * .50, q * .68], fill=NEGRO)
def s_gas(d, q): d.rounded_rectangle([q * .30, q * .62, q * .66, q * .74], radius=q * .05, fill=NEGRO); d.rectangle([q * .66, q * .655, q * .72, q * .705], fill=NEGRO)
def s_calor(d, q):
    for x in (.40, .5, .60): d.line(pt(q, [(x + .02 * math.sin(i / 14 * math.tau), .42 + i * .02) for i in range(17)]), fill=NEGRO, width=int(q * .026), joint="curve")
    d.rectangle([q * .32, q * .78, q * .68, q * .81], fill=NEGRO)
def s_excl(d, q): d.polygon(pt(q, [(.46, .36), (.54, .36), (.525, .66), (.475, .66)]), fill=NEGRO); d.ellipse([q * .46, q * .70, q * .54, q * .78], fill=NEGRO)
def s_corr(d, q):
    for x in (.38, .56): d.polygon(pt(q, [(x - .06, .40), (x + .06, .46), (x + .05, .50), (x - .07, .44)]), fill=NEGRO); d.ellipse([q * (x - .02), q * .53, q * (x + .015), q * .585], fill=NEGRO); d.ellipse([q * (x - .02), q * .60, q * (x + .015), q * .655], fill=NEGRO)
    d.rectangle([q * .28, q * .70, q * .47, q * .76], fill=NEGRO); d.polygon(pt(q, [(.52, .72), (.60, .69), (.72, .72), (.72, .77), (.52, .77)]), fill=NEGRO)
def silueta(f, w, h, borde=9, colborde=(250, 250, 246)):
    """Pegatina troquelada con borde blanco."""
    im = ss(f, w, h); a = im.split()[3]; g = Image.new("L", (w + 40, h + 40), 0); g.paste(a, (20, 20)); g2 = g.filter(ImageFilter.MaxFilter(borde * 2 + 1)).filter(ImageFilter.GaussianBlur(1)); o = lienzo(w + 40, h + 40); o.paste((*colborde, 255), (0, 0), g2); o.alpha_composite(im, (20, 20)); return o
def estrella(cx, cy, R, r, n=5, f=-math.pi / 2): return [(cx + (R if i % 2 == 0 else r) * math.cos(f + i * math.pi / n), cy + (R if i % 2 == 0 else r) * math.sin(f + i * math.pi / n)) for i in range(2 * n)]
def P_estrella(d, k): d.polygon([(x * k, y * k) for x, y in estrella(110, 116, 108, 46)], fill=(*ROJO, 255)); d.polygon([(x * k, y * k) for x, y in estrella(110, 116, 84, 36)], fill=(*AMAR, 255))
def P_rayo(d, k): d.polygon([(x * k, y * k) for x, y in [(110, 4), (20, 150), (78, 150), (40, 296), (168, 112), (102, 112), (164, 4)]], fill=(*AMAR, 255)); d.line([(x * k, y * k) for x, y in [(110, 4), (20, 150), (78, 150), (40, 296), (168, 112), (102, 112), (164, 4), (110, 4)]], fill=(*NEGRO, 255), width=6 * k, joint="curve")
def P_llama(d, k):
    for e, c in ((1, ROJO), (.72, NARA), (.45, AMAR)):
        P = [(100, 6), (128, 70), (150, 52), (178, 130), (176, 190), (140, 238), (100, 246), (60, 238), (24, 190), (22, 130), (48, 78), (66, 104), (74, 48)]; d.polygon([((100 + (x - 100) * e) * k, (246 + (y - 246) * e) * k) for x, y in P], fill=(*c, 255))
def P_calavera(d, k):
    d.ellipse([18 * k, 6 * k, 202 * k, 176 * k], fill=(*BLANCO, 255)); d.rounded_rectangle([62 * k, 140 * k, 158 * k, 214 * k], radius=16 * k, fill=(*BLANCO, 255))
    for x in (74, 146): d.ellipse([(x - 27) * k, 76 * k, (x + 27) * k, 130 * k], fill=(*NEGRO, 255))
    d.polygon([(110 * k, 126 * k), (96 * k, 152 * k), (124 * k, 152 * k)], fill=(*NEGRO, 255))
    for x in (82, 101, 120, 139): d.line([(x * k, 176 * k), (x * k, 212 * k)], fill=(*NEGRO, 255), width=5 * k)
def P_planeta(d, k):
    d.ellipse([60 * k, 30 * k, 220 * k, 190 * k], fill=(*NARA, 255))
    for y, c in ((66, (246, 170, 90)), (104, (190, 70, 30)), (140, (246, 170, 90))): w = math.sqrt(max(0, 80 ** 2 - (y + 6 - 110) ** 2)); d.rounded_rectangle([(140 - w + 4) * k, y * k, (140 + w - 4) * k, (y + 13) * k], radius=6 * k, fill=(*c, 255))
    d.arc([4 * k, 78 * k, 276 * k, 146 * k], -12, 192, fill=(*AZUL, 255), width=13 * k)
def P_cohete(d, k):
    d.polygon([(x * k, y * k) for x, y in [(40, 170), (8, 236), (50, 222), (110, 222), (152, 236), (120, 170)]], fill=(*ROJO, 255)); d.polygon([(x * k, y * k) for x, y in [(56, 224), (80, 296), (104, 224)]], fill=(*AMAR, 255))
    P = [(80, 4)] + [(80 + 44 * math.sin(min(1, t) * math.pi / 2) * (1 - .22 * max(0, t - 1)), 4 + 220 * t / 1.8) for t in np.linspace(.05, 1.8, 24)]; Q = P + [(160 - x, y) for x, y in P[::-1]]; d.polygon([(x * k, y * k) for x, y in Q], fill=(*BLANCO, 255)); d.line([(x * k, y * k) for x, y in Q + [Q[0]]], fill=(*NEGRO, 255), width=4 * k, joint="curve")
    d.ellipse([58 * k, 76 * k, 102 * k, 120 * k], fill=(*AZUL, 255), outline=(*NEGRO, 255), width=5 * k); d.rectangle([40 * k, 170 * k, 120 * k, 180 * k], fill=(*ROJO, 255))
def P_casco(d, k):
    d.ellipse([6 * k, 6 * k, 214 * k, 206 * k], fill=(*BLANCO, 255), outline=(*NEGRO, 255), width=6 * k); d.rounded_rectangle([42 * k, 52 * k, 178 * k, 152 * k], radius=44 * k, fill=(*AZUL, 255), outline=(*NEGRO, 255), width=6 * k); d.polygon([(x * k, y * k) for x, y in [(70, 72), (104, 66), (78, 122), (60, 116)]], fill=(150, 196, 236, 255)); d.rectangle([84 * k, 178 * k, 136 * k, 192 * k], fill=(*ROJO, 255))
def P_huella(d, k):
    d.ellipse([54 * k, 96 * k, 166 * k, 194 * k], fill=(*NEGRO, 255))
    for x, y in ((36, 88), (82, 46), (138, 46), (184, 88)): d.ellipse([(x - 24) * k, (y - 32) * k, (x + 24) * k, (y + 32) * k], fill=(*NEGRO, 255))
def P_sonrisa(d, k):
    d.ellipse([4 * k, 4 * k, 216 * k, 216 * k], fill=(*AMAR, 255), outline=(*NEGRO, 255), width=8 * k)
    for x in (78, 142): d.ellipse([(x - 11) * k, 62 * k, (x + 11) * k, 104 * k], fill=(*NEGRO, 255))
    d.arc([46 * k, 50 * k, 174 * k, 176 * k], 20, 160, fill=(*NEGRO, 255), width=10 * k)
def P_ojo(d, k): d.ellipse([4 * k, 4 * k, 196 * k, 136 * k], fill=(*BLANCO, 255), outline=(*NEGRO, 255), width=8 * k); d.ellipse([84 * k, 26 * k, 172 * k, 114 * k], fill=(*ROJO, 255)); d.ellipse([110 * k, 50 * k, 150 * k, 90 * k], fill=(*NEGRO, 255)); d.polygon([(0, 0), (200 * k, 0), (200 * k, 44 * k), (0, 8 * k)], fill=(*NEGRO, 255))
def P_boca(d, k):
    P = [(6, 20), (420, 60), (440, 96), (300, 190), (60, 196)]; d.polygon([(x * k, y * k) for x, y in P], fill=(120, 14, 14, 255)); d.line([(x * k, y * k) for x, y in P + [P[0]]], fill=(*NEGRO, 255), width=8 * k, joint="curve")
    for i in range(9): x = 14 + i * 45; y = 22 + i * 4.4; d.polygon([(x * k, y * k), ((x + 44) * k, (y + 4) * k), ((x + 22) * k, (y + 48) * k)], fill=(*BLANCO, 255))
    for i in range(6): x = 70 + i * 42; y = 192 - i * .5 - max(0, i - 5) * 20; d.polygon([(x * k, y * k), ((x + 40) * k, y * k), ((x + 20) * k, (y - 42) * k)], fill=(*BLANCO, 255))
def P_corazon(d, k): P = [(110 + 6.4 * 16 * math.sin(t) ** 3, 98 - 6.4 * (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))) for t in np.linspace(0, math.tau, 60)]; d.polygon([(x * k, y * k) for x, y in P], fill=(*ROJO, 255))
def P_cuadros(d, k):
    for i in range(8):
        for j in range(4): d.rectangle([i * 40 * k, j * 40 * k, (i + 1) * 40 * k - 1, (j + 1) * 40 * k - 1], fill=(*(NEGRO if (i + j) % 2 else BLANCO), 255))
def rayas(w, h, a, b, p=56):
    im = lienzo(w * 2, h * 2, a); d = ImageDraw.Draw(im); q = p * 2
    for x in range(-h * 2, w * 2 + h * 2, q * 2): d.polygon([(x, h * 2), (x + q, h * 2), (x + q + h * 2, 0), (x + h * 2, 0)], fill=(*b, 255))
    return im.resize((w, h), Image.LANCZOS)
def flecha(w, h, col):
    def f(d, k): d.polygon([(x * k, y * k) for x, y in [(0, h * .32), (w * .58, h * .32), (w * .58, 0), (w, h * .5), (w * .58, h), (w * .58, h * .68), (0, h * .68)]], fill=(*col, 255))
    return ss(f, w, h)
def cg(t=200):
    def f(d, k):
        q = t * k; g = q * .05; d.ellipse([g, g, q - g, q - g], fill=(*BLANCO, 255), outline=(*NEGRO, 255), width=int(q * .05)); d.pieslice([g, g, q - g, q - g], 0, 90, fill=(*NEGRO, 255)); d.pieslice([g, g, q - g, q - g], 180, 270, fill=(*NEGRO, 255))
    return ss(f, t, t)
def mira(t=200):
    def f(d, k): q = t * k; c = q / 2; d.ellipse([q * .2, q * .2, q * .8, q * .8], outline=(*NEGRO, 255), width=int(q * .03)); d.line([(0, c), (q, c)], fill=(*NEGRO, 255), width=int(q * .025)); d.line([(c, 0), (c, q)], fill=(*NEGRO, 255), width=int(q * .025))
    return ss(f, t, t)
def regla(w=90, h=640):
    def f(d, k):
        for i in range(41): L = 1 if i % 10 == 0 else .7 if i % 5 == 0 else .4; y = (6 + i * (h - 12) / 40) * k; d.line([(0, y), (w * L * k, y)], fill=(*NEGRO, 255), width=4 * k if i % 10 == 0 else 2 * k)
    return ss(f, w, h)
def placa(tit, filas, w=384, h=240, col=(176, 178, 180)):
    im = lienzo(w * 2, h * 2); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=20, fill=(*col, 255), outline=(70, 70, 72, 255), width=6)
    for x, y in ((22, 22), (w * 2 - 22, 22), (22, h * 2 - 22), (w * 2 - 22, h * 2 - 22)): d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=(92, 92, 94, 255))
    d.rectangle([46, 26, w * 2 - 46, 92], fill=(38, 40, 44, 255)); d.text((w, 60), tit, font=F(COND, 54), fill=(*col, 255), anchor="mm"); y = 118
    for a, b in filas: d.text((50, y), a, font=F(SEMI, 27), fill=(48, 48, 50, 255), anchor="lm"); d.text((w * 2 - 50, y), b, font=F(COND, 38), fill=(26, 26, 28, 255), anchor="rm"); d.line([(48, y + 24), (w * 2 - 48, y + 24)], fill=(110, 110, 112, 255), width=2); y += 52
    return im.resize((w, h), Image.LANCZOS)
def barras(w=300, h=130):
    im = lienzo(w * 2, h * 2, BLANCO); d = ImageDraw.Draw(im); r = random.Random(8); x = 24
    while x < w * 2 - 30: a = r.choice([3, 3, 6, 9]); d.rectangle([x, 16, x + a, h * 2 - 60], fill=NEGRO); x += a + r.choice([3, 6, 9])
    d.text((w, h * 2 - 30), "7 79 0138 04726 5", font=F(SEMI, 36), fill=NEGRO, anchor="mm"); return im.resize((w, h), Image.LANCZOS)
def cinta(txt, w=None, sem=0, col=(226, 208, 160), fuente=BRO, tinta=(28, 40, 96)):
    im = texto(txt, fuente, 62, tinta, m=.35); w, h = im.size; r = np.random.default_rng(sem); a = np.ones((h, w), np.float32); L = np.cumsum(r.normal(0, 1.6, h)); L = np.abs(L - L.min()) + 1; Rr = np.cumsum(r.normal(0, 1.6, h)); Rr = np.abs(Rr - Rr.min()) + 1; X = np.arange(w)[None]; a *= (X > L[:, None]) & (X < w - Rr[:, None])
    base = np.zeros((h, w, 4), np.float32); g = 1 + .035 * ruido(R1, w, h, sem) + .05 * np.sin(np.arange(h) * .8)[:, None] * .3; base[..., :3] = np.array(col)[None, None] * g[..., None]; base[..., 3] = a * 246; o = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)); o.alpha_composite(im); q = np.asarray(o).copy(); q[..., 3] = np.minimum(q[..., 3], (a * 246).astype(np.uint8)); return Image.fromarray(q)
# ---------------------------------------------------------------- manchas
def rgba(col, al):
    h, w = al.shape; o = np.empty((h, w, 4), np.float32); o[..., :3] = np.asarray(col, np.float32) if np.ndim(col) > 1 else np.array(col, np.float32)[None, None]; o[..., 3] = np.clip(al, 0, 1) * 255; return Image.fromarray(np.clip(o, 0, 255).astype(np.uint8))
def disco(w, h): Y, X = np.meshgrid(np.linspace(-1, 1, h), np.linspace(-1, 1, w), indexing="ij"); return X, Y, np.hypot(X, Y)
def aceite(sem, t=448):
    X, Y, d = disco(t, t); g = d + .16 * ruido(R3, t, t, sem, .5) + .05 * ruido(R1, t, t, sem + 1, .6); a = np.clip((.62 - g) / .10, 0, 1); r = np.random.default_rng(sem)
    for _ in range(14): x, y = r.uniform(-.9, .9, 2); q = r.uniform(.01, .05); a = np.maximum(a, np.clip((q - np.hypot(X - x, Y - y)) / .012, 0, 1))
    return rgba((22, 18, 14), a * (.62 + .1 * ruido(R1, t, t, sem + 3, .4)))
def chorreado(sem, col, w=320, h=640, n=26, f=.8):
    r = np.random.default_rng(sem); a = np.zeros((h, w), np.float32); x = np.arange(w); y = np.arange(h) / h
    for _ in range(n): c = np.clip(r.normal(.5, .19), .06, .94) * w; s = r.uniform(1.5, 11); L = r.uniform(.2, .98) * (1 - abs(c / w - .5) * .7); q = np.exp(-((x[None] - c - np.sin(y * r.uniform(2, 9))[:, None] * 2) / s) ** 2); a = 1 - (1 - a) * (1 - q * (np.clip(1 - y / L, 0, 1) ** .8)[:, None] * r.uniform(.3, .85))
    top = np.exp(-(y / .045) ** 2)[:, None] * np.exp(-((x[None] / w - .5) / .3) ** 4); a = 1 - (1 - a) * (1 - top * .8); a *= np.clip(1.0 + .28 * ruido(R1, w, h, sem) + .15 * ruido(R2, w, h, sem + 1), 0, 1.4) * f
    c = np.array(col, np.float32)[None, None] * (1 + .16 * ruido(R1, w, h, sem + 2))[..., None]; return rgba(c, a)
def hollin(sem, w=512, h=512, f=.92):
    y = np.linspace(1, 0, h)[:, None]; x = np.linspace(-1, 1, w)[None]; g = (1 - y) + .24 * ruido(R3, w, h, sem, .5) + .10 * ruido(R1, w, h, sem + 1); a = np.clip((g - .28) / .8, 0, 1) ** 1.3 * np.clip((1 - np.abs(x)) / .22, 0, 1) * f; return rgba((16, 14, 13), a)
def rasponazo(sem, w=512, h=200):
    r = random.Random(sem); im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im); so = Image.new("L", (w, h), 0); e = ImageDraw.Draw(so)
    for _ in range(46):
        y = r.gauss(.5, .17) * h; x = r.uniform(.02, .5) * w; L = r.uniform(.12, .5) * w; b = r.uniform(-.05, .05) * L; g = r.choice([1, 1, 2, 2, 3, 5]); v = r.randint(90, 255); d.line([(x, y), (x + L, y + b)], fill=v, width=g); e.line([(x, y + g * .7 + 1), (x + L, y + b + g * .7 + 1)], fill=int(v * .8), width=1)
    A = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255; B = np.asarray(so.filter(ImageFilter.GaussianBlur(.6)), np.float32) / 255; q = np.clip(1.1 + .5 * ruido(R2, w, h, sem), 0, 1); A *= q; al = np.maximum(A * .85, B * .7); c = np.where((A > B)[..., None], np.array([186, 184, 178], np.float32), np.array([44, 40, 36], np.float32)); return rgba(c, al)
def humedad(sem, w=512, h=512):
    X, Y, d = disco(w, h); g = d + .2 * ruido(R3, w, h, sem, .5) + .04 * ruido(R1, w, h, sem + 1); a = np.zeros((h, w))
    for q, v in ((.72, .34), (.5, .22), (.3, .16)): m = np.clip((q - g) / .02, 0, 1); a = np.maximum(a, m * v + np.exp(-((g - q) / .018) ** 2) * v * 1.2)
    return rgba((96, 76, 48), a)
def polvo(sem, col, w=512, h=384): X, Y, d = disco(w, h); return rgba(col, np.clip((1.0 - d) / .5, 0, 1) * np.clip(.42 + .24 * ruido(R1, w, h, sem) + .2 * ruido(R2, w, h, sem + 1), 0, .85))
def mano(sem, t=360):
    im = Image.new("L", (t, t), 0); d = ImageDraw.Draw(im); d.ellipse([t * .30, t * .50, t * .72, t * .94], fill=230)
    for x0, y0, x1, y1, g in ((.36, .60, .20, .22, .085), (.46, .55, .40, .08, .09), (.56, .55, .58, .06, .09), (.66, .60, .76, .16, .082), (.36, .78, .10, .56, .095)):
        for k in range(24): q = k / 23; x, y = x0 + (x1 - x0) * q, y0 + (y1 - y0) * q; s = g / 2 * (1 - .12 * abs(math.sin(q * 9))); d.ellipse([t * (x - s), t * (y - s), t * (x + s), t * (y + s)], fill=230)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255; return rgba((34, 28, 24), a * np.clip(.42 + .3 * ruido(R1, t, t, sem) + .22 * ruido(R2, t, t, sem + 1), 0, .8))
def salpicadura(sem, col, t=400):
    r = random.Random(sem)
    def f(d, k):
        for _ in range(5): x, y, s = r.gauss(.5, .06) * t, r.gauss(.5, .06) * t, r.uniform(.08, .16) * t; d.ellipse([(x - s) * k, (y - s) * k, (x + s) * k, (y + s) * k], fill=(*col, 255))
        for _ in range(60):
            a = r.uniform(0, math.tau); q = abs(r.gauss(0, .22)) + .12; s = r.uniform(.004, .03) * t * (1.2 - q); x, y = (.5 + q * math.cos(a)) * t, (.5 + q * math.sin(a)) * t
            if s > 0: d.ellipse([(x - s) * k, (y - s) * k, (x + s) * k, (y + s) * k], fill=(*col, 255)); (r.random() < .35) and d.line([(t * .5 * k, t * .5 * k), (x * k, y * k)], fill=(*col, 255), width=max(1, int(s * 1.1 * k)))
    return ss(f, t, t)
def cinta_plata(sem, w=420, h=170):
    r = np.random.default_rng(sem); X = np.arange(w)[None]; Y = np.arange(h)[:, None]; L = np.abs(np.cumsum(r.normal(0, 1.3, h))); Rr = np.abs(np.cumsum(r.normal(0, 1.3, h))); a = ((X > L[:, None] + 2) & (X < w - 2 - Rr[:, None])).astype(np.float32); g = 1 + .05 * np.sin(X * .9) * np.sin(Y * .9) + .07 * ruido(R3, w, h, sem, .5) + .03 * ruido(R2, w, h, sem + 1); ar = np.abs(np.sin(X / w * 19 + ruido(R3, w, h, sem + 5, .3) * .8)) ** 14 * .12
    return rgba(np.array([150, 152, 154], np.float32)[None, None] * (g + ar)[..., None], a * .98)
def quemadura(sem, t=512):
    X, Y, d = disco(t, t); g = d + .16 * ruido(R3, t, t, sem, .5) + .07 * ruido(R1, t, t, sem + 1); a = np.clip((.82 - g) / .5, 0, 1); k = np.clip((.55 - g) / .35, 0, 1)[..., None]; return rgba(np.array([92, 58, 30], np.float32) * (1 - k) + np.array([14, 12, 11], np.float32) * k, a ** .8 * .95)
def oxido(sem, t=448):
    X, Y, d = disco(t, t); g = ruido(R1, t, t, sem) * .55 + ruido(R2, t, t, sem + 1) * .35 - d * 1.5 + .75; a = np.clip(g / .5, 0, 1); c = np.array([122, 60, 26], np.float32)[None, None] * (1 + .28 * ruido(R1, t, t, sem + 3))[..., None]; return rgba(c, a * .94)
def saltado(sem, base=(120, 122, 124), t=448):
    """Pintura saltada: se ve la imprimacion y el metal."""
    X, Y, d = disco(t, t); g = ruido(R1, t, t, sem) * .62 + ruido(R2, t, t, sem + 1) * .25 - d * 1.35 + .35; a = np.clip(g / .05, 0, 1); k = np.clip((g - .22) / .05, 0, 1)[..., None]; return rgba(np.array([176, 158, 92], np.float32) * (1 - k) + np.array(base, np.float32) * k, a)

def lista():
    C = {}; s = [100]
    def A(n, im, f=.5, w=None):
        assert n not in C, n; s[0] += 7
        if w: im = im.resize((w, max(1, round(im.size[1] * w / im.size[0]))), Image.LANCZOS)
        C[n] = gastar(im, s[0], f) if f > 0 else im
    tx = lambda t, al=74, col=NEGRO, fu=EST, **k: texto(t, fu, al, col, **k)
    # --- estarcidos tecnicos
    A("no_pisar", tx(["NO PISAR", "NO STEP"], 62)); A("no_tocar", tx("NO TOCAR", col=ROJO)); A("peligro", tx("PELIGRO", 96, BLANCO, COND, fondo=ROJO, marco=BLANCO)); A("atencion", tx("ATENCIÓN", 90, NEGRO, COND, fondo=AMAR, marco=NEGRO)); A("alta_presion", tx(["ALTA", "PRESIÓN"], 74, ROJO))
    for n, t in (("lox", "LOX"), ("rp1", "RP-1"), ("ch4", "CH4"), ("lh2", "LH2"), ("he", "He"), ("n2", "N2"), ("n2o", "N2O"), ("h2o", "H2O"), ("etoh", "C2H5OH")): A(n, tx(t, 150))
    A("hipergolico", tx(["HIPERGÓLICO", "TÓXICO"], 68, ROJO)); A("izar", tx(["▲ IZAR AQUÍ".replace("▲ ", ""), ], 72)); A("este_lado_arriba", tx(["ESTE LADO", "ARRIBA"], 64)); A("tierra", tx("TOMA DE TIERRA", 56)); A("llenado", tx("LLENADO", 62)); A("venteo", tx("VENTEO", 62)); A("drenaje", tx("DRENAJE", 62)); A("fragil", tx("FRÁGIL", 100, ROJO, marco=ROJO)); A("acceso", tx("ACCESO", 60)); A("no_abrir", tx(["NO ABRIR", "BAJO PRESIÓN"], 52, ROJO)); A("umbilical", tx("UMBILICAL A", 58)); A("empujar", tx("EMPUJAR", 54)); A("cuidado_caliente", tx(["SUPERFICIE", "CALIENTE"], 58, ROJO)); A("max_carga", tx(["CARGA MÁX.", "2 500 kg"], 58))
    A("retirar", tx(["RETIRAR ANTES", "DE VOLAR"], 84, BLANCO, COND, fondo=ROJO)); A("inspeccion", tx(["INSPECCIONADO", "Q.C. 07"], 50, AZUL, COND, marco=AZUL), .75); A("aprobado", tx(["PRUEBA", "HIDROSTÁTICA OK"], 46, VERDE, COND, marco=VERDE), .7); A("rechazado", tx("REVISAR", 70, ROJO, COND, marco=ROJO), .7)
    for i, t in enumerate(("N.º 0138-C", "LOTE 22-A", "S/N 04726", "TQ-LOX-3", "MOT-117", "VUELO 07", "ETAPA 1", "ETAPA 2", "PROTOTIPO", "UNIDAD 5")): A(f"serie_{i}", tx(t, 58, fu=EST if i % 3 else COND))
    A("flecha", flecha(256, 128, NEGRO)); A("flecha_roja", flecha(256, 128, ROJO)); A("flecha_blanca", flecha(256, 128, BLANCO)); A("cg", cg()); A("mira", mira()); A("regla", regla(), .35); A("rayas", rayas(640, 96, AMAR, NEGRO), .55); A("rayas_rojas", rayas(640, 96, BLANCO, ROJO), .55); A("rayas_ancho", rayas(640, 220, AMAR, NEGRO, 110), .6)
    for n, q in (("alto_voltaje", s_rayo), ("explosivo", s_explo), ("inflamable", s_fuego), ("radiacion", s_radio), ("laser", s_laser), ("gas_comprimido", s_gas), ("caliente", s_calor), ("precaucion", s_excl), ("corrosivo", s_corr)): A(n, triangulo(q), .38)
    A("placa_tanque", placa("TANQUE DE PROPELENTE", [("PRESIÓN MÁX.", "6,9 bar"), ("ENSAYO", "11,2 bar"), ("MATERIAL", "2219-T87"), ("SERIE", "0138-C")]), .3); A("placa_motor", placa("MOTOR COHETE", [("EMPUJE", "914 kN"), ("ENCENDIDOS", "11"), ("TIEMPO", "1 842 s"), ("SERIE", "MOT-117")]), .3); A("placa_general", placa("EQUIPO DE VUELO", [("MASA", "12,4 kg"), ("TENSIÓN", "28 V CC"), ("FECHA", "14-03"), ("SERIE", "04726")], col=(196, 172, 96)), .35); A("barras", barras(), .3)
    # --- numeros
    for i in range(10): A(f"num_{i}", tx(str(i), 230, NEGRO, RUSO, m=.06), .45)
    # --- pegatinas y marcador
    for n, q, w, h in (("estrella", P_estrella, 220, 220), ("rayo", P_rayo, 190, 300), ("llama", P_llama, 200, 252), ("calavera", P_calavera, 220, 220), ("planeta", P_planeta, 280, 210), ("cohete", P_cohete, 160, 300), ("casco", P_casco, 220, 212), ("huella", P_huella, 220, 200), ("sonrisa", P_sonrisa, 220, 220), ("ojo", P_ojo, 200, 140), ("boca", P_boca, 446, 204), ("corazon", P_corazon, 220, 206), ("cuadros", P_cuadros, 320, 160)): A("peg_" + n, silueta(q, w, h), .42)
    A("peg_club", tx(["CLUB DE", "COHETES"], 92, AMAR, SLAB, fondo=AZUL, marco=AMAR), .45); A("peg_espacio", tx("¡AL ESPACIO!", 110, ROJO, CARR, fondo=BLANCO, marco=ROJO), .45); A("peg_casa", tx(["HECHO", "EN CASA"], 76, BLANCO, SLAB, fondo=VERDE, marco=BLANCO), .5); A("peg_turbo", tx("TURBO", 130, NARA, CARR), .4); A("peg_marte", tx("MARTE O NADA", 84, BLANCO, RUSO, fondo=(150, 52, 26)), .5); A("peg_pixel", tx(["PLAYER 1", "LISTO"], 46, VERDE, PIX, fondo=NEGRO), .4)
    for i, t in enumerate(("cohete #3", "NO TOCAR", "agua hasta acá", "motor B6, ojo!", "este vuela seguro", "Nave 1", "arreglado x2")): A(f"cinta_{i}", cinta(t, sem=40 + i, tinta=(30, 30, 34) if i % 2 else (30, 44, 110)), .12)
    for i, t in enumerate(("Pancho", "SOLO ARRIBA", "3,2,1...", "volvé entero", "+ aletas!")): A(f"marcador_{i}", tx(t, 92, [NEGRO, ROJO, AZUL][i % 3], MANO), .4)
    # --- carteles de instalaciones
    A("salida", tx("SALIDA", 110, BLANCO, COND, fondo=VERDE, marco=BLANCO), .4); A("casco_obligatorio", tx(["USO OBLIGATORIO", "DE CASCO"], 70, BLANCO, COND, fondo=AZUL, marco=BLANCO), .45); A("prohibido_fumar", tx(["PROHIBIDO FUMAR", "PROPELENTES"], 70, ROJO, COND, fondo=BLANCO, marco=ROJO), .45); A("personal", tx(["SOLO PERSONAL", "AUTORIZADO"], 72, NEGRO, COND, fondo=AMAR, marco=NEGRO), .5); A("zona_carga", tx("ZONA DE CARGA", 90, AMAR, COND), .7); A("puerta_3", tx("PUERTA 3", 120, NEGRO, COND), .55); A("extintor", tx("EXTINTOR", 84, BLANCO, COND, fondo=ROJO), .4); A("plataforma_1", tx("PLATAFORMA 1", 120, BLANCO, COND), .6); A("sector_a", tx("A", 330, BLANCO, RUSO, m=.05), .55); A("sector_b", tx("B", 330, BLANCO, RUSO, m=.05), .55); A("velocidad_20", ss(lambda d, k: (d.ellipse([4 * k, 4 * k, 252 * k, 252 * k], fill=(*BLANCO, 255), outline=(*ROJO, 255), width=30 * k), d.text((128 * k, 130 * k), "20", font=F(COND, 150 * k), fill=(*NEGRO, 255), anchor="mm")), 256, 256), .4)
    A("pizarra", tx(["v = Isp·g·ln(m0/m1)", "m0/m1 = 3,6 -> 3 900 m/s", "falta: 2.ª etapa!!"], 60, (232, 236, 230), BRO, alin="i"), .35)
    # --- manchas
    for i in range(3): C[f"aceite_{i}"] = aceite(300 + i * 11)
    for i in range(3): C[f"oxido_chorreado_{i}"] = chorreado(340 + i * 11, (118, 58, 24))
    for i in range(2): C[f"negro_chorreado_{i}"] = chorreado(380 + i * 11, (26, 24, 22), f=.7)
    for i in range(2): C[f"hollin_{i}"] = hollin(410 + i * 11)
    for i in range(3): C[f"rasponazo_{i}"] = rasponazo(440 + i)
    for i in range(2): C[f"humedad_{i}"] = humedad(460 + i * 11)
    C["polvo_gris"] = polvo(480, (176, 170, 160)); C["polvo_rojo"] = polvo(490, (176, 104, 62)); C["mano"] = mano(500)
    C["salpicadura_roja"] = salpicadura(1, ROJO); C["salpicadura_blanca"] = salpicadura(2, BLANCO); C["salpicadura_azul"] = salpicadura(3, AZUL)
    for i in range(2): C[f"cinta_plata_{i}"] = cinta_plata(520 + i * 9)
    for i in range(2): C[f"quemadura_{i}"] = quemadura(540 + i * 9)
    for i in range(2): C[f"oxido_{i}"] = oxido(560 + i * 9)
    for i in range(3): C[f"saltado_{i}"] = saltado(580 + i * 9)
    return C

def empacar(C):
    im = np.zeros((T, T, 4), np.uint8); x = y = PAD; fila = 0; J = {}
    for n, q in sorted(C.items(), key=lambda kv: (-kv[1].size[1], kv[0])):
        w, h = q.size
        if x + w + PAD > T: x = PAD; y += fila + PAD; fila = 0
        assert y + h + PAD <= T, "atlas lleno"
        a = np.asarray(q).copy(); al = a[..., 3:4].astype(np.float32) / 255; m = (a[..., :3] * al).sum((0, 1)) / max(al.sum(), 1e-3)  # sangrado de color bajo la transparencia
        g = PAD // 2; im[y - g:y + h + g, x - g:x + w + g, :3] = m.astype(np.uint8); v = al[..., 0] > .02; r = im[y:y + h, x:x + w]; r[..., :3][v] = a[..., :3][v]; r[..., 3] = a[..., 3]
        J[n] = [round(x / T, 6), round(1 - (y + h) / T, 6), round((x + w) / T, 6), round(1 - y / T, 6), round(w / h, 4)]; x += w + PAD; fila = max(fila, h)
    print(f"{len(C)} calcomanias, atlas usado hasta {100*(y+fila)/T:.0f}%"); return Image.fromarray(im), J

if __name__ == "__main__":
    C = lista(); im, J = empacar(C); im.save(DAT + "/texturas/calcos.png", optimize=True)
    with open(DAT + "/calcos.json", "w", encoding="utf8") as f: f.write("{\n" + ",\n".join(f'"{k}":{json.dumps(v)}' for k, v in sorted(J.items())) + "\n}\n")
    print("%.1f MB" % (os.path.getsize(DAT + "/texturas/calcos.png") / 1e6))
    if len(sys.argv) > 1:
        cw, ch, cols = 200, 150, 12; ns = list(C); H = Image.new("RGB", (cw * cols, ch * -(-len(ns) // cols)), (128, 136, 146)); d = ImageDraw.Draw(H)
        for i, n in enumerate(ns): q = C[n].copy(); q.thumbnail((cw - 16, ch - 30)); x, y = i % cols * cw, i // cols * ch; H.paste(q, (x + (cw - q.size[0]) // 2, y + 20 + (ch - 24 - q.size[1]) // 2), q); d.text((x + 4, y + 3), n, fill=(255, 255, 170), font=F(SEMI, 14))
        H.save(sys.argv[1], quality=88)

"""Etiquetas, pantallas y dibujos planos que van pegados a los productos en 3D (se dibujan una vez y quedan en TMP/etiquetas)."""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from comun import *
from lamina import Lamina, color, mezcla
DIR = TMP + '/etiquetas'; HECHAS = {}
def etiqueta(f): HECHAS[f.__name__] = f; return f
def archivo(n, **k):
    """Ruta de la etiqueta n (la dibuja si no existe o si REHACER lo pide)."""
    os.makedirs(DIR, exist_ok=True); f = f'{DIR}/{n}.png'
    if not os.path.exists(f) or os.environ.get('REHACER'): im = HECHAS[n](**k); (im.final() if isinstance(im, Lamina) else im).save(f)
    return f
def rodaja(s, cascara='#ff8a00', blanco='#fff3d2', pulpa='#ffa51e', oscuro='#ff7a00', gajos=10, semilla=1):
    """Rodaja de citrico vista de frente, RGBA de s x s."""
    y, x = np.mgrid[0:s, 0:s].astype('f4'); x = (x - s / 2) / (s / 2); y = (y - s / 2) / (s / 2); r = np.hypot(x, y); a = np.arctan2(y, x); rg = np.random.default_rng(semilla); C = lambda c: np.array(color(c), 'f4')
    n = Image.fromarray((rg.random((s // 10, s // 10)) * 255).astype('u1')).resize((s, s), Image.BICUBIC); n = np.asarray(n, 'f4') / 255; ang = (a + math.pi) / math.tau * gajos; k = np.abs(ang - np.floor(ang) - .5) * 2; ancho = (1 - k) * math.pi / gajos * r; fibra = np.sin((ang * 26) + n * 5 + r * 3) * .5 + .5
    im = np.broadcast_to(C(cascara), (s, s, 3)).copy(); t = lambda e0, e1, v: np.clip((v - e0) / (e1 - e0), 0, 1)[..., None]
    im = im + (C(blanco) - im) * t(.955, .935, r); g = t(.022, .040, ancho) * t(.86, .84, r) * t(.07, .10, r); p = C(pulpa) + (C(oscuro) - C(pulpa)) * (fibra * .75 * np.clip(r * 1.2, 0, 1))[..., None]; p = p + (255 - p) * (np.clip(n - .72, 0, 1) * 1.4)[..., None]; im = im + (p - im) * g
    return Image.fromarray(np.dstack([np.clip(im, 0, 255), np.clip((1 - r) * s / 2, 0, 1) * 255]).astype('u1'), 'RGBA')

@etiqueta
def lata_frutonga():
    L = Lamina(2048, 960, '#ff5a1f'); L.degrade('#ff8a1f', '#ff4a1c', '#d81e4a')
    for x0 in (512, 1536):
        L.rayos(x0, 520, 22, '#ffd23a', .5, r=640); L.pegar(rodaja(900), x0, 610, ancho=620, giro=12, sombra=(0, 10, 18, .4))
        for dx, dy, g, c in ((-300, 210, 40, '#0fa08a'), (300, 230, -40, '#0fa08a'), (-250, 330, 70, '#12c4a0'), (255, 340, -70, '#12c4a0')): hoja(L, x0 + dx, dy, 300, g, c)
        L.texto('Frutonga', 'shrikhand', x0, 400, ancho=760, c='#ffffff', giro=17, borde=(15, '#7a0f3c'), sombra=(8, 14, 6, .55)); L.texto('NARANJA CON GAS', 'lilita', x0, 850, ancho=430, c='#fff3c4', borde=(6, '#7a0f3c'))
    for x in (0, 1024, 2048): L.texto('Frutonga', 'shrikhand', x, 500, ancho=560, c='#ffd23a', giro=90, opac=.9)
    return L
def hoja(L, x, y, l, giro, c):
    a = math.radians(giro); P = []
    for i in range(41): t = i / 40; w = math.sin(math.pi * t ** .8) * l * .2; P.append((t * l, -w))
    for i in range(40, -1, -1): t = i / 40; w = math.sin(math.pi * t ** .8) * l * .2; P.append((t * l, w))
    Q = [(x + (u - l / 2) * math.cos(a) - v * math.sin(a), y + (u - l / 2) * math.sin(a) + v * math.cos(a)) for u, v in P]; L.poli(Q, c); L.linea([Q[0], Q[40]], l * .015, mezcla(c, '#ffffff', .45))
@etiqueta
def lata_limeboom():
    L = Lamina(2048, 960, '#0a6a3c'); L.degrade('#12a35a', '#0a6a3c', '#063c26')
    for x0 in (512, 1536):
        for i, r in enumerate(range(620, 60, -56)): L.disco(x0, 470, r, '#c6f000' if i % 2 else '#0c8f4f', .92 if i % 2 else 1, borde=30 if i % 2 else 0)
        L.barra(x0 - 122, -10, x0 + 122, 970, '#063c26'); L.texto('LIMEBOOM', 'righteous', x0, 470, alto=None, ancho=890, c='#ffffff', giro=90); L.texto('LEMON-LIME', 'bebas', x0 + 175, 740, ancho=300, c='#ffffff', giro=90, borde=(5, '#063c26'))
    return L
def _rgba(L, m): im = L.final().convert('RGBA'); im.putalpha(m.resize(im.size, Image.LANCZOS)); return im
def calcomania(w, h, f, c='#ffffff'):
    """Dibujo de un solo color con fondo transparente: f(lamina) pinta en blanco sobre negro."""
    L = Lamina(w, h, '#000000'); f(L); m = L.final().convert('L'); im = Image.new('RGBA', (w, h), color(c) + (255,)); im.putalpha(m); return im
@etiqueta
def vaso_kremoka():
    def f(L): L.disco(400, 330, 300, '#ffffff'); L.disco(400, 330, 268, '#000000', borde=7); taza(L, 400, 300, 1.55, '#000000'); L.texto('KREMOKA', 'pop9', 400, 760, ancho=640); L.texto('ICE COFFEE', 'pop7', 400, 868, ancho=420, sep=.12)
    return calcomania(800, 930, f, '#fff6e8')
def taza(L, x, y, e, c):
    """Marca de Kremoka: una K que es taza con vapor."""
    L.linea([(x - 62 * e, y - 95 * e), (x - 62 * e, y + 95 * e)], 34 * e, c); L.linea([(x + 58 * e, y - 95 * e), (x - 30 * e, y), (x + 58 * e, y + 95 * e)], 34 * e, c)
@etiqueta
def vaso_yunduo():
    def f(L):
        for x, y, r in ((250, 250, 110), (390, 190, 150), (545, 240, 120), (660, 285, 80), (150, 300, 70)): L.disco(x, y, r, '#ffffff')
        L.barra(90, 250, 735, 370, '#ffffff', 60); L.texto('云朵', 'zhsans', 400, 262, alto=170, c='#000000', idioma='zh'); L.texto('奶茶', 'zhsans', 400, 510, alto=150, idioma='zh', sep=.08)
    return calcomania(800, 620, f, '#7a3f28')
@etiqueta
def botella_shuwarin():
    L = Lamina(2048, 740, '#fffdf2')
    for x0 in (512, 1536):
        L.disco(x0, 330, 300, '#ffd21a'); L.pegar(rodaja(700, '#f7c60a', '#fffbe0', '#ffe860', '#f5c81e', 10, 6), x0, 330, ancho=560, opac=.55); L.texto('シュワリン', 'jasans', x0, 330, ancho=640, c='#157a32', idioma='ja', borde=(14, '#ffffff'), giro=8); L.texto('ゆずソーダ', 'jasans', x0, 560, ancho=360, c='#157a32', idioma='ja', borde=(8, '#ffffff'))
        for i in range(26): a = i * 2.4; r = 330 + (i * 37 % 120); L.disco(x0 + r * math.cos(a) * 1.25, 330 + r * math.sin(a) * .8, 8 + i * 7 % 16, '#157a32' if i % 3 else '#ffd21a', borde=5 if i % 2 else 0)
    L.barra(0, 0, 2048, 26, '#157a32'); L.barra(0, 714, 2048, 740, '#157a32'); return L

@etiqueta
def latte():
    """Espuma de cafe con leche: un pajaro que vuela despacio, hecho de plumas de leche."""
    s = 1024; y, x = np.mgrid[0:s, 0:s].astype('f4'); x = (x - s / 2) / (s / 2); y = -(y - s / 2) / (s / 2); rg = np.random.default_rng(3); ru = lambda n, k: np.asarray(Image.fromarray((np.random.default_rng(k).random((n, n)) * 255).astype('u1')).resize((s, s), Image.BICUBIC), 'f4') / 255 - .5
    x = x + ru(9, 1) * .05; y = y + ru(9, 2) * .05; m = np.zeros((s, s), 'f4'); sv = lambda v, e=.022: 1 / (1 + np.exp(-v / e * 2.2))
    def ala(cx, cy, g0, g1, n, l, an):
        """Abanico de plumas desde el hombro."""
        r = np.zeros((s, s), 'f4')
        for k in range(n):
            t = k / (n - 1); a = math.radians(g0 + (g1 - g0) * t); L_ = l * (1 - .52 * t ** 1.3); u = ((x - cx) * math.cos(a) + (y - cy) * math.sin(a)) / L_; v = -(x - cx) * math.sin(a) + (y - cy) * math.cos(a); v = v - .06 * np.clip(u, 0, 1) ** 2 * (1 if g1 > g0 else -1); w = an * (.30 + .70 * np.clip(u, 0, 1) ** .8) * np.sqrt(np.clip(1 - np.clip((u - .80) / .20, 0, 1) ** 2, 0, 1)); r = np.maximum(r, sv(w - np.abs(v), .010) * (u > .05) * (u < 1))
        return r
    m = np.maximum(m, ala(.05, -.10, 128, 52, 7, .86, .050)); m = np.maximum(m, ala(.16, -.14, 40, 8, 4, .56, .040)); u, v = x + .02, y + .22; cu = sv(.21 - np.hypot(u * .62, v * 1.55 + u * .25), .02); m = np.maximum(m, cu); m = np.maximum(m, sv(.115 - np.hypot(x + .40, y + .10), .018)); pico = sv(.052 - np.abs(y + .115) - (-.50 - x) * .30, .012) * (x < -.46) * (x > -.66); m = np.maximum(m, pico)
    for k, g in enumerate((-14, -28, -42)): a = math.radians(g); uu = (x - .24) * math.cos(a) + (y + .26) * math.sin(a); vv = -(x - .24) * math.sin(a) + (y + .26) * math.cos(a); m = np.maximum(m, sv(.038 - np.abs(vv) - np.clip(uu - .34, 0, 1) * .3, .012) * (uu > 0) * (uu < .46))
    m *= 1 - sv(.022 - np.hypot(x + .425, y + .085), .006); r = np.hypot(x, y); b = np.array(color('#a8632c'), 'f4') + (np.array(color('#6b3413'), 'f4') - np.array(color('#a8632c'), 'f4')) * np.clip(ru(14, 5) * .9 + ru(60, 6) * .5 + .35 + r * .25, 0, 1)[..., None]; le = np.array(color('#fbeedb'), 'f4') + ru(80, 8)[..., None] * 10; im = b + (le - b) * np.clip(m, 0, 1)[..., None]; im = im + (np.array(color('#e2b98a'), 'f4') - im) * (sv(r - .90, .02) * .55)[..., None]
    bu = ru(200, 9); im += (np.clip(bu - .36, 0, 1) * 260 * (r > .72))[..., None]; return Image.fromarray(np.clip(im, 0, 255).astype('u1'))

@etiqueta
def papel_xocambo():
    """Envoltorio de la tableta: la marca va de costado, a lo largo."""
    L = Lamina(1200, 2040, '#0d4f4c'); y, x = np.mgrid[0:L.H, 0:L.W].astype('f4'); x /= L.E; y /= L.E; g = np.maximum(np.abs(((x / 120) % 1) - .5), np.abs(((y / 120) % 1) - .5)); r = ((x // 120 + y // 120) % 2 == 0) * (g < .30) + ((x // 120 + y // 120) % 2 == 1) * (np.abs(((x / 120) % 1) - .5) + np.abs(((y / 120) % 1) - .5) < .34); a = np.asarray(L.im, 'f4'); L._poner(a + (np.array(color('#167069'), 'f4') - a) * r[..., None]); L.barra(330, -10, 800, 2060, '#f6e3c0'); L.barra(350, -10, 780, 2060, '#c8391c'); L.texto('XOCAMBO', 'abril', 535, 1020, ancho=1650, c='#fff1d6', giro=90); L.texto('CACAO 70 %', 'bebas', 720, 1020, ancho=620, c='#ffcf87', giro=90, sep=.1); return L

@etiqueta
def mantel():
    """Cuadritos rojos y blancos de mantel."""
    s = 512; y, x = np.mgrid[0:s, 0:s] * 4 // s % 2; t = np.sin((np.mgrid[0:s, 0:s][0] + np.mgrid[0:s, 0:s][1]) * math.pi / 3) * .06; k = np.clip((x + y) / 2 + t * ((x + y) == 1), 0, 1)[..., None]; return Image.fromarray(np.clip(np.array([255, 252, 245]) * (1 - k) + np.array(color('#c4141c')) * k, 0, 255).astype('u1'))

# ---------------------------------------------------------------- dibujos con PIL directo (muchos trazos finos)
def poner(im, txt, k, x, y, ancho=None, alto=None, c='#ffffff', giro=0, sep=0.0, idioma=None):
    """Escribe sobre una imagen PIL comun, centrado en (x, y)."""
    m = tinta(txt, k, 200, sep, idioma); e = min(([ancho / m.width] if ancho else []) + ([alto / m.height] if alto else [])); m = tinta(txt, k, max(8, round(200 * e * 2)), sep, idioma); e = min(([ancho / m.width] if ancho else []) + ([alto / m.height] if alto else [])); m = m.resize((max(1, round(m.width * e)), max(1, round(m.height * e))), Image.LANCZOS)
    if giro: m = m.rotate(giro, Image.BICUBIC, expand=True)
    im.paste(Image.new('RGB', m.size, tuple(int(v) for v in color(c))) if im.mode == 'RGB' else Image.new('RGBA', m.size, tuple(int(v) for v in color(c)) + (255,)), (round(x - m.width / 2), round(y - m.height / 2)), m)
def hexc(c): return tuple(int(v) for v in color(c))
def polar(cx, cy, r, h): """h: vuelta en grados desde las 12, horario."""; a = math.radians(h - 90); return cx + r * math.cos(a), cy + r * math.sin(a)
@etiqueta
def esfera_orbitaire():
    """Cuadrante del cronografo (las 12 arriba)."""
    N = 4096; c = N / 2; y, x = np.mgrid[0:N // 4, 0:N // 4].astype('f4') / (N / 8) - 1; r = np.hypot(x, y); a = np.arctan2(y, x); b = .55 + .45 * np.cos(a * 2 + .9) ** 2; g = np.clip(1.15 - r * .55, 0, 1) * b; C0, C1 = np.array(color('#060914'), 'f4'), np.array(color('#1e3260'), 'f4'); im = Image.fromarray(np.clip(C0 + (C1 - C0) * g[..., None], 0, 255).astype('u1')).resize((N, N), Image.BICUBIC); d = ImageDraw.Draw(im); O = hexc('#f0c886'); B = hexc('#f2f4fa')
    for i in range(240):
        l = .030 if i % 4 else .048; p, q = polar(c, c, c * .985, i * 1.5), polar(c, c, c * (.985 - l), i * 1.5); d.line([p, q], fill=B if i % 20 else O, width=5 if i % 4 else 11)
    for sx, sy, n, t in ((.46, 0, 30, ('10', '20', '30')), (-.46, 0, 60, ('20', '40', '60')), (0, .46, 12, ('4', '8', '12'))):
        X, Y, R = c + sx * c, c + sy * c, .262 * c; d.ellipse([X - R, Y - R, X + R, Y + R], fill=hexc('#070a12'))
        for k in range(16): q = R * (.97 - k * .055); d.ellipse([X - q, Y - q, X + q, Y + q], outline=(18 + k % 2 * 8, 24 + k % 2 * 9, 40 + k % 2 * 14), width=9)
        for i in range(n if n > 12 else 60): m = i % (n // 6 if n > 12 else 5) == 0; p, q = polar(X, Y, R * .95, i * 360 / (n if n > 12 else 60)), polar(X, Y, R * (.76 if m else .85), i * 360 / (n if n > 12 else 60)); d.line([p, q], fill=O if m else B, width=11 if m else 6)
        for i, tx in enumerate(t): px, py = polar(X, Y, R * .54, (i + 1) * 120); poner(im, tx, 'oswald', px, py, alto=R * .20, c='#f2f4fa')
    X, Y = c, c * .52; d.ellipse([X - 62, Y - 62, X + 62, Y + 62], outline=O, width=13); d.ellipse([X - 120, Y - 40, X + 120, Y + 40], outline=O, width=9); d.ellipse([X + 82, Y - 48, X + 118, Y - 12], fill=O); poner(im, 'ORBITAIRE', 'mont7', c, c * .645, ancho=c * .52, c='#f6e0b8', sep=.10); poner(im, 'AUTOMATIC', 'mont7', c, c * .725, ancho=c * .24, c='#c9d2e6', sep=.18); return im.resize((2048, 2048), Image.LANCZOS)
@etiqueta
def bisel_orbitaire():
    N = 4096; c = N / 2; im = Image.new('RGB', (N, N), hexc('#07080b')); d = ImageDraw.Draw(im)
    for v in (400, 300, 240, 200, 180, 160, 150, 140, 130, 120, 110, 100, 90, 80, 75, 70, 65, 60): h = 3600 / v * 6; px, py = polar(c, c, c * .925, h); poner(im, str(v), 'oswald', px, py, alto=c * .058, c='#e9d7b2', giro=-h if not 90 < h % 360 < 270 else 180 - h)
    for i in range(120): h = i * 3; p, q = polar(c, c, c * .855, h), polar(c, c, c * (.875 if i % 5 else .885), h); d.line([p, q], fill=hexc('#e9d7b2'), width=8)
    for i, t in enumerate('TACHYMETER'): h = 7 + i * 4.1; px, py = polar(c, c, c * .925, h); poner(im, t, 'mont7', px, py, alto=c * .042, c='#e0a54a', giro=-h)
    return im.resize((2048, 2048), Image.LANCZOS)
def trazo2d(im, P, r, cols, sombra=.45, tramos=14, luz=(-.55, -.75)):
    """Trazo de pintura gruesa sobre una imagen: P = puntos en pixeles (Catmull-Rom), color a lo largo, volumen de tubo."""
    from scipy.spatial import cKDTree
    P = np.array(P, 'f4'); Q = []; n = len(P)
    for i in range(n - 1):
        a, b, c, e = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, n - 1)]
        for t in np.linspace(0, 1, 60, endpoint=False): Q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
    Q = np.array(Q + [P[-1]]); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(Q, axis=0).T))]); U = L / L[-1]; W, H = im.size; a = np.asarray(im, 'f4').copy(); yy, xx = np.mgrid[0:H, 0:W].astype('f4'); G = np.stack([xx, yy], -1).reshape(-1, 2); cs = np.array([color(c) for c in cols], 'f4'); m = len(Q)
    for k in range(tramos):
        i0, i1 = m * k // tramos, min(m * (k + 1) // tramos + 3, m); q = Q[i0:i1]; x0, y0 = np.maximum(q.min(0) - r * 1.7, 0).astype(int); x1, y1 = np.minimum(q.max(0) + r * 1.7, (W, H)).astype(int)
        if x1 <= x0 or y1 <= y0: continue
        g = np.stack(np.mgrid[y0:y1, x0:x1][::-1], -1).astype('f4'); d, j = cKDTree(q).query(g.reshape(-1, 2), workers=1); d = d.reshape(g.shape[:2]); j = j.reshape(g.shape[:2]); v = (g - q[j]) / r; u = U[i0:i1][j] * (len(cs) - 1); f = np.minimum(u.astype(int), len(cs) - 2); c = cs[f] + (cs[f + 1] - cs[f]) * (u - f)[..., None]; z = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)); s = np.clip(v[..., 0] * luz[0] + v[..., 1] * luz[1], -1, 1) * .55 + z * .62; c = c * (.62 + .50 * np.clip(s, 0, 1))[..., None]; br = np.clip((v[..., 0] * luz[0] + v[..., 1] * luz[1]) * .8 + z * .62, 0, 1) ** 22; c = c + (255 - c) * (br * .85)[..., None]; t0 = q[1] - q[0]; e0 = np.hypot(*t0); ini = True if k == 0 else (j > 0) | ((g - q[0]) @ t0 / e0 > -.5 * e0); ok = ini & (True if k == tramos - 1 else j < len(q) - 1); A = (np.clip(r - d, 0, 1) * ok)[..., None]; R = a[y0:y1, x0:x1]
        R *= 1 - (sombra * np.exp(-np.clip((d - r * .9) / (r * .38), 0, 9) ** 2) * (d > r * .9) * ini * (j < len(q) - 3))[..., None]
        a[y0:y1, x0:x1] = R * (1 - A) + c * A
    return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
@etiqueta
def pantalla_trazo():
    """Fondo de pantalla: el trazo de colores, con la hora."""
    W, H = 1000, 2160; y, x = np.mgrid[0:H, 0:W].astype('f4'); t = np.clip(y / H * .8 + x / W * .35, 0, 1)[..., None]; a = np.array(color('#1a0a6e'), 'f4') * (1 - t) + np.array(color('#4a1cff'), 'f4') * t; g = np.exp(-((x - 760) ** 2 + (y - 1500) ** 2) / 520 ** 2)[..., None]; a = a + (np.array(color('#ff4fa0'), 'f4') - a) * g * .75; im = Image.fromarray(np.clip(a, 0, 255).astype('u1'))
    im = trazo2d(im, [(-160, 1180), (180, 900), (560, 860), (820, 1080), (640, 1420), (260, 1420), (190, 1090), (520, 980), (880, 1290), (760, 1720), (320, 1760), (-160, 1980)], 92, ['#ffd21a', '#ff7a2a', '#ff2e8a', '#c22cff', '#3a6bff', '#18e0ff'], tramos=26); poner(im, '10:24', 'mont9', W / 2, 430, ancho=680, c='#ffffff'); poner(im, 'LUNES 8', 'mont7', W / 2, 262, ancho=300, c='#ffffff', sep=.12); d = ImageDraw.Draw(im); d.rounded_rectangle([330, 2090, 670, 2104], 7, fill=(255, 255, 255)); return im
@etiqueta
def etiq_espumara():
    """Etiqueta del champu: letras blancas y doradas sobre transparente."""
    L = Image.new('RGBA', (1100, 1000), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    for x, y, r in ((470, 170, 92), (610, 130, 60), (665, 235, 40), (560, 262, 30), (395, 80, 28)): d.ellipse([x - r, y - r, x + r, y + r], outline=(255, 255, 255, 255), width=11); d.arc([x - r * .68, y - r * .68, x + r * .68, y + r * .68], 190, 260, fill=(255, 255, 255, 255), width=9)
    poner(L, 'Espumara', 'abril', 550, 440, ancho=960, c='#ffffff'); d.rectangle([250, 585, 850, 591], fill=hexc('#ffe19a') + (255,)); poner(L, 'BRILLO DE ESTRELLA', 'mont7', 550, 655, ancho=700, c='#ffffff', sep=.12); poner(L, 'champú', 'play', 550, 765, ancho=250, c='#ffffff'); poner(L, '400 ml', 'mont', 550, 900, ancho=130, c='#ffffff'); return L
@etiqueta
def disco_melodrom():
    """Tapa del auricular: surcos de disco y la M hecha de barras de sonido."""
    N = 2048; c = N / 2; y, x = np.mgrid[0:N, 0:N].astype('f4') - c; r = np.hypot(x, y) / c; a = np.arctan2(y, x); s = .5 + .5 * np.sin(r * 210); k = .75 + .25 * np.cos(a * 2 + .7) ** 2; im = Image.fromarray(np.clip(np.array(color('#e9c9a0'), 'f4') * ((.80 + .20 * s) * k)[..., None], 0, 255).astype('u1')); d = ImageDraw.Draw(im); d.ellipse([c * .42, c * .42, c * 1.58, c * 1.58], fill=hexc('#e2231a'))
    for i, h in enumerate((.30, .62, .40, .24, .40, .62, .30)): X = c + (i - 3) * c * .135; d.rounded_rectangle([X - c * .042, c - h * c * .55, X + c * .042, c + h * c * .55], c * .042, fill=(255, 246, 236))
    return im.resize((1024, 1024), Image.LANCZOS)

@etiqueta
def parche_trotaloma():
    """Parche cosido: lomas y camino."""
    im = Image.new('RGBA', (1140, 810), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([6, 6, 1134, 804], 90, fill=hexc('#fff3d6') + (255,)); d.rounded_rectangle([34, 34, 1106, 776], 70, outline=hexc('#e2482a') + (255,), width=14)
    d.ellipse([690, 110, 890, 310], fill=hexc('#ffb52a') + (255,)); d.polygon([(110, 520), (360, 190), (560, 440), (680, 300), (1030, 520)], fill=hexc('#1f8f7a') + (255,)); d.polygon([(360, 190), (300, 270), (350, 300), (390, 262), (440, 290)], fill=(255, 255, 255, 255)); poner(im, 'TROTALOMA', 'passion9', 570, 640, ancho=880, c='#e2482a'); return im
@etiqueta
def mapa():
    """Papel de mapa con curvas de nivel."""
    s = 1024; y, x = np.mgrid[0:s, 0:s].astype('f4') / s; h = np.sin(x * 9 + np.sin(y * 7) * 1.4) + np.cos(y * 11 + x * 4) + .6 * np.sin(x * 23 + y * 17); k = np.abs(((h * 3) % 1) - .5) * 2; a = np.where((k < .16)[..., None], np.array(color('#9a7a3a'), 'f4'), np.array(color('#f6ecd0'), 'f4')); a = np.where((h < -1.2)[..., None], a * .4 + np.array(color('#8fd0e0'), 'f4') * .6, a); im = Image.fromarray(a.astype('u1')); d = ImageDraw.Draw(im); d.line([(80, 900), (300, 640), (420, 700), (620, 420), (900, 180)], fill=hexc('#d8322a'), width=12, joint='curve'); return im
@etiqueta
def pantalla_pluma():
    """Pantalla de la notebook: cielo de atardecer con nubes de plumas."""
    W, H = 1600, 1000; y, x = np.mgrid[0:H, 0:W].astype('f4'); t = np.clip(y / H, 0, 1)[..., None]; a = np.array(color('#4a2cb8'), 'f4') * (1 - t) + np.array(color('#ff8a8a'), 'f4') * t; g = np.exp(-((x - 1060) ** 2 + (y - 620) ** 2) / 300 ** 2)[..., None]; a = a + (np.array(color('#ffe09a'), 'f4') - a) * g; im = Image.fromarray(np.clip(a, 0, 255).astype('u1')); d = ImageDraw.Draw(im); d.ellipse([950, 510, 1170, 730], fill=hexc('#fff2c8'))
    im = trazo2d(im, [(-100, 860), (260, 720), (560, 840), (900, 760), (1260, 860), (1700, 740)], 105, ['#ff5a8a', '#ffa07a', '#ffd9b0'], tramos=10); im = trazo2d(im, [(-100, 990), (320, 900), (760, 980), (1180, 930), (1700, 1010)], 110, ['#7a3cff', '#c85aff', '#ff7ac0'], tramos=10); poner(im, 'Hello.', 'pop7', 420, 330, ancho=520, c='#ffffff'); return im

@etiqueta
def tazon():
    """Tazon de ramen: rojo por fuera con guarda y lunas. v = largo del perfil (afuera 0..~.55)."""
    W, H = 4096, 2048; im = Image.new('RGB', (W, H), hexc('#fff4e2')); d = ImageDraw.Draw(im); y = lambda v: H * (1 - v); d.rectangle([0, y(.562), W, y(0)], fill=hexc('#b3160e')); d.rectangle([0, y(.565), W, y(.545)], fill=hexc('#f0c05a'))
    n = 32
    for i in range(n):
        x0 = W * i / n; w = W / n; y0, y1 = y(.530), y(.455); a = 12
        d.line([(x0 + a, y1), (x0 + a, y0), (x0 + w - a, y0), (x0 + w - a, y1 - 24), (x0 + w * .34, y1 - 24), (x0 + w * .34, y0 + 44), (x0 + w * .62, y0 + 44)], fill=hexc('#fff1d0'), width=13)
    d.rectangle([0, y(.445), W, y(.435)], fill=hexc('#f0c05a'))
    for i in range(8): x = W * (i + .5) / 8; r = 118; Y = y(.355); d.ellipse([x - r, Y - r * .86, x + r, Y + r * .86], fill=hexc('#ffd98a')); d.ellipse([x - r + 62, Y - r * .86 - 16, x + r + 40, Y + r * .86 - 44], fill=hexc('#b3160e'))
    return im
@etiqueta
def chashu():
    """Corte de panceta arrollada: espiral de carne y grasa."""
    s = 700; y, x = (np.mgrid[0:s, 0:s].astype('f4') - s / 2) / (s / 2); r = np.hypot(x, y); a = np.arctan2(y, x); rg = np.random.default_rng(3); n = np.asarray(Image.fromarray((rg.random((24, 24)) * 255).astype('u1')).resize((s, s), Image.BICUBIC), 'f4') / 255 - .5; n2 = np.asarray(Image.fromarray((rg.random((90, 90)) * 255).astype('u1')).resize((s, s), Image.BICUBIC), 'f4') / 255 - .5; e = (r * 2.5 - a / math.tau + n * .22) % 1; g = np.clip((.34 - np.abs(e - .5)) / .10, 0, 1); C = lambda c: np.array(color(c), 'f4'); m = C('#b5694a') + (C('#7a3520') - C('#b5694a')) * np.clip(n2 * 1.6 + .5, 0, 1)[..., None]; f = C('#ffe2c4') + (C('#f0b88e') - C('#ffe2c4')) * np.clip(n2 + .4, 0, 1)[..., None]; im = m * g[..., None] + f * (1 - g[..., None]); b = np.clip((r - .86) / .12, 0, 1)[..., None]; im = im * (1 - b) + C('#6a2a10') * b; return Image.fromarray(np.clip(im, 0, 255).astype('u1'))
@etiqueta
def narutomaki():
    s = 600; y, x = (np.mgrid[0:s, 0:s].astype('f4') - s / 2) / (s / 2); r = np.hypot(x, y); a = np.arctan2(y, x); e = np.abs(((r * 2.3 - a / math.tau) % 1) - .5); g = np.clip((.17 - e) / .03, 0, 1) * (r < .66) * (r > .08); im = np.array(color('#fffaf4'), 'f4') * (1 - g[..., None]) + np.array(color('#ff5a8a'), 'f4') * g[..., None]; return Image.fromarray(im.astype('u1'))
@etiqueta
def frutilla_corte():
    """Frutilla cortada al medio, con alfa."""
    s = 700; y, x = (np.mgrid[0:s, 0:s].astype('f4') - s / 2) / (s / 2); y = -y; an = .60 * np.clip(1 - ((y - .16) / .80) ** 2, 0, 1) ** .62 * (1 - .30 * np.clip(-y, 0, 1)); d = an - np.abs(x); q = np.clip(1 - np.abs(x) / np.maximum(an, 1e-3), 0, 1); C = lambda c: np.array(color(c), 'f4'); t = np.clip(q * 1.25, 0, 1)[..., None]; im = C('#e01228') * (1 - t) + C('#ff8a8a') * t; c = np.exp(-(np.abs(x) / .10) ** 2 - ((y - .10) / .46) ** 4)[..., None]; im = im * (1 - c * .85) + C('#fff0ea') * c * .85; f = (np.sin(np.arctan2(y - .5, x) * 34) * .5 + .5) * np.clip(q * 2, 0, 1) * (1 - q); im = im + (C('#fff0ea') - im) * (f * .55)[..., None]; A = np.clip(d * 90, 0, 1) * (y < .78); return Image.fromarray(np.dstack([np.clip(im, 0, 255), A * 255]).astype('u1'), 'RGBA')

def estrella2(x, y, r, n=5, k=.45, giro=-90): return [(x + (r if i % 2 == 0 else r * k) * math.cos(math.radians(giro + i * 180 / n)), y + (r if i % 2 == 0 else r * k) * math.sin(math.radians(giro + i * 180 / n))) for i in range(2 * n)]
@etiqueta
def balde_astrello():
    """Balde de pochoclo: noche roja con rayos dorados y estrella de cine (el mismo frente dos veces)."""
    W, H = 1536, 1024; x0 = W // 2; im = Image.new('RGB', (W, H), hexc('#7a0c1c')); d = ImageDraw.Draw(im)
    for i in range(24): a, b = math.radians(i * 15), math.radians(i * 15 + 7); R = 1400; d.polygon([(x0, 620), (x0 + R * math.cos(a), 620 + R * math.sin(a)), (x0 + R * math.cos(b), 620 + R * math.sin(b))], fill=hexc('#a3142a'))
    d.rectangle([0, 0, 8, H], fill=hexc('#7a0c1c')); d.rectangle([W - 9, 0, W, H], fill=hexc('#7a0c1c')); d.ellipse([x0 - 300, 200, x0 + 300, 800], fill=hexc('#ffd86a')); d.ellipse([x0 - 268, 232, x0 + 268, 768], fill=hexc('#7a0c1c')); poner(im, 'ASTRELLO', 'righteous', x0, 500, ancho=900, c='#fff3dc'); d.rectangle([x0 - 450, 588, x0 + 450, 600], fill=hexc('#ffd86a')); poner(im, 'CINEMA', 'bebas', x0, 668, ancho=300, c='#ffd86a', sep=.12); d.polygon(estrella2(x0, 330, 66), fill=hexc('#ffd86a'))
    for dx, y, r in ((-470, 230, 40), (470, 230, 40), (-520, 760, 30), (520, 760, 30), (-360, 880, 24), (360, 880, 24)): d.polygon(estrella2(x0 + dx, y, r), fill=hexc('#ffd86a'))
    d.rectangle([0, 0, W, 60], fill=hexc('#ffd86a')); d.rectangle([0, H - 60, W, H], fill=hexc('#ffd86a')); r = Image.new('RGB', (W * 2, H)); r.paste(im, (0, 0)); r.paste(im, (W, 0)); return r

@etiqueta
def etiq_mulbit():
    im = Image.new('RGBA', (1100, 600), (0, 0, 0, 0)); poner(im, '물빛', 'kosans', 550, 225, alto=260, c='#1c5f8a', idioma='ko', sep=.05); poner(im, 'MULBIT', 'mont7', 550, 440, ancho=330, c='#1c5f8a', sep=.25); poner(im, '수분크림', 'kosans', 550, 540, alto=62, c='#1c5f8a', idioma='ko', sep=.1); return im
@etiqueta
def etiq_mentaluna():
    """Pomo: el frente queda en v = .5 (loft: u = largo, v = vuelta)."""
    W, H = 2400, 1700; im = Image.new('RGB', (W, H), (255, 255, 255)); d = ImageDraw.Draw(im); y, x = np.mgrid[0:H, 0:W].astype('f4'); k = np.clip((x - 1380 - 150 * np.sin(y / H * math.tau * 2 + .6)) / 6, 0, 1)[..., None]; k2 = np.clip((x - 1300 - 150 * np.sin(y / H * math.tau * 2 + .6)) / 6, 0, 1)[..., None]; a = np.array([255, 255, 255], 'f4'); a = a * (1 - k2) + np.array(color('#7fe6ff'), 'f4') * k2; a = a * (1 - k) + np.array(color('#0fa3b5'), 'f4') * k; im = Image.fromarray(a.astype('u1')); d = ImageDraw.Draw(im)
    for y0 in (H / 2,): d.ellipse([1690, y0 - 150, 1990, y0 + 150], fill=(255, 255, 255)); d.ellipse([1750, y0 - 178, 2030, y0 + 102], fill=hexc('#0fa3b5')); poner(im, 'MENTALUNA', 'pop9', 830, y0 - 36, ancho=1010, c='#0fa3b5'); poner(im, 'MENTA FRESCA', 'mont7', 700, y0 + 122, ancho=560, c='#ff5a7a', sep=.12)
    return im.transpose(Image.FLIP_TOP_BOTTOM)   # el loft lo muestra espejado
@etiqueta
def cristal_ottilie():
    """Lo que se refleja en los anteojos: sol, mar y palmera."""
    W, H = 900, 760; y, x = np.mgrid[0:H, 0:W].astype('f4'); t = np.clip(y / H, 0, 1); C = lambda c: np.array(color(c), 'f4'); P = [(0, '#2a1a6b'), (.30, '#b03a8a'), (.50, '#ff7a4a'), (.62, '#ffd06a')]; a = np.zeros((H, W, 3), 'f4') + C(P[0][1])
    for (p, c0), (q, c1) in zip(P, P[1:]): k = np.clip((t - p) / (q - p), 0, 1)[..., None]; a = np.where((t >= p)[..., None], C(c0) + (C(c1) - C(c0)) * k, a)
    d = np.hypot(x - 330, y - 430); a = a + (C('#fff0b0') - a) * np.clip((118 - d) / 3, 0, 1)[..., None]; a = a + (C('#ffd06a') - a) * (np.exp(-(d / 210) ** 2) * .5)[..., None]; m = (t > .62)[..., None]; w = C('#1a3a8a') + (C('#ff9a5a') - C('#1a3a8a')) * (np.exp(-((x - 330) / 150) ** 2) * (np.sin(y * .32 + np.sin(x * .05) * 1.2) > -.1))[..., None]; a = np.where(m, w, a); im = Image.fromarray(np.clip(a, 0, 255).astype('u1')); d = ImageDraw.Draw(im); T = [(700 + 40 * math.sin(i / 20 * 1.4), 760 - i * 24) for i in range(20)]; d.line(T, fill=hexc('#140a34'), width=22, joint='curve'); cx, cy = T[-1]
    for g in (-170, -140, -100, -60, -25, 10, 40, 150): P = [(cx + r * 210 * math.cos(math.radians(g)), cy + r * 210 * math.sin(math.radians(g)) + r * r * 120) for r in np.linspace(0, 1, 12)]; [d.line(P[i:i + 2], fill=hexc('#140a34'), width=int(34 * (1 - i / 12) + 4)) for i in range(11)]
    return im

def _letra_farol(t): im = Image.new('RGBA', (700, 760), (0, 0, 0, 0)); poner(im, t, 'zhserif', 350, 380, 560, 560, '#1c0402', idioma='zh'); return im
for _i, _t in enumerate('元宵灯会'): HECHAS[f'farol_{_i}'] = lambda t=_t: _letra_farol(t)
@etiqueta
def esfera_vaiven():
    """Cuadrante esmaltado con numeros romanos."""
    S = 1400; im = Image.new('RGB', (S, S), hexc('#fbf3e2')); d = ImageDraw.Draw(im); c = S / 2; ti = hexc('#1c1712')
    for r, w in ((690, 4), (672, 3), (606, 3)): d.ellipse([c - r, c - r, c + r, c + r], outline=ti, width=w)
    for k in range(60): a = math.radians(k * 6 - 90); r0, r1 = (612, 666) if k % 5 == 0 else (630, 666); d.line([c + r0 * math.cos(a), c + r0 * math.sin(a), c + r1 * math.cos(a), c + r1 * math.sin(a)], fill=ti, width=12 if k % 5 == 0 else 5)
    for k, t in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')): a = math.radians(k * 30 - 90); q = Image.new('RGBA', (320, 320), (0, 0, 0, 0)); poner(q, t, 'play9', 160, 160, alto=112, c='#1c1712'); q = q.rotate(-k * 30 + (180 if 90 < k * 30 < 270 else 0), Image.BICUBIC); im.paste(q, (round(c + 520 * math.cos(a) - 160), round(c + 520 * math.sin(a) - 160)), q)
    poner(im, 'Vaivén', 'play7', c, c - 215, alto=96, c='#8a5a1a'); poner(im, 'RELOJERÍA', 'mont7', c, c + 235, ancho=250, c='#8a5a1a', sep=.2); return im
@etiqueta
def esfera_heist():
    S = 1400; y, x = np.mgrid[0:S, 0:S].astype('f4'); c = S / 2; r = np.hypot(x - c, y - c) / c; C = lambda q: np.array(color(q), 'f4'); a = C('#1a5a66') + (C('#04141a') - C('#1a5a66')) * np.clip(r * 1.05, 0, 1)[..., None]; t = np.arctan2(y - c, x - c); a = a * (1 + .10 * np.sin(t * 60 + 6 * np.sin(r * 16)) * (r < .62))[..., None]; im = Image.fromarray(np.clip(a, 0, 255).astype('u1')); d = ImageDraw.Draw(im); o = hexc('#f0c070')
    for q, w in ((688, 6), (640, 4), (452, 5)): d.ellipse([c - q, c - q, c + q, c + q], outline=o, width=w)
    for k in range(60): g = math.radians(k * 6 - 90); d.line([c + 646 * math.cos(g), c + 646 * math.sin(g), c + 682 * math.cos(g), c + 682 * math.sin(g)], fill=o, width=13 if k % 5 == 0 else 5)
    for k, n in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')): g = math.radians(k * 30 - 90); q = Image.new('RGBA', (320, 320), (0, 0, 0, 0)); poner(q, n, 'play9', 160, 160, alto=122, c='#f6cf86'); q = q.rotate(-k * 30 + (180 if 90 < k * 30 < 270 else 0), Image.BICUBIC); im.paste(q, (round(c + 545 * math.cos(g) - 160), round(c + 545 * math.sin(g) - 160)), q)
    return im

def _punto(trenza):
    """Altura del tejido (gris): columnas de puntos en V; si hay trenza, dos cordones que se cruzan cada tanto. Se repite sin costura."""
    S = 1200; y, x = np.mgrid[0:S, 0:S].astype('f4') / S; n = 30
    def _v(u, v, na): q = np.abs(u - .5) * 2; t = (v - q * .85) % 1; h = np.sqrt(np.clip(1 - ((t - .5) / .52) ** 2, 0, 1)) * np.clip(1 - ((q - .5) / .56) ** 4, 0, 1); return h
    b = _v(x * n % 1, y * 26, n) * .75
    if trenza:
        for c in (.18, .5, .82):
            for s_ in (0, .5): w = c + .048 * np.sin(math.tau * (y * 3 + s_)); al = .5 + .5 * np.cos(math.tau * (y * 3 + s_)); d = np.abs(x - w) / .044; m = d < 1; cu = np.sqrt(np.clip(1 - d ** 2, 0, 1)); h = .55 + .45 * cu * (.72 + .28 * al) - .10 * (np.sin(math.tau * (y * 40 + np.sign(x - w) * d * .9)) > .55); b = np.where(m & (h > b * 1.0), h, b)
            for s_ in (-1, 1): e = np.abs(x - c - s_ * .115) / .014; b = np.where(e < 1, np.minimum(b, .15 + .25 * e), b)
    return Image.fromarray((np.clip(b, 0, 1) * 255).astype('u1')).convert('RGB').filter(ImageFilter.GaussianBlur(1.0))
@etiqueta
def punto_trenza(): return _punto(True)
@etiqueta
def punto_liso(): return _punto(False)

def _pinzon(d, x, y, e, c):
    """Pajarito de tres trazos (marca de la aerolinea): cuerpo en gota, ala levantada y cola en punta. x, y = centro; e = tamano."""
    P = lambda L: [(x + a * e, y + b * e) for a, b in L]; g = lambda a, b, r, t0, t1, n=24: [(a + r * math.cos(math.radians(t)), b + r * math.sin(math.radians(t))) for t in np.linspace(t0, t1, n)]
    d.polygon(P([(.62, -.10), (.44, -.20)] + g(.30, -.10, .17, -60, -180) + [(-.10, -.06), (-.62, .30), (-.40, .30)] + g(.02, .02, .30, 120, 20) + [(.44, .0)]), fill=c); d.polygon(P([(.02, .02), (-.10, -.34), (-.44, -.62), (-.34, -.20), (-.20, .06)]), fill=c)
@etiqueta
def pajaro_aleta(): im = Image.new('RGBA', (900, 900), (255, 255, 255, 0)); _pinzon(ImageDraw.Draw(im), 450, 470, 640, (255, 255, 255, 255)); return im.resize((450, 450), Image.LANCZOS)
@etiqueta
def fuselaje():
    """Pintura del avion: u = cola a nariz, v = vuelta desde la panza. La mitad de abajo es el lado que se ve; la otra va espejada."""
    W, H = 4096, 1024; im = Image.new('RGB', (W, H), (250, 252, 255)); d = ImageDraw.Draw(im); az, os_ = hexc('#1558d6'), hexc('#0a2f86'); X = lambda x: (x + 2.6) / 5.2 * W; y = lambda t: H * (.5 + .5 * t)   # t: 0 lomo, 1 panza
    f = lambda x, k: .30 + .62 * np.clip((x + 1.9) / 3.4, 0, 1) ** .55 + k
    d.polygon([(0, y(0)), (X(-1.45), y(0))] + [(X(q), y(min(1, .0 + 1.02 * np.clip((q + 1.45) / 3.0, 0, 1) ** .42))) for q in np.linspace(-1.45, 1.5, 60)] + [(X(1.5), H), (0, H)], fill=az); d.line([(X(q), y(min(1, -.035 + 1.02 * np.clip((q + 1.40) / 3.05, 0, 1) ** .42))) for q in np.linspace(-1.38, 1.5, 80)], fill=hexc('#7fc4ff'), width=16)
    for i in range(46):
        q = -1.62 + i * .0735
        if q < 1.92 and not (.98 < q < 1.10 or -1.36 < q < -1.27): x0 = X(q); c = hexc('#0c1420'); d.rounded_rectangle([x0 - 10, y(.42) - 17, x0 + 10, y(.42) + 17], 8, fill=hexc('#c8d2e0')); d.rounded_rectangle([x0 - 7, y(.42) - 14, x0 + 7, y(.42) + 14], 6, fill=c)
    for q in (1.04, 2.02, -1.31): d.rounded_rectangle([X(q) - 26, y(.30), X(q) + 26, y(.62)], 12, outline=hexc('#a9b4c4'), width=4)
    t = tinta('BLUEFINCH', 'mont9', 300, .04); t = t.resize((round(t.width * 92 / t.height), 92), Image.LANCZOS); im.paste(Image.new('RGB', t.size, os_), (round(X(1.92) - t.width - 90), round(y(.245) - 46)), t)
    n = [(X(2.22), y(.22)), (X(2.40), y(.30)), (X(2.44), y(.46)), (X(2.33), y(.46)), (X(2.20), y(.44)), (X(2.13), y(.40))]; d.polygon(n, fill=hexc('#0a0e16')); [d.line([(X(q), y(.2)), (X(q + .03), y(.5))], fill=(250, 252, 255), width=7) for q in (2.24, 2.33)]
    b = im.crop((0, H // 2, W, H)); im.paste(b.transpose(Image.FLIP_TOP_BOTTOM), (0, 0)); return im.transpose(Image.FLIP_TOP_BOTTOM)

@etiqueta
def pagina_libro():
    """Doble pagina con renglones y un grabadito de un barco y otro de una ballena."""
    W, H = 2000, 1400; im = Image.new('RGB', (W, H), hexc('#fff6e2')); d = ImageDraw.Draw(im); rg = np.random.default_rng(3); t = hexc('#4a3a30')
    for x0 in (110, 1110):
        for i in range(24):
            y = 130 + i * 48; arriba = x0 == 110 and i < 11 or x0 > 1000 and i > 13
            if not arriba: d.line([x0, y, x0 + (780 if (i + 1) % 6 else 420 + 200 * rg.random()), y], fill=t, width=11)
    d.rectangle([110, 110, 890, 620], fill=hexc('#2a9ac0')); d.ellipse([600, 150, 760, 310], fill=hexc('#ffcf3a')); d.polygon([(280, 470), (720, 470), (650, 570), (350, 570)], fill=hexc('#e02a3a')); d.polygon([(500, 170), (500, 450), (690, 450)], fill=hexc('#fff6e2')); d.polygon([(480, 210), (480, 450), (340, 450)], fill=hexc('#ffe0b0')); d.rectangle([110, 560, 890, 620], fill=hexc('#145a7a'))
    d.rectangle([1110, 780, 1890, 1270], fill=hexc('#ffb03a')); d.pieslice([1240, 880, 1680, 1320], 180, 360, fill=hexc('#1f4a7a')); d.polygon([(1650, 1090), (1800, 950), (1840, 1040), (1790, 1090)], fill=hexc('#1f4a7a')); d.ellipse([1330, 1010, 1354, 1034], fill=hexc('#fff6e2')); d.rectangle([1110, 1100, 1890, 1270], fill=hexc('#145a7a')); return im

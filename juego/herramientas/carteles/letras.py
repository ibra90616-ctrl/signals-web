#!/usr/bin/env python3
"""Letreros de negocios e iconos de neon como campos de distancia (gris de 8 bits: 128 = borde, mas claro adentro, +-10 pixeles).
Uso: letras.py [idioma ...] [iconos]     sin argumentos hace todo.
Salida en datos/texturas/carteles: letras_<idioma>.png (512 x 1024, 2 columnas x 16 filas de 256 x 64), iconos_neon.png (512 x 512, 4 x 4 de 128).
Los datos de cada letrero (texto, ancho, rubro, icono, colores) quedan en TMP/letras.json; anuncios.py los junta en carteles.json."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
from nombres import COLORES, ICONO, NOMBRES

CW, CH, MARGEN, ESC = 256, 64, 6, 8   # celda, margen y sobremuestreo

def finos(m, r=.7):
    """Que parte de la tinta es mas fina que 2r pixeles finales (los hilos de las letras didonas)."""
    from scipy.ndimage import distance_transform_edt as edt
    g = np.pad(np.asarray(m) > 127, ESC * 2); e = edt(g) > r * ESC; return 1 - ((edt(~e) <= r * ESC) & g).sum() / g.sum() if e.any() else 1.0
def rejilla(txt, k, tam, idioma, aire):
    """Chino, japones y coreano: cada letra en su casillero, todos iguales, asi el juego puede partir el ancho en partes iguales y escribirlas de arriba abajo. aire: lo que tiene que quedar libre a cada lado del casillero.
    Devuelve la mascara (ancho: casilleros enteros) y lo que hay que hacer entrar en el ancho util para que la tinta respete el margen de los dos lados."""
    f = fuente(k, tam); ex = IDIOMA_RAQM[idioma]; A = [f.getlength(c, **ex) for c in txt]; B = [f.getbbox(c, **ex) for c in txt]; a = max(max(A), *(2 * (max(q / 2 - b[0], b[2] - q / 2) + aire) for q, b in zip(A, B))); w = round(a * len(txt)); im = Image.new('L', (w + 2 * tam, 3 * tam), 0); d = ImageDraw.Draw(im)
    for i, c in enumerate(txt): d.text((tam + i * a + (a - A[i]) / 2, tam), c, font=f, fill=255, **ex)
    b = im.getbbox(); return im.crop((tam, b[1], tam + w, b[3])), max(w - 2 * min(b[0] - tam, tam + w - b[2]), w * (CW - 2 * MARGEN) / (CW - 6))   # nunca mas ancho que la celda
def letrero(txt, k, variante, idioma):
    """Celda de 256 x 64 y ancho del texto: la letra ocupa todo el alto util, o todo el ancho si es muy larga; nunca se deforma."""
    W, H = (CW - 2 * MARGEN) * ESC, (CH - 2 * MARGEN) * ESC; eng = {'g': .9}.get(variante, 0.0) * ESC; cas = idioma in ('ja', 'zh', 'ko')
    dib = lambda t: rejilla(txt, k, t, idioma, eng + ESC * .5) if cas else (lambda m: (m, m.width))(tinta(txt, k, t, idioma=idioma))
    t = 400; m, u = dib(t); hilo = finos(tinta(txt, k, int(t * min(W / u, H / m.height)), idioma=idioma))
    if hilo > .015: eng = max(eng, min(.42 + hilo * 5, .7) * ESC)   # si no, esos hilos desaparecen de lejos
    aw, ah = W - 2 * eng, H - 2 * eng; t = int(t * min(aw / u, ah / m.height)); m, u = dib(t)
    while u > aw or m.height > ah: t -= 1; m, u = dib(t)
    G = Image.new('L', (CW * ESC, CH * ESC), 0); G.paste(m, ((CW * ESC - m.width) // 2, (CH * ESC - m.height) // 2)); G = G.point(lambda v: 255 if v > 127 else 0)
    if variante == 'r': G = redondear(G, ESC * .85 * m.height / H)
    return campo(np.asarray(G) > 127, ESC, engorde=eng / ESC), (m.width + (0 if cas else 2 * eng)) / ESC, (m.height + 2 * eng) / ESC

def plancha(idioma):
    P = np.zeros((16 * CH, 2 * CW), 'u1'); D = []; veces = {}
    for i, n in enumerate(NOMBRES[idioma]):
        txt, rubro, k = n[:3]; c, w, h = letrero(txt, k, n[3] if len(n) > 3 else None, idioma); f, col = divmod(i, 2); P[f * CH:(f + 1) * CH, col * CW:(col + 1) * CW] = c
        v = veces.get(rubro, 0) + sum(map(ord, idioma)); veces[rubro] = veces.get(rubro, 0) + 1; cs = COLORES[rubro]; c1, c2 = cs[v % len(cs)]
        D.append({'t': txt, 'w': round(w / CW, 3), 'rubro': rubro, 'icono': ICONO.get(rubro, -1), 'c1': c1, 'c2': c2}); D[-1]['_h'] = round(h, 1)
    Image.fromarray(P).save(f'{SALIDA}/letras_{idioma}.png', optimize=True); return D

# ---------------------------------------------------------------- iconos
class Lienzo:
    """Mascara de 128 x 128 dibujada a 8 veces el tamano, en coordenadas 0..128 (y hacia abajo)."""
    E = 8
    def __init__(s): s.im = Image.new('L', (128 * s.E, 128 * s.E), 0); s.d = ImageDraw.Draw(s.im)
    def _p(s, P): return [(x * s.E, y * s.E) for x, y in P]
    def poli(s, P, v=255): s.d.polygon(s._p(P), fill=v); return s
    def circ(s, x, y, r, v=255, ry=None): ry = ry or r; s.d.ellipse([(x - r) * s.E, (y - ry) * s.E, (x + r) * s.E, (y + ry) * s.E], fill=v); return s
    def rect(s, x0, y0, x1, y1, r=0, v=255): s.d.rounded_rectangle([x0 * s.E, y0 * s.E, x1 * s.E, y1 * s.E], radius=r * s.E, fill=v); return s
    def linea(s, P, a, v=255):
        P = [p for i, p in enumerate(P) if i == 0 or p != P[i - 1]]
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            n = math.hypot(x1 - x0, y1 - y0) or 1; ox, oy = -(y1 - y0) / n * a / 2, (x1 - x0) / n * a / 2; s.poli([(x0 + ox, y0 + oy), (x1 + ox, y1 + oy), (x1 - ox, y1 - oy), (x0 - ox, y0 - oy)], v)
        for x, y in P: s.circ(x, y, a / 2, v)
        return s
    def anillo(s, x, y, r, a, v=255): return s.linea(arco(x, y, r, 0, 360), a, v)
    def girar(s, g): s.im = s.im.rotate(g, Image.BICUBIC); s.d = ImageDraw.Draw(s.im); return s
def arco(x, y, r, a0, a1, ry=None, n=48): ry = ry or r; return [(x + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), y + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
def bez(*p, n=28):
    """Curva de Bezier de grado 2 o 3."""
    R = []
    for i in range(n + 1):
        t = i / n; q = list(p)
        while len(q) > 1: q = [((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1]) for a, b in zip(q, q[1:])]
        R.append(q[0])
    return R

def ic_cruz():
    l = Lienzo(); f = lambda m, v: l.rect(44 + m, 14 + m, 84 - m, 114 - m, 5 - m * .3, v).rect(14 + m, 44 + m, 114 - m, 84 - m, 5 - m * .3, v); f(0, 255); f(8, 0); f(14, 255); return l
def ic_cafe():
    l = Lienzo(); l.poli(bez((22, 50), (24, 88), (46, 96), n=20) + bez((74, 96), (96, 88), (98, 50), n=20)); l.anillo(98, 66, 13, 7.5); l.poli(bez((22, 50), (24, 88), (46, 96), n=20) + bez((74, 96), (92, 88), (94, 50), n=20))
    l.rect(14, 102, 106, 111, 4.5); l.linea([(33, 60)] + bez((33, 60), (36, 78), (46, 86)), 5, 0)
    for x in (42, 60, 78): l.linea(bez((x, 42), (x - 9, 34), (x + 9, 24), (x, 14)), 6.5)
    return l
def ic_pizza():
    l = Lienzo(); l.poli([(64, 118)] + bez((20, 34), (64, 14), (108, 34))[::1]); l.linea(bez((18, 32), (64, 8), (110, 32)), 16); l.linea(bez((25, 45), (64, 25), (103, 45)), 4.5, 0)
    for x, y, r in ((50, 53, 8.5), (77, 57, 8.5), (62, 81, 7.5)): l.circ(x, y, r + 1, 0); l.circ(x, y, r - 4)
    for x, y0, y1 in ((38, 62, 79), (90, 60, 74)): l.linea([(x, y0), (x, y1)], 8)
    return l
def ic_burger():
    l = Lienzo(); l.poli(bez((16, 54), (18, 18), (64, 18), n=30) + bez((64, 18), (110, 18), (112, 54), n=30)); l.rect(16, 48, 112, 55, 3)
    for x, y, g in ((42, 36, 20), (60, 28, -10), (80, 33, 25), (94, 43, -15), (62, 42, 10)): a = math.radians(g); l.linea([(x - 2.6 * math.cos(a), y - 2.6 * math.sin(a)), (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a))], 4.6, 0)
    l.linea([(14 + i * 100 / 60, 65 + 3.6 * math.sin(i / 60 * math.tau * 4)) for i in range(61)], 7); l.rect(14, 74, 114, 88, 7); l.poli([(16, 94), (112, 94)] + bez((112, 94), (112, 111), (96, 111)) + bez((32, 111), (16, 111), (16, 94))); return l
def ic_helado():
    l = Lienzo(); T = [(39, 65), (89, 65), (65.5, 118), (62.5, 118)]; l.poli(T)
    for k in range(-3, 4):
        for a in (-1, 1): l.linea([(64 + k * 15 - a * 20, 60), (64 + k * 15 + a * 20, 120)], 3.8, 0)
    c = Lienzo(); c.poli(T); l.im = ImageChops.darker(l.im, c.im); l.d = ImageDraw.Draw(l.im); l.linea(T + T[:1], 5); l.circ(64, 36, 25); l.linea(bez((38, 47), (50, 58), (64, 47)) + bez((64, 47), (78, 58), (90, 47)), 12); l.linea(bez((47, 34), (49, 22), (61, 18)), 5, 0); return l
def ic_copa():
    l = Lienzo(); l.linea([(66, 60), (88, 10), (102, 10)], 6.5); l.circ(50, 40, 19); l.circ(76, 44, 15); l.linea(bez((40, 38), (42, 29), (50, 28)), 4.5, 0); l.poli([(22, 54), (106, 54)] + bez((106, 54), (102, 88), (64, 90)) + bez((64, 90), (26, 88), (22, 54))); l.linea([(20, 51.5), (108, 51.5)], 4, 0)
    l.linea(bez((34, 62), (38, 76), (54, 81)), 5, 0); l.rect(60, 88, 68, 112, 2); l.rect(40, 109, 88, 117, 4); return l
def ic_tijera():
    l = Lienzo()
    for s in (-1, 1): X = lambda x: 64 + s * (x - 64); l.linea([(X(48), 84), (X(80), 18)], 1); l.poli([(X(47), 86), (X(57), 91), (X(88), 22), (X(84), 10), (X(79), 14)]); l.anillo(X(43), 101, 13, 8)
    l.circ(64, 60.5, 4, 0); return l
def ic_zapato():
    l = Lienzo(); l.poli([(14, 36)] + bez((14, 36), (24, 42), (36, 37)) + [(46, 30)] + bez((46, 30), (62, 62), (92, 66)) + bez((92, 66), (116, 70), (116, 86)) + [(14, 86)]); l.rect(12, 91, 118, 102, 5)
    for x, y in ((52, 47), (61, 57), (72, 64)): l.linea([(x + 6, y - 9), (x - 6, y + 5)], 4.4, 0)
    l.linea(bez((92, 66), (90, 76), (94, 88)), 4.4, 0); l.linea(bez((14, 60), (30, 62), (34, 88)), 4.4, 0); return l
def ic_llave():
    l = Lienzo(); l.rect(56, 36, 72, 96, 0); l.circ(64, 28, 21); l.poli([(55, 0), (73, 0), (73, 28), (64, 34), (55, 28)], 0); l.circ(64, 100, 17); l.poli([(64 + 8.5 * math.cos(math.radians(60 * k + 30)), 100 + 8.5 * math.sin(math.radians(60 * k + 30))) for k in range(6)], 0); l.rect(62, 50, 66, 78, 2, 0); return l.girar(-42)
def ic_libro():
    l = Lienzo()
    for s in (-1, 1):
        X = lambda x: 64 + s * x; l.poli([(X(3), 36)] + bez((X(3), 36), (X(18), 23), (X(44), 28)) + [(X(44), 90)] + bez((X(44), 90), (X(18), 86), (X(3), 98)))
        for y in (44, 57, 70): l.linea(bez((X(12), y + 1), (X(22), y - 6), (X(35), y - 5)), 4.6, 0)
    l.linea(bez((13, 38), (13, 101), (13, 101)) + bez((13, 101), (50, 94), (64, 107)) + bez((64, 107), (78, 94), (115, 101)) + [(115, 38)], 5.5); return l
def ic_anteojos():
    l = Lienzo()
    for x in (36, 92): l.anillo(x, 70, 20, 8); l.linea(arco(x, 70, 10, 190, 260), 4.6)
    l.linea(bez((55, 64), (64, 54), (73, 64)), 7); l.linea([(16, 64), (9, 58)] + bez((9, 58), (12, 40), (28, 36)), 7); l.linea([(112, 64), (119, 58)] + bez((119, 58), (116, 40), (100, 36)), 7); return l
def ic_cama():
    l = Lienzo(); l.rect(10, 26, 19, 106, 4); l.rect(109, 62, 118, 106, 4); l.rect(10, 80, 118, 92, 2); l.rect(24, 56, 50, 75, 8); l.poli([(56, 75), (56, 62)] + bez((56, 62), (58, 50), (72, 50)) + bez((96, 50), (113, 52), (113, 70)) + [(113, 75)])
    P = [(64, 20), (78, 20), (64, 36), (78, 36)]; l.linea(P, 5.5); P = [(88, 10), (98, 10), (88, 22), (98, 22)]; l.linea(P, 4.6); return l
def ic_flor():
    l = Lienzo()
    for k in range(6): a = math.radians(60 * k - 90); l.circ(64 + 20 * math.cos(a), 42 + 20 * math.sin(a), 13.5)
    l.circ(64, 42, 13.5, 0); l.circ(64, 42, 8.5); l.linea(bez((64, 74), (62, 96), (66, 120)), 7); l.poli(bez((64, 108), (70, 84), (100, 82)) + bez((100, 82), (96, 108), (64, 108))); l.poli(bez((63, 116), (52, 96), (28, 98)) + bez((28, 98), (34, 118), (63, 116))); return l
def ic_pez():
    l = Lienzo(); l.poli(bez((10, 66), (34, 30), (68, 32), (92, 60)) + bez((92, 72), (68, 100), (34, 100), (10, 66))); l.poli([(84, 66)] + bez((84, 66), (104, 58), (118, 36)) + bez((118, 36), (110, 66), (118, 94)) + bez((118, 94), (104, 74), (84, 66))); l.poli(bez((44, 40), (58, 18), (78, 22)) + [(76, 44)])
    l.circ(33, 60, 5, 0); l.linea(bez((48, 44), (58, 66), (48, 88)), 4.8, 0)
    for x, y in ((66, 54), (66, 76), (80, 65)): l.linea(arco(x - 7, y, 7, -55, 55), 4.2, 0)
    return l
def ic_estrella():
    l = Lienzo(); E = lambda R, r: [(64 + (R if k % 2 == 0 else r) * math.sin(math.pi * k / 5), 68 - (R if k % 2 == 0 else r) * math.cos(math.pi * k / 5)) for k in range(10)]; l.linea(E(50, 21) + E(50, 21)[:1], 7); l.poli(E(50, 21)); l.poli(E(36, 14.5), 0); l.poli(E(24, 9.5)); return l
def ic_flecha():
    l = Lienzo(); P = arco(30, 74, 58, -98, 22, ry=56, n=60); q = len(P) - 1   # arranca fino y termina en punta, como las flechas de los carteles viejos
    for i, (x, y) in enumerate(P): l.circ(x, y, 5 + 7 * (i / q) ** .8)
    x, y = P[-1]; dx, dy = -.36, .93; nx, ny = dy, -dx; l.poli([(x + dx * 26, y + dy * 26), (x + nx * 27 - dx * 8, y + ny * 27 - dy * 8), (x - nx * 27 - dx * 8, y - ny * 27 - dy * 8)]); return l
ICONOS = [ic_cruz, ic_cafe, ic_pizza, ic_burger, ic_helado, ic_copa, ic_tijera, ic_zapato, ic_llave, ic_libro, ic_anteojos, ic_cama, ic_flor, ic_pez, ic_estrella, ic_flecha]
def iconos():
    P = np.zeros((512, 512), 'u1')
    for i, f in enumerate(ICONOS): l = f(); m = redondear(l.im, 6); P[i // 4 * 128:i // 4 * 128 + 128, i % 4 * 128:i % 4 * 128 + 128] = campo(np.asarray(m) > 127, l.E)
    Image.fromarray(P).save(f'{SALIDA}/iconos_neon.png', optimize=True)

if __name__ == '__main__':
    os.makedirs(SALIDA, exist_ok=True); os.makedirs(TMP, exist_ok=True); q = sys.argv[1:] or list(NOMBRES) + ['iconos']; F = TMP + '/letras.json'; J = json.load(open(F, encoding='utf8')) if os.path.exists(F) else {}
    for i in q:
        if i == 'iconos': iconos(); print('iconos_neon.png'); continue
        J[i] = plancha(i); chicos = [(d['t'], d['_h']) for d in J[i] if d['_h'] < 34]; print(f'letras_{i}.png', os.path.getsize(f'{SALIDA}/letras_{i}.png') // 1024, 'KB', 'bajos:' if chicos else '', *(f'{t} {h}' for t, h in chicos)); json.dump(J, open(F, 'w', encoding='utf8'), ensure_ascii=False)
    print('tipografias:', ', '.join(sorted(USADAS)))

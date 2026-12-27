"""Lienzo de un anuncio: capas de imagen, luz y letras. Todo se mide en pixeles de la celda final y se dibuja al doble (E) para que las letras queden finas."""
import math, random
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from comun import *

def color(c): return lineal(c) if isinstance(c, str) else tuple(int(v) for v in c[:3])
def mezcla(a, b, t): a, b = color(a), color(b); return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def cubrir(im, w, h, fx=.5, fy=.5, zoom=1.0):
    """Recorta y escala para llenar w x h. fx, fy: que punto de la imagen queda al centro (0..1)."""
    e = max(w / im.width, h / im.height) * zoom; cw, ch = w / e, h / e; x = min(max(fx * im.width - cw / 2, 0), im.width - cw); y = min(max(fy * im.height - ch / 2, 0), im.height - ch); return im.resize((round(w), round(h)), Image.LANCZOS, box=(x, y, x + cw, y + ch))

class Lamina:
    E = 2
    def __init__(s, w, h, c='#000000'): s.w, s.h = w, h; s.W, s.H = w * s.E, h * s.E; s.im = Image.new('RGB', (s.W, s.H), color(c)); s.azar = random.Random(7)
    # ---- fondos y luz
    def _t(s): y, x = np.mgrid[0:s.H, 0:s.W].astype('f4'); return (x + .5) / s.E, (y + .5) / s.E
    def _poner(s, a): s.im = Image.fromarray(np.clip(a, 0, 255).astype('u1')); return s
    def _tramas(s, t, P):
        """Interpola colores: P = [(t, color), ...]"""
        P = [(a, np.array(color(c), 'f4')) for a, c in P]; r = np.zeros(t.shape + (3,), 'f4'); r[:] = P[0][1]
        for (a, ca), (b, cb) in zip(P, P[1:]): k = np.clip((t - a) / max(b - a, 1e-6), 0, 1)[..., None]; r = np.where((t >= a)[..., None], ca + (cb - ca) * k, r)
        return r + (np.random.default_rng(3).random(t.shape)[..., None] - .5) * 1.6   # un poco de ruido para que no se vean escalones
    def degrade(s, *P, ang=90):
        x, y = s._t(); c, n = math.cos(math.radians(ang)), math.sin(math.radians(ang)); q = [px * c + py * n for px in (0, s.w) for py in (0, s.h)]; P = [(i / (len(P) - 1), p) if not isinstance(p, tuple) or len(p) == 3 else p for i, p in enumerate(P)]; return s._poner(s._tramas((x * c + y * n - min(q)) / (max(q) - min(q)), P))
    def radial(s, x0, y0, r, *P, ry=None): x, y = s._t(); P = [(i / (len(P) - 1), p) if not isinstance(p, tuple) or len(p) == 3 else p for i, p in enumerate(P)]; return s._poner(s._tramas(np.hypot(x - x0, (y - y0) * (r / (ry or r))) / r, P))
    def luz(s, x0, y0, r, c, k=1.0, ry=None, p=2.0): x, y = s._t(); g = np.exp(-(np.hypot(x - x0, (y - y0) * (r / (ry or r))) / r) ** p)[..., None] * k; a = np.asarray(s.im, 'f4'); q = np.array(color(c), 'f4'); return s._poner(255 - (255 - a) * (1 - np.clip(g * q / 255, 0, 1)))
    def velo(s, c, k0, k1, y0=0, y1=None, x0=None, x1=None):
        """Tapa de a poco con un color, de y0 (opacidad k0) a y1 (k1), o de x0 a x1: para que se lean las letras."""
        x, y = s._t(); t = np.clip((y - y0) / ((y1 if y1 is not None else s.h) - y0), 0, 1) if x0 is None else np.clip((x - x0) / (x1 - x0), 0, 1); t = t * t * (3 - 2 * t); a = np.asarray(s.im, 'f4'); k = (k0 + (k1 - k0) * t)[..., None]; return s._poner(a * (1 - k) + np.array(color(c), 'f4') * k)
    def vineta(s, k=.35, c='#000000'): x, y = s._t(); d = np.hypot((x / s.w - .5) * 1.25, (y / s.h - .5) * 1.25); t = np.clip((d - .35) / .55, 0, 1) ** 2 * k; a = np.asarray(s.im, 'f4'); return s._poner(a * (1 - t[..., None]) + np.array(color(c), 'f4') * t[..., None])
    def rayos(s, x0, y0, n, c, k=.2, giro=0, r=None): x, y = s._t(); a = np.arctan2(y - y0, x - x0) + giro; m = np.clip(np.sin(a * n) * 30 / n * 3 + .5, 0, 1) * k; m = m * (np.clip(1 - np.hypot(x - x0, y - y0) / r, 0, 1) if r else 1); b = np.asarray(s.im, 'f4'); return s._poner(b * (1 - m[..., None]) + np.array(color(c), 'f4') * m[..., None])
    def bloom(s, umbral=190, r=10, k=.6): a = np.asarray(s.im, 'f4'); b = np.clip(a - umbral, 0, 255) * (255 / (255 - umbral)); g = np.asarray(Image.fromarray(b.astype('u1')).filter(ImageFilter.GaussianBlur(r * s.E)), 'f4'); return s._poner(255 - (255 - a) * (1 - np.clip(g * k / 255, 0, 1)))
    def grano(s, k=4): a = np.asarray(s.im, 'f4'); return s._poner(a + np.random.default_rng(5).normal(0, k, a.shape[:2])[..., None])
    def curva(s, contraste=1.0, satura=1.0, brillo=1.0): a = np.asarray(s.im, 'f4') / 255; g = (a * [.3, .59, .11]).sum(-1, keepdims=True); a = g + (a - g) * satura; a = .5 + (a - .5) * contraste; return s._poner(a * brillo * 255)
    # ---- imagenes
    def foto(s, im, fx=.5, fy=.5, zoom=1.0): s.im = cubrir(im.convert('RGB'), s.W, s.H, fx, fy, zoom); return s
    def pegar(s, im, x, y, ancho=None, alto=None, ancla='cm', giro=0, sombra=None, opac=1.0, modo='normal'):
        """Pega un RGBA. sombra: (dx, dy, difuminado, opacidad[, color])"""
        e = (ancho * s.E / im.width) if ancho else (alto * s.E / im.height); im = im.resize((max(1, round(im.width * e)), max(1, round(im.height * e))), Image.LANCZOS)
        if giro: im = im.rotate(giro, Image.BICUBIC, expand=True)
        px = x * s.E - {'l': 0, 'c': im.width / 2, 'r': im.width}[ancla[0]]; py = y * s.E - {'t': 0, 'm': im.height / 2, 'b': im.height}[ancla[1]]; A = im.getchannel('A')
        if opac < 1: A = A.point(lambda v: int(v * opac))
        if sombra: s._sombra(A, px, py, *sombra)
        c = Image.new('RGB', (s.W, s.H)); c.paste(im.convert('RGB'), (round(px), round(py))); m = Image.new('L', (s.W, s.H), 0); m.paste(A, (round(px), round(py)))
        if modo == 'sumar': a = np.asarray(s.im, 'f4'); b = np.asarray(c, 'f4') * (np.asarray(m, 'f4') / 255)[..., None]; return s._poner(255 - (255 - a) * (1 - b / 255))
        s.im.paste(c, (0, 0), m); return s
    def _sombra(s, A, px, py, dx, dy, r, k, c='#000000'):
        m = Image.new('L', (s.W, s.H), 0); m.paste(A, (round(px + dx * s.E), round(py + dy * s.E))); m = m.filter(ImageFilter.GaussianBlur(r * s.E)).point(lambda v: int(min(255, v * k))); s.im.paste(Image.new('RGB', (s.W, s.H), color(c)), (0, 0), m)
    # ---- formas
    def forma(s, f, c, k=1.0, r=0):
        """f(draw, E) dibuja en blanco sobre negro; se pinta con el color c."""
        m = Image.new('L', (s.W * 2, s.H * 2), 0); f(ImageDraw.Draw(m), s.E * 2); m = m.resize((s.W, s.H), Image.BOX)
        if r: m = m.filter(ImageFilter.GaussianBlur(r * s.E))
        if k < 1: m = m.point(lambda v: int(v * k))
        s.im.paste(Image.new('RGB', (s.W, s.H), color(c)), (0, 0), m); return s
    def disco(s, x, y, r, c, k=1.0, borde=0, difuso=0): return s.forma(lambda d, e: d.ellipse([(x - r) * e, (y - r) * e, (x + r) * e, (y + r) * e], fill=0 if borde else 255, outline=255 if borde else None, width=round(borde * e)), c, k, difuso)
    def barra(s, x0, y0, x1, y1, c, r=0, k=1.0, borde=0): return s.forma(lambda d, e: d.rounded_rectangle([x0 * e, y0 * e, x1 * e, y1 * e], radius=r * e, fill=0 if borde else 255, outline=255 if borde else None, width=round(borde * e)), c, k)
    def poli(s, P, c, k=1.0): return s.forma(lambda d, e: d.polygon([(x * e, y * e) for x, y in P], fill=255), c, k)
    def linea(s, P, a, c, k=1.0): return s.forma(lambda d, e: (d.line([(x * e, y * e) for x, y in P], fill=255, width=max(1, round(a * e)), joint='curve'), [d.ellipse([(x - a / 2) * e, (y - a / 2) * e, (x + a / 2) * e, (y + a / 2) * e], fill=255) for x, y in (P[0], P[-1])]), c, k)
    # ---- letras
    def mascara(s, txt, k, ancho=None, alto=None, sep=0.0, idioma=None):
        esc = lambda m: min(([ancho * s.E / m.width] if ancho else []) + ([alto * s.E / m.height] if alto else []))
        m = tinta(txt, k, 240, sep, idioma); m = tinta(txt, k, min(max(6, round(240 * esc(m) * 2)), 1600), sep, idioma); e = esc(m); return m.resize((max(1, round(m.width * e)), max(1, round(m.height * e))), Image.LANCZOS)
    def texto(s, txt, k, x, y, ancho=None, alto=None, c='#ffffff', ancla='cm', sep=0.0, idioma=None, giro=0, sombra=None, borde=None, brillo=None, relleno=None, opac=1.0):
        """Escribe ajustando la tinta a 'ancho' y/o 'alto'. borde: (grosor, color); brillo: (radio, color, fuerza); relleno: colores de un degrade vertical. Devuelve la caja (x0, y0, x1, y1)."""
        m = s.mascara(txt, k, ancho, alto, sep, idioma); return s.estampar(m, x, y, c, ancla, giro, sombra, borde, brillo, relleno, opac)
    def estampar(s, m, x, y, c='#ffffff', ancla='cm', giro=0, sombra=None, borde=None, brillo=None, relleno=None, opac=1.0):
        w0, h0 = m.size; pad = round((borde[0] if borde else 0) * s.E + 4)
        if pad: q = Image.new('L', (w0 + 2 * pad, h0 + 2 * pad), 0); q.paste(m, (pad, pad)); m = q
        R = None
        if relleno: R = Image.fromarray(np.clip(s._tramas(np.clip((np.mgrid[0:m.height, 0:m.width][0].astype('f4') - pad) / h0, 0, 1), [(i / (len(relleno) - 1), v) for i, v in enumerate(relleno)]), 0, 255).astype('u1'))
        if giro: m = m.rotate(giro, Image.BICUBIC, expand=True); R = R.rotate(giro, Image.BICUBIC, expand=True) if R else None
        px = x * s.E - {'l': pad if not giro else 0, 'c': m.width / 2, 'r': m.width - (pad if not giro else 0)}[ancla[0]]; py = y * s.E - {'t': pad if not giro else 0, 'm': m.height / 2, 'b': m.height - (pad if not giro else 0)}[ancla[1]]; px, py = round(px), round(py)
        B = m
        if borde:
            from scipy.ndimage import distance_transform_edt as edt
            B = Image.fromarray(np.clip((borde[0] * s.E - edt(np.asarray(m) < 128) + 1) * 255, 0, 255).astype('u1')); B = ImageChops.lighter(B, m)
        if brillo: r, cb, f = brillo; g = Image.new('L', (s.W, s.H), 0); g.paste(B, (px, py)); a = np.asarray(s.im, 'f4'); q = sum(np.asarray(g.filter(ImageFilter.GaussianBlur(r * s.E * j)), 'f4') * w for j, w in ((.35, .9), (1, .8), (2.4, .7))) / 255 * f; s._poner(255 - (255 - a) * (1 - np.clip(q[..., None] * np.array(color(cb), 'f4') / 255, 0, 1)))
        if sombra: s._sombra(B, px, py, *sombra)
        if borde: s.im.paste(Image.new('RGB', B.size, color(borde[1])), (px, py), B)
        if opac < 1: m = m.point(lambda v: int(v * opac))
        s.im.paste(R if R else Image.new('RGB', m.size, color(c)), (px, py), m); return px / s.E, py / s.E, (px + m.width) / s.E, (py + m.height) / s.E
    def pila(s, L, k, x, y, ancho, c='#ffffff', aire=.16, ancla='c', maximo=None, **o):
        """Varios renglones, cada uno al mismo ancho (como un afiche). y = tope. k y c pueden ser listas. Devuelve la y de abajo."""
        for i, t in enumerate(L): ki = k[i] if isinstance(k, (list, tuple)) else k; ci = c[i] if isinstance(c, list) else c; m = s.mascara(t, ki, ancho, maximo, o.get('sep', 0), o.get('idioma')); s.estampar(m, x, y, ci, ancla + 't', **{q: v for q, v in o.items() if q not in ('sep', 'idioma')}); y += m.height / s.E * (1 + aire)
        return y
    def renglones(s, L, k, x, y, alto, c='#ffffff', salto=1.35, ancla='l', **o):
        """Varios renglones del mismo cuerpo. alto = altura de una mayuscula; y = base del primero."""
        cap = tinta('H', k, 300).height; t = alto * s.E * 2 / cap * 300
        for i, txt in enumerate(L):
            f = fuente(k, round(t)); b = f.getbbox(txt, anchor='ls'); m = tinta(txt, k, round(t), o.get('sep', 0), o.get('idioma')).resize; g = tinta(txt, k, round(t), o.get('sep', 0), o.get('idioma')); g = g.resize((max(1, g.width // 2), max(1, g.height // 2)), Image.LANCZOS); s.estampar(g, x, y + i * alto * salto + b[3] / 2 / s.E, c, ancla + 'b', **{q: v for q, v in o.items() if q not in ('sep', 'idioma')})
        return y + (len(L) - 1) * alto * salto
    def columna(s, txt, k, x, y, cuerpo, c='#ffffff', idioma='ja', paso=1.08, **o):
        """Texto japones o chino de arriba hacia abajo. x = eje de la columna, y = tope, cuerpo = lado del casillero. Devuelve la y de abajo."""
        t = round(cuerpo * s.E * 2); f = fuente(k, t); M = Image.new('L', (t * 2, round(t * paso * len(txt) + t)), 0); ex = IDIOMA_RAQM.get(idioma, {})
        for i, q in enumerate(txt):
            g = Image.new('L', (t * 2, t * 2), 0); ImageDraw.Draw(g).text((t * .5, t * 1.5 - t * .12), q, font=f, fill=255, anchor='ls', **ex)
            if q in 'ー〜…—': g = g.rotate(-90, Image.BICUBIC).transpose(Image.FLIP_LEFT_RIGHT) if q == '〜' else g.rotate(-90, Image.BICUBIC)
            dx, dy = (.58, -.60) if q in '、。，．' else (.10, -.08) if q in 'ぁぃぅぇぉっゃゅょァィゥェォッャュョ' else (0, 0); b = Image.new('L', M.size, 0); b.paste(g, (round(dx * t), round(i * paso * t - t * .5 + dy * t))); M = ImageChops.lighter(M, b); 
        b = M.getbbox(); m = M.crop((0, b[1], M.width, b[3])); m = m.resize((m.width // 2, m.height // 2), Image.LANCZOS); s.estampar(m, x, y, c, 'ct', **o); return y + m.height / s.E
    def final(s): return s.im.resize((s.w, s.h), Image.LANCZOS)

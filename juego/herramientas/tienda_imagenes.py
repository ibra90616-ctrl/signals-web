#!/usr/bin/env python3
"""Arma todas las imagenes que pide Steam, con las medidas exactas, a partir de capturas del juego.
Uso: tienda_imagenes.py <carpeta_capturas> [salida=tienda/imagenes]      Lista y reglas: tienda/IMAGENES.md
En la carpeta de capturas (JPG o PNG, mejor de 3840 x 2160 y sin interfaz para las portadas):
  portada.*            la imagen principal: un cohete o una escena que se entienda en chiquito
  portada-vertical.*   opcional, para las capsulas altas
  portada-ancha.*      opcional, para el encabezado de la biblioteca (3840 x 1240, sin letras)
  captura-*.*          las capturas de juego de la pagina (minimo 5, de 1920 x 1080 o mas)
  encuadre.json        opcional: {"portada": [0.6, 0.4], "portada-vertical": [...], "portada-ancha": [...], "lado": "izquierda"}
                       los pares dicen donde esta lo importante (0 a 1, desde arriba a la izquierda); lado: donde va el logotipo
Sin carpeta de capturas (con --logo) hace solo los logotipos y los iconos."""
import glob, json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); LETRA = RAIZ + '/datos/fuentes/barlowc_negrita.ttf'
TITULO = {'es': ('DEL PATIO', 'A MARTE'), 'en': ('BACKYARD', 'TO MARS')}; BLANCO, NARANJA = (246, 243, 236), (240, 106, 28)
# nombre: (ancho, alto, foto, lugar del logotipo, ancho del logotipo respecto de la imagen, formato)   lugar None = sin letras
PIEZAS = {'capsula_encabezado': (920, 430, 'portada', 'lado', .50, 'png'), 'capsula_chica': (462, 174, 'portada', 'centro', .74, 'png'), 'capsula_principal': (1232, 706, 'portada', 'lado', .47, 'png'),
          'capsula_vertical': (748, 896, 'portada-vertical', 'arriba', .82, 'png'), 'biblioteca_capsula': (600, 900, 'portada-vertical', 'arriba', .84, 'png'), 'biblioteca_encabezado': (920, 430, 'portada', 'lado', .50, 'png')}
SIN_LETRAS = {'biblioteca_fondo': (3840, 1240, 'portada-ancha', 'png'), 'pagina_fondo': (1438, 810, 'portada', 'jpg')}
AVISOS = []

def planeta(d):   # Marte chiquito que hace de letra O
    y, x = np.mgrid[0:d, 0:d] / (d - 1) * 2 - 1; r = np.hypot(x, y); z = np.sqrt(np.clip(1 - r * r, 0, 1)); luz = np.clip(x * -.52 + y * -.50 + z * .69, 0, 1) ** .8; az = np.random.default_rng(7); m = np.zeros((d, d))
    for f, a in ((3, .5), (6, .3), (12, .2)): g = az.uniform(-1, 1, (f + 3, f + 3)).astype('f4'); m += a * np.asarray(Image.fromarray(g).resize((d, d), Image.BICUBIC))
    c = np.array([226, 92, 44.]) * (1 - np.clip(m, 0, 1)[..., None] * .42) + np.array([255, 176, 112.]) * np.clip(-m, 0, 1)[..., None] * .35; c = c * (.20 + .95 * luz[..., None]); polo = np.clip((-.80 - y - .10 * m) * 14, 0, 1)[..., None]; c = c * (1 - polo) + np.array([250, 240, 230.]) * (.35 + .65 * luz[..., None]) * polo
    al = np.clip((1 - r) * d / 2, 0, 1) * 255; return Image.fromarray(np.dstack([np.clip(c, 0, 255), al]).astype('u1'), 'RGBA')
def logotipo(idioma, ancho):
    """Dos renglones en Barlow Condensed, del mismo ancho, con Marte en lugar de la O. Devuelve RGBA recortado a 'ancho'."""
    A = 2400; R = []
    for k, t in enumerate(TITULO[idioma]):
        f = ImageFont.truetype(LETRA, 600); trk = 6; W = [f.getlength(c) for c in t]; total = sum(W) + trk * (len(t) - 1); cap = f.getbbox('H'); h = cap[3] - cap[1]; im = Image.new('RGBA', (int(total) + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = 20
        for c, w in zip(t, W):
            if c == 'O': D = h + 16; b = f.getbbox('O'); D = min(D, int((b[2] - b[0]) * 1.42)); extra = D - (b[2] - b[0]); n = Image.new('RGBA', (im.width + extra, im.height), (0, 0, 0, 0)); n.paste(im, (0, 0)); im = n; d = ImageDraw.Draw(im); im.alpha_composite(planeta(D), (int(x + b[0]), 20 + (h - D) // 2)); x += w + trk + extra
            else: d.text((x, 20 - cap[1]), c, font=f, fill=(BLANCO if k == 0 else NARANJA) + (255,)); x += w + trk
        im = im.crop(im.getbbox()); R.append(im.resize((A, round(im.height * A / im.width)), Image.LANCZOS))
    if R[1].height > R[0].height * 1.5: e = R[0].height * 1.5 / R[1].height; R[1] = R[1].resize((round(A * e), round(R[1].height * e)), Image.LANCZOS)
    s = round(R[0].height * .16); L = Image.new('RGBA', (A, R[0].height + s + R[1].height), (0, 0, 0, 0)); L.paste(R[0], (0, 0)); L.paste(R[1], (0, R[0].height + s)); L = L.crop(L.getbbox()); return L.resize((ancho, round(L.height * ancho / L.width)), Image.LANCZOS)

def abrir(D, n):
    for q in ([n] if n == 'portada' else [n, 'portada']):
        g = sorted(f for f in glob.glob(f'{D}/{q}.*') if f.lower().endswith(('.jpg', '.jpeg', '.png')))
        if g: return Image.open(g[0]).convert('RGB'), q
    sys.exit(f'Falta portada.jpg (o .png) en {D}')
def encuadrar(im, w, h, foco, nombre):
    e = max(w / im.width, h / im.height); cw, ch = w / e, h / e; x = min(max(foco[0] * im.width - cw / 2, 0), im.width - cw); y = min(max(foco[1] * im.height - ch / 2, 0), im.height - ch)
    if e > 1.05: AVISOS.append(f'{nombre}: la foto queda chica y se agranda {e:.1f} veces; conviene una de {int(im.width * e)} px de ancho o mas')
    r = im.resize((w, h), Image.LANCZOS, box=(x, y, x + cw, y + ch)); return r.filter(ImageFilter.UnsharpMask(1.2, 60, 2)) if e < 1 else r
def con_logo(im, idioma, lugar, k, lado):
    w, h = im.size; L = logotipo(idioma, round(w * k)); tope = h * (.80 if lugar != 'arriba' else .40)
    if L.height > tope: L = L.resize((round(L.width * tope / L.height), round(tope)), Image.LANCZOS)
    m = round(min(w, h) * .075); y, x = np.mgrid[0:h, 0:w]
    if lugar == 'arriba': px, py = (w - L.width) // 2, round(h * .065); t = np.clip(1 - y / (py + L.height * 1.55), 0, 1)
    elif lugar == 'centro': px, py = (w - L.width) // 2, (h - L.height) // 2; t = np.full((h, w), .62)
    else: px, py = (m if lado == 'izquierda' else w - m - L.width), (h - L.height) // 2; t = np.clip(1 - x / (L.width * 1.55 + m), 0, 1); t = t if lado == 'izquierda' else t[:, ::-1]
    sombra = np.clip(t * 1.25, 0, 1)[..., None] * .70; a = np.asarray(im, 'f4'); im = Image.fromarray(np.clip(a * (1 - sombra) + np.array([8, 12, 22.]) * sombra, 0, 255).astype('u1')).convert('RGBA'); n = Image.new('RGBA', (w, h), (0, 0, 0, 0)); n.paste(L, (px, py)); b = n.split()[3].filter(ImageFilter.GaussianBlur(max(2, h * .018))).point(lambda v: int(v * .75))
    im.paste(Image.new('RGBA', (w, h), (4, 6, 12, 255)), (0, 0), b); im.alpha_composite(n); return im.convert('RGB')

def main():
    a = sys.argv[1:]; solo = '--logo' in a; a = [v for v in a if v != '--logo']
    if not solo and not a: sys.exit(__doc__)
    D = None if solo else a.pop(0); S = a[0] if a else RAIZ + '/tienda/imagenes'; os.makedirs(S, exist_ok=True); H = []
    def guardar(im, n, fmt): f = f'{S}/{n}.{fmt}'; im.save(f, quality=92, subsampling=0) if fmt == 'jpg' else im.save(f, optimize=True); H.append((n + '.' + fmt, im.size, os.path.getsize(f)))
    for i in TITULO: L = logotipo(i, 1280); L = L if L.height <= 720 else L.resize((round(L.width * 720 / L.height), 720), Image.LANCZOS); guardar(L, f'biblioteca_logotipo_{i}', 'png')
    ic = Image.open(RAIZ + '/recursos/icono-1024.png').convert('RGBA'); f = Image.new('RGBA', ic.size, (13, 20, 38, 255)); f.alpha_composite(ic); guardar(f.convert('RGB').resize((184, 184), Image.LANCZOS), 'icono_app', 'jpg'); guardar(ic.resize((256, 256), Image.LANCZOS), 'icono_acceso_directo', 'png')
    if D:
        E = json.load(open(D + '/encuadre.json', encoding='utf8')) if os.path.exists(D + '/encuadre.json') else {}; lado = E.get('lado', 'izquierda')
        for n, (w, h, foto, lugar, k, fmt) in PIEZAS.items():
            im, q = abrir(D, foto); b = encuadrar(im, w, h, E.get(q, [.5, .5]), n)
            for i in TITULO: guardar(con_logo(b, i, lugar, k, lado), f'{n}_{i}', fmt)
        for n, (w, h, foto, fmt) in SIN_LETRAS.items():
            im, q = abrir(D, foto); b = encuadrar(im, w, h, E.get(q, [.5, .5]), n)
            if n == 'pagina_fondo': b = Image.fromarray((np.asarray(b.filter(ImageFilter.GaussianBlur(3)), 'f4') * .32).astype('u1'))   # detras del texto de la pagina: oscura y suave
            guardar(b, n, fmt)
        C = sorted(f for f in glob.glob(D + '/captura-*.*') if f.lower().endswith(('.jpg', '.jpeg', '.png')))
        for k, f in enumerate(C):
            im = Image.open(f).convert('RGB'); w, h = im.size
            if w < 1920 or h < 1080: AVISOS.append(f'{os.path.basename(f)}: mide {w} x {h}; Steam pide 1920 x 1080 o mas, no se uso'); continue
            t = (3840, 2160) if w >= 3840 and h >= 2160 else (1920, 1080); guardar(encuadrar(im, *t, [.5, .5], os.path.basename(f)), f'captura_{k + 1:02d}', 'jpg')
        if sum(h[0].startswith('captura_') for h in H) < 5: AVISOS.append('hacen falta al menos 5 capturas de juego de 1920 x 1080 o mas (captura-1.jpg, captura-2.jpg...)')
    for n, t, p in H: print(f'{n:36s} {t[0]:5d} x {t[1]:<5d} {p / 1e6:6.2f} MB' + ('   PESA MAS DE 5 MB' if p > 5e6 and not n.startswith('biblioteca_fondo') else ''))
    for v in AVISOS: print('AVISO:', v)
main()

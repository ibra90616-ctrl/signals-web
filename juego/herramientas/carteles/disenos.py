"""Diseno de cada anuncio: una funcion por campana (clave de campanas.py) que recibe la Lamina vacia. Medidas en pixeles de la celda: 384 x 768, 768 x 384 o 512 x 512."""
from lamina import *
DISENOS = {}
def d(f): DISENOS[f.__name__] = f; return f
def R(n):
    """Render de la escena n; si todavia no esta el definitivo, usa el boceto."""
    for q in (n, n + '_b'):
        if os.path.exists(f'{TMP}/renders/{q}.png'): return Image.open(f'{TMP}/renders/{q}.png').convert('RGBA')
    raise FileNotFoundError(n)
def borrar(im, x0, y0, x1, y1):
    """Quita una zona (en proporcion 0..1): para lo que quedaria cortado en linea recta al correr la imagen."""
    im = im.copy(); im.paste((0, 0, 0, 0), (round(x0 * im.width), round(y0 * im.height), round(x1 * im.width), round(y1 * im.height))); return im
def alargar(im, k):
    """Sigue la imagen hacia la derecha con su reflejo: para correrla sin que se corte en linea recta."""
    n = round(k * im.width); q = Image.new(im.mode, (im.width + n, im.height)); q.paste(im, (0, 0)); q.paste(im.crop((im.width - n, 0, im.width, im.height)).transpose(Image.FLIP_LEFT_RIGHT), (im.width, 0)); return q
def clonar(im, x0, y0, x1, y1, dx, dy, k):
    """Tapa una zona con lo que hay corrido (dx, dy), con el borde fundido (todo en proporcion 0..1)."""
    a = np.asarray(im).astype('f4'); h, w = a.shape[:2]; y, x = np.mgrid[:h, :w].astype('f4'); x = (x + .5) / w; y = (y + .5) / h; s_ = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); m = np.ones((h, w), 'f4')
    if x0 > 0: m *= s_((x - x0) / k)
    if x1 < 1: m *= s_((x1 - x) / k)
    if y0 > 0: m *= s_((y - y0) / (k * w / h))
    if y1 < 1: m *= s_((y1 - y) / (k * w / h))
    b = np.roll(a, (-round(dy * h), -round(dx * w)), (0, 1)); return Image.fromarray(np.clip(a + (b - a) * m[..., None] + .5, 0, 255).astype('u1'))
def desvanecer(im, y0, y1):
    """Deja la imagen cada vez mas transparente de y0 (entera) a y1 (nada)."""
    a = np.asarray(im).copy(); y = (np.arange(im.height) + .5) / im.height; k = np.clip((y - y1) / (y0 - y1), 0, 1); k = k * k * (3 - 2 * k); a[..., 3] = (a[..., 3] * k[:, None]).astype('u1'); return Image.fromarray(a)
def orillas(im, k=.12):
    """Funde los costados y el pie: para que no se note donde termina la sombra apoyada en el piso."""
    a = np.asarray(im).copy(); f = lambda n: (np.arange(n) + .5) / n; s_ = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); x, y = f(im.width), f(im.height); a[..., 3] = (a[..., 3] * (s_(x / k) * s_((1 - x) / k))[None, :] * s_((1 - y) / (k * .5))[:, None]).astype('u1'); return Image.fromarray(a)
def letras(L, txt, k, x, y, ancho, C, borde=None, salto=.06, giro=5, ancla='c', sombra=None):
    """Letras sueltas que bailan, cada una de un color de C. ancho: total."""
    f = fuente(k, 400); w = [f.getlength(q) for q in txt]; e = ancho / sum(w); b0 = f.getbbox('H', anchor='ls'); alto = -b0[1] * e; px = x - (ancho / 2 if ancla == 'c' else 0)
    for i, q in enumerate(txt):
        if q != ' ': b = f.getbbox(q, anchor='ls'); L.texto(q, k, px + w[i] * e / 2, y + (b[1] + b[3]) / 2 * e + alto / 2 + (salto if i % 2 else -salto) * alto, alto=(b[3] - b[1]) * e, c=C[i % len(C)], giro=(-giro if i % 2 else giro), borde=borde, sombra=sombra or S(.3, 4, 4, '#7a4a00'))
        px += w[i] * e
S = lambda k=.35, y=3, r=5, c='#000000': (0, y, r, k, c)

# ================================================================ altos
@d
def frutonga(L):
    L.radial(192, 340, 470, '#ffd84a', '#ffa51f', '#ff5f14', '#e23408'); L.rayos(192, 340, 14, '#ffe98a', .25, r=560); L.texto('SABE A', 'lilita', 192, 64, ancho=318, c='#fff6e0', sombra=S(.35, 5, 6, '#9a1c00')); L.pegar(borrar(R('frutonga'), .80, 0, 1, .10), 192, 384, 384, sombra=(10, 22, 20, .38, '#7a1400')); L.velo('#c92600', 0, .55, 600, 768); L.texto('RECREO', 'lilita', 192, 694, ancho=352, c='#fff6e0', borde=(5, '#b01c00'), sombra=S(.5, 7, 7, '#5a0c00'))
@d
def limeboom(L):
    L.radial(192, 430, 520, '#3fe07a', '#12a855', '#07703a', '#034a28'); L.luz(192, 420, 210, '#c6ff3a', .35); L.texto('COLD. LOUD.', 'anton', 192, 50, ancho=340, c='#ffffff'); L.texto('LIME.', 'anton', 192, 142, alto=88, c='#c8ff1a'); L.pegar(R('limeboom'), 192, 384 + 108, 384, sombra=(0, 14, 18, .3, '#012a16')); L.velo('#02331c', 0, .5, 690, 768)
@d
def copolino(L):
    L.degrade('#ff6ea8', '#ff9cc4', '#ffd3e2'); L.disco(192, 430, 205, '#ffffff', .30); L.disco(192, 430, 165, '#ffffff', .28); L.texto('UNA MÁS', 'lilita', 26, 66, ancho=332, ancla='lm', c='#ffffff', sombra=S(.30, 5, 6, '#a01050')); L.texto('Y YA', 'lilita', 26, 152, alto=64, ancla='lm', c='#ffffff', sombra=S(.30, 5, 6, '#a01050')); L.pegar(R('copolino'), 200, 384 + 100, 384, sombra=(8, 16, 20, .25, '#a0104a')); L.barra(34, 672, 350, 744, '#d3123f', 36); L.texto('Copolino', 'pacifico', 192, 707, ancho=236, c='#ffffff')
@d
def kremoka(L):
    L.foto(R('kremoka')); L.curva(1.08, 1.12, 1.03); L.velo('#5a2c10', .45, 0, 0, 220); L.pila(['ICE', 'LATTE'], 'pop9', 22, 26, 206, '#fff0dc', aire=.12, ancla='l', sombra=S(.35, 4, 7, '#3a1808')); L.velo('#3a1a0a', 0, .75, 640, 768); L.texto('CAFÉ KREMOKA', 'pop9', 192, 728, ancho=262, c='#fff0dc', sep=.05)
@d
def trazo(L):
    L.radial(200, 300, 520, '#6a4aff', '#3f1cff', '#2a0ad0', '#1a0494'); L.luz(300, 180, 200, '#ff4fd0', .35); L.pegar(R('trazo'), 192, 384 - 46, 384, sombra=(6, 20, 22, .4, '#0a0050')); L.velo('#17038a', 0, .85, 520, 768); L.texto('TRAZO 9', 'mont9', 192, 672, ancho=300, c='#ffffff'); L.texto('TODO EN UN TRAZO', 'mont7', 192, 722, ancho=300, c='#ffb0e6')
@d
def shuwarin(L):
    L.radial(192, 440, 520, '#fff27a', '#ffdf2e', '#ffc60a', '#f5a800'); L.disco(192, 452, 178, '#ffffff', .28); L.texto('ゆず、', 'jasans', 24, 70, alto=78, ancla='lm', c='#1f6a24', idioma='ja'); L.texto('はじける。', 'jasans', 24, 164, ancho=346, ancla='lm', c='#1f6a24', idioma='ja'); L.pegar(borrar(R('shuwarin'), 0, 0, 1, .165), 192, 384 + 92, 384, sombra=(8, 16, 18, .25, '#8a5a00'))
@d
def kakigori(L):
    L.degrade('#7fd0f7', '#bfe9ff', '#eaf8ff'); L.disco(192, 470, 176, '#ffffff', .55); L.texto('夏は、', 'jaserif', 26, 72, alto=80, ancla='lm', c='#e01f55', idioma='ja'); L.texto('かき氷。', 'jaserif', 26, 170, ancho=330, ancla='lm', c='#e01f55', idioma='ja'); L.pegar(R('kakigori'), 192, 384 + 66, 384, sombra=(6, 14, 18, .25, '#1a5a8a')); L.disco(330, 700, 38, '#e01f55'); L.texto('氷', 'jaserif', 330, 700, alto=44, c='#ffffff', idioma='ja'); L.texto('ゆきのや', 'jaserif', 26, 722, alto=26, ancla='lm', c='#e01f55', idioma='ja')
@d
def yunduo(L):
    L.foto(clonar(R('yunduo'), 0, .012, .29, .150, .36, 0, .05)); L.curva(1.06, 1.1, 1.02); L.velo('#d8401f', .42, 0, 0, 190); L.texto('今天，', 'zhsans', 22, 58, alto=58, ancla='lm', c='#ffffff', idioma='zh', sombra=S(.3, 3, 7, '#8a2a10')); L.texto('喝朵云。', 'zhsans', 22, 132, alto=58, ancla='lm', c='#ffffff', idioma='zh', sombra=S(.3, 3, 7, '#8a2a10'))

# ================================================================ apaisados
@d
def crostarella(L):
    L.foto(R('crostarella')); L.curva(1.08, 1.08, 1.04); L.velo('#7a0a10', .55, 0, x0=0, x1=420); L.texto('Crostarella', 'pacifico', 34, 66, ancho=198, ancla='lm', c='#fff1cf'); L.texto('PIZZA', 'abril', 34, 200, ancho=300, ancla='lm', c='#ffffff', sombra=S(.35, 4, 8, '#3a0408')); L.texto('MOZZARELLA · BASILICO', 'mont7', 36, 318, ancho=292, ancla='lm', c='#fff1cf')
@d
def larkspoke(L):
    L.degrade('#ffe67a', '#f9d43a', '#f2bb1a'); L.disco(560, 210, 205, '#ffffff', .30); L.pila(['TAKE THE', 'SCENIC', 'ROUTE'], 'fjalla', 34, 40, 236, '#134b5f', aire=.13, ancla='l'); L.pegar(R('larkspoke'), 508, 212, 600, sombra=(0, 8, 9, .3, '#6a4a00')); L.barra(34, 316, 270, 352, '#134b5f', 18); L.texto('LARKSPOKE', 'fjalla', 152, 334, alto=20, c='#ffe67a', sep=.08)
@d
def mikazuki(L):
    L.foto(R('mikazuki')); L.curva(1.10, 1.12, 1.16); L.velo('#1a0603', .75, 0, x0=0, x1=330); L.columna('夜ふけの一杯。', 'jaserif', 172, 36, 42, '#ffe6b0'); L.columna('三日月亭', 'jaserif', 74, 34, 76, '#ffffff', sombra=S(.5, 3, 8))
@d
def tingyu(L):
    L.foto(R('tingyu')); L.curva(1.10, 1.08, 1.03); L.columna('一杯春天', 'zhserif', 66, 30, 62, '#1f4a2c', 'zh'); L.barra(120, 34, 158, 142, '#b8261c', 5); L.columna('听雨茶', 'zhserif', 139, 42, 31, '#fff6e6', 'zh')

# ================================================================ cuadrados
@d
def bocaron(L):
    L.radial(256, 300, 420, '#ffd24a', '#ffb300', '#ff8a00', '#f06a00'); L.rayos(256, 330, 16, '#ffe07a', .28, r=520); L.texto('CON LAS DOS', 'passion9', 256, 54, ancho=430, c='#7a1206'); L.texto('MANOS', 'passion9', 256, 142, ancho=470, alto=120, c='#7a1206'); L.pegar(borrar(borrar(R('bocaron'), 0, 0, .14, .4), .70, 0, 1, .13), 256, 322, 420, sombra=(0, 14, 16, .4, '#7a2a00')); L.barra(18, 446, 200, 494, '#c3160c', 24); L.texto('BOCARÓN', 'passion9', 109, 470, ancho=140, c='#fff2d0')
@d
def slowbird(L):
    L.foto(R('slowbird')); L.curva(1.06, 1.06, 1.02); L.texto('HELLO, MONDAY.', 'pop9', 256, 462, ancho=440, c='#3a1c0e'); L.texto('Slowbird', 'pacifico', 492, 40, ancho=118, ancla='rm', c='#3a1a0c')
@d
def trompolin(L):
    L.radial(256, 280, 420, '#fff07a', '#ffdc1a', '#ffc400'); L.pegar(R('trompolin'), 256, 256 + 36, 512); letras(L, 'TROMPOLÍN', 'lilita', 256, 54, 470, ['#e2262e', '#1f7ae0', '#17a862', '#ff7a1a'], (4, '#ffffff')); L.texto('HORA DE', 'lilita', 24, 124, alto=30, ancla='lm', c='#c3161e'); L.texto('JUGAR', 'lilita', 24, 164, alto=34, ancla='lm', c='#c3161e')
@d
def munchloop(L):
    L.radial(256, 250, 400, '#ffd0e4', '#ff9ac6', '#ff6aa8'); L.pegar(R('munchloop'), 256, 250, 544, sombra=(6, 12, 12, .3, '#8a1a4a')); L.texto('DONUTS', 'shrikhand', 256, 420, ancho=440, c='#ffffff', giro=5, borde=(7, '#7a1446'), sombra=S(.4, 7, 6, '#5a0a30')); L.texto('MUNCHLOOP', 'shrikhand', 256, 38, ancho=210, c='#7a1446')
@d
def exprimia(L):
    L.foto(R('exprimia')); L.curva(1.18, 1.18, 1.10); L.luz(256, 210, 240, '#ffd04a', .35); L.texto('EXPRIMIA', 'pop9', 256, 42, ancho=190, c='#fff4d0'); L.texto('SOL', 'pop9', 256, 372, alto=70, c='#ffffff', sombra=S(.3, 3, 8, '#8a2a00')); L.texto('EXPRIMIDO', 'pop9', 256, 450, ancho=450, c='#ffffff', sombra=S(.3, 3, 8, '#8a2a00'))

# ================================================================ segunda tanda
def neon(L, txt, k, x, y, c, ancho=None, alto=None, ancla='cm', fuerza=1.0, claro=.72, **o):
    """Texto de tubo de neon: centro casi blanco y halo del color."""
    return L.texto(txt, k, x, y, ancho=ancho, alto=alto, c=hexa(mezcla(c, '#ffffff', claro)), ancla=ancla, brillo=(9, c, fuerza), **o)
@d
def xocambo(L):
    L.foto(R('xocambo')); L.curva(1.10, 1.12, 1.30); L.luz(330, 330, 330, '#ff9a4a', .14); L.velo('#1a0803', .55, 0, x0=0, x1=300); L.pila(['SOLO UN', 'CUADRITO'], 'abril', 32, 44, 212, ['#ffe9c8', '#f7b65a'], aire=.26, ancla='l', sombra=S(.5, 3, 8, '#120402'))
@d
def oatie(L):
    L.foto(R('oatie')); L.curva(1.10, 1.08, 1.10); L.velo('#5a2408', .5, 0, x0=0, x1=330); L.pila(['STILL', 'WARM'], 'shrikhand', 28, 40, 226, '#fff3dc', aire=.18, ancla='l', sombra=S(.45, 4, 7, '#3a1404')); L.barra(28, 246, 214, 288, '#fff3dc', 21); L.texto('Oatie Doke', 'shrikhand', 121, 267, ancho=150, c='#8a3a0c')
@d
def tomate(L):
    L.radial(520, 190, 520, '#f2ffe8', '#c9f2c8', '#8fdcae', '#5cc596'); L.disco(566, 178, 196, '#ffffff', .40); L.pegar(borrar(R('tomate_'), .27, .68, .43, .97), 400, 190, 768, sombra=(6, 14, 14, .28, '#0c5a34')); L.barra(30, 34, 292, 158, '#d91f1f', 16); L.pila(['SÚPER', 'TOMATE'], 'lilita', 161, 48, 214, ['#ffe9a8', '#ffffff'], aire=.14, maximo=52); L.texto('FRESCO DE VERDAD', 'lilita', 32, 326, ancho=404, ancla='lm', c='#0d5a34')
@d
def velourne(L):
    L.foto(R('velourne')); L.curva(1.10, 1.12, 1.18); L.luz(192, 360, 230, '#7a3aff', .30); L.texto('Wear', 'play', 192, 66, alto=62, c='#f2e2ff', brillo=(10, '#8a4aff', .6)); L.texto('the night', 'play', 192, 140, ancho=300, c='#f2e2ff', brillo=(10, '#8a4aff', .6)); L.velo('#0c0420', 0, .8, 640, 768); L.texto('VELOURNE', 'play7', 192, 722, ancho=230, c='#e8c38a', sep=.22)
@d
def orbitaire(L):
    L.radial(192, 400, 520, '#1f3f86', '#10214e', '#080f28', '#04060f'); L.disco(192, 384, 210, '#3a6ae0', .16, difuso=30); L.pegar(R('orbitaire'), 192, 392, 384, sombra=(8, 18, 22, .6)); L.velo('#04060f', .92, 0, 0, 170); L.velo('#04060f', 0, .94, 610, 730); L.texto('ORBITAIRE', 'mont7', 192, 52, ancho=250, c='#f0cf8e', sep=.24); L.texto('CHRONO', 'mont9', 192, 694, ancho=290, c='#ffffff', sep=.06); L.texto('AUTOMATIC · 41 MM', 'mont7', 192, 736, ancho=230, c='#d8b36a', sep=.10)
@d
def espumara(L):
    L.degrade('#1fa6d6', '#7fd8ec', '#d8f6fb'); L.disco(196, 440, 190, '#ffffff', .30, difuso=16); L.pegar(borrar(R('espumara'), 0, 0, 1, .188), 192, 384 + 52, 384); L.texto('PELO DE', 'abril', 192, 58, ancho=250, c='#ffffff', sombra=S(.25, 3, 7, '#0a4a6a')); L.texto('PELÍCULA', 'abril', 192, 138, ancho=334, c='#ffffff', sombra=S(.25, 3, 7, '#0a4a6a')); L.velo('#ffffff', 0, .9, 730, 768)
@d
def melodrom(L):
    L.radial(560, 190, 560, '#ff7a5a', '#ff3b2f', '#e01a24', '#a80a1c'); [L.disco(552, 196, r, '#ffffff', .10, borde=3) for r in (150, 190, 230, 270, 310)]; L.texto('HI-FI', 'mont9', 34, 190, ancho=322, ancla='lm', c='#ffffff', sombra=S(.25, 4, 9, '#6a0010')); L.pegar(R('melodrom'), 398, 192, 768, sombra=(8, 14, 16, .35, '#5a0010')); L.texto('MELODROM', 'mont9', 36, 58, ancho=190, ancla='lm', c='#ffd9a0', sep=.06); L.texto('BASS · STEREO', 'mont7', 36, 326, ancho=230, ancla='lm', c='#ffffff', sep=.10)
@d
def trotaloma(L):
    L.degrade('#7fd6c0', '#3fa890', '#1f7a68'); L.poli([(0, 384), (0, 250), (110, 170), (190, 236), (300, 120), (430, 260), (560, 190), (768, 300), (768, 384)], '#145a4e', .45); L.poli([(0, 384), (0, 312), (160, 246), (330, 330), (520, 268), (768, 350), (768, 384)], '#0c463c', .55); L.disco(560, 176, 150, '#ffe27a', .55); L.pegar(R('trotaloma'), 384 - 8, 198, 768, sombra=(10, 14, 16, .35, '#062a24')); L.pila(['LLÉVATE', 'TODO'], 'passion9', 34, 44, 330, ['#ffffff', '#ffd23f'], aire=.10, ancla='l', sombra=S(.3, 4, 7, '#06302a')); L.texto('TROTALOMA', 'passion9', 36, 346, ancho=200, ancla='lm', c='#ffffff', sep=.04)
@d
def astrello(L):
    L.radial(560, 300, 620, '#d8202e', '#a30f1e', '#5e0714', '#2c040a'); L.rayos(600, 330, 16, '#ff5a3a', .16, r=760); L.pegar(borrar(R('astrello'), .08, .54, .23, .77), 384, 192, 768, sombra=(6, 12, 12, .35, '#200206')); L.velo('#2c040a', .5, 0, x0=0, x1=380); neon(L, 'CINEMA', 'monoton', 34, 262, '#ffb52a', ancho=360, ancla='lm', fuerza=.9); neon(L, 'ASTRELLO', 'righteous', 36, 180, '#ff4a6a', ancho=170, ancla='lm', fuerza=.7); L.texto('POPCORN · 4D', 'mont8', 36, 338, ancho=200, ancla='lm', c='#ffe6b0', sep=.08)
@d
def sakanami(L):
    L.foto(R('sakanami')); L.curva(1.06, 1.10, 1.14); L.velo('#060708', .7, 0, 0, 170); b = L.texto('SUSHI', 'oswaldn', 32, 66, alto=74, ancla='lm', c='#ffffff', sep=.02); L.texto('BAR', 'oswaldn', b[2] + 20, 66, alto=74, ancla='lm', c='#ff6a3d', sep=.02); L.texto('SAKANAMI', 'oswaldn', 736, 348, ancho=130, ancla='rm', c='#ffe2c2', sep=.18, sombra=S(.6, 2, 6))
@d
def ottilie(L):
    L.foto(R('ottilie')); L.curva(1.08, 1.12, 1.04); L.texto('SEE YOU', 'righteous', 28, 62, ancho=292, ancla='lm', c='#fff4e2', sombra=S(.25, 3, 6, '#8a2008')); L.texto('IN SUMMER', 'righteous', 28, 128, ancho=292, ancla='lm', c='#fff4e2', sombra=S(.25, 3, 6, '#8a2008')); L.texto('OTTILIE', 'righteous', 28, 450, ancho=160, ancla='lm', c='#ffffff'); L.texto('EYEWEAR', 'mont7', 30, 484, ancho=96, ancla='lm', c='#ffffff', sep=.12)

# ================================================================ tercera tanda: altos
import fondos as F
def guardado(n, f):
    """Fondo pintado que tarda: se calcula una vez y queda en TMP/renders."""
    p = f'{TMP}/renders/{n}.png'
    if not os.path.exists(p): f().save(p)
    return Image.open(p)
def tierra(n, w, h, *a, estrellas=700, **k):
    def g():
        from mundos import planeta, cielo_estrellado
        c, toca, _, _ = planeta(w, h, *a, **k); e = cielo_estrellado(w, h, estrellas, 2, 1.3); lum = c.max(-1, keepdims=True); c = np.where(toca[..., None], c, np.clip(c + e * np.clip(1 - lum * 2.5, 0, 1), 0, 1)); return Image.fromarray((c * 255 + .5).astype('u1'))
    return guardado(n, g)
def capa(L, a, k=1.0):
    """Suma luz (matriz RGB o gris 0..1 del tamano del lienzo)."""
    if a.ndim == 2: a = a[..., None] * np.array([255, 255, 255], 'f4')
    L._poner(F.sumar(np.asarray(L.im, 'f4'), a * k)); return L
@d
def reentry(L):
    L.foto(tierra('tierra_noche', 768, 1536, .11, (10, 37), (.28, .10, -1), 13, 40, giro=-13, rumbo=18, luces=4.6, nubes=.5)); W, H, E = L.W, L.H, L.E; x0, y0 = 158, 452; capa(L, F.estela(W, H, x0 * E, y0 * E, 66, 118 * E, 620 * E)); L.pegar(R('reentry'), 216, 384 - 78, 384); capa(L, F.arco_choque(W, H, x0 * E, y0 * E, 66, 132 * E)); L.velo('#02030a', 0, .82, 520, 660); L.pila(['MIDNIGHT', 'REENTRY'], 'bebas', 192, 574, 330, ['#ffffff', '#ff9a3a'], aire=.09, maximo=88, brillo=(10, '#ff4a0a', .55)); L.velo('#02030a', .75, 0, 0, 110); L.texto('COMING HOME WAS THE EASY PART', 'bebas', 192, 36, ancho=330, c='#ffd9b0', sep=.04)
@d
def farosal(L):
    x0, y0 = 219, 142 + 18; L._poner(F.tormenta(L.W, L.H, x0 * L.E, y0 * L.E)); L.pegar(R('farosal'), 192, 384 + 18, 384); capa(L, F.destello(L.W, L.H, x0 * L.E, y0 * L.E, 110 * L.E, '#ffe9b8', 4, 45, .9)); capa(L, F.lluvia(L.W, L.H, 420, 76, .06, .34)[..., None] * np.array([190, 225, 235], 'f4')); L.velo('#03141a', 0, .9, 560, 690); L.pila(['EL FARO', 'DE SAL'], 'oswaldn', 192, 606, 316, ['#ffffff', '#ffd98a'], aire=.13, maximo=64, sombra=S(.6, 3, 8)); L.texto('NADIE APAGA LA LUZ', 'oswaldn', 192, 32, ancho=310, c='#ffe9c0', sep=.05, sombra=S(.6, 2, 6))
@d
def moonbeam(L):
    L.foto(R('moonbeam')); L.curva(1.10, 1.14, 1.12); L.velo('#1a0420', 0, .72, 540, 680); neon(L, 'MOONBEAM', 'monoton', 192, 616, '#ffc13a', ancho=346, fuerza=.95); neon(L, 'BOULEVARD', 'monoton', 192, 674, '#ff4a7a', ancho=346, fuerza=.85); L.texto('THE MUSICAL', 'mont9', 192, 734, ancho=270, c='#fff0d8', sep=.12)
@d
def comets(L):
    L.radial(170, 400, 560, '#6a1ac8', '#3c0c86', '#1b0633', '#0d0220'); L.rayos(150, 420, 15, '#ff2e88', .20, r=640); L.luz(150, 460, 210, '#ff2e88', .45); L.pegar(R('comets'), 192, 384 - 30, 384, sombra=(8, 16, 18, .5, '#08001a')); L.velo('#12032a', 0, .96, 500, 660); L.pila(['THE PAPER', 'COMETS'], 'passion9', 192, 568, 340, ['#ffe14a', '#ffffff'], aire=.12, maximo=74, sombra=S(.6, 4, 7, '#2a0050')); L.texto('WORLD TOUR · LIVE', 'mont9', 192, 732, ancho=320, c='#ff7ab8', sep=.05)
@d
def selenauta(L):
    L.foto(R('selenauta')); L.curva(1.10, 1.16, 1.10); L.velo('#07080e', 0, .62, 560, 700); L.pila(['VACACIONES', 'EN LA LUNA'], 'righteous', 192, 590, 336, ['#ffffff', '#ffd98a'], aire=.22, sombra=S(.55, 3, 8)); L.texto('SELENAUTA', 'righteous', 192, 732, ancho=190, c='#bfe0ff', sep=.10)
@d
def liftoff(L):
    L.degrade('#1579d8', '#3aa4f2', '#8fd2fb'); n = cubrir(R('nubes_alto'), L.W, L.H); L.pegar(n.resize((L.w * 2, L.h * 2)), 192, 384 + 150, 384, opac=.92); L.pegar(R('liftoff'), 192, 384 + 76, 384, sombra=(10, 20, 20, .22, '#0a3a7a')); letras(L, 'LITTLE', 'lilita', 192, 58, 250, ['#ffffff'], (5, '#0f4fa8'), giro=4); letras(L, 'LIFTOFF', 'lilita', 192, 122, 290, ['#ffd52a'], (5, '#0f4fa8'), giro=4); L.barra(40, 700, 344, 748, '#e2262e', 24); L.texto('ROCKET SCHOOL', 'lilita', 192, 724, ancho=256, c='#ffffff')
@d
def dengui(L):
    L.foto(R('dengui')); L.curva(1.08, 1.06, 1.06); L.velo('#1c0204', 0, .92, 640, 730); L.texto('点亮今夜', 'zhserif', 192, 724, alto=50, c='#ffd98a', idioma='zh', brillo=(8, '#ff6a1a', .7))
@d
def coraluma(L):
    L.foto(clonar(R('coraluma'), .885, .82, 1, 1, 0, -.20, .035)); L.curva(1.05, 1.12, 1.03); L.velo('#043a4c', .78, 0, 0, 250); L.texto('CORALUMA', 'play9', 192, 76, ancho=330, c='#ffffff', sombra=S(.4, 3, 8, '#02303e')); L.texto('BEACH HOTEL', 'mont8', 192, 130, ancho=230, c='#ffe0b0', sep=.16, sombra=S(.4, 2, 5, '#02303e')); L.velo('#043a4c', 0, .7, 660, 768); L.texto('RESORT · SPA', 'mont8', 192, 730, ancho=230, c='#ffffff', sep=.12)
@d
def boundlo(L):
    L.radial(192, 384, 520, '#f4ff7a', '#e8ff2a', '#d2ee0a'); L.texto('RUN', 'anton', 192, 142, ancho=338, c='#111111'); L.texto('LOUD', 'anton', 192, 628, ancho=338, c='#111111'); L.pegar(R('boundlo'), 192, 392, 452, sombra=(8, 24, 18, .42, '#3a4a00')); L.texto('BOUNDLO', 'anton', 192, 746, alto=22, c='#111111', sep=.20)
@d
def ramaverde(L):
    L.radial(200, 300, 520, '#ffe25a', '#ffc21f', '#f58a12', '#e0660a'); L.pegar(R('ramaverde'), 192, 384 - 34, 392, sombra=(4, 10, 14, .3, '#7a2a00')); L.velo('#06281a', 0, 1, 610, 700); L.pila(['HOY TE', 'MIRAN A TI'], 'lilita', 192, 642, 320, ['#ffffff', '#ffd23a'], aire=.12, maximo=50, sombra=S(.5, 3, 6, '#02140a')); L.velo('#0a3a1c', .8, 0, 0, 120); L.texto('ZOO RAMAVERDE', 'lilita', 192, 40, ancho=322, c='#fff6d8', sombra=S(.5, 3, 6, '#02140a'))
@d
def deeptime(L):
    L.foto(R('deeptime'), .46, .46, 1.14); L.curva(1.10, 1.08, 1.18); L.luz(184, 390, 230, '#ffb04a', .16); L.pila(['MEET YOUR', 'OLDEST', 'NEIGHBOR'], 'play8', 192, 40, 296, '#ffe2b0', aire=.20, maximo=44, sombra=S(.6, 3, 8)); L.velo('#0a0704', 0, .8, 590, 768); L.texto('MUSEUM OF', 'mont7', 192, 668, ancho=200, c='#e0b070', sep=.22); L.texto('DEEP TIME', 'play8', 192, 712, ancho=300, c='#ffffff')
@d
def feria(L):
    L.degrade('#1f58b8', '#4a86d8', '#a8b8dc', '#ffd9b8', '#ffcfa0'); L.pegar(cubrir(R('nubes_feria'), L.W, L.H), 192, 384 + 40, 384); L.luz(60, 470, 190, '#ffe0a8', .35); L.pegar(borrar(borrar(borrar(R('feria'), 0, 0, .5, .15), .5, 0, 1, .19), .83, 0, 1, .20), 192, 384 + 54, 384, sombra=(10, 30, 24, .30, '#1a2a5a')); L.pila(['LEER TE', 'LLEVA LEJOS'], 'fjalla', 192, 38, 320, '#ffffff', aire=.15, maximo=64, sombra=S(.3, 3, 8, '#0a2a6a')); L.velo('#5a1a2a', 0, .72, 640, 768); L.texto('FERIA DEL LIBRO', 'fjalla', 192, 724, ancho=310, c='#fff1d0', sep=.04)
def umbral(L, x0, y0, x1, y1, c, cx, cy):
    """Lo que se ve adentro de una puerta lisa de color c: pista encendida al fondo y haces de luz que bajan del techo."""
    E = L.E; a = np.asarray(L.im, 'f4').copy(); q = a[y0 * E:y1 * E, x0 * E:x1 * E]; m = np.clip(1.5 - np.abs(q - np.array(F.lineal(c), 'f4')).sum(-1) / 40, 0, 1)[..., None]; y, x = np.mgrid[y0 * E:y1 * E, x0 * E:x1 * E].astype('f4') / E; r = np.hypot((x - cx) / .62, y - cy) / (y1 - y0); an = np.degrees(np.arctan2(x - cx, y - (y0 - 26)))
    p = F.tramas(np.clip(r, 0, 1), [(0, '#fffbe0'), (.16, '#ffe28a'), (.42, '#ff9a2e'), (.72, '#b8261a'), (1, '#4a0814')]); hz = sum(np.exp(-((an - g) / 3.2) ** 2) for g in (-15, 0, 15)); p = F.sumar(p, (hz * np.clip((y - y0) / 40, 0, 1) * .42)[..., None] * np.array([255, 226, 160], 'f4')); q[:] = q * (1 - m) + p * m; L._poner(a)
@d
def bravolini(L):
    L.radial(192, 330, 540, '#e8372a', '#b01420', '#6a0a1c', '#2c0412'); L.rayos(192, 350, 16, '#ffcf5a', .26, r=620); L.luz(192, 400, 200, '#ffb03a', .40); L.poli([(0, 768), (0, 650), (384, 650), (384, 768)], '#1c0410', .55); L.luz(192, 660, 210, '#ffb84a', .45, ry=26); L.pegar(R('bravolini'), 192, 384 - 6, 384, sombra=(0, 10, 16, .5, '#140006')); umbral(L, 142, 505, 243, 655, '#fcbf7e', 192, 640); L.luz(192, 664, 70, '#ffc86a', .55, ry=13); L.velo('#1c0410', .55, 0, 0, 110); L.texto('GRAND SHOW', 'shrikhand', 192, 40, ancho=230, c='#ffe19a', sombra=S(.5, 3, 5)); neon(L, 'CIRCUS', 'shrikhand', 192, 712, '#ffb52a', ancho=300, fuerza=.7, claro=.62)

# ================================================================ tercera tanda: apaisados
@d
def norvia(L):
    L.foto(R('norvia')); L.curva(1.05, 1.12, 1.30); L.luz(220, 300, 200, '#1a6aff', .16); L.pila(['PASA EN', 'SILENCIO.'], 'mont8', 36, 42, 270, '#ffffff', aire=.26, maximo=42, ancla='l', brillo=(12, '#2a8aff', .35)); L.texto('NORVIA', 'mont7', 38, 346, ancho=150, ancla='lm', c='#ffffff', sep=.30); L.texto('100 % ELÉCTRICO', 'mont7', 732, 348, ancho=170, ancla='rm', c='#5fe0ff', sep=.06)
@d
def blackwren(L):
    L.degrade('#2a0f1a', '#7a1f1f', '#d9561a', '#ff9a2e', '#ffc45a'); L.disco(520, 214, 150, '#ffe08a', .95); L.luz(520, 214, 260, '#ffb03a', .55); L.poli([(0, 384), (0, 262), (90, 236), (170, 252), (270, 214), (360, 246), (470, 226), (560, 248), (660, 214), (768, 250), (768, 384)], '#5a1a1a', .75); L.poli([(0, 384), (0, 316), (768, 316), (768, 384)], '#170a0c'); L.luz(500, 330, 330, '#ff8a2a', .35, ry=22); L.pegar(R('blackwren'), 384, 192 - 2, 768, sombra=(0, 7, 6, .55, '#0a0304')); L.pila(['TAKE THE', 'LONG ROAD'], 'oswaldn', 34, 40, 248, ['#ffffff', '#ffd27a'], aire=.18, ancla='l', maximo=52, sombra=S(.4, 3, 7, '#2a0808')); L.texto('BLACKWREN', 'oswaldn', 34, 350, ancho=180, ancla='lm', c='#ffffff', sep=.10)
@d
def bluefinch(L):
    L.degrade('#0f5cc4', '#2f86e4', '#8ec8f6', '#cfe9fb'); L.pegar(cubrir(R('nubes_dia'), L.W, L.H), 384, 192 + 58, 768); L.velo('#cfe6fa', 0, .35, 300, 384); L.pegar(R('bluefinch'), 452, 196, 700, sombra=(0, 26, 22, .18, '#0a2a5a')); L.pila(['CLOSER THAN', 'YOU THINK'], 'mont8', 32, 34, 296, '#ffffff', aire=.24, ancla='l', sombra=S(.30, 2, 7, '#0a3a8a')); L.texto('BLUEFINCH AIRWAYS', 'mont8', 34, 350, ancho=240, ancla='lm', c='#0f3f9a', sep=.05)
@d
def ceiba(L):
    L.radial(560, 200, 620, '#1c8a66', '#0e5f48', '#083c2e', '#04241c'); L.luz(560, 150, 170, '#c8ff8a', .28); L.pegar(R('ceiba'), 384, 192, 768, sombra=(0, 8, 14, .35, '#021a12')); L.pila(['TU PLATA', 'ECHA RAÍCES'], 'pop9', 34, 62, 330, ['#ffffff', '#ffd76a'], aire=.24, ancla='l', maximo=58, sombra=S(.35, 3, 7, '#02140e')); L.texto('BANCO CEIBA', 'pop8', 36, 338, ancho=210, ancla='lm', c='#ffffff', sep=.04)
@d
def hearthmoor(L):
    L.radial(590, 200, 640, '#2f6a9e', '#1a4470', '#0c2748', '#06142a'); w, h = L.W, L.H; capa(L, F.lluvia(w, h, 700, 74, .16, .40)[..., None] * np.array([170, 205, 240], 'f4')); L.luz(590, 260, 190, '#ffd08a', .30); L.pegar(R('hearthmoor'), 384, 192, 768, sombra=(0, 8, 14, .4, '#020a18')); L.pila(['SAFE AS', 'HOUSES'], 'play9', 34, 62, 300, '#ffffff', aire=.22, ancla='l', maximo=62, sombra=S(.4, 3, 8, '#020a18')); L.texto('HEARTHMOOR', 'play8', 36, 318, ancho=246, ancla='lm', c='#ffd9a0', sep=.10); L.texto('INSURANCE', 'mont7', 36, 350, ancho=130, ancla='lm', c='#ffd9a0', sep=.20)
@d
def velozia(L):
    L.radial(620, 330, 760, '#3a1ab0', '#220c78', '#12063f', '#070220'); L.luz(640, 360, 260, '#ff38c8', .35); L.luz(560, 90, 260, '#1ee6ff', .22); L.pegar(R('velozia'), 384, 192, 768); L.bloom(150, 7, .9); L.pila(['10 GIGAS.', 'CERO ESPERAS.'], 'righteous', 34, 66, 330, ['#ffffff', '#2fe9ff'], aire=.24, ancla='l', maximo=66, sombra=S(.5, 3, 9, '#05011a')); L.texto('VELOZIA', 'righteous', 36, 334, ancho=170, ancla='lm', c='#ff8ae0', sep=.06)
@d
def heliograph(L):
    L.foto(tierra('tierra_alba', 1536, 768, .16, (20, 20), (.3349, -.0560, -1), 25, 62, giro=-9, rumbo=60, luces=5.5, nubes=.9, aire=1.7, luna=.16)); w, h = L.W, L.H; L.curva(1.04, 1.45, 1.04); L.luz(598, 236, 520, '#2f6cff', .40, ry=70); L.luz(598, 236, 420, '#ff7a3a', .60, ry=54); L.luz(598, 236, 190, '#ffb06a', .45); capa(L, F.destello(w, h, 598 * 2, 234 * 2, 260 * 2, '#ffe9c4', 8, 11, 1.0)); L.pila(['THE WORLD', 'BEFORE COFFEE'], 'mont9', 34, 40, 420, '#ffffff', aire=.22, ancla='l', maximo=54, sombra=S(.6, 3, 9)); L.barra(34, 308, 306, 350, '#ff3b1f', 6); L.texto('HELIOGRAPH NEWS', 'mont9', 170, 329, ancho=244, c='#ffffff')
@d
def nogalia(L):
    L.foto(R('nogalia')); L.curva(1.06, 1.08, 1.04); L.velo('#c06a0a', .5, 0, x0=0, x1=300); L.pila(['SIÉNTATE', 'COMO EN', 'CASA'], 'play9', 30, 40, 208, '#ffffff', aire=.20, ancla='l', maximo=54, sombra=S(.3, 3, 7, '#5a2a00')); L.texto('Nogalia', 'play9', 32, 338, ancho=120, ancla='lm', c='#4a2008')
@d
def featherbook(L):
    L.radial(520, 190, 620, '#ffd9c4', '#ffb199', '#ff8f7e', '#f0705f'); L.pila(['LIGHT', 'WORK'], 'pop9', 34, 60, 272, '#2a1a5e', aire=.16, ancla='l'); L.pegar(R('featherbook'), 384 + 14, 192, 768, sombra=(6, 16, 16, .28, '#7a2018')); L.texto('Featherbook', 'pop8', 36, 344, ancho=170, ancla='lm', c='#2a1a5e')
@d
def ferrobravo(L):
    L.radial(560, 300, 700, '#ffd84a', '#ffb800', '#f59a00'); L.rayos(600, 420, 16, '#fff0a0', .22, r=800); L.pegar(R('ferrobravo'), 384 + 16, 192, 768, sombra=(8, 12, 12, .35, '#6a3a00')); L.pila(['HECHAS', 'PARA', 'DURAR'], 'anton', 34, 34, 178, '#141414', aire=.11, ancla='l', maximo=72); L.barra(34, 306, 262, 352, '#141414', 4); L.texto('FERROBRAVO', 'anton', 148, 329, ancho=196, c='#ffc21a', sep=.04)
@d
def rattlebolt(L):
    L.radial(590, 190, 640, '#2f7ac0', '#1a4c84', '#0d2a50', '#061630'); L.rayos(590, 190, 14, '#7ad0ff', .14, r=640); L.luz(596, 190, 190, '#ffb52a', .26); L.pegar(R('rattlebolt'), 384, 192, 768, sombra=(0, 8, 14, .4, '#020a1a')); L.pila(['WIND UP.', 'WAKE UP.'], 'passion9', 34, 66, 330, ['#ffffff', '#ffb52a'], aire=.14, ancla='l', sombra=S(.45, 5, 7, '#02102a')); L.texto('RATTLEBOLT', 'passion9', 36, 318, ancho=222, ancla='lm', c='#ff6a5a', sep=.04); L.texto('THE GAME', 'mont8', 36, 350, ancho=112, ancla='lm', c='#ffffff', sep=.14)
@d
def tsuki(L):
    L.foto(R('tsuki')); L.curva(1.10, 1.14, 1.14); L.texto('週末は、', 'jasans', 30, 88, alto=40, ancla='lm', c='#ffffff', idioma='ja', sombra=S(.6, 2, 7)); L.texto('月で。', 'jasans', 30, 88 + 56, alto=40, ancla='lm', c='#ffe08a', idioma='ja', sombra=S(.6, 2, 7)); L.velo('#0a0806', 0, .6, 320, 384); L.texto('つきたび', 'jasans', 30, 346, alto=30, ancla='lm', c='#ffffff', idioma='ja', sombra=S(.6, 2, 6))
@d
def mulbit(L):
    L.foto(R('mulbit')); L.curva(1.08, 1.12, 1.02); L.texto('하루 종일', 'kosans', 190, 62, alto=46, ancla='lm', c='#0a3c70', idioma='ko'); L.texto('촉촉하게', 'kosans', 190, 124, alto=46, ancla='lm', c='#0a3c70', idioma='ko'); L.texto('물빛', 'kosans', 34, 340, alto=36, ancla='lm', c='#0a3c70', idioma='ko')

# ================================================================ tercera tanda: cuadrados
@d
def mentaluna(L):
    L.radial(330, 230, 470, '#8ff2f0', '#33cfd8', '#12a9bd', '#0a86a0'); L.pegar(R('mentaluna'), 512, 0, 452, ancla='rt', sombra=(8, 14, 14, .28, '#054a5a')); L.texto('SONRÍE FUERTE', 'pop9', 256, 468, ancho=456, c='#ffffff', sombra=S(.35, 3, 6, '#065a6a'))
@d
def elowen(L):
    L.foto(R('elowen')); L.curva(1.12, 1.08, 1.22); w, h = L.W, L.H
    for x, y, r_, k in ((196, 142, 74, .85), (158, 176, 40, .6), (236, 116, 34, .6), (300, 232, 30, .5)): capa(L, F.destello(w, h, x * 2, y * 2, r_ * 2, '#fff6ea', 4, 0, k, .02))
    L.texto('Say it', 'play7', 486, 62, alto=44, ancla='rm', c='#f6e2ba', sombra=S(.5, 2, 6)); L.texto('in light', 'play7', 486, 122, alto=44, ancla='rm', c='#f6e2ba', sombra=S(.5, 2, 6)); L.velo('#07040e', 0, .8, 420, 512); L.texto('ELOWEN & VALE', 'play7', 256, 476, ancho=300, c='#f6e2ba', sep=.16)
@d
def heist(L):
    L.radial(256, 210, 420, '#1f4a42', '#122c2c', '#0a1618', '#04080a'); L.luz(256, 210, 190, '#e0a03a', .22); L.pegar(R('heist'), 256, 250, 512, sombra=(8, 14, 16, .6)); L.velo('#030607', 0, .97, 276, 386); L.pila(["THE CLOCKMAKER'S", 'HEIST'], 'bebas', 256, 340, 440, ['#ffffff', '#ffbf4a'], aire=.10, maximo=70, sombra=S(.6, 3, 8)); L.texto('EVERY SECOND COUNTS', 'bebas', 256, 490, ancho=300, c='#ffdca0', sep=.14)
@d
def tordo(L):
    """Afiche plano, a la manera de los discos viejos: luna, tordo y teclas."""
    L.degrade('#0a1f44', '#0b1a38'); L.disco(345, 196, 150, '#ffbf4a'); L.disco(345, 196, 118, '#ff8a2a'); L.disco(345, 196, 84, '#f0452e'); n = 13; X = lambda t: -20 + 552 * t; Y = lambda t, k: 372 + 34 * math.sin(t * 5.2 + .4) - (0 if k else 0)
    P = [(X(t), Y(t, 0)) for t in np.linspace(0, 1, 80)]; L.poli(P + [(540, 540), (-20, 540)], '#fff3dc')
    for i in range(n + 1): t = i / n; L.linea([(X(t), Y(t, 0)), (X(t), 540)], 3, '#0a1f44')
    for i in range(n):
        if i % 7 in (2, 6): continue
        t = (i + 1) / n; a = .021; L.poli([(X(t - a), Y(t - a, 0)), (X(t + a), Y(t + a, 0)), (X(t + a), Y(t, 0) + 66), (X(t - a), Y(t, 0) + 66)], '#0a1f44')
    c = lambda *p, m=26: [tuple(((1 - u) ** 3 * np.array(p[0]) + 3 * (1 - u) ** 2 * u * np.array(p[1]) + 3 * (1 - u) * u * u * np.array(p[2]) + u ** 3 * np.array(p[3]))) for u in np.linspace(0, 1, m)]; T = lambda Q: [(150 + x * 1.0, 60 + y * 1.0) for x, y in Q]
    cuerpo = c((250, 96), (246, 58), (196, 50), (172, 84)) + c((172, 84), (150, 128), (96, 150), (84, 214)) + c((84, 214), (76, 250), (96, 286), (132, 290)) + c((132, 290), (196, 296), (238, 250), (244, 190)) + c((244, 190), (246, 160), (238, 140), (250, 118)); L.poli(T(cuerpo), '#0b0f1c'); L.poli(T(c((104, 262), (70, 300), (28, 360), (-6, 398)) + c((22, 408), (70, 370), (120, 330), (150, 284))), '#0b0f1c'); L.poli(T(c((150, 140), (110, 176), (92, 240), (100, 300)) + c((100, 300), (150, 286), (196, 236), (200, 170)) + c((200, 170), (196, 140), (170, 130), (150, 140))), '#1d2c52')
    L.poli(T([(240, 84), (318, 66), (252, 100)]), '#ffbf4a'); L.poli(T([(246, 104), (306, 118), (242, 116)]), '#ff8a2a'); L.disco(150 + 214, 60 + 86, 9.5, '#ffbf4a'); L.disco(150 + 215, 60 + 86, 5, '#0b0f1c')
    for x, y, e in ((470, 92, 1.0), (438, 168, .75)): L.disco(x, y + 26 * e, 9 * e, '#fff3dc'); L.linea([(x + 8 * e, y + 26 * e), (x + 8 * e, y - 12 * e), (x + 24 * e, y - 4 * e)], 4 * e, '#fff3dc')
    for q in (196, 222): L.linea(T([(q - 20, 284), (q - 14, 322)]), 5, '#ff8a2a')
    L.texto('JAZZ', 'righteous', 28, 94, ancho=186, ancla='lm', c='#fff3dc'); L.texto('TORDO', 'righteous', 28, 186, ancho=150, ancla='lm', c='#ffbf4a'); L.texto('CLUB', 'righteous', 28, 232, ancho=110, ancla='lm', c='#ffbf4a'); L.grano(3)
@d
def sirena(L):
    L.foto(R('sirena')); L.curva(1.12, 1.14, 1.20); L.luz(256, 350, 200, '#ff9ac0', .16); L.velo('#02222c', .72, 0, 0, 220); L.pila(['LA SIRENA', 'DE TUL'], 'abril', 256, 34, 420, '#ffd9e4', aire=.17, maximo=66, sombra=S(.5, 3, 8, '#01161e')); L.velo('#01161e', 0, .85, 430, 512); L.texto('EL MUSICAL', 'abril', 256, 478, ancho=236, c='#ffffff', sep=.06)
@d
def bramble(L):
    L.radial(230, 260, 460, '#ff5a3a', '#e0242e', '#b0122a', '#6a081e'); L.rayos(230, 270, 13, '#ffb03a', .16, r=560); L.texto('LOUDER', 'oswaldn', 256, 96, ancho=470, c='#ffe6c0'); L.pegar(R('bramble'), 250, 262, 512, sombra=(12, 20, 18, .5, '#2a0008')); L.texto('IN PERSON', 'oswaldn', 492, 404, ancho=164, ancla='rm', c='#ffe6c0', sombra=S(.4, 3, 6, '#2a0008')); L.texto('BRAMBLE GUITARS', 'oswaldn', 492, 466, ancho=164, ancla='rm', c='#ffffff', sep=.04)
@d
def pulgarcito(L):
    L.degrade('#1a1048', '#4a1a78', '#b8387a', '#ff7a4a', '#ffb45a'); [L.disco(x, y, L.azar.choice((.8, 1.1, 1.7)), '#ffffff', L.azar.uniform(.3, .9)) for x, y in ((L.azar.uniform(4, 508), L.azar.uniform(4, 250)) for _ in range(90)) if x > 204 or not 18 < y < 62]; L.disco(396, 120, 128, '#ff9a5a', .35, difuso=18); L.pegar(R('marte'), 396, 120, 236); L.pegar(alargar(R('pulgarcito'), .08), 236 + 512 * .04, 262, 512 * 1.08, sombra=(8, 14, 16, .3, '#2a0a3a')); L.velo('#2a0a3a', 0, .55, 380, 512); L.texto('HOY EL PATIO,', 'lilita', 24, 408, alto=34, ancla='lm', c='#ffffff', borde=(4, '#3a0f4a'), sombra=S(.4, 3, 5)); L.texto('MAÑANA MARTE', 'lilita', 256, 466, ancho=464, c='#ffd23a', borde=(5, '#3a0f4a'), sombra=S(.4, 4, 5)); L.texto('PULGARCITO', 'lilita', 24, 40, ancho=170, ancla='lm', c='#ffffff')
@d
def alpacon(L):
    L.radial(256, 250, 440, '#f08a5a', '#d8623e', '#b8452c', '#8a2c1e'); L.pegar(orillas(R('alpacon')), 256, 512 - 22, 420, ancla='cb'); L.texto('ABRÍGATE BONITO', 'play9', 256, 52, ancho=460, c='#fff1da', sombra=S(.3, 3, 6, '#5a1408')); L.velo('#6a1c10', 0, .8, 440, 512); L.texto('ALPACÓN', 'play9', 256, 482, ancho=170, c='#fff1da', sep=.12)
@d
def lodge(L):
    L.foto(R('lodge')); L.curva(1.10, 1.14, 1.12); L.barra(84, 165, 199, 213, '#1f1a1a', 4); L.barra(99, 227, 195, 262, '#1f1a1a', 4); neon(L, 'LUNAR', 'bebas', 141, 189, '#ff3a5a', alto=33, fuerza=.9, sep=.07); neon(L, 'LODGE', 'bebas', 147, 244.5, '#ffb52a', alto=26, fuerza=.8, sep=.07); L.velo('#06070c', 0, .8, 390, 480); L.pila(['LOW GRAVITY.', 'FREE BREAKFAST.'], 'fjalla', 256, 416, 440, ['#ffffff', '#ffd27a'], aire=.18, maximo=38, sombra=S(.6, 2, 6))
@d
def saturno(L):
    L.radial(256, 236, 420, '#8a1ae0', '#4a0c9a', '#22064e', '#0c0222'); L.rayos(256, 236, 18, '#ff5ad0', .22, r=520); L.luz(256, 236, 190, '#ff5ad0', .30); [L.disco(L.azar.uniform(4, 508), L.azar.uniform(4, 508), L.azar.choice((.8, 1.2, 2.0)), '#ffd0ff', L.azar.uniform(.3, .9)) for _ in range(110)]; L.pegar(R('saturno'), 256, 226, 560, sombra=(0, 14, 20, .4, '#0a0020')); L.bloom(205, 7, .5); neon(L, 'DISCO', 'monoton', 256, 440, '#ff4ac8', ancho=420, fuerza=1.0); neon(L, 'SATURNO', 'righteous', 256, 46, '#35d8ff', ancho=230, fuerza=.8)
@d
def mochi(L):
    L.foto(R('mochi')); L.curva(1.08, 1.12, 1.04); L.texto('もちもち、', 'jasans', 30, 62, alto=48, ancla='lm', c='#a3204a', idioma='ja'); L.texto('しあわせ。', 'jasans', 482, 128, alto=48, ancla='rm', c='#a3204a', idioma='ja'); L.barra(300, 430, 492, 482, '#a3204a', 26); L.texto('もちづき堂', 'jasans', 396, 456, ancho=156, c='#ffffff', idioma='ja')
@d
def purin(L):
    L.radial(256, 300, 420, '#fff0a0', '#ffdc4a', '#ffc21a', '#f5a30a'); L.disco(256, 300, 200, '#ffffff', .28); L.pegar(R('purin'), 256, 512 + 16, 452, ancla='cb', sombra=(0, 12, 14, .25, '#8a4a00')); L.columna('ぷるるん、', 'jasans', 74, 34, 52, '#7a2a08'); L.columna('プリン。', 'jasans', 440, 34, 58, '#e0341a'); L.texto('たまごのおうち', 'jasans', 256, 488, alto=24, c='#7a2a08', idioma='ja', sep=.06)
@d
def baozi(L):
    L.radial(290, 260, 440, '#ff6a3a', '#ec3a1c', '#c81e14', '#8a0c0c'); L.disco(300, 268, 196, '#ffcf5a', .20); L.pegar(R('baozi'), 298, 256, 512, sombra=(6, 14, 16, .35, '#4a0400')); L.columna('趁热吃！', 'zhsans', 72, 40, 80, '#fff0c8', 'zh', sombra=S(.35, 4, 6, '#4a0400')); L.texto('胖云包子', 'zhsans', 26, 470, alto=36, ancla='lm', c='#ffd23a', idioma='zh', sombra=S(.35, 3, 5, '#4a0400'))
@d
def basak(L):
    L.radial(256, 250, 420, '#ffe66a', '#ffc81f', '#ffab0a', '#f08a00'); L.rayos(256, 260, 14, '#fff3a8', .25, r=560); L.pegar(R('basak'), 262, 226, 512, sombra=(8, 16, 16, .32, '#7a3000')); L.texto('오늘은 치킨!', 'kosans', 256, 448, ancho=440, c='#c8140e', borde=(7, '#ffffff'), sombra=S(.35, 5, 5, '#6a2000'), idioma='ko'); L.barra(18, 18, 176, 66, '#c8140e', 24); L.texto('바삭통닭', 'kosans', 97, 42, ancho=116, c='#ffffff', idioma='ko')
@d
def palomette(L):
    L.foto(R('palomette')); L.curva(1.08, 1.12, 1.03); L.texto('Palomette', 'pacifico', 26, 58, ancho=250, ancla='lm', c='#6a2c10'); L.texto('CAFÉ · CROISSANT', 'mont9', 256, 478, ancho=400, c='#6a2c10', sep=.04)
@d
def aquarium(L):
    L.radial(330, 200, 480, '#5ad0ff', '#1a96dc', '#0b62ac', '#063a78'); [L.disco(x, y, r_, '#ffffff', .16, borde=2.2) for x, y, r_ in ((486, 60, 16), (462, 104, 9), (500, 150, 12), (470, 300, 8), (492, 356, 15), (40, 470, 10), (212, 40, 7), (226, 452, 12))]; L.rayos(330, -120, 11, '#bff0ff', .14, r=760); L.pegar(R('aquarium'), 348, 512 + 24, 470, ancla='cb', sombra=(8, 12, 14, .35, '#03224a')); L.pila(['DRESS', 'FORMAL.', 'BRING', 'FISH.'], 'pop9', 26, 40, 184, ['#ffffff', '#ffffff', '#ffd23a', '#ffd23a'], aire=.20, ancla='l', maximo=56, sombra=S(.35, 3, 6, '#03305e')); L.velo('#042a58', 0, .75, 440, 512); L.texto('HARBOR CITY AQUARIUM', 'pop8', 256, 484, ancho=420, c='#ffffff', sep=.04)
@d
def vaiven(L):
    L.foto(R('vaiven'), .5, .5, 1.0); L.curva(1.10, 1.10, 1.16); L.velo('#0c0804', 0, .88, 380, 480); L.texto('TODO A SU TIEMPO', 'play9', 256, 462, ancho=450, c='#ffe2ae', sombra=S(.6, 3, 8))
@d
def pebblepack(L):
    L.radial(256, 280, 430, '#9af0d8', '#4fcdb4', '#22a08c', '#127868'); L.disco(256, 296, 196, '#ffffff', .22); L.pegar(R('pebblepack'), 256, 512 + 34, 500, ancla='cb', sombra=(8, 14, 14, .3, '#06443a')); letras(L, 'CARRY ON,', 'lilita', 190, 52, 300, ['#ffffff'], (5, '#0c5a4e'), giro=3); letras(L, 'KID', 'lilita', 420, 52, 108, ['#ffd23a'], (5, '#0c5a4e'), giro=5); L.texto('PEBBLEPACK', 'lilita', 256, 488, ancho=200, c='#ffffff', sombra=S(.4, 2, 5, '#06443a'))

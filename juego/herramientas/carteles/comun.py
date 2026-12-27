"""Base comun de los carteles: carpetas, tipografias, letras y campo de distancia.

Las tipografias NO estan en el repo (todas son de licencia abierta, ver mas abajo). Se buscan en:
  CARTELES_LATINAS  carpeta con los .ttf de Google Fonts (anton-latin-400-normal.ttf, ...)
  CARTELES_NOTO     carpeta .../usr/share/fonts de los paquetes fonts-noto-* y fonts-montserrat de Debian
  CARTELES_TMP      carpeta de trabajo (renders e intermedios)"""
import functools, math, os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, '..', '..'))
_BASE = '/tmp/claude-0/s/832086539575/scratchpad'
LATINAS = os.environ.get('CARTELES_LATINAS', _BASE + '/dl/fuentes2/ttf')
NOTO = os.environ.get('CARTELES_NOTO', _BASE + '/dl/fuentes2/x_deb/usr/share/fonts')
TMP = os.environ.get('CARTELES_TMP', _BASE + '/carteles')
SALIDA = os.path.join(RAIZ, 'datos', 'texturas', 'carteles')

# clave corta: (archivo, indice dentro del .ttc)
_L = lambda n: (os.path.join(LATINAS, n + '-normal.ttf'), 0)
_N = lambda n, i=0: (os.path.join(NOTO, n), i)
FUENTES = {
    'anton': _L('anton-latin-400'), 'bebas': _L('bebas-neue-latin-400'), 'oswald': _L('oswald-latin-400'), 'oswaldn': _L('oswald-latin-700'), 'fjalla': _L('fjalla-one-latin-400'),
    'mont': _L('montserrat-latin-400'), 'mont7': _L('montserrat-latin-700'), 'mont8': _L('montserrat-latin-800'), 'mont9': _L('montserrat-latin-900'),
    'pop': _L('poppins-latin-400'), 'pop7': _L('poppins-latin-700'), 'pop8': _L('poppins-latin-800'), 'pop9': _L('poppins-latin-900'),
    'play': _L('playfair-display-latin-400'), 'play7': _L('playfair-display-latin-700'), 'play8': _L('playfair-display-latin-800'), 'play9': _L('playfair-display-latin-900'),
    'abril': _L('abril-fatface-latin-400'), 'pacifico': _L('pacifico-latin-400'), 'satisfy': _L('satisfy-latin-400'), 'sedgwick': _L('sedgwick-ave-latin-400'), 'shrikhand': _L('shrikhand-latin-400'),
    'righteous': _L('righteous-latin-400'), 'monoton': _L('monoton-latin-400'), 'lilita': _L('lilita-one-latin-400'),
    'passion': _L('passion-one-latin-400'), 'passion7': _L('passion-one-latin-700'), 'passion9': _L('passion-one-latin-900'),
    # cirilico (Montserrat completa y Noto)
    'montc7': _N('truetype/montserrat/Montserrat-Bold.ttf'), 'montc9': _N('truetype/montserrat/Montserrat-Black.ttf'), 'monta8': _N('truetype/montserrat/MontserratAlternates-ExtraBold.ttf'),
    'nsans': _N('truetype/noto/NotoSans-Bold.ttf'), 'nsansi': _N('truetype/noto/NotoSans-BoldItalic.ttf'), 'nserif': _N('truetype/noto/NotoSerif-Bold.ttf'), 'nserifi': _N('truetype/noto/NotoSerif-BoldItalic.ttf'),
    'ndisp': _N('truetype/noto/NotoSansDisplay-Bold.ttf'), 'nsdisp': _N('truetype/noto/NotoSerifDisplay-Bold.ttf'), 'nsdispi': _N('truetype/noto/NotoSerifDisplay-BoldItalic.ttf'),
    'arsans': _N('truetype/noto/NotoSansArabic-Bold.ttf'), 'arkufi': _N('truetype/noto/NotoKufiArabic-Bold.ttf'), 'arnaskh': _N('truetype/noto/NotoNaskhArabic-Bold.ttf'),
    'desans': _N('truetype/noto/NotoSansDevanagari-Bold.ttf'), 'deserif': _N('truetype/noto/NotoSerifDevanagari-Bold.ttf'), 'desansr': _N('truetype/noto/NotoSansDevanagari-Regular.ttf'),
    'jasans': _N('opentype/noto/NotoSansCJK-Bold.ttc', 0), 'jaserif': _N('opentype/noto/NotoSerifCJK-Bold.ttc', 0), 'jafina': _N('opentype/noto/NotoSansCJK-Regular.ttc', 0),
    'kosans': _N('opentype/noto/NotoSansCJK-Bold.ttc', 1), 'koserif': _N('opentype/noto/NotoSerifCJK-Bold.ttc', 1), 'kofina': _N('opentype/noto/NotoSansCJK-Regular.ttc', 1),
    'zhsans': _N('opentype/noto/NotoSansCJK-Bold.ttc', 2), 'zhserif': _N('opentype/noto/NotoSerifCJK-Bold.ttc', 2), 'zhfina': _N('opentype/noto/NotoSansCJK-Regular.ttc', 2)}
# nombre para los creditos de cada archivo usado
FAMILIA = {'anton': 'Anton', 'bebas': 'Bebas Neue', 'oswald': 'Oswald', 'fjalla': 'Fjalla One', 'mont': 'Montserrat', 'pop': 'Poppins', 'play': 'Playfair Display', 'abril': 'Abril Fatface', 'pacifico': 'Pacifico', 'satisfy': 'Satisfy',
           'sedgwick': 'Sedgwick Ave', 'shrikhand': 'Shrikhand', 'righteous': 'Righteous', 'monoton': 'Monoton', 'lilita': 'Lilita One', 'passion': 'Passion One', 'monta': 'Montserrat Alternates', 'nsans': 'Noto Sans', 'nserif': 'Noto Serif',
           'ndisp': 'Noto Sans Display', 'nsdisp': 'Noto Serif Display', 'arsans': 'Noto Sans Arabic', 'arkufi': 'Noto Kufi Arabic', 'arnaskh': 'Noto Naskh Arabic', 'desans': 'Noto Sans Devanagari', 'deserif': 'Noto Serif Devanagari',
           'jasans': 'Noto Sans CJK', 'jaserif': 'Noto Serif CJK', 'jafina': 'Noto Sans CJK', 'kosans': 'Noto Sans CJK', 'koserif': 'Noto Serif CJK', 'kofina': 'Noto Sans CJK', 'zhsans': 'Noto Sans CJK', 'zhserif': 'Noto Serif CJK', 'zhfina': 'Noto Sans CJK'}
USADAS = set()
def familia(k):
    while k and k not in FAMILIA: k = k[:-1]
    return FAMILIA.get(k, '?')

@functools.lru_cache(maxsize=512)
def fuente(k, tam):
    USADAS.add(familia(k)); f, i = FUENTES[k]; return ImageFont.truetype(f, tam, index=i, layout_engine=ImageFont.Layout.RAQM)
IDIOMA_RAQM = {'ar': dict(direction='rtl', language='ar'), 'hi': dict(language='hi'), 'ja': dict(language='ja'), 'zh': dict(language='zh-Hans'), 'ko': dict(language='ko'), 'ru': dict(language='ru')}

def tinta(txt, k, tam, sep=0.0, idioma=None):
    """Mascara L recortada a la tinta del texto. sep: espacio extra entre letras, en proporcion del tamano (solo escrituras sin ligaduras)."""
    f = fuente(k, tam); ex = IDIOMA_RAQM.get(idioma, {})
    if sep and idioma not in ('ar', 'hi'):
        x = 0; pos = []
        for i, c in enumerate(txt): pos.append(x); x += (f.getlength(txt[i:i + 2]) - f.getlength(txt[i + 1:i + 2]) if i + 1 < len(txt) else f.getlength(c)) + sep * tam
        im = Image.new('L', (int(x + tam * 2), int(tam * 2.6)), 0); d = ImageDraw.Draw(im)
        for c, p in zip(txt, pos): g = Image.new('L', im.size, 0); ImageDraw.Draw(g).text((p + tam * .6, tam * .6), c, font=f, fill=255); im = ImageChops.lighter(im, g)
    else: b = f.getbbox(txt, **ex); im = Image.new('L', (b[2] - b[0] + tam, b[3] - b[1] + tam), 0); ImageDraw.Draw(im).text((tam // 2 - b[0], tam // 2 - b[1]), txt, font=f, fill=255, **ex)
    return im.crop(im.getbbox())

def campo(dentro, escala, alcance=10.0, engorde=0.0):
    """Campo de distancia de 8 bits a partir de una mascara grande (True = letra). escala = pixeles grandes por pixel final.
    128 = borde, +127 adentro y -128 afuera a 'alcance' pixeles finales. engorde: corre el borde hacia afuera (pixeles finales)."""
    from scipy.ndimage import distance_transform_edt as edt
    d = np.where(dentro, edt(dentro) - .5, .5 - edt(~dentro)) / escala + engorde
    h, w = d.shape; d = d[:h // escala * escala, :w // escala * escala].reshape(h // escala, escala, w // escala, escala).mean((1, 3))
    return np.clip(np.round(128 + d / alcance * 127), 0, 255).astype('u1')

def redondear(m, r):
    """Redondea las esquinas de una mascara L grande sin moverla de lugar (difumina y corta al medio)."""
    return m.filter(ImageFilter.GaussianBlur(r)).point(lambda v: 255 if v > 127 else 0)

def lineal(h): return tuple(int(h.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))
def hexa(c): return '#%02x%02x%02x' % tuple(int(round(min(255, max(0, v)))) for v in c[:3])

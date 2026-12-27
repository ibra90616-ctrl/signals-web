"""Agrega a las letras del juego los signos de todos los idiomas que se escriben con el alfabeto latino (polaco, turco, rumano, checo, vietnamita...),
para que los nombres de ciudades y calles del mundo entero se lean bien. Quita lo que el motor no usa (instrucciones de encaje en pixeles).

Uso: python3 herramientas/letras.py <carpeta con los .woff2 de @fontsource/barlow y barlow-condensed> [carpeta de fuentes]
Barlow: Copyright 2017 The Barlow Project Authors, SIL Open Font License 1.1."""
import copy, os, sys, unicodedata
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.ttProgram import Program

ORI = sys.argv[1]; SAL = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'datos', 'fuentes')
CUALES = {'barlow_regular': ('barlow', 400), 'barlow_media': ('barlow', 500), 'barlow_semi': ('barlow', 600), 'barlow_negrita': ('barlow', 700), 'barlowc_media': ('barlow-condensed', 500), 'barlowc_semi': ('barlow-condensed', 600), 'barlowc_negrita': ('barlow-condensed', 700)}
# Letras que la fuente no dibuja y aparecen en nombres de lugares: se muestra la letra sin el signo
SUELTAS = 'ḩḨẖẕḑḐţŢṭṬḥḤḏḎṣṢṯṮṟṞḍḌẔṉṅṄḯǫḳḲḵḴħĦəƏṁṀġĠċĊẏẎḱḰṃṂṛṚḷḶḻḺḇḆṇṆẇẆẋẊǵǴǧǦǩǨǒǑǎǍǐǏǔǓǥǤŧŦʼ'
OTRA = {'ħ': 'h', 'Ħ': 'H', 'ə': 'e', 'Ə': 'E', 'ǥ': 'g', 'Ǥ': 'G', 'ŧ': 't', 'Ŧ': 'T', 'ʼ': "'"}

def firma(g):
    if g.isComposite() or g.numberOfContours <= 0: return None
    return (tuple(map(tuple, g.coordinates)), tuple(g.endPtsOfContours))

for nombre, (fam, peso) in CUALES.items():
    ruta = os.path.join(SAL, nombre + '.ttf'); antes = os.path.getsize(ruta); F = TTFont(ruta); G = F['glyf']; H = F['hmtx']; orden = list(F.getGlyphOrder()); hay = {firma(G[n]): n for n in orden if firma(G[n])}; mapa = dict(F.getBestCmap()); nuevas = 0
    for sub in ('latin', 'latin-ext', 'vietnamese'):
        f = TTFont(os.path.join(ORI, f'{fam}-{sub}-{peso}-normal.woff2')); g = f['glyf']; h = f['hmtx']; puesto = {}
        def trae(n):
            if n in puesto: return puesto[n]
            x = g[n]
            if x.isComposite():
                y = copy.deepcopy(x)
                for c in y.components: c.glyphName = trae(c.glyphName)
            else:
                k = firma(x)
                if k in hay: puesto[n] = hay[k]; return hay[k]
                y = copy.deepcopy(x)
            m = 'x%04d' % len(orden); orden.append(m); G.glyphs[m] = y; H.metrics[m] = h.metrics[n]; puesto[n] = m
            if not y.isComposite() and firma(y): hay[firma(y)] = m
            return m
        for cp, n in sorted(f.getBestCmap().items()):
            if cp in mapa or not (0x100 <= cp < 0x250 or 0x1E00 <= cp < 0x1F00 or cp in (0x2018, 0x2019, 0x201C, 0x201D, 0x2013, 0x2014, 0x2026)): continue
            mapa[cp] = trae(n); nuevas += 1
    for l in SUELTAS:
        b = OTRA.get(l) or unicodedata.normalize('NFD', l)[0]
        if ord(l) not in mapa and ord(b) in mapa: mapa[ord(l)] = mapa[ord(b)]; nuevas += 1
    F.setGlyphOrder(orden); G.glyphOrder = orden
    for n in orden:
        x = G[n]
        if x.isComposite():
            if hasattr(x, 'program'): del x.program
            for c in x.components: c.flags &= ~0x0100   # WE_HAVE_INSTRUCTIONS
        elif x.numberOfContours > 0: x.program = Program(); x.program.fromBytecode([])
    for t in ('fpgm', 'prep', 'cvt ', 'gasp', 'GSUB', 'GDEF', 'DSIG', 'hdmx', 'VDMX', 'LTSH'):
        if t in F: del F[t]
    for t in F['cmap'].tables:
        if t.isUnicode(): t.cmap = dict(mapa)
    F['cmap'].tables = [t for t in F['cmap'].tables if t.isUnicode()]; F['post'].formatType = 3.0; F['maxp'].numGlyphs = len(orden)
    F.save(ruta); v = TTFont(ruta); print(f'{nombre}: {nuevas} letras nuevas, {len(v.getBestCmap())} en total, {antes} -> {os.path.getsize(ruta)} bytes')

"""Escenas de bebidas: gaseosas, cafe, te, jugo."""
from estudio import *
from etiquetas import archivo, rodaja
from tomas import toma
from estudio import _obj

# ---------------------------------------------------------------- gaseosas
def lata(etiq, m_tapa=None, metal=.55):
    al = m_tapa or acero(.22, '#e3e6ea'); L = Mat('#ffffff', rug=.26, metal=metal); L.pintar(L.imagen(archivo(etiq)).outputs[0]); fondo = [(0, .10), (.30, .085), (.44, .03), (.475, 0), (.50, 0), (.525, .012)] + curva2([(.525, .012), (.60, .075), (.65, .15), (.66, .22)], 6)[1:]
    cu = curva2([(.66, .20), (.66, .25)], 2) + [(.66, .22 + 1.80 * i / 20) for i in range(1, 21)] + curva2([(.66, 2.02), (.652, 2.07), (.60, 2.155), (.565, 2.20)], 6)[1:]
    tapa = curva2([(.565, 2.20), (.563, 2.215), (.585, 2.235), (.588, 2.262), (.572, 2.278), (.553, 2.268), (.546, 2.235), (.528, 2.165), (.508, 2.150), (.492, 2.165), (.485, 2.19), (.46, 2.20)], 6) + [(.2, 2.20), (0, 2.20)]
    A = [torno(fondo, al), torno(cu, L, 128), torno(tapa, al, 128)]
    E = [(.17 * math.cos(a) * (1 if math.cos(a) < 0 else 1.0), .12 * math.sin(a)) for a in [TAU * i / 48 for i in range(48)]]; O = [(-.09 + .055 * math.cos(a), .062 * math.sin(a)) for a in [TAU * i / 32 for i in range(32)]]
    A.append(lamina([[(x * 1.35 - .02, y) for x, y in E], O], .022, al, .008, pos=(-.03, 0, 2.225))); A.append(cil(.045, .03, al, (.12, 0, 2.21), b=.01)); A.append(lamina([[(.23 + .20 * math.cos(a), .15 * math.sin(a)) for a in [TAU * i / 48 for i in range(48)]]], .006, al, .003, pos=(0, 0, 2.202))); return A
def naranja(r, m, pos, giro=(0, 0, 0), semilla=1): o = esfera(r, m, pos, (1, 1, .94), giro, 64); return o
def m_naranja(c='#ff8412', c2='#ff6a00'): m = Mat(c, rug=.33, barniz=.35, barniz_rug=.25, sss=.12, sss_r=(1, .4, .1), sss_e=.12); m.relieve(m.celdas(26), -.35, .012); m.pintar(m.mezcla(m.rango(m.ruido(1.6, 3), .35, .7), c, c2)); return m
def m_rodaja(n, **k):
    f = f'{ETIQ}/rodaja_{n}.png'; os.makedirs(ETIQ, exist_ok=True); rodaja(1024, **k).save(f); m = Mat('#ffffff', rug=.16, barniz=.6, barniz_rug=.05, sss=.35, sss_r=(1, .5, .15), sss_e=.10); i = m.imagen(f, 'Object', esc=(.5, .5, .5)); i.extension = 'EXTEND'; mp = i.inputs['Vector'].links[0].from_node; mp.inputs['Location'].default_value = (.5, .5, .5); m.pintar(i.outputs[0]); m.relieve(i.outputs[0], .5, .02); return m
def rodaja3d(r, m, m_c, pos, giro, esp=.16):
    """Rodaja con cascara: las dos caras con la foto de la pulpa y el canto con la cascara."""
    o = torno([(0, -esp / 2), (.965, -esp / 2), (1, -esp / 2 + .03), (1, esp / 2 - .03), (.965, esp / 2), (0, esp / 2)], [m, m_c], 96, 30, mi=[0, 1, 1, 1, 0]); o.location = pos; o.rotation_euler = rad(*giro); o.scale = (r,) * 3; return o
@toma
def frutonga():
    escena(640, 1280, 80); A = lata('lata_frutonga'); g = grupo(A, (0, 0, -1.12), (0, 0, 0)); e = grupo([g], (0, 0, 0), (10, 13, -4)); bpy.context.view_layer.update(); ag = vidrio(ior=1.33); gotas(A[1], 520, .006, .032, ag, 3, .5, lambda p, n: n.y < .35)
    mn = m_naranja(); mr = m_rodaja('naranja'); mc = m_naranja('#ff8a14')
    naranja(.62, mn, (-1.0, .9, -1.25)); naranja(.5, mn, (1.12, 1.3, .95), (30, 20, 0)); rodaja3d(.56, mr, mc, (.92, -.35, -1.32), (62, 24, 10)); rodaja3d(.50, mr, mc, (-1.02, .3, .95), (75, -24, 0)); rodaja3d(.33, mr, mc, (.98, .4, 1.95), (120, 40, 10))
    ho = Mat('#2f9a2a', rug=.35, barniz=.4, sss=.2, sss_r=(.4, 1, .2))
    for p, gi, l in (((-.55, .8, -.72), (20, 10, 150), .62), ((-1.25, .75, -.70), (30, -20, 60), .5), ((1.25, 1.1, 1.42), (10, 20, 30), .5)): hoja3d(l, ho, p, gi)
    jugo = Mat('#ff8a10', rug=.03, trans=.55, ior=1.36, barniz=1, sss=.2, sss_r=(1, .4, .1)); rg = np.random.default_rng(5); P = []
    for i in range(46): a = rg.random() * TAU; q = rg.random(); R = .95 + q * .75; P.append((R * math.cos(a), .25 + .5 * R * math.sin(a), -1.55 + 2.9 * rg.random(), .02 + .075 * rg.random() ** 3))
    for x, y, z, r in P: esfera(r, jugo, (x, y, z), (1, 1, 1 + .5 * rg.random()), (rg.random() * 60, rg.random() * 60, 0), 20)
    mundo('#ffe2b0', '#ff8a30', .42); panel((-3.2, -3.2, 2.6), (0, 0, 0), (1.6, 3.6), 190, '#fff6ea'); panel((3.4, -1.4, .6), (0, 0, 0), (.7, 4.2), 120, '#ffe3c0'); panel((.6, 3.6, 3.4), (0, 0, .2), (4, 2), 230, '#fff1c8'); panel((0, -4, -3), (0, 0, -.5), (3, 1), 60, '#ffb070'); camara((0, -9.4, .25), (0, 0, .02), 88)
def hoja3d(l, m, pos, giro, ancho=.36):
    V, F = [], []; n, k = 14, 6
    for i in range(n + 1):
        t = i / n; w = ancho * l * math.sin(math.pi * min(t ** .75, 1)) + 1e-4
        for j in range(k + 1): v = (j / k - .5) * 2; V.append((t * l, v * w * .5, .22 * l * math.sin(t * 2.6) * .6 + abs(v) * w * .22))
    for i in range(n):
        for j in range(k): a = i * (k + 1) + j; F.append((a, a + 1, a + k + 2, a + k + 1))
    o = malla('hoja', V, F, m, ang=180); mod(o, 'SOLIDIFY', thickness=.008 * l); sub(o, 1); o.location = pos; o.rotation_euler = rad(*giro); return o


def salpicado(m, n, caja0, caja1, r0=.015, r1=.08, semilla=5, estira=.5):
    rg = np.random.default_rng(semilla); R = []
    for i in range(n): p = [caja0[k] + (caja1[k] - caja0[k]) * rg.random() for k in range(3)]; R.append(esfera(r0 + (r1 - r0) * rg.random() ** 3, m, p, (1, 1, 1 + estira * rg.random()), (rg.random() * 90, rg.random() * 90, 0), 20))
    return R
@toma
def limeboom():
    """Lata alta parada en hielo, con rodajas de lima."""
    escena(640, 1280, 88); A = lata('lata_limeboom', metal=.5); g = grupo(A, (0, 0, -1.55), (0, 0, 4), (.86, .86, 1.22)); bpy.context.view_layer.update(); ag = vidrio(ior=1.33); gotas(A[1], 620, .006, .036, ag, 8, .5, lambda p, n: n.y < .35)
    h = vidrio('#e9fff2', ior=1.31); rg = np.random.default_rng(3)
    for i, (x, y, z, l) in enumerate(((-.95, -.35, -1.62, .62), (.95, -.25, -1.60, .60), (-.42, -.95, -1.75, .56), (.40, -1.0, -1.72, .58), (-1.45, .35, -1.5, .66), (1.5, .4, -1.55, .64), (0, -.72, -1.98, .6), (-1.05, .5, -1.1, .55), (1.05, .6, -1.12, .55), (-.75, -.75, -2.2, .7), (.8, -.8, -2.2, .7), (-1.6, -.4, -2.1, .7), (1.65, -.45, -2.1, .7), (0, -1.5, -2.35, .7), (-.6, -1.6, -2.3, .6), (.7, -1.6, -2.3, .6), (-1.35, -1.2, -2.35, .6), (1.4, -1.2, -2.3, .6))): hielo(l, h, (x, y, z), tuple(rg.random(3) * 90), i + 1)
    mr = m_rodaja('lima', cascara='#2f8f12', blanco='#eefbd0', pulpa='#c3ea4a', oscuro='#7cc41c', gajos=9, semilla=4); mc = Mat('#3b9a14', rug=.3, barniz=.4, sss=.1, sss_r=(.4, 1, .1)); mc.relieve(mc.celdas(24), -.3, .012)
    rodaja3d(.42, mr, mc, (-.98, -.55, -1.02), (78, 14, -24)); rodaja3d(.38, mr, mc, (1.02, -.62, -1.16), (70, -20, 26)); rodaja3d(.33, mr, mc, (.18, -1.35, -1.80), (58, 8, 0)); esfera(.44, mc, (1.22, .5, -.62), (1, 1, 1.14), (20, 40, 0), 64)
    mundo('#d8ffe8', '#0a7a44', .55); panel((-3.2, -3.0, 2.2), (0, 0, -.2), (1.2, 4), 190, '#f4fff8'); panel((3.2, -1.6, .8), (0, 0, -.2), (.6, 4.4), 130, '#dcffd0'); panel((0, 3.4, 2.6), (0, 0, -.4), (5, 2), 330, '#d6ff9a'); camara((0, -10, .35), (0, 0, -.42), 80, fstop=5, foco=(0, -.6, 0))

def vaso(r0, r1, h, m, esp=.03, borde=.045, base=.05):
    """Vaso conico transparente con borde redondo."""
    P = [(0, 0), (r0 - .06, 0)] + curva2([(r0 - .06, 0), (r0 - .012, .012), (r0, .06)], 6)[1:] + [(r0 + (r1 - r0) * t, .06 + (h - .06) * t) for t in (.25, .5, .75, 1)] + [(r1 + borde * .5 + borde * .5 * math.cos(a), h + borde * .5 * math.sin(a)) for a in [-math.pi / 2 + math.pi * i / 10 for i in range(11)]] + [(r1 - esp, h + .01)] + [(r0 + (r1 - r0) * t - esp, .06 + (h - .06) * t) for t in (.75, .5, .25, .02)] + [(r0 - .09, base), (0, base)]; return torno(P, m, 128, 35)
def bebida(r0, r1, h0, h1, H, m, esp=.032, menisco=.02):
    """Liquido que llena un vaso conico entre h0 y h1 (H = alto del vaso)."""
    R = lambda z: r0 + (r1 - r0) * (z - .06) / (H - .06) - esp - .004; P = [(0, h0), (R(h0) - .05, h0), (R(h0) - .01, h0 + .02), (R(h0 + .05), h0 + .05)] + [(R(h0 + (h1 - h0) * t), h0 + (h1 - h0) * t) for t in (.2, .35, .5, .65, .8, .92)] + [(R(h1), h1 + menisco), (R(h1) - .03, h1), (0, h1)]; return torno(P, m, 128, 30)
def calco_cono(f, r0, r1, z0, z1, ancho, m=None, sep=.006):
    """Dibujo con alfa pegado al frente (-Y) de un cono. ancho en grados."""
    m = m or Mat('#ffffff', rug=.4); i = m.imagen(f); m.pintar(i.outputs[0]); m.pon('Alpha', i.outputs[1]); a = math.radians(ancho) / 2; o = torno([(r0 + (r1 - r0) * t / 8 + sep, z0 + (z1 - z0) * t / 8) for t in range(9)], m, 64, 180, (-math.pi / 2 - a, -math.pi / 2 + a)); o.visible_shadow = False; return o
@toma
def kremoka():
    """Cafe con leche helado en vaso transparente."""
    escena(640, 1280, 96, transp=False, rebotes=12); H = 2.5; v = vaso(.60, .84, H, vidrio('#ffffff', ior=1.25)); c = Mat('#8a5a34', rug=.12, sss=.5, sss_r=(1, .6, .35), sss_e=.2, barniz=.5); n = c.ruido(1.5, 5, .6, estira=(1, 1, .55), dist=1.6); z = c.N.new('ShaderNodeSeparateXYZ'); c.K.new(c.coord(), z.inputs[0]); t = c.cuenta('ADD', c.rango(z.outputs[2], .3, 2.2), c.rango(n, .3, .7, -.34, .34)); c.pintar(c.rampa(t, (-.0, '#f3dfc4'), (.16, '#dcb184'), (.30, '#a8683a'), (.48, '#6a3518'), (.80, '#35160a'))); b = bebida(.60, .84, .055, 2.02, H, c)
    h = vidrio('#fff4e6', ior=1.31); A = [v, b]
    for i, (x, y, zz, l, g) in enumerate(((-.30, -.32, 2.10, .40, (20, 30, 10)), (.28, -.36, 2.12, .40, (40, 10, 50)), (0, .18, 2.16, .42, (15, 40, 70)), (-.42, .18, 2.10, .38, (60, 20, 30)), (.42, .2, 2.08, .38, (10, 60, 20)), (.02, -.40, 2.32, .34, (35, 25, 60)))): A.append(hielo(l, h, (x, y, zz), g, i + 3))
    A.append(tubo([(.18, .1, .5), (.30, .12, 2.4), (.40, .14, 3.55)], .062, Mat('#2a1710', rug=.3, barniz=.5), suave=False)); A.append(calco_cono(archivo('vaso_kremoka'), .60 + .24 * .22, .60 + .24 * .74, H * .22, H * .74, 104)); g = grupo(A, (0, 0, -1.55), (0, 0, 0)); bpy.context.view_layer.update(); gotas(v, 420, .006, .034, vidrio(ior=1.33), 4, .5, lambda p, n: n.y < .3 and n.length > 0 and p.y < 0 and (p.x ** 2 + p.y ** 2) > .33 and p.z < .85)
    gr = m_grano(); rg = np.random.default_rng(6)
    for i in range(54): a = rg.random() * TAU; q = 1.0 + 1.4 * rg.random(); grano_cafe(.24, gr, (q * math.cos(a), q * math.sin(a) * .8, -1.48 + .05 * rg.random()), tuple(rg.random(3) * np.array((50, 50, 360))))
    for p, gi, l in (((-1.05, -.9, -.2), (150, 60, 10), .27), ((1.12, -.6, .5), (160, 20, 40), .27), ((-1.1, .3, 1.25), (190, 30, 60), .24), ((1.0, .2, 1.95), (150, 50, 90), .22)): grano_cafe(l, gr, p, gi)
    infinito(Mat('#d98f4e', rug=.45), 4, -1.56, 3); mundo('#fff0dc', '#c98a54', .5); panel((-3.2, -2.8, 2.6), (0, 0, 0), (1.3, 3.8), 185, '#fff4e4'); panel((3.2, -1.2, 1), (0, 0, 0), (.6, 4), 120, '#ffe0bd'); panel((0, 3.6, 2.2), (0, 0, 0), (5, 3), 300, '#fff0d8'); camara((0, -10, .75), (0, 0, -.10), 84)
def m_grano(): m = Mat('#3a1a0b', rug=.32, barniz=.35, barniz_rug=.2); m.pintar(m.mezcla(m.rango(m.ruido(7, 4), .3, .7), '#2a1006', '#5a2c14')); return m
def grano_cafe(l, m, pos, giro):
    """Grano tostado: elipsoide con la hendidura en la cara plana."""
    k = grano_cafe.__dict__.setdefault('base', {}); e = k.get(bpy.context.scene.as_pointer())
    try: e.name
    except Exception: e = None
    if e is None:
        e = esfera(1, m, (0, 0, -9999), seg=40)
        def f(a): x, y, z = a[:, 0] * .5, a[:, 1] * .36, a[:, 2] * .26; z = np.where(z < 0, z * .55, z); s = np.exp(-((y - .035 * np.sin(x * 6)) / .035) ** 2) * (z < 0) * np.clip(1.2 - np.abs(x) * 2, 0, 1); return np.stack([x, y, z + s * .10], 1)
        deformar(e, f); liso(e, 180); k.clear(); k[bpy.context.scene.as_pointer()] = e
    return copia(e, pos, giro, l)

@toma
def yunduo():
    """Te con perlas y una nube de crema arriba."""
    escena(640, 1280, 96, transp=False, rebotes=12); H = 2.35; v = vaso(.60, .84, H, vidrio('#ffffff', ior=1.25)); c = Mat('#c08a5c', rug=.15, sss=.6, sss_r=(1, .7, .45), sss_e=.25, barniz=.4); z = c.N.new('ShaderNodeSeparateXYZ'); c.K.new(c.coord(), z.inputs[0]); n = c.ruido(1.2, 4, .55, estira=(1, 1, .5), dist=1.2); t = c.cuenta('ADD', c.rango(z.outputs[2], .2, 2.2), c.rango(n, .3, .7, -.2, .2)); c.pintar(c.rampa(t, (.0, '#a86a3c'), (.45, '#cf9a6a'), (.85, '#efd2ae'), (1, '#f8e8d2'))); b = bebida(.60, .84, .055, 2.12, H, c); A = [v, b]
    pe = Mat('#160a06', rug=.12, barniz=1, sss=.1, sss_r=(1, .3, .1)); rg = np.random.default_rng(2)
    for f in range(5):
        for k in range(17): zz = .15 + f * .135 + rg.normal(0, .02); a = TAU * (k + .5 * (f % 2)) / 17 + rg.normal(0, .05); R = .60 + .24 * (zz - .06) / (H - .06) - .095; A.append(esfera(.082 + .006 * rg.random(), pe, (R * math.cos(a), R * math.sin(a), zz), seg=24))
    for k in range(7): a = -math.pi / 2 + (rg.random() - .5) * 2.4; zz = .85 + rg.random() * .55; R = .60 + .24 * (zz - .06) / (H - .06) - .095; A.append(esfera(.082, pe, (R * math.cos(a), R * math.sin(a), zz), seg=24))
    nu = Mat('#ffffff', rug=.85, sss=.9, sss_r=(1, .85, .8), sss_e=.2); A += nube([(0, 0, 2.60, .58), (-.55, -.12, 2.50, .42), (.56, -.10, 2.52, .43), (-.24, -.46, 2.46, .38), (.28, -.46, 2.48, .38), (0, .45, 2.5, .5), (-.94, .02, 2.44, .27), (.96, .02, 2.46, .28), (-.22, -.02, 2.98, .44), (.28, .04, 2.90, .38), (0, .04, 3.26, .28)], nu)
    A.append(tubo([(.16, .02, .6), (.27, .1, 2.6), (.42, .2, 4.05)], .105, Mat('#ff7aa0', rug=.3, barniz=.6), suave=False)); A.append(calco_cono(archivo('vaso_yunduo'), .60 + .24 * .42, .60 + .24 * .84, H * .42, H * .84, 100)); grupo(A, (0, 0, -1.75), (0, 0, 0)); bpy.context.view_layer.update(); gotas(v, 260, .006, .028, vidrio(ior=1.33), 4, .5, lambda p, n: p.y < 0 and (p.x ** 2 + p.y ** 2) > .33 and p.z < .55)
    nb = Mat('#ffffff', rug=.95, sss=.8, sss_r=(1, .9, .85), sss_e=.3); NB = [(-.78, 0, .02, .30), (-.36, -.05, .16, .44), (.12, 0, .28, .52), (.55, -.04, .10, .40), (.92, 0, 0, .26), (.05, -.3, .02, .38)]
    for p, e in (((-1.45, 1.6, .15), .62), ((1.45, 1.9, 1.62), .60), ((1.32, -.5, -1.72), .52), ((-1.32, -.3, -1.74), .55), ((-1.2, 2.2, 2.75), .42)): nube(NB, nb, p, e)
    infinito(Mat('#ffb79a', rug=.9), 4.5, -1.78, 3); mundo('#fff2ea', '#ffc3a6', .62); panel((-3.2, -2.8, 3), (0, 0, .2), (1.6, 3.8), 170, '#fff6ef'); panel((3.2, -1.2, 1), (0, 0, 0), (.7, 4), 100, '#ffe6d8'); panel((0, 3.6, 3), (0, 0, 0), (5, 3), 260, '#fff1e6'); camara((0, -10.6, .9), (0, 0, .12), 84, corre=(0, .11))

def botella(P, m_v, m_l, nivel, esp=.03):
    """Botella de vidrio y su liquido a partir del perfil exterior P (de abajo hacia arriba)."""
    Q = curva2(P, 10); I = [(max(r - esp, .001), z) for r, z in Q if z > .07]; v = torno([(0, .02)] + Q + I[::-1] + [(0, .07)], m_v, 96, 40); L = [(max(r - esp - .003, .001), z) for r, z in Q if .075 < z < nivel]; l = torno([(0, .075)] + L + [(0, L[-1][1])], m_l, 96, 40); return v, l
@toma
def shuwarin():
    """Botella de gaseosa de yuzu con burbujas."""
    escena(640, 1280, 96, rebotes=12); P = [(.40, 0), (.455, .03), (.465, .12), (.45, .5), (.44, .95), (.45, 1.35), (.44, 1.6), (.36, 1.95), (.24, 2.25), (.185, 2.5), (.175, 2.78), (.195, 2.84), (.195, 2.92), (.17, 2.95)]; v, l = botella(P, vidrio('#f6ffe0', ior=1.45), vidrio('#ffe93a', ior=1.33, emi='#ffd800', k=.22), 2.42); A = [v, l]
    ta = Mat('#1f8a3a', rug=.3, metal=.6); A.append(torno([(.205, 2.86), (.225, 2.87), (.215, 2.95), (.20, 3.0), (.16, 3.02), (0, 3.02)], ta, 126, 30, radio=lambda a, r, z: r + (.012 * math.cos(a * 21) if z < 2.9 else 0))); et = Mat('#ffffff', rug=.35, barniz=.4); et.pintar(et.imagen(archivo('botella_shuwarin')).outputs[0]); A.append(torno([(.462, .42), (.452, .7), (.450, .95), (.458, 1.3), (.456, 1.45)], et, 128, 180))
    bu = vidrio('#ffffff', ior=.75); rg = np.random.default_rng(8)
    for i in range(170): zz = .1 + 2.25 * rg.random(); R = np.interp(zz, [p[1] for p in P], [p[0] for p in P]) - .05; a = rg.random() * TAU; q = R * math.sqrt(rg.random()); A.append(esfera(.007 + .016 * rg.random() ** 2, bu, (q * math.cos(a), q * math.sin(a), zz), seg=12))
    g = grupo(A, (0, 0, -1.55), (0, 0, 0)); e = grupo([g], (0, 0, 0), (0, -9, -2)); bpy.context.view_layer.update(); gotas(v, 360, .006, .030, vidrio(ior=1.33), 4, .5, lambda p, n: n.y < .3)
    mr = m_rodaja('yuzu', cascara='#f7c60a', blanco='#fffbe0', pulpa='#ffe860', oscuro='#f5c81e', gajos=10, semilla=6); mc = Mat('#ffd412', rug=.42, barniz=.3, sss=.15, sss_r=(1, .7, .1)); mc.relieve(mc.celdas(15), -.7, .03); mc.relieve(mc.ruido(3, 3), .3, .05); ho = Mat('#2f8a2a', rug=.35, barniz=.4, sss=.2, sss_r=(.4, 1, .2))
    esfera(.52, mc, (-.92, .55, -1.28), (1, 1, .88), (10, 10, 0), 72); esfera(.44, mc, (1.12, .9, -.95), (1, 1, .88), (-20, 30, 0), 72); hoja3d(.55, ho, (-.80, .5, -.86), (10, -10, 60)); hoja3d(.46, ho, (-.98, .5, -.86), (10, -20, 140)); rodaja3d(.50, mr, mc, (.86, -.25, -1.42), (70, 16, 14)); rodaja3d(.40, mr, mc, (-.98, -.1, .62), (80, -28, 20)); rodaja3d(.34, mr, mc, (1.05, .1, 1.05), (100, 30, 0)); rodaja3d(.24, mr, mc, (-.75, .2, 1.85), (120, 20, 0)); hoja3d(.42, ho, (.85, .3, .2), (40, 30, 200))
    salpicado(vidrio('#fff6a8', ior=1.34), 46, (-1.4, -.6, -1.6), (1.4, .8, 2.0), .014, .07); mundo('#fffbe0', '#ffd21a', .62); panel((-3.2, -3, 2.4), (0, 0, 0), (1.3, 4), 170, '#fffdf0'); panel((3.2, -1.4, .8), (0, 0, 0), (.6, 4.4), 110, '#fff6c8'); panel((0, 3.6, 1.6), (0, 0, 0), (5, 4), 300, '#fff8c8'); camara((0, -10, .3), (0, 0, .08), 84)

@toma
def exprimia():
    """Un sol de naranja que se pone en un mar de jugo."""
    escena(880, 880, 96, transp=False); m = Mat('#ff7a00', rug=.06, sss=.35, sss_r=(1, .42, .08), sss_e=.25, barniz=1, barniz_rug=.02); n = 260; b = bmesh.new(); bmesh.ops.create_grid(b, x_segments=n, y_segments=n, size=1); me = bpy.data.meshes.new('mar'); b.to_mesh(me); b.free(); o = _obj('mar', me, m); a = puntos(o); X, Y = a[:, 0] * 9, (a[:, 1] + 1) * 9 - 4.5; Z = np.zeros(len(a)); rg = np.random.default_rng(11)
    for i in range(26): g = rg.normal(0, .5); l = .55 + 2.2 * rg.random() ** 1.5; k = TAU / l; f = k * (X * math.sin(g) + Y * math.cos(g)) + rg.random() * TAU; Z += .016 * l * (1 - np.abs(np.sin(f / 2)) ** 1.0 * 2) * .55 + .012 * l * np.sin(f)
    d = np.hypot(X, (Y - 2.2) * 1.0); Z += .10 * np.exp(-((d - 1.9) / .22) ** 2) * (.6 + .4 * np.sin(np.arctan2(Y - 2.2, X) * 9)); mover(o, np.stack([X, Y, Z], 1)); liso(o, 180)
    mr = m_rodaja('sol', cascara='#ff7a00', blanco='#fff1cc', pulpa='#ffb52a', oscuro='#ff8400', gajos=12, semilla=9); mr.pon('Emission Color', mr.b.inputs['Base Color'].links[0].from_socket); mr.b.inputs['Emission Strength'].default_value = .16; rodaja3d(1.86, mr, m_naranja('#ff8a14'), (0, 2.2, .62), (90, 0, 8), .2)
    jugo = Mat('#ff9310', rug=.04, sss=.5, sss_r=(1, .42, .08), sss_e=.2, barniz=1); rr = np.random.default_rng(4)
    for i in range(70): t = rr.random() * math.pi; q = 1.95 + abs(rr.normal(0, .28)); esfera(.012 + .075 * rr.random() ** 3, jugo, (q * math.cos(t) * 1.05, 2.0 + rr.normal(0, .3), .08 + q * .62 * math.sin(t) * rr.random() ** 1.2), (1, 1, 1.25), seg=20)
    w = infinito(Mat('#ffc02a', rug=1, emi='#ffb01e', k=.42), 30, -3, 1, 120, 60); mundo('#ffe2a0', '#ff9a1a', .42); panel((-4, -3, 4.2), (0, 1.6, .4), (2, 3), 150, '#fff6e0'); panel((4, -1, 3), (0, 2, .5), (1, 3), 80, '#ffe6b0'); panel((0, 7, 5), (0, 2, 0), (6, 2.5), 300, '#fff2c0'); camara((0, -6.2, 1.25), (0, 2, .82), 52, fstop=4, foco=(0, 1.9, .8))

@toma
def slowbird():
    """Latte visto desde arriba, con un pajaro en la espuma."""
    escena(880, 880, 88, transp=False); ce = Mat('#f7f3ec', rug=.22, barniz=.6); P = [(0, .03), (.40, .03), (.43, 0), (.47, .0), (.50, .04)] + curva2([(.50, .04), (.80, .20), (.99, .55), (1.04, .92)], 8)[1:] + [(1.045, .95), (1.02, .97), (.995, .95)] + curva2([(.985, .90), (.94, .56), (.75, .24), (.40, .10)], 8) + [(0, .09)]; t = torno(P, ce, 128, 40); lat = Mat('#ffffff', rug=.35, sss=.3, sss_r=(1, .6, .4), sss_e=.06); i = lat.imagen(archivo('latte')); lat.pintar(i.outputs[0]); s = torno([(0, .80), (.968, .80), (.972, .82)], lat, 128, 180); u = s.data.uv_layers[0]; v = s.data.vertices
    for l in s.data.loops: c = v[l.vertex_index].co; u.data[l.index].uv = (.5 + c.x / 1.95, .5 + c.y / 1.95)
    a = tubo([(1.0, 0, .78), (1.28, 0, .84), (1.47, 0, .70), (1.45, 0, .46), (1.22, 0, .30), (.90, 0, .30)], .085, ce); a.rotation_euler = rad(0, 0, -38); pl = torno([(0, .0), (.55, .0), (.60, -.02)] + curva2([(.60, -.02), (1.1, .04), (1.55, .17), (1.68, .24)], 8)[1:] + [(1.70, .26), (1.67, .275)] + curva2([(1.66, .27), (1.5, .20), (1.05, .09), (.62, .055)], 8) + [(.58, .07), (0, .07)], ce, 128, 40); g = grupo([t, s, a, pl], (.0, .0, 0)); g.rotation_euler = rad(0, 0, 0)
    cu = acero(.18, '#e8c48a'); c1 = esfera(1, cu, (0, 0, 0), (.20, .30, .045)); c2 = tubo([(0, .25, .02), (0, .6, .06), (0, 1.1, .05), (0, 1.75, .02)], .035, cu, radios=[1, .7, .8, 1.5]); grupo([c1, c2], (1.52, -.72, .32), (0, 6, -24)); gr = m_grano()
    for x, y, k in ((-1.95, 1.62, 20), (-1.66, 1.86, 120), (-2.05, 1.98, 70), (1.92, -1.95, 200), (1.62, -2.08, 40), (2.12, -1.62, 150), (-2.1, -1.9, 15)): grano_cafe(.30, gr, (x, y, .08), (178, 6, k))
    piso(Mat('#e9a77c', rug=.6)); mundo('#ffeeda', '#ffeeda', .42); sol((38, -22, 40), 4.2, '#fff0dc', 1.6); panel((3, 3, 5), (0, 0, 0), (3, 3), 60, '#dfe8ff'); camara((0, -.01, 9.6), (0, 0, .3), 70, corre=(0, -.085))

@toma
def tingyu():
    """Tetera de celadon con dos tazas y sombras de bambu."""
    escena(1280, 640, 96, transp=False); ce = Mat('#a9c9ad', rug=.14, barniz=1, barniz_rug=.03, sss=.25, sss_r=(.6, 1, .7), sss_e=.1); ce.pintar(ce.mezcla(ce.rango(ce.ruido(3, 5), .3, .75), '#9cc3a4', '#c4dcc2')); C = [(0, .0), (.42, .0), (.46, .03), (.45, .07)] + curva2([(.45, .07), (.82, .30), (.93, .62), (.80, .95), (.46, 1.12)], 10)[1:] + [(.42, 1.12)]; b = torno(C, ce, 128, 40); T = torno([(.40, 1.10), (.47, 1.115)] + curva2([(.47, 1.13), (.36, 1.22), (.14, 1.29)], 8) + curva2([(.09, 1.31), (.07, 1.35), (.12, 1.41), (.11, 1.48), (.05, 1.51)], 6) + [(0, 1.51)], ce, 96, 40)
    pi = en_malla(tubo([(.42, 0, .50), (.86, 0, .52), (1.16, 0, .80), (1.36, 0, 1.10)], .16, ce, res=10, radios=[1.5, 1.2, .74, .52], tapas=False)); mod(pi, 'SOLIDIFY', thickness=.03); asa = tubo([(-.74, 0, .92), (-1.12, 0, 1.04), (-1.34, 0, .76), (-1.20, 0, .40), (-.80, 0, .34)], .068, ce, res=8); grupo([b, T, pi, asa], (.55, .35, .08), (0, 0, -14)); te = Mat('#b5a21e', rug=.03, trans=.5, ior=1.33, barniz=1)
    def tacita(x, y): grupo([torno([(0, .0), (.17, 0), (.19, .03)] + curva2([(.19, .03), (.36, .16), (.43, .40)], 8)[1:] + [(.435, .415), (.415, .42)] + curva2([(.40, .39), (.33, .18), (.15, .07)], 8) + [(0, .06)], ce, 96, 40), torno([(0, .30), (.372, .30)], te, 96)], (x, y, .08))
    tacita(-.95, -.42); tacita(1.95, -.55); ma = madera('#5a3018', '#94602f', .8); caja((4.7, 2.2, .10), ma, .03, pos=(.5, 0, .03)); ho = Mat('#4d7a2c', rug=.5, sss=.2, sss_r=(.5, 1, .2)); rg = np.random.default_rng(3)
    for i in range(16): hoja3d(.26 + .1 * rg.random(), ho, (-1.55 + .5 * rg.random(), -.55 + .6 * rg.random(), .10 + .03 * i / 16), (rg.random() * 30 - 15, rg.random() * 30 - 15, rg.random() * 360), .22)
    infinito(Mat('#dfe8c9', rug=.95), 2.0, -.03, 1.6); mb = Mat('#000000', rug=1)
    for k, (x, z, g) in enumerate(((-2.6, 4.2, 20), (-1.9, 3.7, -10), (-3.2, 3.4, 35), (-1.1, 4.4, -30), (-2.3, 3.0, 10), (-.6, 3.9, 15), (-3.6, 4.6, -25), (-1.6, 2.7, 30), (-3.9, 3.9, 5))):
        for j in range(6): h = hoja3d(1.15, mb, (x + .16 * j, -1.6, z - .22 * j), (90, 100 + g + (-1) ** j * (28 + 4 * j), 0), .16); h.visible_camera = False; h.visible_glossy = False
    mundo('#eef4e2', '#d8e2c0', .5); sol((52, 0, -38), 4.0, '#fff4da', 1.2); panel((4, -3, 3), (0, 0, .5), (2, 3), 60, '#eaf4ff'); camara((.0, -7.4, 1.95), (.0, 0, .72), 60)

"""Mas escenas: guitarra, pinguino, caracola, pulloveres, mochila chica."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma
from esc_objetos2 import mochila

# ---------------------------------------------------------------- guitarra
def guitarra(c1='#c2182b', c2='#5a0610', guarda='#fff2dc', herraje='#e8e8ec', mastil=('#7a4a22', '#b98448')):
    """Guitarra electrica de cuerpo asimetrico (dibujo propio). Frente a +Z, mastil hacia +Y; puente en el origen. Largo total 7.4."""
    P = curva2([(0, 1.62), (-.34, 1.70), (-.62, 2.02), (-.98, 2.28), (-1.22, 2.06), (-1.12, 1.60), (-.98, 1.12), (-1.06, .62), (-1.36, .10), (-1.48, -.55), (-1.22, -1.22), (-.60, -1.52), (.10, -1.46), (.80, -1.62), (1.42, -1.28), (1.60, -.60), (1.36, .02), (1.06, .52), (1.00, .98), (1.16, 1.34), (1.02, 1.66), (.66, 1.66), (.36, 1.48)], 10, True); m = Mat(c1, rug=.10, barniz=1, barniz_rug=.02); q = m.N.new('ShaderNodeSeparateXYZ'); m.K.new(m.coord('Generated'), q.inputs[0]); g = m.N.new('ShaderNodeTexGradient'); g.gradient_type = 'SPHERICAL'; mp = m.N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (.02, -.02, 0); mp.inputs['Scale'].default_value = (.50, .40, .0); m.K.new(m.coord('Object'), mp.inputs[0]); m.K.new(mp.outputs[0], g.inputs[0]); m.pintar(m.rampa(g.outputs[0], (.0, '#12020a'), (.24, c2), (.52, c1), (1, c1)))
    A = [lamina([P], .36, m, .085, 6)]; gm = Mat(guarda, rug=.18, barniz=.9); ne = Mat('#121014', rug=.3, barniz=.5); cr = Mat(herraje, rug=.10, metal=1); G = curva2([(.42, 1.42), (.86, 1.52), (.96, 1.28), (.86, .92), (.92, .50), (1.18, .05), (1.22, -.55), (.92, -1.02), (.52, -.98), (.50, -.50), (.42, .10), (.40, .80)], 10, True); A.append(lamina([G], .03, gm, .008, 2, pos=(0, 0, .19))); A.append(lamina([[(x * 1.012 + .0, y * 1.012) for x, y in G]], .012, ne, .003, 2, pos=(0, 0, .180)))
    ma = madera(*mastil, .9, 1, .3, .5); di = madera('#2a1710', '#4a2c1c', 1.4, 1, .4, .2); L = 4.35; w = lambda t: .27 - .07 * t; A += [lamina([[(-.27, 1.2), (.27, 1.2), (.27, 1.5), (w(1), 1.5 + L - .45), (-w(1), 1.5 + L - .45), (-.27, 1.5)]], .24, ma, .05, 4, pos=(0, 0, .16)), lamina([[(-.275, .72), (.275, .72), (w(1) + .004, 5.42), (-w(1) - .004, 5.42)]], .05, di, .012, 2, pos=(0, 0, .30))]
    e = 5.42; y0 = 0.0; na = Mat('#f2ead8', rug=.2, barniz=.6)
    for k in range(1, 22): y = e - e * (1 - 2 ** (-k / 12)); ww = np.interp(y, [.72, 5.42], [.272, .20]); A.append(tubo([(-ww, y, .328), (ww, y, .328)], .013, cr, suave=False, res=4)); ym = (y + e - e * (1 - 2 ** (-(k - 1) / 12))) / 2; (A.append(cil(.045, .012, na, (0, ym, .322))) if k in (3, 5, 7, 9, 15, 17, 19) else None); (A.extend([cil(.045, .012, na, (s * .11, ym, .322)) for s in (-1, 1)]) if k == 12 else None)
    A.append(caja((.42, .05, .07), na, .01, 2, (0, 5.44, .33))); Q = curva2([(-.20, 5.44), (-.26, 5.62), (-.40, 5.86), (-.36, 6.30), (-.22, 6.80), (-.04, 7.06), (.26, 7.10), (.34, 6.86), (.22, 6.60), (.26, 6.10), (.28, 5.72), (.20, 5.44)], 8, True); A.append(lamina([Q], .16, m, .03, 4, pos=(0, 0, .17)))
    cu = []
    for k in range(6):
        x0 = -.19 + .076 * k; x1 = -.15 + .06 * k; yy = 5.78 + .20 * k; xc = x1 * (1 - .10 * k / 6) + .02 + .02 * k * .3; A.append(tubo([(x0, 0, .40), (x1, 5.44, .375), (xc, yy, .30)], .0085 - .0008 * k, cr, suave=False, res=3)); A += [cil(.045, .10, cr, (xc, yy, .24), b=.01), cil(.028, .14, cr, (xc, yy, .24)), tubo([(xc, yy, .12), (-.46 - .02 * (k % 2), yy + .02, .12)], .022, cr, suave=False), esfera(.075, na, (-.55, yy + .02, .12), (1, .72, .5))]
    A += [lamina([rrect(.78, .30, .06)], .07, cr, .015, 3, pos=(0, -.05, .22)), *[caja((.085, .22, .09), cr, .015, 3, (-.19 + .076 * k, -.03, .31)) for k in range(6)]]
    for y, r in ((.42, 0), (.98, 0)): A += [lamina([rrect(.66, .24, .10)], .08, ne, .02, 3, pos=(0, y, .245)), *[cil(.026, .02, cr, (-.19 + .076 * k, y, .285), b=.004) for k in range(6)]]
    for x, y in ((.98, -.30), (.88, -.66), (.70, -.98 + .06)): A += [torno([(0, 0), (.13, 0), (.125, .10), (.09, .13), (0, .13)], cr, 64, 40)]; A[-1].location = (x, y, .205); A.append(caja((.012, .10, .01), ne, 0, pos=(x, y + .05, .337)))
    A += [tubo([(.72, .52, .20), (.74, .54, .40)], .022, cr, suave=False), esfera(.05, na, (.745, .545, .42)), tubo([(.34, -.10, .26), (.62, -.10, .50), (.98, .30, .52), (1.20, .62, .50)], .026, cr), esfera(.05, na, (1.21, .64, .50), (1, 1.4, 1))]; [A.append(cil(.018, .01, cr, (x, y, .205), b=.003)) for x, y in ((.84, 1.40), (.80, .60), (1.10, -.10), (.60, -.90), (.50, .30))]; return A
@toma
def bramble():
    """La guitarra de cerca, en diagonal."""
    escena(880, 880, 110); g = grupo(guitarra(), (0, 0, 0), (0, 0, 0), .78); g.rotation_euler = (Matrix.Rotation(math.radians(38), 3, 'Y') @ Matrix.Rotation(math.radians(14), 3, 'Z') @ Matrix.Rotation(math.radians(90), 3, 'X')).to_euler(); g.location = (-.62, 0, -.52)
    mundo('#ffd8b0', '#7a1020', .5); panel((-3.6, -3.0, 2.6), (0, 0, 0), (1.0, 3.6), 210, '#ffffff'); panel((3.4, -2.6, 1.6), (0, 0, 0), (.6, 3.6), 130, '#ffd0a0'); panel((.2, 3.4, 3.2), (0, 0, .2), (4, 2.2), 260, '#ffffff'); panel((0, -5.0, -3.6), (0, 0, 0), (3.4, .8), 50, '#ffb0a0'); camara((0, -9.4, .2), (0, 0, 0), 84)
@toma
def comets():
    """La guitarra de pie con cometas de papel."""
    escena(640, 1280, 110); g = grupo(guitarra('#ff2e88', '#5a0a8a', '#fff0fa', '#f0e8ff'), (0, 0, 0), (0, 0, 0), .54); g.rotation_euler = (Matrix.Rotation(math.radians(-13), 3, 'Y') @ Matrix.Rotation(math.radians(-22), 3, 'Z') @ Matrix.Rotation(math.radians(90), 3, 'X')).to_euler(); g.location = (.18, .15, -1.02)
    def cometa(r, c, c2, pos, giro, largo, semilla):
        m, m2 = Mat(c, rug=.7, sss=.15, sss_e=.05), Mat(c2, rug=.7, sss=.15, sss_e=.05); V = [(0, 0, .34 * r), (0, 0, -.34 * r)]; n = 5
        for k in range(2 * n): q = r if k % 2 == 0 else r * .42; a = TAU * k / (2 * n); V.append((q * math.cos(a), q * math.sin(a), 0))
        F, mi = [], []
        for k in range(2 * n): a, b = 2 + k, 2 + (k + 1) % (2 * n); F += [(0, a, b), (1, b, a)]; mi += [k % 2, k % 2]
        o = malla('estrella', V, F, None, ang=1); o.data.materials.append(m.m); o.data.materials.append(m2.m); o.data.polygons.foreach_set('material_index', mi); A = [o]; rg = np.random.default_rng(semilla)
        for j, (dy, w, col) in enumerate(((-.16, .10, m), (0, .15, m2), (.16, .10, m))):
            W, G = [], []; L = largo * (1 if j == 1 else .72)
            for i in range(30): t = i / 29; x = -.30 * r - L * t; W += [(x, (dy + s * w / 2) * r * (1 + .5 * t), .10 * r * math.sin(t * 9 + j * 1.7) * (.3 + t)) for s in (-1, 1)]
            G = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(29)]; A.append(mod(malla('cola', W, G, col, ang=60), 'SOLIDIFY', thickness=.006))
        return grupo(A, pos, giro)
    for (r, c, c2, p, gi, l, s) in ((.42, '#ffd23a', '#ff9a1a', (-.72, -.9, 1.42), (62, -38, 10), 1.5, 1), (.30, '#2ae0ff', '#1a8ae0', (.86, -.7, .62), (68, -44, 0), 1.2, 2), (.36, '#ffffff', '#ffc0e0', (-.80, -.8, -.30), (60, -32, 14), 1.3, 3), (.22, '#ff6ab0', '#ff2e88', (.90, -.4, 1.86), (70, -40, 0), 1.0, 4), (.24, '#ffd23a', '#ff9a1a', (.92, -1.0, -.95), (64, -36, 8), .9, 5)): cometa(r, c, c2, p, gi, l, s)
    mundo('#7a3aff', '#2a0a4a', .55); panel((-3.2, -3.0, 2.6), (0, 0, 0), (1.0, 3.4), 230, '#ff8ad0'); panel((3.4, -2.4, 1.2), (0, 0, 0), (.8, 3.6), 210, '#4ac8ff'); panel((.2, 3.4, 3.2), (0, 0, .2), (4, 2.2), 320, '#ff5ab0'); panel((0, -5.4, 1.0), (0, 0, 0), (1.6, 1.6), 60, '#ffffff'); camara((0, -10.4, 0), (0, 0, 0), 84)

# ---------------------------------------------------------------- pinguino
@toma
def aquarium():
    """Pinguino con monio y un pez en el pico."""
    escena(880, 880, 110); ne, bl, am, na, ro = Mat('#141a28', rug=.35, barniz=.35, pelusa=.2), Mat('#ffffff', rug=.45, sss=.3, sss_r=(.9, .95, 1), sss_e=.06), Mat('#ffc21a', rug=.35, barniz=.4), Mat('#ff8a1a', rug=.35, barniz=.5, sss=.2, sss_r=(1, .4, .1), sss_e=.05), Mat('#e2203a', rug=.32, barniz=.6)
    per = curva2([(0, -1.62), (.62, -1.58), (1.00, -1.22), (1.12, -.62), (1.02, .02), (.80, .56), (.70, .92), (.72, 1.20), (.62, 1.52), (.34, 1.74), (0, 1.80)], 34); cu = Mat('#ffffff', rug=.35, barniz=.35, pelusa=.15); cu.pintar(cu.atributo()); o = torno(per, cu, 640, 180); P = puntos(o); P[:, 1] *= .86; mover(o, P); x, y, z = P.T; f = -y
    w1 = suave(.02, -.02, (x / .78) ** 2 + ((z + .58) / 1.12) ** 2 - .86) * (f > 0); w2 = np.maximum(suave(.03, -.03, ((np.abs(x) - .30) / .34) ** 2 + ((z - 1.26) / .36) ** 2 - .72), suave(.03, -.03, (x / .40) ** 2 + ((z - 1.02) / .22) ** 2 - .8)) * (f > 0); k = np.maximum(w1, w2)[:, None]; C = ln('#121826') * (1 - k) + ln('#ffffff') * k; b = np.clip(1 - np.abs(np.hypot(x / .78, (z + .58) / 1.12) - .97) / .05, 0, 1) * (f > 0) * (z > -.1); col = suave(.10, -.06, np.abs(z - .72) - .10 - .10 * np.abs(x)) * (f > -.05) * (np.abs(x) > .34); C = C * (1 - (col * .9)[:, None]) + ln('#ffb21a') * (col * .9)[:, None]; colorear(o, C); A = [o]
    for s in (-1, 1):
        A += [esfera(.115, Mat('#0a0a10', rug=.05, barniz=1), (s * .29, -.575, 1.28), (1, .6, 1.1)), esfera(.034, luminoso('#ffffff', 3), (s * .29 - .035, -.652, 1.33), (1, .5, 1), seg=16)]
        R_ = [[(s * (.83 + .33 * math.sin(t * 2.0) * 1.1 + u * .5), v, .54 - 1.42 * t) for u, v in rrect(.16 + .10 * math.sin(math.pi * min(1, t * 1.15)), .62 * math.sin(math.pi * min(.985, .22 + .76 * t)) ** .8, .05, 6)] for t in np.linspace(0, 1, 26)]; A.append(loft(R_, ne, ang=60))
        pi_ = []
        for k_ in (-1, 0, 1): pi_.append(ico(.20, None, (s * .46 + k_ * .19, -.62 - (.10 if k_ == 0 else 0), -1.60), 4, (.8, 1.35, .45)))
        pi_.append(ico(.30, None, (s * .46, -.34, -1.56), 4, (1, 1, .5))); z_ = remallar(pi_, .035, 5); z_.data.materials.clear(); z_.data.materials.append(na.m); A.append(z_)
    p1 = torno(curva2([(.0, .50), (.05, .44), (.15, .24), (.22, .06), (.23, .0)], 8), na, 96, 180); p1.scale = (1.15, .62, 1); p1.location = (0, -.56, 1.15); p1.rotation_euler = rad(104, 0, 0); p2 = torno(curva2([(.0, .40), (.04, .36), (.12, .18), (.19, .0)], 8), am, 96, 180); p2.scale = (1.1, .42, 1); p2.location = (0, -.56, .93); p2.rotation_euler = rad(100, 0, 0); A.append(p1); p2.hide_render = True
    pez = []; pm = Mat('#7fd0e8', rug=.22, metal=.35, barniz=.9); L = curva2([(-.62, .0), (-.45, .14), (-.10, .21), (.25, .15), (.50, .04), (.56, .03), (.78, .20), (.70, .0), (.78, -.20), (.56, -.03), (.50, -.04), (.25, -.15), (-.10, -.21), (-.45, -.14)], 8, True); pez.append(lamina([L], .10, pm, .045, 5)); pez += [esfera(.035, Mat('#0a0a10', rug=.05, barniz=1), (-.42, .045, .062), seg=20), esfera(.052, bl, (-.42, .045, .040), (1, 1, .5), seg=20), lamina([curva2([(-.06, .18), (.10, .32), (.22, .28), (.20, .15)], 6, True)], .03, pm, .01, 2)]; g = grupo(pez, (.02, -.76, .885), (90, 0, 0), .88); g.rotation_euler = rad(90, 9, 0)
    mo = []
    for s in (-1, 1): mo.append(sub(loft([[(s * x_, v * 1.0, u) for u, v in rrect(h, d_, .06, 5)] for x_, h, d_ in ((.05, .13, .13), (.16, .22, .20), (.32, .36, .22), (.46, .44, .18), (.52, .42, .12))], ro, ang=60), 1))
    mo.append(caja((.17, .20, .20), ro, .06, 4)); g = grupo(mo, (0, -.70, .60), (12, 0, 0), .92); A += [g]
    grupo([q for q in todos()], (0, 0, .02), (0, 0, 9), .90); mundo('#bfe8ff', '#0a5fa8', .6); panel((-3.2, -3.6, 3.2), (0, 0, 0), (1.8, 2.8), 200, '#ffffff'); panel((3.6, -1.6, .8), (0, 0, 0), (.8, 3.4), 170, '#8ad8ff'); panel((.4, 3.4, 3.2), (0, 0, .2), (4, 2.4), 340, '#cfeeff'); camara((0, -9.4, .35), (0, 0, .05), 82)

# ---------------------------------------------------------------- caracola
@toma
def sirena():
    """Ostra abierta con una perla bajo el reflector, delante del telon de tul."""
    escena(880, 880, 120, transp=False, expo=-.05); na = Mat('#ffd6e4', rug=.20, metal=.25, barniz=1, barniz_rug=.05, sss=.3, sss_r=(1, .6, .7), sss_e=.08); na.pintar(na.mezcla(na.rango(na.ruido(2.2, 4), .3, .7), '#ffb0c8', '#fff2ea')); ex = Mat('#d87a9a', rug=.4, barniz=.4); pe = Mat('#fffaf4', rug=.12, metal=.35, barniz=1, sss=.2, sss_e=.1, emi='#ffe8dc', k=.25)
    def valva(m, n=13):
        U, W = 110, 40; V = []; 
        for i in range(U + 1):
            a = math.radians(-82 + 164 * i / U); fe = abs(math.cos(a / math.radians(164) * math.pi * n)) 
            for j in range(W + 1): t = j / W; r = 1.45 * (1 + .035 * (fe - .5) * t * 2) * (1 - .12 * abs(a / 1.43) ** 3); q = t ** .85 * r; V.append((q * math.sin(a), q * math.cos(a) - .0, .62 * (1 - (1 - t) ** 2.0) * .85 - .62 * t ** 3 * .30 + .055 * (fe - .5) * min(1, t * 2.2)))
        F = [(i * (W + 1) + j, i * (W + 1) + j + 1, (i + 1) * (W + 1) + j + 1, (i + 1) * (W + 1) + j) for i in range(U) for j in range(W)]; o = malla('valva', V, F, m, ang=180); mod(o, 'SOLIDIFY', thickness=.05, offset=0); return o
    a, b = valva(na), valva(na); a.scale = (1, 1, 1); g0 = grupo([a], (0, .80, -.92), (0, 0, 0), 1.0); g0.rotation_euler = rad(98, 0, 0); g1 = grupo([b], (0, .74, -.86), (0, 0, 0), 1.0); g1.rotation_euler = rad(174, 0, 0); g1.scale = (1, 1, .62); esfera(.40, pe, (0, -.08, -.62), seg=96)
    te = Mat('#0f6a80', rug=.6, pelusa=.8, pelusa_c='#7af0ff'); n, h = 520, 10; V = [((u - .5) * 9, 2.6 + .20 * math.sin(u * 88 + 2 * math.sin(u * 9)) + .07 * math.sin(u * 190), -3 + 7 * t) for t in np.linspace(0, 1, h) for u in np.linspace(0, 1, n)]; malla('telon', V, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(h - 1) for j in range(n - 1)], te, ang=180); tu = Mat('#bff4ff', rug=.8, alfa=.32, sss=.2)
    for k in range(3):
        N, M_ = 160, 60; V = []
        for i in range(N):
            for j in range(M_): u, v = i / (N - 1), j / (M_ - 1); x = -3.4 + 6.8 * u; V.append((x, .3 - 1.5 * v + .14 * math.sin(u * 26 + k * 2 + v * 3) * (.4 + v), -1.02 - .26 * v + .16 * math.sin(u * 9 + k * 2.1 + v * 2) * v + .05 * math.sin(u * 40 + k) + .05 * k))
        malla('tul', V, [(i * M_ + j, i * M_ + j + 1, (i + 1) * M_ + j + 1, (i + 1) * M_ + j) for i in range(N - 1) for j in range(M_ - 1)], tu, ang=180)
    piso(madera('#2a120e', '#5a2a1c', .7, 0, .2, .7), -1.16, 30); mundo('#2a8aa0', '#041a24', .30); foco((-1.2, -4.6, 5.6), (0, .1, -.4), 700, '#fff2e0', 26, .4, .2); foco((3.4, -3.6, 4.2), (0, .2, -.2), 260, '#ffb0d8', 34, .5, .2); panel((-3.4, -2.6, .8), (0, 0, -.2), (.8, 2.8), 60, '#8af0ff'); foco((0, 1.2, 5.4), (0, 2.5, -.6), 420, '#5ae0f0', 60, .8, .3); camara((0, -9.4, .7), (0, 0, .16), 80, fstop=4, foco=(0, -.4, -.4))

# ---------------------------------------------------------------- pulloveres
def tejido(c, trenza=True, esc=1.0):
    """Lana tejida: puntos en V en relieve; con trenzas si hace falta (usa UV en unidades de la escena)."""
    m = Mat(c, rug=.95, pelusa=.7, pelusa_c='#ffffff', sss=.05); i = m.imagen(archivo('punto_trenza' if trenza else 'punto_liso'), color=False, esc=(esc, esc, 1)); m.relieve(i.outputs[0], 1.0, .045); m.pintar(m.mezcla(m.rango(i.outputs[0], 0, 1), _osc(c, .42), c)); return m
def _osc(c, k): v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]; return '#%02x%02x%02x' % tuple(int(q * k) for q in v)
def pullover(w, d, h, m, vueltas=3, semilla=0):
    """Pullover doblado: varias capas con el doblez redondo al frente (-Y)."""
    A = []; e = h / vueltas; rg = np.random.default_rng(semilla)
    for k in range(vueltas):
        z = e * k; dd = d * (1 - .03 * rg.random()); P = [(dd / 2, z + .06 * e)] + [(-dd / 2 + e * .5 - e * .5 * math.sin(a), z + e * .5 - e * .47 * math.cos(a)) for a in np.linspace(0, math.pi, 14)] + [(dd / 2, z + .94 * e)]; N = 40; V, U = [], []; L = 0
        for i, (y, zz) in enumerate(P):
            L += math.hypot(y - P[i - 1][0], zz - P[i - 1][1]) if i else 0
            for j in range(N + 1): u = j / N * 2 - 1; ex = abs(u) ** 9; x = u * w / 2 * (1 + .012 * math.sin(zz * 30 + k)); V.append((x, y * (1 - .02 * ex), z + e * .5 + (zz - z - e * .5) * (1.10 - .30 * ex) + .010 * math.sin(u * 3 + k * 2 + semilla))); U.append((x * .9 + .5 * k, L * .9 + k * .37))
        F = [(i * (N + 1) + j, i * (N + 1) + j + 1, (i + 1) * (N + 1) + j + 1, (i + 1) * (N + 1) + j) for i in range(len(P) - 1) for j in range(N)]; A.append(malla('capa', V, F, m, U, 180))
    return A
@toma
def alpacon():
    """Pila de pulloveres de lana doblados."""
    escena(880, 880, 110); z = -1.72
    for i, (c, w, h, t, g, e) in enumerate((('#1f5a5a', 2.50, .62, True, 2, 1.0), ('#e8b04a', 2.44, .52, False, -3, 1.4), ('#f6ead6', 2.46, .66, True, 1.5, 1.0), ('#c8482e', 2.36, .56, False, -1, 1.4), ('#e08a9a', 2.34, .60, True, 3, 1.0))): grupo(pullover(w, 1.9, h, tejido(c, t, e), 2, i), (0, 0, z), (0, 0, g)); z += h + .01
    po = ico(.42, None, (.35, -.25, z + .30), 5); m = Mat('#fff4e4', rug=1, pelusa=1, sss=.15); po.data.materials.append(m.m); abollar(po, .10, 9, 3, 2); cu = np.random.default_rng(4)
    for k in range(420): a, b = cu.random() * TAU, math.acos(2 * cu.random() - 1); d = Vector((math.sin(b) * math.cos(a), math.sin(b) * math.sin(a), math.cos(b))); p = Vector((.35, -.25, z + .30)) + d * .36; t = Vector(cu.normal(0, .3, 3)); tubo([tuple(p), tuple(p + d * .10 + t * .05), tuple(p + d * .15 + t * .14)], .012, m, res=1, paso=3)
    grupo(todos(), (-.04, 0, -.155), (0, 0, 0), .90); mundo('#fff0e0', '#c8553a', .55); panel((-3.4, -3.0, 3.0), (0, 0, 0), (1.4, 2.6), 230, '#fff2e0'); panel((3.6, -1.4, .8), (0, 0, 0), (.7, 3.4), 90, '#ffd0b0'); panel((.4, 3.4, 3.4), (0, 0, .2), (4, 2.2), 260, '#ffffff'); sombra_piso(-1.708); camara((0, -9.4, .9), (0, 0, -.02), 80)
@toma
def pebblepack():
    """Mochila de chicos con orejas y cara de monstruo bueno."""
    escena(880, 880, 110); mochila('#ff6a3a', '#ffd23a', '#2a4ae0', '#2a1a4a', None); bl, ne, lo, l2 = Mat('#ffffff', rug=.22, barniz=.8), Mat('#14101e', rug=.08, barniz=1), Mat('#2a4ae0', rug=.8, pelusa=.4), Mat('#ff9ac6', rug=.8, pelusa=.4)
    for s in (-1, 1):
        o = torno(curva2([(.30, 0), (.27, .20), (.14, .44), (0, .54)], 8), lo, 48, 180); o.scale = (1, .55, 1); o.location = (s * .52, -.04, 2.16); o.rotation_euler = rad(-4, s * 20, 0); o = torno(curva2([(.17, .06), (.15, .18), (.08, .32), (0, .38)], 8), l2, 48, 180); o.scale = (1, .5, 1); o.location = (s * .53, -.12, 2.17); o.rotation_euler = rad(-4, s * 20, 0)
        cil(.225, .05, bl, (s * .30, -.66, 1.84), (83, 0, 0), .02); cil(.11, .03, ne, (s * .30 - .035, -.715, 1.82), (83, 0, 0), .01); cil(.035, .012, luminoso('#ffffff', 1.5), (s * .30 - .075, -.748, 1.86), (83, 0, 0))
    for k in range(6): x = -.40 + .16 * k; lamina([[(-.07, 0), (.07, 0), (0, -.13)]], .03, bl, .008, 2, pos=(x, -.80 + .05 * abs(x), .955), giro=(90, 0, 0))
    grupo(todos(), (0, 0, -1.40), (0, 0, 13), 1.03); mundo('#eafffa', '#2a9a88', .6); panel((-3.2, -3.4, 3.0), (0, 0, 0), (1.8, 2.8), 200, '#ffffff'); panel((3.6, -1.6, .8), (0, 0, 0), (.8, 3.4), 120, '#ffe6c0'); panel((.4, 3.4, 3.2), (0, 0, .2), (4, 2.4), 280, '#ffffff'); camara((0, -9.4, .35), (0, 0, 0), 84)

"""Escenas de lugares: la Luna, la Tierra, el faro, el escenario, faroles, playa, rana, amonite, carpa, libro."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma
from esc_bebidas import hoja3d
from esc_objetos import calco

# ---------------------------------------------------------------- Luna y Tierra
def m_regolito(c1='#77726c', c2='#b9b2a8'): m = Mat(c1, rug=1, difusa=1, spec=.1); m.pintar(m.mezcla(m.rango(m.ruido(.9, 7, .65), .3, .7), c1, c2)); m.relieve(m.ruido(26, 6, .72), .55, .03); m.relieve(m.ruido(5, 6, .6), .6, .07); return m
def suelo_lunar(semilla=1, tam=40, n=560, amp=.7, crateres=110, libre=(0, 0, 2.4), y0=-9, m=None):
    """Terreno con crateres; queda liso alrededor de libre = (x, y, radio)."""
    g = np.linspace(-.5, .5, n); X, Y = np.meshgrid(g * tam, g * tam + tam / 2 + y0); P = np.stack([X, Y, X * 0], -1).reshape(-1, 3); Z = (ruido3(P, .16, 4, semilla) * amp + ruido3(P, .75, 4, semilla + 2) * amp * .16).reshape(X.shape); rg = np.random.default_rng(semilla); k = np.clip((np.hypot(X - libre[0], Y - libre[1]) - libre[2]) / (libre[2] * .9), 0, 1); Z *= k * k * (3 - 2 * k); q = np.clip((Y - 8) / 22, 0, 1); Z += q ** 2 * 2.2 * (ruido3(P, .10, 5, semilla + 5).reshape(X.shape) + .25)
    for i in range(crateres):
        r = .10 + 1.7 * rg.random() ** 5; cx, cy = (rg.random() - .5) * tam * .9, y0 + rg.random() * tam * .8; d = np.hypot(X - cx, Y - cy) / r; D = math.hypot(cx - libre[0], cy - libre[1])
        if D < libre[2] + r * 1.2 and r > .3: continue
        h = r * .30; Z += np.where(d < 1, h * (1.22 * d ** 2 - 1), h * .22 * np.exp(-np.maximum(d - 1, 0) * 3.6))
    V = np.stack([X, Y, Z], -1).reshape(-1, 3); o = malla('luna', V, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)], m or m_regolito(), ang=180); pi = m_regolito('#6a655f', '#a39c92')
    for i in range(70):
        r = .03 + .16 * rg.random() ** 4; x, y = (rg.random() - .5) * 16, y0 + 2 + rg.random() * 14; a = min(int((y - y0) / tam * n), n - 1); b = min(max(int((x / tam + .5) * n), 0), n - 1); o2 = ico(r, pi, (x, y, Z[a, b] + r * .25), 3, (1, .85, .7), tuple(rg.random(3) * 360)); abollar(o2, r * .5, 1.3 / r, 3, i); liso(o2, 35)
    return Z
def tierra(r, pos, giro=(0, 0, 0), sol_=(-1, -.6, .3), nubes=1.0, luces=0.0, atm=1.4, seg=224):
    m = Mat('#ffffff', rug=.55, spec=.35); c = m.imagen(ETIQ + '/tierra_c.jpg'); n = m.imagen(RAIZ + '/datos/planetas/tierra_nubes.jpg', color=False); k = m.rango(n.outputs[0], .22, .85, 0, nubes); m.pintar(m.mezcla(k, m.mezcla(1.0, c.outputs[0], '#ffffff', 'MULTIPLY'), '#ffffff')); S = Vector(sol_).normalized()
    def dia(M, a, b): g = M.N.new('ShaderNodeNewGeometry'); d = M.N.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; d.inputs[1].default_value = S; M.K.new(g.outputs['Normal'], d.inputs[0]); return M.rango(d.outputs['Value'], a, b)
    if luces: l = m.imagen(ETIQ + '/tierra_luces.jpg', color=False); m.pon('Emission Strength', m.cuenta('MULTIPLY', m.cuenta('MULTIPLY', m.cuenta('POWER', m.rango(l.outputs[0], .20, .85), 1.7), dia(m, .08, -.12)), luces)); m.b.inputs['Emission Color'].default_value = (*lin('#ffb45a'), 1)
    o = esfera(r, m, pos, giro=giro, seg=seg); a = Mat('#000000'); s = next(x for x in a.N if x.type == 'OUTPUT_MATERIAL'); e = a.N.new('ShaderNodeEmission'); e.inputs[0].default_value = (*lin('#5aa8ff'), 1); t = a.N.new('ShaderNodeBsdfTransparent'); x = a.N.new('ShaderNodeAddShader'); w = a.N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .5; f = a.cuenta('POWER', w.outputs[1], 3.2); q = a.cuenta('MULTIPLY', a.cuenta('MULTIPLY', f, dia(a, -.18, .5)), atm); a.K.new(q, e.inputs[1]); a.K.new(e.outputs[0], x.inputs[0]); a.K.new(t.outputs[0], x.inputs[1]); a.K.new(x.outputs[0], s.inputs[0]); o2 = esfera(r * 1.012, a, pos, seg=seg); o2.visible_shadow = False; return o
def media_luna(r, r2, d, n=40):
    """Contorno de una luna creciente abierta hacia +X: circulo de radio r menos otro de radio r2 corrido d."""
    a = math.acos((r * r + d * d - r2 * r2) / (2 * d * r)); b = math.acos((d * d + r2 * r2 - r * r) / (2 * d * r2)); return [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(a, TAU - a, n)] + [(d - r2 * math.cos(t), r2 * math.sin(t)) for t in np.linspace(-b, b, n)][1:-1]
def estrellas(n, m=None, r=120, semilla=3, tam=.16):
    rg = np.random.default_rng(semilla); b = [ico(1, luminoso(c, k), (0, 0, -9999), 1) for c, k in (('#ffffff', 1.2), ('#cfe0ff', .7), ('#ffe6c0', .8))]
    for i in range(n): x, z = (rg.random() - .5) * r * 1.6, (rg.random() - .25) * r * 1.6; o = copia(b[i % 3], (x, r, z)); o.scale = (tam * (.35 + 1.3 * rg.random() ** 5),) * 3
def sombrilla(r, h, c1, c2, n=8, incl=(0, 0, 0), pos=(0, 0, 0), palo='#f3ead8'):
    """Sombrilla de playa de gajos alternados."""
    M = [Mat(c, rug=.7, pelusa=.2, sss=.25, sss_r=(1, .7, .6), sss_e=.05) for c in (c1, c2)]; A = []
    for k in range(n):
        V, F = [], []; a0, a1 = TAU * k / n, TAU * (k + 1) / n
        for i in range(13):
            t = i / 12
            for j in range(9): u = j / 8; a = a0 + (a1 - a0) * u; q = math.sin(t * 1.12) / math.sin(1.12) * r * (1 - .045 * math.sin(math.pi * u) * t); V.append((q * math.cos(a), q * math.sin(a), h - r * .42 * (1 - math.cos(t * 1.12)) / (1 - math.cos(1.12)) - .025 * r * math.sin(math.pi * u) * t))
        for i in range(12):
            for j in range(8): b = i * 9 + j; F.append((b, b + 9, b + 10, b + 1))
        o = malla('gajo', V, F, M[k % 2], ang=180); mod(o, 'SOLIDIFY', thickness=.015); A.append(o); A.append(tubo([(math.sin(t * 1.12) / math.sin(1.12) * r * math.cos(a0) * .99, math.sin(t * 1.12) / math.sin(1.12) * r * math.sin(a0) * .99, h - .02 - r * .42 * (1 - math.cos(t * 1.12)) / (1 - math.cos(1.12))) for t in np.linspace(0, 1, 6)], .010 * r, Mat('#e9e2d4', rug=.4), res=2) if k == 0 else copia(A[1], giro=(0, 0, 360 * k / n)))
    pm = Mat(palo, rug=.35, barniz=.4); A += [tubo([(0, 0, 0), (0, 0, h + .10 * r)], .028 * r, pm, suave=False), esfera(.05 * r, pm, (0, 0, h + .11 * r))]; return grupo(A, pos, incl)
def reposera(c1='#ff5a4a', c2='#fff6e6', pos=(0, 0, 0), giro=(0, 0, 0), e=1.0):
    """Silla de playa plegable de madera y lona a rayas; mira a -Y."""
    ma = madera('#a8703e', '#d8a468', 1.2, 1, .4, .3); A = []; lo = Mat('#ffffff', rug=.8, pelusa=.2); q = lo.N.new('ShaderNodeSeparateXYZ'); lo.K.new(lo.coord('UV'), q.inputs[0]); lo.pintar(lo.rampa(lo.cuenta('FRACT', lo.cuenta('MULTIPLY', q.outputs[1], 4.5)), (0, c1), (.5, c2), modo='CONSTANT'))
    for s in (-1, 1):
        for p, r in (((0, -.95, .02), (0, .85, 1.28)), ((0, -.92, .62), (0, .72, .02))): A.append(tubo([(s * (.46 if p[2] < .1 else .40), p[1], p[2]), (s * (.46 if p[2] < .1 else .40), r[1], r[2])], .036, ma, suave=False))
    for y, z, w in ((.85, 1.28, .5), (-.95, .60, .44), (-.95, .04, .5), (.72, .03, .44)): A.append(tubo([(-w, y, z), (w, y, z)], .032, ma, suave=False))
    P = curva2([(.85, 1.29), (.42, .72), (.0, .38), (-.45, .36), (-.95, .63)], 10); A.append(sub(mod(malla('lona', [(x, y, z) for y, z in P for x in np.linspace(-.38, .38, 13)], [(i * 13 + j, i * 13 + j + 1, (i + 1) * 13 + j + 1, (i + 1) * 13 + j) for i in range(len(P) - 1) for j in range(12)], lo, [(i / (len(P) - 1), j / 12) for i in range(len(P)) for j in range(13)], 180), 'SOLIDIFY', thickness=.015), 1)); return grupo(A, pos, giro, e)
@toma
def selenauta():
    """Sombrilla y reposera en la Luna, con la Tierra enfrente."""
    escena(640, 1280, 110, transp=False, vista='AgX', look='AgX - Medium High Contrast'); suelo_lunar(4, libre=(.1, .4, 2.0), amp=.8); sombrilla(1.22, 2.35, '#ff4f3a', '#fff4e2', 8, (6, -9, 10), (.52, .75, -.05)); reposera(pos=(-.12, .10, .0), giro=(0, 0, 24), e=.92); m = Mat('#ffcf3a', rug=.3, barniz=.6); torno([(0, .02), (.13, .02), (.19, .26), (.20, .28), (.18, .28), (.12, .04), (0, .04)], m, 48).location = (-1.12, -.35, 0); re = Mat('#ff5a4a', rug=.35, barniz=.4); pe = Mat('#ffffff', rug=.4); esfera(.16, pe, (.98, -.42, .15), seg=48); vi = Mat('#ff9a2a', rug=.1, barniz=1, trans=.4); torno([(0, 0), (.10, 0), (.11, .24), (.10, .24), (.09, .02), (0, .02)], vi, 48).location = (-.86, .30, .22); caja((.30, .26, .20), madera('#8a5a30', '#c08a50'), .02, 2, (-.86, .30, .11)); tubo([(-.86, .30, .3), (-.80, .28, .58)], .010, re, suave=False)
    tierra(17, (-9, 74, 27.5), (-22, 12, 128), (-1, -.55, .35), atm=2.0); estrellas(420, r=130, tam=.20); mundo('#05070e', '#05070e', .06); sol((66, 0, -52), 4.6, '#fff6e6', .6); panel((5, -5, 3), (0, 0, .8), (3, 3), 34, '#7ab0ff'); camara((0, -9.6, 1.55), (0, 0, 2.25), 56, corre=(0, -.10))
@toma
def tsuki():
    """Casa rodante en la Luna, con lucecitas."""
    escena(1280, 640, 110, transp=False, vista='AgX', look='AgX - Medium High Contrast'); suelo_lunar(9, libre=(1.3, .5, 2.6), amp=.8); cr = Mat('#fff0d6', rug=.22, barniz=.8); te = Mat('#e8583a', rug=.22, barniz=.8); al = acero(.2); ne = Mat('#18181c', rug=.7); ve = luminoso('#ffbe5a', 3.2); A = []
    P = curva2([(-1.30, .42), (-1.42, .80), (-1.34, 1.42), (-.95, 1.78), (0, 1.86), (.95, 1.76), (1.36, 1.38), (1.42, .80), (1.30, .42)], 8); S = lambda k: [(x * k, z) for x, z in P]; Y = [(-.72, .965), (-.68, .992), (-.60, 1.0), (.60, 1.0), (.68, .992), (.72, .965)]; R = [[(x * k, y, (z - 1.1) * k + 1.1) for x, z in P] for y, k in Y]; A.append(loft(R, cr, ang=50)); fr = [(x, z) for x, z in P if z < .98]; A.append(lamina([[(-1.425, .42), (1.425, .42), (1.435, .72), (1.43, .95), (-1.43, .95), (-1.435, .72)]], 1.462, te, .02, 2, pos=(0, 0, 0), giro=(90, 0, 0))); A.append(caja((2.90, 1.475, .035), al, .01, 2, (0, 0, .96)))
    for x, w in ((-.72, .56), (.78, .56)): A += [lamina([rrect(w, .42, .12)], .02, ve, 0, pos=(x, -.735, 1.30), giro=(90, 0, 0)), lamina([rrect(w + .09, .51, .15), rrect(w, .42, .12)], .05, al, .012, 2, pos=(x, -.735, 1.30), giro=(90, 0, 0)), caja((w, .02, .02), al, 0, pos=(x, -.75, 1.30)), caja((.02, .02, .42), al, 0, pos=(x, -.75, 1.30))]
    A += [lamina([rrect(.50, 1.12, .14)], .03, te, .008, 2, pos=(.03, -.735, .98), giro=(90, 0, 0)), lamina([rrect(.30, .30, .15)], .03, ve, 0, pos=(.03, -.752, 1.30), giro=(90, 0, 0)), toro(.155, .02, al, (.03, -.765, 1.30), (90, 0, 0), 48, 10), esfera(.025, al, (.20, -.77, .95))]
    for y in (-.62, .62): A += [cil(.34, .20, ne, (-.10, y + .10, .34), (90, 0, 0), .05), cil(.19, .215, al, (-.10, y + .107, .34), (90, 0, 0), .02)]
    A += [tubo([(1.35, 0, .45), (2.0, 0, .40), (2.06, 0, .10)], .05, al, suave=False), torno([(0, 0), (.14, 0), (.17, .10), (.05, .16), (0, .16)], al, 32)]; A[-1].location = (.55, .1, 1.86); an = [tubo([(-.9, .3, 1.8), (-.9, .3, 2.5)], .012, al, suave=False), esfera(.05, luminoso('#ff3a2a', 9), (-.9, .3, 2.53))]; di = torno(curva2([(0, 0), (.20, .03), (.36, .14)], 6), al, 48, 180); di.location = (.9, .2, 2.02); di.rotation_euler = rad(0, -48, 0); A += an + [di]; g = grupo(A, (1.62, .7, -.02), (0, 0, 17), 1.02)
    tl = Mat('#ffffff', rug=.8); q = tl.N.new('ShaderNodeSeparateXYZ'); tl.K.new(tl.coord('UV'), q.inputs[0]); tl.pintar(tl.rampa(tl.cuenta('FRACT', tl.cuenta('MULTIPLY', q.outputs[0], 7)), (0, '#e8583a'), (.5, '#fff0d6'), modo='CONSTANT')); T = lambda u, v: (-1.25 + 2.5 * u, -.74 - 1.15 * v, 1.70 - .38 * v - .10 * math.sin(math.pi * v)); n = 30; to = malla('toldo', [T(i / n, j / 8) for i in range(n + 1) for j in range(9)], [(i * 9 + j, i * 9 + j + 1, (i + 1) * 9 + j + 1, (i + 1) * 9 + j) for i in range(n) for j in range(8)], tl, [(i / n, j / 8) for i in range(n + 1) for j in range(9)], 180); mod(to, 'SOLIDIFY', thickness=.02); G = [to]
    for x in (-1.22, 1.22): G.append(tubo([(x, -1.88, 0), (x, -1.88, 1.31)], .018, al, suave=False))
    bo = luminoso('#ffd07a', 14); P = curva([(-3.4, -2.2, 1.9), (-2.4, -2.05, 1.52), (-1.22, -1.88, 1.42), (0, -1.90, 1.22), (1.22, -1.88, 1.42)], 6); G.append(tubo([tuple(p) for p in P], .008, ne, suave=False)); G += [esfera(.036, bo, (p.x, p.y, p.z - .05), seg=16) for p in P[1::2]]; G.append(tubo([(-3.4, -2.2, 0), (-3.4, -2.2, 1.95)], .02, al, suave=False)); [punto((x, y, z), 9, '#ffc070', .05) for x, y, z in ((1.0, -1.0, .95), (.2, -1.4, .9), (2.2, -.6, 1.0))]; grupo(G, (1.62, .7, -.02), (0, 0, 17), 1.02); reposera('#2f8f9a', '#fff0d6', (.72, -1.05, 0), (0, 0, -14), .62); reposera('#2f8f9a', '#fff0d6', (1.62, -1.02, 0), (0, 0, 20), .62)
    tierra(9, (-28, 80, 22.5), (-18, 8, -60), (-1, -.55, .3), atm=2.0); estrellas(360, r=130, tam=.18); mundo('#05070e', '#05070e', .06); sol((70, 0, -58), 3.4, '#fff2e0', .6); panel((5, -5, 3), (1, 0, .8), (3, 3), 26, '#6aa0ff'); camara((-.2, -9.2, 1.5), (.28, 0, 1.48), 52)

# ---------------------------------------------------------------- hotel lunar
@toma
def lodge():
    """Hotel de cupulas con letrero de neon."""
    escena(880, 880, 110, transp=False, vista='AgX', look='AgX - Medium High Contrast'); suelo_lunar(14, libre=(0, 1.0, 3.2), amp=.8); bl = Mat('#f4efe6', rug=.62, barniz=.12); al = acero(.3); ve = luminoso('#ffc060', 4.0); ne = Mat('#17171c', rug=.5)
    def cupula(x, y, r, n=14):
        torno([(r, 0), (r, .22 * r)] + [(r * math.cos(a), .22 * r + r * .86 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 24)], bl, 128, 60).location = (x, y, 0); toro(r * 1.01, .03 * r, al, (x, y, .22 * r))
        for k in range(n):
            a = TAU * k / n + .1
            if math.sin(a) > .5: continue
            for z, w in ((.42, .16), (.68, .12)): q = math.asin((z - .22) / .86); c = r * math.cos(q) * 1.004; o = lamina([rrect(w * r, w * 1.15 * r, .05 * r)], .03 * r, ve, 0, pos=(x + c * math.cos(a), y + c * math.sin(a), z * r)); o.rotation_euler = Vector((math.cos(a) * math.cos(q), math.sin(a) * math.cos(q), math.sin(q))).to_track_quat('Z', 'Y').to_euler(); o2 = lamina([rrect(w * 1.3 * r, w * 1.45 * r, .07 * r), rrect(w * r, w * 1.15 * r, .05 * r)], .05 * r, al, .006); o2.location = o.location; o2.rotation_euler = o.rotation_euler
    cupula(.0, 1.6, 1.45, 18); cupula(-1.95, .9, .82); cupula(1.95, 1.0, .90); 
    for x0, x1, y in ((-1.4, -.9, 1.1), (.9, 1.4, 1.15)): cil(.30, 1.3, bl, (x0 - .4, y, .30), (0, 90, 0))
    lamina([rrect(.66, .92, .2)], .5, bl, .03, 2, pos=(0, .18, .42), giro=(90, 0, 0)); lamina([rrect(.46, .72, .14)], .52, ve, 0, pos=(0, .16, .40), giro=(90, 0, 0)); caja((.02, .53, .72), al, 0, pos=(0, .155, .40)); [cil(.22, .06, Mat('#e8583a', rug=.4), (0, -.3 - .0, .01), b=.01) for _ in range(1)]; X, Y = -1.22, -.55
    for dx in (-.32, .32): caja((.07, .07, 2.5), al, .01, 1, (X + dx, Y, 1.25))
    caja((1.62, .16, .62), ne, .05, 3, (X, Y - .05, 2.46)); ro = luminoso('#ff3a5a', 9); az = luminoso('#5ae0ff', 7); am = luminoso('#ffc83a', 9); texto3d('LUNAR', 'bebas', .50, .05, .01, ro, (X, Y - .16, 2.47), sep=1.08); P = [(X - .98, Y - .1, 1.78), (X + .62, Y - .1, 1.78)]; caja((1.34, .14, .48), ne, .05, 3, (X + .06, Y - .05, 1.86)); texto3d('LODGE', 'bebas', .42, .05, .01, am, (X + .06, Y - .15, 1.87), sep=1.08); lu = media_luna(.19, .16, .10); lamina([lu], .06, am, .01, 2, pos=(X, Y - .05, 3.02), giro=(90, 0, 18)); toro(.27, .016, az, (X, Y - .05, 3.02), (90, 0, 0), 64, 8); punto((X, Y - .8, 2.2), 16, '#ff6a7a', .2); punto((0, -.4, .7), 16, '#ffb45a', .15)
    for k in range(7): esfera(.035, am, (-.62 + .20 * k, -.92, .05), seg=12)
    tierra(13, (17, 78, 24), (-24, 10, 60), (-1, -.55, .35), atm=2.0); estrellas(380, r=130, tam=.18); mundo('#05070e', '#05070e', .06); sol((68, 0, -50), 3.4, '#fff2e0', .6); panel((5, -5, 3), (0, 0, .8), (3, 3), 30, '#6aa0ff'); camara((0, -9.4, 1.35), (0, 0, 1.78), 58)

# ---------------------------------------------------------------- capsula que vuelve
@toma
def reentry():
    """Capsula con el escudo al rojo; la estela se pinta despues."""
    escena(640, 1280, 100); bl = Mat('#6a625a', rug=.55, metal=.3); bl.pintar(bl.mezcla(bl.rango(bl.ruido(3, 6), .35, .7), '#3a342f', '#9a8d80')); bl.relieve(bl.ruido(20, 5), .3, .02); es = Mat('#2a0a02', rug=.8, emi='#ff6a14', k=7); q = es.N.new('ShaderNodeSeparateXYZ'); es.K.new(es.coord(), q.inputs[0]); es.K.new(es.rampa(es.rango(q.outputs[2], -.42, .02), (0, '#fff2c0'), (.35, '#ffb03a'), (.7, '#ff4a0a'), (1, '#7a1002')), es.b.inputs['Emission Color']); P = curva2([(0, -.38), (.55, -.33), (1.0, -.17), (1.16, .0)], 10) + [(1.15, .06)]; A = [torno(P, es, 128, 60), torno([(1.15, .05), (1.13, .12), (.98, .42), (.66, 1.02), (.46, 1.36), (.40, 1.42), (0, 1.44)], bl, 128, 40), torno([(.41, 1.42), (.41, 1.55), (.36, 1.60), (0, 1.60)], Mat('#8a8078', rug=.4, metal=.6), 64)]
    vi = Mat('#0a1420', rug=.04, barniz=1, emi='#ffb060', k=.35); ma = acero(.35, '#a89a8c')
    for g in (-118, -62): a = math.radians(g); z = .74; r = np.interp(z, [.42, 1.02], [.98, .66]); n = Vector((math.cos(a) * .88, math.sin(a) * .88, .47)); o = lamina([rrect(.30, .26, .09)], .03, vi, .006, 2, pos=(r * math.cos(a) * 1.005, r * math.sin(a) * 1.005, z)); o.rotation_euler = n.to_track_quat('Z', 'Y').to_euler(); o2 = lamina([rrect(.40, .36, .12), rrect(.30, .26, .09)], .05, ma, .010, 2, pos=tuple(o.location)); o2.rotation_euler = o.rotation_euler; A += [o, o2]
    for k in range(10): a = TAU * k / 10; A.append(tubo([(1.10 * math.cos(a), 1.10 * math.sin(a), .16), (.68 * math.cos(a), .68 * math.sin(a), 1.0), (.47 * math.cos(a), .47 * math.sin(a), 1.35)], .012, ma, suave=False))
    a = math.radians(-90); pu = lamina([rrect(.36, .44, .08)], .02, Mat('#7d7268', rug=.45, metal=.4), .008, 2, pos=(0, -.925, .48)); pu.rotation_euler = Vector((0, -.88, .47)).to_track_quat('Z', 'Y').to_euler(); A.append(pu); g = grupo(A, (-.28, 0, -.62), (0, 0, 0), .66); g.rotation_euler = (Matrix.Rotation(math.radians(28), 3, 'Y') @ Matrix.Rotation(math.radians(20), 3, 'X')).to_euler(); mundo('#1a2440', '#ff6a1a', .22); punto((-.9, -.9, -1.6), 260, '#ff7a1a', .5); punto((.4, -1.3, -1.5), 170, '#ff9a3a', .5); panel((2.6, -1.6, 2.4), (0, 0, 0), (1, 3), 110, '#6a9aff'); panel((-2.8, -.6, 1.2), (0, 0, 0), (1, 3), 70, '#ff8a4a'); camara((0, -10, 0), (0, 0, 0), 84)

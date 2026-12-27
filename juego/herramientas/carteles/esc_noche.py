"""Escenas de luces: faroles, amonite, carpa de circo, luna de marquesina, bola de disco, reloj de bolsillo, engranajes."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma
from esc_lugares import media_luna
from esc_objetos import aguja

# ---------------------------------------------------------------- faroles
def farol(letra=None, R=1.0, k=1.0):
    """Farol de tela roja con gajos, tapas doradas y borlas. letra: dibujo pegado al frente."""
    z = np.linspace(-.80, .80, 49); P = [(R * (1 - (abs(q) / .92) ** 2.5) ** .42 * .98, q * .86 * R) for q in z]; m = Mat('#c80d10', rug=.45, pelusa=.3, pelusa_c='#ff8a5a', emi='#ff2a0c', k=1.0); f = m.N.new('ShaderNodeLayerWeight'); f.inputs[0].default_value = .5; c = m.rampa(f.outputs[1], (0, '#ff6a10'), (.30, '#f52a06'), (.72, '#b80806'), (1, '#4a0205')); m.K.new(c, m.b.inputs['Emission Color']); m.b.inputs['Emission Strength'].default_value = .92 * k; m.relieve(m.ondas(26, 0, 0, 'Z'), .15, .01)
    au = Mat('#e8b04a', rug=.25, metal=1); A = [torno(P, m, 240, 180, radio=lambda a, r, q: r * (1 + .022 * abs(math.cos(a * 10))))]; z0, z1 = P[0][1], P[-1][1]
    for s, y in ((1, z1), (-1, z0)): r = P[0][0]; A.append(torno([(0, y + s * .10 * R), (r * .92, y + s * .10 * R), (r * 1.0, y + s * .08 * R), (r * 1.06, y + s * .02 * R), (r * 1.06, y - s * .02 * R), (r * .9, y - s * .03 * R)], au, 96, 40)); A.append(toro(r * 1.05, .018 * R, au, (0, 0, y + s * .03 * R)))
    A += [tubo([(0, 0, z1 + .1 * R), (0, 0, z1 + .42 * R)], .014 * R, au, suave=False), toro(.07 * R, .016 * R, au, (0, 0, z1 + .46 * R), (90, 0, 0), 48, 10)]; bo = Mat('#e01812', rug=.55, pelusa=.5, pelusa_c='#ffb070', emi='#7a0806', k=.5); am = Mat('#f0b84a', rug=.4, emi='#6a3a08', k=.5); rg = np.random.default_rng(3); A += [tubo([(0, 0, z0 - .1 * R), (0, 0, z0 - .34 * R)], .016 * R, am, suave=False), esfera(.055 * R, au, (0, 0, z0 - .20 * R)), torno([(.03 * R, z0 - .30 * R), (.075 * R, z0 - .33 * R), (.075 * R, z0 - .42 * R), (.055 * R, z0 - .44 * R)], am, 48, 60)]
    for i in range(70): a, q = rg.random() * TAU, math.sqrt(rg.random()) * .06 * R; A.append(tubo([(q * math.cos(a), q * math.sin(a), z0 - .42 * R), (q * 1.25 * math.cos(a), q * 1.25 * math.sin(a), z0 - .8 * R), (q * 1.35 * math.cos(a) + .01 * rg.random(), q * 1.35 * math.sin(a), z0 - (1.10 + .06 * rg.random()) * R)], .006 * R, bo, res=1, paso=3))
    if letra:
        d = Mat('#1c0402', rug=.8); i = d.imagen(archivo(letra)); d.pintar(i.outputs[0]); d.pon('Alpha', i.outputs[1]); a = math.radians(43); q = [p for p in P if abs(p[1]) < .60 * R]; o = torno([(r + .028 * R, y) for r, y in q], d, 96, 180, (-math.pi / 2 - a, -math.pi / 2 + a)); o.visible_shadow = False; A.append(o)
    return A
@toma
def dengui():
    """Cuatro faroles con una letra cada uno; muchos mas atras, fuera de foco."""
    escena(640, 1280, 100, transp=False, expo=-.1); 
    for i, (x, y, z, e, g) in enumerate(((-.50, 0, 1.36, .56, -8), (.50, -.3, .62, .60, 10), (-.46, -.5, -.16, .62, -6), (.42, -.9, -.96, .66, 8))): grupo(farol(f'farol_{i}', 1.0), (x, y, z), (0, 0, g), e)
    b = [juntar([en_malla(o) for o in farol(None, 1.0, .85)])]; rg = np.random.default_rng(8)
    for i in range(46): y = 3 + 15 * rg.random(); s = 1 + y / 10.4; o = copia(b[0], ((rg.random() - .5) * 3.2 * s, y, (rg.random() - .42) * 5.4 * s), (0, 0, rg.random() * 60)); o.scale = (.62,) * 3
    b[0].location = (0, 0, -99); malla('f', [(-40, 24, -40), (40, 24, -40), (40, 24, 40), (-40, 24, 40)], [(0, 1, 2, 3)], luminoso('#23030a', 1)); mundo('#4a1016', '#1a0408', .3); [punto(p, 26, '#ff6a2a', .3) for p in ((0, -1.6, .6), (0, -1.8, -.6))]; panel((-3, -4, 3.4), (0, 0, .2), (1.4, 2.4), 60, '#ffd0a0'); panel((3.4, -2, 1), (0, 0, 0), (.8, 3), 40, '#ff8a6a'); camara((0, -10.4, .1), (0, 0, .1), 84, fstop=.55, foco=(0, -.9, 0))

# ---------------------------------------------------------------- amonite
@toma
def deeptime():
    """Amonite con brillo de nacar, sobre piedra oscura."""
    escena(640, 1280, 120, transp=False); b = .115; T = TAU * 5.3; n, k = 2300, 40; V, F, C = [], [], []; pal = [ln(c) for c in ('#8a2408', '#e07018', '#f6bc42', '#e8a030', '#b8481a', '#c8a83a', '#4a9a6a', '#d8641a')]; Q = []
    for i in range(n):
        t = T * i / (n - 1); r = 1.10 * math.exp(b * (t - T)); w = r * .285; ri = abs(math.sin(t * 27 / 2)); rib = ri ** .7; ab = min(1, (T - t) / .5)
        for j in range(k): a = TAU * j / k; ca, sa = math.cos(a), math.sin(a); ex = max(0, ca); e = 1 + .15 * (rib - .5) * (.35 + .65 * abs(sa) ** .6 + .3 * ex); x = r * .735 + w * ca * e; y = -w * 1.12 * sa * e * (1 - .12 * ex); V.append((x * math.cos(t), y, x * math.sin(t))); Q.append((t, rib, a, r))
    F = [(i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j) for i in range(n - 1) for j in range(k)]; F += [tuple(range(k - 1, -1, -1)), tuple((n - 1) * k + j for j in range(k))]; Q = np.array(Q, 'f4'); P = np.array(V, 'f4'); h = ruido3(P * [1, 1, 1], 1.7, 4, 3) * 2.2 + ruido3(P, 6, 3, 5) * .8 + Q[:, 0] * .12; f = (h % len(pal)); i0 = f.astype(int) % len(pal); i1 = (i0 + 1) % len(pal); u = (f - f.astype(int))[:, None]; u = u * u * (3 - 2 * u); PA = np.array(pal); C = PA[i0] * (1 - u) + PA[i1] * u; g = np.clip(1 - Q[:, 1] * 1.25, 0, 1)[:, None]; C = C * (1 - g * .85) + ln('#1c0d06') * g * .85; cen = np.clip(1 - Q[:, 3] / .16, 0, 1)[:, None]; C = C * (1 - .6 * cen) + ln('#8a4a1a') * .6 * cen
    m = Mat('#ffffff', rug=.24, metal=.55, barniz=1, barniz_rug=.06); m.pintar(m.atributo()); m.relieve(m.ruido(34, 5, .7), .22, .012); m.relieve(m.celdas(12, rasgo='DISTANCE_TO_EDGE'), .22, .012); o = malla('amonite', V, F, m, ang=180); colorear(o, C); grupo([o], (.0, -.10, .36), (0, 24, 0), .93); g = [q for q in bpy.context.scene.objects if q.type == 'EMPTY'][-1]; g.rotation_euler = rad(4, 200, 14)
    pi = Mat('#1b1613', rug=.8, spec=.4); pi.pintar(pi.mezcla(pi.rango(pi.ruido(1.6, 6), .35, .7), '#0e0b09', '#3a2c20')); pi.relieve(pi.ruido(7, 8, .68), .8, .10); pi.relieve(pi.ruido(40, 5, .7), .4, .015); N = 220; gx = np.linspace(-4, 4, N); X, Z = np.meshgrid(gx, gx * 1.2); p = np.stack([X, X * 0, Z], -1).reshape(-1, 3); d = np.hypot(X, Z - .36).reshape(-1); Y = .55 - ruido3(p, .55, 6, 4) * .40 - .50 * np.clip((d - 1.10) / 1.2, 0, 1); p[:, 1] = Y; malla('roca', p, [(a * N + c, a * N + c + 1, (a + 1) * N + c + 1, (a + 1) * N + c) for a in range(N - 1) for c in range(N - 1)], pi, ang=180)
    mundo('#7a6248', '#1c120c', .30); panel((-3.2, -2.6, 3.4), (0, 0, .3), (.9, 2.6), 420, '#ffe2b8'); panel((3.4, -1.2, 1.2), (0, 0, .2), (.5, 3.2), 120, '#9ad0ff'); panel((.6, -4.5, -2.2), (0, 0, .2), (2, .8), 40, '#ffb070'); foco((-.4, -5.5, 5.2), (0, .8, .4), 260, '#ffd9a0', 26, .8, .3); camara((0, -10.4, 0), (0, 0, 0), 84)

# ---------------------------------------------------------------- carpa
@toma
def bravolini():
    """Carpa rayada con lamparitas y banderines."""
    escena(640, 1280, 100); N = 16; ro, cr = '#c8141c', '#fff0d2'; m = Mat('#ffffff', rug=.6, pelusa=.25, sss=.08, sss_r=(1, .5, .3), sss_e=.08); c = m.N.new('ShaderNodeTexCoord'); s = m.N.new('ShaderNodeSeparateXYZ'); m.K.new(c.outputs['Object'], s.inputs[0]); a = m.cuenta('ARCTAN2', s.outputs[1], s.outputs[0]); m.pintar(m.rampa(m.cuenta('FRACT', m.cuenta('ADD', m.cuenta('MULTIPLY', a, N / TAU / 1.0), .5)), (0, ro), (.5, cr), modo='CONSTANT')); au = Mat('#f0bc52', rug=.22, metal=1); bo = luminoso('#ffd07a', 9); ne = Mat('#2a0a0a', rug=.9)
    fe = lambda q, k: 1 - k * (1 - abs(math.cos(q * N / 2))) ; te = curva2([(1.10, .98), (.86, 1.18), (.52, 1.60), (.27, 2.12), (.12, 2.60)], 12); A = [torno(te, m, 384, 180, radio=lambda q, r, z: r * fe(q, .10 * min(1, (2.6 - z) / .4)))]; A.append(torno([(1.05, -.02), (1.045, .5), (1.04, .99)], m, 384, 180, arco=(-math.pi / 2 + .235, 1.5 * math.pi - .235), radio=lambda q, r, z: r * (1 + .018 * math.cos(q * N * 2))))
    va = Mat('#b80f18', rug=.6, pelusa=.25); V, F = [], []; n = 480
    for i in range(n):
        q = TAU * i / n; sc = abs(math.sin(q * N / 2))
        for j in range(5): t = j / 4; r = (1.10 + .035 * t) * fe(q, .10) + .012; V.append((r * math.cos(q), r * math.sin(q), .99 - t * (.10 + .13 * sc ** .7)))
    F = [(i * 5 + j, i * 5 + j + 1, ((i + 1) % n) * 5 + j + 1, ((i + 1) % n) * 5 + j) for i in range(n) for j in range(4)]; o = malla('faldon', V, F, m, ang=180); mod(o, 'SOLIDIFY', thickness=.012); A.append(o); A.append(tubo([(V[i * 5 + 4][0] * 1.004, V[i * 5 + 4][1] * 1.004, V[i * 5 + 4][2]) for i in range(n)], .010, au, cerrado=True, suave=False, res=3)); A.append(tubo([((1.10 * fe(TAU * i / n, .10) + .03) * math.cos(TAU * i / n), (1.10 * fe(TAU * i / n, .10) + .03) * math.sin(TAU * i / n), .99) for i in range(n)], .018, au, cerrado=True, suave=False, res=4))
    for i in range(N):
        q = TAU * i / N
        if math.sin(q) > .35: continue
        for (r, z) in te[2:-6:5]: rr = r * fe(q, 0) + .02; A.append(esfera(.021, bo, (rr * math.cos(q), rr * math.sin(q), z + .01), seg=12))
        A.append(esfera(.026, bo, (1.155 * math.cos(q), 1.155 * math.sin(q), .985), seg=12))
    A += [torno([(.12, 2.58), (.15, 2.60), (.15, 2.66), (.10, 2.68), (.10, 2.80), (.14, 2.82), (.14, 2.86), (0, 2.90)], au, 64, 40), tubo([(0, 0, 2.86), (0, 0, 3.32)], .014, au, suave=False), esfera(.04, au, (0, 0, 3.34))]; ba = Mat('#ffcf3a', rug=.6, pelusa=.2); g = np.linspace(0, 1, 24); V = [(.015 + .50 * t, .05 * math.sin(t * 7) * t, 3.17 + s_ * .13 * (1 - t)) for t in g for s_ in (-1, 1)]; A.append(malla('bandera', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(23)], ba, ang=180))
    A += [malla('dentro', [(-.4, -.70, -.02), (.4, -.70, -.02), (.4, -.70, 1.0), (-.4, -.70, 1.0)], [(0, 1, 2, 3)], luminoso('#ffb03a', 2.6))]
    for s_ in (-1, 1): V = [(s_ * (.27 - (.225 - .20 * math.sin(min(1, (1 - t) / .62) * math.pi / 2)) * (1 - u)), -1.045 + .012 * math.sin(u * 22), t * .98) for t in np.linspace(0, 1, 30) for u in np.linspace(0, 1, 14)]; A.append(mod(malla('cortina', V, [(i * 14 + j, i * 14 + j + 1, (i + 1) * 14 + j + 1, (i + 1) * 14 + j) for i in range(29) for j in range(13)], va, ang=180), 'SOLIDIFY', thickness=.01)); A.append(tubo([(s_ * .262, -1.06, 0), (s_ * .262, -1.06, .97)], .018, au, suave=False)); A.append(esfera(.03, bo, (s_ * .262, -1.075, .12), seg=12)); A += [esfera(.020, bo, (s_ * .262, -1.082, .12 + .12 * k), seg=12) for k in range(1, 7)]
    ta = lamina([rrect(.78, .24, .12)], .05, va, .012, 3, pos=(0, -1.16, .90), giro=(90, 0, 0)); A += [ta, lamina([rrect(.83, .29, .145), rrect(.76, .22, .11)], .065, au, .010, 3, pos=(0, -1.155, .90), giro=(90, 0, 0)), texto3d('BRAVOLINI', 'shrikhand', .155, .012, .003, Mat('#ffe6a8', rug=.3, metal=.7, emi='#ffcf7a', k=.7), (0, -1.225, .905))]
    es = [(((.13 if i % 2 == 0 else .055) * math.sin(TAU * i / 10)), ((.13 if i % 2 == 0 else .055) * math.cos(TAU * i / 10))) for i in range(10)]; A.append(lamina([es], .04, Mat('#ffd27a', rug=.25, metal=.6, emi='#ffb84a', k=.6), .008, 2, pos=(0, -1.22, 1.15), giro=(90, 0, 0)))
    for s_ in (-1, 1): P = [(0, -.05, 2.72), (s_ * .55, -.5, 1.62), (s_ * 1.42, -.85, 1.05)]; L = curva(P, 14); A.append(tubo([tuple(p) for p in L], .006, ne, suave=False, res=2)); cs = [Mat(c, rug=.6, pelusa=.2, emi=c, k=.12) for c in ('#ffcf3a', '#1fa0c8', '#ff6a3a', '#fff0d2')]; A += [malla('b', [(L[i].x - .05, L[i].y, L[i].z), (L[i].x + .05, L[i].y, L[i].z), (L[i].x, L[i].y - .02, L[i].z - .13)], [(0, 1, 2)], cs[i // 2 % 4]) for i in range(2, len(L) - 1, 2)]
    grupo(A, (0, 0, -1.66), (0, 0, 0), .945); mundo('#5a4a8a', '#2a0a14', .5); punto((0, -.55, -1.2), 26, '#ffb04a', .15); panel((-3.2, -4.4, 1.2), (0, 0, -.4), (1.6, 2.8), 200, '#ffe0b8'); panel((3.4, -2.2, 1.6), (0, 0, -.2), (.9, 3.2), 150, '#8a9aff'); panel((.2, 3.6, 3.4), (0, 0, .2), (4, 2), 220, '#ff9ad0'); foco((0, -5.0, -2.2), (0, 0, .4), 120, '#ffb060', 40, .8, .3); camara((0, -10.4, -.9), (0, 0, -.18), 84)

# ---------------------------------------------------------------- luna de marquesina
@toma
def moonbeam():
    """Luna de chapa roja con lamparitas; galera y baston; telon y tablas."""
    escena(640, 1280, 110, transp=False, expo=-.1); ro = Mat('#a80c1c', rug=.28, barniz=.9); au = Mat('#f0bc52', rug=.16, metal=1); bo = luminoso('#ffd68a', 11); ca = Mat('#fff2c8', rug=.3, emi='#ffcf7a', k=.5); L = lambda r, r2, d: media_luna(r, r2, d, 90); A = [lamina([L(1.02, .80, .40)], .10, ro, .012, 3), lamina([L(1.07, .755, .405), L(1.02, .80, .40)], .22, au, .012, 3, pos=(0, 0, .06)), lamina([L(.935, .865, .385), L(.915, .885, .383)], .03, au, .006, 2, pos=(0, 0, .055))]
    def fila(R, r2, d, k, m): 
        a = math.acos((R * R + d * d - r2 * r2) / (2 * d * R)); return [(R * math.cos(t), R * math.sin(t)) for t in np.linspace(a * 1.0 + k, TAU - a - k, m)]
    a0 = math.radians(74)
    for t in np.linspace(a0, TAU - a0, 25): 
        i0 = np.array([math.cos(t), math.sin(t)]); R1, d2, R2 = 1.02, .40, .80; b = d2 * i0[0]; q = b * b - d2 * d2 + R2 * R2; ri = b + math.sqrt(q) if q > 0 else 0; ri = min(ri, R1 - .02); an = R1 - ri
        for f in ([.5] if an < .20 else [.28, .72] if an < .44 else [.18, .5, .82]): r = ri + an * f; x, y = r * i0[0], r * i0[1]; A += [torno([(0, 0), (.040, 0), (.034, .03), (0, .03)], au, 20, 40), esfera(.034, bo, (x, y, .108), (1, 1, 1.15), seg=16)]; A[-2].location = (x, y, .05)
    g = grupo(A, (.10, .1, .62), (90, -18, 0), .98); g.rotation_euler = (Matrix.Rotation(math.radians(-8), 3, 'Z') @ Matrix.Rotation(math.radians(20), 3, 'Y') @ Matrix.Rotation(math.radians(90), 3, 'X')).to_euler()
    ne = Mat('#0d0b12', rug=.42, pelusa=.7, pelusa_c='#6a5a8a'); ci = Mat('#c2142c', rug=.35, pelusa=.4); G = [torno([(0, .0), (.30, .0), (.31, .03), (.335, .50), (.33, .56), (.31, .575), (0, .575)], ne, 128, 40), torno([(.29, .02), (.40, .0), (.50, .018), (.525, .05), (.515, .062), (.49, .04), (.40, .022), (.29, .045)], ne, 128, 60, radio=None), torno([(.314, .03), (.322, .16), (.318, .165), (.31, .165)], ci, 128, 60)]; deformar(G[1], lambda a: a + np.stack([a[:, 0] * 0, a[:, 0] * 0, .10 * (a[:, 0] / .5) ** 2 * np.clip((np.hypot(a[:, 0], a[:, 1]) - .3) / .2, 0, 1)], 1)); g = grupo(G, (.60, -.42, 1.40), (0, 0, 0), .92); g.rotation_euler = (Matrix.Rotation(math.radians(20), 3, 'Y') @ Matrix.Rotation(math.radians(14), 3, 'X')).to_euler()
    bl = Mat('#fff6e6', rug=.2, barniz=.8); B = [tubo([(0, 0, -1.02), (0, 0, 1.02)], .030, ne, suave=False), tubo([(0, 0, .84), (0, 0, 1.03)], .031, bl, suave=False), tubo([(0, 0, -1.03), (0, 0, -.84)], .031, bl, suave=False)]; g = grupo(B, (.24, -.62, -.42), (0, 0, 0), .92); g.rotation_euler = (Matrix.Rotation(math.radians(38), 3, 'Y')).to_euler()
    te = Mat('#8a0a1e', rug=.55, pelusa=1, pelusa_c='#ff5a6a'); n, h = 420, 26
    for s in (-1, 1):
        V = []
        for i in range(h):
            t = i / (h - 1); z = -2.2 + 5.6 * t; w = .52 + 1.5 * max(0, (t - .42) / .58) ** 1.7 + .10 * (1 - t) - .10 * math.exp(-((t - .30) / .10) ** 2)
            for j in range(n): u = j / (n - 1); x = s * (1.75 - (w + .30) * u * 1.0); V.append((x, 1.1 + .13 * math.sin(u * 46 + 1.6 * math.sin(t * 3 + u * 3)) + .05 * math.sin(u * 101) + .25 * u, z))
        malla('telon', V, [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(h - 1) for j in range(n - 1)], te, ang=180)
    fo = Mat('#1a0a3a', rug=.9, emi='#1c0a4a', k=.35); malla('fondo', [(-9, 3.4, -6), (9, 3.4, -6), (9, 3.4, 9), (-9, 3.4, 9)], [(0, 1, 2, 3)], fo); ta = madera('#3a160c', '#7a3a1c', .8, 1, .16, .8); [caja((.36, 9, .1), ta, .008, 2, (-2.7 + .365 * i, 1.2, -1.95)) for i in range(16)]
    mundo('#3a2a6a', '#1a0610', .25); foco((-1.6, -3.4, 5.2), (.1, 0, .5), 420, '#ffe6c0', 34, .5, .15); foco((2.2, -3.6, 4.6), (.3, -.3, .9), 260, '#ffb0d0', 34, .5, .15); panel((-2.6, -4.2, .6), (0, 0, .4), (1.0, 2.4), 120, '#fff0dc'); panel((3.0, -3.4, -.4), (1.4, 1, 0), (1.0, 3), 90, '#ff9ab0'); panel((0, 2.9, 1.0), (0, 0, .6), (3, 3), 90, '#6a5aff'); punto((-.2, -.7, .6), 40, '#ffc060', .3); camara((0, -10.4, .1), (0, 0, .22), 80, corre=(0, -.045))

# ---------------------------------------------------------------- bola de disco
@toma
def saturno():
    """Bola de espejos con anillos."""
    escena(880, 880, 110, rebotes=8); rg = np.random.default_rng(5); V, F, C = [], [], []; NR = 34; R = 1.10; M = [Mat(c, rug=.05, metal=1) for c in ('#f2f0ff', '#dcd6ff', '#ffe6fa')]; mi = []
    for i in range(NR):
        l0 = math.pi * (i / NR - .5); l1 = math.pi * ((i + 1) / NR - .5); lm = (l0 + l1) / 2; n = max(5, round(TAU * math.cos(lm) / (math.pi / NR)))
        for k in range(n):
            a0, a1 = TAU * k / n, TAU * (k + 1) / n; g = .07; am = (a0 + a1) / 2; q = [(l0 + (l1 - l0) * u, a0 + (a1 - a0) * v) for u, v in ((g, g), (g, 1 - g), (1 - g, 1 - g), (1 - g, g))]; c = Vector((math.cos(lm) * math.cos(am), math.cos(lm) * math.sin(am), math.sin(lm))); t = Vector(rg.normal(0, .075, 3)); nn = (c + t).normalized(); b = len(V)
            for l, a in q: p = Vector((math.cos(l) * math.cos(a), math.cos(l) * math.sin(a), math.sin(l))); p = p - nn * ((p - c).dot(nn)); V.append(p * R)
            F.append((b, b + 1, b + 2, b + 3)); mi.append(int(rg.integers(3)))
    o = malla('bola', V, F, None, ang=1, mi=None); [o.data.materials.append(m.m) for m in M]; o.data.polygons.foreach_set('material_index', mi); ne = Mat('#1a0a2e', rug=.5, metal=.6); A = [o, esfera(R * .985, ne, seg=64)]; al = Mat('#f0d9ff', rug=.12, metal=1); g = grupo(A, (0, 0, 0), (0, 0, 0)); g.rotation_euler = rad(24, -18, 10); B = []
    pk = [Mat('#ffffff', rug=.18, metal=.2, barniz=1, emi=c, k=k) for c, k in (('#ff3ac8', 2.6), ('#ffb03a', 2.4), ('#6a5aff', 3.0), ('#2ae0ff', 2.4))]
    for (r0, r1, m) in ((1.42, 1.56, pk[0]), (1.60, 1.68, pk[1]), (1.72, 1.92, pk[2]), (1.96, 2.02, pk[3])): B.append(torno([(r0, -.012), (r1, -.012), (r1, .012), (r0, .012), (r0, -.012)], m, 256, 30))
    for k in range(120): a = TAU * k / 120; B.append(esfera(.016, luminoso('#ffffff', 5), (1.49 * math.cos(a), 1.49 * math.sin(a), .02), seg=10))
    g2 = grupo(B, (0, 0, 0), (0, 0, 0), .93); g2.rotation_euler = (Matrix.Rotation(math.radians(-20), 3, 'Y') @ Matrix.Rotation(math.radians(17), 3, 'X')).to_euler()
    mundo('#8a4ae0', '#5a1a8a', .75); panel((-2.6, -3.4, -2.8), (0, 0, 0), (1.6, 1.2), 150, '#ff4ac0'); panel((2.8, -3.0, -2.4), (0, 0, 0), (1.2, 1.2), 130, '#5a7aff'); panel((-3.4, -3.2, 2.6), (0, 0, 0), (1.2, 2.2), 190, '#ff5ad0'); panel((3.4, -2.6, 1.4), (0, 0, 0), (1.0, 2.6), 170, '#3ad0ff'); panel((0, -4.6, 3.6), (0, 0, 0), (1.6, 1.0), 150, '#ffffff'); panel((0, 3, 3.4), (0, 0, 0), (3, 1.6), 220, '#ffb04a'); [panel((5 * math.cos(a) * .9, -4.2 + (i % 3), 5 * math.sin(a)), (0, 0, 0), .5, 40, c) for i, (a, c) in enumerate(zip(np.linspace(0, TAU, 14, endpoint=False), ('#ffffff', '#ff7ae0', '#7ae0ff', '#ffe08a') * 4))]; camara((0, -9.2, .0), (0, 0, 0), 76)

# ---------------------------------------------------------------- relojeria
def engranaje(r, n, m, alto=.10, radios=5, eje=.16, diente=None, aro=.17):
    """Rueda dentada de radio medio r, mirando a +Z."""
    d = diente or r * TAU / n * .42; P = []
    for k in range(n):
        for u, q in ((-.27, -d * .55), (-.15, d * .5), (.15, d * .5), (.27, -d * .55)): a = TAU * (k + u) / n; P.append(((r + q) * math.cos(a), (r + q) * math.sin(a)))
    H = []
    if radios:
        re, ri = r - d * .55 - aro * r, eje * r * 1.9; w = .085 * r
        for k in range(radios):
            a0, a1 = TAU * k / radios, TAU * (k + 1) / radios; e, i_ = math.asin(min(.9, w / re)), math.asin(min(.9, w / ri)); H.append([(re * math.cos(a), re * math.sin(a)) for a in np.linspace(a0 + e, a1 - e, 14)] + [(ri * math.cos(a), ri * math.sin(a)) for a in np.linspace(a1 - i_, a0 + i_, 8)])
    A = [lamina([P, *H], alto, m, min(.014, alto * .2), 2)]; A += [cil(eje * r * 1.25, alto * 1.9, m, (0, 0, -alto * .45), b=.012), cil(eje * r * .62, alto * 2.6, acero(.14), (0, 0, -alto * .45), b=.014)]; return A
@toma
def vaiven():
    """Engranajes de bronce con un cuadrante en el centro."""
    escena(880, 880, 110, transp=False); L = [Mat(c, rug=r, metal=1, anis=.5) for c, r in (('#e6b45a', .22), ('#c98a4a', .26), ('#f0cf8a', .20), ('#b8bcc4', .20))]; [m.relieve(m.ruido(60, 3), .06, .003) for m in L]; pi = Mat('#1a1512', rug=.55, metal=.4); pi.relieve(pi.ruido(30, 5), .15, .01); malla('placa', [(-9, .62, -9), (9, .62, -9), (9, .62, 9), (-9, .62, 9)], [(0, 1, 2, 3)], pi)
    def pon(x, z, y, r, n, m, g, **k): grupo(engranaje(r, n, L[m], **k), (x, y, z), (90, 0, g))
    pon(-1.32, 1.18, .30, .86, 40, 0, 3, alto=.11, radios=6); pon(1.38, 1.22, .42, .74, 34, 1, 0, alto=.10, radios=5); pon(.20, 1.60, .18, .50, 22, 3, 6, alto=.10, radios=4); pon(-1.62, -.70, .44, 1.02, 48, 2, 0, alto=.10, radios=7); pon(1.50, -.62, .26, .92, 42, 0, 2, alto=.12, radios=6); pon(-.42, -1.62, .22, .60, 28, 1, 4, alto=.11, radios=5); pon(.86, -1.70, .36, .52, 24, 3, 1, alto=.09, radios=4); pon(-.52, .92, .05, .34, 16, 2, 5, alto=.10, radios=0); pon(.86, .36, .02, .30, 14, 1, 3, alto=.10, radios=0); pon(-.98, -.10, .10, .30, 14, 3, 0, alto=.10, radios=0); pon(1.95, .30, .12, .36, 16, 2, 0, alto=.10, radios=0); pon(-1.95, .30, .16, .34, 16, 1, 0, alto=.10, radios=0); pon(1.78, -1.72, .20, .40, 18, 2, 0, alto=.10, radios=0); pon(-1.72, -1.75, .20, .42, 20, 0, 0, alto=.10, radios=4)
    es = Mat('#ffffff', rug=.35, barniz=.7, barniz_rug=.1); es.pintar(es.imagen(archivo('esfera_vaiven')).outputs[0]); D = [disco_uv(1.0, es, .0), torno([(.98, -.02), (.985, .05), (1.02, .09), (1.08, .10), (1.13, .06), (1.15, -.04), (1.12, -.14), (.9, -.16)], L[0], 200, 60)]; az = Mat('#1a2a5a', rug=.2, metal=.8)
    def pala(l, w, z, g): 
        P = [(-.016, -.16), (.016, -.16), (.014, l * .52), (w, l * .66), (.012, l * .84), (0, l), (-.012, l * .84), (-w, l * .66), (-.014, l * .52)]; o = lamina([P, [(0, l * .60), (w * .52, l * .665), (0, l * .76), (-w * .52, l * .665)]], .022, az, .005, 2, pos=(0, 0, z)); o.rotation_euler = rad(0, 0, -g); return o
    D += [pala(.60, .085, .05, 305), pala(.88, .070, .09, 54), cil(.05, .05, L[0], (0, 0, .08), b=.01)]; grupo(D, (0, -.42, -.10), (90, 0, 0), .86)
    for k in range(9): a = TAU * k / 9; t = grupo([cil(.075, .06, L[3], b=.02), caja((.13, .018, .03), pi, 0, pos=(0, 0, .055))], (2.05 * math.cos(a), .5, 2.05 * math.sin(a)), (90, 20 * k, 0)); 
    mundo('#6a5238', '#0a0705', .4); panel((-3.0, -3.4, 3.4), (0, 0, 0), (1.4, 2.4), 210, '#ffe6c0'); panel((3.6, -2.4, .6), (0, 0, 0), (.6, 3.2), 110, '#bcd4ff'); panel((0, -4.8, -3.0), (0, 0, 0), (3, .8), 50, '#ffb070'); camara((0, -9.2, 0), (0, 0, 0), 88)
@toma
def heist():
    """Reloj de bolsillo con un ojo de cerradura en el centro y una llave por aguja."""
    escena(880, 880, 120); au = Mat('#e2a64a', rug=.16, metal=1); au2 = Mat('#c98a3a', rug=.30, metal=1, anis=.5); ac = Mat('#2a2e36', rug=.25, metal=1); es = Mat('#ffffff', rug=.25, metal=.2, barniz=.8); es.pintar(es.imagen(archivo('esfera_heist')).outputs[0]); lu = luminoso('#ffc45a', 14); A = [disco_uv(1.0, es, 0), torno([(.97, -.02), (.98, .06), (1.0, .10), (1.05, .13), (1.13, .12), (1.19, .05), (1.20, -.06), (1.14, -.18), (.95, -.24), (0, -.26)], au, 220, 60)]; A.append(torno([(1.196 + .010 * math.cos(a), -.02 + .03 * math.sin(a)) for a in np.linspace(0, TAU, 13)], au2, 220, 30, radio=lambda a, r, z: r * (1 + .004 * math.cos(a * 110))))
    ce = [(.115 * math.cos(a), .06 + .115 * math.sin(a)) for a in np.linspace(math.radians(-62), math.radians(242), 34)] + [(-.115, -.24), (.115, -.24)]; bo = [(.165 * math.cos(a), .06 + .165 * math.sin(a)) for a in np.linspace(math.radians(-68), math.radians(248), 34)] + [(-.185, -.30), (.185, -.30)]; A += [lamina([bo, ce], .05, au, .012, 3, pos=(0, 0, .03)), lamina([ce], .01, lu, 0, pos=(0, 0, .006))]
    def llavecita(l, z, g, m):
        an = [(.085 * math.cos(a), l - .085 + .10 * math.sin(a)) for a in np.linspace(0, TAU, 40, endpoint=False)]; ai = [(.045 * math.cos(a), l - .085 + .058 * math.sin(a)) for a in np.linspace(0, TAU, 30, endpoint=False)]; B = [lamina([an, ai], .035, m, .009, 3), lamina([[(-.018, .17), (.018, .17), (.018, l - .17), (-.018, l - .17)]], .035, m, .008, 2), lamina([[(.0, .19), (.13, .19), (.13, .245), (.085, .245), (.085, .275), (.13, .275), (.13, .33), (.0, .33)]], .03, m, .006, 2)]; o = grupo(B, (0, 0, z), (0, 0, -g)); return o
    A += [llavecita(.62, .075, 318, au), aguja(.90, .055, au, .12, 62, .0)]; A[-1].location = (0, 0, .12); A += [cil(.10, .20, au2, (0, 1.17, -.06), (-90, 0, 0), .02), torno([(0, 0), (.13, 0), (.155, .03), (.155, .17), (.12, .21), (0, .22)], au, 96, 40, radio=lambda a, r, z: r * (1 - .05 * abs(math.sin(a * 14)) * (.02 < z < .19)))]; A[-1].location = (0, 1.34, -.06); A[-1].rotation_euler = rad(-90, 0, 0); A.append(tubo([(.24 * math.cos(a), 1.62 + .26 * math.sin(a), -.06) for a in np.linspace(math.radians(-60), math.radians(240), 16)], .036, au))
    g = grupo(A, (.0, 0, -.22), (0, 0, 0), 1.02); g.rotation_euler = (Matrix.Rotation(math.radians(-12), 3, 'Y') @ Matrix.Rotation(math.radians(78), 3, 'X')).to_euler(); g.rotation_euler = rad(80, -14, -16); p0 = g.matrix_basis @ Vector((.10, 1.86, -.06)); P = curva([tuple(p0), tuple(p0 + Vector((.35, -.15, .10))), (1.35, -.35, 1.42), (2.0, -.1, 1.66), (2.7, .3, 1.40)], 14)
    for i in range(0, len(P) - 1, 2): q = toro(.085, .022, au, tuple(P[i]), (0, 0, 0), 32, 10, esc=(1, .62, 1)); d = (P[i + 1] - P[i]).normalized(); q.rotation_euler = (d.to_track_quat('X', 'Z').to_matrix() @ Matrix.Rotation(math.radians(90 * (i // 2 % 2)), 3, 'X')).to_euler()
    ge = [engranaje(.46, 22, au2, .08, 5), engranaje(.30, 16, ac, .08, 4), engranaje(.62, 30, ac, .08, 6)]; [grupo(x, p, gi) for x, p, gi in zip(ge, ((-1.55, .8, 1.25), (-1.0, .5, 1.62), (1.62, 1.0, -1.35)), ((74, 0, 20), (66, 10, 0), (80, 0, -20)))]; mundo('#2a5a62', '#050709', .42); panel((-3.2, -2.8, 2.8), (0, 0, 0), (.9, 2.8), 210, '#ffe0b0'); panel((3.4, -1.0, 1.0), (0, 0, 0), (.7, 3.2), 190, '#4ad0e0'); panel((.4, 3.2, 3.0), (0, 0, 0), (3.6, 1.4), 220, '#4ab8d0'); punto((-.05, -.9, -.25), 14, '#ffb040', .1).visible_glossy = False; camara((0, -9.2, .1), (0, 0, .06), 84)

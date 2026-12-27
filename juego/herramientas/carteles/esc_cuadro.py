"""Escenas cuadradas y otras: crema, pasta dental, anillo, anteojos, juguetes, guitarra, relojeria, pulloveres, bola de disco, pinguino."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma
from esc_objetos import calco, aguja, cuero
from esc_bebidas import hoja3d, salpicado

@toma
def mulbit():
    """Pote de crema en el agua, con una gota."""
    escena(1280, 640, 110, transp=False, rebotes=12); vi = Mat('#dff3fa', rug=.16, trans=.75, ior=1.45, barniz=1, sss=.0); cr = Mat('#ffffff', rug=.28, barniz=.4, sss=.7, sss_r=(.9, .95, 1), sss_e=.10); pl = Mat('#dfe9f0', rug=.22, metal=1); A = [torno([(0, 0), (.74, 0), (.84, .04), (.88, .14), (.88, .66), (.85, .72), (.78, .72), (.76, .66), (.75, .24), (0, .20)], vi, 160, 40), torno([(0, .21), (.742, .25), (.752, .62), (.755, .66)], cr, 128, 180), torno([(.77, .70), (.80, .70), (.80, .82), (.77, .82), (.77, .70)], pl, 160)]
    P = []; na = 200
    for t in np.linspace(0, 1, 70): r = .765 * (1 - t) ** .80 + .0; z = .66 + .56 * t ** 1.5; P.append((r, z, t))
    V = [(r * math.cos(a) + .05 * t ** 3, r * math.sin(a), z + .055 * (1 - t) ** .5 * math.sin(a * 3 - t * 13) * (1 if r > .03 else 0)) for r, z, t in P for a in [TAU * i / na for i in range(na)]]; F = [(j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i) for j in range(len(P) - 1) for i in range(na)]; A.append(malla('crema', V, F, cr, ang=180)); A.append(calco('etiq_mulbit', .88, .19, .66, 64)); grupo(A, (1.15, 0, -.22), (0, 0, 10), 1.0)
    T = [torno([(0, .0), (.90, 0), (.92, .02), (.92, .28), (.88, .33), (0, .34)], pl, 160, 40), torno([(0, .345), (.70, .345), (.70, .335)], Mat('#a9d8ec', rug=.3, metal=.7), 96)]; grupo(T, (2.55, .75, .18), (62, 0, 28), .96); n = 420; x = np.linspace(-6, 7, n); y = np.linspace(-4.5, 8, n); X, Y = np.meshgrid(x, y); D = np.hypot(X - 1.15, Y); D2 = np.hypot(X + 1.5, Y + .4); Z = .030 * np.sin(D * 11.5 - 1.2) * np.exp(-np.maximum(D - .8, 0) * .55) + .042 * np.sin(D2 * 13) * np.exp(-D2 * .85) + .010 * ruido3(np.stack([X * .9, Y * 1.6, X * 0], -1).reshape(-1, 3), 1.0, 3, 2).reshape(X.shape) * 2
    ag = vidrio('#e2f6fd', ior=1.33); malla('agua', np.stack([X, Y, Z], -1).reshape(-1, 3), [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)], ag, ang=180); piso(Mat('#7cc8e2', rug=.9), -1.1, 40); g = torno(curva2([(0, -.30), (.17, -.24), (.24, -.08), (.17, .12), (.06, .32), (0, .44)], 10), vidrio('#ffffff', ior=1.33), 72, 180); g.location = (-1.5, -.4, .62); esfera(.07, ag, (-1.44, -.38, .20)); esfera(.045, ag, (-1.58, -.44, 1.22)); salpicado(ag, 16, (-2.0, -.8, .1), (-1.0, .0, .7), .012, .035, 4, .3)
    f = Mat('#cfeef8', rug=1); o = malla('fondo', [(-30, 9, -6), (30, 9, -6), (30, 9, 20), (-30, 9, 20)], [(0, 1, 2, 3)], f); mundo('#ffffff', '#bfe6f2', .70); panel((-3.0, -2.0, 4.2), (.8, 0, .2), (2.2, 2.2), 200, '#ffffff'); panel((4.6, .6, 2.6), (1.2, 0, .2), (.9, 3), 150, '#ffe9f0'); panel((.8, 5.5, 3.2), (1, 0, 0), (6, 2), 260, '#ffffff'); panel((.4, -4.6, 2.2), (1.1, 0, .2), (2.4, 1.2), 70, '#ffffff'); sol((48, 0, 140), 1.6, '#ffffff', 3); camara((.05, -6.8, 2.3), (.05, 0, .30), 52, fstop=5, foco=(1.15, -.8, .4))

# ---------------------------------------------------------------- pasta dental
@toma
def mentaluna():
    """Pomo de pasta que dibuja una luna de tres colores; cepillo."""
    escena(880, 880, 100); A = []; et = Mat('#ffffff', rug=.26, barniz=.7); et.pintar(et.imagen(archivo('etiq_mentaluna')).outputs[0]); R = []
    for t in np.linspace(0, 1, 40): z = 2.35 * t; k = t ** 1.4; rx = .34 + .16 * k; ry = .34 * (1 - k) ** .9 + .018; R.append([(rx * math.copysign(abs(math.sin(a)) ** (1 - .25 * k), math.sin(a)), -ry * math.cos(a), z) for a in np.linspace(-math.pi, math.pi, 73)])
    A.append(loft(R, et, cerrado=False, tapas=False, ang=180)); bl = Mat('#ffffff', rug=.25, barniz=.7); te = Mat('#12a7b8', rug=.25, barniz=.7); A += [torno([(.34, .01), (.33, -.03), (.20, -.12), (.15, -.13), (.15, -.30), (.10, -.30), (.10, -.1)], bl, 96, 40), caja((1.00, .05, .12), bl, .012, 2, (0, 0, 2.36))]; grupo([*A], (.98, .1, -.28), (0, 0, 0)); g = bpy.context.scene.objects[-1]; g = [o for o in bpy.context.scene.objects if o.type == 'EMPTY'][-1]; g.rotation_euler = rad(8, 28, 6); g.location = (.62, .15, -.62)
    ta = torno([(0, 0), (.22, 0), (.23, .02), (.20, .34), (.18, .36), (0, .36)], te, 96, 40, radio=lambda a, r, z: r * (1 - .03 * abs(math.sin(a * 14)) * (z > .03))); ta.location = (1.42, -.5, -1.42); ta.rotation_euler = rad(70, 10, 30)
    C = [(-.05 + .98 * math.cos(a), -.35, .10 + .98 * math.sin(a)) for a in np.linspace(math.radians(-62), math.radians(-292), 26)]; Q = [Vector((.44, .12, -1.0))] + [Vector(p) for p in C]; L = curva(Q, 8); V, F, K = [], [], []; n = 96; cols = [ln('#ffffff'), ln('#18b8c8'), ln('#ffffff'), ln('#7fe6ff')]; m = Mat('#ffffff', rug=.16, barniz=.9, sss=.4, sss_r=(.8, 1, 1), sss_e=.06); m.pintar(m.atributo())
    for i, p in enumerate(L):
        t = i / (len(L) - 1); d = (L[min(i + 1, len(L) - 1)] - L[max(i - 1, 0)]).normalized(); N = Vector((0, 1, 0)); B = d.cross(N).normalized(); N = B.cross(d); r = (.10 + .24 * math.sin(math.pi * min(1, t * 1.02)) ** .8) * math.sqrt(max(1 - max(0, (t - .965) / .035) ** 2, .001))
        for k in range(n): a = TAU * k / n + t * 5.5; e = 1 + .07 * math.cos(TAU * k / n * 8); V.append(p + (N * math.cos(a) + B * math.sin(a)) * r * e); K.append(cols[(k * 8 // n) % 4])
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(L) - 1) for k in range(n)]; o = malla('pasta', V, F, m, ang=180); colorear(o, np.array(K))
    ce = Mat('#ff5a7a', rug=.2, barniz=.9, sss=.2); H = []; P = [(-1.5, 0, 0), (-.8, 0, .02), (0, 0, .0), (.55, 0, .05), (.95, 0, .02), (1.45, 0, 0)]; H.append(loft([[(p.x, u, p.z + v) for u, v in rrect(np.interp(i / 60, [0, .3, .62, .76, .84, 1], [.22, .26, .18, .10, .22, .20]), np.interp(i / 60, [0, .3, .62, .78, 1], [.13, .17, .13, .09, .10]), .045, 5)] for i, p in enumerate(curva(P, 12))], ce, ang=60)); ce1, ce2 = Mat('#ffffff', rug=.5, sss=.3), Mat('#18b8c8', rug=.5, sss=.3); b = {0: cil(.016, .26, ce1, (0, 0, -99), lados=10), 1: cil(.016, .28, ce2, (0, 0, -99), lados=10)}
    for i in range(22):
        for j in range(8): x, y = 1.02 + i * .020 * 1.05 - .02, -.075 + j * .0214; H.append(copia(b[1 if (i // 4) % 2 else 0], (x, y, .05)))
    grupo(H, (-.62, .65, -1.22), (28, 0, 0), .98); g = [o for o in bpy.context.scene.objects if o.type == 'EMPTY'][-1]; g.rotation_euler = (Matrix.Rotation(math.radians(24), 3, 'Y') @ Matrix.Rotation(math.radians(62), 3, 'X')).to_euler(); g.location = (-.42, .7, -1.02)
    mundo('#ffffff', '#18b8c8', .6); panel((-3.2, -3.4, 3.0), (0, 0, 0), (1.8, 2.8), 190, '#ffffff'); panel((3.6, -1.6, .6), (0, 0, 0), (.8, 3.4), 110, '#eaffff'); panel((.4, 3.4, 3.2), (0, 0, .2), (4, 2.4), 280, '#ffffff'); camara((0, -9.4, .3), (0, 0, 0), 86)

# ---------------------------------------------------------------- anillo
def brillante(r, m):
    """Diamante de talla brillante (57 facetas), con la mesa hacia +Z y el filetin en z = 0."""
    P = lambda q, z, k, n=16, d=0: (q * math.cos(TAU * (k + d) / n), q * math.sin(TAU * (k + d) / n), z); V, F = [], []; ad = lambda L: (V.extend(L), len(V) - len(L))[1]; T = ad([P(.56, .33, k, 8) for k in range(8)]); K = ad([P(.80, .20, k, 8, .5) for k in range(8)]); G = ad([P(1, .025, k) for k in range(16)]); g = ad([P(1, -.025, k) for k in range(16)]); B = ad([P(.42, -.60, k, 8, .5) for k in range(8)]); c = ad([(0, 0, -.86)]); F.append(tuple(range(T, T + 8)))
    for k in range(8):
        n = (k + 1) % 8; F += [(T + k, K + k, T + n), (K + k, G + 2 * k + 1, G + (2 * k + 2) % 16), (K + k, G + 2 * k, G + 2 * k + 1), (T + n, K + k, G + (2 * k + 2) % 16, K + n), (g + 2 * k, B + k, g + 2 * k + 1), (g + 2 * k + 1, B + k, g + (2 * k + 2) % 16), (B + k, c, B + n), (g + (2 * k + 2) % 16, B + k, B + n)]
    F += [(G + k, g + k, g + (k + 1) % 16, G + (k + 1) % 16) for k in range(16)]; me = bpy.data.meshes.new('d'); me.from_pydata([tuple(q * r for q in v) for v in V], [], F); b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return _obj('diamante', me, m)
@toma
def elowen():
    """Anillo con brillante, de pie sobre terciopelo oscuro."""
    escena(880, 880, 200, transp=False, rebotes=24); s = bpy.context.scene; s.cycles.transmission_bounces = 24; s.cycles.max_bounces = 26; au = Mat('#f6cf86', rug=.10, metal=1); di = Mat('#ffffff', rug=0, trans=1, ior=2.42, disp=.45); A = [torno([(1.0 + .105 * math.cos(a), .10 * math.sin(a)) for a in np.linspace(0, TAU, 33)], au, 200, 180)]; A[0].rotation_euler = rad(90, 0, 0); d = brillante(.60, di); d.location = (0, 0, 1.62); d.rotation_euler = rad(0, 0, 11); A.append(d)
    for k in range(6): a = TAU * k / 6 + .3; A.append(tubo([(.10 * math.cos(a), .10 * math.sin(a), 1.02), (.34 * math.cos(a), .34 * math.sin(a), 1.30), (.60 * math.cos(a), .60 * math.sin(a), 1.60), (.585 * math.cos(a), .585 * math.sin(a), 1.68), (.52 * math.cos(a), .52 * math.sin(a), 1.70)], .034, au, radios=[1.2, 1, .9, 1, .9]))
    A.append(toro(.33, .026, au, (0, 0, 1.30), seg=64, lados=12)); q = brillante(.062, di)
    for g in list(range(24, 74, 8)) + list(range(106, 157, 8)): a = math.radians(g); c = copia(q, (1.115 * math.cos(a), 0, 1.115 * math.sin(a))); c.rotation_euler = rad(0, 90 - g, 0); A.append(c)
    q.location = (0, 0, -99); grupo(A, (0, 0, -.86), (0, 0, 0)); g = [o for o in s.objects if o.type == 'EMPTY'][-1]; g.rotation_euler = (Matrix.Rotation(math.radians(24), 3, 'X') @ Matrix.Rotation(math.radians(-20), 3, 'Y') @ Matrix.Rotation(math.radians(-24), 3, 'Z')).to_euler(); g.location = (-.05, 0, -.62); te = Mat('#1a0f2e', rug=.55, pelusa=1, pelusa_c='#7a4ac8'); seda(te, 12, -1.72, .5, 7, (0, 0, 1.1), 240, 24, .8)
    infinito(Mat('#0c0716', rug=.8), 5, -2.2, 3); mundo('#8a78b0', '#1a1024', .32); rg = np.random.default_rng(4)
    for i in range(26): a = rg.random() * TAU; h = rg.random(); p = (4.2 * math.cos(a) * math.sqrt(1 - h * h * .8), 4.2 * math.sin(a) * math.sqrt(1 - h * h * .8), 4.2 * h + .4); panel(p, (0, 0, .6), .40, 46, ('#ffffff', '#fff0d8', '#dfe8ff')[i % 3])
    panel((-3.0, -2.6, 2.6), (0, 0, 0), (.9, 3.2), 150, '#fff4e4'); panel((3.2, -1.6, 1.4), (0, 0, 0), (.6, 3.2), 120, '#d8c8ff'); panel((.6, -6.4, -1.6), (0, 0, -.4), (3.2, .8), 90, '#ffe9cc'); panel((-1.4, -6.0, 3.6), (0, 0, .4), (2.2, .7), 80, '#ffffff'); camara((0, -8.4, 1.25), (0, 0, .02), 78, fstop=5.6, foco=(0, -.5, .7))

# ---------------------------------------------------------------- anteojos
@toma
def ottilie():
    """Anteojos de sol con un atardecer en los cristales, sobre pared coral con sombra dura."""
    escena(880, 880, 96, transp=False); ca = Mat('#ffb52a', rug=.10, barniz=1, trans=.35, ior=1.45, sss=.3, sss_r=(1, .5, .1), sss_e=.15); ca.pintar(ca.rampa(ca.ruido(3.2, 4, .6, dist=1.4), (.32, '#7a2a08'), (.50, '#e8861a'), (.66, '#ffd25a'))); le = Mat('#000000', rug=.02, barniz=1, spec=.8); i = le.imagen(archivo('cristal_ottilie')); le.pintar(i.outputs[0]); le.K.new(i.outputs[0], le.b.inputs['Emission Color']); le.b.inputs['Emission Strength'].default_value = .62; au = oro(.18)
    def aro(s, k=1.0, n=80): return [(s * (.72 + k * .56 * math.copysign(abs(math.cos(a)) ** .80, math.cos(a)) * (1 + .06 * math.sin(a))), k * .47 * math.copysign(abs(math.sin(a)) ** .84, math.sin(a)) + .05 * k * math.cos(a) * (1 if math.sin(a) > 0 else .2)) for a in np.linspace(0, TAU, n, endpoint=False)]
    A = []
    for s in (-1, 1):
        fu = [(s * (.74 + .74 * math.copysign(abs(math.cos(a)) ** .72, math.cos(a))), .63 * math.copysign(abs(math.sin(a)) ** .78, math.sin(a)) + .15 * max(0, math.cos(a)) * max(0, math.sin(a)) * 1.4) for a in np.linspace(0, TAU, 96, endpoint=False)]; A.append(lamina([fu, aro(s)], .16, ca, .035, 4)); P = aro(s, 1.04); xs, ys = [p[0] for p in P], [p[1] for p in P]; x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys); A.append(malla('cristal', [(x, y, .0 + .05 * (1 - ((x - s * .72) / .6) ** 2 - (y / .5) ** 2)) for x, y in P] + [(s * .72, 0, .05)], [(j, (j + 1) % len(P), len(P))[:: (1 if s > 0 else -1)] for j in range(len(P))], le, [((x - x0) / (x1 - x0), (y - y0) / (y1 - y0)) for x, y in P] + [(.5, .5)], 180)); A.append(lamina([[(-.045, -.018), (.045, -.018), (.045, .018), (-.045, .018)]], .01, au, .003, 2, pos=(s * 1.36, .36, .085)))
        A.append(loft([[(s * (1.43 - .06 * t), .33 - .10 * t ** 3 - (max(0, t - .72) ** 1.5) * 2.4 + v, -.06 - 2.6 * t + 0) for v in ()] or [(s * (1.42 - .10 * t) + u, .33 - (max(0, t - .72) ** 1.4) * 2.2 + v, -.02 - 2.5 * t) for u, v in rrect(.075, .17 - .06 * t, .03, 4)] for t in np.linspace(0, 1, 24)], ca, ang=60))
    A.append(tubo([(-.20, .12, .02), (0, .20, .05), (.20, .12, .02)], .058, ca, radios=[1.3, .9, 1.3])); g = grupo(A, (0, 0, 0), (0, 0, 0), .98); g.rotation_euler = (Matrix.Rotation(math.radians(-10), 3, 'Y') @ Matrix.Rotation(math.radians(80), 3, 'X') @ Matrix.Rotation(math.radians(-14), 3, 'Y')).to_euler(); g.location = (0, -1.3, -.02)
    w = Mat('#ff7a4a', rug=.9); malla('pared', [(-20, 1.5, -20), (20, 1.5, -20), (20, 1.5, 20), (-20, 1.5, 20)], [(0, 1, 2, 3)], w); mundo('#ffe8d8', '#ff8a5a', .42); sol((62, 0, -34), 4.2, '#fff0d8', 1.2); panel((-3.2, -4.4, 2.0), (0, 0, 0), (1.6, 2.4), 60, '#ffffff'); ho = Mat('#1d6a4a', rug=.4)
    for k in range(9): hoja3d(3.4, ho, (-4.4, -4.2, 5.4), (0, 20 + k * 9, -30 + k * 6), .09)
    camara((0, -10.4, .1), (0, 0, .0), 84)

# ---------------------------------------------------------------- juguetes
@toma
def trompolin():
    """Trompo gigante, cubos, pelota y aros."""
    escena(880, 880, 100); C = ['#e2262e', '#ffffff', '#1f7ae0', '#ffcf1a', '#17a862']; M = [Mat(c, rug=.16, barniz=1, barniz_rug=.03) for c in C]; P = curva2([(0, -1.02), (.06, -.98), (.10, -.80), (.34, -.55), (.98, -.02), (1.06, .16), (.92, .34), (.50, .46), (.22, .52), (.15, .60), (.13, .92), (.17, 1.0), (.13, 1.10), (0, 1.12)], 10); Z = [-9, -.52, -.24, -.02, .20, .36, .50, 9]; ix = [3, 0, 1, 2, 3, 0, 4]; mi = [ix[next(k for k in range(7) if Z[k] <= (a[1] + b[1]) / 2 < Z[k + 1])] for a, b in zip(P, P[1:])]; t = torno(P, [m for m in M], 144, 180, mi=mi)
    for q in t.data.polygons: q.material_index = q.material_index
    g = grupo([t], (.10, -.2, .20), (4, -17, 0), 1.18); ma = [Mat(c, rug=.35, barniz=.5) for c in ('#1f7ae0', '#e2262e', '#17a862')]; bl = Mat('#fff6e2', rug=.4, barniz=.3)
    for (x, y, z, r, l, m, e) in ((-1.42, .55, -1.12, (0, 0, 24), 'A', ma[0], .82), (-1.30, .70, -.30, (0, 0, -8), 'B', ma[1], .78), (1.42, .75, -1.12, (0, 0, -26), 'C', ma[2], .82)):
        L = [caja((.98, .98, .98), bl, .07, 4)]
        for gz in (0, 90, 180, 270): c, s = math.cos(math.radians(gz - 90)), math.sin(math.radians(gz - 90)); L.append(texto3d(l, 'lilita', .92, .03, .008, m, (c * .495, s * .495, -.02), (90, 0, gz))); L.append(lamina([rrect(.86, .86, .08), rrect(.76, .76, .06)], .02, m, .004, 2, pos=(c * .492, s * .492, 0), giro=(90, 0, gz)))
        L.append(lamina([rrect(.86, .86, .08), rrect(.76, .76, .06)], .02, m, .004, 2, pos=(0, 0, .492))); grupo(L, (x, y, z), r, e)
    pe = Mat('#ffffff', rug=.22, barniz=.8); n = pe.N.new('ShaderNodeTexCoord'); s = pe.N.new('ShaderNodeSeparateXYZ'); pe.K.new(n.outputs['Object'], s.inputs[0]); a = pe.cuenta('ARCTAN2', s.outputs[1], s.outputs[0]); pe.pintar(pe.rampa(pe.cuenta('FRACT', pe.cuenta('ADD', pe.cuenta('DIVIDE', a, TAU), .5)), (0, '#e2262e'), (.1667, '#ffffff'), (.3333, '#1f7ae0'), (.5, '#ffffff'), (.6667, '#ffcf1a'), (.8333, '#ffffff'), modo='CONSTANT')); esfera(.50, pe, (1.18, -.75, -1.03), giro=(35, 20, 10), seg=96); x0 = (-.78, -.95, -1.52)
    for k, (R, c) in enumerate(((.42, 0), (.34, 3), (.26, 4), (.18, 2))): toro(R - .09, .095, M[c], (x0[0], x0[1], x0[2] + .095 + k * .185), seg=72, lados=24)
    esfera(.10, M[0], (x0[0], x0[1], x0[2] + .84)); cil(.05, .8, bl, x0); st = Mat('#ffd21a', rug=.3, barniz=.6)
    mundo('#fffbe0', '#ffc400', .6); panel((-3.2, -3.6, 3.2), (0, 0, 0), (1.8, 2.8), 205, '#fffaf0'); panel((3.6, -1.8, .8), (0, 0, 0), (.8, 3.4), 115, '#fff2c0'); panel((.4, 3.4, 3.4), (0, 0, .2), (4, 2.4), 260, '#ffffff'); o = sombra_piso(-1.53); camara((0, -9.4, .75), (0, 0, -.12), 80)

"""Mas objetos: zapatilla, bicicleta, herramientas, mochilas, notebook, sillon."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma
from esc_objetos import cuero
from esc_bebidas import hoja3d

# ---------------------------------------------------------------- zapatilla
def zapatilla(c_tela='#4a2bff', c_punta='#ff3d7a', c_talon='#ff3d7a', c_marca='#e8ff2a', c_suela='#ffffff', c_goma='#14121c', c_oja='#2a12b8', c_cordon='#ffffff', c_lengua='#2a12b8'):
    """Zapatilla de correr de 3.0 de largo: talon en x = 0, punta en x = 3, apoyada en z = 0. La marca es una onda de sonido en zigzag."""
    I = lambda x, X, Y: np.interp(x, [p[0] for p in S(X, Y)], [p[1] for p in S(X, Y)]); C = {}
    def S(X, Y): k = (tuple(X), tuple(Y)); C.setdefault(k, sorted(curva2(list(zip(X, Y)), 10))); return C[k]
    XA = (0, .06, .2, .5, 1.0, 1.5, 2.0, 2.4, 2.72, 2.92, 3.0); LA = (.02, .22, .38, .45, .42, .44, .53, .54, .42, .20, .02); ME = (.02, .22, .37, .43, .36, .33, .43, .50, .44, .24, .02); XZ = (0, .4, 1.0, 1.6, 2.2, 2.7, 3.0); ZT = (.66, .60, .46, .40, .38, .42, .50); n = 260; xs = 1.5 - 1.5 * np.cos(np.linspace(.0, math.pi, n)); zb = lambda x: .20 * max(0, (x - 2.0)) ** 2 + .55 * max(0, .38 - x) ** 2
    R, K = [], []; cs, cg, ct = ln(c_suela), ln(c_goma), ln(c_talon)
    for x in xs:
        a, b, z0, z1 = I(x, XA, LA) * 1.06 + .01, I(x, XA, ME) * 1.06 + .01, zb(x), I(x, XZ, ZT); r = []
        for u in np.linspace(0, 1, 60, endpoint=False):
            q = u * 4; k = int(q); f = q - k
            if k == 0: y, z, s = -a + (a + b) * f, 0, .93
            elif k == 1: y, z, s = b, f, 1
            elif k == 2: y, z, s = b - (a + b) * f, 1, .95
            else: y, z, s = -a, 1 - f, 1
            bu = 1 + .10 * math.sin(math.pi * z) + .035 * math.sin(z * 24) * (0 < z < 1) * (.12 < z < .92) - .06 * (z == 0) - .05 * (z == 1); lug = .05 * (z == 0) * (math.sin(x * 21) > .1) * (abs(f - .5) > .04); r.append((x + (x - 1.5) * .02 * math.sin(math.pi * z), y * bu, z0 + (z1 - z0) * z - .0 + lug)); g = np.clip((.24 - z) * 30, 0, 1); K.append((cs + (ct - cs) * float(suave(1.0, .1, np.array(x)) * suave(.75, .2, np.array(z)))) * (1 - g) + cg * g)
        R.append(r)
    ms = Mat('#ffffff', rug=.55, sss=.15, sss_r=(1, .8, .8), sss_e=.05); ms.pintar(ms.atributo()); A = [colorear(loft(R, ms, ang=50), np.array(K))]
    XH = (0, .10, .35, .75, 1.10, 1.32, 1.6, 2.0, 2.4, 2.7, 2.9, 3.0); HH = (1.40, 1.46, 1.28, 1.14, 1.24, 1.34, 1.16, .92, .75, .64, .54, .48); XG = (0, .04, .14, .30, .7, 1.0, 1.2, 1.36, 1.44, 3.0); GG = (0, 0, .15, .25, .27, .24, .17, .06, 0, 0); m = 90; V, F, Q = [], [], []; idx = {}
    def pto(x, s, f):
        W = (I(x, XA, LA) if s < 0 else I(x, XA, ME)) * .96; z1 = I(x, XZ, ZT) - .03; H = max(I(x, XH, HH), z1 + .02); g = np.interp(x, XG, GG); w = f * math.pi / 2; y = g + max(W - g, 0) * math.cos(w) ** .78; z = z1 + (H - z1) * math.sin(w) ** .92; return np.array((x - .10 * (z - .8) * float(suave(.5, 0, np.array(x))) + .02, s * y, z))
    for s in (-1, 1):
        G = np.array([[pto(x, s, j / (m - 1)) for j in range(m)] for x in xs]); X, Z = np.repeat(xs[:, None], m, 1), G[:, :, 2]; fr = np.repeat(np.linspace(0, 1, m)[None], n, 0); z1 = np.array([I(x, XZ, ZT) for x in xs])[:, None]; dZ = Z - z1; H1 = np.array([I(x, XH, HH) for x in xs])[:, None]; dx = np.gradient(G, axis=0); dy = np.gradient(G, axis=1); N = np.cross(dx, dy) * s; N = N / np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); sg = np.sign((N[:, m // 3, 1] * s).mean()); N *= sg
        st = lambda v, w=.012: np.clip(v / w + .5, 0, 1); pun = st(np.maximum(X - 2.42 - .25 * fr, .13 + .10 * suave(1.7, 2.6, X) - dZ)); tal = st(.62 - .42 * dZ - X) * st(1.0 - dZ + .0); oja = st(fr - .60 - .10 * suave(1.9, 2.25, X)) * st(X - 1.22) * st(2.22 - X); cen = st(fr - .86) * st(X - 1.30) * st(2.12 - X)
        ma = np.zeros_like(X)
        ZX = [(.60, .10), (.84, .52), (1.00, .14), (1.20, .46), (1.36, .14), (1.54, .37), (1.70, .13), (1.86, .25), (2.02, .10)]
        for (xa, za), (xb, zb_) in zip(ZX, ZX[1:]): ux, uz = xb - xa, zb_ - za; t = np.clip(((X - xa) * ux + (dZ - za) * uz) / (ux * ux + uz * uz), 0, 1); ma = np.maximum(ma, st(.034 - np.hypot(X - xa - ux * t, dZ - za - uz * t)))
        c = np.broadcast_to(ln(c_tela), X.shape + (3,)).copy(); c2 = ln(c_punta); c = c + (c2 - c) * (suave(1.6, 3.0, X + .3 * dZ) * .55)[..., None]
        for k, cc in ((tal, c_talon), (oja, c_oja), (pun, c_punta), (cen, c_lengua), (ma, c_marca)): c = c + (ln(cc) - c) * k[..., None]
        G = G + N * (.016 * np.maximum.reduce([pun, tal, oja]) + .014 * ma - .014 * cen)[..., None]; b = len(V); V += list(G.reshape(-1, 3)); Q += list(c.reshape(-1, 3)); F += [((i * m + j + b), (i + 1) * m + j + b, (i + 1) * m + j + 1 + b, i * m + j + 1 + b)[::s] for i in range(n - 1) for j in range(m - 1)]
    te = Mat('#ffffff', rug=.62, pelusa=.25, sss=.05); te.pintar(te.atributo()); te.relieve(te.celdas(46, azar=.15), .55, .012); o = malla('capellada', V, F, te, ang=60); colorear(o, np.array(Q)); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4); b.to_mesh(o.data); b.free(); liso(o, 60); mod(o, 'SOLIDIFY', thickness=.05, offset=0); A.append(o)
    bo = [pto(x, -1, 1.0) for x in np.linspace(.05, 1.42, 40)] + [pto(x, 1, 1.0) for x in np.linspace(1.42, .05, 40)]; A.append(tubo([tuple(p + np.array((0, 0, -.015))) for p in bo[::2]], .052, Mat(c_oja, rug=.7, pelusa=.5), cerrado=True)); fo = Mat(c_talon, rug=.8, pelusa=.4)
    A.append(torno([(0, 0), (.30, 0), (.30, .7)], fo, 48)); A[-1].scale = (1.8, .85, 1); A[-1].location = (.70, 0, .55); L = []
    for t in np.linspace(0, 1, 24): x, z = 1.62 - .50 * t - .02 * t * t, 1.04 + .50 * t - .04 * t * t; w = (.20 + .08 * t) * math.sqrt(max(1 - max(0, (t - .80) / .2) ** 2.4, .02)); L.append([(x + v * .8, u + 0, z + v * .55 - .06 * (u / w) ** 2) for u, v in rrect(2 * w, .07, .034, 5)])
    A.append(loft(L, Mat(c_lengua, rug=.7, pelusa=.4), ang=60)); co = Mat(c_cordon, rug=.65, pelusa=.3); co.relieve(co.ondas(30), .3, .01); oj = Mat(c_marca, rug=.3); fi = [1.36, 1.50, 1.64, 1.78, 1.92, 2.05]
    for i, x in enumerate(fi):
        for s in (-1, 1):
            p0 = pto(x, s, .77); A.append(esfera(.035, oj, tuple(p0 + np.array((0, 0, .012))), (1, 1, .5), seg=20))
            if i + 1 < len(fi): P = [pto(x + (fi[i + 1] - x) * k, s if k < .5 else -s, .77 + .23 * (1 - abs(2 * k - 1)) ** .8) + np.array((0, 0, .035 + .03 * math.sin(k * math.pi) + .012 * (s > 0))) for k in np.linspace(0, 1, 11)]; A.append(cinta(P, .042, [c_cordon, c_cordon], co, 16, 3, aplasta=.5))
    P = [pto(fi[0], s_, .77 + .23 * (1 - abs(v)) ** .8) + np.array((0, 0, .05)) for v, s_ in [(v, -1 if v < 0 else 1) for v in np.linspace(-1, 1, 11)]]; A.append(cinta(P, .042, [c_cordon, c_cordon], co, 16, 3, aplasta=.5))
    for s in (-1, 1): p = P[5]; A.append(cinta([p + np.array(v) for v in ((0, 0, .03), (.05, s * .20, .16), (.12, s * .42, .10), (.10, s * .34, -.06), (.02, s * .10, .0))], .036, [c_cordon] * 2, co, 14, 8, aplasta=.5)); A.append(cinta([p + np.array(v) for v in ((0, 0, .03), (.10, s * .16, .05), (.24, s * .36, -.10), (.30, s * .46, -.32))], .032, [c_cordon] * 2, co, 14, 8, aplasta=.5))
    A.append(esfera(.06, co, tuple(P[5] + np.array((0, 0, .04))), (1, 1.1, .8), seg=20)); return A
@toma
def boundlo():
    escena(640, 1280, 104); g = grupo(zapatilla(), (-1.45, 0, -.62), (0, 0, 0)); g2 = grupo([g], (.10, 0, .06), (0, 0, 0), .86); g2.rotation_euler = (Matrix.Rotation(math.radians(-61), 3, 'Y') @ Matrix.Rotation(math.radians(20), 3, 'X') @ Matrix.Rotation(math.radians(-24), 3, 'Z')).to_euler()
    mundo('#ffffff', '#d8f03a', .55); panel((-3.2, -3.4, 3.0), (0, 0, 0), (1.8, 3.2), 200, '#ffffff'); panel((3.4, -1.6, .4), (0, 0, 0), (.8, 4), 120, '#f4ffb0'); panel((.4, 3.4, 3.2), (0, 0, .2), (4, 2.4), 240, '#ffffff'); camara((0, -10.6, .3), (0, 0, 0), 72)

# ---------------------------------------------------------------- bicicleta
@toma
def larkspoke():
    """Bici de paseo con canasto de flores, de costado."""
    escena(1280, 640, 96); pi = Mat('#0f6d7d', rug=.22, barniz=1, barniz_rug=.03); cr = acero(.14, '#e6e9ee'); ne = Mat('#17181c', rug=.7); cu = cuero('#a8622e', '#7c4420'); cre = Mat('#f6e7c8', rug=.55); R = .86; ej0, ej1 = Vector((-1.35, 0, R)), Vector((1.38, 0, R)); A = []
    def rueda(c):
        W = [toro(R - .045, .062, ne, c, (90, 0, 0), 128, 20), toro(R - .045, .055, cre, tuple(c + Vector((0, 0, 0))), (90, 0, 0), 128, 16, esc=(1, 1, 1.18)), toro(R - .115, .026, cr, c, (90, 0, 0), 128, 14), cil(.05, .16, cr, tuple(c + Vector((0, .08, 0))), (90, 0, 0), .01)]
        for k in range(32): a = TAU * k / 32; s = 1 if k % 2 else -1; b = a + (.35 if k % 4 < 2 else -.35); W.append(tubo([(c[0] + .045 * math.cos(b), s * .05, c[2] + .045 * math.sin(b)), (c[0] + (R - .12) * math.cos(a), 0, c[2] + (R - .12) * math.sin(a))], .0065, cr, suave=False, res=2))
        for a0, a1, r in ((20, 175, R + .06),) if c[0] < 0 else ((-10, 150, R + .06),): P = [(c[0] + r * math.cos(math.radians(a)), 0, c[2] + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, 24)]; W.append(tubo(P, .028, pi, res=6))
        return W
    A += rueda(ej0) + rueda(ej1); pe = (-.18, 0, R - .12); se = (-.62, 0, 2.02); di = (.98, 0, 2.02); di2 = (1.06, 0, 1.70)
    A += [tubo([pe, se], .042, pi, suave=False), tubo([pe, (.35, 0, .92), (.85, 0, 1.38), di2], .046, pi), tubo([(-.50, 0, 1.52), (.15, 0, 1.40), (.70, 0, 1.62), (1.0, 0, 1.92)], .036, pi), tubo([di, di2, (1.12, 0, 1.50)], .056, pi, suave=False)]
    for y in (-.07, .07): A += [tubo([(pe[0], y, pe[2]), tuple(ej0 + Vector((0, y, 0)))], .024, pi, suave=False), tubo([(-.50, y * .6, 1.60), tuple(ej0 + Vector((0, y, 0)))], .020, pi, suave=False), tubo([(1.11, y * .9, 1.52), (1.17, y, 1.25), tuple(ej1 + Vector((0, y, 0)))], .026, pi)]
    A += [tubo([se, (-.66, 0, 2.20)], .026, cr, suave=False), tubo([di, (.94, 0, 2.30)], .028, cr, suave=False), tubo([(.60, -.42, 2.34), (.78, -.38, 2.40), (.98, -.20, 2.36), (.94, 0, 2.30), (.98, .20, 2.36), (.78, .38, 2.40), (.60, .42, 2.34)], .024, cr)]
    for y in (-.42, .42): A.append(tubo([(.66, y * .97, 2.365), (.42, y * 1.03, 2.29)], .042, cu, suave=False))
    S = []
    for t in np.linspace(0, 1, 18): x = -.96 + .62 * t; w = .20 * (1 - t) ** .6 + .035; h = .05 + .04 * math.sin(t * 3); S.append([(x, w * math.cos(a), 2.24 + .05 * (1 - t) ** 2 + h * math.sin(a) * (1 if math.sin(a) > 0 else 1.2)) for a in np.linspace(0, TAU, 24, endpoint=False)])
    A.append(sub(loft(S, cu, ang=180), 1)); [A.append(toro(.045, .012, cr, (-.86, y, 2.13 + .035 * k), seg=24, lados=8)) for y in (-.09, .09) for k in range(3)]
    A += [torno([(.17, -.012), (.20, -.012), (.20, .012), (.17, .012), (.17, -.012)], cr, 96, 30, radio=lambda a, r, z: r + (.008 * math.cos(a * 32) if r > .19 else 0)), cil(.05, .30, cr, (pe[0], .15, pe[2]), (90, 0, 0))]; A[-2].location = (pe[0], -.10, pe[2]); A[-2].rotation_euler = rad(90, 0, 0); [A.append(tubo([(pe[0], -.10, pe[2]), (pe[0] + .18 * math.cos(a), -.10, pe[2] + .18 * math.sin(a))], .014, cr, suave=False)) for a in np.linspace(0, TAU, 6)[:-1]]
    for s, a in ((-1, -35), (1, 145)): x, z = pe[0] + .36 * math.cos(math.radians(a)), pe[2] + .36 * math.sin(math.radians(a)); A += [tubo([(pe[0], s * .15, pe[2]), (x, s * .17, z)], .022, cr, suave=False), caja((.20, .13, .045), ne, .012, 2, (x, s * .25, z))]
    for dz in (.19, -.185): A.append(tubo([(pe[0], -.10, pe[2] + dz), (ej0[0], -.10, ej0[2] + dz * .38)], .011, Mat('#3a3a3e', rug=.4, metal=1), suave=False))
    mi = Mat('#c08a4a', rug=.7); mi.relieve(mi.ondas(14, 0, 0, 'Z'), .8, .04); mi.relieve(mi.ondas(10, 0, 0, 'X'), .6, .03); B = [torno([(0, 0), (.24, 0), (.30, .18), (.35, .40), (.37, .42), (.37, .45), (.34, .45), (.27, .10), (0, .06)], mi, 64, 35), toro(.365, .028, mi, (0, 0, .445), seg=64, lados=10)]; gb = grupo(B, (1.52, 0, 1.78), (0, 0, 0), (1.05, .85, 1)); A.append(gb); A.append(tubo([(1.12, 0, 1.82), (1.30, 0, 1.80)], .02, cr, suave=False))
    ho = Mat('#3f8f3a', rug=.45, barniz=.2, sss=.2, sss_r=(.4, 1, .2)); rg = np.random.default_rng(5)
    for i in range(26): a = rg.random() * TAU; q = .30 * rg.random() ** .5; hoja3d(.26, ho, (1.52 + q * math.cos(a), q * math.sin(a) * .8, 2.22), (0, -35 - 35 * rg.random(), math.degrees(a)), .34)
    for i in range(20): a = i * 2.4; q = .34 * math.sqrt((i + .5) / 20); c = ('#ff5a7a', '#ffffff', '#ff9a2a', '#ff5a7a', '#c45aff')[i % 5]; flor(.095 + .03 * rg.random(), Mat(c, rug=.6, sss=.3, sss_e=.03), Mat('#ffd21a', rug=.6), (1.52 + q * 1.1 * math.cos(a), q * math.sin(a) * .9 - .06, 2.44 + .16 * (1 - (q / .34) ** 2) + .04 * rg.random()), (rg.normal(35, 14), rg.normal(0, 16), rg.normal(0, 30)))
    grupo(todos(), (.12, 0, -1.34), (0, 0, 0), .94); mundo('#fff8e0', '#e0b83a', .62); panel((-3.0, -4.0, 3.6), (0, 0, 0), (2.4, 2.6), 260, '#fffaf0'); panel((4.4, -2.4, 1.0), (.4, 0, 0), (1, 3.6), 130, '#fff0c8'); panel((.4, 3.6, 3.6), (0, 0, 0), (5, 2), 240, '#ffffff'); camara((0, -11, .5), (0, 0, 0), 70)
def flor(r, m, mc, pos, giro, n=6):
    A = []
    for k in range(n): o = esfera(r * .62, m, (r * .62, 0, 0), (1, .62, .16), seg=20); A.append(grupo([o], (0, 0, 0), (0, -14, k * 360 / n)))
    A.append(esfera(r * .30, mc, (0, 0, r * .06), (1, 1, .7), seg=20)); return grupo(A, pos, giro)

# ---------------------------------------------------------------- herramientas
def llave(l, m, rel=None):
    """Llave combinada: boca abierta de un lado, estriada del otro."""
    C = [(-l / 2 + .04, -.075), (l / 2 - .30, -.075)]; b = [(l / 2 + .235 * math.cos(a), .235 * math.sin(a)) for a in np.linspace(math.radians(-140), math.radians(-28), 16)]; bo = [(l / 2 + .02, -.105), (l / 2 - .05, -.05), (l / 2 - .05, .05), (l / 2 + .02, .105)]; b2 = [(l / 2 + .235 * math.cos(a), .235 * math.sin(a)) for a in np.linspace(math.radians(28), math.radians(140), 16)]; C = [(l / 2 - .34, -.072)] + b + bo + b2 + [(l / 2 - .34, .072), (-l / 2 + .28, .072)] + [(-l / 2 + .205 * math.cos(a), .205 * math.sin(a)) for a in np.linspace(math.radians(24), math.radians(336), 40)] + [(-l / 2 + .28, -.072)]
    an = [(-l / 2 + (.118 + .012 * math.cos(a * 12)) * math.cos(a), (.118 + .012 * math.cos(a * 12)) * math.sin(a)) for a in np.linspace(0, TAU, 72, endpoint=False)]; return [lamina([C, an], .095, m, .022, 4), lamina([rrect(l - 1.05, .075, .036)], .012, rel or m, .004, 2, pos=(0, 0, .044))]
@toma
def ferrobravo():
    escena(1280, 640, 100); cr = acero(.16, '#dfe4ea'); ce = acero(.30, '#aab0b8'); ro = Mat('#e2261a', rug=.28, barniz=.8, sss=.1); ne = Mat('#1b1c20', rug=.55); ma = madera('#a8692f', '#dca45c', .9, 2, .38, .5)
    # martillo
    M = [loft([[(x * w, y * d, z) for x, y in [(math.cos(a), math.sin(a)) for a in np.linspace(0, TAU, 24, endpoint=False)]] for z, w, d in ((0, .085, .115), (.04, .10, .135), (.5, .095, .13), (1.0, .075, .10), (1.6, .065, .085), (2.05, .07, .09), (2.35, .065, .085))], ma, ang=50), loft([[(x * .11, y * .145, z) for x, y in [(math.cos(a), math.sin(a)) for a in np.linspace(0, TAU, 24, endpoint=False)]] for z in (-.005, .02, .80, .84)], ro, ang=50)]
    M += [caja((.40, .20, .24), ce, .03, 3, (.02, 0, 2.28)), cil(.095, .16, ce, (.20, 0, 2.28), (0, 90, 0), .01), cil(.155, .16, cr, (.34, 0, 2.28), (0, 90, 0), .03)]; un = []
    for s in (-1, 1): un.append(loft([[(x, s * (.035 + .045 * t) + yy, z + zz) for yy, zz in ((-w, -h), (w, -h), (w, h), (-w, h))] for t, x, z, w, h in ((0, -.16, 2.29, .045, .11), (.35, -.34, 2.30, .042, .075), (.7, -.52, 2.25, .036, .045), (1, -.68, 2.12, .024, .018))], cr, ang=60)); sub(bisel(un[-1], .012, 2), 2)
    H = [grupo(M + un, (0, 0, 0), (0, 0, 8))]; L = grupo(llave(2.6, cr, ro), (0, 0, 1.36), (90, 90, 0)); L.rotation_euler = (Matrix.Rotation(math.radians(20), 3, 'Z') @ Matrix.Rotation(math.radians(90), 3, 'X') @ Matrix.Rotation(math.radians(-90), 3, 'Z')).to_euler(); H.append(L)
    D = [torno([(0, 0), (.10, 0), (.15, .03), (.165, .12), (.165, .62), (.13, .74), (.105, .80), (.115, .90), (.12, .95), (.06, 1.0), (0, 1.0)], ro, 96, 40, radio=lambda a, r, z: r * (1 - .13 * abs(math.sin(a * 3)) ** 3 * float(suave(.03, .12, np.array(z)) * suave(.78, .60, np.array(z))))), torno([(.117, .86), (.128, .88), (.128, .95), (.115, .97)], ne, 64), cil(.045, 1.30, cr, (0, 0, .98)), loft([[(x * w, y * d, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, d in ((2.26, .036, .036), (2.40, .075, .022), (2.52, .07, .012))], cr, ang=30)]; H.append(grupo(D, (0, 0, 0), (0, 0, 0)))
    Z = []; az = Mat('#1b4fd0', rug=.35, barniz=.5)
    for q in (-1, 1):
        Z.append(loft([[(q * x + u, v, z) for u, v in rrect(w, .13, .055, 5)] for x, z, w in ((.34, 0, .10), (.36, .10, .16), (.33, .5, .17), (.26, .95, .17), (.15, 1.30, .17), (.06, 1.48, .17))], az, ang=50)); Z.append(loft([[(q * x + u, v, z) for u, v in rrect(w, .12, .04, 5)] for x, z, w in ((.05, 1.42, .18), (.0, 1.60, .24), (-.07, 1.72, .22), (-.10, 1.86, .17), (-.085, 2.10, .13), (-.05, 2.30, .08))], cr, ang=50))
    Z.append(cil(.10, .17, ce, (0, .085, 1.60), (90, 0, 0), .02)); H.append(grupo(Z, (0, 0, 0), (0, 0, 0)))
    for h, a, y, e, l in ((H[1], -44, .30, 1.0, .35), (H[2], -17, -.10, 1.05, .30), (H[0], 10, -.40, 1.06, .35), (H[3], 37, .2, 1.05, .30)): c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); grupo([h], (1.02 + l * s, y, -1.70 + l * c), (0, a, 0), e)
    for x, y, z, r, g in ((-.82, -.6, 1.02, .15, (60, -30, 0)), (2.75, -.2, 1.02, .13, (70, 40, 0)), (2.85, -.5, -.25, .10, (30, 40, 0))): o = lamina([[(r * math.cos(a), r * math.sin(a)) for a in np.linspace(0, TAU, 7)[:-1]], [(r * .52 * math.cos(a), r * .52 * math.sin(a)) for a in np.linspace(0, TAU, 33)[:-1]]], r * .8, cr, r * .10, 3); o.location = (x, y, z); o.rotation_euler = rad(*g)
    mundo('#ffffff', '#26262e', .5); panel((-2.6, -3.6, 3.2), (.8, 0, 0), (1.6, 3.0), 200, '#fffaf0'); panel((4.6, -2.0, .6), (1, 0, 0), (.9, 3.8), 150, '#ffffff'); panel((1.2, 3.4, 3.4), (1, 0, 0), (5, 1.8), 280, '#fff6e0'); panel((.6, -4.0, -2.8), (.8, 0, 0), (3, .8), 50, '#ffb400'); camara((0, -9.8, .3), (0, 0, .04), 64)

# ---------------------------------------------------------------- mochilas
def mochila(c='#1f8f7a', c2='#ffcf3a', c3='#e2482a', c4='#3a2416', etiq=None):
    """Mochila de lona, frente a -Y, de 1.7 x 2.3."""
    def lona(c, e=1.0): m = Mat(c, rug=.78, pelusa=.35, pelusa_c='#ffffff', sss=.03); m.relieve(m.ondas(60 * e, 0, 0, 'X'), .25, .008); m.relieve(m.ondas(60 * e, 0, 0, 'Z'), .25, .008); m.relieve(m.ruido(1.6, 4), .5, .12); return m
    L, L2, L3 = lona(c), lona(c2), lona(c3); cu = cuero(c4, '#5a3a22'); me = Mat('#e8c27a', rug=.2, metal=1); ci = Mat(c4, rug=.6); A = []
    def bulto(w, d, h, m, pos, giro=(0, 0, 0), r=.28, inf=.10, semilla=1): o = caja((w, d, h), None, 0, cortes=9); o.data.materials.append(m.m); deformar(o, lambda a: a * np.stack([1 + inf * np.cos(a[:, 2] / h * math.pi) * (1 - .3 * np.abs(a[:, 1] / d * 2)), 1 + inf * 2.2 * np.cos(a[:, 2] / h * math.pi) * np.cos(a[:, 0] / w * math.pi), 1 + inf * .5 * np.cos(a[:, 0] / w * math.pi)], 1)); abollar(o, .035, 1.8, 3, semilla); bisel(o, r, 6, 60); sub(o, 1); o.location = pos; o.rotation_euler = rad(*giro); return o
    A += [bulto(1.62, .78, 2.05, L, (0, 0, 1.05), r=.24), bulto(1.22, .34, .98, L2, (0, -.50, .62), r=.13, semilla=3), bulto(.30, .58, .82, L, (-.90, -.05, .55), (0, -4, 0), r=.10, semilla=4), bulto(.30, .58, .82, L, (.90, -.05, .55), (0, 4, 0), r=.10, semilla=5)]
    ta = bulto(1.66, .96, .34, L3, (0, -.08, 2.10), (5, 0, 0), r=.13, semilla=6); A.append(ta); V = bulto(1.40, .10, .66, L3, (0, -.60, 1.80), (-7, 0, 0), r=.05, inf=.03, semilla=7); A.append(V)
    for x in (-.42, .42): A += [caja((.13, .03, .95), cu, .010, 2, (x, -.70, 1.42), (-3, 0, 0)), lamina([rrect(.24, .20, .04), rrect(.15, .11, .02)], .035, me, .010, 2, pos=(x, -.745, 1.26), giro=(87, 0, 0)), caja((.018, .03, .15), me, .005, 1, (x, -.765, 1.26))]
    z = [(-.52, -.735, .98), (-.30, -.80, 1.02), (0, -.82, 1.03), (.30, -.80, 1.02), (.52, -.735, .98)]; A.append(tubo(z, .020, me)); A.append(tubo([(.50, -.78, .97), (.52, -.80, .86), (.51, -.80, .78)], .022, cu)); A.append(tubo([(-.24, .10, 2.26), (-.20, .06, 2.52), (0, .04, 2.60), (.20, .06, 2.52), (.24, .10, 2.26)], .055, cu, res=6))
    for s in (-1, 1): A.append(cinta([(s * .36, .42, 2.10), (s * .62, .72, 1.95), (s * .74, .84, 1.35), (s * .66, .70, .55), (s * .62, .42, .22)], .11, [c4, c4], cu, 16, 8, aplasta=.4))
    if etiq: p = Mat('#ffffff', rug=.55); i = p.imagen(archivo(etiq)); p.pintar(i.outputs[0]); p.pon('Alpha', i.outputs[1]); o = malla('parche', [(-.38, 0, -.27), (.38, 0, -.27), (.38, 0, .27), (-.38, 0, .27)], [(0, 1, 2, 3)], p, [(0, 0), (1, 0), (1, 1), (0, 1)]); o.location = (0, -.735, .58); o.rotation_euler = rad(0, 0, 0); A.append(o)
    return A
def esterilla(m, m2, cu, pos, w=2.0, r=.24):
    """Bolsa de dormir enrollada."""
    P = [(r * (1 - .055 * k) * math.cos(a) * (1 - a / 60), r * (1 - .055 * k) * math.sin(a) * (1 - a / 60)) for k, a in [(a / TAU, a) for a in np.linspace(0, TAU * 3.2, 120)]]; A = [cil(r, w, m, (-w / 2, 0, 0), (0, 90, 0), .05)]
    for s in (-1, 1): A.append(tubo([(s * (w / 2 + .004), y, z) for y, z in P], .010, m2, suave=False, res=3))
    for x in (-.42, .42): A.append(toro(r + .012, .022, cu, (x, 0, 0), (0, 90, 0), 64, 10, esc=(1, 1, 3.2)))
    return grupo(A, pos)
@toma
def trotaloma():
    """Mochila cargada con todo: bolsa de dormir, farol, mapa, taza."""
    escena(1280, 640, 104); A = mochila(etiq='parche_trotaloma'); cu = cuero('#3a2416', '#5a3a22'); ro = Mat('#ffcf3a', rug=.7, pelusa=.4); ro.relieve(ro.ruido(2, 4), .6, .1); A.append(esterilla(ro, Mat('#8a5a10', rug=.8), cu, (0, -.16, 2.56))); me = Mat('#d8322a', rug=.35, barniz=.5)
    A += [torno([(0, 0), (.17, 0), (.19, .03), (.19, .36), (.20, .38), (.18, .39), (.17, .05), (0, .04)], me, 64, 35), tubo([(.18, 0, .30), (.33, 0, .28), (.33, 0, .10), (.18, 0, .08)], .022, me)]; B = grupo(A[-2:], (.62, -.72, 1.02), (0, 26, -30)); A = A[:-2] + [B]; pa = Mat('#ffffff', rug=.8); pa.pintar(pa.imagen(archivo('mapa')).outputs[0]); A.append(cil(.075, 1.05, pa, (-.92, -.02, .75), (0, -9, 0))); A.append(cil(.06, 1.35, pa, (-.80, .12, .75), (0, -3, 0)))
    bo = Mat('#e9edf0', rug=.18, metal=1); A += [cil(.135, .95, bo, (.92, -.05, .55), (0, 5, 0), .03), cil(.10, .14, Mat('#e2482a', rug=.4), (1.00, -.05, 1.50), (0, 5, 0), .02)]
    grupo(A, (1.02, 0, -1.42), (0, 0, 20), .98); mundo('#fff6dc', '#2f8f7a', .52); panel((-2.6, -3.6, 3.2), (.8, 0, 0), (1.8, 2.8), 200, '#fff6e2'); panel((4.4, -2.0, .8), (1, 0, 0), (.9, 3.6), 120, '#ffe6b8'); panel((1.2, 3.4, 3.4), (1, 0, 0), (5, 1.8), 270, '#ffffff'); camara((0, -9.6, .7), (0, 0, .02), 62)

# ---------------------------------------------------------------- notebook que flota
def pluma(l, m, m_c, pos, giro, semilla=1):
    """Pluma de ave: canon curvo y barbas finas."""
    rg = np.random.default_rng(semilla); V, F = [], []; n = 230; eje = lambda t: Vector((t * l, 0, .16 * l * math.sin(t * 2.2)))
    for s in (-1, 1):
        for i in range(n):
            t = .13 + .86 * i / n; w = l * .135 * (math.sin(math.pi * min(1, (t - .10) / .92) ** .62) ** .8) * (1 + .05 * rg.normal()) * (1 if rg.random() > .03 else .75) * (.85 if s < 0 else 1.05); p = eje(t); a = math.radians(50 - 18 * t); b = len(V); q = l * .0052
            for k in range(6): u = k / 5; x, y = u * w * math.cos(a) * (1.15 + .1 * u), s * u * w * math.sin(a); V += [(p.x + x - q, y, p.z - .32 * (u * w) ** 2 / (.14 * l) + .010 * l * math.sin(i * .9) * u * .25), (p.x + x + q, y, p.z - .32 * (u * w) ** 2 / (.14 * l) + .010 * l * math.sin(i * .9) * u * .25)]
            F += [(b + 2 * k, b + 2 * k + 1, b + 2 * k + 3, b + 2 * k + 2) for k in range(5)]
    A = [malla('barbas', V, F, m, ang=180), tubo([tuple(eje(t)) for t in np.linspace(-.04, .98, 14)], l * .010, m_c, radios=[1.2, 1.1, .8, .5, .15])]
    for i in range(26): t = .10 + .09 * rg.random(); p = eje(t); a = rg.random() * TAU; A.append(tubo([tuple(p), tuple(p + Vector((.05 * l, .05 * l * math.cos(a), .04 * l * math.sin(a)))), tuple(p + Vector((.10 * l, .085 * l * math.cos(a), .06 * l * math.sin(a))))], l * .0016, m, res=2))
    return grupo(A, pos, giro)
@toma
def featherbook():
    """Notebook finita que descansa sobre una pluma."""
    escena(1280, 640, 104); al = Mat('#ffd9cc', rug=.28, metal=.85); W, D = 2.7, 1.78; te = Mat('#2a1a4e', rug=.55); ne = Mat('#0a0814', rug=.08, barniz=1); B = [lamina([rrect(W, D, .11)], .058, al, .020, 3)]
    for r in range(5):
        for k in range(14):
            if r == 4 and 4 <= k <= 8: continue
            B.append(caja((.150, .150, .016), te, .008, 2, (-1.12 + k * .1725, .62 - r * .1735, .034)))
    B.append(caja((.84, .150, .016), te, .008, 2, (-.085, -.074, .034))); B.append(lamina([rrect(.92, .52, .04)], .004, Mat('#f6c9ba', rug=.35, metal=.6), .001, 2, pos=(0, -.50, .030)))
    T = [lamina([rrect(W, D, .11)], .036, al, .014, 3), lamina([rrect(W - .04, D - .04, .095)], .004, ne, .001, 2, pos=(0, 0, .019))]; p = Mat('#000000', rug=.12, barniz=1); i = p.imagen(archivo('pantalla_pluma')); p.K.new(i.outputs[0], p.b.inputs['Emission Color']); p.b.inputs['Emission Strength'].default_value = 1.0; w, h = W - .13, D - .15; T.append(malla('pant', [(x, y, .0225) for x, y in rrect(w, h, .06)], [tuple(range(60))], p, [(.5 + x / w, .5 + y / h) for x, y in rrect(w, h, .06)]))
    t = grupo(T, (0, D / 2, .04), (0, 0, 0)); [setattr(o, 'location', (o.location[0], D / 2 + .01, o.location[2])) for o in T]; t.rotation_euler = rad(74, 0, 0); g = grupo(B + [t], (0, 0, 0), (0, 0, 0)); grupo([g], (.98, .1, -.52), (12, -9, -26), .90)
    pl = Mat('#ffffff', rug=.75, sss=.5, sss_r=(1, .8, .8), sss_e=.1, pelusa=.4); ca = Mat('#fff3e6', rug=.3, barniz=.3); q = pluma(3.7, pl, ca, (-1.05, -.85, -1.28), (24, -7, 8), 3); pluma(1.0, pl, ca, (-1.45, -.4, .92), (60, -30, 40), 5); pluma(.8, pl, ca, (2.35, -.6, 1.02), (30, 40, 120), 7)
    mundo('#fff4f0', '#ff9a86', .62); panel((-2.6, -3.4, 3.4), (.8, 0, 0), (2.0, 2.6), 170, '#fffaf6'); panel((4.6, -1.6, .8), (1, 0, 0), (.9, 3.4), 100, '#ffd9f0'); panel((1.2, 3.4, 3.4), (1, 0, 0), (5, 1.8), 230, '#ffffff'); camara((0, -9.6, 1.3), (0, 0, -.02), 62)

# ---------------------------------------------------------------- sillon
@toma
def nogalia():
    """Sillon, lampara y planta en un rincon tibio."""
    escena(1280, 640, 110, transp=False); te = Mat('#d2572e', rug=.85, pelusa=.6, pelusa_c='#ffb48a', sss=.05); te.relieve(te.ruido(60, 3), .35, .012); te.relieve(te.ruido(2.2, 4), .4, .10); no = madera('#5a3018', '#9a6236', .9, 2); no2 = madera('#5a3018', '#9a6236', .9, 0); A = []
    def coj(t, pos, giro=(0, 0, 0), r=.16, inf=.10, m=te, s=1): o = caja(t, None, 0, cortes=9); o.data.materials.append(m.m); deformar(o, lambda a: a * (1 + inf * np.stack([np.cos(a[:, 1] / t[1] * math.pi) * np.cos(a[:, 2] / t[2] * math.pi), np.cos(a[:, 0] / t[0] * math.pi) * np.cos(a[:, 2] / t[2] * math.pi), 2.2 * np.cos(a[:, 0] / t[0] * math.pi) * np.cos(a[:, 1] / t[1] * math.pi)], 1))); abollar(o, .025, 2.0, 3, s); bisel(o, r, 6, 60); sub(o, 1); o.location = pos; o.rotation_euler = rad(*giro); return o
    A += [coj((1.30, 1.16, .34), (0, -.02, .66), s=2), coj((1.36, .34, 1.12), (0, .58, 1.22), (-12, 0, 0), s=3), coj((1.62, 1.20, .20), (0, .06, .43), r=.09, inf=.02, s=4)]
    for s in (-1, 1): A.append(coj((.26, 1.18, .62), (s * .78, .02, .78), r=.12, inf=.05, s=5 + s))
    for sx in (-1, 1):
        for sy in (-1, 1): A.append(loft([[(sx * (.62 + .10 * (1 - z / .36)) + x * (.6 + .4 * z / .36), sy * (.44 + .08 * (1 - z / .36)) + .05 + y * (.6 + .4 * z / .36), z) for x, y in [(.055 * math.cos(a), .055 * math.sin(a)) for a in np.linspace(0, TAU, 20, endpoint=False)]] for z in (0, .12, .24, .36)], no, ang=60))
    mo = Mat('#f3dfae', rug=.9, pelusa=.7); mo.relieve(mo.ondas(16, .5, 1, 'DIAGONAL'), .7, .03); A.append(coj((.72, .20, .60), (-.16, .24, 1.06), (-20, 6, 8), r=.09, inf=.22, m=mo, s=9)); grupo(A, (.92, .1, 0), (0, 0, -24), 1.0)
    la = Mat('#1f1a18', rug=.4, metal=.4); torno([(0, 0), (.34, 0), (.34, .04), (.05, .07), (0, .07)], la, 64).location = (2.30, .62, 0); tubo([(2.30, .62, .05), (2.30, .62, 1.7), (2.24, .60, 2.30), (1.98, .52, 2.52), (1.76, .46, 2.44)], .022, la); P = Mat('#fff0d0', rug=.8, emi='#ffd48a', k=2.2, sss=.3); o = torno([(.10, .30), (.20, .28), (.40, .0), (.385, .0), (.19, .265), (.09, .285)], P, 96); o.location = (1.70, .44, 2.12); esfera(.09, luminoso('#ffe0a0', 26), (1.70, .44, 2.22)); punto((1.70, .44, 2.08), 38, '#ffc67a', .1)
    ma = Mat('#f2ece0', rug=.5, barniz=.3); torno([(0, 0), (.22, 0), (.30, .10), (.33, .50), (.30, .52), (.28, .46), (0, .44)], ma, 96).location = (-.52, .78, 0); ho = Mat('#2f7a3a', rug=.38, barniz=.3, sss=.15, sss_r=(.4, 1, .2)); rg = np.random.default_rng(3)
    for i in range(15): a = i * 2.4 + rg.normal(0, .2); l = .62 + .5 * rg.random(); e = 48 + 34 * rg.random(); tubo([(-.52, .78, .4), (-.52 + .10 * math.cos(a), .78 + .10 * math.sin(a), .8), (-.52 + .20 * math.cos(a), .78 + .20 * math.sin(a), .95 + .35 * (e / 82))], .010, ho); hoja3d(l, ho, (-.52 + .20 * math.cos(a), .78 + .20 * math.sin(a), .95 + .35 * (e / 82)), (rg.normal(0, 14), -e + 38, math.degrees(a)), .52)
    al = Mat('#f6ead2', rug=.95, pelusa=.5); al.pintar(al.rampa(al.ruido(3, 3), (.3, '#efe0c2'), (.7, '#fbf1dc'))); o = cil(1.65, .03, al, (.95, -.05, 0), b=.012, lados=128); o.scale = (1.15, .8, 1)
    me = madera('#6b3c1e', '#a8703e', 1.0, 0); cil(.36, .035, me, (-.02 - .02, -.62, .52), b=.012); [tubo([(-.04 + .10 * math.cos(a), -.62 + .10 * math.sin(a), .52), (-.04 + .26 * math.cos(a), -.62 + .26 * math.sin(a), 0)], .018, me, suave=False) for a in (.6, 2.7, 4.8)]; ta = Mat('#2a6f7a', rug=.3, barniz=.6); torno([(0, 0), (.07, 0), (.10, .04), (.11, .15), (.10, .15), (.09, .05), (0, .03)], ta, 48).location = (-.12, -.66, .556); caja((.26, .19, .035), Mat('#b8382a', rug=.6), .006, 2, (.10, -.56, .575), (0, 0, 24)); caja((.24, .17, .03), Mat('#f0b63a', rug=.6), .006, 2, (.10, -.56, .608), (0, 0, 10))
    f = Mat('#eab04a', rug=.9); infinito(f, 1.7, -.002, .35); mundo('#fff0d2', '#c88a3a', .42); panel((-3.4, -3.2, 3.6), (.6, 0, .6), (2.2, 2.2), 190, '#fff0d8'); panel((3.8, -2.8, 1.6), (.8, 0, .8), (1, 2.4), 50, '#ffd9a8'); camara((-.05, -8.6, 1.62), (-.05, 0, 1.18), 58, corre=(-.048, 0))

"""Escenas de comida."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma
from esc_bebidas import hoja3d, salpicado, grano_cafe, m_grano, m_rodaja, vaso, bebida

# ---------------------------------------------------------------- helado en cono
def galleta_cono():
    """Cono de galleta con la cuadricula en relieve."""
    m = Mat('#d99a4a', rug=.55, sss=.2, sss_r=(1, .5, .2), sss_e=.06); m.pintar(m.rampa(m.ruido(4, 5), (.3, '#b8702a'), (.5, '#d99a4a'), (.72, '#ecbb6e'))); n, k = 220, 150; V, F = [], []; R, H = .62, 1.75
    for j in range(k + 1):
        t = j / k
        for i in range(n): a = TAU * i / n; r = .045 + (R - .045) * t; u, v = a / TAU * 14, t * 9.0; g = max(abs(math.sin(math.pi * (u + v))) , 0) ** .5; h = max(abs(math.sin(math.pi * (u - v))), 0) ** .5; r -= .030 * min(g, h) * min(1, t * 5) * (t < .985); V.append((r * math.cos(a), r * math.sin(a), H * t))
    for j in range(k):
        for i in range(n): F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    o = malla('cono', V, F, m, ang=180); mod(o, 'SOLIDIFY', thickness=.05, offset=-1); return o, R, H
def bola_helado(r, m, pos, semilla=1, falda=.20):
    """Bola con las estrias de la cuchara y falda irregular abajo."""
    o = ico(r, m, n=6); a = puntos(o); d = a / np.linalg.norm(a, axis=1, keepdims=True); an = np.arctan2(d[:, 1], d[:, 0]); z = d[:, 2]; f = np.exp(-((z + .60) / .10) ** 2); lob = .5 + .5 * np.sin(an * 9 + semilla) * np.sin(an * 4 + semilla * 2); es = ruido3(d * np.array([1.1, 1.1, 6.5]), 1.6, 4, semilla); gr = ruido3(d, 9, 3, semilla + 3); borde = suave(-.05, -.6, z)
    q = 1 + falda * f * (.35 + .9 * lob) + es * (.022 + .035 * borde) + gr * (.010 + .030 * borde); a = d * (r * q)[:, None]; a[:, 2] = np.maximum(a[:, 2], -r * .74 + .05 * r * lob); mover(o, a); o.location = pos; return liso(o, 180)
def m_helado(c, c2=None, sss_r=(1, .7, .6)): m = Mat(c, rug=.5, sss=.7, sss_r=sss_r, sss_e=.12, barniz=.15, barniz_rug=.3); m.relieve(m.ruido(20, 5, .7), .40, .02); (m.pintar(m.mezcla(m.rango(m.ruido(2.2, 4, dist=1), .42, .62), c, c2)) if c2 else None); return m
def granas(sup, n, l, r, colores, semilla=1, filtro=None):
    """Confites de colores pegados a una superficie."""
    d = bpy.context.evaluated_depsgraph_get(); e = sup.evaluated_get(d); me = e.to_mesh(); me.calc_loop_triangles(); T = me.loop_triangles; M = e.matrix_world; R = M.to_3x3(); A = np.array([t.area for t in T]); rg = np.random.default_rng(semilla); B = []
    for c in colores: P = [(0, -l / 2)] + [(r * math.sin(a), -l / 2 + r - r * math.cos(a)) for a in (.5, 1, 1.57)] + [(r * math.sin(a), l / 2 - r + r * math.cos(a)) for a in (1.57, 1, .5)] + [(0, l / 2)]; b = torno(P, Mat(c, rug=.25, barniz=.5), 10, 60); b.location = (0, 0, -9999); B.append(b)
    q = 0
    for i in rg.choice(len(T), n * 4, p=A / A.sum()):
        t = T[i]; p = M @ t.center; nn = (R @ t.normal).normalized()
        if filtro and not filtro(p, nn): continue
        tg = nn.orthogonal().normalized(); tg.rotate(Matrix.Rotation(rg.random() * TAU, 3, nn)); tg = (tg + nn * rg.normal(0, .25)).normalized(); copia(B[q % len(B)], p + nn * r * .5).rotation_euler = tg.to_track_quat('Z', 'Y').to_euler(); q += 1
        if q >= n: break
    e.to_mesh_clear()
def chorreado(r, m, pos, largo=.55, semilla=1, n=11, esp=.05):
    """Salsa que cae sobre una bola: casquete con lenguas."""
    rg = np.random.default_rng(semilla); L = [.35 + .75 * rg.random() for _ in range(n)]; V, F = [], []; na, nz = 160, 40
    for j in range(nz + 1):
        for i in range(na): a = TAU * i / na; u = a / TAU * n; k = int(u) % n; f = (1 - math.cos((u - int(u)) * TAU)) / 2; le = .62 + largo * L[k] * f ** .7; th = le * j / nz; e = esp * (1 + .5 * (j / nz) ** 6) * (1 if j < nz else .2); R = r + e; V.append((R * math.sin(th) * math.cos(a), R * math.sin(th) * math.sin(a), R * math.cos(th)))
    for j in range(nz):
        for i in range(na): F.append((j * na + i, (j + 1) * na + i, (j + 1) * na + (i + 1) % na, j * na + (i + 1) % na))
    o = malla('salsa', V, F, m, ang=180); o.location = pos; return o
@toma
def copolino():
    escena(640, 1280, 96); c, R, H = galleta_cono(); c.location = (-.05, 0, -2.40); c.scale = (.90, .90, .94); A = [c]; b1 = bola_helado(.70, m_helado('#ff7fb0', '#ffb0cc'), (-.06, 0, -.36), 1); b2 = bola_helado(.63, m_helado('#fff0c8', '#ffdc92'), (.09, .02, .62), 2); b3 = bola_helado(.56, m_helado('#86dcbe', '#b8f0dc', (.6, 1, .9)), (-.03, 0, 1.49), 3); sa = Mat('#3a1508', rug=.10, barniz=1, sss=.1, sss_r=(1, .3, .1)); s = chorreado(.585, sa, (-.03, 0, 1.49), .62, 4)
    granas(s, 130, .085, .016, ['#ff3f7f', '#ffd21a', '#ffffff', '#36b8ff', '#ff7a1a'], 3, lambda p, n: n.z > .15); ce = Mat('#d3122a', rug=.10, barniz=1, sss=.25, sss_r=(1, .1, .1)); esfera(.19, ce, (.02, -.06, 2.26), (1, 1, .95)); tubo([(.02, -.06, 2.42), (.08, -.05, 2.66), (.26, -.02, 2.88)], .014, Mat('#5a7a1a', rug=.5)); ob = torno([(.10, -.75), (.105, .75), (.075, .75), (.07, -.75), (.10, -.75)], Mat('#e0a656', rug=.6), 40); ob.location = (.50, .18, 2.0); ob.rotation_euler = rad(-14, 24, 0)
    grupo(todos(), (-.05, 0, -.66), (0, 7, 0), .86); mundo('#fff0f6', '#ffb0cc', .55); panel((-3.2, -3.2, 2.8), (0, 0, .2), (1.6, 3.6), 185, '#fff6f0'); panel((3.4, -1.2, .8), (0, 0, 0), (.8, 4), 105, '#ffd9ea'); panel((0, 3.4, 3.2), (0, 0, .4), (4, 2.4), 260, '#ffffff'); camara((0, -10.4, .2), (0, 0, -.02), 84)

# ---------------------------------------------------------------- hielo raspado
@toma
def kakigori():
    """Hielo raspado con almibar de frutilla en copa de vidrio."""
    escena(640, 1280, 104, rebotes=10); P = [(0, 0), (.44, 0), (.47, .03), (.40, .07), (.10, .14), (.085, .24), (.12, .42)] + curva2([(.12, .42), (.48, .56), (.80, .86), (.96, 1.22)], 10)[1:] + [(.985, 1.25), (.965, 1.275), (.94, 1.25)] + curva2([(.925, 1.22), (.77, .89), (.46, .61), (.10, .50)], 10) + [(0, .49)]
    v = torno(P, vidrio('#e6f8ff', ior=1.45), 128, 40, radio=lambda a, r, z: r + (.018 * abs(math.sin(a * 9)) * min(1, max(0, (z - .5) * 4)) * (1 if r > .3 else 0))); m = Mat('#ffffff', rug=.75, sss=.8, sss_r=(1, .85, .9), sss_e=.14); q = m.N.new('ShaderNodeSeparateXYZ'); m.K.new(m.coord(), q.inputs[0]); n = m.ruido(1.5, 5, .6); t = m.cuenta('ADD', m.rango(q.outputs[2], -.1, 1.5), m.rango(n, .3, .7, -.40, .40)); m.pintar(m.rampa(t, (.10, '#fff6f8'), (.30, '#ffc6d2'), (.46, '#ff5f7c'), (.70, '#e2123c'), (1, '#c80a30'))); m.relieve(m.ruido(26, 6, .75), 1.0, .06)
    o = ico(1, m, n=7); a = puntos(o); z = a[:, 2]; a[:, 2] = np.where(z > 0, z * 1.42, z * .5); k = np.where(z > 0, .90 + .06 * np.exp(-((z - .1) / .25) ** 2), .90); a[:, 0] *= k; a[:, 1] *= k; mover(o, a); abollar(o, .13, 1.9, 5, 3); abollar(o, .05, 8, 5, 9); o.location = (0, 0, 1.20); m2 = Mat('#ffffff', rug=.6, sss=.8, sss_r=(1, .9, .9), sss_e=.08); rg = np.random.default_rng(2)
    for i in range(240): a_ = rg.random() * TAU; h = rg.random() ** 1.4; R = .93 * math.sqrt(max(0, 1 - h ** 2)) + .02; ico(.010 + .022 * rg.random(), m2 if i % 3 else m, (R * math.cos(a_), R * math.sin(a_), 1.20 + 1.42 * h + rg.normal(0, .02)), 1, (1, .5, 1.5), tuple(rg.random(3) * 180))
    ce = Mat('#d3122a', rug=.10, barniz=1, sss=.25, sss_r=(1, .1, .1)); esfera(.21, ce, (.03, -.08, 2.74), (1, 1, .95)); tubo([(.03, -.08, 2.9), (.08, -.06, 3.2), (.24, -.02, 3.44)], .015, Mat('#5a7a1a', rug=.5)); fr = m_frutilla(); fresa(.30, fr, (-.50, -.86, 1.50), (30, -28, 20)); fresa(.27, fr, (.12, -1.0, 1.42), (38, 10, -20)); fresa(.25, fr, (.62, -.78, 1.50), (25, 40, 0)); me = Mat('#3f9a38', rug=.45, sss=.2, sss_r=(.4, 1, .2)); hoja3d(.42, me, (-.86, -.62, 1.42), (10, -30, 160), .5); hoja3d(.36, me, (.86, -.60, 1.42), (10, -20, 20), .5)
    grupo(todos(), (0, 0, -2.0), (0, 0, 0), 1.0); bpy.context.view_layer.update(); mundo('#ffffff', '#a8dcff', .62); panel((-3.2, -3.0, 3), (0, 0, 0), (1.6, 3.6), 175, '#ffffff'); panel((3.4, -1.2, .8), (0, 0, 0), (.8, 4), 105, '#cfeaff'); panel((0, 3.4, 3.0), (0, 0, .2), (4, 2.4), 260, '#ffffff'); camara((0, -10.4, 1.3), (0, 0, -.02), 84)
def m_frutilla(): m = Mat('#d81428', rug=.22, barniz=.8, sss=.3, sss_r=(1, .15, .1), sss_e=.06); c = m.celdas(17, azar=.35); m.pintar(m.rampa(c, (.10, '#f3d27a'), (.17, '#c00c20'), (.4, '#e01a30'))); m.relieve(m.rampa(c, (.0, 1.0), (.16, .15), (.42, 1.0)), .7, .03); return m
def fresa(r, m, pos, giro):
    P = curva2([(0, -1.25), (.36, -1.0), (.74, -.35), (.86, .18), (.62, .56), (.2, .60), (0, .54)], 8); o = torno([(max(a, 0) * r, b * r) for a, b in P], m, 64, 180); v = Mat('#4f9a2a', rug=.5, sss=.2, sss_r=(.4, 1, .2)); H = []
    for k in range(7): h = hoja3d(r * .75, v, (0, 0, .56 * r), (0, -8 + 14 * (k % 2), k * 360 / 7), .42); H.append(h)
    H.append(tubo([(0, 0, .56 * r), (.02 * r, 0, .8 * r), (.12 * r, 0, 1.05 * r)], .05 * r, v)); return grupo([o] + H, pos, giro)

# ---------------------------------------------------------------- pizza
def porcion(a0, a1, semilla=1, R=1.7, na=70, nr=130):
    """Porcion de pizza: masa, borde inflado, salsa y muzzarella derretida, con color por vertice."""
    r = np.linspace(.0, 1, nr) ** .9 * R; a = np.linspace(a0, a1, na); A, Q = np.meshgrid(a, r); X, Y = Q * np.cos(A), Q * np.sin(A); P = np.stack([X, Y, np.zeros_like(X)], -1).reshape(-1, 3); n1 = ruido3(P, 2.3, 4, 3).reshape(X.shape); n2 = ruido3(P, 7, 4, 5).reshape(X.shape); n3 = ruido3(P, 1.3, 3, 8).reshape(X.shape); b = 1.44 + .03 * n3; t = np.clip((Q - b) / (R - b), 0, 1); hump = np.sqrt(np.clip(1 - (t * 2 - 1) ** 2, 0, 1)) * (Q > b); bur = np.clip(n3 * 1.6, 0, 1) * hump
    q = suave(-.12, .10, n1 + .25 * n2 + .06 + .30 * suave(1.2, 1.44, Q) * -1); q *= 1 - suave(b - .07, b - .01, Q); h = .055 + .055 * q + .012 * n2 + (.21 + .05 * n3 + .06 * bur) * hump; sal = entre('#c4240c', '#8f1505', suave(-.3, .4, n2)); que = entre('#fff0c4', '#f6cf7a', suave(-.1, .5, n2 + n1 * .4)); que = que + (ln('#b4611c') - que) * (suave(.28, .55, n2 + .5 * n1) * .85)[..., None]; C = sal * (1 - q[..., None]) + que * q[..., None]
    ma = entre('#e8b566', '#a85a1e', suave(.35, .95, hump + .35 * n2)); ma = ma + (ln('#3a1a08') - ma) * (suave(.30, .62, n2 + n3 * .7) * suave(.55, .9, hump) * .85)[..., None]; k = suave(b - .02, b + .015, Q)[..., None]; C = C * (1 - k) + ma * k; V = np.stack([X, Y, h], -1).reshape(-1, 3); F = [(j * na + i, j * na + i + 1, (j + 1) * na + i + 1, (j + 1) * na + i) for j in range(nr - 1) for i in range(na - 1)]; n = len(V)
    B = np.stack([X, Y, np.zeros_like(X) + .10 * suave(R - .12, R, Q)], -1).reshape(-1, 3); V = np.concatenate([V, B]); F += [(j * na + i + n, (j + 1) * na + i + n, (j + 1) * na + i + 1 + n, j * na + i + 1 + n) for j in range(nr - 1) for i in range(na - 1)]
    for i in (0, na - 1): F += [((j * na + i), (j + 1) * na + i, (j + 1) * na + i + n, j * na + i + n)[:: (1 if i == 0 else -1)] for j in range(nr - 1)]
    F += [((nr - 1) * na + i, (nr - 1) * na + i + 1, (nr - 1) * na + i + 1 + n, (nr - 1) * na + i + n) for i in range(na - 1)]; C = np.concatenate([C.reshape(-1, 3), np.broadcast_to(ln('#c98a3c'), (n, 3))]); m = Mat('#ffffff', rug=.34, barniz=.35, barniz_rug=.2, sss=.25, sss_r=(1, .45, .2), sss_e=.05); m.pintar(m.atributo()); m.relieve(m.ruido(22, 5, .6), .35, .02); o = malla('porcion', V, F, m, ang=60); return colorear(o, C)
@toma
def crostarella():
    """Pizza margarita con una porcion que se separa."""
    escena(1280, 640, 96, transp=False); G = [porcion(TAU * k / 8 + .012, TAU * (k + 1) / 8 - .012, k) for k in range(8)]; al = Mat('#2f8a24', rug=.38, barniz=.4, sss=.25, sss_r=(.4, 1, .2)); to = Mat('#d8200e', rug=.12, barniz=1, sss=.3, sss_r=(1, .2, .1)); rg = np.random.default_rng(12); top = {k: [] for k in range(8)}
    for x, y, gz, l in ((.35, .55, 20, .52), (-.55, .62, 110, .50), (-.95, -.25, 200, .50), (.05, -.85, -60, .52), (.98, .30, 60, .46), (-.25, -.10, 150, .50), (.72, -.75, 10, .48)):
        k = int((math.atan2(y, x) % TAU) / TAU * 8)
        for d in (0, 1): top[k].append(hoja3d(l, al, (x, y, .15 + .02 * d), (rg.normal(0, 8), -8 + rg.normal(0, 5), gz + d * 74), .58))
    for i in range(9): a = .4 + i * TAU / 9 + rg.normal(0, .12); q = .55 + .62 * rg.random(); k = int((a % TAU) / TAU * 8); top[k].append(esfera(.13 + .02 * rg.random(), to, (q * math.cos(a), q * math.sin(a), .15), (1, 1, .62), seg=32))
    ol = Mat('#1c1a22', rug=.15, barniz=1)
    for i in range(8): a = .1 + i * TAU / 8 + rg.normal(0, .2); q = .4 + .8 * rg.random(); k = int((a % TAU) / TAU * 8); top[k].append(toro(.075, .034, ol, (q * math.cos(a), q * math.sin(a), .155), (rg.normal(0, 14), rg.normal(0, 14), 0), 32, 14))
    s = 6; an = TAU * (s + .5) / 8; g = grupo([G[s]] + top[s], (.42 * math.cos(an), .42 * math.sin(an), .34), (0, 0, 0)); g.rotation_euler = (Matrix.Rotation(math.radians(9), 3, Vector((-math.sin(an), math.cos(an), 0)))).to_euler(); qe = Mat('#ffe9b0', rug=.25, barniz=.5, sss=.5, sss_r=(1, .7, .3), sss_e=.05)
    for lado in (0, 1):
        for q in (.38, .62, .82, 1.04, 1.24): a0 = TAU * (s + lado) / 8; e = -.03 if lado else .03; p0 = (q * math.cos(a0 - e * 1.6), q * math.sin(a0 - e * 1.6), .10); p1 = (q * math.cos(a0 + e) + .42 * math.cos(an), q * math.sin(a0 + e) + .42 * math.sin(an), .40 - .08 * q); tubo([p0, tuple((p0[i] + p1[i]) / 2 - (.07 if i == 2 else 0) for i in range(3)), p1], .030, qe, radios=[1.8, .45, .35, .5, 1.7], res=5)
    grupo(todos(), (1.55, .22, .10), (0, 0, -72)); ta = madera('#5a3216', '#a06a38', .7); torno([(0, 0), (1.98, 0), (2.02, .03), (2.02, .08), (1.98, .11), (0, .11)], ta, 128).location = (1.55, .22, -.02)
    for x, y, gz in ((-1.0, 1.55, 30), (-.72, 1.72, 110), (-.45, -1.75, 340)): hoja3d(.50, al, (x, y, .05), (0, -6, gz), .58)
    infinito(Mat('#a3141a', rug=.7), 4.2, -.02, 2.5); mundo('#ffe9d0', '#7a1216', .4); panel((-3.6, 1.6, 4.2), (1, .2, 0), (2, 2), 300, '#fff2dc'); panel((3.8, 3.4, 2.4), (1.2, 0, 0), (2.4, 1.2), 210, '#ffe2b8'); panel((1, -4, 3.4), (1.2, 0, 0), (3, 1), 60, '#fff0e0'); camara((.12, -5.6, 3.7), (.12, .12, .02), 47, fstop=4.5, foco=(.9, -.6, .2))

# ---------------------------------------------------------------- chocolate
def m_choco(c='#4a2010', c2='#2f1207'): m = Mat(c, rug=.26, barniz=.5, barniz_rug=.12, sss=.12, sss_r=(1, .4, .2), sss_e=.05); m.pintar(m.mezcla(m.rango(m.ruido(1.4, 3), .3, .7), c, c2)); m.relieve(m.ruido(9, 4), .06, .02); return m
def tableta(nx, ny, m, roto=None, L=.62, marca=True):
    """Tableta de nx x ny cuadraditos con tapa inclinada; roto(i, j) = falta ese cuadradito."""
    R = []
    for i in range(nx):
        for j in range(ny):
            if roto and roto(i, j): continue
            x, y = (i - (nx - 1) / 2) * L, (j - (ny - 1) / 2) * L; b = bmesh.new(); bmesh.ops.create_cube(b, size=1); [setattr(v, 'co', Vector((v.co.x * (L if v.co.z < 0 else L * .74), v.co.y * (L if v.co.z < 0 else L * .74), .0 if v.co.z < 0 else .17))) for v in b.verts]; me = bpy.data.meshes.new('c'); b.to_mesh(me); b.free(); o = _obj('c', me, m); bisel(o, .022, 3, 20); o.location = (x, y, .10); liso(o, 40); R.append(o); R.append(caja((L * 1.001, L * 1.001, .12), m, 0, pos=(x, y, .05)))
            if marca: h = hoja_cacao(.17, m); h.location = (x, y, .272); R.append(h)
    return R
def hoja_cacao(r, m):
    """Relieve de una mazorca en cada cuadradito."""
    P = [(r * .52 * math.sin(a) * (1 - .18 * math.cos(a)), r * math.cos(a)) for a in [TAU * i / 40 for i in range(40)]]; o = lamina([P], .016, m, .006, 2); K = [tubo([(k * r * .17, -r * (.88 - abs(k) * .2), 0), (k * r * .26, 0, .008), (k * r * .17, r * (.88 - abs(k) * .2), 0)], .0085, m, res=3) for k in (-1, 0, 1)]
    for q in K: q.parent = o
    o.rotation_euler = rad(0, 0, 38); return o
@toma
def xocambo():
    escena(1280, 640, 96, transp=False); m = m_choco(); R = tableta(5, 3, m, lambda i, j: (i == 4 and j < 2) or (i == 3 and j == 0)); g = grupo(R, (.95, .15, .05), (0, 0, -22)); mi = m_choco('#6a3014', '#4a1e0c')
    def roto(o_pos, giro, n, se): b = tableta(*n, m); g2 = grupo(b, o_pos, giro); return g2
    roto((2.55, -.70, .30), (16, -10, 24), (1, 1), 1); roto((1.42, -1.28, .10), (4, 3, -48), (2, 1), 2); rg = np.random.default_rng(3)
    for i in range(70): a = rg.random() * TAU; q = rg.random() ** .5 * 1.1; o = ico(.018 + .065 * rg.random() ** 3, mi, (2.0 + q * math.cos(a) * 1.1, -.85 + q * math.sin(a) * .8, .03), 1, (1, .7, .6), tuple(rg.random(3) * 360)); liso(o, 10)
    co = Mat('#3d1c0e', rug=.95); o = ico(1, co, n=6); a = puntos(o); a[:, 2] = np.maximum(a[:, 2], 0) * .32; mover(o, a); abollar(o, .16, 1.8, 5, 2); o.location = (3.1, .95, -.02); o.scale = (1.0, .8, 1.0); be = Mat('#5a2a14', rug=.6, barniz=.1); be.relieve(be.ruido(8, 5), .5, .03)
    for x, y, gz in ((-1.25, -1.35, 30), (-.92, -1.58, 110), (-1.60, -1.60, -20), (-.75, 1.35, 60), (2.75, 1.0, 40), (3.25, .62, -30)): esfera(.20, be, (x, y, .10 + (.18 if x > 2 else 0)), (1.35, .78, .55), (rg.random() * 30, 0, gz))
    fo = Mat('#e9bd6a', rug=.24, metal=1); fo.relieve(fo.celdas(5, rasgo='DISTANCE_TO_EDGE'), .5, .05); pa = Mat('#0e4a4a', rug=.55, barniz=.15); pa.pintar(pa.imagen(archivo('papel_xocambo'), 'UV').outputs[0])
    def hojaP(m_, w, h, x0, z, rizo, se):
        V, F, U = [], [], []; n = 60
        for i in range(n + 1):
            u = i / n; x = x0 - u * w; al = max(0, (.42 - u) / .42); zz = z + rizo * al ** 2 * .9; xx = x - rizo * al ** 2.2 * .35
            for j in range(31): v = j / 30; V.append((xx, (v - .5) * h, zz + .018 * noise.noise(Vector((xx * 3, v * 5, se))) + .02 * al * math.sin(v * 9 + se))); U.append((1 - u, v))
        for i in range(n):
            for j in range(30): F.append((i * 31 + j, (i + 1) * 31 + j, (i + 1) * 31 + j + 1, i * 31 + j + 1))
        return malla('papel', V, F, m_, U, 180)
    a1 = hojaP(fo, 1.35, 2.04, -.28, .335, .42, 2); a2 = hojaP(pa, 1.22, 2.08, -.46, .36, .30, 5); [setattr(q, 'parent', g) for q in (a1, a2)]
    infinito(Mat('#2a120a', rug=.4), 4, 0, 2.5); mundo('#ffdcb8', '#1a0a05', .22); panel((-2.6, 3.2, 3.0), (1, 0, 0), (3.2, 1.2), 330, '#ffe2bd'); panel((4.6, .6, 2.6), (1.2, 0, 0), (1.0, 3), 190, '#ffc98a'); panel((-1, -4, 2.6), (1, 0, 0), (2, 1), 34, '#ffd9b0'); camara((-.10, -5.7, 3.3), (-.10, -.04, .02), 52, fstop=4, foco=(1.3, -.9, .25))

# ---------------------------------------------------------------- galletitas
def galletita(r, semilla, m, mc, h=.30):
    """Galleta con grietas y chispas de chocolate."""
    n, k = 120, 60; V, F = [], []; rg = np.random.default_rng(semilla)
    for j in range(k + 1):
        for i in range(n): t = j / k; a = TAU * i / n; V.append((r * t * math.cos(a), r * t * math.sin(a), 0))
    P = np.array(V, 'f4'); t = np.hypot(P[:, 0], P[:, 1]) / r; g = ruido3(P / r, 2.2, 4, semilla); f = ruido3(P / r, 7, 3, semilla + 2); gr = np.abs(ruido3(P / r, 3.2, 2, semilla + 7)); P[:, :2] *= (1 + .05 * ruido3(P / r, 1.6, 2, semilla + 4) * t)[:, None]; al = np.sqrt(np.clip(1 - np.clip((t - .72) / .28, 0, 1) ** 2, 0, 1)); P[:, 2] = h * (.62 + .30 * (1 - t ** 2) + .10 * g + .05 * f) * al - .10 * h * np.exp(-(gr / .05) ** 2) * (t < .9) * 1.6
    C = entre('#dc9a4e', '#b0672a', suave(.55, 1.0, t + .25 * g)); C = C + (ln('#f0c486') - C) * (suave(.0, .5, f + g * .5) * .5)[..., None]; C = C + (ln('#8a4a1c') - C) * (np.exp(-(gr / .05) ** 2) * .55)[..., None]
    for j in range(k):
        for i in range(n): a, b = j * n + i, j * n + (i + 1) % n; F.append((a, a + n, b + n, b))
    F2 = [(tuple(i + len(P) for i in f_[::-1])) for f_ in F]; B = P.copy(); B[:, 2] = -.02 * al * h; o = malla('galleta', np.concatenate([P, B]), F + F2, m, ang=180); colorear(o, np.concatenate([C, np.broadcast_to(ln('#b8752f'), C.shape)])); L = [o]
    for i in range(19): q = r * .86 * math.sqrt((i + .4) / 19); a = i * 2.4 + rg.normal(0, .25); x, y = q * math.cos(a), q * math.sin(a); z = P[np.argmin((P[:, 0] - x) ** 2 + (P[:, 1] - y) ** 2), 2]; c = ico(.075 + .04 * rg.random(), mc, (x, y, z + .0), 3, (1, .85, .72), (rg.normal(0, 25), rg.normal(0, 25), rg.random() * 360)); abollar(c, .03, 9, 2, i + semilla * 20); L.append(c)
    return L
def m_galleta(): m = Mat('#ffffff', rug=.72, sss=.2, sss_r=(1, .5, .25), sss_e=.05); m.pintar(m.atributo()); m.relieve(m.ruido(28, 6, .7), .55, .025); return m
def migas(n, m, c, d, semilla=1, r=.05): rg = np.random.default_rng(semilla); return [liso(abollar(ico(r * (.25 + rg.random() ** 2), m, (c[0] + rg.normal(0, d[0]), c[1] + rg.normal(0, d[1]), c[2] + .02), 2, (1, .8, .7), tuple(rg.random(3) * 360)), .02, 12, 2, i), 30) for i in range(n)]
@toma
def oatie():
    escena(1280, 640, 96, transp=False); m = m_galleta(); mc = Mat('#2c1208', rug=.16, barniz=.8, sss=.1, sss_r=(1, .4, .2)); z = .0; rg = np.random.default_rng(5)
    for i in range(5): grupo(galletita(.98 + rg.normal(0, .02), i + 1, m, mc), (1.35 + rg.normal(0, .06), .25 + rg.normal(0, .05), z), (rg.normal(0, 2.2), rg.normal(0, 2.2), rg.random() * 360)); z += .285
    grupo(galletita(.98, 9, m, mc), (2.95, -.12, .92), (78, 0, 62)); grupo(galletita(.98, 12, m, mc), (.15, -1.02, .0), (4, 0, 40)); mg = Mat('#d9964a', rug=.8); mg2 = mc; migas(60, mg, (.7, -1.0, 0), (.9, .45), 3); migas(26, mg2, (1.4, -1.2, .02), (.9, .3), 6, .07); le = Mat('#fffaf0', rug=.18, sss=.6, sss_r=(1, .9, .8), sss_e=.12, barniz=.4); H = 1.45; grupo([vaso(.44, .54, H, vidrio('#ffffff', ior=1.45)), bebida(.44, .54, .055, 1.14, H, le)], (-.32, 1.15, 0)); pa = Mat('#f1e3cc', rug=.95); pa.relieve(pa.ruido(3, 4), .3, .1)
    ta = madera('#7a4622', '#b57a44', .6); infinito(ta, 3.5, -.02, 2.0); f = infinito(Mat('#7a3d1a', rug=.9), 3.2, -.5, 2.0); mundo('#ffe6c4', '#5a2c12', .36); sol((58, 0, -52), 3.6, '#ffdfae', 3); panel((3.5, 2.6, 3.4), (1, 0, .5), (2, 2), 180, '#ffd7a0'); panel((-3, -3.4, 2.4), (.5, 0, .4), (2, 2), 60, '#fff0dc'); camara((.35, -6.9, 1.75), (.35, 0, .72), 56, fstop=3.6, foco=(1.3, -.5, .8), corre=(-.115, 0))

# ---------------------------------------------------------------- tomate con capa
def tomate(r, m, pos, giro=(0, 0, 0), semilla=1):
    v = Mat('#3f8f22', rug=.5, sss=.2, sss_r=(.4, 1, .2)); P = curva2([(0, -.80), (.35, -.80), (.80, -.52), (1.0, 0), (.88, .48), (.50, .74), (.16, .66), (0, .60)], 10); o = torno([(max(a, 0) * r, b * r) for a, b in P], m, 128, 180, radio=lambda a, q, z: q * (1 + .035 * math.cos(a * 5 + semilla) * (.6 + .4 * z / r) + .015 * math.cos(a * 3))); H = []
    for k in range(6):
        h = hoja3d(r * (.72 + .14 * math.sin(k * 2.2 + semilla)), v, (0, 0, .66 * r), (0, -10 + 12 * (k % 2), k * 60 + 8 * math.sin(k * 3)), .30); H.append(h)
    H.append(tubo([(0, 0, .60 * r), (.02 * r, 0, .86 * r), (.14 * r, .02 * r, 1.08 * r)], .055 * r, v, radios=[1.3, 1, 1.25])); return grupo([o] + H, pos, giro), o
def m_tomate(): m = Mat('#e01c0c', rug=.10, barniz=1, barniz_rug=.02, sss=.25, sss_r=(1, .18, .08), sss_e=.10); m.pintar(m.mezcla(m.rango(m.ruido(1.1, 3), .35, .75), '#dc1408', '#f03a12')); return m
@toma
def tomate_():
    """Un tomate que vuela con capa."""
    escena(1280, 640, 96); m = m_tomate(); g, t = tomate(1.05, m, (0, 0, 0), (10, 16, 20)); bpy.context.view_layer.update(); gotas(t, 300, .008, .045, vidrio(ior=1.33), 3, .5, lambda p, n: n.y < .3); ca = Mat('#ffffff', rug=.7, pelusa=.3, sss=.1); ca.pintar(ca.imagen(archivo('mantel'), 'UV', esc=(3.6, 2.4, 1)).outputs[0]); n, k = 120, 60; V, F, U = [], [], []
    for i in range(n + 1):
        u = i / n; x = .10 - 3.3 * u
        for j in range(k + 1):
            v = (j / k - .5) * 2; an = .55 + .95 * u ** .8; on = .20 * u * math.sin(u * 7.5 - v * 1.1) + .10 * u * math.sin(v * 7 + u * 4) + .05 * math.sin(v * 11) * u; y = .62 * (1 - u * .4) + .25 * v * v * (1 - u) * -2.2 + .12 * math.sin(u * 5 + v * 2) * u; V.append((x + .22 * v * v * u, y, .52 * (1 - u) ** 2 + .12 + v * an * (.42 + .32 * min(u * 3, 1)) + on)); U.append((u, j / k))
    for i in range(n):
        for j in range(k): F.append((i * (k + 1) + j, (i + 1) * (k + 1) + j, (i + 1) * (k + 1) + j + 1, i * (k + 1) + j + 1))
    c = malla('capa', V, F, ca, U, 180); mod(c, 'SOLIDIFY', thickness=.025); grupo([c], (0, 0, -.05), (0, 6, 0)); to = [((1.75, 1.7, -.72), .42), ((-1.9, 1.9, -1.0), .36), ((2.35, .9, .75), .30)]
    for p, r in to: tomate(r, m, p, (20, 30 * p[0] % 40, 50 * p[2]), 3)
    grupo(todos(), (.95, 0, 0), (0, 0, 0)); mundo('#fff2e4', '#2ab0a8', .5); panel((-2.4, -3.6, 3.2), (.8, 0, 0), (1.8, 2.6), 200, '#fffaf2'); panel((4.4, -1.6, .6), (1, 0, 0), (.8, 3.6), 120, '#ffe0cc'); panel((.6, 3.6, 3.4), (.8, 0, 0), (5, 2), 300, '#fff6e6'); camara((0, -8.6, .3), (0, 0, .02), 62)

# ---------------------------------------------------------------- hamburguesa
def cuadrado_queso(m, R, caida, semilla=1):
    """Feta cuadrada que cae derretida sobre el borde de la carne."""
    n = 90; V, F = [], []
    for j in range(n + 1):
        for i in range(n + 1): x, y = (i / n - .5) * 2.28, (j / n - .5) * 2.28; r = math.hypot(x, y); e = max(0, r - R); rr = min(r, R + .10 * (1 - math.exp(-e * 6))); z = -caida * e ** 1.15 * (1 + .25 * math.sin(math.atan2(y, x) * 5 + semilla)); V.append((x / max(r, 1e-6) * rr, y / max(r, 1e-6) * rr, z)) if r > 0 else V.append((0, 0, 0))
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; F.append((a, a + 1, a + n + 2, a + n + 1))
    o = malla('queso', V, F, m, ang=180); mod(o, 'SOLIDIFY', thickness=.045, offset=1); sub(o, 1); return o
def lechuga(R, m, semilla=1, h=.16):
    na, nr = 260, 26; V, F, C = [], [], []; rg = np.random.default_rng(semilla); f1, f2, f3 = rg.random(3) * TAU
    for j in range(nr + 1):
        for i in range(na): t = j / nr; a = TAU * i / na; r = R * (.55 + .55 * t) * (1 + .05 * math.sin(a * 5 + f3)); k = t ** 2.2; z = h * k * (math.sin(a * 13 + f1) * .7 + math.sin(a * 29 + f2) * .45 + math.sin(a * 7 + f3) * .5) - .13 * k; V.append((r * math.cos(a), r * math.sin(a), z)); C.append(entre('#d9ee9a', '#4fa51e', np.array(suave(.35, 1, t)))[0] if False else tuple(ln('#d6ec94') * (1 - t ** 1.5) + ln('#3f9a1a') * t ** 1.5))
    for j in range(nr):
        for i in range(na): F.append((j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i))
    o = malla('lechuga', V, F, m, ang=180); colorear(o, np.array(C)); mod(o, 'SOLIDIFY', thickness=.018); return o
@toma
def bocaron():
    """Hamburguesa doble de frente, con todo."""
    escena(880, 880, 110); pan = Mat('#c8742a', rug=.30, barniz=.45, barniz_rug=.18, sss=.2, sss_r=(1, .45, .2), sss_e=.06); q = pan.N.new('ShaderNodeSeparateXYZ'); pan.K.new(pan.coord(), q.inputs[0]); t = pan.cuenta('ADD', pan.rango(q.outputs[2], -.02, .62), pan.rango(pan.ruido(2.5, 4), .3, .7, -.16, .16)); pan.pintar(pan.rampa(t, (.0, '#f4d9a4'), (.14, '#e6ac5c'), (.36, '#c87428'), (.95, '#96480f'))); pan.relieve(pan.ruido(3, 3), .12, .05)
    sup = torno(curva2([(0, -.04), (.90, -.04), (1.10, .06), (1.16, .22), (1.05, .50), (.72, .76), (.34, .88), (0, .91)], 10), pan, 128, 180); abollar(sup, .025, 1.6, 3, 2); sup.location = (0, 0, .42); inf = torno(curva2([(0, -.36), (.80, -.36), (1.02, -.30), (1.12, -.14), (1.10, .0), (1.02, .05), (0, .05)], 8), pan, 128, 180); abollar(inf, .02, 1.6, 3, 5); inf.location = (0, 0, -1.02); inf.rotation_euler = rad(180, 0, 0); inf.location = (0, 0, -1.28); se = Mat('#f7e6bd', rug=.35, barniz=.3, sss=.3, sss_r=(1, .8, .5), sss_e=.03); bpy.context.view_layer.update(); rg = np.random.default_rng(8); base = esfera(1, se, (0, 0, -999), seg=16); M = sup.data; hechas = []
    for v in rg.permutation(len(M.vertices)):
        p, n = M.vertices[v].co, M.vertices[v].normal
        if n.z < .42 or rg.random() > .8 or any((p - h).length < .135 for h in hechas): continue
        c = copia(base, sup.matrix_world @ p + n * .006); tg = n.orthogonal(); tg.rotate(Matrix.Rotation(rg.random() * TAU, 3, n)); c.rotation_euler = Matrix((tg.normalized(), n.cross(tg).normalized(), n)).transposed().to_euler(); c.scale = (.062, .036, .022); hechas.append(p.copy())
        if len(hechas) > 130: break
    ca = Mat('#54260f', rug=.42, barniz=.35, barniz_rug=.25, sss=.08, sss_r=(1, .3, .2)); ca.pintar(ca.rampa(ca.ruido(5, 7, .7), (.3, '#2a0f05'), (.5, '#5c2a12'), (.72, '#8a4a24'))); ca.relieve(ca.ruido(13, 7, .75), .9, .06)
    for z, s in ((-.62, 3), (-.25, 7)): o = torno(curva2([(0, -.15), (1.02, -.15), (1.15, -.07), (1.17, .04), (1.10, .13), (0, .15)], 10), ca, 200, 180); abollar(o, .07, 4, 6, s); abollar(o, .03, 13, 4, s + 1); o.location = (0, 0, z)
    qu = Mat('#ffb21a', rug=.22, barniz=.5, sss=.4, sss_r=(1, .55, .12), sss_e=.08); a = cuadrado_queso(qu, 1.10, .86, 1); a.location = (0, 0, -.44); a.rotation_euler = rad(0, 0, 38); b = cuadrado_queso(qu, 1.10, .80, 4); b.location = (0, 0, -.07); b.rotation_euler = rad(0, 0, 10)
    le = Mat('#ffffff', rug=.40, barniz=.3, sss=.3, sss_r=(.5, 1, .2), sss_e=.04); le.pintar(le.atributo()); le.relieve(le.ruido(11, 5), .5, .03); l1 = lechuga(1.22, le, 1, .13); l1.location = (0, 0, .10); l2 = lechuga(1.24, le, 5, .12); l2.location = (0, 0, -.92)
    to = Mat('#d9200e', rug=.12, barniz=.9, sss=.3, sss_r=(1, .2, .1), sss_e=.06)
    for x, y, z in ((-.42, -.40, .17), (.46, -.36, .18), (.02, .4, .18)): cil(.62, .10, to, (x, y, z), (rg.normal(0, 2), rg.normal(0, 2), 0), b=.03)
    ce = Mat('#c86aa0', rug=.2, barniz=.7, sss=.5, sss_r=(1, .5, .8), sss_e=.05)
    for x, y, r in ((-.55, -.42, .56), (.50, -.46, .54), (0, -.2, .66)): toro(r, .040, ce, (x, y, .33), (rg.normal(0, 3), rg.normal(0, 3), 0), 72, 12, esc=(1, 1, 1.0))
    sa = Mat('#fff0cf', rug=.12, barniz=.9, sss=.4, sss_r=(1, .8, .5), sss_e=.06); cil(1.02, .10, sa, (0, .05, .25), b=.04); cil(.80, .14, le2 := Mat('#7cc43a', rug=.5), (0, 0, .05)); cil(.84, .14, le2, (0, 0, -.94))
    pe = Mat('#6f8f2a', rug=.22, barniz=.7, sss=.25, sss_r=(.6, 1, .2), sss_e=.05); [cil(.30, .065, pe, (x, y, -.80), (0, 0, 0), b=.02) for x, y in ((-.82, -.52), (-.30, -.86), (.34, -.84), (.84, -.48))]
    grupo(todos(), (0, 0, 0), (0, 0, 0)); salpicado(se, 14, (-1.9, -.4, -.6), (1.9, .4, 1.7), .025, .05, 6, .6); mundo('#fff0d0', '#ff9a1a', .5); panel((-3.0, -3.4, 3.0), (0, 0, .1), (1.8, 2.8), 205, '#fff4e0'); panel((3.4, -1.8, .6), (0, 0, 0), (.9, 3.4), 125, '#ffe0b0'); panel((.4, 3.2, 3.4), (0, 0, .3), (4, 2), 300, '#fff2cc'); panel((0, -3.4, -2.2), (0, 0, -.6), (3, 1), 40, '#ffb860'); camara((0, -9.0, .70), (0, 0, .0), 98)

# ---------------------------------------------------------------- donas
def dona(c, m_t, semilla=1, confites=None, rayas=None, R=.62, r=.36):
    """Dona glaseada: masa con la banda clara y glaseado de borde ondulado."""
    ma = Mat('#c9853c', rug=.55, sss=.25, sss_r=(1, .5, .2), sss_e=.05); q = ma.N.new('ShaderNodeSeparateXYZ'); ma.K.new(ma.coord(), q.inputs[0]); ma.pintar(ma.rampa(ma.rango(q.outputs[2], -.30, .30), (.0, '#b06a26'), (.40, '#c98a42'), (.50, '#f3d9a6'), (.62, '#d79a50'), (1, '#c07a34'))); ma.relieve(ma.ruido(14, 5), .25, .03); o = toro(R, r, ma, seg=128, lados=48); o.scale = (1, 1, .82); a = puntos(o); mover(o, a); abollar(o, .035, 2.2, 3, semilla); n, k = 200, 46; V, F = [], []; f = np.random.default_rng(semilla).random(6) * TAU
    for j in range(k + 1):
        for i in range(n):
            a = TAU * i / n; e0 = -.10 + .20 * math.sin(a * 5 + f[0]) * .5 + .14 * math.sin(a * 8 + f[1]) * .5 + .10 * math.sin(a * 13 + f[2]) * .4; e1 = math.pi + .15 - .12 * math.sin(a * 4 + f[3]); th = e0 + (e1 - e0) * j / k; g = r + .045 * min(1, 5.5 * min(j, k - j) / k) ** .5; V.append(((R + g * math.cos(th)) * math.cos(a), (R + g * math.cos(th)) * math.sin(a), g * math.sin(th) * .82))
    for j in range(k):
        for i in range(n): F.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    gl = malla('glas', V, F, m_t, ang=180); L = [o, gl]; e = None
    if rayas:
        P = []
        for i in range(29): t = i / 28; x = (t - .5) * 2.0; y = .98 * (1 if i % 2 else -1) * math.sqrt(max(0, 1 - (x / 1.03) ** 2)); P.append((x, y))
        Q = []
        for (x0, y0), (x1, y1) in zip(P, P[1:]):
            for s in range(16): u = s / 16; x, y = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u; d = abs(math.hypot(x, y) - R) / (r + .05); z = .82 * (r + .05) * math.sqrt(max(0, 1 - d * d)) if d < 1 else 0; Q.append((x, y, z + .012))
        L.append(tubo(Q, .026, rayas, suave=False, res=5))
    return L, gl
def m_glaseado(c, **k): return Mat(c, rug=.10, barniz=1, barniz_rug=.02, sss=.35, sss_r=(1, .6, .6), sss_e=.08, **k)
@toma
def munchloop():
    """Donas que flotan alrededor de una grande."""
    escena(880, 880, 96); D = [('#ff5fa6', 1, ['#ffffff', '#ffd21a', '#36c8ff', '#7a3cff', '#ff7a1a'], None, (0, 0, 0), (58, 0, 0), 1.28), ('#4a2010', 2, None, '#fff3e0', (-1.72, .9, 1.42), (40, -28, 20), .72), ('#fff4e6', 3, ['#ff3f7f', '#36c8ff', '#ffd21a'], None, (1.75, .8, 1.38), (48, 30, 0), .70), ('#3fc9b8', 4, None, '#ffffff', (-1.78, .5, -1.42), (66, 20, 30), .74), ('#ffb52a', 5, ['#7a2a10', '#ffffff'], None, (1.72, .6, -1.45), (60, -24, 0), .74)]
    for c, s, co, ra, p, g, e in D:
        L, gl = dona(c, m_glaseado(c), s, None, Mat(ra, rug=.15, barniz=.8, sss=.3) if ra else None); bpy.context.view_layer.update(); n0 = set(bpy.context.scene.objects)
        if co: granas(gl, 170, .10, .019, co, s, lambda p, n: n.z > .30)
        N = [o for o in bpy.context.scene.objects if o not in n0 and o.location.z > -900]; grupo(L + N, p, g, e)
    mundo('#fff0f8', '#ff9ac6', .55); panel((-3.0, -3.6, 3.2), (0, 0, 0), (1.8, 2.8), 215, '#fff8f4'); panel((3.6, -1.8, .8), (0, 0, 0), (.9, 3.6), 120, '#ffe0f0'); panel((.4, 3.2, 3.6), (0, 0, .3), (4, 2), 280, '#ffffff'); camara((0, -9.4, .0), (0, 0, 0), 86)

"""Mas comida: sushi, ramen, mochi, flan, bollos al vapor, pollo frito, medialuna, pochoclo."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma
from esc_bebidas import hoja3d, salpicado
from esc_comida import m_frutilla, fresa

def arroz(n, donde, m, semilla=1, l=.085):
    """Granos de arroz: donde(rg) devuelve un punto."""
    b = esfera(1, m, (0, 0, -999), seg=14); rg = np.random.default_rng(semilla); R = []
    for i in range(n): c = copia(b, donde(rg), tuple(rg.random(3) * 360)); c.scale = (l * .30, l * .30, l * .62); R.append(c)
    return R
def ovalo(rx, ry, z, p=2.6, n=40): return [(rx * math.copysign(abs(math.cos(a)) ** (2 / p), math.cos(a)), ry * math.copysign(abs(math.sin(a)) ** (2 / p), math.sin(a)), z) for a in np.linspace(0, TAU, n, endpoint=False)]
def nigiri(m_a, m_t, tipo='salmon', semilla=1):
    """Bocado de arroz con una lonja encima; largo 1.5 en X."""
    A = [loft([ovalo(.66 * k, .27 * k, z) for z, k in ((.0, .86), (.04, .97), (.14, 1.03), (.26, .98), (.34, .82), (.38, .5))], Mat('#fffaf0', rug=.5, sss=.6, sss_r=(1, .95, .85), sss_e=.05), ang=180)]
    def d(rg):
        a = rg.random() * TAU; h = rg.random(); k = 1.0 - .30 * max(0, h - .6) / .4; return (.665 * k * math.copysign(abs(math.cos(a)) ** .77, math.cos(a)), .275 * k * math.copysign(abs(math.sin(a)) ** .77, math.sin(a)), .03 + .31 * h)
    A += arroz(430, d, m_a, semilla); V, F, C = [], [], []; n, k = 90, 30; rg = np.random.default_rng(semilla)
    for i in range(n + 1):
        t = i / n; x = (t - .5) * 1.54; w = .335 * (1 - .32 * max(0, 1 - min(t, 1 - t) / .09) ** 2.2)
        for j in range(k + 1):
            v = (j / k - .5) * 2; y = v * w; z = .425 - .15 * (abs(x) / .8) ** 3.0 - .10 * abs(v) ** 2.6 + .012 * math.sin(x * 9 + v * 2); V.append((x, y, z)); u = x * 1.05 + v * .16 + .03 * math.sin(v * 6)
            if tipo == 'salmon': f = abs(((u * 5.2) % 1) - .5) * 2; c = entre('#ff6a2a', '#ffd9b8', np.array(np.clip((.22 - f) / .12, 0, 1)))
            elif tipo == 'atun': f = noise.noise(Vector((u * 3, v * 2, semilla))); c = entre('#c0142a', '#e8445a', np.array(np.clip(f * 1.5 + .4, 0, 1)))
            else: f = suave(.55, .95, np.array(abs(v))) * .9; g = abs(((x * 3.6) % 1) - .5) * 2; c = entre('#fff1ea', '#ff7a4a', np.array(max(float(f), float(np.clip((.30 - g) / .15, 0, 1)) * .85)))
            C.append(np.array(c).reshape(3))
    for i in range(n):
        for j in range(k): a = i * (k + 1) + j; F.append((a, a + k + 1, a + k + 2, a + 1))
    o = malla('lonja', V, F, m_t, ang=180); colorear(o, np.array(C)); mod(o, 'SOLIDIFY', thickness=.085, offset=1); bisel(o, .03, 3, 60); sub(o, 1); A.append(o); return A
def maki(m_a, m_n, centro, semilla=1):
    A = [torno([(0, -.24), (.40, -.24), (.42, -.22), (.42, .22), (.40, .24), (0, .24)], m_n, 80, 30), cil(.385, .50, Mat('#fffaf0', rug=.5, sss=.6, sss_r=(1, .95, .85), sss_e=.05), (0, 0, -.25))]
    def d(rg): a = rg.random() * TAU; q = .13 + .245 * math.sqrt(rg.random()); return (q * math.cos(a), q * math.sin(a), .25 + .014 * rg.random())
    A += arroz(330, d, m_a, semilla)
    for (x, y, r, m) in centro: A.append(cil(r, .54, m, (x, y, -.26), b=.02, lados=24))
    return A
@toma
def sakanami():
    """Tres nigiri y dos rolls sobre pizarra negra."""
    escena(1280, 640, 110, transp=False); a = Mat('#fffdf6', rug=.35, sss=.6, sss_r=(1, .95, .85), sss_e=.04, barniz=.3, emi='#fff0dc', k=.16); t = Mat('#ffffff', rug=.20, barniz=.9, barniz_rug=.06, sss=.35, sss_r=(1, .35, .2), sss_e=.08); t.pintar(t.atributo()); al = Mat('#0d2418', rug=.42, barniz=.4); al.relieve(al.ruido(22, 5), .6, .02); al.pintar(al.mezcla(al.rango(al.ruido(9, 4), .35, .65), '#08160e', '#1f4a2a'))
    pi = Mat('#15181b', rug=.32, spec=.6); pi.relieve(pi.ruido(3, 7, .7), .5, .05); pi.pintar(pi.mezcla(pi.rango(pi.ruido(4, 5), .3, .7), '#0e1012', '#24282c')); la = caja((4.6, 1.9, .12), pi, .03, 3, (1.25, .15, .06)); abollar(la, 0, 1)
    for i, (tp, x) in enumerate((('salmon', .02), ('atun', .92), ('camaron', 1.82))): grupo(nigiri(a, t, tp, i + 2), (x, .06 + .06 * i, .12), (0, 0, 62), .92)
    n = al; pe = Mat('#6fae3a', rug=.3, barniz=.6, sss=.3, sss_r=(.5, 1, .2)); sa = Mat('#ff6a2a', rug=.25, barniz=.7, sss=.3, sss_r=(1, .4, .2)); am = Mat('#ffc83a', rug=.4, sss=.3)
    for x, y, z, g, s in ((2.62, -.12, .36, (0, 0, 20), 1), (2.80, .72, .36, (0, 0, -30), 2), (2.30, -.72, .54, (74, 0, -28), 3)): grupo(maki(a, n, ((-.07, .05, .075, sa), (.075, .05, .07, pe), (0, -.08, .072, am)), s), (x, y, z), g, .98)
    wa = Mat('#9ccc4a', rug=.6, sss=.3, sss_r=(.6, 1, .3)); o = ico(.17, wa, (3.18, .10, .24), 5, (1, 1, .75)); abollar(o, .05, 9, 5, 2); ji = Mat('#ffc9b0', rug=.3, barniz=.5, sss=.6, sss_r=(1, .6, .5))
    for k in range(6): h = hoja3d(.42, ji, (3.12 + .05 * k, -.42 + .03 * k, .16 + .03 * k), (30, -20, 20 + k * 26), .8)
    ho = Mat('#3f9a38', rug=.4, sss=.2, sss_r=(.4, 1, .2)); hoja3d(.6, ho, (-.52, .74, .15), (0, -6, 30), .8); hoja3d(.55, ho, (-.40, .72, .15), (0, -10, 100), .8); pa = madera('#1a0d08', '#3a1c10', 1.4, 0, .25, .8)
    for y in (-1.02, -1.16): o = cil(.045, 4.2, pa, (-.9, y, .10), (0, 90, 4), .01, r2=.028)
    ce = Mat('#1c2226', rug=.2, barniz=.8); torno([(0, .02), (.22, .02), (.32, .10), (.36, .22), (.34, .22), (.29, .11), (.2, .06), (0, .06)], ce, 80).location = (-1.02, .78, 0); torno([(0, .15), (.325, .15)], Mat('#1a0804', rug=.03, barniz=1), 64).location = (-1.02, .78, 0)
    infinito(Mat('#0c1013', rug=.5), 5, 0, 3); mundo('#d8c8b8', '#1a1612', .24); panel((2.4, -4.6, 1.6), (1.6, 0, .3), (2.4, 1.2), 90, '#fff0e0'); panel((-2.6, 2.6, 3.4), (1, 0, .2), (3.4, 1.4), 330, '#ffe6cc'); panel((4.8, 1.0, 2.2), (1.4, 0, .2), (1.0, 2.6), 170, '#ff9a5a'); panel((-1.4, -4.2, 3.2), (1, 0, .2), (2.6, 1.4), 150, '#fff2e4'); camara((-.35, -5.6, 2.9), (.72, .02, .20), 50, fstop=4.5, foco=(1.0, -.3, .4))

# ---------------------------------------------------------------- ramen
@toma
def mikazuki():
    """Tazon de ramen con huevo, chashu, nori y narutomaki; vapor."""
    escena(1280, 640, 112, transp=False); ce = Mat('#ffffff', rug=.16, barniz=1); ce.pintar(ce.imagen(archivo('tazon')).outputs[0]); P = [(0, 0), (.55, 0), (.58, -.10), (.66, -.10), (.68, .04)] + curva2([(.68, .04), (1.10, .22), (1.45, .58), (1.62, 1.02)], 10)[1:] + [(1.64, 1.06), (1.60, 1.08), (1.56, 1.04)] + curva2([(1.56, 1.02), (1.38, .60), (1.02, .30), (0, .20)], 10); A = [torno(P, ce, 160, 40)]
    ca = Mat('#b8631c', rug=.05, barniz=1, sss=.3, sss_r=(1, .45, .12), sss_e=.15); ca.pintar(ca.rampa(ca.ruido(2.4, 5), (.3, '#a04e12'), (.55, '#c8742a'), (.75, '#e09a48'))); A.append(torno([(0, .86), (1.48, .86), (1.505, .875)], ca, 128)); gr = Mat('#f0a02a', rug=.02, barniz=1, trans=.6, ior=1.4); rg = np.random.default_rng(4)
    for i in range(70): a = rg.random() * TAU; q = 1.45 * math.sqrt(rg.random()); r = .02 + .06 * rg.random() ** 2; A.append(cil(r, .008, gr, (q * math.cos(a), q * math.sin(a), .862), b=.003, lados=24))
    fi = Mat('#f6d78a', rug=.26, barniz=.5, sss=.4, sss_r=(1, .75, .4), sss_e=.06)
    for i in range(54):
        y0 = -.95 + 1.25 * rg.random(); x0 = -.25 + rg.normal(0, .10); f, g = rg.random(2) * TAU; L = .55 + .35 * rg.random(); P = [(x0 - L + 2 * L * t, y0 + .10 * math.sin(f + t * 7) + .30 * (t - .5) * math.sin(g), .84 + .10 * math.sin(math.pi * t) * (1 + .6 * math.sin(g)) + .035 * math.sin(f + t * 11)) for t in np.linspace(0, 1, 12)]; A.append(tubo(P, .030, fi, res=4, paso=4))
    cl = Mat('#fff8ec', rug=.22, barniz=.4, sss=.5, sss_r=(1, .9, .8), sss_e=.06); ye = Mat('#ff9a14', rug=.12, barniz=.9, sss=.5, sss_r=(1, .5, .1), sss_e=.10); ye.pintar(ye.rampa(ye.ruido(3, 3), (.3, '#ff7a0a'), (.7, '#ffb42a')))
    for x, y, g, b in ((-.72, .58, 24, 12), (-.18, .84, -10, 18)): o = [esfera(.33, cl, (0, 0, 0), (1.24, .98, .72)), ]; deformar(o[0], lambda a: np.stack([a[:, 0], a[:, 1], np.minimum(a[:, 2], .10)], 1)); o.append(esfera(.185, ye, (.0, 0, .085), (1.1, 1, .28))); A.append(grupo(o, (x, y, .92), (-b, 6, g)))
    ch = Mat('#ffffff', rug=.30, barniz=.5, sss=.2, sss_r=(1, .4, .3), sss_e=.06); i = ch.imagen(archivo('chashu')); ch.pintar(i.outputs[0]); bo = Mat('#6a2c12', rug=.35, barniz=.5)
    for k, (x, y, z, g) in enumerate(((.62, .52, .97, 20), (.88, .16, 1.0, -30), (.48, .12, 1.03, 70))): o = disco_uv(.42, ch, .035); t = torno([(0, -.035), (.42, -.035), (.435, 0), (.42, .035)], bo, 64, 60); A.append(grupo([o, t], (x, y, z), (-16 + 5 * k, 10 - 6 * k, g), (1.12, .92, 1)))
    na = Mat('#ffffff', rug=.4, sss=.4); i = na.imagen(archivo('narutomaki')); na.pintar(i.outputs[0]); bl = Mat('#fff6f0', rug=.4, sss=.4)
    for x, y, g in ((.28, -.62, 10), (.70, -.44, 40)): o = disco_uv(.21, na, .03); t = torno([(0, -.03), (.205, -.03), (.21, .03)], bl, 88, 60, radio=lambda a, r, z: r * (1 + .035 * math.cos(a * 11))); A.append(grupo([o, t], (x, y, 1.0), (14, -6, g)))
    al = Mat('#10261a', rug=.45, barniz=.3); al.relieve(al.ruido(18, 5), .7, .03)
    for k in range(3): o = caja((.62, .018, .95), al, 0, pos=(1.05 + .07 * k, .72 - .22 * k, 1.28), giro=(-14, 8 + 7 * k, -38 - 6 * k), cortes=8); abollar(o, .05, 2.2, 2, k); A.append(o)
    ve = Mat('#5fae2a', rug=.35, barniz=.4, sss=.3, sss_r=(.5, 1, .2)); ve2 = Mat('#dff0c0', rug=.35, barniz=.4, sss=.4)
    for i in range(70): a = rg.random() * TAU; q = .36 * math.sqrt(rg.random()); r = .045 + .03 * rg.random(); o = torno([(r, -.02), (r, .025), (r * .66, .025), (r * .66, -.02), (r, -.02)], ve if i % 3 else ve2, 20, 40); o.location = (.02 + q * math.cos(a), -.10 + q * math.sin(a) * .8, 1.0 + .10 * (1 - q / .36) + .02 * rg.random()); o.rotation_euler = tuple(rg.random(3) * 1.2 + (0, 0, i)); A.append(o)
    ch2 = Mat('#e2261a', rug=.3, barniz=.5); [A.append(tubo([(.02 + .05 * k, -.12, 1.12 + .01 * k), (.06 + .05 * k, -.02 + .03 * k, 1.16), (.10 + .04 * k, .08, 1.12)], .012, ch2)) for k in range(6)]; grupo(A, (1.02, .1, .10), (0, 0, 6)); pa = madera('#3a1408', '#7a2c14', 1.4, 0, .25, .8)
    for k, dy in ((0, 0), (1, .13)): o = cil(.050, 3.9, pa, (-.62 + .02 * k, -1.62 + dy, 1.19), (0, 88.0, 32), .012, r2=.028)
    infinito(madera('#2a0f08', '#5a2412', .5), 4.5, 0, 3); mundo('#ffb48a', '#1a0604', .22); panel((-2.6, 2.8, 3.6), (1, 0, .8), (3.2, 1.6), 330, '#ffe0b4'); panel((4.8, .6, 2.6), (1.2, 0, .8), (1.0, 2.8), 190, '#ff7a3a'); panel((-1.2, -4.4, 3.4), (1, 0, .8), (2.6, 1.4), 90, '#ffe8d0'); foco((-2.2, 4.0, 1.6), (-2.6, 7.5, 1.6), 900, '#ff4a1a', 80, 1); vapor((.8, .5, 1.15), 2.2, 1.0, 6, .34, 4); camara((-.55, -6.6, 3.5), (.52, .08, .84), 50, fstop=5, foco=(.9, -.4, 1.0))

# ---------------------------------------------------------------- mochi
@toma
def mochi():
    """Daifuku con frutilla, uno abierto."""
    escena(880, 880, 96, transp=False); B = Mat('#fff4f2', rug=.75, sss=.8, sss_r=(1, .75, .7), sss_e=.14); R = Mat('#ffb8c8', rug=.75, sss=.8, sss_r=(1, .5, .55), sss_e=.14); V = Mat('#cfe0a0', rug=.75, sss=.8, sss_r=(.7, 1, .4), sss_e=.14); [m.relieve(m.ruido(34, 4), .25, .012) for m in (B, R, V)]
    def bola(m, pos, r=.62, s=1, corte=False):
        o = torno(curva2([(0, 0), (.62, .0), (.98, .22), (1.02, .56), (.78, .98), (.36, 1.16), (0, 1.18)], 10), m, 112, 180); a = puntos(o); mover(o, a * r); abollar(o, .05, 1.6, 3, s); o.location = pos; return o
    bola(R, (-.98, .72, .30), .70, 1); bola(V, (.96, .78, .30), .70, 2); bola(B, (.0, 1.02, .30), .72, 3); bola(V, (-1.36, -.34, .30), .62, 4)
    # mitad cortada: masa, pasta de poroto y frutilla
    P = curva2([(0, 0), (.62, .0), (.98, .22), (1.02, .56), (.78, .98), (.36, 1.16), (0, 1.18)], 10); o = torno([(r * .80, z * .80) for r, z in P], B, 72, 180, (0, math.pi)); C = [(r * .80, z * .80) for r, z in P]; ca = [(-r, z) for r, z in C[::-1]] + C[1:]; cara = lambda e, m, y, cy=.46, cor=None: malla('cara', [(x * e, y, cy + (z - cy) * e) for x, z in ca], [tuple(range(len(ca)))], m, ang=10)
    g = [o, cara(1.0, B, 0.0), cara(.86, Mat('#5a1f1c', rug=.6, sss=.15), -.006)]; g[2].data.materials[0]; fr = Mat('#ffffff', rug=.25, barniz=.6, sss=.4, sss_r=(1, .3, .25)); i = fr.imagen(archivo('frutilla_corte')); fr.pintar(i.outputs[0]); fr.pon('Alpha', i.outputs[1]); g.append(malla('fr', [(-.58, -.014, -.05), (.58, -.014, -.05), (.58, -.014, 1.0), (-.58, -.014, 1.0)], [(0, 1, 2, 3)], fr, [(0, 0), (1, 0), (1, 1), (0, 1)])); pa = Mat('#5a1f1c', rug=.6); pa.relieve(pa.ruido(18, 5), .5, .03); grupo(g, (-.10, -.62, .30), (-9, 0, 12), 1.06); f = m_frutilla(); fresa(.30, f, (1.12, -.62, .58), (6, -8, 40)); fresa(.25, f, (1.52, -.20, .54), (30, 50, 0))
    me = madera('#b07a44', '#dcae74', .8, 0); caja((4.4, 2.9, .16), me, .03, 3, (0, .15, .20)); [caja((.24, 2.7, .14), me, .02, 2, (x, .15, .06)) for x in (-1.6, 1.6)]; ho = Mat('#e8708a', rug=.6, sss=.4)
    for x, y, z, g_, r in ((-1.72, -.98, .32, 0, .20), (-1.40, -1.20, .30, 30, .15), (1.75, 1.25, .32, 10, .18)):
        for k in range(5): hoja3d(r * 1.2, Mat('#ffc0d0', rug=.7, sss=.6, sss_r=(1, .6, .7)) if k == 0 else bpy.data.materials[-1], (x, y, z), (0, -14, g_ + k * 72), .9)
    infinito(Mat('#ffc9d4', rug=.95), 4, 0, 2.5); mundo('#fff4f4', '#ffb8c6', .62); panel((-3.2, -2.4, 4.0), (0, 0, .4), (2, 2.4), 185, '#fff8f2'); panel((3.6, -.6, 2.4), (0, 0, .4), (.9, 3), 75, '#ffdfe8'); panel((0, 4, 3.6), (0, 0, .4), (4, 1.6), 150, '#ffffff'); panel((-.6, -4.6, 2.2), (0, 0, .6), (2.4, 1.6), 70, '#fff4ee'); camara((0, -8.0, 4.2), (.02, .22, .70), 82, fstop=6, foco=(0, -.7, .8))

# ---------------------------------------------------------------- flan
@toma
def purin():
    """Flan con caramelo que tiembla en el plato."""
    escena(880, 880, 100); cu = Mat('#ffb63a', rug=.22, barniz=.6, barniz_rug=.1, sss=.7, sss_r=(1, .5, .15), sss_e=.16); ca = Mat('#5a1e06', rug=.05, barniz=1, sss=.35, sss_r=(1, .3, .05), sss_e=.10, trans=.25, ior=1.4); P = [(0, 0), (.95, 0)] + curva2([(.95, 0), (1.06, .05), (1.06, .16)], 5)[1:] + [(.98, .5), (.90, .85)] + curva2([(.90, .85), (.84, 1.10), (.70, 1.20)], 6)[1:] + [(0, 1.22)]; f = torno(P, cu, 144, 60)
    V, F = [], []; na, nz = 220, 60; rg = np.random.default_rng(5); n = 13; L = [.12 + .62 * rg.random() ** 1.5 for _ in range(n)]
    def radio(z): return np.interp(z, [p[1] for p in P[1:]], [p[0] for p in P[1:]])
    for j in range(nz + 1):
        for i in range(na):
            a = TAU * i / na; u = a / TAU * n; k = int(u) % n; w = ((1 - math.cos((u - int(u)) * TAU)) / 2) ** 1.3; le = .06 + L[k] * w; t = j / nz
            if t < .5: q = t / .5; r = .72 * q; z = 1.245 + .012 * math.sin(a * 3)
            else: q = (t - .5) / .5; s = q * (.24 + le); r = .72 + min(s, .14) * 1.02 if s < .14 else float(radio(1.20 - (s - .10))) + .028 + .022 * (q ** 8); z = 1.245 - .055 * min(s / .14, 1) ** 2 if s < .14 else 1.19 - (s - .14)
            if j == nz: r -= .035
            V.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(nz):
        for i in range(na): F.append((j * na + i, (j + 1) * na + i, (j + 1) * na + (i + 1) % na, j * na + (i + 1) % na))
    c = malla('caramelo', V, F, ca, ang=180); mod(c, 'SMOOTH', factor=.5, iterations=4); cr = Mat('#fffaf0', rug=.45, sss=.7, sss_r=(1, .9, .8), sss_e=.10); C = []
    for k, (z, r) in enumerate(((0, .36), (.13, .29), (.25, .20), (.35, .11))): C.append(torno([(max(r + .10 * math.cos(b), 0), .085 * math.sin(b)) for b in np.linspace(-math.pi, math.pi, 20)], cr, 120, 180, radio=lambda a, q, zz, k=k: q * (1 + .10 * math.cos(a * 7 + k * .7)))); C[-1].location = (0, 0, 1.32 + z)
    C.append(cil(.2, .3, cr, (0, 0, 1.26))); ce = Mat('#d3122a', rug=.10, barniz=1, sss=.25, sss_r=(1, .1, .1)); C.append(esfera(.20, ce, (0, -.02, 1.86), (1, 1, .95))); C.append(tubo([(0, -.02, 2.02), (.05, -.02, 2.26), (.22, 0, 2.46)], .013, Mat('#5a7a1a', rug=.5))); g = grupo([f, c] + C, (0, 0, .12), (0, 0, 0))
    for o in [f, c]: deformar(o, lambda a: np.stack([a[:, 0] + .11 * (a[:, 2] / 1.2) ** 1.5, a[:, 1], a[:, 2]], 1))
    for o in C: o.location[0] += .125
    pl = Mat('#ffffff', rug=.14, barniz=1); pl2 = Mat('#4fb8e0', rug=.2, barniz=1); torno([(0, 0), (.8, 0), (.9, .05), (1.5, .13), (1.72, .24), (1.74, .27), (1.70, .27), (1.45, .19), (.95, .11), (0, .10)], pl, 144, 50); torno([(1.64, .252), (1.70, .278), (1.735, .27)], pl2, 144, 180); ch = torno([(0, .10), (1.18, .125), (1.26, .15), (1.24, .165), (1.1, .165), (0, .16)], ca, 144, 60, radio=lambda a, r, z: r * (1 + .045 * math.sin(a * 5) + .03 * math.sin(a * 9 + 1)) if r > .5 else r)
    grupo(todos(), (0, 0, -1.12), (0, 0, 0), 1.0); mundo('#fffbe6', '#ffc62a', .62); panel((-3.2, -3.4, 3.0), (0, 0, 0), (1.8, 2.8), 190, '#fffaf0'); panel((3.6, -1.6, .8), (0, 0, 0), (.8, 3.4), 110, '#fff0c0'); panel((.4, 3.4, 2.8), (0, 0, .2), (4, 2.4), 300, '#fff4c8'); camara((0, -9.2, 1.9), (0, 0, -.12), 88)

# ---------------------------------------------------------------- bollos al vapor
def bollo(r, m, pos, semilla=1, n=18):
    """Bollo relleno con los pliegues girados hacia la punta."""
    P = curva2([(0, .02), (.60, .0), (.98, .20), (1.04, .50), (.84, .84), (.50, 1.03), (.22, 1.10), (.12, 1.17), (0, 1.10)], 12); V, F = [], []; na = 252; q = len(P)
    for j, (a_, z) in enumerate(P):
        for i in range(na): t = float(suave(.30, 1.05, np.array(z))) * (z > .1); a = TAU * i / na; g = a + .95 * t ** 1.5; s = abs(math.sin(a * n / 2)) ** .55; k = 1 - .17 * t * (1 - s) * min(1, a_ / .15); V.append((r * a_ * k * math.cos(g), r * a_ * k * math.sin(g), r * (z - .030 * t * (1 - s))))
    for j in range(q - 1):
        for i in range(na): F.append((j * na + i, j * na + (i + 1) % na, (j + 1) * na + (i + 1) % na, (j + 1) * na + i))
    o = malla('bollo', V, F, m, ang=180); abollar(o, .04 * r, 1.4 / r, 3, semilla); o.location = pos; return o
def vaporera(R, h, z, cuerpo, liston):
    A = [torno([(R - .10, 0), (R, 0), (R, h), (R - .10, h), (R - .10, 0)], cuerpo, 160, 30), torno([(R, h * .62), (R + .045, h * .64), (R + .045, h * .94), (R, h * .96)], liston, 160, 40), torno([(R, h * .06), (R + .045, h * .08), (R + .045, h * .30), (R, h * .32)], liston, 160, 40)]
    for k in range(-7, 8): x = k * R / 7.6; w = math.sqrt(max(R * R * .96 - x * x, 0)); A.append(caja((R / 9.5, 2 * w, .03), liston, .006, 1, (x, 0, h * .30)))
    return grupo(A, (0, 0, z))
@toma
def baozi():
    """Vaporera de bambu con bollos y vapor."""
    escena(880, 880, 104); ma = Mat('#fffaf0', rug=.42, barniz=.12, barniz_rug=.3, sss=.8, sss_r=(1, .88, .72), sss_e=.12); c = madera('#c8924e', '#ecc588', .7, 2, .45, .2); l = madera('#b57a3a', '#dcae6c', .8, 0, .45, .2); vaporera(1.62, .66, -1.52, c, l); vaporera(1.62, .66, -.84, c, l); pa = Mat('#fff6e2', rug=.8, sss=.3); cil(1.46, .012, pa, (0, 0, -.60))
    for i, (x, y, g) in enumerate(((-.70, -.50, 0), (.72, -.46, 40), (.02, .72, 80))): bollo(.70, ma, (x, y, -.60), i + 1).rotation_euler = rad(0, 0, g)
    b = bollo(.72, ma, (.06, -.12, .66), 6); b.rotation_euler = rad(6, -8, 30); pz = Mat('#2a1208', rug=.25, barniz=.8)
    for y0, y1, dz in ((-.62, -.98, -.02), (.52, .10, .10)): p0, p1 = Vector((-.12, y0, .98 + dz)), Vector((3.2, y1, 2.30 + dz)); o = cil(.030, (p1 - p0).length, pz, tuple(p0), (0, 0, 0), .008, r2=.055); o.rotation_euler = (p1 - p0).to_track_quat('Z', 'Y').to_euler()
    grupo(todos(), (0, 0, -.12), (0, 0, 0), .90); vapor((0, .4, .1), 2.6, 1.5, 7, .30, 5); mundo('#fff0dc', '#e03a1e', .55); panel((-3.2, -3.4, 3.2), (0, 0, 0), (1.8, 2.8), 195, '#fff6ea'); panel((3.6, -1.6, .8), (0, 0, 0), (.8, 3.4), 110, '#ffd9b0'); panel((.4, 3.6, 3.0), (0, 0, .2), (4, 2.4), 280, '#fff0d8'); camara((0, -9.2, 3.1), (0, 0, -.10), 82)

# ---------------------------------------------------------------- pollo frito
def pata(m, m_h, pos, giro, e=1.0, semilla=1):
    """Pata de pollo rebozada."""
    P = curva2([(0, -.98), (.42, -.88), (.68, -.48), (.66, .0), (.42, .46), (.24, .82), (.185, 1.05), (0, 1.10)], 12); o = torno(P, m, 220, 180); sub(o, 1); o = en_malla(o); abollar(o, .10, 2.4, 3, semilla); a = puntos(o); d = ruido3(a, 4.6, 4, semilla + 2); d2 = ruido3(a, 11, 3, semilla + 5); r = np.linalg.norm(a[:, :2], axis=1, keepdims=True); n = np.concatenate([a[:, :2] / np.maximum(r, .05), np.clip(a[:, 2:3] - .3, -.4, .4) * .8], 1); rs = np.clip(1 - np.abs(d) * 3.4, 0, 1) ** 1.6; q = (rs * .085 + np.maximum(d2, -.1) * .055 + np.abs(ruido3(a, 1.9, 3, semilla + 9)) * .16)[:, None]; mover(o, a + n * q); t = np.clip(.25 + rs * .62 + .5 * d2, 0, 1); C = entre('#a4500f', '#f4a93a', t); C = C + (ln('#ffd98a') - C) * (np.clip(d2 * 1.3 - .1, 0, 1) * .55)[:, None]; C = C + (ln('#6e2c08') - C) * (np.clip(-d2 * 1.4 - .05, 0, 1) * .65)[:, None]; colorear(o, C); liso(o, 180)
    h = [cil(.105, .62, m_h, (0, 0, 1.0)), esfera(.155, m_h, (-.085, 0, 1.64), (1, .92, .95)), esfera(.145, m_h, (.10, 0, 1.62), (1, .92, .95))]; return grupo([o] + h, pos, giro, e)
def m_rebozado(): m = Mat('#ffffff', rug=.38, barniz=.45, barniz_rug=.25, sss=.18, sss_r=(1, .45, .15), sss_e=.06); m.pintar(m.atributo()); m.relieve(m.ruido(26, 5, .7), .7, .035); return m
@toma
def basak():
    """Patas de pollo crocantes que saltan con migas."""
    escena(880, 880, 104); m = m_rebozado(); h = Mat('#fff3e0', rug=.38, barniz=.3, sss=.4, sss_r=(1, .85, .7), sss_e=.05); pata(m, h, (-.10, -.3, -.12), (0, 38, 20), 1.22, 1); pata(m, h, (-1.45, .9, .98), (20, -46, 40), .66, 4); pata(m, h, (1.52, 1.0, -1.18), (-10, 118, 10), .70, 7); rg = np.random.default_rng(3)
    for i in range(70):
        a = rg.random() * TAU; q = .9 + 1.4 * rg.random(); r = .02 + .085 * rg.random() ** 2; o = ico(r, m, (q * math.cos(a), -.2 + .8 * rg.random(), q * math.sin(a)), 3, (1, .7, .8), tuple(rg.random(3) * 360)); p = puntos(o); abollar(o, r * .8, 1.6 / r, 3, i); colorear(o, entre('#b85c12', '#ffc85a', np.clip(ruido3(p, 1.5 / r, 2, i) + .5, 0, 1)))
    ve = Mat('#3f9a2a', rug=.4, sss=.2, sss_r=(.4, 1, .2)); [hoja3d(.34, ve, (x, -.3, z), (rg.random() * 90, rg.random() * 90, rg.random() * 360), .55) for x, z in ((1.35, .62), (-1.38, -.72), (.72, 1.55), (-.55, -1.62))]; se = Mat('#fff0cc', rug=.4, sss=.3); [esfera(1, se, (1.5 * math.cos(a), -.5, 1.5 * math.sin(a)), (.05, .03, .02), tuple(rg.random(3) * 180), 14) for a in rg.random(16) * TAU]
    mundo('#fff2d0', '#ffb400', .55); panel((-3.2, -3.4, 3.0), (0, 0, 0), (1.8, 2.8), 210, '#fff6e6'); panel((3.6, -1.6, .6), (0, 0, 0), (.8, 3.4), 135, '#ffe2a8'); panel((.4, 3.4, 3.2), (0, 0, .2), (4, 2.4), 320, '#fff2c8'); camara((0, -9.2, .2), (0, 0, .02), 88)

# ---------------------------------------------------------------- medialuna
@toma
def palomette():
    """Medialuna de hojaldre con cafe."""
    escena(880, 880, 104, transp=False); m = Mat('#ffffff', rug=.30, barniz=.55, barniz_rug=.14, sss=.2, sss_r=(1, .5, .2), sss_e=.06); m.pintar(m.atributo()); m.relieve(m.ruido(16, 5, estira=(1, 1, 1)), .22, .03); V, F, C = [], [], []; n, k = 620, 120; G = 8.2; sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(min(1, max(0, (x - a) / (b - a))))
    for i in range(n + 1):
        t = i / n; a = math.radians(202 + (-22 - 202) * t); u = abs(t - .5) * 2; rr = .50 * (1 - u ** 1.7) ** .72 + .035; cx, cy = 1.02 * math.cos(a), 1.02 * math.sin(a) * .92
        for j in range(k):
            b = TAU * j / k; dd = max(0, u / 2 * G + .30 * math.cos(b) * min(1, u * 5)); L = int(dd + .5); e = dd + .5 - L; g = (e ** 1.4 if L else 1) * (1 - sm(.90, 1.0, e)); cap = rr * (.96 + .19 * g * (1 - u * .35)); x = cx + cap * math.cos(b) * math.cos(a); y = cy + cap * math.cos(b) * math.sin(a) * .92; z = max(cap * .92 * math.sin(b), -.36 * (rr / .53)); V.append((x, y, z + .36 * (rr / .53)))
            es = noise.noise(Vector((t * 34, math.sin(b) * 1.5, math.cos(b) * 1.5 + 5))); q = min(1, max(0, .16 + .50 * max(math.sin(b), 0) + .46 * g ** 2 - .42 * (1 - sm(.0, .20, e)) * (L > 0) + .30 * es)); C.append(entre('#f8cf82', '#a8500f', np.array(q)).reshape(3) * (1 - .30 * float(suave(.80, 1.0, np.array(q)))))
    for i in range(n):
        for j in range(k): F.append((i * k + j, i * k + (j + 1) % k, (i + 1) * k + (j + 1) % k, (i + 1) * k + j))
    o = malla('medialuna', V, F, m, ang=70); colorear(o, np.array(C)); abollar(o, .035, 3, 3, 2); grupo([o], (-.05, -.62, .165), (14, 0, 12), 1.22); pl = Mat('#fffdf6', rug=.15, barniz=1); az = Mat('#c8963e', rug=.2, metal=1); pla = torno([(0, 0), (1.0, 0), (1.1, .04), (1.72, .13), (1.94, .22), (1.96, .25), (1.92, .25), (1.68, .17), (1.05, .09), (0, .08)], pl, 144, 50); pla.location = (-.02, -.38, 0); fi = torno([(1.90, .245), (1.94, .256), (1.962, .246)], az, 144, 180); fi.location = (-.02, -.38, 0)
    T = [torno([(0, 0), (.30, 0), (.34, .03), (.52, .30), (.62, .62), (.635, .64), (.60, .64), (.48, .30), (.30, .08), (0, .06)], pl, 112, 40), tubo([(.60, 0, .52), (.86, 0, .54), (.88, 0, .30), (.56, 0, .22)], .05, pl), torno([(0, .56), (.575, .56), (.585, .575)], Mat('#7a4420', rug=.2, barniz=.8, sss=.3), 96), torno([(0, 0), (.6, .02), (.98, .12), (1.0, .14), (.96, .14), (.58, .06), (0, .05)], pl, 112, 50)]; [setattr(q, 'location', (0, 0, .06)) for q in T[:3]]; grupo(T, (1.32, 1.42, 0), (0, 0, -30), .92); migas_ = Mat('#d08a3a', rug=.6); rg = np.random.default_rng(3); [ico(.012 + .025 * rg.random(), migas_, (-.9 + 1.9 * rg.random(), -1.75 + .5 * rg.random(), .16), 1, (1.6, 1, .4), tuple(rg.random(3) * 90)) for _ in range(26)]
    infinito(Mat('#f2c98a', rug=.9), 5, -.01, 3); mundo('#fff2dc', '#d8a05a', .42); sol((52, 6, -48), 3.4, '#ffe6bd', 3); panel((3.6, 2.6, 3.6), (0, 0, .4), (2, 2), 120, '#fff0d8'); vapor((1.32, 1.42, .75), 1.5, .6, 4, .22, 2); camara((0, -6.4, 5.2), (.06, .02, .22), 62, fstop=5, foco=(0, -.9, .7))

# ---------------------------------------------------------------- pochoclo
def pochoclo(m, semilla):
    """Un grano reventado: racimo de globitos fundidos."""
    rg = np.random.default_rng(semilla); P = [(0, 0, 0, .42)]
    for i in range(6): d = Vector(rg.normal(0, 1, 3)).normalized(); P.append((*(d * (.36 + .16 * rg.random())), .22 + .16 * rg.random()))
    for i in range(6): d = Vector(rg.normal(0, 1, 3)).normalized(); P.append((*(d * (.58 + .12 * rg.random())), .10 + .10 * rg.random()))
    o = remallar([ico(r, m, (x, y, z), 3) for x, y, z, r in P], .055, 3, .5); o = en_malla(o); abollar(o, .07, 3.5, 3, semilla); a = puntos(o); d = np.linalg.norm(a, axis=1); colorear(o, entre('#e8982a', '#fffaea', suave(.24, .52, d + .10 * ruido3(a, 3, 2, semilla)))); return o
@toma
def astrello():
    """Balde de pochoclo que explota."""
    escena(1280, 640, 100); m = Mat('#ffffff', rug=.55, sss=.55, sss_r=(1, .85, .6), sss_e=.06); m.pintar(m.atributo()); B = [pochoclo(m, i + 1) for i in range(9)]; [setattr(b, 'location', (0, 0, -999)) for b in B]; ba = Mat('#ffffff', rug=.35, barniz=.4); ba.pintar(ba.imagen(archivo('balde_astrello')).outputs[0]); bl = Mat('#fff3dc', rug=.4); A = [torno([(.66, 0), (.70, .04), (.98, 1.72)], ba, 128, 60), torno([(.975, 1.70), (1.0, 1.72), (1.0, 1.75), (.965, 1.75), (.93, 1.70), (.64, .05), (0, .05)], bl, 128, 40)]; rg = np.random.default_rng(6)
    for i in range(150): a = rg.random() * TAU; q = .92 * math.sqrt(rg.random()); z = 1.66 + .52 * (1 - (q / .95) ** 2) * rg.random() ** .4; A.append(copia(B[i % 9], (q * math.cos(a), q * math.sin(a), z), tuple(rg.random(3) * 360), .17 + .05 * rg.random()))
    g = grupo(A, (1.22, 0, -1.50), (0, 14, 0), .88)
    for i in range(64): t = rg.random(); a = math.radians(90 + (rg.random() - .5) * 150); q = .7 + 2.3 * t; e = .17 + .07 * rg.random(); copia(B[i % 9], (1.62 + q * math.cos(a) * 1.15, -.9 + 1.5 * rg.random(), .02 + q * math.sin(a) * .78), tuple(rg.random(3) * 360), e)
    for x, y, z, e in ((-.55, -2.2, .62, .34), (2.95, -2.0, .98, .36), (-1.45, -1.4, -.35, .26), (3.0, -1.8, -.6, .28), (.12, -1.9, 1.15, .30)): copia(B[int(e * 100) % 9], (x, y, z), (40, 60, 20), e)
    mundo('#fff0d8', '#b0101e', .5); panel((-2.6, -3.6, 3.2), (.9, 0, 0), (1.8, 2.8), 195, '#fff4e0'); panel((4.6, -1.8, .6), (1.2, 0, 0), (.9, 3.6), 130, '#ffd890'); panel((1.4, 3.4, 3.2), (1.2, 0, .2), (5, 2), 300, '#ffe6b0'); camara((0, -9.6, .4), (0, 0, .02), 62)

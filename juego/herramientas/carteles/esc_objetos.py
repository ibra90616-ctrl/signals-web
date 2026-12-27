"""Escenas de objetos: perfume, reloj, telefono, zapatilla, champu, auriculares."""
from estudio import *
from estudio import _obj
from etiquetas import archivo
from tomas import toma

@toma
def velourne():
    """Frasco de perfume sobre seda violeta, de noche."""
    escena(640, 1280, 110, transp=False, rebotes=14); g = vidrio('#f4ecff', ior=1.46); A = [caja((1.30, .66, 1.72), g, .13, 6, (0, 0, .86))]; li = vidrio('#a85cff', ior=1.36, emi='#7a1cff', k=.10); A.append(caja((1.02, .40, 1.18), li, .09, 5, (0, 0, .80))); au = oro(.16); A.append(torno([(0, 1.70), (.25, 1.70), (.25, 1.74), (.20, 1.78), (.20, 1.90), (.23, 1.92), (0, 1.92)], au, 96, 30))
    au2 = Mat('#ffd98a', rug=.3, metal=.6, emi='#ffc46a', k=.35); ne = Mat('#0d0714', rug=.10, barniz=1); A.append(torno([(0, 1.92), (.36, 1.92), (.38, 1.94), (.38, 2.64), (.35, 2.69), (0, 2.69)], ne, 192, 30, radio=lambda a, r, z: r * (1 - .035 * abs(math.sin(a * 16)) ** .5 * (1.95 < z < 2.63)) if r > .3 else r)); A.append(torno([(.385, 1.93), (.40, 1.95), (.40, 2.01), (.385, 2.03)], au, 96)); lu = [(.16 * math.cos(a), .16 * math.sin(a)) for a in np.linspace(math.radians(50), math.radians(310), 40)]; lu += [(.075 + .118 * math.cos(a), .125 * math.sin(a)) for a in np.linspace(math.radians(290), math.radians(70), 40)]; A.append(lamina([lu], .012, au, .004, pos=(-.02, -.336, 1.22), giro=(90, 0, 0)))
    A.append(texto3d('VELOURNE', 'play7', .178, .012, .003, au2, (0, -.336, .80), sep=1.12)); A.append(texto3d('EAU DE PARFUM', 'mont7', .062, .008, .002, au2, (0, -.336, .60), sep=1.3)); A.append(tubo([(0, 0, 1.7), (0, 0, .25)], .022, vidrio('#ffffff', ior=1.2), suave=False)); grupo(A, (0, 0, 0), (0, 0, -20)); se = Mat('#4a1690', rug=.34, pelusa=.7, pelusa_c='#b98aff', anis=.5, spec=.8); seda(se, 11, -.02, .55, 4, (0, 0, 1.0), 260, 28, .9); fo = infinito(Mat('#1a0836', rug=.8), 5.0, -.6, 3); mundo('#5a2ab0', '#0a0316', .30)
    panel((-3.0, -1.6, 2.6), (0, 0, .9), (.8, 3.6), 180, '#e6d4ff'); panel((3.0, .2, 1.8), (0, 0, 1), (.7, 3.6), 210, '#ff9ad0'); panel((.2, 3.0, 2.0), (0, 0, 1.0), (2.2, 2.6), 170, '#8a4aff'); panel((0, -4, 4.4), (0, 0, .6), (2.2, .8), 60, '#ffe9d0'); foco((0, 4.6, 5.5), (0, 7, 3.0), 900, '#a05cff', 70, 1); camara((0, -9.6, 1.72), (0, 0, 1.42), 72, fstop=5, foco=(0, -.4, 1))

# ---------------------------------------------------------------- reloj
def aguja(l, w, m, z, giro, cola=.18, m2=None):
    """Aguja en punta; giro en grados desde las 12 (horario)."""
    A = [lamina([[(-w * .35, -cola), (w * .35, -cola), (w / 2, 0), (w * .5, l * .82), (0, l), (-w * .5, l * .82), (-w / 2, 0)]], .022, m, .007, 2)]
    if m2: A.append(lamina([[(-w * .22, l * .25), (w * .22, l * .25), (w * .22, l * .80), (-w * .22, l * .80)]], .006, m2, 0, pos=(0, 0, .013)))
    return grupo(A, (0, 0, z), (0, 0, -giro))
def cronografo(oro_=None, correa=None, bisel_=None, esfera_='esfera_orbitaire'):
    """Reloj de pulsera mirando a +Z, con las 12 en +Y."""
    au = oro_ or Mat('#e8b766', rug=.17, metal=1); au2 = Mat('#e8b766', rug=.34, metal=1, anis=.6); d = Mat('#ffffff', rug=.28, metal=.35, barniz=.3); i = d.imagen(archivo(esfera_)); d.pintar(i.outputs[0]); A = [disco_uv(1.0, d, 0)]; bi = bisel_ or Mat('#ffffff', rug=.12, barniz=1); (None if bisel_ else bi.pintar(bi.imagen(archivo('bisel_orbitaire')).outputs[0]))
    A.append(disco_uv(1.235, bi, .135, 1.035)); A.append(torno([(1.0, -.01), (1.0, .06), (1.03, .13), (1.04, .14)], Mat('#0b0d12', rug=.3), 128, 180)); A.append(torno([(1.225, .11), (1.235, .15), (1.27, .15), (1.29, .12), (1.29, .06), (1.265, .035), (1.265, .02), (1.33, .0), (1.36, -.05), (1.36, -.22), (1.30, -.32), (.9, -.38), (0, -.38)], au, 160, 30)); A.append(torno([(1.36, -.03), (1.363, -.05), (1.363, -.21), (1.36, -.23)], au2, 160))
    for h in range(12):
        if h in (3, 6, 9): continue
        a = math.radians(90 - h * 30)
        for dx in ((-.045, .045) if h == 0 else (0,)): A.append(caja((.17, .052, .035), au, .010, 2, (.835 * math.cos(a) + dx * math.sin(a), .835 * math.sin(a) - dx * math.cos(a), .018), (0, 0, 90 - h * 30)))
    lu = Mat('#f4f6ea', rug=.5, emi='#eaffea', k=.15); ro = Mat('#ff4a1c', rug=.3, barniz=.4); A += [aguja(.50, .085, au, .075, 305, .10, lu), aguja(.80, .070, au, .105, 50, .12, lu), aguja(.90, .020, ro, .13, 205, .26)]; A.append(cil(.055, .06, au, (0, 0, .085), b=.012)); A.append(cil(.030, .02, au, (0, 0, .145), b=.006))
    for x, y, g in ((.46, 0, 40), (-.46, 0, 250), (0, -.46, 130)): A.append(aguja(.17, .020, lu, .03, g, .05)); A[-1].location = (x, y, .03); A.append(cil(.022, .02, au, (x, y, .025), b=.005)); A.append(toro(.265, .008, au, (x, y, .006), seg=64, lados=10))
    A.append(torno([(0, 0), (.075, 0), (.105, .02), (.11, .04), (.11, .17), (.095, .19), (0, .19)], au, 120, 30, radio=lambda a, r, z: r * (1 + .05 * math.cos(a * 22)) if r > .1 else r)); A[-1].location = (1.37, 0, -.13); A[-1].rotation_euler = rad(0, 90, 0)
    for g in (27, -27): a = math.radians(g); A.append(cil(.085, .15, au, (1.35 * math.cos(a), 1.35 * math.sin(a), -.13), (0, 90, g), .015)); A.append(cil(.05, .06, au2, (1.29 * math.cos(a), 1.29 * math.sin(a), -.13), (0, 90, g)))
    co = correa or cuero('#17171c', '#0a0a0e'); pu = Mat('#d8a24e', rug=.6)
    for sy in (1, -1):
        for sx in (1, -1): R = []; [R.append([(sx * (x + dx), sy * y, z + dz) for dx, dz in ((-.10, .07), (.10, .07), (.115, .0), (.10, -.09), (-.10, -.09), (-.115, .0))]) for x, y, z in ((.62, 1.02, -.10), (.63, 1.22, -.10), (.63, 1.40, -.15), (.625, 1.56, -.26), (.62, 1.63, -.36))]; o = loft(R, au, ang=30); bisel(o, .018, 2, 30); A.append(o)
        R = []; st = []
        for k in range(46): t = k / 45; an = min(t * 2.4, 1) * 1.05 * t ** .5; y = 1.34 + 3.6 * t * math.cos(an * .72); z = -.20 - 2.6 * t ** 1.8; w = .50 - .05 * min(1, t * 2); R.append([(x, sy * (y + dz * .25), z + dz) for x, dz in [(w * u, .075 * (1 - abs(u) ** 6) + .035) for u in np.linspace(-1, 1, 15)] + [(w * u, -.06) for u in np.linspace(1, -1, 7)]]); st.append((w, y, z))
        A.append(loft(R, co, ang=50))
        for k in range(2, 44):
            for sx in (1, -1): w, y, z = st[k]; w2, y2, z2 = st[k + 1]; q = .62; A.append(tubo([(sx * (w - .06), sy * y, z + .085), (sx * (w2 - .06), sy * (y + (y2 - y) * q), z + (z2 - z) * q + .085)], .011, pu, suave=False, res=3))
    return A
def cuero(c, c2, esc=1.0): m = Mat(c, rug=.42, barniz=.12, barniz_rug=.3); m.pintar(m.mezcla(m.rango(m.ruido(2.4 * esc, 5), .3, .7), c, c2)); m.relieve(m.celdas(26 * esc, rasgo='DISTANCE_TO_EDGE'), .35, .012); m.relieve(m.ruido(5 * esc, 4), .2, .03); return m
@toma
def orbitaire():
    escena(640, 1280, 110); grupo(cronografo(), (0, 0, .05), (64, -14, 10)); mundo('#ffeed6', '#5a4a48', .42); panel((-3.2, -3.0, 2.6), (0, 0, 0), (1.4, 3.4), 190, '#fff2dc'); panel((3.4, -1.8, .4), (0, 0, 0), (.8, 3.8), 130, '#bcd4ff'); panel((.4, 1.2, 4.0), (0, 0, 0), (3.4, 1.4), 170, '#ffffff'); panel((0, -4.6, -2.4), (0, 0, 0), (2.4, .7), 60, '#ffb46a'); camara((0, -11.4, .4), (.03, 0, .02), 92)

# ---------------------------------------------------------------- telefono
def telefono(frente=True, c='#2b17c9', c2='#ff5aa8'):
    """Telefono de 1.0 x 2.1, mirando a +Z. Atras lleva la camara dibujada con una sola linea."""
    W, H, T = 1.0, 2.1, .115; me = Mat('#c9c2ff', rug=.22, metal=1); A = [lamina([rrect(W, H, .15)], T, me, .022, 4)]
    if frente: ne = Mat('#030308', rug=.06, barniz=1); A.append(lamina([rrect(W - .035, H - .035, .135)], .006, ne, .002, 2, pos=(0, 0, T / 2 + .001))); p = Mat('#000000', rug=.08, barniz=1, spec=.5); i = p.imagen(archivo('pantalla_trazo')); p.K.new(i.outputs[0], p.b.inputs['Emission Color']); p.b.inputs['Emission Strength'].default_value = 1.05; P = rrect(W - .075, H - .075, .118, 16); A.append(malla('pant', [(x, y, T / 2 + .0075) for x, y in P], [tuple(range(len(P)))], p, [(.5 + x / (W - .075), .5 + y / (H - .075)) for x, y in P])); A.append(cil(.022, .002, ne, (0, H / 2 - .10, T / 2 + .0075)))
    else:
        b = Mat(c, rug=.30, barniz=.5, barniz_rug=.12); A.append(lamina([rrect(W - .03, H - .03, .137)], .010, b, .004, 3, pos=(0, 0, T / 2 + .001))); z = T / 2 + .02; ce = Mat('#ffffff', rug=.12, metal=1); ne = Mat('#05050a', rug=.04, barniz=1); le = Mat('#101430', rug=.02, barniz=1, film=420)
        Q = [(-.34, .52, z)] + [(-.20 + .185 * math.cos(a), .76 + .185 * math.sin(a), z) for a in np.linspace(math.radians(200), math.radians(-40), 14)] + [(.02, .62, z)] + [(.24 + .185 * math.cos(a), .76 + .185 * math.sin(a), z) for a in np.linspace(math.radians(220), math.radians(-30), 14)] + [(.36, .50, z), (.20, .43, z), (-.10, .43, z)]
        A.append(tubo(Q, .024, ce, paso=5))
        for x in (-.20, .24): A += [cil(.150, .045, ce, (x, .76, T / 2), b=.012), cil(.128, .012, ne, (x, .76, T / 2 + .040), b=.003), torno([(0, .012), (.05, .010), (.085, 0)], le, 48)]; A[-1].location = (x, .76, T / 2 + .052); A.append(toro(.100, .006, Mat('#3a3a50', rug=.2, metal=1), (x, .76, T / 2 + .054), seg=48, lados=8))
        A.append(cil(.030, .012, Mat('#fff3d0', rug=.2, emi='#fff0c0', k=.6), (.02, .885, T / 2 + .004), b=.004)); A.append(texto3d('trazo', 'mont9', .16, .006, .001, ce, (0, -.72, T / 2 + .008), (0, 0, 0)))
    for y, l in ((.45, .16), (.18, .30)): A.append(caja((.02, l, .035), me, .008, 2, (W / 2 + .004, y, 0)))
    return A
@toma
def trazo():
    """Dos telefonos y un trazo de pintura que los rodea."""
    escena(640, 1280, 100); grupo(telefono(True), (-.24, -.35, .02), (84, 10, 14), 1.18); grupo(telefono(False), (.50, .85, .42), (88, 14, -22), 1.12); C = ['#ffd21a', '#ff7a2a', '#ff2e8a', '#b02cff', '#2a4bff', '#18d0ff']
    P = [(-1.6, 1.4, 2.6), (-.9, 1.2, 2.05), (.5, 1.3, 2.1), (1.35, .9, 1.35), (1.15, -.6, .55), (.1, -1.35, .10), (-1.05, -.7, -.25), (-1.25, .5, -.60), (-.2, 1.25, -.85), (1.05, .65, -1.05), (1.05, -.65, -1.40), (.05, -1.2, -1.55), (-.95, -.5, -1.75), (-1.5, .6, -2.6)]; cinta(P, .125, C, radios=[1.2, 1, .9, 1.05, 1.2, .9, 1.0, 1.25])
    mundo('#e6ddff', '#3a1cff', .50); panel((-3.2, -3.2, 2.8), (0, 0, 0), (1.6, 3.6), 180, '#ffffff'); panel((3.4, -1.2, .6), (0, 0, 0), (.8, 4), 130, '#ffd6ee'); panel((0, 3.4, 3.0), (0, 0, .2), (4, 2.4), 240, '#d6e0ff'); camara((0, -10.4, .2), (0, 0, 0), 84)

# ---------------------------------------------------------------- champu
@toma
def espumara():
    """Frasco con bombita entre espuma y pompas."""
    escena(640, 1280, 104, rebotes=12); b = Mat('#5fd0e6', rug=.20, barniz=1, barniz_rug=.04, sss=.2, sss_r=(.4, .9, 1), sss_e=.1); P = [(0, 0), (.50, 0)] + curva2([(.50, 0), (.58, .05), (.60, .16)], 6)[1:] + [(.60, .6), (.60, 1.1)] + curva2([(.60, 1.1), (.595, 1.42), (.50, 1.68), (.30, 1.80), (.24, 1.84)], 10)[1:] + [(.23, 1.90), (0, 1.90)]; c = torno(P, b, 128, 35); A = [c]; bl = Mat('#ffffff', rug=.22, barniz=.7); au = oro(.2)
    A += [torno([(0, 1.88), (.27, 1.88), (.28, 1.90), (.28, 2.08), (.25, 2.12), (0, 2.12)], bl, 128, 30, radio=lambda a, r, z: r * (1 - .018 * abs(math.sin(a * 24)) * (1.9 < z < 2.1))), torno([(.285, 1.885), (.295, 1.895), (.295, 1.93), (.285, 1.94)], au, 96), cil(.075, .30, bl, (0, 0, 2.1)), torno([(0, 2.36), (.16, 2.36), (.19, 2.39), (.19, 2.47), (.15, 2.52), (0, 2.53)], bl, 96, 40), tubo([(0, 0, 2.45), (-.30, 0, 2.45), (-.50, 0, 2.43), (-.56, 0, 2.34)], .062, bl, radios=[1.2, 1, .9, .75])]
    A.append(calco('etiq_espumara', .60, .30, 1.36, 112)); g = grupo(A, (0, 0, -1.55), (0, 0, 8), (1.12, .86, 1.12)); bpy.context.view_layer.update(); gotas(c, 300, .006, .030, vidrio(ior=1.33), 5, .5, lambda p, n: p.y < 0)
    es = Mat('#ffffff', rug=.55, sss=.8, sss_r=(.8, .95, 1), sss_e=.12, barniz=.2, barniz_rug=.2); es.relieve(es.celdas(15), .55, .05); rg = np.random.default_rng(4); Q = [(x, .1 - .5 * rg.random(), -.05 + .22 * math.cos(x * 1.1) + .10 * rg.random(), .26 + .16 * rg.random()) for x in np.linspace(-1.9, 1.9, 19)] + [(x, -.75 - .3 * rg.random(), -.22 + .06 * rg.random(), .24 + .14 * rg.random()) for x in np.linspace(-1.7, 1.7, 16)]; nube(Q, es, (0, 0, -1.72), 1.0, .034, 3)
    bu = burbuja(380)
    for i in range(130): x = -1.7 + 3.4 * rg.random(); esfera(.02 + .05 * rg.random() ** 2, bu, (x, -.95 - .25 * rg.random(), -1.72 + .26 * rg.random() + .12 * math.cos(x)), seg=20)
    for x, y, z, r, f in ((-1.02, -.3, .55, .30, 360), (1.02, -.4, -.35, .26, 440), (.98, .3, 1.05, .36, 520), (-.95, .2, 1.72, .22, 400), (-1.15, -.4, -.55, .20, 480), (.55, -.6, 1.62, .13, 420), (-.62, -.8, -.05, .12, 560), (.75, -.7, .42, .10, 380), (-.35, -.3, 2.05, .10, 460), (.95, -.4, 2.0, .16, 600)): esfera(r, burbuja(f), (x, y, z), seg=64)
    mundo('#ffffff', '#7fd6e8', .72); panel((-3.2, -3.2, 2.6), (0, 0, 0), (1.6, 3.6), 180, '#ffffff'); panel((3.4, -1.2, .8), (0, 0, 0), (.8, 4), 110, '#ffe8f2'); panel((0, 3.4, 3.0), (0, 0, .2), (4, 2.4), 250, '#e8fbff'); camara((0, -10.4, .35), (0, 0, .02), 84)
def calco(f, r, z0, z1, ancho, sep=.006, m=None, nz=12):
    """Dibujo con alfa pegado al frente de un cilindro."""
    m = m or Mat('#ffffff', rug=.35); i = m.imagen(archivo(f)); m.pintar(i.outputs[0]); m.pon('Alpha', i.outputs[1]); a = math.radians(ancho) / 2; o = torno([(r + sep, z0 + (z1 - z0) * t / nz) for t in range(nz + 1)], m, 64, 180, (-math.pi / 2 - a, -math.pi / 2 + a)); o.visible_shadow = False; return o

# ---------------------------------------------------------------- auriculares
def auriculares(cu, al, met, det):
    """Auriculares de vincha, mirando a -Y."""
    A = []; R = 1.12; arc = lambda a0, a1, r, n=24: [(r * math.sin(a), 0, r * math.cos(a) * 1.04) for a in np.linspace(math.radians(a0), math.radians(a1), n)]
    def banda(P, w, t, m):
        Q = []
        for i, p in enumerate(P): a = math.atan2(p[0], p[2] / 1.04); nx, nz = math.sin(a), math.cos(a); Q.append([(p[0] + nx * v, u, p[2] + nz * v) for u, v in rrect(w[i] if isinstance(w, list) else w, t, min(t, w[i] if isinstance(w, list) else w) * .46, 6)])
        return loft(Q, m, ang=50)
    A.append(banda(arc(-80, 80, R), .20, .045, met)); A.append(banda(arc(-58, 58, R - .055), .30, .13, al)); A.append(banda(arc(-60, 60, R + .035), .34, .06, cu))
    for s in (-1, 1):
        B = [torno([(0, -.12), (.40, -.12), (.50, -.10), (.545, -.04), (.55, .06), (.52, .16), (.40, .23), (.30, .25), (0, .25)], cu, 128, 40), torno([(.29, .245), (.31, .262), (.36, .245), (.37, .235)], met, 96), disco_uv(.29, det, .254), torno([(.30, -.12), (.30, -.30), (.34, -.345), (.42, -.36), (.50, -.33), (.535, -.25), (.52, -.15), (.48, -.12)], al, 128, 180), torno([(0, -.16), (.31, -.16)], Mat('#141416', rug=.9), 64)]
        g = grupo(B, (0, 0, 0), (0, 90, 0), (1.12, .92, 1.0)); A.append(grupo([g], (s * 1.16, 0, -.30), (0, 0, 0 if s > 0 else 180))); A.append(tubo([(s * 1.10, 0, .20), (s * 1.17, 0, .13), (s * 1.20, 0, .02)], .055, met))
    return A
@toma
def melodrom():
    escena(1280, 640, 104); cu = Mat('#f6f2ec', rug=.34, barniz=.35, barniz_rug=.15); al = cuero('#c98a52', '#a86a38'); met = Mat('#e9c9a0', rug=.18, metal=1); d = Mat('#ffffff', rug=.3, metal=.3, barniz=.4); d.pintar(d.imagen(archivo('disco_melodrom')).outputs[0]); grupo(auriculares(cu, al, met, d), (.92, 0, -.14), (12, -8, -56), 1.09)
    mundo('#ffe6e0', '#ff3b2f', .55); panel((-2.6, -3.4, 3.0), (.8, 0, 0), (1.8, 2.8), 185, '#fff8f0'); panel((4.2, -1.8, .4), (1, 0, 0), (.8, 3.6), 120, '#ffd9d0'); panel((1.4, 3.4, 3.2), (1, 0, 0), (4, 2), 260, '#fff0ea'); camara((0, -9.4, .5), (0, 0, .02), 66)

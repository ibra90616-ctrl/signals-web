"""Lugares de construccion por dentro (paquete 'interiores'): garaje_interior, taller_interior y ensamblaje_interior.

Origen en el centro de la planta, piso en z=0, portones hacia -Y. Enganche 'base' = apoyo del cohete; luz0..n = lamparas
(+Z local = hacia donde alumbran, tamano = ancho del artefacto). Usa la caja de herramientas de centro.py.
Uso: interiores.py | ao ids | ver ids | foto id [vista...] | tris
"""
from centro import *
from centro import _u, _marco

# ================================================================= garaje de casa, 7,2 x 6,5 x 2,9 m
def bot_pet(M, p, m="pet", tapa="plastico_azul", etq="etiqueta", h=.33, r=.054, acostada=False, rz=0):
    with M.en((p[0], p[1], p[2] + (r if acostada else 0)), rz=rz, rx=90 if acostada else 0):
        M.torno([(r * .35, .012), (r * .72, 0), (r * .96, h * .035), (r, h * .08), (r, h * .24), (r * .965, h * .26), (r * .965, h * .52), (r, h * .54), (r, h * .62), (r * .9, h * .72), (r * .55, h * .84), (r * .26, h * .91), (r * .25, h * .94)], m, 14, arista=50, bd=0); M.cil((0, 0, h * .935), (0, 0, h), r * .29, tapa, 10); M.torno([(r * .3, h * .915), (r * .3, h * .93)], m, 10)
        if etq: M.cil((0, 0, h * .27), (0, 0, h * .51), r * .975, etq, 14, tapas="", bd=0)
def frasco(M, p, r=.04, h=.1, lleno="acero", tapa="aluminio"):
    with M.en(p): M.cil((0, 0, .004), (0, 0, h * M.rnd.uniform(.35, .8)), r * .86, lleno, 10); M.torno([(0, 0), (r, 0), (r, h * .82), (r * .86, h * .92)], "vidrio", 12, arista=50, bd=0); M.cil((0, 0, h * .9), (0, 0, h * 1.05), r * .92, tapa, 12)
def lata(M, p, r=.085, h=.19, m="aluminio", etq="etiqueta", chorreada=True, abierta=False):
    with M.en(p):
        M.torno([(0, 0), (r, 0), (r + .003, .006), (r, .012), (r, h - .01), (r + .003, h - .004), (r - .004, h)] + ([(r - .012, h - .01), (0, h - .012)] if not abierta else [(r - .006, h * .6), (0, h * .6)]), m, 16, arista=40)
        if etq: M.cil((0, 0, h * .14), (0, 0, h * .84), r + .0012, etq, 16, tapas="", bd=.4)
        if chorreada: M.calco_cil(M.rnd.choice(("salpicadura_blanca", "salpicadura_roja", "salpicadura_azul")), r + .002, M.rnd.uniform(0, 360), h * .7, h * .5)
def morsa(M, p, rz=0, e=1.0):
    """Morsa de banco."""
    with M.en(p, rz=rz, esc=e):
        m = "pintura_azul"; M.cil((0, 0, 0), (0, 0, .03), .085, m, 16); M.caja((-.055, -.05, .03), (.055, .1, .1), m, ch=.012); M.caja((-.07, -.055, .1), (.07, .0, .165), m, ch=.01); M.caja((-.075, -.062, .15), (.075, -.05, .19), "acero", ch=.002); M.caja((-.03, .1, .05), (.03, .15, .09), m, ch=.008)
        M.caja((-.03, -.26, .05), (.03, -.05, .1), "acero", ch=.004); M.caja((-.07, -.2, .05), (.07, -.125, .165), m, ch=.012); M.caja((-.075, -.128, .15), (.075, -.116, .19), "acero", ch=.002); M.cil((0, -.2, .075), (0, -.3, .075), .016, "acero", 12); M.cil((0, -.3, .075), (0, -.325, .075), .024, "acero", 12); M.barra((-.085, -.312, .055), (.085, -.312, .095), .007, "acero", 8); M.esfera((-.085, -.312, .055), .011, "acero", 8); M.esfera((.085, -.312, .095), .011, "acero", 8); M.calco("oxido_1", (0, -.2005, .1), (0, -1, 0), .08); [M.cil((x, y, .0), (x, y, .04), .009, "acero_oscuro", 6) for x, y in ((-.06, .03), (.06, .03))]
def lampara_brazo(M, p, cabeza, rz=0):
    """Lampara de brazo articulado con morseto; 'cabeza' = posicion de la pantalla en local."""
    with M.en(p, rz=rz):
        m = "pintura_roja"; M.caja((-.025, -.035, -.09), (.025, .03, .014), "acero_oscuro", ch=.004); M.cil((0, 0, .014), (0, 0, .06), .012, "acero", 10); c = np.array(cabeza, float); a = np.array((0, 0, .06)); d = c - a; L = np.linalg.norm(d); h = math.sqrt(max(.0, .42 ** 2 - (L / 2) ** 2)); k = _u(np.cross(np.cross(d, (0, 0, 1)), d)); e = a + d / 2 + k * h; lat = _u(np.cross(d, (0, 0, 1))) * .014
        for q0, q1 in ((a, e), (e, c)): [M.barra(q0 + lat * sg, q1 + lat * sg, .0045, m, 6) for sg in (-1, 1)]; u = _u(q1 - q0); M.barra(q0 + u * .03 + lat * .1, q0 + u * .16 + lat * .1, .007, "acero", 6)
        M.cil(e - lat * 1.8, e + lat * 1.8, .016, "plastico_negro", 10); M.cil(c - lat * 1.8, c + lat * 1.8, .014, "plastico_negro", 10); ej = _u((c[0] * -.35, c[1] * -.35 - .1, -1)); M.torno([(.078, 0), (.07, .03), (.036, .1), (.024, .125), (.018, .15), (0, .15)], m, 18, c=c + ej * .13, eje=-ej, bd=.5); M.torno([(0, .06), (.03, .06), (.066, .024), (.076, .001)], "pintura_blanca", 18, c=c + ej * .13, eje=-ej, bd=0); M.esfera(c + ej * .1, .028, "luz_calida", 12); M.luz(c + ej * .14, ej, .15); M.tubo([c - ej * .02, c - ej * .06 + lat, e + lat * 2, a + lat * 2, (0, .03, -.05), (0, .05, -.4)], .0035, "goma", 5, codo=.03)
def herramienta(M, t, x, z, e=1.0, m=None):
    """Herramienta colgada del tablero perforado: plano XZ, frente -Y, (x,z) = gancho."""
    with M.en((x, -.041, z), esc=e):
        M.barra((0, .02, .0), (0, -.012, .0), .0025, "acero", 5); M.barra((0, -.012, 0), (0, -.012, .012), .0025, "acero", 5); P = lambda pts, g, mm, ag=(), y=0: _placa(M, pts, y - g / 2, y + g / 2, mm, ag); ac = "acero"
        if t == "martillo": M.extru(sRR(.022, .03, .009), (0, 0, .03), (0, 0, -.27), "madera", (0, -1, 0), liso=60, bd=.8); M.cil((-.05, 0, .045), (.025, 0, .045), .0125, ac, 12); M.cil((-.058, 0, .045), (-.045, 0, .045), .015, "acero_oscuro", 12); P([(.02, .056), (.05, .05), (.075, .022), (.07, .02), (.048, .036), (.02, .034)], .02, ac)
        elif t == "maza": M.extru(sRR(.024, .032, .01), (0, 0, .03), (0, 0, -.26), "madera_vieja", (0, -1, 0), liso=60, bd=.8); M.caja((-.055, -.022, .02), (.055, .022, .07), "goma", ch=.008)
        elif t.startswith("dest"): mm = m or "plastico_rojo"; M.torno([(0, .0), (.012, .003), (.014, .02), (.012, .05), (.0145, .075), (.009, .095), (0, .097)], mm, 10, c=(0, 0, .09), eje=(0, 0, -1), arista=50); M.barra((0, 0, 0), (0, 0, -.13), .003, ac, 8); P([(-.004, -.12), (.004, -.12), (.0035, -.135), (-.0035, -.135)], .0015, ac)
        elif t == "llave":
            P([(-.0065, -.012), (.0065, -.012), (.006, -.16), (-.006, -.16)], .005, ac); P([(.015 * math.cos(a * RAD), .015 * math.sin(a * RAD)) for a in range(0, 360, 30)], .008, ac, [[(.0085 * math.cos(a * RAD), .0085 * math.sin(a * RAD)) for a in range(0, 360, 60)]]); P([(-.006, -.155), (-.017, -.17), (-.016, -.195), (-.008, -.2), (-.007, -.18), (.007, -.18), (.008, -.2), (.016, -.195), (.017, -.17), (.006, -.155)], .007, ac)
        elif t == "inglesa": P([(-.011, -.02), (.011, -.02), (.008, -.2), (.012, -.215), (0, -.225), (-.012, -.215), (-.008, -.2)], .008, ac); P([(-.02, .035), (-.026, .02), (-.02, -.015), (.0, -.03), (.02, -.02), (.024, .0), (.006, .004), (.004, .03), (-.008, .038)], .013, ac); P([(.01, .006), (.026, .002), (.024, .028), (.011, .034)], .01, ac)
        elif t == "pinza": mm = m or "plastico_rojo"; [M.tubo([(sg * .004, 0, -.012), (sg * .02, 0, -.05), (sg * .024, 0, -.1), (sg * .016, 0, -.15)], [.006, .0075, .008, .006], mm, 7) for sg in (-1, 1)]; [P([(sg * .001, .004), (sg * .014, -.004), (sg * .011, -.018), (sg * -.004, -.016)], .009, ac) for sg in (1,)]; P([(-.013, -.006), (.013, -.006), (.009, .03), (.004, .052), (-.004, .052), (-.009, .03)], .009, ac); M.cil((0, .006, 0), (0, -.007, 0), .006, "acero_oscuro", 8)
        elif t == "serrucho": P([(-.06, .0), (-.055, -.06), (.03, -.42), (.05, -.42), (.075, -.02)], .0016, ac); P([(-.065, .02), (-.075, -.05), (-.02, -.075), (.05, -.05), (.09, -.045), (.095, .035), (.06, .07), (.02, .062), (-.03, .062)], .02, "madera", [[(-.04, .012), (-.04, -.032), (.01, -.05), (.048, -.022), (.05, .02), (.01, .034)]])
        elif t == "arco": M.tubo([(-.06, 0, .0), (-.06, 0, .02), (.08, 0, .02), (.08, 0, -.3), (.02, 0, -.3)], .0055, "pintura_azul", 7, codo=.02); P([(.012, -.0), (.024, 0), (.024, -.3), (.012, -.3)], .0012, ac); P([(-.075, .012), (-.05, .012), (-.01, .0), (.03, .012), (.03, -.012), (-.03, -.02), (-.075, -.02)], .018, "plastico_negro")
        elif t == "escuadra": P([(-.02, .01), (.01, .01), (.01, -.3), (-.02, -.3)], .0016, "aluminio"); P([(-.02, .012), (.16, .012), (.16, -.024), (-.02, -.024)], .014, "madera")
        elif t == "nivel": M.caja((-.22, -.012, -.055), (.22, .012, .0), "pintura_amarilla", ch=.003); [M.caja((q - .025, -.0135, -.04), (q + .025, .0135, -.014), "plastico_verde") for q in (-.15, 0, .15)]
        elif t == "tijera": [M.toro((sg * .02, 0, -.13), .016, .0045, m or "plastico_naranja", 12, 6, eje=(0, 1, 0)) for sg in (-1, 1)]; [P([(sg * .002, .02), (sg * .009, -.03), (sg * .012, -.112), (sg * .004, -.112), (sg * -.004, -.04)], .003, ac, y=sg * .0016) for sg in (-1, 1)]; [P([(sg * .001, .02), (-sg * .008, -.03), (0, -.05)], .003, ac, y=-sg * .0016) for sg in (-1, 1)]
        elif t == "prensa": M.caja((-.008, -.004, -.34), (.008, .004, .02), ac); P([(-.004, .02), (.09, .02), (.09, -.004), (.02, -.012), (-.004, -.012)], .014, "pintura_roja"); P([(-.012, -.2), (.085, -.21), (.085, -.235), (-.012, -.24)], .014, "pintura_roja"); M.cil((.075, 0, -.19), (.075, 0, -.29), .006, ac, 8); M.cil((.075, 0, -.29), (.075, 0, -.39), .013, "madera", 10); M.cil((.075, 0, -.185), (.075, 0, -.195), .013, ac, 10)
        elif t == "cinta": rollo(M, (0, .016, -.036), .05, .037, .042, m or "cinta_plata", (0, -1, 0))
        elif t == "metro": M.losa(sRR(.075, .07, .018), -.018, .018, "plastico_amarillo", liso=50) if False else P(sRR(.075, .07, .018), .036, "plastico_amarillo", y=-.012); M.caja((.036, -.016, -.034), (.052, -.008, -.026), ac)
        elif t == "embudo": M.torno([(.008, -.11), (.009, -.05), (.06, .0), (.064, .004)], m or "plastico_naranja", 14, arista=30, c=(0, -.06, .0)); M.torno([(.0635, .004), (.058, .0), (.006, -.05)], "plastico_naranja", 14, c=(0, -.06, 0))
        elif t == "regla": P([(-.015, .01), (.015, .01), (.015, -.6), (-.015, -.6)], .0012, ac)
def _placa(M, pts, y0, y1, m, ag=()):
    """Contorno en XZ extruido en Y."""
    with M.en(rx=90): M.losa(pts, -y1, -y0, m, None, ag, bd=M.bd)
def tablero_perforado(M, w, h, m="contrachapado"):
    """Tablero de agujeritos: agujeros cada 5 cm como discos oscuros."""
    M.caja((-w / 2, -.022, 0), (w / 2, -.012, h), m, sin="Y", bd=.6); [M.caja((-w / 2, -.012, z), (w / 2, 0, z + .03), "madera", sin="yY") for z in (0, h - .03)]; nx, nz = int(w / .05) - 1, int(h / .05) - 1; x, z = np.meshgrid((np.arange(nx) - (nx - 1) / 2) * .05, (np.arange(nz) + 1) * .05); c = np.stack([x.ravel(), z.ravel()], 1); r = .0032; a = np.array([(r, 0), (r * .5, r * .87), (-r * .5, r * .87), (-r, 0), (-r * .5, -r * .87), (r * .5, -r * .87)])
    for i in ((0, 1, 2, 3), (0, 3, 4, 5)): q = c[:, None] + a[list(i)][None]; P = np.stack([q[..., 0], np.full(q.shape[:2], -.0224), q[..., 1]], -1); N = np.zeros_like(P); N[..., 1] = -1; M._add(P, N, P[..., [0, 2]], "hollin", 0) if M.q == 0 else None
def bicicleta(M):
    """Bicicleta de paseo (cuadro en el plano XZ, rueda delantera hacia +X, piso en z=0)."""
    m = "pintura_verde"; R = .33; A, F = np.array((-.5, 0, R)), np.array((.56, 0, R)); C = np.array((-.06, 0, .28)); S = np.array((-.2, 0, .76)); H = np.array((.38, 0, .78)); H2 = np.array((.42, 0, .64))
    for c in (A, F):
        M.toro(c, R, .018, "goma", 28, 7, eje=(0, 1, 0)); M.toro(c, R - .022, .009, "acero", 28, 5, eje=(0, 1, 0)); M.cil(c + (0, -.045, 0), c + (0, .045, 0), .017, "acero", 10); M.cil(c + (0, -.07, 0), c + (0, .07, 0), .006, "acero_oscuro", 6)
        for i in range(18): a = TAU * i / 18; b = a + (.35 if i % 2 else -.35); M.barra(c + np.array((.017 * math.cos(b), (.03 if i % 4 < 2 else -.03), .017 * math.sin(b))), c + np.array(((R - .03) * math.cos(a), 0, (R - .03) * math.sin(a))), .0014, "acero", 4)
    for a, b, r in ((C, S, .016), (S, H, .015), (C, H2, .018), (H + (H - H2) * .25, H2 - (H - H2) * .15, .02)): M.barra(a, b, r, m, 10)
    for sg in (-1, 1): y = np.array((0, sg * .05, 0)); M.barra(C + y * .5, A + y, .009, m, 7); M.barra(S + y * .3 - (0, 0, .05), A + y, .008, m, 7); M.tubo([H2 + y * .6 - (0, 0, .02), H2 + y * .9 + (.03, 0, -.1), F + y], .011, m, 7)
    M.barra(S, S + (S - C) * .28, .012, "acero", 8); q = S + (S - C) * .3; M.loft([[(q[0] + x, w * math.cos(t), q[2] + .02 + h * math.sin(t)) for t in np.linspace(0, TAU, 9)[:-1]] for x, w, h in ((-.13, .02, .015), (-.12, .075, .03), (-.05, .07, .032), (.03, .03, .024), (.12, .016, .014), (.13, .006, .006))], "goma", tapas=(True, True)); u = H + (H - H2) * .45; M.barra(H, u, .011, "acero", 8); M.tubo([u + (-.16, -.28, .0), u + (-.02, -.26, .03), u + (.05, -.12, 0), u, u + (.05, .12, 0), u + (-.02, .26, .03), u + (-.16, .28, .0)], .011, "acero", 8, codo=.05); [M.barra(u + (-.18, sg * .282, -.003), u + (-.05, sg * .265, .022), .016, "goma", 8) for sg in (-1, 1)]
    M.cil(C + (0, -.03, 0), C + (0, .03, 0), .022, m, 10); M.toro(C + (0, -.045, 0), .088, .005, "acero_oscuro", 22, 4, eje=(0, 1, 0)); [M.barra(C + (0, -.045, 0), C + np.array((.088 * math.cos(a), -.045, .088 * math.sin(a))), .006, "acero_oscuro", 4) for a in np.arange(5) * TAU / 5]
    for sg in (-1, 1): e = np.array((.12 * sg, 0, -.12 * sg)); M.barra(C + (0, sg * .06, 0), C + e + (0, sg * .065, 0), .009, "acero", 6); M.caja(C + e + (-.045, sg * .07 if sg > 0 else -.16, -.011), C + e + (.045, .16 if sg > 0 else -.07, .011), "plastico_negro", ch=.004)
    M.toro(A + (0, -.045, 0), .036, .004, "acero_oscuro", 14, 4, eje=(0, 1, 0)); [M.barra(C + (0, -.045, z1), A + (0, -.045, z2), .0035, "acero_oscuro", 4) for z1, z2 in ((.088, .036), (-.088, -.036))]
def compresor(M):
    """Compresor de aire de 50 l con ruedas: frente -Y, tanque a lo largo de X."""
    m = "pintura_roja"; M.torno([(0, -.4), (.1, -.395), (.155, -.36), (.17, -.32), (.17, .32), (.155, .36), (.1, .395), (0, .4)], m, 24, c=(0, 0, .3), eje=(1, 0, 0), arista=50, bd=.5); [M.toro((x, 0, .3), .171, .004, m, 24, 5, eje=(1, 0, 0)) for x in (-.3, .3)]
    for y in (-.19, .19): neumatico(M, (-.27, y, .1), .1, .05, (0, 1, 0), llanta="plastico_gris")
    M.barra((-.27, -.19, .1), (-.27, .19, .1), .01, "acero", 6); M.barra((.27, -.12, .15), (.27, -.12, 0), .014, "goma", 8); M.barra((.27, .12, .15), (.27, .12, 0), .014, "goma", 8); M.caja((-.26, -.13, .465), (.27, .13, .48), "pintura_negra")
    M.cil((.02, 0, .59), (.26, 0, .59), .085, "pintura_negra", 18); [M.cil((.03 + i * .024, 0, .59), (.036 + i * .024, 0, .59), .093, "pintura_negra", 18) for i in range(9)]; M.caja((-.22, -.075, .48), (-.06, .075, .62), "aluminio", ch=.01); M.caja((-.2, -.055, .62), (-.08, .055, .8), "aluminio", ch=.006); [M.caja((-.215, -.07, .635 + i * .022), (-.065, .07, .641 + i * .022), "aluminio") for i in range(7)]; M.cil((-.14, 0, .8), (-.14, 0, .83), .05, "acero_oscuro", 12); M.cil((-.14, -.06, .74), (-.14, -.13, .74), .045, "plastico_negro", 14)
    M.toro((-.02, .1, .6), .14, .014, "pintura_naranja", 20, 5, eje=(0, 1, 0)); [M.toro((-.02, .1, .6), r, .003, "acero", 18, 4, eje=(0, 1, 0)) for r in (.04, .08, .11)]; M.tubo([(-.08, 0, .78), (-.02, -.08, .78), (-.02, -.12, .5), (.05, -.13, .44)], .009, "cobre", 7, codo=.03); M.caja((.1, -.22, .42), (.2, -.13, .52), "plastico_negro", ch=.01); manometro(M, (.03, -.17, .5), r=.03); manometro(M, (.25, -.16, .5), r=.03); M.tubo([(.45, -.16, .5), (.45, -.16, .62), (.45, .16, .62), (.45, .16, .5)], .012, "pintura_negra", 8, codo=.05); [M.barra((.3, y, .4), (.45, y, .5), .012, "pintura_negra", 8) for y in (-.16, .16)]; M.calco("alta_presion", (.02, -.1705, .3), (0, -1, 0), .07); M.calco("oxido_0", (-.18, -.171, .27), (0, -1, 0), .18)
def cajonera(M, w=.75, d=.46, h=.95, m="pintura_roja", n=6, abierto=2):
    """Carro de herramientas con cajones (uno mal cerrado); frente -Y, fondo en y=0."""
    M.caja((-w / 2, -d, .12), (w / 2, 0, h - .03), m, ch=.008); M.caja((-w / 2 - .01, -d - .012, h - .03), (w / 2 + .01, .006, h), "goma", ch=.006); H = (h - .2) / (n + 1); z = .15
    for i in range(n):
        k = H * (1.7 if i == 0 else .86); y = -d - (.13 if i == abierto else .012); M.caja((-w / 2 + .025, y - .014, z), (w / 2 - .025, y, z + k - .012), m, ch=.004, bd=.5); M.caja((-w * .36, y - .034, z + k - .036), (w * .36, y - .012, z + k - .022), "acero", ch=.003)
        if i == abierto: M.caja((-w / 2 + .04, y, z + .01), (w / 2 - .04, -d + .01, z + k - .03), "pintura_gris_osc"); [M.barra((-w * .3 + j * .07, y + .02, z + k - .02), (-w * .3 + j * .07 + .01, -d - .01, z + k - .02), .007, "acero", 6) for j in range(7)]
        z += k
    for x in (-w / 2 + .06, w / 2 - .06):
        for y in (-d + .06, -.06): M.cil((x - .012, y, .05), (x + .012, y, .05), .05, "goma", 14); M.caja((x - .022, y - .03, .05), (x + .022, y + .03, .12), "acero", sin="zZ")
    M.barra((w / 2 + .05, -d + .05, h - .12), (w / 2 + .05, -.05, h - .12), .012, "acero", 8); [M.barra((w / 2, y, h - .12), (w / 2 + .05, y, h - .12), .01, "acero", 6) for y in (-d + .05, -.05)]
def persiana(M):
    """Porton seccional levantado: guias, panos con golpes, resorte de torsion, abridor y cordon."""
    y0, zg, W = -3.25, 2.3, 4.9; ps = [(-3.12, 2.16), (-3.02, 2.24), (-2.88, zg)]
    for sg in (-1, 1): x = sg * (W / 2 + .07); M.tubo([(x, y0 + .07, .02), (x, y0 + .07, 2.0), (x, y0 + .4, zg), (x, -.62, zg + .02)], .021, "galvanizado", 6, codo=.3); M.vigaL((x + sg * .02, y0 + .02, 0), (x + sg * .02, y0 + .02, 2.1), .05, "galvanizado", (0, 1, 0)); [M.barra((x, y, zg + .02), (x, y + .05, 2.74), .009, "galvanizado", 5) for y in (-.75, -2.0)]
    ys = [-2.92, -2.36, -1.8, -1.24, -.7]
    for i in range(4):  # cara interior hacia abajo
        a, b = ys[i] + .008, ys[i + 1] - .008; z = zg - .012; g = [M.rnd.uniform(-.014, .012) for _ in range(12)]; X = np.linspace(-W / 2, W / 2, 13); M.loft([[(x, a, z), (x, a + .05, z - .0), (x, (a + b) / 2, z + (g[k % 12] if 0 < k < 12 else 0) - (.035 if (i, k) in ((2, 4), (0, 9)) else 0)), (x, b - .05, z), (x, b, z)] for k, x in enumerate(X)], "pintura_vieja" if i != 1 else "pintura_crema", cerrado=False, liso=60); M.cuad((-W / 2, a, z + .045), (W / 2, a, z + .045), (W / 2, b, z + .045), (-W / 2, b, z + .045), "pintura_vieja", n=(0, 0, 1)); [M.cuad((-W / 2, q, z), (W / 2, q, z), (W / 2, q, z + .045), (-W / 2, q, z + .045), "pintura_vieja", n=(0, s, 0)) for q, s in ((a, -1), (b, 1))]
        for x in (-W / 2 + .03, -W / 4, 0, W / 4, W / 2 - .03): M.caja((x - .03, a, z - .022), (x + .03, b, z), "galvanizado", sin="Z"); M.caja((x - .035, b - .05, z - .03), (x + .035, b + .066, z - .02), "acero") if i < 3 else None
        for sg in (-1, 1): M.cil((sg * (W / 2 - .02), a + .03, zg), (sg * (W / 2 + .09), a + .03, zg), .007, "acero", 6); M.cil((sg * (W / 2 + .05), a + .03, zg), (sg * (W / 2 + .085), a + .03, zg), .02, "plastico_blanco", 10)
    M.caja((-W / 2, ys[0] - .03, zg - .05), (W / 2, ys[0], zg + .035), "goma"); M.calco("oxido_0", (-1.4, ys[0] + .3, zg - .0125), (0, 0, -1), .4, sep=.02); M.calco("rasponazo_1", (.9, ys[2] + .2, zg - .0125), (0, 0, -1), .3, sep=.03)
    M.barra((-W / 2 - .1, y0 + .1, 2.42), (W / 2 + .1, y0 + .1, 2.42), .013, "acero", 8); [M.toro((-1.1 + j * .0145 * 1.5, y0 + .1, 2.42), .028, .0045, "acero_oscuro", 9, 4, eje=(1, .12, 0)) for j in range(46 if M.q == 0 else 0)]; [M.cil((sg * (W / 2 + .02), y0 + .1, 2.42), (sg * (W / 2 + .08), y0 + .1, 2.42), .055, "aluminio", 14) for sg in (-1, 1)]; M.caja((-.05, y0, 2.34), (.05, y0 + .13, 2.5), "galvanizado"); [cable(M, (sg * (W / 2 + .05), y0 + .06, 2.38), (sg * (W / 2 + .04), y0 + .1, .1), 0, .002, "acero", 2, 4) for sg in (-1, 1)]
    # abridor
    M.vigaC((0, y0 + .02, 2.52), (0, -.35, 2.52), .035, .05, "galvanizado", (1, 0, 0), .004); M.caja((-.13, -.35, 2.44), (.13, .02, 2.62), "plastico_gris", ch=.02); M.caja((-.1, -.37, 2.46), (.1, -.35, 2.6), "luz_calida"); M.luz((0, -.4, 2.42), (0, -.3, -1), .2); [M.barra((x, y, 2.62), (x, y, 2.76), .008, "galvanizado", 5) for x in (-.1, .1) for y in (-.3, -.05)]; M.caja((-.03, -1.0, 2.47), (.03, -.88, 2.52), "acero_oscuro"); M.barra((0, -.94, 2.47), (0, -.94, 2.16), .003, "goma_roja", 5); M.barra((-.05, -.94, 2.15), (.05, -.94, 2.15), .009, "plastico_rojo", 7); M.tubo([(0, -.88, 2.5), (0, -.8, 2.4), (0, -.72, 2.33)], .012, "acero", 6)
def revoque_caido(M, eje_y, x, z, w, h, R):
    """Ladrillo a la vista donde se cayo el revoque: relleno del hueco rectangular (x,z,w,h) de un muro que mira a -Y."""
    P = []; n = 26
    for i in range(n): a = TAU * i / n; k = .78 + .16 * R.random() + .08 * math.sin(a * 3 + 1); P.append((x + w / 2 + math.cos(a) * w * .49 * k, z + h / 2 + math.sin(a) * h * .49 * k))
    with M.en((0, eje_y, 0), rx=90): M._poli([(x, z), (x + w, z), (x + w, z + h), (x, z + h)], 0, 1, "yeso", [P]); M._poli([(x, z), (x + w, z), (x + w, z + h), (x, z + h)], -.018, 1, "ladrillo"); q = np.array(P)[::-1]; M._lados(q, -.018, 0, "hormigon_claro")

def garaje(M):
    W, D, H = 3.6, 3.25, 2.9; R = M.rnd; E = .18
    # --- envolvente
    M.plano("z", 1, 0, -W, -D - E, W, D, "hormigon", .3); M.parche((-W - E, -D - E, 0), (-W - E, -D - 1.1, -.06), (W + E, -D - 1.1, -.06), (W + E, -D - E, 0), "hormigon", .6, n=(0, 0, 1)); M.col((-W - E, -D - 1.1, -.4), (W + E, D + E, 0))
    for x0, x1, y0, y1 in ((-W, W, -.35, -.35), (.0, .0, -D, D)): M.caja((x0 - .004, y0 - .004, -.01), (x1 + .004, y1 + .004, .0012), "hollin", sin="z", bd=0)
    rv = (-3.35, .06, 1.1, .85); M.pared("y", D + E / 2, E, -W - E, W + E, 0, H, "yeso", "estuco", [(rv[0], rv[1], rv[0] + rv[2], rv[1] + rv[3])], .35, col=False); M.col((-W - E, D, 0), (W + E, D + E, H)); revoque_caido(M, D, *rv, R); M.plano("y", 1, D + E - .001, rv[0] - .02, rv[1] - .02, rv[0] + rv[2] + .02, rv[1] + rv[3] + .02, "estuco")
    M.pared("x", -W - E / 2, E, -D - E, D, 0, H, "yeso", "estuco", [], .35); v = (.75, 1.12, 1.95, 1.95); M.pared("x", W + E / 2, E, -D - E, D, 0, H, "bloque", "estuco", [v], .35, canto="estuco"); M.pared("y", -D - E / 2, E, -W, W, 0, H, "yeso", "estuco", [(-2.45, 0, 2.45, 2.15)], .35)
    M.plano("z", -1, H, -W, -D, W, D, "osb", .6); M.caja((-W - .5, -D - .55, H), (W + .5, D + .55, H + .1), "pintura_blanca", sin="z")
    for sg in (-1, 1): M.parche((0, -D - .6, H + .95), (0, D + .6, H + .95), (sg * (W + .55), D + .6, H + .1), (sg * (W + .55), -D - .6, H + .1), "chapa_gris", 1.5, n=(0, 0, 1), giro=False); M.parche((0, -D - .6, H + .93), (0, D + .6, H + .93), (sg * (W + .55), D + .6, H + .08), (sg * (W + .55), -D - .6, H + .08), "chapa_gris", 9, n=(0, 0, -1)); M.tri((-W - .4, sg * (D + E), H + .1), (W + .4, sg * (D + E), H + .1), (0, sg * (D + E), H + .9), "madera_vieja", n=(0, sg, 0)); M.tubo([(sg * (W + .6), -D - .6, H + .06), (sg * (W + .6), D + .6, H + .04)], .06, "galvanizado", 8)
    for i in range(12): x = -W + .3 + i * .6; M.viga((x, -D, H - .09), (x, D, H - .09), .05, .18, "madera_vieja" if i in (3, 8) else "madera", tapas=False, cortes=.4, bd=.4)
    for i in range(11): M.viga((-W + .325 + i * .6, .5 + (i % 2) * .06, H - .09), (-W + .875 + i * .6, .5 + (i % 2) * .06, H - .09), .04, .16, "madera", tapas=False)
    with M.gasto(.5): [M.caja((x0, y0, 0), (x1, y1, .09), "madera", sin="z") for x0, y0, x1, y1 in ((-W, D - .014, W, D), (-W, -.2 + .02, -W + .014, D), (-W, -D, -W + .014, -1.16))]
    # humedad y uso en paredes y piso
    for n_, p, k, t in (("humedad_0", (-1.95, D, .35), (0, -1, 0), .9), ("humedad_1", (-W, 2.75, .5), (1, 0, 0), 1.1), ("humedad_0", (-W, -2.9, .3), (1, 0, 0), .8), ("negro_chorreado_0", (-2.6, D, 2.55), (0, -1, 0), .7), ("humedad_1", (2.9, D, 2.6), (0, -1, 0), .7), ("oxido_chorreado_1", (W, 1.35, .86), (-1, 0, 0), .5), ("negro_chorreado_1", (W, 1.7, .9), (-1, 0, 0), .45), ("mano", (-W, -.02, 1.25), (1, 0, 0), .17)): M.calco(n_, p, k, t, sep=.002)
    for n_, x, y, t, g in (("aceite_0", -1.5, -1.7, 1.0, 20), ("aceite_2", 1.2, -2.2, .7, 200), ("aceite_1", .3, -1.2, .45, 90), ("salpicadura_blanca", -1.75, .2, .5, 10), ("salpicadura_azul", 1.7, 1.2, .35, 80), ("salpicadura_roja", -1.6, 1.7, .3, 0), ("polvo_gris", -.6, 1.65, 1.1, 0), ("polvo_gris", 1.4, .3, .9, 40), ("humedad_1", -3.0, 2.2, 1.0, 0), ("rasponazo_0", -1.2, -2.9, .5, 88), ("rasponazo_2", 1.4, -2.7, .5, 92), ("negro_chorreado_0", 1.55, -3.0, 1.2, 0)): M.calco(n_, (x, y, 0), (0, 0, 1), t, g, sep=.0022)
    for (a, b) in (((-2.9, -1.4), (-2.2, -.9)), ((-2.2, -.9), (-1.3, -.95)), ((-1.3, -.95), (-.6, -.5)), ((2.2, -.4), (2.6, .5)), ((2.6, .5), (3.4, .9))): d = np.array(b) - a; n = np.array((-d[1], d[0])) / np.linalg.norm(d) * .0035; M.cuad((*(a - n * .5), .0014), (*(b - n), .0014), (*(b + n), .0014), (*(a + n * .3), .0014), "hollin", n=(0, 0, 1))
    persiana(M)
    # ventana: un vidrio de otro color
    with M.en((W, 1.35, 1.12), rz=-90):
        w, h = 1.2, .83; [M.caja(a, b, "pintura_vieja", bd=.8) for a, b in (((-w / 2, 0, 0), (w / 2, .06, .05)), ((-w / 2, 0, h - .05), (w / 2, .06, h)), ((-w / 2, 0, .05), (-w / 2 + .05, .06, h - .05)), ((w / 2 - .05, 0, .05), (w / 2, .06, h - .05)), ((-.02, .005, .05), (.02, .055, h - .05)), ((-w / 2 + .05, .01, h / 2 - .015), (-.02, .05, h / 2 + .015)), ((.02, .01, h / 2 - .015), (w / 2 - .05, .05, h / 2 + .015)))]
        for i, (a, b) in enumerate(((-w / 2 + .05, .05), (.02, .05), (-w / 2 + .05, h / 2 + .015), (.02, h / 2 + .015))): M.caja((a, .028, b), (a + w / 2 - .07, .032, b + h / 2 - .065), "vidrio" if i != 1 else "pet_verde", bd=0)
        M.caja((-w / 2 - .06, -.07, -.035), (w / 2 + .06, .0, 0), "madera_vieja", ch=.006); frasco(M, (-.4, -.03, 0), .03, .09, "pintura_azul"); frasco(M, (-.3, -.035, 0), .03, .08, "plastico_amarillo"); M.cil((.42, -.03, 0), (.42, -.03, .09), .035, "arcilla", 12, r1=.045); [M.tubo([(.42, -.03, .08), (.42 + a * .4, -.03 + b * .3, .16), (.42 + a, -.03 + b, .17 + c)], [.004, .008, .001], "hojas_seco", 4) for a, b, c in ((.08, .02, .02), (-.09, -.01, -.03), (.02, -.05, .06), (-.03, .03, .05))]
    # --- banco principal: 2,4 x 0,86 m, tope a 0,92
    B0 = (0, .55, 0); top = .92
    with M.en(B0):
        for i in range(4):
            y = -.43 + i * .215; x0, x1 = -1.2 + R.uniform(-.012, .012), 1.2 + R.uniform(-.012, .012)
            with M.uv(.42, (i * .71, i * .37)): M.caja((x0, y + .002, top - .055), (x1, y + .213, top - R.uniform(0, .0015)), "madera_vieja" if i != 2 else "madera", ch=.005, bd=.9)
        for x in (-1.05, 1.05):
            for y in (-.34, .34): M.caja((x - .045, y - .045, 0), (x + .045, y + .045, top - .055), "madera", bd=.8, paso=(0, 0, .3))
            M.caja((x - .025, -.3, .14), (x + .025, .3, .23), "madera"); M.caja((x - .02, -.34, top - .2), (x + .02, .34, top - .055), "madera")
        for y in (-.36, .36): M.caja((-1.0, y - .02, top - .2), (1.0, y + .02, top - .055), "madera", bd=.7)
        M.caja((-1.0, -.3, .23), (1.0, .3, .25), "osb"); M.viga((-1.0, .37, .25), (1.0, .37, top - .2), .02, .09, "madera", (0, 1, 0)); M.col((-1.2, -.43, 0), (1.2, .43, top)); [M.cil((x, y, top - .004), (x, y, top + .0005), .008, "acero_oscuro", 8) for x in (-1.05, 1.05) for y in (-.32, -.1, .12, .33)]
        # lo de abajo
        carton(M, (-.62, 0, .25), (.55, .42, .3), 4, abierta=True, golpe=.035); [bot_pet(M, (-.75 + i * .1, -.05 + (i % 2) * .12, .27), R.choice(("pet", "pet_verde")), etq=None) for i in range(4)]; lata(M, (.0, -.14, .25)); lata(M, (.02, .1, .25), etq="papel"); lata(M, (.0, -.14, .44), .06, .12, etq=None); M.caja((.3, -.2, .25), (.85, .1, .45), "pintura_azul", ch=.012, bd=.8); M.caja((.29, -.21, .4), (.86, .11, .415), "acero"); M.tubo([(.45, -.05, .45), (.45, -.05, .52), (.7, -.05, .52), (.7, -.05, .45)], .01, "acero", 7, codo=.02); [M.caja((-.3 + i * .015, .12 + i * .03, .25 + i * .021), (.9 - i * .11, .2 + i * .03, .27 + i * .021), R.choice(("madera", "contrachapado", "osb"))) for i in range(5)]
        with M.en((0, 0, top)):
            # tapete de corte donde se apoya el cohete
            M.caja((-.36, -.25, 0), (.36, .25, .003), "epoxi_azul", bd=.2); [M.caja((-.34 + i * .068, -.23, .003), (-.3385 + i * .068, .23, .0034), "linea_blanca", sin="zxXyY") for i in range(11)]; [M.caja((-.34, -.23 + i * .0657, .003), (.34, -.2285 + i * .0657, .0034), "linea_blanca", sin="zxXyY") for i in range(8)]; M.eng("base", (0, 0, .0035)); M.calco("saltado_1", (.22, .12, .0036), (0, 0, 1), .16)
            for n_, x, y, t, g in (("salpicadura_blanca", -.62, .12, .22, 0), ("salpicadura_roja", .55, -.2, .16, 40), ("salpicadura_azul", -.5, -.27, .13, 100), ("aceite_1", .98, -.1, .3, 0), ("quemadura_0", .86, .1, .13, 0), ("quemadura_1", .72, -.02, .07, 0), ("humedad_0", -.95, .22, .3, 60), ("marcador_0", .5, .33, .045, 4), ("humedad_1", .48, .02, .12, 0)): M.calco(n_, (x, y, 0), (0, 0, 1), t, g, sep=.0012)
            morsa(M, (-1.0, -.22, 0), 0, 1.15); lampara_brazo(M, (.62, .4, 0), (-.1, -.26, .62))
            # estacion de soldado
            M.caja((.86, .14, 0), (1.04, .34, .1), "plastico_azul", ch=.012); M.cil((.91, .139, .05), (.91, .125, .05), .016, "plastico_negro", 12); M.caja((.95, .137, .035), (1.02, .141, .07), "pantalla"); M.torno([(.03, 0), (.03, .008), (.012, .012), (.012, .06)], "acero", 12, c=(.78, .22, 0)); [M.toro((.78, .22 - i * .008, .06 + i * .006), .017 - i * .0008, .0018, "acero", 10, 4, eje=(0, -1, .7)) for i in range(9)]; M.cil((.78, .24, .045), (.78, .13, .115), .004, "acero", 6); M.cil((.78, .13, .115), (.78, .03, .18), .011, "plastico_azul", 9); M.tubo([(.78, .03, .18), (.78, -.02, .16), (.9, .02, .01), (1.0, .1, .01), (.96, .14, .03)], .004, "goma", 5, codo=.04); M.torno([(.028, 0), (.028, .004), (.014, .005), (.014, .035), (.028, .036), (.028, .04)], "plastico_blanco", 12, c=(.9, -.08, 0)); M.cil((.9, -.08, .005), (.9, -.08, .035), .022, "acero", 12, tapas="")
            M.caja((.7, -.38, 0), (.79, -.22, .035), "plastico_amarillo", ch=.008); M.caja((.712, -.3, .034), (.778, -.235, .0365), "plastico_gris"); M.cil((.745, -.34, .034), (.745, -.34, .042), .018, "plastico_negro", 12); M.tubo([(.73, -.38, .02), (.73, -.45, .012), (.6, -.4, .006), (.55, -.3, .006)], .003, "goma_roja", 5, codo=.03)
            M.caja((-.62, .28, 0), (-.05, .32, .002), "aluminio"); M.barra((-.48, -.06, .005), (-.44, .1, .005), .0042, "pintura_amarilla", 6); M.torno([(0, 0), (.021, 0), (.021, .09), (.008, .105), (.004, .13), (0, .13)], "plastico_blanco", 12, c=(-.72, .3, 0)); rollo(M, (-.55, -.14, 0)); rollo(M, (-.6, -.03, 0), .045, .034, .02, "carton_pintado"); bot_pet(M, (-.86, .05, 0), "pet", etq=None, acostada=True, rz=60); M.torno([(.034, 0), (.034, .1), (.032, .1), (.032, .01), (0, .01)], "aluminio", 14, c=(-.78, .16, 0)); [M.barra((-.78 + R.uniform(-.015, .015), .16 + R.uniform(-.015, .015), .02), (-.78 + R.uniform(-.045, .045), .16 + R.uniform(-.045, .045), R.uniform(.14, .18)), .0036, R.choice(("pintura_amarilla", "plastico_rojo", "madera", "plastico_azul")), 6) for _ in range(6)]
            trapo(M, (-.38, -.33, 0), (.3, .2), .035, 25, "tela_gris")
    # --- mesada del fondo
    y1, y0 = D, 2.62
    with M.gasto(.7):
        M.caja((-1.95, y0, .86), (2.25, y1, .9), "contrachapado", ch=.004); M.caja((-1.9, y0 + .04, .1), (2.2, y1, .86), "pintura_vieja"); M.caja((-1.88, y0 + .07, 0), (2.18, y1, .1), "pintura_negra", sin="Z"); M.col((-1.95, y0, 0), (2.25, y1, .9))
        for i in range(5):
            x = -1.88 + i * .82; 
            if i in (0, 2, 4): M.caja((x, y0 + .02, .13), (x + .79, y0 + .042, .84), "pintura_crema" if i != 2 else "pintura_vieja", ch=.004); M.caja((x + .7, y0 - .005, .6), (x + .72, y0 + .02, .72), "acero")
            else: [(M.caja((x, y0 + (.02 if (i, j) != (1, 1) else -.03), .13 + j * .24), (x + .79, y0 + .042, .35 + j * .24), "pintura_crema", ch=.004), M.caja((x + .33, y0 - (.005 if (i, j) != (1, 1) else .055), .25 + j * .24), (x + .46, y0 + (.02 if (i, j) != (1, 1) else -.03), .265 + j * .24), "acero")) for j in range(3)]
    for n_, x, z, t in (("rasponazo_1", -.6, .45, .12), ("oxido_chorreado_2", 1.9, .5, .3), ("mano", .35, .62, .16)): M.calco(n_, (x, y0 + .019, z), (0, -1, 0), t)
    with M.en((0, D, 0)):  # tablero, pizarron, almanaque
        with M.en((.35, 0, 1.12)):
            tablero_perforado(M, 2.4, 1.15)
            for t, x, z, e, m in [("martillo", -1.08, 1.0, 1, None), ("maza", -.93, 1.0, 1, None), ("serrucho", -.72, .98, 1.05, None), ("arco", -.5, 1.0, 1, None)] + [("llave", -.36 + i * .05, 1.02, .75 + i * .1, None) for i in range(7)] + [("dest", .08 + i * .055, 1.0, .85 + (i % 3) * .12, ("plastico_rojo", "plastico_amarillo", "plastico_azul", "plastico_rojo", "plastico_negro")[i]) for i in range(5)] + [("pinza", .42, 1.04, 1.05, None), ("pinza", .52, 1.04, .95, "plastico_azul"), ("inglesa", .62, 1.04, 1.1, None), ("tijera", .74, 1.04, 1.1, None), ("escuadra", .86, 1.05, 1, None), ("prensa", 1.09, 1.05, 1, None), ("nivel", -.8, .4, 1.1, None), ("cinta", -.42, .5, 1, None), ("cinta", -.3, .5, 1, "cinta_aislante"), ("cinta", -.19, .5, .8, "carton_pintado"), ("metro", -.02, .52, 1, None), ("embudo", .16, .56, 1, None), ("regla", 1.17, .98, 1, None), ("prensa", .36, .6, 1.05, None), ("prensa", .52, .6, 1.05, None), ("tijera", .7, .55, 1.3, "plastico_negro"), ("inglesa", .8, .52, .8, None)]: herramienta(M, t, x, z - .02 - .012, e, m)
            M.tubo([(-1.13, -.03, .3), (-1.13, -.05, .08), (-.5, -.05, .08), (-.5, -.03, .3)], .004, "acero", 5); manguera(M, (-.98, -.04, .3), .09, 4, .005, "plastico_naranja", (0, -1, 0)); [M.calco(n_, (x, -.0228, z), (0, -1, 0), t, g) for n_, x, z, t, g in (("cinta_1", -.62, .7, .05, 3), ("marcador_2", .98, .2, .08, 0), ("peg_club", .95, .4, .13, -4), ("humedad_0", -.2, .2, .2, 0), ("peg_huella", -.45, .15, .1, 12))]
        with M.en((-2.35, 0, 1.12)):  # pizarron
            M.caja((-.72, -.014, 0), (.72, 0, 1.0), "grafito"); [M.caja(a, b, "madera", ch=.004) for a, b in (((-.76, -.03, -.04), (.76, 0, 0)), ((-.76, -.03, 1.0), (.76, 0, 1.04)), ((-.76, -.03, 0), (-.72, 0, 1.0)), ((.72, -.03, 0), (.76, 0, 1.0)))]; M.caja((-.7, -.09, -.05), (.7, -.03, -.035), "madera"); M.caja((.3, -.085, -.035), (.42, -.045, -.0), "madera_vieja", ch=.004); [M.barra((-.4 + i * .1, -.06, -.029), (-.34 + i * .1, -.055 - i * .004, -.029), .005, "papel", 6) for i in range(4)]
            M.calco("polvo_gris", (.05, -.0145, .5), (0, -1, 0), .95, sep=.0006); M.calco("pizarra", (.18, -.0145, .75), (0, -1, 0), .29, 1.5, sep=.0014); tz = lambda P, w=.005: [M.cuad((a[0] - nx, -.0162, a[1] - nz), (b[0] - nx, -.0162, b[1] - nz), (b[0] + nx, -.0162, b[1] + nz), (a[0] + nx, -.0162, a[1] + nz), "papel", n=(0, -1, 0)) for a, b in zip(P[:-1], P[1:]) for L in (math.hypot(b[0] - a[0], b[1] - a[1]) or 1,) for nx, nz in ((-(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2),)]
            tz([(-.5, .3), (-.5, .62), (-.48, .72), (-.45, .79), (-.42, .72), (-.4, .62), (-.4, .3), (-.5, .3)]); tz([(-.5, .42), (-.57, .28), (-.5, .31)]); tz([(-.4, .42), (-.33, .28), (-.4, .31)]); tz([(-.48, .3), (-.49, .26), (-.41, .26), (-.42, .3)]); tz([(-.5, .6), (-.4, .6)], .004); tz([(-.5, .5), (-.47, .515), (-.43, .495), (-.4, .51)], .004); [tz([(-.47 + i * .02, .24), (-.475 + i * .022, .16)], .004) for i in range(4)]; tz([(-.62, .28), (-.62, .79)], .003); tz([(-.635, .28), (-.605, .28)], .003); tz([(-.635, .79), (-.605, .79)], .003); tz([(-.16 + .7 * t, .12 + 1.36 * t * (1 - t)) for t in np.linspace(0, 1, 15)], .005); tz([(-.18, .115), (.6, .115)], .004); tz([(.19, .12), (.19, .45)], .003)
        with M.en((1.88, 0, 1.35)):  # almanaque
            M.caja((-.17, -.004, 0), (.17, 0, .5), "papel", sin="Y"); M.caja((-.165, -.0045, .27), (.165, -.004, .49), "epoxi_azul", sin="Y"); M.calco("peg_planeta", (.03, -.005, .39), (0, -1, 0), .12); M.calco("peg_cohete", (-.09, -.005, .37), (0, -1, 0), .15, -25); M.caja((-.17, -.012, .49), (.17, 0, .505), "acero"); [M.caja((-.15, -.0046, .03 + i * .04), (.15, -.0041, .0315 + i * .04), "pintura_negra", sin="Y") for i in range(6)]; [M.caja((-.15 + i * .0429, -.0046, .03), (-.1488 + i * .0429, -.0041, .23), "pintura_negra", sin="Y") for i in range(8)]
            for k in range(17): x, z = -.1285 + (k % 7) * .0429, .21 - (k // 7) * .04; [M.cuad((x - .011, -.005, z - s * .011), (x - .009, -.005, z - s * .013), (x + .011, -.005, z + s * .011), (x + .009, -.005, z + s * .013), "linea_roja", n=(0, -1, 0)) for s in (-1, 1)]
        M.calco("peg_espacio", (.35, -.0, 2.42), (0, -1, 0), .13, 1); M.calco("prohibido_fumar", (2.55, 0, 1.95), (0, -1, 0), .16, -1); matafuego(M, (3.2, 0, .95), cartel=False)
        # caja de luz y canos
        M.caja((2.36, -.09, 1.42), (2.68, 0, 1.82), "pintura_gris", ch=.008); M.caja((2.385, -.1, 1.45), (2.655, -.088, 1.79), "pintura_gris", ch=.004); M.calco("alto_voltaje", (2.52, -.101, 1.64), (0, -1, 0), .14); M.tubo([(2.52, -.03, 1.82), (2.52, -.03, 2.86)], .013, "galvanizado", 7); M.tubo([(2.36, -.03, 1.5), (2.3, -.03, 1.5), (2.3, -.03, 1.0)], .01, "galvanizado", 7, codo=.04)
        for x in (-1.5, .1, 1.5, 2.3): M.caja((x - .06, -.03, .97), (x + .06, 0, 1.05), "plastico_blanco", ch=.006); [M.caja((x + q - .012, -.0325, .99), (x + q + .012, -.03, 1.03), "plastico_negro", sin="Y") for q in (-.03, .03)]
    with M.en((0, 2.94, .9)):  # sobre la mesada
        # taladro de banco
        M.caja((-1.86, -.15, 0), (-1.58, .2, .03), "pintura_verde", ch=.006); M.cil((-1.72, .1, .03), (-1.72, .1, .72), .03, "acero", 14); M.caja((-1.81, -.13, .24), (-1.63, .05, .26), "acero", ch=.004); M.caja((-1.8, -.16, .56), (-1.64, .22, .74), "pintura_verde", ch=.03); M.cil((-1.72, -.07, .56), (-1.72, -.07, .42), .022, "acero", 12); M.cil((-1.72, -.07, .42), (-1.72, -.07, .37), .018, "acero_oscuro", 10, r1=.01); M.cil((-1.72, -.07, .37), (-1.72, -.07, .3), .004, "acero", 6); M.cil((-1.64, -.05, .6), (-1.6, -.05, .6), .02, "acero", 10); [M.barra((-1.61, -.05, .6), (-1.6, -.05 + .15 * math.cos(a), .6 + .15 * math.sin(a)), .006, "acero", 6) for a in (.4, 2.5, 4.6)]; M.cil((-1.72, .16, .6), (-1.72, .16, .84), .06, "pintura_gris_osc", 16)
        # notebook vieja con el simulador
        M.caja((-.42, -.2, 0), (-.06, .06, .02), "plastico_negro", ch=.004); M.caja((-.4, -.09, .0202), (-.08, .03, .022), "plastico_gris", sin="z")
        with M.en((-.24, .06, .02), rx=-14): M.caja((-.18, 0, 0), (.18, .012, .245), "plastico_negro", ch=.004); M.caja((-.165, -.001, .018), (.165, .0, .23), "pantalla", sin="Y"); [M.caja((-.15, -.0016, .05 + i * .03), (-.15 + R.uniform(.05, .13), -.001, .056 + i * .03), "luz_fria", sin="Y") for i in range(5)]; M.tubo([(.0 + .14 * t, -.002, .04 + .55 * t * (1 - t)) for t in np.linspace(0, 1, 9)], .0015, "led_ambar", 4)
        for i in range(9): frasco(M, (.35 + i * .088, .16 + (i % 2) * .02, 0), R.uniform(.033, .04), R.uniform(.09, .13), R.choice(("acero", "laton", "acero_oscuro", "cobre", "plastico_rojo")), R.choice(("aluminio", "plastico_rojo", "laton")))
        M.caja((.2, -.18, 0), (.46, .0, .15), "plastico_gris", ch=.02); M.cil((.27, -.18, .08), (.27, -.186, .08), .05, "plastico_negro", 16); M.caja((.34, -.183, .1), (.44, -.18, .13), "pantalla"); M.barra((.44, -.02, .15), (.62, .05, .55), .003, "acero", 5); [M.cil((.36 + i * .035, -.18, .05), (.36 + i * .035, -.19, .05), .01, "acero", 8) for i in range(3)]
        M.caja((1.2, -.2, 0), (1.5, .02, .012), "carton"); [M.cil((1.24 + i * .035, -.15 + (i % 3) * .06, .012), (1.24 + i * .035, -.15 + (i % 3) * .06, .08), .009, "carton_pintado", 8) for i in range(7)]; M.cil((1.7, .0, .14), (1.7, .0, .0), .05, "pintura_gris_osc", 14); M.cil((1.58, 0, .14), (1.82, 0, .14), .05, "pintura_gris_osc", 14); [M.cil((x, 0, .14), (x + .025, 0, .14), .075, "hormigon_arido", 18) for x in (1.53, 1.845)]; carton(M, (2.02, .1, 0), (.3, .3, .24), 8, golpe=.02); carton(M, (2.04, .1, .24), (.24, .2, .12), -12, golpe=.015); trapo(M, (.82, -.12, 0), (.34, .26), .045, -12, "tela_naranja")
    # --- pared izquierda: estante combado, puerta a la casa, carro
    with M.en((-W, 1.75, 0), rz=90):
        w, d, zs = 1.9, .42, (.12, .62, 1.1, 1.58, 2.02)
        for x in (-w / 2, w / 2):
            for y in (-.02, -d): M.vigaL((x, y, 0), (x, y, 2.05), .04 * (1 if x < 0 else 1), "galvanizado", (0, 1 if y < -.1 else -1, 0), .003); 
        for j, z in enumerate(zs):
            f = (.004, .03, .018, .035, .01)[j]; S = lambda x: -f * (1 - (2 * x / w) ** 2); X = np.linspace(-w / 2, w / 2, 9); M.loft([[(x, 0, z + S(x)), (x, -d, z + S(x)), (x, -d - .002, z - .035 + S(x)), (x, 0, z - .035 + S(x))] for x in X], "galvanizado" if j != 3 else "osb", liso=20, tapas=(True, True), bd=.6); z += .001; q = lambda x, y: (x, y, z + S(x))
            if j == 0: tacho_ch = [lata(M, q(-.8 + i * .2, -.2), .085, .19, etq=R.choice(("etiqueta", "papel", "epoxi_azul", None))) for i in range(4)]; carton(M, q(.25, -.2), (.5, .36, .34), 3, golpe=.03); M.caja((.56, -.4, z + S(.7)), (.9, -.06, z + .3), "plastico_azul", ch=.02)
            elif j == 1: [bot_pet(M, q(-.86 + (i % 8) * .115, -.12 - (i // 8) * .13), R.choice(("pet", "pet", "pet_verde", "pet_azul")), R.choice(("plastico_azul", "plastico_rojo", "plastico_blanco")), R.choice(("etiqueta", "papel", None, None)), R.choice((.33, .33, .28))) for i in range(15)]; carton(M, q(.45, -.2), (.55, .38, .26), -4, golpe=.03); [bot_pet(M, (.84, -.12 - i * .12, z), "pet", etq=None) for i in range(3)]
            elif j == 2: [frasco(M, q(-.85 + i * .095, -.1 - (i % 3) * .11), .042, .11, R.choice(("acero", "laton", "cobre", "plastico_verde", "plastico_rojo"))) for i in range(9)]; [M.caja((.1 + i * .27, -.38, z + S(.2)), (.35 + i * .27, -.05, z + .15 + S(.2)), m_, ch=.012) for i, m_ in enumerate(("plastico_rojo", "plastico_amarillo", "plastico_azul"))]; [M.calco("cinta_%d" % (i * 2), (.225 + i * .27, -.381, z + .07), (0, -1, 0), .035) for i in range(3)]
            elif j == 3: carton(M, q(-.6, -.2), (.6, .4, .3), 2, abierta=True, golpe=.04); M.tubo([(-.66, -.15, z), (-.62, -.17, z + .52)], .02, "plastico_blanco", 8); M.tubo([(-.55, -.2, z), (-.5, -.24, z + .45)], .02, "plastico_blanco", 8); lata(M, q(-.1, -.2), .11, .24, etq="papel"); lata(M, q(.16, -.2), .075, .12, etq="etiqueta"); M.caja((.35, -.36, z - .005), (.85, -.08, z + .28), "carton", ch=.004, bd=.7); M.calco("peg_club", (.6, -.361, z + .15), (0, -1, 0), .12)
            else:  # el primer cohete de agua, de recuerdo
                with M.en(q(-.55, -.2), rz=8): 
                    with M.en((0, 0, .06), ry=90): bot_pet(M, (0, 0, -.1), "pet", None or "plastico_rojo", "carton_pintado", .33); M.torno([(.054, -.1), (.035, -.18), (.012, -.23), (0, -.235)][::-1], "carton_pintado", 14); [M.poli3([(0, .053, .1), (0, .053, .2), (0, .14, .27), (0, .14, .19)], "carton") or M.poli3([(.002, .053, .1), (.002, .14, .19), (.002, .14, .27), (.002, .053, .2)], "carton") for _ in (0,)]; [M.viga((.053 * math.cos(a), .053 * math.sin(a), .15), (.12 * math.cos(a), .12 * math.sin(a), .23), .004, .09, "carton", (0, 0, 1)) for a in (.5, 2.6, 4.7)]
                manguera(M, (.05, -.2, z), .15, 6, .009, "plastico_verde"); M.caja((.4, -.38, z), (.85, -.05, z + .22), "plastico_negro", ch=.02); M.caja((.39, -.39, z + .2), (.86, -.04, z + .225), "plastico_amarillo", ch=.006)
        M.col((-w / 2, -d, 0), (w / 2, 0, 2.05))
    puerta(M, (-W, -.68, 0), 90, .86, 2.05, "pintura_vieja", "madera", antipanico=False, izq=True); M.calco("peg_casa", (-W + .051, -.68, 1.62), (1, 0, 0), .13, 2); M.caja((-W, .0, 1.2), (-W + .012, .08, 1.32), "plastico_blanco", ch=.004); M.caja((-W + .012, .02, 1.235), (-W + .02, .06, 1.285), "plastico_blanco"); M.caja((-W + .02, -1.1, .004), (-W + .55, -.26, .016), "goma", ch=.004)
    with M.en((-W + .03, -2.0, 0), rz=90): cajonera(M); M.col((-.4, -.6, 0), (.45, 0, .97)); [M.calco(n_, (x, -.4745, z), (0, -1, 0), t, g) for n_, x, z, t, g in (("peg_rayo", -.2, .3, .12, 8), ("peg_calavera", .1, .34, .1, -12), ("peg_turbo", .22, .22, .06, 0), ("peg_marte", .0, .87, .04, 1))]; M.caja((-.2, -.33, .95), (.24, -.1, 1.13), "pintura_roja", ch=.012); M.tubo([(-.1, -.215, 1.13), (-.1, -.215, 1.19), (.14, -.215, 1.19), (.14, -.215, 1.13)], .01, "acero", 7, codo=.02)
    neumatico(M, (-3.2, -2.86, .1), .31, .19); neumatico(M, (-3.17, -2.84, .295), .31, .19); neumatico(M, (-2.7, -3.06, .3), .3, .18, (0, 1, .35)) if False else None; M.col((-3.5, -3.2, 0), (-2.86, -2.5, .4))
    # --- pared derecha: bici, jardin, compresor
    with M.en((W - .16, -1.75, 1.05), rz=-90): bicicleta(M)
    for y in (-1.25, -2.25): M.tubo([(W, y, 1.86), (W - .2, y, 1.86), (W - .24, y, 1.92)], .008, "acero", 6); M.caja((W - .012, y - .03, 1.8), (W, y + .03, 1.95), "acero")
    M.col((W - .35, -2.75, 1.0), (W, -.75, 2.2))
    with M.en((3.05, 2.55, 0), rz=-60): compresor(M); M.col((-.45, -.25, 0), (.45, .25, .85))
    manguera(M, (W - .03, 2.35, 1.75), .17, 7, .008, "plastico_naranja", (-1, 0, 0)); M.cil((W, 2.35, 1.9), (W - .1, 2.35, 1.9), .012, "acero", 6)
    with M.gasto(.7):
        for i, (y, t) in enumerate(((.42, "pala"), (.2, "rastrillo"), (-.02, "escoba"))):
            a, b = np.array((W - .28 - i * .03, y, .02)), np.array((W - .04, y + .06, 1.55)); M.barra(a + (b - a) * .15, b, .014, "madera" if i != 2 else "plastico_rojo", 8)
            if t == "pala": M.loft([[(a[0] + (b[0] - a[0]) * k + c * .03, y + w_ * s, .02 + 1.53 * k) for s, c in ((-1, 0), (-.5, .6), (0, .8), (.5, .6), (1, 0))] for k, w_ in ((0, .015), (.06, .09), (.17, .1), (.18, .04), (.24, .016))], "acero", cerrado=False, liso=60); M.loft([[(a[0] + (b[0] - a[0]) * k + c * .03 - .002, y + w_ * s, .02 + 1.53 * k) for s, c in ((1, 0), (.5, .6), (0, .8), (-.5, .6), (-1, 0))] for k, w_ in ((0, .015), (.06, .09), (.17, .1), (.18, .04), (.24, .016))], "acero", cerrado=False, liso=60)
            elif t == "rastrillo": M.viga(a + (0, -.2, .06), a + (0, .2, .06), .02, .02, "pintura_verde"); [M.barra(a + (0, -.19 + j * .038, .06), a + (-.05, -.19 + j * .038, 0), .003, "pintura_verde", 4) for j in range(11)]; M.barra(a + (0, 0, .06), a + (b - a) * .17, .012, "pintura_verde", 6)
            else: M.loft([[(a[0] + s * .02 * k2, y + t_ * w_, z_) for s, t_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z_, w_, k2 in ((0, .16, 1.6), (.12, .13, 1.2), (.2, .1, 1), (.24, .03, .6))], "plastico_amarillo", tapas=(True, True), liso=20)
    with M.en((3.1, .95, 0)): M.torno([(0, 0), (.12, 0), (.15, .28), (.158, .29), (.145, .285), (.115, .02), (0, .02)], "plastico_negro", 18, arista=40); M.toro((0, 0, .27), .15, .003, "acero", 16, 4, eje=(.8, 0, .6), ang=(0, 180)); M.calco_cil("salpicadura_blanca", .142, 200, .2, .12)
    M.col((2.95, .8, 0), (3.25, 1.1, .3)); tacho(M, (3.2, -2.9, 0), "pintura_vieja", tapa=False, r=.26, h=.7); M.col((2.93, -3.16, 0), (3.46, -2.64, .7)); [M.barra((3.2 + x, -2.9 + y, .1), (3.2 + x * 1.8, -2.9 + y * 1.8, h_), r_, m_, 7) for x, y, h_, r_, m_ in ((.05, .06, 1.2, .012, "madera"), (-.06, .02, 1.05, .02, "plastico_blanco"), (.0, -.09, .95, .01, "acero"), (-.04, -.05, 1.1, .025, "carton"))]
    # banqueta, inflador y base de lanzamiento de agua
    with M.en((-.75, -.35, 0), rz=20): M.cil((0, 0, .6), (0, 0, .64), .17, "madera", 18); [M.barra((.1 * math.cos(a), .1 * math.sin(a), .6), (.2 * math.cos(a), .2 * math.sin(a), 0), .014, "pintura_vieja", 8) for a in np.arange(4) * TAU / 4 + .78]; [M.toro((0, 0, z), .1 + (.6 - z) * .165, .008, "acero", 16, 5) for z in (.2,)]; M.calco("salpicadura_azul", (.03, 0, .64), (0, 0, 1), .15); M.col((-.18, -.18, 0), (.18, .18, .64))
    with M.en((1.75, -.1, 0), rz=-25): M.caja((-.1, -.05, 0), (.1, .05, .02), "acero_oscuro", ch=.004); M.cil((0, 0, .02), (0, 0, .5), .02, "pintura_azul", 12); M.barra((0, 0, .5), (0, 0, .62), .006, "acero", 6); M.barra((-.12, 0, .62), (.12, 0, .62), .014, "madera", 8); M.tubo([(.02, 0, .04), (.15, .05, .02), (.4, -.1, .01), (.55, .1, .01), (.8, .15, .01)], .007, "goma", 6, codo=.08); manometro(M, (.0, -.03, .1), r=.022)
    with M.en((2.65, .1, 0), rz=-25):
        for a, b in (((-.25, -.2, .03), (.25, -.2, .03)), ((-.25, .2, .03), (.25, .2, .03)), ((0, -.2, .03), (0, .2, .03))): M.barra(a, b, .016, "plastico_blanco", 8)
        M.barra((0, 0, .03), (0, 0, .34), .012, "plastico_blanco", 8); M.cil((0, 0, .1), (0, 0, .16), .03, "plastico_blanco", 12); [M.barra((.022 * math.cos(a), .022 * math.sin(a), .12), (.03 * math.cos(a), .03 * math.sin(a), .24), .004, "plastico_negro", 4) for a in np.arange(8) * TAU / 8]; M.toro((0, 0, .2), .031, .004, "cinta_plata", 12, 4)
    # luces, cable alargue
    tubo_luz(M, (0, .62, H - .19), 1.5, 0, .02); tubo_luz(M, (.35, 2.45, H - .19), 1.5, 0, .02, un_tubo=True); M.tubo([(-2.6, 1.5, H - .19), (-2.6, 1.5, H - .45)], .004, "goma", 5); M.cil((-2.6, 1.5, H - .45), (-2.6, 1.5, H - .52), .02, "plastico_negro", 10); M.esfera((-2.6, 1.5, H - .56), .035, "luz_calida", 12); M.luz((-2.6, 1.5, H - .6), (0, 0, -1), .1)
    M.tubo([(1.5, D - .03, 1.0), (1.5, D - .08, .95), (1.55, 2.58, .88), (1.6, 2.5, .3), (1.55, 2.3, .012), (1.3, 1.6, .01), (1.45, 1.15, .01), (1.17, .9, .02), (1.13, .9, .8), (1.05, .86, .94)], .0055, "plastico_naranja", 6, codo=.12); [M.caja((1.33 - .04, y - .03, .004), (1.33 + .14, y + .03, .015), "cinta_plata") for y in (1.75,)]; cable(M, (-.6, .62, H - .2), (-3.5, .3, H - .25), .12, .006, "goma"); cable(M, (-3.58, .3, H - .25), (-3.58, .04, 1.32), 0, .008, "plastico_blanco", 3)
    # colgados del techo: tablas y un paracaidas secandose
    for i in range(4): M.caja((-3.3 + i * .13, .1, H - .215 - (i % 2) * .02), (-3.2 + i * .13, 3.0, H - .195 - (i % 2) * .02), R.choice(("madera", "madera_vieja")))
    [M.caja((-3.4, y - .02, H - .24), (-2.7, y + .02, H - .22), "acero") for y in (.5, 2.4)]

# ================================================================= taller: nave de 36 x 24 x 18 m
def torno_mecanico(M):
    """Torno paralelo de 3 m; fondo en y=0, frente -Y."""
    m = "pintura_verde"; M.caja((-1.5, -.75, 0), (-.7, -.15, .72), m, ch=.02, bd=.6); M.caja((.9, -.7, 0), (1.45, -.2, .72), m, ch=.02, bd=.6); M.caja((-.7, -.62, .45), (.9, -.28, .72), m); M.caja((-1.5, -.78, .06), (1.5, -.12, .1), "pintura_gris_osc"); M.caja((-1.45, -.7, .72), (1.45, -.22, .95), "acero_oscuro", ch=.01)
    for y in (-.64, -.28): M.extru([(-.03, 0), (.03, 0), (.0, .03)], (-.75, y, .95), (1.42, y, .95), "acero", tapas=True)
    M.caja((-1.5, -.78, .9), (-.78, -.12, 1.45), m, ch=.03, bd=.6); M.caja((-1.44, -.8, 1.2), (-.84, -.78, 1.4), "pintura_gris"); [M.cil((-1.36 + i * .15, -.8, 1.3), (-1.36 + i * .15, -.85, 1.3), .035, "plastico_negro", 10) for i in range(4)]; [M.barra((-1.36 + i * .15, -.84, 1.3), (-1.36 + i * .15 + .05, -.86, 1.36), .008, "acero", 5) for i in range(4)]
    M.cil((-.78, -.46, 1.2), (-.68, -.46, 1.2), .16, "acero", 24); [M.caja((-.69, -.03, .05), (-.62, .03, .14), "acero_oscuro") for _ in ()]
    for k in range(3):
        with M.en((-.68, -.46, 1.2), rx=k * 120 + 15): M.caja((0, -.03, .035), (.06, .03, .14), "acero_oscuro")
    M.cil((-.66, -.46, 1.2), (.1, -.46, 1.2), .05, "aluminio", 16); M.cil((.1, -.46, 1.2), (.55, -.46, 1.2), .032, "acero", 12); M.cil((.55, -.46, 1.2), (.66, -.46, 1.2), .032, "acero", 12, r1=.03); M.caja((.62, -.58, .96), (1.0, -.34, 1.3), m, ch=.03); M.cil((1.0, -.46, 1.2), (1.1, -.46, 1.2), .06, "acero", 14); M.toro((1.12, -.46, 1.2), .11, .011, "acero", 18, 6, eje=(1, 0, 0)); M.barra((1.12, -.46, 1.09), (1.12, -.46, 1.31), .009, "acero", 5)
    M.caja((-.25, -.86, .72), (.12, -.68, .96), m, ch=.015); M.caja((-.28, -.72, .97), (.15, -.2, 1.03), "acero"); M.caja((-.15, -.62, 1.03), (.03, -.3, 1.1), "acero_oscuro"); M.caja((-.11, -.56, 1.1), (-.01, -.4, 1.2), "acero_oscuro", ch=.008); M.barra((-.06, -.48, 1.2), (.06, -.62, 1.27), .009, "acero", 6); M.toro((-.06, -.89, .84), .09, .01, "acero", 16, 5, eje=(0, 1, 0)); M.barra((-.14, -.89, .84), (.02, -.89, .84), .008, "acero", 5); M.cil((-.06, -.86, .84), (-.06, -.9, .84), .02, "acero", 8)
    M.cil((-.78, -.8, .78), (1.4, -.8, .78), .012, "acero", 6); M.cil((-.78, -.8, .84), (1.4, -.8, .84), .016, "acero", 6); M.caja((-.75, -.82, .3), (.9, -.1, .34), "pintura_gris_osc"); M.caja((-.75, -.1, .72), (.95, -.07, 1.55), "pintura_vieja"); M.calco("aceite_1", (.1, -.46, .341), (0, 0, 1), .5); M.calco("negro_chorreado_0", (.3, -.1005, 1.2), (0, -1, 0), .6); M.calco("cuidado_caliente", (-1.1, -.7805, 1.1), (0, -1, 0), .1); [M.toro((.1 + R_ * .06, -.4 - R_ * .03, .36 + R_ * .01), .05, .012, "acero", 9, 4, eje=(R_ * .3, .5, 1)) for R_ in range(5)]
    M.tubo([(-1.2, -.4, 1.45), (-1.2, -.42, 1.75), (-.7, -.5, 1.85), (-.5, -.5, 1.7)], .012, "acero_oscuro", 6, codo=.06); M.cil((-.5, -.5, 1.7), (-.46, -.5, 1.6), .04, "pintura_gris", 10, r1=.065); M.col((-1.5, -.86, 0), (1.5, -.07, 1.5))
def cnc(M):
    """Centro de mecanizado cerrado; fondo en y=0."""
    m, g = "pintura_blanca", "pintura_azul"; M.caja((-1.5, -2.0, .12), (1.5, 0, 1.0), m, ch=.04, bd=.4); M.caja((-1.5, -1.75, 1.0), (1.5, 0, 2.45), m, ch=.04, bd=.4); M.caja((-1.45, -1.95, 0), (1.45, -.05, .13), "pintura_negra"); M.caja((-1.0, -1.98, 1.0), (.55, -1.74, 2.2), g, ch=.03, bd=.5); M.caja((-.86, -1.995, 1.18), (.4, -1.97, 2.05), "vidrio_oscuro", ch=.01); M.caja((-.24, -2.02, 1.0), (-.22, -1.98, 2.2), "aluminio"); M.caja((.36, -2.05, 1.3), (.4, -1.99, 1.85), "acero", ch=.008); M.caja((-1.505, -2.005, .8), (1.505, -1.99, .95), g)
    M.tubo([(1.3, -1.7, 2.2), (1.3, -2.1, 2.2), (1.3, -2.1, 2.0)], .03, "pintura_gris", 8, codo=.08)
    with M.en((1.3, -2.1, 1.6), rz=-18): M.caja((-.24, -.07, -.3), (.24, .07, .42), "pintura_gris", ch=.02); M.caja((-.19, -.074, .06), (.19, -.069, .36), "pantalla"); [M.caja((-.19 + (i % 6) * .066, -.08, -.02 - (i // 6) * .06), (-.145 + (i % 6) * .066, -.069, .02 - (i // 6) * .06), R_, bd=0) for i, R_ in enumerate(["plastico_negro", "plastico_gris", "plastico_blanco"] * 8)]; M.cil((.17, -.07, -.22), (.17, -.1, -.22), .025, "plastico_rojo", 12)
    M.cil((-1.15, -1.2, 2.45), (-1.15, -1.2, 2.6), .02, "acero", 8); [M.cil((-1.15, -1.2, 2.6 + i * .08), (-1.15, -1.2, 2.675 + i * .08), .04, q, 12) for i, q in enumerate(("led_verde", "plastico_amarillo", "plastico_rojo"))]; M.caja((-1.5, -1.9, .3), (-1.56, -.3, 1.7), g, ch=.015); M.caja((.4, -.5, 2.45), (1.2, -.05, 2.75), "pintura_gris", ch=.03); M.numero(3, (1.0, -1.7515, 2.3), (0, -1, 0), .16); M.calco("cuidado_caliente", (-.6, -2.0065, .6), (0, -1, 0), .13); M.calco("no_abrir", (-1.2, -1.7515, 1.6), (0, -1, 0), .1); M.calco("aceite_0", (0, -2.5, 0), (0, 0, 1), 1.1); M.calco("oxido_chorreado_0", (.9, -2.0015, .5), (0, -1, 0), .4); M.calco("mano", (.2, -1.9965, 1.6), (0, -1, 0), .2, 10); M.col((-1.56, -2.05, 0), (1.5, 0, 2.5))
def taladro_pie(M):
    m = "pintura_verde"; M.caja((-.28, -.6, 0), (.28, .05, .1), m, ch=.01); M.cil((0, -.05, .1), (0, -.05, 1.75), .06, "acero", 16); M.caja((-.24, -.62, .98), (.24, -.14, 1.03), "acero_oscuro", ch=.006); M.caja((-.07, -.2, .92), (.07, .0, 1.06), m, ch=.01); M.caja((-.15, -.62, 1.5), (.15, .22, 1.84), m, ch=.04); M.cil((0, -.42, 1.5), (0, -.42, 1.32), .032, "acero", 12); M.cil((0, -.42, 1.32), (0, -.42, 1.24), .03, "acero_oscuro", 12, r1=.014); M.cil((0, -.42, 1.24), (0, -.42, 1.1), .008, "acero", 6); M.cil((0, .12, 1.45), (0, .12, 1.95), .1, "pintura_gris_osc", 16); [M.barra((.15, -.4, 1.6), (.19, -.4 + .24 * math.cos(a), 1.6 + .24 * math.sin(a)), .01, "acero", 6) or M.esfera((.19, -.4 + .24 * math.cos(a), 1.6 + .24 * math.sin(a)), .022, "plastico_negro", 8) for a in (.6, 2.7, 4.8)]; M.calco("precaucion", (.1505, -.2, 1.7), (1, 0, 0), .1); M.col((-.28, -.62, 0), (.28, .22, 1.8))
def motor_en_carro(M, R=.62):
    """Motor cohete sobre carro de taller: tobera hacia +X, tuberias, turbobomba; muy usado."""
    zc = 1.35
    for x in (-1.3, 1.1):
        for y in (-.62, .62): M.cil((x - .05, y, .13), (x + .05, y, .13), .13, "goma", 16); M.caja((x - .07, y - .05, .2), (x + .07, y + .05, .36), "acero")
    for y in (-.62, .62): M.viga((-1.6, y, .42), (1.5, y, .42), .1, .12, "pintura_amarilla", cortes=.2)
    for x in (-1.55, -.5, .6, 1.45): M.viga((x, -.62, .42), (x, .62, .42), .1, .1, "pintura_amarilla")
    for x, r in ((-1.0, .3), (.15, .24)): [M.viga((x, sg * .6, .48), (x, sg * r * .8, zc - r * .7), .08, .08, "pintura_amarilla", (1, 0, 0)) for sg in (-1, 1)]; M.toro((x, 0, zc), r + .04, .035, "acero_oscuro", 24, 6, eje=(1, 0, 0))
    M.tubo([(-1.6, 0, .42), (-2.3, 0, .7)], .03, "pintura_amarilla", 8); M.barra((-2.3, -.2, .7), (-2.3, .2, .7), .022, "goma", 8)
    P = [(.21, -.95), (.21, -.35), (.19, -.22), (.12, -.05), (.115, 0), (.14, .08), (.24, .26), (.36, .52), (.47, .85), (.55, 1.2), (.6, 1.55)]; M.torno([(r, z) for r, z in P], "tobera_canales", 40, c=(0, 0, zc), eje=(1, 0, 0), arista=60); M.torno([(r - .012, z) for r, z in P[4:]][::-1], "tobera_cobre", 40, c=(0, 0, zc), eje=(1, 0, 0), arista=60); M.torno([(.588, 1.55), (.62, 1.55), (.62, 1.5), (.59, 1.48)][::-1], "inconel", 40, c=(0, 0, zc), eje=(1, 0, 0)); [M.toro((x, 0, zc), r, .012, "inconel", 32, 6, eje=(1, 0, 0)) for x, r in ((.26, .25), (.6, .4), (1.0, .515))]; M.toro((-.33, 0, zc), .25, .045, "inconel", 32, 8, eje=(1, 0, 0)); M.toro((1.44, 0, zc), .6, .04, "inconel", 36, 8, eje=(1, 0, 0))
    M.torno([(0, -1.25), (.09, -1.25), (.1, -1.1), (.24, -1.02), (.27, -.95), (.27, -.88), (.21, -.88)], "acero", 32, c=(0, 0, zc), eje=(1, 0, 0)); [M.cil((-.965, .25 * math.cos(a), zc + .25 * math.sin(a)), (-.86, .25 * math.cos(a), zc + .25 * math.sin(a)), .013, "acero_oscuro", 6) for a in np.arange(20) * TAU / 20]; M.cil((-1.5, 0, zc), (-1.25, 0, zc), .05, "titanio", 12)
    with M.en((-.55, -.42, zc + .12), rx=0): M.torno([(0, -.4), (.1, -.38), (.13, -.3), (.13, -.18), (.09, -.12), (.09, .02), (.16, .06), (.17, .2), (.1, .28), (0, .3)], ["acero"] * 3 + ["laton"] + ["acero"] * 5, 24, eje=(1, 0, 0)); M.toro((-.24, 0, 0), .14, .045, "acero", 24, 8, eje=(1, 0, 0)); M.toro((.13, 0, 0), .17, .05, "inconel", 24, 8, eje=(1, 0, 0))
    M.tubo([(-.79, -.42, zc + .28), (-.95, -.42, zc + .4), (-1.05, -.15, zc + .4), (-1.05, 0, zc + .22)], .045, "inox_usado", 12, codo=.12); M.tubo([(-.42, -.42, zc - .06), (-.4, -.42, zc - .3), (0, -.3, zc - .42), (1.44, -.35, zc - .52)], .035, "inox_usado", 10, codo=.12); M.tubo([(-.3, -.42, zc + .28), (.1, -.4, zc + .3), (.5, -.35, zc + .42), (.8, -.2, zc + .5)], [.06, .075, .09, .11], "hollin", 12, tapas=False); [M.tubo([(-.95, .15 * q, zc + .2), (-.7, .25 * q + .1, zc + .3), (-.2, .2 * q + .12, zc + .26), (.1, .12 * q + .1, zc + .16)], .009, "cobre", 6, codo=.06) for q in (-1, 0, 1, 1.8)]; M.caja((-.6, .28, zc - .1), (-.25, .45, zc + .2), "aluminio_negro", ch=.012); M.tubo([(-.4, .45, zc), (-.4, .6, zc - .3), (-.9, .62, .5)], .014, "goma", 6, codo=.1); M.calco("no_tocar", (-.42, .4505, zc + .05), (0, 1, 0), .06); M.calco("retirar", (1.0, -.5, zc + .28), (0, -.6, .8), .05); M.cil((-.2, .0, zc + .27), (-.2, 0, zc + .33), .06, "plastico_rojo", 12); M.calco("quemadura_0", (1.2, .0, zc + .565), (-.3, 0, 1), .3); M.col((-1.65, -.7, 0), (1.62, .7, zc + .6))
def tramo_en_cuna(M, R=1.5, L=5.0, m="pintura_blanca", mf="pintura_azul", abierto=True):
    """Tramo de cuerpo de cohete acostado a lo largo de X sobre cunas con rodillos; interior con larguerillos."""
    zc = R + .75; M.torno([(R, -L / 2), (R + .02, -L / 2 + .02), (R + .02, -L / 2 + .16), (R, -L / 2 + .18), (R, L * .18), (R, L / 2 - .18), (R + .02, L / 2 - .16), (R + .02, L / 2 - .02), (R, L / 2)], ["aluminio"] * 3 + [m, m] + ["aluminio"] * 3, 56, c=(0, 0, zc), eje=(1, 0, 0), arista=20); M.torno([(R - .03, L / 2), (R - .03, -L / 2)], "aluminio", 56, c=(0, 0, zc), eje=(1, 0, 0)); [M.torno([(R - .03, s_), (R, s_)][:: (-1 if s_ > 0 else 1)] if False else ([(R, s_), (R - .13, s_)] if s_ < 0 else [(R - .13, s_), (R, s_)])[::-1], "aluminio", 56, c=(0, 0, zc), eje=(1, 0, 0)) for s_ in (-L / 2, L / 2)]
    with M.hasta(1): [M.viga((-L / 2 + .05, (R - .05) * math.cos(a), zc + (R - .05) * math.sin(a)), (L / 2 - .05, (R - .05) * math.cos(a), zc + (R - .05) * math.sin(a)), .02, .05, "imprimacion", (0, math.cos(a), math.sin(a)), False) for a in np.arange(36) * TAU / 36]; [M.torno([(R - .03, x + .02), (R - .12, x + .02), (R - .12, x - .02), (R - .03, x - .02)], "imprimacion", 48, c=(0, 0, zc), eje=(1, 0, 0), arista=20) for x in np.linspace(-L / 2 + .8, L / 2 - .8, 4)]
    for x in (-L * .32, L * .32):
        for sg in (-1, 1): M.viga((x, sg * R * .98, .1), (x, sg * R * .98, .75), .14, .14, "pintura_naranja", (1, 0, 0)); M.viga((x, sg * R * .98, .7), (x, sg * R * .5, .48), .12, .1, "pintura_naranja", (1, 0, 0)); a = math.radians(38); q = np.array((x, sg * (R + .11) * math.sin(a), zc - (R + .11) * math.cos(a))); M.cil(q - (.16, 0, 0), q + (.16, 0, 0), .1, "goma", 18); M.viga((x, q[1], .2), (x, q[1], q[2]), .2, .06, "pintura_naranja", (1, 0, 0)); M.cil((x - .05, sg * R * .98, .1), (x + .05, sg * R * .98, .1), .1, "acero_oscuro", 14)
        M.viga((x, -R - .1, .2), (x, R + .1, .2), .16, .16, "pintura_naranja")
    M.viga((-L * .32, 0, .2), (L * .32, 0, .2), .14, .14, "pintura_naranja"); M.col((-L / 2, -R, 0), (L / 2, R, zc + R))
    with M.en((0, 0, zc), M=_marco((0, 0, zc), (1, 0, zc), (0, 0, 1))[0]): M.calco_cil("izar", R + .001, 180, L * .3, .28, 90); M.calco_cil("serie_2", R + .001, 170, -L * .25, .18, 90); M.calco_cil("negro_chorreado_0", R + .001, 200, 0, .8, 90); M.calco_cil("inspeccion", R + .001, 175, .4, .2, 90); M.calco_cil("rasponazo_1", R + .001, 168, 1.0, .25, 70)
def mesa_soldadura(M):
    M.caja((-1, -.6, .82), (1, .6, .86), "acero_oscuro", ch=.004, bd=.8); [M.caja((x - .04, y - .04, 0), (x + .04, y + .04, .82), "oxidado") for x in (-.9, .9) for y in (-.5, .5)]; M.caja((-.95, -.55, .2), (.95, .55, .23), "oxidado"); [M.calco("quemadura_%d" % i, (-.4 + i * .8, .1, .86), (0, 0, 1), .4) for i in (0, 1)]; [M.cil((x, y, .855), (x, y, .8605), .016, "hollin", 8) for x in np.linspace(-.8, .8, 9) for y in (-.4, 0, .4)]; M.tubo([(-.3, .1, .92), (.3, .1, .92), (.3, .4, .92)], .04, "inox_usado", 12, codo=.12); M.caja((-.35, 0, .86), (-.25, .2, .9), "acero"); M.vigaL((.4, -.5, .87), (.9, -.3, .87), .06, "oxidado")
    with M.en((.65, .3, .87), rx=-30): M.caja((-.12, -.02, 0), (.12, .1, .28), "plastico_negro", ch=.03); M.caja((-.055, -.03, .13), (.055, -.018, .2), "vidrio_oscuro")
    M.col((-1, -.6, 0), (1, .6, .86))
def soldadora(M):
    M.caja((-.22, -.4, .1), (.22, .4, .75), "pintura_roja", ch=.03, bd=.6); M.caja((-.2, -.41, .45), (.2, -.395, .7), "plastico_negro"); [M.cil((x, -.41, .52), (x, -.43, .52), .03, "plastico_gris", 10) for x in (-.1, .1)]; M.caja((-.07, -.413, .6), (.07, -.408, .66), "pantalla"); [M.cil((sx * .24, y, .1), (sx * .28, y, .1), .1, "goma", 14) for sx in (-1, 1) for y in (-.25, .25)]; garrafa(M, (0, .56, .12), "pintura_gris_osc", 1.35, .11, False); M.caja((-.18, .4, .08), (.18, .7, .12), "pintura_roja"); M.toro((0, .56, .95), .125, .008, "acero", 16, 4); manguera(M, (.23, .1, .5), .16, 5, .012, "goma", (1, 0, 0)); M.tubo([(.1, -.42, .3), (.3, -.7, .05), (.7, -.5, .02), (1.1, -.2, .02)], .013, "goma", 6, codo=.1); M.calco("alto_voltaje", (-.221, 0, .5), (-1, 0, 0), .14); M.col((-.28, -.4, 0), (.28, .7, .8))
def cortina(M, w=2.4, h=1.9, m="plastico_naranja"):
    """Biombo de soldadura con cortina ondulada."""
    for x in (-w / 2, w / 2): M.barra((x, 0, 0), (x, 0, h), .02, "pintura_gris", 8); M.barra((x, -.3, .03), (x, .3, .03), .02, "pintura_gris", 6)
    M.barra((-w / 2, 0, h), (w / 2, 0, h), .018, "pintura_gris", 8); X = np.linspace(-w / 2 + .03, w / 2 - .03, 27 if M.q == 0 else 9); f = lambda x, z: .035 * math.sin(x * 15 + .6 * math.sin(z * 2)) * (1.3 - .5 * z / h); [M.loft([[(x, f(x, z) + e, z) for z in ((.25, h * .4, h * .75, h - .03) if e == 0 else (h - .03, h * .75, h * .4, .25))] for x in X], m, cerrado=False, liso=80, bd=.1) for e in (0, .003)]; M.col((-w / 2, -.05, 0), (w / 2, .05, h))
def bidones_gas(M, n=5):
    """Bastidor con garrafas encadenadas; fondo en y=0."""
    w = n * .27 + .1; M.caja((-w / 2, -.4, .04), (w / 2, 0, .07), "chapa_diamante"); [M.viga((x, y, 0), (x, y, 1.25), .04, .04, "pintura_amarilla") for x in (-w / 2, w / 2) for y in (-.02, -.38)]; [M.viga((-w / 2, -.01, z), (w / 2, -.01, z), .04, .03, "pintura_amarilla", (0, 0, 1)) for z in (.6, 1.2)]; [garrafa(M, (-w / 2 + .2 + i * .27, -.18, .07), M.rnd.choice(("pintura_verde", "pintura_negra", "pintura_gris", "pintura_roja", "pintura_azul", "oxidado")), M.rnd.choice((1.45, 1.45, 1.25)), .11, M.rnd.random() < .6) for i in range(n)]; cable(M, (-w / 2, -.34, .95), (w / 2, -.34, .95), .1, .008, "acero", 10, 4); M.calco("no_tocar", (0, -.0255, 1.2), (0, -1, 0), .001) if False else None; M.col((-w / 2, -.42, 0), (w / 2, 0, 1.5))

def taller(M):
    W, D, H, HR = 18.0, 12.0, 16.4, 17.85; R = M.rnd; Ex = ("pintura_gris_osc", "acero_estructura")
    P = [-18, -12, -6, 0, 6, 12, 18]; pw, ph = 7.0, 12.5
    # --- piso
    M.plano("z", 1, 0, -W, -D, W, D, "epoxi_gris", 1.0); M.col((-W - .5, -D - 4, -.5), (W + .5, D + .5, 0)); M.plano("z", 1, 0, -9.5, -D - 4, 9.5, -D, "hormigon", 1.2); [M.plano("y", -1, -D - 4, -9.5, -.5, 9.5, 0, "hormigon"), M.plano("x", -1, -9.5, -D - 4, -.5, -D, 0, "hormigon"), M.plano("x", 1, 9.5, -D - 4, -.5, -D, 0, "hormigon")]
    with M.hasta(0): [M.caja((x - .006, -D, -.01), (x + .006, D, .0015), "hollin", sin="z", bd=0) for x in (-12, -6, 6, 12)]; [M.caja((-W, y - .006, -.01), (W, y + .006, .0015), "hollin", sin="z", bd=0) for y in (-6, 0, 6)]
    # --- muros: zocalo de bloques + chapa
    vb = [(x0, 8.6, x0 + 3.6, 11.0) for x0 in (-16.8, -10.8, -4.8, 1.2, 7.2, 13.2 - .2)]; vl = [(y0, 8.6, y0 + 4.0, 11.0) for y0 in (-10, -2, 6)]
    for lado in (-1, 1):
        yl = lado * (D + .15); hue = [(-pw, 0, pw, ph)] if lado < 0 else [(2.0, 0, 3.0, 2.15)]
        M.pared("y", yl - lado * .05, .4, -W, W, 0, 2.4, "bloque", "bloque", [(a, b, c, min(d, 2.4)) for a, b, c, d in hue], .8, canto="hormigon"); M.pared("y", yl, .3, -W, W, 2.4, H, "chapa_blanca", "chapa_azul", [(-pw, 2.4, pw, ph)] if lado < 0 else vb, 2.0, canto="pintura_gris")
        M.pared("x", lado * (W + .1), .4, -D - .35, D + .35, 0, 2.4, "bloque", "bloque", [], .8, canto="bloque"); M.pared("x", lado * (W + .15), .3, -D - .3, D + .3, 2.4, H, "chapa_blanca", "chapa_azul", vl, 2.0, canto="pintura_gris")
        for sg in (-1, 1): M.tri((lado * W, -D - .3, H), (lado * W, D + .3, H), (lado * W, 0, HR), "chapa_blanca", n=(-lado, 0, 0)) if sg > 0 else M.tri((lado * (W + .3), -D - .3, H), (lado * (W + .3), D + .3, H), (lado * (W + .3), 0, HR), "chapa_azul", n=(lado, 0, 0))
    M.plano("y", 1, D + .3, 1.9, 0, 3.1, 2.3, "bloque"); M.plano("y", -1, D + .2, 1.9, 0, 3.1, 2.3, "pintura_negra")
    # vidrios: uno de otro color, otro remendado
    def ventana(eje, c, h, sg, i):
        a0, z0, a1, z1 = h; n = 4 if eje == "y" else 4; p = (lambda a, w, z: (c + w, a, z)) if eje == "x" else (lambda a, w, z: (a, c + w, z)); w = (a1 - a0) / n
        for k in range(n + 1): M.caja(p(a0 + k * w - .03, -.04, z0), p(a0 + k * w + .03, .04, z1), "pintura_gris_osc", bd=.6)
        for z in (z0, (z0 + z1) / 2, z1): M.caja(p(a0, -.05, z - .03), p(a1, .05, z + .03), "pintura_gris_osc", bd=.6)
        for k in range(n):
            for j in range(2):
                q = (i * 7 + k * 3 + j) % 19; mm = "pet_verde" if q == 5 else "contrachapado" if q == 11 else "vidrio"; M.caja(p(a0 + k * w, -.006, z0 + j * (z1 - z0) / 2), p(a0 + (k + 1) * w, .006, z0 + (j + 1) * (z1 - z0) / 2), mm, sin="zZ" + ("yY" if eje == "x" else "xX"), bd=0)
    for i, h in enumerate(vb): ventana("y", D + .15, h, -1, i); M.calco("negro_chorreado_%d" % (i % 2), ((h[0] + h[2]) / 2 + R.uniform(-1, 1), D - .001, h[1] - .7), (0, -1, 0), 1.5); 
    for lado in (-1, 1):
        for i, h in enumerate(vl): ventana("x", lado * (W + .15), h, -lado, i + 6 + lado); M.calco("oxido_chorreado_%d" % i, (lado * (W - .001), h[0] + R.uniform(.5, 3.5), h[1] - .6), (-lado, 0, 0), 1.3)
    # --- cubierta: correas, cerchas, chapa, claraboyas
    sl = lambda y: H + (HR - H) * (1 - abs(y) / (D + .3))
    for sg in (-1, 1):
        cl = [(x0, 3.0, x0 + 1.6, 8.0) for x0 in (-15.8, -9.8, -3.8, 2.2, 8.2, 14.2 - .2)]
        X = sorted({-W - .3, W + .3, *[c for h in cl for c in (h[0], h[2])]}); Yc = [0, 3.0, 8.0, D + .9]
        for i in range(len(X) - 1):
            for j in range(3):
                luzc = j == 1 and i % 2 == 1; a, b = (X[i], sg * Yc[j]), (X[i + 1], sg * Yc[j + 1]); z = lambda y: sl(abs(y)); m1, m2 = ("plastico_blanco", "plastico_blanco") if luzc else ("chapa_blanca", "chapa_gris")
                M.parche((a[0], a[1], z(a[1])), (b[0], a[1], z(a[1])), (b[0], b[1], z(b[1])), (a[0], b[1], z(b[1])), m1, 2.5, n=(0, 0, -1), uv0=(a[0], abs(a[1]))) if not luzc else M.parche((a[0], a[1], z(a[1])), (b[0], a[1], z(a[1])), (b[0], b[1], z(b[1])), (a[0], b[1], z(b[1])), "vidrio", 9, n=(0, 0, -1)); M.parche((a[0], a[1], z(a[1]) + .1), (b[0], a[1], z(a[1]) + .1), (b[0], b[1], z(b[1]) + .1), (a[0], b[1], z(b[1]) + .1), m2 if not luzc else "vidrio", 3, n=(0, 0, 1), uv0=(a[0], abs(a[1])))
        for k in range(7): y = sg * (.6 + k * 1.85); M.vigaC((-W, y, sl(y) - .11), (W, y, sl(y) - .11), .2, .07, "galvanizado")
        M.tubo([(-W - .4, sg * (D + .95), H - .08), (W + .4, sg * (D + .95), H - .12)], .09, "galvanizado", 8); [M.tubo([(x, sg * (D + .95), H - .12), (x, sg * (D + .4), H - .6), (x, sg * (D + .4), .15), (x, sg * (D + .75), .05)], .055, "galvanizado" if x < 0 else "oxidado", 8, codo=.12) for x in (-17, 17)]
    for x in P:
        xx = max(-W + .2, min(W - .2, x)); cercha(M, (xx, -D + .15, 14.95), (xx, D - .15, 14.95), 1.15, 10, "acero_estructura", (.14, .16), (.08, .08), alto2=2.45)
        for y in (-7.5, 7.5): M.barra((xx, y, 14.95), (xx, y, sl(y) - .2), .02, "acero", 4) if False else None
    for y in (-7.2, 0, 7.2): M.viga((-W, y, 14.95), (W, y, 14.95), .06, .06, "acero_estructura", None, False)
    for a, b in ((-18, -12), (12, 18)):
        for y0 in (-12, -4, 4): x0, x1 = max(-W + .2, a), min(W - .2, b); M.barra((x0, y0 + (.2 if y0 < -11 else 0), 15.0), (x1, y0 + 8 - (.2 if y0 > 3 else 0), 15.0), .025, "acero", 5); M.barra((x1, y0 + (.2 if y0 < -11 else 0), 15.0), (x0, y0 + 8 - (.2 if y0 > 3 else 0), 15.0), .025, "acero", 5)
    # --- columnas con bases oxidadas, travesanos y arriostres
    def columna(x, y, sy):
        M.vigaI((x, y, 0), (x, y, 15.0), .42, .3, "acero_estructura", (0, 1, 0), False, .8); M.caja((x - .3, y - .36, 0), (x + .3, y + .36, .035), "oxidado", ch=.004); M.extru(sI(.424, .304), (x, y, .03), (x, y, R.uniform(.25, .5)), "oxidado", (0, 1, 0), False); [M.cil((x + a * .23, y + b * .28, .03), (x + a * .23, y + b * .28, .1), .022, "acero_oscuro", 6) for a in (-1, 1) for b in (-1, 1)]; M.col((x - .16, y - .22, 0), (x + .16, y + .22, 15)); M.caja((x - .16, y - sy * .225, .04), (x + .16, y - sy * .215, 1.7), "pintura_amarilla") if False else None
        [M.calco("rayas_ancho", (x, y - sy * .2115, .75 + k * .3 * .5 + k * .15), (0, -sy, 0), .1, 0, .3) for k in (0,)]; M.calco("oxido_%d" % R.randint(0, 1), (x, y - sy * .2118, R.uniform(.5, 1.2)), (0, -sy, 0), .28); M.calco("oxido_chorreado_%d" % R.randint(0, 2), (x, y - sy * .2118, R.uniform(4, 9)), (0, -sy, 0), .5)
    for x in P: xx = max(-W + .22, min(W - .22, x)); columna(xx, D - .26, 1); (columna(xx, -D + .26, -1) if abs(x) > 7 else None)
    for sx in (-1, 1): columna(sx * (pw + .25), -D + .26, -1)
    for z in (4.6, 6.9, 11.4, 13.8): M.vigaC((-W, D - .02, z), (W, D - .02, z), .2, .07, "galvanizado", (0, -1, 0)) if False else M.viga((-W, D - .04, z), (W, D - .04, z), .07, .16, "galvanizado", None, False); [M.viga((sx * W, -D + .04, z), (sx * (pw + .1), -D + .04, z), .07, .16, "galvanizado", None, False) for sx in (-1, 1)]; [M.viga((sx * (W - .04), -D, z), (sx * (W - .04), D, z), .07, .16, "galvanizado", None, False) for sx in (-1, 1)]
    for sx in (-1, 1):
        for a, b in (((-D + .3, 3), (-4.2, 8.2)), ((4.2, 3), (D - .3, 8.2))): M.barra((sx * (W - .12), a[0], a[1]), (sx * (W - .12), b[0], b[1]), .03, "acero_estructura", 6); M.barra((sx * (W - .12), a[0], b[1]), (sx * (W - .12), b[0], a[1]), .03, "acero_estructura", 6)
        M.vigaI((sx * (W - .25), -4.2, 0), (sx * (W - .25), -4.2, 15.2), .3, .24, "acero_estructura", (1, 0, 0), False, .8); M.vigaI((sx * (W - .25), 4.2, 0), (sx * (W - .25), 4.2, 15.2), .3, .24, "acero_estructura", (1, 0, 0), False, .8); [M.col((sx * (W - .25) - .15, y - .15, 0), (sx * (W - .25) + .15, y + .15, 15)) for y in (-4.2, 4.2)]
    cercha(M, (-pw - .2, -D + .26, 13.72), (pw + .2, -D + .26, 13.72), 1.2, 8, "acero_estructura", (.16, .16), (.1, .1))
    # --- puente grua: carrileras y puente estacionado al fondo izquierdo
    zr = 13.45
    for sy in (-1, 1):
        y = sy * (D - .95); M.vigaI((-W + .3, y, zr - .42), (W - .3, y, zr - .42), .7, .3, "acero_estructura", None, True); M.caja((-W + .3, y - .035, zr - .07), (W - .3, y + .035, zr), "acero"); [M.caja((x - .15, min(y, sy * (D - .4)) - .1, zr - .97), (x + .15, max(y, sy * (D - .4)) + .1, zr - .77), "acero_estructura") for x in ([-17.7, -12, 12, 17.7] + ([-6, 0, 6] if sy > 0 else [-7.25, 7.25]))]; [M.viga((x, y + sy * .1, zr - .95), (x, sy * (D - .45), zr - 1.6), .16, .12, "acero_estructura", (1, 0, 0)) for x in ([-17.7, -12, 12, 17.7] + ([-6, 0, 6] if sy > 0 else [-7.25, 7.25]))]; [M.caja((sx * (W - .32) - .12, y - .2, zr - .05), (sx * (W - .32) + .12, y + .2, zr + .5), "pintura_roja", ch=.03) for sx in (-1, 1)]
    M.numero(7, (0, D - .79 - .001, zr - .4), (0, 1, 0), .01) if False else None
    with M.en((0, 0, zr)): puente_grua(M, 2 * (D - .95) + .5, -14.8, .72, 2.0, 5.6, "pintura_amarilla", "15")
    cable(M, (-14.2, 3.6, zr + .7), (-14.2, 3.6, 1.9), 0, .016, "goma", 4); M.caja((-14.27, 3.55, 1.45), (-14.13, 3.65, 1.9), "pintura_amarilla", ch=.02); [M.cil((-14.2, 3.55, 1.52 + i * .06), (-14.2, 3.535, 1.52 + i * .06), .018, q, 8) for i, q in enumerate(("plastico_rojo", "plastico_verde", "plastico_negro", "plastico_negro", "plastico_blanco"))]
    # --- porton corredizo: hojas estacionadas afuera y riel
    M.vigaI((-pw * 2 - .8, -D - .62, ph + .5), (pw * 2 + .8, -D - .62, ph + .5), .3, .2, "pintura_gris_osc", None, True); [M.viga((x, -D - .3, ph + .55), (x, -D - .7, ph + .7), .12, .12, "pintura_gris_osc") for x in np.linspace(-14.5, 14.5, 11)]; M.caja((-pw * 2 - .8, -D - .67, -.002), (pw * 2 + .8, -D - .57, .012), "acero_oscuro") if False else M.caja((-9.5, -D - .66, -.02), (9.5, -D - .58, .01), "acero_oscuro", sin="z")
    for sx in (-1, 1):
        x0, x1 = sorted((sx * (pw + .15), sx * (pw * 2 + .2))); y0 = -D - .75; M.plano("y", -1, y0, x0, .08, x1, ph + .25, "chapa_blanca", 2.5); M.plano("y", 1, y0 + .16, x0, .08, x1, ph + .25, "pintura_gris", 4); [M.caja((x - .06, y0 - .02, .06), (x + .06, y0 + .18, ph + .27), "pintura_naranja", bd=.6) for x in (x0 + .06, x1 - .06)]; [M.caja((x0, y0 - .02, z - .08), (x1, y0 + .18, z + .08), "pintura_naranja", bd=.6) for z in (.14, 4.2, 8.4, ph + .2)]; [M.cil((x, y0 + .05, .06), (x, y0 + .12, .06), .06, "acero", 12) for x in (x0 + .8, x1 - .8)]; M.numero("4" if sx < 0 else "4", ((x0 + x1) / 2, y0 - .001, 6.3), (0, -1, 0), 2.2); M.calco("negro_chorreado_1", (x0 + 2, y0 - .001, 10.5), (0, -1, 0), 3); M.calco("rasponazo_%d" % (sx + 1), ((x0 + x1) / 2, y0 - .001, 1.3), (0, -1, 0), .8); M.calco("oxido_0", (x1 - 1, y0 - .001, .6), (0, -1, 0), 1.0); M.col((x0, y0 - .05, 0), (x1, y0 + .2, ph)); M.caja((sx * (pw + .35) - .02, y0 - .1, 1.0), (sx * (pw + .35) + .02, y0 - .03, 1.6), "acero")
    M.pared("x", 9.0, 0, 0, 0, 0, 0, "bloque") if False else None
    for sx in (-1, 1): bolardo(M, (sx * (pw + .55), -D - 1.4, 0), 1.1, .11); M.col((sx * (pw + .55) - .12, -D - 1.52, 0), (sx * (pw + .55) + .12, -D - 1.28, 1.1)); reflector(M, (sx * 5.0, -D - 1.1, ph + 1.6), (sx * .1, -.55, -1), .6); M.viga((sx * 5, -D - .3, ph + 1.8), (sx * 5, -D - 1.15, ph + 1.8), .06, .06, "galvanizado")
    # --- marcas de piso
    circulo(M, (0, 0), 3.0, .12, "linea_amarilla", n=60, roto=.14); circulo(M, (0, 0), 1.5, .06, "linea_blanca", n=40, roto=.12); [linea(M, (1.6 * math.cos(a), 1.6 * math.sin(a)), (3.6 * math.cos(a), 3.6 * math.sin(a)), .06, "linea_blanca") for a in np.arange(4) * TAU / 4]; M.caja((-.22, -.22, 0), (.22, .22, .008), "acero", ch=.003); M.eng("base", (0, 0, .008)); M.calco("mira", (0, 0, .0085), (0, 0, 1), .3)
    for x in (-7.4, 7.4): linea(M, (x, -D + .5), (x, 6.2), .1)
    linea(M, (-W + 3.4, 6.2), (W - 6.6, 6.2), .1); linea(M, (-W + 3.4, -D + 1), (-W + 3.4, 6.2), .1); peligro(M, (-pw, -D + .35, 0), (pw, -D + .35, 0), .4); [linea(M, (x, -D - .4), (x, -D - 3.8), .12, "linea_blanca") for x in (-3.5, 3.5)]; M.calco("zona_carga", (0, -D + 2.0, 0), (0, 0, 1), .9, 180); [M.calco("flecha_blanca", (x, -D - 2.4, 0), (0, 0, 1), 1.4, g) for x, g in ((-5.2, 0), (5.2, 180))]
    for t, x, y, e in (("aceite", -9.5, 1, 1.5), ("aceite", 2.2, -4.2, .9), ("aceite", 4.8, 3.4, 1.2), ("hollin", 11.8, -7, 2.0), ("aceite", -2.8, 5, .8), ("rasponazo", -3.5, -7, 1.6), ("rasponazo", 4.2, -8.8, 1.2), ("humedad", -5.4, -2, 2.0), ("saltado", 5.6, -.8, .9), ("saltado", -6.2, 4.4, 1.1), ("quemadura", 9.5, -8.6, .9), ("aceite", 0.8, -D - 2.6, 1.2), ("humedad", 7.6, -D - 1.5, 2.2)): mancha(M, (x, y, 0), t, e, sep=.0042)
    for k in (-1.1, 1.1): M.calco("negro_chorreado_0", (k * 1.6, -9.0, 0), (0, 0, 1), 4.5, R.uniform(-4, 4), .28, sep=.0044)
    # --- pared del fondo: maquinas, bancos, herramientas
    with M.en((-15.2, D - .35, 0)): torno_mecanico(M)
    with M.en((-10.9, D - .4, 0)): cnc(M)
    with M.en((-8.25, D - .5, 0)): taladro_pie(M)
    with M.en((-5.9, D - .4, 0)): banco_trabajo(M, 3.0); [M.caja((-1.5, .0, 1.1), (1.5, .05, 2.5), "contrachapado", bd=.5)]; [herramienta(M, t, x, 2.3, 1.15, None) for t, x in (("martillo", -1.35), ("maza", -1.2), ("llave", -1.02), ("llave", -.94), ("llave", -.86), ("llave", -.78), ("llave", -.7), ("arco", -.5), ("escuadra", -.25), ("inglesa", .05), ("inglesa", .15), ("pinza", .3), ("pinza", .42), ("prensa", .62), ("prensa", .8), ("dest", 1.0), ("dest", 1.07), ("dest", 1.14), ("cinta", 1.3))]; [herramienta(M, t, x, 1.65, 1.1, None) for t, x in (("nivel", -1.1), ("cinta", -.7), ("cinta", -.55), ("regla", .2), ("embudo", .5), ("tijera", .7), ("metro", .9))]; morsa(M, (-1.2, -.55, .9), 0, 1.3); lampara_brazo(M, (1.2, -.1, .9), (-.35, -.35, .55)); [M.calco(n_, (x, -.0008, z), (0, -1, 0), t) for n_, x, z, t in (("peg_club", .1, 1.25, .16), ("cinta_3", -1.2, 1.9, .05), ("peg_turbo", 1.2, 1.3, .12))]
    with M.en((-2.4, D - .4, 0)): banco_trabajo(M, 2.6, tope="acero_oscuro"); M.caja((.55, -.6, .9), (1.05, -.15, 1.3), "pintura_gris", ch=.03); M.cil((.8, -.6, 1.1), (.8, -.66, 1.1), .1, "acero_oscuro", 14)
    with M.en((-2.4, D - .33, 1.35)):  # pizarron grande con cuentas
        M.caja((-1.3, 0, 0), (1.3, .03, 1.5), "grafito", sin="Y"); [M.caja(a, b, "aluminio") for a, b in (((-1.34, -.03, -.04), (1.34, .03, 0)), ((-1.34, -.02, 1.5), (1.34, .03, 1.54)), ((-1.34, -.02, 0), (-1.3, .03, 1.5)), ((1.3, -.02, 0), (1.34, .03, 1.5)))]; M.calco("polvo_gris", (0, -.0005, .7), (0, -1, 0), 1.4, sep=.001); M.calco("pizarra", (-.45, -.001, 1.05), (0, -1, 0), .5, 1, sep=.0016); M.calco("pizarra", (.55, -.001, .5), (0, -1, 0), .4, -2, sep=.0016)
    puerta(M, (2.5, D + .05, 0), 0, .95, 2.1, "pintura_gris", cartel="salida"); M.calco("salida", (2.5, D - .051, 2.55), (0, -1, 0), .22); M.caja((2.2, D - .3, 2.75), (2.8, D - .051, 2.95), "plastico_blanco", ch=.02); M.calco("casco_obligatorio", (1.35, D - .051, 1.75), (0, -1, 0), .42); M.calco("prohibido_fumar", (1.35, D - .051, 1.3), (0, -1, 0), .26); matafuego(M, (3.55, D - .055, .95))
    with M.en((4.6, D - .06, 0)): tablero(M, 1.0, 2.0, .4, puertas=2, cano_=14.0)
    # --- oficina con entrepiso a la derecha: x 7..18, y 7.2..12
    zo = 3.3; ox, oy = 7.0, 7.4
    M.pared("y", oy + .06, .12, ox, W, 0, zo - .3, "yeso", "pintura_blanca", [(7.8, 1.0, 10.8, 2.3), (12.0, 0, 12.95, 2.1), (13.8, 1.0, 17.2, 2.3)], .8, canto="pintura_azul"); M.pared("x", ox + .06, .12, oy + .12, D - .05, 0, zo - .3, "yeso", "pintura_blanca", [(8.6, 1.0, 10.6, 2.3)], .8, canto="pintura_azul") if False else M.pared("x", ox + .06, .12, oy + .12, D - .05, 0, zo - .3, "pintura_blanca", "yeso", [(8.6, 1.0, 10.6, 2.3)], .8, canto="pintura_azul")
    for a, b in ((7.8, 10.8), (13.8, 17.2)): M.caja((a, oy + .05, 1.0), (b, oy + .062, 2.3), "vidrio", bd=0); M.caja(((a + b) / 2 - .025, oy, 1.0), ((a + b) / 2 + .025, oy + .12, 2.3), "pintura_azul")
    M.caja((ox + .05, 8.6, 1.0), (ox + .062, 10.6, 2.3), "vidrio", bd=0); puerta(M, (12.47, oy + .06, 0), 0, .93, 2.08, "pintura_azul", "pintura_azul", True, None, antipanico=False); M.plano("z", 1, .006, ox + .12, oy + .12, W, D, "goma", 1.2); M.calco("sector_a", (11.4, oy - .001, 1.6), (0, -1, 0), .3); M.calco("personal", (9.3, oy - .001, .6), (0, -1, 0), .22)
    M.caja((ox - .3, oy - .5, zo - .3), (W, D, zo), "chapa_diamante", paso=1.4); M.caja((ox - .3, oy - .52, zo - .32), (W, oy - .48, zo + .02), "pintura_amarilla"); M.caja((ox - .32, oy - .5, zo - .32), (ox - .28, D, zo + .02), "pintura_amarilla"); M.col((ox - .3, oy - .5, zo - .3), (W, D, zo)); [M.vigaI((ox - .1, y, 0), (ox - .1, y, zo - .3), .2, .2, "pintura_azul", None, False, .5) for y in (oy - .35,)]; baranda(M, [(ox - .24, 8.9, zo), (ox - .24, oy - .44, zo), (W - .1, oy - .44, zo)])
    with M.en((ox - .24 - 11 * .27 - 0, 9.6 + .6, 0)): pass
    with M.en((ox - .3 - 17 * .26, 9.75 + 1.1, 0), rz=-90): escalera(M, 1.0, zo, 17, .26, "pintura_azul")
    tubo_luz(M, (9.4, 9.8, zo - .31), 1.5, 0, 0, luz=False); tubo_luz(M, (15.4, 9.8, zo - .31), 1.5, 0, 0)
    with M.en((9.3, 8.6, 0)): M.caja((-.8, -.35, .7), (.8, .35, .74), "contrachapado"); [M.caja((x - .02, -.33, 0), (x + .02, .33, .7), "acero") for x in (-.75, .75)]; M.caja((-.3, -.05, .74), (.3, .0, 1.15), "plastico_negro", ch=.01); M.caja((-.27, .0, .78), (.27, .003, 1.12), "pantalla"); M.col((-.8, -.35, 0), (.8, .35, .74))
    for x, m_ in ((16.6, "pintura_gris"), (17.1, "pintura_gris"), (17.6, "pintura_verde")): M.caja((x - .23, D - .7, 0), (x + .23, D - .1, 1.35), m_, ch=.008); [M.caja((x - .21, D - .715, .06 + k * .32), (x + .21, D - .7, .34 + k * .32), m_, ch=.005) for k in range(4)]
    for x, y, r_ in ((8.6, 10.6, 0), (10.4, 10.7, 8), (13.0, 10.4, 0)): carton(M, (x, y, zo), (.7, .55, .5), r_, golpe=.04); 
    carton(M, (8.65, 10.6, zo + .5), (.55, .45, .4), 12, golpe=.03); cajon(M, (15.2, 10.4, zo), (1.6, 1.1, 1.0)); [M.torno([(0, 0), (.55, .05), (.5, .5), (.36, 1.1), (.15, 1.6), (0, 1.75)], "pintura_blanca" if i else "carbono", 28, c=(11.6 + i * 1.3, 11.0, zo), arista=50) for i in (0,)]; tacho(M, (16.9, 8.6, zo)); aire(M, (10.6, 9.2, zo), (1.8, 1.2, 1.1), 0, 2)
    # --- izquierda: estanterias; derecha: gases, soldadura
    with M.en((-W + .55, 1.2, 0), rz=90): estanteria(M, 4, 2.7, 1.0, (.15, 1.8, 3.4, 5.0), 6.0)
    with M.en((-W + .55, -7.6, 0), rz=90):  # estante de barras y canos
        for x in (-1.6, 0, 1.6): M.vigaI((x, -.15, 0), (x, -.15, 3.2), .2, .15, "pintura_azul", (0, 1, 0)); M.viga((x, -.15, .06), (x, -1.2, .06), .1, .12, "pintura_azul"); [M.viga((x, -.2, z), (x, -1.0, z + .06), .06, .08, "pintura_azul") for z in (.7, 1.3, 1.9, 2.5, 3.1)]
        for j, z in enumerate((.12, .78, 1.38, 1.98, 2.58, 3.18)):
            for i in range(6): r_ = R.uniform(.03, .07); q = R.uniform(-.3, .3); mm = R.choice(("acero", "oxidado", "aluminio", "galvanizado", "inox_usado", "cobre")); (M.cil((-2.6 + q, -.3 - i * .15, z + r_), (2.5 + q, -.3 - i * .15, z + r_), r_, mm, 10) if j % 3 != 2 else M.vigaL((-2.6 + q, -.3 - i * .15, z), (2.4 + q, -.3 - i * .15, z), r_ * 1.4, mm))
        M.col((-2.7, -1.2, 0), (2.7, 0, 3.4))
    with M.en((W - .45, -10.2, 0), rz=-90): bidones_gas(M, 6)
    with M.en((W - .45, -7.9, 0), rz=-90): bidones_gas(M, 4)
    M.calco("inflamable", (W - .101, -10.2, 2.0), (-1, 0, 0), .32); M.calco("prohibido_fumar", (W - .101, -9.2, 2.0), (-1, 0, 0), .32); matafuego(M, (W - .1, -6.6, .95), -90)
    with M.en((12.6, -7.6, 0), rz=8): mesa_soldadura(M)
    with M.en((14.4, -8.6, 0), rz=200): soldadora(M)
    with M.en((10.2, -8.0, 0), rz=88): cortina(M, 3.0)
    with M.en((12.4, -5.2, 0), rz=3): cortina(M, 3.2, 1.9, "goma_roja")
    # --- piezas de cohete a medio armar
    with M.en((-11.4, -5.6, 0), rz=90): tramo_en_cuna(M, 1.5, 5.2)
    with M.en((9.9, 1.6, 0), rz=100): motor_en_carro(M)
    with M.en((14.2, 1.0, 0), rz=90): andamio(M, 3)
    with M.en((14.3, 4.4, 0), rz=90): andamio(M, 2, m="galvanizado", tablon="madera_vieja")
    with M.en((-7.9, 8.6 - .6, 0)): M.col((0, 0, 0), (0, 0, 0)) if False else None
    M.torno([(1.1, 0), (1.1, .06), (1.02, .5), (.86, 1.1), (.62, 1.75), (.34, 2.3), (.1, 2.62), (0, 2.68)], "pintura_blanca", 48, c=(11.2, -2.2, .75), arista=50); M.torno([(1.06, .02), (.6, .02)][::-1], "carbono", 40, c=(11.2, -2.2, .75)); [M.viga((11.2 + 1.05 * math.cos(a), -2.2 + 1.05 * math.sin(a), 0), (11.2 + .98 * math.cos(a), -2.2 + .98 * math.sin(a), .75), .08, .08, "pintura_naranja") for a in np.arange(6) * TAU / 6 + .3]; M.toro((11.2, -2.2, .12), 1.04, .04, "pintura_naranja", 30, 6); M.toro((11.2, -2.2, .74), 1.04, .05, "pintura_naranja", 36, 6); M.col((10.1, -3.3, 0), (12.3, -1.1, 3.4))
    with M.en((11.2, -2.2, .75)): M.calco_cil("no_tocar", 1.055, 200, .32, .12); M.calco_cil("marcador_1", 1.0, 230, .62, .1)
    with M.en((-6.3, 3.6, 0), rz=155): montacargas(M, .5)
    # --- cosas sueltas
    with M.en((6.2, 5.0, 0), rz=195): cajonera(M, .8, .48, 1.0, "pintura_azul"); M.calco("peg_llama", (-.2, -.4945, .35), (0, -1, 0), .14, -8); M.calco("peg_estrella", (.2, -.4945, .3), (0, -1, 0), .1, 14); M.col((-.45, -.6, 0), (.45, 0, 1))
    for x, y, m_, v in ((-13.4, -10.9, "pintura_azul", 0), (-12.75, -11.0, "oxidado", 0), (-13.05, -10.35, "pintura_negra", 0), (16.9, 3.0, "pintura_vieja", 0), (8.3, -11.1, "pintura_azul", 0), (8.95, -11.2, "oxidado", 0)): tacho(M, (x, y, 0), m_, tapa=m_ != "oxidado"); M.col((x - .3, y - .3, 0), (x + .3, y + .3, .88))
    for x, y, t_, r_ in ((-9.6, -10.7, (1.6, 1.2, 1.1), 4), (-9.7, -10.75, None, 0), (15.6, -3.2, (1.3, 1.0, 1.0), 80), (4.9, 10.7, (1.2, .9, .8), -5)): cajon(M, (x, y, 0), t_, r_, col=True) if t_ else cajon(M, (x, y, 1.1), (1.2, .9, .7), -8, calco="explosivo")
    pallet(M, (-15.0, -11.0, 0), 5); [pallet(M, (-15.0 + R.uniform(-.05, .05), -11.0, .145 * i), 5 + R.uniform(-4, 4)) for i in range(1, 5)]; M.col((-15.7, -11.6, 0), (-14.4, -10.4, .75)); [neumatico(M, (15.4, -11.2, .13 + i * .25), .45, .24) for i in range(3)]; M.col((14.95, -11.65, 0), (15.85, -10.75, .75))
    with M.en((-3.8, 7.0, 0), rz=12): M.barra((0, 0, 0), (0, 0, .55), .02, "acero", 8); M.cil((0, 0, .55), (0, 0, .6), .18, "goma", 16); [M.barra((0, 0, .08), (.28 * math.cos(a), .28 * math.sin(a), .02), .016, "acero", 6) for a in np.arange(5) * TAU / 5]
    with M.en((3.4, 7.8, 0), rz=-20): M.barra((-.3, -.5, 0), (-.3, 0, 2.4), .025, "aluminio", 6); M.barra((.3, -.5, 0), (.3, 0, 2.4), .025, "aluminio", 6); M.barra((-.3, .55, 0), (-.25, .02, 2.35), .02, "aluminio", 6); M.barra((.3, .55, 0), (.25, .02, 2.35), .02, "aluminio", 6); [M.caja((-.29, -.5 + i * .0625 * 1.0 - .04, .3 * i - .015), (.29, -.5 + i * .0625 + .04, .3 * i + .015), "aluminio") for i in range(1, 8)]; M.col((-.32, -.5, 0), (.32, .55, 2.4))
    manguera(M, (-6.9, 9.6, 0), .32, 6, .016, "plastico_azul"); trapo(M, (4.5, -1.8, 0), (.4, .3), .06, 30, "tela_naranja"); [M.caja((5.8 + i * .16, -10.9, 0), (5.93 + i * .16, -8.6 + R.uniform(-.3, .2), .05 + .05 * (i % 2)), R.choice(("madera_vieja", "madera"))) for i in range(5)]; [cono(M, (x, y, 0)) for x, y in ((-6.6, -9.2), (6.6, -7.4), (-8.3, -1.4))]
    # --- instalaciones: aire comprimido, incendio, conductos, bandejas
    cano(M, [(-W + .5, D - .75, 2.9), (6.4, D - .75, 2.9)], .035, "pintura_azul", bridas=[(0, .3), (0, .7)]); [M.tubo([(x, D - .75, 2.9), (x, D - .75, 1.5)], .018, "pintura_azul", 6) or M.cil((x, D - .75, 1.5), (x, D - .75, 1.38), .035, "laton", 8) for x in (-12.9, -7.4, -4.0, .4)]
    M.tubo([(-W + .4, 9.6, 14.2), (W - .4, 9.6, 14.2)], .06, "pintura_roja", 8); [M.tubo([(x, 9.6, 14.2), (x, -10.5, 14.2)], .035, "pintura_roja", 6) for x in (-15, -5, 5, 15)]; [M.cil((x, y, 14.2), (x, y, 14.08), .03, "laton", 6) for x in (-15, -5, 5, 15) for y in (-9, -5, -1, 3, 7)]; M.tubo([(W - .5, 9.6, 14.2), (W - .5, 9.6, 8), (W - .5, 6.9, 7.4), (W - .5, 6.9, .1)], .07, "pintura_roja", 8, codo=.3); valvula(M, (W - .5, 6.9, 1.2), .07, (0, 0, 1), (-1, 0, 0), "pintura_roja")
    M.tubo([(-W + .6, D - 1.6, 12.0), (W - .8, D - 1.6, 12.0)], .42, "galvanizado", 20); [M.toro((x, D - 1.6, 12.0), .425, .018, "galvanizado", 22, 4, eje=(1, 0, 0)) for x in np.arange(-16.5, 17, 1.5)]; [M.caja((x - .5, D - 2.12, 11.7), (x + .5, D - 1.95, 12.1), "pintura_gris") for x in (-14, -8, -2, 4, 10)]; [M.barra((x, D - 1.6, 12.4), (x, D - 1.6, 15.0), .012, "acero", 4) for x in P[1:-1]]; M.calco("cinta_plata_0", (3, D - 2.025, 12.05), (0, -1, 0), .001) if False else None; M.cil((-3.4, D - 1.6, 12), (-3.0, D - 1.6, 12), .432, "cinta_plata", 20, tapas="")
    bandeja(M, (-W + .3, D - .55, 7.7), (W - .4, D - .55, 7.7), .4); [cable(M, (x, D - .55, 7.72), (x + R.uniform(-.4, .4), D - .5, R.uniform(3.2, 5)), .0, .014, R.choice(("goma", "plastico_naranja")), 4, 4) for x in (-13.6, -9.8, 1.2)]; cable(M, (-6, D - .6, 7.6), (0, D - .6, 7.6), .55, .014, "goma", 12); bandeja(M, (W - .45, D - .6, 7.7), (W - .45, -D + .4, 7.7), .3)
    for i, x in enumerate((-9.0, -1.0, 7.5)): cable(M, (x, -3.6, 14.95), (x + 4, -3.6, 14.95), .5, .012, "goma", 10)
    # --- luces
    for x in (-13.5, -4.5, 4.5, 13.5):
        for y in (-7.0, 1.0): campana(M, (x, y, 14.25) if not (x < -13 and y > 0) else (-10.2, 1.0, 14.25), .34, .7, "luz_fria")
    campana(M, (-9, 8.2, 14.25), .34, .7, "luz_calida"); campana(M, (1.5, 8.2, 14.25), .34, .7, "luz_fria"); campana(M, (12, 8.8, 14.25), .34, .7, luz=False); [tubo_luz(M, (x, D - 1.35, 3.6), 1.5, 0, 0, luz=x == -5.9) or M.viga((x, D - .1, 3.62), (x, D - 1.4, 3.62), .04, .04, "galvanizado") for x in (-15.2, -5.9, -2.4)]
    # --- afuera
    M.caja((-W - .32, -D - .32, 12.9), (-pw * 2 - .3, -D - .3, 14.4), "pintura_naranja"); M.caja((pw * 2 + .3, -D - .32, 12.9), (W + .32, -D - .3, 14.4), "pintura_naranja"); [M.caja((sx * (W + .3), -D - .32, 12.9), (sx * (W + .32), D + .32, 14.4), "pintura_naranja") for sx in (-1, 1)]; [M.caja((sx * (W + .1), sy * (D + .1), 2.4), (sx * (W + .36), sy * (D + .36), H), "pintura_gris") for sx in (-1, 1) for sy in (-1, 1)]; M.caja((-W - .36, -D - .4, 2.38), (-pw, -D - .28, 2.46), "galvanizado"); M.caja((pw, -D - .4, 2.38), (W + .36, -D - .28, 2.46), "galvanizado"); [aire(M, (sx * (W + 1.5), 6, 0), (2.2, 1.5, 1.6), 90, 2) or M.col((sx * (W + 1.5) - .8, 4.8, 0), (sx * (W + 1.5) + .8, 7.2, 1.7)) for sx in (-1,)]; M.calco("casco_obligatorio", (-pw - 1.6, -D - .351, 1.6), (0, -1, 0), .5) if False else None

# ================================================================= gran edificio de ensamblaje por dentro, 110 x 90 x 165 m
def columna_monumental(M, x, y, eje, H, num=None, w=2.4, sg=1):
    """Columna compuesta: dos perfiles I enormes unidos con celosia. eje: 'x' o 'y' = direccion en que se separan los perfiles."""
    d = np.array((1., 0, 0)) if eje == "x" else np.array((0, 1., 0)); t = np.array((0, 1., 0)) if eje == "x" else np.array((1., 0, 0)); c = np.array((x, y, 0.)); m = "acero_estructura"
    with M.gasto(.35):
        for s_ in (-1, 1): M.extru(sI(1.0, .62, .05, .07) if M.q < 2 else sR(.5, 1.0), c + d * s_ * w / 2, c + d * s_ * w / 2 + (0, 0, H), m, d, False, 0, 2.0)
        n = int(H / 6.4); z = np.linspace(1.6, H - 1, n + 1)
        for i in range(n):
            M.viga(c - d * w * .46 + (0, 0, z[i]), c + d * w * .46 + (0, 0, z[i]), .16, .5, m, t, False)
            for q in ((-.24, .24) if i < 5 else (0,)): a, b = (-1, 1) if i % 2 else (1, -1); M.viga(c + d * a * w * .46 + t * q + (0, 0, z[i]), c + d * b * w * .46 + t * q + (0, 0, z[i + 1]), .16, .05, m, t, False)
    A = c - d * (w / 2 + .85) - t * .8; B_ = c + d * (w / 2 + .85) + t * .8; M.caja(A, B_ + (0, 0, .9), "hormigon", ch=.05, bd=.6); M.caja(A + .25 * (d + t) + (0, 0, .9), B_ - .25 * (d + t) + (0, 0, .96), "oxidado"); [M.extru(sI(1.006, .626, .056, .076), c + d * s_ * w / 2 + (0, 0, .96), c + d * s_ * w / 2 + (0, 0, 1.5 + .4 * M.rnd.random()), "oxidado", d, False) for s_ in (-1, 1)] if M.q == 0 else None
    M.col((min(A[0], B_[0]), min(A[1], B_[1]), 0), (max(A[0], B_[0]), max(A[1], B_[1]), .9)); a, b = c - d * (w / 2 + .5) - t * .32, c + d * (w / 2 + .5) + t * .32; M.col((a[0], a[1], .9), (b[0], b[1], H))
    n_ = (-np.sign(x) * d if eje == "x" else -np.sign(y) * d); f = c + n_ * (w / 2 + .5); peligro(M, f - t * .31 + (0, 0, 2.6), f + t * .31 + (0, 0, 2.6), .9, n_, sep=.006)
    if num: M.numero(num, f + (0, 0, 4.2) + n_ * .004, n_, .55, sep=.006)
    M.calco("oxido_chorreado_%d" % M.rnd.randint(0, 2), f + (0, 0, M.rnd.uniform(7, 14)), n_, .62 / B._calco_uv("oxido_chorreado_0")[4] * .5, sep=.006); M.calco("oxido_0", f + (0, 0, 1.4), n_, .55, sep=.006)
def nivel_trabajo(M, z, i, ln=0):
    """Plataforma de trabajo retraida del lado +X: borde concavo hacia el cohete, vigas, barandas y solapas plegadas. z = piso."""
    R = M.rnd; Rc, cx = 12.1, 18.0; aa = math.asin(10.5 / Rc); na = (9, 6, 4)[M.q]; arco = [(cx + Rc * math.cos(a), Rc * math.sin(a)) for a in np.linspace(-aa, aa, na + 1)]; ye = 17.0; xb = 50.0
    M.plano("z", 1, z, 31, -ye, xb, ye, "chapa_diamante", 4.5); M.losa([(24, -ye), (31, -ye), (31, ye), (24, ye)] + arco[::-1], z - .02, z, "chapa_diamante", tapas="+"); M.plano("z", -1, z - .35, 31, -ye, xb, ye, "chapa_gris", 6); M.losa([(24, -ye), (31, -ye), (31, ye), (24, ye)] + arco[::-1], z - .35, z - .33, "chapa_gris", tapas="-")
    b = [(xb, -ye), (24, -ye)] + arco + [(24, ye), (xb, ye)]
    with M.gasto(.7): [M.viga((*p, z - .2), (*q, z - .2), .12, .42, "pintura_amarilla", None, False) for p, q in zip(b[:-1], b[1:])]
    m = "pintura_blanca" if i % 3 else "pintura_gris"
    for y in (-ye + .6, ye - .6): cercha(M, (25, y, z - 2.7), (xb, y, z - 2.7), 2.3, 10, m, (.3, .3), (.16, .16))
    for x in np.arange(29, 50, 4.2): M.vigaI((x, -ye + .6, z - .75), (x, ye - .6, z - .75), .8, .35, m)
    baranda(M, [(p[0] + .15 * (abs(p[1]) < 16.9), p[1] * .992, z) for p in (b if M.q or i > 2 else b)][:: 1], MOVIL, 1.1, 4.2 if i < 4 else 6.5, i < 2, .03, 3, viejo=.05)
    for sy in (-1, 1):  # solapas plegadas y su piston
        with M.en((24.35, sy * 13.7, z + .05), ry=R.uniform(-12, -6)): M.caja((-.1, -2.9, 0), (.1, 2.9, 2.5), "pintura_naranja" if (i + sy) % 4 else "pintura_vieja", bd=.7); [M.caja((.1, y - .06, .1), (.28, y + .06, 2.4), "pintura_gris") for y in (-2.4, 0, 2.4)]
        M.barra((26.6, sy * 13.7, z + .1), (24.6, sy * 13.7, z + 1.5), .07, "acero", 8); M.barra((26.6, sy * 13.7, z + .1), (25.6, sy * 13.7, z + .8), .11, "pintura_azul", 8)
    [M.caja((x - .25, y - 1.2, z - 1.28), (x + .25, y + 1.2, z - 1.16), "pintura_blanca") or M.cuad((x - .2, y - 1.1, z - 1.285), (x + .2, y - 1.1, z - 1.285), (x + .2, y + 1.1, z - 1.285), (x - .2, y + 1.1, z - 1.285), "luz_fria", n=(0, 0, -1)) for x, y in ((28.4, -13), (28.4, 13), (35, 0), (43.3, -9), (43.3, 9))]
    if ln: M.luz((33.5, 0, z - 1.35), (-.5, 0, -1), 2.4)
    M.numero(int(z), (24 - .065, 13.9, z - .2), (-1, 0, 0), .34, sep=.01) if False else None; [M.numero(int(z), (24.35 - .1 - .0, sy * 13.7, z + 1.35), (-1, 0, .12), 1.3, sep=.06) for sy in (-1, 1)]
    for k in range(3):  # trastos
        x, y = R.uniform(33, 47), R.uniform(-13, 13); t = R.randint(0, 5)
        if t == 0: M.caja((x - .4, y - .3, z), (x + .4, y + .3, z + 1.7), "pintura_gris", ch=.01)
        elif t == 1: M.caja((x - .6, y - .4, z), (x + .6, y + .4, z + .9), "pintura_azul", ch=.02); M.caja((x - .62, y - .42, z + .9), (x + .62, y + .42, z + .93), "goma")
        elif t == 2: M.caja((x - .6, y - .5, z), (x + .6, y + .5, z + .9), "madera"); [M.caja((x - .62, y - .52, z + q), (x + .62, y + .52, z + q + .1), "madera_vieja") for q in (.05, .72)]
        elif t == 3: M.torno([(.29, 0), (.3, .3), (.29, .6), (.29, .88), (.268, .86), (0, .86)], R.choice(("pintura_azul", "oxidado")), 12, c=(x, y, z), arista=40)
        elif t == 4: M.caja((x - 1, y - .45, z + .8), (x + 1, y + .45, z + .86), "madera_vieja"); [M.caja((x + a * .9 - .04, y + b_ * .38 - .04, z), (x + a * .9 + .04, y + b_ * .38 + .04, z + .8), "acero_oscuro") for a in (-1, 1) for b_ in (-1, 1)]
        else: M.cil((x, y, z), (x, y, z + .7), .35, "goma", 10)
    for a, c in (((30.2, -ye, z - .35), (xb, ye, z)), ((24, 10.6, z - .35), (30.2, ye, z)), ((24, -ye, z - .35), (30.2, -10.6, z))): M.col(a, c)
def medio_carenado(M, R=4.6, H=13.0):
    """Media cofia parada sobre su soporte, cara interior a la vista hacia -Y."""
    P = [(R, 0), (R, H * .45), (R * .96, H * .56), (R * .85, H * .68), (R * .66, H * .8), (R * .4, H * .92), (R * .16, H * .985), (0, H)]
    with M.en((0, 0, 1.2)):
        M.torno(P, "pintura_blanca", 40, ang=(0, 180), arista=50); M.torno([(r - .12 if r > .12 else 0, z - (.0 if r > .2 else .12)) for r, z in P][::-1], "espuma_blanca" if "espuma_blanca" in B._defs()["materiales"] else "tela_gris", 40, ang=(0, 180), arista=50); [M.torno([(R - .12, z + .05), (R - .3, z + .05), (R - .3, z - .05), (R - .12, z - .05)], "aluminio", 32, ang=(0, 180)) for z in (.1, 2.0, 4.0)]
        for (r0, z0), (r1, z1) in zip(P[:-1], P[1:]): [M.cuad((sx * r0, -.02, z0), (sx * r1, -.02, z1), (sx * max(0, r1 - .16), -.02, z1), (sx * max(0, r0 - .16), -.02, z0), "aluminio", n=(0, -1, 0)) for sx in (-1, 1)]
        with M.en(rz=0): M.calco_cil("negro_chorreado_0", R, 60, H * .3, 3); M.calco_cil("no_tocar", R, 100, 1.4, .3); M.calco_cil("izar", R, 75, H * .4, .3)
    for a in np.linspace(5, 175, 7): x, y = R * math.cos(a * RAD), R * math.sin(a * RAD); M.viga((x * 1.1, y * 1.1, 0), (x, y, 1.2), .2, .2, "pintura_naranja")
    M.torno([(R - .25, .9), (R + .25, .9), (R + .25, 1.2), (R - .25, 1.2), (R - .25, .9)], "pintura_naranja", 32, ang=(0, 180), arista=20); M.viga((-R - .3, 0, 1.05), (R + .3, 0, 1.05), .3, .3, "pintura_naranja"); [M.viga((x, -2.2, .15), (x, 1.0, .15), .2, .2, "pintura_naranja") for x in (-R, 0, R)]; M.col((-R - .2, -.4, 0), (R + .2, R + .2, H + 1.2))
def anillo_etapa(M, R=4.5, H=3.6, m="pintura_blanca", inter="hollin"):
    """Interetapa sobre borriquetas."""
    z = 1.3; M.torno([(R, 0), (R + .06, .02), (R + .06, .3), (R, .34), (R, H - .34), (R + .06, H - .3), (R + .06, H - .02), (R, H)], ["aluminio"] * 3 + [m] + ["aluminio"] * 3, 64, c=(0, 0, z), arista=20); M.torno([(R - .06, H), (R - .06, 0)], "imprimacion", 64, c=(0, 0, z)); M.torno([(R, H), (R - .2, H), (R - .2, H - .08), (R - .06, H - .08)], "aluminio", 64, c=(0, 0, z), arista=20); [M.torno([(R - .06, h_ + .06), (R - .28, h_ + .06), (R - .28, h_ - .06), (R - .06, h_ - .06)], "imprimacion", 48, c=(0, 0, z), arista=20) for h_ in (.9, 1.8, 2.7)]
    with M.hasta(1): [M.viga(((R - .1) * math.cos(a), (R - .1) * math.sin(a), z), ((R - .1) * math.cos(a), (R - .1) * math.sin(a), z + H), .05, .08, "imprimacion", (math.cos(a), math.sin(a), 0), False) for a in np.arange(48) * TAU / 48]
    for a in np.arange(8) * TAU / 8: c, s_ = math.cos(a), math.sin(a); [M.viga(((R + q) * c - w * s_, (R + q) * s_ + w * c, 0), (R * c - w * .5 * s_, R * s_ + w * .5 * c, z - .15), .12, .12, "pintura_naranja", None, False) for q, w in ((-.6, .5), (.6, .5), (-.6, -.5), (.6, -.5))]; M.viga((R * c - .8 * s_, R * s_ + .8 * c, z - .1), (R * c + .8 * s_, R * s_ - .8 * c, z - .1), .5, .2, "pintura_naranja")
    with M.en((0, 0, z)): M.calco_cil("serie_4", R + .001, 250, H * .6, .35); M.calco_cil("negro_chorreado_1", R + .001, 285, H * .55, 1.8); M.calco_cil("inspeccion", R + .001, 235, H * .4, .4); M.calco_cil("rasponazo_0", R + .001, 265, H * .35, .5)
    M.col((-R * .75, -R * .75, 0), (R * .75, R * .75, H + z)); M.col((-R, -R * .4, 0), (R, R * .4, H + z)); M.col((-R * .4, -R, 0), (R * .4, R, H + z))
def ascensor(M, H, niveles, w=3.4, cab=0.0):
    """Hueco de ascensor de celosia con cabina, puertas por nivel, contrapeso y sala de maquinas. Frente -Y."""
    a = w / 2; m = "pintura_gris"; n = int(H / 7)
    for sx in (-1, 1):
        for sy in (-1, 1): M.viga((sx * a, sy * a, 0), (sx * a, sy * a, H + 3), .26, .26, m, (0, 1, 0), False)
    for i in range(n + 1):
        z = min(H, i * H / n); [M.viga((-a, sy * a, z), (a, sy * a, z), .14, .16, m, None, False) for sy in (-1, 1)]; [M.viga((sx * a, -a, z), (sx * a, a, z), .14, .16, m, None, False) for sx in (-1, 1)]
        if i < n: z1 = (i + 1) * H / n; [M.viga((sx * a, -a if i % 2 else a, z), (sx * a, a if i % 2 else -a, z1), .09, .09, m, (1, 0, 0), False) for sx in (-1, 1)]; M.viga((-a if i % 2 else a, a, z), (a if i % 2 else -a, a, z1), .09, .09, m, (0, 1, 0), False)
    for sx in (-1, 1): M.viga((sx * (a - .2), .2, 0), (sx * (a - .2), .2, H), .1, .12, "acero", (0, 1, 0), False)
    [M.barra((x, .2, cab + 3), (x, .2, H + .5), .018, "acero_oscuro", 4) for x in (-.2, 0, .2)]; M.caja((-a + .28, -a + .2, cab + .1), (a - .28, a - .5, cab + 2.9), "pintura_blanca", sin="Y" if False else "y"); M.caja((-a + .3, -a + .25, cab + .12), (a - .3, a - .52, cab + .16), "chapa_diamante"); M.plano("y", -1, a - .53, -a + .3, cab + .16, a - .3, cab + 2.88, "inox_usado"); [M.plano("x", -sx, sx * (a - .3), -a + .2, cab + .16, a - .53, cab + 2.88, "inox_usado") for sx in (-1, 1)]; M.cuad((-.7, -.9, cab + 2.86), (.7, -.9, cab + 2.86), (.7, .6, cab + 2.86), (-.7, .6, cab + 2.86), "luz_calida", n=(0, 0, -1)); M.eng("ascensor", (0, -.1, cab + .16)); M.caja((a - .34, -a + .4, cab + 1.1), (a - .3, -a + .7, cab + 1.7), "acero_oscuro")
    M.caja((-.9, a - .4, H * .6), (.9, a - .12, H * .6 + 3.2), "hormigon_claro"); M.caja((-a - .3, -a - .3, H + 3), (a + .3, a + .3, H + 6), "chapa_gris")
    for z in niveles:
        for sx in (-1, 1): M.caja((sx * .02, -a - .08, z + .03), (sx * 1.2, -a - .02, z + 2.4), "pintura_amarilla" if sx > 0 else "pintura_amarilla", ch=.01, bd=.7) if z > 0 else M.caja((sx * 1.2, -a - .08, z + .03), (sx * 1.45, -a - .02, z + 2.4), "pintura_amarilla", ch=.01)
        M.caja((-a, -a - .06, z + 2.4), (a, -a + .06, z + 2.65), "pintura_gris_osc"); M.numero(int(z), (0, -a - .061, z + 2.525), (0, -1, 0), .18); M.caja((1.5, -a - .08, z + 1.1), (1.62, -a - .02, z + 1.4), "acero_oscuro") if z > 0 else None
    M.col((-a, -a, H), (a, a, H + 6)); M.col((-a, a - .15, 0), (a, a + .1, H)); [M.col((sx * a - .13, -a, 0), (sx * a + .13, a, H)) for sx in (-1, 1)]

def ensamblaje(M):
    W, D, H = 55.0, 45.0, 164.0; R = M.rnd; A = "acero_estructura"; NV = [15 * i for i in range(1, 10)]
    # --- piso
    for x0, x1, m in ((-W, -21, "hormigon"), (-21, 21, "epoxi_gris"), (21, W, "hormigon")): M.plano("z", 1, 0, x0, -D, x1, D, m, 4.4)
    M.col((-W - 1, -D - 12, -1), (W + 1, D + 1, 0)); M.plano("z", 1, -.0, -26, -D - 12, 26, -D, "hormigon", 4); [M.plano("x", s_, s_ * 26, -D - 12, -1.2, -D, 0, "hormigon") for s_ in (-1, 1)]; M.plano("y", -1, -D - 12, -26, -1.2, 26, 0, "hormigon")
    with M.hasta(1): [M.caja((x - .02, -D, -.01), (x + .02, D, .003), "hollin", sin="z", bd=0) for x in (-43, -32, -21, 21, 32, 43)]; [M.caja((-W, y - .02, -.01), (W, y + .02, .003), "hollin", sin="z", bd=0) for y in (-33, -22, -11, 11, 22, 33)]
    for sx in (-1, 1):  # rieles embutidos hasta el centro
        for q in (-.75, .75): x = sx * 8.5 + q; M.caja((x - .3, -D - 12, -.01), (x + .3, 14, .004), "hollin", sin="z", bd=0); M.caja((x - .075, -D - 12, -.01), (x + .075, 14, .012), "acero", sin="z", bd=.6)
        M.caja((sx * 8.5 - 1.6, 14, 0), (sx * 8.5 + 1.6, 14.5, 1.1), "pintura_roja", ch=.05); peligro(M, (sx * 8.5 - 1.55, 14, .6), (sx * 8.5 + 1.55, 14, .6), .5, (0, -1, 0), sep=.006); M.caja((sx * 13 - .35, -D, -.01), (sx * 13 + .35, 30, .008), "rejilla", sin="z"); M.caja((sx * 13 - .4, -D, -.02), (sx * 13 + .4, 30, .002), "hollin", sin="z", bd=0)
    circulo(M, (0, 0), 17.0, .35, "linea_amarilla", .006, 96, roto=.12); circulo(M, (0, 0), 10.5, .16, "linea_blanca", .006, 72, roto=.14); circulo(M, (0, 0), 4.6, .5, "acero", .007, 48, roto=0); circulo(M, (0, 0), 6.0, .1, "linea_roja", .006, 60, roto=.2)
    for a in range(8): c, s_ = math.cos(a * TAU / 8), math.sin(a * TAU / 8); linea(M, (11.5 * c, 11.5 * s_), ((22 if a % 2 == 0 else 18.6) * c, (22 if a % 2 == 0 else 18.6) * s_), .2, "linea_blanca", .006, .2)
    M.eng("base", (0, 0, .01)); M.calco("mira", (0, 0, .008), (0, 0, 1), 2.4, sep=.004); [M.numero(a * 45, (15.2 * math.cos(a * 45 * RAD), 15.2 * math.sin(a * 45 * RAD), .006), (0, 0, 1), .9, a * 45 - 90, sep=.004) for a in range(8)]
    for x in (-20.4, 20.4): linea(M, (x, -D + 1), (x, D - 6), .25, "linea_amarilla", .006, .3)
    for y0, y1, x in ((-40, -8, -23.0), (8, 32, -23.0), (-40, -8, 23.0), (8, 32, 23.0)): linea(M, (x, y0), (x, y1), .15, "linea_blanca", .006)
    peligro(M, (-20, -D + 1.0, 0), (20, -D + 1.0, 0), 1.6, sep=.006); M.calco("zona_carga", (-14.8, -D + 6, 0), (0, 0, 1), 1.5, 180, sep=.007); M.calco("zona_carga", (14.8, -D + 6, 0), (0, 0, 1), 1.5, 180, sep=.007); [M.calco("flecha_blanca", (x, y, 0), (0, 0, 1), 4, g, sep=.007) for x, y, g in ((-4.5, -34, 0), (4.5, -34, 180), (-4.5, -D - 7, 0))]
    for t, x, y, e in (("aceite", -6, -24, 4), ("aceite", 11, 20, 3), ("aceite", 25, -28, 2.5), ("aceite", -29, 33, 3), ("hollin", 16.5, -36, 5), ("aceite", -14.6, -13, 2.4), ("rasponazo", -2, -29, 5), ("rasponazo", 5, 24, 4), ("humedad", -27, -12, 5), ("humedad", 28, 38, 6), ("saltado", 3.5, -13, 2.6), ("saltado", -12, 8, 3.2), ("quemadura", 31, -38, 1.6), ("aceite", 2, -D - 6, 3), ("rasponazo", 12, -8, 3), ("humedad", -40, 20, 5)): mancha(M, (x, y, 0), t, e, sep=.0085)
    for k, y, g in ((-1.4, -26, 3), (1.4, -26, 3), (-11, 27, -30), (-9.6, 28, -30)): M.calco("negro_chorreado_0", (k, y, 0), (0, 0, 1), 16, g, .5, sep=.009)
    # --- paredes: zocalo de hormigon, chapa blanca vieja con panos cambiados, franjas traslucidas al fondo
    zb = 9.0
    def muro(eje, c, a0, a1, huecos=()):
        sg = -1 if c > 0 else 1; h2 = [(a, max(b, zb), c_, d) for a, b, c_, d in huecos if d > zb]; M.plano(eje, sg, c, a0, 0, a1, zb, "hormigon_claro", 3, [(a, b, c_, min(d, zb)) for a, b, c_, d in huecos if b < zb], .1); M.plano(eje, sg, c, a0, zb, a1, H, "chapa_blanca", 8, h2); M.plano(eje, -sg, c - sg * .8, a0 - .8, -1, a1 + .8, H + 1.6, "chapa_gris", 30, [(a, b if b > 0 else -1, c_, d) for a, b, c_, d in huecos])
        V = (lambda a, z, w=0: (c + sg * w, a, z)) if eje == "x" else (lambda a, z, w=0: (a, c + sg * w, z)); nn = (sg, 0, 0) if eje == "x" else (0, sg, 0)
        ya = set()
        for _ in range(10): a, z = a0 + 5.5 * R.randint(0, int((a1 - a0) / 5.5) - 2), 9 + 7.5 * R.randint(0, 19); ok = (a, z) not in ya and not any(a < h[2] and a + 5.5 > h[0] and z < h[3] and z + 7.5 > h[1] for h in huecos); ya.add((a, z)); m = R.choice(("chapa_gris", "chapa_gris", "chapa_azul", "pintura_vieja")); (M.cuad(V(a, z, .03), V(a + 5.5, z, .03), V(a + 5.5, z + 7.5, .03), V(a, z + 7.5, .03), m, n=nn) if ok else None)
        for _ in range(8): a, z = R.uniform(a0 + 3, a1 - 3), R.uniform(20, H - 15); (M.calco(R.choice(("oxido_chorreado_0", "oxido_chorreado_1", "oxido_chorreado_2", "negro_chorreado_0", "negro_chorreado_1")), V(a, z, .035), nn, R.uniform(8, 16), sep=.02) if not any(a - 3 < h[2] and a + 3 > h[0] and z - 8 < h[3] and z + 8 > h[1] for h in huecos) else None)
        for _ in range(3): a = R.uniform(a0 + 4, a1 - 4); (M.calco("humedad_%d" % R.randint(0, 1), V(a, 2.0, .0), nn, 4, sep=.012) if not any(a - 3 < h[2] and a + 3 > h[0] and h[1] < 5 for h in huecos) else None)
    fr = [(-31, 24, -23, 144), (23, 24, 31, 144)]; muro("y", D, -W, W, fr); muro("x", W, -D, D); muro("x", -W, -D, D); muro("y", -D, -W, W, [(-20, 0, 20, 150)])
    for a0, z0, a1, z1 in fr:
        for i in range(3): M.viga((a0 + i * 4, D + .3, z0), (a0 + i * 4, D + .3, z1), .25, .5, A, (0, 1, 0), False)
        for z in np.arange(z0, z1 + 1, 7.5): M.viga((a0, D + .3, z), (a1, D + .3, z), .5, .25, A, None, False)
        for i in range(2):
            for j in range(16): z = z0 + j * 7.5; M.cuad((a0 + i * 4, D + .4, z), (a0 + i * 4 + 4, D + .4, z), (a0 + i * 4 + 4, D + .4, z + 7.5), (a0 + i * 4, D + .4, z + 7.5), "pet_verde" if (i, j) in ((1, 3), (0, 11)) else "chapa_gris" if (i, j) in ((0, 6), (1, 12)) else "vidrio", n=(0, -1, 0), doble=True)
        [M.cuad((x, D, z0), (x, D + .8, z0), (x, D + .8, z1), (x, D, z1), A, n=(1 if x == a0 else -1, 0, 0)) for x in (a0, a1)]
    for a, b in (((-20, 0), (-20, 150)), ((20, 0), (20, 150))): M.cuad((a[0], -D, 0), (a[0], -D - .8, 0), (a[0], -D - .8, 150), (a[0], -D, 150), "hormigon_claro", n=(-a[0], 0, 0))
    M.cuad((-20, -D, 150), (20, -D, 150), (20, -D - .8, 150), (-20, -D - .8, 150), A, n=(0, 0, -1)); [M.col(a, b) for a, b in (((-W - .8, D, 0), (W + .8, D + .8, H)), ((-W - .8, -D - .8, 0), (-20, -D, H)), ((20, -D - .8, 0), (W + .8, -D, H)), ((-20, -D - .8, 150), (20, -D, H)), ((-W - .8, -D, 0), (-W, D, H)), ((W, -D, 0), (W + .8, D, H)))]
    for z in np.arange(zb + .3, H - 2, 7.5):  # largueros
        for sx in (-1, 1): M.viga((sx * (W - .2), -D, z), (sx * (W - .2), D, z), .4, .3, A, None, False); M.viga((sx * 20.6, -D + .2, z), (sx * W, -D + .2, z), .4, .3, A, None, False)
        [M.viga((x0, D - .2, z), (x1, D - .2, z), .4, .3, A, None, False) for x0, x1 in ((-W, -31), (-23, 23), (31, W))]
    # --- techo, cerchas, luminarias
    M.plano("z", -1, H, -W, -D, W, D, "chapa_blanca", 7.5); M.plano("z", 1, H + 1.6, -W - .8, -D - .8, W + .8, D + .8, "hormigon_claro", 30); YC = [-37.5, -22.5, -7.5, 7.5, 22.5, 37.5]
    for y in YC: cercha(M, (-W + 1.5, y, H - 9.5), (W - 1.5, y, H - 9.5), 8.6, 14, A, (.8, .8), (.45, .45))
    for x in (-41, -27.3, -13.7, 0, 13.7, 27.3, 41): cercha(M, (x, -D + .4, H - 8.4), (x, D - .4, H - 8.4), 7.2, 12, A, (.4, .4), (.25, .25))
    [M.vigaI((-W, y, H - .4), (W, y, H - .4), .7, .3, A) for y in np.arange(-42, 44, 5.25)]
    nl = 0
    for i, y in enumerate((-33, -15, 0, 15, 33)):
        for j, x in enumerate(np.linspace(-45, 45, 8)):
            z = H - 11.2; M.caja((x - .9, y - .9, z), (x + .9, y + .9, z + .5), "pintura_gris_osc"); roto = (i * 8 + j) in (11, 29); M.cuad((x - .8, y - .8, z - .01), (x + .8, y - .8, z - .01), (x + .8, y + .8, z - .01), (x - .8, y + .8, z - .01), "plastico_gris" if roto else "luz_fria", n=(0, 0, -1)); M.barra((x, y, z + .5), (x, y, z + 2.8), .05, "acero_oscuro", 4)
            if (i % 2 == 0) == (j % 2 == 0) and j in (1, 3, 4, 6) and not roto: M.luz((x, y, z - .05), (0, 0, -1), 4.0)
    # --- columnas monumentales y arriostres
    ys = [-44 + .6, -30, -17.8 - 1.4, 17.8 + 1.4, 30, 43.2]; YS = [-43.0, -30.0, -19.5, 19.5, 30.0, 43.0]
    for i, y in enumerate(YS): [columna_monumental(M, sx * (W - 2.2), y, "x", H - 9.5, i + 1) for sx in (-1, 1)]
    for i, x in enumerate((-36.5, -17.5, 0, 17.5, 36.5)): columna_monumental(M, x, D - 2.2, "y", H - 9.5, 7 + i)
    for i, x in enumerate((-38, -22.6, 22.6, 38)): columna_monumental(M, x, -D + 2.2, "y", H - 9.5, 12 + i)
    for sx in (-1, 1):
        for k in range(5):
            z0, z1 = 9 + k * 29, 9 + (k + 1) * 29; x = sx * (W - .9)
            for a, b in ((-43, -30), (30, 43)): M.viga((x, a, z0), (x, b, (z0 + z1) / 2), .45, .45, A, (1, 0, 0), False); M.viga((x, b, (z0 + z1) / 2), (x, a, z1), .45, .45, A, (1, 0, 0), False)
            M.viga((sx * 38, -D + 1, z0), (sx * 22.6, -D + 1, (z0 + z1) / 2), .45, .45, A, (0, 1, 0), False); M.viga((sx * 22.6, -D + 1, (z0 + z1) / 2), (sx * 38, -D + 1, z1), .45, .45, A, (0, 1, 0), False); M.viga((sx * 17.5, D - .9, z0), (0, D - .9, (z0 + z1) / 2), .45, .45, A, (0, 1, 0), False); M.viga((0, D - .9, (z0 + z1) / 2), (sx * 17.5, D - .9, z1), .45, .45, A, (0, 1, 0), False)
    # --- porton: guias, hojas apiladas arriba
    for sx in (-1, 1): M.extru(sC(1.6, 1.2, .1), (sx * 20.1, -D + .9, 0), (sx * 20.1, -D + .9, 160), A, (0, 1, 0) if sx > 0 else (0, -1, 0), False); [M.caja((sx * 20.0, -D + .1, z), (sx * 21.4, -D + 1.7, z + .5), "pintura_amarilla") for z in np.arange(10, 150, 20)]; peligro(M, (sx * 20.05, -D + .1, 1.6), (sx * 20.05, -D + 1.7, 1.6), 3, (-sx, 0, 0), sep=.01); M.col((sx * 20.1, -D, 0), (sx * 21.4, -D + 1.8, 150)); bolardo(M, (sx * 19.2, -D - 2, 0), 1.6, .25)
    for k in range(6): y = -D + .35 + k * .62; z0 = 150 + k * .9; M.caja((-20.4, y, z0), (20.4, y + .4, z0 + 9.5), "chapa_blanca" if k % 2 == 0 else "chapa_gris", sin="Y" if k < 5 else ""); M.caja((-20.4, y - .03, z0 - .3), (20.4, y + .43, z0 + .1), "pintura_naranja", bd=.7); 
    M.caja((-20.4, -D + 3.88, 153.5), (20.4, -D + 3.95, 154.6), "pintura_gris"); [M.viga((x, -D + 3.95, 154.2), (x, -D + 3.95, 163.8), .3, .3, A, (0, 1, 0), False) for x in np.linspace(-20, 20, 9)]; peligro(M, (-20, -D + 3.95, 154.05), (20, -D + 3.95, 154.05), .8, (0, 1, 0), sep=.01)
    # --- plataformas de trabajo a los dos lados, torres guia y galerias laterales
    for i, z in enumerate(NV):
        for sx in (-1, 1):
            with M.en(rz=0 if sx > 0 else 180): nivel_trabajo(M, z, i, ln=i in (1, 3, 5, 7))
        for sx in (-1, 1):
            a, b = sorted((sx * 50.2, sx * 51.9)); M.caja((a, -D + 1.2, z - .3), (b, D - 1.2, z), "chapa_diamante", sin="", paso=(None, 7, None)); M.col((a, -D + 1.2, z - .3), (b, D - 1.2, z)); xb = sx * 50.25
            for q0, q1 in ((-D + 1.3, -17.2), (17.2, D - 1.3)): baranda(M, [(xb, q0, z), (xb, q1, z)], MOVIL, 1.1, 4.0, False, .03, 3, viejo=.05)
            [M.viga((sx * 50.4, y, z - .4), (sx * 53, y, z - .4), .25, .25, A, None, False) for y in (-36, -24, -8, 8, 24, 36)]
    for sx in (-1, 1):
        for sy in (-1, 1): reticulado(M, (sx * 37, sy * 18.4, 0), (sx * 37, sy * 18.4, 141), 1.5, 1.5, 20 if M.q == 0 else 12, .14, .07, "pintura_blanca", lados=4, horiz=M.q == 0); M.caja((sx * 37 - 1.2, sy * 18.4 - 1.2, 0), (sx * 37 + 1.2, sy * 18.4 + 1.2, .7), "hormigon", ch=.05); M.col((sx * 37 - .8, sy * 18.4 - .8, 0), (sx * 37 + .8, sy * 18.4 + .8, 141))
        [M.viga((sx * 37, -18.4, z), (sx * 37, 18.4, z), .5, .7, "pintura_blanca", None, False) for z in (139.5,)]
    # galerias del fondo
    for z in (30, 60, 90, 120, 135):
        M.caja((-50.2, D - 7.6, z - .3), (50.2, D - 5.6, z), "chapa_diamante", paso=(7, None, None)); M.col((-50.2, D - 7.6, z - .3), (50.2, D - 5.6, z)); baranda(M, [(-41.4, D - 7.5, z), (41.6, D - 7.5, z)], MOVIL, 1.1, 4.0, True, .03, 3, viejo=.05); baranda(M, [(-44, D - 5.7, z), (44, D - 5.7, z)], MOVIL, 1.1, 6, False, .03, 3, viejo=0); [M.viga((x, D - 7.4, z - .4), (x, D - 3.8, z - .4), .3, .3, A, None, False) for x in (-36.5, -17.5, 0, 17.5, 36.5)]; [M.caja((x - 1.2, D - 6.8, z - .5), (x + 1.2, D - 6.5, z - .4), "luz_calida") for x in (-27, -9, 9, 27)]
    # --- escalera y ascensor
    with M.en((46.6, 36.2, 0)):
        torre_escalera(M, 2.6, 9.0, 0, 135, 3.75, 1.2)
        for sx in (-1, 1):
            for y in (-4.6, 4.6): M.viga((sx * 1.45, y, 0), (sx * 1.45, y, 139), .3, .3, "pintura_gris", (0, 1, 0), False)
        for z in np.arange(3.75, 139, 3.75): [M.viga((sx * 1.45, -4.6, z - .15), (sx * 1.45, 4.6, z - .15), .15, .2, "pintura_gris", None, False) for sx in (-1, 1)]; [M.viga((-1.45, y, z - .15), (1.45, y, z - .15), .15, .2, "pintura_gris", None, False) for y in (-4.6, 4.6)]
        for z in NV: M.caja((1.25, 3.0, z - .2), (3.7, 4.5, z), "chapa_diamante"); M.col((1.25, 3.0, z - .2), (3.7, 4.5, z)); M.numero(z, (0, -4.76, z + 1.0), (0, -1, 0), .8, sep=.02)
    with M.en((-46.6, 38.6, 0)): ascensor(M, 137, [0] + NV); [M.caja((-3.8, -2.9, z - .2), (3.0, -1.78, z), "chapa_diamante") or M.col((-3.8, -2.9, z - .2), (3.0, -1.78, z)) for z in NV]
    for i, z in enumerate([0] + NV): M.eng(f"nivel{i}", (-46.6, 34.4 if z == 0 else 36.2, z + .02), (0, 0, 1))
    # --- carrileras y puentes grua
    zr = 143.0
    for sx in (-1, 1): M.vigaI((sx * 50.4, -D + .8, zr - 1.6), (sx * 50.4, D - .8, zr - 1.6), 2.8, .9, A, None, True); M.caja((sx * 50.4 - .1, -D + .8, zr - .2), (sx * 50.4 + .1, D - .8, zr), "acero"); [M.viga((sx * 50.4, y, zr - 3.2), (sx * 52, y, zr - 3.2), 1.0, .8, A, None, True) for y in YS]
    with M.en((0, 31.2, zr), rz=90): puente_grua(M, 103, 0, 3.2, 17.0, 52, "pintura_amarilla", "250")
    with M.en((0, -31.2, zr), rz=90): puente_grua(M, 103, 0, 3.2, -25.0, 28, "pintura_naranja", "120")
    with M.en((36, 22.6, zr - 2.6)): M.caja((-1.6, -1.4, 0), (1.6, 1.4, 2.9), "pintura_amarilla", ch=.08); M.caja((-1.5, -1.45, .9), (1.5, -1.38, 2.5), "vidrio_oscuro"); [M.caja((sx * 1.58 - .04, -1.2, 1.0), (sx * 1.58 + .04, 1.0, 2.4), "vidrio_oscuro") for sx in (-1, 1)]
    # --- a nivel de piso
    for sx, y in ((-1, -36.5), (1, -36.5), (1, 24.5), (-1, 24.5)): puerta(M, (sx * W, y, 0), -90 if sx > 0 else 90, 1.1, 2.3, "pintura_azul", cartel="salida", dos=True); M.calco("salida", (sx * (W - .001), y, 3.0), (-sx, 0, 0), .5, sep=.01); M.caja((sx * (W - .5), y - .9, 3.4), (sx * W, y + .9, 3.7), "luz_calida")
    for i, (x, y, r_) in enumerate(((-W, -12, 90), (-W, -10.8, 90), (-W, -9.6, 90), (W, 9, -90), (W, 10.2, -90), (9, D, 0), (10.2, D, 0), (11.4, D, 0))):
        with M.en((x, y, 0), rz=r_): liviano(M, tablero, um=.05, w=1.15, h=2.3, d=.6, m="pintura_gris" if i != 4 else "pintura_vieja", puertas=2, cano_=9.0 if i % 3 == 0 else 0); M.col((-.58, -.6, 0), (.58, 0, 2.3))
    [matafuego(M, (sx * W, y, 1.0), -90 * sx) for sx, y in ((-1, -25), (1, 12))]; [M.calco(n_, p, k, t, sep=.012) for n_, p, k, t in (("casco_obligatorio", (-W, -33.6, 2.6), (1, 0, 0), 1.2), ("casco_obligatorio", (W, -33.6, 2.6), (-1, 0, 0), 1.2), ("prohibido_fumar", (22.6 + 3.2, -D, 2.6), (0, 1, 0), .8), ("sector_a", (-W, 4, 5.5), (1, 0, 0), 2.2), ("sector_b", (W, 0, 5.5), (-1, 0, 0), 2.2), ("velocidad_20", (-26, -D, 2.8), (0, 1, 0), 1.1), ("inflamable", (W, -14, 3), (-1, 0, 0), 1.2))]; [M.numero(n_, p, k, 5.5, sep=.02) for n_, p, k in (("1", (-W, -24.8, 13), (1, 0, 0)), ("1", (W, -24.8, 13), (-1, 0, 0)))]
    with M.en((-33, -31, 0), rz=200): medio_carenado(M)
    with M.en((33.5, -29, 0), rz=12): anillo_etapa(M)
    with M.en((-34, 29, 0), rz=100): tramo_en_cuna(M, 1.85, 11, "pintura_blanca")
    with M.en((43.8, -13, 0), rz=90): liviano(M, camioneta)
    with M.en((-27.4, -14.8, 0), rz=-20): liviano(M, montacargas)
    with M.en((-43.5, -13.5, 0), rz=90): liviano(M, contenedor, m="pintura_blanca")
    with M.en((27.8, 26.0, 0), rz=70): liviano(M, tijera, alto=9.0)
    with M.en((-27, 9, 0), rz=5): andamio(M, 3)
    for x, y, r_, m_, z in ((45.5, 6, 90, "pintura_azul", 0), (42.6, 6, 90, "pintura_naranja", 0), (45.5, 6, 91, "pintura_vieja", 2.6), (-45, 6, 90, "pintura_gris", 0)):
        with M.en((x, y, z), rz=r_): contenedor(M, 6.06, m_) if x == 42.6 else liviano(M, contenedor, sem=int(x + z), m=m_)
    with M.en((29, 35.2, 0), rz=94): liviano(M, motor_en_carro)
    # oficina de campo con ventanas
    with M.en((-24, 36.5, 0)): M.caja((-5, -2.6, .3), (5, 2.6, 3.4), "pintura_blanca", bd=.4); M.caja((-5.1, -2.7, 3.4), (5.1, 2.7, 3.55), "pintura_azul"); [M.caja((x - 1.1, -2.64, 1.2), (x + 1.1, -2.58, 2.6), "vidrio_oscuro") or M.caja((x - 1.18, -2.63, 1.12), (x + 1.18, -2.59, 2.68), "aluminio") for x in (-3.2, 3.2)]; puerta(M, (0, -2.6, .3), 0, .95, 2.1, "pintura_azul", antipanico=False); M.caja((-.8, -3.6, 0), (.8, -2.6, .28), "chapa_diamante"); M.col((-5, -2.6, 0), (5, 2.6, 3.5)); M.col((-.8, -3.6, 0), (.8, -2.6, .28)); M.calco("personal", (1.4, -2.602, 1.9), (0, -1, 0), .3); M.calco("oxido_chorreado_1", (-1.4, -2.602, 2.6), (0, -1, 0), 1.2); aire(M, (2.5, 0, 3.55), (2, 1.4, 1.2))
    for x, y, t_, r_ in ((26, -38.5, (3, 2.2, 2.4), 5), (29.4, -38.8, (2.4, 2, 1.8), -4), (26.2, -38.4, None, 0), (-26, 22, (2.6, 2, 2), 12), (43, 17, (3.2, 2.4, 2.6), 90), (39.5, 16.6, (2, 1.6, 1.5), 80), (-44.5, 17.8, (2.6, 2.2, 2.2), 88), (-25.4, -39.4, (2.2, 1.8, 1.6), -8), (24.6, 16.8, (1.6, 1.2, 1.1), 20)): cajon(M, (x, y, 0), t_, r_, col=True) if t_ else cajon(M, (x, y, 2.4), (1.8, 1.4, 1.2), 14)
    for x, y in ((24.6, -12), (25.3, -12.3), (24.9, -11.4), (-24.8, 26.4), (-25.4, 26.9), (45.6, 21), (46.2, 21.4)): tacho(M, (x, y, 0), R.choice(("pintura_azul", "oxidado", "pintura_negra", "pintura_vieja")), n=12, oxido=False); M.col((x - .3, y - .3, 0), (x + .3, y + .3, .88))
    carrete(M, (26, 12, 0), 1.3, 1.1, rz=20); carrete(M, (28.4, 13, 0), 1.0, .9, m="plastico_naranja", rz=60); carrete(M, (-26.5, -24, 0), 1.2, 1.0, rz=-30)
    for a in np.arange(0, 360, 30): [cono(M, (19.2 * math.cos(a * RAD), 19.2 * math.sin(a * RAD), 0))] if a % 60 == 30 else None
    for x, y, r_ in ((22.6, -20, 90), (22.6, -17.2, 90), (-22.8, 14, 88), (-22.7, 16.9, 93)):
        with M.en((x, y, 0), rz=r_): liviano(M, barrera)
    with M.en((40.5, -38.5, 0)): liviano(M, bidones_gas, um=.03, n=7)
    with M.en((49.6, -24, 0), rz=-90): estanteria(M, 3, 2.7, 1.1)
    with M.en((-49.6, 0 - 2, 0), rz=90): liviano(M, banco_trabajo, um=.05, w=3)
    with M.en((-49.6, 2.0, 0), rz=90): liviano(M, banco_trabajo, um=.05, sem=11, w=3)
    # --- canerias, bandejas, cables
    for i, (y, r_, m_) in enumerate(((D - 1.0, .3, "pintura_roja"), (D - 1.3, .16, "pintura_azul"), (D - 1.1, .12, "galvanizado"))): x = 41.5 + i * .8; M.tubo([(x, y, 0), (x, y, 150 - i * 3)], r_, m_, 8); [M.torno([(r_ + .02, -.05), (r_ + .1, -.05), (r_ + .1, .05), (r_ + .02, .05)], m_, 8, c=(x, y, z)) for z in np.arange(6, 146, 24)] if M.q == 0 else None
    M.tubo([(-W + .8, -28, 7.5), (-W + .8, 28, 7.5)], .22, "pintura_roja", 10); M.tubo([(W - .8, -28, 7.5), (W - .8, 28, 7.5)], .22, "pintura_roja", 10); valvula(M, (W - .8, 26, 1.4), .15, (0, 0, 1), (-1, 0, 0), "pintura_roja"); M.tubo([(W - .8, 26, 0), (W - .8, 26, 7.5)], .15, "pintura_roja", 10)
    M.tubo([(-30, D - 3.6, 12), (30, D - 3.6, 12)], 1.0, "galvanizado", 18); [M.torno([(1.0, -.08), (1.05, 0), (1.0, .08)], "galvanizado", 18, c=(x, D - 3.6, 12), eje=(1, 0, 0)) for x in np.arange(-28, 30, 4)]; [M.caja((x - 1, D - 4.9, 11.4), (x + 1, D - 4.5, 12.3), "pintura_gris") for x in (-24, -12, 0, 12, 24)]
    bandeja(M, (-W + 1.6, -26, 6.2), (-W + 1.6, 26, 6.2), .8, cables=4, paso=3.0); bandeja(M, (W - 1.6, -26, 6.2), (W - 1.6, 26, 6.2), .8, cables=4, paso=3.0)
    for i in range(10): a = R.uniform(-15, 15); sx = R.choice((-1, 1)); k = R.randint(0, 7); cable(M, (sx * 24.2, a * .9 if abs(a) > 11 else math.copysign(12, a), NV[k] - .3), (sx * 24.2, (a * .9 if abs(a) > 11 else math.copysign(12, a)) + R.uniform(-3, 3), NV[k + 1] - .4), -0.0, .04, R.choice(("goma", "plastico_naranja", "plastico_azul")), 3, 4)
    for sx, y, z in ((-1, -14, 45), (1, 12.4, 75), (1, -13, 30), (-1, 13, 105)): cable(M, (sx * 24.1, y, z - .4), (sx * 24.6, y + 3, z - .4), 6, .05, "goma", 8, 5)
    for x, y in ((-18.6, -40), (18.6, -40), (-18.6, -26), (18.6, -26)): M.caja((x - .5, y - .5, 0), (x + .5, y + .5, .04), "acero_oscuro") 
    for sx in (-1, 1): reflector(M, (sx * 24.5, -D + 4.6, 24), (-sx * .8, .9, -.75), 2.2); M.viga((sx * 24.5, -D + 3.2, 24.6), (sx * 24.5, -D + 4.7, 24.6), .2, .2, A)

MODELOS = [Modelo("garaje_interior", garaje, .9, (.09, .35), None, 64), Modelo("taller_interior", taller, 2.0, (.22, .8), None, 48),
           Modelo("ensamblaje_interior", ensamblaje, 6.0, (.5, 2.4), None, 40)]
def ver_garaje(p, a):
    V = {"a": ((.9, -3.0, 1.65), (-.1, 1.4, 1.0), 20), "b": ((-2.6, -1.9, 1.7), (1.5, 1.8, .9), 20), "c": ((2.3, 2.1, 1.7), (-3.0, -.6, .9), 18), "d": ((1.5, 1.9, 1.7), (.2, -3.6, 1.2), 18), "e": ((-.35, -.35, 1.5), (.15, .8, .95), 24), "f": ((-.6, 1.5, 1.6), (.3, 3.2, 1.45), 22), "g": ((-2.0, .3, 1.6), (3.4, -.6, 1.1), 22), "x": ((7, -9, 4), (0, 0, 1.4), 30)}
    for k in a or V: foto(p, f"{TMP}/garaje_{k}.jpg", V[k][0], V[k][1], V[k][2], (1200, 800), 20, sol=(5, 32, 250), aire=1.0, luces=22, exp=.6)
def ver_taller(p, a):
    V = {"a": ((5.5, -11.0, 1.75), (-3, 6, 3.2), 18), "b": ((-6.5, -10.5, 1.75), (8, 4, 3.0), 18), "c": ((7.5, 6.6, 3.3 + 1.7), (-8, -4, 2.5), 18), "d": ((-3, -1.5, 1.75), (-7.5, 12, 2.2), 20), "e": ((3.5, -6.5, 1.75), (13, -5, 1.6), 20), "f": ((0, 6, 1.75), (0, -16, 5.5), 18), "x": ((26, -38, 14), (0, 0, 7), 32), "g": ((4, 2, 1.7), (12, 9, 2.4), 22)}
    for k in a or V: foto(p, f"{TMP}/taller_{k}.jpg", V[k][0], V[k][1], V[k][2], (1200, 800), 20, sol=(5, 36, 250), aire=1.0, luces=700, exp=.3)
def ver_ensamblaje(p, a):
    V = {"a": ((14, -38, 1.75), (-6, 30, 45), 14), "b": ((-19, -40, 1.75), (30, 10, 14), 16), "c": ((0, -20, 60), (10, 40, 45), 14), "d": ((-32.5, 9, 61.7), (30, -12, 52), 16), "k": ((30, 14, 53), (35.0, 45, 50), 26), "e": ((0, 0, 1.75), (3, 18, 160), 12), "f": ((18, 34, 1.75), (-4, -45, 40), 14), "x": ((90, -150, 60), (0, 0, 75), 24), "g": ((20, 22, 1.7), (46, 36, 14), 18), "h": ((-20, 5, 1.7), (-46, -20, 6), 20), "o": ((0, 0, 400), (0, 0.01, 0), 60)}
    for k in a or V: foto(p, f"{TMP}/ens_{k}.jpg", V[k][0], V[k][1], V[k][2], (1200, 800), 20, sol=(5, 36, 250), aire=1.0, luces=30000, exp=.2)
FOTOS = {"garaje_interior": ver_garaje, "taller_interior": ver_taller, "ensamblaje_interior": ver_ensamblaje}
if __name__ == "__main__": principal("interiores", MODELOS, FOTOS)

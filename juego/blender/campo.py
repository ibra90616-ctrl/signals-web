"""Campo de lanzamiento de un club de cohetes -> datos/modelos/campo.imp. Sin piso propio: el mismo lugar sirve para el pasto de Florida y para el lago seco.

Carpas, mesas con sus cosas, consola de encendido con cable, soga de seguridad, manga de viento, banos quimicos, trailer, casilla y utileria.
Uso: campo.py | campo.py solo id... (paquete campo_prueba.imp en $PRUEBA) | campo.py tris [id...] | campo.py ao id...
"""
import sys, os
os.environ.setdefault("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/campo")
from centro import *
import centro as C
B, _u = C.B, C._u
UP = np.array((0, 0, 1.)); NF, NA, NI, ND = (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0)
V3 = lambda *a: np.array(a, float); C.ALZA = .012
def letras(M, *a, **k): C.letras(M, *a, **k) if M.q < 2 else None   # de lejos no se leen

# ================================================================= piezas sueltas
def cohete(M, L=1.3, r=.033, mc="pintura_blanca", mn="pintura_roja", ma="pintura_azul", aletas=3, banda=None, giro=20, calco_=None, larga=.16):
    """Modelo de cohete parado en el origen (cola en z = 0): cuerpo, ojiva, aletas, botones de riel y motor."""
    n = 20 if L > 1 else 14; lo = L * .17; M.cil((0, 0, .02), (0, 0, L - lo), r, mc, n, tapas="0", bd=.6); M.cil((0, 0, 0), (0, 0, .04), r * .6, "carton", 12); M.torno([(r * 1.0, L - lo)] + [(r * math.sin(math.acos(max(-1, min(1, t)))) if t < 1 else 0, L - lo + lo * t) for t in (.3, .55, .75, .9, 1)], mn, n, arista=60, bd=.6)
    if banda: M.cil((0, 0, L * .5), (0, 0, L * .62), r * 1.012, banda, n, tapas=""); M.cil((0, 0, L * .3), (0, 0, L * .32), r * 1.012, "cinta_plata", n, tapas="")
    e = max(.0025, r * .07); h = L * larga; b = r * 2.3
    for i in range(aletas):
        with M.en(rz=giro + 360 * i / aletas): S = [(r * .95, .03), (r + b, -.02 * L), (r + b, h * .45), (r * .95, h)]; M.poli3([(x, -e, z) for x, z in S], ma, bd=.7); M.poli3([(x, e, z) for x, z in S[::-1]], ma, bd=.7); [M.cuad((p[0], -e, p[1]), (q[0], -e, q[1]), (q[0], e, q[1]), (p[0], e, p[1]), ma, bd=.8) for p, q in zip(S[:3], S[1:])]
    with M.hasta(0): [M.cil((0, -r, z), (0, -r - .012, z), .006, "plastico_blanco", 8) for z in (L * .12, L * .45)]
    if calco_: M.calco_cil(calco_, r, -90 + 40, L * .45, min(.16, r * 2.6))
def mesa_base(M, w=.915, d=.38, h=.74, m="plastico_viejo_blanco"):
    """Mesa plegable de plastico con patas de cano."""
    M.caja((-w, -d, h - .045), (w, d, h), m, ch=.014, bd=.6); g = "pintura_gris"
    for s in (-1, 1): x = s * (w - .2); M.tubo([(x, -d + .07, 0), (x, -d + .07, h - .12), (x, d - .07, h - .12), (x, d - .07, 0)], .0135, g, 7, codo=.05); M.barra((x, -d + .07, .2), (x, d - .07, .2), .011, g, 6); M.barra((x, 0, h - .12), (x - s * .34, 0, h - .05), .009, g, 5); [M.cil((x, t * (d - .07), 0), (x, t * (d - .07), .03), .018, "goma", 8) for t in (-1, 1)]
    M.calco("rasponazo_0", (w * .5, d * .3, h), (0, 0, 1), .16, 20); M.calco("aceite_1", (-w * .45, -d * .4, h), (0, 0, 1), .22); M.calco("humedad_1", (w * .1, 0, h), (0, 0, 1), .5); M.col((-w, -d, 0), (w, d, h))
def hoja(M, p, rz=0, w=.21, h=.28, m="papel", que=None):
    with M.en(p, rz=rz): M.caja((-w / 2, -h / 2, 0), (w / 2, h / 2, .0018), m, sin="z", bd=.1); M.calco(que, (0, 0, .0019), (0, 0, 1), min(h * .75, w * .86 / B._calco_uv(que)[4]), sep=.0008) if que else None
def handy(M, p, rz=0):
    with M.en(p, rz=rz): M.caja((-.03, -.02, 0), (.03, .02, .12), "plastico_viejo_negro", ch=.006); M.barra((.018, 0, .12), (.02, 0, .27), .005, "goma", 6); M.caja((-.02, -.0215, .06), (.02, -.0195, .1), "plastico_gris"); M.cil((-.014, 0, .12), (-.014, 0, .135), .008, "plastico_naranja", 8)
def vaso(M, p, m="papel"): M.torno([(0, 0), (.028, 0), (.038, .1), (.0365, .1), (.027, .004), (0, .004)], m, 14, c=p)
def nevera(M, p=(0, 0, 0), rz=0, m="plastico_viejo_rojo"):
    """Conservadora de camping con tapa blanca y manija."""
    with M.en(p, rz=rz): M.loft([[(x * k, y * k, z) for x, y in sRR(.6, .36, .05, 3)] for z, k in ((0, .93), (.03, .95), (.33, 1))], m, liso=50, tapas=(True, False), bd=.5); M.loft([[(x * k, y * k, z) for x, y in sRR(.62, .38, .05, 3)] for z, k in ((.33, 1), (.385, 1), (.41, .93))], "plastico_viejo_blanco", liso=50, tapas=(True, True), bd=.6); M.tubo([(-.31, 0, .3), (-.34, 0, .43), (.34, 0, .43), (.31, 0, .3)], .009, "plastico_viejo_blanco", 6, codo=.05); M.calco("peg_club", (.1, -.182, .18), NF, .11, 7); M.calco("peg_cohete", (-.12, -.182, .2), NF, .12, -9); M.calco("rasponazo_1", (0, .183, .2), NA, .14); M.col((-.31, -.19, 0), (.31, .19, .42))

# ================================================================= carpas y mesas
def carpa(M, tela="nylon_azul", texto="CLUB DE COHETES", ml="pintura_blanca", cinta=(.35, .3)):
    """Gazebo plegable de 3 x 3 m, frente -Y: lona lavada por el sol, faldon con el nombre, bolsas de arena en las patas, un remiendo y un farol."""
    a, h, H, R = 1.5, 2.08, 2.98, M.rnd; g, al = "pintura_blanca", "aluminio"
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (a - .05), sy * (a - .05); M.caja((x - .02, y - .02, .008), (x + .02, y + .02, 1.16), g, bd=.7); M.caja((x - .0145, y - .0145, 1.16), (x + .0145, y + .0145, h), al); M.caja((x - .065, y - .065, 0), (x + .065, y + .065, .008), "galvanizado"); M.caja((x - .027, y - .027, 1.1), (x + .027, y + .027, 1.18), "plastico_viejo_negro", ch=.005); M.caja((x - .03, y - .03, h - .07), (x + .03, y + .03, h), "plastico_viejo_negro", ch=.005)
            if (sx, sy) != (1, 1): M.esfera((x + sx * .05, y + sy * .02, .1), .19, "tela_gris" if sx < 0 else "tela_naranja", 12, esc=(1, .72, .55)); M.barra((x, y, .16), (x + sx * .04, y, .3), .012, "tela_gris", 5)
    for k in range(4):   # tijeras de cada lado
        with M.en(rz=90 * k):
            y = -a + .05
            for x0 in (-a + .05, 0): d = a - .05; M.barra((x0, y - .008, h - .4), (x0 + d, y - .008, h - .05), .0105, al, 5); M.barra((x0, y + .012, h - .05), (x0 + d, y + .012, h - .4), .0105, al, 5); M.cil((x0 + d / 2, y - .02, h - .225), (x0 + d / 2, y + .024, h - .225), .012, "plastico_viejo_negro", 8)
            M.barra((a - .05, y, h - .02), (.0, .0, H - .05), .011, al, 5)
    M.barra((0, 0, h - .35), (0, 0, H - .03), .016, al, 6); nu = (6, 3, 1)[M.q]; nt = (5, 3, 1)[M.q]; borde = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    def aro(t, z=0.0, sal=0.0):
        P = []
        for i in range(4):
            (x0, y0), (x1, y1) = borde[i], borde[(i + 1) % 4]
            for j in range(nu): s = j / nu; w = 4 * s * (1 - s); q = (a + sal) * (1 - t) - .05 * w * t * (1 - t) * 4; P.append(((x0 + (x1 - x0) * s) * q, (y0 + (y1 - y0) * s) * q, h + (H - h) * t + z - .09 * w * (1 - t) * (.35 + 2.4 * t)))
        return P
    M.loft([aro(.97 * i / nt) for i in range(nt + 1)], tela, liso=32, bd=.2); M.poli3(aro(.97), tela); fal = [[(x * 1.012, y * 1.012, z - .23 - .018 * math.sin(i * 1.7) + (.03 if i % 2 else 0)) for i, (x, y, z) in enumerate(aro(0))], aro(0)]; M.loft(fal, tela, liso=20, bd=.25)
    if texto: letras(M, texto, (0, -a * 1.012 - .004, h - .155), (0, -1, -.05), .135, ml, .002, ancho=2.45); letras(M, texto, (0, a * 1.012 + .004, h - .155), (0, 1, -.05), .135, ml, .002, ancho=2.45)
    with M.hasta(1):
        zf = lambda t: h + (H - h) * t; x, t = cinta; M.cuad(*[(x + u, -a * (1 - t_) - .012, zf(t_) - .055) for u, t_ in ((-.16, t), (.12, t), (.14, t + .05), (-.14, t + .06))], "cinta_plata", n=(0, -1, 1), bd=.4); M.tubo([(-a + .05, a - .05, h - .04), (-a - .75, a + .8, .04)], .004, "cuerda", 4, bd=0); M.cil((-a - .75, a + .8, -.1), (-a - .78, a + .83, .14), .009, "oxidado", 6)
        M.barra((0, 0, h - .35), (0, 0, h - .5), .004, "cuerda", 4); M.torno([(0, 0), (.05, .0), (.05, .02), (.045, .13), (.055, .15), (.02, .19), (0, .19)], ["plastico_viejo_negro", "plastico_viejo_negro", "luz_calida", "plastico_viejo_verde", "plastico_viejo_verde", "plastico_viejo_verde"], 14, c=(0, 0, h - .69), arista=40)
    M.luz((0, 0, h - .7), (0, 0, -1), .55); M.calco("humedad_0", (.9, -1.0, h + .27), _u((0, -.9, 1.5)), .5, sep=.03); [M.col((sx * (a - .05) - .06, sy * (a - .05) - .06, 0), (sx * (a - .05) + .06, sy * (a - .05) + .06, h)) for sx in (-1, 1) for sy in (-1, 1)]
def mesa_club(M):
    """Mesa de inscripcion: planillas con piedras encima, notebook, megafono, handies, caja chica, termo y cartel colgado al frente (-Y)."""
    mesa_base(M); h = .74
    with M.hasta(1):
        with M.en((-.1, -.02, h), rz=4): M.caja((-.17, -.12, 0), (.17, .12, .018), "plastico_viejo_negro", ch=.004); M.caja((-.155, -.02, .018), (.155, .1, .0195), "plastico_gris"); [M.poli3(q, m) for q, m in (([(-.17, -.12, .016), (-.17, -.18, .235), (.17, -.18, .235), (.17, -.12, .016)][::-1], "plastico_viejo_negro"), ([(-.17, -.112, .016), (-.17, -.172, .235), (.17, -.172, .235), (.17, -.112, .016)], "plastico_viejo_negro"), ([(-.155, -.109, .03), (-.155, -.166, .225), (.155, -.166, .225), (.155, -.109, .03)], "pantalla"))]; M.calco("peg_cohete", (0, -.1545, .13), _u((0, -1, -.27)), .1, 6)
        hoja(M, (.32, .08, h), 8, que="pizarra"); hoja(M, (.34, .05, h + .002), -6); hoja(M, (.55, .1, h), 14, que="marcador_1"); M.esfera((.4, .16, h + .02), .035, "roca", 8, esc=(1.2, .9, .7)); M.esfera((.58, .19, h + .02), .03, "roca", 8, esc=(1, 1.2, .7)); M.caja((-.5, .0, h), (-.27, .3, h + .006), "contrachapado"); hoja(M, (-.385, .14, h + .006), 0, que="marcador_3"); M.caja((-.42, .27, h + .006), (-.35, .3, h + .018), "acero"); M.cil((.24, -.1, h + .004), (.36, -.13, h + .004), .004, "plastico_azul", 6); M.cil((-.52, .1, h + .004), (-.6, .2, h + .004), .004, "plastico_negro", 6)
        with M.en((-.72, .02, h + .115), rz=35, ry=90): M.torno([(.03, -.2), (.032, -.12), (.05, -.02), (.115, .12), (.12, .125), (.11, .12), (.045, -.02), (0, -.03)], ["plastico_viejo_blanco", "plastico_viejo_blanco", "plastico_viejo_rojo", "plastico_viejo_rojo", "plastico_viejo_blanco", "plastico_viejo_blanco", "plastico_viejo_negro"], 20, arista=40); M.caja((.03, -.014, -.12), (.1, .014, -.085), "plastico_viejo_negro", ch=.005)
        handy(M, (.72, -.1, h), 20); handy(M, (.8, -.04, h), -15); M.caja((.62, .1, h), (.86, .28, h + .09), "pintura_gris", ch=.006, bd=.8); M.barra((.7, .19, h + .09), (.78, .19, h + .105), .005, "acero", 5); M.torno([(0, 0), (.045, 0), (.05, .02), (.05, .22), (.035, .25), (.04, .3), (0, .305)], "inox_usado", 16, c=(-.62, .26, h), arista=40); vaso(M, (-.5, .33, h)); vaso(M, (.14, .28, h)); vaso(M, (.2, .22, h), "plastico_viejo_rojo")
    M.caja((-.62, -.392, .36), (.62, -.384, .68), "carton_pintado", bd=.7); letras(M, "INSCRIPCION", (0, -.392, .58), NF, .085, "pintura_azul", .002, ancho=1.08); letras(M, "CHECK-IN", (0, -.392, .44), NF, .07, "pintura_roja", .002, ancho=.6); [M.caja((x - .03, -.394, .64), (x + .03, -.391, .75), "cinta_plata", bd=.2) for x in (-.55, .55)]; C.carton(M, (-.45, .1, 0), (.4, .34, .3), 12); C.carton(M, (.35, .05, 0), (.5, .36, .34), -8, abierta=True)
def mesa_armado(M):
    """Mesa de preparacion: un cohete sobre su cuna, tubos de motor, epoxi, cintas, herramientas y un paracaidas doblado."""
    mesa_base(M, m="plastico_viejo_gris"); h = .74
    for x in (-.45, .25): M.caja((x - .02, -.13, h), (x + .02, .13, h + .07), "contrachapado", bd=.6); [M.caja((x - .02, y - .012, h + .07), (x + .02, y + .012, h + .12), "contrachapado", bd=.6) for y in (-.09, .09)]
    with M.en((-.78, 0, h + .115), ry=90): cohete(M, 1.62, .047, "pintura_blanca", "pintura_naranja", "pintura_azul", 3, "pintura_azul", 30, "peg_club")
    with M.hasta(1):
        [M.cil((-.8 + i * .07, .29, h), (-.8 + i * .07, .29, h + .2 - .03 * i), .02, m, 12) for i, m in enumerate(("carton", "carton", "pintura_negra"))]; [M.torno([(0, 0), (.026, 0), (.026, .1), (.01, .13), (.01, .15), (0, .15)], m, 12, c=(x, .3, h), arista=40) for x, m in ((-.5, "plastico_viejo_blanco"), (-.43, "plastico_viejo_amarillo"))]; C.rollo(M, (-.26, .28, h)); C.rollo(M, (-.15, .3, h), m="cinta_aislante"); C.trapo(M, (.05, .27, h + .002), (.26, .2), .035, 15, "nylon_naranja"); M.caja((.42, .16, h), (.72, .33, h + .1), "plastico_viejo_rojo", ch=.008); M.caja((.42, .15, h + .1), (.72, .165, h + .24), "plastico_viejo_rojo", ch=.006); [M.cil((.46 + i * .05, .2, h + .06), (.47 + i * .05, .3, h + .13), .008, m, 6) for i, m in enumerate(("plastico_viejo_amarillo", "plastico_viejo_azul", "plastico_viejo_negro", "acero"))]
        hoja(M, (.62, -.24, h), -12, que="marcador_2"); M.caja((.1, -.32, h), (.3, -.22, h + .012), "acero"); M.cil((-.1, -.27, h + .006), (.02, -.3, h + .006), .006, "plastico_naranja", 6); vaso(M, (.82, .1, h)); M.calco("salpicadura_blanca", (-.3, -.26, h), (0, 0, 1), .2); M.calco("regla", (-.55, -.32, h), (0, 0, 1), .03, ancho=.5); C.carton(M, (-.3, .05, 0), (.55, .4, .36), 4, abierta=True); C.carton(M, (.42, 0, 0), (.42, .42, .3), -14); C.carton(M, (.44, 0, .3), (.36, .3, .24), 8)
def pizarra_club(M):
    """Caballete con la lista de vuelos del dia."""
    for s in (-1, 1): M.viga((s * .42, -.02, 0), (s * .36, .06, 1.55), .035, .045, "madera_vieja", bd=.6)
    M.viga((0, .5, 0), (0, .08, 1.45), .035, .045, "madera_vieja", bd=.6); M.barra((-.38, .02, .3), (0, .4, .3), .004, "cuerda", 4)
    with M.en((0, .0, .56), rx=-3): M.caja((-.46, -.02, 0), (.46, 0, .95), "pintura_verde", ch=.004, bd=.6); [M.caja(a, b, "madera") for a, b in (((-.48, -.03, -.03), (.48, .005, .0)), ((-.48, -.03, .95), (.48, .005, .98)), ((-.49, -.03, -.03), (-.46, .005, .98)), ((.46, -.03, -.03), (.49, .005, .98)))]; letras(M, "VUELOS DE HOY", (0, -.0205, .86), NF, .055, "pintura_blanca", .001, ancho=.7); [M.calco("marcador_%d" % (i % 5), (-.12 + .1 * (i % 2), -.021, .72 - i * .16), NF, .1, M.rnd.uniform(-2, 2), ancho=.55) for i in range(5)]; M.calco("peg_cohete", (.33, -.021, .3), NF, .16, 12); M.caja((-.3, -.07, -.03), (.1, -.03, -.015), "madera"); M.cil((-.2, -.05, -.008), (-.12, -.05, -.008), .006, "plastico_blanco", 6)
    M.col((-.46, -.1, 0), (.46, .5, 1.55))

# ================================================================= encendido y seguridad
def consola_encendido(M):
    """Consola de encendido sobre una mesita con sombrilla. El tablero mira a quien la maneja (+Y); el cable sale hacia el cohete (-Y) y termina en (0, -0,7, 0,01)."""
    h = .8; M.caja((-.42, -.28, h - .02), (.42, .28, h), "contrachapado", bd=.7)
    for s in (-1, 1): [M.viga((s * .36, t * .24, 0), (s * .33, t * .1, h - .02), .035, .035, "madera_vieja", bd=.6) for t in (-1, 1)]; M.viga((s * .355, -.2, .25), (s * .355, .2, .25), .03, .035, "madera_vieja", bd=.6)
    M.viga((-.35, 0, .27), (.35, 0, .27), .03, .035, "madera_vieja", bd=.6)
    with M.en((-.06, 0, h)):   # valija amarilla abierta con el tablero inclinado
        w, d = .25, .17; S = lambda z, k: [(x * k, y * k, z) for x, y in sRR(2 * w, 2 * d, .03, 2)]; m = "plastico_viejo_amarillo"; M.loft([S(0, .96), S(.02, 1), S(.12, 1)], m, liso=40, tapas=(True, False), bd=.7); M.caja((-w + .015, -d + .015, .1), (w - .015, d - .015, .112), "pintura_negra", sin="z"); M.caja((-w, -d - .03, .12), (w, -d + .0, .125 + .3), m, ch=.02, bd=.7); M.caja((-w + .02, -d + .0, .14), (w - .02, -d + .004, .4), "espuma_naranja")
        M.calco("peligro", (0, -d + .005, .3), NA, .12, 3); M.calco("peg_llama", (.17, -d + .005, .33), NA, .07, -10); M.calco("rasponazo_2", (.05, -d - .031, .28), NF, .2); M.calco("explosivo", (-.1, -d - .031, .3), NF, .1)
        z = .112; M.cil((.15, .03, z), (.15, .03, z + .025), .042, "acero", 16); M.cil((.15, .03, z + .025), (.15, .03, z + .045), .033, "plastico_viejo_rojo", 16); [(M.cil((-.2 + i * .055, .1, z), (-.2 + i * .055, .1, z + .012), .009, "acero", 8), M.barra((-.2 + i * .055, .1, z + .01), (-.2 + i * .055, .11 if i != 2 else .085, z + .035), .0035, "acero", 5), M.cil((-.2 + i * .055, .055, z), (-.2 + i * .055, .055, z + .008), .006, "led_verde" if i != 2 else "led_rojo", 8)) for i in range(5)]
        M.cil((-.17, -.04, z), (-.17, -.04, z + .015), .016, "laton", 12); M.caja((-.173, -.055, z + .015), (-.167, -.025, z + .045), "acero"); M.tubo([(-.17, -.03, z + .04), (-.15, .0, z + .01), (-.14, .01, z + .004)], .0025, "cuerda", 4); C.manometro(M, (-.05, -.06, z), (0, .3, 1), .035); C.manometro(M, (.03, -.06, z), (0, .3, 1), .035); [M.caja((-.22 + i * .055, .125, z), (-.18 + i * .055, .138, z + .001), "cinta_plata", bd=0) for i in range(5)]
    M.tubo([(-.06, -.17, h + .05), (-.05, -.26, h + .06), (-.03, -.36, h - .1), (.02, -.4, .2), (0, -.5, .012), (0, -.7, .01)], .008, "plastico_viejo_naranja", 6, codo=.06)
    # bateria de auto en el piso, con pinzas, y un rollo de cable de repuesto
    M.caja((.14, .0, 0), (.38, .17, .18), "plastico_viejo_negro", ch=.006); M.caja((.14, .0, .18), (.38, .17, .195), "plastico_viejo_gris", ch=.004)
    for x, q in ((.19, "plastico_viejo_rojo"), (.33, "plastico_viejo_negro")): M.cil((x, .05, .195), (x, .05, .215), .01, "acero", 8); M.caja((x - .015, .02, .2), (x + .015, .1, .235), q, ch=.005); M.tubo([(x, .1, .22), (x - .06, .22, .4), (x - .2, .16, h - .1), (x - .3, -.14, h + .03)], .006, q, 5, codo=.08)
    C.manguera(M, (-.22, .05, .04), .16, 4, .008, "plastico_viejo_naranja"); hoja(M, (.28, .1, h), 12, que="marcador_4"); handy(M, (.34, -.14, h), 30)
    # sombrilla de playa clavada al lado
    x, y, H = .62, .12, 2.18; M.barra((x, y, -.1), (x - .1, y - .02, H), .016, "aluminio", 8); n = 8; c = V3(x - .1, y - .02, H + .05)
    aro = lambda r, z: [c + (r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z) for i in range(n)]; A0, A1, A2 = aro(1.02, -.36), aro(.55, -.09), aro(.02, 0); q = lambda i: ("nylon_naranja", "nylon_blanco")[i % 2]
    for i in range(n): j = (i + 1) % n; M.loft([[A0[i], (A0[i] + A0[j]) / 2 + (0, 0, .025), A0[j]], [A1[i], (A1[i] + A1[j]) / 2, A1[j]], [A2[i], (A2[i] + A2[j]) / 2, A2[j]]], q(i), cerrado=False, liso=40, bd=.2); M.loft([[p + (0, 0, z) for p in (A0[i], (A0[i] + A0[j]) / 2 + (0, 0, .025), A0[j])] for z in (-.1, 0)], q(i), cerrado=False, liso=0, bd=.2)
    M.cil(c, c + (0, 0, .07), .02, "plastico_viejo_blanco", 8); [M.barra(c + (0, 0, -.32), (A1[i] + A0[i]) / 2 + (0, 0, -.02), .003, "aluminio", 4) for i in range(n)]; M.col((-.42, -.28, 0), (.42, .28, h)); M.col((x - .05, y - .05, 0), (x + .05, y + .05, 2))
def cable_encendido(M, L=13.0):
    """Cable tirado en el piso desde la consola (origen) hacia +X; termina en la cajita de reles con sus dos pinzas (x = 13 a 14,6)."""
    n = 30 if M.q == 0 else 12; R = random.Random(5); f = [R.uniform(0, 6) for _ in range(3)]; y = lambda x: math.sin(math.pi * min(1, x / L)) * (.16 * math.sin(x * .9 + f[0]) + .08 * math.sin(x * 2.3 + f[1]) + .3 * math.sin(x * .28 + f[2]))
    M.tubo([(L * i / n, y(L * i / n), .008) for i in range(n + 1)], .008, "plastico_viejo_naranja", 6 if M.q == 0 else 3, tapas=False, bd=0); M.caja((L, -.09, 0), (L + .24, .09, .1), "plastico_viejo_gris", ch=.01, bd=.7); M.cil((L + .06, 0, .1), (L + .06, 0, .115), .012, "led_rojo", 8); M.calco("alto_voltaje", (L + .15, 0, .1), (0, 0, 1), .09)
    for s, q in ((-1, "plastico_viejo_rojo"), (1, "plastico_viejo_negro")): M.tubo([(L + .24, s * .04, .05), (L + .4, s * .1, .006), (L + .9, s * .16, .006), (L + 1.35, s * .05, .012)], .0035, q, 4, codo=.1); M.caja((L + 1.35, s * .05 - .006, .008), (L + 1.41, s * .05 + .006, .02), "cobre")
def estaca(M, x=0.0, h=1.1): M.cil((x, 0, -.15), (x + .01, 0, h), .009, "oxidado", 7); M.cil((x + .01, 0, h - .02), (x + .01, 0, h + .04), .02, "plastico_viejo_naranja", 10); M.toro((x + .01, 0, h - .1), .016, .004, "acero", 10, 4, eje=(0, 1, 0)); M.col((x - .03, -.03, 0), (x + .03, .03, h))
def soga_tramo(M):
    """5 m de soga de seguridad con banderines (x de -2,5 a 2,5) y la estaca del lado -X; la ultima se cierra con soga_poste."""
    estaca(M, -2.5); z = lambda x: 1.0 - .15 * (1 - (x / 2.5) ** 2); n = 10 if M.q == 0 else 4; M.tubo([(-2.49 + 5 * i / n, 0, z(-2.5 + 5 * i / n)) for i in range(n + 1)], .005 if M.q == 0 else .008, "cuerda", 5 if M.q == 0 else 3, tapas=False, bd=0)
    for i in range(8):
        x = -2.18 + i * .625 + M.rnd.uniform(-.03, .03); w, a, g = .13, M.rnd.uniform(.27, .32), M.rnd.uniform(-.1, .1); m = ("nylon_naranja", "nylon_blanco")[i % 2]
        if i == 5: a *= .5   # uno roto
        M.loft([[(x - w, 0, z(x - w)), (x, .004, z(x)), (x + w, 0, z(x + w))], [(x - w * .5, g * .5 + .02, z(x) - a * .5), (x + .01, g * .5 - .01, z(x) - a * .5), (x + w * .5, g * .5 + .015, z(x) - a * .5)], [(x - .01, g, z(x) - a), (x, g, z(x) - a - .004), (x + .01, g, z(x) - a)]][::-1], m, cerrado=False, liso=60, bd=.2)
def cartel_linea(M):
    """Cartelito de dos caras para la linea de seguridad."""
    M.viga((0, .02, -.15), (0, .02, 1.35), .04, .04, "madera_vieja", bd=.6); M.caja((-.36, -.012, .86), (.36, 0, 1.32), "madera_blanca", ch=.003, bd=.8); M.caja((-.36, .04, .86), (.36, .052, 1.32), "madera_blanca", ch=.003, bd=.8)
    for n, y in ((NF, -.0125), (NA, .0525)): letras(M, "NO PASAR", (0, y, 1.2), n, .1, "pintura_roja", .002, ancho=.6); letras(M, "KEEP BACK", (0, y, 1.06), n, .075, "pintura_roja", .002, ancho=.56); M.calco("oxido_chorreado_0", (.2 * n[1], y, 1.2), n, .2); M.calco("peligro", (0, y, .94), n, .09)
    M.col((-.36, -.02, 0), (.36, .06, 1.35))
def manga_viento(M):
    """Manga de viento en un mastil de 5,6 m con tres tensores; la cola apunta a +X."""
    H = 5.6; g = "galvanizado"; M.cil((0, 0, -.2), (.03, 0, H * .55), .03, g, 10); M.cil((.03, 0, H * .55 - .05), (.05, 0, H), .021, g, 8); M.cil((.03, 0, H * .55 - .08), (.03, 0, H * .55), .037, "oxidado", 10); M.torno([(0, 0), (.16, 0), (.16, .02), (.05, .05), (0, .05)], "oxidado", 14)
    for a in (40, 165, 285): c, s = math.cos(a * RAD), math.sin(a * RAD); M.tubo([(.03, 0, H * .62), (1.9 * c, 1.9 * s, .03)], .004 if M.q == 0 else .007, "acero", 4, tapas=False, bd=0); M.cil((1.9 * c, 1.9 * s, -.1), (1.93 * c, 1.93 * s, .15), .01, "oxidado", 6)
    M.barra((.05, 0, H), (.05, 0, H + .16), .012, "acero", 8); M.barra((.05, 0, H + .08), (.3, 0, H + .1), .008, "acero", 6); r0 = .26; M.toro((.32, 0, H - .08), r0, .008, "acero", 20, 5, eje=(1, 0, -.12)); [M.barra((.05, 0, H + .1 - k * .3), (.32, 0, H - .08 + r0 * (1 - 2 * k)), .005, "acero", 5) for k in (0, 1)]
    N = (10, 5, 2)[M.q]; k = (16, 10, 6)[M.q]; L = 2.1; P = lambda t: V3(.32 + L * t * (1 - .12 * t), .1 * math.sin(3.1 * t) * t, H - .08 - .55 * t * t - .12 * t); S = []
    for i in range(N + 1):
        t = i / N; r = r0 * (1 - .52 * t) * (1 + .02 * math.sin(i * 2.1)); d = _u(P(min(1, t + .02)) - P(max(0, t - .02))); u = _u(np.cross((0, 1, 0), d)); w = np.cross(d, u); S.append([P(t) + r * (u * math.cos(TAU * j / k) * (1 - .22 * t) + w * math.sin(TAU * j / k)) for j in range(k)])
    M.loft(S, "nylon_naranja", liso=60, bd=.15, mats=lambda i, j: "nylon_blanco" if int(i / N * 5) % 2 else "nylon_naranja"); M.calco("oxido_chorreado_1", (0, -.031, 1.2), NF, .3); M.col((-.05, -.05, 0), (.08, .05, H))
def rampas_chicas(M):
    """Caballete con cuatro varillas para cohetes chicos: chapas de desvio quemadas, pinzas y dos cohetes puestos."""
    m = "madera_vieja"; w = 1.3; z = .62; M.viga((-w, 0, z), (w, 0, z), .045, .09, m, UP, bd=.7)
    for s in (-1, 1): [M.viga((s * (w - .15), t * .05, z - .02), (s * (w - .08), t * .34, 0), .04, .08, m, (1, 0, 0), bd=.6) for t in (-1, 1)]; M.viga((s * (w - .115), -.18, .3), (s * (w - .115), .18, .3), .02, .07, m, UP, bd=.6)
    for i in range(4):
        x = -1.05 + i * .7; M.cil((x, 0, z + .045), (x, 0, z + .055), .1, "acero_oscuro", 16); M.barra((x, 0, z + .05), (x + .004 * (i - 1), 0, z + 1.25), .0032 if M.q == 0 else .005, "acero", 5); M.calco("quemadura_%d" % (i % 2), (x, 0, z + .056), (0, 0, 1), .19); [M.tubo([(x + .02 * s, .02, z + .07), (x + .05 * s, .1, z - .1), (x + .1, .12, .02), (.2, .3, .01)], .0025, q, 3, bd=0) for s, q in ((-1, "plastico_viejo_rojo"), (1, "plastico_viejo_negro"))] if M.q == 0 else None
    with M.en((-1.05, -.032, z + .09)): cohete(M, .62, .02, "pintura_amarilla", "pintura_negra", "pintura_negra", 4, None, 45, larga=.2)
    with M.en((.35, -.036, z + .09)): cohete(M, .78, .025, "pintura_blanca", "pintura_roja", "pintura_roja", 3, "pintura_roja", 30, larga=.18)
    M.caja((.08, .22, 0), (.32, .38, .12), "plastico_viejo_gris", ch=.008); M.numero(4, (1.05, -.024, z), NF, .06); M.numero(1, (-1.05, -.024, z), NF, .06); M.col((-w, -.3, 0), (w, .3, .7))
def percha_cohetes(M):
    """Exhibidor de madera con cinco cohetes de los socios."""
    m = "madera_vieja"
    for s in (-1, 1): M.viga((s * .95, -.25, 0), (s * .95, .12, 1.25), .04, .07, m, (1, 0, 0), bd=.6); M.viga((s * .95, .5, 0), (s * .95, .13, 1.25), .04, .07, m, (1, 0, 0), bd=.6)
    M.viga((-1.05, .06, 1.12), (1.05, .06, 1.12), .035, .09, m, UP, bd=.6); M.viga((-1.05, -.2, .1), (1.05, -.2, .1), .1, .035, m, UP, bd=.6)
    for i, (L, r, a, b, c, n, k, q) in enumerate(((1.25, .033, "pintura_roja", "pintura_blanca", "pintura_blanca", 3, "pintura_blanca", None), (1.75, .05, "pintura_negra", "pintura_naranja", "pintura_naranja", 4, None, "peg_calavera"), (1.05, .028, "pintura_celeste", "pintura_amarilla", "pintura_amarilla", 3, None, None), (1.95, .062, "pintura_blanca", "pintura_azul", "pintura_azul", 3, "pintura_naranja", "peg_estrella"), (.95, .04, "carton", "pintura_verde", "contrachapado", 3, None, None))):
        with M.en((-.78 + i * .39, -.2, .13), rx=-(math.atan2(.2, .98) / RAD) + .8): cohete(M, L, r, a, b, c, n, k, 90 + (0 if n == 3 else 45), q)
    M.caja((-.3, .035, 1.19), (.3, .05, 1.4), "madera_blanca", bd=.7); letras(M, "NO TOCAR :)", (0, .035, 1.3), NF, .07, "pintura_roja", .002, ancho=.5); M.col((-1.05, -.28, 0), (1.05, .5, 1.3))
def placa_lanzamiento(M):
    """Cuatro chapas de acero de 1,2 m sobre el suelo, quemadas en el medio: ahi se para el cohete (tapa en z = 0,02)."""
    for i, (x, y) in enumerate(((-.605, -.605), (.605, -.605), (.605, .605), (-.605, .605))):
        with M.en((x, y, 0), rz=M.rnd.uniform(-.5, .5)): e = M.rnd.uniform(0, .002); M.caja((-.6, -.6, .0), (.6, .6, .018 + e), "chapa_diamante" if i % 2 else "acero_oscuro", sin="z", paso=.4, bd=.7); [M.cil((s * .54, t * .54, .018), (s * .54, t * .54, .03), .016, "oxidado", 6) for s in (-1, 1) for t in (-1, 1)]; M.calco("oxido_%d" % (i % 2), (.2, -.3, .02), (0, 0, 1), .5, 40 * i); M.calco("polvo_%s" % ("gris" if i % 2 else "rojo"), (-.2, .25, .02), (0, 0, 1), .8)
    [M.calco(n, (x, y, .021), (0, 0, 1), h, g, sep=s) for n, x, y, h, g, s in (("quemadura_0", 0, 0, 1.5, 20, .003), ("quemadura_1", .1, -.1, .9, 100, .0045), ("hollin_0", -.2, .3, 1.3, 60, .006))]

# ================================================================= banos, trailers y utileria
def bano_quimico(M, m="plastico_viejo_azul", m2="plastico_viejo_gris"):
    """Bano quimico de 1,1 x 1,1 x 2,3 m, puerta al frente (-Y)."""
    a, z0, z1 = .53, .14, 2.08; M.caja((-.57, -.6, .03), (.57, .57, z0), m2, ch=.02, bd=.6); [M.caja((s * .42 - .06, -.62, 0), (s * .42 + .06, .6, .04), "madera_vieja") for s in (-1, 1)]
    M.caja((-a, -a, z0), (a, a, z1), m, sin="zZ", paso=.9, bd=.3); [M.caja((sx * a - .045, sy * a - .045, z0), (sx * a + .045, sy * a + .045, z1 + .02), m2, ch=.014, bd=.6) for sx in (-1, 1) for sy in (-1, 1)]
    for k in (1, 2, 3):   # paneles con nervios
        with M.en(rz=90 * k): [M.caja((x - .03, -a - .014, z0 + .12), (x + .03, -a + .01, z1 - .45), m, ch=.01, bd=.5) for x in (-.36, -.18, 0, .18, .36)]; [M.caja((-.4, -a - .012, z1 - .32 + i * .055), (.4, -a + .0, z1 - .295 + i * .055), "plastico_viejo_negro") for i in range(4)]
    M.loft([[(x * k, y * k, z) for x, y in sRR(1.2, 1.2, .14, 3)] for z, k in ((z1, .98), (z1 + .05, 1), (z1 + .1, .97), (z1 + .2, .72), (z1 + .24, .3))], "plastico_viejo_blanco", liso=50, tapas=(True, True), bd=.3); M.cil((.38, .38, z1), (.38, .38, z1 + .5), .055, m2, 12); M.cil((.38, .38, z1 + .52), (.38, .38, z1 + .56), .085, m2, 12)
    M.caja((-.43, -a - .03, z0 + .03), (.43, -a - .0, z1 - .08), m, ch=.012, bd=.6); M.caja((-.36, -a - .037, z0 + .14), (.36, -a - .028, 1.0), m2, ch=.01, bd=.5); M.caja((-.36, -a - .037, 1.12), (.36, -a - .028, z1 - .3), m, ch=.01, bd=.5); [M.caja((-.3, -a - .04, z1 - .24 + i * .045), (.3, -a - .03, z1 - .22 + i * .045), "plastico_viejo_negro") for i in range(3)]
    M.caja((.3, -a - .055, 1.02), (.41, -a - .03, 1.1), "plastico_viejo_negro", ch=.006); M.cil((.35, -a - .057, 1.06), (.35, -a - .053, 1.06), .022, "plastico_viejo_verde", 12); [M.caja((-.45, -a - .045, z), (-.42, -a - .02, z + .12), "acero") for z in (.35, 1.0, 1.75)]; M.caja((-.14, -a - .041, 1.42), (.14, -a - .037, 1.7), "plastico_viejo_blanco"); M.calco("personal", (0, -a - .0415, 1.56), NF, .2)
    [M.calco(n, p, k, h, g, sep=.006) for n, p, k, h, g in (("polvo_gris", (0, -a - .037, .45), NF, .6, 0), ("rasponazo_0", (.15, -a - .038, .8), NF, .2, 10), ("peg_rayo", (-.25, -a - .038, 1.22), NF, .09, 12), ("marcador_2", (.12, -a - .038, 1.25), NF, .12, -5), ("negro_chorreado_0", (a + .015, 0, 1.4), ND, .6, 0), ("humedad_0", (0, a + .015, .6), NA, .7, 0), ("rasponazo_2", (-a - .015, .1, .8), NI, .3, 0))]; M.numero(27, (.0, a + .0155, 1.45), NA, .14, sep=.006); M.col((-.57, -.6, 0), (.57, .57, 2.3))
def trailer_club(M):
    """Trailer cerrado de 4,2 m con doble eje; enganche hacia -Y y porton trasero (+Y) bajado como rampa, con estantes y cohetes adentro."""
    W, L, z0, z1 = 1.02, 2.1, .52, 2.5; ch = "chapa_blanca"; ng = "pintura_negra"
    P = [(-W, L), (-W, -L + .35), (0, -L - .28), (W, -L + .35), (W, L)]   # planta con proa en V
    for p, q in zip(P[:-1], P[1:]): M.parche((*q, z0), (*p, z0), (*p, z1), (*q, z1), ch, .9, n=(p[1] - q[1], q[0] - p[0], 0), bd=.35)
    M.losa(P, z1, z1 + .03, "aluminio", liso=0, tapas="+-"); M.losa([(x * 1.0, y) for x, y in P], z0 - .1, z0, ng, tapas="+-")
    [M.viga((*p, z), (*q, z), .035, .05, "aluminio", UP, bd=.6) for z in (z0 + .02, z1 - .01) for p, q in zip(P[:-1], P[1:])]; [M.viga((*p, z0), (*p, z1), .05, .05, "aluminio", (0, 1, 0), bd=.6) for p in P]
    # adentro
    i = .035; M.cuad((-W + i, L, z0 + .012), (W - i, L, z0 + .012), (W - i, -L + .4, z0 + .012), (-W + i, -L + .4, z0 + .012), "contrachapado", n=UP); [M.cuad((s * (W - i), L, z0), (s * (W - i), -L + .4, z0), (s * (W - i), -L + .4, z1 - .03), (s * (W - i), L, z1 - .03), "osb", n=(-s, 0, 0)) for s in (-1, 1)]; M.cuad((-W, -L + .4, z0), (W, -L + .4, z0), (W, -L + .4, z1), (-W, -L + .4, z1), "osb", n=(0, 1, 0)); M.cuad((-W, L, z1 - .03), (W, L, z1 - .03), (W, -L + .4, z1 - .03), (-W, -L + .4, z1 - .03), "osb", n=(0, 0, -1))
    [M.caja((s * (W - .02) - .03, L - .05, z0), (s * (W - .02) + .03, L + .01, z1), "aluminio", bd=.6) for s in (-1, 1)]; M.caja((-W, L - .05, z1 - .08), (W, L + .01, z1), "aluminio", bd=.6)
    with M.hasta(1):
        for z in (1.05, 1.6): M.caja((-W + i, -L + .5, z), (-W + .42, L - .5, z + .025), "contrachapado", bd=.6); [M.viga((-W + .4, y, z0), (-W + .4, y, 1.62), .035, .035, "madera", (0, 1, 0)) for y in (-L + .55, 0, L - .55)] if z < 1.5 else None
        [C.carton(M, (-W + .23, -1.3 + k * .55, z), (.36, .4, M.rnd.uniform(.22, .36)), M.rnd.uniform(-8, 8)) for z in (1.075, 1.625) for k in range(5) if (k, z) != (2, 1.625)]
        for k, (a, b, c, r, LL) in enumerate((("pintura_roja", "pintura_blanca", "pintura_blanca", .06, 2.0), ("pintura_blanca", "pintura_naranja", "pintura_naranja", .075, 2.3), ("pintura_negra", "pintura_amarilla", "pintura_amarilla", .05, 1.7))):
            with M.en((W - .2 - .02 * k, 1.35 - k * .2, z0 + .25 + k * .4), rx=90): cohete(M, LL, r, a, b, c, 3, None, 60)
            [M.caja((W - .42, y, z0 + .1 + k * .4), (W - i, y + .04, z0 + .16 + k * .4), "madera") for y in (-.6, .8)]
        [M.caja((-.3 + k * .32, -1.2, z0 + .012), (-.02 + k * .32, -.8, z0 + .36), m, ch=.008) for k, m in enumerate(("plastico_viejo_gris", "plastico_viejo_azul"))]; [M.cil((.05 + k * .16, 1.2, z0 + .012), (.05 + k * .16, 1.2, z0 + .48), .055, "carton", 10) for k in range(2)]; M.caja((-.3, -L + .41, 1.95), (.3, -L + .42, 2.25), "pintura_blanca"); C.tubo_led(M, (0, 0, z1 - .14), 1.0, "y")
    M.luz((0, .4, z1 - .2), (0, .25, -1), .4)
    # rampa
    p, q = V3(0, L + .02, z0 + .01), V3(0, L + 1.85, .05); d = _u(q - p); n = _u(np.cross((1, 0, 0), d)); LL = np.linalg.norm(q - p); F = np.eye(4); F[:3, 0], F[:3, 1], F[:3, 2], F[:3, 3] = (1, 0, 0), d, n, p
    with M.en(M=F): M.caja((-W + .03, 0, -.045), (W - .03, LL, 0), "contrachapado", bd=.6); M.caja((-W + .02, -.01, -.055), (-W + .07, LL + .01, .006), "aluminio"); M.caja((W - .07, -.01, -.055), (W - .02, LL + .01, .006), "aluminio"); M.caja((-W + .02, LL - .05, -.055), (W - .02, LL + .02, .006), "aluminio"); [M.caja((-W + .1, .25 + k * .3, 0), (W - .1, .29 + k * .3, .012), "madera") for k in range(5)]; M.caja((-W + .03, 0, -.06), (W - .03, LL, -.046), ch); M.calco("polvo_gris", (.2, .9, 0), (0, 0, 1), 1.0, sep=.014)
    [M.tubo(curva_cable((s * (W - .03), L, z1 - .3), (s * (W - .05), L + 1.5, .28), .05, 6), .005, "acero", 4, tapas=False, bd=0) for s in (-1, 1)]
    # chasis, ejes y lanza
    [M.viga((s * .72, -L + .3, z0 - .15), (s * .72, L, z0 - .15), .07, .12, ng) for s in (-1, 1)]; [M.viga((s * .72, -L + .3, .4), (0, -L - 1.15, .4), .07, .1, ng, UP, bd=.7) for s in (-1, 1)]; M.caja((-.05, -L - 1.32, .38), (.05, -L - 1.05, .5), "oxidado", ch=.01); M.esfera((0, -L - 1.28, .44), .055, "acero", 12); M.cil((0, -L - .95, .1), (0, -L - .95, .95), .035, "galvanizado", 10); M.cil((0, -L - .95, .03), (0, -L - .95, .1), .09, "goma", 12); M.barra((0, -L - .95, .93), (.17, -L - .95, .93), .012, "acero", 6); M.caja((-.28, -L - .72, .45), (.28, -L - .4, .75), "chapa_diamante", ch=.01, bd=.7)
    M.tubo([(.1, -L - .3, .5), (.14, -L - .9, .36), (.05, -L - 1.3, .3), (.2, -L - 1.5, .02), (.45, -L - 1.45, .02)], .01, "goma", 5, codo=.12)
    for s in (-1, 1):
        [neumatico(M, (s * (W + .13), y, .335), .335, .2, (s, 0, 0), llanta="pintura_blanca", n=22) for y in (-.2, .52)]; pf = [(-.68, .52), (-.55, .76), (.87, .76), (1.0, .52)]; M.loft([[(s * W, y, z), (s * (W + .27), y, z)][::-s] for y, z in pf], "aluminio", cerrado=False, liso=20, bd=.6); M.loft([[(s * W, y, z - .012), (s * (W + .27), y, z - .012)][::s] for y, z in pf], "aluminio", cerrado=False, liso=20, bd=.6); x = s * (W + .001)
        M.caja((x - .003, -L + .4, 1.02), (x + .003, L - .04, 1.12), "pintura_azul", bd=.5); M.caja((x - .003, -L + .4, .95), (x + .003, L - .04, .985), "pintura_naranja", bd=.5); [M.caja((x - .012, y - .05, z), (x + .012, y + .05, z + .04), "plastico_naranja" if y < 0 else "plastico_rojo") for y in (-L + .45, L - .15) for z in (z0 + .06, z1 - .12)]
        letras(M, "CLUB DE COHETES" if s < 0 else "ROCKET CLUB", (x, .55 if s > 0 else .1, 1.85), (s, 0, 0), .26, "pintura_azul", .003, ancho=2.5 if s > 0 else 3.1); M.calco("oxido_chorreado_0", (x, 1.3, 2.2), (s, 0, 0), .5, sep=.005); M.calco("negro_chorreado_0", (x, -.9, 2.2), (s, 0, 0), .55, sep=.005); M.calco("polvo_gris", (x, .2, .75), (s, 0, 0), .6, sep=.005); M.calco("rasponazo_1", (x, -.4, 1.35), (s, 0, 0), .3, sep=.005); M.caja((s * .62 - .06, L + .0, z0 - .08), (s * .62 + .06, L + .03, z0 - .01), "plastico_rojo")
    x = W + .004; M.caja((W - .01, -1.5, z0 + .06), (W + .016, -.78, z1 - .16), ch, ch=.01, bd=.6); [M.viga((x + .008, a, z0 + .06), (x + .008, b, z1 - .16), .03, .02, "aluminio", (1, 0, 0)) for a, b in ((-1.5, -1.5), (-.78, -.78))]; M.caja((W, -.9, 1.35), (W + .04, -.82, 1.5), "acero", ch=.006); [M.caja((W, -1.53, z), (W + .025, -1.49, z + .12), "acero") for z in (.8, 1.5, 2.1)]; M.caja((W - .0, -1.45, .28), (W + .24, -.85, .31), "chapa_diamante"); M.calco("peg_cohete", (W + .0165, -1.14, 1.75), ND, .3, -4, sep=.004)
    M.calco("peg_club", (-.5, -L + .0, 1.7), _u((-.63, -1.02, 0)), .4, sep=.03); M.caja((-.2, -.2, z1 + .03), (.2, .2, z1 + .12), "plastico_viejo_blanco", ch=.02); M.col((-W, -L, 0), (W, L, z1)); M.col((-.5, -L - 1.3, 0), (.5, -L, .8))
def casilla_rodante(M):
    """Casilla rodante setentosa de 4,4 m con toldo; enganche hacia -Y y puerta del lado +X."""
    W = 1.02; pf = [(-1.95, .5), (-2.16, .72), (-2.2, 1.25), (-2.02, 1.8), (-1.62, 2.22), (-1.05, 2.4), (.9, 2.42), (1.6, 2.26), (2.05, 1.86), (2.22, 1.3), (2.16, .75), (1.9, .5)]
    if M.q < 2: pf = [p for a, b in zip(pf, pf[1:]) for p in (a, (V3(*a) + V3(*b)) / 2 + (V3(*a) + V3(*b) - V3(0, 2.8)) * (.012 if abs(a[1] - b[1]) > .1 and abs(a[0] - b[0]) > .06 else 0))] + [pf[-1]]
    M.loft([[(x, y, z) for y, z in pf[::-1]] for x in (-W, W)], "chapa_blanca", liso=40, bd=.3)
    for s in (-1, 1): M.poli3([(s * W, y, z) for y, z in (pf if s < 0 else pf[::-1])][::1], "chapa_blanca", bd=.3)
    for s in (-1, 1):
        x = s * (W + .002); f = lambda z: [y for y in (np.interp(z, [p[1] for p in pf[:len(pf) // 2]], [p[0] for p in pf[:len(pf) // 2]]), np.interp(z, [p[1] for p in pf[:len(pf) // 2 - 1:-1]], [p[0] for p in pf[:len(pf) // 2 - 1:-1]]))]
        for za, zb, m in ((.56, 1.02, "pintura_celeste"), (1.05, 1.1, "pintura_naranja")): a, b, c, d = f(za)[0], f(za)[1], f(zb)[1], f(zb)[0]; M.cuad((x, a + .02, za), (x, b - .02, za), (x, c - .02, zb), (x, d + .02, zb), m, n=(s, 0, 0), bd=.6)
        for y0, y1, z0, z1 in (((-1.5, -.55, 1.25, 1.85), (.75, 1.65, 1.3, 1.85)) if s > 0 else ((-1.55, -.7, 1.25, 1.85), (-.3, .45, 1.4, 1.85), (.85, 1.7, 1.25, 1.85))):
            M.caja((s * W - .01, y0, z0), (s * W + s * .018, y1, z1), "aluminio", ch=.006, bd=.5); M.caja((s * W, y0 + .035, z0 + .035), (s * W + s * .021, y1 - .035, z1 - .035), "vidrio_oscuro"); M.caja((s * W, (y0 + y1) / 2 - .01, z0), (s * W + s * .024, (y0 + y1) / 2 + .01, z1), "aluminio"); M.calco("oxido_chorreado_1", (s * (W + .004), y0 + .1, z0 - .15), (s, 0, 0), .3, sep=.004)
        neumatico(M, (s * (W - .06), .25, .33), .33, .2, (s, 0, 0), llanta="pintura_blanca", n=22); pg = [(-.18, .5), (-.1, .72), (.6, .72), (.68, .5)]; M.loft([[(s * (W - .05), y, z), (s * (W + .1), y, z)][::-s] for y, z in pg], "aluminio", cerrado=False, liso=20); M.poli3([(s * (W + .003), y, z) for y, z in ([(-.14, .5), (-.06, .69), (.56, .69), (.64, .5)][::-1] if s > 0 else [(-.14, .5), (-.06, .69), (.56, .69), (.64, .5)])], "hollin"); M.caja((s * W - .02, -1.9, .47), (s * W + .012 * s, 1.88, .52), "aluminio")
    x = W; M.caja((x - .01, -.4, .55), (x + .016, .28, 2.15), "chapa_blanca", ch=.01, bd=.6); [M.caja((x, y - .012, .55), (x + .022, y + .012, 2.15), "aluminio") for y in (-.4, .28)]; M.caja((x + .012, -.24, 1.45), (x + .02, .12, 1.95), "vidrio_oscuro"); M.caja((x + .01, .17, 1.2), (x + .05, .23, 1.3), "acero", ch=.004); M.caja((x + .05, -.4, .2), (x + .4, .26, .24), "chapa_diamante", bd=.6); [M.viga((x + .1, y, 0), (x + .1, y, .2), .03, .03, "oxidado") for y in (-.3, .16)]; M.caja((x + .2, -.3, .0), (x + .75, .2, .012), "goma")
    # toldo a rayas con dos parantes
    n = 8; Ya, Yb = -1.7, 1.5; za, zb = 2.2, 1.98; xa, xb = W + .01, W + 1.75
    for i in range(n): y0, y1 = Ya + (Yb - Ya) * i / n, Ya + (Yb - Ya) * (i + 1) / n; m = ("nylon_celeste", "nylon_blanco")[i % 2]; M.loft([[(xa, y, za), ((xa + xb) / 2, y, (za + zb) / 2 - .06), (xb, y, zb)][::-1] for y in (y0, y1)], m, cerrado=False, liso=50, bd=.2); M.cuad((xb, y0, zb - .16), (xb, y1, zb - .16), (xb, y1, zb), (xb, y0, zb), m, n=(1, 0, 0), bd=.2)
    for y in (Ya + .05, Yb - .05): M.barra((xb - .02, y, 0), (xb - .02, y, zb), .014, "aluminio", 7); M.tubo([(xb - .02, y, zb - .02), (xb + .7, y + (-.3 if y < 0 else .3), .02)], .004, "cuerda", 4, bd=0)
    M.barra((xb - .01, Ya, zb), (xb - .01, Yb, zb), .014, "aluminio", 6); M.barra((xa, Ya, za), (xa, Yb, za), .02, "aluminio", 6)
    [M.viga((s * .7, -1.8, .44), (0, -3.15, .42), .06, .09, "pintura_negra", UP, bd=.7) for s in (-1, 1)]; M.caja((-.05, -3.32, .4), (.05, -3.05, .5), "oxidado", ch=.01); M.cil((0, -2.95, 0), (0, -2.95, .85), .03, "galvanizado", 10); C.garrafa(M, (-.02, -2.6, .46), "pintura_blanca", .45, .15, False); M.caja((-.35, -.5, 2.41), (.35, .2, 2.6), "plastico_viejo_blanco", ch=.03); M.barra((-.7, 1.2, 2.4), (-.7, 1.2, 3.3), .012, "aluminio", 5); C.yagi(M, (-.7, 1.2, 3.2), (.3, -1, 0), .9); [M.viga((s * .8, y, 0), (s * .8, y, .5), .04, .04, "oxidado") for s in (-1, 1) for y in (-1.75, 1.75)]
    neumatico(M, (.45, 2.3, 1.02), .31, .17, (0, 1, 0), llanta="oxidado", n=20); M.caja((-.8, 2.17, .8), (-.35, 2.225, .95), "plastico_rojo", ch=.01); [M.calco(q, p, k, h, g, sep=.006) for q, p, k, h, g in (("humedad_0", (-W, -1.2, .9), NI, .7, 0), ("oxido_0", (-W, 1.4, .7), NI, .4, 0), ("peg_corazon", (W, 1.2, 1.2), ND, .12, 9), ("peg_casa", (-W, .1, 1.25), NI, .16, -6), ("polvo_gris", (W, -1.1, .75), ND, .5, 0), ("rasponazo_2", (W + .016, -.05, 1.0), ND, .25, 0))]
    M.col((-W, -2.2, 0), (W, 2.2, 2.42)); M.col((-.4, -3.3, 0), (.4, -2.2, .9)); [M.col((xb - .05, y - .04, 0), (xb + .02, y + .04, zb)) for y in (Ya + .05, Yb - .05)]
def cartel_club(M):
    """Cartel pintado a mano sobre dos postes, 2,6 x 1,25 m, frente -Y."""
    [M.viga((x, .05, -.3), (x + .01, .05, 2.45), .09, .09, "madera_vieja", bd=.6) for x in (-1.05, 1.05)]; [M.caja((-1.3 + i * .001, -.02, 1.12 + i * .42), (1.3 - i * .002, .0, 1.12 + i * .42 + .415), "madera_azul", bd=.7) for i in range(3)]; M.viga((-1.05, .02, 1.7), (1.05, .02, 1.7), .035, .09, "madera_vieja", UP)
    letras(M, "CAMPO DE LANZAMIENTO", (0, -.0205, 2.13), NF, .19, "pintura_blanca", .003, ancho=2.35); letras(M, "LAUNCH FIELD", (-.28, -.0205, 1.8), NF, .19, "pintura_naranja", .003, ancho=1.6); letras(M, "MIRE AL CIELO", (-.3, -.0205, 1.48), NF, .12, "pintura_blanca", .003, ancho=1.3); M.calco("peg_cohete", (.92, -.021, 1.6), NF, .62, -12, sep=.004); [M.calco(n, (x, -.021, z), NF, h, sep=.005) for n, x, z, h in (("oxido_chorreado_0", -.9, 2.0, .5), ("humedad_0", .3, 1.3, .6), ("oxido_chorreado_2", 1.1, 2.0, .4))]; [M.cil((x, -.02, z), (x, -.026, z), .012, "oxidado", 8) for x in (-1.05, 1.05) for z in (1.3, 1.75, 2.15)]
    M.caja((-.55, -.015, .55), (.55, .0, 1.05), "madera_blanca", bd=.7); M.caja((-.5, -.018, .6), (-.05, -.015, 1.0), "papel", bd=.1); M.calco("marcador_1", (-.28, -.019, .8), NF, .3, sep=.002); [M.calco(n, (.18 + .24 * k, -.016, .8), NF, .2, sep=.002) for k, n in enumerate(("prohibido_fumar", "atencion"))]; M.viga((-.4, .02, .6), (-.4, .02, 1.2), .03, .04, "madera_vieja"); M.viga((.4, .02, .6), (.4, .02, 1.2), .03, .04, "madera_vieja"); M.col((-1.3, -.03, 0), (1.3, .1, 2.4))
def cerco_malla(M):
    """12 m de malla plastica naranja, vencida, con sus estacas (x de -6 a 6)."""
    H = 1.02; n = 24 if M.q == 0 else 8 if M.q == 1 else 5; R = random.Random(3); xs = [-6 + 12 * i / n for i in range(n + 1)]; k = lambda x: abs(math.sin(math.pi * (x + 6) / 2.4)); top = lambda x: H - .13 * k(x) * (.6 + .5 * math.sin(x * 1.7) ** 2); y = lambda x, t: -.03 - .05 * k(x) * math.sin(3 * t + x)
    # la malla va como cintas de verdad: con recorte por textura, de lejos se veia agujereada a manchones
    P = lambda x, t: (x, y(x, t), .03 + t * (top(x) - .03)); nh, w = ((13, .034), (7, .066), (4, .125))[M.q]
    for j in range(nh): t = (j + .5) / nh * (1 - w) + w / 2; M.loft([[P(x, t - w / 2) for x in xs], [P(x, t + w / 2) for x in xs]], "nylon_naranja", cerrado=False, liso=80, bd=0)
    if M.q == 0:
        for x in np.arange(-5.94, 5.96, .12): M.loft([[P(x - .007, t) for t in (0, .5, 1)], [P(x + .007, t) for t in (0, .5, 1)]], "nylon_naranja", cerrado=False, liso=80, bd=0)
    for i in range(6): x = -6 + 2.4 * i; M.viga((x, 0, -.2), (x + R.uniform(-.04, .04), R.uniform(-.04, .04), H + .28), .035, .03, "oxidado" if i % 3 else "pintura_verde", (0, 1, 0), bd=.7); [M.toro((x, -.01, z), .026, .003, "plastico_blanco", 8, 3, eje=(0, 0, 1)) for z in (.25, .85)] if M.q == 0 else None
    M.col((-6, -.08, 0), (6, .04, H))
def generador_chico(M):
    """Generador portatil con su bidon de nafta."""
    g = "pintura_negra"; w, d, h = .33, .22, .46
    for s in (-1, 1): M.tubo([(-w, s * d, .03), (-w, s * d, h), (w, s * d, h), (w, s * d, .03), (-w, s * d, .03)], .013, g, 7, codo=.05)
    [M.barra((x, -d, z), (x, d, z), .012, g, 6) for x in (-w, w) for z in (.04, h)]; M.loft([[(x * k, y * k, z) for x, y in sRR(.56, .36, .05, 3)] for z, k in ((.3, .96), (.33, 1), (.42, 1), (.46, .9))], "pintura_roja", liso=50, tapas=(True, True), bd=.7); M.cil((.08, 0, .46), (.08, 0, .49), .03, g, 14); M.caja((-.28, -.17, .06), (.02, .15, .29), "pintura_gris_osc", ch=.012, bd=.7); M.cil((.05, 0, .17), (.27, 0, .17), .105, "aluminio", 18); [M.caja((-.26, -.185, .09 + i * .03), (-.02, -.168, .1 + i * .03), "aluminio") for i in range(6)]
    M.caja((.03, -.23, .08), (.3, -.2, .28), "plastico_viejo_negro", ch=.006); [M.cil((.09 + i * .08, -.23, .2), (.09 + i * .08, -.236, .2), .024, "plastico_viejo_gris", 12) for i in range(2)]; M.cil((.24, -.23, .13), (.24, -.24, .13), .015, "plastico_rojo", 8); M.cil((-.3, .05, .2), (-.36, .05, .2), .03, "hollin", 10); M.tubo([(.09, -.24, .2), (.12, -.4, .1), (.3, -.6, .012), (.9, -.7, .012)], .007, "plastico_viejo_naranja", 5, codo=.08); M.calco("cuidado_caliente", (-.13, -.186, .22), NF, .07, sep=.004); M.calco("aceite_0", (0, 0, .003), (0, 0, 1), .8)
    with M.en((.62, .12, 0), rz=20): M.caja((-.13, -.1, 0), (.13, .1, .3), "plastico_viejo_rojo", ch=.025, bd=.6); M.tubo([(-.08, 0, .29), (-.07, 0, .37), (.05, 0, .37), (.06, 0, .29)], .013, "plastico_viejo_rojo", 6, codo=.03); M.cil((.1, 0, .29), (.15, 0, .36), .02, "plastico_viejo_negro", 10); M.calco("inflamable", (0, -.101, .16), NF, .1, sep=.003)
    M.col((-w, -d, 0), (w, d, h))
def camara_tripode(M):
    """Camara con teleobjetivo en un tripode, apuntando un poco hacia arriba (-Y)."""
    z = 1.32; g = "plastico_viejo_negro"
    for a in (90, 210, 330): c, s = math.cos(a * RAD), math.sin(a * RAD); M.barra((.04 * c, .04 * s, z - .1), (.28 * c, .28 * s, .55), .013, g, 6); M.barra((.27 * c, .27 * s, .6), (.46 * c, .46 * s, 0), .009, "aluminio", 6); M.barra((.02 * c, .02 * s, .7), (.22 * c, .22 * s, .74), .006, g, 4)
    M.cil((0, 0, .68), (0, 0, z), .016, g, 8); M.caja((-.04, -.05, z), (.04, .05, z + .05), g, ch=.008); M.tubo([(.03, .03, z + .02), (.1, .3, z - .05)], .007, g, 5)
    with M.en((0, 0, z + .11), rx=-14): M.caja((-.07, -.02, -.055), (.07, .06, .055), g, ch=.012); M.caja((-.03, -.01, .055), (.03, .05, .085), g, ch=.008); M.torno([(0, 0), (.035, .0), (.038, .1), (.05, .14), (.05, .3), (.062, .33), (.062, .42), (.055, .42), (.05, .36), (0, .36)], [g, g, "plastico_viejo_blanco", "plastico_viejo_blanco", g, g, g, "vidrio_oscuro", "vidrio_oscuro"], 18, c=(0, -.02, 0), eje=(0, -1, 0), arista=35)
    M.tubo([(.07, .02, z + .1), (.12, .05, z - .1), (.03, .08, z - .22), (-.08, .04, z + .1)], .006, "tela_naranja", 4, codo=.05); M.col((-.3, -.3, 0), (.3, .3, 1.4))

MODELOS = [
    Modelo("carpa_club", carpa, .9, (.03, .3), muestras=32, semilla=3), Modelo("carpa_club_b", lambda M: carpa(M, "nylon_blanco", "TALLER", "pintura_azul", (-.5, .45)), .9, (.03, .3), muestras=32, semilla=4),
    *[Modelo(n, f, .4, (.02, .14), muestras=32, semilla=11 + i) for i, (n, f) in enumerate((("mesa_club", mesa_club), ("mesa_armado", mesa_armado), ("pizarra_club", pizarra_club), ("consola_encendido", consola_encendido), ("rampas_chicas", rampas_chicas), ("percha_cohetes", percha_cohetes), ("generador_chico", generador_chico), ("camara_tripode", camara_tripode)))],
    Modelo("nevera", nevera, .3, (.02, .1), muestras=32, semilla=21, lod=1), Modelo("cable_encendido", cable_encendido, .2, (.004, .02), muestras=16, semilla=22), Modelo("soga_tramo", soga_tramo, .2, (.004, .05), muestras=16, semilla=23), Modelo("soga_poste", estaca, .2, (.004, .02), muestras=16, semilla=24, lod=1), Modelo("cartel_linea", cartel_linea, .4, (.02, .2), muestras=24, semilla=25), Modelo("placa_lanzamiento", placa_lanzamiento, .3, (.02, .1), muestras=24, semilla=26),
    Modelo("manga_viento", manga_viento, .5, (.01, .08), muestras=24, semilla=31), Modelo("cartel_club", cartel_club, .6, (.03, .3), muestras=32, semilla=32), Modelo("cerco_malla", cerco_malla, .4, (.01, .1), muestras=16, semilla=33),
    Modelo("bano_quimico", bano_quimico, .8, (.03, .25), muestras=32, semilla=41), Modelo("bano_quimico_b", lambda M: bano_quimico(M, "plastico_viejo_verde", "plastico_viejo_gris"), .8, (.03, .25), muestras=32, semilla=42), Modelo("trailer_club", trailer_club, .9, (.05, .35), muestras=32, semilla=43), Modelo("casilla_rodante", casilla_rodante, .9, (.05, .35), muestras=32, semilla=44),
]
def main():
    a = sys.argv[1:]
    if a and a[0] == "solo": limpiar(); D = {m.n: m for m in MODELOS}; B.exportar(os.path.relpath(os.path.join(os.environ.get("PRUEBA", C.TMP), "campo_prueba"), os.path.join(B.RAIZ, "datos", "modelos")), [D[n].pieza() for n in a[1:]])
    else: principal("campo", MODELOS)
if __name__ == "__main__": main()

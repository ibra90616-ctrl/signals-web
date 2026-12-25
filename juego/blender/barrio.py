"""Barrio suburbano de Florida -> datos/modelos/barrio.imp: el patio donde empieza el juego y lo que lo rodea.

Casas (casa_a es la del jugador, frente -Y y galeria con mosquitero atras; b..f las vecinas), galpon, cerco, calle y vereda, autos,
tendido electrico y todas las cosas del patio. Las casas son macizas para caminar (cajas), salvo la galeria de casa_a.

Uso: barrio.py                exporta todo
     barrio.py solo id...     exporta un paquete de prueba (barrio_prueba.imp en $PRUEBA) con esas mallas
     barrio.py tris [id...]   triangulos por nivel
     barrio.py ao id...       hornea y deja en cache la oclusion (para partir el trabajo)
"""
import sys, os
os.environ.setdefault("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/barrio")
from centro import *
import centro as C
B = C.B
sys.path.insert(0, os.path.join(B.RAIZ, "herramientas", "texturas"))
from plantas import CELDAS
_u, _uu, marco_pared = C._u, C._uu, C.marco_pared
UP = np.array((0, 0, 1.)); NF, NA, NI, ND = (0, -1, 0), (0, 1, 0), (-1, 0, 0), (1, 0, 0)   # frente, atras, izquierda, derecha
V3 = lambda *a: np.array(a, float); C.ALZA = .022

# ================================================================= caja de herramientas de casas
def faldon(M, a, b, c, d, m, paso=1.6, dz=0.0, bd=.12, uv0=(0, 0)):
    """Pano de techo inclinado: a-b es el alero (de izquierda a derecha visto desde afuera) y d-c la cumbrera. La v de la textura sube
    por la pendiente, asi las hileras de tejas quedan siempre horizontales."""
    if not M.on: return
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d)); n = _u(np.cross(b - a, (d + c) / 2 - a)); u = _u(b - a); v = np.cross(n, u); f = paso * (1, 2.6, 8)[M.q]; L = np.linalg.norm
    nu, nv = max(1, math.ceil(L(b - a) / f)), max(1, math.ceil(max(L(d - a), L(c - b)) / f)); x, y = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); x, y = x[..., None], y[..., None]; G = (a * (1 - x) + b * x) * (1 - y) + (d * (1 - x) + c * x) * y + n * dz
    Q = lambda A: np.stack([A[:-1, :-1], A[:-1, 1:], A[1:, 1:], A[1:, :-1]], 2).reshape(-1, 4, A.shape[-1]); P = Q(G); U = Q(np.stack([(G - a) @ u + uv0[0], (G - a) @ v + uv0[1]], -1)); ok = np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1) > 1e-6; M._add(P[ok], np.broadcast_to(n, P[ok].shape), U[ok], m, bd)
def remiendo(M, a, b, c, d, m, x, y, w, h, dz=.012):
    """Pano de tejas cambiadas, de otro tono, sobre un faldon (x, y en metros desde a a lo largo del alero y pendiente arriba)."""
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d)); n = _u(np.cross(b - a, (d + c) / 2 - a)); u = _u(b - a); v = np.cross(n, u); p = lambda s, t: a + u * s + v * t; faldon(M, p(x, y), p(x + w, y), p(x + w, y + h), p(x, y + h), m, 3, dz, .4, (x, y))
def cumbrera(M, p, q, m, w=.26):
    """Tapa de la cumbrera o de una limatesa: dos solapas."""
    F, L = C._marco(p, q); k = 1 if M.q else 2
    with M.en(M=F): h = w / 2; [M.cuad((s * h, -.045, 0), (s * h, -.045, L), (0, .02, L), (0, .02, 0), m, uv=[(0, 0), (L, 0), (L, .16), (0, .16)], n=(s * .4, 1, 0)) for s in (-1, 1)]
def canaleta(M, p, q, m="pintura_blanca", caida=.03, soga=.0):
    """Canaleta de zinc en U; sale hacia la izquierda del recorrido p -> q. Un tramo queda mas caido."""
    p, q = V3(*p), V3(*q); L = np.linalg.norm(q - p); s = [(0, 0), (.095, 0), (.12, .1), (.108, .1), (.088, .012), (.012, .012), (.012, .1), (0, .1)] if M.q == 0 else [(0, 0), (.1, 0), (.12, .1), (0, .1)]
    c = p + (q - p) * .58 - (0, 0, caida); M.extru(s, p, c, m, UP, True); M.extru(s, c - (0, 0, .004), q, m, UP, True)
    with M.hasta(0):
        for i in range(int(L / 1.1)): t = p + (q - p) * (i + .5) / int(L / 1.1); w = _u(np.cross(UP, q - p)); M.caja(t + (0, 0, .085) - V3(.012, .012, .004), t + w * .11 + (0, 0, .09) + V3(.012, .012, 0), "galvanizado")
def desague(M, p, z0, z1, nor, m="pintura_blanca", vuelo=.45):
    """Bajada rectangular: arranca en la canaleta (a 'vuelo' de la pared), vuelve al muro y termina en un codo con la salpicadera."""
    k = _u(nor); x = np.cross(UP, k); q = V3(p[0], p[1], 0) + k * .05; s = sR(.075, .055); P = [q + k * vuelo + (0, 0, z1), q + k * vuelo + (0, 0, z1 - .1), q + (0, 0, z1 - .38), q + (0, 0, z0 + .16), q + k * .28 + (0, 0, z0 + .05)]
    for a, b in zip(P[:-1], P[1:]): M.extru(s, a, b, m, k if abs(_u(b - a)[2]) > .5 else UP, False)
    [M.caja(q + (0, 0, z) - np.abs(x) * .055 - np.abs(k) * .035, q + (0, 0, z + .025) + np.abs(x) * .055 + np.abs(k) * .035, "galvanizado") for z in (z0 + .7, z1 - .7)]
def hueco(p, nor, w, h):
    """Rectangulo del hueco (a0, z0, a1, z1) en los ejes del muro para una ventana centrada en p."""
    c = p[0] if abs(nor[1]) > .5 else p[1]; return (c - w / 2, p[2], c + w / 2, p[2] + h)
def cortinado(M, x0, x1, y0, y1, z, m, n=6, amp=.022):
    """Cortina de tela con pliegues (mira a +Z local)."""
    k = max(4, n * (6, 2, 1)[M.q]); f = M.rnd.uniform(0, 6); S = [[(x0 + (x1 - x0) * i / k, y0 if j == 0 else y1, z + amp * (1 if j == 0 else .8) * math.sin(TAU * n * i / k + f) + .5 * amp * math.sin(5.1 * i / k * n + f)) for i in range(k + 1)] for j in (0, 1)]; M.loft(S, m, cerrado=False, liso=80, bd=0)
def persiana(M, x0, x1, y0, y1, z, m="plastico_blanco", paso=.045):
    """Persiana americana con alguna lama torcida; no siempre baja del todo."""
    n = max(2, int((y1 - y0) / paso / (1 if M.q == 0 else 3))); d = (y1 - y0) / n; R = M.rnd; M.caja((x0, y1 - .03, z - .02), (x1, y1, z + .02), m)
    for i in range(n - 1): y = y0 + d * (i + .5); g = R.uniform(-.012, .012) * (3 if R.random() < .08 else .3); M.cuad((x0, y - d * .30 + g, z + .012), (x1, y - d * .30 - g, z + .012), (x1, y + d * .42 - g, z - .012), (x0, y + d * .42 + g, z - .012), m, n=(0, .3, 1), bd=0)
def ventana(M, p, nor, w, h, que="cortina", tela="tela_gris", marco="pintura_blanca", muro="estuco", prof=.09, corr=False, umbral=True, moldura=None, rejas=False, postigos=None, junta="acero"):
    """Ventana en un hueco ya abierto en el muro (p = centro del umbral, cara de afuera). que: cortina | persiana | oscura | tapada | papel.
    Guillotina de dos hojas, o corrediza (corr). moldura/postigos: materiales opcionales. Vidrio de verdad con lo que hay detras."""
    R = M.rnd; a = w / 2; g = .05; e = -prof
    with M.en(M=marco_pared(p, nor)):
        C.vano(M, (-a, 0, 0), (0, 0, 1), w, h, prof + .02, muro)
        if moldura: t = .09; [M.caja(q0, q1, moldura, ch=.006) for q0, q1 in (((-a - t, -t * .2, 0), (-a, h + t, .025)), ((a, -t * .2, 0), (a + t, h + t, .025)), ((-a - t * 1.2, h, 0), (a + t * 1.2, h + t, .032)))]
        if umbral: M.caja((-a - .07, -.055, e), (a + .07, 0, .055), moldura or "hormigon", ch=.008, bd=.6)
        if que == "tapada":   # terciado atornillado desde la ultima tormenta
            with M.uv(.5, (R.random(), R.random())): M.caja((-a - .1, -.06, .003), (a + .1, h + .08, .018), "osb" if R.random() < .5 else "contrachapado", bd=.8)
            [M.cil((x, y, .018), (x, y, .023), .012, "acero", 6) for x in (-a - .05, 0, a + .05) for y in (0, h * .5, h + .03)]; M.calco("humedad_0", (0, h * .3, .0185), (0, 0, 1), h * .7); return
        if M.q == 2: M.cuad((-a, 0, e), (a, 0, e), (a, h, e), (-a, h, e), "vidrio_oscuro", n=(0, 0, 1)); M.caja((-a, h * .5 - .025, e), (a, h * .5 + .025, e + .03), marco, sin="z") if not corr else M.caja((-.025, 0, e), (.025, h, e + .03), marco, sin="z"); return
        for q0, q1 in (((-a, 0, e - .03), (-a + g, h, e + .03)), ((a - g, 0, e - .03), (a, h, e + .03)), ((-a + g, 0, e - .03), (a - g, g * .8, e + .03)), ((-a + g, h - g * .8, e - .03), (a - g, h, e + .03))): M.caja(q0, q1, marco, sin="z", bd=.5)
        if corr: M.caja((-.028, g * .8, e - .01), (.028, h - g * .8, e + .022), marco, bd=.5)
        else: M.caja((-a + g, h * .5 - .022, e - .01), (a - g, h * .5 + .022, e + .024), marco, bd=.5); [M.caja((s * (a - g) - (.03 if s > 0 else 0), g * .8, e - .005), (s * (a - g) + (.03 if s < 0 else 0), h * .5, e + .018), marco) for s in (-1, 1)]
        z = e - .012; M.cuad((-a + g, g * .8, z), (a - g, g * .8, z), (a - g, h - g * .8, z), (-a + g, h - g * .8, z), "vidrio", n=(0, 0, 1)); zz = z - .34; k = "hollin"
        M.cuad((-a, 0, zz), (a, 0, zz), (a, h, zz), (-a, h, zz), k, n=(0, 0, 1)); C.vano(M, (-a, 0, z - .02), (0, 0, 1), w, h, .32, k)
        if que == "cortina": s = R.uniform(.1, .42); cortinado(M, -a + g, -a + g + (w - 2 * g) * s, .02, h - .02, z - .07, tela); cortinado(M, a - g - (w - 2 * g) * R.uniform(.1, .42), a - g, .02, h - .02, z - .07, tela)
        elif que == "cerrada": cortinado(M, -a + g, a - g, .02, h - .02, z - .07, tela, 11)
        elif que == "persiana": persiana(M, -a + g, a - g, h * R.choice((.02, .02, .3, .5)), h - .03, z - .06)
        elif que == "papel": M.cuad((-a + g, .03, z - .006), (a - g, .03, z - .006), (a - g, h - .03, z - .006), (-a + g, h - .03, z - .006), "cinta_plata", n=(0, 0, 1))
        if rejas: [M.barra((x, .02, .035), (x, h - .02, .035), .008, "pintura_blanca", 5) for x in np.linspace(-a + .06, a - .06, max(3, int(w / .13)))]; [M.caja((-a - .02, y - .012, .028), (a + .02, y + .012, .042), "pintura_blanca") for y in (.08, h * .5, h - .08)]
        if postigos: s_ = .42; [(M.caja((s * (a + .06 + s_ / 2) - s_ / 2, -.02, 0), (s * (a + .06 + s_ / 2) + s_ / 2, h + .02, .03), postigos, ch=.004, bd=.7), [M.caja((s * (a + .06 + s_ / 2) - s_ / 2 + .05, y, .03), (s * (a + .06 + s_ / 2) + s_ / 2 - .05, y + .03, .042), postigos, sin="z", bd=.6) for y in np.arange(.06, h - .06, .055)] if M.q == 0 else None) for s in (-1, 1)]
    if R.random() < .7: M.calco("negro_chorreado_%d" % R.randint(0, 1), np.asarray(p, float) - (0, 0, .42), nor, .8, 0, w * R.uniform(.5, .9), sep=.004)
def puerta_casa(M, p, nor, w=.92, h=2.06, m="pintura_azul", marco="pintura_blanca", medio=False, felpudo=True, num=None, mosq=False):
    """Puerta de entrada con cuarterones, aplicada en el fondo de un vano."""
    with M.en(M=marco_pared(p, nor)):
        a = w / 2; [M.caja(q0, q1, marco, ch=.006, bd=.6) for q0, q1 in (((-a - .09, 0, 0), (-a, h + .09, .05)), ((a, 0, 0), (a + .09, h + .09, .05)), ((-a, h, 0), (a, h + .09, .05)))]; M.caja((-a, .02, 0), (a, h, .03), m, sin="z", bd=.2); M.caja((-a - .05, 0, 0), (a + .05, .02, .09), "aluminio")
        f = [(-1, .14, .62), (1, .14, .62), (-1, .72, 1.28), (1, .72, 1.28), (-1, 1.38, 1.92), (1, 1.38, 1.92)]
        for s, y0, y1 in f[:4 if medio else 6]:
            x0, x1 = sorted((s * .05, s * (a - .1))); M.caja((x0, y0, .03), (x1, y1, .038), m, sin="z", bd=.16); M.caja((x0 + .035, y0 + .035, .038), (x1 - .035, y1 - .035, .048), m, sin="z", bd=.22)
        if medio: M.caja((-a + .12, 1.36, .025), (a - .12, 1.92, .034), "vidrio_oscuro", sin="z"); [M.caja((x - .01, 1.36, .03), (x + .01, 1.92, .042), m) for x in (-.13, .13)]
        M.esfera((a - .085, .98, .075), .031, "laton", 12); M.cil((a - .085, .98, .03), (a - .085, .98, .075), .012, "laton", 8); M.cil((a - .085, 1.13, .03), (a - .085, 1.13, .045), .026, "laton", 10); M.caja((-a + .03, .03, .031), (a - .03, .17, .034), "laton", sin="z"); M.calco("mano", (a - .2, 1.2, .0345), (0, 0, 1), .16, 20); M.calco("rasponazo_2", (-.1, .3, .046), (0, 0, 1), .16)
        M.caja((a + .15, 1.12, 0), (a + .19, 1.2, .018), "plastico_blanco"); M.cil((a + .17, 1.16, .018), (a + .17, 1.16, .023), .009, "led_ambar", 8)
        if num: M.numero(num, (-a - .28, 1.62, .004), (0, 0, 1), .13)
        if mosq: M.caja((-a, .02, .055), (-a + .05, h, .08), "aluminio"); M.caja((a - .05, .02, .055), (a, h, .08), "aluminio"); [M.caja((-a + .05, y, .055), (a - .05, y + .05, .08), "aluminio") for y in (.02, .72, h - .05)]; M.cuad((-a + .05, .07, .066), (a - .05, .07, .066), (a - .05, h - .05, .066), (-a + .05, h - .05, .066), "mosquitero", n=(0, 0, 1))
        if felpudo: M.caja((-.36, 0, .28), (.38, .018, .74), "goma", bd=0); M.calco("polvo_rojo", (0, .0185, .5), (0, 1, 0), .4)
def porton(M, p, nor, w, h, z0=0.0, m="pintura_blanca", hojas=4, nx=4, golpe=1, visor=False):
    """Porton de garaje seccional (paneles que suben al techo); z0 = cuanto quedo levantado."""
    with M.en(M=marco_pared(p, nor)):
        a = w / 2; [M.caja(q0, q1, "pintura_blanca", ch=.006, bd=.6) for q0, q1 in (((-a - .12, 0, 0), (-a, h + .12, .03)), ((a, 0, 0), (a + .12, h + .12, .03)), ((-a, h, 0), (a, h + .12, .03)))]; hh = h / hojas; z = -.14
        for i in range(hojas):
            y0 = z0 + i * hh; y1 = min(h + .02, y0 + hh - .008)
            if y0 > h - .02: break
            M.caja((-a + .004, y0, z - .04), (a - .004, y1, z), m, bd=.4)
            for j in range(nx):
                x0 = -a + (j + .5) * w / nx; q = w / nx * .40
                if y1 - y0 < hh * .7: continue
                if visor and i == hojas - 1: M.caja((x0 - q, y0 + .1, z - .002), (x0 + q, y1 - .1, z + .004), "vidrio_oscuro", sin="z"); continue
                M.caja((x0 - q, y0 + .09, z), (x0 + q, y1 - .09, z + .012), m, sin="z", bd=.14); M.caja((x0 - q + .05, y0 + .14, z + .012), (x0 + q - .05, y1 - .14, z + .02), m, sin="z", bd=.2)
        M.caja((-a + .004, z0 - .02, z - .05), (a - .004, z0 + .005, z + .01), "goma"); M.caja((-.07, z0 + .12, z), (.07, z0 + .16, z + .04), "acero"); [M.caja((s * (a - .02) - .03, 0, z - .1), (s * (a - .02) + .03, h, z - .04), "galvanizado") for s in (-1, 1)]
        M.calco("oxido_chorreado_%d" % M.rnd.randint(0, 2), (a * .55, z0 + hh * 1.1, z + .022), (0, 0, 1), .5); M.calco("rasponazo_0", (-a * .4, z0 + .34, z + .022), (0, 0, 1), .22, 6); M.calco("saltado_1", (a * .2, z0 + .25, z + .022), (0, 0, 1), .3); M.calco("humedad_1", (-a * .7, z0 + .3, z + .022), (0, 0, 1), .5)
        if golpe: M.calco("rasponazo_2", (.35, z0 + .55, z + .023), (0, 0, 1), .3, 30)
def aire_ventana(M, p, nor, m="pintura_crema"):
    """Aire acondicionado de ventana: cajon que asoma, parrilla, mensula oxidada, relleno de terciado y el goteo de anos."""
    with M.en(M=marco_pared(p, nor)):
        M.caja((-.33, 0, -.1), (.33, .42, .40), m, ch=.012, bd=.5); M.caja((-.28, .05, .40), (.28, .37, .412), "pintura_gris_osc", sin="z"); [M.caja((-.28, .06 + i * .034, .405), (.28, .072 + i * .034, .425), m) for i in range(9)] if M.q == 0 else None
        for s in (-1, 1): [M.caja((s * .33 - .006, .08 + i * .05, .06), (s * .33 + .006, .1 + i * .05, .34), "pintura_negra") for i in range(6)] if M.q == 0 else None; M.barra((s * .24, 0, .36), (s * .24, -.34, .01), .012, "oxidado", 6); M.caja((s * .24 - .014, -.014, 0), (s * .24 + .014, 0, .38), "oxidado")
        M.tubo([(.1, .01, .38), (.1, -.05, .39), (.12, -.12, .39)], .006, "plastico_gris", 5); M.calco("oxido_1", (-.12, .2, .426), (0, 0, 1), .24)
    M.calco("negro_chorreado_1", V3(*p) - (0, 0, .75), nor, 1.3, sep=.005); M.calco("oxido_chorreado_0", V3(*p) - (0, 0, .5) + np.cross(UP, nor) * .2, nor, .8, sep=.007)
def condensador(M, p, rz=0):
    """Unidad exterior del aire central sobre su losita."""
    with M.en(p, rz=rz):
        M.caja((-.55, -.55, -.1), (.55, .55, .07), "hormigon", sin="z", bd=.6); M.caja((-.39, -.39, .09), (.39, .39, .86), "pintura_gris", ch=.02, bd=.6); [M.caja((-.37, -.396, .14 + i * .045), (.37, -.39, .158 + i * .045), "pintura_negra", sin="Y") or M.caja((-.37, .39, .14 + i * .045), (.37, .396, .158 + i * .045), "pintura_negra", sin="y") or M.caja((-.396, -.37, .14 + i * .045), (-.39, .37, .158 + i * .045), "pintura_negra", sin="X") for i in range(15)] if M.q == 0 else None
        M.cil((0, 0, .86), (0, 0, .865), .31, "hollin", 24); [M.toro((0, 0, .885), r, .005, "pintura_gris", 24, 4) for r in (.08, .15, .22, .29)]; [M.barra((-.32 * math.cos(t), -.32 * math.sin(t), .885), (.32 * math.cos(t), .32 * math.sin(t), .885), .005, "pintura_gris", 4) for t in (.3, 1.35, 2.4)]; M.tubo([(.39, .25, .25), (.52, .25, .22), (.62, .5, .3), (.62, .95, .4)], .022, "goma", 6, codo=.1); M.calco("oxido_0", (.05, -.397, .3), NF, .3); M.calco("placa_motor", (.2, -.397, .7), NF, .1); M.col((-.45, -.45, 0), (.45, .45, .9))
def medidor(M, p, nor, z1=3.4):
    """Medidor de luz con su cano al mastil del techo y la jabalina."""
    with M.en(M=marco_pared(p, nor)):
        M.caja((-.15, -.22, 0), (.15, .22, .1), "pintura_gris", ch=.01, bd=.6); M.cil((0, .05, .1), (0, .05, .16), .09, "acero", 18); M.esfera((0, .05, .16), .085, "vidrio", 14, desde=90, eje=(0, 0, 1)); M.cil((0, .05, .11), (0, .05, .165), .06, "papel", 14); M.barra((0, .22, .05), (0, z1, .05), .028, "galvanizado", 8); M.torno([(.028, 0), (.05, .02), (.055, .09), (.02, .13), (0, .13)], "galvanizado", 10, c=(0, z1 - .02, .05), eje=(0, 1, 0)); M.barra((-.1, -.22, .04), (-.1, -p[2] + .02, .04), .008, "cobre", 5); M.caja((-.19, -.62, 0), (.13, -.3, .09), "pintura_gris", ch=.008); M.calco("alto_voltaje", (-.03, -.46, .0905), (0, 0, 1), .09)
def cano_techo(M, p, h=.45, r=.04, m="plastico_blanco"): p = V3(*p); M.cil(p - (0, 0, .2), p + (0, 0, h), r, m, 10); M.cil(p + (0, 0, .0), p + (0, 0, .05), r * 2.2, "goma", 10, r1=r * 1.1)
def ventilacion(M, p, m="galvanizado"): p = V3(*p); M.cil(p - (0, 0, .2), p + (0, 0, .22), .13, m, 14); M.torno([(.13, .2), (.21, .24), (.2, .3), (.1, .37), (0, .39)], m, 16, c=p); M.torno([(.2, .24), (.0, .27)], "hollin", 16, c=p)
def farol(M, p, nor, m="pintura_negra", luz=True):
    """Farolito colonial de la entrada."""
    with M.en(M=marco_pared(p, nor)): M.caja((-.05, -.1, 0), (.05, .1, .02), m); M.tubo([(0, .05, .02), (0, .1, .08), (0, .06, .12)], .009, m, 6); M.loft([[(-.045, -.16, .075), (.045, -.16, .075), (.045, -.16, .165), (-.045, -.16, .165)], [(-.06, .02, .06), (.06, .02, .06), (.06, .02, .18), (-.06, .02, .18)]], "luz_calida", liso=0); M.loft([[(-.075, .02, .045), (.075, .02, .045), (.075, .02, .195), (-.075, .02, .195)], [(-.01, .1, .11), (.01, .1, .11), (.01, .1, .13), (-.01, .1, .13)]], m, liso=0); [M.barra((x * .75, -.16, z1), (x, .02, z2), .006, m, 4) for x in (-.06, .06) for z1, z2 in ((.075, .06), (.165, .18))]; M.caja((-.05, -.175, .07), (.05, -.16, .17), m); M.luz((0, -.1, .22), (0, -.75, .65), .3) if luz else None
def cimiento(M, x0, y0, x1, y1, z=.15, m="hormigon"): M.caja((x0 - .05, y0 - .05, -.35), (x1 + .05, y1 + .05, z), m, sin="zZ", paso=(1.4, 1.4, None), bd=.5)
def manchas_muro(M, L):
    for n, p, nor, h in L: M.calco(n, p, nor, h, sep=.004 + .001 * (len(n) % 3))
def maceta(M, p, h=.34, planta="ancha", m="arcilla", esc=1.0, n=10):
    """Maceta con planta de verdad (tarjetas del atlas de arbustos); 'seca' = quedo sin regar."""
    with M.en(p, rz=M.rnd.uniform(0, 360)):
        r = h * .5; M.torno([(0, 0), (r * .66, 0), (r * .92, h * .8), (r * 1.06, h * .8), (r * 1.08, h), (r * .95, h), (r * .92, h * .9)], m, 16, arista=30, bd=.5); M.cil((0, 0, h * .86), (0, 0, h * .9), r * .92, "tierra", 14); follaje(M, (0, 0, h * .88), planta, .55 * esc, n)
def follaje(M, p, planta="ancha", L=.5, n=10, capa="hojas_arbusto", abre=.7):
    """Penacho de tarjetas de hojas que sale de un punto."""
    if not M.on: return
    n = max(3, n // (1, 2, 4)[M.q]); R = M.rnd; u0, v0, u1, v1 = CELDAS["pasto_matas" if capa.startswith("pasto") else "hojas_roble" if "roble" in capa else "hojas_palma" if "palma" in capa else "hojas_arbusto"][planta]; P, N, U = [], [], []; p = V3(*p); as_ = (u1 - u0) / (v1 - v0)
    for i in range(n):
        a = i * 2.39996 + R.uniform(-.3, .3); t = abre * ((i + .5) / n) ** .7; d = V3(math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t)); s = V3(-math.sin(a), math.cos(a), 0); l = L * R.uniform(.75, 1.15); w = l * as_ * .5 * (1, 1.3, 2)[M.q]; k = _u(np.cross(s, d)); c = d * l * .55; e = d * l - UP * l * .25 * t; k = k if k @ (d * (1, 1, 0) + UP * .4) > 0 else -k
        for q0, q1, y0, y1 in ((p * 0, c, 0, .55), (c, e, .55, 1)): F = np.array([q0 - s * w, q0 + s * w, q1 + s * w, q1 - s * w]); W = [(u0, v0 + (v1 - v0) * y0), (u1, v0 + (v1 - v0) * y0), (u1, v0 + (v1 - v0) * y1), (u0, v0 + (v1 - v0) * y1)]; g = np.cross(F[1] - F[0], F[3] - F[0]) @ k > 0; P.append((F if g else F[::-1]) + p); N.append(np.broadcast_to(_u(k * .6 + UP * .5), (4, 3))); U.append(W if g else W[::-1])
    um, M.um2 = M.um2, 0; M._add(np.array(P), np.array(N), np.array(U, float), capa, 0); M.um2 = um
def pastito(M, p0, p1, n, h=.16, ancho=.05):
    """Yuyos que crecen contra un borde (vereda, cerco, casa): tarjetas de matas."""
    p0, p1 = V3(*p0), V3(*p1); R = M.rnd
    for i in range(n if M.q == 0 else n // 2):
        q = p0 + (p1 - p0) * R.random() + V3(R.uniform(-ancho, ancho), R.uniform(-ancho, ancho), -.01); follaje(M, q, R.choice(("mata", "mata", "mata_seca", "yuyo")), h * R.uniform(.7, 1.6), 3, "pasto_hoja", .45)

def techo(M, c, L, A, zt, pend, vu, T, tipo=4, rz=0, vh=.35, tim="revestimiento", bl="pintura_blanca", cielo="pintura_crema", rem=(), canal=(1, 1), bajadas=(), z0=.15, paso=1.6, cel=True):
    """Techo a cuatro (tipo 4) o dos aguas (2) sobre un rectangulo L x A centrado en c, con la cumbrera a lo largo de L. Hace faldones, tapas,
    frentes de alero, cielorrasos, timpanos, canaletas y bajadas. rem: remiendos (cara 0/1, material, x, y, w, h). Devuelve la funcion de altura
    z(x, y) en coordenadas del modelo y la altura de la cumbrera."""
    a, b = L / 2, A / 2; xa, ya = a + (vu if tipo == 4 else vh), b + vu; ze = zt + .12 - vu * pend; zc = ze + ya * pend; xr = xa - ya if tipo == 4 else xa; r0, r1 = (-xr, 0, zc), (xr, 0, zc); f = ((-xa, -ya, ze), (xa, -ya, ze), r1, r0); g = ((xa, ya, ze), (-xa, ya, ze), r0, r1); zs = ze - .15
    with M.en((c[0], c[1], 0), rz=rz):
        faldon(M, *f, T, paso); faldon(M, *g, T, paso); [remiendo(M, *((f, g)[k]), m, *q) for k, m, *q in rem]; cumbrera(M, r0, r1, T)
        for s in (-1, 1): M.viga((-xa, s * ya, ze - .075), (xa, s * ya, ze - .075), .025, .16, bl, UP, bd=.7); M.plano("z", -1, zs, -xa, min(s * ya, s * b), xa, max(s * ya, s * b), cielo, 1.6)
        if tipo == 4:
            faldon(M, (-xa, ya, ze), (-xa, -ya, ze), r0, r0, T, paso); faldon(M, (xa, -ya, ze), (xa, ya, ze), r1, r1, T, paso); [cumbrera(M, (s * xr, 0, zc), (s * xa, t * ya, ze), T) for s in (-1, 1) for t in (-1, 1)]
            for s in (-1, 1): M.viga((s * xa, -ya, ze - .075), (s * xa, ya, ze - .075), .025, .16, bl, UP, bd=.7); M.plano("z", -1, zs, min(s * xa, s * a), -b, max(s * xa, s * a), b, cielo, 1.6)
        else:
            for s in (-1, 1):
                P = [(s * a, -b, zt), (s * a, b, zt), (s * a, b, zt + .1), (s * a, 0, zc - .03), (s * a, -b, zt + .1)]; M.poli3(P if s > 0 else P[::-1], tim, .2); C.celosia_aire(M, (s * a, 0, zt + (zc - zt) * .55), (s, 0, 0), .5, .42, bl, .09, .05) if cel else None
                for t in (-1, 1): M.viga((s * (xa - .015), t * ya, ze - .07), (s * (xa - .015), 0, zc - .07), .035, .16, bl, UP, bd=.7); M.cuad((s * a, t * ya, ze - .12), (s * xa, t * ya, ze - .12), (s * xa, 0, zc - .12), (s * a, 0, zc - .12), cielo, n=(0, 0, -1))
        if canal[0]: canaleta(M, (xa, -ya - .012, ze - .14), (-xa, -ya - .012, ze - .14))
        if canal[1]: canaleta(M, (-xa, ya + .012, ze - .14), (xa, ya + .012, ze - .14))
        for x, s in bajadas: desague(M, (x, s * b), z0, ze - .1, (0, s, 0), vuelo=vu - .02)
    q = rz * RAD; co, se = math.cos(q), math.sin(q)
    def z(x, y): u, v = (x - c[0]) * co + (y - c[1]) * se, -(x - c[0]) * se + (y - c[1]) * co; return min(ze + (ya - abs(v)) * pend, ze + (xa - abs(u)) * pend if tipo == 4 else 1e9)
    return z, zc
def aguilon(M, g0, g1, yg, Ya, ze, pend, vu, T, zt, tim="revestimiento", bl="pintura_blanca", cielo="pintura_crema", rejilla=True):
    """Techito a dos aguas que sale hacia la calle (-Y) y muere en el faldon delantero de un techo de igual pendiente cuyo alero esta en Ya."""
    ga, gb, yv = g0 - vu, g1 + vu, yg - vu; gm = (ga + gb) / 2; zg = ze + (gb - ga) / 2 * pend; yr = Ya + (gb - ga) / 2; faldon(M, (ga, Ya, ze), (ga, yv, ze), (gm, yv, zg), (gm, yr, zg), T); faldon(M, (gb, yv, ze), (gb, Ya, ze), (gm, yr, zg), (gm, yv, zg), T); cumbrera(M, (gm, yv, zg), (gm, yr, zg), T)
    M.poli3([(g0, yg, zt), (g1, yg, zt), (g1, yg, zt + .02), (gm, yg, zg - .05), (g0, yg, zt + .02)], tim, .2); C.celosia_aire(M, (gm, yg, zt + (zg - zt) * .45), NF, .5, .42, bl, .09, .05) if rejilla else None
    for x0, za, x1, zb in ((ga, ze, gm, zg), (gm, zg, gb, ze)): M.viga((x0, yv + .02, za - .07), (x1, yv + .02, zb - .07), .16, .035, bl, NF, bd=.7); M.cuad((x0, yv, za - .13), (x1, yv, zb - .13), (x1, yg, zb - .13), (x0, yg, za - .13), cielo, n=(0, 0, -1))
    for x in (ga, gb): M.viga((x, yv, ze - .075), (x, Ya, ze - .075), .025, .16, bl, UP, bd=.7)
    M.plano("z", -1, ze - .15, ga, yv, g0, Ya, cielo, 1.6); M.plano("z", -1, ze - .15, g1, yv, gb, Ya, cielo, 1.6)
def abrir(M, muros, V, **com):
    """Dibuja muros con sus ventanas. muros: (eje, signo, c, a0, z0, a1, z1, material, huecos extra). V: ventanas (p, normal, w, h, opciones)."""
    for k, sg, c, a0, z0, a1, z1, m, *ex in muros:
        H = [hueco(p, n, w, h) for p, n, w, h, o in V if abs(n["xy".index(k)] - sg) < .5 and abs(p["xy".index(k)] - c) < .02 and a0 <= (p[0] if k == "y" else p[1]) <= a1 and z0 <= p[2] + h / 2 <= z1]; M.plano(k, sg, c, a0, z0, a1, z1, m, .95, H + list(ex[0] if ex else ()))
    for p, n, w, h, o in V: ventana(M, p, n, w, h, **{**com, **o})

# ================================================================= casa del jugador
def casa_a(M):
    """Casa de una planta, 17 x 9,2 m, bloque revocado color crema: porton del garaje a medio abrir, entrada bajo el alero, galeria con mosquitero atras."""
    R = M.rnd; E_, z0, zt = "estuco", .15, 2.62; X0, X1, Y0, Y1 = -8.2, 8.8, -4.6, 4.6; pend, vu = .40, .55; T = "tejas_grises"; bl = "pintura_blanca"; g0, g1, yg = 3.0, 8.8, -7.4; ye = -3.2; xe = -1.2
    cimiento(M, X0, Y0, X1, Y1); M.caja((g0 - .05, yg - .05, -.35), (g1 + .05, Y0, z0), "hormigon", sin="zZY", paso=(1.4, 1.4, None)); M.caja((xe, Y0 - .75, -.35), (g0, ye, z0 - .02), "hormigon", sin="z", paso=(1.2, 1.2, None), bd=.6); M.caja((-.3, Y0 - 1.1, -.35), (2.0, Y0 - .75, .07), "hormigon", sin="z", bd=.6)
    # muros y ventanas
    vf = [((-5.6, Y0, .95), NF, 2.3, 1.3, dict(corr=True, que="cortina", tela="tela_naranja")), ((-2.5, Y0, .95), NF, 1.1, 1.3, dict(que="persiana"))]
    va = [((-3.6, Y1, .15), NA, 2.3, 2.06, dict(corr=True, que="cortina", tela="tela_gris", umbral=False)), ((1.4, Y1, 1.05), NA, 1.3, 1.05, dict(que="cortina", tela="tela_azul")), ((4.2, Y1, .95), NA, 1.0, 1.2, dict(que="cerrada", tela="tela_gris"))]
    vi = [((X0, -2.3, .95), NI, 1.3, 1.25, dict(que="persiana")), ((X0, 1.0, 1.4), NI, .7, .6, dict(que="cerrada", tela="tela_gris")), ((X0, 3.1, .95), NI, 1.0, 1.25, dict(que="tapada"))]; vd = [((X1, 1.6, 1.25), ND, 1.0, .8, dict(que="papel"))]
    H = lambda L: [hueco(p, n, w, h) for p, n, w, h, _ in L]; pa = .95
    M.plano("y", -1, Y0, X0, z0, xe, zt, E_, pa, H(vf)); M.plano("x", 1, xe, Y0, z0, ye, zt, E_, pa); M.plano("y", -1, ye, xe, z0, g0, zt, E_, pa); M.plano("x", -1, g0, yg, z0, ye, zt, E_, pa); M.plano("x", -1, X0, Y0, z0, Y1, zt, E_, pa, H(vi)); M.plano("x", 1, X1, yg, z0, Y1, zt, E_, pa, H(vd)); M.plano("y", 1, Y1, X0, z0, X1, zt, E_, pa, H(va) + [(5.75, z0, 6.65, 2.15)])
    [ventana(M, p, n, w, h, **{**dict(muro=E_, moldura=None), **k}) for p, n, w, h, k in vf + va + vi + vd]
    # garaje: frente con el porton a 0,95 m y lo que se alcanza a ver adentro
    xg, wg = (g0 + g1) / 2, 4.9; M.plano("y", -1, yg, g0, z0, g1, zt, E_, pa, [(xg - wg / 2, z0, xg + wg / 2, 2.3)]); C.vano(M, (xg - wg / 2, yg, .15), NF, wg, 2.15, .12, E_); porton(M, (xg, yg, .15), NF, wg, 2.15, .95); yi = yg + .3
    M.caja((g0 + .15, yi - .2, .1), (g1 - .15, yg + 5.6, .15), "hormigon", sin="zxXyY", paso=1.2); M.plano("x", 1, g0 + .15, yg + .12, .15, yg + 5.6, 2.5, "yeso", 1.4); M.plano("x", -1, g1 - .15, yg + .12, .15, yg + 5.6, 2.5, "yeso", 1.4); M.plano("y", -1, yg + 5.6, g0 + .15, .15, g1 - .15, 2.5, "yeso", 1.4); M.plano("z", -1, 2.5, g0 + .15, yg + .12, g1 - .15, yg + 5.6, "yeso", 2.5)
    with M.hasta(1):
        for x, y, t, rz in ((3.6, -4.9, (.5, .4, .4), 10), (3.62, -4.88, (.42, .36, .3), -8), (4.2, -4.5, (.55, .45, .36), 25), (8.1, -5.6, (.5, .5, .45), 5)): carton(M, (x, y, .15 + (.41 if t[2] == .3 else 0)), t, rz)
        [neumatico(M, (8.2, -4.4, .25 + i * .19), .31, .18) for i in range(3)]; tacho(M, (3.55, -6.2, .15), "pintura_azul"); [M.cil((4.6 + i * .24, -4.1, .15), (4.6 + i * .24, -4.1, .35), .09, R.choice(("aluminio", "acero", "pintura_blanca")), 14) for i in range(4)]; mancha(M, (6.0, -5.6, .15), "aceite", 1.1, sep=.004); mancha(M, (5.2, -4.6, .15), "aceite", .5, sep=.005); M.caja((6.6, -2.4, .15), (7.4, -1.85, 1.9), "pintura_blanca", ch=.03); M.caja((5.0, -2.5, .85), (6.4, -1.9, .92), "madera_vieja"); [M.caja((x, -2.45, .15), (x + .06, -2.39, .85), "madera_vieja") for x in (5.05, 6.3)]; M.tubo([(5.6, -6.7, .3), (5.65, -6.9, .16), (6.4, -6.95, .16)], .012, "plastico_naranja", 6)
    # entrada
    puerta_casa(M, (.55, ye, .13), NF, m="madera_azul", medio=True, num=1418); farol(M, (-.42, ye, 1.85), NF); M.plano("z", -1, zt - .02, xe, Y0 - .1, g0, ye, "pintura_crema", 1.2); M.caja((xe - .02, Y0 - .02, 2.3), (g0, Y0 + .16, zt), bl, sin="Z", bd=.6)
    for x in (.0 - 1.02, 2.82): M.caja((x - .06, Y0 - .0, .13), (x + .06, Y0 + .12, 2.3), bl, ch=.008, bd=.8); M.caja((x - .09, Y0 - .03, .13), (x + .09, Y0 + .15, .3), bl, ch=.006, bd=.9)
    with M.hasta(1): maceta(M, (-.75, Y0 + .4, .13), .36, "ancha"); maceta(M, (2.35, ye - .35, .13), .42, "helecho", "plastico_azul", 1.3); maceta(M, (2.0, Y0 + .1, .13), .26, "helecho2")
    M.caja((1.4, ye - .5, .13), (1.9, ye - .02, .55), "plastico_blanco", ch=.02); M.caja((1.38, ye - .52, .55), (1.92, ye - .0, .59), "plastico_blanco", ch=.01); M.caja((-1.0, Y0 - .5, .13), (-.6, Y0 - .3, .17), "papel", ch=.004)
    # techo principal
    Xa, Xb, Ya, Yb = X0 - vu, X1 + vu, Y0 - vu, Y1 + vu; ze = zt + .12 - vu * pend; hw = (Yb - Ya) / 2; zc = ze + hw * pend; ym = 0.0; r0, r1 = (Xa + hw, ym, zc), (Xb - hw, ym, zc); f = ((Xa, Ya, ze), (Xb, Ya, ze), r1, r0); b = ((Xb, Yb, ze), (Xa, Yb, ze), r0, r1)
    faldon(M, *f, T); faldon(M, *b, T); faldon(M, (Xa, Yb, ze), (Xa, Ya, ze), r0, r0, T); faldon(M, (Xb, Ya, ze), (Xb, Yb, ze), r1, r1, T)
    remiendo(M, *b, "tejas", 3.2, 1.1, 2.4, 1.5); remiendo(M, *b, "tejas_marrones", 11.2, 2.4, 1.5, .9); remiendo(M, *f, "tejas", 2.2, 2.0, 1.8, 1.2)
    # techo del garaje, a dos aguas hacia la calle (los planos calzan con el principal)
    ga, gb, yv = g0 - vu, g1 + vu, yg - vu; gm = (ga + gb) / 2; hg = (gb - ga) / 2 * pend; zg = ze + hg; yr = Ya + (gb - ga) / 2; faldon(M, (ga, Ya, ze), (ga, yv, ze), (gm, yv, zg), (gm, yr, zg), T); faldon(M, (gb, yv, ze), (gb, Ya, ze), (gm, yr, zg), (gm, yv, zg), T)
    M.poli3([(g0, yg, zt), (g1, yg, zt), (g1, yg, zt + .02), (gm, yg, zg - .05), (g0, yg, zt + .02)], "revestimiento", .2); C.celosia_aire(M, (gm, yg, zt + .52), NF, .5, .42, bl, .09, .05)
    for p, q in ((r0, r1), (r0, (Xa, Ya, ze)), (r0, (Xa, Yb, ze)), (r1, (Xb, Yb, ze)), ((gm, yr, zg), r1), ((gm, yv, zg), (gm, yr, zg))): cumbrera(M, p, q, T)
    [M.viga((x0, yv + .02, za - .07), (x1, yv + .02, zb - .07), .16, .035, bl, NF, bd=.7) for x0, za, x1, zb in ((ga, ze, gm, zg), (gm, zg, gb, ze))]; [M.cuad((x0, yv, za - .13), (x1, yv, zb - .13), (x1, yg, zb - .13), (x0, yg, za - .13), "pintura_crema", n=(0, 0, -1)) for x0, za, x1, zb in ((ga, ze, gm, zg), (gm, zg, gb, ze))]
    # aleros: frente, cielorraso y canaletas
    zs = ze - .15
    for a0, a1 in (((Xa, Ya), (ga, Ya)), ((ga, Ya), (ga, yv)), ((gb, yv), (Xb, Yb)), ((Xb, Yb), (Xa, Yb)), ((Xa, Yb), (Xa, Ya))): M.viga((*a0, ze - .075), (*a1, ze - .075), .025, .16, bl, UP, bd=.7)
    for x0, y0, x1, y1 in ((Xa, Ya, ga, Y0), (Xa, Y1, Xb, Yb), (Xa, Y0, X0, Y1), (X1, yv, Xb, Y1), (ga, yv, g0, Ya)): M.plano("z", -1, zs, x0, y0, x1, y1, "pintura_crema", 1.6)
    with M.hasta(1): [M.caja((x - .2, Y1 + .18, zs - .004), (x + .2, Y1 + .36, zs), "pintura_gris_osc") for x in np.arange(-7, 8.5, 2.6)]
    canaleta(M, (Xa, Ya, ze - .13), (ga, Ya, ze - .13)) if False else canaleta(M, (ga - .05, Ya - .012, ze - .14), (Xa, Ya - .012, ze - .14)); canaleta(M, (Xa, Yb + .012, ze - .14), (Xb, Yb + .012, ze - .14)); desague(M, (X0 + .25, Y0), .15, ze - .1, NF); desague(M, (X1 - .3, Y1), .72, ze - .1, NA); desague(M, (X0 + .22, Y1), .15, ze - .1, NA)
    [follaje(M, (x, Yb + .06, ze - .07), R.choice(("mata", "yuyo")), .16, 3, "pasto_hoja", .6) for x in (-6.4, -5.9, 2.2, 6.9)]
    # techo: canos, ventilacion, antena, una rama caida
    ZT = lambda x, y: min(ze + (y - Ya) * pend, ze + (Yb - y) * pend, ze + (x - Xa) * pend, ze + (Xb - x) * pend); [cano_techo(M, (x, y, ZT(x, y))) for x, y in ((-5.2, 2.4), (2.3, 2.9))]; [ventilacion(M, (x, y, ZT(x, y))) for x, y in ((-2.4, 1.3), (3.4, 1.4))]; C.plato_chico(M, (6.6, 2.6, ZT(6.6, 2.6)), .42, (-.5, -1, .7), .55, "pintura_gris"); M.barra((-7.2, 0, 3.0), (-7.2, 0, 6.9), .02, "galvanizado", 6); C.yagi(M, (-7.2, 0, 6.6), (.8, .5, .05), 1.7); C.yagi(M, (-7.2, 0, 6.1), (.8, .5, .05), 1.0); [M.barra((-7.2, 0, 5.6), (x, y, ZT(x, y)), .003, "acero", 3) for x, y in ((-5.4, 2), (-5.2, -2), (-8.4, -.4))]
    with M.hasta(1): M.tubo([(-1.6, 2.9, ZT(-1.6, 2.9) + .05), (-.9, 3.3, ZT(-.9, 3.3) + .04), (.1, 3.4, ZT(.1, 3.4) + .06), (.9, 3.9, ZT(.9, 3.9) + .1)], [.022, .018, .013, .006], "corteza2", 6); follaje(M, (.5, 3.65, ZT(.5, 3.65) + .06), "rama", .5, 4, "hojas_roble", 1.3)
    # fachada de atras: aires de ventana, puerta del garaje, canilla, medidor al costado
    aire_ventana(M, (4.2, Y1 + .0, .97), NA); aire_ventana(M, (X0, -2.3, .97), NI, "plastico_blanco"); puerta_casa(M, (6.2, Y1 - .06, .15), NA, .9, 2.0, "pintura_vieja", felpudo=True); C.vano(M, (6.65, Y1, .15), NA, .9, 2.0, .06, E_); farol(M, (5.45, Y1, 1.9), NA, luz=True); M.caja((5.7, Y1, -.3), (6.75, Y1 + .9, .1), "hormigon", sin="z", bd=.6)
    M.cil((2.75, Y1, .55), (2.75, Y1 + .06, .55), .014, "laton", 8); M.cil((2.75, Y1 + .05, .56), (2.75, Y1 + .08, .49), .012, "laton", 8); M.toro((2.75, Y1 + .045, .6), .032, .006, "pintura_roja", 12, 5, eje=(0, 0, 1)); M.tubo([(2.75, Y1 + .085, .48), (2.78, Y1 + .13, .3), (2.95, Y1 + .22, .13), (3.1, Y1 + .4, .06)], .011, "plastico_verde", 6, codo=.06); manguera(M, (3.25, Y1 + .55, .02), .30, 5, .0115, "plastico_verde", cola=[(3.7, Y1 + .4, .03), (4.3, Y1 + .9, .02), (5.0, Y1 + .75, .02)]); medidor(M, (X1, -1.2, 1.5), ND, 3.1); [M.tubo([(X1 + .03, y, .3), (X1 + .03, y, 2.3)], .009, "plastico_negro", 5) for y in (-.7, -.62)]
    tacho(M, (X1 - .3, Y1 + .52, .0), "plastico_azul", 0, False, r=.28, h=.8); M.cil((X1 - .3, Y1 + .52, .62), (X1 - .3, Y1 + .52, .66), .262, "agua_tanque", 18)
    manchas_muro(M, [("humedad_0", (-7.2, Y1, .55), NA, .9), ("humedad_1", (3.0, Y1, .5), NA, .8), ("humedad_0", (7.6, Y1, .55), NA, .9), ("negro_chorreado_0", (-7.85, Y1, 2.0), NA, 1.1), ("negro_chorreado_1", (2.9, Y1, 2.05), NA, 1.0), ("negro_chorreado_0", (7.5, Y1, 1.95), NA, 1.2), ("humedad_1", (-7.3, Y0, .5), NF, .8), ("negro_chorreado_1", (-3.6, Y0, 2.0), NF, 1.1), ("negro_chorreado_0", (-7.9, Y0, 1.9), NF, 1.2), ("humedad_0", (X0, -.4, .55), NI, .9), ("negro_chorreado_0", (X0, 3.9, 1.9), NI, 1.3), ("humedad_1", (X1, 3.2, .5), ND, .9), ("negro_chorreado_1", (X1, -4.0, 1.9), ND, 1.2), ("saltado_2", (X1, -6.2, .8), ND, .6), ("saltado_0", (-6.9, Y0, .4), NF, .5), ("salpicadura_blanca", (5.2, Y1, .5), NA, .4)])
    C.revoque(M, (-7.6, Y1, 1.25), NA, .26, "bloque_casa"); C.revoque(M, (X1, 3.9, .7), ND, .32, "bloque_casa"); C.revoque(M, (X0, .1, .45), NI, .3, "bloque_casa")
    galeria(M, -7.4, -.2, Y1, 7.9)
    # yuyos contra la casa
    pastito(M, (X0 - .12, Y0, 0), (X0 - .12, Y1, 0), 26); pastito(M, (X1 + .12, yg, 0), (X1 + .12, Y1, 0), 24); pastito(M, (.4, Y1 + .12, 0), (5.4, Y1 + .12, 0), 14); pastito(M, (X0, Y0 - .12, 0), (xe, Y0 - .12, 0), 14)
    for a, b in (((X0, Y0, 0), (xe, Y1, 2.7)), ((xe, ye, 0), (X1, Y1, 2.7)), ((g0, yg, 0), (g1, ye, 2.7)), ((X0 + 1.2, -3.2, 2.7), (X1 - 1.2, 3.2, 3.5)), ((X0 + 3, -1.6, 3.5), (X1 - 3, 1.6, 4.2)), ((xe, Y0 - .75, -.3), (g0, ye, .13)), ((-.3, Y0 - 1.1, -.3), (2.0, Y0 - .75, .07)), ((-1.08, Y0, .1), (-.96, Y0 + .12, 2.6)), ((2.76, Y0, .1), (2.88, Y0 + .12, 2.6)), ((5.7, Y1, -.3), (6.75, Y1 + .9, .1)), ((X1 - .6, Y1 + .2, 0), (X1, Y1 + .82, .8))): M.col(a, b)

def galeria(M, x0, x1, ya, yb):
    """Galeria trasera con mosquitero: perfiles de aluminio, tela metalica con un remiendo de cinta, techo de chapa y los muebles viejos de siempre."""
    R = M.rnd; al = "aluminio"; z0 = .12; h0, h1 = 2.42, 2.18; zp = lambda y: h0 + (h1 - h0) * (y - ya) / (yb - ya); M.caja((x0 - .1, ya, -.35), (x1 + .1, yb + .1, z0), "hormigon", sin="zy", paso=(1.1, 1.1, None), bd=.6)
    P = [(x0, ya + .03), (x0, (ya + yb) / 2), (x0, yb)] + [(x, yb) for x in np.linspace(x0, x1, 7)[1:]] + [(x1, ya + 1.32), (x1, ya + .35), (x1, ya + .03)]
    for x, y in P: M.caja((x - .025, y - .025, z0), (x + .025, y + .025, zp(y)), al, bd=.5)
    for i, ((ax, ay), (bx, by)) in enumerate(zip(P[:-1], P[1:])):
        d = V3(bx - ax, by - ay, 0); L = np.linalg.norm(d); d /= L; k = np.cross(d, UP) * -1; k = k if k @ V3((ax + bx) / 2 - (x0 + x1) / 2, (ay + by) / 2 - (ya + yb) / 2, 0) > 0 else -k; q = lambda t, z: V3(ax, ay, z) + d * t; za, zb = zp(ay), zp(by); pu = i == len(P) - 3
        M.viga(q(0, za - .03), q(L, zb - .03), .05, .06, al, UP, False)
        if pu: continue
        M.viga(q(0, z0 + .03), q(L, z0 + .03), .05, .05, al, UP, False); M.viga(q(0, .62), q(L, .62), .045, .045, al, UP, False); M.cuad(q(.02, z0 + .05), q(L - .02, z0 + .05), q(L - .02, .6), q(.02, .6), "pintura_blanca", n=k, doble=True, bd=.4); M.cuad(q(.02, .64), q(L - .02, .64), q(L - .02, zb - .06), q(.02, za - .06), "mosquitero", n=k)
    M.calco("rasponazo_1", ((x0 + x1) / 2 - 1.9, yb + .003, .38), NA, .2); M.calco("oxido_chorreado_0", (x0 + 1.0, yb + .003, .4), NA, .3); M.calco("humedad_0", (x1 - 1.4, yb + .003, .3), NA, .36); xm = x0 + (x1 - x0) * .42
    with M.hasta(0): M.cuad((xm + .3, yb + .004, 1.1), (xm + .55, yb + .004, 1.14), (xm + .53, yb + .004, 1.36), (xm + .28, yb + .004, 1.33), "cinta_plata", n=NA, doble=True)
    # puerta mosquitera entornada, hacia afuera
    with M.en((x1, ya + 1.32, z0), rz=-90 + 38): w = .95; [M.caja(a, b, al, bd=.6) for a, b in (((0, -.015, .02), (.05, .015, 2.02)), ((w - .05, -.015, .02), (w, .015, 2.02)), ((.05, -.015, .02), (w - .05, .015, .2)), ((.05, -.015, .85), (w - .05, .015, .92)), ((.05, -.015, 1.96), (w - .05, .015, 2.02)))]; M.cuad((.05, 0, .2), (w - .05, 0, .2), (w - .05, 0, 1.96), (.05, 0, 1.96), "mosquitero", n=(0, -1, 0)); M.caja((w - .1, -.05, .95), (w - .07, .05, 1.08), "acero_oscuro"); M.calco("empujar", (w * .5, -.0165, .885), NF, .04); M.barra((.02, .03, 1.7), (.5, .03, 1.7), .012, "acero", 6)
    # techo de chapa con su canaleta tapada
    M.loft([[(x0 - .18, ya + .02, h0 + .05), (x1 + .18, ya + .02, h0 + .05)], [(x0 - .18, yb + .25, h1 + .03), (x1 + .18, yb + .25, h1 + .03)]], "chapa_blanca", cerrado=False, liso=0); M.cuad((x0 - .18, ya + .02, h0 + .01), (x1 + .18, ya + .02, h0 + .01), (x1 + .18, yb + .25, h1 - .01), (x0 - .18, yb + .25, h1 - .01), "pintura_blanca", n=(0, 0, -1)); M.viga((x0 - .18, yb + .25, h1 + .01), (x1 + .18, yb + .25, h1 + .01), .03, .1, "pintura_blanca", UP, bd=.7); [M.viga((x, ya + .02, h0 - .02), (x, yb, h1 - .02), .05, .07, al, UP, False) for x in np.linspace(x0, x1, 7)[1:-1]]; canaleta(M, (x0 - .18, yb + .27, h1 - .06), (x1 + .18, yb + .27, h1 - .06)); M.calco("oxido_0", (x0 + 1.4, ya + 2.0, h0 + .02), (0, .07, 1), .9, sep=.012); M.calco("humedad_1", (x1 - 2.0, ya + 1.7, h0 + .04), (0, .07, 1), 1.6, sep=.012)
    # adentro
    with M.hasta(1):
        with M.en((x0 + 1.25, ya + .62, z0)):   # sillon de mimbre viejo con almohadones
            M.caja((-.95, -.36, .16), (.95, .36, .3), "madera_vieja", ch=.02); [M.caja((x - .09, -.4, .0), (x + .09, .38, .58), "madera_vieja", ch=.03) for x in (-.9, .9)]; M.caja((-.9, -.42, .16), (.9, -.28, .85), "madera_vieja", ch=.04); [M.caja((x - .42, -.28, .3), (x + .42, .36, .46), "tela_azul" if x < 0 else "tela_gris", ch=.05) for x in (-.43, .43)]; [M.caja((x - .4, -.3, .45), (x + .4, -.12, .9), "tela_azul", ch=.06) for x in (-.43, .43)]
        with M.en((x0 + 3.1, ya + 1.9, z0), rz=20): M.cil((0, 0, .66), (0, 0, .69), .5, "vidrio", 24); M.toro((0, 0, .675), .5, .014, "pintura_blanca", 24, 6); [M.tubo([(.14 * c, .14 * s, .66), (.1 * c, .1 * s, .3), (.42 * c, .42 * s, .01)], .014, "pintura_blanca", 6, codo=.1) for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1))]; M.cil((.1, .12, .69), (.1, .12, .81), .033, "aluminio", 14); M.cil((-.2, -.05, .69), (-.2, -.05, .8), .04, "plastico_rojo", 14, r1=.048); M.caja((-.1, -.36, .69), (.13, -.06, .7), "papel"); M.calco("marcador_2", (.01, -.2, .7005), (0, 0, 1), .06)
        for x, y, rz in ((x0 + 2.3, ya + 2.2, -65), (x0 + 3.9, ya + 1.5, 110)): silla_jardin(M, (x, y, z0), rz)
        M.caja((x1 - 1.0, ya + .1, z0), (x1 - .35, ya + .55, z0 + .42), "plastico_rojo", ch=.03); M.caja((x1 - 1.02, ya + .08, z0 + .42), (x1 - .33, ya + .57, z0 + .49), "plastico_blanco", ch=.02); maceta(M, (x0 + .35, yb - .35, z0), .4, "helecho", "plastico_verde", 1.4, 14); maceta(M, (x0 + .8, yb - .3, z0), .28, "ancha"); maceta(M, (x1 - .4, yb - .35, z0), .34, "mirto", "arcilla", 1.1)
        with M.en(((x0 + x1) / 2, (ya + yb) / 2, zp((ya + yb) / 2) - .08)): M.cil((0, 0, -.18), (0, 0, .04), .012, "pintura_blanca", 8); M.cil((0, 0, -.3), (0, 0, -.18), .1, "pintura_blanca", 16); [M.cuad((.12 * math.cos(a) - .06 * math.sin(a), .12 * math.sin(a) + .06 * math.cos(a), -.25), (.62 * math.cos(a) - .075 * math.sin(a), .62 * math.sin(a) + .075 * math.cos(a), -.25), (.62 * math.cos(a) + .075 * math.sin(a), .62 * math.sin(a) - .075 * math.cos(a), -.235), (.12 * math.cos(a) + .06 * math.sin(a), .12 * math.sin(a) - .06 * math.cos(a), -.235), "madera_vieja", n=(0, 0, 1), doble=True) for a in np.arange(5) * TAU / 5]; M.esfera((0, 0, -.33), .07, "luz_calida", 12); M.luz((0, 0, -.42), (0, 0, -1), .5)
        L_ = curva_cable((x0 + .05, yb - .06, h1 - .12), ((x0 + x1) / 2, yb - .06, h1 - .1), .16, 10)[:-1] + curva_cable(((x0 + x1) / 2, yb - .06, h1 - .1), (x1 - .05, yb - .06, h1 - .12), .2, 10); M.tubo(L_, .004, "plastico_negro", 4, tapas=False, bd=0); [M.esfera(q - (0, 0, .035), .022, "luz_calida" if i % 5 else "plastico_blanco", 8) for i, q in enumerate(L_[1:-1])]
        C.trapo(M, (x0 + 5.6, ya + 1.4, z0), (.9, .6), .02, 8, "tela_gris")
    for a, b in (((x0 - .1, ya, -.3), (x1 + .1, yb + .1, z0)), ((x0 - .04, ya, z0), (x0 + .04, yb, 2.2)), ((x0, yb - .04, z0), (x1, yb + .04, 2.2)), ((x1 - .04, ya + 1.32, z0), (x1 + .04, yb, 2.2)), ((x0 + .3, ya + .2, z0), (x0 + 2.2, ya + 1.0, .6)), ((x0 + 2.65, ya + 1.45, z0), (x0 + 3.55, ya + 2.35, .8))): M.col(a, b)

def silla_jardin(M, p, rz=0, m="plastico_viejo_blanco"):
    """Silla de plastico apilable, amarillenta."""
    with M.en(p, rz=rz):
        [M.loft([[(sx * (.21 + .03 * (1 - z / .42)) + a, sy * (.2 + .03 * (1 - z / .42)) + b, z) for a, b in ((-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02))] for z in (0, .42)], m, liso=0) for sx in (-1, 1) for sy in (-1, 1)]; S = [[(-.25, -.24, .42), (.25, -.24, .42)], [(-.25, .1, .405), (.25, .1, .405)], [(-.24, .2, .43), (.24, .2, .43)], [(-.23, .27, .62), (.23, .27, .62)], [(-.2, .33, .84), (.2, .33, .84)]]
        M.loft(S, m, cerrado=False, liso=60); M.loft([[(x, y + .012 * (z > .43), z - .012 * (z <= .43)) for x, y, z in f[::-1]] for f in S], m, cerrado=False, liso=60); [M.tubo([(s * .25, -.22, .42), (s * .27, -.21, .64), (s * .27, .1, .66), (s * .235, .28, .66)], .016, m, 6, codo=.05) for s in (-1, 1)]

# ================================================================= casas vecinas
def panel_techo(M, z, x, y, w, h, m="panel_solar", lado=-1, pend=.42):
    """Panel apoyado en el faldon delantero (lado -1) o trasero (1); (x, y) = centro."""
    n = _u((0, lado * pend, 1)); v = _u(V3(0, -lado, pend)); u = V3(1, 0, 0) * -lado * -1; c = V3(x, y, z(x, y)) + n * .09; p = lambda s, t, d=0: c + u * s * w / 2 + v * t * h / 2 + n * d; M.cuad(p(-1, -1), p(1, -1), p(1, 1), p(-1, 1), m, n=n, uv=[(0, 0), (w, 0), (w, h), (0, h)]); [M.viga(p(*a, -.03), p(*b, -.03), .045, .08, "aluminio", n, bd=.5) for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1)))]
def arcada(M, y, x0, x1, a0, a1, z0, zi, zt, m, esp=.24):
    """Frente de un porche con arco de medio punto rebajado."""
    k = M.nl(18); c, w = (a0 + a1) / 2, (a1 - a0) / 2; h = w * .55; A = [(c + w * math.cos(math.pi * i / k), zi + h * math.sin(math.pi * i / k)) for i in range(k + 1)][::-1]; P = [(x0, z0), (a0, z0), *A, (a1, z0), (x1, z0), (x1, zt), (x0, zt)]; M.poli3([(x, y, z) for x, z in P], m, .3); M.poli3([(x, y + esp, z) for x, z in P[::-1]], m, .3); L = [(a0, z0), *A, (a1, z0)]; o = V3(c, 0, zi - .4)
    for (xa, za), (xb, zb) in zip(L[:-1], L[1:]): M.cuad((xa, y, za), (xa, y + esp, za), (xb, y + esp, zb), (xb, y, zb), m, n=o - V3((xa + xb) / 2, 0, (za + zb) / 2), bd=.2)
    [M.cuad((x, y, z0), (x, y + esp, z0), (x, y + esp, zt), (x, y, zt), m, n=(s_, 0, 0), bd=.3) for x, s_ in ((x0, -1), (x1, 1))]
def casa_b(M, muro="estuco_salmon", T="tejas_curtidas", puerta_m="madera", num=1422, rejas=True):
    """14 x 11 m, revoque salmon y teja colonial, porche con arco, rejas blancas y cochera abierta al costado izquierdo."""
    R = M.rnd; X0, X1, Y0, Y1 = -7, 7, -5.5, 5.5; z0, zt = .15, 2.75; pend, vu = .42, .6; bl = "pintura_blanca"; g0, g1, yg = -2.1, 1.7, -7.2; cimiento(M, X0, Y0, X1, Y1); M.caja((g0 - .05, yg - .05, -.35), (g1 + .05, Y0, z0), "hormigon", sin="zY", paso=(1.2, 1.2, None)); M.caja((-1.1, yg - .5, -.35), (.7, yg - .05, .08), "hormigon", sin="z", bd=.6)
    V = [((-4.7, Y0, .85), NF, 1.9, 1.35, dict(corr=True, que="persiana", rejas=rejas, moldura=bl)), ((4.6, Y0, .85), NF, 2.3, 1.35, dict(corr=True, que="cortina", tela="tela_gris", rejas=rejas, moldura=bl)), ((X1, -2.9, .95), ND, 1.1, 1.2, dict(que="cerrada", tela="tela_azul", rejas=rejas)), ((X1, 2.2, 1.3), ND, .7, .7, dict(que="persiana")), ((-3.4, Y1, .15), NA, 2.4, 2.1, dict(corr=True, que="cortina", tela="tela_gris", umbral=False)), ((1.2, Y1, 1.1), NA, 1.4, 1.0, dict(que="persiana")), ((5.0, Y1, .95), NA, 1.1, 1.2, dict(que="cerrada", tela="tela_naranja")), ((X0, 3.9, 1.2), NI, .9, .9, dict(que="persiana"))]
    abrir(M, [("y", -1, Y0, X0, z0, X1, zt, muro), ("y", 1, Y1, X0, z0, X1, zt, muro), ("x", -1, X0, Y0, z0, Y1, zt, muro), ("x", 1, X1, Y0, z0, Y1, zt, muro)], V, muro=muro)
    z, zc = techo(M, (0, 0), 14, 11, zt, pend, vu, T, 4, canal=(0, 1), bajadas=((-6.7, 1), (6.7, 1)), rem=((0, "tejas_rojas", 10.4, 1.2, 1.5, 1.6), (1, "tejas_rojas", 3.0, 2.0, 2.2, 1.2))); aguilon(M, g0, g1, yg, Y0 - vu, zt + .12 - vu * pend, pend, vu, T, zt, muro, rejilla=False)
    arcada(M, yg, g0, g1, g0 + .55, g1 - .55, z0, 1.75, zt, muro); [(M.plano("x", s, x, yg + .24, z0, Y0, zt, muro, 1), M.plano("x", -s, x - s * .2, yg + .24, z0, Y0, zt, muro, 1)) for x, s in ((g0, -1), (g1, 1))]; M.plano("z", -1, zt - .02, g0 + .2, yg + .2, g1 - .2, Y0, "pintura_crema", 1); puerta_casa(M, (-.2, Y0, z0), NF, 1.0, 2.1, puerta_m, num=num); farol(M, (.95, Y0, 1.85), NF, "hierro")
    with M.hasta(1): maceta(M, (g0 + .5, Y0 - .35, z0), .45, "ancha", "arcilla", 1.3, 12); maceta(M, (g1 - .45, yg - .35, .0), .5, "mirto", "arcilla", 1.3, 12); maceta(M, (g0 + .3, yg - .4, .0), .42, "ancha", "arcilla", 1.2, 12); silla_jardin(M, (1.0, Y0 - .6, z0), 200, "plastico_viejo_verde")
    # cochera
    c0, c1, ya, yb = -11.9, X0, -4.6, 3.4; M.caja((c0 - .1, ya - .1, -.3), (c1, yb + .1, .1), "hormigon", sin="zX", paso=(1.3, 1.3, None), bd=.5); [M.caja((c0, y - .16, .1), (c0 + .32, y + .16, 2.5), muro, ch=.01, bd=.4) for y in (ya + .3, -.6, yb - .2)]; M.caja((c0 - .25, ya - .3, 2.62), (c1, yb + .25, 2.68), "asfalto_viejo", sin="zxXyY", paso=2); M.caja((c0 - .25, ya - .3, 2.44), (c1, yb + .25, 2.62), bl, sin="ZXz", paso=2, bd=.5); M.plano("z", -1, 2.44, c0 - .25, ya - .3, c1, yb + .25, "pintura_crema", 1.6); [M.viga((x, ya, 2.4), (x, yb, 2.4), .09, .1, bl) for x in (-10.7, -9.4, -8.1)]
    M.caja((c0 + .2, yb - 1.3, .1), (c1, yb, 2.44), muro, sin="zZXY", paso=1.2); M.plano("y", 1, yb, c0 + .2, .1, c1, 2.44, muro, 1.2); puerta_casa(M, (-9.4, yb - 1.3, .1), NF, .8, 2.0, "pintura_vieja", felpudo=False); mancha(M, (-9.3, -1.5, .1), "aceite", 1.0, sep=.004); mancha(M, (-9.7, -3.4, .1), "aceite", .5, sep=.005); tacho(M, (-7.45, 1.3, .1), "plastico_viejo_azul", 0, True, r=.27, h=.8); M.caja((-11.4, 1.2, .1), (-10.6, 1.9, .5), "carton", ch=.01); medidor(M, (X0, 4.9, 1.5), NI, 3.0); condensador(M, (X1 + .75, 0.0, .1)); aire_ventana(M, (1.2, Y1 + .0, 1.12), NA, "plastico_viejo_blanco") if muro != "estuco_salmon" else None
    [cano_techo(M, (x, y, z(x, y))) for x, y in ((-3.2, 2.6), (3.6, 3.0))]; ventilacion(M, (0.4, 2.0, z(.4, 2.0))); C.plato_chico(M, (5.2, 2.2, z(5.2, 2.2)), .42, (-.5, -1, .7), .55, "pintura_gris"); [panel_techo(M, z, x, -2.9, 1.15, 2.1, "vidrio_oscuro", -1, pend) for x in (3.2, 4.5)]; M.tubo([(3.2, -2.0, z(3.2, -2.0) + .1), (3.0, -1.2, z(3, -1.2) + .06), (2.9, .4, z(2.9, .4) + .1)], .02, "goma", 5)
    manchas_muro(M, [("humedad_0", (-5.9, Y0, .5), NF, .8), ("negro_chorreado_0", (-6.6, Y0, 2.0), NF, 1.2), ("negro_chorreado_1", (6.5, Y0, 2.0), NF, 1.1), ("humedad_1", (2.9, Y0, .45), NF, .7), ("humedad_0", (X1, -4.6, .5), ND, .9), ("negro_chorreado_0", (X1, 4.6, 1.9), ND, 1.2), ("saltado_1", (X1, .9, .7), ND, .5), ("humedad_1", (3.0, Y1, .5), NA, .9), ("negro_chorreado_1", (-6.0, Y1, 1.9), NA, 1.2), ("humedad_0", (-1.2, Y1, .5), NA, .7)]); C.revoque(M, (X1, 3.6, .8), ND, .3, "bloque_casa"); C.revoque(M, (-5.6, Y1, .8), NA, .24, "bloque_casa"); pastito(M, (X0, Y0 - .1, 0), (g0, Y0 - .1, 0), 14); pastito(M, (g1, Y0 - .1, 0), (X1, Y0 - .1, 0), 16); pastito(M, (X1 + .1, Y0, 0), (X1 + .1, Y1, 0), 16)
    for a, b in (((X0, Y0, 0), (X1, Y1, 2.9)), ((X0 + 1.5, -4, 2.9), (X1 - 1.5, 4, 3.8)), ((X0 + 4, -2, 3.8), (X1 - 4, 2, 4.9)), ((g0 - .05, yg - .05, -.3), (g1 + .05, Y0, z0)), ((g0, yg, 0), (g0 + .55, yg + .24, 2.7)), ((g1 - .55, yg, 0), (g1, yg + .24, 2.7)), ((g0, yg, 0), (g0 + .2, Y0, 2.7)), ((g1 - .2, yg, 0), (g1, Y0, 2.7)), ((c0 - .1, ya - .1, -.3), (c1, yb + .1, .1)), ((c0 - .25, ya - .3, 2.44), (c1, yb + .25, 2.68)), ((c0 + .2, yb - 1.3, 0), (c1, yb, 2.5)), *[((c0, y - .16, 0), (c0 + .32, y + .16, 2.5)) for y in (ya + .3, -.6, yb - .2)]): M.col(a, b)
def casa_c(M, sid="revestimiento_azul", T="tejas_marrones", post="madera_azul", base="ladrillo_casa", num=1417):
    """Dos plantas: ladrillo visto abajo y tablillas arriba, porche con baranda, postigos y ala de garaje."""
    R = M.rnd; X0, X1, Y0, Y1 = -4.8, 4.8, -4.6, 4.6; z0, zm, zt = .3, 2.95, 5.6; bl = "pintura_blanca"; cimiento(M, X0, Y0, X1, Y1, z0)
    pv = dict(postigos=post, moldura=bl); V = [((-2.7, Y0, .95), NF, 1.9, 1.45, dict(corr=True, que="cortina", tela="tela_gris", moldura=bl)), ((3.3, Y0, .95), NF, 1.0, 1.45, dict(que="persiana", **pv)), ((-3.2, Y0, 3.7), NF, .95, 1.35, dict(que="cortina", tela="tela_naranja", **pv)), ((0, Y0, 3.7), NF, .95, 1.35, dict(que="persiana", **pv)), ((3.2, Y0, 3.7), NF, .95, 1.35, dict(que="cerrada", tela="tela_azul", **pv)),
         ((X0, -2.2, .95), NI, 1.0, 1.35, dict(que="persiana", moldura=bl)), ((X0, 2.0, 1.2), NI, 1.4, 1.0, dict(que="cortina", tela="tela_gris", moldura=bl)), ((X0, -2.2, 3.7), NI, .95, 1.35, dict(que="cerrada", tela="tela_gris", moldura=bl)), ((X0, 2.2, 3.7), NI, .95, 1.35, dict(que="persiana", moldura=bl)), ((-2.6, Y1, z0), NA, 2.4, 2.1, dict(corr=True, que="cortina", tela="tela_gris", umbral=False, moldura=bl)), ((2.6, Y1, 1.1), NA, 1.4, 1.1, dict(que="persiana", moldura=bl)), ((-2.6, Y1, 3.7), NA, .95, 1.35, dict(que="cortina", tela="tela_azul", moldura=bl)), ((.4, Y1, 4.0), NA, .6, .7, dict(que="cerrada", tela="tela_gris", moldura=bl)), ((3.0, Y1, 3.7), NA, .95, 1.35, dict(que="papel", moldura=bl)), ((X1, 0, 3.9), ND, .95, 1.1, dict(que="persiana", moldura=bl))]
    M_ = [("y", -1, Y0, X0, z0, X1, zm, base), ("y", -1, Y0, X0, zm, X1, zt, sid), ("y", 1, Y1, X0, z0, X1, zm, base), ("y", 1, Y1, X0, zm, X1, zt, sid), ("x", -1, X0, Y0, z0, Y1, zm, base), ("x", -1, X0, Y0, zm, Y1, zt, sid), ("x", 1, X1, Y0, z0, Y1, zm, base), ("x", 1, X1, Y0, zm, Y1, zt, sid)]; abrir(M, M_, V, muro=sid)
    M.caja((X0 - .03, Y0 - .03, zm - .1), (X1 + .03, Y1 + .03, zm + .08), bl, sin="", bd=.6); [M.caja((x - .07, y - .07, zm + .08), (x + .07, y + .07, zt), bl, sin="zZ", bd=.5) for x in (X0 + .04, X1 - .04) for y in (Y0 + .04, Y1 - .04)]
    z, zc = techo(M, (0, 0), 9.6, 9.2, zt, .55, .45, T, 2, tim=sid, bajadas=((-4.5, -1), (4.5, 1), (-4.5, 1)), z0=z0, rem=((0, "tejas", 5.6, 3.0, 2.2, 1.2), (1, "tejas_grises", 1.0, .8, 1.8, 1.6)))
    # porche
    px0, px1, py = X0, 1.35, -6.7; M.caja((px0 - .05, py - .05, -.3), (px1 + .05, Y0, z0 - .02), "terraza", sin="zY", paso=(1.1, 1.1, None), bd=.6); [M.caja((-.15 - .75, py - .3 * (i + 1), -.3), (-.15 + .75, py - .3 * i - .05 * (i == 0), .2 - .1 * i), "terraza", sin="z", bd=.8) for i in range(2)]; zp0, zp1 = 2.62, 3.25; faldon(M, (px0 - .25, py - .3, zp0), (px1 + .25, py - .3, zp0), (px1 + .25, Y0, zp1), (px0 - .25, Y0, zp1), T, 1.4); M.plano("z", -1, zp0 - .1, px0 - .2, py - .25, px1 + .2, Y0, "pintura_crema", 1.3); M.viga((px0 - .25, py - .29, zp0 - .07), (px1 + .25, py - .29, zp0 - .07), .03, .16, bl, UP, bd=.7)
    for x, s in ((px0 - .25, -1), (px1 + .25, 1)): M.poli3([(x, py - .3, zp0 - .12), (x, Y0, zp0 - .12), (x, Y0, zp1 - .02), (x, py - .3, zp0 - .01)][::s], sid, .3)
    canaleta(M, (px1 + .25, py - .31, zp0 - .12), (px0 - .25, py - .31, zp0 - .12)); K = [px0 + .1, -2.3, -.95, px1 - .1]
    for x in K: M.caja((x - .06, py, z0 - .02), (x + .06, py + .12, zp0 - .1), bl, ch=.008, bd=.7); M.caja((x - .09, py - .03, z0 - .02), (x + .09, py + .15, z0 + .16), bl, ch=.006, bd=.8); M.caja((x - .09, py - .03, zp0 - .24), (x + .09, py + .15, zp0 - .1), bl, ch=.006, bd=.6)
    def bal(p, q):
        p, q = V3(*p), V3(*q); L = np.linalg.norm(q - p); [M.viga(p + (0, 0, h), q + (0, 0, h), .07, .045, bl, UP, False, bd=.8) for h in (.1, .9)]
        with M.hasta(1): n = int(L / (.13 if M.q == 0 else .4)); [M.caja(p + (q - p) * i / n + V3(-.016, -.016, .12), p + (q - p) * i / n + V3(.016, .016, .88), bl, sin="zZ", bd=.6) for i in range(1, n) if not (M.q == 0 and R.random() < .04)]
    [bal((a, py + .06, z0 - .02), (b, py + .06, z0 - .02)) for a, b in ((K[0], K[1]), (K[1], K[2]))]; bal((px0 + .1, py + .1, z0 - .02), (px0 + .1, Y0 - .02, z0 - .02)); bal((px1 - .1, py + .1, z0 - .02), (px1 - .1, Y0 - .02, z0 - .02)); puerta_casa(M, (-.15, Y0, z0), NF, .95, 2.1, post, medio=True, num=num, mosq=True); farol(M, (.75, Y0, 2.1), NF)
    with M.hasta(1):
        with M.en((-3.5, -5.3, z0 - .02), rz=4): [M.caja((-.7, y, .40), (.7, y + .08, .43), "madera_vieja", ch=.004) for y in (-.2, -.1, 0, .1)]; [M.caja((-.7, .2, h), (.7, .23, h + .09), "madera_vieja", ch=.004) for h in (.55, .68, .81)]; [M.caja((x - .03, -.2, 0), (x + .03, .24, .4), "madera_vieja") for x in (-.6, .6)]; [M.caja((x - .03, .23, 0), (x + .03, .27, .92), "madera_vieja") for x in (-.6, .6)]
        maceta(M, (1.0, -6.3, z0 - .02), .36, "helecho", "arcilla", 1.4, 14); maceta(M, (-4.4, -6.3, z0 - .02), .36, "mirto", "arcilla", 1.0); [M.barra((x, -5.7, zp0 - .1), (x, -5.7, zp0 - .5), .004, "acero", 3) for x in (-3.4,)]; follaje(M, (-3.4, -5.7, zp0 - .62), "helecho", .5, 14, abre=1.5); M.torno([(0, 0), (.1, .02), (.15, .12), (.14, .12)], "arcilla", 12, c=(-3.4, -5.7, zp0 - .68))
    # garaje
    h0, h1, k0, k1, zg = X1, 11.2, -3.6, 3.4, 2.75; cimiento(M, h0, k0, h1, k1); gm = (h0 + h1) / 2; wg = 4.7; M.plano("y", -1, k0, h0, .15, h1, zg, base, .95, [(gm - wg / 2, .15, gm + wg / 2, 2.35)]); M.plano("x", 1, h1, k0, .15, k1, zg, base, .95); M.plano("y", 1, k1, h0, .15, h1, zg, base, .95, [(8.6, .15, 9.5, 2.15)]); techo(M, (gm, (k0 + k1) / 2), k1 - k0, h1 - h0, zg, .5, .4, T, 2, 90, tim=sid, canal=(1, 0)); C.vano(M, (gm - wg / 2, k0, .15), NF, wg, 2.2, .12, base); porton(M, (gm, k0, .15), NF, wg, 2.2, 0, visor=True); C.vano(M, (9.5, k1, .15), NA, .9, 2.0, .06, base); puerta_casa(M, (9.05, k1 - .06, .15), NA, .9, 2.0, "pintura_vieja")
    condensador(M, (X0 - .8, .2, .1)); medidor(M, (X1 + .0, 3.9, 1.5), ND, 3.4); aire_ventana(M, (X0, 2.2, 3.72), NI); C.plato_chico(M, (4.2, 1.0, z(4.2, 1.0)), .42, (.4, -1, .7), .5, "pintura_gris"); [cano_techo(M, (x, y, z(x, y)), .5) for x, y in ((-2.0, 1.6), (1.8, 2.2))]; ventilacion(M, (.2, 1.0, z(.2, 1.0))); ventilacion(M, (-3.0, 1.0, z(-3.0, 1.0)))
    # al lado de la chimenea, la teja rota: fieltro a la vista, la tabla podrida y dos tejas corridas
    if M.q < 2:
        nt = _u((0, .55, 1)); G = lambda u, v, d: V3(u, v, z(u, v)) + nt * d; gira = lambda u, v, w, h, g, d: [G(u + a * math.cos(g) - b * math.sin(g), v + a * math.sin(g) + b * math.cos(g), d) for a, b in ((-w / 2, h / 2), (w / 2, h / 2), (w / 2, -h / 2), (-w / 2, -h / 2))]
        M.poli3([G(u, v, .014) for u, v in ((-4.52, 1.30), (-4.16, 1.36), (-3.86, 1.27), (-3.72, 1.02), (-3.90, .80), (-4.22, .74), (-4.56, .84))][::-1], "hollin"); M.cuad(*gira(-4.14, 1.04, .42, .26, .06, .018), "madera_vieja", n=nt); M.cuad(*gira(-4.10, 1.03, .16, .11, .3, .021), "hollin", n=nt)
        [M.cuad(*gira(u, v, .33, .17, g, d), T, n=nt, bd=.6, doble=True) for u, v, g, d in ((-3.98, 1.62, .42, .035), (-4.42, 2.35, -.75, .03), (-4.50, .98, .16, .028))]; M.calco("humedad_1", G(-4.15, 1.9, .02), nt, 1.1, sep=.02)
    # chimenea de ladrillo
    M.caja((X0 - .55, -.55, 0), (X0, .55, 6.4), base, sin="zX", paso=1.1, bd=.4); M.caja((X0 - .45, -.42, 6.4), (X0 - .0, .42, zc + .55), base, sin="z", paso=1.1, bd=.4); M.caja((X0 - .52, -.5, zc + .5), (X0 + .06, .5, zc + .62), "hormigon", ch=.02, bd=.8); [M.cil((X0 - .22, y, zc + .6), (X0 - .22, y, zc + .85), .1, "arcilla", 12) for y in (-.2, .2)]; M.calco("hollin_0", (X0 - .451, 0, zc + .2), NI, .6)
    manchas_muro(M, [("negro_chorreado_0", (-4.2, Y0, 4.9), NF, 1.2), ("negro_chorreado_1", (4.4, Y0, 4.9), NF, 1.1), ("humedad_0", (1.7, Y0, 3.4), NF, .7), ("negro_chorreado_1", (X0, 3.8, 4.8), NI, 1.3), ("humedad_1", (X0, 3.6, .8), NI, .9), ("negro_chorreado_0", (-4.0, Y1, 4.8), NA, 1.4), ("humedad_0", (4.0, Y1, 3.5), NA, .9), ("humedad_1", (.6, Y1, .8), NA, .9), ("negro_chorreado_1", (X1, 3.6, 4.7), ND, 1.2), ("humedad_0", (h1, 1.8, .6), ND, .9), ("negro_chorreado_0", (h1, -2.8, 2.0), ND, 1.2)]); pastito(M, (X0, py - .15, 0), (-1.0, py - .15, 0), 12); pastito(M, (X0 - .1, Y0, 0), (X0 - .1, Y1, 0), 16); pastito(M, (h1 + .1, k0, 0), (h1 + .1, k1, 0), 14)
    for a, b in (((X0, Y0, 0), (X1, Y1, 5.7)), ((X0, -3, 5.7), (X1, 3, 6.8)), ((X0, -1.2, 6.8), (X1, 1.2, 7.8)), ((h0, k0, 0), (h1, k1, 2.9)), ((h0 + 1, k0, 2.9), (h1 - 1, k1, 3.7)), ((px0 - .05, py - .05, -.3), (px1 + .05, Y0, z0 - .02)), ((-.9, py - .6, -.3), (.6, py - .05, .15)), ((K[0], py, z0), (K[2], py + .12, 1.2)), ((px0 + .04, py, z0), (px0 + .16, Y0, 1.2)), ((px1 - .16, py, z0), (px1 - .04, Y0, 1.2)), *[((x - .08, py, z0), (x + .08, py + .14, 2.6)) for x in K[2:]], ((px0 - .25, py - .3, 2.5), (px1 + .25, Y0, 2.65)), ((X0 - .55, -.55, 0), (X0, .55, 6.4))): M.col(a, b)
def casa_d(M, muro="bloque_crema", T="chapa_gris", lona=True, num=1409):
    """Bungalow de bloque pintado con techo de chapa remendado, lona azul, una ventana tapiada y un anexo de terciado atras."""
    R = M.rnd; X0, X1, Y0, Y1 = -5.6, 5.6, -4.2, 4.2; z0, zt = .3, 2.75; pend, vu = .32, .5; cimiento(M, X0, Y0, X1, Y1, z0, "bloque_casa"); bl = "pintura_blanca"
    V = [((-3.5, Y0, 1.05), NF, 1.5, 1.2, dict(que="tapada" if lona else "cortina", tela="tela_naranja", muro=muro)), ((3.4, Y0, 1.05), NF, 1.5, 1.2, dict(que="cerrada", tela="tela_naranja")), ((X0, -1.6, 1.05), NI, 1.1, 1.15, dict(que="papel")), ((X0, 2.0, 1.4), NI, .7, .6, dict(que="persiana")), ((X1, -1.8, 1.05), ND, 1.1, 1.15, dict(que="persiana")), ((X1, 2.2, 1.05), ND, 1.1, 1.15, dict(que="cortina", tela="tela_azul")), ((2.6, Y1, 1.05), NA, 1.1, 1.15, dict(que="cerrada", tela="tela_gris"))]
    abrir(M, [("y", -1, Y0, X0, z0, X1, zt, muro), ("y", 1, Y1, X0, z0, X1, zt, muro), ("x", -1, X0, Y0, z0, Y1, zt, muro), ("x", 1, X1, Y0, z0, Y1, zt, muro)], V, muro=muro)
    z, zc = techo(M, (0, 0), 11.2, 8.4, zt, pend, vu, T, 2, tim="revestimiento", canal=(1, 0), bajadas=((5.3, -1),), z0=z0, rem=((0, "chapa_blanca" if lona else "tejas", 1.2, .3, 2.4, 4.4), (1, "oxidado" if lona else "tejas", 6.4, .2, 1.8, 4.6), (0, "chapa_azul" if lona else "tejas_marrones", 9.0, 1.6, 1.4, 2.2)))
    if lona:   # lona azul clavada con listones, con una cubierta vieja encima
        n = _u((0, pend, 1)); G = lambda u, v, d: V3(u, v, z(u, v)) + n * d; k = 10 if M.q == 0 else 4; F = [(R.uniform(2, 6), R.uniform(0, 6)) for _ in range(3)]; S = [[G(-4.6 + 4.0 * i / k + .06 * math.sin(j * 1.7), 3.9 - 3.6 * j / k, .035 + .02 * math.sin(F[0][0] * i * .4 + j + F[0][1]) + .015 * math.sin(j * 1.3 + F[1][1])) for i in range(k + 1)] for j in range(k + 1)]; M.loft(S, "nylon_azul", cerrado=False, liso=60); [M.viga(G(x, 3.85, .06), G(x, .35, .06), .04, .022, "madera_vieja", n) for x in (-4.5, -2.6, -.7)]; neumatico(M, G(-1.6, 2.6, .12), .3, .18, n); M.bloque(G(-3.6, 1.0, .12), (.4, .2, .19), "bloque_casa")
        [M.calco("oxido_%d" % (i % 2), G(x, y, .02), (0, pend * s, 1), h, sep=.02) for i, (x, y, h, s) in enumerate(((2.4, 2.2, 1.4, 1), (4.6, 3.4, 1.0, 1)))]
    # entrada con alerito de chapa
    M.caja((-1.0, Y0 - 1.5, -.3), (1.2, Y0, z0 - .02), "hormigon", sin="zY", paso=(1.1, 1.1, None), bd=.7); M.caja((-.6, Y0 - 1.85, -.3), (.8, Y0 - 1.5, .13), "bloque_casa", sin="z", bd=.7); A = [(-1.25, Y0 - 1.6, 2.35), (1.45, Y0 - 1.6, 2.35), (1.45, Y0 - .02, 2.62), (-1.25, Y0 - .02, 2.62)]; faldon(M, *A, "chapa_azul", 3); M.cuad(*[(x, y, z_ - .02) for x, y, z_ in A], "chapa_azul", n=(0, 0, -1)); M.viga((-1.25, Y0 - 1.59, 2.31), (1.45, Y0 - 1.59, 2.31), .04, .07, bl, UP, bd=.8); [M.barra((x, Y0 - 1.42, z0 - .02), (x, Y0 - 1.42, 2.33), .025, "oxidado", 8) for x in (-.92, 1.12)]; M.barra((-.92, Y0 - 1.42, 1.15), (-.92, Y0, 1.15), .018, "oxidado", 6); puerta_casa(M, (.1, Y0, z0), NF, .92, 2.06, "madera_roja" if lona else "madera_verde", num=num, mosq=True, felpudo=True); farol(M, (-.72, Y0, 1.95), NF)
    aire_ventana(M, (3.4, Y0, 1.07), NF); M.barra((4.9, Y1 + .06, .4), (4.9, Y1 + .06, 6.0), .022, "galvanizado", 6); C.yagi(M, (4.9, Y1 + .06, 5.8), (-.7, .6, .05), 1.6); C.yagi(M, (4.9, Y1 + .06, 5.2), (-.7, .6, .05), .9)
    # sillon viejo afuera, garrafa, bloques
    with M.hasta(1):
        with M.en((-2.8, Y0 - .62, 0), rz=3): M.caja((-.95, -.4, .12), (.95, .42, .42), "gabardina", ch=.05); M.caja((-.95, .18, .12), (.95, .44, .85), "gabardina", ch=.07); [M.caja((s * .82 - .14, -.42, .1), (s * .82 + .14, .42, .62), "gabardina", ch=.06) for s in (-1, 1)]; [M.caja((x - .4, -.38, .42), (x + .4, .2, .54), "tela_azul" if x > 0 else "gabardina", ch=.05) for x in (-.36, .38)]
        maceta(M, (1.0, Y0 - 1.2, z0 - .02), .3, "mirto", "plastico_viejo_blanco", .8, 5)
        with M.en((X1 + .9, .4, 0), rz=90): M.torno([(0, -.72), (.2, -.68), (.33, -.55), (.36, -.42), (.36, .42), (.33, .55), (.2, .68), (0, .72)], "pintura_blanca", 22, arista=40, c=(0, 0, .62), eje=(1, 0, 0)); [M.caja((x - .04, -.25, 0), (x + .04, .25, .32), "oxidado") for x in (-.4, .4)]; M.cil((0, 0, .97), (0, 0, 1.1), .1, "pintura_gris", 14); M.calco("inflamable", (-.05, -.362, .62), NF, .2); M.calco("oxido_chorreado_1", (.3, -.358, .55), NF, .35); M.tubo([(0, -.1, 1.02), (.3, -.2, 1.0), (.5, -.1, .4), (.5, .5, .12)], .01, "cobre", 5)
        [M.bloque((X0 - .5 + (i % 2) * .02, 1.6 + (i % 3) * .42, .1 + (i // 3) * .195), (.2, .4, .19), "bloque_casa") for i in range(7)]
    # anexo de terciado
    ax0, ax1, ay = -5.4, -1.2, 6.9; M.caja((ax0 - .05, Y1, -.3), (ax1 + .05, ay + .05, .12), "hormigon", sin="zy"); M.plano("y", 1, ay, ax0, .12, ax1, 2.12, "osb", 1.1); M.poli3([(ax0, Y1, .12), (ax0, Y1, 2.62), (ax0, ay, 2.12), (ax0, ay, .12)], "osb", .3); M.poli3([(ax1, ay, .12), (ax1, ay, 2.12), (ax1, Y1, 2.62), (ax1, Y1, .12)], "osb", .3); B_ = [(ax1 + .2, ay + .3, 2.1), (ax0 - .2, ay + .3, 2.1), (ax0 - .2, Y1, 2.66), (ax1 + .2, Y1, 2.66)]; faldon(M, *B_, "chapa_blanca", 2); M.cuad(*[(x, y, q - .02) for x, y, q in B_], "chapa_blanca", n=(0, 0, -1)); puerta_casa(M, (ax1, 5.7, .12), ND, .85, 1.95, "pintura_vieja", felpudo=False); M.calco("oxido_chorreado_2", (-3.2, ay, 1.8), NA, .6); medidor(M, (X1, 3.6, 1.5), ND, 3.0)
    manchas_muro(M, [("humedad_0", (-4.9, Y0, .6), NF, .9), ("negro_chorreado_0", (-1.6, Y0, 2.0), NF, 1.2), ("humedad_1", (1.9, Y0, .6), NF, .9), ("negro_chorreado_1", (5.0, Y0, 1.9), NF, 1.2), ("humedad_0", (X0, .3, .7), NI, 1.0), ("negro_chorreado_0", (X0, 3.4, 1.9), NI, 1.3), ("humedad_1", (X1, .2, .7), ND, 1.0), ("negro_chorreado_1", (X1, -3.5, 1.9), ND, 1.2), ("negro_chorreado_0", (4.2, Y1, 1.9), NA, 1.3), ("humedad_0", (.6, Y1, .7), NA, 1.0), ("saltado_2", (2.0, Y0, 1.6), NF, .5)]); pastito(M, (X0, Y0 - .1, 0), (-1.0, Y0 - .1, 0), 18); pastito(M, (1.2, Y0 - .1, 0), (X1, Y0 - .1, 0), 18); pastito(M, (X1 + .1, Y0, 0), (X1 + .1, Y1, 0), 20); pastito(M, (X0 - .1, Y0, 0), (X0 - .1, Y1, 0), 20)
    for a, b in (((X0, Y0, 0), (X1, Y1, 2.85)), ((X0, -2.4, 2.85), (X1, 2.4, 3.6)), ((X0, -1, 3.6), (X1, 1, 4.0)), ((-1.0, Y0 - 1.5, -.3), (1.2, Y0, z0 - .02)), ((-.6, Y0 - 1.85, -.3), (.8, Y0 - 1.5, .13)), ((ax0, Y1, 0), (ax1, ay, 2.3)), ((-3.75, Y0 - 1.05, 0), (-1.85, Y0 - .2, .8)), ((X1 + .5, -.35, 0), (X1 + 1.3, 1.15, 1.0))): M.col(a, b)

# ================================================================= cerco de madera
def tabla(M, w, h, e=.018, m="cerca_gris", k=0, punta=.03, v0=0.0, bd=.35):
    """Tabla vertical parada en el origen (x centrado, y de 0 a e): cada tabla usa una sola tabla de la textura, sin juntas en el medio."""
    if not M.on: return
    a = w / 2; T_ = 1.8; u0, u1 = (k + .07) / 7 * T_, (k + .93) / 7 * T_; hb = h - punta if M.q == 0 else h; F = [((-a, 0), (a, 0), (a, hb), (-a, hb))] + ([((-a, hb), (a, hb), (a - punta, h), (-a + punta, h))] if M.q == 0 else []); P, N, U = [], [], []; uu = lambda x: u0 + (u1 - u0) * (x / w + .5)
    for q in F:
        P.append([(x, 0, z) for x, z in q]); N.append([(0, -1, 0)] * 4); U.append([(uu(x), v0 + z) for x, z in q]); P.append([(x, e, z) for x, z in q[::-1]]); N.append([(0, 1, 0)] * 4); U.append([(uu(x), v0 + z + .7) for x, z in q[::-1]])
    if M.q < 2:
        P.append([(a, 0, 0), (a, e, 0), (a, e, hb), (a, 0, hb)]); N.append([(1, 0, 0)] * 4); P.append([(-a, e, 0), (-a, 0, 0), (-a, 0, hb), (-a, e, hb)]); N.append([(-1, 0, 0)] * 4); U += [[(u0 + .03, v0), (u0 + .045, v0), (u0 + .045, v0 + hb), (u0 + .03, v0 + hb)]] * 2; t = punta if M.q == 0 else 0; P.append([(-a + t, 0, h), (a - t, 0, h), (a - t, e, h), (-a + t, e, h)]); N.append([(0, 0, 1)] * 4); U.append([(u0 + .02, v0), (u0 + .02, v0 + .1), (u0 + .035, v0 + .1), (u0 + .035, v0)])
    M._add(np.array(P, float), np.array(N, float), np.array(U, float), m, bd)
def panio(M, x0, x1, h=1.8, w=.14, paso=.15, faltan=(), rotas=(), nuevas=(), ms=("cerca_gris", "cerca"), torc=.7):
    """Tablas entre x0 y x1 con largueros atras (+Y)."""
    R = M.rnd; n = max(1, int(round((x1 - x0) / paso))); d = (x1 - x0) / n
    if M.q == 2: M.caja((x0, 0, .04), (x1, .03, h), ms[0], bd=.3); return
    for i in range(n):
        g, dh, ti, y, k, off = R.gauss(0, torc), R.uniform(-.018, .012), R.random(), R.uniform(0, .006), R.randrange(7), R.uniform(0, 1.8); m = ms[0] if ti > .22 else ms[1]
        if i in faltan: continue
        with M.en((x0 + (i + .5) * d, -y - .018, R.uniform(.02, .06)), ry=g if i not in rotas else 0):
            if i in rotas: tabla(M, w, h * R.uniform(.35, .6), m=m, k=k, punta=.0, v0=off); continue
            tabla(M, w, h + dh - .04, m="madera" if i in nuevas else m, k=k, v0=off)
        if M.q == 0 and i not in rotas: [M.cil((x0 + (i + .5) * d + s, -y - .0185, z), (x0 + (i + .5) * d + s, -y - .0205, z), .005, "oxidado", 5, tapas="1") for z in (.34, h - .22) for s in (-.035, .035)]
    for z, g in ((.3, 1), (h * .52, -1), (h - .26, 1)): c = M.rnd.uniform(-.015, .015); M.viga((x0, .02, z - c), (x1, .02, z + c), .04, .085, ms[0], UP, bd=.5)
def poste_cerco(M, x, h=1.95, m="cerca_gris", tapa=True):
    with M.en((x, .087, 0), rz=M.rnd.uniform(-3, 3), ry=M.rnd.uniform(-.8, .8)): M.caja((-.045, -.045, -.35), (.045, .045, h), m, sin="z", bd=.6); M.loft([[(-.055, -.055, h), (.055, -.055, h), (.055, .055, h), (-.055, .055, h)], [(-.01, -.01, h + .035), (.01, -.01, h + .035), (.01, .01, h + .035), (-.01, .01, h + .035)]], m, liso=0) if tapa and M.q == 0 else None
def cerco_tramo(M):
    """Tramo de 2,4 m (x de -1,2 a 1,2) y 1,8 m de alto; la cara linda mira a -Y y los largueros a +Y. Los postes van aparte."""
    panio(M, -1.2, 1.2, nuevas=(4,)); M.calco("humedad_0", (-.4, -.026, .3), NF, .4); M.calco("oxido_chorreado_0", (.55, -.026, 1.35), NF, .3); pastito(M, (-1.2, -.05, 0), (1.2, -.05, 0), 9, .17); pastito(M, (-1.2, .1, 0), (1.2, .1, 0), 7, .15); M.col((-1.2, -.05, 0), (1.2, .1, 1.8))
def cerco_tramo_b(M):
    """Tramo con una tabla de menos, otra partida y un remiendo de terciado."""
    panio(M, -1.2, 1.2, faltan=(11,), rotas=(5,), nuevas=(12,), torc=1.2)
    with M.en((-.62, -.03, .62), ry=4): M.caja((-.34, -.012, -.26), (.34, 0, .3), "contrachapado", bd=.6); [M.cil((x, -.012, z), (x, -.016, z), .008, "oxidado", 6) for x in (-.3, .3) for z in (-.2, .24)]
    pastito(M, (-1.2, -.05, 0), (1.2, -.05, 0), 12, .2); pastito(M, (-1.2, .1, 0), (1.2, .1, 0), 10, .18); M.col((-1.2, -.05, 0), (1.2, .1, 1.8))
def cerco_poste(M): poste_cerco(M, 0); M.col((-.05, .03, 0), (.05, .14, 1.95)); pastito(M, (-.08, .02, 0), (.08, .15, 0), 3, .15)
def cerco_puerta(M):
    """Modulo de 2,4 m con una puerta de 1,1 m entreabierta hacia -Y (hueco libre de x -0,55 a 0,55)."""
    panio(M, -1.2, -.6); panio(M, .6, 1.2); [poste_cerco(M, x, 2.0) for x in (-.6, .6)]; w = 1.1
    with M.en((-.55, .03, .05), rz=-52):
        for i in range(8):
            with M.en((w * (i + .5) / 8, -.02, .02), ry=M.rnd.gauss(0, .5)): tabla(M, .13, 1.66, m="cerca_gris" if i != 5 else "cerca", k=M.rnd.randrange(7), v0=M.rnd.uniform(0, 1.5))
        [M.viga((0, .018, z), (w, .018, z), .035, .085, "cerca_gris", UP, bd=.5) for z in (.28, 1.42)]; M.viga((.05, .018, .33), (w - .05, .018, 1.37), .034, .085, "cerca_gris", UP, bd=.5)
        [(M.caja((-.03, -.045, z - .02), (.34, -.038, z + .02), "oxidado"), M.cil((-.02, -.04, z - .05), (-.02, -.04, z + .05), .012, "oxidado", 8)) for z in (.28, 1.42)]; M.caja((w - .13, -.05, .98), (w + .02, -.038, 1.02), "oxidado"); M.toro((w - .1, -.06, 1.0), .03, .006, "oxidado", 12, 5, eje=(0, 1, 0)); M.calco("oxido_chorreado_1", (.2, -.041, 1.2), NF, .34)
    pastito(M, (-1.2, -.05, 0), (-.6, -.05, 0), 5, .18); pastito(M, (.6, -.05, 0), (1.2, -.05, 0), 5, .18); M.col((-1.2, -.05, 0), (-.55, .13, 1.9)); M.col((.55, -.05, 0), (1.2, .13, 1.9)); M.col((-.55, -.35, 0), (.0, .0, 1.7)); M.col((-.2, -.85, 0), (.17, -.3, 1.7))
def cerco_largo(M, ms=("cerca_gris", "cerca")):
    """12 m seguidos con sus postes, para los fondos de los vecinos."""
    panio(M, -6, 6, w=.17, paso=.18, faltan=(23,), rotas=(51,), nuevas=(12, 40), torc=.8, ms=ms); [poste_cerco(M, x, tapa=False) for x in np.arange(-6, 6.1, 2.4)]; pastito(M, (-6, -.06, 0), (6, -.06, 0), 26, .2); pastito(M, (-6, .12, 0), (6, .12, 0), 20, .2); M.col((-6, -.05, 0), (6, .1, 1.8))

# ================================================================= calle
AC = 3.65   # media calzada
def curvita(c, r, a0, a1, n): return [(c[0] + r * math.cos((a0 + (a1 - a0) * i / n) * RAD), c[1] + r * math.sin((a0 + (a1 - a0) * i / n) * RAD)) for i in range(n + 1)]
def altura_calle(y): return .055 + .06 * (1 - min(1, abs(y) / AC) ** 2)
def mancha_asfalto(M, c, w, h, m="asfalto_parche", rz=0, dz=.004, f=altura_calle):
    """Remiendo de contorno irregular que sigue el bombeo de la calzada."""
    R = M.rnd; n = 7 if M.q == 0 else 3; co, se = math.cos(rz * RAD), math.sin(rz * RAD); X = np.linspace(-w / 2, w / 2, n + 1); G = []
    for t in (-1, 1): G.append([(x + R.uniform(-.03, .03), t * h / 2 + R.uniform(-.05, .05)) for x in X])
    P = [[(c[0] + x * co - y * se, c[1] + x * se + y * co) for x, y in g] for g in G]; H = [[(P[0][i][0] * (1 - s) + P[1][i][0] * s, P[0][i][1] * (1 - s) + P[1][i][1] * s) for i in range(n + 1)] for s in (0, .5, 1)]
    for a, b in zip(H[:-1], H[1:]):
        for i in range(n): q = [a[i], a[i + 1], b[i + 1], b[i]]; M.cuad(*[(x, y, f(y) + dz) for x, y in q], m, n=(0, 0, 1), uv=q)
def grieta(M, p, q, m="hollin", w=.035, f=altura_calle, vaiven=.12):
    """Grieta tapada con brea: cinta fina que serpentea."""
    if M.q == 2: return
    R = M.rnd; p, q = V3(*p, 0), V3(*q, 0); L = np.linalg.norm(q - p); n = max(3, int(L / (.4 if M.q == 0 else 1.2))); d = (q - p) / L; k = np.cross(UP, d); s = 0; A = []
    for i in range(n + 1): s = s * .6 + R.uniform(-vaiven, vaiven) * (0 < i < n); A.append((p + (q - p) * i / n + k * s, w * R.uniform(.5, 1.3)))
    for (a, u), (b, v) in zip(A[:-1], A[1:]): M.cuad(*[(e[0], e[1], f(e[1]) + .0055) for e in (a - k * u / 2, a + k * u / 2, b + k * v / 2, b - k * v / 2)], m, n=(0, 0, 1))
def cordon(M, x0, x1, s, m="hormigon", corte=()):
    """Cordon con cuneta a lo largo de X (lado s). corte: tramos rebajados para las entradas de auto [(a, b)]."""
    y = lambda v: s * v; a = AC; Z = [(a - .02, .05), (a + .38, .045), (a + .40, .165), (a + .55, .17), (a + .55, -.25)]; B_ = [(a - .02, .05), (a + .38, .05), (a + .40, .075), (a + .55, .10), (a + .55, -.25)]; X = sorted({x0, x1, *[v for c in corte for v in (c[0] - .5, c[0], c[1], c[1] + .5) if x0 < v < x1], *(np.arange(x0, x1, 3.0) if M.q == 0 else ())})
    def S(x): t = max([0.0] + [min(1, max(0, (x - c0 + .5) / .5), max(0, (c1 + .5 - x) / .5)) if c0 - .5 < x < c1 + .5 else 0 for c0, c1 in corte]); return [(x, y(u), z * (1 - t) + zb * t) for (u, z), (_, zb) in zip(Z, B_)]
    L = [S(x) for x in X]; M.loft([l[::-1] if s > 0 else l for l in L], m, cerrado=False, liso=30, bd=.35)
    with M.hasta(0): [M.cuad((x - .006, y(a - .02), .0515), (x + .006, y(a - .02), .0515), (x + .006, y(a + .38), .0465), (x - .006, y(a + .38), .0465), "hollin", n=(0, 0, 1)) for x in np.arange(math.ceil(x0 / 3) * 3, x1, 3.0) if not any(c0 - .5 < x < c1 + .5 for c0, c1 in corte)]
def calzada(M, x0, x1, m="asfalto_calle"):
    Y = np.linspace(-AC, AC, 9 if M.q == 0 else 3); X = np.linspace(x0, x1, max(2, int((x1 - x0) / (2.4 if M.q == 0 else 12)) + 1)); [M.cuad((xa, ya, altura_calle(ya)), (xb, ya, altura_calle(ya)), (xb, yb, altura_calle(yb)), (xa, yb, altura_calle(yb)), m, n=(0, 0, 1), uv=[(xa, ya), (xb, ya), (xb, yb), (xa, yb)]) for xa, xb in zip(X[:-1], X[1:]) for ya, yb in zip(Y[:-1], Y[1:])]
    M.cuad((x0, -AC, -.25), (x0, AC, -.25), (x0, AC, .05), (x0, -AC, .05), m, n=(-1, 0, 0)); M.cuad((x1, -AC, -.25), (x1, AC, -.25), (x1, AC, .05), (x1, -AC, .05), m, n=(1, 0, 0))
def tapa_boca(M, x, y, r=.33):
    z = altura_calle(y) + .004; M.cil((x, y, z - .05), (x, y, z), r + .07, "hormigon_quemado", 24, tapas="1"); M.cil((x, y, z - .02), (x, y, z + .004), r, "hierro", 24, tapas="1"); [M.toro((x, y, z + .004), r * k, .006, "hierro", 24, 4) for k in (.3, .62, .92)] if M.q == 0 else None
def boca_tormenta(M, x, s):
    """Sumidero en el cordon."""
    y = s * (AC + .19); M.caja((x - .45, y - .19, .045), (x + .45, y + .19, .056), "hierro", sin="z"); [M.caja((x - .4 + i * .1, y - .16, .056), (x - .35 + i * .1, y + .16, .058), "hollin", sin="z") for i in range(9)] if M.q == 0 else None; M.caja((x - .5, s * (AC + .4), .055), (x + .5, s * (AC + .41), .15), "hollin")
def calle_tramo(M):
    """24 m de calle de barrio a lo largo de X (calzada 7,3 m, cordon a +-4,2): remiendos, brea, manchas y una tapa. z de la calzada 0,055 a 0,115."""
    calzada(M, -12, 12); [cordon(M, -12, 12, s) for s in (-1, 1)]; mancha_asfalto(M, (-7.5, -1.6), 4.2, 2.1); mancha_asfalto(M, (4.6, 1.9), 7.6, 1.0, "asfalto_parche", 1); mancha_asfalto(M, (9.4, -2.3), 1.6, 1.5, "hormigon_quemado"); mancha_asfalto(M, (-1.2, .6), 1.1, 5.6, "asfalto_parche", 2)
    for a, b in (((-12, .4), (-3.5, .1)), ((0, .2), (12, .5)), ((-9, -3.4), (-8, 3.3)), ((2.4, -3.5), (3.4, .1)), ((7.5, .3), (6.8, 3.4)), ((-4.4, .1), (-5.3, 3.4))): grieta(M, a, b)
    tapa_boca(M, 1.2, -1.5); boca_tormenta(M, -10.4, 1); mancha(M, (-3.0, -2.6, .085), "aceite", 1.2, sep=.006); mancha(M, (6.4, -2.7, .083), "aceite", .8, sep=.006); mancha(M, (3.0, 2.6, .085), "aceite", .9, sep=.006); [M.calco("polvo_gris", (x, s * 3.3, .075), (0, 0, 1), 1.1, 90, sep=.007) for x, s in ((-6, 1), (1, -1), (8, 1), (10, -1))]
    [pastito(M, (x, s * (AC + .36), .05), (x + 1.2, s * (AC + .37), .05), 3, .09, .02) for x, s in ((-8, 1), (3, 1), (6.5, -1), (-2.5, -1))]; [pastito(M, (-12, s * 4.24, .02), (12, s * 4.24, .02), 22, .14, .05) for s in (-1, 1)]
def calle_tramo_b(M):
    """Otros 24 m, con otra historia de baches."""
    calzada(M, -12, 12); [cordon(M, -12, 12, s) for s in (-1, 1)]; mancha_asfalto(M, (6.8, -1.9), 6.0, 2.4); mancha_asfalto(M, (-8.6, 2.2), 3.0, 1.8, "asfalto_parche", -2); mancha_asfalto(M, (-2.0, -.4), .9, 6.4, "asfalto_parche", -3); mancha_asfalto(M, (1.8, 2.5), 1.2, 1.1, "hormigon_quemado")
    for a, b in (((-12, .5), (-2.6, .2)), ((-1.5, .1), (12, .3)), ((-6.4, -3.5), (-7.4, .3)), ((3.2, .2), (4.3, 3.5)), ((9.8, .2), (10.6, 3.4))): grieta(M, a, b)
    mancha(M, (-5.0, 2.6, .083), "aceite", 1.1, sep=.006); mancha(M, (1.0, -2.8, .082), "aceite", .9, sep=.006); [M.calco("polvo_gris", (x, s * 3.3, .075), (0, 0, 1), 1.1, 90, sep=.007) for x, s in ((-9, -1), (-1, 1), (5, 1), (9, -1))]; [pastito(M, (-12, s * 4.24, .02), (12, s * 4.24, .02), 22, .14, .05) for s in (-1, 1)]; [pastito(M, (x, s * (AC + .36), .05), (x + 1.2, s * (AC + .37), .05), 3, .09, .02) for x, s in ((-4, 1), (9, 1), (2.5, -1))]
def esquina(M, sx, sy, r=5.0, D=10.0):
    """Esquina de cordon redondeado de un cruce, con la rampa para sillas de ruedas."""
    a = AC; c = (sx * (a + .4 + r), sy * (a + .4 + r)); k = 10 if M.q == 0 else 4; A = [math.pi * (i / k) / 2 for i in range(k + 1)]; p = lambda ro, t, z: (c[0] - sx * ro * math.cos(t), c[1] - sy * ro * math.sin(t), z); Rz = [(r + .42, .05), (r + .02, .045), (r, .165), (r - .15, .17), (r - .15, -.2)]; L = [[(sx * D, sy * (a + .4 + r - ro), z) for ro, z in Rz]] + [[p(ro, t, z) for ro, z in Rz] for t in A[::-1]] + [[(sx * (a + .4 + r - ro), sy * D, z) for ro, z in Rz]]
    M.loft(L if sx * sy < 0 else [l[::-1] for l in L], "hormigon", cerrado=False, liso=30, bd=.35); return c
def calle_cruce(M):
    """Cruce de 20 x 20 m para calles iguales a calle_tramo, con esquinas redondeadas, lineas de pare gastadas y tapa."""
    D = 10.0; h = lambda x, y: .055 + .06 * max(0, 1 - min(abs(x), abs(y)) ** 2 / AC ** 2) if max(abs(x), abs(y)) <= D else .05; c = AC + .4 + 5; n = 8 if M.q == 0 else 3; r = 5.4; m = "asfalto_calle"
    def q(P): M.cuad(*[(x, y, h(x, y)) for x, y in P], m, n=(0, 0, 1), uv=P)
    E_ = np.linspace(-AC, AC, 7 if M.q == 0 else 3); G = np.unique(np.concatenate([E_, np.linspace(AC, D, 4 if M.q == 0 else 2), -np.linspace(AC, D, 4 if M.q == 0 else 2)]))
    for x0, x1 in zip(G[:-1], G[1:]):
        for y0, y1 in zip(G[:-1], G[1:]):
            if min(abs(x0 + x1), abs(y0 + y1)) / 2 < AC: q([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    for sx in (-1, 1):
        for sy in (-1, 1):
            esquina(M, sx, sy); cc = (sx * c, sy * c); T_ = [math.pi / 2 * i / n for i in range(n + 1)]; A = [(cc[0] - sx * r * math.cos(t), cc[1] - sy * r * math.sin(t)) for t in T_]; o = (sx * AC, sy * AC); P = [o, (sx * AC, sy * c)] + A + [(sx * c, sy * AC)]; z = .0555; Q_ = [(x, y, z) for x, y in P]
            for a, b in zip(Q_[1:-1], Q_[2:]): M.tri(Q_[0], a, b, m, n=(0, 0, 1))
            [M.cuad((sx * min(D, u0), sy * AC, .055), (sx * min(D, u1), sy * AC, .055), (sx * min(D, u1), sy * (AC + .02), .055), (sx * min(D, u0), sy * (AC + .02), .055), m, n=(0, 0, 1)) for u0, u1 in ((c, D),)]
    for s in (-1, 1): [linea(M, (s * 8.6, s * -.3 - s * 1.55 + k * 1.1, 0), (s * 8.6, s * -.3 - s * 1.55 + k * 1.1 + .9, 0), .5, "linea_blanca", altura_calle(1.8) + .006, .5) for k in (-1, 0)]
    f = lambda y: .105; mancha_asfalto(M, (1.6, -2.0), 3.6, 2.0, "asfalto_parche", 12, .012, f); grieta(M, (-9.8, .2), (-3.5, .5)); grieta(M, (3.6, -.4), (9.8, .1)); tapa_boca(M, -1.4, 1.2); mancha(M, (6.8, 1.7, .1), "aceite", 1.0, sep=.012)
def calle_fondo(M):
    """Fondo de saco: circulo de 12 m de radio al final de una calle que llega por -X (se empalma en x = -14)."""
    R_ = 11.0; n = 40 if M.q == 0 else 16; a0 = math.asin((AC + .4) / R_) ; an = [math.pi - a0 - (TAU - 2 * a0) * i / n for i in range(n + 1)][::-1]; an = [-(math.pi - a0) + (TAU - 2 * a0) * i / n for i in range(n + 1)]; m = "asfalto_calle"; P = [(R_ * math.cos(t), R_ * math.sin(t)) for t in an]; z = lambda r: .055 + .08 * (1 - (r / R_) ** 2); rr = [0, .5, 1.0] if M.q == 0 else [0, 1]
    for (x0, y0), (x1, y1) in zip(P[:-1], P[1:]):
        for r0, r1 in zip(rr[:-1], rr[1:]): q = [(x0 * r0, y0 * r0), (x0 * r1, y0 * r1), (x1 * r1, y1 * r1), (x1 * r0, y1 * r0)]; M.cuad(*[(x, y, z(R_ * r)) for (x, y), r in zip(q, (r0, r1, r1, r0))], m, n=(0, 0, 1), uv=q) if r0 else M.tri((0, 0, z(0)), (*q[1], z(R_ * r1)), (*q[2], z(R_ * r1)), m, n=(0, 0, 1))
    x_ = P[0][0]; M.tri((0, 0, z(0)), (x_, P[-1][1], .055), (x_, P[0][1], .055), m, n=(0, 0, 1)); Y = np.linspace(-AC, AC, 5); [M.cuad((-14, ya, altura_calle(ya)), (x_ + .3, ya, altura_calle(ya)), (x_ + .3, yb, altura_calle(yb)), (-14, yb, altura_calle(yb)), m, n=(0, 0, 1), uv=[(-14, ya), (x_, ya), (x_, yb), (-14, yb)]) for ya, yb in zip(Y[:-1], Y[1:])]
    S = lambda t: [((R_ + d) * math.cos(t), (R_ + d) * math.sin(t), q) for d, q in ((-.02, .052), (0, .165), (.15, .17), (.15, -.2))]; M.loft([S(t)[::-1] for t in an], "hormigon", cerrado=False, liso=30, bd=.35)
    for s in (-1, 1): L = [(x, s * (AC + u), q) for u, q in ((-.02, .05), (.38, .045), (.40, .165), (.55, .17), (.55, -.2)) for x in ()]; H_ = [[(x, s * (AC + u), q) for u, q in ((-.02, .05), (.38, .045), (.40, .165), (.55, .17), (.55, -.2))] for x in (-14, x_ + .12)]; M.loft([l[::-1] if s > 0 else l for l in H_], "hormigon", cerrado=False, liso=30, bd=.35)
    f = lambda y: .125; mancha_asfalto(M, (3, 2), 5, 2.4, "asfalto_parche", 20, .008, lambda y: .118); mancha(M, (-3, -5, .10), "aceite", 1.3, sep=.02); tapa_boca(M, -12.2, .9)
def vereda(M):
    """13 m de vereda de 1,5 m de ancho: losas con una rajada, otra levantada por una raiz y yuyos en las juntas."""
    n = 8; w = 13 / n
    for i in range(n):
        x0 = -6.5 + i * w; lev = {2: (.0, .045), 5: (.03, .0)}.get(i, (M.rnd.uniform(0, .008), M.rnd.uniform(0, .008))); z = .10; g = .008; a, b, c, d = (x0 + g, -.75, z + lev[0]), (x0 + w - g, -.75, z + lev[1]), (x0 + w - g, .75, z + lev[1] * .6), (x0 + g, .75, z + lev[0] * .7); m = "hormigon" if i != 6 else "hormigon_arido"
        with M.uv(1, (M.rnd.random() * 4, M.rnd.random() * 4)): M.parche(a, b, c, d, m, 1.0, bd=.25)
        [M.cuad(p, q, (q[0], q[1], -.15), (p[0], p[1], -.15), m, n=nn, bd=.3) for p, q, nn in ((a, b, NF), (c, d, NA), (b, c, ND), (d, a, NI))] if M.q < 2 else [M.cuad(p, q, (q[0], q[1], -.15), (p[0], p[1], -.15), m, n=nn) for p, q, nn in ((a, b, NF), (c, d, NA))]
    z_ = lambda y: .128; grieta(M, (-3.2, -.75), (-2.3, .75), w=.018, f=lambda y: .112, vaiven=.1); grieta(M, (1.7, .7), (2.6, -.2), w=.018, f=lambda y: .112, vaiven=.1); [pastito(M, (-6.5 + i * w, -.75, .06), (-6.5 + i * w, .75, .06), 3, .1, .01) for i in (1, 3, 6)]; pastito(M, (-6.5, -.8, 0), (6.5, -.8, 0), 14, .15, .05); pastito(M, (-6.5, .8, 0), (6.5, .8, 0), 14, .15, .05); M.calco("humedad_0", (-1.0, .1, .11), (0, 0, 1), 1.0, sep=.006); M.calco("aceite_1", (4.0, 0, .11), (0, 0, 1), .5, sep=.006); M.calco("salpicadura_azul", (.5, -.3, .11), (0, 0, 1), .3, sep=.007)
def vereda_esquina(M):
    """Cuarto de vuelta de vereda (radio medio 2,55 m, centro en el origen, de +X a +Y) para unir dos veredas en una esquina."""
    n = 4; k = 3 if M.q == 0 else 1; p = lambda r, t, z: (r * math.cos(t), r * math.sin(t), z)
    for i in range(n):
        a, b = [math.pi / 2 * (i + v) / n for v in (.012, .988)]; e = [M.rnd.uniform(0, .012) for _ in range(2)]
        for j in range(k): t0, t1 = a + (b - a) * j / k, a + (b - a) * (j + 1) / k; q = [p(1.8, t0, .1 + e[0]), p(3.3, t0, .1 + e[1]), p(3.3, t1, .1 + e[1]), p(1.8, t1, .1 + e[0])]; M.cuad(*q, "hormigon", n=(0, 0, 1), uv=[(x + i * 1.3, y) for x, y, _ in q], bd=.25); [M.cuad(u, v, (v[0], v[1], -.15), (u[0], u[1], -.15), "hormigon", n=(s_ * math.cos(t0), s_ * math.sin(t0), 0), bd=.3) for u, v, s_ in ((q[0], q[3], -1), (q[1], q[2], 1))]
    [pastito(M, p(r, .1 + i * .35, 0), p(r, .4 + i * .35, 0), 3, .14, .05) for r in (1.76, 3.36) for i in range(4)]
def entrada_auto(M):
    """Entrada de auto de 5,2 m de ancho y 11 m de largo (de y = -11, en el cordon, a y = 0, en el garaje)."""
    n = 3; w = 2.6; h = 11 / 4
    for i in range(2):
        for j in range(4): x0, y0 = -2.6 + i * w, -11 + j * h; g = .009; z0, z1 = [.132 if k == 0 else .095 + .012 * k for k in (j, j + 1)]; R_ = M.rnd.uniform; m = "hormigon" if (i, j) != (1, 2) else "hormigon_arido"; e = [R_(0, .008) for _ in range(4)]; P = [(x0 + g, y0 + g, z0 + e[0]), (x0 + w - g, y0 + g, z0 + e[1]), (x0 + w - g, y0 + h - g, z1 + e[2]), (x0 + g, y0 + h - g, z1 + e[3])]; M.parche(*P, m, 1.4, bd=.2, uv0=(R_(0, 4), R_(0, 4))); [M.cuad(p, q, (q[0], q[1], -.15), (p[0], p[1], -.15), m, n=nn) for p, q, nn in ((P[0], P[1], NF), (P[1], P[2], ND), (P[2], P[3], NA), (P[3], P[0], NI))]
    for i, m in ((0, "hormigon"), (1, "asfalto_parche")):   # rampa que salva el cordon hasta la cuneta (la pieza se apoya con z = 0,05)
        a, b = -2.7 + i * 2.7 + .01, i * 2.7 - .01; P = [(-11.72 - .05 * i, .004), (-11.2, .136), (-10.98, .137)]; [M.cuad((a, y0, z0), (b, y0, z0), (b, y1, z1), (a, y1, z1), m, n=(0, -.3, 1), bd=.4) for (y0, z0), (y1, z1) in zip(P[:-1], P[1:])]; [M.poli3([(x, P[0][0], P[0][1]), (x, P[2][0], P[0][1]), (x, P[2][0], P[2][1]), (x, P[1][0], P[1][1])][::s_], m, .3) for x, s_ in ((a, -1), (b, 1))]
    f = lambda y: .102 + (y + 11) / h * .012 + .009; grieta(M, (-2.5, -7.4), (-.1, -6.6), w=.02, f=f); grieta(M, (.3, -4.2), (2.5, -3.1), w=.02, f=f); mancha(M, (1.2, -4.8, f(-4.8)), "aceite", 1.0, sep=.003); mancha(M, (-1.2, -4.4, f(-4.4)), "aceite", .8, sep=.003); mancha(M, (1.1, -8.0, f(-8)), "aceite", .5, sep=.003); M.calco("oxido_0", (-1.6, -1.2, f(-1.2)), (0, 0, 1), .6, sep=.004); [pastito(M, (s * 2.66, -10.8, 0), (s * 2.66, 0, 0), 20, .15, .05) for s in (-1, 1)]; pastito(M, (0, -10, .07), (0, -.5, .1), 7, .09, .012)
# ================================================================= cosas del patio
def galpon_chapa(M):
    """Galponcito de chapa de 3 x 2,4 m con la corrediza entreabierta, base de bloques y herramientas apoyadas afuera."""
    g = "galvanizado"; a, b, h = 1.5, 1.2, 1.95; pv = "pintura_musgo"; M.caja((-a - .1, -b - .1, -.2), (a + .1, b + .1, .06), "hormigon", sin="z", bd=.6)
    M.plano("x", -1, -a, -b, .06, b, h, "chapa_blanca", .8); M.plano("x", 1, a, -b, .06, b, h, "chapa_blanca", .8); M.plano("y", 1, b, -a, .06, a, h, "chapa_blanca", .8); M.plano("y", -1, -b, -a, .06, a, h, "chapa_blanca", .8, [(-.65, .06, .65, 1.85)]); [M.plano(k, -s, s * c - s * .02, u0, .06, u1, h, "chapa_gris", .8, H) for k, s, c, u0, u1, H in (("x", -1, a, -b, b, ()), ("x", 1, a, -b, b, ()), ("y", 1, b, -a, a, ()), ("y", -1, b, -a, a, [(-.65, .06, .65, 1.85)]))]; M.plano("z", 1, .065, -a, -b, a, b, "madera_vieja", 1)
    zc = 2.42; [faldon(M, *([(-a - .08, -b - .1, h - .02), (a + .08, -b - .1, h - .02), (a + .08, 0, zc), (-a - .08, 0, zc)] if s < 0 else [(a + .08, b + .1, h - .02), (-a - .08, b + .1, h - .02), (-a - .08, 0, zc), (a + .08, 0, zc)]), "chapa_gris", 1.2) for s in (-1, 1)]; [M.cuad((-a - .08, s * (b + .1), h - .04), (a + .08, s * (b + .1), h - .04), (a + .08, 0, zc - .02), (-a - .08, 0, zc - .02), "chapa_gris", n=(0, 0, -1)) for s in (-1, 1)]; remiendo(M, (a + .08, b + .1, h - .02), (-a - .08, b + .1, h - .02), (-a - .08, 0, zc), (a + .08, 0, zc), "oxidado", .5, .05, .8, 1.2)
    for s in (-1, 1): M.poli3([(s * a, -b, h), (s * a, b, h), (s * a, 0, zc - .03)][::s], "chapa_blanca", .3); M.poli3([(s * (a - .02), -b, h), (s * (a - .02), b, h), (s * (a - .02), 0, zc - .03)][::-s], "chapa_gris"); [M.caja((s * a - .03, t * b - .03, .06), (s * a + .03, t * b + .03, h), pv, bd=.8) for t in (-1, 1)]; [M.viga((s * (a + .08), t * (b + .1), h - .03), (s * (a + .08), 0, zc - .01), .02, .09, pv, UP, bd=.8) for t in (-1, 1)]
    M.viga((-a - .08, -b - .11, h - .03), (a + .08, -b - .11, h - .03), .02, .1, pv, UP, bd=.8); M.viga((-a - .08, b + .11, h - .03), (a + .08, b + .11, h - .03), .02, .1, pv, UP, bd=.8); cumbrera(M, (-a - .08, 0, zc), (a + .08, 0, zc), g, .3)
    for x0, c in ((-1.18, 0), (.08, .6)):
        M.caja((x0, -b - .045, .08), (x0 + .68, -b - .02, 1.86), "chapa_blanca" if c == 0 else "chapa_gris", bd=.5); [M.caja((x0, -b - .055, z), (x0 + .68, -b - .045, z + .05), pv, bd=.8) for z in (.08, .95, 1.81)]; [M.caja((x0 + u, -b - .055, .08), (x0 + u + .04, -b - .045, 1.86), pv, bd=.8) for u in (0, .64)]; M.caja((x0 + (.56 if c == 0 else .08), -b - .075, 1.0), (x0 + (.6 if c == 0 else .12), -b - .055, 1.16), "acero")
    M.caja((-1.35, -b - .06, 1.86), (1.35, -b - .0, 1.93), g, bd=.6); M.calco("oxido_chorreado_0", (-.9, -b - .056, 1.5), NF, .6); M.calco("rasponazo_0", (.4, -b - .056, .5), NF, .3); [M.calco("oxido_%d" % (i % 2), p, n, .7, sep=.004) for i, (p, n) in enumerate((((-a, -.5, .4), NI), ((-a, .7, .35), NI), ((a, .2, .4), ND), ((a, -.8, .35), ND), ((-.6, b, .4), NA), ((.8, b, .35), NA)))]; M.calco("oxido_chorreado_2", (a, .6, 1.5), ND, .7); M.calco("peg_planeta", (.42, -b - .0565, 1.5), NF, .16, 8)
    with M.hasta(1):   # lo que se ve por la rendija y lo apoyado afuera
        M.caja((-1.4, .7, .07), (1.4, 1.15, .75), "madera_vieja", bd=.6); carton(M, (-.1, .9, .75), (.4, .32, .3), 8); C.garrafa(M, (.35, .4, .07), "pintura_blanca", .6, .15, False); [M.cil((-.5 + i * .2, .95, .75), (-.5 + i * .2, .95, .95), .08, "aluminio", 12) for i in (0, 4)]
        for x, m, k in ((1.62, "madera", 0), (1.64, "madera_vieja", 1)): y = -.7 + k * .3; M.barra((x + .16, y, .0), (x - .08, y + .03, 1.55), .014, m, 7); (M.caja((x + .15, y - .2, .0), (x + .19, y + .2, .03), "pintura_verde", ch=.004), [M.barra((x + .17, y - .18 + i * .045, .01), (x + .25, y - .18 + i * .045, -.03), .003, "oxidado", 4) for i in range(9)]) if k == 0 else M.loft([[(x + .15, y - .1, .3), (x + .15, y + .16, .3)], [(x + .19, y - .11, .14), (x + .19, y + .17, .14)], [(x + .23, y - .02, .0), (x + .23, y + .08, .0)]], "oxidado", cerrado=False, liso=60)
        [M.bloque((-a - .28, -.4 + (i % 2) * .42, .1 + (i // 2) * .195), (.2, .4, .19), "bloque_casa") for i in range(3)]; neumatico(M, (-a - .16, .75, .33), .32, .19, _u((1, 0, .25)))
    pastito(M, (-a - .16, -b, 0), (-a - .16, b, 0), 12, .2); pastito(M, (a + .16, -b, 0), (a + .16, b, 0), 12, .2); pastito(M, (-a, b + .16, 0), (a, b + .16, 0), 12, .22); M.col((-a, -b, 0), (a, b, 2.1)); M.col((-a - .1, -b - .1, -.2), (a + .1, b + .1, .06))
def parrilla(M):
    """Parrilla de medio tambor de 200 litros con chimenea, estante y brasas viejas; tapa apenas levantada."""
    o, n = "oxidado", "pintura_negra"; R_, L, z = .29, .44, .82; k = 18; A = [math.pi + math.pi * i / k for i in range(k + 1)]
    M.loft([[(x, R_ * math.cos(t), z + R_ * math.sin(t)) for t in A] for x in (-L, L)], n, cerrado=False, liso=50, bd=.7); M.loft([[(x, .975 * R_ * math.cos(t), z + .975 * R_ * math.sin(t)) for t in A[::-1]] for x in (-L, L)], o, cerrado=False, liso=50); [M.poli3([(s * L, R_ * math.cos(t), z + R_ * math.sin(t)) for t in A][::s], n, .5) for s in (-1, 1)]; [M.poli3([(s * (L - .006), .975 * R_ * math.cos(t), z + .975 * R_ * math.sin(t)) for t in A][::-s], o) for s in (-1, 1)]
    with M.en((0, R_, z), rx=-34):
        T_ = [math.pi * i / k for i in range(k + 1)]; M.loft([[(x, -R_ + R_ * math.cos(t), R_ * .82 * math.sin(t)) for t in T_] for x in (-L, L)], n, cerrado=False, liso=50, bd=.7); M.loft([[(x, -R_ + .975 * R_ * math.cos(t), .975 * R_ * .82 * math.sin(t)) for t in T_[::-1]] for x in (-L, L)], o, cerrado=False, liso=50); [M.poli3([(s * L, -R_ + R_ * math.cos(t), R_ * .82 * math.sin(t)) for t in T_][::s], n, .5) for s in (-1, 1)]; [M.poli3([(s * (L - .006), -R_ + .975 * R_ * math.cos(t), .975 * R_ * .82 * math.sin(t)) for t in T_][::-s], o) for s in (-1, 1)]
        M.tubo([(-.16, -2 * R_ + .02, .06), (-.16, -2 * R_ - .05, .08), (.16, -2 * R_ - .05, .08), (.16, -2 * R_ + .02, .06)], .013, "madera", 8, codo=.02); M.cil((.2, -R_, R_ * .8), (.2, -R_, R_ * .8 + .24), .04, o, 12); M.torno([(.055, 0), (.0, .03)], o, 12, c=(.2, -R_, R_ * .8 + .25)); M.cil((-.1, -R_ * 1.4, R_ * .75), (-.1, -R_ * 1.43, R_ * .82), .035, "acero", 14); M.calco("hollin_0", (.12, -R_ * .9, R_ * .83), (0, 0, 1), .4, sep=.01); M.calco("oxido_1", (-.25, -R_ * 1.55, R_ * .68), (0, -.7, 1), .25, sep=.012)
    M.cuad((-L + .01, -R_ * .94, z - .03), (L - .01, -R_ * .94, z - .03), (L - .01, R_ * .94, z - .03), (-L + .01, R_ * .94, z - .03), "hollin", n=(0, 0, 1)); [M.barra((-L + .01, y, z - .008), (L - .01, y, z - .008), .003, "acero", 4) for y in np.linspace(-.26, .26, 17)] if M.q == 0 else None; [M.barra((x, -.27, z - .013), (x, .27, z - .013), .004, "acero", 4) for x in (-.3, 0, .3)]
    for sx in (-1, 1):
        for sy in (-1, 1): M.viga((sx * .3, sy * .2, z - .2), (sx * .36, sy * .26, 0), .032, .032, o, (0, 1, 0), bd=.6)
        M.viga((sx * .345, -.245, .24), (sx * .345, .245, .24), .03, .03, o)
    [M.caja((-.36, y - .045, .255), (.36, y + .045, .272), "madera_vieja") for y in (-.17, -.06, .05, .16)]; M.caja((L, -.26, z - .06), (L + .34, .22, z - .035), "madera_vieja", bd=.6); [M.viga((L, y, z - .3), (L + .3, y, z - .065), .02, .02, o) for y in (-.2, .16)]
    M.caja((-.2, -.12, .272), (.18, .12, .46), "carton", ch=.01); [M.barra((L + .08 + d, -.24, z - .028), (L + .14 + d * 1.4, .18, z - .026), .006, "acero", 5) for d in (0, .035)]; M.cil((L + .25, .05, z - .035), (L + .25, .05, z + .13), .03, "plastico_viejo_rojo", 12, r1=.022); M.cil((L + .25, -.12, z - .035), (L + .25, -.12, z + .08), .033, "aluminio", 14); trapo(M, (L + .2, -.262, z - .03), (.3, .32), .02, 0, "tela_gris", True); M.calco("aceite_2", (.0, -.5, .003), (0, 0, 1), .5, sep=.004); [M.esfera((x, y, .012), .016, "hollin", 6) for x, y in ((-.4, -.3), (.2, -.42), (-.1, .4))]; M.col((-.5, -.36, 0), (.8, .36, 1.2))
def mesa_picnic(M):
    """Mesa de picnic de 1,8 m con bancos: tablas lavadas por el sol, un cuaderno con el dibujo de un cohete, latas y un plato."""
    m = "cerca_gris"; L = .92
    for i in range(5): g = M.rnd.uniform(-.004, .004); M.caja((-L + M.rnd.uniform(0, .012), -.36 + i * .146, .735 + g), (L - M.rnd.uniform(0, .012), -.36 + i * .146 + .136, .773 + g), "madera_vieja" if i != 3 else "madera", ch=.004, bd=.6)
    for s in (-1, 1):
        for i in range(2): y = s * (.62 + i * .145); M.caja((-L, y - .066, .425), (L, y + .066, .463), "madera_vieja", ch=.004, bd=.6)
    for x in (-.62, .62):
        for s in (-1, 1): M.viga((x, s * .24, .735), (x, s * .72, 0), .04, .1, m, (1, 0, 0), bd=.6)
        M.viga((x + .04, -.78, .38), (x + .04, .78, .38), .038, .1, m, UP, bd=.6); M.viga((x + .04, -.33, .69), (x + .04, .33, .69), .038, .085, m, UP, bd=.6); [M.cil((x - .025, s * y, z), (x + .066, s * y, z), .008, "oxidado", 6) for s in (-1, 1) for y, z in ((.27, .69), (.47, .38))]; M.viga((x + .03, 0, .37), (x * .25, 0, .72), .036, .08, m, (0, 1, 0), bd=.6)
    z = .775
    with M.hasta(1):
        with M.en((-.35, -.12, z), rz=12): M.caja((-.16, -.12, 0), (.16, .12, .008), "papel"); M.caja((-.162, -.122, 0), (.0, .122, .006), "plastico_azul"); M.calco("pizarra", (.08, 0, .0085), (0, 0, 1), .2, ancho=.14); M.cil((-.06, -.09, .012), (.07, -.04, .012), .004, "plastico_amarillo", 6)
        [M.cil((x, y, z), (x, y, z + .118), .032, c, 16) for x, y, c in ((.2, .15, "aluminio"), (.3, .02, "plastico_rojo"))]; M.cil((.62, -.2, z + .032), (.72, -.12, z + .032), .032, "aluminio", 14); M.torno([(0, 0), (.09, .002), (.125, .018), (.12, .02), (.09, .008), (0, .006)], "papel", 24, c=(.02, .1, z)); M.torno([(0, 0), (.06, 0), (.1, .06), (.096, .06), (.058, .006), (0, .006)], "plastico_amarillo", 20, c=(-.72, .1, z)); M.cil((.52, .2, z), (.52, .2, z + .22), .045, "pet", 16); M.torno([(.045, .22), (.014, .28), (.014, .3), (0, .3)], "pet", 16, c=(.52, .2, z)); M.cil((.52, .2, z + .3), (.52, .2, z + .32), .016, "plastico_azul", 10); rollo(M, (-.1, .24, z)); rollo(M, (.8, .18, z), m="cinta_aislante", R=.04, r=.03, h=.02)
    M.calco("marcador_0", (-.6, -.22, .776), (0, 0, 1), .1); M.calco("salpicadura_roja", (.4, -.18, .777), (0, 0, 1), .14); M.calco("humedad_0", (.1, .3, .777), (0, 0, 1), .3); M.calco("peg_cohete", (.75, .02, .778), (0, 0, 1), .12, 25)
    M.col((-L, -.36, 0), (L, .36, .775)); M.col((-L, -.84, 0), (L, -.55, .465)); M.col((-L, .55, 0), (L, .84, .465))
def silla_plegable(M, a="plastico_viejo_verde", b="plastico_viejo_blanco"):
    """Reposera plegable de cano de aluminio con cintas trenzadas, una cortada."""
    r = .012; al = "aluminio"; w = .27
    for s in (-1, 1):
        x = s * w; M.tubo([(x, -.26, .0), (x, .0, .39), (x, .02, .41)], r, al, 7); M.tubo([(x, .3, .0), (x, .02, .4), (x, -.24, .41)], r, al, 7, codo=.04); M.tubo([(x, -.24, .41), (x, .2, .37), (x, .42, .86), (x, .44, .9)], r, al, 7, codo=.06); M.tubo([(x + s * .025, -.24, .02), (x + s * .025, -.22, .6), (x + s * .025, .25, .62)], r, al, 7, codo=.04); M.caja((x + s * .025 - .022, -.2, .612), (x + s * .025 + .022, .16, .634), "plastico_viejo_blanco", ch=.006)
    [M.barra((-w, y, z), (w, y, z), r, al, 7) for y, z in ((-.26, .008), (.3, .008), (-.24, .41), (.44, .9), (.2, .37))]
    S = lambda t: V3(0, -.235 + .43 * t, .422 - .04 * t - .028 * math.sin(math.pi * t)); T_ = lambda t: V3(0, .215 + .215 * t, .40 + .49 * t) + V3(0, .025, -.012) * math.sin(math.pi * t)
    for F, n, no in ((S, 6, (0, 0, 1)), (T_, 7, (0, -1, .45))):   # cintas: trama y urdimbre
        N_ = _u(no); k = 6 if M.q == 0 else 2
        for i in range(n): t0, t1 = (i + .08) / n, (i + .92) / n; off = .002 * (1 if i % 2 else -1); p, q = F(t0) + N_ * off, F(t1) + N_ * off; M.cuad(p - (w, 0, 0), p + (w, 0, 0), q + (w, 0, 0), q - (w, 0, 0), b if i % 2 else a, n=N_, doble=True, bd=0)
        with M.hasta(1):
            for i in range(8):
                x = -w * .87 + i * w * 1.74 / 7
                for j in range(k): p, q = F(j / k) + N_ * .0035 * (1 if (i + j) % 2 else -1), F((j + 1) / k) + N_ * .0035 * (1 if (i + j) % 2 == 0 else -1); M.cuad(p + (x - .025, 0, 0), p + (x + .025, 0, 0), q + (x + .025, 0, 0), q + (x - .025, 0, 0), a if i % 2 else b, n=N_, doble=True, bd=0)
    with M.hasta(1): M.tubo([(.18, .2, .40), (.2, .24, .3), (.17, .25, .22)], .009, a, 4)
    M.col((-.3, -.27, 0), (.3, .32, .42))
def ropa(M, x, ancho, alto, m, tipo="toalla", z=0.0, y=0.0):
    """Ropa colgada de una soga en (x, y, z): 'toalla', 'remera', 'pantalon' o 'sabana'; con caida y pliegues."""
    R = M.rnd; k = (10, 5, 3)[M.q]; f = [(R.uniform(3, 9), R.uniform(0, 6)) for _ in range(3)]; sop = R.uniform(-.10, .10); g = lambda u, v: y + v * sop + (.012 + .035 * v) * math.sin(f[0][0] * u + f[0][1]) + .02 * v * math.sin(f[1][0] * 1.7 * u + 4 * v + f[1][1])
    def pano(P, uv=1): V_ = [[(x + a, g(a / .4, min(1, -b / alto)), z + b + .0) for a, b in fila] for fila in P]; M.loft(V_, m, cerrado=False, liso=80, bd=0); M.loft([[(px, py + .0015, pz) for px, py, pz in fi[::-1]] for fi in V_], m, cerrado=False, liso=80, bd=0)
    fila = lambda x0, x1, zz, n=k, cm=0.0: [(x0 + (x1 - x0) * i / n, zz - cm * math.sin(math.pi * i / n)) for i in range(n + 1)]; a = ancho / 2
    if tipo in ("toalla", "sabana"): pano([fila(-a, a, -alto * j / k, k, .012 if j == 0 else .012 + .01 * math.sin(j)) for j in range(k + 1)])
    elif tipo == "remera":
        pano([fila(-a * .72, a * .72, -alto * (1 - j / k), k, .0) for j in range(k + 1)][::-1])
        for s in (-1, 1): pano([[(s * a * .70, -alto * .0), (s * a * .72, -alto * .30)], [(s * a * 1.0, -alto * .10), (s * a * .88, -alto * .36)], [(s * a * 1.28, -alto * .24), (s * a * 1.08, -alto * .46)]])
    else:
        pano([fila(-a, a, -alto * .34 * j / 3, k, .004) for j in range(4)]); [pano([[(s * a * (1.0 - .02 * j), -alto * (.34 + .66 * j / 5)), (s * a * .52, -alto * (.34 + .66 * j / 5)), (s * a * (.03 + .08 * j / 5), -alto * (.34 + .66 * j / 5))] for j in range(6)]) for s in (-1, 1)]
    with M.hasta(0): [M.caja((x + s * a * (.62 if tipo == "remera" else .9) - .006, y - .008, z - .035), (x + s * a * (.62 if tipo == "remera" else .9) + .006, y + .01, z + .04), "madera") for s in (-1, 1)]
def tendedero(M):
    """Dos postes en T a 5,2 m con tres sogas y ropa tendida."""
    g = "galvanizado"; L = 2.6; H = 1.95; ys = (-.5, 0, .5)
    for s in (-1, 1): ry = s * 1.2; M.en((s * L, 0, 0), ry=ry); M.barra((s * L, 0, -.3), (s * (L + .035), 0, H + .04), .03, g, 10); M.barra((s * (L + .035), -.62, H), (s * (L + .035), .62, H), .022, g, 8); M.viga((s * (L + .02), -.3, H), (s * (L + .01), 0, H - .3), .018, .018, "oxidado"); M.viga((s * (L + .02), .3, H), (s * (L + .01), 0, H - .3), .018, .018, "oxidado"); M.cil((s * L, 0, -.1), (s * L, 0, .04), .12, "hormigon", 12); M.cil((s * L, 0, .04), (s * L, 0, .2), .0315, "oxidado", 10, tapas="")
    zs = lambda x, f: H + .02 - f * (1 - (x / L) ** 2)
    for y, f in zip(ys, (.10, .16, .07)): M.tubo([(x, y, zs(x, f)) for x in np.linspace(-L - .03, L + .03, 13 if M.q == 0 else 5)], .0035, "cuerda", 4, tapas=False, bd=0)
    for x, w, h, m, t, j in ((-1.9, .62, 1.1, "algodon_blanco", "toalla", 0), (-1.05, .5, .68, "algodon_rojo", "remera", 0), (-.2, .5, .7, "algodon_azul", "remera", 0), (.75, .42, 1.0, "jean", "pantalon", 0), (1.8, 1.3, 1.2, "algodon_mostaza", "sabana", 0), (-1.4, 1.5, 1.25, "algodon_blanco", "sabana", 1), (.5, .5, .72, "algodon_gris", "remera", 1), (1.35, .55, 1.0, "tela_naranja", "toalla", 1), (-.6, .42, 1.02, "jean_osc", "pantalon", 2), (.35, .48, .68, "algodon_verde", "remera", 2)): ropa(M, x, w, h, m, t, zs(x, (.10, .16, .07)[j]) - .004, ys[j])
    with M.hasta(1): M.torno([(0, 0), (.2, 0), (.27, .3), (.26, .3), (.19, .01), (0, .01)], "plastico_viejo_azul", 20, c=(.0, -.95, .01)); trapo(M, (0, -.95, .2), (.42, .42), .16, 20, "algodon_blanco"); trapo(M, (.06, -.9, .24), (.3, .3), .12, 70, "algodon_azul")
    M.col((-L - .1, -.6, 0), (-L + .05, .6, 2.05)); M.col((L - .05, -.6, 0), (L + .1, .6, 2.05))
def manguera_rollo(M):
    """Manguera de jardin enrollada en el pasto, con su pico y una punta que se va hacia +X."""
    manguera(M, (0, 0, .0), .33, 7, .0125, "plastico_viejo_verde", cola=[(.5, .12, .012), (.85, -.1, .012), (1.3, .08, .012), (1.8, -.05, .012)]); manguera(M, (.03, .02, .06), .28, 3, .0125, "plastico_viejo_verde"); M.cil((1.8, -.05, .014), (1.88, -.06, .014), .017, "laton", 10); M.cil((1.88, -.06, .014), (1.99, -.075, .016), .022, "plastico_viejo_amarillo", 10, r1=.03); M.caja((1.9, -.075, .02), (1.98, -.055, .06), "plastico_viejo_amarillo", ch=.004); pastito(M, (-.3, -.3, 0), (.3, .3, 0), 8, .1, .3)
def tacho_basura(M, m="plastico_viejo_verde"):
    """Contenedor domiciliario con ruedas de 240 litros."""
    S = lambda z, w, d, dy=0: [(-w, -d + dy, z), (w, -d + dy, z), (w, d + dy, z), (-w, d + dy, z)]; m2 = m; M.loft([S(.05, .215, .25, .0), S(.12, .22, .26, .0), S(.93, .285, .335, -.02), S(.935, .30, .35, -.02), S(.975, .30, .35, -.02)], m2, liso=0, tapas=(True, False), bd=.4); M.loft([S(.98, .305, .355, -.02), S(1.0, .31, .36, -.02), S(1.05, .27, .30, -.03), S(1.065, .15, .18, -.03)], m2, liso=30, tapas=(True, True), bd=.4)
    M.barra((-.24, .36, .96), (.24, .36, .96), .014, "plastico_viejo_negro", 8); [M.caja((s * .24 - .015, .3, .93), (s * .24 + .015, .375, .985), m2) for s in (-1, 1)]; [neumatico(M, (s * .235, .235, .1), .1, .05, (s, 0, 0), "plastico_viejo_negro", None, 18) for s in (-1, 1)]; [M.cil((s * .2, .235, .1), (s * .262, .235, .1), .035, "plastico_viejo_gris", 10) for s in (-1, 1)]
    n = _u((0, -1, -.09)); M.numero(18 if m == "plastico_viejo_verde" else 22, (0, -.325, .66), n, .13, sep=.006); M.calco("polvo_gris", (.05, -.283, .28), n, .3, sep=.008); M.calco("salpicadura_blanca", (.253, 0, .4), _u((1, 0, -.09)), .25, sep=.008); M.calco("peg_huella", (-.13, -.345, .82), n, .07, 10, sep=.006); M.col((-.3, -.37, 0), (.3, .37, 1.07))
def cubo_agua(M):
    """Balde de 10 litros con agua, esponja y manija caida."""
    m = "plastico_viejo_azul"; M.torno([(0, 0), (.105, 0), (.11, .01), (.145, .255), (.158, .258), (.158, .275), (.142, .275), (.107, .014), (0, .012)], m, 26, arista=30, bd=.4); M.cil((0, 0, .195), (0, 0, .2), .131, "agua_tanque", 26); M.tubo([(.152 * math.cos(t) , -.06 - .13 * math.sin(t) * .0 - .10 * math.sin(t), .262 - .10 * math.sin(t)) for t in np.linspace(0, math.pi, 12)], .003, "acero", 5); M.caja((.02, .02, .19), (.1, .09, .222), "plastico_viejo_amarillo", ch=.01); M.calco("salpicadura_blanca", (0, .136, .14), _u((0, 1, -.14)), .1, sep=.004); M.calco("rasponazo_1", (-.1, -.09, .14), _u((-1, -.9, -.14)), .06, sep=.012)
def caja_herramientas(M):
    """Caja de herramientas roja abierta, con bandeja, llaves y un martillo al lado."""
    m = "pintura_roja"; g = "acero"; w, d, h = .24, .11, .17; M.caja((-w, -d, 0), (w, d, .006), m); [M.caja(*q, m, bd=.8) for q in (((-w, -d, 0), (w, -d + .004, h)), ((-w, d - .004, 0), (w, d, h)), ((-w, -d + .004, 0), (-w + .004, d - .004, h)), ((w - .004, -d + .004, 0), (w, d - .004, h)))]
    with M.en((0, d, h), rx=-108): M.caja((-w, -2 * d, 0), (w, 0, .004), m, bd=.8); M.caja((-w, -2 * d, -.035), (w, -2 * d + .004, 0), m, bd=.8); [M.caja((s * w - (.004 if s > 0 else 0), -2 * d, -.035), (s * w + (.004 if s < 0 else 0), 0, 0), m, bd=.8) for s in (-1, 1)]; M.tubo([(-.07, -d, .004), (-.07, -d, .035), (.07, -d, .035), (.07, -d, .004)], .006, g, 6, codo=.012); M.calco("peg_rayo", (.12, -d, .0045), (0, 0, 1), .07, 170); M.calco("peg_cohete", (-.14, -d, .0045), (0, 0, 1), .08, 195)
    M.caja((-w + .01, -d + .01, .1), (w - .01, d - .01, .104), "pintura_gris"); [M.caja((-w + .01, y - .002, .104), (w - .01, y + .002, .135), "pintura_gris", bd=.8) for y in (-d + .012, -.02, d - .012)]; R = M.rnd
    for i in range(7): x = -.18 + i * .055; M.cil((x, -.09, .114), (x + R.uniform(-.02, .02), -.03, .114), .006, ("plastico_rojo", "plastico_amarillo", "plastico_negro")[i % 3], 7); M.barra((x, -.03, .114), (x + R.uniform(-.02, .02), .0, .114), .0025, g, 5)
    for i in range(5): x = -.2 + i * .08; M.caja((x, .0, .105), (x + .06, .018, .112), g, bd=.6); M.cil((x + .066, .009, .105), (x + .066, .009, .113), .014, g, 8)
    M.cil((.3, -.1, .014), (.36, .16, .014), .013, "madera", 8); M.caja((.335, .15, .0), (.41, .185, .03), "hierro", ch=.006); M.tubo([(-.3, -.12, .008), (-.33, .0, .008), (-.31, .1, .008)], .008, "plastico_rojo", 6); M.tubo([(-.34, -.12, .008), (-.325, .0, .008), (-.345, .1, .008)], .008, "plastico_rojo", 6); M.caja((-.34, .1, .003), (-.3, .16, .014), g, ch=.003); M.calco("rasponazo_0", (.08, -d - .0005, .08), NF, .07); M.calco("oxido_0", (-.12, -d - .0008, .05), NF, .08); M.col((-w, -d, 0), (w, d, .3))
def rueda_bici(M, R=.33, rayos=28):
    """Rueda de bicicleta en el plano XY (eje Z)."""
    M.toro((0, 0, 0), R - .018, .018, "goma", 36, 8); M.toro((0, 0, 0), R - .042, .009, "aluminio", 36, 6); M.cil((0, 0, -.045), (0, 0, .045), .016, "acero", 10); M.cil((0, 0, -.03), (0, 0, -.026), .03, "acero", 12); M.cil((0, 0, .026), (0, 0, .03), .03, "acero", 12)
    if M.q == 0:
        for i in range(rayos): t = TAU * i / rayos; c, s = math.cos(t), math.sin(t); u = t + (.9 if i % 4 < 2 else -.9); M.barra((.028 * math.cos(u), .028 * math.sin(u), .028 * (1 if i % 2 else -1)), ((R - .05) * c, (R - .05) * s, 0), .0011, "acero", 3)
def bicicleta(M):
    """Bici playera tirada en el pasto, con la rueda delantera girada."""
    p = "pintura_celeste"; o = "oxidado"; r = .33
    with M.en((0, 0, .07), rx=90 - 7):   # el cuadro se arma parado en XZ y se acuesta
        A, B_, D_, E_ = V3(-.52, 0, r), V3(0, 0, .28), V3(-.14, 0, .74), V3(.36, 0, .78); T_ = lambda pts, rr=.015, m=p: M.tubo(pts, rr, m, 8, codo=.0)
        with M.en(A, rx=90): rueda_bici(M, r)
        T_([D_, B_]); T_([B_, (.2, 0, .42), E_ - (0, 0, .1)], .017); T_([D_ + (0, 0, -.06), (.12, 0, .72), E_], .014); T_([D_ + (.02, 0, -.13), (.1, 0, .6), E_ - (0, 0, .06)], .012); M.cil(E_ - (.0, 0, .12) + V3(.03, 0, -.03), E_ + (-.02, 0, .06), .02, p, 10)
        for s in (-1, 1): T_([B_ + (0, s * .03, 0), A + (0, s * .055, 0)], .009); T_([D_ + (0, s * .012, -.05), A + (0, s * .055, 0)], .008)
        M.cil(D_, D_ + (-.03, 0, .1), .013, "acero", 8); S = D_ + (-.045, 0, .13); M.loft([[S + V3(x, w * math.cos(t), .035 * math.sin(t) * (1 if math.sin(t) > 0 else .8)) for t in np.linspace(0, TAU, 11)[:-1]] for x, w in ((-.12, .025), (-.095, .078), (-.03, .085), (.05, .04), (.13, .016))], "goma", tapas=(True, True), liso=60)
        M.cil(B_ - (0, .05, 0), B_ + (0, .05, 0), .022, "acero", 10); M.cil(B_ + (0, .045, 0), B_ + (0, .049, 0), .09, "acero", 24); [(M.viga(B_ + (0, s * .06, 0), B_ + (s * .12, s * .075, -s * .12), .014, .02, "acero"), M.caja(B_ + (s * .12 - .045, s * .085 - (0 if s > 0 else .1), -s * .12 - .012), B_ + (s * .12 + .045, s * .085 + (.1 if s > 0 else 0), -s * .12 + .012), "plastico_negro", ch=.004)) for s in (-1, 1)]
        c1, c2 = B_ + (0, .047, .09), A + (0, .047, .035); M.barra(c1, c2, .004, o, 4); M.barra(c1 - (0, 0, .18), c2 - (0, 0, .07), .004, o, 4); M.cil(A + (0, .044, 0), A + (0, .05, 0), .035, "acero", 14)
        F, _ = C._marco(E_ - (0, 0, .12) + V3(.03, 0, -.03), E_ + (-.02, 0, .06)); H = E_ + (-.03, 0, .1)
        with M.en(H, rz=38):   # horquilla, rueda delantera y manubrio girados
            G = V3(.26, 0, r) - V3(H[0] - .0, 0, H[2]) + V3(.14 + .02, 0, 0); G = V3(.2, 0, r - H[2]); M.barra((0, 0, 0), (.03, 0, -.2), .012, "acero", 8); [M.tubo([(.03, s * .02, -.2), (.045, s * .05, -.24), (G[0], s * .055, G[2])], .010, p, 7, codo=.03) for s in (-1, 1)]; M.en(G, rx=90); M.tubo([(-.18, -.31, .06), (-.04, -.28, .1), (.03, -.1, .1), (.03, .1, .1), (-.04, .28, .1), (-.18, .31, .06)], .011, "acero", 8, codo=.06); M.cil((0, 0, 0), (.0, 0, .1), .014, "acero", 8); [M.cil((-.17, s * .308, .063), (-.27, s * .325, .035), .016, "plastico_rojo", 8) for s in (-1, 1)]
            with M.en(G, rx=90): rueda_bici(M, r)
    pastito(M, (-.6, -.1, 0), (.7, .8, 0), 16, .16, .3); M.col((-.85, -.05, 0), (.75, .95, .25))
def cama_elastica(M):
    """Cama elastica de 3,6 m con la red de seguridad vencida en un costado."""
    R_, z = 1.8, .82; g = "galvanizado"; n = 40; M.toro((0, 0, z), R_, .021, g, n, 7); c = lambda r, t, h: (r * math.cos(t), r * math.sin(t), h)
    for i in range(4): t = TAU * (i + .5) / 4; a, b = t - .32, t + .32; M.tubo([c(R_, a, z), c(R_ + .03, a, .02), c(R_ + .03, b, .02), c(R_, b, z)], .02, g, 8, codo=.1); M.calco("oxido_0", c(R_ + .051, a, .3), (math.cos(a), math.sin(a), 0), .1)
    k = 6 if M.q == 0 else 3; Z = lambda r: z - .055 * (1 - (r / 1.45) ** 2)
    for i in range(M.nl(32)):
        t0, t1 = TAU * i / M.nl(32), TAU * (i + 1) / M.nl(32)
        for r0, r1 in ((0, .8), (.8, 1.5)): q = [c(r0, t0, Z(r0)), c(r1, t0, Z(r1)), c(r1, t1, Z(r1)), c(r0, t1, Z(r0))]; [M.cuad(*(q if r0 else [q[0], q[1], q[2], q[0]]), "goma", n=(0, 0, 1), doble=True) if r0 else (M.tri(q[0], q[1], q[2], "goma", n=(0, 0, 1)), M.tri(q[0], q[1], q[2], "goma", n=(0, 0, -1)))]
        m = "pintura_celeste" if i not in (7, 8) else None
        if m: a, b = [c(1.5, t0, z + .012), c(1.86, t0, z + .02)], [c(1.5, t1, z + .012), c(1.86, t1, z + .02)]; M.cuad(a[0], a[1], b[1], b[0], "nylon_celeste", n=(0, 0, 1)); M.cuad(a[1], c(1.87, t0, z - .06), c(1.87, t1, z - .06), b[1], "nylon_celeste", n=(math.cos(t0), math.sin(t0), 0))
    [M.barra(c(1.5, t, z - .003), c(R_, t, z), .007, "oxidado" if i % 5 == 0 else "acero", 4) for i, t in enumerate(np.arange(72 if M.q == 0 else 0) * TAU / 72)]
    P = [TAU * (i + .5) / 6 for i in range(6)]; H = 2.55
    for i, t in enumerate(P): q = 0 if i != 4 else 1; top = c(R_ + .05 + q * .5, t + q * .1, H - q * .25); M.barra(c(R_ + .05, t, .15), top, .016, g, 8); M.barra(c(R_ + .05, t, .9), V3(*c(R_ + .05, t, .9)) + (V3(*top) - V3(*c(R_ + .05, t, .15))) * .66, .026, "espuma_blanca", 8) if q == 0 else None
    tops = [V3(*c(R_ + .05 + (.5 if i == 4 else 0), t + (.1 if i == 4 else 0), H - (.25 if i == 4 else 0))) for i, t in enumerate(P)]
    for i in range(6):   # red: malla negra, un pano caido
        a, b = P[i], P[(i + 1) % 6]; b = b if b > a else b + TAU; ta, tb = tops[i], tops[(i + 1) % 6]; N = 5 if M.q < 2 else 2
        if i == 3: continue
        for j in range(N):
            u0, u1 = j / N, (j + 1) / N; pt = lambda u, h: V3(*c(R_ - .08 - .06 * math.sin(math.pi * u), a + (b - a) * u, 0)) * (1, 1, 0) * (1 - h) + (ta * (1 - u) + tb * u) * (1, 1, 0) * h + V3(0, 0, z + (H - .1 - .16 * math.sin(math.pi * u) - z) * h); M.cuad(pt(u0, 0), pt(u1, 0), pt(u1, 1), pt(u0, 1), "mosquitero", n=(math.cos(a), math.sin(a), 0))
    M.col((-1.3, -1.8, 0), (1.3, 1.8, z)); M.col((-1.8, -1.3, 0), (1.8, 1.3, z)); pastito(M, (-1, -1, 0), (1, 1, 0), 30, .25, .9)
def pileta_inflable(M):
    """Pileta inflable de tres aros, a medio llenar, con hojas flotando y una pelota."""
    R_ = 1.15; [M.toro((M.rnd.uniform(-.015, .015), 0, .11 + i * .175), R_, .105, m, 40, 12) for i, m in enumerate(("plastico_viejo_azul", "plastico_viejo_blanco", "plastico_viejo_azul"))]; M.cil((0, 0, .0), (0, 0, .02), R_, "plastico_viejo_azul", 36); M.cil((0, 0, .33), (0, 0, .335), R_ - .06, "agua_pileta", 36); M.cil((0, 0, .02), (0, 0, .025), R_ - .05, "plastico_viejo_azul", 36, tapas="1")
    with M.hasta(1): [follaje(M, (M.rnd.uniform(-.7, .7), M.rnd.uniform(-.7, .7), .34), "rama", .12, 1, "hojas_roble", 1.5) for _ in range(9)]; M.esfera((.55, .3, .42), .11, "plastico_rojo", 16); M.esfera((.55, .3, .4205), .1102, "plastico_rojo", 16); M.cil((-1.24, .1, .45), (-1.29, .1, .48), .012, "plastico_viejo_blanco", 8); M.toro((-.5, -.35, .37), .24, .06, "plastico_amarillo", 24, 8)
    [M.calco("peg_estrella", (1.257 * math.cos(t), 1.257 * math.sin(t), .285), (math.cos(t), math.sin(t), 0), .11, sep=.008) for t in np.arange(8) * TAU / 8]; M.col((-.95, -1.2, 0), (.95, 1.2, .5)); M.col((-1.2, -.95, 0), (1.2, .95, .5))
def cucha(M):
    """Cucha de madera con techo de tejas, plato, cadena y un hueso."""
    m = "madera_vieja"; w, d, h = .42, .52, .55; [M.plano(k, s, c, u0, .08, u1, h, mm, .5, H) for k, s, c, u0, u1, mm, H in (("x", -1, -w, -d, d, m, ()), ("x", 1, w, -d, d, m, ()), ("y", 1, d, -w, w, m, ()), ("y", -1, -d, -w, w, m, [(-.19, .08, .19, .46)]))]; zc = .86
    for y, s in ((-d, -1), (d, 1)): M.poli3([(-w, y, h), (w, y, h), (0, y, zc)][:: -s] if s > 0 else [(-w, y, h), (w, y, h), (0, y, zc)], m, .3)
    A = [(.19 * math.cos(t), .46 + .15 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]; M.poli3([(x, -d - .004, z) for x, z in [(-.19, .46), (.19, .46)] + A[1:-1]], "hollin"); M.plano("y", -1, -d + .14, -.19, .08, .19, .46, "hollin"); C.vano(M, (-.19, -d, .08), NF, .38, .38, .14, m); [M.caja(*q, "madera_roja", bd=.7) for q in (((-.235, -d - .014, .08), (-.19, -d, .47)), ((.19, -d - .014, .08), (.235, -d, .47)))]; M.caja((-w - .03, -d - .03, .0), (w + .03, d + .03, .08), "madera_vieja", bd=.6)
    for s in (-1, 1): q = [(s * (w + .1), -s * -(d + .1) * -1, h - .06), (s * (w + .1), s * (d + .1) * 1, h - .06), (0, s * (d + .1), zc + .01), (0, -s * (d + .1), zc + .01)]; faldon(M, *q, "tejas_marrones", 1); M.cuad(*[(x, y, z - .02) for x, y, z in q], "madera_vieja", n=(-s * .3, 0, -1)); [M.viga((s * (w + .1), y, h - .07), (0, y, zc), .018, .05, "madera_roja", UP, bd=.7) for y in (-d - .1, d + .1)]
    cumbrera(M, (0, -d - .1, zc + .01), (0, d + .1, zc + .01), "tejas_marrones", .16); M.calco("peg_huella", (0, -d - .004, .72), NF, .13)
    M.torno([(0, 0), (.09, 0), (.11, .05), (.1, .05), (.075, .012), (0, .012)], "plastico_viejo_rojo", 20, c=(.5, -.8, .0)); M.cil((.5, -.8, .034), (.5, -.8, .037), .09, "agua_tanque", 18); M.tubo([(.42, -d - .02, .12), (.3, -.75, .015), (-.1, -.95, .012), (-.5, -.8, .012)], .007, "acero", 5, codo=.08); M.cil((-.2, -.75, .02), (-.1, -.68, .02), .012, "papel", 6); [M.esfera((x, y, .02), .02, "papel", 8) for x, y in ((-.21, -.76), (-.2, -.74), (-.1, -.67), (-.09, -.69))]; pastito(M, (-w - .06, -d, 0), (-w - .06, d, 0), 6, .16); pastito(M, (w + .06, -d, 0), (w + .06, d, 0), 6, .16); M.col((-w, -d, 0), (w, d, .8))
def buzon(M, num=1418, m="pintura_negra"):
    """Buzon de chapa sobre un poste torcido; el frente mira a -Y (a la calle)."""
    with M.en((0, 0, 0), ry=2.5): M.caja((-.05, .05, -.3), (.05, .15, 1.02), "cerca_gris", bd=.6); M.caja((-.045, -.2, .98), (.045, .24, 1.02), "cerca_gris", bd=.6); M.viga((0, .06, .7), (0, -.15, .98), .045, .06, "cerca_gris")
    k = 12; pr = [(-.085, 0), (.085, 0), (.085, .12)] + [(.085 * math.cos(t), .12 + .085 * math.sin(t)) for t in np.linspace(0, math.pi, k)[1:-1]] + [(-.085, .12)]
    with M.en((.045, -.0, 1.02), ry=2.5, rz=-3): M.loft([[(x, y, z) for x, z in pr] for y in (-.26, .24)][::-1], m, liso=40, tapas=(True, True), bd=.7); M.loft([[(x * 1.03, y, z * 1.02 - .001) for x, z in pr] for y in (-.275, -.245)][::-1], m, liso=40, tapas=(True, True), bd=.8); M.caja((-.02, -.29, .15), (.02, -.275, .17), "acero"); M.caja((.088, -.05, .08), (.094, -.02, .22), "pintura_roja"); M.caja((.088, -.05, .17), (.094, .05, .22), "pintura_roja"); [M.numero(num, (s * .0858, .1, .07), (s, 0, 0), .06, sep=.003) for s in (-1, 1)]; M.calco("oxido_0", (0, -.2755, .08), NF, .09); M.calco("saltado_0", (-.0865, -.1, .1), NI, .1)
    pastito(M, (-.1, 0, 0), (.1, .2, 0), 7, .22, .08); M.col((-.08, -.25, 0), (.12, .26, 1.25))
def hidrante(M):
    """Hidrante de vereda, amarillo gastado con tapas grises."""
    a, b = "pintura_amarilla", "aluminio"; M.torno([(0, 0), (.15, 0), (.15, .03), (.1, .035), (.095, .06), (.095, .1), (.13, .105), (.13, .13), (.1, .135), (.098, .5), (.115, .52), (.115, .55), (.1, .56), (.095, .62), (.06, .69), (.03, .71), (.03, .73)], a, 24, arista=30, bd=.5); M.cil((0, 0, .73), (0, 0, .77), .022, b, 5); [M.cil((.118 * math.cos(t), .118 * math.sin(t), .128), (.118 * math.cos(t), .118 * math.sin(t), .145), .011, "oxidado", 6) for t in np.arange(8) * TAU / 8]
    for d, r, l in ((NF, .075, .1), (NI, .05, .09), (ND, .05, .09)): p = V3(0, 0, .42) + V3(*d) * .08; M.cil(p, p + V3(*d) * l, r * .85, a, 16); M.cil(p + V3(*d) * l, p + V3(*d) * (l + .035), r, b, 16, bd=.6); M.cil(p + V3(*d) * (l + .035), p + V3(*d) * (l + .06), .017, b, 5)
    M.tubo([(-.05, -.1, .36), (-.09, -.13, .3), (-.13, -.1, .35)], .004, "acero", 4); M.calco("oxido_chorreado_0", (.05, .1, .4), (.4, 1, 0), .25, sep=.006); pastito(M, (-.16, -.16, 0), (.16, .16, 0), 10, .16, .1); M.col((-.15, -.15, 0), (.15, .15, .77))
def inflador(M):
    """Inflador de pie de 65 cm en el origen, con el manometro hacia -Y; la manguera sale hacia +X y la boquilla queda en (1,12, 0, 0,05)."""
    n = "pintura_negra"; M.caja((-.11, -.022, 0), (.11, .022, .018), n, ch=.006, bd=.8); M.caja((-.03, -.05, 0), (.03, .05, .02), n, ch=.006, bd=.8); [M.caja((s * .11 - .035, -.03, .0), (s * .11 + .035, .03, .02), "goma", ch=.006) for s in (-1, 1)]; M.cil((0, 0, .018), (0, 0, .05), .032, n, 18, r1=.026); M.cil((0, 0, .05), (0, 0, .50), .0205, "pintura_azul", 20); M.cil((0, 0, .5), (0, 0, .525), .0245, n, 18); M.cil((0, 0, .525), (0, 0, .655), .006, "acero", 10); M.caja((-.05, -.012, .65), (.05, .012, .672), n, ch=.005); [M.cil((s * .05, 0, .661), (s * .15, 0, .661), .0155, "goma", 12) for s in (-1, 1)]
    manometr = V3(0, -.032, .085); M.cil(manometr, manometr + (0, -.022, .006), .036, n, 20); M.cil(manometr + (0, -.022, .006), manometr + (0, -.0228, .0062), .031, "papel", 20); M.barra(manometr + (0, -.0238, .006), manometr + (.018, -.0232, .024), .0014, "plastico_rojo", 4)
    M.tubo([(.02, 0, .04), (.09, .02, .05), (.2, .12, .012), (.42, .16, .008), (.62, -.02, .008), (.8, -.12, .008), (.98, -.05, .02), (1.08, 0, .045)], .0065, "goma", 8, codo=.1, seg=6); M.cil((1.06, -.005, .04), (1.12, 0, .05), .011, "acero", 10); M.caja((1.085, -.008, .052), (1.13, .008, .068), "plastico_rojo", ch=.003); M.calco("peg_rayo", (0, -.0207, .32), NF, .05, sep=.003); M.calco("alta_presion", (0, .0207, .3), NA, .04, sep=.003); M.calco("rasponazo_1", (-.0207, 0, .2), NI, .04, sep=.003); M.col((-.12, -.06, 0), (.12, .06, .66))
def banco_exterior(M):
    """Banco de trabajo bajo el sol: botellas de gaseosa, aletas de carton, cinta, embudo, jarra de agua y herramientas."""
    m = "madera_vieja"; w, d, h = 1.0, .36, .88; [M.caja((-w, -d + i * .18, h - .04), (w, -d + i * .18 + .174, h + M.rnd.uniform(-.003, .003)), m, ch=.004, bd=.7) for i in range(4)]; [M.viga((s * (w - .08), t * (d - .06), 0), (s * (w - .08), t * (d - .06), h - .04), .085, .085, "cerca_gris", bd=.6) for s in (-1, 1) for t in (-1, 1)]; [M.viga((-w + .08, t * (d - .06), z), (w - .08, t * (d - .06), z), .04, .09, "cerca_gris", UP, bd=.6) for t in (-1, 1) for z in (.22, h - .1)]; [M.viga((s * (w - .08), -d + .06, z), (s * (w - .08), d - .06, z), .04, .09, "cerca_gris", UP, bd=.6) for s in (-1, 1) for z in (.22, h - .1)]; [M.caja((-w + .1, -d + .08 + i * .2, .265), (w - .1, -d + .08 + i * .2 + .17, .283), "contrachapado") for i in range(3)]
    def pet(p, r=.052, H=.32, m="pet", tapa="plastico_azul", acostada=None, liq=0.0):
        with M.en(p, **(dict(rx=90, rz=acostada) if acostada is not None else {})):
            z = lambda t: t * H; pr = [(0, .012), (r * .5, 0), (r * .92, .004), (r, .03), (r, z(.3)), (r * .94, z(.34)), (r, z(.4)), (r, z(.62)), (r * .8, z(.74)), (r * .42, z(.87)), (r * .27, z(.9)), (r * .27, z(.97))]; M.torno(pr, m, 22, arista=50, bd=0); M.cil((0, 0, z(.95)), (0, 0, z(1.0)), r * .3, tapa, 12) if tapa else None; M.torno([(0, .014), (r * .95, .014), (r * .95, z(.62) * liq), (0, z(.62) * liq)], "agua_tanque", 18, arista=30) if liq else None; M.torno([(r * 1.004, z(.41)), (r * 1.004, z(.6))], "etiqueta", 22, bd=.3) if tapa == "plastico_rojo" else None
    pet((-.82, .16, h)); pet((-.68, .2, h), m="pet_verde", tapa="plastico_verde"); pet((-.74, .04, h), tapa="plastico_rojo"); pet((-.5, .2, h), .06, .36, liq=.9); pet((.62, .22, h), m="pet_azul", tapa=None); pet((-.1, -.02, h + .055), tapa=None, acostada=70); pet((-.6, -.1, .283), tapa="plastico_rojo"); pet((-.42, .05, .283), m="pet_verde", tapa=None); pet((-.25, -.12, .335), acostada=20, m="pet", tapa="plastico_azul")
    with M.en((.18, -.16, h), rz=14):   # cohete a medio armar: botella con aletas y ojiva de carton
        with M.en((0, 0, .058), ry=90, rz=0): pet((0, 0, .1), .054, .31, tapa=None); M.torno([(.056, 0), (.056, .10)], "carton", 20); [M.loft([[(.054 * math.cos(t), .054 * math.sin(t), .0), (.13 * math.cos(t), .13 * math.sin(t), -.05)], [(.054 * math.cos(t), .054 * math.sin(t), .12), (.13 * math.cos(t), .13 * math.sin(t), .02)]], "carton_pintado", cerrado=False, liso=0) or M.loft([[(.13 * math.cos(t), .13 * math.sin(t), -.05), (.054 * math.cos(t), .054 * math.sin(t), .0)], [(.13 * math.cos(t), .13 * math.sin(t), .02), (.054 * math.cos(t), .054 * math.sin(t), .12)]], "carton_pintado", cerrado=False, liso=0) for t in (.6, .6 + TAU / 3, .6 + 2 * TAU / 3)]; M.torno([(.057, .35), (.057, .37), (.04, .44), (.018, .5), (0, .51)], "carton", 20)
    rollo(M, (.42, .12, h)); rollo(M, (.42, .12, h + .045), m="cinta_aislante"); M.torno([(.012, 0), (.014, .06), (.085, .13), (.083, .13), (.012, .062)], "plastico_naranja", 20, c=(.8, .12, h)); M.caja((.52, -.3, h), (.86, -.08, h + .004), "carton"); M.caja((.56, -.28, h + .004), (.78, -.12, h + .006), "papel"); M.calco("marcador_1", (.67, -.2, h + .0065), (0, 0, 1), .12); M.calco("regla", (-.35, -.3, h + .004), (0, 0, 1), .035, ancho=.5); M.tubo([(.0, .22, h + .006), (.05, .27, h + .006), (.1, .25, h + .006)], .005, "plastico_naranja", 5); M.caja((.1, .24, h + .002), (.22, .255, h + .006), "acero"); M.caja((-.93, -.3, h), (-.62, -.12, h + .09), "carton", ch=.004); [M.cil((.3 + i * .05, .28, h), (.3 + i * .05, .28, h + .1), .018, c, 10) for i, c in enumerate(("plastico_blanco", "plastico_rojo", "plastico_amarillo"))]
    M.torno([(0, 0), (.13, 0), (.14, .02), (.14, .24), (.05, .33), (.04, .33), (.04, .36), (0, .36)], "plastico_blanco", 22, c=(.55, .0, .283), arista=40); M.torno([(0, 0), (.1, 0), (.12, .22), (.115, .22), (.095, .006), (0, .006)], "plastico_negro", 18, c=(.12, .02, .283)); M.calco("h2o", (.55, -.141, .4), NF, .08); trapo(M, (-.2, -d - .002, h - .01), (.3, .34), .02, 0, "tela_naranja", True); M.calco("salpicadura_blanca", (-.2, .15, h + .003), (0, 0, 1), .3); M.calco("salpicadura_azul", (.3, 0, h + .003), (0, 0, 1), .22); M.calco("quemadura_1", (.8, -.02, h + .004), (0, 0, 1), .1); M.col((-w, -d, 0), (w, d, h + .02))
def invernadero(M):
    """Invernadero casero de 3 x 6 m (x +-1,5; y +-3, puerta en el frente -Y): zocalo de bloques, marcos de madera, vidrios encalados con varios
    cambiados y mesas llenas de orquideas."""
    R = M.rnd; a, b, hz, h, zc, e = 1.5, 3.0, .62, 1.85, 2.62, .14; mb, vd, bl = "madera_blanca", "vidrio_lechoso", "bloque_casa"; nb = 6 if M.q < 2 else 1; ys = np.linspace(-b, b, nb + 1); pt = .42
    M.caja((-a - .1, -b - .1, -.25), (a + .1, b + .1, .05), "hormigon", sin="z", bd=.6)
    for q0, q1 in (((-a, -b, .05), (-pt, -b + e, hz)), ((pt, -b, .05), (a, -b + e, hz)), ((-a, b - e, .05), (a, b, hz)), ((-a, -b + e, .05), (-a + e, b - e, hz)), ((a - e, -b + e, .05), (a, b - e, hz))): M.caja(q0, q1, bl, sin="z", paso=1.0, bd=.4)
    v = lambda p, q, w=.05, g=.06, m=mb, up=UP: M.viga(p, q, w, g, m, up, bd=.7); f = lambda s, z_: (s * (a - .03), z_)
    for s in (-1, 1): v((s * (a - .07), -b, hz + .02), (s * (a - .07), b, hz + .02), .17, .045); v((s * (a - .05), -b, h), (s * (a - .05), b, h), .07, .07)
    [v((x0, -b + .07, hz + .02), (x1, -b + .07, hz + .02), .17, .045) for x0, x1 in ((-a, -pt), (pt, a))]; v((-a, b - .07, hz + .02), (a, b - .07, hz + .02), .17, .045); v((0, -b - .05, zc), (0, b + .05, zc), .05, .1)
    if M.q < 2:
        for y in ys:
            for s in (-1, 1): v((s * (a - .05), y * .985, hz), (s * (a - .05), y * .985, h), .05, .06, up=(1, 0, 0)); v((s * (a + .03), y * .985, h + .015), (0, y * .985, zc + .015), .045, .055)
        [v((s * (a - .05), -b, 1.24), (s * (a - .05), b, 1.24), .04, .045) for s in (-1, 1)]; [v((s * a * .5, -b, (h + zc) / 2 + .02), (s * a * .5, b, (h + zc) / 2 + .02), .035, .035) for s in (-1, 1)]
        for y in (-b + .03, b - .03): v((-a, y, h), (a, y, h), .06, .07); [v((x, y, hz if y > 0 or abs(x) > pt else .05), (x, y, h + (zc - h) * (1 - abs(x) / a)), .05, .055, up=(0, 1, 0)) for x in ((-pt, pt) if y < 0 else (-.5, .5))]
        v((-pt, -b + .03, 1.98), (pt, -b + .03, 1.98), .05, .06)
    # vidrios: (lado, pano, fila) -> material distinto; None = falta
    otro = {(1, 1, 0): "contrachapado", (1, 4, 1): "vidrio", (-1, 2, 1): "vidrio", (-1, 5, 0): "carton", (1, 3, 3): None, (-1, 1, 2): "vidrio", (-1, 4, 3): "contrachapado", (1, 0, 2): "bolsa_plastica", (-1, 3, 1): "bolsa_plastica"}
    for s in (-1, 1):
        for i in range(nb):
            y0, y1 = ys[i] + .012, ys[i + 1] - .012
            for k, (x0, z0, x1, z1) in enumerate(((a - .045, hz + .04, a - .045, 1.24), (a - .045, 1.24, a - .045, h), (a + .06, h - .02, a * .5, (h + zc) / 2 + .04), (a * .5, (h + zc) / 2 + .04, .0, zc + .045)) if nb > 1 else ((a - .045, hz + .04, a - .045, h), (a + .06, h - .02, 0, zc + .045))):
                m = otro.get((s, i, k), vd) if nb > 1 else vd
                if (s, i, k) == (1, 3, 3): # pano que quedo abierto para ventilar
                    M.cuad((s * a * .5, y0, z0 + .30), (s * a * .5, y1, z0 + .30), (0, y1, zc + .06), (0, y0, zc + .06), vd, n=(s * .2, 0, 1), bd=0); v((s * a * .5, y0, z0 + .30), (s * a * .5, y1, z0 + .30), .035, .035) ; M.barra((s * a * .5, (y0 + y1) / 2, z0), (s * a * .5, (y0 + y1) / 2, z0 + .30), .008, "oxidado", 5); continue
                if m: M.cuad((s * x0, y0, z0), (s * x0, y1, z0), (s * x1, y1, z1), (s * x1, y0, z1), m, n=(s, 0, .4 if k > 1 else 0), bd=0)
    for y, n in ((-b + .03, NF), (b - .03, NA)):
        T_ = lambda x: h + (zc - h) * (1 - abs(x) / a)
        for x0, x1 in ((-a + .03, -pt), (pt, a - .03)) if y < 0 else ((-a + .03, -.5), (-.5, .5), (.5, a - .03)): xm = [x0, 0, x1] if x0 < 0 < x1 else [x0, x1]; M.poli3((lambda P: P if y < 0 else P[::-1])([(x0, y, hz + .04), (x1, y, hz + .04)] + [(x, y, T_(x)) for x in xm[::-1]]), vd if (y, x0) != (b - .03, .5) else "vidrio", 0)
    M.poli3([(-pt, -b + .03, 1.98), (pt, -b + .03, 1.98), (pt, -b + .03, T_(pt)), (0, -b + .03, zc), (-pt, -b + .03, T_(pt))], vd, 0)
    with M.en((-pt + .02, -b + .0, .06), rz=-64):   # puerta entreabierta
        w = .8; [M.caja(*q, "madera_verde", bd=.8) for q in (((0, -.02, 0), (.07, .02, 1.9)), ((w - .07, -.02, 0), (w, .02, 1.9)), ((.07, -.02, 1.83), (w - .07, .02, 1.9)), ((.07, -.02, .74), (w - .07, .02, .84)), ((.07, -.012, .0), (w - .07, .012, .74)))]; M.cuad((.07, 0, .84), (w - .07, 0, .84), (w - .07, 0, 1.83), (.07, 0, 1.83), vd, n=NF, bd=0); M.caja((w - .06, -.05, .92), (w - .03, -.02, 1.04), "oxidado"); M.calco("peg_ojo", (.4, -.013, .45), NF, .14, 4)
    # mesas con macetas; se ven por los vidrios limpios y como manchas de color por los encalados
    for s in (-1, 1): M.caja((s * .98 - .4, -b + .3, .82), (s * .98 + .4, b - .25, .86), "madera_vieja", sin="z" if M.q else "", bd=.6); [M.caja((s * .98 + x - .03, y - .03, .05), (s * .98 + x + .03, y + .03, .82), "madera_vieja", sin="zZ") for x in (-.34, .34) for y in (-2.4, 0, 2.4)] if M.q == 0 else None
    C_ = ("plastico_rosa", "papel", "algodon_bordo", "plastico_viejo_amarillo", "algodon_mostaza", "papel", "plastico_rosa")
    with M.hasta(1):
        for s in (-1, 1):
            for i in range(20 if M.q == 0 else 10):
                for x in (-.2, .17): 
                    y = -b + .48 + (2 * b - .95) * (i + .5) / (20 if M.q == 0 else 10) + R.uniform(-.04, .04); p = V3(s * .98 + x + R.uniform(-.05, .05), y, .86); c = C_[R.randrange(7)]; M.cil(p, p + (0, 0, .1), .042, "arcilla" if R.random() < .7 else "plastico_viejo_negro", 7 if M.q == 0 else 5, r1=.055, tapas="1"); follaje(M, p + (0, 0, .09), "ancha", .22, 3, abre=1.2); g = R.uniform(0, TAU); dx = V3(math.cos(g), math.sin(g), 0); T_2 = [p + dx * (.16 * t * t) + UP * (.1 + .42 * t - .12 * t ** 3) for t in np.linspace(0, 1, 5)]
                    if M.q == 0: M.tubo(T_2, .0025, "plastico_viejo_verde", 3, tapas=False, bd=0)
                    for t in (.62, .74, .86, .97) if M.q == 0 else (.8,): o = p + dx * (.16 * t * t + .012) + UP * (.1 + .42 * t - .12 * t ** 3); r = .034 if M.q == 0 else .08; u = V3(-dx[1], dx[0], 0); w_ = _u(dx * .5 + UP * .8); M.cuad(o - u * r - w_ * r * .7, o + u * r - w_ * r * .7, o + u * r + w_ * r * .7, o - u * r + w_ * r * .7, c, n=_u(np.cross(u, w_)), doble=True, bd=0)
    with M.hasta(1): [M.torno([(0, 0), (.09, 0), (.12, .2), (.11, .2), (.08, .01), (0, .01)], "arcilla", 14, c=(-1.05 + i * .02, -b - .32, .06 + i * .05)) for i in range(4)]; carton(M, (1.0, -b - .3, 0), (.4, .3, .34), 14); M.torno([(0, 0), (.1, 0), (.11, .22), (.05, .26), (.045, .26), (0, .24)], "plastico_viejo_verde", 16, c=(.62, -b - .28, .05)); M.tubo([(.72, -b - .28, .1), (.9, -b - .4, .2), (.98, -b - .46, .3)], .014, "plastico_viejo_verde", 6); manguera(M, (-a - .35, 1.6, 0), .24, 5, .011, "plastico_viejo_verde")
    [M.calco(n, p, nr, t, sep=.004) for n, p, nr, t in (("humedad_0", (-a, -1.4, .35), NI, .5), ("humedad_1", (a, 1.2, .35), ND, .5), ("negro_chorreado_0", (a, -1.0, .45), ND, .35), ("humedad_0", (-.9, b, .35), NA, .45))]; [pastito(M, p, q, 14, .2) for p, q in (((-a - .1, -b, 0), (-a - .1, b, 0)), ((a + .1, -b, 0), (a + .1, b, 0)), ((-a, b + .1, 0), (a, b + .1, 0)))]
    M.col((-a, -b, 0), (a, b, h)); M.col((-a * .6, -b, h), (a * .6, b, zc - .1))
def cartel_prohibido(M):
    """Cartel casero para clavar en un cerco (mira a -Y, la espalda en y = 0): un cohete tachado."""
    with M.en((0, 0, 1.28), ry=-3.5): M.caja((-.31, -.014, -.3), (.31, 0, .3), "contrachapado", bd=.7); M.caja((-.285, -.0155, -.275), (.285, -.014, .275), "pintura_blanca", sin="Y", bd=.4); M.calco("peg_cohete", (0, -.0156, 0), NF, .40, 0, sep=.002); n = 28 if M.q == 0 else 14; ro, ri = .245, .205; [M.cuad((ri * math.cos(a), -.0185, ri * math.sin(a)), (ro * math.cos(a), -.0185, ro * math.sin(a)), (ro * math.cos(b), -.0185, ro * math.sin(b)), (ri * math.cos(b), -.0185, ri * math.sin(b)), "pintura_roja", n=NF, bd=.2) for a, b in ((TAU * i / n, TAU * (i + 1) / n) for i in range(n))]; u, v = V3(.707, 0, -.707) * .21, V3(.707, 0, .707) * .021; y = V3(0, -.0187, 0); M.cuad(y - u - v, y + u - v, y + u + v, y - u + v, "pintura_roja", n=NF, bd=.2); [M.cil((x, -.014, z), (x, -.017, z), .007, "oxidado", 6) for x in (-.27, .27) for z in (-.25, .25)]; M.calco("oxido_chorreado_0", (.27, -.0155, .14), NF, .22, sep=.006); M.calco("rasponazo_1", (-.12, -.0155, -.2), NF, .12, sep=.007)
def cartel_calle(M):
    """Poste de esquina con los nombres de las calles: chapa verde lavada; la de los Robles corre a lo largo de X."""
    with M.en(ry=-1.6, rx=1): M.barra((0, 0, -.3), (0, 0, 2.72), .03, "galvanizado", 10); M.cil((0, 0, 2.72), (0, 0, 2.76), .036, "galvanizado", 10)
    for ej, z, t, w in ((0, 2.87, "CALLE DE LOS ROBLES", .62), (90, 3.07, "CALLE NARANJO", .46)):
        with M.en((-.075, -.045, 0), rz=ej): M.caja((-w, -.004, z - .09), (w, .004, z + .09), "pintura_verde", bd=.8); [C.letras(M, t, (0, s * .0042, z), (0, s, 0), .085, "pintura_blanca", .002, ancho=w * 1.8) for s in (-1, 1)] if M.q < 2 else None; M.calco("oxido_1", (-w * .8, -.0045, z), NF, .12, sep=.004); M.calco("oxido_0", (w * .7, .0045, z), NA, .12, sep=.004)
    pastito(M, (-.1, -.1, 0), (.1, .1, 0), 7, .2, .08); M.col((-.05, -.05, 0), (.05, .05, 3.1))
def carretilla(M):
    """Carretilla de chapa con tierra seca."""
    m = "pintura_verde"; S = lambda z, a, b, w, y=0: [(-w, -a + y, z), (w, -a + y, z), (w, b + y, z), (-w, b + y, z)]; M.loft([S(.36, .28, .26, .2), S(.62, .52, .38, .33)], m, liso=0, tapas=(True, False), bd=.7); M.loft([S(.62, .5, .36, .31)[::-1], S(.37, .27, .25, .19)[::-1]], "oxidado", liso=0, tapas=(False, True), bd=.6); M.poli3(S(.55, .44, .33, .28), "tierra"); M.esfera((.05, -.05, .5), .2, "tierra", 14, esc=(1.1, 1.3, .55))
    for s in (-1, 1): M.tubo([(s * .05, -.72, .19), (s * .19, -.3, .345), (s * .22, .4, .42), (s * .27, .95, .62)], .015, "madera", 8, codo=.1); M.tubo([(s * .2, .1, .36), (s * .24, .34, .01), (s * .24, .42, .01), (s * .22, .34, .4)], .012, "oxidado", 7, codo=.02); M.cil((s * .262, .85, .58), (s * .278, 1.0, .64), .019, "goma", 9)
    neumatico(M, (0, -.72, .19), .19, .085, (1, 0, 0), "goma", "acero", 22); M.barra((-.07, -.72, .19), (.07, -.72, .19), .01, "acero", 6); M.barra((-.24, .38, .02), (.24, .38, .02), .01, "oxidado", 6); M.calco("oxido_1", (-.27, 0, .5), (-1, 0, -.5), .2, sep=.006); pastito(M, (-.3, -.7, 0), (.3, .4, 0), 8, .15, .2); M.col((-.33, -.9, 0), (.33, .4, .62))
def aro_basquet(M):
    """Aro de basquet con pie, tablero manchado y red deshilachada; mira a -Y. El aro queda en (0, -0,95, 3,02)."""
    M.caja((-.42, -.05, 0), (.42, .95, .17), "plastico_viejo_negro", ch=.05); [neumatico(M, (s * .36, -.03, .06), .06, .04, (1, 0, 0), "plastico_viejo_negro", None, 14) for s in (-1, 1)]; M.tubo([(0, .55, .12), (0, .5, 1.5), (0, .32, 3.0), (0, -.35, 3.45)], .045, "pintura_negra", 10, codo=.35, bd=.5); [M.viga((s * .3, .1, .16), (0, .5, 1.0), .03, .03, "pintura_negra", bd=.6) for s in (-1, 1)]; M.viga((0, .3, 2.6), (0, -.46, 3.0), .05, .05, "pintura_negra"); [M.bloque((x, .62, .22), (.36, .2, .19), "bloque_casa") for x in (-.2, .2)]
    M.caja((-.56, -.53, 2.86), (.56, -.49, 3.6), "plastico_viejo_blanco", ch=.008, bd=.5); [M.caja(*q, "pintura_roja", sin="Y", bd=.8) for q in (((-.555, -.5335, 2.865), (-.52, -.53, 3.595)), ((.52, -.5335, 2.865), (.555, -.53, 3.595)), ((-.52, -.5335, 2.865), (.52, -.53, 2.9)), ((-.52, -.5335, 3.56), (.52, -.53, 3.595)), ((-.3, -.5335, 3.02), (-.265, -.53, 3.4)), ((.265, -.5335, 3.02), (.3, -.53, 3.4)), ((-.265, -.5335, 3.365), (.265, -.53, 3.4)))]
    M.caja((-.09, -.6, 2.97), (.09, -.53, 3.08), "pintura_naranja", bd=.8); o = V3(0, -.95, 3.02); M.toro(o, .225, .009, "pintura_naranja", 28, 7); [M.barra((s * .06, -.58, 3.0), (s * .13, -.77, 3.02), .008, "pintura_naranja", 6) for s in (-1, 1)]; n = 12
    if M.q < 2:
        for i in range(n):
            for j in range(4):
                if (i in (2, 3) and j > 1) or (i == 7 and j == 3): continue
                r = lambda k: (.222, .19, .155, .13, .125)[k]; t = lambda k, s: TAU * (i + s * .5 * k) / n; [M.barra(o + (r(j) * math.cos(t(j, s)), r(j) * math.sin(t(j, s)), -.1 * j), o + (r(j + 1) * math.cos(t(j + 1, s)), r(j + 1) * math.sin(t(j + 1, s)), -.1 * (j + 1)), .0028, "cuerda", 3) for s in (-1, 1)]
    M.calco("oxido_chorreado_0", (.2, -.534, 2.95), NF, .3, sep=.004); M.calco("negro_chorreado_0", (-.35, -.534, 3.3), NF, .5, sep=.004); M.calco("polvo_rojo", (.05, -.534, 3.15), NF, .3, sep=.005); M.col((-.42, -.05, 0), (.42, .95, .4)); M.col((-.08, .3, 0), (.08, .6, 2.9)); M.col((-.56, -.56, 2.86), (.56, -.46, 3.6))
def arco_futbol(M):
    """Arco de cano de 3 x 2 m con la red rota; la boca mira a -Y."""
    w, h, d = 1.5, 2.0, 1.0; p = "pintura_blanca"; o = "oxidado"; M.tubo([(-w, 0, 0), (-w, 0, h), (w, 0, h), (w, 0, 0)], .038, p, 10, codo=.06, bd=.7)
    for s in (-1, 1): M.tubo([(s * w, 0, h), (s * w, .45, h - .05), (s * w, d, .02)], .02, p, 8, codo=.12, bd=.6); M.barra((s * w, 0, .02), (s * w, d, .02), .02, o, 8); M.cil((s * w, 0, 0), (s * w, 0, .22), .0385, o, 10, tapas=""); M.barra((s * w, 0, 1.0), (s * w, .74, .72), .012, o, 6)
    M.barra((-w, d, .02), (w, d, .02), .02, o, 8); pq = lambda x, t: V3(x, .45 + (d - .45) * t + .05 * math.sin(3 * x + 5 * t), (h - .05) * (1 - t) + .03) + V3(0, .1 * math.sin(math.pi * t), 0); k = (9, 4, 1)[M.q]
    if M.q < 2:   # red de soga
        nx, nz = (20, 13) if M.q == 0 else (10, 6); roto = lambda i, j: (4 <= i <= 6 and 5 <= j <= 8) or (i == 14 and j > 9)
        for i in range(nx + 1): L = [pq(-w + 2 * w * i / nx, j / nz) for j in range(nz + 1)]; [M.barra(L[j], L[j + 1], .003, "cuerda", 3) for j in range(nz) if not roto(i, j)]
        for j in range(nz + 1): L = [pq(-w + 2 * w * i / nx, j / nz) for i in range(nx + 1)]; [M.barra(L[i], L[i + 1], .003, "cuerda", 3) for i in range(nx) if not roto(i, j)]
        for s in (-1, 1): [M.barra((s * w, t * .5, h - .05 - .02 * t), (s * w, t * d, .03), .003, "cuerda", 3) for t in np.linspace(.15, .9, 6 if M.q == 0 else 3)]; [M.barra((s * w, 0, z), (s * w, .45 + (d - .45) * (1 - z / h), z), .003, "cuerda", 3) for z in np.linspace(.2, 1.8, 9 if M.q == 0 else 4)]
    [M.calco("oxido_0", (s * w, -.039, .5), NF, .12, sep=.003) for s in (-1, 1)]; pastito(M, (-w, 0, 0), (-w, d, 0), 8, .2); pastito(M, (w, 0, 0), (w, d, 0), 8, .2); pastito(M, (-w, d, 0), (w, d, 0), 14, .2); [M.col((s * w - .05, -.05, 0), (s * w + .05, d, 2.0)) for s in (-1, 1)]; M.col((-w, d - .3, 0), (w, d, 1.2)); M.col((-w, -.05, 1.95), (w, .4, 2.05))
def flamenco(M):
    """Flamenco de plastico de jardin, rosa lavado por el sol."""
    p = "plastico_rosa"; [M.barra((s * .04, .02 * s, -.05), (s * .03, .02 * s, .5), .004, "acero", 5) for s in (-1, 1)]; M.loft([[V3(0, y, z) + V3(w * math.cos(t), 0, h * math.sin(t)) for t in np.linspace(0, TAU, 13)[:-1]] for y, z, w, h in ((.34, .60, .01, .012), (.24, .60, .05, .05), (.08, .56, .085, .085), (-.08, .56, .08, .085), (-.17, .60, .04, .05))], p, tapas=(True, True), liso=60); M.tubo([(0, -.15, .6), (0, -.27, .72), (0, -.22, .88), (0, -.12, .98), (0, -.17, 1.07), (0, -.26, 1.05)], .021, p, 10, codo=.07); M.esfera((0, -.24, 1.05), .036, p, 12); M.tubo([(0, -.27, 1.05), (0, -.33, 1.02), (0, -.34, .97)], .013, "plastico_negro", 8); [M.esfera((s * .033, -.25, 1.06), .006, "plastico_negro", 6) for s in (-1, 1)]
def pelota(M, r=.11):
    """Pelota de futbol gastada."""
    M.esfera((0, 0, r - .008), r, "plastico_blanco", 22); g = (1 + 5 ** .5) / 2; I = [_u(v) for v in [(0, s, t * g) for s in (-1, 1) for t in (-1, 1)] + [(s, t * g, 0) for s in (-1, 1) for t in (-1, 1)] + [(t * g, 0, s) for s in (-1, 1) for t in (-1, 1)]]
    if M.q < 2:
        for v in I: F, _ = C._marco((0, 0, 0), v, (0, 0, 1) if abs(v[2]) < .9 else (0, 1, 0)); M.poli3([V3(0, 0, r - .008) + _u(v + (F[:3, 0] * math.cos(t) + F[:3, 1] * math.sin(t)) * .34) * (r + .0012) for t in np.arange(5) * TAU / 5], "plastico_negro")
    M.calco("polvo_rojo", (0, -r - .001, r * .8), NF, .12, sep=.004)
def regador(M):
    """Aspersor de pie con el tacho de agua alrededor del pasto mojado."""
    M.torno([(0, 0), (.13, 0), (.135, .015), (.05, .03), (.02, .04), (.02, .06), (0, .06)], "plastico_viejo_verde", 20); M.barra((-.16, 0, .07), (.16, 0, .07), .008, "laton", 8); M.barra((0, -.16, .07), (0, .16, .07), .008, "laton", 8); M.cil((0, 0, .05), (0, 0, .09), .016, "laton", 10); M.tubo([(.13, .02, .015), (.4, .1, .012), (.8, -.05, .012), (1.4, .1, .012), (2.2, 0, .012)], .0125, "plastico_viejo_verde", 6, codo=.1)
def pileta_casa(M):
    """Pileta de material de 8 x 4 m con vereda de losetas, trampolin y escalerita; para los fondos de los vecinos."""
    a, b = 4.0, 2.0; k = 8 if M.q == 0 else 4; r = 1.0; P = [p for c, a0 in (((a - r, b - r), 0), ((-a + r, b - r), 90), ((-a + r, -b + r), 180), ((a - r, -b + r), 270)) for p in curvita(c, r, a0, a0 + 90, k)]; O = [(-a - 1.3, -b - 1.2), (a + 2.0, -b - 1.2), (a + 2.0, b + 1.2), (-a - 1.3, b + 1.2)]; M.losa(O, -.1, .10, "hormigon_losas", "hormigon", agujeros=[P[::-1]], tapas="+"); L = list(zip(P, P[1:] + P[:1]))
    for p, q in L: n = V3(-(q[1] - p[1]), q[0] - p[0], 0); n = n if n @ V3(-(p[0]), -(p[1]), 0) > 0 else -n; M.cuad((*p, .02), (*q, .02), (*q, .15), (*p, .15), "azulejo", n=n); e = lambda v, d: V3(*v, 0) + _u(V3(-v[0] / a, -v[1] / b, 0)) * -d; M.cuad((*p, .15), (*q, .15), e(q, .3) + (0, 0, .15), e(p, .3) + (0, 0, .15), "hormigon_arido", n=(0, 0, 1), bd=.3); M.cuad(e(p, .3) + (0, 0, .15), e(q, .3) + (0, 0, .15), e(q, .3) + (0, 0, .1), e(p, .3) + (0, 0, .1), "hormigon_arido", n=-n)
    M._poli([(x * .999, y * .999) for x, y in P], .055, 1, "agua_pileta"); M._poli([(x * .999, y * .999) for x, y in P], .02, 1, "fondo_pileta"); [M.tubo([(x, b + .35, .1), (x, b + .3, .75), (x, b - .1, .7), (x, b - .14, .0)], .02, "acero", 8, codo=.12) for x in (-2.7, -2.2)]; M.caja((a + .1, -.2, .42), (a + 1.9, .2, .47), "madera_azul", ch=.01); M.caja((a - .6, -.2, .42), (a + .1, .2, .47), "madera_azul", ch=.01); [M.caja((a + x, -.25, .1), (a + x + .1, .25, .42), "galvanizado") for x in (.5, 1.6)]
    with M.hasta(1): silla_jardin(M, (-a - .7, 1.8, .1), 60); silla_jardin(M, (-a - .8, .6, .1), 100); M.toro((1.4, .5, .1), .4, .11, "plastico_rosa", 24, 10); [follaje(M, (M.rnd.uniform(-3, 3), M.rnd.uniform(-1.5, 1.5), .06), "rama", .16, 1, "hojas_roble", 1.5) for _ in range(12)]
    M.calco("humedad_0", (a + 1.0, -2.0, .1), (0, 0, 1), 1.2, sep=.006); M.calco("humedad_1", (-1.0, -b - .75, .1), (0, 0, 1), 1.1, sep=.006); M.col((O[0][0], O[0][1], -.1), (O[2][0], -b, .12)); M.col((O[0][0], b, -.1), (O[2][0], O[2][1], .12)); M.col((O[0][0], -b, -.1), (-a, b, .12)); M.col((a, -b, -.1), (O[2][0], b, .12))
def monticulo(M):
    """Monton de tierra del descampado, con huellas de bici, yuyos y un tablon de rampa."""
    import random; R = random.Random(5); n, k = (22, 9) if M.q == 0 else (12, 5) if M.q == 1 else (8, 3); H = lambda x, y: 1.35 * math.exp(-((x / 1.7) ** 2 + (y / 1.35) ** 2)) + .75 * math.exp(-(((x - 2.1) / 1.1) ** 2 + ((y - .5) / 1.0) ** 2)) + .06 * math.sin(3.1 * x + 1) * math.sin(2.7 * y) * math.exp(-(x * x + y * y) / 9); f = lambda i, j: (lambda t, r: (4.2 * r * math.cos(t) + .5, 3.1 * r * math.sin(t)))(TAU * i / n, (j / k) ** .8)
    M.loft([[(lambda x, y: (x, y, H(x, y) - .05 * (j == k)))(*f(i, j)) for i in range(n)] for j in range(k + 1)][::-1], "tierra", liso=70, bd=0)
    with M.en((-2.35, 0, .0), ry=-24): M.caja((-.1, -.2, .02), (1.7, .2, .06), "contrachapado", bd=.7)
    [follaje(M, (x, y, H(x, y) - .02), c, .4, 5, "pasto_hoja", .6) for x, y, c in [(R.uniform(-2.6, 3.4), R.uniform(-2, 2), R.choice(("mata", "yuyo", "mata_seca"))) for _ in range(26)]]; M.col((-1.2, -.9, 0), (1.2, .9, .9)); M.col((1.4, -.2, 0), (2.8, 1.2, .5))
def cartel_alto(M):
    """Senal de alto con el poste torcido."""
    with M.en(ry=2): M.caja((-.03, -.01, -.3), (.03, .012, 2.25), "galvanizado", bd=.4); P = [(.38 * math.cos((i + .5) * TAU / 8), 2.2 + .38 * math.sin((i + .5) * TAU / 8)) for i in range(8)]; M.poli3([(x, -.024, z) for x, z in P], "plastico_blanco"); M.poli3([(x, -.012, z) for x, z in P[::-1]], "galvanizado"); M.poli3([(x * .94, -.0245, 2.2 + (z - 2.2) * .94) for x, z in P], "pintura_roja", .15); [M.cuad((*p[:1], -.024, p[1]), (*q[:1], -.024, q[1]), (*q[:1], -.012, q[1]), (*p[:1], -.012, p[1]), "galvanizado", n=(p[0] + q[0], 0, p[1] + q[1] - 4.4)) for p, q in zip(P, P[1:] + P[:1])]; C.letras(M, "ALTO", (0, -.0246, 2.2), NF, .24, "pintura_blanca", .003, ancho=.6); M.calco("peg_marte", (.2, -.027, 1.98), NF, .08, 12, sep=.004); M.calco("oxido_chorreado_0", (-.14, -.027, 2.05), NF, .25, sep=.004)
    pastito(M, (-.1, -.1, 0), (.1, .1, 0), 6, .2, .08); M.col((-.05, -.05, 0), (.05, .05, 2.6))
# ================================================================= autos
def cabina_auto(M, m, W, z, y, wx, mv="vidrio_oscuro", parante=None):
    """Habitaculo: volumen de vidrio con techo y parantes. z = (cintura, techo), y = (parabrisas abajo, arriba, luneta arriba, abajo), wx = medio ancho abajo y arriba."""
    zc, zt = z; A = lambda q: (q - zc) / (zt - zc); yf = lambda q: mezcla(y[0], y[1], A(q)); yb = lambda q: mezcla(y[3], y[2], A(q)); w = lambda q: mezcla(wx[0], wx[1], A(q)); an = lambda q, d=0: [(-w(q) + d, yf(q) + d, q), (w(q) - d, yf(q) + d, q), (w(q) - d, yb(q) - d, q), (-w(q) + d, yb(q) - d, q)]; K = lambda q, a=.12: [p for (x0, y0, _), (sx, sy) in zip(an(q), ((-1, -1), (1, -1), (1, 1), (-1, 1))) for p in ([(x0, y0 + a, q), (x0 + a, y0, q)] if (sx, sy) == (-1, -1) else [(x0 - a, y0, q), (x0, y0 + a, q)] if (sx, sy) == (1, -1) else [(x0, y0 - a, q), (x0 - a, y0, q)] if (sx, sy) == (1, 1) else [(x0 + a, y0, q), (x0, y0 - a, q)])]
    M.loft([an(zc - .02, .015), an(zt, .02)], mv, liso=0, bd=0); T0 = K(zt - .035, .05); T1 = [(px * .985, (py - (y[1] + y[2]) / 2) * .99 + (y[1] + y[2]) / 2, zt + .012) for px, py, _ in K(zt, .1)]; T2 = [(px * .8, (py - (y[1] + y[2]) / 2) * .84 + (y[1] + y[2]) / 2, zt + .045) for px, py, _ in K(zt, .14)]; M.loft([T0, T1, T2], m, tapas=(False, True), liso=60, bd=.35); a, b = an(zc - .01), an(zt)
    for k in range(4): M.viga(a[k], b[k], .06, .06, parante or m, (0, 1, 0), False)
    for s in (0, 1): p, q, r, t = V3(*a[s]), V3(*b[s]), V3(*a[3 - s]), V3(*b[3 - s]); [M.viga(p + (r - p) * f0, q + (t - q) * f1, .05, e, parante or m, (0, 1, 0), False) for f0, f1, e in ((.50, .46, .07),)]
    [M.viga(V3(*a[k]) + (0, 0, .015), V3(*a[(k + 1) % 4]) + (0, 0, .015), .04, .03, "goma", UP, False) for k in range(4)]; return a, b
def auto_viejo(M, m="pintura_celeste", puerta_m="pintura_gris", num=407, tapas=(1, 1, 0, 1)):
    """Sedan ochentoso de 4,7 m, frente -Y: pintura quemada por el sol, una puerta de otro auto y una taza menos."""
    W = .87; cr = "aluminio"; P = lambda w, zb, zt, c=.02, zm=.66: [(0, zb), (w - .10, zb), (w - .02, zb + .07), (w + .012, zm - .10), (w + .012, zm), (w, zm + .03), (w - .02, zt - .05), (w - .08, zt), (0, zt + c)]
    carroceria(M, [(-2.33, P(W - .07, .44, .74)), (-2.28, P(W - .02, .38, .82)), (-1.9, P(W, .32, .86)), (-1.05, P(W, .27, .92)), (-.8, P(W, .27, .94, .0)), (1.3, P(W, .27, .95, .0)), (1.55, P(W, .28, .95)), (2.1, P(W - .01, .34, .92)), (2.28, P(W - .03, .4, .88)), (2.33, P(W - .08, .46, .8))], m, [(-1.45, .31, .385, .78, .36), (1.32, .31, .385, .78, .36)]); cabina_auto(M, m, W, (.93, 1.385), (-.92, -.22, .72, 1.42), (W - .06, W - .24))
    M.caja((-.78, -2.352, .52), (.78, -2.31, .74), "pintura_negra", ch=.01); [M.caja((-.42, -2.362, .54 + i * .035), (.42, -2.35, .554 + i * .035), cr) for i in range(6)]; M.caja((-.44, -2.366, .53), (.44, -2.35, .54), cr); M.caja((-.44, -2.366, .735), (.44, -2.35, .748), cr)
    for s in (-1, 1): M.caja((s * .47, -2.364, .55), (s * .70, -2.34, .72), cr, ch=.01); M.caja((s * .485, -2.37, .565), (s * .685, -2.36, .705), "plastico_blanco" if s > 0 else "vidrio", ch=.004); M.caja((s * .715, -2.36, .55), (s * .835, -2.24, .70), "plastico_naranja", ch=.01); M.caja((s * .42, 2.315, .60), (s * .80, 2.345, .78), "plastico_rojo", ch=.01); M.caja((s * .42, 2.346, .60), (s * .52, 2.35, .78), "plastico_blanco"); [M.caja((s * .42, 2.347, z_), (s * .80, 2.352, z_ + .008), cr) for z_ in (.655, .72)]
    with M.gasto(.9): M.caja((-.86, -2.46, .40), (.86, -2.34, .52), cr, ch=.03); M.caja((-.86, 2.34, .42), (.86, 2.45, .54), cr, ch=.03); [M.caja((s * .5 - .04, -2.475, .38), (s * .5 + .04, -2.45, .54), "goma", ch=.008) for s in (-1, 1)]
    M.caja((-.26, 2.348, .58), (.26, 2.356, .72), "pintura_blanca"); M.numero(num, (0, 2.3565, .65), NA, .085); M.caja((-.15, -2.47, .43), (.15, -2.461, .5), "pintura_blanca"); M.numero(num, (0, -2.4715, .465), NF, .05)
    for i, (y, s) in enumerate(((-1.45, -1), (-1.45, 1), (1.32, -1), (1.32, 1))):
        neumatico(M, (s * .76, y, .305), .305, .19, (s, 0, 0), llanta="acero_oscuro", n=26)
        if tapas[i]: M.torno([(.185, .0), (.17, .018), (.10, .024), (.09, .032), (0, .036)], cr, 24, c=(s * .815, y, .305), eje=(s, 0, 0), bd=.6)
    for s in (-1, 1):
        x = s * (W + .012); [M.caja((x - .003, y - .004, .33), (x + .003, y + .004, .93), "pintura_negra", bd=0) for y in (-.88, .16, 1.0)]; M.caja((x - .002, -.88, .33), (x + .003, 1.0, .337), "pintura_negra", bd=0); [M.caja((s * (W - .005) - .01, y, .80), (s * (W - .005) + .022, y + .14, .825), cr, ch=.004) for y in (-.05, .82)]; M.caja((x - .004, -1.02, .57), (x + .010, .93, .60), "goma"); M.caja((x - .004, 1.75, .57), (x + .006, 2.2, .60), "goma"); M.caja((x - .004, -2.2, .57), (x + .006, -1.86, .60), "goma"); M.caja((s * (W + .0), -.80, .96), (s * (W + .15), -.71, 1.07), "plastico_negro" if s > 0 else m, ch=.02); M.barra((s * (W - .08), -.74, .95), (s * (W + .03), -.75, 1.0), .012, "plastico_negro", 6)
        [M.calco(n, (x + s * .003, y, z), (s, 0, 0), h, g, sep=.004) for n, y, z, h, g in (("oxido_0", 1.05, .42, .22, 0), ("oxido_1", -1.0, .40, .2, 0), ("polvo_rojo", .4, .42, .4, 0), ("rasponazo_%d" % (s > 0), -.4, .7, .18, 6), ("oxido_0", 1.85, .5, .2, 0))]
    if puerta_m: x = W + .0135; M.caja((x - .002, -.87, .345), (x + .0015, .15, .62), puerta_m, bd=.3); M.cuad((x + .0015, -.87, .62), (x + .0015, .15, .62), (W + .0015, .15, .69), (W + .0015, -.87, .69), puerta_m, n=(1, 0, .2), bd=.3); M.cuad((W + .0015, -.87, .69), (W + .0015, .15, .69), (W - .0175, .15, .895), (W - .0175, -.87, .895), puerta_m, n=(1, 0, .1), bd=.3)
    [M.calco(n, (x, y, z), nr, h, g, sep=.007) for n, x, y, z, nr, h, g in (("saltado_1", .3, -1.6, .905, (0, -.05, 1), .7, 0), ("saltado_2", -.35, -1.25, .925, (0, -.05, 1), .6, 40), ("oxido_1", -.4, 1.95, .955, (0, .05, 1), .5, 0), ("oxido_0", .1, .3, 1.432, (0, 0, 1), .45, 0), ("saltado_0", -.2, .2, 1.432, (0, 0, 1), .5, 30), ("peg_cohete", -.55, 2.336, .84, (0, 1, .1), .09, 0), ("peg_club", .6, 2.34, .84, (0, 1, .1), .08, -8))]; M.tubo([(.62, -.95, .93), (.63, -.93, 1.5)], .003, "acero", 4); M.barra((-.55, 1.6, .24), (-.55, 2.42, .27), .022, "oxidado", 8); M.caja((-.6, -2.1, .2), (.6, 2.1, .32), "hollin"); [M.barra((x0, -.99, .955), (x0 + .5, -.75, 1.07), .006, "goma", 4) for x0 in (-.55, .02)]
    M.col((-W, -2.4, 0), (W, 2.4, .95)); M.col((-.7, -.9, .95), (.7, 1.4, 1.42))
def camioneta_vieja(M, m="pintura_musgo", m2="pintura_crema"):
    """Pick-up setentosa de dos tonos, baranda de madera y la caja llena de cosas; frente -Y, 5 m."""
    g = "pintura_gris_osc"; W = .93; cr = "aluminio"; P = lambda w, zb, zt, c=.03, zm=.84: [(0, zb), (w - .07, zb), (w, zb + .09), (w + .014, zm - .16), (w + .014, zm), (w, zm + .02), (w - .03, zt - .06), (w - .09, zt), (0, zt + c)]
    carroceria(M, [(-2.46, P(W - .05, .54, 1.0)), (-2.4, P(W - .01, .48, 1.06)), (-2.1, P(W, .46, 1.10)), (-1.2, P(W, .46, 1.14)), (-.95, P(W, .46, 1.15, .0)), (.42, P(W, .46, 1.15, .0)), (.48, P(W - .01, .46, 1.14, .0))], m, [(-1.6, .36, .46, .83, .40)]); carroceria(M, [(.52, P(W, .5, 1.12, .0)), (2.36, P(W, .5, 1.12, .0)), (2.42, P(W - .02, .52, 1.1, .0))], m, [(1.52, .36, .46, .83, .40)]); cabina_auto(M, m2, W, (1.14, 1.72), (-.95, -.42, .30, .42), (W - .06, W - .2), parante=m2)
    for s in (-1, 1): x = s * (W + .0145); M.caja((x - .002, -2.36, .70), (x + .002, -2.08, .845), m2, bd=.5); M.caja((x - .002, -1.12, .60), (x + .002, .46, .845), m2, bd=.5); M.caja((x - .002, .54, .70), (x + .002, 1.04, .845), m2, bd=.5); M.caja((x - .002, 2.0, .70), (x + .002, 2.36, .845), m2, bd=.5); [M.caja((x - .002, a_, z_), (x + .005, b_, z_ + .012), cr) for a_, b_ in ((-1.12, .46), (.54, 1.04), (2.0, 2.36), (-2.36, -2.08)) for z_ in (.845,)]; [M.caja((x - .002, y - .004, .5), (x + .004, y + .004, 1.13), "pintura_negra", bd=0) for y in (-.95, .25)]; M.caja((x - .004, .04, .93), (x + .016, .18, .96), cr, ch=.004); M.barra((s * .88, -.85, 1.15), (s * 1.1, -.9, 1.3), .01, cr, 6); M.caja((s * 1.03, -.93, 1.22), (s * 1.22, -.9, 1.42), cr, ch=.01); [M.calco(n, (x + s * .004, y, z), (s, 0, 0), h, sep=.004) for n, y, z, h in (("oxido_0", .38, .56, .26), ("oxido_1", -2.2, .62, .24), ("polvo_rojo", -.4, .58, .4), ("oxido_chorreado_0", 2.2, .75, .4), ("rasponazo_1", .8, .95, .2), ("oxido_0", 2.1, .62, .24))]
    with M.gasto(.6): M.caja((-.78, .6, 1.119), (.78, 2.32, 1.124), "oxidado", bd=0); [M.caja((s * .78 - (.0 if s > 0 else -.0), .54, 1.1), (s * (W + .005), 2.40, 1.16), m, ch=.012) for s in (-1, 1)]; M.caja((-W, .52, 1.1), (W, .61, 1.16), m, ch=.012); M.caja((-W, 2.33, 1.1), (W, 2.42, 1.16), m, ch=.012)
    for s in (-1, 1): [M.caja((s * (W - .06) - .02, y - .035, 1.12), (s * (W - .06) + .02, y + .035, 1.72), "madera_vieja", bd=.6) for y in (.66, 1.46, 2.26)]; [M.caja((s * (W - .085) - .012, .58, z), (s * (W - .085) + .012, 2.36, z + .1), "madera_vieja" if z < 1.5 else "cerca_gris", bd=.6) for z in (1.22, 1.4, 1.58)]
    M.caja((-.84, -2.5, .72), (.84, -2.44, .98), cr, ch=.012); [M.caja((-.5, -2.512, .745 + i * .045), (.5, -2.495, .765 + i * .045), "pintura_negra") for i in range(5)]
    for s in (-1, 1): M.cil((s * .66, -2.52, .85), (s * .66, -2.49, .85), .095, "vidrio" if s < 0 else "plastico_blanco", 20); M.toro((s * .66, -2.515, .85), .1, .012, cr, 22, 6, eje=(0, 1, 0)); M.caja((s * .46, -2.5, .62), (s * .62, -2.47, .68), "plastico_naranja", ch=.006); M.caja((s * .74, 2.41, .70), (s * .90, 2.445, .98), "plastico_rojo", ch=.008); M.caja((s * .74, 2.446, .78), (s * .90, 2.45, .84), "plastico_blanco")
    with M.gasto(.9): M.caja((-.95, -2.62, .46), (.95, -2.5, .64), cr, ch=.025); M.caja((-.92, 2.44, .5), (.92, 2.56, .64), "oxidado", ch=.02); M.barra((0, 2.52, .54), (0, 2.68, .54), .025, "acero", 8); M.esfera((0, 2.68, .6), .03, "acero", 10)
    M.caja((-.7, 2.42, .74), (.7, 2.432, 1.06), m2, ch=.004); C.letras(M, "TURBO", (0, 2.433, .9), NA, .13, "pintura_roja", .003, ancho=.8); M.caja((-.24, 2.562, .5), (.24, 2.568, .62), "pintura_blanca"); M.numero(385, (0, 2.5685, .56), NA, .08)
    for i, (y, s) in enumerate(((-1.6, -1), (-1.6, 1), (1.52, -1), (1.52, 1))): neumatico(M, (s * .81, y, .35), .35, .22, (s, 0, 0), llanta="pintura_blanca" if i != 2 else "oxidado", n=26); M.cil((s * .86, y, .35), (s * .925, y, .35), .055, cr, 12)
    [M.barra((-.7, y, .35), (.7, y, .35), .05, "oxidado", 8) for y in (-1.6, 1.52)]; [M.viga((x, -2.3, .43), (x, 2.4, .46), .08, .12, "hollin") for x in (-.42, .42)]; M.barra((.5, .4, .33), (.55, 2.5, .36), .03, "oxidado", 8); M.caja((-.4, -2.2, .3), (.4, .5, .48), "hollin")
    [M.barra((x, -.99, 1.165), (x + .42, -.82, 1.33), .007, "goma", 4) for x in (-.62, .0)]; M.toro((-.36, -.46, 1.3), .18, .013, "plastico_negro", 14, 5, eje=(0, .8, .6))
    with M.hasta(1):   # carga: cortadora, ramas, ruedas, tachos
        [neumatico(M, (.45, 2.0, 1.22 + i * .19), .31, .18) for i in range(2)]; [M.caja((-.72 + i * .16, .64, 1.13 + .02 * i), (-.60 + i * .16, 2.9, 1.17 + .02 * i), "madera" if i == 1 else "madera_vieja") for i in range(3)]; C.trapo(M, (.35, 1.1, 1.13), (.9, .8), .42, 20, "nylon_azul"); M.torno([(0, 0), (.13, 0), (.15, .3), (.14, .3), (.12, .01), (0, .01)], "plastico_blanco", 18, c=(-.1, 1.0, 1.24)); M.tubo([(-.2, 1.9, 1.16), (0, 2.1, 1.3), (.1, 2.3, 1.5)], .02, "corteza2", 5); follaje(M, (0, 2.0, 1.2), "rama", .8, 7, "hojas_roble", 1.2)
    [M.calco(n, (x, y, z), nr, h, g, sep=.007) for n, x, y, z, nr, h, g in (("saltado_1", .25, -1.7, 1.155, (0, -.04, 1), .7, 0), ("oxido_0", -.4, -1.4, 1.165, (0, -.04, 1), .6, 0), ("oxido_1", .1, -.05, 1.768, (0, 0, 1), .6, 0), ("peg_marte", -.45, 2.434, .98, NA, .1, 5), ("peg_calavera", .5, 2.434, .82, NA, .1, -9))]
    M.col((-.95, -2.55, 0), (.95, .5, 1.15)); M.col((-.82, -.95, 1.15), (.82, .42, 1.77)); M.col((-.95, .5, 0), (.95, 2.5, 1.7))
# ================================================================= tendido electrico
CABLES = ((-1.05, 10.18, .55), (.35, 10.18, .6), (1.05, 10.18, .55), (.14, 8.7, .5), (.17, 6.5, .65), (.17, 6.15, .8))   # y, z en el poste, flecha
def poste_luz(M, trafo=True, luz=True):
    """Poste de madera de 10,6 m; la linea corre a lo largo de X y el brazo de la luz sale hacia -Y."""
    m = "madera_vieja"; M.cil((0, 0, -.4), (.05, .02, 10.6), .155, m, 12, r1=.105, cortes=[.05, .1, .3, .6]); M.cil((.05, .02, 10.6), (.05, .02, 10.64), .105, m, 12, r1=.02); M.viga((.13, -1.25, 9.98), (.13, 1.25, 10.0), .09, .11, m, UP, bd=.6); [M.viga((.10, s * .72, 9.95), (.12, s * .05, 9.35), .012, .04, "oxidado", (1, 0, 0)) for s in (-1, 1)]
    for y, z, _ in CABLES[:3]: M.cil((.13, y, 10.05), (.13, y, 10.09), .012, "galvanizado", 6); M.torno([(.022, 0), (.045, .01), (.05, .03), (.03, .045), (.045, .06), (.045, .08), (.02, .1), (0, .1)], "azulejo", 12, c=(.13, y, 10.08))
    M.caja((-.03, .1, 8.62), (.1, .2, 8.78), "galvanizado"); M.caja((-.05, .1, 6.08), (.11, .19, 6.56), "galvanizado", ch=.01); M.caja((-.28, .15, 6.2), (-.12, .27, 6.55), "pintura_gris", ch=.01)
    if trafo: M.torno([(0, 0), (.2, .0), (.22, .02), (.22, .82), (.235, .83), (.235, .87), (.12, .93), (0, .94)], "pintura_gris", 20, c=(0, -.42, 8.1)); M.caja((-.05, -.25, 8.3), (.05, -.1, 8.4), "galvanizado"); M.caja((-.05, -.25, 8.75), (.05, -.1, 8.85), "galvanizado"); M.torno([(.03, 0), (.055, .03), (.03, .06), (.055, .09), (.03, .12), (.05, .15), (.015, .2), (0, .2)], "ladrillo_refractario", 10, c=(0, -.42, 9.02)); M.tubo([(0, -.42, 9.22), (.05, -.6, 9.5), (.13, -1.05, 10.18)], .006, "plastico_negro", 4); [M.tubo([(x, -.3, 8.9), (x * 1.2, -.1, 9.05), (.05, .14, 8.72)], .008, "plastico_negro", 4) for x in (-.08, 0, .08)]; M.numero(25, (0, -.641, 8.55), NF, .16); M.calco("oxido_chorreado_0", (.12, -.61, 8.45), (.5, -1, 0), .5, sep=.03)
    if luz: M.tubo([(.02, -.1, 7.1), (.02, -.9, 7.55), (.02, -1.75, 7.6)], .024, "galvanizado", 8, codo=.3); S = lambda y, w, z0, z1: [(.02 - w, y, z0), (.02 + w, y, z0), (.02 + w * .8, y, z1), (.02 - w * .8, y, z1)]; M.loft([S(-1.7, .05, 7.57, 7.64), S(-1.85, .11, 7.55, 7.67), S(-2.25, .12, 7.55, 7.67), S(-2.42, .06, 7.56, 7.63)][::-1], "pintura_gris", liso=30, tapas=(True, True), bd=.4); M.cuad((-.07, -2.3, 7.545), (.11, -2.3, 7.545), (.11, -1.9, 7.545), (-.07, -1.9, 7.545), "luz_calida", n=(0, 0, -1)); M.luz((.02, -2.1, 7.5), (0, 0, -1), .62)
    [M.barra((.155 * math.cos(t), .155 * math.sin(t), z), (.28 * math.cos(t), .28 * math.sin(t), z), .009, "oxidado", 5) for t, z in ((2.2, 3.0), (5.3, 3.4), (2.2, 3.8), (5.3, 4.2), (2.2, 4.6), (5.3, 5.0))]; M.barra((-.14, .06, .0), (-.1, .06, 9.3), .005, "cobre", 4); M.caja((-.16, .045, 0), (-.13, .075, 2.4), "plastico_gris")
    M.calco("peg_rayo", (0, -.158, 1.7), NF, .16, sep=.01); M.numero(218, (0, -.156, 2.3), NF, .07, sep=.01); [M.caja((x - .1, -.165, z - .14), (x + .1, -.16, z + .14), "papel", bd=0) for x, z in ((.0, 1.35),)]; M.calco("marcador_3", (0, -.166, 1.35), NF, .16); [M.cil((M.rnd.uniform(-.1, .1), -.15, z), (M.rnd.uniform(-.1, .1), -.17, z), .004, "oxidado", 4) for z in (1.2, 1.5, 1.85, 1.95, 2.05)]
    pastito(M, (-.2, -.2, 0), (.2, .2, 0), 12, .24, .12); M.col((-.17, -.17, 0), (.17, .17, 10.5))
def cables_tramo(M, L=39.0):
    """Vano de cables entre dos postes separados 39 m a lo largo de X (origen en el medio, a nivel del suelo)."""
    for i, (y, z, f) in enumerate(CABLES): n = 16 if M.q == 0 else 8 if M.q == 1 else 5; M.tubo([(-L / 2 + .1 + L * k / n, y, z - f * (1 - (2 * k / n - 1) ** 2)) for k in range(n + 1)], (.0065, .0065, .0065, .012, .02, .026)[i] * (1, 1.5, 2)[M.q], "plastico_negro", (5, 4, 3)[M.q], tapas=False, bd=0)
    with M.hasta(1): z = lambda x, zz, f: zz - f * (1 - (2 * x / L) ** 2); M.cil((3.2, .17, z(3.2, 6.15, .8) - .07), (3.8, .17, z(3.8, 6.15, .8) - .07), .055, "plastico_negro", 8); M.tubo([(-6, .17, z(-6, 6.15, .8)), (-6.1, .17, 5.26), (-6.0, .2, 5.17)], .004, "cuerda", 4); [M.caja((-6.1 + s * .06 - .05, .16 + s * .05, 5.03 - s * .03), (-6.1 + s * .06 + .16, .16 + s * .05 + .08, 5.13 - s * .03), "tela_gris" if s > 0 else "algodon_bordo", ch=.02) for s in (-1, 1)]
def bajada_casa(M, L=18.8, z1=4.55, p=(0, 0, 6.4)):
    """Acometida: de un poste (origen, z 6,4) al mastil del medidor de una casa (L metros hacia +X, a la altura z1)."""
    q = (L, 0, z1)
    M.tubo(curva_cable(p, q, .7, 14 if M.q == 0 else 6), .011, "plastico_negro", 5 if M.q == 0 else 3, tapas=False, bd=0); M.tubo(curva_cable(V3(*p) - (0, 0, .25), V3(*q) - (0, 0, .5), .9, 14 if M.q == 0 else 6), .006, "plastico_negro", 4 if M.q == 0 else 3, tapas=False, bd=0)

MODELOS = [
    Modelo("casa_a", casa_a, 1.6, (.32, 1.3), muestras=40),
    Modelo("casa_b", casa_b, 1.6, (.32, 1.3), muestras=40, semilla=11),
    Modelo("casa_c", casa_c, 1.6, (.32, 1.3), muestras=40, semilla=12),
    Modelo("casa_d", casa_d, 1.6, (.32, 1.3), muestras=40, semilla=13),
    Modelo("casa_e", lambda M: casa_b(M, "estuco_celeste", "tejas_grises", "pintura_blanca", 1405, False), 1.6, (.32, 1.3), muestras=40, semilla=21),
    Modelo("casa_f", lambda M: casa_c(M, "revestimiento_crema", "tejas", "madera_verde", "bloque_casa", 1430), 1.6, (.32, 1.3), muestras=40, semilla=22),
    Modelo("casa_g", lambda M: casa_d(M, "estuco_amarillo", "tejas_marrones", False, 1434), 1.6, (.32, 1.3), muestras=40, semilla=23),
    *[Modelo(n, f, .7, (.05, .25), muestras=32, semilla=31 + i) for i, (n, f) in enumerate((("cerco_tramo", cerco_tramo), ("cerco_tramo_b", cerco_tramo_b), ("cerco_poste", cerco_poste), ("cerco_puerta", cerco_puerta), ("cerco_largo", cerco_largo)))],
    *[Modelo(n, f, .5, (.05, .4), muestras=24, semilla=41 + i) for i, (n, f) in enumerate((("calle_tramo", calle_tramo), ("calle_tramo_b", calle_tramo_b), ("calle_cruce", calle_cruce), ("calle_fondo", calle_fondo), ("vereda", vereda), ("vereda_esquina", vereda_esquina), ("entrada_auto", entrada_auto)))],
    Modelo("galpon_chapa", galpon_chapa, .8, (.1, .4), muestras=32, semilla=51), Modelo("invernadero_patio", invernadero, .8, (.1, .4), muestras=32, semilla=52),
    *[Modelo(n, f, .35, (.02, .12), muestras=32, semilla=61 + i) for i, (n, f) in enumerate((("parrilla", parrilla), ("mesa_picnic", mesa_picnic), ("silla_plegable", silla_plegable), ("silla_plegable_b", lambda M: silla_plegable(M, "plastico_viejo_naranja", "plastico_viejo_amarillo")), ("silla_jardin", lambda M: silla_jardin(M, (0, 0, 0))), ("tendedero", tendedero), ("manguera_rollo", manguera_rollo), ("tacho_basura", tacho_basura), ("tacho_basura_b", lambda M: tacho_basura(M, "plastico_viejo_gris")), ("bicicleta", bicicleta), ("cama_elastica", cama_elastica), ("pileta_inflable", pileta_inflable), ("cucha", cucha), ("buzon", buzon), ("buzon_b", lambda M: buzon(M, 1422, "pintura_blanca")), ("hidrante", hidrante), ("banco_exterior", banco_exterior), ("carretilla", carretilla), ("aro_basquet", aro_basquet), ("arco_futbol", arco_futbol), ("flamenco", flamenco), ("cartel_alto", cartel_alto), ("cartel_prohibido", cartel_prohibido), ("cartel_calle", cartel_calle)))],
    *[Modelo(n, f, .15, (.008, .05), muestras=32, semilla=91 + i, lod=1) for i, (n, f) in enumerate((("cubo_agua", cubo_agua), ("caja_herramientas", caja_herramientas), ("inflador", inflador), ("pelota", pelota), ("regador", regador)))],
    Modelo("pileta_casa", pileta_casa, .8, (.1, .4), muestras=24, semilla=101), Modelo("monticulo", monticulo, .8, (.1, .4), muestras=24, semilla=102),
    Modelo("auto_viejo", auto_viejo, .6, (.03, .2), muestras=32, semilla=111), Modelo("auto_viejo_b", lambda M: auto_viejo(M, "pintura_bordo", None, 522, (1, 1, 1, 1)), .6, (.03, .2), muestras=32, semilla=112), Modelo("auto_viejo_c", lambda M: auto_viejo(M, "pintura_arena", "pintura_blanca", 361, (0, 1, 1, 0)), .6, (.03, .2), muestras=32, semilla=113), Modelo("camioneta_vieja", camioneta_vieja, .6, (.03, .2), muestras=32, semilla=114),
    Modelo("poste_luz", poste_luz, .4, (.03, .3), muestras=24, semilla=121), Modelo("poste_luz_b", lambda M: poste_luz(M, False), .4, (.03, .3), muestras=24, semilla=122), Modelo("cables_tramo", cables_tramo, .2, (.0, .0), muestras=8, semilla=123), Modelo("bajada_casa", bajada_casa, .2, (.0, .0), muestras=8, semilla=124), Modelo("bajada_casa_b", lambda M: bajada_casa(M, 23.3, 4.45), .2, (.0, .0), muestras=8, semilla=125), Modelo("bajada_casa_c", lambda M: bajada_casa(M, 19.8, 4.85), .2, (.0, .0), muestras=8, semilla=126),
]

def main():
    a = sys.argv[1:]
    if a and a[0] == "solo":
        limpiar(); t0 = time.time(); D = {m.n: m for m in MODELOS}; B.exportar(os.path.relpath(os.path.join(os.environ.get("PRUEBA", C.TMP), "barrio_prueba"), os.path.join(B.RAIZ, "datos", "modelos")), [D[n].pieza() for n in a[1:]]); print(f"total {time.time() - t0:.0f}s")
    else: principal("barrio", MODELOS)
if __name__ == "__main__": main()

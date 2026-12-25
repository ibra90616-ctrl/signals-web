"""Plataformas de lanzamiento, torres y mesas (paquete 'plataformas'). Usa la caja de herramientas de centro.py.

Medidas en metros reales, origen a nivel del terreno (z=0) y frente hacia -Y. La llama sale hacia -Y.
  plataforma_media  cubierta a 7 m con trinchera; enganche 'base' = centro de la cubierta
  mesa_media        mesa de 5 m para un cohete de 3,7 m (se escala en XY con el diametro); enganche 'arriba' = apoyo del cohete
  torre_*           torre de servicio de 9 x 9 m, tramos de 10 m; los brazos nacen en la bisagra y crecen hacia +X
  plataforma_grande monticulo de 130 x 110 m, cubierta a 12 m, trinchera pasante en Y (salida0 -Y, salida1 +Y); 'base' y 'torre' (-26, 0); la rampa baja hacia +X hasta x = 132
  mesa_grande       mesa abierta de 9 m para cohetes de 9 m (escala en XY con el diametro); 'arriba' y mordaza0..11 (malla mesa_grande__mordaza)
  captura_*         torre de captura de 12 x 12 m: tramos apilables de 12 m, cima, carro (brazo0/brazo1 = bisagras) y brazo de 24 m ('apoyo' = donde cuelga el cohete)
  erector           viga de 45 m; origen = pivote, gira sobre X y baja hacia +Y; 'cohete' = eje del cohete; va en el 'pivote' de erector_base; erector_gato y erector_vastago se orientan entre los enganches gato0/gato1 de las dos piezas
  plataforma_chica  losa de 8 x 8 m con deflector y riel; zona_aterrizaje: circulo de 80 m; barcaza: flotacion en z=0, cubierta en z=5, proa +X; las tres con 'base'
Uso: igual que centro.py (sin argumentos exporta todo; ver / foto / tris / ao).
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from centro import *
import centro as C

HP = 7.0                                # altura de la cubierta de la plataforma media
AC, AO_, GA = "acero_estructura", "acero_oscuro", "galvanizado"

def V(*a): return np.array(a, float)
def rejas(M, x0, y0, x1, y1, z, marco=AC, e=.05):
    """Piso de reja con marco perimetral (se ve a traves)."""
    M.plano("z", 1, z, x0, y0, x1, y1, "rejilla"); M.plano("z", -1, z - .03, x0, y0, x1, y1, "rejilla")
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))): M.caja((min(a[0], b[0]) - .02, min(a[1], b[1]) - .02, z - e), (max(a[0], b[0]) + .02, max(a[1], b[1]) + .02, z + .012), marco, sin="") if max(abs(a[0] - b[0]), abs(a[1] - b[1])) > .05 else None
def soporte(M, x, y, z, w, h, m=GA):
    """Caballete en H para canos: ancho w en Y."""
    for q in (-w / 2, w / 2): M.vigaI((x, y + q, z), (x, y + q, z + h), .14, .12, m, (1, 0, 0)); M.caja((x - .16, y + q - .16, z), (x + .16, y + q + .16, z + .03), AO_)
    M.vigaI((x, y - w / 2 - .15, z + h), (x, y + w / 2 + .15, z + h), .14, .12, m, tapas=True)
def mastil_luz(M, p, h, hacia, n=2, tam=.75, r=.13):
    """Poste con proyectores apuntando al cohete."""
    p = V(*p); M.caja(p - V(.45, .45, .02), p + V(.45, .45, .35), "hormigon", ch=.03); M.cil(p + V(0, 0, .3), p + V(0, 0, h), r, GA, 10, r1=r * .6); d = V(*hacia) - p - V(0, 0, h); f = C._u(np.cross(d, (0, 0, 1))); M.viga(p + V(0, 0, h) - f * n * tam * .62, p + V(0, 0, h) + f * n * tam * .62, .1, .1, GA)
    M.caja(p + V(-.18, -.32, 1.1), p + V(.18, -.1, 1.75), "pintura_gris", ch=.01)
    for i in range(n): reflector(M, p + V(0, 0, h + .45) + f * (i - (n - 1) / 2) * tam * 1.2, d, tam, luz=i == 0)
def rociador(M, p, d, r=.06, m="acero"):
    p = V(*p); d = C._u(d); M.cil(p, p + d * r * 3, r, m, 8); M.cil(p + d * r * 3, p + d * r * 5.5, r * .8, m, 8, r1=r * 1.7)

# ================================================================= plataforma media
def plataforma_media(M):
    H = HP; X, Y0, Y1, T, YT, S, YE = 26.0, -18.0, 29.0, 5.0, 5.0, 8.0, -40.0; hl, hq, ho = "hormigon_losas", "hormigon_quemado", "hormigon"
    # ---- cubierta: losas comunes afuera, hormigon refractario quemado alrededor de la boca
    M.plano("z", 1, H, -X, Y0, X, Y1, hl, 2.6, [(-10, -12, 10, 9), (-T, Y0, T, -12)]); M.plano("z", 1, H, -10, -12, 10, 9, hq, 1.7, [(-T, -12, T, YT)])
    M.col((-X, Y0, 0), (-T, Y1, H)); M.col((T, Y0, 0), (X, Y1, H)); M.col((-T, YT, 0), (T, Y1, H))
    # ---- taludes de losas y frente vertical
    for sg in (-1, 1):
        M.parche((sg * (X + S), Y0, 0), (sg * (X + S), Y1 + S, 0), (sg * X, Y1, H), (sg * X, Y0, H), hl, 2.6, n=(sg, 0, 1)); M.tri((sg * (X + S), Y0, 0), (sg * X, Y0, 0), (sg * X, Y0, H), ho, n=(0, -1, 0)); a, b = sorted((sg * (T + .9), sg * X)); M.plano("y", -1, Y0, a, 0, b, H, ho, 2.4)
        for x in ((10.2, 15.4, 20.6, 25.6) if sg < 0 else (10.2, 13.2, 22.8, 25.6)): M.poli3([(sg * x - .35, Y0, 0), (sg * x - .35, Y0 - 1.3, 0), (sg * x - .35, Y0 - .5, H - .9), (sg * x - .35, Y0, H - .5)][::-1], ho); M.poli3([(sg * x + .35, Y0, 0), (sg * x + .35, Y0 - 1.3, 0), (sg * x + .35, Y0 - .5, H - .9), (sg * x + .35, Y0, H - .5)], ho); M.cuad((sg * x - .35, Y0 - 1.3, 0), (sg * x + .35, Y0 - 1.3, 0), (sg * x + .35, Y0 - .5, H - .9), (sg * x - .35, Y0 - .5, H - .9), ho, n=(0, -1, .1)); M.cuad((sg * x - .35, Y0 - .5, H - .9), (sg * x + .35, Y0 - .5, H - .9), (sg * x + .35, Y0, H - .5), (sg * x - .35, Y0, H - .5), ho, n=(0, -1, 1))
        M.caja((sg * (T + .9), Y0 - .22, H - .42), (sg * X, Y0 + .2, H + .02), "hormigon_claro", paso=2.6)
    M.parche((-X - S, Y1 + S, 0), (X + S, Y1 + S, 0), (X, Y1, H), (-X, Y1, H), hl, 2.6, n=(0, 1, 1))
    # ---- cordon perimetral con chapa (se corta en la escalera y en la rampa)
    for a, b in (((-X, Y0), (-X + .4, -13.2)), ((-X, -11.4), (-X + .4, Y1)), ((X - .4, Y0), (X, 1.6)), ((X - .4, 15.4), (X, Y1)), ((-X, Y1 - .4), (X, Y1)), ((-X, Y0), (-T - .35, Y0 + .4)), ((T + .35, Y0), (X, Y0 + .4))): M.caja((*a, H), (*b, H + .32), "hormigon_claro", sin="z", paso=3.2)
    # ---- trinchera: muros, alas que bajan hacia afuera, piso y abanico quemado
    for sg in (-1, 1):
        i, e = sg * T, sg * (T + .9); M.plano("x", -sg, i, Y0, 0, YT, H, hq, 1.6); M.parche((i, YE, 0), (i, Y0, 0), (i, Y0, H), (i, YE, 1.3), hq, 1.8, n=(-sg, 0, 0)); M.parche((e, YE, 0), (e, Y0, 0), (e, Y0, H), (e, YE, 1.3), ho, 2.4, n=(sg, 0, 0)); M.parche((i, YE, 1.3), (e, YE, 1.3), (e, Y0, H), (i, Y0, H), "hormigon_claro", 2.4, n=(0, -.3, 1)); M.cuad((i, YE, 0), (e, YE, 0), (e, YE, 1.3), (i, YE, 1.3), ho, n=(0, -1, 0)); M.col((min(i, e), YE, 0), (max(i, e), Y0, 1.3))
        for y in (-23, -28.5, -34):  # costillas de las alas por fuera
            h = 1.3 + (H - 1.3) * (y - YE) / (Y0 - YE); M.poli3([(e, y - .3, 0), (e + sg * 1.4, y - .3, 0), (e + sg * .25, y - .3, h - .5), (e, y - .3, h - .3)][::sg], ho); M.poli3([(e, y + .3, 0), (e + sg * 1.4, y + .3, 0), (e + sg * .25, y + .3, h - .5), (e, y + .3, h - .3)][::-sg], ho); M.cuad((e + sg * 1.4, y - .3, 0), (e + sg * 1.4, y + .3, 0), (e + sg * .25, y + .3, h - .5), (e + sg * .25, y - .3, h - .5), ho, n=(sg, 0, .3)); M.cuad((e + sg * .25, y - .3, h - .5), (e + sg * .25, y + .3, h - .5), (e, y + .3, h - .3), (e, y - .3, h - .3), ho, n=(sg, 0, 1))
    M.plano("z", 1, .06, -T, YE, T, YT, hq, 1.8); M.parche((-T - .9, YE, .05), (T + .9, YE, .05), (15, YE - 24, .04), (-15, YE - 24, .04), hq, 2.6, n=(0, 0, 1))
    # ---- deflector curvo: chapas arriba, ladrillo refractario abajo
    n = 12; cur = lambda t: (YT - 9.6 * (1 - math.cos(t)), .08 + (H - .75) * (1 - math.sin(t))); secs = [[(x, *cur(math.pi / 2 * i / n)) for x in np.linspace(T, -T, 9)] for i in range(n + 1)]; M.loft(secs, "ladrillo_refractario", False, 40, mats=lambda i, j: AO_ if i < 5 else None, bd=.2)
    M.caja((-T, YT - .7, H - .85), (T, YT + .0, H - .55), AO_, sin="Y", ch=0); M.plano("y", -1, YT, -T, H - .75, T, H, hq, 1.6)
    with M.hasta(1):
        for j in range(1, 8):  # costuras y pernos de las chapas del deflector
            x = -T + 10 * j / 8; P = [V(x, *cur(math.pi / 2 * i / n)) for i in range(6)]
            for a, b in zip(P[:-1], P[1:]): M.viga(a + V(0, -.02, .02), b + V(0, -.02, .02), .12, .03, "oxidado", (0, -1, 1), False)
    # ---- colector de diluvio en los muros de la trinchera
    for sg in (-1, 1):
        x = sg * (T - .42); cano(M, [(x, Y0 + 1.2, H - 1.35), (x, YT - .6, H - 1.35)], .2, "pintura_roja", n=12, bridas=((0, .33), (0, .66)), pernos=8)
        for k in range(10): y = Y0 + 2.6 + k * 2.15; rociador(M, (x - sg * .16, y, H - 1.42), (-sg, 0, -.9), .05); M.caja((min(x, sg * T) - .02, y + .9, H - 1.45), (max(x, sg * T) + .02, y + 1.0, H - 1.25), AO_) if k % 2 else None
    # ---- marco de acero de la boca, rayas y barandas
    for sg in (-1, 1): a, b = sorted((sg * T, sg * (T + .35))); M.caja((a, Y0, H - .4), (b, YT + .35, H + .05), AO_, sin="z", bd=.7); peligro(M, (sg * (T + .72), Y0 + .7, H), (sg * (T + .72), YT + .7, H), .42, sep=.008); baranda(M, [(sg * (T + 1.25), Y0 + .5, H), (sg * (T + 1.25), -7.4, H)])
    M.caja((-T - .35, YT, H - .4), (T + .35, YT + .35, H + .05), AO_, sin="z", bd=.7); peligro(M, (-T - .5, YT + .72, H), (T + .5, YT + .72, H), .42, sep=.008)
    baranda(M, [(-T - 1.25, Y0 + .5, H), (-X + .7, Y0 + .5, H), (-X + .7, -13.2, H)]); baranda(M, [(-X + .7, -11.4, H), (-X + .7, 23.7, H)]); baranda(M, [(-X + .7, 27.8, H), (-X + .7, Y1 - .6, H), (X - .7, Y1 - .6, H), (X - .7, 15.6, H)]); baranda(M, [(X - .7, 1.4, H), (X - .7, Y0 + .5, H), (T + 1.25, Y0 + .5, H)])
    # ---- pintura del piso
    circulo(M, (0, 0), 15.6, .28, "linea_amarilla", H + .007, 84, (-68, 248)); linea(M, (10.5, 8.5), (X - .6, 8.5), .2, "linea_blanca", H + .007); linea(M, (-24.4, -16.2), (-7.6, -16.2), .15, "linea_amarilla", H + .007); linea(M, (7.6, -16.2), (24.4, -16.2), .15, "linea_amarilla", H + .007); linea(M, (-24.4, -16.2), (-24.4, 10), .15, "linea_amarilla", H + .007)
    M.calco("plataforma_1", (17.8, -6.0, H), (0, 0, 1), 2.6, 0, sep=.01); M.calco("no_pisar", (-8.2, 7.8, H), (0, 0, 1), .6, sep=.01); M.calco("plataforma_1", (18.0, Y0 - .02, 4.7), (0, -1, 0), 1.9); M.calco("velocidad_20", (X - 3, 6.2, H), (0, 0, 1), 1.6, 90, sep=.01)
    # ---- desagues con reja, tapas de inspeccion y juntas remendadas
    for sg in (-1, 1): a = sg * 12.3; rejas(M, a - .3, Y0 + 2.4, a + .3, 19.5, H + .015, AO_)
    for x, y, w, d in ((-18, -9, 2.2, 2.2), (16.5, 18, 2.6, 1.8), (-15.5, 3.5, 1.4, 1.4), (20.5, -12, 1.8, 1.8), (9, 19.5, 1.2, 1.2)):
        M.caja((x - w / 2, y - d / 2, H), (x + w / 2, y + d / 2, H + .03), "chapa_diamante", sin="z", bd=.6); [M.caja((x + q * w * .32 - .09, y - .02, H + .03), (x + q * w * .32 + .09, y + .02, H + .07), "acero") for q in (-1, 1)]
    for x, y, w, d, m in ((-21.5, -4.2, 3.1, 2.0, "asfalto_viejo"), (14.4, 3.0, 2.4, 1.5, "hormigon_claro"), (-13.8, 17.5, 1.8, 3.2, "hormigon_claro"), (21, 20.5, 2.6, 1.2, "asfalto_viejo")): M.caja((x, y, H), (x + w, y + d, H + .008), m, sin="zxXyY")
    # ---- rampa de acceso (+X)
    LR = 50.0; ya, yb = 2.0, 15.0; M.parche((X, ya, H), (X + LR, ya, .03), (X + LR, yb, .03), (X, yb, H), "asfalto_viejo", 2.6, n=(0, 0, 1))
    for y, o in ((ya, -1), (yb, 1)): M.parche((X, y, H), (X + LR, y, .03), (X + LR, y + o * .1, 0), (X, y + o * 8.2, 0), hl, 2.8, n=(0, o, 1)); baranda(M, [(X + .3, y - o * .35, H - .04), (X + LR - 1, y - o * .35, .17)], medios=1); M.parche((X, y - o * .75, H + .012), (X + LR, y - o * .75, .042), (X + LR, y - o * .9, .042), (X, y - o * .9, H + .012), "linea_amarilla", 5, n=(0, 0, 1))
    for i in range(25): M.col((X + 2 * i, ya, 0), (X + 2 * i + 2, yb, H - (i + .5) * 2 * H / LR))
    # ---- escalera lateral sobre el talud (-X), con apoyos
    with M.en((-X - 10.4, -12.3, 0), rz=-90): escalera(M, 1.4, H, 40, cada=1)
    # ---- locales tecnicos en el frente: puertas, rejas de ventilacion, faroles, tableros
    puerta(M, (-12.8, Y0, 0), w=1.0, cartel="personal", m="pintura_gris"); puerta(M, (-18, Y0, 0), w=1.2, dos=True, m="pintura_azul", antipanico=False); M.calco("casco_obligatorio", (-14.0, Y0 - .02, 1.7), (0, -1, 0), .5); M.calco("alto_voltaje", (-16.1, Y0 - .02, 1.7), (0, -1, 0), .5); M.calco("sector_a", (-12.8, Y0 - .02, 3.2), (0, -1, 0), .7)
    for x in (-23, 15.4, 20.6): M.caja((x - .9, Y0 - .06, 1.2), (x + .9, Y0, 2.6), "pintura_gris", ch=.01); [M.caja((x - .82, Y0 - .1, 1.28 + k * .15), (x + .82, Y0 - .05, 1.36 + k * .15), "pintura_gris_osc") for k in range(8 if M.q == 0 else 0)]
    for x in (-12.8, -18, 11.7): M.caja((x - .18, Y0 - .32, 3.9), (x + .18, Y0, 4.1), "pintura_gris_osc", ch=.02); M.caja((x - .15, Y0 - .3, 3.88), (x + .15, Y0 - .05, 3.9), "luz_calida", sin="Z"); M.luz((x, Y0 - .3, 3.86), (0, -.3, -1), .3) if x < 0 else None
    with M.en((-21, Y0 - .02, 0)): tablero(M, 1.0, 1.9, .45, puertas=1)
    for sg in (-1, 1): cano(M, [(sg * 7.4, Y0 - .3, H - .2), (sg * 7.4, Y0 - .3, .4), (sg * 7.4, Y0 - 2.2, .4), (sg * 9.0, Y0 - 3.4, .05)], .13, "oxidado", n=10, bridas=((0, .5),)); mancha(M, (sg * 9.4, Y0 - 3.9, .02), "humedad", 2.4)
    # ---- tendido de canos desde la granja de tanques (-X)
    TB = [(24.5, .32, "pintura_blanca", -1.0), (25.4, .23, "pintura_naranja", -.35), (26.1, .13, GA, .08), (26.5, .1, "acero", .38), (26.85, .075, "pintura_azul", .66), (27.2, .16, "pintura_verde", .98)]; h = .9
    for k, (y, r, m, xf) in enumerate(TB):
        P = [(-X - 22, y, h), (-X - S - .9, y, h), (-X - .7, y, H + h), (xf, y, H + h), (xf, 23.0, H + h)]; cano(M, P, r, m, codo=max(.6, r * 3), n=14 if r > .2 else 8, bridas=((0, .25), (0, .7), (2, .22), (2, .5), (2, .78)), pernos=8 if r > .12 else 0, mb="acero")
        if r > .12: valvula(M, (-19.6 + k * 1.1, y, H + h), r, m="acero" if k else "pintura_blanca", largo=2.0)
        for t in (.1, .4, .66, .9): x = mezcla(-X + .5, xf - 1.5, t); M.cil((x, y, H + h), (x + .35, y, H + h), r + .004, "linea_negra" if k % 2 else "pintura_azul", 14, tapas="")
    for i in range(7): soporte(M, -24.2 + i * 3.7, 25.8, H, 3.4, .5)
    for i in range(5): soporte(M, -X - S - 1.6 - i * 3.0, 25.8, 0, 3.4, .5)
    for i in range(3): t = (i + .5) / 3; x = mezcla(-X - S, -X, t); soporte(M, x, 25.8, H * t - .15, 3.4, .55)
    M.calco("lox", (-14.6, 24.5 - .325, H + .9), (0, -1, 0), .3); M.calco("rp1", (-11.2, 25.4 - .235, H + .9), (0, -1, 0), .22)
    bandeja(M, (-13.2, 22.3, H + .3), (-4.9, 22.3, H + .3), .6); bandeja(M, (4.9, 21.6, H + .3), (15.5, 21.6, H + .3), .5) if M.q < 2 else None
    cano(M, [(8.75, 2.2, H + .22), (11.3, 2.2, H + .3), (11.3, -11.5, H + .3), (X - .6, -11.5, H + .62), (X + S + .6, -11.5, .55), (X + S + 20, -11.5, .55)], .22, "pintura_roja", codo=.7, n=14, bridas=((1, .3), (1, .75), (2, .3), (2, .7), (4, .3), (4, .7)), pernos=8); valvula(M, (18.5, -11.5, H + .46), .22, m="pintura_roja", mv="pintura_negra"); M.calco("h2o", (21.6, -11.5 - .23, H + .55), (0, -1, 0), .22)
    for x in (13.4, 16.6, 20.6, 24): M.caja((x - .12, -11.75, H), (x + .12, -11.25, H + .16 + (x - 11) * .02), "hormigon_claro")
    for i in range(5): M.caja((X + S + 2 + i * 4, -11.8, 0), (X + S + 2.3 + i * 4, -11.2, .33), "hormigon_claro")
    # ---- equipos: tableros, tubos de gas, generador hidraulico, hidrantes, camaras
    for i, w in enumerate((1.0, 1.4, 1.0, .8, 1.4)):
        with M.en((-21.5 + i * 1.75, 21.2, H)): tablero(M, w, 2.0, .6, "pintura_gris" if i % 2 else "pintura_crema", puertas=2 if w > 1.2 else 1, cartel="alto_voltaje" if i % 2 == 0 else None)
    M.caja((-22.6, 21.0, H), (-13.4, 21.4, H + 2.6), "galvanizado", sin="z", bd=.3); M.caja((-22.8, 19.6, H + 2.55), (-13.2, 21.6, H + 2.68), "chapa_gris"); [M.cil((x, 19.75, H), (x, 19.75, H + 2.55), .05, GA, 8) for x in (-22.6, -18, -13.4)]
    with M.en((17.5, 20.6, H)):  # rack de nitrogeno
        for i in range(8):
            for j in range(2): garrafa(M, (-1.4 + i * .4, -.2 + j * .42, .1), "pintura_gris" if (i + j) % 5 else "pintura_verde", 1.5, .14)
        for x in (-1.75, 1.75): M.viga((x, -.55, 0), (x, -.55, 1.9), .08, .08, "pintura_amarilla"); M.viga((x, .55, 0), (x, .55, 1.9), .08, .08, "pintura_amarilla")
        for y in (-.55, .55):
            for z in (.55, 1.15, 1.9): M.viga((-1.75, y, z), (1.75, y, z), .05, .07, "pintura_amarilla")
        M.caja((-1.8, -.6, 0), (1.8, .6, .1), "pintura_amarilla"); M.calco("n2", (0, -.6, 1.55), (0, -1, 0), .3); M.tubo([(-1.7, .1, 1.72), (1.7, .1, 1.72)], .025, "cobre", 6)
    with M.en((21.2, -7.5, H)):  # central hidraulica
        M.caja((-1.1, -1.6, .15), (1.1, 1.6, 1.7), "pintura_naranja", ch=.04); M.caja((-1.2, -1.7, 0), (1.2, 1.7, .16), AO_); M.cil((-.3, -1.0, 1.7), (-.3, -1.0, 2.2), .14, "oxidado", 12); [M.caja((-1.13, -1.2 + k * .13, .5), (-1.09, -1.12 + k * .13, 1.4), "pintura_negra") for k in range(9)]; M.calco("alta_presion", (-1.105, .7, 1.2), (-1, 0, 0), .32); cano(M, [(-1.1, 1.2, .5), (-3.2, 1.2, .5), (-3.2, 5.8, .25), (-9.5, 5.8, .25)], .06, "acero", n=8, extremos=False); cano(M, [(-1.1, 1.0, .35), (-3.4, 1.0, .35), (-3.4, 5.55, .25), (-9.5, 5.55, .25)], .06, "acero", n=8, extremos=False)
    for x, y in ((-7.6, -15), (7.6, -15), (22.8, 17.5), (-23.2, 8.8)): M.cil((x, y, H), (x, y, H + .75), .11, "pintura_roja", 12); M.esfera((x, y, H + .75), .13, "pintura_roja", 12); M.cil((x - .24, y, H + .55), (x + .24, y, H + .55), .06, "pintura_roja", 10)
    for x, y in ((-13, -14.5), (13.6, -14.8), (-22.5, 3)):  # camaras blindadas sobre tripode
        d = C._u(V(-x, -y, 9)); p = V(x, y, H + 1.55); [M.barra(p - V(0, 0, .1), (x + .55 * math.cos(a), y + .55 * math.sin(a), H), .03, "pintura_amarilla", 6) for a in (.4, 2.5, 4.6)]; F, _ = C._marco(p, p + d)
        with M.en(M=F): M.caja((-.17, -.15, -.35), (.17, .17, .35), "pintura_blanca", ch=.03); M.cil((0, 0, .35), (0, 0, .42), .1, AO_, 14); M.cil((0, 0, .42), (0, 0, .425), .08, "vidrio_oscuro", 14)
    for x, y in ((-X + 1.6, Y0 + 1.6), (X - 1.6, Y0 + 1.6), (X - 1.6, Y1 - 1.8), (-X + 1.6, 19.4)): mastil_luz(M, (x, y, H), 11, (0, 0, H + 26))
    for y in (1.2, 15.8): bolardo(M, (X - 1.4, y, H)); bolardo(M, (X - 2.6, y, H))
    for p, z in (((9.5, -3.5), 0), ((-10.8, -7), 0), ((11.4, 10.6), 0)): cono(M, (*p, H))
    # ---- hollin, quemaduras, oxido y agua: la plataforma ya vio muchos lanzamientos
    R = M.rnd
    for k in range(26): a = R.uniform(0, TAU); r = R.uniform(8, 14); x, y = r * math.cos(a), r * math.sin(a) * .9; (abs(x) > T + 2.6 or y > YT + 2.6) and M.calco(("quemadura_0", "quemadura_1", "humedad_0", "quemadura_1")[k % 4], (x, y, H), (0, 0, 1), R.uniform(2.2, 4.6), R.uniform(0, 360), sep=.012 + k * .0004)
    for sg in (-1, 1):
        for k in range(6): a = R.uniform(3.4, 5.4); M.calco("hollin_%d" % (k % 2), (sg * (T + .37 + a / 2), Y0 + 1.6 + k * 4.1 + R.uniform(-.5, .5), H), (0, 0, 1), a, sg * -90, sep=.011 + k * .0005)
        for k in range(8): a = R.uniform(3, 4.6); M.calco("hollin_%d" % (k % 2), (sg * T, Y0 + 2 + k * 2.7, .07 + a / 2), (-sg, 0, 0), a, sep=.01 + k * .0005)
        for k in range(3): a = 3.3 - k * .5; M.calco("hollin_%d" % (k % 2), (sg * (T + .9 + a / 2), Y0, 1.5 + k * 1.9), (0, -1, 0), a, sg * -90, sep=.012 + k * .0006)
        for k in range(9): a = R.uniform(1.5, 2.9); x = sg * (7.6 + k * 2.05); M.calco(("negro_chorreado_0", "oxido_chorreado_1", "negro_chorreado_1")[k % 3], (x, Y0, H - .43 - a / 2), (0, -1, 0), a, sep=.008)
    for k in range(3): M.calco("hollin_%d" % (k % 2), (-3.4 + k * 3.4, YT + .37 + 2.0, H), (0, 0, 1), 4.0, 0, sep=.012 + k * .0006)
    for k in range(16): x, y = R.uniform(-24, 24), R.uniform(-15, 21); abs(x) > 8 and M.calco(("aceite_0", "aceite_1", "humedad_0", "oxido_0", "rasponazo_1", "salpicadura_blanca")[k % 6], (x, y, H), (0, 0, 1), R.uniform(.7, 1.9), R.uniform(0, 360), sep=.009 + k * .0003)
    M.eng("base", (0, 0, H)); M.eng("torre", (0, 18.5, H))

# ================================================================= mesa de lanzamiento (Ddef 3.7, alto 5)
def mesa_media(M):
    A, B_, z0, z1 = 6.4, 4.9, 3.45, 4.9; m = "pintura_gris"; R = 1.85
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * A, sy * B_; M.caja((x - .65, y - .65, .1), (x + .65, y + .65, z0), m, sin="zZ", paso=1.2, bd=.4); M.caja((x - 1.1, y - 1.1, 0), (x + 1.1, y + 1.1, .12), AO_, sin="z", bd=.6); M.col((x - .65, y - .65, 0), (x + .65, y + .65, z0))
            for k in range(8): a = k * TAU / 8 + .39; M.cil((x + .93 * math.cos(a) * 1.05, y + .93 * math.sin(a) * 1.05, .12), (x + .93 * math.cos(a) * 1.05, y + .93 * math.sin(a) * 1.05, .22), .055, "oxidado", 6)
            for g in (-1, 1): M.poli3([(x + g * .65, y - .03, .12), (x + g * 1.05, y - .03, .12), (x + g * .65, y - .03, 1.1)][::g], m); M.poli3([(x + g * .65, y + .03, .12), (x + g * 1.05, y + .03, .12), (x + g * .65, y + .03, 1.1)][::-g], m)
            M.viga((x - sx * .5, y, 1.7), (x - sx * 2.3, y, z0 + .1), .35, .35, m, (0, 1, 0)); M.viga((x, y - sy * .5, 1.9), (x, y - sy * 2.0, z0 + .1), .35, .35, m, (1, 0, 0)); M.calco("negro_chorreado_%d" % (sx > 0), (x, y - .652, z0 - .85), (0, -1, 0), 1.6); peligro(M, (x - .655, y, .4), (x - .655, y, 1.6), 1.1, (-1, 0, 0), .5)
    # vigas cajon del marco con rigidizadores, tapas de chapa y bajo quemado
    for sy in (-1, 1):
        M.caja((-A - 1.0, sy * B_ - .7, z0), (A + 1.0, sy * B_ + .7, z1), m, sin="zZ", paso=1.6, bd=.35); M.caja((-A - 1.05, sy * B_ - .78, z0 - .04), (A + 1.05, sy * B_ + .78, z0 + .03), AO_)
        with M.hasta(1): [M.caja((x - .02, sy * B_ - .78, z0), (x + .02, sy * B_ + .78, z1), m) for x in np.linspace(-A - .6, A + .6, 12)]
    for sx in (-1, 1): M.caja((sx * A - .7, -B_ + .7, z0), (sx * A + .7, B_ - .7, z1), m, sin="zZyY", paso=1.6, bd=.35); M.caja((sx * A - .78, -B_ + .7, z0 - .04), (sx * A + .78, B_ - .7, z0 + .03), AO_)
    M.plano("z", 1, z1 + .06, -A - 1.1, -B_ - .8, A + 1.1, B_ + .8, "chapa_diamante", 1.6, [(-A + .72, -B_ + .72, A - .72, B_ - .72)]); M.caja((-A - 1.1, -B_ - .8, z1), (A + 1.1, -B_ - .76, z1 + .06), AO_); M.caja((-A - 1.1, B_ + .76, z1), (A + 1.1, B_ + .8, z1 + .06), AO_); M.caja((-A - 1.1, -B_ - .8, z1), (-A - 1.06, B_ + .8, z1 + .06), AO_); M.caja((A + 1.06, -B_ - .8, z1), (A + 1.1, B_ + .8, z1 + .06), AO_)
    for a, b in (((-A - 1.1, -B_ - .8), (A + 1.1, -B_ + .72)), ((-A - 1.1, B_ - .72), (A + 1.1, B_ + .8)), ((-A - 1.1, -B_ + .72), (-A + .72, B_ - .72)), ((A - .72, -B_ + .72), (A + 1.1, B_ - .72))): M.col((*a, z0), (*b, z1 + .06))
    for s_ in (-1, 1): M.plano("y", -s_, s_ * (B_ - .72), -A + .72, z0, A - .72, z1 + .06, "hormigon_quemado" if False else AO_, 1.4); M.plano("x", -s_, s_ * (A - .72), -B_ + .72, z0, B_ - .72, z1 + .06, AO_, 1.4); peligro(M, (-A + .8, s_ * (B_ - .5), z1 + .06), (A - .8, s_ * (B_ - .5), z1 + .06), .3, sep=.006)
    # cuatro mensulas con las mordazas que retienen el cohete por el aro de la base
    for sx in (-1, 1):
        for sy in (-1, 1):
            a = math.atan2(sy * 1.42, sx * 1.20); x = sx * 1.20; ye = sy * (B_ - .7); yi = sy * 1.50
            M.poli3([(x - .34, ye, z1), (x - .34, yi, z1), (x - .34, yi, z1 - .55), (x - .34, ye, z0 + .1)][::-sy], m); M.poli3([(x + .34, ye, z1), (x + .34, yi, z1), (x + .34, yi, z1 - .55), (x + .34, ye, z0 + .1)][::sy], m); M.caja((x - .36, min(ye, yi), z1 - .02), (x + .36, max(ye, yi), z1 + .06), "chapa_diamante"); M.cuad((x - .34, yi, z1 - .55), (x + .34, yi, z1 - .55), (x + .34, ye, z0 + .1), (x - .34, ye, z0 + .1), AO_, n=(0, -sy * .3, -1)); M.cuad((x - .34, yi, z1 - .55), (x + .34, yi, z1 - .55), (x + .34, yi, z1), (x - .34, yi, z1), AO_, n=(0, -sy, 0))
            ca, sa = math.cos(a), math.sin(a); M.eng("mordaza%d" % ((sx > 0) * 2 + (sy > 0)), ((R + .23) * ca, (R + .23) * sa, z1 + .76), Quaternion((0, 0, 1), a))
            with M.en((R * ca, R * sa, z1 + .06), rz=math.degrees(a)):  # zapata, horquilla y cilindro hidraulico; el brazo que abre es otra malla
                M.caja((-.22, -.26, 0), (.55, .26, .04), "acero", bd=.8); M.caja((.16, -.22, .04), (.30, -.12, .85), "pintura_roja", ch=.02); M.caja((.16, .12, .04), (.30, .22, .85), "pintura_roja", ch=.02); M.cil((.62, 0, .10), (.36, 0, .72), .07, "pintura_naranja", 12); M.cil((.44, 0, .53), (.33, 0, .80), .035, "inox_pulido", 10); M.caja((.52, -.14, 0), (.74, .14, .2), AO_)
                M.tubo([(.64, .05, .2), (.9, .12, .1), (1.3, .15, .06)], .018, "goma", 6)
    # anillo de diluvio bajo el borde y rociadores
    z = z0 - .28; L = [(-A + .95, -B_ + .95), (A - .95, -B_ + .95), (A - .95, B_ - .95), (-A + .95, B_ - .95)]
    M.tubo([(*p, z) for p in L] + [(*L[0], z)], .13, "pintura_roja", 10, codo=.4)
    for (a, b), n in (((L[0], L[1]), 7), ((L[1], L[2]), 5), ((L[2], L[3]), 7), ((L[3], L[0]), 5)):
        for k in range(n): p = V(*L[0], 0) * 0 + V(*(np.array(a) + (np.array(b) - np.array(a)) * (k + .5) / n), z); rociador(M, p, (-p[0] * .4, -p[1] * .4, -.6), .045)
    M.tubo([(A - .95, 2.2, z), (A + 1.25, 2.2, z), (A + 1.25, 2.2, .22), (A + 2.35, 2.2, .22)], .13, "pintura_roja", 10, codo=.4); valvula(M, (A + 1.25, 2.2, 1.3), .13, (0, 0, 1), (1, 0, 0), "pintura_roja", "pintura_negra")
    # mastiles de servicio de cola con mangueras
    for sx in (-1, 1):
        x, y = sx * 2.9, B_ + .1
        with M.en((x, y, z1 + .06)):
            M.caja((-.45, -.4, 0), (.45, .4, .12), AO_); M.loft([[(-.34, -.28, .1), (.34, -.28, .1), (.34, .28, .1), (-.34, .28, .1)], [(-.30, -.55, 1.6), (.30, -.55, 1.6), (.30, .0, 1.6), (-.30, .0, 1.6)], [(-.22, -1.05, 3.2), (.22, -1.05, 3.2), (.22, -.62, 3.2), (-.22, -.62, 3.2)]], "pintura_blanca", tapas=(False, True), liso=20, bd=.5); M.calco("umbilical", (0, -.45, 1.15), (0, -1, .18), .1)
            for k, (r, mm) in enumerate(((.075, "goma"), (.055, "plastico_azul"), (.045, "plastico_naranja"))): q = (k - 1) * .15; M.tubo([(q, -.85, 3.15), (q, -1.45, 3.6), (q * .8 - sx * .75, -2.5, 3.3), (q * .5 - sx * 1.42, -3.45, 2.75)], r, mm, 8, codo=.6)
            with M.en((-sx * 1.55, -3.72, 2.75), rz=-sx * 45): M.caja((-.3, .0, -.32), (.3, .16, .32), "aluminio", ch=.03); M.caja((-.22, .16, -.24), (.22, .3, .24), "acero", ch=.02)
            [M.barra((q, .42, .1), (q, .0, 1.7), .04, "acero", 8) for q in (-.2, .2)]
    # escalera, barandas, luces y mugre
    with M.en((A + 1.75, -2.65, 0)): escalera(M, 1.0, z1 + .06, 20)
    M.caja((A + 1.1, 2.5, z1), (A + 2.3, 3.7, z1 + .06), "chapa_diamante"); M.col((A + 1.1, 2.5, z1 - .2), (A + 2.3, 3.7, z1 + .06))
    baranda(M, [(A + 1.05, -B_ - .75, z1 + .06), (-A - 1.05, -B_ - .75, z1 + .06), (-A - 1.05, B_ + .75, z1 + .06), (A + 1.05, B_ + .75, z1 + .06), (A + 1.05, 3.75, z1 + .06)]); baranda(M, [(A + 1.05, 2.45, z1 + .06), (A + 1.05, -B_ - .75, z1 + .06)])
    for sx in (-1, 1): reflector(M, (sx * (A + .4), -B_ - .3, z1 + .5), (-sx * 5, 4, 7), .45, luz=True)
    for k in range(18): a = M.rnd.uniform(0, TAU); s_ = M.rnd.choice((-1, 1)); M.calco(("hollin_0", "quemadura_0", "hollin_1", "quemadura_1")[k % 4], (M.rnd.uniform(-A, A), s_ * B_, z1 + .06), (0, 0, 1), 1.35, M.rnd.uniform(0, 360), sep=.007 + k * .0003)
    for s_ in (-1, 1):
        for k in range(6): x = -5.4 + k * 2.1; M.calco(("oxido_chorreado_%d" % (k % 3)) if k % 2 else "negro_chorreado_%d" % (k // 2 % 2), (x, s_ * (B_ + .702), z1 - .55), (0, s_, 0), .95)
    M.caja((2.75, -B_ - .81, 3.85), (4.45, -B_ - .78, 4.55), "pintura_amarilla", ch=.008); M.calco("precaucion", (3.6, -B_ - .81, 4.2), (0, -1, 0), .5); M.caja((-4.4, -B_ - .81, 3.85), (-2.8, -B_ - .78, 4.55), "pintura_roja", ch=.008); M.calco("peligro", (-3.6, -B_ - .81, 4.2), (0, -1, 0), .55)
    for sy in (-1, 1): [M.viga((sx * (A - .5), sy * B_, .5), (0, sy * B_, z0 - .05), .22, .22, m) for sx in (-1, 1)] if sy > 0 else None; M.eng("arriba", (0, 0, z1 + .1))

def mordaza(M):
    """Brazo de la mordaza: pivota en el origen sobre Y (giro positivo = abre hacia arriba y afuera). +X es radial hacia afuera."""
    P = [(-.28, -.28), (.05, -.15), (.11, .15), (-.05, .25), (-.30, -.14)]
    for y in (-.09, .09): M.poli3([(x, y, z) for x, z in (P if y < 0 else P[::-1])], "acero")
    for (a, b), (c, d) in zip(P, P[1:] + P[:1]): n = (d - b, 0, a - c); M.cuad((a, -.09, b), (a, .09, b), (c, .09, d), (c, -.09, d), "acero", n=n, bd=.8)
    M.cil((0, -.26, 0), (0, .26, 0), .06, "acero_oscuro", 12); M.caja((-.31, -.11, -.30), (-.27, .11, -.13), "laton", ch=.01); M.calco("no_tocar", (.0, -.0905, .03), (0, -1, 0), .09)
class ModeloEst(Modelo):
    """Modelo de largo variable: zf(z) -> zona de estirado (0 abajo, 1 arriba)."""
    def __init__(s, *a, largo=0.0, zf=None, **k): super().__init__(*a, **k); s.largo, s.zf = largo, zf
    def pieza(s, final=True, q=0):
        p = super().pieza(final, q); p.largo = s.largo
        for o in (p.o, p.calcos, *(p.lod_obj or ())):
            if o: B.zona(o, lambda x, y, z: s.zf(z))
        return p

# ================================================================= torre de servicio 9 x 9
def _nivel(M, z, esc=True, asc=True):
    """Piso de reja con huecos para la escalera y el ascensor, vigas perimetrales y barandas."""
    W = 4.2; m = AC
    for a, b in (((-W, -W), (W, -W)), ((W, -W), (W, W)), ((W, W), (-W, W)), ((-W, W), (-W, -W))): M.vigaI((*a, z - .25), (*b, z - .25), .5, .22, m)
    for x in (-1.4, 1.2): M.vigaI((x, -W, z - .2), (x, W, z - .2), .3, .14, m)
    for y in (-1.6, .6): M.vigaI((-W, y, z - .16), (W, y, z - .16), .22, .1, m)
    H = [(-4.0, .0, -1.5, 3.9)] if esc else []; H += [(1.4, 1.2, 3.9, 3.9)] if asc else []
    M.plano("z", 1, z, -W - .3, -W - .3, W + .3, W + .3, "rejilla", None, H); M.plano("z", -1, z - .04, -W - .3, -W - .3, W + .3, W + .3, "rejilla", None, H)
    for a, b in (((-W - .3, -W - .3), (W + .3, -W - .24)), ((-W - .3, W + .24), (W + .3, W + .3)), ((-W - .3, -W - .3), (-W - .24, W + .3)), ((W + .24, -W - .3), (W + .3, W + .3))): M.caja((*a, z - .07), (*b, z + .015), "pintura_amarilla", bd=.7)
    M.col((-W - .3, -W - .3, z - .3), (W + .3, 0, z)); M.col((-1.5, 0, z - .3), (1.4, W + .3, z)); M.col((1.4, 0, z - .3), (W + .3, 1.2, z))
def _tramo(M, L=10.0, z0=0.0, base=False):
    W = 4.2; m = AC; q = W + .02
    for sx in (-1, 1):
        for sy in (-1, 1): M.extru(sR(.5, .5) if M.q else [(-.25, -.25), (.25, -.25), (.25, -.2), (.03, -.2), (.03, .2), (.25, .2), (.25, .25), (-.25, .25), (-.25, .2), (-.03, .2), (-.03, -.2), (-.25, -.2)], (sx * W, sy * W, z0), (sx * W, sy * W, L), m, (0, 1, 0), False, cortes=.8); M.col((sx * W - .25, sy * W - .25, z0), (sx * W + .25, sy * W + .25, L))
    Z = [z0 + (L - z0) * k / 2 for k in range(3)]
    for k in range(2):  # arriostres en K en las cuatro caras, con placas de nudo
        a, b = Z[k] + .05, Z[k + 1] - .5
        for F in ((lambda t, z: (t, W, z)), (lambda t, z: (t, -W, z)), (lambda t, z: (W, t, z)), (lambda t, z: (-W, t, z))):
            if base and k == 0 and F(0, 0)[1] == -W: continue
            for s_ in (-1, 1): M.viga(F(s_ * W, a), F(0, b), .2, .2, m, bd=.4) if M.q < 2 else M.viga(F(s_ * W, a), F(0, b), .2, .2, m, None, False)
            if M.q == 0: p = V(*F(0, b)); d = V(0, .03, 0) if F(0, 0)[1] else V(.03, 0, 0); e = V(.45, 0, 0) if F(0, 0)[1] else V(0, .45, 0); M.caja(p - d * 4 - e - V(0, 0, .35), p + d * 4 + e + V(0, 0, .2), m)
    # escalera en dos tiros por piso
    for k in range(2):
        h = (Z[k + 1] - Z[k]) / 2; n = max(8, round(h / .19)); hu = 3.1 / n
        with M.en((-3.35, .35, Z[k])): escalera(M, 1.0, h, n, hu, mb="pintura_amarilla", zanca=.2, cada=2)
        with M.en((-2.15, 3.45, Z[k] + h), rz=180): escalera(M, 1.0, h, n, hu, mb="pintura_amarilla", zanca=.2, cada=2)
        M.plano("z", 1, Z[k] + h, -3.95, 3.4, -1.55, 4.4, "rejilla"); M.plano("z", -1, Z[k] + h - .04, -3.95, 3.4, -1.55, 4.4, "rejilla"); M.caja((-3.95, 3.36, Z[k] + h - .1), (-1.55, 3.42, Z[k] + h + .01), "pintura_amarilla"); M.col((-3.95, 3.4, Z[k] + h - .2), (-1.55, 4.4, Z[k] + h)); baranda(M, [(-3.95, 4.38, Z[k] + h), (-1.55, 4.38, Z[k] + h)], "pintura_amarilla", 1.0, 1.2)
    # hueco del ascensor: guias, malla y puertas
    for x, y in ((1.45, 1.25), (3.85, 1.25), (1.45, 3.85), (3.85, 3.85)): M.viga((x, y, z0), (x, y, L), .1, .1, GA, (0, 1, 0), False)
    for k in range(4): z = z0 + (L - z0) * (k + 1) / 4; [M.viga(a, b, .06, .08, GA, None, False) for a, b in (((1.45, 1.25, z), (3.85, 1.25, z)), ((1.45, 3.85, z), (3.85, 3.85, z)), ((1.45, 1.25, z), (1.45, 3.85, z)), ((3.85, 1.25, z), (3.85, 3.85, z)))]
    if M.q < 2:
        for a, b, c, d in (((1.45, 1.25), (1.45, 3.85), 1, 0), ((3.85, 1.25), (3.85, 3.85), 1, 0), ((1.45, 3.85), (3.85, 3.85), 0, 1)): M.cuad((*a, z0 + .1), (*b, z0 + .1), (*b, L - .1), (*a, L - .1), "rejilla", doble=True)
    for y in (2.4, 2.7): M.viga((1.52, y, z0), (1.52, y, L), .05, .08, "acero", (0, 1, 0), False)
    for k in range(2): z = Z[k]; M.caja((1.6, 1.19, z + .02), (2.62, 1.24, z + 2.15), "pintura_gris", bd=.4); M.caja((2.66, 1.19, z + .02), (3.7, 1.24, z + 2.15), "pintura_gris", bd=.4); M.caja((1.5, 1.17, z + 2.15), (3.8, 1.25, z + 2.35), "pintura_amarilla"); M.caja((1.2, 1.14, z + 1.0), (1.35, 1.2, z + 1.25), "pintura_gris_osc"); M.caja((1.25, 1.13, z + 1.13), (1.3, 1.145, z + 1.18), "led_verde")
    # canos y bandejas verticales en la cara trasera y derecha
    CN = [(-1.0, .24, "pintura_blanca"), (-.35, .17, "pintura_naranja"), (.08, .1, GA), (.38, .08, "acero"), (.66, .06, "pintura_azul"), (.98, .13, "pintura_verde")]
    for x, r, mm in CN: M.cil((x, 4.55, z0), (x, 4.55, L), r, mm, 14 if r > .15 else 8, tapas=""); [brida(M, (x, 4.55, z), (0, 0, 1), r, "acero") for z in ((z0 + L) / 2 + .8,) if r > .09]
    for k in range(3): z = z0 + (L - z0) * (k + .5) / 3; M.caja((-1.35, 4.25, z - .05), (1.25, 4.33, z + .05), GA); [M.caja((x - r - .03, 4.32, z - .04), (x + r + .03, 4.55 + r + .02, z + .04), GA) for x, r, _ in CN if M.q == 0]
    bandeja(M, (4.5, -1.2, z0), (4.5, -1.2, L), .5, arriba=(1, 0, 0)); bandeja(M, (4.5, -.5, z0), (4.5, -.5, L), .35, arriba=(1, 0, 0), cables=3)
    for k in range(2): _nivel(M, Z[k + 1])
    for k in range(2):  # barandas de cada piso (el frente -Y queda abierto en el medio para los brazos)
        z = Z[k + 1]; w = W + .22; baranda(M, [(-1.1, -w, z), (-w, -w, z), (-w, w, z), (w, w, z), (w, -w, z), (1.1, -w, z)], "pintura_amarilla", 1.1, 2.1); baranda(M, [(-1.4, .05, z), (-1.4, 3.85, z)], "pintura_amarilla", 1.1, 1.9); M.barra((-1.1, -w, z + 1.05), (1.1, -w, z + 1.05), .018, "pintura_roja", 6); M.barra((-1.1, -w, z + .55), (1.1, -w, z + .55), .018, "pintura_roja", 6)
        tubo_luz(M, (0, -2.2, z - .32), 1.5, 0, luz=k == 1); M.caja((3.0, -4.1, z + .02), (3.9, -3.7, z + 1.5), "pintura_gris", ch=.015); M.calco("alto_voltaje", (3.45, -4.105, z + 1.1), (0, -1, 0), .24); M.calco("caliente", (-.9, 4.55 + .245, z - 1.6), (0, 1, 0), .3)
        matafuego(M, (1.38, .9, z + .02), 0, False)
    for k in range(8): s_ = -1 if k % 2 else 1; a = M.rnd.uniform(.7, 1.5); z = Z[1 + k // 4] - .5; M.calco("oxido_chorreado_%d" % (k % 3), (s_ * W, (-W - .252) if k % 4 < 2 else W + .252, z - a / 2), (0, -1 if k % 4 < 2 else 1, 0), a, ancho=.42)
def torre_tramo(M): _tramo(M)
def torre_base(M):
    for sx in (-1, 1):
        for sy in (-1, 1): M.caja((sx * 4.2 - .9, sy * 4.2 - .9, 0), (sx * 4.2 + .9, sy * 4.2 + .9, .7), "hormigon", ch=.05); M.caja((sx * 4.2 - .5, sy * 4.2 - .5, .7), (sx * 4.2 + .5, sy * 4.2 + .5, .76), AO_); [M.cil((sx * 4.2 + a, sy * 4.2 + b, .76), (sx * 4.2 + a, sy * 4.2 + b, .9), .045, "oxidado", 6) for a in (-.38, .38) for b in (-.38, .38)]
    M.caja((-4.6, -4.6, 0), (4.6, 4.6, .12), "hormigon_claro", sin="z", paso=2.3); M.col((-4.6, -4.6, 0), (4.6, 4.6, .12))
    _tramo(M, 10.0, .12, True)
    # planta baja: sala de tableros vidriada, valvulas de los canos, carteles
    M.caja((-.9, -3.9, .12), (1.0, -1.7, 2.7), "chapa_blanca", ch=.02, bd=.5); puerta(M, (0, -3.9, .12), w=.95, m="pintura_azul"); M.calco("personal", (.72, -3.93, 1.7), (0, -1, 0), .22); M.calco("casco_obligatorio", (-3.4, -4.46, 1.9), (0, -1, 0), .6); M.calco("sector_b", (0, -3.92, 2.45), (0, -1, 0), .3); M.col((-.9, -3.9, .12), (1.0, -1.7, 2.7))
    for x, r in ((-1.0, .24), (-.35, .17), (.98, .13)): valvula(M, (x, 4.55, 1.5), r, (0, 0, 1), (0, 1, 0), "acero", "pintura_roja")
    for x in (-2.4, 2.4): bolardo(M, (x, -5.2, 0))
    with M.en((3.4, -1.0, .12), rz=90): tablero(M, 1.6, 2.1, .5, puertas=2)
def torre_cima(M):
    """Remate: cubierta, grua giratoria con pluma hacia -Y y mastil pararrayos."""
    W = 4.2; z = 3.0
    for sx in (-1, 1):
        for sy in (-1, 1): M.viga((sx * W, sy * W, 0), (sx * W, sy * W, z), .45, .45, AC, (0, 1, 0), False)
    for F in ((lambda t, h: (t, W, h)), (lambda t, h: (t, -W, h)), (lambda t, h: (W, t, h)), (lambda t, h: (-W, t, h))):
        for s_ in (-1, 1): M.viga(F(s_ * W, .1), F(0, z - .4), .18, .18, AC)
    _nivel(M, z, True, False); M.caja((1.3, 1.1, z), (4.0, 4.0, z + 2.8), "chapa_blanca", ch=.03); M.caja((1.2, 1.0, z + 2.8), (4.1, 4.1, z + 2.92), "chapa_gris"); puerta(M, (2.6, 1.1, z), w=.9, m="pintura_gris")
    w = W + .22; baranda(M, [(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z), (-w, -w, z)], "pintura_amarilla", 1.1, 2.1)
    M.cil((-.6, -1.6, z), (-.6, -1.6, z + 5.2), .55, "pintura_naranja", 20); M.cil((-.6, -1.6, z + 5.2), (-.6, -1.6, z + 5.6), .95, AO_, 24); M.eng("grua", (-.6, -1.6, z + 5.6))
    # mastil de fibra con punta y balizas
    M.cil((3.0, 3.0, z + 2.9), (3.0, 3.0, z + 4.2), .4, GA, 14, r1=.26); M.cil((3.0, 3.0, z + 4.2), (3.0, 3.0, z + 17), .22, "fibra_vidrio", 14, r1=.07); M.cil((3.0, 3.0, z + 17), (3.0, 3.0, z + 19.5), .03, "cobre", 8, r1=.008); [M.cil((3.0, 3.0, h), (3.0, 3.0, h + 1.6), .225 - (h - z) * .009 + .01, "pintura_naranja", 14, r1=.215 - (h - z) * .009, tapas="") for h in (z + 7, z + 11, z + 15)]
    for x, y in ((-W, -W), (W, -W), (-W, W)): M.cil((x, y, z + 1.1), (x, y, z + 1.45), .1, "led_rojo", 12); M.cil((x, y, z), (x, y, z + 1.1), .04, GA, 8)
    M.cil((-3.4, 3.4, z), (-3.4, 3.4, z + 4.2), .05, GA, 8); M.barra((-3.9, 3.4, z + 4.0), (-2.9, 3.4, z + 4.0), .025, GA, 6); [M.esfera((-3.9 + .06 * math.cos(a) * 3, 3.4 + .06 * math.sin(a) * 3, z + 4.15), .06, "plastico_negro", 8) for a in (0, 2.1, 4.2)]; M.eng("arriba", (0, 0, z))
def torre_grua(M):
    """Pluma giratoria de la torre: gira en Z sobre el enganche 'grua'; la pluma sale hacia -Y."""
    zz = .8; reticulado(M, (0, 5.2, zz), (0, -15.9, zz), 1.3, 1.0, 15, .06, .035, "pintura_naranja"); M.caja((-.9, 4.2, zz - 1.4), (.9, 6.0, zz - .3), "hormigon", ch=.05); M.caja((-.75, .6, 0), (.75, 2.5, 1.8), "pintura_naranja", ch=.04); M.caja((-.85, -1.0, .1), (-2.15, .6, 2.0), "pintura_blanca", ch=.05); M.caja((-2.17, -1.02, .8), (-.83, -.98, 1.8), "vidrio_edificio"); M.cil((0, 0, -.02), (0, 0, .3), .9, AO_, 24)
    M.viga((0, 0, .2), (0, 1.0, 4.8), .3, .3, "pintura_naranja"); [M.barra((0, 1.0, 4.8), (0, y, zz + .5), .035, "acero", 6) for y in (-13.9, -7.4, 5.0)]; M.calco("max_carga", (.755, 1.55, 1.0), (1, 0, 0), .5)
    M.caja((-.5, -11.8, zz - .95), (.5, -10.6, zz - .55), "pintura_amarilla", ch=.03); [M.barra((x, -11.2, zz - .9), (x, -11.2, zz - 5.2), .02, "acero", 5) for x in (-.2, 0, .2)]; M.caja((-.25, -11.4, zz - 5.8), (.25, -11.0, zz - 5.1), "pintura_amarilla", ch=.05); M.tubo([(0, -11.2, zz - 5.8), (0, -11.2, zz - 6.1), (.15, -11.2, zz - 6.35), (0, -11.2, zz - 6.6), (-.2, -11.2, zz - 6.4)], .05, "pintura_roja", 8, codo=.1); M.cil((0, -15.9, zz + .5), (0, -15.9, zz + .8), .09, "led_rojo", 10)
def _bisagra(M, h, m="pintura_naranja"):
    for z in (-.1, h - .5): M.cil((0, 0, z), (0, 0, z + .6), .28, m, 18); M.caja((-.1, -.24, z + .05), (.75, .24, z + .55), m, ch=.02); M.cil((0, 0, z - .06), (0, 0, z + .66), .11, "acero", 12)
    M.cil((.1, -.5, h * .42), (1.9, -.62, h * .42), .1, "pintura_gris", 12); M.cil((1.9, -.62, h * .42), (2.7, -.68, h * .42), .055, "inox_pulido", 10); M.caja((2.6, -.8, h * .42 - .14), (2.85, -.5, h * .42 + .14), AO_)
def _cajon(M, L, w, h, n, m, piso=True, x0=.6):
    """Brazo reticulado de seccion rectangular con pasarela."""
    for y in (-w / 2, w / 2):
        for z in (0, h): M.viga((x0, y, z), (L, y, z), .13, .13, m, bd=.4)
        for i in range(n + 1): x = mezcla(x0, L, i / n); M.viga((x, y, 0), (x, y, h), .09, .09, m, (0, 1, 0), False); i < n and M.viga((x, y, 0 if i % 2 else h), (mezcla(x0, L, (i + 1) / n), y, h if i % 2 else 0), .07, .07, m, (0, 1, 0), False)
    for i in range(n + 1): x = mezcla(x0, L, i / n); M.viga((x, -w / 2, 0), (x, w / 2, 0), .1, .1, m, None, False); M.viga((x, -w / 2, h), (x, w / 2, h), .08, .08, m, None, False); i < n and M.viga((x, -w / 2 if i % 2 else w / 2, h), (mezcla(x0, L, (i + 1) / n), w / 2 if i % 2 else -w / 2, h), .05, .05, m, None, False)
    if piso: M.plano("z", 1, .08, x0, -w / 2, L, w / 2, "rejilla"); M.plano("z", -1, .05, x0, -w / 2, L, w / 2, "rejilla"); M.col((x0, -w / 2, -.1), (L, w / 2, .08))
def torre_brazo_umbilical(M):
    """12 m: pasarela con canos y manguera que cuelga hasta la placa de desconexion."""
    _bisagra(M, 2.1); _cajon(M, 9.6, 1.5, 2.1, 8, "pintura_blanca")
    for y, r, m in ((-.55, .17, "pintura_blanca"), (-.2, .12, "pintura_naranja"), (.08, .07, GA), (.28, .05, "acero"), (.48, .09, "pintura_verde")): M.tubo([(-.2, y, 2.45), (9.2, y, 2.45), (10.4, y * .8, 2.2)], r, m, 12, codo=.5); [brida(M, (x, y, 2.45), (1, 0, 0), r, "acero") for x in (3.2, 6.4) if r > .08]
    for x in (1.2, 3.8, 6.2, 8.6): M.caja((x - .05, -.72, 2.17), (x + .05, .62, 2.26), GA)
    M.caja((9.6, -.75, -.1), (10.0, .75, 2.2), "pintura_naranja", ch=.03); M.viga((10.0, -.5, 1.9), (11.3, -.32, 1.3), .12, .12, "pintura_naranja"); M.viga((10.0, .5, 1.9), (11.3, .32, 1.3), .12, .12, "pintura_naranja"); M.cil((10.0, 0, .4), (11.2, 0, 1.0), .07, "inox_pulido", 10)
    for k, (y, r, m) in enumerate(((-.42, .15, "goma"), (-.12, .11, "goma"), (.12, .07, "plastico_azul"), (.32, .08, "plastico_naranja"))): M.tubo([(10.35, y, 2.2), (10.9, y, 1.7), (11.1, y * .9, .2 - k * .12), (11.55, y * .8, .1 - k * .08), (11.75, y * .8, .9)], r, m, 12, codo=.45)
    M.caja((11.3, -.55, .55), (11.62, .55, 1.65), "aluminio", ch=.04); M.caja((11.62, -.42, .7), (11.86, .42, 1.5), "acero", ch=.02); [M.cil((11.86, y, z), (12.0, y, z), .07, "laton", 12) for y in (-.25, .05, .28) for z in (.9, 1.25)]; M.caja((3.9, -.84, .75), (6.1, -.815, 1.3), "pintura_blanca", ch=.006); M.calco("umbilical", (5, -.84, 1.02), (0, -1, 0), .3); M.calco("lox", (7.2, -.72, 2.45), (0, -1, 0), .2)
    baranda(M, [(.7, .72, .08), (9.5, .72, .08)], "pintura_amarilla", 1.0, 2.2); M.eng("punta", (12, 0, 1.1)); reflector(M, (9.7, -.7, 2.6), (1, 0, -.2), .35, luz=False)
def torre_brazo_tripulacion(M):
    """13 m: pasarela cerrada con cuarto blanco y fuelle en la punta (nace en la esquina del frente)."""
    _bisagra(M, 2.6); _cajon(M, 9.4, 1.8, 2.6, 7, "pintura_blanca"); M.caja((.6, -.98, 2.62), (9.4, .98, 2.72), "chapa_blanca", paso=2.5, bd=.3)
    for y in (-.93, .93): M.plano("y", 1 if y > 0 else -1, y, .6, .1, 9.4, 1.15, "chapa_blanca", 2.0); M.plano("y", -1 if y > 0 else 1, y - math.copysign(.02, y), .6, .1, 9.4, 1.15, "chapa_blanca", 2.0); M.plano("y", 1 if y > 0 else -1, y, .6, 1.2, 9.4, 2.5, "rejilla"); M.plano("y", -1 if y > 0 else 1, y - math.copysign(.02, y), .6, 1.2, 9.4, 2.5, "rejilla")
    x0, x1, w, h = 9.4, 12.2, 1.6, 2.9; M.caja((x0, -w, -.2), (x1, w, h), "pintura_blanca", ch=.05, bd=.3); M.caja((x0 - .05, -w - .05, h), (x1 + .05, w + .05, h + .1), "chapa_gris"); [M.caja((x0 + .5, s_ * w - .02 * s_, .9), (x1 - .5, s_ * (w + .012), 2.0), "vidrio_edificio") for s_ in (-1, 1)]; M.caja((x0 + .1, -w - .01, -.15), (x1 - .1, w + .01, .1), "pintura_naranja"); puerta(M, (x0 + .001, 0, .0), rz=-90, w=.9, m="pintura_naranja", antipanico=False)
    for i in range(5): x = x1 + i * .15; M.loft([[(x, -1.0, -.05), (x, 1.0, -.05), (x, 1.0, 2.3), (x, -1.0, 2.3)], [(x + .075, -1.1, -.15), (x + .075, 1.1, -.15), (x + .075, 1.1, 2.4), (x + .075, -1.1, 2.4)], [(x + .15, -1.0, -.05), (x + .15, 1.0, -.05), (x + .15, 1.0, 2.3), (x + .15, -1.0, 2.3)]][::-1], "goma" if i % 2 else "tela_gris", liso=0)
    M.caja((9.7, -.5, h + .1), (11.3, .5, h + .9), "pintura_gris", ch=.03); M.cil((10.1, 0, h + .9), (10.1, 0, h + .98), .32, "pintura_negra", 18); M.cil((10.9, 0, h + .9), (10.9, 0, h + .98), .32, "pintura_negra", 18)
    for x in (2.2, 5.0, 7.8): tubo_luz(M, (x, 0, 2.56), 1.5, 0, luz=x == 5.0)
    M.calco("peg_cohete", (10.8, -w - .015, .5), (0, -1, 0), .5); M.calco("no_tocar", (6, -.94, .7), (0, -1, 0), .3); M.col((x0, -w, -.2), (x1, w, .1)); M.eng("punta", (13, 0, 1.1))

# ================================================================= pararrayos, luces y diluvio
def pararrayos(M):
    """Torre reticulada de 105 m con mastil de fibra de 15 m, pintada en bandas."""
    W = [(0, 8.0), (15, 6.8), (30, 5.7), (45, 4.7), (60, 3.8), (75, 3.0), (90, 2.2), (105, 1.4)]
    for i, ((a, p), (b, q)) in enumerate(zip(W[:-1], W[1:])): reticulado(M, (0, 0, a), (0, 0, b), p, q, 3 if i < 3 else 4, .17 - i * .014, .07 - i * .004, "pintura_naranja" if i % 2 == 0 else "pintura_blanca", tipo="x" if M.q == 0 else "z", lados=8)
    for sx in (-1, 1):
        for sy in (-1, 1): M.caja((sx * 4 - 1.1, sy * 4 - 1.1, 0), (sx * 4 + 1.1, sy * 4 + 1.1, .9), "hormigon", ch=.06); M.caja((sx * 4 - .45, sy * 4 - .45, .9), (sx * 4 + .45, sy * 4 + .45, .98), AO_); M.col((sx * 4 - 1.1, sy * 4 - 1.1, 0), (sx * 4 + 1.1, sy * 4 + 1.1, .9))
    M.cil((0, 0, 103), (0, 0, 106), .5, GA, 16, r1=.32); M.cil((0, 0, 106), (0, 0, 119), .28, "fibra_vidrio", 16, r1=.1); M.cil((0, 0, 119), (0, 0, 122), .035, "cobre", 8, r1=.008)
    for z, w in ((45, 4.7), (75, 3.0), (104.5, 1.5)): M.plano("z", 1, z, -w / 2 - .5, -w / 2 - .5, w / 2 + .5, w / 2 + .5, "rejilla"); M.plano("z", -1, z - .04, -w / 2 - .5, -w / 2 - .5, w / 2 + .5, w / 2 + .5, "rejilla"); r = w / 2 + .45; baranda(M, [(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z), (-r, -r, z)], "pintura_amarilla", 1.1, 2.0); [M.cil((x, y, z + 1.1), (x, y, z + 1.55), .14, "led_rojo", 10) for x, y in ((-r, -r), (r, r))]
    with M.en((0, -.4, 1.0)): gatera(M, 102, True, "pintura_amarilla")
    M.tubo([(3.2, 3.2, 0), (.9, .9, 104), (0, .3, 106)], .04, "cobre", 6); M.eng("punta", (0, 0, 118))
def torre_luces(M):
    """Torre de iluminacion de 36 m con doce proyectores."""
    reticulado(M, (0, 0, .5), (0, 0, 33), 2.4, 1.3, 13, .075, .035, GA, lados=8); M.caja((-1.9, -1.9, 0), (1.9, 1.9, .55), "hormigon", ch=.05); M.col((-1.9, -1.9, 0), (1.9, 1.9, .55))
    with M.en((0, -.2, .6)): gatera(M, 32, True, "pintura_amarilla")
    rejas(M, -2.6, -1.0, 2.6, 1.0, 32.6, "pintura_amarilla"); baranda(M, [(-2.6, 1.0, 32.6), (-2.6, -1.0, 32.6), (2.6, -1.0, 32.6), (2.6, 1.0, 32.6)], "pintura_amarilla", 1.0, 1.8)
    for x in (-2.5, 2.5): M.viga((x, -.9, 32.6), (x, -.9, 37.0), .12, .12, GA, (0, 1, 0))
    for j in range(3):
        z = 33.9 + j * 1.35; M.viga((-2.7, -.9, z - .55), (2.7, -.9, z - .55), .1, .1, GA)
        for i in range(4): reflector(M, (-1.95 + i * 1.3, -1.05, z), (0, -1, -.28 - j * .03), .95, luz=False)
    M.luz((0, -1.4, 35.2), (0, -1, -.3), 4.5); M.cil((0, .8, 32.6), (0, .8, 39), .05, "cobre", 6, r1=.01); M.cil((2.5, .9, 33.7), (2.5, .9, 34.1), .1, "led_rojo", 10)
    with M.en((1.6, 1.9, 0), rz=180): tablero(M, .9, 1.9, .5)
def diluvio(M):
    """Tobera grande de agua: cano de 0,7 m que sube, dobla y abre en abanico hacia -Y."""
    M.caja((-1.0, -.8, 0), (1.0, 1.4, .3), "hormigon", ch=.04); M.tubo([(0, .5, .1), (0, .5, 2.7), (0, -1.1, 3.4)], .35, "pintura_roja", 18, codo=.9, seg=6); brida(M, (0, .5, .45), (0, 0, 1), .35, "pintura_roja", pernos=12); brida(M, (0, .5, 1.9), (0, 0, 1), .35, "pintura_roja", pernos=12)
    c = V(0, -1.1, 3.4); d = C._u((0, -1.6, .7)); u = np.cross((1, 0, 0), d); M.loft([[c + d * t + V(1, 0, 0) * (a * math.cos(q)) + u * (b * math.sin(q)) for q in np.linspace(0, TAU, 17)[:-1]] for t, a, b in ((0, .35, .35), (.4, .42, .30), (.9, .72, .20), (1.3, .98, .14), (1.34, 1.02, .17))], "pintura_roja", liso=50, bd=.5); M.loft([[c + d * t + V(1, 0, 0) * (a * math.cos(q)) + u * (b * math.sin(q)) for q in np.linspace(0, TAU, 17)[:-1]] for t, a, b in ((1.34, .99, .14), (.9, .68, .17), (.4, .38, .27))], "hollin", liso=50)
    [M.viga((x, .5, .3), (x * .4, .3, 1.7), .1, .1, AO_) for x in (-.8, .8)]; valvula(M, (0, .5, 1.15), .35, (0, 0, 1), (1, 0, 0), "pintura_roja", "pintura_negra", largo=1.4); M.calco("h2o", (0, .5 + .36, 2.3), (0, 1, 0), .3); mancha(M, (0, -.6, .3), "humedad", 1.2)

# ================================================================= explanada
def explanada(M):
    """Terreno preparado de 250 x 230 m: camino perimetral, camino del transportador, playas de hormigon, zanja y cerco. Va sobre el terreno ya aplanado."""
    A, B_, W, z = 112.0, 102.0, 7.0, .05; R_ = 26.0; av = "asfalto_viejo"
    def anillo(a, b, r, z_): return [(sx * (a - r) + r * math.cos(t), sy * (b - r) + r * math.sin(t), z_) for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in [(t0 + q * 90 / 8) * RAD for q in range(9)]]
    e, i = anillo(A, B_, R_, z), anillo(A - W, B_ - W, R_ - W, z); n = len(e)
    for k in range(n): M.parche(e[k], e[(k + 1) % n], i[(k + 1) % n], i[k], av, 9, n=(0, 0, 1))
    for d, w_ in ((.35, .16), (W - .51, .16)):
        p, q = anillo(A - d, B_ - d, R_ - d, z + .012), anillo(A - d - w_, B_ - d - w_, R_ - d - w_, z + .012)
        for k in range(n): L = math.dist(p[k], p[(k + 1) % n]); (L > 20 or k % 7) and M.cuad(p[k], p[(k + 1) % n], q[(k + 1) % n], q[k], "linea_blanca", n=(0, 0, 1))
    m_ = anillo(A - W / 2, B_ - W / 2, R_ - W / 2, 0)
    for k in range(n):  # linea central cortada
        L = math.dist(m_[k], m_[(k + 1) % n])
        if L > 20: linea(M, m_[k], m_[(k + 1) % n], .14, "linea_amarilla", z + .012, .5)
    # caminos: el del transportador (doble huella) sale de la rampa; otro va a la granja de tanques y otro al frente
    M.plano("z", 1, z + .004, 76, -.5, 170, 17.5, "grava", 12); M.plano("z", 1, z + .03, 76, 1.0, 170, 6.0, "hormigon_claro", 6); M.plano("z", 1, z + .03, 76, 11.0, 170, 16.0, "hormigon_claro", 6)
    M.plano("z", 1, z + .003, -A + 3, 14, -58, 21, av, 10); M.plano("z", 1, z + .003, -34, -B_ + 3, -27, -22, av, 10); M.plano("z", 1, z + .003, -34, -22, -14, -18.4, av, 10); M.plano("z", 1, z + .003, 40, -B_ + 3, 47, -40, av, 10); M.plano("z", 1, z + .004, 40, -40, 74, -20, "hormigon_losas", 5)
    for x in range(5): linea(M, (45 + x * 6, -38), (45 + x * 6, -30), .14, "linea_blanca", z + .014)
    M.plano("z", 1, z, -100, 0, -58, 14, "hormigon", 6); M.plano("z", 1, z, -100, 21, -58, 62, "hormigon", 6); M.plano("z", 1, z, 58, -14, 82, -5, "hormigon", 6)
    for sx in (-1, 1):
        for sy in (-1, 1): M.plano("z", 1, z, *sorted((sx * 52, sx * 68))[:1], *sorted((sy * 62, sy * 78))[:1], *sorted((sx * 52, sx * 68))[1:], *sorted((sy * 62, sy * 78))[1:], "hormigon", 6)
    # zanja de derrame al final del chorro
    for sg in (-1, 1): M.parche((sg * 15, -88, .02), (sg * 15, -64, .02), (sg * 15.8, -64, .5), (sg * 15.8, -88, .5), "hormigon", 5, n=(-sg, 0, 1)); M.parche((sg * 15.8, -88, .5), (sg * 15.8, -64, .5), (sg * 18, -64, 0), (sg * 18, -88, 0), "hormigon", 5, n=(sg, 0, 1))
    M.plano("z", 1, z, -15, -88, 15, -64, "hormigon_quemado", 6)
    # piedras y pastos secos del borde los pone el motor; aca van carteles, bolardos y tachos
    for x, y in ((86, 19.5), (86, -2.5), (-26, -30), (-35, -30), (39, -44), (48, -44)): bolardo(M, (x, y, 0))
    for (x, y, rz), c in (((-37, -92, 0), "velocidad_20"), ((37.4, -92, 0), "casco_obligatorio"), ((-24.6, -26, 0), "prohibido_fumar"), ((90, -4, -90), "zona_carga")):
        with M.en((x, y, 0), rz=rz): M.cil((0, 0, 0), (0, 0, 2.6), .035, GA, 8); M.caja((-.5, -.05, 1.5), (.5, -.03, 2.5), "pintura_blanca", ch=.006); M.calco(c, (0, -.05, 2.0), (0, -1, 0), .55)
    for k in range(34): x, y = M.rnd.uniform(-104, 104), M.rnd.choice((-1, 1)) * (B_ - M.rnd.uniform(1.4, 5.6)); abs(x) < 84 and M.calco(("aceite_0", "aceite_1", "aceite_2", "humedad_1", "rasponazo_0")[k % 5], (x, y, z), (0, 0, 1), M.rnd.uniform(1.2, 3.4), M.rnd.uniform(0, 360), sep=.02)

# ================================================================= plataforma grande (130 x 110 m, cubierta a 12 m)
HG = 12.0                               # altura de la cubierta de la plataforma grande
def _racimos(M, LU, LV, n, kmax=14):
    """Medios ladrillos (columna, hilada) de n huecos donde se cayo el revestimiento."""
    F, nc, nr = set(), int(LU / .6), int(LV / .3); R = M.rnd
    for _ in range(n):
        B_ = {(R.randrange(2, nc - 2), R.randrange(1, nr - 1))}
        for _ in range(int(kmax * R.random() ** 1.6)): (a, b), o = R.choice(sorted(B_)), R.choice(((1, 0), (-1, 0), (0, 1), (0, -1), (1, 0))); B_.add((min(nc - 2, max(1, a + o[0])), min(nr - 2, max(1, b + o[1]))))
        F |= {(2 * a + (b % 2 == 0) + e, b) for a, b in B_ for e in (0, 1)}
    return F
def _ladrillos(M, curva, d, LU, n, F=(), prof=.2, m="ladrillo_refractario", fondo="hormigon_quemado", bd=.2, paso=.6):
    """Revestimiento de ladrillos de 0,6 x 0,3 m (los de la textura) sobre la extrusion de 'curva' a lo largo de d, mirando hacia n.
    F: medios ladrillos caidos (de _racimos): quedan nichos que siguen las juntas."""
    if not M.on: return
    k = (1, 2, 4)[M.q]; F = set() if M.q else set(F); c = np.asarray(curva, float); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]); LV = float(s[-1]); d = V(*d); Z = np.append(np.arange(0, LV - .2, paso * k), LV); K = np.stack([np.interp(Z, s, c[:, i]) for i in range(3)], 1)
    t = C._uu(np.diff(K, axis=0)); ns = np.cross(np.broadcast_to(d, t.shape), t); ns *= np.sign((ns * V(*n)).sum(1, keepdims=True)); nn = C._uu(np.concatenate([ns[:1], ns[:-1] + ns[1:], ns[-1:]])); P = lambda u, v: np.array([np.interp(v, Z, K[:, i]) for i in range(3)]) + d * u; N = lambda v: C._u([np.interp(v, Z, nn[:, i]) for i in range(3)]); X = np.append(np.arange(0, LU - .5, 2.4 * k), LU); gira = np.cross(d, t[0]) @ ns[0] < 0; L = []
    def cara(u0, v0, u1, v1): q = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; L.append(q[::-1] if gira else q)
    for i in range(len(X) - 1):
        for j in range(len(Z) - 1):
            H_ = range(round(X[i] / .3), math.ceil(X[i + 1] / .3 - 1e-6)); I = range(round(Z[j] / .3), math.ceil(Z[j + 1] / .3 - 1e-6))
            if not F or not any((h, r) in F for h in H_ for r in I): cara(X[i], Z[j], X[i + 1], Z[j + 1]); continue
            for r in I:
                v0, v1 = max(Z[j], r * .3), min(Z[j + 1], (r + 1) * .3); a = None
                for h in [*H_, None]:
                    if h is not None and (h, r) not in F: a = h if a is None else a
                    elif a is not None: cara(max(X[i], a * .3), v0, min(X[i + 1], h * .3) if h is not None else X[i + 1], v1); a = None
    W = np.array(L); Q = W.reshape(-1, 2); M._add(np.array([P(*q) for q in Q]).reshape(-1, 4, 3), np.array([N(v) for _, v in Q]).reshape(-1, 4, 3), W, m, bd)
    for h, r in F:  # nichos
        u0, u1, v0, v1 = h * .3, min(LU, h * .3 + .3), r * .3, min(LV, r * .3 + .3); e = -N((v0 + v1) / 2) * prof; o = P((u0 + u1) / 2, (v0 + v1) / 2); M.cuad(P(u0, v0) + e, P(u1, v0) + e, P(u1, v1) + e, P(u0, v1) + e, fondo, n=-e)
        for (a, b), v_ in ((((u0, v0), (u1, v0)), (h, r - 1)), (((u1, v0), (u1, v1)), (h + 1, r)), (((u1, v1), (u0, v1)), (h, r + 1)), (((u0, v1), (u0, v0)), (h - 1, r))):
            if v_ not in F: a, b = P(*a), P(*b); M.cuad(a, b, b + e, a + e, m, n=o - (a + b) / 2, bd=.6)
def _mancha_quemada(M, pts, z, m="hormigon_quemado", amp=1.0, paso=2.0, agujeros=(), borde=None, sep=.02):
    """Zona quemada: contorno redondeado con ondas largas y dientes finos. borde(x, y) dice donde van las marcas de fuego que tapan el limite."""
    for a, b in zip(pts, pts[1:] + pts[:1]): [M.rnd.uniform(-1, 1) for _ in range(max(1, int(math.dist(a, b) / paso)))]  # misma secuencia de azar que siempre: el resto del modelo no se mueve
    r = random.Random(round(sum(abs(c) for q in pts for c in q) * 10)); P = np.array(pts, float)
    for _ in range(3): Q = np.roll(P, -1, 0); P = np.stack([P * .75 + Q * .25, P * .25 + Q * .75], 1).reshape(-1, 2)
    Pc = np.vstack([P, P[:1]]); s_ = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(Pc, axis=0), axis=1))]); L = s_[-1]; on = [(f, k, r.uniform(0, TAU)) for f, k in ((2, .45), (3, .4), (7, .34), (13, .26), (23, .17), (41, .12), (73, .08), (113, .06))]
    def punto(u, t=0.0):
        x = lambda v: np.array((np.interp(v % 1 * L, s_, Pc[:, 0]), np.interp(v % 1 * L, s_, Pc[:, 1]))); d = x(u + .002) - x(u - .002); n = np.array((d[1], -d[0])) / max(1e-9, np.linalg.norm(d)); return x(u) + n * (amp * sum(k * math.sin(TAU * f * u + h) for f, k, h in on) + t)
    n = max(24, int(L / (.55, 1.8, 5.0)[M.q])); M._poli([tuple(punto(i / n)) for i in range(n)], z, 1, m, agujeros)
    if borde and M.q < 2:  # hollin de a pares, espalda con espalda: uno se abre hacia afuera y otro hacia adentro (el canto recto de la calcomania queda tapado); cada tanto, una quemadura
        k = int(L / 3.6); ar = float(np.sum(P[:, 0] * np.roll(P[:, 1], -1) - P[:, 1] * np.roll(P[:, 0], -1))); sg = 1 if ar > 0 else -1
        for i in range(k):
            u = (i + r.random() * .5) / k; x, y = punto(u); c, d = punto(u + .012), punto(u - .012); t = r.uniform(6.2, 9.4); w, e, h = r.uniform(-16, 16), r.uniform(0, 360), r.random()
            if not borde(x, y): continue
            g = math.atan2(sg * (d[0] - c[0]), sg * (c[1] - d[1])) + w * RAD; f = V(math.cos(g), math.sin(g), 0); o = V(x, y, z) - f * (.12 * t); q = g / RAD - 90; e_ = sep + (i % 40) * .0004
            M.calco("hollin_1", o + f * (t * .5), (0, 0, 1), t, q, sep=e_); M.calco("hollin_1", o - f * (t * .3), (0, 0, 1), t * .6, q + 180, ancho=t, sep=e_)
            if i % 4 == 1: M.calco("quemadura_%d" % (h < .6), (x, y, z), (0, 0, 1), t * .7, e, sep=sep + .018 + (i % 40) * .0004)
def _camara(M, p, hacia, h=1.6, m="pintura_blanca"):
    """Camara blindada sobre pedestal, con visera y caja de conexiones."""
    p = V(*p); d = C._u(V(*hacia) - p - V(0, 0, h)); M.cil(p, p + V(0, 0, .04), .22, AO_, 12); M.cil(p, p + V(0, 0, h - .2), .07, GA, 10); M.caja(p + V(-.12, .06, .5), p + V(.12, .22, .85), "pintura_gris", ch=.01); F, _ = C._marco(p + V(0, 0, h), p + V(0, 0, h) + d)
    M.cil(p + V(0, 0, h - .25), p + V(0, 0, h - .1), .11, "pintura_gris_osc", 12); M.tubo([p + V(0, .14, .85), p + V(0, .2, h - .3), p + V(0, .05, h - .12)], .016, "goma", 5, codo=.08)
    with M.en(M=F): M.caja((-.17, -.15, -.42), (.17, .16, .3), m, ch=.03); M.caja((-.2, .16, -.44), (.2, .19, .5), m, ch=.01); M.cil((0, 0, .3), (0, 0, .36), .11, AO_, 14); M.cil((0, 0, .36), (0, 0, .365), .09, "vidrio_oscuro", 14); M.calco("oxido_chorreado_1", (0, -.151, -.1), (0, -1, 0), .2, 90) if M.q == 0 else None
def _chapon(M, x, y, w, d, z, rz=0, m="acero", e=.03):
    """Chapa de anclaje embutida con pernos en las esquinas."""
    with M.en((x, y, z), rz=rz): M.caja((-w / 2, -d / 2, 0), (w / 2, d / 2, e), m, sin="z", bd=.8); [M.cil((a * w * .4, b * d * .4, e), (a * w * .4, b * d * .4, e + .05), .05, "oxidado", 6) for a in (-1, 1) for b in (-1, 1)]; M.calco("oxido_%d" % (M.rnd.random() < .5), (0, 0, e), (0, 0, 1), min(w, d) * 1.2, M.rnd.uniform(0, 360), sep=.004)

def plataforma_grande(M):
    H = HG; X, Y, BX, BY, T, E, YE, A = 52.0, 44.0, 65.0, 55.0, 9.0, 1.2, 70.0, 26.0; hl, hq, ho, hc = "hormigon_losas", "hormigon_quemado", "hormigon", "hormigon"; R = M.rnd
    # ---- cubierta: losas afuera, hormigon refractario quemado alrededor de la boca, tapas sobre la trinchera
    M.plano("z", 1, H, -X, -Y, X, Y, hl, 3.2, [(-T, -T, T, T), (-T, -Y, T, -A), (-T, A, T, Y)]); _mancha_quemada(M, [(21.5 * math.cos(a) * (1.06 if k % 2 else .94), 20.5 * math.sin(a)) for k, a in enumerate(np.arange(16) * TAU / 16)], H + .006, hq, .7, 2.2, [[(-T, -T), (T, -T), (T, T), (-T, T)]], lambda x, y: True, .03)
    for sg in (-1, 1): a, b = sorted((sg * T, sg * X)); M.col((a, -Y, 0), (b, Y, H)); a, b = sorted((sg * T, sg * A)); M.col((-T, a, H - 2), (T, b, H))
    # ---- taludes de losas (con escalones de colision), cordon y esquinas
    for sx in (-1, 1):
        M.parche((sx * BX, -BY, 0), (sx * BX, BY, 0), (sx * X, Y, H), (sx * X, -Y, H), hl, 3.4, n=(sx, 0, 1))
        for sy in (-1, 1): M.parche((sx * BX, sy * BY, 0), (sx * (T + E), sy * BY, 0), (sx * (T + E), sy * Y, H), (sx * X, sy * Y, H), hl, 3.4, n=(0, sy, 1))
        for k in range(4): f, g = k / 4, (k + 1) / 4; a, b = sorted((sx * X, sx * mezcla(BX, X, f))); M.col((a, -mezcla(BY, Y, f), 0), (b, mezcla(BY, Y, f), H * g - 1.2)); [M.col((min(sx * (T + E), sx * X), min(sy * Y, sy * mezcla(BY, Y, f)), 0), (max(sx * (T + E), sx * X), max(sy * Y, sy * mezcla(BY, Y, f)), H * g - 1.2)) for sy in (-1, 1)]
    for a, b in (((-X, -Y), (-X + .5, Y)), ((X - .5, -Y), (X, -12.2)), ((X - .5, 12.2), (X, Y)), ((-X, -Y), (-T - E, -Y + .5)), ((T + E, -Y), (X, -Y + .5)), ((-X, Y - .5), (-T - E, Y)), ((T + E, Y - .5), (X, Y))): M.caja((*a, H - .05), (*b, H + .35), hc, sin="z", paso=3.6, bd=.6)
    # ---- trinchera pasante: muros, alas que bajan, revestimiento de ladrillo con faltantes
    for sg in (-1, 1):
        i, e = sg * T, sg * (T + E); M.plano("x", -sg, i, -Y, 0, Y, H, hq, 2.4); g = i - sg * .22
        _ladrillos(M, [(g, -28.2, .05), (g, -28.2, 8.45)], (0, 1, 0), 56.4, (-sg, 0, 0), _racimos(M, 56.4, 8.4, 15, 22), paso=1.2); M.caja((min(g, i), -28.3, 8.45), (max(g, i), 28.3, 8.6), AO_, bd=.7); [M.caja((min(g, i), min(s_ * 28.2, s_ * 28.3), 0), (max(g, i), max(s_ * 28.2, s_ * 28.3), 8.6), AO_, bd=.7) for s_ in (-1, 1)]
        for sy in (-1, 1):
            y0, y1 = sy * Y, sy * YE; M.parche((i, y1, 0), (i, y0, 0), (i, y0, H), (i, y1, 2.6), hq, 2.6, n=(-sg, 0, 0)); M.parche((e, y1, 0), (e, y0, 0), (e, y0, H), (e, y1, 2.6), ho, 3.0, n=(sg, 0, 0)); M.parche((i, y1, 2.6), (e, y1, 2.6), (e, y0, H + .3), (i, y0, H + .3), hc, 3.0, n=(0, .3 * sy, 1)); M.cuad((i, y1, 0), (e, y1, 0), (e, y1, 2.6), (i, y1, 2.6), ho, n=(0, sy, 0))
            for k in range(5): f, h = k / 5, (k + 1) / 5; M.col((min(i, e), min(mezcla(y1, y0, f), mezcla(y1, y0, h)), 0), (max(i, e), max(mezcla(y1, y0, f), mezcla(y1, y0, h)), mezcla(2.6, H, f)))
            for y in (57.5, 62.0, 66.5):  # contrafuertes de las alas
                h = 2.6 + (H - 2.6) * (YE - y) / (YE - Y); y *= sy; P = [(e, 0), (e + sg * 2.0, 0), (e + sg * .35, h - .9), (e, h - .5)]
                for s_ in (-1, 1): M.poli3([(x, y + s_ * .4, z) for x, z in (P if s_ * sg < 0 else P[::-1])], ho)
                M.cuad((e + sg * 2.0, y - .4, 0), (e + sg * 2.0, y + .4, 0), (e + sg * .35, y + .4, h - .9), (e + sg * .35, y - .4, h - .9), ho, n=(sg, 0, .3)); M.cuad((e + sg * .35, y - .4, h - .9), (e + sg * .35, y + .4, h - .9), (e, y + .4, h - .5), (e, y - .4, h - .5), ho, n=(sg, 0, 1))
    # ---- piso, salidas quemadas en abanico
    for sy in (-1, 1):
        a, b = sorted((sy * 15.6, sy * 30)); M.plano("z", 1, .06, -T, a, T, b, "ladrillo_refractario", 2.4); a, b = sorted((sy * 30, sy * YE)); M.plano("z", 1, .06, -T, a, T, b, hq, 2.6); M.plano("z", 1, .03, -25, min(sy * (YE - 14.6), sy * 104), 25, max(sy * (YE - 14.6), sy * 104), ho, 5, [(-T - E, min(sy * (YE - 14.6), sy * YE), T + E, max(sy * (YE - 14.6), sy * YE))]); _mancha_quemada(M, [(-T - E + 1, sy * (YE - 5)), (T + E - 1, sy * (YE - 5)), (T + E + .6, sy * (YE + 2)), (13, sy * 80), (17, sy * 95), (6, sy * 101), (-7, sy * 98), (-16, sy * 100), (-13.5, sy * 82), (-T - E - .6, sy * (YE + 2))], .05, hq, 1.3, 2.2, borde=lambda x, y: abs(y) > YE + 1.5); [M.calco("quemadura_%d" % (k % 2), (R.uniform(-16, 16), sy * R.uniform(76, 102), .05), (0, 0, 1), R.uniform(5, 9.5), R.uniform(0, 360), sep=.012 + k * .001) for k in range(9)]
        a, b = sorted((sy * 30, sy * 30.25)); M.caja((-T, a, .02), (T, b, .1), AO_, sin="z")
    # ---- deflector en V de ladrillo refractario, con cumbrera de acero y agua
    t0 = .36; cur = lambda t: (16.0 * (math.cos(t0) - math.cos(t)) / math.cos(t0), .06 + 9.1 * (1 - math.sin(t)) / (1 - math.sin(t0))); nv = 16; tt = [t0 + (math.pi / 2 - t0) * (j / nv) for j in range(nv + 1)]
    for sy in (-1, 1):
        K = [(-T, sy * cur(t)[0], cur(t)[1]) for t in np.linspace(math.pi / 2, t0, 33)]; _ladrillos(M, K, (1, 0, 0), 2 * T, (0, sy, 1), _racimos(M, 2 * T, 17.5, 13, 20), .22)
        for j in range(0, nv, 2): (y0, z0), (y1, z1) = cur(tt[j]), cur(tt[j + 2]); M.col((-T, min(sy * y0, sy * y1), 0), (T, max(sy * y0, sy * y1), (z0 + z1) / 2))
        for j in (2, 6): y, z = cur(tt[j]); M.viga((-T, sy * (y + .03), z + .05), (T, sy * (y + .03), z + .05), .22, .06, "oxidado", (0, sy, 1.2), cortes=2.0)
    M.extru([(-.62, -.5), (.62, -.5), (.34, .22), (0, .4), (-.34, .22)], (-T, 0, 9.05), (T, 0, 9.05), AO_, (0, 0, 1), cortes=2.0, bd=.8); [M.caja((x - .06, -.6, 8.5), (x + .06, .6, 9.3), "oxidado") for x in np.arange(-7.5, 7.6, 2.5)]
    for sy in (-1, 1): M.tubo([(-T + .3, sy * .78, 8.55), (T - .3, sy * .78, 8.55)], .13, "pintura_roja", 10); [rociador(M, (x, sy * .86, 8.58), (0, sy, -.55), .05) for x in np.arange(-7.8, 7.9, 1.2)]
    # ---- losas puente: canto, cara de abajo y vigas quemadas
    for sy in (-1, 1):
        a, b = sorted((sy * T, sy * A)); M.plano("z", -1, H - 2, -T, a, T, b, hq, 2.4); M.plano("y", -sy, sy * T, -T, H - 2, T, H, hq, 1.8); M.plano("y", sy, sy * A, -T, H - 2, T, H, ho, 2.4)
        for y in (T + 1.6, T + 6.2, T + 10.8, T + 15.4): M.caja((-T, sy * y - .55, H - 3.1), (T, sy * y + .55, H - 2), hq, sin="ZxX", paso=2.4, bd=.5)
        M.calco("hollin_0", (-4.6, sy * A, H - 1.1), (0, sy, 0), 1.9, sep=.02); M.calco("hollin_1", (4.2, sy * A, H - 1.1), (0, sy, 0), 1.9, sep=.02)
        for x in (-6.6, -2.2, 2.2, 6.6): M.calco("negro_chorreado_%d" % (x > 0), (x + R.uniform(-1, 1), sy * A, H - .9), (0, sy, 0), 1.7, sep=.03)
    # ---- marco de la boca, anillo de diluvio y rayas
    for a, b in (((-T - .4, -T - .4), (T + .4, -T)), ((-T - .4, T), (T + .4, T + .4)), ((-T - .4, -T), (-T, T)), ((T, -T), (T + .4, T))): M.caja((*a, H - .6), (*b, H + .05), AO_, sin="z", bd=.8)
    q = T + .8; [peligro(M, (*a, H), (*b, H), .45, sep=.008) for a, b in (((-q, -q), (q, -q)), ((q, -q), (q, q)), ((q, q), (-q, q)), ((-q, q), (-q, -q)))]
    r = T - .55; z = H - .95; M.tubo([(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z), (-r, -r, z)], .24, "pintura_roja", 12, codo=.6)
    for k in range(4):
        with M.en(rz=90 * k):
            for x in np.arange(-6.9, 7, 1.15): rociador(M, (x, -r + .2, z - .05), (0, 1, -.7), .06); M.caja((x + .4, -T, z - .06), (x + .52, -r + .1, z + .06), AO_) if M.q == 0 else None
    # ---- rampa de acceso hacia +X (el transportador sube derecho)
    LR = 80.0; W = 12.0; zr = lambda x: mezcla(H, .04, (x - X) / LR)
    for a, b, m in ((-W, -10.4, "asfalto_viejo"), (-10.4, -2.2, hl), (-2.2, 2.2, "asfalto_viejo"), (2.2, 10.4, hl), (10.4, W, "asfalto_viejo")): M.parche((X, a, H), (X + LR, a, .04), (X + LR, b, .04), (X, b, H), m, 3.2, n=(0, 0, 1))
    for sy in (-1, 1):
        M.parche((X, sy * W, H), (X + LR, sy * W, .04), (X + LR, sy * (W + .1), 0), (X, sy * (W + 12), 0), hl, 3.4, n=(0, sy, 1)); M.extru([(-.22, -.3), (.22, -.3), (.16, .3), (-.16, .3)], (X, sy * (W - .25), H + .2), (X + LR, sy * (W - .25), .24), hc, (0, 0, 1), cortes=3.6, bd=.6)
        P = [(X + LR * t, sy * (W - .25), zr(X + LR * t) + .5) for t in np.linspace(0, 1, 27)]; [M.cil((x, y, z - .1), (x, y, z + .75), .045, GA, 6) for x, y, z in P]; [M.tubo([V(*P[0]) + V(0, 0, q), V(*P[-1]) + V(0, 0, q)], .045, GA, 6) for q in (.4, .75)]
        for k in range(0, 27, 3): M.calco("flecha_roja" if k % 2 else "rayas_rojas", (P[k][0], sy * (W - .48), P[k][2] - .22), (0, -sy, 0), .16) if M.q == 0 else None
        linea(M, (X + 1, sy * 2.0), (X + 1.2, sy * 2.0), .1, "linea_blanca", H + .005)
    for k in range(20): x0, x1 = X + 4 * k + .6, X + 4 * k + 2.8; [M.cuad((x0, y - .1, zr(x0) + .012), (x1, y - .1, zr(x1) + .012), (x1, y + .1, zr(x1) + .012), (x0, y + .1, zr(x0) + .012), "linea_amarilla", n=(0, 0, 1)) for y in (0,) if R.random() > .18]
    for x, y, w, d in ((66, -7, 5.0, 2.2), (83, 5.5, 3.0, 3.6), (101, -4.8, 6.5, 1.6), (117, 7.4, 4.0, 2.4), (75, .3, 4.0, 1.6)): M.cuad((x, y, zr(x) + .01), (x + w, y, zr(x + w) + .01), (x + w, y + d, zr(x + w) + .01), (x, y + d, zr(x) + .01), "asfalto" if abs(y) < 2 or R.random() < .5 else hc, n=(0, 0, 1))
    n = 44; [M.col((X + LR * k / n, -W, 0), (X + LR * (k + 1) / n, W, zr(X + LR * (k + .5) / n))) for k in range(n)]
    for k in range(16): x = X + R.uniform(3, 76); y = R.choice((-6.3, 6.3)) + R.uniform(-3, 3); M.calco(("aceite_0", "aceite_2", "rasponazo_0", "humedad_1")[k % 4], (x, y, zr(x)), (H / LR, 0, 1), R.uniform(1.2, 3.2), R.uniform(0, 360), sep=.03)
    _pg_equipos(M, X, Y, BX, BY, T, E, YE, A)
    # ---- hollin, quemaduras, parches: cientos de lanzamientos
    for k in range(40): a = R.uniform(0, TAU); q = R.uniform(12.5, 24.5); x, y = q * math.cos(a), q * math.sin(a); M.calco(("quemadura_0", "quemadura_1", "humedad_0", "quemadura_1", "hollin_1")[k % 5], (x, y, H), (0, 0, 1), R.uniform(3.2, 6.4), math.degrees(a) - 90 if k % 5 == 4 else R.uniform(0, 360), sep=.018 + k * .0005)
    for k in range(18): a = TAU * k / 18 + R.uniform(-.1, .1); M.calco("hollin_%d" % (k % 2), (23.2 * math.cos(a), 22.2 * math.sin(a), H), (0, 0, 1), R.uniform(4.5, 7.5), math.degrees(a) - 90, sep=.04 + k * .0006)
    for k in range(22): M.calco("rasponazo_%d" % (k % 3), (R.uniform(14, 51), R.choice((-6.4, 6.4)) + R.uniform(-2.6, 2.6), H), (0, 0, 1), R.uniform(1.6, 3.6), R.uniform(-8, 8) + 90 * (k % 2), sep=.012 + k * .0004)
    for sg in (-1, 1):
        for k in range(12): a = R.uniform(4.5, 7.5); y = -66 + k * 12; M.calco("hollin_%d" % (k % 2), (sg * T, y, .1 + a / 2), (-sg, 0, 0), a, sep=.03 + k * .0008) if abs(y) > 31 else None
        for k in range(8): M.calco("quemadura_%d" % (k % 2), (sg * (T - .22), -26 + k * 7.4, R.uniform(2.5, 6)), (-sg, 0, 0), R.uniform(3, 5.4), R.uniform(0, 360), sep=.03 + k * .001)
        for sy in (-1, 1): M.calco("hollin_0", (sg * (T + E + 3.2), sy * (Y + 1.2), H - 1.35), (0, sy * .74, .67), 6.0, sg * sy * -90, sep=.05); M.calco("hollin_1", (sg * (T + E + 2.4), sy * (Y + 6), H - 6.6), (0, sy * .74, .67), 5.0, sg * sy * -90, sep=.06)
    for k in range(9): M.calco("quemadura_%d" % (k % 2), (R.uniform(-6.5, 6.5), R.choice((-1, 1)) * R.uniform(18, 60), .06), (0, 0, 1), R.uniform(4, 7.5), R.uniform(0, 360), sep=.015 + k * .001)
    for k in range(30): x, y = R.uniform(-X + 3, X - 3), R.uniform(-Y + 3, Y - 3); (abs(x) > 23 or abs(y) > 27) and abs(x) > 12 and M.calco(("aceite_0", "aceite_1", "humedad_0", "oxido_0", "rasponazo_1", "salpicadura_blanca", "humedad_1")[k % 7], (x, y, H), (0, 0, 1), R.uniform(.9, 2.6), R.uniform(0, 360), sep=.009 + k * .0003)
    for x, y, w, d, m in ((-43, -30, 5.0, 3.2, "asfalto_viejo"), (28, 14.5, 4.2, 2.4, hc), (-30, 25.5, 3.0, 5.0, hc), (38, -24, 4.4, 2.0, "asfalto_viejo"), (24, -34, 2.6, 5.4, hc), (-16, -40, 4.0, 2.2, hc), (41, 32, 3.2, 3.2, "asfalto_viejo"), (12.4, -33, 3.2, 3.2, hc), (-29.6, -27.4, 6.0, 3.0, hc), (32, 5.2, 6.4, 3.2, hc), (44.2, -9.4, 3.0, 5.6, "asfalto_viejo"), (-46.6, -4.4, 2.2, 6.2, hc), (-19.6, 27.0, 3.2, 1.8, "asfalto_viejo"), (14.6, 40, 5.4, 2.4, hc)): M.caja((x, y, H), (x + w, y + d, H + .01), m, sin="zxXyY")
    for k in range(26): s_ = R.choice((-1, 1)); _suelto(M, (R.uniform(-8.2, 8.2), s_ * R.uniform(9, 32), .06 if k % 2 else .06), (.58, .28, .2), R.uniform(0, 180), "ladrillo_refractario") if k % 5 else None
    M.eng("base", (0, 0, H), None, 2 * T); M.eng("torre", (-26, 0, H)); M.eng("salida0", (0, -YE, 1.2), (0, -1, 0), 2 * T); M.eng("salida1", (0, YE, 1.2), (0, 1, 0), 2 * T)

def _pg_equipos(M, X, Y, BX, BY, T, E, YE, A):
    """Todo lo que va arriba y alrededor de la plataforma grande."""
    H = HG; R = M.rnd; hc = "hormigon"
    # ---- barandas: perimetro (cortadas en escaleras y rampa), bordes de la trinchera
    q = 1.0; Yq, Xq, xe = Y - q, X - q, T + E + .5; ESC = dict(f=-24.0, b=28.0, i=-28.0)
    baranda(M, [(-xe, -Yq, H), (ESC["f"] + 1.0, -Yq, H)], paso=2.4); baranda(M, [(ESC["f"] - 1.0, -Yq, H), (-Xq, -Yq, H), (-Xq, ESC["i"] - 1.0, H)], paso=2.4); baranda(M, [(-Xq, ESC["i"] + 1.0, H), (-Xq, 13.5, H)], paso=2.4); baranda(M, [(-Xq, 27.5, H), (-Xq, Yq, H), (-xe, Yq, H)], paso=2.4); baranda(M, [(xe, Yq, H), (ESC["b"] - 1.0, Yq, H)], paso=2.4); baranda(M, [(ESC["b"] + 1.0, Yq, H), (Xq, Yq, H), (Xq, 12.6, H)], paso=2.4); baranda(M, [(Xq, -12.6, H), (Xq, -Yq, H), (xe, -Yq, H)], paso=2.4)
    for sy in (-1, 1): [baranda(M, [(sg * xe, sy * (A + .4), H), (sg * xe, sy * Yq, H)], paso=2.4) for sg in (-1, 1)]; baranda(M, [(-xe, sy * (A - .5), H), (xe, sy * (A - .5), H)], paso=2.4)
    # ---- escaleras sobre los taludes
    n = 63; hu = .212; L = n * hu
    for p, rz in (((ESC["f"], -Y - L, 0), 0), ((ESC["b"], Y + L, 0), 180), ((-X - L, ESC["i"], 0), -90)):
        with M.en(p, rz=rz): escalera(M, 1.6, H, n, hu, cada=2); M.caja((-1.2, -1.6, 0), (1.2, .1, .08), hc, bd=.6); [M.caja((s_ * .95 - .12, y, 0), (s_ * .95 + .12, y + .3, H * (y + .3) / L - .3), hc) for s_ in (-1, 1) for y in (3.2, 6.6, 10.0)]
    # ---- portales al frente: tunel de servicio con cortina y sala de cables
    yf = -BY - .6
    for x, w, h in ((-38.0, 7.5, 5.2), (34.0, 8.6, 5.6)):
        M.caja((x - w / 2, yf, 0), (x + w / 2, -BY + 6.2, h), "hormigon", sin="zY", paso=2.4, bd=.5); M.caja((x - w / 2 - .25, yf - .3, h), (x + w / 2 + .25, -BY + 6.4, h + .4), hc, paso=2.6, bd=.6); M.col((x - w / 2, yf, 0), (x + w / 2, -BY + 6, h)); [M.calco("negro_chorreado_%d" % (k % 2), (x - w / 2 + .8 + k * (w - 1.6) / 3, yf, h - .9), (0, -1, 0), 1.7, sep=.01) for k in range(4)]
    puerta(M, (-39.0, yf, 0), w=1.3, h=2.5, dos=True, m="pintura_azul", antipanico=False); celosia_aire(M, (-35.6, yf, 2.4), (0, -1, 0), 1.6, 2.0, "pintura_gris", .24, .1); farolito(M, (-39.0, yf, 3.3), (0, -1, 0)); letras(M, "SALA DE CABLES", (-38, yf, 4.3), (0, -1, 0), .5, "pintura_azul", .05, .01); M.calco("alto_voltaje", (-41.0, yf, 1.7), (0, -1, 0), .55, sep=.01); M.calco("personal", (-37.2, yf, 1.7), (0, -1, 0), .4, sep=.01)
    cortina_metalica(M, (34, yf, 0), (0, -1, 0), 5.4, 4.2, "pintura_gris", .32); letras(M, "TUNEL A", (34, yf, 5.05), (0, -1, 0), .5, "pintura_azul", .05, .01); farolito(M, (30.4, yf, 3.4), (0, -1, 0)); M.calco("velocidad_20", (37.6, yf, 2.0), (0, -1, 0), .7, sep=.01); bolardo(M, (30.8, yf - 1.0, 0)); bolardo(M, (37.2, yf - 1.0, 0))
    # ---- numero y mural pintados sobre el talud del frente
    nt = C._u((0, -H, BY - Y)); pt = lambda x, z: (x, -BY + (BY - Y) * z / H, z); letras(M, "02", pt(-51.5, 6.6), nt, 6.0, "pintura_azul", .03, .02); mural(M, pt(50.8, 6.4), nt, 3.4); letras(M, "PLATAFORMA", pt(18.4, 9.8), nt, 1.5, "pintura_blanca", .03, .02)
    nb = C._u((-H, 0, BX - X)); letras(M, "02", (-BX + (BX - X) * 6.4 / H, 30, 6.4), nb, 6.0, "pintura_azul", .03, .02)
    # ---- granja de canos desde el talud -X hasta el pie de la torre
    TB = [(16.6, .36, "pintura_blanca", -21.4), (17.7, .3, "pintura_naranja", -22.4), (18.6, .15, GA, -23.3), (19.1, .1, "acero", -23.9), (19.5, .08, "pintura_azul", -24.4), (20.1, .2, "pintura_verde", -25.1)]; h = .95
    for k, (y, r, m, xf) in enumerate(TB):
        cano(M, [(-BX - 20, y, h), (-BX - .9, y, h), (-X - .7, y, H + h), (xf, y, H + h), (xf, 9.6, H + h), (xf, 9.6, H + h + 1.6)], r, m, codo=max(.7, r * 3), n=16 if r > .2 else 8, bridas=((0, .3), (0, .75), (2, .2), (2, .5), (2, .8), (3, .5)), pernos=8 if r > .13 else 0, mb="acero")
        if r > .13: valvula(M, (-44.5 + k * 1.5, y, H + h), r, m="acero" if k else "pintura_blanca", largo=2.0)
        for t in (.12, .42, .7): x = mezcla(-X + 1, xf - 1.5, t); M.cil((x, y, H + h), (x + .4, y, H + h), r + .004, "linea_negra" if k % 2 else "pintura_azul", 14, tapas="")
    for i in range(7): soporte(M, -48 + i * 4.0, 18.3, H, 4.4, .5)
    for i in range(5): soporte(M, -BX - 2 - i * 4.0, 18.3, 0, 4.4, .5)
    for i in range(4): t = (i + .5) / 4; soporte(M, mezcla(-BX, -X, t), 18.3, H * t - .2, 4.4, .55)
    for y, c in ((16.6 - .365, "lox"), (17.7 - .305, "ch4")): M.calco(c, (-34.6, y, H + h), (0, -1, 0), .34); M.calco("flecha_blanca" if c == "ch4" else "flecha", (-33.2, y, H + h), (0, -1, 0), .22, -90)
    bandeja(M, (-49, 21.4, H + .3), (-26, 21.4, H + .3), .7); bandeja(M, (-26, 21.4, H + .3), (-26, 8.6, H + .3), .7)
    # ---- agua: cano maestro de 0,9 m con dos valvulas hasta el anillo de la boca
    yw = -17.4; cano(M, [(-BX - 20, yw, .95), (-BX - 1.0, yw, .95), (-X - .9, yw, H + .95), (-13.4, yw, H + .95), (-13.4, -12.6, H + .95), (-13.4, -12.6, H - .4)], .45, "pintura_roja", codo=1.3, n=18, bridas=((0, .4), (2, .25), (2, .62), (2, .9)), pernos=12, extremos=False); valvula(M, (-40, yw, H + .95), .45, m="pintura_roja", mv="pintura_negra", largo=2.0); valvula(M, (-22, yw, H + .95), .45, m="pintura_roja", mv="pintura_negra", largo=2.0); M.calco("h2o", (-31, yw - .455, H + 1.0), (0, -1, 0), .5); M.calco("oxido_chorreado_0", (-27, yw - .455, H + .85), (0, -1, 0), .7, sep=.02)
    for x in (-47, -36, -28.5, -17): M.caja((x - .3, yw - .5, H), (x + .3, yw + .5, H + .52), hc, bd=.6)
    for i in range(5): M.caja((-BX - 2.6 - i * 4, yw - .5, 0), (-BX - 2.0 - i * 4, yw + .5, .52), hc, bd=.6)
    M.caja((-14.4, -13.6, H), (-12.4, -11.6, H + .3), hc, bd=.6); M.cil((-13.4, -9.4, H - .95), (-8.6, -8.45, H - .95), .3, "pintura_roja", 14)
    # ---- chapones de anclaje: patas de la mesa y de la torre de captura
    for k in range(6): a = 30 + 60 * k; _chapon(M, 12.5 * math.cos(a * RAD), 12.5 * math.sin(a * RAD), 3.4, 3.0, H, a)
    for sx in (-1, 1): [_chapon(M, -26 + sx * 5.4, sy * 5.4, 2.6, 2.6, H) for sy in (-1, 1)]
    for a, b in (((-35, -9), (-17, -9)), ((-17, -9), (-17, 9)), ((-17, 9), (-35, 9)), ((-35, 9), (-35, -9))): linea(M, a, b, .22, "linea_amarilla", H + .008)
    circulo(M, (0, 0), 17.2, .3, "linea_amarilla", H + .014, 84, roto=.22); [linea(M, (19, s_ * 10.6), (X - 1, s_ * 10.6), .2, "linea_blanca", H + .008, .3) for s_ in (-1, 1)]; [linea(M, (x, -10.4), (x, 10.4), .2, "linea_blanca", H + .008, .3) for x in (22, 48)]; letras(M, "TRANSPORTADOR", (35, 0, H + .008), (0, 0, 1), 1.6, "linea_blanca", .002); linea(M, (-49, -41), (-12.6, -41), .16, "linea_amarilla", H + .008); linea(M, (12.6, -41), (49, -41), .16, "linea_amarilla", H + .008); linea(M, (12.6, 41), (49, 41), .16, "linea_amarilla", H + .008); linea(M, (-49, 41), (-12.6, 41), .16, "linea_amarilla", H + .008)
    # ---- desagues, tapas de inspeccion
    for sg in (-1, 1): rejas(M, sg * 23.4 - .35, -36, sg * 23.4 + .35, -20.6, H + .015, AO_); rejas(M, sg * 23.4 - .35, 22.6, sg * 23.4 + .35, 38, H + .015, AO_)
    for x, y, w, d in ((-42, -9, 2.4, 2.4), (-41, 5, 1.6, 1.6), (30, 24, 2.8, 2.0), (30, -20, 1.8, 1.8), (-20, 33, 2.0, 2.0), (18, 36, 1.6, 1.6), (-18, -29, 2.6, 1.8)): M.caja((x - w / 2, y - d / 2, H), (x + w / 2, y + d / 2, H + .03), "chapa_diamante", sin="z", bd=.6); [M.caja((x + s_ * w * .32 - .09, y - .02, H + .03), (x + s_ * w * .32 + .09, y + .02, H + .07), "acero") for s_ in (-1, 1)]
    # ---- sala electrica (-X, +Y): contenedor taller, tableros bajo techo
    with M.en((-43, 33.6, H)): contenedor(M, 12.19, "pintura_azul", num=214); M.calco("peg_cohete", (-3.0, -1.225, 1.4), (0, -1, 0), 1.3); M.calco("peg_marte", (1.8, -1.225, 1.5), (0, -1, 0), .5, 4); aire(M, (3.6, 0, 2.6), (1.5, 1.1, .9), 0, 1)
    M.caja((-34.6, 31.0, H + 2.75), (-23.4, 34.6, H + 2.9), "chapa_gris", bd=.5); [M.viga((x, y, H), (x, y, H + 2.75), .1, .1, GA) for x in (-34.2, -29, -23.8) for y in (31.2, 34.4)]
    for i, (w, m) in enumerate(((1.0, "pintura_gris"), (1.5, "pintura_crema"), (1.0, "pintura_gris"), (1.0, "pintura_vieja"), (1.5, "pintura_gris"), (.8, "pintura_crema"))):
        with M.en((-33.2 + i * 1.75, 33.9, H)): tablero(M, w, 2.05, .6, m, puertas=2 if w > 1.2 else 1, cartel="alto_voltaje" if i % 2 == 0 else None)
    # ---- (+X, +Y): central hidraulica, rack de gases, reserva de ladrillos
    with M.en((24.5, 31, H), rz=90):
        M.caja((-1.5, -2.2, .15), (1.5, 2.2, 2.0), "pintura_naranja", ch=.04); M.caja((-1.6, -2.3, 0), (1.6, 2.3, .16), AO_); celosia_aire(M, (-1.5, -.9, 1.15), (-1, 0, 0), 1.5, 1.2, "pintura_gris_osc", .14, .06); [(M.caja((-1.515, y0, .28), (-1.5, y0 + .96, 1.86), "pintura_naranja", ch=.006, bd=.9), M.caja((-1.54, y0 + (.08 if k else .82), .95), (-1.515, y0 + (.14 if k else .88), 1.2), AO_, ch=.004)) for k, y0 in enumerate((.06, 1.08))]; [(M.caja((x0, -2.215, .28), (x0 + 1.3, -2.2, 1.86), "pintura_naranja", ch=.006, bd=.9)) for x0 in (-1.36, .06)]; M.caja((-1.2, -1.9, 2.0), (1.2, -.6, 2.08), "pintura_gris_osc", bd=.7); M.calco("oxido_chorreado_2", (-1.516, .5, 1.2), (-1, 0, 0), .9, sep=.004); M.calco("aceite_1", (-1.516, 1.6, .55), (-1, 0, 0), .6, sep=.004); M.calco("oxido_0", (-2.3, .4, .0), (0, 0, 1), 1.7, sep=.012); M.tubo([(-.4, -1.4, 2.0), (-.4, -1.4, 2.7), (-.4, -1.2, 2.85)], .12, "oxidado", 12, codo=.12); M.calco("alta_presion", (-1.517, 1.55, 1.45), (-1, 0, 0), .34); M.calco("peg_rayo", (.7, -2.217, 1.2), (0, -1, 0), .5, -8); manometro(M, (-1.515, .7, 1.5), (-1, 0, 0), .07); manometro(M, (-1.515, .45, 1.5), (-1, 0, 0), .07); M.col((-1.6, -2.3, 0), (1.6, 2.3, 2.0))
        for k, y in enumerate((1.9, 1.7, 1.5)): cano(M, [(-1.5, y, .5 - k * .1), (-4.0 - k * .2, y, .5 - k * .1), (-4.0 - k * .2, y + 12 + k * .2, .22), (-15.2, y + 12 + k * .2, .22)], .055, "acero", n=8, extremos=False)
    with M.en((34.5, 32.5, H)):
        for i in range(10): [garrafa(M, (-1.85 + i * .41, -.2 + j * .42, .1), "pintura_gris" if (i + j) % 4 else "pintura_verde", 1.5, .15) for j in range(2)]
        for x in (-2.15, 2.15): M.viga((x, -.55, 0), (x, -.55, 1.9), .08, .08, MOVIL); M.viga((x, .55, 0), (x, .55, 1.9), .08, .08, MOVIL)
        [M.viga((-2.15, y, z), (2.15, y, z), .05, .07, MOVIL) for y in (-.55, .55) for z in (.55, 1.15, 1.9)]; M.caja((-2.2, -.6, 0), (2.2, .6, .1), MOVIL); M.calco("n2", (0, -.6, 1.52), (0, -1, 0), .32); M.tubo([(-2.1, .1, 1.74), (2.1, .1, 1.74)], .025, "cobre", 6); M.col((-2.2, -.6, 0), (2.2, .6, 1.9))
    for k, (x, y, rz, nc) in enumerate(((41.4, 24.2, 8, 5), (43.2, 25.6, -14, 3), (40.6, 26.6, 40, 2))):  # pallets con ladrillo refractario para reponer
        with M.en((x, y, H), rz=rz):
            pallet(M, (0, 0, 0)); M.caja((-.56, -.46, .142), (.56, .46, .142 + nc * .2), "ladrillo_refractario", bd=.7); M.caja((-.56, -.46, .142 + nc * .2), (.1, .2, .142 + nc * .2 + .1), "ladrillo_refractario", bd=.7); M.col((-.6, -.5, 0), (.6, .5, .2 + nc * .2))
    for k in range(9): x, y = 41.8 + R.uniform(-2.4, 2.4), 22.6 + R.uniform(-.8, .6); _suelto(M, (x, y, H), (.3, .15, .1), R.uniform(0, 180), "ladrillo_refractario")
    # ---- (-Y): tijera elevadora, cajones, refugio con extintores, ducha de emergencia, manga de viento
    with M.en((-34.5, -33, H), rz=24): tijera(M, 3.2)
    cajon(M, (-43.6, -25.6, H), (2.4, 1.6, 1.4), 12, col=True); cajon(M, (-41.2, -27.6, H), (1.4, 1.1, 1.0), -20, col=True); cajon(M, (-43.4, -25.7, H + 1.4), (1.2, 1.0, .8), 30); pallet(M, (-46.6, -30.4, H), 10); [tacho(M, (-46.9 + i * .62, -30.7 + j * .6, H + .142), ("pintura_azul", "oxidado", "pintura_azul", "pintura_gris")[i * 2 + j], n=18) for i in range(2) for j in range(2)]; tacho(M, (-44.4, -32.4, H), "oxidado", 30, volcado=True, n=18)
    with M.en((27.5, -36.5, H)):  # refugio
        M.caja((-2.85, 0, 0), (2.85, .3, 2.5), "bloque", sin="xXz", paso=2.0, col=True, bd=.4); [M.caja((s_ * 3.0 - .15, -2.4, 0), (s_ * 3.0 + .15, .3, 2.5), "bloque", paso=2.0, col=True, bd=.4) for s_ in (-1, 1)]; M.caja((-3.4, -2.8, 2.5), (3.4, .5, 2.72), hc, paso=2.4, bd=.6); M.calco("salida", (-1.6, 0, 1.9), (0, -1, 0), .3); [matafuego(M, (.4 + i * .5, 0, 1.0), 0, i == 0) for i in range(3)]; M.caja((-2.6, -.5, .42), (-.4, -.06, .48), "madera_vieja"); [M.caja((x - .05, -.46, 0), (x + .05, -.1, .42), AO_) for x in (-2.3, -.7)]; farolito(M, (0, 0, 2.2), (0, -1, 0)); M.calco("humedad_0", (1.8, -.001, 1.4), (0, -1, 0), 1.8, sep=.01); M.calco("marcador_2", (-2.3, -.001, 1.5), (0, -1, 0), .3, sep=.012)
    with M.en((36.6, -38.6, H)): M.cil((0, 0, 0), (0, 0, 2.3), .035, "pintura_verde", 8); M.tubo([(0, 0, 2.2), (0, -.55, 2.25)], .03, "pintura_verde", 8); M.cil((0, -.55, 2.2), (0, -.55, 2.12), .05, "plastico_amarillo", 14, r1=.15); M.caja((-.25, -.3, .9), (.25, .02, 1.0), "plastico_amarillo", ch=.03); M.caja((-.5, -.9, 0), (.5, .1, .06), "chapa_diamante"); M.calco("h2o", (0, -.036, 1.7), (0, -1, 0), .16); M.caja((-.22, -.045, 1.45), (.22, -.03, 1.95), "pintura_verde")
    _manga(M, (-49.4, 41.8, H), 7.0)
    # ---- cubiertas viejas de tope, conos, hidrantes, bolardos, camaras, mastiles
    for x, y in ((46.6, -14.2), (46.6, 14.2), (12.9, -29), (-12.9, 29)): [neumatico(M, (x + R.uniform(-.1, .1), y + R.uniform(-.1, .1), H + .16 + i * .32), .62, .34, n=20) for i in range(2 if x > 40 else 1)]
    for x, y in ((-12.4, -27.5), (12.4, 27.5), (47.6, 17.2), (-37.6, 11.4)): M.cil((x, y, H), (x, y, H + .8), .12, "pintura_roja", 12); M.esfera((x, y, H + .8), .14, "pintura_roja", 12); M.cil((x - .26, y, H + .58), (x + .26, y, H + .58), .065, "pintura_roja", 10)
    for x, y, c in ((19.5, 12.6, 0), (21, 13.4, 1), (-14.6, 22.4, 0), (49.4, -11.6, 0), (49.4, 11.6, 0)): cono(M, (x, y, H), caido=bool(c), rz=40 * x)
    for sy in (-1, 1): [bolardo(M, (x, sy * 13.0, H)) for x in (49, 50.6)]
    for p in ((-15.6, -24.6), (15.6, 24.6), (17, -24.6), (-46, 9.2)): _camara(M, (*p, H), (0, 0, H + 12))
    for sg in (-1, 1): _camara(M, (sg * (T + E * .5), -YE + 3, 3.55), (0, 0, 6), .9)
    for x, y in ((-49.2, -41.2), (49.2, -41.2), (49.2, 41.2), (-36.5, 41.4), (-49.2, -13.5), (47.5, 28)): mastil_luz(M, (x, y, H), 15, (0, 0, H + 34), 3, 1.0, .17)
    with M.en((T - .06, -36, 0), rz=-90): gatera(M, H, True)
    with M.en((-T + .06, 36, 0), rz=90): gatera(M, H, True)
    for sg in (-1, 1): [farolito(M, (sg * T, y, 6.2), (-sg, 0, 0), False, .5) for y in (-38, 38)]
    # ---- pasto seco en las juntas de los taludes y al pie
    for k in range(26): s_ = R.choice((-1, 1)); x = R.uniform(-60, 60); mata(M, (x, s_ * (BY + R.uniform(.1, .5)), 0), R.uniform(.3, .7), 7) if abs(x) > 14 and not (s_ < 0 and (28 < x < 40 or -43 < x < -33)) else None
    for k in range(14): z = R.uniform(1, 9); s_ = R.choice((-1, 1)); x = R.uniform(14, 48) * R.choice((-1, 1)); mata(M, (x, s_ * (BY - (BY - Y) * z / H), z), R.uniform(.25, .5), 6)
    for k in range(12): x = R.uniform(-48, 48); s_ = R.choice((-1, 1)); abs(x) > 14 and M.calco(("negro_chorreado_0", "oxido_chorreado_1", "negro_chorreado_1", "humedad_0")[k % 4], (x, s_ * (Y + 1.9), H - 2.1), (0, s_ * .74, .67), R.uniform(2.4, 4.2), sep=.04)
def _manga(M, p, h, k=1.0, d=(1, -.4, -.28)):
    """Manga de viento desteñida sobre un cano; k: escala de la tela."""
    with M.en(p):
        c = (0, 0, h - .3 * k); M.cil((0, 0, 0), (0, 0, h), .07 * k ** .5, GA, 10, r1=.045 * k ** .5); K = [(a * k, q * k) for a, q in ((0, .42), (.6, .36), (1.2, .33), (1.8, .28), (2.4, .24), (3.0, .2))]
        for i, ((a, r0), (b, r1)) in enumerate(zip(K[:-1], K[1:])): M.torno([(r0, a), (r1, b)], "tela_naranja" if i % 2 == 0 else "tela_gris", 12, c=c, eje=d); M.torno([(r1 * .98, b), (r0 * .98, a)], "tela_naranja" if i % 2 == 0 else "tela_gris", 12, c=c, eje=d)
        M.toro(c, .42 * k, .02 * k ** .5, "acero", 14, 5, eje=d)
def _suelto(M, p, t, rz, m):
    with M.en(p, rz=rz): M.caja((-t[0] / 2, -t[1] / 2, 0), (t[0] / 2, t[1] / 2, t[2]), m)

# ================================================================= mesa de lanzamiento gigante (Ddef 9 m, alto 9 m)
def _col_anillo(M, r0, r1, z0, z1, paso=1.2):
    """Colisionador de un anillo: por franjas de 'paso' metros."""
    n = math.ceil(2 * r1 / paso)
    for i in range(n):
        a = -r1 + 2 * r1 * i / n; b = a + 2 * r1 / n; y = min(abs(a), abs(b)) if a * b > 0 else 0; y2 = max(abs(a), abs(b)); X = math.sqrt(max(0, r1 * r1 - ((y + y2) / 2) ** 2)); x = math.sqrt(max(0, r0 * r0 - y2 * y2))
        if x > .2: M.col((-X, a, z0), (-x, b, z1)); M.col((x, a, z0), (X, b, z1))
        else: M.col((-X, a, z0), (X, b, z1))
def mesa_grande(M):
    """Anillo de 9 m de luz sobre seis patas abiertas, con doce mordazas, anillo de agua, desconexion rapida (-X) y escalera (+X)."""
    m = "pintura_gris"; Ri, Ro, z0, z1, RC = 4.95, 8.0, 5.4, 8.9, 4.5; R = M.rnd; P = lambda r, a, z: (r * math.cos(a * RAD), r * math.sin(a * RAD), z)
    # ---- seis patas: cano principal, dos tornapuntas, zapata con anclajes, camisa contra el fuego
    for k in range(6):
        with M.en(rz=30 + 60 * k):
            M.caja((10.9, -1.5, 0), (14.0, 1.5, .28), "hormigon", ch=.05); M.caja((11.1, -1.25, .28), (13.8, 1.25, .42), AO_, bd=.8); a, b = V(12.45, 0, .42), V(7.05, 0, 5.75); d = C._u(b - a); M.cil(a, b, .78, m, 26, cortes=[.1, .3, .6, .85]); M.cil(a, a + d * .7, .8, "oxidado", 26, tapas=""); M.cil(a + d * .7, a + d * .82, .86, AO_, 26); M.cil(b - d * 1.5, b - d * 1.35, .86, AO_, 26)
            for s_ in (-1, 1):
                q = V(7.45 * math.cos(.33), s_ * 7.45 * math.sin(.33), 5.6); M.cil(a + V(-.35, s_ * .55, .1), q, .3, m, 14, cortes=[.15, .5, .85]); M.cil(q - C._u(q - a) * .5, q, .36, AO_, 14); [M.poli3([(12.45 + g * .7, s_ * .05, .42), (12.45 + g * 1.25, s_ * .05, .42), (12.45 + g * (.35 if g > 0 else .9), s_ * .05, 1.35 if g > 0 else 1.75)][::g * s_], m) for g in (-1, 1)]
            [M.cil((12.45 + x, y, .42), (12.45 + x, y, .6), .06, "oxidado", 6) for x in (-1.15, -.4, .4, 1.15) for y in (-1.05, 1.05)]; F, L = C._marco(a, b, (1, 0, 0))
            with M.en(M=F): M.torno([(.9, 1.4), (.9, L - 1.9)], AO_, 14, ang=(200, 340)); M.torno([(.87, L - 1.9), (.87, 1.4)], AO_, 14, ang=(200, 340)); [M.torno([(.9, z), (.94, z), (.94, z + .1), (.9, z + .1)], "oxidado", 14, ang=(198, 342)) for z in (1.5, 3.2, L - 2.1)]
            g = C._u((.702, 0, .711)); M.calco("num_%d" % (k + 1), a + d * 2.5 + g * .78, g, .62, sep=.012); M.calco("oxido_1", (11.6, .2, .425), (0, 0, 1), 1.3, sep=.006); peligro(M, (13.82, -1.2, .35), (13.82, 1.2, .35), .12, (1, 0, 0), .2)
        c = P(12.4, 30 + 60 * k, 0); M.col((c[0] - 1.4, c[1] - 1.4, 0), (c[0] + 1.4, c[1] + 1.4, .42)); [M.col(V(*P(r, 30 + 60 * k, z)) - (.75, .75, .9), V(*P(r, 30 + 60 * k, z)) + (.75, .75, .9)) for r, z in ((11.9, 1.2), (10.4, 2.6), (8.9, 4.1))]
    # ---- anillo cajon: pared de afuera rigidizada, tapa de chapa, bruto interior con escudos termicos
    M.torno([(Ro, z0 + .2), (Ro, z1 - .1), (Ro + .4, z1 - .1), (Ro + .4, z1), (6.0, z1), (Ri, z1), (Ri, z0 + .6), (Ri + .7, z0), (Ro - .2, z0), (Ro, z0 + .2)], [m, m, "pintura_naranja", "chapa_diamante", "acero", AO_, AO_, "hollin", AO_], 60, arista=25, bd=.5); _col_anillo(M, Ri, Ro + .4, z0, z1)
    for k in range(48):
        with M.en(rz=7.5 * k): M.caja((Ro, -.03, z0 + .25), (Ro + .3, .03, z1 - .1), m, sin="xZ", bd=.8)
    [M.torno([(Ro, z - .05), (Ro + .3, z - .05), (Ro + .3, z + .05), (Ro, z + .05)], m, 48, bd=.8) for z in (z0 + .3, 7.1)]
    for k in range(24):  # escudos de adentro, uno cambiado cada tanto y uno faltante
        with M.en(rz=15 * k + 7.5):
            w = Ri * math.tan(7 * RAD); mm = "inconel" if k in (3, 11, 12, 19) else "acero_rojo" if k == 7 else AO_
            if k != 16: M.caja((Ri - .1, -w, z0 + .75), (Ri - .04, w, z1 - .12), mm, bd=.8); [M.cil((Ri - .1, y, z), (Ri - .14, y, z), .035, "acero", 6) for y in (-w * .8, w * .8) for z in (z0 + 1.0, z1 - .4)]
    for k in range(12): M.calco("quemadura_%d" % (k % 2), P(6.9, 30 * k + R.uniform(-8, 8), z1), (0, 0, 1), R.uniform(1.6, 2.6), R.uniform(0, 360), sep=.008 + k * .0006)
    # ---- doce mordazas: zapata, horquilla, cilindro hidraulico y flexibles (el brazo que abre es otra malla)
    for k in range(12):
        a = 30 * k + 15; M.eng("mordaza%d" % k, P(RC + .38, a, z1 + 1.19), Quaternion((0, 0, 1), a * RAD))
        with M.en(P(RC, a, z1), rz=a):
            M.caja((-.36, -.44, -.02), (1.05, .44, .1), "acero", ch=.02, bd=.9); [M.poli3([(x, s_ * .3, z) for x, z in ([(-.3, -.02), (.45, -1.5), (.45, -.02)] if s_ < 0 else [(-.3, -.02), (.45, -1.5), (.45, -.02)][::-1])], AO_) for s_ in (-1, 1)]; M.cuad((-.3, -.3, -.02), (-.3, .3, -.02), (.45, .3, -1.5), (.45, -.3, -1.5), AO_, n=(-1, 0, -1))
            [M.caja((.26, s_ * .28 - .08, .1), (.5, s_ * .28 + .08, 1.42), "pintura_naranja", ch=.03, bd=.8) for s_ in (-1, 1)]; M.cil((1.05, 0, .24), (.62, 0, 1.15), .12, m, 14); M.cil((.74, 0, .9), (.54, 0, 1.32), .06, "inox_pulido", 10); M.caja((.88, -.24, .1), (1.28, .24, .36), AO_, ch=.02); M.tubo([(1.1, .12, .3), (1.5, .25, .16), (1.78, .2, .07)], .03, "goma", 6, codo=.1); M.tubo([(1.1, -.12, .3), (1.5, -.22, .16), (1.95, -.2, .07)], .03, "goma", 6, codo=.1); M.calco("no_tocar", (.38, -.361, .8), (0, -1, 0), .2); M.numero(k + 1, (1.65, -.7, .0), (0, 0, 1), .34, -90, sep=.006)
    [M.toro((0, 0, z1 + .06), q, .035, "cobre", 72, 5) for q in (6.3, 6.47)]
    for k in range(24): a0, a1 = 15 * k, 15 * k + 15; peligro(M, P(5.72, a0 + 1, z1), P(5.72, a1 - 1, z1), .2, paso=.34, sep=.005) if M.q == 0 and k % 6 != 5 else None
    # ---- anillo de agua con rociadores y bajadas
    M.toro((0, 0, 6.35), 8.85, .27, "pintura_roja", 48, 10)
    for k in range(24):
        with M.en(rz=15 * k + 7.5): M.caja((Ro, -.05, 6.3), (8.65, .05, 6.4), AO_); rociador(M, (8.75, 0, 6.12), (-.55, 0, -1), .075)
    for a in (118, 238):
        q = V(*P(9.6, a, 0)); M.cil(P(8.85, a, 6.35), P(9.6, a, 6.35), .24, "pintura_roja", 14); M.tubo([P(9.55, a, 6.35), P(9.75, a, 6.35), P(9.75, a, .5), P(12.6, a, .5)], .24, "pintura_roja", 14, codo=.5); valvula(M, P(9.75, a, 2.2), .24, (0, 0, 1), P(1, a, 0), "pintura_roja", "pintura_negra", largo=1.8); brida(M, P(12.6, a, .5), P(1, a, 0), .24, "pintura_roja", pernos=8); brida(M, P(9.75, a, 4.2), (0, 0, 1), .24, "pintura_roja", pernos=8); M.caja(V(*P(11.4, a, .14)) - (.35, .35, .14), V(*P(11.4, a, .14)) + (.35, .35, .1), "hormigon")
    # ---- desconexion rapida en -X: campana blindada con canos que suben de la cubierta
    with M.en(rz=180):
        S = [[(6.7, -1.7, z1), (9.7, -1.7, z1), (9.7, 1.7, z1), (6.7, 1.7, z1)], [(6.0, -1.7, 11.0), (9.7, -1.7, 11.0), (9.7, 1.7, 11.0), (6.0, 1.7, 11.0)], [(5.55, -1.5, 12.0), (8.9, -1.5, 12.7), (8.9, 1.5, 12.7), (5.55, 1.5, 12.0)]]; M.loft(S, "pintura_blanca", tapas=(True, True), liso=10, bd=.6); [M.viga(S[i][j], S[i + 1][j], .16, .16, "pintura_naranja") for i in range(2) for j in range(4)]; [M.viga(S[2][j], S[2][(j + 1) % 4], .16, .16, "pintura_naranja") for j in range(4)]; M.col((6.2, -1.7, z1), (9.7, 1.7, 12.6))
        M.caja((5.15, -1.1, 9.7), (6.15, 1.1, 11.5), AO_, ch=.05); M.caja((4.75, -.85, 9.9), (5.15, .85, 11.3), "acero", ch=.04, bd=.9); [M.cil((4.75, y, z), (4.6, y, z), q, "laton", 16) for y, z, q in ((-.42, 10.75, .2), (.42, 10.75, .17), (-.45, 10.2, .1), (0, 10.2, .08), (.4, 10.2, .1))]; [M.cil((5.2, s_ * .95, 9.5), (6.8, s_ * .95, 9.5), .1, "inox_pulido", 10) for s_ in (-1, 1)]
        for y, q, mm in ((-.85, .36, "pintura_blanca"), (0, .3, "pintura_naranja"), (.7, .16, GA), (1.15, .1, "acero")): M.tubo([(13.5, y, .8), (10.6, y, .8), (10.6, y, 10.2), (9.6, y, 10.2)], q, mm, 16, codo=q * 2.6); [brida(M, p, e, q, "acero", pernos=8 if q > .15 else 0) for p, e in (((13.5, y, .8), (1, 0, 0)), ((10.6, y, 4.0), (0, 0, 1)), ((10.6, y, 8.0), (0, 0, 1)))]
        valvula(M, (12.2, -.85, .8), .36, m="pintura_blanca", largo=1.7); valvula(M, (12.2, 0, .8), .3, m="acero", largo=1.7); [M.viga((x, -1.4, z), (x, 1.4, z), .14, .14, AC) for x, z in ((10.6 + .45, 3.2), (10.6 + .45, 7.2))]; [M.viga((11.05, y, .0), (11.05, y, 9.4), .2, .2, AC, (0, 1, 0)) for y in (-1.45, 1.45)]; [M.viga((11.05, y, 7.2), (Ro + .3, y, 7.2), .16, .16, AC) for y in (-1.45, 1.45)]
        M.calco("umbilical", (7.9, -1.701, 10.1), (0, -1, 0), .5, sep=.006); M.calco("lox", (10.6, -.85 - .365, 6.0), (0, -1, 0), .32, 90); M.calco("peg_estrella", (8.9, 1.701, 10.3), (0, 1, 0), .6, 10, sep=.006); M.calco("negro_chorreado_0", (7.2, -1.701, 9.9), (0, -1, 0), 1.5, sep=.008); M.calco("negro_chorreado_1", (8.8, 1.701, 9.9), (0, 1, 0), 1.6, sep=.008)
    # ---- escalera en +X hasta la pasarela, barandas, luces, cajas de conexiones
    with M.en((12.35, 0, 0), rz=-90): torre_escalera(M, 2.5, 5.6, 0, z1, z1 / 2, 1.1, AC, n=23); [M.viga((x, y, 0), (x, y, z1 + 1.0), .14, .14, AC, (0, 1, 0)) for x in (-1.3, 1.3) for y in (-2.85, 2.85)]; [M.viga((x, -2.85, a), (x, 2.85, b), .08, .08, AC, None, False) for x in (-1.3, 1.3) for a, b in ((.2, z1 / 2), (z1 / 2 + .1, z1 - .1))]; [M.viga((x, -2.85, z), (x, 2.85, z), .1, .12, AC, None, False) for x in (-1.3, 1.3) for z in (z1 / 2 - .06, z1 - .06, z1 + .94)]; [M.viga((-1.3, y, z), (1.3, y, z), .1, .12, AC, None, False) for y in (-2.85, 2.85) for z in (z1 / 2 - .06, z1 + .94)]; [M.caja((x - .3, y - .3, 0), (x + .3, y + .3, .05), "oxidado") for x in (-1.3, 1.3) for y in (-2.85, 2.85)]
    M.caja((Ro + .3, -1.1, z1 - .07), (9.6, 1.1, z1), "chapa_diamante"); M.col((Ro + .3, -1.1, z1 - .2), (9.6, 1.1, z1)); baranda(M, [(Ro + .3, -1.1, z1), (9.55, -1.1, z1)], paso=1.2); baranda(M, [(Ro + .3, 1.1, z1), (9.55, 1.1, z1)], paso=1.2)
    for a0, a1 in ((8, 166), (194, 352)): baranda(M, [P(Ro + .3, mezcla(a0, a1, i / 10), z1) for i in range(11)], paso=1.6)
    for k, a in enumerate((45, 135, 225, 315)): p = V(*P(7.6, a, z1)); M.cil(p, p + V(0, 0, 1.3), .05, GA, 8); reflector(M, p + V(0, 0, 1.55), P(-1, a, 1.1), .66, luz=True)
    for k, a in enumerate((52, 75, 98, 205, 232, 304, 318)):
        with M.en(rz=a): M.caja((Ro + .3, -.45, 7.3), (Ro + .62, .45, 8.5), "pintura_crema" if k % 3 == 0 else "pintura_gris_osc", ch=.02); M.tubo([(Ro + .45, .2, 7.3), (Ro + .45, .2, 6.9), (Ro + .3, .2, 6.75)], .03, GA, 6, codo=.08); M.calco("alto_voltaje", (Ro + .621, 0, 8.1), (1, 0, 0), .3)
    for k in range(20): a = R.uniform(0, 360); M.calco(("oxido_chorreado_0", "negro_chorreado_0", "oxido_chorreado_2", "negro_chorreado_1")[k % 4], P(Ro + .31, 3.75 + 7.5 * int(a / 7.5), 8.1), P(1, 3.75 + 7.5 * int(a / 7.5), 0), 1.3, ancho=.6, sep=.0) if k % 2 else M.calco("hollin_%d" % (k // 2 % 2), P(Ro + .01, 3.75 + 7.5 * int(a / 7.5), 6.5), P(1, 3.75 + 7.5 * int(a / 7.5), 0), 1.5, ancho=.8, sep=.01)
    with M.en(rz=270): M.caja((Ro + .28, -2.3, 7.25), (Ro + .36, 2.3, 8.45), "pintura_blanca", ch=.02, bd=.8); letras(M, "MESA 02", (Ro + .36, 0, 7.85), (1, 0, 0), .78, "pintura_azul", .03, .0); [M.cil((Ro + .36, y, z), (Ro + .385, y, z), .035, "oxidado", 6) for y in (-2.18, 2.18) for z in (7.37, 8.33)]; M.calco("oxido_chorreado_0", (Ro + .361, -2.0, 7.75), (1, 0, 0), .8, sep=.006)
    M.eng("arriba", (0, 0, z1 + .1), None, 2 * RC)
def mordaza_grande(M):
    """Brazo de las mordazas de la mesa grande: mismo mecanismo que el de la mesa media, 1,65 veces mas grande."""
    with M.en(esc=1.65): mordaza(M)

# ================================================================= torre de captura (12 x 12 m)
WC = 5.4                                # semidistancia entre ejes de columnas
def _cap_columnas(M, L, z0=0.0):
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * WC, sy * WC; M.viga((x, y, z0), (x, y, L), 1.1, 1.1, AC, (0, 1, 0), False, cortes=1.5, bd=.6); M.col((x - .55, y - .55, z0), (x + .55, y + .55, L))
            M.viga((x + sx * .69, y, z0), (x + sx * .69, y, L), .3, .28, "acero", (0, 1, 0), False, cortes=1.5, bd=.9); M.viga((x + sx * .86, y, z0), (x + sx * .86, y, L), .52, .07, "acero", (0, 1, 0), False, cortes=1.5, bd=.9)
            M.viga((x, y + sy * .6, z0), (x, y + sy * .6, L), .4, .1, AO_, (1, 0, 0), False, cortes=3)
def captura_tramo(M, L=12.0):
    """Tramo de 12 m exactos, apilable: columnas de 1,1 m con rieles, arriostres en X, escalera, ascensor y canos adentro."""
    W, m = WC, AC; R = M.rnd; _cap_columnas(M, L); K = [((lambda t, z, s_=s_: (s_ * W, t, z)) if e else (lambda t, z, s_=s_: (t, s_ * W, z)), (0, 1, 0) if e else (1, 0, 0), (s_, 0, 0) if e else (0, s_, 0)) for e in (0, 1) for s_ in (-1, 1)]
    for f, d, n in K:
        M.viga(f(-W + .5, L - .35), f(W - .5, L - .35), .5, .7, m, (0, 0, 1), False, cortes=2.2); M.viga(f(-W + .5, L / 2 - .3), f(W - .5, L / 2 - .3), .36, .5, m, (0, 0, 1), False, cortes=2.2)
        for a, b in ((.1, L / 2 - .55), (L / 2 - .05, L - .7)):  # X por medio tramo, con placas de nudo
            M.viga(f(-W + .4, a), f(W - .4, b), .34, .34, m, n, False, cortes=2.4); M.viga(f(-W + .4, b), f(0, (a + b) / 2), .34, .34, m, n, False, cortes=2.4); M.viga(f(0, (a + b) / 2), f(W - .4, a), .34, .34, m, n, False, cortes=2.4)
            c = V(*f(0, (a + b) / 2)); q = V(*d) * .8 + V(*(abs(k) * .2 for k in n)) + V(0, 0, .5); M.caja(c - q, c + q, m, bd=.8)
            with M.hasta(0):
                for t in (-W + .55, W - .55):
                    for z in (a + .1, b - .1): c = V(*f(t * .93, z)); q = V(*d) * .5 + V(*(abs(k) * .19 for k in n)) + V(0, 0, .42); M.caja(c - q, c + q, m, bd=.8); [M.cil(c + V(*n) * .19 + V(*d) * .32 * g + V(0, 0, .26 * h), c + V(*n) * .24 + V(*d) * .32 * g + V(0, 0, .26 * h), .04, "acero_oscuro", 6) for g in (-1, 1) for h in (-1, 1)]
    for sx in (-1, 1):
        for sy in (-1, 1): M.caja((sx * W - .62, sy * W - .62, 6.6), (sx * W + .62, sy * W + .62, 6.72), m, bd=.8); M.caja((sx * W - .62, sy * W - .62, 6.76), (sx * W + .62, sy * W + .62, 6.88), m, bd=.8); [M.cil((sx * W + a * .58, sy * W + b * .58, 6.55), (sx * W + a * .58, sy * W + b * .58, 6.93), .03, "acero_oscuro", 6) for a, b in ((-1, -1), (1, -1), (-1, 1), (1, 1))] if M.q == 0 else None
    # ---- pisos de reja cada 6 m, barandas y luces
    he = (.7, -3.1, 3.5, 1.9); ha = (-4.1, -.3, -1.7, 2.3)
    for z in (L / 2, L):
        for sg, e in ((1, 0), (-1, .04)): M.plano("z", sg, z - e, -W + .35, -W + .35, W - .35, W - .35, "rejilla", None, [he, ha])
        [M.vigaI((x, -W + .3, z - .2), (x, W - .3, z - .2), .3, .16, m) for x in (-4.3, -1.55, .55, 3.65)]; [M.viga((-W + .3, y, z - .16), (W - .3, y, z - .16), .1, .2, m, None, False) for y in (-3.25, 2.05, 2.45)]; M.col((-W, -W, z - .3), (W, -3.1, z)); M.col((-W, 2.3, z - .3), (W, W, z)); M.col((-1.7, -3.1, z - .3), (.7, 2.3, z)); M.col((3.5, -3.1, z - .3), (W, 2.3, z)); M.col((-W, -3.1, z - .3), (-1.7, -.3, z))
        w = W - .42; baranda(M, [(-w, -w, z), (w, -w, z), (w, w, z), (-w, w, z), (-w, -w, z)], MOVIL, 1.1, 2.3); baranda(M, [(.62, 1.9, z), (.62, -3.15, z), (3.58, -3.15, z)], MOVIL, 1.1, 1.8, False); tubo_luz(M, (-.6, -4.0, z - .36), 1.5, 0, luz=z == L / 2)
    # ---- escalera continua (cuatro tiros de 3 m)
    with M.en((2.1, -.6, 0)): torre_escalera(M, 2.6, 4.8, 0, L, 3.0, 1.1, m, n=15)
    # ---- ascensor: guias, malla y puertas; montantes de propelente y bandejas en la cara -X
    for x, y in ((-4.0, -.2), (-1.8, -.2), (-4.0, 2.2), (-1.8, 2.2)): M.viga((x, y, 0), (x, y, L), .1, .1, GA, (0, 1, 0), False)
    for z in np.arange(1.5, L + .1, 1.5): [M.viga(a, b, .06, .07, GA, None, False) for a, b in (((-4, -.2, z), (-1.8, -.2, z)), ((-4, 2.2, z), (-1.8, 2.2, z)), ((-4, -.2, z), (-4, 2.2, z)))] if M.q < 2 else None
    if M.q < 2: [M.cuad((*a, .02), (*b, .02), (*b, L - .02), (*a, L - .02), "rejilla", doble=True) for a, b in (((-4, -.2), (-4, 2.2)), ((-4, 2.2), (-1.8, 2.2)), ((-4, -.2), (-1.8, -.2)))]
    [M.viga((x, y, 0), (x, y, L), .08, .1, "acero", (1, 0, 0), False) for x, y in ((-3.9, .9), (-1.9, 2.1))]
    for z in (0, L / 2): [M.caja((-1.84, a, z + .04), (-1.78, b, z + 2.2), "pintura_gris", bd=.4) for a, b in ((-.1, .98), (1.02, 2.1))]; M.caja((-1.86, -.2, z + 2.2), (-1.74, 2.2, z + 2.42), MOVIL); M.caja((-1.8, -.42, z + 1.05), (-1.74, -.26, z + 1.3), "pintura_gris_osc"); M.caja((-1.745, -.36, z + 1.2), (-1.735, -.32, z + 1.24), "led_verde")
    for y, r_, mm in ((-4.35, .36, "pintura_blanca"), (-3.35, .3, "pintura_naranja"), (-2.6, .2, "pintura_verde"), (-2.1, .12, GA), (-1.75, .08, "acero"), (-1.45, .08, "pintura_azul")):
        M.cil((-W + .1, y, 0), (-W + .1, y, L), r_, mm, 16 if r_ > .15 else 8, tapas="", cortes=3.0); brida(M, (-W + .1, y, 9.2), (0, 0, 1), r_, "acero", pernos=8 if r_ > .15 and M.q == 0 else 0)
    for z in (2.4, 5.0, 8.3, 11.0): M.caja((-W + .5, -4.85, z - .06), (-W + .62, -1.2, z + .06), GA); [M.torno([(q + .015, -.04), (q + .04, -.04), (q + .04, .04), (q + .015, .04)], GA, 12, ang=(-90, 90), c=(-W + .1, y, z)) for y, q in ((-4.35, .36), (-3.35, .3), (-2.6, .2))] if M.q == 0 else None
    bandeja(M, (-W + .5, 3.0, 0), (-W + .5, 3.0, L), .6, arriba=(1, 0, 0)); bandeja(M, (-W + .5, 3.9, 0), (-W + .5, 3.9, L), .45, arriba=(1, 0, 0), cables=3)
    # ---- cables de izaje del carro, por delante
    for y in (-.75, -.45, .45, .75): M.cil((W + 1.75, y, 0), (W + 1.75, y, L), .035, AO_, 6, tapas="")
    # ---- desgaste, carteles
    M.calco("lox", (-W + .1, -4.35 - .362, 7.6), (0, -1, 0), .34); M.calco("ch4", (-W + .1 + .302, -3.35, 7.6), (1, 0, 0), .3)
    for sy in (-1, 1): peligro(M, (W + .1, sy * (W + .551), 7.2), (W + .1, sy * (W + .551), 9.2), .5, (0, sy, 0), .5); M.calco("no_pisar", (W + .0, sy * (W + .552), 9.9), (0, sy, 0), .4)
    for k in range(14): sx, sy = R.choice((-1, 1)), R.choice((-1, 1)); a = R.uniform(1.0, 2.0); M.calco("oxido_chorreado_%d" % (k % 3) if k % 3 else "negro_chorreado_%d" % (k % 2), (sx * W + R.uniform(-.3, .3), sy * (W + .551), R.choice((6.5, 11.6)) - a / 2), (0, sy, 0), a, ancho=.55)
    matafuego(M, (-1.0, -W + .75, L / 2 + .02), 180, False); matafuego(M, (-1.0, -W + .75, .02), 180, False)
def captura_cima(M):
    """Remate de la torre de captura: poleas del carro, sala de maquinas, balizas y pararrayos."""
    W, m, z = WC, AC, 4.0; R = M.rnd
    for sx in (-1, 1):
        for sy in (-1, 1): x, y = sx * W, sy * W; M.viga((x, y, 0), (x, y, z - .12), 1.1, 1.1, m, (0, 1, 0), False, cortes=1.5, bd=.6); M.col((x - .55, y - .55, 0), (x + .55, y + .55, z)); M.viga((x + sx * .69, y, 0), (x + sx * .69, y, z - .8), .3, .28, "acero", (0, 1, 0)); M.viga((x + sx * .86, y, 0), (x + sx * .86, y, z - .8), .52, .07, "acero", (0, 1, 0)); M.caja((x + sx * .55, y - .4, z - .8), (x + sx * 1.05, y + .4, z - .3), "pintura_roja", ch=.03)
    for e in (0, 1):
        for s_ in (-1, 1):
            f = (lambda t, h: (s_ * W, t, h)) if e else (lambda t, h: (t, s_ * W, h)); n = (s_, 0, 0) if e else (0, s_, 0); M.viga(f(-W + .5, z - .47), f(W - .5, z - .47), .5, .7, m, (0, 0, 1), False, cortes=2.2); M.viga(f(-W + .4, .1), f(0, z - .7), .3, .3, m, n, False); M.viga(f(W - .4, .1), f(0, z - .7), .3, .3, m, n, False)
    M.plano("z", 1, z, -W - .6, -W - .6, W + .6, W + .6, "chapa_diamante", 2.2, [(.7, -3.1, 3.5, 1.9)]); M.plano("z", -1, z - .1, -W - .6, -W - .6, W + .6, W + .6, "pintura_gris_osc", 2.2, [(.7, -3.1, 3.5, 1.9)]); q = W + .6; [M.caja((min(a[0], b[0]) - .03, min(a[1], b[1]) - .03, z - .3), (max(a[0], b[0]) + .03, max(a[1], b[1]) + .03, z + .02), MOVIL, bd=.8) for a, b in (((-q, -q), (q, -q)), ((q, -q), (q, q)), ((q, q), (-q, q)), ((-q, q), (-q, -q)))]
    M.col((-q, -q, z - .3), (q, -3.1, z)); M.col((-q, 1.9, z - .3), (q, q, z)); M.col((-q, -3.1, z - .3), (.7, 1.9, z)); M.col((3.5, -3.1, z - .3), (q, 1.9, z))
    with M.en((2.1, -.6, 0)): torre_escalera(M, 2.6, 4.8, 0, z, 2.0, 1.1, m, n=10)
    w = q - .1; baranda(M, [(w, 1.8, z), (w, w, z), (-w, w, z), (-w, -w, z), (w, -w, z), (w, -1.8, z)], MOVIL, 1.1, 2.0); baranda(M, [(.62, 1.9, z), (.62, -3.15, z), (3.58, -3.15, z), (3.58, 1.9, z)], MOVIL, 1.1, 1.8, False)
    # ---- portico de poleas que asoma por delante, tambor y sala de maquinas
    for y in (-1.25, 1.25): M.viga((-4.6, y, z + 1.5), (W + 2.6, y, z + 1.5), .5, .9, "pintura_naranja", (0, 0, 1), cortes=2.0, bd=.6); [M.viga((x, y, z), (x, y, z + 1.1), .5, .5, "pintura_naranja", (0, 1, 0)) for x in (-3.8, W - .2)]; M.viga((W - .4, y, z + .1), (W + 1.6, y, z + 1.1), .26, .26, "pintura_naranja")
    for y in (-.6, .6): M.torno([(.55, -.2), (.72, -.2), (.6, -.1), (.6, .1), (.72, .2), (.55, .2)], "acero", 26, c=(W + 1.15, y, z + 1.65), eje=(0, 1, 0), arista=30); M.torno([(.0, .1), (.55, .1)][::-1], "pintura_gris_osc", 26, c=(W + 1.15, y, z + 1.65), eje=(0, 1, 0)); M.torno([(.0, -.1), (.55, -.1)], "pintura_gris_osc", 26, c=(W + 1.15, y, z + 1.65), eje=(0, 1, 0))
    M.cil((W + 1.15, -1.5, z + 1.65), (W + 1.15, 1.5, z + 1.65), .14, "acero", 12); [M.barra((W + 1.75, y, 0), (W + 1.75, y, z + 1.65), .035, AO_, 6) for y in (-.75, -.45, .45, .75)]; [M.barra((W + 1.15, y, z + 2.25), (-2.2, y, z + 2.3), .035, AO_, 6) for y in (-.75, -.45, .45, .75)]
    M.caja((-4.9, -2.1, z), (-1.3, 2.1, z + 3.1), "chapa_blanca", ch=.03, bd=.5); M.caja((-5.1, -2.3, z + 3.1), (-1.1, 2.3, z + 3.28), "pintura_azul", bd=.6); M.caja((-4.92, -2.12, z + 2.45), (-1.28, 2.12, z + 2.75), "pintura_naranja"); M.col((-4.9, -2.1, z), (-1.3, 2.1, z + 3.2)); puerta(M, (-3.6, -2.1, z), w=.95, m="pintura_gris", cartel="personal"); M.calco("alto_voltaje", (-2.4, -2.11, z + 1.6), (0, -1, 0), .4); aire(M, (-3.4, .6, z + 3.28), (1.6, 1.2, .9), 0, 1); celosia_aire(M, (-4.9, 0, z + 1.5), (-1, 0, 0), 1.8, 1.3, "pintura_gris", .2, .08); M.calco("negro_chorreado_1", (-2.0, -2.11, z + 2.2), (0, -1, 0), 1.2)
    # ---- mastil pararrayos, balizas, antenas, pescante de mantenimiento
    p = V(-3.9, 4.4, z); M.cil(p, p + V(0, 0, 5), .22, GA, 14, r1=.16); M.cil(p + V(0, 0, 5), p + V(0, 0, 15), .15, "fibra_vidrio", 12, r1=.06); M.cil(p + V(0, 0, 15), p + V(0, 0, 17), .025, "cobre", 6, r1=.008); [M.barra(p + V(0, 0, 4.6), p + V(2.0 * math.cos(a), 1.4 * math.sin(a), 0), .012, "acero", 4) for a in (0, 2.1, 4.2)]; M.tubo([p + V(.2, 0, 14.8), p + V(.35, .1, 6), p + V(.4, .3, .2)], .015, "cobre", 5); M.eng("punta", p + V(0, 0, 17))
    for sx, sy in ((-1, -1), (1, -1), (1, 1)): M.cil((sx * w, sy * w, z), (sx * w, sy * w, z + 1.5), .05, GA, 8); M.cil((sx * w, sy * w, z + 1.5), (sx * w, sy * w, z + 1.95), .15, "led_rojo", 14)
    [M.cil((4.4 + i * .5, 4.6, z), (4.4 + i * .5, 4.6, z + 3.2 - i * .7), .03, "plastico_blanco", 6) for i in range(3)]; yagi(M, (4.4, 4.6, z + 2.0), (.4, 1, .1), 1.2)
    with M.en((4.2, -4.4, z)): M.cil((0, 0, 0), (0, 0, 2.6), .14, "pintura_naranja", 12); M.viga((0, 0, 2.6), (2.6, -2.2, 3.4), .18, .22, "pintura_naranja"); M.barra((2.5, -2.1, 3.3), (2.5, -2.1, 1.4), .015, AO_, 4); M.caja((2.4, -2.2, 1.0), (2.6, -2.0, 1.4), MOVIL, ch=.02)
    for a, d in (((w, 3.6, z + 1.3), (1, .2, -.9)), ((w, -3.6, z + 1.3), (1, -.2, -.9))): reflector(M, a, d, .8, luz=True)
    for k in range(6): mancha(M, (R.uniform(-1, 5), R.uniform(2.4, 5) * R.choice((-1, 1)), z), ("aceite", "oxido", "humedad")[k % 3], R.uniform(.7, 1.6), sep=.006 + k * .0005)

# ================================================================= carro y brazos de captura
def _reticula(M, S, m, c=.3, d=.18, caras=(0, 1, 2, 3), marcos=True, equis=()):
    """Celosia sobre secciones S[i] de 4 puntos: cordones de lado c, diagonales y marcos de lado d. equis: caras con diagonales cruzadas."""
    S = [np.asarray(s_, float) for s_ in S]; e = C._u(S[-1].mean(0) - S[0].mean(0))
    for j in range(4):
        for i in range(len(S) - 1): M.viga(S[i][j], S[i + 1][j], c, c, m, C._u(S[i][j] - S[i].mean(0)), False, bd=.6)
    for j in caras:
        k = (j + 1) % 4
        for i, s_ in enumerate(S):
            n = C._u(np.cross(e, s_[k] - s_[j]))
            if marcos and (M.q < 2 or i % 2 == 0): M.viga(s_[j], s_[k], d, d, m, n, False)
            if i < len(S) - 1: a, b = (j, k) if i % 2 else (k, j); M.viga(s_[a], S[i + 1][b], d, d, m, n, False); (j in equis and M.q < 2) and M.viga(s_[b], S[i + 1][a], d * .96, d * .86, m, n, False)
def _rueda_riel(M, p, eje, R, w):
    p, e = V(*p), V(*eje); M.torno([(R * .9, -w / 2), (R, -w * .4), (R, w * .4), (R * .9, w / 2)], "acero", 22, c=p, eje=e, arista=50); [M.torno([(0, s_ * w / 2), (R * .9, s_ * w / 2)][::-s_], "pintura_naranja", 22, c=p, eje=e) for s_ in (-1, 1)]; M.cil(p - e * (w / 2 + .16), p + e * (w / 2 + .16), R * .28, "acero", 10)
def captura_carro(M):
    """Carro que abraza la torre de captura y sube por sus rieles (z=0 en el borde de abajo, 9 m de alto). Los brazos van en brazo0 (-Y) y brazo1 (+Y)."""
    m = "pintura_gris_osc"; xf, xb, ys, R = 7.85, -7.55, 7.2, M.rnd; HB = 5.9
    # ---- dos anillos cajon y montantes
    for z in (1.0, 8.0):
        M.caja((xf - .45, -ys - .45, z - .5), (xf + .45, ys + .45, z + .5), m, paso=2.0, ch=.03, bd=.7); M.caja((xb - .4, -ys - .45, z - .45), (xb + .4, ys + .45, z + .45), m, paso=2.0, ch=.03, bd=.7); [M.caja((xb + .4, s_ * ys - .4, z - .45), (xf - .45, s_ * ys + .4, z + .45), m, paso=2.0, sin="xX", bd=.7) for s_ in (-1, 1)]
        for x in np.arange(-6, 6.6, 2.0): [M.caja((x - .03, s_ * ys - .46, z - .5), (x + .03, s_ * ys + .46, z + .5), m, bd=.8) for s_ in (-1, 1)] if M.q == 0 else None
        for y in np.arange(-6.4, 6.5, 1.6): M.caja((xf - .5, y - .03, z - .55), (xf + .5, y + .03, z + .55), m, bd=.8) if M.q == 0 else None
    for s_ in (-1, 1):
        M.caja((xf - .4, s_ * HB - .55, 1.5), (xf + .55, s_ * HB + .55, 7.5), m, sin="zZ", paso=1.6, bd=.7); M.viga((xb, s_ * ys, 1.4), (xb, s_ * ys, 7.6), .7, .7, m, (0, 1, 0), False, cortes=2.0); M.viga((xf, s_ * 1.9, 1.5), (xf, s_ * 1.9, 7.5), .5, .5, m, (0, 1, 0), False, cortes=2.0)
        for a, b in (((-6.9, 1.5), (-.2, 7.6)), ((.2, 7.6), (6.9, 1.5))): M.viga((a[0], s_ * ys, a[1]), (b[0], s_ * ys, b[1]), .4, .4, m, (0, s_, 0), False, cortes=2.4)
        M.viga((0, s_ * ys, 1.4), (0, s_ * ys, 7.6), .3, .3, m, (0, s_, 0), False); M.viga((xf, s_ * 2.1, 1.5), (xf, s_ * 5.3, 7.5), .36, .36, m, (1, 0, 0), False, cortes=2.0); M.viga((xb, s_ * 6.8, 1.5), (xb, 0, 7.6), .3, .3, m, (-1, 0, 0), False, cortes=2.4)
        # bisagra: orejas dobles, pernos y reductores de giro
        for zc, zm in ((2.5, -1), (6.25, 1)):
            for dz in (-.5, .5): M.losa([(xf + .5, s_ * HB - .55), (9.0, s_ * HB - .5), (9.35, s_ * HB - .28), (9.35, s_ * HB + .28), (9.0, s_ * HB + .5), (xf + .5, s_ * HB + .55)], zc + dz - .13, zc + dz + .13, m, bd=.8)
            M.cil((9.0, s_ * HB, zc - .72), (9.0, s_ * HB, zc + .72), .24, "acero", 20); q = zc + zm * .72; M.cil((9.0, s_ * HB, q), (9.0, s_ * HB, q + zm * .3), .52, "pintura_naranja", 24, bd=.7); M.cil((9.0, s_ * HB, q + zm * .3), (9.0, s_ * HB, q + zm * .85), .3, m, 18); M.cil((9.0, s_ * HB, q + zm * .85), (9.0, s_ * HB, q + zm * 1.0), .2, AO_, 14); [M.cil((9.0 + .43 * math.cos(a), s_ * HB + .43 * math.sin(a), q + zm * .3), (9.0 + .43 * math.cos(a), s_ * HB + .43 * math.sin(a), q + zm * .36), .035, "acero", 6) for a in np.arange(10) * TAU / 10]
            M.tubo([(9.2, s_ * HB, q + zm * .7), (9.2, s_ * (HB - .9), q + zm * .6), (xf + .5, s_ * (HB - 1.4), q + zm * .3)], .04, "goma", 6, codo=.3)
        M.eng("brazo%d" % (s_ > 0), (9.0, s_ * HB, 4.5)); M.col((xf - .45, min(s_ * HB - .6, s_ * HB + .6), 0), (xf + .55, max(s_ * HB - .6, s_ * HB + .6), 8.5))
        M.col((xb - .4, min(s_ * (ys - .45), s_ * (ys + .45)), .5), (xf + .45, max(s_ * (ys - .45), s_ * (ys + .45)), 1.5)); M.col((xb - .4, min(s_ * (ys - .45), s_ * (ys + .45)), 7.5), (xf + .45, max(s_ * (ys - .45), s_ * (ys + .45)), 8.5))
    M.col((xf - .45, -ys, .5), (xf + .45, ys, 1.5)); M.col((xb - .4, -ys, .5), (xb + .4, ys, 1.5)); M.col((xf - .45, -ys, 7.5), (xf + .45, ys, 8.5)); M.col((xb - .4, -ys, 7.5), (xb + .4, ys, 8.5))
    # ---- ruedas contra los rieles: de frente y de costado
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z in (1.0, 8.0):
                for dz in (-.42, .42): _rueda_riel(M, (sx * 6.66, sy * WC, z + dz), (0, 1, 0), .345, .4); _rueda_riel(M, (sx * WC, sy * 6.32, z + dz), (1, 0, 0), .25, .26)
                for e in (-1, 1): M.caja((sx * 6.5, sy * WC + e * .29 - .025, z - .62), (sx * 7.42, sy * WC + e * .29 + .025, z + .62), "pintura_naranja", bd=.8); M.caja((sx * WC + e * .2 - .02, sy * 6.2, z - .56), (sx * WC + e * .2 + .02, sy * 6.82, z + .56), "pintura_naranja", bd=.8)
    # ---- izaje: balancin con cuatro cables
    M.caja((6.92, -1.25, 8.5), (8.1, 1.25, 8.62), "acero", bd=.9); M.caja((6.95, -1.1, 8.62), (7.35, 1.1, 8.98), "pintura_naranja", ch=.03, bd=.8); [M.cil((7.15, y, 8.98), (7.15, y, 9.5), .07, "acero", 10, r1=.045) for y in (-.75, -.45, .45, .75)]; [M.poli3([(7.36, y - .03, 8.62), (8.1, y - .03, 8.62), (7.36, y - .03, 8.95)], AO_) or M.poli3([(7.36, y + .03, 8.62), (8.1, y + .03, 8.62), (7.36, y + .03, 8.95)][::-1], AO_) for y in (-.6, 0, .6)]
    # ---- pasarelas: al frente entre bisagras, costados y atras; escaleras de gato
    rejas(M, xf + .45, -4.2, 9.65, 4.2, 1.5, AO_); baranda(M, [(xf + .5, -4.15, 1.5), (9.6, -4.15, 1.5), (9.6, 4.15, 1.5), (xf + .5, 4.15, 1.5)], MOVIL, 1.1, 1.7); M.col((xf + .45, -4.2, 1.3), (9.65, 4.2, 1.5)); [M.viga((xf + .45, y, .7), (9.5, y, 1.4), .12, .12, m) for y in (-3.6, 0, 3.6)]
    for s_ in (-1, 1):
        a, b = sorted((s_ * (ys + .45), s_ * (ys + 1.5))); rejas(M, xb, a, 6.4, b, 1.5, AO_); w = s_ * (ys + 1.45); baranda(M, [(6.35, s_ * (ys + .5), 1.5), (6.35, w, 1.5), (xb + .05, w, 1.5)], MOVIL, 1.1, 2.0); M.col((xb, a, 1.3), (6.4, b, 1.5)); [M.viga((x, s_ * (ys + .4), .7), (x, s_ * (ys + 1.35), 1.4), .12, .12, m) for x in (-6, -2, 2, 6)]
        with M.en((3.4, s_ * (ys + .42), 1.5), rz=0 if s_ < 0 else 180): gatera(M, 7.0, True)
        w = ys + .38; baranda(M, [(xb - .3, s_ * w, 8.5), (xf - .5, s_ * w, 8.5)], MOVIL, 1.0, 2.4, False); reflector(M, (xf + .3, s_ * 6.9, 8.95), (1, -s_ * .25, .15), .8, luz=True)
    baranda(M, [(xf + .4, -5.0, 8.5), (xf + .4, 5.0, 8.5)], MOVIL, 1.0, 2.0, False)
    # ---- atras: central hidraulica, tableros y carrete de cable
    rejas(M, -9.9, -5.4, xb - .4, 5.4, 1.5, AO_); M.col((-9.9, -5.4, 1.3), (xb - .4, 5.4, 1.5)); baranda(M, [(xb - .45, -5.35, 1.5), (-9.85, -5.35, 1.5), (-9.85, 5.35, 1.5), (xb - .45, 5.35, 1.5)], MOVIL, 1.1, 1.8); [M.viga((xb - .3, y, .6), (-9.8, y, 1.38), .16, .16, m) for y in (-5.0, -1.8, 1.8, 5.0)]
    with M.en((-8.95, -3.0, 1.52), rz=90): M.caja((-1.4, -.5, .1), (1.4, .5, .95), "pintura_naranja", ch=.03, bd=.7); [M.cil((x, -.1, .95), (x, -.1, 1.62), .2, "pintura_azul", 18) for x in (-.9, -.2)]; [M.cil((x, -.1, 1.62), (x, -.1, 1.7), .215, AO_, 18) for x in (-.9, -.2)]; M.cil((.35, .1, .95), (.35, .1, 1.5), .09, "acero", 12); M.cil((.9, .1, 1.35), (1.3, .1, 1.35), .13, "pintura_roja", 14); [manometro(M, (x, -.5, .8), (0, -1, 0), .06) for x in (.2, .45, .7)]; M.calco("alta_presion", (-.6, -.505, .5), (0, -1, 0), .3); M.calco("aceite_1", (.6, -.505, .4), (0, -1, 0), .5, sep=.008); M.caja((-1.5, -.6, 0), (1.5, .6, .1), AO_); M.col((-1.5, -.6, 0), (1.5, .6, 1.6))
    with M.en((-8.35, .9, 1.52), rz=90): tablero(M, 1.5, 2.0, .55, "pintura_gris", 2, cartel="alto_voltaje")
    with M.en((-8.35, 2.5, 1.52), rz=90): tablero(M, .9, 2.0, .55, "pintura_crema", 1, cartel=None)
    carrete(M, (-9.0, 4.4, 1.52), .8, .8, .8, rz=90); [M.tubo([(-9.7, 4.2 + k * .16, 2.3), (-9.6, 4.2 + k * .16, 3.2), (-8.0, 4.0 + k * .16, 3.6), (xb, 3.4 + k * .16, 3.4), (xb - .1, 2.6, 3.3)], .035, "goma", 6, codo=.35) for k in range(2)]
    bandeja(M, (xb, -ys - .52, 7.4), (xf - .6, -ys - .52, 7.4), .3, cables=3); bandeja(M, (xb, ys + .52, 7.4), (xf - .6, ys + .52, 7.4), .3, cables=3)
    # ---- marcas y mugre
    letras(M, "CARRO", (xf + .505, 0, 8.0), (1, 0, 0), .62, "pintura_blanca", .03); [peligro(M, (xf + .456, s_ * 2.4, 1.0), (xf + .456, s_ * 7.3, 1.0), .5, (1, 0, 0), .5) for s_ in (-1, 1)]; [M.calco("max_carga", (xf + .555, s_ * HB, 4.4), (1, 0, 0), .5) for s_ in (-1, 1)]
    for s_ in (-1, 1): M.calco("negro_chorreado_0", (xf + .556, s_ * HB + .1, 1.72 + .5), (1, 0, 0), 1.0, ancho=.8, sep=.01); M.calco("oxido_chorreado_2", (-3.2, s_ * (ys + .41), 7.95), (0, s_, 0), .8, sep=.01); M.calco("aceite_1", (WC, s_ * (ys + .41), .95), (0, s_, 0), .8, sep=.01); letras(M, "02", (4.0, s_ * (ys + .41), 8.0), (0, s_, 0), .6, "pintura_naranja", .03)
def captura_brazo(M):
    """Brazo de captura de 24 m: nace en la bisagra (origen, gira sobre Z) y crece hacia +X. Simetrico en Y para usarlo de los dos lados."""
    m, na = "pintura_gris_osc", "pintura_naranja"; R = M.rnd; X = np.linspace(1.5, 23.2, 10); zb = lambda x: mezcla(-2.0, -.55, (x - 1.5) / 21.7); zt, w = 1.75, 1.05
    # ---- raiz: dos cartelas macizas con cubo y montantes
    for z in (zt, zb(1.5)):
        M.losa([(.0, -.42), (1.7, -1.2), (1.7, 1.2), (.0, .42)], z - .22, z + .22, m, bd=.8); M.cil((0, 0, z - .34), (0, 0, z + .34), .43, m, 26, bd=.9); M.torno([(.26, .345), (.4, .345), (.4, .37), (.26, .37)], "acero", 22, c=(0, 0, z)); M.torno([(.26, -.37), (.4, -.37), (.4, -.345), (.26, -.345)], "acero", 22, c=(0, 0, z)); M.calco("aceite_1", (.8, .1, z + .221), (0, 0, 1), .9)
    # ---- celosia de cuatro cordones, piso de reja y barandas adentro
    S = [[(x, -w, zb(x)), (x, w, zb(x)), (x, w, zt), (x, -w, zt)] for x in X]; _reticula(M, S, m, .3, .17)
    for i, x in enumerate(X):
        with M.hasta(0): [M.caja((x - .3, s_ * w - .17, z - .3), (x + .3, s_ * w + .17, z + .3), m, bd=.9) for s_ in (-1, 1) for z in (zb(x), zt)] if 0 < i < 9 else None
    a, b = zb(1.7) + .2, zb(22.6) + .2; M.parche((1.7, -.7, a), (22.6, -.7, b), (22.6, .7, b), (1.7, .7, a), "rejilla", 5, n=(0, 0, 1)); M.parche((1.7, -.7, a - .03), (22.6, -.7, b - .03), (22.6, .7, b - .03), (1.7, .7, a - .03), "rejilla", 5, n=(0, 0, -1)); [M.viga((1.7, s_ * .72, a), (22.6, s_ * .72, b), .05, .12, AO_) for s_ in (-1, 1)]; [M.tubo([(1.8, s_ * .74, a + h), (13.6, s_ * .74, zb(13.6) + .2 + h)], .021, MOVIL, 6) for s_ in (-1, 1) for h in (.55, 1.05)]; [M.cil((x, s_ * .74, zb(x) + .2), (x, s_ * .74, zb(x) + 1.25), .021, MOVIL, 6) for s_ in (-1, 1) for x in np.linspace(1.8, 13.6, 7)]
    # ---- riel de apoyo amortiguado (donde se cuelga el cohete) con chapa de desgaste
    xa, xz = 9.6, 23.6; M.caja((xa, -.26, 2.25), (xz, .26, 2.72), na, sin="xX", paso=1.6, bd=.8); M.caja((xa, -.2, 2.72), (xz, .2, 2.75), "acero", bd=.9); [M.caja((x - .04, -.32, 2.2), (x + .04, .32, 2.7), na, bd=.9) for x in np.linspace(xa + .04, xz - .04, 11)]
    for x in np.linspace(xa + 1.0, xz - 1.0, 6):
        M.viga((x, -w, zt), (x, w, zt), .24, .24, m); M.cil((x, 0, 1.85), (x, 0, 2.08), .17, AO_, 16); M.cil((x, 0, 2.08), (x, 0, 2.25), .1, "inox_pulido", 14)
        if M.q == 0: M.tubo([(x + .15 * math.cos(t), .15 * math.sin(t), 1.88 + .36 * t / (4 * TAU)) for t in np.linspace(0, 4 * TAU, 40)], .022, "acero_rojo", 5)
        for s_ in (-1, 1): M.viga((x, s_ * .22, 2.35), (x - .55, s_ * w, zt + .1), .07, .07, "acero"); M.cil((x + .5, s_ * .62, 1.95), (x + .5, s_ * .3, 2.4), .06, "inox_pulido", 8)
    # ---- defensas de goma de los dos lados
    for s_ in (-1, 1):
        for i in range(5):
            x0 = 9.9 + i * 2.75; M.caja((x0, s_ * 1.2, .55), (x0 + 2.45, s_ * 1.27, 1.6), na, bd=.8); [M.caja((x0 + .06, s_ * 1.27, .62 + j * .33), (x0 + 2.39, s_ * 1.36, .88 + j * .33), "goma", ch=.02) for j in range(3)]; [M.viga((x0 + q, s_ * 1.05, z), (x0 + q, s_ * 1.2, z), .1, .1, AO_) for q in (.4, 2.05) for z in (.75, 1.45)]
            M.calco("rasponazo_%d" % (i % 3), (x0 + 1.2, s_ * 1.361, 1.1), (0, s_, 0), .5, R.uniform(-8, 8), sep=.004)
    # ---- mangueras, bandejas, actuador del riel, punta
    for s_ in (-1, 1): bandeja(M, (1.9, s_ * .92, 1.32), (22.4, s_ * .92, 1.32), .2, cables=3, paso=1.4); M.tubo([(1.0, s_ * .3, zt - .4), (2.2, s_ * .5, .9), (3.4, s_ * .82, 1.1)], .05, "goma", 6, codo=.4)
    M.cil((5.6, 0, 1.45), (8.0, 0, 1.75), .16, "pintura_azul", 16); M.cil((8.0, 0, 1.75), (9.65, 0, 2.4), .08, "inox_pulido", 12); M.viga((5.6, -w, 1.45), (5.6, w, 1.45), .22, .22, m); M.caja((3.0, -.55, zt + .15), (4.6, .55, zt + .85), "pintura_gris", ch=.03); M.calco("alta_presion", (3.8, -.551, zt + .5), (0, -1, 0), .3); M.calco("alta_presion", (3.8, .551, zt + .5), (0, 1, 0), .3)
    x = 23.2; M.loft([[(x, -w - .15, zb(x) - .15), (x, w + .15, zb(x) - .15), (x, w + .15, zt + .15), (x, -w - .15, zt + .15)], [(x + .8, -.55, zb(x) + .45), (x + .8, .55, zb(x) + .45), (x + .8, .55, zt - .2), (x + .8, -.55, zt - .2)]], na, tapas=(True, True), liso=0, bd=.9); M.cil((x + .5, 0, zt - .05), (x + .5, 0, zt + .35), .05, GA, 8); M.cil((x + .5, 0, zt + .35), (x + .5, 0, zt + .62), .11, "led_rojo", 12); peligro(M, (x + .805, 0, zb(x) + .5), (x + .805, 0, zt - .25), .9, (1, 0, 0), .4)
    # ---- letreros y desgaste: se llaman como todos les dicen
    for s_ in (-1, 1): M.caja((4.1, s_ * 1.2, -.55), (8.5, s_ * 1.25, .55), "pintura_blanca", ch=.01, bd=.8); [M.viga((q, s_ * 1.05, z), (q, s_ * 1.2, z), .08, .08, AO_) for q in (4.4, 8.2) for z in (-.4, .4)]; letras(M, "PALILLO", (6.3, s_ * 1.25, 0), (0, s_, 0), .72, "pintura_azul", .02); M.calco("oxido_chorreado_1", (4.6, s_ * 1.251, .2), (0, s_, 0), .6, sep=.004); M.calco("no_pisar", (12.0, s_ * .262, 2.48), (0, s_, 0), .3); M.calco("peg_sonrisa", (22.8, s_ * .262, 2.48), (0, s_, 0), .32, 8)
    for k in range(7): M.calco(("quemadura_0", "hollin_1", "rasponazo_2")[k % 3], (10.6 + k * 1.95, 0, 2.75), (0, 0, 1), .38, R.uniform(0, 360) if k % 3 else 0, ancho=1.2, sep=.004)
    reflector(M, (8.6, 0, zb(8.6) - .1), (.35, 0, -1), .6, luz=True); M.eng("apoyo", (17.0, 0, 2.75)); M.eng("punta", (24.0, 0, .8)); M.col((0, -1.2, -2.2), (9, 1.2, 1.9)); M.col((9, -1.36, -1.6), (24, 1.36, 2.75))

# ================================================================= viga de transporte y ereccion (45 m)
YC = -7.2                               # eje del cohete respecto del pivote
GATO_A, GATO_B = (2.8, -1.6, 12.5), (2.8, 4.0, -.65)  # ejes de los gatos medidos desde el pivote: oreja de la viga y oreja del piso
def erector(M):
    """Viga de 45 m, vertical; el pivote es el origen y gira sobre X (baja hacia +Y). Eje del cohete en y = -7,2 (enganche 'cohete'): cubre las patas de la mesa."""
    m, na = "pintura_blanca", "pintura_naranja"; R = M.rnd; Z = [0, 2.3, 4.6, 7.8, 11.0] + list(np.linspace(11.0, 43.4, 12)[1:])
    def sec(z):
        a, b, w = (float(np.interp(z, (0, 4.6, 11.0, 43.4), q)) for q in ((-.9, -1.2, -4.75, -4.75), (1.0, 1.0, -1.7, -3.1), (1.95, 1.95, 1.95, 1.25)))  # sube derecho hasta librar la baranda de la mesa y recien ahi se arrima al cohete
        return [(-w, a, z), (w, a, z), (w, b, z), (-w, b, z)]
    S = [sec(z) for z in Z]; _reticula(M, S[:5], m, .46, .28, equis=(1, 3)); _reticula(M, S[4:], m, .3, .17); K = [np.array(q) for q in S]
    with M.hasta(1):
        for i, z in enumerate(Z[1:-1]): [M.caja(K[i + 1][j] - (.19, .19, .3), K[i + 1][j] + (.19, .19, .3), m, bd=.9) for j in range(4)]
    # ---- raiz: cabezal del pivote con bujes, orejas de los gatos
    M.caja((-2.3, -1.15, -.28), (2.3, 1.25, .5), m, paso=1.2, ch=.03, bd=.8); [M.cil((s_ * 2.3, 0, 0), (s_ * 2.62, 0, 0), .5, na, 28, bd=.9) for s_ in (-1, 1)]; M.cil((-3.1, 0, 0), (3.1, 0, 0), .22, "acero", 20); [M.torno([(.52, -.03), (.62, -.03), (.62, .03), (.52, .03)], AO_, 24, c=(s_ * 2.33, 0, 0), eje=(1, 0, 0)) for s_ in (-1, 1)]
    xg, yg, zg = GATO_A  # gatos por fuera de la viga: de pie miden 14,3 m y acostado 8,8 m, asi el vastago entra en el cuerpo en todo el recorrido
    M.caja((-2.0, yg - .36, zg + .5), (2.0, yg + .04, zg + 1.0), na, ch=.02, bd=.6)
    for s_ in (-1, 1):
        x = s_ * xg; M.eng("gato%d" % (s_ > 0), (x, yg, zg), V(*GATO_A) - V(*GATO_B)); c = [(.42 * math.cos(q), .42 * math.sin(q)) for q in np.linspace(math.pi, TAU, 9)] + [(.62, .55), (.62, 1.05), (-.62, 1.05), (-.62, .55)]
        for e in (-.38, .38): M.extru(c, (x + e - .05, yg, zg), (x + e + .05, yg, zg), na, (0, 0, 1), bd=.7); M.cil((x + e * 1.12 - .04, yg, zg), (x + e * 1.12 + .04, yg, zg), .24, na, 18)
        a_, b_ = sorted((x - s_ * .95, x + s_ * .33)); M.caja((a_, yg - .5, zg + .58), (b_, yg + .5, zg + 1.0), na, ch=.02, bd=.6); M.cil((x - .52, yg, zg), (x + .52, yg, zg), .13, "acero", 14);
        M.viga((s_ * 1.9, yg - .15, zg + 2.0), (x + s_ * .2, yg - .15, zg + .95), .16, .2, na, (0, 1, 0)); M.calco("oxido_chorreado_%d" % (s_ > 0), (x + s_ * .431, yg + .1, zg + .5), (s_, 0, 0), .7)
    # ---- cunas a 14, 28 y 40 m: brazos hasta el cohete, silla en C con goma y mordazas abiertas
    for zc, ra in ((14.0, 1.93), (28.0, 1.93), (40.2, 1.93)):
        W = sec(zc)[1][0]; ya = -4.75; z0 = zc - .35; n = 14; A0, A1 = 8, 172
        for e in (-1, 1): M.viga((e * W, ya + .1, zc - .9), (e * 1.75, YC + 1.35, zc), .3, .36, na, (0, 0, 1), bd=.8); M.viga((e * W, ya + .1, zc + .25), (e * 1.55, YC + 1.7, zc + .1), .26, .3, na, (0, 0, 1), bd=.8)
        M.torno([(ra + .12, -.3), (ra + .42, -.3), (ra + .42, .3), (ra + .12, .3), (ra + .12, -.3)], na, 28, ang=(A0, A1), c=(0, YC, zc), arista=20, bd=.8)
        for a in (A0, A1): c, s_ = math.cos(a * RAD), math.sin(a * RAD); M.poli3([((ra + q) * c, YC + (ra + q) * s_, zc + h) for q, h in ([(.12, -.3), (.42, -.3), (.42, .3), (.12, .3)][::-1 if a < 90 else 1])], na)
        for k in range(8): a = A0 + 6 + k * (A1 - A0 - 12) / 7; c, s_ = math.cos(a * RAD), math.sin(a * RAD); M.viga(((ra + .125) * c, YC + (ra + .125) * s_, zc), ((ra + .01) * c, YC + (ra + .01) * s_, zc), .5, .5, "goma", (0, 0, 1))
        for e in (-1, 1):  # mordaza abierta hacia afuera
            p = V(e * (ra + .27), YC - .02, zc); q = [p, p + V(e * .75, -.5, 0), p + V(e * 1.05, -1.25, 0), p + V(e * .85, -1.9, 0)]; M.cil(p - V(0, 0, .42), p + V(0, 0, .42), .14, "acero", 14); [M.viga(q[i], q[i + 1], .22, .42, "pintura_azul", (0, 0, 1), bd=.8) for i in range(3)]; M.caja(q[3] - V(.16, .16, .24), q[3] + V(.16, .16, .24), "goma", ch=.03); M.cil((e * 1.95, YC + 1.5, zc + .42), p + V(e * .55, -.3, .3), .07, "inox_pulido", 10); M.cil((e * 1.9, YC + 1.7, zc + .42), (e * (ra + .42), YC + .75, zc + .38), .12, AO_, 12)
        peligro(M, (-.9, YC + ra + .43, zc), (.9, YC + ra + .43, zc), .4, (0, 1, 0), .4)
    # ---- umbilicales: placa de arriba con mangueras y placa a media altura
    for zu, h in ((34.6, 1.5), (20.6, 1.1)):
        M.viga((-.7, -4.7, zu), (-.7, YC + 2.5, zu + .25), .16, .22, AO_); M.viga((.7, -4.7, zu), (.7, YC + 2.5, zu + .25), .16, .22, AO_); M.caja((-.85, YC + 2.2, zu - .15), (.85, YC + 2.45, zu + h), "acero", ch=.03, bd=.9); M.caja((-.75, YC + 1.98, zu), (.75, YC + 2.2, zu + h - .15), na, ch=.02)
        for k, (x, r_, q) in enumerate(((-.5, .13, "acero"), (-.12, .1, "goma"), (.2, .1, "goma"), (.52, .07, "goma_roja"))): M.tubo([(x, YC + 2.4, zu + h * .6), (x, YC + 2.9, zu + h * .6 + .1), (x * 1.3, -4.4, zu - .9 - .2 * k), (x * 1.5, -3.9, zu - .3), (x * 1.5, -3.6, zu + .1)], r_, q, 10, codo=.35); M.cil((x, YC + 1.98, zu + h * .5), (x, YC + 1.88, zu + h * .5), r_ * 1.2, "laton", 12)
        M.calco("umbilical", (0, YC + 2.451, zu + h * .4), (0, 1, 0), .32)
    # ---- canos de propelente, bandejas de cables y escalera por dentro
    for x, r_, q, y in ((-.95, .2, "pintura_blanca", -3.95), (-.45, .16, "pintura_azul", -3.95), (.0, .09, GA, -3.95), (.3, .07, "acero", -3.95), (.55, .07, "acero", -3.95)):
        M.tubo([(x, .1, .55), (x, -.05, 4.7), (x, -3.3, 10.6), (x, y, 12.0), (x, y, 34.0 if r_ > .1 else 42.5)], r_, q, 14 if r_ > .1 else 7, codo=.8); [brida(M, (x, y, z), (0, 0, 1), r_, "acero", pernos=8) for z in (13, 19.2, 25.5, 31.5)] if r_ > .1 else None
    bandeja(M, (1.0, -3.9, 11.8), (1.0, -3.9, 43), .5, arriba=(0, -1, 0), cables=5, paso=1.2); M.calco("lox", (-.95, -3.95 + .203, 17.0), (0, 1, 0), .22); M.calco("rp1", (-.45, -3.95 + .163, 17.0), (0, 1, 0), .2)
    for z in np.linspace(12.4, 42, 9): M.caja((-1.25, -3.75, z - .05), (1.3, -3.68, z + .05), GA)
    for z in Z[4::2]: W, y = sec(z)[2][0] - .1, sec(z)[2][1]; rejas(M, .1, -3.6, W, min(-2.3, y - .1), z + .16, AO_) if y > -2.9 else None
    # ---- remate: cruceta, luces, cartel, manchas
    M.caja((-1.45, -4.95, 43.4), (1.45, -2.9, 43.7), m, ch=.03, bd=.8); [M.cil((x, -3.6, 43.7), (x, -3.6, 45.0), .05, GA, 8) for x in (-1.1, 1.1)]; [M.cil((x, -3.6, 45.0), (x, -3.6, 45.25), .12, "led_rojo", 12) for x in (-1.1, 1.1)]; reflector(M, (0, -4.7, 43.95), (0, -.5, -1), .6, luz=True); reflector(M, (1.7, -4.5, 11.4), (-.2, -.6, 1), .6, luz=True)
    for s_ in (-1, 1):
        M.caja((s_ * 1.98, -3.75, 15.2), (s_ * 2.03, -2.15, 24.8), "pintura_azul", ch=.01, bd=.8) if s_ > 0 else M.caja((-2.03, -3.75, 15.2), (-1.98, -2.15, 24.8), "pintura_azul", ch=.01, bd=.8)
        with M.en((s_ * 2.03, -2.95, 20.0)): _letras_verticales(M, "ERECTOR", s_, .95, "pintura_blanca")
        for z in (15.6, 24.4): W = sec(z)[1][0]; M.viga((s_ * (W - .1), -3.6, z), (s_ * 1.99, -3.6, z), .08, .08, AO_); M.viga((s_ * (W - .1), -2.3, z), (s_ * 1.99, -2.3, z), .08, .08, AO_)
    for k in range(6): z = 1.4 + k * 1.1; M.calco(("oxido_chorreado_0", "negro_chorreado_1", "oxido_chorreado_2")[k % 3], (R.uniform(-1.6, 1.6), 1.251, .1), (0, 1, 0), .7, sep=.004 + k * .001)
    M.calco("no_tocar", (0, 1.251, .12), (0, 1, 0), .3, sep=.012); M.calco("hollin_0", (0, -4.96, 43.5), (0, -1, 0), .28); M.eng("cohete", (0, YC, 0)); M.eng("punta", (0, -3.6, 45)); M.col((-2.3, -1.2, -.3), (2.3, 1.3, 1.5)); [M.col((-2.1, sec(z)[0][1] - .2, z), (2.1, sec(z)[2][1] + .2, z + 3.2)) for z in (1.5, 4.7, 7.9)]
def _letras_verticales(M, t, s_, alto, m):
    """Texto de abajo hacia arriba sobre una cara que mira a s_*X (origen = centro)."""
    with M.en(M=_giro_letras(s_)): letras(M, t, (0, 0, 0), (0, 0, 1), alto, m, .03, estirar=1.35)
def _giro_letras(s_):
    x, z = V(0, 0, 1), V(s_, 0, 0); y = np.cross(z, x); F = np.eye(4); F[:3, 0], F[:3, 1], F[:3, 2] = x, y, z; return F
def erector_base(M):
    """Pedestales del pivote y bancada (va fijo en el piso). El erector se apoya en 'pivote'; los gatos nacen en gato0/gato1. Bajo la viga nada pasa de 22 cm: acostada queda a 27 cm del piso."""
    H = 1.5; m = "pintura_gris"; xg, yb, zb = GATO_B[0], GATO_B[1], H + GATO_B[2]
    for s_ in (-1, 1):
        x = s_ * 2.85; M.caja((x - .75, -1.5, 0), (x + .75, 1.5, .12), "oxidado", bd=.8); [M.extru([(-1.25, .12), (1.25, .12), (.5, H + .35), (-.5, H + .35)], (x + e - .05, 0, 0), (x + e + .05, 0, 0), m, (0, 0, 1), bd=.9) for e in (-.2, .2)]; M.cil((x - .32, 0, H), (x + .32, 0, H), .42, "pintura_naranja", 26, bd=.9); M.cil((x + s_ * .32, 0, H), (x + s_ * .4, 0, H), .3, "acero", 20); [M.cil((x + e * .6, y, .12), (x + e * .6, y, .26), .06, AO_, 6) for e in (-1, 1) for y in (-1.3, -.6, .6, 1.3)]; M.col((x - .75, -1.5, 0), (x + .75, 1.5, H + .4)); M.calco("oxido_chorreado_%d" % (s_ > 0), (x + s_ * .251, .3, 1.0), (s_, 0, 0), .8)
        x = s_ * xg; M.eng("gato%d" % (s_ > 0), (x, yb, zb), V(*GATO_A) - V(*GATO_B)); M.caja((x - .8, yb - .95, 0), (x + .8, yb + .95, .1), "oxidado", bd=.8); [M.extru([(-.85, .1), (.85, .1), (.3, zb + .3), (-.3, zb + .3)], (x + e - .05, yb, 0), (x + e + .05, yb, 0), m, (0, 0, 1), bd=.9) for e in (-.42, .42)]; M.cil((x - .54, yb, zb), (x + .54, yb, zb), .14, "acero", 16); [M.cil((x + e * .64, y, .1), (x + e * .64, y, .2), .05, AO_, 6) for e in (-1, 1) for y in (yb - .75, yb, yb + .75)]
        M.col((x - .8, yb - .95, 0), (x + .8, yb + .95, zb + .3)); M.viga((s_ * 2.95, 1.4, .24), (s_ * 2.95, yb - .9, .24), .3, .3, m, cortes=.6); peligro(M, (s_ * 3.601, yb - .9, .05), (s_ * 3.601, yb + .9, .05), .1, (s_, 0, 0), .2)
        with M.en((s_ * 5.2, 2.2, 0), rz=90 * s_):  # central hidraulica de cada lado
            M.caja((-.8, -.55, .08), (.8, .55, .85), "pintura_naranja", ch=.03, bd=.7); M.caja((-.85, -.5, 0), (.85, .5, .08), AO_); M.cil((-.35, 0, .85), (-.35, 0, 1.4), .18, "pintura_azul", 18); M.cil((.3, 0, .85), (.3, 0, 1.2), .1, "acero", 12); manometro(M, (.4, -.55, .6), (0, -1, 0), .06); M.calco("alta_presion", (-.2, -.551, .45), (0, -1, 0), .28); M.calco("aceite_%d" % (s_ > 0), (s_ * .4, .95, .0), (0, 0, 1), 1.2, sep=.006); M.calco("oxido_chorreado_2", (.55, -.551, .5), (0, -1, 0), .4, sep=.005); M.col((-.85, -.55, 0), (.85, .55, 1.2))
        for k, (q, r_) in enumerate((("goma", .035), ("goma_roja", .022))): o = k * .14; M.tubo([(s_ * 4.66, 2.3 + o, .42), (s_ * 4.3, 2.5 + o, .07), (s_ * (3.95 + o), 4.6, .05), (s_ * (3.75 + o * .5), 5.2 + o, .06), (s_ * (3.1 - o), 5.3 + o, .08), (s_ * (2.95 - o), yb + .5, zb + .15)], r_, q, 6, codo=.22)
    M.viga((-2.1, 1.2, .11), (2.1, 1.2, .11), .3, .2, m); M.viga((-2.02, yb, .11), (2.02, yb, .11), .4, .2, m); M.eng("pivote", (0, 0, H)); M.calco("aceite_0", (.4, 2.6, 0), (0, 0, 1), 1.3, sep=.005)
def erector_gato(M):
    """Cuerpo del cilindro hidraulico: nace en la oreja de abajo (origen) y crece hacia +Z, 8 m."""
    M.torno([(.0, -.3), (.2, -.28), (.3, -.1), (.3, .12), (.36, .45), (.36, 7.7), (.44, 7.72), (.44, 8.0), (.17, 8.0)], ["pintura_naranja"] * 4 + ["pintura_gris", "pintura_naranja", "pintura_naranja", "acero"], 28, arista=30, bd=.7); M.cil((-.34, 0, 0), (.34, 0, 0), .26, "pintura_naranja", 20, bd=.9); M.tubo([(0, .36, .8), (0, .48, .9), (0, .48, 7.2), (0, .36, 7.4)], .04, "acero", 7, codo=.1); [M.torno([(.365, z), (.4, z), (.4, z + .1), (.365, z + .1)], AO_, 28) for z in (2.2, 4.4, 6.4)]; M.calco_cil("alta_presion", .362, 0, 5.4, .4); M.calco_cil("negro_chorreado_0", .362, 200, 6.9, 1.2); M.calco_cil("oxido_1", .362, 90, 1.2, .5)
def erector_vastago(M):
    """Vastago pulido: nace en la oreja de arriba (origen) y crece hacia -Z, 8,2 m (entra en el cuerpo). El +Z de los dos va de la oreja de abajo a la de arriba."""
    M.torno([(.14, -8.2), (.16, -8.15), (.16, -.5), (.24, -.42), (.24, -.1), (.0, .28)], ["inox_pulido"] * 3 + ["pintura_naranja"] * 2, 24, arista=30, bd=.7); M.cil((-.24, 0, 0), (.24, 0, 0), .24, "pintura_naranja", 20, bd=.9)

# ================================================================= plataforma chica (8 x 8 m): la del patio
def _saco(M, p, rz=0, t=(.56, .34, .17), m="tela_gris"):
    """Bolsa de arena: almohada con costuras y panza."""
    x, y, z = t; r = M.rnd; g = r.uniform(-.03, .03)
    with M.en(p, rz=rz):
        n = 10 if M.q == 0 else 6; S = []
        for u, k, h in ((-.5, .74, .3), (-.47, .9, .68), (-.34, 1.0, .97), (0, 1.03, 1.03), (.34, 1.0, .97), (.47, .9, .68), (.5, .74, .3)): S.append([(u * x, k * y / 2 * math.cos(a) * (1 if abs(math.cos(a)) > .5 else .92) + g * u, z * .5 + h * z * .5 * (max(-.92, math.sin(a)))) for a in np.arange(n) * TAU / n])
        M.loft([[q for q in s_] for s_ in S], m, tapas=(True, True), liso=60, bd=.2)
def _tablon(M, a, b, w, h, m="madera_vieja"): M.viga(a, b, w, h, m, (0, 0, 1), True, bd=.6)
def plataforma_chica(M):
    """Losa de 8 x 8 m con placa deflectora, soporte en cruz, riel de 2,4 m y todo lo que se arrima para lanzar cohetes chicos. La llama sale hacia -Y."""
    H = .2; R = M.rnd; hl, hc, hq = "hormigon", "asfalto_viejo", "hormigon_quemado"; j = .012
    # ---- cuatro panos con junta, uno rehecho mas claro; esquina rota; vereda de grava pisada
    for i, (sx, sy, m) in enumerate(((-1, -1, hl), (1, -1, hl), (1, 1, hc), (-1, 1, hl))):
        x0, x1 = sorted((sx * j, sx * 4)); y0, y1 = sorted((sy * j, sy * 4)); q = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        if i == 1: q = [(x0, y0), (3.42, y0), (3.5, -3.86), (3.7, -3.7), (3.76, -3.5), (4, -3.38), (x1, y1), (x0, y1)]
        M.losa(q, 0, H, m, hl, tapas="+", bd=.7)
    M.plano("z", 1, H - .02, -4, -.05, 4, .05, "tierra"); M.plano("z", 1, H - .02, -.05, -4, .05, 4, "tierra"); M.col((-4, -4, 0), (4, 4, H)); M.plano("z", 1, .015, -5.2, -5.2, 5.2, 5.2, "grava", 1.3, [(-3.9, -3.9, 3.9, 3.9)])
    for x, y, t, rz in ((3.86, -3.9, .26, 20), (4.15, -3.7, .16, 70), (3.72, -4.25, .13, 45), (4.3, -4.1, .1, 10)):
        with M.en((x, y, 0), rz=rz, rx=8): M.losa([(-t, -t * .6), (t * .7, -t * .8), (t, t * .3), (.1 * t, t * .7), (-t * .8, t * .4)], 0, t * .5, hl, bd=.8)
    for x, y in ((0, -2.7), (.03, 3.1), (-2.9, 0), (2.4, .02), (-4.02, 1.6), (4.05, 2.4), (-1.2, 4.06), (-4.1, -2.2)): mata(M, (x, y, H - .03 if max(abs(x), abs(y)) < 4 else .0), R.uniform(.1, .22), 6)
    # ---- quemado de muchos despegues y pintura gastada
    for k, (x, y, t, g) in enumerate(((0, -.5, 2.0, 0), (.15, -1.5, 2.3, 70), (-.35, -2.2, 2.2, 200), (.45, -2.3, 1.9, 130), (0, -2.9, 1.8, 310), (-.2, .3, 1.5, 40))): M.calco("quemadura_%d" % (k % 2), (x, y, H), (0, 0, 1), t, g, sep=.0045 + k * .0004); M.calco("hollin_%d" % (k % 2), (x * 1.5, y - .5, H), (0, 0, 1), t * .9, 180 + R.uniform(-25, 25), sep=.0025 + k * .0003)
    for k, (x, y, t) in enumerate(((0, -1.5, 1.9), (.3, -2.6, 1.6), (-.7, -.7, 1.3), (.6, .3, 1.2), (-2.1, -2.3, .7), (2.3, 1.9, .6))): M.calco("quemadura_%d" % (k % 2), (x, y, H), (0, 0, 1), t, R.uniform(0, 360), sep=.0072 + k * .0008)
    M.calco("hollin_0", (0, -3.0, H), (0, 0, 1), 1.9, 180, sep=.012); circulo(M, (0, 0), 1.75, .07, "linea_blanca", H + .004, 60, roto=.3); circulo(M, (0, 0), 3.1, .07, "linea_amarilla", H + .004, 80, roto=.25); letras(M, "PATIO 1", (-2.35, -3.45, H + .004), (0, 0, 1), .42, "linea_blanca", .001); peligro(M, (-3.9, -3.92, H), (-.5, -3.92, H), .1, paso=.2, sep=.003); peligro(M, (.9, 3.92, H), (3.9, 3.92, H), .1, paso=.2, sep=.003)
    for k, (c, x, y, t) in enumerate((("aceite_1", 2.9, -1.0, .6), ("humedad_0", -2.6, 2.2, 1.3), ("oxido_1", 1.1, .95, .5), ("salpicadura_blanca", -1.9, 2.9, .6), ("salpicadura_roja", 2.2, 3.0, .4), ("rasponazo_1", -2.9, -1.2, .7), ("mano", 3.3, 3.35, .19), ("marcador_1", 1.75, 2.35, .3), ("marcador_3", -3.2, .7, .32), ("aceite_2", 1.6, -3.1, .35))): M.calco(c, (x, y, H), (0, 0, 1), t, R.uniform(-20, 20) if c[0] == "m" else R.uniform(0, 360), sep=.004 + k * .0004)
    # grietas selladas con brea
    for P in ([(-4, -1.3), (-3.2, -1.5), (-2.5, -1.2), (-1.7, -1.6), (-1.2, -1.5)], [(2.1, 4), (2.3, 3.1), (1.9, 2.4), (2.2, 1.6)], [(4, -2.0), (3.3, -2.2), (2.6, -1.9)]):
        for a, b in zip(P[:-1], P[1:]): a, b = V(*a, H + .003), V(*b, H + .003); d = C._u(b - a); n = V(-d[1], d[0], 0) * .012; M.cuad(a - n, b - n + d * .01, b + n + d * .01, a + n, "asfalto", n=(0, 0, 1))
    # ---- deflector de chapa de acero, doblado, sobre bastidor de angulo
    z = lambda y: H + .06 + (y + .98) * .385; ys = (-.98, -.5, 0, .42); a = .62; M.caja((-.8, -1.15, H), (.8, .62, H + .02), "oxidado", bd=.8); [M.cil((x, y, H + .02), (x, y, H + .06), .022, "acero", 6) for x in (-.72, .72) for y in (-1.05, .52)]
    for y0, y1 in zip(ys[:-1], ys[1:]): M.cuad((-a, y0, z(y0)), (a, y0, z(y0)), (a, y1, z(y1)), (-a, y1, z(y1)), "acero_oscuro", n=(0, -.5, 1), bd=.6); M.cuad((-a, y0, z(y0) - .015), (a, y0, z(y0) - .015), (a, y1, z(y1) - .015), (-a, y1, z(y1) - .015), "oxidado", n=(0, .5, -1), bd=.4)
    for s_ in (-1, 1): M.viga((s_ * a, ys[0], z(ys[0]) + .02), (s_ * a, ys[-1], z(ys[-1]) + .02), .035, .09, "oxidado", (0, 0, 1), bd=.9); M.viga((s_ * (a - .04), .4, H + .02), (s_ * (a - .04), .4, z(.4)), .04, .04, "oxidado"); M.viga((s_ * (a - .04), -.35, H + .02), (s_ * (a - .04), -.35, z(-.35)), .04, .04, "oxidado"); M.viga((s_ * (a - .04), .4, H + .05), (s_ * (a - .04), -.35, z(-.35) - .05), .03, .03, "oxidado")
    M.calco("quemadura_0", (0, -.35, z(-.35)), (0, -.36, .933), .9, 20, sep=.004); M.calco("hollin_1", (0, -.6, z(-.6)), (0, -.36, .933), .75, 180, sep=.006); M.calco("cuidado_caliente", (.42, -.8, z(-.8)), (0, -.36, .933), .13, sep=.008)
    # ---- soporte: marco sobre cuatro patas y cruz con el centro libre para la tobera
    t = .46; zt = .9
    for sx in (-1, 1):
        for sy in (-1, 1): p = (sx * (t + .22), sy * (t + .22) + .0, H + .02); M.viga(p, (sx * t, sy * t, zt - .05), .045, .045, "acero_rojo", (0, 1, 0), bd=.9); M.caja((p[0] - .07, p[1] - .07, H + .0), (p[0] + .07, p[1] + .07, H + .03), "acero_rojo", bd=.9)
    for a0, b0 in (((-t, -t), (t, -t)), ((t, -t), (t, t)), ((t, t), (-t, t)), ((-t, t), (-t, -t))): M.viga((*a0, zt - .05), (*b0, zt - .05), .045, .045, "acero_rojo", bd=.9)
    for k in range(4):
        with M.en(rz=90 * k + 45): M.caja((.12, -.012, zt - .06), (t * 1.38, .012, zt), "acero", ch=.004, bd=.9); M.caja((.12, -.03, zt - .075), (.2, .03, zt - .06), "acero_oscuro"); M.cil((t * .95, 0, zt - .09), (t * .95, 0, zt - .03), .012, "acero", 6)
    M.toro((0, 0, zt - .03), .13, .012, "acero", 26, 6); M.calco("oxido_0", (0, -t - .024, zt - .05), (0, -1, 0), .04, ancho=.3)
    # ---- riel de aluminio de 2,4 m con carro tope, transportador de angulo y vientos
    xr, yr = 0, .62; M.caja((xr - .16, yr - .1, H + .02), (xr + .16, yr + .22, H + .04), "aluminio_cepillado", bd=.9); M.caja((xr - .05, yr - .02, H + .04), (xr + .05, yr + .1, H + .5), "aluminio_cepillado", ch=.006, bd=.8); q = .02
    with M.en((xr, yr - .045, H + .1)):
        for dx in (-1, 1): M.caja((dx * .02 - .009, -.02, 0), (dx * .02 + .009, .02, 2.6), "aluminio", sin="", bd=.9, paso=.65)
        M.caja((-.02, -.008, 0), (.02, .012, 2.6), "aluminio_negro", bd=.3); M.caja((-.034, -.026, -.02), (.034, .026, .0), "plastico_negro"); M.caja((-.034, -.026, 2.6), (.034, .026, 2.615), "plastico_naranja", bd=.9); M.caja((-.045, -.04, .74), (.045, .03, .8), "plastico_naranja", ch=.005); [M.cil((-.031, 0, zz), (-.036, 0, zz), .008, "acero", 6) for zz in (.15, .3)]
        for k in range(3): a_ = 90 + 120 * k; M.barra((0, .02, 2.2), (1.5 * math.cos(a_ * RAD), .02 + 1.5 * math.sin(a_ * RAD) * (.72 if k else 1), -.09), .004, "acero", 4); M.cil((1.5 * math.cos(a_ * RAD), .02 + 1.5 * math.sin(a_ * RAD) * (.72 if k else 1), -.1), (1.5 * math.cos(a_ * RAD), .02 + 1.5 * math.sin(a_ * RAD) * (.72 if k else 1), -.03), .012, "acero", 6)
        M.calco("cinta_plata_0", (0, -.021, 1.4), (0, -1, 0), .05, ancho=.06, sep=.003)
    M.torno([(.0, .0), (.11, 0), (.11, .006), (0, .006)], "aluminio_cepillado", 24, ang=(0, 180), c=(xr + .056, yr + .03, H + .36), eje=(1, 0, 0)); M.calco("regla", (xr + .0635, yr + .03, H + .4), (1, 0, 0), .05)
    _pc_cosas(M, H)
    M.eng("base", (0, 0, zt)); M.eng("riel", (0, yr - .065, zt), (0, 0, 1)); M.eng("control", (3.02, -2.62, 1.0)); M.col((-.7, -1.1, H), (.7, .7, zt - .05)); M.col((-.08, .52, H), (.08, .72, 2.9))
def _pc_cosas(M, H):
    """Lo que rodea a la plataforma chica: parapeto, consola, bateria, matafuego, balde, cubiertas, banco."""
    R = M.rnd
    # ---- parapeto de madera con ventana de acrilico y bolsas de arena
    with M.en((-2.95, 2.55, H), rz=49):
        w, h = 1.05, 1.75; m = "madera_vieja"
        for x in (-w, 0, w): _tablon(M, (x, 0, 0), (x, 0, h), .07, .09, m); _tablon(M, (x, .62, 0), (x, .05, 1.2), .05, .07, m); _tablon(M, (x, 0, .035), (x, .72, .035), .05, .07, m)
        M.caja((-w - .05, -.075, .02), (w + .05, -.045, .98), "contrachapado", bd=.7); M.caja((-w - .05, -.075, 1.42), (w + .05, -.045, h + .03), "osb", bd=.7); M.caja((-w - .05, -.075, .98), (-w + .12, -.045, 1.42), "contrachapado"); M.caja((w - .12, -.075, .98), (w + .05, -.045, 1.42), "contrachapado"); M.caja((-w + .1, -.045, .94), (w - .1, -.037, 1.46), "vidrio"); [M.cil((x, -.076, z), (x, -.08, z), .012, "oxidado", 6) for x in (-w, 0, w) for z in (.1, .5, .9, 1.5, 1.7)]
        M.calco("casco_obligatorio", (.66, -.076, .78), (0, -1, 0), .2, 3); M.calco("peg_calavera", (-.72, -.076, .72), (0, -1, 0), .26, -9); M.calco("peg_casa", (-.34, -.076, .62), (0, -1, 0), .17, 6); M.calco("marcador_4", (.12, -.076, 1.6), (0, -1, 0), .2); M.calco("quemadura_1", (.2, -.076, .3), (0, -1, 0), .6, 40, sep=.006); M.calco("salpicadura_azul", (-.8, -.076, 1.58), (0, -1, 0), .22); M.calco("cinta_plata_1", (.5, -.046, 1.2), (0, -1, 0), .06, 35, ancho=.4, sep=.012)
        for f, n in ((0, 4), (1, 4), (2, 3)): [_saco(M, (-.9 + i * .58 + (f % 2) * .26 + R.uniform(-.02, .02), -.3 + R.uniform(-.03, .03), f * .145), R.uniform(-7, 7), m="cuerda" if (i + f) % 4 else "tela_gris") for i in range(n)]
    a = 49 * RAD; [M.col((-2.95 + math.cos(a) * q - .22, 2.55 + math.sin(a) * q - .22, H), (-2.95 + math.cos(a) * q + .22, 2.55 + math.sin(a) * q + .22, H + 1.75)) for q in (-.9, -.45, 0, .45, .9)]
    # ---- mesa de control: cajon de fruta con consola, llave, boton y bateria con pinzas; cable hasta el soporte
    with M.en((2.95, -2.65, H), rz=-28):
        cajon(M, (0, 0, 0), (.8, .52, .62), 0, calco="fragil"); M.caja((-.27, -.19, .62), (.27, .19, .76), "plastico_naranja", ch=.02, bd=.8); M.caja((-.24, -.165, .755), (.24, .165, .768), "aluminio_cepillado", bd=.8)
        with M.en((0, .19, .76), rx=-68): M.caja((-.27, 0, .0), (.27, .35, .07), "plastico_naranja", ch=.02, bd=.8); M.caja((-.24, .02, -.004), (.24, .33, .0), "plastico_negro"); M.calco("peg_rayo", (-.1, .17, .07), (0, 0, 1), .16, 12); M.calco("peg_llama", (.11, .2, .07), (0, 0, 1), .14, -8)
        M.cil((-.13, -.04, .768), (-.13, -.04, .79), .034, "plastico_amarillo", 18); M.cil((-.13, -.04, .79), (-.13, -.04, .815), .026, "plastico_rojo", 18); M.cil((.0, -.07, .768), (.0, -.07, .78), .014, "acero", 12); M.caja((-.003, -.085, .78), (.003, -.055, .81), "laton"); [M.cil((.08 + i * .045, .07, .768), (.08 + i * .045, .07, .778), .009, q, 10) for i, q in enumerate(("led_verde", "led_ambar", "led_rojo"))]; M.caja((-.2, .04, .768), (-.02, .12, .771), "pantalla"); [M.barra((.08 + i * .06, -.06, .768), (.08 + i * .06, -.055, .795), .004, "acero", 6) for i in range(3)]; M.calco("no_tocar", (.13, -.13, .768), (0, 0, 1), .045); M.calco("cinta_2", (-.12, -.13, .768), (0, 0, 1), .03, ancho=.12, sep=.002)
        M.caja((.3, -.62, 0), (.56, -.45, .2), "plastico_negro", ch=.008, bd=.7); M.caja((.29, -.63, .2), (.57, -.44, .225), "plastico_gris", ch=.006); [M.cil((x, -.535, .225), (x, -.535, .25), .012, "laton", 10) for x in (.35, .51)]; M.caja((.33, -.56, .235), (.37, -.51, .27), "plastico_rojo", ch=.005); M.caja((.49, -.56, .235), (.53, -.51, .27), "plastico_negro", ch=.005); M.tubo([(.35, -.53, .26), (.3, -.5, .45), (.2, -.25, .72), (.18, -.19, .7)], .006, "plastico_rojo", 5, codo=.08); M.tubo([(.51, -.53, .26), (.42, -.42, .5), (.24, -.22, .74), (.22, -.19, .7)], .006, "plastico_negro", 5, codo=.08); M.calco("alto_voltaje", (.43, -.6205, .1), (0, -1, 0), .09)
    M.tubo([(2.62, -2.55, H + .72), (2.4, -2.42, H + .4), (2.2, -2.3, H + .02), (1.9, -1.5, H + .012), (2.05, -.8, H + .012), (1.5, -.1, H + .012), (1.1, .35, H + .012), (.72, .3, H + .012), (.5, .2, H + .35), (.3, .12, .86)], .008, "plastico_naranja", 6, codo=.3); M.tubo([(2.62, -2.52, H + .7), (2.3, -2.5, H + .3), (2.1, -2.42, H + .015), (1.7, -1.7, H + .012), (1.75, -.9, H + .012), (1.3, -.2, H + .012), (.95, .3, H + .012), (.7, .34, H + .012)], .006, "plastico_negro", 5, codo=.3); manguera(M, (2.3, -1.25, H + .012), .22, 4, .008, "plastico_naranja")
    # ---- seguridad: matafuego en su poste, baldes de arena y agua, cartel
    with M.en((3.55, .9, H)): _tablon(M, (0, 0, -.1), (0, 0, 1.5), .09, .09); matafuego(M, (0, -.05, .55), 0, False); M.caja((-.36, -.065, 1.18), (.36, -.045, 1.42), "pintura_roja", bd=.8); M.calco("extintor", (0, -.066, 1.3), (0, -1, 0), .19)
    for x, y, c, q in ((3.2, .55, "pintura_roja", "arena"), (3.62, .32, "galvanizado", "vidrio_oscuro")): M.torno([(.0, .0), (.105, 0), (.145, .28), (.152, .285), (.15, .29), (.138, .275), (.1, .02)], c, 22, c=(x, y, H), bd=.8); M.torno([(.132, .22), (.0, .225 if q == "arena" else .22)], q, 22, c=(x, y, H)); M.toro((x, y, H + .285), .15, .006, "acero", 20, 5, ang=(-20, 200), eje=(0, 1, .55))
    with M.en((-3.6, -2.75, 0), rz=22): _tablon(M, (0, 0, 0), (0, 0, 1.6), .08, .08); M.caja((-.48, -.065, .98), (.48, -.04, 1.56), "contrachapado", bd=.8); M.caja((-.45, -.068, 1.01), (.45, -.064, 1.53), "pintura_vieja"); letras(M, "ALEJATE", (0, -.068, 1.37), (0, -1, 0), .15, "pintura_roja", .002); letras(M, "15 METROS", (0, -.068, 1.17), (0, -1, 0), .11, "pintura_negra", .002); [M.cil((x, -.068, z), (x, -.074, z), .01, "oxidado", 6) for x in (-.4, .4) for z in (1.05, 1.49)]
    # ---- cubiertas, banco de bloques, tablon, caja de herramientas, taza, trapos
    for i, (x, y) in enumerate(((-3.45, -.45), (-3.42, -.42), (-3.47, -.47))): neumatico(M, (x, y, H + .1 + i * .19), .32, .19, n=22)
    neumatico(M, (-3.0, -.02, H + .31), .31, .18, (.8, .55, .12), n=22); M.col((-3.8, -.8, H), (-3.1, -.1, H + .6))
    with M.en((2.55, 3.1, H), rz=-8):
        for x in (-.8, .8): [M.caja((x - .1, -.19, z), (x + .1, .19, z + .19), "bloque", bd=.7) for z in (0, .2)]
        _tablon(M, (-1.15, -.08, .41), (1.15, -.08, .41), .17, .035); _tablon(M, (-1.12, .1, .41), (1.18, .1, .41), .17, .035); M.col((-1.15, -.2, 0), (1.15, .2, .43)); M.caja((-.95, -.14, .43), (-.45, .1, .6), "pintura_roja", ch=.012, bd=.9); M.caja((-.96, -.15, .6), (-.44, .11, .65), "pintura_roja", ch=.012, bd=.9); M.tubo([(-.85, -.02, .65), (-.85, -.02, .72), (-.55, -.02, .72), (-.55, -.02, .65)], .01, "acero", 6, codo=.03); M.calco("peg_planeta", (-.7, -.151, .52), (0, -1, 0), .09, 10); M.cil((.2, .02, .43), (.2, .02, .53), .04, "pintura_blanca", 16); M.toro((.245, .02, .48), .025, .006, "pintura_blanca", 12, 5, eje=(0, 1, 0)); M.torno([(.034, .528), (.0, .5281)], "vidrio_oscuro", 14, c=(.2, .02, 0)); trapo(M, (.62, .02, .43), rz=20); rollo(M, (.98, -.05, .455))
    [_suelto(M, (3.35 + i * .05, 1.75 + i * .21, H + k * .19), (.39, .19, .19), 4 * i + 90 * k, "bloque") for i, k in ((0, 0), (1, 0), (0, 1))]; tacho(M, (-3.35, -1.5, H), "pintura_azul", 20, n=22); cono(M, (3.6, -3.1, H), .5); cono(M, (-1.2, 3.55, H), .5, caido=True, rz=50); pallet(M, (-3.1, 4.75, .02), 12); _manga(M, (3.75, 3.75, 0), 3.4, .28, (1, .35, -.2))

# ================================================================= zona de aterrizaje (80 m de diametro)
def _texto_arco(M, t, r, a0, alto, m, z, arriba=1, esp=.003, k=1.02):
    """Texto en arco centrado en el angulo a0. arriba=1: las letras miran hacia afuera (arco de arriba); -1: hacia el centro."""
    d = k * alto / r / RAD; n = len(t)
    for i, c in enumerate(t):
        if c == " ": continue
        a = a0 - arriba * (i - (n - 1) / 2) * d
        with M.en((r * math.cos(a * RAD), r * math.sin(a * RAD), z), rz=a - 90 * arriba): letras(M, c, (0, 0, 0), (0, 0, 1), alto, m, esp)
def zona_aterrizaje(M):
    """Circulo de hormigon de 80 m, 15 cm sobre el suelo: losas en anillos, marcas propias, centro quemado."""
    H, RZ = .15, 39.55; R = M.rnd; bl, na, am = "linea_blanca", "pintura_naranja", "linea_amarilla"
    # ---- fondo oscuro (se ve en las juntas), canto y losas de tonos distintos
    n = 96 if M.q == 0 else 48 if M.q == 1 else 24; M._poli([(RZ * math.cos(a), RZ * math.sin(a)) for a in np.arange(n) * TAU / n], H - .02, 1, "asfalto"); M.torno([(40.0, 0), (39.8, .03), (RZ, H - .002)], "hormigon", n, arista=60); _col_anillo(M, 0, RZ, 0, H, 4.0)
    ani = ((0, 7.4, 4), (7.4, 14.6, 8), (14.6, 22.0, 16), (22.0, 30.6, 24), (30.6, RZ, 32)); g = .035
    for r0, r1, k in ani:
        for i in range(k):
            a0, a1 = TAU * i / k, TAU * (i + 1) / k; q = max(1, round((a1 - a0) / TAU * n)); A = np.linspace(a0 + g / r1, a1 - g / r1, q + 1); B_ = np.linspace(a0 + g / max(r0, 1), a1 - g / max(r0, 1), q + 1); p = [((r1 - g) * math.cos(a), (r1 - g) * math.sin(a)) for a in A] + ([((r0 + g) * math.cos(a), (r0 + g) * math.sin(a)) for a in B_[::-1]] if r0 else [(g * 1.4 * math.cos((a0 + a1) / 2), g * 1.4 * math.sin((a0 + a1) / 2))]); m = R.choice(("hormigon", "hormigon", "hormigon", "asfalto_viejo", "hormigon")) if r1 > 8 else "hormigon"; M._poli(p, H, 1, m)
            if r0 > 14 and M.q == 0 and R.random() < .13: a = (a0 + a1) / 2 + R.uniform(-.03, .03); r = R.uniform(r0 + 2, r1 - 2); w, d = R.uniform(1.4, 3.6), R.uniform(1.2, 2.6); _suelto(M, (r * math.cos(a), r * math.sin(a), H - .004), (w, d, .009), a / RAD, R.choice(("hormigon", "asfalto", "hormigon")))
    # ---- marcas: aros gastados, cruz de orientacion, nombre y emblema propio al centro
    z = H + .007; circulo(M, (0, 0), 37.6, .9, bl, z, 160 if M.q == 0 else 72, roto=.10); circulo(M, (0, 0), 27.6, .7, na, z, 130 if M.q == 0 else 64, roto=.14); circulo(M, (0, 0), 16.4, .6, bl, z, 100 if M.q == 0 else 48, roto=.2); circulo(M, (0, 0), 11.2, .4, na, z, 80 if M.q == 0 else 40, roto=.3)
    for k in range(4):
        with M.en(rz=90 * k): linea(M, (17.6, 0), (26.4, 0), .8, bl, z, .16); M._poli([(28.6, -1.0), (30.5, 0), (28.6, 1.0)], z, 1, bl)
        with M.en(rz=90 * k + 45): [linea(M, (29.0 + i * 1.6, -.35), (29.0 + i * 1.6, .35), 1.0, am, z, 0) for i in range(3)]
    _texto_arco(M, "BIENVENIDO A CASA", 32.6, 67.5, 2.6, bl, z, 1); _texto_arco(M, "DEL PATIO A MARTE", 32.6, 247.5, 2.6, bl, z, -1); letras(M, "Z1", (18.8, -11.3, z), (0, 0, 1), 4.2, na, .003); letras(M, "Z1", (-18.8, 11.3, z), (0, 0, 1), 4.2, na, .003)
    with M.en((0, 0, H + .02), esc=(1, 1, .1)): mural(M, (0, 0, 0), (0, 0, 1), 6.0)
    # ---- quemaduras de aterrizajes, no todos al centro
    k = 0
    for x, y, t in [(R.gauss(0, 3.4), R.gauss(0, 3.4), R.uniform(3.5, 7.0)) for _ in range(13)] + [(9.5, -12, 6.5), (10.6, -12.6, 4.2), (-13.5, 5.8, 6.0), (4.2, 15.6, 5.2), (-6.0, -14.4, 5.0), (21, 6, 5.5), (22.0, 6.6, 3.0)]: k += 1; M.calco("quemadura_%d" % (k % 2), (x, y, H), (0, 0, 1), t, R.uniform(0, 360), sep=.034 + k * .0008)
    for i in range(14): a = TAU * i / 14 + R.uniform(-.15, .15); t = R.uniform(4.4, 8.0); q = 4.8 + t / 2; M.calco("hollin_%d" % (i % 2), (q * math.cos(a), q * math.sin(a), H), (0, 0, 1), t, a / RAD - 90, sep=.009 + i * .0008)
    for i in range(40): a = R.uniform(0, TAU); r = math.sqrt(R.uniform(.12, 1)) * 38; M.calco(("aceite_0", "humedad_0", "rasponazo_0", "oxido_0", "aceite_2", "humedad_1", "rasponazo_2", "salpicadura_blanca")[i % 8], (r * math.cos(a), r * math.sin(a), H), (0, 0, 1), R.uniform(1.0, 3.0), R.uniform(0, 360), sep=.012 + i * .0004)
    for r, a, d in ((9.5, -51.6, 128), (13.5, 157, 67), (21.8, 16, 106)): [(lambda x, y: [M.calco("rasponazo_1", (x + 1.6 * math.cos((d + 90 * j) * RAD), y + 1.6 * math.sin((d + 90 * j) * RAD), H), (0, 0, 1), .8, d + 90 * j, sep=.045 + j * .001) for j in range(4)])(r * math.cos(a * RAD), r * math.sin(a * RAD))]
    # ---- luces a ras, desagues, cartelitos y pasto en el borde
    for i in range(24):
        a = TAU * i / 24; x, y = 38.9 * math.cos(a), 38.9 * math.sin(a); M.cil((x, y, H), (x, y, H + .05), .2, "acero_oscuro", 14); M.cil((x, y, H + .05), (x, y, H + .1), .13, ("led_verde", "luz_fria", "led_ambar")[i % 3], 12)
    for i in range(4):
        a = 45 + 90 * i
        with M.en(rz=a + 11.25): rejas(M, 34.6, -1.6, 35.2, 1.6, H + .012, AO_)
        with M.en((40.0 * math.cos((a + 20) * RAD), 40.0 * math.sin((a + 20) * RAD), 0), rz=a + 110): M.caja((-.5, -.12, 0), (.5, .12, .2), "hormigon", ch=.02); M.cil((0, 0, .2), (0, 0, 1.2), .03, GA, 8); M.caja((-.42, -.05, .75), (.42, -.03, 1.35), "pintura_blanca", ch=.006); M.calco("no_pisar" if i % 2 else "cuidado_caliente", (0, -.05, 1.05), (0, -1, 0), .4)
    for i in range(34): a = R.uniform(0, TAU); mata(M, (39.95 * math.cos(a), 39.95 * math.sin(a), 0), R.uniform(.15, .45), 6)
    M.eng("base", (0, 0, H), None, 80.0)

# ================================================================= barcaza de aterrizaje
def _hongo(M, p, h=.9, r=.28, m="pintura_blanca"):
    p = V(*p); M.cil(p, p + V(0, 0, h), r * .62, m, 14); M.torno([(r, h - .12), (r * 1.05, h), (r * .7, h + r * .45), (0, h + r * .55)], m, 18, c=p, bd=.6); M.torno([(r * .6, h - .1), (r, h - .12)][::-1], AO_, 18, c=p)
def _bita(M, p, rz=0):
    with M.en(p, rz=rz): M.caja((-.85, -.35, 0), (.85, .35, .07), "pintura_negra", bd=.8); [(M.cil((x, 0, .07), (x, 0, .72), .19, "pintura_negra", 18, bd=.8), M.cil((x, 0, .72), (x, 0, .8), .25, "pintura_negra", 18, bd=.9)) for x in (-.5, .5)]; M.toro((-.5, 0, .28), .24, .045, "cuerda", 18, 6); M.toro((-.5, 0, .37), .235, .045, "cuerda", 18, 6)
def barcaza(M):
    """Barcaza autonoma: flotacion en z=0, cubierta de 90 x 52 m en z=5, proa hacia +X. Se llama YA MERITO."""
    D, L, W, B2 = 5.0, 45.0, 26.0, 17.0; R = M.rnd; cu, az, ro, bl = "pintura_gris_osc", "pintura_azul", "pintura_roja", "linea_blanca"
    # ---- casco cajon con proa y popa en rampa: antifouling rojo abajo, azul arriba
    X = [-43.0, -38.5, -34.0] + list(np.linspace(-34, 34, 17)[1:-1]) + [34.0, 38.5, 43.0]; zb = lambda x: mezcla(-3.0, .55, max(0.0, (abs(x) - 34) / 9) ** 1.25); M.loft([[(x, -B2, zb(x)), (x, B2, zb(x)), (x, B2, max(.62, .6)), (x, B2, 4.45), (x, -B2, 4.45), (x, -B2, .62)] for x in X], az, tapas=(True, True), liso=0, bd=.4, mats=lambda i, j: ro if j in (0, 1, 5) else None); M.col((-43, -B2, -3), (43, B2, 4.5))
    # ---- cubierta: chapa gris con parches, costuras de soldadura y bordes
    M.plano("z", 1, D, -L, -W, L, W, cu, 4.0); M.plano("z", -1, 4.45, -L, -W, L, W, az, 4.4); [M.plano("y", s_, s_ * W, -L, 4.45, L, D, az, 4.0) or M.plano("x", s_, s_ * L, -W, 4.45, W, D, az, 4.0) for s_ in (-1, 1)]; M.col((-L, -W, 4.3), (L, W, D))
    if M.q < 2: [M.cuad((x - .03, -W, D + .003), (x + .03, -W, D + .003), (x + .03, W, D + .003), (x - .03, W, D + .003), "hollin", n=(0, 0, 1)) for x in np.arange(-40, 41, 5.0)]; [M.cuad((-L, y - .03, D + .003), (L, y - .03, D + .003), (L, y + .03, D + .003), (-L, y + .03, D + .003), "hollin", n=(0, 0, 1)) for y in np.linspace(-21.7, 21.7, 11)]
    for x, y, w, d, m in ((-25, -21.7, 5, 4.34, "pintura_gris"), (10, 13.02, 5, 4.34, "pintura_vieja"), (20, -13.02, 5, 4.34, "pintura_gris"), (-15, 8.68, 5, 4.34, "pintura_negra"), (-30, 13.02, 5, 4.34, "pintura_vieja"), (25, 4.34, 5, 4.34, "pintura_gris"), (-10, -26, 5, 4.3, "pintura_negra"), (15, -26, 5, 4.3, "pintura_gris"), (-5, 21.7, 10, 4.3, "pintura_gris"), (5, -13.02, 5, 4.34, "pintura_negra"), (-35, -4.34, 5, 4.34, "pintura_gris"), (30, 17.36, 5, 4.34, "pintura_negra")): M.caja((x, y, D), (x + w, y + d, D + .006), m, sin="zxXyY")
    for s_ in (-1, 1):  # brazola con imbornales
        for x in np.arange(-L, L - 1, 6.0): M.caja((x + .25, s_ * W - (.22 if s_ > 0 else 0), D), (x + 5.75, s_ * W + (.22 if s_ < 0 else 0), D + .28), "pintura_amarilla", bd=.9); M.calco("oxido_chorreado_%d" % R.randint(0, 2), (x + .1, s_ * W, D - .3), (0, s_, 0), .52, ancho=.7, sep=.012) if M.q == 0 else None
        for y in np.arange(-W, W - 1, 6.5): M.caja((s_ * L - (.22 if s_ > 0 else 0), y + .25, D), (s_ * L + (.22 if s_ < 0 else 0), y + 6.25, D + .28), "pintura_amarilla", bd=.9)
    # ---- alas sobre puntales, defensas de cubiertas con cadenas
    for s_ in (-1, 1):
        for x in np.arange(-40, 41, 5.0): M.viga((x, s_ * B2, 1.3), (x, s_ * (W - 1.2), 4.3), .4, .4, az, (1, 0, 0), bd=.6); M.caja((x - .15, min(s_ * B2, s_ * W), 4.0), (x + .15, max(s_ * B2, s_ * W), 4.45), az, sin="Z", bd=.6); M.poli3([(x - .03, s_ * B2, 4.2), (x - .03, s_ * B2, 2.4), (x - .03, s_ * (B2 + 3.2), 4.2)][::s_], az); M.poli3([(x + .03, s_ * B2, 4.2), (x + .03, s_ * B2, 2.4), (x + .03, s_ * (B2 + 3.2), 4.2)][::-s_], az)
        M.viga((-L + 1, s_ * (W - 1.2), 4.25), (L - 1, s_ * (W - 1.2), 4.25), .3, .5, az, (0, 0, 1), cortes=5.0)
        for i, x in enumerate(np.arange(-28.5, 29, 4.75)):
            y = s_ * (W + .36); liviano(M, lambda N: neumatico(N, (0, 0, 0), .92, .62, (0, 1, 0), n=36), (x + R.uniform(-.1, .1), y, 3.75 + R.uniform(-.12, .12))); [M.tubo([(x + q * .3, s_ * (W - .3), D + .06), (x + q * .3, s_ * (W + .25), D + .02), (x + q * .5, y, 4.3)], .045, "oxidado", 5, codo=.1) for q in (-1, 1)]
    for s_ in (-1, 1): [liviano(M, lambda N: neumatico(N, (0, 0, 0), .92, .62, (1, 0, 0), n=36), (s_ * (L + .36), y, 3.75)) for y in (-16, -10.5, -5, .5, 6, 11.5)]; [M.calco("oxido_chorreado_%d" % (k % 3), (s_ * 43, -14.5 + k * 5.6, 2.9), (s_, 0, 0), 2.8, ancho=1.8, sep=.01 + k * .001) for k in range(6)]; [M.numero(4 - k, (s_ * 43, -16.1 * s_, .9 + k * .8), (s_, 0, 0), .36, sep=.02) for k in range(4)]; letras(M, "YA MERITO", (s_ * 43, 0, 2.55), (s_, 0, 0), 1.7, "pintura_blanca", .03)
    # ---- cuatro propulsores azimutales azules que se bajan al agua
    for sx in (-1, 1):
        for sy in (-1, 1):
            with M.en((sx * 38.6, sy * W, 0), rz=0 if sy < 0 else 180):
                M.caja((-2.3, .3, D), (2.3, 4.2, D + .3), "pintura_negra", bd=.8); M.caja((-1.9, .9, D + .3), (1.9, 3.9, D + 2.9), "pintura_azul", ch=.06, paso=1.3, bd=.7); celosia_aire(M, (0, 3.9, D + 1.6), (0, 1, 0), 2.4, 1.5, "pintura_gris_osc", .2, .08); M.cil((-1.2, 2.4, D + 2.9), (-1.2, 2.4, D + 3.9), .16, "oxidado", 14); M.cil((-1.2, 2.4, D + 3.9), (-1.2, 2.15, D + 4.1), .16, "oxidado", 14); M.col((-2.0, .3, D), (2.0, 4.2, D + 2.9))
                for x in (-1.15, 1.15): M.extru([(-.7, 0), (.7, 0), (.45, 2.6), (-.45, 2.6)], (x - .12, .35, D + .3), (x + .12, .35, D + .3), "pintura_azul", (0, 0, 1), bd=.8)
                M.caja((-.75, -1.65, -1.5), (.75, -.45, D + 3.3), "pintura_azul", ch=.08, paso=1.6, bd=.7); M.caja((-.95, -1.8, D + 3.3), (.95, -.3, D + 3.8), "pintura_blanca", ch=.05, bd=.8); M.cil((0, -1.05, D + 3.8), (0, -1.05, D + 4.7), .42, "pintura_gris", 20); M.cil((0, -1.05, D + 4.7), (0, -1.05, D + 4.85), .5, "pintura_gris_osc", 20); M.cil((-1.4, .2, D + 2.4), (1.4, .2, D + 2.4), .2, "acero", 14); [M.cil((x, .3, D + 1.2), (x, -.45, D - .1), .11, "inox_pulido", 10) for x in (-.5, .5)]
                M.cil((0, -1.05, -1.5), (0, -1.05, -2.1), .5, "pintura_azul", 18); M.cil((-.9, -1.05, -2.7), (.8, -1.05, -2.7), .42, "pintura_azul", 20, r1=.28); M.torno([(1.0, -.55), (1.22, -.5), (1.3, .1), (1.12, .55), (1.05, .5), (1.04, -.5), (1.0, -.55)], "pintura_azul", 28, c=(.55, -1.05, -2.7), eje=(1, 0, 0), arista=40, bd=.6)
                if M.q < 2:
                    for k in range(4): a = TAU * k / 4 + .4; c, s2 = math.cos(a), math.sin(a); u, v = V(0, c, s2), V(0, -s2, c); p = V(.62, -1.05, -2.7); M.cuad(p + u * .25 - v * .12 + V(-.1, 0, 0), p + u * .98 - v * .3 + V(-.16, 0, 0), p + u * .98 + v * .3 + V(.16, 0, 0), p + u * .25 + v * .12 + V(.1, 0, 0), "laton", doble=True, bd=.9)
                peligro(M, (-2.2, .36, D + .301), (2.2, .36, D + .301), .14, paso=.4); M.calco("peligro", (1.905, 2.4, D + 1.8), (1, 0, 0), .7, sep=.01); M.calco("oxido_chorreado_0", (0, -1.651, 3.2), (0, -1, 0), 2.2, sep=.01); M.calco("humedad_1", (0, -1.651, .4), (0, -1, 0), 1.5, sep=.012); M.numero((sx > 0) * 2 + (sy > 0) + 1, (0, -1.651, D + 1.9), (0, -1, 0), .9, sep=.01)
    _bz_cubierta(M, D, L, W); M.eng("base", (0, 0, D), None, 52.0)
def _bz_cubierta(M, D, L, W):
    """Pintura, mugre y equipos de la cubierta de la barcaza."""
    R = M.rnd; bl, na, z = "linea_blanca", "pintura_naranja", D + .011
    circulo(M, (0, 0), 22.2, .8, bl, z, 96 if M.q == 0 else 44, (-43, 223), roto=.13); circulo(M, (0, 0), 14.2, .6, na, z, 96 if M.q == 0 else 48, roto=.18); circulo(M, (0, 0), 9.0, .35, bl, z, 72 if M.q == 0 else 36, roto=.3)
    with M.en((0, 0, D + .024), esc=(1, 1, .12)): mural(M, (0, 0, 0), (0, 0, 1), 4.6)
    letras(M, "YA MERITO", (0, -18.9, z), (0, 0, 1), 4.4, bl, .003); letras(M, "OJO: AGUA ALREDEDOR", (0, 24.2, z), (0, 0, 1), 1.4, bl, .003); [linea(M, (s_ * 32, -24.6), (s_ * 32, 24.6), .4, "linea_amarilla", z, .25) for s_ in (-1, 1)]; [linea(M, (s_ * 24, 0), (s_ * 31, 0), .6, bl, z, .2) for s_ in (-1, 1)]
    k = 0
    for x, y, t in [(R.gauss(0, 3.0), R.gauss(0, 3.0), R.uniform(4, 7.6)) for _ in range(12)] + [(-9, 6.4, 6.4), (8.4, -6.0, 5.4), (15.4, 9.2, 5.0), (-14.6, -7.4, 4.6)]: k += 1; M.calco("quemadura_%d" % (k % 2), (x, y, D), (0, 0, 1), t, R.uniform(0, 360), sep=.040 + k * .001)
    for i in range(12): a = TAU * i / 12 + R.uniform(-.2, .2); t = R.uniform(4.6, 8.0); q = 3.6 + t / 2; M.calco("hollin_%d" % (i % 2), (q * math.cos(a), q * math.sin(a), D), (0, 0, 1), t, a / RAD - 90, sep=.013 + i * .0008)
    for i in range(44): x, y = R.uniform(-32, 32), R.uniform(-25, 25); M.calco(("oxido_0", "humedad_0", "oxido_1", "aceite_0", "rasponazo_0", "oxido_0", "humedad_1", "rasponazo_2")[i % 8], (x, y, D), (0, 0, 1), R.uniform(1.4, 4.2), R.uniform(0, 360), sep=.014 + i * .0003)
    # puntos de amarre a cubierta
    for x in (-24, -16, -8, 8, 16, 24):
        for y in (-13, 13): M.cil((x, y, D), (x, y, D + .03), .28, "oxidado", 14); M.toro((x, y, D + .05), .13, .03, "acero", 12, 5, eje=(0, .6, 1))
    # ---- muros parallamas en las dos puntas, con puntales por detras
    for s_ in (-1, 1):
        x = s_ * 34.6; M.caja((x - .12, -15.5, D), (x + .12, 15.5, D + 3.6), "pintura_gris", paso=2.2, bd=.6, col=True); [M.caja((x + s_ * .12, y - .06, D), (x + s_ * .34, y + .06, D + 3.6), "pintura_gris", bd=.7) for y in np.arange(-15.4, 15.5, 2.2)] if M.q < 2 else None; [M.viga((x + s_ * .2, y, D + 3.0), (x + s_ * 1.9, y, D + .05), .18, .18, "pintura_gris") for y in np.arange(-13.2, 13.3, 4.4)]
        n = V(-s_, 0, 0); peligro(M, (x - s_ * .12, -15.4, D + .35), (x - s_ * .12, 15.4, D + .35), .5, n, .7, sep=.006)
        for i in range(7): M.calco(("hollin_0", "quemadura_1", "hollin_1", "oxido_chorreado_0")[i % 4], (x - s_ * .12, -13 + i * 4.3, D + 1.7), n, 3.2 if i % 4 != 3 else 2.2, sep=.01 + i * .0015)
        letras(M, "NO ERA AQUI" if s_ < 0 else "CASI CASI", (x - s_ * .12, 0, D + 2.75), n, .95, "pintura_blanca", .02, .012)
    # ---- proa (+X): contenedores blindados, taller, malacate, radomo
    for i, (y, m) in enumerate(((-11.5, "pintura_azul"), (-8.6, "pintura_blanca"), (10.2, "pintura_naranja"))):
        with M.en((40.6, y, D), rz=0): contenedor(M, 6.06, m, num=(507, 212, 388)[i]); [M.caja((-3.1, s_ * 1.26 - .03, .25), (3.1, s_ * 1.26 + .03, 1.9), "pintura_gris_osc", bd=.7) for s_ in (-1, 1)] if i != 1 else None
    with M.en((40.6, -10.0, D + 2.59)): contenedor(M, 6.06, "pintura_gris", num=119)
    with M.en((40.2, 3.4, D)): M.caja((-1.5, -1.5, 0), (1.5, 1.5, 1.5), "pintura_blanca", ch=.04, bd=.6, col=True); M.cil((0, 0, 1.5), (0, 0, 1.9), .9, "pintura_gris", 22); M.esfera((0, 0, 3.0), 1.45, "fibra_vidrio", 26, desde=0, hasta_=140); puerta(M, (0, -1.5, 0), w=.7, h=1.4, m="pintura_gris", antipanico=False); M.calco("radiacion", (-1.0, -1.505, 1.0), (0, -1, 0), .32); M.calco("negro_chorreado_1", (1.0, -1.505, .9), (0, -1, 0), .9)
    with M.en((40.4, -3.0, D)): M.caja((-1.3, -1.6, 0), (1.3, 1.6, .16), "pintura_negra"); [M.extru([(-.8, .1), (.8, .1), (.4, 1.35), (-.4, 1.35)], (0, y - .06, 0), (0, y + .06, 0), "pintura_naranja", (0, 0, 1), bd=.8) for y in (-1.2, 1.2)]; M.cil((0, -1.2, .95), (0, 1.2, .95), .34, "acero_oscuro", 20); [M.toro((0, y, .95), .4, .055, "acero", 18, 6, eje=(0, 1, 0)) for y in np.arange(-1.0, 1.05, .115)] if M.q == 0 else M.cil((0, -1.05, .95), (0, 1.05, .95), .45, "acero", 14); [M.torno([(.3, y - .04), (.72, y - .04), (.72, y + .04), (.3, y + .04)], "pintura_naranja", 22, c=(0, 0, .95), eje=(0, 1, 0)) for y in (-1.1, 1.1)]; M.caja((-.5, 1.3, .16), (.5, 2.1, 1.2), "pintura_gris", ch=.03); M.col((-1.3, -1.6, 0), (1.3, 2.1, 1.6))
    # ---- popa (-X): generadores, tanque de combustible, tableros, robot de amarre
    for y in (-11.0, -8.2):
        with M.en((-40.4, y, D - .28 + .28), rz=0): liviano(M, generador, q=1)
        M.col((-43.4, y - .9, D), (-38.4, y + .9, D + 2.3))
    with M.en((-40.6, 9.4, D)):
        for x in (-1.7, 1.7): M.caja((x - .15, -1.0, 0), (x + .15, 1.0, .7), "pintura_gris"); 
        M.torno([(0, -2.7), (.7, -2.6), (1.15, -2.2), (1.15, 2.2), (.7, 2.6), (0, 2.7)], "pintura_blanca", 28, c=(0, 0, 1.45), eje=(1, 0, 0), arista=50, bd=.4); M.calco("inflamable", (0, -1.155, 1.5), (0, -1, 0), .7); M.calco("rp1", (1.3, -1.155, 1.5), (0, -1, 0), .4); M.calco("oxido_chorreado_1", (-1.2, -1.155, 1.1), (0, -1, 0), .9); valvula(M, (0, 0, 2.72), .08, (1, 0, 0)); M.col((-2.7, -1.15, 0), (2.7, 1.15, 2.6))
    with M.en((-37.4, 0, D), rz=90): tablero(M, 1.6, 2.1, .7, "pintura_gris", 2)
    with M.en((-37.4, 2.2, D), rz=90): tablero(M, 1.0, 2.1, .7, "pintura_crema", 1, cartel=None)
    with M.en((-29.0, 17.5, D), rz=-18):  # robot chato que sujeta el cohete despues de posarse
        M.caja((-1.9, -1.5, .35), (1.9, 1.5, .85), "pintura_naranja", ch=.05, bd=.9, col=True); [(M.extru([(-1.7, .12), (-1.45, .0), (1.45, .0), (1.7, .12), (1.7, .55), (1.45, .68), (-1.45, .68), (-1.7, .55)], (0, s_ * 1.5, 0), (0, s_ * 2.0, 0), "goma", (0, 0, 1), bd=.4), [M.cil((x, s_ * 2.0, .34), (x, s_ * 2.03, .34), .24, "acero", 14) for x in (-1.3, -.45, .45, 1.3)]) for s_ in (-1, 1)]
        for sx in (-1, 1): [(M.viga((sx * 1.2, sy * .9, .85), (sx * 1.7, sy * 1.15, 1.45), .2, .24, "pintura_gris_osc"), M.cil((sx * 1.7, sy * 1.15, 1.4), (sx * 1.7, sy * 1.15, 1.75), .12, "inox_pulido", 12), M.cil((sx * 1.7, sy * 1.15, 1.75), (sx * 1.7, sy * 1.15, 1.85), .24, "goma", 14)) for sy in (-1, 1)]
        M.caja((-.5, -.4, .85), (.5, .4, 1.15), "pintura_gris", ch=.03); M.calco("peg_sonrisa", (0, -1.505, .6), (0, -1, 0), .34); M.calco("peg_ojo", (1.2, -1.505, .62), (0, -1, 0), .24); M.cil((0, .2, 1.15), (0, .2, 1.5), .03, GA, 6); M.cil((0, .2, 1.5), (0, .2, 1.65), .07, "led_ambar", 10)
    # ---- monitores contra incendio, luces, bitas, hongos, escotillas, salvavidas
    for sx in (-1, 1):
        for sy in (-1, 1):
            with M.en((sx * 33.2, sy * 21.8, D), rz=math.degrees(math.atan2(-sy, -sx * 1.5)) + 90): M.caja((-.5, -.5, 0), (.5, .5, .2), "pintura_negra"); M.cil((0, 0, .2), (0, 0, 1.2), .15, "pintura_roja", 14); M.toro((0, 0, 1.25), .16, .06, "pintura_roja", 14, 6); M.tubo([(0, 0, 1.2), (0, .28, 1.45), (0, .1, 1.75), (0, -.5, 1.95)], .1, "pintura_roja", 12, codo=.12); M.cil((0, -.5, 1.95), (0, -1.5, 2.35), .1, "pintura_roja", 14, r1=.07); M.cil((0, -1.5, 2.35), (0, -1.6, 2.39), .1, "laton", 14); M.toro((.24, .1, 1.45), .15, .015, "acero", 14, 5, eje=(1, 0, 0)); M.col((-.4, -.4, 0), (.4, .4, 2))
            mastil_luz(M, (sx * 35.6, sy * 24.6, D), 9.0, (0, 0, D + 4), 2, .8, .14); _bita(M, (sx * 28, sy * 25.1, D)); _bita(M, (sx * 10, sy * 25.1, D)); _hongo(M, (sx * 36.5, sy * 18.8, D)); _hongo(M, (sx * 37.4, sy * 18.8, D), 1.2, .22)
        baranda(M, [(sx * 34.9, sx * -20.8, D), (sx * 34.9, sx * -16.0, D)], paso=1.6); baranda(M, [(sx * 44.5, -21.4, D), (sx * 44.5, 21.4, D)], paso=2.2)
        M.caja((sx * 36.9 - .7, -5.6, D), (sx * 36.9 + .7, -4.2, D + .55), "pintura_gris", ch=.03, bd=.8); M.torno([(.0, .68), (.42, .66), (.55, .55)][::-1], "acero", 22, c=(sx * 36.9, -4.9, D)); M.toro((sx * 36.9, -4.9, D + .75), .2, .02, "pintura_roja", 14, 5)
        for sy in (-1, 1): p = V(sx * 34.9, sy * 16.0, D); M.cil(p, p + V(0, 0, 1.5), .04, GA, 8); M.toro(p + V(sx * .12, 0, 1.2), .3, .07, na, 22, 7, eje=(1, 0, 0)); [M.toro(p + V(sx * .12, 0, 1.2), .3, .075, "pintura_blanca", 5, 7, eje=(1, 0, 0), ang=(a, a + 24)) for a in (30, 120, 210, 300)]
    # ---- mastil con antenas y luces de navegacion (babor rojo, estribor verde)
    mastil(M, (43.0, 6.6, D), 11.0, .6, "pintura_blanca", platos=2, latigos=3); M.cil((43.0, 6.6, D + 11), (43.0, 6.6, D + 11.4), .12, "luz_fria", 12); [(M.caja((44.2, s_ * 25.2 - .2, D), (44.6, s_ * 25.2 + .2, D + 1.6), "pintura_blanca", ch=.02), M.cil((44.4, s_ * 25.2, D + 1.6), (44.4, s_ * 25.2, D + 1.95), .15, "led_rojo" if s_ > 0 else "led_verde", 14)) for s_ in (-1, 1)]
    for x, y in ((-41.5, 15.5), (-40.7, 15.9), (41.6, 15.2)): tacho(M, (x, y, D), R.choice(("pintura_azul", "oxidado")), n=18)
    cajon(M, (-38.6, 14.6, D), (1.6, 1.2, 1.1), 14, col=True); pallet(M, (38.0, 15.6, D), 20); cajon(M, (38.0, 15.6, D + .15), (1.0, .8, .7), 26); manguera(M, (-36.6, -14.2, D + .04), .55, 6, .035, "goma"); [cono(M, (x, y, D), caido=c, rz=70 * x) for x, y, c in ((-33.0, 9.0, False), (-32.6, 11.2, True), (33.2, -17.4, False))]

# ================================================================= lista y vistas
MODELOS = [Modelo("plataforma_media", plataforma_media, 4.0, (.35, 1.4), None, 40), ModeloEst("mesa_media", mesa_media, 1.8, (.16, .6), None, 40, largo=5.0, zf=lambda z: min(1.0, max(0.0, (z - .5) / 2.9))), Modelo("mesa_media__mordaza", mordaza, .3, (.03, .12), None, 32, lod=1), Modelo("torre_base", torre_base, 2.0, (.22, .8), None, 32), Modelo("torre_tramo", torre_tramo, 2.0, (.22, .8), None, 32), Modelo("torre_cima", torre_cima, 2.0, (.22, .8), None, 32), Modelo("torre_grua", torre_grua, 1.0, (.2, .7), None, 24),
           Modelo("torre_brazo_umbilical", torre_brazo_umbilical, .9, (.12, .45), None, 32), Modelo("torre_brazo_tripulacion", torre_brazo_tripulacion, 1.0, (.14, .5), None, 32), Modelo("pararrayos", pararrayos, 2.0, (.5, 1.8), 0.0, 24), Modelo("torre_luces", torre_luces, 1.2, (.25, .9), 0.0, 24), Modelo("diluvio", diluvio, .8, (.1, .4), 0.0, 32), Modelo("explanada", explanada, 1.0, (.5, 2.0), None, 16)]
MODELOS += [Modelo("plataforma_grande", plataforma_grande, 5.0, (.5, 2.0), 0.0, 32), ModeloEst("mesa_grande", mesa_grande, 2.2, (.2, .8), 0.0, 32, largo=9.0, zf=lambda z: min(1.0, max(0.0, (z - .6) / 4.6))), Modelo("mesa_grande__mordaza", mordaza_grande, .5, (.04, .16), None, 32, lod=1),
            Modelo("captura_tramo", captura_tramo, 2.5, (.3, 1.1), None, 32), Modelo("captura_cima", captura_cima, 2.0, (.25, .9), None, 32), Modelo("captura_carro", captura_carro, 2.0, (.22, .8), None, 32), Modelo("captura_brazo", captura_brazo, 1.4, (.16, .6), None, 32),
            Modelo("erector", erector, 1.2, (.16, .6), None, 32), Modelo("erector_base", erector_base, .9, (.12, .5), 0.0, 32), Modelo("erector_base__gato", erector_gato, .5, (.08, .3), None, 24), Modelo("erector__gato", erector_vastago, .4, (.08, .3), None, 24),
            Modelo("plataforma_chica", plataforma_chica, .6, (.03, .12), 0.0, 40), Modelo("zona_aterrizaje", zona_aterrizaje, 1.0, (.4, 1.5), 0.0, 24), Modelo("barcaza", barcaza, 3.0, (.3, 1.1), None, 32)]
if __name__ == "__main__": principal("plataformas", MODELOS)

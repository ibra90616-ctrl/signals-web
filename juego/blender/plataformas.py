"""Plataformas de lanzamiento, torres y mesas (paquete 'plataformas'). Usa la caja de herramientas de centro.py.

Medidas en metros reales, origen a nivel del terreno (z=0) y frente hacia -Y. La llama sale hacia -Y.
  plataforma_media  cubierta a 7 m con trinchera; enganche 'base' = centro de la cubierta
  mesa_media        mesa de 5 m para un cohete de 3,7 m (se escala en XY con el diametro); enganche 'arriba' = apoyo del cohete
  torre_*           torre de servicio de 9 x 9 m, tramos de 10 m; los brazos nacen en la bisagra y crecen hacia +X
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

# ================================================================= lista y vistas
MODELOS = [Modelo("plataforma_media", plataforma_media, 4.0, (.35, 1.4), None, 40), ModeloEst("mesa_media", mesa_media, 1.8, (.16, .6), None, 40, largo=5.0, zf=lambda z: min(1.0, max(0.0, (z - .5) / 2.9))), Modelo("mesa_media__mordaza", mordaza, .3, (.03, .12), None, 32, lod=1), Modelo("torre_base", torre_base, 2.0, (.22, .8), None, 32), Modelo("torre_tramo", torre_tramo, 2.0, (.22, .8), None, 32), Modelo("torre_cima", torre_cima, 2.0, (.22, .8), None, 32), Modelo("torre_grua", torre_grua, 1.0, (.2, .7), None, 24),
           Modelo("torre_brazo_umbilical", torre_brazo_umbilical, .9, (.12, .45), None, 32), Modelo("torre_brazo_tripulacion", torre_brazo_tripulacion, 1.0, (.14, .5), None, 32), Modelo("pararrayos", pararrayos, 2.0, (.5, 1.8), 0.0, 24), Modelo("torre_luces", torre_luces, 1.2, (.25, .9), 0.0, 24), Modelo("diluvio", diluvio, .8, (.1, .4), 0.0, 32), Modelo("explanada", explanada, 1.0, (.5, 2.0), None, 16)]
if __name__ == "__main__": principal("plataformas", MODELOS)

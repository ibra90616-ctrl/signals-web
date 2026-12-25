#!/usr/bin/env python3
"""Estructura, separacion y control (paquete 'estructura').

Todas las piezas de largo variable llevan la capa 'zona'. Las de pila van de z=0 a z=L; las laterales estan centradas en z=0 (zona 0 = borde de
abajo, 1 = borde de arriba), y las que crecen hacia afuera (puntal, linea, rejilla) usan zona = x/L.
Uso:  piezas_estructura.py            exporta el paquete
      piezas_estructura.py ver id1 …  [az= el= cols= celda= giros= sal=] hoja de revision (con las partes moviles puestas)
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_motores import *
import piezas_motores as pm

IDS = ["interetapa", "interetapa_celosia", "adaptador", "faldon", "placa_motores", "seccion_reforzada", "viga_celosia", "nodo_multiple", "pilon_radial", "puntal", "linea_alimentacion", "bandeja_cables", "adaptador_carga", "contrapeso",
       "separador_piro", "separador_neumatico", "banda_marman", "anillo_caliente", "separador_radial", "separador_radial_neumatico",
       "rueda_reaccion_s", "rueda_reaccion_m", "giroscopio_cmg", "rcs_frio", "rcs_cuadruple", "rcs_hidracina", "rcs_metano", "rejilla_aluminio", "rejilla_titanio", "aleta_grande", "aleta_movil", "canard", "flap_delantero", "flap_trasero", "timon_gases"]

# ================================================================ herramientas
def lista(o):
    """Aplana listas anidadas de objetos."""
    r = []
    for q in (o if isinstance(o, (list, tuple)) else [o]): r += lista(q) if isinstance(q, (list, tuple)) else [q]
    return r
def Zc(o, t):
    """Zona constante (no se deforma al estirar)."""
    o = lista(o)
    for q in o: ignis_bl._attr(q.data, "zona", min(1.0, max(0.0, t)))
    return o
def Zf(o, f):
    o = lista(o)
    for q in o: ignis_bl._attr(q.data, "zona", [min(1.0, max(0.0, f(*v.co))) for v in q.data.vertices])
    return o
def Zl(o, z0, z1): return Zf(o, lambda x, y, z: (z - z0) / (z1 - z0))

def pared(R, z0, z1, m, lados=64, R1=None, n=1, dentro=False):
    """Pared entre marcos con zona lineal 0→1 (cilindro, o cono si R1)."""
    R1 = R1 or R; p = [(mezcla(R, R1, i / n), mezcla(z0, z1, i / n), i / n) for i in range(n + 1)]; p = p[::-1] if dentro else p
    return torno("w", [(r, z) for r, z, _ in p], m, lados, zonas=[t for *_, t in p])

def anillo_sec(r0, r1, z0, z1, m, lados=64, t=0.0, suave=30, b=0.0):
    """Anillo macizo de seccion rectangular (r0 interior, r1 exterior), con zona constante."""
    P = [(r0, z0), (r1, z0), (r1, z1), (r0, z1), (r0, z0)] if b <= 0 else [(r0, z0), (r1 - b, z0), (r1, z0 + b), (r1, z1 - b), (r1 - b, z1), (r0, z1), (r0, z0)]
    return Zc(torno("an", P, m, lados, suave=suave), t)[0]

def marco_junta(R, L, arriba, h=.05, prof=.09, e=.012, m="aluminio", mi=None, lados=64, n=48, rp=.011, raros=(), faltan=()):
    """Anillo de union de una etapa: cara exterior exacta en R, ala interior abulonada. arriba: en z=L (zona 1), si no en z=0."""
    mi = mi or m
    if not arriba: o = torno("mj", [(R - prof, 0), (R, 0), (R, h), (R - e, h), (R - e, e), (R - prof, e), (R - prof, 0)], [mi, m, mi, mi, mi, mi], lados, suave=25); b = tornillos((0, 0, e), Z, R - prof * .55, n, rp, raros=raros, faltan=faltan)
    else: o = torno("mj", [(R - e, L - h), (R, L - h), (R, L), (R - prof, L), (R - prof, L - e), (R - e, L - e), (R - e, L - h)], [mi, m, mi, mi, mi, mi], lados, suave=25); b = tornillos((0, 0, L - e), -Z, R - prof * .55, n, rp, raros=raros, faltan=faltan)
    return Zc([o, b], 1 if arriba else 0)

def marco_t(R, z, prof, ala, m, e=.013, lados=48):
    """Marco interior en T: alma desde la pared (R) hacia adentro y ala vertical en la punta."""
    a, b = R - prof, R - prof + e; h, w = e / 2, ala / 2; return [torno("mt", [(R, z - h), (b, z - h), (b, z - w), (a, z - w), (a, z + w), (b, z + w), (b, z + h), (R, z + h)][::-1], m, lados, suave=25)]

def remaches(PN, r, m="aluminio", h=None, faltan=(), raros=(), otro="laton", lados=6):
    """Remaches de cabeza redonda: abanicos de 6 triangulos. PN = [(punto, normal)]."""
    h = h or r * .5; vs, fs, ms = [], [], []
    for i, (p, n) in enumerate(PN):
        if i in faltan: continue
        q = Vector(n).to_track_quat("Z", "Y").to_matrix(); b = len(vs); vs += [Vector(p) + q @ Vector((r * math.cos(TAU * k / lados), r * math.sin(TAU * k / lados), 0)) for k in range(lados)] + [Vector(p) + q @ Vector((0, 0, h))]
        fs += [(b + k, b + (k + 1) % lados, b + lados) for k in range(lados)]; ms += [otro if i in raros else m] * lados
    return obj("rm", vs, fs, ms, suave=80)
def corona(R, z, n, fase=0.0, a0=0, a1=360, R1=None, z1=None):
    """n puntos con normal radial en un circulo (o arco) de la pared."""
    p = (a1 - a0) / (n if a1 - a0 >= 360 else max(1, n - 1)); return [(pol(R, a0 + fase + p * i, z), pol(1, a0 + fase + p * i)) for i in range(n)]

def chapa(R, ang, z, w, h, e, m, esq=0.0, R1=None, z1=None, paso=5, giro=0.0):
    """Chapa curva apoyada en la pared de radio R (cono: R1 en z1); w = ancho de arco, h = alto, e = espesor, esq = radio de las esquinas."""
    f = lambda q: R + ((R1 - R) * (q - z) / (z1 - z) if R1 is not None else 0); esq = min(esq, w * .49, h * .49); U = []
    if esq > 0: U += [(-w / 2 + esq * (1 - math.cos(gr(t))), h / 2 - esq * (1 - math.sin(gr(t)))) for t in (0, 30, 60, 90)]
    else: U += [(-w / 2, h / 2)]
    k = max(1, math.ceil((w - 2 * esq) / R / gr(paso))); U += [(-w / 2 + esq + (w - 2 * esq) * i / k, h / 2) for i in range(1, k)]
    U = sorted(set([(round(u, 6), round(v, 6)) for u, v in U] + [(round(-u, 6), round(v, 6)) for u, v in U])); vs, fs = [], []; c, s = math.cos(giro), math.sin(giro)
    def P(u, v, d): x, y = u * c - v * s, u * s + v * c; a = gr(ang) + x / R; r = f(z + y) + d; return (r * math.cos(a), r * math.sin(a), z + y)
    n = len(U)
    for d in (e, -max(.002, e * .3)):
        for sg in (-1, 1): vs += [P(u, sg * v, d) for u, v in U]
    for i in range(n - 1): fs += [(i, i + 1, n + i + 1, n + i), (2 * n + i, 2 * n + i + 1, i + 1, i), (n + i, n + i + 1, 3 * n + i + 1, 3 * n + i)]
    fs += [(2 * n, 0, n, 3 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]; return obj("ch", vs, fs, m, suave=25)

def borde(R, ang, z, w, h, d, paso, e=0.0, R1=None, z1=None):
    """Puntos de remache siguiendo el borde (a distancia d hacia adentro) de una chapa curva."""
    f = lambda q: R + ((R1 - R) * (q - z) / (z1 - z) if R1 is not None else 0); a, b = w / 2 - d, h / 2 - d; nu, nv = max(1, round(2 * a / paso)), max(1, round(2 * b / paso)); Q = [(-a + 2 * a * i / nu, s * b) for s in (-1, 1) for i in range(nu + 1)] + [(s * a, -b + 2 * b * i / nv) for s in (-1, 1) for i in range(1, nv)]
    return [(pol(f(z + v) + e, ang + math.degrees(u / R), z + v), pol(1, ang + math.degrees(u / R))) for u, v in Q]

def registro(R, ang, z, w, h, m="librea", e=.004, r=.006, paso=.09, esq=.05, t=0.0, mr="acero_oscuro", R1=None, z1=None, faltan=(), raros=(), manija=True, bisagra=False):
    """Tapa de registro atornillada, con marco de refuerzo, manija hundida o bisagras. Zona constante t."""
    k = dict(R1=R1, z1=z1); O = [chapa(R, ang, z, w + .09, h + .09, e * .6, m, esq * 1.3, **k), chapa(R, ang, z, w, h, e * 1.7, m, esq, **k), remaches(borde(R, ang, z, w, h, .022, paso, e * 1.7, **k), r, mr, faltan=faltan, raros=raros)]; p = lambda u, v, d=0: pol(R + ((R1 - R) * v / (z1 - z) if R1 is not None else 0) + e * 1.7 + d, ang + math.degrees(u / R), z + v)
    if manija: O += [bloque(p(w * .3, 0), (.006, .05, .11), "acero_oscuro", pol(1, ang), b=.002), barra("ma", p(w * .3, -.045, .012), p(w * .3, .045, .012), .006, "acero", 6)]
    if bisagra: O += [cil(p(-w / 2, v - h * .07, .004), Z, .011, h * .14, "acero", 8) for v in (-h * .3, h * .3)] + [chapa(R, ang - math.degrees(w / 2 / R), z + v, .1, h * .12, e * 2.2, "acero", .01) for v in (-h * .3, h * .3)]
    return Zc(O, t)

def parche(R, ang, z, w, h, m="aluminio", e=.0025, r=.0055, paso=.06, t=0.0, giro=0.0, R1=None, z1=None, faltan=()):
    """Remiendo remachado de otro tono."""
    return Zc([chapa(R, ang, z, w, h, e, m, .012, R1, z1, giro=giro), remaches(borde(R, ang, z, w, h, .02, paso, e, R1, z1), r, "aluminio", faltan=faltan)], t)

def largueros(R, z0, z1, n, w, h, m, R1=None, fase=0.0, omitir=(), punta=.09, sec=None):
    """Larguerillos exteriores en omega que van de marco a marco (zona 0→1), con puntas en bisel. omitir: tramos de rumbo [(a0, a1)] libres."""
    R1 = R1 or R; vs, fs, zs = [], [], []; sec = sec or [(-w / 2, 0), (-w * .3, h), (w * .3, h), (w / 2, 0)]; q = len(sec); f = lambda z: mezcla(R, R1, (z - z0) / (z1 - z0)); Zs = [(z0, 0), (z0 + punta, 1), (z1 - punta, 1), (z1, 0)]
    for i in range(n):
        a = fase + 360 * i / n
        if any((a - a0) % 360 <= (a1 - a0) % 360 for a0, a1 in omitir): continue
        b = len(vs)
        for z, g in Zs:
            for u, d in sec: vs.append(pol(f(z) + d * g - .001, a + math.degrees(u / f(z)), z)); zs.append(0 if z < (z0 + z1) / 2 else 1)
        for j in range(3):
            for k in range(q - 1): fs.append((b + j * q + k, b + j * q + k + 1, b + (j + 1) * q + k + 1, b + (j + 1) * q + k))
    return obj("la", vs, fs, m, zona=zs, suave=25)

def abollar(o, ang, z, R, radio, prof):
    """Hunde levemente la pared alrededor de (ang, z)."""
    c = pol(R, ang, z)
    for v in o.data.vertices:
        d = (v.co - c).length / radio
        if d < 1: k = prof * (1 - d * d) ** 2; r = math.hypot(v.co.x, v.co.y); v.co.x *= (r - k) / r; v.co.y *= (r - k) / r
    o.data.update(); return o

def cc(n, R, ang, z, alto, t=0.0, giro=0.0, ancho=None, R2=None, z2=None, sep=None): return Zc(calco_cil(n, R, gr(ang), z, alto, giro, ancho, R2, z2, sep), t)
def cp(n, p, normal, alto, t=0.0, giro=0.0, ancho=None, sep=None): return Zc(calco(n, p, normal, alto, giro, ancho, sep), t)

def extremos(L): return [("arriba", (0, 0, L)), ("abajo", (0, 0, 0))]
EJE_X = ("puntal", "linea_alimentacion")
def _zonas_eng(id, e, z0=0.0, largo=None):
    """extra de una malla: zona exacta de cada enganche y como se estira. centrada=1: el origen esta a media altura, el estirado se reparte
    (z' = z·s + (zona - 1/2)·dz); eje='x': se estira a lo largo de X (x' = x·s + zona·dz)."""
    D, L = medidas(id); lado = pieza_cat(id).get("rad"); x = id in EJE_X; f = (lambda p: p[0] / L) if x else ((lambda p: p[2] / L + .5) if lado else (lambda p: p[2] / L)); d = dict(zonas={q[0]: round(min(1.0, max(0.0, 0.0 if largo == 0 else f(q[1]))), 4) for q in e}) if e else {}
    if x: d["eje"] = "x"
    elif lado and largo != 0: d["centrada"] = 1
    return d
def pieza(id, O, enganches=None, ao=None, **k):
    D, L = medidas(id); e = extremos(L) if enganches is None else enganches; la = k.pop("largo", L); return Pieza(id, lista(O), e, ao=ao or .16 * D, largo=la, extra=_zonas_eng(id, e, largo=la), **k)
def sub(id, n, O, ao, largo=0.0, e=(), **x):
    """Malla movil id__n con su eje en el origen."""
    return Pieza(f"{id}__{n}", lista(O), list(e), ao=ao, largo=largo, extra=x)

def canaleta(R, ang, z0, z1, w, h, m="librea", bandas=5, t0=0.0, t1=1.0, R1=None):
    """Conducto de cables carenado que recorre la pared, con zunchos (zona proporcional) y puntas aerodinamicas."""
    f = lambda z: mezcla(R, R1 or R, (z - z0) / (z1 - z0)); sec = [(-.5, 0), (-.47, .45), (-.36, .82), (-.15, 1), (.15, 1), (.36, .82), (.47, .45), (.5, 0)]; q = len(sec); vs, fs, zs = [], [], []; lz = h * 2.2
    Zs = [(z0, .02, .35, t0), (z0 + lz * .4, .62, .75, t0), (z0 + lz, 1, 1, t0), (z1 - lz, 1, 1, t1), (z1 - lz * .4, .62, .75, t1), (z1, .02, .35, t1)]
    for z, kh, kw, t in Zs:
        for u, d in sec: vs.append(pol(f(z) - .002 + d * h * kh, ang + math.degrees(u * w * kw / f(z)), z)); zs.append(t)
    for j in range(len(Zs) - 1):
        for k in range(q - 1): fs.append((j * q + k, j * q + k + 1, (j + 1) * q + k + 1, (j + 1) * q + k))
    O = [obj("cn", vs, fs, m, zona=zs, suave=45)]
    for i in range(bandas):
        s = (i + .5) / bandas; z = mezcla(z0 + lz, z1 - lz, s); t = mezcla(t0, t1, s); b = len(sec); V, F = [], []
        for dz in (-.022, .022):
            for u, d in sec: V.append(pol(f(z) - .002 + d * (h + .003) + .0015, ang + math.degrees(u * (w + .008) / f(z)), z + dz))
        F = [(k, k + 1, b + k + 1, b + k) for k in range(b - 1)]; O += Zc([obj("zu", V, F, "aluminio", suave=45)] + [remaches([(pol(f(z) + .004, ang + s_ * math.degrees((w * .5 + .022) / f(z)), z), pol(1, ang + s_ * math.degrees((w * .5 + .022) / f(z)))) for s_ in (-1, 1)], .009, "acero")] + [chapa(f(z), ang + s_ * math.degrees((w * .5 + .02) / f(z)), z, .05, .05, .004, "aluminio", .01) for s_ in (-1, 1)], t)
    return O

# ================================================================ estructura
def interetapa():
    id = "interetapa"; D, L = medidas(id); R = D / 2; a, b = .06, L - .06; tz = lambda z: (z - a) / (b - a); O = marco_junta(R, L, 0, .06, .11, raros=(7, 30)) + marco_junta(R, L, 1, .06, .11, raros=(12,), faltan=(33,))
    p = pared(R - .002, a, b, "librea", 64, n=14); abollar(abollar(p, 152, 3.2, R, .55, .014), 268, 1.1, R, .42, .010); O += [p, pared(R - .035, a, b, "carbono_mate", 48, dentro=True), torno("i0", [(R - .012, a), (R - .035, a)][::-1], "aluminio", 48), Zc(torno("i1", [(R - .012, b), (R - .035, b)], "aluminio", 48), 1)]
    # larguerillos exteriores, faltan donde hay puertas, canaleta y antenas
    O.append(largueros(R, .16, L - .16, 36, .075, .020, "librea", fase=5, omitir=((-66, -24), (112, 128), (196, 212))))
    for z in (1.27, 2.5, 3.73): O += Zc([torno("fr", [(R - .002, z - .05), (R + .003, z - .046), (R + .003, z + .046), (R - .002, z + .05)], "librea", 64, suave=60), remaches(corona(R + .003, z, 72), .010, "aluminio", faltan=(17,), raros=(40, 41))] + marco_t(R - .034, z, .096, .1, "aluminio"), tz(z))
    for z in (.1, L - .1): O += Zc([remaches(corona(R - .002, z, 72), .009, "aluminio", faltan=(50,))], 0 if z < 1 else 1)
    # puertas de acceso, remiendo, toma umbilical, puntos de izaje
    O += registro(R - .002, -45, 1.88, .78, .92, "librea", t=tz(1.88), paso=.115, faltan=(6,), raros=(11, 12), bisagra=True) + registro(R - .002, -45, 3.1, .5, .42, "pintura_vieja", t=tz(3.1), paso=.1, raros=(3,), manija=False) + registro(R - .002, 204, 3.1, .5, .6, "librea", t=tz(3.1), paso=.11)
    O += parche(R - .002, 204, 1.75, .42, .34, "aluminio", t=tz(1.75), faltan=(4,)) + parche(R - .002, 152.5, 4.2, .2, .28, "imprimacion", t=tz(4.2), giro=.06)
    O += canaleta(R, 120, .1, L - .1, .2, .085, "librea", 6)
    for k in (25, 115 + 30, 205 + 60, 330): O += Zc([chapa(R - .002, k, L - .32, .2, .26, .012, "aluminio", .03), remaches(borde(R - .002, k, L - .32, .2, .26, .03, .09, .012), .009, "acero_oscuro"), cil(pol(R + .008, k, L - .32), pol(1, k), .045, .03, "acero", 18, .004), cil(pol(R + .03, k, L - .32), pol(1, k), .022, .012, "acero_oscuro", 12)], 1)
    # interior: empujadores, mazo y caja de separacion
    for k in (40, 130, 220, 310): O += Zc([cil(pol(R - .16, k, L - .72), Z, .05, .5, "aluminio", 16, .006), cil(pol(R - .16, k, L - .22), Z, .024, .2, "inox_pulido", 12), bloque(pol(R - .1, k, L - .5), (.09, .12, .3), "aluminio", pol(1, k), b=.006)], 1)
    O += Zl(mazo([pol(R - .15, 80, .1), pol(R - .15, 80, 1.6), pol(R - .15, 81, 3.2), pol(R - .15, 80, L - .1)], .014, 4, ("plastico_negro", "goma"), atar=8), a, b) + Zc(caja_e(pol(R - .11, 92, L - .6), (.4, .5, .14), "pintura_gris_osc", (0, 0, 1), -pol(1, 92), 4), 1)
    O += cc("acceso", R + .005, -45, 2.12, .1, tz(1.88), sep=.004) + cc("izar", R + .0, 25, L - .56, .06, 1) + cc("serie_0", R, -45, 4.25, .17, tz(4.25), sep=.002) + cc("no_pisar", R + .005, 204, 3.42, .11, tz(3.1), sep=.003) + cc("negro_chorreado_0", R, -45, 1.05, .5, tz(1.88), sep=.003) + cc("rasponazo_1", R, 288, 1.7, .26, tz(1.7), sep=.022, giro=.2) + cc("saltado_1", R, 340, 3.2, .5, tz(3.2), sep=.022)
    return [pieza(id, O, ao=.4)]

def interetapa_celosia():
    id = "interetapa_celosia"; D, L = medidas(id); R = D / 2; n = 12; r = .042; O = []; za, zb = .11, L - .11
    # aros de union tipo I con la cara pintable, y nudos con cartelas
    for s, z0 in ((0, 0), (1, L - .11)):
        t0, t1 = z0, z0 + .11; O += Zc([torno("ar", [(R - .12, t0), (R, t0), (R, t1), (R - .12, t1), (R - .12, t1 - .014), (R - .02, t1 - .014), (R - .02, t0 + .014), (R - .12, t0 + .014), (R - .12, t0)], ["acero_estructura", "librea", "acero_estructura"] + ["acero_estructura"] * 5, 64, suave=25), tornillos((0, 0, t0 + .014) if s == 0 else (0, 0, t1 - .014), Z if s == 0 else -Z, R - .075, 48, .012, raros=(9, 10)), remaches(corona(R, (t0 + t1) / 2, 48), .01, "acero_oscuro", faltan=(7,), raros=(30,))], s)
    rm = R - .062
    for i in range(n):
        for s in (-1, 1):  # tubos en X
            a0, a1 = 360 / n * i, 360 / n * (i + s * .5); p, q = pol(rm, a0, za - .01), pol(rm, a1, zb + .01); m = "acero_estructura" if (i, s) != (4, 1) else "oxidado"
            t = tubo("tx", [p, p.lerp(q, .5), q], r, m, 12, tapas=False); O += Zl(t, za, zb)
            for k, w in ((.09, 0), (.91, 1)): O += Zc(tp(p.lerp(q, k) - (q - p).normalized() * .05, q - p, [(r, 0), (r * 1.14, .006), (r * 1.14, .1), (r, .106)], "acero", 12), w)
        for a, z, w, up in ((360 / n * i, za, 0, 1), (360 / n * (i + .5), zb, 1, -1)):  # cartelas
            c = [(-.17, 0), (.17, 0), (.13, .16), (-.13, .16)]; g = placa("cg", [(x, y * up) for x, y in c], .012, "acero_estructura", "XZ"); arreglar_normales(g); M = marco(pol(rm + r * .95, a, z), pol(1, a + 90), Z); O += Zc([poner(g, M), fila_tornillos([M @ Vector((x, 0, y * up)) + pol(.007, a) for x in (-.09, 0, .09) for y in (.045, .115)], pol(1, a), .011, raros=(i % 5,))], w)
    # pantalla termica rociada del escalon de abajo, cables y botellas de freno
    O += Zc([torno("pt", [(R - .13, .02), (R * .62, .1), (0, .16)], "inox_usado", 48), torno("pt2", [(R * .60, .1045), (R * .36, .137)], "hollin", 40), remaches([(pol(R * .75, k * 15, .072), Z) for k in range(24)], .012, "acero_oscuro")], 0)
    for k in (75, 255): O += Zc([cil(pol(rm - .13, k - 14, .3), pol(1, k + 90 - 14), .07, .6, "pintura_roja" if k < 100 else "inox_usado", 18, .02), tp(pol(rm - .13, k - 14, .3) - pol(.0, 0), -pol(1, k + 76), [(.02, 0), (.02, .05), (.045, .12)], "inox_usado", 14)] + [bloque(pol(rm - .07, k - 14 + g, .22), (.14, .04, .26), "acero_estructura", pol(1, k - 14 + g)) for g in (5, 17)], 0)
    O += Zl(mazo([pol(rm - .05, 45, .1), pol(rm - .06, 47, .6), pol(rm - .06, 44, 1.1), pol(rm - .05, 45, L - .1)], .012, 4, ("plastico_negro", "goma"), atar=5), za, zb) + Zl(manguera([pol(rm - .04, 166, .1), pol(rm - .1, 170, .5), pol(rm - .1, 174, 1.0), pol(rm - .04, 165, L - .1)], .02, "cinta_plata"), za, zb)
    O += cc("izar", R, 15, L - .055, .05, 1) + cc("rayas", R, 195, .055, .07, 0) + cc("serie_7", R, 300, L - .055, .065, 1) + Zc(tarjeta(pol(rm + .05, 60, .55), .06, "plastico_amarillo", pol(1, 60)), .3)
    return [pieza(id, O, ao=.35)]

def adaptador():
    id = "adaptador"; D, L = medidas(id); R, R1 = D / 2, pieza_cat(id)["x"]["d2"] / 2; h = .06; a, b = h, L - h; f = lambda z: mezcla(R, R1, (z - a) / (b - a)); tz = lambda z: (z - a) / (b - a); k2 = lambda z: dict(R1=f(z + .3), z1=z + .3)
    j = marco_junta(R1, L, 1, h, .1, raros=(3,), n=40, faltan=(20,)); O = marco_junta(R, L, 0, h, .12, raros=(7, 30), n=56) + j
    p = pared(R - .002, a, b, "librea", 72, R1 - .002, 8); abollar(p, 40, 1.2, f(1.2), .5, .016); O += [p, pared(R - .03, a, b, "imprimacion", 56, R1 - .03, dentro=True), torno("i0", [(R - .03, a), (R - .012, a)], "aluminio", 56), Zc(torno("i1", [(R1 - .012, b), (R1 - .03, b)], "aluminio", 56), 1)]
    O.append(largueros(R, .13, L - .13, 40, .08, .024, "librea", R1, fase=4.5, omitir=((-64, -26), (150, 172)), punta=.07))
    for z in (.12, 1.0, L - .12): O += Zc([remaches(corona(f(z) - .001, z, 80, 2.2), .009, "aluminio", faltan=(33, 34), raros=(60,))] + ([] if z != 1.0 else [torno("fr", [(f(z - .06) - .002, z - .06), (f(z - .055) + .003, z - .055), (f(z + .055) + .003, z + .055), (f(z + .06) - .002, z + .06)], "librea", 72, suave=60)] + marco_t(f(z) - .02, z, .12, .1, "aluminio")), tz(z))
    O += registro(f(.72) - .002, -45, .72, .8, .62, "librea", t=tz(.72), paso=.11, faltan=(3,), raros=(9,), bisagra=True, **k2(.72)) + registro(f(1.42) - .002, -45, 1.42, .4, .36, "pintura_vieja", t=tz(1.42), paso=.09, manija=False, **k2(1.42)) + registro(f(1.4) - .002, 161, 1.4, .42, .46, "librea", t=tz(1.4), paso=.1, raros=(1, 2), **k2(1.4))
    O += parche(f(.6) - .002, 161, .6, .5, .32, "aluminio", t=tz(.6), faltan=(7,), **k2(.6)) + parche(f(1.55) - .001, 250.5, 1.55, .22, .3, "imprimacion", t=tz(1.55), **k2(1.55))
    for k in (75, 195, 315): O += Zc([chapa(f(1.75) - .002, k, 1.75, .22, .2, .014, "aluminio", .03, f(1.8), 1.8), remaches(borde(f(1.75) - .002, k, 1.75, .22, .2, .03, .08, .014, f(1.8), 1.8), .009, "acero_oscuro")] + orejas(pol(f(1.75) + .01, k, 1.75), pol(1, k + 90), pol(1, k), .1, .07, .016, .05, "acero"), 1)
    O += cc("acceso", f(.9) + .005, -45, .92, .09, tz(.72), R2=f(1.2) + .005, z2=1.2, sep=.004) + cc("izar", f(1.56), 75, 1.56, .055, 1, R2=f(1.9), z2=1.9, sep=.026) + cc("serie_1", f(.3), -45, .3, .1, tz(.3), R2=f(.7), z2=.7, sep=.003) + cc("oxido_chorreado_0", f(.45), 161, .38, .4, tz(.6), R2=f(.8), z2=.8, sep=.004) + cc("rasponazo_2", f(.5), 285, .5, .22, tz(.5), R2=f(.9), z2=.9, sep=.026, giro=-.3) + cc("no_pisar", f(1.4) + .005, 161, 1.48, .1, tz(1.4), R2=f(1.8) + .005, z2=1.8, sep=.004)
    return [pieza(id, O, ao=.4)]

def faldon():
    id = "faldon"; D, L = medidas(id); R = D / 2; a, b = .2, L - .06; tz = lambda z: (z - a) / (b - a)
    O = marco_junta(R, L, 1, .06, .11, raros=(12, 13))
    # borde inferior: anillo de escudo termico con cortina y zapatas de sujecion
    O += Zc([torno("bi", [(R - .26, .035), (R - .05, .0), (R - .012, .0), (R, .012), (R, .2), (R - .03, .2)], ["ablativo_quemado", "acero_oscuro", "acero_oscuro", "losetas", "aluminio"], 72, suave=25), torno("bj", [(R - .03, .2), (R - .03, .12), (R - .26, .055), (R - .26, .035)], "inox_usado", 64, suave=25), tornillos((0, 0, .017), -Z + Vector((0, 0, 0)), R - .15, 40, .012, "acero_oscuro", .008), remaches(corona(R, .17, 72), .009, "acero_oscuro", raros=(5,))], 0)
    p = pared(R - .002, a, b, "librea", 64, n=8); abollar(p, 75, .9, R, .4, .012); O += [p, pared(R - .032, a, b, "imprimacion", 48, dentro=True), Zc(torno("i1", [(R - .012, b), (R - .032, b)], "aluminio", 48), 1)[0]]
    for z in (.62, 1.1, 1.62): O += Zc(marco_t(R - .031, z, .129, .11, "imprimacion"), tz(z)) + Zc(remaches(corona(R - .002, z, 72), .008, "aluminio", faltan=(20,), raros=(41,)), tz(z))
    O += [Zl(nervios(24, [(R - .1, a - .02), (R - .03, a - .02), (R - .03, b), (R - .1, b)], .010, "imprimacion", 7.5), a, b)[0]]
    # cuatro zapatas de anclaje a la plataforma con sus carenados
    for k in (45, 135, 225, 315):
        O += Zc([poner(caja("za", (.12, .36, .44), "librea", (0, 0, 0), .03, 2), marco(pol(R + .04, k, .32), pol(1, k), Z)), bloque(pol(R + .06, k, .085), (.18, .28, .1), "acero", pol(1, k), b=.012), cil(pol(R + .06, k, .035), -Z, .06, .03, "acero_oscuro", 16)] + orejas(pol(R + .1, k, .3), pol(1, k + 90), pol(1, k), .12, .07, .025, .1, "acero") + [fila_tornillos([pol(R + .1, k, .32 + z) + pol(y, k + 90) for y in (-.14, .14) for z in (-.15, 0, .15)], pol(1, k), .013, raros=(k % 4,))], 0) + cc("izar", R + .1, k, .47, .035, 0, sep=.002)
    # puertas de motor, tomas de aire, remiendos
    O += registro(R - .002, 0, 1.1, .95, .95, "librea", t=tz(1.1), paso=.12, faltan=(8,), raros=(2, 3), bisagra=True) + registro(R - .002, 90, 1.25, .5, .5, "librea", t=tz(1.25), paso=.1, manija=False) + registro(R - .002, 182, 1.1, .95, .95, "pintura_vieja", t=tz(1.1), paso=.12, raros=(20,), bisagra=True) + registro(R - .002, 262, 1.35, .42, .36, "librea", t=tz(1.35), paso=.09)
    O += parche(R - .002, 300, .75, .36, .28, "aluminio", t=tz(.75)) + parche(R - .002, 113, .62, .24, .3, "imprimacion", t=tz(.62), giro=.05)
    for k in (28, 155, 208, 335): O += Zc([chapa(R - .002, k, 1.75, .3, .16, .01, "aluminio", .02)] + [poner(caja("re", (.02, .24, .012), "acero_oscuro"), marco(pol(R + .012, k, 1.70 + .033 * i), pol(1, k, .5), Z)) for i in range(4)], tz(1.75))
    O += canaleta(R, 65, .25, L - .08, .18, .075, "librea", 3)
    O += cc("acceso", R + .005, 0, 1.38, .09, tz(1.1), sep=.004) + cc("hollin_1", R + .001, 20, .42, .5, .1, sep=.003) + cc("hollin_0", R + .001, 160, .4, .46, .1, sep=.003) + cc("hollin_1", R + .001, 250, .4, .44, .1, sep=.003) + cc("cuidado_caliente", R + .001, 285, .3, .07, 0, sep=.002) + cc("serie_9", R + .001, 335, 1.4, .13, tz(1.4), sep=.002) + cc("quemadura_1", R + .001, 330, .36, .3, 0, sep=.004) + cc("rasponazo_0", R + .001, 235, 1.5, .2, tz(1.5), sep=.003)
    return [pieza(id, O, ao=.4)]

def piel(S, m, tapas=(False, True), suave=35, z=None, cerrado=True):
    """Piel entre contornos paralelos (lista de listas de puntos, misma cantidad en cada uno). m puede ser lista por tramo."""
    n = len(S[0]); vs = [p for s in S for p in s]; fs, ms = [], []; k1 = n if cerrado else n - 1
    for i in range(len(S) - 1):
        for k in range(k1): k2 = (k + 1) % n; fs.append((i * n + k, i * n + k2, (i + 1) * n + k2, (i + 1) * n + k)); ms.append(m[i] if isinstance(m, list) else m)
    for t, i in zip(tapas, (0, len(S) - 1)):
        if t: f = tuple(range(i * n, i * n + n)); fs.append(f[::-1] if i == 0 else f); ms.append((m[0] if i == 0 else m[-1]) if isinstance(m, list) else m)
    o = obj("pi", vs, fs, ms, suave=suave); arreglar_normales(o); caja_uv(o); sombreado(o, suave)
    if z: Zf(o, z)
    return o

def placa_motores():
    id = "placa_motores"; D, L = medidas(id); R = D / 2; a, b = .16, L - .06; tz = lambda z: (z - a) / (b - a); O = marco_junta(R, L, 1, .06, .11, n=48, raros=(9, 31), faltan=(22,))
    # faldon exterior corto
    p = pared(R - .002, a, b, "librea", 64, n=3); O += [p, pared(R - .03, a, b, "imprimacion", 48, dentro=True), Zc(torno("i1", [(R - .012, b), (R - .03, b)], "aluminio", 48), 1), Zc(torno("bi", [(R - .06, .12), (R - .06, .012), (R - .048, 0), (R - .012, 0), (R, .012), (R, a), (R - .002, a)], ["inox_usado"] * 4 + ["librea"] * 2, 64, suave=25), 0)]
    for z, t in ((.1, 0), (.21, 0), (.52, tz(.52)), (L - .1, 1)): O += Zc(remaches(corona(R if z < a else R - .002, z, 64), .009, "aluminio", faltan=(30, 31) if z == .52 else (), raros=(55,)), t)
    # base: chapa, octogonos y radios en doble T, nucleo central
    O += Zc([torno("pb", [(0, .115), (R - .05, .115)][::1], "imprimacion", 64), torno("pa", [(R - .03, .15), (0, .15)], "isorejilla", 64)], 0); ro, ri = 1.3, .62
    def doble_t(p, q, h=.115, w=.13): p, q = Vector(p), Vector(q); u = (q - p).normalized(); m = (p + q) / 2; l = (q - p).length; return [bloque(m + Z * .007, (l, w, .014), "aluminio", u), bloque(m + Z * (h / 2 + .005), (l, .016, h - .01), "aluminio", u)]
    for k in range(8):
        p, q = pol(ro, 22.5 + 45 * k), pol(ro, 67.5 + 45 * k); u = (q - p).normalized(); m = (p + q) / 2; O += Zc([doble_t(pol(ri, 22.5 + 45 * k), pol(ri, 67.5 + 45 * k)), doble_t(p, m - u * .165), doble_t(m + u * .165, q)], 0)
    for k in range(8):
        g = 22.5 + 45 * k; O += Zc(doble_t(pol(.3, g), pol(R - .055, g), w=.11) + [fila_tornillos([pol(r, g, .0) + pol(s * .036, g + 90) for r in (.44, .78, 1.08, 1.5) for s in (-1, 1)], -Z, .012, h=.006, raros=(k,))], 0)
        # apoyo de motor en el medio de cada lado: anillo mecanizado con espina central
        q = pol(ro * math.cos(gr(22.5)), 45 * k); O += Zc([tp(q + Z * .06, -Z, [(.19, 0), (.19, .052), (.182, .06), (.115, .06), (.105, .05), (.105, .0)], ["pintura_gris_osc" if k != 3 else "aluminio", "inox_usado", "inox_usado", "inox_usado", "hollin"], 24), tp(q + Z * .06, -Z, [(.105, .01), (0, .01)], "hollin", 24), tornillos(q, -Z, .15, 8, .013, h=.008, raros=(k % 8,), faltan=(2,) if k == 5 else ())] + [bloque(q + pol(.24, 45 * k + s, .06), (.12, .014, .1), "aluminio", pol(1, 45 * k + s)) for s in (-90, 0, 90)], 0)
        # bocas de alimentacion: oxidante (grande) y combustible (chica), con su collar
        for s, r, m in ((-9, .088, "inox_usado"), (10, .062, "aluminio_oro")): q = pol(.9, 45 * k + s, .115); O += Zc([tp(q, -Z, [(r * 1.5, 0), (r * 1.5, .018), (r * 1.05, .018), (r, .012), (r, 0)], [m, m, m, "hollin"], 18), tp(q, -Z, [(r, .003), (0, .003)], "hollin", 18), tornillos(q - Z * .018, -Z, r * 1.27, 8 if s < 0 else 6, .009, raros=(k,))], 0)
        # corcho atornillado en los paños de afuera y manta en alguno
        c = [pol(ro + .11, g + 3.5)] + [pol(R - .075, g + 3 + 39 * i / 6) for i in range(7)] + [pol(ro + .11, g + 41.5)] + [pol(1.44, g + 32), pol(1.41, g + 27), pol(1.41, g + 18), pol(1.44, g + 13)]
        pl = placa("co", [(v.x, v.y) for v in c], .022, {2: "losetas_blancas", 5: "ablativo_quemado"}.get(k, "corcho"), "XY"); mover(pl, (0, 0, .1035)); O += Zc([pl, fila_tornillos([pol(R - .10, g + t, .0925) for t in (6, 15, 30, 39)] + [pol(1.45, g + t, .0925) for t in (8, 37)], -Z, .010, raros=(k % 5,))], 0)
    O += Zc([torno("nu", [(.3, .115), (.3, .012), (.288, 0), (.115, 0), (.105, .01), (.105, .1), (0, .1)], ["pintura_gris_osc", "inox_usado", "inox_usado", "inox_usado", "hollin", "hollin"], 40, suave=30), tornillos((0, 0, 0), -Z, .16, 8, .013, h=.008), tornillos((0, 0, 0), -Z, .25, 16, .012, h=.008, raros=(4,), faltan=(11,))], 0)
    O += Zc(mazo([pol(1.13 + .02 * math.sin(gr(k * 7)), k, .085) for k in range(28, 154, 14)], .014, 3, ("plastico_negro", "goma", "plastico_naranja"), n=3, atar=6) + linea([pol(1.05, 200 + k * 9, .09) for k in range(13)], .011, "inox_pulido"), 0)
    # arriba: almas radiales aligeradas, cubo y distribuidor de oxidante
    w = placa("al", [(.26, .15), (R - .035, .15), (R - .035, b - .03), (R - .12, b - .03), (.26, .46)], .014, "imprimacion", "XZ", agujeros=[[(x + r * math.cos(t), z + r * math.sin(t)) for t in [TAU * i / 14 for i in range(14)]] for x, z, r in ((.52, .33, .09), (.88, .37, .12), (1.3, .43, .15))]); O.append(Zf(anillo(w, 8, 0, gr(22.5)), lambda x, y, z: (z - .15) / (b - .15) if z < .5 else tz(z)))
    O += Zl([torno("cu", [(.27, .15), (.27, .5)], "aluminio", 40)], .15, b) + Zc([torno("ct", [(.27, .5), (.33, .5), (.33, .52), (.18, .52), (.18, .46)], "aluminio", 40), tornillos((0, 0, .52), Z, .3, 20, .011)], tz(.5))
    O += Zc([colector(.78, .46, .075, .11, 0, "cinta_plata", 40, 12)] + cano([(1.02, 0, .46), (1.3, 0, .46), (1.42, 0, .6), (1.42, 0, L - .02)], .1, "inox_usado", 16, bri="z")[:-1], tz(.46))
    for k in range(8): O += Zl([barra("bj", pol(.9, 45 * k - 9, .14), pol(.86, 45 * k - 9, .46), .07, "inox_usado", 14)], .15, b)
    O += cc("serie_4", R, 300, .56, .15, tz(.56), sep=.002) + cc("no_pisar", R, 200, .5, .13, tz(.5), sep=.002) + cc("max_carga", R, 95, .5, .13, tz(.5), sep=.002) + cc("hollin_1", R + .001, 40, .24, .36, 0, sep=.003) + cc("saltado_0", R, 150, .45, .35, tz(.45), sep=.003) + parche(R - .002, 250, .5, .4, .22, "aluminio", t=tz(.5), faltan=(3,)) + registro(R - .002, 0, .52, .5, .36, "pintura_vieja", t=tz(.52), paso=.09, raros=(4,))
    return [pieza(id, O, ao=.35)]

def seccion_reforzada():
    id = "seccion_reforzada"; D, L = medidas(id); R = D / 2; h = .028; Rb = R - h; a, b = .2, L - .2; tz = lambda z: (z - a) / (b - a); O = marco_junta(R, L, 0, .07, .12, raros=(5,), faltan=(17,)) + marco_junta(R, L, 1, .07, .12, raros=(40, 41))
    # extremos lisos con doble fila de remaches y cuerpo corrugado al estilo de los entretanques clasicos
    O += Zc(torno("e0", [(R, .07), (R, .14), (Rb, a)], "librea", 64, suave=30), 0) + Zc(torno("e1", [(Rb, b), (R, L - .14), (R, L - .07)], "librea", 64, suave=30), 1) + [pared(Rb, a, b, "librea", 64)]; hu = ((-64, -26), (118, 146), (222, 238))
    O.append(largueros(Rb, a - .03, b + .03, 80, .118, h, "librea", sec=[(-.059, 0), (-.034, h), (.034, h), (.059, 0)], punta=.05, omitir=hu))
    O += [pared(Rb - .008, .07, L - .07, "imprimacion", 48, dentro=True)]
    for z, t in ((.085, 0), (.125, 0), (L - .125, 1), (L - .085, 1)): O += Zc(remaches(corona(R, z, 72, 2.5 * (z in (.125, L - .125))), .009, "aluminio", faltan=(12, 60) if z == .125 else (), raros=(50,)), t)
    for z in (.7, 1.3): O += Zc([torno("fr", [(R - .004, z - .055), (R + .002, z - .05), (R + .002, z + .05), (R - .004, z + .055)], "librea", 64, suave=30), remaches(corona(R + .002, z, 80, 2.2), .011, "aluminio", faltan=(30,), raros=(66,))] + marco_t(Rb - .008, z, .162, .12, "imprimacion"), tz(z))
    O += [Zl(nervios(20, [(Rb - .07, .07), (Rb - .006, .07), (Rb - .006, L - .07), (Rb - .07, L - .07)], .010, "imprimacion", 9), .07, L - .07)[0]]
    # panel liso con puerta, panel de servicio, tapa ciega
    for (a0, a1), m in zip(hu, ("librea", "aluminio", "librea")):
        g, w = (a0 + a1) / 2, gr(a1 - a0) * R * .9
        for z, hh in ((.42, .4), (1.0, .46), (1.58, .4)): O += Zc([chapa(Rb, g, z, w, hh, h - .006, m if z == 1.0 or m == "librea" else "librea", .02), remaches(borde(Rb, g, z, w, hh, .025, .1, h - .006), .007, "aluminio", faltan=(4,))], tz(z))
    O += registro(R - .008, -45, 1.0, .74, .38, "librea", t=tz(1.0), paso=.095, faltan=(7,), raros=(15,), bisagra=True) + registro(R - .008, 132, .42, .36, .26, "pintura_vieja", t=tz(.42), paso=.07, raros=(2,), manija=False) + registro(R - .008, -45, 1.58, .4, .24, "aluminio", t=tz(1.58), paso=.08, manija=False)
    for i, (m, y) in enumerate((("aluminio_oro", -.14), ("laton", 0), ("inox_usado", .14))): q = pol(R - .006, 132 + math.degrees(y / R), 1.0); u = pol(1, 132); O += Zc([tp(q, u, [(.055, 0), (.055, .012), (.036, .012), (.036, .05), (.03, .056), (0, .056)], ["acero", "acero", m, m, m], 18), tornillos(q + u * .012, u, .046, 6, .005), tarjeta(q + u * .05, .03, "plastico_rojo", u)] if i != 1 else [tp(q, u, [(.055, 0), (.055, .012), (.03, .012), (.03, -.02)], ["acero", "acero", "hollin"], 18), tornillos(q + u * .012, u, .046, 6, .005, faltan=(3,))], tz(1.0))
    O += parche(R - .004, 230, 1.0, .26, .3, "imprimacion", t=tz(1.0), faltan=(5,))
    O += cc("acceso", R - .001, -45, 1.135, .065, tz(1.0), sep=.004) + cc("serie_6", R - .006, -45, .42, .19, tz(.42), sep=.003) + cc("no_pisar", R - .006, 132, 1.58, .15, tz(1.58), sep=.003) + cc("placa_general", R - .006, 230, 1.58, .13, tz(1.58), sep=.003) + cc("venteo", R - .006, 132, 1.13, .04, tz(1.0), sep=.003) + cc("oxido_chorreado_2", R - .006, -45, 1.44, .22, tz(1.58), sep=.004) + cc("izar", R, 20, L - .105, .04, 1, sep=.003)
    return [pieza(id, O, ao=.35)]

def viga_celosia():
    id = "viga_celosia"; D, L = medidas(id); R = D / 2; c = .3; n = 4; a, b = .06, L - .06; zn = lambda i: mezcla(a + .05, b - .05, i / n); C = [(c, c), (-c, c), (-c, -c), (c, -c)]; O = []; rc = .034
    for s, z0 in ((0, 0), (1, L - .05)): O += Zc([torno("br", [(R - .2, z0), (R, z0), (R, z0 + .05), (R - .2, z0 + .05), (R - .2, z0)], ["acero_estructura", "librea", "acero_estructura", "acero_estructura"], 48, suave=25), tornillos((0, 0, z0 + (.05 if s == 0 else 0)), Z if s == 0 else -Z, R - .045, 20, .011, raros=(3,), faltan=(9,) if s else ()), remaches(corona(R, z0 + .025, 24), .007, "acero_oscuro")], s)
    for j, (x, y) in enumerate(C):
        O += [Zl(cilindro("co", rc, a - .02, b + .02, "librea_mate", 14), a, b)]; mover(O[-1], (x, y, 0))
        for s, z, e in ((0, .05, Z), (1, L - .05, -Z)): O += Zc([tp((x, y, z), e, [(.08, 0), (.08, .012), (rc * 1.35, .012), (rc * 1.35, .1), (rc, .11)], "acero_estructura", 14)] + [bloque(Vector((x, y, z)) + e * .05 + Vector((dx, dy, 0)) * .055, (.05, .01, .08), "acero_estructura", (dx, dy, 0)) for dx, dy in ((-1 if x > 0 else 1, 0), (0, -1 if y > 0 else 1))] + [tornillos(Vector((x, y, z)) + e * .012, e, .062, 4, .009, fase=45)], s)
    for i in range(n + 1):
        z = zn(i); t = i / n
        for j in range(4):
            p, q = Vector((*C[j], z)), Vector((*C[(j + 1) % 4], z)); u = (q - p).normalized(); nr = Vector((u.y, -u.x, 0)); O += Zc(barra("h", p, q, .02, "acero_estructura" if (i, j) != (2, 1) else "acero_rojo", 8), t)
            for w, s in ((p, 1), (q, -1)):  # cartelas con tornillos en cada nudo
                k = [(0, -.085 if i else -.02), (.09, -.03), (.09, .03), (0, .085 if i < n else .02)]; g = placa("cg", [(v[0] * s, v[1]) for v in k], .008, "acero_estructura", "XZ"); arreglar_normales(g); M = marco(w + nr * .024 + u * s * .02, u, Z); O += Zc([poner(g, M), fila_tornillos([M @ Vector((s * .055, 0, v)) + nr * .004 for v in (-.018, .018)], nr, .007, raros=(j,) if i == 1 else ())], t)
        if i < n:
            for j in range(4):
                p, q = C[j], C[(j + 1) % 4]; u = Vector((q[0] - p[0], q[1] - p[1], 0)).normalized(); nr = Vector((u.y, -u.x, 0)) * .012
                for s, (r, w) in enumerate(((p, q), (q, p))): O.append(Zf(barra("d", Vector((*r, z)) + nr * (1 - 2 * s) + u * (.03 if s == 0 else -.03) * 1, Vector((*w, zn(i + 1))) + nr * (1 - 2 * s) - u * (.03 if s == 0 else -.03), .0135, "oxidado" if (i, j, s) == (2, 0, 0) else "acero_estructura", 7), lambda x, y, z_, i=i: (i + (z_ - zn(i)) / (zn(i + 1) - zn(i))) / n))
    # cables, caja de conexiones, cartel
    O += Zl(mazo([(c - .06, c + .012, a), (c - .07, c + .03, 1.1), (c - .06, c + .035, 2.2), (c - .07, c + .03, 3.1), (c - .06, c + .012, b)], .009, 5, ("plastico_negro", "goma", "plastico_azul"), n=6, atar=9), a, b)
    O += Zc(caja_e((c + .06, 0, zn(1)), (.26, .2, .09), "pintura_gris", (0, 0, 1), (1, 0, 0), 3), .25) + Zc([bloque((0, -c - .045, zn(3)), (.46, .012, .17), "pintura_vieja"), fila_tornillos([(x, -c - .051, zn(3) + z) for x in (-.21, .21) for z in (-.065, .065)], (0, -1, 0), .008, raros=(2,))], .75)
    O += cp("max_carga", (0, -c - .052, zn(3)), (0, -1, 0), .13, .75, sep=.002) + cp("alto_voltaje", (c + .107, 0, zn(1) - .02), (1, 0, 0), .09, .25, sep=.002) + cc("serie_2", R, -90, .025, .034, 0) + cc("rayas", R, 90, L - .025, .045, 1) + cc("oxido_0", R, 10, .025, .05, 0) + Zc(tarjeta((-c - .01, c, zn(2) - .02), .035, "plastico_amarillo", (-1, 0, 0)), .5)
    return [pieza(id, O, ao=.2)]

def nodo_multiple():
    id = "nodo_multiple"; D, L = medidas(id); R = D / 2; c = Vector((0, 0, L / 2)); r0 = .505; O = []; dirs = [(X, "aluminio"), (Y, "imprimacion"), (-X, "pintura_roja"), (-Y, "aluminio_oro")]
    O += Zc([esfera("es", r0, "librea", tuple(c), 48)] + [poner(torno("co", [(r0 - .004, -.012), (r0 + .005, 0), (r0 - .004, .012)], "aluminio", 64), Matrix.Translation(c) @ Matrix.Rotation(gr(45), 4, "Z") @ (Matrix.Rotation(gr(90), 4, "X") if s else Matrix.Rotation(gr(90), 4, "Y"))) for s in (0, 1)], .5)
    for s, e in ((0, -Z), (1, Z)):  # bocas de la pila: brida de diametro exacto
        z = L * s; k = 1 if s else -1; O += Zc([torno("bo", [(R - .1, z), (R, z), (R, z - k * .05), (R - .165, z - k * .05)][::-k], ["aluminio", "librea", "aluminio"][::1], 48, suave=25), torno("bp", [(R - .1, z), (R - .1, z - k * .02), (0, z - k * .02)][::k], "aluminio_cepillado", 48), tornillos((0, 0, z - k * .05), -e, R - .05, 24, .012, raros=(5,), faltan=(17,) if s else ()), tornillos((0, 0, z - k * .02), e, R - .17, 12, .012, h=.007)], s)
        q = torno("cu", [(R - .16, z - k * .05), (R - .185, L / 2 + k * .3)][::-k], "aluminio", 48); O.append(Zf(q, lambda x, y, zz, s=s, k=k: s if abs(zz - L * s) < .1 else .5)); O += [Zf(nervios(12, [(R - .19, z - k * .05), (R - .045, z - k * .05), (R - .045, z - k * .07), (R - .17, z - k * .26)], .012, "aluminio", 7.5), lambda x, y, zz, s=s: s)[0]]
    for i, (d, m) in enumerate(dirs):  # cuatro caras laterales con tapas ciegas distintas
        t = Z.cross(d); hd = .034 if i == 2 else .006; O += Zc([tp(c + d * .36, d, [(.36, 0), (.36, R - .36 - .045), (.45, R - .36 - .045), (.45, R - .36), (.35, R - .36), (.35, R - .36 - .04)], ["aluminio", "aluminio", "librea", "aluminio_cepillado", "aluminio"], 40, 25), tornillos(c + d * (R - .045), -d, .41, 20, .011, raros=(i * 3,)), tp(c + d * (R - hd), d, [(.35, 0), (0, 0)], m, 40), tornillos(c + d * (R - hd), d, .3, 16, .011, h=.008, raros=(7 + i,), faltan=(3,) if i == 1 else ())] + [bloque(c + d * .47 + (t * math.cos(gr(g)) + Z * math.sin(gr(g))) * .4, (.12, .012, .09), "aluminio", d, t * math.cos(gr(g)) + Z * math.sin(gr(g))) for g in range(22, 360, 45)], .5)
        if i == 2: O += Zc([barra("as", c + d * (R - .01) - t * .1, c + d * (R - .01) + t * .1, .008, "acero", 8)] + [barra("as", c + d * (R - .036) + t * .1 * s, c + d * (R - .01) + t * .1 * s, .008, "acero", 8) for s in (-1, 1)] + cp("retirar", c + d * (R - hd) + Z * .12, d, .09, .5, sep=.002), .5)
        elif i == 0: O += cp("cg", c + d * (R - .006), d, .28, .5, sep=.002)
        elif i == 1: O += Zc([tp(c + d * (R - .006), d, [(.09, 0), (.09, .004), (0, .004)], "aluminio", 24), *conector(c + d * (R - .012), d, .03)[:1]], .5)
        else: O += cp("serie_8", c + d * (R - .006) + Z * .0, d, .07, .5, sep=.002)
    for k in (45, 135, 225, 315): u = pol(1, k); O += Zc(orejas(c + u * (r0 - .012), Z.cross(u), u, .1, .07, .018, .05, "acero") + cano([c + pol(.47, k - 22, -.17), c + pol(.56, k - 14, -.17), c + pol(.56, k + 14, -.17), c + pol(.47, k + 22, -.17)], .012, "inox_pulido", 8, sold=False), .5)
    O += Zc(calco("rasponazo_1", c + pol(r0 + .006, 45, .24) * 1.0, pol(1, 45, .45), .05, .3), .5)
    q = lambda d: Vector(d).to_track_quat("Z", "Y"); return [pieza(id, O, extremos(L) + [(f"cara{i}", tuple(c + d * R), q(d)) for i, (d, _) in enumerate(dirs)], ao=.2)]

def Zp(o, f, k=12):
    """Zona constante por cabeza en una tira de tornillos (12 vertices) o remaches (7)."""
    v = [q.co.z for q in o.data.vertices]; ignis_bl._attr(o.data, "zona", [min(1, max(0, f(sum(v[i // k * k:i // k * k + k]) / len(v[i // k * k:i // k * k + k])))) for i in range(len(v))]); return o
def Zx(o, t0, t1): return Zf(o, lambda x, y, z: (x - t0) / (t1 - t0))
def rr(w, h, e, k=3):
    """Rectangulo redondeado (y, z) de semilados w y h."""
    return [(sy * (w - e) + e * math.cos(gr(t)), sz * (h - e) + e * math.sin(gr(t))) for sy, sz, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in [t0 + 90 * i / k for i in range(k + 1)]]
def lagrima(w, zt, nt, zb, nb, k=6, e=2.0):
    """Contorno (y, z) de carenado: ancho 2w, punta redonda arriba (largo nt) y cola afinada abajo (largo nb)."""
    f = lambda s, n, z0: [(w * (1 if math.cos(gr(t)) >= 0 else -1) * abs(math.cos(gr(t))) ** (2 / e) if 0 < t < 180 else w * (1 if t == 0 else -1), z0 + s * n * math.sin(gr(t)) ** (2 / e) if 0 < t < 180 else z0) for t in [180 * i / (2 * k) for i in range(2 * k + 1)]]
    return f(1, nt, zt - nt) + f(-1, nb, zb + nb)[::-1]
def calco_x(n, r, ang, x, alto, t, sep=None, largo=True):
    """Calcomania sobre un tubo de radio r a lo largo de X; ang = rumbo alrededor de X (0 = +Y hacia +Z). largo: el texto corre sobre X."""
    o = calco_cil(n, r, 0, 0, alto, gr(90) if largo else 0, sep=sep or .0012); M = Matrix(((0, 0, 1, x), (math.cos(gr(ang)), -math.sin(gr(ang)), 0, 0), (math.sin(gr(ang)), math.cos(gr(ang)), 0, 0), (0, 0, 0, 1))); return Zc(poner(o, M), t)

def pilon_radial():
    id = "pilon_radial"; D, L = medidas(id); P = D / 2; H = L / 2; zl = lambda z: z / L + .5; O = []; c = lambda x, w, zt, nt, zb, nb: [(x, y, z) for y, z in lagrima(w, zt, nt, zb, nb)]; zs = lambda x, y, z: 1 if z > .2 else 0 if z < -.2 else .5
    S = [c(-.014, .178, .76, .17, -.76, .30), c(.012, .172, .745, .17, -.75, .30), c(.06, .150, .68, .15, -.70, .28), c(.118, .135, .60, .13, -.62, .26), c(.132, .126, .585, .125, -.605, .25), c(.136, .114, .57, .12, -.59, .24)]; O.append(piel(S, ["aluminio"] + ["librea"] * 4, (False, True), 40, zs)); O[-1].data.materials.append(mat("acero_estructura")); O[-1].data.polygons[-1].material_index = len(O[-1].data.materials) - 1
    # pie remachado a la etapa, tapa de registro, remiendo
    b = placa("pi", lagrima(.2, .8, .14, -.8, .2), .014, "aluminio", "YZ"); O.append(Zf(b, zs)); T = [Vector((.007, s * (.186 if abs(z) < .5 else .176 if z > 0 else .165), z)) for s in (-1, 1) for z in (-.58, -.44, -.3, -.16, -.02, .12, .26, .4, .54, .66)]; O.append(Zp(fila_tornillos(T, X, .0085, raros=(4, 13), h=.006), zl))
    for s, m, z, w, h in ((1, "librea", .12, .34, .062), (-1, "pintura_vieja", -.12, .42, .062)):
        n = Vector((.017, s * .058, 0)).normalized(); q = Vector((.088, s * .1425, z)); O += Zc([bloque(q, (.003, h, w), m, n, Z), fila_tornillos([q + n * .0015 + Z * (a * w * .44) + n.cross(Z) * b_ * h * .38 for a in (-1, -.33, .33, 1) for b_ in (-1, 1)], n, .0045, "acero_oscuro", h=.003, raros=(2,))], zl(z))
    # herrajes de acero en la cara de afuera: dos ganchos con bulon y topes regulables
    for z, t in ((.40, 1), (-.42, 0)):
        O += Zc([bloque((.144, 0, z), (.02, .19, .2), "acero_estructura", b=.004), fila_tornillos([(.154, y, z + v) for y in (-.078, .078) for v in (-.08, .08)], X, .011, raros=(1,)), bloque((.178, 0, z), (.05, .09, .09), "acero", b=.008), cil((.176, -.075, z), Y, .016, .15, "inox_pulido", 14), hexa((.176, .062, z), Y, .023, .014, "acero_oscuro"), hexa((.176, -.062, z), -Y, .023, .014, "acero_oscuro")] + [lista([cil((.13, s * .074, z + (-.16 if t else .16)), X, .011, .056, "acero", 10), cil((.186, s * .074, z + (-.16 if t else .16)), X, .022, .014, "goma", 14), hexa((.136, s * .074, z + (-.16 if t else .16)), X, .02, .012, "acero_oscuro")]) for s in (-1, 1)], t)
    O += Zc(conector((.134, .03, .02), X, .021) + conector((.134, -.035, .02), X, .016) + [bloque((.139, 0, .02), (.008, .16, .08), "aluminio", b=.002), fila_tornillos([(.143, y, .02 + v) for y in (-.07, .07) for v in (-.03, .03)], X, .005)] + cano([(.13, .03, -.2), (.165, .03, -.2), (.165, .03, -.09), (.13, .03, -.09)], .013, "inox_pulido", 8, sold=False), .5)
    O += cp("no_pisar", (.0405, .1615, .40), (.35, 1, 0), .055, 1, sep=.0035) + cp("serie_1", (.0405, -.1615, .33), (.35, -1, 0), .035, 1, sep=.0035) + cp("explosivo", (.137, 0, .20), X, .07, .5, sep=.001) + cp("rasponazo_1", (.09, .145, -.27), (.28, 1, 0), .05, 0, sep=.003) + cp("oxido_chorreado_1", (.137, .0, -.56), X, .11, 0, sep=.001)
    return [pieza(id, O, [("fuera", (P, 0, 0))], ao=.12)]

def puntal():
    id = "puntal"; D, L = medidas(id); O = []; r = .037
    for s in (0, 1):
        q = lambda x: Vector((x, 0, 0)) if s == 0 else Vector((L - x, 0, 0)); e = X if s == 0 else -X; G = []
        G += [bloque(q(.004), (.012, .1, .1), "acero_estructura", b=.002), fila_tornillos([q(.010) + Vector((0, y, z)) for y in (-.037, .037) for z in (-.037, .037)], e, .0065, raros=(1 + s,), otro="laton")] + orejas(q(.010), Y, e, .05, .045, .012, .036, "acero", base=False)
        G += [ojo(q(.055), Y, .024, .022, "inox_usado"), tp(q(.072), e, [(.012, 0), (.012, .062)], "acero", 12), hexa(q(.108), e, .022, .013, "acero_oscuro" if s == 0 else "laton"), tp(q(.125), e, [(.0125, 0), (.021, .002), (.022, .02), (.034, .075), (r + .002, .085), (r + .002, .118), (r, .122)], ["inox_usado"] * 3 + ["aluminio"] * 3, 24, 30), ]
        G.append(remaches([(q(.226) + Vector((0, (r + .002) * math.cos(gr(k)), (r + .002) * math.sin(gr(k)))), Vector((0, math.cos(gr(k)), math.sin(gr(k))))) for k in range(0, 360, 45)], .0045, "aluminio", faltan=(3,) if s else ())); O += Zc(G, s)
    O.append(Zx(tp((.243, 0, 0), X, [(r, 0), (r, L - .486)], "librea_mate", 28), .243, L - .243))
    # cable de galga pegado con cinta, etiqueta y desgaste
    k = tubo("k", [(.10, 0, .030), (.16, .004, .034), (.22, .006, r + .006), (.30, .008, r + .004), (.70, -.006, r + .004), (.78, -.004, r + .006), (.86, 0, .034)], .0035, "plastico_negro", 6, tapas=False); O.append(Zx(k, .243, L - .243))
    for x, w, m in ((.33, .05, "cinta_plata"), (.50, .035, "cinta_aislante"), (.665, .045, "cinta_plata")): O += Zc(tp((x - w / 2, 0, 0), X, [(r, 0), (r + .0014, .0004), (r + .0014, w - .0004), (r, w)], m, 24) if m != "cinta_plata" else tp((x - w / 2, 0, 0), X, [(r, 0), (r + .0018, .0004), (r + .0012, w * .5), (r + .0018, w - .0004), (r, w)], m, 24, 70), (x - .243) / (L - .486))
    O += Zc(tarjeta((.80, 0, -.036), .017, "plastico_amarillo", (0, 1, 0)), 1)
    O += calco_x("serie_2", r, 0, .425, .022, .35) + calco_x("max_carga", r, 180, .58, .03, .65) + calco_x("rasponazo_2", r, 235, .45, .035, .4) + calco_x("saltado_1", r, 55, .59, .06, .68)
    return [pieza(id, O, [("fuera", (L, 0, 0))], ao=.05)]

def linea_alimentacion():
    id = "linea_alimentacion"; D, L = medidas(id); R = D / 2; r = .062; O = []; G0, G1 = [], []
    # extremo fijo: brida abulonada, fuelle con tirantes
    G0 += [tp((0, 0, 0), X, [(r - .004, -.008), (R, -.008), (R, .016), (r + .012, .016), (r, .028)], ["inox_usado"] * 4, 32, 25), tornillos((.016, 0, 0), X, .083, 12, .0085, raros=(4,), faltan=(9,)), fuelle((.034, 0, 0), X, r, .085, 6, "inox_pulido", .16, 28), cordon((.03, 0, 0), X, r, lados=24), cordon((.121, 0, 0), X, r, lados=24), tp((.121, 0, 0), X, [(r, 0), (r, .07)], "inox_usado", 28)]
    for k in (90, 210, 330): d = Vector((0, math.cos(gr(k)), math.sin(gr(k)))); G0 += [barra("ti", Vector((.012, 0, 0)) + d * .088, Vector((.142, 0, 0)) + d * .088, .0055, "acero", 8), hexa(Vector((.146, 0, 0)) + d * .088, X, .011, .008, "acero_oscuro"), bloque(Vector((.139, 0, 0)) + d * .077, (.008, .026, .034), "inox_usado", X, d)]
    # extremo que se suelta: segundo fuelle, acople rapido con garras neumaticas
    x = L - .27; G1 += [tp((x, 0, 0), X, [(r, 0), (r, .05)], "inox_usado", 28), cordon((x + .05, 0, 0), X, r, lados=24), fuelle((x + .052, 0, 0), X, r, .06, 4, "inox_pulido", .16, 28), tp((L - .155, 0, 0), X, [(r, 0), (.078, .004), (.078, .05), (.09, .058), (.09, .098), (.084, .104), (.084, .128), (R, .132), (R, .155), (r - .004, .155)], ["inox_usado"] * 2 + ["aluminio"] * 3 + ["aluminio_oro"] * 2 + ["inox_usado"] * 2, 32, 25), tp((L, 0, 0), X, [(r - .004, 0), (r - .012, -.05), (0, -.05)], "hollin", 24)]
    for k in (30, 150, 270): d = Vector((0, math.cos(gr(k)), math.sin(gr(k)))); G1 += [cil(Vector((L - .135, 0, 0)) + d * .097, X, .0145, .07, "aluminio_negro", 14, .002), cil(Vector((L - .065, 0, 0)) + d * .097, X, .006, .034, "inox_pulido", 8), bloque(Vector((L - .024, 0, 0)) + d * .099, (.03, .022, .02), "acero", X, d, .002), bloque(Vector((L - .10, 0, 0)) + d * .085, (.05, .018, .014), "aluminio", X, d)]
    G1.append(colector_x(L - .148, .092, .0045)); G1 += conector((L - .165, 0, .078), Z, .011) + sensor((x + .025, 0, -r), -Z, .008)
    O += Zc(G0, 0) + Zc(G1, 1); a, b = .19, x; tx = lambda q: (q - a) / (b - a)
    # tramo aislado con espuma, funda pintada con el nombre del fluido, zunchos y linea de purga
    O += [Zx(tp((a - .012, 0, 0), X, [(r, 0), (r + .012, .006), (r + .015, .02), (r + .015, b - a - .0), (r + .012, b - a + .018), (r, b - a + .024)], "espuma_naranja", 28, 60), a, b)]
    O += Zc([tp((.385, 0, 0), X, [(r + .014, 0), (r + .0175, .001), (r + .0175, .185), (r + .014, .186)], "librea_mate", 32, 30)] + [tp((q, 0, 0), X, [(r + .015, 0), (r + .0195, 0), (r + .0195, .016), (r + .015, .016)], "inox_usado", 28) for q in (.375, .563)] + [bloque((q + .008, 0, -(r + .024)), (.014, .016, .014), "acero") for q in (.375, .563)], tx(.478)) + Zc(tp((.262, 0, 0), X, [(r + .0145, 0), (r + .0170, .001), (r + .0163, .02), (r + .0170, .045), (r + .0145, .046)], "cinta_plata", 28, 70), tx(.285))
    p = linea([(.10, r + .004, .02), (.10, .088, .025), (.16, .088, .03), (L - .24, .088, .03), (L - .20, .080, .03), (L - .20, r, .028)], .0065, "inox_pulido", 8); O += Zx(p, a, b)
    for q in (.24, .48, .67): O += Zc([bloque((q, .083, .031), (.014, .026, .022), "acero_oscuro")], tx(q))
    O += calco_x("lox", r + .0175, 45, .478, .05, tx(.478), sep=.0008) + calco_x("flecha", r + .0175, -35, .478, .035, tx(.478), sep=.0008) + calco_x("lox", r + .0175, 225, .478, .05, tx(.478), sep=.0008) + calco_x("saltado_0", r + .0175, 100, .43, .05, tx(.478), sep=.0008) + calco_x("humedad_0", r + .015, -60, .64, .08, tx(.64), sep=.001)
    return [pieza(id, O, [("fuera", (L, 0, 0))], ao=.08)]
def colector_x(x, R, r, m="inox_pulido", n=28): return tubo("cx", [(x, R * math.cos(TAU * i / n), R * math.sin(TAU * i / n)) for i in range(n)], r, m, 6, cerrado=True)

def bandeja_cables():
    id = "bandeja_cables"; D, L = medidas(id); H = L / 2; P = D / 2; n = 6; zl = lambda z: z / L + .5; za = lambda i: mezcla(-H + .22, H - .22, i / n); O = []; sec = [(0, -.112), (.05, -.107), (.098, -.082), (.119, -.045), (P, 0), (.119, .045), (.098, .082), (.05, .107), (0, .112)]; C = lambda z, kx=1, ky=1, d=0: [(-.006 if x == 0 else x * kx + d, y * ky + (d if y > 0 else -d if y < 0 else 0), z) for x, y in sec]
    abierto = 3; ms = {1: "pintura_vieja", 4: "librea"}
    for i in range(n):
        z0, z1 = za(i) + .006, za(i + 1) - .006
        if i == abierto: continue
        O.append(piel([C(z0), C(z1)], ms.get(i, "librea"), (False, False), 35, lambda x, y, z, i=i, z0=z0, z1=z1: (i + (z - z0) / (z1 - z0)) / n, cerrado=False)); O += [Zp(fila_tornillos([(.026, s * .1185, mezcla(z0, z1, q)) for q in (.2, .5, .8)], (.05, s, 0), .0055, h=.004, raros=(i,) if s > 0 else ()), zl) for s in (-1, 1)]
    # puntas aerodinamicas
    for s in (-1, 1): O += Zc(piel([C(s * (H - .214)), C(s * (H - .15), .93, .97), C(s * (H - .07), .62, .82), C(s * (H - .015), .24, .52), C(s * H, .06, .36)], "librea", (False, True), 50, cerrado=False), 1 if s > 0 else 0)
    # base con ala remachada, zunchos en cada junta
    b = placa("ba", [(-P, -H + .02), (P, -H + .02), (P, H - .02), (-P, H - .02)], .008, "aluminio", "YZ"); O.append(Zf(b, lambda x, y, z: zl(z)))
    for i in range(n + 1):
        z = za(i); O += Zc([piel([C(z - .028, d=.0015), C(z - .026, d=.0045), C(z + .026, d=.0045), C(z + .028, d=.0015)], "aluminio" if i != 2 else "acero", (False, False), 35, cerrado=False)] + [bloque((.006, s * .118, z), (.006, .022, .06), "aluminio") for s in (-1, 1)] + [fila_tornillos([(.009, s * .1205, z + v) for s in (-1, 1) for v in (-.018, .018)], X, .0055, h=.004, raros=(i % 4,))], i / n)
    # tramo sin tapa: canal con mazos, cinta y grapas
    z0, z1 = za(abierto), za(abierto + 1); f = lambda x, y, z: (abierto + (z - z0) / (z1 - z0)) / n; O += [Zf(placa("cn", [(-.108, z0), (.108, z0), (.108, z1), (-.108, z1)], .012, "aluminio_cepillado", "YZ"), f)] + [Zf(bloque((.03, s * .108, (z0 + z1) / 2), (.05, .004, z1 - z0), "aluminio_cepillado"), f) for s in (-1, 1)]
    w = lambda y, x, k: [(x + .004 * math.sin(k + 5 * j), y + .007 * math.sin(k * 2 + 1.7 * j), mezcla(z0 - .01, z1 + .01, j / 6)) for j in range(7)]
    for y, x, r, m, k in ((-.082, .026, .017, "plastico_negro", 0), (-.045, .024, .015, "plastico_naranja", 1), (-.012, .024, .015, "plastico_negro", 2), (.02, .024, .013, "goma", 3), (-.03, .046, .012, "plastico_azul", 4), (.003, .047, .012, "plastico_negro", 5)): O.append(Zf(cable(w(y, x, k), r, m, 8, 3)[0], f))
    O += [Zf(barra("tu", (.024, .062, z0 - .01), (.024, .062, z1 + .01), .014, "inox_usado", 10), f), Zf(barra("tu", (.022, .092, z0 - .01), (.022, .092, z1 + .01), .009, "cobre", 8), f)]
    for q in (.2, .5, .8): z = mezcla(z0, z1, q); O += Zc([bloque((.062 if q != .5 else .063, -.028, z), (.005, .15, .03), "aluminio" if q != .5 else "cinta_plata"), fila_tornillos([(.064, y, z) for y in (-.096, .04)], X, .006, h=.004), bloque((.035, -.106, z), (.055, .004, .03), "aluminio"), bloque((.035, .048, z), (.055, .004, .03), "aluminio")], f(0, 0, z))
    O += Zc([bloque((P + .001, 0, mezcla(za(1), za(2), .55)), (.003, .07, .2), "aluminio"), fila_tornillos([(P + .0025, y, mezcla(za(1), za(2), .55) + v) for y in (-.025, .025) for v in (-.085, 0, .085)], X, .0045, "aluminio", h=.002)], 1.55 / n)
    O += cp("alto_voltaje", (P, 0, za(5) - .3), X, .09, 4.7 / n, sep=.002) + cp("no_pisar", (P, 0, za(0) + .5), X, .045, .5 / n, sep=.002) + cp("serie_5", (P, 0, za(2) + .45), X, .022, 2.45 / n, giro=gr(90), sep=.002) + cp("rasponazo_0", (P, .0, za(5) + .4), X, .04, 5.4 / n, giro=1.3, sep=.002) + cp("negro_chorreado_1", (.1, .0905, za(3) - .22), (.8, 1, 0), .2, 2.7 / n, ancho=.05, sep=.004)
    return [pieza(id, O, [], ao=.1)]

def adaptador_carga():
    id = "adaptador_carga"; D, L = medidas(id); R, R1 = D / 2, pieza_cat(id)["x"]["d2"] / 2; a, b = .05, L - .06; f = lambda z: mezcla(R - .004, R1 + .012, (z - a) / (b - a)); tz = lambda z: (z - a) / (b - a); inc = math.atan2(f(a) - f(b), b - a); e = .022; O = []
    zz = [a, .17, .19, .80, .82, b]; c = torno("w", [(f(z), z) for z in zz] + [(f(b) - e, b), (f(a) - e, a), (f(a), a)], ["carbono", "librea", "librea", "librea", "carbono", "carbono", "carbono_mate", "carbono"], 72, suave=30)
    for k in range(6): u = pol(math.cos(inc), 60 * k + 30, math.sin(inc)); booleana(c, cil(pol(f(.5), 60 * k + 30, .5) - u * .12, u, .125, .24, "aluminio", 28))
    sombreado(c, 32); O.append(Zf(c, lambda x, y, z: tz(z)))
    for k in range(6):  # marco de cada ventana; una lleva tapa atornillada y otra una red de tela
        g = 60 * k + 30; u = pol(math.cos(inc), g, math.sin(inc)); q = pol(f(.5), g, .5); G = [tp(q - u * .03, u, [(.121, 0), (.121, .038), (.152, .036), (.152, .018)], "aluminio", 32, 25), tornillos(q + u * .0075, u, .138, 12, .0065, raros=(k,), faltan=(5,) if k == 3 else ())]
        if k in (1, 4): G += [tp(q + u * .006, u, [(.13, 0), (.13, .005), (0, .005)], "pintura_vieja" if k == 1 else "librea", 32), tornillos(q + u * .011, u, .112, 8, .006, raros=(3,))]
        O += Zc(G, .5)
    # aros de union, resortes, conectores y mazo
    O += marco_junta(R, L, 0, a, .11, n=44, raros=(8, 9), faltan=(30,)); O += Zc([torno("ar", [(R1 - .055, L - .05), (R1 - .004, L - .05), (R1 - .004, L - .018), (R1, L - .013), (R1, L), (R1 - .055, L), (R1 - .055, L - .05)], ["aluminio", "aluminio", "aluminio_cepillado", "aluminio_cepillado", "aluminio_cepillado", "aluminio"], 56, suave=20), torno("as", [(f(b) - e, b - .004), (f(b) + .004, b - .004), (f(b) + .004, b + .012), (R1 - .004, b + .012)], "aluminio", 56, suave=25), tornillos((0, 0, b + .012), Z, R1 + .004, 36, .006, raros=(20,))], 1)
    for k in range(4): q = pol(R1 - .09, 45 + 90 * k); O += Zc([cil(q + Z * (L - .17), Z, .026, .13, "aluminio_oro", 16, .003), cil(q + Z * (L - .04), Z, .012, .03, "inox_pulido", 10), bloque(q + pol(.035, 45 + 90 * k, L - .11), (.06, .05, .07), "aluminio", pol(1, 45 + 90 * k))], 1)
    for k, m in ((0, "aluminio_cepillado"), (180, "aluminio_oro")): q = pol(R1 - .08, k, L - .03); O += Zc([bloque(q - Z * .01, (.07, .12, .012), "aluminio", pol(1, k))] + [cil(q + pol(s * .03, k + 90), Z, .022, .022, m, 14) for s in (-1, 1)], 1)
    h = [pol(f(z) - e - .03, 3 * math.sin(z * 9), z) for z in (.05, .25, .45, .65, .85)] + [pol(R1 - .09, 1, L - .05)]; O += [Zf(q, lambda x, y, z: tz(z)) for q in mazo(h, .010, 4, ("plastico_negro", "goma"), n=3, atar=5)]
    O += Zc([bloque(pol(f(.12) - .10, 180, .15), (.09, .3, .2), "aluminio_negro", pol(1, 180), Z, .006)] + conector(pol(f(.12) - .12, 176, .25), Z, .018) + conector(pol(f(.12) - .12, 184, .25), Z, .018), 0)
    k2 = lambda z, d=0: dict(R2=f(z + .1) + d, z2=z + .1); O += parche(f(.42), 0, .42, .2, .16, "imprimacion", t=tz(.42), R1=f(.6), z1=.6) + cc("serie_3", f(.7), 0, .7, .06, tz(.7), **k2(.7)) + cc("fragil", f(.68), 180, .68, .1, tz(.68), **k2(.68)) + cc("no_pisar", f(.27), 120, .27, .075, tz(.27), **k2(.27)) + cc("izar", f(.27), 240, .27, .04, tz(.27), **k2(.27)) + cc("rasponazo_2", f(.33), 300, .3, .1, tz(.3), giro=.2, **k2(.33)) + cc("saltado_2", f(.7), 60, .74, .12, tz(.74), **k2(.7))
    return [pieza(id, O, ao=.3)]

def contrapeso():
    id = "contrapeso"; D, L = medidas(id); R = D / 2; Rc = R - .022; O = []; zl = lambda z: min(1, max(0, (z - .1) / (L - .24)))
    # bloque de hormigon colado entre aros de acero, con una esquina rota y los hierros a la vista
    c = torno("ho", [(0, .03), (Rc - .02, .03), (Rc, .05), (Rc, .36), (Rc, .40), (Rc, .78), (Rc, .82), (Rc, L - .17), (Rc - .03, L - .14), (0, L - .14)], ["hormigon"] * 3 + ["hormigon"] + ["librea_mate"] + ["hormigon"] * 4, 56, suave=30)
    r = random.Random(3); g = obj("go", *_piedra(pol(Rc + .02, -48, L - .23), .17, r), "hormigon_arido", suave=20); booleana(c, g); sombreado(c, 28); O.append(Zf(c, lambda x, y, z: zl(z)))
    for z in (.30, .56, .9): O.append(Zc(torno("jt", [(Rc - .001, z - .006), (Rc + .0035, z - .003), (Rc + .0035, z + .003), (Rc - .001, z + .006)], "hormigon", 56, suave=70), zl(z))[0])
    for z, d in ((L - .20, 0), (L - .275, 1)): O.append(Zc(tubo("hi", [pol(Rc - .045, -48 + t, z + .004 * math.sin(t)) for t in range(-13, 14, 3)], .009, "oxidado", 8), 1)[0])
    for t in (-54, -43): O.append(Zc(barra("hi", pol(Rc - .055, t, L - .34), pol(Rc - .055, t + 1, L - .13), .009, "oxidado", 8), 1)[0])
    O += Zc([torno("a0", [(0, 0), (R, 0), (R, .09), (Rc - .004, .09)], ["acero", "acero", "acero_estructura"], 56, suave=25)], 0) + Zc([torno("a1", [(Rc - .004, L - .17), (R, L - .17), (R, L), (R - .03, L), (R - .03, L - .14)], ["acero_estructura", "acero", "acero_estructura", "acero_estructura"], 56, suave=25)], 1)
    for k in range(6):  # tensores con tuerca, asas de izaje adentro del aro
        g = 60 * k + 42; O += [Zf(bloque(pol(Rc + .006, g, L / 2), (.012, .075, L - .24), "acero" if k != 2 else "oxidado", pol(1, g)), lambda x, y, z: 1 if z > L / 2 else 0)] + Zc([fila_tornillos([pol(R, g, .045) + pol(s * .02, g + 90) for s in (-1, 1)], pol(1, g), .012, raros=(1,) if k == 4 else ())], 0) + Zc([fila_tornillos([pol(R, g, L - .085 + v) for v in (-.045, .045)], pol(1, g), .012)], 1)
    for k in (0, 120, 240): O += Zc([tubo("as", [pol(.42, k - 11, L - .16), pol(.42, k - 11, L - .05), pol(.42, k + 11, L - .05), pol(.42, k + 11, L - .16)], .014, "oxidado" if k == 120 else "acero", 10, .04, seg=4)], 1)
    O += Zc([torno("tp", [(.2, L - .141), (.2, L - .128), (0, L - .128)], "chapa_diamante", 32), tornillos((0, 0, L - .128), Z, .17, 8, .012, raros=(2,), faltan=(6,))], 1)
    O += cc("max_carga", Rc, -100, .59, .17, zl(.59), sep=.002) + cc("rayas_ancho", R, -100, .045, .08, 0) + cc("rayas_ancho", R, 80, .045, .08, 0) + cc("num_3", Rc, 40, .59, .26, zl(.59), sep=.002) + cc("num_0", Rc, 53.5, .59, .26, zl(.59), sep=.002) + cc("oxido_chorreado_0", Rc, -48, .72, .34, zl(.8), sep=.003) + cc("oxido_chorreado_2", Rc, 100, .87, .3, 1, sep=.003) + cc("humedad_1", Rc, 170, .24, .3, 0, sep=.003) + cc("izar", R, 0, L - .085, .05, 1) + cc("saltado_0", Rc, 200, .6, .3, zl(.6), sep=.003)
    return [pieza(id, O, ao=.25)]
def _piedra(p, r, q, n=10):
    """Bulto irregular para romper esquinas: (vertices, caras)."""
    vs, fs = [], []; m = n // 2
    for i in range(1, m):
        for k in range(n): a, b = math.pi * i / m, TAU * k / n; w = r * q.uniform(.78, 1.15); vs.append(Vector(p) + Vector((math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a))) * w)
    t, s = len(vs), len(vs) + 1; vs += [Vector(p) + Z * r, Vector(p) - Z * r]
    for i in range(m - 2):
        for k in range(n): k2 = (k + 1) % n; fs.append((i * n + k, (i + 1) * n + k, (i + 1) * n + k2, i * n + k2))
    fs += [(t, k, (k + 1) % n) for k in range(n)] + [(s, (m - 2) * n + (k + 1) % n, (m - 2) * n + k) for k in range(n)]; return vs, fs

# ================================================================ separacion
def ampolla(R, ang, z, w, h, prof, m, t=0.0, n=8):
    """Carenadito redondeado pegado a la pared (cubre un herraje)."""
    S = []
    for d, k in ((-.004, 1), (prof * .45, .97), (prof * .8, .86), (prof, .66)): S.append([pol(R + d, ang + math.degrees(y * k / R), z + v * k) for y, v in lagrima(w / 2, h / 2, w * .45, -h / 2, w * .45, n // 2)])
    return Zc(piel(S, m, (False, True), 45), t)

def separador_piro():
    id = "separador_piro"; D, L = medidas(id); R = D / 2; g0, g1 = L / 2 - .018, L / 2 + .018; O = []
    O += marco_junta(R, L, 0, .05, .1, .012, n=44, rp=.012, raros=(6,), faltan=(23,)) + marco_junta(R, L, 1, .05, .1, .012, n=44, rp=.012, raros=(30, 31))
    # dos aros pintados con la ranura de corte en el medio y el cordon detonante adentro
    O.append(torno("w", [(R - .001, .05), (R - .001, .10), (R - .0005, g0 - .02), (R, g0 - .016), (R, g0), (R - .028, g0), (R - .03, L / 2), (R - .028, g1), (R, g1), (R, g1 + .016), (R - .0005, g1 + .02), (R - .001, L - .10), (R - .001, L - .05)], ["librea"] * 2 + ["aluminio"] * 2 + ["acero_oscuro"] * 4 + ["aluminio"] * 2 + ["librea"] * 2, 72, zonas=[0, .2] + [.5] * 9 + [.8, 1], suave=30))
    O.append(torno("w2", [(R - .035, L - .05), (R - .035, .05)], "imprimacion", 56, zonas=[1, 0])); O += Zc(anillo_sec(R - .1, R - .034, L / 2 - .05, L / 2 + .05, "aluminio", 56), .5)
    O += Zc([toro("cd", R - .012, .0125, "plastico_naranja", L / 2, 72, 8)] + [bloque(pol(R - .006, 7.5 * k + 1, L / 2), (.018, .02 if k % 8 else .034, .05), "acero" if k % 8 else "laton", pol(1, 7.5 * k + 1)) for k in range(48)] + [remaches(corona(R, z, 72, 2.5), .009, "aluminio", faltan=(20,), raros=(51,)) for z in (g0 - .028, g1 + .028)], .5)
    for k in range(8):  # pernos explosivos en sus carenados
        g = 45 * k + 22.5; O += ampolla(R, g, L / 2, .13, .24, .04, "librea", .5) + Zc([cil(pol(R + .02, g, L / 2 - .118), -Z, .017, .02, "acero_oscuro", 6), cil(pol(R + .02, g, L / 2 + .118), Z, .017, .02, "acero_oscuro", 6), cil(pol(R + .012, g, L / 2), pol(1, g), .024, .04, "aluminio_oro" if k != 5 else "aluminio", 14, .003), cil(pol(R + .05, g, L / 2), pol(1, g), .013, .012, "acero_oscuro", 6), fila_tornillos([pol(R + .001, g + s * 2.35, L / 2 + v) for s in (-1, 1) for v in (-.07, .07)], pol(1, g), .007, raros=(k % 4,))], .5)
    for k in (90, 270):  # iniciadores redundantes: colector, transferencias confinadas hacia la ranura, banderola de seguridad
        u = pol(1, k); q = pol(R, k, .105); O += Zc([bloque(q + u * .018, (.036, .19, .07), "aluminio_oro", u, b=.004), fila_tornillos([q + u * .036 + pol(s * .083, k + 90, v) for s in (-1, 1) for v in (-.024, .024)], u, .006), tarjeta(q + u * .055 - Z * .01, .03, "plastico_rojo", u)] + [lista(conector(q + u * .034 + pol(s * .04, k + 90), u, .012)) for s in (-1, 1)], .3)
        for s in (-1, 1): O += Zc(linea([q + u * .02 + pol(s * .09, k + 90), q + u * .022 + pol(s * .14, k + 90), pol(R + .022, k + s * 6.2, .115), pol(R + .022, k + s * 7.5, L / 2 - .01), pol(R - .008, k + s * 7.5, L / 2)], .0065, "goma_roja", 8, mr="acero"), .4)
    O += [q for q in Zc(mazo([pol(R - .055, t, .075 + .008 * math.sin(gr(t * 5))) for t in range(75, 286, 15)], .010, 3, ("plastico_negro", "plastico_naranja"), n=2, atar=10), .2)]
    for k in (0, 60, 135, 180, 240, 315): O += cc("explosivo" if k % 90 else "peligro", R, k + 6, L - .092, .085 if k % 90 else .06, .85, sep=.003)
    for k in (-12, 108, 228): O += cc("rayas", R, k, .083, .042, .15, sep=.003)
    O += cc("serie_1", R, 200, L - .09, .05, .85, sep=.003) + cc("rasponazo_1", R, 30, L - .1, .07, .85, sep=.003) + cc("negro_chorreado_0", R, 113, L / 2 - .06, .1, .3, sep=.003) + parche(R - .001, 160, .085, .22, .07, "aluminio", t=.15, r=.004, paso=.05)
    return [pieza(id, O, ao=.18)]

def separador_neumatico():
    id = "separador_neumatico"; D, L = medidas(id); R = D / 2; zc = L / 2; O = []
    O += marco_junta(R, L, 0, .05, .1, .012, n=44, rp=.012, raros=(16,)) + marco_junta(R, L, 1, .05, .1, .012, n=44, rp=.012, raros=(3,), faltan=(37,))
    O.append(torno("w", [(R - .001, .05), (R - .001, zc - .02), (R - .004, zc - .008), (R - .02, zc - .006), (R - .02, zc + .006), (R - .004, zc + .008), (R - .001, zc + .02), (R - .001, L - .05)], ["librea"] * 2 + ["acero_oscuro"] * 3 + ["librea"] * 2, 72, zonas=[0, .5, .5, .5, .5, .5, .5, 1], suave=25)); O.append(torno("w2", [(R - .035, L - .05), (R - .035, .05)], "imprimacion", 56, zonas=[1, 0]))
    O += Zc([remaches(corona(R - .001, z, 72, 2.5 * i), .008, "aluminio", faltan=(33 + 9 * i,), raros=(60,)) for i, z in enumerate((.075, L - .075))][:1], 0) + Zc(remaches(corona(R - .001, L - .075, 72, 2.5), .008, "aluminio", faltan=(42,), raros=(12,)), 1)
    for k in range(12):  # pestillos: marco, gancho y pasador sobre la junta
        g = 30 * k; u, v = pol(1, g), pol(1, g + 90); q = pol(R, g, zc); O += Zc([chapa(R - .001, g, zc, .2, .2, .012, "aluminio" if k != 7 else "imprimacion", .02), fila_tornillos([q + u * .012 + v * a + Z * b for a in (-.082, .082) for b in (-.082, 0, .082)], u, .0075, raros=(k % 6,)), bloque(q + u * .011, (.004, .1, .15), "hollin", u), bloque(q + u * .02 + Z * .035, (.022, .05, .07), "acero", u, b=.005), bloque(q + u * .022 - Z * .03, (.018, .036, .085), "inox_pulido", u, b=.004), cil(q + u * .024 - v * .05 - Z * .05, v, .009, .1, "acero", 10), cil(q + u * .024 - v * .045 + Z * .045, v, .007, .09, "acero", 10)], .5)
        # empujador neumatico adentro: cilindro, vastago y apoyo en el aro de arriba
        if k % 2 == 0:
            g += 15; p = pol(R - .105, g); w = pol(1, g); O += Zc([tp(p + Z * .02, Z, [(0, 0), (.05, 0), (.05, .02), (.043, .025), (.043, .2), (.05, .205), (.05, .225), (.018, .228)], ["acero"] * 2 + ["aluminio_negro" if k != 6 else "aluminio"] * 2 + ["acero"] * 3, 20), bloque(p + w * .055 + Z * .06, (.06, .1, .014), "aluminio", w), bloque(p + w * .055 + Z * .2, (.06, .1, .014), "aluminio", w)] + racor(p - w * .043 + Z * .05, -w, .008), .1) + [Zf(cil(p + Z * .24, Z, .017, L - .24 - .045, "inox_pulido", 14), lambda x, y, z: .1 if z < .3 else 1)] + Zc([cil(p + Z * (L - .045), Z, .036, .02, "goma", 16), cil(p + Z * (L - .028), Z, .045, .014, "acero", 16)], 1)
            O += Zc(resorte(p + Z * .25, Z, .026, L - .3, 5, .0035, "acero"), .55)
    O += Zc([toro("ta", R - .15, .009, "inox_pulido", .078, 60, 8)] + [bloque(pol(R - .15, 60 * k + 45, .078), (.05, .06, .05), "laton" if k % 3 else "aluminio_oro", pol(1, 60 * k + 45), b=.004) for k in range(6)], .1)
    for k, m in ((52, "carbono"), (232, "inox_usado")): O += Zc([tubo("bo", [pol(R - .125, k - 9 + t, .2) for t in (0, 1.2, 4.5, 9, 13.5, 16.8, 18)], [.02, .055, .066, .066, .066, .055, .02], m, 18, tapas=True)] + [bloque(pol(R - .09, k + t, .2), (.1, .025, .15), "aluminio", pol(1, k + t)) for t in (-5, 5)] + linea([pol(R - .125, k + 9.5, .2), pol(R - .13, k + 12, .2), pol(R - .15, k + 13, .13), pol(R - .15, k + 13, .08)], .007, "inox_pulido", 8) + [lista(manometro(pol(R - .17, k + 11.5, .19), -pol(1, k), .028))], .3)
    for k in (15, 135, 255): O += cc("gas_comprimido", R, k, L - .115, .1, .9, sep=.003) + cc("n2", R, k + 3.4, L - .115, .075, .9, sep=.003)
    O += cc("serie_4", R, 75, .1, .07, .1, sep=.003) + cc("serie_7", R, 195, .1, .07, .1, sep=.003) + cc("no_pisar", R, 315, .11, .075, .1, sep=.003) + cc("rasponazo_2", R, 105, L - .11, .08, .9, sep=.003) + cc("oxido_chorreado_1", R + .012, 0, zc - .09, .1, .3, sep=.003) + cc("saltado_1", R, 285, .1, .1, .1, sep=.003) + parche(R - .001, 165, .11, .2, .075, "pintura_vieja", t=.1, r=.004, paso=.05)
    return [pieza(id, O, ao=.18)]
def resorte(p, eje, R, h, n, r, m="acero", por=10, lados=5):
    M = eje_m(p, eje); k = n * por; return [tubo("rs", [M @ Vector((R * math.cos(TAU * i / por), R * math.sin(TAU * i / por), h * i / k)) for i in range(k + 1)], r, m, lados)]

def banda_marman():
    id = "banda_marman"; D, L = medidas(id); R = D / 2; zc = L / 2; O = []
    # dos bridas mecanizadas enfrentadas: la cara pintada llega a D exacto en las juntas
    for s in (0, 1): k = 1 - 2 * s; z = lambda q: L * s + k * q; P = [(R - .06, z(0)), (R, z(0)), (R, z(.03)), (R - .012, z(.034)), (R - .004, z(zc - .006)), (R - .004, z(zc - .0012)), (R - .03, z(zc - .0012)), (R - .03, z(.012)), (R - .06, z(.012)), (R - .06, z(0))]; m = ["aluminio", "librea", "aluminio", "aluminio_cepillado", "aluminio_cepillado", "aluminio_cepillado", "aluminio", "aluminio", "aluminio"]; O += Zc([torno("bm", P if s == 0 else P[::-1], m if s == 0 else m[::-1], 56, suave=20), tornillos((0, 0, z(.012)), Z * k, R - .046, 28, .0062, raros=(3 + 9 * s,), faltan=(20,) if s else ())], s)
    # zapatas en V y cinta tensora, abiertas en los dos tensores
    a = 9; arcos = [(a, 180 - a), (180 + a, 360 - a)]
    for a0, a1 in arcos:
        n = 10
        for i in range(n):
            b0, b1 = a0 + (a1 - a0) * i / n + .7, a0 + (a1 - a0) * (i + 1) / n - .7; O += Zc(torno("za", [(R - .008, zc - .020), (R + .008, zc - .022), (R + .012, zc - .018), (R + .012, zc + .018), (R + .008, zc + .022), (R - .008, zc + .020)], "aluminio_oro" if (i, a0) != (6, a) else "aluminio", 3, suave=25, ang=(gr(b0), gr(b1))), .5); O += Zc([obj("tz", [pol(r, b, zc + q) for r, q in ((R - .008, -.020), (R + .008, -.022), (R + .012, -.018), (R + .012, .018), (R + .008, .022), (R - .008, .020))], [(0, 1, 2, 3, 4, 5) if b == b0 else (5, 4, 3, 2, 1, 0)], "aluminio_oro") for b in (b0, b1)], .5)
            m = (b0 + b1) / 2; O += Zc(remaches([(pol(R + .0145, m + t, zc), pol(1, m + t)) for t in (-4, 4)], .0045, "acero", faltan=(1,) if i == 3 else ()), .5)
        O += Zc(torno("ci", [(R + .012, zc - .013), (R + .0145, zc - .0125), (R + .0145, zc + .0125), (R + .012, zc + .013)], "inox_pulido", 30, suave=25, ang=(gr(a0 - 2.5), gr(a1 + 2.5))), .5)
    for g, m in ((0, "aluminio"), (180, "aluminio_negro")):  # tensores: muñones, perno, tuercas y cortador pirotecnico con su cable
        u, v = pol(1, g), pol(1, g + 90); q = pol(R + .024, g, zc); G = [cil(q + v * .072 * s - Z * .021, Z, .0145, .042, "acero", 14, .002) for s in (-1, 1)] + [cil(q - v * .115, v, .0062, .23, "inox_pulido", 10)] + [hexa(q + v * s * .087, v * s, .0125, .011, "acero_oscuro" if s < 0 else "laton") for s in (-1, 1)]
        G += [bloque(q + u * .003, (.044, .05, .046), m, u, b=.004), fila_tornillos([q + u * .025 + v * y + Z * z for y in (-.017, .017) for z in (-.015, .015)], u, .0036, "acero")] + conector(q + u * .024, u, .0095) + cable([q + u * .046, q + u * .062 + v * .02, q + u * .035 + v * .09 - Z * .02, pol(R + .012, g + 14, .02), pol(R + .006, g + 24, .016), pol(R - .002, g + 27, .012)], .0042, "plastico_naranja", 6)[:]; O += Zc(G, .5)
    for k in (45, 90, 135, 225, 270, 315):  # flejes que atajan la cinta al soltarse
        u = pol(1, k); O += Zc([barrido([pol(R + .001, k, .012), pol(R + .008, k, .018), pol(R + .024, k, .036), pol(R + .027, k, zc), pol(R + .022, k, zc + .018)], [(.0012, .010)] * 5, "acero", lados=6), hexa(pol(R, k, .013), u, .0065, .004, "acero_oscuro")], .3)
    for k in (22, 112, 202, 292): O += Zc([cil(pol(R - .085, k, .006), Z, .017, .07, "aluminio_oro", 14, .002), bloque(pol(R - .067, k, .02), (.04, .03, .012), "aluminio", pol(1, k))], 0) + Zc(resorte(pol(R - .085, k, .072), Z, .0095, .034, 4, .0018), .5) + Zc([cil(pol(R - .085, k, L - .014), Z, .014, .008, "acero", 12)], 1)
    O += cc("serie_2", R, 70, .0155, .018, 0, sep=.0012) + cc("explosivo", R, 13, L - .0155, .024, 1, sep=.0012) + cc("explosivo", R, 193, L - .0155, .024, 1, sep=.0012) + cc("no_tocar", R, -20, L - .0155, .018, 1, sep=.0012) + cc("rayas", R, 150, .0155, .018, 0, sep=.0012) + Zc(tarjeta(pol(R + .05, 0, zc - .01), .013, "plastico_rojo", X), .4)
    return [pieza(id, O, ao=.06)]

def anillo_caliente():
    id = "anillo_caliente"; D, L = medidas(id); R = D / 2; a, b = .36, L - .34; n = 24; O = []; tz = lambda z: (z - a) / (b - a)
    # aros de inoxidable pintable arriba y abajo, con costillas, y celosia abierta en el medio para que escapen los gases
    for s in (0, 1):
        z = (lambda q: q) if s == 0 else (lambda q: L - q); k = 1 - 2 * s; P = [(R - .16, z(0)), (R, z(0)), (R, z(.05)), (R - .012, z(.055)), (R - .012, z(a - .05 if s == 0 else .30)), (R + .0, z(a - .045 if s == 0 else .305)), (R + .0, z(a if s == 0 else .34)), (R - .14, z(a if s == 0 else .34)), (R - .14, z(a - .03 if s == 0 else .31)), (R - .03, z(a - .03 if s == 0 else .31)), (R - .03, z(.03)), (R - .16, z(.03)), (R - .16, z(0))]; m = ["inox_usado", "librea_inox", "inox_usado", "librea_inox", "inox_usado", "librea_inox", "titanio_quemado" if s == 0 else "inox_usado", "inox_usado", "inox_usado", "inox_usado", "inox_usado", "inox_usado"]
        O += Zc([torno("ar", P if s == 0 else P[::-1], m if s == 0 else m[::-1], 96, suave=22), tornillos((0, 0, z(.03)), Z * k, R - .10, 72, .017, raros=(5, 6) if s else (40,), faltan=(18,) if s else ()), remaches(corona(R - .012, z(.08), 96), .012, "acero_oscuro", faltan=(9,)), remaches(corona(R - .012, z(.27), 96, 1.9), .012, "acero_oscuro", raros=(70,))], s)
        ct = nervios(48, [(R - .014, z(.10)), (R + .002, z(.115)), (R + .002, z(.235)), (R - .014, z(.25))], .035, "librea_inox", 3.75); O += Zc(ct, s)
    r = .055; Rm = R - .075
    for k in range(n):
        for s in (-1, 1):
            g = 360 / n * k; p, q = pol(Rm, g, a - .012), pol(Rm, g + s * 180 / n, b + .012); O += Zf(tubo("tu", [p, p.lerp(q, .12), q], r, "inox_usado" if (k, s) != (5, 1) else "pintura_gris", 12, tapas=False), lambda x, y, z: tz(z))
            O += Zc([cordon(p.lerp(q, .035), q - p, r, "titanio_quemado", 12, .14)], 0) + Zc([cordon(p.lerp(q, .965), q - p, r, "acero_oscuro", 12, .14)], 1)
        for g, z, s in ((360 / n * k, a, 0), (360 / n * (k + .5), b, 1)): e = 1 - 2 * s; c = placa("cg", [(-.17, 0), (.17, 0), (.05, .19), (-.05, .19)], .016, "inox_usado", "XZ"); poner(c, Matrix.Diagonal((1, 1, e, 1))); arreglar_normales(c); O += Zc([poner(c, marco(pol(Rm, g, z), pol(1, g + 90), Z))], s)
    # domo escudo: chapa soldada por gajos, azulada y tiznada por el encendido de arriba
    dom = [(R - .16, .30), (R - .22, .34), (R * .86, .52), (R * .72, .74), (R * .55, .93), (R * .36, 1.06), (R * .17, 1.12), (0, 1.14)]; f = lambda z, D=[q[::-1] for q in dom]: float(np.interp(z, [q[0] for q in D], [q[1] for q in D])); fr = lambda r: float(np.interp(r, [q[0] for q in dom][::-1], [q[1] for q in dom][::-1]))
    O += Zc([torno("do", [(q, fr(q)) for q in (R - .16, R - .22, R * .905, R * .885, R * .86, R * .72, R * .55, R * .36, R * .30, R * .17, .02)], ["inox_usado", "inox_usado", "titanio_quemado", "inox_usado", "inox_usado", "inox_usado", "inox_usado", "niobio", "inox_usado", "hollin"], 72, suave=40), torno("d2", [(0, 1.10), (R * .36, 1.02), (R * .72, .70), (R - .24, .30), (R - .16, .27)][::1], "inox_usado", 56, suave=40)], 0)
    O += Zc([torno("cs", [(rr + .02, fr(rr + .02) + .001), (rr, fr(rr) + .012), (rr - .02, fr(rr - .02) + .001)], "acero_oscuro", 72, suave=70) for rr in (R * .86, R * .55, R * .17)] + [tubo("cs", [pol(rr, 22.5 * k + (0 if k % 2 else 0), fr(rr) + .002) for rr in (R * .17, R * .36, R * .55, R * .72, R * .86, R - .23)], .010, "acero_oscuro", 5, tapas=False) for k in range(16)], 0)
    O += Zc([torno("bq", [(.62, fr(.62)), (.62, fr(.62) + .05), (.56, fr(.56) + .06), (.52, fr(.52) + .06), (.0, fr(0) + .06)], ["inox_usado", "inox_usado", "titanio_quemado", "inox_usado"], 40, suave=30), tornillos((0, 0, fr(.6) + .05), Z, .59, 20, .018, raros=(3,))], 0)
    # mazo que cruza la zona caliente envainado, y deflectores
    for k in (50, 230): O += Zf(lista(manguera([pol(R - .03, k, .30), pol(R - .02, k + .2, .6), pol(R - .02, k - .2, 1.15), pol(R - .03, k, L - .30)], .035, "cinta_plata", 10, 3, rac=False)), lambda x, y, z: tz(z)) + Zc([bloque(pol(R - .02, k, .31), (.07, .16, .08), "inox_usado", pol(1, k), b=.008)], 0) + Zc([bloque(pol(R - .02, k, L - .30), (.07, .16, .08), "inox_usado", pol(1, k), b=.008)], 1)
    O += cc("serie_7", R - .012, 12, L - .175, .17, 1, sep=.018) + cc("rayas_ancho", R - .012, -30, .175, .12, 0, sep=.018) + cc("cuidado_caliente", R - .012, 100, .175, .13, 0, sep=.018) + cc("izar", R - .012, 70, L - .175, .09, 1, sep=.018) + cc("quemadura_0", R - .012, 160, .2, .3, 0, sep=.018) + cc("hollin_0", R - .012, 205, .2, .28, 0, sep=.018) + cc("negro_chorreado_1", R - .012, 290, .17, .3, 0, sep=.018) + cc("oxido_chorreado_0", R - .012, 330, L - .2, .24, 1, sep=.018)
    return [pieza(id, O, ao=.6)]

def separador_radial():
    id = "separador_radial"; D, L = medidas(id); P = D / 2; H = L / 2; zl = lambda z: z / L + .5; q3 = lambda x, y, z: 1 if z > .22 else 0 if z < -.22 else .5; O = []
    # base abulonada a la etapa y carenado pintable con puntas en cuña
    O += Zf(placa("ba", rr(P, H, .06), .026, "aluminio", "YZ"), q3); O.append(Zp(fila_tornillos([(.013, s * (P - .03), z) for s in (-1, 1) for z in (-.5, -.36, -.22, -.08, .06, .2, .34, .48)], X, .0125, raros=(5,)), zl))
    c = lambda x, w, z1, z0, e=.05: [(x, y, z) for y, z in [(yy, zz + (z1 + z0) / 2) for yy, zz in rr(w, (z1 - z0) / 2, e)]]; O.append(piel([c(-.01, .19, .56, -.56), c(.03, .185, .55, -.55), c(.10, .165, .46, -.46), c(.142, .155, .40, -.40), c(.15, .145, .39, -.39)], ["librea"] * 3 + ["aluminio"], (False, True), 38, q3)); O[-1].data.polygons[-1].material_index = 1
    # plano de corte y placa que se va con el acelerador
    O += Zf([placa("jg", rr(.13, .37, .03), .012, "hollin", "YZ")], q3); mover(O[-1], (.155, 0, 0)); O += Zf([piel([c(.162, .165, .42, -.42, .04), c(.164, .17, .425, -.425, .04), c(.186, .17, .425, -.425, .04), c(.19, .165, .42, -.42, .04)], "aluminio", (True, True), 30)], q3)
    for z, t in ((.27, 1), (-.27, 0)):  # pernos explosivos con doble iniciador, apoyos con goma
        O += Zc([tp((.18, 0, z), X, [(.062, 0), (.062, .012), (.044, .014), (.044, .045), (.038, .05), (0, .05)], ["acero", "acero", "acero_oscuro", "acero_oscuro", "acero_oscuro"], 24, 25), hexa((.23, 0, z), X, .024, .016, "acero_oscuro" if t else "laton"), tornillos((.192, 0, z), X, .053, 6, .006)] + [bloque((.152, s * .185, z), (.07, .062, .11), "aluminio_oro", b=.005) for s in (-1, 1)] + [lista(conector((.168, s * .214, z + v), (0, s, 0), .0115)) for s in (-1, 1) for v in (-.027, .027)] + [bloque((.222, s * .12, z + (.085 if t else -.085)), (.056, .06, .09), "acero", b=.006) for s in (-1, 1)] + [bloque((P - .003, s * .12, z + (.085 if t else -.085)), (.008, .056, .084), "goma") for s in (-1, 1)], t)
        for s in (-1, 1):
            O += Zc(lista([cable([(.168, s * .245, z + v), (.165, s * .262, z + v * .8), (.10, s * .235, z - (.10 if t else -.10)), (.055, s * .20, z - (.16 if t else -.16)), (.03, s * .186, z - (.18 if t else -.18))], .0062, "plastico_naranja", 6, 4) for v in (-.027, .027)]), t)
    O += Zc([bloque((.198, 0, 0), (.02, .17, .13), "pintura_gris_osc", b=.004), fila_tornillos([(.208, y, z) for y in (-.07, .07) for z in (-.05, .05)], X, .007, raros=(2,))] + conector((.206, -.03, 0), X, .019) + conector((.206, .035, 0), X, .014) + tarjeta((.232, .035, -.012), .028, "plastico_rojo", X), .5)
    g = lambda s: Vector((.32, s, 0)).normalized(); O += cp("peligro", (.064, .1755, .0), g(1), .05, .5, sep=.004) + cp("explosivo", (.064, -.1755, .13), g(-1), .065, .5, sep=.004) + cp("explosivo", (.064, .1755, -.16), g(1), .065, .5, sep=.004) + cp("rayas", (.191, 0, .13), X, .028, .5, sep=.002) + cp("rayas", (.191, 0, -.13), X, .028, .5, sep=.002) + cp("serie_9", (.064, -.1755, -.06), g(-1), .05, .5, sep=.004) + cp("rasponazo_1", (.064, -.1755, -.34), g(-1), .06, 0, sep=.004) + cp("oxido_chorreado_0", (.191, .06, .19), X, .12, 1, sep=.002)
    return [pieza(id, O, [("fuera", (P, 0, 0))], ao=.14)]

def separador_radial_neumatico():
    id = "separador_radial_neumatico"; D, L = medidas(id); P = D / 2; H = L / 2; zl = lambda z: z / L + .5; q3 = lambda x, y, z: 1 if z > .16 else 0 if z < -.16 else .5; O = []
    O += Zf(placa("ba", rr(P, H, .06), .024, "librea", "YZ"), q3); O.append(Zp(fila_tornillos([(.012, s * (P - .03), z) for s in (-1, 1) for z in (-.62, -.47, -.32, -.16, 0, .16, .32, .47, .62)], X, .0125, raros=(3, 12)), zl)); O += [Zf(bloque((.03, s * .175, 0), (.05, .014, L - .16), "librea"), q3) for s in (-1, 1)]
    # placa exterior con refuerzos
    O += Zf(placa("pe", rr(.2, .6, .07), .016, "librea", "YZ", agujeros=[[(y, z + z0) for y, z in rr(.115, .125, .045)] for z0 in (-.145, .145)] + [[(y0 + .035 * math.cos(TAU * i / 14), z0 + .035 * math.sin(TAU * i / 14)) for i in range(14)] for y0, z0 in ((-.1, .345), (.1, .345), (-.1, -.345), (.1, -.345))]), q3); mover(O[-1], (.212, 0, 0)); O += [Zf(bloque((.196, s * .16, 0), (.03, .012, 1.1), "aluminio"), q3) for s in (-1, 1)]
    for z, t in ((.42, 1), (-.42, 0)):  # empujadores: cilindro corto, vastago y rotula contra la placa
        O += Zc([tp((.012, 0, z), X, [(.098, 0), (.098, .014), (.074, .016), (.070, .02), (.070, .098), (.076, .102), (.076, .122), (.03, .126)], ["acero"] * 2 + ["aluminio_negro" if t else "aluminio"] * 3 + ["acero"] * 2, 28, 25), tornillos((.026, 0, z), X, .087, 8, .0085, raros=(t * 4,)), tornillos((.134, 0, z), X, .062, 6, .0065), cil((.134, 0, z), X, .026, .072, "inox_pulido", 18), tp((.186, 0, z), X, [(.03, 0), (.052, .006), (.052, .018)], "acero", 20), tornillos((.22, 0, z), X, .055, 6, .009, raros=(2,)), tp((.22, 0, z), X, [(.03, 0), (.03, .012), (0, .012)], "acero", 16)] + racor((.05, 0, z - (.072 if t else -.072)), Z * (-1 if t else 1), .0085) + racor((.10, .066, z), Y, .007), t)
        O += Zc([bloque((.232, s * .125, z + (.09 if t else -.09)), (.036, .06, .09), "goma", b=.006) for s in (-1, 1)] + [orejas((.012, s * .115, z - (.17 if t else -.17)), Y, X, .05, .055, .012, .03, "acero") for s in (-1, 1)], t)
        for s in (-1, 1): O += Zc([barra("bi", (.067, s * .115, z - (.17 if t else -.17)), (.19, s * .115, z - (.03 if t else -.03)), .0105, "acero", 8), ojo((.067, s * .115, z - (.17 if t else -.17)), Y, .019, .018), bloque((.196, s * .115, z - (.03 if t else -.03)), (.022, .034, .05), "acero")], t)
    # botella de nitrogeno con electrovalvula, reparto y manometro
    O += Zc([tp((.088, 0, -.175), Z, [(.0, 0), (.028, .004), (.05, .022), (.058, .05), (.058, .24), (.05, .268), (.028, .288), (.015, .292), (.015, .315)], ["carbono"] * 7 + ["inox_usado"], 24, 50), tp((.088, 0, -.06), Z, [(.0585, 0), (.0595, .002), (.0595, .05), (.0585, .052)], "etiqueta", 24)] + [lista([tp((.088, 0, zz), Z, [(.0585, -.01), (.063, -.01), (.063, .01), (.0585, .01)], "acero", 20), bloque((.04, 0, zz), (.07, .05, .02), "aluminio")]) for zz in (-.10, .06)] + [bloque((.088, 0, .157), (.056, .06, .046), "laton", b=.004), cil((.088, .03, .157), Y, .017, .05, "aluminio_negro", 14, .002)] + conector((.088, .08, .157), Y, .009) + manometro((.118, -.004, .157), X, .021), .5)
    O += [Zf(q, lambda x, y, z: min(1, max(0, .5 + (z - .15) / .3)) if z > .15 else .5) for q in linea([(.088, -.03, .157), (.088, -.06, .157), (.088, -.06, .31), (.05, 0, .335)], .0065, "inox_pulido", 8)[:1]] + [Zf(q, lambda x, y, z: .5 if z > -.1 else 0 if z < -.32 else .25) for q in linea([(.088, -.03, .15), (.088, -.085, .15), (.088, -.085, -.27), (.05, 0, -.335)], .0065, "inox_pulido", 8)[:1]]
    O += cp("n2", (.148, 0, -.034), X, .036, .5, sep=.001) + cp("gas_comprimido", (.2205, .157, .145), X, .062, .7, sep=.0015) + cp("empujar", (.2205, 0, -.297), X, .024, .1, sep=.0015) + cp("gas_comprimido", (.2205, -.157, -.145), X, .062, .3, sep=.0015) + cp("serie_6", (.0375, .1825, 0), Y, .035, .5, sep=.001) + cp("rasponazo_2", (.2205, 0, .57), X, .04, 1, sep=.0015) + cp("saltado_0", (.2205, .06, -.56), X, .08, 0, sep=.0015) + cp("oxido_chorreado_1", (.0125, -.2, .28), X, .16, .9, sep=.001) + cp("retirar", (.0125, .0, .60), X, .06, 1, sep=.001)
    return [pieza(id, O, [("fuera", (P, 0, 0))], ao=.14)]

# ================================================================ control: ruedas y giroscopios
def q_eje(d, x=None):
    """Cuaternion con +Z local = d (direccion de salida del gas)."""
    return Vector(d).to_track_quat("Z", "Y")

def rueda_inercia(p, d, r, h, m="aluminio_negro", mt="aluminio", lados=28, n=8, tapa=True, x=None):
    """Rueda de reaccion sellada: base, carcasa torneada con costillas, brida abulonada, tapa y conector. p = centro de la base; gira sobre d."""
    p, d = Vector(p), Vector(d).normalized(); u = Vector(x) if x else d.orthogonal(); u = (u - d * u.dot(d)).normalized(); w = d.cross(u); k = h / 10
    O = [tp(p, d, [(0, 0), (r * .62, 0), (r * .7, k), (r * .93, k * 1.6), (r, k * 2.6), (r, k * 4.2), (r * 1.07, k * 4.2), (r * 1.07, k * 5.6), (r, k * 5.6), (r * .97, k * 6.6), (r * .82, k * 8.2), (r * .45, k * 9), (r * .45, k * 9.6), (r * .30, k * 10), (0, k * 10)], [m] * 6 + [mt] * 2 + [m] * 4 + [mt] * 2, lados, 28)]
    O += [tornillos(p + d * k * 5.6, d, r * 1.02, n * 2, r * .035, raros=(3,), otro="laton"), tornillos(p + d * k * 9.6, d, r * .375, 6, r * .03)]
    if tapa: O += [barrido([p + u_ * r * .5 + d * k * 8.95, p + u_ * r * .82 + d * k * 8.25, p + u_ * r * .985 + d * k * 6.4], [(r * .022, r * .03)] * 3, m, ref=lambda q, d=d: d, lados=6) for u_ in [u * math.cos(TAU * i / n) + w * math.sin(TAU * i / n) for i in range(n)]]
    return O + [bloque(p + u * r * 1.02 + d * k * 2.6, (r * .28, r * .5, k * 3), mt, u, d, r * .015)] + conector(p + u * r * 1.14 + d * k * 2.6, u, r * .075) + conector(p + u * r * 1.14 + w * r * .16 + d * k * 2.6, u, r * .055)

def rueda_reaccion_s():
    id = "rueda_reaccion_s"; D, L = medidas(id); a = D / 2; O = []; w = .0085; q = a - w / 2
    # marco de cubesat: cuatro rieles y tapas caladas
    for x, y in ((q, q), (-q, q), (-q, -q), (q, -q)): O += Zl(caja("ri", (w, w, L), "aluminio_negro", (x, y, L / 2), .0007, 1), 0, L); O += Zc(tornillos((x + (w / 2 if x > 0 else -w / 2), y, .0045), (1 if x > 0 else -1, 0, 0), 0, 1, .0015, "acero"), 0) + Zc(tornillos((x + (w / 2 if x > 0 else -w / 2), y, L - .0045), (1 if x > 0 else -1, 0, 0), 0, 1, .0015, "acero"), 1)
    cua = lambda k, e=.004, n=3: [(sx * (k - e) + e * math.cos(gr(t)), sy * (k - e) + e * math.sin(gr(t))) for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in [t0 + 90 * i / n for i in range(n + 1)]]
    for s, z in ((0, .0012), (1, L - .0012)):
        ag = [[(x0 + v[0] * .43, y0 + v[1] * .43) for v in cua(.044)] for x0 in (-.0215, .0215) for y0 in (-.0215, .0215)] if s else []; pl = placa("tp", cua(a - .0006, .002, 2), .0022, "librea_mate" if s else "aluminio_cepillado", "XY", agujeros=ag); mover(pl, (0, 0, z)); O += Zc([pl], s)
    O += Zc([caja("pb", (.086, .086, .0016), "circuito", (0, 0, .0065)), caja("ph", (.056, .0055, .009), "plastico_negro", (.006, .036, .0118))] + [caja("ci", t, m, p) for t, m, p in (((.012, .012, .002), "plastico_negro", (-.03, -.008, .0083)), ((.007, .009, .0025), "plastico_negro", (.034, -.034, .0085)), ((.005, .003, .002), "plastico_blanco", (-.036, .012, .0083)), ((.005, .003, .002), "plastico_amarillo", (-.036, .018, .0083)), ((.0035, .0035, .0015), "led_verde", (-.038, -.022, .0082)))] + [cil((-.034 + .007 * i, -.0375, .0073), Z, .0026, .006, "aluminio", 10) for i in range(3)], 0)
    # tres ruedas ortogonales y una inclinada de reserva
    R = []
    R += rueda_inercia((-.021, -.012, .0075), Z, .0178, .021, "aluminio_negro", "laton", 24, 6, x=(-1, -.4, 0)); R += rueda_inercia((.012, .0095, .030), X, .0165, .020, "aluminio_negro", "aluminio", 24, 6, x=(0, 0, 1))
    R += rueda_inercia((-.020, .0165, .032), Y, .0165, .0185, "aluminio_negro", "aluminio", 24, 6, x=(-1, 0, .2)); R += rueda_inercia((.012, -.020, .0145), (.45, -.45, .77), .0155, .018, "aluminio", "aluminio_oro", 24, 6, x=(1, 1, 0))
    R += [bloque((.0105, .0095, .0245), (.004, .026, .034), "aluminio"), bloque((-.020, .0145, .0265), (.028, .004, .036), "aluminio"), bloque((.013, -.021, .0115), (.022, .022, .008), "aluminio")]; O += Zc(R, .5)
    for P, m in (([(-.041, -.02, .0135), (-.043, -.005, .013), (-.040, .02, .012), (-.024, .036, .0125)], "plastico_rojo"), ([(-.0405, -.022, .0135), (-.0425, -.006, .011), (-.036, .022, .010), (-.018, .0365, .0125)], "plastico_negro"), ([(.0125, .0095, .0475), (.004, .022, .046), (.0, .034, .03), (.002, .036, .016)], "plastico_azul"), ([(.028, -.008, .019), (.040, .006, .018), (.036, .026, .014), (.026, .036, .0135)], "plastico_blanco"), ([(-.0375, .0205, .038), (-.041, .030, .030), (-.03, .038, .018), (-.012, .037, .0135)], "plastico_amarillo")): O += Zc(cable(P, .0008, m, 5, 5), .3)
    O += cp("no_tocar", (.0, 0, L - .0001), Z, .0042, 1, sep=.00012) + cp("barras", (.0322, .0095, .030), X, .008, .5, sep=.0002) + cp("rasponazo_0", (0, .0445, L - .0001), Z, .006, 1, sep=.00012)
    return [pieza(id, O, ao=.02)]

def rueda_reaccion_m():
    id = "rueda_reaccion_m"; D, L = medidas(id); R = D / 2; O = []; h = .036
    for s in (0, 1): k = 1 - 2 * s; z = lambda q: L * s + k * q; P = [(R - .075, z(0)), (R, z(0)), (R, z(h)), (R - .010, z(h)), (R - .012, z(.010)), (R - .075, z(.010)), (R - .075, z(0))]; m = ["aluminio", "librea", "aluminio", "aluminio", "aluminio", "aluminio"]; O += Zc([torno("ar", P if s == 0 else P[::-1], m if s == 0 else m[::-1], 48, suave=25), tornillos((0, 0, z(.010)), Z * k, R - .034, 24, .0065, raros=(4 + s * 9,), faltan=(15,) if s else ()), remaches(corona(R, z(h * .55), 32), .005, "aluminio", raros=(20,))], s)
    for k in range(8):  # parantes con cartelas; entre dos hay un paño cerrado
        g = 45 * k + 22.5; u = pol(1, g); O += Zl(bloque(pol(R - .022, g, L / 2), (.022, .05, L - .02), "librea" if k % 2 else "aluminio", u), .01, L - .01) + Zc([fila_tornillos([pol(R - .011, g, z) + pol(s * .014, g + 90) for s in (-1, 1)], u, .0055, h=.003) for z in (.048,)], 0) + Zc([fila_tornillos([pol(R - .011, g, L - .048) + pol(s * .014, g + 90) for s in (-1, 1)], u, .0055, h=.003, raros=(k % 2,))], 1)
    # piso de panel alveolar y cuatro ruedas en piramide sobre soportes en cuña
    O += Zc([cil((0, 0, .010), Z, R - .07, .014, "aluminio_cepillado", 48), torno("bo", [(R - .069, .009), (R - .067, .025), (R - .080, .0255)], "aluminio", 48, suave=20)] + [tornillos((0, 0, .024), Z, R - .095, 20, .005, raros=(2,))], 0)
    for k in range(4):
        g = 90 * k + 45; u, v = pol(1, g), pol(1, g + 90); d = (u * .62 + Z * .785).normalized(); r = .152; c = pol(.225, g, .152) - d * .055; m, mt = (("aluminio_negro", "aluminio"), ("aluminio_negro", "aluminio"), ("pintura_blanca", "aluminio_oro"), ("aluminio_negro", "laton"))[k]; O += Zc(rueda_inercia(c, d, r, .125, m, mt, 32, 8, x=v), .1)
        for s in (-1, 1):  # soporte de chapa
            pf = [pol(.10, g, .024) + v * s * .085, pol(.375, g, .024) + v * s * .085]; n = placa("so", [(.09, .024), (.385, .024), (.385, .030), (.30, .044), (.12, .185), (.09, .185)], .006, "aluminio", "XZ", agujeros=[[(.145 + .026 * math.cos(TAU * i / 12), .075 + .026 * math.sin(TAU * i / 12)) for i in range(12)]]); poner(n, Matrix.Rotation(gr(g), 4, "Z") @ Matrix.Translation((0, s * .082, 0))); O += Zc([n, bloque((pf[0] + pf[1]) / 2 + v * s * .012 + Z * .003, (.27, .03, .006), "aluminio", u), fila_tornillos([mezcla(pf[0], pf[1], t) + v * s * .014 + Z * .006 for t in (.1, .5, .9)], Z, .006, raros=(k,) if s > 0 else ())], .1)
    # electronica al centro con mazo hacia cada rueda
    O += Zc(caja_e((0, 0, .075), (.15, .15, .10), "aluminio_negro", con=0) + [bloque((0, 0, .126), (.09, .06, .003), "etiqueta")] + [lista(conector(pol(.075, 90 * k + s, .055 + .03 * (s > 0)), pol(1, 90 * k), .011)) for k in range(4) for s in (-14, 14)], .1)
    for k in range(4): g = 90 * k; O += Zc(mazo([pol(.105, g - 8, .058), pol(.16, g - 4, .05), pol(.24, g + 4, .045), pol(.30, g + 10, .046), pol(.345, g + 20, .065)], .004, 3, ("plastico_negro", "plastico_blanco", "goma"), n=3, atar=3), .1)
    # paño cerrado con conector umbilical y calcomanias
    O += Zf(torno("pn", [(R - .008, h), (R - .008, L - h)], "librea", 6, zonas=[0, 1], ang=(gr(-22), gr(22))), lambda x, y, z: (z - h) / (L - 2 * h)) + Zf(torno("pn", [(R - .014, L - h), (R - .014, h)], "aluminio", 6, zonas=[1, 0], ang=(gr(-22), gr(22))), lambda x, y, z: (z - h) / (L - 2 * h))
    O += Zc([remaches([(pol(R - .008, a, z), pol(1, a)) for a in range(-20, 21, 8) for z in (.055, L - .055)], .004, "aluminio", faltan=(5,))] + [bloque(pol(R - .006, 8, L / 2), (.008, .12, .09), "aluminio", pol(1, 8), b=.001), fila_tornillos([pol(R - .002, 8, L / 2) + pol(y, 98, z) for y in (-.052, .052) for z in (-.037, .037)], X, .0045)] + conector(pol(R - .004, 5, L / 2), pol(1, 5), .016) + conector(pol(R - .004, 11, L / 2 + .012), pol(1, 11), .011), .5)
    O += cc("serie_4", R - .008, -12, L / 2 + .03, .038, .5, sep=.0015) + cc("no_tocar", R - .008, -12, L / 2 - .03, .022, .5, sep=.0015) + cp("placa_general", (0, 0, .1278), Z, .05, .1, sep=.0006) + cc("serie_1", R, 200, .018, .016, 0, sep=.0012) + cc("rasponazo_0", R, 100, L - .018, .022, 1, sep=.0012)
    return [pieza(id, O, ao=.16)]

def giroscopio_cmg():
    id = "giroscopio_cmg"; D, L = medidas(id); R = D / 2; O = []; h = .07; zc = L / 2
    for s in (0, 1): k = 1 - 2 * s; z = lambda q: L * s + k * q; P = [(R - .14, z(0)), (R, z(0)), (R, z(h)), (R - .018, z(h)), (R - .022, z(.018)), (R - .14, z(.018)), (R - .14, z(0))]; m = ["aluminio", "librea", "aluminio", "aluminio", "aluminio", "aluminio"]; O += Zc([torno("ar", P if s == 0 else P[::-1], m if s == 0 else m[::-1], 64, suave=25), tornillos((0, 0, z(.018)), Z * k, R - .07, 36, .011, raros=(6 + s * 13,), faltan=(20,) if s else ()), remaches(corona(R, z(h * .55), 48), .008, "aluminio", faltan=(11,), raros=(30,))], s)
    # estructura: parantes, diagonales y cruz inferior
    for k in range(4):
        g = 90 * k; u = pol(1, g); O += Zl([bloque(pol(R - .055, g + s, zc), (.06, .06, L - .036), "librea_mate", pol(1, g + s), b=.006) for s in (-7, 7)], .018, L - .018)
        for s in (-1, 1): O += Zl(barra("di", pol(R - .06, g + s * 10, .05), pol(R - .06, g + s * 40, L - .06), .024, "acero_estructura" if (k, s) != (2, 1) else "acero_rojo", 10), .05, L - .06)
        O += Zc([viga("vi", (0, 0, .045), pol(R - .10, g + 45, .045), .09, .05, "aluminio"), viga("vi", pol(.72, g + 45, .064) - pol(.52, g + 135), pol(.72, g + 45, .064) + pol(.52, g + 135), .05, .12, "aluminio"), bloque(pol(R - .06, g + 45, .05), (.1, .2, .06), "aluminio", pol(1, g + 45), b=.006)], 0) + Zc([bloque(pol(R - .06, g + 45, L - .05), (.1, .2, .06), "aluminio", pol(1, g + 45), b=.006), fila_tornillos([pol(R - .009, g + 45 + a, L - .05) for a in (-3, 3)], pol(1, g + 45), .012)], 1)
    # cuatro unidades: horquilla, aro cardanico con motor de torque y volante en carcasa esferica con ecuador abulonado
    for k, (inc, rot, mc) in enumerate(((20, 15, "pintura_blanca"), (-35, 60, "pintura_blanca"), (70, -20, "pintura_vieja"), (5, 100, "pintura_blanca"))):
        g = 90 * k + 45; u, v = pol(1, g), pol(1, g + 90); c = pol(.72, g, zc + .02); r = .335; G = []; rg = .40
        M = Matrix.Translation(c) @ Matrix((( v.x, u.x, 0, 0), (v.y, u.y, 0, 0), (v.z, u.z, 1, 0), (0, 0, 0, 1))) @ Matrix.Rotation(gr(inc), 4, "X")   # el aro gira sobre v (tangencial)
        aro_ = torno("ga", [(rg - .028, -.045), (rg + .022, -.045), (rg + .03, -.03), (rg + .03, .03), (rg + .022, .045), (rg - .028, .045), (rg - .028, -.045)], "pintura_gris" if k != 1 else "aluminio", 40, suave=25); T = M @ Matrix.Rotation(gr(rot), 4, "X"); G.append(poner(aro_, M))
        E = T @ Matrix.Rotation(gr(90), 4, "Y"); esf = torno("ec", [(0, -.30), (.09, -.298), (.10, -.27), (.20, -.262), (.27, -.19), (.318, -.10), (r - .005, -.03), (r + .022, -.028), (r + .022, .028), (r - .005, .03), (.318, .10), (.27, .19), (.20, .262), (.10, .27), (.09, .298), (0, .30)], ["aluminio_oro", "aluminio", mc, mc, mc, mc, "aluminio", "aluminio", "aluminio", mc, mc, mc, mc, "aluminio", "aluminio_oro"], 40, suave=30); G.append(poner(esf, T))
        G += [poner(tornillos((0, 0, .028), Z, r + .009, 24, .0075, raros=(5,)), T), poner(tornillos((0, 0, -.028), -Z, r + .009, 24, .0075), T), poner(tornillos((0, 0, .298), Z, .06, 8, .009), T)] + [poner(barrido([pol(.105, 45 * i, s * .268), pol(.2, 45 * i, s * .268), pol(.274, 45 * i, s * .195), pol(.325, 45 * i, s * .10), pol(r, 45 * i, s * .03)], [(.010, .012)] * 5, mc, lados=6, ref=lambda p: p), T) for i in range(8) for s in (-1, 1)]
        for s in (-1, 1): a = M @ Vector((s * (rg + .03), 0, 0)); e = (M.to_3x3() @ X) * s; G += [cil(a - e * .10, e, .05, .11, "aluminio", 16), cil(a, e, .085 if s > 0 else .07, .10 if s > 0 else .07, "aluminio_negro" if s > 0 else "aluminio", 24, .008), tornillos(a + e * (.10 if s > 0 else .07), e, .055, 8, .008, raros=(k,))] + (conector(a + e * .05 + u * -.08, -u, .016) if s > 0 else []) + [bloque(Vector((a.x, a.y, zc - .24)) + e * .035, (.075, .13, .52), "aluminio", e, b=.008), bloque(Vector((a.x, a.y, .085)) + e * .02, (.12, .18, .03), "aluminio", e), fila_tornillos([Vector((a.x, a.y, .10)) + e * x + u * y for x in (.075,) for y in (-.06, .06)], Z, .011)]
        O += Zc(G, 0); q = M @ Vector((rg + .10, 0, 0)); O += Zc(cable([q + Z * -.02 - u * .10, q - u * .2 - Z * .12, pol(.36, g + 24, .24), pol(.18, g + 10, .16)], .013, "plastico_negro", 7), 0)
    O += Zc(caja_e((0, 0, .17), (.3, .3, .2), "pintura_gris_osc", con=0) + [lista(conector(pol(.15, 90 * k, .17) + pol(y, 90 * k + 90), pol(1, 90 * k), .02)) for k in range(4) for y in (-.07, .07)] + [bloque((0, 0, .271), (.2, .14, .003), "etiqueta")], 0)
    O += cp("alto_voltaje", (0, 0, .273), Z, .12, 0, sep=.001) + cc("serie_9", R, 90, L - h / 2, .045, 1, sep=.002) + cc("max_carga", R, -30, h / 2, .05, 0, sep=.002) + cc("rasponazo_1", R, 20, h / 2, .05, 0, sep=.002) + cc("saltado_1", R, 160, L - h / 2, .06, 1, sep=.002)
    return [pieza(id, O, ao=.35)]

# ================================================================ control: propulsores chicos
def toberita(p, d, re, rt, Ln, m="inconel", mi="hollin", labio_="titanio_quemado", rc=None, lc=None, mc="inox_usado", lados=24, garganta="cobre", brida_=0):
    """Tobera chica con camara: p = centro de la salida, d = hacia donde sale el gas. Devuelve objetos; la camara termina en p - d*(Ln+lc*1.2)."""
    p, d = Vector(p), Vector(d).normalized(); rc = rc or rt * 1.9; lc = lc or rt * 4.5; e = max(re * .045, .0004); pf = [(rt + (re - rt) * (1 - t) ** .62, Ln * t) for t in (0, .12, .28, .48, .7, .88, 1)]
    O = [tp(p, -d, pf, [mi, mi, mi, mi, garganta, garganta], lados, 60)]; O[0].data.flip_normals()
    ext = [(r + e, z) for r, z in pf]; O.append(tp(p, -d, [(re, 0)] + ext[:-1] + [(rt + e * 1.6, Ln), (rc * .9, Ln + rt * 1.1), (rc, Ln + rt * 1.8), (rc, Ln + lc)], [labio_, labio_] + [m] * 5 + [mc] * 3, lados, 50)); O.append(tp(p, -d, [(rt, Ln), (rt * 1.02, Ln * 1.05), (0, Ln * 1.05)], "hollin", 12)); O[-1].data.flip_normals()
    if brida_: O += brida(p - d * (Ln + lc * .92), d, rc, brida_, "inox_usado", R=rc * 1.55, e=rc * .13)
    return O
def tob(i, p, d, s): return (f"tob{i}", tuple(p), q_eje(d), s)

def zonas_rcs(O, zc=0.0, fijas=2):
    """Los propulsores no se deforman: la placa base (O[0]) y sus tornillos (O[1]) acompañan al largo; el racimo entero viaja en el centro."""
    Zf(O[0], lambda x, y, z: float(z > zc)); v = max(abs(q.co.z - zc) for q in O[1].data.vertices); Zq(O[1], lambda x, y, z: 1.0 if z - zc > .4 * v else (0.0 if z - zc < -.4 * v else .5)); Zc(O[fijas:], .5)

def rcs_frio():
    id = "rcs_frio"; D, L = medidas(id); H = L / 2; O = []; T = []
    # base atornillada y bloque colector mecanizado con las tres toberas a la vista
    O += [placa("ba", rr(H, H, .035), .012, "librea", "YZ"), fila_tornillos([(.006, y, z) for y in (-.105, 0, .105) for z in (-.105, .105)] + [(.006, s * .108, 0) for s in (-1, 1)], X, .0062, raros=(2,))]
    O.append(piel([[(x, y, z) for y, z in rr(w, h, .012)] for x, w, h in ((.004, .058, .075), (.010, .052, .069), (.074, .047, .062), (.079, .042, .057))], ["aluminio"] * 3, (False, True), 30)); O.append(fila_tornillos([(.079, y, z) for y in (-.034, .034) for z in (-.049, .049)], X, .0045, raros=(1,)))
    for i, (d, p, r) in enumerate(((Y, (.052, .121, .020), .0235), (-Y, (.052, -.121, .020), .0235), (X, (.142, 0, .018), .0235))):
        O += toberita(p, d, r, .0055, .040, "aluminio_cepillado", "aluminio", "inox_usado", .0125, .020, "aluminio_negro" if i != 1 else "aluminio_oro", 24, "aluminio"); T.append(tob(i, p, d, r * 2)); c = Vector(p) - Vector(d) * .058; O += [hexa(c, d, .0165, .009, "acero")]
    # electrovalvulas de cada tobera, transductor, linea de nitrogeno escarchada
    for y, m in ((-.026, "aluminio_negro"), (0, "aluminio_negro"), (.026, "aluminio")): O += [cil((.045, y, -.058), -Z, .0105, .034, m, 16, .001), cil((.045, y, -.092), -Z, .0065, .006, "acero", 8), bloque((.045, y, -.066), (.024, .022, .006), "acero")] + cable([(.045, y, -.097), (.043, y * .9, -.107), (.022, y * .8, -.112), (.004, y * .7, -.116)], .0022, ("plastico_rojo", "plastico_negro", "plastico_azul")[int(y / .026) + 1], 6, 4)
    O += cano([(-.004, .086, -.07), (.030, .086, -.07), (.030, .055, -.045), (.030, .040, -.045)], .0085, "inox_pulido", 10, sold=False) + racor((.030, .066, -.054), (0, -.8, .65), .0085)[:1] + sensor((.055, -.047, -.03), -Y, .0055) + brida((.0085, .086, -.07), X, .0085, 4, R=.02, e=.0025, lados=16)
    k = redondo([(-.004, .086, -.07), (.030, .086, -.07), (.030, .055, -.045)], .016)[0]; O.append(vendaje(k, .45, .8, .0088, "cinta_plata", 10)); zonas_rcs(O)
    O += cp("n2", (.0062, -.078, .070), X, .034, .78, sep=.0004) + cp("gas_comprimido", (.0062, .080, .072), X, .034, .78, sep=.0004) + cp("serie_1", (.0795, 0, -.030), X, .0125, .5, sep=.0004) + cp("rasponazo_1", (.0062, -.085, -.055), X, .018, .28, sep=.0004) + cp("saltado_0", (.0062, .100, .02), X, .035, .6, sep=.0004)
    return [pieza(id, O, T, ao=.06)]

def rcs_cuadruple():
    id = "rcs_cuadruple"; D, L = medidas(id); H = L / 2; O = []; T = []
    # panel de montaje con manta termica y pedestal central en tronco de piramide
    O += [placa("ba", rr(H, H, .05), .014, "librea", "YZ"), fila_tornillos([(.007, H * .9 * math.cos(gr(a)) * (1.0 if a % 90 == 0 else 1.28), H * .9 * math.sin(gr(a)) * (1.0 if a % 90 == 0 else 1.28)) for a in range(0, 360, 45)], X, .0085, raros=(3,), faltan=(6,))]
    O.append(piel([[(x, y, z) for y, z in rr(w, w, e)] for x, w, e in ((.004, .118, .02), (.012, .112, .02), (.078, .075, .015), (.132, .062, .012), (.139, .054, .010))], ["aluminio", "mli_oro", "pintura_blanca", "aluminio"], (False, True), 30)); O.append(remaches([((.010, s * .114, v), (1, .5 * s, 0)) for s in (-1, 1) for v in (-.08, 0, .08)] + [((.010, v, s * .114), (1, 0, .5 * s)) for s in (-1, 1) for v in (-.08, 0, .08)], .006, "plastico_blanco"))
    for i, (d0, m) in enumerate(((Z, "niobio"), (-Z, "niobio"), (Y, "niobio"), (-Y, "tobera_negra"))):
        d = (d0 + X * .16).normalized(); p = X * .112 + d * .238; O += toberita(p, d, .057, .0125, .118, m, "hollin", "titanio_quemado", .024, .038, "inox_usado", 28, "niobio", 8); T.append(tob(i, p, d, .114)); c = p - d * .162; w = X.cross(d0)
        # cabezal inyector: valvulas gemelas de combustible y oxidante, linea y calefactor
        O += [cil(c + w * s * .018 + X * .012, -d, .0115, .034, "aluminio_oro" if s > 0 else "aluminio", 12, .001) for s in (-1, 1)] + [bloque(c + d * .004, (.052, .062, .012), "acero", w, d, .002)] + [barra("sp", c + d * .02 + w * s * .03 - X * .005, X * .055 + d0 * .085 + w * s * .035, .0045, "acero", 6) for s in (-1, 1)]
        O += [q for s, mm in ((-1, "inox_pulido"), (1, "cobre")) for q in linea([c + w * s * .018 + X * .024 - d * .012, c + w * s * .018 + X * .042 - d * .012, X * .150 + w * s * .018 + d0 * .034, X * .139 + w * s * .014 + d0 * .030], .0036, mm, 6, 2.5, 2)[:1]]
    O += [bloque((.143, 0, 0), (.012, .05, .05), "aluminio", b=.002), fila_tornillos([(.149, y, z) for y in (-.018, .018) for z in (-.018, .018)], X, .0036)] + sensor((.149, 0, 0), X, .0045) + cable([(.139, .045, .045), (.10, .098, .098), (.03, .128, .128), (.006, .135, .150)], .0045, "plastico_negro", 6) + cable([(.139, -.045, .045), (.10, -.098, .098), (.03, -.128, .128), (.006, -.135, .150)], .0045, "goma", 6)
    zonas_rcs(O); O += cp("hipergolico", (.0072, -.150, -.158), X, .030, .12, sep=.0008) + cp("corrosivo", (.0072, .150, -.150), X, .058, .14, sep=.0008) + cp("serie_0", (.0072, .140, .182), X, .016, .93, sep=.0008) + cp("quemadura_0", (.0072, 0, .186), X, .05, .9, ancho=.10, sep=.0006) + cp("quemadura_1", (.0072, 0, -.186), X, .05, .1, ancho=.10, sep=.0006) + cp("rasponazo_1", (.0072, .185, .06), X, .03, .64, giro=1.4, sep=.0008)
    return [pieza(id, O, T, ao=.1)]

def rcs_hidracina():
    id = "rcs_hidracina"; D, L = medidas(id); H = L / 2; O = []; T = []
    # placa base, escuadras de titanio y cuatro propulsores con lecho catalitico envuelto en calefactor
    O += [placa("ba", rr(H, H, .02), .008, "librea", "YZ"), fila_tornillos([(.004, sy * .086, sz * .086) for sy in (-1, 1) for sz in (-1, 1)] + [(.004, 0, s * .088) for s in (-1, 1)], X, .0052, raros=(1,))]
    O += [placa("mt", rr(.066, .066, .012), .003, "mli_oro", "YZ")]; mover(O[-1], (.0055, 0, 0)); O += [bloque((.030, 0, 0), (.05, .034, .034), "titanio", b=.002), fila_tornillos([(.055, y, z) for y in (-.011, .011) for z in (-.011, .011)], X, .0028)]
    for i, d0 in enumerate((Y, -Y, Z, -Z)):
        d = (d0 + X * .42).normalized(); p = X * .030 + d * .098; r = .0165; O += toberita(p, d, r, .0032, .031, "inconel", "hollin", "titanio_quemado", .0075, .010, "inconel", 20, "inconel"); T.append(tob(i, p, d, r * 2)); c = p - d * .040; w = d.cross(X).normalized()
        O += [cil(c, -d, .0112, .024, "cinta_plata" if i != 2 else "cobre", 16, .0012), tp(c - d * .003, -d, [(.0112, 0), (.0124, .001), (.0112, .002), (.0112, .008), (.0124, .009), (.0112, .010), (.0112, .016), (.0124, .017), (.0112, .018)], "laton", 14), cil(c - d * .024, -d, .0165, .003, "inox_usado", 18), tornillos(c - d * .024, d, .0135, 6, .0018)] + [barra("st", c - d * .0255 + w * s * .011, c - d * .0255 + w * s * .011 - d * .018, .0016, "titanio", 6) for s in (-1, 1)]
        O += cable([c - d * .012 + w * .0115, c + w * .020 - d * .02, X * .02 + w * .026 + d0 * .034, X * .008 + w * .035 + d0 * .045], .0011, ("plastico_blanco", "plastico_rojo", "plastico_blanco", "plastico_amarillo")[i], 5, 4) + linea([c - d * .046, X * .030 + d0 * .030 + X * .012, X * .030 + d0 * .016 + X * .012], .0019, "inox_pulido", 6, 2, 2, False)
    O += [cil((.055, 0, 0), X, .009, .022, "aluminio_oro", 16, .001), cil((.077, 0, 0), X, .0055, .006, "acero", 8)] + conector((.066, .008, 0), Y, .0036) + cano([(-.002, .056, -.056), (.018, .056, -.056), (.018, .012, -.018)], .0032, "inox_pulido", 8, sold=False) + racor((.0045, .056, -.056), X, .0032) + caja_e((.012, -.060, .058), (.030, .024, .014), "aluminio_negro", (0, 0, 1), (1, 0, 0), 1)
    zonas_rcs(O); O += cp("corrosivo", (.0045, .068, .060), X, .026, .8, sep=.0004) + cp("hipergolico", (.0045, -.062, -.068), X, .012, .15, sep=.0004) + cp("serie_8", (.0045, .050, -.088), X, .008, .05, sep=.0004) + cp("quemadura_0", (.0073, 0, .052), X, .022, .76, sep=.0004) + cp("rasponazo_2", (.0045, -.088, .02), X, .010, .6, giro=1.5, sep=.0004)
    return [pieza(id, O, T, ao=.05)]

def rcs_metano():
    id = "rcs_metano"; D, L = medidas(id); H = L / 2; O = []; T = []
    # barquilla facetada de acero inoxidable: dos toberas tangenciales y una hacia afuera, con collares abulonados
    c = lambda x, w, z0, z1, e: [(x, y, z + (z0 + z1) / 2) for y, z in rr(w, (z1 - z0) / 2, e, 4)]; O.append(piel([c(-.02, .385, -.30, .385, .10), c(.02, .385, -.30, .385, .10), c(.20, .285, -.215, .295, .08), c(.245, .245, -.178, .255, .07), c(.255, .220, -.155, .232, .06)], ["inox_usado"] + ["librea_inox"] * 3, (True, True), 32)); casco = O[0]
    O += [placa("pi", [(y, z + .02) for y, z in rr(H, .378, .11, 4)], .014, "inox_usado", "YZ")]; PB = [(.007, s * .372, z) for s in (-1, 1) for z in (-.22, -.12, -.02, .08, .18, .28)] + [(.007, y, z) for y in (-.24, -.12, 0, .12, .24) for z in (-.337, .383)]; O.append(fila_tornillos(PB, X, .0095, raros=(3, 14), faltan=(8,)))
    n = (.62, .785)  # normal de los costados inclinados
    for i, (d0, p, r) in enumerate(((Y, (.150, .405, .05), .10), (-Y, (.150, -.405, .05), .10), (X, (.400, 0, .05), .105))):
        d = Vector(d0); k = .15; booleana(casco, cil(Vector(p) - d * .29, d, r * 1.25, .5, "hollin", 24)); O += [tp(Vector(p) - d * k, d, [(r * 1.42, -.10), (r * 1.42, .050), (r * 1.36, .058), (r * 1.17, .058), (r * 1.17, -.02)], ["librea_inox", "inox_usado", "titanio_quemado", "hollin"], 32, 25), tornillos(Vector(p) - d * (k - .058), d, r * 1.275, 12, .008, raros=(i * 4,), faltan=(5,) if i == 1 else ())]; O += toberita(p, d, r, .046, .165, "inconel", "tobera_cobre", "titanio_quemado", .075, .10, "inox_usado", 32, "cobre"); T.append(tob(i, p, d, r * 2)); O.append(tp(Vector(p) - d * .035, d, [(r * .98, -.012), (r * 1.12, -.008), (r * 1.12, .008), (r * 1.02, .012)], "inox_usado", 32, 25))
    sombreado(casco, 32)
    # lineas aisladas de metano y oxigeno que entran por abajo
    for s, m, mm in ((-1, "espuma_blanca", "inox_usado"), (1, "cinta_plata", "cobre")):
        P = [(-.03, s * .14, -.355), (.075, s * .14, -.355), (.075, s * .14, -.20)]; O += cano(P, .024, mm, 14, sold=False); Q = redondo(P, .048)[0]; O += [tubo("af", tramo(Q, .16, .72), .034, m, 14)] + brida((.012, s * .14, -.355), X, .024, 6, R=.043, e=.006, lados=18) + brida((.075, s * .14, -.292), Z, .024, 6, R=.043, e=.006, lados=18)
    # encendedores y sensor con mazo corto en caño corrugado, tapa de servicio sobre la cara de arriba y punto de izaje
    for y, a in ((.125, .17), (-.125, .17)): O += [cil((.255, y, a), X, .016, .04, "laton", 12), hexa((.255, y, a), X, .023, .012, "acero")] + cable([(.295, y, a), (.312, y, a + .012), (.300, y * 1.05, a + .062), (.256, y * 1.1, a + .083), (.215, y * 1.12, a + .098), (.208, y * 1.12, a + .092)], .0065, "goma", 7)
    v = Vector((.18, 0, -.090)).normalized(); w = Vector((.090, 0, .18)).normalized(); q = Vector((.115, 0, .3375)); O += [bloque(q, (.10, .24, .012), "inox_usado", v, w, b=.003), fila_tornillos([q + v * a + Y * b + w * .006 for a in (-.038, .038) for b in (-.105, 0, .105)], w, .007, raros=(1,))] + orejas(q + v * .0 + Y * .19, Y, w, .05, .04, .010, .02, "acero")
    # estirado: toberas y encendedores rigidos en el centro, la barquilla se alarga arriba y abajo de los agujeros
    en_ = lambda d, r: .98 * r < d < 1.012 * r; O = lista(O); Zf(casco, lambda x, y, z: .5 if en_(math.hypot(x - .15, z - .05), .125) and abs(y) > .1 or en_(math.hypot(y, z - .05), .13125) and x > .1 else float(z > .05)); Zf(O[1], lambda x, y, z: float(z > .02)); Zq(O[2], lambda x, y, z: min(1, max(0, (z + .22) / .50)))
    for o in O[3:]: h = sum(v.co.z for v in o.data.vertices) / len(o.data.vertices); Zc(o, 0 if h < -.15 else (1 if h > .3 else .5))
    O += cp("cuidado_caliente", (.255, 0, -.105), X, .034, .35, sep=.0015) + cp("ch4", (.110, .335, -.135), (.55, 1, 0), .042, .3, sep=.0035) + cp("lox", (.110, -.335, -.135), (.55, -1, 0), .042, .3, sep=.0035) + cp("hollin_0", (.110, .335, .215), (.55, 1, 0), .10, .8, sep=.0035) + cp("quemadura_0", (.110, -.335, .225), (.55, -1, 0), .11, .8, sep=.0035) + cp("inflamable", (.255, .135, -.09), X, .055, .35, sep=.0015) + cp("rasponazo_1", (.255, -.12, -.09), X, .035, .35, sep=.0015)
    return [pieza(id, O, T, ao=.18)]

# ================================================================ control: superficies
zl_ = lambda L: (lambda x, y, z: min(1.0, max(0.0, z / L + .5)))
def recta_poligono(P, n, c):
    """Recorta la recta n·p = c contra un poligono convexo antihorario; devuelve (s0, s1) sobre t = (-n.y, n.x)."""
    t = (-n[1], n[0]); a, b = -1e9, 1e9
    for i in range(len(P)):
        p, q = P[i], P[(i + 1) % len(P)]; m = (q[1] - p[1], p[0] - q[0]); den = m[0] * t[0] + m[1] * t[1]; num = m[0] * (p[0] - n[0] * c) + m[1] * (p[1] - n[1] * c)
        if abs(den) < 1e-9:
            if num < 0: return None
        elif den > 0: b = min(b, num / den)
        else: a = max(a, num / den)
    return (a, b) if b - a > 1e-6 else None

def panel_rejilla(P, paso, esp, alto, be, m, mb, mf, fest=0.0, fila_=.02, off=0.0, otras=(), nivel=0):
    """Rejilla de vuelo: marco sobre el poligono P (convexo, antihorario, plano XY) y celdas en diagonal con filos agudos.
    m = alma, mb = borde de ataque (abajo: la etapa cae de cola), mf = marco. fest: cuanto se angosta la chapa entre cruces (borde festoneado). nivel 1 y 2 = versiones livianas para lejos."""
    k = math.sqrt(.5); O = []; h = alto / 2; toca = []; cen = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)); vs, fs, ms = [], [], []; cuenta = 0
    def tira(pts):
        """pts = [(x, y, factor de alto)] : chapa con seccion de cuchilla."""
        if nivel == 2: pts = [pts[0], pts[-1]]
        nonlocal vs, fs, ms, cuenta
        t = Vector((pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])).normalized(); n = (-t.y, t.x); b = len(vs); mm = otras[cuenta] if cuenta in otras else m
        for x, y, q in pts:
            for u, w in (((0, -h * q), (esp / 2, -h * q + fila_), (esp / 2, h * q - fila_ * .7), (0, h * q), (-esp / 2, h * q - fila_ * .7), (-esp / 2, -h * q + fila_)) if not nivel else ((-esp / 2, -h * q), (esp / 2, -h * q), (esp / 2, h * q), (-esp / 2, h * q))): vs.append((x + n[0] * u, y + n[1] * u, w))
        e = 4 if nivel else 6
        for i in range(len(pts) - 1):
            for j in range(e): fs.append((b + i * e + j, b + (i + 1) * e + j, b + (i + 1) * e + (j + 1) % e, b + i * e + (j + 1) % e)); ms.append(mb if j in ((0,) if nivel else (0, 5)) else mm)
        cuenta += 1
    for fam, n in enumerate(((k, k), (k, -k))):
        t = (-n[1], n[0]); s_ = -1 if fam == 0 else 1; cs = [n[0] * p[0] + n[1] * p[1] for p in P]; c0 = n[0] * cen[0] + n[1] * cen[1]
        for i in range(math.floor((min(cs) - c0) / paso) - 1, math.ceil((max(cs) - c0) / paso) + 2):
            c = c0 + (i + .5 + off) * paso; r = recta_poligono(P, n, c)
            if not r or r[1] - r[0] < esp * 3: continue
            o = (k, -k) if fam == 0 else (k, k); co = o[0] * cen[0] + o[1] * cen[1]; den = o[0] * t[0] + o[1] * t[1]; base = o[0] * n[0] * c + o[1] * n[1] * c
            X_ = sorted((co + (j + .5 + off) * paso - base) / den for j in range(-40, 41)); X_ = [x for x in X_ if r[0] + esp < x < r[1] - esp]; S = [r[0]] + X_ + [r[1]]; pts = []
            for a, b in zip(S, S[1:]): pts += [(a, 1), ((a + b) / 2, 1 - fest * min(1, (b - a) / paso))]
            pts.append((S[-1], 1)); tira([(n[0] * c + t[0] * s, n[1] * c + t[1] * s, q) for s, q in pts]); toca += [(n[0] * c + t[0] * r[e], n[1] * c + t[1] * r[e]) for e in (0, 1)]
    O.append(obj("re", vs, fs, ms, suave=25))
    # marco: recorre el perimetro pasando por cada toque de celda
    F = []
    for i in range(len(P)):
        p, q = Vector(P[i]), Vector(P[(i + 1) % len(P)]); l = (q - p).length; u = (q - p) / l; T = [] if nivel == 2 else sorted({round((Vector(x) - p).dot(u), 4) for x in toca if abs((Vector(x) - p).cross(u)) < 1e-4 and .02 < (Vector(x) - p).dot(u) < l - .02}); T = [0.0] + T + [l]
        n0 = Vector((u.y, -u.x)); pv = Vector(P[i - 1]); w = (p - pv).normalized(); n1 = Vector((w.y, -w.x)); mi = (n0 + n1) / (1 + n0.dot(n1))
        for j, (a, b) in enumerate(zip(T, T[1:])):
            F.append((p + u * a, mi if j == 0 else n0, 1.0))
            if fest > 0 and nivel < 2 and b - a > paso * .4: F.append((p + u * (a + b) / 2, n0, 1 - fest * .9))
    vs, fs, ms = [], [], []; sec = [(-.5, -h + fila_ * .8), (.0, -h), (.5, -h + fila_ * .8), (.5, h - fila_ * .5), (.0, h), (-.5, h - fila_ * .5)]; N = len(F)
    for p, n, q in F:
        for u, w in sec: vs.append((p.x + n.x * u * be, p.y + n.y * u * be, w * q))
    for i in range(N):
        for j in range(6): i2 = (i + 1) % N; fs.append((i * 6 + j, i2 * 6 + j, i2 * 6 + (j + 1) % 6, i * 6 + (j + 1) % 6)); ms.append(mb if j in (0, 1) else mf)
    f = obj("rm", vs, fs, ms, suave=25); f.name = "fr"; O.append(f)
    for q in O: arreglar_normales(q); caja_uv(q); sombreado(q, 25)
    return O

def _base_rejilla(id, xb, w, h, m, titanio=False):
    """Barquilla fija de una aleta de rejilla: carenado pintable, eje, dos cilindros hidraulicos y su manguera."""
    L = medidas(id)[1]; O = []; k = w / .5; H = h / 2
    O.append(placa("ba", rr(w * .62, H * 1.08, .07 * k), .014 * k, "aluminio", "YZ")); O.append(fila_tornillos([(.007 * k, s * w * .565, z) for s in (-1, 1) for z in (-H * .8, -H * .4, 0, H * .4, H * .8)] + [(.007 * k, y, s * H * .98) for s in (-1, 1) for y in (-w * .32, 0, w * .32)], X, .0115 * k, raros=(2, 11), faltan=(7,)))
    c = lambda x, a, b, e: [(x, y, z) for y, z in rr(a, b, e, 4)]; O.append(piel([c(-.03 * k, w * .5, H * .93, .09 * k), c(.02 * k, w * .5, H * .93, .09 * k), c(xb * .62, w * .43, H * .80, .08 * k), c(xb * .80, w * .37, H * .70, .07 * k), c(xb * .83, w * .34, H * .66, .06 * k)], ["librea"] * 4, (False, True), 40))
    # muñon: collar de cojinete, eje y horquilla fija
    O += [tp((xb * .78, 0, 0), X, [(.135 * k, 0), (.135 * k, xb * .12), (.12 * k, xb * .16), (.085 * k, xb * .16), (.085 * k, xb * .02)], ["acero", "acero", "inox_usado", "hollin"], 32, 25), tornillos((xb * .94, 0, 0), X, .103 * k, 10, .009 * k, raros=(3,)), cil((xb * .7, 0, 0), X, .066 * k, xb * .34, "inox_pulido", 24, .004)]
    for s in (-1, 1):  # cilindros hidraulicos verticales a los costados
        a, b = Vector((xb * .52, s * w * .56, -H * .78)), Vector((xb * .60, s * w * .56, H * .50)); C, S = actuador(a, b, .038 * k, .60, .3, "aluminio_negro" if s > 0 else "aluminio", "inox_pulido", X, lado=(0, s, 0)); O += C + S
        for z in (-H * .78, H * .50): O.append(bloque((xb * .30, s * w * .555, z), (xb * .62, .05 * k, .075 * k), "acero", b=.004 * k))
        O += manguera([(xb * .55, s * w * .70, -H * .2), (xb * .62, s * w * .78, -H * .55), (xb * .3, s * w * .70, -H * .95), (.0, s * w * .60, -H * 1.0)], .011 * k, "goma", 8, 4, mr="acero")
    n = Vector((.9, 0, .44)).normalized(); O += [bloque((xb * .835, s * w * .22, H * .42), (.006, w * .16, H * .3), "pintura_vieja" if s > 0 else "librea") for s in (-1, 1)] + [fila_tornillos([(xb * .835 + .003, s_ * w * .22 + y * w * .068, H * .42 + z * H * .125) for s_ in (-1, 1) for y in (-1, 1) for z in (-1, 1)], X, .0055 * k, h=.003)]
    zf = lambda x, y, z: 0; Zf(O, zf); O += cp("peligro", (xb * .83, 0, -H * .47), X, .055 * k, 0, sep=.002) + cp("no_pisar", (xb * .72, 0, H * .755), (.6, 0, 1), .045 * k, 0, sep=.012) + cp("oxido_chorreado_0", (xb * .83, -w * .13, -H * .40), X, .14 * k, 0, sep=.0015)
    return O

def rejilla_aluminio():
    id = "rejilla_aluminio"; D, L = medidas(id); W = D; xb = .16; Lp = L - xb; a = W / 2 - .012; zx = lambda x, y, z: min(1, max(0, x / Lp)); e = Lp - .012
    F = _base_rejilla(id, xb, .44, .56, "aluminio"); P = [(.20, -.17), (.42, -a), (e, -a), (e, a), (.42, a), (.20, .17)]
    M = panel_rejilla(P, .148, .007, .17, .024, "aluminio", "hollin", "librea", 0.0, .012, otras={5: "pintura_vieja", 14: "imprimacion"})
    # raiz: cubo, brazos y cartelas abulonadas del armado de chapa; cantoneras en las esquinas
    M += [tp((0, 0, 0), X, [(.060, 0), (.060, .02), (.10, .025), (.10, .07), (.070, .085), (.060, .22)], ["inox_usado", "acero", "acero", "aluminio", "aluminio"], 28, 25), tornillos((.07, 0, 0), X, .083, 10, .0085, raros=(4,)), bloque((.205, 0, 0), (.02, .36, .17), "aluminio")]
    for s in (-1, 1): M += [placa("ca", [(.07, 0), (.215, 0), (.215, .165), (.19, .165)] if s > 0 else [(.07, 0), (.19, -.165), (.215, -.165), (.215, 0)], .012, "aluminio", "XY")]; M += [copia(M[-1])]; mover(M[-1], (0, 0, .06)); mover(M[-2], (0, 0, -.06))
    for x, y, g in ((e, a, 45), (e, -a, -45), (.42, a, 112), (.42, -a, -112)): u = pol(1, g); q = Vector((x, y, 0)) + u * .012 * (1.4 if abs(g) == 45 else 1.0); M += [bloque(q + u * .003, (.006, .07 if abs(g) == 45 else .09, .11), "aluminio" if g != -45 else "acero", u)] + [fila_tornillos([q + u * .006 + pol(t, g + 90, z) for t in ((-.02, .02) if abs(g) == 45 else (-.03, .03)) for z in (-.035, .035)], u, .0065, "acero_oscuro", raros=(1,) if g == 45 else ())]
    M += [remaches([((x, s * (a + .0122), z), (0, s, 0)) for x in (.52, .62, .72, .82, .92, 1.02) for z in (-.05, .05) for s in (-1, 1)] + [((e + .0122, y, z), X) for y in (-.45, -.3, -.15, 0, .15, .3, .45) for z in (-.05, .05)], .0065, "aluminio", faltan=(9, 30), raros=(16,))]
    M += cp("serie_3", (.77, a + .0125, 0), Y, .05, 0, sep=.0012) + cp("no_pisar", (.77, -a - .0125, 0), -Y, .06, 0, sep=.0012) + cp("hollin_1", (e + .0125, -.2, 0), X, .14, 0, sep=.0012) + cp("rasponazo_1", (e + .0125, .22, .01), X, .05, 0, sep=.0012); Zf(M, zx)
    return [pieza(id, F, [("rejilla", (xb, 0, 0))], ao=.18, largo=0), sub(id, "rejilla", M, .16, Lp, eje="x")]

def rejilla_titanio():
    id = "rejilla_titanio"; D, L = medidas(id); W = D; xb = .22; Lp = L - xb; a = W / 2 - .017; zx = lambda x, y, z: min(1, max(0, x / Lp)); e = Lp - .017
    F = _base_rejilla(id, xb, .58, .74, "acero", True); P = [(.24, -.20), (.47, -a), (e - .10, -a), (e, -a + .10), (e, a - .10), (e - .10, a), (.47, a), (.24, .20)]
    # fundida de una pieza: marco festoneado, filos vivos y azulados por la reentrada
    M = panel_rejilla(P, .19, .013, .24, .034, "titanio", "titanio_quemado", "titanio", .26, .024); N = [panel_rejilla(P, .19, .013, .24, .034, "titanio", "titanio_quemado", "titanio", .26, .024, nivel=i) for i in (1, 2)]
    M += [tp((0, 0, 0), X, [(.085, 0), (.085, .025), (.135, .032), (.135, .08), (.115, .10), (.105, .26)], ["inox_usado", "titanio", "titanio", "titanio", "titanio"], 32, 40), tornillos((.08, 0, 0), X, .110, 12, .0105, raros=(7,), faltan=(2,))]
    for s in (-1, 1):  # brazos fundidos hasta el marco
        M += [barrido([(.09, s * .045, 0), (.17, s * .10, 0), (.27, s * .185, 0)], [(.030, .085), (.024, .092), (.018, .10)], "titanio", ref=lambda p: Vector((1, 0, 0)), lados=12, tapas=True), barrido([(.12, 0, s * .07), (.20, 0, s * .085), (.26, 0, s * .09)], [(.016, .10), (.014, .13), (.012, .19)], "titanio", ref=lambda p: Z, lados=10, tapas=True)]
    M += [bloque((.255, 0, 0), (.034, .40, .2), "titanio", b=.006)]; N[0] += [copia(o) for o in M[2:] if len(o.data.polygons) > 20]; N[1] += [cil((0, 0, 0), X, .12, .26, "titanio", 10), bloque((.24, 0, 0), (.05, .40, .2), "titanio")]; N = [unir(lista(Zf(n, zx)), f"n{i}") for i, n in enumerate(N)]
    M += cp("serie_2", (.95, a + .0175, .01), Y, .055, 0, sep=.0014) + cp("quemadura_0", (.72, a + .0175, 0), Y, .15, 0, sep=.0012) + cp("quemadura_1", (1.2, -a - .0175, 0), -Y, .14, 0, sep=.0012) + cp("hollin_0", (e + .0175, .3, 0), X, .17, 0, sep=.0012) + cp("rasponazo_0", (e + .0175, -.25, .01), X, .07, 0, sep=.0012); Zf(M, zx)
    p = sub(id, "rejilla", M, .22, Lp, eje="x"); p.lod_obj = N; return [pieza(id, F, [("rejilla", (xb, 0, 0))], ao=.24, largo=0), p]

def alabe(xs, sec, m, tapas=(False, True), suave=1.6, mt=None):
    """Ala por secciones a lo largo de X: sec(x) -> contorno cerrado [(z, y)]; m = material por tramo del contorno, o funcion m(k, i)."""
    S = [[(x, y, z) for z, y in sec(x)] for x in xs]; n = len(S[0]); vs = [p for s in S for p in s]; fs, ms = [], []; f = m if callable(m) else (lambda k, i: m[k])
    for i in range(len(xs) - 1):
        for k in range(n): k2 = (k + 1) % n; fs.append((i * n + k, (i + 1) * n + k, (i + 1) * n + k2, i * n + k2)); ms.append(f(k, i))
    for t, i in zip(tapas, (0, len(xs) - 1)):
        if t: fs.append(tuple(range(i * n, i * n + n))); ms.append(mt or f(0, max(0, i - 1)))
    o = obj("al", vs, fs, ms, suave=suave); arreglar_normales(o); caja_uv(o); sombreado(o, suave); return o
def ysup(sec, x, z):
    """Semiespesor del ala en (x, z), interpolado sobre la cara +Y de la seccion."""
    P = [(zz, y) for zz, y in sec(x) if y > 0]; P.sort(); return float(np.interp(z, [p[0] for p in P], [p[1] for p in P]))
def zfl_(L, fl):
    """Zona de un ala en flecha: el borde de ataque conserva su angulo (la flecha depende de la envergadura) y solo se estira la cuerda."""
    return lambda x, y, z: min(1.0, max(0.0, (z + fl * max(0, x)) / L + .5))
def Zq(o, f, k=12):
    """Zona constante por grupo de k vertices (cada tornillo o remache viaja entero): f(x, y, z) del centro del grupo."""
    v = np.array([q.co for q in o.data.vertices]); c = v.reshape(-1, k, 3).mean(1); ignis_bl._attr(o.data, "zona", [f(*q) for q in c for _ in range(k)]); return o
def rem_ala(sec, L, pts, r, m="aluminio", faltan=(), raros=(), d=0.0, f=None):
    """Remaches en ambas caras, con zona propia."""
    return [Zq(remaches([((x, s * (ysup(sec, x, z) + d), z), (0, s, 0)) for x, z in pts], r, m, faltan=faltan if s > 0 else (), raros=raros if s < 0 else ()), f or zl_(L), 7) for s in (-1, 1)]
def raiz_ala(sec, L, z0, z1, alto, ancho, n, r, m="librea", raros=()):
    """Union a la etapa: filete carenado y ala abulonada a cada lado de la raiz."""
    O = []; f = zl_(L); N = 12; Zs = [mezcla(z0, z1, i / N) for i in range(N + 1)]; kk = lambda i: math.sin(math.pi * min(1, max(0, min(i, N - i) / 2.2)) / 2) if i not in (0, N) else .12
    for s in (-1, 1):
        S = [[(-.012, s * (ysup(sec, 0, z) + ancho * .62 * kk(i)), z), (.004, s * (ysup(sec, 0, z) + ancho * .60 * kk(i)), z), (alto * .10 * kk(i) + .004, s * (ysup(sec, 0, z) + ancho * .34 * kk(i)), z), (alto * .36 * kk(i) + .004, s * (ysup(sec, 0, z) + ancho * .11 * kk(i)), z), (alto * kk(i) + .004, s * (ysup(sec, min(alto, .3) * kk(i), z) + .0006), z)] for i, z in enumerate(Zs)]
        O += Zf(piel(S, m, (False, False), 60, cerrado=False), f)
        c = [(s * .01, z0 + ancho * .3), (s * ancho, z0 + ancho), (s * ancho, z1 - ancho), (s * .01, z1 - ancho * .3)]; pl = placa("ra", c, .012, "aluminio", "YZ"); O += Zf(pl, f); O.append(Zp(fila_tornillos([(.006, s * ancho * .82, mezcla(z0 + ancho * 1.3, z1 - ancho * 1.3, i / (n - 1))) for i in range(n)], X, r, raros=raros if s > 0 else (), faltan=(n - 3,) if s < 0 else ()), lambda z: z / L + .5))
    return O

def aleta_grande():
    id = "aleta_grande"; D, L = medidas(id); x = pieza_cat(id)["x"]; H = L / 2; te = lambda q: mezcla(-H, H - x["flecha"] * D - L * x["punta"], q / D); le = lambda q: H - x["flecha"] * q; e = lambda q: mezcla(x["esp"], x["esp"] * .58, q / D); f = zfl_(L, x["flecha"])
    def sec(q):
        a, b, g = le(q), te(q), e(max(0, q)) / 2; c = a - b; k = 1 if q < D - .004 else .35; bl, bt = .24 * c, .34 * c; d = .007; y1 = d + (g - d) * .30; P = [(a, d), (a - bl * .3, y1), (a - bl, g), (b + bt, g), (b, .005)]; return [(z, y * k) for z, y in P] + [(z, -y * k) for z, y in P[::-1]]
    xs = [-.02, .001, .4, .8, 1.2, D - .035, D]; O = Zf(alabe(xs, sec, ["inox_usado", "librea", "librea", "librea", "aluminio", "librea", "librea", "librea", "inox_usado", "inox_usado"], mt="aluminio"), f)
    # punta metalica atornillada, costillas y largueros marcados por sus remaches
    for s in (-1, 1): O += Zf(sobre(sec, s, [(D - .11, te(D - .11) + .03), (D - .012, te(D) + .035), (D - .012, le(D) - .03), (D - .11, le(D - .11) - .03)][::1], .0022, "aluminio"), f)
    R = [(q, z) for q, n in ((.17, 27), (.52, 23), (.87, 19), (1.22, 15)) for z in [mezcla(te(q) + .06, le(q) - .22 * (le(q) - te(q)) * .3 - .02, i / (n - 1)) for i in range(n)]] + [(q, mezcla(te(q), le(q), w)) for w in (.36, .74) for q in [.24 + .085 * i for i in range(15)]]; O += rem_ala(sec, L, R, .0072, faltan=(5, 41, 42), raros=(20, 66), f=f); O += rem_ala(sec, L, [(D - .06, mezcla(te(D - .06) + .07, le(D - .06) - .07, i / 6)) for i in range(7)], .0085, "acero_oscuro", d=.0022, raros=(2,), f=f)
    # registro del herraje, remiendos, descargadores de estatica en el borde de fuga
    for s in (-1, 1): O += Zc(sobre(sec, s, [(.27, -.42), (.45, -.42), (.45, -.08), (.27, -.08)], .003, "librea" if s > 0 else "pintura_vieja"), f(.36, 0, -.25)) + Zc(fila_tornillos([(q, s * (ysup(sec, q, z) + .003), z) for q in (.29, .43) for z in (-.40, -.25, -.10)], (0, s, 0), .0065, h=.003, raros=(1,)), f(.36, 0, -.25))
    O += Zc(sobre(sec, 1, [(.98, -.55), (1.18, -.58), (1.17, -.33), (.99, -.30)], .0022, "aluminio"), f(1.08, 0, -.44)) + Zc(remaches([((q, ysup(sec, q, z) + .0022, z), Y) for q in (1.005, 1.08, 1.155) for z in (-.535, -.44, -.335)], .0055, faltan=(4,)), f(1.08, 0, -.44)) + Zc(sobre(sec, -1, [(.60, .28), (.72, .27), (.72, .40), (.60, .41)], .0022, "imprimacion"), f(.66, 0, .34)) + Zc(remaches([((q, -ysup(sec, q, z) - .0022, z), -Y) for q in (.615, .66, .705) for z in (.295, .34, .385)], .005, faltan=(6,)), f(.66, 0, .34))
    for q in (.95, 1.2, 1.45): O += Zc([cil((q, 0, te(q) + .01), (.12, 0, -1), .0035, .15, "plastico_negro", 6), cil((q, 0, te(q) + .015), (.12, 0, -1), .0075, .035, "aluminio", 8)], f(q, 0, te(q)))
    O += raiz_ala(sec, L, -H + .01, H - .03, .12, .13, 14, .0145, raros=(3, 10)); n = lambda s: (.012, s, 0)
    for s in (-1, 1): O += cp("num_2", (.80, s * (ysup(sec, .8, -.13) + .0005), -.02), n(s), .44, f(.8, 0, -.02), sep=.0018)
    O += cp("no_pisar", (.60, ysup(sec, .6, -.95) + .001, -.92), Y, .12, f(.6, 0, -.92), sep=.004) + cp("serie_5", (.62, -ysup(sec, .62, -.75), -.74), -Y, .06, f(.62, 0, -.74), sep=.0022) + cp("saltado_1", (.95, ysup(sec, .95, .30), .28), (0, 1, .06), .26, f(.95, 0, .28), sep=.004) + cp("rasponazo_1", (1.25, -ysup(sec, 1.25, -.5), -.5), -Y, .11, f(1.25, 0, -.5), giro=.5, sep=.002) + cp("negro_chorreado_0", (.36, ysup(sec, .36, -.6), -.60), Y, .32, f(.36, 0, -.6), sep=.002) + cp("oxido_chorreado_1", (.30, -ysup(sec, .3, -.6), -.58), -Y, .26, f(.3, 0, -.58), sep=.002)
    return [pieza(id, O, [], ao=.2)]

def aleta_movil():
    id = "aleta_movil"; D, L = medidas(id); x = pieza_cat(id)["x"]; H = L / 2; te = lambda q: mezcla(-H, H - x["flecha"] * D - L * x["punta"], q / D); le = lambda q: H - x["flecha"] * q; e = lambda q: mezcla(x["esp"], x["esp"] * .55, max(0, q) / D); f = zl_(L); zh = -.60; xr = .13
    def sec(q, corte=True):
        a, b, g = le(q), te(q), e(q) / 2; k = 1 if q < D - .004 else .4; c = a - b; bl = .27 * c; d = .008; y1 = d + (g - d) * .3; P = [(a, d), (a - bl * .3, y1), (a - bl, g)] + ([(zh + .052, g)] if corte else [(zh, g), (b, .006)]); return [(z, y * k) for z, y in P] + [(z, -y * k) for z, y in P[::-1]]
    s0 = lambda q: sec(q, False); O = Zf(alabe([-.02, .001, xr - .006], s0, ["inox_usado", "librea", "librea", "librea", "aluminio", "librea", "librea", "librea", "inox_usado", "inox_usado"], (False, True), mt="aluminio"), f) + Zf(alabe([xr - .02, .5, .9, D - .03, D], sec, ["inox_usado", "librea", "librea", "aluminio_cepillado", "librea", "librea", "inox_usado", "inox_usado"], mt="aluminio"), f)
    # bisagras a la vista sobre la ranura, eje de mando y carenado del actuador
    for q in (.40, .82, 1.24): g = e(q) / 2; O += Zc([bloque((q, s * (g + .002), zh + .075), (.055, .008, .13), "aluminio", b=.002) for s in (-1, 1)] + [bloque((q, 0, zh + .035), (.030, g * 1.5, .06), "acero")] + [fila_tornillos([(q + a, s * (g + .006), zh + .09 + b) for a in (-.016, .016) for b in (-.03, .03)], (0, s, 0), .0055, h=.003, raros=(1,) if q == .82 else ()) for s in (-1, 1)], f(0, 0, zh))
    O += Zc([cil((.02, 0, zh), X, .030, .16, "inox_pulido", 20), tp((xr - .012, 0, zh), X, [(.044, 0), (.044, .010), (.031, .012)], "acero", 20)], f(0, 0, zh))
    for s in (-1, 1):
        S = [[(px, s * (ysup(s0, max(0, px), zh + zz * k2) - .004 + py), zh + zz * k2 + .02) for px, zz in [(xx, v) for xx, v in lagrima(.055, .20, .10, -.24, .15, 4)]] for py, k2 in ((0, 1), (.028, .95), (.046, .82), (.052, .62))]; S = [[(p[0] + .062, p[1], p[2]) for p in l] for l in S]; O += Zc(piel(S, "librea", (False, True), 45), f(0, 0, zh)); O += Zc(fila_tornillos([(.062, s * (e(0) / 2 + .049), zh + z) for z in (-.08, 0, .09)], (0, s, 0), .006, raros=(0,)), f(0, 0, zh))
    R = [(q, z) for q, n in ((.22, 17), (.56, 14), (.90, 11), (1.24, 8)) for z in [mezcla(zh + .10 if q in (.56, .90) else zh + .20, le(q) - .06, i / (n - 1)) for i in range(n)]] + [(q, zh + .22) for q in [.20 + .09 * i for i in range(14)]] + [(q, mezcla(zh, le(q), .72)) for q in [.20 + .09 * i for i in range(14)]]; O += rem_ala(sec, L, R, .0068, faltan=(12, 33), raros=(7, 50))
    O += Zc(sobre(sec, 1, [(.34, .06), (.56, .04), (.56, .27), (.34, .29)], .0025, "pintura_vieja"), .57) + Zc(fila_tornillos([(q, ysup(sec, q, z) + .0025, z) for q in (.355, .545) for z in (.08, .165, .25)], Y, .006, h=.003, raros=(4,)), .57) + Zc(sobre(sec, -1, [(.95, -.20), (1.12, -.22), (1.12, -.04), (.95, -.02)], .0022, "aluminio"), .45) + Zc(remaches([((q, -ysup(sec, q, z) - .0022, z), -Y) for q in (.97, 1.035, 1.10) for z in (-.19, -.12, -.05)], .005, faltan=(2,)), .45)
    O += raiz_ala(s0, L, zh + .30, H - .03, .11, .125, 10, .0135, raros=(2,)) + raiz_ala(s0, L, -H + .01, zh - .24, .05, .11, 3, .0135)
    for s in (-1, 1): O += cp("num_4", (.74, s * ysup(sec, .74, -.1), -.10), (.016, s, 0), .34, f(0, 0, -.1), sep=.0018)
    O += cp("serie_8", (.42, -ysup(sec, .42, .27), .27), -Y, .05, .61, sep=.0026) + cp("rasponazo_2", (1.12, ysup(sec, 1.12, -.36), -.33), Y, .10, .36, giro=-.4, sep=.002) + cp("saltado_2", (1.05, -ysup(sec, 1.05, .28), .27), (0, -1, .05), .22, .61, sep=.004) + cp("no_pisar", (.33, ysup(sec, .33, .62), .62), (0, 1, .04), .08, .76, sep=.004)
    # timon: nariz redonda en el eje, perfil en cuña, contrapeso en la punta
    def st(q):
        g = e(q) / 2; b = te(q) - zh; k = 1 if q < D - .004 else .4; A = [(g * .96 * math.cos(gr(t)), g * .96 * math.sin(gr(t))) for t in (25, 60, 90)]; P = A + [(b * .36, g * .97), (b, .005)]; return [(z, y * k) for z, y in P] + [(z, -y * k) for z, y in P[::-1]]
    fm = zl_(L); T = Zf(alabe([xr + .006, .5, .9, D - .03, D], st, ["aluminio", "aluminio", "librea", "librea", "aluminio", "librea", "librea", "aluminio", "aluminio", "aluminio"], (True, True), 12, mt="aluminio"), fm); yt = lambda q, z: ysup(st, q, z)
    T += [Zp(remaches([((q, s * yt(q, z), z), (0, s, 0)) for q in (.24, .56, .90, 1.24, 1.42) for z in [mezcla(-.05, te(q) - zh + .05, i / 4) for i in range(5)]] + [((q, s * yt(q, -.07), -.07), (0, s, 0)) for q in [.2 + .1 * i for i in range(13)]], .006, "aluminio", faltan=(8,) if s > 0 else (), raros=(21,) if s < 0 else ()), lambda z: z / L + .5, 7) for s in (-1, 1)]
    for q in (.6, 1.0): T += Zc([cil((q, 0, te(q) - zh + .008), (.1, 0, -1), .0033, .13, "plastico_negro", 6), cil((q, 0, te(q) - zh + .012), (.1, 0, -1), .007, .03, "aluminio", 8)], fm(0, 0, te(q) - zh))
    T += cp("no_tocar", (.42, yt(.42, -.25), -.24), Y, .05, .4, sep=.003) + cp("flecha_roja", (.72, -yt(.72, -.2), -.21), -Y, .08, .41, giro=gr(90), sep=.003) + cp("rasponazo_0", (1.1, yt(1.1, -.2), -.20), Y, .06, .42, sep=.003) + cp("saltado_0", (1.3, -yt(1.3, -.2), -.18), -Y, .12, .42, sep=.003)
    return [pieza(id, O, [("timon", (0, 0, zh))], ao=.18), sub(id, "timon", T, .12, L, centrada=1)]

def canard():
    id = "canard"; D, L = medidas(id); x = pieza_cat(id)["x"]; H = L / 2; xb = .055; zh = -.06; le = lambda q: H - x["flecha"] * q; tp1 = H - x["flecha"] * D - L * x["punta"]; te = lambda q: mezcla(-H, tp1, q / D); e = lambda q: mezcla(x["esp"], x["esp"] * .5, max(0, q) / D); f = zl_(L)
    # base fija: torreta carenada con cojinete, eje y conector
    c = lambda q, w, a, na, b, nb: [(q, y, z) for y, z in lagrima(w, a, na, b, nb, 5)]; O = Zf([piel([c(-.012, .070, .215, .12, -.235, .14), c(.004, .068, .21, .12, -.23, .14), c(.026, .058, .185, .11, -.20, .13), c(.038, .050, .165, .10, -.18, .12), c(.041, .044, .155, .09, -.17, .11)], ["aluminio", "librea", "librea", "librea"], (False, True), 40)], f)
    O += Zf(placa("pi", lagrima(.085, .24, .13, -.26, .15, 6), .007, "aluminio", "YZ"), f); O.append(Zp(fila_tornillos([(.0035, s * .0745, z) for s in (-1, 1) for z in (-.10, -.03, .04, .10)], X, .0052, raros=(2,), faltan=(5,)), lambda z: z / L + .5))
    O += Zc([tp((.038, 0, zh), X, [(.043, 0), (.043, .008), (.038, .011), (.020, .011)], ["acero", "acero", "inox_usado"], 28, 25), tornillos((.049, 0, zh), X, .032, 8, .0032, raros=(1,)), cil((.03, 0, zh), X, .019, .045, "inox_pulido", 18)], f(0, 0, zh)) + cp("no_tocar", (.0345, 0, .165), (.75, 0, 1), .010, .8, sep=.004)
    # hoja movil: titanio con el borde de ataque azulado y el paño central pintado
    le2, te2 = (lambda q: le(q + xb) - zh), (lambda q: te(q + xb) - zh); D2 = D - xb
    def st(q):
        a, b, g = le2(q), te2(q), e(q + xb) / 2; k = 1 if q < D2 - .003 else .35; cu = a - b; d = .0022; P = [(a, d), (a - cu * .05, d + (g - d) * .32), (a - cu * .20, g), (b + cu * .32, g), (b, .0016)]; return [(z, y * k) for z, y in P] + [(z, -y * k) for z, y in P[::-1]]
    f = zfl_(L, x["flecha"]); T = Zf(alabe([0, .015, .2, .38, D2 - .014, D2], st, ["titanio_quemado", "titanio", "librea", "titanio", "titanio", "titanio", "librea", "titanio", "titanio_quemado", "titanio_quemado"], (True, True), 1.6, mt="titanio"), f)
    T += Zc([tp((0, 0, 0), X, [(.034, -.001), (.034, .004), (.026, .014), (.017, .05)], ["titanio"] * 3, 24, 40)], .5) + [Zq(fila_tornillos([(q, s * ysup(st, q, z), z) for q, z in ((.03, .16), (.03, .05), (.03, -.06), (.03, -.15), (.12, .06), (.12, -.10), (.30, -.10), (.30, -.24), (.46, -.27), (.46, -.36))], (0, s, 0), .0036, "titanio_quemado", h=.0014, raros=(4,) if s > 0 else (), otro="acero"), f) for s in (-1, 1)]
    T += cp("num_7", (.21, ysup(st, .21, -.08), -.085), Y, .12, f(.21, 0, -.085), sep=.0009) + cp("num_7", (.21, -ysup(st, .21, -.08), -.085), -Y, .12, f(.21, 0, -.085), sep=.0009) + cp("no_pisar", (.33, ysup(st, .33, -.2), -.195), Y, .028, f(.33, 0, -.195), sep=.0009) + cp("rasponazo_1", (.36, -ysup(st, .36, -.2), -.20), -Y, .04, f(.36, 0, -.2), giro=.6, sep=.0009) + cp("saltado_0", (.12, ysup(st, .12, .03), .035), Y, .06, f(.12, 0, .035), sep=.0009)
    return [pieza(id, O, [("timon", (xb, 0, zh))], ao=.06), sub(id, "timon", T, .05, L, centrada=1)]

def sobre(sec, s, C, d, m, e=.0015):
    """Chapa pegada sobre la cara s (+1/-1) del ala siguiendo su superficie. C = cuatro esquinas (x, z): abajo-raiz, abajo-punta, arriba-punta, arriba-raiz; d = altura."""
    a, b, c, f = C; nz = max(1, math.ceil(max(abs(f[1] - a[1]), abs(c[1] - b[1])) / .09)); nx = max(1, math.ceil(max(abs(b[0] - a[0]), abs(c[0] - f[0])) / .35)); G = []
    for i in range(nz + 1):
        t = i / nz
        for j in range(nx + 1): u = j / nx; G.append((mezcla(mezcla(a[0], b[0], u), mezcla(f[0], c[0], u), t), mezcla(mezcla(a[1], b[1], u), mezcla(f[1], c[1], u), t)))
    k = nx + 1; fs = [(i * k + j, i * k + j + 1, (i + 1) * k + j + 1, (i + 1) * k + j) for i in range(nz) for j in range(nx)]; B = list(range(k)) + [i * k + nx for i in range(1, nz + 1)] + [nz * k + j for j in range(nx - 1, -1, -1)] + [i * k for i in range(nz - 1, 0, -1)]
    vs = [(x, s * (ysup(sec, x, z) + d), z) for x, z in G] + [(G[i][0], s * (ysup(sec, *G[i]) - e), G[i][1]) for i in B]; n = len(B); fs += [(B[i], len(G) + i, len(G) + (i + 1) % n, B[(i + 1) % n]) for i in range(n)]
    o = obj("so", vs, fs, m, suave=20); arreglar_normales(o)
    if o.data.polygons[0].normal.y * s < 0: o.data.flip_normals()
    caja_uv(o); sombreado(o, 20); return o

def hexas(C, y, s, d, m, r=.97, b=.01):
    """Losetas hexagonales sueltas (misma grilla que la textura 'losetas') sobre la cara s; C = centros (x, z), y(x, z) = superficie."""
    vs, fs = [], []
    for cx, cz in C:
        k = len(vs)
        for q, h in ((r, -.003), (r, d - b * .5), (r - b / .15, d)): vs += [(cx + px * q, s * (y(cx + px * q, cz + pz * q) + h), cz + pz * q) for px, pz in ((.15, .08), (0, .16), (-.15, .08), (-.15, -.08), (0, -.16), (.15, -.08))]
        f = [tuple(range(k + 12, k + 18))] + [(k + a * 6 + i, k + a * 6 + (i + 1) % 6, k + a * 6 + 6 + (i + 1) % 6, k + a * 6 + 6 + i) for a in (0, 1) for i in range(6)]; fs += f if s < 0 else [q[::-1] for q in f]
    o = obj("he", vs, fs, m, suave=20); caja_uv(o); sombreado(o, 20); return o
def grilla_hex(x0, x1, z0, z1, dentro):
    """Centros de la grilla de losetas (0.30 x 0.24 m, filas corridas) que cumplen dentro(x, z)."""
    return [(x, z) for j in range(math.floor(z0 / .24), math.ceil(z1 / .24) + 1) for i in range(math.floor(x0 / .3) - 1, math.ceil(x1 / .3) + 1) for x, z in [(.3 * i + .15 * (j % 2), .24 * j)] if dentro(x, z)]

def _flap(id, x0, g0, g1, W, zr, zp, nar, col, nud, cost, num, serie, rotas, blancas):
    """Flap de la nave: carenado de bisagra (malla fija) y panel (__flap) que gira sobre Z. -Y = vientre con losetas; +Y = chapa con refuerzos.
    zr/zp = (abajo, arriba) del panel en la raiz y en la punta; nar/col = largo de la punta y la cola del carenado; nud = nudillos; cost = refuerzos."""
    D, L = medidas(id); H = L / 2; X1 = D - x0; f = zl_(L); O = []; e = .055; r = g0
    # ---- panel movil
    g = lambda x: mezcla(g0, g1, max(0, x) / X1); zb = lambda x: mezcla(zr[0], zp[0], min(1, max(0, x) / X1)); zt = lambda x: mezcla(zr[1], zp[1], min(1, max(0, x) / X1)); ba = .20; nz = 6
    def sec(x):
        y = g(x); k = math.sin(math.acos(min(1, -x / g0))) if x < 0 else 1.0; c = X1 - x; k *= 1 if c > .9 * g1 else (.22 + .78 * math.sqrt(max(0, 1 - (1 - c / (.9 * g1)) ** 2))); ro = max(.07, y * .9); a, b = zb(x), zt(x); q = b - ro - ba; S = [mezcla(q, a + ro, i / nz) for i in range(nz + 1)]
        P = [(b - ro, y)] + [(z, y) for z in S] + [(a + ro * .3, y * .72), (a, 0), (a + ro * .3, -y * .72)] + [(z, -y) for z in S[::-1]] + [(b - ro, -y), (b - ro * .3, -y * .72), (b, 0), (b - ro * .3, y * .72)]; return [(z, v * k) for z, v in P]
    xs = [-g0 * .995, -g0 * .87, -g0 * .5, 0, .10] + [mezcla(.10, X1 - ba - .06, i / 4) for i in range(1, 5)] + [X1 - .9 * g1, X1 - .45 * g1, X1 - .12 * g1, X1]; nb = nz + 1
    def mat(k, i):
        if i < 4: return "inox_usado"
        if k == 0 or i >= 8: return "losetas"
        return "librea_inox" if k <= nb else ("inox_usado" if k == nb + 1 else "losetas")
    P = Zf(alabe(xs, sec, mat, (True, True), 30, mt="inox_usado"), f); yf = lambda x, z: g(x); lim = X1 - ba - .06
    # borde de losetas que da la vuelta sobre la cara de chapa: hexagonos enteros, borde irregular
    d1 = lambda x, z: zt(x) - max(.07, g(x) * .9) - ba - z; azar = lambda x, z: math.sin(x * 12.9898 + z * 78.233) * 43758.5453 % 1
    borde_ = grilla_hex(.2, X1, zb(X1), zr[1], lambda x, z: .26 < x < X1 - .22 and z > zb(x) + .30 and ((-.10 < d1(x, z) < .10 + .20 * (azar(x, z) > .55)) or (-.14 < lim - x < .10 + .24 * (azar(z, x) > .6) and d1(x, z) > -.1)))
    P += [Zp(hexas([c for i, c in enumerate(borde_) if i % 11 != 4], yf, 1, .014, "losetas"), lambda z: z / L + .5, 18), Zp(hexas([c for i, c in enumerate(borde_) if i % 22 == 4], yf, 1, .014, "losetas_blancas"), lambda z: z / L + .5, 18)]
    # vientre: losetas cambiadas (claras), faltantes con su fieltro y sus tres pernos, y una con cinta
    al = lambda c: (round(c[1] / .24) % 2 * .15 + .3 * round((c[0] - round(c[1] / .24) % 2 * .15) / .3), .24 * round(c[1] / .24)); P.append(Zp(hexas([al(c) for c in blancas], yf, -1, .005, "losetas_blancas", .965), lambda z: z / L + .5, 18))
    for i, c in enumerate(rotas): c = al(c); P += Zc([hexas([c], yf, -1, .0015, "hollin", .985, .002), hexas([c], yf, -1, .0024, "manta" if i % 2 == 0 else "inox_usado", .90, .002), remaches([((c[0] + .055 * math.cos(gr(a)), -g(c[0]) - .0024, c[1] + .055 * math.sin(gr(a))), -Y) for a in (90, 210, 330)], .009, "acero", h=.012)], f(0, 0, c[1]))
    # cara de chapa: refuerzos, costuras de soldadura, puntos y registros
    xe = lambda z: min(lim - .10, next((x for x in [lim - .05 * i for i in range(200)] if d1(x, z) > .34), 0))
    for i, z in enumerate(cost):
        a, b = .16, xe(z)
        if b - a < .35: continue
        h, w = .040, .034; P += Zc([barrido([(a, g(a) - .004, z), (a + .10, g(a + .1), z), (b - .12, g(b - .12), z), (b, g(b) - .004, z)], [(.004, w), (h, w), (h * .8, w * .9), (.004, w * .8)], "inox_usado" if i % 4 != 2 else "aluminio", ref=lambda p: Y, lados=8, tapas=True, suave=25)], f(0, 0, z)); n = max(3, int((b - a) / .13)); P.append(Zc(remaches([((mezcla(a + .06, b - .06, j / (n - 1)), g(mezcla(a + .06, b - .06, j / (n - 1))), z + s * .058), Y) for j in range(n) for s in (-1, 1)], .0085, "inox_pulido", faltan=(3,) if i == 1 else (), raros=(5,) if i % 3 == 0 else ()), f(0, 0, z))[0])
    for q in (.36, .70):
        x = X1 * q; zz = [zb(x) + .16, zt(x) - max(.07, g(x) * .9) - ba - .14]; Q = [mezcla(zz[0], zz[1], i / 6) for i in range(7)]; P += Zf(barrido([(x, g(x) + .001, z) for z in Q], [(.0045, .010)] * 7, "inox_pulido", ref=lambda p: Y, lados=4, suave=50), f)
    cen = (zr[0] + zr[1]) / 2; hh = min(abs(b - a) for a, b in zip(cost, cost[1:])) * .5
    for z, mt in ((cost[1] + hh, "librea_inox"), (cost[-3] + hh, "aluminio")): P += Zc([sobre(sec, 1, [(.17, z - .13), (.47, z - .13), (.47, z + .13), (.17, z + .13)], .006, mt), fila_tornillos([(a, g(a) + .006, z + b) for a in (.20, .32, .44) for b in (-.10, .10)], Y, .009, "inox_usado", raros=(4,), faltan=(1,) if mt == "aluminio" else ())], f(0, 0, z))
    xp, zq = X1 * .55, cost[2] + hh; P += Zc([sobre(sec, 1, [(xp - .16, zq - .11), (xp + .17, zq - .12), (xp + .16, zq + .12), (xp - .17, zq + .10)], .004, "pintura_vieja"), remaches([((xp + a, g(xp + a) + .004, zq + b), Y) for a in (-.13, 0, .13) for b in (-.085, .085)], .0085, "aluminio", faltan=(4,))], f(0, 0, zq))
    # ---- carenado fijo: dos cascaras (vientre de losetas, dorso de chapa), puntas cerradas, nudillos y ala abulonada
    XL = x0 + .10; kap = lambda z: math.sin(math.pi / 2 * min(1, max(0, (H - z) / nar if z > 0 else (H + z) / col)))
    def cont(z, s, medio):
        k = kap(z); a = XL * (.06 + .94 * k); w = W * (.45 + .55 * k); l = (r + .035) if medio else 0.0; T = [gr(90 * i / 7) for i in range(8)]; c = [(-.05, s * w, z)] + [(a * math.sin(t) ** 1.1, s * (l + (w - l) * math.cos(t) ** .75), z) for t in T]; return c + ([(a - .03, s * (l - .022), z), (a - .16, s * (l - .022), z)] if medio else [])
    zu, zd = zr[1] + e, zr[0] - e; Zm = [mezcla(zd, zu, i / 6) for i in range(7)]; Zu = [mezcla(zu, H, t) for t in (0, .3, .55, .75, .9, .98, 1)]; Zd = [mezcla(-H, zd, t) for t in (0, .02, .1, .25, .45, .7, 1)]
    for s, m in ((-1, "losetas"), (1, "librea_inox")):
        O += Zf(piel([cont(z, s, True) for z in Zm], m, (False, False), 45, cerrado=False), f)
        for Q in (Zu, Zd): O += Zf(piel([cont(z, s, False) for z in Q], m, (Q is Zd, Q is Zu), 45, cerrado=False), f)
    for z, d in ((zu, 1), (zd, -1)):  # tabiques con el cojinete del eje
        c = [(x, y) for x, y, _ in cont(z, 1, False)] + [(x, y) for x, y, _ in cont(z, -1, False)[::-1]][1:]; pl = placa("ta", c[::-1], .016, "inox_usado", "XY"); mover(pl, (0, 0, z)); O += Zc([pl, tp((x0, 0, z - d * .02), Z * -d, [(r * .82, -.02), (r * .82, .012), (r * .5, .016), (r * .5, .03)], ["acero", "acero", "inox_pulido"], 28, 25)], f(0, 0, z))
    for i, z in enumerate(nud):
        h = .30; O += Zc([tp((x0, 0, z - h / 2), Z, [(r * .9, 0), (r + .012, .006), (r + .020, .02), (r + .020, h - .02), (r + .012, h - .006), (r * .9, h)], "inox_usado" if i != 1 else "aluminio", 32, 30), bloque((x0 * .45, 0, z), (x0 * .9, r * 1.7, h * .8), "acero", b=.01)] + [tornillos((x0, 0, z + s * (h / 2 - .002)), Z * s, r * 1.0, 10, .010, raros=(i,)) for s in (-1, 1)] + [fila_tornillos([(x0 + (r + .02) * math.cos(gr(a)), s * (r + .02) * math.sin(gr(a)), z + t) for t in (-.08, .08)], (math.cos(gr(a)), s * math.sin(gr(a)), 0), .011, raros=(0,) if i == 2 else ()) for a in (62,) for s in (-1, 1)], f(0, 0, z))
    for s in (-1, 1):  # ala abulonada contra el fuselaje
        N = 22; Q = [mezcla(-H + .02, H - .02, i / N) for i in range(N + 1)]; w = lambda z: W * (.45 + .55 * kap(z)); O += Zf(piel([[(-.01, s * (w(z) - .02), z), (.012, s * (w(z) - .02), z), (.012, s * (w(z) + .075), z), (-.01, s * (w(z) + .08), z)] for z in Q], "inox_usado", (True, True), 25), f); O.append(Zp(fila_tornillos([(.012, s * (w(z) + .042), z) for z in [mezcla(-H + .12, H - .12, i / 21) for i in range(22)]], X, .0125, raros=(4 + 3 * s,), faltan=(13 + s,)), lambda z: z / L + .5))
    # dorso del carenado: puntos, tapa del motor electrico y conductos
    def yc(x, z, s):
        C = cont(z, s, zd < z < zu)[:9]; return float(np.interp(x, [p[0] for p in C], [abs(p[1]) for p in C]))
    nc = lambda x, z, s: Vector((yc(x - .01, z, s) - yc(x + .01, z, s), s * .02, 0)).normalized()
    O.append(Zp(remaches([((x, yc(x, z, 1), z), nc(x, z, 1)) for x in (x0 * .16, x0 * .74) for z in [mezcla(zd + .06, zu - .06, i / 26) for i in range(27)]], .009, "inox_pulido", faltan=(9, 40), raros=(17,)), lambda z: z / L + .5, 7))
    for i, z in enumerate((cen - .35 * (zr[1] - zr[0]) / 2, cen + .45 * (zr[1] - zr[0]) / 2)):
        x = x0 * .44; n = nc(x, z, 1); p = Vector((x, yc(x, z, 1), z)); u = Z.cross(n); O += Zc([bloque(p, (.26, x0 * .62, .014), "librea_inox" if i else "pintura_vieja", Z, n, b=.003), fila_tornillos([p + n * .007 + Z * a + u * b * x0 for a in (-.11, 0, .11) for b in (-.25, .25)], n, .0095, raros=(2 + i,), faltan=(5,) if i else ())], f(0, 0, z))
    zk = nud[1]; x = x0 * .40; n = nc(x, zk, 1); O += Zc([barrido([(x, yc(x, zk + a, 1) - .01 + b, zk + a) for a, b in ((-.42, -.03), (-.34, .035), (-.15, .062), (.15, .062), (.34, .035), (.42, -.03))], [(.02, .03), (.05, .07), (.062, .085), (.062, .085), (.05, .07), (.02, .03)], "librea_inox", ref=lambda p: n, lados=14, tapas=True)], f(0, 0, zk))
    # ---- calcomanias
    yp = lambda x, z, s: (x, s * g(x), z); O += [_calco_piel("peligro", x0 * .46, cen - .02, .085, yc, nc, 1, f), _calco_piel("no_pisar", x0 * .46, zr[1] - .30, .10, yc, nc, 1, f), _calco_piel("aceite_1", x0 * .5, zd + .35, .16, yc, nc, 1, f), _calco_piel("negro_chorreado_1", x0 * .5, nud[1] - .62, .34, yc, nc, 1, f)]
    n1 = lambda s: (g0 - g1, s * X1, 0); z1, z2 = cost[len(cost) // 2] + hh, cost[1] + hh
    P += cp(num, yp(X1 * .52, 0, 1)[:2] + (z1,), n1(1), hh * 1.25, f(0, 0, z1), sep=.003) + cp(serie, yp(X1 * .60, 0, 1)[:2] + (z2,), n1(1), hh * .42, f(0, 0, z2), sep=.003) + cp("no_pisar", yp(X1 * .30, 0, 1)[:2] + (cost[-3] + hh,), n1(1), hh * .36, f(0, 0, cost[-3]), sep=.003) + cp("quemadura_1", yp(X1 * .66, 0, 1)[:2] + (cost[-4] + hh,), n1(1), hh * 1.2, f(0, 0, cost[-4]), sep=.003) + cp("rasponazo_0", yp(X1 * .30, 0, 1)[:2] + (z1 - .05,), n1(1), hh * .5, f(0, 0, z1), sep=.003)
    q = al((X1 * .55, z1)); q2 = al((X1 * .35, z2 + .5)); q3 = al((X1 * .72, z2 + .3)); P += cp("aprobado", yp(q[0], 0, -1)[:2] + (q[1],), n1(-1), .13, f(0, 0, q[1]), sep=.003) + cp("cinta_2", yp(q2[0], 0, -1)[:2] + (q2[1],), n1(-1), .05, f(0, 0, q2[1]), giro=.4, sep=.003) + cp("marcador_1", yp(q3[0], 0, -1)[:2] + (q3[1],), n1(-1), .12, f(0, 0, q3[1]), sep=.003) + cp("saltado_1", yp(X1 * .8, 0, -1)[:2] + (z1 - .2,), n1(-1), .30, f(0, 0, z1), sep=.003)
    return [pieza(id, O, [("flap", (x0, 0, 0))], ao=.35), sub(id, "flap", P, .25, L, centrada=1)]
def _calco_piel(n, x, z, alto, yc, nc, s, f):
    """Calcomania sobre la cascara del carenado (tangente en x, z)."""
    return cp(n, (x, s * yc(x, z, s), z), nc(x, z, s), alto, f(0, 0, z), sep=.005)

def flap_delantero():
    return _flap("flap_delantero", .24, .13, .06, .46, (-2.28, 2.18), (-2.05, .95), .62, .50, (-1.45, .05, 1.45), (-1.75, -1.25, -.75, -.25, .25, .75, 1.25), "num_1", "serie_7", ((1.35, -1.2), (.6, .72), (1.95, -.24)), ((.9, -.48), (1.5, .24), (.45, -1.68), (1.8, -1.44), (1.05, 1.2)))
def flap_trasero():
    return _flap("flap_trasero", .34, .18, .08, .66, (-3.62, 3.45), (-3.45, 1.35), .85, .70, (-2.45, .0, 2.35), (-2.95, -2.25, -1.55, -.85, -.15, .55, 1.25, 1.95), "num_3", "serie_9", ((2.1, -1.92), (.9, 1.2), (3.0, -.48), (1.35, -2.88)), ((1.5, -.72), (2.4, .48), (.6, -2.4), (2.85, -2.64), (1.65, 1.92), (3.15, .24)))

def timon_gases():
    id = "timon_gases"; D, L = medidas(id); R = D / 2; O = []; ri = .392; h = .042; zl = lambda x, y, z: (z - h) / (L - 2 * h)
    # dos anillos de union, piel en cuatro paños y revestimiento interior quemado
    for s in (0, 1): k = 1 - 2 * s; z = lambda q: L * s + k * q; P = [(ri + .012, z(0)), (R, z(0)), (R, z(h)), (R - .010, z(h)), (R - .010, z(.012)), (ri + .012, z(.012))]; m = ["aluminio", "librea", "aluminio", "aluminio", "aluminio"]; O += Zc([torno("ar", P if s == 0 else P[::-1], m if s == 0 else m[::-1], 48, suave=25), tornillos((0, 0, z(.012)), Z * k, R - .034, 32, .0062, raros=(5 + 9 * s,), faltan=(14,) if s else ()), remaches(corona(R, z(h * .5), 40), .005, "aluminio", raros=(9,), faltan=(23,))], s)
    O += Zf(torno("li", [(ri - .010, L), (ri - .022, L - .03), (ri - .022, .05), (ri - .004, .0)][::-1], ["ablativo_quemado", "ablativo", "ablativo_quemado"], 48, suave=50), lambda x, y, z: z / L); O[-1].data.flip_normals(); O += Zc([torno("lb", [(ri - .004, 0), (ri + .012, 0)], "hollin", 48)], 0) + Zc([torno("lt", [(ri + .012, L), (ri - .010, L)], "hollin", 48)], 1) + Zf(torno("lx", [(ri + .010, .010), (ri + .010, L - .010)], "inox_usado", 48), zl)
    for k in range(4):
        g = 90 * k; a0, a1 = gr(g + 21), gr(g + 69)
        O += Zf(torno("pi", [(R - .004, h), (R - .004, L - h)], "librea", 12, zonas=[0, 1], ang=(a0, a1)), zl) + Zf(torno("pj", [(R - .012, L - h), (R - .012, h)], "imprimacion", 12, zonas=[1, 0], ang=(a0, a1)), zl) + [Zl(bloque(pol(R - .016, g + s * 21, L / 2), (.026, .020, L - 2 * h + .02), "aluminio", pol(1, g + s * 21)), h, L - h)[0] for s in (-1, 1)]
        O += Zf(remaches([(pol(R - .004, g + a, z), pol(1, g + a)) for a in (24, 34.5, 45, 55.5, 66) for z in (h + .018, L - h - .018)] + [(pol(R - .004, g + a, L / 2), pol(1, g + a)) for a in (24, 66)], .0045, "aluminio", faltan=(3,) if k == 1 else (), raros=(6,) if k == 2 else ()), zl)
        # nicho: cojinete del eje, palanca, biela y servo hidraulico
        u, v = pol(1, g), pol(1, g + 90); c = pol(0, 0, L / 2); q = u * (R - .036) + c; O += Zc([tp(u * (ri + .006) + c, u, [(.052, 0), (.052, .014), (.036, .020), (.036, .044), (.030, .048)], ["inox_usado", "inox_usado", "aluminio", "acero"], 24, 25), tornillos(u * (ri + .020) + c, u, .044, 8, .0042, raros=(k,)), cil(u * (ri + .04) + c, u, .013, .032, "inox_pulido", 14), hexa(u * (R - .024) + c, u, .017, .008, "acero")], .5)
        ar_ = u * (R - .030) + c; e_ = ar_ + v * .062 + Z * .040; O += Zc([barrido([ar_, ar_ + v * .034 + Z * .022, e_], [(.006, .017), (.005, .012), (.005, .010)], "acero", ref=lambda p, u=u: u, lados=8, tapas=True), cil(e_ - u * .008, u, .0055, .018, "acero", 8)], .5)
        b_ = u * (R - .045) + v * .098 + c; sv = b_ - Z * .062; O += Zc([bloque(sv, (.055, .062, .10), "aluminio_negro" if k != 3 else "aluminio_oro", u, b=.004), fila_tornillos([sv + u * .0275 + v * a + Z * b for a in (-.024, .024) for b in (-.042, .042)], u, .004, raros=(2,)), cil(sv + Z * .05, Z, .017, .022, "aluminio", 14), barra("vs", sv + Z * .070, e_ + u * .004, .0055, "inox_pulido", 8)] + conector(sv - v * .031 - Z * .02, -v, .009) + [bloque(sv + u * .028, (.001, .036, .024), "etiqueta", u)], .5)
        O += Zc(cable([sv - v * .055 - Z * .02, sv - v * .10 - Z * .035, u * (R - .035) - v * .10 + Z * (h + .02), u * (R - .040) - v * .155 + Z * (h + .012)], .0045, "plastico_negro" if k % 2 else "goma_roja", 6), .4)
    O += Zc([bloque(pol(R - .003, 45, L / 2), (.005, .16, .12), "aluminio", pol(1, 45), b=.002), fila_tornillos([pol(R - .0005, 45, L / 2) + pol(y, 135, z) for y in (-.066, .066) for z in (-.046, .046)], pol(1, 45), .0052, raros=(3,))], .5)
    O += cc("caliente", R - .004, 135, L / 2 + .01, .085, .5, sep=.0015) + cc("serie_2", R - .004, -58, L / 2 + .05, .026, .5, sep=.0015) + cc("no_tocar", R - .004, -45, L / 2 - .05, .026, .5, sep=.0015) + cc("quemadura_0", R - .004, 215, h + .055, .10, .1, sep=.0015) + cc("inspeccion", R - .004, 232, L / 2 + .03, .06, .5, sep=.0015) + cp("placa_motor", pol(R + .0001, 45, L / 2), pol(1, 45), .055, .5, sep=.0008)
    # pala de grafito: borde de ataque arriba, comido por el chorro; grampa metalica en la raiz
    x1 = .295; le = lambda x: .092 - .085 * x - .006 * math.sin(x * 61 + .6) * (x > .05) - .004 * math.sin(x * 143) * (x > .05) - .6 * max(0, x - .20) ** 1.5; te = lambda x: -.150 + .10 * x + .003 * math.sin(x * 97)
    def st(x): a, b = le(x), te(x); g_ = mezcla(.021, .015, x / x1) * (1 if x < x1 - .002 else .5); return [(a, .30 * g_), (a - .010, .72 * g_), (a - .035, g_), (mezcla(a, b, .62), g_ * .92), (b, .003), (b, -.003), (mezcla(a, b, .62), -g_ * .92), (a - .035, -g_), (a - .010, -.72 * g_), (a, -.30 * g_)]
    xs = [.012, .05] + [.05 + .0245 * i for i in range(1, 10)] + [x1 - .006, x1]; V = [alabe(xs, st, lambda k, i: "ablativo_quemado" if k in (0, 8, 9) and i > 2 else "grafito", (True, True), 45, mt="grafito")]
    V += [cil((-.030, 0, 0), X, .0125, .05, "inox_pulido", 16), tp((.004, 0, 0), X, [(.050, 0), (.050, .006), (.030, .010)], ["inox_usado", "titanio_quemado"], 24, 25)] + [bloque((.030, s * .0225, -.025), (.050, .007, .15), "inox_usado", b=.002) for s in (-1, 1)] + [fila_tornillos([(.030, s * .026, z) for z in (-.085, -.05, .0, .035)], (0, s, 0), .0062, "acero", raros=(1,) if s > 0 else ()) for s in (-1, 1)]
    V += cp("rasponazo_1", (.17, ysup(st, .17, -.02), -.02), Y, .03, .5, sep=.0012) + cp("polvo_gris", (.20, -ysup(st, .2, -.05), -.05), -Y, .07, 0, sep=.0012); Zc(V, 0)
    return [pieza(id, O, [("arriba", (0, 0, L)), ("abajo", (0, 0, 0))] + [(f"timon{k}", tuple(pol(ri, 90 * k, L / 2)), Euler((0, 0, gr(90 * k + 180))).to_quaternion()) for k in range(4)], ao=.12), sub(id, "timon", V, .08)]

# ================================================================ vista y exportacion
HECHOS = {i: globals()[i] for i in IDS if i in globals()}

if __name__ == "__main__":
    pm.TMP = TMP; ar = sys.argv[1:]; op = dict(a.split("=") for a in ar if "=" in a); ar = [a for a in ar if "=" not in a]; limpiar()
    if ar and ar[0] == "ver": ver(ar[1:] or IDS, op, HECHOS)
    else: a = int(os.environ.get("AO", "22")); exportar("estructura", niveles(solo_piezas([p for i in IDS for p in HECHOS[i]()]), a), blend="estructura", ao_muestras=a)

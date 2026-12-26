#!/usr/bin/env python3
"""Paquete 'acero': nave grande de acero reutilizable (9 m): punta con puerta de carga, losetas de punta y faldon de motores.
Uso: piezas_acero.py [ver id1 id2 ...]   (utilidades en piezas_agua.py, piezas_potencia.py y piezas_tanques.py; angulos en radianes)
     ABRE=110 piezas_acero.py ver nariz_carga   la dibuja con la puerta abierta esos grados
La puerta (nariz_carga__puerta) se modela cerrada, con el origen en el eje de la bisagra: abre girando sobre +X. Su zona es la de la nariz entera
(z / L), no la propia: al estirar hay que correrla -zona_bisagra * dz sobre su Z para que el eje quede en el enganche."""
import sys, os, bisect
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_tanques import *
from piezas_agua import _punto
from piezas_motores import _partes, _solo, _decimar
from mathutils.interpolate import poly_3d_calc

KMIN.update(nariz_carga=.35, losetas_punta=.25, faldon_inox=.55)
NC = 64; GR = TAU / NC   # caras de la piel: las mismas de tanque_inox y nariz_acero, para que las juntas calcen
ABRE = 110               # grados que abre la puerta de carga

# =============================================================== sombra horneada
# Cycles la mide justo en las esquinas de cada cara, y aca muchas quedan debajo de un larguerillo, una cuaderna o un marco: el piso y los panos desnudos de la
# bodega salian negros (y el motor le suma mugre a la sombra). Se mide tambien puertas adentro de cada cara y se aclaran las esquinas que mentian: todas las que
# miran al eje y el piso; de lo de afuera solo las caras casi enteras negras, porque el resto tiene que combinar con tanque_inox y nariz_acero, y la banda de
# arriba del faldon ('alto'), donde cuatro grupos de rigidizadores caen justo sobre los vertices de la fila del medio. Afuera el arreglo va por punto y no por
# cara: las vecinas que comparten la esquina reciben lo mismo y no queda un borde recto entre una cara aclarada y otra que no.
_hornear = ib.hornear_ao
def hornear_ao(o, dist, muestras=48, suelo=False, G=16):
    r = _hornear(o, dist, muestras, suelo)
    if not o.name.startswith(("nariz_carga", "faldon_inox")): return r
    me = o.data; a = np.empty(len(me.loops) * 4, np.float32); ca = me.color_attributes["AO"]; ca.data.foreach_get("color", a); a = a.reshape(-1, 4); me.calc_loop_triangles(); V = [v.co.copy() for v in me.vertices]
    T = BVHTree.FromPolygons(V, [tuple(t.vertices) for t in me.loop_triangles]); q = random.Random(5); rayo = [(math.sqrt((i + .5) / G), i * 2.39996) for i in range(G)]; y0 = geo_nariz()[6] if "__" in o.name else 0.0; t = [0, 0, 0]   # la hoja tiene el origen en la bisagra
    def mide(v, c, n):
        x = n.orthogonal().normalized(); y = n.cross(x); ab = []
        for f in (.2, .45, .75):
            p = v.lerp(c, f) + n * 3e-4; g = q.random() * TAU; ab.append(sum(T.ray_cast(p, x * (d * math.cos(b + g)) + y * (d * math.sin(b + g)) + n * math.sqrt(max(0.0, 1 - d * d)), dist)[0] is None for d, b in rayo) / G)
        return sum(sorted(ab)[1:]) / 2   # el peor de los tres se descarta: puede haber caido tapado
    ll = lambda v: (round(v.x, 4), round(v.y, 4), round(v.z, 4)); afuera, peso, punto = [], {}, {}
    for p in me.polygons:
        vs = [V[i] for i in p.vertices]; c = sum(vs, V3()) / len(vs); e = V3((c.x, c.y + y0, 0)); n = p.normal.copy(); s = n.dot(e) / max(1e-6, e.length); A = [a[i, 0] for i in p.loop_indices]; lado = max((vs[i] - vs[i - 1]).length for i in range(len(vs)))
        if lado <= .12: continue
        w = .85 * min(1.0, (lado - .12) / .25); k = 0 if n.z > .7 and "nariz_carga" == o.name and abs(c.z - ZP) < .02 else 1 if s < -.3 else 2 if s > .3 else None
        if k == 2:
            afuera.append((list(p.loop_indices), vs, c, n)); w *= min(A) <= .6 and (1 if o.name == "faldon_inox" and 3.25 < c.z < 4.28 else min(1.0, max(0.0, (.5 - sum(A) / len(A)) / .15)))
            if w > 0: t[2] += 1; [peso.setdefault(ll(v), []).append((n, w)) for v in vs]
        elif k is not None and min(A) <= .6:
            t[k] += 1
            for i, v in zip(p.loop_indices, vs):
                if a[i, 0] <= .9: a[i, :3] = max(a[i, 0], a[i, 0] * (1 - w) + w * mide(v, c, n))
    for I, vs, c, n in afuera:
        for i, v in zip(I, vs):
            w = max((w for m, w in peso.get(ll(v), ()) if m.dot(n) > .9), default=0)
            if w > 0: punto.setdefault(ll(v), []).append((i, n, w, mide(v, c, n)))
    for u in punto.values():
        for i, n, w, _ in u: b = [x for _, m, _, x in u if m.dot(n) > .9]; a[i, :3] = max(a[i, 0], a[i, 0] * (1 - w) + w * sum(b) / len(b))
    print(o.name, "caras aclaradas: piso %d, adentro %d, afuera %d (%d puntos)" % (*t, len(punto)), flush=True); ca.data.foreach_set("color", a.ravel()); me.update(); return a[:, 0]
ib.hornear_ao = hornear_ao

# =============================================================== superficies y barridos
def perfil_acero(L, extra=()):
    """Perfil normalizado de nariz_acero (D = 9, L = 13) llevado al largo L: las dos puntas y sus losetas comparten la misma curva r(z / L)."""
    P = [(r, z * L / 13) for r, z in perfil_nariz("ojiva", 4.5, 13, 24, 1.05)]; f = rf_nariz(P); return sorted(set(P) | {(f(z), z) for z in extra}, key=lambda q: (q[1], -q[0])), f
def faceta(a): return math.cos(GR / 2) / math.cos(a % GR - GR / 2)
class Cara:
    """Cara de afuera o de adentro de una cascara r = rf(z), con las facetas de la malla: lo que se apoya no flota ni se hunde. e: cuanto se mete desde rf."""
    def __init__(s, rf, e=0.0, dentro=False): s.rf, s.e, s.d = rf if callable(rf) else (lambda z: rf), e, dentro
    def __call__(s, z): return s.rf(z) - s.e
    def punto(s, ang, d, z, off=0.0):
        r = max(1e-4, s.rf(z)); a = ang + (-d if s.d else d) / r; h = 2e-3; q = (s.rf(z + h) - s.rf(z - h)) / (2 * h); k = 1 / math.sqrt(1 + q * q); n = V3((k * math.cos(a), k * math.sin(a), -q * k)); r *= faceta(a); p = V3((r * math.cos(a), r * math.sin(a), z)) - n * s.e; n = -n if s.d else n
        return p + n * off, n
def tiras(sf, T, m, zf, suave=50, R=4.5):
    """Cascara hecha de tiras de filas (z, [azimutes]) sobre la cara sf: suelda los puntos repetidos y descarta las caras nulas."""
    V, I, F, U = [], {}, [], []; ku = round(TAU * R) / TAU; zz = sorted({z for t in T for z, _ in t}); s = [0.0]
    for a, b in zip(zz, zz[1:]): s.append(s[-1] + math.hypot(b - a, sf.rf(b) - sf.rf(a)))
    s = dict(zip(zz, s))
    def v(a, z):
        k = (0 if sf.rf(z) < 1e-3 else round((a % TAU) * 2e4) % round(TAU * 2e4), round(z * 2e4))
        if k not in I: I[k] = len(V); V.append(sf.punto(a, 0, z)[0])
        return I[k]
    for t in T:
        for (z0, A0), (z1, A1) in zip(t, t[1:]):
            for j in range(len(A0) - 1):
                r = []
                for a, z in ((A0[j], z0), (A0[j + 1], z0), (A1[j + 1], z1), (A1[j], z1)):
                    i = v(a, z)
                    if i not in [w[0] for w in r]: r.append((i, (a * ku, s[z])))
                if len(r) < 3: continue
                if sf.d: r = r[::-1]
                F.append(tuple(w[0] for w in r)); U.append([w[1] for w in r])
    return obj("pi", V, F, m, U, [min(1, max(0, zf(p.z))) for p in V], None, suave)
def revA(P, A, m, zn, suave=30, **k):
    """Perfil (r, z) girado por una lista de azimutes (sigue las facetas de la piel). La cara visible queda a la derecha del recorrido: subiendo mira afuera, bajando mira al eje."""
    c = abs(A[-1] - A[0] - TAU) < 1e-6; return sup([[(r * faceta(a) * math.cos(a), r * faceta(a) * math.sin(a), z) for a in (A[:-1] if c else A)] for r, z in P], m, zn, cerrar=c, suave=suave, **k)
class Boca:
    """Abertura de esquinas redondas en una cascara: lados en los azimutes a0 y a1, de z0 a z1, radio de esquina ro; g la achica parejo (luz de la puerta)."""
    def __init__(s, rf, a0, a1, z0, z1, ro, g=0.0, k=6):
        s.rf, s.a0, s.a1, s.z0, s.z1, s.ro, s.g = rf, a0, a1, z0 + g, z1 - g, ro - g, g; q = [s.ro * (1 - math.cos(t)) for t in lin(0, pi / 2, k + 1)]; s.ze, s.zs = [s.z0 + d for d in q], [s.z1 - d for d in q]
    def da(s, z):
        d = s.z0 + s.ro - z if z < s.z0 + s.ro else z - s.z1 + s.ro if z > s.z1 - s.ro else 0.0; return (s.g + s.ro - math.sqrt(max(0.0, s.ro ** 2 - d * d))) / s.rf(z)
    def col(s, z):
        """Azimutes de las facetas en el ancho de la abertura, recortados por el borde."""
        q = s.da(z); return [min(s.a1 - q, max(s.a0 + q, s.a0 + GR * i)) for i in range(round((s.a1 - s.a0) / GR) + 1)]
    def filas(s, Z): return sorted({round(z, 5) for z in list(Z) + s.ze + s.zs if s.z0 - 1e-6 <= z <= s.z1 + 1e-6})
    def borde(s, Z):
        """Contorno (azimut, z) en sentido antihorario visto de afuera."""
        F = s.filas(Z); u = lambda A: [a for i, a in enumerate(A) if i == 0 or abs(a - A[i - 1]) > 1e-6]; return [(a, F[0]) for a in u(s.col(F[0]))] + [(s.a1 - s.da(z), z) for z in F[1:-1]] + [(a, F[-1]) for a in u(s.col(F[-1]))[::-1]] + [(s.a0 + s.da(z), z) for z in F[1:-1][::-1]]
def huso(rf, C):
    """Marco movil del contorno: (punto, hacia afuera de la abertura sobre la chapa, normal)."""
    K = Cara(rf); Q = [K.punto(a, 0, z) for a, z in C]; n = len(C); G = []
    for i, (p, k) in enumerate(Q): t = ((Q[(i + 1) % n][0] - p).normalized() + (p - Q[i - 1][0]).normalized()).normalized(); b = t.cross(k).normalized(); G.append((p, b, k))
    return G
def barrer(rf, C, S, m, zf, suave=30, tramo=None):
    """Barrido de la seccion S = [(u, v)] por el contorno C: u hacia afuera de la abertura, v segun la normal. Se ve la cara que queda a la derecha del recorrido de S. tramo: (i0, i1) para hacer solo una parte."""
    G = huso(rf, C); G = [G[i % len(G)] for i in range(*tramo)] if tramo else G; return sup([[p + b * u + k * v for p, b, k in G] for u, v in S], m, zf, cerrar=not tramo, suave=suave)
def soldado(rf, C, S, zf, azul=()):
    """Cordon alrededor de una abertura con tramos azulados por el calor: azul = [(m0, m1)] en metros desde el primer punto del contorno."""
    n = len(C); G = [Cara(rf).punto(a, 0, z)[0] for a, z in C]; l = [0.0]
    for i in range(n): l.append(l[-1] + (G[(i + 1) % n] - G[i]).length)
    m = ["titanio_quemado" if any(a <= (l[i] + l[i + 1]) / 2 % l[-1] <= b for a, b in azul) else "inox_usado" for i in range(n)]; O = []; i = 0
    while i < n:
        j = i
        while j < n and m[j] == m[i]: j += 1
        O.append(barrer(rf, C, S, m[i], zf, 30, (i, j + 1))); i = j
    return O
def azulado(rf, z, zf, arco=None, w=.09, m="librea_inox"):
    """Zona afectada por el calor a los dos lados de una soldadura circunferencial, con el cordon repasado encima."""
    k = abs(_punto(rf, 0, 0, z)[1].x); p = [_punto(rf, 0, 0, z + t * k, o)[0] for t, o in ((-w / 2, -.002), (-w / 2 + .012, .0045), (w / 2 - .012, .0045), (w / 2, -.002))]; i0, i1 = (round(arco[0] / GR), round(arco[1] / GR)) if arco else (0, 64)
    return [rev([(q.x, q.z) for q in p], "titanio_quemado", max(1, i1 - i0), zf(z), 30, ang=(i0 * GR, i1 * GR)), cordon_rf(rf, z, m, .06, .0105, zf, 64, arco)]
def sitios(rf, C, u, v, paso, zf, inv=False):
    """Puntos cada 'paso' metros a lo largo del contorno, corridos (u, v), con su normal y zona."""
    G = huso(rf, C); P = [p + b * u + k * v for p, b, k in G]; n = len(P); l = [(P[(i + 1) % n] - P[i]).length for i in range(n)]; T = sum(l); N = max(4, round(T / paso)); r = []; i = 0; ac = 0.0
    for j in range(N):
        t = T * j / N
        while ac + l[i] < t: ac += l[i]; i += 1
        q = (t - ac) / max(l[i], 1e-9); k = G[i][2].lerp(G[(i + 1) % n][2], q).normalized(); p = P[i].lerp(P[(i + 1) % n], q); r.append((p, -k if inv else k, zf(p.z)))
    return r
def poner(o, p, x, z, zn=None):
    """Objeto(s) con sus ejes locales X y Z llevados a las direcciones x y z, con el origen en p."""
    z = V3(z).normalized(); x = V3(x); x = (x - z * x.dot(z)).normalized(); y = z.cross(x); M = Matrix.Translation(V3(p)) @ Matrix(((x.x, y.x, z.x), (x.y, y.y, z.y), (x.z, y.z, z.z))).to_4x4()
    for q in plano(o):
        q.data.transform(M); q.data.update()
        if zn is not None: Zc(q, zn)
    return o
def sobre(o, sf, ang, z, zn=0.0, s=0.0, off=0.0, giro=0.0):
    """Herraje modelado con +Z saliendo de la chapa e +Y hacia arriba, apoyado en la cara sf."""
    p, n = _punto(sf, ang, s, z, off); x = V3((0, 0, 1)).cross(n).normalized(); y = n.cross(x); c, q = math.cos(giro), math.sin(giro); return poner(o, p, x * c + y * q, n, zn(p.z) if callable(zn) else zn)
def perfilado(S, a, b, x, m, za=0.0, zb=0.0, suave=25):
    """Barra recta de seccion S = [(x, y)] (antihoraria) entre a y b; x: direccion del eje X de la seccion."""
    a, b = V3(a), V3(b); t = (b - a).normalized(); x = V3(x); x = (x - t * x.dot(t)).normalized(); y = t.cross(x); n = len(S); vs = [p + x * u + y * v for p in (a, b) for u, v in S]; fs = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    return obj("pf", vs, fs, m, None, [za] * n + [zb] * n, None, suave)
def seccion_i(w, h, e): return [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, -h / 2 + e), (e / 2, -h / 2 + e), (e / 2, h / 2 - e), (w / 2, h / 2 - e), (w / 2, h / 2), (-w / 2, h / 2), (-w / 2, h / 2 - e), (-e / 2, h / 2 - e), (-e / 2, -h / 2 + e), (-w / 2, -h / 2 + e)]
def cuaderna(r, z, prof, ala, A, m, zn, e=.010):
    """Cuaderna en T por dentro de la piel (radio r): alma de 'prof' y ala de ancho 'ala'. Si no da la vuelta entera, las puntas van tapadas."""
    f, a = r - prof, ala / 2; w = f + ala * .28; S = [(r, z + e / 2), (w, z + e / 2), (f, z + a), (f, z - a), (w, z - e / 2), (r, z - e / 2)]; O = [revA(S, A, m, zn)]
    if A[-1] - A[0] < TAU - .01:
        for t, k in ((A[0], 1), (A[-1], -1)): O.append(obj("tc", [(q * math.cos(t), q * math.sin(t), y) for q, y in S], [(0, 1, 4, 5)[::k], (1, 2, 3, 4)[::k]], m, None, [zn] * 6, 25))
    return O
def omega(sf, a, Zs, w, h, m, zf, hundir=.004, punta=0.0):
    """Larguerillo en omega soldado a la cara sf; con punta > 0 los extremos bajan en cuna."""
    z = list(Zs); k = [1.0] * len(z)
    if punta: z = [z[0], z[0] + punta] + [q for q in z[1:-1] if z[0] + punta * 1.5 < q < z[-1] - punta * 1.5] + [z[-1] - punta, z[-1]]; k = [.08] + [1] * (len(z) - 2) + [.08]
    return sup([[_punto(sf, a, s, q, o * f if o > 0 else o)[0] for s, o in ((-w / 2, -hundir), (-w * .30, h), (w * .30, h), (w / 2, -hundir))] for q, f in zip(z, k)], m, zf, suave=30)
def caja_z(w, h, d, m, b=0.0, c=(0, 0)): return caja("cz", (w, h, d), m, (c[0], c[1], d / 2), b, 1)   # apoyada en z = 0, para 'sobre'
def conector(r, m="aluminio_oro", h=None): h = h or r * 1.3; return rev([(r * 1.25, 0), (r * 1.2, r * .28), (r, r * .3), (r * .96, h), (0, h * .8)], m, 6, 0, 30)
def registro(rf, ang, z, w, h, e, m, r, nx, nz, zf, otro="laton", cada=(1,), falta=(), nu=3):
    """Tapa de registro liviana: junta, tapa y bulones de cabeza baja."""
    k = min(w, h) * .10; return [chapa(rf, ang, z, w * 1.07, h * 1.055, e * .35, "goma", nu=nu, zn=zf), chapa(rf, ang, z, w, h, e, m, nu=nu, zn=zf), clavos(contorno(rf, ang, z, w - 2 * k, h - 2 * k, nx, nz, 0, zf, e), r, r * .6, "acero", "hexl", otro=otro, cada=list(cada), falta=falta)]
def rejilla_venteo(rf, ang, z, w, h, zf, n=5, m="inox_usado"):
    """Salida de venteo: marco, fondo oscuro y persiana de laminas inclinadas."""
    O = [chapa(rf, ang, z, w, h, .012, m, .03, 2, 1, zf), chapa(rf, ang, z, w * .82, h * .80, .0135, "hollin", .01, 2, 1, zf)]
    for i in range(n): t = h * .80 * ((i + .5) / n - .5); O.append(sobre(caja("lm", (w * .84, h * .80 / n * .95, .006), m, (0, 0, 0), rot=(.6, 0, 0)), rf, ang, z + t, zf, 0, .020))
    return O

# =============================================================== PUNTA CON PUERTA DE CARGA
A0, A1 = 3 * GR, 29 * GR                                     # jambas de la puerta: queda 1,3 m libre hasta el borde de las losetas
ZB, ZT, RE, LUZ, EP = .62, 10.80, .55, .03, .036             # umbral, dintel, radio de esquina, luz entre hoja y marco, espesor de la pared
ZP = .56                                                     # piso de la bodega
CU = [1.45, 2.85, 4.25, 5.65, 7.05, 8.45, 9.78]              # cuadernas (las de la puerta van a la misma altura)
VI = [.09, 1.90, 3.72, 5.54, 7.36, 9.16, 11.32, 12.72, 14.05, 15.30]   # soldaduras entre virolas
EH = 10.92                                                   # altura del eje de la bisagra
CERR = [1.55, 2.95, 4.35, 5.75, 7.15, 8.55, 9.75]            # cerrojos de cada costado; abajo van en CERB
CERB = [math.radians(a) for a in (38, 64, 90, 116, 142)]
XB = [-1.30, -.45, .45, 1.30]                                # brazos de la bisagra
def geo_nariz():
    D, L = medidas("nariz_carga"); zf = lineal(L); P, rf = perfil_acero(L, VI); return D, L, D / 2, zf, P, rf, rf(EH) + .07
def canto(b, q, v=0.0, u=0.0):
    """Punto del borde de la abertura b en q = ('i'|'d', z) (costados) o ('b', azimut) (umbral): (punto, hacia afuera de la abertura, normal, a lo largo)."""
    a, z = (q[1], b.z0) if q[0] == "b" else ((b.a0 + b.da(q[1]) if q[0] == "i" else b.a1 - b.da(q[1])), q[1]); p, k = Cara(b.rf).punto(a, 0, z); T = V3((-math.sin(a), math.cos(a), 0)); s = k.cross(T); o = {"b": -s, "i": -T, "d": T}[q[0]]; return p + o * u + k * v, o, k, (T if q[0] == "b" else s)
CIERRES = [(l, z) for l in "id" for z in CERR] + [("b", a) for a in CERB]
def cuadro(p, u, v, m, zn=0.0): p, u, v = V3(p), V3(u), V3(v); return obj("cu", [p - u - v, p + u - v, p + u + v, p - u + v], [(0, 1, 2, 3)], m, None, [zn] * 4)
def colchon(sf, ang, z, w, h, e, m, zf, sem=0):
    """Manta aislante cosida entre larguerillos: inflada y despareja, con el borde metido en la pared."""
    q = random.Random(sem); T = [(-1, -.90, q.uniform(-.2, .2), .90, 1) if w > .5 else (-1, -.90, .90, 1), (-1, -.93, q.uniform(-.2, .2), .93, 1)]
    return sup([[_punto(sf, ang, s * w / 2, z + t * h / 2, -.006 if abs(t) > .99 or abs(s) > .99 else e * (1 - .45 * s * s) * (1 - .35 * t * t) * q.uniform(.6, 1.1))[0] for s in T[0]] for t in T[1]], m, zf, suave=75)
def mancha(q, sf, ang, z, w, h, e, zf, prob=.28):
    """A veces, una mancha de uso que sigue la panza de la manta: chorreado desde el borde de arriba, humedad, polvo o aceite."""
    if q.random() > prob: return []
    n = q.choice(("humedad_0", "humedad_1", "negro_chorreado_0", "negro_chorreado_1", "oxido_chorreado_2", "polvo_gris", "aceite_2")); al = min(q.uniform(.45, .80), h * .8); wd = min(al * ib._calco_uv(n)[4], w * .84); y0 = h * .43 - al / 2 if "chorr" in n else q.uniform(-.5, .5) * (h * .86 - al)
    def f(a, b): d, y = (a - .5) * wd, (b - .5) * al + y0; s, t = 2 * d / w, 2 * y / h; return tuple(_punto(sf, ang, d, z + y, e * (1 - .45 * s * s) * (1 - .35 * t * t) * 1.08 + .004)[0])
    return [Zf(ib._calco_malla(n, 3, 4, f), zf)]
def lampara(p, x, z, l, zn, m="luz_fria"):
    """Luminaria de tira: cuerpo de aluminio, difusor y tapas. x: a lo largo; z: hacia donde alumbra."""
    O = [caja("la", (l, .085, .045), "aluminio", (0, 0, .0225)), caja("li", (l - .10, .045, .012), m, (0, 0, .049))] + [caja("tp", (.05, .10, .058), "plastico_negro", (s * (l / 2 - .02), 0, .029)) for s in (-1, 1)]; return poner(O, p, x, z, zn)
def equipo(sf, ang, z, w, h, d, m, zf, sem=0, off=.0, con=3):
    """Caja de aviones: cuerpo, tapa atornillada y conectores abajo."""
    q = random.Random(sem); O = [caja_z(w, h, d, m, .012), caja("tp", (w * .84, h * .80, .012), m, (0, 0, d + .004))] + [caja("pt", (.05, .05, d * .5), "acero", (sx * (w / 2 + .012), sx * h * .36, d * .25)) for sx in (-1, 1)]
    O.append(clavos([(V3((sx * w * .37, sy * h * .35, d + .010)), V3((0, 0, 1))) for sx in (-1, 1) for sy in (-1, 1)], .011, .006, "acero", "rem0", otro="laton", cada=[sem % 4]))
    for i in range(con): c = conector(.022 if i % 2 else .028, "aluminio_oro" if q.random() < .6 else "aluminio_negro"); c.data.transform(Matrix.Translation((w * (-.32 + .64 * i / max(1, con - 1)), -h / 2 + .002, d * .45)) @ Matrix.Rotation(pi / 2, 4, "X")); O.append(c)
    return sobre(O, sf, ang, z, zf, 0, off)
def por(sf, ang, Zs, d, s=0.0): return [_punto(sf, ang, s, z, d)[0] for z in Zs]
def pasamano(sf, ang, z0, z1, d, m, zf, r=.017):
    """Agarradera de cano paralela a la pared, con sus dos patas."""
    zc = zf((z0 + z1) / 2); a, b = _punto(sf, ang, 0, z0)[0], _punto(sf, ang, 0, z1)[0]; n0, n1 = _punto(sf, ang, 0, z0)[1], _punto(sf, ang, 0, z1)[1]
    return Zc([tubo("pm", [a - n0 * .01, a + n0 * d, b + n1 * d, b - n1 * .01], r, m, 6, .05, seg=2)] + [hacia(rev([(r * 2.3, 0), (r * 2.3, .008), (r, .012)], "inox_usado", 8, 0, 30), p, n) for p, n in ((a, n0), (b, n1))], zc)
def placa_yz(P, x, e, m, agujeros=(), bisel=0.0):
    o = placa("py", P, e, m, "YZ", bisel, agujeros); mover(o, (x, 0, 0)); return o
def redondo(y, z, r, t0, t1, n): return [(y + r * math.cos(t), z + r * math.sin(t)) for t in lin(math.radians(t0), math.radians(t1), n)]

def bodega(rf, zf, b, casco):
    """Todo lo de adentro: paredes con cuadernas y larguerillos, piso con anillo de amarre, rieles, escalera, instalaciones, luces, polipasto y domo de techo."""
    W = Cara(rf, EP, True); rw = lambda z: rf(z) - EP; q = azar("bodega"); g = math.radians; O = []; todo = [GR * i for i in range(NC + 1)]; atras = [A1 + GR * i for i in range(39)]; zt = 11.36
    b3 = Boca(rf, A0, A1, ZB, ZT, RE, 0, 3); Zp = [z for r, z in perfil_acero(17)[0] if ZP < z < zt]; Zi = sorted({round(z, 5) for z in [ZP - .02, zt] + b3.ze + b3.zs + Zp}); Zl = [ZP] + Zp[1:-1:2] + [11.0]; PC = lambda a, r, z: V3((r * math.cos(g(a)), r * math.sin(g(a)), z))
    O += [casco(W, Zi, "inox_usado", b=b3)] + [cuaderna(rw(z), z, .16, .11, atras, "inox_usado" if i % 3 == 1 else "inox", zf(z)) for i, z in enumerate(CU)] + [cuaderna(rw(11.05), 11.05, .20, .14, todo, "inox", zf(11.05), .014)]
    O += [omega(W, A1 + GR * (1 + 2 * i), Zl, .13, .055, "inox" if i % 5 else "inox_usado", zf, .02) for i in range(19)]
    # mantas aislantes entre larguerillos, con algunos huecos y una mas nueva
    cel = [A1 + GR * (2 + 2 * i) for i in range(18)]; bz = [ZP] + CU + [10.9]; qm = random.Random(23)
    for i, a in enumerate(cel):
        for j in range(8):
            z0, z1 = bz[j] + .10, bz[j + 1] - .10; zc = (z0 + z1) / 2
            if q.random() < (.30 if j else .55) or (i, j) in {(14, 1), (14, 2), (15, 1), (15, 2), (2, 2), (2, 3), (3, 2), (3, 3), (13, 3), (2, 6), (10, 4), (5, 5), (17, 0), (17, 1), (7, 0), (6, 2)}: continue
            wm = 2 * GR * rw(z1) - .17; O.append(colchon(W, a, zc, wm, z1 - z0, .055, "mli_plata" if q.random() < .07 else "manta", zf, i * 9 + j)); O += [] if i in (1, 16) else mancha(qm, W, a, zc, wm, z1 - z0, .055, zf)
    # piso: placas de aluminio, anillo de amarre con ranuras y bulones
    zp = zf(ZP); O.append(uv_plana(rev([(rw(ZP) + .01, ZP), (3.20, ZP), (2.92, ZP), (1.10, ZP), (0, ZP)], ["aluminio", "inox_usado", "aluminio", "inox_usado"], 64, zp)))
    O += [rev([(3.24, ZP), (3.225, ZP + .042), (3.215, ZP + .045), (2.905, ZP + .045), (2.895, ZP + .042), (2.88, ZP)], "acero", 64, zp, 25), clavos(aro(3.17, ZP + .045, 32, .05, "Z", zp), .019, .012, "acero_oscuro", "hexl", otro="laton", cada=[7, 23], falta=[15], lados=5), rev([(1.13, ZP), (1.12, ZP + .012), (1.0, ZP + .012), (.98, ZP)], "acero", 32, zp, 25)]
    for i in range(24):
        a = TAU * (i + .5) / 24; c, s = math.cos(a), math.sin(a); O.append(cuadro((3.03 * c, 3.03 * s, ZP + .0465), (.020 * c, .020 * s, 0), (-.075 * s, .075 * c, 0), "hollin", zp))
    for i in range(8):
        a = TAU * (i + .5) / 8
        for r0, r1 in ((1.18, 2.86), (3.27, 4.30)): O.append(rad([caja("rl", (r1 - r0, .10, .018), "aluminio", ((r0 + r1) / 2, 0, .009)), caja("rn", (r1 - r0 - .04, .022, .004), "hollin", ((r0 + r1) / 2, 0, .018))], a, 0, ZP, zp))
    for i in range(10):
        a = TAU * (i + .25) / 10; O.append(rad([caja("bp", (.16, .13, .014), "inox_usado", (0, 0, .007)), tubo("an", [(.055 * math.cos(t), .02, .012 + .07 * math.sin(t)) for t in lin(-.1, pi + .1, 6)], .011, "acero", 4, tapas=False)], a, 3.88, ZP, zp))
    O.append(rad([caja("es", (.62, .74, .014), "aluminio", (0, 0, .007), .004, 1), tubo("ma", [(-.18, -.06, .012), (-.18, -.06, .05), (-.18, .06, .05), (-.18, .06, .012)], .008, "acero", 5, .02, seg=2), clavos([(V3((sx * .27, sy * .33, .014)), V3((0, 0, 1))) for sx in (-1, 1) for sy in (-1, 0, 1)], .011, .006, "acero", "hexl", otro="laton", cada=[2])], g(270), 3.62, ZP, zp))
    O += [calp("no_pisar", (.95, -3.62, ZP + .003), (0, 0, 1), .16, .2, zp), calp("zona_carga", (0, 2.45, ZP + .003), (0, 0, 1), .30, pi, zp), calp("flecha", (0, 1.7, ZP + .003), (0, 0, 1), .34, pi / 2, zp), calp("rasponazo_1", (1.5, 1.5, ZP + .003), (0, 0, 1), .42, .8, zp), calp("aceite_1", (-2.05, .05, ZP + .003), (0, 0, 1), .75, 0, zp), calp("rasponazo_0", (-2.72, 2.72, ZP + .003), (0, 0, 1), .32, 2.3, zp), calp("polvo_gris", (2.05, 0, ZP + .003), (0, 0, 1), .75, 1.6, zp)]
    # dos rieles guia verticales con rodillos, sostenidos de las cuadernas
    rr = 3.345; bt = .15
    for a in (236.25, 303.75):
        t = V3((-math.sin(g(a)), math.cos(g(a)), 0)); z1 = 8.78; O.append(perfilado(seccion_i(.15, bt, .016), PC(a, rr + bt / 2, ZP + .012), PC(a, rr + bt / 2, z1), t, "acero_estructura", zp, zf(z1)))
        O += [rad(caja("bs", (.30, .28, .016), "inox_usado", (0, 0, .008)), g(a), rr + bt / 2, ZP, zp), rad(caja("tp", (.20, .18, .03), "pintura_amarilla", (0, 0, 0), .006, 1), g(a), rr + bt / 2, z1, zf(z1))]
        for z in CU[:5]:
            f = rw(z) - .16; zc = zf(z); O += Zc([viga("br", PC(a, rr + bt - .005, z), PC(a, f + .02, z), .07, .10, "acero_estructura"), viga("dg", PC(a, rr + bt - .005, z + .50), PC(a, f + .02, z + .05), .045, .045, "acero_estructura"), rad(caja("pl", (.018, .20, .22), "inox_usado", (0, 0, 0)), g(a), f - .004, z)], zc)
        n = 13
        for i in range(n): z = mezcla(ZP + .45, z1 - .35, i / (n - 1)); ro = rev([(0, -.045), (.036, -.045), (.036, .045), (0, .045)], "plastico_negro", 6, 0, 65); O.append(Zc(poner(ro, PC(a, rr - .012, z), (0, 0, 1), t), zf(z)))
    # escalera de mano
    Ze = [ZP] + [z for z in Zl if .9 < z < 10.1] + [10.35]; O += [tubo("es", por(W, g(270), Ze, .27, s), .022, "aluminio", 6, zonas=[zf(z) for z in Ze]) for s in (-.21, .21)]
    for i in range(32): z = ZP + .32 + .30 * i; p = por(W, g(270), [z], .27, -.21) + por(W, g(270), [z], .27, .21); O.append(Zc(tubo("pe", p, .014, "aluminio", 5, tapas=False), zf(z)))
    for z in CU:
        for s in (-.21, .21): O.append(Zc(viga("so", por(W, g(270), [z], .15, s)[0], por(W, g(270), [z], .27, s)[0], .03, .03, "acero"), zf(z)))
    # bandejas de cables a los dos lados, con mazos flojos entre precintos
    for a, m5 in ((354.4, ("goma", "plastico_naranja", "goma", "plastico_azul", "goma")), (185.6, ("goma", "plastico_gris", "plastico_naranja", "goma", "goma_roja"))):
        Zb = [ZP + .02] + CU + [10.6]; O.append(sup([[_punto(W, g(a), s, z, d)[0] for s, d in ((-.17, .235), (-.17, .175), (.17, .175), (.17, .235))] for z in Zb], "rejilla", zf, suave=25))
        for i, m in enumerate(m5):
            r = (.021, .015, .026, .013, .018)[i]; Zk = Zb; O.append(tubo("cb", [_punto(W, g(a), -.12 + .058 * i + q.uniform(-.014, .014), z, .182 + r)[0] for z in Zk], r, m, 5, zonas=[zf(z) for z in Zk], tapas=False))
        for z in CU[:-1]: O.append(sobre([caja("ps", (.35, .035, .012), "plastico_blanco", (0, .02, .235)), caja("ag", (.05, .05, .08), "acero", (.19, 0, .19)), caja("ag", (.05, .05, .08), "acero", (-.19, 0, .19))], W, g(a), z, zf))
    # mazo horizontal sobre una cuaderna y conducto de aire flexible con zunchos
    for i, (m, r) in enumerate((("goma", .022), ("plastico_naranja", .016))): O.append(Zc(tubo("mh", [((rw(7.05) - .055 - .05 * i) * math.cos(a), (rw(7.05) - .055 - .05 * i) * math.sin(a), 7.055 + r + (.012 if k % 3 == 1 else 0)) for k, a in enumerate(lin(g(187), g(353), 19))], r, m, 4, tapas=False), zf(7.05)))
    Zd = [ZP + .02, 1.1, 1.75, 2.4, 3.1, 3.8, 4.5, 5.2, 5.9, 6.45]; O.append(tubo("ai", por(W, g(219.4), Zd, .335), [.15 + .006 * (i % 2) for i in range(10)], "nylon_blanco", 10, zonas=[zf(z) for z in Zd]))
    for z in (1.45, 2.85, 4.25, 5.65): p, n = _punto(W, g(219.4), 0, z, .335); O.append(Zc(hacia(rev([(.158, -.03), (.168, 0), (.158, .03)], "acero", 12, 0, 20), p, V3((0, 0, 1)) + V3((n.x, n.y, 0)) * .08), zf(z)))
    p, n = _punto(W, g(219.4), 0, 6.45, .335); O.append(Zc([hacia(rev([(.165, -.10), (.165, .02), (.10, .10), (0, .11)], "plastico_gris", 12, 0, 30), p, (0, 0, 1)), hacia(rev([(.10, 0), (.115, .10), (.13, .12), (.10, .11), (0, .07)], ["plastico_gris", "plastico_gris", "aluminio", "hollin"], 12, 0, 30), p + n * .12, n)], zf(6.45)))
    # cajas de equipos con sus cables a la bandeja
    E = [(343.1, 1.95, .52, .62, .24, "aluminio_negro"), (343.1, 2.48, .52, .30, .20, "pintura_gris_osc"), (331.9, 2.15, .50, .92, .26, "aluminio"), (331.9, 3.55, .48, .66, .22, "aluminio_negro"), (343.1, 3.40, .46, .44, .18, "aluminio_oro"), (343.1, 3.92, .46, .34, .20, "pintura_gris_osc"), (196.9, 3.55, .52, .80, .24, "pintura_gris_osc"), (208.1, 3.32, .46, .42, .20, "aluminio_negro"), (208.1, 3.86, .46, .40, .20, "aluminio"), (196.9, 4.95, .50, .70, .22, "aluminio_negro"), (208.1, 5.0, .44, .56, .20, "aluminio_oro")]
    for i, (a, z, w, h, d, m) in enumerate(E):
        O += plano(equipo(W, g(a), z, w, h, d, m, zf, i, .03, 3)); s = 1 if a > 270 else -1; ab = 354.4 if a > 270 else 185.6; z0 = z - h / 2 - .06
        for j in range(2): p0 = _punto(W, g(a), (-.32 + .64 * j) * w, z0 + .01, .03 + d * .45)[0]; p1 = _punto(W, g(ab), s * (.13 - .05 * j), z0 - .20 - .06 * j, .22)[0]; O.append(Zc(tubo("cq", bez(p0, p0 - V3((0, 0, .22 + .05 * j)), p1 + (p0 - p1) * .4 - V3((0, 0, .16)), p1, 5), .013 + .004 * j, "goma" if (i + j) % 3 else "plastico_naranja", 4, tapas=False), zf(z)))
    # luces de tira debajo de las cuadernas y del dintel
    for z, A in ((4.25, (197, 253, 287, 343)), (7.05, (197, 225, 253, 287, 315, 343)), (9.78, (205, 251, 289, 335))):
        for a in A: r = rw(z) - .115; O += plano(lampara(PC(a, r, z - .006), (-math.sin(g(a)), math.cos(g(a)), 0), (-.25 * math.cos(g(a)), -.25 * math.sin(g(a)), -1), .62, zf(z)))
    for a in (58, 90, 122): r = rw(11.05) - .20; O += plano(lampara(PC(a, r, 11.02), (-math.sin(g(a)), math.cos(g(a)), 0), (-.8 * math.cos(g(a)), -.8 * math.sin(g(a)), -1), .62, zf(11.05)))
    # techo: domo del tanque de cabecera, con soldaduras, brida y cano de bajada
    zd, rd, hd = 11.36, rw(11.36), .80; fd = rf_domo(rd, zd, hd); O += [domo(rd, zd, hd, "inox", 40, 5, zf(11.2), abajo=True), cordon_rf(fd, alt_domo(rd, zd, hd, rd * .68, True) - .004, "inox_usado", .06, .010, zf(11.2), 40)] + [Zc(sup([[V3((r_ * math.cos(a) - d * math.sin(a), r_ * math.sin(a) + d * math.cos(a), alt_domo(rd, zd, hd, r_, True) - o)) for d, o in ((-.03, -.002), (0, .012), (.03, -.002))] for r_ in lin(rd * .70, rd * .97, 5)], "inox_usado", 0, suave=60), zf(11.2)) for a in lin(g(3.75), TAU + g(3.75), 9)[:-1]]
    br = [rev([(.34, -.05), (.34, .03), (.30, .045), (.15, .045), (.15, .16), (.20, .165), (.20, .20), (0, .20)], "inox_usado", 24, 0, 30), clavos(aro(.25, .045, 10, .1, "Z"), .018, .014, "acero", "hexl", otro="laton", cada=[3])]; hacia(br, V3((0, -.55, alt_domo(rd, zd, hd, .55, True))), V3((0, -.06, -1))); O += Zc(br, zf(11.2))
    Zc_ = [9.6, 8.45, 7.05, 5.65, 4.25, 2.85, 1.45, 1.0]; pv = por(W, g(281.25), Zc_, .245); O.append(tubo("bj", [(0, -.55, 10.42), (0, -.55, 10.22), (0, -1.0, 10.18), (.42, -2.35, 10.05), tuple(pv[0] + V3((0, 0, .22)))] + pv + [tuple(pv[-1] - V3((0, 0, .46)))], .062, "inox_pulido", 8, 0, zonas=[zf(10.8)] * 2 + [zf(10.2)] * 2 + [zf(9.8)] + [zf(z) for z in Zc_] + [zp]))
    for z in CU[:-1]: p, n = _punto(W, g(281.25), 0, z, .245); O.append(Zc([hacia(rev([(.063, -.03), (.075, 0), (.063, .03)], "acero", 9, 0, 20), p, (0, 0, 1)), viga("pi", p - n * .06, p - n * .10, .06, .05, "acero")], zf(z)))
    # polipasto sobre una viga que llega al dintel
    zv = 10.02; zz = zf(zv); O += Zc([perfilado(seccion_i(.15, .24, .018), (0, -3.13, zv), (0, 2.86, zv), (1, 0, 0), "pintura_amarilla"), viga("cg", (0, 2.72, zv + .10), (0, 2.70, 11.0), .07, .07, "acero_estructura")] + [viga("cg", (s * .03, -1.2, zv + .11), (s * 1.35, -2.0, 10.98), .05, .05, "acero_estructura") for s in (-1, 1)] + [viga("cg", (s * .03, 1.5, zv + .11), (s * 1.75, 1.62, 11.0), .05, .05, "acero_estructura") for s in (-1, 1)] + [caja("tp", (.17, .03, .26), "goma", (0, y, zv)) for y in (2.85, -3.0)], zz)
    y = -.35; O += Zc([caja("ca", (.05, .42, .20), "acero_oscuro", (s * .105, y, zv - .10), .012, 1) for s in (-1, 1)] + [poner(rev([(0, 0), (.045, 0), (.045, .03), (0, .03)], "acero", 10, 0, 30), (s * .080, y + d, zv - .085), (0, 1, 0), (-s, 0, 0)) for s in (-1, 1) for d in (-.14, .14)] + [caja("mo", (.30, .36, .24), "pintura_amarilla", (0, y, zv - .31), .025, 2), poner(rev([(0, 0), (.10, 0), (.105, .02), (.105, .24), (.09, .27), (0, .28)], "pintura_gris_osc", 14, 0, 30), (.15, y, zv - .31), (0, 0, 1), (1, 0, 0)), caja("cj", (.12, .20, .18), "aluminio_negro", (-.21, y, zv - .31), .01, 1)] + [tubo("cb", [(s * .035, y, zv - .43), (s * .03, y, zv - .72)], .008, "acero", 5) for s in (-1, 1)] + [caja("bl", (.16, .10, .16), "pintura_amarilla", (0, y, zv - .78), .02, 1), tubo("ga", [(0, y, zv - .85), (0, y, zv - .93), (.055, y, zv - .99), (.045, y, zv - 1.06), (-.02, y, zv - 1.085), (-.07, y, zv - 1.04)], [.018, .018, .024, .024, .018, .010], "acero", 7)], zz)
    O += [calp("max_carga", (.0765, .7, zv - .005), (1, 0, 0), .13, 0, zz), calp("max_carga", (-.0765, .7, zv - .005), (-1, 0, 0), .13, 0, zz)]
    # cosas de uso: matafuego, eslingas colgadas, agarraderas amarillas junto a las jambas
    ex = [rev([(0, 0), (.07, 0), (.075, .02), (.075, .38), (.05, .45), (.03, .47), (.03, .51), (0, .51)], "plastico_rojo", 12, 0, 35), caja("vm", (.05, .10, .05), "acero_oscuro", (0, 0, .53)), tubo("mg", [(.02, .02, .53), (.11, .03, .49), (.115, .03, .28), (.088, .02, .14)], .010, "goma", 5, .04, seg=2), rev([(.077, .24), (.081, .245), (.081, .275), (.077, .28)], "acero", 12, 0, 30)]
    for o in ex: o.data.transform(Matrix.Translation(PC(365.6, rw(1.0) - .10, .92)))
    O += Zc(ex, zf(1.1)) + [cals("extintor", W, g(365.1), 1.78, .13, 0, zf)]
    for i, (a, m) in enumerate(((174.4, "tela_naranja"), (174.4, "kevlar"), (365.6, "tela_naranja"))):
        z = 4.10 - .02 * i; s = -.16 + .22 * i if i < 2 else 0
        for k, t0 in ((0, 0), (1, 0), (0, .5), (1, .5)):   # las dos caras de cada tramo de la eslinga, separadas 6 mm
            F = []
            for t in lin(t0, t0 + .5, 7): w = math.sin(pi * t); F.append([_punto(W, g(a), s + (t - .5) * .10 + d, z - (.95 - .2 * i) * w ** .6 - .02 * math.sin(9 * t), .20 + .05 * math.sin(6 * t + i) - .006 * k)[0] for d in (-.03, .03)])
            o = sup(F, m, 0, suave=80); p = o.data.polygons[3]
            if (p.normal.dot(V3((-p.center.x, -p.center.y, 0))) > 0) == bool(k): o.data.flip_normals()
            O.append(Zc(o, zf(z)))
        O += [sobre(tubo("gc", [(0, 0, 0), (0, 0, .22), (0, .05, .25)], .010, "acero", 5, .03, seg=2), W, g(a), z, zf, s)]
    for a in (8.4, 171.6):
        for z in (2.15, 5.0): O += pasamano(Cara(lambda z_: rf(z_) - EP, 0, True), g(a), z - .38, z + .38, .11, "pintura_amarilla", zf)
    O += [cals("acceso", W, g(253.1), 1.12, .13, 0, zf), cals("zona_carga", W, g(320.6), 5.0, .145, 0, zf, sep=.01), cals("peligro", W, g(196.9), 9.2, .20, 0, zf), cals("aprobado", W, g(241.9), 3.3, .15, .05, zf), cals("num_2", W, g(286.9), 6.3, .55, 0, zf), cals("oxido_chorreado_1", W, g(230.6), 7.6, .9, 0, zf), cals("alto_voltaje", W, g(331.9), 4.05, .16, 0, zf)]
    return O

@pieza("nariz_carga")
def nariz_carga(id):
    D, L, R, zf, P, rf, yh = geo_nariz(); g = math.radians; golpes = [(5.1, 3.9, .9, .030), (4.1, 7.6, .8, .024), (1.55, 13.4, .7, .020), (.13, 5.6, .45, .014), (.9, 12.2, .5, .012)]
    b = Boca(rf, A0, A1, ZB, ZT, RE); Z = [z for i, (_, z) in enumerate(P) if .09 <= z < L - .5 and not 15.62 < z < 16.15] + [q for h in golpes for q in lin(h[1] - h[2] * .5, h[1] + h[2] * .5, 2)] + [L - .38]; Zs = sorted({round(z, 5) for z in Z + b.ze + b.zs}); C = b.borde(Zs); todo = [GR * i for i in range(NC + 1)]; atras = [A1 + GR * i for i in range(NC - 26 + 1)]
    def casco(sf, F, m, golpes=None, b=b):
        fino = {round(z, 5) for z in b.ze[1:-1] + b.zs[1:-1]}; T = [[(z, todo) for z in F if z <= ZB + 1e-6], [(z, atras) for z in F if ZB - 1e-6 <= z <= ZT + 1e-6 and z not in fino], [(z, todo) for z in F if z >= ZT - 1e-6]]
        for ze in (b.ze, b.zs[::-1]): T += [[(round(z, 5), [min(A0 + GR * i, A0 + b.da(z)) for i in range(4)]) for z in ze], [(round(z, 5), [max(A1 - GR * i, A1 - b.da(z)) for i in range(4)][::-1]) for z in ze]]
        o = tiras(sf, T, m, zf); return abollar(o, golpes) if golpes else o
    O = [o for o in base_nariz(R, "inox", .04, .09, 72, .014, "inox_usado", p=.16, rw=rf(.09)) if not o.name.startswith("cl")] + [clavos(aro(R, .047, 72, .02, zn=0), .014, .0085, "acero", "hexl", otro="laton", cada=[14, 63], falta=[39]), casco(Cara(rf), Zs, "librea_inox", golpes)]
    # marco de la abertura: refuerzo con halo de soldadura, jamba, burlete y caja interior
    O += soldado(rf, C, [(.272, -.002), (.258, .007), (.236, .004)], zf, [(3.9, 5.6), (10.3, 12.7), (17.2, 18.6), (20.6, 23.4), (28.4, 29.6), (34.0, 36.4)]) + [barrer(rf, C, [(.24, -.002), (.232, .013), (0, .013), (0, -.17), (.13, -.17), (.13, -EP - .002)], ["inox_usado"] * 2 + ["inox"] * 3, zf), barrer(rf, C, [(0, -.112), (-.021, -.127), (0, -.142)], "goma", zf, 60), clavos(sitios(rf, C, .205, .013, .42, zf), .016, .009, "acero", "rem0", otro="laton", cada=[8, 41, 77])]
    for c in CIERRES: p, o, k, t = canto(b, c, -.075); O.append(Zc([hacia(rev([(.052, 0), (.048, .008), (.034, .008), (0, .0082)], ["acero", "acero", "hollin"], 6, 0, 30), p, -o)], zf(p.z)))
    # soldaduras: las que cruzan la puerta siguen en la hoja a la misma altura
    dz = lambda i: VI[i] < ZT and VI[i + 1] > ZB
    for i, z in enumerate(VI[1:]): O.append(cordon_rf(rf, z, "inox_usado" if i % 3 == 1 else "librea_inox", .06, .006, zf, 64, (A1, A0 + TAU) if z < ZT + .3 else None))
    for i in range(len(VI) - 1):
        for k in range(5):
            a = (.35 + TAU * (k + (.5 if i % 2 else 0) + .13 * (i % 3)) / 5) % TAU
            if dz(i) and A0 - .09 < a < A1 + .09: continue
            O.append(costura(rf, a, VI[i] + .01, VI[i + 1] - .01, "inox_usado" if (i + k) % 4 == 2 else "librea_inox", .06, .006, zf, 3))
    O += [costura(rf, .2 + TAU * i / 12, VI[-1] + .03, L - .40, "librea_inox", .05, .005, zf, 7) for i in range(12)] + [*azulado(rf, VI[-1], zf), *azulado(rf, VI[-3], zf, (.6, 1.7)), rev([(rf(L - .40) + .004, L - .41), (rf(L - .385) + .012, L - .385), (rf(L - .08) + .012, L - .08), (.11, L + .010), (0, L + .012)], "inox_usado", 32, zf, 50)]
    # bisagra: cuatro soportes, eje y dos motorreductores
    zh = zf(EH); ys = lambda x, z: math.sqrt(rf(z) ** 2 - x * x)
    for x in XB:
        a = math.atan2(ys(x, 11.25), x); O.append(chapa(rf, a, 11.27, .34, .46, .012, "inox_usado", .05, 2, 3, zh))
        P_ = [(ys(x, 11.47) - .012, 11.47), (ys(x, 11.08) - .012, 11.08)] + redondo(yh, EH, .078, -125 if abs(x) < 1 else -100, 85, 8) + [((yh + ys(x, 11.47)) / 2 + .012, 11.30)]
        for d in (-.066, .066): O.append(Zc(placa_yz(P_, x + d, .028, "inox_usado"), zh))
        O.append(Zc([tubo("pe", [(x - .115, yh, EH), (x + .115, yh, EH)], .040, "acero_oscuro", 10), tubo("pe", [(x - .092, yh, EH), (x + .092, yh, EH)], .058, "acero", 6)], zh))
    O.append(Zc(tubo("ej", [(-1.62, yh, EH), (1.62, yh, EH)], .034, "acero", 12), zh))
    for x in (-.875, .875):
        o = [rev([(0, -.235), (.074, -.235), (.074, -.20), (.092, -.195), (.092, -.165), (.082, -.16), (.082, .16), (.092, .165), (.092, .195), (.074, .20), (.074, .235), (0, .235)], ["acero"] * 4 + ["pintura_gris_osc"] * 3 + ["acero"] * 4, 18, 0, 25), clavos(aro(.083, .195, 8, .1, "Z") + aro(.083, -.195, 8, .1, "-Z"), .007, .006, "acero_oscuro", "hexl", otro="laton", cada=[3])]; poner(o, (x, yh, EH), (0, 0, 1), (1, 0, 0)); y2 = ys(x, 11.2)
        O += Zc(o + [placa_yz([(y2 - .01, 11.36), (y2 + .05, 11.05), (yh - .03, EH + .04), (yh + .05, EH + .05), (yh + .03, EH + .13), (y2 + .10, 11.36)], x, .22, "inox_usado"), poner([rev([(0, 0), (.062, 0), (.062, .015), (.055, .02), (.055, .20), (.045, .215), (0, .215)], "pintura_gris_osc", 14, 0, 30), conector(.018)], (x + .02, yh + .03, EH + .075), (1, 0, 0), (0, .25, 1))], zh)
        O.append(Zc(tubo("cm", bez((x + .04, yh + .10, EH + .27), (x + .10, yh + .12, EH + .42), (x + .24, y2 + .12, 11.42), (x + .26, ys(x + .26, 11.55) - .02, 11.55), 7), .013, "goma", 6), zh))
    # orejas de izaje, registros, valvulas de venteo, agarraderas y placas con tinte de calor: todo del lado de la puerta, fuera de las losetas
    for a in (g(7.6), g(172.4)): O += [chapa(rf, a, 9.62, .52, .56, .016, "inox_usado", .09, 3, 3, zf), rad(placa("or", [(-.02, -.20), (.10, -.16), (.17, 0), (.10, .16), (-.02, .20)], .05, "inox_usado", "XZ", 0, [[(.095 + .045 * math.cos(t), .045 * math.sin(t)) for t in lin(0, TAU, 11)[:-1]]]), a, rf(9.62) + .01, 9.62, zf(9.62), -.23)]
    O += registro(rf, g(9.3), 1.62, .52, .66, .014, "inox_usado", .014, 4, 5, zf) + registro(rf, g(170.9), 2.75, .46, .46, .014, "inox_usado", .014, 4, 4, zf, otro="titanio_quemado") + valvula(rf, g(68), 12.25, .15, zf(12.25), "inox", "hollin", 0, False) + rejilla_venteo(rf, g(79), 12.25, .42, .34, zf) + rejilla_venteo(rf, g(170.6), 5.05, .46, .40, zf)
    for a in (g(10.4), g(169.6)): O += pasamano(Cara(rf), a, 3.55, 4.25, .10, "inox_pulido", zf)
    O += [chapa(rf, 5.05, 3.85, 1.25, .95, .008, "inox_usado", .14, 6, 3, zf, .04), chapa(rf, g(128), 13.55, .95, .70, .009, "librea_inox", .10, 6, 4, zf, .05), chapa(rf, g(128), 13.55, 1.00, .75, .005, "titanio_quemado", .12, 6, 4, zf, .05), chapa(rf, g(40), 14.6, .62, .48, .007, "inox_usado", .08, 5, 3, zf, .05)]
    O += [cals("serie_2", rf, g(96), 13.5, .36, 0, zf), cals("izar", rf, g(7.6), 9.10, .15, 0, zf), cals("izar", rf, g(172.4), 9.10, .15, 0, zf), cals("inspeccion", rf, g(9.6), 2.18, .13, 0, zf), cals("venteo", rf, g(72), 11.88, .16, 0, zf), cals("negro_chorreado_1", rf, g(68), 11.75, .8, 0, zf), cals("oxido_chorreado_0", rf, g(172.4), 8.75, .8, 0, zf), cals("oxido_chorreado_2", rf, g(9.5), 1.0, .6, 0, zf), *[cals("hollin_1" if i % 2 else "hollin_0", rf, g(a), 16.60 - h * .43, h, pi, zf, .95, nv=10) for i, (a, h) in enumerate(((38, 1.15), (92, 1.5), (147, 1.2)))], cals("quemadura_0", rf, g(62), VI[-3], .6, 0, zf, sep=.008), cals("rasponazo_1", rf, g(90), .33, .30, 0, zf), cals("mano", rf, g(12.5), 1.12, .17, .3, zf), cals("no_pisar", rf, g(87.4), 11.92, .15, 0, zf)]
    # umbral pintado a rayas
    for i in range(6): a0 = g(34 + 19 * i); w = 15.5; O.append(Zc(ib._calco_malla("rayas", 4, 1, lambda u, v, a0=a0: tuple(Cara(rf).punto(a0 + g(w) * u, 0, ZB, -.012 - .155 * v)[0] + V3((0, 0, .002)))), zf(ZB)))
    O += bodega(rf, zf, b, casco)
    return [pz(id, O, [("puerta", (0, yh, EH)), ("carga", (0, 0, ZP + .06))], ao=1.6, extra=dict(zonas=dict(abajo=0, arriba=1, puerta=round(zf(EH), 5), carga=round(zf(ZP), 5)), puerta=ABRE)), puerta()]

def puerta():
    """Hoja de la puerta: piel con las soldaduras de la nariz, marco, costillas, larguerillos, mantas, cerrojos con su varillaje y brazos de bisagra."""
    D, L, R, zf, P, rf, yh = geo_nariz(); g = math.radians; h = Boca(rf, A0, A1, ZB, ZT, RE, LUZ); golpes = [(1.62, 5.0, 1.1, .030), (2.35, 8.3, .7, .022), (.72, 3.2, .7, .020)]; W = Cara(rf, EP, True); rw = lambda z: rf(z) - EP; q = azar("hoja")
    Z = [z for _, z in P] + [t for k in golpes for t in lin(k[1] - k[2] * .8, k[1] + k[2] * .8, 4)]; F = h.filas(Z); C = h.borde(Z); h3 = Boca(rf, A0, A1, ZB, ZT, RE, LUZ, 3); Fi = h3.filas([z for _, z in perfil_acero(17)[0]])
    O = [abollar(tiras(Cara(rf), [[(z, h.col(z)) for z in F]], "librea_inox", zf), golpes), tiras(W, [[(z, h3.col(z)) for z in Fi]], "inox_usado", zf)]
    O += [barrer(rf, C, [(-.14, -EP - .002), (-.14, -.15), (0, -.15), (0, .010), (-.16, .010), (-.166, -.002)], ["inox", "inox", "inox", "inox_usado", "inox_usado"], zf), *soldado(rf, C, [(-.158, .004), (-.180, .007), (-.194, -.002)], zf, [(1.6, 2.5), (6.6, 8.1), (12.4, 14.8), (21.4, 22.9), (27.8, 30.0), (37.2, 38.4)]), clavos(sitios(rf, C, -.045, .010, .42, zf), .015, .008, "acero", "rem0", otro="laton", cada=[5, 33, 62])]
    # soldaduras a la altura de las de la nariz
    for i, z in enumerate(VI[1:-1]):
        if ZB < z < ZT: O.append(cordon_rf(rf, z, "inox_usado" if i % 3 == 1 else "librea_inox", .06, .006, zf, 64, (A0 + GR, A1 - GR)))
    for i in range(6):
        for k, a in enumerate((g(38 + 9 * (i % 3)), g(88 - 7 * (i % 2)), g(133 + 6 * (i % 3)))): z0, z1 = max(ZB + .22, VI[i] + .01), min(ZT - .22, VI[i + 1] - .01); O.append(costura(rf, a, z0, z1, "inox_usado" if (i + k) % 4 == 2 else "librea_inox", .06, .006, zf, 3))
    # costillas, larguerillos y mantas
    for i, z in enumerate(CU): O.append(cuaderna(rw(z), z, .118, .10, h.col(z), "inox_usado" if i % 3 == 0 else "inox", zf(z)))
    lg = [g(a) for a in (33.75, 50.625, 67.5, 84.375, 95.625, 112.5, 129.375, 146.25)]; Zl = [ZB + .10] + [z for _, z in perfil_acero(17)[0] if ZB + .3 < z < ZT - .3] + [ZT - .10]; O += [omega(W, a, Zl[:1] + Zl[2:-1:2] + Zl[-1:], .13, .055, "inox", zf, .02) for a in lg]
    bz = [ZB + .10] + CU + [ZT - .10]; lc = [g(23)] + lg + [g(157)]; qm = random.Random(29)
    for i in range(9):
        for j in range(8):
            z0, z1 = bz[j] + .07, bz[j + 1] - .07
            if j == 7 and i in (0, 8) or q.random() < .34 or (i, j) in {(3, 2), (5, 2), (1, 3)}: continue
            w = (lc[i + 1] - lc[i]) * rw(z1) - .15
            if w > .3: O.append(colchon(W, (lc[i] + lc[i + 1]) / 2, (z0 + z1) / 2, w, z1 - z0, .05, "manta", zf, 300 + i * 9 + j)); O += mancha(qm, W, (lc[i] + lc[i + 1]) / 2, (z0 + z1) / 2, w, z1 - z0, .05, zf, .30)
    # cerrojos: caja, pasador contra el marco, manivela y varillaje hasta el motor de cada costado
    for i, c in enumerate(CIERRES):
        p, o, k, t = canto(h, c, -.075); zc = zf(p.z); O.append(Zc(poner([rev([(.040, -.002), (.038, .005), (.027, .005), (.021, .018), (0, .018)], ["acero", "acero", "inox_pulido", "inox_pulido"], 6, 0, 30)], p, k, o), zc))
        p, o, k, t = canto(h, c, -.15, -.155); O += Zc(poner([caja("cj", (.17, .15, .085), "aluminio_negro" if i % 4 else "pintura_gris_osc", (0, 0, .0425)), caja("tp", (.12, .10, .012), "acero", (0, 0, .088)), tubo("bz", [(0, .02, .04), (0, .13, .04)], .024, "acero", 5), rev([(.026, .092), (.026, .112), (0, .112)], "laton", 5, 0, 30), viga("mv", (0, 0, .104), (0, -.115, .104), .032, .014, "pintura_amarilla")], p, t, -k), zc)
    for l in "id":
        Zk = [CERR[0]] + [z for r, z in perfil_acero(17)[0] if CERR[0] + .2 < z < CERR[-1] - .2] + [CERR[-1]]; O.append(tubo("va", [canto(h, (l, z), -.254, -.268)[0] for z in Zk], .013, "acero", 5, zonas=[zf(z) for z in Zk]))
        z = 6.45; p, o, k, t = canto(h, (l, z), -.15, -.27); O += Zc(poner([caja("mt", (.42, .20, .13), "pintura_gris_osc", (0, -.02, .065), .015, 1), poner(rev([(0, 0), (.062, 0), (.065, .02), (.065, .22), (.05, .24), (0, .24)], "acero_oscuro", 14, 0, 30), (.22, -.02, .066), (0, 0, 1), (1, 0, 0)), conector(.022)], p, t, -k), zf(z))
    Ab = lin(CERB[0], CERB[-1], 13); O.append(Zc(tubo("vb", [canto(h, ("b", a), -.254, -.268)[0] for a in Ab], .013, "acero", 5), zf(ZB + .3)))
    # luces, agarraderas y mazo de cables de la hoja
    for z, A in ((4.25, (59, 121)), (8.45, (59, 121))):
        for a in A: r = rw(z) - .075; O += plano(lampara((r * math.cos(g(a)), r * math.sin(g(a)), z - .006), (-math.sin(g(a)), math.cos(g(a)), 0), (-.5 * math.cos(g(a)), -.5 * math.sin(g(a)), -1), .60, zf(z)))
    for i, (l, m) in enumerate((("d", "goma"), ("i", "plastico_naranja"))):   # bajan del dintel, siguen por arriba de una costilla y llegan a los motores de los cerrojos
        pm = canto(h, (l, 6.45), -.15, -.27)[0]; am = math.degrees(math.atan2(pm.y, pm.x)); s = 1 if am > 90 else -1; Q = [_punto(W, g(90), s * .025 + (.012 if k % 2 else 0), z, o)[0] for k, (z, o) in enumerate(((10.68, .03), (10.45, .13), (9.78, .135), (9.1, .13), (8.45, .135), (7.7, .13), (7.24, .115)))]
        Q += [_punto(W, g(a), 0, 7.12 + (.010 if k % 2 else 0), .085)[0] for k, a in enumerate(lin(90 + s * 3, am - s * 7, 8))] + [_punto(W, g(am - s * 3.5), 0, 6.92, .13)[0], pm + (V3((0, 0, .25)) - V3((pm.x, pm.y, 0)).normalized() * .09), pm + (V3((0, 0, .02)) - V3((pm.x, pm.y, 0)).normalized() * .05)]
        O.append(tubo("cb", Q, .015 - .002 * i, m, 5, zonas=[zf(p.z) for p in Q]))
    O += [sobre(caja("pr", (.16, .035, .014), "plastico_blanco", (0, 0, .150)), W, g(90), z, zf) for z in CU[5:]]
    for a in (75.9, 104.1): O += pasamano(W, g(a), 1.75, 2.45, .11, "pintura_amarilla", zf)
    # por fuera: refuerzos y brazos de la bisagra, tapas de los cerrojos, agarraderas, calcos
    ys = lambda x, z: math.sqrt(rf(z) ** 2 - x * x)
    for x in XB:
        a = math.atan2(ys(x, 10.3), x); O.append(chapa(rf, a, 10.30, .36, .78, .016, "inox_usado", .06, 2, 4, zf)); zb_, zm = 9.98, 10.66
        P_ = [(ys(x, zb_) - .012, zb_), (ys(x, 10.3) - .006, 10.3), (ys(x, zm) - .012, zm)] + ([(yh - .085, EH - .02)] if abs(x) > 1 else []) + redondo(yh, EH, .074, 165, -40, 9) + [(yh + .045, 10.62), ((yh + .03 + ys(x, zb_)) / 2 + .05, 10.28)]
        O.append(Zc(placa_yz(P_[::-1], x, .056, "inox_usado"), zf(EH)))
    for c in CIERRES: p, o, k, t = canto(h, c, .010, -.085); O.append(Zc(hacia([rev([(.055, 0), (.050, .007), (0, .007)], "inox_usado", 8, 0, 30), cuadro((0, 0, .0085), (.030, 0, 0), (0, .006, 0), "hollin")], p, k), zf(p.z)))
    for a in (30, 150): O += pasamano(Cara(rf), g(a), 1.35, 2.05, .10, "inox_pulido", zf)
    O += [chapa(rf, g(118), 6.5, 1.15, .85, .009, "librea_inox", .12, 7, 4, zf, .03), chapa(rf, g(118), 6.5, 1.20, .90, .005, "titanio_quemado", .14, 7, 4, zf, .03), chapa(rf, g(47), 9.0, .70, .52, .008, "inox_usado", .09, 5, 3, zf, -.04), *azulado(rf, VI[3], zf, (g(62), g(84)))]
    O += [cals("zona_carga", rf, g(92.33), 7.95, .46, 0, zf), cals("serie_0", rf, g(66), 4.75, .34, 0, zf), cals("peligro", rf, g(90), 9.55, .24, 0, zf), cals("no_tocar", rf, g(140), 1.05, .13, 0, zf), cals("izar", rf, g(40), 1.05, .12, 0, zf), cals("placa_general", rf, g(136), 2.55, .26, 0, zf), cals("negro_chorreado_0", rf, g(65.6), 9.50, .9, 0, zf), cals("oxido_chorreado_1", rf, g(114.4), 9.56, .75, 0, zf), cals("quemadura_1", rf, g(74), VI[3], .6, 0, zf, sep=.008), cals("rasponazo_0", rf, g(100), 2.2, .55, .6, zf), cals("rasponazo_2", rf, g(52), 6.7, .5, -.5, zf), cals("mano", rf, g(33), 2.3, .18, .3, zf), cals("polvo_gris", rf, g(108), 3.9, 1.0, .4, zf)]
    O += [cals("no_abrir", W, g(75.9), 3.4, .15, 0, zf, sep=.01), cals("peligro", W, g(104.1), 3.4, .18, 0, zf, sep=.01), cals("oxido_chorreado_1", W, g(42), 5.0, .8, 0, zf)]
    for o in plano(O): o.data.transform(Matrix.Translation((0, -yh, -EH))); o.data.update()
    return sub("nariz_carga__puerta", O, ao=.8, largo=L)

# =============================================================== LOSETAS DE PUNTA
BANDAS = [(22, 16, .9525), (18, 6, 1.0), (14, 4, 1.0), (10, 2, 1.0), (8, 4, .9785)]   # (columnas en media vuelta, filas, ajuste de la altura de fila)
YS, YL = .0731 / .24, .1669 / .24   # medias alturas del hexagono en filas, como en escudo_losetas
class Grilla:
    """Reparto de las losetas sobre la ojiva: hexagonos regulares para L = 15 m (entre medio de las dos puntas), con menos columnas a medida que se angosta.
    La fila 0 es par y va cortada, igual que la ultima de escudo_losetas, asi las dos mitades arman losetas enteras en la junta."""
    def __init__(s, rf, L, n=3000, Lr=15.0):
        s.L = L; s.T = [.985 * i / n for i in range(n + 1)]; s.F = [0.0]
        for a, b in zip(s.T, s.T[1:]): r0, r1 = rf(L * a), rf(L * b); s.F.append(s.F[-1] + math.hypot(Lr * (b - a), r1 - r0) / ((r0 + r1) / 2))
        s.w, s.f, s.B = [0], [0.0], []
        for nc, nf, k in BANDAS: s.B.append((nc, s.w[-1], s.w[-1] + nf)); s.w.append(s.w[-1] + nf); s.f.append(s.f[-1] + nf * k * .8747 * pi / nc)
    def z(s, w):
        i = min(len(s.w) - 2, max(0, bisect.bisect_right(s.w, w) - 1)); v = s.f[i] + (s.f[i + 1] - s.f[i]) * (w - s.w[i]) / (s.w[i + 1] - s.w[i]); j = min(len(s.F) - 2, max(0, bisect.bisect_right(s.F, v) - 1)); return s.L * (s.T[j] + (s.T[j + 1] - s.T[j]) * (v - s.F[j]) / (s.F[j + 1] - s.F[j]))
@pieza("losetas_punta")
def losetas_punta(id):
    D, L = medidas(id); R = D / 2; zf = lineal(L); P, rf = perfil_acero(L); G = Grilla(rf, L); q = random.Random(11); g = math.radians; K = Cara(rf); w1 = G.w[-1]; ze = G.z(w1); h0 = .027
    alto = lambda z: .1305 - .035 * suave01((z / ze - .5) / .5); V, F, M, U = [], [], [], []
    falta = {(9, 13), (10, 13), (4, 5), (21, 12), (25, 5)}; hund = {(6, 8), (13, 17), (20, 4)}; oreja = (19, 3); marco = []; esp = []
    for nc, wa, wb in G.B:
        pa = 180 / nc
        for j in range(wa, wb + 1):
            par = (j - wa) % 2 == 0
            for i in range(nc + 1 if par else nc):
                if par and i in (0, nc): continue
                cu = i + (0 if par else .5); rec = [(u, max(wa - j, min(wb - j, v))) for u, v in ((.5, -YS), (.5, YS), (0, YL), (-.5, YS), (-.5, -YS), (0, -YL))]; c0 = V3((sum(p[0] for p in rec) / 6, sum(p[1] for p in rec) / 6, 0))
                if (j, i) == oreja or (j, i) in falta: (marco if (j, i) == oreja else esp).append((cu, j, pa, rec)); continue
                quem = q.random() < .018 + .16 * max(0, (j / w1 - .72) / .28); v = q.random(); m = "ablativo_quemado" if quem else "losetas_blancas" if v < .020 else "pintura_gris_osc" if v < .045 else "losetas"; zc = G.z(j); h1 = alto(zc) - q.uniform(0, .0045) - (.0225 if (j, i) in hund else 0); b = len(V)
                for e, h in ((.964, h0), (.964, h1 - .0135), (.864, h1)):
                    for u, w in rec:
                        p = c0 + (V3((u, w, 0)) - c0) * e; w_ = p.y if 0 < j + w < w1 else w; V.append(_punto(rf, g(-180 + (cu + p.x) * pa), 0, G.z(j + w_), h)[0]); U.append(((cu + p.x) * .3, (j + w_) * .24))
                F.append(tuple(range(b + 12, b + 18))); M.append(m)
                for k in range(2):
                    for t in range(6): t2 = (t + 1) % 6; F.append((b + k * 6 + t, b + k * 6 + t2, b + k * 6 + 6 + t2, b + k * 6 + 6 + t)); M.append(m)
    O = [obj("lo", V, F, M, [[U[i] for i in f] for f in F], [zf(v.z) for v in V], None, 25)]
    # respaldo de acero, manta de asiento y cantos
    Zp = [0] + [z for _, z in P if .5 < z < ze - .2] + [ze + .02]; A = [-pi + GR * i for i in range(33)]
    O += [tiras(Cara(rf, .004, True), [[(z, A) for z in Zp]], "inox_usado", zf), sup([[K.punto(a, 0, z, .024)[0] for a in A] for z in Zp], "manta", zf, suave=60), revA([(R + .027, 0), (R - .004, 0)][::-1], A, "inox_usado", 0, alreves=True)]
    for a, s in ((0.0, 1), (-pi, -1)):
        S = [(-.012, .022), (-.012, .0765), (.088, .0765), (.100, .064), (.100, -.006)]; S = S if s > 0 else [(-u, o) for u, o in S[::-1]]; O.append(sup([[_punto(K, a, u, z, o)[0] for u, o in S] for z in Zp], "inox_usado", zf, suave=25))
        for z in (0.0, ze + .02): f = [_punto(K, a, u, z, o)[0] for u, o in S]; O.append(obj("tp", f, [tuple(range(5)) if z > 1 else tuple(range(5))[::-1]], "inox_usado", None, [zf(z)] * 5))
        O.append(clavos([(*_punto(K, a, s * .040, z, .0765), zf(z)) for z in lin(.22, ze - .35, 27)], .017, .010, "acero", "hexl", otro="titanio_quemado", cada=[4, 17, 21], falta=[11 if s > 0 else 23]))
    he = alto(ze); O.append(sup([[K.punto(a, 0, z, o)[0] for a in A] for z, o in ((ze - .045, he - .02), (ze - .040, he + .006), (ze + .012, he + .006), (ze + .078, .0135))], ["inox_usado", "inox_usado", "titanio_quemado"], zf, suave=25))
    for s, a in ((1, 0.0), (-1, -pi)): f = [K.punto(a, 0, z, o)[0] for z, o in ((ze - .045, .0), (ze - .040, he + .006), (ze + .012, he + .006), (ze + .078, .0))]; O.append(obj("tp", f, [(0, 3, 2, 1) if s > 0 else (0, 1, 2, 3)], "inox_usado", None, [zf(ze)] * 4))
    O.append(clavos([(*K.punto(a, 0, ze - .014, he + .006), zf(ze)) for a in A[1:-1:2]], .012, .007, "acero", "hexl", otro="laton", cada=[6]))
    # losetas faltantes: espigas y la manta a la vista, con restos de pegamento, chamuscada o chorreada
    # (el parche de manta de cada hueco tiene sus propios vertices al aire: los de la manta grande quedan debajo de las losetas y en la sombra el hueco salia negro)
    MA = Cara(rf); MA.punto = lambda a, d, z, off=0.0: _punto(rf, a, d, z, off + .031)
    def parche(cu, j, pa, rec, m, h, k=.985):
        V, U = [], []
        for e in (k, .5, 0):
            for u, v in rec if e else rec[:1]: p = _punto(rf, g(-180 + (cu + u * e) * pa), 0, G.z(j + v * e), h)[0]; V.append(p); U.append((u * e * g(pa) * rf(G.z(j)), p.z))
        F = [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)] + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)]
        return obj("pq", V, F, m, [[U[i] for i in f] for f in F], [zf(v.z) for v in V], None, 60)
    uso = ((("aceite_0", -.05, -.04, .40, .4), ("negro_chorreado_0", .14, .26, .32, 0)), (("quemadura_0", .02, .02, .56, 1.1),), (("aceite_2", .05, -.10, .36, 2.0), ("negro_chorreado_1", -.12, .26, .32, 0)), (("quemadura_1", 0, 0, .50, .7),), (("quemadura_1", .04, -.05, .42, 2.4), ("negro_chorreado_0", -.10, .26, .26, 0)))
    for (cu, j, pa, rec), us in zip(esp, uso):
        for u, w in ((-.24, -.18), (.24, -.18), (0, .30)): p, n = _punto(rf, g(-180 + (cu + u) * pa), 0, G.z(max(.1, j + w)), .024); O.append(Zc(hacia(rev([(.013, 0), (.013, .052), (0, .054)], "titanio", 8, 0, 30), p, n), zf(p.z)))
        O += [parche(cu, j, pa, rec, "manta", .030)] + [cals(n, MA, g(-180 + (cu + u) * pa), G.z(j + w), al, gi, zf) for n, u, w, al, gi in us]
    # boca de izaje: ocupa el lugar de una loseta y cubre la oreja de nariz_acero
    for cu, j, pa, rec in marco:
        W_ = lambda e, h: [_punto(rf, g(-180 + (cu + u * e) * pa), 0, G.z(j + v * e), h)[0] for u, v in rec]; h1 = alto(G.z(j)); f = [W_(.985, h1 - .03), W_(.985, h1 + .006), W_(.89, h1 + .006), W_(.89, .026)]
        O += [sup(f, "inox_usado", zf, cerrar=True, suave=20), parche(cu, j, pa, rec, "inox", .028, .90)]
        a, zo = .62 + pi, 8.05; O.append(rad(placa("or", [(-.02, -.212), (.108, -.170), (.183, 0), (.108, .170), (-.02, .212)], .074, "inox_usado", "XZ", 0, [[(.095 + .034 * math.cos(t), .034 * math.sin(t)) for t in lin(0, TAU, 13)[:-1]]]), a, rf(zo) + .01, zo, zf(zo), -.30))
        for i in range(6): p = (V3(f[2][i]) + V3(f[1][i])) / 2; O.append(clavos([(p, _punto(rf, a, 0, zo)[1], zf(p.z))], .012, .007, "acero", "hexl"))
    # rellenos de junta que se salieron, y manchas
    for i, j, u in ((6, 11, .5), (15, 7, -.5), (3, 23, .5), (12, 3, .5), (9, 17, -.5)):
        nc, wa, wb = next(b for b in G.B if b[1] <= j < b[2]); pa = 180 / nc; cu = i + (0 if (j - wa) % 2 == 0 else .5) + u; z0, z1 = G.z(j - .22), G.z(j + .16); h = alto(z0); a = g(-180 + cu * pa); O.append(Zf(sup([[_punto(rf, a, s, z, o)[0] for s, o in ((-.006, h - .03), (-.007, h + .022), (.007, h + .018), (.006, h - .03))] for z in (z0, z1)], "tela_naranja" if i % 2 else "manta", 0, suave=20), zf))
    H = Cara(lambda z: rf(z), 0); H.punto = lambda a, d, z, off=0.0: _punto(rf, a, d, z, off + alto(z) + .003); O += [cals("quemadura_1", H, g(-104), 11.95, .8, .4, zf), cals("quemadura_0", H, g(-55), 9.9, 1.0, 0, zf), cals("rasponazo_0", H, g(-80), 1.6, .5, .5, zf), cals("rasponazo_2", H, g(-30), 5.4, .5, -.7, zf), cals("rasponazo_1", H, g(-118), 3.3, .42, 1.1, zf)]
    return pz(id, O, ao=.68)

# =============================================================== FALDON DE ACERO
def escotilla(sf, a, z, w, h, zf, m="inox_usado"):
    """Puerta de registro con junta, bulones, bisagras de cano, manija y dos cierres de cuarto de vuelta."""
    zc = zf(z); O = registro(sf, a, z, w, h, .020, m, .017, round(w / .17), round(h / .17), zf, "titanio_quemado", (4, 13), (9,))
    for t in (-.30, .30):
        O += [sobre([caja("bi", (.17, .10, .012), "acero", (.035, 0, .026)), tubo("bc", [(-.045, -.075, .030), (-.045, .075, .030)], .021, "acero_oscuro", 8), caja("bj", (.10, .10, .014), "acero", (-.10, 0, .010))], sf, a, z + t * h, zf, -w / 2 - .005), sobre([rev([(.045, .018), (.042, .030), (.024, .032), (0, .032)], "acero", 12, 0, 30), cuadro((0, 0, .0328), (.030, .012, 0), (-.003, .007, 0), "hollin")], sf, a, z + t * h * 1.05, zf, w * .37)]
    return O + [sobre(tubo("mn", [(.0, -.11, .015), (0, -.11, .075), (0, .11, .075), (0, .11, .015)], .011, "acero", 6, .03, seg=2), sf, a, z, zf, w * .30)]
def agarre(a, R, i):
    """Agarre para la mesa: dos orejas bajas con pasador, placa base y tope. Sobresale menos que una loseta, asi no molesta si se cubre la panza."""
    c = [(-.02, .004), (.094, .004), (.106, .020), (.106, .175), (.030, .375), (-.02, .375)]; h = [[(.062 + .031 * math.cos(t), .105 + .031 * math.sin(t)) for t in lin(0, TAU, 9)[:-1]]]
    O = [caja("ba", (.018, .44, .40), "acero_oscuro", (.009, 0, .205)), caja("tb", (.060, .18, .050), "acero", (.040, 0, .335))]
    for y in (-.115, .115): o = placa("or", c, .036, "inox_usado", "XZ", 0, h); mover(o, (0, y, 0)); O.append(o)
    O += [tubo("pa", [(.062, -.165, .105), (.062, .165, .105)], .030, "pintura_amarilla" if i % 5 else "acero", 10), clavos([(V3((.018, y, z)), V3((1, 0, 0))) for y in (-.185, .185) for z in (.06, .345)], .019, .013, "acero", "hexl", otro="titanio_quemado", cada=[i % 4])]
    return rad(O, a, R + .021, 0, 0)

@pieza("faldon_inox")
def faldon_inox(id):
    D, L = medidas(id); R = D / 2; b0, b1 = .60, L - .50; zf = lambda z: min(1.0, max(0.0, (z - b0) / (b1 - b0))); g = math.radians; q = random.Random(5); ei = .036; rw = R - ei; W = Cara(R, ei, True); todo = [GR * i for i in range(NC + 1)]; zt = L - .20
    Z = [.24, 1.02, 2.10, 3.20, zt]; co = lambda z: next((.007 * math.sin(pi * (z - a) / (b - a)) for a, b in zip(Z[1:], Z[2:]) if a <= z <= b), 0.0); E = Cara(lambda z: R + co(z)); golpes = [(.60, 1.55, .55, .022), (2.95, 2.65, .8, .032), (5.0, 2.5, 1.0, .036), (4.1, .75, .45, .016)]
    # base: aro macizo que apoya en la mesa, agarres y banda azulada
    O = [rev([(R - .17, 0), (R - .012, 0), (R, .012), (R, .030), (R + .020, .042), (R + .020, .208), (R + .004, .224), (R, .24)], ["acero_oscuro", "acero_oscuro", "acero_oscuro", "inox_usado", "inox_usado", "inox_usado", "titanio_quemado"], 64, 0, 25), rev([(rw, .40), (R - .075, .24), (R - .17, .19), (R - .17, 0)], ["acero_oscuro", "acero_oscuro", "acero_oscuro"], 64, 0, 25)]
    O += [agarre(TAU * (i + .5) / 12, R, i) for i in range(12)] + [clavos([s for i in range(12) for s in aro(R + .020, .125, 4, TAU * i / 12 - .11, zn=0, arco=.22)], .021, .013, "acero", "hexl", otro="titanio_quemado", cada=[5, 22, 31], falta=[17, 40])]
    # paredes: banda azulada, virola manchada y virolas combadas
    zs = sorted(set(filas(.24, zt, golpes, [.47] + Z, 4)) | {(a + b) / 2 for a, b in zip(Z[1:], Z[2:])}); O.append(abollar(rev([(R + co(z), z) for z in zs], ["titanio_quemado" if (a + b) / 2 < .47 else "inox_usado" if (a + b) / 2 < 1.02 else "librea_inox" for a, b in zip(zs, zs[1:])], 64, zf, 50), golpes))
    O += [cordon(R, z, m, .065, .0065, zf) for z, m in ((1.02, "inox_usado"), (2.10, "librea_inox"), (3.20, "inox_usado"))] + [costura(R + .003, .4 + TAU * (k + (.5 if i % 2 else 0) + .13 * (i % 3)) / 4, Z[i] + .02, Z[i + 1] - .02, "inox_usado" if (i + k) % 4 == 0 else "librea_inox", .06, .0065, zf, 2) for i in range(1, 4) for k in range(4)] + [costura(R, .9 + TAU * k / 5, .26, 1.0, "titanio_quemado" if k % 2 else "inox_usado", .06, .0065, zf, 1) for k in range(5)]
    # borde superior igual al de tanque_inox: ranura, bulones y pestana interior
    gr = R * .0035; O += [rev([(R, zt), (R, L - .100), (R - gr, L - .096), (R - gr, L - .084), (R, L - .080), (R, L - gr * 2), (R - gr * 2, L)], ["librea_inox"] * 4 + ["inox_usado"] * 2, 64, 1, 30), clavos(aro(R, L - .0495, 72, .02, zn=1), .015, .0093, "acero", "hexl", otro="laton", cada=[9, 50], falta=[33])]
    O += [rev([(R - gr * 2, L), (R - .19, L), (R - .19, L - .022), (rw, L - .022)], "inox_usado", 64, 1, 25), clavos(aro(R - .115, L - .022, 48, .03, "-Z", 1), .016, .012, "acero", "hexl", otro="laton", cada=[11, 30], falta=[22])]
    for i in range(60):
        a = TAU * (i + .5) / 60
        if min(abs((a - t + pi) % TAU - pi) for t in (1.45,)) < .075: continue
        O.append(sup([[_punto(R, a, d, z, o * k)[0] for d, o in ((-.040, -.004), (-.024, .045), (.024, .045), (.040, -.004))] for z, k in ((L - 1.16, .15), (L - 1.06, 1), (L - .34, 1), (L - .24, .15))], "librea_inox", 1, suave=30))
    # tomas de servicio, puertas de registro, venteos, bandeja de cables
    O += canaleta(R, 1.45, 1.42, L - .55, .62, .20, "librea_inox", zf, 1.0, "inox_usado", ncol=5) + umbilical(E, .42, 1.62, 1.10, .92, zf(1.62), "inox_usado") + escotilla(E, .93, 2.0, .95, 1.30, zf) + escotilla(E, 2.70, 1.75, .74, .92, zf) + rejilla_venteo(E, 1.87, 2.62, .80, .62, zf, 6) + rejilla_venteo(E, 2.12, 2.62, .80, .62, zf, 6) + valvula(E, .10, 2.55, .15, zf(2.55), "inox", "hollin", 0, False) + valvula(E, 2.98, 2.62, .11, zf(2.62), "inox", "hollin", 0, False)
    a, z = 2.10, 1.55; O += [chapa(E, a, z, 1.45, .98, .030, "inox_usado", .08, 5, 1, zf), clavos(contorno(E, a, z, 1.33, .86, 8, 5, 0, zf, .030), .018, .012, "acero", "hexl", otro="titanio_quemado", cada=[3, 15], falta=[10])]
    for s, t, r, m in ((-.38, .06, .19, "aluminio_oro"), (.12, .06, .19, "acero"), (.50, .20, .085, "acero"), (.50, -.10, .085, "aluminio_negro")): O.append(sobre([rev([(r * 1.18, .028), (r * 1.16, .050), (r, .054), (r, .13), (r * .86, .14), (r * .80, .13), (r * .80, .07), (r * .30, .06), (0, .075)], ["inox_usado", "inox_usado", m, m, m, "hollin", "hollin", m], 18, 0, 30)], E, a, z + t, zf, s))
    for s in (-.64, .64): O.append(sobre(rev([(.050, .026), (.050, .05), (.030, .06), (.030, .15), (.012, .19), (0, .19)], "acero", 10, 0, 30), E, a, z - .33, zf, s))
    O += [tubo("mg", [_punto(E, a, -.10 + .05 * i, z - .30, .05)[0] if k == 0 else _punto(E, 1.45 + .32 / R, .05, z + .28 + .1 * i, .06)[0] if k == 3 else _punto(E, a, -.35 - .45 * (k - 1), z - .42 + .06 * i, .055)[0] for k in range(4)], .018, m, 6, .12, zonas=[zf(z)] * 4, seg=2) for i, m in enumerate(("goma", "inox_pulido"))]
    O += pasamano(E, .93 + .60 / R, 1.72, 2.42, .10, "inox_pulido", zf) + [chapa(E, 5.02, 2.62, 1.45, 1.05, .009, "inox_usado", .12, 7, 3, zf, .03), chapa(E, 5.02, 2.62, 1.51, 1.11, .005, "titanio_quemado", .14, 7, 3, zf, .03), chapa(E, 3.35, 1.55, .85, .60, .009, "librea_inox", .10, 5, 2, zf), chapa(E, 3.35, 1.55, .90, .65, .005, "titanio_quemado", .12, 5, 2, zf), *azulado(E, 2.10, zf, (3.0, 3.6)), *azulado(E, 1.02, zf, (4.7, 5.6)), *azulado(E, 3.20, zf, (.7, 1.25), m="inox_usado")]
    # adentro: cuadernas, larguerillos, cartelas de los agarres y paneles
    CF = [.62, 1.55, 2.55, 3.55]; O += [tiras(W, [[(z, todo) for z in (.38, 1.0)]], "acero_oscuro", zf), tiras(W, [[(z, todo) for z in (1.0, 2.0, 3.0, L - .02)]], "inox_usado", zf)] + [cuaderna(rw, z, .21 if i == 0 else .17, .12, todo, "acero_oscuro" if i == 0 else "inox" if i % 2 else "inox_usado", zf(z), .012) for i, z in enumerate(CF)]
    for i in range(64): O.append(omega(W, GR * (i + .5), [.36, 1.0, 2.0, 3.0, L - .025], .12, .055, ["acero_oscuro"] + ["inox_usado" if i % 3 else "inox"] * 3, zf, .006))
    for i in range(12):
        for d in (-.115, .115): o = placa("ca", [(.0, .18), (.175, .18), (.175, .24), (.02, .60), (0, .60)], .022, "acero_oscuro", "XZ"); mover(o, (0, d, 0)); rad(o, TAU * (i + .5) / 12 + pi, 0, 0, 0); o.data.transform(Matrix.Translation(((R - .20) * math.cos(TAU * (i + .5) / 12) * 1.0 + .175 * math.cos(TAU * (i + .5) / 12), (R - .20) * math.sin(TAU * (i + .5) / 12) + .175 * math.sin(TAU * (i + .5) / 12), 0))); O.append(o)
    bz = CF + [L - .06]
    for i in range(64):
        for j in range(4):
            z0, z1 = bz[j] + .10, bz[j + 1] - .10; v = q.random()
            if v < (.42, .60, .52, .45)[j]: continue
            O.append(colchon(W, GR * i, (z0 + z1) / 2, .30, z1 - z0, .035, ("ablativo_quemado", "mli_plata" if v > .95 else "manta", "mli_ambar" if v > .96 else "manta", "manta")[j] if j else ("ablativo_quemado" if v < .92 else "ablativo"), zf, i * 5 + j))
    # caneria en anillo con bajadas a los motores, purga con picos, mazos de cables
    def aro_t(r, z, rt, m, n=44, lados=7, on=0.0): return Zc(tubo("at", [((r + on * (k % 2)) * math.cos(TAU * k / n), (r + on * (k % 2)) * math.sin(TAU * k / n), z + on * (k % 3)) for k in range(n)], rt, m, lados, cerrado=True), zf(z))
    O += [aro_t(rw - .135, 3.05, .075, "inox"), aro_t(rw - .095, 2.84, .036, "cobre", 44, 6), aro_t(rw - .10, 1.02, .042, "inox_usado", 44, 6)] + [aro_t(rw - .075 - .045 * i, 3.645 + .012 * i, r, m, 44, 4, .008) for i, (r, m) in enumerate(((.022, "goma"), (.015, "plastico_naranja"), (.020, "goma")))]
    for i in range(24): a = TAU * (i + .5) / 24; O.append(rad([rev([(.024, -.055), (.032, -.045), (.022, .0), (.018, .03), (0, .03)][::-1][::-1], "laton" if i % 7 else "acero", 7, 0, 30)], a, rw - .10, 1.02 - .035, zf(1.02)))
    for i in range(6):
        a = TAU * (i + .25) / 6; p = lambda r, z, d=0.0: V3((r * math.cos(a) - d * math.sin(a), r * math.sin(a) + d * math.cos(a), z)); O += [tubo("bj", [p(rw - .135, 3.05), p(rw - .15, 3.40), p(rw - .15, L - .02)], .055, "inox_pulido", 8, .1, zonas=[zf(3.05), zf(3.4), 1], seg=2), Zc(hacia([rev([(.060, -.07), (.092, -.06), (.092, .06), (.060, .07)], "acero", 12, 0, 30), rev([(.026, .0), (.026, .02), (0, .02)], "laton", 8, 0)], p(rw - .15, 3.30), (0, 0, 1)), zf(3.3)), Zc(hacia(rev([(.050, 0), (.050, .035), (.034, .042), (.034, .062), (0, .062)], "pintura_roja" if i % 2 else "aluminio_negro", 10, 0, 30), p(rw - .198, 3.30), p(-1, 0) - p(0, 0)), zf(3.3))]
    # detras de las tomas: canos que suben al tanque; botellas de purga; cajas con sus cables
    for a, s, r, m in ((2.10, -.38, .088, "inox"), (2.10, .12, .088, "inox_usado"), (.42, -.12, .060, "inox_pulido"), (.42, .22, .045, "cobre")): O.append(tubo("sb", [_punto(W, a, -s, 1.60, -.01)[0], _punto(W, a, -s, 1.60, .145)[0], _punto(W, a, -s, 2.2, .145)[0], _punto(W, a, -s, 3.3, .145)[0], _punto(W, a, -s, L - .02, .145)[0]], r, m, 9, .14, zonas=[zf(1.6), zf(1.6), zf(2.2), zf(3.3), 1], seg=3))
    for k, a in enumerate((202, 206, 210, 330, 334)):
        O.append(sobre([poner(rev([(0, -.40), (.05, -.385), (.092, -.32), (.095, -.28), (.095, .26), (.080, .33), (.035, .385), (.030, .43), (0, .43)], ["carbono_mate"] * 6 + ["laton"] * 2, 12, 0, 45), (0, 0, .155), (1, 0, 0), (0, 1, 0))] + [caja("zu", (.205, .035, .012), "acero", (0, t, .256)) for t in (-.18, .16)], W, g(a), 2.05, zf))
    for i, (a, z, w, h, d, m) in enumerate(((47.8, 2.05, .50, .62, .15, "aluminio_negro"), (56.25, 2.05, .46, .50, .14, "aluminio"), (143.4, 2.02, .50, .66, .15, "pintura_gris_osc"), (151.9, 2.10, .42, .40, .14, "aluminio_oro"), (233, 2.05, .52, .60, .15, "aluminio_negro"), (241.9, 2.02, .44, .46, .14, "pintura_gris_osc"), (296.7, 2.05, .50, .64, .15, "aluminio"), (306, 2.08, .44, .44, .14, "aluminio_negro"))):
        O += plano(equipo(W, g(a), z, w, h, d, m, zf, i, .06, 3)); p0 = _punto(W, g(a), .30 * w, z + h / 2 - .02, .12)[0]; O.append(tubo("cq", [p0, p0 + V3((0, 0, .18)), _punto(W, g(a) - .05, 0, 3.0, .07)[0], _punto(W, g(a) - .05, 0, 3.62, .09)[0]], .016, "plastico_naranja" if i % 3 == 0 else "goma", 5, .1, zonas=[zf(z), zf(z + .2), zf(3), zf(3.6)], seg=2))
        for j in range(2): p0 = _punto(W, g(a), (-.32 + .64 * j) * w, z - h / 2 - .02, .06 + d * .45)[0]; O.append(Zc(tubo("cq", bez(p0, p0 - V3((0, 0, .2)), _punto(W, g(a), (.1 - .1 * j) * w, 1.58, .06)[0], _punto(W, g(a), (.5 - .2 * j) * w, 1.60, .04)[0], 4), .013, "goma", 4, tapas=False), zf(z)))
    # hollin, manchas y letreros
    for i in range(20): a = TAU * i / 20 + q.uniform(-.07, .07); h = q.uniform(.95, 1.65); O.append(cals("hollin_1" if i % 3 else "hollin_0", E, a, .235 + h * .5, h, 0, zf, h * q.uniform(1.1, 1.6)))
    for i in range(11): a = TAU * (i + .5) / 11 + q.uniform(-.15, .15); h = q.uniform(.50, .75); O.append(cals("quemadura_0" if i % 2 else "hollin_0", E, a, .26 + h * .5 + q.uniform(0, .12), h, 0, zf, sep=.0115))
    O += [cals("quemadura_0", E, .60, 1.02, .7, 0, zf), cals("quemadura_1", E, 3.05, .68, .8, 0, zf), cals("quemadura_0", E, 5.1, .70, .8, .5, zf), cals("acceso", E, .93, 2.86, .17, 0, zf), cals("ch4", E, 2.10 - .38 / R, 2.212, .145, 0, zf), cals("lox", E, 2.10 + .12 / R, 2.212, .145, 0, zf), cals("llenado", E, .42, 2.24, .13, 0, lambda z: zf(1.62), sep=.0165), cals("venteo", E, 2.0, 3.06, .15, 0, zf), cals("cuidado_caliente", E, 1.10, .62, .26, 0, zf), cals("peligro", E, 2.98, 1.62, .22, 0, zf), cals("serie_9", E, .20, 2.95, .26, 0, zf), cals("num_4", E, 2.86, 2.62, .62, 0, zf), cals("inspeccion", E, 2.70, 2.36, .13, .05, zf), cals("negro_chorreado_1", E, .10, 1.85, 1.1, 0, zf), cals("negro_chorreado_0", E, 1.83, 1.86, .9, 0, zf), cals("oxido_chorreado_0", E, .68, 1.10, .9, 0, zf), cals("oxido_chorreado_2", E, 2.45, 1.0, .8, 0, zf), cals("rasponazo_1", E, 1.15, 1.45, .55, .7, zf), cals("mano", E, .93 + .3 / R, 1.75, .18, .3, zf, sep=.022), cals("polvo_gris", E, 5.6, 1.7, 1.1, .3, zf)]
    return pz(id, O, ao=1.2)

# =============================================================== niveles de detalle
# El motor pasa al nivel 1 cuando la pieza mide menos de 300 pixeles y al 2 por debajo de 110: estas son tan grandes que casi siempre se ven asi. El decimado automatico movia
# el limite entre materiales (picos en la banda clara del faldon), hundia los cordones en la pared (rayas negras cortadas) y deshacia los hexagonos de las losetas.
def _medidas_partes(me, l, k):
    """Por parte suelta: ancho medio de sus caras (area / lado mas largo) y largo del borde abierto."""
    n = len(me.polygons); A = np.empty(n, np.float32); me.polygons.foreach_get("area", A); ls = np.empty(n, np.int32); me.polygons.foreach_get("loop_start", ls); m = len(me.loops); vi = np.empty(m, np.int32); me.loops.foreach_get("vertex_index", vi); ei = np.empty(m, np.int32); me.loops.foreach_get("edge_index", ei)
    E = np.empty(len(me.edges) * 2, np.int32); me.edges.foreach_get("vertices", E); E = E.reshape(-1, 2); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); le = np.linalg.norm(co[E[:, 0]] - co[E[:, 1]], axis=1); g = l[vi[ls]]
    b = np.bincount(ei, minlength=len(E)) == 1; return np.bincount(g, A * A / np.maximum(1e-6, np.maximum.reduceat(le[ei], ls)), k) / np.maximum(1e-12, np.bincount(g, A, k)), np.bincount(l[E[b, 0]], le[b], k)
def _editar(o, f):
    bm = bmesh.new(); bm.from_mesh(o.data); f(bm); bm.to_mesh(o.data); bm.free(); o.data.update(); return o
def _cinta(bm):
    """De cada cordon queda la cara de arriba: las de los costados son las que tienen un lado largo al aire (si no queda ninguna, era una cinta y no se toca)."""
    F = [f for f in bm.faces if any(len(e.link_faces) == 1 and e.calc_length() > .6 * max(x.calc_length() for x in f.edges) for e in f.edges)]; mala = set(F); visto = set()
    for f in list(F):
        if f in visto: continue
        P, T = {f}, [f]
        while T:
            for e in T.pop().edges:
                for h in e.link_faces:
                    if h not in P: P.add(h); T.append(h)
        visto |= P
        if P <= mala: mala -= P
    bmesh.ops.delete(bm, geom=list(mala), context="FACES")
def _sin_cantos(bm, e):
    """De lejos: fuera las caras mas angostas que e que miran para otro lado que la cara grande (cantos de mantas y chapas), salvo en las partes que son casi todas angostas (canos, perfiles)."""
    visto = set(); X = []
    for f in bm.faces:
        if f in visto: continue
        P, T = {f}, [f]
        while T:
            for a in T.pop().edges:
                for h in a.link_faces:
                    if h not in P: P.add(h); T.append(h)
        visto |= P; c = max(P, key=lambda h: h.calc_area()).normal; Q = [h for h in P if h.normal.dot(c) < .8 and h.calc_area() < e * max(x.calc_length() for x in h.edges)]
        if sum(h.calc_area() for h in Q) < .4 * sum(h.calc_area() for h in P): X += Q
    bmesh.ops.delete(bm, geom=X, context="FACES")
def _mitad(bm, y0=0.0):
    """Saca una de cada dos columnas de lo torneado con NC caras: las filas, y con ellas los materiales y la sombra de las costuras, quedan donde estan."""
    def col(v): q = math.atan2(v.co.y + y0, v.co.x) / GR; k = round(q); return k if k % 2 and abs(q - k) < .03 else None
    E = [e for e in bm.edges if len(e.link_faces) == 2 and col(e.verts[0]) is not None and col(e.verts[0]) == col(e.verts[1])]; bmesh.ops.dissolve_edges(bm, edges=E, use_verts=True, use_face_split=False)
def _sin_biseles(o, ang, tapa=False):
    """Une las caras casi al ras (biseles, tapas redondeadas) sin tocar el contorno. La sombra de cada esquina se vuelve a leer puertas adentro de la cara: la del borde del bisel oscurecia todo.
    tapa: queda solo la cara de afuera, agrandada hasta tocar a las vecinas (losetas de lejos)."""
    me = o.data; me.calc_loop_triangles(); a = np.empty(len(me.loops) * 4, np.float32); me.color_attributes["AO"].data.foreach_get("color", a); a = a.reshape(-1, 4)[:, 0]; V = [v.co.copy() for v in me.vertices]; T = [(tuple(t.vertices), tuple(t.loops)) for t in me.loop_triangles]; B = BVHTree.FromPolygons(V, [t for t, _ in T])
    _editar(o, lambda bm: bmesh.ops.dissolve_limit(bm, angle_limit=ang, use_dissolve_boundaries=False, verts=[], edges=bm.edges[:], delimit={"MATERIAL", "UV"})); me = o.data; ca = me.color_attributes["AO"].data
    for p in me.polygons:
        for i in p.loop_indices:
            q, _, k, _ = B.find_nearest(me.vertices[me.loops[i].vertex_index].co.lerp(p.center, .35))
            if k is not None: w = poly_3d_calc([V[j] for j in T[k][0]], q); c = sum(u * a[j] for u, j in zip(w, T[k][1])); ca[i].color = (c, c, c, 1)
    if tapa:
        def solo(bm):
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.dot(V3((f.calc_center_median().x, f.calc_center_median().y, 0)).normalized()) < .5], context="FACES")
            for f in bm.faces:
                c = f.calc_center_median()
                for v in f.verts: v.co = c + (v.co - c) * 1.037
        _editar(o, solo)
    sombreado(o, 30); l, _, t, _ = _partes(o.data); q = (t > 40)[l]   # lo torneado sigue pesado: eso si se decima
    if q.any() and not q.all(): r = unir([_solo(o, ~q), _decimar(_solo(o, q), .5)]); quitar(o); return r
    return o
def _torneadas(me, l, k, y0):
    """Partes con casi todos los vertices sobre las NC columnas."""
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); q = np.arctan2(co[:, 1] + y0, co[:, 0]) / GR; b = np.abs(q - np.round(q)) < .03; c = np.round(q).astype(int) % NC; return (np.bincount(l, b, k) > .7 * np.bincount(l, minlength=k)) & (np.bincount(np.unique(l[b] * NC + c[b]) // NC, minlength=k) >= 8)
def _aliviar(o, n, meta):
    """Copia de o para el nivel n (1 o 2). Se va lo que no llega a tres pixeles; las paredes y lo pegado a ellas quedan como estan (en el 2, con la mitad de las columnas); lo chico y chato pierde los biseles y el resto se decima hasta 'meta' triangulos."""
    l, d, t, _ = _partes(o.data); k = len(d); w, borde = _medidas_partes(o.data, l, k); S = V3(o.dimensions).length; tejas = o.name.startswith("losetas"); viva = d >= (.009, .024)[n - 1] * S; mi = np.empty(len(o.data.polygons), np.int32); o.data.polygons.foreach_get("material_index", mi); mat = np.zeros(k, np.int32); y0 = geo_nariz()[6] if "__" in o.name else 0.0; torno_ = _torneadas(o.data, l, k, y0)
    mat[l[[p.vertices[0] for p in o.data.polygons]]] = mi; nm = np.array([m.name.split(".")[0] for m in o.data.materials])[mat]; R = []; tot = 0
    cordon_ = viva & (w < .035) & (borde > 1.2 * d) & (d > .6); pared = viva & ~cordon_ & (d > .4 * S) & (w > .045); chico = viva & ~cordon_ & ~pared & (d < 1.4); resto = viva & ~(cordon_ | pared | chico) & ((w > .03) | (n == 1)); manta = pared & tejas & ((nm == "manta") | (nm == "inox_usado")) & (t > 1000)
    def mete(q, f=None):
        nonlocal tot
        if q.any(): c = _solo(o, q[l]); c = f(c) if f else c; tot += sum(len(p.vertices) - 2 for p in c.data.polygons); R.append(c)
    def negra(c): _editar(c, _mitad); i = [m.name.split(".")[0] for m in c.data.materials].index("losetas"); c.data.polygons.foreach_set("material_index", [i] * len(c.data.polygons)); return c   # si no, la manta blanca asoma como un hilo entre las franjas
    if n == 1: mete(cordon_, lambda c: _editar(c, _cinta)); mete(pared & ~manta); mete(manta, lambda c: _editar(c, _mitad)); mete(chico, lambda c: _sin_biseles(c, math.radians(50 if tejas else 32)))
    else: mete(manta & (nm == "manta"), negra); pared &= ~(manta & (nm == "manta")); mete(pared & torno_, lambda c: _editar(c, lambda bm: _mitad(bm, y0))); mete(pared & ~torno_); mete(chico, lambda c: _editar(_sin_biseles(c, math.radians(50 if tejas else 32), tejas), lambda bm: _sin_cantos(bm, .006 * S)))
    simple = resto & (t <= 44); mete(simple); mete(resto & ~simple, lambda c: _decimar(c, min(1, max(.3, (meta - tot) / max(1, t[resto & ~simple].sum()))))); c = unir(R, "lod"); return c
def niveles(p):
    """Hornea la sombra y arma los dos niveles; los calcos van tambien en el 1 (el motor no los dibuja mas lejos)."""
    n = sum(len(f.vertices) - 2 for f in p.o.data.polygons); L = [_aliviar(p.o, 1, .48 * n), _aliviar(p.o, 2, .18 * n)]
    if p.calcos: d = copia(p.calcos); q = d.data.color_attributes.get("AO") or d.data.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); q.data.foreach_set("color", [1.0] * (4 * len(d.data.loops))); L[0] = unir([L[0], d], "lod")
    for c in L:
        for k in list(c.users_collection): k.objects.unlink(c)   # que en el .blend quede solo la malla fina
    print(p.n, "niveles", [n] + [sum(len(f.vertices) - 2 for f in c.data.polygons) for c in L], flush=True); return L
def exportar_acero(paquete, L, blend=None):
    for p in L: p.o.data.validate(clean_customdata=False); ib.hornear_ao(p.o, p.ao, 48, False); p.ao = 0; p.lod_obj = niveles(p)
    ib.exportar(paquete, L, blend=blend)

ORDEN = ["nariz_carga", "losetas_punta", "faldon_inox"]
if __name__ == "__main__":
    import piezas_agua as pa
    if "ABRE" in os.environ:
        cerrada = pa.armado
        def abierta(p, T): n, G = cerrada(p, T); return n, [(q[0], q[1], (math.radians(float(os.environ["ABRE"])), 0, 0)) if isinstance(q, tuple) and q[0].n.endswith("__puerta") else q for q in G]
        pa.armado = abierta
    pa.exportar = exportar_acero; principal("acero", ORDEN)

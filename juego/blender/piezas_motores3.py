#!/usr/bin/env python3
"""Motores de clase historica (paquete 'motores3') con presupuesto corto: hasta 24.000 triangulos de cerca, 30.000 los de cuatro camaras.

Usa las herramientas de piezas_motores.py y les suma un juego liviano: tuercas de cuatro lados, colectores abiertos por dentro, paredes de tubos en
tiras, fuelles de dos caras por onda. Los niveles de lejos no se deciman: el motor se vuelve a construir con menos lados y sin lo chico (NIV = 1 y 2),
asi las paredes no se clavan unas en otras ni se pierde la silueta.
Uso:  piezas_motores3.py                     exporta datos/modelos/motores3.imp
      piezas_motores3.py ver id1 id2…        hoja sin perspectiva [az=35 el=16 giros=0,90,180 cols=3 celda=420 m=12 niv=0 sal=archivo.jpg]
      piezas_motores3.py foto id salida.jpg  con perspectiva [az= el= d= c=x,y,z res=900x900 m=16 niv=0]
      piezas_motores3.py peso id             triangulos por parte
      piezas_motores3.py control id          partes sueltas en el aire y caños que atraviesan cosas
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ignis_bl
import bmesh
import piezas_motores as pm
from piezas_motores import *

TMP = os.environ.get("IGNIS_TMP", "/tmp/")
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

# ================================================================ niveles de detalle: mismas formas, menos lados
NIV = 0      # 0 de cerca, 1 a media distancia (~45 %), 2 de lejos (~16 %)
TAM = 1.0    # medida mayor del motor que se esta armando
OXIDA = False  # solo el motor de los años cuarenta es de acero comun; en los demas el desgaste del juego no tiene que oxidar chapas ni aros
_torno0, _tubo0, _caja0, _placa0 = ignis_bl.torno, ignis_bl.tubo, ignis_bl.caja, ignis_bl.placa

def lad(n):
    """Lados segun el nivel. Las piezas grandes (36 o mas) quedan todas con la misma cantidad: asi los zunchos y labios calzan parejo sobre la pared."""
    return n if NIV == 0 else (0, 30, 16)[NIV] if n >= 36 else max(min(n, 6 if NIV == 1 else 4), round(n * (1, .68, .4)[NIV]))
def _dp(P, tol):
    """Indices que quedan al simplificar una polilinea (Douglas-Peucker en cualquier dimension)."""
    P = np.array([tuple(p) for p in P], float); q = {0, len(P) - 1}; pila = [(0, len(P) - 1)]
    while pila:
        a, b = pila.pop()
        if b - a < 2: continue
        d = P[b] - P[a]; L = d @ d; v = P[a + 1:b] - P[a]; t = np.clip(v @ d / L, 0, 1) if L > 1e-12 else np.zeros(len(v)); e = np.linalg.norm(v - t[:, None] * d, axis=1); k = int(e.argmax())
        if e[k] > tol: q.add(a + 1 + k); pila += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(q)
def torno(nombre, perfil, material, lados=64, *a, **k):
    perfil = list(perfil)
    if NIV and len(perfil) == 2 and 0 < abs(perfil[1][1] - perfil[0][1]) < perfil[0][0] == perfil[1][0]: q = 1 / math.cos(math.pi / lad(lados)); perfil = [(w * q, z) for w, z in perfil]      # franjas pintadas: que no se hundan en el caño
    if NIV and nombre == "h" and len(perfil) > 3: q = max(perfil); perfil = [perfil[0], (q[0], (perfil[0][1] + perfil[-1][1]) / 2), perfil[-1]]; material = material[1] if isinstance(material, list) else material      # zunchos: siempre un filo
    if NIV and len(perfil) > 2 and nombre not in ("h", "lb"):
        i = _dp(perfil, TAM * (0, .0024, .008)[NIV]); s = [math.dist(perfil[j], perfil[j + 1]) for j in range(len(perfil) - 1)]
        if isinstance(material, list): material = [material[max(range(p, q), key=lambda j: s[j])] for p, q in zip(i, i[1:])]
        perfil = [perfil[j] for j in i]
    return _torno0(nombre, perfil, material, lad(lados), *a, **k)
def tubo(nombre, puntos, r, material, lados=12, curva=0.0, cerrado=False, tapas=True, seg=6, zonas=None):
    if NIV:
        P = [Vector(p) for p in puntos]; R = list(r) if isinstance(r, (list, tuple)) else [r] * len(P)
        if cerrado: n = min(len(P), max(12, lad(len(P)))); i = [round(k * len(P) / n) for k in range(n)]
        elif curva == 0: i = _dp([(*p, q) for p, q in zip(P, R)], max(TAM * (0, .0016, .005)[NIV], max(R) * (0, .1, .3)[NIV]))
        else: i = range(len(P))
        puntos, r = [P[k] for k in i], [R[k] for k in i]
    n = 4 if NIV == 1 and (max(r) if isinstance(r, (list, tuple)) else r) < .0062 * TAM else lad(lados); o = _tubo0(nombre, puntos, r, material, n, curva, cerrado, tapas and NIV == 0, seg)
    if n <= 7: ignis_bl.sombreado(o, 360 / n + 6)
    if NIV == 0 and not cerrado: EJES[o.name] = ([Vector(p) for p in puntos], max(r) if isinstance(r, (list, tuple)) else r)
    return o
def caja(nombre, tam, material, centro=(0, 0, 0), bisel=0.0, seg=1, rot=None, suave=35): return _caja0(nombre, tam, material, centro, 0 if NIV else bisel, seg, rot, suave)
def placa(nombre, contorno, grosor, material, plano="XZ", bisel=0.0, agujeros=(), suave=30):
    if NIV: i = _dp(contorno, TAM * (0, .003, .01)[NIV]); contorno = [contorno[k] for k in i] if len(i) > 2 else contorno; bisel = 0
    return _placa0(nombre, contorno, grosor, material, plano, bisel, agujeros if NIV < 2 else (), suave)
for _m in (ignis_bl, pm): _m.torno, _m.tubo, _m.caja, _m.placa = torno, tubo, caja, placa

def poner(o, M):
    """Como la de piezas_motores, y ademas lleva la cuenta de por donde pasan los caños (para el control)."""
    for q in (o if isinstance(o, (list, tuple)) else [o]):
        if q.name in EJES: EJES[q.name] = ([M @ p for p in EJES[q.name][0]], EJES[q.name][1])
    return _poner0(o, M)
_poner0, pm.poner = pm.poner, poner

# ================================================================ juego liviano (todas devuelven listas)
def V(*p): return Vector(p)
def rum(v): return math.degrees(math.atan2(v[1], v[0]))
def puntal(a, b, r, m="acero", lados=6):
    """Barra entre dos puntos sin tapas: las puntas van metidas en otra pieza."""
    return tubo("p", [a, b], r, m, lados, tapas=False)
def tuercas(p, eje, R, n, r, m="acero_oscuro", h=None, fase=0.0, k=4, raros=(), otro="laton", faltan=(), arco=360):
    """Corona de tuercas de k lados con la cabeza achicada (10 triangulos cada una con k=4). De lejos desaparecen."""
    if n < 1 or NIV == 2 or (NIV and r < .0046 * TAM): return Grupo()
    h = h or r; vs, fs, ms = [], [], []; pas = arco / n if arco >= 360 else arco / max(1, n - 1)
    for i in range(n):
        if i in faltan: continue
        a = gr(fase + pas * i); cx, cy = R * math.cos(a), R * math.sin(a); b = len(vs); g = i * 37 % 90
        for z, q in ((0, r), (h, r * .84)): vs += [(cx + q * math.cos(gr(360 / k * j + g)), cy + q * math.sin(gr(360 / k * j + g)), z) for j in range(k)]
        fs += [(b + j, b + (j + 1) % k, b + k + (j + 1) % k, b + k + j) for j in range(k)] + [tuple(range(b + k, b + 2 * k))]; ms += [otro if i in raros else m] * (k + 1)
    return Grupo([poner(obj("tu", vs, fs, ms, suave=20), eje_m(p, eje))])
def tuercas_en(pts, eje, r, m="acero_oscuro", h=None, k=4):
    """Tuercas en puntos sueltos, todas hacia 'eje'."""
    if NIV == 2 or (NIV and r < .0046 * TAM): return Grupo()
    h = h or r; vs, fs = [], []; R = Vector(eje).to_track_quat("Z", "Y").to_matrix()
    for i, p in enumerate(pts):
        b = len(vs); g = i * 37 % 90
        for z, q in ((0, r), (h, r * .84)): vs += [Vector(p) + R @ V(q * math.cos(gr(360 / k * j + g)), q * math.sin(gr(360 / k * j + g)), z) for j in range(k)]
        fs += [(b + j, b + (j + 1) % k, b + k + (j + 1) % k, b + k + j) for j in range(k)] + [tuple(range(b + k, b + 2 * k))]
    return Grupo([obj("tu", vs, fs, m, suave=20)])

def junta(p, eje, r, n=8, m="inox_usado", m2=None, mp="acero_oscuro", R=None, e=None, lados=None, k=4, raros=(), fase=0, ran=False, dos=False):
    """Par de bridas con su corona de tuercas; m2 = tono de la segunda brida; ran = ranura de junta (para las grandes)."""
    R = R or r * 1.4 + .003; e = e or max(.15 * r, .003); lados = lados or (24 if R > .16 else 18 if R > .08 else 14 if R > .04 else 10); p = Vector(p); d = Vector(eje).normalized(); g = e * .2; m2 = m2 or m
    if NIV: return Grupo([tp(p, d, [(r * .98, -e), (R, 0), (r * .98, e)], m, lados, 30)])      # de lejos, un filo
    P, q = ([(r * .98, -e), (R, -e), (R, -g), (R - 2 * g, 0), (R, g), (R, e), (r * .98, e)], [m, m, "acero_oscuro", "acero_oscuro", m2, m2]) if ran else ([(r * .98, -e), (R, -e), (R, 0), (R, e), (r * .98, e)], [m, m, m2, m2]) if m2 != m else ([(r * .98, -e), (R, -e), (R, e), (r * .98, e)], m)
    O = Grupo([tp(p, d, P, q, lados, 30)]); t = min((R - r) * .32, r * .24 + .001); O += tuercas(p + d * e, d, (R + r) / 2, n, t, mp, fase=fase, k=k, raros=raros)
    if dos: O += tuercas(p - d * e, -d, (R + r) / 2, n, t, mp, fase=fase, k=k)
    return O

def codos(P, rad, seg=3, mi=.42):
    """Como 'redondo' pero los quiebres suaves (menos de ~24 grados) quedan con un solo punto."""
    P = [Vector(p) for p in P]; Q = [P[0]]; marcas = []
    if NIV: seg = 0 if NIV == 2 else 1 if rad < .03 * TAM else 2; rad = rad if seg else 0      # de lejos, codos de uno o dos cortes
    for i in range(1, len(P) - 1):
        a, b, c = P[i - 1], P[i], P[i + 1]; u, v = a - b, c - b; lu, lv = u.length, v.length; u, v = u / lu, v / lv; fi = math.pi - u.angle(v)
        if fi < mi or rad <= 0: Q.append(b); continue
        t = min(rad * math.tan(fi / 2), lu * (.5 if i > 1 else .97), lv * (.5 if i < len(P) - 2 else .97)); R = t / math.tan(fi / 2); cen = b + (u + v).normalized() * (R / math.cos(fi / 2)); A, B = b + u * t - cen, b + v * t - cen; n = max(1, round(seg * fi / (math.pi / 2)))
        for s in range(n + 1): w = s / n; Q.append(cen + A * (math.sin((1 - w) * fi) / math.sin(fi)) + B * (math.sin(w * fi) / math.sin(fi)))
        marcas += [(b + u * t, -u), (b + v * t, v)]
    Q.append(P[-1]); return Q, marcas

def _soldado(Q, marcas, r, m, sold, lados):
    """Tubo con un aro fino de otro tono (cordon de soldadura) en cada boca de codo; los aros van a escuadra con el tramo recto."""
    w = min(r * .07, .007); P, T, R, S = [], [], [], []; D = {tuple(round(c, 5) for c in p): d.normalized() for p, d in marcas}; n = len(Q)
    for i, q in enumerate(Q):
        t = (Q[min(i + 1, n - 1)] - Q[max(i - 1, 0)]).normalized(); d = D.get(tuple(round(c, 5) for c in q))
        if d and 0 < i < n - 1 and (q - Q[i - 1]).length > w * 3 and (Q[i + 1] - q).length > w * 3: P += [q - d * w, q + d * w]; T += [d, d]; R += [r * 1.035] * 2; S += [m, sold]
        else: P.append(q); T.append(d or t); R.append(r); S.append(m)
    u = T[0].orthogonal().normalized(); vs, fs, uv, ms = [], [], [], []; s_ = pm._acum(P); U = TAU * r
    for i, q in enumerate(P):
        if i: u = T[i - 1].rotation_difference(T[i]) @ u; u = (u - T[i] * u.dot(T[i])).normalized()
        v = T[i].cross(u); vs += [q + (u * math.cos(TAU * k / lados) + v * math.sin(TAU * k / lados)) * R[i] for k in range(lados)]
    for i in range(len(P) - 1):
        for k in range(lados): k2 = (k + 1) % lados; fs.append((i * lados + k, i * lados + k2, (i + 1) * lados + k2, (i + 1) * lados + k)); uv.append(((s_[i], U * k / lados), (s_[i], U * (k + 1) / lados), (s_[i + 1], U * (k + 1) / lados), (s_[i + 1], U * k / lados))); ms.append(S[i + 1])
    o = obj("t", vs, fs, ms, uv, suave=50); EJES[o.name] = (Q, r); return o
def cano(P, r, m="inox_usado", lados=12, cod=1.6, seg=3, sold=None, bri="", n=8, mb="inox_usado", mp="acero_oscuro"):
    """Caño rigido con codos de arco. sold = material de los cordones en las bocas de los codos; bri: brida en el inicio 'a' y/o el final 'z'."""
    Q, marcas = codos(P, r * cod, seg); O = Grupo(); O.Q = Q
    O.append(_soldado(Q, marcas, r, m, sold, lados) if sold and NIV == 0 else tubo("t", Q, r, m, lados, tapas=False))
    if "a" in bri: O += junta(Q[0], Q[1] - Q[0], r, n, mb, mp=mp)
    if "z" in bri: O += junta(Q[-1], Q[-2] - Q[-1], r, n, mb, mp=mp)
    O.p = Q[-1]; O.d = (Q[-1] - Q[-2]).normalized(); return O
def linea(P, r, m="inox_pulido", lados=5, cod=3.0, seg=2, rac=True, mr="acero"):
    """Linea fina con tuercas en las puntas. De lejos desaparece."""
    Q, _ = codos(P, r * cod, seg); O = Grupo(); O.Q = Q
    if NIV == 2 or (NIV and r < .0022 * TAM): return O
    O.append(tubo("l", Q, r, m, 4 if NIV else lados, tapas=False))
    if rac and NIV == 0: O += [hexa(Q[0], Q[1] - Q[0], r * 1.8, r * 2.4, mr), hexa(Q[-1], Q[-2] - Q[-1], r * 1.8, r * 2.4, mr)]
    return O
def rodeo(R, a, b, zm, r=.008, m="inox_pulido", r0=None, paso=20, largo=False, lados=5, grapas=2, rac=True):
    """Linea fina que sale de la pared en a=(rumbo, z), rodea el motor a la altura zm y entra en b=(rumbo, z). R y r0: numero o funcion de z."""
    f = R if callable(R) else (lambda z: R); g = (r0 if callable(r0) else (lambda z: r0)) if r0 is not None else (lambda z: f(z) - r * 5); d = (b[0] - a[0] + 180) % 360 - 180
    if largo: d -= math.copysign(360, d)
    n = max(1, round(abs(d) / paso)); P = [pol(g(a[1]), *a), pol(f(a[1]), *a)] + [pol(f(zm), a[0] + d * i / n, zm) for i in range(n + 1)] + [pol(f(b[1]), *b), pol(g(b[1]), *b)]
    P = [p for i, p in enumerate(P) if i == 0 or (p - P[i - 1]).length > r * 1.2]; O = linea(P, r, m, lados, rac=rac)
    if NIV == 0:
        for i in range(grapas): p, t = en(O.Q, (i + 1) / (grapas + 1)); u = V(p.x, p.y, 0).normalized(); O.append(bloque(p - u * r * 1.1, (r * 3.4, r * 3.4, r * 2.6), "acero_oscuro", u, t)); O[-1].name = "gr"
    return O
def fuelle(p, eje, r, h, n=5, m="inox_pulido", amp=.17, lados=16, col="inox_usado"):
    """Fuelle de dos caras por onda, con collar en cada punta."""
    if NIV: n = max(2, round(n * (.6 if NIV == 1 else .4)))
    if NIV: return Grupo([tp(p, eje, [(r, 0)] + [w for i in range(n) for w in ((r * (1 + amp), h * (i + .5) / n), (r, h * (i + 1) / n))], m, lados, 40)])
    c = h * .09; q = (h - 2 * c) / n; P = [(r * .96, 0), (r * 1.14, c * .6), (r, c)] + [w for i in range(n) for w in ((r * (1 + amp), c + q * (i + .5)), (r, c + q * (i + 1)))] + [(r * 1.14, h - c * .6), (r * .96, h)]
    return Grupo([tp(p, eje, P, [col] * 2 + [m] * (2 * n) + [col] * 2, lados, 40)])
def faja(Q, t, r, m="acero", w=None):
    """Abrazadera: aro bajo con una oreja. Q = camino y t = fraccion."""
    if NIV: return Grupo()
    p, d = en(Q, t); w = w or max(r * .3, .005); u = d.orthogonal().normalized(); return Grupo([tp(p, d, [(r, -w), (r * 1.12, -w), (r * 1.12, w), (r, w)], m, 10), bloque(p + u * r * 1.3, (r * .5, r * .45, w * 1.8), m, u, d)])
def cinta(Q, t0, t1, r, m="cinta_plata", lados=10, n=3):
    """Vuelta de cinta sobre un tramo del caño."""
    if NIV: return Grupo()
    T = tramo(Q, t0, t1); P, R = [], []
    for i in range(n): P += [en(T, i / n)[0], en(T, (i + .92) / n)[0]]; R += [r * 1.04, r * 1.12]
    return Grupo([tubo("ci", P, R, m, lados, tapas=False)])

def flojo(P, r):
    """Curva suave por los puntos, con la menor cantidad de tramos que no se note."""
    Q = suave_cr(P, 4); return [Q[i] for i in _dp(Q, r * (.42 if NIV == 0 else 1.5))]
def cable(P, r, m="plastico_negro", lados=4):
    Q = flojo(P, r); O = Grupo(); O.Q = Q
    if NIV == 2 or (NIV and r < .0026 * TAM): return O
    O.append(tubo("k", Q, r, m, lados, tapas=False)); return O
def mazo(P, r, k=2, ms=("goma", "plastico_gris"), mt="plastico_negro", atar=3, ma="plastico_blanco", vuelta=1.1):
    """Mazo de cables: un tronco encintado de radio r, k cables sueltos que lo acompañan flojos y precintos."""
    Q = flojo(P, r); O = Grupo(); O.Q = Q
    if NIV == 2: return O
    O.append(tubo("k", Q, r, mt, 6, tapas=False))
    if NIV: return O
    T = [(Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized() for i in range(len(Q))]; u = T[0].orthogonal().normalized(); U = [u]; s = pm._acum(Q)
    for i in range(1, len(Q)): u = T[i - 1].rotation_difference(T[i]) @ u; u = (u - T[i] * u.dot(T[i])).normalized(); U.append(u)
    for j in range(k): O.append(tubo("k", [q + (U[i] * math.cos(TAU * (j / k + vuelta * s[i] / s[-1])) + T[i].cross(U[i]) * math.sin(TAU * (j / k + vuelta * s[i] / s[-1]))) * r * (1.32 + .22 * math.sin(i * 2.1 + j)) for i, q in enumerate(Q)], r * .4, ms[j % len(ms)], 4, tapas=False))
    for i in range(atar): p, d = en(Q, (i + .5) / atar); O.append(tp(p, d, [(r * 1.75, -r * .3), (r * 1.75, r * .3)], ma, 6)); O[-1].name = "at"
    return O

def ficha(p, eje, r, m="aluminio_cepillado"):
    """Conector electrico redondo con capuchon."""
    if NIV == 2: return Grupo()
    return Grupo([tp(p, eje, [(r * 1.25, 0), (r * 1.2, r * .9), (r * .95, r * .95), (r * .75, r * 2.6), (0, r * 2.6)], [m, m, "goma", "goma"], 6, 65)])
def sonda(p, eje, r, m="laton"):
    """Sensor roscado."""
    if NIV: return Grupo()
    return Grupo([tp(p, eje, [(r * 1.6, 0), (r * 1.6, r * 1.4), (r, r * 1.4), (r, r * 4.2), (r * .7, r * 4.2), (r * .7, r * 6), (0, r * 6)], ["acero", "acero", m, m, "plastico_negro", "plastico_negro"], 6, 20)])
def cajita(p, tam, m="aluminio_negro", x=(1, 0, 0), z=(0, 0, 1), con=2, lado=-1):
    """Caja electronica con tapa atornillada en +Z local y fichas en el lado 'lado' de X local."""
    M_ = marco(p, x, z); a, b, c = tam; e = min(tam); O = Grupo([poner(caja("c", (a, b, c * .82), m, (0, 0, -c * .09), e * .07, 1), M_)]); R = M_.to_3x3(); O.d = R @ V(lado, 0, 0); O.con = [M_ @ V(lado * (a / 2 + min(b / con * .26, c * .26) * 2.4), b * ((i + .5) / con - .5) * .84, -c * .08) for i in range(con)]
    if NIV == 2: return O
    O.append(poner(caja("c", (a * .95, b * .95, c * .18), m, (0, 0, c * .41)), M_)); O += tuercas_en([M_ @ V(sx * a * .42, sy * b * .43, c / 2) for sx in (-1, 1) for sy in (-1, 1)], R @ Z, e * .05, "acero")
    for i in range(con): O += ficha(M_ @ V(lado * a / 2, b * ((i + .5) / con - .5) * .84, -c * .08), R @ V(lado, 0, 0), min(b / con * .26, c * .26))
    return O

def valv(p, eje, r, act, m="aluminio", ma="aluminio_cepillado", la=None, n=6, bri=True, mb="acero", lados=14):
    """Valvula de linea: cuerpo abultado entre bridas y accionador perpendicular hacia 'act'."""
    p, d, a = Vector(p), Vector(eje).normalized(), Vector(act); a = (a - d * a.dot(d)).normalized(); la = la or r * 4; O = Grupo([tp(p - d * r * 1.75, d, [(r * 1.03, 0), (r * 1.5, r * .8), (r * 1.5, r * 2.7), (r * 1.03, r * 3.5)], m, lados, 50)])
    if bri: O += junta(p + d * r * 1.75, d, r, n, mb, lados=lados) + junta(p - d * r * 1.75, -d, r, n, mb, lados=lados)
    O.append(tp(p, a, [(r * .75, r * 1.2), (r * .75, r * 1.95), (r * 1.15, r * 1.95), (r * 1.15, r * 2.25), (r * .9, r * 2.3), (r * .9, la), (r * .55, la + r * .3), (0, la + r * .3)], [m, mb, mb, mb, ma, ma, ma], 10, 40)); O += ficha(p + a * (la + r * .3), a, r * .3) + ficha(p + a * la * .8 + d * r * .8, d, r * .2); O.p = p + a * (la + r)
    return O
def valvita(p, eje, r, act, m="inox_usado", ma="aluminio_negro", la=None):
    """Valvula chica (solenoide): dado hexagonal sobre la linea y bobina."""
    p, d, a = Vector(p), Vector(eje).normalized(), Vector(act); a = (a - d * a.dot(d)).normalized(); la = la or r * 5; O = Grupo(); O.p = p + a * (la + r * .5)
    if NIV == 2: return O
    O += Grupo([cil(p - d * r * 1.8, d, r * 1.9, r * 3.6, m, 6, suave=20), tp(p, a, [(r * .8, r * 1.4), (r * .8, r * 2), (r * 1.5, r * 2), (r * 1.5, la), (r * .5, la + r * .5), (0, la + r * .5)], [m, ma, ma, ma, "goma"], 8, 40)]); return O
def orejas(p, pas, hacia, w, h, e, sep, m="acero", base=True, perno=True):
    """Horquilla de dos orejas; el pasador (a lo largo de 'pas') queda a distancia h de p hacia 'hacia'."""
    M_ = marco(p, pas, hacia); c = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 * math.cos(gr(t)), h + w / 2 * math.sin(gr(t))) for t in range(0, 181, 45)]; ej = Vector(pas).normalized(); O = Grupo([poner(placa("o", c, e, m, "YZ"), M_ @ Matrix.Translation((s * sep / 2, 0, 0))) for s in (-1, 1)]); O.p = M_ @ V(0, 0, h)
    if base: O.append(poner(caja("c", (sep + e * 2.2, w * 1.15, e * 1.2), m, (0, 0, e * .5)), M_))
    if perno and NIV == 0: O.append(cil(O.p - ej * (sep / 2 + e * 1.1), ej, w * .22, sep + e * 2.2, "acero_oscuro", 8))
    return O
def rotula(p, eje, r, e, m="acero"): a = Vector(eje).normalized(); return Grupo([cil(Vector(p) - a * e / 2, a, r, e, m, 10)])
def pistones(a, b, r, f=.55, m="aluminio", mv="inox_pulido", mm="aluminio_negro", pas=None, lado=None, fino=True):
    """Actuador hidraulico entre a (arriba, fijo) y b (motor): devuelve (cuerpo fijo, vastago movil que entra en el cuerpo). fino=False: version de pocos lados para los motores de varias camaras."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); L = (b - a).length; pas = Vector(pas) if pas else d.orthogonal(); pas = (pas - d * pas.dot(d)).normalized(); lado = Vector(lado) if lado else pas.cross(d); lado = (lado - d * lado.dot(d)).normalized(); lc = L * f; C, S = Grupo(), Grupo()
    if not fino:
        C += [tp(a + d * r * .3, d, [(r * .5, 0), (r * 1.1, r * .5), (r * 1.1, lc - r * .9), (r * .5, lc - r * .3)], ["acero", m, "acero"], 9, 40)] + ([] if NIV else [cil(a - pas * r * .4, pas, r * .7, r * .8, "acero", 8), bloque(a + d * lc * .55 + lado * r * 1.15, (r * .8, r * 1.1, lc * .34), m, lado, d)])
        S += [tubo("v", [a + d * lc * .62, b], r * .42, mv, 6, tapas=False), cil(b - pas * r * .4, pas, r * .7, r * .8, "acero", 8)]; return C, S
    C += rotula(a, pas, r * .72, r * .8); h = lc - r * 1.3
    C.append(tp(a + d * r * .6, d, [(r * .45, 0), (r * .45, r * .7), (r * 1.15, r * .7), (r * 1.15, r * 1.3), (r * .95, r * 1.3), (r * .95, h - r * .7), (r * 1.15, h - r * .7), (r * 1.15, h - r * .05), (r * .42, h + r * .1)], ["acero", "acero", "acero", m, m, m, "acero", "acero"], 10, 40))
    q = a + d * (r * 1.3 + h * .52) + lado * r * 1.25; C += [bloque(q, (r * .9, r * 1.2, h * .4), m, lado, d, r * .08), cil(q + lado * r * .35 - d * h * .26, d, r * .36, h * .3, mm, 8)] + ficha(q + lado * r * .45 + d * h * .1, lado, r * .2)
    S += [tubo("v", [a + d * lc * .62, b - d * r * .7], r * .42, mv, 8, tapas=False), cil(b - d * r * 1.7, d, r * .6, r * 1.0, "acero", 8)] + rotula(b, pas, r * .72, r * .8); return C, S
def cruceta(p, s, arriba, abajo, m="acero", mc="inox_pulido", n=8):
    """Cardan: horquilla de arriba fija (pasador en X), la de abajo movil (pasador en Y). Devuelve (fijo, movil)."""
    p = Vector(p); e = s * .17; sep = s * .74; F, M = Grupo(), Grupo()
    for O, q, u, ej in ((F, p + Z * arriba, -Z, X), (M, p - Z * abajo, Z, Y)):
        h = arriba if u.z < 0 else abajo; O += orejas(q, ej, u, s * .5, h, e, sep, m, base=False, perno=False) + [tp(q, u, [(s * .5, 0), (s * .72, 0), (s * .72, e * .75), (s * .5, e), (0, e)], m, 18, 30)] + tuercas(q + u * e * .8, u, s * .61, n, s * .05)
    M.append(bloque(p, (s * .52, s * .52, s * .38), mc, b=s * .05))
    for ej in (X, Y): M += [cil(p - ej * s * .54, ej, s * .12, s * 1.08, "acero_oscuro", 10)]
    return F, M

def caracol(p, eje, R, r0, r1, m="aluminio", hacia=(1, 0, 0), sal=.1, rs=None, zurda=False, lados=10, n=15, vuelta=330):
    """Voluta de bomba con la salida apuntando hacia 'hacia' (en el plano de giro)."""
    d = eje_m((0, 0, 0), eje).to_3x3().transposed() @ Vector(hacia); s = -1 if zurda else 1; return voluta(p, eje, R, r0, r1, m, math.degrees(math.atan2(d.y, d.x)) - s * (vuelta + 90), sal, rs, vuelta, zurda, lados, n)
def colec(R, z, r0, r1=None, ang=0, m="inox_usado", lados=44, sec=7, arco=(-140, 150), cen=(0, 0), dos=False, mat2=None):
    """Colector toroidal de radio medio R, abierto del lado de la pared. La seccion crece de r0 a r1 hacia el rumbo 'ang' (dos: tambien en el opuesto)."""
    r1 = r1 or r0; lados, sec = lad(lados), max(3, lad(sec)) if NIV else sec; vs, fs, uv, ms = [], [], [], []; A = [gr(arco[0] + (arco[1] - arco[0]) * j / sec) for j in range(sec + 1)]
    for i in range(lados):
        a = TAU * i / lados; c = math.cos(a - gr(ang)); r = r0 + (r1 - r0) * (c * c if dos else (1 + c) / 2) ** 1.3; q = R + r - r0
        for t in A: w = q + r * math.cos(t); vs.append((cen[0] + w * math.cos(a), cen[1] + w * math.sin(a), z + r * math.sin(t)))
    U = max(1, round(TAU * R)) if R > .2 else TAU * R; n = sec + 1
    for i in range(lados):
        for j in range(sec): i2 = (i + 1) % lados; fs.append((i * n + j, i2 * n + j, i2 * n + j + 1, i * n + j + 1)); u0, u1 = U * i / lados, U * (i + 1) / lados; v0, v1 = (A[j] - A[0]) * r0, (A[j + 1] - A[0]) * r0; uv.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1))); ms.append(mat2 if mat2 and i % 11 == 0 else m)
    return Grupo([obj("co", vs, fs, ms, uv, suave=60)])

# ---------------------------------------------------------------- tobera
def pared(T, z0, z1, t, tol=.0035):
    """Contorno exterior a distancia t de la cara interna, con los puntos justos."""
    P = T.ext(z0, z1, t); return [P[i] for i in _dp(P, tol)]
def vueltas(o, k):
    """Escala de textura parecida a k con la que la costura de una pared de revolucion cierra en vueltas enteras."""
    per = max(q.uv.x for q in o.data.uv_layers.active.data); return max(1, round(per * k / 2)) * 2 / per if per > 1.4 else k
def canales(o, k=.5): return uvk(o, vueltas(o, k), 1)
class Pared:
    """Pared de tubos soldados: tiras sueltas de dos caras por tubo (lomo suave, valle marcado). giro(z) en grados = tubos en espiral."""
    def __init__(s, T, z0, z1, t, nt, k=.55, giro=None, tol=.0035): s.T, s.nt, s.k, s.t, s.P, s.giro = T, nt, k, t, pared(T, z0, z1, t, tol), giro or (lambda z: 0); s._z = [p[1] for p in s.P]; s._r = [p[0] for p in s.P]
    def v(s, z): return float(np.interp(z, s._z, s._r))
    def r(s, z): q = s.v(z); return q * (1 + s.k * math.pi / s.nt)          # radio del lomo de los tubos
    def malla(s, m="inox_usado", ms=None):
        P = s.P; nt = s.nt
        if NIV == 2: return Grupo([canales(torno("pt", [(r * (1 + s.k * 1.6 / nt), z) for r, z in P], "tobera_canales", 40))])      # de lejos los tubos son textura
        if NIV:      # menos tubos y menos anillos, pero sin que un tramo gire mas de 13 grados (se hundiria hacia adentro)
            nt = round(nt * .6); P = [P[i] for i in _dp(P, TAM * .0035)]; Q = []
            for a, b in zip(P, P[1:]): n = max(1, math.ceil(abs(s.giro(b[1]) - s.giro(a[1])) / 13)); Q += [(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in range(n)]
            P = Q + [P[-1]]
        arc = [0.0]; vs, fs, uv = [], [], []; n = len(P)
        for i in range(1, n): arc.append(arc[-1] + math.dist(P[i], P[i - 1]))
        for k in range(nt):
            b = len(vs)
            for r, z in P:
                g = gr(s.giro(z)); q = r * s.k * math.pi / nt
                for a, w in ((TAU * k / nt, r), (TAU * (k + .5) / nt, r + q), (TAU * (k + 1) / nt, r)): vs.append((w * math.cos(a + g), w * math.sin(a + g), z))
            for i in range(n - 1):
                for j in (0, 1): fs.append((b + i * 3 + j, b + i * 3 + j + 1, b + i * 3 + j + 4, b + i * 3 + j + 3)); u0, u1 = (k * 2 + j) * .013, (k * 2 + j + 1) * .013; uv.append(((u0, arc[i]), (u1, arc[i]), (u1, arc[i + 1]), (u0, arc[i + 1])))
        return Grupo([obj("pt", vs, fs, m, uv, suave=180)])
    def banda(s, z, w=.014, h=.026, m="inox_usado", lados=36):
        """Zuncho apoyado sobre los tubos."""
        if NIV == 2: return Grupo()
        a, b = s.r(z - h / 2), s.r(z + h / 2); P = [(a - .004, z - h / 2), (a + w, z - h / 2), (b + w, z + h / 2), (b - .004, z + h / 2)]; P = [P[0], ((a + b) / 2 + w * 1.2, z), P[3]] if NIV else P; return Grupo([torno("h", P, m, lados, suave=25)])
def interior(T, bandas, lados=56, u=1.0, tol=.003, gira=None):
    """Cara interna de la tobera con pocos anillos; bandas = [(z hasta donde llega, material)] desde la salida; u escala el ancho de los canales; gira(z) = metros que se corre la textura (tubos en espiral)."""
    i = _dp(T.p, tol); P = [T.p[k] for k in i][::-1]; ms = []
    if NIV: e = TAM * (0, .0036, .0082)[NIV]; c = 1 - math.cos(math.pi / lad(36)); P = [(max(r * .45, r - min(1, z / (.06 * T.zg)) * (e + r * c)), z) for r, z in P]      # de lejos la cara interna se mete un poco para no asomar por afuera
    Q, fijos = P[::-1], set()      # de la salida para arriba
    for z in [z for z, _ in bandas[:-1] if Q[0][1] + .01 < z < Q[-1][1] - .01] if NIV < 2 else []:      # cada cambio de material cae en su lugar: se corre el anillo mas cercano o se agrega uno
        w = T.r(z) if NIV == 0 else float(np.interp(z, [q[1] for q in Q], [q[0] for q in Q])); j = min(range(1, len(Q) - 1), key=lambda j: abs(Q[j][1] - z), default=0)
        if j and j not in fijos and abs(Q[j][1] - z) < .4 * min(Q[j][1] - Q[j - 1][1], Q[j + 1][1] - Q[j][1]): Q[j] = (w, z); fijos.add(j)
        else: j = next(k for k in range(len(Q)) if Q[k][1] > z); Q.insert(j, (w, z)); fijos = {k + (k >= j) for k in fijos} | {j}
    P = Q[::-1]
    for a, b in zip(P, P[1:]): zm = (a[1] + b[1]) / 2; ms.append(next((m for z, m in bandas if zm <= z), bandas[-1][1]))
    o = torno("i", P, ms, lados); me = o.data; uv = me.uv_layers.active.data; k = vueltas(o, u)
    if k != 1 or gira:
        for l in me.loops: q = uv[l.index].uv; q.x = q.x * k + (gira(me.vertices[l.vertex_index].co.z) if gira else 0)
    return Grupo([hollin_en(o, lambda x, y, z: 1 - 1 / (1 + 1.2 * ((z - T.p[0][1]) / T.re) ** 2))])      # cuanto mas adentro, menos cielo ve
def inyector(T, m="cobre", m2="acero_oscuro"):
    """Placa inyectora con anillos, vista desde la salida."""
    r, z = T.rc, T.zi; O = Grupo([torno("iy", [(0, z), (r, z)], m, 24)])
    if NIV == 0: O += [torno("ia", [(r * q - r * .04, z), (r * q, z - r * .06), (r * q + r * .04, z)], m2 if j % 2 else m, 18) for j, q in enumerate((.35, .7))]
    return hollin_en(O, lambda x, y, z: .9)      # al fondo casi no llega luz
def boca(T, w=.022, h=.03, m="inox_usado", lados=48):
    """Borde de salida: une la cara interna con el aro de abajo."""
    return Grupo([torno("lb", [(T.re, 0), (T.re + w, 0), (T.re + w, h)], m, lados, suave=25)])
def acodada(rc, z0, z1, w, n, r, m="inox_usado", m2="aluminio", lados=40, raros=(), caras=(1, 1)):
    """Junta grande camara-inyector: dos bridas con ranura, tuercas arriba y abajo (caras = cuales se ven)."""
    h = z1 - z0; zm = (z0 + z1) / 2; R = rc + w; g = h * .05
    return Grupo([torno("bi", [(rc, z0), (R, z0), (R, zm - g), (R - g * 2, zm), (R, zm + g), (R, z1), (rc, z1)], [m, m, "acero_oscuro", "acero_oscuro", m2, m2], lados, suave=25)]) + tuercas((0, 0, z1), Z, rc + w * .55, n * caras[1], r, h=r * 1.5, raros=raros) + tuercas((0, 0, z0), -Z, rc + w * .55, n * caras[0], r)
def paso(F, M, p, zp, L, r, h=.12, m="aluminio", mb="inox_pulido", n=8, baja=.06, sube=.07, ondas=3, lados=14):
    """Entrada de propelente que cruza el plano del cardan: la camisa movil desliza dentro del fuelle fijo; arriba, brida contra la etapa.
    La parte movil arranca en zp - baja; devuelve ese punto."""
    x, y = p; q = r * 1.1; z0 = zp - r * .3; M.append(tp((x, y, zp - baja), Z, [(r * .97, 0), (r * 1.13, 0), (r * 1.13, r * .22), (r * 1.03, r * .22), (r * 1.03, baja + sube)], ["acero", "acero", "acero", mb], lados))
    F += [tp((x, y, z0), Z, [(r * 1.01, 0), (r * 1.36, 0), (r * 1.36, r * .2), (q, r * .2)], "inox_usado", lados)] + fuelle((x, y, z0), Z, q, h, ondas, mb, .15, lados) + junta((x, y, z0 + h), Z, r, n, "inox_usado", lados=lados + 2) + [tp((x, y, z0 + h), Z, [(r, 0), (r, L - z0 - h - r * .3), (r * 1.4, L - z0 - h - r * .3), (r * 1.4, L - z0 - h)], [m, "inox_usado", "inox_usado"], lados)] + [tp((x, y, L - r * .32), Z, [(r * 1.04, 0), (0, 0)], "hollin", lados)]
    return V(x, y, zp - baja)
def marco_empuje(z0, r0, L, R, r=.02, m="acero_estructura", n=8, w=.08, h=.05, fase=0, tor=24, tr=.009, cruz=True, mh="acero"):
    """Marco de empuje fijo: aro de montaje en z=L, plato central en z0 y tubos entre los dos (en V si cruz)."""
    O = Grupo([torno("ar", [(R - w * .5, L - h), (R + w * .1, L - h), (R + w * .1, L - h * .4), (R + w * .5, L - h * .3), (R + w * .5, L), (R - w * .5, L), (R - w * .5, L - h)], m, 36, suave=25), tp((0, 0, z0), Z, [(0, 0), (r0, 0), (r0 * 1.05, h * .3), (r0 * .8, h * .7), (0, h * .7)], mh, 20, 30)]) + tuercas((0, 0, L - h * .3), -Z, R + w * .3, tor, tr, raros=(5, 6))
    for k in range(n): a = fase + 360 / n * k; b = a + (180 / n * (1 if k % 2 else -1) * .8 if cruz else 0); O.append(puntal(pol(r0 * .85, a, z0 + h * .4), pol(R - w * .1, b, L - h * .6), r, m, 8))
    return O
AVISO = None    # funcion(F, M) que mira las partes antes de unirlas (peso y control)
def _bordes(me, co, vi):
    """Filos para el desgaste (0..255 por esquina): solo cuentan los cantos vivos. Un caño de seis lados con sombreado suave no tiene filo, y con la
    cuenta general el juego le sacaba toda la pintura a los bastidores."""
    bm = bmesh.new(); bm.from_mesh(me); s, n = np.zeros(len(co), np.float32), np.zeros(len(co), np.float32)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a = 0 if e.smooth else max(e.calc_face_angle_signed(0.0), 0)
            for v in e.verts: s[v.index] += a; n[v.index] += 1
    bm.free(); return (np.clip(s / np.maximum(n, 1) / .7, 0, 1)[vi] * 140).astype(np.uint8)
ignis_bl._bordes = _bordes

def inoxidable(o):
    """Cambia el acero comun por metales del mismo tono que el juego no oxida: los cordones de soldadura quedan azulados por el calor y las tuercas
    no se tocan (un poco de oxido les va bien)."""
    n = o.name.split(".")[0]
    for i, m in enumerate(o.data.materials):
        k = {"acero": "aluminio_cepillado", "acero_oscuro": "acero_oscuro" if n == "tu" else "niobio" if n == "t" else "titanio"}.get(m.name.split(".")[0])
        if k: o.data.materials[i] = mat(k)

def limpia(G):
    """Saca lo vacio y, en los niveles de lejos, lo que mide menos que un par de pixeles."""
    s = []; c = TAM * (0, .016, .05)[NIV]
    for o in G:
        if not OXIDA: inoxidable(o)
        n = len(o.data.vertices)
        if n and NIV: q = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", q); q = q.reshape(-1, 3); n = np.linalg.norm(q.max(0) - q.min(0)) >= c
        s.append(o) if n and len(o.data.polygons) else quitar(o)
    return s
def cerrar(id, F, M=None, zp=None, **k):
    """Limpia y arma las Piezas de un motor de una camara (F fijo, M la parte que pivota)."""
    F = limpia(F); M = limpia(M) if M is not None else None
    if AVISO: AVISO(F, M or [])
    return pm.cerrar(id, F, M, zp, **k)
def en_su_lugar(M, T):
    """Copias de las partes moviles llevadas a su enganche (para el control)."""
    O = []
    for o in M:
        c = copia(o); c.data.transform(T); O.append(c)
        if o.name in EJES: EJES[c.name] = ([T @ q for q in EJES[o.name][0]], EJES[o.name][1])
    return O
def cerrar_varias(id, F, M, sub, sitios, dz=0.0, fuego=None, extra=(), ao=(.45, .3)):
    """Motor con una malla movil repetida: M en ejes locales (origen en el enganche, +X hacia afuera), sitios = [(nombre, pos, rumbo)]; fuego = (pos local, diametro) de la malla movil."""
    D, L = medidas(id); F, M = limpia(F), limpia(M)
    if AVISO:
        q = [o for n, p, a in sitios[:1] for o in en_su_lugar(M, Matrix.Translation(p) @ Matrix.Rotation(gr(a), 4, "Z"))]; AVISO(F, q); quitar(*q)
    a = Pieza(id, recortar(F, L), [("arriba", (0, 0, L)), ("abajo", (0, 0, 0))] + list(extra) + [(n, tuple(p), Quaternion((0, 0, 1), gr(a))) for n, p, a in sitios], ao=ao[0])
    return [a, Pieza(id + "__" + sub, M, [("fuego", tuple(fuego[0]), None, fuego[1])], ao=ao[1])]

# ================================================================ motores
def motor_alambique():
    """Alcohol y oxigeno (clase A-4 de 1942 / Redstone): camara en pera con 18 copas de inyeccion, bomba con turbina de vapor y bastidor de caños."""
    id = "motor_alambique"; D, L = medidas(id); T = Tobera(.746, .197, .62, .44, .35, .0, an=15, ae=14, n=12); F = Grupo(); zc, Rc = 1.06, .47
    esf = lambda R, t, a=0: pol(R * math.sin(gr(t)), a, zc + R * math.cos(gr(t))); eje = lambda t, a=0: pol(math.sin(gr(t)), a, math.cos(gr(t)))
    # ---- camara de chapa soldada en forma de pera; por dentro, bocas de las 18 copas
    P = pared(T, 0, .95, .026, .0045) + [(Rc * math.sin(gr(t)), zc + Rc * math.cos(gr(t))) for t in (97, 83, 68, 53, 38, 22, 8, 0)]; W = Grupo(); W.r = lambda z: float(np.interp(z, [q[1] for q in P], [q[0] for q in P]))
    F += interior(T, [(.03, "hollin"), (.45, "acero"), (.72, "inox_usado"), (9, "oxidado")], 40, 1, .005) + [hollin_en(torno("id", [(0, 1.5), (.17, 1.466), (.31, 1.374), (.4, 1.25), (.437, zc), (.44, .97)], ["acero", "acero", "acero", "oxidado", "oxidado"], 28), lambda x, y, z: .78 + .2 * math.sin(9 * math.atan2(y, x)) * min(1, math.hypot(x, y) / .3)), torno("p", P, "acero", 40, suave=60), torno("lb", [(T.re, 0), (P[0][0] + .005, 0), (P[0][0] - .003, .034)], "acero_oscuro", 40, suave=25)]
    for z, w, m in ((.62, .03, "acero_oscuro"), (.965, .016, "acero_oscuro"), (1.2, .012, "acero_oscuro"))[:1 if NIV else 3]: F.append(torno("h", [(W.r(z - w / 2) - .002, z - w / 2), (W.r(z) + .006, z), (W.r(z + w / 2) - .002, z + w / 2)], m, 40, suave=60))
    copas = [(50, 42, 15 + 30 * k) for k in range(12)] + [(21, 20, 60 * k) for k in range(6)]
    for t, n, f, incl in ((50, 12, 15, 42), (21, 6, 0, 20)):
        b = esf(Rc - .012, t); u = eje(incl)
        if NIV: F += anillo_de(tp(b, u, [(.084, .01), (.072, .03), (.077, .115), (.046, .148)] if NIV == 1 else [(.08, 0), (.07, .13)], "acero", 9, 40), n, f) + ([anillo_de(tp(esf(.433, t), -eje(t), [(.052, .003), (0, .003)], "hollin", 8), n, f)[0]] if NIV == 1 else [])
        else: F += anillo_de(tp(b, u, [(.086, -.01), (.086, .022), (.069, .026), (.069, .096), (.079, .1), (.079, .118), (.05, .146)], ["acero_oscuro", "acero_oscuro", "acero", "acero_oscuro", "acero_oscuro", "acero"], 10, 40), n, f) + anillo_de(tp(b + u * .143, u, [(.05, .003), (.029, .006), (.029, .03), (.017, .034)], ["acero", "laton", "laton"], 6, 20), n, f) + anillo_de(tp(esf(.433, t), -eje(t), [(.06, -.004), (.047, .006), (0, .004)], ["laton", "hollin"], 8), n, f) + anillo_de(hexa(pol(.1, 0, 1.80 if n == 12 else 1.885), X, .027, .03, "laton"), n, f)
        c = b + u * .18; q = [c, c + u * .04, pol(.405, 0, 1.715), pol(.1, 0, 1.80)] if n == 12 else [c, c + u * .05, pol(.235, 0, 1.885), pol(.1, 0, 1.885)]
        F += anillo_de(cano(q, .0175, "aluminio_cepillado", 6, 3.2 if n == 12 else 2.4, 2)[0], n, f)
    F += [tp((0, 0, 1.51), Z, [(.115, 0), (.115, .024), (.074, .026), (.074, .12), (.098, .124), (.098, .15), (.06, .156), (.06, .24)], ["acero", "acero", "aluminio", "acero", "acero", "acero", "aluminio"], 12), tp((0, 0, 1.74), Z, [(.05, 0), (.1, .015), (.112, .035), (.112, .175), (.098, .195), (.06, .205), (.06, .24)], "aluminio", 16)] + tuercas((0, 0, 1.534), Z, .096, 6, .009) + junta((0, 0, 1.985), Z, .056, 6, "inox_usado", R=.088, e=.01, lados=14)
    # ---- colector de alcohol junto a la salida y aros de refrigeracion con sus piquitos
    F += colec(.424, .1, .036, .043, 30, "acero", 40, 5, (-115, 135))
    for z, n in ((.225, 16), (.36, 14), (.5, 12), (.76, 14)):
        R = W.r(z) + .036; F += [tubo("co", [pol(R, 360 / 26 * i, z) for i in range(26)], .0125, "cobre", 5, cerrado=True), anillo(tubo("l", [pol(R, 0, z), pol(W.r(z + .035) - .004, 0, z + .035)], .0075, "cobre", 4, tapas=False), n)] if NIV == 0 else [tubo("co", [pol(R, 360 / 16 * i, z) for i in range(16)], .0125, "cobre", 4, cerrado=True)]
    # ---- turbobomba acostada: turbina de vapor al medio, bomba de alcohol (+X) y de oxigeno (-X)
    zt = 2.33; A = lambda x, y=0, z=0: V(x, y, zt + z)
    F += [tp(A(-.115), X, [(.07, 0), (.18, .025), (.208, .05), (.208, .09), (.226, .094), (.226, .126), (.208, .13), (.208, .17), (.18, .205), (.07, .23)], ["acero"] * 3 + ["acero_oscuro"] * 3 + ["acero"] * 3, 24)] + tuercas(A(.011), X, .217, 12, .009) + [poner(colec(.15, 0, .02, .027, 90, "acero_oscuro", 18, 4, (-110, 140))[0], eje_m(A(.105), X))]
    vo = caracol(A(-.27), X, .105, .03, .047, "aluminio", -Z, .035, lados=8, n=13); vf = caracol(A(.27), X, .105, .03, .047, "acero", -Z, .035, zurda=True, lados=8, n=13); F += vo + vf
    for s, m in ((1, "acero"), (-1, "aluminio")):
        e = X * s; F.append(tp(A(.105 * s), e, [(.07, 0), (.07, .05), (.13, .07), (.142, .09), (.142, .2), (.12, .226), (.07, .25), (.07, .27)], m, 18)); F += junta(A(.203 * s), e, .135, 8, "inox_usado", R=.16, e=.009, lados=20) + junta(A(.375 * s), e, .068, 6, "inox_usado", R=.1, e=.01, lados=16)
        F += cano([A(.38 * s), A(.475 * s), V(.475 * s, 0, 2.7)], .066, "aluminio" if s < 0 else "acero", 14, 1.5, 3, "acero_oscuro") + fuelle((.475 * s, 0, 2.7), Z, .068, .12, 3, "inox_pulido", .16, 13) + [tp((.475 * s, 0, 2.82), Z, [(.066, 0), (.066, .15), (.1, .152), (.1, .18), (.066, .18)], ["aluminio" if s < 0 else "acero"] + ["inox_usado"] * 3, 14), tp((.475 * s, 0, 2.95), Z, [(.07, 0), (0, 0)], "hollin", 10)]
    # ---- oxigeno al distribuidor central; alcohol a los dos bajantes y de ahi al colector de la salida
    F += cano([vo.p, V(vo.p.x, vo.p.y, 2.11), V(-.17, vo.p.y * .6, 2.055), V(0, 0, 2.055), V(0, 0, 1.99)], .05, "aluminio", 11, 1.15, 3)
    t = V(.462, 0, 1.915); F += cano([vf.p, V(vf.p.x, vf.p.y, 2.1), V(.36, vf.p.y * .5, 2.02), t], .053, "acero", 12, 1.3, 3) + [bola(t, .072, "acero", 11)]
    for s in (1, -1):
        c = cano([t, pol(.572, 30 * s, 1.8), pol(.572, 30 * s, .68), pol(.51, 30 * s, .36), pol(.436, 30 * s, .11)], .04, "acero", 10, 2.0, 3); F += c + fuelle(pol(.572, 30 * s, 1.28), -Z, .042, .11, 4, "inox_usado", .18, 10) + junta(pol(.572, 30 * s, .86), Z, .04, 4, "acero_oscuro", R=.062, lados=10)
        F += cano([pol(.538, 30 * s, .5), pol(.485, 50 * s, .475), pol(.462, 76 * s, .43), pol(.462, 102 * s, .37), pol(.445, 122 * s, .25), pol(.43, 127 * s, .11)], .028, "acero", 8, 2.0, 2) + [tp(pol(.54, 30 * s, .5), pol(1, 118 * s), [(.034, .03), (.034, .058)], "acero_oscuro", 8)]
    F += linea([pol(.54, -30, .99), pol(.5, -20, .93), pol(W.r(.76) + .04, -12, .77)], .011, "cobre") + linea([pol(.535, 33, .56), pol(.44, 36, .6), pol(W.r(.5) + .04, 40, .51)], .01, "cobre") + linea([pol(.5, -33, .4), pol(.42, -38, .42), pol(W.r(.36) + .04, -44, .37)], .01, "cobre")
    # ---- escape de la turbina: un caño a cada lado, uno con intercambiador de calor
    for s in (1, -1):
        c = cano([V(0, s * .13, 2.22), V(0, s * .3, 2.07), V(0, s * .565, 1.95), V(0, s * .565, .8), V(0, s * .53, .5), V(0, s * .53, .23)], .056, "acero_oscuro", 12, 1.5, 3); F += c + [tp(V(0, s * .53, .25), Z, [(.054, 0), (0, 0)], "hollin", 12), tp(V(0, s * .53, .228), Z, [(.053, 0), (.063, 0), (.063, .02), (.055, .022)], "acero_oscuro", 12)] + junta(V(0, s * .16, 2.193), V(0, s * .75, -.66), .056, 6, "acero_oscuro", R=.084, e=.01) + fuelle(V(0, s * .565, .98), -Z, .057, .11, 3, "inox_usado", .16, 12)
        F += [puntal(V(x, s * W.r(.52) * .96, .53), V(x * .8, s * .5, .53), .011, "acero", 6) for x in (.05, -.05)] + [tp(V(0, s * .533, .515), Z, [(.059, 0), (.067, 0), (.067, .03), (.059, .03)], "acero", 12)]
    F.append(tp((0, -.565, 1.2), Z, [(.055, 0), (.078, .01), (.078, .035), (.068, .04), (.077, .07), (.068, .08), (.077, .11), (.068, .12), (.077, .15), (.068, .16), (.078, .165), (.078, .19), (.055, .2)], ["acero"] * 3 + ["cobre"] * 6 + ["acero"] * 3, 12, 25))
    pata = lambda a, k, z: pol(.585, a, 1.95).lerp(pol(.606, 30 + 60 * k, 2.95), z - 1.95)      # punto de una pata alta del bastidor
    # ---- vapor: tanque ovalado de peroxido, tanque de catalizador y generador
    o = V(0, .368, 2.52); F += [bola(o, .165, "pintura_celeste", 16, (1, 1, 1.6)), tp(o - Z * .012, Z, [(.161, 0), (.17, .012), (.161, .024)], "acero", 16), tp(o + Z * .255, Z, [(.04, 0), (.04, .02), (.022, .024), (.022, .05), (0, .052)], ["acero", "acero", "laton", "laton"], 8), tp(o - Z * .29, Z, [(.02, 0), (.02, .03), (.036, .034)], "laton", 8)]
    for z in (-.1, .1): F += [tp(o + Z * z, Z, [(.148, -.014), (.157, -.013), (.157, .013), (.148, .014)], "acero", 16)] + [puntal(o + V(x, .11, z), pata(75 if x > 0 else 105, 1, o.z + z), .011, "acero", 5) for x in (.08, -.08)]
    g = V(.27, .315, 2.36); F += [tp(g, Z, [(0, 0), (.03, .004), (.05, .02), (.05, .19), (.062, .192), (.062, .212), (.045, .216), (.03, .24), (0, .245)], ["acero_oscuro"] * 4 + ["acero"] * 2 + ["acero_oscuro"] * 2, 14)] + tuercas(g + Z * .212, Z, .055, 6, .006) + cano([g + V(0, 0, .01), g + V(0, 0, -.07), V(.18, .2, 2.24), V(.115, .13, 2.27)], .027, "acero_oscuro", 8, 1.6, 2)
    kt = V(-.27, .315, 2.3); F += [tp(kt, Z, [(0, 0), (.04, .004), (.06, .03), (.06, .25), (.04, .28), (.014, .285), (.014, .32)], ["pintura_crema"] * 5 + ["laton"], 14)] + [tp(kt + Z * z, Z, [(.063, 0), (.063, .018)], "acero", 12) for z in (.07, .2)]
    F += linea([o - Z * .28, o - Z * .33, V(.13, .36, 2.17), V(.345, .31, 2.22), g + V(.075, -.015, .1), g + V(.04, -.01, .1)], .013, "aluminio_cepillado") + linea([kt, kt - Z * .07, V(-.13, .36, 2.12), V(.19, .39, 2.12), g + V(.05, .07, -.03), g + V(.045, 0, .04)], .009, "laton") + [puntal(q + V(0, .03, z), pata(a, k, q.z + z), .011, "acero", 5) for q, a, k in ((g, 45, 0), (kt, 135, 2)) for z in (.05, .19)]
    # ---- botellas de aire a presion con su colector y reductor
    for a in (244, 260, 280, 296): b = pol(.47, a, 2.2); F += [tp(b, Z, [(0, 0), (.036, .006), (.052, .04), (.052, .42), (.036, .47), (.015, .485), (.015, .515)], ["pintura_verde"] * 5 + ["laton"], 12), hexa(b + Z * .505, Z, .02, .03, "laton")] + [tp(b + Z * z, Z, [(.055, 0), (.055, .02)], "acero", 12) for z in (.1, .34)]
    F += [tubo("p", [pol(.414, 236 + 17 * i, z) for i in range(5)], .011, "acero", 5) for z in (2.31, 2.55)] + [puntal(pol(.414, a, z), pata(b, k, z), .011, "acero", 5) for a, b, k in ((236.5, 225, 3), (303.5, 315, 5)) for z in (2.31, 2.55)] + linea([pol(.47, a, 2.745) for a in (244, 260, 280, 296)] + [pol(.44, 312, 2.72), V(.2, -.2, 2.66)], .008, "cobre", rac=False) + [tp(V(.2, -.2, 2.6), Z, [(0, 0), (.035, 0), (.035, .06), (.022, .066), (.022, .11), (0, .11)], ["laton", "laton", "laton", "acero", "acero"], 10)] + linea([V(.2, -.2, 2.6), V(.2, -.2, 2.5), V(.23, -.17, 2.44)], .008, "cobre")
    # ---- bastidor de caños soldados, de la camara al aro de montaje
    B, N, C = [pol(.496, 60 * k, 1.08) for k in range(6)], {a % 360: pol(.585, a, 1.95) for k in range(6) for a in (60 * k - 15, 60 * k + 15)}, [pol(.606, 30 + 60 * k, 2.95) for k in range(6)]; mb = "pintura_musgo"
    F += [torno("ar", [(.58, 2.955), (.632, 2.955), (.648, 2.968), (.648, L), (.58, L), (.58, 2.955)], mb, 36, suave=25), tubo("co", [pol(.496, 15 * i, 1.08) for i in range(24)], .02, mb, 6, cerrado=True)] + tuercas((0, 0, 2.955), -Z, .619, 18, .009, raros=(3,))
    for k in range(6): F += [puntal(B[k], N[(60 * k + s * 15) % 360], .02, mb, 6) for s in (1, -1)] + [puntal(N[(60 * k + a) % 360], C[k], .018, mb, 6) for a in (15, 45)] + [puntal(N[(60 * k - 15) % 360], N[60 * k + 15], .016, mb, 6)] + ([puntal(N[60 * k + 15], N[60 * k + 45], .016, mb, 6)] if k not in (1, 4) else []) + [placa_en([(.462, 1.0), (.5, 1.06), (.5, 1.1), (.452, 1.19)], .012, mb, 60 * k, s * .02) for s in (1, -1)]
    if NIV == 0: F += [bola(q, .029, mb, 6) for q in list(N.values()) + B]
    F += [puntal(A(.31 * s, y * .11, -.09), N[a], .015, mb, 6) for s, y, a in ((1, 1, 15), (1, -1, 345), (-1, 1, 165), (-1, -1, 195))]
    # ---- valvulas, caja de conexiones, mazos y lineas de control
    v = valv(V(-.09, vo.p.y * .3, 2.055), X, .05, V(-.3, -1, .0), "aluminio", la=.15, n=6, bri=False, lados=12); F += v; w, w2 = [valv(pol(.572, 30 * s, 1.55), Z, .04, pol(1, 125 * s), "aluminio", la=.12, bri=False, lados=12) for s in (1, -1)]; F += w + w2
    c1 = cajita(pol(.575, 150, 2.13), (.21, .17, .07), "pintura_gris", Z, pol(1, 150), 3, 1); F += c1 + [puntal(pol(.57, 150 + s * 9, 1.96), pol(.57, 150 + s * 9, 2.05), .01, mb, 6) for s in (1, -1)]
    K = sorted(c1.con, key=rum); F += mazo([K[2], K[2] + Z * .035, pol(.52, 160, 2.29), pol(.49, 171, 2.14), pol(.46, 188, 2.02), pol(.36, 215, 1.99), v.p], .01, 1) + mazo([K[1], K[1] + Z * .035, pol(.5, 151, 2.33), pol(.4, 150, 2.36), A(-.24, .2, .04), A(-.2, .165, .04)], .008, 0) + mazo([K[0], K[0] + Z * .035, pol(.54, 141, 2.34), pol(.5, 137, 2.5), pol(.46, 135, 2.62), kt + V(0, 0, .36), kt + V(.12, .06, .4), o + V(-.02, 0, .34), o + V(0, 0, .3)], .009, 0)
    F += cable([w.p, w.p + V(0, -.02, .05), pol(.525, 41, 1.72), pol(.5, 38, 2.1), V(.36, .3, 2.5), g + V(.03, -.01, .27), g + V(0, 0, .24)], .007, "goma") + linea([A(.27, -.12, .1), A(.27, -.2, .16), V(.38, -.27, 2.6), pol(.5, 322, 2.88), pol(.59, 322, 2.972)], .009, "cobre") + linea([A(-.27, .1, .12), A(-.27, .16, .2), V(-.38, .2, 2.72), pol(.5, 158, 2.86), pol(.59, 158, 2.972)], .011, "aluminio_cepillado")
    # ---- letreros y uso
    F += [calco_p(W, "oxido_0", 200, .84, .2), calco_p(W, "oxido_1", 330, .98, .18), calco_p(W, "oxido_chorreado_1", 75, 1.02, .2), calco_p(W, "oxido_chorreado_0", 258, .5, .14), calco_p(W, "hollin_0", 150, .04, .1), calco_p(W, "placa_motor", 352, 1.24, .07), calco_p(W, "rasponazo_0", 12, .84, .1)]
    F += [calco_cil("n2", .0525, gr(262), 2.42, .035)] if 0 else []
    F += [poner(calco_cil("etoh", .1425, gr(-60), 0, .05), eje_m(A(.27), X) @ Matrix.Rotation(gr(90), 4, "Z")), poner(calco_cil("corrosivo", .166, gr(90), 0, .07), Matrix.Translation(o + V(0, 0, .05))), calco("alto_voltaje", pol(.6105, 150, 2.14), pol(1, 150), .06), calco("serie_3", pol(.6105, 150, 2.05), pol(1, 150), .025)] + tarjeta(w.p + V(0, 0, -.03), .03, "plastico_rojo", pol(1, 75)) + tarjeta(pol(.53, 262, 2.68), .028, "plastico_amarillo", pol(1, 262))
    hollin_en([q for q in F if q.name.startswith(("p", "co", "lb", "t"))], lambda x, y, z: max(0, 1 - z / .3) * .75)
    return cerrar(id, F)

def motor_yunque():
    """Generador de gas clasico de queroseno (clase H-1 / RS-27): campana de tubos zunchada, turbobomba acostada con caja de engranajes."""
    id = "motor_yunque"; D, L = medidas(id); T = Tobera(1.15, .2033, 1.14, .262, .26, .34, an=32, ae=10, n=16); zp = 2.22; zi = T.zi; F, M = Grupo(), Grupo()
    # ---- campana: tubos de la salida al inyector, zunchos, aro de retorno y colector de combustible
    W = Pared(T, .05, 1.66, .008, 80, tol=.006); M += interior(T, [(.045, "hollin"), (.8, "tobera_canales"), (1.05, "tobera_negra"), (1.4, "hollin"), (9, "tobera_cobre")], 48, .5) + inyector(T) + W.malla("inox_usado") + boca(T, .03, .03, lados=44)
    M += colec(T.re + .03, .036, .024, m="inox_usado", lados=44, sec=4, arco=(-110, 125)); rp = lambda z: W.r(z) - .012
    for z, w, h, m in ((.13, .012, .03, "acero"), (.23, .012, .026, "inox_usado"), (.34, .012, .026, "inox_usado"), (.46, .012, .026, "inox_usado"), (.59, .012, .026, "inox_usado"), (.73, .012, .028, "acero"), (.87, .012, .028, "inox_usado"), (1.0, .013, .03, "inox_usado")): M += W.banda(z, w, h, m)
    M += W.banda(1.42, .012, .05, "acero", 30) + W.banda(1.53, .012, .05, "acero", 30) + colec(W.r(1.58) + .034, 1.585, .034, .05, -78, "inox_usado", 38, 6)
    # ---- brida del inyector, domo de oxigeno con costillas y cardan
    M += acodada(.268, 1.66, 1.77, .068, 20, .0098, lados=32, raros=(3, 4, 15)) + [torno("d", [(.29, 1.77), (.284, 1.80), (.235, 1.875), (.15, 1.925), (.12, 1.94), (.115, 2.0), (.15, 2.005), (.15, 2.04), (0, 2.04)], ["aluminio"] * 5 + ["acero"] * 3, 28)] + anillo_de(placa("n", [(.12, 1.99), (.16, 1.955), (.275, 1.86), (.28, 1.79), (.12, 1.90)], .014, "aluminio"), 10, 9)
    f, m = cruceta((0, 0, zp), .2, .16, zp - 2.04); M += m; F += f + marco_empuje(zp + .16, .15, L, .4, .02, "acero_estructura", 8, .09, .06, fase=22.5, tor=20)
    # ---- turbobomba acostada: bomba de oxigeno (+Y), caja de engranajes y bomba de queroseno (-Y); la turbina abajo
    xb, za, zt = .55, 1.80, 1.43
    def lobulo(e, d=30): return [(xb + (.13 + e) * math.cos(gr(t)), za + (.13 + e) * math.sin(gr(t))) for t in range(0, 181, d)] + [(xb - .005 + (.12 + e) * math.cos(gr(t)), zt + (.12 + e) * math.sin(gr(t))) for t in range(180, 361, d)]
    M += [placa("g", lobulo(0), .09, "aluminio", "XZ", .006), placa("g", lobulo(.016), .022, "aluminio_cepillado", "XZ")] + tuercas_en([(x, .011, z) for x, z in lobulo(.006, 45)] + [(xb + .136, .011, 1.62)], Y, .0075) + tuercas_en([(x, -.011, z) for x, z in lobulo(.006, 45)] + [(xb + .136, -.011, 1.62)], -Y, .0075)
    for s, mt in ((1, "aluminio"), (-1, "aluminio_cepillado")):
        e = Y * s; M.append(tp((xb, .035 * s, za), e, [(.1, 0), (.1, .02), (.125, .03), (.135, .045), (.135, .09), (.12, .11), (.098, .13), (.088, .165)], mt, 20)); M += junta((xb, .125 * s, za), e, .118, 12, mt, "inox_usado", R=.142, e=.009) + junta((xb, .206 * s, za), e, .076, 8, "inox_usado", R=.108, e=.012, k=6)
    vo = caracol((xb, .105, za), Y, .1, .03, .046, "aluminio", -X, .03, zurda=True); vf = caracol((xb, -.105, za), Y, .1, .03, .046, "aluminio_cepillado", -X, .05, zurda=True); M += vo + vf
    # turbina con su colector de gas y codo de escape
    M.append(tp((xb, -.035, zt), -Y, [(.085, 0), (.1, .02), (.13, .03), (.138, .05), (.138, .12), (.12, .14), (.105, .165), (.095, .19)], ["inox_usado"] * 3 + ["inconel"] * 4, 20)); M += junta((xb, -.226, zt), -Y, .094, 12, "inox_usado", R=.126, e=.01)
    M.append(poner(colec(.128, 0, .026, .036, 0, "inconel", 20, 5, (-120, 120))[0], eje_m((xb, -.1, zt), -Y)))
    # ---- escape: codo, fuelle, intercambiador de calor y conducto chato pegado a la campana que sale en codo
    ex, ey = .505, -.355; M += cano([(xb, -.23, zt), (.54, ey, zt), (ex, ey, 1.19)], .09, "inconel", 16, 1.25, 4, "acero_oscuro") + fuelle((ex, ey, 1.2), -Z, .092, .1, 4, "inox_pulido", .15, 14)
    M.append(tp((ex, ey, 1.1), -Z, [(.09, 0), (.12, 0), (.12, .02), (.107, .025), (.113, .065), (.106, .07), (.113, .11), (.106, .115), (.113, .155), (.106, .16), (.113, .2), (.107, .245), (.12, .25), (.12, .27), (.09, .27)], ["inox_usado"] * 3 + ["inconel"] * 8 + ["inox_usado"] * 3, 16, 25)); M += tuercas((ex, ey, 1.1), Z, .107, 8, .0072) + tuercas((ex, ey, .83), -Z, .107, 8, .0072)
    az = rum((ex, ey)); r0 = math.hypot(ex, ey); q = [(az, r0, .835, .09, .09), (az, r0 + .004, .72, .088, .095), (az, .632, .56, .08, .105), (az, .646, .42, .073, .112), (az - .6, .655, .32, .069, .112), (az - 4, .66, .235, .066, .1), (az - 10, .662, .185, .064, .092), (az - 17.5, .668, .165, .064, .09)]
    Q = [pol(r, a, z) for a, r, z, _, _ in q]; M += [barrido(Q, [(a, b) for *_, a, b in q], ["inconel"] * 6 + ["acero_oscuro"], lados=lad(16)), barrido([Q[-1] + (Q[-2] - Q[-1]) * k for k in (0, .9)], [(.061, .087), (.058, .08)], "hollin", lados=lad(14))]
    for k, (a, b) in ((1, (.094, .101)), (3, (.079, .118))): t = (Q[k + 1] - Q[k - 1]).normalized(); M.append(barrido([Q[k] - t * .014, Q[k] - t * .013, Q[k] + t * .013, Q[k] + t * .014], [(a * .93, b * .93), (a, b), (a, b), (a * .93, b * .93)], "acero", lados=lad(16)))
    M += [bloque(pol(W.r(.56) + .06, az + s * 7.55, .565), (.114, .012, .05), "acero", pol(1, az)) for s in (-1, 1)]
    # ---- generador de gas parado bajo la turbina, con su arrancador solido
    g = V(.53, -.1, 1.03); M += [tp(g, Z, [(0, 0), (.045, 0), (.062, .008), (.062, .034), (.05, .038), (.05, .14), (.04, .17), (.03, .185), (.03, .26)], ["inox_usado"] * 4 + ["inconel", "acero_oscuro", "inconel", "inconel"], 16)] + tuercas(g + Z * .034, Z, .056, 8, .005)
    b = g + V(.03, .06, .1); M += [tp(b, V(.2, .75, .5), [(.025, -.03), (.025, .02), (.036, .025), (.036, .13), (.026, .145), (0, .145)], ["inconel", "acero", "pintura_amarilla", "acero", "acero"], 12)]
    # ---- caños principales: oxigeno al domo, queroseno al colector de la campana
    p = vo.p; v1 = valv(p - X * .085, -X, .046, V(0, .5, 1), "aluminio", la=.17); M += v1 + cano([p, p - X * .2, V(.2, .07, 1.885)], .046, "inox_usado", 14, 1.4)
    p = vf.p; g1 = [p, V(.40, p.y, p.z), V(.22, -.36, 1.93), V(.105, -.425, 1.80), V(.075, -.355, 1.60)]; c = cano(g1, .043, "inox_usado", 12, 1.7, 3, "acero_oscuro", "a", 8); v2 = valv(g1[1].lerp(g1[2], .55), g1[2] - g1[1], .043, V(-.3, -.6, 1), "aluminio", la=.16); M += c + v2 + cinta(c.Q, .8, .92, .043)
    # ---- entradas por el plano del cardan
    for s in (1, -1): a = paso(F, M, (.525, .365 * s), zp, L, .074, .13, "aluminio", baja=.07); M += cano([(xb, .21 * s, za), (xb - .005, .365 * s, za), a], .074, "aluminio" if s > 0 else "inox_usado", 16, 2.0, 4)
    # ---- lineas del generador, del intercambiador y sangrados
    M += linea([V(.47, .12, 1.665), V(.44, .13, 1.5), V(.44, .1, 1.1), g + V(-.03, .05, -.04), g + V(-.02, 0, 0)], .013, "inox_pulido") + linea([V(.47, -.13, 1.665), V(.385, -.17, 1.5), V(.385, -.17, 1.05), g + V(-.02, -.04, -.05), g + V(.02, 0, 0)], .013, "inox_usado")
    v3 = valvita(V(.44, .1, 1.24), Z, .013, V(-.3, 1, 0)); M += v3 + valvita(V(.385, -.17, 1.2), Z, .013, V(-1, -.4, 0))
    M += linea([V(ex + .02, ey - .105, 1.05), V(ex + .03, ey - .15, 1.07), V(.42, -.5, 1.3), V(.3, -.46, 1.62), V(.36, -.36, 1.9)], .012, "cobre") + linea([V(ex - .06, ey - .09, .87), V(.36, -.47, .9), V(.3, -.42, 1.2), pol(.44, 300, 1.45), pol(W.r(1.45) - .01, 300, 1.45)], .012, "cobre")
    M += rodeo(.345, (140, 1.80), (285, 1.74), 1.86, .007, "cobre", .28) + rodeo(.315, (30, 1.36), (150, 1.30), 1.24, .008, "inox_pulido", rp)
    # ---- mezclador de aditivo, cajas, mazos y actuadores del lado de atras
    k = 172; M += [tp(pol(.375, k, 1.28), Z, [(0, 0), (.05, .0), (.062, .03), (.062, .25), (.05, .28), (.02, .29), (0, .29)], ["aluminio", "aluminio", "pintura_crema", "aluminio", "aluminio", "acero"], 16)] + [tp(pol(.375, k, 1.28 + z), Z, [(.066, 0), (.066, .02)], "acero", 14) for z in (.06, .2)] + [bloque(pol(.31, k, 1.28 + z), (.09, .05, .02), "acero", pol(1, k)) for z in (.07, .21)]
    c1 = cajita(pol(.375, 106, 1.5), (.15, .19, .07), "aluminio_negro", pol(1, 196), pol(1, 106), 3); c2 = cajita(pol(.36, 250, 1.36), (.1, .13, .05), "pintura_gris", pol(1, 160), pol(1, 250), 2); M += c1 + c2 + [bloque(pol(.32, 106, z), (.07, .1, .02), "acero", pol(1, 106)) for z in (1.44, 1.56)] + [bloque(pol(.31, 250, 1.36), (.08, .06, .06), "acero", pol(1, 250))]
    M += mazo([c1.con[2], c1.con[2] + c1.d * .06, pol(.47, 66, 1.68), pol(.44, 62, 1.86), V(.33, .27, 2.03), v1.p + V(-.02, .03, .03), v1.p], .011) + mazo([c1.con[0], c1.con[0] + c1.d * .06, pol(.5, 62, 1.42), V(.42, .27, 1.3), v3.p], .008, 1) + mazo([c2.con[1], c2.con[1] + c2.d * .05, pol(.44, 285, 1.5), pol(.5, 292, 1.72), v2.p + V(0, -.1, -.1), v2.p + V(0, -.03, .02), v2.p], .008, 1)
    for k in (135, 225):
        a, b = pol(.6, k, L - .07), pol(.43, k, 1.46); C, S = pistones(a, b, .04, .52, pas=pol(1, k + 90), lado=pol(1, k)); F += C + orejas(pol(.6, k, L - .015), pol(1, k + 90), -Z, .07, .055, .014, .05) + [viga("vg", pol(.42, k, L - .03), pol(.62, k, L - .012), .09, .022, "acero_estructura"), puntal(pol(.13, k, zp + .185), pol(.56, k, L - .03), .014, "acero_estructura", 6)]
        M += S + [placa_en([(.27, 1.40), (.45, 1.44), (.46, 1.48), (.27, 1.56)], .012, "acero", k, s * .028) for s in (-1, 1)]
    M += [puntal(pol(.33, a, 1.74), V(.46, y, z), .014, "acero", 6) for a, y, z in ((14, .04, 1.73), (-14, -.04, 1.73))] + [puntal(pol(.29, a, 1.44), V(.45, y, 1.5), .014, "acero", 6) for a, y in ((14, .03), (-14, -.03))]
    # ---- marcas de uso y letreros
    M += [calco_p(W, "hollin_0", -62, .2, .3), calco_p(W, "hollin_1", 20, .16, .26), calco_p(W, "quemadura_0", 150, .5, .22), calco_p(W, "serie_4", 200, .66, .07), calco_p(W, "rasponazo_1", 250, .3, .12)]
    M += [calco("inspeccion", V(xb, .0455, 1.62), Y, .05), calco("placa_motor", V(xb, -.0455, 1.62), -Y, .05), calco("alto_voltaje", pol(.4115, 106, 1.52), pol(1, 106), .05), calco("serie_7", pol(.4115, 106, 1.46), pol(1, 106), .022)] + tarjeta(V(.62, .02, 1.95), .03, "plastico_rojo", Y) + tarjeta(pol(.4, 262, 1.3), .025, "plastico_amarillo", pol(1, 262))
    hollin_en([o for o in M if o.name.startswith(("pt", "h"))], lambda x, y, z: max(0, 1 - z / .5) * .8)
    return cerrar(id, F, M, zp)

def _camara_nervada(T, zp, n=28, fino=False):
    """Camara de ciclo cerrado (familia RD-170/191): camisa con nervios y aros, dos colectores de queroseno, cabeza de gas caliente con fuelle y anillo de cardan.
    Eje en el origen y +X hacia afuera; todo es movil. Devuelve (partes, contorno exterior)."""
    M = Grupo(); P = pared(T, .03, 1.94, .026, .006 if fino else .01); W = Grupo(); W.r = lambda z: float(np.interp(z, [q[1] for q in P], [q[0] for q in P])); zi = T.zi
    M += interior(T, [(.05, "hollin"), (1.02, "tobera_canales"), (1.35, "tobera_negra"), (1.7, "hollin"), (9, "tobera_cobre")] if fino else [(.919, "tobera_canales"), (1.326, "tobera_negra"), (9, "hollin")], n + (4 if fino else 0), .5, .005 if fino else .012) + (inyector(T) if fino else [hollin_en(torno("iy", [(0, zi), (T.rc + .005, zi)], "tobera_cobre", 16), lambda x, y, z: 1)])
    M += [canales(torno("p", P, ["tobera_canales" if (a[1] + b[1]) / 2 < 1.02 else "inconel" if (a[1] + b[1]) / 2 < 1.45 else "tobera_negra" if (a[1] + b[1]) / 2 < 1.68 else "inox_usado" for a, b in zip(P, P[1:])], n, suave=60)), torno("lb", [(T.re, 0), (T.re + .032, .004), (W.r(.05) - .003, .055)], "inox_usado", n, suave=25)]
    for z, h, e, m in ([(.15 + .115 * i, .042, .021, "acero") for i in range(8)] + [(1.22, .04, .016, "acero"), (1.36, .04, .016, "acero")] if fino else [(.18 + .145 * i, .054, .023, "acero") for i in range(6)] + [(1.28, .042, .018, "acero")])[::NIV + 1 if NIV < 2 else 9]:
        a, b = W.r(z - h / 2) - .003, W.r(z + h / 2) - .003; M.append(torno("h", [(a, z - h / 2), (W.r(z) + e, z), (b, z + h / 2)], m, n, suave=25))
    # colectores: a media campana y en la garganta, unidos por caños que bajan pegados a la camisa
    M += colec(W.r(1.06) + .022, 1.06, .034, .044, 180, "inox_usado", n, 5 if fino else 3, (-105, 155)) + colec(W.r(1.75) + .033, 1.75, .042, .054, 180, "inox_usado", n - 4, 5 if fino else 4, (-150, 140))
    for a in (130, 230): M.append(tubo("t", [pol(W.r(1.75) + .07, a, 1.74), pol(W.r(1.6) + .08, a, 1.58), pol(W.r(1.38) + .06, a, 1.4), pol(W.r(1.08) + .05, a, 1.08)], .022, "inox_usado", 9 if fino else 6, tapas=False))
    # cabeza: brida del inyector, domo de gas y brida del cardan
    M += (acodada(.2, 1.94, 2.06, .095, 20, .0118, "inox_usado", "acero", 34, raros=(5, 6)) if fino else [tp((0, 0, 1.94), Z, [(.2, 0), (.292, 0), (.292, .12), (.2, .12)], ["acero", "inox_usado", "acero"], 20)] + tuercas((0, 0, 2.06), Z, .27, 8, .0135))
    M.append(torno("d", [(.255, 2.055), (.25, 2.12), (.215, 2.26), (.188, 2.38), (.188, 2.445), (.27, 2.445), (.27, 2.49), (.18, 2.495)][:: 1], ["inox_usado", "inox_usado", "inconel", "inconel", "acero", "acero", "acero"], 30 if fino else 17, suave=40))
    M += fuelle((0, 0, 2.49), Z, .18, 2 * (zp - 2.49), 5 if fino else 3, "inox_pulido", .13, 22 if fino else 13) + [torno("p", [(.232, zp - .036), (.285, zp - .036), (.285, zp + .036), (.232, zp + .036), (.232, zp - .036)], "acero", 24 if fino else 14, suave=25)]
    for s in (1, -1): M += [poner(placa("o", [(-.1, 2.455), (.1, 2.455), (.062, zp), (.035, zp + .055), (-.035, zp + .055), (-.062, zp)], .036, "acero", "XZ"), Matrix.Translation((0, s * .308, 0))), cil((0, s * .225, zp), Y * s, .034, .125, "acero_oscuro", 8), cil((s * .225, 0, zp), X * s, .034, .125, "acero_oscuro", 8)]
    return M, W
def motor_cacique():
    """Cuatro camaras de ciclo cerrado (clase RD-170): una sola turbobomba parada en el centro, dos precamaras, gas caliente a cada camara por conductos gruesos con fuelle."""
    id = "motor_cacique"; D, L = medidas(id); T = Tobera(1.43, .1177, 1.62, .19, .17, .17, an=36, ae=7, n=18); zp, R4, zd = 2.74, 1.155, 3.19; F = Grupo(); mf = "pintura_gris"
    M, W = _camara_nervada(T, zp, 26); az4 = [45 + 90 * k for k in range(4)]
    # ---- turbobomba: bomba de queroseno abajo, de oxigeno al medio, turbina y colector esferico de gas arriba
    F += [torno("p", [(0, 1.02), (.11, 1.03), (.155, 1.07), (.155, 1.2), (.21, 1.23), (.215, 1.42), (.24, 1.45), (.24, 1.56), (.17, 1.62), (.15, 1.7)], ["acero_oscuro"] * 3 + ["acero"] * 6, 20), torno("p", [(.15, 1.7), (.235, 1.74), (.245, 1.78), (.245, 1.95), (.3, 1.98), (.31, 2.03), (.31, 2.21), (.25, 2.27), (.2, 2.3), (.2, 2.38)], "aluminio", 22), torno("p", [(.2, 2.38), (.33, 2.4), (.4, 2.46), (.41, 2.52), (.41, 2.74), (.36, 2.82), (.28, 2.86), (.28, 2.93)], ["acero_oscuro"] + ["inconel"] * 6, 22), bola((0, 0, zd), .33, "inconel", 16)]
    for z, r, R, n in ((1.7, .15, .215, 0), (1.965, .24, .335, 9), (2.375, .2, .27, 8), (2.9, .28, .36, 10)): F += junta((0, 0, z), Z, r, n, "inox_usado", R=R, e=.018, lados=20)
    F += colec(.262, 1.33, .05, .058, 45, "acero", 22, 4, (-120, 135)); vs = [caracol((0, 0, 1.86), Z, .19, .05, .075, "aluminio", Y * s, .06, vuelta=165, n=5, lados=9) for s in (1, -1)]; F += vs[0] + vs[1]
    # ---- dos precamaras paradas a los costados: oxigeno por abajo, gas por arriba a la turbina
    for s, v in ((1, vs[0]), (-1, vs[1])):
        o = V(0, .8 * s, 0); F += [tp(o, Z, [(0, 1.58), (.12, 1.61), (.185, 1.72), (.185, 1.98), (.222, 1.99), (.222, 2.05), (.185, 2.06), (.185, 2.3), (.132, 2.44), (.132, 2.47)], ["acero_oscuro"] * 2 + ["inox_usado"] + ["acero"] * 3 + ["inconel"] * 3, 18)] + tuercas(o + Z * 2.05, Z, .204, 9, .012) + colec(.2425, 1.86, .042, .062, 0 if s > 0 else 180, "aluminio", 18, 4, (-115, 130), (0, o.y))
        F += cano([o + Z * 2.46, o + Z * 2.64, V(0, s * .37, 2.64)], .128, "inconel", 14, 1.15, 3, "acero_oscuro", "a", 8) + cano([v.p, V(v.p.x, o.y, 1.86)], .076, "aluminio", 10); w = valv(V(v.p.x, s * .43, 1.86), Y, .078, V(-s * .25, 0, -1), "aluminio", la=.25, bri=False, lados=12); F += w
        F += cano([V(0, s * .13, 1.12), V(0, s * .42, 1.12), o + Z * 1.36, o + Z * 1.6], .03, "inox_usado", 8, 2.0, 2) + valvita(V(0, s * .33, 1.12), Y, .032, -Z, la=.13) + [puntal(V(x * .1, s * .67, 2.2), V(x * .2, s * .2, 2.12), .022, "acero", 6) for x in (1, -1)]
    # ---- gas caliente: cuatro conductos con fuelle que bajan sobre cada camara; orejas fijas del cardan
    for a in az4:
        u = pol(1, a); q = u * R4; w = pol(1, a + 90); F += cano([u * .28 + Z * zd, q + Z * zd, q + Z * 2.985], .16, "inconel", 13, 1.1, 3, "acero_oscuro") + fuelle(u * .57 + Z * zd, u, .164, .2, 2, "inox_pulido", .17, 14) + [tp(q + Z * 2.955, Z, [(.155, 0), (.275, 0), (.275, .05), (.165, .055)], "acero", 16)] + tuercas(q + Z * 3.008, Z, .245, 7, .014)
        F += [poner(placa("o", [(-.2, 3.0), (-.064, zp), (-.035, zp - .055), (.035, zp - .055), (.064, zp), (.2, 3.0)], .036, "acero", "YZ"), Matrix.Rotation(gr(a), 4, "Z") @ Matrix.Translation((R4 + s * .308, 0, 0))) for s in (1, -1)]
        # queroseno: sube desde la bomba, da la vuelta y entra a la camara a la altura del cardan
        F += cano([pol(.3, a, 1.33), pol(.595, a, 1.33), pol(.595, a, 2.9), pol(.755, a, 2.9), pol(.755, a, 2.8)], .04, "inox_usado", 7, 1.9, 2) + fuelle(pol(.755, a, 2.81), -Z, .043, .14, 2, "inox_pulido", .18, 8)
        # nudo del marco: apoyo sobre el codo, cartelas hasta las orejas, viga al centro y puntales al aro
        F += [tp(q + Z * 3.3, Z, [(.15, 0), (.13, .06), (.13, .2)], mf, 12)] + [poner(placa("o", [(s * .29, 2.99), (s * .326, 2.99), (s * .326, 3.2), (s * .17, 3.62), (s * .1, 3.62), (s * .29, 3.12)], .03, mf, "XZ"), Matrix.Rotation(gr(a), 4, "Z") @ Matrix.Translation((R4, y, 0))) for s in (1, -1) for y in ((.12, -.12) if s > 0 else (.185, -.185))[:1 if NIV == 2 else 2]]
        F += [viga("vg", pol(.2, a, 3.58), pol(R4 + .15, a, 3.58), .15, .19, mf), viga("vg", q + Z * 3.58, pol(R4, a + 90, 3.58), .1, .15, mf)] + [puntal(q + pol(d, a + b, 3.64), pol(1.49, a + c, 3.98), .05, mf, 8) for d, b, c in ((.08, 0, 0), (.1, 90, 25), (.1, -90, -25))] + [puntal(pol(.86, a + 45 + s * 14, 3.6), pol(1.47, a + 45 + s * 13, 3.98), .034, mf, 7) for s in (1, -1)]
        # actuadores: dos por camara, del marco a la cabeza
        for s in (1, -1):
            l = lambda x, y, z: q + u * x + w * y + Z * z; ta, tb = l(.36, s * .42, 3.42), l(.27, s * .32, 2.03); C, S = pistones(ta, tb, .05, .5, pas=u * .64 - w * s * .77, lado=u * .5 + w * s, fino=False); F += C + [viga("vg", l(.1, s * .1, 3.55), l(.4, s * .47, 3.52), .1, .06, mf), bloque(ta + Z * .06, (.09, .09, .1), "acero", u * .64 - w * s * .77)]
            if a == 45: E = Matrix.Rotation(gr(-a), 4, "Z") @ Matrix.Translation(-V(q.x, q.y, 0)); M += [poner(o, E) for o in S] + [poner(placa("n", [(.27, 1.97), (.45, 2.0), (.45, 2.06), (.27, 2.1)], .05, "acero", "XZ"), Matrix.Rotation(gr(s * 50), 4, "Z"))]
    M += cano([V(-.4, 0, 2.72), V(-.4, 0, 2.02), V(-.22, 0, 1.79)], .037, "inox_usado", 9, 1.8, 2)
    F += [tp((0, 0, 3.47), Z, [(.15, 0), (.26, .02), (.26, .24), (0, .24)], mf, 16), torno("ar", [(1.42, 3.96), (1.56, 3.96), (1.56, L), (1.42, L), (1.42, 3.96)], mf, 40, suave=25)] + tuercas((0, 0, 3.96), -Z, 1.53, 16, .018, raros=(4,))
    # ---- oxigeno (+X) y queroseno (-X): entrada con fuelle, bomba de refuerzo y codo a la bomba principal
    for s, r, m, zb, zc, xc, bb, n in ((1, .15, "aluminio", 2.72, 2.12, .28, "pintura_azul", 9), (-1, .115, "acero", 2.78, 1.5, .2, "pintura_roja", 8)):
        o = V(1.06 * s, 0, 0); F += [tp(o, Z, [(r, 3.7), (r, 4.055), (r * 1.33, 4.06), (r * 1.33, L), (r, L)], [m] + ["inox_usado"] * 3, 15), tp(o + Z * 4.04, Z, [(r * 1.03, 0), (0, 0)], "hollin", 14), tp(o + Z * 3.86, Z, [(r * 1.015, 0), (r * 1.015, .07)], bb, 18)] + fuelle(o + Z * 3.5, Z, r * 1.03, .2, 3, "inox_pulido", .15, 14)
        F += [tp(o, Z, [(r * .9, zb), (r * .9, zb + .06), (r * 1.1, 2.86), (r * 1.3, 2.92), (r * 1.5, 3.0), (r * 1.5, 3.26), (r * 1.4, 3.33), (r, 3.4), (r, 3.5)], m, 18)] + junta(o + Z * 3.45, Z, r, 7, "inox_usado", R=r * 1.4, e=.016, lados=16) + junta(o + Z * 3.13, Z, r * 1.48, n, "inox_usado", R=r * 1.48 + .045, e=.014, lados=20) + junta(o + Z * (zb + .02), Z, r * .9, 7, "inox_usado", R=r * 1.3, e=.016, lados=16) + caracol(o + Z * 2.98, Z, r * 1.1, r * .2, r * .34, "inconel", Y * s, .12, lados=7, n=8)
        F += cano([o + Z * zb, V(1.06 * s, 0, zc), V(xc * s, 0, zc)], r * .88, m, 14, 1.35, 3, "acero_oscuro") + junta(V(.52 * s, 0, zc), X, r * .88, 7, "inox_usado", R=r * 1.27, e=.016, lados=16) + [puntal(V(s * .85, y, 3.55), V(s * (1.06 - r * 1.1), y * .8, 3.28), .024, mf, 6) for y in (.12, -.12)]
    # ---- botellones de helio, cajas y mazos
    for s in (1, -1):
        o = V(.12 * s, 1.1 * s, 3.18); F += [bola(o, .16, "titanio", 13), tp(o - Z * .016, Z, [(.15, 0), (.172, 0), (.172, .032), (.15, .032)], "acero", 13), puntal(V(o.x, .82 * s, 3.55), o + V(0, -.04 * s, .14), .03, mf, 6), puntal(V(o.x, .82 * s, 3.5), o + V(0, -.13 * s, 0), .022, mf, 6)] + linea([o - Z * .15, o - Z * .3, V(.2 * s, .98 * s, 2.72), V(.2 * s, .93 * s, 2.36), V(.12 * s, .93 * s, 2.3)], .013, "inox_pulido")
        c = cajita(V(-.06 * s, 1.075 * s, 1.98), (.34, .3, .13), "pintura_blanca" if s > 0 else "aluminio_negro", (0, 0, 1), (0, s, 0), 3, 1); F += c + [bloque(V(-.06 * s, .99 * s, z), (.3, .12, .05), "acero") for z in (1.88, 2.1)]
        K = sorted(c.con, key=lambda q: q.x * s); F += mazo([K[0], K[0] + Z * .08, V(-.36 * s, 1.0 * s, 2.45), V(-.33 * s, .92 * s, 3.05), V(-.3 * s, .92 * s, 3.5), V(-.36 * s, .86 * s, 3.72), V(-.9 * s, .42 * s, 3.74), V(-1.0 * s, .38 * s, 3.6), V(-1.06 * s, .27 * s, 3.36), V(-1.06 * s, (.17 if s > 0 else .23) * s, 3.24)], .02, 1 if s > 0 else 0, atar=4) + mazo([K[2], K[2] + Z * .07, V(.24 * s, 1.02 * s, 2.3), V(.33 * s, .72 * s, 2.3), V(.36 * s, .5 * s, 2.18), V(.26 * s, .14 * s, 2.2)], .015, 0, atar=2)
    F += rodeo(.46, (116, 2.6), (244, 2.55), 2.47, .015, "cobre", .4, grapas=2) + linea([V(.24, -.1, 1.5), V(.4, -.2, 1.5), V(.42, -.2, 1.9), V(.42, -.18, 2.3), V(.33, -.16, 2.36)], .015, "inox_pulido") + linea([V(-.2, .1, 1.28), V(-.42, .22, 1.28), V(-.46, .24, 2.2), V(-.37, .2, 2.44)], .015, "cobre")
    # ---- letreros y uso
    F += [calco("placa_motor", V(-.06, 1.1405, 2.0), Y, .13), calco("alto_voltaje", V(.06, -1.1405, 2.0), -Y, .12), calco("serie_8", V(-.06, 1.1405, 1.88), Y, .045), poner(calco_cil("lox", .1525, gr(20), 0, .09), Matrix.Translation((1.06, 0, 3.96))), poner(calco_cil("rp1", .1175, gr(200), 0, .07), Matrix.Translation((-1.06, 0, 3.96))), poner(calco_cil("alta_presion", .187, gr(90), 0, .07), Matrix.Translation((0, .8, 2.18))), poner(calco_cil("cuidado_caliente", .187, gr(-90), 0, .09), Matrix.Translation((0, -.8, 2.2))), calco_cil("no_tocar", .413, gr(-38), 2.63, .06), calco_cil("quemadura_1", .413, gr(120), 2.62, .22)] + tarjeta(V(.2425, .52, 1.62), .05, "plastico_rojo", X) + tarjeta(V(-1.2, .1, 2.8), .05, "plastico_rojo", -X)
    M += [calco_p(W, "serie_5", 8, .54, .07), calco_p(W, "quemadura_0", 60, .395, .09), calco_p(W, "hollin_0", -40, .11, .1), calco_p(W, "hollin_1", 30, .25, .09), calco_p(W, "rasponazo_1", -15, .69, .08), calco_p(W, "quemadura_1", 200, 1.5, .2)]
    hollin_en([o for o in M if o.name.startswith(("p", "h", "lb"))], lambda x, y, z: max(0, 1 - z / .5) * .8)
    poner(M, Matrix.Translation((0, 0, -zp))); return cerrar_varias(id, F, M, "campana", [(f"pivote{k}", pol(R4, a, zp), a) for k, a in enumerate(az4)], fuego=((0, 0, -zp), 1.43))

def motor_baqueano():
    """Una camara de ciclo cerrado (clase RD-191): turbobomba parada al costado, precamara arriba y codo grueso de gas caliente a la cabeza. La bomba queda fija y solo pivota la camara."""
    id = "motor_baqueano"; D, L = medidas(id); T = Tobera(1.45, .1192, 1.62, .19, .17, .17, an=36, ae=7, n=22); zp, zd = 2.8, 3.42; F = Grupo(); mf = "pintura_gris"
    M, W = _camara_nervada(T, zp, 40, True); M += cano([V(-.4, 0, 2.77), V(-.4, 0, 2.02), V(-.22, 0, 1.79)], .038, "inox_usado", 11, 1.8, 3, "acero_oscuro"); poner(M, Matrix.Rotation(gr(90), 4, "Z"))
    t = V(.6, 0, 0); o = pol(.6, 52); q1 = pol(.735, 27); c1, c2 = pol(.56, -55), pol(.58, 232)      # ejes de la bomba, la precamara, la subida de oxigeno y las dos entradas
    # ---- turbobomba parada: arrancador y bomba de queroseno abajo, bomba de oxigeno, turbina arriba
    F += [tp(t, Z, [(0, 1.26), (.07, 1.265), (.1, 1.3), (.1, 1.36), (.15, 1.4), (.155, 1.5), (.185, 1.53), (.19, 1.68), (.15, 1.76), (.135, 1.87)], ["acero_oscuro"] * 3 + ["acero"] * 6, 22), tp(t, Z, [(.135, 1.88), (.17, 1.93), (.175, 2.08), (.2, 2.11), (.21, 2.2), (.2, 2.3), (.16, 2.35), (.16, 2.43)], "aluminio", 22), tp(t, Z, [(.16, 2.44), (.2, 2.46), (.222, 2.51), (.222, 2.71), (.19, 2.8), (.15, 2.86), (.15, 2.98)], ["acero_oscuro"] + ["inconel"] * 5, 24)]
    for z, r, R, n, a, b in ((1.88, .135, .19, 10, "inox_usado", "aluminio"), (2.44, .16, .215, 12, "aluminio", "inox_usado"), (2.99, .15, .205, 12, "inox_usado", None)): F += junta(t + Z * z, Z, r, n, a, b, R=R, e=.015, lados=22)
    for z, r in ((1.6, .186), (2.62, .219)): F.append(tp(t + Z * (z - .012), Z, [(r, 0), (r + .012, .002), (r + .012, .022), (r, .024)], "acero", 22))
    v1 = caracol(t + Z * 2.2, Z, .15, .03, .05, "aluminio", pol(1, rum(q1 - t) + math.degrees(math.asin(.185 / (q1 - t).length))), .05, lados=10, n=11); u = V(.12, -.6, 0); v2 = caracol(t + Z * 1.6, Z, .135, .025, .04, "acero", pol(1, rum(u - t) - math.degrees(math.asin(.163 / (u - t).length))), .05, zurda=True, lados=9, n=10); F += v1 + v2
    # ---- precamara arriba, con la salida para abajo: codo a la turbina; el oxigeno sube por afuera y entra por un anillo
    F += [tp(o, Z, [(.108, 2.8), (.108, 2.86), (.15, 2.94), (.15, 3.18), (.187, 3.185), (.187, 3.245), (.15, 3.25), (.15, 3.43), (.12, 3.52), (.05, 3.555), (0, 3.555)], ["inconel"] * 3 + ["inox_usado", "inox_usado", "acero"] + ["acero"] * 2 + ["acero_oscuro"] * 2, 20)] + tuercas(o + Z * 3.245, Z, .17, 12, .0095, raros=(2,)) + tuercas(o + Z * 3.185, -Z, .17, 9, .0095) + junta(o + Z * 2.82, Z, .108, 10, "inox_usado", R=.152, e=.013)
    F += cano([o + Z * 2.81, o + Z * 2.62, t + Z * 2.62 + pol(.19, rum(o - t))], .108, "inconel", 16, 1.1, 4, "acero_oscuro") + colec(.18, 3.345, .032, .046, rum(q1 - o), "aluminio", 22, 5, (-150, 150), (o.x, o.y))
    c = cano([v1.p, q1 + Z * 2.2, q1 + Z * 3.345, o + pol(.2, rum(q1 - o), 3.345)], .062, "aluminio", 13, 1.5, 3, "acero_oscuro", "a", 8); w1 = valv(q1 + Z * 2.86, Z, .062, V(-.05, -1, 0), "aluminio", la=.2, n=8); F += c + w1
    # ---- codo grueso de gas: de la turbina a la cabeza de la camara; collar con las orejas fijas del cardan
    F += cano([t + Z * 3.0, t + Z * zd, Z * zd, Z * 3.12], .15, "inconel", 18, 1.12, 3, "acero_oscuro") + junta(V(.3, 0, zd), X, .15, 12, "inox_usado", R=.2, e=.015, lados=22) + [tp(Z * 3.07, Z, [(.165, 0), (.275, 0), (.275, .05), (.19, .055), (.15, .1)], ["acero"] * 3 + ["inconel"], 24)] + tuercas(Z * 3.123, Z, .245, 12, .012)
    for s in (1, -1): F += [poner(placa("o", [(-.17, 3.09), (-.064, zp), (-.035, zp - .055), (.035, zp - .055), (.064, zp), (.17, 3.09)], .036, "acero", "XZ"), Matrix.Translation((0, s * .308, 0))), poner(placa("o", [(-.135, 3.08), (.135, 3.08), (.115, 3.6), (-.115, 3.6)], .032, mf, "XZ", 0, [[(.05 * math.cos(gr(a)), 3.36 + .07 * math.sin(gr(a))) for a in range(0, 360, 45)]]), Matrix.Translation((0, s * .308, 0)))]
    # ---- marco: viga atravesada sobre el codo, puntales y aro de montaje
    F += [viga("vg", V(0, -.36, 3.65), V(0, .68, 3.65), .15, .11, mf), viga("vg", V(-.68, 0, 3.65), V(0, 0, 3.65), .12, .1, mf), torno("ar", [(.73, 3.825), (.82, 3.825), (.82, L), (.73, L), (.73, 3.825)], mf, 40, suave=25)] + tuercas((0, 0, 3.825), -Z, .8, 20, .0108, raros=(6, 7))
    for a, b, k in ((90, .3, 65), (90, .3, 118), (90, .62, 90), (-90, .3, -70), (-90, .3, -104), (180, .3, 156), (180, .3, 204), (180, .62, 180), (0, .04, 24), (0, .04, -24)): F.append(puntal(pol(b, a, 3.67), pol(.775, k, 3.85), .03, mf, 8))
    F += [puntal(o + pol(.13, 75, 3.44), pol(.775, 60, 3.85), .022, mf, 7), puntal(o + V(-.1, .05, 3.44), V(-.03, .42, 3.62), .018, mf, 6)] + [puntal(t + V(.11, s * .165, 3.0), pol(.775, s * 19, 3.85), .022, mf, 7) for s in (1, -1)]
    # ---- entradas: brida, fuelle, bomba de refuerzo y bajada a la bomba (oxigeno a -55, queroseno a 232)
    for c, r, m, z0, zb, P, bb, n in ((c1, .102, "aluminio", 2.92, 2.02, [t + Z * 2.02 + pol(.165, rum(c1 - t))], "pintura_azul", 12), (c2, .078, "acero", 2.98, 1.35, [V(.1, -.6, 1.35), V(.47, -.36, 1.35), t + V(-.04, -.09, 1.35)], "pintura_roja", 10)):
        F += [tp(c, Z, [(r, 3.62), (r, 3.855), (r * 1.35, 3.86), (r * 1.35, L), (r, L)], [m] + ["inox_usado"] * 3, 18), tp(c + Z * 3.85, Z, [(r * 1.03, 0), (0, 0)], "hollin", 16), tp(c + Z * 3.7, Z, [(r * 1.015, 0), (r * 1.015, .05)], bb, 18)] + fuelle(c + Z * 3.47, Z, r * 1.03, .15, 3, "inox_pulido", .16, 16)
        F += [tp(c, Z, [(r * .92, z0 - .06), (r * .92, z0), (r * 1.3, z0 + .08), (r * 1.55, z0 + .16), (r * 1.55, 3.27), (r * 1.45, 3.34), (r, 3.41), (r, 3.47)], m, 20)] + junta(c + Z * 3.43, Z, r, 10, "inox_usado", R=r * 1.42, e=.012) + junta(c + Z * 3.2, Z, r * 1.52, n + 2, "inox_usado", R=r * 1.52 + .032, e=.011) + junta(c + Z * (z0 - .04), Z, r * .92, 10, "inox_usado", R=r * 1.36, e=.012) + caracol(c + Z * (z0 + .1), Z, r * 1.15, r * .18, r * .3, "inconel", pol(1, rum(c) + (90 if r > .1 else -90)), .08, zurda=r < .1, lados=8, n=8)
        F += cano([c + Z * (z0 - .05), c + Z * zb] + P, r * .92, m, 14, 1.35, 3, "acero_oscuro")
    # ---- queroseno a alta presion: rodea la camara por abajo, sube y entra a la altura del cardan
    c = cano([v2.p, u + Z * 1.6, u + Z * 2.99, V(0, -.4, 2.99), V(0, -.4, 2.88)], .04, "inox_usado", 10, 1.8, 2, "acero_oscuro", "a", 8); w2 = valv(u + Z * 2.2, Z, .04, V(-1, -.25, 0), "aluminio", la=.17, n=7); F += c + w2 + fuelle(V(0, -.4, 2.89), -Z, .044, .13, 4, "inox_pulido", .17, 12)
    q = pol(.8, 36); F += cano([t + V(.05, .05, 1.33), q + Z * 1.33, q + Z * 3.62, o + V(.02, .02, 3.62), o + Z * 3.54], .019, "inox_usado", 8, 2.2, 2); w3 = valvita(q + Z * 1.62, Z, .021, V(-.9, .5, 0), la=.09); F += w3
    # ---- actuadores a 90 y 180 grados
    for a in (90, 180):
        n = pol(1, a); w = pol(1, a + 90); C, S = pistones(n * .62 + Z * 3.5, n * .38 + Z * 2.03, .05, .5, pas=w, lado=n); F += C + orejas(n * .62 + Z * 3.6, w, -Z, .085, .1, .018, .06); M += S + [placa_en([(.28, 1.97), (.32, 1.95), (.42, 2.0), (.42, 2.06), (.28, 2.12)], .016, "acero", a, s * .034) for s in (-1, 1)]
    # ---- botellones de helio, cajas y mazos
    for a, z, R in ((128, 3.2, .135), (207, 3.12, .125)): b = pol(.6, a, z); F += [bola(b, R, "titanio", 15), tp(b - Z * .013, Z, [(R * .94, 0), (R + .01, 0), (R + .01, .026), (R * .94, .026)], "acero", 15), puntal(b + pol(R * .8, a, .03), pol(.775, a + 6, 3.84), .016, mf, 6), puntal(b + Z * R * .8, pol(.42 if a < 180 else .5, 97 if a < 180 else 178, 3.63), .016, mf, 6), cil(b - Z * (R + .02), Z, .022, .03, "acero", 8)]
    b = pol(.6, 128, 3.2 - .15); e = pol(.6, 207, 3.12 - .14); F += linea([b, b - Z * .08, pol(.5, 118, 2.97), pol(.45, 106, 2.93), pol(.42, 80, 2.95), o + pol(.145, 200, 3.0)], .011, "inox_pulido") + linea([e, e - Z * .07, pol(.7, 215, 2.86), pol(.735, 236, 2.82), pol(.72, 262, 2.75), pol(.67, 274, 2.4), w2.p + V(.02, -.02, .03)], .01, "inox_pulido")
    k1 = cajita(pol(.61, 154, 3.4), (.24, .22, .1), "pintura_blanca", (0, 0, 1), pol(1, 154), 3, -1); k2 = cajita(t + V(.03, .245, 1.72), (.2, .17, .07), "aluminio_negro", (0, 0, 1), (.15, 1, 0), 2, 1); F += k1 + k2 + [puntal(pol(.6, a, 3.5), pol(.76, a + 3, 3.84), .013, mf, 6) for a in (146, 162)] + [bloque(t + V(.02, .19, z), (.1, .1, .02), "acero") for z in (1.67, 1.78)]
    K = k1.con; F += mazo([K[0], K[0] - Z * .06, pol(.44, 141, 3.12), pol(.41, 120, 3.04), pol(.41, 95, 3.03), pol(.42, 70, 3.1), V(.3, .25, 3.12), V(.4, .17, 3.0), t + pol(.165, 150, 2.86)], .015, 1, atar=5) + mazo([K[2], K[2] - Z * .07, pol(.47, 165, 3.12), pol(.43, 185, 3.04), pol(.42, 215, 3.02), pol(.41, 245, 3.03), pol(.46, 268, 3.065), pol(.45, 285, 3.1), V(.2, -.35, 3.15), V(.31, -.25, 3.1), V(.41, -.17, 2.98), t + pol(.165, 215, 2.86)], .013, 1, atar=5) + mazo([k2.con[1], k2.con[1] + Z * .06, V(.53, .3, 1.98), V(.5, .28, 2.2), V(.5, .24, 2.38), t + pol(.19, 125, 2.47)], .011, 1, atar=2)
    # ---- lineas finas: sangrados, purgas y toma de presion; en la camara, encendido y sensores
    F += linea([t + V(.1, -.12, 1.7), t + V(.12, -.2, 1.7), t + V(.13, -.21, 2.3), t + V(.11, -.19, 2.56)], .01, "cobre") + linea([t + V(-.12, .1, 2.02), V(.36, .22, 2.02), V(.25, .37, 2.4), V(.19, .45, 2.7), V(.19, .45, 3.02), o + pol(.14, 188, 3.08)], .012, "inox_pulido")
    rp = lambda z: W.r(z) - .01; M += rodeo(.29, (205, 2.1), (330, 2.2), 2.2, .008, "inox_pulido", .2, grapas=2) + rodeo(lambda z: W.r(z) + .035, (20, 1.5), (140, 1.42), 1.45, .008, "cobre", rp, grapas=2) + sonda(pol(W.r(1.82), 15, 1.84), pol(1, 15), .009) + sonda(pol(W.r(1.82), 200, 1.84), pol(1, 200), .009) + sonda(pol(.23, 140, 2.2), pol(1, 140, .3), .009)
    # ---- letreros y uso
    F += [calco("placa_motor", pol(.6622, 154, 3.42), pol(1, 154), .1), calco("serie_2", pol(.6622, 154, 3.32), pol(1, 154), .03), calco("alto_voltaje", t + V(.03, .245, 1.72) + V(.15, 1, 0).normalized() * .0362, V(.15, 1, 0), .08), poner(calco_cil("lox", .1045, gr(-60), 3.765, .05), Matrix.Translation(c1)), poner(calco_cil("rp1", .0805, gr(228), 3.765, .045), Matrix.Translation(c2)), poner(calco_cil("alta_presion", .1525, gr(62), 3.05, .055), Matrix.Translation(o)), poner(calco_cil("cuidado_caliente", .2245, gr(-30), 2.55, .07), Matrix.Translation(t)), poner(calco_cil("quemadura_1", .225, gr(20), 2.6, .15), Matrix.Translation(t)), poner(calco_cil("inspeccion", .1925, gr(-60), 1.56, .05), Matrix.Translation(t))] + tarjeta(w1.p + V(0, -.01, -.02), .035, "plastico_rojo", -Y) + tarjeta(c2 + V(-.06, -.09, 3.18), .035, "plastico_rojo", c2) + tarjeta(k1.con[1], .03, "plastico_amarillo", pol(1, 154))
    M += [calco_p(W, "serie_6", 200, .552, .06), calco_p(W, "quemadura_0", 130, .322, .08), calco_p(W, "hollin_0", 230, .088, .08), calco_p(W, "hollin_1", 70, .207, .078), calco_p(W, "rasponazo_1", 165, .667, .075), calco_p(W, "quemadura_1", 100, 1.52, .16), calco_p(W, "oxido_1", 300, .782, .075), calco_p(W, "no_tocar", 150, .897, .045)]
    hollin_en([q for q in M if q.name.startswith(("p", "h", "lb"))], lambda x, y, z: max(0, 1 - z / .5) * .8)
    return cerrar(id, F, M, zp)

def motor_zonda():
    """Hidrogeno, etapa de sosten (clase Vulcain 2): dos turbobombas separadas, escape de turbina al medio de la tobera, tubos en espiral y faldon liso."""
    id = "motor_zonda"; D, L = medidas(id); T = Tobera(2.15, .1412, 2.42, .225, .2, .16, an=36, ae=7, n=22); zp = 3.2; F, M = Grupo(), Grupo(); zt, z1, z2 = 1.06, 1.13, 2.1
    # ---- tobera: faldon liso con refuerzos, colector de escape y tramo de tubos en espiral (giran mas cuanto mas ancho)
    zz = np.linspace(z1, z2, 60); be = np.radians(np.interp(zz, [z1, z2], [46, 18])); th = np.degrees(np.concatenate([[0], np.cumsum((np.tan(be) / np.array([T.r(z) for z in zz]))[1:] * np.hypot(np.diff(zz), np.diff([T.r(z) for z in zz])))])); giro = lambda z: float(np.interp(z, zz, th))
    W = Pared(T, z1, z2, .004, 80, .34, giro, tol=.0024); P = pared(T, .03, zt, .004, .003); fal = lambda z: float(np.interp(z, [q[1] for q in P], [q[0] for q in P])); W2 = Grupo(); W2.r = fal
    M += interior(T, [(zt - .02, "inox_usado"), (z1, "hollin"), (2.078, "tobera_canales"), (2.403, "tobera_negra"), (9, "hollin")], 46, .5, .005, lambda z: giro(z) / 360 * 7 * .5) + inyector(T) + W.malla("inox_usado")
    M += [torno("fa", P, "inconel", 48), torno("lb", [(T.re, 0), (T.re + .026, .002), (T.re + .026, .04), (fal(.05) - .003, .05)], "inox_usado", 44, suave=25)]
    for z in (.24, .46, .67, .86): M.append(torno("h", [(fal(z - .016) - .003, z - .016), (fal(z) + .022, z - .013), (fal(z) + .022, z + .013), (fal(z + .016) - .003, z + .016)], "inox_usado", 36, suave=25))
    for z in (1.42, 1.66, 1.88): M += W.banda(z, .012, .022, "inox_usado", 36)
    Rt = fal(zt) + .07; M += colec(Rt, zt, .066, .102, 0, "inconel", 40, 6, (-120, 140), dos=True) + [torno("fb", [(Rt - .03, zt + .065), (W.r(z1 + .05) + .004, z1 + .05)], "inconel", 48)]
    # ---- camara: brida con la tobera, colector de hidrogeno, camisa de niquel con silla en la garganta, brida del inyector y domo
    M += acodada(.355, 2.09, 2.17, .05, 18, .0105, "inox_usado", "inconel", 28, caras=(1, 0)) + colec(.375, 2.235, .042, .058, 78, "inox_usado", 34, 5, (-110, 150))
    M.append(torno("k", [(.35, 2.17), (.33, 2.24), (.27, 2.33), (.225, 2.39), (.215, 2.44), (.235, 2.5), (.27, 2.57), (.275, 2.75), (.3, 2.78)], ["inox_usado", "inconel", "inconel", "acero_oscuro", "acero_oscuro", "inconel", "inox_usado", "inox_usado"], 25)); M += [torno("h", [(r - .02, z - .02), (r + .012, z - .018), (r + .012, z + .018), (r - .02, z + .02)], "acero", 26, suave=25) for r, z in ((.283, 2.33), (.28, 2.62))]
    M += acodada(.275, 2.78, 2.87, .078, 17, .0105, "inox_usado", "aluminio", 28, raros=(9,)) + [torno("d", [(.31, 2.87), (.3, 2.91), (.235, 2.975), (.15, 3.005), (.14, 3.03), (.165, 3.035), (.165, 3.06), (0, 3.06)], ["aluminio"] * 4 + ["acero"] * 3, 26)] + anillo_de(placa("n", [(.14, 3.04), (.18, 3.01), (.295, 2.93), (.3, 2.88), (.14, 2.97)], .013, "aluminio"), 9, 20)
    f, m = cruceta((0, 0, zp), .22, .15, zp - 3.06); M += m; F += f
    F += [torno("ar", [(.17, 3.35), (.2, 3.35), (.42, 3.535), (.49, 3.545), (.49, L), (.4, L), (.4, 3.57), (.15, 3.385)], "pintura_blanca", 28, suave=30)] + anillo_de(placa("n", [(.19, 3.365), (.23, 3.345), (.455, 3.52), (.455, 3.56), (.40, 3.54)], .014, "pintura_blanca"), 10) + tuercas((0, 0, 3.546), -Z, .468, 16, .011, raros=(2, 3))
    # ---- turbobomba de hidrogeno (+X), con la bomba forrada en espuma, y turbobomba de oxigeno (-X)
    hx, ox = .64, -.62; H = lambda z, r=0, a=0: V(hx, 0, 0) + pol(r, a, z); O_ = lambda z, r=0, a=0: V(ox, 0, 0) + pol(r, a, z)
    M.append(tp(H(2.15), Z, [(.1, 0), (.15, .012), (.186, .045), (.192, .08), (.192, .2), (.17, .245), (.118, .265), (.112, .345), (.15, .36), (.178, .39), (.18, .57), (.155, .61), (.132, .66), (.118, .74), (.112, .82)], ["inconel"] * 6 + ["inox_usado"] * 2 + ["espuma_blanca"] * 6, 19))
    M.append(tp(O_(2.24), Z, [(.09, 0), (.135, .01), (.162, .04), (.165, .15), (.14, .185), (.1, .205), (.1, .27), (.14, .28), (.158, .31), (.158, .4), (.132, .44), (.105, .48), (.095, .58)], ["inconel"] * 5 + ["inox_usado"] * 2 + ["aluminio"] * 5, 18))
    vh = caracol(H(2.63), Z, .135, .038, .064, "espuma_blanca", Y, .05, zurda=True, lados=10, n=13); vo = caracol(O_(2.585), Z, .12, .034, .054, "aluminio", Y, .05, lados=9, n=13); M += vh + vo
    M += [poner(colec(.182, 2.27, .03, .042, 215, "inconel", 20, 4, (-100, 100), (hx, 0))[0], Matrix()), colec(.156, 2.335, .028, .04, -35, "inconel", 20, 4, (-100, 100), (ox, 0))[0]]
    for B, l in ((H, ((2.42, .114, .15, 0, "inox_usado", None), (2.505, .14, .185, 12, "inox_usado", None), (2.955, .108, .148, 8, "aluminio", "inox_usado"))), (O_, ((2.45, .1, .14, 0, "inox_usado", None), (2.68, .125, .166, 12, "aluminio", "inox_usado"), (2.815, .093, .13, 8, "aluminio", None)))):
        for z, r, R, n, a, b in l: M += junta(B(z), Z, r, n, a, b, R=R, e=.011, lados=20)
    # ---- escape de cada turbina: codo, fuelle y caño grueso que entra en el colector a media tobera
    for s, zb, x in ((1, 2.155, hx), (-1, 2.245, -ox)):
        q = [V(s * x, 0, zb), V(s * x, 0, zb - .17), V(s * .95, 0, 1.58), V(s * (Rt + .034), 0, zt)]; c = cano(q, .086, "inconel", 16, 1.6, 3, "acero_oscuro", "a", 10); M += c; p, d = en(c.Q, .79); M += fuelle(p - d * .06, d, .09, .12, 3, "inox_pulido", .15, 14)
    # ---- generador de gas adelante, con sus dos lineas calientes a las turbinas
    g = V(0, -.47, 2.68); M += [tp(g, Z, [(0, -.135), (.045, -.12), (.056, -.085), (.054, -.01), (.079, .045), (.08, .2), (.108, .205), (.108, .235), (.078, .24), (.06, .285), (.03, .3), (0, .3)], ["inconel"] * 5 + ["inox_usado"] * 3 + ["aluminio"] * 3, 16)] + tuercas(g + Z * .235, Z, .094, 8, .008)
    for s, a in ((1, H(2.27, .2, 215)), (-1, O_(2.335, .17, -35))): M += cano([g + V(0, 0, -.08), V(s * .28, -.5, 2.47 if s > 0 else 2.51), V(s * .47, -.33, a.z + .06), a], .047, "inconel", 12, 1.5, 3, "acero_oscuro")
    M += [bloque(V(0, -.375, z), (.05, .14, .03), "acero") for z in (2.72, 2.84)]
    # ---- hidrogeno forrado al colector de la camara; oxigeno al domo; valvulas principales
    p = vh.p; q = [p, V(p.x, .27, p.z), V(.28, .43, 2.58), V(.1, .46, 2.46), V(.085, .415, 2.34)]; c = cano(q, .064, "espuma_blanca", 13, 1.6, 3); M += junta(c.p, c.d, .05, 8, "inox_usado", R=.084, e=.011) + cano([c.p, V(.08, .385, 2.24)], .05, "inox_usado", 12); vv = valv(V(p.x, .165, p.z), Y, .058, V(.25, 0, 1), "aluminio", la=.23, n=8); M += c + vv + cinta(c.Q, .55, .66, .064, "cinta_plata", 12)
    p = vo.p; q = [p, V(p.x, .3, p.z + .01), V(-.3, .38, 2.8), V(-.2, .22, 2.925), V(-.12, .12, 2.94)]; c = cano(q, .05, "inox_usado", 12, 1.7, 3, "acero_oscuro"); vw = valv(V(p.x, .155, p.z), Y, .05, V(-.2, 0, 1), "aluminio", la=.19, n=8); M += c + vw
    # ---- entradas de baja presion por el plano del cardan
    a = paso(F, M, (hx, 0), zp, L, .105, .15, "espuma_blanca", baja=zp - 2.965, sube=.07, lados=15); b = paso(F, M, (ox, 0), zp, L, .09, .14, "manta", baja=zp - 2.825, sube=.07)
    M += [tp(H(2.98), Z, [(.108, 0), (.125, .01), (.125, .13), (.108, .14)], "espuma_blanca", 18)]
    M += [puntal(V(s * .33, y * .06, 2.825), V(s * (.5 if s > 0 else .49), y * .05, z), .014, "acero", 6) for s, z in ((1, 2.77), (-1, 2.69)) for y in (1, -1)] + [puntal(V(s * .39, y * .05, 2.14), V(s * .49, y * .05, z), .014, "acero", 6) for s, z in ((1, 2.22), (-1, 2.3)) for y in (1, -1)]
    # ---- lineas del generador, purgas y sangrados
    M += linea([H(2.6, .2, 250), H(2.62, .3, 245), V(.36, -.42, 2.75), V(.2, -.47, 2.98), g + V(.02, 0, .34), g + V(.02, 0, .29)], .015, "inox_pulido") + linea([O_(2.6, .16, -70), O_(2.62, .26, -60), V(-.34, -.42, 2.75), V(-.2, -.47, 2.96), g + V(-.03, 0, .32), g + V(-.03, 0, .27)], .014, "inox_usado")
    g1 = valvita(V(.28, -.445, 2.865), V(-.16, -.05, .23), .015, V(0, -1, .2)); g2 = valvita(V(-.27, -.445, 2.855), V(.14, -.05, .21), .015, V(0, -1, .2)); M += g1 + g2
    M += rodeo(.4, (20, 2.7), (160, 2.7), 2.7, .009, "inox_pulido", .27, grapas=3) + rodeo(.355, (200, 2.6), (330, 2.6), 2.53, .008, "cobre", .26)
    M += linea([V(-.12, .54, 2.76), V(-.2, .56, 2.6), V(-.3, .5, 2.4), pol(.42, 130, 2.3), pol(.36, 130, 2.26)], .009, "inox_pulido") + linea([H(2.46, .11, 90), H(2.46, .2, 90), H(2.3, .26, 80), H(1.95, .24, 60), V(hx + .1, .06, 1.9)], .01, "cobre") + linea([O_(2.47, .1, 90), O_(2.47, .19, 95), O_(2.2, .22, 95), O_(2.05, .16, 100), O_(2.03, .08, 100)], .01, "cobre")
    # ---- botella de helio, cajas y mazos
    b = V(-.04, .55, 2.83); M += [bola(b, .1, "titanio", 14), tp(b - Z * .012, Z, [(.1, 0), (.107, .012), (.1, .024)], "acero", 14), bloque(b + V(0, -.12, -.03), (.05, .12, .03), "acero"), bloque(V(-.04, .38, 2.8), (.05, .16, .03), "acero")]
    c1 = cajita(pol(.46, 232, 2.86), (.13, .2, .08), "pintura_blanca", pol(1, 142), pol(1, 232), 3, 1); c2 = cajita(pol(.45, 308, 2.86), (.11, .16, .07), "aluminio_negro", pol(1, 218), pol(1, 308), 2, -1); M += c1 + c2 + [bloque(pol(.38, a, 2.84), (.1, .06, .03), "acero", pol(1, a)) for a in (232, 308)]
    M += mazo([c1.con[2], c1.con[2] + c1.d * .05, pol(.56, 208, 2.98), O_(2.93, .19, 205), O_(2.9, .2, 130), O_(2.88, .21, 85), vw.p + V(-.05, .03, .04), vw.p], .011, 1) + mazo([c1.con[0], c1.con[0] + c1.d * .06, pol(.6, 214, 2.72), O_(2.5, .2, 240), O_(2.46, .14, 235)], .009, 1)
    M += mazo([c2.con[1], c2.con[1] + c2.d * .05, pol(.5, 330, 3.0), V(.43, -.08, 3.0), V(.43, .1, 3.0), vv.p + V(-.02, -.05, .03), vv.p], .011, 1) + mazo([c2.con[0], c2.con[0] + c2.d * .06, V(.42, -.36, 2.62), H(2.47, .22, 235), H(2.46, .15, 240)], .009, 1)
    # ---- actuadores de atras, con sus brazos
    for k in (45, 135):
        a, b = pol(.86, k, L - .09), pol(.56, k, 2.14); C, S = pistones(a, b, .048, .5, pas=pol(1, k + 90), lado=pol(1, k)); F += C + orejas(pol(.86, k, L - .02), pol(1, k + 90), -Z, .085, .07, .016, .06) + [viga("vg", pol(.46, k, L - .028), pol(.9, k, L - .016), .1, .026, "pintura_blanca"), puntal(pol(.36, k, 3.5), pol(.8, k, L - .03), .017, "pintura_blanca", 6)]
        M += S + [placa_en([(.38, 2.07), (.40, 2.07), (.58, 2.11), (.58, 2.17), (.40, 2.21), (.38, 2.21)], .014, "acero", k, s * .034) for s in (-1, 1)]
    # ---- marcas
    M += [calco_p(W2, "serie_2", 262, .765, .09), calco_p(W2, "quemadura_1", 24, .95, .12), calco_p(W2, "oxido_chorreado_1", 200, .56, .16), calco_p(W2, "hollin_0", 120, .13, .17), calco_p(W2, "hollin_1", 318, .12, .16), calco_p(W2, "rasponazo_2", 300, .35, .14), calco_p(W2, "cinta_plata_0", 240, .56, .07), calco_p(W2, "inspeccion", 75, .56, .08)]
    M += [poner(calco_cil("lh2", .181, gr(-60), 2.7, .07), Matrix.Translation((hx, 0, 0))), poner(calco_cil("lox", .159, gr(-120), 2.6, .05), Matrix.Translation((ox, 0, 0))), calco("placa_motor", pol(.5012, 232, 2.88), pol(1, 232), .06), calco("alto_voltaje", pol(.4862, 308, 2.88), pol(1, 308), .05)] + tarjeta(V(.03, -.58, 2.86), .03, "plastico_rojo", -Y) + tarjeta(vv.p + V(.0, .06, -.06), .03, "plastico_rojo", Y)
    hollin_en([o for o in M if o.name.startswith(("fa", "h"))], lambda x, y, z: max(0, 1 - z / .35) * .7 + max(0, 1 - abs(z - 1.0) / .12) * .6 if z < 1.1 else 0)
    return cerrar(id, F, M, zp)

def oblongo(a, ra, b, rb, e=0.0, n=6):
    """Contorno que abraza dos circulos (cajas de engranajes): a y b centros en (x, z), e = cuanto sobresale."""
    dx, dz = b[0] - a[0], b[1] - a[1]; f = math.atan2(dz, dx); t = math.acos((ra - rb) / math.hypot(dx, dz)); return [(b[0] + (rb + e) * math.cos(f - t + 2 * t * i / n), b[1] + (rb + e) * math.sin(f - t + 2 * t * i / n)) for i in range(n + 1)] + [(a[0] + (ra + e) * math.cos(f + t + (TAU - 2 * t) * i / (n + 1)), a[1] + (ra + e) * math.sin(f + t + (TAU - 2 * t) * i / (n + 1))) for i in range(n + 2)]
def venteo(Q, r, m="inox_pulido", lados=7):
    """Caño de venteo: linea que termina abierta, con el borde reforzado y el fondo oscuro."""
    c = cano(Q, r, m, lados, 2.0, 2); return c + [tp(c.p - c.d * r * .8, c.d, [(r, 0), (r * 1.3, r * .25), (r * 1.3, r * .85), (r * .8, r * .9)], "inox_usado", lados + 1), tp(c.p - c.d * r * .3, c.d, [(r * 1.02, 0), (0, 0)], "hollin", lados)]
def motor_brisa():
    """Expansor chico de hidrogeno (clase RL10A-4): campana de tubos plateada, camara chica, turbobomba con engranajes al costado y valvulas de enfriado con sus venteos."""
    id = "motor_brisa"; D, L = medidas(id); T = Tobera(1.16, .063, 1.3, .13, .12, .15, an=38, ae=7, n=16); zp, zi, zm = 1.9, T.zi, .95; F, M = Grupo(), Grupo()
    # ---- campana: abajo tubos cortos y largos intercalados; arriba del colector solo los largos, hasta el inyector
    W1 = Pared(T, .035, zm, .0065, 88, .5, tol=.005); W2 = Pared(T, zm - .01, zi, .0055, 48, .5, tol=.004); W = Grupo(); W.r = lambda z: W1.r(z) if z < zm else W2.r(z)
    M += interior(T, [(1.036, "tobera_canales"), (1.292, "tobera_negra"), (9, "hollin")], 46, .5, .0035) + inyector(T) + W1.malla("inox_pulido") + W2.malla("inox_pulido") + colec(T.re + .017, .022, .0195, m="inox_usado", lados=46, sec=5, arco=(-170, 130))
    for z, w, h, m in ((.11, .008, .02, "inox_usado"), (.25, .008, .02, "inox_pulido"), (.4, .008, .02, "inox_pulido"), (.55, .008, .02, "inox_pulido"), (.7, .008, .02, "inox_pulido"), (.84, .008, .02, "inox_usado")): M += W1.banda(z, w, h, m, 38)
    for z, w, h in ((1.08, .007, .02), (1.19, .007, .02), (1.3, .02, .05), (1.44, .009, .022)): M += W2.banda(z, w, h, "inox_usado", 26)
    M += colec(W.r(zm) + .016, zm, .021, .034, -62, "inox_usado", 38, 5, (-110, 160)) + colec(W.r(1.53) + .02, 1.532, .018, .028, 104, "inox_usado", 28, 5, (-120, 135))
    # ---- cabeza: brida del inyector, domo de oxigeno, cardan y pedestal
    M += acodada(.136, zi, 1.625, .056, 16, .0075, "inox_usado", "acero", 28, raros=(3, 9)) + [torno("d", [(.152, 1.625), (.148, 1.645), (.115, 1.69), (.062, 1.715), (.056, 1.745), (.088, 1.75), (.088, 1.772), (0, 1.772)], ["inox_usado"] * 4 + ["acero"] * 3, 24)] + anillo_de(placa("n", [(.056, 1.748), (.08, 1.74), (.145, 1.67), (.148, 1.645), (.06, 1.7)], .009, "inox_usado"), 8, 11)
    f, m = cruceta((0, 0, zp), .155, .1, zp - 1.772, n=6); M += m; F += f + marco_empuje(zp + .1, .1, L, .3, .0125, "pintura_blanca", 6, .065, .045, 0, 18, .0065)
    # ---- caja de engranajes parada (dos ejes), con su nervio y tapas
    A, B = (.3, 1.42), (.462, 1.62); ej = lambda q, y: V(q[0], y, q[1])
    M += [placa("g", oblongo(A, .102, B, .08), .078, "aluminio", "XZ", .005), placa("g", oblongo(A, .102, B, .08, .013), .02, "aluminio_cepillado", "XZ")]; per = oblongo(A, .102, B, .08, .005, 5)
    for s in (1, -1): M += tuercas_en([(x, s * .01, z) for i, (x, z) in enumerate(per)], Y * s, .006)
    for s, (dx, dz) in ((1, (.075, .11)), (-1, (.075, .11))): M.append(tp(V(A[0] + dx, s * .037, A[1] + dz), Y * s, [(.036, 0), (.036, .012), (.03, .016), (0, .016)], "aluminio_cepillado", 14))
    # turbina (+Y del eje de abajo), con colector de entrada; bomba de hidrogeno de dos etapas (-Y)
    M += [tp(ej(A, .037), Y, [(.07, 0), (.07, .014), (.092, .022), (.096, .04), (.096, .1), (.082, .12), (.056, .135), (.05, .165)], ["aluminio"] * 2 + ["inox_usado"] * 5, 20), poner(colec(.09, 0, .02, .03, 0, "inox_usado", 20, 5, (-125, 125))[0], eje_m(ej(A, .1), Y, 205))] + junta(ej(A, .21), Y, .035, 9, "inox_usado", R=.078, e=.009)
    M += [tp(ej(A, -.037), -Y, [(.075, 0), (.075, .012), (.1, .018), (.104, .03), (.104, .075), (.088, .09), (.084, .1), (.104, .11), (.108, .122), (.108, .165), (.09, .185), (.068, .2), (.062, .235)], ["aluminio"] * 5 + ["inox_usado"] * 2 + ["aluminio"] * 5, 20)] + junta(ej(A, -.129), -Y, .086, 14, "aluminio_cepillado", "inox_usado", R=.118, e=.007) + junta(ej(A, -.28), -Y, .062, 10, "inox_usado", R=.092, e=.009)
    # bomba de oxigeno (+Y del eje de arriba) y toma de velocidad (-Y)
    M += [tp(ej(B, .037), Y, [(.055, 0), (.055, .016), (.074, .024), (.078, .04), (.078, .075), (.064, .095), (.05, .108), (.046, .13)], "aluminio", 18)] + junta(ej(B, .174), Y, .046, 8, "inox_usado", R=.072, e=.008) + [tp(ej(B, -.037), -Y, [(.06, 0), (.06, .014), (.036, .02), (.036, .09), (.024, .1), (0, .1)], ["aluminio_cepillado"] * 2 + ["acero"] * 3, 14)] + ficha(ej(B, -.137), -Y, .013) + tuercas(ej(B, -.051), -Y, .048, 6, .0055)
    vh = caracol(ej(A, -.09), -Y, .07, .02, .032, "aluminio", V(-1, 0, -.75), .03, zurda=True, lados=9, n=11); vo = caracol(ej(B, .095), Y, .055, .016, .026, "aluminio", -X, .03, zurda=True, lados=9, n=11); M += vh + vo
    # ---- hidrogeno: de la bomba al colector de la campana, del colector de arriba a la turbina y de la turbina al inyector
    p = vh.p; g1 = [p, p + vh.d * .06, pol(.36, -70, 1.16), pol(.31, -62, zm + .005)]; c = cano(g1, .03, "inox_usado", 11, 1.7, 3, "acero_oscuro", "a", 7); M += c
    g2 = [pol(.185, 104, 1.532), pol(.27, 104, 1.532), pol(.3, 92, 1.3), V(.2, .2, 1.27), V(.262, .137, 1.34)]; M += cano(g2, .026, "inox_pulido", 10, 1.8, 3, "acero_oscuro") + fuelle(pol(.297, 95.5, 1.37) , pol(.3, 92, 1.3) - pol(.27, 104, 1.532), .027, .055, 3, "inox_pulido", .2, 10)
    g3 = [ej(A, .215), V(A[0], .3, A[1]), V(.235, .315, 1.6), pol(.27, 78, 1.6), pol(.18, 78, 1.6)]; M += cano(g3, .034, "inox_pulido", 12, 1.5, 3, "acero_oscuro"); t = g3[2].lerp(g3[3], .5); vm = valv(t, g3[3] - g3[2], .034, V(.35, 1, .35), "aluminio", la=.13, n=6); M += vm
    # ---- oxigeno: de la bomba al domo por la valvula de mezcla
    p = vo.p; g4 = [p, V(.24, p.y, p.z), V(.15, .06, 1.69), V(.08, .02, 1.685)]; c = cano(g4, .025, "inox_usado", 10, 1.6, 3, "acero_oscuro", "a", 6); vx = valv(V(.3, p.y, p.z), X, .025, V(0, .25, 1), "aluminio", la=.1, n=6); M += c + vx
    # ---- entradas por el plano del cardan, con las valvulas de corte de cada bomba
    a = paso(F, M, (.32, -.4), zp, L, .058, .09, "espuma_blanca", baja=.05, lados=15); b = paso(F, M, (.44, .31), zp, L, .044, .08, "aluminio", baja=.05, n=7, lados=13)
    M += cano([ej(A, -.285), V(A[0], -.395, A[1]), V(.32, -.4, 1.56), a], .058, "espuma_blanca", 14, 1.4, 4) + cano([ej(B, .18), V(B[0], .305, B[1]), V(.44, .31, 1.72), b], .044, "aluminio", 13, 1.35, 3, "acero_oscuro"); vl = valv(V(.32, -.4, 1.715), Z, .056, V(-1, -.12, 0), "aluminio", la=.19, n=9); vk = valv(V(.442, .31, 1.76), Z, .043, V(-1, .35, 0), "aluminio", la=.15, n=7, bri=False); M += vl + vk
    # ---- valvulas de enfriado con sus venteos hacia abajo, y desvio que regula el empuje
    e1 = valv(V(A[0] - .02, -.21, 1.545), V(-1, -.5, 0), .017, V(.2, .1, 1), "acero", la=.075, bri=False, lados=9); M += e1 + cano([V(A[0], -.2, 1.5), V(A[0], -.2, 1.545), V(A[0] - .04, -.22, 1.545)], .016, "inox_pulido", 8, 1.5, 2) + venteo([V(A[0] - .04, -.22, 1.545), V(.14, -.3, 1.545), pol(.4, -88, 1.46), pol(.47, -88, 1.1), pol(.54, -88, .99)], .016)
    q = g1[2].lerp(g1[1], .35); u = (g1[1] - g1[2]).normalized(); e2 = valv(q + V(-.075, -.05, 0), V(-1, -.75, 0), .015, V(.4, -.4, 1), "acero", la=.07, bri=False, lados=9); M += e2 + venteo([q, q + V(-.1, -.075, 0), pol(.44, -108, 1.2), pol(.5, -112, 1.02)], .014)
    e3 = valv(V(.475, .215, 1.5), Z, .014, V(-.4, 1, 0), "acero", la=.07, bri=False, lados=9); M += e3 + venteo([V(.468, .215, 1.6), V(.475, .215, 1.56), V(.475, .215, 1.3), pol(.51, 25, 1.12), pol(.565, 25, 1.0)], .013)
    M += [tp(V(.19, .235, 1.42), Z, [(0, 0), (.028, 0), (.028, .015), (.022, .02), (.022, .08), (.03, .085), (.03, .1), (.018, .11), (.018, .15), (0, .15)], ["acero"] * 2 + ["aluminio"] * 3 + ["acero"] * 2 + ["laton"] * 2, 12)] + linea([V(.19, .235, 1.42), V(.19, .235, 1.36), V(.2, .2, 1.3)], .011, "inox_pulido", rac=False) + linea([V(.205, .24, 1.49), V(.26, .27, 1.49), V(.285, .3, 1.46)], .011, "inox_pulido", rac=False)
    # ---- soportes de la turbobomba a la camara
    M += [puntal(pol(.18, a, 1.6), V(x, y, z), .0095, "acero", 6) for a, x, y, z in ((14, .4, .03, 1.655), (-14, .4, -.03, 1.655), (26, .27, .03, 1.52), (-26, .27, -.03, 1.52))] + [puntal(pol(.09, a, 1.3), V(.22, y, 1.36), .0095, "acero", 6) for a, y in ((18, .03), (-18, -.03))]
    # ---- encendido, electrovalvulas y mazos del lado de atras
    k1 = cajita(pol(.26, 180, 1.545), (.12, .15, .065), "aluminio_negro", (0, 0, 1), pol(1, 180), 2, 1); M += k1 + [bloque(pol(.195, 180, z), (.09, .05, .012), "acero", X) for z in (1.51, 1.59)] + linea([k1.con[0], k1.con[0] + Z * .035, pol(.18, 200, 1.7), pol(.1, 210, 1.69)], .0075, "acero", 6) + [tp(pol(.115, 210, 1.675), pol(1, 210, .5), [(.018, 0), (.018, .02), (.011, .024), (.011, .045), (0, .045)], ["acero", "acero", "laton", "laton"], 8)]
    pz = pol(.24, 252, 1.44); n = pol(1, 252); w = pol(1, 342); M += [bloque(pz, (.15, .1, .012), "aluminio_cepillado", w, n), bloque(pol(.19, 252, 1.44), (.1, .03, .03), "acero", n)]; sol = []
    for i in range(4):
        q = pz + w * (-.0525 + .035 * i) + n * .006; sol.append(q + n * .01); M += [tp(q - Z * .012, n, [(.0125, 0), (.0125, .018), (.0155, .02), (.0155, .062), (.009, .068), (0, .068)], ["laton", "laton", "aluminio_negro", "aluminio_negro", "goma"], 8)]
    M += linea([sol[0] - Z * .02, sol[0] - Z * .06 , pol(.32, 236, 1.33), pol(.3, 215, 1.3), pol(.2, 190, 1.38), pol(.15, 170, 1.42)], .0055, "cobre") + linea([sol[1] + Z * .012, sol[1] + Z * .07, pol(.31, 262, 1.62), V(.05, -.36, 1.7), vl.p + V(.03, 0, -.02)], .0055, "inox_pulido") + linea([sol[2] + Z * .012, sol[2] + Z * .05, pol(.31, 280, 1.6), e1.p + V(-.03, -.03, .01), e1.p + V(0, 0, -.02)], .0055, "cobre") + linea([sol[3] - Z * .02, sol[3] - Z * .05, pol(.34, 276, 1.33), e2.p + V(.02, .03, .01), e2.p + V(0, .005, -.015)], .0055, "inox_pulido")
    M += rodeo(.225, (150, 1.6), (62, 1.6), 1.66, .0055, "cobre", .185, largo=False) + rodeo(.18, (200, 1.38), (330, 1.36), 1.34, .0055, "inox_pulido", .1175, grapas=2) + rodeo(lambda z: W.r(z) + .018, (120, 1.06), (215, 1.02), 1.03, .0055, "cobre", lambda z: W.r(z) - .004, grapas=3)
    c = k1.con[1]; M += mazo([c, c + Z * .05, pol(.27, 150, 1.68), pol(.26, 112, 1.7), vm.p + V(-.05, .0, .05), vm.p + V(-.01, .01, .03), vm.p], .008, 1, atar=3) + mazo([ej(B, -.16), ej(B, -.21), V(.4, -.22, 1.72), V(.26, -.26, 1.76), V(.12, -.27, 1.74), pol(.28, 252, 1.62), pol(.27, 250, 1.5)], .008, 0, atar=4) + mazo([pz + n * .07 + w * .02, pz + n * .1 + Z * .03, pol(.36, 230, 1.55), pol(.33, 205, 1.62), k1.con[0] + Z * .04 + pol(.02, 180), k1.con[0]], .007, 1, atar=2)
    # ---- actuadores
    for k in (135, 225):
        a, b = pol(.5, k, L - .06), pol(.215, k, 1.4); C, S = pistones(a, b, .029, .52, pas=pol(1, k + 90), lado=pol(1, k)); F += C + orejas(pol(.5, k, L - .012), pol(1, k + 90), -Z, .05, .045, .01, .036) + [viga("vg", pol(.3, k, L - .025), pol(.515, k, L - .01), .06, .018, "pintura_blanca"), puntal(pol(.09, k, zp + .115), pol(.47, k, L - .02), .01, "pintura_blanca", 6)]
        M += S + [placa_en([(.13, 1.36), (.222, 1.38), (.228, 1.415), (.13, 1.47)], .009, "acero", k, s * .02) for s in (-1, 1)]
    # ---- letreros y uso
    M += [calco_p(W, "serie_2", 205, .47, .04), calco_p(W, "fragil", 182, .63, .06), calco_p(W, "rasponazo_1", 30, .32, .08), calco_p(W, "rasponazo_0", 330, .47, .08), calco_p(W, "humedad_1", 95, .32, .1), calco_p(W, "inspeccion", 118, .77, .045), calco("alto_voltaje", pol(.2945, 180, 1.555), -X, .05), calco("placa_motor", V(.318, .0395, 1.47), Y, .06), calco("inspeccion", V(.32, -.0395, 1.5), -Y, .035), poner(calco_cil("lh2", .0605, gr(-50), 1.62, .035), Matrix.Translation((.32, -.4, 0)))] + tarjeta(vl.p + V(.03, -.03, -.03), .026, "plastico_rojo", -Y) + tarjeta(vk.p + V(.04, .02, -.03), .024, "plastico_rojo", Y) + tarjeta(pol(.3, 205, 1.52), .02, "plastico_amarillo", pol(1, 205))
    return cerrar(id, F, M, zp)

def motor_ronda():
    """Cuatro camaras de vacio fijas (clase RD-0110): turbobomba parada en el centro, colectores en anillo y cuatro toberas chicas orientables movidas por el escape de la turbina."""
    id = "motor_ronda"; D, L = medidas(id); T = Tobera(.79, .0436, .78, .09, .08, .1, an=38, ae=7, n=14); R4, Rv, zv = .7, .95, .57; F, M = Grupo(), Grupo(); mf = "pintura_celeste"; az4 = [45 + 90 * k for k in range(4)]; zi = T.zi
    P = pared(T, .02, zi, .02, .006); W = Grupo(); W.r = lambda z: float(np.interp(z, [q[1] for q in P], [q[0] for q in P])); rm = W.r(.27) + .014
    # ---- cuatro camaras iguales: camisa lisa con zunchos, colector de queroseno abajo, brida del inyector y domo de oxigeno
    for k, a in enumerate(az4):
        G = interior(T, [(.02, "hollin"), (.42, "tobera_canales"), (.64, "tobera_negra"), (.82, "hollin"), (9, "tobera_cobre")], 26, .5, .006) + [hollin_en(torno("iy", [(0, zi), (T.rc + .004, zi)], "tobera_cobre", 14), lambda x, y, z: 1), canales(torno("p", P, ["tobera_canales" if (q[1] + w[1]) / 2 < .43 else "inconel" if (q[1] + w[1]) / 2 < .66 else "tobera_negra" if (q[1] + w[1]) / 2 < .84 else "inox_usado" for q, w in zip(P, P[1:])], 26, suave=60)), torno("lb", [(T.re, 0), (T.re + .021, .002), (W.r(.04) - .002, .042)], "inox_usado", 26, suave=25)]
        for z, h, e, m in ((.13, .03, .013, "acero"), (.43, .03, .012, "acero"), (.57, .028, .011, "inox_usado"), (.7, .03, .013, "acero"))[:4 if NIV < 2 else 0]: G.append(torno("h", [(W.r(z - h / 2) - .002, z - h / 2), (W.r(z) + e, z), (W.r(z + h / 2) - .002, z + h / 2)], m, 26, suave=25))
        G += colec(rm, .27, .017, .027, 180, "inox_usado", 26, 4, (-110, 158)) + [torno("bi", [(T.rc + .012, zi - .008), (.142, zi - .008), (.142, zi + .04), (.115, zi + .04)], "acero", 20, suave=25), torno("d", [(.118, zi + .038), (.113, zi + .058), (.08, zi + .1), (.044, zi + .125), (.04, zi + .15)], "inox_usado", 18, suave=45)] + tuercas((0, 0, zi + .04), Z, .13, 10, .0078, raros=(k,)) + sonda((.085, .03, zi + .08), (.7, .25, .6), .007)
        G += [calco_p(W, f"num_{k + 1}", (12, -14, 10, -8)[k], .345, .075), calco_p(W, ("hollin_0", "hollin_1")[k % 2], (-35, 25, 50, -60)[k], .075, .09), calco_p(W, ("rasponazo_1", "quemadura_0", "rasponazo_2", "oxido_1")[k], (40, -45, -30, 30)[k], .2, .07), calco_p(W, "quemadura_1", (20, -30, 45, 0)[k], .5, .1)]
        poner(G, Matrix.Rotation(gr(a), 4, "Z") @ Matrix.Translation((R4, 0, 0))); F += G
        # oxigeno del anillo al domo; queroseno del anillo derecho para abajo al colector de la tobera
        F += cano([pol(.36, a, 1.13), pol(.36, a, 1.215), pol(R4, a, 1.215), pol(R4, a, zi + .14)], .032, "aluminio", 9, 1.4, 2, "acero_oscuro", "z", 6) + [tubo("t", [pol(.336, a, .92), pol(.336, a, .275)], .024, "inox_usado", 9, tapas=False)] + fuelle(pol(.336, a, .7), -Z, .026, .07, 3, "inox_pulido", .2, 9) + junta(pol(.336, a, .8), Z, .024, 6, lados=12)
        # apoyos de la camara en el marco
        q = pol(R4, a, zi + .02); F += [puntal(q + pol(.125, a + s * 50), pol(1.035, a + s * 17, 1.54), .016, mf, 7) for s in (1, -1)] + [puntal(q + pol(.125, a + s * 140), pol(.235, a + s * 24, 1.46), .013, mf, 6) for s in (1, -1)] + [viga("vg", pol(.23, a, 1.5), pol(1.03, a, 1.555), .05, .075, mf)]
    # ---- turbobomba parada: turbina abajo con su anillo de escape, bomba de queroseno y bomba de oxigeno arriba
    F += [torno("p", [(0, .4), (.09, .41), (.155, .45), (.172, .5), (.172, .62), (.145, .65)], ["acero_oscuro"] + ["inconel"] * 4, 24), torno("p", [(.145, .67), (.195, .69), (.203, .71), (.203, .76), (.17, .8), (.12, .83)], "inconel", 24), torno("p", [(.12, .85), (.15, .87), (.158, .9), (.158, .96), (.122, .985), (.118, 1.07)], "acero", 22), torno("p", [(.118, 1.07), (.145, 1.08), (.153, 1.1), (.153, 1.17), (.12, 1.21), (.093, 1.24), (.093, 1.28)], "aluminio", 22)]
    for z, r, R, n in ((.66, .145, .2, 14), (.84, .12, .165, 10), (1.075, .118, .168, 12), (1.29, .09, .13, 10)): F += junta((0, 0, z), Z, r, n, "inox_usado", R=R, e=.011, lados=22)
    F += colec(.2, .57, .042, .042, 0, "inconel", 26, 6, (-140, 140)); vo = caracol((0, 0, 1.13), Z, .115, .022, .036, "aluminio", pol(1, 100), .06, lados=9, n=12); vf = caracol((0, 0, .93), Z, .118, .02, .034, "acero", pol(1, 10), .06, lados=9, n=12); F += vo + vf
    # ---- colectores en anillo y valvulas principales
    F += colec(.36, 1.13, .034, .034, 0, "aluminio", 30, 7, (-180, 180)) + colec(.336, .93, .03, .03, 0, "inox_usado", 30, 7, (-180, 180)) + cano([vo.p, vo.p + vo.d * .29], .036, "aluminio", 10) + cano([vf.p, vf.p + vf.d * .26], .034, "acero", 10); w1 = valv(vo.p + vo.d * .13, vo.d, .036, Z, "aluminio", la=.14, n=7); w2 = valv(vf.p + vf.d * .115, vf.d, .034, -Z, "aluminio", la=.12, n=7); F += w1 + w2
    # ---- entradas: oxigeno por el centro, queroseno al costado
    c = pol(.47, -90)
    for o, r, z0, m, bb, n in ((V(0, 0, 0), .088, 1.3, "aluminio", "pintura_azul", 10), (c, .062, 1.37, "acero", "pintura_roja", 8)):
        F += [tp(o, Z, [(r, 1.47), (r, L - .035), (r * 1.4, L - .035), (r * 1.4, L), (r, L)], [m] + ["inox_usado"] * 3, 18), tp(o + Z * (L - .04), Z, [(r * 1.03, 0), (0, 0)], "hollin", 14), tp(o + Z * 1.5, Z, [(r * 1.02, 0), (r * 1.02, .025)], bb, 16), tp(o, Z, [(r, z0), (r, 1.37)], m, 16)][:4 if z0 < 1.36 else 3] + fuelle(o + Z * 1.365, Z, r * 1.03, .11, 4, "inox_pulido", .15, 16)
    F += cano([c + Z * 1.37, c + Z * 1.028, pol(.1, -90, 1.028)], .062, "acero", 13, 1.35, 3, "acero_oscuro") + junta(c + Z * 1.3, Z, .062, 8, lados=16)
    # ---- generador de gas (rumbo 180) con su codo a la turbina, arrancador y alimentacion desde los dos anillos
    o = pol(.47, 180); F += [tp(o, Z, [(.042, .83), (.042, .86), (.066, .89), (.066, 1.03), (.09, 1.032), (.09, 1.055), (.064, 1.06), (.05, 1.1), (.02, 1.115), (0, 1.115)], ["inconel"] * 3 + ["inox_usado"] * 3 + ["acero"] * 3, 18)] + tuercas(o + Z * 1.055, Z, .079, 9, .0065) + cano([o + Z * .84, o + Z * .728, pol(.19, 180, .728)], .042, "inconel", 12, 1.2, 3, "acero_oscuro")
    F += [tp(o + V(-.02, .03, 1.09), V(-.35, .6, .72), [(.022, 0), (.022, .02), (.032, .024), (.032, .11), (.022, .12), (0, .12)], ["acero", "acero", "pintura_amarilla", "acero", "acero"], 10)]
    l1 = linea([pol(.36, 205, 1.13), pol(.36, 205, 1.2), pol(.45, 190, 1.23), o + V(.0, -.02, 1.2), o + V(.0, -.01, 1.11)], .013, "aluminio", 7); l2 = linea([pol(.336, 158, .93), pol(.42, 160, .93), pol(.5, 165, .97), pol(.52, 166, 1.07), o + V(-.03, .05, 1.08)], .013, "inox_usado", 7); F += l1 + l2 + valvita(pol(.408, 197, 1.217), pol(.45, 190, 1.23) - pol(.36, 205, 1.2), .014, V(0, 0, 1)) + valvita(pol(.5, 164.5, 1.0), Z, .014, V(-1, .6, 0))
    # ---- escape de la turbina: cuatro brazos con fuelle hasta los muñones de las toberas orientables, y sus riostras
    for k in range(4):
        a = 90 * k; u = pol(1, a); w = pol(1, a + 90); h = u * (Rv - .17) + Z * zv; F += [tubo("t", [u * .22 + Z * zv, h], .041, "inconel", 12, tapas=False)] + fuelle(u * .5 + Z * zv, u, .043, .1, 4, "inox_pulido", .17, 12) + junta(u * .4 + Z * zv, u, .041, 8, lados=14)
        F += [tp(h, u, [(.042, 0), (.07, 0), (.07, .018), (.054, .022), (.054, .065), (.066, .07), (.066, .092), (.044, .092)], ["acero"] * 3 + [mf] + ["acero"] * 3, 16), bloque(h + u * .045 + Z * .062, (.045, .1, .03), mf, u), tp(h + u * .045 + w * .058 + Z * .03, w, [(.03, 0), (.03, .05), (.022, .055), (.022, .09), (0, .09)], ["aluminio", "aluminio", "aluminio_negro", "aluminio_negro"], 10)] + ficha(h + u * .045 + w * .148 + Z * .03, w, .011)
        F += [puntal(h + u * .045 + w * s * .045 + Z * .06, pol(R4, a + 45 * s, zi + .01) + pol(.13, a - s * 56), .0125, mf, 6) for s in (1, -1)] + [puntal(h + u * .05 + Z * .07, pol(1.035, a, 1.54), .0135, mf, 6)]
    # ---- marco: aro de montaje, aro central y riostras de la turbobomba
    F += [torno("ar", [(1.0, 1.53), (1.1, 1.53), (1.1, L), (1.0, L), (1.0, 1.53)], mf, 44, suave=25), torno("ar", [(.2, 1.44), (.262, 1.44), (.262, 1.5), (.2, 1.5), (.2, 1.44)], mf, 20, suave=25)] + tuercas((0, 0, 1.53), -Z, 1.075, 24, .011, raros=(3, 15)) + [puntal(pol(.115, a, 1.285), pol(.22, a, 1.45), .012, mf, 6) for a in (0, 90, 180, 270)]
    # ---- cajas, mazos por el aro y lineas de helio
    k1 = cajita(pol(.93, 90, 1.41), (.17, .24, .09), "pintura_blanca", (0, 0, 1), Y, 4, -1); k2 = cajita(pol(.93, 180, 1.41), (.16, .2, .08), "aluminio_negro", (0, 0, 1), -X, 3, -1); F += k1 + k2 + [bloque(pol(.98, a + s, 1.505), (.03, .03, .09), mf, pol(1, a)) for a in (90, 180) for s in (4, -4)]
    A = lambda a, z=1.478, R=.935: pol(R, a, z); c1, c2 = sorted(k1.con, key=lambda q: q.x), sorted(k2.con, key=lambda q: q.y); F += mazo([c1[3], c1[3] - Z * .05, A(72, 1.36, .92), A(61, 1.45), A(45), A(25), A(8), A(-10), A(-28), pol(.88, -38, 1.3), pol(.83, -43, 1.07)], .014, 2, atar=7) + mazo([c1[0], c1[0] - Z * .05, A(107, 1.36, .92), A(118, 1.45), A(135), A(152), A(162, 1.45), A(169, 1.36, .92), c2[2] - Z * .05, c2[2]], .013, 1, atar=5) + mazo([c1[1], c1[1] - Z * .06, pol(.8, 90, 1.27), pol(.55, 88, 1.3), w1.p + Z * .04, w1.p], .011, 1, atar=3) + mazo([c2[0], c2[0] - Z * .05, A(192, 1.36, .92), A(204, 1.45), A(225), A(245), pol(.9, 256, 1.42), pol(.66, 266, 1.36), c + V(-.03, -.03, 1.33)], .012, 1, atar=5) + mazo([c2[1], c2[1] - Z * .06, pol(.75, 180, 1.24), pol(.62, 178, 1.17), o + V(-.05, 0, 1.075)], .01, 1, atar=2)
    F += linea([pol(.262, 5, 1.47), pol(.29, 5, 1.42), pol(.28, 15, 1.3), pol(.28, 40, 1.29), w1.p + V(.07, -.05, -.02), w1.p - Z * .05], .008, "inox_pulido") + linea([pol(.262, -20, 1.47), pol(.3, -20, 1.4), pol(.44, -20, 1.32), pol(.45, -18, 1.0), pol(.36, -20, .84), w2.p + V(.03, 0, .02)], .008, "cobre") + linea([pol(.17, 30, .72), pol(.27, 30, .72), pol(.29, 60, .74), pol(.28, 90, .76), pol(.27, 120, .88), pol(.16, 120, .9)], .009, "cobre") + linea([pol(.15, 215, .5), pol(.29, 215, .5), pol(.3, 235, .7), pol(.27, 250, .82), pol(.15, 250, .9)], .009, "inox_pulido")
    # ---- letreros y uso
    F += [calco("placa_motor", pol(.9762, 90, 1.42) + V(.055, 0, 0), Y, .066), calco("serie_1", pol(.9762, 90, 1.42) + V(-.06, 0, .02), Y, .018), calco("inspeccion", pol(.9762, 90, 1.42) + V(-.06, 0, -.025), Y, .03), calco("alto_voltaje", pol(.9712, 180, 1.41), -X, .07), calco_cil("lox", .09, gr(20), 1.545, .035), poner(calco_cil("rp1", .0638, gr(-90), 1.545, .032), Matrix.Translation(c)), calco_cil("cuidado_caliente", .2055, gr(-40), .735, .045), calco_cil("inspeccion", .1555, gr(140), 1.13, .04)] + tarjeta(w1.p + V(.03, .03, -.06), .035, "plastico_rojo", Y) + tarjeta(c + V(0, -.09, 1.3), .035, "plastico_rojo", -Y)
    # ---- tobera orientable, en ejes locales: cuelga del muñon, +X hacia afuera
    N = Tobera(.15, .024, .2, .042, .035, .05, an=26, ae=8, n=9, z0=-.36); P2 = pared(N, -.352, N.zi, .008, .003); M += interior(N, [(-.35, "hollin"), (-.27, "tobera_negra"), (9, "hollin")], 18, .5, .003) + [torno("iy", [(0, N.zi), (N.rc + .002, N.zi)], "hollin", 10), torno("k", P2, "inconel", 18, suave=60), torno("lb", [(N.re, -.36), (N.re + .013, -.36), (N.re + .013, -.345), (N.re + .002, -.343)], "acero", 18, suave=25), torno("h", [(np.interp(-.3, [q[1] for q in P2], [q[0] for q in P2]) - .001, -.306), (np.interp(-.294, [q[1] for q in P2], [q[0] for q in P2]) + .007, -.294), (np.interp(-.282, [q[1] for q in P2], [q[0] for q in P2]) - .001, -.282)], "acero", 18, suave=25)]
    M += cano([V(-.085, 0, 0), V(0, 0, 0), V(0, 0, N.zi + .01)], .04, "inconel", 12, 1.15, 3, "acero_oscuro") + junta(V(0, 0, N.zi + .012), Z, .042, 8, "inox_usado", R=.066, e=.009, lados=16) + [tp(V(-.078, 0, 0), X, [(.044, 0), (.064, 0), (.064, .022), (.041, .026)], "acero", 16), poner(placa("n", [(-.026, .035), (.026, .035), (.012, .11), (-.012, .11)], .012, "acero", "YZ"), Matrix.Translation((-.066, 0, 0))), cil(V(-.08, 0, .1), X, .009, .032, "acero_oscuro", 6)]
    n2 = Grupo(); n2.r = lambda z: float(np.interp(z, [q[1] for q in P2], [q[0] for q in P2])); M += [calco_p(n2, "hollin_1", 25, -.325, .05), calco_p(n2, "quemadura_1", -40, -.2, .05)]
    hollin_en([q for q in F if q.name.startswith(("p", "h", "lb"))], lambda x, y, z: max(0, 1 - z / .3) * .7); hollin_en([q for q in M if q.name.startswith(("k", "h", "lb"))], lambda x, y, z: max(0, 1 - (z + .36) / .2))
    return cerrar_varias(id, F, M, "vernier", [(f"vernier{k}", pol(Rv, 90 * k, zv), 90 * k) for k in range(4)], fuego=((0, 0, -.36), .16), extra=[(f"fuego{k}", tuple(pol(R4, a)), None, .79) for k, a in enumerate(az4)], ao=(.3, .06))

def anillo_de(o, n, fase=0):
    """n copias de una pieza alrededor del eje."""
    return Grupo([anillo(o, n, 0, gr(fase))])
def placa_en(c, e, m, k, corr=0.0):
    """Placa vertical (contorno en r, z) parada en el rumbo k y corrida 'corr' metros de costado."""
    return poner(placa("n", c, e, m, "XZ"), Matrix.Rotation(gr(k), 4, "Z") @ Matrix.Translation((0, corr, 0)))
def calco_p(W, n, ang, z, alto, giro=0.0, ancho=None, sep=.0025):
    """Calco apoyado en los lomos de una pared de tubos (o en cualquier objeto con r(z))."""
    q = z + alto * .4; return calco_cil(n, W.r(z), gr(ang), z, alto, giro, ancho, R2=W.r(q), z2=q, sep=sep)

# ================================================================ vista, control y exportacion
IDS = ["motor_alambique", "motor_yunque", "motor_cacique", "motor_baqueano", "motor_ronda", "motor_zonda", "motor_brisa"]
HECHOS = {i: globals()[i] for i in IDS if i in globals()}

def armar(id, niv=0):
    """Construye un motor en un nivel de detalle dado."""
    global NIV, TAM, OXIDA
    NIV, TAM, OXIDA = niv, max(medidas(id)), id == "motor_alambique"; ps = HECHOS[id](); NIV = 0; return ps
def con_niveles(id):
    """Las Piezas del motor con sus dos niveles de lejos armados aparte."""
    ps = armar(id)
    for p in ps: p.lod_obj = []
    for n in (1, 2):
        for p, q in zip(ps, armar(id, n)): p.lod_obj.append(q.o); quitar(*[c for c in [q.calcos] if c])
    return ps
def terminar(ps, muestras):
    """Hornea oclusion y tizne en todos los niveles; los calcos acompañan hasta la distancia media."""
    for p in ps:
        for o in [p.o] + p.lod_obj: o.data.validate(clean_customdata=False); pm._hornear(o, p.ao, muestras); pm.promediar_ao(o)
        p.ao = 0; p.lods = ()
        if p.calcos: d = copia(p.calcos); q = d.data.color_attributes.get("AO") or d.data.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); q.data.foreach_set("color", [1.0] * (4 * len(d.data.loops))); p.lod_obj[0] = unir([p.lod_obj[0], d], "lod")
        for c in p.lod_obj:
            for k in list(c.users_collection): k.objects.unlink(c)
    return ps
def tizne_a_la_vista():
    """En la vista previa el tizne por vertice no se ve: se agrega a los materiales (solo para revisar)."""
    for m in bpy.data.materials:
        if not m.node_tree or m.get("tz"): continue
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b: continue
        m["tz"] = 1; N, K = m.node_tree.nodes, m.node_tree.links; a = N.new("ShaderNodeAttribute"); a.attribute_name = "tizne"; x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; i = [q for q in x.inputs if q.type == "RGBA"]; e = b.inputs["Base Color"]
        if e.is_linked: K.new(e.links[0].from_socket, i[0])
        else: i[0].default_value = e.default_value
        i[1].default_value = (.25, .23, .22, 1); K.new(a.outputs["Fac"], x.inputs[0]); K.new(next(q for q in x.outputs if q.type == "RGBA"), e)
def medir(ps):
    t = 0; n = {}
    for e in ps[0].e: b = {"pivote": "campana"}.get(e[0].rstrip("0123456789"), e[0].rstrip("0123456789")); n[b] = n.get(b, 0) + 1
    for p in ps: q = np.array([v.co for v in p.o.data.vertices]); r = np.hypot(q[:, 0], q[:, 1]); print(f"{p.n:28s} {triangulos(p):6d} tri  min {q.min(0).round(3)}  max {q.max(0).round(3)}  radio {r.max():.3f} en z={q[r.argmax()][2]:.2f}", flush=True); t += triangulos(p) * n.get(p.n.partition("__")[2], 1)
    print(f"{ps[0].n:28s} {t:6d} dibujados", flush=True); return t
def ver_hoja(ids, op):
    """Hoja de revision sin perspectiva."""
    H = []
    for i in ids: ps = armar(i, int(op.get("niv", 0))); medir(ps); h = armado(ps); H += [girado(h, float(a)) for a in op["giros"].split(",")] if "giros" in op else [h]
    cielo(); tizne_a_la_vista(); hoja(H, TMP + op.get("sal", "x.jpg"), int(op.get("cols", 3)), int(op.get("celda", 420)), int(op.get("m", 12)), float(op.get("az", 35)), float(op.get("el", 16)))
def sueltos(h):
    """Los objetos de un motor armado, ya puestos en su lugar."""
    o = []
    for p in h[1]:
        p = p if isinstance(p, tuple) else (p, (0, 0, 0)); M_ = Matrix.Translation(p[1]) @ (Euler(p[2]).to_matrix().to_4x4() if len(p) > 2 else Matrix())
        for q in (p[0].o, p[0].calcos):
            if q: c = copia(q); c.data.transform(M_); o.append(c)
    return o
def foto(objs, archivo, az=35, el=14, d=None, c=None, res=(900, 900), m=16, lente=50):
    """Foto con perspectiva; d = distancia de la camara, c = punto que mira."""
    s = bpy.context.scene
    for q in bpy.data.objects: q.hide_render = q not in objs
    P = np.array([v.co for o in objs for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); c = Vector(c) if c else Vector((lo + hi) / 2); d = d or float(np.linalg.norm(hi - lo)) * 1.45; ignis_bl._radio_borde(d * .003); u = V(math.cos(gr(az)) * math.cos(gr(el)), math.sin(gr(az)) * math.cos(gr(el)), math.sin(gr(el)))
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); cam.location = c + u * d; cam.rotation_euler = (-u).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = lente; cam.data.clip_start = d * .02; cam.data.clip_end = d * 20 + 100; s.camera = cam
    li = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); li.data.energy = 4; li.data.angle = .03; li.rotation_euler = (gr(48), 0, gr(az + 60)) if el > -10 else (-u + .3 * u.orthogonal() + V(0, 0, .1)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(li)
    s.render.resolution_x, s.render.resolution_y = res; s.cycles.samples = m; s.cycles.use_denoising = True; s.view_settings.view_transform = "AgX"; s.render.filepath = archivo; s.render.image_settings.file_format = "JPEG"; s.render.image_settings.quality = 90; bpy.ops.render.render(write_still=True); bpy.data.objects.remove(cam); bpy.data.objects.remove(li)
def peso(id, niv=0, detalle=0):
    """Triangulos por tipo de parte antes de unir."""
    global AVISO
    from collections import Counter
    C = Counter(); K = []
    def espia(F, M):
        for n, G in (("F", F), ("M", M)):
            for o in G:
                if o.name.startswith("calco"): continue
                t = sum(len(f.vertices) - 2 for f in o.data.polygons); C[n + " " + o.name.split(".")[0]] += t; c = np.array([v.co for v in o.data.vertices]); K.append((t, n, o.name, ((c.min(0) + c.max(0)) / 2).round(2), (c.max(0) - c.min(0)).round(2)))
    AVISO = espia; ps = armar(id, niv); AVISO = None; print(id, "nivel", niv, "fijo", sum(v for k, v in C.items() if k[0] == "F"), "movil", sum(v for k, v in C.items() if k[0] == "M"), dict(C.most_common(40)))
    if detalle: [print("   ", *k) for k in sorted(K, key=lambda k: -k[0])[:detalle]]
    return ps

nz = lambda d: 9 if d is None else d
EJES = {}    # nombre del objeto -> (camino, radio) de cada caño, para el control
def control(id):
    """Busca partes sueltas en el aire y caños cuyo eje atraviesa otra cosa lejos de sus puntas (avisos para mirar, no errores seguros)."""
    from mathutils.bvhtree import BVHTree
    global AVISO
    D_ = []; n = 0; EJ = {}
    def espia(F, M):
        EJ.update(EJES)
        for q, G in (("F", F), ("M", M)):
            for o in G:
                if o.name.startswith(("calco", "gr", "at", "ci")) or not len(o.data.polygons): continue
                c = np.array([v.co for v in o.data.vertices]); f = [tuple(p.vertices) for p in o.data.polygons]; D_.append((q, o.name, c, BVHTree.FromPolygons([Vector(v) for v in c], f), c.min(0), c.max(0)))
    AVISO = espia; EJES.clear(); armar(id); AVISO = None
    for i, (q, k, c, b, lo, hi) in enumerate(D_):
        cerca = [j for j in range(len(D_)) if j != i and (lo - .02 < D_[j][5]).all() and (D_[j][4] < hi + .02).all()]
        if not any(b.overlap(D_[j][3]) for j in cerca):
            d = min([min(nz(D_[j][3].find_nearest(Vector(v))[3]) for v in c[::max(1, len(c) // 100)]) for j in cerca] + [min(nz(b.find_nearest(Vector(v))[3]) for v in D_[j][2][::max(1, len(D_[j][2]) // 200)]) for j in cerca] or [9])
            if d > .003: print(f"  SUELTA {q} {k:6s} centro {((lo + hi) / 2).round(3)} tam {(hi - lo).round(3)} a {d * 1000:.0f} mm"); n += 1
        if k in EJ and k.split(".")[0] != "a":
            P, r = EJ[k]
            for e in (P[0], P[-1]):
                if (e - P[0]).length < r and (P[-1] - P[0]).length < r: break      # aro cerrado
                d = [nz(D_[j][3].find_nearest(e)[3]) for j in range(len(D_)) if j != i and (e.x > D_[j][4][0] - .05 and e.x < D_[j][5][0] + .05 and e.y > D_[j][4][1] - .05 and e.y < D_[j][5][1] + .05 and e.z > D_[j][4][2] - .05 and e.z < D_[j][5][2] + .05)]
                if min(d or [9]) > r * 1.3 + .004 and not any(sum(D_[j][3].ray_cast(e, u)[0] is not None for u in (X, -X, Y, -Y, Z, -Z)) >= 5 for j in range(len(D_)) if j != i and (np.array(e) > D_[j][4]).all() and (np.array(e) < D_[j][5]).all()): print(f"  PUNTA {q} {k:6s} r {r:.3f} al aire en {np.round(e, 3)} (lo mas cerca a {min(d or [9]) * 1000:.0f} mm)"); n += 1
            s = pm._acum(P)[-1]; e = min(.45, (2.6 * r + .012) / max(s, 1e-6)); T_ = tramo(P, e, 1 - e); visto = set()
            for a, d in zip(T_, T_[1:]):
                u = d - a; l = u.length
                if l < 1e-6: continue
                for j in cerca:
                    h = D_[j][3].ray_cast(a, u / l, l)
                    if h[0] is not None and j not in visto and not (k.startswith("k") and D_[j][1].startswith("k")): visto.add(j); print(f"  cruce {q} {k:6s} r {r:.3f} de {np.round(P[0], 2)} a {np.round(P[-1], 2)} con {D_[j][1]:6s} {((D_[j][4] + D_[j][5]) / 2).round(2)} en {np.round(h[0], 3)}"); n += 1
    print(id, "avisos:", n)

if __name__ == "__main__":
    pm.TMP = TMP; ar = sys.argv[1:]; op = dict(a.split("=", 1) for a in ar if "=" in a); ar = [a for a in ar if "=" not in a]; limpiar()
    if ar and ar[0] == "ver": ver_hoja(ar[1:] or list(HECHOS), op)
    elif ar and ar[0] == "peso":
        for i in ar[1:] or list(HECHOS):
            for n in [int(v) for v in op.get("niv", "0,1,2").split(",")]: medir(peso(i, n, int(op.get("det", 0)))); limpiar()
    elif ar and ar[0] == "control":
        for i in ar[1:] or list(HECHOS): control(i); limpiar()
    elif ar and ar[0] == "foto":
        ps = armar(ar[1], int(op.get("niv", 0))); medir(ps); o = sueltos(armado(ps)); cielo(); tizne_a_la_vista(); foto(o, TMP + ar[2], float(op.get("az", 35)), float(op.get("el", 14)), float(op["d"]) if "d" in op else None, [float(v) for v in op["c"].split(",")] if "c" in op else None, [int(v) for v in op.get("res", "900x900").split("x")], int(op.get("m", 16)), float(op.get("lente", 50)))
    else: a = int(os.environ.get("AO", "64")); ps = [p for i in ar or list(HECHOS) for p in con_niveles(i)]; exportar(op.get("a", "motores3"), terminar(pm.solo_piezas(ps), a), blend=op.get("a", "motores3"), ao_muestras=a)

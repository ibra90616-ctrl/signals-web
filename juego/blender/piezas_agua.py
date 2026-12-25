#!/usr/bin/env python3
"""Paquete 'agua': cohetes de patio (botellas PET, boquillas, aletas caseras) y modelismo (carton, balsa, motores A-G).
Uso: piezas_agua.py            construye y exporta datos/modelos/agua.imp + blender/modelos/agua.blend
     piezas_agua.py ver a b c  hoja de contacto de esos ids (sin ids: todos) en $SALIDA (carpeta); AZ, EL, COLS, CELDA, NOMBRE opcionales
     AO_DIR=x HORNO=1/3 ...    hornea solo esa parte y la guarda en x; al final, con AO_DIR=x y sin HORNO, exporta sin volver a hornear
La primera mitad del archivo son utilidades compartidas por piezas_potencia.py y piezas_tanques.py."""
import sys, os, math, random, zlib, tempfile, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ignis_bl import *
import ignis_bl as ib
from mathutils.bvhtree import BVHTree

pi = math.pi
V3 = Vector

# =============================================================== utilidades compartidas
def azar(s): return random.Random(zlib.crc32(s.encode()))
def plano(o):
    """Lista llana de objetos a partir de listas anidadas (sin los None)."""
    if isinstance(o, (list, tuple)): return [q for p in o for q in plano(p)]
    return [o] if o else []
def mover(o, *a, **k):
    for q in plano(o): ib.mover(q, *a, **k)
    return o
def Zc(o, v):
    """Zona constante en todo el objeto (o en una lista)."""
    for q in plano(o):
        if q: ib._attr(q.data, "zona", v)
    return o
def Zf(o, f):
    """Zona segun la altura: f(z)."""
    for q in plano(o):
        if q: zona(q, lambda x, y, z: min(1.0, max(0.0, f(z))))
    return o
def lin(a, b, n): return [a + (b - a) * i / (n - 1) for i in range(n)] if n > 1 else [a]
def bez(p0, p1, p2, p3, n, ini=True):
    r = []
    for i in range(0 if ini else 1, n + 1):
        t = i / n; u = 1 - t; r.append(tuple(u * u * u * a + 3 * u * u * t * b + 3 * u * t * t * c + t * t * t * d for a, b, c, d in zip(p0, p1, p2, p3)))
    return r
def suave01(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)
def tri(o): o = o.o if isinstance(o, Pieza) else o; return sum(len(p.vertices) - 2 for p in o.data.polygons)

def rev(p, m, lados=48, z=0.0, suave=40, **k):
    """torno con la zona como numero, lista o funcion de z."""
    zs = [min(1, max(0, z(q[1]))) for q in p] if callable(z) else (list(z) if isinstance(z, (list, tuple)) else [z] * len(p))
    return torno("r", p, m, lados, zonas=zs, suave=suave, **k)

def girar_uv(o):
    """Intercambia u y v (veta de la madera a lo largo del eje)."""
    uv = o.data.uv_layers.active; a = np.empty(len(o.data.loops) * 2, np.float32); uv.data.foreach_get("uv", a); a = a.reshape(-1, 2)[:, ::-1].copy(); uv.data.foreach_set("uv", a.reshape(-1)); return o
def uv_plana(o, eje="Z"):
    me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi)
    i, j = {"Z": (0, 1), "Y": (0, 2), "X": (1, 2)}[eje]; me.uv_layers.active.data.foreach_set("uv", co[vi][:, (i, j)].reshape(-1)); return o

def uv_flancos(o, R, lim=.72):
    """Pasa a proyeccion cilindrica las caras paradas de una pieza con uv plana (evita el estirado de los flancos)."""
    me = o.data; uv = me.uv_layers.active.data
    for f in me.polygons:
        if abs(f.normal.z) > lim: continue
        a0 = math.atan2(f.center.y, f.center.x)
        for li in f.loop_indices: v = me.vertices[me.loops[li].vertex_index].co; a = math.atan2(v.y, v.x); a += TAU if a - a0 < -pi else (-TAU if a - a0 > pi else 0); uv[li].uv = (a * R, v.z)
    return o

def sup(P, m, zs=0.0, cerrar=False, suave=45, alreves=False, nombre="s", uv0=(0, 0), esc_u=1.0):
    """Superficie por filas de puntos P[i][j]: i avanza hacia arriba, j en sentido antihorario visto desde arriba -> normal hacia afuera.
    Las filas con todos los puntos iguales se cierran en un vertice (polos). zs: numero, lista por fila o f(z)."""
    P = [[V3(p) for p in f] for f in P]; n, k = len(P), len(P[0]); vs, idx, zz = [], [], []
    for i, f in enumerate(P):
        polo = max((p - f[0]).length for p in f) < 1e-7; g = f[:1] if polo else f; idx.append([len(vs)] * k if polo else list(range(len(vs), len(vs) + k))); vs += g
        zz += [min(1, max(0, zs(p.z))) for p in g] if callable(zs) else [zs[i] if isinstance(zs, (list, tuple)) else zs] * len(g)
    larg = [sum((f[(j + 1) % k] - f[j]).length for j in range(k if cerrar else k - 1)) for f in P]; im = max(range(n), key=lambda i: larg[i]); f = P[im]; U = [0.0]
    for j in range(1, k + (1 if cerrar else 0)): U.append(U[-1] + (f[j % k] - f[j - 1]).length)
    V = [0.0]
    for i in range(1, n): V.append(V[-1] + sum((P[i][j] - P[i - 1][j]).length for j in range(k)) / k)
    fs, uv = [], []; mt = [] if isinstance(m, list) else None
    for i in range(n - 1):
        for j in range(k if cerrar else k - 1):
            j2 = (j + 1) % k; q = [(idx[i][j], (U[j], V[i])), (idx[i][j2], (U[j + 1], V[i])), (idx[i + 1][j2], (U[j + 1], V[i + 1])), (idx[i + 1][j], (U[j], V[i + 1]))]; r = []
            for e in q:
                if e[0] not in [w[0] for w in r]: r.append(e)
            if len(r) < 3: continue
            if alreves: r = r[::-1]
            fs.append(tuple(e[0] for e in r)); uv.append([(e[1][0] * esc_u + uv0[0], e[1][1] + uv0[1]) for e in r])
            if mt is not None: mt.append(m[i])
    return obj(nombre, vs, fs, m if mt is None else mt, uv, zz, None, suave)

def _punto(rf, ang, s, z, off=0.0):
    """Punto y normal sobre la superficie de revolucion r = rf(z), corrido s metros por la circunferencia."""
    if hasattr(rf, "punto"): return rf.punto(ang, s, z, off)
    f = rf if callable(rf) else (lambda q: rf); r = f(z); e = 1e-4 * max(1.0, abs(r)); d = (f(z + e) - f(z - e)) / (2 * e); k = 1 / math.sqrt(1 + d * d); a = ang + s / max(r, 1e-6); c, q = math.cos(a), math.sin(a)
    n = V3((k * c, k * q, -d * k)); return V3((r * c, r * q, z)) + n * off, n

def chapa(rf, ang, z, w, h, e, m, esq=None, nu=6, nv=1, zn=0.0, giro=0.0, hundir=None, suave=30, arruga=None):
    """Placa curva de w x h y espesor e, con esquinas redondeadas, apoyada sobre la superficie r = rf(z). zn: numero o f(z). arruga(s,t)->altura extra."""
    esq = min(w, h) * .14 if esq is None else min(esq, w * .499, h * .499); a = w / 2 - esq; hundir = e * .6 if hundir is None else hundir
    cs = lin(-a, a, nu + 1)
    if esq > 1e-6: q = [math.radians(g) for g in (90, 62, 32)]; cs = [-(a + esq * math.sin(t)) for t in q] + cs + [a + esq * math.sin(t) for t in q[::-1]]
    def hh(s): d = max(0.0, abs(s) - a); return h / 2 - esq + math.sqrt(max(0.0, esq * esq - d * d))
    c, q = math.cos(giro), math.sin(giro); vs, uv0, zz = [], [], []; K = len(cs)
    def pon(s, t, off):
        p, n = _punto(rf, ang, s * c - t * q, z + s * q + t * c, off + (arruga(s, t) if arruga and off > 0 else 0)); vs.append(p); uv0.append((s, t)); zz.append(min(1, max(0, zn(p.z))) if callable(zn) else zn)
    for j in range(nv + 1):
        for s in cs: pon(s, -hh(s) + 2 * hh(s) * j / nv, e)
    fs = [(j * K + i, j * K + i + 1, (j + 1) * K + i + 1, (j + 1) * K + i) for j in range(nv) for i in range(K - 1)]
    B = list(range(K)) + [j * K + K - 1 for j in range(1, nv + 1)] + [nv * K + i for i in range(K - 2, -1, -1)] + [j * K for j in range(nv - 1, 0, -1)]; b0 = len(vs)
    for b in B: pon(*uv0[b], -hundir)
    N = len(B); arc = 0; uvs = [[uv0[i] for i in f] for f in fs]
    for i in range(N):
        i2 = (i + 1) % N; fs.append((b0 + i, b0 + i2, B[i2], B[i])); l = (vs[B[i2]] - vs[B[i]]).length; uvs.append([(arc, 0), (arc + l, 0), (arc + l, e + hundir), (arc, e + hundir)]); arc += l
    return obj("ch", vs, fs, m, uvs, zz, None, suave)

def contorno(rf, ang, z, w, h, nx, nz, giro=0.0, zn=None, off=0.0):
    """Sitios (punto, normal[, zona]) para remaches en el borde de un rectangulo w x h."""
    P = [(s, -h / 2) for s in lin(-w / 2, w / 2, nx)] + [(s, h / 2) for s in lin(-w / 2, w / 2, nx)]
    if nz > 2: P += [(-w / 2, t) for t in lin(-h / 2, h / 2, nz)[1:-1]] + [(w / 2, t) for t in lin(-h / 2, h / 2, nz)[1:-1]]
    c, q = math.cos(giro), math.sin(giro); r = []
    for s, t in P: p, n = _punto(rf, ang, s * c - t * q, z + s * q + t * c, off); r.append((p, n) if zn is None else (p, n, zn(p.z) if callable(zn) else zn))
    return r
def aro(R, z, n, fase=0.0, eje="R", zn=None, arco=TAU, d=0.0):
    """Sitios en circulo. eje 'R' hacia afuera, 'Z' arriba, '-Z' abajo; d = pendiente dr/dz para superficies conicas."""
    r = []; k = 1 / math.sqrt(1 + d * d); m = n if abs(arco - TAU) < 1e-9 else max(1, n - 1)
    for i in range(n):
        a = fase + arco * i / m; c, s = math.cos(a), math.sin(a); nrm = {"R": V3((c * k, s * k, -d * k)), "Z": V3((0, 0, 1)), "-Z": V3((0, 0, -1)), "-R": V3((-c, -s, 0))}[eje]
        r.append((V3((R * c, R * s, z)), nrm) + (() if zn is None else (zn,)))
    return r

def clavos(S, r, h, m, tipo="hex", zn=0.0, otro=None, cada=0, falta=(), lados=6):
    """Tornillos ('hex','allen'), remaches ('rem', liviano 'rem0') o tapas en los sitios S=[(p,n[,zona])]. otro: material de los repuestos
    (uno de cada 'cada' o lista de indices). falta: indices sin tornillo (queda el agujero oscuro)."""
    if not S: return None
    T = {"hex": [(r, 0), (r, h * .78), (r * .82, h)], "hexl": [(r, 0), (r * .88, h)], "rem": [(r, 0), (r * .78, h * .62), (0, h)], "rem0": [(r, 0), (0, h)], "allen": [(r, 0), (r, h), (r * .52, h), (r * .52, h * .35)], "tapa": [(r, 0), (r, h)]}[tipo]
    n = {"allen": 10, "tapa": 10}.get(tipo, lados); vs, fs, mt, zz = [], [], [], []; reps = set(cada) if isinstance(cada, (list, tuple, set)) else (set(range(cada // 2, len(S), cada)) if cada else set())
    for i, s in enumerate(S):
        p, nr = V3(s[0]), V3(s[1]); z = s[2] if len(s) > 2 else zn; t = [(r * .62, h * .12)] if i in falta else T; mm = "hollin" if i in falta else (otro if (otro and i in reps) else m); q = nr.to_track_quat("Z", "Y"); g = (i * 2.39996) % TAU if tipo.startswith("hex") else 0.0; f0 = []
        for rr, hh in t:
            if rr < 1e-9: f0.append([len(vs)] * n); vs.append(p + q @ V3((0, 0, hh))); zz.append(z)
            else: f0.append(list(range(len(vs), len(vs) + n))); vs += [p + q @ V3((rr * math.cos(g + TAU * k / n), rr * math.sin(g + TAU * k / n), hh)) for k in range(n)]; zz += [z] * n
        for a, b in zip(f0, f0[1:]):
            for k in range(n): k2 = (k + 1) % n; fs.append((a[k], a[k2], b[k2], b[k]) if b[k] != b[k2] else (a[k], a[k2], b[k])); mt.append(mm)
        if f0[-1][0] != f0[-1][1]: fs.append(tuple(f0[-1])); mt.append("hollin" if (tipo == "allen" and i not in falta) else mm)
    return obj("cl", vs, fs, mt, None, zz, None, 50 if tipo.startswith("rem") else 25)

def rad(o, ang, R, z, zn=None, incl=0.0, giro=0.0):
    """Lleva un objeto modelado con X hacia afuera, Y tangente y Z arriba a la posicion (ang, R, z). incl: lo inclina (sup. conica)."""
    M = Matrix.Rotation(ang, 4, "Z") @ Matrix.Translation((R, 0, z)) @ Matrix.Rotation(incl, 4, "Y") @ Matrix.Rotation(giro, 4, "X")
    for q in plano(o):
        q.data.transform(M); q.data.update()
        if zn is not None: Zc(q, zn)
    return o
def acostar(o):
    """Objeto con eje +Z -> eje +X (para luego usar rad)."""
    for q in plano(o): q.data.transform(Matrix.Rotation(pi / 2, 4, "Y")); q.data.update()
    return o
def hacia(o, p, n):
    """Objeto con eje +Z -> en el punto p mirando a n."""
    M = Matrix.Translation(p) @ V3(n).to_track_quat("Z", "Y").to_matrix().to_4x4()
    for q in plano(o): q.data.transform(M); q.data.update()
    return o

def cordon(R, z, m, a=.02, h=.004, zn=0.0, lados=64, arco=None, R2=None):
    """Cordon de soldadura circunferencial (o un arco retocado). R2: radio del borde superior si la pared es conica."""
    zi = zn(z) if callable(zn) else zn; q = R2 or R; p = [(R - h * .15, z - a / 2), (R + (q - R) * .28 + h * .8, z - a * .22), ((R + q) / 2 + h, z), (R + (q - R) * .72 + h * .8, z + a * .22), (q - h * .15, z + a / 2)]
    if lados >= 64 and not R2: p = [p[0], p[2], p[4]]  # en piezas grandes alcanza con tres filas
    if arco: d = TAU / lados; i0, i1 = round(arco[0] / d), round(arco[1] / d); return rev(p, m, max(1, i1 - i0), zi, 60, ang=(i0 * d, max(i1, i0 + 1) * d))
    return rev(p, m, lados, zi, 60)
def costura(rf, ang, z0, z1, m, a=.02, h=.004, zf=0.0, n=1):
    """Soldadura longitudinal sobre r = rf(z)."""
    return sup([[_punto(rf, ang, s, z, o)[0] for s, o in ((-a / 2, -h * .2), (-a * .2, h), (a * .2, h), (a / 2, -h * .2))] for z in lin(z0, z1, n + 1)], m, zf, suave=60)

def rosca(r, z0, paso, vueltas, h, m, seg=26, sentido=1, zn=0.0, ancho=None):
    """Filete helicoidal exterior (h>0) o interior (h<0)."""
    n = max(6, int(seg * vueltas)); an = ancho or paso * .55; F = []
    for i in range(n + 1):
        t = i / n; a = sentido * TAU * vueltas * t; z = z0 + paso * vueltas * t; k = min(1, t * vueltas * 5, (1 - t) * vueltas * 5); F.append([(rr * math.cos(a), rr * math.sin(a), z + dz) for rr, dz in ((r, -an / 2), (r + h * k, -an * .2), (r + h * k, an * .2), (r, an / 2))])
    return sup([[F[i][j] for i in range(n + 1)] for j in range(4)], m, zn, suave=60, alreves=(sentido < 0) != (h < 0))
def espiral(R, L, paso, m, ancho=.0006, alto=.00006, fase=0.0, seg=32, zf=None, z0=0.0):
    """Marca helicoidal de los tubos de carton. seg = lados del tubo: los tramos coinciden con sus facetas."""
    d = TAU / seg; i0 = round(fase / d); n = max(4, math.ceil(L / paso * seg)); F = [[], [], []]
    for i in range(n + 1):
        z = z0 + paso * i / seg; a = (i0 + i) * d
        for j, (dz, rr) in enumerate(((-ancho / 2, R - alto * .5), (0, R + alto), (ancho / 2, R - alto * .5))): F[j].append((rr * math.cos(a), rr * math.sin(a), min(z0 + L, max(z0, z + dz))))
    return sup(F, m, zf or (lambda z: (z - z0) / L), suave=80)

def abollar(o, golpes):
    """Hunde suavemente la pared: golpes = [(angulo, z, radio, profundidad[, filo])]. filo>0 deja un pliegue marcado (PET, carton)."""
    for v in o.data.vertices:
        x, y, z = v.co; r = math.hypot(x, y)
        if r < 1e-6: continue
        a = math.atan2(y, x)
        for g in golpes:
            da = (a - g[0] + pi) % TAU - pi; d = math.hypot(da * r, z - g[1]) / g[2]
            if d < 1:
                k = (1 - d * d) ** 2; filo = g[4] if len(g) > 4 else 0
                if filo: k = k * (1 - filo) + filo * max(0.0, 1 - abs(da * r / g[2] * .8 + ((z - g[1]) / g[2]) * 1.6)) * (1 - d)
                q = 1 - g[3] * k / r; v.co.x *= q; v.co.y *= q; r *= q
    o.data.update(); sombreado(o, 60 if any(len(g) > 4 for g in golpes) else 45); return o
def filas(z0, z1, golpes=(), extra=(), n=8):
    """Alturas de una pared con anillos extra cerca de los golpes."""
    s = {round(z0, 6), round(z1, 6)} | {round(e, 6) for e in extra if z0 < e < z1}
    for g in golpes: s |= {round(q, 6) for q in lin(g[1] - g[2], g[1] + g[2], n) if z0 < q < z1}
    return sorted(s)

def cable(p0, p1, r, m, comba=.1, lados=6, n=8, dir=(0, 0, -1), z0=0.0, z1=0.0):
    a, b, d = V3(p0), V3(p1), V3(dir); L = (b - a).length; return tubo("cb", [a + (b - a) * t + d * (4 * comba * L * t * (1 - t)) for t in lin(0, 1, n + 1)], r, m, lados, zonas=lin(z0, z1, n + 1))
def cano(x, y, r, z0, z1, m, lados=16, zs=(0.0, 1.0), tapa=(True, True)):
    """Cilindro vertical fuera del eje (UV con v = altura)."""
    o = torno("cn", [(r, z0), (r, z1)], m, lados, zonas=list(zs), tapa=tapa); o.data.transform(Matrix.Translation((x, y, 0))); o.data.update(); return o
def precinto(p, n, t, m="acero_oscuro", zn=0.0):
    """Alambre con plomito de inspeccion en p (normal n), tamano t."""
    n = V3(n).normalized(); u = V3((0, 0, 1)).cross(n); u = u.normalized() if u.length > .1 else V3((1, 0, 0)); w = n.cross(u); p = V3(p)
    a = tubo("al", [p - u * t * .5, p - u * t * .3 + n * t * .35 - w * t * .2, p + n * t * .4 - w * t * .7, p + u * t * .3 + n * t * .35 - w * t * .2, p + u * t * .5], t * .035, "acero", 4, t * .2, seg=2); b = torno("pl", [(0, -t * .07), (t * .2, -t * .07), (t * .22, 0), (t * .2, t * .07), (0, t * .07)], m, 10); hacia(b, p + n * t * .42 - w * t * .85, n)
    return Zc(unir([a, b]), zn)
def parche(rf, ang, z, w, h, e, m, r=.006, nx=6, nz=4, zn=0.0, giro=0.0, mr="aluminio", falta=(), otro=None, cada=0, nu=6, nv=1):
    """Remiendo remachado."""
    c = chapa(rf, ang, z, w, h, e, m, nu=nu, nv=nv, zn=zn, giro=giro); k = min(w, h) * .09
    return unir([c, clavos(contorno(rf, ang, z, w - 2 * k, h - 2 * k, nx, nz, giro, zn, e), r, r * .7, mr, "rem", otro=otro, cada=cada, falta=falta)])
def cinta(rf, ang, z, w, h, m="cinta_plata", e=.0003, zn=0.0, giro=0.0, nu=5, nv=1, sem=0):
    """Tira de cinta con la superficie apenas irregular."""
    q = random.Random(sem); f = [q.uniform(0, e * 1.5) for _ in range(7)]; return chapa(rf, ang, z, w, h, e, m, 0, nu, nv, zn, giro, hundir=e, arruga=lambda s, t: f[int(abs(s * 971 + t * 577)) % 7])
def abrazadera(x, y, z, r, m="acero", ancho=.02, e=.004, zn=0.0, pie=None, lados=12):
    """Collar de un cano vertical en (x,y), con tornillo y pie hacia el eje si se da 'pie' = distancia al apoyo."""
    c = torno("ab", [(r, -ancho / 2), (r + e, -ancho / 2), (r + e, ancho / 2), (r, ancho / 2)], m, lados); c.data.transform(Matrix.Translation((x, y, z))); L = [c]; a = math.atan2(y, x); q = V3((math.cos(a), math.sin(a), 0)); t = V3((-q.y, q.x, 0)); p = V3((x, y, z))
    if pie: L.append(viga("pi", p - q * (r + e * .3), p - q * (r + pie), ancho * .9, r * 1.1, m))
    L.append(tubo("to", [p + q * (r + e) - t * r * .7, p + q * (r + e) + t * r * .7], ancho * .22, "acero_oscuro", 5)); return Zc(unir(L), zn)

def cal(n, R, ang, z, alto, giro=0.0, zn=0.0, ancho=None, R2=None, z2=None, sep=None, paso=5.5, pegar=False):
    """calco_cil con la malla justa (la de la biblioteca subdivide mucho cuando hay giro). zn: numero, o f(z) si la pared es inclinada y se estira."""
    w = ancho or alto * ib._calco_uv(n)[4]; e = sep if sep is not None else max(.0003, R * .0022); c, q = math.cos(giro), math.sin(giro); d = R * math.radians(paso); nu = max(2, math.ceil((abs(w * c)) / d)) if abs(c) > .05 else 1; nv = max(1, math.ceil(abs(alto * q) / d));
    def f(a, b):
        x, y = (a - .5) * w, (b - .5) * alto; s, zz = x * c - y * q, z + x * q + y * c; r = R + ((R2 - R) * (zz - z) / (z2 - z) if R2 is not None and z2 is not None else 0) + e; t = ang + s / R; return (r * math.cos(t), r * math.sin(t), zz)
    o = (Zf if callable(zn) else Zc)(ib._calco_malla(n, nu, nv, f), zn); o["pegar"] = int(pegar); return o
def cals(n, rf, ang, z, alto, giro=0.0, zn=0.0, ancho=None, sep=.0012, nu=6, nv=5):
    """Calco sobre cualquier superficie r = rf(z) (conos, ojivas, puntas corridas), siguiendo la pendiente."""
    w = ancho or alto * ib._calco_uv(n)[4]; c, q = math.cos(giro), math.sin(giro); p0, nr = _punto(rf, ang, 0, z); k = math.sqrt(max(.04, 1 - nr.z * nr.z))
    r0 = math.hypot(p0.x, p0.y); sep = max(sep, r0 * .0021); nu = max(nu if r0 < .6 else 4, math.ceil((abs(w * c) + abs(alto * q)) / max(1e-6, r0 * .11)))  # que no se hunda entre facetas
    def f(a, b): x, y = (a - .5) * w, (b - .5) * alto; return tuple(_punto(rf, ang, x * c - y * q, z + (x * q + y * c) * k, sep)[0])
    return (Zf if callable(zn) else Zc)(ib._calco_malla(n, nu, nv, f), zn)
def calp(n, p, nr, alto, giro=0.0, zn=0.0, pegar=False, **k):
    """Calco plano. zn: numero o f(x, y, z). pegar: se amolda a la superficie que tiene debajo."""
    o = calco(n, p, nr, alto, giro, **k); o["pegar"] = int(pegar); return zona(o, zn) if callable(zn) else Zc(o, zn)
def asentar(L):
    """Arrima cada calco a la malla real que tiene debajo: en piezas chicas el margen fijo de la biblioteca se ve flotando. Con pegar=True ademas lo subdivide y lo amolda (superficies de doble curva)."""
    es = lambda o: o.name.startswith("calco_"); cs = [o for o in L if es(o)]; vs, fs = [], []
    if not cs: return L
    for o in L:
        if not es(o): k = len(vs); vs += [v.co.copy() for v in o.data.vertices]; fs += [tuple(i + k for i in p.vertices) for p in o.data.polygons]
    if not fs: return L
    T = BVHTree.FromPolygons(vs, fs, epsilon=0); D = max(max(v[i] for v in vs) - min(v[i] for v in vs) for i in (0, 1)); g0 = min(max(.004 * D, .00008), .0003) if D < .5 else .0006 * D; q4 = (0, .25, .5, .75, 1)
    for o in cs:
        me = o.data; me.update()
        if o.get("pegar"):
            bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True); bm.to_mesh(me); bm.free(); me.update(); N = [v.normal.copy() for v in me.vertices]; h0 = .05 * D; G = []
            for v, n in zip(me.vertices, N): h = T.ray_cast(v.co + n * h0, -n, 4 * h0); G.append(h[3] - h0 if h[0] is not None else None)
            ok = [g for g in G if g is not None]; me_ = sorted(ok)[len(ok) // 2] if ok else 0
            for v, n, g in zip(me.vertices, N, G): v.co -= n * ((me_ if g is None else g) - g0 * 1.6)
            me.update(); continue
        G = []
        for f in me.polygons:
            v = [me.vertices[i].co for i in f.vertices]
            for a in q4:
                for b in q4: h = T.ray_cast(v[0].lerp(v[1], a).lerp(v[-1].lerp(v[2], a), b), -f.normal, .2 * D); G += [h[3]] if h[0] is not None else []
        if not G: print("calco sin apoyo:", o.name); continue
        G.sort(); d = G[int(len(G) * .02)] - g0
        if d > .15 * g0:
            N = [v.normal.copy() for v in me.vertices]
            for v, n in zip(me.vertices, N): v.co -= n * d
            me.update()
    return L
def masc(o, v=1.0): mascara(o, v); return o
def qdir(d, base=(0, 0, 1)):
    """Cuaternion que lleva 'base' a la direccion d."""
    return V3(base).rotation_difference(V3(d).normalized())
ABAJO = (0, 0, -1)  # en los enganches 'fuego' el gas sale hacia -Z local

REG = {}
def pieza(*ids):
    def deco(f):
        for i in ids: REG[i] = f
        return f
    return deco
def pz(id, objs, eng=None, ao=None, base=True, **k):
    """Pieza con los enganches de pila y el largo si la medida es variable."""
    D, L = medidas(id); c = pieza_cat(id); var = c["d"][0] != c["d"][1] or c["l"][0] != c["l"][1]; r = c.get("rad", 0)
    e = [("abajo", (0, 0, 0)), ("arriba", (0, 0, L))] if base and r != 1 else []
    return _fin(Pieza(id, asentar(plano(objs)), e + list(eng or []), largo=L if var else 0.0, ao=ao or min(1.2, .35 * D), **k))
def sub(nombre, objs, eng=None, ao=.05, largo=0.0, **k): return _fin(Pieza(nombre, asentar(plano(objs)), eng or [], largo=largo, ao=ao, **k))
KMIN = {  # proporcion L / (Ldef D/Ddef) por debajo de la cual los herrajes se encimarian: conviene achatar la pieza en Z por k/kmin y recien despues estirar por zona
    "tubo_carton": .15, "tubo_fibra": .15, "tubo_carbono": .25, "bahia_transparente": .65, "motor_hibrido": .6, "bahia_avionica": .55, "frenos_aire": .85, "separador_hp": .65, "acelerador_delgado": .35, "acelerador_monolitico": .55, "acelerador_segmentado": .6, "motor_estrella": 1.0,
    "motor_separacion": .85, "motor_ulaje": .85, "retro_aterrizaje": .85, "nariz_roma": .4, "aguja_aerodinamica": .6, "cofia": .45, "cofia_ancha": .45, "tanque_aluminio": .35, "tanque_alli": .35, "tanque_inox": .35, "tanque_globo": .35, "tanque_criogenico": .65, "tanque_esferico": 1.0,
    "tanque_toroidal": .8, "tanque_conico": .45, "tanque_descarte": .7, "tanque_cabecera": .95, "tanque_hidracina": 1.0, "tanque_xenon": .8, "copv_helio": .65, "botella_nitrogeno": .7}
def _fin(p):
    if p.calcos: p.calcos.parent = p.o  # en el .blend se mueven juntos
    if p.largo: p.x = {**p.x, "kmin": KMIN.get(p.n.split("__")[0], .3)}
    return p

def armado(p, todas):
    """Conjunto con sus partes moviles puestas en los enganches (para las hojas)."""
    G = [p]
    for q in todas:
        if q.n.startswith(p.n + "__") and q is not p:
            s = q.n.split("__")[1]
            for e in p.e:
                if e[0].rstrip("0123456789") == s or (s == "campana" and e[0] == "pivote"): r = e[2].to_euler() if len(e) > 2 and e[2] is not None else (0, 0, 0); G.append((q, tuple(e[1]), tuple(r)))
            if s == "agua": G.append((q, (0, 0, 0), (0, 0, 0)))
    return (p.n, G)
def construir(ids):
    L = []
    for i in ids: r = REG[i](i); L += list(r) if isinstance(r, (list, tuple)) else [r]
    return L
def _horno(dd):
    """Oclusion guardada en disco (por geometria): permite hornear un paquete grande en varias corridas cortas."""
    real = ib.hornear_ao
    def f(o, dist, muestras=48, suelo=False):
        me = o.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); k = hashlib.md5(np.round(co, 5).tobytes() + repr((len(me.loops), round(dist, 6), muestras, bool(suelo))).encode()).hexdigest(); arch = os.path.join(dd, k + ".npy")
        if os.path.exists(arch): a = np.load(arch); ca = me.color_attributes.get("AO") or me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); ca.data.foreach_set("color", a); return a.reshape(-1, 4)[:, 0]
        real(o, dist, muestras, suelo); a = np.empty(len(me.loops) * 4, np.float32); me.color_attributes["AO"].data.foreach_get("color", a); np.save(arch, a); return a.reshape(-1, 4)[:, 0]
    return f
def principal(paquete, orden):
    ar = sys.argv[1:]; faltan = [i for i in orden if i not in REG]
    if faltan: print("SIN MODELAR:", faltan)
    if ar and ar[0] == "ver":
        limpiar(); dd = os.environ.get("SALIDA", tempfile.gettempdir()); ids = [i for i in (ar[1:] or orden) if i in REG]; L = construir(ids); g = lambda n, d: float(os.environ.get(n, d))
        for p in L: print(f"  {p.n:34s} {tri(p):6d} tri  calcos {len(p.calcos.data.polygons) if p.calcos else 0:3d}  enganches {[e[0] for e in p.e]}")
        nom = os.environ.get("NOMBRE", ids[0] if len(ids) == 1 else paquete); el = [armado(p, L) for p in L if "__" not in p.n] + ([p for p in L if "__" in p.n] if os.environ.get("PARTES") else [])
        if len(el) == 1:
            ob = []
            for q in el[0][1]:
                q = q if isinstance(q, tuple) else (q, (0, 0, 0)); c = unir([copia(w) for w in (q[0].o, q[0].calcos) if w]); c.parent = None; c.data.transform(Matrix.Translation(q[1]) @ (Euler(q[2]).to_matrix().to_4x4() if len(q) > 2 else Matrix())); ob.append(c)
            cc = os.environ.get("CENTRO"); vista_previa(ob, f"{dd}/{nom}.jpg", dist=g("DIST", 1.5), az=g("AZ", 40), el=g("EL", 18), muestras=int(g("MUESTRAS", 16)), res=(int(g("CELDA", 900)),) * 2, centro=[float(v) for v in cc.split(",")] if cc else None)
        else: hoja(el, f"{dd}/{nom}.jpg", cols=int(g("COLS", min(4, len(el)))), celda=int(g("CELDA", 300)), muestras=int(g("MUESTRAS", 12)), az=-g("AZ", 40), el=g("EL", 16))
        print("ok", f"{dd}/{nom}.jpg"); return
    limpiar(); L = construir([i for i in orden if i in REG]); print(len(L), "mallas,", sum(tri(p) for p in L), "tri", flush=True); dd = os.environ.get("AO_DIR"); ho = os.environ.get("HORNO")
    if dd: os.makedirs(dd, exist_ok=True); ib.hornear_ao = _horno(dd)
    if dd and ho:  # HORNO=1/3: hornea esa parte y la guarda en AO_DIR; despues se exporta sin HORNO y no vuelve a hornear
        i, n = map(int, ho.split("/")); t = tot = 0; todo = sum(tri(p) for p in L)
        for p in L:
            if int(tot * n / todo) == i - 1 and p.ao > 0: p.o.data.validate(clean_customdata=False); ib.hornear_ao(p.o, p.ao, 48, False); t += 1
            tot += tri(p)
        print(f"horno {ho}: {t} mallas"); return
    exportar(paquete, L, blend=paquete)

# =============================================================== AGUA Y PATIO
# --- botellas: cuello hacia abajo, boca en z=0, base de cinco patas en z=L
BOT = {  # material, curva del hombro (p1, p2, z fin), anillos del cuerpo [(z, dr)], z y alto de la base, etiqueta (z0, z1), estrias (z0, z1, n, amplitud, giro)
    "botella_500": dict(m="pet", h=((.0136, .036), (.0315, .040), .083), c=[(.088, 0), (.0895, -.0012), (.092, -.0012), (.0935, 0), (.096, -.0009), (.1335, -.0009), (.136, 0), (.1385, -.0014), (.1415, -.0014), (.144, 0), (.150, -.0026), (.158, -.0034), (.166, -.0026), (.172, 0)], b=.177, e=(.0975, .132), f=(.150, .167, 15, .0010, 0), golpes=[(2.3, .158, .010, .0016, .7)]),
    "botella_1500": dict(m="pet_azul", h=((.0136, .040), (.0425, .052), .140), c=[(.146, 0), (.148, -.0015), (.152, -.0015), (.154, 0), (.157, -.0011), (.2125, -.0011), (.215, 0), (.219, -.0022), (.223, 0), (.2275, -.0022), (.232, 0), (.2365, -.0022), (.241, 0), (.2455, -.0022), (.250, 0), (.2545, -.0022), (.259, 0), (.270, 0)], b=.277, e=(.1585, .211), f=(.060, .138, 12, .0011, 5), golpes=[(1.1, .118, .020, .0022, .6), (3.9, .266, .013, .0018, .7)]),
    "botella_2000": dict(m="pet", h=((.0136, .040), (.0530, .050), .118), c=[(.1215, 0), (.1235, -.0018), (.127, -.0018), (.129, 0), (.132, -.0012), (.2235, -.0012), (.2265, 0), (.229, -.0017), (.232, -.0017), (.234, 0), (.246, 0), (.256, 0), (.266, 0)], b=.272, e=(.1335, .222), f=None, golpes=[(.35, .250, .019, .0028, .6), (2.75, .098, .018, .0022, .7)]),
    "botella_3000": dict(m="pet_verde", h=((.0136, .042), (.0600, .056), .132), c=[(.137, 0), (.1395, -.002), (.144, -.002), (.1465, 0), (.150, -.0013), (.2495, -.0013), (.253, 0), (.256, -.002), (.260, -.002), (.263, 0), (.276, -.0030), (.286, -.0036), (.296, -.0030), (.306, 0)], b=.312, e=(.1515, .248), f=(.268, .304, 20, .0012, 0), golpes=[(1.9, .118, .022, .0026, .7), (4.6, .285, .018, .0024, .6)]),
}
_PIE = [(1, 0), (1, .22), (.992, .45), (.965, .67), (.905, .86), (.815, .97), (.70, 1.0), (.56, .965), (.40, .885), (.20, .815), (0, .80)]
def _cuerpo(id, e, lados, paso=1):
    """Filas (r, z por columna) del cuerpo desde el cuello hasta el centro de la base, corridas 'e' hacia adentro."""
    b = BOT[id]; D, L = medidas(id); R = D / 2; p1, p2, zh = b["h"]; H = bez((.0130, .0226), p1, p2, (R, zh), 13); P = [(max(r - max(e, (.00215 if e else 0) * (1 - i / 4)), .003), z) for i, (r, z) in enumerate(H)] + [(R + d - e, z) for z, d in b["c"]]
    if paso > 1: P = P[:5] + P[5:-1:paso] + P[-1:]
    F = []; zb = b["b"]; hb = L - zb
    for r, z in P:
        f = []
        for k in range(lados):
            a = TAU * k / lados; q = r
            if b["f"] and b["f"][0] <= z <= b["f"][1]: z0, z1, n, am, gi = b["f"]; q -= am * (.5 - .5 * math.cos(n * a + gi * (z - z0) / (z1 - z0))) * math.sin(pi * (z - z0) / (z1 - z0)) ** .5
            f.append((q * math.cos(a), q * math.sin(a), z))
        F.append(f)
    for i, (pr, pz_) in enumerate(_PIE):
        t = i / (len(_PIE) - 1); vr, vz = math.cos(t * pi / 2), .80 * math.sin(t * pi / 2); f = []
        for k in range(lados):
            a = TAU * k / lados; w = suave01((math.cos(5 * a) + .80) / 1.25); r = (vr + (pr - vr) * w) * (R - e); z = zb + (vz + (pz_ - vz) * w) * hb - e * t; f.append((r * math.cos(a), r * math.sin(a), z) if i < len(_PIE) - 1 else (0, 0, zb + .80 * hb - e))
        F.append(f)
    return F
def _cuello(m):
    ext = [(.01085, .0012), (.0113, 0), (.0120, 0), (.0125, .0007), (.0125, .0120), (.0141, .0126), (.0141, .0138), (.0127, .0145), (.0127, .0161), (.0163, .0165), (.0165, .0172), (.0163, .0183), (.0133, .0190), (.0130, .0226)]
    return [rev(ext, m, 36, suave=35), rosca(.0124, .0032, .0027, 2.1, .0014, m, 24), rev([(.01085, .0226), (.01085, .0012)], m, 24)]
def _etiqueta(R, z0, z1, a0=-.45, levanta=.004, m="etiqueta"):
    """Faja de papel con solape y una punta despegada; por dentro es blanca."""
    n = 44; tot = TAU + .22; F, G = [], []; h = z1 - z0
    for j in range(5):
        f = []; g = []
        for i in range(n + 1):
            a = a0 + tot * i / n; q = R + .00035 * suave01((i - n + 3) / 2); t = j / 4; k = suave01((i - (n - 3.2)) / 3.2) * suave01((t - .45) / .55); q += levanta * k * k; z = z0 + h * t - .003 * k * k; f.append((q * math.cos(a), q * math.sin(a), z)); g.append(((q - .0001) * math.cos(a), (q - .0001) * math.sin(a), z))
        F.append(f); G.append(g)
    return [sup(F, m), sup(G, "plastico_blanco", alreves=True)]
def _agua(id, e=.0011):
    F = _cuerpo(id, e, 30, 2); c = [(math.cos(TAU * k / 30), math.sin(TAU * k / 30)) for k in range(30)]
    return sub(id + "__agua", [sup([[(0, 0, .0006)] * 30, [(.0101 * x, .0101 * y, .0006) for x, y in c]] + F, "agua_tanque", cerrar=True, suave=60)], ao=0, lods=(.4,))
CALC_BOT = {"botella_500": lambda R: [cal("peg_estrella", R - .0002, .9, .1147, .026, .12), cal("barras", R - .0002, 3.6, .113, .013), cal("cinta_3", R + .0002, 1.3, .1885, .0095, -.05)],
            "botella_1500": lambda R: [cal("peg_planeta", R - .0004, .85, .185, .040, -.1), cal("barras", R - .0004, 3.4, .176, .018), cal("cinta_2", R + .0004, .5, .2712, .0125, .03), cal("marcador_3", R - .0004, 2.0, .168, .010, .06)],
            "botella_2000": lambda R: [cal("peg_rayo", R - .0005, .72, .180, .066, .15), cal("barras", R - .0005, 3.3, .160, .022), cal("cinta_2", R + .0004, .75, .2525, .016, -.04), cal("peg_espacio", R - .0005, 1.72, .200, .0125, .05)],
            "botella_3000": lambda R: [cal("peg_calavera", R - .0006, .8, .203, .070, -.08), cal("cinta_5", R + .0004, 1.35, .3080, .024, .06), cal("barras", R - .0006, 3.3, .180, .024), cal("peg_cuadros", R - .0006, 1.95, .176, .026)]}
@pieza("botella_500", "botella_1500", "botella_2000", "botella_3000")
def botella(id):
    b = BOT[id]; D, L = medidas(id); R = D / 2; ext = sup(_cuerpo(id, 0, 50), b["m"], cerrar=True, suave=55); inn = sup(_cuerpo(id, .0006, 30, 2), b["m"], cerrar=True, suave=55, alreves=True); abollar(ext, b["golpes"]); abollar(inn, b["golpes"])
    O = [ext, inn] + _cuello(b["m"]) + _etiqueta(R - .0004, *b["e"]) + CALC_BOT[id](R)
    q = clavos([(V3((0, 0, L - .20 * (L - b["b"]))), V3((0, 0, 1)))], .0028, .0012, b["m"], "tapa"); O.append(q)
    return [pz(id, O, ao=.03), _agua(id)]
BOT["botella_fibra"] = dict(BOT["botella_2000"], e=None, golpes=[])
@pieza("botella_fibra")
def botella_fibra(id):
    D, L = medidas(id); R = D / 2; dd = BOT[id]; dd["b"] = .270; az = azar(id); F = _cuerpo(id, 0, 50); H = bez((.0130, .0226), (.0136, .040), (.0530, .050), (R, .118), 13)
    k = (R - .0022) / R; F = [[(x * (1 if z < .06 else k), y * (1 if z < .06 else k), z) for x, y, z in f] for f in F]; pet = sup(F, "pet", cerrar=True, suave=55); inn = sup(_cuerpo(id, .003, 30, 2), "pet", cerrar=True, suave=55, alreves=True)
    # manga de fibra con resina, desde el hombro hasta la base
    p = [(r + .0004, z) for r, z in H if z > .060]; tubo_f = [(p[0][0] - .0012, p[0][1] - .0015)] + p + [(R, z) for z in (.13, .16, .19, .22, .25, .268)] + [(R - .0012, .2745), (R - .0026, .276)]; fib = rev(tubo_f, "fibra_vidrio", 48, suave=60)
    for v in fib.data.vertices:
        a = math.atan2(v.co.y, v.co.x); q = 1 + (.0005 * math.sin(5 * a + v.co.z * 90) + .0004 * math.sin(9 * a - v.co.z * 140)) / R; v.co.x *= q; v.co.y *= q
        if v.co.z > .272 or v.co.z < .064: v.co.z += .0022 * math.sin(7 * a + 1) + .0016 * math.sin(13 * a)
    O = [pet, inn, fib] + _cuello("pet")
    rh = lambda z: R + .0006 if z > .118 else next((a[0] + (b[0] - a[0]) * (z - a[1]) / (b[1] - a[1]) for a, b in zip(H, H[1:]) if a[1] <= z <= b[1]), R) + .0011
    # mecha enrollada en helices cruzadas y aros de cinta
    for s in (1, -1):
        for j in range(3):
            f = [[], [], [], []]; n = 40
            for i in range(n + 1):
                z = .078 + .186 * i / n; a = s * (1.35 * TAU * i / n) + TAU * j / 3 + (.3 if s < 0 else 0); r = rh(z) + (.0006 if s > 0 else .0010)
                for q, w, dr in ((0, -.0046, -.0009), (1, -.0038, 0), (2, .0038, 0), (3, .0046, -.0009)): f[q].append(((r + dr) * math.cos(a), (r + dr) * math.sin(a), z + w))
            O.append(sup(f, "kevlar", suave=70, alreves=s < 0))
    for z, h, m in ((.0905, .014, "cinta_plata"), (.262, .016, "cinta_plata"), (.2485, .007, "cinta_aislante")): O.append(rev([(rh(z - h / 2) + .0009, z - h / 2), (rh(z - h / 2) + .0021, z - h / 2 + .0004), (rh(z + h / 2) + .0021, z + h / 2 - .0004), (rh(z + h / 2) + .0009, z + h / 2)], m, 48, suave=30))
    O += _etiqueta(R + .0022, .145, .215, 2.2, .003, "etiqueta"); O += [cinta(R + .0022, 1.25, .228, .055, .019, sem=3, giro=.2, e=.0004)]
    for j in range(5): a = az.uniform(0, TAU); z = az.uniform(.1, .13); O.append(tubo("gota", [(rh(z) * math.cos(a), rh(z) * math.sin(a), z + .012), ((rh(z) + .0012) * math.cos(a), (rh(z) + .0012) * math.sin(a), z), (rh(z - .004) * math.cos(a), rh(z - .004) * math.sin(a), z - .005)], [.0006, .0017, .0009], "fibra_vidrio", 6))
    O += [cal("peligro", R + .0024, .75, .186, .026), cal("serie_8", R + .0024, 2.05, .165, .012, .03), cal("cinta_6", R + .0030, 1.3, .2285, .0135, .2), cal("gas_comprimido", R + .0024, 3.3, .182, .034)]
    return [pz(id, O, ao=.03), _agua(id, .0036)]

# --- cosas que se enroscan al cuello
def tapa_estriada(R, z0, z1, m, n=40, ri=.0140, prof=.0006, techo=None):
    """Cuerpo de tapa a rosca con estrias; abierto arriba (abraza la rosca de la botella)."""
    F = []
    for r, z, k in ((R - .0008, z0, 0), (R, z0 + .0007, 1), (R, z1 - .0022, 1), (R + .0003, z1 - .0018, 0), (R + .0003, z1 - .0002, 0), (R - .0004, z1, 0)): F.append([((r - prof * k * (j % 2)) * math.cos(pi * j / n), (r - prof * k * (j % 2)) * math.sin(pi * j / n), z) for j in range(2 * n)])
    return [sup(F, m, cerrar=True, suave=28), rev([(R - .0004, z1), (ri, z1), (ri, z0 + .001)], m, 40), rosca(ri, z0 + (z1 - z0) * .35, .0027, 1.6, -.0011, m, 22)]
@pieza("acople_botella")
def acople_botella(id):
    D, L = medidas(id); R = D / 2; O = tapa_estriada(R, L - .004, L + .0155, "plastico_azul"); z = L - .004
    O += [rev([(0, z), (R - .0008, z)], "plastico_azul", 40), rev([(.0108, .0125), (.0108, z - .006), (.0126, z - .0035), (.0126, z)], "plastico_gris", 32, suave=30),
          rev([(.0095, -.0072), (.0118, -.0072), (.0118, -.0020), (0.0165, -.0020), (.0170, -.0012), (.0170, .0006), (.0165, .0012), (.0108, .0012)], ["laton"] * 2 + ["goma"] * 5, 40, suave=30), rev([(.0070, .004), (.0070, -.0072), (.0095, -.0072)], ["laton", "laton"], 24), rev([(0, .0025), (.0070, .0010)], "hollin", 20), rev([(R - .0016, z + .0012), (.0085, z + .0012)], "plastico_azul", 32), rev([(.0085, z + .0012), (.0080, z + .0004), (0, z + .0004)], "hollin", 20, suave=30),
          torno("tu", [(.0145, .0012), (.0152, .0022), (.0152, .0108), (.0145, .0118), (.0108, .0125)], "plastico_blanco", 6, zonas=[0] * 5, suave=20), rosca(.0106, .0135, .0021, 7.5, .0010, "plastico_gris", 18), rev([(.0110, .0325), (.0121, .0318), (.0124, .034), (.0118, .0405), (.0112, .0412)], "plastico_blanco", 20, suave=70)]
    # teflon asomando, pegamento y una vuelta de cinta
    O += [cinta(.0126, .6, .0475, .046, .0075, "cinta_plata", .0005, nu=12, sem=2, giro=.06), cal("flecha_blanca", R + .0002, .55, L + .006, .0075, pi / 2)]
    for a in (.4, 1.5, 2.9, 4.1, 5.2): O.append(esfera("pg", .0022, "arcilla", (.0121 * math.cos(a), .0121 * math.sin(a), .0128), 8, (1, 1, .6)))
    return pz(id, O, ao=.015)
@pieza("boquilla_217")
def boquilla_217(id):
    D, L = medidas(id); R = D / 2; g = .0217 / 2; O = tapa_estriada(R - .0004, L - .0035, L + .0155, "plastico_verde")
    O += [rev([(g, .0009), (g + .0007, 0), (R - .0006, 0), (R, .0007), (R, .0030), (R - .0007, .0038), (.0140, .0046), (.0137, .0060), (.0137, L - .0085), (.0150, L - .0062), (R - .0016, L - .0036), (R - .0012, L - .0035)], "plastico_blanco", 48, suave=30), rev([(g, L - .001), (g, .0009)], "plastico_blanco", 40), rev([(.0140, L - .001), (g, L - .001)], "goma", 32)]
    O += [toro("or", .0139, .0013, "goma", .0115, 32, 8), toro("or", .0139, .0013, "goma", .0150, 32, 8), rev([(.0137, .0185), (.0141, .0190), (.0141, .0205), (.0137, .0210)], "plastico_blanco", 32)]
    O += [cal("flecha", .0139, .55, .0068, .0030, pi / 2), cinta(R - .0004, 2.6, L + .0045, .022, .0125, sem=5, giro=-.08)]
    return pz(id, O, [("fuego", (0, 0, 0), None, .0217)], ao=.015)
@pieza("boquilla_15")
def boquilla_15(id):
    D, L = medidas(id); R = D / 2; g = .0075; O = tapa_estriada(R - .0002, L - .0035, L + .0155, "plastico_rojo")
    ext = [(g + .0012, 0), (.0108, 0), (.0114, .0006), (.0114, .0052), (.0122, .0060), (.0146, .0225), (.0152, .0262), (.0152, .0330), (R - .0012, L - .0052), (R - .001, L - .0035)]; O.append(rev(ext, "plastico_rojo", 40, suave=30))
    for z in lin(.0088, .0205, 6): r = .0122 + (z - .006) * .1455; O.append(rev([(r - .0002, z - .0008), (r + .0004, z - .0004), (r + .0004, z + .0004), (r - .0001, z + .0008)], "plastico_rojo", 40, suave=60))  # capas de la impresion
    O += [rev([(.0122, L - .001), (.0118, .030), (.0106, .021), (.0088, .012), (g + .0002, .0062)], "plastico_rojo", 36, suave=60), rev([(g + .0002, .0062), (g, .0050), (g, .0014), (g + .0012, 0)], "laton", 36, suave=30), rev([(g + .0012, -.0003), (.0098, -.0003), (.0098, .0008)], "laton", 36, suave=25), rev([(.0140, L - .001), (.0122, L - .001)], "goma", 32), rev([(g + .0002, .0010), (g + .0012, -.0003)], "laton", 36)]
    O += [torno("he", [(.0158, .0262), (.0165, .0268), (.0165, .0322), (.0158, .0330)], "plastico_rojo", 6, zonas=[0] * 4, tapa=(True, True), suave=20)]
    O += [cinta(R, .9, L + .005, .020, .012, "cinta_aislante", sem=1, giro=.05), cal("marcador_4", .0141, .7, .0165, .0042, .05, R2=.0148, z2=.0225)]
    return pz(id, O, [("fuego", (0, 0, 0), None, .015)], ao=.015)
@pieza("boquilla_9")
def boquilla_9(id):
    D, L = medidas(id); R = D / 2; g = .0045; O = tapa_estriada(R - .0002, L - .0035, L + .0155, "plastico_amarillo", 24, prof=.0011)
    O += [rev([(g + .0010, 0), (.0072, 0), (.0080, .0010), (.0080, .0052), (.0068, .0060), (.0068, .0082), (.0080, .0090), (.0080, .0132), (.0062, .0146), (.0062, .0186), (.0086, .0200), (.0086, .0262), (.0100, .0270)], "plastico_gris", 36, suave=30), torno("he", [(.0100, .0270), (.0150, .0270), (.0157, .0277), (.0157, .0372), (.0150, .0380), (.0118, .0380)], "plastico_gris", 6, zonas=[0] * 6, suave=20),
          rev([(.0118, .0380), (.0118, .0432), (R - .0012, L - .0048), (R - .001, L - .0035)], "plastico_gris", 36, suave=30), toro("or", .0070, .0012, "goma", .0071, 28, 8), toro("or", .0121, .0011, "goma_roja", .0392, 28, 8), rev([(.0122, L - .001), (.0112, .046), (.0060, .034), (g, .028), (g, .0010), (g + .0010, 0)], "hollin", 30, suave=60), rev([(.0140, L - .001), (.0122, L - .001)], "goma", 32)]
    # suncho de alambre y resto de teflon
    O += [rev([(.0117, .0402), (.0126, .0400), (.0129, .0425), (.0119, .0436)], "plastico_blanco", 18, suave=80), toro("al", .0091, .00055, "acero", .0221, 24, 5), toro("al", .0091, .00055, "acero", .0236, 24, 5), tubo("al", [(.0091, 0, .0229), (.0118, .0006, .0231), (.0128, .0004, .0221)], .0006, "acero", 5), cal("flecha_blanca", R + .0001, .6, L + .006, .008, pi / 2)]
    return pz(id, O, [("fuego", (0, 0, 0), None, .009)], ao=.015)

# --- aletas (raiz en x=0 centrada en z=0, envergadura hacia +X, espesor en Y)
def contorno_aleta(id):
    """Trapecio: raiz L, punta L*punta, flecha = tangente del angulo del borde de ataque."""
    D, L = medidas(id); x = pieza_cat(id)["x"]; a = L / 2 - x["flecha"] * D; return D, L, x["esp"], [(0, -L / 2), (D, a - L * x["punta"]), (D, a), (0, L / 2)]
def za(L): return lambda x, y, z: min(1.0, max(0.0, z / L + .5))
def corte(cont, z):
    """x maximo de la aleta a la altura z (cuerdas horizontales)."""
    (x0, zb), (xp, za0), (_, zc), (_, zt) = cont
    if z > zc: return xp * (zt - z) / (zt - zc) if zt > zc else xp
    if z < za0: return xp * (z - zb) / (za0 - zb) if za0 > zb else xp
    return xp
def _hoja(cont, y, e, m, zf, dibujo=None):
    """Lamina plana de espesor e centrada en y con el contorno dado."""
    o = placa("h", dibujo or cont, e, m, "XZ"); o.data.transform(Matrix.Translation((0, y, 0))); o.data.update(); zona(o, zf); return o
def cinta_raiz(L, t, z0, z1, ala, pie, m, e, Rf, zf, lado, sem=0):
    """Tira de cinta que une la aleta con la botella: sube 'ala' por la cara y dobla 'pie' sobre un cilindro de radio Rf."""
    q = random.Random(sem); s = lado; caida = lambda y: Rf - math.sqrt(max(0, Rf * Rf - y * y)); P = [(ala, s * (t / 2 + e)), (ala * .5, s * (t / 2 + e * 1.4)), (.0022, s * (t / 2 + e * 1.3)), (.0008 + e, s * (t / 2 + .0012 + e)), (e - caida(t / 2 + pie * .5), s * (t / 2 + pie * .5)), (e - caida(t / 2 + pie), s * (t / 2 + pie))]
    n = 3; F = []
    for i in range(n): z = mezcla(z0, z1, i / (n - 1)); F.append([(x + (q.uniform(-.0012, .0012) if k in (0, len(P) - 1) else 0) + (e * .5 if i == 1 else 0), y, z + (q.uniform(-.0008, .0008) if i != 1 else 0)) for k, (x, y) in enumerate(P)])
    o = sup(F, m, suave=70, alreves=s < 0); zona(o, zf); g = [[(x - e * .9, y - s * e * .9, z) for x, y, z in f] for f in F]; b = sup(g, m, suave=70, alreves=s > 0); zona(b, zf); return unir([o, b])
@pieza("aleta_carton")
def aleta_carton(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); e = .00045; az = azar(id); golpe = [(0, -L / 2), (D * .55, C[1][1] * .55 + C[0][1] * .45), (D - .004, C[1][1] - .0004), (D, C[1][1] + .006), (D - .0008, C[2][1] - .010), (D - .0052, C[2][1] + .0022), (D * .5, mezcla(C[3][1], C[2][1], .5)), (0, L / 2)]
    # dos caras lisas con la punta machucada y la onda en el medio, visible en todos los cantos
    caras = [placa("h", golpe, e, "carton_pintado", "XZ") for _ in range(2)]
    for s, o in zip((1, -1), caras):
        o.data.transform(Matrix.Translation((0, s * (t / 2 - e / 2), 0)))
        for v in o.data.vertices:
            k = max(0, 1 - math.hypot(v.co.x - D, v.co.z - C[2][1]) / .012); v.co.y -= s * .0009 * k
        o.data.update(); zona(o, zf)
        dentro = [f.index for f in o.data.polygons if abs(f.normal.y) < .5 or f.normal.y * s < 0]; o.data.materials.append(mat("carton"))
        for f in dentro: o.data.polygons[f].material_index = 1
    A = t / 2 - e; n = int(L / .0074) * 6; F = [[], [], [], []]
    for i in range(n + 1):
        z = -L / 2 + L * i / n; y = A * math.sin(TAU * i / 6) * .96; xm = max(.0005, corte(C, z) - .0010); F[0].append((0, y, z)); F[1].append((xm, y, z)); 
    o1 = sup([F[0], F[1]], "carton", suave=70); o2 = sup([F[0], F[1]], "carton", suave=70, alreves=True); zona(o1, zf); zona(o2, zf); O = caras + [o1, o2]
    for i, (z0, z1) in enumerate(((-.062, -.030), (-.012, .016), (.034, .062))):
        for s in (1, -1): O.append(cinta_raiz(L, t, z0 + az.uniform(-.002, .002), z1 + az.uniform(-.002, .002), .019 + az.uniform(-.003, .004), .014, "cinta_plata", .0003, .054, zf, s, i * 2 + (s > 0)))
    # doblez marcado y calcomanias
    O += [calp("peg_estrella", (.058, -t / 2, -.012), (0, -1, 0), .034, .2, .42), calp("marcador_1", (.056, t / 2, -.006), (0, 1, 0), .010, .5, .5), calp("cinta_plata_0", (.080, -t / 2 - .0001, C[1][1] + .020), (0, -1, 0), .016, .9, za(L))]
    q = sup([[(.030, -t / 2 - .0001, -.060), (.0312, -t / 2 - .00035, -.060), (.0324, -t / 2 - .0001, -.060)], [(.064, -t / 2 - .0001, -.034), (.065, -t / 2 - .00035, -.035), (.066, -t / 2 - .0001, -.036)]], "carton", suave=80, alreves=False); zona(q, zf); O.append(q)
    return pz(id, O, ao=.02)
@pieza("aleta_coroplast")
def aleta_coroplast(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); e = .0005; O = []
    for s in (1, -1): o = placa("h", C, e, "librea_mate", "XZ"); o.data.transform(Matrix.Translation((0, s * (t / 2 - e / 2), 0))); o.data.update(); zona(o, zf); O.append(o)
    n = int(L / .0046); vs, fs = [], []
    for i in range(n + 1):  # tabiques del plastico corrugado, a lo largo de la envergadura
        z = -L / 2 + L * i / n; xm = max(.001, corte(C, min(L / 2 - .0008, max(-L / 2 + .0008, z))) - .0004); b = len(vs); w = .00022; h = t / 2 - e
        vs += [(x, y, z + dz) for dz in (-w, w) for x, y in ((0, -h), (xm, -h), (xm, h), (0, h))]; fs += [(b, b + 1, b + 2, b + 3), (b + 7, b + 6, b + 5, b + 4), (b + 1, b + 5, b + 6, b + 2)]
    o = obj("ta", vs, fs, "librea_mate"); zona(o, zf); O.append(o)
    for i, (z0, z1, m) in enumerate(((-.058, -.034, "cinta_aislante"), (-.010, .014, "cinta_aislante"), (.034, .060, "cinta_plata"))):
        for s in (1, -1): O.append(cinta_raiz(L, t, z0, z1, .017, .013, m, .00028, .054, zf, s, 40 + i * 2 + (s > 0)))
    # precintos plasticos que atraviesan la aleta
    for z in (-.022, .024): O += [Zc(tubo("pr", [(.0022, 0 - t / 2 - .0009, z), (.0105, -t / 2 - .0009, z), (.0118, 0, z), (.0105, t / 2 + .0009, z), (.0022, t / 2 + .0009, z)], .0010, "plastico_negro", 6, .002, seg=3), z / L + .5), Zc(caja("ca", (.0038, .003, .0046), "plastico_negro", (.006, -t / 2 - .0021, z), .0006, 1), z / L + .5)]
    ta = clavos([(V3((x, -t / 2, z)), V3((0, -1, 0)), z / L + .5) for x, z in ((.084, -.038), (.084, -.012))], .0021, .0010, "acero", "rem", lados=8); O += [ta, calp("peg_turbo", (.057, -t / 2, .004), (0, -1, 0), .018, -.12, .53), calp("num_7", (.056, t / 2, .000), (0, 1, 0), .036, 0, .5), calp("rasponazo_1", (.072, -t / 2, -.040), (0, -1, 0), .014, .4, za(L))]
    return pz(id, O, ao=.02)
def perfil_aleta(id, sec, nx, m, x0=0.0, redondeo=0.0, suave=35):
    """Aleta maciza por secciones: sec(c, x) -> lista cerrada de (d desde el borde de ataque hacia abajo, y) para la cuerda c."""
    D, L, t, C = contorno_aleta(id); F = []
    for x in ([x0] if x0 < 0 else []) + lin(0, D, nx + 1):
        q = max(0, x) / D; le = mezcla(C[3][1], C[2][1], q); te = mezcla(C[0][1], C[1][1], q); F.append([(x, y, le - d) for d, y in sec(le - te, max(0, x))])
    k = len(F[0]); G = [[F[i][j] for i in range(len(F))] for j in range(k)] + [[F[i][0] for i in range(len(F))]]
    o = sup(G, m, suave=suave); arreglar_normales(o)
    me = o.data; vs = [v.co.copy() for v in me.vertices]; pt = [f for f in F[-1]]; tapa = obj("tp", pt, [tuple(range(k))], m if isinstance(m, str) else m[0], suave=suave); arreglar_normales(tapa)
    if tapa.data.polygons[0].normal.x < 0: tapa.data.flip_normals()
    zona(o, za(L)); zona(tapa, za(L)); return [o, tapa]
def naca(t, n=9):
    """Medio perfil simetrico; devuelve sec() con espesor maximo t y borde de fuga fino."""
    def s(c, x):
        X = [.5 - .5 * math.cos(pi * i / n) for i in range(n + 1)]; Y = [5 * (.2969 * math.sqrt(q) - .126 * q - .3516 * q * q + .2843 * q ** 3 - .1015 * q ** 4) * t + .0004 * q for q in X]; return [(q * c, y) for q, y in zip(X, Y)] + [(q * c, -y) for q, y in list(zip(X, Y))[::-1][:-1]]
    return s
@pieza("aleta_impresa")
def aleta_impresa(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); n = 34; sec = naca(t * 1.55, 7); F = []
    for i in range(2 * n + 1):  # capas de impresion apenas marcadas a lo largo de la envergadura
        x = D * i / (2 * n); q = x / D; le = mezcla(C[3][1], C[2][1], q); te = mezcla(C[0][1], C[1][1], q); k = 1.0 + (.06 if i % 2 else 0) + 1.6 * max(0, 1 - x / .012) ** 2.2; F.append([(x, y * k, le - d) for d, y in sec(le - te, x)])
    k = len(F[0]); G = [[F[i][j] for i in range(len(F))] for j in range(k)] + [[F[i][0] for i in range(len(F))]]; o = sup(G, "librea_mate", suave=22); arreglar_normales(o); zona(o, zf); tp = obj("tp", F[-1], [tuple(range(k))], "librea_mate"); 
    if tp.data.polygons[0].normal.x < 0: tp.data.flip_normals()
    zona(tp, zf); O = [o, tp]
    # zapata curva para la botella, con ranuras para precintos
    Rf = .054; an = .036; F = []
    for z, kk in ((-L / 2 - .004, .5), (-L / 2 - .002, .92), (-L / 2 + .004, 1), (L / 2 - .004, 1), (L / 2 + .002, .92), (L / 2 + .004, .5)):
        f = []
        for i in range(13): s = -an / 2 * kk + an * kk * i / 12; f.append((Rf * math.cos(s / Rf) - Rf + .0026 * (1 - .75 * abs(2 * i / 12 - 1) ** 3), Rf * math.sin(s / Rf), z))
        F.append(f)
    za2 = sup(F, "plastico_naranja", suave=50); F2 = [[(x - .0036, y, z) for x, y, z in f] for f in F]; b = sup(F2, "plastico_naranja", alreves=True); O += [za2, b]
    O.append(sup([[p for p in F[0]], [p for p in F2[0]]][::-1], "plastico_naranja")); O.append(sup([F2[-1], F[-1]][::-1], "plastico_naranja"))
    for z in (-.038, 0.036): O += [chapa(lambda q: Rf + .0022, 0, z, an * .92, .0052, .0011, "plastico_negro", 0, 10, 1, hundir=.001), caja("hb", (.0042, .0050, .0076), "plastico_negro", (Rf + .0030, -.0105, z), .0006, 1)]; mover(O[-2:], (-Rf, 0, 0))
    for q in O[2:]: zona(q, zf)
    O += [calp("peg_llama", (.050, -.0031, -.012), (.0, -1, 0), .034, .1, .42), calp("saltado_1", (.030, .0036, -.02), (0, 1, 0), .03, 0, za(L)), cinta_raiz(L, t * 2.0, -.016, .012, .016, .012, "cinta_plata", .00035, .058, zf, 1, 9)]
    return pz(id, O, ao=.02)

# --- puntas y cargas del cohete de agua
def manga(R, z0, z1, m="cinta_plata", e=.0011, zn=0.0, lados=48):
    """Faja que baja por fuera de la pieza de abajo y tapa la union."""
    return rev([(R + e * .2, z0), (R + e, z0 + e * .6), (R + e, z1 - e * .6), (R, z1)], m, lados, zn, 30)
@pieza("cono_papel")
def cono_papel(id):
    D, L = medidas(id); R = D / 2; n = 48; rp = .0016; tot = TAU + .42; F = [[], [], [], [], []]; G = [[] for _ in F]; T = (0, .02, .35, .7, 1.0)
    for j, t in enumerate(T):  # papel enrollado: la solapa queda por fuera
        for i in range(n + 1):
            a = .5 + tot * i / n; k = suave01((i - (n - 5)) / 1.4) * .0009 + .0007 * suave01((i - (n - .8)) / .8); r = R * (1 - t) + rp * t + k * (1 - .5 * t); q = .0006 * math.sin(a * 3 + t * 9) * (1 - t) * (0 if j == 0 else 1); F[j].append(((r + q) * math.cos(a), (r + q) * math.sin(a), L * t)); G[j].append(((r + q - .0006) * math.cos(a), (r + q - .0006) * math.sin(a), L * t))
    zl = lambda z: z / L; O = [sup(F, "papel", zl, suave=60), sup(G, "papel", zl, suave=60, alreves=True)]
    c = [[F[j][n], F[j][n]] for j in range(5)]; O.append(sup([[tuple(V3(G[j][n]) * 1), F[j][n]] for j in range(5)], "papel", zl))
    rf = lambda z: R * (1 - z / L) + rp * z / L + .0004; am = lambda i: .5 + tot * i / n
    O += [manga(R, -.020, .011, "cinta_plata"), cinta(lambda z: rf(z) + .0012, am(n) - .05, .062, .034, .013, "cinta_plata", .0003, zl(.062), .1, sem=4), cinta(lambda z: rf(z) + .0012, am(n) - .05, .110, .026, .011, "cinta_plata", .0003, zl(.110), -.15, sem=6), rev([(.0062, L - .017), (.0066, L - .0165), (.0030, L - .001), (.0010, L + .0004), (0, L + .0006)], "cinta_plata", 16, 1.0, 50)]
    # doblez en la punta y manchas
    O += [cal("peg_sonrisa", rf(.050), 1.15, .050, .042, -.1, zl, R2=rf(.09), z2=.09), cal("cinta_0", rf(.040) + .001, 3.7, .040, .017, .12, zl, R2=rf(.08), z2=.08), cal("humedad_0", rf(.022), 5.2, .024, .036, 0, zl, R2=rf(.06), z2=.06)]
    p = pz(id, O, ao=.03)
    for v in p.o.data.vertices:  # la punta quedo apenas torcida
        k = max(0, (v.co.z - L * .8) / (L * .2)); v.co.x += .0035 * k * k; v.co.y += .0014 * k * k
    return p
@pieza("punta_tenis")
def punta_tenis(id):
    D, L = medidas(id); R = D / 2; rb = .0335; zc = L - rb; O = []; n = 40
    H = bez((R - .0008, .004), (R - .0008, .034), (.042, .044), (.0305, .066), 12); O += [rev([(R - .0008, -.0005)] + H + [(.0312, .0668), (.0300, .0672)], "pet_verde", 48, suave=60), rev([(r - .0007, z) for r, z in [(R - .0008, -.0005)] + H][::-1], "pet_verde", 32, suave=60)]
    # nervaduras del hombro de la botella
    for a in range(8): O.append(tubo("ne", [((r + .0003) * math.cos(TAU * a / 8), (r + .0003) * math.sin(TAU * a / 8), z) for r, z in H[2:10:2]], .0011, "pet_verde", 5))
    O.append(esfera("b", rb, "tenis", (0, 0, zc), 32)); P = []; A = rb * .60; B = rb - A; Cc = 2 * math.sqrt(A * B)
    for i in range(72): t = TAU * i / 72; P.append(V3((A * math.cos(t) + B * math.cos(3 * t), A * math.sin(t) - B * math.sin(3 * t), Cc * math.sin(2 * t))))
    M = Matrix.Rotation(.5, 3, "X") @ Matrix.Rotation(.4, 3, "Y"); O.append(tubo("co", [M @ p * 1.002 + V3((0, 0, zc)) for p in P], .0011, "plastico_blanco", 6, cerrado=True))
    # cinta que sujeta la pelota: cuatro tiras cruzadas y aro
    for k in range(4):
        a = TAU * k / 4 + .25; F = [[], [], []]
        for r, z in [(.047, .032), (.0405, .046), (.0330, .0600), (.0322, .0700), (.0338, .0790), (.0342, .0880), (.0326, .0970)]:
            for j, w in enumerate((-.0085, 0, .0085)): F[j].append(((r + .0006) * math.cos(a + w / r), (r + .0006) * math.sin(a + w / r), z))
        O.append(sup([[F[j][i] for j in range(3)] for i in range(len(F[0]))], "cinta_plata", suave=70))
    O += [manga(.0318, .0600, .0715, "cinta_plata", .0012, lados=40), manga(R - .0006, -.020, .010, "cinta_plata")]
    O += [cal("cinta_5", R - .0002, .72, .0215, .021, -.05, sep=.0006), cal("rasponazo_0", R + .0006, 2.2, -.004, .012, .1)]
    return pz(id, O, ao=.03)
@pieza("cono_botella")
def cono_botella(id):
    D, L = medidas(id); R = D / 2; zt = L - .0225; H = [(r, L - z) for r, z in bez((.0130, .0226), (.0136, .040), (.0535, .046), (R - .0006, .108), 14)][::-1]; ext = [(R - .0006, 0), (R - .0006, .010)] + H; n = 48
    F = [[((r - (.0009 * (.5 - .5 * math.cos(12 * TAU * k / n)) if .02 < z < .085 else 0)) * math.cos(TAU * k / n), (r - (.0009 * (.5 - .5 * math.cos(12 * TAU * k / n)) if .02 < z < .085 else 0)) * math.sin(TAU * k / n), z) for k in range(n)] for r, z in ext]
    o = sup(F, "pet_azul", cerrar=True, suave=60); abollar(o, [(2.5, .040, .020, .003, .7), (5.0, .055, .016, .002, .6)]); O = [o, rev([(r - .0007, z) for r, z in ext][::-1], "pet_azul", 32, suave=60)]
    ne = [(r, L - z) for r, z in [(.0133, .0190), (.0163, .0183), (.0165, .0172), (.0163, .0165), (.0130, .0161)]]; O += [rev([(.0130, L - .0226)] + ne, "pet_azul", 36, suave=35), rev([(.0142, L - .0158), (.0150, L - .0157), (.0150, L - .0140), (.0142, L - .0139)], "plastico_rojo", 36, suave=30)]
    t = tapa_estriada(.0152, 0, .0138, "plastico_rojo", 36); 
    for q in t[1:]: quitar(q)
    t = t[0]; t.data.transform(Matrix.Translation((0, 0, L)) @ Matrix.Rotation(pi, 4, "X")); t.data.update(); O += [t, rev([(.0145, L - .0001), (.0120, L), (0, L)], "plastico_rojo", 36, suave=30)]
    O += [manga(R - .0006, -.022, .012, "cinta_plata"), cinta(lambda z: R + .0002, 1.7, .017, .060, .018, "cinta_plata", .0004, sem=7, giro=.35), cal("peg_calavera", R - .0008, .62, .033, .036, .1, R2=.0475, z2=.062), cal("marcador_4", R + .0009, 2.2, -.004, .009), cal("rasponazo_0", R - .0004, 4.0, .03, .02, .4)]
    return pz(id, O, ao=.03)
@pieza("lastre_arcilla")
def lastre_arcilla(id):
    D, L = medidas(id); R = D / 2; az = azar(id); n = 40; hue = [(az.uniform(0, TAU), az.uniform(.2, .75) * R, az.uniform(.006, .010), az.uniform(.0018, .0042)) for _ in range(9)]; F = []
    for r, z in [(0, 0), (.6, 0), (.90, .0004), (.985, .003), (1.0, .0075), (.99, .0125), (.95, .0165), (.86, .0190), (.70, .0198), (.52, .0200), (.35, .0198), (.18, .0200), (0, .0200)]:
        f = []
        for k in range(n):
            a = TAU * k / n; q = 1 + (.030 * math.sin(3 * a + 1) + .022 * math.sin(5 * a + 2) + .012 * math.sin(11 * a)) * (1 if r > .3 else r / .3) - .030; x, y = R * r * q * math.cos(a), R * r * q * math.sin(a); zz = z
            if z > .017:
                for b, rb, rr, p in hue: d = math.hypot(x - rb * math.cos(b), y - rb * math.sin(b)) / rr; zz -= p * max(0, 1 - d * d)
            f.append((x, y, zz))
        if r == 0: f = [(0, 0, z)] * n
        F.append(f)
    o = sup(F, "arcilla", cerrar=True, suave=60); uv_plana(o); uv_flancos(o, R); zl = lambda z: z / L; O = [Zf(o, zl)]
    # bolitas y chorizos amasados encima, dos bulones metidos como peso extra
    for a, r, s in ((.8, .020, .006), (2.7, .018, .0052), (4.4, .021, .0056)): O.append(Zc(esfera("b", s, "arcilla", (r * math.cos(a), r * math.sin(a), .0182), 12, (1.2, 1, .5)), .95))
    O.append(Zf(tubo("ch", [(R * .82 * math.cos(a), R * .82 * math.sin(a), .0165 + .0012 * math.sin(3 * a)) for a in lin(3.4, 5.6, 9)], [.002] + [.0034] * 7 + [.0018], "arcilla", 8), zl))
    O += [Zc(clavos([(V3((.006, -.004, .0175)), V3((.15, .1, 1))), (V3((-.012, .011, .0178)), V3((-.2, .1, 1)))], .0052, .0040, "galvanizado", "hex", otro="oxidado", cada=[1]), .95), Zc(tubo("hi", [(.0, .024, .019), (.006, .030, .021), (.016, .031, .0195), (.024, .026, .017), (.031, .018, .010)], .0006, "cuerda", 5, .004), .8)]
    return pz(id, O, ao=.02, casco=None)

def bolsa_plegada(R, z0, z1, m, sem, n=40, pli=9, copete=.35):
    """Bulto de tela o plastico plegado que asoma por arriba: pliegues radiales irregulares."""
    az = random.Random(sem); fa = [az.uniform(0, TAU) for _ in range(6)]; H = z1 - z0; F = []; rows = [(0, .0), (.93, .02), (.97, .2), (.96, .45), (.98, .62), (.95, .74), (.88, .84), (.74, .92), (.55, .97), (.34, 1.0), (.16, .985), (0, .95)]
    for i, (r, t) in enumerate(rows):
        f = []; w = suave01((t - .45) / .4)
        for k in range(n):
            a = TAU * k / n; q = abs(math.sin(a * pli / 2 + fa[0] + 1.1 * math.sin(2 * a + fa[1]))); d = 1 - w * (.20 * (1 - q) + .06 * math.sin(3 * a + fa[2] + t * 3)); z = z0 + H * t + w * H * (.10 * q + .05 * math.sin(2 * a + fa[3])) * (1 if r > 0 else 0) - w * H * .06; f.append((R * r * d * math.cos(a + w * .25 * math.sin(a * 2 + fa[4])), R * r * d * math.sin(a + w * .25 * math.sin(a * 2 + fa[4])), z))
        if r == 0: f = [(0, 0, sum(p[2] for p in f) / n)] * n
        F.append(f)
    return sup(F, m, cerrar=True, suave=38)
def madeja(x, y, z, R, r, m, vueltas=4, n=14, sem=1, giro=0.0):
    """Cordon enrollado (vueltas apiladas y algo desparejas)."""
    az = random.Random(sem); P = []
    for i in range(int(vueltas * n) + 1): a = TAU * i / n; k = R * (1 + .10 * math.sin(a * .37 + sem) + az.uniform(-.03, .03)); P.append((x + k * math.cos(a), y + k * math.sin(a) * .85, z + r * 1.5 * (i / n) * .6 + az.uniform(-.3, .3) * r))
    return tubo("md", P, r, m, 5)
@pieza("paracaidas_bolsa")
def paracaidas_bolsa(id):
    D, L = medidas(id); R = D / 2; g = [(1.2, .055, .022, .0028, .6), (4.2, .075, .018, .0022, .6)]; zs = filas(0, L, g, (.006, .030, .034, .088, .092, L - .006), 7); dr = lambda z: -.0016 if .030 < z < .0345 or .087 < z < .0925 else 0
    w = rev([(R + dr(z), z) for z in zs], "pet", 48, suave=50); i = rev([(R - .0007 + dr(z), z) for z in zs[::-1]], "pet", 32, suave=50); abollar(w, g); O = [w, i]
    O += [bolsa_plegada(R - .0035, .012, L + .012, "bolsa_plastica", 5, 44, 11), rev([(0, .010), (R - .0012, .010), (R - .0012, .013), (0, .013)], "carton", 32, suave=25)]
    O += [manga(R - .0002, -.022, .012, "cinta_plata"), rev([(R + .0002, L - .011), (R + .0010, L - .0105), (R + .0010, L - .0002), (R, L), (R - .0009, L), (R - .0009, L - .008)], "cinta_aislante", 48, suave=30)]
    O += [madeja(.012, -.008, L + .006, .017, .0009, "cuerda", 4.5, 14, 3)]
    for k in range(8): a = TAU * k / 8 + .2; O.append(tubo("li", [((R - .010) * math.cos(a), (R - .010) * math.sin(a), L - .014), (.034 * math.cos(a + .1), .034 * math.sin(a + .1), L + .009), (.020 * math.cos(a + .35), .020 * math.sin(a + .35), L + .0085)], .0006, "cuerda", 4, .006, seg=3))
    O += [etq for etq in _etiqueta(R + .0003, .037, .085, 3.0, .004, "etiqueta")]; O += [cal("peg_casa", R + .0006, .72, .061, .026, -.03), cal("cinta_1", R + .0006, 1.95, .055, .017, .10), cal("barras", R + .0006, 4.3, .052, .014), cinta(R + .0004, 5.3, .066, .026, .052, "cinta_plata", .0004, giro=.1, sem=11)]
    return pz(id, O, ao=.03)
@pieza("temporizador")
def temporizador(id):
    D, L = medidas(id); e, a, h = .0165, .029, .034; O = [caja("b", (e, a, h), "plastico_amarillo", (e / 2 - .0006, 0, 0), .0022, 2)]  # caja del mecanismo de juguete a cuerda
    O += [caja("v", (.0012, .0235, .0200), "vidrio", (e + .0004, 0, -.0045), .0005, 1), caja("f", (.0008, .0225, .0190), "plastico_negro", (e - .0009, 0, -.0045), 0)]
    def eng(y, z, r, n, m, x):
        P = [((r if k % 4 in (1, 2) else r * .80) * math.cos(TAU * k / (4 * n)), (r if k % 4 in (1, 2) else r * .80) * math.sin(TAU * k / (4 * n))) for k in range(4 * n)]; o = placa("g", P, .0011, m, "YZ", suave=25); o.data.transform(Matrix.Translation((x, y, z))); o.data.update(); return o
    O += [eng(-.0045, -.0052, .0058, 14, "laton", e - .0001), eng(.0052, -.0008, .0040, 10, "plastico_blanco", e + .0001), eng(.0050, -.0098, .0034, 9, "laton", e)]
    O += [acostar(clavos([(V3((0, 0, 0)), V3((0, 0, 1)))], .0012, .0012, "acero", "rem"))]; rad(O[-1], 0, e + .0003, -.0052); mover(O[-1], (0, -.0045, 0))
    # perilla estriada arriba y brazo que suelta la cuerda
    P = [((.0068 if k % 2 else .0060) * math.cos(TAU * k / 28), (.0068 if k % 2 else .0060) * math.sin(TAU * k / 28)) for k in range(28)]; k = placa("p", P, .0046, "plastico_blanco", "XY", suave=25); mover(k, (e * .5, .0, h / 2 + .0040)); O += [k, caja("pa", (.0028, .0150, .0042), "plastico_blanco", (e * .5, 0, h / 2 + .0066), .0008, 1), mover(rev([(.0021, 0), (.0021, .003)], "acero", 12), (e * .5, 0, h / 2 - .0005))]
    O += [mover(rev([(0, 0), (.0070, 0), (.0074, .0005), (.0074, .0018), (.0070, .0023), (0, .0023)], "plastico_rojo", 24, suave=30), (0, 0, 0), None)]; acostar(O[-1]); O[-1].data.transform(Matrix.Translation((.0085, a / 2 + .0002, -.006)) @ Matrix.Rotation(pi / 2, 4, "Z")); O[-1].data.update()
    O += [tubo("br", [(.0085, a / 2 + .0035, -.006), (.0085, a / 2 + .0035, .010), (.0110, a / 2 + .0035, .0150)], .0011, "acero", 6, .003), tubo("cu", [(.0110, a / 2 + .0035, .0140), (.014, a / 2 + .001, .0185), (.0165, .004, .0205), (.0135, -.006, .0215), (.006, -a / 2 - .001, .0130), (0, -a / 2 - .002, -.002)], .0008, "cuerda", 5, .004)]
    # banda elastica y cinta que lo sujetan al cohete
    for z in (-.0125, .0118): O.append(tubo("el", [(0, -a / 2 - .0055, z), (.002, -a / 2 - .0006, z), (e * .9, -a / 2 - .0006, z), (e + .0016, -a / 2 + .003, z), (e + .0016, a / 2 - .003, z), (e * .9, a / 2 + .0008, z), (.002, a / 2 + .0008, z), (0, a / 2 + .0055, z)], .0010, "goma_roja", 6, .0025, seg=3))
    O += [clavos([(V3((e, y, z)), V3((1, 0, 0))) for y, z in ((-.0120, .0145), (.0120, .0145), (-.0120, -.0150), (.0120, -.0150))], .0013, .0007, "acero", "rem", otro="laton", cada=[2], lados=8), calp("cinta_1", (e + .0001, .001, .0100), (1, 0, 0), .0048, .08), caja("ap", (.0030, a + .008, .0100), "espuma_blanca", (.0004, 0, -.0003), .0004, 1)]
    return pz(id, O, ao=.012)
@pieza("capsula_huevo")
def capsula_huevo(id):
    D, L = medidas(id); R = D / 2; zs = filas(.012, L - .012, [(2.1, .070, .02, .002, .6)], (.05, .12), 6); w = rev([(R - .0012, z) for z in zs], "pet", 48, suave=50); abollar(w, [(2.1, .070, .02, .002, .6)]); O = [w, rev([(R - .0020, z) for z in zs[::-1]], "pet", 32)]
    for z0, z1, s in ((-.006, .013, 1), (L - .013, L, 1)): O.append(rev([(R - .004, z0 if z0 < 0 else z0 + .0), (R + .0002, z0), (R, z0 + .0010 if z0 < 0 else z0 + .001), (R, z1 - .001), (R - .0006, z1), (R - .004, z1), (R - .004, z0)], "librea_mate", 48, suave=30))
    O += [rev([(0, .0055), (R - .004, .0055), (R - .004, .009), (0, .009)], "plastico_blanco", 40, suave=30), rev([(0, L - .0085), (R - .004, L - .0085), (R - .004, L - .005), (0, L - .005)], "plastico_blanco", 40, suave=30)]
    # huevo entre dos nidos de espuma, sujeto con cinta
    zc = .083; P = [];
    for i in range(17): t = pi * i / 16; q = math.cos(t); P.append((.0222 * math.sin(t) * (1 + .10 * q), zc - .0290 * q - (.0012 * q * q)))
    O.append(rev(P, "pintura_crema", 32, suave=80)); rn = lambda z: max(.0, .0222 * math.sqrt(max(0, 1 - ((z - zc) / .029) ** 2)))
    O += [rev([(0, .009), (R - .0062, .009), (R - .0060, .046), (R - .0110, .052), (.0250, .0560), (rn(.0575) + .0010, .0625), (rn(.0575) + .0002, .0580), (0, .0520)], "espuma_rosa", 36, suave=35), rev([(rn(.1085) + .0002, .1085), (rn(.1045) + .0010, .1035), (.0250, .1100), (R - .0110, .1140), (R - .0060, .1200), (R - .0062, L - .0085)], "espuma_rosa", 36, suave=35)]
    for a in (.55 + pi / 2,):
        F = [[], []]
        for i in range(15):
            t = -.95 + 1.9 * i / 14; r = .0236 * math.cos(t) ; z = zc + .0305 * math.sin(t); F[0].append((r * math.cos(a) - .0032 * -math.sin(a), r * math.sin(a) - .0032 * math.cos(a), z)); F[1].append((r * math.cos(a) + .0032 * -math.sin(a), r * math.sin(a) + .0032 * math.cos(a), z))
        O.append(sup([[F[0][i], F[1][i]] for i in range(15)], "cinta_plata", suave=80)); O.append(copia(O[-1])); O[-1].data.transform(Matrix.Rotation(pi, 4, "Z")); O[-1].data.update()
    O += [manga(R - .0002, -.024, .002, "cinta_plata"), clavos(aro(R, .0065, 6, .3), .0022, .0012, "acero", "rem", otro="laton", cada=[2], falta=[4], lados=8), clavos(aro(R, L - .0065, 6, .3), .0022, .0012, "acero", "rem", lados=8)]
    O += [cal("fragil", R - .0008, .75, .1385, .020), cal("este_lado_arriba", R - .0008, 2.0, .036, .016), cal("marcador_3", R - .0008, .55, .0300, .0105, .05), cal("peg_sonrisa", .0222, .66, zc + .002, .0170, .15, pegar=True)]
    return pz(id, O, ao=.03)
@pieza("camara_mini")
def camara_mini(id):
    D, L = medidas(id); e, a, h = .0155, .027, .043; O = [caja("b", (e, a, h), "plastico_negro", (e / 2 + .0022, 0, 0), .0030, 3), caja("ba", (.0014, a - .004, h - .004), "plastico_gris", (e + .0022, 0, 0), .0006, 1), caja("es", (.0038, a + .001, h - .006), "espuma_blanca", (.0010, 0, 0), .0004, 1)]; x = e + .0024
    # objetivo con aro metalico y vidrio; mira hacia abajo del cohete (-Z) y afuera
    lente = [rev([(0, 0), (.0068, 0), (.0072, .0008), (.0072, .0050), (.0064, .0058), (.0056, .0058), (.0056, .0040), (.0030, .0032)], ["plastico_negro"] * 3 + ["aluminio"] * 2 + ["plastico_negro"] * 2, 28, suave=30), rev([(.0056, .0042), (.0040, .0052), (.0020, .0057), (0, .0058)], "vidrio_oscuro", 24, suave=80)]
    lente.append(rev([(0, -.0060), (.0082, -.0060), (.0082, .0010), (.0076, .0018), (.0066, .0018)], "plastico_negro", 28, suave=30)); hacia(lente, V3((x + .0012, 0, -h / 2 + .0112)), V3((.80, 0, -.60))); O += lente
    O += [clavos([(V3((x + .0005, .0085, .0145)), V3((1, 0, 0)))], .0032, .0012, "plastico_rojo", "tapa"), clavos([(V3((x + .0005, -.0085, .0165)), V3((1, 0, 0)))], .0013, .0006, "led_rojo", "rem", lados=8), clavos([(V3((x + .0005, -.0085, .0125)), V3((1, 0, 0)))], .0008, .0002, "hollin", "tapa")]
    O += [caja("sd", (.0014, .0125, .0008), "hollin", (.0095, 0, h / 2), 0), caja("sd", (.0010, .0110, .0022), "plastico_azul", (.0095, 0, h / 2 + .0004), 0), clavos([(V3((x - .0003, s * .0112, z)), V3((1, 0, 0))) for s in (-1, 1) for z in (-.0185, .0185)], .0011, .0006, "acero", "rem", otro="laton", cada=[1], falta=[2], lados=7)]
    # cinta y precinto que la sostienen
    for z, m, w in ((.0030, "cinta_plata", .0085),):
        F = [[(q[0], q[1], z + d) for q in ((-.0010, -a / 2 - .0100), (.0014, -a / 2 - .0014), (e * .8, -a / 2 - .0004), (x + .0010, -a / 2 + .0032), (x + .0010, a / 2 - .0032), (e * .8, a / 2 + .0004), (.0014, a / 2 + .0014), (-.0010, a / 2 + .0100))] for d in (-w / 2, w / 2)]; O += [sup(F, m, suave=50), sup([[(q[0] - .0003, q[1], q[2]) for q in f] for f in F], m, alreves=True)]
    O += [calp("peg_cohete", (x + .0010, .0050, .0030), (1, 0, 0), .0085, .3), calp("rasponazo_0", (x + .0009, -.002, -.0030), (1, 0, 0), .006, .5), tubo("co", [(.008, a / 2 - .004, h / 2 - .001), (.008, a / 2 + .001, h / 2 + .003), (.004, a / 2 + .0045, h / 2 - .004), (.0002, a / 2 + .0055, h / 2 - .012)], .0008, "cuerda", 5, .003)]
    return pz(id, O, [("lente", (x + .0062, 0, -h / 2 + .0072), qdir((.80, 0, -.60)))], ao=.012)
@pieza("altimetro_mini")
def altimetro_mini(id):
    D, L = medidas(id); e, a, h = .0115, .0235, .038; x = e + .0016; O = [caja("b", (e, a, h), "plastico_azul", (e / 2 + .0016, 0, 0), .0026, 3), caja("es", (.0030, a - .001, h - .005), "espuma_blanca", (.0006, 0, 0), .0004, 1)]
    O += [caja("ma", (.0012, .0190, .0125), "plastico_negro", (x, 0, .0070), .0006, 1), caja("pa", (.0006, .0160, .0092), "pantalla", (x + .0006, 0, .0070), 0)]
    seg = {"3": "abgcd", "1": "bc", "8": "abcdefg", "2": "abged"}; S = {"a": (0, .5, 1), "g": (0, 0, 1), "d": (0, -.5, 1), "f": (-.5, .25, 0), "b": (.5, .25, 0), "e": (-.5, -.25, 0), "c": (.5, -.25, 0)}
    for i, c in enumerate("182"):  # cifras de la ultima altura
        for s in seg[c]: u, v, hor = S[s]; O.append(caja("sg", (.0003, .0028 if hor else .0007, .0007 if hor else .0030), "vidrio_oscuro", (x + .0010, -.0047 + i * .0047 + u * .0028, .0070 + v * .0062)))
    O += [clavos([(V3((x, y, -.0055)), V3((1, 0, 0))) for y in (-.0055, .0055)], .0030, .0012, "goma", "tapa", otro="goma_roja", cada=[1]), clavos([(V3((x, 0, -.0140)), V3((1, 0, 0)))], .0009, .0002, "hollin", "tapa"), clavos([(V3((x - .0003, s * .0092, z)), V3((1, 0, 0))) for s in (-1, 1) for z in (-.0162, .0162)], .0010, .0005, "acero", "rem", lados=7, otro="laton", cada=[0])]
    O += [calp("cinta_4", (x + .0001, 0, -.0112), (1, 0, 0), .0040, -.05), tubo("co", [(.006, .006, h / 2 - .001), (.006, .006, h / 2 + .0035), (.006, -.004, h / 2 + .0035), (.006, -.004, h / 2 - .001)], .0009, "acero", 6, .003), tubo("cu", [(.006, 0, h / 2 + .0035), (.0095, -.006, h / 2 + .001), (.004, -a / 2 - .003, h / 2 - .006), (.0002, -a / 2 - .005, h / 2 - .013)], .0008, "cuerda", 5, .003)]
    for z in (-.0195 + .0115, ): F = [[(q[0], q[1], z + d) for q in ((-.0010, -a / 2 - .0085), (.0010, -a / 2 - .0012), (e * .6, -a / 2 - .0003), (x + .0003, -a / 2 + .0030))] for d in (-.004, .004)]; O += [sup(F, "cinta_plata", suave=50)]; F2 = [[(q[0], -q[1], q[2]) for q in f] for f in F]; O += [sup(F2, "cinta_plata", suave=50, alreves=True)]
    return pz(id, O, ao=.012)

# =============================================================== MODELISMO
def perfil_nariz(forma, R, L, n=22, rt=0.0, z0=0.0):
    """Perfil (r, z) de la base a la punta. rt: radio al que empieza el redondeo de la punta."""
    if forma == "ojiva": rho = (R * R + L * L) / (2 * R); f = lambda x: math.sqrt(max(0, rho * rho - x * x)) + R - rho
    elif forma == "elipse": f = lambda x: R * math.sqrt(max(0, 1 - (x / L) ** 2))
    elif forma in ("haack", "vonkarman"):
        C = 1 / 3 if forma == "haack" else 0.0
        def f(x): t = math.acos(max(-1, min(1, 1 - 2 * (L - x) / L))); return R / math.sqrt(pi) * math.sqrt(max(0, t - math.sin(2 * t) / 2 + C * math.sin(t) ** 3))
    else: f = lambda x: R * (1 - x / L)
    if rt > 0 and forma != "elipse":  # punta esferica tangente al perfil; despues se estira para que el largo de justo L
        a, b = 0.0, L
        for _ in range(50): m = (a + b) / 2; a, b = (m, b) if f(m) > rt else (a, m)
        d = L * 1e-4; th = math.atan(max(0, (f(a - d) - f(a + d)) / (2 * d))); q = f(a) / math.cos(th); zc = a - q * math.sin(th); k = L / (zc + q)
        P = [(f(x), x * k) for x in (lin(0, a, n) if forma == "cono" else [a * math.sin(pi / 2 * i / (n - 1)) ** .9 for i in range(n)])] + [(q * math.cos(t), (zc + q * math.sin(t)) * k) for t in lin(th, pi / 2, 6)[1:-1]] + [(0, L)]
    else: P = [(f(L * math.sin(pi / 2 * i / n)), L * math.sin(pi / 2 * i / n)) for i in range(n)] + [(0, L)]
    return [(r, z + z0) for r, z in P]
def interp(P):
    """rf(z) por interpolacion de un perfil de z creciente."""
    zs = [z for _, z in P]; rs = [r for r, _ in P]; return lambda z: float(np.interp(z, zs, rs))
_fuente = [None]
def texto(t, alto, m="plastico_blanco", res=2):
    """Texto plano en XY, centrado, mirando a +Z; alto = altura de las mayusculas."""
    c = bpy.data.curves.new("tx", "FONT"); c.body = t; c.align_x = "CENTER"; c.align_y = "CENTER"; c.size = alto / .70; c.resolution_u = res; o = bpy.data.objects.new("tx", c); bpy.context.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); bpy.data.objects.remove(o); bpy.data.curves.remove(c); vs = [v.co.copy() for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]; bpy.data.meshes.remove(me)
    ys = [v.y for v in vs]; dy = (max(ys) + min(ys)) / 2; q = obj("tx", [(v.x, v.y - dy, 0) for v in vs], fs, m)
    if q.data.polygons and q.data.polygons[0].normal.z < 0: q.data.flip_normals()
    return q
def texto_cil(t, R, ang, z, alto, m="plastico_blanco", giro=0.0, zn=0.0, e=None, ancho=None, paso=9):
    """Texto impreso sobre un cilindro (se corta en gajos para que siga la curva)."""
    o = texto(t, alto, m); c, q = math.cos(giro), math.sin(giro); e = e if e is not None else max(.00008, R * .008); w = max(v.co.x for v in o.data.vertices) * 2; k = ancho / w if ancho else 1
    for v in o.data.vertices: x, y = v.co.x * k, v.co.y; v.co = (x * c - y * q, x * q + y * c, 0)
    bm = bmesh.new(); bm.from_mesh(o.data); d = R * math.radians(paso); lim = max(abs(v.co.x) for v in bm.verts); i = -int(lim / d)
    while i * d < lim: bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(i * d, 0, 0), plane_no=(1, 0, 0), dist=1e-7); i += 1
    for v in bm.verts: s, h = v.co.x, v.co.y; v.co = ((R + e) * math.cos(ang + s / R), (R + e) * math.sin(ang + s / R), z + h)
    bm.to_mesh(o.data); bm.free(); o.data.update(); sombreado(o, 60); return Zc(o, zn)
def anilla(z, r, m="acero", s=1, zn=0.0, R=None):
    """Cancamo: argolla con su espiga roscada. s=1 hacia arriba, -1 hacia abajo."""
    R = R or r * 3; t = toro("an", R, r, m, 0, 16, 7); t.data.transform(Matrix.Translation((0, 0, z + s * (R + r * 2.2))) @ Matrix.Rotation(pi / 2, 4, "X")); t.data.update(); return Zc(unir([t, tubo("es", [(0, 0, z - s * r * 2), (0, 0, z + s * r * 2.6)], r, m, 7), Zc(rev([(0, min(z, z + s * r * 1.2)), (r * 2.3, min(z, z + s * r * 1.2)), (r * 2.3, max(z, z + s * r * 1.2)), (0, max(z, z + s * r * 1.2))], m, 12, suave=30), 0)]), zn)
def canto_tubo(R, e, z, s, m, lados, zn):
    """Anillo del canto cortado de un tubo: s=1 tope, -1 base; apenas machucado hacia adentro."""
    o = rev([(R - e, z), (R, z)][::s], m, lados, zn, 30) if s < 0 else rev([(R, z), (R - e, z)], m, lados, zn, 30); return o
def tubo_papel(id, D, L, e=.0007, m="carton_pintado", lados=32, golpes=(), z0=0.0, z1=None, extra=()):
    """Tubo de carton: piel pintable, cantos e interior crudos, zona lineal."""
    R = D / 2; z1 = L if z1 is None else z1; zf = lambda z: z / L; zs = filas(z0, z1, golpes, extra, 7); w = rev([(R, z) for z in zs], m, lados, zf, 50); i = rev([(R - e, z) for z in zs[::-1]], "carton", lados, zf, 50)
    if golpes: abollar(w, golpes); abollar(i, golpes)
    c = [rev([(R - e, z0), (R, z0)], "carton", lados, zf(z0), 30), rev([(R, z1), (R - e, z1)], "carton", lados, zf(z1), 30)]
    for q in (i, *c):  # canto machucado: el labio interior y el arranque de la cara de adentro
        for v in q.data.vertices:
            s = 1 if abs(v.co.z - z0) < 1e-6 else (-1 if abs(v.co.z - z1) < 1e-6 else 0)
            if s and math.hypot(v.co.x, v.co.y) < R - e * .5: a = math.atan2(v.co.y, v.co.x); k = max(0, math.cos(a - 1.1) - .82) / .18; v.co.z += s * e * 1.6 * k; v.co.x *= 1 - .04 * k; v.co.y *= 1 - .04 * k
    return [w, i] + c
@pieza("tubo_carton")
def tubo_carton(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: z / L; O = tubo_papel(id, D, L, .0007, golpes=[(.25, .205, .014, .0011, .55), (3.4, .09, .012, .0008, .5)])
    O += [espiral(R, L, .052, "carton", .00075, .00010, .2)]
    O += [cinta(R, 1.75, .118, .016, .013, "cinta_aislante", .00022, zf(.118), .05, sem=2), cinta(R, 5.0, .262, .020, .012, "cinta_plata", .00025, zf(.262), -.12, sem=3)]
    O += [cal("peg_club", R, .72, .232, .0125, pi / 2, zf(.232)), cal("cinta_0", R, .75, .068, .0095, pi / 2 - .05, zf(.068), sep=.0002), cal("peg_rayo", R, .70, .165, .024, .1, zf(.165)), cal("rasponazo_2", R, 2.6, .19, .010, pi / 2, zf(.19))]
    return pz(id, O, ao=.012)
def hombro(R, h, m, e=.0009, zc=0.0, lados=32, tapa=True, cabo=True):
    """Hombro que entra en el tubo de abajo, con tapa y argolla."""
    r = R - e; O = [rev([(r * .72, -h + .0012), (r - .0008, -h), (r, -h + .0010), (r, -.0004), (R, 0)], m, lados, zc, 30)]
    if tapa: O.append(rev([(0, -h + .0022), (r * .70, -h + .0022), (r * .72, -h + .0012)], m, lados, zc, 30))
    if cabo: k = R / .0125; O.append(Zc(anilla(-h + .0022, .00055 * k, "acero", -1), zc))
    return O
def saltos(pares, sem):  # alturas onduladas de un borde de pintura hecho a mano
    q = random.Random(sem); f = [q.uniform(0, TAU) for _ in range(4)]; return lambda a, am: am * (.5 * math.sin(3 * a + f[0]) + .3 * math.sin(7 * a + f[1]) + .35 * math.sin(11 * a + f[2]))
def piel_mano(P, mats, lados, zf, bordes, sem):
    """Torno con limites entre materiales ondulados (pintura a pincel): bordes = {indice de fila: amplitud}."""
    on = saltos(None, sem); F = []; rf = interp(P)
    for i, (r, z) in enumerate(P):
        f = []
        for k in range(lados):
            a = TAU * k / lados; zz = z + (on(a, bordes[i]) if i in bordes else 0); q = rf(zz) if i in bordes else r; f.append((q * math.cos(a), q * math.sin(a), zz))
        F.append(f if r > 1e-7 else [(0, 0, z)] * lados)
    return sup(F, mats, zf, cerrar=True, suave=50)
@pieza("ojiva_plastica")
def ojiva_plastica(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: z / L; P = perfil_nariz("ojiva", R, L, 18, .0016); rf = interp(P); O = [rev([(R, 0), (R, .0014), (R - .00025, .0018)] + P[3:], "librea", 36, zf, 50)] + hombro(R, .019, "plastico_blanco")
    for a in (0, pi): O.append(costura(rf, a, .002, L * .965, "librea", .00075, .00016, zf, 12))
    O += [Zc(rev([(R - .0009, -.0125), (R - .0006, -.0122), (R - .0006, -.0112), (R - .0009, -.0109)], "plastico_blanco", 32), 0), cinta(R - .0009, 1.0, -.0065, .034, .0062, "papel", .0002, 0, .03, nu=10, sem=1)]
    O += [cal("peg_ojo", rf(.034), .72 + .55, .034, .0150, 0, zf, R2=rf(.045), z2=.045), cal("peg_boca", rf(.0150), .72 + .15, .0150, .0125, 0, zf, R2=rf(.03), z2=.03), cal("saltado_0", rf(.080), .9, .080, .013, 0, zf, R2=rf(.09), z2=.09)]
    return pz(id, O, ao=.012)
@pieza("nariz_eliptica")
def nariz_eliptica(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: z / L; P = perfil_nariz("elipse", R, L, 16); rf = interp(P); O = [rev([(R, 0), (R, .0010), (R - .0002, .0014)] + P[2:], "librea", 36, zf, 50)] + hombro(R, .015, "plastico_negro")
    for a in (.4, .4 + pi): O.append(costura(rf, a, .0015, L * .93, "librea", .0007, .00015, zf, 10))
    O += [cal("peg_estrella", rf(.018), .72, .018, .0155, .1, zf, R2=rf(.026), z2=.026), cal("rasponazo_1", rf(.028), 2.0, .028, .009, .5, zf, R2=rf(.034), z2=.034), cinta(R - .0009, 2.0, -.006, .030, .005, "cinta_aislante", .0002, 0, sem=2, nu=8)]
    return pz(id, O, ao=.012)
@pieza("cono_balsa")
def cono_balsa(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: z / L; q = lambda t: 1 - t ** 1.35; Z = [L * t for t in (0, .02, .055, .12, .25, .40, .55, .68, .78, .86, .92, .96)]; P = [(R * q(z / L) + .0009 * (z / L), z) for z in Z] + [(.0009, L * .985), (0, L)]; rf = interp(P)
    o = piel_mano(P, ["balsa"] * 2 + ["librea_mate"] * 7 + ["balsa"] * 4, 32, zf, {2: .0010, 9: .0022}, 8); girar_uv(o); O = [o] + [girar_uv(x) if i < 2 else x for i, x in enumerate(hombro(R, .016, "balsa"))]
    for z in (.0008, .0022): O.append(rev([(rf(z) - .0001, z - .0003), (rf(z) + .00012, z), (rf(z) - .0001, z + .0003)], "balsa", 32, zf, 80))  # marcas del torno
    # astilla faltante con masilla, y manchas
    O += [chapa(rf, 1.5, .030, .0062, .0075, .00022, "imprimacion", .0028, 4, 2, zf), cal("peg_calavera", rf(.026), .70, .026, .0150, .06, zf, R2=rf(.04), z2=.04), cal("saltado_2", rf(.050), .6, .050, .014, 0, zf, R2=rf(.06), z2=.06)]
    return pz(id, O, ao=.012)
@pieza("reduccion_modelo")
def reduccion_modelo(id):
    D, L = medidas(id); R, r = D / 2, pieza_cat(id)["x"]["d2"] / 2; zf = lambda z: z / L; rf = lambda z: R + (r - R) * min(1, max(0, z / L)); Z = (0, .0025, .010, .022, .034, .0425, L); P = [(rf(z), z) for z in Z]
    o = piel_mano(P, ["balsa"] + ["librea_mate"] * 4 + ["balsa"], 36, zf, {1: .0009, 5: .0008}, 4); girar_uv(o); O = [o] + [girar_uv(x) if i < 2 else x for i, x in enumerate(hombro(R, .013, "balsa", .0010, 0, 36, cabo=False))]
    h = [(r, L), (r - .0009, L + .0004), (r - .0009, L + .0105), (r - .0017, L + .0115), (r * .45, L + .0115), (r * .45, L + .002)]; t = rev(h, "balsa", 32, 1.0, 30); girar_uv(t); O += [t, rev([(r * .45, L + .0115), (r * .45, -.011)], "hollin", 20, lambda z: 1 if z > L / 2 else 0)]
    O += [cinta(lambda z: rf(z), 1.9, .024, .030, .012, "cinta_plata", .00025, zf, .03, nu=6, nv=2, sem=4), cal("peg_turbo", rf(.021), .72, .021, .0095, 0, zf, R2=rf(.03), z2=.03), cinta(r - .0009, .5, L + .005, .026, .0048, "papel", .0002, 1.0, sem=5, nu=8)]
    return pz(id, O, ao=.012)
@pieza("acople_modelo")
def acople_modelo(id):
    D, L = medidas(id); R = D / 2; r = R - .0009; zc = lambda z: 1.0 if z > L / 2 else 0.0; zf = lambda z: min(1, max(0, z / L)); O = tubo_papel(id, D, L, .0009, golpes=())
    O += [rev([(r - .0010, -.012), (r, -.012), (r, .002)], "carton", 32, 0, 30), rev([(r, L - .002), (r, L + .012), (r - .0010, L + .012)], "carton", 32, 1, 30), rev([(r - .0010, L + .012), (r - .0010, -.012)], "carton", 32, zc, 30), espiral(r, .012, .040, "carton_pintado", .0006, .0001, .5, 32, lambda z: 1, L), espiral(R, L, .046, "carton", .0007, .0001, 1.0)]
    O += [rev([(r - .0010, L + .0045), (.0012, L + .0045)], "contrachapado", 32, 1), rev([(.0012, L + .0025), (r - .0010, L + .0025)], "contrachapado", 32, 1), Zc(anilla(L + .0045, .0006, "acero"), 1), Zc(clavos([(V3((0, 0, L + .0045)), V3((0, 0, 1)))], .0021, .0010, "acero", "hex"), 1)]
    for a in (.7, 2.6, 4.4): O.append(Zc(tubo("pg", [((r - .0016) * math.cos(a + d), (r - .0016) * math.sin(a + d), L + .0049) for d in (-.35, -.1, .15, .4)], [.0004, .0009, .0010, .0004], "plastico_blanco", 6), 1))
    O += [Zc(tubo("co", [(.0015, .0008, L + .0075), (.0045, .003, L + .013), (.0062, -.002, L + .016), (.003, -.0065, L + .0115), (-.003, -.0055, L + .0135), (-.0045, 0, L + .009)], .0006, "kevlar", 5, .003), 1), cal("cinta_1", R, .7, L * .52, .0078, .04, .5, sep=.0002), cal("mano", R, 2.4, L * .5, .013, .3, .5)]
    return pz(id, O, ao=.012)

def filete(id, r, m, z0, z1, n=10, nseg=4, x0=0.0, e=0.0, zf=None):
    """Filete concavo de pegamento a ambos lados de la raiz de una aleta."""
    D, L, t, C = contorno_aleta(id); zf = zf or za(L); q = random.Random(5); O = []
    for s in (1, -1):
        F = []
        for i in range(n + 1):
            z = mezcla(z0, z1, i / n); rr = r * (1 + q.uniform(-.12, .16)) * min(1, .15 + 4 * min(i, n - i) / n); F.append([(x0 + rr * (1 - math.sin(b)) + e, s * (t / 2 + rr * (1 - math.cos(b))), z) for b in lin(0, pi / 2, nseg + 1)])
        o = sup(F, m, suave=70, alreves=s < 0); zona(o, zf); O.append(o)
    return O
def redondo(t, k=.55):
    """Seccion plana con cantos redondeados."""
    def s(c, x): Y = [(0, 0), (t * .12, .30 * t), (t * k, t / 2), (c - t * k, t / 2), (c - t * .10, .26 * t), (c, 0)]; return Y + [(d, -y) for d, y in Y[::-1][1:-1]]
    return s
def biselado(t, b, f=.12):
    """Seccion hexagonal: bisel de ancho b en ambos bordes."""
    def s(c, x): bb = min(b, c * .42); Y = [(0, t * f), (bb, t / 2), (c - bb, t / 2), (c, t * f)]; return Y + [(d, -y) for d, y in Y[::-1]]
    return s
def canto_punta(id, x, sec, mats):
    """Tapa de la punta por capas a lo ancho del espesor (terciado): mats de y- a y+."""
    D, L, t, C = contorno_aleta(id); n = len(mats); O = []; a, b = C[2][1], C[1][1]
    for i, m in enumerate(mats): y0, y1 = -t / 2 + t * i / n, -t / 2 + t * (i + 1) / n; o = obj("cp", [(x, y0, b), (x, y1, b), (x, y1, a), (x, y0, a)], [(0, 1, 2, 3)], m); zona(o, za(L)); O.append(o)
    return O
@pieza("aleta_balsa")
def aleta_balsa(id):
    D, L, t, C = contorno_aleta(id); f = perfil_aleta(id, redondo(t), 3, ["balsa", "balsa", "librea_mate", "balsa", "balsa", "balsa", "balsa", "librea_mate", "balsa", "balsa"], suave=50); O = f + filete(id, .0026, "plastico_blanco", -L * .49, L * .47)
    O += [calp("peg_cohete", (.027, -t / 2, -.012), (0, -1, 0), .024, .35, .32), calp("peg_estrella", (.027, t / 2, -.012), (0, 1, 0), .016, .2, .35), calp("rasponazo_1", (.038, -t / 2, -.021), (0, -1, 0), .007, -.6, za(L))]
    q = placa("as", [(D - .0085, C[2][1] - .0008), (D - .0002, C[2][1] - .0004), (D - .0002, C[2][1] - .0100), (D - .0028, C[2][1] - .0072)], t + .00025, "balsa", "XZ"); zona(q, za(L)); O.append(q)  # esquina golpeada: madera a la vista
    return pz(id, O, ao=.01)
@pieza("aleta_plastica")
def aleta_plastica(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); O = perfil_aleta(id, naca(t * 1.5, 7), 4, "librea"); b = placa("ba", [(-.0008, -L / 2 - .001), (.0022, -L / 2 - .001), (.0022, L / 2 - .003), (.0008, L / 2 + .001), (-.0008, L / 2 + .001)], t * 2.6, "plastico_negro", "XZ", bisel=.0004); zona(b, zf); O.append(b)
    for z in (-.018, .000, .016): O.append(Zc(caja("pe", (.0042, t * 1.2, .0050), "plastico_negro", (-.0022, 0, z), .0004, 1), z / L + .5))
    O += [clavos([(V3((x, s * t * .66, z)), V3((0, s, 0)), z / L + .5) for x, z in ((.010, -.012), (.022, -.018)) for s in (1, -1)], .0011, .00022, "librea", "tapa"), calp("num_7", (.020, -t * .78, -.012), (0, -1, 0), .015, 0, .3, True), calp("num_7", (.020, t * .78, -.012), (0, 1, 0), .015, 0, .3, True), calp("saltado_1", (.034, -t * .5, -.019), (0, -1, 0), .012, .4, za(L), True)]
    q = tubo("rb", [(D - .0002, 0, C[1][1] + .005), (D + .0010, .0002, C[1][1] + .0052)], [.0008, .0005], "librea", 6); zona(q, zf); O.append(q)  # rebaba del molde
    return pz(id, O, ao=.01)
@pieza("aleta_contrachapada")
def aleta_contrachapada(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); capas = ["contrachapado", "balsa", "contrachapado", "balsa", "contrachapado"]; n = 5; ys = lin(-t / 2, t / 2, n + 1)
    def sec(c, x): return [(0, y) for y in ys] + [(c, y) for y in ys[::-1]]
    O = perfil_aleta(id, sec, 3, capas + ["librea_mate"] + capas[::-1] + ["librea_mate"], suave=20); quitar(O.pop()); O += canto_punta(id, D, None, capas) + filete(id, .0050, "fibra_vidrio", -L * .49, L * .48, 12)
    pes = placa("pe", [(-.010, -L * .34), (.001, -L * .34), (.001, L * .34), (-.010, L * .34)], t * .98, "contrachapado", "XZ"); zona(pes, zf); O.append(pes)
    ram = placa("ta", [(.030, -.031), (.048, -.036), (.0535, -.022), (.049, -.011), (.034, -.012), (.0285, -.020)], t + .0006, "balsa", "XZ"); zona(ram, lambda x, y, z: .32); O.append(ram)  # remiendo encolado
    O += [clavos([(V3((x, -t / 2 - .0003, z)), V3((0, -1, 0)), .32) for x, z in ((.034, -.027), (.047, -.029), (.047, -.016))], .0011, .0006, "laton", "rem", lados=7, otro="acero", cada=[1]), calp("peg_huella", (.040, t / 2, -.004), (0, 1, 0), .030, .15, .45), calp("marcador_1", (.036, -t / 2, .008), (0, -1, 0), .0075, -.42, .55), calp("rasponazo_2", (.062, t / 2, -.030), (0, 1, 0), .012, .6, za(L))]
    return pz(id, O, ao=.015)
@pieza("soporte_motor")
def soporte_motor(id):
    D, L = medidas(id); R = D / 2; zc = lambda z: 1.0 if z > L / 2 else 0.0; zf = lambda z: min(1, max(0, z / L)); b = .0135; ri = .0091; re = .0098; O = tubo_papel(id, D, L, .0007, z0=b, golpes=[(2.4, .040, .010, .0008, .5)])
    O += [rev([(ri, 0), (re, 0), (re, L - .003), (ri, L - .003)], ["carton"] * 3, 32, zf, 30), rev([(ri, L - .003), (ri, 0)], "carton", 32, zf, 30), espiral(re, L * .9, .040, "carton_pintado", .0006, .0001, 0, 32, zf)]
    for z, m in ((b + .0010, "contrachapado"), (L - .0075, "contrachapado")): O.append(rev([(re, z - .0008), (R - .0007, z - .0008), (R - .0007, z + .0012), (re, z + .0012)], m, 32, zc(z), 30))
    O.append(rev([(.0062, L - .0095), (ri, L - .0095), (ri, L - .004), (.0062, L - .004)][::1], "carton", 28, 1, 30)); O.append(rev([(.0062, L - .004), (.0062, L - .0095)], "carton", 28, 1))
    # gancho metalico que retiene el motor, y su vuelta de cinta
    g = sup([[(x, y, z) for y in (-.0016, .0016)] for x, z in ((ri - .0030, -.0030), (ri - .0012, -.0036), (re + .0004, -.0032), (re + .0009, -.0010), (re + .0004, .004), (re + .0004, L * .55), (re + .0004, L * .80))], "acero", [0, 0, 0, 0, 0, .55, .8], suave=60); g2 = copia(g); g2.data.flip_normals(); mover(g2, (-.0004, 0, 0)); O += [g, g2]
    O += [rev([(re + .0002, .0062), (re + .0010, .0062), (re + .0010, .0105), (re + .0002, .0105)], "cinta_aislante", 32, 0, 30)]
    for a in (.9, 2.2, 3.6, 5.0): O.append(Zc(tubo("pg", [((re + .0006) * math.cos(a + d), (re + .0006) * math.sin(a + d), b + .0002) for d in (-.35, -.1, .15, .4)], [.0003, .0008, .0009, .0003], "arcilla", 6), 0))
    O += [Zc(tubo("co", [(.0112, .001, L - .009), (.0111, .002, L + .001), (.009, .006, L + .007), (.002, .009, L + .010), (-.004, .004, L + .006), (-.002, -.004, L + .003), (.004, -.005, L + .008)], .0007, "kevlar", 5, .004), 1), cal("flecha", R, .72, .044, .0075, pi / 2, .6), cal("cinta_3", R, 1.75, .036, .0070, pi / 2, .5, sep=.0002), cal("quemadura_0", R, .4, b + .0085, .016, 0, zf)]
    return pz(id, O, ao=.012)

COLOR = {"a": "plastico_amarillo", "b": "plastico_verde", "c": "plastico_azul", "d": "plastico_naranja", "e": "plastico_rojo", "f": "plastico_negro", "g": "aluminio_negro"}
@pieza("motor_a8", "motor_b6", "motor_c6", "motor_d12", "motor_e12", "motor_f15", "motor_g80")
def motor_modelo(id):
    D, L = medidas(id); R = D / 2; c = pieza_cat(id); cl = c["x"]["color"]; nom = c["n"][0].split()[1]; g = {"a": .0016, "b": .0017, "c": .0018, "d": .0026, "e": .0026, "f": .0032, "g": .0036}[cl]; sal = g * 1.75; comp = cl == "g"; caja_ = "plastico_negro" if comp else "carton"; e = R * .24; k = R / .00875
    # vaina de carton prensado: boca rehundida, tobera de arcilla con divergente y garganta oscura
    O = [rev([(R - e, .0016 * k), (R - e, .0002), (R - e + .0004, 0), (R - .0004, 0), (R, .0004)] + [(R, z) for z in (.1 * L, .5 * L, .9 * L)] + [(R, L - .0004), (R - .0004, L), (R - e * .8 + .0003, L), (R - e * .8, L - .0003), (R - e * .8, L - .0030 * k)], caja_, 32, suave=50)]
    O += [rev([(0, .0105 * k), (g, .0085 * k), (g, .0062 * k), (g * 1.04, .0050 * k)][::1], "hollin", 20, suave=60), rev([(g, .0062 * k), (sal, .0016 * k)][::1], "hollin", 24, suave=60)]
    O.append(rev([(sal, .0016 * k), (R - e, .0016 * k)], "grafito" if comp else "arcilla", 32, suave=30))
    O.append(rev([(R - e * .8, L - .0030 * k), (R * .30, L - .0034 * k), (0, L - .0034 * k)], "plastico_blanco" if comp else "arcilla", 28, suave=40)); O.append(Zc(clavos([(V3((0, 0, L - .0034 * k)), V3((0, 0, 1)))], .0016 * k, .0006, "hollin", "tapa"), 0))
    # etiqueta por clase con solape, letras y renglones
    z0, z1 = .17 * L, .90 * L; m = COLOR[cl]; F = [[((R + .00010 + (.0001 if i > 34 else 0)) * math.cos(-.5 + (TAU + .16) * i / 36), (R + .00010 + (.0001 if i > 34 else 0)) * math.sin(-.5 + (TAU + .16) * i / 36), z) for i in range(37)] for z in (z0, z1)]; O.append(sup(F, m, suave=60))
    tx = "plastico_blanco" if cl in "bcdefg" else "plastico_negro"; zt = mezcla(z0, z1, .60); O += [texto_cil(nom, R + .00012, .72, zt, .0078 * k if len(nom) < 6 else .0068 * k, tx, pi / 2, ancho=min(.62 * (z1 - z0), .034 * k))]
    for i, (h, w) in enumerate(((.0009, .80), (.0004, .62), (.0004, .70), (.0004, .50))): O.append(chapa(R + .00012, .72 + .95, mezcla(z0, z1, .5), h * k, (z1 - z0) * w, .00008, tx, 0, 1, 1)); O[-1].data.transform(Matrix.Rotation(i * .16 / 1, 4, "Z")); O[-1].data.update()
    for z in (z0 + .0022 * k, z1 - .0022 * k): O.append(rev([(R + .00016, z - .0006 * k), (R + .00016, z + .0006 * k)], tx, 36))
    O += [cal("inflamable", R + .0002, 3.4, mezcla(z0, z1, .72), .011 * k), cal("flecha_blanca" if tx == "plastico_blanco" else "flecha", R + .0002, -.42 + TAU, mezcla(z0, z1, .3), .0052 * k, pi / 2), cal("hollin_1", R + .0001, 1.0, .0070 * k, .014 * k)]
    if not comp: O.append(espiral(R, z0 * .9, .030 * k, "hollin", .0004 * k, .00005, .3, 32, lambda z: 0))
    else: O += [rev([(R - .0004, .0030), (R + .0002, .0032), (R + .0002, .0100), (R - .0004, .0102)], "plastico_rojo", 32, suave=30), rev([(R - .0004, L - .012), (R + .0002, L - .0118), (R + .0002, L - .0050), (R - .0004, L - .0048)], "plastico_rojo", 32, suave=30)]
    return pz(id, O, [("fuego", (0, 0, 0), None, round(2 * sal, 5))], ao=.008)
@pieza("guia_lanzamiento")
def guia_lanzamiento(id):
    D, L = medidas(id); r = D / 2; x = r + .0002; e = .00045; O = [rev([(r - e, -L / 2), (r, -L / 2)] + [(r, z) for z in lin(-L / 2, L / 2, 6)[1:]] + [(r - e, L / 2)], "carton_pintado", 18, suave=50), rev([(r - e, L / 2), (r - e, -L / 2)], "carton", 18), espiral(r, L, .014, "carton", .00045, .00007, .4, 18, lambda z: 0, -L / 2)]; abollar(O[0], [(.3, .008, .006, .0005, .5)]); mover(O, (x, 0, 0))
    for s in (1, -1):  # cordon de cola blanca contra el tubo
        q = random.Random(3 + s); n = 12; F = []
        for i in range(n + 1): z = mezcla(-L * .47, L * .47, i / n); w = .0011 * (1 + q.uniform(-.3, .35)) * min(1, .2 + 3 * min(i, n - i) / n); F.append([(-.0002, s * (.0016 + w), z), (.0002 + w * .25, s * (.0014 + w * .55), z), (.0010 + w * .3, s * .0021, z), (.0016 + w * .4, s * .0024, z)])
        O.append(sup(F, "plastico_blanco", suave=80, alreves=s < 0))
    O += [cinta(r, .1, -.012, .0055, .0075, "cinta_aislante", .0002, sem=1), cal("saltado_0", r, .5, .012, .006)]; mover(O[-2:], (x, 0, 0))
    return pz(id, O, ao=.004)
@pieza("cinta_freno")
def cinta_freno(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: min(1, max(0, z / L)); O = tubo_papel(id, D, L, .0007, golpes=[(1.9, .022, .008, .0007, .5)]) + [espiral(R, L, .050, "carton", .0007, .0001, 1.2)]
    n = 90; v = 3.6; F = [[], [], [], []]; q = random.Random(4)  # cinta enrollada asomando
    for i in range(n + 1):
        a = TAU * v * i / n; r = .0022 + (R - .0040) * (i / n) + .0003 * math.sin(a * 3); h = L + .0095 - .0035 * (i / n) + .0007 * math.sin(a * 2.3); 
        for j, z in enumerate((.010, h)): F[j].append((r * math.cos(a), r * math.sin(a), z)); F[j + 2].append(((r - .0004) * math.cos(a), (r - .0004) * math.sin(a), z))
    O += [sup(F[:2], "nylon_naranja", zf, suave=70), sup(F[2:], "nylon_naranja", zf, suave=70, alreves=True), sup([F[1], F[3]], "nylon_naranja", 1.0, suave=70)]
    P = [((R - .0018) * math.cos(a), (R - .0018) * math.sin(a), z) for a, z in ((-.45, .020), (-.45, L + .002))]; pu = [(.0085, -.0045, L + .009), (.0130, -.0066, L + .0045), (.0142, -.0072, L - .006), (.0139, -.0070, L - .020)]  # punta suelta colgando por fuera
    F = [[V3(p) + V3((.46, .89, 0)) * d for d in (-.0045, .0045)] for p in pu]; O += [sup(F, "nylon_naranja", 1.0, suave=80, alreves=True), sup([[p - V3((.0004, 0, 0)) for p in f] for f in F], "nylon_naranja", 1.0, suave=80)]
    O += [Zc(tubo("co", [(-.004, .006, L - .004), (-.006, .008, L + .004), (-.0085, .0088, L + .003), (-.0125, .0040, L + .0022), (-.0134, .0002, L - .008), (-.0131, -.002, L - .014)], .0006, "cuerda", 5, .003), 1), cal("peg_huella", R, 1.0, .021, .016, -.15, .42), cal("marcador_4", R, 2.4, .030, .0060, pi / 2, .6)]
    return pz(id, O, ao=.010)
@pieza("paracaidas_modelo")
def paracaidas_modelo(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: min(1, max(0, z / L)); O = tubo_papel(id, D, L, .0007, golpes=[(2.3, .028, .010, .0008, .5)]) + [espiral(R, L, .052, "carton", .0007, .0001, .6)]
    b = bolsa_plegada(R - .0016, .012, L + .0060, "nylon_naranja", 12, 40, 9); b2 = bolsa_plegada(R * .55, L - .004, L + .0085, "nylon_blanco", 21, 24, 7); O += [Zf(b, zf), Zf(b2, zf), Zc(rev([(0, .010), (R - .0010, .010), (R - .0010, .012), (0, .012)], "papel", 24), .2)]
    for i in range(6): a = TAU * i / 6 + .3; O.append(Zc(tubo("li", [((R - .002) * math.cos(a), (R - .002) * math.sin(a), L - .006), ((R * .75) * math.cos(a), (R * .75) * math.sin(a), L + .0062), (R * .38 * math.cos(a + .5), R * .38 * math.sin(a + .5), L + .0090)], .00035, "cuerda", 4, .003, seg=2), 1))
    O += [Zc(madeja(.0005, .0006, L + .0085, .0042, .0004, "cuerda", 4, 12, 2), 1), Zc(tubo("ks", [(-.008, .004, L - .004), (-.0095, .0046, L + .0035), (-.0132, .0058, L + .0012), (-.0136, .0052, L - .010), (-.0131, .0030, L - .017)], .0007, "kevlar", 5, .003), 1), Zc(torno("di", [(.0014, -.0002), (.0030, -.0002), (.0030, .0002), (.0014, .0002)], "plastico_blanco", 14, zonas=[1] * 4), 1)]
    O[-1].data.transform(Matrix.Translation((.0045, -.0050, L + .0088)) @ Matrix.Rotation(.5, 4, "X")); O[-1].data.update()
    O += [cal("peg_casco", R, .72, .034, .021, .05, .5), cal("cinta_6", R, 2.3, .036, .0075, pi / 2, .6, sep=.0002), cinta(R, 5.2, .030, .013, .020, "cinta_plata", .00025, .5, .1, sem=6)]
    return pz(id, O, ao=.012)
@pieza("bahia_transparente")
def bahia_transparente(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: min(1, max(0, (z - .012) / (L - .024))); O = [rev([(R - .0004, z) for z in (.008, L - .008)], "vidrio", 36, zf, 50), rev([(R - .0011, z) for z in (L - .008, .008)], "vidrio", 30, zf, 50)]
    for z0, z1, s in ((0, .011, 0), (L - .011, L, 1)): O += [rev([(R - .0028, z0), (R - .0003, z0), (R, z0 + .0003), (R, z1 - .0004), (R - .0004, z1), (R - .0011, z1), (R - .0028, z1 if s else z1)], "librea_mate", 36, s, 30), rev([(R - .0028, z1), (R - .0028, z0)], "librea_mate", 30, s)]
    O += [rev([(R - .0011, L), (R - .0011, L + .007), (R - .0020, L + .008), (0, L + .008)], "plastico_negro", 32, 1, 30), rev([(0, .0035), (R - .0028, .0035)][::1], "plastico_negro", 24, 0), Zc(anilla(L + .008, .0005, "acero"), 1), rev([(0, .0070), (R - .0028, .0070)], "espuma_blanca", 24, 0)]
    O[-1].data.flip_normals(); O[-1].data.update(); O += [rev([(R - .0014, .0095), (R - .0016, .0125), (0, .0132)], "espuma_rosa", 28, 0, 40), rev([(0, L - .0150), (R - .0016, L - .0140), (R - .0014, L - .010)], "espuma_rosa", 28, 1, 40)]
    # plaqueta con bateria
    p = caja("pc", (.0008, .0165, .058), "circuito", (-.0048, 0, L * .5), 0); Z = [p, caja("ba", (.0045, .0125, .026), "mli_plata", (-.0078, 0, .042), .0009, 2), caja("ic", (.0011, .0062, .0062), "plastico_negro", (-.0039, -.0022, .046), 0), caja("ic", (.0010, .0034, .0040), "plastico_negro", (-.0039, .0046, .037), 0), caja("cn", (.0030, .0070, .0038), "plastico_blanco", (-.0030, 0, .0745), .0003, 1), clavos([(V3((-.0044, .0052, .071)), V3((1, 0, 0)))], .0010, .0011, "led_verde", "rem", lados=8), clavos([(V3((-.0044, -.0056, .0655)), V3((1, 0, 0)))], .0010, .0011, "led_rojo", "rem", lados=8),
        tubo("w", [(-.0078, .003, .055), (-.0082, .0035, .066), (-.004, .002, .0785), (-.0030, .0015, .0762)], .00045, "plastico_rojo", 5, .004), tubo("w", [(-.0078, -.003, .055), (-.0084, -.0035, .064), (-.004, -.002, .0790), (-.0030, -.0015, .0762)], .00045, "plastico_negro", 5, .004), clavos([(V3((-.0044, y, z)), V3((1, 0, 0))) for y in (-.0070, .0070) for z in (.0235, .0765)], .0010, .0006, "laton", "allen")]
    # el tripulante de juguete
    T = [esfera("ca", .0046, "plastico_blanco", (.0034, 0, .0405), 14), esfera("vi", .0037, "vidrio_dorado", (.0050, 0, .0407), 16, (.95, 1, .82)), caja("cu", (.0062, .0082, .0105), "plastico_blanco", (.0030, 0, .0310), .0018, 2), caja("mo", (.0034, .0072, .0095), "plastico_gris", (-.0012, 0, .0318), .0007, 1), caja("pe", (.0010, .0036, .0024), "plastico_rojo", (.0063, 0, .0318), .0002, 1)]
    for s in (1, -1): T += [tubo("pi", [(.0028, s * .0022, .0265), (.0030, s * .0025, .0190), (.0034, s * .0025, .0150)], [.0021, .0019, .0018], "plastico_blanco", 8), caja("bo", (.0058, .0034, .0022), "plastico_gris", (.0042, s * .0025, .0139), .0005, 1), tubo("br", [(.0030, s * .0042, .0350), (.0042, s * .0064, .0310), (.0066, s * (.0058), .0285 if s > 0 else .0350)], [.0017, .0015, .0013], "plastico_blanco", 8, .002)]
    O += Zc(Z, .5) + Zc(T, .0); O += [cinta(R - .0004, 2.5, .060, .020, .012, "cinta_plata", .0003, .5, .15, sem=3), cal("peg_espacio", R, .72, .0052, .0062, 0, 0), cal("rasponazo_0", R - .0004, 1.2, .074, .010, .6, .7), cal("fragil", R, .72, L - .0055, .0070, 0, 1), clavos(aro(R - .0002, .0082, 3, 1.9), .0010, .0006, "acero", "rem", 0, otro="laton", cada=[1], lados=7)]
    return pz(id, O, ao=.012)
@pieza("altimetro_modelo")
def altimetro_modelo(id):
    D, L = medidas(id); a, h = .0185, .057; x = .0052; O = [caja("ba", (.0012, a, h), "fibra_vidrio_verde", (.0010, 0, 0), .0004, 1), caja("pc", (.0011, a - .0012, h - .006), "circuito", (x, 0, 0), 0), caja("es", (.0030, a - .004, h - .012), "espuma_blanca", (-.0002, 0, 0), .0004, 1)]
    O += [Zc(clavos([(V3((.0014, y, z)), V3((1, 0, 0))) for y in (-.0068, .0068) for z in (-.0228, .0228)], .0014, x - .0010, "laton", "tapa"), 0), clavos([(V3((x + .0005, y, z)), V3((1, 0, 0))) for y in (-.0068, .0068) for z in (-.0228, .0228)], .0016, .0009, "acero", "allen", otro="laton", cada=[2])]
    # borneras, chip, zumbador, sensor de presion con espuma, led
    for z, m in ((.0165, "plastico_azul"), (-.0165, "plastico_verde")):
        O.append(caja("bo", (.0062, .0110, .0052), m, (x + .0034, 0, z), .0004, 1)); O.append(clavos([(V3((x + .0065, y, z)), V3((1, 0, 0))) for y in (-.0034, 0, .0034)], .0012, .0004, "acero", "allen")); s = 1 if z > 0 else -1; O += [clavos([(V3((x + .0030, y, z + s * .0026)), V3((0, 0, s))) for y in (-.0034, 0, .0034)], .0011, .0002, "hollin", "tapa")]
    O += [caja("ic", (.0013, .0068, .0068), "plastico_negro", (x + .0010, -.0032, .0022), .0002, 1), caja("ic", (.0010, .0030, .0044), "plastico_negro", (x + .0009, .0052, -.0068), 0), acostar(rev([(0, 0), (.0040, 0), (.0040, .0036), (.0034, .0040), (.0010, .0040), (.0008, .0030), (0, .0030)], "plastico_negro", 20, suave=30)), caja("se", (.0016, .0036, .0036), "aluminio", (x + .0013, -.0042, -.0088), .0002, 1), clavos([(V3((x + .0021, -.0042, -.0088)), V3((1, 0, 0)))], .0006, .0002, "hollin", "tapa"), clavos([(V3((x + .0006, .0066, .0095)), V3((1, 0, 0)))], .0010, .0012, "led_ambar", "rem", lados=8)]
    mover(O[-4], (x + .0005, .0046, .0032))
    for i, (y, m) in enumerate(((-.0034, "plastico_rojo"), (0, "plastico_negro"), (.0034, "plastico_amarillo"))): O.append(tubo("w", [(x + .0030, y, .0190), (x + .0032, y * 1.1, .0245), (.0050, y * 1.3, .0295), (.0015, y * 1.6, .0325), (.0002, y * 2.0, .0345)], .00065, m, 6, .003))
    for y, m in ((-.0034, "plastico_rojo"), (.0034, "plastico_negro")): O.append(tubo("w", [(x + .0030, y, -.0190), (x + .0034, y, -.0240), (.0048, y * .8, -.0290), (.0008, y * .5, -.0330)], .00065, m, 6, .003))
    # precinto y una vuelta de cinta en los extremos
    O += [tubo("pr", [(-.0004, -a / 2 - .0030, -.0002), (.0008, -a / 2 - .0006, -.0002), (x + .0016, -a / 2 - .0004, -.0002), (x + .0030, -a / 2 + .002, -.0002), (x + .0030, a / 2 - .002, -.0002), (x + .0016, a / 2 + .0004, -.0002), (.0008, a / 2 + .0006, -.0002), (-.0004, a / 2 + .0030, -.0002)], .0007, "plastico_blanco", 5, .002, seg=2), caja("ta", (.0002, .0075, .0036), "papel", (x + .0007, .0040, .0090 - .0205), 0), calp("aprobado", (.00165, 0, -.0268), (1, 0, 0), .0034), calp("barras", (.0063, .0040, -.0115), (1, 0, 0), .0030)]
    return pz(id, O, ao=.008)

ORDEN = [e["id"] for e in json.load(open(os.path.join(RAIZ, "datos", "piezas.json"), encoding="utf8"))["piezas"] if e["cat"] in ("agua", "modelismo")]
if __name__ == "__main__": principal("agua", ORDEN)

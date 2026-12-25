#!/usr/bin/env python3
"""Paquete "avionica": avionica y energia. Tambien define el KIT de detalles (marcos, pernos, conectores, paneles curvos, manta
termica, toberas, remiendos, calcomanias...) que importan piezas_tripulacion, piezas_aterrizaje y piezas_cargas.
Uso: python3 piezas_avionica.py                      construye y exporta el paquete
     python3 piezas_avionica.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]   hoja de contacto (carpeta HOJAS)"""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ignis_bl import *
import ignis_bl as B
from mathutils import noise

# ============================================================ KIT ============================================================
gr = math.radians
def plano(L):
    r = []
    for o in (L if isinstance(L, (list, tuple)) else [L]):
        if isinstance(o, (list, tuple)): r += plano(o)
        elif o is not None: r.append(o)
    return r

def marco(p=(0, 0, 0), n=(0, 0, 1), up=(0, 0, 1)):
    """Matriz: +Z local = normal n, +Y local = arriba, +X local = derecha mirando la cara desde afuera."""
    n = Vector(n).normalized(); up = Vector(up).normalized()
    if abs(n.dot(up)) > .995: up = Vector((0, 1, 0)) if abs(n.y) < .9 else Vector((1, 0, 0))
    x = up.cross(n).normalized(); return Matrix.Translation(p) @ Matrix((x, n.cross(x), n)).transposed().to_4x4()

def Tr(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def Rot(g, eje="Z"): return Matrix.Rotation(gr(g), 4, eje)
def qz(d, up="Y"): return Vector(d).to_track_quat("Z", up)
def qm(M): return M.to_quaternion()
def pol(r, a, z=0.0): return Vector((r * math.cos(gr(a)), r * math.sin(gr(a)), z))
def mc(R, ang, z, incl=0.0, fuera=0.0):
    """Marco sobre un cilindro (o cono de semiangulo incl, en grados) de radio R: normal hacia afuera, arriba = +Z."""
    a, i = gr(ang), gr(incl); n = Vector((math.cos(a) * math.cos(i), math.sin(a) * math.cos(i), math.sin(i))); return marco(Vector((R * math.cos(a), R * math.sin(a), z)) + n * fuera, n)

def poner(o, M):
    for q in plano(o): q.data.transform(M); q.data.update()
    return o

def _leer(col, attr, n, t): a = np.empty(n, t); col.foreach_get(attr, a); return a
def repetir(o, Ms, suave=35, borrar=True, zs=None):
    """Una sola malla con el objeto repetido en cada matriz (rapido, conserva UV, materiales y mascara). zs: zona por copia."""
    me = o.data; Ms = list(Ms); n = len(Ms); nv, nl, nf = len(me.vertices), len(me.loops), len(me.polygons)
    co = _leer(me.vertices, "co", nv * 3, np.float32).reshape(-1, 3); vi = _leer(me.loops, "vertex_index", nl, np.int32); ls = _leer(me.polygons, "loop_start", nf, np.int32); mi = _leer(me.polygons, "material_index", nf, np.int32)
    A = np.array([[list(f) for f in M] for M in Ms], np.float32); k = np.arange(n)[:, None]; W = np.einsum("nij,vj->nvi", A[:, :3, :3], co) + A[:, None, :3, 3]; m2 = bpy.data.meshes.new(o.name)
    m2.vertices.add(nv * n); m2.vertices.foreach_set("co", W.reshape(-1).astype(np.float32)); m2.loops.add(nl * n); m2.loops.foreach_set("vertex_index", (vi[None] + k * nv).reshape(-1).astype(np.int32))
    m2.polygons.add(nf * n); m2.polygons.foreach_set("loop_start", (ls[None] + k * nl).reshape(-1).astype(np.int32)); m2.polygons.foreach_set("material_index", np.tile(mi, n))
    for m in me.materials: m2.materials.append(m)
    m2.update(calc_edges=True); uv = m2.uv_layers.new(name="UV")
    if me.uv_layers.active: uv.data.foreach_set("uv", np.tile(_leer(me.uv_layers.active.data, "uv", nl * 2, np.float32), n))
    a = me.attributes.get("mascara")
    if a: B._attr(m2, "mascara", np.tile(_leer(a.data, "value", nv, np.float32), n))
    if zs is not None: B._attr(m2, "zona", np.repeat(np.asarray(zs, np.float32), nv))
    q = bpy.data.objects.new(o.name, m2); bpy.context.collection.objects.link(q); sombreado(q, suave)
    if zs is not None: q["zf"] = 1
    if borrar: quitar(o)
    return q
def clones(L, Ms, suave=35, zs=None): Ms = list(Ms); return [repetir(o, Ms, suave, zs=zs) for o in plano(L)]
def radial(L, n, fase=0.0, suave=35): return clones(L, [Rot(fase + 360 * i / n) for i in range(n)], suave)
def dup(L): return [copia(o) for o in plano(L)]

# ---- zonas de estirado
def lin(o):
    """Marca la pared que se estira (zona por vertice). Lo demas recibe zona constante segun su centro."""
    for q in plano(o): q["lin"] = 1
    return o
def zc(o, v):
    for q in plano(o): B._attr(q.data, "zona", v); q["zf"] = 1
    return o
def zfun(o, f):
    for q in plano(o): zona(q, f); q["zf"] = 1
    return o
def rampa(z0, z1): return lambda z: min(1.0, max(0.0, (z - z0) / (z1 - z0)))

def armar(id, objs, eng=None, f=None, largo=0.0, ancla=None, **k):
    """Pieza lista: f(z) = zona de estirado. En piezas laterales 'ancla' es la zona del plano de apoyo (la que no se mueve).
    x.ze = zona de cada enganche que no es arriba/abajo."""
    objs = plano(objs); x = dict(k.pop("extra", {})); eng = list(eng or []); zs = k.pop("ze", {})
    if f:
        for o in objs:
            if o.get("zf"): continue
            if o.get("lin"): zona(o, lambda x, y, z: f(z))
            else: z = [v.co.z for v in o.data.vertices]; B._attr(o.data, "zona", f((min(z) + max(z)) / 2))
        ze = {e[0]: round(zs.get(e[0], f(e[1][2])), 3) for e in eng if e[0] not in ("arriba", "abajo")}
        if ze: x["ze"] = ze
        if ancla is not None: x["ancla"] = ancla
    if "ao" not in k: v = np.array([c for o in objs for c in o.bound_box], np.float32); k["ao"] = float(np.clip(np.linalg.norm(v.max(0) - v.min(0)) * .16, .02, 1.6))
    return Pieza(id, objs, eng, largo=largo if f else 0.0, extra=x, **k)
def pila(L, *otros): return [("abajo", (0, 0, 0)), ("arriba", (0, 0, L))] + list(otros)

# ---- cuerpos basicos
def bl(tam, mt, c=(0, 0, 0), b=0.0, M=None):
    """Bloque achaflanado (44 triangulos)."""
    x, y, z = [t / 2 for t in tam]
    if b <= 0: o = caja("b", tam, mt)
    else:
        b = min(b, x * .9, y * .9, z * .9); vs = []; S = (-1, 1); i = lambda a, s, d, k: ((a > 0) * 4 + (s > 0) * 2 + (d > 0)) * 3 + k
        for a in S:
            for s in S:
                for d in S: vs += [(a * x, s * (y - b), d * (z - b)), (a * (x - b), s * y, d * (z - b)), (a * (x - b), s * (y - b), d * z)]
        fs = []; Q = ((-1, -1), (1, -1), (1, 1), (-1, 1))
        for a in S: fs += [[i(a, s, d, 0) for s, d in Q], [i(s, a, d, 1) for s, d in Q], [i(s, d, a, 2) for s, d in Q]]
        for a in S:
            for s in S: fs += [[i(a, s, -1, 0), i(a, s, -1, 1), i(a, s, 1, 1), i(a, s, 1, 0)], [i(a, -1, s, 0), i(a, -1, s, 2), i(a, 1, s, 2), i(a, 1, s, 0)], [i(-1, a, s, 1), i(-1, a, s, 2), i(1, a, s, 2), i(1, a, s, 1)]]
        for a in S:
            for s in S:
                for d in S: fs.append([i(a, s, d, 0), i(a, s, d, 1), i(a, s, d, 2)])
        out = []
        for f in fs:
            p = [Vector(vs[k]) for k in f]; m = sum(p, Vector()) / len(p); out.append(f if (p[1] - p[0]).cross(p[2] - p[0]).dot(m) > 0 else f[::-1])
        o = obj("b", vs, out, mt, suave=30)
    o.data.transform(Matrix.Translation(c))
    if M is not None: o.data.transform(M)
    o.data.update(); return o

def disco(r, h, mt, lados=24, b=None, z=0.0, M=None):
    """Disco/cilindro cerrado con borde achaflanado, base en z."""
    b = h * .3 if b is None else b; o = torno("d", [(0, z), (r, z), (r, z + h - b), (r - b, z + h), (0, z + h)], mt, lados, suave=30); return poner(o, M) if M is not None else o
def aro(r0, r1, z0, z1, mt, lados=64, b=0.0):
    """Anillo macizo de seccion rectangular."""
    p = [(r0, z0), (r1 - b, z0), (r1, z0 + b), (r1, z1 - b), (r1 - b, z1), (r0, z1), (r0, z0)] if b else [(r0, z0), (r1, z0), (r1, z1), (r0, z1), (r0, z0)]
    return torno("a", p, mt, lados, suave=30)
def esf(r, mt, c=(0, 0, 0), lados=24, esc=(1, 1, 1)): return esfera("e", r, mt, c, lados, esc)

def hexa(r, h, mt): return torno("h", [(r, 0), (r, h * .75), (r * .82, h), (0, h)], mt, 6, suave=20)
def pern(Ms, r=.008, h=None, mt="acero"): return repetir(hexa(r, h or r * .8, mt), list(Ms), 20)
def pern_circ(R, z, n, r=.01, mt="acero", fase=0.0, abajo=False): return pern([Rot(fase + 360 * i / n) @ Tr(R, 0, z) @ (Rot(180, "X") if abajo else Matrix()) for i in range(n)], r, mt=mt)
def pern_cil(R, z, n, r=.01, mt="acero", fase=0.0, a1=360.0): return pern([mc(R, fase + a1 * i / n, z) for i in range(n)], r, mt=mt)
def pts_rect(w, h, nx, ny): return [(-w / 2 + w * i / nx, s * h / 2) for i in range(nx + 1) for s in (-1, 1)] + [(s * w / 2, -h / 2 + h * j / ny) for j in range(1, ny) for s in (-1, 1)]
def pern_rect(w, h, nx, ny, r=.006, mt="acero", z=0.0, M=None): M = M if M is not None else Matrix(); return pern([M @ Tr(x, y, z) for x, y in pts_rect(w, h, nx, ny)], r, mt=mt)
def remaches(Ms, r=.005, mt="aluminio"): return repetir(torno("r", [(r, 0), (r * .6, r * .5), (0, r * .62)], mt, 5, suave=60), Ms, 60)
def rem_cil(R, z, n, r=.005, mt="aluminio", a0=0.0, a1=360.0, incl=0.0): return remaches([mc(R, a0 + (a1 - a0) * (i + .5) / n, z, incl) for i in range(n)], r, mt)

def interp(perfil, z):
    for (r0, z0), (r1, z1) in zip(perfil, perfil[1:]):
        if z0 <= z <= z1 and z1 > z0: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return perfil[0][0] if z < perfil[0][1] else perfil[-1][0]
def tramo(perfil, z0, z1): return [(interp(perfil, z0), z0)] + [p for p in perfil if z0 + 1e-4 < p[1] < z1 - 1e-4] + [(interp(perfil, z1), z1)]

def losa(perfil, a0, a1, g, mt, seg=8, b=None, fuera=0.0):
    """Placa curva sobre una superficie de revolucion: perfil [(r,z)] de abajo hacia arriba, angulos en grados, grosor g, canto en bisel b."""
    P = [Vector((r, z)) for r, z in perfil]; n = len(P); b = g if b is None else b; N = []
    for i in range(n): t = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); N.append(Vector((t.y, -t.x)))
    P = [p + q * fuera for p, q in zip(P, N)]; Q = [p + q * g for p, q in zip(P, N)]; Q[0] += (Q[1] - Q[0]).normalized() * b; Q[-1] += (Q[-2] - Q[-1]).normalized() * b
    A0, A1 = gr(a0), gr(a1); rm = max(p.x for p in P); da = b / max(rm, 1e-3); vs = []; m = seg + 1; arc = [0.0]
    for i in range(1, n): arc.append(arc[-1] + (P[i] - P[i - 1]).length)
    for F, x0, x1 in ((P, A0, A1), (Q, A0 + da, A1 - da)):
        for p in F:
            for k in range(m): a = x0 + (x1 - x0) * k / seg; vs.append((p.x * math.cos(a), p.x * math.sin(a), p.y))
    o = m * n; fs = []; uv = []; U = lambda i, k: (rm * (A0 + (A1 - A0) * k / seg), arc[i])
    for i in range(n - 1):
        for k in range(seg): fs.append((o + i * m + k, o + i * m + k + 1, o + (i + 1) * m + k + 1, o + (i + 1) * m + k)); uv.append((U(i, k), U(i, k + 1), U(i + 1, k + 1), U(i + 1, k)))
    def canto(a, c, ua, uc): fs.append((a, c, c + o, a + o)); uv.append((ua, uc, (uc[0], uc[1] + g), (ua[0], ua[1] + g)))
    for k in range(seg): canto(k, k + 1, U(0, k), U(0, k + 1)); canto((n - 1) * m + k + 1, (n - 1) * m + k, U(n - 1, k + 1), U(n - 1, k))
    for i in range(n - 1): canto((i + 1) * m, i * m, U(i + 1, 0), U(i, 0)); canto(i * m + seg, (i + 1) * m + seg, U(i, seg), U(i + 1, seg))
    return obj("losa", vs, fs, mt, uv, suave=30)

def arrugar(o, amp, esc=.15, sem=0.0, ejes=(1, 1, 1)):
    """Ondula la superficie a lo largo de sus normales (manta termica, telas, chapa golpeada)."""
    me = o.data; q = Vector((sem * 7.3, sem * 3.1, sem * 5.7)); D = []
    for v in me.vertices: p = v.co / esc + q; D.append(v.normal * ((noise.noise(p) + .5 * noise.noise(p * 2.3)) * amp))
    for v, d in zip(me.vertices, D): v.co += Vector((d.x * ejes[0], d.y * ejes[1], d.z * ejes[2]))
    me.update(); return o

def caja_mli(tam, mt="mli_oro", c=(0, 0, 0), n=5, rho=None, amp=None, esc=None, sem=0.0, M=None, suave=50):
    """Caja envuelta en manta termica: cantos blandos y caras onduladas."""
    h = [t / 2 for t in tam]; m = min(h); rho = min(rho or m * .16, m * .8); amp = m * .035 if amp is None else amp; esc = esc or max(h) * .55; G = []
    for e in h: k = max(2, round(n * e / max(h))); G.append([-e] + [-(e - rho) + 2 * (e - rho) * i / k for i in range(k + 1)] + [e])
    D, vs, fs = {}, [], []
    def V(p):
        k = tuple(round(c * 1e5) for c in p)
        if k not in D: D[k] = len(vs); vs.append(Vector(p))
        return D[k]
    for ax in range(3):
        u, w = (ax + 1) % 3, (ax + 2) % 3
        for s in (-1, 1):
            for i in range(len(G[u]) - 1):
                for j in range(len(G[w]) - 1):
                    q = []
                    for a, d in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)): p = [0, 0, 0]; p[ax] = s * h[ax]; p[u] = G[u][a]; p[w] = G[w][d]; q.append(V(p))
                    fs.append(q if s > 0 else q[::-1])
    out = []
    for p in vs:
        q = Vector([max(-(e - rho), min(e - rho, a)) for a, e in zip(p, h)]); d = (p - q).normalized(); r = q + d * rho; f = r / esc + Vector((sem * 7.7, sem * 3.3, sem)); out.append(r + d * (noise.noise(f) + .5 * noise.noise(f * 2.7)) * amp)
    o = obj("mli", out, fs, mt, suave=suave); o.data.transform(Matrix.Translation(c))
    if M is not None: o.data.transform(M)
    o.data.update(); return o

def loft(secs, mt, cerrado=True, tapas=(True, True), suave=40):
    """Une secciones (listas de puntos 3D con igual cantidad). cerrado: cada seccion es un lazo."""
    m = len(secs[0]); vs = [p for s in secs for p in s]; fs, uv = [], []; mm = m if cerrado else m - 1; U = [0.0]; W = [0.0]; g = max(secs, key=lambda s: sum((Vector(s[(i + 1) % m]) - Vector(s[i])).length for i in range(m)))
    for i in range(1, m + 1): U.append(U[-1] + (Vector(g[i % m]) - Vector(g[i - 1])).length)
    for i in range(1, len(secs)): W.append(W[-1] + max((Vector(a) - Vector(b)).length for a, b in zip(secs[i], secs[i - 1])))
    for i in range(len(secs) - 1):
        for k in range(mm): k2 = (k + 1) % m; fs.append((i * m + k, i * m + k2, (i + 1) * m + k2, (i + 1) * m + k)); uv.append(((U[k], W[i]), (U[k + 1], W[i]), (U[k + 1], W[i + 1]), (U[k], W[i + 1])))
    if cerrado:
        for t, f in ((tapas[0], tuple(range(m))[::-1]), (tapas[1], tuple(range((len(secs) - 1) * m, len(secs) * m)))):
            if t: fs.append(f); uv.append([(U[j % m], 0) for j in f])
    o = obj("loft", vs, fs, mt, uv, suave=suave)
    if cerrado and all(tapas): arreglar_normales(o); sombreado(o, suave)
    return o
def suelda(o, d=1e-5):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

# ---- plomeria y electricidad
def bez(p0, n0, p1, n1, t=.5, n=10):
    p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).length * t; a, b = p0 + Vector(n0).normalized() * d, p1 + Vector(n1).normalized() * d
    return [p0 * (1 - s) ** 3 + a * 3 * s * (1 - s) ** 2 + b * 3 * s * s * (1 - s) + p1 * s ** 3 for s in (i / n for i in range(n + 1))]
def cable(p0, n0, p1, n1, r=.004, mt="cinta_aislante", t=.5, n=10, lados=6): return tubo("cable", bez(p0, n0, p1, n1, t, n), r, mt, lados)
def reparto(pts, n, f0=.5):
    """n marcos repartidos a lo largo de una polilinea (Z local = tangente)."""
    P = [Vector(p) for p in pts]; L = [0.0]; M = []
    for a, b in zip(P, P[1:]): L.append(L[-1] + (b - a).length)
    for i in range(n): s = L[-1] * (i + f0) / n; k = max(j for j in range(len(P) - 1) if L[j] <= s + 1e-9); t = (s - L[k]) / max(1e-9, L[k + 1] - L[k]); M.append(marco(P[k].lerp(P[k + 1], t), P[k + 1] - P[k]))
    return M
def precintos(pts, r, n, mt="cuerda"):
    """Ataduras de un mazo de cables."""
    return repetir(torno("p", [(r * 1.0, -r * .35), (r * 1.22, -r * .3), (r * 1.22, r * .3), (r * 1.0, r * .35)], mt, 8, suave=60), reparto(pts, n), 60)
def mazo(pts, r, mt="cinta_aislante", n=6, curva=0.0, lados=8, sujeta="cuerda"): return [tubo("mazo", pts, r, mt, lados, curva=curva)] + ([precintos(pts, r, n, sujeta)] if n else [])
def tuerca(M, r, mt="acero"): return repetir(torno("t", [(r * .7, -r * .9), (r * 1.55, -r * .9), (r * 1.7, -r * .7), (r * 1.7, r * .5), (r * 1.4, r * .8), (r * .9, r * .9)], mt, 6, suave=25), M, 25)
def cano(pts, r, mt="acero", curva=None, lados=10, tuercas=(True, True), mtu="acero_oscuro"):
    """Tuberia rigida con codos y tuercas en las puntas."""
    P = [Vector(p) for p in pts]; curva = r * 3 if curva is None else curva; M = []
    if tuercas[0]: M.append(marco(P[0] + (P[1] - P[0]).normalized() * r * .9, P[1] - P[0]))
    if tuercas[1]: M.append(marco(P[-1] + (P[-2] - P[-1]).normalized() * r * .9, P[-2] - P[-1]))
    return [tubo("cano", P, r, mt, lados, curva=curva, seg=4)] + ([tuerca(M, r, mtu)] if M else [])
def conector(r=.012, mt="aluminio_oro", M=None, lados=10, mb="aluminio_cepillado"):
    """Conector circular con brida cuadrada, tuerca y cubierta; sale hacia +Z local (largo 2,7 r)."""
    O = [bl((r * 2.7, r * 2.7, r * .4), mb, (0, 0, r * .2), r * .12), torno("c", [(r * 1.05, r * .3), (r * 1.05, r * 1.35), (r * .8, r * 1.5), (r * .66, r * 2.4), (r * .4, r * 2.7), (0, r * 2.7)], mt, lados, suave=28)]
    return poner(O, M) if M is not None else O
def valvula(r=.02, mt="acero", M=None, volante=True, mv="plastico_rojo"):
    O = [esf(r, mt, lados=12), poner(torno("v", [(r * .5, -r * 1.6), (r * .5, r * 1.6)], mt, 10), Rot(90, "Y")), torno("v", [(r * .45, 0), (r * .45, r * 1.7), (r * .7, r * 1.8), (r * .7, r * 2.4), (0, r * 2.4)], "acero_oscuro", 8, suave=30)]
    if volante: O.append(poner(toro("v", r * 1.1, r * .16, mv, 0, 16, 6), Tr(0, 0, r * 2.7))); O.append(bl((r * 2.1, r * .25, r * .16), mv, (0, 0, r * 2.7)))
    return poner(O, M) if M is not None else O
def aletas(w, h, alto, n, esp, mt, M=None):
    """Disipador: n aletas a lo largo de Y local sobre el plano z=0."""
    o = repetir(bl((esp, h, alto), mt, (0, 0, alto / 2)), [Tr(-w / 2 + w * (i + .5) / n, 0, 0) for i in range(n)]); return poner(o, M) if M is not None else o
def caja_elec(w, h, d, mt="aluminio_negro", con=2, rc=None, alet=0, pies=True, tapa=None, mcon="aluminio_oro", M=None, lado=-1, raro=None):
    """Caja electronica: chasis, tapa atornillada, patas de montaje, conectores en el canto y opcion de disipador. Base z=0, crece +Z.
    raro: indice de un conector reemplazado (otro material)."""
    k = min(w, h, d); b = k * .05; O = [bl((w, h, d * .9), mt, (0, 0, d * .45), b), bl((w * .94, h * .94, d * .1), tapa or mt, (0, 0, d * .93), b * .5)]; rp = min(k * .05, .006)
    O.append(pern([Tr(x, y, d * .98) for x, y in pts_rect(w * .84, h * .84, 2 if w > h * 1.3 else 1, 2 if h > w * 1.3 else 1)], rp, mt="acero"))
    if pies: O += [repetir(bl((w * .16, h + k * .3, d * .06), mt, (0, 0, d * .03), b * .3), [Tr(s * w * .34, 0, 0) for s in (-1, 1)]), pern([Tr(s * w * .34, t * (h / 2 + k * .085), d * .06) for s in (-1, 1) for t in (-1, 1)], rp * 1.2)]
    rc = rc or min(d * .24, w / max(con, 1) * .3)
    for i in range(con): O += conector(rc, "acero_oscuro" if i == raro else mcon, Tr(-w / 2 + w * (i + .5) / con, lado * h / 2, d * .45) @ Rot(-90 * lado, "X"))
    if alet: O.append(aletas(w * .9, h * .86, d * .22, alet, w * .9 / alet * .28, mt, Tr(0, 0, d * .97)))
    return poner(O, M) if M is not None else O
def asa(l, alto, r, mt="pintura_amarilla", M=None, pies=True, n=0):
    """Pasamanos: barra a lo largo de X local separada 'alto' del plano z=0."""
    O = [tubo("asa", [(-l / 2, 0, 0), (-l / 2, 0, alto), (l / 2, 0, alto), (l / 2, 0, 0)], r, mt, 8, curva=alto * .5, seg=3)]
    if pies: O.append(repetir(disco(r * 2.2, r * 1.2, "aluminio", 10), [Tr(s * l / 2) for s in (-1, 1)]))
    if n: O.append(repetir(torno("p", [(r * .8, 0), (r * .8, alto)], mt, 6), [Tr(-l / 2 + l * (i + 1) / (n + 1)) for i in range(n)]))
    return poner(O, M) if M is not None else O
def tobera(rg, rs, L, mt="niobio", lados=16, n=7, M=None):
    """Campana chica: garganta en z=0, salida en z=L (el gas sale hacia +Z). Interior oscuro visible."""
    p = [(rg + (rs - rg) * (1 - (1 - i / n) ** 1.8), L * i / n) for i in range(n + 1)]; g = rs * .05
    O = [torno("t", [(r + g, z) for r, z in p] + [(rs, L)], mt, lados, suave=50), torno("t", p[::-1] + [(0, 0)], "hollin", lados, suave=50), torno("t", [(rg * .9, -L * .28), (rg * 1.5, -L * .24), (rg * 1.5, -L * .06), (rg + g, 0)], mt, lados, suave=35)]
    return poner(O, M) if M is not None else O
def tanque_esf(r, mt="titanio", M=None, lados=32, banda=True, boca=True):
    O = [esf(r, mt, lados=lados)]
    if banda: O.append(torno("b", [(r * .985, -r * .035), (r * 1.015, -r * .03), (r * 1.015, r * .03), (r * .985, r * .035)], mt, lados))
    if boca: O += [torno("b", [(r * .16, r * .95), (r * .16, r * 1.03), (r * .1, r * 1.05), (r * .1, r * 1.14), (0, r * 1.14)], "acero", 12, suave=30), torno("b", [(0, -r * 1.12), (r * .1, -r * 1.12), (r * .1, -r * 1.02), (r * .16, -r * 1.0), (r * .16, -r * .95)], "acero", 12, suave=30)]
    return poner(O, M) if M is not None else O
def botella(r, L, mt="carbono", M=None, lados=24, valv=True, mb="aluminio"):
    """Botella a presion con domos: base en z=0, boca arriba."""
    n = 6; d = r * .62; p = [(r * math.sin(math.pi / 2 * i / n), d - d * math.cos(math.pi / 2 * i / n)) for i in range(n + 1)] + [(r * math.cos(math.pi / 2 * i / n), L - d + d * math.sin(math.pi / 2 * i / n)) for i in range(n)] + [(r * .2, L)]
    O = [torno("b", p, mt, lados, suave=50), torno("b", [(r * .24, L - d * .06), (r * .24, L + r * .06), (r * .15, L + r * .1), (r * .15, L + r * .3), (0, L + r * .3)], mb, 12, suave=30)]
    if valv: O.append(bl((r * .5, r * .3, r * .22), "laton", (0, 0, L + r * .34), r * .04))
    return poner(O, M) if M is not None else O
def ventana_red(r, mt="aluminio", vid="vidrio_oscuro", n=12, alto=None, M=None, lados=32, ancho=.28):
    """Ojo de buey: marco atornillado con vidrio hundido, base en z=0."""
    h = alto or r * .22; w = r * (1 + ancho); O = [torno("v", [(w * 1.02, -h), (w, 0), (w, h * .75), (w - h * .25, h), (r * 1.03, h), (r, h * .8), (r, h * .25)], mt, lados, suave=30), torno("v", [(r, h * .3), (0, h * .3)], vid, lados), pern([Rot(360 * i / n) @ Tr((w + r) / 2 * .995, 0, h) for i in range(n)], r * .05)]
    return poner(O, M) if M is not None else O
def rect_red(w, h, r, n=4):
    """Contorno rectangular de esquinas redondeadas (antihorario)."""
    P = []
    for cx, cy, a in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): P += [(cx + r * math.cos(gr(a + 90 * i / n)), cy + r * math.sin(gr(a + 90 * i / n))) for i in range(n + 1)]
    return P
def marco2d(ext, inte, g, mt, bisel=0.0, z=0.0, M=None):
    o = placa("m", ext, g, mt, "XY", bisel, [inte] if inte else ()); o.data.transform(Tr(0, 0, z + g / 2)); o.data.update(); return poner(o, M) if M is not None else o
def plancha(cont, g, mt, bisel=0.0, z=0.0, M=None): return marco2d(cont, None, g, mt, bisel, z, M)

# ---- remiendos, suciedad pegada y calcomanias
def cinta(w, h, mt="mli_ambar", M=None, g=.0012, sem=0, fuera=.0004):
    """Trozo de cinta o parche pegado a mano: puntas desparejas."""
    r = random.Random(sem); n = 4; P = [(-w / 2 + r.uniform(-.05, .05) * h, -h / 2 + h * i / n) for i in range(n + 1)][::-1] + [(w / 2 + r.uniform(-.05, .08) * h, -h / 2 + h * i / n) for i in range(n + 1)]
    vs = [(x, y, 0) for x, y in P] + [(x * .995, y * .99, g) for x, y in P]; m = len(P); o = obj("cinta", vs, [tuple(range(m, 2 * m))] + [(i, (i + 1) % m, (i + 1) % m + m, i + m) for i in range(m)], mt, suave=20); o.data.transform(Rot(r.uniform(-4, 4))); o.data.transform(Tr(0, 0, fuera)); o.data.update()
    return poner(o, M) if M is not None else o
def cinta_cil(R, ang, z, w, h, mt="mli_ambar", giro=0.0, g=.0015, sem=0, incl=0.0, seg=6):
    """Parche curvado sobre un cilindro (o cono de semiangulo incl); ang y giro en grados."""
    r = random.Random(sem); gg = gr(giro + r.uniform(-3, 3)); vs, fs = [], []; m = seg + 1; si, ci = math.sin(gr(incl)), math.cos(gr(incl)); J = [[r.uniform(-.02, .02) * h for _ in range(2)] for _ in range(3)]
    for e in (0, 1):
        for j in range(3):
            for i in range(m):
                x = (-w / 2 + w * i / seg) * (1 - .006 * e) + (J[j][0] if i == 0 else J[j][1] if i == seg else 0); y = (-h / 2 + h * j / 2) * (1 - .02 * e); X, Y = x * math.cos(gg) - y * math.sin(gg), x * math.sin(gg) + y * math.cos(gg)
                q = R - Y * si + (.0006 + g * e) * ci; a = gr(ang) + X / R; vs.append((q * math.cos(a), q * math.sin(a), z + Y * ci + g * e * si))
    o = 3 * m
    for j in range(2):
        for i in range(seg): fs.append((o + j * m + i, o + j * m + i + 1, o + (j + 1) * m + i + 1, o + (j + 1) * m + i))
    L = list(range(m)) + [m + seg] + list(range(2 * m + seg, 2 * m - 1, -1)) + [m]
    for a, b in zip(L, L[1:] + L[:1]): fs.append((a, b, b + o, a + o))
    return obj("parche", vs, fs, mt, suave=25)
def cal(nombre, p, n, alto, giro=0.0): return calco(nombre, tuple(p), tuple(n), alto, gr(giro))
def calm(nombre, M, alto, x=0.0, y=0.0, z=0.0, giro=0.0):
    """Calcomania en el plano local XY de un marco (x derecha, y arriba)."""
    M = M @ Tr(x, y, z) @ Rot(giro); w = alto * B._calco_uv(nombre)[4]; e = max(.0004, alto * .004); return B._calco_malla(nombre, 1, 1, lambda a, b: M @ Vector(((a - .5) * w, (b - .5) * alto, e)))
def calc(nombre, R, ang, z, alto, giro=0.0, R2=None, z2=None): return calco_cil(nombre, R, gr(ang), z, alto, gr(giro), R2=R2, z2=z2)
def texto(s, alto, mt, M=None, res=1, g=.0006):
    """Letras de molde como malla plana (rotulos cortos que no estan en el atlas de calcomanias)."""
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = alto * 1.4; c.resolution_u = res; c.align_x = "CENTER"; c.align_y = "CENTER"; o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o)
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); bpy.data.objects.remove(o); bpy.data.curves.remove(c)
    q = obj("t", [v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons], mt, suave=20); bpy.data.meshes.remove(me); q.data.transform(Tr(0, 0, g)); return poner(q, M) if M is not None else q

def celdas(w, h, mt="panel_solar", c=(0, 0, 0), paso=.125, M=None):
    """Rectangulo de celdas solares en el plano XY con la trama de la textura ajustada a un numero entero de celdas."""
    a, b = max(1, round(w / paso)) * paso, max(1, round(h / paso)) * paso; o = obj("celdas", [(c[0] - w / 2, c[1] - h / 2, c[2]), (c[0] + w / 2, c[1] - h / 2, c[2]), (c[0] + w / 2, c[1] + h / 2, c[2]), (c[0] - w / 2, c[1] + h / 2, c[2])], [(0, 1, 2, 3)], mt, [((0, 0), (a, 0), (a, b), (0, b))]); return poner(o, M) if M is not None else o

# ---- paquete: registro de piezas, hojas de contacto y exportacion
class Paquete:
    def __init__(s, nombre): s.n = nombre; s.f = {}; s.v = {}
    def pieza(s, id, vista=None):
        def d(f): s.f[id] = f; s.v[id] = vista; return f
        return d
    def hacer(s, id): r = s.f[id](); return list(r) if isinstance(r, (list, tuple)) else [r]
    def main(s):
        a = sys.argv[1:]; limpiar()
        if a and a[0] == "ver":
            o = dict(x.split("=") for x in a[1:] if "=" in x); ids = [x for x in a[1:] if "=" not in x] or list(s.f); it = []
            for i in ids:
                t = time.time(); P = s.hacer(i); print(f"  {i:22s} " + " ".join(f"{p.n.split('__')[-1] if k else 'fija'}:{tris(p.o)}" for k, p in enumerate(P)) + f"  {time.time()-t:.1f}s", flush=True); it += s.v[i](P) if s.v[i] else armado(P)
            f = os.path.join(os.environ.get("HOJAS", tempfile.gettempdir()), o.get("sal", s.n) + ".jpg"); n = int(o.get("cols", min(len(it), 4))); hoja(it, f, cols=n, celda=int(o.get("celda", 300)), muestras=int(o.get("m", 12)), az=float(o.get("az", 35)), el=float(o.get("el", 16))); print(f)
        else:
            P = []
            for i in (a or s.f): P += s.hacer(i)
            exportar(s.n if not a else "prueba_" + s.n, P, blend=s.n if not a else None, ao_muestras=int(os.environ.get("AO", "32")))
def tris(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
def armado(P):
    """Conjunto para las hojas: coloca cada sub-malla en su enganche (y encadena los tramos por 'sig')."""
    m = P[0]; sub = {p.n.split("__")[1]: p for p in P[1:] if p.n.startswith(m.n + "__")}; L = [m]; usados = set()
    try: alas = pieza_cat(m.n).get("x", {}).get("alas")
    except KeyError: alas = None
    alas = m.x.get("tramos") or alas or 1; mat4 = lambda e: Matrix.Translation(e[1]) @ (e[2].to_matrix().to_4x4() if len(e) > 2 and e[2] else Matrix())
    def add(p, M, k=1):
        L.append((p, tuple(M.to_translation()), tuple(M.to_euler()))); s = [e for e in p.e if e[0] == "sig"]
        if s and k < alas: add(p, M @ mat4(s[0]), k + 1)
    for e in m.e:
        n = e[0].rstrip("0123456789"); g = m.x.get("gajos", 1)
        if n in sub:
            usados.add(n)
            for j in range(g): add(sub[n], mat4(e) @ Rot(360 * j / g))
    for n, p in sub.items():
        if n not in usados: L.append(p)
    return [(m.n, L)] + [x for x in P[1:] if not x.n.startswith(m.n + "__")]

# ========================================================== AVIONICA ==========================================================
P = Paquete("avionica")

@P.pieza("imu")
def imu():
    D, L = medidas("imu"); O = [bl((.012, D * .98, L * .98), "aluminio", (.003, 0, 0), .003)]; X = (1, 0, 0)
    O.append(bl((.062, .150, .108), "aluminio_oro", (.040, 0, 0), .010))
    O.append(poner(torno("c", [(.048, 0), (.048, .012), (.045, .016), (.031, .018), (.031, .022), (0, .022)], "aluminio_negro", 32, suave=30), marco((.071, 0, .004), X))); O.append(pern([marco((.0885, 0, .004), X) @ Rot(45 * i) @ Tr(.038, 0, 0) for i in range(8)], .0030))
    O.append(pern([marco((.009, s * .088, t * .058), X) for s in (-1, 1) for t in (-1, 1)], .0055)); O.append(pern([marco((.071, s * .066, t * .044), X) for s in (-1, 1) for t in (-1, 1)], .0035))
    for s in (-1, 1): O += conector(.012, "aluminio_oro" if s < 0 else "acero_oscuro", marco((.040, s * .042, -.054), (0, 0, -1), X))
    O += [cable((.040, -.042, -.084), (0, 0, -1), (.004, -.075, -.066), (1, 0, .2), .0055, t=.9), tubo("m", bez((.012, .098, .02), X, (.03, .075, .03), (0, 1, 0), .6, 8), .003, "cobre", 6)]
    M = marco((.0712, -.055, -.036), X); O += [calm("placa_general", marco((.0712, .0, -.0505), X), .001) if False else None, calm("inspeccion", marco((.071, .052, -.030), X), .011, giro=3), calm("serie_2", marco((.071, -.052, .040), X), .006), calm("mira", marco((.0932, 0, .004), X), .044), calm("flecha", marco((.071, -.058, -.012), X), .008, giro=90)]
    O += [cinta(.030, .010, "mli_ambar", marco((.071, .058, .012), X) @ Rot(80), sem=3), calm("rasponazo_1", marco((.0095, .0, -.062), X), .012)]
    return [armar("imu", O)]

if __name__ == "__main__": P.main()

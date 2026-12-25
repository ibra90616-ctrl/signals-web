#!/usr/bin/env python3
"""Paquete "estacion": modulos, vigas, alas solares, radiadores y accesorios de una estacion espacial grande, a escala real.
Usa el KIT de piezas_avionica.py y las piezas comunes de piezas_tripulacion.py, piezas_aterrizaje.py y piezas_cargas.py.
Uso: python3 piezas_estacion.py  |  python3 piezas_estacion.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_cargas import *   # trae piezas_avionica (KIT), piezas_tripulacion y piezas_aterrizaje
import piezas_avionica as KIT, piezas_tripulacion as KT, piezas_aterrizaje as KA, piezas_cargas as KC, ignis_bl as IB
from mathutils.bvhtree import BVHTree
# ---- sombra horneada: Cycles la mide en las esquinas, y en vigas y chapas largas las esquinas quedan adentro de una cartela o contra un marco:
# la cara entera salia negra (y el motor le suma mugre). Aca se mide tambien adentro de cada cara larga y se aclaran las esquinas que mentian.
_hornear = IB.hornear_ao
def hornear_ao(o, dist, muestras=48, suelo=False):
    _hornear(o, dist, muestras, suelo); me = o.data; nl = len(me.loops); a = np.empty(nl * 4, np.float32); ca = me.color_attributes["AO"]; ca.data.foreach_get("color", a); a = a.reshape(-1, 4); me.calc_loop_triangles()
    V = [v.co.copy() for v in me.vertices]; B = BVHTree.FromPolygons(V, [tuple(t.vertices) for t in me.loop_triangles]); q = random.Random(5); G = 12
    rayo = [(math.sqrt((i + .5) / G), i * 2.39996) for i in range(G)]   # hemisferio ponderado por el coseno
    for p in me.polygons:
        L = list(p.loop_indices); vs = [V[i] for i in p.vertices]; w = min(1.0, max(0.0, (max((vs[i] - vs[i - 1]).length for i in range(len(vs))) - .12) / .33))
        if w <= 0 or min(a[i, 0] for i in L) > .6: continue
        c = sum(vs, Vector()) / len(vs); n = p.normal; x = n.orthogonal().normalized(); y = n.cross(x)
        for i, v in zip(L, vs):
            if a[i, 0] > .9: continue
            ab = []
            for t in (.2, .45, .75):
                o_ = v.lerp(c, t) + n * 3e-4; g = q.random() * TAU; ab.append(sum(B.ray_cast(o_, x * (r * math.cos(b + g)) + y * (r * math.sin(b + g)) + n * math.sqrt(max(0.0, 1 - r * r)), dist)[0] is None for r, b in rayo) / G)
            a[i, :3] = max(a[i, 0], a[i, 0] * (1 - w) + w * sum(sorted(ab)[1:]) / 2)   # se descarta el peor de los tres: puede haber caido tapado
    ca.data.foreach_set("color", a.ravel()); me.update(); return a[:, 0]
IB.hornear_ao = hornear_ao
# ---- version economica de lo que mas se repite (cada modulo lleva cientos): mismos nombres y medidas que el KIT, menos triangulos
_disco, _tobera = KIT.disco, KIT.tobera
def hexa(r, h, mt):
    n = 6 if r >= .016 else 5; vs = [(k * math.cos(TAU * i / n), k * math.sin(TAU * i / n), z) for k, z in ((r, 0), (r * .86, h)) for i in range(n)]
    return obj("h", vs, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))], mt, suave=20)
def disco(r, h, mt, lados=24, b=None, z=0.0, M=None): return _disco(r, h, mt, max(8, min(lados, int(10 + r * 42))), b, z, M)
def asa(l, alto, r, mt="pintura_amarilla", M=None, pies=True, n=0):
    z0 = r * .3 if pies else 0; O = [tubo("asa", [(-l / 2, 0, z0), (-l / 2, 0, alto), (l / 2, 0, alto), (l / 2, 0, z0)], r, mt, 6, curva=alto * .45, seg=1)]
    if pies: O.append(repetir(torno("d", [(r * 2.2, 0), (r * 2.0, r * 1.1), (0, r * 1.1)], "aluminio", 8, suave=30), [Tr(s * l / 2) for s in (-1, 1)]))
    if n: O.append(repetir(torno("p", [(r * .8, 0), (r * .8, alto)], mt, 6), [Tr(-l / 2 + l * (i + 1) / (n + 1)) for i in range(n)]))
    return poner(O, M) if M is not None else O
def conector(r=.012, mt="aluminio_oro", M=None, lados=8, mb="aluminio_cepillado"):
    O = [bl((r * 2.7, r * 2.7, r * .4), mb, (0, 0, r * .2)), torno("c", [(r * 1.05, r * .3), (r * 1.05, r * 1.4), (r * .66, r * 1.5), (r * .6, r * 2.6), (0, r * 2.7)], mt, lados, suave=28)]; return poner(O, M) if M is not None else O
def ventana_red(r, mt="aluminio", vid="vidrio_oscuro", n=12, alto=None, M=None, lados=32, ancho=.28):
    h = alto or r * .22; w = r * (1 + ancho); k = int(14 + r * 40); O = [torno("v", [(w * 1.02, -h), (w, h * .75), (w - h * .25, h), (r * 1.03, h), (r, h * .25)], mt, k, suave=30), torno("v", [(r, h * .3), (0, h * .3)], vid, k), pern([Rot(360 * i / min(n, 8)) @ Tr((w + r) / 2 * .995, 0, h) for i in range(min(n, 8))], r * .055)]
    return poner(O, M) if M is not None else O
def tobera(rg, rs, L, mt="niobio", lados=16, n=7, M=None):
    if rs > .07: return _tobera(rg, rs, L, mt, lados, n, M)
    g = rs * .06; O = [torno("t", [(rg * 1.4, -L * .10), (rg + (rs - rg) * .62 + g, L * .45), (rs + g, L), (rs, L)], mt, 8, suave=50), torno("t", [(rs, L), (rg + (rs - rg) * .6, L * .42), (0, 0)], "hollin", 8, suave=50)]; return poner(O, M) if M is not None else O
def munon(R, a, z, r=.06, l=.20): return [poner(torno("m", [(r * 1.9, -.03), (r * 1.9, .03), (r * 1.2, .06), (r, .07), (r, l - .01), (r - .01, l), (0, l)], ["aluminio", "aluminio", "aluminio", "titanio", "titanio", "titanio"], 14, suave=30), mc(R, a, z))]
for _m in (KIT, KT, KA, KC):
    for _n in ("hexa", "disco", "asa", "conector", "ventana_red", "tobera", "munon"):
        if hasattr(_m, _n): setattr(_m, _n, globals()[_n])
P = Paquete("estacion")
X = (1, 0, 0); Y = (0, 1, 0); Z = (0, 0, 1)
VIEJOS = ("pintura_crema", "pintura_vieja", "librea_mate", "pintura_crema", "pintura_gris")   # paneles repuestos o descoloridos

# =========================================================== comunes de modulos ===========================================================
def coraza(R, zs, n, f, mt="librea", sem=0, salta=(), raros=None, g=.020, seg=6, junta="pintura_gris_osc", fase=0.0, mezcla=.14, hueco=.35, per=True, a0=0.0, a1=360.0):
    """Escudo de micrometeoritos: paneles curvos atornillados por filas sobre un casco oscuro. La cara exterior queda en el radio R."""
    r = random.Random(sem); h = (a1 - a0) / n; todo = a1 - a0 > 359; O = [lin(torno("c", [(R - g - .002, zs[0]), (R - g - .002, zs[-1])], junta, 72))] if todo else []
    for k in range(len(zs) - 1):
        G = {}
        for i in range(n):
            if (k, i) in salta: continue
            m = (raros or {}).get((k, i)) or (r.choice(VIEJOS) if r.random() < mezcla else mt); G.setdefault((m, r.choice((0, 0, .003))), []).append(Rot(a0 + fase + h * i))
        for (m, e), Ms in G.items(): O.append(lin(repetir(losa([(R - g, zs[k] + .010), (R - g, zs[k + 1] - .010)], hueco, h - hueco, g - .003 + e, m, seg, .007), Ms, 30)))
        if per:
            for z in (zs[k] + .055, zs[k + 1] - .055): O.append(zc(pern([mc(R - .004, a0 + fase + h * i + d, z) for i in range(n) if (k, i) not in salta for d in (1.6, h - 1.6)], .013, mt="aluminio_cepillado"), f(z)))
    return O

def manta_cil(perfil, a0, a1, na, amp, mt, sem=0, qa=0, qz_=0, prof=.012, borde=.03, fuera=0.0):
    """Manta termica sobre una superficie de revolucion: perfil [(r, z)] ya subdividido, con pespuntes cada qa grados y qz_ filas, y bordes metidos."""
    P_ = [Vector(p) for p in perfil]; m = len(P_); vs, fs, uv = [], [], []; arc = [0.0]; cer = a1 - a0 > 359.5; nn = na if cer else na + 1; rm = max(p.x for p in P_)
    for i in range(1, m): arc.append(arc[-1] + (P_[i] - P_[i - 1]).length)
    for j, p in enumerate(P_):
        t = (P_[min(j + 1, m - 1)] - P_[max(j - 1, 0)]).normalized(); n = Vector((t.y, -t.x))
        for i in range(nn):
            a = a0 + (a1 - a0) * i / na; q = Vector((math.cos(gr(a)) * p.x, math.sin(gr(a)) * p.x, p.y)); d = amp * (noise.noise(q * 3.1 + Vector((sem * 5.1, sem, 0))) + .55 * noise.noise(q * 8.3 + Vector((0, sem * 3.7, sem)))) + fuera
            if qa: d -= prof * max(0, 1 - abs(((a - a0) / qa + .5) % 1 - .5) * qa / (a1 - a0) * na * 1.01)
            if qz_ and j % qz_ == 0: d -= prof
            if j in (0, m - 1) or (not cer and i in (0, nn - 1)): d -= borde
            u = p + n * d; vs.append((u.x * math.cos(gr(a)), u.x * math.sin(gr(a)), u.y))
    for j in range(m - 1):
        for i in range(na): i2 = (i + 1) % nn if cer else i + 1; fs.append((j * nn + i, j * nn + i2, (j + 1) * nn + i2, (j + 1) * nn + i)); s = gr(a1 - a0) * rm / na; uv.append(((i * s, arc[j]), ((i + 1) * s, arc[j]), ((i + 1) * s, arc[j + 1]), (i * s, arc[j + 1])))
    return obj("manta", vs, fs, mt, uv, suave=55)
def rec(r0, z0, r1, z1, n): return [(r0 + (r1 - r0) * i / n, z0 + (z1 - z0) * i / n) for i in range(n + 1)]
def pano(a, b, c, d, nu, nv, amp, mt, sem=0, comba=0.0):
    """Manta plana entre cuatro esquinas (a b c d en sentido antihorario mirada desde afuera), ondulada y tensa en los bordes."""
    a, b, c, d = map(Vector, (a, b, c, d)); n = (b - a).cross(d - a).normalized(); vs, fs, uv = [], [], []; w, h = (b - a).length, (d - a).length
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv; p = a.lerp(b, u).lerp(d.lerp(c, u), v); k = min(1, 5 * min(u, 1 - u, v, 1 - v)); vs.append(p + n * (k * amp * (noise.noise(p * 2.6 + Vector((sem * 4.3, 0, sem))) + .6 * noise.noise(p * 6.5 + Vector((sem, sem * 2.7, 0)))) + comba * k))
    for j in range(nv):
        for i in range(nu): q = j * (nu + 1) + i; fs.append((q, q + 1, q + nu + 2, q + nu + 1)); uv.append(((w * i / nu, h * j / nv), (w * (i + 1) / nu, h * j / nv), (w * (i + 1) / nu, h * (j + 1) / nv), (w * i / nu, h * (j + 1) / nv)))
    return obj("manta", vs, fs, mt, uv, suave=60)

@conjunto
def puerto(M, r=1.03, h=.34, sem=0, tapa="pintura_blanca", cuello="aluminio", lados=36):
    """Puerto de atraque grande: cara de union en z = 0 local (mira a +Z), anillo con pernos, guias y escotilla cuadrada hundida."""
    k = r / 1.03; q = random.Random(sem); O = [torno("a", [(r + .06, -h), (r + .06, -.10), (r + .10, -.09), (r + .10, -.012), (r + .085, 0), (r + .045, 0), (r + .018, 0), (r - .03, 0), (r - .03, -.10), (r - .07, -.10), (r - .07, -h + .06), (0, -h + .06)], [cuello, "aluminio", "aluminio", "aluminio", "aluminio_cepillado", "goma", "aluminio_cepillado", "aluminio_cepillado", "aluminio", "pintura_crema", "pintura_crema"], lados, suave=30)]
    B_ = Tr(0, 0, -h + .06); O += [marco2d(rect_red(1.44 * k, 1.44 * k, .28 * k, 3), rect_red(1.26 * k, 1.26 * k, .20 * k, 3), .045, "aluminio", 0, 0, B_), plancha(rect_red(1.235 * k, 1.235 * k, .19 * k, 3), .030, tapa, 0, 0, B_)]
    O += [repetir(bl((1.10 * k, .045, .018), "aluminio", (0, 0, .038), .004), [B_ @ Tr(0, y * k) for y in (-.42, .42)] + [B_ @ Rot(90) @ Tr(0, y * k) for y in (-.42, .42)])] + [disco(.128, .022, "titanio", 16, M=B_ @ Tr(0, .10 * k, .028)), disco(.098, .025, "vidrio_oscuro", 14, M=B_ @ Tr(0, .10 * k, .028)), disco(.12, .035, "aluminio", 14, M=B_ @ Tr(0, -.20 * k, .030)), poner(barra("m", (-.17, 0, 0), (.17, 0, 0), .013, "pintura_amarilla", 8), B_ @ Tr(0, -.20 * k, .080) @ Rot(q.randrange(0, 180)))]
    O += [repetir(torno("d", [(.042, -.17), (.042, -.045), (0, -.034)], "titanio", 7, suave=30), [Rot(45 * i + 11) @ Tr(r - .115) for i in range(8)]), pern_circ(r + .066, -.0005, 16, .012), repetir(bl((.05, .17, .19), "aluminio", (r - .055, 0, -.10)), [Rot(90 * i + 45) for i in range(4)])]
    O += [repetir(bl((.045, .12, .10), "aluminio_negro", (r + .082, 0, -.16)), [Rot(60 * i + 22) for i in range(6)])]
    return poner(O, M)
@conjunto
def puerto_cono(M, r=.70, h=.24, sem=0, mt="aluminio", cuello="mli_plata"):
    """Puerto chico de sonda y cono: cara de union en z = 0 local, garras y cono receptor hundido."""
    O = [torno("a", [(r + .01, -h), (r + .01, -.09), (r + .05, -.08), (r + .05, -.012), (r + .04, 0), (r + .005, 0), (r - .02, 0), (r - .07, 0), (r - .07, -.05), (r - .14, -.06), (.11, -h - .20), (0, -h - .20)], [cuello, mt, mt, mt, "aluminio_cepillado", "goma", "aluminio_cepillado", mt, mt, "aluminio_cepillado", "hollin"], 28, suave=30)]
    O += [repetir(bl((.055, .045, .030), "titanio", (r - .105, 0, -.030)), [Rot(45 * i + 7) for i in range(8)]), pern_circ(r + .028, -.0005, 14, .009), repetir(disco(.018, .05, "titanio", 8, z=-.055), [Rot(120 * i + 40) @ Tr(r - .16) for i in range(3)]), repetir(bl((.05, .10, .07), "aluminio_negro", (r + .045, 0, -.13)), [Rot(60 * i + 15) for i in range(6)])]
    return poner(O, M)

def extremo(R, z, s, h=.95, r=1.03, sem=0, n=12, mt="librea", base="mli_plata", con_puerto=True):
    """Cono de extremo de modulo con el puerto de atraque en la altura z (s = -1 abajo, 1 arriba): paneles, barandas, cajas y cables."""
    q = random.Random(sem * 7 + 3); r0, z0, r1, z1 = r + .10, .17, R - .02, h; O = []; dr, dz = r1 - r0, z1 - z0; nr, nz = dz / math.hypot(dr, dz), -dr / math.hypot(dr, dz)
    pc = lambda a, t, e=0.0: marco(pol(r0 + dr * t + nr * e, a, z0 + dz * t + nz * e), (math.cos(gr(a)) * nr, math.sin(gr(a)) * nr, nz))
    O.append(arrugar(torno("c", rec(r0 - .05, z0 - .06, r1 - .02, z1, 5), base, 48, suave=70), .010, .16, sem)); G = {}
    for i in range(n): G.setdefault("nada" if q.random() < .10 else q.choice(VIEJOS) if q.random() < .15 else mt, []).append(Rot(360 / n * i))
    for m, Ms in G.items():
        if m != "nada": O.append(repetir(losa([(r0, z0), (r1 - .004, z1 - .012)], .5, 360 / n - .5, .018, m, 5, .007), Ms, 30))
    O.append(pern([pc(360 / n * i + d, t, .018) for i in range(n) for d, t in ((3, .06), (360 / n - 3, .06), (2, .94), (360 / n - 2, .94))], .012, mt="aluminio_cepillado"))
    for a in (18, 108, 198, 288): O += asa(.55 * math.hypot(dr, dz), .07, .015, "pintura_amarilla", pc(a, .5, .018) @ Rot(90), n=0)
    for a, w, hh, m in ((60, .52, .34, "pintura_blanca"), (152, .40, .30, "aluminio_negro"), (240, .46, .36, "librea"), (330, .34, .26, "pintura_gris")): O += caja_elec(w, hh, .15, m, 3, M=pc(a, .52, .016), raro=q.randrange(3))
    for a0, a1 in ((66, 78), (146, 134), (246, 262), (324, 312)): O.append(tubo("w", [pc(a0, .30, .04).to_translation(), pc((a0 + a1) / 2, .20, .05).to_translation(), pc(a1, .10, .04).to_translation(), pol(r + .062, a1, .13)], .020, q.choice(("hollin", "plastico_blanco", "goma")), 7, curva=.08))
    O += [cinta(.34, .10, "mli_ambar", pc(q.uniform(85, 100), .6, .0222) @ Rot(q.uniform(-40, 40)), sem=sem + 1), cinta(.26, .10, "cinta_plata", pc(q.uniform(270, 282), .35, .0222) @ Rot(q.uniform(-40, 40)), sem=sem + 2)]
    if con_puerto: O += puerto(marco((0, 0, 0), (0, 0, -1)), r, sem=sem)
    return poner(O, Tr(0, 0, z) if s < 0 else Tr(0, 0, z) @ Rot(180, "X"))

def horadar(o, Rb, ejes, r=1.04):
    """Abre en un casco cilindrico (radio Rb) la boca circular de cada puerto lateral: ejes = [(azimut, altura)]."""
    import bmesh
    b = bmesh.new(); b.from_mesh(o.data)
    for a, z in ejes:
        M = Rot(-a); L_ = lambda v: M @ v.co - Vector((0, 0, z)); D_ = {v: L_(v) for v in b.verts}
        bmesh.ops.delete(b, geom=[q for q in b.faces if all(D_[v].x > 0 for v in q.verts) and sum(math.hypot(D_[v].y, D_[v].z) for v in q.verts) / len(q.verts) < r * .985], context="FACES")
        for v in b.verts:
            q = D_.get(v) or L_(v); d = math.hypot(q.y, q.z)
            if q.x > 0 and 1e-6 < d < r: y, w = q.y / d * r, q.z / d * r; v.co = Rot(a) @ Vector((math.sqrt(max(.01, math.hypot(q.x, q.y) ** 2 - y * y)), y, w)) + Vector((0, 0, z))
    b.to_mesh(o.data); b.free(); o.data.update(); return o
def silla(Rb, a, zc_, r0, x0, r1, mt="mli_plata", amp=.010, sem=0, n=48, m=5, sube=.006):
    """Manta que cierra el cuello de un puerto lateral contra el casco cilindrico de radio Rb."""
    vs, fs, uv = [], [], []
    for j in range(m + 1):
        t = j / m; r = r0 + (r1 - r0) * t
        for i in range(n):
            th = TAU * i / n; u, w = r * math.cos(th), r * math.sin(th); c = math.sqrt(max(.01, Rb * Rb - u * u)) + sube; x = c + (max(x0, c) - c) * (1 - t) ** 1.7; k = math.sin(math.pi * t); x += k * amp * (noise.noise(Vector((u * 5, w * 5, sem * 3.3))) + .4 * abs(math.sin(th * 14 + sem)))
            vs.append(Rot(a) @ Vector((x, u, w)) + Vector((0, 0, zc_)))
    for j in range(m):
        for i in range(n): i2 = (i + 1) % n; fs.append((j * n + i, (j + 1) * n + i, (j + 1) * n + i2, j * n + i2)); s = TAU * r1 / n; uv.append(((i * s, j * .1), (i * s, j * .1 + .1), (i * s + s, j * .1 + .1), (i * s + s, j * .1)))
    return obj("silla", vs, fs, mt, uv, suave=60)

def baranda(R, a, z, l, vert=True, n=1, mt="pintura_amarilla"): return asa(l, .080, .017, mt, mc(R, a, z) @ Rot(90 if vert else 0), n=n)
def haz(R, a, z0, z1, f, mts=("hollin", "plastico_blanco", "goma"), r=.017, paso=.042, nc=5):
    """Mazo de cables a lo largo del modulo, con grapas."""
    O = [lin(tubo("w", [mc(R + r * .9, a + math.degrees((i - (len(mts) - 1) / 2) * paso / R), z).to_translation() for z in (z0, z1)], r, m, 6)) for i, m in enumerate(mts)]
    O.append(suelto(repetir(bl((paso * len(mts) + .05, .035, .012), "aluminio", (0, 0, r * 2 + .006)), [mc(R, a, z0 + (z1 - z0) * (i + .5) / nc) for i in range(nc)]))); O.append(suelto(repetir(bl((.022, .035, r * 2 + .004), "aluminio", (0, 0, r)), [mc(R, a, z0 + (z1 - z0) * (i + .5) / nc) @ Tr(s * (paso * len(mts) / 2 + .012)) for i in range(nc) for s in (-1, 1)])))
    return O
@conjunto
def foco(M, giro=40, mt="luz_blanca"): return [bl((.09, .09, .14), "aluminio", M=M @ Tr(0, 0, .06), b=.01), poner(torno("l", [(.03, 0), (.08, .02), (.10, .11), (.085, .115), (.085, .10), (0, .09)], ["aluminio_negro"] * 4 + [mt], 18, suave=35), M @ Tr(0, 0, .13) @ Rot(giro, "X"))]
def ojo(R, a, z, r=.20, abierta=True, bis=0):
    """Ojo de buey con su tapa abatida."""
    M = mc(R, a, z); O = ventana_red(r, "titanio", "vidrio_oscuro", 14, .055, M)
    if abierta: T = M @ Rot(bis) @ Tr(-r * 1.42, 0, .03) @ Rot(72, "Y") @ Tr(-r * 1.28, 0, 0); O += [disco(r * 1.24, .022, "aluminio", 28, M=T), disco(r * .92, .033, "pintura_gris", 24, z=.002, M=T), bl((.07, .16, .05), "aluminio", M=M @ Rot(bis) @ Tr(-r * 1.38, 0, .02), b=.006)]
    return junto(O)

# =========================================================== modulos presurizados ===========================================================
@P.pieza("est_nodo")
def est_nodo():
    D, L = medidas("est_nodo"); R = D / 2; Rb = 2.11; c = L / 2; h = .95; z1, z2 = c - 1.52, c + 1.52; zf0, zf1 = h + .03, L - h - .03
    f = lambda z: 0.0 if z <= zf0 else .5 * (z - zf0) / (z1 - zf0) if z < z1 else .5 if z <= z2 else .5 + .5 * (z - z2) / (zf1 - z2) if z < zf1 else 1.0
    O = [zc(q, 0) for q in extremo(Rb, 0, -1, h, sem=1)] + [zc(q, 1) for q in extremo(Rb, L, 1, h, sem=2)]
    for z0, z1_ in ((h - .02, h + .05), (L - h - .05, L - h + .02)): O.append(zc(torno("a", [(Rb - .05, z0 - .002), (Rb, z0 + .002), (Rb, z1_ - .002), (Rb - .05, z1_ + .002)], "aluminio", 60, suave=30), 0 if z0 < c else 1))
    O += coraza(Rb, [h + .05, z1], 12, f, sem=4) + coraza(Rb, [z2, L - h - .05], 12, f, sem=9); Q = lambda q: zc(q, .5)
    O.append(Q(horadar(arrugar(torno("m", rec(Rb - .030, z1 - .02, Rb - .030, z2 + .02, 14), "mli_plata", 90, suave=70), .010, .15, 5), Rb, [(90 * i, c) for i in range(4)])))   # banda central con manta
    for i in range(4):
        a = 90 * i; O += [Q(q) for q in puerto(mc(R, a, c), sem=10 + i, tapa="pintura_blanca" if i != 2 else "pintura_crema") + [silla(Rb - .012, a, c, 1.10, R - .105, 1.40, "mli_plata" if i % 2 else "mli_oro", sem=i)]]
        b = a + 45; O += [Q(losa([(Rb - .032, c - .82), (Rb - .032, c + .82)], b - 3.6, b + 3.6, .030, "librea", 3, .008))]
        for s in (-1, 1): O += [Q(losa([(Rb - .032, min(c + s * u, c + s * v)), (Rb - .032, max(c + s * u, c + s * v))], b - w, b + w, .030, m, 6, .008)) for u, v, w, m in ((1.50, 1.21, 20.5, "librea"), (1.19, .84, 11.2, VIEJOS[(i + s) % 5]))]; O.append(Q(pern([mc(Rb - .003, b + d, c + s * t) for d, t in ((-19, 1.45), (0, 1.45), (19, 1.45), (-19, 1.26), (19, 1.26), (-10, 1.14), (10, 1.14), (-10, .89), (10, .89))], .011, mt="aluminio_cepillado")))
        O += [Q(q) for q in baranda(Rb, b, c, 1.5, n=2)] + [Q(q) for s in (-1, 1) for q in baranda(Rb, a + 9 * s, c + s * 1.36 + .02 * s, .5, False, 0)]
    for a in (45, 225): O += [zc(q, 0) for q in munon(Rb, a, h - .06)] + [zc(q, 1) for q in munon(Rb, a, L - h + .06)]
    for a, z, w, hh, d, m, n in ((68, z1 - .42, .62, .42, .22, "librea", 3), (158, z1 - .40, .50, .46, .20, "pintura_gris", 2), (292, z1 - .42, .66, .44, .24, "mli_oro", 0)): O += [Q(q) for q in (caja_ext(Rb, a, z, w, hh, d, m, n, sem=int(a)) if n else [caja_mli((w, hh, d), m, n=6, amp=.012, sem=3, M=mc(Rb, a, z) @ Tr(0, 0, d / 2 - .01))])]
    for a, z, w, hh, d, m, n in ((22, z2 + .42, .60, .44, .22, "pintura_blanca", 2), (112, z2 + .44, .56, .46, .24, "librea", 3), (200, z2 + .42, .64, .42, .20, "aluminio_negro", 3), (338, z2 + .42, .46, .46, .18, "pintura_crema", 2)): O += [Q(q) for q in caja_ext(Rb, a, z, w, hh, d, m, n, sem=int(a))]
    O += haz(Rb, 80, h + .1, z1 + .1, f, nc=2) + haz(Rb, 188, h + .1, z1 + .1, f, ("hollin", "goma"), nc=2) + haz(Rb, 40, z2 - .1, L - h - .1, f, nc=2) + haz(Rb, 260, z2 - .1, L - h - .1, f, ("plastico_blanco", "hollin", "plastico_blanco", "cobre"), nc=2)
    O += [Q(q) for q in grampon(mc(Rb, 315, z2 + .40), .20)] + [zc(q, 0) for q in foco(mc(Rb, 20, h - .10), 50)] + [zc(q, 1) for q in foco(mc(Rb, 170, L - h + .10), -50, "espejo")]
    for a, z in ((128, z1 - .35), (5, z1 - .38), (245, z2 + .36), (75, z2 + .38)): O += [Q(q) for q in baranda(Rb, a, z, .62, n=0)]
    O += [Q(calc("placa_general", Rb, 45, c + .62, .15)), Q(calc("no_pisar", Rb, 135, c + 1.36, .12)), Q(calc("serie_4", Rb, 225, c - 1.36, .16)), Q(calc("empujar", Rb, 315, c + 1.36, .09)), calc("polvo_gris", Rb, 100, z1 - .40, .6), calc("quemadura_0", Rb, 300, z2 + .36, .45), Q(calc("salida", Rb, 48, c - 1.36, .10)), cinta_cil(Rb, 230, z2 + .30, .55, .13, "cinta_plata", 25, sem=4), cinta_cil(Rb, 335, z1 - .30, .46, .11, "mli_ambar", -20, sem=6)]
    return [armar("est_nodo", O, pila(L), f, L, kmin=.78, ao=.6)]

@P.pieza("est_laboratorio")
def est_laboratorio():
    D, L = medidas("est_laboratorio"); R = D / 2; h = .92; f = rampa(h + .06, L - h - .06); O = [zc(q, 0) for q in extremo(R, 0, -1, h, sem=3, base="mli_oro")] + [zc(q, 1) for q in extremo(R, L, 1, h, sem=6)]
    for z0 in (h - .02, L - h - .05): O.append(zc(torno("a", [(R - .05, z0 - .002), (R, z0 + .002), (R, z0 + .068), (R - .05, z0 + .072)], "aluminio", 60, suave=30), 0 if z0 < 2 else 1))
    zs = [h + .05] + [h + .05 + (L - 2 * h - .10) * i / 5 for i in range(1, 5)] + [L - h - .05]; O += coraza(R, zs, 12, f, sem=11, salta={(2, 3), (4, 8)}, raros={(1, 5): "aluminio_cepillado", (3, 9): "pintura_crema"}); Q = lambda q, z: zc(q, f(z)); c = L / 2
    # dos huecos con la manta a la vista
    for k, i, m, s in ((2, 3, "mli_oro", 3), (4, 8, "mli_plata", 5)): O.append(lin(manta_cil(rec(R - .016, zs[k] + .01, R - .016, zs[k + 1] - .01, 8), 30 * i + .4, 30 * i + 29.6, 10, .010, m, s, borde=.010)))
    # ventanal mirando a +Y con su persiana, y dos ojos de buey
    M = mc(R, 90, c); O += [Q(q, c) for q in [q for q in ventana_red(.30, "titanio", "vidrio_oscuro", 20, .10, M)] + [disco(.40, .05, "aluminio", 36, M=M @ Tr(0, 0, -.005))]]; T = M @ Tr(0, .47, .05) @ Rot(58, "X") @ Tr(0, .36, 0); O += [Q(q, c) for q in junto([disco(.36, .03, "aluminio", 36, M=T), disco(.29, .045, "pintura_gris", 30, z=.002, M=T), bl((.26, .10, .07), "aluminio", M=M @ Tr(0, .45, .03), b=.010)] + asa(.3, .05, .012, "pintura_amarilla", T @ Tr(0, .10, .045)))]
    for a, z, b in ((68, c - 1.6, 0), (112, c + 1.6, 180)): O += ojo(R, a, z, .16, bis=b)
    for a, z in ((0, 1.35), (180, 1.35), (0, L - 1.35), (180, L - 1.35), (270, c)): O += munon(R, a, z)
    for a, z, l in ((22, c - 1.6, 1.6), (22, c + 1.5, 1.4), (142, c - .2, 1.9), (200, c + 1.7, 1.4), (200, c - 1.5, 1.6), (258, c - 1.9, 1.3), (318, c + .4, 1.8), (330, c - 2.1, 1.1)): O += baranda(R, a, z, l)
    for a, z in ((-8, c), (52, zs[1]), (52, zs[4]), (170, zs[2]), (232, zs[3]), (285, zs[1]), (340, zs[4])): O += baranda(R, a, z, .75, False)
    O += haz(R, 37, h + .2, L - h - .2, f, ("hollin", "plastico_blanco", "goma", "hollin"), nc=8) + haz(R, 218, h + .2, L - h - .2, f, ("plastico_blanco", "cobre", "hollin"), nc=8)
    for a, z, w, hh, d, m, n in ((120, zs[1] + .1, .86, .62, .26, "librea", 3), (160, zs[4] - .1, .70, .60, .24, "pintura_blanca", 2), (240, zs[2] + .2, .60, .80, .22, "pintura_gris", 3), (300, zs[3], .84, .56, .28, "librea", 3), (350, zs[1] - .1, .50, .50, .22, "aluminio_negro", 2), (75, zs[4] + .2, .56, .40, .20, "pintura_crema", 2)): O += caja_ext(R, a, z, w, hh, d, m, n, sem=int(a))
    O += [Q(caja_mli((.90, .60, .34), "mli_plata", n=7, amp=.014, sem=8, M=mc(R, 280, zs[4] - .2) @ Tr(0, 0, .155)), zs[4] - .2), Q(caja_mli((.62, .74, .30), "mli_oro", n=7, amp=.013, sem=4, M=mc(R, 8, zs[4] - .1) @ Tr(0, 0, .135)), zs[4] - .1)]
    O += grampon(mc(R, 334, c - .3), .22) + foco(mc(R, 60, zs[0] + .15), 55) + foco(mc(R, 145, L - h - .25), -55) + foco(mc(R, 330, L - h - .2), 40, "espejo")
    # soportes para la viga en el lomo (270 grados): cuatro zapatas
    for a in (226, 314):
        for z in (c - 1.9, c + 1.9): O += [Q(q, z) for q in junto([bl((.42, .50, .10), "aluminio", M=mc(R, a, z) @ Tr(0, 0, .04), b=.012), bl((.12, .34, .20), "titanio", M=mc(R, a, z) @ Tr(0, 0, .17), b=.010), pern([mc(R, a, z) @ Tr(x, y, .09) for x in (-.16, .16) for y in (-.19, 0, .19)], .016)])]
    O += [calc("placa_general", R, 15, zs[2] + .3, .15), calc("serie_7", R, 105, zs[4] + .3, .20), calc("no_pisar", R, 90, zs[1] + .2, .12), calc("polvo_gris", R, 128, zs[2] + .3, .8), calc("oxido_chorreado_0", R, 240, zs[2] - .35, .4), calc("quemadura_1", R, 312, zs[2] + .1, .45), calc("salida", R, 90, zs[0] + .2, .10), cinta_cil(R, 185, zs[3] + .3, .7, .14, "cinta_plata", 15, sem=2), cinta_cil(R, 355, zs[2] + .2, .5, .12, "mli_ambar", 68, sem=7), cinta_cil(R, 80, zs[3] + .6, .4, .10, "mli_ambar", -30, sem=9)]
    return [armar("est_laboratorio", O, pila(L), f, L, kmin=.6, ao=.65)]

@conjunto
def racimo(M, r=.036, lados=((1, 0), (-1, 0), (0, 1), (0, -1)), afuera=True, mt="pintura_gris"):
    """Grupo de motores de actitud: caja con toberas al ras y a los costados."""
    O = [bl((.36, .30, .17), mt, M=M @ Tr(0, 0, .075), b=.02), bl((.44, .38, .02), "aluminio", M=M @ Tr(0, 0, .004), b=.005), pern_rect(.38, .32, 2, 2, .011, z=.014, M=M)]
    for x, y in lados: O += tobera(.012, r, .085, "inconel", 12, 5, M @ Tr(x * .17, y * .14, .095) @ (Rot(90 * x, "Y") if x else Rot(-90 * y, "X")))
    if afuera: O += tobera(.012, r, .085, "inconel", 12, 5, M @ Tr(.07, .06, .155)) + tobera(.012, r, .085, "inconel", 12, 5, M @ Tr(-.07, -.06, .155))
    return O
@conjunto
def panelito(M, w, h, alto=.30, nx=2, nz=4, sem=0):
    """Panel solar chico fijo sobre patas; w x h en el plano XY local, celdas hacia +Z."""
    q = random.Random(sem); O = [bl((w, h, .028), "aluminio", M=M @ Tr(0, 0, alto), b=.004), bl((w * .97, h * .985, .002), "panel_solar_oro", M=M @ Tr(0, 0, alto + .0145))]; cw, ch = w * .95 / nx, h * .97 / nz
    for i in range(nx):
        for j in range(nz): O.append(celdas(cw - .03, ch - .03, "panel_solar" if q.random() > .08 else "vidrio_edificio", (0, 0, 0), .125, M @ Tr(-w * .475 + cw * (i + .5), -h * .485 + ch * (j + .5), alto + .0165)))
    O += [repetir(bl((.05, h * .96, .045), "aluminio", (0, 0, -.034), .004), [M @ Tr(s * w * .30, 0, alto) for s in (-1, 1)])]
    for sx in (-1, 1):
        for sy in (-1, 0, 1): O += [barra("p", tuple(M @ Vector((sx * w * .30, sy * h * .40, alto - .03))), tuple(M @ Vector((sx * w * .16, sy * h * .36, -.02))), .017, "aluminio", 7), barra("p", tuple(M @ Vector((sx * w * .30, sy * h * .40, alto - .03))), tuple(M @ Vector((sx * w * .30, sy * h * .32, -.05))), .012, "aluminio", 6)]
    return O

@P.pieza("est_servicio")
def est_servicio():
    D, L = medidas("est_servicio"); R = D / 2; r1 = 1.475; k = 11.72 / L; z0, zA, zB, zC, zD = .34, 2.5, 5.7, 6.9, 10.35; zs_ = 11.72; rs = 1.17
    def f(z):
        a, b = zB - .15 - zA - .2, zD - .15 - zC - .2; t = lambda u: k * u / (a + b)
        return 0.0 if z < zA + .2 else t(z - zA - .2) if z < zB - .15 else t(a) if z < zC + .2 else t(a + z - zC - .2) if z < zD - .15 else k if z < 12.72 else k + (1 - k) * min(1, (z - 12.72) / .24)
    Q = lambda q, z: zc(q, f(z)); q = random.Random(5); O = []
    # popa: puerto trasero, dos motores principales y motores chicos
    O += puerto_cono(marco((0, 0, 0), (0, 0, -1)), .70, .30, sem=1) + [torno("t", [(.70, .24), (.72, .30), (.78, .62), (.80, .80)], "mli_plata", 40, suave=60), torno("a", [(R - .10, z0 + .02), (R - .10, z0), (R - .004, z0), (R, z0 + .004), (R, z0 + .14), (R - .03, z0 + .15)], "aluminio", 60, suave=30), arrugar(torno("f", [(R - .10, z0 + .01), (R - .12, z0 + .30)] + rec(R - .16, z0 + .34, .78, .74, 6), "mli_oro", 56, suave=70), .012, .13, 3), pern_cil(R - .002, z0 + .07, 30, .013)]
    for a in (90, 270):
        M = marco(pol(1.38, a, .60), (0, 0, -1)); O += tobera(.085, .27, .56, "niobio", 24, 6, M) + [disco(.20, .10, "titanio", 28, z=-.16, M=M), toro_en(.155, .022, "inox_usado", M @ Tr(0, 0, -.05), 28, 7), torno("e", [(.30, .0), (.34, .02), (.36, .05), (.34, .08)], "aluminio", 32)]; poner(O[-1], M @ Tr(0, 0, -.10)); O += cano([M @ Vector((.16, 0, -.08)), M @ Vector((.30, .02, .02)), M @ Vector((.42, .05, -.12))], .020, "inox_usado")
    for a in range(20, 380, 40):
        if min(abs(a - 90), abs(a - 270), abs(a - 450)) > 12: M = marco(pol(R - .42, a, .52), (0, 0, -1)); O += [bl((.30, .22, .26), "pintura_gris", M=M @ Tr(0, 0, -.07), b=.012)] + tobera(.012, .040, .10, "inconel", 12, 5, M @ Tr(-.07, 0, .06)) + tobera(.012, .040, .10, "inconel", 12, 5, M @ Tr(.07, 0, .06))
    for a in (50, 130, 230, 310): O += asa(.7, .08, .017, "pintura_amarilla", marco(pol(1.15, a, .705), (0, 0, -1)) @ Rot(90 - a))
    # seccion de agregados y cuerpo grande
    O += [q_ for q_ in coraza(R, [z0 + .15, 1.45, zA], 12, f, "librea_mate", sem=6, seg=5, mezcla=.3)]
    for a in (0, 90, 180, 270): O += racimo(mc(R, a + 8, 1.0))
    O.append(lin(manta_cil(rec(R - .012, zA + .01, R - .012, zB, 12), 0, 360, 60, .014, "tela_traje", 2, qa=30, qz_=4, borde=0, prof=.016)))
    for a0, a1 in ((24, 82), (204, 262)):   # radiadores blancos nervados
        O.append(lin(losa([(R + .004, zA + .22), (R + .004, zB - .20)], a0, a1, .030, "pintura_blanca", 12, .008))); O.append(lin(repetir(nervio([(R + .034, zA + .30), (R + .034, zB - .28)], zA + .30, zB - .28, .05, .014, "pintura_blanca"), [Rot(a0 + 3 + (a1 - a0 - 6) * i / 9) for i in range(10)], 20))); O.append(suelto(repetir(bl((.09, .05, .035), "aluminio", (0, 0, .012), .006), [mc(R, a, z) for a in (a0 - .6, a1 + .6) for z in (zA + .5, zA + 1.5, zB - .5)])))
    O.append(zc(torno("a", [(R - .03, zA - .06), (R + .010, zA - .05), (R + .010, zA + .05), (R - .03, zA + .06)], "aluminio", 60, suave=30), 0)); O.append(zc(pern_cil(R + .009, zA, 36, .012), 0))
    # cono, cuerpo chico y compartimiento de acople
    O.append(zc(manta_cil(rec(R - .012, zB, r1 - .010, zC, 5), 0, 360, 60, .013, "tela_traje", 4, qa=30, borde=0, prof=.016), f(zB + .5))); O.append(zc(torno("a", [(R - .05, zB - .05), (R + .006, zB - .04), (R + .006, zB + .04), (R - .06, zB + .07)], "aluminio", 60, suave=30), f(zB)))
    O.append(lin(manta_cil(rec(r1 - .010, zC, r1 - .010, zD, 15), 0, 360, 48, .013, "tela_traje", 7, qa=30, qz_=5, borde=0, prof=.016))); O += [zc(torno("a", [(r1 - .04, z - .05), (r1 + .010, z - .04), (r1 + .010, z + .04), (r1 - .04, z + .05)], "aluminio", 48, suave=30), f(z)) for z in (zC, zD)]
    O.append(Q(arrugar(torno("d", rec(r1 - .01, zD, .98, zD + .42, 6) + [(.86, zD + .46), (.72, zD + .53)], "mli_plata", 48, suave=70), .010, .13, 2), zs_)); O.append(Q(arrugar(torno("s", [(rs * math.cos(gr(t)), zs_ + rs * math.sin(gr(t))) for t in range(-52, 53, 8)], "tela_traje", 48, suave=80), .010, .16, 8), zs_)); O.append(Q(torno("s", [(rs + .012, zs_ - .05), (rs + .020, zs_ - .04), (rs + .020, zs_ + .04), (rs + .012, zs_ + .05)], "aluminio", 48, suave=30), zs_))
    for a in (0, 180): O += [Q(q_, zs_) for q_ in puerto_cono(mc(1.30, a, zs_), .70, .34, sem=a)]
    for a in (90, 270): M = mc(rs - .02, a, zs_ + .02); O += [Q(q_, zs_) for q_ in [disco(.44, .06, "aluminio", 36, M=M), disco(.37, .09, "pintura_blanca", 32, z=.01, M=M), pern([M @ Rot(30 * i) @ Tr(.405, 0, .06) for i in range(8)], .013), poner(tubo("m", [(-.14, 0, .10), (-.14, 0, .16), (.14, 0, .16), (.14, 0, .10)], .013, "pintura_amarilla", 8, curva=.03), M)]]   # escotillas laterales
    O += [zfun(q_, lambda x, y, z: f(max(12.73, z))) for q_ in [torno("n", [(.98, 12.33), (.86, 12.50), (.76, 12.70), (.73, 12.96)], "tela_traje", 48, suave=60)]] + [zc(q_, 1) for q_ in puerto_cono(marco((0, 0, L), Z), .70, .20, sem=4)]
    # panelitos solares sobre el cuerpo chico
    for a in (90, 270): O += [Q(q_, 8.6) for q_ in panelito(mc(r1, a, 8.65), 1.05, 2.9, .33, 2, 5, sem=a)]
    # ojos de buey, barandas, cajas, cables
    for a, z, r_, b in ((0, 4.1, .21, 0), (-16, 4.9, .16, 0), (186, 3.6, .21, 180), (40, 7.5, .12, 0), (140, 9.4, .12, 180), (320, 9.6, .12, 0)): O += ojo(R if z < 6 else r1, a, z, r_, bis=b)
    for a, z, l in ((8, 3.5, 1.5), (12, 5.0, 1.0), (98, 3.4, 1.4), (98, 5.0, .9), (192, 4.7, 1.5), (282, 3.5, 1.6), (345, 3.3, 1.2)): O += baranda(R + .004, a, z, l)
    for a, z, l in ((22, 8.8, 1.8), (158, 7.8, 1.5), (202, 8.8, 1.8), (338, 7.8, 1.5), (18, 7.3, .7), (198, 7.3, .7)): O += baranda(r1 + .004, a, z, l)
    for a in (0, 60, 180, 240): O += [Q(q_, 6.3) for q_ in asa(.9, .08, .017, "pintura_amarilla", mc((R + r1) / 2 + .02, a + 15, 6.3, math.degrees(math.atan2(R - r1, zC - zB))) @ Rot(90), n=1)]
    for a in (45, 135, 225, 315): O += [Q(q_, zs_) for q_ in asa(.7, .07, .015, "pintura_amarilla", mc(rs + .005, a, zs_ + .02) @ Rot(90), n=1)]
    O += caja_ext(R, 112, 3.4, .62, .80, .24, "pintura_gris", 3) + caja_ext(R, 150, 4.7, .86, .62, .26, "pintura_vieja", 3, sem=2) + caja_ext(R, 305, 4.6, .60, .74, .22, "pintura_crema", 2, sem=1) + caja_ext(R, 330, 1.9, .70, .50, .20, "pintura_gris", 2, sem=4) + caja_ext(r1, 0, 8.6, .52, .66, .22, "pintura_vieja", 3) + caja_ext(r1, 180, 9.3, .56, .50, .20, "aluminio_negro", 2, sem=5)
    O += haz(R + .004, 93, zA + .1, zB - .1, f, nc=4) + haz(R + .004, 268, zA + .1, zB - .1, f, ("plastico_blanco", "hollin", "cobre", "hollin"), nc=4) + haz(r1 + .004, 55, zC + .1, zD - .1, f, nc=4) + haz(r1 + .004, 235, zC + .1, zD - .1, f, ("goma", "hollin", "plastico_blanco"), nc=4)
    for a, b in ((93, 55), (268, 235)): O.append(Q(mazo([mc(R + .02, a, zB - .06).to_translation(), mc(R + .04, a - 3, zB + .10).to_translation(), mc(r1 + .06, b + 3, zC - .12).to_translation(), mc(r1 + .02, b, zC + .14).to_translation()], .040, "hollin", 5, curva=.12), 6.3))
    # antena parabolica en mastil, varillas, grua telescopica plegada y faros
    M = mc((R + r1) / 2, 128, 6.25, 27); p = M @ Vector((0, 0, .62)); O += [Q(q_, 6.3) for q_ in [disco(.13, .05, "aluminio", 20, M=M), barra("m", tuple(M.to_translation()), tuple(p), .035, "aluminio", 12), esf(.075, "aluminio_negro", tuple(p), 16)] + reflector_p(.44, .30, "pintura_blanca", "carbono_mate", marco(p + pol(.10, 128, .05), pol(.8, 128, .6)), n=36, cost=6)]
    for a, z, l, inc in ((35, 2.0, 1.2, 40), (215, 2.0, 1.2, 40), (60, 6.35, .9, 60), (300, 6.35, .9, 60)): r_ = R if z < 5 else (R + r1) / 2 + .02; b = mc(r_, a, z).to_translation(); O += [Q(q_, z) for q_ in [torno_en([(.05, -.02), (.05, .06), (.025, .10), (0, .10)], "aluminio", marco(b, pol(1, a))), barra("v", tuple(b), tuple(b + pol(math.cos(gr(inc)), a, math.sin(gr(inc))) * l), .009, "titanio", 6)]]
    g = [mc(R + .17, 166, z).to_translation() for z in (2.9, 4.2, 5.5)]; O += [zfun(tubo("g", [g[0], g[2]], .085, "pintura_vieja", 16), lambda x, y, z: f(z)), zfun(tubo("g", [g[1], g[2] + Vector((0, 0, .20))], .062, "aluminio_cepillado", 14), lambda x, y, z: f(z))] + [Q(q_, z) for z in (2.96, 4.2, 5.44) for q_ in junto([torno_en([(.086, -.05), (.115, -.045), (.115, .045), (.086, .05)], "pintura_gris", marco(mc(R + .17, 166, z).to_translation(), Z), 18), bl((.14, .10, .14), "aluminio", M=mc(R, 166, z) @ Tr(0, 0, .05), b=.01)])]
    O += [zc(q_, 0) for q_ in foco(mc(R, 140, 1.9), -60)] + [Q(q_, zs_) for q_ in foco(mc(.925, 120, 12.42, 37), 60, "espejo")] + [Q(q_, 4.3) for q_ in grampon(mc(R, 352, 3.0), .18)]
    O += [calc("placa_general", R + .006, 14, 4.35, .15), calc("serie_2", R, 18, 1.95, .24), calc("hipergolico", R, 62, 1.95, .16), calc("no_pisar", R + .036, 53, 4.9, .13), calc("polvo_gris", R + .036, 230, 3.6, .9), calc("negro_chorreado_0", R, 98, 1.62, .6), calc("negro_chorreado_1", R, 278, 1.62, .55), calc("quemadura_1", R + .004, 150, 3.5, .5), calc("salida", r1 + .006, 20, 9.9, .11), cinta_cil(R + .006, 178, 5.25, .7, .15, "cinta_plata", 12, sem=3), cinta_cil(r1 + .006, 128, 8.4, .5, .12, "mli_ambar", 60, sem=5), cinta_cil(R + .006, 290, 5.2, .5, .12, "kevlar", -25, sem=8)]
    return [armar("est_servicio", O, pila(L), f, L, kmin=.72, ao=.6)]

@P.pieza("est_adaptador")
def est_adaptador():
    D, L = medidas("est_adaptador"); R = D / 2; r1 = .7; f = rampa(.24, L - .42); z0, z1 = .17, L - .24; rz = lambda z: 1.165 + (.735 - 1.165) * (z - z0) / (z1 - z0); inc = math.degrees(math.atan2(1.165 - .735, z1 - z0))
    O = [zc(q, 0) for q in [torno("a", [(R - .080, .002), (R - .004, 0), (R, .004), (R, .11), (R - .02, .125), (R - .035, .18), (R - .075, .20)], ["aluminio"] * 4 + ["aluminio_negro"] * 2, 72, suave=30), pern_cil(R - .002, .055, 36, .011)] + puerto(marco((0, 0, 0), (0, 0, -1)), 1.03, .26, sem=3, cuello="aluminio_negro")]
    O += [zc(q, 1) for q in puerto_cono(marco((0, 0, L), Z), .645, .26, sem=2, cuello="aluminio_negro") + [torno("b", [(rz(z1 - .02) + .004, z1 - .05), (.75, z1 - .02), (.735, z1 + .03), (.650, z1 + .05)], "aluminio", 56, suave=30)]]
    O.append(lin(manta_cil(rec(rz(z0), z0, rz(z1), z1, 16), 0, 360, 80, .016, "mli_negro", 3, qa=45, borde=0, prof=.014)))
    for z in (.62, 1.10): O.append(zc(torno("c", [(rz(z - .035) - .004, z - .035), (rz(z - .03) + .020, z - .03), (rz(z + .03) + .020, z + .03), (rz(z + .035) - .004, z + .035)], "aluminio_negro", 72, suave=30), f(z)))
    for a in range(0, 360, 45): O.append(lin(viga("v", tuple(pol(rz(z0) + .012, a + 22, z0)), tuple(pol(rz(z1) + .012, a + 22, z1)), .05, .030, "aluminio_negro", .004)))
    Q = lambda q, z: zc(q, f(z)); C = lambda a, z, e=.0: mc(rz(z) + e, a, z, inc)
    for a, z, l in ((10, .86, .75), (100, .86, .75), (190, .86, .75), (280, .86, .75)): O += [Q(q, z) for q in asa(l, .075, .016, "pintura_amarilla", C(a, z, .008) @ Rot(90), n=1)]
    for a, z in ((60, .42), (150, 1.32), (240, .42), (330, 1.32)): O += [Q(q, z) for q in asa(.42, .070, .015, "pintura_amarilla", C(a, z, .008))]
    for a, z, w, h, d, m in ((48, .86, .46, .36, .20, "pintura_blanca"), (128, .84, .40, .40, .18, "librea"), (228, .86, .44, .34, .20, "pintura_blanca"), (306, .86, .34, .42, .16, "pintura_gris")): O += [Q(q, z) for q in caja_elec(w, h, d, m, 3, M=C(a, z, .008), raro=1)]
    for a, m in ((74, "hollin"), (79, "plastico_blanco"), (84, "goma"), (252, "hollin"), (257, "cobre"), (170, "plastico_blanco"), (175, "hollin")): O.append(lin(tubo("w", [C(a + 3 * math.sin(z * 6), z, .022).to_translation() for z in (.20, .40, .605, .80, 1.0, 1.095, 1.3, z1)], .014, m, 6)))
    O.append(suelto(repetir(bl((.20, .035, .010), "aluminio", (0, 0, .038), .003), [C(79, z) for z in (.32, .80, 1.35)] + [C(254, z) for z in (.32, .80, 1.35)]))); O.append(suelto(repetir(bl((.02, .035, .045), "aluminio", (0, 0, .018)), [C(a, z) @ Tr(s * .09) for a in (79, 254) for z in (.32, .80, 1.35) for s in (-1, 1)])))
    M = C(350, 1.34, .006); O += [Q(q, 1.34) for q in junto([disco(.13, .05, "pintura_blanca", 28, M=M), disco(.10, .056, "pintura_negra", 24, M=M), bl((.16, .025, .012), "pintura_blanca", M=M @ Tr(0, 0, .058)), bl((.025, .16, .012), "pintura_blanca", M=M @ Tr(0, 0, .058)), barra("t", tuple(M @ Vector((0, 0, .05))), tuple(M @ Vector((0, 0, .16))), .008, "titanio", 6)])]   # blanco de punteria
    O += [Q(q, .40) for q in foco(C(110, .40), 50)] + [calm("placa_general", C(20, .40, .020), .10), calm("serie_1", C(205, .42, .020), .13), calm("no_tocar", C(228, .86, .212) @ Tr(0, .02), .06), cinta(.30, .09, "mli_ambar", C(145, .55, .020) @ Rot(20), sem=2), cinta(.26, .10, "cinta_plata", C(268, 1.25, .020) @ Rot(-35), sem=5), cinta(.22, .08, "mli_plata", C(35, 1.36, .020) @ Rot(70), sem=7)]
    return [armar("est_adaptador", O, pila(L), f, L, kmin=.85, ao=.35)]

# =========================================================== vigas ===========================================================
HX = [(2.215, 1.12), (0, 2.215), (-2.215, 1.12), (-2.215, -1.12), (0, -2.215), (2.215, -1.12)]   # largueros: caras planas en +-X, aristas en +-Y
def hexviga(L, zs, f, mt="aluminio", sem=0, sin=(), cruz=True, V=HX):
    """Celosia hexagonal: largueros, cuadernas en zs, cartelas y diagonales alternadas. sin = {(tramo, cara)} sin diagonal."""
    n = len(V); O = [lin(bl((.17, .17, zs[-1] - zs[0]), mt, (x, y, (zs[0] + zs[-1]) / 2), .014)) for x, y in V]; r = random.Random(sem)
    for i, z in enumerate(zs):
        ex = i in (0, len(zs) - 1); T = [viga("t", (*V[j], z), (*V[(j + 1) % n], z), .20 if ex else .13, .16 if ex else .12, mt, .010) for j in range(n)]
        if cruz: T += [viga("t", (*V[a], z), (*V[b], z), .09, .10, mt, .008) for a, b in ((0, 2), (5, 3))]
        T += [bl((.27, .27, .20 if ex else .17), mt if r.random() > .2 else "pintura_vieja", (x, y, z), .02) for x, y in V]; O += [zc(q, f(z)) for q in T]
        O.append(zc(pern([marco((*V[j], z), (V[j][0], V[j][1], 0)) @ Tr(a, b, .135) for j in range(n) for a in (-.09, .09) for b in (-.055, .055)], .015), f(z)))
    for i in range(len(zs) - 1):
        for j in range(n):
            if (i, j) in sin: continue
            a, b = V[j], V[(j + 1) % n]; a, b = (b, a) if (i + j) % 2 else (a, b); O.append(lin(barra("d", (*a, zs[i] + .06), (*b, zs[i + 1] - .06), .042, mt if r.random() > .15 else "pintura_vieja", 8)))
    for z, s in ((zs[0], -1), (zs[-1], 1)):   # tomas de union de los extremos
        O += [zc(q, 0 if s < 0 else 1) for q in clones([torno("c", [(0, -.02), (.10, -.02), (.10, .0), (.075, .088), (.0, .088)], "titanio", 14, suave=30)], [marco((x * .93, y * .93, z), (0, 0, s)) for x, y in V if abs(x) > .1])]
    return O
def cara_hx(j, z, u=.5, e=0.0, V=HX):
    """Marco sobre la cara j de la viga (normal hacia afuera, arriba = +Z) a la fraccion u entre sus dos largueros."""
    a, b = Vector((*V[j], z)), Vector((*V[(j + 1) % len(V)], z)); d = b - a; return marco(a.lerp(b, u), (d.y, -d.x, 0)) @ Tr(0, 0, e)
@conjunto
def tanque_viga(p, d, r, l, mt="mli_plata", sem=0):
    """Tanque cilindrico envuelto en manta, con cunas; centrado en p, eje d."""
    M = marco(p, d); n = 6; h = r * .5; c = [(r * math.sin(math.pi / 2 * i / n), -l / 2 + h - h * math.cos(math.pi / 2 * i / n)) for i in range(1, n + 1)]; c = [(.03, -l / 2)] + c + rec(r, -l / 2 + h, r, l / 2 - h, 8)[1:] + [(a, -b) for a, b in c[::-1][1:]] + [(.03, l / 2)]
    O = [poner(arrugar(torno("t", c, mt, 40, suave=70), .014, .14, sem), M)] + [toro_en(r + .012, .022, "aluminio", M @ Tr(0, 0, z), 40, 6) for z in (-l * .24, l * .24)] + [disco(.10, .10, "inox_usado", 16, M=M @ Tr(0, 0, l / 2 - .02))] + valvula(.030, "inox_usado", M @ Tr(0, 0, l / 2 + .06))
    return O
@conjunto
def orb(w, h, d, mt="librea", M=None, sem=0, alet=0, con=2):
    """Caja recambiable de viga: cuerpo, tapa, manijas amarillas, aletas o conectores."""
    q = random.Random(sem); O = [bl((w, h, d), mt, (0, 0, d / 2), .025), bl((w * .90, h * .88, .014), mt, (0, 0, d + .004), .004), pern_rect(w * .94, h * .94, 3, 3, .012, "titanio", d)] + asa(min(.5, w * .5), .06, .014, "pintura_amarilla", Tr(0, h * .30, d + .010)) + asa(min(.5, w * .5), .06, .014, "pintura_amarilla", Tr(0, -h * .30, d + .010))
    if alet: O.append(aletas(w * .8, h * .42, .07, alet, .012, "aluminio_negro", Tr(0, 0, d + .008)))
    for i in range(con): O += conector(.030, ("aluminio_oro", "plastico_rojo", "aluminio_negro")[q.randrange(3)], Tr(-w * .3 + w * .6 * i / max(1, con - 1), -h / 2 + .002, d * .45) @ Rot(90, "X"))
    return poner(O, M)
def rieles(L, f, zs):
    """Dos vias para el carro movil sobre la cara +X."""
    O = [lin(bl((.045, .13, L - .10), "aluminio_cepillado", (2.278, y, L / 2), .010)) for y in (-.80, .80)]
    for z in zs[1:-1]: O += [zc(bl((.10, .30, .12), "aluminio", (2.234, y, z), .012), f(z)) for y in (-.80, .80)]
    return O

@P.pieza("est_viga")
def est_viga():
    D, L = medidas("est_viga"); zs = [.09] + [.09 + (L - .18) * i / 6 for i in range(1, 6)] + [L - .09]; f = rampa(.30, L - .30); Q = lambda q, z: zc(q, f(z)); c = L / 2; b = zs[1] - zs[0]
    O = hexviga(L, zs, f, sem=2, sin={(2, 2), (3, 2), (1, 1), (4, 0)}) + rieles(L, f, zs)
    # adentro: amoniaco, nitrogeno, bombas
    zt = zs[1] + 1.03; O += [Q(q, zt) for q in [caja_mli((2.3, 1.9, 1.75), "mli_plata", n=8, amp=.020, sem=3, M=Tr(-.45, 0, zt))] + [bl((2.5, .10, .12), "aluminio", (-.45, y, zs[1] + .10), .01) for y in (-.7, .7)]]
    zt = (zs[4] + zs[5]) / 2; O += [Q(q, zt) for q in tanque_viga((-.35, 0, zt), Y, .72, 2.5, "mli_oro", 4)] + [Q(viga("s", (-1.0, y, zt - .72), (.4, y, zt - .72), .10, .10, "aluminio", .01), zt) for y in (-.62, .62)] + [Q(viga("s", (x, y, zt - .74), (x * 2.2, y * 1.75, zs[4]), .07, .07, "aluminio", .008), zt) for x in (-.95, .35) for y in (-.62, .62)]
    zt = zs[1] + .06; O += [zc(q, f(zs[1])) for q in [viga("s", (x, -1.12, zs[1]), (x, 1.12, zs[1]), .10, .112, "aluminio", .01) for x in (-1.3, .5)]] + [zc(viga("s", (.72, -1.38, zs[k]), (.72, 1.30, zs[k]), .10, .112, "aluminio", .01), f(zs[k])) for k in (3, 4)]
    for x, y, w, h, d, m, al in ((-.15, -1.0, 1.1, .75, .55, "librea", 0), (-.15, .95, 1.1, .75, .55, "pintura_vieja", 0)): zt = (zs[3] + zs[4]) / 2; O += [Q(q, zt) for q in orb(w, h, d, m, Tr(x + .9, y, zt) @ Rot(90, "Y") @ Rot(90), sem=int(w * 10 + y * 3), con=3)]; O += [Q(viga("s", (x + .88, y + s * .28, zs[3]), (x + .88, y + s * .28, zs[4]), .06, .06, "aluminio", .006), zt) for s in (-1, 1)]
    # junta giratoria del radiador en la cara -X, a media altura
    M = marco((-2.3, 0, c), (-1, 0, 0)); O += [Q(q, c) for q in [torno_en([(0, -.55), (.62, -.55), (.66, -.50), (.66, -.16), (.80, -.15), (.80, -.04), (.76, 0), (.62, 0), (.60, -.03), (0, -.03)], ["pintura_blanca", "pintura_blanca", "pintura_blanca", "aluminio", "aluminio", "aluminio", "aluminio_cepillado", "aluminio", "pintura_gris"], M, 48), pern([M @ Rot(15 * i) @ Tr(.71, 0, -.002) for i in range(24)], .014), repetir(bl((.10, .16, .28), "aluminio_negro", (.70, 0, -.30), .012), [M @ Rot(60 * i + 10) for i in range(6)])] + [viga("s", (-1.95, y, c), (-2.215, y * 1.75, z), .09, .09, "aluminio", .008) for y in (-.62, .62) for z in (zs[2], zs[4])] + [viga("s", (-1.95, y, c), (-2.215, y * 1.80, zs[3]), .10, .10, "aluminio", .008) for y in (-.62, .62)]]
    # caras con manta y cajas afuera
    F = lambda j, z, u=.5, e=0.0: cara_hx(j, z, u, e)
    for j, i, m, s in ((0, 1, "mli_plata", 2), (3, 2, "librea_mate", 5), (4, 4, "mli_plata", 7), (1, 3, "mli_oro", 4)):
        A, B2 = Vector(HX[j]), Vector(HX[(j + 1) % 6]); u = (B2 - A).normalized(); n_ = Vector((u.y, -u.x)); a_, b_ = A + u * .10 + n_ * .07, B2 - u * .10 + n_ * .07; O.append(lin(pano((*a_, zs[i] + .08), (*b_, zs[i] + .08), (*b_, zs[i + 1] - .08), (*a_, zs[i + 1] - .08), 12, 10, .018, m, s))); O.append(Q(pern([marco((*a_.lerp(b_, t), z), (n_.x, n_.y, 0)) @ Tr(0, 0, .002) for t in (.03, .27, .5, .73, .97) for z in (zs[i] + .12, zs[i + 1] - .12)], .016, mt="aluminio"), (zs[i] + zs[i + 1]) / 2))
    for j, z, u, w, h, d, m, al, cn in ((0, zs[4] + b * .5, .5, 1.35, .95, .42, "librea", 11, 3), (1, zs[1] + b * .5, .5, 1.45, 1.0, .45, "pintura_blanca", 12, 3), (3, zs[4] + b * .5, .5, 1.30, .90, .40, "librea", 0, 3), (4, zs[2] + b * .5, .5, 1.40, 1.0, .44, "pintura_vieja", 11, 3), (4, zs[0] + b * .5, .45, 1.10, .80, .36, "pintura_blanca", 0, 2), (1, zs[5] + b * .5, .5, 1.10, .80, .36, "aluminio_negro", 9, 2)):
        O += [Q(q, z) for q in orb(w, h, d, m, F(j, z, u, -.30), sem=int(z * 3), alet=al, con=cn) + [viga("s", tuple(F(j, z, u, -.32) @ Vector((x * w * .36, -b * .5, 0))), tuple(F(j, z, u, -.32) @ Vector((x * w * .36, b * .5, 0))), .07, .07, "aluminio", .006) for x in (-1, 1)]]
    # cables y barandas
    for x, y, m in ((1.72, 1.36, "hollin"), (1.66, 1.40, "plastico_blanco"), (1.60, 1.43, "goma"), (-1.72, 1.36, "hollin"), (-1.66, 1.40, "plastico_naranja"), (1.72, -1.36, "plastico_blanco"), (1.66, -1.40, "hollin"), (-1.70, -1.37, "goma"), (-1.62, -1.42, "hollin")): O.append(lin(tubo("w", [(x, y, .02), (x, y, L - .02)], .024, m, 7)))
    for x, y in ((1.66, 1.40), (-1.68, 1.39), (1.68, -1.39), (-1.66, -1.40)): O += [zc(bl((.30, .10, .05), "aluminio", (x, y, z), .006), f(z)) for z in zs[1:-1]]
    for j, zq in ((0, zs[0] + b * .5), (0, zs[3] + b * .5), (2, zs[1] + b * .5), (2, zs[4] + b * .5), (3, zs[0] + b * .5), (3, zs[3] + b * .5), (5, zs[2] + b * .5), (5, zs[5] + b * .5), (1, zs[2] + b * .5), (4, zs[3] + b * .5), (4, zs[5] + b * .5)): M = marco((*(Vector(HX[j]) * 1.0), zq), (HX[j][0], HX[j][1], 0)) @ Tr(0, 0, .118); O += [Q(q, zq) for q in asa(1.5, .09, .018, "pintura_amarilla", M @ Rot(90), n=2)]
    # faros, antenas de varilla
    O += [Q(q, zs[1]) for q in foco(marco((2.215, 1.12, zs[1]), (1, .6, 0)) @ Tr(0, 0, .12), 60)] + [Q(q, zs[5]) for q in foco(marco((2.215, -1.12, zs[5]), (1, -.6, 0)) @ Tr(0, 0, .12), -60)] + [Q(q, zs[4]) for q in foco(marco((0, -2.215, zs[4]), (0, -1, 0)) @ Tr(0, 0, .10), 45, "espejo")]
    O += [Q(calm("placa_general", F(3, zs[4] + b * .5, .5, .112) @ Tr(.38, -.30, .0), .13), zs[4] + b * .5), Q(calm("serie_1", F(0, zs[1] + b * .5, .5, .10) @ Tr(-.4, .55, .0), .26), zs[1] + b * .5), Q(calm("no_pisar", F(3, zs[2] + b * .5, .5, .10) @ Tr(.5, -.55, .0), .16), zs[2] + b * .5), Q(calm("polvo_gris", F(3, zs[2] + b * .5, .5, .10) @ Tr(-.3, .3, .0), .8), zs[2] + b * .5), Q(calm("alto_voltaje", F(0, zs[4] + b * .5, .5, .137) @ Tr(-.42, -.30, .0), .11), zs[4] + b * .5)]
    return [armar("est_viga", O, pila(L), f, L, kmin=.8, ao=.9)]

# =========================================================== alas solares y radiadores ===========================================================
def vista_ala(P_):
    """Para la hoja: el ala abierta, y al lado plegada como la dibuja el motor."""
    a, b = P_[0], P_[1]; o = copia(b.o); z = KIT._leer(o.data.attributes["zona"].data, "value", len(o.data.vertices), np.float32)
    for v, k in zip(o.data.vertices, z): v.co.x -= b.largo * k
    c = Pieza("plegada", [o], ao=.2); e = b.e and [q for q in a.e if q[0] == "panel"][0][1]; return [("abierta", [a, (b, e)]), ("plegada", [a, (c, e)])]

@P.pieza("est_ala_solar", vista_ala)
def est_ala_solar():
    D, L = medidas("est_ala_solar"); xs = .52; x0, W = .92, 33.4; ph = 4.57; zc0 = .98 + ph / 2; N = (0, -1, 0); r = random.Random(12)
    # base fija: cardan beta con sus cajas
    O = [poner(torno("b", [(0, 0), (.62, 0), (.64, .012), (.64, .05), (.62, .06), (.50, .07), (.48, .30), (.52, .32), (.52, .38), (.50, .40), (.42, .41), (.42, xs - .01), (0, xs - .01)], ["aluminio", "aluminio", "aluminio", "aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio_cepillado", "aluminio", "aluminio", "titanio", "titanio"], 48, suave=30), cara()), pern([cara() @ Rot(22.5 * i) @ Tr(.57, 0, .058) for i in range(16)], .018), repetir(bl((.05, .16, .22), "aluminio", (.52, 0, .16), .008), [cara() @ Rot(45 * i + 22) for i in range(8)])]
    O += [viga("v", (.03, y, z), (.33, y * .42, z * .42), .07, .07, "aluminio", .008) for y in (-.62, .62) for z in (-.62, .62)] + [bl((.05, .26, .26), "aluminio", (.022, y, z), .01) for y in (-.66, .66) for z in (-.66, .66)] + [bl((.045, .16, 1.30), "aluminio", (.020, s * .66, 0), .008) for s in (-1, 1)] + [bl((.045, 1.30, .16), "aluminio", (.021, 0, s * .66), .008) for s in (-1, 1)]
    for M, w, h, m in ((marco((.17, .47, .0), Y), .52, .24, "pintura_blanca"), (marco((.17, -.47, .0), N), .46, .22, "aluminio_negro")): O += caja_elec(h, w, .20, m, 2, M=M, raro=1, alet=6 if m != "pintura_blanca" else 0)
    O += mazo([(.02, .30, .55), (.14, .52, .52), (.36, .50, .30), (.45, .36, .20)], .024, "hollin", 4, curva=.08) + mazo([(.02, -.30, -.55), (.14, -.52, -.52), (.36, -.50, -.30), (.45, -.36, -.20)], .022, "plastico_blanco", 4, curva=.08); O += [calm("alto_voltaje", cara(.0445, .66, -.30), .10), calm("placa_general", cara(.0445, -.66, .28) @ Rot(90), .09), calm("polvo_gris", cara(.0465, .0, .66), .12)]
    fija = armar("est_ala_solar", O, [("panel", (xs, 0, 0))], ao=.3)
    # lo que gira con el sol: mastil en su tambor, cajas de mantas (quietas) y mantas (se desenrollan)
    A = []; K = lambda o, v: zc(o, v); t = lambda x: min(1.0, max(0.0, (x - x0) / (W - x0)))
    A += [K(q, 0) for q in [poner(torno("c", [(0, .002), (.46, .002), (.48, .02), (.48, .12), (.60, .14), (.60, 2.28), (.64, 2.29), (.64, 2.38), (.56, 2.40), (.54, 2.36), (.50, 2.36)], ["aluminio", "aluminio", "aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio", "aluminio", "aluminio", "hollin"], 40, suave=30), cara()), torno_en([(.50, 2.30), (0, 2.30)], "hollin", cara(), 24), repetir(torno("n", [(.598, -.03), (.625, -.02), (.625, .02), (.598, .03)], "aluminio", 40, suave=30), [cara(x) for x in (.55, 1.05, 1.60, 2.05)]), repetir(bl((.03, .05, 2.10), "aluminio", (.612, 0, 1.22), .005), [cara() @ Rot(45 * i) for i in range(8)]), pern([cara(2.38) @ Rot(30 * i) @ Tr(.60, 0, 0) for i in range(12)], .014)]]
    for s in (-1, 1):
        zz = s * zc0; A += [K(q, 0) for q in [bl((.26, .56, ph + .22), "pintura_blanca", (.71, 0, zz), .015), bl((.05, .60, ph + .28), "aluminio", (.60, 0, zz), .008), bl((.05, .60, .10), "aluminio", (.80, 0, zz), .006)] + [bl((.28, .60, .05), "aluminio", (.71, 0, zz + q * (ph / 2 + .10)), .008) for q in (-1, -.33, .33, 1)] + [viga("b", (.45, y, s * .40), (.585, y, s * (.98 + ph * .55)), .10, .08, "aluminio", .010) for y in (-.18, .18)] + [viga("b", (1.55, y * .6, s * .56), (.60, y, s * (.98 + ph * .42)), .06, .06, "aluminio", .008) for y in (-.18, .18)] + [viga("b", (.42, -.18, s * .9), (.52, .18, s * 1.8), .05, .05, "aluminio", .006)]]
        A += [K(q, 0) for q in caja_elec(.42, .30, .14, "pintura_gris", 2, M=marco((.71, -.279, s * 1.7), N), raro=0) + caja_elec(.36, .26, .12, "aluminio_negro", 2, M=marco((.71, .279, s * 4.6), Y)) + mazo([(.50, -.28, s * .62), (.56, -.33, s * 1.2), (.68, -.33, s * 1.44)], .018, "hollin", 3, curva=.05)]
        n = 84; p = (W - x0 - .02) / n; vs, fs, uv = [], [], []; Y0 = [(.016 if i % 2 else -.016) + r.uniform(-.004, .004) for i in range(n + 1)]; Xi = [x0 + p * i for i in range(n + 1)]
        for i in range(n + 1): vs += [(Xi[i], Y0[i], zz - ph / 2), (Xi[i], Y0[i], zz + ph / 2)]
        for i in range(n): fs.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1)); uv.append(((Xi[i], 0), (Xi[i + 1], 0), (Xi[i + 1], ph), (Xi[i], ph)))
        o = obj("manta", vs, fs, "panel_solar_oro", uv, suave=5); d = copia(o); d.data.flip_normals(); d.data.transform(Tr(0, .005, 0)); G = {}
        for i in range(n):   # celdas: cuatro grupos por pliegue
            for j in range(4):
                w = ph / 4 - .07; za = zz - ph / 2 + .035 + ph / 4 * j; e = .035; ya, yb = Y0[i] + (Y0[i + 1] - Y0[i]) * e / p - .0025, Y0[i + 1] - (Y0[i + 1] - Y0[i]) * e / p - .0025; m = "panel_solar" if r.random() > .035 else r.choice(("vidrio_edificio", "vidrio_oscuro", "panel_solar_oro")); a, b = round((p - 2 * e) / .125) * .125, round(w / .125) * .125
                V_, F_, U_ = G.setdefault(m, ([], [], [])); q = len(V_); V_ += [(Xi[i] + e, ya, za), (Xi[i + 1] - e, yb, za), (Xi[i + 1] - e, yb, za + w), (Xi[i] + e, ya, za + w)]; F_.append((q, q + 1, q + 2, q + 3)); U_.append(((0, 0), (a, 0), (a, b), (0, b)))
        A += [zfun(q, lambda x, y, z: t(x)) for q in [o, d] + [obj("celdas", *v, m, u, suave=5) for m, (*v, u) in G.items()] + [repetir(bl((.012, .012, ph), "carbono", (0, .012, 0)), [Tr(Xi[i], 0, zz) for i in range(4, n, 8)])]]
        A += [K(bl((.11, .58, ph + .24), "pintura_blanca", (W + .055, 0, zz), .012), 1), K(bl((.03, .50, ph + .05), "aluminio", (W + .118, 0, zz), .006), 1)] + [zfun(barra("g", (x0, y, zz + q * (ph / 2 + .055)), (W, y, zz + q * (ph / 2 + .055)), .007, "titanio", 5), lambda x, y, z: t(x)) for q in (-1, 1) for y in (.05,)]
        A += [K(viga("b", (W + .10, y, s * .30), (W + .10, y, s * (.98 + ph + .05)), .07, .06, "aluminio", .008), 1) for y in (-.18, .18)]
    A.append(zfun(cercha((x0 + .05, 0, 0), (W + .02, 0, 0), .74, .024, "aluminio", 40, False, 6, .010), lambda x, y, z: t(x)))
    A += [K(q, 1) for q in [bl((.05, .92, .92), "aluminio", (W + .05, 0, 0), .010), disco(.30, .10, "pintura_blanca", 24, M=cara(W + .07)), disco(.05, .30, "titanio", 12, M=cara(W + .16))] + conector(.05, M=cara(W + .075, .32, .25))]
    A += [K(calm("no_tocar", marco((.71, -.2805, 3.2), N), .11), 0), K(calm("serie_4", marco((.71, -.2805, -2.87), N), .18), 0), K(calm("quemadura_0", marco((1.3, -.602, 0), N), .30), 0), K(cinta(.5, .14, "mli_ambar", marco((.71, .2805, 2.2), Y) @ Rot(20), sem=3), 0), K(calm("rayas", marco((W + .055, -.2905, -3.4), N), .07), 1)]
    for x, z, w, m in ((9.3, 2.1, .9, "mli_ambar"), (21.6, -4.2, .7, "cinta_plata"), (22.1, -4.1, .5, "cinta_plata"), (14.2, 4.6, .6, "mli_plata")): i = int((x - x0) / p); q = cinta(p * .8, w, m, marco((Xi[i] + p * .5, (Y0[i] + Y0[i + 1]) / 2 - .0035, z), Vector((Y0[i + 1] - Y0[i], -p, 0))), sem=int(x)); A.append(K(q, t(Xi[i] + p / 2)))
    pz = Pieza("est_ala_solar__panel", plano(A), [("sol", (W / 2, -.03, 0), qz(N))], largo=float(W - x0 - .10), ao=.3, extra=dict(eje="x", zonas=dict(sol=.5))); return [fija, pz]

@P.pieza("est_radiador")
def est_radiador():
    D, L = medidas("est_radiador"); f = rampa(-L / 2 + .02, L / 2 - .02); xb = 1.02; N = (0, -1, 0); h = 3.24; Zs = (-3.52, 0.0, 3.52); Q = lambda q, z: zc(q, f(z)); O = []
    # brida giratoria, viga portante y tres mecanismos de despliegue
    O += [Q(q, 0) for q in [poner(torno("b", [(0, 0), (.74, 0), (.76, .014), (.76, .07), (.72, .085), (.58, .09), (.56, .34), (.60, .36), (.60, .42), (0, .42)], ["aluminio", "aluminio", "aluminio", "aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio", "aluminio"], 48, suave=30), cara()), pern([cara() @ Rot(18 * i) @ Tr(.67, 0, .082) for i in range(20)], .018)]]
    y1, xa, xz = .27, .44, .86; O += [lin(bl((.09, .09, L - .10), "aluminio", (x, y, 0), .010)) for x in (xa + .045, xz - .045) for y in (-y1, y1)]; zs = [-L / 2 + .10 + (L - .20) * i / 10 for i in range(11)]
    for i, z in enumerate(zs): O += [Q(bl((xz - xa - .01, .05, .06), "aluminio", ((xa + xz) / 2, y, z), .006), z) for y in (-y1, y1)] + [Q(bl((.05, 2 * y1, .06), "aluminio", (x, 0, z), .006), z) for x in (xa + .03, xz - .03)]
    for i in range(10): O += [lin(barra("d", (xa + .045 if i % 2 else xz - .045, y, zs[i]), (xz - .045 if i % 2 else xa + .045, y, zs[i + 1]), .020, "aluminio", 6)) for y in (-y1, y1)] + [lin(barra("d", (xz - .03, y1 if i % 2 else -y1, zs[i]), (xz - .03, -y1 if i % 2 else y1, zs[i + 1]), .018, "aluminio", 6))]
    O += [Q(viga("v", (.30, s * .38, s2 * .38), (xa + .05, s * .26, s2 * 1.5), .08, .07, "aluminio", .008), s2 * .9) for s in (-1, 1) for s2 in (-1, 1)]
    for i, z in enumerate(Zs):
        O += [Q(q, z) for q in [bl((.10, .50, .60), "pintura_blanca", (xz + .04, 0, z), .012), bl((.16, .16, .34), "aluminio_negro", (xz + .06, .30, z + .05), .012), disco(.09, .44, "titanio", 18, z=-.22, M=marco((xz + .09, 0, z), Z))]]
        for s in (-1, 1): zz = z + s * h * .36; O += [Q(q, zz) for q in [bl((.17, .16, .16), "aluminio", (xz + .055, 0, zz), .010), torno_en([(0, -.11), (.028, -.11), (.028, .11), (0, .11)], "titanio", marco((xb - .005, 0, zz), Z), 12)]]
        O += [Q(q, z) for q in mazo([(xz - .02, -.20, z - .9), (xz + .06, -.34, z - .7), (xb + .02, -.22, z - .5), (xb + .03, -.05, z - .45)], .026, "inox_usado", 6, curva=.08) + mazo([(xz - .02, .20, z + 1.0), (xz + .06, .34, z + .8), (xb + .02, .22, z + .6), (xb + .03, .05, z + .55)], .026, "inox_usado", 6, curva=.08)]
    for y, m in ((-.12, "inox_usado"), (.02, "inox_usado"), (.14, "mli_plata")): O.append(lin(tubo("c", [(.51 if m != "mli_plata" else .53, y, -L / 2 + .08), (.51 if m != "mli_plata" else .53, y, L / 2 - .08)], .035 if m != "mli_plata" else .05, m, 8)))
    O += [Q(q, 1.9) for q in orb(.62, .52, .24, "librea", marco((.65, -y1 - .02, 1.76), N), sem=3)] + [Q(q, -1.8) for q in orb(.70, .50, .22, "pintura_vieja", marco((.65, -y1 - .02, -1.76), N), sem=5, alet=8)] + [Q(caja_mli((.40, .34, .9), "mli_plata", n=6, amp=.012, sem=2, M=Tr(.66, .42, -2.2)), -2.2), Q(caja_mli((.40, .34, 1.1), "mli_oro", n=6, amp=.012, sem=5, M=Tr(.66, .42, 2.3)), 2.3)]
    for z in (-4.0, -.6, .6, 4.0): O += [Q(q, z) for q in asa(.9, .08, .016, "pintura_amarilla", marco((.65, -y1 - .045, z), N) @ Rot(90), n=1)]
    O += [Q(calm("placa_general", marco((.65, -y1 - .28, 1.55), N), .10), 1.9), Q(calm("alta_presion", marco((.65, -y1 - .263, -1.58), N), .08), -1.8), calm("rayas", marco((xa + .045, -y1 - .0455, 3.2), N) @ Rot(90), .06)]
    fija = armar("est_radiador", O, [("panel", (xb, 0, 0))], f, L, .5, kmin=.8, ao=.4)
    A = []
    for i, z in enumerate(Zs): T, e = tramo_radiador(D, h, .050, 11, sem=5 + i, bis=(-.36, .36)); A += [poner(q, Tr(0, 0, z)) for q in plano(T)]
    F = lambda x, z, y=.026: marco((x, -y, z), N); B2 = lambda x, z, y=.026: marco((x, y, z), Y)
    A += [calm("rasponazo_1", F(.8, 3.6), .3), calm("serie_9", F(1.5, 4.7), .16), cinta(.5, .12, "cinta_plata", F(1.9, -4.4, .0255), sem=4), cinta(.4, .11, "mli_ambar", F(.9, .9, .0255), sem=7)]
    A += [lin(barra("g", (x, 0, -L / 2 + .10), (x, 0, L / 2 - .10), .014, "titanio", 6)) for x in (.02, D - .02)]
    return [fija, armar("est_radiador__panel", A, e, f, L, .5, ao=.3)]

@conjunto
def tanque_ext(R, a, z0, z1, r, f, mt="aluminio", sem=0):
    """Tanque largo adosado al casco: cuerpo con casquetes, zunchos y toma."""
    c = Vector(pol(R, a)); h = r * .75; m = 4; cap = [(r * math.sin(math.pi / 2 * i / m), h - h * math.cos(math.pi / 2 * i / m)) for i in range(1, m + 1)]; p = [(0, z0)] + [(x, z0 + z) for x, z in cap] + [(x, z1 - z) for x, z in cap[::-1]] + [(0, z1)]
    O = [lin(poner(torno("t", p, mt, 18, suave=50), Tr(c.x, c.y)))]
    for k in (.16, .5, .84): z = z0 + (z1 - z0) * k; O.append(zc(poner(torno("z", [(r - .004, z - .035), (r + .014, z - .03), (r + .014, z + .03), (r - .004, z + .035)], "aluminio_cepillado" if mt != "aluminio_cepillado" else "pintura_gris", 18, suave=30), Tr(c.x, c.y)), f(z)))
    O += [zc(q, f(z1)) for q in [poner(torno("n", [(.05, z1 - .03), (.05, z1 + .05), (.03, z1 + .06), (0, z1 + .06)], "titanio", 10, suave=30), Tr(c.x, c.y)), tubo("p", [(c.x, c.y, z1 + .04), (c.x, c.y, z1 + .13), tuple(pol(R - r - .06, a, z1 + .13))], .018, "inox_usado", 7, curva=.05)]]
    return O

@P.pieza("est_carga")
def est_carga():
    D, L = medidas("est_carga"); R = D / 2; rc, r1, rs = 1.50, 1.45, 1.17; zs_ = 11.3; k = zs_ / L; z0, zA, zB, zC, zD, zE = .34, 1.55, 5.75, 8.35, 9.05, 10.0
    a0, a1, b0, b1 = zA + .35, zB - .30, zB + .25, zC - .25; tot = a1 - a0 + b1 - b0
    f = lambda z: k * (min(max(z - a0, 0), a1 - a0) + min(max(z - b0, 0), b1 - b0)) / tot if z < 12.18 else k + (1 - k) * min(1, (z - 12.18) / .24)
    Q = lambda q, z: zc(q, f(z)); O = []
    # popa: puerto trasero, dos motores y manta dorada
    O += puerto_cono(marco((0, 0, 0), (0, 0, -1)), .70, .30, sem=5) + [torno("t", [(.70, .24), (.72, .30), (.78, .62), (.80, .80)], "mli_plata", 32, suave=60), torno("a", [(R - .10, z0 + .02), (R - .10, z0), (R, z0 + .003), (R, z0 + .14), (R - .03, z0 + .15)], "aluminio", 60, suave=30), arrugar(torno("f", [(R - .10, z0 + .01), (R - .12, z0 + .30)] + rec(R - .16, z0 + .34, .78, .74, 6), "mli_plata", 56, suave=70), .012, .13, 8), pern_cil(R - .002, z0 + .07, 30, .013)]
    for a in (0, 180): M = marco(pol(1.36, a, .60), (0, 0, -1)); O += tobera(.075, .23, .50, "niobio", 24, 6, M) + [disco(.18, .14, "titanio", 24, z=-.20, M=M), poner(torno("e", [(.27, .0), (.30, .02), (.32, .05), (.30, .08)], "aluminio", 24), M @ Tr(0, 0, -.10))] + cano([M @ Vector((.14, 0, -.08)), M @ Vector((.28, .02, .02)), M @ Vector((.40, .05, -.12))], .020, "inox_usado")
    for a in (52, 128, 232, 308): O += asa(.6, .08, .017, "pintura_amarilla", marco(pol(1.2, a, .705), (0, 0, -1)) @ Rot(90 - a))
    O += coraza(R, [z0 + .15, zA], 12, f, "librea_mate", sem=16, seg=5, mezcla=.3)
    for a in (22, 112, 202, 292): O += racimo(mc(R, a, 1.0))
    O.append(zc(torno("s", [(R - .02, zA - .03), (R, zA), (R, zA + .05), (rc - .02, zA + .09)], "aluminio", 60, suave=30), 0))
    # cuerpo angosto con ocho tanques al costado
    O.append(lin(manta_cil(rec(rc - .012, zA + .02, rc - .012, zB, 12), 0, 360, 48, .014, "tela_gris", 3, qa=30, qz_=4, borde=0, prof=.016)))
    for z in (zA + .72, (zA + zB) / 2, zB - .55): O.append(Q(torno("m", [(rc - .03, z - .05), (1.62, z - .04), (1.62, z + .04), (rc - .03, z + .05)], "aluminio", 48, suave=30), z))
    for i in range(4):
        for s in (-1, 1): O += tanque_ext(1.80, 45 + 90 * i + s * 10.5, zA + .20 + .06 * (i % 2), zB - .32, .235, f, ("aluminio_cepillado", "pintura_gris", "mli_plata", "pintura_vieja")[(i + (s > 0)) % 4], i)
    for a, m in ((90, "pintura_blanca"), (270, "pintura_blanca")):   # radiadores chicos entre los tanques
        O += [lin(losa([(1.70, zA + .35), (1.70, zB - .45)], a - 17, a + 17, .028, m, 6, .006)), lin(repetir(nervio([(1.728, zA + .42), (1.728, zB - .52)], zA + .42, zB - .52, .045, .012, m), [Rot(a - 14 + 7 * i) for i in range(5)], 20))] + [Q(repetir(bl((.05, .05, .26), "aluminio", (0, 0, -.09)), [mc(1.70, a + d, z) for d in (-13, 13)]), z) for z in (zA + .72, (zA + zB) / 2, zB - .55)]
    for a in (0, 180): O += baranda(rc, a, zA + 1.2, 1.5, n=2) + baranda(rc, a, zB - 1.2, 1.5, n=2)
    O += haz(rc, 8, zA + .1, zB - .1, f, nc=5) + haz(rc, 188, zA + .1, zB - .1, f, ("hollin", "goma", "cobre"), nc=5) + [Q(caja_mli((.42, .62, .26), "mli_oro", n=6, amp=.012, sem=3, M=mc(rc, 352, 3.2) @ Tr(0, 0, .11)), 3.2)] + caja_ext(rc, 172, 4.3, .36, .50, .20, "pintura_gris", 2, sem=2)
    # cuerpo grande con radiadores blancos y paneles recogidos
    O += [Q(torno("s", [(rc - .02, zB - .10), (R - .02, zB - .02), (R + .006, zB + .02), (R + .006, zB + .09), (R - .03, zB + .10)], "aluminio", 60, suave=30), zB)]; O.append(lin(manta_cil(rec(R - .012, zB + .08, R - .012, zC, 9), 0, 360, 60, .014, "tela_traje", 6, qa=30, qz_=3, borde=0, prof=.016)))
    for q0, q1 in ((112, 160), (292, 340)): O += [lin(losa([(R + .004, zB + .25), (R + .004, zC - .20)], q0, q1, .030, "pintura_blanca", 10, .008)), lin(repetir(nervio([(R + .034, zB + .32), (R + .034, zC - .27)], zB + .32, zC - .27, .05, .014, "pintura_blanca"), [Rot(q0 + 4 + (q1 - q0 - 8) * i / 6) for i in range(7)], 20))]
    for a in (90, 270):
        M = mc(R - .02, a, (zB + zC) / 2); O += [lin(bl((.50, 2.1, .10), "aluminio", M=M @ Tr(0, 0, .05), b=.01)), lin(repetir(bl((.44, 2.0, .014), "panel_solar_oro", b=0), [M @ Tr(0, 0, .115 + .022 * i) for i in range(8)])), lin(bl((.48, 2.06, .03), "pintura_blanca", M=M @ Tr(0, 0, .302), b=.006))] + [Q(bl((.54, .07, .30), "aluminio", M=M @ Tr(0, y, .16), b=.008), (zB + zC) / 2 + y) for y in (-.72, .72)]   # paneles solares recogidos
    for a, z, r_, b in ((20, 6.8, .20, 0), (200, 7.3, .20, 180), (345 - 180, 6.4, .14, 0)): O += ojo(R, a, z, r_, bis=b)
    for a, z, l in ((8, 7.1, 1.4), (38, 7.0, 1.6), (188, 6.9, 1.6), (222, 7.1, 1.5), (68, 7.3, 1.0), (248, 6.8, 1.0)): O += baranda(R + .004, a, z, l)
    O += caja_ext(R, 52, 7.4, .60, .56, .24, "pintura_vieja", 3) + caja_ext(R, 235, 7.6, .64, .50, .22, "pintura_gris", 3, sem=2) + caja_ext(R, 354, 7.6, .50, .52, .20, "librea", 2, sem=1) + [Q(q, 6.5) for q in grampon(mc(R, 210, 6.35), .20)]
    # cono, cuerpo chico y compartimiento esferico
    O.append(Q(manta_cil(rec(R - .012, zC, r1 - .010, zD, 4), 0, 360, 60, .013, "tela_gris", 4, qa=30, borde=0, prof=.016), zC)); O += [Q(torno("a", [(q - .05, z - .05), (q + .006, z - .04), (q + .006, z + .04), (q - .05, z + .06)], "aluminio", 60, suave=30), zC) for q, z in ((R, zC), (r1, zD))]
    P_ = lambda q: zc(q, f(zs_)); O += [P_(q) for q in coraza(r1, [zD + .05, zE - .02], 10, f, "librea", sem=8, seg=5, mezcla=.25)] + [P_(torno("a", [(r1 - .04, zE - .05), (r1 + .008, zE - .04), (r1 + .008, zE + .03), (r1 - .04, zE + .04)], "aluminio", 48, suave=30)), P_(arrugar(torno("d", rec(r1 - .01, zE, .98, zE + .38, 5) + [(.86, zE + .43), (.72, zE + .50)], "mli_oro", 48, suave=70), .010, .13, 2)), P_(arrugar(torno("s", [(rs * math.cos(gr(t)), zs_ + rs * math.sin(gr(t))) for t in range(-52, 53, 8)], "tela_gris", 48, suave=80), .010, .16, 8)), P_(torno("s", [(rs + .012, zs_ - .05), (rs + .020, zs_ - .04), (rs + .020, zs_ + .04), (rs + .012, zs_ + .05)], "aluminio", 48, suave=30))]
    O += [P_(q) for q in puerto_cono(mc(1.30, 0, zs_), .70, .34, sem=3)]
    for a in (90, 180, 270): M = mc(rs - .02, a, zs_ + .02); O += [P_(q) for q in [disco(.44, .06, "aluminio", 32, M=M), disco(.37, .09, "pintura_blanca" if a != 180 else "pintura_crema", 28, z=.01, M=M), pern([M @ Rot(45 * i) @ Tr(.405, 0, .06) for i in range(8)], .013), poner(tubo("m", [(-.14, 0, .10), (-.14, 0, .16), (.14, 0, .16), (.14, 0, .10)], .013, "pintura_amarilla", 8, curva=.03), M)]]
    O += [zfun(q, lambda x, y, z: f(max(12.19, z))) for q in [torno("n", [(.98, zs_ + .61), (.86, zs_ + .76), (.76, zs_ + .94), (.73, zs_ + 1.16)], "tela_gris", 40, suave=60)]] + [zc(q, 1) for q in puerto_cono(marco((0, 0, L), Z), .70, .20, sem=4)]
    for a in (45, 135, 225, 315): O += [P_(q) for q in asa(.7, .07, .015, "pintura_amarilla", mc(rs + .005, a, zs_ + .02) @ Rot(90), n=1)] + [Q(q, zC) for q in asa(.7, .08, .016, "pintura_amarilla", mc((R + r1) / 2 + .01, a + 20, (zC + zD) / 2, math.degrees(math.atan2(R - r1, zD - zC))) @ Rot(90), n=0)]
    O += [P_(q) for q in caja_ext(r1, 60, 9.5, .50, .46, .18, "pintura_vieja", 2) + caja_ext(r1, 240, 9.5, .46, .50, .20, "aluminio_negro", 2, sem=3) + baranda(r1, 20, 9.5, .7) + baranda(r1, 160, 9.5, .7) + foco(mc(.925, 60, 12.0, 37), 60, "espejo")]
    M = mc((R + r1) / 2, 300, (zC + zD) / 2, 40); p = M @ Vector((0, 0, .5)); O += [Q(q, zC) for q in [disco(.12, .05, "aluminio", 18, M=M), barra("m", tuple(M.to_translation()), tuple(p), .032, "aluminio", 10)] + reflector_p(.36, .24, "pintura_blanca", "carbono_mate", marco(p + pol(.045, 300, .03), pol(.8, 300, .6)), n=28, cost=6)]
    for a, z, l, inc in ((70, 1.4, 1.1, 40), (250, 1.4, 1.1, 40), (100, zC + .3, .8, 55)): b = mc(R - (.0 if z < 5 else .24), a, z).to_translation(); O += [Q(q, z) for q in [torno_en([(.05, -.02), (.05, .06), (.025, .10), (0, .10)], "aluminio", marco(b, pol(1, a))), barra("v", tuple(b), tuple(b + pol(math.cos(gr(inc)), a, math.sin(gr(inc))) * l), .009, "titanio", 6)]]
    O += [calc("placa_general", R + .006, 28, 6.4, .15), calc("serie_6", R, 78, 1.3, .24), calc("hipergolico", R, 168, 1.3, .16), calc("no_pisar", R + .036, 136, 7.4, .13), calc("polvo_gris", R + .036, 316, 6.6, .9), calc("negro_chorreado_0", R, 22, 1.62, .5), calc("negro_chorreado_1", R, 202, 1.62, .5), cinta_cil(R + .006, 178, 7.9, .7, .15, "cinta_plata", 12, sem=3), cinta_cil(R + .006, 60, 6.2, .5, .12, "mli_ambar", 60, sem=5), cinta_cil(rc + .006, 200, 2.6, .5, .12, "kevlar", -25, sem=8)]
    return [armar("est_carga", O, pila(L), f, L, kmin=.72, ao=.6)]

def articulado(ps, r, d, mt="pintura_blanca", rj=None, lj=None, ejes=None):
    """Brazo de tubos: tramos entre los puntos ps y una articulacion con motor en cada quiebre."""
    ps = [Vector(p) for p in ps]; O = []; rj = rj or r * 1.7; lj = lj or r * 5
    for i, (a, b) in enumerate(zip(ps, ps[1:])):
        u = (b - a).normalized(); L_ = (b - a).length; O += [barra("b", tuple(a), tuple(b), r, mt, 14)] + [torno_en([(r - .002, -r * .5), (r * 1.18, -r * .4), (r * 1.18, r * .4), (r - .002, r * .5)], "aluminio", marco(a + u * L_ * k, u), 10) for k in (.14, .5, .86)]
    for i, p in enumerate(ps[1:-1] if ejes is None else ps):
        e = (ejes[i] if ejes else d); O += actuador(tuple(p), e, rj, lj, "pintura_blanca" if i % 2 else "aluminio", "aluminio_oro", 6)
    return O

@P.pieza("est_lab_grande")
def est_lab_grande():
    D, L = medidas("est_lab_grande"); R = D / 2; Rb = R - .10; h = .92; zp = 3.1; zT = L - .55; k = zp / L
    a0, a1 = zp + 1.5, zT - .3; f = lambda z: 0.0 if z < h + .1 else k * min(1, (z - h - .1) / .55) if z < zp - 1.36 + .001 else k if z < a0 else k + (1 - k) * min(1, (z - a0) / (a1 - a0))
    Q = lambda q, z: zc(q, f(z)); O = [zc(q, 0) for q in extremo(Rb, 0, -1, h, sem=8, base="mli_plata")]
    zs = [h + .05, zp - 1.36, zp + 1.36, 6.15, 7.8, 9.3, zT]; O.append(zc(torno("a", [(Rb - .05, h - .022), (Rb, h - .018), (Rb, h + .048), (Rb - .05, h + .052)], "aluminio", 60, suave=30), 0))
    O += coraza(Rb, zs, 12, f, sem=21, fase=15, salta={(1, 10), (1, 11), (1, 0), (4, 6)}, raros={(3, 2): "aluminio_cepillado", (5, 8): "pintura_crema"}, mezcla=.12)
    # puerto lateral del lomo, con su manta
    m = manta_cil(rec(Rb - .020, zs[1] + .01, Rb - .020, zs[2] - .01, 14), -44.6, 44.6, 24, .012, "mli_plata", 4, borde=.010); O += [zc(q, k) for q in [horadar(m, Rb, [(0, zp)])] + puerto(mc(R, 0, zp), sem=12) + [silla(Rb - .010, 0, zp, 1.10, R - .115, 1.42, "mli_oro", sem=5)]]
    O.append(lin(manta_cil(rec(Rb - .016, zs[4] + .01, Rb - .016, zs[5] - .01, 8), 195.4, 224.6, 10, .010, "mli_oro", 3, borde=.010)))
    # tapa del extremo: ventanas, esclusa chica de equipos y base del brazo
    O += [zc(q, 1) for q in [torno("t", [(Rb - .04, zT - .03), (Rb, zT - .02), (Rb, zT + .05), (Rb - .06, zT + .10), (1.78, zT + .36), (1.70, zT + .38)], ["aluminio", "aluminio", "aluminio", "librea", "aluminio"], 60, suave=30), torno("t", [(1.70, zT + .38), (0, zT + .38)], "pintura_blanca", 48), pern_circ(1.74, zT + .37, 24, .013)]]
    zq = zT + .38; E_ = lambda x, y, e=0.0: Tr(x, y, zq + e)
    for y in (-.72, .72):
        O += [zc(q, 1) for q in ventana_red(.27, "titanio", "vidrio_oscuro", 12, .06, E_(.55, y))]; T = E_(.55, y) @ Tr(.40, 0, .04) @ Rot(-68, "Y") @ Tr(.33, 0, 0); O += [zc(q, 1) for q in (disco(.33, .025, "aluminio", 24, M=T), disco(.26, .036, "pintura_gris", 20, z=.002, M=T), bl((.10, .20, .06), "aluminio", M=E_(.93, y, .025), b=.008))]
    M = E_(1.18, 0); O += [zc(q, 1) for q in [torno_en([(.44, -.05), (.46, .0), (.46, .06), (.40, .08), (.40, .30), (.43, .31), (.43, .37), (.36, .38), (0, .38)], ["aluminio", "aluminio", "aluminio", "mli_plata", "aluminio", "aluminio", "aluminio", "pintura_crema"], M, 32), pern([M @ Rot(30 * i) @ Tr(.40, 0, .37) for i in range(12)], .012)] + asa(.45, .06, .014, "pintura_amarilla", M @ Tr(0, 0, .38))]
    O += [zc(q, 1) for s in (-1, 1) for q in asa(1.3, .08, .016, "pintura_amarilla", E_(0, s * 1.35) @ Rot(8 * s), n=1) + caja_elec(.42, .34, .16, ("pintura_blanca", "aluminio_negro")[s > 0], 2, M=E_(-.10, s * .95))]
    O += [zc(q, 1) for q in puerto_en_tapa(E_(-.78, 0))]
    # plataforma expuesta
    zP = zq + .22; Lp = 4.05; xt, xb = -.86, -1.62; w = 1.06; c = zP + Lp / 2; W = lambda q: zc(q, 1)
    O += [W(bl((xt - xb, 2 * w, Lp), "pintura_blanca", ((xt + xb) / 2, 0, c), .03)), W(viga("v", (-.78, 0, zq - .05), (-1.24, 0, zP + .1), .9, .62, "aluminio", .03))]
    O += [W(q) for x in (xt + .004, xb - .004) for q in [bl((.02, 2 * w + .02, .10), "aluminio", (x, 0, zP + Lp * t), .004) for t in (.02, .34, .66, .98)] + [bl((.014, .10, Lp), "aluminio", (x, y, c), .004) for y in (-w + .05, 0, w - .05)]] + [W(bl((xt - xb + .02, .02, .10), "aluminio", ((xt + xb) / 2, s * (w + .002), zP + Lp * t), .004)) for s in (-1, 1) for t in (.02, .34, .66, .98)]
    Gx = lambda x, y, z: Matrix.Translation((x, y, z)) @ marco((0, 0, 0), X)
    cajas = [(1, .17, 1.10, .92, .86, "mli_plata"), (1, .50, 1.12, .88, .74, "mli_oro"), (1, .83, 1.06, .94, .82, "librea"), (-1, .17, 1.08, .90, .78, "librea_mate"), (-1, .50, 1.14, .94, .88, "mli_plata"), (-1, .83, 1.10, .86, .80, "mli_oro")]
    for i, (s, t, a_, b_, e, mt) in enumerate(cajas):   # experimentos enchufados en los costados
        z = zP + Lp * t; y = s * (w + .10 + b_ / 2); B_ = Tr((xt + xb) / 2 + .04 * (i % 3), y, z); O += [W(torno_en([(.24, -.03), (.24, .10), (.17, .11), (.17, .16)], "aluminio", marco(((xt + xb) / 2, s * w, z), (0, s, 0)), 18))]
        O += [W(q) for q in ([caja_mli((e, b_, a_), mt, n=7, amp=.014, sem=i + 2, M=B_)] if mt[:3] == "mli" else [bl((e, b_, a_), mt, M=B_, b=.025), bl((.014, b_ * .8, a_ * .8), mt, M=B_ @ Tr(e / 2 + .003), b=.004), aletas(b_ * .7, a_ * .5, .05, 9, .012, "aluminio_negro", B_ @ Tr(e / 2 + .008) @ marco((0, 0, 0), X))])] + [W(q) for q in asa(.5, .07, .014, "pintura_amarilla", marco(tuple(B_ @ Vector((e / 2 + .006, s * b_ * .36, 0))), X) @ Rot(90), n=0) + (lente(B_ @ Tr(-e / 2 + .01, 0, .2) @ Rot(-90, "Y"), .13, .22) if i % 2 else conector(.04, M=B_ @ Tr(-e / 2 + .004, .1 * s, -.2) @ Rot(-90, "Y")))]
    for y, a_, e, mt in ((-.55, .92, .66, "librea"), (.55, .88, .74, "mli_plata")): B_ = Tr((xt + xb) / 2, y, zP + Lp + .10 + .30); O += [W(torno_en([(.22, -.03), (.22, .12)], "aluminio", marco(((xt + xb) / 2, y, zP + Lp), Z), 18)), W(caja_mli((e, a_, .60), mt, n=6, amp=.013, sem=9, M=B_) if mt[:3] == "mli" else bl((e, a_, .60), mt, M=B_, b=.025))]
    O += [W(q) for q in orb(.62, .50, .26, "pintura_vieja", Gx(xt, .42, zP + .75), sem=2) + orb(.56, .62, .22, "aluminio_negro", Gx(xt, -.45, zP + 2.35), sem=5, alet=7) + grampon(Gx(xt, .45, zP + 2.45), .20) + [disco(.14, .06, "aluminio", 18, M=Gx(xt, -.5, zP + .8)), barra("m", (xt, -.5, zP + .8), (xt + .62, -.5, zP + .8), .035, "aluminio", 10), esf(.08, "aluminio_negro", (xt + .62, -.5, zP + .8), 14)] + reflector_p(.34, .24, "pintura_blanca", "carbono_mate", marco((xt + .70, -.5, zP + .86), (.8, -.1, .5)), n=28, cost=6)]
    for y, z in ((-.98, zP + 1.3), (.98, zP + 1.3), (-.98, zP + 3.1), (.98, zP + 3.1)): O += [W(q) for q in asa(1.3, .08, .016, "pintura_amarilla", Gx(xt, y, z), n=1)]
    O += [W(q) for q in mazo([(-.86, .60, zq + .004), (-.80, .66, zq + .12), (-.84, .72, zP + .3), (xt + .02, .74, zP + 1.0)], .022, "hollin", 4, curva=.08) + mazo([(-.86, -.60, zq + .004), (-.80, -.66, zq + .12), (-.84, -.72, zP + .3), (xt + .02, -.74, zP + 1.6)], .022, "plastico_blanco", 4, curva=.08)]
    # brazo de la plataforma: de la tapa hasta las cajas
    ps = [(.10, 0, zq + .16), (.42, .12, zq + .62), (1.25, .35, zq + 2.35), (-.10, .55, zq + 3.55), (-.52, .55, zq + 3.62)]; O += [W(q) for q in [torno_en([(.24, -.02), (.24, .05), (.16, .08), (.16, .20)], "aluminio", marco((.10, 0, zq), Z), 20)] + articulado(ps, .085, Y, rj=.15, lj=.42, ejes=[Z, Y, Y, Y, X]) + [torno_en([(.12, -.02), (.12, .14), (.09, .16), (.09, .22), (0, .22)], ["aluminio", "aluminio", "titanio", "hollin"], marco((-.62, .55, zq + 3.62), (-1, 0, 0)), 16)] + lente(marco((-.45, .55, zq + 3.80), (-.6, 0, .4)), .05, .12) + foco(marco((1.33, .35, zq + 2.5), (.8, 0, .4)), 30)]
    # cuerpo: munones, barandas, cajas y cables
    for a, z in ((90, 1.35), (270, 1.35), (90, zT - .5), (270, zT - .5), (180, 5.4)): O += [Q(q, z) for q in munon(Rb, a, z)]
    for a, z, l in ((60, 5.6, 1.5), (60, 8.2, 1.6), (120, 3.1, 1.6), (120, 7.0, 1.5), (168, 8.5, 1.6), (205, 3.0, 1.6), (240, 5.3, 1.6), (240, 8.6, 1.4), (300, 6.9, 1.6), (345, 8.4, 1.6), (15, 5.8, 1.3)): O += baranda(Rb, a, z, l)
    for a, z in ((30, zs[3]), (90, zs[2]), (150, zs[4]), (222, zs[3]), (285, zs[4]), (330, zs[2] + .2)): O += baranda(Rb, a, z, .75, False)
    O += haz(Rb, 75, h + .2, zT - .1, f, ("hollin", "plastico_blanco", "goma", "hollin"), nc=9) + haz(Rb, 255, h + .2, zT - .1, f, ("plastico_blanco", "cobre", "hollin"), nc=9)
    for a, z, w_, hh, d, m, n in ((105, 5.2, .84, .62, .26, "librea", 3), (140, 8.9, .70, .60, .24, "pintura_blanca", 2), (222, 1.7, .60, .60, .22, "pintura_gris", 3), (272, 5.5, .84, .56, .28, "librea", 3), (318, 8.7, .56, .50, .22, "aluminio_negro", 2), (28, 7.2, .60, .46, .20, "pintura_crema", 2)): O += caja_ext(Rb, a, z, w_, hh, d, m, n, sem=int(a))
    O += [Q(caja_mli((.90, .60, .34), "mli_plata", n=7, amp=.014, sem=8, M=mc(Rb, 190, 5.0) @ Tr(0, 0, .155)), 5.0)] + grampon(mc(Rb, 312, 5.2), .22) + [q for a, z, g in ((45, zT - .25, -55), (135, 1.3, 55), (330, zT - .25, -40)) for q in foco(mc(Rb, a, z), g, "luz_blanca" if a < 200 else "espejo")]
    O += [calc("placa_general", Rb, 45, 5.0, .15), calc("serie_8", Rb, 105, 6.6, .20), calc("no_pisar", Rb, 180, 6.6, .12), calc("polvo_gris", Rb, 135, 5.3, .8), calc("oxido_chorreado_1", Rb, 222, 1.25, .35), calc("quemadura_1", Rb, 330, 6.6, .45), calc("salida", Rb, 58, 1.41, .10), cinta_cil(Rb, 165, 7.3, .7, .14, "cinta_plata", 15, sem=2), cinta_cil(Rb, 350, 6.7, .5, .12, "mli_ambar", 68, sem=7), W(calm("rayas_rojas", Gx(xt + .015, 0, zP + Lp * .98), .05)), W(calm("polvo_gris", Gx(xt + .001, .5, zP + 1.6), .6)), W(calm("no_tocar", E_(-.05, -.95, .164), .07))]
    return [armar("est_lab_grande", O, pila(L), f, L, kmin=.8, ao=.65)]
@conjunto
def puerto_en_tapa(M):
    """Mecanismo que sujeta la plataforma a la tapa: aro ancho con garras."""
    return [torno_en([(.52, -.03), (.52, .10), (.46, .12), (.46, .20), (.36, .21), (.36, .08), (0, .08)], ["aluminio", "aluminio", "titanio", "aluminio_cepillado", "aluminio", "pintura_gris"], M, 28), pern([M @ Rot(30 * i) @ Tr(.49, 0, .115) for i in range(12)], .014), repetir(bl((.10, .16, .14), "aluminio_negro", (.52, 0, .07), .01), [M @ Rot(90 * i + 45) for i in range(4)])]

@P.pieza("est_logistica")
def est_logistica():
    D, L = medidas("est_logistica"); R = D / 2; h = .80; f = rampa(h + .10, L - h - .10); O = [zc(q, 0) for q in extremo(R, 0, -1, h, sem=13, mt="aluminio", base="mli_plata")] + [zc(q, 1) for q in extremo(R, L, 1, h, sem=14, mt="aluminio", base="mli_plata")]
    for z0 in (h - .02, L - h - .05): O.append(zc(torno("a", [(R - .05, z0 - .002), (R, z0 + .002), (R, z0 + .068), (R - .05, z0 + .072)], "aluminio_cepillado", 60, suave=30), 0 if z0 < L / 2 else 1))
    c = L / 2; zs = [h + .05, c, L - h - .05]; O += coraza(R, zs, 12, f, "aluminio", sem=31, raros={(0, 2): "librea", (0, 3): "librea", (1, 2): "librea", (1, 3): "librea", (0, 8): "librea", (1, 8): "librea", (1, 9): "librea_mate", (0, 9): "librea", (0, 5): "aluminio_cepillado", (1, 11): "pintura_vieja"}, mezcla=.10); Q = lambda q, z: zc(q, f(z))
    for i in range(12): O.append(lin(repetir(nervio([(R + .002, zs[0] + .10), (R + .002, zs[2] - .10)], zs[0] + .10, zs[2] - .10, .035, .022, "aluminio"), [Rot(30 * i + d) for d in (10, 20)], 20)) if i not in (2, 3, 8, 9) else lin(repetir(nervio([(R + .002, zs[0] + .10), (R + .002, zs[2] - .10)], zs[0] + .10, zs[2] - .10, .02, .008, "librea"), [Rot(30 * i + 15)], 20)))
    for a, z in ((0, h + .02), (180, h + .02), (0, L - h - .02), (180, L - h - .02), (270, c)): O += [Q(q, z) for q in munon(R, a, z, .075, .24)]
    for a in (45, 135, 225, 315): O += baranda(R + .024, a, c - .62, 1.0, n=0) + baranda(R + .024, a, c + .62, 1.0, n=0)
    for a, z in ((75, c), (105, c), (255, c + .02), (285, c), (165, zs[2] - .12), (15, zs[0] + .14)): O += baranda(R + .010, a, z, .8, False, 1)
    O += [Q(q, z) for a, z in ((75, c + .62), (255, c - .62)) for q in grampon(mc(R + .004, a, z), .24)]
    for a, z, w, hh, d, m, n in ((195, c + .55, .60, .62, .24, "pintura_blanca", 3), (345, c - .55, .66, .54, .22, "librea", 3), (165, c - .5, .50, .50, .22, "pintura_gris", 2), (14, c + .6, .46, .50, .20, "aluminio_negro", 2)): O += caja_ext(R + .018, a, z, w, hh, d, m, n, sem=int(a))
    O += [Q(caja_mli((.74, .60, .30), "mli_oro", n=7, amp=.013, sem=4, M=mc(R, 225 + 70, c + .5) @ Tr(0, 0, .13)), c + .5)] + haz(R + .006, 120, h + .15, L - h - .15, f, nc=5) + haz(R + .024, 300, h + .15, L - h - .15, f, ("plastico_blanco", "hollin"), nc=5) + foco(mc(R, 60, L - h - .22), -50) + foco(mc(R, 240, h + .22), 50, "espejo")
    O += [calc("placa_general", R + .002, 82, c + .1, .15), calc("serie_5", R, 105, c - .7, .26), calc("max_carga", R, 98, c + .55, .12), calc("no_pisar", R, 262, c + .8, .13), calc("polvo_gris", R, 100, c - .1, .8), calc("oxido_chorreado_2", R, 75, c - .8, .4), cinta_cil(R, 250, c - .9, .6, .13, "cinta_plata", 15, sem=2), cinta_cil(R, 112, c + .95, .4, .11, "mli_ambar", 68, sem=7)]
    return [armar("est_logistica", O, pila(L), f, L, kmin=.9, ao=.6)]

@P.pieza("est_esclusa")
def est_esclusa():
    D, L = medidas("est_esclusa"); R = D / 2; h = .72; zs1 = 2.55; zs2 = 3.02; rc = .98; zf = L - .30; f = lambda z: 0.0 if z < h + .1 else .45 * (z - h - .1) / (zs1 - h - .2) if z < zs1 - .1 else .45 if z < zs2 + .1 else .45 + .55 * (z - zs2 - .1) / (zf - zs2 - .2) if z < zf - .1 else 1.0
    Q = lambda q, z: zc(q, f(z)); O = [zc(q, 0) for q in extremo(R, 0, -1, h, sem=17, base="mli_oro")]; O.append(zc(torno("a", [(R - .05, h - .022), (R, h - .018), (R, h + .048), (R - .05, h + .052)], "aluminio", 60, suave=30), 0))
    O += coraza(R, [h + .05, zs1], 12, f, sem=41, raros={(0, 7): "pintura_crema"}, mezcla=.12)
    O += [Q(torno("s", [(R - .04, zs1 - .03), (R, zs1 - .02), (R, zs1 + .05), (R - .03, zs1 + .08)], "aluminio", 60, suave=30), zs1 + .05), Q(arrugar(torno("h", rec(R - .05, zs1 + .06, rc + .10, zs2 - .02, 6) + [(rc - .01, zs2 + .04)], "mli_plata", 60, suave=70), .012, .14, 4), zs1 + .05)]
    # camara angosta de salida, con manta y aros
    O.append(lin(manta_cil(rec(rc - .010, zs2, rc - .010, zf, 12), 0, 360, 48, .012, "tela_traje", 6, qa=30, qz_=4, borde=0, prof=.016)))
    for z in (zs2 + .10, (zs2 + zf) / 2, zf - .06): O.append(Q(torno("m", [(rc - .03, z - .05), (rc + .03, z - .04), (rc + .03, z + .04), (rc - .03, z + .05)], "aluminio", 48, suave=30), z))
    # tapa con la escotilla de salida: marco, puerta rebatida hacia adentro y toldo termico
    W = lambda q: zc(q, 1); O += [W(q) for q in [torno("t", [(rc - .02, zf - .04), (rc + .06, zf - .02), (rc + .06, zf + .08), (rc - .04, zf + .12), (.72, zf + .13), (.70, zf + .20), (.62, zf + .20), (.60, zf + .12), (.60, zf + .02), (0, zf + .02)], ["aluminio", "aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio_cepillado", "goma", "aluminio", "pintura_crema"], 44, suave=30), pern_circ(.86, zf + .125, 24, .014), disco(.56, .09, "pintura_blanca", 32, z=zf + .02), torno("p", [(.57, zf + .02), (.57, zf + .07), (.50, zf + .085)], "aluminio", 32)] + ventana_red(.13, "titanio", "vidrio_oscuro", 10, .03, Tr(0, .22, zf + .11)) + [disco(.10, .05, "aluminio", 16, z=zf + .11, M=Tr(0, -.10)), poner(barra("m", (-.22, 0, 0), (.22, 0, 0), .015, "pintura_amarilla", 8), Tr(0, -.10, zf + .19) @ Rot(35)), repetir(bl((.10, .06, .05), "titanio", (.55, 0, zf + .13), .008), [Rot(45 * i + 20) for i in range(8)])]]
    O += [W(q) for a in (0, 90, 180, 270) for q in asa(.62, .09, .017, "pintura_amarilla", marco(pol(.80, a + 45, zf + .125), Z) @ Rot(-45 + a), n=0)]; O.append(W(torno("o", [(.70, zf + .19), (.73, zf + .19), (.755, zf + .30), (.735, zf + .30)], "tela_traje", 32, suave=50))); O.append(W(toro("o", .745, .014, "aluminio", 0, 32, 6))); O[-1].data.transform(Tr(0, 0, zf + .295))
    # cuatro tanques esfericos de gas sobre el hombro, con cuna y manta, y su tuberia
    for i, (a, mt) in enumerate(((45, "mli_plata"), (135, "tela_traje"), (225, "mli_plata"), (315, "tela_gris"))):
        c = Vector(pol(1.45, a, zs2 + .62)); zq = c.z; T = arrugar(esf(.50, mt, tuple(c), 28), .012, .14, i + 2); O += [Q(q, zq) for q in [T, poner(torno("z", [(.498, -.04), (.522, -.035), (.522, .035), (.498, .04)], "aluminio", 32, suave=30), Tr(*c)), poner(torno("n", [(.10, .46), (.10, .54), (.05, .55), (.05, .62), (0, .62)], "titanio", 14, suave=30), Tr(*c))]]
        for d in (-34, 34, 180 - 24, 180 + 24): q0 = c + Vector(pol(.51, a + d, 0)); q1 = Vector(pol(R - .16, a + (13 if d == 34 else -13), zs1 + .06)) if abs(d) == 34 else Vector(pol(rc - .02, a + (14 if d < 180 else -14), zq - .25)); O.append(Q(barra("p", tuple(q0), tuple(q1), .026, "aluminio", 8), zq))
        O += [Q(q, zq) for q in cano([c + Vector((0, 0, .60)), c + Vector((0, 0, .74)), Vector(pol(rc + .20, a, c.z + .74)), Vector(pol(rc + .05, a + 12, c.z + .55))], .016, "inox_usado")]
    for a in (0, 90, 180, 270): O += baranda(rc + .005, a, zs2 + .78, 1.1, n=1) + baranda(rc + .005, a + 45, zf - .42, .62, n=0)
    for a, z, l in ((15, 1.65, 1.3), (105, 1.65, 1.3), (165, 1.65, 1.3), (255, 1.65, 1.3), (315, 1.65, 1.3)): O += baranda(R, a, z, l, n=1)
    for a in (0, 90, 180, 270): O += [Q(q, zs1 + .1) for q in asa(.62, .09, .017, "pintura_amarilla", mc(1.58, a, zs1 + .27, 63) @ Rot(90), n=0)]
    for a in (45, 225): O += [zc(q, 0) for q in munon(R, a, h + .02, .07, .22)] + [Q(q, zs1 - .02) for q in munon(R, a, zs1 - .02, .07, .22)]
    for a, z, w, hh, d, m, n in ((75, 1.7, .74, .62, .26, "librea", 3), (200, 1.75, .66, .60, .24, "pintura_blanca", 3), (285, 1.65, .60, .66, .24, "pintura_gris", 2), (345, 1.7, .50, .46, .22, "aluminio_negro", 2)): O += caja_ext(R, a, z, w, hh, d, m, n, sem=int(a))
    # caja de herramientas y luces junto a la salida
    O += [W(q) for q in orb(.52, .46, .22, "librea", mc(rc - .006, 68, zf - .34), sem=4) + orb(.44, .40, .18, "pintura_vieja", mc(rc - .006, 202, zf - .36), sem=6) + foco(mc(rc + .04, 22, zf - .10), -60) + foco(mc(rc + .04, 158, zf - .10), -60) + foco(mc(rc + .04, 270 + 22, zf - .10), -60, "espejo")] + grampon(mc(R, 135, 1.75), .22) + haz(R, 120, h + .15, zs1 - .1, f, nc=3) + haz(R, 300, h + .15, zs1 - .1, f, ("plastico_blanco", "hollin", "cobre"), nc=3)
    O += [calc("placa_general", R, 150, 1.45, .14), calc("serie_3", R, 90, 1.12, .22), calc("salida", rc + .032, 45, (zs2 + zf) / 2, .06), calc("no_pisar", R, 240, 2.2, .12), calc("polvo_gris", R, 135, 1.25, .6), calc("quemadura_1", R, 315, 1.2, .4), W(calm("empujar", Tr(-.28, .02, zf + .1105), .05)), W(calm("no_abrir", Tr(0, -.36, zf + .1105), .06)), cinta_cil(R, 180, 2.2, .6, .13, "cinta_plata", 15, sem=2), cinta_cil(R, 60, 1.1, .4, .11, "mli_ambar", 68, sem=7)]
    return [armar("est_esclusa", O, pila(L), f, L, kmin=.9, ao=.55)]

@P.pieza("est_cupula")
def est_cupula():
    D, L = medidas("est_cupula"); R = D / 2; zb, zt = .42, 1.18; rb, rt = 1.17, .66; q6 = lambda r_, z, e=0: [pol(r_, 60 * i + 30 + e, z) for i in range(6)]; f = rampa(.20, .34)
    O = puerto(marco((0, 0, 0), (0, 0, -1)), 1.03, .22, sem=21, tapa="pintura_crema"); O += [arrugar(torno("b", [(1.10, .10), (1.30, .13), (1.40, .17), (1.41, .28), (1.36, .37), (1.20, zb), (1.05, zb)], "mli_plata", 60, suave=60), .010, .13, 3), torno("a", [(1.12, .015), (1.40, .035), (1.47, .06), (1.47, .10), (1.40, .13), (1.12, .13)], ["aluminio", "aluminio", "aluminio", "librea", "librea"], 72, suave=30), pern_cil(1.468, .08, 24, .012)]
    for i in range(12): O.append(poner(losa([(1.400, .165), (1.400, .30)], 1, 29, .027, "librea" if i not in (3, 8) else "pintura_crema", 4, .004), Rot(30 * i)))
    B0, T0 = q6(rb, zb - .01), q6(rt, zt)
    for i in range(6):   # ventanas trapezoidales con las tapas abiertas
        a, b, c, d = B0[i], B0[(i + 1) % 6], T0[(i + 1) % 6], T0[i]; M, q = en_cara([a, b, c, d]); e1, e2 = trap_int(q, .080), trap_int(q, .118); O += [marco2d(q, e1, .07, "librea", .010, -.05, M), marco2d(trap_int(q, .066), e2, .05, "aluminio", .005, -.015, M), marco2d(trap_int(q, .113), trap_int(q, .128), .012, "goma", 0, .016, M), plancha(trap_int(q, .111), .014, "vidrio", 0, -.002, M), marco2d(e1, trap_int(q, .134), .02, "aluminio_negro", 0, -.05, M), pern([M @ Tr(x, y, .035) for x, y in borde(trap_int(q, .092), 14)], .010)]
        n_ = M.to_3x3() @ Vector((0, 0, 1)); m0 = (a + b) / 2; eje = (b - a).normalized(); g = (112, 104, 118, 96, 110, 122)[i]; Rm = Matrix.Translation(m0 + n_ * .06) @ Matrix.Rotation(gr(g), 4, eje) @ Matrix.Translation(-m0)
        tp = trap_int(q, .050); H_ = Rm @ M; mt_ = "librea" if i != 4 else "pintura_crema"; O += [plancha(tp, .030, "aluminio", .005, 0, H_), marco2d(tp, trap_int(q, .14), .018, mt_, .004, .030, H_), plancha(trap_int(q, .17), .022, mt_, .008, .030, H_), marco2d(trap_int(q, .095), trap_int(q, .118), .012, "goma", 0, -.012, H_)]
        for t in (.22, .78): p = a.lerp(b, t) + n_ * .03; O += [poner(torno("b", [(0, -.06), (.026, -.06), (.026, .06), (0, .06)], "titanio", 10, suave=30), marco(p, eje)), bl((.06, .06, .06), "aluminio", M=marco(p, n_), b=.008)]
        O += asa(.32, .045, .011, "pintura_amarilla", H_ @ Tr(0, .02, .05)); s = a.lerp(d, .5) + n_ * .02; O.append(barra("v", tuple(a + n_ * .03), tuple(d + n_ * .03), .020, "aluminio", 7))
    O += [torno("t", [(rt * math.cos(gr(30)) + .02, zt - .02), (.60, zt + .015), (.53, zt + .05), (.51, zt + .12), (.47, zt + .135), (.41, zt + .135), (.39, zt + .11)], ["librea", "librea", "librea", "aluminio", "aluminio", "goma"], 44, suave=30), torno("v", [(.40, zt + .11), (0, zt + .11)], "vidrio", 32), pern_circ(.49, zt + .128, 16, .011), placa("h", [tuple(p.xy) for p in q6(rt + .004, 0)], .03, "librea", "XY", .004, [[tuple(pol(.52, 12 * i).xy) for i in range(30)]])]; poner(O[-1], Tr(0, 0, zt))
    H_ = Tr(-.52, 0, zt + .165) @ Rot(-118, "Y") @ Tr(.47, 0, 0); O += [disco(.45, .028, "aluminio", 32, M=H_), disco(.36, .022, "librea", 28, z=-.022, M=H_), toro_en(.40, .012, "goma", H_ @ Tr(0, 0, .03), 32, 6), bl((.10, .26, .08), "aluminio", (-.515, 0, zt + .10), .01), poner(torno("b", [(0, -.15), (.024, -.15), (.024, .15), (0, .15)], "titanio", 10, suave=30), Tr(-.52, 0, zt + .14) @ Rot(90, "X"))] + [bl((.06, .06, .10), "aluminio", M=H_ @ Tr(-.46, y, .02), b=.008) for y in (-.09, .09)]
    # interior: aro de apoyo, pantallas y baranda azul
    for a in (100, 250): M = marco(pol(.80, a, .34), -pol(1, a, -.9)); O += [bl((.34, .24, .03), "plastico_negro", M=M, b=.008), bl((.30, .19, .002), "pantalla", M=M @ Tr(0, 0, .0165)), barra("p", tuple(pol(.84, a, .10)), tuple(pol(.82, a, .35)), .014, "aluminio", 8)]
    O.append(torno("i", [(1.10, zb), (1.06, .14), (.92, .13), (.90, .10)], "pintura_crema", 40)); O.append(toro("i", .97, .014, "tela_azul", 0, 40, 6)); O[-1].data.transform(Tr(0, 0, .145))
    for a in range(0, 360, 60): O += asa(.34, .06, .013, "pintura_amarilla", mc(1.425, a + 12, .235), n=0)
    O += munon(1.46, 195, .08, .05, .14) + grampon(mc(1.42, 45, .24), .12) + [bl((.24, .14, .12), "aluminio_negro", M=mc(1.42, 98, .235) @ Tr(0, 0, .05), b=.01)] + conector(.024, M=mc(1.42, 98, .235) @ Tr(.05, 0, .11)) + conector(.024, "plastico_rojo", M=mc(1.42, 98, .235) @ Tr(-.05, 0, .11))
    O += [calc("placa_general", 1.4165, 152, .235, .08), calc("no_tocar", 1.4165, 215, .235, .06), calc("serie_7", 1.4165, 300, .235, .09), calc("polvo_gris", 1.417, 75, .235, .12), calc("quemadura_0", 1.417, 342, .235, .11), cinta_cil(1.417, 280, .235, .26, .06, "mli_ambar", 14, sem=2), cinta_cil(1.417, 125, .24, .20, .05, "cinta_plata", -20, sem=5)]
    return [armar("est_cupula", O, pila(L), f, L, kmin=.92, ao=.35)]

def tapado(j, z0, z1, mt, sem, f, V=HX, sal=.07, amp=.018, marg=.10):
    """Manta tensada con ojales sobre una cara de la viga entre dos cuadernas."""
    A, B_ = Vector(V[j]), Vector(V[(j + 1) % len(V)]); u = (B_ - A).normalized(); n = Vector((u.y, -u.x)); a, b = A + u * marg + n * sal, B_ - u * marg + n * sal; z = (z0 + z1) / 2
    return [lin(pano((*a, z0 + .08), (*b, z0 + .08), (*b, z1 - .08), (*a, z1 - .08), 12, 10, amp, mt, sem)), zc(pern([marco((*a.lerp(b, t), q), (n.x, n.y, 0)) @ Tr(0, 0, .002) for t in (.03, .27, .5, .73, .97) for q in (z0 + .12, z1 - .12)], .016, mt="aluminio"), f(z))]
def cajon(j, z, b, u, w, h, d, m, f, al=0, cn=3, V=HX, sem=0):
    """Caja recambiable montada en una cara de la viga sobre dos perfiles que van de cuaderna a cuaderna."""
    M = cara_hx(j, z, u, -.30, V); return [zc(q, f(z)) for q in orb(w, h, d, m, M, sem=sem, alet=al, con=cn) + [viga("s", tuple(M @ Vector((x * w * .36, -b * .5, -.02))), tuple(M @ Vector((x * w * .36, b * .5, -.02))), .07, .07, "aluminio", .006) for x in (-1, 1)]]
def cables_viga(L, f, zs, z0=.02, z1=None, sem=0, S=1.0):
    """Mazos largos junto a los largueros, con sus soportes."""
    z1 = z1 or L - .02; O = []
    for x, y, m in ((1.72, 1.36, "hollin"), (1.66, 1.40, "plastico_blanco"), (1.60, 1.43, "goma"), (-1.72, 1.36, "hollin"), (-1.66, 1.40, "plastico_naranja"), (1.72, -1.36, "plastico_blanco"), (1.66, -1.40, "hollin"), (-1.70, -1.37, "goma"), (-1.62, -1.42, "hollin")): O.append(lin(tubo("w", [(x, y, z0), (x, y, z1)], .024, m, 7)))
    for x, y in ((1.66, 1.40), (-1.68, 1.39), (1.68, -1.39), (-1.66, -1.40)): O += [zc(bl((.30, .10, .05), "aluminio", (x, y, z), .006), f(z)) for z in zs[1:-1]]
    return O
def largueras(js, f, V=HX, l=1.5):
    """Barandas sobre los largueros: js = [(larguero, z)]."""
    O = []
    for j, z in js: O += [zc(q, f(z)) for q in asa(l, .09, .018, "pintura_amarilla", marco((*V[j], z), (V[j][0], V[j][1], 0)) @ Tr(0, 0, .118 if len(V) == 6 else .12) @ Rot(90), n=2)]
    return O

@P.pieza("est_viga_centro")
def est_viga_centro():
    D, L = medidas("est_viga_centro"); zs = [.09] + [.09 + (L - .18) * i / 6 for i in range(1, 6)] + [L - .09]; b = zs[1] - zs[0]; c = L / 2
    f = lambda z: 0.0 if z < .3 else .5 * (z - .3) / (zs[2] - .5) if z < zs[2] - .2 else .5 if z < zs[4] + .2 else .5 + .5 * (z - zs[4] - .2) / (L - .5 - zs[4]) if z < L - .3 else 1.0
    Q = lambda q, z: zc(q, f(z)); O = hexviga(L, zs, f, sem=12, sin={(2, 4), (3, 3), (1, 0)}) + rieles(L, f, zs) + cables_viga(L, f, zs)
    # patas hacia el laboratorio (lado -Y): cuatro zapatas en cuna de radio 2.15 centrada en y = -5.2
    for sx in (-1, 1):
        for sz in (-1, 1):
            t = gr(44); y0, zf_ = -5.2 + 2.33 * math.cos(t), c + sz * 2.33 * math.sin(t); p = Vector((1.9 * sx, y0, zf_)); nn = Vector((0, -math.cos(t), -sz * math.sin(t))); M = marco(p, nn); zk = zs[4] if sz > 0 else zs[2]
            O += [Q(q, c) for q in [bl((.46, .40, .10), "aluminio", M=M @ Tr(0, 0, -.02), b=.012), bl((.16, .30, .22), "titanio", M=M @ Tr(0, 0, -.14), b=.012), pern_rect(.36, .30, 2, 2, .018, z=.03, M=M), esf(.10, "aluminio", tuple(p - nn * .24), 14)]]
            q0 = p - nn * .24
            for q1, r_ in (((0, -2.215, zs[3]), .062), ((2.215 * sx, -1.12, zk), .070), ((0, -2.215, zk), .055), ((2.215 * sx, -1.12, zs[3]), .055)): O.append(Q(barra("p", tuple(q0), q1, r_, "aluminio" if r_ != .055 else "titanio", 10), c))
            O += [Q(q, c) for q in asa(1.1, .09, .017, "pintura_amarilla", marco(tuple(q0.lerp(Vector((2.215 * sx, -1.12, zk)), .5) + Vector((sx * .068, 0, 0))), (sx, 0, 0), Vector((2.215 * sx, -1.12, zk)) - q0) @ Rot(90), n=1)]
    # adentro: centrales de energia y de termica
    for z, m, s in ((zs[1] + b * .52, "mli_plata", 3), (zs[4] + b * .52, "mli_oro", 6)): O += [Q(q, z) for q in [caja_mli((2.1, 1.8, 1.5), m, n=9, amp=.020, sem=s, M=Tr(-.2, 0, z))] + [bl((.10, 2.3, .12), "aluminio", (x, 0, z - .78), .01) for x in (-.9, .5)] + [bl((.10, .10, z - .78 - zs[1 if z < c else 4]), "aluminio", (x, y, (z - .78 + zs[1 if z < c else 4]) / 2), .008) for x in (-.9, .5) for y in (-1.12, 1.12)]]
    O += [Q(q, c) for q in tanque_viga((-.4, .2, c + .55), Y, .55, 2.0, "mli_plata", 7)] + [Q(viga("s", (x, -1.12, zs[3] + .03), (x, 1.12, zs[3] + .03), .10, .12, "aluminio", .01), c) for x in (-.75, -.05)]
    # mantas y cajas en las caras
    for j, i, m, s in ((0, 0, "mli_plata", 2), (0, 3, "librea_mate", 5), (2, 1, "mli_plata", 7), (3, 5, "librea_mate", 4), (1, 4, "mli_oro", 9), (2, 5, "mli_plata", 11)): O += tapado(j, zs[i], zs[i + 1], m, s, f)
    for j, i, w, h, d, m, al, cn in ((0, 1, 1.40, 1.0, .44, "librea", 12, 3), (0, 4, 1.35, .95, .42, "pintura_blanca", 0, 3), (1, 2, 1.45, 1.0, .45, "pintura_vieja", 12, 3), (3, 0, 1.30, .90, .40, "librea", 11, 3), (3, 2, 1.30, .95, .40, "pintura_blanca", 0, 3), (3, 4, 1.35, 1.0, .44, "librea", 11, 3), (1, 5, 1.10, .80, .36, "aluminio_negro", 9, 2), (2, 3, 1.30, .95, .42, "pintura_blanca", 0, 3), (4, 0, 1.2, .9, .40, "librea", 0, 2), (4, 5, 1.2, .9, .40, "pintura_vieja", 10, 2)): O += cajon(j, zs[i] + b * .5, b, .5, w, h, d, m, f, al, cn, sem=i * 3 + j)
    O += largueras([(0, zs[0] + b * .5), (0, zs[4] + b * .5), (2, zs[2] + b * .5), (3, zs[1] + b * .5), (3, zs[4] + b * .5), (5, zs[0] + b * .5), (5, zs[5] + b * .5), (1, zs[1] + b * .5), (1, zs[3] + b * .5)], f)
    # antenas de posicion sobre la arista de arriba y faros
    for z in (zs[1], zs[5]):
        for s in (-1, 1): p = Vector((s * .9, 2.215 - .9 * .494 + .07, z)); O += [Q(q, z) for q in [barra("m", tuple(p), tuple(p + Vector((s * .12, .42, 0))), .028, "aluminio", 8), disco(.15, .05, "pintura_blanca", 18, M=marco(p + Vector((s * .12, .42, 0)), Y)), disco(.06, .09, "plastico_blanco", 12, z=.01, M=marco(p + Vector((s * .12, .42, 0)), Y))]]
    O += [Q(q, zs[2]) for q in foco(marco((2.215, 1.12, zs[2]), (1, .6, 0)) @ Tr(0, 0, .12), 60)] + [Q(q, zs[4]) for q in foco(marco((2.215, -1.12, zs[4]), (1, -.6, 0)) @ Tr(0, 0, .12), -60)]
    O += [Q(calm("placa_general", cara_hx(3, zs[2] + b * .5, .5, .112) @ Tr(.38, -.30), .13), zs[2] + b * .5), Q(calm("serie_0", cara_hx(1, zs[2] + b * .5, .5, .165) @ Tr(-.4, .28), .16), zs[2] + b * .5), Q(calm("no_pisar", cara_hx(0, zs[3] + b * .5, .5, .10) @ Tr(.5, -.55), .16), zs[3] + b * .5), Q(calm("polvo_gris", cara_hx(3, zs[5] + b * .5, .5, .10) @ Tr(-.3, .3), .8), zs[5] + b * .5), Q(calm("alto_voltaje", cara_hx(2, zs[3] + b * .5, .5, .132) @ Tr(-.42, -.30), .11), zs[3] + b * .5)]
    return [armar("est_viga_centro", O, pila(L), f, L, kmin=.8, ao=.9)]

@P.pieza("est_junta_solar")
def est_junta_solar():
    D, L = medidas("est_junta_solar"); H = 1.70; V4 = [(H, -H), (H, H), (-H, H), (-H, -H)]; zh = [.09, 2.2, 4.38]; zq = [6.02, 7.90, 9.76, 12.44, L - .09]; zw = 11.1
    f = lambda z: 0.0 if z < .3 else .42 * (z - .3) / 3.9 if z < 4.2 else .42 if z < 6.1 else .42 + .40 * (z - 6.1) / 3.5 if z < 9.6 else .82 if z < 12.6 else 1.0 if z > L - .3 else .82 + .18 * (z - 12.6) / (L - 12.9)
    Q = lambda q, z: zc(q, f(z)); O = hexviga(zh[-1] + .09, zh, f, sem=22, sin={(1, 3), (0, 0)})
    # tramo hexagonal: vias, mantas y cajas
    O += [lin(bl((.045, .13, 4.2), "aluminio_cepillado", (2.278, y, 2.25), .010)) for y in (-.80, .80)] + [Q(bl((.10, .30, .12), "aluminio", (2.23, y, 2.2), .012), 2.2) for y in (-.80, .80)] + cables_viga(L, f, zh, .02, 4.40)
    for j, i, m, s in ((0, 1, "mli_plata", 2), (3, 0, "librea_mate", 5), (4, 1, "mli_plata", 7), (1, 0, "mli_oro", 4)): O += tapado(j, zh[i], zh[i + 1], m, s, f)
    for j, i, w, h, d, m, al, cn in ((3, 1, 1.35, 1.0, .42, "librea", 11, 3), (1, 1, 1.45, 1.0, .45, "pintura_blanca", 12, 3), (4, 0, 1.30, .95, .40, "pintura_vieja", 0, 3)): O += cajon(j, (zh[i] + zh[i + 1]) / 2, zh[i + 1] - zh[i], .5, w, h, d, m, f, al, cn, sem=i * 3 + j)
    O += largueras([(0, 1.15), (2, 3.3), (3, 3.3), (5, 3.3), (1, 1.15), (4, 1.15)], f)
    # junta giratoria: dos coronas, rodillos con sus cajas y dos motores
    zj = 5.25; O += [Q(q, zj) for q in [torno("j", [(1.10, 4.40), (1.86, 4.40), (1.90, 4.42), (1.90, 4.62), (1.86, 4.64), (1.62, 4.66), (1.60, 4.95), (1.88, 4.97), (1.92, 5.00), (1.92, 5.18), (1.88, 5.21), (1.66, 5.22), (1.66, 5.30), (1.88, 5.31), (1.92, 5.34), (1.92, 5.52), (1.88, 5.55), (1.60, 5.57), (1.62, 5.86), (1.86, 5.88), (1.90, 5.90), (1.90, 6.08), (1.86, 6.10), (1.10, 6.10)], ["aluminio"] * 4 + ["pintura_blanca", "pintura_blanca", "aluminio", "aluminio", "aluminio_cepillado", "aluminio", "aluminio_oro", "hollin", "aluminio_oro", "aluminio", "aluminio_cepillado", "aluminio", "aluminio", "pintura_blanca", "pintura_blanca", "aluminio", "aluminio", "aluminio", "aluminio"], 64, suave=30), torno("d", [(1.12, 4.42), (.55, 4.46), (0, 4.46)], "mli_plata", 32), torno("d", [(1.12, 6.08), (.55, 6.04), (0, 6.04)], "mli_plata", 32), pern_cil(1.899, 4.52, 24, .018), pern_cil(1.899, 6.0, 24, .018)]]; O[-3].data.flip_normals()
    for i in range(12):
        M = mc(1.86, 30 * i + 15, zj); O += [Q(q, zj) for q in [bl((.30, .52, .16), "pintura_blanca" if i % 3 else "aluminio_oro", M=M @ Tr(0, 0, .12), b=.015), bl((.12, .60, .10), "aluminio", M=M @ Tr(0, 0, .05), b=.008)]]
    for a in (80, 262): O += [Q(q, zj) for q in actuador(tuple(pol(2.02, a, zj)), Z, .17, .78) + caja_elec(.34, .30, .16, "aluminio_negro", 2, M=mc(1.90, a + 11, zj))]
    for j, (x, y) in enumerate(HX): O.append(Q(viga("s", (x * .98, y * .98, 4.30), tuple(pol(1.70, math.degrees(math.atan2(y, x)), 4.46)), .14, .10, "aluminio", .01), 4.4))
    # tramo cuadrado de baterias
    T = hexviga(L, zq, f, sem=23, V=V4, cruz=False, sin={(i, j) for i in range(4) for j in (0, 2)} | {(2, 1), (2, 3)}); O += T
    for x, y in V4: O.append(Q(viga("s", (x, y, 6.06), tuple(pol(1.72, math.degrees(math.atan2(y, x)), 5.98)), .16, .12, "aluminio", .012), 6))
    def bateria(M, m, i):
        B_ = [bl((1.28, .86, .42), m, (0, 0, .21), .022), bl((1.12, .70, .02), m, (0, 0, .424)), bl((1.36, .10, .06), "aluminio", (0, -.36, .02)), bl((1.36, .10, .06), "aluminio", (0, .36, .02))] + asa(.5, .06, .015, "pintura_amarilla", Tr(0, .24, .434)) + conector(.034, ("aluminio_oro", "plastico_rojo", "aluminio_negro")[i % 3], Tr((-.36, .36)[i % 2], -.428, .2) @ Rot(90, "X"))
        if i % 4 == 1: B_.append(aletas(1.0, .30, .05, 9, .012, "aluminio_negro", Tr(0, -.12, .432)))
        return poner(junto(B_), M)
    zb = [6.52, 7.44, 8.36, 9.28, 10.24, 11.16, 12.0]; n = 0
    for s in (1, -1):
        for k, z in enumerate(zb):
            for y in (-.76, .76):
                n += 1
                if s < 0 and k == 0: continue   # lugar del radiador de la cara trasera
                O += [Q(q, z) for q in bateria(marco((s * (H + .03), y, z), (s, 0, 0)), ("librea", "pintura_blanca", "librea", "pintura_vieja", "librea_mate")[n % 5], n)]
        O += [lin(bl((.10, .12, 6.4), "aluminio", (s * (H - .02), y, 9.22), .01)) for y in (-1.40, -.12, .12, 1.40)]
    O += [Q(q, 6.5) for q in [bl((.30, 1.5, .84), "aluminio", (-H - .20, 0, 6.52), .02), bl((.16, 1.3, .70), "pintura_blanca", (-H - .44, 0, 6.52), .02), bl((.05, 1.36, .76), "aluminio", (-H - .55, 0, 6.52), .008), pern_rect(1.24, .64, 3, 3, .018, z=.0, M=marco((-H - .575, 0, 6.52), (-1, 0, 0)))]]
    # torres de las dos alas (+Y y -Y)
    for s in (-1, 1):
        M = marco((0, s * 2.27, zw), (0, s, 0)); O += [Q(q, zw) for q in [bl((1.62, 1.62, .07), "aluminio", M=M @ Tr(0, 0, -.01), b=.012), torno_en([(.66, -.50), (.70, -.44), (.70, -.06), (.74, -.045)], ["pintura_blanca", "pintura_blanca", "aluminio"], M, 36), pern_rect(1.46, 1.46, 4, 4, .020, z=.025, M=M)] + [viga("s", tuple(M @ Vector((x * .70, y * .70, -.03))), (x * 1.02, s * H, zw + (1.34 if y > 0 else -1.34)), .11, .10, "aluminio", .010) for x in (-1, 1) for y in (-1, 1)]]
        O += [Q(viga("s", (-H, s * H, zw + z), (H, s * H, zw + z), .12, .12, "aluminio", .01), zw) for z in (-.62, .62)] + [Q(q, 8.8) for q in [bl((2.7, .05, 1.70), "librea" if s > 0 else "pintura_blanca", (0, s * (H + .06), 8.83), .012), pern_rect(2.55, 1.56, 5, 3, .018, z=.0, M=marco((0, s * (H + .085), 8.83), (0, s, 0)))]] + [Q(q, 6.95) for q in caja_elec(1.1, .8, .34, "pintura_vieja" if s > 0 else "librea", 3, M=marco((.5, s * (H + .02), 6.95), (0, s, 0)), alet=9 if s > 0 else 0) + caja_elec(.8, .7, .30, "aluminio_negro", 2, M=marco((-.75, s * (H + .02), 6.95), (0, s, 0)))] + [Q(viga("s", (-H, s * (H - .03), 6.95 + z), (H, s * (H - .03), 6.95 + z), .08, .08, "aluminio", .008), 6.95) for z in (-.25, .25)]
        O += [Q(q, zw) for q in mazo([(1.3, s * (H + .02), 9.9), (1.42, s * (H + .16), 10.3), (1.2, s * (H + .34), zw - .5), (.78, s * 2.2, zw - .2)], .024, "hollin", 4, curva=.10)]
    O += [Q(q, 9) for q in [caja_mli((2.6, 2.4, 2.4), "mli_plata", n=9, amp=.022, sem=5, M=Tr(0, 0, 8.55))] + [bl((.12, 3.3, .14), "aluminio", (x, 0, 7.90 + .06), .01) for x in (-.8, .8)]] + [Q(q, zw) for q in [caja_mli((2.4, 2.2, 1.9), "mli_oro", n=8, amp=.020, sem=8, M=Tr(0, 0, 10.85))] + [bl((.12, 3.3, .14), "aluminio", (x, 0, 9.76 + .06), .01) for x in (-.8, .8)]]
    O += largueras([(0, 7.0), (1, 7.0), (2, 7.0), (3, 7.0), (0, 10.9), (1, 10.9), (2, 10.9), (3, 10.9)], f, V4) + [Q(q, 12.44) for q in foco(marco((H, H, 12.44), (1, 1, 0)) @ Tr(0, 0, .12), 60) + foco(marco((-H, -H, 12.44), (-1, -1, 0)) @ Tr(0, 0, .12), -60, "espejo")]
    M5 = marco((0, H + .086, 8.83), Y); O += [Q(calm("serie_9", M5 @ Tr(-.8, .5), .30), 8.8), Q(calm("placa_general", M5 @ Tr(.9, .55), .16), 8.8), Q(calm("polvo_gris", M5 @ Tr(.5, -.3), .9), 8.8), Q(calm("alto_voltaje", M5 @ Tr(-1.0, -.55), .16), 8.8), Q(calm("oxido_chorreado_0", marco((0, -H - .086, 8.83), (0, -1, 0)) @ Tr(.6, .2), .7), 8.8), Q(calm("no_tocar", marco((0, -H - .086, 8.83), (0, -1, 0)) @ Tr(-.7, .5), .12), 8.8), Q(cinta(.6, .14, "mli_ambar", marco((0, -H - .0862, 8.83), (0, -1, 0)) @ Tr(.2, -.45) @ Rot(24), sem=5), 8.8)]
    return [armar("est_junta_solar", O, pila(L), f, L, kmin=.85, ao=.9)]

# =========================================================== brazo, deposito, remolcador y plataforma ===========================================================
@P.pieza("est_brazo")
def est_brazo():
    D, L = medidas("est_brazo"); yh = -3.42; xh = 1.02; lb = 7.02; dy = -.46; O = []
    # cuna: riel a lo largo de Y con cuatro patas, apoyos del brazo plegado y el hombro en una punta
    O += [bl((.16, 7.3, .34), "aluminio", (.30, 0, 0), .012), bl((.02, 7.1, .24), "pintura_blanca", (.385, 0, 0), .004)] + [bl((.10, .12, .42), "aluminio", (.29, y, 0), .008) for y in (-3.55, -1.8, 0, 1.8, 3.55)]
    for y in (-3.1, -1.05, 1.05, 3.1): O += [bl((.05, .44, .70), "aluminio", (.025, y, 0), .008), pern_rect(.36, .60, 2, 2, .018, z=.05, M=cara(0, y, 0))] + [viga("p", (.05, y, z), (.26, y, z * .38), .10, .08, "aluminio", .008) for z in (-.26, .26)]
    for y in (-1.6, 2.2):   # horquillas donde descansan los tramos plegados
        O += [bl((.10, .16, .46), "aluminio", (.43, y, 0), .01)] + [bl((.86, .10, .06), "aluminio", (.84, y, s * .27), .008) for s in (-1, 1)] + [bl((.10, .12, .10), "goma", (.60 + .46 * k, y, s * .21), .01) for s in (-1, 1) for k in (0, 1)] + actuador((1.24, y, .27), Z, .06, .16)
    O += [torno_en([(.40, -.02), (.42, .0), (.42, .10), (.34, .12), (.34, .30), (.38, .31), (.38, .40), (.30, .41), (0, .41)], ["aluminio", "aluminio", "aluminio", "mli_plata", "aluminio", "aluminio", "aluminio", "aluminio"], cara(.38, yh, 0), 32), pern([cara(.48, yh, 0) @ Rot(30 * i) @ Tr(.385, 0, 0) for i in range(12)], .016)] + actuador((xh - .14, yh, 0), X, .23, .30, "pintura_blanca") + [bl((.20, .50, .16), "pintura_blanca", (xh - .06, yh, s * .30), .02) for s in (-1, 1)] + actuador((xh, yh, 0), Z, .20, .46)
    O += caja_elec(.62, .30, .22, "pintura_blanca", 3, M=cara(.395, -2.45, 0), alet=8) + caja_elec(.46, .28, .18, "aluminio_negro", 2, M=cara(.395, .55, 0)) + mazo([(.42, yh + .5, .10), (.50, yh + .62, .12), (.44, yh + .85, .08), (.40, -2.80, .05)], .022, "hollin", 4, curva=.08) + asa(1.2, .08, .016, "pintura_amarilla", cara(.30, 0, .171) @ Rot(90, "X")) + [calm("placa_general", cara(.396, 1.25, 0), .11), calm("rayas", cara(.396, 3.0, .0), .10), calm("polvo_gris", cara(.396, 1.6, .0), .2), cinta(.4, .09, "mli_ambar", cara(.396, -.35, .02) @ Rot(8), sem=3)]
    fija = armar("est_brazo", O, [("panel", (xh, yh, 0))], ao=.4, extra=dict(tramos=2))
    # tramo: codo, tubo blanco con manta, camara y articulacion de la punta (el siguiente va corrido a un costado)
    A = [bl((.46, .30, .50), "pintura_blanca", (.10, 0, 0), .04), bl((.10, .34, .54), "aluminio", (.30, 0, 0), .01), torno_en([(.12, .32), (.21, .34), (.21, .42), (.17, .44), (.17, lb - .62), (.21, lb - .60), (.21, lb - .50), (.12, lb - .48)], ["aluminio", "aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio", "aluminio"], cara(), 24)]
    A += [torno_en([(.168, x - .05), (.196, x - .045), (.196, x + .045), (.168, x + .05)], "aluminio", cara(), 24) for x in (1.3, 2.6, 4.4, 5.6)] + [poner(arrugar(torno("m", rec(.176, 2.72, .176, 4.28, 8), "tela_traje", 24, suave=70), .010, .12, 4), cara()), poner(arrugar(torno("m", rec(.176, .62, .176, 1.22, 5), "mli_plata", 24, suave=70), .008, .12, 9), cara())]
    A += [bl((.34, .30, .46), "pintura_blanca", (lb - .34, 0, 0), .03)] + actuador((lb, 0, 0), Z, .20, .50, "pintura_blanca") + [bl((.44, .46, .20), "pintura_blanca", (lb - .02, dy * .5, 0), .03)] + actuador((lb, dy, 0), Z, .17, .40)
    A += [torno_en([(.13, .12), (.17, .14), (.17, .44), (.20, .46), (.20, .62), (.17, .66), (.14, .66), (.12, .52), (0, .50)], ["aluminio", "pintura_blanca", "aluminio", "aluminio", "aluminio", "titanio", "hollin", "hollin"], cara(lb, 0, 0), 24), repetir(bl((.05, .07, .16), "aluminio_negro", (.19, 0, .52), .006), [cara(lb, 0, 0) @ Rot(120 * i + 30) for i in range(3)])]   # garra
    for x, s in ((lb - .95, 1), (.95, -1)): M = marco((x, .17, .08 * s), (0, 1, .4 * s)); A += [bl((.10, .10, .16), "aluminio", M=M @ Tr(0, 0, .07), b=.01), bl((.13, .24, .13), "pintura_blanca", M=M @ Tr(0, 0, .19), b=.012)] + lente(M @ Tr(0, .11, .19) @ Rot(-90, "X"), .048, .08) + foco(M @ Tr(0, -.02, .23), 35)
    A += [tubo("w", [(.34, .10, .18), (.5, .06, .20), (1.3, .04, .215), (3.4, .02, .205), (5.6, .04, .215), (lb - .60, .06, .20), (lb - .40, .10, .22)], .018, "hollin", 7), tubo("w", [(.34, .14, .16), (.5, .11, .18), (1.3, .10, .190), (3.4, .08, .185), (5.6, .10, .190), (lb - .60, .11, .18), (lb - .40, .14, .20)], .014, "plastico_blanco", 6)] + [torno_en([(.176, x - .02), (.226, x - .018), (.226, x + .018), (.176, x + .02)], "aluminio", cara(), 24) for x in (2.0, 3.5, 5.0)]
    A += [q for x in (1.95, 5.05) for q in asa(.7, .07, .014, "pintura_amarilla", marco((x, .172, -.02), Y), n=0)] + [calc_x("serie_2", .1715, 5.02, 270, .16), calc_x("no_tocar", .1715, 1.95, 270, .07), calc_x("quemadura_0", .1715, 5.3, 300, .2), calm("precaucion", marco((lb - .34, .1505, .10), Y), .09)]
    return [fija, armar("est_brazo__panel", A, [("sig", (lb, dy, 0))], ao=.35)]
def calc_x(nombre, r, x, a, alto):
    """Calcomania sobre un tubo de eje X (a = grados alrededor, 270 = cara -Y... del tubo)."""
    return poner(calc(nombre, r, 0, 0, alto, 90), Tr(x) @ Rot(a, "X") @ Rot(90, "Y"))

@P.pieza("est_deposito")
def est_deposito():
    D, L = medidas("est_deposito"); R = D / 2; Rt = 1.84; hd = 1.18; z0, z1 = .62, L - .62; za, zb = z0 + hd, z1 - hd; f = rampa(za + .15, zb - .15); Q = lambda q, z: zc(q, f(z)); O = []
    dom = lambda s: [(max(.02, Rt * math.cos(math.pi / 2 * i / 10)), hd * math.sin(math.pi / 2 * i / 10)) for i in range(11)]
    # tanque aislado: mantas plateadas y paneles de espuma blanca
    O += [zc(arrugar(torno("t", [(r, za - z) for r, z in dom(0)][::-1], "mli_plata", 56, suave=70), .012, .15, 3), 0), zc(arrugar(torno("t", [(r, zb + z) for r, z in dom(1)], "mli_oro", 56, suave=70), .012, .15, 5), 1), lin(manta_cil(rec(Rt, za - .02, Rt, zb + .02, 18), 0, 360, 72, .016, "manta", 4, qa=30, qz_=3, borde=0, prof=.020))]
    for k in range(5): z = za + (zb - za) * k / 4; O.append(Q(torno("a", [(Rt - .03, z - .06), (Rt + .035, z - .05), (Rt + .035, z + .05), (Rt - .03, z + .06)], "aluminio", 60, suave=30), z))
    # faldones abiertos: aro de union, montantes en V y anillo chico en cada punta
    for s, z in ((-1, 0), (1, L)):
        v = 0 if s < 0 else 1; W = lambda q: zc(q, v); zz = lambda h: h if s < 0 else L - h; a = torno("a", [(R - .12, 0), (R - .004, 0), (R, .004), (R, .15), (R - .02, .16), (R - .12, .16), (R - .12, 0)] if s < 0 else [(R - .12, L - .16), (R - .02, L - .16), (R, L - .15), (R, L - .004), (R - .004, L), (R - .12, L), (R - .12, L - .16)], "aluminio", 60, suave=30); O += [W(a), W(pern_cil(R - .002, zz(.08), 36, .013))]
        O += [W(barra("m", tuple(pol(R - .07, 22.5 * i + 11.25 * (1 if i % 2 else -1) * .2, zz(.10))), tuple(pol(Rt - .02, 22.5 * i + (11.25 if i % 2 else -11.25), zz(za - .05))), .038, "aluminio", 8)) for i in range(16)]
        O += [W(q) for q in puerto_cono(marco((0, 0, z), (0, 0, s)), .70, .30, sem=s + 2)]
        O += [W(viga("e", tuple(pol(.74, a, zz(.10))), tuple(pol(R - .11, a, zz(.10))), .10, .10, "aluminio", .010)) for a in range(0, 360, 60)] + [W(torno("c", [(.74, zz(.20)), (.80, zz(.36)), (.70, zz(.66))] if s > 0 else [(.70, zz(.66)), (.80, zz(.36)), (.74, zz(.20))], "mli_plata", 32, suave=60))]
    # parasol: media cascara blanca separada del tanque, dorada por dentro
    ps = [(R - .022, za - .75), (R - .022, zb + .75)]; n = 5
    for i in range(n):
        a = -100 + 40 * i; O += [lin(losa([(R - .020, za - .72), (R - .020, zb + .72)], a + .5, a + 39.5, .014, "librea" if i != 3 else "librea_mate", 7, .005)), lin(losa([(R - .036, za - .70), (R - .036, zb + .70)], a + .8, a + 39.2, .004, "mli_oro", 7))]
        for z in (za - .55, za + .8, (za + zb) / 2, zb - .8, zb + .55): O.append(Q(pern([mc(R - .006, a + d, z) for d in (3, 20, 37)], .014, mt="aluminio_cepillado"), z))
    for a in range(-100, 101, 40):
        O += [lin(bl((.072, .05, zb - za + 1.36), "aluminio", M=Rot(a) @ Tr(R - .054, 0, (za + zb) / 2), b=.006))] + [Q(barra("s", tuple(pol(Rt + .02, a, z)), tuple(pol(R - .05, a, z)), .022, "titanio", 8), z) for z in (za + .02, za + (zb - za) * .25, (za + zb) / 2, za + (zb - za) * .75, zb - .02)]
    O += [lin(losa([(R - .040, za - .74), (R - .040, zb + .74)], a, a + 1.2, .040, "aluminio", 1)) for a in (-101, 99.8)]
    # lado de servicio: tuberias, valvulas, enfriadores y tomas
    lado = [("inox_usado", 172, .060), ("mli_plata", 180, .085), ("inox_usado", 188, .045)]
    for m, a, r_ in lado: O += [lin(tubo("c", [(*pol(Rt + r_ + .03, a).xy, za - .5), (*pol(Rt + r_ + .03, a).xy, zb + .5)], r_, m, 12))] + [zc(tubo("c", [tuple(pol(Rt + r_ + .03, a, z)), tuple(pol(Rt + r_ + .03, a, z + s * .30)), tuple(pol(1.1, a, z + s * .52))], r_, m, 12, curva=.14), 0 if s < 0 else 1) for s, z in ((-1, za - .5), (1, zb + .5))]
    for k in range(5): z = za + (zb - za) * (k + .5) / 5; O.append(Q(bl((.05, .86, .07), "aluminio", (-(Rt + .235), 0, z), .008), z)); O.append(Q(repetir(bl((.27, .05, .05), "aluminio"), [Tr(-(Rt + .11), y, z) for y in (-.40, .40)]), z))
    for z, a in ((za + .55, 172), (zb - .55, 188), (za + 2.0, 188)): O += [Q(q, z) for q in valvula(.075, "inox_usado", mc(Rt + .10, a, z) @ Tr(0, 0, .02))]
    for a, z, w, h, d, m, al, cn in ((150, za + .8, .84, .74, .20, "pintura_blanca", 9, 3), (150, za + 1.9, .84, .74, .20, "librea", 9, 3), (212, zb - .8, .80, .90, .20, "pintura_vieja", 10, 3), (212, zb - 2.1, .70, .60, .20, "aluminio_negro", 0, 3), (134, zb - .9, .60, .70, .18, "pintura_gris", 0, 2), (228, za + .7, .60, .60, .18, "librea", 0, 2)): O += [Q(q, z) for q in orb(w, h, d, m, mc(Rt + .01, a, z), sem=int(a + z), alet=al, con=cn)]
    for a, z in ((162, (za + zb) / 2), (198, (za + zb) / 2 - 1.2), (198, zb - .7), (124, za + 1.0), (236, zb - 1.0), (162, zb - .6)): O += baranda(Rt + .012, a, z, 1.2, n=1)
    for a in (140, 220): O += [Q(q, z) for z in (za, zb) for q in munon(Rt + .03, a, z, .07, .20)]
    O += [Q(q, (za + zb) / 2) for q in grampon(mc(Rt + .01, 140, (za + zb) / 2), .20)] + [zc(q, 1) for q in foco(mc(Rt, 170, zb + .35, 15), -40)] + [zc(q, 0) for q in foco(mc(Rt, 192, za - .35, -15), 40, "espejo")]
    O += [calc("placa_general", R - .0045, 40, za + .4, .16), calc("serie_1", R - .0045, -40, zb - .3, .45), calc("alta_presion", R - .0045, 60, za + 1.6, .16), calc("no_pisar", R - .0045, 0, (za + zb) / 2, .18), calc("polvo_gris", R - .0045, -60, za + 1.3, 1.1), calc("quemadura_1", R - .0045, 20, zb - .4, .6), calc("oxido_chorreado_0", R - .0045, -20, za + .1, .6), cinta_cil(R - .005, 10, zb + .3, .8, .14, "cinta_plata", 12, sem=2), cinta_cil(R - .005, -75, zb - 1.2, .5, .12, "mli_ambar", 60, sem=5)]
    return [armar("est_deposito", O, pila(L), f, L, kmin=.85, ao=.6)]

@P.pieza("est_remolcador")
def est_remolcador():
    D, L = medidas("est_remolcador"); R = D / 2; c = L / 2; f = rampa(.75, L - .75); Q = lambda q, z: zc(q, f(z)); O = []; eng = []
    # nucleo octogonal, tapas y puertos
    for s, z in ((-1, 0), (1, L)):
        v = 0 if s < 0 else 1; zz = lambda h: h if s < 0 else L - h; W = lambda q: zc(q, v); O += [W(q) for q in puerto_cono(marco((0, 0, z), (0, 0, s)), .70, .26, sem=s + 3)]
        O += [W(poner(torno("t", [(.66, -.34), (R - .10, -.34), (R - .06, -.32), (R - .06, -.27), (R - .10, -.25), (.86, -.24), (.76, -.10), (.70, -.09)], ["aluminio", "aluminio", "aluminio", "aluminio", "mli_plata", "mli_plata", "aluminio"], 48, suave=30), marco((0, 0, z), (0, 0, s)))), W(pern_cil(R - .062, zz(.295), 24, .012))]
        O += [W(viga("r", tuple(pol(.80, a, zz(.20))), tuple(pol(R - .14, a, zz(.245))), .05, .05, "aluminio", .006)) for a in range(22, 360, 45)]
    O += [lin(torno("n", [(.60, .33), (.60, L - .33)], "mli_negro", 8, suave=10))] + [lin(barra("m", tuple(pol(R - .13, a, .33)), tuple(pol(R - .13, a, L - .33)), .032, "aluminio", 8)) for a in (22, 68, 112, 158, 202, 248, 292, 338)]
    # cuatro tanques envueltos en manta y dos botellas de presion por lado
    for i, a in enumerate((45, 135, 225, 315)):
        x, y = pol(.86, a).xy; r_, h = .355, .30; p = [(max(.01, r_ * math.sin(math.pi / 12 * j)), .42 + h - h * math.cos(math.pi / 12 * j)) for j in range(7)]; z1 = L - .42; p = p + rec(r_, .42 + h, r_, z1 - h, 7)[1:-1] + [(q, L - zq) for q, zq in p[::-1]]
        T = arrugar(torno("t", p, ("mli_oro", "mli_plata")[i % 2], 32, suave=60), .010, .12, i + 2); O.append(lin(poner(T, Tr(x, y)))); O += [Q(poner(torno("z", [(r_ - .004, z - .03), (r_ + .016, z - .025), (r_ + .016, z + .025), (r_ - .004, z + .03)], "aluminio", 32, suave=30), Tr(x, y)), z) for z in (.95, c, L - .95)] + [zc(barra("n", (x, y, .33), (x, y, .46), .06, "titanio", 10), 0), zc(barra("n", (x, y, L - .46), (x, y, L - .33), .06, "titanio", 10), 1)]
        O += [Q(viga("s", tuple(pol(.58, a, z)), tuple(pol(.62, a, z)), .30, .06, "aluminio", .006), z) for z in (.95, L - .95)]
    # cuatro costados: panel de equipos y grupo de motores
    for i, a in enumerate((0, 90, 180, 270)):
        M = mc(R - .22, a, c); m = ("librea", "pintura_blanca", "librea", "pintura_vieja")[i]; O += [lin(losa([(R - .195, .40), (R - .195, L - .40)], a - 17.5, a + 17.5, .035, m, 5, .008))]; O += [Q(q, z) for z in (.55, L - .55) for q in [pern([mc(R - .158, a + d, z) for d in (-15, -5, 5, 15)], .012, mt="aluminio_cepillado")]] + [Q(viga("s", tuple(pol(.545, a + d, z)), tuple(pol(R - .18, a + d * .8, z)), .05, .05, "aluminio", .006), z) for d in (-15, 15) for z in (.75, L - .75)]
        P_ = mc(R - .15, a, c); O += [Q(q, c) for q in [bl((.40, .44, .16), "pintura_blanca", M=P_ @ Tr(0, 0, .055), b=.02), bl((.46, .50, .03), "aluminio", M=P_ @ Tr(0, 0, .0), b=.006), pern_rect(.42, .46, 2, 2, .012, z=.016, M=P_)]]
        for d, p in (((0, 1), (0, .20)), ((0, -1), (0, -.20)), ((1, 0), (.18, 0)), ((-1, 0), (-.18, 0))):
            dd = Vector((d[0], d[1], .16)).normalized(); N = P_ @ Tr(p[0], p[1], .065) @ Vector(dd).to_track_quat("Z", "Y").to_matrix().to_4x4(); O += [Q(q, c) for q in _tobera(.014, .050, .125, "niobio", 14, 4, N)]; e = N @ Vector((0, 0, .125)); eng.append((f"tob{len(eng)}", tuple(e), qm(N), .10))
        s = 1 if i % 2 else -1; O += [Q(q, c + s * .82) for q in caja_elec(.44, .34, .13, ("aluminio_negro", "pintura_gris")[i % 2], 2, M=mc(R - .163, a, c + s * .82), raro=0, alet=7 if i % 2 else 0)] + baranda(R - .160, a + 9, c - s * .82, .55, n=0) + baranda(R - .160, a - 9, c - s * .82, .55, n=0)
        O += [Q(q, c) for q in cano([tuple(pol(R - .13, a + 24, c - .10)), tuple(pol(R - .13, a + 14, c - .10)), tuple(P_ @ Vector((.18, -.10, .02)))], .012, "inox_usado")]
    O += [Q(q, z) for a, z in ((45, c + .45), (225, c - .45)) for q in valvula(.03, "inox_usado", mc(1.215, a, z) @ Tr(0, 0, .01))] + haz(.605, 12, .36, L - .36, f, nc=3) + haz(.605, 192, .36, L - .36, f, ("hollin", "goma"), nc=3)
    O += [zc(q, 1) for q in rastreador(mc(R - .12, 45, L - .30), .055, .18) + rastreador(mc(R - .12, 225, L - .30), .055, .18) + [disco(.09, .03, "pintura_blanca", 16, M=mc(R - .07, 135, L - .295)), barra("v", tuple(pol(R - .07, 315, L - .295)), tuple(pol(R - .01, 315, L - .295)), .02, "aluminio", 8)]]
    for i, z, a in ((0, .9, 45), (1, L - .9, 135), (2, .9, 225), (3, L - .9, 315)): O += [Q(q, z) for q in asa(.5, .07, .015, "pintura_amarilla", mc(1.225, a, z + .12) @ Rot(90), n=0)]
    O += [calc("placa_general", R - .1595, 0, 1.12, .10), calc("serie_5", R - .1595, 90, .72, .15), calc("hipergolico", R - .1595, 180, 1.11, .13), calc("no_pisar", R - .1595, 270, .70, .10), calc("negro_chorreado_0", R - .1595, 0, c + .45, .30), calc("negro_chorreado_1", R - .1595, 180, c - .42, .30), calc("polvo_gris", R - .1595, 90, L - .62, .3), cinta_cil(R - .159, 352, L - .75, .3, .08, "mli_ambar", 30, sem=3), cinta_cil(R - .159, 262, .95, .3, .08, "cinta_plata", -20, sem=5)]
    return [armar("est_remolcador", O, pila(L, *eng), f, L, kmin=.9, ao=.35)]

@P.pieza("est_plataforma")
def est_plataforma():
    D, L = medidas("est_plataforma"); w = D - .10; h = L - .10; f = rampa(-L / 2 + .3, L / 2 - .3); xd = .70; Q = lambda q, z: zc(q, f(z)); O = []
    # toma central contra la viga: marco, dos pernos guia y quilla
    O += [Q(q, 0) for q in [bl((.09, 1.30, 1.50), "aluminio", (.045, 0, 0), .012), pern_rect(1.12, 1.32, 3, 3, .020, z=.09, M=cara()), bl((.16, .80, .90), "pintura_blanca", (.16, 0, 0), .02)] + [torno_en([(0, .0), (.075, .0), (.075, .22), (.05, .26), (0, .27)], "titanio", cara(.09, y, z), 14) for y, z in ((-.55, .55), (.55, .55))] + [viga("s", (.10, y, z), (xd - .06, y * 1.9, z * 1.75), .11, .10, "aluminio", .010) for y in (-.55, .55) for z in (-.62, .62)] + [viga("s", (.20, y, 0), (xd - .06, y * 1.7, 0), .10, .10, "aluminio", .010) for y in (-.38, .38)]]
    # bandeja: marco perimetral, costillas y piso de chapa
    ys = [-w / 2 + .06, -w / 6, w / 6, w / 2 - .06]; zs = [-h / 2 + .06 + (h - .12) * i / 4 for i in range(5)]
    O += [lin(bl((.16, .12, h), "aluminio", (xd, y, 0), .012)) for y in (ys[0], ys[-1])] + [lin(bl((.12, .08, h - .1), "aluminio", (xd, y, 0), .008)) for y in ys[1:-1]] + [Q(bl((.14, w, .11), "aluminio", (xd - .002, 0, z), .010), z) for z in zs] + [lin(bl((.022, w - .16, h - .16), "pintura_blanca", (xd + .055, 0, 0), .004)), lin(bl((.012, w - .16, h - .16), "mli_plata", (xd - .045, 0, 0)))]
    O += [Q(pern([cara(xd + .080, y, z) for y in ys], .018), z) for z in (zs[0], zs[-1])]
    Fo = lambda y, z, e=0.0: cara(xd + .066 + e, y, z); Fa = lambda y, z, e=0.0: marco((xd - .052 - e, y, z), (-1, 0, 0))
    # repuestos del lado de afuera
    O += [Q(q, 1.18) for q in orb(1.10, 1.30, .62, "librea", Fo(-.98, 1.24), sem=2, alet=11, con=3)] + [Q(q, 1.2) for q in [caja_mli((.72, 1.02, 1.36), "mli_plata", n=8, amp=.014, sem=4, M=Tr(xd + .066 + .36, .16, 1.20))]] + [Q(q, 1.2) for q in orb(.82, .62, .40, "pintura_vieja", Fo(1.18, 1.62), sem=5, con=2) + orb(.82, .60, .46, "pintura_blanca", Fo(1.18, .92), sem=6, con=2, alet=8)]
    M = Fo(-1.02, -.02); O += [Q(q, 0) for q in [viga("s", (xd + .06, -1.02 + s * .30, -.02 + t * .30), (xd + .30, -1.02 + s * .22, -.02 + t * .22), .06, .06, "aluminio", .006) for s in (-1, 1) for t in (-1, 1)] + [arrugar(esf(.40, "mli_oro", (xd + .48, -1.02, -.02), 26), .012, .13, 6), poner(torno("z", [(.398, -.03), (.42, -.025), (.42, .025), (.398, .03)], "aluminio", 28, suave=30), Tr(xd + .48, -1.02, -.02) @ Rot(90, "Y")), poner(torno("n", [(.08, .36), (.08, .43), (.04, .44), (.04, .50), (0, .50)], "titanio", 12, suave=30), Tr(xd + .48, -1.02, -.02) @ Rot(90, "Y"))]]   # tanque de gas
    O += [Q(q, -.1) for q in tanque_viga((xd + .46, .30, -.06), Y, .34, 1.30, "mli_plata", 9)] + [Q(bl((.14, .10, .56), "aluminio", (xd + .12, .30 + y, -.06), .01), -.1) for y in (-.36, .36)] + [Q(q, 0) for q in orb(.62, .72, .52, "aluminio_negro", Fo(1.26, -.02), sem=7, con=2)]
    O += [Q(q, -1.3) for q in orb(1.36, 1.22, .70, "pintura_blanca", Fo(-.84, -1.30), sem=8, con=3)] + [Q(caja_mli((.60, 1.0, 1.16), "mli_oro", n=8, amp=.014, sem=11, M=Tr(xd + .066 + .30, .46, -1.32)), -1.3)] + [Q(q, -1.3) for q in orb(.60, 1.24, .56, "librea", Fo(1.32, -1.28), sem=9, con=2, alet=6)]
    # repuestos chicos del lado de adentro, cables, barandas, agarre
    for y, z, a, b, d, m in ((-1.15, 1.25, .80, .90, .34, "librea"), (1.15, 1.25, .84, .80, .30, "pintura_vieja"), (-1.15, -1.25, .80, .84, .32, "pintura_blanca"), (1.15, -1.25, .80, .90, .36, "librea_mate")): O += [Q(q, z) for q in orb(a, b, d, m, Fa(y, z), sem=int(9 + y * 2 + z), con=2)]
    for s in (-1, 1): O += [lin(bl((.10, .012, h * .92), "pintura_blanca", (xd, s * (w / 2 + .002), 0), .003))] + [Q(q, z) for z in (-1.1, 1.1) for q in asa(1.2, .08, .016, "pintura_amarilla", marco((xd, s * (w / 2 + .006), z), (0, s, 0)) @ Rot(90), n=1)]
    O += [Q(q, s * h / 2) for s in (-1, 1) for y in (-.8, .8) for q in asa(1.0, .08, .016, "pintura_amarilla", marco((xd, y, s * (h / 2 + .002)), (0, 0, s)) @ Rot(90), n=1)]
    O += [Q(q, .55) for q in [bl((.40, .26, .26), "aluminio", M=Tr(xd + .24, -.22, .47), b=.012)] + grampon(Fo(-.22, .47, .36), .17)] + [Q(q, 0) for q in mazo([(xd + .07, -.40, .36), (xd + .12, -.42, .20), (xd + .10, -.46, -.30), (xd + .07, -.44, -.62)], .020, "hollin", 4, curva=.06) + mazo([(xd + .07, .92, .52), (xd + .13, .90, .40), (xd + .10, .86, -.40), (xd + .07, .90, -.66)], .018, "plastico_blanco", 4, curva=.06)]
    O += [Q(calm("placa_general", Fo(-.98, .86, .635), .12), 1.18), Q(calm("max_carga", Fo(-.84, -1.68, .715), .14), -1.3), Q(calm("serie_3", Fo(-.84, -1.30, .715), .22), -1.3), Q(calm("no_pisar", Fo(.72, .50, .001), .13), .5), Q(calm("polvo_gris", Fo(.70, -.60, .001), .5), -.5), Q(calm("oxido_chorreado_1", Fo(-.60, -1.05, .715), .4), -1.3), Q(cinta(.4, .10, "cinta_plata", Fo(-.40, -1.70, .7142) @ Rot(18), sem=3), -1.3), Q(cinta(.34, .09, "mli_ambar", Fo(-1.2, 1.70, .6345) @ Rot(-25), sem=6), 1.18)]
    return [armar("est_plataforma", O, [("cara", (xd + .066, 0, 0), qz(X))], f, L, .5, kmin=.9, ao=.5)]

if __name__ == "__main__": P.main()

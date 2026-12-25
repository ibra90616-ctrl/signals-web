#!/usr/bin/env python3
"""Paquete "estacion": modulos, vigas, alas solares, radiadores y accesorios de una estacion espacial grande, a escala real.
Usa el KIT de piezas_avionica.py y las piezas comunes de piezas_tripulacion.py, piezas_aterrizaje.py y piezas_cargas.py.
Uso: python3 piezas_estacion.py  |  python3 piezas_estacion.py ver id... [az=35 el=16 cols=4 celda=300 sal=nombre]"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_cargas import *   # trae piezas_avionica (KIT), piezas_tripulacion y piezas_aterrizaje
import piezas_avionica as KIT, piezas_tripulacion as KT, piezas_aterrizaje as KA, piezas_cargas as KC
# ---- version economica de lo que mas se repite (cada modulo lleva cientos): mismos nombres y medidas que el KIT, menos triangulos
_disco, _tobera = KIT.disco, KIT.tobera
def hexa(r, h, mt): return torno("h", [(r, 0), (r * .86, h), (0, h)], mt, 6, suave=20)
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
    O += [cinta(.34, .10, "mli_ambar", pc(q.uniform(85, 100), .6, .020) @ Rot(q.uniform(-40, 40)), sem=sem + 1), cinta(.26, .10, "cinta_plata", pc(q.uniform(270, 282), .35, .020) @ Rot(q.uniform(-40, 40)), sem=sem + 2)]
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
    for a in (90, 270): M = mc(rs - .02, a, zs_ + .02); O += [Q(q_, zs_) for q_ in [disco(.44, .06, "aluminio", 36, M=M), disco(.37, .10, "pintura_blanca", 32, M=M), pern([M @ Rot(30 * i) @ Tr(.405, 0, .06) for i in range(8)], .013), poner(tubo("m", [(-.14, 0, .10), (-.14, 0, .16), (.14, 0, .16), (.14, 0, .10)], .013, "pintura_amarilla", 8, curva=.03), M)]]   # escotillas laterales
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
    g = [mc(R + .17, 166, z).to_translation() for z in (2.9, 4.2, 5.5)]; O += [zfun(tubo("g", [g[0], g[2]], .085, "pintura_vieja", 16), lambda x, y, z: f(z)), zfun(tubo("g", [g[1], g[2] + Vector((0, 0, .20))], .062, "aluminio_cepillado", 14), lambda x, y, z: f(z))] + [Q(q_, z) for z in (2.95, 4.2, 5.45) for q_ in junto([torno_en([(.086, -.05), (.115, -.045), (.115, .045), (.086, .05)], "pintura_gris", marco(mc(R + .17, 166, z).to_translation(), Z), 18), bl((.14, .10, .14), "aluminio", M=mc(R, 166, z) @ Tr(0, 0, .05), b=.01)])]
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
def hexviga(L, zs, f, mt="aluminio", faces=(0, 1, 2, 3, 4, 5), sem=0, sin=(), cruz=True, V=HX):
    """Celosia hexagonal: largueros, cuadernas en zs, cartelas y diagonales alternadas. sin = {(tramo, cara)} sin diagonal."""
    n = len(V); O = [lin(bl((.17, .17, zs[-1] - zs[0]), mt, (x, y, (zs[0] + zs[-1]) / 2), .014)) for x, y in V]; r = random.Random(sem)
    for i, z in enumerate(zs):
        ex = i in (0, len(zs) - 1); T = [viga("t", (*V[j], z), (*V[(j + 1) % n], z), .20 if ex else .13, .16 if ex else .12, mt, .010) for j in range(n)]
        if cruz: T += [viga("t", (*V[a], z), (*V[b], z), .09, .10, mt, .008) for a, b in ((0, 2), (5, 3))]
        T += [bl((.27, .27, .20 if ex else .17), mt if r.random() > .2 else "pintura_vieja", (x, y, z), .02) for x, y in V]; O += [zc(q, f(z)) for q in T]
        O.append(zc(pern([marco((*V[j], z), (V[j][0], V[j][1], 0)) @ Tr(a, b, .135) for j in range(n) for a in (-.09, .09) for b in (-.055, .055)], .015), f(z)))
    for i in range(len(zs) - 1):
        for j in faces:
            if (i, j) in sin: continue
            a, b = V[j], V[(j + 1) % n]; a, b = (b, a) if (i + j) % 2 else (a, b); O.append(lin(barra("d", (*a, zs[i] + .06), (*b, zs[i + 1] - .06), .042, mt if r.random() > .15 else "pintura_vieja", 8)))
    for z, s in ((zs[0], -1), (zs[-1], 1)):   # tomas de union de los extremos
        O += [zc(q, 0 if s < 0 else 1) for q in clones([torno("c", [(0, -.02), (.10, -.02), (.10, .0), (.075, .08), (.0, .08)], "titanio", 14, suave=30)], [marco((x * .93, y * .93, z), (0, 0, s)) for x, y in V if abs(x) > .1])]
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
    for z in zs[1:-1]: O += [zc(bl((.10, .30, .12), "aluminio", (2.23, y, z), .012), f(z)) for y in (-.80, .80)]
    return O

@P.pieza("est_viga")
def est_viga():
    D, L = medidas("est_viga"); zs = [.09] + [.09 + (L - .18) * i / 6 for i in range(1, 6)] + [L - .09]; f = rampa(.30, L - .30); Q = lambda q, z: zc(q, f(z)); c = L / 2; b = zs[1] - zs[0]
    O = hexviga(L, zs, f, sem=2, sin={(2, 2), (3, 2), (1, 1), (4, 0)}) + rieles(L, f, zs)
    # adentro: amoniaco, nitrogeno, bombas
    zt = zs[1] + 1.03; O += [Q(q, zt) for q in [caja_mli((2.3, 1.9, 1.75), "mli_plata", n=10, amp=.020, sem=3, M=Tr(-.45, 0, zt))] + [bl((2.5, .10, .12), "aluminio", (-.45, y, zs[1] + .10), .01) for y in (-.7, .7)]]
    zt = (zs[4] + zs[5]) / 2; O += [Q(q, zt) for q in tanque_viga((-.35, 0, zt), Y, .72, 2.5, "mli_oro", 4)] + [Q(viga("s", (-1.0, y, zt - .72), (.4, y, zt - .72), .10, .10, "aluminio", .01), zt) for y in (-.62, .62)] + [Q(viga("s", (x, y, zt - .74), (x * 2.2, y * 1.75, zs[4]), .07, .07, "aluminio", .008), zt) for x in (-.95, .35) for y in (-.62, .62)]
    zt = zs[1] + .06; O += [zc(q, f(zs[1])) for q in [viga("s", (x, -1.12, zs[1]), (x, 1.12, zs[1]), .10, .10, "aluminio", .01) for x in (-1.3, .5)]] + [zc(viga("s", (.70, -1.12, zs[k]), (.70, 1.12, zs[k]), .10, .10, "aluminio", .01), f(zs[k])) for k in (3, 4)]
    for x, y, w, h, d, m, al in ((-.15, -1.0, 1.1, .75, .55, "librea", 0), (-.15, .95, 1.1, .75, .55, "pintura_vieja", 0)): zt = (zs[3] + zs[4]) / 2; O += [Q(q, zt) for q in orb(w, h, d, m, Tr(x + .9, y, zt) @ Rot(90, "Y") @ Rot(90), sem=int(w * 10 + y * 3), con=3)]; O += [Q(viga("s", (x + .85, y + s * .28, zs[3]), (x + .85, y + s * .28, zs[4]), .06, .06, "aluminio", .006), zt) for s in (-1, 1)]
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
    A += [K(calm("no_tocar", marco((.71, -.2805, 3.2), N), .11), 0), K(calm("serie_4", marco((.71, -.2805, -3.0), N), .18), 0), K(calm("quemadura_0", marco((1.3, -.602, 0), N), .30), 0), K(cinta(.5, .14, "mli_ambar", marco((.71, .2805, 2.2), Y) @ Rot(20), sem=3), 0), K(calm("rayas", marco((W + .055, -.2905, -3.4), N), .07), 1)]
    for x, z, w, m in ((9.3, 2.1, .9, "mli_ambar"), (21.6, -4.2, .7, "cinta_plata"), (22.1, -4.1, .5, "cinta_plata"), (14.2, 4.6, .6, "mli_plata")): i = int((x - x0) / p); q = cinta(p * .8, w, m, marco((Xi[i] + p * .5, (Y0[i] + Y0[i + 1]) / 2 - .0035, z), Vector((Y0[i + 1] - Y0[i], -p, 0))), sem=int(x)); A.append(K(q, t(Xi[i] + p / 2)))
    pz = Pieza("est_ala_solar__panel", plano(A), [("sol", (W / 2, -.03, 0), qz(N))], largo=float(W - x0 - .10), ao=.3, extra=dict(eje="x", zonas=dict(sol=.5))); return [fija, pz]

@P.pieza("est_radiador")
def est_radiador():
    D, L = medidas("est_radiador"); f = rampa(-L / 2 + .02, L / 2 - .02); xb = 1.02; N = (0, -1, 0); h = 3.24; Zs = (-3.52, 0.0, 3.52); Q = lambda q, z: zc(q, f(z)); O = []
    # brida giratoria, viga portante y tres mecanismos de despliegue
    O += [Q(q, 0) for q in [poner(torno("b", [(0, 0), (.74, 0), (.76, .014), (.76, .07), (.72, .085), (.58, .09), (.56, .34), (.60, .36), (.60, .42), (0, .42)], ["aluminio", "aluminio", "aluminio", "aluminio", "aluminio", "pintura_blanca", "aluminio", "aluminio", "aluminio"], 48, suave=30), cara()), pern([cara() @ Rot(18 * i) @ Tr(.67, 0, .082) for i in range(20)], .018)]]
    y1, xa, xz = .27, .44, .86; O += [lin(bl((.09, .09, L - .10), "aluminio", (x, y, 0), .010)) for x in (xa + .045, xz - .045) for y in (-y1, y1)]; zs = [-L / 2 + .10 + (L - .20) * i / 10 for i in range(11)]
    for i, z in enumerate(zs): O += [Q(bl((xz - xa, .05, .06), "aluminio", ((xa + xz) / 2, y, z), .006), z) for y in (-y1, y1)] + [Q(bl((.05, 2 * y1, .06), "aluminio", (x, 0, z), .006), z) for x in (xa + .03, xz - .03)]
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
    A += [calm("rasponazo_1", F(.8, 3.6), .5), calm("serie_9", F(1.5, 4.7), .16), cinta(.5, .12, "cinta_plata", F(1.9, -4.4, .0255), sem=4), cinta(.4, .11, "mli_ambar", F(.9, .9, .0255), sem=7)]
    A += [lin(barra("g", (x, 0, -L / 2 + .10), (x, 0, L / 2 - .10), .014, "titanio", 6)) for x in (.02, D - .02)]
    return [fija, armar("est_radiador__panel", A, e, f, L, .5, ao=.3)]

@conjunto
def tanque_ext(R, a, z0, z1, r, f, mt="aluminio", sem=0):
    """Tanque largo adosado al casco: cuerpo con casquetes, zunchos y toma."""
    c = Vector(pol(R, a)); h = r * .75; m = 6; cap = [(r * math.sin(math.pi / 2 * i / m), h - h * math.cos(math.pi / 2 * i / m)) for i in range(1, m + 1)]; p = [(0, z0)] + [(x, z0 + z) for x, z in cap] + [(x, z1 - z) for x, z in cap[::-1]] + [(0, z1)]
    O = [lin(poner(torno("t", p, mt, 24, suave=50), Tr(c.x, c.y)))]
    for k in (.16, .5, .84): z = z0 + (z1 - z0) * k; O.append(zc(poner(torno("z", [(r - .004, z - .035), (r + .014, z - .03), (r + .014, z + .03), (r - .004, z + .035)], "aluminio_cepillado" if mt != "aluminio_cepillado" else "pintura_gris", 24, suave=30), Tr(c.x, c.y)), f(z)))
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
    for a in (90, 180, 270): M = mc(rs - .02, a, zs_ + .02); O += [P_(q) for q in [disco(.44, .06, "aluminio", 32, M=M), disco(.37, .10, "pintura_blanca" if a != 180 else "pintura_crema", 28, M=M), pern([M @ Rot(45 * i) @ Tr(.405, 0, .06) for i in range(8)], .013), poner(tubo("m", [(-.14, 0, .10), (-.14, 0, .16), (.14, 0, .16), (.14, 0, .10)], .013, "pintura_amarilla", 8, curva=.03), M)]]
    O += [zfun(q, lambda x, y, z: f(max(12.19, z))) for q in [torno("n", [(.98, zs_ + .61), (.86, zs_ + .76), (.76, zs_ + .94), (.73, zs_ + 1.16)], "tela_gris", 40, suave=60)]] + [zc(q, 1) for q in puerto_cono(marco((0, 0, L), Z), .70, .20, sem=4)]
    for a in (45, 135, 225, 315): O += [P_(q) for q in asa(.7, .07, .015, "pintura_amarilla", mc(rs + .005, a, zs_ + .02) @ Rot(90), n=1)] + [Q(q, zC) for q in asa(.7, .08, .016, "pintura_amarilla", mc((R + r1) / 2 + .01, a + 20, (zC + zD) / 2, math.degrees(math.atan2(R - r1, zD - zC))) @ Rot(90), n=0)]
    O += [P_(q) for q in caja_ext(r1, 60, 9.5, .50, .46, .18, "pintura_vieja", 2) + caja_ext(r1, 240, 9.5, .46, .50, .20, "aluminio_negro", 2, sem=3) + baranda(r1, 20, 9.5, .7) + baranda(r1, 160, 9.5, .7) + foco(mc(.925, 60, 12.0, 37), 60, "espejo")]
    M = mc((R + r1) / 2, 300, (zC + zD) / 2, 40); p = M @ Vector((0, 0, .5)); O += [Q(q, zC) for q in [disco(.12, .05, "aluminio", 18, M=M), barra("m", tuple(M.to_translation()), tuple(p), .032, "aluminio", 10)] + reflector_p(.36, .24, "pintura_blanca", "carbono_mate", marco(p + pol(.08, 300, .04), pol(.8, 300, .6)), n=28, cost=6)]
    for a, z, l, inc in ((70, 1.4, 1.1, 40), (250, 1.4, 1.1, 40), (100, zC + .3, .8, 55)): b = mc(R - (.0 if z < 5 else .24), a, z).to_translation(); O += [Q(q, z) for q in [torno_en([(.05, -.02), (.05, .06), (.025, .10), (0, .10)], "aluminio", marco(b, pol(1, a))), barra("v", tuple(b), tuple(b + pol(math.cos(gr(inc)), a, math.sin(gr(inc))) * l), .009, "titanio", 6)]]
    O += [calc("placa_general", R + .006, 28, 6.4, .15), calc("serie_6", R, 78, 1.3, .24), calc("hipergolico", R, 168, 1.3, .16), calc("no_pisar", R + .036, 136, 7.4, .13), calc("polvo_gris", R + .036, 316, 6.6, .9), calc("negro_chorreado_0", R, 22, 1.62, .5), calc("negro_chorreado_1", R, 202, 1.62, .5), cinta_cil(R + .006, 178, 7.9, .7, .15, "cinta_plata", 12, sem=3), cinta_cil(R + .006, 60, 6.2, .5, .12, "mli_ambar", 60, sem=5), cinta_cil(rc + .006, 200, 2.6, .5, .12, "kevlar", -25, sem=8)]
    return [armar("est_carga", O, pila(L), f, L, kmin=.72, ao=.6)]

if __name__ == "__main__": P.main()

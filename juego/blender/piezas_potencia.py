#!/usr/bin/env python3
"""Paquete 'potencia': alta potencia (tubos de fibra, motores recargables, avionica) y cohetes solidos grandes.
Uso: piezas_potencia.py [ver id1 id2 ...]   (ver utilidades en piezas_agua.py)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_agua import *
from piezas_agua import _punto

# =============================================================== piezas comunes
def estriado(R, z0, z1, m, n=40, prof=.02, bis=.18, zn=0.0, ri=None):
    """Anillo moleteado (cierre roscado): prof relativa al radio, biseles arriba y abajo."""
    h = z1 - z0; b = h * bis; p = R * prof; F = []
    for r, z, k in ((R - p * 1.5, z0, 0), (R, z0 + b, 0), (R, z0 + b * 1.05, 1), (R, z1 - b * 1.05, 1), (R, z1 - b, 0), (R - p * 1.5, z1, 0)): F.append([((r - p * k * (j % 2)) * math.cos(pi * j / n), (r - p * k * (j % 2)) * math.sin(pi * j / n), z) for j in range(2 * n)])
    O = [sup(F, m, zn, cerrar=True, suave=25)]
    if ri: O += [rev([(ri, z0), (R - p * 1.5, z0)], m, 40, zn), rev([(R - p * 1.5, z1), (ri, z1)], m, 40, zn)]
    return O
def boca(rt, re, Lz, p=1.35, n=12, q=.97):
    """Contorno interior de una tobera, de la garganta (z=Lz) a la salida (z=0)."""
    return [(rt + (re - rt) * (1 - (1 - u) ** p) ** q if u > 0 else rt, Lz * (1 - u)) for u in lin(0, 1, n + 1)]
def tobera(rt, re, Lz, e, mi="hollin", me="grafito", ml=None, lados=48, zn=0.0, p=1.35, n=12, techo="hollin", ext=None):
    """Tobera con interior visible: garganta oscura, cono interior, labio y pared externa. e = espesor en la salida."""
    P = boca(rt, re, Lz, p, n); O = [rev([(0, Lz + rt * 1.5), (rt * 1.7, Lz + rt * 1.25), (rt * 1.15, Lz + rt * .4)] + P[:1], techo, lados, zn, 60), rev(P, mi, lados, zn, 60)]
    O += [rev([(re, 0), (re + e, 0)], ml or me, lados, zn, 30), rev(ext or [(r + e * (1 + .8 * z / Lz), z) for r, z in P[::-1]], me, lados, zn, 60)]; return O
def pared_hueca(R, e, z0, z1, vent, m, mi, lados=48, zf=0.0, filasx=()):
    """Tubo con ventanas rectangulares de verdad: vent = [(a0, a1, z0, z1)]. Devuelve pared, interior y marcos."""
    A = sorted({round(TAU * k / lados, 6) for k in range(lados)} | {round(a % TAU, 6) for v in vent for a in v[:2]}); Zs = sorted({round(z0, 6), round(z1, 6)} | {round(z, 6) for v in vent for z in v[2:]} | {round(z, 6) for z in filasx}); nA = len(A)
    def dentro(a, z): return any(((a - v[0]) % TAU) < ((v[1] - v[0]) % TAU) - 1e-6 and v[2] - 1e-9 < z < v[3] - 1e-9 for v in vent)
    zz = lambda z: min(1, max(0, zf(z))) if callable(zf) else zf; O = []
    for r, mm, inv in ((R, m, False), (R - e, mi, True)):
        vs = [(r * math.cos(a), r * math.sin(a), z) for z in Zs for a in A]; fs, uv = [], []; per = TAU * R; per = max(1, round(per)) if per > .5 else per
        for i in range(len(Zs) - 1):
            for j in range(nA):
                a0 = A[j]; a1 = A[(j + 1) % nA] + (TAU if j == nA - 1 else 0)
                if dentro((a0 + a1) / 2 % TAU, (Zs[i] + Zs[i + 1]) / 2): continue
                f = [i * nA + j, i * nA + (j + 1) % nA, (i + 1) * nA + (j + 1) % nA, (i + 1) * nA + j]; u = [(per * a0 / TAU, Zs[i]), (per * a1 / TAU, Zs[i]), (per * a1 / TAU, Zs[i + 1]), (per * a0 / TAU, Zs[i + 1])]
                if inv: f, u = f[::-1], u[::-1]
                fs.append(tuple(f)); uv.append(u)
        O.append(obj("ph", vs, fs, mm, uv, [zz(v[2]) for v in vs], None, 40))
    for v in vent:  # marcos
        n = max(2, round(((v[1] - v[0]) % TAU) / (TAU / lados))); P = [(a, v[2]) for a in lin(v[0], v[1], n + 1)] + [(v[1], v[3])] + [(a, v[3]) for a in lin(v[1], v[0], n + 1)[1:]] + [(v[0], v[2])]
        O.append(sup([[(q * math.cos(a), q * math.sin(a), z) for a, z in P] for q in (R - e, R)], mi, [0, 0], suave=30, alreves=True)); zona(O[-1], lambda x, y, z: zz(z))
    return O
def cinta_retirar(p, n, l, zn=0.0, sem=1, w=None):
    """Banderin rojo RETIRAR ANTES DE VOLAR con su perno."""
    p, n = V3(p), V3(n).normalized(); w = w or l * .16; t = V3((0, 0, 1)).cross(n).normalized(); q = random.Random(sem); P = []; O = [tubo("pi", [p - n * l * .03, p + n * l * .10], l * .014, "acero", 7), toro("an", l * .05, l * .009, "acero", 0, 14, 6)]; hacia(O[1], p + n * l * .13, t)
    for i in range(9): u = i / 8; P.append(p + n * (l * .17 + l * .05 * math.sin(u * 5 + sem)) - V3((0, 0, 1)) * l * (.03 + .97 * u) + t * l * .05 * math.sin(u * 4 + 1))
    F = [[a - t * w / 2 + n * w * .1 * math.sin(i * 1.3), a + t * w / 2] for i, a in enumerate(P)]; O += [sup(F, "nylon_rojo", suave=80), sup([[a - n * .0004 * l for a in f] for f in F], "nylon_rojo", suave=80, alreves=True)]
    lu = .82 * w * ib._calco_uv("retirar")[4] / (l * .97)
    def txt(a, b): u = 3.6 + (.5 - a) * lu * 8; i = min(7, max(0, int(u))); return V3(F[i][0]).lerp(F[i + 1][0], u - i).lerp(V3(F[i][1]).lerp(F[i + 1][1], u - i), .5 - (b - .5) * .82) + n * l * .004  # el texto sigue las ondas del banderin
    return Zc(O, zn) + [Zc(ib._calco_malla("retirar", 8, 1, txt), zn)]
def tapa_registro(rf, ang, z, w, h, e, m, r=.0016, nx=4, nz=3, zn=0.0, mt="acero", otro="laton", cada=(1,), falta=(), nu=6):
    """Tapa de registro atornillada con junta."""
    k = min(w, h) * .10; return [chapa(rf, ang, z, w * 1.06, h * 1.05, e * .35, "goma", nu=nu, zn=zn), chapa(rf, ang, z, w, h, e, m, nu=nu, zn=zn), clavos(contorno(rf, ang, z, w - 2 * k, h - 2 * k, nx, nz, 0, zn, e), r, r * .55, mt, "allen", otro=otro, cada=list(cada), falta=falta)]

# --- extremos de tanques y cohetes grandes: faldon con domo rehundido
def domo(R, z, h, m, lados=64, n=9, zn=0.0, r0=0.0, abajo=False):
    """Domo eliptico con el borde en z y el polo a la altura h (hacia arriba, o hacia abajo)."""
    P = [(max(r0, R * math.cos(t)), z + (-h if abajo else h) * math.sin(t)) for t in lin(0, pi / 2 if not r0 else math.acos(min(1, r0 / R)), n + 1)]; return rev(P[::-1] if abajo else P, m, lados, zn, 60)
def alt_domo(R, z, h, r, abajo=False): return z + (-h if abajo else h) * math.sqrt(max(0, 1 - (r / R) ** 2))
def tope(R, L, e, p, h, mb="aluminio", mi="imprimacion", md="aluminio", lados=64, zn=1.0, ner=0, abajo=False, bul=0, n=9, mr="aluminio"):
    """Extremo abierto de una pieza de pila: canto, cara interna del faldon, larguerillos, bulones y domo rehundido."""
    s = -1 if abajo else 1; zd = L - s * p
    if abajo: O = [rev([(R - e, L), (R, L)], mb, lados, zn, 30), rev([(R - e, zd), (R - e, L)], mi, lados, zn, 40)]
    else: O = [rev([(R, L), (R - e, L)], mb, lados, zn, 30), rev([(R - e, L), (R - e, zd)], mi, lados, zn, 40)]
    if md: O.append(domo(R - e, zd, h, md, lados, min(n, 7), zn, abajo=abajo))
    fl = max(.012, e * .5); w = p * .13; r1 = R - e - fl * 3.5; O.append(rev([(r1, L - s * .004 * R), (R - e, L - s * .004 * R)][::s if not abajo else 1] if abajo else [(R - e, L - .004 * R), (r1, L - .004 * R)], mb, lados, zn, 30)); O.append(rev([(r1, L - .004 * R * s), (r1, L - s * (.004 * R + fl * .8))] if not abajo else [(r1, L + .004 * R + fl * .8), (r1, L + .004 * R)], mb, lados, zn, 30))
    if bul: O.append(clavos(aro((R - e + r1) / 2, L - s * .004 * R, bul, .03, "Z" if not abajo else "-Z", zn), fl * .75, fl * .7, "acero", "hexl", otro="laton", cada=bul // 2 + 1, falta=[bul // 3]))
    if ner:
        for i in range(ner): a = TAU * (i + .5) / ner; O.append(rad(caja("ne", (e * .9 + .018 * R, .014 * R, p * .80), mr, (0, 0, 0), 0), a, R - e - .007 * R, L - s * p * .54, zn))
    return O
def tapa_domo(R, z, h, a, r, d, m="aluminio", mt="acero", n=12, zn=1.0, abajo=False, extra=()):
    """Boca de hombre abulonada sobre el domo, a distancia r del eje. d = radio de la tapa."""
    zz = alt_domo(R, z, h, r, abajo); e = R * .001; f = lambda q: alt_domo(R, z, h, q, abajo); k = (f(r + e) - f(max(0, r - e))) / (2 * e) if r > 0 else 0; nr = V3((-k * math.cos(a), -k * math.sin(a), 1)) * (-1 if abajo else 1); nr.normalize()
    g = d * .07; o = [rev([(d, -g), (d, g * 1.2), (d * .97, g * 1.5), (d * .70, g * 1.5), (d * .66, g * 1.1), (0, g * 1.4)], m, 28, 0, 30), clavos(aro(d * .84, g * 1.5, n, .1, "Z"), d * .055, d * .05, mt, "hexl", otro="laton", cada=[n // 3], falta=[n - 2])] + list(extra); hacia(o, V3((r * math.cos(a), r * math.sin(a), zz)), nr); return Zc(o, zn)
def canaleta(R, ang, z0, z1, w, h, m, zf, paso=1.5, mt="librea", mb="acero", tapas=True, ncol=3, r=None, rem=None, nz=1):
    """Bandeja de cables: cuerpo continuo que se estira, puntas en cuna y sunchos cada 'paso' (zona constante). R: numero o f(z)."""
    f = R if callable(R) else (lambda z: R); fh = lambda z: f(z) + h
    S = [(-w / 2, -h * .2), (-w * .46, h * .82), (-w * .38, h)] + [(q, h) for q in lin(-w * .38, w * .38, ncol)[1:-1]] + [(w * .38, h), (w * .46, h * .82), (w / 2, -h * .2)]; O = [sup([[_punto(f, ang, q, z, o)[0] for q, o in S] for z in lin(z0, z1, nz + 1)], m, zf, suave=30)]
    for z, d in ((z0, -1), (z1, 1)): g = [[_punto(f, ang, q, z, o)[0] for q, o in S], [_punto(f, ang, q * .9, z + d * h * 1.9, min(o, -h * .1))[0] for q, o in S]]; O.append(Zc(sup(g[::d], m, 0, suave=30), zf(z)))
    n = max(1, round((z1 - z0) / paso)); C = []
    for i in range(n + 1):
        z = z0 + (z1 - z0) * i / n; z = min(z1 - w * .09, max(z0 + w * .09, z)); C.append(chapa(fh, ang, z, w * .84, w * .15, h * .06, mt, w * .02, 3, 1, zf(z)))
        if mb: C.append(clavos([(*_punto(fh, ang, q, z, h * .06), zf(z)) for q in (-w * .33, w * .33)], w * .032, w * .018, mb, "hexl", otro="laton", cada=[1] if i % 3 == 1 else []))
        for q in (-1, 1): C.append(chapa(f, ang + q * w * .58 / f(z), z, w * .20, w * .15, h * .08, mt, w * .02, 1, 1, zf(z)))
    return O + C
def tobera_solida(rt, re, Lz, e, lados=48, me="ablativo", mg="carbono_carbono", mi="ablativo_quemado", ml=None, rc=None, zg=None, p=1.45, n=12, aros=(), ma="acero", zn=0.0, q=.95):
    """Tobera de cohete solido con la salida en z=0 y la garganta en z=Lz: garganta de carbono, cono ablativo quemado, aros y convergente oscuro."""
    P = boca(rt, re, Lz, p, n, q); rf = interp([(r, z) for r, z in P[::-1]]); k = next(i for i, (r, z) in enumerate(P) if z < Lz * .72); O = [rev([(0, Lz + rt * 1.35), (rt * 1.6, Lz + rt * 1.2), (rt * 1.45, Lz + rt * .75), (rt * 1.12, Lz + rt * .3), (rt, Lz)], ["hollin", "hollin", mg, mg], lados, zn, 60), rev(P[:k + 1], mg, lados, zn, 60), rev([(P[k][0], P[k][1]), (P[k][0] + e * .25, P[k][1] - e * .1)] + P[k + 1:], ["hollin"] + [mi] * (len(P) - k - 1), lados, zn, 50)]
    X = [(r + e * (1 + 1.1 * (z / Lz) ** 1.5), z) for r, z in P[::-1]]; O += [rev([(re, 0), (re + e * .85, 0), (re + e, e * .2)], ml or "titanio_quemado", lados, zn, 30), rev(X, me, lados, zn, 60)]; xf = interp(X)
    for f, w, h in aros: z = Lz * f; O.append(rev([(xf(z - w / 2) - .002, z - w / 2), (xf(z) + h, z - w / 2), (xf(z) + h, z + w / 2), (xf(z + w / 2) - .002, z + w / 2)], ma, lados, zn, 25))
    if rc: z = Lz; O.append(rev([(X[-1][0], z), (rc, z + rt * .25), (rc, z + rt * .9)], ma, lados, zn, 30))
    return O, rf, xf
def vestir_tobera(xf, Lz, pv, fo, k=1.0, orejas=(.75, .75 + pi / 2), bridas=(.70, .86), chamusco=(.070, .305)):
    """Lo que hace creible a una tobera solida: carcasa de acero con bridas abulonadas, banda chamuscada junto al labio, termocuplas con grampas y
    orejas con pasador para los pistones. xf: radio externo por altura (boca en 0); pv: altura del pivote; fo: altura relativa del suncho de las orejas; k: tamano."""
    X = lambda q: xf(q + pv); za = Lz * fo; z0 = za + .06 * k; esc = lambda z: xf(z) + .012 * k + (.03 * k if z > Lz * .865 else 0)
    T = [rev([(esc(z), z - pv) for z in lin(z0, Lz, 9)], "acero_oscuro", 64, 0, 60), rev([(xf(z0) - .004, z0 - pv), (esc(z0), z0 - pv)], "acero", 64, 0, 30), rev([(xf(z) + .0025 * k, z - pv) for z in lin(*[c * k for c in chamusco], 5)], "ablativo_quemado", 72, 0, 60)]
    for f in bridas:
        z = Lz * f; r = xf(z); T += [rev([(r + .010 * k, z - pv - .030 * k), (r + .052 * k, z - pv - .026 * k), (r + .052 * k, z - pv + .026 * k), (r + .010 * k, z - pv + .030 * k)], "acero", 56, 0, 25), clavos([(V3(((r + .034 * k) * math.cos(a), (r + .034 * k) * math.sin(a), z - pv - .028 * k)), V3((0, 0, -1))) for a in lin(0, TAU, 25)[:-1]], .012 * k, .011 * k, "acero", "hex", otro="laton", cada=[5, 17])]
    T += [clavos(aro(xf(za) + .045 * k, za - pv, 36, .05), .014 * k, .010 * k, "acero", "hex", otro="laton", cada=[9, 22], falta=[30]), clavos(aro(xf(Lz * .030) + .026 * k, Lz * .030 - pv, 48, .02), .008 * k, .005 * k, "acero", "tapa", otro="laton", cada=[13])]
    for a in orejas:
        for s_ in (-.065 * k, .065 * k): T.append(rad(caja("or", (.17 * k, .035 * k, .17 * k), "acero", (0, s_, 0), .02 * k, 1), a, xf(za) + .085 * k, za - pv))
        T.append(rad(tubo("pa", [(0, -.11 * k, 0), (0, .11 * k, 0)], .036 * k, "acero_oscuro", 12), a, xf(za) + .115 * k, za - pv))
    for a, m in ((1.9, "goma"), (2.05, "plastico_naranja"), (4.4, "goma")):
        T.append(tubo("ca", [V3(((xf(z) + k * (.020 + (.034 if abs(z - za) < .10 * k else 0))) * math.cos(a), (xf(z) + k * (.020 + (.034 if abs(z - za) < .10 * k else 0))) * math.sin(a), z - pv)) for z in lin(Lz * .062, Lz * .80, 9)], .009 * k, m, 7, .02 * k))
        for f in (.136, .272, .383, .63): T.append(rad(caja("gr", (.022 * k, .060 * k, .026 * k), "acero", (0, 0, 0), .003 * k, 1), a, xf(Lz * f) + .018 * k, Lz * f - pv))
    return T
def ignitor(z, r, zn=1.0, cables=True):
    """Ignitor con dispositivo de armado, conectores y cables sobre el domo delantero (apoyo en z)."""
    O = [rev([(r * 1.35, z - r * .3), (r * 1.35, z + r * .10), (r * 1.28, z + r * .18), (r * .92, z + r * .18), (r * .92, z + r * .55), (r * .86, z + r * .62), (r * .40, z + r * .62), (r * .40, z + r * .90), (r * .36, z + r * .95), (0, z + r * .95)], ["aluminio", "aluminio", "aluminio", "titanio", "titanio", "titanio", "aluminio_oro", "aluminio_oro", "aluminio_oro"], 32, zn, 30), clavos(aro(r * 1.10, z + r * .18, 16, .1, "Z", zn), r * .075, r * .07, "acero", "hex", otro="laton", cada=[5], falta=[11])]
    O += Zc([caja("sa", (r * .75, r * .55, r * .5), "plastico_rojo", (r * .85, r * .3, z + r * .48), r * .05, 1), caja("sb", (r * .5, r * .42, r * .36), "aluminio_negro", (-r * .8, -r * .4, z + r * .42), r * .04, 1)], zn)
    if cables: O += Zc([tubo("w", [(r * .85, r * .3, z + r * .7), (r * .9, r * .5, z + r * 1.05), (r * 1.6, r * 1.2, z + r * .75), (r * 2.6, r * 1.9, z + r * .05), (r * 3.4, r * 2.4, z - r * .30)], r * .055, "goma", 6, r * .3), tubo("w", [(-r * .8, -r * .4, z + r * .6), (-r * .9, -r * .7, z + r * .9), (-r * 1.7, -r * 1.3, z + r * .55), (-r * 2.9, -r * 2.2, z - r * .10)], r * .05, "plastico_naranja", 6, r * .3)], zn)
    return O

# =============================================================== ALTA POTENCIA
@pieza("tubo_fibra")
def tubo_fibra(id):
    D, L = medidas(id); R = D / 2; e = .0022; zf = lambda z: z / L; g = [(2.2, .74, .045, .0016), (5.1, .33, .040, .0013)]; zs = filas(.034, L - .034, g, (.05, L - .05), 8)
    O = [rev([(R - e, 0), (R - .0004, 0), (R, .0005), (R, .0335), (R - .00003, .034)], "fibra_vidrio_verde", 48, lambda z: 0, 30), abollar(rev([(R, z) for z in zs], "librea", 48, lambda z: (z - .034) / (L - .068), 50), g), rev([(R - .00003, L - .034), (R, L - .0335), (R, L - .0005), (R - .0004, L), (R - e, L)], "fibra_vidrio_verde", 48, lambda z: 1, 30), rev([(R - e, L), (R - e, 0)], "fibra_vidrio_verde", 48, zf)]
    # remaches plasticos de union, pasadores de corte, agujeros de venteo
    O += [clavos(aro(R, .018, 6, .5, zn=0), .0042, .0016, "plastico_negro", "rem", otro="plastico_blanco", cada=[2], falta=[4], lados=10), clavos(aro(R, L - .016, 3, .9, zn=1), .0016, .0010, "plastico_blanco", "rem", otro="laton", cada=[1], lados=8), clavos(aro(R, L - .055, 4, .2, zn=1), .0028, .00015, "hollin", "tapa")]
    # reparacion: tela de vidrio y resina lijada, y un remiendo de aluminio
    O += [chapa(R, 5.15, .335, .085, .105, .0006, "fibra_vidrio", .012, 8, 1, zf(.335), .12), chapa(R, 5.15, .335, .060, .080, .0010, "imprimacion", .010, 6, 1, zf(.335), .12), parche(R, 1.95, .87, .062, .048, .0011, "aluminio", .0015, 5, 4, zf(.87), -.05, "acero", falta=[3], otro="laton", cada=[7])]
    O += [cal("serie_5", R, .72, .985, .017, 0, zf(.985)), cal("flecha", R, .72, .10, .022, pi / 2, zf(.10)), cal("num_4", R, .72, .62, .120, 0, zf(.62)), cal("rasponazo_1", R, 1.6, .47, .040, 1.1, zf(.47)), cal("cinta_plata_0", R, 3.9, .60, .032, .2, zf(.60))]
    return pz(id, O, ao=.05)
@pieza("tubo_carbono")
def tubo_carbono(id):
    D, L = medidas(id); R = D / 2; e = .0020; a, b = .235, .955; zf = lambda z: min(1, max(0, (z - .03) / (L - .06))); g = [(3.3, .62, .045, .0014)]
    O = [rev([(R, z) for z in (.020, .06, a)], "carbono", 48, zf, 40), abollar(rev([(R - .0001, a), (R + .00012, a + .0003)] + [(R + .00012, z) for z in filas(a + .02, b - .02, g)] + [(R + .00012, b - .0003), (R - .0001, b)], "librea", 48, zf, 40), g), rev([(R, z) for z in (b, L - .06, L - .020)], "carbono", 48, zf, 40), rev([(R - e, L), (R - e, 0)], "carbono_mate", 48, zf)]
    for z0, z1, s in ((0, .020, 0), (L - .020, L, 1)): O += [rev([(R - e, z0), (R - .0005, z0), (R, z0 + .0005), (R, z1 - .0005), (R - .0003, z1)] if not s else [(R - .0003, z0), (R, z0 + .0005), (R, z1 - .0005), (R - .0005, z1), (R - e, z1)], "aluminio_cepillado", 48, s, 30)]
    O += [clavos(aro(R, .010, 8, .2, zn=0), .0026, .0008, "acero", "allen", otro="laton", cada=[3], falta=[6]), clavos(aro(R, L - .010, 8, .2, zn=1), .0026, .0008, "acero", "allen", otro="titanio_quemado", cada=[5]), clavos(aro(R, L - .10, 3, .9, zn=zf(L - .1)), .0026, .00015, "hollin", "tapa")]
    # bandas de bobinado apenas en relieve, remiendo de tela sin pintar y cinta
    for z in (.105, .195, 1.02, 1.10): O.append(rev([(R, z - .009), (R + .00035, z - .0082), (R + .00035, z + .0082), (R, z + .009)], "carbono", 48, zf(z), 60))
    O += [chapa(R, 2.0, .80, .074, .092, .0007, "carbono_mate", .010, 8, 1, zf(.80), .1), cinta(R, 5.3, .245, .070, .030, "cinta_aislante", .0004, zf(.245), .04, nu=8), costura(R, 4.2, a + .001, b - .001, "librea", .0035, .0004, zf, 2)]
    O += [cal("serie_8", R + .0002, .72, .885, .016, 0, zf(.885)), cal("no_tocar", R, .72, .150, .0135, 0, zf(.15)), cal("mira", R + .0002, .72, .60, .060, 0, zf(.60)), cal("saltado_2", R + .0002, 1.2, .285, .07, 0, zf(.285)), cal("serie_2", R, .72, 1.062, .010, 0, zf(1.062))]
    return pz(id, O, ao=.05)
@pieza("nariz_vk")
def nariz_vk(id):
    D, L = medidas(id); R = D / 2; zf = lambda z: min(1, max(0, z / L)); P = perfil_nariz("vonkarman", R, L, 34); rf = interp(P); zt = .452; b = .013
    Z = [z for z in lin(b, zt, 22)]; O = [rev([(R, 0), (R, .0005)] + [(rf(z), z) for z in (.006, b)], "fibra_vidrio_verde", 48, zf, 30), rev([(rf(b), b), (rf(b) + .0002, b + .0003)] + [(rf(z) + .0002, z) for z in Z[1:]], "librea", 48, zf, 50)]
    # punta de aluminio torneada con prisionero
    T = [z for _, z in P if z > zt + .006]; O += [rev([(rf(zt) + .0002, zt), (rf(zt) - .0006, zt + .0008), (rf(zt) - .0006, zt + .0022), (rf(zt + .003) + .0001, zt + .003)] + [(rf(z), z) for z in T], "aluminio_cepillado", 36, zf, 50), clavos([(V3(_punto(rf, .9, 0, zt + .010)[0]), _punto(rf, .9, 0, zt + .010)[1], zf(zt + .01))], .0014, .0004, "acero_oscuro", "allen")]
    O.append(rev([(rf(z) + .0001, z) for z in (.4585, .4600)], "titanio_quemado", 36, zf))
    r = R - .0022; h = .078; O += [rev([(r - .003, -h), (r - .0006, -h), (r, -h + .0006), (r, -.0004), (R, 0)], "fibra_vidrio_verde", 48, 0, 30), rev([(0, -h + .004), (r - .003, -h + .004), (r - .003, -h)], "contrachapado", 40, 0, 30), Zc(anilla(-h + .004, .0024, "acero", -1), 0), Zc(tubo("ks", [(0, .004, -h - .006), (.004, .010, -h - .020), (-.008, .012, -h - .026), (-.012, -.004, -h - .018), (.002, -.010, -h - .024), (.012, -.004, -h - .036)], .0022, "kevlar", 6, .008), 0)]
    O += [clavos(aro(r, -.018, 4, .4, zn=0), .0021, .0008, "acero", "allen", otro="laton", cada=[1]), clavos([(p, n, zf(.020)) for p, n in [_punto(rf, a, 0, .020) for a in (.9, .9 + TAU / 3, .9 + 2 * TAU / 3)]], .0016, .0009, "plastico_blanco", "rem", otro="laton", cada=[2], lados=8)]
    for a in (0.15, .15 + pi): O.append(costura(lambda z: rf(z) + .0002, a, b + .001, zt - .001, "librea", .0024, .00035, zf, 16))
    O += [chapa(rf, 2.3, .150, .046, .060, .0006, "imprimacion", .010, 6, 3, zf), cinta(r, 1.6, -.045, .11, .016, "papel", .0003, 0, .02, nu=12), cal("serie_0", rf(.075) + .0002, .72, .075, .0145, 0, zf, R2=rf(.12), z2=.12), cal("no_tocar", rf(.40), .72, .400, .0050, 0, zf, R2=rf(.42), z2=.42), cal("rasponazo_2", rf(.27), 1.1, .27, .032, .9, zf, R2=rf(.31), z2=.31), cal("saltado_1", rf(.43), .5, .43, .03, 0, zf, R2=rf(.445), z2=.445)]
    return pz(id, O, ao=.05)

@pieza("aleta_g10")
def aleta_g10(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); b = .013; g = "fibra_vidrio_verde"; O = perfil_aleta(id, biselado(t, b), 4, [g, "librea", g, g, g, "librea", g, g], suave=12) + filete(id, .0100, "fibra_vidrio", -L * .495, L * .485, 14, 5)
    p = placa("ta", [(-.012, -L * .40), (.001, -L * .40), (.001, L * .40), (-.012, L * .40)], t * .98, g, "XZ"); zona(p, zf); O.append(p)
    for s in (1, -1):  # tela de refuerzo punta a punta, lijada
        q = placa("te", [(.004, -L * .47), (.034, -L * .43), (.030, -.02), (.036, L * .20), (.004, L * .38)], .0004, "fibra_vidrio", "XZ"); mover(q, (0, s * (t / 2 + .0002), 0)); zona(q, zf); O.append(q)
    q = placa("as", [(D - .020, C[1][1] + .004), (D + .0001, C[1][1] - .0001), (D + .0001, C[1][1] + .017), (D - .006, C[1][1] + .012)], t * .62, g, "XZ"); zona(q, zf); O.append(q)
    O += [calp("num_4", (.070, -t / 2, -.015), (0, -1, 0), .058, 0, .42), calp("num_4", (.070, t / 2, -.015), (0, 1, 0), .058, 0, .42), calp("no_tocar", (.052, -t / 2 - .0004, -.082), (0, -1, 0), .0072, .08, .2), calp("rasponazo_1", (.095, t / 2, -.070), (0, 1, 0), .022, .5, za(L)), calp("saltado_0", (.105, -t / 2, -.045), (0, -1, 0), .034, 0, za(L))]
    return pz(id, O, ao=.03)
@pieza("aleta_carbono")
def aleta_carbono(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); b = .015; g = "carbono"; O = perfil_aleta(id, biselado(t, b), 4, [g, "librea", g, g, g, "librea", g, g], suave=12) + filete(id, .0090, "carbono_mate", -L * .495, L * .485, 14, 5)
    le = lambda x: mezcla(C[3][1], C[2][1], x / D); te = lambda x: mezcla(C[0][1], C[1][1], x / D)
    for x0, x1 in ((.0, .030), (.092, D)):  # carbono a la vista en la raiz y la punta: paño central pintado
        q = placa("ba", [(x0, te(x0) + b), (x1, te(x1) + b), (x1, le(x1) - b), (x0, le(x0) - b)], t + .0005, g, "XZ"); zona(q, zf); O.append(q)
    p = placa("ta", [(-.012, -L * .40), (.001, -L * .40), (.001, L * .40), (-.012, L * .40)], t * .98, g, "XZ"); zona(p, zf); O.append(p)
    pr = [(x, le(x) + .0004) for x in lin(.002, D - .001, 6)]; o = tubo("gu", [(x, 0, z) for x, z in pr], t * .30, "titanio", 6); zona(o, zf); O.append(o)  # filo de titanio pegado
    O += [clavos([(V3((x, s * (t / 2 + .00025), le(x) - .0195)), V3((0, s, 0)), zf(0, 0, le(x) - .02)) for x in (.108,) for s in (1, -1)], .0022, .0010, "titanio_quemado", "allen"), calp("mira", (.060, -t / 2, -.028), (0, -1, 0), .040, 0, .38), calp("serie_2", (.060, t / 2, -.028), (0, 1, 0), .0085, 0, .38), calp("saltado_2", (.075, t / 2, -.075), (0, 1, 0), .030, 0, za(L)), calp("rasponazo_0", (.062, -t / 2, -.075), (0, -1, 0), .018, -.4, za(L))]
    return pz(id, O, ao=.03)
@pieza("aleta_aluminio")
def aleta_aluminio(id):
    D, L, t, C = contorno_aleta(id); zf = za(L); b = .017; g = "aluminio"; O = perfil_aleta(id, biselado(t, b, .16), 4, [g, "librea", g, g, g, "librea", g, g], suave=12)
    S = []
    for s in (1, -1):  # escuadras de montaje abulonadas
        h = L * .80; q = sup([[(.034, s * (t / 2 + .0032), z), (.0040, s * (t / 2 + .0032), z), (.0032, s * (t / 2 + .0040), z), (.0032, s * (t / 2 + .0190), z), (-.0040, s * (t / 2 + .0190), z), (-.0010, s * t / 2, z), (.034, s * t / 2, z), (.034, s * (t / 2 + .0032), z)] for z in (-h / 2, h / 2)], "aluminio_cepillado", suave=30, alreves=s > 0); arreglar_normales(q); zona(q, zf); O.append(q)
        for z in (-h / 2, h / 2): c = obj("tc", [(x, y, z) for x, y in ((.034, s * (t / 2 + .0032)), (.0040, s * (t / 2 + .0032)), (.0032, s * (t / 2 + .0040)), (.0032, s * (t / 2 + .0190)), (-.0030, s * (t / 2 + .0190)), (-.0010, s * t / 2), (.034, s * t / 2))], [tuple(range(7))], "aluminio_cepillado"); zona(c, zf); O.append(c); c.data.polygons[0].normal.z * z < 0 and c.data.flip_normals()
        S += [(V3((.020, s * (t / 2 + .0032), z)), V3((0, s, 0)), zf(0, 0, z)) for z in lin(-h * .42, h * .42, 5)] + [(V3((.0032, s * (t / 2 + .0118), z)), V3((1, 0, 0)), zf(0, 0, z)) for z in lin(-h * .36, h * .36, 4)]
    O.append(clavos(S, .0036, .0026, "acero", "hex", otro="laton", cada=[2, 11], falta=[7]))
    O += [calp("num_2", (.074, -t / 2, -.030), (0, -1, 0), .050, 0, .38), calp("num_2", (.074, t / 2, -.030), (0, 1, 0), .050, 0, .38), calp("serie_1", (.062, t / 2, -.078), (0, 1, 0), .0070, 0, .2), calp("rasponazo_1", (.095, -t / 2, -.075), (0, -1, 0), .026, .7, za(L), True), calp("negro_chorreado_0", (.030 + .012, -t / 2, -.092), (0, -1, 0), .040, 0, za(L), True)]
    return pz(id, O, ao=.03)

# --- motores recargables: carcasa anodizada, cierres roscados, tobera de grafito
MHP = {"motor_h128": ("titanio_quemado", "aluminio_negro", 1), "motor_i284": ("niobio", "aluminio", 1), "motor_j350": ("aluminio_oro", "aluminio_negro", 1), "motor_k550": ("aluminio_negro", "aluminio_oro", 0), "motor_l1150": ("titanio_quemado", "aluminio_oro", 0), "motor_m1939": ("aluminio_oro", "aluminio_negro", 0), "motor_n2000": ("niobio", "aluminio_negro", 0), "motor_o5280": ("aluminio_cepillado", "aluminio_negro", 2)}
@pieza(*MHP)
def motor_hp(id):
    D, L = medidas(id); R = D / 2; mc, mt, tipo = MHP[id]; nom = pieza_cat(id)["n"][0].split()[1]; rc = .966 * R; n = 48 if D > .05 else 40; claro = mc in ("aluminio_oro", "aluminio_cepillado"); tx = "pintura_negra" if claro else "pintura_blanca"; zc = lambda z: 0
    re, rt = .60 * R, .235 * R; za_, zb_, zd = .14 * D, .40 * D, L - .40 * D
    O = tobera(rt, re, .62 * D, .05 * R, "hollin", "grafito", lados=36, p=1.2, n=6, ext=[(re + .05 * R, 0), (re + .08 * R, .012 * D), (re + .08 * R, .09 * D), (.76 * R, za_)])
    O += estriado(R, za_, zb_ - .035 * D, mt, 22 if D < .05 else 32, .030, .13) + [rev([(.70 * R, za_ + .006 * D), (.76 * R, za_), (R * .955, za_)], mt, n, 0, 30), clavos(aro(.85 * R, za_, 4, .4, "-Z"), .062 * R, .004 * R, "hollin", "tapa")]
    O += [rev([(R * .955, zb_ - .035 * D), (R * .93, zb_ - .032 * D), (R * .93, zb_ - .018 * D), (rc - .004 * R, zb_ - .016 * D), (rc, zb_ - .008 * D)], ["goma", "goma", mc, mc], n, 0, 30), rev([(rc, zb_ - .008 * D), (rc, zb_ + .10 * D)], "titanio_quemado" if claro else mc, n, 0, 40)]
    zs = [zb_ + .10 * D, .35 * L, .65 * L, zd - .10 * D]; O.append(rev([(rc, z) for z in zs], mc, n, suave=40)); O.append(rev([(rc, zd - .10 * D), (rc, zd + .008 * D), (rc - .004 * R, zd + .016 * D), (R * .93, zd + .018 * D), (R * .93, zd + .032 * D), (R * .955, zd + .035 * D)], [mc, mc, mc, "goma", "goma"], n, suave=30))
    for z in ((zb_ + .16 * D, zd - .16 * D) if tipo != 1 else (zb_ + .16 * D,)):  # ranuras torneadas
        for i in range(3): q = z + (i - 1) * .035 * D; O.append(rev([(rc + .0002 * D, q - .008 * D), (rc + .012 * R, q - .006 * D), (rc + .012 * R, q + .006 * D), (rc, q + .008 * D)], mt, n, 0, 25))
    # cierre delantero
    z1 = L; O += estriado(R, zd + .035 * D, z1 - .012 * D, mt, 22 if D < .05 else 32, .030, .13) + [rev([(R * .955, z1 - .012 * D), (R * .94, z1), (.66 * R, z1), (.62 * R, z1 - .02 * D), (.62 * R, z1 - .10 * D)], mt, n, suave=30), rev([(.62 * R, z1 - .10 * D), (0, z1 - .10 * D)], mt, 32)]
    if tipo == 1: O += [rev([(.34 * R, z1 - .10 * D), (.34 * R, z1 - .02 * D), (.30 * R, z1), (0, z1)], "plastico_rojo", 24, suave=30), cinta(rc, 5.2, .5 * L, 1.3 * R, .5 * R, "papel", .0002, sem=2)]  # carga de eyeccion con tapa roja
    else: O += [Zc(clavos([(V3((0, 0, z1 - .10 * D)), V3((0, 0, 1)))], .20 * R, .035 * D, "acero", "hex"), 0), mover(anilla(0, .028 * D, "acero", 1, 0, .070 * D), (0, 0, z1 - .10 * D))]
    if tipo == 2: O += [clavos(aro(R * .985, z1 - .20 * D, 18, .1), .045 * R, .016 * R, "acero", "allen", otro="laton", cada=[4, 11], falta=[8]), clavos(aro(R * .985, za_ + .11 * D, 18, .1), .045 * R, .016 * R, "acero", "allen", otro="titanio_quemado", cada=[3])]
    O.append(clavos(aro(.80 * R, z1, 4, .8, "Z"), .055 * R, .004 * R, "hollin", "tapa"))
    # grabado laser: nombre, marcas de granos y numeros
    k = min(.52 * D, .13 * L / max(1, len(nom) * .5) * 1.9); zt = mezcla(zb_, zd, .56); O.append(texto_cil(nom, rc, .72, zt, k, tx, pi / 2, ancho=min((zd - zb_) * .50, k * len(nom) * .86)))
    for z in (mezcla(zb_, zd, .24), mezcla(zb_, zd, .88)): O.append(rev([(rc + .0004 * R + .00004, z - .012 * D), (rc + .0004 * R + .00004, z + .012 * D)], tx, n))
    O += [cal("explosivo", rc, 1.95, mezcla(zb_, zd, .72), .42 * D), cal("serie_%d" % (sum(map(ord, id)) % 5), rc, 1.95, mezcla(zb_, zd, .40), .10 * D, pi / 2), cal("hollin_1", rc, .9, zb_ + .24 * D, .50 * D), cal("quemadura_0", rc, 3.8, zb_ + .20 * D, .5 * D), cal("rasponazo_%d" % (len(nom) % 3), rc, 4.4, mezcla(zb_, zd, .6), .22 * D, 1.2)]
    # suncho de retencion agregado a mano
    zq = zb_ + (.30 if tipo == 1 else .34) * D
    if tipo != 2: O += [rev([(rc, zq - .055 * D), (rc + .016 * D, zq - .055 * D), (rc + .016 * D, zq + .055 * D), (rc, zq + .055 * D)], "acero", n, 0, 30), rad(caja("su", (.060 * D, .20 * D, .10 * D), "acero_oscuro", (0, 0, 0), .006 * D, 1), 2.7, rc + .030 * D, zq), rad(clavos([(V3((0, .10 * D, 0)), V3((0, 1, 0)))], .040 * D, .035 * D, "laton", "hex"), 2.7, rc + .030 * D, zq)]
    return pz(id, O, [("fuego", (0, 0, 0), None, round(2 * re, 4))], ao=.35 * D)

@pieza("motor_hibrido")
def motor_hibrido(id):
    D, L = medidas(id); R = D / 2; rc = .955 * R; z1, z2, z3 = .60, .71, 1.60  # camara, mamparo inyector, tanque de N2O
    zf = lambda z: 0 if z < .09 else (.25 * (z - .09) / (z1 - .09) if z < z1 else (.25 if z < z2 else (.25 + .75 * (z - z2) / (z3 - z2) if z < z3 else 1.0)))
    re, rt = .031, .0125; O = tobera(rt, re, .072, .003, "hollin", "grafito", lados=36, p=1.2, n=6, ext=[(re + .003, 0), (re + .0045, .001), (re + .0045, .010), (.040, .013)])
    O += [rev([(.038, .013), (.046, .011), (R - .0008, .011), (R, .012), (R, .060), (R - .001, .0612), (rc, .062)], "aluminio_negro", 48, 0, 30), clavos(aro(R, .040, 12, .1), .0030, .0012, "acero", "allen", otro="laton", cada=[3], falta=[8]), clavos(aro(.0435, .0115, 6, .2, "-Z"), .0022, .0012, "acero", "hex")]
    O += [rev([(rc, .062), (rc, .098)], "titanio_quemado", 48, zf), rev([(rc, z) for z in (.098, .2, .45, z1 - .004)], "aluminio_cepillado", 48, zf)]
    for z in (.20, .46): O.append(rev([(rc, z - .010), (rc + .0012, z - .009), (rc + .0012, z + .009), (rc, z + .010)], "aluminio_negro", 48, zf(z), 25))
    # mamparo del inyector con conexiones
    O += [rev([(rc, z1 - .004), (R - .001, z1 - .002), (R, z1), (R, z1 + .030), (R - .003, z1 + .033), (R - .003, z2 - .033), (R, z2 - .030), (R, z2), (R - .001, z2 + .002), (rc, z2 + .004)], "aluminio_oro", 48, .25, 30), clavos(aro(R, z1 + .015, 12, .3, zn=.25) + aro(R, z2 - .015, 12, .3, zn=.25), .0030, .0012, "acero", "allen", otro="laton", cada=[5, 16], falta=[19])]
    g = [(3.9, 1.18, .05, .0016)]; O.append(abollar(rev([(rc, z) for z in filas(z2 + .004, z3 - .004, g, (.80, 1.5))], "librea", 48, zf, 50), g)); O += [costura(rc, 4.6, z2 + .006, z3 - .006, "librea", .005, .0008, zf, 2), rev([(rc, z3 - .004), (R - .001, z3 - .002), (R, z3), (R, L - .0008), (R - .0008, L), (R * .80, L), (R * .78, L - .010), (0, L - .010)], "aluminio_negro", 48, 1, 30), clavos(aro(R, mezcla(z3, L, .5), 12, .3, zn=1), .0030, .0012, "acero", "allen", otro="titanio_quemado", cada=[7]), Zc(anilla(L - .010, .0028, "acero", 1, 1, .0085), 1)]
    # linea de llenado, venteo, manometro, valvula electrica
    a = 1.55; c, s = math.cos(a), math.sin(a); X = lambda r, z, d=0.0: V3((r * c - d * s, r * s + d * c, z))
    O += [tubo("li", [X(R - .004, z1 + .050), X(R + .013, z1 + .050), X(R + .013, .150), X(R + .013, .095), X(R - .002, .095)], .0042, "cobre", 10, .010, zonas=[.25, .25, zf(.15), zf(.095), zf(.095)]), Zc(hacia(torno("tu", [(.0075, 0), (.0075, .008), (.0058, .009), (.0058, .013)], "laton", 6, zonas=[0] * 4, tapa=(True, True), suave=20), X(R - .001, z1 + .050), X(1, 0) - X(0, 0)), .25)]
    O += [abrazadera(X(R + .013, 0).x, X(R + .013, 0).y, z, .0044, "acero", .009, .0010, zf(z), .012, 12) for z in (.24, .40, .54)]
    a = -.55; c, s = math.cos(a), math.sin(a); O += [Zc(rad(caja("so", (.022, .026, .030), "plastico_negro", (.010, 0, 0), .003, 2), a, R - .002, z1 + .056), .25), Zc(rad(clavos([(V3((.021, 0, 0)), V3((1, 0, 0)))], .0055, .004, "laton", "hex"), a, R - .002, z1 + .056), .25), Zc(tubo("ca", [X(R + .014, z1 + .070), X(R + .018, z1 + .095), X(R + .006, z1 + .120, .01), X(R - .001, z2 + .030, .015)], .0018, "plastico_rojo", 6, .008), .25), Zc(tubo("ca", [X(R + .014, z1 + .070, .005), X(R + .019, z1 + .090, .008), X(R + .006, z1 + .114, .016), X(R - .001, z2 + .026, .021)], .0018, "plastico_negro", 6, .008), .25)]
    man = [rev([(0, 0), (.0125, 0), (.0132, .0008), (.0132, .0075), (.0125, .0084), (.0116, .0084), (.0116, .0070)], "laton", 24, suave=30), rev([(.0116, .0070), (0, .0070)], "plastico_blanco", 24), rev([(.0116, .0080), (0, .0082)], "vidrio", 20), caja("ag", (.0010, .0105, .0004), "plastico_rojo", (.0012, .0022, .0074), 0, rot=(0, 0, -.7)), caja("ar", (.0014, .0035, .0003), "plastico_verde", (.0055, .0065, .0072), 0, rot=(0, 0, .7))]
    pp = X(R + .004, z3 - .035); nn = X(1, 0) - X(0, 0); hacia(man, pp, nn); Zc(man, zf(z3 - .035)); O += man + [Zc(hacia(rev([(.004, -.006), (.004, 0)], "laton", 10), pp, nn), zf(z3 - .035))]
    a = 2.9; c, s = math.cos(a), math.sin(a); O += [Zc(tubo("ve", [X(R - .004, z3 + .030), X(R + .010, z3 + .030), X(R + .010, z3 - .010), X(R + .016, z3 - .022)], .0030, "acero", 8, .007), 1)]
    O += [cal("n2o", rc, .72, 1.30, .042, 0, zf(1.30)), cal("alta_presion", rc, .72, .985, .032, 0, zf(.985)), cal("gas_comprimido", rc, .72, 1.12, .058, 0, zf(1.12)), cal("placa_motor", rc, .72, .335, .036, 0, zf(.335)), cal("hollin_0", rc, 2.2, .16, .09, 0, zf(.16)), cal("aprobado", rc, 2.3, 1.42, .020, .1, zf(1.42)), cal("oxido_chorreado_1", R, 1.7, z1 - .035, .06, 0, .2)]
    O += [cinta(rc, 5.2, .86, .075, .040, "cinta_plata", .0005, zf(.86), .15, nu=8, sem=5), rev([(rc + .0002, 1.045), (rc + .0011, 1.046), (rc + .0011, 1.058), (rc + .0002, 1.059)], "acero", 48, zf(1.05), 25), Zc(rad(caja("bu", (.007, .018, .013), "acero_oscuro", (.0035, 0, 0), .001, 1), 5.0, rc, 1.052), zf(1.05))]
    return pz(id, O, [("fuego", (0, 0, 0), None, 2 * re)], ao=.05)

@pieza("bahia_avionica")
def bahia_avionica(id):
    D, L = medidas(id); R = D / 2; e = .0022; b0, b1 = .098, .152; zf = lambda z: 0 if z < .035 else (.5 * (z - .035) / (b0 - .035) if z < b0 else (.5 if z < b1 else (.5 + .5 * (z - b1) / (L - .035 - b1) if z < L - .035 else 1.0)))
    O = [rev([(R - e, .0), (R - .0005, 0), (R, .0005), (R, .035), (R, b0 - .0006), (R - .0008, b0), (R - .0008, b0 + .0006)], "librea", 48, zf, 30), rev([(R - .0008, b0 + .0006), (R, b0 + .0012), (R, b1 - .0012), (R - .0008, b1 - .0006)], "librea", 48, .5, 30), rev([(R - .0008, b1 - .0006), (R - .0008, b1), (R, b1 + .0006), (R, L - .035), (R, L - .0005), (R - .0005, L), (R - e, L)], "librea", 48, zf, 30), rev([(R - e, L), (R - e, 0)], "fibra_vidrio_verde", 48, zf)]; masc(O[1])
    O += [clavos(aro(R, .016, 6, .52, zn=0) + aro(R, L - .016, 6, .52, zn=1), .0042, .0015, "plastico_negro", "rem", otro="plastico_blanco", cada=[3, 7], falta=[10], lados=10), clavos(aro(R, .125, 4, 2.0, zn=.5), .0021, .0002, "hollin", "tapa")]
    # ventana con la electronica a la vista
    a = .72; za_ = .125; O += [chapa(R, a, za_, .058, .040, .0010, "aluminio_cepillado", .006, 8, 1, .5), chapa(R, a, za_, .047, .030, .0013, "circuito", .004, 6, 1, .5), chapa(R, a, za_, .047, .030, .0021, "vidrio", .004, 6, 1, .5), clavos(contorno(R, a, za_, .0525, .0345, 3, 2, 0, .5, .0010), .0014, .0008, "acero", "allen", otro="laton", cada=[2])]
    P = lambda s, t, off: _punto(R, a, s, za_ + t, off); O += [clavos([(*P(-.016, .008, .0013), .5)], .0014, .0010, "led_verde", "rem", lados=8), clavos([(*P(-.010, .008, .0013), .5)], .0014, .0010, "led_rojo", "rem", lados=8), Zc(chapa(R, a, za_ - .004, .010, .010, .0017, "plastico_negro", .001, 2, 1, .5), .5), Zc(chapa(R, a + .28, za_ - .003, .007, .012, .0017, "plastico_azul", .001, 2, 1, .5), .5)]
    # interruptores de llave y pasador con banderin
    for q, m in ((2.05, "led_verde"), (2.45, "led_ambar")):
        s = [rev([(.0, .0), (.0088, 0), (.0088, .0012), (.0080, .0020), (.0062, .0020), (.0062, .0030), (.0056, .0036), (0, .0036)], "laton", 24, suave=30), caja("ra", (.0012, .0070, .0004), "hollin", (0, 0, .0037), 0)]; Zc(rad(acostar(s), q, R - .0002, .125), .5); O += s + [clavos([(*_punto(R, q, 0, .1415, 0), .5)], .0016, .0012, m, "rem", lados=8)]
    O += cinta_retirar(_punto(R, 1.55, 0, .140)[0], _punto(R, 1.55, 0, .140)[1], .070, .5, 2)
    # mamparos con cargas de eyeccion, borneras y cancamos en ambas puntas
    for z, s, zc in ((.010, -1, 0), (L - .010, 1, 1)):
        p = [(0, z), (R - e, z)] if s < 0 else [(R - e, z), (0, z)]; O += [rev(p, "fibra_vidrio_verde", 40, zc), Zc(anilla(z, .0024, "acero", s, zc, .0075), zc), clavos([(V3((x, y, z)), V3((0, 0, s))) for x, y in ((.0, .030), (.0, -.030))], .0042, .0040, "acero", "hex", zc, otro="laton", cada=[0])]
        for i, (x, y) in enumerate(((.026, .013), (-.026, -.013))): c = rev([(.0082, 0), (.0082, .0105), (.0074, .0115), (0, .0115)], "plastico_blanco" if i else "plastico_rojo", 18, suave=30); hacia(c, V3((x, y, z)), V3((0, 0, s))); O.append(Zc(c, zc))
        q = [caja("bo", (.011, .020, .0085), "plastico_azul", (.024, -.016, z + s * .0042), .0008, 1), tubo("w", [(.024, -.012, z + s * .008), (.020, -.004, z + s * .012), (.024, .010, z + s * .0125), (.026, .013, z + s * .0112)], .0010, "plastico_rojo", 5, .004), tubo("w", [(.024, -.020, z + s * .008), (.004, -.026, z + s * .012), (-.018, -.020, z + s * .0125), (-.026, -.013, z + s * .0112)], .0010, "plastico_negro", 5, .004)]; O += Zc(q, zc)
    O += [cal("explosivo", R, .72, .055, .030, 0, zf(.055)), cal("serie_9", R, .72, .200, .0125, 0, zf(.2)), cal("inspeccion", R, 3.3, .126, .022, .06, .5), cal("alto_voltaje", R, 4.2, .125, .030, 0, .5), cal("rasponazo_0", R, 5.2, .06, .022, .3, zf(.06)), chapa(R, 5.0, .200, .045, .034, .0009, "imprimacion", .005, 6, 1, zf(.2)), clavos(contorno(R, 5.0, .200, .036, .025, 2, 2, 0, zf(.2), .0009), .0016, .0009, "acero", "allen", otro="laton", cada=[1], falta=[2])]
    return pz(id, O, ao=.04)

def _tramo_paracaidas(id, golpes, m="librea"):
    D, L = medidas(id); R = D / 2; e = .0022; zf = lambda z: min(1, max(0, z / L)); zs = filas(.0005, L - .0005, golpes, (.02, L - .02), 7); w = rev([(R - .0005, 0)] + [(R, z) for z in zs] + [(R - .0005, L), (R - e, L)], m, 48, zf, 40)
    if golpes: abollar(w, golpes)
    return D, L, R, e, zf, [w, rev([(R - e, L), (R - e, .012)], "fibra_vidrio_verde", 48, zf), rev([(0, .012), (R - e, .012)], "fibra_vidrio_verde", 40, 0), rev([(R - e, .012), (R - e, 0), (R - .0005, 0)], "fibra_vidrio_verde", 48, 0, 30)]
def eslabon(p, r, R, n, m="acero", zn=1.0):
    """Eslabon rapido: ovalo con tuerca."""
    P = [(R * math.cos(t), R * 1.9 * math.sin(t) if abs(math.sin(t)) < .8 else R * (1.1 * math.copysign(1, math.sin(t)) + .8 * math.sin(t)), 0) for t in lin(0, TAU, 17)[:-1]]; o = unir([tubo("es", P, r, m, 7, cerrado=True), mover(torno("tu", [(r * 1.7, -R * .55), (r * 1.7, R * .55)], "laton", 6, tapa=(True, True), zonas=[0, 0], suave=20), (R, 0, 0), (pi / 2, 0, 0))]); return Zc(hacia(o, V3(p), V3(n)), zn)
@pieza("paracaidas_piloto_hp")
def paracaidas_piloto_hp(id):
    D, L, R, e, zf, O = _tramo_paracaidas(id, [(2.6, .07, .030, .0014)]); r = R - e
    O += [Zf(bolsa_plegada(r - .0012, .030, L + .016, "nylon_naranja", 31, 44, 8), zf), Zc(rev([(0, .020), (r, .020), (r, .034), (0, .034)][1:3], "tela_naranja", 40), .1)]
    # protector ignifugo, cinta de kevlar plegada y eslabon
    F = [[((r - .002) * math.cos(a) * k, (r - .002) * math.sin(a) * k, z + .003 * math.sin(a * 5)) for a in lin(2.4, 4.6, 12)] for k, z in ((1, L - .020), (1, L + .004), (.86, L + .016), (.55, L + .021))]; O += [Zc(sup(F, "nylon_rojo", suave=80), 1), Zc(sup([[(x * .97, y * .97, z - .001) for x, y, z in f] for f in F], "nylon_rojo", suave=80, alreves=True), 1)]
    for i in range(4): x0 = -.012 + i * .0085; O.append(Zc(tubo("kv", [(x0, -.026, L + .012), (x0 + .001, -.028, L + .021), (x0, .004, L + .024 + .001 * i), (x0 + .002, .010, L + .017)], .0022, "kevlar", 5, .006), 1))
    O += [eslabon((.020, .012, L + .024), .0021, .0070, (.2, .1, 1)), clavos(aro(R, L - .012, 3, .9, zn=1), .0016, .0010, "plastico_blanco", "rem", lados=8, otro="laton", cada=[2]), clavos(aro(R, .012, 4, .4, zn=0), .0032, .0014, "acero", "allen", otro="laton", cada=[1], falta=[2])]
    O += [cal("flecha_roja", R, .72, .104, .026, pi / 2, zf(.104)), cal("serie_4", R, .72, .046, .0135, 0, zf(.046)), cal("fragil", R, 2.1, .080, .020, .03, zf(.08)), cinta(R, 4.7, .085, .060, .034, "cinta_plata", .0005, zf(.085), .1, nu=8, sem=2), cal("rasponazo_2", R, 1.4, .040, .022, .4, zf(.04)), parche(R, 5.7, .060, .044, .036, .0010, "aluminio", .0014, 4, 3, zf(.06), 0, "acero", otro="laton", cada=[2])]
    return pz(id, O, ao=.04)
@pieza("paracaidas_principal_hp")
def paracaidas_principal_hp(id):
    D, L, R, e, zf, O = _tramo_paracaidas(id, [(2.4, .20, .040, .0016), (4.0, .09, .034, .0013)]); r = R - e
    b = bolsa_plegada(r - .0012, .05, L + .010, "nylon_azul", 77, 48, 10); O += [Zf(b, zf), Zf(bolsa_plegada(r * .66, L - .010, L + .024, "nylon_blanco", 13, 36, 9), zf)]
    # bolsa de despliegue con solapa y lineas plegadas en zigzag con banditas
    for i in range(5):
        y = -.022 + i * .011; O.append(Zc(tubo("ln", [(-.020, y, L + .022), (-.024, y + .002, L + .027), (.018, y + .003, L + .0285), (.023, y + .005, L + .024)], .0017, "cuerda", 5, .005), 1))
    for x in (-.012, .010): O.append(Zc(tubo("el", [(x, -.027, L + .018), (x, -.026, L + .030), (x, .028, L + .031), (x, .030, L + .019)], .0011, "goma_roja", 5, .005), 1))
    O += [Zc(tubo("kv", [(.034, .010, L - .006), (.036, .012, L + .010), (.022, .030, L + .017), (-.002, .038, L + .014), (-.026, .028, L + .012), (-.036, .008, L + .006), (-.038, -.002, L - .010)], .0030, "kevlar", 6, .010), 1), eslabon((.028, .020, L + .020), .0024, .0080, (.1, -.2, 1))]
    O += [clavos(aro(R, L - .014, 3, .9, zn=1), .0016, .0010, "plastico_blanco", "rem", lados=8, otro="laton", cada=[1]), clavos(aro(R, .014, 6, .4, zn=0), .0034, .0014, "acero", "allen", otro="laton", cada=[1], falta=[4]), clavos(aro(R, .245, 3, .2, zn=zf(.245)), .0026, .00015, "hollin", "tapa")]
    O += [cal("este_lado_arriba", R, .72, .225, .028, 0, zf(.225)), cal("flecha", R, .72, .160, .040, pi / 2, zf(.16)), cal("serie_7", R, .72, .075, .0170, 0, zf(.075)), cal("inspeccion", R, 2.3, .115, .026, -.06, zf(.115)), cal("saltado_0", R, 1.5, .06, .05, 0, zf(.06)), chapa(R, 5.0, .200, .066, .080, .0007, "pintura_vieja", .008, 8, 1, zf(.2), .05), cinta(R, 3.5, .245, .05, .024, "cinta_aislante", .0004, zf(.245), -.1, nu=6)]
    return pz(id, O, ao=.05)
@pieza("radiofaro_gps")
def radiofaro_gps(id):
    D, L = medidas(id); a = .0285; h = .070; z0 = -L / 2; zc = z0 + h / 2; O = [caja("ba", (.0024, a, h), "plastico_naranja", (.0008, 0, zc), .0008, 2), caja("pc", (.0014, a - .005, h - .012), "circuito", (.0125, 0, zc), 0), caja("li", (.0078, a - .008, h * .50), "mli_plata", (.0066, 0, zc - .010), .0014, 2)]
    O += [clavos([(V3((.0018, y, zc + z)), V3((1, 0, 0))) for y in (-.0100, .0100) for z in (-.0265, .0265)], .0017, .0110, "laton", "tapa"), clavos([(V3((.0132, y, zc + z)), V3((1, 0, 0))) for y in (-.0100, .0100) for z in (-.0265, .0265)], .0020, .0011, "acero", "allen", otro="laton", cada=[2])]
    # antena GPS ceramica, radio blindada, conector y latigo helicoidal
    O += [caja("ce", (.0042, .0150, .0150), "pintura_crema", (.0153, 0, zc + .016), .0004, 1), caja("pl", (.0002, .0105, .0105), "laton", (.0175, 0, zc + .016), 0), clavos([(V3((.0176, .001, zc + .0165)), V3((1, 0, 0)))], .0009, .0006, "acero", "rem"), caja("rf", (.0024, .0130, .0150), "acero", (.0144, 0, zc - .006), .0004, 1), caja("us", (.0032, .0088, .0056), "acero", (.0148, 0, zc - .0290), .0004, 1), caja("ic", (.0010, .0050, .0050), "plastico_negro", (.0137, -.0070, zc + .003), 0), clavos([(V3((.0133, .0080, zc + .0035)), V3((1, 0, 0)))], .0011, .0012, "led_azul", "rem", lados=8), clavos([(V3((.0133, .0080, zc - .0010)), V3((1, 0, 0)))], .0011, .0012, "led_verde", "rem", lados=8)]
    zt = z0 + h; ant = [torno("sm", [(.0036, 0), (.0036, .0060), (.0028, .0066), (.0028, .0085)], "laton", 6, zonas=[0] * 4, tapa=(True, True), suave=20), rev([(.0040, .0080), (.0042, .0090), (.0042, .0150), (.0034, .0170), (.0032, .0385), (.0026, .0405), (0, .0408)], "goma", 14, suave=40)]; mover(ant, (.0118, 0, zt - .0065)); O += ant
    for i in range(5): O.append(rev([(.0032, .021 + i * .0032), (.0037, .0222 + i * .0032), (.0032, .0234 + i * .0032)], "goma", 12, suave=80)); mover(O[-1], (.0118, 0, zt - .0065))
    # precintos, cables y etiqueta
    for z in (-.022, .0015): O += [tubo("pr", [(-.0006, -a / 2 - .0030, zc + z), (.0010, -a / 2 - .0008, zc + z), (.0098, -a / 2 + .0030, zc + z), (.0112, -a / 2 + .0050, zc + z)], .0009, "plastico_negro", 5, .002, seg=2), tubo("pr", [(-.0006, a / 2 + .0030, zc + z), (.0010, a / 2 + .0008, zc + z), (.0098, a / 2 - .0030, zc + z), (.0112, a / 2 - .0050, zc + z)], .0009, "plastico_negro", 5, .002, seg=2)]
    O += [tubo("w", [(.0066, -.004, zc + .009), (.0080, -.007, zc + .020), (.0110, -.0095, zc + .0215), (.0136, -.0090, zc + .0120)], .0007, "plastico_rojo", 5, .004), tubo("w", [(.0066, -.001, zc + .009), (.0082, -.004, zc + .021), (.0112, -.0075, zc + .0230), (.0136, -.0070, zc + .0110)], .0007, "plastico_negro", 5, .004), cinta(lambda z: 1, 0, 0, .001, .001)][:2]
    O += [calp("barras", (.0157, 0, zc - .006), (1, 0, 0), .0050), calp("serie_2", (.0020, 0, zc - .0325), (1, 0, 0), .0034)]
    return pz(id, O, ao=.012)
@pieza("frenos_aire")
def frenos_aire(id):
    D, L = medidas(id); R = D / 2; e = .0030; za_, zb_ = .034, .108; w = math.radians(27); zf = lambda z: 0 if z <= .008 else (.5 * (z - .008) / (za_ - .010 - .008) if z < za_ - .010 else (.5 if z <= zb_ + .010 else (.5 + .5 * (z - zb_ - .010) / (L - .008 - zb_ - .010) if z < L - .008 else 1.0)))
    V = [(TAU * k / 4 - w, TAU * k / 4 + w, za_, zb_) for k in range(4)]; O = pared_hueca(R, e, 0, L, V, "librea", "aluminio_negro", 48, zf, (.008, za_ - .010, zb_ + .010, L - .008))
    for z, s in ((0, 0), (L, 1)): O.append(rev([(R - e, z), (R, z)] if not s else [(R, z), (R - e, z)], "aluminio", 48, s)); O += [rev([(0, .016), (R - e, .016)] if not s else [(R - e, L - .012), (0, L - .012)], "aluminio_cepillado", 40, s), rev([(R - e, .0185), (0, .0185)] if not s else [(0, L - .0145), (R - e, L - .0145)], "aluminio_cepillado", 40, s)]
    # mecanismo: columna, plato central, servo y bielas
    O += Zc([rev([(.007, .016), (.007, L - .012)], "acero", 16), rev([(0, .058), (.021, .058), (.0225, .0595), (.0225, .0665), (.021, .068), (0, .068)], "aluminio_oro", 28, suave=30), caja("se", (.022, .012, .024), "plastico_negro", (.013, .020, .034), .0012, 1), caja("sv", (.012, .018, .020), "plastico_azul", (-.018, -.016, .030), .0012, 1), tubo("w", [(.013, .026, .046), (.004, .034, .055), (-.012, .034, .040), (-.018, -.006, .036)], .0011, "plastico_rojo", 5, .006)], .5)
    E = []
    for k in range(4):
        a = TAU * k / 4; c, s = math.cos(a), math.sin(a); O += Zc([viga("bi", (c * .018, s * .018, .063), (c * (R - .008), s * (R - .008), .081), .0050, .0026, "aluminio"), rad(tubo("ej", [(0, -math.sin(w) * R * .92, 0), (0, math.sin(w) * R * .92, 0)], .0013, "acero", 7), a, R * .855, zb_ - .0024)], .5); E.append((f"petalo{k}", (c * (R - .0032), s * (R - .0032), zb_ - .0014), Quaternion((0, 0, 1), a)))
        O += [clavos([(*_punto(R, a, d, zb_ + .007, 0), .5) for d in (-.018, 0, .018)], .0021, .0009, "acero", "allen", otro="laton", cada=[k % 3] if k % 2 else [], falta=[1] if k == 2 else []), chapa(R, a, zb_ + .007, .052, .010, .0007, "aluminio_cepillado", .002, 8, 1, .5)]
        O += [clavos([(*_punto(R, a, d, zb_ + .007, .0007), .5) for d in (-.0205, .0205)], .0019, .0009, "acero", "allen")]
    O += [clavos(aro(R, .0045, 8, .3, zn=0) + aro(R, L - .0055, 8, .3, zn=1), .0021, .0009, "acero", "allen", otro="laton", cada=[2, 13], falta=[5])]
    O += [cal("no_tocar", R, .785, .072, .0062, pi / 2, .5), cal("serie_9", R, .785 + pi, .070, .0075, pi / 2, .5), cal("precaucion", R, .785 + pi / 2, .071, .017, 0, .5), cal("negro_chorreado_1", R, .22, za_ - .016, .030, 0, .2), cal("saltado_1", R, 2.0, .018, .022, 0, .2), cal("rayas", R, 0, za_ - .0052, .0046, 0, .5), cal("rayas", R, pi / 2, za_ - .0052, .0046, 0, .5)]
    # petalo: cerrado, bisagra arriba en el origen; se abre girando -angulo sobre Y (el borde de abajo sale hacia +X)
    h = zb_ - za_; x0 = R - .0032; w2 = w - .012; P = []; Q = []; n = 10
    for z in (-h + .0016, -h + .0030, -h * .5, -.0022, -.0004): k = .0008 if z < -h + .002 else 0; P.append([((R - k) * math.cos(a) - x0, (R - k) * math.sin(a), z) for a in lin(-w2, w2, n + 1)]); Q.append([((R - e + .0004) * math.cos(a) - x0, (R - e + .0004) * math.sin(a), z) for a in lin(-w2, w2, n + 1)])
    T = [sup(P, "librea", suave=40), sup(Q, "aluminio", suave=40, alreves=True), sup([Q[0], P[0]], "aluminio"), sup([P[-1], Q[-1]], "aluminio"), sup([[q[0], p[0]] for p, q in zip(P, Q)], "aluminio"), sup([[p[-1], q[-1]] for p, q in zip(P, Q)], "aluminio")]
    for y in (-.013, 0, .013): T.append(caja("ne", (.0032, .0016, h * .78), "aluminio", (-.0014 - (R - math.sqrt(R * R - y * y)), y, -h * .52), 0))
    T += [caja("or", (.0075, .0042, .0100), "aluminio_oro", (-.0055, 0, -.0290), .0008, 1), tubo("ej", [(-.0042, -math.sin(w2) * R * .88, -.0012), (-.0042, math.sin(w2) * R * .88, -.0012)], .0014, "acero", 7), clavos([(V3((R * math.cos(a) - x0, R * math.sin(a), z)), V3((math.cos(a), math.sin(a), 0))) for a in (-.28, .28) for z in (-.012, -h * .78)], .0015, .0005, "acero", "rem", lados=8, otro="laton", cada=[3])]
    c1 = cal("num_0", R, 0, -.040, .026); c2 = cal("rasponazo_1", R, .08, -.056, .014, .8); mover([c1, c2], (-x0, 0, 0)); T += [c1, c2]
    return [pz(id, O, E, ao=.04, extra=dict(zonas={f"petalo{k}": .5 for k in range(4)})), sub(id + "__petalo", T, ao=.012)]
@pieza("separador_hp")
def separador_hp(id):
    D, L = medidas(id); R = D / 2; e = .0022; m = L * .5; zf = lambda z: 0 if z < .012 else (.5 * (z - .012) / (m - .018 - .012) if z < m - .018 else (.5 if z <= m + .018 else (.5 + .5 * (z - m - .018) / (L - .012 - m - .018) if z < L - .012 else 1)))
    O = [rev([(R - e, 0), (R - .0005, 0), (R, .0005), (R, .012), (R, m - .0175), (R - .0006, m - .0168), (R - .0006, m - .0160)], "librea", 48, zf, 30), rev([(R - .0006, m - .0160), (R, m - .0152), (R, m - .0014), (R - .0012, m - .0010), (R - .0012, m + .0010), (R, m + .0014), (R, m + .0152), (R - .0006, m + .0160)], ["aluminio_cepillado"] * 2 + ["aluminio_cepillado", "goma_roja", "aluminio_cepillado"] + ["aluminio_cepillado"] * 2, 48, .5, 30), rev([(R - .0006, m + .0160), (R - .0006, m + .0168), (R, m + .0175), (R, L - .012), (R, L - .0005), (R - .0005, L), (R - e, L)], "librea", 48, zf, 30), rev([(R - e, L), (R - e, 0)], "fibra_vidrio_verde", 48, zf)]
    O += [clavos(aro(R, m + .0080, 6, .3, zn=.5), .0019, .0014, "plastico_blanco", "rem", lados=8, otro="laton", cada=[4]), clavos(aro(R, m - .0082, 12, .1, zn=.5), .0024, .0011, "acero", "allen", otro="titanio_quemado", cada=[3], falta=[7]), clavos(aro(R, .0062, 6, .4, zn=0) + aro(R, L - .0062, 6, .4, zn=1), .0030, .0013, "acero", "allen", otro="laton", cada=[2, 9])]
    for z, s, zc in ((.0085, -1, 0), (L - .0085, 1, 1)):  # mamparos con cargas de polvora
        O.append(rev([(0, z), (R - e, z)] if s < 0 else [(R - e, z), (0, z)], "aluminio", 40, zc)); O.append(Zc(anilla(z, .0023, "acero", s, zc, .0072), zc))
        for i, (x, y) in enumerate(((.027, .010), (-.027, -.010))): c = [rev([(.0098, 0), (.0098, .0065), (.0088, .0075), (.0088, .0060), (0, .0060)], "laton", 20, suave=30), rev([(.0086, .0062), (0, .0066)], "cinta_plata", 18)]; hacia(c, V3((x, y, z)), V3((0, 0, s))); O += Zc(c, zc)
        O += Zc([caja("bo", (.0110, .0190, .0075), "plastico_verde", (.004, -.028, z + s * .0036), .0008, 1), tubo("w", [(.004, -.024, z + s * .007), (.014, -.016, z + s * .009), (.026, -.002, z + s * .0085), (.027, .008, z + s * .0065)], .0010, "plastico_amarillo", 5, .004), tubo("w", [(.002, -.024, z + s * .007), (-.010, -.022, z + s * .009), (-.024, -.018, z + s * .0085), (-.027, -.011, z + s * .0065)], .0010, "plastico_rojo", 5, .004)], zc)
    O += [cal("explosivo", R, .72, .0195, .0190, 0, zf(.0195)), cal("explosivo", R, .72 + pi, .0195, .0190, 0, zf(.0195)), cal("rayas_ancho", R, 1.62, L - .021, .0150, 0, zf(L - .021)), cal("flecha", R, .72, L - .0215, .0150, pi / 2, zf(L - .0215)), cal("quemadura_1", R, 2.75, m, .030, 0, .5), cal("hollin_0", R, 4.6, m + .012, .032, 0, .5), chapa(R, 5.5, .0205, .030, .0135, .0008, "imprimacion", .002, 4, 1, zf(.02)), clavos(contorno(R, 5.5, .0205, .024, .0085, 2, 2, 0, zf(.02), .0008), .0013, .0007, "acero", "allen", falta=[1])]
    O += cinta_retirar(_punto(R, 1.30, 0, m)[0], _punto(R, 1.30, 0, m)[1], .052, .5, 5)
    return pz(id, O, ao=.04)
@pieza("boton_riel")
def boton_riel(id):
    r = .0056; O = [chapa(lambda z: .051, 0, 0, .0118, .0196, .0016, "aluminio", .0040, 6, 1, 0)]; mover(O[0], (-.051, 0, 0)); b = rev([(.0052, .0010), (r, .0014), (r, .0036), (.0034, .0044), (.0032, .0062), (.0034, .0076), (r, .0084), (r, .0108), (.0052, .0114), (.0036, .0114), (.0036, .0098)], "plastico_blanco", 28, suave=30); O.append(acostar(b))
    O += [acostar(rev([(.0036, .0098), (0, .0098)], "plastico_blanco", 20)), clavos([(V3((.0098, 0, 0)), V3((1, 0, 0)))], .0031, .0019, "acero", "allen", lados=12), clavos([(V3((.0016, 0, z)), V3((1, 0, 0))) for z in (-.0078, .0078)], .0011, .0006, "acero", "rem", lados=8, otro="laton", cada=[1]), calp("rasponazo_0", (.0114, 0, .0044), (1, 0, 0), .0016, .3)]
    return pz(id, O, ao=.006)
@pieza("camara_externa")
def camara_externa(id):
    D, L = medidas(id); n = 14; F = []; W = D / 2  # carenado en gota: punta arriba, lente abajo
    for z, w, h in ((.070, .0010, .0010), (.0675, .0040, .0052), (.060, .0078, .0105), (.045, .0120, .0165), (.022, .0154, .0208), (-.005, .0168, .0228), (-.030, .0168, .0230), (-.0445, .0164, .0226), (-.0465, .0156, .0216)): F.append([(-.0012 + (h + .0012) * math.sin(t) ** .85, -w * math.copysign(abs(math.cos(t)) ** .85, math.cos(t)), z) for t in lin(0, pi, n + 1)])
    F = F[::-1]; O = [sup(F, "librea", suave=50)]; c = F[0]; O.append(obj("cu", [V3(p) for p in c], [tuple(range(len(c)))[::-1]], "plastico_negro")); O[-1].data.polygons[0].normal.z > 0 and O[-1].data.flip_normals()
    b = [(-.0024 + .0046, y * W * 1.0, z) for y, z in ()]; base = placa("ba", [(-W, -.058), (-W * .7, -.066), (W * .7, -.066), (W, -.058), (W, .040), (W * .45, L / 2), (-W * .45, L / 2), (-W, .040)], .0016, "librea", "XY"); base.data.transform(Matrix(((0, 0, 1, .0002), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); base.data.update(); caja_uv(base); O.append(base)
    O += [clavos([(V3((.0010, y, z)), V3((1, 0, 0))) for y, z in ((-.0145, -.058), (.0145, -.058), (-.0150, .030), (.0150, .030), (0, .0660))], .0021, .0010, "acero", "allen", otro="laton", cada=[1], falta=[3])]
    # objetivo: mira hacia abajo y un poco hacia afuera
    d = V3((.42, 0, -.91)).normalized(); l = [rev([(.0092, -.006), (.0092, .0040), (.0086, .0050), (.0074, .0050), (.0066, .0030)], ["aluminio_negro", "aluminio_negro", "aluminio", "plastico_negro"], 28, suave=30), rev([(.0066, .0030), (.0045, .0040), (.0022, .0045), (0, .0046)], "vidrio_oscuro", 24, suave=80), rev([(.0094, .0004), (.0100, .0008), (.0100, .0022), (.0094, .0026)], "goma_roja", 28, suave=30)]; hacia(l, V3((.0112, 0, -.0470)), d); O += l
    O += [chapa(lambda z: .0230, 0, -.018, .0150, .0100, .0006, "plastico_negro", .002, 4, 1), clavos([(V3((.0236, .0040, -.018)), V3((1, 0, 0)))], .0010, .0006, "led_rojo", "rem", lados=8), calp("no_tocar", (.0231, 0, -.0305), (1, 0, 0), .0036, pegar=True), calp("saltado_0", (.0215, .004, .010), (1, 0, .18), .016, .3, pegar=True), cinta(lambda z: .0168 + 0 * z, 0, 0, .001, .001)][:4]
    # cinta en la junta y cable que entra al fuselaje
    F = [[(x, y, z) for x, y in ((.0010, -W * 1.02), (.0044, -.0162), (.0100, -.0163))] for z in (-.020, .004)]; O += [sup(F, "cinta_plata", suave=60, alreves=False), tubo("ca", [(.0040, -.010, -.0460), (.0045, -.011, -.0560), (.0022, -.010, -.0640), (-.0010, -.0100, -.0660)], .0013, "goma", 6, .004), calp("serie_3", (.0012, 0, -.0605), (1, 0, 0), .0036)]
    return pz(id, O, [("lente", tuple(V3((.0112, 0, -.0470)) + d * .005), qdir(d))], ao=.015)

# =============================================================== COHETES SOLIDOS
@pieza("acelerador_delgado")
def acelerador_delgado(id):
    D, L = medidas(id); R = D / 2; b0, b1 = 1.30, L - .95; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); g = [(5.2, 5.9, .42, .012), (1.9, 12.6, .38, .010)]
    O, rf, xf = tobera_solida(.19, .56, 1.02, .040, 48, "carbono_mate", "grafito", "carbono_mate", aros=((.10, .05, .022), (.55, .06, .030)), rc=.46)
    # faldon trasero, pared, junta de fabrica y faldon delantero
    O += [rev([(R - .035, .50), (R - .012, .50), (R, .512), (R, .600), (R - .010, .606), (R - .010, .618), (R, .624), (R, b0 - .010), (R - .008, b0)], ["aluminio", "aluminio", "aluminio", "librea", "librea", "librea", "librea", "librea"], 64, 0, 30), rev([(R - .035, 1.16), (R - .035, .50)], "imprimacion", 64, 0), domo(R - .035, 1.16, .30, "corcho", 48, 7, 0, .36, True), rev([(.36, .9), (.36, 1.02)][::-1], "corcho", 40, 0)]
    O += [abollar(rev([(R - .008, b0), (R, b0 + .010)] + [(R, z) for z in filas(b0 + .02, b1 - .02, g, (b0 + .4, 5, 9, 13, b1 - .4), 9)] + [(R, b1 - .010), (R - .008, b1)], "librea", 64, zf, 50), g)]
    for t in (.34, .67): z = mezcla(b0, b1, t); O += [rev([(R - .002, z - .075), (R + .011, z - .062), (R + .011, z + .062), (R - .002, z + .075)], "librea", 64, zf(z), 25), rev([(R + .009, z - .016), (R + .0145, z - .013), (R + .0145, z + .013), (R + .009, z + .016)], "acero", 64, zf(z), 25), clavos(aro(R + .011, z - .038, 44, .02, zn=zf(z)), .011, .004, "acero_oscuro", "tapa", otro="laton", cada=[7, 30], falta=[19])]
    O += [rev([(R - .008, b1), (R, b1 + .010), (R, L - .090), (R - .008, L - .086), (R - .008, L - .076), (R, L - .072), (R, L - .012), (R - .012, L)], "librea", 64, 1, 30)] + tope(R - .012, L, .030, .62, .30, "aluminio", "imprimacion", "corcho", 64, 1, 24, bul=36) + ignitor(L - .62 + .30, .105, 1)
    O += [clavos(aro(R, b1 + .055, 40, .04, zn=1) + aro(R, L - .042, 40, .04, zn=1), .0085, .005, "aluminio", "rem", otro="laton", cada=[9, 52], falta=[31]), clavos(aro(R, .555, 40, .04, zn=0) + aro(R, b0 - .055, 40, .0, zn=0), .0085, .005, "aluminio", "rem", otro="acero", cada=[12, 60], falta=[25])]
    # bandeja de cables, tapas, herrajes de amarre al nucleo
    O += canaleta(R, 1.62, b0 + .10, b1 - .06, .22, .085, "librea", zf, 1.25) + [Zc(chapa(R, 1.62, .92, .30, .42, .055, "librea", .05, 6, 1), 0), clavos(contorno(R, 1.62, .92, .24, .36, 3, 4, 0, 0, .055), .010, .006, "acero", "hex", otro="laton", cada=[2]), Zc(chapa(R, 1.62, b1 + .32, .30, .44, .055, "librea", .05, 6, 1), 1), clavos(contorno(R, 1.62, b1 + .32, .24, .38, 3, 4, 0, 1, .055), .010, .006, "acero", "hex", falta=[5])]
    for z, zc in ((.98, 0), (b1 + .42, 1)):
        for da in (-.34, .34): O += [Zc(chapa(R, pi + da, z, .20, .30, .018, "aluminio", .03, 4, 1), zc), rad([caja("he", (.075, .050, .15), "acero", (.030, 0, 0), .010, 1), tubo("pa", [(.045, -.055, 0), (.045, .055, 0)], .020, "acero_oscuro", 10)], pi + da, R, z, zc), clavos(contorno(R, pi + da, z, .14, .24, 2, 3, 0, zc, .018), .012, .009, "acero", "hex", otro="laton", cada=[1])]
    O += tapa_registro(R, .15, b1 + .40, .34, .26, .010, "pintura_vieja", .008, 5, 4, 1) + [parche(R, 5.0, 5.95, .52, .38, .006, "aluminio", .0085, 8, 6, zf(5.95), .03, falta=[4], otro="laton", cada=[11]), chapa(R, .25, 9.6, .62, .48, .0025, "imprimacion", .06, 6, 1, zf(9.6)), cordon(R, 3.4, "librea", .030, .004, zf, 64), cordon(R, 13.4, "librea", .030, .004, zf, 64), chapa(R, 2.6, 3.42, .40, .16, .004, "pintura_vieja", .03, 5, 1, zf(3.4))]
    O += [cal("explosivo", R, .72, 2.55, .36, 0, zf(2.55)), cal("placa_motor", R, .66, b1 + .46, .20, 0, 1), cal("serie_6", R, .72, 12.0, .16, 0, zf(12)), cal("inflamable", R, 5.35, 2.5, .34, 0, zf(2.5)), cal("izar", R, .95, b1 + .22, .15, 0, 1), cal("hollin_0", R, .95, .82, .55, 0, 0), cal("negro_chorreado_0", R, .35, 6.4, .9, 0, zf(6.4)), cal("saltado_0", R, 1.1, 4.1, .4, 0, zf(4.1)), cal("rayas", R + .0005, 2.7, .665, .075, 0, 0)]
    return pz(id, O, [("fuego", (0, 0, 0), None, 1.12)], ao=.55)

@pieza("acelerador_monolitico")
def acelerador_monolitico(id):
    D, L = medidas(id); R = D / 2; b0, b1 = 2.25, L - 1.75; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); p0, p1 = 3.45, 8.55; g = [(5.0, 6.2, .55, .016)]
    # faldon trasero corto: termina en zs y deja a la vista la tobera, sus pistones y la manta termica
    zs = 1.16
    O = [rev([(R - .055, zs), (R - .018, zs), (R, zs + .018), (R, zs + .15), (R - .014, zs + .16), (R - .014, zs + .176), (R, zs + .186), (R, b0 - .10), (R + .010, b0 - .09), (R + .010, b0 - .02), (R, b0)], ["aluminio", "aluminio", "aluminio"] + ["librea"] * 7, 64, 0, 30), rev([(R - .055, 1.95), (R - .055, zs)], "imprimacion", 64, 0), rev([(1.16, 1.50), (1.25, 1.42), (1.42, 1.44), (1.56, 1.56), (R - .055, 1.60)], "manta", 48, 0, 60), rev([(1.16, 1.62), (1.16, 1.50)], "manta", 48, 0), rev([(.45, 1.80), (.95, 1.74), (1.35, 1.80)], "carbono_mate", 48, 0, 60)]
    for i in range(32): a = TAU * i / 32; O.append(rad(caja("ne", (.05, .03, .38), "imprimacion", (0, 0, 0), 0), a, R - .075, zs + .23, 0))
    # vaina bobinada: carbono a la vista en las puntas, pintura en el medio
    O += [rev([(R, b0), (R, 2.7), (R, 3.1), (R, p0)], "carbono", 64, zf, 50), abollar(rev([(R - .001, p0), (R + .002, p0 + .004)] + [(R + .002, z) for z in filas(p0 + .05, p1 - .05, g, (4.7, 7.6), 9)] + [(R + .002, p1 - .004), (R - .001, p1)], "librea", 64, zf, 50), g), rev([(R, p1), (R, 9.1), (R, b1)], "carbono", 64, zf, 50)]
    for z, h in ((2.42, .16), (2.95, .12), (8.95, .12), (9.50, .16)): O.append(rev([(R, z - h / 2), (R + .007, z - h / 2 + .012), (R + .007, z + h / 2 - .012), (R, z + h / 2)], "carbono", 64, zf(z), 25))
    q = random.Random(11)
    for i in range(14):  # cintas helicoidales sueltas del bobinado
        a = TAU * i / 14; s = 1 if i % 2 else -1; z = 2.62 if i < 7 else 9.18; O.append(sup([[_punto(R, a + s * t * .30, w, z - .13 + .30 * t, .0035)[0] for w in (-.045, .045)] for t in lin(0, 1, 4)], "carbono_mate", zf(z), suave=60))
    # faldon delantero
    O += [rev([(R, b1), (R + .010, b1 + .02), (R + .010, b1 + .09), (R, b1 + .10), (R, L - .16), (R - .014, L - .152), (R - .014, L - .136), (R, L - .128), (R, L - .018), (R - .018, L)], "librea", 64, 1, 30)] + tope(R - .018, L, .037, 1.15, .72, "aluminio", "imprimacion", "carbono", 64, 1, 32, bul=48) + ignitor(L - 1.15 + .715, .17, 1)
    O += [clavos(aro(R + .010, b1 + .055, 60, .02, zn=1) + aro(R, L - .073, 60, .02, zn=1) + aro(R + .010, b0 - .055, 60, .02, zn=0) + aro(R, zs + .084, 60, .02, zn=0), .012, .007, "acero", "hex", otro="laton", cada=[14, 77, 139, 190], falta=[31, 155])]
    # actuadores de la tobera
    for a in (.75, .75 + pi / 2):
        c, s_ = math.cos(a), math.sin(a); X = lambda r, z: V3((r * c, r * s_, z)); O += Zc([tubo("ac", [X(1.56, 1.40), X(1.21, 1.07)], .098, "aluminio_cepillado", 16), tubo("ac", [X(1.235, 1.094), X(1.195, 1.056)], .112, "aluminio_oro", 16), tubo("ac", [X(1.20, 1.06), X(.90, .775)], .050, "inox_pulido", 14), rad(caja("mo", (.17, .16, .30), "aluminio_negro", (0, 0, 0), .02, 1), a + .14, 1.44, 1.40), tubo("ca", [X(1.42, 1.50), X(1.50, 1.62), X(1.60, 1.66)], .018, "goma", 7, .05), rad(caja("an", (.16, .26, .26), "imprimacion", (0, 0, 0), .02, 1), a, 1.60, 1.42)], 0)
    # bandejas, amarres, tapas y remiendos
    O += canaleta(R, 1.55, b0 + .22, b1 - .18, .34, .11, "librea", zf, 1.15, r=.0) + canaleta(R, 5.45, b0 + .22, b1 - .18, .20, .07, "librea", zf, 1.15)
    for a, w in ((1.55, .46), (5.45, .32)): O += [Zc(chapa(R, a, 1.62, w, .62, .075, "librea", .07, 6, 1), 0), clavos(contorno(R, a, 1.62, w * .8, .52, 3, 5, 0, 0, .075), .014, .008, "acero", "hex", otro="laton", cada=[4]), Zc(chapa(R, a, b1 + .55, w, .62, .075, "librea", .07, 6, 1), 1), clavos(contorno(R, a, b1 + .55, w * .8, .52, 3, 5, 0, 1, .075), .014, .008, "acero", "hex", falta=[3])]
    for z, zc in ((1.72, 0), (b1 + .95, 1)):
        for da in (-.32, .32): O += [Zc(chapa(R, pi + da, z, .36, .50, .030, "aluminio", .05, 4, 1), zc), rad([caja("he", (.10, .10, .28), "acero", (.040, 0, 0), .02, 1), tubo("pa", [(.055, -.10, 0), (.055, .10, 0)], .036, "acero_oscuro", 12)], pi + da, R, z, zc), clavos(contorno(R, pi + da, z, .26, .40, 2, 4, 0, zc, .030), .018, .013, "acero", "hex", otro="laton", cada=[2])]
    O += tapa_registro(R, .15, b1 + .95, .62, .50, .014, "pintura_vieja", .013, 6, 5, 1) + [parche(R, 4.7, 6.25, .85, .60, .008, "aluminio", .013, 9, 6, zf(6.25), -.04, falta=[6], otro="laton", cada=[13]), chapa(R + .002, .20, 7.4, .95, .62, .003, "imprimacion", .09, 6, 1, zf(7.4)), chapa(R, 2.55, 2.72, .75, .55, .004, "fibra_vidrio", .08, 6, 1, zf(2.72)), chapa(R, .55, 1.62, .42, .30, .010, "aluminio", .03, 5, 1, 0), clavos(contorno(R, .55, 1.62, .34, .22, 4, 3, 0, 0, .010), .010, .006, "acero", "hex", otro="laton", cada=[3])]
    O += [cal("explosivo", R + .002, .72, 4.15, .62, 0, zf(4.15)), cal("placa_motor", R, 1.02, b1 + .95, .34, 0, 1), cal("serie_3", R + .002, .72, 7.95, .22, 0, zf(7.95)), cal("cuidado_caliente", R, .75, 1.98, .15, 0, 0), cal("izar", R, .72, b1 + .42, .24, 0, 1), cal("hollin_1", R, 1.05, zs + .40, .8, 0, 0), cal("hollin_0", R, 5.9, zs + .40, .8, 0, 0), cal("negro_chorreado_1", R + .002, .30, 6.0, 1.3, 0, zf(6)), cal("saltado_2", R + .002, 1.10, 5.2, .7, 0, zf(5.2)), cal("mira", R, .18, 1.45, .28, 0, 0)]
    # tobera: carcasa de acero abulonada, cono ablativo con sunchos, labio quemado, cableado y orejas para los pistones
    pv = 1.86; Lz = 1.62; T, rf, xf = tobera_solida(.27, 1.00, Lz, .060, 72, "ablativo", "grafito", "titanio_quemado", aros=((.030, .055, .026), (.20, .045, .024), (.345, .045, .024), (.475, .12, .045)), rc=.80, n=16); mover(T, (0, 0, -pv)); za = Lz * .475; X = lambda q: xf(q + pv)
    T += vestir_tobera(xf, Lz, pv, .475) + [rev([(.80, .0), (.86, .05), (.86, .13), (.80, .18), (.3, .20)], "goma", 48, 0, 40)]
    T += [chapa(X, .45, .55 - pv, .30, .16, .004, "aluminio", .02, 5, 2), cals("serie_4", lambda q: X(q) + .0045, .45, .55 - pv, .085, 0, 0), cals("cuidado_caliente", lambda q: X(q) + .001, 5.6, .442 - pv, .135, 0, 0), parche(X, 2.75, .42 - pv, .26, .20, .004, "corcho", .006, 5, 4, 0, .1)]
    return [pz(id, O, [("pivote", (0, 0, pv))], ao=.8, extra=dict(zonas=dict(pivote=0))), sub(id + "__campana", T, [("fuego", (0, 0, -pv), None, 2.0)], ao=.5)]

@pieza("acelerador_segmentado")
def acelerador_segmentado(id):
    D, L = medidas(id); R = D / 2; b0, b1 = 2.95, L - 1.65; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); J = [mezcla(b0, b1, k / 4) for k in (1, 2, 3)]; M = [mezcla(b0, b1, (k + .5) / 4) for k in range(4)]; g = [(5.1, 9.0, .75, .020), (1.2, 23.4, .70, .016), (.2, 31.6, .60, .015)]
    # faldon acampanado con postes de anclaje
    fa = lambda z: 2.42 - (2.42 - 1.885) * suave01((z - .66) / 1.75) ** .85; F = [(2.37, .40), (2.44, .40), (2.47, .43), (2.47, .60), (2.43, .64)] + [(fa(z) + .002, z) for z in lin(.70, 2.45, 7)] + [(1.895, 2.50), (1.895, 2.86), (R, 2.90), (R, b0)]
    O = [rev(F, ["acero"] * 3 + ["librea"] * (len(F) - 4), 64, 0, 30), rev([(1.84, 2.40)] + [(fa(z) - .05, z) for z in lin(2.3, .70, 6)] + [(2.37, .60), (2.37, .40)], "imprimacion", 64, 0, 40), rev([(1.78, 1.28), (1.88, 1.16), (2.02, 1.18), (2.13, 1.30), (2.20, 1.32)], "manta", 64, 0, 60), rev([(1.78, 1.50), (1.78, 1.28)], "manta", 64, 0)]
    for z in (1.05, 1.62): r = fa(z); O.append(rev([(r - .01, z - .05), (r + .035, z - .045), (r + .022, z + .045), (r - .03, z + .05)], "librea", 64, 0, 25))
    for i in range(32):
        a = TAU * (i + .5) / 32; c, s_ = math.cos(a), math.sin(a); O.append(sup([[((fa(z) + o) * c - t * s_, (fa(z) + o) * s_ + t * c, z) for t, o in ((-.018, -.01), (-.014, .026), (.014, .026), (.018, -.01))] for z in (.68, 1.0, 1.3, 1.6, 1.95, 2.42)], "librea", 0, suave=30))
    for k in range(4):
        a = pi / 4 + k * pi / 2; O += Zc(rad([caja("po", (.34, .52, .40), "acero", (0, 0, 0), .03, 1), viga("p1", (.10, -.17, .16), (-.36, -.12, 1.55), .07, .10, "librea"), viga("p2", (.10, .17, .16), (-.36, .12, 1.55), .07, .10, "librea")] + [rev([(.13, .20), (.13, .27), (.11, .29), (.055, .29), (.055, .40), (0, .40)], "acero_oscuro", 8, 0, 25)], a, 2.44, .42), 0)
        O.append(Zc(clavos([(V3(((2.62) * math.cos(a) - t * math.sin(a), 2.62 * math.sin(a) + t * math.cos(a), z)), V3((math.cos(a), math.sin(a), 0))) for t in (-.18, .18) for z in (.32, .52)], .032, .022, "acero", "hex", otro="laton", cada=[k]), 0))
    # vaina de acero: segmentos, juntas de campo con pasadores, juntas de fabrica
    O.append(abollar(rev([(R, z) for z in filas(b0, b1, g, J + M, 8)], "librea", 64, zf, 50), g))
    for i, z in enumerate(J):
        zc = zf(z); O += [rev([(R - .003, z - .24), (R + .020, z - .215), (R + .020, z + .10), (R - .003, z + .13)], "librea", 64, zc, 25), rev([(R + .018, z - .035), (R + .030, z - .028), (R + .030, z + .055), (R + .018, z + .062)], "acero", 64, zc, 25), clavos(aro(R + .020, z - .115, 60, .02, zn=zc), .026, .008, "acero_oscuro", "tapa", otro="laton", cada=[11 + i * 7, 48 - i * 9], falta=[29 + i * 5]), rev([(R - .002, z + .135), (R + .010, z + .150), (R + .010, z + .260), (R - .002, z + .275)], "corcho", 64, zc, 25)]
        for a in (.35 + i * .8, 2.4 + i * .5, 4.6 - i * .4): O.append(chapa(R + .010, a, z + .205, .55, .15, .006, "pintura_vieja" if i != 1 else "imprimacion", .03, 5, 1, zc))
        O += Zc([rad(caja("su", (.045, .16, .11), "acero_oscuro", (0, 0, 0), .01, 1), 2.0 + i, R + .040, z + .013)], zc)
    for z in M: O.append(rev([(R - .002, z - .070), (R + .009, z - .058), (R + .009, z + .058), (R - .002, z + .070)], "librea", 64, zf(z), 25)); O.append(clavos(aro(R + .009, z, 60, .05, zn=zf(z)), .016, .004, "librea", "tapa"))
    for z in (4.15, 5.05): O += [rev([(R, z - .10), (R + .015, z - .085), (R + .015, z - .018), (R + .085, z - .014), (R + .085, z + .014), (R + .015, z + .018), (R + .015, z + .085), (R, z + .10)], "librea", 64, zf(z), 25), clavos(aro(R + .015, z + .052, 48, .03, zn=zf(z)), .014, .010, "acero", "hex", otro="laton", cada=[17], falta=[40])]
    # aro de amarre al nucleo (tres cuartos de vuelta) con cajas y barras
    z = 6.15; zc = zf(z); a0, a1 = pi - 2.36, pi + 2.36; O += [rev([(R, z - .21), (R + .13, z - .17), (R + .13, z + .17), (R, z + .21)], "librea", 48, zc, 25, ang=(a0, a1))]
    for a in (a0, a1): O.append(rad(caja("ta", (.17, .05, .40), "librea", (.055, 0, 0), .01, 1), a, R, z, zc))
    O.append(clavos([(*_punto(R + .13, a, 0, z + d), zc) for a in lin(a0 + .1, a1 - .1, 24) for d in (-.11, .11)], .018, .012, "acero", "hex", otro="laton", cada=[6, 31], falta=[20]))
    for a, inc in ((pi - .62, .5), (pi, 0), (pi + .62, -.5)): c, s_ = math.cos(a), math.sin(a); O += Zc([rad([caja("so", (.16, .34, .34), "acero", (.03, 0, 0), .03, 1), tubo("pa", [(.10, -.21, 0), (.10, .21, 0)], .055, "acero_oscuro", 12)], a, R + .11, z)], zc)
    # tunel de sistemas con tapas
    for a, w, h in ((1.50, .42, .15), (5.35, .20, .08)):
        O += canaleta(R, a, b0 + .35, b1 - .20, w, h, "librea", zf, 2.05, ncol=4)
        for z in J: O.append(Zc(chapa(R + h * .9, a, z, w * 1.12, .62, .05, "librea", .06, 5, 1, zf(z)), zf(z)))
    # faldon delantero con poste de empuje, puerta y umbilical
    O += [rev([(R, b1), (R + .016, b1 + .025), (R + .016, b1 + .13), (R, b1 + .15), (R, L - .19), (R - .016, L - .18), (R - .016, L - .16), (R, L - .15), (R, L - .020), (R - .020, L)], "librea", 64, 1, 30)] + tope(R - .020, L, .035, 1.05, .62, "aluminio", "imprimacion", "acero_estructura", 64, 1, 36, bul=54) + ignitor(L - 1.05 + .61, .21, 1)
    O += [clavos(aro(R + .016, b1 + .078, 72, .02, zn=1) + aro(R, L - .085, 72, .02, zn=1), .015, .009, "acero", "hex", otro="laton", cada=[20, 101], falta=[47]), Zc(chapa(R, pi, b1 + .92, .62, .80, .05, "acero", .06, 5, 1), 1), rad([caja("pe", (.13, .26, .36), "acero", (.05, 0, 0), .03, 1), tubo("pa", [(.09, -.19, 0), (.09, .19, 0)], .06, "acero_oscuro", 12)], pi, R + .04, b1 + .92, 1), clavos(contorno(R, pi, b1 + .92, .48, .66, 4, 5, 0, 1, .05), .024, .016, "acero", "hex", otro="laton", cada=[5])]
    O += tapa_registro(R, .20, b1 + .90, .72, .82, .016, "pintura_vieja", .014, 6, 7, 1) + [Zc(chapa(R, 5.75, b1 + .88, .50, .36, .045, "aluminio", .04, 5, 1), 1)] + Zc([hacia(rev([(.055, 0), (.055, .05), (.046, .06), (.034, .06), (.034, .035), (0, .035)], "acero" if i else "aluminio_oro", 16, 0, 30), *_punto(R, 5.75, d, b1 + .88 + e_, .045)) for i, (d, e_) in enumerate(((-.13, .07), (0, .07), (.13, .07), (-.07, -.08), (.07, -.08)))], 1)
    O += [parche(R, 4.75, 9.05, 1.25, .85, .010, "aluminio", .017, 11, 7, zf(9.05), .03, falta=[8], otro="laton", cada=[15]), chapa(R, .28, 14.6, 1.3, .9, .004, "imprimacion", .12, 7, 1, zf(14.6)), chapa(R, .75, 26.4, .9, 1.3, .004, "pintura_vieja", .12, 6, 1, zf(26.4)), cordon(R, 21.6, "librea", .05, .007, zf, 64), chapa(R, 2.8, 32.5, 1.1, .7, .004, "imprimacion", .1, 6, 1, zf(32.5))]
    O += [cal("explosivo", R, .70, 7.7, 1.0, 0, zf(7.7)), cal("placa_motor", R, .82, b1 + .95, .46, 0, 1), cal("serie_1", R, .70, 25.0, .40, 0, zf(25)), cal("izar", R, .70, J[0] - .75, .34, 0, zf(J[0])), cal("izar", R, .70, J[2] - .75, .34, 0, zf(J[2])), cal("num_1", R, .70, 30.5, 1.5, 0, zf(30.5)), cal("no_pisar", R, 1.95, 4.6, .13, 0, zf(4.6)), cal("hollin_0", R + .02, 1.0, 3.35, 1.3, 0, zf), cal("oxido_chorreado_0", R + .001, .35, J[1] - .85, 1.0, 0, zf(J[1])), cal("oxido_chorreado_2", R + .001, 1.05, J[2] - .80, 1.0, 0, zf(J[2])), cal("negro_chorreado_0", R, .3, 11.9, 1.6, 0, zf(11.9)), cal("rayas_ancho", R + .0005, 2.6, b0 + .26, .30, 0, zf(b0 + .26))]
    # pistones de la tobera, colgados de la falda
    for a in (.75, .75 + pi / 2):
        c, s_ = math.cos(a), math.sin(a); X = lambda r, z: V3((r * c, r * s_, z)); O += Zc([tubo("ac", [X(2.08, 1.62), X(1.68, 1.16)], .135, "aluminio_cepillado", 16), tubo("ac", [X(1.71, 1.195), X(1.66, 1.14)], .155, "aluminio_oro", 16), tubo("ac", [X(1.67, 1.15), X(1.44, .885)], .070, "inox_pulido", 14), rad(caja("mo", (.24, .24, .42), "aluminio_negro", (0, 0, 0), .03, 1), a + .16, 1.98, 1.72), rad(caja("an", (.22, .36, .34), "imprimacion", (0, 0, 0), .03, 1), a, 2.02, 1.70)], 0)
    # la falda sube medio metro para que la tobera asome (como en los aceleradores reales, que cuelgan dentro de la plataforma); la vaina lo absorbe
    sube, za, zb = .55, 6.6, 10.9; g = lambda z: z + sube if z <= za else (z if z >= zb else za + sube + (z - za) * (zb - za - sube) / (zb - za))
    pv, Lz = 2.62 + sube, 2.35 + sube; T, rf, xf = tobera_solida(.66, 1.68, Lz, .080, 72, "ablativo", "grafito", "titanio_quemado", aros=((.030, .085, .040), (.17, .070, .038), (.31, .070, .038), (.47, .18, .070)), rc=1.25, n=16); mover(T, (0, 0, -pv)); X = lambda q: xf(q + pv)
    T += vestir_tobera(xf, Lz, pv, .47, 1.55, chamusco=(.085, .31)) + [rev([(1.25, .30), (1.32, .34), (1.32, .46), (.5, .52)], "goma", 48, 0, 40), chapa(X, .45, .70 - pv, .46, .22, .006, "aluminio", .03, 5, 2), cals("serie_5", lambda q: X(q) + .007, .45, .70 - pv, .12, 0, 0), cals("cuidado_caliente", lambda q: X(q) + .0015, 5.6, .70 - pv, .22, 0, 0), parche(X, 2.75, .70 - pv, .44, .26, .006, "corcho", .009, 5, 4, 0, .1)]
    p = pz(id, O, [("pivote", (0, 0, pv))], ao=1.1, extra=dict(zonas=dict(pivote=0)))
    for o in (p.o, p.calcos):
        for v in o.data.vertices: v.co.z = g(v.co.z)
        o.data.update()
    p.casco = p.casco and [(x, y, g(z)) for x, y, z in p.casco]; return [p, sub(id + "__campana", T, [("fuego", (0, 0, -pv), None, 3.36)], ao=.8)]

@pieza("motor_estrella")
def motor_estrella(id):
    D, L = medidas(id); R = D / 2; r = .575; zc = 1.055; m = .035; zf = lambda z: min(1, max(0, (z - zc + m) / (2 * m)))
    O, rf, xf = tobera_solida(.052, .365, .72, .010, 48, "carbono_carbono", mi="carbono_carbono", aros=((.985, .05, .035),), ma="titanio", ml="carbono_carbono", rc=.10, n=14, q=.9)
    # esfera de titanio en dos mitades con cintura
    S = lambda s, n=11: [(r * math.cos(t), zc + s * m + s * (r * .98) * math.sin(t)) for t in lin(0, pi / 2, n)]; ab = S(-1)[::-1]; ab = [(.13, ab[0][1] + .015)] + [q for q in ab if q[0] > .16]; ar = [q for q in S(1) if q[0] > .16] + [(.14, S(1)[-1][1] - .013)]
    O += [rev(ab, "titanio", 48, 0, 60), rev([(r, zc - m), (r + .006, zc - m + .004), (r + .006, zc + m - .004), (r, zc + m)], "librea", 48, zf, 30), rev(ar, "titanio", 48, 1, 60), cordon(r + .006, zc - .012, "titanio_quemado", .016, .003, 0, 48)]
    # cierre trasero: brida polar abulonada sobre la esfera, sello elastico y cinta termica en el arranque de la tobera
    O += [rev([(.212, .468), (.257, .468), (.262, .473), (.262, .497), (.288, .502), (.292, .506), (.292, .548)], "titanio", 48, 0, 30), rev([(xf(.440) - .002, .440), (xf(.440) + .010, .445), (.236, .462), (.236, .470)], "goma", 48, 0, 50), clavos(aro(.276, .4995, 24, .1, "-Z", 0), .0085, .007, "acero", "hexl", otro="laton", cada=[4, 17], falta=[11]), clavos(aro(.248, .468, 24, .22, "-Z", 0), .0050, .0006, "hollin", "tapa"), rev([(xf(.405) + .0004, .405), (xf(.418) + .0016, .418), (xf(.432) + .0004, .432)], "cinta_plata", 48, 0, 50)]
    # aro de montaje inferior, tirantes y aro superior del diametro nominal
    zq = zc + m + .045; rq = r + .012; O += [rev([(rq - .03, zq - .022), (R - .004, zq - .022), (R, zq - .018), (R, zq + .018), (R - .004, zq + .022), (rq - .03, zq + .022)], "librea", 48, 1, 30), rev([(R - .030, L - .060), (R - .004, L - .060), (R, L - .056), (R, L - .003), (R - .003, L), (R - .030, L), (R - .030, L - .060)], "librea", 48, 1, 30)]
    for i in range(12):
        a, b = TAU * i / 12, TAU * (i + .5) / 12
        for u, v in ((a, b), (a + TAU / 12, b)): O.append(Zc(tubo("ti", [((R - .017) * math.cos(u), (R - .017) * math.sin(u), zq + .012), ((R - .016) * math.cos(v), (R - .016) * math.sin(v), L - .050)], .0095, "titanio", 7), 1))
        O.append(Zc(rad(caja("no", (.022, .055, .030), "aluminio", (0, 0, 0), .003, 1), b, R - .016, L - .048), 1))
    O += [clavos(aro(R, zq, 24, .06, zn=1) + aro(R, L - .030, 36, .03, zn=1), .0062, .004, "acero", "hex", otro="laton", cada=[5, 41], falta=[17]), clavos(aro(R - .015, L, 24, .05, "Z", 1), .0060, .0006, "hollin", "tapa")]
    # cabeza: ignitor, dispositivo de armado, mazos y mantas
    zt = zc + m + r * .98; O += [rev([(.156, zt - .034), (.156, zt - .018), (.151, zt - .013), (.098, zt - .013)], "titanio", 40, 1, 30), clavos(aro(.127, zt - .013, 16, .1, "Z", 1), .0075, .006, "acero", "hexl", otro="laton", cada=[2, 9], falta=[13])]
    O += ignitor(zt - .02, .075, 1, False) + Zc([caja("sa", (.13, .09, .07), "aluminio_negro", (.24, -.10, zt - .035), .006, 1), clavos([(V3((.24 + x, -.10 + y, zt)), V3((0, 0, 1))) for x in (-.05, .05) for y in (-.03, .03)], .006, .005, "acero", "hex")], 1)
    for a, m_ in ((.9, "plastico_naranja"), (3.3, "goma")):
        O.append(tubo("mz", [(.08 * math.cos(a), .08 * math.sin(a), zt + .03)] + [((r + .010) * math.sin(t) * math.cos(a), (r + .010) * math.sin(t) * math.sin(a), zc + m + (r * .98 + .010) * math.cos(t)) for t in (.45, .8, 1.15, 1.45)] + [((r + .018) * math.cos(a), (r + .018) * math.sin(a), zc)] + [((r + .010) * math.sin(t) * math.cos(a), (r + .010) * math.sin(t) * math.sin(a), zc - m - (r * .98 + .010) * math.cos(t)) for t in (1.35, 1.0, .75, .60)], .009, m_, 7, .03, zonas=[1] * 5 + [.5] + [0] * 4, seg=2))
        for t in (.585, 1.0): k = caja("cn", (.036, .050, .030) if t < .7 else (.022, .060, .024), "aluminio_negro" if t < .7 else "aluminio", (0, 0, 0), .004, 1); n = V3((math.sin(t) * math.cos(a), math.sin(t) * math.sin(a), -math.cos(t))); hacia(k, V3((0, 0, zc - m)) + V3((n.x * (r + .014), n.y * (r + .014), n.z * (r * .98 + .014))), n); O.append(Zc(k, 0))
    sf = lambda z: r * math.sqrt(max(0, 1 - ((z - zc - m) / (r * .98)) ** 2)) if z > zc + m else (r * math.sqrt(max(0, 1 - ((zc - m - z) / (r * .98)) ** 2)) if z < zc - m else r)
    O += [chapa(sf, .72, zc - .24, .22, .17, .0015, "mli_plata", .02, 6, 4, 0, .08, arruga=lambda s, t: .0015 * math.sin(s * 90) * math.sin(t * 110)), cinta(sf, .72, zc - .145, .26, .028, "cinta_plata", .0008, 0, .08, 6, 1, 3), chapa(sf, 2.3, zc - .22, .16, .13, .002, "titanio_quemado", .02, 5, 3, 0), chapa(sf, 5.4, zc - .26, .10, .10, .012, "aluminio", .01, 4, 2, 0), clavos([(*_punto(sf, 5.4, d, zc - .26 + e_, .012), 0) for d in (-.035, .035) for e_ in (-.035, .035)], .006, .004, "acero", "hex", otro="laton", cada=[1])]
    O += cinta_retirar(V3((.30, .24, zt - .05)), V3((.5, .4, .76)), .22, 1, 7) + [cal("explosivo", sf(zc - .16) + .001, 1.35, zc - .16, .15, 0, 0, R2=sf(zc - .24), z2=zc - .24), cal("placa_motor", sf(zc - .13) + .001, 5.9, zc - .13, .085, 0, 0, R2=sf(zc - .19), z2=zc - .19), cal("serie_7", R, .72, L - .030, .032, 0, 1), cal("no_tocar", sf(zc - .30), .15, zc - .30, .030, 0, 0, R2=sf(zc - .34), z2=zc - .34), cal("rayas", R + .0003, 2.6, zq, .030, 0, 1)]
    return pz(id, O, [("fuego", (0, 0, 0), None, .73)], ao=.35)

def _montura(z, w, h, x, r, m="aluminio", mb="acero", falta=(), zn=0.0):
    """Cuna y suncho que abraza un cilindro de radio r con eje en x, apoyado en x=0."""
    n = 14; rr = r + .004; c = rev([(r - .001, z - h / 2), (rr + .003, z - h / 2), (rr + .003, z + h / 2), (r - .001, z + h / 2)], mb, 28, 0, 25); mover(c, (x, 0, 0)); O = [c]
    P = [(-.012, -w / 2), (.014, -w / 2)] + [(x + (r + .001) * math.cos(t), (r + .001) * math.sin(t)) for t in lin(pi + 1.05, pi - 1.05, 9)] + [(.014, w / 2), (-.012, w / 2)]; k = placa("cu", P, h, m, "XY"); mover(k, (0, 0, z)); O.append(k)
    O += [clavos([(V3((.014, s * w * .43, z)), V3((1, 0, 0))) for s in (-1, 1)], h * .22, h * .16, "acero", "hex", otro="laton", cada=[0] if z > 0 else [], falta=falta), tubo("to", [(x + rr * .72, rr * .72 - .012, z), (x + rr * .72 + .001, rr * .72 + .040, z + .0)], h * .16, "acero_oscuro", 8)]; return Zc(O, zn)
@pieza("motor_separacion")
def motor_separacion(id):
    D, L = medidas(id); R = D / 2; x = R + .022; rc = R - .006; zz = lambda z: min(1, max(0, z / L + .5)); z0, z1 = -.205, .235; zf = lambda z: min(1, max(0, (z - z0) / (z1 - z0))); B = []
    P = perfil_nariz("ojiva", rc, .175, 10, .030, z1 + .012)
    B += [rev([(rc, z0), (rc, z0 + .10), (rc, .02), (rc, z1)], "librea", 48, zf, 50), rev([(rc, z1), (R, z1 + .002), (R, z1 + .010), (rc, z1 + .012)] + P[1:], ["aluminio"] * 3 + ["librea"] * (len(P) - 1), 48, 1, 40), rev([(.080, z0 - .052), (.110, z0 - .046), (rc - .006, z0 - .026), (R, z0 - .020), (R, z0 - .004), (rc, z0)], "acero", 48, 0, 30), clavos(aro(R - .0005, z0 - .012, 18, .1, zn=0), .0060, .0035, "acero_oscuro", "hex", otro="laton", cada=[5], falta=[12]), clavos(aro(R - .0005, z1 + .006, 18, .1, zn=1), .0045, .003, "acero", "rem")]
    for z in (z0 + .035, z1 - .03): B.append(rev([(rc - .001, z - .010), (rc + .004, z - .008), (rc + .004, z + .008), (rc - .001, z + .010)], "acero", 48, zf(z), 25))
    # codo y tobera inclinada 30 grados hacia afuera
    T, rf, xf = tobera_solida(.022, .066, .125, .007, 32, "acero", "grafito", "hollin", aros=((.08, .012, .006), (.80, .020, .012)), ma="titanio_quemado", rc=.050, n=8); d = V3((.5, 0, -math.cos(pi / 6))); p0 = V3((.030, 0, z0 - .160)); Zc(T, 0); hacia(T, p0, -d)
    cu = tubo("co", [(0, 0, z0 - .030), (0, 0, z0 - .050), tuple(p0 - d * .125), tuple(p0 - d * .118)], [.080, .074, .054, .050], "acero", 24, .020); Zc(cu, 0); B += T + [cu, Zc(hacia(rev([(.052, -.004), (.060, -.004), (.060, .010), (.052, .010)], "acero_oscuro", 28, 0, 25), p0 - d * .118, -d), 0)]
    mover(B, (x, 0, 0)); O = B + _montura(z0 + .085, .26, .060, x, rc, falta=[1], zn=zf(z0 + .085)) + _montura(z1 - .085, .26, .060, x, rc, zn=zf(z1 - .085)) + [Zf(placa("ba", [(-.055, z0 - .02), (.055, z0 - .02), (.055, z1 + .02), (-.055, z1 + .02)], .016, "aluminio", "YZ"), zf)]
    # iniciador, cable y conector al fuselaje
    O += Zc([acostar(rev([(.016, 0), (.016, .012), (.011, .015), (.011, .032), (.007, .036), (0, .036)], "laton", 10, 0, 25))], 0); mover(O[-1], (0, 0, 0), (0, 0, 1.15)); mover(O[-1], (x + rc * math.cos(1.15), rc * math.sin(1.15), z0 + .150)); Zc(O[-1], zf(z0 + .15))
    q = V3((x + (rc + .034) * math.cos(1.15), (rc + .034) * math.sin(1.15), z0 + .150)); O += Zc([tubo("ca", [q, q + V3((.014, .034, .004)), q + V3((-.030, .066, .030)), (.050, .175, z0 + .19), (.010, .178, z0 + .20), (-.012, .178, z0 + .20)], .0055, "plastico_naranja", 7, .022), caja("cn", (.034, .042, .046), "aluminio_negro", (.010, .178, z0 + .20), .004, 1)], zf(z0 + .15))
    O += [cal("explosivo", rc, .50, .070, .100, 0, zf(.07)), cal("serie_4", rc, .50, -.030, .028, 0, zf(-.03)), cal("flecha_roja", rc, -.45, -.02, .070, -pi / 2, zf(-.02)), cal("hollin_0", rc, .55, z0 + .0125, .024, 0, 0, ancho=.17), cal("saltado_1", rc, -.12, .055, .075, 0, zf(.055))]; mover(O[-5:], (x, 0, 0)); c = chapa(rc, -.75, .150, .070, .055, .0012, "pintura_vieja", .006, 5, 1, zf(.15)); mover(c, (x, 0, 0)); O.append(c)
    return pz(id, O, [("fuego", tuple(p0 + V3((x, 0, 0))), qdir(d, ABAJO), .132)], ao=.10)
@pieza("motor_ulaje")
def motor_ulaje(id):
    D, L = medidas(id); R = D / 2; x = R + .030; rc = R - .004; z0, z1 = -.185, .190; zf = lambda z: min(1, max(0, (z - z0) / (z1 - z0))); inc = math.radians(12); d = V3((math.sin(inc), 0, -math.cos(inc)))
    P = perfil_nariz("cono", rc, .180, 5, .022, z1 + .008); B = [rev([(rc, z0), (rc, 0), (rc, z1)], "librea", 40, zf, 50), rev([(rc, z1), (R, z1 + .001), (R, z1 + .007), (rc, z1 + .008)] + P[1:], ["aluminio"] * 3 + ["librea"] * (len(P) - 1), 40, 1, 40), rev([(.040, z0 - .050), (.060, z0 - .044), (rc - .004, z0 - .018), (R, z0 - .014), (R, z0 - .003), (rc, z0)], "aluminio_cepillado", 40, 0, 30), clavos(aro(R - .0004, z0 - .0085, 14, .1, zn=0), .0045, .003, "acero", "hex", otro="laton", cada=[3], falta=[8])]
    T, rf, xf = tobera_solida(.0155, .056, .105, .0045, 32, "carbono_mate", "grafito", "hollin", aros=((.06, .008, .004), (.86, .016, .009)), ma="titanio_quemado", rc=.036, n=9); p0 = V3((.020, 0, z0 - .180)); Zc(T, 0); hacia(T, p0, -d); B += T + [Zc(tubo("co", [(0, 0, z0 - .036), (0, 0, z0 - .050), tuple(p0 - d * .108), tuple(p0 - d * .100)], [.046, .042, .036, .032], "acero", 20, .012), 0)]
    for z in (-.115, .120): B.append(Zc(rev([(rc - .001, z - .016), (rc + .0045, z - .014), (rc + .0045, z + .014), (rc - .001, z + .016)], "aluminio_oro", 40, 0, 25), zf(z)))
    mover(B, (x, 0, 0)); O = B
    for z, f in ((-.115, ()), (.120, (2,))):  # patas en V con pie abulonado
        zc = zf(z); O += Zc([viga("p", (-.006, s * .055, z), (x - rc * .55, s * rc * .62, z), .010, .030, "aluminio") for s in (-1, 1)] + [caja("pi", (.012, .150, .046), "aluminio", (.002, 0, z), .003, 1), clavos([(V3((.008, y, z)), V3((1, 0, 0))) for y in (-.064, -.030, .030, .064)], .0062, .0045, "acero", "hex", otro="laton", cada=[1], falta=f)], zc)
        O.append(Zc(rad(tubo("to", [(0, -.016, 0), (0, .016, 0)], .0042, "acero_oscuro", 7), .9, 0, 0), zc)); mover(O[-1], (x + (rc + .009) * math.cos(.9), (rc + .009) * math.sin(.9), z))
    # carenado de cables hasta el cuerpo
    q = V3((x + rc * math.cos(1.25), rc * math.sin(1.25), .02)); O += Zc([hacia(rev([(.0095, -.002), (.0095, .008), (.0065, .010), (.0065, .022), (0, .024)], "laton", 10, 0, 25), q, V3((math.cos(1.25), math.sin(1.25), 0))), tubo("ca", [q + V3((.007, .020, 0)), q + V3((.010, .036, .003)), q + V3((-.030, .050, .014)), (.030, .115, .035), (-.008, .118, .037)], .0036, "goma", 7, .014), caja("cn", (.016, .030, .032), "plastico_negro", (.006, .118, .037), .003, 1)], .5)
    O += [cal("explosivo", rc, .45, .055, .070, 0, zf(.055)), cal("serie_2", rc, .45, -.020, .020, 0, zf(-.02)), cal("rayas", rc, .45, z0 + .018, .024, 0, 0), cal("hollin_1", rc, -.3, z0 + .03, .09, 0, 0), cal("rasponazo_1", rc, -.5, .06, .05, .4, zf(.06)), cinta(rc, -.95, .045, .055, .026, "cinta_plata", .0005, zf(.045), .1, sem=4)]; mover(O[-6:], (x, 0, 0))
    return pz(id, O, [("fuego", tuple(p0 + V3((x, 0, 0))), qdir(d, ABAJO), .112)], ao=.08)
@pieza("retro_aterrizaje")
def retro_aterrizaje(id):
    D, L = medidas(id); R = D / 2; x = R + .020; z0, z1 = -.105, .105; zf = lambda z: min(1, max(0, (z - z0) / (z1 - z0))); rc = R - .005
    B = [rev([(rc, z0), (rc, 0), (rc, z1)], "librea", 48, zf, 50), rev([(rc, z1), (R, z1 + .003), (R, z1 + .016), (R - .004, z1 + .020), (rc - .03, z1 + .036), (.045, z1 + .046), (.045, z1 + .050), (0, z1 + .052)], ["acero"] * 3 + ["aluminio"] * 4, 48, 1, 30), clavos(aro(R, z1 + .010, 20, .1, zn=1), .0055, .0035, "acero", "hex", otro="laton", cada=[6], falta=[13])]
    B += [rev([(rc - .004, z0 - .044), (R - .002, z0 - .044), (R, z0 - .040), (R, z0 - .012), (rc, z0)], ["ablativo_quemado", "ablativo_quemado", "titanio_quemado", "acero"], 48, 0, 30), rev([(rc - .004, z0 - .036), (rc - .004, z0 - .044)], "hollin", 48, 0)]
    # placa inferior con siete toberas cortas
    n = 48; pl = rev([(0, z0 - .036), (rc - .004, z0 - .036)], "ablativo_quemado", 48, 0); B.append(pl)
    for r_, k in ((0, 1), (.088, 6)):
        for i in range(k):
            a = TAU * i / k; T = [rev([(0, .034), (.0085, .030), (.0085, .024), (.0120, .012), (.0185, .002)][::1], "hollin", 18, 0, 60), rev([(.0185, .002), (.0195, 0), (.0225, 0), (.0225, .014)], "grafito", 18, 0, 30)]; T[0].data.flip_normals(); T[0].data.flip_normals(); mover(T, (r_ * math.cos(a), r_ * math.sin(a), z0 - .052)); B += T
    B += [clavos(aro(.128, z0 - .036, 12, .26, "-Z", 0), .0050, .004, "acero", "hex", otro="titanio_quemado", cada=[4])]
    B += [rev([(rc - .001, z - .012), (rc + .0045, z - .010), (rc + .0045, z + .010), (rc - .001, z + .012)], "aluminio_oro", 48, zf(z), 25) for z in (-.060, .060)]
    # sensor de altura gamma y conector arriba
    B += Zc([caja("se", (.070, .055, .034), "aluminio_negro", (.055, -.060, z1 + .055), .004, 1), hacia(rev([(.014, 0), (.014, .014), (.010, .017), (.010, .006), (0, .006)], "aluminio_oro", 16, 0, 30), V3((-.055, .055, z1 + .040)), V3((0, 0, 1))), tubo("ca", [(-.055, .055, z1 + .050), (-.055, .058, z1 + .075), (-.10, .075, z1 + .072), (-.150, .080, z1 + .045), (-.178, .080, z1 + .030)], .0055, "goma", 7, .018), tubo("cb", [(.055, -.060, z1 + .070), (.050, -.030, z1 + .080), (-.030, .020, z1 + .070), (-.050, .045, z1 + .058)], .0035, "plastico_rojo", 6, .014)], 1)
    mover(B, (x, 0, 0)); O = B + _montura(-.060, .24, .034, x, rc, zn=zf(-.06)) + _montura(.060, .24, .034, x, rc, falta=[0], zn=zf(.06))
    O += [cal("explosivo", rc, .45, .005, .075, 0, .5), cal("cuidado_caliente", rc, -.45, -.018, .026, 0, .45), cal("hollin_0", rc, .1, z0 + .02, .10, 0, 0), cal("serie_5", rc, -.45, .030, .020, 0, .6), chapa(rc, 1.15, .010, .060, .050, .001, "pintura_vieja", .006, 4, 1, .5)]; mover(O[-5:], (x, 0, 0))
    return pz(id, O, [("fuego", (x, 0, z0 - .052), None, .22)], ao=.08)

ORDEN = [e["id"] for e in json.load(open(os.path.join(RAIZ, "datos", "piezas.json"), encoding="utf8"))["piezas"] if e["cat"] in ("potencia", "solidos")]
if __name__ == "__main__": principal("potencia", ORDEN)

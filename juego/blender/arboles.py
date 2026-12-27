"""Arboles de ciudad y de jardin -> datos/modelos/arboles.imp

arbol_platano_a/b, arbol_peral_a/b, arbol_abedul, arbol_abeto, arbol_cipres, arbol_mango_a/b, arbol_flamboyan, arbol_maquilishuat_a/b,
arbol_jacaranda, arbol_acacia, arbol_eucalipto, palma_real, palma_coco, seto, buganvilia, cantero_flores.

Convenciones: las de vegetacion.py (origen en la base, +Z arriba, metros, enterrado unos centimetros, cuatro niveles armados aparte, normal hacia
afuera de la copa, oclusion por densidad de hojas, canal 'zona' = flexion con el viento). Lo propio de este paquete:
* La copa se reparte en MASAS (racimos de medio metro a un metro y medio) separadas por huecos: las ramas principales van del tronco a cada masa y
  se abren adentro por colonizacion; la normal de una hoja mira hacia afuera de su masa y de la copa a la vez, asi cada masa tiene luz y sombra.
* Cada tarjeta es una ramita a tamano real (atlas hojas_ciudad, hojas_tropical y flores_arbol de herramientas/texturas/plantas.py) y nace justo
  sobre una rama: las ramas llegan hasta las hojas.
* El nivel 1 usa las mismas ramitas que el 0 (sin doblar y algo mas grandes) porque de el salen las fotos planas que se ven de lejos.

Uso: arboles.py             exporta todo
     arboles.py tris [id]   triangulos por nivel
     arboles.py solo id…    exporta un paquete de prueba con esas mallas; id_n1, id_n2… = ese nivel como malla principal (para mirarlo de cerca)
Con PRUEBA=<carpeta datos> lee de ahi materiales.json y escribe ahi modelos/arboles.imp."""
import sys, os, math, time, json
import numpy as np
from scipy.spatial import cKDTree
import vegetacion as V
from vegetacion import *
from vegetacion import _u, _uu
G = np.random.default_rng
TAU = 2 * math.pi
az = lambda a, e=0.0: np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
CEL0 = celda
def celda(capa, n): u0, v0, u1, v1 = CEL0(capa, n); return (u0 + 3 / 1024, v0 + .6 / 1024, u1 - 3 / 1024, v1 - 5 / 1024)
def curva(P): a = np.array(P, float); return lambda t: np.interp(t, a[:, 0], a[:, 1])

# ================================================================= planta con masas
class Arbol(Planta):
    """Planta cuya normal 'hacia afuera' mezcla la de la copa entera con la del racimo mas cercano."""
    masas = None; peso = .55; H = 10.0; grilla = 32
    def afuera(s, P):
        if P.ndim == 3 and P.shape[1] == 4 and s.q < 2: P = np.broadcast_to(P.mean(1, keepdims=True), P.shape)   # cada ramita con una sola normal: manojos y no hojas gigantes curvas
        g = super().afuera(P)
        if s.masas is None: return g
        c, r, T = s.masas; i = T.query(P if P.ndim == 2 else P.mean(1))[1]; d = (P - (c[i] if P.ndim == 2 else c[i][:, None])) / (r[i][:, None] if P.ndim == 2 else r[i][:, None, None]); l = np.linalg.norm(d, axis=-1, keepdims=True); return _uu(g * (1 - s.peso) + d / np.maximum(l, .6) * s.peso + 1e-9)
    def flexion(s, P): """Cuanto se mueve la madera en ese punto (0 en el tronco).""" ; return np.clip((np.linalg.norm(P[..., :2], axis=-1) + np.maximum(0, P[..., 2] - 2)) / s.H * .6, 0, .6)
    def ramitas(s, O, X, Y, c, m, fx=None, punta=1.0, **k):
        """Tarjetas que nacen en O: la flexion arranca en la de la rama y termina en 1 en la punta."""
        if len(O) == 0: return
        fx = s.flexion(O) if fx is None else np.broadcast_to(fx, (len(O),)); s.tarjetas(O, X, Y, c, m, vol=False, **k); P, N, U, j, f, ao = s.F[-1]; fx = np.tile(fx, len(P) // len(O)); s.F[-1] = (P, N, U, j, np.stack([fx, fx, np.full(len(fx), punta), np.full(len(fx), punta)], 1), ao)
    def objeto(s, nombre):
        """Las esquinas de las tarjetas van a una grilla de 1/32 m (1/grilla; no se nota y el paquete pesa un cuarto menos) y ninguna queda enterrada."""
        def ho(m): return m.startswith(("hojas", "flor"))
        s.F = [(np.round(np.maximum(f[0], (-9, -9, -.03)) * s.grilla) / s.grilla, *f[1:]) if ho(s.mats[f[3]]) else f for f in s.F]; F = [f for k in (4, 3) for f in s.F if f[0].shape[1] == k]; Q = np.concatenate([f[0].reshape(-1, 3) for f in F]); w = np.concatenate([np.full(f[0].shape[0] * f[0].shape[1], ho(s.mats[f[3]])) for f in F]); o = super().objeto(nombre); c = np.empty(len(Q) * 3, np.float32); o.data.vertices.foreach_get("co", c); c = c.reshape(-1, 3); c[w] = Q[w]; o.data.vertices.foreach_set("co", c.ravel()); o.data.update(); return o
class Especie(Vegetal):
    """Un arbol del paquete. f(p) arma el nivel p.q; lo que no depende del nivel lo guarda para los siguientes."""
    H = 10.0
    def niveles(s):
        L = []; vol = None
        for q in range(4):
            p = Arbol(q, s.sem); s.f(p); vol = vol or p.vol; p.ocluir(vol, **s.ocl); p.F = [(*f[:5], 1 - (1 - f[5]) * .34) if p.mats[f[3]].startswith("flor") else f for f in p.F]; L.append(p)   # flores: el motor le saca el azul a lo que esta muy tapado y el rosa se volveria salmon
        return L

# ================================================================= esqueleto: tronco, ramas a cada masa, colonizacion
def masas_en(g, n, z0, H, R, perf, rm, hacia=.86, achata=.85, alto=(.02, .98), pot=1.0):
    """Centros y radios de n masas en espiral de arriba hacia abajo, pegadas por adentro al contorno perf(t) (t: 0 abajo, 1 arriba)."""
    C_, r = [], []
    for i in range(n):
        t = alto[1] - (alto[1] - alto[0]) * ((i + .5) / n) ** pot; a = i * 2.39996 + g.normal() * .28; e = rm * g.uniform(.80, 1.22); w = perf(t) * R; d = max(0.0, w - e * hacia) * g.uniform(.82, 1.06); z = z0 + t * (H - z0); z = min(max(z, z0 + e * achata * .55), H - e * achata * .92); C_.append((math.cos(a) * d, math.sin(a) * d, z)); r.append(e)
    return np.array(C_), np.array(r)
def atractores(g, c, r, k, achata=.85, abajo=.35):
    """k puntos en la cascara de cada masa, menos por debajo."""
    A = []
    for ci, ri in zip(c, r):
        v = _uu(g.normal(size=(k * 3, 3))); v = v[(v[:, 2] > -.25) | (g.random(len(v)) < abajo)][:k]; A.append(ci + v * (g.uniform(.35, 1.0, len(v)) ** .6)[:, None] * ri * (1, 1, achata))
    return np.concatenate(A)
def rama_a(g, a, b, d0, paso, ruido=.05, cae=0.0):
    """Puntos de una rama que sale de a con direccion d0 y llega a b."""
    L = np.linalg.norm(b - a); n = max(2, int(round(L * 1.08 / paso))); t = np.linspace(0, 1, n + 1)[1:, None]; m = a + _u(d0) * L * .52; P = a * (1 - t) ** 2 + m * 2 * t * (1 - t) + b * t * t; w = np.cumsum(g.normal(size=(n, 3)), 0) * ruido * paso; w -= w[-1] * t; P = P + w; P[:, 2] -= cae * L * np.sin(t[:, 0] * math.pi) * .2; return P
def esqueleto(g, tr, c, r, A, paso, muere, el=(45, 65), limbos=8, zmin=0.0, terco=.35, ruido=.20, trop=(0, 0, .04), rp=.008, r0=.17, vueltas=60, orden=None, separa=.30):
    """Tronco tr (polilinea), una rama a cada una de las limbos masas mas bajas o mas salidas y el resto por colonizacion.
    el: angulo de salida en grados (abajo, arriba). Devuelve nodos, padres, radio, hijos."""
    tr = np.asarray(tr, float); S = [(tr, -1)]; zt = tr[-1, 2]; n = len(tr); H = max(zt, c[:, 2].max()); o = orden if orden is not None else np.argsort(c[:, 2] - .8 * np.linalg.norm(c[:, :2], axis=1)); usado = []
    for i in o[:limbos]:
        b = c[i] - (0, 0, r[i] * .30); h = np.linalg.norm(b[:2] - tr[-1, :2]); k = (b[2] - zmin) / max(H - zmin, .1); e = math.radians(mezcla(el[0], el[1], float(np.clip(k, 0, 1))) + g.normal() * 5); zs = np.clip(b[2] - h * math.tan(e) * .92, zmin, zt); cand = np.argsort(np.abs(tr[:, 2] - zs) + [separa * sum(abs(j - u) < 1 for u in usado) for j in range(n)]); j = int(cand[0]); usado.append(j); a = math.atan2(*(b[:2] - tr[j, :2])[::-1]); S.append((rama_a(g, tr[j], b, az(a, e * .82), paso, .22), j))
    N, Pa = colonizar(g, S, A, paso, muere, vueltas, terco, ruido, trop); r_, h = radios(N, Pa, rp); k = math.log(r0 / rp) / math.log(max(r_[1], rp * 1.01) / rp); r_ = rp * (r_ / rp) ** k; s = np.clip((tr[:, 2] - zmin) / max(zt - zmin, .1), 0, 1); r_[:n] = np.maximum(r_[:n], r0 * (1 - s) ** .8 * (1 - .25 * s) * .97); return N, Pa, r_, h
def cadenas_de(N, Pa, r):
    """Ramas continuas con su radio: la primera es el tronco."""
    L = []
    for c in cadenas(N, Pa, r):
        R = r[c].copy()
        if len(c) > 1 and Pa[c[1]] == c[0] and r[c[0]] > r[c[1]] * 1.2: R[0] = min(R[0] * .8, R[1] * 1.30)   # nace de una mas gruesa
        L.append((N[c], R))
    return L
def ramas(p, L, m, m2, rmin, tol, lados, tam=1.0, cambio=.03, saltea=1):
    """Ramas (sin el tronco si saltea = 1): m corteza de las gruesas, m2 de las finas."""
    for P, R in L[saltea:]:
        ok = R >= rmin
        if ok.sum() < 2: continue
        n = int(np.nonzero(ok)[0].max()) + 1; P, R = P[:n], R[:n]; k = simplificar(P, R, tol * max(1, R.max() / .03) ** .4); P, R = P[k], R[k]; g = R.max(); p.tubo(P, R, m if g > cambio else m2, lados[0] if g > .055 else lados[1] if g > .022 else lados[2], tam, tuple(p.flexion(P[[0, -1]])))
def tronco(p, P, R, m, n, tol, tam=1.0, pie=.5, aletas=5, sem=0, hasta=None, bultos=.05):
    """Fuste con la base ensanchada en raices y la superficie apenas irregular."""
    g = G(sem + 99); f = g.random(4) * TAU
    if hasta is not None: k = max(2, int((R >= hasta).sum())); P, R = P[:k], R[:k]
    if p.q < 2 and P[1][2] - P[0][2] > .3: z = np.array((-.12, .06, .22, .5) if p.q == 0 else (-.12, .25)); i = P[:, 2] > z[-1] + .12; P = np.concatenate([np.stack([np.interp(z, P[:, 2], P[:, c]) for c in (0, 1)] + [z], 1), P[i]]); R = np.concatenate([np.full(len(z), R[1]), R[i]])
    k = simplificar(P, R, tol); k[:4 if p.q == 0 else 2] = True; P, R = P[k], R[k]; q = P[:, 2]
    def b(a, i): z = max(q[i], 0.0); w = math.exp(-z / .16); return 1 + pie * w * (.55 + .45 * math.cos(a * aletas + f[0] + .6 * math.sin(a * 2 + f[1]))) + .12 * math.exp(-z / .7) + bultos * (math.sin(a * 2 + f[2] + z * 1.3) + .6 * math.sin(a * 3 + f[3] - z * 2.1))
    p.tubo(P, R, m, n, tam, (0, float(p.flexion(P[-1]))), base=b if p.q < 2 else None, punta=False)

# ================================================================= hojas
def brotes(g, N, Pa, r, h, n, fino, zmin=0.0, puntas=2.6):
    """n nacimientos de ramita sobre las ramas mas finas que 'fino' (mas en las puntas): posicion, direccion de la rama."""
    i = np.nonzero((r < fino) & (Pa >= 0) & (N[:, 2] > zmin))[0]; w = np.where(h[i] == 0, puntas, 1.0); i = i[g.choice(len(i), n, p=w / w.sum())]; t = g.random(n)[:, None]; a, b = N[Pa[i]], N[i]; t = np.where(h[i][:, None] == 0, t ** .5, t); return a + (b - a) * t, _uu(b - a)
def orientar(g, p, O, d, sigue=.35, fuera=.38, azar=.60, cae=0.0, mira=.90, cielo=.12, giro=.40, adentro=.12, baja=-.22):
    """Hacia donde crece cada ramita (Y; nunca mas para abajo que 'baja') y como se acuesta (X): d rama madre, 'fuera' de la copa, 'cae' por el peso; la cara mira afuera y al cielo."""
    n = len(O); af = p.afuera(O); Y = d * sigue + af * fuera + g.normal(size=(n, 3)) * azar - UP * cae; k = (Y * af).sum(1, keepdims=True); Y = _uu(Y + af * np.maximum(0, adentro - k)); Y[:, 2] = np.maximum(Y[:, 2], baja); Y = _uu(Y); no = _uu(af * mira + UP * cielo + g.normal(size=(n, 3)) * giro); return np.cross(Y, perp(Y, no)), Y
def despeja(O, X, Y, z, medio=False):
    """Sube las ramitas que colgarian por debajo de z (la gente pasa caminando por debajo)."""
    lo = O[:, 2] - np.abs(X[:, 2]) * .4 + (-np.abs(Y[:, 2]) * .4 if medio else np.minimum(0, Y[:, 2]) * .9); return O + UP * np.clip(z - lo, 0, .9)[:, None]
def tonos(g, p, ce, R, claro=.30, oscuro=.22):
    """0 normal, 1 clara (arriba y afuera), 2 oscura (adentro)."""
    d = np.linalg.norm((ce - p.centro) / p.radio, axis=1); s = d * .8 + (ce[:, 2] - p.centro[2]) / p.radio[2] * .35 + g.normal(size=len(ce)) * .22; a, b = np.quantile(s, (oscuro, 1 - claro)); return np.where(s > b, 1, np.where(s < a, 2, 0))
def lejanas(g, p, ce, k, tam, cel, mats, ton, area, canto=.42, giro=.35, arr=.2, cuelga=False, paso=0.0):
    """Racimos grandes para los niveles 2 y 3, con la misma silueta: canto es la parte que va atravesada, para que el borde de la copa no quede ralo;
    area: la de todas las ramitas del nivel 0 (pocas hojas sueltas no se vuelven un manchon); cuelga: ramitas que caen."""
    c, i = agrupar(g, ce, k); t = np.array([np.sqrt(((ce[i == j] - c[j]) ** 2).sum(1).mean()) if (i == j).sum() > 2 else .3 for j in range(k)]); t = np.clip(t, np.median(t) * .7, np.median(t) * 1.5); tm = np.array([np.bincount(ton[i == j], minlength=len(mats)).argmax() if (i == j).any() else 0 for j in range(k)])
    af = p.afuera(c); no = _uu(np.where(g.random(k)[:, None] < canto, np.cross(af, g.normal(size=(k, 3))), af + UP * .25 + g.normal(size=(k, 3)) * giro)); y = perp(no, UP + g.normal(size=(k, 3)) * .5) if not cuelga else _uu(g.normal(size=(k, 3)) * .22 - UP); x = np.cross(y, perp(y, no)); e = (np.minimum(t * tam * (1.14 if p.q == 2 else 1.20), math.sqrt((1.5 if p.q == 2 else 1.9) * area / k)) * g.uniform(.9, 1.12, k))[:, None]
    for j, m in enumerate(mats):
        w = tm == j
        if w.any(): p.tarjetas(despeja(c[w], x[w] * e[w], y[w] * e[w], paso, True), x[w] * e[w], y[w] * e[w], cel if np.ndim(cel) == 1 else np.asarray(cel)[g.integers(0, len(cel), w.sum())], m, .85, arr, (.55, .85), giros=not cuelga, medio=True, vol=False)

# ================================================================= arbol de hoja ancha
def frondoso(H, W, sem, libre, perf, masas, rm, r0, hojas, mats, guia=.72, el=(42, 68), limbos=8, corteza="corteza_gris", corteza2=None, n=(1100, 810, 310, 56), tam=.66, lejos=None, lejos_tam=(3.4, 3.6), paso=.36, muere=.55, k_at=17,
             fino=.022, inclina=.12, tronco_=(10, 7, 5, 3), lados=((6, 4, 3), (4, 3, 3), (3, 3, 3), (3, 3, 3)), rmin=(.0085, .020, .045, .09), tol=(.030, .07, .14, .3), blando=.72, doblez=.25, dobla=1.0, ori={}, rp=.0075, achata=.85, hacia=.86, tam_c=1.0,
             bajo=.25, flores=None, terco=.35, ruido=.2, trop=(0, 0, .04), pie=.5, bultos=.045, peso=.55, extra=None, claro=.30, oscuro=.22, sale=.42, z_masas=(.02, .98), pot=1.0, peso_col=1.0, rel=0, orden=None, pasa=2.12):
    """Arbol de tronco y copa por masas. perf(t): medio ancho relativo a W/2; hojas: [(capa, celda, proporcion, escala)]; mats: (normal, clara, oscura);
    n: tarjetas por nivel; flores: dict(n, celdas, mats, tam, lejos, arriba) para las que florecen."""
    memo = {}; HO = [(celda(a, b), w, e) for a, b, w, e in hojas]
    def f(p):
        p.H = H; R = W / 2 - tam * sale; z0 = libre - bajo; HM_ = H - tam * sale * .9; p.centro = np.array((0, 0, z0 + (H - z0) * .42)); p.radio = np.array((R, R, (H - z0) * .56)); p.peso = peso; q = p.q
        if not memo:
            g = G(sem); c, r = masas(g) if callable(masas) else masas_en(g, masas, z0, HM_, R, perf, rm, hacia, achata, z_masas, pot); a = g.random() * TAU; zt = libre + (H - libre) * guia; k = max(4, int(zt / paso)); z = np.linspace(0, 1, k + 1); f0 = g.random(3) * TAU; I = lambda t: inclina * (np.sin(t * 3.0 + f0[0]) - math.sin(f0[0])) * t
            T = np.stack([I(z) * math.cos(a) + .03 * np.sin(z * 9 + f0[1]) * z, I(z) * math.sin(a) + .03 * np.sin(z * 8 + f0[2]) * z, z * zt], 1); T[0, 2] = -.15; A = atractores(g, c, r, k_at, achata); A = np.concatenate([A, c + g.normal(size=c.shape) * .1]); N, Pa, rr, h = esqueleto(g, T, c, r, A, paso, muere, el, limbos, libre, terco, ruido, trop, rp, r0, orden=orden); p.masas = (c, r, cKDTree(c))
            O, d = brotes(g, N, Pa, rr, h, n[0], fino, z0 - .1); X, Y = orientar(g, p, O, d, **ori); es = tam * g.uniform(.80, 1.18, n[0]); w = np.array([x[1] for x in HO]); ti = g.choice(len(HO), n[0], p=w / w.sum()); es = es * np.array([x[2] for x in HO])[ti]; ce = O + Y * (es * .45)[:, None]; memo.update(c=c, r=r, N=N, Pa=Pa, rr=rr, h=h, O=O, X=X, Y=Y, es=es, ti=ti, ce=ce, L=cadenas_de(N, Pa, rr), ton=tonos(g, p, ce, r, claro, oscuro))
            if flores: F = flores; m = F["n"][0]; O, d = brotes(g, N, Pa, rr, h, m * 3, F.get("fino", fino), z0 - .1, 4.0); af = p.afuera(O); s = (O[:, 2] - p.centro[2]) / p.radio[2] * F.get("arriba", .3) + np.linalg.norm((O - p.centro) / p.radio, axis=1) * F.get("afuera", .5) + g.normal(size=3 * m) * F.get("mezcla", .35); i = np.argsort(-s)[:m]; g.shuffle(i); O, d = O[i], d[i]; X, Y = orientar(g, p, O, d, **F.get("ori", {})); C_ = [(celda(a, b), w, e) for a, b, w, e in F["hojas"]]; w = np.array([x[1] for x in C_]); fi = g.choice(len(C_), m, p=w / w.sum()); e = F["tam"] * g.uniform(.80, 1.18, m) * np.array([x[2] for x in C_])[fi]; memo.update(FO=O, FX=X, FY=Y, fe=e, fi=fi, FC=C_, fce=O + Y * (e * .45)[:, None], ft=(g.random(m) < F.get("clara", .4)).astype(int))
        M = memo; p.masas = (M["c"], M["r"], cKDTree(M["c"])); g = G([sem, q]); L = M["L"]; c2 = corteza2 or corteza
        tronco(p, *L[0], corteza, tronco_[q], (.03, .05, .1, .4)[q], tam_c, pie, sem=sem, hasta=rmin[q], bultos=bultos); ramas(p, L, corteza, c2, rmin[q], tol[q], lados[q], tam_c)
        p.vol.append((M["ce"], M["es"] ** 2 * .75 * peso_col))
        if flores: p.vol.append((M["fce"], M["fe"] ** 2 * .75 * peso_col))
        def capa(O, X, Y, es, ti, ton, C_, ms, k, crece, bl, dob, ple=doblez, arr=.12):
            o, e = O[:k], (es[:k] * crece)[:, None]; cs = np.array([c[0] for c in C_])[ti[:k]]; an = np.array([(c[0][2] - c[0][0]) / (c[0][3] - c[0][1]) for c in C_])[ti[:k]][:, None]; x, y = X[:k] * e * np.minimum(an, 1), Y[:k] * e / np.maximum(an, 1); o = despeja(o, x, y, pasa); do = g.random(k) < dob
            for j, m in enumerate(ms):
                for D in (True, False):
                    w = (ton[:k] == j) & (do == D); p.ramitas(o[w], x[w], y[w], cs[w], m, pliegue=ple if D else 0.0, blando=bl, arriba=arr, ao=(.86, .86, 1, 1))
        if q <= 1:
            capa(M["O"], M["X"], M["Y"], M["es"], M["ti"], M["ton"], HO, mats, n[q], 1.0 if q == 0 else (n[0] / n[1]) ** .5 * 1.03, blando, dobla if q == 0 else 0)
            if flores: capa(M["FO"], M["FX"], M["FY"], M["fe"], M["fi"], M["ft"], M["FC"], flores["mats"], flores["n"][q], 1.0 if q == 0 else (flores["n"][0] / flores["n"][1]) ** .5 * 1.03, flores.get("blando", .75), flores.get("dobla", .85) if q == 0 else 0, .24, .55)
        else:
            lj = [celda(*x) for x in (lejos or [("hojas_ciudad", "copa")])]
            if n[q]: lejanas(g, p, M["ce"], n[q], lejos_tam[q - 2], lj, mats, M["ton"], (M["es"] ** 2).sum(), cuelga=ori.get("cae", 0) > .5, paso=pasa)
            if flores and flores["n"][q]: lejanas(g, p, M["fce"], flores["n"][q], flores.get("lejos_tam", lejos_tam)[q - 2], [celda(*x) for x in flores["lejos"]], flores["mats"], M["ft"], (M["fe"] ** 2).sum(), arr=.55, paso=pasa)
        if extra: extra(p, M, g)
    return f

# ================================================================= coniferas
def abeto(H, W, sem, r0=.15, vueltas=27, cola=.35, HA=("hojas_ciudad_fria", "hojas_ciudad", "hojas_ciudad_oscuro")):
    """Cono de ramas en pisos: las de abajo largas, caidas y con la punta para arriba; sobre cada rama van ramitas planas y por debajo cuelgan cortinas."""
    def f(p):
        q = p.q; p.H = H; g = G(sem); R = W / 2; p.centro = np.array((0, 0, H * .30)); p.radio = np.array((R * .9, R * .9, H * .62)); p.masas = None; k = 14; z = np.linspace(0, 1, k); P = np.stack([.05 * np.sin(z * 7) * z, .05 * np.sin(z * 6 + 1) * z, z * (H - .25)], 1); P[0, 2] = -.12; r = r0 * (1 - z) ** .9 + .010; tronco(p, P, r, "corteza_abeto", (9, 6, 4, 3)[q], (.02, .05, .1, .5)[q], 1.0, .35, sem=sem, bultos=.04)
        O, X, Y, E, Z, Q = [], [], [], [], [], []; a = g.random() * TAU; cel = (celda("hojas_ciudad", "abeto"), celda("hojas_ciudad", "abeto2")); K = []
        for i in range(vueltas):
            t = (i + .15) / vueltas; zb = cola + (H - cola - .35) * t ** .94; w = R * (1 - t) ** .86 * (1 + .10 * math.sin(i * 2.7)) + .10; m = max(3, int(round(mezcla(8.0, 4.0, t))))
            for j in range(m):
                a += TAU / m + g.normal() * .16; L = w * g.uniform(.80, 1.10); el = mezcla(-.20, .75, t ** 1.3) + g.normal() * .06; b = np.array([np.interp(zb + g.normal() * .10, P[:, 2], P[:, c]) for c in (0, 1)] + [zb + g.normal() * .10]); n = 5; d = az(a, el); pt = [b]
                for u in range(n): d = _u(d + (0, 0, (-.10 if u < 2 else .16) * (1 - t)) + g.normal(size=3) * .03); pt.append(pt[-1] + d * L / n)
                K.append((np.array(pt), L, t, a))
        tot = sum(k[1] for k in K); p.vol.append((np.concatenate([k[0][1:] for k in K]), np.concatenate([np.full(5, k[1] * .16) for k in K])))
        for pt, L, t, a in K:
            if q == 0 or (q == 1 and L > .8): p.tubo(pt[[0, 3, 5]] if q == 0 else pt[[0, 5]], np.array((.012 + .010 * L, .008 + .005 * L, .004))[: 3 if q == 0 else 2], "corteza_abeto", 3, 1.0, (.05, .7))
            lado = np.array((-math.sin(a), math.cos(a), 0)); es = (.72, 1.02, 1.55, 0)[q]; n = max(1, int(math.ceil(L / (es * .62)))) if es else 0
            for u in range(n):   # ramitas planas a lo largo de la rama, la ultima llega a la punta
                w = L - es * .86 * g.uniform(.95, 1.05) - (n - 1 - u) * es * .52; w = max(w, -.10); s = np.clip(w / L, 0, .8) * 5; c = min(4, int(s)); o = mezcla(pt[c], pt[c + 1], s - c); d = _u(pt[min(5, c + 2)] - pt[c]); e = es * g.uniform(.88, 1.12) * mezcla(1.0, .72, t); gi = g.normal() * .22; x = _u(lado + UP * gi + d * g.normal() * .15); O.append(o); X.append(x * e); Y.append((d + UP * g.normal() * .06) * e); Z.append(0); Q.append(g.random() * .6 + .5 * (w / L > .4) + .3 * t)
                if (q == 0 and L > .45) or (q == 1 and L > 1.1 and u == 0): e2 = e * g.uniform(.62, .85); O.append(o + d * e * .35); X.append(_u(d + lado * g.normal() * .5) * e * .95); Y.append(_u(-UP + az(a) * .30 + g.normal(size=3) * .12) * e2); Z.append(1); Q.append(g.random() * .5)
        for i in range((5, 4, 3, 0)[q]): an = i * TAU / 5; O.append(P[-1] - UP * .55); X.append(az(an) * .42); Y.append((UP + az(an + 1.3) * .22) * .75); Z.append(0); Q.append(.9)
        if q == 3:   # cono de tarjetones
            for i in range(44): t = 1 - ((i + .5) / 44) ** .55; zc = cola + (H - cola) * t; a = i * 2.39996; w = R * (1 - t) ** .86; e = mezcla(1.95, .9, t); w *= .90; O.append(np.array((math.cos(a) * w * .25, math.sin(a) * w * .25, zc))); X.append(np.array((-math.sin(a), math.cos(a), 0)) * e); Y.append(_u(az(a, -.55)) * max(w * 1.05, .5)); Z.append(0); Q.append(g.random())
        O, X, Y, Z, Q = np.array(O), np.array(X), np.array(Y), np.array(Z), np.array(Q); C2 = np.array(cel)[Z]; ton = np.where(Q > .92, 1, np.where(Q < .22, 2, 0)); do = (g.random(len(O)) < (.45 if q == 0 else 0)) & (Z == 0)
        for j, m in enumerate(HA):
            for D in (True, False): w = (ton == j) & (do == D); p.ramitas(O[w], X[w], Y[w], C2[w], m, pliegue=-.10 if D else 0.0, blando=.55, arriba=.30, ao=(.80, .80, 1, 1), frente=(UP * 1.0 + p.afuera(O[w] + Y[w] * .5) * .8))
    return f
def cipres(H, W, sem, n=(1180, 760, 300, 60), HA=("hojas_ciudad", "hojas_ciudad_claro", "hojas_ciudad_oscuro")):
    """Columna apretada de penachos verticales, con hendiduras de arriba abajo."""
    pf = curva([(0, .55), (.05, .80), (.15, .95), (.32, 1.0), (.55, .90), (.75, .66), (.88, .40), (.96, .20), (1, .06)])
    def f(p):
        q = p.q; p.H = H; g = G(sem); R = W / 2; p.centro = np.array((0, 0, H * .42)); p.radio = np.array((R, R, H * .60)); p.masas = None; p.tubo([(0, 0, -.12), (0, 0, .10), (0, 0, .5), (.02, 0, H * .7)], [.17, .13, .11, .03], "corteza_gris", (8, 5, 3, 3)[q], 1.0, (0, .1)); m = 1600; u = np.sort(g.random(m)); t = np.interp(u, np.cumsum(pf(np.linspace(0, 1, 200)) + .10) / (pf(np.linspace(0, 1, 200)) + .10).sum(), np.linspace(0, 1, 200)); a = g.random(m) * TAU; lob = 1 + .10 * np.sin(a * 5 + t * 5) + .07 * np.sin(a * 3 - t * 9 + 2); ra = (pf(t) * R - .13).clip(.02) * lob * g.uniform(.62, 1.0, m) ** .6; O = np.stack([np.cos(a) * ra, np.sin(a) * ra, .12 + t * (H - .75)], 1); i = g.permutation(m); O, a, t = O[i], a[i], t[i]; af = np.stack([np.cos(a), np.sin(a), a * 0], 1); Y = _uu(UP + af * .20 * (1 - t)[:, None] + g.normal(size=(m, 3)) * (.10, .10, .02)); no = _uu(af + g.normal(size=(m, 3)) * .42); X = np.cross(Y, perp(Y, no)); es = g.uniform(.82, 1.18, m) * mezcla(1.0, .72, t)
        p.vol.append((O[:n[0]] + Y[:n[0]] * .3, np.full(n[0], .20))); k = n[q]; e = (1.0, 1.22, 1.95, 3.0)[q]; c = np.tile(celda("hojas_ciudad", "cipres"), (k, 1)); s = g.random(k) + np.linalg.norm(O[:k, :2], axis=1) / (pf(t[:k]) * R + .05) * .5; ton = np.where(s > 1.22, 1, np.where(s < .55, 2, 0)); do = g.random(k) < (.38 if q == 0 else 0); xx, yy = X[:k] * (es[:k] * .46 * e)[:, None], Y[:k] * (es[:k] * .68 * mezcla(1, e, .8))[:, None]; o = O[:k] - (UP * .15 * (e - 1)); o[:, 2] = np.minimum(o[:, 2], H - yy[:, 2] * .93)
        if q == 3: xx = xx * .62
        for j, m_ in enumerate(HA):
            for D in (True, False): w = (ton == j) & (do == D); p.ramitas(o[w], xx[w], yy[w], c[w], m_, fx=.25 * t[:k][w], punta=.55, pliegue=.14 if D else 0.0, blando=.78, arriba=.10, ao=(.72, .72, 1, 1))
        nr = (26, 16, 10, 4)[q]; a = g.random(nr) * TAU; tt = (np.arange(nr) + .5) / nr * .9; X = np.stack([np.cos(a), np.sin(a), a * 0], 1) * (pf(tt) * W * .62)[:, None]; Y = np.tile(UP * (1.0, 1.3, 1.9, 3.2)[q], (nr, 1)); p.tarjetas(np.stack([a * 0, a * 0, tt * (H - 1.2)], 1), X, Y, celda("hojas_ciudad", "cipres"), HA[2], .8, .1, (.05, .2), vol=False, ao=.55)
    return f

# ================================================================= palmas de hoja en pluma
def fronda(p, b, d0, L, cel, m, ancho, cae, ns, na=2, cuelga=(.25, .75), planos=(0.0,), fx=(.25, 1.0), rollo=0.0, desde=.18, mr="capitel_palma", rr=(.030, .006), blando=.35, ao=None):
    """Hoja pinnada: nervio que se arquea y dos medias laminas (la celda trae media hoja con el nervio en u0). cuelga: angulo de los foliolos hacia abajo
    junto al nervio y en la punta; planos: angulos extra para hojas de foliolos en varias direcciones."""
    u0, v0, u1, v1 = cel; t = np.linspace(0, 1, ns + 1); D = _u(np.asarray(d0, float)); P, T = [np.asarray(b, float)], [D]
    for i in range(ns): D = _u(D - UP * cae / ns * (.45 + 1.1 * t[i]) * max(.18, math.hypot(D[0], D[1]))); P.append(P[-1] + D * L / ns); T.append(D)
    P, T = np.array(P), np.array(T); h = np.array((d0[0], d0[1], 0)); h = _u(h) if np.linalg.norm(h) > .05 else np.array((1., 0, 0)); S0 = np.cross(h, UP); S = _uu(S0 * math.cos(rollo) + np.cross(T, S0) * math.sin(rollo)); N = _uu(np.cross(S, T)); w = ancho * np.interp(t, (0, .06, .2, 1), (.4, .75, 1, 1)); f = mezcla(fx[0], fx[1], t); i0 = desde
    k = t >= i0 - 1e-6; tv = np.clip((t - i0) / (1 - i0), 0, 1); k = np.nonzero(k)[0]; k = k if t[k[0]] <= i0 + 1e-6 else np.concatenate([[k[0] - 1], k])
    for pl in planos:
        for sg in (1, -1):
            G_, U_, N_ = [], [], []; c = P.copy()
            for a in range(na + 1):
                x = a / na; ang = mezcla(cuelga[0], cuelga[1], (a - .5) / max(1, na - 1) if na > 1 else .5) - pl
                if a: c = c + (S * sg * math.cos(ang) - N * math.sin(ang)) * (w / na)[:, None] + T * (w / na * .0)[:, None]
                G_.append(c.copy()); U_.append(np.stack([np.full(ns + 1, mezcla(u0, u1, x)), mezcla(v0, v1, tv)], 1)); N_.append(N * math.cos(ang * .8) + S * sg * math.sin(ang * .8))
            G_, U_, N_ = (np.stack(z, 1)[k] for z in (G_, U_, N_)); ge = np.cross(G_[1:, 1] - G_[:-1, 0], G_[1:, 0] - G_[:-1, 1]).mean(0)
            if ge @ N_.mean((0, 1)) < 0: G_, U_, N_ = G_[:, ::-1], U_[:, ::-1], N_[:, ::-1]
            fl = np.broadcast_to(f[k][:, None], G_.shape[:2]).copy(); N_ = _uu(_uu(N_) * (1 - blando) + p.afuera(G_.reshape(-1, 1, 3)).reshape(G_.shape) * blando + UP * .15); p.lamina(G_, U_, m, fl, N_, None if ao is None else np.full(G_.shape[:2], ao))
    if mr and p.q < 2: j = np.unique(np.r_[np.arange(0, ns + 1, 2 if p.q == 0 else 3), ns]); p.tubo(P[j], mezcla(rr[0], rr[1], t[j]), mr, 3, 1.0, (fx[0], fx[1]))
    c = P[k]; p.vol.append((c, np.full(len(c), L * ancho * 1.1 / len(c)))); return P
def bola(p, c, r, m, n=6, k=4, ao=1.0, eje=(0, 0, 1), fx=.2, largo=1.0):
    """Esfera de pocas caras (cocos, frutas)."""
    z = _u(np.asarray(eje, float)); x = _u(np.cross(z, (.3, .9, .2))); y = np.cross(z, x); a = np.linspace(0, TAU, n + 1); b = np.linspace(.12, math.pi - .12, k + 1); V_ = np.array([[x * math.cos(i) * math.sin(j) + y * math.sin(i) * math.sin(j) + z * math.cos(j) * largo for i in a] for j in b]); N = _uu(V_); q = lambda Z: np.stack([Z[1:, :-1], Z[1:, 1:], Z[:-1, 1:], Z[:-1, :-1]], 2).reshape(-1, 4, 3); p.caras(q(np.asarray(c) + V_ * r), q(N), np.zeros((n * k, 4, 2)) + .1, m, fx, ao)
def palma_coco(H, sem, r0=.135, lado=1.9, n=31, L=4.0):
    """Cocotero: tronco fino que sale inclinado y se endereza, anillado y con la base hinchada; hojas largas arqueadas con los foliolos colgando; cocos."""
    def f(p):
        q = p.q; p.H = H; g = G(sem); a0 = g.random() * TAU; k = 17; z = np.linspace(0, 1, k); zt = H - 1.75; ex = lambda t: np.stack([math.cos(a0) * lado * (1 - (1 - t) ** 2.0) + .05 * np.sin(t * 9), math.sin(a0) * lado * (1 - (1 - t) ** 2.0) + .05 * np.sin(t * 7 + 1), t * zt], -1); P = ex(z); P[0, 2] = -.15; off = P[0, :2].copy(); r = r0 * (1.0 - .24 * z + .85 * np.exp(-z * zt / .30) + .25 * np.exp(-z * zt / .9)) * (1 + .018 * np.sin(z * 60)); s = (np.arange(k), [0, 1, 2, 4, 7, 10, 13, 16], [0, 1, 6, 11, 16], [0, 8, 16])[q]; p.tubo(P[s], r[s], "corteza_palma", (12, 8, 5, 3)[q], 1.0, (0, .28)); T = P[-1]; p.centro = T + (0, 0, .2); p.radio = np.array((3.2, 3.2, 2.6)); p.masas = None; HT_ = ("hojas_tropical", "hojas_tropical_claro", "hojas_tropical_seca"); cel = celda("hojas_tropical", "coco"); cel = (0.0, cel[1], cel[2], cel[3])
        p.tubo([T - UP * .15, T + UP * .25, T + UP * .75], [r[-1] * 1.05, r[-1] * 1.25, .03], "corteza_palma", (8, 6, 4, 3)[q], 1.0, (.25, .3))
        m = (n, n, int(n * .8), 13)[q]; ns, na = ((9, 2), (5, 2), (3, 1), (2, 1))[q]
        for i in range(m):
            t = (i + .5) / m; a = i * 2.39996 + g.normal() * .15; el = mezcla(1.35, -.42, t ** .80) + g.normal() * .08; l = L * mezcla(.72, 1.0, min(1, t * 2.6)) * g.uniform(.92, 1.05); se = t > .955; ml = HT_[2] if se else HT_[1] if (t < .22 or g.random() < .18) else HT_[0]; ca = mezcla(.75, 1.55, t ** .7) * g.uniform(.88, 1.12); cu = (mezcla(-.25, .50, min(1, t * 1.8)), mezcla(.25, 1.20, min(1, t * 1.6))); fronda(p, T + UP * mezcla(.42, .0, t) + az(a) * .09, az(a, el), l, cel, ml, .74 * mezcla(.82, 1.0, min(1, t * 3)) * (1 if q < 2 else 1.1), ca, ns, na, cu, (0.0,), (.28, 1.0), g.normal() * .22, .20)
        for i in range(3 if q == 0 else 2 if q == 1 else 0): a = 2.1 + i * 2.2; fronda(p, T - UP * .05 + az(a) * .10, az(a, -1.0), L * .8, cel, HT_[2], .55, .5, 5 if q == 0 else 3, 1, (.9, 1.3), (0.0,), (.28, .9), .4, .15)   # hojas secas que cuelgan
        nc = (13, 8, 4, 0)[q]
        for i in range(nc): a = i * 2.39996 + 1; d = az(a, -.35 - .25 * (i % 3)); c = T + UP * .02 + d * (.30 + .05 * (i % 3)) - UP * .06 * (i % 4); bola(p, c, .125 * g.uniform(.85, 1.1), "coco_fruta", (7, 5, 4, 3)[q], (4, 3, 2, 2)[q], .75, d, .3, 1.18)
    return f
def palma_real(H, W, sem, n=20):
    """Palma real: columna lisa y gris apenas panzona, capitel verde lustroso y hojas plumosas en varios planos."""
    def f(p):
        q = p.q; p.H = H; g = G(sem); zc = H * .665; k = 14; z = np.linspace(0, 1, k); r = .235 * np.interp(z, (0, .03, .10, .35, .55, .8, 1), (1.45, 1.20, 1.05, 1.12, 1.10, .94, .80)); P = np.stack([.03 * np.sin(z * 4), .02 * np.sin(z * 5 + 1), z * zc], 1); P[0, 2] = -.15; s = (np.arange(k), [0, 1, 2, 5, 7, 10, 13], [0, 2, 6, 13], [0, 13])[q]; p.tubo(P[s], r[s], "corteza_palma_real", (16, 10, 6, 4)[q], 2.4, (0, .16)); T = P[-1]; h = H * .125; zz = np.linspace(0, 1, 7); s = (np.arange(7), [0, 1, 3, 6], [0, 2, 6], [0, 6])[q]; rr = .235 * np.interp(zz, (0, .06, .25, .6, 1), (.84, .98, .92, .62, .40)); p.tubo(np.stack([T[0] + zz * 0, T[1] + zz * 0, T[2] - .02 + zz * h], 1)[s], rr[s], "capitel_palma", (14, 9, 6, 4)[q], 1.0, (.16, .22)); T = T + UP * h; p.centro = T + (0, 0, .1); p.radio = np.array((2.4, 2.4, 2.1)); p.masas = None; cel = celda("hojas_tropical", "real"); cel = (.1875 + .4 / 1024, *cel[1:]); HT_ = ("hojas_tropical", "hojas_tropical_claro"); m = (n, n, n - 2, 12)[q]; ns, na = ((8, 2), (5, 1), (3, 1), (2, 1))[q]; L = W * .5 * 1.36
        for i in range(m):
            t = (i + .5) / m; a = i * 2.39996 + g.normal() * .14; el = mezcla(1.42, .22, t ** .72) + g.normal() * .07; l = L * mezcla(.80, 1.0, min(1, t * 3)) * g.uniform(.93, 1.05); ca = mezcla(.55, 1.85, t ** .8) * g.uniform(.9, 1.1); fronda(p, T - UP * mezcla(-.05, .14, t) + az(a) * .05, az(a, el), l, cel, HT_[int(t < .3 or g.random() < .25)], .60 if q < 2 else .66, ca, ns, na, (.05, .75), (.42, -.38) if q < 2 else (.0,), (.22, 1.0), g.normal() * .25, .12, rr=(.034, .005))
        p.tubo([T, T + UP * H * .10, T + UP * H * .205], [.045, .030, .006], "capitel_palma", (6, 4, 3, 3)[q], 1.0, (.2, .6))   # la hoja nueva, todavia cerrada
    return f

# ================================================================= jardin
def seto(L, A, H, sem, n=(400, 142, 38, 0), HA=("hojas_ciudad", "hojas_ciudad_claro", "hojas_ciudad_oscuro")):
    """Modulo de seto podado: una caja de follaje oscuro y encima ramitas acostadas sobre las caras, mas claras donde brota el borde de arriba. El reparto se
    repite cada L metros a lo largo de X (lo que sale por una punta entra por la otra), asi una fila no muestra juntas; las puntas tambien van tapadas."""
    CE = [("peral", .5), ("tilo", .28), ("copa_rala", .22)]
    def f(p):
        q = p.q; p.H = H * 3; g = G([sem, min(q, 2)]); p.masas = None; p.centro = np.array((0, 0, H * .35)); p.radio = np.array((L * 3, A * .62, H * .78)); cel = np.array([celda("hojas_ciudad", c) for c, _ in CE]); s = CEL0("hojas_ciudad", "cipres" if q == 2 else "copa"); b0 = (.30, .30, .27, .14)[q]; b1 = 1 - b0; hx, hy, h = L / 2, A / 2 - (.055, .075, .085, .0)[q], H - (.06, .10, .115, .0)[q]
        U = lambda x0, x1, y0, y1: np.array([[(mezcla(s[0], s[2], x), mezcla(s[1], s[3], y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]]); m0, a0 = (HA[2], .62) if q < 2 else (HA[1], .95) if q == 2 else (HA[0], .86)
        for sg in (-1, 1):   # caja: costados, puntas y tapa con el centro macizo de la celda 'copa'
            hb = hy - (.07 if q < 3 else 0); ao = np.array((a0 * .45, a0 * .45, a0, a0))
            p.caras(np.array([[(hx * sg, sg * hb, -.05), (-hx * sg, sg * hb, -.05), (-hx * sg, sg * hy, h), (hx * sg, sg * hy, h)]]), _u(np.array((0, sg, .25))), U(b0, b1, b0, b1), m0, (0, 0, .12, .12), ao)
            p.caras(np.array([[(sg * hx, -hb * sg, -.05), (sg * hx, hb * sg, -.05), (sg * hx, hy * sg, h), (sg * hx, -hy * sg, h)]]), _u(np.array((sg, 0, .25))), U(.40, .60, b0, b1), m0, (0, 0, .12, .12), ao)
        p.caras(np.array([[(-hx, -hy, h), (hx, -hy, h), (hx, hy, h), (-hx, hy, h)]]), UP, U(b0, b1, .40, .60), HA[0] if q < 2 else HA[1], .12, .80 if q < 2 else .95); p.vol.append((np.array([(x, y, z) for x in np.linspace(-L, L, 9) for y in (-A / 4, A / 4) for z in np.linspace(.1, H - .15, 5)]), np.full(90, .12)))
        m = n[q]
        if not m: return
        ar = np.array((L * H, L * H, L * A * 1.5, A * H * .42, A * H * .42)); k = np.floor(np.cumsum(ar) / ar.sum() * m + .5).astype(int); ca = np.searchsorted(k, np.arange(m), side="right"); O, N = np.zeros((m, 3)), np.zeros((m, 3)); e = (.205, .30, .40, 1)[q] * g.uniform(.80, 1.20, m)
        for c in range(5):   # reparto parejo (sucesion de dos numeros) en cada cara
            w = np.nonzero(ca == c)[0]; t = np.arange(len(w)); u, v = (g.random() + t * .7548777) % 1, (g.random() + t * .5698403) % 1; x, z = (u - .5) * L, .02 + v ** 1.12 * (H - .05)
            if c < 2: sg = 2 * c - 1; O[w] = np.stack([x, np.full(len(w), sg * (hy + .012)), z], 1); N[w] = np.stack([u * 0, u * 0 + sg, .10 + .9 * suave(.84, 1, v)], 1)
            elif c == 2: y = (v - .5) * 2 * hy; O[w] = np.stack([x, y, np.full(len(w), h + .010)], 1); N[w] = np.stack([u * 0, y / A * 1.6, u * 0 + 1], 1)
            else: sg = 7 - 2 * c; O[w] = np.stack([np.full(len(w), sg * (hx - .01)), (u - .5) * 2 * hy, z], 1); N[w] = np.stack([u * 0 + sg, u * 0, u * 0 + .1], 1)
        N = _uu(_uu(N) + g.normal(size=(m, 3)) * .30); Y = perp(N, UP * .75 + g.normal(size=(m, 3)) * .75); Y = _uu(Y + N * g.uniform(.05, (.42, .30, .16, .1)[q], m)[:, None]); X = np.cross(Y, perp(Y, N)); O = O - Y * (e * .40)[:, None]; w = np.nonzero(O[:, 2] < -.02)[0]; O[w, 2] = -.02; al = (O + Y * (e * .5)[:, None])[:, 2] / H; t = g.random(m) * .7 + al * .42; ci = g.choice(3, m, p=[c[1] for c in CE]); do = g.random(m) < (.10 if q == 0 else 0); fx = np.clip(O[:, 2] / H, 0, 1) * .12
        for ml, w in ((HA[0], (t >= .30) & (t < .80)), (HA[1], t >= .80), (HA[2], t < .30)):
            for D in (True, False): z = w & (do == D); p.ramitas(O[z], (X * e[:, None])[z], (Y * e[:, None])[z], cel[ci][z], ml, fx=fx[z], punta=.40, pliegue=.18 if D else 0.0, blando=.25, arriba=.15, ao=(.80, .80, 1, 1), frente=N[z])
    return f
def buganvilia(H, W, sem, n=(112, 60, 20, 8), nf=(176, 84, 27, 11)):
    """Mata de cañas que suben y se vuelcan en cascada, tapada de bracteas fucsia, con la hoja verde asomando adentro y abajo."""
    memo = {}
    def f(p):
        q = p.q; p.H = H * 2; R = W / 2; p.masas = None; p.centro = np.array((0, 0, H * .36)); p.radio = np.array((R, R, H * .62))
        if not memo:
            g = G(sem); K = []; nk = 22
            for i in range(nk):
                a = i * 2.39996 + g.normal() * .2; t = (i + .5) / nk; el = mezcla(1.50, .92, t) + g.normal() * .07; l = H * mezcla(1.02, 1.16, t) * g.uniform(.86, 1.12); d = az(a, el); pt = [np.array((math.cos(a) * .09, math.sin(a) * .09, -.05))]; m = 8
                for j in range(m): d = _u(d - UP * (.02 + .85 * (j / m) ** 2.0) * (.35 + t) + g.normal(size=3) * .07); pt.append(pt[-1] + d * l / m)
                K.append(np.array(pt))
            K = np.array(K); e = .24; rm = np.quantile(np.linalg.norm(K[..., :2], axis=-1).max(1), .85); K[..., :2] *= (R - e) / rm; K[..., 2] *= (H - e * .9) / K[..., 2].max(); K[..., 2] = np.maximum(K[..., 2], np.minimum(.18, K[..., 2] + 1)); memo["K"] = K
        K = memo["K"]; g = G([sem, q])
        for i, c in enumerate(K):
            if q < 2 and (q == 0 or i % 3 == 0): j = [0, 3, 6] if q == 0 else [0, 4]; p.tubo(c[j], np.array((.018, .012, .005))[:len(j)], "corteza_gris", 3, 1.0, (0, .6))
        def pone(k, base, tm, cels, mats, ori, pes, arr):
            g_ = G([sem, k * 0 + len(mats), 7]); N0 = (n if mats[0].startswith("hojas") else nf)[0]; i = g_.integers(0, len(K), N0)[:k]; t = (base + (1 - base) * g_.random(N0) ** pes)[:k]; s = t * 7.999; j = s.astype(int); O = K[i, j] + (K[i, j + 1] - K[i, j]) * (s - j)[:, None]; d = _uu(K[i, j + 1] - K[i, j]); X, Y = orientar(g, p, O, d, **ori); e = tm * g.uniform(.8, 1.2, k); O = O - Y * (e * (0, .04, .32, .45)[q])[:, None]; O = despeja(O, X * e[:, None], Y * e[:, None], -.04); mi = (g.random(k) < .42).astype(int) if len(mats) == 2 else g.choice(3, k, p=(.45, .25, .30)); ci = g.integers(0, len(cels), k); do = g.random(k) < (.45 if q == 0 else 0); C2 = np.array([celda(*c) for c in cels])[ci]; an = (C2[:, 2] - C2[:, 0]) / (C2[:, 3] - C2[:, 1])
            for a, m in enumerate(mats):
                for D in (True, False): w = (mi == a) & (do == D); p.ramitas(O[w], (X * (e * an)[:, None])[w], (Y * e[:, None])[w], C2[w], m, pliegue=.20 if D else 0.0, blando=.6, arriba=arr, ao=(.8, .8, 1, 1))
            if q == 0: p.vol.append((O + Y * (e * .4)[:, None], e * e * .7))
        pone(n[q], .10, (.40, .52, .85, 1.15)[q], [("hojas_ciudad", "peral"), ("hojas_ciudad", "tilo")] if q < 2 else [("hojas_ciudad", "copa_rala")], ("hojas_ciudad", "hojas_ciudad_claro", "hojas_ciudad_oscuro"), dict(sigue=.45, fuera=.45, azar=.60, cae=.05, mira=.9, cielo=.25, giro=.5), .9, .15)
        pone(nf[q], .30, (.44, .62, .95, 1.2)[q], [("flores_arbol", "buganvilia")] if q < 2 else [("flores_arbol", "buganvilia"), ("flores_arbol", "copa_f")], ("flor_fucsia", "flor_fucsia_claro"), dict(sigue=.60, fuera=.45, azar=.50, cae=.10, mira=.9, cielo=.35, giro=.45, baja=-1), .62, .70)
    return f
def cantero(L, A, H, sem):
    """Mancha de flores de jardin: hojas bajas tupidas y matas de margaritas, petunias y espigas de varios colores (las altas atras y al medio)."""
    F = [("margaritas", "flor_blanca", .98), ("petunias", "flor_fucsia", .80), ("espiga_f", "flor_lila", 1.10), ("petunias", "flor_rosa_claro", .82), ("margaritas", "flor_amarilla", .90), ("petunias", "flor_escarlata", .78), ("espiga_f", "flor_blanca", 1.06), ("petunias", "flor_lila_claro", .80)]
    def f(p):
        q = p.q; p.H = 1.2; p.grilla = 256; g = G(sem); p.masas = None; p.centro = np.array((0, 0, -.25)); p.radio = np.array((L * .62, A * .75, H * 1.5)); cr = (1, 1.35, 1.75, 2.3)[q]; al = (1, 1.05, 1.12, 1.2)[q]; N_, K_ = 120, 26
        x, y, a, es, t = g.random(N_) - .5, g.random(N_) - .5, g.random(N_) * TAU, g.uniform(.15, .25, N_), g.random(N_); n = (N_, 34, 11, 5)[q]; x, y, a, es, t = (z[:n] for z in (x, y, a, es, t)); o = np.stack([x * (L - .24), y * (A - .20), np.full(n, -.02)], 1); es = es * np.where(np.abs(x) > .4, .75, 1.0); Y = _uu(np.stack([x * 1.0, y * 1.2, np.full(n, 1.0)], 1) + g.normal(size=(n, 3)) * .28); no = np.stack([np.cos(a), np.sin(a), np.full(n, .45)], 1); X = np.cross(Y, perp(Y, no)); C2 = np.array([celda("hojas_ciudad", c) for c in ("peral", "tilo", "copa_rala")])[g.integers(0, 3, n)]; do = g.random(n) < (.35 if q == 0 else 0)
        for m, w in (("hojas_ciudad", t < .5), ("hojas_ciudad_claro", (t >= .5) & (t < .8)), ("hojas_ciudad_oscuro", t >= .8)):
            for D in (True, False): z = w & (do == D); p.ramitas(o[z], (X * es[:, None] * cr)[z], (Y * es[:, None] * al)[z], C2[z], m, fx=0.0, punta=.6, pliegue=.18 if D else 0.0, blando=.5, arriba=.35, ao=(.55, .55, 1, 1))
        p.vol.append((o + Y * .1, es * es)); k = (K_, 14, 8, 5)[q]; rep = (4, 2, 1, 1)[q]; g = G([sem, 5])
        for i in range(K_):   # cada mata: un manojo de tarjetas del mismo color
            cn, m, e = F[(i * 5 + i // 8) % len(F)]; u, v = (i * .7548777 + .2) % 1, (i * .5698403 + .4) % 1; v = v * .5 + .25 if cn == "espiga_f" else v; cx, cy = (u - .5) * (L - .28), (v - .5) * (A - .20); d = g.normal(size=(4, 8))
            if i >= k: continue
            d = d[:rep]; c2 = np.array(celda("flores_arbol", cn)); an = (c2[2] - c2[0]) / (c2[3] - c2[1]); b = np.stack([cx + d[:, 0] * .045, cy + d[:, 1] * .035, np.full(rep, -.01)], 1); b[:, 0] = np.clip(b[:, 0], -L / 2 + .10, L / 2 - .10); h = H * e * np.clip(.95 + d[:, 2] * .07, .8, 1.06) * al; a = i * 1.7 + np.arange(rep) * math.pi / rep + d[:, 3] * .2; Y = _uu(np.stack([np.full(rep, cx * .5), np.full(rep, cy * .9), np.full(rep, 1.0)], 1) + d[:, 4:7] * .10); no = np.stack([np.cos(a), np.sin(a), np.full(rep, .55)], 1); X = np.cross(Y, perp(Y, no)); p.ramitas(b, X * (h * an * cr * .92)[:, None], Y * h[:, None], np.tile(c2, (rep, 1)), m, fx=0.0, punta=1.0, pliegue=.16 if q == 0 and i % 2 else 0.0, blando=.45, arriba=.60, ao=(.60, .60, 1, 1), frente=_uu(no + UP * .2)); P, N, U, j, fx, ao = p.F[-1]; w = _uu(np.cross(P[:, 1] - P[:, 0], P[:, 3] - P[:, 0]))[:, None] * .006; p.F[-1] = (P + w, N, U, j, fx, ao)
            if q < 3: p.F.append(((P - w)[:, ::-1], (N * (-1, -1, 1))[:, ::-1], U[:, ::-1], j, fx[:, ::-1], ao[:, ::-1]))   # la otra cara, con su propia luz: de atras los petalos se verian pardos
    return f

# ================================================================= lista
HC = ("hojas_ciudad", "hojas_ciudad_claro", "hojas_ciudad_oscuro"); HT = ("hojas_tropical", "hojas_tropical_claro", "hojas_tropical_oscuro"); FA = "flores_arbol"
OVAL = curva([(0, .42), (.08, .66), (.2, .90), (.35, 1.0), (.5, .98), (.65, .86), (.8, .64), (.92, .38), (1, .12)])
GOTA = curva([(0, .50), (.10, .78), (.25, 1.0), (.42, .96), (.6, .76), (.78, .50), (.92, .26), (1, .08)])
BOLA = curva([(0, .60), (.08, .80), (.25, .98), (.42, 1.0), (.6, .92), (.76, .74), (.9, .48), (1, .22)])
ALTA = curva([(0, .40), (.12, .62), (.3, .85), (.5, 1.0), (.7, .92), (.86, .62), (1, .25)])
def sombrilla(n, R, H, z, rm, hondo=.9, borde=.55):
    """Masas de una copa en paraguas: domo playo de altura z en el borde a H en el medio."""
    def f(g):
        C_, r = [], []
        for i in range(n): u = math.sqrt((i + .5) / n); a = i * 2.39996 + g.normal() * .2; e = rm * g.uniform(.85, 1.2); d = max(0, u * R - e * hondo); C_.append((math.cos(a) * d, math.sin(a) * d, mezcla(H - e * borde, z, (d / R) ** 2.0) + g.normal() * .10)); r.append(e)
        return np.array(C_), np.array(r)
    return f
def pisos(g, R, H):
    """Masas de la acacia de sabana: un piso ancho y parejo arriba y tres bandejas mas chicas a los costados, mas abajo."""
    C_, r = [], []
    for i in range(26): u = math.sqrt((i + .4) / 26); a = i * 2.39996 + g.normal() * .2; e = g.uniform(.72, .98); d = max(0, u * R - e * .55); C_.append((math.cos(a) * d + .2, math.sin(a) * d, H - .20 - .10 * (d / R) ** 2 + g.normal() * .05)); r.append(e)
    for a, d, z in ((.7, .72, .80), (2.9, .66, .765), (4.9, .74, .81)):
        for k in range(2): e = g.uniform(.62, .80); C_.append((math.cos(a + k * .40) * R * d, math.sin(a + k * .40) * R * d, H * z + k * .08)); r.append(e)
    return np.array(C_), np.array(r)
HP = [("hojas_ciudad", "platano", .50, 1.0), ("hojas_ciudad", "platano2", .32, .95), ("hojas_ciudad", "copa", .18, 1.55)]
HM = [("hojas_tropical", "mango", .46, 1.0), ("hojas_tropical", "mango2", .36, 1.0), ("hojas_tropical", "copa_t", .18, 1.6)]
CUELGA = dict(sigue=.10, fuera=.16, azar=.20, cae=1.0, mira=.8, cielo=.0, giro=.60, adentro=-9, baja=-1)
ROSA = ("flor_rosa", "flor_rosa_claro")
KP = dict(corteza="corteza_platano", bajo=.0, mats=HC, hojas=HP, lejos=[("hojas_ciudad", "copa")])
ARBOLES = [
    Especie("arbol_platano_a", frondoso(10.5, 6.0, 501, 2.8, OVAL, 19, .98, .155, **KP), 501, (.17, 2.8), paso=.4, k=.40),
    Especie("arbol_platano_b", frondoso(12.3, 6.95, 502, 2.8, OVAL, 23, 1.10, .19, inclina=.2, tam=.76, n=(1000, 800, 310, 56), **KP), 502, (.20, 2.8), paso=.45, k=.38),
    Especie("arbol_peral_a", frondoso(6.4, 3.7, 511, 2.3, GOTA, 23, .42, .062, [("hojas_ciudad", "peral", .72, 1.0), ("hojas_ciudad", "copa_rala", .28, 1.35)], HC, guia=.90, el=(54, 72), corteza="corteza_gris", n=(620, 420, 165, 38), tam=.40, limbos=14, sale=.34, lejos=[("hojas_ciudad", "copa_rala")], paso=.22, muere=.34, k_at=15, fino=.012, tronco_=(8, 6, 4, 3), rmin=(.0045, .010, .022, .04), tol=(.014, .035, .08, .2), rp=.0040, inclina=.06), 511, (.08, 2.3), paso=.25, k=.45),
    Especie("arbol_peral_b", frondoso(7.95, 4.75, 512, 2.3, OVAL, 26, .50, .078, [("hojas_ciudad", "tilo", .74, 1.0), ("hojas_ciudad", "copa_rala", .26, 1.35)], HC, guia=.88, el=(50, 70), corteza="corteza_gris", n=(700, 460, 180, 40), tam=.46, limbos=15, sale=.34, lejos=[("hojas_ciudad", "copa_rala")], paso=.26, muere=.40, k_at=15, fino=.013, tronco_=(8, 6, 4, 3), rmin=(.005, .011, .025, .045), tol=(.016, .04, .09, .2), rp=.0045, inclina=.08), 512, (.10, 2.3), paso=.3, k=.45),
    Especie("arbol_abedul", frondoso(11.3, 4.9, 521, 2.3, curva([(0, .55), (.12, .85), (.3, 1.0), (.5, .90), (.7, .66), (.86, .40), (1, .10)]), 34, .50, .10, [("hojas_ciudad", "abedul", 1.0, 1.0)], HC, guia=.95, el=(48, 66), limbos=20, corteza="corteza_abedul", corteza2="corteza_rama", n=(1000, 660, 250, 46), tam=.52, claro=.50, oscuro=.12, sale=.30, lejos=[("hojas_ciudad", "abedul")], lejos_tam=(4.4, 4.1), paso=.30, muere=.42, k_at=13, fino=.012, rmin=(.005, .012, .03, .05), tol=(.018, .05, .1, .3), rp=.0042, ori=CUELGA, blando=.60, inclina=.15, trop=(0, 0, .08), peso_col=.7), 521, (.11, 2.3), paso=.35, k=.34, piso=.30),
    Especie("arbol_abeto", abeto(12.0, 5.1, 531), 531, (.16, 1.6), paso=.4, k=.55),
    Especie("arbol_cipres", cipres(10.25, 1.62, 541), 541, (.35, 2.5), paso=.25, k=.40, piso=.25),
    Especie("arbol_mango_a", frondoso(7.4, 6.7, 551, 2.3, BOLA, 24, 1.06, .17, HM, HT, guia=.45, el=(28, 60), limbos=9, corteza="corteza_gris", n=(1100, 820, 310, 56), tam=.72, lejos=[("hojas_tropical", "copa_t")], tam_c=1.0, blando=.76), 551, (.19, 2.3), paso=.4, k=.42),
    Especie("arbol_mango_b", frondoso(8.7, 7.9, 552, 2.3, BOLA, 28, 1.26, .22, HM, HT, guia=.45, el=(28, 60), limbos=10, corteza="corteza_gris", n=(960, 800, 320, 58), tam=.89, lejos=[("hojas_tropical", "copa_t")], inclina=.25, blando=.76), 552, (.24, 2.3), paso=.45, k=.38),
    Especie("arbol_flamboyan", frondoso(6.25, 9.1, 561, 2.2, None, sombrilla(25, 4.82, 6.25, 4.0, 1.26), 1.0, .21, [("hojas_tropical", "pluma", 1.0, 1.0)], HT, guia=.05, el=(20, 58), limbos=9, corteza="corteza_lisa", n=(520, 400, 140, 30), tam=.74, lejos=[("hojas_tropical", "pluma")], lejos_tam=(3.0, 3.4), rmin=(.0085, .020, .024, .055), achata=.50, bajo=-1.2, muere=.60, k_at=18, inclina=.3, fino=.020, ori=dict(sigue=.5, fuera=.40, azar=.50, mira=.80, cielo=.30, giro=.50, adentro=.0), trop=(0, 0, .02),
        flores=dict(n=(520, 340, 126, 26), hojas=[(FA, "flamboyan", 1.0, 1.0)], mats=("flor_flamboyan", "flor_escarlata"), tam=.66, lejos=[(FA, "flamboyan"), (FA, "copa_f")], lejos_tam=(3.0, 3.2), arriba=.75, afuera=.35, mezcla=.30, ori=dict(sigue=.25, fuera=.35, azar=.70, mira=.85, cielo=.40, giro=.50, adentro=.0))), 561, (.22, 2.0), paso=.4, k=.42),
    Especie("arbol_maquilishuat_a", frondoso(7.85, 6.4, 571, 2.3, BOLA, 21, .90, .135, [("hojas_tropical", "compuesta", 1.0, 1.0)], HT, guia=.55, el=(38, 66), limbos=9, corteza="corteza_gris", n=(60, 40, 12, 0), tam=.60, lejos=[("hojas_tropical", "compuesta")], paso=.32, muere=.50, rmin=(.0065, .014, .035, .07), tol=(.022, .05, .11, .3), rp=.0055, fino=.015, lados=((6, 4, 3), (4, 3, 3), (3, 3, 3), (3, 3, 3)),
        flores=dict(n=(900, 600, 250, 48), hojas=[(FA, "racimo", .58, 1.0), (FA, "racimo2", .42, 1.0)], mats=ROSA, tam=.60, lejos=[(FA, "copa_f"), (FA, "copa_f2")], arriba=.1, afuera=.5, mezcla=.5, clara=.45)), 571, (.15, 2.3), paso=.4, k=.15, piso=.52),
    Especie("arbol_maquilishuat_b", frondoso(8.9, 6.8, 572, 2.4, OVAL, 22, 1.0, .155, [("hojas_tropical", "compuesta", 1.0, 1.0)], HT, guia=.60, el=(40, 66), limbos=9, corteza="corteza_gris", n=(600, 400, 160, 28), tam=.72, lejos=[("hojas_tropical", "compuesta")], paso=.34, muere=.52, rp=.0065, fino=.017,
        flores=dict(n=(520, 370, 150, 30), hojas=[(FA, "racimo", .62, 1.0), (FA, "racimo2", .38, 1.0)], mats=ROSA, tam=.62, lejos=[(FA, "copa_f"), (FA, "copa_f2")], arriba=.35, afuera=.65, mezcla=.30, clara=.4)), 572, (.17, 2.4), paso=.4, k=.24, piso=.38),
    Especie("arbol_jacaranda", frondoso(8.45, 8.1, 581, 2.4, BOLA, 20, 1.18, .17, [("hojas_tropical", "pluma", 1.0, 1.0)], HT, guia=.35, el=(34, 64), limbos=9, corteza="corteza_gris", n=(330, 220, 80, 14), tam=.72, lejos=[("hojas_tropical", "pluma")], lejos_tam=(3.0, 2.7), achata=.70, muere=.56, rmin=(.0075, .016, .04, .08), rp=.0065, fino=.018, ori=dict(sigue=.6, fuera=.3, azar=.5, mira=.6, cielo=.5, giro=.4),
        flores=dict(n=(730, 520, 220, 44), hojas=[(FA, "panicula", 1.0, 1.0)], mats=("flor_lila", "flor_lila_claro"), tam=.74, lejos=[(FA, "panicula"), (FA, "copa_f2")], arriba=.4, afuera=.6, mezcla=.30, clara=.4, ori=dict(sigue=.45, fuera=.45, azar=.45, cae=-.35, mira=.9, cielo=.15, giro=.45, adentro=.1))), 581, (.19, 2.4), paso=.4, k=.32, piso=.30),
    Especie("arbol_acacia", frondoso(6.3, 8.6, 591, 2.3, None, lambda g: pisos(g, 4.35, 6.3), 1.0, .17, [("hojas_ciudad", "copa_rala", .62, 1.45), ("hojas_ciudad", "tilo", .38, 1.0)], HC, guia=.10, el=(35, 62), limbos=11, corteza="corteza_gris", n=(1260, 680, 280, 50), tam=.42, claro=.42, oscuro=.12, lejos=[("hojas_ciudad", "copa_rala")], lejos_tam=(3.3, 2.9), achata=.17, bajo=-2.2, muere=.46, paso=.32, k_at=19, rp=.0055, fino=.014, inclina=.35, rmin=(.0065, .014, .022, .05), ori=dict(sigue=.6, fuera=.10, azar=.55, mira=.2, cielo=.9, giro=.42, adentro=-.2), trop=(0, 0, .0), peso=.30, dobla=.35, sale=.2), 591, (.19, 2.2), paso=.35, k=.42),
    Especie("arbol_eucalipto", frondoso(15.4, 8.5, 601, 4.6, ALTA, 30, .92, .21, [("hojas_tropical", "eucalipto", 1.0, 1.0)], HT, guia=.82, el=(46, 68), limbos=11, corteza="corteza_eucalipto", n=(1040, 700, 290, 52), tam=.84, claro=.50, oscuro=.12, sale=.32, lejos=[("hojas_tropical", "eucalipto")], lejos_tam=(4.4, 4.0), achata=.80, hacia=.80, paso=.42, muere=.62, k_at=13, fino=.018, rp=.0068, rmin=(.0085, .02, .045, .09), ori=CUELGA, blando=.62, inclina=.45, trop=(0, 0, .06), peso_col=.7, tam_c=1.6), 601, (.24, 4.5), paso=.5, k=.30, piso=.30),
    Especie("palma_real", palma_real(13.05, 4.35, 611), 611, (.27, 8.5), paso=.35, k=.32, piso=.30),
    Especie("palma_coco", palma_coco(8.15, 621), 621, (.17, 3.0), paso=.4, k=.30, piso=.30),
    Especie("seto", seto(1.2, .55, 1.1, 631), 631, None, paso=.12, k=.30, piso=.45),
    Especie("buganvilia", buganvilia(2.2, 2.5, 641), 641, (.10, 1.2), paso=.22, k=.30, piso=.34),
    Especie("cantero_flores", cantero(1.3, .5, .35, 651), 651, None, paso=.08, k=.22, piso=.50),
]
CAJAS = {"seto": [((-.6, -.27, -.1), (.6, .27, 1.08))]}
TODO = ARBOLES

def pieza_de(n):
    """Pieza por nombre; con _n1.._n3 al final, ese nivel suelto como malla principal."""
    D = {m.n: m for m in TODO}; b, _, k = n.rpartition("_n")
    if b in D and k.isdigit(): p = D[b].niveles()[int(k)]; print(f"  {n}: {p.tris()} tris", flush=True); return Pieza(n, [p.objeto(n)], [], [], cajas=[], ao=0, extra={}, lod_obj=[])
    z = D[n].pieza(); z.cajas = CAJAS.get(n, z.cajas); return z
if __name__ == "__main__":
    a = sys.argv[1:]; limpiar(); t0 = time.time(); PR = os.environ.get("PRUEBA")
    if PR: B._defs.d = json.load(open(os.path.join(PR, "materiales.json"), encoding="utf8"))
    def mat_simple(n): assert n in B._defs()["materiales"], n; return bpy.data.materials.get(n) or bpy.data.materials.new(n)   # para exportar alcanza con el nombre
    V.mat_hoja = mat_simple
    if a and a[0] == "tris":
        for n in a[1:] or [m.n for m in TODO]: print(n, [p.tris() for p in {m.n: m for m in TODO}[n].niveles()], flush=True)
    else: exportar("arboles" if not PR else "../../" + os.path.relpath(os.path.join(PR, "modelos", "arboles"), B.RAIZ), [pieza_de(n) for n in (a[1:] if a and a[0] == "solo" else [m.n for m in TODO])])
    print(f"total {time.time() - t0:.0f}s")

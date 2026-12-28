"""Fuentes, estatuas y esculturas de plaza (paquete 'plazas'): el mapa del mundo trae el lugar de cada una, no su forma, asi que son
modelos genericos (ninguno copia a una persona ni a una obra). Que modelo va en cada lugar lo decide src/sim/mundo_plazas.cpp.

Todos: Z arriba, +Y el frente, origen en el centro a la altura del suelo, con un cimiento corto para las plazas en pendiente.

El agua en movimiento usa dos materiales que anima el sombreador (superficie.glsl): 'agua_chorro' (u: metros a lo ancho, v: segundos de
vuelo) y 'agua_espuma' (u: metros en la vuelta, v: segundos desde que toco el agua).

Uso:  plazas.py                 construye y exporta todo
      plazas.py vistas id [nivel] [alto en m] [cx cy cz]
      plazas.py tris [ids]
"""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from monu_util import *
import monu_util as MU
from monu_angel import _heroe, _leon, _victoria, _anillo, _texto
F = np.float32; G = 9.81
CHORRO, ESPUMA, AGUA = "agua_chorro", "agua_espuma", "agua_fuente"
BR, BV, PC, GR, GO, MA = "bronce_viejo", "bronce_verde", "piedra_clara", "granito_claro", "granito_oscuro", "marmol_viejo"

# ================================================================= agua
def _quads(M, V, N, U, m):
    """Malla de grilla (i: a lo largo, j: a lo ancho)."""
    q = lambda a: np.stack([a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]], 2).reshape(-1, 4, a.shape[-1]).copy(); N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9); P, N, U = q(V), q(N), q(U)
    c = np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]); mal = np.einsum('ij,ij->i', c, N.mean(1)) < 0   # las caras miran para donde dice la normal
    P[mal], N[mal], U[mal] = P[mal][:, ::-1], N[mal][:, ::-1], U[mal][:, ::-1]; um, M.um2 = M.um2, 0; M._add(P, N, U, m, 0); M.um2 = um
def cortina(M, r0, z0, z1, v0=.3, n=48, k=1.0, t0=0.0, caras=None):
    """Lo que rebalsa de una taza redonda: cae con velocidad v0 para afuera desde z0 hasta el agua de abajo (z1). Devuelve donde pega."""
    t1 = math.sqrt(2 * (z0 - z1) / G); K = (8, 4, 2, 1)[M.q]; n = M.nl(n); t = np.linspace(0, t1, K + 1); a = np.linspace(0, TAU, n + 1); T, A = np.meshgrid(t, a, indexing="ij"); R = r0 + v0 * T; V = np.stack([np.cos(A) * R, np.sin(A) * R, z0 - G * T * T / 2], -1)
    N = np.stack([np.cos(A) * G * T + .02 * np.cos(A), np.sin(A) * G * T + .02 * np.sin(A), np.full_like(A, v0)], -1); per = max(1, round(TAU * r0)); _quads(M, V, N, np.stack([A / TAU * per, T + t0], -1), CHORRO); return r0 + v0 * t1
def arco(M, p, v, z1, r0=.014, r1=.05, n=6, t0=0.0):
    """Chorro que sale de p con velocidad v (m/s) y vuelve a la altura z1: se va abriendo. Devuelve donde pega y cuanto tarda."""
    p, v = np.asarray(p, float), np.asarray(v, float); t1 = (v[2] + math.sqrt(v[2] ** 2 + 2 * G * (p[2] - z1))) / G; K = (14, 8, 5, 3)[M.q]; n = (n, 5, 4, 3)[M.q]; t = np.linspace(0, t1, K + 1); C = p + v * t[:, None] - np.array((0, 0, G / 2)) * (t * t)[:, None]; D = v - np.array((0, 0, G)) * t[:, None]; D /= np.linalg.norm(D, axis=1, keepdims=True); la = np.cross(D, (v[1], -v[0], 0) if abs(v[0]) + abs(v[1]) > 1e-3 else (1, 0, 0)); la /= np.linalg.norm(la, axis=1, keepdims=True); ot = np.cross(D, la)
    a = np.linspace(0, TAU, n + 1); r = r0 + (r1 - r0) * (t / t1) ** .8; O = la[:, None] * np.cos(a)[None, :, None] + ot[:, None] * np.sin(a)[None, :, None]; _quads(M, C[:, None] + O * r[:, None, None], O, np.stack(np.broadcast_arrays(a[None] / TAU * .34, t[:, None] + t0), -1), CHORRO); return C[-1], t1
def surtidor(M, p, h, r0=.03, r1=.12, z1=None, vr=.45, n=10, corona=True):
    """Chorro que sube derecho hasta h metros y cae alrededor hasta z1."""
    v = math.sqrt(2 * G * h); tu = v / G; K = (10, 6, 4, 2)[M.q]; n = M.nl(n); t = np.linspace(0, tu * .97, K + 1); a = np.linspace(0, TAU, n + 1); T, A = np.meshgrid(t, a, indexing="ij"); R = r0 + (r1 - r0) * (T / tu) ** 1.6; V = np.stack([p[0] + np.cos(A) * R, p[1] + np.sin(A) * R, p[2] + v * T - G * T * T / 2], -1); N = np.stack([np.cos(A), np.sin(A), 0 * A], -1); _quads(M, V, N, np.stack([A / TAU * max(.34, TAU * r1 * .6), T], -1), CHORRO)
    if not corona: return p[0], tu
    z1 = p[2] if z1 is None else z1; H = p[2] + h - z1; t2 = math.sqrt(2 * H / G); t = np.linspace(0, t2, K + 1); T, A = np.meshgrid(t, a, indexing="ij"); R = r1 * .35 + vr * T; V = np.stack([p[0] + np.cos(A) * R, p[1] + np.sin(A) * R, p[2] + h - G * T * T / 2], -1); N = np.stack([np.cos(A) * (G * T + .3), np.sin(A) * (G * T + .3), np.full_like(A, vr)], -1); _quads(M, V, N, np.stack([A / TAU * max(1, round(TAU * vr * t2 * .8)), T * 1.25 + tu * .9], -1), CHORRO); return r1 * .35 + vr * t2, t2
def salpica(M, c, r0, r1, z, n=32, vel=.55):
    """Donde pega el agua: espuma que se abre en anillos sobre la superficie."""
    if M.q > 2: return
    n = M.nl(n); a = np.linspace(0, TAU, n + 1); r = np.linspace(r0, r1, (4, 3, 2)[M.q]); R, A = np.meshgrid(r, a, indexing="ij"); V = np.stack([c[0] + np.cos(A) * R, c[1] + np.sin(A) * R, np.full_like(A, z)], -1); N = np.zeros_like(V); N[..., 2] = 1; V = V[:, ::-1]; per = max(1, round(TAU * (r0 + r1) / 2)); _quads(M, V, N, np.stack([(A / TAU * per)[:, ::-1], (R - r0) / vel], -1), ESPUMA)
def espejo(M, r, z, n=48, c=(0, 0)):
    """La superficie del agua de una taza redonda."""
    n = M.nl(n); M._poli([(c[0] + r * math.cos(TAU * i / n), c[1] + r * math.sin(TAU * i / n)) for i in range(n)], z, 1, AGUA)

def gira(M, perfil, m, n=64, lob=0, amp=0.0, uv=1.0):
    """Torno con la pared ondulada (gajos): perfil [(r, z, cuanto se ondula 0..1)] subiendo = hacia afuera."""
    P = np.array([(p[0], p[1], p[2] if len(p) > 2 else 0) for p in perfil], float); P = P if M.q < 2 else P[sorted({*range(0, len(P), 2), len(P) - 1})]; n = max(8, M.nl(n)) if not lob or M.q > 1 else lob * (8, 4)[M.q]; a = np.linspace(0, TAU, n + 1); on = (np.abs(np.cos(a * lob / 2)) ** .7 if lob and M.q < 2 else np.ones_like(a)); R = P[:, :1] * (1 - P[:, 2:] * amp * (1 - on[None])); V = np.stack([np.cos(a)[None] * R, np.sin(a)[None] * R, np.broadcast_to(P[:, 1:2], R.shape)], -1)
    d = np.diff(P[:, :2], axis=0); nr = np.stack([d[:, 1], -d[:, 0]], 1); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9); s = np.concatenate([[0], np.cumsum(np.linalg.norm(d, axis=1))]); da = np.gradient(R, a, axis=1) / np.maximum(R, 1e-6)
    for i in range(len(P) - 1):   # cada tramo con sus normales: redondea solo si el quiebre es suave
        def nm(j): w = nr[i] + nr[j] if 0 <= j < len(nr) and nr[i] @ nr[j] > .72 else nr[i]; return w / np.linalg.norm(w)
        W = V[i:i + 2]; q = np.stack([nm(i - 1), nm(i + 1)]); rx, tx = q[:, :1] * np.ones_like(R[i:i + 2]), -da[i:i + 2] * q[:, :1]; N = np.stack([np.cos(a) * rx - np.sin(a) * tx, np.sin(a) * rx + np.cos(a) * tx, np.broadcast_to(q[:, 1:], rx.shape)], -1); _quads(M, W, N, np.stack(np.broadcast_arrays((a / TAU * max(1, round(TAU * P[:, 0].max() * uv)))[None], s[i:i + 2, None] * uv), -1), m)

# ================================================================= fuentes
def taza(M, r, z, alto, m, lob=16, grosor=.055, pie=.16):
    """Taza de piedra con gajos por fuera, labio redondo y el hueco del agua. z: altura del labio. Devuelve la altura del agua."""
    e = grosor; gira(M, [(pie, z - alto), (pie * 1.5, z - alto * .98), (r * .52, z - alto * .80, .5), (r * .80, z - alto * .50, 1), (r * .95, z - alto * .20, 1), (r - e * .2, z - e * 1.2, .25), (r + e * .35, z - e * .9), (r + e * .5, z - e * .4), (r + e * .1, z), (r - e * .9, z - e * .1), (r - e * 1.5, z - e * 1.4), (r * .80, z - alto * .30), (r * .40, z - alto * .44), (pie, z - alto * .46)], m, 64, lob, .085); return z - e * .55
def baluarte(M, z0, z1, r, m, n=28):
    """Columna torneada: plinto, bulbo, cuello y collarin."""
    H = z1 - z0; t = lambda a: z0 + H * a; L = [(r * 1.75, t(0)), (r * 1.75, t(.07)), (r * 1.5, t(.10)), (r * 1.62, t(.13)), (r * 1.62, t(.16)), (r * 1.05, t(.20)), (r * 1.0, t(.24)), (r * 1.36, t(.36)), (r * 1.46, t(.44)), (r * 1.28, t(.54)), (r * .86, t(.66)), (r * .74, t(.78)), (r * .80, t(.86)), (r * 1.16, t(.89)), (r * 1.16, t(.92)), (r * .92, t(.94)), (r * 1.3, t(1))]; M.torno(L if M.q < 2 else L[::3] + L[-1:], m, n, arista=40)
def pileta(M, R, alto, esp, m, piso, zf=.10, lob=0, n=72):
    """El vaso de abajo: zocalo, pared, borde ancho y el fondo. Devuelve la altura del agua."""
    M.torno([(R + .16, -.6), (R + .16, .10), (R + .10, .14)], m, n, arista=30); gira(M, [(R + .10, .14), (R + .02, .18), (R - .03, .24, .4), (R - .03, alto - .20, .4), (R + .02, alto - .15), (R + .09, alto - .12), (R + .11, alto - .05), (R + .07, alto), (R - esp + .02, alto), (R - esp - .03, alto - .03), (R - esp, alto - .08), (R - esp, zf)], m, n, lob, .03); k = M.nl(n)
    M._poli([((R - esp) * math.cos(TAU * i / k), (R - esp) * math.sin(TAU * i / k)) for i in range(k)], zf, 1, piso); return alto - .16
def fuente_a(M):
    """La fuente de plaza de siempre: vaso de 6 m, dos tazas y el agua que cae de una a la otra."""
    zw = pileta(M, 3.0, .62, .36, PC, "fondo_fuente", lob=24); espejo(M, 2.62, zw, 56); M.torno([(.62, .1), (.62, .34), (.50, .40), (.50, .52), (.42, .58)], PC, 24, arista=30)
    baluarte(M, .56, 1.62, .20, PC); z1 = taza(M, 1.16, 1.98, .44, PC, 18); espejo(M, 1.10, z1, 40); baluarte(M, 1.76, 2.66, .125, PC, 22); z2 = taza(M, .56, 2.92, .27, PC, 12, .040, .09); espejo(M, .52, z2, 24)
    M.torno([(.085, 2.78), (.10, 2.96), (.06, 3.02), (.06, 3.06), (.115, 3.12), (.13, 3.19), (.10, 3.27), (.045, 3.34), (.03, 3.40)], PC, 16, arista=50)
    r1 = cortina(M, 1.18, 1.975, zw, .34, 56); salpica(M, (0, 0), r1 - .14, r1 + .55, zw + .006, 48); r2 = cortina(M, .575, 2.915, z1, .26, 32); salpica(M, (0, 0), r2 - .10, r2 + .24, z1 + .005, 28); surtidor(M, (0, 0, 3.38), .42, .018, .07, z2, .26, 8)
    with M.hasta(0):
        for i in range(4): a = TAU * (i + .5) / 4; M.cil((math.cos(a) * 2.2, math.sin(a) * 2.2, .1), (math.cos(a) * 2.2, math.sin(a) * 2.2, .16), .09, GO, 10)
    alumbra(M, [((math.cos(a) * 2.2, math.sin(a) * 2.2, .3), 1.0, 1.7) for a in (.785, 2.356, 3.927, 5.498)], .05)
def fuente_b(M):
    """La fuente grande: vaso de 14 m, dos tazas altas, un surtidor y doce chorros en arco."""
    zw = pileta(M, 7.0, .66, .50, GR, "fondo_fuente", n=96); espejo(M, 6.46, zw, 72); M.torno([(1.7, .1), (1.7, .42), (1.55, .50), (1.1, .56), (.95, .80), (.80, .86)], GR, 32, arista=30)
    baluarte(M, .80, 2.05, .36, GR, 32); z1 = taza(M, 2.30, 2.55, .72, GR, 24, .09, .30); espejo(M, 2.16, z1, 48); baluarte(M, 2.05, 3.60, .22, GR, 26); z2 = taza(M, 1.05, 3.98, .46, GR, 16, .06, .16); espejo(M, .97, z2, 32); M.torno([(.16, 3.72), (.18, 4.05), (.10, 4.12), (.10, 4.20), (.06, 4.24)], GR, 16, arista=50)
    r1 = cortina(M, 2.33, 2.54, zw, .45, 72); salpica(M, (0, 0), r1 - .2, r1 + .9, zw + .007, 60); r2 = cortina(M, 1.08, 3.97, z1, .34, 40); salpica(M, (0, 0), r2 - .15, r2 + .38, z1 + .006, 36); surtidor(M, (0, 0, 4.22), 2.3, .035, .16, z2, .33, 12)
    for i in range(12):
        a = TAU * (i + .5) / 12; c, s = math.cos(a), math.sin(a); q, _ = arco(M, (c * 6.05, s * 6.05, .58), (-c * 1.75, -s * 1.75, 6.1), zw, .016, .075); salpica(M, q, .04, .42, zw + .005, 14, .5)
        with M.hasta(1): M.cil((c * 6.05, s * 6.05, .1), (c * 6.02, s * 6.02, .60), .035, BR, 8, .022)
    alumbra(M, [((math.cos(TAU * i / 6) * 3.6, math.sin(TAU * i / 6) * 3.6, .4), 1.0, 3.0) for i in range(6)], .05)
def fuente_c(M):
    """La pila chica de barrio o de patio: ocho lados, un pilar con bola y cuatro picos."""
    R, h, e = 1.25, .58, .20; O = lambda r, z: [(r * math.cos(TAU * (i + .5) / 8), r * math.sin(TAU * (i + .5) / 8), z) for i in range(8)]
    with M.en(rz=0): M.torno([(R + .12, -.5), (R + .12, .08), (R + .02, .12), (R, .16), (R, h - .12), (R + .07, h - .08), (R + .07, h - .015), (R + .055, h), (R - e, h), (R - e, .1)], PC, 8 if M.q == 0 else (13 if M.q == 1 else 23), arista=20)
    zw = h - .15; k = 8; M._poli([((R - e) * math.cos(TAU * i / k), (R - e) * math.sin(TAU * i / k)) for i in range(k)], .1, 1, "fondo_fuente"); M._poli([((R - e + .005) * math.cos(TAU * i / k), (R - e + .005) * math.sin(TAU * i / k)) for i in range(k)], zw, 1, AGUA)
    M.caja((-.17, -.17, .1), (.17, .17, .62), PC, ch=.012); M.caja((-.135, -.135, .62), (.135, .135, 1.22), PC, "zZ", ch=.01); M.caja((-.19, -.19, 1.22), (.19, .19, 1.30), PC, ch=.015); M.torno([(.15, 1.30), (.07, 1.36), (.07, 1.40)], PC, 14); M.esfera((0, 0, 1.53), .145, PC, 18)
    for k in range(4):
        with M.en(rz=90 * k): q, _ = arco(M, (0, .19, .98), (0, 1.05, .35), zw, .011, .032, 5); salpica(M, q, .02, .26, zw + .004, 12, .45); M.cil((0, .13, .98), (0, .20, .985), .018, BR, 8)
    alumbra(M, [((0, 0, .3), .5, .8), ((.9, .9, .3), .8, .8), ((-.9, .9, .3), .8, .8), ((.9, -.9, .3), .8, .8), ((-.9, -.9, .3), .8, .8)], .05)
def chorros(M):
    """Solo el agua, para los estanques que el mapa trae con su propia forma: un surtidor de 3 m y ocho arcos. El origen, en la superficie."""
    surtidor(M, (0, 0, .02), 3.0, .03, .17, 0, .42, 12); salpica(M, (0, 0), .05, .95, .012, 24)
    for i in range(8): a = TAU * i / 8; c, s = math.cos(a), math.sin(a); q, _ = arco(M, (c * .55, s * .55, .02), (c * 1.55, s * 1.55, 4.7), 0, .014, .065); salpica(M, q, .03, .36, .010, 12, .5)

# ================================================================= pedestales
def pedestal(M, a, b, h, m, gradas=1, placa=BR, cuerpo=.78, renglones=0):
    """Gradas, zocalo, dado con recuadros y cornisa. a, b: medio ancho y medio fondo del dado; h: alto total. Devuelve la altura de arriba."""
    z = 0.0; g = .17
    for i in range(gradas): e = .34 * (gradas - i) + .16; M.caja((-a - e, -b - e, -.6 if i == 0 else z), (a + e, b + e, z + g), m, "z", ch=.012); z += g
    H = h - z; k = min(a, b); zo = z + H * .16; co = h - H * .13; M.caja((-a - .14, -b - .14, z if gradas else -.6), (a + .14, b + .14, zo - .06), m, "z", ch=.012); cornisa(M, a, b, [(.14, zo - .06), (.08, zo - .03), (.02, zo)], m); M.caja((-a, -b, zo), (a, b, co), m, "zZ"); cornisa(M, a, b, [(0, co), (.03, co + H * .02), (.10, co + H * .045), (.13, co + H * .05), (.13, co + H * .085), (.10, co + H * .095), (.04, h)], m); techo(M, a + .04, b + .04, h, m)
    with M.hasta(1):   # recuadros a los costados y la placa de bronce adelante
        for s in (-1, 1):
            with M.en((s * a, 0, 0), rz=-90 * s): w, d = b - .12, .018; cx = 0; z0, z1 = zo + .12, co - .12; M.caja((-w, -.01, z0), (w, d, z0 + .035), m, "y"); M.caja((-w, -.01, z1 - .035), (w, d, z1), m, "y"); M.caja((-w, -.01, z0 + .035), (-w + .035, d, z1 - .035), m, "yzZ"); M.caja((w - .035, -.01, z0 + .035), (w, d, z1 - .035), m, "yzZ")
        if placa:
            w, hz = a * .66, min((co - zo) * .30, a * .52); zc = (zo + co) / 2 + .05; M.caja((-w, b - .01, zc - hz), (w, b + .024, zc + hz), placa, "y", ch=.006)
            with M.hasta(0):
                r = max(3, int(hz * 2 / .085)); g_ = np.random.default_rng(int(a * 100 + h * 10))
                for i in range(1, r):   # renglones de letras en relieve: de cerca se ve que dice algo, sin decir nada
                    zz = zc + hz - 2 * hz * i / r; la = w * (.80 if i > 1 else .62) * (1 if i < r - 1 else .5); x = -la
                    while x < la: q = .016 + .022 * g_.random(); M.caja((x, b + .022, zz - .017), (min(x + q, la), b + .030, zz + .017), placa, "y"); x += q + (.011 if g_.random() < .82 else .034)
    return h

# ================================================================= figuras
def _cab(P, barba=False, mujer=False, sombrero=False):
    """Cabeza sola, de 1 de alto (menton a coronilla) y centrada: va aparte del cuerpo para que la cara tenga detalle."""
    c, p = cabeza(P, (0, 0, 0), 1.0, np.eye(3), barba, False); Q = np.stack([np.abs(P[:, 0]), P[:, 1], P[:, 2]], 1); c = resta(c, elip(Q, (.128, .385, .050), (.074, .085, .046)), .035); c = funde(c, elip(Q, (.126, .292, .046), (.052, .050, .030)), .012); c = funde(c, capsula(Q, (.060, .335, .112), (.195, .285, .108), .020, .014), .02); c = resta(c, capsula(P, (-.065, .385, -.226), (.065, .385, -.226), .010), .012); d = funde(c, p, .012); d = funde(d, capsula(P, (0, -.06, -.36), (0, -.12, -.84), .19 if mujer else .215, .20 if mujer else .235), .07)
    if mujer: d = funde(d, elip(P, (0, -.47, .10), (.17, .16, .17)) - pliegues(P[:, 0] * F(9) + onda(P[:, 2] * F(6), 4) * F(1.5), 8, .8) * F(.028), .05)
    if sombrero: a = np.abs(P[:, 0]); d = np.minimum(d, funde(elip(P, (0, -.04, .40), (.38, .45, .27)), np.maximum(np.maximum(elip(P, (0, .02, .50), (.98, .25, .44)), F(.31) + F(.22) * a * a - P[:, 2]), np.abs(np.abs(P[:, 1] + F(.02)) - F(.19) + F(.10) * a) - F(.045)), .05))
    return d
def _orador(P):
    """Hombre de levita: la mano derecha adelante, como hablando, y un rollo de papel en la izquierda."""
    k = 3.0 / 8; q = P / F(k); x, y, z = q[:, 0], q[:, 1], q[:, 2]; Q = np.stack([np.abs(x), y, z], 1)
    d = funde(cadena(q, [(.40, .02, 4.1), (.44, .20, 2.15), (.47, .10, .30)], [.47, .32, .235], .1), cadena(q, [(-.40, -.02, 4.1), (-.44, -.02, 2.15), (-.50, -.22, .30)], [.47, .32, .235], .1), .08) - (pliegues(z * F(1.5) + np.abs(x) * F(2.2), 9) - F(.5)) * F(.05) * paso(2.6, .5, z)
    d = funde(d, elip(q, (.50, .42, .15), (.23, .52, .19)), .08); d = funde(d, elip(q, (-.55, .10, .15), (.23, .52, .19)), .08)
    T = [(2.0, 1.10, .86, -.10), (3.0, .99, .74, -.05), (4.1, .82, .60, 0), (4.75, .73, .54, .02), (5.4, .87, .60, .04), (6.1, .97, .55, .01), (6.5, .84, .45, -.02), (6.8, .40, .34, -.02), (7.3, .28, .28, 0)]
    le, an, _ = tunica(q, T, 1.4, 10, lambda w: F(.17) * paso(4.5, 3.0, w) + F(.03), 5); le = np.maximum(le, np.maximum(F(2.25) - z, z - F(7.05))); ab = (F(.10) + F(.16) * np.maximum(F(4.5) - z, 0)) * paso(5.0, 4.5, z); le = np.maximum(le, np.where(y > 0, ab - np.abs(x), F(-9)).astype(F)); d = funde(d, le, .04)
    so = np.maximum(np.abs(np.abs(x) - (F(.16) + F(.30) * np.clip((z - F(5.0)) / F(1.4), 0, 1))) - F(.13), np.maximum(F(4.95) - z, z - F(6.45))); d = funde(d, np.maximum(so, np.maximum(le - F(.07), -y)), .03)   # solapas
    for i in range(3): d = funde(d, elip(q, (.02, .60, 4.7 + .34 * i), (.045, .05, .045)), .015)
    d = funde(d, elip(q, (0, .36, 6.70), (.20, .13, .10)), .03); d = funde(d, elip(np.stack([np.abs(x), y, z], 1), (.13, .43, 6.52), (.11, .07, .14)), .03); d = funde(d, np.maximum(_anillo(q, (0, -.02, 6.82), .325, .10, (0, .20, 1)), F(.06) - np.abs(x) - paso(.1, -.1, y)), .05)   # corbata y cuello
    d = funde(d, cadena(q, [(.90, .02, 6.18), (1.30, .55, 5.35), (1.42, 1.62, 5.72)], [.31, .255, .175], .1), .13); d = np.minimum(d, mano(q, (1.43, 1.66, 5.73), .92, base(x=(.05, .96, .20), z=(.25, -.18, .95)), .25, -1))
    d = funde(d, cadena(q, [(-.90, 0, 6.18), (-1.34, -.05, 4.95), (-.86, .72, 4.55)], [.31, .255, .175], .1), .13); d = np.minimum(d, mano(q, (-.88, .70, 4.55), .80, base(x=(.75, .62, -.05), z=(.55, .30, -.78)), .05, 1)); d = funde(d, capsula(q, (-.95, .62, 4.05), (-.60, 1.22, 5.00), .125), .02)
    return d * F(k)
def _dama(P):
    """Mujer de tunica con una corona de laurel en alto y una tabla al costado."""
    k = 3.0 / 8; q = P / F(k); x, y, z = q[:, 0], q[:, 1], q[:, 2]
    T = [(-.3, 1.14, .98, 0), (0, 1.12, .96, 0), (1.4, .98, .84, 0), (3.0, .92, .76, 0), (4.1, .88, .66, .0), (4.75, .66, .50, .03), (5.4, .76, .56, .06), (6.05, .86, .50, .02), (6.45, .72, .40, -.01), (6.8, .30, .28, 0), (7.3, .24, .25, 0)]
    d, an, d0 = tunica(q, T, 1.5, 15, lambda w: F(.20) * paso(5.2, 3.6, w) + F(.05), 4); d = np.maximum(d, np.maximum(-z, z - F(7.0)))
    d = funde(d, elip(q, (.30, .20, 2.3), (.42, .60, 1.6)), .5); d = funde(d, elip(q, (.42, .92, .13), (.20, .30, .13)), .05)   # la rodilla adelante, y la punta del pie
    ma = np.maximum(d0 - F(.07) - pliegues(an * F(2.6) + z * F(1.1), 12) * F(.13), np.maximum(z - F(4.55) - F(.55) * np.sin(an + F(.6)), F(2.7) + F(.5) * np.sin(an * F(1.0) - F(.8)) - z)); d = funde(d, ma, .04)   # manto cruzado
    d = funde(d, _anillo(q, (0, .04, 5.0), .60, .055, (0, .05, 1)), .04); Q = np.stack([np.abs(x), y, z], 1); d = funde(d, elip(Q, (.30, .42, 5.68), (.26, .24, .27)), .16)
    d = funde(d, cadena(q, [(.78, .02, 6.15), (1.34, .28, 6.70), (1.22, .52, 7.85)], [.26, .20, .14], .1), .14); d = np.minimum(d, mano(q, (1.22, .52, 7.85), .78, base(x=(-.05, .22, .97), z=(.92, .2, 0)), .1, 1)); co = _anillo(q, (1.20, .66, 8.86), .46, .10, (.35, -.90, .22)); w = np.arctan2(q[:, 0] - F(1.20), q[:, 2] - F(8.86)); d = np.minimum(d, co - np.abs(np.sin(w * 9)) * F(.055))
    d = funde(d, cadena(q, [(-.78, .0, 6.15), (-1.12, -.06, 4.95), (-.92, .60, 4.20)], [.26, .20, .14], .1), .14); d = np.minimum(d, mano(q, (-.92, .62, 4.16), .72, base(x=(.0, .62, -.78), z=(-.9, .1, .1)), .05, -1)); d = np.minimum(d, cajaE(q, (-1.02, .62, 3.55), (.09, .52, .95), .05, giro(-8, 0, 4)))
    return d * F(k)
def _virgen(P, macizo=False):
    """Mujer con manto desde la cabeza hasta los pies y las manos juntas (la cara va aparte)."""
    k = 2.6 / 8; q = P / F(k); x, y, z = q[:, 0], q[:, 1], q[:, 2]
    T = [(-.3, 1.02, .92, 0), (0, 1.0, .90, 0), (2, .86, .74, 0), (4, .76, .62, 0), (4.8, .62, .48, .02), (5.5, .72, .52, .04), (6.1, .80, .46, .0), (6.5, .62, .36, 0), (6.85, .27, .26, 0), (7.3, .23, .24, 0)]
    d, an, _ = tunica(q, T, 1.5, 15, lambda w: F(.17) * paso(5.0, 3.6, w) + F(.03), 6); d = np.maximum(d, np.maximum(-z, z - F(7.0))); d = funde(d, _anillo(q, (0, .03, 4.85), .57, .05, (0, 0, 1)), .04)
    W = [(-.2, 1.42, 1.22, -.16), (0, 1.40, 1.20, -.16), (2, 1.24, 1.02, -.14), (4, 1.12, .88, -.10), (5.2, 1.08, .78, -.08), (6.1, 1.04, .66, -.10), (6.6, .80, .56, -.10), (7.05, .62, .58, -.06), (7.5, .56, .60, -.03), (7.8, .49, .54, -.04), (8.0, .34, .38, -.06), (8.10, .20, .22, -.07), (8.15, .06, .07, -.07)]
    ma, am, m0 = tunica(q, W, 1.6, 17, lambda w: F(.17) * paso(7.2, 5.0, w) + F(.02), 9); ma = m0 - (pliegues(am * F(2.7) + z * F(.16), 9) - F(.5)) * F(.15) * paso(7.0, 5.2, z); ma = ma if macizo else np.abs(ma) - F(.045); ma = np.minimum(np.maximum(ma, z - F(8.08)), elip(q, (0, -.08, 7.98), (.30, .33, .16)))
    bo = F(.40) + F(.20) * paso(6.4, 3.4, z) - F(.10) * paso(6.6, 7.3, z); bo = bo * np.sqrt(np.clip((F(7.93) - z) / F(.55), 0, 1)); ma = np.maximum(ma, -z) if macizo else np.maximum(ma, np.maximum(-z, np.where(y > -.05, bo - np.abs(x), F(-9)).astype(F))); d = np.minimum(d, ma)
    d = funde(d, elip(q, (0, .72, .12), (.42, .32, .12)), .05)
    for s in (1, -1): d = funde(d, cadena(q, [(s * .74, .0, 6.12), (s * .92, .22, 5.10), (s * .16, .92, 5.42)], [.25, .23, .15], .1), .12); d = np.minimum(d, mano(q, (s * .075, .92, 5.44), .78, base(x=(0, .30, .95), z=(s, 0, 0)), .02, s))
    return d * F(k)
def _militar(P, macizo=False):
    """Oficial de levita con charreteras, faja, sable y capa."""
    k = 3.05 / 8; q = P / F(k); x, y, z = q[:, 0], q[:, 1], q[:, 2]; Q = np.stack([np.abs(x), y, z], 1)
    d = funde(cadena(q, [(.40, .06, 4.1), (.45, .26, 2.15), (.48, .16, .35)], [.46, .32, .24], .1), cadena(q, [(-.40, -.04, 4.1), (-.45, -.04, 2.15), (-.50, -.20, .35)], [.46, .32, .24], .1), .08); d = funde(d, elip(q, (.51, .46, .15), (.23, .50, .18)), .09); d = funde(d, elip(q, (-.54, .10, .15), (.23, .50, .18)), .09)
    for X, Y in ((.455, .235), (-.465, -.06)): d = funde(d, np.maximum(capsula(q, (X, Y, 2.35), (X, Y, 1.7), .365), np.abs(z - F(2.02)) - F(.10)), .03)   # vuelta de la bota
    T = [(2.4, 1.06, .82, -.06), (3.0, .99, .74, -.04), (4.2, .81, .58, 0), (4.75, .73, .53, .02), (5.4, .87, .60, .05), (6.1, .97, .55, .01), (6.5, .84, .45, -.02), (6.8, .40, .34, -.02), (7.3, .28, .28, 0)]
    le, an, l0 = tunica(q, T, 1.4, 11, lambda w: F(.15) * paso(4.5, 3.2, w) + F(.01), 3); le = np.maximum(le, np.maximum(F(2.6) - z, z - F(7.0))); ab = F(.42) * np.maximum(F(4.35) - z, 0); le = np.maximum(le, np.where((y > 0) & (z < 4.35), ab - np.abs(x), F(-9)).astype(F)); d = funde(d, le, .04)
    fa = np.maximum(np.abs(l0 - F(.05) + pliegues(z * F(7), 4) * F(.03)) - F(.045), np.abs(z - F(4.62) + F(.05) * x) - F(.17)); d = funde(d, fa, .03); d = funde(d, cadena(q, [(-.66, .34, 4.55), (-.74, .42, 4.0), (-.72, .40, 3.55)], [.07, .10, .14], .05), .04)   # faja con sus borlas
    ba = np.maximum(np.maximum(l0 - F(.05), np.abs(x * F(.80) + (z - F(5.6)) * F(.60)) - F(.12)), np.maximum(F(4.75) - z, z - F(6.5))); d = funde(d, ba, .02)   # banda cruzada
    for i in range(4): d = funde(d, elip(Q, (.30 + .02 * i, .60 - .02 * abs(i - 1.5), 4.95 + .36 * i), (.045, .05, .045)), .015)
    d = funde(d, elip(Q, (.86, .0, 6.42), (.30, .27, .085)), .03); fl = elip(Q, (1.06, .02, 6.22), (.17, .27, .20)) - pliegues(np.arctan2(q[:, 1], np.abs(x) - F(.8)) * F(7), 3) * F(.04); d = funde(d, fl, .03)   # charreteras con flecos
    d = funde(d, _anillo(q, (0, -.03, 6.86), .30, .095, (0, .16, 1)), .04); d = funde(d, elip(Q, (.12, .33, 6.80), (.09, .06, .13)), .02)
    W = [(.7, 1.42, 1.05, -.42), (2, 1.34, .98, -.36), (4, 1.24, .86, -.26), (5.4, 1.20, .72, -.16), (6.1, 1.12, .62, -.10), (6.55, .82, .54, -.10), (6.9, .50, .46, -.10), (7.2, .40, .40, -.10)]
    ca, ac, c0 = tunica(q, W, 1.6, 17, lambda w: F(.02), 9); ca = c0 - (pliegues(ac * F(2.4) + z * F(.10), 9) - F(.5)) * F(.20) * paso(6.6, 4.6, z); ca = ca if macizo else np.abs(ca) - F(.045); fr = F(.02) + F(.30) * paso(6.4, 2.0, z); ca = np.maximum(ca, np.maximum(np.maximum(F(.75) + F(.12) * np.sin(ac * F(3)) - z, z - F(6.88)), y + fr)); d = np.minimum(d, ca)
    d = funde(d, cadena(q, [(.90, .02, 6.18), (1.30, .30, 5.00), (1.20, 1.28, 4.85)], [.31, .25, .17], .1), .10); d = np.minimum(d, mano(q, (1.20, 1.30, 4.85), .88, base(x=(-.05, .99, -.10), z=(.35, .1, .93)), .12, -1))   # la derecha manda
    d = funde(d, cadena(q, [(-.90, 0, 6.18), (-1.36, -.02, 4.98), (-1.00, .66, 4.36)], [.31, .25, .165], .1), .10); d = np.minimum(d, elip(q, (-.97, .76, 4.27), (.17, .20, .165)) - pliegues(q[:, 1] * F(7) - q[:, 2] * F(3), 2) * F(.02)); sa = funde(cadena(q, [(-.96, .74, 4.25), (-1.10, .34, 2.4), (-1.22, -.18, .75)], [.075, .070, .055], .02), elip(q, (-.96, .80, 4.50), (.085, .17, .10)), .04); d = np.minimum(d, sa); d = np.minimum(d, _anillo(q, (-.93, .86, 4.34), .20, .035, (1, .1, .1)))
    return d * F(k)
def _caballo(P):
    """Caballo al paso, de 1,6 m de alzada, con la mano derecha levantada."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; Q = np.stack([np.abs(x), y, z], 1); H = P * E._v(1.45, 1, 1); HQ = Q * E._v(1.45, 1, 1)
    d = capsula(P, (0, -.50, 1.26), (0, .40, 1.25), .300, .315); d = funde(d, elip(P, (0, -.04, 1.16), (.300, .62, .285)), .12); d = funde(d, elip(P, (0, -.66, 1.33), (.30, .42, .31)), .14); d = funde(d, elip(Q, (.165, -.70, 1.15), (.185, .33, .38)), .12); d = funde(d, elip(P, (0, .56, 1.22), (.265, .33, .37)), .12); d = funde(d, elip(Q, (.175, .47, 1.17), (.145, .25, .36)), .10)
    d = funde(d, cadena(H, [(0, .50, 1.40), (0, .84, 1.78), (0, 1.00, 2.06)], [.33, .235, .165], .1) * F(.8), .16)   # cuello arqueado
    d = funde(d, elip(P, (0, 1.05, 2.12), (.105, .155, .135)), .08); d = funde(d, elip(Q, (.050, 1.10, 2.00), (.070, .135, .145)), .06); d = funde(d, cadena(H, [(0, 1.08, 2.13), (0, 1.27, 1.97), (0, 1.42, 1.80)], [.135, .115, .100], .04) * F(.8), .05); d = funde(d, elip(P, (0, 1.425, 1.775), (.066, .085, .080)), .04)
    d = resta(d, elip(Q, (.045, 1.495, 1.80), (.020, .030, .022)), .015); d = resta(d, capsula(P, (-.06, 1.46, 1.725), (.06, 1.46, 1.725), .009), .012); d = funde(d, elip(Q, (.088, 1.155, 2.115), (.022, .035, .026)), .015); d = funde(d, cadena(Q, [(.060, 1.005, 2.20), (.078, 1.030, 2.30), (.074, 1.045, 2.375)], [.036, .034, .012], .02), .03)
    cr = cadena(H, [(0, .36, 1.70), (0, .66, 1.98), (0, .92, 2.25), (0, 1.07, 2.26)], [.06, .085, .085, .055], .06) * F(.8); d = funde(d, cr - (pliegues(y * F(26) - z * F(15), 4) - F(.4)) * F(.024), .05); me = elip(P, (.135, .66, 1.80), (.055, .30, .27), giro(38, 0, 0)); d = funde(d, me - (pliegues(y * F(30) + z * F(9) + onda(z * F(7), 2) * F(1.4), 7) - F(.4)) * F(.026), .05)   # crines, para la derecha
    co = cadena(P, [(0, -1.00, 1.44), (0, -1.20, 1.36), (.01, -1.33, 1.02), (.03, -1.30, .62), (.03, -1.24, .38)], [.055, .085, .115, .10, .03], .06); d = funde(d, co - (pliegues(x * F(34) + z * F(3) + y * F(6), 5) - F(.4)) * F(.035) * paso(1.4, 1.1, z), .05)   # cola
    pat = lambda L, r: cadena(P, L, r, .05); casco = lambda c, s=0: elip(P, c, (.078, .098, .062), giro(s, 0, 0))
    d = funde(d, pat([(-.165, .50, 1.05), (-.165, .50, .60), (-.165, .47, .34), (-.165, .48, .16), (-.165, .53, .06)], [.125, .068, .044, .050, .062]), .07); d = funde(d, elip(P, (-.165, .505, .585), (.066, .070, .080)), .03); d = np.minimum(d, casco((-.165, .545, .045)))
    d = funde(d, pat([(.165, .52, 1.06), (.175, .84, .92), (.175, .90, .66), (.175, .76, .50), (.175, .70, .43)], [.125, .078, .046, .050, .058]), .07); d = funde(d, elip(P, (.175, .855, .905), (.066, .078, .072)), .03); d = np.minimum(d, casco((.175, .665, .395), -58))
    for s, o in ((-1, .16), (1, -.10)): X = s * .185; d = funde(d, pat([(X, -.74, 1.10), (X, -.60 + o * .5, .82), (X, -.96 + o, .56), (X, -.92 + o, .30), (X, -.90 + o, .15), (X, -.84 + o, .06)], [.185, .125, .066, .046, .050, .062]), .08); d = funde(d, elip(P, (X, -.985 + o, .565), (.050, .070, .080)), .03); d = np.minimum(d, casco((X, -.825 + o, .045)))
    return d
def _jinete(P):
    d = _caballo(P); x, y, z = P[:, 0], P[:, 1], P[:, 2]; Q = np.stack([np.abs(x), y, z], 1)
    d = funde(d, np.maximum(elip(P, (0, -.06, 1.44), (.345, .40, .20)), F(1.18) - z), .02)   # mantilla
    t = funde(elip(P, (0, -.03, 1.82), (.175, .130, .26)), elip(P, (0, -.03, 2.04), (.215, .125, .12)), .08); t = funde(t, elip(P, (0, -.02, 1.62), (.20, .17, .15)), .10); t = funde(t, elip(P, (0, -.20, 1.56), (.245, .26, .15)) - (pliegues(x * F(17) + y * F(4), 3) - F(.4)) * F(.03), .06)
    t = funde(t, _anillo(P, (0, -.03, 2.155), .085, .032, (0, .15, 1)), .03); t = funde(t, _anillo(P, (0, -.03, 1.70), .165, .020, (0, 0, 1)), .015); t = funde(t, elip(Q, (.215, -.03, 2.10), (.070, .085, .035)), .02)   # cuello, cinturon y charreteras
    cp = elip(P, (0, -.235, 1.80), (.30, .085, .40), giro(-14, 0, 0)) - (pliegues(x * F(14) + onda(z * F(4), 6) * F(1.2), 13) - F(.4)) * F(.055); t = funde(t, cp, .05); d = np.minimum(d, t)
    pi = cadena(Q, [(.10, .02, 1.64), (.315, .30, 1.42), (.345, .17, .98), (.345, .16, .90)], [.115, .092, .062, .052], .05); pi = funde(pi, elip(Q, (.350, .24, .865), (.046, .125, .046)), .03); pi = funde(pi, np.maximum(capsula(Q, (.318, .27, 1.33), (.330, .23, 1.18), .098), np.abs(z - F(1.27)) - F(.055)), .02); d = np.minimum(d, funde(d, pi, .025))   # pierna y bota
    ad = cadena(P, [(.195, -.03, 2.09), (.40, .06, 1.98), (.475, .30, 2.17)], [.075, .060, .042], .04); ai = cadena(P, [(-.195, -.03, 2.09), (-.30, .06, 1.82), (-.11, .33, 1.79)], [.075, .060, .042], .04); d = funde(d, ad, .035); d = funde(d, ai, .035); d = np.minimum(d, mano(P, (.475, .30, 2.17), .17, base(x=(.05, .55, .80), z=(.9, .2, -.2)), .02, 1)); d = np.minimum(d, mano(P, (-.11, .33, 1.79), .16, base(x=(.55, .80, -.1), z=(-.3, .3, .9)), .02, 1))
    return d
def _busto(P):
    """Cabeza y hombros, cortados abajo en redondo. 0,95 m."""
    k = .95 / 2.55; q = P / F(k); x, y, z = q[:, 0], q[:, 1], q[:, 2]
    T = [(-.2, .30, .26, -.05), (0, .36, .30, -.04), (.35, .74, .46, .0), (.75, .97, .56, .0), (1.05, .98, .52, -.02), (1.32, .72, .42, -.03), (1.55, .36, .33, -.02), (1.9, .27, .27, 0)]
    d, an, d0 = tunica(q, T, 1.2, 9, lambda w: F(.05), 2); d = np.maximum(d, np.maximum(-z, z - F(1.75))); so = np.maximum(np.abs(np.abs(x) - (F(.12) + F(.34) * np.clip(z / F(1.3), 0, 1))) - F(.13), np.maximum(F(.12) - z, z - F(1.30))); d = funde(d, np.maximum(so, np.maximum(d0 - F(.075), -y)), .03)
    d = funde(d, _anillo(q, (0, -.03, 1.50), .31, .095, (0, .22, 1)), .05); d = funde(d, elip(q, (0, .38, 1.40), (.17, .11, .09)), .03); return d * F(k)
def _organica(P):
    """Forma abstracta: dos cuerpos que se apoyan y un hueco."""
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; d = funde(elip(P, (-.55, 0, .62), (.62, .42, .62), giro(0, 16, 12)), elip(P, (.62, .05, .98), (.40, .36, 1.02), giro(0, -20, -10)), .55); d = funde(d, elip(P, (.10, -.04, 1.52), (.72, .28, .34), giro(0, -24, 8)), .42); d = resta(d, elip(P, (.05, 0, .80), (.30, .70, .40), giro(0, -18, 0)), .22); return np.maximum(d, -z)
CT = (2600, 800, 200, 56); LC, HC = (-.52, -.72, -.86), (.52, .62, .66)
CAB_A = Escultura("cab_a", lambda P: _cab(P), LC, HC, .0145, CT, BR); CAB_B = Escultura("cab_b", lambda P: _cab(P, True), LC, HC, .0145, CT, BV); CAB_M = Escultura("cab_m", lambda P: _cab(P, False, True), LC, HC, .0145, CT, "marmol_blanco"); CAB_S = Escultura("cab_s", lambda P: _cab(P, sombrero=True), (-1.05, -.72, -.86), (1.05, .62, 1.0), .017, CT, BV)
ORADOR = Escultura("orador", _orador, (-.72, -.62, -.02), (.72, 1.02, 2.72), .0125, (7000, 2100, 520, 130), BR)
MILITAR = Escultura("militar", _militar, (-.72, -.62, -.02), (.72, .82, 2.78), .0125, (8000, 2400, 580, 140), BV, lambda P: _militar(P, True))
DAMA = Escultura("dama", _dama, (-.68, -.56, -.02), (.78, .76, 3.62), .0125, (8000, 2400, 580, 140), "marmol_blanco")
VIRGEN = Escultura("virgen", _virgen, (-.62, -.60, -.02), (.62, .62, 2.75), .0115, (8000, 2400, 600, 140), "marmol_blanco", lambda P: _virgen(P, True))
JINETE = Escultura("jinete", _jinete, (-.62, -1.52, -.02), (.66, 1.62, 2.62), .0125, (15000, 4200, 1000, 240), BV)
BUSTO = Escultura("busto", _busto, (-.44, -.32, -.01), (.44, .34, .72), .0075, (3200, 950, 240, 60), BR)
FIERA = Escultura("fiera", lambda P: _leon(P, False), (-.80, -2.45, -.02), (.80, 2.0, 2.6), .019, (6000, 1700, 420, 100), MA)
ALADA = Escultura("alada", _victoria, (-2.75, -1.75, -.06), (2.75, 1.85, 7.0), .024, (9000, 2700, 650, 160), BV)
ORGANICA = Escultura("organica", _organica, (-1.4, -.70, -.02), (1.3, .70, 2.2), .028, (4200, 1200, 320, 90), BR)

# ================================================================= estatuas
def testa(M, C, p, e, rx=0, rz=0):
    """Apoya una cabeza en su cuello: p = centro, e = alto en metros."""
    with M.en(p, rz=rz, rx=rx, esc=(e, e, e)): C.en(M)
def orador(M):
    z = pedestal(M, .62, .62, 2.35, GR, 2); M.caja((-.42, -.42, z), (.42, .42, z + .07), BR, "z")
    with M.en((0, 0, z + .07)): ORADOR.en(M); testa(M, CAB_A, (0, .035, 2.80), .405, -2, 12)
    alumbra(M, [((0, 3.2, .2), .9, 4.0), ((2.6, -2.0, .2), .6, 3.6), ((-2.6, -2.0, .2), .6, 3.6)], .04)
def militar(M):
    z = pedestal(M, .66, .66, 2.75, MA, 2, BV); M.caja((-.42, -.42, z), (.42, .42, z + .07), BV, "z")
    with M.en((0, 0, z + .07)): MILITAR.en(M); testa(M, CAB_B, (0, .03, 2.86), .410, -1, -10)
    alumbra(M, [((0, 3.2, .2), .9, 4.2), ((2.6, -2.0, .2), .6, 3.8), ((-2.6, -2.0, .2), .6, 3.8)], .04)
def dama(M):
    z = 2.3; M.torno([(1.30, -.6), (1.30, .17), (1.0, .17), (1.0, .34), (.80, .34), (.80, .42), (.70, .50), (.66, .56), (.66, 1.86), (.70, 1.92), (.80, 1.98), (.84, 2.02), (.84, 2.12), (.78, 2.16), (.66, 2.20), (.62, 2.3), (0, 2.3)], MA, 40, arista=30)
    with M.hasta(1):
        for i in range(3):   # guirnaldas
            with M.en(rz=120 * i): M.tubo([(.68 * math.sin(a), .68 * math.cos(a), 1.74 - .26 * math.sin((a + .78) / 1.56 * math.pi)) for a in np.linspace(-.78, .78, 9)], [.022, .034, .044, .052, .056, .052, .044, .034, .022], MA, 7); M.esfera((.69 * math.sin(.82), .69 * math.cos(.82), 1.76), .050, MA, 10)
    with M.en((0, 0, z)): DAMA.en(M); testa(M, CAB_M, (0, .03, 2.80), .385, 5, -16)
    alumbra(M, [((0, 3.2, .2), .9, 4.0), ((2.6, -2.0, .2), .6, 3.6), ((-2.6, -2.0, .2), .6, 3.6)], .04)
def virgen(M):
    z = pedestal(M, .52, .52, 1.75, PC, 1, "marmol_blanco"); M.torno([(.50, z), (.50, z + .06), (.47, z + .09), (0, z + .09)], "marmol_blanco", 32)
    with M.en((0, 0, z + .09)): VIRGEN.en(M); testa(M, CAB_M, (0, .045, 2.415), .325, -9)
    alumbra(M, [((0, 2.6, .2), .9, 3.4), ((2.2, -1.6, .2), .6, 3.0), ((-2.2, -1.6, .2), .6, 3.0)], .05)
def ecuestre(M):
    z = pedestal(M, .95, 1.75, 3.25, GR, 3); M.caja((-.62, -1.46, z), (.62, 1.46, z + .09), BV, "z", ch=.015); k = 1.36
    with M.en((0, 0, z + .09), esc=(k, k, k)):
        JINETE.en(M); testa(M, CAB_S, (0, .0, 2.345), .275, -2, -9)
        with M.hasta(2): M.viga((.478, .345, 2.215), (.560, .640, 2.905), .010, .034, BV, arriba=(0, 1, 0))   # el sable
        with M.hasta(1):
            M.toro((.475, .335, 2.19), .045, .010, BV, 10, 5, eje=(.1, .4, .9))
            for s in (-1, 1): M.tubo([(-.10, .38, 1.79), (s * .10, .62, 1.80), (s * .135, .95, 1.86), (s * .078, 1.36, 1.79)], .0085, BV, 5, .1); M.tubo([(s * .33, .16, 1.52), (s * .362, .20, 1.10), (s * .362, .20, .84)], .010, BV, 5); M.tubo([(s * .110, 1.03, 2.13), (s * .098, 1.17, 1.98), (s * .080, 1.36, 1.80)], .010, BV, 5)
    alumbra(M, [((0, 4.6, .2), .9, 5.6), ((3.6, .5, .2), .8, 5.0), ((-3.6, .5, .2), .8, 5.0), ((0, -4.4, .2), .6, 5.0)], .04)
def busto(M):
    a, h = .27, 1.46; M.caja((-.46, -.46, -.5), (.46, .46, .14), GR, "z", ch=.012); M.caja((-.36, -.36, .14), (.36, .36, .26), GR, "z", ch=.015)
    M.loft([[(sx * r, sy * r, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for r, z in ((.30, .26), (a * .90, h - .16))], GR); cornisa(M, a * .90, a * .90, [(0, h - .16), (.05, h - .11), (.08, h - .10), (.08, h - .03), (.05, h)], GR); techo(M, a * .9 + .05, a * .9 + .05, h, GR)
    with M.hasta(1): M.caja((-.17, .262, .74), (.17, .290, .96), BR, "y", ch=.004)
    M.torno([(.17, h), (.17, h + .03), (.10, h + .07), (.10, h + .10), (.150, h + .135), (.150, h + .150), (.12, h + .155)], BR, 20)
    with M.en((0, 0, h + .12)): BUSTO.en(M); testa(M, CAB_A, (0, .022, .795), .395, -2, 8)
    alumbra(M, [((0, 1.9, .2), .9, 2.2), ((1.4, -.9, .2), .5, 1.8), ((-1.4, -.9, .2), .5, 1.8)], .05)
def leon(M):
    M.caja((-.92, -1.95, -.6), (.92, 1.95, .16), GR, "z", ch=.015); M.caja((-.74, -1.74, .16), (.74, 1.74, .24), GR, "z"); M.caja((-.68, -1.68, .24), (.68, 1.68, 1.02), GR, "zZ"); cornisa(M, .68, 1.68, [(0, 1.02), (.06, 1.06), (.09, 1.07), (.09, 1.15), (.04, 1.19)], GR); techo(M, .72, 1.72, 1.19, GR)
    with M.hasta(1): M.caja((-.40, 1.675, .46), (.40, 1.70, .84), BR, "y", ch=.005)
    with M.en((0, -.05, 1.19), esc=(.78, .78, .78)): FIERA.en(M)
    alumbra(M, [((0, 3.8, .2), .9, 3.6), ((2.6, 0, .2), .8, 3.2), ((-2.6, 0, .2), .8, 3.2)], .04)
def victoria(M):
    """Columna conmemorativa con una figura alada arriba: 15 m."""
    z = pedestal(M, 1.25, 1.25, 3.6, GR, 4); c = [(.98, z), (.98, z + .22), (.90, z + .30), (.96, z + .40), (.90, z + .50), (.74, z + .56), (.70, z + .70)]; M.torno(c, GR, 40, arista=40); z0, z1 = z + .70, z + 7.4
    if M.q < 2:   # fuste con estrias
        gira(M, [(.70, z0, 1), (.695, z0 + 2, 1), (.67, z0 + 4, 1), (.625, z1, 1)], GR, 60, 20, .055)
    else: M.torno([(.68, z0), (.60, z1)], GR, 24)
    M.torno([(.62, z1), (.70, z1 + .05), (.62, z1 + .10), (.66, z1 + .30), (.84, z1 + .62), (.92, z1 + .70)], GR, 36, arista=50); M.caja((-.88, -.88, z1 + .70), (.88, .88, z1 + .90), GR, ch=.02); z = z1 + .90; M.torno([(.62, z), (.62, z + .18), (.50, z + .26), (.44, z + .42)], GR, 28, arista=30); M.esfera((0, 0, z + .72), .36, BV, 26); k = .42
    with M.en((0, 0, z + 1.06), esc=(k, k, k)): ALADA.en(M)
    with M.hasta(1):
        for s in (0, 90, 180, 270):   # coronas de laurel en el dado
            with M.en(rz=s): M.toro((0, 1.265, 2.45), .30, .050, BV, 26, 6, eje=(0, 1, 0)) if s else None
    alumbra(M, [((0, 7, .2), .8, 9.0), ((6, -3.5, .2), .7, 9.0), ((-6, -3.5, .2), .7, 9.0), ((0, 1.6, 11.6), .5, 2.4), ((0, -1.6, 11.6), .4, 2.4)], .06)
def obelisco(M):
    z = pedestal(M, .95, .95, 2.3, GR, 3); z1 = z + 8.0; a, b = .62, .40; Q = lambda r, h: [(sx * r, sy * r, h) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; M.caja((-.72, -.72, z), (.72, .72, z + .16), GR, "z", ch=.012); M.loft([Q(a, z + .16), Q(b, z1)], GR); M.loft([Q(b, z1), Q(.012, z1 + .75)], GR)
    with M.hasta(1): M.toro((0, .605, z + 1.5), .26, .045, BR, 26, 6, eje=(0, 1, .03)); M.esfera((0, 0, z1 + .80), .07, BR, 10)
    alumbra(M, [((0, 5, .2), .8, 7.5), ((4.3, -2.5, .2), .7, 7.5), ((-4.3, -2.5, .2), .7, 7.5)], .06)
def placa(M):
    """Piedra partida con una placa: recordatorio chico."""
    if M.q < 2:
        g = np.random.default_rng(5); n = 9; k = 7; X = np.linspace(-1, 1, n); Z = np.linspace(0, 1, k); V = np.zeros((k, n, 3))
        for s in (1, -1):
            for i in range(k):
                for j in range(n): w = .56 * (1 - .16 * Z[i] ** 2.2); V[i, j] = (X[j] * w * s, s * (.17 + .045 * (g.random() - .5) - .05 * abs(X[j]) ** 6), -.3 + Z[i] * 1.55 + (.10 * (g.random() - .5) if i == k - 1 else 0) - .16 * X[j] ** 2 * (i == k - 1))
            if s > 0: A = V.copy()
            else: B = V.copy()
            du = np.gradient(V, axis=1); dv = np.gradient(V, axis=0); N = np.cross(dv, du); _quads(M, V[:, ::-1], N[:, ::-1] * np.sign(N[..., 1:2] * s + 1e-9), V[:, ::-1][..., (0, 2)], GR)
        for L, R in ((np.concatenate([A[:, -1:], B[:, :1]], 1), (1, 0, 0)), (np.concatenate([B[:, -1:], A[:, :1]], 1), (-1, 0, 0)), (np.stack([A[-1], B[-1][::-1]], 1), (0, 0, 1))): N = np.broadcast_to(np.array(R, float), L.shape).copy(); c = np.cross(L[1, 0] - L[0, 0], L[0, 1] - L[0, 0]) @ np.array(R, float); L = L if c < 0 else L[:, ::-1]; _quads(M, L, N, L[..., (1, 2)] if R[2] == 0 else L[..., (0, 1)], GR)
        M.caja((-.34, .16, .42), (.34, .205, .92), BR, "y", ch=.006)
        with M.hasta(0):
            h = np.random.default_rng(9)
            for i in range(5):
                x = -.28; la = .28 if i < 4 else .1
                while x < la: q = .016 + .022 * h.random(); M.caja((x, .203, .84 - .085 * i - .016), (min(x + q, la), .211, .84 - .085 * i + .016), BR, "y"); x += q + (.011 if h.random() < .82 else .034)
    else: M.caja((-.54, -.17, -.3), (.54, .17, 1.2), GR, "z")
    alumbra(M, [((0, 1.4, .1), .9, 1.6)], .05)

# ================================================================= esculturas abstractas
def nudo(M):
    """Lazo sin fin de acero pulido sobre una base baja."""
    M.caja((-.95, -.95, -.5), (.95, .95, .34), GO, "z", ch=.02); n = (120, 60, 30, 18)[M.q]; k = 1.02; P = []
    for i in range(n): t = TAU * i / n; r = 1 + .42 * math.cos(3 * t); P.append((k * r * math.cos(2 * t), .62 * math.sin(3 * t) * .75, 1.80 + k * r * math.sin(2 * t)))
    M.tubo(P, .165, "acero_espejo", 16, cerrado=True); alumbra(M, [((0, 2.6, .5), .9, 3.0), ((2.2, -1.8, .5), .7, 3.0)], .05)
def laminas(M):
    """Tres placas altas de acero oxidado que se apoyan sin tocarse."""
    M.caja((-1.3, -1.0, -.5), (1.3, 1.0, .12), GO, "z", ch=.02)
    for (x, y, rz, ry, rx, w, h) in ((-.55, .10, 24, 9, 0, .52, 3.4), (.35, -.25, -18, -7, 4, .60, 2.7), (.62, .42, 58, 4, -8, .40, 1.9)):
        with M.en((x, y, .10), rz=rz, ry=ry, rx=rx): M.extru([(-w, 0), (w * .8, 0), (w, h * .55), (w * .45, h), (-w * .7, h * .86)], (0, -.045, 0), (0, .045, 0), "oxidado", arriba=(0, 0, 1))
    alumbra(M, [((0, 2.6, .3), .9, 3.0), ((2.2, -1.8, .3), .6, 3.0), ((-2.2, -1.8, .3), .6, 3.0)], .05)
def organica(M):
    M.caja((-1.35, -.72, -.5), (1.35, .72, .42), GR, "z", ch=.03)
    with M.en((0, 0, .42)): ORGANICA.en(M)
    alumbra(M, [((0, 2.6, .3), .9, 2.8), ((2.2, -1.8, .3), .6, 2.8), ((-2.2, -1.8, .3), .6, 2.8)], .05)

U3 = (.02, .06, .2)
MODELOS = [Modelo("plaza_fuente_a", fuente_a, 1.6, (.01, .03, .12), None, 48, lod=3), Modelo("plaza_fuente_b", fuente_b, 2.4, (.02, .06, .2), None, 40, lod=3), Modelo("plaza_fuente_c", fuente_c, 1.0, (.01, .03, .1), None, 48, lod=3), Modelo("plaza_chorros", chorros, 1.0, (0, 0, 0), None, 8, lod=3),
           Modelo("plaza_orador", orador, 1.6, U3, None, 48, lod=3), Modelo("plaza_militar", militar, 1.6, U3, None, 48, lod=3), Modelo("plaza_dama", dama, 1.6, U3, None, 48, lod=3), Modelo("plaza_virgen", virgen, 1.4, U3, None, 48, lod=3), Modelo("plaza_ecuestre", ecuestre, 2.0, U3, None, 48, lod=3),
           Modelo("plaza_busto", busto, .9, (.01, .04, .12), None, 48, lod=3), Modelo("plaza_leon", leon, 1.4, U3, None, 48, lod=3), Modelo("plaza_victoria", victoria, 2.4, (.03, .1, .3), None, 40, lod=3), Modelo("plaza_obelisco", obelisco, 2.4, (.03, .1, .3), None, 40, lod=3), Modelo("plaza_placa", placa, .9, (.01, .04, .12), None, 40, lod=3),
           Modelo("plaza_nudo", nudo, 1.4, (.02, .06, .2), None, 40, lod=3), Modelo("plaza_laminas", laminas, 1.4, (.02, .06, .2), None, 40, lod=3), Modelo("plaza_organica", organica, 1.4, (.02, .06, .2), None, 40, lod=3)]
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "vistas":
        import monumentos as MO
        MO.MODELOS = MODELOS; os.makedirs(TMP, exist_ok=True); limpiar(); a = [float(x) for x in sys.argv[3:]]; MO.ver(sys.argv[2], int(a[0]) if a else 0, zoom=a[1] if len(a) > 1 else None, centro=a[2:5] if len(a) > 4 else None)
    else: principal("plazas", MODELOS)

#!/usr/bin/env python3
"""Plantas y piedras generadas por codigo: ramitas de roble con musgo, agujas de pino, abanicos de palma, matas de pasto, helechos
y arbustos (tarjetas con recorte), corteza de palma y roca basaltica.
Uso: plantas.py <salida> [capa ...]      salida normal: datos/texturas/mat

Cada capa de follaje es un atlas (las celdas estan en CELDAS, que tambien lee blender/vegetacion.py); v = 0 es abajo.
El canal azul de _m es el recorte: 1 hoja, 0 afuera y un valor chico (hueco) en los claros de adentro de la mata, elegido para que
los niveles chicos de la textura conserven la misma cobertura: sin eso las agujas y el pasto desaparecen de lejos."""
import sys, os, math
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import procedurales as P
from procedurales import N, X, Y, espectro, gauss, voronoi, std, nor, hexa, var, guardar
from PIL import Image

# celdas de cada atlas: nombre -> (u0, v0, u1, v1)
CELDAS = {
    "hojas_roble": dict(rama=(0, 0, .5, .5), rama2=(.5, 0, 1, .5), copa=(0, .5, .5, 1), musgo=(.5, .5, .75, 1), musgo2=(.75, .5, 1, 1)),
    "hojas_pino": dict(rama=(0, 0, .5, .5), copete=(.5, 0, 1, .5), copa=(0, .5, .5, 1), seca=(.5, .5, .8, 1), pina=(.8, .5, 1, .75)),
    "hojas_palma": dict(sabal=(0, .4, .6, 1), palmito=(0, 0, .4, .4), palmito2=(.4, 0, .8, .4), seca=(.6, .4, .92, 1), tallo=(.93, .42, .99, .98), flor=(.8, 0, 1, .38)),
    "pasto_matas": dict(mata=(0, 0, .5, .5), mata_seca=(.5, 0, 1, .5), **{f"hoja{i}": (.005 + i * .05, .51, .045 + i * .05, .99) for i in range(9)}, espiga=(.46, .5, .56, 1), yuyo=(.56, .5, .72, 1), redonda=(.73, .76, .97, 1), flor=(.73, .52, .85, .74), flor2=(.86, .52, .98, .74)),
    "hojas_arbusto": dict(mirto=(0, 0, .5, .5), ancha=(.5, 0, 1, .5), helecho=(0, .5, .25, 1), helecho2=(.25, .5, .5, 1), bola=(.5, .5, 1, 1)),
}
def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def mez(a, b, t): return a + (b - a) * t
def H(h): return hexa(h).astype(np.float32)

class Lienzo:
    """Lienzo al doble de resolucion con color, inclinacion de la normal, rugosidad y cobertura. Coordenadas 0..1, y hacia arriba."""
    def __init__(s, semilla=1, ss=2):
        s.m = M = N * ss; s.ss = ss; s.c = np.zeros((M, M, 3), np.float32); s.t = np.zeros((M, M, 2), np.float32); s.a = np.zeros((M, M), np.float32); s.r = np.zeros((M, M), np.float32); s.g = np.random.default_rng(semilla); s.lim = (0, 0, 1, 1)
    def _pinta(s, sl, m, col, tx, ty, rug, so=None):
        a = s.a[sl]; c = s.c[sl]; k = 1 - m
        if so is not None: c *= (1 - so * k)[..., None]
        c *= k[..., None]; c += col * m[..., None]; t = s.t[sl]; t *= k[..., None]; t[..., 0] += tx * m; t[..., 1] += ty * m; r = s.r[sl]; r *= k; r += rug * m; a *= k; a += m
    def _caja(s, xs, ys, pad):
        M = s.m; L = s.lim; i0, i1, j0, j1 = int(max(min(xs) - pad, L[0] * M)), int(min(max(xs) + pad + 1, L[2] * M)), int(max(min(ys) - pad, L[1] * M)), int(min(max(ys) + pad + 1, L[3] * M))
        return None if i1 <= i0 or j1 <= j0 else (i0, i1, j0, j1)
    def hoja(s, x, y, ang, L, W, col, punta=None, curva=0.0, forma=(.38, 1.0, .9), nervio=.12, domo=.55, inc=(0, 0), rug=.5, sombra=.4, base=None, seca=0.0, pliegue=False, venas=0.0, rs=9):
        """Lamina con nervadura. forma: (donde es mas ancha, exponente hacia la base, exponente hacia la punta). seca: fraccion de punta seca."""
        M = s.m; x0, y0, L, W = x * M, y * M, L * M, W * M; ux, uy = math.cos(ang), math.sin(ang); ts = np.linspace(0, 1, 7); cc = curva * ts * ts * L / 2; q = s._caja(x0 + ux * ts * L - uy * cc, y0 + uy * ts * L + ux * cc, W / 2 + rs)
        if q is None: return
        i0, i1, j0, j1 = q; yy, xx = np.mgrid[j0:j1, i0:i1].astype(np.float32); dx, dy = xx + .5 - x0, yy + .5 - y0; u = dx * ux + dy * uy; w = -dx * uy + dy * ux; t = np.clip(u / L, 0, 1); d = w - curva * t * t * L / 2
        pm, e0, e1 = forma; h = np.where(t < pm, np.sin(np.clip(t / pm, 0, 1) * math.pi / 2) ** e0, np.cos(np.clip((t - pm) / (1 - pm), 0, 1) * math.pi / 2).clip(0) ** e1) * W / 2; q = np.minimum(h - np.abs(d), np.minimum(u, L - u) + .5); m = np.clip(q + .5, 0, 1)
        if m.max() <= 0: return
        v = d / np.maximum(h, .5); v = np.clip(v, -1, 1); c = np.broadcast_to(np.asarray(col, np.float32), (*t.shape, 3)).copy()
        if base is not None: c = mez(c, base, (1 - suave(0, .35, t))[..., None])
        if punta is not None: c = mez(c, punta, (suave(.45, 1, t) * .8)[..., None])
        if seca > 0: z = suave(1 - seca * 1.25, 1 - seca * .75, t + .10 * v * v); c = mez(c, H("a98a5a") * (.9 + .2 * s.g.random()), z[..., None])
        c *= (1 - .22 * v * v)[..., None]
        if nervio: c += (nervio * np.exp(-(d / max(W * .035, .8)) ** 2) * (1 - .6 * t))[..., None] * c.clip(.12) * 2.2
        if venas: c *= (1 + venas * np.sin(v * 17 + 1))[..., None]
        if pliegue: c *= (1 + .10 * np.sign(v))[..., None]
        nw = (np.sign(v) if pliegue else v) * domo; s._pinta((slice(j0, j1), slice(i0, i1)), m, c, inc[0] - uy * nw, inc[1] + ux * nw, rug, np.clip((q + rs) / rs, 0, 1) * sombra if sombra else None)
    def trazo(s, P_, w0, w1, col, rug=.7, sombra=.25, rs=5, domo=.6):
        """Linea de grosor variable por los puntos P_ (tallos, musgo)."""
        M = s.m; P_ = np.asarray(P_, np.float32) * M; n = len(P_) - 1
        for i in range(n):
            a, b = P_[i], P_[i + 1]; w = mez(w0, w1, i / max(1, n)) * M; q = s._caja((a[0], b[0]), (a[1], b[1]), w / 2 + rs)
            if q is None: continue
            i0, i1, j0, j1 = q; yy, xx = np.mgrid[j0:j1, i0:i1].astype(np.float32); D = b - a; l2 = max(float(D @ D), 1e-6); dx, dy = xx + .5 - a[0], yy + .5 - a[1]; t = np.clip((dx * D[0] + dy * D[1]) / l2, 0, 1); ex, ey = dx - t * D[0], dy - t * D[1]; r = np.hypot(ex, ey); m = np.clip(w / 2 - r + .5, 0, 1); k = domo / max(w / 2, .5)
            s._pinta((slice(j0, j1), slice(i0, i1)), m, np.broadcast_to(np.asarray(col, np.float32), (*r.shape, 3)), ex * k, ey * k, rug, np.clip((w / 2 - r + rs) / rs, 0, 1) * sombra if sombra else None)
    def rect(s, c, f):
        """Rellena una celda entera (sin recorte): f(u, v) -> color, tx, ty, rug, con u, v de 0 a 1."""
        M = s.m; i0, j0, i1, j1 = (int(round(q * M)) for q in c); yy, xx = np.mgrid[j0:j1, i0:i1].astype(np.float32); u, v = (xx + .5 - i0) / (i1 - i0), (yy + .5 - j0) / (j1 - j0); col, tx, ty, r = f(u, v); s._pinta((slice(j0, j1), slice(i0, i1)), np.ones_like(u), col, tx, ty, r)
    def guardar(s, sal, k, hueco=.3, env=9, relieve=1.0, var_=.05):
        q = s.ss; red = lambda a: a.reshape(N, q, N, q, *a.shape[2:]).mean((1, 3)); c, t, a, r = red(s.c), red(s.t), red(s.a), red(s.r); G = lambda z, g: ndi.gaussian_filter(z, (g, g) + (0,) * (z.ndim - 2), mode="constant")
        z = np.maximum(a, 1e-4); C = c / z[..., None]; R = r / z; T = t / z[..., None]; ok = a > .35
        # sangra el color de las hojas hacia los huecos para que los bordes no queden oscuros
        cc, tt, rr, aa = c * ok[..., None], t * ok[..., None], r * ok, a * ok; F, Fr = np.zeros_like(C), np.zeros_like(R); hecho = np.zeros_like(a)
        for g in (1.2, 3, 8, 24, 80):
            b = G(aa, g); m = (hecho < .5) & (b > .02); F[m] = (G(cc, g) / np.maximum(b, 1e-4)[..., None])[m]; Fr[m] = (G(rr, g) / np.maximum(b, 1e-4))[m]; hecho[m] = 1
        F[hecho < .5] = c.sum((0, 1)) / max(a.sum(), 1); C = np.where(ok[..., None], C, F); R = np.where(ok, R, np.maximum(Fr, .4)); T = np.where(ok[..., None], T, 0)
        C = C * (1 + var_ * espectro(1.8, 900, 2, 90)[::-1, :, None]); al = np.maximum(a, hueco * suave(.10, .34, G(a, env)))
        n = np.concatenate([np.clip(T, -.85, .85) * relieve, np.ones((N, N, 1), np.float32)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True); S = lambda z, e, ca: Image.fromarray(np.rint(np.clip(z[::-1], 0, 1) * 255).astype(np.uint8)).save(f"{sal}/{k}_{e}.jpg", quality=ca, subsampling=0, optimize=True)
        S(C, "c", 88); S(n * .5 + .5, "n", 88); S(np.stack([R, np.zeros_like(R), al], 2), "m", 90); print(k, f"ok, cobertura {float((a > .5).mean()):.0%}", flush=True)

# ---------------------------------------------------------------- roble de Virginia
def _verde(g, base, dv=.18, dh=.10):
    """Un verde con brillo y tono al azar (mas amarillo o mas azulado)."""
    k = 1 + g.normal() * dv; h = g.normal() * dh; return np.clip(np.asarray(base) * k * np.array([1 + h, 1 + h * .25, 1 - h * .8]), .02, .9).astype(np.float32)
def hoja_roble(L, x, y, ang, esc, luz=1.0):
    g = L.g; r = g.random(); incl = g.uniform(.45, 1); col = _verde(g, H("55692f")) if r > .16 else _verde(g, H("7c8a5c"), .1, .05) if r > .05 else _verde(g, H("8f8a3c"), .15) if r > .018 else _verde(g, H("7d5a34"), .2)
    L.hoja(x, y, ang, .078 * esc * g.uniform(.7, 1.12), .034 * esc * incl * g.uniform(.8, 1.15), col * luz, punta=col * luz * 1.12, curva=g.normal() * .35, forma=(.56, .75, .62), nervio=.16, domo=.5, inc=(g.normal() * .28, g.normal() * .28), rug=.42 + .1 * g.random(), sombra=.42)
def ramita(L, c, x, y, ang, largo, n, hoja, col, w=.0045, curva=0.0, abre=.95, luz0=.8, luz1=1.08, final=3):
    """Tallo fino con hojas alternas; devuelve los puntos."""
    g = L.g; P_ = []; a = ang; px, py = x, y
    for i in range(9): P_.append((px, py)); a += curva / 8 + g.normal() * .05; px += math.cos(a) * largo / 8; py += math.sin(a) * largo / 8
    L.trazo(P_, w, w * .35, col); T = np.linspace(.12, 1, n)
    for i, t in enumerate(T):
        k = min(7, int(t * 8)); f = t * 8 - k; p = np.array(P_[k]) * (1 - f) + np.array(P_[k + 1]) * f; d = math.atan2(P_[k + 1][1] - P_[k][1], P_[k + 1][0] - P_[k][0]); hoja(L, p[0], p[1], d + (1 if i % 2 else -1) * abre * g.uniform(.65, 1.15), 1, mez(luz0, luz1, t))
    for i in range(final): hoja(L, *P_[-1], d + g.normal() * .4, 1, luz1)
    return P_
def _rama_hojosa(L, c, hoja, tallo, lados, n, largo, abre=.8, curva=.25, w=.007, alto=.9, luz=(.72, 1.06)):
    """Ramita grande que entra por el medio de abajo de la celda: eje, ramitas laterales y hojas."""
    g = L.g; u0, v0, u1, v1 = c; W, H_ = u1 - u0, v1 - v0; L.lim = (u0 + .006, v0 + .004, u1 - .006, v1 - .006); x, y, a = (u0 + u1) / 2, v0 + .002, math.pi / 2 + g.normal() * .06; eje = []; k = 14
    for i in range(k + 1): eje.append((x, y, a)); a += curva / k * math.sin(i * .5) + g.normal() * .035; x += math.cos(a) * H_ * alto / k; y += math.sin(a) * H_ * alto / k
    J = [(i, s) for i in range(lados) for s in (-1, 1)]; ram = []
    for i, s in J: t = (i + .5 + (s > 0) * .5) / (lados + .5) * .86 + .05; q = eje[min(k, int(t * k))]; ram.append((t, s, q))
    L.trazo([e[:2] for e in eje], w, w * .4, tallo)
    for j in g.permutation(len(ram)):
        t, s, (px, py, pa) = ram[j]; l = largo * W * mez(1.0, .55, abs(t - .35) / .65) * g.uniform(.8, 1.15); ramita(L, c, px, py, pa + s * abre * g.uniform(.75, 1.2), l, n, hoja, tallo, w * .55, curva=-s * .5 * g.random(), luz0=luz[0], luz1=luz[1])
    ramita(L, c, *eje[-3][:2], eje[-1][2], largo * W * .5, n // 2, hoja, tallo, w * .4)
def _bola_hojosa(L, c, hoja, n, luz=(.55, 1.12), radio=.47):
    """Racimo visto de frente: hojas de afuera hacia el medio, mas claras las de adelante."""
    g = L.g; u0, v0, u1, v1 = c; L.lim = (u0 + .006, v0 + .006, u1 - .006, v1 - .006); cx, cy, R = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) * radio; r = np.sort(np.sqrt(g.random(n)))[::-1]; an = g.random(n) * 2 * math.pi; lob = 1 + .10 * np.sin(an * 5 + 1) + .07 * np.sin(an * 8)
    for i in range(n): q = r[i] * .86 * lob[i]; z = math.sqrt(max(0, 1 - r[i] ** 2)); hoja(L, cx + math.cos(an[i]) * R * q, cy + math.sin(an[i]) * R * q, an[i] + g.normal() * (.5 + z), 1, mez(luz[0], luz[1], z * .8 + .2 * g.random()))
def _racimos(L, c, hoja, m, n, r0, luz=(.45, 1.12), radio=.36):
    """Varios manojos con claros entre medio (los de adelante tapan a los de atras): se sigue viendo hojoso aunque la tarjeta sea chica."""
    g = L.g; u0, v0, u1, v1 = c; W = u1 - u0; L.lim = (u0 + .006, v0 + .006, u1 - .006, v1 - .006); cx, cy = (u0 + u1) / 2, (v0 + v1) / 2
    for k in range(m):
        q = 1 - k / (m - 1); a = k * 2.39996 + .7; R = W * radio * math.sqrt(q) * g.uniform(.9, 1.1); x, y = cx + math.cos(a) * R, cy + math.sin(a) * R; rr = W * r0 * g.uniform(.8, 1.15); z0 = mez(.72, 1.0, 1 - q); r = np.sort(np.sqrt(g.random(n)))[::-1]; an = g.random(n) * 2 * math.pi
        for i in range(n): z = math.sqrt(max(0, 1 - r[i] ** 2)); al = math.sin(an[i]) * r[i]; hoja(L, x + math.cos(an[i]) * rr * r[i] * .8, y + math.sin(an[i]) * rr * r[i] * .8, an[i] + g.normal() * (.4 + z), 1, z0 * mez(luz[0], luz[1], float(np.clip(z * .6 + .25 + .30 * al, 0, 1))) * g.uniform(.9, 1.1))
def hojas_roble(o):
    L = Lienzo(11); C = CELDAS["hojas_roble"]; f = lambda L, x, y, a, e, l: hoja_roble(L, x, y, a, .47 * e, l); t = H("5b4f43")
    _rama_hojosa(L, C["rama"], f, t, 8, 18, .42); _rama_hojosa(L, C["rama2"], f, t, 7, 21, .46, abre=1.0, curva=-.4); _racimos(L, C["copa"], f, 15, 46, .15)
    g = L.g
    for k, n, la, me in (("musgo", 74, 1.0, ((-.24, .62, .055), (-.05, 1.0, .075), (.13, .74, .05), (.29, .45, .04))), ("musgo2", 46, .9, ((-.12, 1.0, .06), (.12, .66, .05), (.30, .36, .03)))):   # musgo espanol: mechones de hebras rizadas que cuelgan y se afinan
        u0, v0, u1, v1 = C[k]; L.lim = (u0 + .004, v0 + .004, u1 - .004, v1 - .001); W, Hh = u1 - u0, v1 - v0
        for i in range(n):
            xm, lm, am_ = me[int(min(len(me) - 1, g.random() ** 1.1 * len(me)))]; q = g.normal(); x = (u0 + u1) / 2 + (xm + float(np.clip(q, -1.8, 1.8)) * am_) * W; y = v1 - .001 - abs(q) * .012 * Hh; l = la * lm * Hh * g.uniform(.45, .97) * (1 - min(.8, abs(q) * .28)); m = 34; P_ = []; f1, f2 = g.uniform(.6, 1.4, 2); a0 = g.random() * 6.28; am = g.uniform(.004, .012)
            for j in range(m): z = j / (m - 1); P_.append((x + math.sin(a0 + z * 13 * f1) * am * (.3 + z) + math.sin(a0 * 2 + z * 26 * f2) * .0022 - q * am_ * z * W * .45, y - z * l))
            c = _verde(g, H(("8d9a7e", "a3aa92", "77846a")[g.integers(3)]), .12, .04); L.trazo(P_, .0036, .0016, c, .85, .3, 4)
            for j in range(3, m - 1, 3):   # hojitas finas como hilos
                a = -math.pi / 2 + g.normal() * .55; l2 = g.uniform(.012, .034); L.trazo([P_[j], (P_[j][0] + math.cos(a) * l2, P_[j][1] + math.sin(a) * l2)], .0022, .0010, c * g.uniform(.85, 1.15), .85, 0)
    L.guardar(o, "hojas_roble", .08)

# ---------------------------------------------------------------- pino de Florida
def _aguja(L, x, y, a, l, luz, seca=False):
    g = L.g; col = _verde(g, H("4d6a35") if not seca else H("8a5e36"), .16, .09); L.hoja(x, y, a, l, .0034, col * luz * .8, punta=col * luz * 1.2, curva=g.normal() * .35, forma=(.25, .5, .5), nervio=0, domo=.3, inc=(g.normal() * .2, g.normal() * .2), rug=.5, sombra=.3, seca=.12 if g.random() < .3 else 0, rs=5)
def hojas_pino(o):
    L = Lienzo(23); C = CELDAS["hojas_pino"]; g = L.g; t = H("6d5340"); esc = lambda c: (L.__setattr__("lim", (c[0] + .006, c[1] + .003, c[2] - .006, c[3] - .006)), c)[1]
    # Las agujas van en haces separados: asi, cuando la tarjeta se ve chica, quedan puntas y claros en lugar de una mancha maciza.
    u0, v0, u1, v1 = esc(C["rama"]); cx = (u0 + u1) / 2; L.trazo([(cx, v0), (cx + .004, v0 + .12), (cx, v0 + .25)], .011, .006, t); nh = 14
    for h in range(nh):
        z = (h + .5) / nh; s = 1 if h % 2 else -1; y = v0 + .045 + .20 * z; an = math.pi / 2 - s * mez(1.75, .10, z ** .9) * g.uniform(.9, 1.1); l = .235 * mez(.92, 1.0, math.sin(z * 3)) * g.uniform(.86, 1.02)
        for i in range(15): _aguja(L, cx + g.normal() * .003, y + g.normal() * .006, an + g.normal() * .046, l * g.uniform(.76, 1.02), mez(.62, 1.1, z) * g.uniform(.85, 1.15))
    u0, v0, u1, v1 = esc(C["copete"]); cx, cy = (u0 + u1) / 2, (v0 + v1) / 2   # copete visto de frente
    for r, nh, q in ((1.0, 11, .66), (.72, 8, .88), (.42, 6, 1.1)):
        a0 = g.random() * 6.28
        for h in range(nh):
            an = a0 + h * 2 * math.pi / nh + g.normal() * .08; l = .238 * r * g.uniform(.84, 1.02)
            for i in range(15): _aguja(L, cx + math.cos(an) * .006, cy + math.sin(an) * .006, an + g.normal() * .050, l * g.uniform(.76, 1.02), q * g.uniform(.85, 1.15))
    L.hoja(cx - .006, cy, 0, .014, .012, H("8a7048"), nervio=0, domo=.8)
    u0, v0, u1, v1 = esc(C["copa"])   # varias puntas juntas, para lejos
    for k in range(8):
        a = k * 2.4 + .4; r = .125 * math.sqrt((8 - k) / 8); cx, cy = (u0 + u1) / 2 + math.cos(a) * r, (v0 + v1) / 2 + math.sin(a) * r; a0 = g.random() * 6.28
        for h in range(9):
            an = a0 + h * 2 * math.pi / 9 + g.normal() * .1; l = .118 * g.uniform(.8, 1.05); q = mez(.7, 1.05, k / 7)
            for i in range(11): _aguja(L, cx, cy, an + g.normal() * .075, l * g.uniform(.75, 1.02), q * g.uniform(.8, 1.2))
    u0, v0, u1, v1 = esc(C["seca"]); cx = (u0 + u1) / 2   # manojo seco que cuelga
    for i in range(170): z = g.random(); _aguja(L, cx + g.normal() * .02, v1 - .03 - .16 * z, -math.pi / 2 + g.normal() * .42, .24 * g.uniform(.6, 1.05), mez(.75, 1.15, g.random()), True)
    u0, v0, u1, v1 = esc(C["pina"]); cx, cy = (u0 + u1) / 2, (v0 + v1) / 2   # pina: escamas en espiral
    for i in range(150): z = 1 - i / 150; a = i * 2.39996; r = math.sqrt(z); x, y = cx + math.cos(a) * r * .062, cy + math.sin(a) * r * .098; L.hoja(x - math.cos(a) * .012, y - math.sin(a) * .012, a, .032, .026, _verde(g, H("7a5a40"), .15, .04) * mez(1.15, .7, z), punta=H("a58662"), forma=(.6, .6, .5), nervio=.1, domo=.6, inc=(math.cos(a) * .5, math.sin(a) * .5), rug=.75, sombra=.6)
    L.guardar(o, "hojas_pino", .05, 7)

# ---------------------------------------------------------------- palmas
def hojas_palma(o):
    L = Lienzo(31); C = CELDAS["hojas_palma"]; g = L.g; amar = H("b4b070")
    # sabal: el nervio entra en la hoja y se curva; los segmentos salen de el
    u0, v0, u1, v1 = C["sabal"]; L.lim = (u0 + .005, v0 + .002, u1 - .005, v1 - .005); cx = (u0 + u1) / 2; W, Hh = u1 - u0, v1 - v0; n = 31; costa = lambda t: (cx, v0 + Hh * (.20 + .42 * t))
    for i in range(n - 1, -1, -1):
        for s in (-1, 1):
            t = 1 - i / (n - 1); an = math.pi / 2 + s * mez(2.15, .02, t ** .8); x, y = costa(t); l = Hh * mez(.40, .40, t) * (1 - .10 * math.sin(t * 9)) * (.9 + .25 * math.sin(math.pi * min(1, t * 1.05))) * g.uniform(.93, 1.05); col = _verde(g, H("70854a"), .10, .05)
            if x + math.cos(an) * l < u0 or x + math.cos(an) * l > u1: l = min(l, (W / 2 - .008) / max(abs(math.cos(an)), .1))
            L.hoja(x, y, an, l * (1 if i % 2 else .94), Hh * .043, col * (.98 if i % 2 else .86), punta=mez(col, H("a99f62"), .5), curva=-s * .16 + g.normal() * .10, forma=(.34, .35, 1.25), nervio=.14, domo=.5, inc=(-s * .10, 0), rug=.5, sombra=.30, seca=g.uniform(.03, .16) if g.random() < .6 else 0, pliegue=True, venas=.03, base=amar * .85)
    L.trazo([(cx, v0), *(costa(t) for t in np.linspace(0, 1, 8))], .014, .003, amar, .5, .3)
    for i in range(24): a = math.pi / 2 + g.uniform(-1, 1) * 1.5; r = Hh * g.uniform(.24, .33); x, y = cx + math.cos(a) * r, v0 + Hh * .42 + math.sin(a) * r; q = g.normal() * .012; L.trazo([(x, y), (x + q * .4, y - .014), (x + q, y - .032), (x + q * .8, y - .052)], .0016, .0011, H("c3b184"), .8, 0)   # hilos sueltos entre segmentos
    # palmito: abanico redondo y tieso
    for k, sc in (("palmito", 0), ("palmito2", .5)):
        u0, v0, u1, v1 = C[k]; L.lim = (u0 + .005, v0 + .002, u1 - .005, v1 - .005); W = u1 - u0; cx, cy = (u0 + u1) / 2, v0 + W * .40; m = 27
        for i in sorted(range(m), key=lambda i: -abs(i - m // 2)):
            t = (i / (m - 1) - .5) * 2; an = math.pi / 2 + t * 2.45; se = sc > 0 and g.random() < sc; col = _verde(g, H("7c9058") if not se else H("a89460"), .10, .06); l = W * .55 * (1 - .18 * abs(t) ** 2) * g.uniform(.9, 1.05); l = min(l, (W / 2 - .008) / max(abs(math.cos(an)), .1), (cy - v0 - .006) / max(-math.sin(an), .01) if math.sin(an) < 0 else 9)
            L.hoja(cx, cy, an, l, W * .088, col * (1 if i % 2 else .9), punta=mez(col, H("b0a468"), .4), curva=g.normal() * .10, forma=(.42, .6, 1.25), nervio=.16, domo=.55, inc=(math.cos(an) * -.12, 0), rug=.45, sombra=.32, seca=g.uniform(.05, .3) if g.random() < .35 + sc else 0, pliegue=True, venas=.03, base=amar)
        L.trazo([(cx, v0), (cx, cy)], .010, .012, amar * .9, .5, .3)
    # hoja vieja colgando, cerrada como un paraguas (punta hacia abajo; se engancha arriba)
    u0, v0, u1, v1 = C["seca"]; L.lim = (u0 + .005, v0 + .005, u1 - .005, v1 - .001); cx = (u0 + u1) / 2; Hh = v1 - v0
    for i in range(58): t = g.random(); col = _verde(g, mez(H("8b7456"), H("b49b72"), g.random()), .14, .05); L.hoja(cx + g.normal() * .012, v1 - .02 - .22 * Hh * t, -math.pi / 2 + g.normal() * .17, Hh * g.uniform(.45, .76), .024, col * .85, punta=col * 1.1, curva=g.normal() * .35, forma=(.4, .4, .8), nervio=.08, domo=.6, inc=(g.normal() * .2, 0), rug=.85, sombra=.45, pliegue=True, venas=.05)
    L.trazo([(cx, v1), (cx, v1 - .30 * Hh)], .014, .006, H("93805e"), .7, .4)
    # tallo: verde amarillento con bordes claros
    L.lim = (0, 0, 1, 1); L.rect(C["tallo"], lambda u, v: ((mez(H("96a05c"), H("768a48"), v[..., None]) * (1 - .35 * (2 * u - 1) ** 2)[..., None] * (1 + .06 * np.sin(u * 60))[..., None]).astype(np.float32), (2 * u - 1) * .7, u * 0, .45))
    # inflorescencia: ramas finas con bolitas
    u0, v0, u1, v1 = C["flor"]; L.lim = (u0 + .004, v0 + .002, u1 - .004, v1 - .004); cx = (u0 + u1) / 2; L.trazo([(cx, v0), (cx, v1 - .03)], .006, .002, H("a49c5e"))
    for i in range(34):
        t = g.random(); y = v0 + (v1 - v0) * (.12 + .8 * t); s = 1 if i % 2 else -1; l = .075 * (1.1 - t * .7); x1, y1 = cx + s * l, y + .03; L.trazo([(cx, y), (cx + s * l * .6, y + .026), (x1, y1 - .012)], .0024, .0012, H("b3a866"), .7, 0)
        for j in range(9): z = g.uniform(.25, 1); L.hoja(cx + s * l * z, y + .024 * z + g.normal() * .004, g.random() * 6.28, .007, .006, H("4a4a34") if g.random() < .5 else H("d9d2a6"), nervio=0, domo=.8, sombra=.2)
    L.guardar(o, "hojas_palma", .12, 7)

# ---------------------------------------------------------------- pasto
def _brizna(L, x, y, a, l, w, col, seca, curva=0.0, luz=1.0): g = L.g; L.hoja(x, y, a, l, w, col * luz, punta=col * luz * 1.15, base=H("a79f74") * .8, curva=curva, forma=(.16, .5, 1.1), nervio=.10, domo=.4, inc=(g.normal() * .3, 0), rug=.6, sombra=.34, seca=seca, rs=7)
def pasto_matas(o):
    L = Lienzo(41); C = CELDAS["pasto_matas"]; g = L.g; VE, SE = ("67863a", "76923f", "587a36", "82954a"), ("b09a66", "c0a977", "9c8656", "a89a5c")
    for k, ps in (("mata", .05), ("mata_seca", .72)):
        u0, v0, u1, v1 = C[k]; L.lim = (u0 + .004, v0 + .001, u1 - .004, v1 - .004); W = u1 - u0; J = np.sort(g.random(118))[::-1]
        for z in J:
            e = g.normal() * .42; x = (u0 + u1) / 2 + np.clip(g.normal() * .16 + e * .12, -.44, .44) * W; se = g.random() < ps; col = _verde(g, H((SE if se else VE)[g.integers(4)]), .12, .07); _brizna(L, x, v0 + .001, math.pi / 2 - e * .75, .47 * mez(.42, 1.0, z) * g.uniform(.8, 1.05) * (1 - .25 * abs(e)), .0105 * g.uniform(.7, 1.2), col, 0 if se else g.uniform(.03, .10 if ps < .3 else .35), -np.sign(e) * g.uniform(.1, .9), mez(1.12, .62, z))
        for i in range(2 if ps < .3 else 6): x = (u0 + u1) / 2 + g.normal() * .09 * W; a = math.pi / 2 + g.normal() * .16; l = .44 * g.uniform(.8, 1); L.trazo([(x, v0), (x + math.cos(a) * l, v0 + math.sin(a) * l)], .0030, .0016, H("a89a62"), .7, .2); [L.hoja(x + math.cos(a) * l * q, v0 + math.sin(a) * l * q, a + (1 if j % 2 else -1) * .45, .022, .007, _verde(g, H("a08a58"), .12), nervio=0, sombra=.2) for j, q in enumerate(np.linspace(.78, 1, 9))]
    # tiras de hoja para las briznas de geometria (sin recorte)
    T = [("6d8a3c", .10), ("819a49", .14), ("5c7a38", .08), ("8f9a4c", .32), ("84944a", .5), ("a99a5e", .75), ("b9a474", 1), ("a58c5c", 1), ("8a6a4c", .25)]
    for i, (h, sec) in enumerate(T):
        r1 = np.random.default_rng(50 + i); fv = r1.normal(size=24)
        def f(u, v, h=h, sec=sec, fv=fv):
            q = 2 * u - 1; c = np.broadcast_to(H(h), (*u.shape, 3)).copy(); c = mez(c, H("b7ad80"), (1 - suave(0, .16, v))[..., None] * .75); c = mez(c, H("b39a68"), (suave(1 - sec * 1.1, 1 - sec * .7, v + .07 * q * q) * (.85 if sec < 1 else .3))[..., None]); ve = np.interp(u, np.linspace(0, 1, 24), fv); c *= (1 + .07 * ve + .10 * np.exp(-(q / .07) ** 2) - .14 * q * q)[..., None] * (.70 + .38 * suave(0, .5, v))[..., None]; return c.astype(np.float32), q * .55 + ve * .08, v * 0, .58
        L.lim = (0, 0, 1, 1); L.rect(C[f"hoja{i}"], f)
    u0, v0, u1, v1 = C["espiga"]; L.lim = (u0 + .003, v0, u1 - .003, v1 - .003); cx = (u0 + u1) / 2; L.trazo([(cx, v0), (cx + .003, v0 + .3), (cx, v0 + .34)], .0055, .0035, H("9c9a5c"), .6, .2)   # espiga en V del pasto bahia
    for s in (-1, 1):
        P_ = [(cx + s * .036 * z ** .8, v0 + .33 + .15 * z) for z in np.linspace(0, 1, 9)]; L.trazo(P_, .003, .002, H("8a8650"), .6, .2)
        for j in range(60): z = g.random(); x, y = cx + s * .036 * z ** .8, v0 + .33 + .15 * z; L.hoja(x, y, math.pi / 2 - s * .25 + (1 if j % 2 else -1) * .6, .013, .008, _verde(g, H("84804a") if j % 3 else H("54402f"), .15), nervio=0, domo=.7, sombra=.3)
    u0, v0, u1, v1 = C["yuyo"]; L.lim = (u0 + .003, v0, u1 - .003, v1 - .003); cx = (u0 + u1) / 2   # yuyo de hoja ancha
    L.trazo([(cx, v0), (cx, v1 - .05)], .006, .003, H("86905a"), .6, .2)
    for j in range(26): z = (j + .5) / 26; s = 1 if j % 2 else -1; L.hoja(cx, v0 + .02 + .42 * z, math.pi / 2 - s * mez(1.25, .5, z) + g.normal() * .15, .072 * mez(1.0, .6, z), .024, _verde(g, H("64803a"), .12), punta=H("7f9448"), curva=s * .5, forma=(.45, .8, .9), nervio=.18, domo=.5, inc=(g.normal() * .2, g.normal() * .2), rug=.5, sombra=.4, seca=.2 if g.random() < .25 else 0)
    u0, v0, u1, v1 = C["redonda"]; L.lim = (u0, v0, u1, v1); cx, cy, R = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) * .45   # hoja redonda (sombrerito)
    for i in range(22): a = i / 22 * 2 * math.pi; L.hoja(cx, cy, a, R * (1 + .04 * math.sin(i * 5)), R * .42, H("6e9240") * (1 + .05 * math.sin(i * 2.4)), punta=H("7da04c"), forma=(.82, .8, .35), nervio=.25, domo=.35, inc=(math.cos(a) * .25, math.sin(a) * .25), rug=.35, sombra=0)
    for k, c1, c2, m in (("flor", "e3c02c", "f2d548", 34), ("flor2", "e8e6e2", "f6f4ee", 22)):   # flores de yuyo: amarilla y blanca con boton
        u0, v0, u1, v1 = C[k]; L.lim = (u0, v0, u1, v1); cx, cy, R = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) * .46
        for i in range(m): a = i * 2.39996; q = 1 - .45 * (i / m if k == "flor" else 0); L.hoja(cx, cy, a, R * q, R * .30, H(c1) * g.uniform(.88, 1.08), punta=H(c2), forma=(.7, .8, .5), nervio=0, domo=.4, inc=(math.cos(a) * .3, math.sin(a) * .3), rug=.7, sombra=.3)
        for i in range(60): a = g.random() * 6.28; r = R * .20 * math.sqrt(g.random()); L.hoja(cx + math.cos(a) * r, cy + math.sin(a) * r, a, .006, .005, H("b98a1e") * g.uniform(.8, 1.2), nervio=0, domo=.8, sombra=.25)
    L.guardar(o, "pasto_matas", .16, 7)

# ---------------------------------------------------------------- arbustos y helecho
def hojas_arbusto(o):
    L = Lienzo(53); C = CELDAS["hojas_arbusto"]; g = L.g; t = H("6a5a48")
    def mirto(L, x, y, a, e, l): c = _verde(g, H("76883f"), .15, .10); L.hoja(x, y, a, .050 * g.uniform(.7, 1.15), .0125 * g.uniform(.65, 1.1), c * l, punta=c * l * 1.15, curva=g.normal() * .3, forma=(.62, .8, .7), nervio=.14, domo=.45, inc=(g.normal() * .3, g.normal() * .3), rug=.45, sombra=.4, seca=.25 if g.random() < .05 else 0)
    def ancha(L, x, y, a, e, l): c = _verde(g, H("577634"), .15, .09) if g.random() > .05 else _verde(g, H("a39a3c"), .1); L.hoja(x, y, a, .048 * g.uniform(.65, 1.15), .027 * g.uniform(.55, 1.05), c * l, punta=c * l * 1.08, curva=g.normal() * .35, forma=(.40, .65, .95), nervio=.22, domo=.5, inc=(g.normal() * .3, g.normal() * .3), rug=.33, sombra=.45)
    _rama_hojosa(L, C["mirto"], mirto, t, 7, 17, .42, abre=.70, alto=.94); _rama_hojosa(L, C["ancha"], ancha, H("5d6a3c"), 7, 11, .42, abre=.86, alto=.93)
    for k, se in (("helecho", 0), ("helecho2", .45)):   # fronda: raquis y pinnas que se achican hacia la punta
        u0, v0, u1, v1 = C[k]; L.lim = (u0 + .003, v0, u1 - .003, v1 - .003); cx = (u0 + u1) / 2; Hh = v1 - v0; ra = lambda z: cx + .012 * math.sin(z * 2.2); n = 46
        for i in range(n):
            z = .10 + .88 * i / (n - 1); w = .104 * (1 - z ** 2.1) ** .85 * (.45 + .55 * float(suave(.05, .32, z))) + .006
            for s in (-1, 1):
                sc = se * g.random() + (.5 if g.random() < .06 else 0); c = _verde(g, mez(H("668a35"), H("a07c48"), min(1, sc)), .10, .06); L.hoja(ra(z), v0 + Hh * z, math.pi / 2 - s * mez(1.45, .85, z), w * g.uniform(.92, 1.04), .0185 * mez(1, .5, z), c, punta=c * 1.12, curva=s * .5, forma=(.22, .5, .85), nervio=.2, domo=.4, inc=(g.normal() * .12, g.normal() * .12), rug=.6, sombra=.3, seca=g.uniform(.1, .4) if g.random() < .15 + se else 0)
        L.trazo([(ra(z), v0 + Hh * z) for z in np.linspace(0, .97, 14)], .0065, .0018, H("7d7440"), .6, .3)
    def chica(L, x, y, a, e, l): c = _verde(g, H("5f7a38"), .16, .10); L.hoja(x, y, a, .034 * g.uniform(.7, 1.15), .017 * g.uniform(.6, 1.1), c * l, punta=c * l * 1.12, curva=g.normal() * .3, forma=(.5, .7, .7), nervio=.14, domo=.5, inc=(g.normal() * .3, g.normal() * .3), rug=.42, sombra=.45)
    _racimos(L, C["bola"], chica, 17, 58, .135); L.guardar(o, "hojas_arbusto", .05)

# ---------------------------------------------------------------- corteza de palma y roca
def corteza_palma(o):
    """Tronco de sabal: cicatrices de hojas en anillos torcidos, grietas verticales finas y liquen."""
    k = 19; r = np.random.default_rng(61); on = 6 * np.sin(X / N * 2 * math.pi + 1) + espectro(2.2, 62, 1, 14) * 10 + espectro(1.6, 69, 6, 60) * 2.2; y = (Y + on) / N * k; i = np.floor(y).astype(int) % k; f = y % 1; an = r.uniform(.5, 1, k)[i]; anillo = np.exp(-((f - .5) / (.07 + .05 * an)) ** 2) * an * suave(-1.3, .3, espectro(2.0, 60, 2, 24))
    fib = ndi.uniform_filter1d(np.random.default_rng(63).standard_normal((N, N)), 70, axis=0, mode="wrap"); fib = std(gauss(fib, (0, 1.1))); gr = np.clip(std(gauss(ndi.uniform_filter1d(np.random.default_rng(64).standard_normal((N, N)), 38, axis=0, mode="wrap"), (0, 2.2))) - 1.35, 0, 2)
    h = -anillo * 5 + fib * .8 - gr * 5 + espectro(1.8, 65, 6) * 1.6 + np.exp(-((f - .64) / .07) ** 2) * 2.0 * an; liq = suave(.9, 1.7, espectro(2.0, 66, 3, 200))
    c = var("90877a", fib * .45 + espectro(1.9, 67) * .8 - anillo * 1.0, .10) * (1 - .38 * np.clip(gr, 0, 1))[..., None]; c = mez(c, hexa("b9beae") * (1 + .05 * espectro(1.2, 68, 40))[..., None], liq[..., None] * .55); guardar(o, "corteza_palma", c, gauss(h, .7), .5, .9)
def roca_basalto(o):
    """Roca oscura de grano fino: caras de fractura, grietas y vesiculas. Se tine para cada mundo."""
    d, i = voronoi(46, 71, 2, 11); t = np.random.default_rng(72).random((46, 3)); a = d[..., 1] - d[..., 0]; u = (X * (t[i[..., 0], 0] - .5) + Y * (t[i[..., 0], 1] - .5)); cara = std(np.sin(u / N * 9)) * .0; gri = np.exp(-(a / 3.2) ** 2) * suave(-.3, .6, espectro(2.2, 73, 1, 12)); h = espectro(2.9, 74, 2) * 9 + cara + (t[i[..., 0], 2] - .5) * 5 * np.clip(a / 10, 0, 1) - gri * 8 + espectro(1.7, 75, 24) * .8
    r = np.random.default_rng(76); v = np.zeros((N, N)); m = 1500; ra = 1.3 * (7 / 1.3) ** (r.random(m) ** 2.6); zo = suave(-.4, .8, espectro(2.2, 77, 1, 8))
    for k in range(m):
        cx, cy = r.random(2) * N
        if r.random() > zo[int(cy), int(cx)]: continue
        R = int(ra[k] + 2); ys, xs = (np.arange(-R, R + 1) + int(cy)) % N, (np.arange(-R, R + 1) + int(cx)) % N; q = np.hypot(*np.meshgrid(np.arange(-R, R + 1), np.arange(-R, R + 1) * r.uniform(1, 1.7), indexing="ij")) / ra[k]; ix = np.ix_(ys, xs); v[ix] = np.maximum(v[ix], np.clip(1 - q ** 2, 0, 1) ** .5 * min(1, ra[k] / 4))
    h -= v * 4.5; c = var("b4b0aa", espectro(1.7, 78) * .8 + espectro(.9, 79, 120) * .5 + (t[i[..., 0], 2] - .5) * .9, .09) * (1 - .45 * v - .35 * gri)[..., None]; guardar(o, "roca_basalto", c, gauss(h, .6), .42, np.clip(.84 + .05 * espectro(1.6, 80), .6, 1))

# ================================================================ arboles de ciudad y de jardin: ramitas en 3D
_un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
class Ramo:
    """Una celda de atlas dibujada en 3D: cada hoja es una superficie curva muestreada punto por punto y mirada de frente (z hacia el ojo); la muestra mas
    cercana tapa a las otras. De ahi salen solos el escorzo, las hojas que se pisan, el reves mas palido y la sombra de unas sobre otras.
    Medidas en metros: x de -w/2 a w/2, y de 0 (el borde por donde entra la ramita) a h."""
    def __init__(s, sem, cel, w, ss=3):
        s.g = np.random.default_rng(sem); s.cel = cel; i0, j0, i1, j1 = (int(round(q * N)) for q in cel); s.i0, s.j0, s.pw, s.ph, s.ss = i0, j0, i1 - i0, j1 - j0, ss; s.W, s.H = s.pw * ss, s.ph * ss; s.k = s.W / w; s.w, s.h = w, w * s.ph / s.pw
        n = s.W * s.H; s.z = np.full(n, -9., np.float32); s.c, s.n, s.r = np.zeros((n, 3), np.float32), np.zeros((n, 3), np.float32), np.zeros(n, np.float32); s.m = 7. * ss / s.k   # margen: siete pixeles de la textura
    def volcar(s, P, Nn, C, R):
        """Muestras sueltas: posicion, normal, color y rugosidad."""
        x, y = np.floor((P[:, 0] + s.w / 2) * s.k).astype(np.int64), np.floor(P[:, 1] * s.k).astype(np.int64); ok = (x >= 0) & (x < s.W) & (y >= 0) & (y < s.H); i = y[ok] * s.W + x[ok]; z = P[ok, 2].astype(np.float32); q = z > s.z[i]
        if not q.any(): return
        i, z, j = i[q], z[q], np.nonzero(ok)[0][q]; o = np.argsort(z, kind="stable"); i, z, j = i[o], z[o], j[o]; nn = Nn[j]; nn = np.where(nn[:, 2:] < 0, -nn, nn); s.z[i] = z; s.c[i] = C[j]; s.n[i] = nn; s.r[i] = R[j] if np.ndim(R) else R
    def _entra(s, P):
        """De un lote (hojas, a, b, 3) dice cuales caen enteras en la celda: una hoja cortada por el borde se nota."""
        x, y = P[..., 0].reshape(len(P), -1), P[..., 1].reshape(len(P), -1); return (np.abs(x).max(1) < s.w / 2 - s.m) & (y.min(1) > s.m * .3) & (y.max(1) < s.h - s.m)
    def hojas(s, O, D, A, L, W, col, forma=(.4, .8, 1.0), curva=.5, pliegue=.2, onda=.0, torcer=0.0, nervio=.18, venas=8, relieve=.22, dientes=(0, 0), reves=.38, rug=.5, claro=0.0, seca=0.0, borde=0.0, todas=False, apice=0.0):
        """m hojas simples. O nacimiento, D hacia donde crece, A cara de arriba, L largo, W ancho, col (m,3). forma: (donde es mas ancha, exponente hacia la base, hacia la punta).
        curva: cuanto se arquea (rad); pliegue: V a lo largo del nervio; apice: punta fina que se estira (0..1); seca: fraccion de la punta quemada."""
        O, D, A, col = (np.atleast_2d(np.asarray(q, float)) for q in (O, D, A, col)); m = max(len(O), len(D), len(np.atleast_1d(L))); g = s.g; ex = lambda q: np.broadcast_to(np.asarray(q, float), (m,)); O, D, A, col = (np.broadcast_to(q, (m, 3)) for q in (O, D, A, col)); L, W, curva, pliegue, torcer, seca, rug, onda = (ex(q) for q in (L, W, curva, pliegue, torcer, seca, rug, onda)); D = _un(D); S = _un(np.cross(D, A)); A = np.cross(S, D)
        nu, nv = int(np.clip(L.max() * s.k * 1.45, 7, 620)), int(np.clip(W.max() * s.k * 1.45, 5, 420)) | 1; t, v = np.linspace(0, 1, nu)[:, None], np.linspace(-1, 1, nv)[None]; pm, e0, e1 = forma; h = np.where(t < pm, np.sin(np.clip(t / pm, 0, 1) * math.pi / 2) ** e0, np.cos(np.clip((t - pm) / (1 - pm), 0, 1) * math.pi / 2).clip(0) ** e1)
        if apice: h = h * (1 - apice * np.exp(-((t - .90) / .09) ** 2) * .75)
        if dientes[0]: h = h * (1 - dientes[1] * ((t * dientes[0]) % 1) * np.sin(math.pi * t) ** .5)
        paso = max(1, int(2.5e6 // (nu * nv)))
        for a in range(0, m, paso):
            q = slice(a, a + paso); E = lambda z: z[q][:, None, None]; V3 = lambda z: z[q][:, None, None, :]; l, w, c = E(L), E(W), np.where(np.abs(E(curva)) < 1e-3, 1e-3, E(curva)); th = c * t; av, ba = np.sin(th) / c * l, (1 - np.cos(th)) / c * l; k = len(l); la = v * h * w / 2; f0, f1, f2 = (g.random((k, 1, 1)) for _ in range(3)); on = E(onda) * w * np.abs(v) ** 1.6 * np.sin((t * (2.2 + 1.6 * f0) + f1 + .37 * (v > 0)) * 2 * math.pi) * np.sin(math.pi * np.clip(t * 1.02, 0, 1)); alt = np.abs(la) * np.sin(E(pliegue)) - la * la / w * .7 * np.cos(E(pliegue)) * np.abs(E(pliegue) - .2) + on; gi = E(torcer) * t
            dn = V3(D) * np.sin(th)[..., None] + V3(A) * np.cos(th)[..., None]; sg = V3(S) * np.cos(gi)[..., None] + dn * np.sin(gi)[..., None]; n2 = dn * np.cos(gi)[..., None] - V3(S) * np.sin(gi)[..., None]; P = V3(O) + V3(D) * av[..., None] - V3(A) * ba[..., None] + sg * (la * np.cos(E(pliegue)))[..., None] + n2 * alt[..., None]
            du, dv = np.gradient(P, axis=1), np.gradient(P, axis=2); Nn = _un(np.cross(dv, du) + n2 * 1e-9); si = s._entra(P) if not todas else np.ones(k, bool)
            fv = (t * venas - np.abs(v) * (1.0 + .5 * h) * min(1, venas)) % 1 if venas else np.zeros((nu, nv)); lin = np.exp(-((fv - .5) / .13) ** 2) * np.clip(1.2 - np.abs(v), 0, 1) if venas else 0; ner = np.exp(-(la / (w * .022 + .6 / s.k)) ** 2) * (1 - .55 * t)
            C = V3(col) * (1 - .16 * v * v + .05 * np.sin(t * 9 + f2 * 6) * np.sin(v * 3 + f1 * 6))[..., None]; C = C * (1 + claro * suave(.35, 1, t))[..., None]
            if venas: Nn = Nn + (V3(D) * (np.sin(fv * 2 * math.pi) * relieve)[..., None] - sg * (np.sign(v) * np.sin(fv * 2 * math.pi) * relieve * .6)[..., None]) * np.clip(1.15 - np.abs(v), 0, 1)[..., None]; C = C * (1 + .10 * lin)[..., None]
            C = C + (nervio * ner)[..., None] * (V3(col) * 1.2 + np.array([.16, .17, .06])); C = C * (1 + borde * suave(.80, .98, np.abs(v)))[..., None]
            env = Nn[..., 2:] < 0; pal = V3(col).mean(-1, keepdims=True); C = np.where(env, mez(C, pal * np.array([.98, 1.12, .80]) * 1.25, reves), C)
            z = suave(1 - np.maximum(E(seca), 1e-3) * 1.2, 1 - np.maximum(E(seca), 1e-3) * .75, t + .10 * v * v * f0 - .06 * np.sin(v * 5 + f1 * 9)) * (E(seca) > 0); C = mez(C, H("9a7a4c") * (.75 + .4 * f2[..., None]), z[..., None]); C = np.clip(C, .008, .98)
            r = np.broadcast_to(E(rug) + .10 * env[..., 0], (k, nu, nv)); s.volcar(P[si].reshape(-1, 3), _un(Nn[si]).reshape(-1, 3), C[si].reshape(-1, 3), r[si].reshape(-1))
    def lobada(s, o, d, a, R, col, V, venas, cae=.35, cupula=.25, reves=.4, rug=.5, claro=.06, relieve=.3, seca=0.0):
        """Hoja de contorno libre (platano, arce, parra): V lista de (angulo en grados desde la punta, distancia al peciolo) de medio contorno, venas: angulos de los nervios."""
        g = s.g; d = _un(np.asarray(d, float)); S = _un(np.cross(d, a)); a = np.cross(S, d); Z = []
        for sg in (1, -1): Z += [(sg * math.radians(an + g.normal() * 1.3), r * (1 + g.normal() * .05)) for an, r in V if sg > 0 or an > 0]
        Z = np.array(sorted(Z)); Z = np.concatenate([[(Z[-1][0] - 2 * math.pi, Z[-1][1])], Z, [(Z[0][0] + 2 * math.pi, Z[0][1])]]); n = int(np.clip(2 * R * s.k * 1.4, 24, 720)); q = np.linspace(-1, 1, n) * R * 1.02; x, y = np.meshgrid(q, q); ro, an = np.hypot(x, y), np.arctan2(x, y)
        i = np.clip(np.searchsorted(Z[:, 0], an, side="right") - 1, 0, len(Z) - 2); a0, r0, a1, r1 = Z[i, 0], Z[i, 1], Z[i + 1, 0], Z[i + 1, 1]; lim = r0 * r1 * np.sin(a1 - a0) / np.maximum(r0 * np.sin(an - a0) + r1 * np.sin(a1 - an), 1e-6) * R; ok = ro < lim; u = ro / np.maximum(lim, 1e-6)
        ph = g.random(3) * 6.28; alt = -cupula * ro * ro / R * .6 + .035 * R * np.sin(an * 5 + ph[0]) * u * u + .02 * R * np.sin(an * 11 + ph[1]) * u ** 3; th = cae * np.clip(y / R, -.4, 1); alt = alt - np.abs(th) * np.maximum(y, 0) * .55 - .10 * x * x / R * g.uniform(-.5, 2.0)
        P = np.asarray(o, float) + S * x[..., None] + d * (y * np.cos(th * .8))[..., None] + a * alt[..., None]; du, dv = np.gradient(P, axis=0), np.gradient(P, axis=1); Nn = _un(np.cross(dv, du)); li, bu = np.zeros_like(x), np.zeros_like(x)
        for w in venas:
            w = math.radians(w); fi = x * math.cos(w) - y * math.sin(w); av = x * math.sin(w) + y * math.cos(w); den = av > 0; li = np.maximum(li, np.where(den, np.exp(-(fi / (.010 * R + .75 / s.k)) ** 2) * np.clip(1.15 - av / R, .25, 1), 0)); f = ((av - np.abs(fi) * .9) / R * 7.5) % 1; k = np.where(den, np.exp(-(fi / (.20 * R)) ** 2), 0); li = np.maximum(li, k * np.exp(-((f - .5) / .11) ** 2) * .38); bu += k * np.sin(f * 6.283)
        if not s._entra(np.where(ok[..., None], P, P[n // 2, n // 2])[None])[0]: return False
        c = np.asarray(col, float) * (1 - .10 * u ** 3 + claro * np.clip(y / R, -1, 1) + .05 * np.sin(x / R * 5 + ph[1]) * np.sin(y / R * 4 + ph[2]))[..., None]; env = Nn[..., 2:] < 0; c = np.where(env, mez(c, np.mean(col) * np.array([1.0, 1.10, .84]) * 1.32, reves), c); c = c + (li * (.14 if not env.mean() > .5 else .10))[..., None] * np.array([.62, .66, .30])
        if seca: z = suave(1 - seca, 1.02 - seca * .4, u + .12 * np.sin(an * 4 + ph[0])); c = mez(c, H("8f6d42"), z[..., None])
        Nn = Nn + d * (bu * relieve * .5)[..., None]; s.volcar(P[ok], _un(Nn[ok]), np.clip(c[ok], .008, .98), rug + .1 * env[ok][:, 0]); return True
    def palo(s, P, r0, r1, col, rug=.8, anillos=0.0):
        """Ramita o peciolo redondo por los puntos P."""
        P = np.atleast_2d(np.asarray(P, float)); d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); n = max(4, int(d[-1] * s.k * 1.5)); t = np.linspace(0, d[-1], n); Q = np.stack([np.interp(t, d, P[:, i]) for i in range(3)], 1); T = _un(np.gradient(Q, axis=0) + 1e-9); S = _un(np.cross(T, (0, 0, 1.)) + 1e-9); A = np.cross(S, T); m = max(4, int(max(r0, r1) * s.k * 4)); a = np.linspace(0, math.pi, m)[None, :, None]; r = np.maximum(mez(r0, r1, t / d[-1]), .55 / s.k)[:, None, None]; o = S[:, None] * np.cos(a) + A[:, None] * np.sin(a); Pp = Q[:, None] + o * r
        c = np.asarray(col, float) * (1 + .16 * np.sin(t * 900 + np.sin(t * 140) * 3) * anillos + .10 * np.sin(t * 310))[:, None, None] * np.ones((1, m, 1)); s.volcar(Pp.reshape(-1, 3), np.broadcast_to(o, Pp.shape).reshape(-1, 3), np.broadcast_to(c, Pp.shape).reshape(-1, 3), rug)
    def cerdas(s, O, D, L, w, col, curva=0.0, rug=.55, claro=.25):
        """Muchas agujas, estambres o hebras: O nacimiento, D direccion, L largo, w grosor."""
        O, D = np.asarray(O, float), _un(np.asarray(D, float)); m = len(O); L, w, cu = (np.broadcast_to(np.asarray(q, float), (m,)) for q in (L, w, curva)); col = np.broadcast_to(np.asarray(col, float), (m, 3)); S = _un(np.cross(D, (0, 0, 1.)) + 1e-9); A = np.cross(S, D); nt, nw = max(3, int(L.max() * s.k * 1.4)), max(1, int(math.ceil(w.max() * s.k * 1.3))); t = np.linspace(0, 1, nt)[None, :, None]; v = np.linspace(-1, 1, nw)[None, None] if nw > 1 else np.zeros((1, 1, 1)); E = lambda q: q[:, None, None]
        an = (1 - np.abs(t * 2 - .8).clip(0, 1) ** 3 * .6) if nw > 1 else np.ones_like(t); P = E(O) [..., 0, :][:, :, None] if False else O[:, None, None] + D[:, None, None] * (t * E(L))[..., None] + S[:, None, None] * (v * an * E(w) / 2 + E(cu) * E(L) * t * t)[..., None] + A[:, None, None] * (E(w) * .3 * (1 - v * v))[..., None]; Nn = np.broadcast_to(A[:, None, None] * 1.0 + S[:, None, None] * (v * .7)[..., None], P.shape); C = np.broadcast_to(col[:, None, None] * (1 - claro / 2 + claro * t)[..., None], P.shape)
        s.volcar(P.reshape(-1, 3), _un(Nn).reshape(-1, 3), np.clip(C, .008, .98).reshape(-1, 3), rug)
    def pega(s, L, fondo=.62, oc=.9, radios=(.006, .016, .04), cielo=.45):
        """Oscurece lo de atras y los rincones, baja la resolucion y lo pone en el lienzo L (de resolucion simple). cielo: cuanta luz de arriba queda
        pintada en el color (hojas que miran al cielo mas claras): de lejos la normal se promedia y sin eso cada ramita se ve como una placa lisa."""
        Z = s.z.reshape(s.H, s.W); hay = Z > -8; zs = Z[hay]; lo, hi = np.percentile(zs, 3), np.percentile(zs, 97); f = mez(fondo, 1.0, suave(lo, hi, Z)); q = np.zeros_like(Z)
        for r in radios:
            for i in range(10):
                a = i * .6283 + r * 97; dx, dy = int(round(math.cos(a) * r * s.k)), int(round(math.sin(a) * r * s.k)); Y0, Y1, X0, X1 = max(0, dy), min(s.H, s.H + dy), max(0, dx), min(s.W, s.W + dx); o = np.zeros_like(Z); o[Y0 - dy:Y1 - dy, X0 - dx:X1 - dx] = np.clip((Z[Y0:Y1, X0:X1] - Z[Y0 - dy:Y1 - dy, X0 - dx:X1 - dx]) / r - .12, 0, 1.6); q += o / (10 * len(radios))
        f = f * np.exp(-oc * q * 1.5); n = s.n.reshape(s.H, s.W, 3); d = np.clip(n[..., 1] * .62 + n[..., 2] * .72 - n[..., 0] * .22, 0, 1); f = f * (1 + cielo * (d - d[hay].mean()) / max(d[hay].mean(), .1)); c = s.c.reshape(s.H, s.W, 3) * f[..., None]; t = np.clip(n[..., :2] / np.maximum(n[..., 2:], .25), -1.1, 1.1); re = lambda a: a.reshape(s.ph, s.ss, s.pw, s.ss, *a.shape[2:]).mean((1, 3)); h = hay.astype(np.float32); sl = (slice(s.j0, s.j0 + s.ph), slice(s.i0, s.i0 + s.pw)); L.c[sl] = re(c * h[..., None]); L.t[sl] = re(t * h[..., None]); L.a[sl] = re(h); L.r[sl] = re(s.r.reshape(s.H, s.W) * h)
    def eje(s, p, d, largo, n=12, curva=(0, 0, 0), ruido=.05):
        """Camino de una ramita: puntos y direcciones."""
        p, d = np.array(p, float), _un(np.array(d, float)); Q, T = [p], [d]
        for i in range(n): d = _un(d + np.asarray(curva, float) / n + s.g.normal(size=3) * ruido * (1, 1, .6)); p = p + d * largo / n; Q.append(p); T.append(d)
        return np.array(Q), np.array(T)
_c8 = lambda x, y, w, h: (x / 8, y / 8, (x + w) / 8, (y + h) / 8)
CELDAS.update(
    hojas_ciudad=dict(platano=_c8(0, 0, 3, 3), platano2=_c8(3, 0, 3, 3), abedul=_c8(6, 0, 2, 3), peral=_c8(0, 3, 3, 3), copa=_c8(3, 3, 3, 3), cipres=_c8(6, 3, 2, 3), abeto=_c8(0, 6, 2, 2), abeto2=_c8(2, 6, 2, 2), copa_rala=_c8(4, 6, 2, 2), tilo=_c8(6, 6, 2, 2)))
# medio contorno de las hojas anchas: (angulo desde la punta, distancia al peciolo)
PLATANO = [(0, 1.0), (7, .83), (13, .82), (18, .66), (25, .50), (32, .66), (37, .74), (44, .76), (50, .93), (56, .75), (64, .73), (70, .56), (79, .46), (89, .55), (97, .60), (105, .68), (113, .54), (124, .48), (138, .36), (155, .25), (172, .15), (180, .05)]
TILO = [(0, 1.0), (5, .88), (12, .80), (24, .74), (38, .72), (55, .70), (75, .66), (98, .61), (120, .54), (140, .45), (158, .34), (172, .20), (180, .07)]
def _tonos(g, m, base, dv=.13, dh=.06): return np.array([_verde(g, H(base), dv, dh) for _ in range(m)])
def _az(g, m, s): return g.normal(size=(m, 3)) * s
def _hoja_ancha(R, o, d, a, t, luz=1.0, V=PLATANO, ven=(0, 50, -50, 105, -105), base="5a7b37", vieja=.025):
    """Una hoja de contorno libre; si no entra en la celda prueba mas chica."""
    g = R.g; c = _verde(g, H(base), .13, .06) if g.random() > vieja else _verde(g, H("857c35"), .1, .05); cae, cu, ru, se = g.uniform(.15, .75), g.uniform(-.1, .45), .50 + .08 * g.random(), g.uniform(.05, .16) if g.random() < .08 else 0
    for _ in range(4):
        if R.lobada(o, d, a, t, c * luz, V, ven, cae=cae, cupula=cu, rug=ru, seca=se): return
        t *= .84
def _ramo_ancho(R, p, d, largo, n, t0=.072, t1=.118, abre=(48, 82), pec=(.045, .085), **k):
    """Ramita con hojas alternas de peciolo largo; las de abajo mas grandes."""
    g = R.g; Q, T = R.eje(p, d, largo, 12, (0, .1, .1), .05); R.palo(Q, .0045, .0018, H("6b5a3e") * .9)
    for i in range(n):
        f = (i + .5) / n; j = min(11, int(f * 12)); q, v = mez(Q[j], Q[j + 1], f * 12 - j), T[j]; an = math.radians(g.uniform(*abre)) * mez(1, .45, f ** 3) * (1 if i % 2 else -1); e = _un(np.array((v[0] * math.cos(an) + v[1] * math.sin(an), -v[0] * math.sin(an) + v[1] * math.cos(an), g.uniform(-.15, .5)))); l = g.uniform(*pec); b = q + e * l + (0, 0, .012); R.palo([q, q + e * l * .5 + (0, 0, .008), b], .0016, .0011, H("76803f"))
        _hoja_ancha(R, b, _un(e + g.normal(size=3) * (.25, .25, .15) + (0, -.05, -.10)), _un(np.array((g.normal() * .42, g.normal() * .42 + .12, 1.0))), mez(t1, t0, f ** 1.6) * g.uniform(.82, 1.12), **k)
    _hoja_ancha(R, Q[-1] + (0, 0, .02), _un(T[-1] + g.normal(size=3) * .2), np.array((g.normal() * .3, g.normal() * .3, 1)), t0 * 1.05, 1.06, **k)
def _roseta_ancha(R, c, n, r0, t0, t1, z=0.0, luz=1.0, **k):
    """Punta de rama vista de frente: hojas para todos lados, las chicas al medio y adelante."""
    g = R.g; c = np.array((*c, z), float)
    for i in range(n):
        f = i / max(1, n - 1); a = i * 2.39996 + g.normal() * .25; u = np.array((math.cos(a), math.sin(a), 0)); b = c + u * mez(r0, r0 * .06, f ** .8) + (0, 0, mez(-.10, .06, f)); _hoja_ancha(R, b, _un(u + g.normal(size=3) * .3 + (0, -.12, .05)), _un(np.array((u[0] * .25 + g.normal() * .35, u[1] * .25 + g.normal() * .35 + .05, 1))), mez(t1, t0, f) * g.uniform(.85, 1.12), mez(.92, 1.08, f) * luz, **k)
def d_platano(L, cel):
    R = Ramo(1101, cel, .70); _ramo_ancho(R, (.0, -.004, -.16), (-.55, 1, 0), .52, 7); _ramo_ancho(R, (.01, .0, -.14), (.62, 1, .0), .52, 7); _ramo_ancho(R, (0, .06, -.05), (-.95, .55, .1), .37, 5); _ramo_ancho(R, (.01, .10, -.05), (.95, .48, .12), .35, 5); _ramo_ancho(R, (0, -.004, .0), (-.02, 1, .08), .60, 8, .072, .112); R.pega(L, .45, 1.1)
def d_platano2(L, cel):
    """Tres puntas de rama vistas de frente, sueltas."""
    R = Ramo(1102, cel, .70); _roseta_ancha(R, (-.145, .20), 13, .155, .070, .112, -.09, .9); _roseta_ancha(R, (.15, .27), 14, .165, .070, .115, -.05, .97); _roseta_ancha(R, (-.05, .50), 14, .160, .068, .110, .04, 1.05)
    for a, b in (((0, -.004, -.12), (-.145, .20, -.12)), ((0, -.004, -.12), (.15, .27, -.10)), ((.04, .08, -.12), (-.05, .50, -.02))): R.palo([a, mez(np.array(a), np.array(b), .5) + (.01, .01, -.01), b], .0045, .003, H("6b5a3e") * .8)
    R.pega(L, .45, 1.1)
def d_copa(L, cel):
    """Follaje de hoja grande en manojos con claros: niveles lejanos."""
    R = Ramo(1103, cel, 1.32); g = R.g
    for i in range(13): f = i / 12; a = i * 2.39996 + 1; r = .47 * math.sqrt(1 - f * .98) * g.uniform(.86, 1.08); _roseta_ancha(R, (math.cos(a) * r, .66 + math.sin(a) * r), 12, .15, .072, .112, mez(-.16, .16, f), mez(.9, 1.04, f))
    R.pega(L, .48, 1.0, radios=(.012, .03, .07))
def _vara(R, p, d, largo, col="6b5a45", r=.0032, n=12, curva=(0, 0, 0), ruido=.05): Q, T = R.eje(p, d, largo, n, curva, ruido); R.palo(Q, r, r * .42, H(col)); return Q, T
def _sobre(Q, T, f): n = len(Q) - 1; x = np.clip(np.asarray(f) * n, 0, n - 1e-6); j = x.astype(int); return Q[j] + (Q[j + 1] - Q[j]) * (x - j)[:, None], T[j]
def _girar(v, an): c, s = np.cos(an), np.sin(an); return np.stack([v[:, 0] * c + v[:, 1] * s, -v[:, 0] * s + v[:, 1] * c, v[:, 2]], 1)
def _hojitas_en(R, Q, T, n, L_, W_, base, forma, pec=.03, abre=(.5, 1.25), sube=(-.1, .6), f0=.12, luz=1.0, caida=(0, 0, 0), dv=.13, dh=.06, tilt=.4, tallo="7d8446", **k):
    """n hojas simples alternas sobre la vara (Q, T)."""
    g = R.g; f = np.clip(np.linspace(f0, 1, n) + g.normal(size=n) * .012, 0, 1); q, v = _sobre(Q, T, f); an = g.uniform(*abre, n) * np.where(np.arange(n) % 2, 1, -1) * mez(1.0, .5, f ** 4); d = _girar(v, an); d[:, 2] = g.uniform(*sube, n); d = _un(d + np.asarray(caida, float)); l = pec * g.uniform(.6, 1.25, n)[:, None]; b = q + d * l
    if pec > .008:
        for i in range(n): R.palo([q[i], b[i]], .0011, .0008, H(tallo))
    D = _un(d + _az(g, n, (.22, .22, .15)) + np.asarray(caida, float) * .7); A = _un(np.stack([g.normal(size=n) * tilt, g.normal(size=n) * tilt + .08, np.ones(n)], 1)); s = g.uniform(.72, 1.14, n) * mez(1.0, .78, f ** 3); R.hojas(b, D, A, L_ * s, W_ * s * g.uniform(.85, 1.1, n), _tonos(g, n, base, dv, dh) * (luz * mez(.95, 1.07, f))[:, None], forma, **k)
def d_peral(L, cel):
    """Peral de calle: brotes cortos con manojos de hojas ovaladas y brillantes de 6 cm."""
    R = Ramo(1104, cel, .46); g = R.g; kw = dict(forma=(.40, .62, .80), apice=.5, curva=g.uniform(.2, .9), pliegue=.28, nervio=.16, venas=8, relieve=.16, rug=.40, claro=.06)
    for p, d, l, n in (((0, -.004, -.05), (-.55, 1, 0), .41, 5), ((0, -.004, -.05), (.58, 1, 0), .41, 5), ((0, .06, -.02), (-1, .60, .1), .25, 3), ((0, .09, -.02), (1, .55, .1), .24, 3), ((0, -.004, 0), (.02, 1, .05), .43, 6)):
        Q, T = _vara(R, p, d, l, "5c4a38", .003)
        for i in range(n):
            f = (i + .4) / n; q, v = _sobre(Q, T, np.array([f])); a = np.array([(1 if i % 2 else -1) * g.uniform(.6, 1.15)]); e = _girar(v, a)[0]; e[2] = g.uniform(-.1, .5); S, U = _vara(R, q[0], e, g.uniform(.03, .075), "5c4a38", .0024, 4); m = int(g.integers(3, 7)); _hojitas_en(R, S, U, m, .066, .046, "587936", pec=.022, abre=(.25, 1.35), f0=.35, tilt=.45, dv=.15, dh=.07, **kw)
        _hojitas_en(R, Q, T, 5, .058, .040, "64853c", pec=.018, abre=(.2, .9), f0=.8, **kw)
    R.pega(L, .45, 1.1, radios=(.004, .011, .028))
def d_tilo(L, cel): R = Ramo(1105, cel, .56); k = dict(V=TILO, ven=(0, 38, -38, 78, -78, 118, -118), base="597a38", pec=(.03, .05)); _ramo_ancho(R, (0, -.004, -.08), (-.6, 1, 0), .42, 9, .040, .066, **k); _ramo_ancho(R, (0, -.004, -.08), (.6, 1, 0), .42, 9, .040, .066, **k); _ramo_ancho(R, (0, -.004, 0), (0, 1, .08), .47, 12, .042, .064, **k); _ramo_ancho(R, (0, .1, -.03), (-1, .4, .1), .24, 6, .04, .06, **k); _ramo_ancho(R, (0, .1, -.03), (1, .4, .1), .24, 6, .04, .06, **k); R.pega(L, .48, 1.0)
def d_copa_rala(L, cel):
    """Manojos sueltos de hoja chica con mucho aire (peral, abedul) para lejos."""
    R = Ramo(1106, cel, .92); g = R.g; kw = dict(forma=(.40, .62, .80), curva=.5, pliegue=.25, nervio=.1, venas=0, rug=.45)
    for i in range(15):
        f = i / 14; a = i * 2.39996 + .4; r = .37 * math.sqrt(1 - f * .96) * g.uniform(.85, 1.1); c = np.array((math.cos(a) * r, .46 + math.sin(a) * r, mez(-.12, .12, f))); m = 17; b = g.random(m) * 6.283; u = np.stack([np.cos(b), np.sin(b), g.uniform(-.2, .7, m)], 1); o = c + u * (.085 * np.sqrt(g.random(m)))[:, None]; s = g.uniform(.75, 1.15, m); R.hojas(o, _un(u + _az(g, m, .3) + (0, -.1, 0)), _un(_az(g, m, .5) * (1, 1, 0) + (0, .1, 1)), .064 * s, .046 * s, _tonos(g, m, "5b7c38", .16, .07) * mez(.88, 1.06, f), **kw)
        R.palo([c + (0, 0, -.02), c * (.35, 1, 1) + (0, -.12, -.06)], .002, .003, H("5c4a38"))
    R.pega(L, .50, .9, radios=(.008, .02, .05))
def d_abedul(L, cel):
    """Ramitas finas que cuelgan sueltas de una rama acostada: la tarjeta va cabeza abajo, asi que el suelo queda para +y."""
    R = Ramo(1107, cel, .40); g = R.g; R.palo([(-.15, .012, -.02), (-.06, .004, -.01), (.05, .006, 0), (.155, .014, -.02)], .0028, .0018, H("5a4038"))
    for i, (x, l, z) in enumerate(((-.150, .30, -.03), (-.098, .50, 0), (-.045, .39, -.05), (.008, .57, .02), (.062, .33, -.03), (.104, .50, .01), (.156, .24, -.04))):
        Q, T = _vara(R, (x, .008, z), (x * .25 + g.normal() * .08, 1, 0), l, "5a4038", .0016, 14, (0, .2, 0), .045); _hojitas_en(R, Q, T, int(l / .033), .047, .034, "678540", (.26, .55, .95), pec=.012, abre=(.35, .95), sube=(-.35, .35), f0=.06, caida=(0, .35, 0), dv=.18, dh=.08, tilt=.6, apice=.6, dientes=(9, .16), curva=.35, pliegue=.18, nervio=.12, venas=7, rug=.52, relieve=.16)
    R.pega(L, .55, .8, radios=(.004, .01, .025))
def _cepillo(R, Q, T, n, l, w, base, ab=.95, dv=.16):
    """Ramita de conifera: agujas todo alrededor de la vara, peinadas hacia la punta."""
    g = R.g; f = g.random(n) ** .9; q, v = _sobre(Q, T, f); u = _un(np.cross(v, g.normal(size=(n, 3)))); u[:, 2] = np.abs(u[:, 2]) * .8 - .1; a = g.uniform(ab * .7, ab * 1.2, n)[:, None] * mez(1, .45, f ** 6)[:, None]; R.cerdas(q, v * np.cos(a) + u * np.sin(a), l * g.uniform(.75, 1.1, n) * mez(1, .7, f ** 4), w, _tonos(g, n, base, dv, .07) * (.80 + .3 * np.clip(u[:, 2:], 0, 1)), g.normal(size=n) * .10, rug=.55)
def d_abeto(L, cel):
    """Rama de abeto vista de arriba: eje y ramitas laterales con agujas cortas."""
    R = Ramo(1108, cel, .74); g = R.g; Q, T = _vara(R, (0, -.004, 0), (0, 1, 0), .69, "6a4e38", .006, 14, (0, 0, 0), .02); n = 22
    for i in range(n):
        f = .05 + .90 * i / (n - 1); q, v = _sobre(Q, T, np.array([f])); s = 1 if i % 2 else -1; l = .34 * (1 - f) ** .55 * g.uniform(.82, 1.08) * min(1, .45 + f * 3.2) + .03; e = _girar(v, np.array([s * g.uniform(.80, 1.0)]))[0]; e[2] = g.uniform(-.2, .05); Q2, T2 = _vara(R, q[0] + (0, 0, g.uniform(-.02, .02)), e, l, "6a4e38", .0028, 8, (0, .35, -.1), .04); _cepillo(R, Q2, T2, int(900 * l) + 60, .021, .0022, "415f34")
        for j in range(int(l / .055)):
            h = .22 + .7 * j / max(1, l / .055); q3, v3 = _sobre(Q2, T2, np.array([min(.97, h)])); e3 = _girar(v3, np.array([(1 if j % 2 else -1) * g.uniform(.65, .95)]))[0]; e3[2] = g.uniform(-.25, .15); Q3, T3 = _vara(R, q3[0], e3, l * mez(.42, .16, h) * g.uniform(.8, 1.15) + .012, "6a4e38", .002, 5, (0, .2, 0), .05); _cepillo(R, Q3, T3, 110, .018, .0021, "4e6f39")
    _cepillo(R, Q, T, 900, .022, .0023, "456536"); R.pega(L, .55, .8, radios=(.006, .016, .04))
def d_abeto2(L, cel):
    """Cortina de ramitas que cuelgan de una rama de abeto (borde de arriba = y 0) y manojo para lejos."""
    R = Ramo(1109, cel, .74); g = R.g
    for i in range(30):
        x = (i % 10 + .5 + g.normal() * .25) / 10 * .62 - .31; l = g.uniform(.34, .66) * (1 - .9 * abs(x)); z = (-.08, 0, .07)[i // 10]; Q, T = _vara(R, (x * .8, -.004, z), (x * .5, 1, 0), l, "6a4e38", .0028, 9, (0, .2, 0), .06); _cepillo(R, Q, T, int(1000 * l) + 80, .021, .0023, ("375231", "446336", "50713a")[i // 10])
        for j in range(int(l / .05)):
            h = .12 + .8 * j / max(1, l / .05); q3, v3 = _sobre(Q, T, np.array([min(.97, h)])); e3 = _girar(v3, np.array([(1 if j % 2 else -1) * g.uniform(.5, .9)]))[0]; Q3, T3 = _vara(R, q3[0], e3, g.uniform(.03, .10) * (1.2 - h), "6a4e38", .002, 5, (0, .3, 0), .05); _cepillo(R, Q3, T3, 80, .018, .0022, ("3c5a33", "486937", "54763c")[i // 10])
    R.pega(L, .5, .8, radios=(.006, .016, .04))
def d_cipres(L, cel):
    """Penachos verticales de cipres italiano: ramitas finas como cordones, apretadas y hacia arriba."""
    R = Ramo(1110, cel, .44); g = R.g; col = lambda f: ("314a2c", "3b5931", "476a37")[min(2, int(f * 3))]
    for i in range(30):
        f = i / 29; x = g.uniform(-.17, .17) * (1.0 if f < .7 else .8); y = g.uniform(-.004, .20); l = min(.62 - y - .035, g.uniform(.30, .50)) * (1 - .8 * abs(x)); Q, T = _vara(R, (x * .7, y if i % 3 else -.004, mez(-.06, .07, f)), (x * .8, 1, 0), l, "3e4a2a", .0025, 10, (-x * 1.5, 0, 0), .05); n = int(l / .0095)
        for j in range(n):
            h = (j + .5) / n; q, v = _sobre(Q, T, np.array([h])); e = _girar(v, np.array([(1 if j % 2 else -1) * g.uniform(.35, .75)])); e[0, 2] = g.uniform(-.2, .5); l2 = .075 * (1 - h) ** .6 * g.uniform(.7, 1.15) + .014; m = 9; w = np.linspace(.1, 1, m); o = q + e * (w * l2)[:, None]; a = np.where(np.arange(m) % 2, 1, -1) * g.uniform(.4, .8, m); e2 = _girar(np.repeat(e, m, 0), a); R.cerdas(np.concatenate([q, o]), np.concatenate([e, e2]), np.concatenate([[l2], l2 * .42 * (1.15 - w) + .006]), .0036, _tonos(g, m + 1, col(f), .13, .07), g.normal(size=m + 1) * .15, rug=.62, claro=.5)
    R.pega(L, .42, .9, radios=(.004, .012, .03))
_t5 = lambda c, f: (.375 + c * .3125, f / 3, .375 + (c + 1) * .3125, (f + 1) / 3)
CELDAS.update(
    hojas_tropical=dict(coco=(0, 0, .1875, 1), real=(.1875, 0, .375, 1), mango=_t5(0, 0), mango2=_t5(1, 0), pluma=_t5(0, 1), compuesta=_t5(1, 1), eucalipto=_t5(0, 2), copa_t=_t5(1, 2)))
MANGO = dict(forma=(.44, .72, .95), apice=.35, pliegue=.22, nervio=.34, venas=15, relieve=.13, rug=.36, onda=.10, claro=.05)
def _peine(R, n, largo, ancho, ang, base, viejas, planos=1, cae=(.1, .5), corte=.12, faltan=.08, dv=.16):
    """Media hoja de palma: el nervio es el borde izquierdo y los foliolos salen hacia la derecha y la punta, sueltos y desparejos (entre uno y otro se
    ve el cielo). largo, ang: funciones de t (0 base, 1 punta)."""
    g = R.g; x0 = -R.w / 2 - .004; tt = (np.arange(n) + .5) / n + g.normal(size=n) * .0022
    for t in g.permutation(tt):
        if g.random() < faltan: continue
        t = float(np.clip(t, 0, 1)); pl = g.integers(planos); a = ang(t) * g.uniform(.86, 1.12) + g.normal() * .05; l = largo(t) * g.uniform(.80, 1.06); y = t * (R.h - .03) * .985; tope = R.w - R.m * 1.6
        if l * math.sin(a) > tope: l = tope / math.sin(a) * g.uniform(.90, 1.0)
        if y + l * math.cos(a) > R.h - R.m: l = min(l, max(.05, (R.h - R.m - y) / max(math.cos(a), .1)) * g.uniform(.90, 1.0))
        z = (pl - (planos - 1) / 2) * .05 + g.normal() * .010; v = g.random() < viejas; c = _verde(g, H("8f8a48"), .12, .05) if v else _verde(g, H(base), dv, .07) * (.86 + .14 * pl); quiebre = g.random() < corte
        R.hojas([(x0, y, z)], [(math.sin(a), math.cos(a), (pl - (planos - 1) / 2) * .5 + g.uniform(-.10, .12))], [(g.normal() * .45 - .1, g.normal() * .30, 1)], l * (g.uniform(.45, .85) if quiebre else 1), ancho * g.uniform(.75, 1.15), [c], (.16, .28, .95), curva=g.uniform(*cae), pliegue=.50, nervio=.24, venas=0, rug=.42, seca=g.uniform(.04, .20) if g.random() < .45 else 0, todas=True, claro=.10, torcer=g.normal() * .45)
def d_coco(L, cel):
    R = Ramo(1201, cel, .74); _peine(R, 76, lambda t: float(np.interp(t, (0, .10, .32, .62, .86, 1), (.42, .62, .84, .76, .50, .26))), .036, lambda t: float(np.interp(t, (0, .25, .6, .9, 1), (1.38, 1.12, .86, .52, .25))), "597331", .05); R.pega(L, .66, .8, radios=(.006, .016, .04))
def d_real(L, cel):
    R = Ramo(1202, cel, .74); _peine(R, 138, lambda t: float(np.interp(t, (0, .10, .35, .70, .9, 1), (.40, .66, .80, .70, .44, .24))), .027, lambda t: float(np.interp(t, (0, .25, .6, .9, 1), (1.30, 1.05, .84, .55, .3))), "557a3a", .02, 3, (.1, 1.0), .05, .05); R.pega(L, .66, .7, radios=(.006, .016, .04))
def _verticilo(R, c, d, n, L_, W_, base, cae=(.4, 1.2), abre=(.35, 1.45), luz=1.0, nuevas=0.0, baja=.25, kw=MANGO):
    """Manojo de hojas largas en la punta de una ramita, abierto alrededor de d."""
    g = R.g; d = _un(np.asarray(d, float)); u = _un(np.cross(d, (.3, .2, 1.))); v = np.cross(d, u); a = np.arange(n) * 2.39996 + g.random() * 6; ab = mez(abre[1], abre[0], (np.arange(n) + .5) / n) * g.uniform(.85, 1.15, n); D = d * np.cos(ab)[:, None] + (u * np.cos(a)[:, None] + v * np.sin(a)[:, None]) * np.sin(ab)[:, None]; D = _un(D + np.array((0, -baja, 0)) * np.sin(ab)[:, None]); A = _un(np.stack([D[:, 0] * -.25 + g.normal(size=n) * .35, g.normal(size=n) * .35 + .15, np.full(n, 1.0)], 1)); o = np.asarray(c, float) + D * .018 - d * (np.arange(n)[::-1] / n * .05)[:, None]; s = g.uniform(.70, 1.10, n); col = _tonos(g, n, base, .14, .06) * luz; nu = g.random(n) < nuevas; col[nu] = _tonos(g, n, "7d7a3a", .1, .06)[nu]; R.hojas(o, D, A, L_ * s, W_ * s * g.uniform(.85, 1.12, n), col, curva=g.uniform(*cae, n), torcer=g.normal(size=n) * .35, **kw)
def d_mango(L, cel):
    R = Ramo(1203, cel, .72); g = R.g
    for p, d, l, m in (((0, -.004, -.10), (-.62, 1, .0), .37, 12), ((0, -.004, -.10), (.64, 1, .0), .37, 12), ((0, -.004, -.05), (-.30, 1, .1), .54, 12), ((0, -.004, -.05), (.34, 1, .1), .50, 12), ((0, -.004, 0), (.0, 1, .15), .34, 14)):
        Q, T = _vara(R, p, d, l, "5a5a34", .0055, 10, (0, .1, .2)); _hojitas_en(R, Q, T, 6, .19, .048, "4c6e34", MANGO["forma"], pec=.022, abre=(.6, 1.3), f0=.25, tilt=.4, curva=g.uniform(.3, 1.0), **{k: v for k, v in MANGO.items() if k != "forma"}); _verticilo(R, Q[-1] + (0, 0, .02), T[-1], m, .20, .050, "54763b", nuevas=.03, baja=.1)
    R.pega(L, .50, 1.0)
def d_mango2(L, cel):
    """Puntas de rama de frente: estrellas de hojas largas que caen, y un brote nuevo color bronce."""
    R = Ramo(1204, cel, .78); h = R.h
    for x, y, z, n, nu in ((-.21, .28, -.10, 11, 0), (.22, .34, -.09, 11, 0), (.02, .19, -.06, 11, 0), (-.15, .59, -.05, 12, 0), (.16, .62, -.03, 11, .1), (-.02, .42, .06, 13, .0)): _verticilo(R, (x, y, z), (R.g.normal() * .12, .05, 1), n, .185, .048, "54763b", (.5, 1.3), (.7, 1.5), mez(.9, 1.08, (z + .1) / .16), nu, .35)
    R.pega(L, .50, 1.0)
def _bipinnada(R, p, d, largo, pares, base, lp=.085, hoj=.0095, cae=1.0, z=0.0, luz=1.0):
    """Hoja doblemente plumosa (flamboyan, jacaranda, acacia): eje, pinas y foliolos de medio centimetro."""
    g = R.g; Q, T = R.eje((p[0], p[1], p[2] + z), d, largo, 14, (d[0] * .25, -cae * .35, -.15), .03); R.palo(Q, .0020, .0008, H("7c7f42")); f = np.linspace(.16, .985, pares); q, v = _sobre(Q, T, f); O, D, A, S = [], [], [], []
    for i in range(pares):
        for s in (-1, 1):
            l = lp * math.sin(math.pi * (.16 + .80 * f[i]) ** .9) ** .6 * g.uniform(.88, 1.08); e = _girar(v[i:i + 1], np.array([s * mez(1.35, .75, f[i])]))[0]; e[2] += g.uniform(-.25, .15); e = _un(e); m = max(5, int(l / hoj * 1.9)); w = (np.arange(m) + .5) / m; e2 = _un(np.cross(e, (0, 0, 1.))); eje = q[i] + e * (w * l)[:, None] - np.array((0, 0, 1.)) * (w ** 2 * l * .25)[:, None] + np.asarray(v[i]) * (w ** 2 * l * .12)[:, None]
            for k in (-1, 1): O.append(eje); D.append(np.broadcast_to(e * .55 + e2 * k, (m, 3)) + g.normal(size=(m, 3)) * .10); S.append(np.sin(math.pi * np.clip(w * .92 + .06, 0, 1)) ** .4)
            R.palo(eje[[0, m // 2, -1]], .0007, .0005, H("72803c"))
    O, D, S = np.concatenate(O), np.concatenate(D), np.concatenate(S); m = len(O); c = _verde(g, H(base), .10, .06); R.hojas(O, D, _un(g.normal(size=(m, 3)) * .28 + (0, 0, 1)), hoj * S * g.uniform(.85, 1.1, m), hoj * .42 * S, c * g.uniform(.82, 1.16, m)[:, None] * luz, (.5, .5, .5), curva=.2, pliegue=.05, nervio=0, venas=0, rug=.6)
def d_pluma(L, cel):
    """Rama con hojas doblemente plumosas alternas, sueltas y vencidas para un lado, con las pinas separadas: a la distancia queda como un helecho y no como una mano."""
    R = Ramo(1205, cel, .74); g = R.g; i = 0
    for p, d, l, m, z in (((0, -.004, -.05), (-.85, 1, 0), .27, 3, -.06), ((0, -.004, -.05), (.85, 1, 0), .29, 3, -.05), ((0, -.004, -.02), (-.18, 1, 0), .42, 6, .0)):
        Q, T = _vara(R, p, d, l, "6d6242", .0052, 10, (-d[0] * .2, 0, 0), .07)
        for k in range(m):
            f = (k + 1.0) / m; q, v = _sobre(Q, T, np.array([f * .999])); a = (0 if k == m - 1 else (1 if (k + i) % 2 else -1) * (-1 if i < 2 else 1) * mez(1.25, .65, f) * g.uniform(.85, 1.15)); e = _girar(v, np.array([a]))[0]; h = (.40 if k < m - 1 else .34) * g.uniform(.82, 1.1); _bipinnada(R, q[0], (e[0], e[1] - .10 * abs(a), .12), h, int(4 + h * 20), "56752f" if (i + k) % 3 else "648137", .088, .0098, .5 + 1.0 * abs(e[0]), z + .035 * g.random(), mez(.84, 1.06, (i * 3 + k) / 12))
        i += 1
    R.pega(L, .50, .9)
def _palmeada(R, b, d, a, t, base, luz=1.0):
    """Hoja compuesta de cinco foliolos (maquilishuat, ceiba): peciolo largo y dedos desparejos."""
    g = R.g; d = _un(np.asarray(d, float)); an = np.array((0, -.62, .62, -1.35, 1.35)) + g.normal(size=5) * .07; D = _girar(np.repeat(d[None], 5, 0), an); D[:, 2] = d[2] - .15 * np.abs(an) + g.normal(size=5) * .1; s = np.array((1.0, .86, .86, .52, .52)) * g.uniform(.92, 1.08, 5); o = np.asarray(b, float) + _un(D) * (t * np.array((.16, .13, .13, .06, .06)))[:, None]
    for i in range(5): R.palo([b, o[i]], .0011, .0009, H("7d8446"))
    R.hojas(o, D, _un(np.asarray(a, float) + g.normal(size=(5, 3)) * .15), t * s, t * s * .44, np.repeat(_verde(g, H(base), .13, .07)[None], 5, 0) * luz * g.uniform(.94, 1.06, 5)[:, None], (.46, .62, .72), apice=.5, curva=g.uniform(.2, .8, 5), pliegue=.18, nervio=.22, venas=10, relieve=.20, rug=.48, onda=.06, seca=g.uniform(.05, .2) if g.random() < .08 else 0)
def d_compuesta(L, cel):
    R = Ramo(1206, cel, .80); g = R.g
    for p, d, l, n in (((0, -.004, -.12), (-.62, 1, 0), .44, 5), ((0, -.004, -.12), (.62, 1, 0), .44, 5), ((0, -.004, 0), (0, 1, .05), .54, 7), ((0, .1, -.06), (-1, .45, 0), .24, 3), ((0, .1, -.06), (1, .45, 0), .24, 3)):
        Q, T = _vara(R, p, d, l, "6e6650", .0045, 10)
        for i in range(n):
            f = np.array([(i + .5) / n]); q, v = _sobre(Q, T, f)
            for s in (-1, 1): e = _girar(v, np.array([s * g.uniform(.65, 1.15)]))[0]; e[2] = g.uniform(-.15, .5); e = _un(e); lp = g.uniform(.05, .10); b = q[0] + e * lp; R.palo([q[0], q[0] + e * lp * .5 + (0, 0, .01), b], .0018, .0013, H("7d8446")); _palmeada(R, b, _un(e + (0, -.12, -.05)), (g.normal() * .4, g.normal() * .4 + .1, 1), mez(.150, .105, f[0]) * g.uniform(.82, 1.12), "547230", mez(.94, 1.06, f[0]))
        _palmeada(R, Q[-1] + (0, 0, .02), T[-1], (g.normal() * .3, g.normal() * .3, 1), .11, "5d7b34", 1.05)
    R.pega(L, .46, 1.0)
def d_eucalipto(L, cel):
    """Hebras que cuelgan sueltas de una ramita, con hojas de hoz verde grisaceo (tarjeta cabeza abajo: el suelo queda para +y)."""
    R = Ramo(1207, cel, .72); g = R.g; R.palo([(-.25, .02, -.02), (-.08, .004, -.01), (.10, .008, 0), (.26, .024, -.02)], .0045, .003, H("7a5648"))
    for i, (x, l, z) in enumerate(((-.250, .36, -.04), (-.155, .60, .02), (-.065, .44, -.06), (.030, .66, .03), (.120, .40, -.03), (.195, .60, .0), (.265, .32, -.05))):
        Q, T = _vara(R, (x, .012, z), (x * .12 + g.normal() * .10, 1, 0), l * .88, "7a5648", .0022, 12, (0, .3, 0), .05); m = max(5, int(l / .052)); f = np.linspace(.05, 1, m)
        for k, base in ((1, "62774a"), (-1, "6c8052")):
            q, v = _sobre(Q, T, np.clip(f + (.02 if k < 0 else 0), 0, 1)); an = np.where(np.arange(m) % 2, k, -k) * g.uniform(.25, .80, m); d = _girar(v, an) + np.array((0, .55, 0)) + _az(g, m, (.12, .12, .25)); s = g.uniform(.66, 1.12, m); R.hojas(q, d, _un(_az(g, m, (.9, .3, .4)) + (0, 0, .7)), .155 * s, .022 * s, _tonos(g, m, base, .18, .06), (.34, .55, 1.05), curva=g.normal(size=m) * .5, pliegue=.12, nervio=.22, venas=0, rug=.46, torcer=g.normal(size=m) * .7, reves=.15, seca=np.where(g.random(m) < .12, .15, 0))
    R.pega(L, .52, .8)
def d_copa_t(L, cel):
    """Copa tupida de hoja larga para lejos."""
    R = Ramo(1208, cel, 1.42); g = R.g; h = R.h
    for i in range(24): f = i / 23; a = i * 2.39996 + 2; r = .57 * math.sqrt(1 - f * .97) * g.uniform(.84, 1.06); _verticilo(R, (math.cos(a) * r, h / 2 + math.sin(a) * r * 1.04, mez(-.24, .14, f)), (math.cos(a) * .35, math.sin(a) * .35 + .1, 1), 10, .165, .048, "54763b", (.4, 1.2), (.5, 1.5), mez(.86, 1.08, f), .01, .3, dict(MANGO, venas=0, relieve=0))
    R.pega(L, .48, 1.0, radios=(.012, .03, .07))
CELDAS.update(
    flores_arbol=dict(racimo=_c8(0, 0, 3, 3), racimo2=_c8(3, 0, 3, 3), panicula=_c8(6, 0, 2, 3), flamboyan=_c8(0, 3, 3, 3), buganvilia=_c8(3, 3, 3, 3), espiga_f=_c8(6, 3, 2, 3), copa_f=_c8(0, 6, 2, 2), copa_f2=_c8(2, 6, 2, 2), margaritas=_c8(4, 6, 2, 2), petunias=_c8(6, 6, 2, 2)))
# Los petalos van casi blancos (el material los tine); la garganta y el revés un poco mas oscuros para que quede dibujo despues del tinte.
def _blancos(g, m, base="f1eaec", dv=.05): return np.clip(H(base)[None] * (1 + g.normal(size=(m, 1)) * dv) * (1 + g.normal(size=(m, 3)) * .012), .05, .97)
def _marcos(D): D = _un(np.asarray(D, float)); U = _un(np.cross(D, np.where(np.abs(D[:, 2:]) < .9, (0, 0, 1.), (1., 0, 0)))); return D, U, np.cross(D, U)
def _discos(R, c, d, r, col, rug=.6):
    """Circulitos planos (gargantas, centros de margarita)."""
    D, U, W = _marcos(d); n = max(5, int(r.max() * R.k * 2.6)); q = np.linspace(-1, 1, n); x, y = np.meshgrid(q, q); ok = x * x + y * y < 1; x, y = x[ok], y[ok]; P = np.asarray(c)[:, None] + (U[:, None] * x[None, :, None] + W[:, None] * y[None, :, None]) * r[:, None, None] + D[:, None] * ((1 - x * x - y * y)[None, :, None] * r[:, None, None] * .35); Nn = _un(D[:, None] + (U[:, None] * x[None, :, None] + W[:, None] * y[None, :, None]) * .6); C = np.broadcast_to(np.asarray(col, float)[:, None], P.shape); R.volcar(P.reshape(-1, 3), Nn.reshape(-1, 3), C.reshape(-1, 3), rug)
def _corolas(R, B, D, l, ra, col, n=5, forma=(.62, .55, .40), abre=.25, ancho=1.05, gar=.62, tubo=True, onda=.07, garg="d9c08a", curva=(.1, .8), largo=.95, rg=.36):
    """Flores de n petalos con tubo: B nacimiento, D eje (hacia donde miran), l largo del tubo, ra radio."""
    g = R.g; D, U, W = _marcos(D); m = len(D); l, ra = (np.broadcast_to(np.asarray(q, float), (m,)) for q in (l, ra)); B = np.asarray(B, float); bo = B + D * l[:, None]
    if tubo:
        for i in range(m): R.palo([B[i], B[i] + D[i] * l[i] * .55, bo[i]], ra[i] * .16, ra[i] * .40, col[i] * .80, .6)
    _discos(R, bo - D * (ra * .10)[:, None], D, ra * rg, H(garg)[None] * np.ones((m, 1)) * gar)
    a = (np.arange(n)[None] + g.random((m, 1))) * 2 * math.pi / n + g.normal(size=(m, n)) * .06; Ra = U[:, None] * np.cos(a)[..., None] + W[:, None] * np.sin(a)[..., None]; O = bo[:, None] + Ra * (ra * .28)[:, None, None]; Dp = Ra + D[:, None] * (abre + g.normal(size=(m, n)) * .10)[..., None]; A = D[:, None] - Ra * .15; s = (ra[:, None] * g.uniform(.86, 1.1, (m, n))).ravel(); C = np.repeat(col, n, 0) * g.uniform(.93, 1.05, m * n)[:, None]
    R.hojas(O.reshape(-1, 3), Dp.reshape(-1, 3), A.reshape(-1, 3), s * largo, s * ancho, C, forma, curva=g.uniform(*curva, m * n), pliegue=.10, onda=onda, nervio=.0, venas=4, relieve=.035, rug=.62, reves=.12, claro=.06, todas=False)
def _bola_flores(R, c, d, n, r, l, ra, base="f1eaec", luz=1.0, abanico=1.25, rudo=.22, **k):
    """Ramillete: n trompetas que salen de un punto hacia todos lados (menos hacia atras); rudo: cuanto se despareja el contorno."""
    g = R.g; d = _un(np.asarray(d, float)); D, U, W = _marcos(np.repeat(d[None], n, 0)); a = np.arange(n) * 2.39996 + g.random() * 6; t = abanico * np.sqrt((np.arange(n) + .3) / n); D = D * np.cos(t)[:, None] + (U * np.cos(a)[:, None] + W * np.sin(a)[:, None]) * np.sin(t)[:, None] + g.normal(size=(n, 3)) * (.05 + rudo); col = _blancos(g, n, base, .07) * luz * mez(1.05, .90, t / abanico)[:, None]; _corolas(R, np.asarray(c, float) + D * r * .15, D, l * g.uniform(1.05 - rudo * 2.2, 1.05 + rudo, n), ra * g.uniform(.82, 1.12, n), col, **k)
def _pimpollos(R, c, n, r, L_, base="cfc3b4"): g = R.g; d = _un(g.normal(size=(n, 3)) + (0, .2, .6)); R.hojas(np.asarray(c, float) + d * r * .3, d, g.normal(size=(n, 3)), L_ * g.uniform(.7, 1.2, n), L_ * .34, _blancos(g, n, base, .08), (.6, .6, .5), curva=.2, pliegue=.1, nervio=0, venas=0, rug=.6)
def _ramilletes(R, J, chico=.034, grande=.066, ra=.029, sueltas=3):
    """Ramilletes de tamanos desparejos en los puntos J = [(centro, direccion, tamano 0..1)], con flores sueltas alrededor para que el borde no sea una bola."""
    g = R.g
    for c, d, t in J:
        l = mez(chico, grande, t); n = int(round(mez(6, 19, t))); z = np.clip((c[2] + .08) / .14, 0, 1); _bola_flores(R, c, d, n, l * 1.1, l, ra, luz=mez(.78, 1.05, z), abanico=mez(1.1, 1.45, t), rudo=.30); _pimpollos(R, c, 3 + int(3 * t), l * 1.2, .021)
        k = sueltas; e = _un(g.normal(size=(k, 3)) + np.asarray(d) * .5 + (0, 0, .2)); o = np.asarray(c, float) + e * (l * g.uniform(1.0, 1.7, k))[:, None]
        for q in range(k): R.palo([c, o[q]], .0012, .0010, H("6f6a58"))
        _corolas(R, o, _un(e + g.normal(size=(k, 3)) * .5 + (0, 0, .4)), .034, ra * g.uniform(.85, 1.1, k), _blancos(g, k) * mez(.82, 1.05, z))
def d_racimo(L, cel):
    """Maquilishuat, lapacho, cerezo: ramillas grises tapadas de ramilletes de trompetas arrugadas, grandes y chicos, que se encajan unos con otros."""
    R = Ramo(1301, cel, .60); g = R.g; J = []
    for p, d, l, m in (((0, -.004, -.07), (-.66, 1, 0), .46, 4), ((0, -.004, -.07), (.66, 1, 0), .46, 4), ((0, .05, -.04), (-1, .45, 0), .24, 2), ((0, .07, -.04), (1, .42, 0), .24, 2), ((0, -.004, -.02), (-.24, 1, 0), .47, 3), ((0, -.004, 0), (.16, 1, .02), .47, 4)):
        Q, T = _vara(R, p, d, l, "5e564e", .0048, 10)
        for i in range(m): q, v = _sobre(Q, T, np.array([(i + 1) / m * .999])); J.append((q[0] + np.array((g.normal() * .022, g.normal() * .022, .01)), _un(v[0] * .5 + g.normal(size=3) * .35 + (0, .1, .75)), float(np.clip(g.beta(1.1, 1.1) * .8 + (.3 if i == m - 1 else 0), 0, 1))))
    _ramilletes(R, [J[i] for i in g.permutation(len(J))]); R.pega(L, .60, .95, radios=(.004, .012, .03))
def d_racimo2(L, cel):
    """Lo mismo pero ralo: ramita a la vista, ramilletes chicos, pimpollos y flores sueltas."""
    R = Ramo(1302, cel, .62); g = R.g; J = []
    for p, d, l, m in (((0, -.004, -.04), (-.80, 1, 0), .46, 4), ((0, -.004, -.04), (.74, 1, 0), .46, 4), ((0, .10, -.02), (-.40, 1, .1), .40, 3), ((0, .16, -.02), (.55, 1, .1), .33, 3), ((0, -.004, 0), (.06, 1, .02), .53, 5)):
        Q, T = _vara(R, p, d, l, "5e564e", .0042, 10, ruido=.09)
        for i in range(m): q, v = _sobre(Q, T, np.array([(i + .9) / m * .99])); e = _un(v[0] * .5 + g.normal(size=3) * .6 + (0, .1, .5)); J.append((q[0] + e * .02, e, float(g.beta(1.0, 1.8))))
    _ramilletes(R, J, .030, .058, sueltas=4); R.pega(L, .62, .9, radios=(.004, .012, .03))
def d_panicula(L, cel):
    """Jacaranda: panoja piramidal de campanas que se inclinan."""
    R = Ramo(1303, cel, .40); g = R.g
    for x, l, z, w in ((-.075, .44, -.05, .8), (.08, .47, -.03, .85), (0, .57, .03, 1.0)):
        Q, T = _vara(R, (x * .3, -.004, z), (x * 2.2, 1, 0), l, "5b5140", .003, 12, (-x * 3, 0, 0)); n = 15
        for i in range(n):
            f = .16 + .82 * i / (n - 1); q, v = _sobre(Q, T, np.array([f])); la = .085 * w * (1 - f) ** .7 + .012; a = i * 2.39996; e = _un(np.array((math.cos(a), .45, math.sin(a) * .9))); m = 1 + int(la / .018); o = q[0] + e * (np.linspace(.4, 1, m) * la)[:, None]; R.palo([q[0], o[-1]], .0012, .0008, H("6a5f55")); D = _un(e + g.normal(size=(m, 3)) * .45 + (0, -.30, .55)); _corolas(R, o, D, .030 * g.uniform(.8, 1.1, m), .0155 * g.uniform(.85, 1.1, m), _blancos(g, m, "e9e4f2", .07), garg="b9b0c8", gar=.8, abre=.45)
        _pimpollos(R, Q[-1], 6, .03, .014)
    R.pega(L, .62, .9, radios=(.004, .010, .025))
def _naranja(g, m): t = g.random((m, 1)) ** 1.3; return np.concatenate([np.ones((m, 1)), mez(.80, 1.22, t), mez(.80, 1.12, t)], 1)   # despues del tinte rojo: de carmin a naranja
def d_flamboyan(L, cel):
    """Corimbos de flamboyan: petalos en cuchara bien separados, uno blanco rayado, estambres largos y pimpollos al medio; tamanos desparejos."""
    R = Ramo(1304, cel, .66); g = R.g; J = [(-.20, .13, -.07, .8), (.19, .15, -.06, 1.0), (-.225, .36, -.04, 1.0), (.23, .40, -.03, .75), (.07, .56, -.02, .9), (-.10, .53, -.05, .65), (-.03, .29, .05, 1.15), (.10, .33, .0, .7), (-.04, .11, -.02, .6)]
    for x, y, z, e in J: R.palo([(0, -.004, -.05), (x * .5, y * .6, z - .02), (x, y, z - .03)], .005, .003, H("6b6048"))
    for x, y, z, T_ in J:
        n = int(round(9 * T_)); a = np.arange(n) * 2.39996 + g.random() * 6; r = .100 * T_ * np.sqrt((np.arange(n) + .5) / n) * g.uniform(.8, 1.15, n); u = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1); o = np.array((x, y, z)) + u * r[:, None] + np.array((0, 0, 1.)) * (.03 * (1 - (r / (.1 * T_)) ** 2) + g.normal(size=n) * .010)[:, None]; D = _un(u * (r / (.1 * T_) * .9)[:, None] + g.normal(size=(n, 3)) * .32 + (0, .05, 1)); D, U, W = _marcos(D); luz = mez(.80, 1.05, np.clip((z + .07) / .12, 0, 1))
        for i in range(n): R.palo([(x, y, z - .03), o[i]], .0012, .001, H("9a8a6a"))
        k = 5; b = (np.arange(k)[None] + g.random((n, 1))) * 2 * math.pi / k + g.normal(size=(n, k)) * .12; Ra = U[:, None] * np.cos(b)[..., None] + W[:, None] * np.sin(b)[..., None]; s = (g.uniform(.84, 1.1, (n, k)) * .050).ravel(); C = _blancos(g, n * k, "efe6e2", .09) * np.repeat(_naranja(g, n), k, 0) * luz; C[::k] = _blancos(g, n, "fff7d8", .03) * (1, 1.3, 1.3)
        R.hojas((o[:, None] + Ra * .004).reshape(-1, 3), (Ra + D[:, None] * g.uniform(-.05, .55, (n, k))[..., None]).reshape(-1, 3), np.repeat(D, k, 0), s, s * .74, np.clip(C, 0, 1), (.70, 1.7, .42), curva=g.uniform(-.2, 1.0, n * k), pliegue=.14, onda=.12, nervio=-.05, venas=0, relieve=.1, rug=.6, reves=.18, claro=-.04)
        e = 6; ob, Db = np.repeat(o, e, 0), np.repeat(D, e, 0) + g.normal(size=(n * e, 3)) * .32; R.cerdas(ob, Db, .042, .0014, H("c9b0a4"), g.normal(size=n * e) * .2); _pimpollos(R, (x, y, z + .03), 6, .05 * T_, .022, "b5b08c")
    R.pega(L, .56, 1.0, radios=(.004, .012, .03))
def d_buganvilia(L, cel):
    """Buganvilia: ramas arqueadas cubiertas de bracteas de papel de a tres, con la florcita blanca adentro."""
    R = Ramo(1305, cel, .56); g = R.g
    for p, d, l, m in (((0, -.004, -.05), (-.7, 1, 0), .43, 34), ((0, -.004, -.05), (.7, 1, 0), .43, 34), ((0, .05, -.02), (-1, .4, .1), .24, 19), ((0, .05, -.02), (1, .4, .1), .24, 19), ((0, -.004, -.03), (-.33, 1, .05), .46, 34), ((0, -.004, 0), (.12, 1, .05), .48, 40)):
        Q, T = _vara(R, p, d, l, "5a4a36", .0032, 10, (0, -.1, .1)); f = np.linspace(.12, 1, m); q, v = _sobre(Q, T, f); u = _un(g.normal(size=(m, 3)) + (0, .1, .55)); o = q + u * g.uniform(.015, .062, m)[:, None]; D, U, W = _marcos(_un(u + g.normal(size=(m, 3)) * .5 + (0, 0, .5)))
        for i in range(m): R.palo([q[i], o[i]], .0008, .0007, H("7b7a4a"))
        b = (np.arange(3)[None] + g.random((m, 1))) * 2 * math.pi / 3; Ra = U[:, None] * np.cos(b)[..., None] + W[:, None] * np.sin(b)[..., None]; s = np.repeat(g.uniform(.80, 1.12, m), 3) * .040; C = np.repeat(_blancos(g, m, "eee6ea", .09), 3, 0) * g.uniform(.94, 1.05, m * 3)[:, None]; R.hojas((o[:, None] + Ra * .002).reshape(-1, 3), (Ra + D[:, None] * .75).reshape(-1, 3), (D[:, None] - Ra * .5).reshape(-1, 3), s, s * .80, C, (.42, .55, .80), apice=.4, curva=g.uniform(-.1, .7, m * 3), pliegue=.12, onda=.05, nervio=.05, venas=6, relieve=.10, rug=.7, reves=.05)
        w = g.random(m) < .6; _corolas(R, o[w], D[w], .014, .0045, _blancos(g, int(w.sum()), "fffbe8", .02), garg="fff2b0", gar=1.0)
    R.pega(L, .58, 1.0, radios=(.004, .012, .03))
def d_espiga_f(L, cel):
    """Espigas de jardin (salvia, boca de dragon, lavanda): florcitas apretadas alrededor de varas derechas."""
    R = Ramo(1306, cel, .26); g = R.g
    for i, (x, l, z) in enumerate(((-.085, .27, -.03), (.09, .29, -.03), (-.045, .34, 0), (.05, .32, .0), (0, .37, .03))):
        Q, T = _vara(R, (x * .7, -.004, z), (x * .8, 1, 0), l, "64733a", .0018, 10, (0, 0, 0), .03); m = 46; f = np.linspace(.34, 1, m); q, v = _sobre(Q, T, f); a = np.arange(m) * 2.39996; e = np.stack([np.cos(a), np.full(m, .5), np.sin(a)], 1); _corolas(R, q + _un(e) * .003, _un(e + g.normal(size=(m, 3)) * .15), .010 * mez(1.1, .5, f), .0075 * mez(1.1, .5, f), _blancos(g, m, "ece6ee", .08), n=4, garg="b8aab8", gar=.8, abre=.5)
    R.pega(L, .62, .8, radios=(.003, .008, .02))
def _nube_f(R, n, ra, h, z0, z1, luz, rr, crece=(.75, 1.35), tallo=False):
    g = R.g
    for i in range(n):
        f = i / (n - 1); a = i * 2.39996 + .5; r = ra * math.sqrt(1 - f * .97) * g.uniform(.76, 1.08); c = np.array((math.cos(a) * r, h + math.sin(a) * r, mez(z0, z1, f))); e = g.uniform(*crece)
        if tallo: R.palo([c, c * (.5, 1, 1) + (0, -.10, -.03), c * (.2, 1, 1) + (0, -.22, -.05)], .004, .006, H("5e564e"))
        _bola_flores(R, c, (math.cos(a) * .4, math.sin(a) * .4 + .15, 1), int(11 * e), .08 * e, .044 * e, .034, luz=mez(luz, 1.05, f), tubo=False); k = 3; u = _un(g.normal(size=(k, 3)) + (math.cos(a) * .5, math.sin(a) * .5, .3)); _corolas(R, c + u * (.085 * e * g.uniform(.9, 1.4, k))[:, None], u, 0, .032, _blancos(g, k) * mez(luz, 1.05, f), tubo=False)
def d_copa_f(L, cel):
    """Nube de ramilletes con claros: niveles lejanos de los arboles en flor."""
    R = Ramo(1307, cel, .92); _nube_f(R, 30, .385, .46, -.16, .14, .70, 0); R.pega(L, .54, 1.0, radios=(.010, .025, .06))
def d_copa_f2(L, cel):
    """Nube rala con ramillas."""
    R = Ramo(1308, cel, .98); _nube_f(R, 23, .41, .49, -.14, .10, .74, 0, (.6, 1.3), True); R.pega(L, .58, .95, radios=(.010, .025, .06))
def d_margaritas(L, cel):
    """Cabezuelas de margarita, coreopsis y copete a distintas alturas (cara al que mira)."""
    R = Ramo(1309, cel, .34); g = R.g; n = 26; y = np.sort(g.uniform(.09, .30, n))[::-1]; x = g.uniform(-.135, .135, n); z = -y * .5 + .1; D = _un(np.stack([g.normal(size=n) * .35 + x, g.normal(size=n) * .25 + .55, np.ones(n)], 1)); ra = g.uniform(.017, .027, n); o = np.stack([x, y, z], 1)
    for i in range(n): R.palo([(x[i] * .75, -.004, z[i] - .03), (x[i] * .95, y[i] * .6, z[i] - .015), o[i]], .0012, .001, H("5f7a35"))
    for cap, k in ((0, .92), (1, .66)): _corolas(R, o + D * .002 * cap, D, 0, ra * k, _blancos(g, n, "f3eee6", .05), n=13, forma=(.62, .35, .55), abre=.10 + .25 * cap, ancho=.36, gar=.0, tubo=False, onda=.03, curva=(-.1, .5), largo=1.0)
    _discos(R, o + D * .004, D, ra * .30, H("d9a53a")[None] * np.ones((n, 1)), .8); R.pega(L, .62, .8, radios=(.003, .008, .02))
def d_petunias(L, cel):
    """Alfombra de flores anchas (petunia, alegria del hogar, geranio)."""
    R = Ramo(1310, cel, .34); g = R.g; n = 34; o = np.stack([g.uniform(-.13, .13, n), g.uniform(.05, .29, n), np.zeros(n)], 1); o[:, 2] = -o[:, 1] * .3 + g.normal(size=n) * .02 + .05; D = _un(np.stack([g.normal(size=n) * .35 + o[:, 0], g.normal(size=n) * .3 + .35, np.ones(n)], 1)); _corolas(R, o, D, .012, g.uniform(.020, .029, n), _blancos(g, n, "f2ebee", .06), garg="a98f9c", gar=.80, rg=.24, ancho=1.32, forma=(.70, .5, .30), onda=.035, curva=(.0, .5))
    for i in range(n): R.palo([(o[i, 0] * .8, max(-.004, o[i, 1] - .10), o[i, 2] - .05), o[i]], .0012, .001, H("5f7a35"))
    R.pega(L, .60, .9, radios=(.003, .008, .02))
# canal verde lineal medio que tiene que quedar en cada celda (follaje sano: .06 a .13; coniferas y hoja lustrosa, menos): asi todas las celdas de un arbol pegan entre si
VERDE = dict(platano=.108, platano2=.100, copa=.100, peral=.094, tilo=.100, copa_rala=.094, abedul=.125, abeto=.058, abeto2=.052, cipres=.050, mango=.074, mango2=.074, copa_t=.074, pluma=.105, compuesta=.088, eucalipto=.100, coco=.102, real=.092,
    racimo=.31, racimo2=.31, panicula=.31, flamboyan=.27, buganvilia=.30, espiga_f=.31, copa_f=.29, copa_f2=.29, margaritas=.36, petunias=.31)
def _atlas(o, k, sem, hueco=.06, relieve=.9):
    L = Lienzo(sem, 1)
    for c, q in CELDAS[k].items():
        globals()["d_" + c](L, q)
        if c in VERDE: s = (slice(int(round(q[1] * N)), int(round(q[3] * N))), slice(int(round(q[0] * N)), int(round(q[2] * N)))); m = L.a[s] > .5; v = (L.c[s][..., 1][m] / L.a[s][m]) ** 2.2; L.c[s] = (L.c[s] if k == "flores_arbol" else mez(L.c[s].mean(-1, keepdims=True) * np.array((.98, 1.06, .88)), L.c[s], .62 if c in ("abeto", "abeto2", "cipres") else .86)) * (VERDE[c] / v.mean()) ** (1 / 2.2)
    L.guardar(o, k, hueco=hueco, relieve=relieve, var_=.04)
def hojas_ciudad(o): _atlas(o, "hojas_ciudad", 41)
def hojas_tropical(o): _atlas(o, "hojas_tropical", 42)
def flores_arbol(o): _atlas(o, "flores_arbol", 43, .06, .7)

T = dict(hojas_roble=hojas_roble, hojas_pino=hojas_pino, hojas_palma=hojas_palma, pasto_matas=pasto_matas, hojas_arbusto=hojas_arbusto, corteza_palma=corteza_palma, roca_basalto=roca_basalto,
    hojas_ciudad=hojas_ciudad, hojas_tropical=hojas_tropical, flores_arbol=flores_arbol)
if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for k in sys.argv[2:] or T: T[k](sys.argv[1])

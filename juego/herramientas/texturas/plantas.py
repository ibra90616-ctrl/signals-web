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

T = dict(hojas_roble=hojas_roble, hojas_pino=hojas_pino, hojas_palma=hojas_palma, pasto_matas=pasto_matas, hojas_arbusto=hojas_arbusto, corteza_palma=corteza_palma, roca_basalto=roca_basalto)
if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True)
    for k in sys.argv[2:] or T: T[k](sys.argv[1])

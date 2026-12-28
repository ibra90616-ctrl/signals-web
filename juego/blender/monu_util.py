"""Lo comun a los monumentos: luz de reflectores por vertice, hierros, arcos, cornisas, columnas y las partes de las figuras."""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import centro as C
from centro import *
import escultura as E
from escultura import Escultura, elip, capsula, cadena, caja as cajaE, funde, resta, cruza, curva, paso, pliegues, onda, giro, base, largo
F = np.float32

# ================================================================= luz de noche: cada vertice guarda cuanto lo alumbran los reflectores
_obj0 = Masa.objeto
def _objeto(s, nombre):
    o = _obj0(s, nombre); fo = getattr(s, "focos", None)
    if fo:
        me = o.data; n = len(me.vertices); P = np.empty(n * 3, F); me.vertices.foreach_get("co", P); P = P.reshape(-1, 3); N = np.empty(len(me.loops) * 3, F); me.corner_normals.foreach_get("vector", N); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); NN = np.zeros((n, 3), F); NN[vi] = N.reshape(-1, 3)
        a = np.full(n, s.piso_luz, F)
        for p, k, r in fo: d = np.array(p, F) - P; l = np.linalg.norm(d, axis=1); a += k * np.maximum((NN * d).sum(1) / np.maximum(l, 1e-3) * .85 + .15, 0) / (1 + (l / r) ** 2)
        me.attributes.new("emision", "FLOAT", "POINT").data.foreach_set("value", np.clip(a, 0, 1).astype(F))
    return o
Masa.objeto = _objeto
def alumbra(M, focos, piso=.03): M.focos, M.piso_luz = focos, piso

# ================================================================= hierros: muchas barras de una sola vez
def cintas(M, L, m, bd=.15):
    """Barras planas (una cara; el material se ve de los dos lados). L = [(p0, p1, ancho, normal)]."""
    if not L or not M.on: return
    A, B, W, N = (np.array([l[i] for l in L], float) for i in range(4)); d = B - A; ll = np.linalg.norm(d, axis=1); ok = ll > 1e-6; A, B, W, N, d, ll = A[ok], B[ok], W[ok], N[ok], d[ok], ll[ok]; d /= ll[:, None]; s = C._uu(np.cross(N, d)) * W[:, None] / 2; n = C._uu(np.cross(d, s))
    P = np.stack([A + s, A - s, B - s, B + s], 1); U = np.zeros((len(P), 4, 2)); U[:, 1:3, 0] = W[:, None]; U[:, 2:, 1] = ll[:, None]; M._add(P, np.repeat(n[:, None], 4, 1), U, m, bd)
def haces(M, L, m, bd=.15):
    """Vigas cajon sin tapas. L = [(p0, p1, ancho, alto, arriba)]."""
    if not L or not M.on: return
    A, B, W, H, V = (np.array([l[i] for l in L], float) for i in range(5)); d = B - A; ll = np.linalg.norm(d, axis=1); d /= np.maximum(ll, 1e-9)[:, None]; u = C._uu(np.cross(V, d)); v = np.cross(d, u); u, v = u * W[:, None] / 2, v * H[:, None] / 2; e = [(1, -1), (1, 1), (-1, 1), (-1, -1)]
    for k in range(4):
        (a, b), (c, g) = e[k], e[(k + 1) % 4]; q0, q1 = u * a + v * b, u * c + v * g; n = C._uu(q0 + q1); P = np.stack([A + q0, A + q1, B + q1, B + q0], 1); w = np.linalg.norm(q1 - q0, axis=1); U = np.zeros((len(P), 4, 2)); U[:, 1:3, 0] = w[:, None]; U[:, 2:, 1] = ll[:, None]; M._add(P, np.repeat(n[:, None], 4, 1), U, m, bd)
def celo(L, a, b, n, w, r, k, rl):
    """Pieza de celosia plana: dos cordones separados w y k diagonales en zigzag entre medio."""
    a, b, n = (np.asarray(q, float) for q in (a, b, n)); s = C._u(np.cross(n, b - a)) * w / 2; L += [(a + s, b + s, r, n), (a - s, b - s, r, n)]
    for i in range(k): g = 1 if i % 2 else -1; L.append((a + (b - a) * (i / k) + s * g, a + (b - a) * ((i + 1) / k) - s * g, rl, n))
def franja(M, perfil, m, lado=None, paso=None):
    """Perfil [(r, z)] corrido por el cuarto de cuadrado (de la mitad de una cara a la mitad de la otra, con la esquina a inglete)."""
    for (r0, z0), (r1, z1) in zip(perfil[:-1], perfil[1:]):
        k = max(1, int(r1 / paso)) if paso else 1
        for i in range(k): f, g = i / k, (i + 1) / k; M.cuad((r0 * g, r0, z0), (r0 * f, r0, z0), (r1 * f, r1, z1), (r1 * g, r1, z1), m); M.cuad((r0, r0 * f, z0), (r0, r0 * g, z0), (r1, r1 * g, z1), (r1, r1 * f, z1), m)

# ================================================================= figuras: partes comunes
def cabeza(P, c, s, R, barba=True, pelo_largo=True):
    """Cabeza de alto s (menton a coronilla) centrada en c; R: orientacion (columna 1 = hacia donde mira). Devuelve (cara, pelo)."""
    q = ((P - E._v(*c)) @ np.asarray(R, F)) / F(s); ax = np.abs(q[:, 0]); d = elip(q, (0, -.05, .14), (.325, .42, .37)); d = funde(d, elip(q, (0, .07, -.12), (.235, .30, .37)), .12); d = funde(d, elip(q, (0, .245, -.42), (.10, .10, .075)), .10)
    Q = np.stack([ax, q[:, 1], q[:, 2]], 1); d = resta(d, elip(Q, (.135, .465, .055), (.085, .115, .058)), .06); d = funde(d, elip(Q, (.130, .300, .050), (.060, .050, .034)), .02); d = funde(d, capsula(Q, (.055, .345, .118), (.20, .300, .125), .026, .018), .05); d = funde(d, elip(Q, (.165, .215, -.10), (.08, .09, .08)), .12)
    d = funde(d, capsula(q, (0, .335, .10), (0, .435, -.075), .022, .046), .045); d = funde(d, elip(Q, (.042, .375, -.085), (.030, .042, .026)), .03)
    d = funde(d, capsula(q, (-.075, .345, -.205), (.075, .345, -.205), .024), .025); d = funde(d, capsula(q, (-.055, .340, -.250), (.055, .340, -.250), .028), .025)
    an = np.arctan2(q[:, 0], -q[:, 1] + F(.1)); on = pliegues(an * F(5.0) + onda(q[:, 2] * F(3.2), 3) * F(1.3), 11, .8)
    ra = F(.250) - F(.62) * np.maximum(q[:, 2] - F(.16), 0) - F(.06) * np.maximum(-q[:, 2] - F(.15), 0); ca = paso(-.03, .09, q[:, 1]) * paso(.035, -.035, ax - ra) * paso(.52, .44, q[:, 2])   # la cara queda libre, con el pelo partido al medio
    h = elip(q, (0, -.06, .14), (.345, .435, .390)) - (F(.040) + on * F(.045)) * (1 - ca) + F(.075) * ca
    if pelo_largo: h = funde(h, elip(q, (0, -.23, -.40), (.375, .24, .50)) - on * F(.045), .12); h = funde(h, elip(Q, (.315, -.06, -.34), (.105, .19, .44)) - on * F(.045), .10)
    if barba: b = elip(q, (0, .215, -.47), (.165, .150, .20)); b = funde(b, elip(q, (0, .10, -.33), (.245, .20, .19)), .08) - pliegues(q[:, 0] * 12, 4, .8) * F(.022); b = np.maximum(b, -(cajaE(q, (0, .42, -.12), (.115, .16, .135), .06))); bi = funde(capsula(Q, (0, .372, -.165), (.13, .315, -.225), .022, .020), b, .03); h = np.minimum(h, bi)
    return d * F(s * .9), h * F(s * .85)
def mano(P, c, s, R, abierta=.25, pulgar=1):
    """Mano de largo s: R columna 0 = hacia los dedos, columna 2 = dorso, columna 1 = hacia el pulgar (pulgar = -1 lo cambia de lado)."""
    q = ((P - E._v(*c)) @ np.asarray(R, F)) / F(s); q = q * E._v(1, pulgar, 1); d = elip(q, (.22, 0, 0), (.27, .19, .085))
    for i, (y, l) in enumerate(((.145, .47), (.05, .53), (-.05, .50), (-.145, .40))): k = 1 + abierta * (i - 1.5) * -.25; d = funde(d, cadena(q, [(.40, y, 0), (.40 + l * .5, y * (1 + abierta * .5), -.015), (.40 + l, y * (1 + abierta), -.07)], [.062, .055, .042]), .035)
    return funde(d, cadena(q, [(.12, .13, -.02), (.28, .27, -.05), (.45, .33, -.06)], [.075, .062, .05]), .05) * F(s * .9)
def tunica(P, t, s, n, alto_pl, sem=0, fr=None):
    """Cuerpo vestido: t = tabla (z, medio ancho x, medio ancho y, corrimiento y). n: pliegues en la vuelta; alto_pl(z): cuanto salen. Devuelve distancia y angulo."""
    v = curva(P[:, 2], t); x, y = P[:, 0] / v[:, 0], (P[:, 1] - v[:, 2]) / v[:, 1]; r = np.sqrt(x * x + y * y); an = np.arctan2(x, y); m = np.minimum(v[:, 0], v[:, 1]) * (F(.5) + F(.5) * r) if False else np.sqrt((v[:, 0] * np.sin(an)) ** 2 + (v[:, 1] * np.cos(an)) ** 2)
    u = an * F(n / math.tau) + (onda(P[:, 2] * F(1 / s), sem) - F(.5)) * F(.9) + (onda(P[:, 2] * F(.31 / s), sem + 2) - F(.5)) * F(1.2); a = alto_pl(P[:, 2])
    if fr is not None: a = a * fr(an, P[:, 2])
    return ((r - 1) * m - (pliegues(u, sem) - F(.5)) * a) * F(.80), an, (r - 1) * m * F(.80)

# ================================================================= arquitectura
def vano(M, xa, xb, z0, z1, cx, w, zi, m, n=8, y=0.0, prof=0.0, mi=None, d=None, k=1.0, muro=True):
    """Pared en el plano y (mira a +Y), de xa a xb y de z0 a z1, con una abertura de ancho w centrada en cx y arco desde zi (k: alto del arco / medio ancho; 0 = dintel). prof: derrame hacia atras. d: donde empieza el hueco."""
    if not M.on: return
    r = w / 2; n = 1 if k == 0 else max(2, (n, n * 2 // 3, n // 2, 2)[min(M.q, 3)]); d = z0 if d is None else d; A = [(cx - r * math.cos(math.pi * i / n), zi + r * k * math.sin(math.pi * i / n)) for i in range(n + 1)] if k else [(cx - r, zi), (cx + r, zi)]; f = lambda p, y_=y: (p[0], y_, p[1]); Y = (0, 1, 0); mi = mi or m
    if muro:
        if cx - r > xa + 1e-6: M.cuad(f((xa, z0)), f((cx - r, z0)), f((cx - r, z1)), f((xa, z1)), m, n=Y)
        if cx + r < xb - 1e-6: M.cuad(f((cx + r, z0)), f((xb, z0)), f((xb, z1)), f((cx + r, z1)), m, n=Y)
        for a, b in zip(A[:-1], A[1:]):
            if z1 > max(a[1], b[1]) + 1e-6: M.cuad(f(a), f(b), f((b[0], z1)), f((a[0], z1)), m, n=Y)
        if d > z0 + 1e-6: M.cuad(f((cx - r, z0)), f((cx + r, z0)), f((cx + r, d)), f((cx - r, d)), m, n=Y)
    if prof:
        g = lambda p: f(p, y - prof); M.cuad(f((cx - r, d)), f((cx - r, zi)), g((cx - r, zi)), g((cx - r, d)), mi, n=(1, 0, 0)); M.cuad(f((cx + r, d)), f((cx + r, zi)), g((cx + r, zi)), g((cx + r, d)), mi, n=(-1, 0, 0))
        for a, b in zip(A[:-1], A[1:]): M.cuad(f(a), f(b), g(b), g(a), mi, n=(cx - (a[0] + b[0]) / 2, 0, (zi if k else zi - 1) - (a[1] + b[1]) / 2 - 1e-3))
        if d > z0 + 1e-6: M.cuad(f((cx - r, d)), f((cx + r, d)), g((cx + r, d)), g((cx - r, d)), mi, n=(0, 0, 1))
def arco_plano(M, cx, w, z0, zi, m, y=0.0, n=8, k=1.0, nor=(0, 1, 0)):
    """Lo que cierra una abertura: el mismo hueco, lleno (vidrio, sombra, puerta)."""
    r = w / 2; n = max(2, (n, n * 2 // 3, n // 2, 2)[min(M.q, 3)]); A = [(cx - r * math.cos(math.pi * i / n), zi + r * k * math.sin(math.pi * i / n)) for i in range(n + 1)]; M.cuad((cx - r, y, z0), (cx + r, y, z0), (cx + r, y, zi), (cx - r, y, zi), m, n=nor)
    for i in range(1, n): M.tri((A[0][0], y, A[0][1]), (A[i][0], y, A[i][1]), (A[i + 1][0], y, A[i + 1][1]), m, n=nor)
def cornisa(M, hx, hy, perfil, m, c=(0, 0)):
    """Perfil [(salida, z)] corrido alrededor de un rectangulo de medios lados hx, hy, con las esquinas a inglete. Subiendo = mira hacia afuera."""
    if not M.on: return
    for (o0, z0), (o1, z1) in zip(perfil[:-1], perfil[1:]):
        for ux, uy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            h, l = (hx, hy) if ux else (hy, hx); P = [(ux * (h + o) - uy * s * (l + o) + c[0], uy * (h + o) + ux * s * (l + o) + c[1], z) for o, z, s in ((o0, z0, -1), (o0, z0, 1), (o1, z1, 1), (o1, z1, -1))]; M.cuad(*P, m, n=(ux * (z1 - z0), uy * (z1 - z0), o0 - o1))
def techo(M, hx, hy, z, m, c=(0, 0), hueco=None): M._poli([(c[0] - hx, c[1] - hy), (c[0] + hx, c[1] - hy), (c[0] + hx, c[1] + hy), (c[0] - hx, c[1] + hy)], z, 1, m, hueco or ())
def columna(M, x, y, z0, z1, r0, r1, m, n=12, basa=True, capitel=1.25, ancho=None):
    """Columna con basa y capitel; ancho: abaco cuadrado (medio lado)."""
    h = z1 - z0; e = r0; P = [(r0, z0), (r0 * .99, z0 + h * .33), (r1, z1 - e * .9), (r1 * capitel, z1 - e * .35), (r1 * capitel, z1 - (e * .3 if ancho else 0))]
    if basa and M.q == 0: P = [(r0 * 1.32, z0), (r0 * 1.32, z0 + e * .28), (r0 * 1.12, z0 + e * .42)] + [(r0, z0 + e * .6)] + P[1:]
    if M.q > 1: P = [(r0, z0), (r1, z1)]
    M.torno(P, m, n, arista=30, c=(x, y, 0))
    if ancho: M.caja((x - ancho, y - ancho, z1 - e * .3), (x + ancho, y + ancho, z1), m, "Z" if M.q else "Z")
def giros4(M, f, k=4):
    """La misma cara k veces, girando alrededor de Z."""
    for i in range(k):
        with M.en(rz=360 * i / k): f()
def boveda(M, r, zi, x0, x1, m, n=12, k=1.0, casetones=0, hondo=.35):
    """Techo en arco a lo largo de X local (radio r en Y, arranca en zi), visto desde abajo. casetones: cuantos por largo, hundidos."""
    if not M.on: return
    n = max(2, (n, n * 2 // 3, n // 2, 3)[min(M.q, 3)]); q = lambda a, x, e=0.0: (x, (r + e) * math.cos(a), zi + (r + e) * k * math.sin(a)); A = [math.pi * i / n for i in range(n + 1)]; c = casetones if M.q == 0 else 0
    for a, b in zip(A[:-1], A[1:]):
        g = (a + b) / 2; N = (0, -math.cos(g), -math.sin(g))
        if not c: M.cuad(q(a, x0), q(a, x1), q(b, x1), q(b, x0), m, n=N); continue
        for i in range(c):
            u0, u1 = x0 + (x1 - x0) * i / c, x0 + (x1 - x0) * (i + 1) / c; f = .16; ui, uj, ai, aj = u0 + (u1 - u0) * f, u1 - (u1 - u0) * f, a + (b - a) * f, b - (b - a) * f; O = [q(a, u0), q(a, u1), q(b, u1), q(b, u0)]; I = [q(ai, ui), q(ai, uj), q(aj, uj), q(aj, ui)]; H = [q(ai, ui, hondo), q(ai, uj, hondo), q(aj, uj, hondo), q(aj, ui, hondo)]; ce = np.mean(H, 0)
            M.cuad(*H, m, n=N)
            for j in range(4): h = (j + 1) % 4; M.cuad(O[j], O[h], I[h], I[j], m, n=N); M.cuad(I[j], I[h], H[h], H[j], m, n=ce - np.mean([I[j], I[h]], 0))
def archivolta(M, cx, zi, r, ancho, sal, m, y=0.0, n=16, k=1.0, baja=0.0):
    """Moldura que rodea un arco: anillo saliente sobre el plano y (mira a +Y). baja: cuanto sigue recto hacia abajo por los costados."""
    if not M.on: return
    n = max(4, (n, n * 2 // 3, n // 2, 4)[min(M.q, 3)]); q = lambda a, e, d: (cx - (r + e) * math.cos(a), y + d, zi + (r * k + e) * math.sin(a)); A = [math.pi * i / n for i in range(n + 1)]
    for a, b in zip(A[:-1], A[1:]): g = (a + b) / 2; N = np.array((-math.cos(g), 0, math.sin(g))); M.cuad(q(a, 0, sal), q(b, 0, sal), q(b, ancho, sal), q(a, ancho, sal), m, n=(0, 1, 0)); M.cuad(q(a, ancho, 0), q(b, ancho, 0), q(b, ancho, sal), q(a, ancho, sal), m, n=N); M.cuad(q(a, 0, 0), q(b, 0, 0), q(b, 0, sal), q(a, 0, sal), m, n=-N)
    if baja:
        for s in (-1, 1): a, b = sorted((cx + s * r, cx + s * (r + ancho))); M.caja((a, y, zi - baja), (b, y + sal, zi), m, "yZ")
def gente(M, x0, x1, z0, z1, y, m, sal=.3, filas=1, semilla=1, paso=.34):
    """Bajorrelieve con gente: una malla de alturas (figuras con cabeza, hombros y ropa) sobre el plano y."""
    if not M.on: return
    if M.q > 1: M.cuad((x0, y + sal * .5, z0), (x1, y + sal * .5, z0), (x1, y + sal * .5, z1), (x0, y + sal * .5, z1), m, n=(0, 1, 0)); return
    H = z1 - z0; paso = paso * (1 if M.q == 0 else 2); nx, nz = max(4, int((x1 - x0) / paso)), max(4, int(H / paso)); X, Z = np.meshgrid(np.linspace(0, x1 - x0, nx + 1), np.linspace(0, H, nz + 1), indexing="ij"); A = np.zeros_like(X); g = np.random.default_rng(semilla); h = H * .92 / filas * (1 if filas == 1 else 1.25)
    for f in range(filas - 1, -1, -1):
        b = f * (H - h) / max(filas - 1, 1); x = h * .1
        while x < x1 - x0: t = h * (.86 + .14 * g.random()); w = t * .155; al = .62 + .38 * g.random() - .22 * f; v = (Z - b) / t; cu = np.clip(1 - ((X - x) / (w * np.where(v > .8, .62, np.where(v > .55, 1.15, .95)))) ** 2, 0, 1) ** .5 * (v < .84) * (v > -.2); ca = np.clip(1 - ((X - x) / (w * .52)) ** 2 - ((v - .92) / .085) ** 2, 0, 1) ** .5; a = g.random() * 2.4 - 1.2; br = np.clip(1 - np.abs((X - x) * math.cos(a) + (v - .72) * t * math.sin(a)) / (w * .3), 0, 1) * (np.hypot(X - x, (v - .72) * t) < t * .27) * .9; A = np.maximum(A, al * np.maximum(np.maximum(cu * (.8 + .2 * np.cos((X - x) * 22 / h * 3)), ca), br)); x += w * (1.5 + .8 * g.random())
    e = np.minimum(np.minimum(X, x1 - x0 - X), np.minimum(Z, H - Z)); A = A * np.clip(e / (paso * .9), 0, 1); Y = y + A * sal; gx, gz = np.gradient(Y, X[:, 0], Z[0], edge_order=1); N = np.stack([-gx, np.ones_like(Y), -gz], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True); P = np.stack([x0 + X, Y, z0 + Z], -1); U = np.stack([X, Z], -1); q = lambda a: np.stack([a[1:, :-1], a[:-1, :-1], a[:-1, 1:], a[1:, 1:]], 2).reshape(-1, 4, a.shape[-1]); M._add(q(P), q(N), q(U), m, 0)
def figura(P, c, h, rz=0, rx=0, der=(1.7, .9, 5.2), izq=(-1.7, .7, 4.4), sem=0, codo=.35, casco=False):
    """Figura vestida de alto h (ocho cabezas) parada en c. der / izq: a donde llegan las manos, en cabezas."""
    s = h / 8; q = ((P - E._v(*c)) @ np.asarray(giro(rx, 0, rz), F)) / F(s); T = [(-.3, 1.08, .85, 0), (0, 1.05, .82, 0), (2, .86, .70, 0), (4, .80, .60, 0), (4.9, .66, .50, 0), (6.0, .94, .54, 0), (6.45, .86, .46, 0), (6.8, .36, .32, 0), (7.3, .29, .29, 0)]
    d, an, _ = tunica(q, T, 1.5, 13, lambda z: F(.17) * paso(6.0, 4.4, z), sem); d = np.maximum(d, np.maximum(-q[:, 2], q[:, 2] - F(7.1))); d = funde(d, elip(q, (0, .08, 7.45), (.36, .45, .56)), .08)
    if casco: d = funde(d, elip(q, (0, -.05, 7.75), (.42, .56, .42)), .03); d = funde(d, elip(q, (0, -.15, 8.1), (.10, .62, .42)), .04)
    for k, t in ((1, der), (-1, izq)): a = np.array((k * .86, 0, 6.15)); b = np.array(t, float); o = (a + b) / 2 + np.array((k * codo, -.1, -codo)); d = funde(d, cadena(q, [tuple(a), tuple(o), tuple(b)], [.31, .25, .17], .1), .14); d = funde(d, elip(q, tuple(b), (.20, .20, .24)), .05)
    return d * F(s)

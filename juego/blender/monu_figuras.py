"""Monumentos con figuras: Cristo Redentor, Divino Salvador del Mundo, Estatua de la Libertad, Esfinge."""
from monu_util import *

# ================================================================= Cristo Redentor (Rio de Janeiro): 30 m de piedra jabon sobre un pedestal de 8
def _cristo(P):
    z, x, y = P[:, 2], P[:, 0], P[:, 1]; T = [(-1, 3.95, 3.2, 0), (0, 3.85, 3.1, 0), (3, 3.45, 2.75, 0), (9, 3.10, 2.45, 0), (15, 3.0, 2.30, 0), (19, 3.12, 2.25, 0), (22, 3.35, 2.15, -.05), (24, 2.9, 1.85, -.1), (25.4, 1.35, 1.15, -.1), (27, 1.0, 1.0, 0)]
    fr = lambda an, z: F(.35) + F(.65) * paso(19.5, 15.5, z)
    d, an, d0 = tunica(P, T, 5.5, 26, lambda z: F(.36) - F(.10) * paso(6, 18, z), 3, fr); d = np.maximum(d, np.maximum(-z, z - 25.6))
    # manto: cruza del hombro izquierdo a la cadera derecha y envuelve por detras
    lin = z - (F(17.6) + x * F(-1.15)); baj = z + (x + 3) * F(.62) - F(8.6); man = d0 - F(.16) - (pliegues(lin * F(.60) + onda(x * F(.42), 7) * F(1.1), 9, .85) - F(.25)) * F(.36) * paso(0, 2.5, baj); man = np.maximum(np.maximum(man, lin * F(.65)), np.maximum(-baj * F(.8), z - 24.6)); d = funde(d, man, .12)
    # brazos en cruz con las mangas anchas que cuelgan
    ax = np.abs(x); br = capsula(np.stack([ax, y, z], 1), (1.5, -.1, 23.30), (11.7, .05, 23.75), 1.50, .98) - (pliegues(ax * F(.55) + z * F(.35), 21, .9) - F(.4)) * F(.16) * paso(2.5, 4.5, ax); zi = F(17.0) + (ax - 2.6) * F(.52) - F(.18) * np.sin(ax * F(1.3)) ** 2; ti = np.clip((ax - 2.2) / 9.2, 0, 1); al = np.clip((F(23.4) - z) / np.maximum(F(23.4) - zi, .5), 0, 1.2)
    gr = (F(1.12) - F(.62) * al); pl = (pliegues((F(24.6) - z) * F(.33) + (ax - 11) * F(.42), 5) - F(.4)) * F(.55) * al; cu = np.maximum(np.maximum(np.abs(y + .05) - gr - pl, zi - z), np.maximum(ax - (F(11.35) + F(.25) * np.sin(z * 2)), z - 23.6)) * F(.62); m = funde(br, cu, .7); m = np.maximum(m, ax - 11.6); d = funde(d, m, 1.0)
    puno = capsula(np.stack([ax, y, z], 1), (10.8, .05, 23.72), (11.9, .05, 23.78), .66, .60); d = np.minimum(d, puno)
    q = np.stack([ax, y, z], 1); d = np.minimum(d, mano(q, (11.7, .05, 23.80), 2.45, base(x=(1, .05, .03), z=(0, -.15, 1)), .15))
    # cabeza inclinada, cuello y cuello de la tunica
    R = giro(-13, 0, 6); ca, pe = cabeza(P, (-.06, .42, 27.72), 3.75, R); d = funde(d, capsula(P, (0, -.05, 24.6), (0, .15, 26.8), 1.15, .92), .35); d = funde(d, ca, .08); d = funde(d, pe, .10)
    d = funde(d, elip(P, (0, 2.02, 21.6), (.42, .22, .42)), .12); return d
CRISTO = Escultura("cristo", _cristo, (-14.8, -4.4, -.4), (14.8, 4.4, 30.4), .085, (15000, 4600, 1100, 260), "piedra_jabon")
def cristo(M):
    with M.en((0, 0, 8.0)): CRISTO.en(M, .05)
    g = "granito_oscuro"
    with M.gasto(.1):
        M.caja((-4.6, -4.2, -6), (4.6, 4.2, .9), "piedra_clara", ch=.08); M.caja((-4.1, -3.7, .9), (4.1, 3.7, 7.1), g, ch=.06, paso=3); M.caja((-4.5, -4.1, 7.1), (4.5, 4.1, 7.55), g, ch=.08); M.caja((-4.2, -3.8, 7.55), (4.2, 3.8, 8.05), "piedra_clara", ch=.06)
        with M.hasta(1):
            for s in (-1, 1):
                for k in (-1, 0, 1): M.caja((k * 2.5 - .9, s * 3.70, 1.6), (k * 2.5 + .9, s * 3.76, 6.6), "piedra_clara", ch=.03)
                M.caja((s * 4.10, -2.6, 1.6), (s * 4.16, 2.6, 6.6), "piedra_clara", ch=.03)
    # el mirador: la explanada con baranda y la escalinata que baja por el frente
    with M.gasto(.08):
        M.losa([(-9.5, -9), (9.5, -9), (9.5, 15), (5.2, 24), (-5.2, 24), (-9.5, 15)], -17, .02, "piedra_piso", "piedra_clara")
        with M.hasta(2): 
            for a, b in (((-9.5, -9), (-9.5, 15)), ((-9.5, 15), (-5.2, 24)), ((9.5, 15), (9.5, -9)), ((5.2, 24), (9.5, 15)), ((9.5, -9), (-9.5, -9)), ((-5.2, 24), (5.2, 24))): M.viga((*a, .55), (*b, .55), .28, 1.1, "piedra_clara", (0, 0, 1))
    alumbra(M, [((-9, 9, 1), 1.1, 16), ((9, 9, 1), 1.1, 16), ((-10, -7, 1), .8, 14), ((10, -7, 1), .8, 14), ((0, 22, 2), .9, 26)], .05)


# ================================================================= Divino Salvador del Mundo (San Salvador): pedestal de cuatro caras, el globo y Cristo de pie encima
def _salvador(P):   # la figura sola: 4,5 m, los pies en z = 0
    z, x, y = P[:, 2], P[:, 0], P[:, 1]; ax = np.abs(x); T = [(-.2, .64, .56, 0), (0, .63, .55, 0), (.35, .57, .49, 0), (1.1, .50, .43, 0), (1.9, .465, .375, 0), (2.5, .43, .325, 0), (3.0, .465, .315, -.01), (3.35, .50, .29, -.02), (3.55, .40, .25, -.02), (3.72, .20, .17, -.02), (3.95, .145, .145, 0)]
    fr = lambda an, z: F(.30) + F(.70) * paso(2.75, 2.2, z); d, an, d0 = tunica(P, T, .82, 22, lambda z: F(.062) - F(.016) * paso(1, 2.4, z), 4, fr); d = np.maximum(d, np.maximum(-z, z - 3.74))
    # manto terciado: del hombro izquierdo a la cadera derecha, con la punta que cae por delante
    lin = z - (F(2.62) + x * F(-1.05)); baj = z + (x + .45) * F(.55) - F(1.12); man = d0 - F(.026) - (pliegues(lin * F(4.1) + onda(x * F(2.9), 7) * F(1.1), 9, .85) - F(.25)) * F(.055) * paso(0, .36, baj); man = np.maximum(np.maximum(man, lin * F(.68)), np.maximum(-baj * F(.8), z - 3.62)); d = funde(d, man, .018)
    # brazo derecho en alto, bendiciendo; el izquierdo abierto hacia abajo. Mangas anchas que cuelgan
    def manga(a, b, c, r0, r1, cae, sem):
        m = cadena(P, [a, b, c], [r0, (r0 + r1) / 2, r1], .05); q = np.asarray(c, float); e = np.asarray(b, float); t = np.clip(((P - E._v(*e)) @ E._v(*(q - e))) / float((q - e) @ (q - e)), 0, 1); ce = E._v(*e) + t[:, None] * E._v(*(q - e)); dz = ce[:, 2] - z; lat = np.sqrt((P[:, 0] - ce[:, 0]) ** 2 + (P[:, 1] - ce[:, 1]) ** 2); g = np.maximum(np.maximum(lat - (F(.105) - F(.05) * np.clip(dz / cae, 0, 1)) - pliegues(dz * 7 + t * 2.2, sem) * F(.02), -dz), dz - F(cae) * (F(.35) + F(.65) * t)) * F(.7); return funde(m, g, .07) - pliegues(t * 5 + dz * 3, sem + 3) * F(.014)
    d = funde(d, manga((.40, -.02, 3.36), (.83, .16, 3.12), (.98, .36, 3.62), .155, .125, .52, 5), .09); d = funde(d, manga((-.40, -.02, 3.36), (-.80, .10, 2.98), (-1.12, .40, 2.80), .155, .125, .56, 6), .09)
    d = np.minimum(d, capsula(P, (.97, .34, 3.58), (1.00, .40, 3.80), .062, .050)); d = np.minimum(d, mano(P, (1.00, .40, 3.79), .33, base(x=(.02, .12, 1), z=(.1, -1, .12)), .12, -1))
    d = np.minimum(d, capsula(P, (-1.10, .38, 2.81), (-1.23, .50, 2.76), .062, .050)); d = np.minimum(d, mano(P, (-1.22, .49, 2.765), .33, base(x=(-.72, .66, -.18), z=(-.10, -.32, -1)), .18, 1))
    R = giro(-8, 0, 3); ca, pe = cabeza(P, (0, .03, 4.18), .60, R); d = funde(d, capsula(P, (0, -.01, 3.5), (0, .02, 3.95), .17, .135), .06); d = funde(d, ca, .012); d = funde(d, pe, .015)
    for s, q in ((1, .16), (-1, .05)): d = funde(d, elip(P, (s * .16, .50 + q * .3, .06), (.085, .20, .075)), .03)   # los pies
    return d
SALVADOR = Escultura("salvador", _salvador, (-1.75, -.85, -.08), (1.4, .95, 4.72), .0165, (13000, 3800, 900, 220), "marmol_blanco")
_tierra = {}
def _mapa_tierra():
    if not _tierra: import bpy; r = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "mundo", "verdor.png"); im = bpy.data.images.load(os.path.abspath(r)); w, h = im.size; a = np.array(im.pixels[:], np.float32).reshape(h, w, -1)[::-1, :, 0] * 255; im.colorspace_settings.name = "Non-Color"; a = np.array(im.pixels[:], np.float32).reshape(h, w, -1)[::-1, :, 0] * 255; m = (np.abs(a - 156) > 1.5).astype(float); m[int(h * .83):] = 1; _tierra["m"] = m
    return _tierra["m"]
def globo(M, c, R, n, gira=0.0, inclina=0.0):
    """La Tierra: mar abajo y continentes apenas en relieve, con la costa cortada por donde pasa de verdad (no en cuadritos)."""
    n = max(12, (n, int(n * .6), n // 3, n // 5)[min(M.q, 3)]); k = n // 2; m = _mapa_tierra(); h, w = m.shape; b = max(1, w // n // 2); s = np.cumsum(np.cumsum(np.pad(np.concatenate([m[:, -b:], m, m[:, :b]], 1), ((b + 1, b), (1, 0)), mode="edge"), 0), 1)
    def tierra(i, j): y = min(h - 1, int(j / k * h)); x = int((i % n) / n * w) + b; return (s[min(y + 2 * b, s.shape[0] - 1), min(x + b, s.shape[1] - 1)] - s[y, min(x + b, s.shape[1] - 1)] - s[min(y + 2 * b, s.shape[0] - 1), max(x - b, 0)] + s[y, max(x - b, 0)]) / max(1, (min(y + 2 * b, s.shape[0] - 1) - y) * (min(x + b, s.shape[1] - 1) - max(x - b, 0)))
    G = np.array([[tierra(i, j) for i in range(n + 1)] for j in range(k + 1)]) - .5
    with M.en(c, rz=gira, rx=inclina):
        def p(i, j, r): lo, la = TAU * i / n - math.pi, math.pi / 2 - math.pi * j / k; return (r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la))
        for j in range(k):
            for i in range(n):
                E4 = [(i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j)]; v = [G[b_][a_] for a_, b_ in E4]
                for sg, mt, r in ((1, "globo_tierra", R * 1.012), (-1, "globo_mar", R)):
                    L = []
                    for q in range(4):
                        a, z = v[q] * sg, v[(q + 1) % 4] * sg; A, B_ = E4[q], E4[(q + 1) % 4]
                        if a >= 0: L.append(A)
                        if (a >= 0) != (z >= 0): t = a / (a - z); L.append((A[0] + (B_[0] - A[0]) * t, A[1] + (B_[1] - A[1]) * t))
                    if len(L) < 3: continue
                    P = [p(x, y, r) for x, y in L]; N = [C._u(q) for q in P]
                    for q in range(1, len(P) - 1):
                        t = np.array([P[0], P[q], P[q + 1]]); nn = np.array([N[0], N[q], N[q + 1]])
                        if np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) > 1e-9: M._add(t[None], nn[None], np.array([(L[u][0] / n * TAU * R, -L[u][1] / k * math.pi * R) for u in (0, q, q + 1)])[None], mt, 0)
def salvador(M):
    p, b = "piedra_clara", "marmol_blanco"; zg, R = 12.55, 1.40
    with M.en((0, 0, zg + R - .05)): SALVADOR.en(M, .03)
    globo(M, (0, 0, zg), R, 72, gira=90 + 89.2)   # Centroamerica mira al frente
    # gradas y zocalo
    for h, z0, z1 in ((5.6, -2.0, .32), (4.7, .32, .64), (3.8, .64, .96)): M.caja((-h, -h, z0), (h, h, z1), "piedra_piso", "z", ch=0)
    M.caja((-2.75, -2.75, .96), (2.75, 2.75, 1.9), "granito_oscuro", "z"); cornisa(M, 2.75, 2.75, [(0, 1.9), (.12, 1.98), (.12, 2.12), (-.2, 2.2)], p); techo(M, 2.55, 2.55, 2.2, p)
    # fuste: nucleo que se afina, contrafuertes en las esquinas y un panel con la cruz en cada cara
    q = lambda h, z: [(-h, -h, z), (h, -h, z), (h, h, z), (-h, h, z)]; M.loft([q(1.75, 2.2), q(1.08, 10.4)], p, liso=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            e = lambda c, h, z: [(sx * c - h, sy * c - h, z), (sx * c + h, sy * c - h, z), (sx * c + h, sy * c + h, z), (sx * c - h, sy * c + h, z)]; M.loft([e(1.72, .52, 2.2), e(1.62, .50, 3.4), e(1.06, .33, 9.6), e(.98, .20, 10.3)], b, liso=0, tapas=(False, True))
    def cara():
        a = lambda w, y, z: [(-w, y, z), (w, y, z)]; y0, y1 = 1.78, 1.13; f = lambda z: y0 + (y1 - y0) * (z - 2.2) / 7.6
        M.loft([[(-.62, f(2.2) + .16, 2.2), (.62, f(2.2) + .16, 2.2), (.62, f(2.2) - .3, 2.2), (-.62, f(2.2) - .3, 2.2)], [(-.42, f(9.3) + .13, 9.3), (.42, f(9.3) + .13, 9.3), (.42, f(9.3) - .3, 9.3), (-.42, f(9.3) - .3, 9.3)], [(-.36, f(9.9) - .06, 9.9), (.36, f(9.9) - .06, 9.9), (.36, f(9.9) - .3, 9.9), (-.36, f(9.9) - .3, 9.9)]], p, liso=0)
        with M.hasta(2):
            M.viga((0, f(4.0) + .17, 4.0), (0, f(8.7) + .15, 8.7), .20, .16, b, (0, 1, 0)); M.viga((-.92 + .27, f(7.4) + .15, 7.4), (.92 - .27, f(7.4) + .15, 7.4), .20, .16, b, (0, 1, 0))
    giros4(M, cara)
    # capitel escalonado y el aro que sostiene el globo
    cornisa(M, 1.0, 1.0, [(0, 10.2), (.02, 10.4), (.22, 10.5), (.22, 10.72), (.02, 10.8), (.02, 10.92), (-.25, 10.98)], b); techo(M, .76, .76, 10.98, b); M.torno([(.70, 10.95), (.62, 11.1), (.60, 11.24), (.86, 11.36), (.86, 11.46), (.50, 11.52)], b, 24)
    alumbra(M, [((8 * a, 8 * b_, .8), 1.0, 13) for a in (-1, 1) for b_ in (-1, 1)] + [((0, 5.5, 9), .7, 9), ((4.5, 3, 9), .5, 9), ((-4.5, 3, 9), .5, 9), ((0, -5.5, 9), .45, 9)], .05)

# ================================================================= Estatua de la Libertad (Nueva York): 46 m de cobre verde sobre un pedestal de granito
def _libertad(P):   # del talon a la antorcha; los pies en z = 0
    z, x, y = P[:, 2], P[:, 0], P[:, 1]; ax = np.abs(x)
    T = [(-1, 5.0, 4.5, -.2), (0, 4.95, 4.45, -.2), (1.2, 4.75, 4.2, -.2), (6, 4.25, 3.75, -.15), (12, 4.0, 3.5, -.1), (17, 3.85, 3.3, 0), (20.5, 3.65, 3.0, 0), (23.5, 3.75, 2.75, 0), (26, 3.95, 2.45, -.1), (27.3, 3.1, 1.95, -.15), (28.2, 1.7, 1.4, -.1), (29.3, 1.2, 1.2, .05), (31, 1.1, 1.1, .1)]
    fr = lambda an, z: F(.40) + F(.60) * paso(21.5, 18.5, z); d, an, d0 = tunica(P, T, 6.4, 27, lambda z: F(.62) - F(.16) * paso(4, 20, z), 12, fr); d = np.maximum(d, np.maximum(-z, z - 28.0))
    # la palla: cae del hombro izquierdo, cruza el pecho y envuelve la cadera hasta media pierna por la derecha
    lin = z - (F(20.8) + x * F(-1.15)); baj = z - (F(9.4) - x * F(.62) + F(1.1) * onda(an * F(1.9), 5)); man = d0 - F(.26) - (pliegues(lin * F(.50) + onda(x * F(.36), 17) * F(1.3) + y * F(.12), 19, .85) - F(.25)) * F(.66) * paso(0, 3.2, baj); man = np.maximum(np.maximum(man, lin * F(.65)), np.maximum(-baj * F(.72), z - 27.4)); d = funde(d, man, .16)
    # el pano que cuelga del brazo izquierdo
    cu = elip(P, (-3.95, .75, 18.6), (1.15, 1.75, 5.6)) - (pliegues(y * F(.95) + z * F(.06), 23) - F(.4)) * F(.5); d = funde(d, cu * F(.8), .5)
    # brazo derecho en alto, con la manga recogida en el hombro
    hB, cB, mB = (3.05, -.15, 26.2), (4.75, .15, 32.4), (4.30, .95, 38.4); br = funde(capsula(P, hB, cB, 1.62, 1.22), capsula(P, cB, mB, 1.20, .72), .5); d = funde(d, br, .9)
    t = np.clip(((P - E._v(*hB)) @ E._v(*(np.subtract(cB, hB)))) / float(np.dot(np.subtract(cB, hB), np.subtract(cB, hB))), 0, 1); ma = capsula(P, hB, tuple(np.add(hB, np.multiply(np.subtract(cB, hB), .62))), 1.95, 1.75) - (pliegues(t * F(5.5) + an * F(.7), 25) - F(.3)) * F(.32); d = funde(d, ma, .4)
    d = np.minimum(d, funde(capsula(P, (4.31, .93, 38.2), (4.26, 1.02, 39.0), .70, .62), elip(P, (4.24, 1.10, 39.9), (.86, .92, 1.05)), .3))   # el puno, con cuatro dedos que abrazan la antorcha
    for i in range(4): d = funde(d, cadena(P, [(4.24 + .72, .55 - .02 * i, 39.35 + .42 * i), (4.24 + .62, 1.70, 39.42 + .42 * i), (4.24 - .30, 1.95, 39.45 + .42 * i)], [.23, .22, .20], .1), .06)
    # brazo izquierdo doblado contra el cuerpo, con la mano por debajo de la tabla
    d = funde(d, funde(capsula(P, (-3.15, -.2, 26.0), (-4.75, .1, 20.9), 1.62, 1.30), capsula(P, (-4.75, .1, 20.9), (-3.70, 3.3, 20.6), 1.22, .78), .6), .8); d = np.minimum(d, mano(P, (-3.75, 3.1, 20.6), 3.0, base(x=(.34, .92, .20), z=(-.90, .30, .30)), .10, 1))
    # cabeza: pelo recogido en ondas y rodete, sin barba
    R = giro(-3, 0, 0); c = (0, .30, 31.25); ca, _ = cabeza(P, c, 5.15, R, False, False); q = ((P - E._v(*c)) @ np.asarray(R, F)) / F(5.15); aq = np.abs(q[:, 0]); d = funde(d, capsula(P, (0, -.1, 27.2), (0, .1, 29.6), 1.42, 1.18), .5); d = funde(d, ca, .1)
    lib = paso(-.04, .10, q[:, 1]) * paso(.03, -.03, aq - F(.255) + F(.50) * np.maximum(q[:, 2] - F(.12), 0)) * paso(.47, .40, q[:, 2]); pe = elip(q, (0, -.05, .13), (.355, .445, .395)) - (F(.030) + pliegues(q[:, 1] * F(6) + q[:, 2] * F(4) * np.sign(q[:, 1] + F(.1)), 31, .8) * F(.05)) * (1 - lib) + F(.085) * lib; pe = funde(pe, elip(q, (0, -.47, -.05), (.17, .17, .21)) - pliegues(np.arctan2(q[:, 0], q[:, 2]) * F(2.2), 33) * F(.03), .06)
    return funde(d, np.maximum(pe, q[:, 2] - F(.40)) * F(4.4), .1)
LIBERTAD = Escultura("libertad", _libertad, (-7.2, -5.4, -.3), (7.2, 5.6, 42.4), .145, (17000, 5000, 1200, 300), "cobre_verde")
def libertad(M):
    c, g, p, o = "cobre_verde", "granito_claro", "piedra_clara", "pan_de_oro"; Z = 46.9
    with M.en((0, 0, Z)):
        LIBERTAD.en(M, .04)
        # corona con sus ventanas y los siete rayos
        with M.en((0, .33, 33.05), rx=-9):
            M.torno([(1.62, -.62), (1.95, -.42), (2.05, .40), (2.16, .62), (2.02, .78), (1.5, .80)], c, 28, c=(0, -.18, 0))
            for i in range(7):
                a = (i - 3) * 27.5 * RAD; d = np.array((math.sin(a), 0, math.cos(a))); b = np.array((0, .12, -.55)) + d * 2.0; s = np.array((d[2], 0, -d[0])); y = np.array((0, 1., 0)); w, e, l = .30, .16, 3.15; B = [b + s * w, b + y * e, b - s * w, b - y * e]; t = b + d * l
                for j in range(4): M.tri(B[j], B[(j + 1) % 4], t, c, n=B[j] + B[(j + 1) % 4] - 2 * b)
            with M.hasta(0):
                for i in range(25): a = (i - 12) * 5.6 * RAD; M.caja((math.sin(a) * 2.04 - .11, math.cos(a) * 2.04 - .30, -.22), (math.sin(a) * 2.04 + .11, math.cos(a) * 2.04 - .10, .26), "hierro_negro", "zZ")
        # antorcha: mango, balcon y llama dorada
        with M.en((4.22, 1.12, 38.2), rx=-3):
            M.torno([(.05, -1.5), (.30, -1.2), (.34, .3), (.42, 1.6), (.62, 2.9), (.95, 3.45), (1.62, 3.85), (1.78, 3.95), (1.78, 4.12), (1.35, 4.14)], c, 20); M.torno([(1.0, 4.1), (1.05, 4.6), (1.25, 4.75), (1.1, 4.9), (.2, 4.95)], c, 16)
            with M.hasta(1):
                M.toro((0, 0, 4.95), 1.70, .055, c, 20, 5)
                for i in range(12): a = TAU * i / 12; M.barra((1.70 * math.cos(a), 1.70 * math.sin(a), 4.1), (1.70 * math.cos(a), 1.70 * math.sin(a), 4.95), .04, c, 4)
            n = (14, 10, 7, 5)[M.q]; S = []
            for j, (h, r) in enumerate(((4.85, .72), (5.3, 1.12), (5.9, 1.10), (6.5, .80), (7.1, .46), (7.6, .20), (7.95, .02))): S.append([(r * (1 + .16 * math.sin(3 * a + j * .9)) * math.cos(a) + .10 * math.sin(j), r * (1 + .16 * math.sin(3 * a + j * .9)) * math.sin(a), h) for a in (TAU * i / n for i in range(n))])
            M.loft(S, o, liso=60)
        # la tabla de la ley, apoyada en el antebrazo izquierdo
        with M.en((-4.55, 2.55, 23.6), M=C._T((-4.55, 2.55, 23.6), 38, 0, 0) @ C._T((0, 0, 0), 0, -9, -11)):
            M.caja((-2.07, -.30, -3.6), (2.07, .30, 3.6), c, ch=.10); M.caja((-1.78, .30, -3.3), (1.78, .36, 3.3), c, "y", ch=0)
        M.caja((-5.9, -5.5, -.9), (5.9, 5.5, .05), c, "z")
    # pedestal: basamento escalonado, fuste con la galeria de columnas y el balcon de arriba
    for h, z0, z1 in ((20.0, 2, 14.0), (16.4, 14.0, 15.4), (12.8, 15.4, 18.0)): M.caja((-h, -h, z0), (h, h, z1), p, "z", 8)
    h = lambda z: 9.35 + (7.75 - 9.35) * (z - 18) / 24; q4 = lambda r, z: [(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)]; M.loft([q4(9.9, 18.0), q4(9.9, 19.4), q4(9.45, 19.6), q4(h(24.6), 24.6)], g, liso=0); cornisa(M, h(24.6), h(24.6), [(0, 24.6), (.45, 24.9), (.45, 27.1), (.1, 27.3)], p); M.loft([q4(h(27.3) + .1, 27.3), q4(h(30.6), 30.6)], g, liso=0)
    def cara():
        with M.hasta(1):
            for i in range(10): x = (i - 4.5) * 1.72; M.cil((x, h(24.6) + .44, 26.0), (x, h(24.6) + .62, 26.0), .62, p, 12, tapas="1")   # los escudos de los estados
        y = h(34); a = 4.6; M.cuad((-h(30.6), h(30.6), 30.6), (-a, h(30.6), 30.6), (-a, h(39.6), 39.6), (-h(39.6), h(39.6), 39.6), g, n=(0, 1, 0)); M.cuad((a, h(30.6), 30.6), (h(30.6), h(30.6), 30.6), (h(39.6), h(39.6), 39.6), (a, h(39.6), 39.6), g, n=(0, 1, 0))
        M.cuad((-a, y - 2.6, 30.6), (a, y - 2.6, 30.6), (a, y - 2.6, 39.6), (-a, y - 2.6, 39.6), g, n=(0, 1, 0)); M.cuad((-a, y - 2.6, 30.6), (a, y - 2.6, 30.6), (a, h(30.6), 30.6), (-a, h(30.6), 30.6), p, n=(0, 0, 1)); M.cuad((-a, y - 2.6, 39.6), (a, y - 2.6, 39.6), (a, h(39.6), 39.6), (-a, h(39.6), 39.6), p, n=(0, 0, -1))
        for s in (-1, 1): M.cuad((s * a, y - 2.6, 30.6), (s * a, h(30.6), 30.6), (s * a, h(39.6), 39.6), (s * a, y - 2.6, 39.6), p, n=(-s, 0, 0))
        for i in range(4): x = (i - 1.5) * 2.35 if i in (1, 2) else (i - 1.5) * 2.62; columna(M, x, y - .75, 30.6, 39.6, .58, .50, p, 10, ancho=.72)
        with M.hasta(1): M.caja((-1.0, y - 2.62, 30.6), (1.0, y - 2.5, 35.2), "hierro_negro", "zy"); M.caja((-a, y - .5, 30.6), (a, y - .25, 31.7), p, "z")
    giros4(M, cara)
    M.loft([q4(h(39.6), 39.6), q4(h(42.6), 42.6)], g, liso=0); cornisa(M, h(42.6), h(42.6), [(0, 42.6), (.25, 42.9), (.95, 43.5), (.95, 44.4), (.80, 44.4), (.80, 45.5), (.45, 45.5), (.45, 44.5)], p); techo(M, h(42.6) + .45, h(42.6) + .45, 44.5, "piedra_piso"); M.loft([q4(6.6, 44.5), q4(6.4, 46.0)], g, liso=0, tapas=(False, True))
    alumbra(M, [((22 * a, 22 * b, 16), 1.0, 46) for a in (-1, 1) for b in (-1, 1)] + [((0, 14, 45), .75, 30), ((13, 6, 45), .6, 30), ((-13, 6, 45), .6, 30), ((0, -13, 45), .45, 30)], .05)

"""Monumentos que son edificios y torres."""
from monu_util import *

# ================================================================= Torre Eiffel: un cuarto (el motor lo repite girado 4 veces)
def _ew(z): return 62.45 - (62.45 - 33.0) * z / 57.6 if z < 57.6 else 33.0 - (33.0 - 18.9) * (z - 57.6) / 58.1 if z < 115.7 else 5.0 + 13.9 * math.exp(-(z - 115.7) / 60)
def _ei(z): return 37.05 - (37.05 - 17.0) * z / 57.6 if z < 57.6 else 17.0 - (17.0 - 7.9) * (z - 57.6) / 58.1 if z < 115.7 else 7.9 * max(0.0, 1 - (z - 115.7) / 71)
def eiffel(M):
    q = M.q; h, f = "hierro_pardo", "hierro_fino"; X, Y, Z = np.eye(3); R4 = lambda z: [np.array(p + (z,)) for p in ((_ew(z), _ew(z)), (_ew(z), _ei(z)), (_ei(z), _ei(z)), (_ei(z), _ew(z)))]
    A = [3.6, 15.5, 27.5, 38.5, 48.5, 57.0]; B_ = [57.6, 69.0, 80.0, 90.5, 100.0, 108.5, 115.2]; nC = (10, 10, 5, 3)[q]; nD = (17, 17, 8, 5)[q]; C1 = [115.7 + 71 * (1 - (1 - i / nC) ** 1.12) for i in range(nC + 1)]; C2 = [186.7 + 84.3 * (1 - (1 - i / nD) ** 1.18) for i in range(nD + 1)]
    if q > 1: A, B_ = A[::2] + [57.0] if q == 2 else [3.6, 27.5, 57.0], [57.6, 80.0, 100.0, 115.2] if q == 2 else [57.6, 86, 115.2]
    # cordones: cuatro por pata; arriba de la union quedan las esquinas
    H = []
    for T, e in ((A, 1.15), (B_, 1.0), (C1, .78)):
        for a, b in zip(T[:-1], T[1:]):
            for i, (p, r) in enumerate(zip(R4(a), R4(b))): k = e * (1 if i == 0 else .9) * (1.25 if q > 1 else 1); H.append((p, r, k, k, Y if i % 2 else X))
    for a, b in zip(C2[:-1], C2[1:]): k = .68 * (1.3 if q > 1 else 1); H.append((R4(a)[0], R4(b)[0], k, k, X)); 
    haces(M, H, h)
    # las caras de cada pata: cruces de celosia y travesanos
    L = []
    def cruz(a0, a1, b0, b1, n, w, tr=True):
        if q == 0: lar = np.linalg.norm(b1 - a0); k = max(4, int(lar / (w * 1.25))); celo(L, a0, b1, n, w, w * .24, k, w * .16); celo(L, b0, a1, n, w, w * .24, k, w * .16); tr and celo(L, a1, b1, n, w * .8, w * .22, max(3, int(np.linalg.norm(b1 - a1) / w)), w * .15)
        else: g = w * (.52, .62, .8)[q - 1]; L.extend([(a0, b1, g, n), (b0, a1, g, n)] + ([(a1, b1, g, n)] if tr else []))
    for T, w in ((A, 1.95), (B_, 1.65), (C1, 1.05)):
        for a, b in zip(T[:-1], T[1:]):
            P, Q = R4(a), R4(b)
            for i, j, n in ((1, 0, X), (0, 3, Y), (3, 2, -X), (2, 1, -Y)):
                if T is C1 and (i, j) in ((3, 2), (2, 1)) and (q > 0 or b > 175): continue
                nn = C._u(np.cross(P[j] - P[i], Q[i] - P[i])); nn = nn if nn @ n > 0 else -nn; cruz(P[i], Q[i], P[j], Q[j], nn, w)
    for z in C1[1:-1]:   # tirantes entre patas arriba del segundo piso
        w, i = _ew(z), _ei(z); L += [((0, w, z), (i, w, z), .45, Y), ((w, 0, z), (w, i, z), .45, X)]
    for a, b in zip(C2[:-1], C2[1:]):   # arriba de la union: una sola cruz por cara (aca va media)
        w0, w1 = _ew(a), _ew(b); m = (a + b) / 2; wm = (w0 + w1) / 2; g = .85 if q == 0 else .50
        for S in (lambda x, y, z: np.array((x, y, z)), lambda x, y, z: np.array((y, x, z))):
            n = S(0, 1, .06)
            if q == 0: celo(L, S(w0, w0, a), S(0, wm, m), n, g, .19, 5, .12); celo(L, S(0, wm, m), S(w1, w1, b), n, g, .19, 5, .12); celo(L, S(0, w1, b), S(w1, w1, b), n, .62, .17, 5, .11); L.append((S(0, w0, a), S(0, w1, b), .22, n))
            else: L += [(S(w0, w0, a), S(0, wm, m), g, n), (S(0, wm, m), S(w1, w1, b), g, n), (S(0, w1, b), S(w1, w1, b), g, n)]
    # el arco decorativo y la malla que lo cuelga del primer piso
    ca = lambda r, t: (r * math.cos(t * RAD), 2.0 + r * math.sin(t * RAD)); n = (26, 14, 8, 6)[q]; t0 = 38.0; T = [t0 + (90 - t0) * i / n for i in range(n + 1)]; r0, r1 = 37.2, 40.4
    for S, no in ((lambda x, z, d=0: np.array((x, _ew(z) - .3 - d, z)), Y), (lambda x, z, d=0: np.array((_ew(z) - .3 - d, x, z)), X)):
        nf = C._u(no + np.array((0, 0, .5)))
        for a, b in zip(T[:-1], T[1:]):
            for r, g in ((r0, .9), (r1, .7)):
                p, u = S(*ca(r, a)), S(*ca(r, b)); ra = C._u(np.cross(u - p, nf)); L.append((p, u, g if q < 2 else 1.4, nf if q > 1 else nf)); q < 2 and L.append((p - no * .5, u - no * .5, 1.5, ra))
            if q < 2: L += [(S(*ca(r0, a)), S(*ca(r1, b)), .30 if q == 0 else .5, nf), (S(*ca(r1, a)), S(*ca(r0, b)), .30 if q == 0 else .5, nf), (S(*ca(r0, b)), S(*ca(r1, b)), .22, nf)]
        if q < 3:
            k = (16, 9, 5)[q]
            for i in range(k):   # colgantes
                x = 28.0 * (i + .5) / k; zt = 50.0; zb = 2 + math.sqrt(max(r1 * r1 - x * x, 0))
                if zb < zt - .6 and x < _ei(zb) + .5: L.append((S(x, zb), S(x, zt), (.26, .4, .7)[q], nf))
            for z in ((44.0, 47.0, 50.0) if q < 2 else (50.0,)): xa = math.sqrt(max(r1 * r1 - (z - 2) ** 2, 0)) if z - 2 < r1 else 0; L.append((S(xa, z), S(max(_ei(z), xa), z), (.35, .5, .9)[q], nf))
        # la viga grande que une las patas debajo del primer piso
        k = (6, 4, 2, 1)[q]; za, zb = 50.2, 56.2
        for i in range(k): a, b = 17.5 * i / k, 17.5 * (i + 1) / k; L += [(S(a, za), S(b, zb), .5, nf), (S(a, zb), S(b, za), .5, nf)]; q < 2 and L.append((S(b, za), S(b, zb), .4, nf))
        L += [(S(0, za), S(18.4, za), .8, nf), (S(0, zb), S(17.6, zb), .8, nf)]
        za, zb = 109.0, 113.6; L += [(S(0, za), S(8.6, za), .6, nf), (S(0, zb), S(8.2, zb), .6, nf)]
        for i in range(3 if q < 2 else 1): k = 3 if q < 2 else 1; a, b = 8.4 * i / k, 8.4 * (i + 1) / k; L += [(S(a, za), S(b, zb), .4, nf), (S(a, zb), S(b, za), .4, nf)]
    # barandas
    def baranda_(R, z, al=1.25, pa=1.9):
        for S, no in ((lambda x, y, z: np.array((x, y, z)), Y), (lambda x, y, z: np.array((y, x, z)), X)):
            L.append((S(0, R, z + al), S(R, R, z + al), .16, no)); q == 0 and L.append((S(0, R, z + al * .5), S(R, R, z + al * .5), .07, no))
            if q == 0:
                for i in range(int(R / pa) + 1): L.append((S(R - i * pa, R, z), S(R - i * pa, R, z + al), .09, no))
    # primer piso
    pl = lambda r, a: [(a, 0), (r, 0), (r, r), (0, r), (0, a), (a, a)]; pi = "hierro_negro"
    M._poli(pl(35.35, 13.0), 57.75, 1, pi); M._poli(pl(35.0, 13.0), 56.9, -1, h); franja(M, [(33.35, 52.4), (33.55, 53.6), (34.1, 54.6), (35.35, 55.4), (35.35, 57.75)], h); franja(M, [(35.5, 55.7), (35.5, 57.3)], h)
    with M.hasta(1):
        for i in range(12): x = 35.35 * (i + .5) / 12; M.caja((x - .16, 33.6, 53.0), (x + .16, 35.5, 55.6), h, "z"); M.caja((33.6, x - .16, 53.0), (35.5, x + .16, 55.6), h, "z")
    for a, b in ((13.0, 0), (0, 13.0)): pass
    M.cuad((13.0, 0, 56.9), (13.0, 13.0, 56.9), (13.0, 13.0, 57.75), (13.0, 0, 57.75), h, n=(-1, 0, 0)); M.cuad((0, 13.0, 56.9), (13.0, 13.0, 56.9), (13.0, 13.0, 57.75), (0, 13.0, 57.75), h, n=(0, -1, 0))
    if q < 3: baranda_(35.3, 57.75, 1.4); 
    # pabellones de vidrio del primer piso (medio de cada lado)
    v = "vidrio_bronce"
    for S in (lambda x, y, z: (x, y, z), lambda x, y, z: (y, x, z)):
        n = lambda a, b: S(a, b, 0); M.cuad(S(0, 31.6, 57.8), S(14.5, 31.6, 57.8), S(13.2, 29.4, 63.0), S(0, 29.4, 63.0), v, n=n(0, 1)); M.cuad(S(14.5, 31.6, 57.8), S(14.5, 20.5, 57.8), S(13.2, 20.5, 63.0), S(13.2, 29.4, 63.0), v, n=n(1, 0)); M.cuad(S(0, 20.5, 57.8), S(14.5, 20.5, 57.8), S(13.2, 20.5, 63.0), S(0, 20.5, 63.0), v, n=n(0, -1)); M.cuad(S(0, 29.8, 63.0), S(13.6, 29.8, 63.0), S(13.6, 20.2, 63.0), S(0, 20.2, 63.0), pi, n=(0, 0, 1))
        with M.hasta(0):
            for i in range(7): x = 14.5 * i / 6.5; M.viga(S(min(x, 14.5), 31.65, 57.8), S(min(x, 14.5) * .91, 29.45, 63.0), .14, .14, h, S(0, 1, 0), False)
            M.viga(S(0, 30.5, 60.4), S(13.9, 30.5, 60.4), .12, .12, h, (0, 0, 1), False)
    # segundo piso
    M._poli(pl(20.5, 3.5), 116.1, 1, pi); M._poli(pl(20.3, 3.5), 115.2, -1, h); franja(M, [(19.05, 112.2), (19.2, 113.2), (20.5, 114.3), (20.5, 116.1)], h)
    with M.hasta(0):
        for i in range(8): x = 20.5 * (i + .5) / 8; M.caja((x - .12, 19.2, 112.7), (x + .12, 20.6, 114.5), h, "z"); M.caja((19.2, x - .12, 112.7), (20.6, x + .12, 114.5), h, "z")
    if q < 3: baranda_(20.45, 116.1); baranda_(16.9, 120.9)
    franja(M, [(15.2, 116.1), (15.2, 120.0)], v); franja(M, [(17.0, 120.0), (17.0, 120.9)], h); M._poli(pl(17.0, 3.5), 120.9, 1, pi); M._poli(pl(17.0, 15.1), 120.0, -1, h)
    # caja del ascensor hasta arriba
    with M.hasta(2): haces(M, [((1.5, 1.5, 116), (1.5, 1.5, 274), .28 if q == 0 else .5, .28 if q == 0 else .5, X)], h); L += [((1.5, 1.5, z), (0, 1.5, z), .2, Y) for z in np.arange(120, 274, 7.7 if q == 0 else 15.4)] + [((1.5, 1.5, z), (1.5, 0, z), .2, X) for z in np.arange(120, 274, 7.7 if q == 0 else 15.4)]
    # tercer piso, cupula y antena
    franja(M, [(_ew(268), 268.0), (6.4, 271.2), (9.3, 274.8), (9.3, 276.4)], h); franja(M, [(9.0, 276.4), (9.0, 277.3)], h); franja(M, [(9.0, 277.3), (9.0, 279.3)], v); franja(M, [(9.0, 279.3), (9.5, 279.5), (9.5, 280.0)], h); M._poli([(0, 0), (9.5, 0), (9.5, 9.5), (0, 9.5)], 280.0, 1, pi)
    if q == 0: baranda_(9.35, 280.0, 2.6, 1.0)
    franja(M, [(5.2, 280.0), (5.2, 284.4), (5.6, 284.6), (5.6, 285.2)], h); M._poli([(0, 0), (5.6, 0), (5.6, 5.6), (0, 5.6)], 285.2, 1, pi); D_ = []
    k = (7, 5, 3, 2)[q]; arc = [(4.9 * math.cos(i / k * 78 * RAD), 285.0 + 9.5 * math.sin(i / k * 78 * RAD)) for i in range(k + 1)]
    for (a, za), (b, zb) in zip(arc[:-1], arc[1:]): D_.append(((a, a, za), (b, b, zb), .5, .5, X))
    haces(M, D_, h); M.torno([(2.3, 285.2), (2.3, 291.5), (2.7, 291.8), (2.7, 292.4), (2.0, 294.6), (1.2, 296.3)], h, 16, ang=(0, 90)); M.torno([(1.25, 296.3), (1.25, 306.0), (.85, 306.4), (.85, 318.0), (.35, 318.5), (.30, 330.0), (0, 330.2)], "pintura_gris", 12, ang=(0, 90))
    with M.hasta(1):
        for z in (298.0, 301.2, 304.4, 309.0, 312.2, 315.4): M.caja((1.4 if z < 306 else 1.0, -.0, z), (2.0 if z < 306 else 1.5, .8, z + 2.6), "pintura_blanca", "y")
    cintas(M, L, f)
    # basamentos de piedra: uno por cordon, sobre un zocalo
    p = "piedra_clara"
    for i, c in enumerate(R4(0)):
        x, y = c[0], c[1]; a, b = R4(5.0)[i][:2]; s0, s1 = 4.3, 2.7; sq = lambda cx, cy, r, z: [(cx - r, cy - r, z), (cx + r, cy - r, z), (cx + r, cy + r, z), (cx - r, cy + r, z)]; M.loft([sq(x, y, s0 + .6, -4), sq(x, y, s0 + .6, 1.2), sq(x, y, s0, 1.2), sq(a, b, s1, 4.6)], p, liso=0, tapas=(False, True))
    w, i = _ew(0), _ei(0); M.caja((i - 1.5, i - 1.5, -4), (w + 1.5, w + 1.5, .9), p, "z", 6)
    alumbra(M, [((52, 52, 1), .9, 60), ((40, 62, 1), .5, 50), ((62, 40, 1), .5, 50), ((24, 24, 58), .8, 55), ((13, 13, 116), .9, 60), ((0, 30, 58), .5, 40), ((30, 0, 58), .5, 40), ((9, 9, 186), .6, 60)], .10)


# ================================================================= Arco de Triunfo (Paris): 44,8 x 22,2 x 49,5 m
def _grupo(P):   # los altorrelieves de los pilares: gente en marcha y un genio alado encima (11,6 m)
    d = figura(P, (-1.75, .35, 0), 5.9, 18, 0, (1.2, 1.3, 5.6), (-1.6, .9, 6.9), 1, casco=True); d = np.minimum(d, figura(P, (.05, .75, 0), 6.4, -6, 3, (1.9, 1.2, 6.6), (-1.3, 1.1, 4.6), 2, casco=True)); d = np.minimum(d, figura(P, (1.85, .30, 0), 5.8, -22, 0, (1.7, .8, 7.4), (-1.1, 1.2, 4.8), 3)); d = np.minimum(d, figura(P, (-2.75, .1, 0), 4.6, 30, 6, (1.2, 1.4, 4.4), (-1.2, .9, 3.6), 4)); d = np.minimum(d, figura(P, (2.85, .1, 0), 4.7, -30, 6, (1.2, 1.2, 4.0), (-1.2, 1.3, 4.6), 5))
    d = np.minimum(d, figura(P, (-.95, -.35, 1.9), 6.0, 8, 0, (1.6, .8, 7.8), (-1.6, .5, 5.2), 6)); d = np.minimum(d, figura(P, (1.05, -.35, 1.8), 6.0, -8, 0, (1.5, .7, 5.4), (-1.4, .6, 7.2), 7))
    g = figura(P, (.35, .55, 5.4), 5.4, -10, 16, (2.7, 1.3, 7.9), (-2.4, .9, 5.7), 8); ax = np.abs(P[:, 0] - F(.2)); Q = np.stack([ax, P[:, 1], P[:, 2]], 1)
    ala = elip(Q, (1.75, -.10, 9.35), (.80, .20, 1.70), giro(0, 62, 0)); g = funde(g, ala - (pliegues((Q[:, 0] * F(.47) - (P[:, 2] - F(9)) * F(.88)) * F(3.4), 7) - F(.4)) * F(.10), .18); g = funde(g, elip(Q, (2.35, -.12, 8.75), (.42, .16, 1.15), giro(0, 20, 0)), .25)
    d = np.minimum(d, g); return funde(d, cajaE(P, (0, -1.0, 4.6), (3.3, .5, 4.6), .3), .25)
GRUPO = Escultura("grupo", _grupo, (-3.9, -1.6, -.15), (3.9, 2.4, 12.3), .062, (4200, 1300, 320, 80), "piedra_clara")
def arco(M):
    p = "piedra_clara"; X, Y, r, zi, w, zl = 22.41, 11.10, 7.31, 21.88, 4.22, 14.46; cp, hp = (14.86, 7.66), (7.55, 3.44)
    for sx in (-1, 1):
        for sy in (-1, 1): c = (sx * cp[0], sy * cp[1]); cornisa(M, *hp, [(.55, -3), (.55, 1.5), (.30, 1.8), (.30, 2.2), (0, 2.5)], p, c); cornisa(M, *hp, [(0, 20.3), (.18, 20.5), (.18, 21.0), (.62, 21.3), (.62, 21.7), (0, 21.95)], p, c)
    for g in (0, 180):
        with M.en(rz=g):
            vano(M, -X, X, 2.5, 38, 0, 2 * r, zi, p, 24, y=Y); archivolta(M, 0, zi, r, 1.35, .28, p, Y, 24)
            with M.hasta(1): archivolta(M, 0, zi, r + .25, .55, .42, p, Y, 24); M.viga((0, Y + .5, 28.7), (0, Y + .75, 31.5), 1.5, 1.0, p, (0, 1, 0))
            for s in (-1, 1):
                x = s * 14.9; M.caja((x - 4.3, Y - .1, 1.0), (x + 4.3, Y + 1.55, 6.0), p, "yz"); M.caja((x - 4.5, Y - .1, 6.0), (x + 4.5, Y + 1.8, 6.45), p, "y")
                with M.en((x, Y + .75, 6.4), esc=(s, 1, 1)): GRUPO.en(M, .02)
                M.caja((x - 5.6, Y - .05, 23.0), (x + 5.6, Y + .32, 28.0), p, "y"); gente(M, x - 5.15, x + 5.15, 23.45, 27.55, Y + .33, p, .42, 1, 3 + s, .24)
        with M.en(rz=g + 90):   # costados: el arco chico
            vano(M, -Y, Y, 2.5, 38, 0, 2 * w, zl, p, 14, y=X); archivolta(M, 0, zl, w, .85, .22, p, X, 14); M.caja((-6.6, X - .05, 23.0), (6.6, X + .32, 28.0), p, "y"); gente(M, -6.15, 6.15, 23.45, 27.55, X + .33, p, .42, 1, 9, .24)
        with M.en(rz=g + 90): vano(M, -Y, Y, 2.5, zi, 0, 2 * w, zl, p, 14, y=-r); boveda(M, r, zi, -Y, Y, p, 21, casetones=11, hondo=.32)
        with M.en(rz=g): boveda(M, w, zl, r, X, p, 11, casetones=7, hondo=.25); M.cuad((r, w, 2.5), (X, w, 2.5), (X, w, zl), (r, w, zl), p, n=(0, -1, 0)); M.cuad((r, -w, 2.5), (X, -w, 2.5), (X, -w, zl), (r, -w, zl), p, n=(0, 1, 0))
    # entablamento: arquitrabe, friso con la marcha de los ejercitos, cornisa muy volada con modillones
    cornisa(M, X, Y, [(0, 30.9), (.22, 31.1), (.22, 31.9), (.34, 31.95), (.34, 32.6), (.55, 32.75), (.55, 32.95), (.12, 33.05), (.12, 35.2), (.55, 35.45), (.55, 35.75), (.95, 35.9), (2.55, 36.35), (2.75, 37.1), (2.95, 37.2), (2.95, 37.5), (.10, 38.1)], p)
    for g in range(4):
        a, b = ((X, Y), (Y, X))[g % 2]
        with M.en(rz=90 * g):
            with M.hasta(1): gente(M, -a, a, 33.1, 35.15, b + .13, p, .22, 1, 20 + g, .30)
            with M.hasta(0):
                n = int(2 * a / 1.28)
                for i in range(n): x = -a + 2 * a * (i + .5) / n; M.caja((x - .30, b + .5, 35.62), (x + .30, b + 2.35, 36.12), p, "yZ")
    # atico: pilastras con los escudos de las batallas, corona de cabezas
    U, V = 21.7, 10.4; cornisa(M, U, V, [(.35, 38.0), (.35, 39.0), (0, 39.2), (0, 45.6), (.3, 45.8), (.75, 46.3), (.75, 46.8), (.1, 47.0), (.1, 47.5)], p); techo(M, U + .1, V + .1, 47.5, "piedra_piso"); cornisa(M, U - .5, V - .5, [(0, 47.4), (0, 48.9)], p); cornisa(M, U - .9, V - .9, [(0, 48.9), (0, 47.4)], p); cornisa(M, U - .5, V - .5, [(0, 48.9), (-.4, 48.9)], p)
    for g in range(4):
        a, b, n = ((U, V, 10), (V, U, 5))[g % 2]
        with M.en(rz=90 * g):
            with M.hasta(1):
                for i in range(n + 1): x = -a + .55 + (2 * a - 1.1) * i / n; M.caja((x - .5, b - .05, 39.2), (x + .5, b + .32, 45.6), p, "yzZ")
                for i in range(n): x = -a + .55 + (2 * a - 1.1) * (i + .5) / n; M.cil((x, b - .05, 42.5), (x, b + .30, 42.5), 1.18, p, 18, tapas="1"); M.cil((x, b + .30, 42.5), (x, b + .42, 42.5), .42, p, 10, tapas="1"); M.viga((x - 1.25, b + .10, 44.6), (x + 1.25, b + .10, 40.4), .22, .16, p, (0, 1, 0))
            with M.hasta(0):
                k = n * 4
                for i in range(k): x = -a + .7 + (2 * a - 1.4) * (i + .5) / k; M.caja((x - .32, b - .85, 48.9), (x + .32, b - .50, 49.54), p, "z")
    M.caja((-r, -Y, -3), (r, Y, .06), "piedra_piso", "z", 4)
    alumbra(M, [((sx * 15, sy * 20, 1), .85, 26) for sx in (-1, 1) for sy in (-1, 1)] + [((sx * 30, 0, 1), .7, 26) for sx in (-1, 1)] + [((0, 0, 1), .8, 22), ((0, 17, 36), .5, 26), ((0, -17, 36), .5, 26), ((24, 0, 38), .5, 20), ((-24, 0, 38), .5, 20)], .06)

# ================================================================= Torre del reloj de Westminster (Londres): 96 m. Un cuarto de la torre (cuatro caras iguales)
def torre_reloj(M):
    p, v, o, h, pz = "travertino", "hierro_negro", "pan_de_oro", "azul_prusia", "pizarra"; W = 6.05
    def lanceta(x, z0, z1, w, y, m=v): arco_plano(M, x, w, z0, z1 - w * .8, m, y, 6, 1.6)
    # fuste: muro, costillas finas de abajo a arriba, ventanas angostas y molduras por piso
    M.cuad((-W, W, -4), (W, W, -4), (W, W, 50.4), (-W, W, 50.4), p, n=(0, 1, 0)); M.caja((-W - .5, W - .5, -4), (W + .5, W + .75, 2.6), p, "yZ"); M.viga((-W - .5, W + .3, 2.75), (W + .5, W + .3, 2.75), .8, .3, p)
    zs = [3.4 + 6.7 * i for i in range(8)]
    with M.hasta(2):
        for x in (-2.15, 2.15): M.caja((x - .32, W - .05, 2.6), (x + .32, W + .42, 50.4), p, "yzZ")
        for z in zs[1:]: M.viga((-W, W + .12, z - .35), (W, W + .12, z - .35), .24, .42, p)
    with M.hasta(1):
        for b in (-4.05, 0, 4.05):
            for x in (-.62, .62): M.caja((b + x - .10, W - .05, 2.6), (b + x + .10, W + .24, 50.4), p, "yzZ")
            for z in zs[:-1]:
                for x in (-1.12, 0, 1.12): lanceta(b + x, z + .9, z + 5.0, .52, W + .02)
    with M.hasta(0):
        for b in (-4.05, 0, 4.05):
            for x in (-1.62, 1.62): M.caja((b + x - .07, W - .05, 2.6), (b + x + .07, W + .18, 50.4), p, "yzZ")
            for z in zs[:-1]:
                for x in (-1.12, 0, 1.12): M.caja((b + x - .36, W - .02, z + 5.35), (b + x + .36, W + .12, z + 5.75), p, "y")
    # contrafuerte octogonal de la esquina, con su pinaculo
    M.cil((W, W, -4), (W, W, 61.0), 1.05, p, 8, r1=.98, tapas=""); M.torno([(1.0, 61.0), (1.18, 61.4), (1.18, 62.0), (.86, 62.2), (.80, 65.4), (1.02, 65.7), (.72, 66.0), (.10, 69.4), (0, 69.5)], p, 8, c=(W, W, 0)); M.torno([(0, 69.3), (.16, 69.7), (0, 70.5)], o, 6, c=(W, W, 0))
    with M.hasta(1):
        for z in zs[1:]: M.torno([(1.05, z - .55), (1.24, z - .4), (1.24, z - .2), (1.05, z - .1)], p, 8, c=(W, W, 0))
    # cuerpo del reloj: mas ancho, sobre una fila de mensulas
    B = 6.75; M.cuad((-W, W, 48.2), (W, W, 48.2), (B, B, 50.4), (-B, B, 50.4), p, n=(0, 1, -.4)); M.cuad((-B, B, 50.4), (B, B, 50.4), (B, B, 60.6), (-B, B, 60.6), p, n=(0, 1, 0))
    with M.hasta(1):
        for i in range(13): x = -5.1 + 10.2 * i / 12; M.viga((x, W + .1, 48.4), (x, B + .05, 50.3), .34, .5, p, (0, 1, 0))
        M.viga((-5.6, B + .1, 50.7), (5.6, B + .1, 50.7), .3, .5, p); M.viga((-5.6, B + .06, 51.35), (5.6, B + .06, 51.35), .12, .34, o)
    cz, R = 55.1, 3.45; k = 4.35; y = B + .02
    for a, b in (((-k, cz - k), (k, cz - k + .5)), ((-k, cz + k - .5), (k, cz + k)), ((-k, cz - k + .5), (-k + .5, cz + k - .5)), ((k - .5, cz - k + .5), (k, cz + k - .5))): M.caja((a[0], B - .1, a[1]), (b[0], B + .34, b[1]), p, "y")
    n = (32, 24, 16, 10)[M.q]; c = lambda r, i, e: (r * math.sin(TAU * i / n), y + e, cz + r * math.cos(TAU * i / n)); q = k - .5
    def anillo(r0, r1, e, m): [M.cuad(c(r0, i, e), c(r0, i + 1, e), c(r1, i + 1, e), c(r1, i, e), m, n=(0, 1, 0)) for i in range(n)]
    for i in range(n):   # enjutas doradas alrededor de la esfera
        f = lambda j: (lambda sx, sz: (sx * q / max(abs(sx), abs(sz)), y, cz + sz * q / max(abs(sx), abs(sz))))(math.sin(TAU * j / n), math.cos(TAU * j / n)); M.cuad(c(R + .3, i, 0), c(R + .3, i + 1, 0), f(i + 1), f(i), o, n=(0, 1, 0))
    anillo(0.02, R, .02, "esfera_reloj"); anillo(R, R + .35, .10, h)
    if M.q < 3: anillo(R * .97, R + .02, .04, h); anillo(R * .74, R * .765, .03, h); anillo(0.02, .30, .05, h)
    with M.hasta(1):
        for i in range(12):   # las horas en numeros romanos: trazos. El que mira de frente tiene la derecha hacia -X
            a = -TAU * i / 12
            for j in range((3, 1, 2, 3, 3, 2, 3, 4, 4, 3, 2, 3)[i]): t = a + (j - ((3, 1, 2, 3, 3, 2, 3, 4, 4, 3, 2, 3)[i] - 1) / 2) * .075; M.viga((R * .785 * math.sin(t), y + .035, cz + R * .785 * math.cos(t)), (R * .945 * math.sin(t), y + .035, cz + R * .945 * math.cos(t)), .10, .03, h, (0, 1, 0))
        for i in range(12): a = TAU * i / 12; M.viga((.3 * math.sin(a), y + .03, cz + .3 * math.cos(a)), (R * .74 * math.sin(a), y + .03, cz + R * .74 * math.cos(a)), .045, .02, h, (0, 1, 0))
    # galeria sobre el reloj y campanario abierto
    M.viga((-5.6, B + .15, 60.0), (5.6, B + .15, 60.0), .4, .7, p); M.cuad((-B, B, 60.6), (B, B, 60.6), (6.1, 6.1, 61.2), (-6.1, 6.1, 61.2), p, n=(0, .3, 1)); M.viga((-5.5, B + .02, 60.75), (5.5, B + .02, 60.75), .14, .5, o)
    C_ = 6.1; m = 7
    for i in range(m): x = -C_ + 2 * C_ * (i + .5) / m; vano(M, x - C_ / m, x + C_ / m, 61.2, 66.4, x, 1.12, 64.4, p, 6, y=C_, prof=.7, k=1.7, d=61.9); lanceta(x, 61.9, 65.4, 1.12, C_ - .68)
    M.viga((-5.7, C_ + .15, 66.3), (5.7, C_ + .15, 66.3), .5, .5, p)
    # techo de hierro: dos pendientes con buhardillas doradas, linterna abierta y aguja
    q4 = lambda r, z: [(-r, r, z), (r, r, z)]; fa = lambda r0, z0, r1, z1, mt: M.cuad((-r0, r0, z0), (r0, r0, z0), (r1, r1, z1), (-r1, r1, z1), mt, n=(0, z1 - z0, r0 - r1))
    fa(6.1, 66.5, 3.35, 76.2, pz); M.viga((3.35, 3.35, 76.2), (6.1, 6.1, 66.5), .28, .28, o if M.q == 0 else pz, tapas=False)
    with M.hasta(1):
        for z, k_, w in ((68.0, 4, .85), (71.6, 3, .75)):
            r = 6.1 - 2.75 * (z - 66.5) / 9.7
            for i in range(k_): x = (i - (k_ - 1) / 2) * (r * 1.75 / k_); M.caja((x - w / 2, r - 1.1, z), (x + w / 2, r + .12, z + 1.3), pz, "yzZ"); lanceta(x, z + .1, z + 1.3, w * .62, r + .14, v); M.tri((x - w / 2 - .1, r + .16, z + 1.25), (x + w / 2 + .1, r + .16, z + 1.25), (x, r + .16, z + 2.25), o, n=(0, 1, 0)); M.cuad((x - w / 2 - .1, r + .16, z + 1.25), (x, r + .16, z + 2.25), (x, r - 1.2, z + 2.25), (x - w / 2 - .1, r - 1.2, z + 1.25), pz, n=(-1, 0, 1)); M.cuad((x + w / 2 + .1, r + .16, z + 1.25), (x, r + .16, z + 2.25), (x, r - 1.2, z + 2.25), (x + w / 2 + .1, r - 1.2, z + 1.25), pz, n=(1, 0, 1))
    L = 3.3; M.viga((-L, L, 76.4), (L, L, 76.4), .5, .5, o); M.cuad((-L, L - .5, 76.6), (L, L - .5, 76.6), (L, L - .5, 80.6), (-L, L - .5, 80.6), v, n=(0, 1, 0))
    for i in range(6): x = -L + .15 + (2 * L - .3) * i / 5; M.caja((x - .15, L - .3, 76.6), (x + .15, L, 80.4), o if i % 5 else pz, "zZ")
    with M.hasta(1):
        for i in range(5): x = -L + .15 + (2 * L - .3) * (i + .5) / 5; vano(M, x - .6, x + .6, 79.2, 80.6, x, .92, 79.5, pz, 6, y=L - .05, k=1.5)
    M.viga((-L - .2, L + .1, 80.8), (L + .2, L + .1, 80.8), .5, .45, pz); fa(3.3, 81.0, 0.22, 92.4, pz)
    with M.hasta(1):
        for z in (82.4,): r = 3.3 - 3.08 * (z - 81) / 11.4; M.caja((-.42, r - .9, z), (.42, r + .10, z + 1.1), pz, "yz"); M.tri((-.55, r + .12, z + 1.05), (.55, r + .12, z + 1.05), (0, r + .12, z + 2.0), o, n=(0, 1, 0))
    M.torno([(.22, 92.2), (.50, 92.6), (.50, 92.9), (.12, 93.2), (.10, 94.6), (.36, 94.9), (.10, 95.3), (0, 96.3)], o, 8, ang=(0, 90) if M.q < 3 else (0, 90))
    alumbra(M, [((9, 14, 1), .8, 40), ((-9, 14, 1), .8, 40), ((14, 9, 1), .5, 40), ((0, 11, 46), 1.0, 22), ((9, 9, 60), .7, 20), ((0, 9, 66), .7, 22), ((4.5, 4.5, 80), .6, 18)], .08)
def aguja_hora(M):   # las dos agujas, apuntando a las doce; el juego las gira
    M.viga((0, 0, -.45), (0, 0, 2.15), .30, .05, "azul_prusia", (0, 1, 0)); M.viga((0, 0, 1.0), (0, 0, 1.9), .46, .04, "azul_prusia", (0, 1, 0))
def aguja_minuto(M): M.loft([[(-.13, -.03, -.8), (.13, -.03, -.8), (.13, .03, -.8), (-.13, .03, -.8)], [(-.12, -.03, 1.6), (.12, -.03, 1.6), (.12, .03, 1.6), (-.12, .03, 1.6)], [(-.05, -.03, 3.35), (.05, -.03, 3.35), (.05, .03, 3.35), (-.05, .03, 3.35)]], "azul_prusia", liso=0, tapas=(True, True))

# ================================================================= Coliseo (Roma): 188 x 156 m, 48,5 de alto donde queda en pie el anillo de afuera (el norte)
_ARO = np.linspace(0, TAU, 4001); _LAR = np.concatenate([[0], np.cumsum(np.hypot(np.diff(87.5 * np.cos(_ARO)), np.diff(71.2 * np.sin(_ARO))))])
def _el(a, b, i, n=80): t = np.interp((i % n) / n * _LAR[-1], _LAR, _ARO); return np.array((a * math.cos(t), b * math.sin(t)))   # punto i de n repartidos a igual distancia
COL_PIE = range(3, 38); COL_EJES = (0, 20, 40, 60)
def _marco(a, b, i):   # centro del tramo i, medio ancho y giro para que +Y mire hacia afuera
    p, q = _el(a, b, i - .5), _el(a, b, i + .5); d = q - p; return (p + q) / 2, float(np.hypot(*d)) / 2, math.degrees(math.atan2(d[1], d[0])) + 180
def coliseo(M):
    t, l, ru, som = "travertino", "ladrillo_romano", "ruina", "hierro_negro"; g = np.random.default_rng(80); q = M.q; NIV = [(-2, 10.5, 4.95, 0), (10.5, 22.35, 16.5, 12.1), (22.35, 33.95, 28.1, 23.95)]; az = [g.random() for _ in range(400)]
    def tramo(hw, esp, niv, m, orden=True, w=4.2):
        for j, (z0, z1, zi, d) in enumerate(niv):
            if q < 2:
                vano(M, -hw, hw, z0, z1, 0, w, zi, m, 8, y=0, prof=esp, d=max(d, z0))
                with M.en(rz=180): vano(M, -hw, hw, z0, z1, 0, w, zi, m, 8, y=esp, d=max(d, z0))
            else: M.cuad((-hw, 0, z0), (hw, 0, z0), (hw, 0, z1), (-hw, 0, z1), m, n=(0, 1, 0)); M.cuad((-hw, -esp, z0), (hw, -esp, z0), (hw, -esp, z1), (-hw, -esp, z1), m, n=(0, -1, 0)); M.cuad((-w / 2, .05, d), (w / 2, .05, d), (w / 2, .05, zi + 1.6), (-w / 2, .05, zi + 1.6), som, n=(0, 1, 0))
            if orden and q < 3:
                M.caja((-hw - .05, -.02, z1 - 2.0), (hw + .05, .34, z1 - .55), m, "y"); M.caja((-hw - .08, -.02, z1 - .55), (hw + .08, .82, z1), m, "y")
                if j and q < 2: M.caja((-hw, -.02, z0), (hw, .26, z0 + 1.5), m, "yz")
                with M.hasta(1):
                    zb = max(z0, 0) + (1.5 if j else 0); M.torno([(.72, zb), (.72, zb + .35), (.56, zb + .5), (.50, z1 - 2.75), (.72, z1 - 2.35), (.72, z1 - 2.0)], m, 10, ang=(0, 180), c=(-hw, .02, 0)); archivolta(M, 0, zi, w / 2, .42, .13, m, 0, 8)
    a0, b0, e0, a1, b1, e1 = 94.15, 77.75, 2.3, 80.8, 64.75, 2.0
    for i in COL_PIE:   # anillo de afuera, en pie
        c, hw, rz = _marco(a0, b0, i)
        with M.en((*c, 0), rz=rz):
            tramo(hw, e0, NIV, t); z0, z1 = 33.95, 48.5; M.cuad((-hw, 0, z0), (hw, 0, z0), (hw, 0, z1), (-hw, 0, z1), t, n=(0, 1, 0)); M.cuad((-hw, -e0, z0), (hw, -e0, z0), (hw, -e0, z1), (-hw, -e0, z1), l, n=(0, -1, 0)); M.cuad((-hw, 0, z1), (hw, 0, z1), (hw, -e0, z1), (-hw, -e0, z1), t, n=(0, 0, 1))
            if q < 3: M.caja((-hw - .1, -.02, 47.4), (hw + .1, .95, 48.5), t, "y"); M.caja((-hw - .05, -.02, z0), (hw + .05, .3, z0 + 1.6), t, "yz")
            with M.hasta(1):
                M.caja((-hw - .45, -.02, z0 + 1.6), (-hw + .45, .28, 47.4), t, "yzZ"); M.caja((-.75, -.4, 36.6), (.75, .03, 38.9), som, "xXzZy") if i % 2 else M.caja((-.5, .0, 42), (.5, .06, 43), som, "y")
                for x in (-hw * .55, 0, hw * .55): M.caja((x - .28, -.02, 43.6), (x + .28, .75, 44.4), t, "y")
    for i in range(80):   # segundo anillo: dos pisos de arcos enteros y lo que queda del tercero
        c, hw, rz = _marco(a1, b1, i); norte = i in COL_PIE; h = 33.2 + az[i] * 2.4 if norte else 22.35 + max(0, az[i] - .45) * 11
        with M.en((*c, 0), rz=rz):
            tramo(hw, e1, NIV[:2], t if not norte else ru, not norte and q < 2); M.cuad((-hw, 0, 22.35), (hw, 0, 22.35), (hw, 0, h), (-hw, 0, h), l, n=(0, 1, 0)); M.cuad((-hw, -e1, 22.35), (hw, -e1, 22.35), (hw, -e1, h), (-hw, -e1, h), l, n=(0, -1, 0)); M.cuad((-hw, 0, h), (hw, 0, h), (hw, -e1, h), (-hw, -e1, h), ru, n=(0, 0, 1))
            for s in (-1, 1): M.cuad((s * hw, 0, 22.35), (s * hw, -e1, 22.35), (s * hw, -e1, h), (s * hw, 0, h), l, n=(s, 0, 0))
            with M.hasta(1):
                if h > 29: arco_plano(M, 0, 2.4, 24.4, 27.6, som, .04, 6)
        if norte:   # bovedas de los corredores, entre los dos anillos
            p0, p1, r0, r1 = _el(a1, b1, i - .5), _el(a1, b1, i + .5), _el(a0 - e0, b0 - e0, i - .5), _el(a0 - e0, b0 - e0, i + .5)
            for z, m in ((10.3, ru), (22.2, ru), (32.6, ru)): M.cuad((*p0, z), (*p1, z), (*r1, z), (*r0, z), m, n=(0, 0, 1)); M.cuad((*p0, z - .7), (*p1, z - .7), (*r1, z - .7), (*r0, z - .7), m, n=(0, 0, -1))
    for e, s in ((COL_PIE[0] - .5, -1), (COL_PIE[-1] + .5, 1)):   # estribos de ladrillo que sostienen las dos puntas del anillo
        c, d = _el(a0, b0, e), _el(a0, b0, e + .01) - _el(a0, b0, e - .01); rz = math.degrees(math.atan2(d[1], d[0])) + 180; s = -s
        with M.en((*c, 0), rz=rz):
            for y, n in ((0, 1), (-e0, -1)): M.cuad((0, y, -2), (s * 15, y, -2), (s * 13.4, y, 6), (0, y, 6), l, n=(0, n, 0)); M.cuad((0, y, 6), (s * 13.4, y, 6), (s * 3.2, y, 48.5), (0, y, 48.5), l, n=(0, n, 0))
            for (xa, za), (xb, zb) in (((15, -2), (13.4, 6)), ((13.4, 6), (3.2, 48.5)), ((3.2, 48.5), (0, 48.5))): M.cuad((s * xa, 0, za), (s * xb, 0, zb), (s * xb, -e0, zb), (s * xa, -e0, za), l, n=(s * (zb - za + .01), 0, xa - xb))
    # graderio en ruinas: muros radiales escalonados y, entre ellos, lo que queda de las bovedas
    K = (8, 6, 4, 3)[q]; pr = lambda s, i: _el(78.8 + (45.5 - 78.8) * s, 62.75 + (29.5 - 62.75) * s, i); alto = lambda i: 19 + 9.5 * max(0.0, math.sin(TAU * i / 80)) + 3.2 * az[int(i * 2) % 160]; zp = lambda s, i: 5 + (alto(i) - 5) * (1 - s) ** 1.12; paso_ = 1 if q < 2 else 2
    for i in range(0, 80, paso_):
        ej = i in COL_EJES or (paso_ == 2 and i + 1 in COL_EJES); L = [pr(j / K, i + .5) for j in range(K + 1)]; u = C._u((*(L[-1] - L[0]), 0)); n = np.array((-u[1], u[0], 0)) * .62; P = lambda j, sg, z: tuple(np.array((*L[j], z)) + n * sg)
        for j in range(K):
            z = zp((j + .4) / K, i + .5) + az[(i * 7 + j * 13) % 400] * 1.5; zn = zp((j + 1.4) / K, i + .5) + az[(i * 7 + (j + 1) * 13) % 400] * 1.5 if j < K - 1 else 0
            M.cuad(P(j, -1, z), P(j + 1, -1, z), P(j + 1, 1, z), P(j, 1, z), ru, n=(0, 0, 1)); [M.cuad(P(j, sg, 0), P(j + 1, sg, 0), P(j + 1, sg, z), P(j, sg, z), l, n=n * sg) for sg in (-1, 1)]
            if z > zn: M.cuad(P(j + 1, -1, zn), P(j + 1, 1, zn), P(j + 1, 1, z), P(j + 1, -1, z), l, n=u)
        if ej: continue
        za = None
        for j in range(K):
            z = zp((j + .5) / K, i) - 1.1 - 2.3 * az[(i * 11 + j * 5 + 3) % 400]; a, b, c, d = pr(j / K, i - .5 * paso_), pr(j / K, i + .5 * paso_), pr((j + 1) / K, i + .5 * paso_), pr((j + 1) / K, i - .5 * paso_); M.cuad((*a, z), (*b, z), (*c, z), (*d, z), ru if az[(i + j * 3) % 400] > .3 else l, n=(0, 0, 1))
            if za is not None: M.cuad((*a, min(z, za)), (*b, min(z, za)), (*b, max(z, za)), (*a, max(z, za)), l, n=u * (1 if za > z else -1))
            za = z
        M.cuad((*d, 0), (*c, 0), (*c, za), (*d, za), t, n=u)
    # arena: tarima en la punta del este y los muros del subsuelo a la vista en el resto
    m = [(43.6 * math.cos(x), 27.4 * math.sin(x)) for x in (TAU * k / 72 for k in range(72))]; M._poli([(max(x, 8), y) for x, y in m if x > 5], .10, 1, "arena_circo"); M._poli([(min(x, 8), y) for x, y in m if x < 11], .06, 1, ru)
    with M.hasta(2):
        for k in range(-5, 6):
            y = k * 4.5; x = -43.4 * math.sqrt(max(0, 1 - (y / 27.2) ** 2)); M.caja((x + .4, y - .42, 0), (7.6, y + .42, 2.3), l, "z", 6)
            with M.hasta(0): [M.caja((x + 3 + 6 * j, y + .42, 0), (x + 3.7 + 6 * j, y + 4.08, 2.1), l, "zyY") for j in range(int((5 - x) / 6)) if az[(k * 17 + j) % 400] > .35 and k < 5]
    alumbra(M, [((*_el(87, 71, i), z), .95, 13) for i in range(3, 38, 3) for z in (2.5, 13, 25)] + [((*_el(74, 58, i), 4), .7, 15) for i in range(38, 83, 3)] + [((*_el(100, 84, i), 1), .35, 40) for i in range(3, 38, 6)] + [((*_el(36, 21, i), 3), .5, 26) for i in range(0, 80, 10)], .03)
def coliseo_cuerpos():
    """Lo que frena: cada pilar por separado (se puede pasar con el auto por debajo de los arcos), los muros de arriba, las gradas y el subsuelo."""
    o = []; r = lambda p: [round(float(x), 2) for x in p]
    for a, b, e, L, z in ((94.15, 77.75, 2.3, COL_PIE, 48.5), (80.8, 64.75, 2.0, range(80), 26)):
        for i in L:
            for lado in (-1, 1): p, q, p2, q2 = _el(a, b, i + lado * .5), _el(a, b, i + lado * .31), _el(a - e, b - e, i + lado * .5), _el(a - e, b - e, i + lado * .31); o.append([-1, 7.0] + r(p) + r(q) + r(q2) + r(p2))
            p, q, q2, p2 = _el(a, b, i - .5), _el(a, b, i + .5), _el(a - e, b - e, i + .5), _el(a - e, b - e, i - .5); o.append([7.05, z] + r(p) + r(q) + r(q2) + r(p2))
    for i in range(80):
        if i not in COL_EJES: p, q, q2, p2 = _el(78.8, 62.75, i - .5), _el(78.8, 62.75, i + .5), _el(45.5, 29.5, i + .5), _el(45.5, 29.5, i - .5); mi = lambda u, v: (u + v) / 2; o.append([-1, 17] + r(p) + r(q) + r(mi(q, q2)) + r(mi(p, p2))); o.append([-1, 8] + r(mi(p, p2)) + r(mi(q, q2)) + r(q2) + r(p2))
    for k in range(-5, 6): y = k * 4.5; x = -43.4 * math.sqrt(max(0, 1 - (y / 27.2) ** 2)); o.append([-1, 2.3, round(x + .4, 1), y - .42, 7.6, y + .42])
    return o

# ================================================================= Taj Mahal (Agra): 56,9 m de lado sobre una terraza de 95, 73 de alto. Un cuarto (cuatro caras iguales)
def _domo(M, r, z, h, m, n=32, c=(0, 0), ang=(0, 360), tambor=0.0, k=1.0, oro="pan_de_oro", punta=.18):
    """Cupula de bulbo de radio r y alto h desde z, con la flor de loto arriba y el remate dorado."""
    P = [(r * .955, z), (r * .985, z + h * .05), (r * 1.035, z + h * .14), (r * 1.045, z + h * .22), (r * 1.01, z + h * .34), (r * .925, z + h * .46), (r * .79, z + h * .58), (r * .61, z + h * .69), (r * .41, z + h * .79), (r * .22, z + h * .875), (r * .10, z + h * .94), (r * .045, z + h)]
    if M.q > 1: P = [P[i] for i in ((0, 3, 5, 7, 9, 11) if M.q == 2 else (0, 3, 6, 9, 11))]
    M.torno(([(r * .955, z - tambor)] if tambor else []) + P, m, n, ang=ang, c=(*c, 0), arista=50)
    with M.hasta(1): M.torno([(r * .30, z + h * .83), (r * .335, z + h * .845), (r * .30, z + h * .862), (r * .20, z + h * .90)], m, n, ang=ang, c=(*c, 0))
    f = h * punta * 1.7; e = r * .045; M.torno([(e, z + h), (e * 1.7, z + h + f * .10), (e * .6, z + h + f * .2), (e * 1.9, z + h + f * .34), (e * .55, z + h + f * .5), (e * 1.2, z + h + f * .62), (e * .3, z + h + f * .75), (0, z + h + f)], oro, max(6, n // 4), ang=ang, c=(*c, 0))
def _quiosco(M, c, z, r, alto, m, giro_=0):
    """Chhatri: ocho columnas con arcos y su cupula."""
    with M.en((*c, 0), rz=giro_):
        M.torno([(r * 1.12, z - .1), (r * 1.12, z + alto * .06), (r * .98, z + alto * .08)], m, 8); a = r * math.cos(math.pi / 8); w = r * math.sin(math.pi / 8)
        for i in range(8):
            with M.en(rz=45 * i + 22.5):
                if M.q < 2: vano(M, -w, w, z + alto * .05, z + alto * .58, 0, 2 * w * .74, z + alto * .36, m, 6, y=a, prof=r * .16, k=1.25)
                else: M.cuad((-w, a, z), (w, a, z), (w, a, z + alto * .58), (-w, a, z + alto * .58), m, n=(0, 1, 0)); M.cuad((-w * .7, a + .05, z + .3), (w * .7, a + .05, z + .3), (w * .7, a + .05, z + alto * .45), (-w * .7, a + .05, z + alto * .45), "hierro_negro", n=(0, 1, 0))
        M.torno([(r * .97, z + alto * .57), (r * 1.34, z + alto * .60), (r * 1.34, z + alto * .625), (r * .97, z + alto * .70)], m, 8); M._poli([(r * .9 * math.cos(TAU * i / 8), r * .9 * math.sin(TAU * i / 8)) for i in range(8)], z + alto * .05, 1, m)
    _domo(M, r * .93, z + alto * .70, alto * .60, m, 20, c)
def taj(M):
    m, g, som = "marmol_blanco", "granito_oscuro", "hierro_negro"; Z = 6.7; H = 28.45; C_ = 22.85; ch = (H - C_) * math.sqrt(2) / 2; Pq = 47.5
    # terraza: borde con arcos ciegos, piso con damero apenas marcado
    M.cuad((-Pq, Pq, -3), (Pq, Pq, -3), (Pq, Pq, Z), (-Pq, Pq, Z), m, n=(0, 1, 0)); M._poli([(0, 0), (Pq, Pq), (-Pq, Pq)], Z, 1, "marmol_piso"); M.viga((-Pq, Pq + .12, Z - .35), (Pq, Pq + .12, Z - .35), .3, .5, m)
    with M.hasta(1):
        n = 32
        for i in range(n): x = -Pq + 2 * Pq * (i + .5) / n; arco_plano(M, x, 2.05, .4, 4.3, "marmol_piso", Pq + .03, 6, 1.2); M.caja((x + Pq / n - .22, Pq - .02, 0), (x + Pq / n + .22, Pq + .16, Z - .6), m, "yzZ")
        M.caja((-Pq, Pq - .35, Z), (Pq, Pq - .12, Z + .75), m, "z", 6)
    def nicho(cx, w, z0, zi, k, prof, y, chico=False):
        """Nicho con arco: derrame, fondo con reja de marmol y marco de inscripciones."""
        yb = y - prof; arco_plano(M, cx, w, z0, zi, m, yb, 10, k)
        with M.hasta(2): arco_plano(M, cx, w * (.44 if not chico else .5), z0, z0 + (zi - z0) * .52, som, yb + .05, 8, k); arco_plano(M, cx, w * (.36 if not chico else .4), z0 + (zi - z0) * .82, zi + w * .02, "piedra_jabon", yb + .05, 8, k)
        with M.hasta(1):
            for s in (-1, 1): M.viga((cx + s * w * .27, yb + .08, z0), (cx + s * w * .27, yb + .08, zi), w * .02 + .06, .14, m, (0, 1, 0))
    def marco(cx, a, z0, z1, y, e=.42):
        with M.hasta(1):
            for d, t in ((0, .13), (e, .13)): M.caja((cx - a + d, y, z0), (cx - a + d + t, y + .05, z1 - d), g, "yz"); M.caja((cx + a - d - t, y, z0), (cx + a - d, y + .05, z1 - d), g, "yz"); M.caja((cx - a + d, y, z1 - d - t), (cx + a - d, y + .05, z1 - d), g, "y")
    # portal central (pishtaq): sobresale y pasa por encima del resto
    y = H + .7; a = 10.3; T = 39.6; w = 13.4; zi = 24.2; vano(M, -a, a, Z, T, 0, w, zi, m, 14, y=y, prof=6.0, k=1.22); nicho(0, w, Z, zi, 1.22, 6.0, y); marco(0, 8.9, Z + .4, 35.6, y + .02, 1.05); marco(0, 9.9, Z + .4, 38.4, y + .02, .3)
    for s in (-1, 1): M.cuad((s * a, y, Z), (s * a, H - 5.8, Z), (s * a, H - 5.8, T), (s * a, y, T), m, n=(s, 0, 0)); M.torno([(.55, Z), (.55, T + .2), (.85, T + .6), (.62, T + 1.1), (.62, T + 3.4), (.95, T + 3.8), (.75, T + 5.2), (.18, T + 6.6), (0, T + 7.6)], m, 8, c=(s * a, y - .1, 0))
    M.cuad((-a, H - 5.8, Z), (a, H - 5.8, Z), (a, H - 5.8, T), (-a, H - 5.8, T), m, n=(0, -1, 0)); M.cuad((-a, y, T), (a, y, T), (a, H - 5, T), (-a, H - 5, T), m, n=(0, 0, 1)); M.viga((-a, y + .06, T - .5), (a, y + .06, T - .5), .3, .9, m)
    # alas y ochavas, con dos pisos de nichos
    A = 30.6; pisos = ((Z, Z + .6, 13.6), (18.65, 19.2, 25.4))
    def ala(xa, xb, y, w, pr):
        cx = (xa + xb) / 2
        for z0, d, zi in pisos: vano(M, xa, xb, z0, 18.65 if z0 == Z else A, cx, w, zi, m, 10, y=y, prof=pr, k=1.18, d=d); nicho(cx, w, d, zi, 1.18, pr, y, True); marco(cx, min(w / 2 + .9, (xb - xa) / 2 - .15), d - .2, zi + w * .5 * 1.18 + 1.25, y + .02, .3)
        M.viga((xa, y + .08, A - .3), (xb, y + .08, A - .3), .35, .7, m); M.cuad((xa, y - .5, A), (xb, y - .5, A), (xb, y - .5, A - 2.0), (xa, y - .5, A - 2.0), m, n=(0, -1, 0)); M.cuad((xa, y, A), (xb, y, A), (xb, y - .5, A), (xa, y - .5, A), m, n=(0, 0, 1))
    ala(-C_, -a, H, 7.6, 3.4); ala(a, C_, H, 7.6, 3.4)
    with M.en(rz=-45): ala(-ch, ch, (H + C_) / math.sqrt(2), 5.0, 3.0)
    for x, y_ in ((C_, H), (H, C_)): M.torno([(.42, Z), (.42, A + .2), (.68, A + .6), (.48, A + 1.0), (.48, A + 2.8), (.75, A + 3.1), (.58, A + 4.2), (.14, A + 5.3), (0, A + 6.2)], m, 8, c=(x, y_, 0))
    M._poli([(0, 0), (H, C_), (C_, H), (-C_, H), (-H, C_)], A - 2.0, 1, m)
    # tambor, cupula y los cuatro quioscos
    q = (45, 135); M.torno([(14.1, A - 2.1), (14.1, A + 6.6), (14.6, A + 7.0), (14.6, A + 7.5), (14.0, A + 7.8)], m, 48, ang=q); _domo(M, 14.35, A + 7.7, 24.4, m, 64, ang=q)
    with M.hasta(1): M.torno([(14.15, A + 4.6), (14.35, A + 4.7), (14.35, A + 5.0), (14.15, A + 5.1)], "travertino", 48, ang=q)
    _quiosco(M, (15.2, 15.2), A - 1.6, 4.5, 11.6, m)
    # minarete de la esquina: tres tramos con balcones y su quiosco
    c = (44.6, 44.6); P = [(3.35, Z - .5), (3.35, Z + 1.2), (2.80, Z + 1.6)]
    for z, r in ((19.0, 2.52), (31.0, 2.26), (42.4, 2.02)): P += [(r, z - 1.1), (r + .95, z - .15), (r + .95, z + .85), (r + .80, z + .85), (r + .80, z), (r - .03, z)]
    M.torno(P, m, 20, c=(*c, 0), arista=35); _quiosco(M, c, 42.4, 1.72, 5.6, m); M.cil((*c, 41), (*c, 42.6), 2.9, m, 20, tapas="1")
    alumbra(M, [((x, 60, 7), .8, 48) for x in (-24, 0, 24)] + [((30, 30, 8), .7, 30), ((44, 52, 7), .8, 36), ((52, 44, 7), .5, 36), ((0, 26, 40), .9, 34), ((20, 20, 40), .7, 28), ((-20, 20, 40), .7, 28)], .07)

# ================================================================= Torre de Pisa: 15,5 m de ancho y 56 de alto. Un tercio de la vuelta; la inclinacion (3,97 grados al sur) la pone el juego
def pisa(M):
    m, som = "marmol_viejo", "hierro_negro"; q = M.q
    def aro(P, n=60): M.torno(P, m, n, ang=(0, 120), arista=30)
    def ronda(R, n, z0, zi, w, z1, e=.5, base_=0.0, k=1.0):   # n arcos por vuelta, planos entre columnas
        h = R * math.tan(math.pi / n); y = R
        for i in range(n // 3):
            with M.en(rz=360 / n * (i + .5) - 90):
                if q < 2:
                    vano(M, -h, h, zi - .02, z1, 0, w, zi, m, 8, y=y, prof=e, k=k)
                    with M.en(rz=180): vano(M, -h, h, zi - .02, z1, 0, w, zi, m, 6, y=-(y - e), k=k)
                else: M.cuad((-h, y, zi), (h, y, zi), (h, y, z1), (-h, y, z1), m, n=(0, 1, 0))
    aro([(8.7, -1.5), (8.7, .15), (8.35, .15), (8.35, .5), (8.0, .5), (8.0, .9), (7.72, 1.0), (7.72, 11.2), (7.95, 11.5), (8.15, 11.9), (8.15, 12.3), (5.9, 12.35)])
    for i in range(5):   # planta baja: quince arcos ciegos sobre medias columnas, con rombos
        with M.en(rz=24 * (i + .5) - 90):
            with M.hasta(2): archivolta(M, 0, 8.6, 1.28, .36, .22, m, 7.70 * math.cos(6 * RAD), 10)
            with M.hasta(1): M.caja((-.55, 7.62, 7.3), (.55, 7.74, 8.4), som, "yxXzZ"); M.caja((-.42, 7.6, 1.0), (.42, 7.72, 3.4), som, "yz") if i == 2 else None
        a = 24 * i * RAD; M.torno([(.55, .9), (.55, 1.25), (.40, 1.45), (.36, 7.9), (.52, 8.4), (.52, 8.7)], m, 10, c=(7.78 * math.cos(a), 7.78 * math.sin(a), 0), arista=30)
    zs = [12.35 + 5.98 * i for i in range(7)]; aro([(5.95, 12.3), (5.95, zs[-1] + .1)], 48)
    for z in zs[:-1]:   # seis galerias de treinta columnas
        ronda(7.42, 30, z, z + 4.0, 1.16, z + 5.35, .46)
        aro([(7.44, z + 5.33), (7.62, z + 5.5), (7.86, z + 5.66), (7.86, z + 5.92), (7.70, z + 5.98), (5.9, z + 5.98)]); M.torno([(5.9, z + 5.34), (7.44, z + 5.34)][::-1], m, 60, ang=(0, 120))
        with M.hasta(2):
            for i in range(10): a = 12 * i * RAD; c = (7.24 * math.cos(a), 7.24 * math.sin(a), 0); M.torno([(.30, z), (.30, z + .22), (.19, z + .36), (.165, z + 3.4), (.31, z + 3.78), (.31, z + 4.02)] if q == 0 else [(.2, z), (.18, z + 3.5), (.31, z + 4.02)], m, 8, c=c, arista=30)
        with M.hasta(1):
            for i in range(2): a = (24 + 60 * i + 31 * (z % 7)) % 120 * RAD; r = 5.96; M.cuad((r * math.cos(a - .09), r * math.sin(a - .09), z + .1), (r * math.cos(a + .09), r * math.sin(a + .09), z + .1), (r * math.cos(a + .09), r * math.sin(a + .09), z + 2.6), (r * math.cos(a - .09), r * math.sin(a - .09), z + 2.6), som, n=(math.cos(a), math.sin(a), 0))
    z = zs[-1]; aro([(5.0, z), (5.0, z + .7), (4.75, z + .8)]); ronda(4.78, 12, z, z + 4.6, 1.45, z + 6.0, .8); aro([(4.8, z + 5.95), (5.0, z + 6.15), (5.25, z + 6.4), (5.25, z + 6.7), (4.9, z + 6.8), (4.9, z + 7.5), (4.5, z + 7.5), (4.5, z + 6.6), (0, z + 6.6)])
    for i in range(4):   # campanario
        a = 30 * i * RAD; M.torno([(.62, z + .7), (.62, z + 1.1), (.46, z + 1.3), (.44, z + 4.1), (.62, z + 4.6)], m, 10, c=(4.62 * math.cos(a), 4.62 * math.sin(a), 0), arista=30)
        with M.hasta(1):
            if i in (0, 2): b = (15 + 30 * i) * RAD; M.torno([(0, z + 3.9), (.28, z + 3.75), (.36, z + 3.1), (.44, z + 2.7), (.62, z + 2.4)][::-1], "cobre_verde", 12, c=(3.9 * math.cos(b), 3.9 * math.sin(b), 0))
    aro([(3.6, z), (3.6, z + 6)], 24)
    with M.hasta(2): M.barra((0, 0, z + 6.6), (0, 0, z + 12.5), .05, "pintura_gris", 6)
    alumbra(M, [((14 * math.cos(a), 14 * math.sin(a), .5), .85, 30) for a in (0, TAU / 6, TAU / 3)] + [((6.7 * math.cos(a), 6.7 * math.sin(a), z_ + .4), .6, 6) for z_ in zs[:-1] for a in (.35, 1.05, 1.75)] + [((0, 0, zs[-1] + 2), .9, 9), ((9, 9, 46), .4, 12), ((9 * math.cos(1.9), 9 * math.sin(1.9), 46), .4, 12)], .06)

# ================================================================= Partenon (Atenas): 69,5 x 30,9 m en el escalon de arriba; 8 x 17 columnas, sin techo
_PX = [-33.73 + (0 if i == 0 else 3.68 + 4.291 * (i - 1)) for i in range(16)] + [33.73]; _PY = [-14.43, -10.75, -6.46, -2.16, 2.16, 6.46, 10.75, 14.43]
COL_PARTENON = [(x, y) for x in _PX for y in (_PY[0], _PY[7])] + [(x, y) for x in (_PX[0], _PX[-1]) for y in _PY[1:-1]]
def partenon(M):
    m, q = "marmol_viejo", M.q; g = np.random.default_rng(438); X, Y = 34.75, 15.45; Z = 1.62; zc, ze = Z + 10.43, Z + 13.73
    for i, (e, z) in enumerate(((1.45, 0), (.72, .54), (0, 1.08))): M.caja((-X - e, -Y - e, -3 if i == 0 else z), (X + e, Y + e, z + .54), m, "z", 6)
    px, py = _PX, _PY
    def col(x, y, h=1.0, r=.952, alto=10.43, zb=Z):
        z1 = zb + alto * h; k = 1 - .22 * h
        if q == 0:   # veinte estrias
            S = []; n = 40
            for z, e in ((zb, 1), (zb + (z1 - zb) * .5, (1 + k) / 2 + .012), (z1 - (1.0 if h == 1 else 0), k)): S.append([(x + r * e * (1 if i % 2 == 0 else .925) * math.cos(TAU * i / n), y + r * e * (1 if i % 2 == 0 else .925) * math.sin(TAU * i / n), z) for i in range(n)])
            M.loft(S, m, liso=0, tapas=(False, h < 1))
        else: M.torno([(r, zb), (r * k, z1 - (1.0 if h == 1 else 0))] + ([(0, z1)] if h < 1 else []), m, (0, 12, 8, 6)[q], c=(x, y, 0))
        if h == 1: M.torno([(r * k, z1 - 1.0), (r * k * 1.04, z1 - .85), (r * 1.10, z1 - .40), (r * 1.10, z1 - .34)], m, 16, c=(x, y, 0)); M.caja((x - r * 1.12, y - r * 1.12, z1 - .36), (x + r * 1.12, y + r * 1.12, z1), m, "Z")
    roto = {(7, 0): .42, (8, 0): .25, (9, 0): .55, (6, 0): 1, (10, 0): .7}
    for i, x in enumerate(px):
        for j in (0, 7): col(x, py[j], roto.get((i, j), 1.0))
    for y in py[1:-1]: col(px[0], y); col(px[-1], y)
    def entab(x0, y0, x1, y1, lleno=True):   # arquitrabe, friso con triglifos y cornisa, de una columna a la otra
        d = np.array((x1 - x0, y1 - y0)); L = float(np.hypot(*d)); rz = math.degrees(math.atan2(d[1], d[0]))
        with M.en(((x0 + x1) / 2, (y0 + y1) / 2, 0), rz=rz):
            h = L / 2; M.caja((-h, -.88, zc), (h, .88, zc + 1.35), m, "", 5); M.caja((-h, -.82, zc + 1.35), (h, .84, zc + 2.70), m, "z", 5)
            with M.hasta(2): M.caja((-h, -.90, zc + 1.28), (h, .98, zc + 1.42), m, "y"); M.caja((-h, -.9, zc + 2.70), (h, 1.55, ze), m, "y") if lleno else None
            with M.hasta(1):
                for u in (-h, 0): M.caja((u - .42, .8, zc + 1.42), (u + .42, .97, zc + 2.70), m, "yzZ")
            with M.hasta(0):
                for u in (-h, 0): [M.caja((u + v - .06, .95, zc + 1.5), (u + v + .06, 1.03, zc + 2.6), m, "yzZ") for v in (-.28, 0, .28)]; M.caja((u - .4, .9, zc + 1.12), (u + .4, 1.04, zc + 1.28), m, "yZ"); M.caja((u - .4 + h / 2, .95, zc + 2.72), (u + .4 + h / 2, 1.5, zc + 2.82), m, "yZ")
    e = 0
    for i in range(16):
        entab(px[i], py[7], px[i + 1], py[7], i not in (6, 7, 8)); (entab(px[i + 1], py[0], px[i], py[0], i not in (4, 11)) if not 5 <= i <= 10 else None)
    for j in range(7): entab(px[0], py[j], px[0], py[j + 1], True); entab(px[-1], py[j + 1], px[-1], py[j], True)
    # frontones: las esquinas y parte del timpano
    for s in (-1, 1):
        with M.en(rz=0 if s > 0 else 180):
            for (y0, y1) in (((-Y - .3, -Y * .28), (Y + .3, Y * .52)) if s > 0 else ((-Y - .3, -Y * .12), (Y + .3, Y * .18))):
                f = lambda y: ze + (1 - abs(y) / (Y + .3)) * 3.9; x = X - .3
                for xx, nn in ((x + .35, 1), (x - .9, -1)): M.cuad((xx, y0, ze), (xx, y1, ze), (xx, y1, f(y1)), (xx, y0, f(y0) + .05), m, n=(nn, 0, 0))
                M.cuad((x - .9, y1, ze), (x + .35, y1, ze), (x + .35, y1, f(y1)), (x - .9, y1, f(y1)), m, n=(0, -np.sign(y0), 0)); M.viga((x + .1, y0, f(y0) + .2), (x + .1, y1, f(y1) + .2), 2.2, .5, m)
    # cella: columnas de adentro, el muro del oeste casi entero y los largos cortados a distintas alturas
    for s in (-1, 1):
        for j in range(6): col(s * (X - 6.4), -9.4 + 3.76 * j, 1.0 if s < 0 or j in (0, 5) else .55, .82, 10.0, Z + .35)
    M.caja((-X + 5.2, -11, Z), (X - 5.2, 11, Z + .35), m, "z", 6); M.caja((-X + 5.5, -10.3, Z + 10.35), (-X + 7.3, 10.3, Z + 12.2), m, "")
    n = (13, 9, 5, 3)[q]
    for s in (-1, 1):
        for i in range(n):
            a, b = -X + 10.5 + (2 * X - 21) * i / n, -X + 10.5 + (2 * X - 21) * (i + 1) / n; t = i / n; h = 9.6 if t < .16 else (1.6 + 5.0 * abs(math.sin(i * 2.1 + s)) * (1 if t < .4 or t > .75 else .35)); M.caja((a, s * 10.6 - .55, Z + .35), (b, s * 10.6 + .55, Z + .35 + h), m, "z", 6)
    M.caja((-X + 10.0, -10.6, Z + .35), (-X + 11.2, -2.6, Z + 10.2), m, "z", 6); M.caja((-X + 10.0, 2.6, Z + .35), (-X + 11.2, 10.6, Z + 10.2), m, "z", 6); M.caja((-X + 10.0, -2.7, Z + 9.0), (-X + 11.2, 2.7, Z + 10.2), m, "")
    with M.hasta(1):
        for i in range(26): x, y = g.uniform(-X + 13, X - 9), g.uniform(-8.5, 8.5); w = g.uniform(.4, 1.1, 3); M.bloque((x, y, Z + .35 + w[2] * .3), (w[0] * 2, w[1] * 1.6, w[2] * .7), m)
    alumbra(M, [((x, s * 24, .5), .75, 30) for x in (-30, -10, 10, 30) for s in (-1, 1)] + [((s * 45, y, .5), .75, 30) for s in (-1, 1) for y in (-9, 9)] + [((x, 0, 3), .8, 20) for x in (-24, -8, 8, 24)], .05)

# ================================================================= Opera de Sidney: conchas cortadas todas de la misma esfera (75,2 m de radio). Ejes: +X este, +Y norte
def _esfera_de(A, B, C_, R):
    """Centro de la esfera de radio R que pasa por tres puntos: de los dos, el de abajo."""
    A, B, C_ = (np.array(q, float) for q in (A, B, C_)); a, b = B - A, C_ - A; n = np.cross(a, b); n2 = n @ n; cc = A + (np.cross(n, a) * (b @ b) + np.cross(b, n) * (a @ a)) / (2 * n2); r2 = (A - cc) @ (A - cc); h = math.sqrt(max(R * R - r2, 0)); n = n / math.sqrt(n2); p, q = cc + n * h, cc - n * h; return p if p[2] < q[2] else q
def concha(M, o, rumbo, punta, atras, pie, R=75.2, vidrio=True, m="azulejo_marfil", grueso=1.1):
    """Un par de medias conchas alrededor del eje que pasa por o con ese rumbo (grados desde el norte). punta y atras: (a lo largo, alto) de las dos puntas del lomo; pie: (a lo largo, medio ancho, alto). Las costillas salen del pie y van al lomo."""
    if not M.on: return
    nu, nv = ((16, 14), (10, 8), (6, 4), (3, 3))[M.q]; r = rumbo * RAD; u = np.array((math.sin(r), math.cos(r), 0)); w = np.array((math.cos(r), -math.sin(r), 0)); W = lambda t, l, z: np.array((*o, 0.0)) + u * t + w * l + np.array((0, 0, z)); L = lambda t, l, z: np.array((t, l, z), float)
    for s in (-1, 1):
        A, B_, F_ = L(punta[0], 0, punta[1]), L(atras[0], 0, atras[1]), L(pie[0], s * pie[1], pie[2]); ce = _esfera_de(A, B_, F_, R); rp = math.sqrt(R * R - ce[1] ** 2); ga, gb = math.atan2(A[2] - ce[2], A[0] - ce[0]), math.atan2(B_[2] - ce[2], B_[0] - ce[0]); lomo = [np.array((ce[0] + rp * math.cos(gb + (ga - gb) * i / nu), 0, ce[2] + rp * math.sin(gb + (ga - gb) * i / nu))) for i in range(nu + 1)]
        f = F_ - ce; G = np.zeros((nu + 1, nv + 1, 3))
        for i, l in enumerate(lomo):
            e = l - ce; om = math.acos(np.clip(f @ e / R / R, -1, 1))
            for j in range(nv + 1): v = j / nv; G[i, j] = ce + (math.sin((1 - v) * om) * f + math.sin(v * om) * e) / math.sin(om)
        N = (G - ce) / R; a = lambda q: np.einsum("...k,kl->...l", q, np.stack([u, w, (0, 0, 1)])); D = np.array((*o, 0.0)); P = a(G) + D; N_ = a(N); lr = np.linalg.norm(np.diff(G, axis=1), axis=2).sum(1).mean(); ll = np.linalg.norm(np.diff(np.array(lomo), axis=0), axis=1).sum(); U = np.zeros((nu + 1, nv + 1, 2)); vv = np.linspace(0, 1, nv + 1); U[..., 1] = vv * lr; U[..., 0] = (np.linspace(0, 1, nu + 1)[:, None] - .5) * ll * vv
        q = lambda X, gi=False: (np.stack([X[:-1, :-1], X[1:, :-1], X[1:, 1:], X[:-1, 1:]], 2) if not gi else np.stack([X[:-1, :-1], X[:-1, 1:], X[1:, 1:], X[1:, :-1]], 2)).reshape(-1, 4, X.shape[-1])
        c0 = np.cross(P[1, nv // 2] - P[0, nv // 2], P[0, nv // 2 + 1] - P[0, nv // 2]) @ N_[0, nv // 2] < 0; M._add(q(P, c0), q(N_, c0), q(U, c0), m, .1)
        if M.q < 3:   # el canto del frente y el interior de hormigon con sus costillas
            I = P - N_ * grueso; d = 1 if punta[0] > atras[0] else -1; M._add(q(I, not c0), -q(N_, not c0), q(U, not c0), "piedra_clara", 0)
            for i, sg in ((nu, d), (0, -d)): [M.cuad(tuple(P[i, j]), tuple(P[i, j + 1]), tuple(I[i, j + 1]), tuple(I[i, j]), "piedra_clara", n=u * sg) for j in range(nv)]
        if vidrio:   # pared de vidrio: cuelga del borde de la concha y cae con un pliegue hacia afuera
            i = nu - 1 if nu > 3 else nu; d = 1 if punta[0] > atras[0] else -1; Q = P[i] - N_[i] * (grueso + .1); z0 = pie[2]; K = (4, 3, 2, 1)[M.q]
            for j in range(nv):
                pa, pb = Q[j], Q[j + 1]
                for k in range(K):
                    h = lambda p, v: tuple(p * np.array((1, 1, 0)) + np.array((0, 0, z0 + (p[2] - z0) * v)) + u * d * (2.4 * math.sin(min(1, (1 - v) * 1.35) * 1.9) if p[2] - z0 > 4 else 0)); M.cuad(h(pa, k / K), h(pb, k / K), h(pb, (k + 1) / K), h(pa, (k + 1) / K), "vidrio_bronce", n=u * d)
                with M.hasta(1): p = Q[j + 1]; [M.viga(h(p, k / K), h(p, (k + 1) / K), .16, .28, "hierro_negro", tuple(u * d), False) for k in range(K)] if p[2] - z0 > 1.5 else None
    return P
def opera(M):
    g, Zp = "granito_rosa", 8.6
    # podio con la escalinata al sur
    pl = [(-69.8, -63.0), (-56.0, -5.0), (-58.9, 10.3), (-54.5, 29.2), (-59.4, 30.2), (-55.5, 48.5), (-51.0, 50.0), (-38.6, 52.4), (-25.3, 52.4), (-19.3, 52.0), (-8.9, 49.5), (-1.0, 46.5), (2.0, 27.7), (-1.5, 27.2), (0, 12.8), (4.5, 11.8), (19.8, 31.6), (27.2, 30.7), (38.6, 27.7), (51.0, 20.3), (54.5, 16.3), (47.6, -12.4), (38.1, -25.3), (18.3, -107.6), (8.9, -105.6), (7.6, -108.4), (-76.1, -88.5)]
    M.losa(pl, -7, Zp, g, g); n = (22, 11, 4, 2)[M.q]; a, b, u = np.array((3.0, -127.9)), np.array((-80.7, -108.0)), np.array((.230, .973)) * 19.9
    for i in range(n): z = Zp * i / n; c = lambda q, k: tuple(q + u * k / n); M.cuad((*c(a, i), z), (*c(b, i), z), (*c(b, i), z + Zp / n), (*c(a, i), z + Zp / n), g, n=(-.23, -.973, 0)); M.cuad((*c(a, i), z + Zp / n), (*c(b, i), z + Zp / n), (*c(b, i + 1), z + Zp / n), (*c(a, i + 1), z + Zp / n), g, n=(0, 0, 1))
    for q, s in ((a, 1), (b, -1)): M.cuad((*q, 0), (*(q + u), 0), (*(q + u), Zp), (*q, 0), g, n=(.973 * s, -.23 * s, 0))
    with M.hasta(1):   # ventanas corridas del podio, que mira a la bahia
        for i in range(4, 21):
            p, q = np.array(pl[i]), np.array(pl[i + 1]); L = np.hypot(*(q - p))
            if L < 6: continue
            t = (q - p) / L; nn = np.array((-t[1], t[0])); [M.cuad((*(p + t * L * .06 + nn * .06), z0), (*(q - t * L * .06 + nn * .06), z0), (*(q - t * L * .06 + nn * .06), z1), (*(p + t * L * .06 + nn * .06), z1), "vidrio_bronce", n=(*nn, 0)) for z0, z1 in ((1.2, 2.9), (4.6, 6.4))]
    # sala de conciertos (oeste) y teatro (este): la misma familia de conchas, el teatro mas chico
    for o, rum, k, kw, alt in (((-30.0, -10.5), 2.2, 1.0, 1.0, (63, 51, 39, 44)), ((27.7, -11.1), 24.4, .83, .74, (51.5, 42.5, 32.5, 36.5))):
        T = lambda t, z: (t * k, z); bajo = Zp + (alt[0] - Zp) * .30
        concha(M, o, rum, T(18.4, alt[0]), T(-25.2, bajo), (0, 24.0 * kw, Zp)); concha(M, o, rum, T(36.2, alt[1]), T(6.0, bajo * 1.06), (20.8 * k, 25.0 * kw, Zp)); concha(M, o, rum, T(60.0, alt[2]), T(28.0, bajo * .92), (41.2 * k, 22.0 * kw, Zp)); concha(M, o, rum, T(-64.4, alt[3]), T(-25.2, bajo), (-46.0 * k, 21.0 * kw, Zp))
        # conchas laterales que cierran entre la principal y la del sur, y los flancos vidriados entre las del norte
        r = rum * RAD; W = lambda t, l, z: (o[0] + math.sin(r) * t * k + math.cos(r) * l * kw, o[1] + math.cos(r) * t * k - math.sin(r) * l * kw, z)
        for s in (-1, 1):
            nn = (math.cos(r) * s, -math.sin(r) * s, .8)
            for m in range(4):
                v0, v1 = m / 4, (m + 1) / 4; f = lambda v, t0, l0: W(t0 + (-25.2 - t0) * v, s * l0 * (1 - v ** 1.5), Zp + (bajo - Zp) * math.sin(v * math.pi / 2)); M.cuad(f(v0, 0, 24), f(v0, -46, 21), f(v1, -46, 21), f(v1, 0, 24), "azulejo_marfil", n=nn)
            for t0, l0, t1, l1, h in ((2, 23.5, 20.8, 24.6, .55), (22, 24.4, 41.2, 21.6, .55)): M.cuad(W(t0, s * l0, Zp), W(t1, s * l1, Zp), W(t1, s * l1 * .72, Zp + (alt[1] - Zp) * h * .7), W(t0, s * l0 * .72, Zp + (alt[1] - Zp) * h * .7), "vidrio_bronce", n=nn)
    # restaurante: dos pares chicos en la esquina del suroeste
    o = (-60.5, -91.0); concha(M, o, 13.8, (-13.0, 21.0), (1.0, Zp + 3.4), (-4.0, 9.4, Zp), 40); concha(M, o, 13.8, (14.2, 24.5), (-1.5, Zp + 3.4), (7.0, 10.4, Zp), 40)
    alumbra(M, [((-30 + x, y, Zp + .5), .75, 46) for x in (-34, 34) for y in (-60, -10, 40)] + [((28 + x, y, Zp + .5), .7, 40) for x in (-26, 28) for y in (-50, -8, 24)] + [((-28, 70, 6), .8, 60), ((38, 48, 6), .8, 50), ((-35, -110, 6), .7, 50)], .10)

# ================================================================= Catedral de San Basilio (Moscu): una torre con techo de tienda y ocho capillas, cada cupula distinta. +Y norte
def _bulbo(M, c, z, r, h, gajos, vueltas, cols, modo="espiral", oro=1.0):
    """Cupula acebollada con dibujo: espiral, gajos, zigzag o escamas. cols: los colores que se turnan."""
    k, n = (14, 9, 5, 3)[M.q], max(6, (gajos * 2, gajos, max(6, gajos // 2), 6)[M.q]); T = [(.50, 0), (.72, .05), (.92, .13), (1.03, .22), (1.05, .30), (.98, .40), (.84, .51), (.64, .62), (.43, .72), (.25, .81), (.13, .89), (.06, .95), (.03, 1.0)]; S = []
    for j in range(k + 1):
        t = j / k; i = min(len(T) - 2, max(0, next((q for q in range(len(T) - 1) if T[q + 1][1] >= t), len(T) - 2))); a, b = T[i], T[i + 1]; f = (t - a[1]) / (b[1] - a[1]); rr = r * (a[0] + (b[0] - a[0]) * f); gi = vueltas * TAU * t if modo == "espiral" else 0; S.append([])
        for m in range(n):
            g = TAU * m / n + gi; e = 1 + (.055 if M.q == 0 else 0) * (math.cos(gajos * TAU * m / n) if modo in ("espiral", "gajos") else math.cos(gajos * TAU * m / n) * math.cos(j * math.pi)); S[-1].append((c[0] + rr * e * math.cos(g), c[1] + rr * e * math.sin(g), z + h * t))
    p = max(1, n // gajos)
    def mat(i, j):
        if modo == "zigzag": return cols[(i + abs((j // p) % 4 - 2)) % len(cols)]
        if modo == "escamas": return cols[(i + j // p) % len(cols)]
        return cols[(j // p) % len(cols)]
    M.loft(S, cols[0], liso=40, mats=mat); e = r * .05; M.torno([(e, z + h * .985), (e * 2.4, z + h + e * 2), (e * 2.6, z + h + e * 4), (e, z + h + e * 7), (e * .7, z + h + e * 16), (0, z + h + e * 16.2)], "pan_de_oro", 8, c=(*c, 0)); zc = z + h + e * 11; w = e * 5
    with M.hasta(2): M.caja((c[0] - w, c[1] - e * .5, zc), (c[0] + w, c[1] + e * .5, zc + e), "pan_de_oro"); M.caja((c[0] - w * .55, c[1] - e * .5, zc + e * 2.6), (c[0] + w * .55, c[1] + e * .5, zc + e * 3.5), "pan_de_oro")
def basilio(M):
    l, b, som, v = "ladrillo_rojo", "cupula_blanca", "hierro_negro", "cupula_verde"
    def oct_(c, r, z0, z1, m=l, r1=None, giro_=22.5): M.torno([(r, z0), (r if r1 is None else r1, z1)], m, 8, c=(*c, 0), ang=(giro_, giro_ + 360), arista=10)
    def capilla(c, r, zs, zt, rt, zd, rb, hb, cols, gajos, vueltas, modo):
        """r, zs: torre octogonal; zt: donde terminan los arcos (kokoshniks); rt, zd: tambor; rb, hb: cupula."""
        oct_(c, r, -1, zs); a = r * math.cos(math.pi / 8); w = r * math.sin(math.pi / 8); R = lambda f: r + (rt - r) * f
        for i in range(8):
            with M.en((*c, 0), rz=45 * i):
                with M.hasta(2):
                    for x in (-w, ): M.caja((x - .26, a - .12, 5), (x + .26, a + .20, zs), b, "zZ")
                    M.caja((-w, a - .02, zs - .55), (w, a + .30, zs), b, "y"); M.caja((-w, a - .02, zs * .58), (w, a + .20, zs * .58 + .4), b, "y"); arco_plano(M, 0, w * .62, zs * .66, zs * .84, som, a + .05, 6)
                with M.hasta(1): archivolta(M, 0, zs * .84, w * .31, .24, .16, b, a, 6, baja=zs * .18); arco_plano(M, 0, w * .9, zs * .30, zs * .46, b, a + .04, 6); arco_plano(M, 0, w * .62, zs * .30, zs * .455, l, a + .07, 6)
                for f, k in ((0, 1.0), (.36, .8)):   # dos hileras de arcos en punta que se achican hacia el tambor
                    if f and M.q > 1: continue
                    y = R(f) * math.cos(math.pi / 8); wk = y * math.tan(math.pi / 8) * .96; z0 = zs + (zt - zs) * f
                    with M.en(rz=22.5 if f else 0): arco_plano(M, 0, wk * 2, z0 - .1, z0 + .15, l, y, 6, 1.15); archivolta(M, 0, z0 + .15, wk * .78, wk * .24, .22, b, y - .02, 6, 1.15) if M.q < 2 else None
                M.cuad((-w, a, zs), (w, a, zs), (rt * .38, rt * .92, zt), (-rt * .38, rt * .92, zt), v, n=(0, .6, 1))
        M.torno([(rt, zt - 1.2), (rt, zd - .5), (rt * 1.22, zd - .25), (rt * 1.22, zd), (rt * .9, zd + .05)], b, 16, c=(*c, 0), arista=30)
        with M.hasta(1):
            for i in range(8): g = TAU * (i + .5) / 8; q = (c[0] + math.cos(g) * rt * 1.01, c[1] + math.sin(g) * rt * 1.01); t = np.array((-math.sin(g), math.cos(g))) * rt * .16; M.cuad((q[0] - t[0], q[1] - t[1], zt + .3), (q[0] + t[0], q[1] + t[1], zt + .3), (q[0] + t[0], q[1] + t[1], zd - 1.0), (q[0] - t[0], q[1] - t[1], zd - 1.0), som, n=(math.cos(g), math.sin(g), 0))
        _bulbo(M, c, zd, rb, hb, gajos, vueltas, cols, modo)
    # planta baja: basamento con arcos y la galeria techada que rodea todo
    M.torno([(19.6, -3), (19.6, 5.4), (20.0, 5.6), (20.0, 6.0), (18.8, 6.1)], l, 8, ang=(22.5, 382.5), arista=10); M.torno([(18.8, 6.0), (18.8, 9.6), (19.6, 9.8), (15.0, 12.2), (0, 12.6)], [b, b, v, v], 8, ang=(22.5, 382.5), arista=10)
    for i in range(8):
        with M.en(rz=45 * i):
            a = 19.6 * math.cos(math.pi / 8); w = 19.6 * math.sin(math.pi / 8)
            with M.hasta(2):
                for k in range(4): x = -w + 2 * w * (k + .5) / 4; arco_plano(M, x, 2.3, 0, 3.0, som, a + .04, 6); archivolta(M, x, 3.0, 1.15, .32, .2, b, a, 6, baja=3.0)
            with M.hasta(1):
                for k in range(6): x = -w * .94 + 2 * w * .94 * (k + .5) / 6; arco_plano(M, x, 1.5, 6.9, 8.3, som, 18.8 * math.cos(math.pi / 8) + .04, 5); archivolta(M, x, 8.3, .75, .22, .15, l, 18.8 * math.cos(math.pi / 8), 5, baja=1.4)
    P = lambda az, r: (r * math.sin(az * RAD), r * math.cos(az * RAD)); bl, ve, ro, az, oc = "cupula_blanca", "cupula_verde", "cupula_roja", "cupula_azul", "cupula_ocre"
    capilla(P(64, 14.3), 4.9, 21.5, 27.0, 2.5, 31.6, 3.9, 8.6, (ve, oc), 12, .9, "espiral"); capilla(P(152, 14.3), 4.9, 21.0, 26.4, 2.5, 31.0, 3.8, 8.4, (bl, az), 10, 0, "zigzag"); capilla(P(241, 14.3), 4.9, 21.5, 27.0, 2.5, 31.6, 3.9, 8.6, (ro, ve), 12, 0, "escamas"); capilla(P(335, 14.3), 4.9, 21.0, 26.4, 2.5, 31.0, 3.8, 8.4, (az, bl), 14, .75, "espiral")
    capilla(P(19, 13.2), 3.4, 16.0, 20.2, 1.7, 23.6, 2.7, 6.0, (ro, bl), 10, .8, "espiral"); capilla(P(108, 13.2), 3.4, 16.0, 20.2, 1.7, 23.6, 2.7, 6.0, (oc, ve), 10, 0, "escamas"); capilla(P(197, 13.2), 3.4, 16.4, 20.6, 1.7, 24.0, 2.7, 6.0, (ve, ro), 12, 0, "gajos"); capilla(P(288, 13.2), 3.4, 16.4, 20.6, 1.7, 24.0, 2.7, 6.0, (az, oc), 10, 0, "zigzag")
    # torre central: octogono, hileras de arcos y la tienda de ladrillo con su cupulita dorada
    oct_((0, 0), 7.9, 10, 24.5); oct_((0, 0), 6.7, 24.5, 30.5); oct_((0, 0), 6.2, 33.0, 55.0, l, 1.35)
    for i in range(8):
        with M.en(rz=45 * i):
            for r, z0, z1 in ((7.9, 12, 24.5), (6.7, 24.5, 30.5)):
                a = r * math.cos(math.pi / 8); w = r * math.sin(math.pi / 8)
                with M.hasta(2): M.caja((-w - .3, a - .15, z0), (-w + .3, a + .22, z1), b, "zZ"); M.caja((-w, a - .02, z1 - .6), (w, a + .35, z1), b, "y"); arco_plano(M, 0, w * .6, z1 - 5.0, z1 - 2.6, som, a + .05, 6); archivolta(M, 0, z1 - 2.6, w * .30, .26, .18, b, a, 6, baja=2.4)
            for z0, r, g in ((24.6, 7.3, 0), (30.6, 6.3, 0), (31.8, 5.9, 22.5)):
                a = r * math.cos(math.pi / 8); w = a * math.tan(math.pi / 8) * .95
                if M.q < 3:
                    with M.en(rz=g): arco_plano(M, 0, w * 2, z0 - .1, z0 + .1, l, a, 6, 1.1); archivolta(M, 0, z0 + .1, w * .76, w * .24, .22, b, a - .02, 6, 1.1) if M.q < 2 else None
            with M.hasta(1): r0, r1 = 6.2 * math.sin(math.pi / 8), 1.35 * math.sin(math.pi / 8); M.viga((-r0, 6.2 * math.cos(math.pi / 8), 33.0), (-r1, 1.35 * math.cos(math.pi / 8), 55.0), .34, .34, b, (0, 1, 0), False); [M.viga((-6.2 * (1 - t) * .36, 5.75 * (1 - t) + .15, 33 + 22 * t), (6.2 * (1 - t) * .36, 5.75 * (1 - t) + .15, 33 + 22 * t), .24, .14, (ve, oc, bl)[k % 3], (0, 1, 0), False) for k, t in enumerate((.12, .22, .32, .42, .52, .62, .72))]
    M.torno([(6.7, 30.5), (6.2, 33.0)], v, 8, ang=(22.5, 382.5), arista=10); M.torno([(1.5, 54.8), (1.7, 55.2), (1.35, 55.5), (1.35, 57.6), (1.65, 57.9), (1.65, 58.2), (1.0, 58.3)], b, 12); _bulbo(M, (0, 0), 58.2, 1.9, 4.6, 10, 0, ("pan_de_oro",), "gajos")
    # campanario del sudeste
    c = (27.1, -3.3); oct_(c, 4.6, -2, 16.0); oct_(c, 4.9, 20.4, 21.2, b); oct_(c, 4.7, 21.2, 33.5, ve, .7)
    for i in range(8):
        with M.en((*c, 0), rz=45 * i): a = 4.6 * math.cos(math.pi / 8); w = 4.6 * math.sin(math.pi / 8); M.caja((-w - .5, a - .9, 16.0), (-w + .5, a + .05, 20.4), b, "zZ"); archivolta(M, 0, 18.6, w * .72, .4, .1, b, a - .2, 6) if M.q < 2 else None; arco_plano(M, 0, 1.7, 1, 4.5, som, a + .04, 5); M.caja((-w, a - .02, 15.2), (w, a + .3, 15.9), b, "y")
    M.cil((*c, 16), (*c, 20.4), 2.6, som, 8, tapas=""); M.torno([(.7, 33.3), (.8, 33.8), (.6, 34.0), (.6, 35.2), (.5, 35.3)], b, 10, c=(*c, 0)); _bulbo(M, c, 35.2, 1.1, 2.8, 8, 0, ("pan_de_oro",), "gajos")
    alumbra(M, [((26 * math.cos(g), 26 * math.sin(g), .5), .9, 40) for g in (TAU * i / 8 for i in range(8))] + [((13 * math.cos(g), 13 * math.sin(g), 13), .75, 26) for g in (TAU * (i + .5) / 8 for i in range(8))] + [((10 * math.cos(g), 10 * math.sin(g), 34), .5, 26) for g in (0, TAU / 4, TAU / 2, TAU * .75)], .06)

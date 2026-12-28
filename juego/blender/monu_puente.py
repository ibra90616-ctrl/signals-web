"""El Puente de la Torre (Londres). Esta la mitad norte: el motor la repite girada. X a lo ancho, +Y hacia la puerta, Z desde el nivel del agua.
La calzada la hace el juego (datos/mundo/puentes.json): aca van las torres, las pasarelas, las cadenas, las puertas y las hojas que se levantan."""
from monu_util import *

G, P_, SL, AZ, AF, BL, BF, ORO, VI = "granito_claro", "piedra_clara", "pizarra", "azul_puente", "azul_fino", "cupula_blanca", "blanco_fino", "pan_de_oro", "vidrio_edificio"
YT, YG, XC = 41.4, 138.0, 8.75; Xv, Yv, Zv = np.eye(3); OCT = (22.5, 382.5)
def _zc(y): return 9.0 - .4 * (y / YT) ** 2 if y < YT else 8.6 - 3.2 * (y - YT) / (YG - YT) if y < YG else 5.4 - .6 * min((y - YG) / 34, 1)   # la calzada

def _ventana(M, x, z0, z1, w, y, luces=1, k=1.15):
    """Ventana ojival: vidrio oscuro, jambas, vierteaguas y arco de piedra clara, maineles y travesano."""
    zi = z1 - w / 2 * k; arco_plano(M, x, w, z0, zi, VI, y + .04, 6, k)
    with M.hasta(1):
        for s in (-1, 1): c = x + s * (w / 2 + .12); M.caja((c - .12, y - .05, z0 - .1), (c + .12, y + .26, zi), P_, "yzZ")
        M.caja((x - w / 2 - .34, y - .05, z0 - .36), (x + w / 2 + .34, y + .38, z0 - .06), P_, "y"); archivolta(M, x, zi, w / 2, .28, .26, P_, y, 8, k)
    with M.hasta(0):
        for i in range(1, luces): a = x - w / 2 + w * i / luces; h = zi + w / 2 * k * math.sqrt(max(0, 1 - ((a - x) / (w / 2)) ** 2)); M.caja((a - .08, y, z0), (a + .08, y + .18, h - .02), P_, "yzZ")
        if z1 - z0 > 3.4: c = z0 + (zi - z0) * .52; M.caja((x - w / 2, y, c - .08), (x + w / 2, y + .16, c + .08), P_, "yxX")
def _pano(M, a, y, z0, z1, m=G): M.cuad((-a, y, z0), (a, y, z0), (a, y, z1), (-a, y, z1), m, n=(0, 1, 0))
def _aguja(M, x, y, r, z, h, tambor, oro=1.0):
    """Remate de un torreon: tambor con arqueria ciega, cornisa, chapitel de piedra y punta dorada."""
    t = z + 1.3 + tambor; M.torno([(r * .97, z), (r + .26, z + .5), (r + .26, z + .9), (r * .84, z + 1.3), (r * .82, t), (r * 1.02, t + .4), (r * 1.02, t + .75), (r * .78, t + 1.0), (r * .10, z + h), (0, z + h + .1)], P_, 8, OCT, 20, (x, y, 0)); M.torno([(0, z + h - .1), (.24 * oro, z + h + .3), (.08, z + h + .7), (.05, z + h + 2.0 * oro), (0, z + h + 2.1 * oro)], ORO, 6, c=(x, y, 0))
    with M.hasta(0):
        for i in range(8):
            with M.en((x, y, 0), rz=45 * i): arco_plano(M, 0, r * .36, z + 1.6, t - .55, VI, r * .83 * .924 + .03, 4, 1.2)
def _pinon(M, h, y, z0, z1, z2, yr):
    """Mansarda de piedra con su piñon: frente, costados y dos faldones de pizarra que mueren en el techo grande (yr(z) = donde esta)."""
    M.cuad((-h, y, z0), (h, y, z0), (h, y, z1), (-h, y, z1), P_, n=(0, 1, 0)); M.tri((-h, y, z1), (h, y, z1), (0, y, z2), P_, n=(0, 1, 0))
    for s in (-1, 1): M.cuad((s * h, y, z0), (s * h, y, z1), (s * h, yr(z1), z1), (s * h, yr(z0), z0), P_, n=(s, 0, 0)); M.cuad((s * h, y, z1), (0, y, z2), (0, yr(z2), z2), (s * h, yr(z1), z1), SL, n=(s * (z2 - z1), 0, h))
    with M.hasta(1):
        for s in (-1, 1): M.viga((s * (h + .12), y + .05, z1 - .1), (0, y + .05, z2 + .22), .42, .30, P_, (0, 1, 0)); M.torno([(.22, z1 - .6), (.22, z1 + .5), (.30, z1 + .6), (0, z1 + 1.9)], P_, 6, c=(s * (h + .1), y - .02, 0))
        M.torno([(.16, z2), (.24, z2 + .3), (0, z2 + 1.5)], ORO, 6, c=(0, y, 0))
    _ventana(M, 0, z0 + 1.7, z1 + .5, h * .95, y, 2)

def _torre(M):
    X, Y, R = 9.7, 5.2, 2.1; wx, wy = X + .45, Y + .45; zs = (20.8, 30.4, 38.8, 46.7); zr0, zr1 = 47.6, 61.8
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * X, sy * Y, 0); M.torno([(R + .25, 5), (R + .25, 9.6), (R, 10.0), (R * .96, 47.2)], G, 8, OCT, 20, c); _aguja(M, c[0], c[1], R * .97, 47.0, 14.2, 3.6)
            with M.hasta(1):
                for z in zs: M.torno([(R * .97, z - .36), (R + .24, z - .14), (R + .24, z + .14), (R * .96, z + .36)], P_, 8, OCT, 20, c)
            with M.hasta(0):
                for z in (12.2, 24.4, 33.4, 41.6):
                    for r in ((0 if sy > 0 else 180), (-90 if sx > 0 else 90)):
                        with M.en(c, rz=r): arco_plano(M, 0, .42, z, z + 2.1, VI, R * .924 + .03, 4, 1.3); M.caja((-.42, R * .92 - .1, z - .3), (.42, R * .92 + .16, z - .08), P_, "y")
    for g in range(4):
        ca = g % 2 == 0; a, b = (X - 1.2, wy) if ca else (Y - 1.2, wx)   # ca: las caras por donde pasa la calle
        with M.en(rz=90 * g):
            if ca:
                vano(M, -a, a, 5, zs[0], 0, 15.0, 13.6, G, 16, y=b, prof=b, mi=P_, k=.62); archivolta(M, 0, 13.6, 7.5, .62, .34, P_, b, 16, .62, 5.0); _pano(M, a, b, zs[0], 47.2)
                with M.hasta(1):
                    archivolta(M, 0, 13.6, 8.12, .30, .52, P_, b, 16, .62)
                    for s in (-1, 1): M.cil((s * 6.9, b - .02, 18.7), (s * 6.9, b + .22, 18.7), .95, P_, 12, tapas="1"); M.cil((s * 6.9, b + .2, 18.7), (s * 6.9, b + .34, 18.7), .6, AZ, 10, tapas="1")
                _ventana(M, 0, 22.7, 29.4, 4.8, b, 4)
                for s in (-1, 1): _ventana(M, s * 5.4, 23.0, 28.6, 1.9, b, 2)
                with M.hasta(1):   # balcon corrido sobre la calle
                    M.caja((-3.6, b, 21.5), (3.6, b + 1.25, 21.95), P_, "y"); M.caja((-3.6, b + 1.05, 21.95), (3.6, b + 1.25, 22.95), P_, "z")
                    for s in (-1, 1): M.caja((s * 3.5 - .1, b, 21.95), (s * 3.5 + .1, b + 1.1, 22.95), P_, "yz")
                    for x in (-3.0, -1.0, 1.0, 3.0): M.cuad((x - .2, b, 20.4), (x + .2, b, 20.4), (x + .2, b + 1.1, 21.5), (x - .2, b + 1.1, 21.5), P_, n=(0, .7, -.7)); [M.tri((x + s * .2, b, 20.4), (x + s * .2, b, 21.5), (x + s * .2, b + 1.1, 21.5), P_, n=(s, 0, 0)) for s in (-1, 1)]
                for x in (-5.1, 0, 5.1): _ventana(M, x, 32.0, 37.5, 2.4, b, 2)
                for x in (-5.6, -2.8, 0, 2.8, 5.6): _ventana(M, x, 40.6, 45.2, 1.35, b)
                _pinon(M, 3.0, b - .2, 47.0, 52.4, 57.6, lambda z: 4.7 - 4.35 * (max(z, zr0) - zr0) / (zr1 - zr0))
            else:
                _pano(M, a, b, 5, 47.2); _ventana(M, 0, 11.2, 17.4, 2.8, b, 2); _ventana(M, 0, 22.7, 29.4, 3.6, b, 3)
                for s in (-1, 1): _ventana(M, s * 1.75, 32.0, 37.5, 1.7, b, 1); _ventana(M, s * 1.9, 40.6, 45.2, 1.25, b)
                _pinon(M, 2.1, b - .2, 47.0, 51.4, 55.8, lambda z: 9.2 - 4.8 * (max(z, zr0) - zr0) / (zr1 - zr0))
            for z in zs[:3]: M.viga((-a, b + .1, z), (a, b + .1, z), .38, .52, P_)
            M.viga((-a, b + .18, zs[3]), (a, b + .18, zs[3]), .62, .7, P_); M.caja((-a, b - .28, 47.0), (a, b + .16, 48.0), P_, "z")
            with M.hasta(0):
                n = 9 if ca else 4
                for i in range(n):
                    x = -a + 2 * a * (i + .5) / n
                    if abs(x) > (3.3 if ca else 2.4): M.caja((x - .42, b - .28, 48.0), (x + .42, b + .16, 48.75), P_, "z")
                for i in range(int(2 * a / .9)): x = -a + 2 * a * (i + .5) / int(2 * a / .9); M.caja((x - .17, b + .1, 45.95), (x + .17, b + .42, 46.4), P_, "yZ")
    # techo de pizarra, muy empinado, con cresteria dorada
    B = [(-X + .5, -Y + .5), (X - .5, -Y + .5), (X - .5, Y - .5), (-X + .5, Y - .5)]; T = [(-4.4, -.35), (4.4, -.35), (4.4, .35), (-4.4, .35)]
    for i in range(4): j = (i + 1) % 4; M.cuad((*B[i], zr0), (*B[j], zr0), (*T[j], zr1), (*T[i], zr1), SL)
    M._poli(T, zr1, 1, SL); techo(M, X, Y, zr0 - .3, SL)
    with M.hasta(1): M.viga((-4.4, 0, zr1 + .3), (4.4, 0, zr1 + .3), .16, .7, ORO)
    for s in (-1, 1): M.torno([(.5, zr1 - .3), (.42, zr1 + .5), (.14, zr1 + 1.0), (.26, zr1 + 1.6), (.09, zr1 + 1.9), (0, zr1 + 4.2)], ORO, 6, c=(s * 4.4, 0, 0))

def _pila(M):
    """La pila: proa y popa en punta, cornisa, y las casillas de maniobra."""
    q = lambda k: [(-28.6 * k, 0), (-19 * k, -10.6 * k), (19 * k, -10.6 * k), (28.6 * k, 0), (19 * k, 10.6 * k), (-19 * k, 10.6 * k)]
    M.losa(q(1), -8, 6.2, G, tapas=""); M.losa(q(1.025), 6.2, 7.25, P_, "piedra_piso", tapas="+-")
    with M.hasta(1):
        M.losa(q(1.03), .2, .9, P_, tapas="+-")
        p = q(.995)
        for i in range(6): j = (i + 1) % 6; a, b = np.array(p[i] + (7.75,)), np.array(p[j] + (7.75,)); M.viga(tuple(a), tuple(b), .34, 1.0, P_)
    for s in (-1, 1):
        for t in (-1, 1):
            with M.en((s * 14.6, t * 5.4, 0)): M.caja((-1.7, -1.7, 7.2), (1.7, 1.7, 10.4), G, "zZ"); cornisa(M, 1.7, 1.7, [(0, 10.1), (.3, 10.3), (.3, 10.6), (0, 10.7)], P_); [M.tri((-1.9 * c - 1.9 * -s_, -1.9 * s_ + 1.9 * -c, 10.65), (1.9 * c - 1.9 * -s_, 1.9 * s_ + 1.9 * -c, 10.65), (0, 0, 13.4), SL) for c, s_ in ((1, 0), (0, 1), (-1, 0), (0, -1))]; giros4(M, lambda: arco_plano(M, 0, 1.3, 8.2, 9.3, VI, 1.73, 4, .5))

def _pasarelas(M):
    y1 = YT - 5.6; z0, z1 = 40.4, 45.7; w = 1.85; n = (14, 14, 7, 1)[M.q]
    for sx in (-1, 1):
        x = sx * 7.0; M.caja((x - w, 0, z0 - .3), (x + w, y1, z0 + .1), AZ, "yY"); M.cuad((x - w - .3, 0, z1 + .2), (x - w - .3, y1, z1 + .2), (x, y1, z1 + .85), (x, 0, z1 + .85), SL, n=(-.3, 0, 1)); M.cuad((x + w + .3, 0, z1 + .2), (x + w + .3, y1, z1 + .2), (x, y1, z1 + .85), (x, 0, z1 + .85), SL, n=(.3, 0, 1))
        L, B = [], []; H = []
        for s in (-1, 1):
            xs = x + s * w; N = (s, 0, 0); g = xs - s * .16; M.cuad((g, 0, z0), (g, y1, z0), (g, y1, z1), (g, 0, z1), VI if M.q < 3 else AZ, n=N); H += [((xs, 0, z0), (xs, y1, z0), .44, .62, Zv), ((xs, 0, z1), (xs, y1, z1), .44, .62, Zv)]; e = xs + s * .10
            if M.q > 2: continue
            for i in range(n):
                a, b = y1 * i / n, y1 * (i + 1) / n; L += [((e, a, z0 + .3), (e, b, z1 - .3), .34 * (1.3 if M.q > 1 else 1), N), ((e, b, z0 + .3), (e, a, z1 - .3), .34 * (1.3 if M.q > 1 else 1), N)]; B.append(((e + s * .06, a, z0), (e + s * .06, a, z1), .36, N))
            # mensula en arco que la sostiene cerca de la torre
            K = 6; f = lambda i: (y1 - 10.5 * i / K, z0 - .3 - 5.6 * (1 - i / K) ** 2.1)
            for i in range(K):
                (ya, za), (yb, zb) = f(i), f(i + 1); H.append(((xs, ya, za), (xs, yb, zb), .40, .46, Zv))
                if M.q < 2 and i < K - 1: L += [((xs, ya, za), (xs, yb, z0 - .3), .26, N)]; B.append(((xs, yb, zb), (xs, yb, z0 - .3), .26, N))
        haces(M, H, AZ); cintas(M, L, AF); cintas(M, B, BF)
        with M.hasta(1): M.caja((x - w - .24, 0, z0 + .5), (x + w + .24, .85, z1 - .5), BL, "y"); M.caja((x - w - .34, 0, z0 + 1.5), (x + w + .34, .5, z1 - 1.3), "cupula_roja", "y")   # el escudo del medio

def _eslabon(M, x, A, B, s0, s1, n):
    """Una cadena rigida: dos cordones curvos que se juntan en los pernos, con montantes y diagonales; de cada montante baja una varilla a la calzada."""
    n = (n, n, n // 2, max(2, n // 3))[M.q]; p = lambda i, s: np.array((x, A[0] + (B[0] - A[0]) * i / n, A[1] + (B[1] - A[1]) * i / n - 4 * s * (i / n) * (1 - i / n))); H, L, V = [], [], []; k = (1, 1, 1.3, 1.7)[M.q]
    for i in range(n):
        a, b, c, d = p(i, s0), p(i + 1, s0), p(i, s1), p(i + 1, s1); H += [(a, b, .52 * k, .60 * k, Zv), (c, d, .52 * k, .60 * k, Zv)]
        if M.q > 2: continue
        for e in ((-.2, .2) if M.q == 0 else (0,)):
            o = np.array((e, 0, 0))
            if i: V.append((a + o, c + o, .34 * k, Xv))
            if 0 < i < n - 1: L.append(((a if i % 2 else c) + o, (d if i % 2 else b) + o, .30 * k, Xv))
            elif M.q == 0: L.append((a + o, d + o, .30, Xv))
    haces(M, H, AZ); cintas(M, L, AF); cintas(M, V, BF)
    if M.q < 3:
        for i in range(1, n): c = p(i, s1); z = _zc(c[1]) - .4; c[2] - z > .8 and (M.barra(tuple(c), (x, c[1], z), .075, BL, 5) if M.q < 2 else M.cuad((x - .1, c[1], z), (x + .1, c[1], z), (x + .1, c[1], c[2]), (x - .1, c[1], c[2]), BF))
def _cadenas(M):
    A, B, C_ = (YT + 5.4, 38.4), (104.5, 12.6), (YG - 3.0, 19.0)
    for s in (-1, 1):
        x = s * XC; _eslabon(M, x, A, B, 2.3, 7.4, 14); _eslabon(M, x, B, C_, .7, 3.0, 7); haces(M, [((x, YG + 3.0, 18.6), (x, YG + 31, 3.6), .52, .95, Zv)], AZ)
        for y, z in (A, B, C_): M.cil((x - .42, y, z), (x + .42, y, z), .78, BL, 12)
        z = _zc(B[0]) - .2; M.viga((x, B[0], z), (x, B[0], B[1]), .5, .7, AZ, (0, 1, 0))

def _hojas(M):
    """Las hojas que se levantan: vigas en arco debajo de la calzada."""
    y1 = YT - 10.6; n = (12, 10, 5, 2)[M.q]; zt = lambda y: _zc(y) - .1; zb = lambda y: _zc(y) - 1.45 - 3.9 * (y / y1) ** 1.9
    for x, w in ((XC - .2, .3), (-XC + .2, .3)) + (((3.0, .2), (-3.0, .2)) if M.q < 2 else ()):
        for i in range(n):
            a, b = y1 * i / n, y1 * (i + 1) / n
            for s in (-1, 1): M.cuad((x + s * w / 2, a, zb(a)), (x + s * w / 2, b, zb(b)), (x + s * w / 2, b, zt(b)), (x + s * w / 2, a, zt(a)), AZ, n=(s, 0, 0))
            M.cuad((x - .4, a, zb(a) - .06), (x + .4, a, zb(a) - .06), (x + .4, b, zb(b) - .06), (x - .4, b, zb(b) - .06), AZ, n=(0, 0, -1))
            if M.q < 2 and abs(x) > 5: s = 1 if x > 0 else -1; M.caja((x + s * w / 2 - .02, a + .05, zb(a)), (x + s * w / 2 + .14, a + .35, zt(a) - .1), BL, "zZ") if s > 0 else M.caja((x - w / 2 - .14, a + .05, zb(a)), (x - w / 2 + .02, a + .35, zt(a) - .1), BL, "zZ")
    with M.hasta(1): haces(M, [((-XC, y1 * i / 8, _zc(y1 * i / 8) - 1.6), (XC, y1 * i / 8, _zc(y1 * i / 8) - 1.6), .3, .6, Zv) for i in range(1, 9)], AZ)

def _puerta(M):
    """La puerta de la orilla: arco, cuatro torreones chicos y techo de pizarra."""
    X, Y, R = 10.3, 2.8, 1.35; wx, wy = X + .5, Y + .5; M.losa([(-15, -5.2), (15, -5.2), (15, 5.2), (-15, 5.2)], -8, 4.0, G, "piedra_piso", tapas="+")
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * X, sy * Y, 0); M.torno([(R + .2, 2), (R + .2, 6.4), (R, 6.7), (R * .97, 22.6)], G, 8, OCT, 20, c); _aguja(M, c[0], c[1], R * .97, 22.4, 7.6, 1.6, .7)
            with M.hasta(1):
                for z in (16.2, 22.0): M.torno([(R * .97, z - .3), (R + .2, z - .12), (R + .2, z + .12), (R * .97, z + .3)], P_, 8, OCT, 20, c)
    for g in range(4):
        ca = g % 2 == 0; a, b = (X - .8, wy) if ca else (Y - .7, wx)
        with M.en(rz=90 * g):
            if ca:
                vano(M, -a, a, 2, 16.2, 0, 15.0, 9.7, G, 14, y=b, prof=b, mi=P_, k=.62); archivolta(M, 0, 9.7, 7.5, .55, .3, P_, b, 14, .62, 4.0); _pano(M, a, b, 16.2, 22.6)
                for x in (-6.6, -3.9, 3.9, 6.6): _ventana(M, x, 17.5, 21.0, 1.4, b)
                _ventana(M, 0, 17.4, 21.2, 2.4, b, 2); _pinon(M, 2.3, b - .15, 22.4, 24.6, 28.2, lambda z: 2.3 - 2.2 * (max(z, 22.7) - 22.7) / 7.1)
            else: _pano(M, a, b, 2, 22.6); _ventana(M, 0, 8.6, 12.4, 1.8, b, 2); _ventana(M, 0, 17.4, 21.2, 1.8, b, 2)
            for z in (16.2,): M.viga((-a, b + .08, z), (a, b + .08, z), .34, .46, P_)
            M.viga((-a, b + .14, 22.0), (a, b + .14, 22.0), .5, .6, P_); M.caja((-a, b - .25, 22.3), (a, b + .12, 23.1), P_, "z")
    B = [(-X + .4, -Y + .4), (X - .4, -Y + .4), (X - .4, Y - .4), (-X + .4, Y - .4)]; T = [(-6.0, -.15), (6.0, -.15), (6.0, .15), (-6.0, .15)]
    for i in range(4): j = (i + 1) % 4; M.cuad((*B[i], 22.7), (*B[j], 22.7), (*T[j], 29.8), (*T[i], 29.8), SL)
    M._poli(T, 29.8, 1, SL); techo(M, X, Y, 22.5, SL)
    with M.hasta(1): M.viga((-6.0, 0, 30.0), (6.0, 0, 30.0), .12, .5, ORO)
    for s in (-1, 1): M.torno([(.3, 29.6), (.1, 30.4), (.2, 30.8), (0, 32.4)], ORO, 6, c=(s * 6.0, 0, 0))

def puente_torre(M):
    with M.en((0, YT, 0)): _pila(M); _torre(M)
    with M.en((0, YG, 0)): _puerta(M)
    _pasarelas(M); _cadenas(M); _hojas(M)
    alumbra(M, [((s * 27, YT, 8), .95, 26) for s in (-1, 1)] + [((s * 9, YT + t * 19, 8), .8, 24) for s in (-1, 1) for t in (-1, 1)] + [((0, YT + t * 9, 6), .6, 12) for t in (-1, 1)] + [((s * 9, YG + t * 14, 6), .8, 18) for s in (-1, 1) for t in (-1, 1)] + [((s * 22, YG, 6), .7, 18) for s in (-1, 1)] + [((s * 11, y, z), .8, 14) for s in (-1, 1) for y, z in ((60, 14), (82, 10), (104, 7), (122, 9), (6, 34), (24, 34))] + [((0, y, 1), .7, 14) for y in (4, 18)], .05)
def puente_cuerpos():
    o = [[-8, 7.0, -29, 41.4, -19, 30.8, 19, 30.8, 29, 41.4, 19, 52, -19, 52], [14, 47, -10.2, 35.7, 10.2, 47.1], [47, 62, -7, 38.2, 7, 44.6], [11, 30, -10.8, 134.7, 10.8, 141.3], [-8, 3.9, -15, 132.8, 15, 143.2]]
    for s in (-1, 1): o += [[7.0, 14, *sorted((s * 7.6, s * 11.9))[:1], 34.2, *sorted((s * 7.6, s * 11.9))[1:], 48.6], [3.9, 11, *sorted((s * 7.6, s * 11.9))[:1], 133.6, *sorted((s * 7.6, s * 11.9))[1:], 142.4], [40, 46.5, *sorted((s * 5.1, s * 8.9))[:1], 0, *sorted((s * 5.1, s * 8.9))[1:], 35.8]]
    return o

"""Catedrales de El Salvador: Santa Ana (neogotica, 1906-1959, torres de 39 m) y la Metropolitana de San Salvador (consagrada en 1999)."""
from monu_util import *

CR, BL, SOM, VID, MAD = "revoque_crema", "revoque_blanco", "hierro_negro", "vitral", "madera_vieja"

# ================================================================= arcos en punta: dos arcos de circulo de radio e * ancho
def oj(w, e=1.0, n=6, d=0.0):
    """Contorno del arco, de un arranque al otro pasando por el vertice, corrido d hacia afuera (centrado en x = 0, arranca en z = 0)."""
    r = e * w; cx = r - w / 2; R = r + d; t = math.acos(max(-1.0, -cx / R)); L = [(cx + R * math.cos(a), R * math.sin(a)) for a in (math.pi - (math.pi - t) * i / n for i in range(n + 1))]; L[-1] = (0.0, L[-1][1]); return L + [(-x, z) for x, z in L[-2::-1]]
def alto_oj(w, e=1.0): return oj(w, e, 2)[2][1]
def _n(M, n): return max(1, (n, n * 2 // 3, n // 3, 1)[min(M.q, 3)])
def muro_oj(M, xa, xb, z0, z1, cx, w, zi, m, e=1.0, n=6, y=0.0, prof=0.0, mi=None, d=None):
    """Pared en el plano y (mira a +Y) con un hueco en punta de ancho w centrado en cx, desde d hasta el arranque zi. prof: derrame hacia atras."""
    if not M.on: return
    A = [(cx + x, zi + z) for x, z in oj(w, e, _n(M, n))]; d = z0 if d is None else d; Y = (0, 1, 0); f = lambda p, k=0.0: (p[0], y - k, p[1]); a, b = cx - w / 2, cx + w / 2
    if a > xa + 1e-6: M.cuad(f((xa, z0)), f((a, z0)), f((a, z1)), f((xa, z1)), m, n=Y)
    if b < xb - 1e-6: M.cuad(f((b, z0)), f((xb, z0)), f((xb, z1)), f((b, z1)), m, n=Y)
    for p, q in zip(A[:-1], A[1:]): M.cuad(f(p), f(q), f((q[0], z1)), f((p[0], z1)), m, n=Y)
    if d > z0 + 1e-6: M.cuad(f((a, z0)), f((b, z0)), f((b, d)), f((a, d)), m, n=Y)
    if prof: derrame(M, A, d, y, prof, mi or m)
def derrame(M, A, d, y, prof, m, piso=True):
    """Los costados del hueco: del plano y hacia atras. piso: tambien el de abajo."""
    P = [(A[0][0], d)] + A + [(A[-1][0], d)]; c = ((A[0][0] + A[-1][0]) / 2, A[0][1])
    for p, q in zip(P[:-1], P[1:]): g = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2); M.cuad((p[0], y, p[1]), (q[0], y, q[1]), (q[0], y - prof, q[1]), (p[0], y - prof, p[1]), m, n=(c[0] - g[0], 0, min(0.0, c[1] - g[1])))
    if piso and abs(d) > 1e-3: M.cuad((P[0][0], y, d), (P[-1][0], y, d), (P[-1][0], y - prof, d), (P[0][0], y - prof, d), m, n=(0, 0, 1))
def lleno_oj(M, cx, w, z0, zi, m, y=0.0, e=1.0, n=6):
    if not M.on: return
    A = [(cx + x, y, zi + z) for x, z in oj(w, e, _n(M, n))]; Y = (0, 1, 0); M.cuad((cx - w / 2, y, z0), (cx + w / 2, y, z0), A[-1], A[0], m, n=Y)
    for i in range(1, len(A) - 1): M.tri(A[0], A[i], A[i + 1], m, n=Y)
def aro_oj(M, cx, w, zi, ancho, sal, m, y=0.0, e=1.0, n=6, baja=0.0, dentro=True):
    """Moldura que sigue el arco por afuera, y baja recta por los costados."""
    if not M.on: return
    n = _n(M, n); A = [(cx + x, zi + z) for x, z in oj(w, e, n)]; B = [(cx + x, zi + z) for x, z in oj(w, e, n, ancho)]
    if baja: A = [(A[0][0], zi - baja)] + A + [(A[-1][0], zi - baja)]; B = [(B[0][0], zi - baja)] + B + [(B[-1][0], zi - baja)]
    c = (cx, zi - baja * .3)
    for a, b, p, q in zip(A[:-1], A[1:], B[:-1], B[1:]):
        N = np.array(((p[0] + q[0]) / 2 - c[0], 0, max((p[1] + q[1]) / 2 - c[1], 0) if p[1] != q[1] or p[0] != q[0] else 0)); M.cuad((a[0], y + sal, a[1]), (b[0], y + sal, b[1]), (q[0], y + sal, q[1]), (p[0], y + sal, p[1]), m, n=(0, 1, 0)); M.cuad((p[0], y, p[1]), (q[0], y, q[1]), (q[0], y + sal, q[1]), (p[0], y + sal, p[1]), m, n=N)
        if dentro: M.cuad((a[0], y, a[1]), (b[0], y, b[1]), (b[0], y + sal, b[1]), (a[0], y + sal, a[1]), m, n=-N)
def ventana(M, cx, w, z0, zi, y, prof, e=1.0, partes=2, m=BL, vid=VID, n=6):
    """Vidrio al fondo del hueco, con parteluz, arquitos y un circulo arriba."""
    lleno_oj(M, cx, w, z0, zi, vid, y - prof + .02, e, n); g = max(.05, w * .035); yy = y - prof + .02
    with M.hasta(1):
        s = w / partes; h = alto_oj(w, e)
        for i in range(1, partes): x = cx - w / 2 + s * i; M.caja((x - g, yy, z0), (x + g, yy + .14, zi), m, "yzZ")
        for i in range(partes): aro_oj(M, cx - w / 2 + s * (i + .5), s - 2 * g, zi - s * .15, g * 1.4, .13, m, yy, 1.0, 3, dentro=False)
        if partes > 1: r = min(w * .17, h * .24); M.torno([(r - g, 0), (r - g, .13), (r + g * .6, .13), (r + g * .6, 0)], m, 14, arista=20, c=(cx, yy, zi + h * .60), eje=(0, 1, 0))
        with M.hasta(0):
            for k in range(1, int((zi - z0) / 1.15) + 1): z = z0 + 1.15 * k; M.caja((cx - w / 2, yy, z - .03), (cx + w / 2, yy + .05, z + .03), SOM, "yxX")
def persianas(M, cx, w, z0, zi, y, e=1.0, m=MAD, n=5):
    """Celosia de campanario: tablas inclinadas en la mitad de abajo; atras, sombra."""
    lleno_oj(M, cx, w, z0, zi, SOM, y - .55, e, n)
    with M.hasta(1):
        k = max(3, int((zi - z0) * .62 / (.34 if M.q == 0 else .62))); dz = (zi - z0) * .62 / k
        for i in range(k): z = z0 + dz * i; M.cuad((cx - w / 2, y - .12, z), (cx + w / 2, y - .12, z), (cx + w / 2, y - .42, z + dz * .92), (cx - w / 2, y - .42, z + dz * .92), m, n=(0, 1, 1))
def ganchos(M, p0, p1, m, r=.13, paso=.8):
    """Hojitas (crochets) a lo largo de un borde inclinado."""
    if M.q > 0: return
    p0, p1 = np.array(p0, float), np.array(p1, float); k = max(1, int(np.linalg.norm(p1 - p0) / paso))
    for i in range(k): c = p0 + (p1 - p0) * ((i + .6) / k); M.esfera(tuple(c), r, m, 5, esc=(1, 1, 1.15))
def remate(M, x, y, z, a, m):
    """Florcita de la punta: tallo, cruz de hojas y boton."""
    with M.hasta(1):
        M.torno([(a * .28, z), (a * .22, z + a * 1.1), (a * .62, z + a * 1.35), (a * .20, z + a * 1.6), (a * .34, z + a * 1.9), (0, z + a * 2.3)], m, 6, c=(x, y, 0), arista=30)
        with M.hasta(0):
            for u, v in ((1, 0), (0, 1)): M.caja((x - a * (.68 * u + .16), y - a * (.68 * v + .16), z + a * 1.22), (x + a * (.68 * u + .16), y + a * (.68 * v + .16), z + a * 1.48), m, "")
def pinaculo(M, x, y, z, a, h, m=BL):
    """Fuste cuadrado de lado a con frontoncitos, y aguja de cuatro caras con ganchos."""
    if not M.on: return
    f = z + h * .36; b = a / 2; M.caja((x - b, y - b, z), (x + b, y + b, f), m, "z", ch=0); t = z + h - a * .8; q = b * .92
    E = [(x - q, y - q), (x + q, y - q), (x + q, y + q), (x - q, y + q)]; e = .06 * a
    for i in range(4): p, r = E[i], E[(i + 1) % 4]; M.cuad((*p, f), (*r, f), (x + (r[0] - x) * e / q, y + (r[1] - y) * e / q, t), (x + (p[0] - x) * e / q, y + (p[1] - y) * e / q, t), m, n=((p[0] + r[0]) / 2 - x, (p[1] + r[1]) / 2 - y, .1))
    with M.hasta(1):
        for u, v in ((1, 0), (0, 1), (-1, 0), (0, -1)): s = (-v * b * 1.12, u * b * 1.12); o = (x + u * b * 1.10, y + v * b * 1.10); M.tri((o[0] - s[0], o[1] - s[1], f - a * .15), (o[0] + s[0], o[1] + s[1], f - a * .15), (o[0], o[1], f + a * 1.05), m, n=(u, v, 0)); M.cuad((o[0] - s[0], o[1] - s[1], f - a * .15), (o[0], o[1], f + a * 1.05), (x, y, f + a * 1.05), (x + (u * .2 - s[0]) * .7, y + (v * .2 - s[1]) * .7, f), m, n=(-s[0], -s[1], .8)); M.cuad((o[0] + s[0], o[1] + s[1], f - a * .15), (o[0], o[1], f + a * 1.05), (x, y, f + a * 1.05), (x + (u * .2 + s[0]) * .7, y + (v * .2 + s[1]) * .7, f), m, n=(s[0], s[1], .8))
        for i in range(4): ganchos(M, (*E[i], f + a * .2), (x, y, t), m, a * .13, a * .95)
    remate(M, x, y, t - a * .1, a * .42, m)
def baranda(M, x0, x1, y, z, h, m=BL, paso=.62):
    """Antepecho calado a lo largo de X: zocalo, pasamanos y arquitos en punta. De lejos, liso."""
    if not M.on: return
    if M.q > 1: M.caja((x0, y - .12, z), (x1, y + .12, z + h * .8), m, "z"); return
    M.caja((x0, y - .16, z), (x1, y + .16, z + h * .16), m, "z"); M.caja((x0, y - .18, z + h * .84), (x1, y + .18, z + h), m, "")
    k = max(1, int(round((x1 - x0) / (paso * (1 if M.q == 0 else 1.6))))); s = (x1 - x0) / k
    for i in range(k + 1): x = x0 + s * i; M.caja((x - .07, y - .10, z + h * .16), (x + .07, y + .10, z + h * .84), m, "zZ")
    with M.hasta(0):
        for i in range(k):
            x = x0 + s * (i + .5); w = s - .14; A = [(x + a, z + h * .52 + b) for a, b in oj(w, .8, 3)]
            for sg in (1, -1):
                for p, q in zip(A[:-1], A[1:]): M.cuad((p[0], y + .08 * sg, p[1]), (q[0], y + .08 * sg, q[1]), (q[0], y + .08 * sg, z + h * .84), (p[0], y + .08 * sg, z + h * .84), m, n=(0, sg, 0))
def gablete(M, cx, w, z0, zp, y, m=BL, sal=.32, arco=None, gan=True):
    """Fronton agudo de base w (en z0) y punta zp, salido de la pared. arco = (ancho, arranque, e): el hueco del arco que enmarca."""
    if not M.on: return
    T = [(cx - w / 2, y + sal, z0), (cx + w / 2, y + sal, z0), (cx, y + sal, zp)]
    if arco:
        aw, zi, e = arco; A = [(cx + x, y + sal, zi + z) for x, z in oj(aw, e, _n(M, 6))]; k = len(A) // 2; I, D = A[:k + 1], A[k:]
        M.poli3([T[2]] + I[::-1] + ([(I[0][0], y + sal, z0)] if zi > z0 else []) + [T[0]], m); M.poli3([T[1]] + ([(D[-1][0], y + sal, z0)] if zi > z0 else []) + D[::-1] + [T[2]], m)
        derrame(M, [(p[0], p[2]) for p in A], z0, y + sal, sal, m, False)
    else: M.tri(*T, m, n=(0, 1, 0))
    for s in (-1, 1):
        a, b = np.array((cx + s * w / 2, y, z0)), np.array((cx, y, zp)); N = (s * (zp - z0), 0, w / 2); q = lambda v, k: (v[0], v[1] + k, v[2]); M.cuad(q(a, 0), q(b, 0), q(b, sal), q(a, sal), m, n=N)
        with M.hasta(1): u = np.array(N, float); u /= np.linalg.norm(u); g = .11; c0, c1 = a + u * g + (0, sal * .62, 0), b + u * g + (0, sal * .62, 0); M.extru([(-g, -(sal * .45 + .08)), (g, -(sal * .45 + .08)), (g, sal * .45 + .08), (-g, sal * .45 + .08)], tuple(c0), tuple(c1), m, (0, 1, 0), False)
        if gan: ganchos(M, tuple(a + np.array((s * .28, sal * .7, .2))), tuple(b + np.array((s * .25, sal * .7, 0))), m, .15, .85)
    remate(M, cx, y + sal * .6, zp - .1, .5, m)
def rosa(M, cx, cz, R, y, m=BL, petalos=12):
    """Roseton: aros, rayos, petalos y vidrio."""
    if not M.on: return
    E = (0, 1, 0); c = (cx, y, cz); k = 40 if M.q == 0 else 24; M.torno([(R, .02), (0, .02)], VID, k if M.q < 2 else 12, c=c, eje=E); M.torno([(R * .90, .02), (R * .90, .22), (R * 1.02, .34), (R * 1.13, .34), (R * 1.13, 0)], m, k if M.q < 2 else 12, arista=25, c=c, eje=E)
    with M.hasta(1):
        M.torno([(R * .15, .02), (R * .15, .20), (R * .24, .20), (R * .24, .02)], m, 16, arista=25, c=c, eje=E)
        for i in range(petalos):
            a = TAU * i / petalos; u = (math.sin(a), math.cos(a)); g = R * .028; v = (u[1] * g, -u[0] * g); r0, r1 = R * .22, R * .68; P = [(cx + u[0] * r + v[0] * s, cz + u[1] * r + v[1] * s) for r, s in ((r0, -1), (r0, 1), (r1, 1), (r1, -1))]; M.cuad(*[(p[0], y + .17, p[1]) for p in P], m, n=E)
            for s in (-1, 1): w = (v[0] * s, 0, v[1] * s); p, q = (P[1], P[2]) if s > 0 else (P[0], P[3]); M.cuad((p[0], y, p[1]), (q[0], y, q[1]), (q[0], y + .17, q[1]), (p[0], y + .17, p[1]), m, n=w)
            with M.hasta(0): b = a + math.pi / petalos; t = R * .155; M.torno([(t * .66, .02), (t * .66, .17), (t, .17), (t, .02)], m, 10, arista=25, c=(cx + math.sin(b) * R * .755, y, cz + math.cos(b) * R * .755), eje=E)
def _santo(P): return figura(P, (0, 0, 0), 2.05, der=(1.0, 1.25, 5.0), izq=(-.9, 1.2, 4.6), sem=3)
def _santa(P): return np.minimum(figura(P, (0, 0, 0), 2.6, der=(1.0, 1.3, 5.1), izq=(-1.7, .9, 4.3), sem=7), figura(P, (.62, .28, 0), 1.55, der=(1.2, 1.0, 5.6), izq=(-1.1, 1.2, 5.0), sem=11))
SANTO = Escultura("santo", _santo, (-.62, -.42, -.02), (.62, .62, 2.12), .014, (1500, 480, 130, 40), "marmol_blanco"); SANTA = Escultura("santa", _santa, (-.9, -.5, -.02), (1.1, .75, 2.7), .017, (2400, 700, 180, 50), "marmol_blanco")
def cruz(M, x, y, z, h, m="hierro_negro", eje=0):
    with M.hasta(2):
        g = h * .035; a = (h * .3, g) if eje == 0 else (g, h * .3); M.caja((x - g, y - g, z), (x + g, y + g, z + h), m, "z"); M.caja((x - a[0], y - a[1], z + h * .62), (x + a[0], y + a[1], z + h * .62 + 2 * g), m, "")

# ================================================================= Santa Ana. +Y: la fachada (al poniente, al Parque Libertad). z = 0: el umbral
TX, TY, TH, FY = 10.5, 40.3, 3.3, 43.2
def _torre(M):
    """Una torre de 6,6 m de lado y 39 de alto, en el origen (el centro de su planta); el frente mira a +Y."""
    # fustes de las esquinas, que suben y se van achicando
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0, z1, h, a in ((-4, 9.0, 3.30, .62), (9.0, 17.2, 3.22, .55), (17.2, 25.6, 3.02, .48)): M.caja((sx * h - a, sy * h - a, z0), (sx * h + a, sy * h + a, z1), CR, "z")
            pinaculo(M, sx * 3.10, sy * 3.10, 26.0, .95, 5.2); pinaculo(M, sx * 2.52, sy * 2.52, 32.9, .62, 3.3)
    for z, h, s in ((9.0, 3.55, .55), (17.2, 3.45, .55), (25.6, 3.2, .60), (32.2, 2.55, .5)): cornisa(M, h, h, [(0, z - .35), (s * .45, z - .12), (s * .55, z), (s, z + .1), (s, z + .34), (-.5, z + .5)], BL)
    cornisa(M, TH + .12, TH + .12, [(.45, -4), (.45, .55), (.16, .85), (0, .95)], CR); techo(M, 3.2, 3.2, 26.0, CR); techo(M, 2.6, 2.6, 32.6, CR)
    for k in range(4):
        with M.en(rz=90 * k):
            # planta baja: la puerta al frente; en los otros lados, una ventana alta
            if k == 0:
                muro_oj(M, -2.7, 2.7, -4, 9.0, 0, 2.9, 3.5, CR, y=TH, d=0.0, prof=.5, mi=BL); aro_oj(M, 0, 2.9, 3.5, .20, .14, BL, TH, baja=3.5); muro_oj(M, -1.45, 1.45, 0, 6.2, 0, 2.2, 3.5, BL, y=TH - .5, d=0.0, prof=.35, n=5) if M.q < 2 else None
                lleno_oj(M, 0, 2.2, 0, 3.5, MAD, TH - .82, 1, 5); gablete(M, 0, 4.5, 4.9, 8.7, TH, arco=(3.28, 3.5, 1.0), sal=.40)
                with M.hasta(0): M.caja((-.04, TH - .84, 0), (.04, TH - .76, 3.4), SOM, "y"); M.caja((-1.1, TH - .84, 3.36), (1.1, TH - .74, 3.52), BL, "y"); [M.caja((s * .55 - .38, TH - .84, z), (s * .55 + .38, TH - .77, z + 1.3), MAD, "y", ch=.03) for s in (-1, 1) for z in (.25, 1.85)]
            else: muro_oj(M, -2.7, 2.7, -4, 9.0, 0, 1.5, 6.0, CR, y=TH, d=2.6, prof=.45, mi=BL); ventana(M, 0, 1.5, 2.6, 6.0, TH, .45); aro_oj(M, 0, 1.5, 6.0, .18, .12, BL, TH, baja=.5)
            # segundo cuerpo: dos lancetas bajo un arco
            muro_oj(M, -2.7, 2.7, 9.0, 17.2, 0, 2.7, 13.0, CR, y=TH - .08, d=10.4, prof=.5, mi=BL); ventana(M, 0, 2.7, 10.4, 13.0, TH - .08, .5); aro_oj(M, 0, 2.7, 13.0, .22, .16, BL, TH - .08, baja=2.6); M.caja((-1.75, TH - .1, 10.05), (1.75, TH + .22, 10.4), BL, "y")
            with M.hasta(1):
                for s in (-1, 1): aro_oj(M, s * 2.12, .62, 14.6, .09, .10, BL, TH - .08, baja=3.6, n=4); lleno_oj(M, s * 2.12, .62, 11.0, 14.6, BL, TH - .06, n=4)
            # campanario: arcos altos con persianas
            y = 3.0; muro_oj(M, -2.55, 2.55, 17.2, 26.0, 0, 2.5, 22.0, CR, y=y, d=18.9, prof=.6, mi=BL); persianas(M, 0, 2.5, 18.9, 22.0, y); aro_oj(M, 0, 2.5, 22.0, .22, .18, BL, y, baja=3.1); gablete(M, 0, 3.7, 22.6, 26.9, y, arco=(2.92, 22.0, 1.0), sal=.30); baranda(M, -1.3, 1.3, y - .02, 18.0, .92)
            M.caja((-.09, y - .5, 18.9), (.09, y - .32, 23.4), BL, "yzZ")
            # ultimo cuerpo, mas angosto
            y = 2.4; muro_oj(M, -2.4, 2.4, 26.0, 32.6, 0, 1.9, 29.7, CR, y=y, d=27.4, prof=.5, mi=BL); persianas(M, 0, 1.9, 27.4, 29.7, y); aro_oj(M, 0, 1.9, 29.7, .18, .15, BL, y, baja=2.3); baranda(M, -2.6, 2.6, 3.05, 26.05, 1.0)
            for s in (-1, 1): M.caja((s * 2.2 - .28, y - .02, 26.0), (s * 2.2 + .28, y + .22, 32.2), BL, "yzZ")
            baranda(M, -2.2, 2.2, 2.5, 32.68, .85); gablete(M, 0, 2.6, 32.6, 35.4, 1.72, sal=.16, gan=False)
    # chapitel de ocho caras con ganchos y la cruz
    M.torno([(1.92, 32.6), (1.92, 34.2), (2.05, 34.3), (.16, 38.0)], [CR, BL, CR], 8, ang=(22.5, 382.5), arista=10)
    with M.hasta(0):
        for i in range(8): a = TAU * (i + .5) / 8; ganchos(M, (math.cos(a) * 1.98, math.sin(a) * 1.98, 34.6), (math.cos(a) * .22, math.sin(a) * .22, 37.8), BL, .09, .55)
    M.torno([(.16, 37.9), (.34, 38.05), (.34, 38.2), (.1, 38.35)], BL, 10); cruz(M, 0, 0, 38.3, 1.5)
def _centro(M):
    """El cuerpo del medio de la fachada, entre las torres: gran portal, roseton, balaustrada y fronton con Santa Ana."""
    X = 7.25; y = FY; W = [5.3, 4.65, 4.0, 3.35]; zi = 3.7; muro_oj(M, -X, X, -4, 9.7, 0, W[0], zi, CR, y=y, d=0.0, prof=.42, mi=BL, n=9)
    for i in range(1, 4):   # portal abocinado: arcos que se achican hacia adentro
        yy = y - .42 * i
        if M.q > 1 and i < 3: continue
        A, B = [(x, zi + z) for x, z in oj(W[i - 1] if M.q < 2 else W[0], 1, _n(M, 9))], [(x, zi + z) for x, z in oj(W[i], 1, _n(M, 9))]; A, B = [(A[0][0], 0)] + A + [(A[-1][0], 0)], [(B[0][0], 0)] + B + [(B[-1][0], 0)]
        for a, b, p, q in zip(B[:-1], B[1:], A[:-1], A[1:]): M.cuad((a[0], yy, a[1]), (b[0], yy, b[1]), (q[0], yy, q[1]), (p[0], yy, p[1]), BL if i % 2 else CR, n=(0, 1, 0))
        derrame(M, B[1:-1], 0, yy, .42, BL)
        with M.hasta(0):
            for s in (-1, 1): columna(M, s * (W[i - 1] / 2 - .16), yy + .16, 0, zi, .115, .105, BL, 8, capitel=1.5)
            n = 9; L = oj(W[i - 1] - .32, 1, n); M.tubo([(x, yy + .16, zi + z) for x, z in L], .105, BL, 6)
    yd = y - .42 * 3 - .40; lleno_oj(M, 0, W[3], 3.35, zi, BL, yd + .02, n=9); M.caja((-W[3] / 2, yd, 0), (W[3] / 2, yd + .04, 3.35), MAD, "yz")
    with M.hasta(0):
        for s in (-1, 1): aro_oj(M, s * .68, 1.0, 4.35, .09, .10, BL, yd + .02, n=4, baja=.8)
        M.torno([(.30, 0), (.30, .12), (.42, .12), (.42, 0)], BL, 14, arista=25, c=(0, yd + .02, 5.62), eje=(0, 1, 0)); M.caja((-W[3] / 2, yd, 3.28), (W[3] / 2, yd + .2, 3.52), BL, "y"); M.caja((-.05, yd, 0), (.05, yd + .1, 3.3), SOM, "y")
        for s in (-1, 1):
            for z in (.22, 1.22, 2.22): M.caja((s * .84 - .62, yd, z), (s * .84 + .62, yd + .09, z + .84), MAD, "y", ch=.03)
    aro_oj(M, 0, W[0], zi, .30, .20, BL, y, n=9, baja=zi); gablete(M, 0, 7.4, 5.0, 12.7, y, arco=(5.86, zi, 1.0), sal=.55); M.torno([(.62, .1), (.62, .2), (.78, .2), (.78, 0)], BL, 16, arista=25, c=(0, y + .55, 10.35), eje=(0, 1, 0)); M.torno([(.62, .06), (0, .06)], VID, 16, c=(0, y + .55, 10.35), eje=(0, 1, 0))
    # nichos con santos a los costados del portal
    for s in (-1, 1):
        x = s * 5.45
        with M.hasta(1): M.caja((x - .95, y - .02, 2.0), (x + .95, y + .16, 6.2), BL, "y"); lleno_oj(M, x, 1.35, 2.9, 5.1, CR, y + .18, n=5); aro_oj(M, x, 1.35, 5.1, .14, .16, BL, y + .16, baja=2.2); gablete(M, x, 2.2, 5.9, 8.7, y, sal=.26); M.torno([(.18, 2.0), (.50, 2.62), (.56, 2.72), (.56, 2.88), (0, 2.9)], BL, 10, c=(x, y + .42, 0), arista=25)
        with M.en((x, y + .44, 2.9)): SANTO.en(M, .03)
    cornisa_recta(M, -X, X, 9.2, y, .42)
    # el piso del roseton
    muro_oj(M, -X, X, 9.7, 17.2, 0, 6.2, 11.6, CR, e=.78, y=y, d=10.3, prof=.55, mi=BL, n=9); lleno_oj(M, 0, 6.2, 10.3, 11.6, CR, y - .53, e=.78, n=9); aro_oj(M, 0, 6.2, 11.6, .26, .20, BL, y, e=.78, n=9, baja=1.3); rosa(M, 0, 13.0, 2.25, y - .53)
    for s in (-1, 1):
        x = s * 5.35
        with M.hasta(1): M.caja((x - .85, y - .02, 10.7), (x + .85, y + .10, 15.9), BL, "y"); lleno_oj(M, x, 1.1, 11.2, 14.2, VID, y + .115, n=5); aro_oj(M, x, 1.1, 14.2, .16, .14, BL, y + .10, baja=3.0, n=5); M.caja((x - .045, y + .1, 11.2), (x + .045, y + .2, 14.6), BL, "yzZ"); M.caja((x - .9, y, 10.75), (x + .9, y + .30, 11.05), BL, "y")
        with M.desde(2): lleno_oj(M, x, 1.1, 11.2, 14.2, VID, y + .04, n=5)
    cornisa_recta(M, -X, X, 17.0, y, .55); baranda(M, -X + .1, X - .1, y + .1, 17.55, 1.15)
    # fronton con el nicho de Santa Ana
    yf = y - 1.6; T = [(-6.6, yf, 17.0), (6.6, yf, 17.0), (0, yf, 25.4)]; M.tri(*T, CR, n=(0, 1, 0)); gablete(M, 0, 13.2, 17.0, 25.4, yf - .35, CR, sal=.42); M.caja((-X, yf - .4, 17.0), (X, y + .1, 17.5), CR, "yz")
    with M.hasta(1): M.caja((-1.25, yf, 17.5), (1.25, yf + .35, 19.0), BL, "y"); lleno_oj(M, 0, 1.9, 19.0, 21.3, BL, yf + .10, n=6); aro_oj(M, 0, 1.9, 21.3, .2, .5, BL, yf + .05, baja=2.3); [aro_oj(M, s * 3.1, .9, 18.9, .12, .12, BL, yf + .05, baja=1.0, n=4) for s in (-1, 1)]; [lleno_oj(M, s * 3.1, .9, 17.9, 18.9, VID, yf + .09, n=4) for s in (-1, 1)]
    with M.en((-.2, yf + .32, 19.0)): SANTA.en(M, .03)
    cruz(M, 0, yf - .1, 26.0, 2.2, BL)
    for s in (-1, 1): pinaculo(M, s * 6.75, yf, 17.5, .9, 5.2)
def cornisa_recta(M, x0, x1, z, y, s, m=BL):
    P = [(0, z - .30), (s * .45, z - .10), (s * .55, z), (s, z + .1), (s, z + .34), (-.3, z + .5)]
    for (a, za), (b, zb) in zip(P[:-1], P[1:]): M.cuad((x0, y + a, za), (x1, y + a, za), (x1, y + b, zb), (x0, y + b, zb), m, n=(0, zb - za, a - b))
def _tramos(M, L, k, zp, z1, w=1.55, contra=True):
    """Pared de nave lateral, de x = -L/2 a L/2 en k tramos, con ventana y contrafuerte (mira a +Y, en y = 0)."""
    s = L / k
    for i in range(k):
        x = -L / 2 + s * (i + .5); muro_oj(M, x - s / 2, x + s / 2, -4, z1, x, w, zp, CR, d=3.4, prof=.4, mi=BL, n=5); ventana(M, x, w, 3.4, zp, 0, .4, n=5); aro_oj(M, x, w, zp, .18, .12, BL, 0, baja=.4, n=5)
        with M.hasta(1): M.caja((x - w * .75, -.02, 3.1), (x + w * .75, .16, 3.4), BL, "y")
    with M.hasta(2):
        M.caja((-L / 2, -.02, -4), (L / 2, .16, 1.1), CR, "yz"); M.caja((-L / 2, -.02, z1 - .55), (L / 2, .24, z1 - .2), BL, "y"); M.caja((-L / 2, -.18, z1 - .2), (L / 2, .10, z1 + .75), CR, "z")
        if contra:
            for i in range(k + 1):
                x = -L / 2 + s * i; M.caja((x - .42, -.02, -4), (x + .42, .72, z1 * .62), CR, "yz"); M.cuad((x - .42, .72, z1 * .62), (x + .42, .72, z1 * .62), (x + .42, .30, z1 * .62 + .9), (x - .42, .30, z1 * .62 + .9), BL, n=(0, 1, .6)); M.caja((x - .36, -.02, z1 * .62), (x + .36, .30, z1 + .3), CR, "yz")
                with M.hasta(1): pinaculo(M, x, .05, z1 + .3, .62, 2.7)
def _claro(M, L, k, z0, z1):
    """Pared alta de la nave central con ventanitas (mira a +Y, en y = 0)."""
    s = L / k
    for i in range(k): x = -L / 2 + s * (i + .5); muro_oj(M, x - s / 2, x + s / 2, z0, z1, x, 1.3, z1 - 1.9, CR, d=z0 + .75, prof=.3, mi=BL, n=4); ventana(M, x, 1.3, z0 + .75, z1 - 1.9, 0, .3, partes=2, n=4)
    with M.hasta(2): M.caja((-L / 2, -.02, z1 - .4), (L / 2, .22, z1), BL, "y")
LAM = "lamina_gris"
def santa_ana(M):
    alumbra(M, [((0, 58, .5), 1.0, 26), ((-14, 52, .5), .8, 20), ((14, 52, .5), .8, 20), ((-30, 20, .5), .55, 16), ((30, 20, .5), .55, 16), ((-30, -8, .5), .5, 14), ((30, -8, .5), .5, 14), ((0, -56, .5), .5, 14), ((-10.5, 46, 26), .55, 9), ((10.5, 46, 26), .55, 9), ((0, 45, 17), .5, 9)], .02)
    for s in (-1, 1):
        with M.en((s * TX, TY, 0)): _torre(M)
    _centro(M)
    # atrio con gradas al frente
    for i in range(1, 7) if M.q < 2 else (3,): M.caja((-14.6 - .33 * i, 36, -4), (14.6 + .33 * i, 45.4 + .36 * i, -.17 * i), "piedra_piso", "zy")
    M.caja((-14.6, 36, -4), (14.6, 45.4, 0), "piedra_piso", "zy")
    A, C, Z1, Z2, ZC = 10.4, 5.6, 10.6, 16.6, 20.4; Y0, YT0, YT1, YE = 37.0, -12.0, -31.4, -37.4
    # naves laterales y clerestorio, de las torres al crucero
    L = Y0 - YT0
    for s in (-1, 1):
        with M.en((s * A, (Y0 + YT0) / 2, 0), rz=-90 * s): _tramos(M, L, 7, 7.0, Z1)
        with M.en((s * C, (FY - 2 + YT0) / 2, 0), rz=-90 * s): _claro(M, FY - 2 - YT0, 7, 12.6, Z2)
        M.cuad((s * (A - .1), Y0 + .2, Z1 + .15), (s * (A - .1), YT0, Z1 + .15), (s * C, YT0, 12.9), (s * C, Y0 + .2, 12.9), LAM, n=(s * .3, 0, 1)); M.cuad((s * (C + .45), FY - 2, Z2 - .05), (s * (C + .45), -16.5, Z2 - .05), (0, -16.5, ZC), (0, FY - 2, ZC), LAM, n=(s * .6, 0, 1))
        with M.en((s * A, (YT1 + YE) / 2, 0), rz=-90 * s): _tramos(M, YT1 - YE, 1, 7.0, Z1)
        with M.en((s * C, (YT1 + YE) / 2, 0), rz=-90 * s): _claro(M, YT1 - YE, 1, 12.6, Z2)
        M.cuad((s * (A - .1), YT1, Z1 + .15), (s * (A - .1), YE, Z1 + .15), (s * C, YE, 12.9), (s * C, YT1, 12.9), LAM, n=(s * .3, 0, 1)); M.cuad((s * (C + .45), -26.9, Z2 - .05), (s * (C + .45), YE, Z2 - .05), (0, YE, ZC), (0, -26.9, ZC), LAM, n=(s * .6, 0, 1))
    # crucero: dos brazos con su fachada
    ym = (YT0 + YT1) / 2
    for s in (-1, 1):
        for y0, y1, sg in ((YT0, -16.5, 1), (YT1, -26.9, -1)):
            with M.en((s * (A + 21.2) / 2, y0, 0), rz=0 if sg > 0 else 180): _tramos(M, 21.2 - A, 2, 7.0, Z1)
            with M.en((s * (C + 21.2) / 2, y1, 0), rz=0 if sg > 0 else 180): _claro(M, 21.2 - C, 3, 12.6, Z2)
            M.cuad((s * C, y0 - .1 * sg, Z1 + .15), (s * 21.1, y0 - .1 * sg, Z1 + .15), (s * 21.1, y1, 12.9), (s * C, y1, 12.9), LAM, n=(0, sg * .3, 1)); M.cuad((0, y1 + .45 * sg, Z2 - .05), (s * 21.0, y1 + .45 * sg, Z2 - .05), (s * 21.0, ym, ZC), (0, ym, ZC), LAM, n=(0, sg * .6, 1))
        with M.en((s * 21.2, ym, 0), rz=-90 * s):
            w = 5.2; H = (YT0 - YT1) / 2; muro_oj(M, -w, w, -4, 7.4, 0, 2.6, 3.2, CR, d=0, prof=.6, mi=BL); lleno_oj(M, 0, 2.6, 0, 3.2, MAD, -.55); aro_oj(M, 0, 2.6, 3.2, .24, .18, BL, 0, baja=3.2); gablete(M, 0, 4.4, 4.4, 8.2, 0, arco=(3.06, 3.2, 1.0))
            muro_oj(M, -w, w, 7.4, Z2, 0, 4.6, 11.4, CR, d=8.7, prof=.5, mi=BL, n=8); ventana(M, 0, 4.6, 8.7, 11.4, 0, .5, partes=4, n=8); aro_oj(M, 0, 4.6, 11.4, .26, .18, BL, 0, baja=2.7, n=8)
            for q in (-1, 1): M.cuad((q * w, 0, -4), (q * H, 0, -4), (q * H, 0, Z1), (q * w, 0, 12.9), CR, n=(0, 1, 0)); M.caja((q * w - .5, -.02, -4), (q * w + .5, .6, Z2), CR, "yz"); pinaculo(M, q * w, .1, Z2, .95, 5.0); pinaculo(M, q * (H - .3), -.3, Z1 + .3, .8, 3.6); M.caja((min(q * H, q * (H - .8)), -.02, -4), (max(q * H, q * (H - .8)), .5, Z1 + .3), CR, "yz")
            M.tri((-w, 0, Z2), (w, 0, Z2), (0, 0, ZC + .9), CR, n=(0, 1, 0)); gablete(M, 0, 2 * w + .3, Z2, ZC + 1.1, -.2, CR, sal=.36); cruz(M, 0, 0, ZC + 1.6, 1.7, BL)
            with M.hasta(1): M.torno([(.75, .1), (.75, .22), (.95, .22), (.95, 0)], BL, 18, arista=25, c=(0, .16, 18.4), eje=(0, 1, 0)); M.torno([(.75, .03), (0, .03)], VID, 18, c=(0, .16, 18.4), eje=(0, 1, 0))
    # cimborrio de ocho lados sobre el crucero
    R = 5.7; a = R * math.cos(math.pi / 8); w = R * math.sin(math.pi / 8); M.torno([(R + .25, 15.5), (R + .25, 17.6), (R, 17.9)], CR, 8, ang=(22.5, 382.5), arista=10, c=(0, ym, 0))
    for i in range(8):
        with M.en((0, ym, 0), rz=45 * i): muro_oj(M, -w, w, 17.0, 22.6, 0, 2.0, 20.2, CR, y=a, d=18.4, prof=.35, mi=BL, n=5); ventana(M, 0, 2.0, 18.4, 20.2, a, .35, n=5); aro_oj(M, 0, 2.0, 20.2, .18, .13, BL, a, baja=1.8, n=5); M.caja((-w - .1, a - .1, 22.3), (w + .1, a + .28, 22.7), BL, "y"); baranda(M, -w, w, a + .05, 22.7, .8)
        g = TAU * (i + .5) / 8
        with M.hasta(1): pinaculo(M, math.cos(g) * (R + .05), ym + math.sin(g) * (R + .05), 21.6, .7, 3.8)
    M.torno([(R - .25, 22.7), (R * .52, 25.6), (.5, 28.2), (.5, 29.2), (.75, 29.3), (.12, 31.2)], [LAM, LAM, BL, BL, BL], 8, ang=(22.5, 382.5), arista=10, c=(0, ym, 0)); cruz(M, 0, ym, 31.1, 1.6, SOM)
    # cabecera: girola baja y abside
    P = [(A, YE), (7.6, -41.9), (3.7, -44.0), (0, -44.5), (-3.7, -44.0), (-7.6, -41.9), (-A, YE)]; Q = [(C, YE), (4.0, -40.4), (1.6, -41.6), (0, -41.8), (-1.6, -41.6), (-4.0, -40.4), (-C, YE)]
    for i in range(6):
        for S, z0, z1, zi, wv in ((P, -4, Z1, 7.0, 1.3), (Q, 12.4, Z2, 14.9, .9)):
            p, q = np.array(S[i]), np.array(S[i + 1]); c = (p + q) / 2; d = q - p; l = float(np.linalg.norm(d)); n = np.array((d[1], -d[0])) / l
            if n @ (c - (0, YE)) < 0: n = -n
            with M.en((c[0], c[1], 0), rz=math.degrees(math.atan2(-n[0], n[1]))): vz = 3.4 if S is P else 13.2; muro_oj(M, -l / 2, l / 2, z0, z1, 0, min(wv, l * .5), zi, CR, d=vz, prof=.35, mi=BL, n=4); ventana(M, 0, min(wv, l * .5), vz, zi, 0, .35, partes=2 if S is P else 1, n=4); M.caja((-l / 2, -.05, z1 - .4), (l / 2, .2, z1 + (.7 if S is P else 0)), BL if S is not P else CR, "yz")
            if S is P:
                with M.hasta(1): pinaculo(M, p[0] * .985, (p[1] - YE) * .985 + YE, z1 + .3, .62, 2.6)
        a, b, c, d = P[i], P[i + 1], Q[i + 1], Q[i]; M.cuad((*a, Z1 + .1), (*b, Z1 + .1), (*c, 12.7), (*d, 12.7), LAM, n=((a[0] + b[0]) * .02, -.3, 1)); k = 1.07; M.tri((d[0] * k, (d[1] - YE) * k + YE, Z2 - .05), (c[0] * k, (c[1] - YE) * k + YE, Z2 - .05), (0, YE, ZC), LAM, n=((a[0] + b[0]) * .05, -.6, 1))
def santa_ana_cuerpos():
    o = [[-4, 37, s * TX - 3.9, TY - 3.9, s * TX + 3.9, TY + 3.9] for s in (-1, 1)]; o = [[c[0], c[1], min(c[2], c[4]), c[3], max(c[2], c[4]), c[5]] for c in o]
    return o + [[-4, 21, -7.3, 40.0, 7.3, FY], [-4, 16.6, -10.9, -12.0, 10.9, 40.0], [-4, 16.6, -21.4, -31.6, 21.4, -11.8], [17, 26, -5.4, -27.1, 5.4, -16.3], [-4, 14, 10.9, -31.6, 10.6, -37.4, 7.7, -42.0, 3.8, -44.1, 0, -44.7, -3.8, -44.1, -7.7, -42.0, -10.6, -37.4, -10.9, -31.6], [-4, 0, -15.4, 43.2, 15.4, 46.6]]

# ================================================================= la Metropolitana de San Salvador. +Y: la fachada (al sur, a la plaza Gerardo Barrios). Planta: la del mapa
CD, CA, CZ = "mosaico_crema", "mosaico_amarillo", "mosaico_azul"
def _vidriera(M, cx, w, z0, zi, y, k=1.0, n=10, barras=2):
    """Vidrio de arco redondo con montantes y un rayo de barras en el medio punto."""
    arco_plano(M, cx, w, z0, zi, VID, y, n, k); g = max(.045, w * .022)
    with M.hasta(1):
        for i in range(1, barras + 1): x = cx - w / 2 + w * i / (barras + 1); M.caja((x - g, y, z0), (x + g, y + .10, zi), BL, "yzZ")
        M.caja((cx - w / 2, y, zi - g), (cx + w / 2, y + .12, zi + g), BL, "yxX")
        with M.hasta(0):
            for i in range(1, 2 * barras + 2): a = math.pi * i / (2 * barras + 2); M.barra((cx, y + .05, zi), (cx + math.cos(a) * w / 2, y + .05, zi + math.sin(a) * k * w / 2), g, BL, 4)
            for j in range(1, int((zi - z0) / 1.3) + 1): z = z0 + 1.3 * j; M.caja((cx - w / 2, y, z - .03), (cx + w / 2, y + .05, z + .03), SOM, "yxX")
def _pared_s(M, L, k, z1, w, zb, zi, pil=.62, bajo=True):
    """Pared con pilastras y ventanales de medio punto, en y = 0 (mira a +Y), de x = -L/2 a L/2."""
    s = L / k
    for i in range(k):
        x = -L / 2 + s * (i + .5); vano(M, x - s / 2, x + s / 2, -3, z1, x, w, zi, BL, 10, 0, .45, CR, zb); _vidriera(M, x, w, zb, zi, -.43); archivolta(M, x, zi, w / 2, .24, .14, CR, 0, 10, baja=zi - zb)
        with M.hasta(1): M.caja((x - w / 2 - .4, 0, zb - .32), (x + w / 2 + .4, .30, zb), CR, "y")
    with M.hasta(2):
        for i in range(k + 1): x = -L / 2 + s * i; M.caja((x - .6, -.02, -3), (x + .6, pil, z1 - .5), BL, "yzZ"); M.caja((x - .72, -.02, z1 - 1.25), (x + .72, pil + .12, z1 - .85), CR, "y"); M.caja((x - .72, -.02, -3), (x + .72, pil + .12, 1.3), CR, "yz")
        M.caja((-L / 2, -.02, -3), (L / 2, .14, 1.1), CR, "yz")
    cornisa_recta(M, -L / 2, L / 2, z1 - .35, 0, pil + .35, CR); M.caja((-L / 2, -.3, z1), (L / 2, .05, z1 + 1.1), BL, "z")
def _cupulita(M, z, r, h, linterna=True):
    """Cupula chica de mosaico amarillo con costillas, linterna y cruz (sobre un tambor de ocho lados)."""
    n = 8 if M.q > 1 else 14; P = [(r * math.cos(a), z + h * math.sin(a)) for a in (math.radians(84) * i / 9 for i in range(10))] if M.q < 2 else [(r, z), (r * .78, z + h * .6), (r * .12, z + h)]; M.torno(P, CA, (32, 20, 12, 8)[min(M.q, 3)], arista=25)
    with M.hasta(1):
        for i in range(8): a = TAU * (i + .5) / 8; M.tubo([(p * math.cos(a) * 1.01, p * math.sin(a) * 1.01, q) for p, q in P], .085 * r / 3, CZ, 5)
    t = z + h; M.torno([(r * .20, t - h * .02), (r * .20, t + r * .30), (r * .28, t + r * .33), (r * .16, t + r * .50), (.05, t + r * .72)], [BL, BL, CA, CA], 10, arista=25); cruz(M, 0, 0, t + r * .68, r * .62)
TS, YS, HS, YF = 11.9, 35.7, 4.15, 34.9
def _torre_s(M):
    """Torre de 8,3 m de lado: fuste liso con un recuadro alto, campanario abierto y cupula. 50 m con la cruz."""
    h = HS; e = .85
    for sx in (-1, 1):
        for sy in (-1, 1): M.caja((min(sx * (h - e), sx * (h + .16)), min(sy * (h - e), sy * (h + .16)), -3), (max(sx * (h - e), sx * (h + .16)), max(sy * (h - e), sy * (h + .16)), 30.0), BL, "zZ")
    cornisa(M, h + .16, h + .16, [(0, 29.4), (.25, 29.7), (.55, 29.9), (.75, 30.1), (.75, 30.5), (-.6, 30.7)], CR); techo(M, h - .3, h - .3, 30.6, CR); cornisa(M, h + .16, h + .16, [(.22, -3), (.22, 1.2), (0, 1.35)], CR)
    H2 = 3.75; cornisa(M, H2, H2, [(0, 38.4), (.22, 38.7), (.5, 38.9), (.7, 39.1), (.7, 39.5), (-.5, 39.7)], CR); techo(M, H2 - .3, H2 - .3, 39.6, CR); techo(M, H2, H2, 30.62, CR)
    for k in range(4):
        with M.en(rz=90 * k):
            w = h - e; vano(M, -w, w, -3, 30.0, 0, 3.6, 25.2, BL, 12, h, .38, CR, 7.0); y = h - .38; arco_plano(M, 0, 3.6, 7.0, 25.2, CR, y, 12)
            for z0, zi in ((8.0, 11.6), (14.2, 17.8), (20.4, 24.0)):
                with M.hasta(2): arco_plano(M, 0, 1.5, z0, zi, VID, y + .05, 8)
                archivolta(M, 0, zi, .75, .2, .16, BL, y, 8, baja=zi - z0)
                with M.hasta(1): M.caja((-1.05, y, z0 - .28), (1.05, y + .3, z0), BL, "y"); M.caja((-.04, y + .05, z0), (.04, y + .13, zi + .7), BL, "yzZ")
            if k == 0:
                archivolta(M, 0, 3.3, 1.25, .3, .2, CR, h, 10, baja=3.3); arco_plano(M, 0, 2.5, 0, 3.3, MAD, h + .05, 10)
                with M.hasta(0): M.caja((-.05, h + .05, 0), (.05, h + .13, 4.4), SOM, "y"); M.caja((-1.25, h + .05, 3.22), (1.25, h + .15, 3.38), BL, "y")
            # campanario: arcos abiertos de los cuatro lados, con la campana adentro
            a = 1.75; vano(M, -H2, H2, 30.6, 38.6, 0, 2 * a, 34.7, BL, 12, H2, .75, CR, 31.7); archivolta(M, 0, 34.7, a, .3, .2, CR, H2, 12, baja=3.0)
            with M.hasta(1):
                with M.en(rz=180): vano(M, -H2 + .75, H2 - .75, 30.6, 38.6, 0, 2 * a, 34.7, BL, 12, -(H2 - .75), 0, CR, 31.7)
            for s in (-1, 1): M.caja((s * 3.0 - .5, H2 - .02, 30.6), (s * 3.0 + .5, H2 + .22, 38.4), BL, "yzZ")
            with M.hasta(1): M.caja((-a, H2 - .5, 32.5), (a, H2 - .36, 32.65), SOM, ""); [M.caja((-a + .35 * i - .02, H2 - .45, 31.7), (-a + .35 * i + .02, H2 - .41, 32.5), SOM, "zZ") for i in range(1, 10)]
    M._poli([(-H2 + .7, -H2 + .7), (H2 - .7, -H2 + .7), (H2 - .7, H2 - .7), (-H2 + .7, H2 - .7)], 38.3, -1, CR)
    with M.hasta(1): M.torno([(0, 35.6), (.34, 35.5), (.52, 35.1), (.60, 34.4), (.78, 33.7), (1.05, 33.35), (.98, 33.3), (.7, 33.6)], "bronce_viejo", 20); M.caja((-3.0, -.12, 35.5), (3.0, .12, 35.8), MAD, "xX")
    M.torno([(3.3, 39.4), (3.3, 41.7), (3.62, 41.9), (3.62, 42.15), (3.1, 42.25)], [BL, CR, CR, CR], 8, ang=(22.5, 382.5), arista=10)
    with M.hasta(1):
        for i in range(8):
            with M.en(rz=45 * i): q = 3.3 * math.cos(math.pi / 8); arco_plano(M, 0, .95, 40.0, 40.9, VID, q + .03, 6); archivolta(M, 0, 40.9, .475, .13, .1, CR, q, 6, baja=.9)
        for sx in (-1, 1):
            for sy in (-1, 1): M.torno([(.34, 39.6), (.34, 40.3), (.46, 40.4), (.46, 40.5), (.2, 40.7), (.36, 41.1), (.2, 41.5), (0, 41.9)], CR, 10, c=(sx * 3.45, sy * 3.45, 0), arista=30)
    _cupulita(M, 42.2, 3.1, 3.9)
def _cristo_s(P):
    """El Divino Salvador: de pie, la mano derecha en alto y el globo en la izquierda."""
    d = figura(P, (0, 0, .75), 3.0, der=(1.25, .9, 6.9), izq=(-1.3, 1.1, 5.0), sem=5); d = np.minimum(d, np.sqrt(((P - E._v(0, 0, .38)) ** 2).sum(1)) - F(.52)); return d
CRISTO_S = Escultura("cristo_s", _cristo_s, (-.95, -.62, -.16), (.95, .8, 3.95), .02, (2600, 800, 200, 60), "marmol_blanco")
def san_salvador(M):
    alumbra(M, [((0, 58, .5), .42, 26), ((-21, 47, .5), .62, 17), ((21, 47, .5), .62, 17), ((-27, 22, .5), .42, 15), ((27, 22, .5), .42, 15), ((-32, -24, .5), .36, 15), ((32, -24, .5), .36, 15), ((0, -56, .5), .36, 18)] + [((math.cos(TAU * i / 8) * 17.5, -20 + math.sin(TAU * i / 8) * 17.5, 17.2), .5, 11) for i in range(8)] + [((s * TS, YS + 7, 31), .5, 9) for s in (-1, 1)], .02)
    for s in (-1, 1):
        with M.en((s * TS, YS, 0)): _torre_s(M)
    # fachada del medio: el gran arco hundido con las tres puertas
    X = TS - HS; R = 4.9; zi = 13.4; vano(M, -X, X, -3, 23.6, 0, 2 * R, zi, BL, 18, YF, 2.6, CR, -.05); archivolta(M, 0, zi, R, .42, .26, CR, YF, 18, baja=zi); archivolta(M, 0, zi, R + .75, .20, .14, BL, YF, 18, baja=zi)
    yb = YF - 2.6; arco_plano(M, 0, 2 * R, 0, zi, BL, yb, 18)
    for x, w, a in ((0, 2.9, 4.0), (-3.45, 2.0, 3.5), (3.45, 2.0, 3.5)):
        arco_plano(M, x, w, 0, a, MAD, yb + .06, 10); archivolta(M, x, a, w / 2, .24, .22, CR, yb, 10, baja=a)
        with M.hasta(0): M.caja((x - .04, yb + .06, 0), (x + .04, yb + .16, a + w * .45), SOM, "y"); M.caja((x - w / 2, yb + .06, a - .09), (x + w / 2, yb + .18, a + .09), BL, "y"); [M.caja((x + q * w * .25 - w * .18, yb + .06, z), (x + q * w * .25 + w * .18, yb + .13, z + 1.2), MAD, "y", ch=.03) for q in (-1, 1) for z in (.3, 1.75)]
    M.caja((-R, yb, 6.55), (R, yb + 1.25, 6.95), CR, "yxX")
    with M.en((0, yb + 1.1, 0)): baranda(M, -R, R, 0, 6.95, 1.05, BL, .5)
    _vidriera(M, 0, 6.6, 8.6, zi, yb + .08, 1.0, 16, 5); archivolta(M, 0, zi, 3.3, .3, .24, CR, yb, 16, baja=4.8); M.caja((-3.8, yb, 8.25), (3.8, yb + .4, 8.6), CR, "y")
    for s in (-1, 1):
        with M.hasta(2): M.caja((s * 6.95 - .62, YF - .02, -3), (s * 6.95 + .62, YF + .30, 22.9), BL, "yzZ"); M.caja((s * 6.95 - .74, YF - .02, 21.6), (s * 6.95 + .74, YF + .42, 22.1), CR, "y"); M.caja((s * 6.95 - .74, YF - .02, -3), (s * 6.95 + .74, YF + .42, 1.3), CR, "yz")
    cornisa_recta(M, -X, X, 23.2, YF, .8, CR)
    # frontispicio curvo, con el Divino Salvador
    y0 = YF - .9; k = .62; w = 11.6; arco_plano(M, 0, w, 23.4, 25.2, BL, YF - .1, 16, k); archivolta(M, 0, 25.2, w / 2, .36, .30, CR, YF - .1, 16, k, baja=1.6); n = _n(M, 16) + 2; A = [math.pi * i / n for i in range(n + 1)]; f = lambda a, y, d=.36: (-(w / 2 + d) * math.cos(a), y, 25.2 + (w / 2 * k + d) * math.sin(a))
    for a, b in zip(A[:-1], A[1:]): g = (a + b) / 2; M.cuad(f(a, YF + .2), f(b, YF + .2), f(b, y0 - .3), f(a, y0 - .3), CR, n=(-math.cos(g), 0, math.sin(g)))
    with M.en(rz=180): arco_plano(M, 0, w + .72, 23.4, 25.2, BL, -(y0 - .3), 16, k)
    for s in (-1, 1): M.caja((min(s * (w / 2), s * (w / 2 + .36)), y0 - .3, 23.4), (max(s * (w / 2), s * (w / 2 + .36)), YF - .1, 25.2), CR, "zZY")
    with M.hasta(1): arco_plano(M, 0, 2.5, 23.7, 26.2, CR, YF - .06, 10); archivolta(M, 0, 26.2, 1.25, .24, .5, BL, YF - .1, 10, baja=2.4)
    z = 25.2 + w / 2 * k + .36; M.caja((-1.1, YF - 1.15, z - .35), (1.1, YF + .25, z + .7), CR, "z"); M.caja((-1.25, YF - 1.3, z + .7), (1.25, YF + .4, z + .95), BL, "")
    with M.en((0, YF - .45, z + 1.09)): CRISTO_S.en(M, .03)
    # gradas y atrio
    for i in range(1, 9) if M.q < 2 else (4,): M.caja((-17.2 - .32 * i, 30, -3), (17.2 + .32 * i, 42.0 + .34 * i, -.17 * i), "piedra_piso", "zy")
    M.caja((-17.2, 30, -3), (17.2, 42.0, 0), "piedra_piso", "zy")
    # naves: las laterales con techo plano, la central mas alta y con boveda
    A, B, Z1, Z2 = 14.5, 6.9, 15.2, 20.2; y0, y1 = 6.4, YS - HS
    for s in (-1, 1):
        with M.en((s * A, (y0 + y1) / 2, 0), rz=-90 * s): _pared_s(M, y1 - y0, 4, Z1, 2.7, 5.2, 9.4)
        M.cuad((s * A, y0, Z1 + .02), (s * A, y1 + 3, Z1 + .02), (s * B, y1 + 3, Z1 + .02), (s * B, y0, Z1 + .02), CR, n=(0, 0, 1))
        with M.en((s * B, (YF + -7.2) / 2, 0), rz=-90 * s):
            L = YF + 7.2; k = 7; t = L / k
            for i in range(k): x = -L / 2 + t * (i + .5); vano(M, x - t / 2, x + t / 2, Z1, Z2, x, 2.0, Z2 - 2.3, BL, 8, 0, .3, CR, Z1 + 1.2); _vidriera(M, x, 2.0, Z1 + 1.2, Z2 - 2.3, -.28, barras=1); archivolta(M, x, Z2 - 2.3, 1.0, .18, .1, CR, 0, 8, baja=1.5)
            cornisa_recta(M, -L / 2, L / 2, Z2 - .3, 0, .45, CR)
    n = max(4, _n(M, 14)); G = [math.pi * i / n for i in range(n + 1)]; p = lambda a, y: (-(B + .2) * math.cos(a), y, Z2 + .1 + 2.6 * math.sin(a))
    for a, b in zip(G[:-1], G[1:]): g = (a + b) / 2; M.cuad(p(a, YF - .9), p(b, YF - .9), p(b, -9), p(a, -9), "lamina_blanca", n=(-math.cos(g) * .4, 0, math.sin(g)))
    # brazos
    ym = (-7.2 + 6.4) / 2
    for s in (-1, 1):
        L = 31.4 - A
        with M.en((s * (A + 31.4) / 2, ym + 6.8, 0)): _pared_s(M, L, 3, 15.0, 2.4, 5.2, 9.4)
        with M.en((s * (18 + 31.4) / 2, ym - 6.8, 0), rz=180): _pared_s(M, 31.4 - 18, 2, 15.0, 2.4, 5.2, 9.4)
        with M.en((s * 31.4, ym, 0), rz=-90 * s):
            vano(M, -6.8, 6.8, -3, 15.0, 0, 2.8, 3.8, BL, 10, 0, .5, CR, -.05); arco_plano(M, 0, 2.8, 0, 3.8, MAD, -.45, 10); archivolta(M, 0, 3.8, 1.4, .3, .24, CR, 0, 10, baja=3.8); rosa(M, 0, 9.6, 2.3, .0, CR, 12); cornisa_recta(M, -6.8, 6.8, 14.65, 0, .95, CR); M.caja((-6.8, -.3, 15.0), (6.8, .05, 16.1), BL, "z")
            for q in (-1, 1): M.caja((q * 6.1 - .7, -.02, -3), (q * 6.1 + .7, .62, 14.5), BL, "yzZ"); M.caja((q * 6.1 - .82, -.02, -3), (q * 6.1 + .82, .74, 1.3), CR, "yz"); M.caja((q * 6.1 - .82, -.02, 13.7), (q * 6.1 + .82, .74, 14.1), CR, "y")
        M.cuad((s * (B - .1), ym - 6.8, 15.02), (s * 31.4, ym - 6.8, 15.02), (s * 31.4, ym + 6.8, 15.02), (s * (B - .1), ym + 6.8, 15.02), CR, n=(0, 0, 1))
        for sg in (-1, 1): M.caja((min(s * 30.9, s * 32.05), min(ym + sg * 6.3, ym + sg * 7.42), 14.3), (max(s * 30.9, s * 32.05), max(ym + sg * 6.3, ym + sg * 7.42), 16.25), BL, "")
        M.cuad((s * (A - .02), 6.4, 14.4), (s * (A - .02), 6.4, Z1 + 1.1), (s * (B - .1), 6.4, Z1 + 1.1), (s * (B - .1), 6.4, 14.4), BL, n=(0, -1, 0))
    # cuerpo de atras, con el tambor y la gran cupula
    K, YA, YB, Z3 = 17.9, -7.2, -39.3, 16.4; yc = -20.0
    for s in (-1, 1):
        with M.en((s * K, (YA + YB) / 2, 0), rz=-90 * s): _pared_s(M, YA - YB, 5, Z3, 2.7, 5.2, 9.8)
    with M.en((0, YB, 0), rz=180): _pared_s(M, 2 * K, 6, Z3, 2.7, 5.2, 9.8)
    for s in (-1, 1): M.caja((min(s * (K - .6), s * (K + .62)), YB - .62, -3), (max(s * (K - .6), s * (K + .62)), YB + .6, Z3 + 1.25), BL, "z"); M.caja((min(s * (K - .7), s * (K + .95)), YB - .95, Z3 - .4), (max(s * (K - .7), s * (K + .95)), YB + .7, Z3), CR, "")
    for s in (-1, 1):
        with M.en((s * (K + A) / 2, YA, 0)): M.cuad((-(K - A) / 2, 0, 14.5), ((K - A) / 2, 0, 14.5), ((K - A) / 2, 0, Z3 + 1.1), (-(K - A) / 2, 0, Z3 + 1.1), BL, n=(0, 1, 0))
    M.cuad((-A, YA, 15), (A, YA, 15), (A, YA, Z3 + 1.1), (-A, YA, Z3 + 1.1), BL, n=(0, 1, 0)); M._poli([(-K, YB), (K, YB), (K, YA), (-K, YA)], Z3 + .02, 1, CR)
    RT = 12.7; N = 16; a = RT * math.cos(math.pi / N); w = RT * math.sin(math.pi / N); M.torno([(RT + .5, Z3 - .5), (RT + .5, 18.0), (RT, 18.3)], CR, 32 if M.q < 2 else 16, c=(0, yc, 0), arista=15)
    for i in range(N):
        with M.en((0, yc, 0), rz=360 / N * i): vano(M, -w, w, 17.9, 25.2, 0, 2.1, 22.4, BL, 8, a, .45, CR, 19.0); _vidriera(M, 0, 2.1, 19.0, 22.4, a - .43, barras=1); archivolta(M, 0, 22.4, 1.05, .22, .14, CR, a, 8, baja=3.4); M.caja((-w - .42, a - .3, 18.0), (-w + .42, a + .42, 25.0), BL, "yzZ")
    c = (0, yc, 0); sg = (48, 32, 24, 12)[min(M.q, 3)]; M.torno([(RT + .1, 24.9), (RT + .5, 25.2), (RT + 1.0, 25.4), (RT + 1.0, 25.8), (RT - .2, 26.0)], CR, sg, c=c, arista=25); M.torno([(RT - .35, 25.9), (RT - .35, 27.1)], CZ, sg, c=c); M.torno([(RT - .35, 27.1), (RT - .05, 27.2), (RT - .05, 27.45), (RT - .6, 27.6)], BL, sg, c=c, arista=25)
    nz = (14, 9, 6, 4)[min(M.q, 3)]; P = [((RT - .6) * math.cos(t), 27.5 + 15.2 * math.sin(t)) for t in (math.radians(82.5) * i / nz for i in range(nz + 1))]; M.torno(P, CD, sg, c=c)
    with M.hasta(2):
        for i in range(N): t = TAU * (i + .5) / N; M.tubo([(p * math.cos(t) * 1.004, yc + p * math.sin(t) * 1.004, z) for p, z in P], [.27 - .14 * j / nz for j in range(nz + 1)], CA, 5)
    with M.hasta(0):
        for j in (4, 8) if len(P) > 9 else (): p, z = P[j]; M.torno([(p + .03, z - .05), (p + .10, z + .08), (p - .15, z + .32)], CZ, sg, c=c, arista=25)
    z = P[-1][1]; r = 1.55; M.torno([(r + .35, z - .15), (r + .35, z + .35), (r, z + .4), (r, z + 2.9), (r + .3, z + 3.0), (r + .3, z + 3.25), (r - .1, z + 3.3)], [CR, CR, BL, CR, CR, CR], 16, c=c, arista=25)
    with M.hasta(1):
        for i in range(8):
            with M.en((0, yc, 0), rz=45 * i): arco_plano(M, 0, .7, z + .8, z + 2.1, VID, r + .02, 6); archivolta(M, 0, z + 2.1, .35, .1, .08, CR, r, 6, baja=1.3)
    M.torno([((r - .05) * math.cos(t), z + 3.3 + 1.5 * math.sin(t)) for t in (math.radians(86) * i / 6 for i in range(7))], CA, 16, c=c); cruz(M, 0, yc, z + 4.75, 2.2)
def san_salvador_cuerpos():
    o = [[-3, 41, s * TS - 4.3, YS - 4.3, s * TS + 4.3, YS + 4.3] for s in (-1, 1)]
    return o + [[-3, 24, -7.8, 30.5, 7.8, YF - 2.4], [18.5, 29, -7.8, 32.4, 7.8, YF], [-3, 24, -7.8, 32.4, -5.0, YF], [-3, 24, 5.0, 32.4, 7.8, YF], [-3, 16.3, -15.1, 6.0, 15.1, 31.6], [15, 22.5, -7.1, -9, 7.1, 34], [-3, 16.1, -32, -7.2, 32, 6.9], [-3, 17.5, -18.5, -39.9, 18.5, -7.2], [17, 34] + [round(v, 2) for i in range(12) for v in (13.2 * math.cos(TAU * i / 12), -20 + 13.2 * math.sin(TAU * i / 12))], [-3, 0, -18.4, 39.9, 18.4, 43.2]]

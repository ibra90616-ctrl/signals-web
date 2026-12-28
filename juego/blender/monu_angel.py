"""El Angel de la Independencia (Ciudad de Mexico, 1910): columna de 36 m sobre gradas redondas, bronces en las esquinas y la Victoria alada de oro."""
from monu_util import *

ORO, PI_, MAR, BR = "pan_de_oro", "piedra_clara", "marmol_blanco", "bronce_viejo"
def _anillo(P, c, R, r, eje):
    """Aro (toro) de radio R y grosor r, con el eje en esa direccion."""
    q = P - E._v(*c); n = np.asarray(eje, float); n = (n / np.linalg.norm(n)).astype(F); h = q @ n; w = np.sqrt(np.maximum(np.einsum("ij,ij->i", q, q) - h * h, 0)); return np.sqrt((w - F(R)) ** 2 + h * h) - F(r)

# ================================================================= la Victoria: 6,7 m de los pies a la punta de las alas
_ALA = np.array([(.16, 3.95), (.22, 4.35), (.62, 5.02), (1.16, 5.72), (1.72, 6.42), (2.28, 6.86), (2.52, 6.52), (2.50, 5.92), (2.30, 5.24), (1.98, 4.56), (1.58, 3.94), (1.14, 3.40), (.74, 3.06), (.40, 3.10)])
def _ala(P, s):
    """Ala abierta y levantada: plumas en abanico desde la muneca, en tres capas."""
    x, y, z = P[:, 0] * F(s), P[:, 1], P[:, 2]; A = _ALA; d2 = np.full(len(P), 1e9, F); den = np.zeros(len(P), bool)
    for i in range(len(A)):
        a, b = A[i], A[(i + 1) % len(A)]; ex, ez = F(b[0] - a[0]), F(b[1] - a[1]); wx, wz = x - F(a[0]), z - F(a[1]); t = np.clip((wx * ex + wz * ez) / (ex * ex + ez * ez), 0, 1); d2 = np.minimum(d2, (wx - ex * t) ** 2 + (wz - ez * t) ** 2)
        c = ((z >= F(a[1])) & (z < F(b[1])) & (ex * wz > ez * wx)) | ((z < F(a[1])) & (z >= F(b[1])) & (ex * wz < ez * wx)); den ^= c
    d = np.sqrt(d2) * np.where(den, -1, 1).astype(F); cx, cz = x - F(.70), z - F(4.92); ro = np.sqrt(cx * cx + cz * cz); an = np.arctan2(cz, cx); u = an * F(8.2); f = np.abs(2 * (u - np.floor(u)) - 1); lomo = np.sqrt(np.maximum(1 - f * f, 0))   # cada pluma, un lomo
    d = d + (F(1) - lomo) * F(.13) * paso(.7, 1.5, ro)   # las puntas de las plumas separadas
    gr = F(.030) + F(.030) * lomo + F(.035) * paso(1.32, 1.22, ro + F(.05) * lomo) + F(.045) * paso(.78, .68, ro + F(.05) * lomo); med = F(-.34) - F(.20) * x + F(.055) * x * x - F(.05) * (z - F(4.2))
    return np.maximum(d, np.abs(y - med) - gr) * F(.72)
def _victoria(P):
    z, x, y = P[:, 2], P[:, 0], P[:, 1]
    T = [(-.1, .50, .52, -.30), (0, .50, .52, -.30), (.45, .47, .47, -.22), (1.1, .465, .43, -.12), (1.8, .47, .40, -.04), (2.4, .45, .355, .0), (2.85, .36, .28, .03), (3.3, .40, .295, .05), (3.7, .455, .30, .04), (3.98, .40, .235, .01), (4.14, .22, .17, .0), (4.3, .13, .13, .02)]
    d, an, d0 = tunica(P, T, 1.1, 21, lambda q: F(.085) - F(.045) * paso(2.2, 3.3, q), 8); d = np.maximum(d, np.maximum(F(.12) - z, z - 4.2))
    # la falda vuela para atras y para un costado
    vu = elip(P, (.10, -.72, .95), (.40, .52, .92), giro(24, 0, -6)) - (pliegues(x * F(5.2) + z * F(.9), 21) - F(.4)) * F(.09); d = funde(d, np.maximum(vu, F(.05) - z), .34)
    # tunica corta por encima, con el borde movido por el viento
    so = np.maximum(d0 - F(.045) - pliegues(an * F(3.1), 17) * F(.05), np.maximum(z - F(3.0), F(2.05) + F(.16) * np.sin(an * 3) - z)); d = funde(d, so, .02)
    d = funde(d, _anillo(P, (0, .035, 2.86), .315, .040, (0, 0, 1)), .03)
    # pie izquierdo en punta sobre la esfera, el derecho atras
    d = funde(d, capsula(P, (-.13, .08, .62), (-.12, .16, .10), .15, .085), .05); d = funde(d, elip(P, (-.12, .27, .05), (.085, .20, .07)), .05); d = funde(d, cadena(P, [(.17, -.30, .75), (.20, -.86, .55), (.21, -1.10, .28)], [.15, .11, .06], .04), .06)
    # brazo derecho adelante y arriba, con la corona de laurel; el izquierdo abajo, con la cadena rota
    d = funde(d, cadena(P, [(.40, .02, 3.80), (.90, .34, 3.92), (1.30, .86, 4.44)], [.165, .125, .082], .05), .10); d = np.minimum(d, mano(P, (1.30, .85, 4.43), .36, base(x=(.36, .66, .62), z=(-.3, -.5, .8)), .1, 1))
    d = funde(d, cadena(P, [(-.40, .02, 3.80), (-.74, -.10, 3.24), (-.98, .22, 2.78)], [.165, .125, .080], .05), .10); d = np.minimum(d, mano(P, (-.98, .22, 2.77), .34, base(x=(-.35, .42, -.84), z=(-.8, .1, .5)), .1, -1))
    for k, (r, e) in enumerate((((-1.03, .30, 2.40), (0, 1, .2)), ((-1.05, .31, 2.10), (1, .2, 0)), ((-1.08, .33, 1.82), (.2, 1, -.3)))): d = np.minimum(d, _anillo(P, r, .125, .036, e))
    co = _anillo(P, (1.50, 1.20, 4.72), .27, .070, (.25, -.55, .80)); w = np.arctan2(P[:, 0] - F(1.50), P[:, 1] - F(1.20)); d = np.minimum(d, co - np.abs(np.sin(w * 9)) * F(.030))
    R = giro(-4, 0, 6); c = (0, .07, 4.68); ca, _ = cabeza(P, c, .70, R, False, False); q = ((P - E._v(*c)) @ np.asarray(R, F)) / F(.70); d = funde(d, capsula(P, (0, .0, 3.95), (0, .05, 4.42), .15, .115), .07); d = funde(d, ca, .012)
    lib = paso(-.04, .10, q[:, 1]) * paso(.03, -.03, np.abs(q[:, 0]) - F(.25)) * paso(.47, .40, q[:, 2]); pe = elip(q, (0, -.05, .13), (.355, .445, .395)) - (F(.030) + pliegues(q[:, 1] * F(6) + q[:, 2] * F(3), 6) * F(.045)) * (1 - lib) + F(.075) * lib; pe = funde(pe, elip(q, (0, -.46, .10), (.15, .16, .15)), .08); d = funde(d, pe * F(.62), .012)
    for s in (1, -1): d = funde(d, _ala(P, s), .035)
    return d
VICTORIA = Escultura("victoria", _victoria, (-2.75, -1.75, -.06), (2.75, 1.85, 7.0), .024, (13000, 3800, 900, 260), ORO)

# ================================================================= bronces de las esquinas: sentadas, 3,1 m
def _sentada(P):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; ax = np.abs(x); Q = np.stack([ax, y, z], 1)
    d = funde(capsula(P, (0, -.05, 1.28), (0, 0, 2.02), .335, .29), elip(P, (0, .06, 1.30), (.50, .50, .33)), .12); d = funde(d, elip(P, (0, .0, 2.12), (.46, .235, .20)), .12); d = funde(d, elip(Q, (.15, .20, 1.93), (.15, .13, .14)), .10)
    d = funde(d, capsula(Q, (.22, .12, 1.32), (.28, .86, 1.34), .25, .225), .10); d = funde(d, capsula(Q, (.28, .87, 1.30), (.30, .98, .16), .225, .20), .08); fa = elip(P, (0, .82, .66), (.52, .33, .78)); d = funde(d, fa, .14)
    d = d - (pliegues(x * F(6.4) + onda(z * 2, 3) * F(.9), 5) - F(.4)) * F(.075) * paso(1.55, 1.15, z) - (pliegues(x * F(5) + z * F(2.6), 9) - F(.4)) * F(.045) * paso(1.4, 1.7, z)
    d = funde(d, cadena(P, [(.43, .0, 2.14), (.66, .22, 1.72), (.62, .74, 1.78)], [.155, .125, .080], .05), .08); d = funde(d, cadena(P, [(-.43, .0, 2.14), (-.68, .10, 1.66), (-.40, .52, 1.56)], [.155, .125, .080], .05), .08)
    d = np.minimum(d, capsula(P, (.62, .80, .45), (.62, .78, 2.75), .035)); d = np.minimum(d, elip(P, (.62, .78, 2.80), (.09, .05, .22)))
    for s, q in ((1, .62), (-1, .52)): d = funde(d, elip(P, (.62 * (s > 0) - .40 * (s < 0), q + .20 * (s > 0), 1.78 if s > 0 else 1.56), (.085, .085, .085)), .03)
    R = giro(6, 0, 0); c = (0, .06, 2.66); ca, _ = cabeza(P, c, .44, R, False, False); d = funde(d, capsula(P, (0, 0, 2.15), (0, .04, 2.50), .115, .085), .06); d = funde(d, ca, .01); d = funde(d, elip(P, (0, .02, 2.74), (.175, .21, .19)) , .02); d = funde(d, elip(P, (0, .28, .04), (.0, .0, .0)) if False else elip(P, (0, 1.10, .06), (.42, .20, .09)), .04)
    return np.minimum(np.maximum(d, F(.0) - z), cajaE(P, (0, -.22, .58), (.62, .52, .58), .03))
SENTADA = Escultura("sentada", _sentada, (-.95, -.85, -.02), (.95, 1.40, 3.10), .018, (3600, 1100, 300, 90), BR)

# ================================================================= los heroes de marmol, alrededor de la base de la columna
def _heroe(P):
    k = 3.1 / 8; q = P / F(k); x, y, z = q[:, 0], q[:, 1], q[:, 2]; Q = np.stack([np.abs(x), y, z], 1)
    d = funde(cadena(q, [(.42, .10, 4.1), (.46, .30, 2.1), (.48, .22, .35)], [.46, .34, .25], .1), cadena(q, [(-.42, -.05, 4.1), (-.46, -.05, 2.1), (-.50, -.18, .35)], [.46, .34, .25], .1), .08)   # calzon y botas
    d = funde(d, elip(q, (.50, .52, .16), (.24, .52, .20)), .1); d = funde(d, elip(q, (-.54, .12, .16), (.24, .52, .20)), .1); d = funde(d, np.maximum(capsula(Q, (.47, .1, 2.0), (.47, .1, 1.7), .40), np.abs(z - F(1.85)) - F(.14)), .04)
    T = [(2.2, 1.06, .80, -.05), (3.0, .98, .72, -.03), (4.2, .80, .58, 0), (4.8, .74, .54, 0), (5.5, .86, .58, .02), (6.1, .97, .55, 0), (6.5, .84, .46, -.02), (6.82, .38, .34, -.02), (7.3, .30, .30, 0)]
    le, an, _ = tunica(q, T, 1.4, 11, lambda w: F(.15) * paso(4.6, 3.4, w), 3); le = np.maximum(le, np.maximum(F(2.45) - z, z - F(7.0))); le = np.maximum(le, np.minimum(F(.62) * (F(4.5) - z) * F(-1) + F(0), F(0)) + (F(.16) + F(.10) * (F(4.4) - z)) * (z < 4.4) * (y > 0) - np.abs(x) * (z < 4.4) * (y > 0) - F(9) * ((z >= 4.4) | (y <= 0))); d = funde(d, le, .05)   # levita abierta adelante
    for i in range(4): d = funde(d, elip(Q, (.20, .60, 4.75 + .38 * i), (.055, .05, .055)), .02)
    ca = elip(q, (0, -.52, 3.7), (1.18, .52, 3.45)) - (pliegues(x * F(2.1) + z * F(.10), 13) - F(.4)) * F(.20); d = funde(d, np.maximum(ca, np.maximum(F(.5) - z, y - F(.05))), .12); d = funde(d, _anillo(q, (0, -.05, 6.72), .46, .17, (0, .25, 1)), .08)   # capa y cuello alto
    d = funde(d, cadena(q, [(.90, 0, 6.2), (1.28, .10, 4.95), (1.10, 1.05, 4.75)], [.31, .25, .17], .1), .12); d = funde(d, elip(q, (1.08, 1.22, 4.75), (.17, .22, .15)), .05); d = funde(d, cadena(q, [(-.90, 0, 6.2), (-1.30, -.12, 4.95), (-.95, .52, 4.25)], [.31, .25, .17], .1), .12); d = funde(d, elip(q, (-.88, .62, 4.12), (.17, .20, .17)), .05)
    d = np.minimum(d, funde(capsula(q, (-.92, .72, 4.2), (-.95, .60, .5), .06), elip(q, (-.92, .76, 4.42), (.10, .22, .10)), .05))   # el sable
    R = giro(-2, 0, 0); c, e = (0, .06, 7.48), 1.06; cr, _ = cabeza(q, c, e, R, False, False); w = ((q - E._v(*c)) @ np.asarray(R, F)) / F(e); lib = paso(-.04, .10, w[:, 1]) * paso(.03, -.03, np.abs(w[:, 0]) - F(.25)) * paso(.44, .37, w[:, 2]); pe = elip(w, (0, -.06, .12), (.350, .445, .400)) - (F(.030) + pliegues(w[:, 1] * F(5) + w[:, 2] * F(4), 6) * F(.05)) * (1 - lib) + F(.075) * lib
    d = funde(d, cr, .02); return funde(d, pe * F(e * .85), .02) * F(k)
HEROE = Escultura("heroe", _heroe, (-.72, -.62, -.02), (.72, .72, 3.2), .0155, (3000, 900, 240, 70), MAR)
# el leon, con el nino que lo lleva
def _leon(P, nino=True):
    x, y, z = P[:, 0], P[:, 1], P[:, 2]; Q = np.stack([np.abs(x), y, z], 1)
    d = capsula(P, (0, -1.25, 1.32), (0, .55, 1.36), .42, .52); d = funde(d, elip(P, (0, .62, 1.20), (.45, .55, .60)), .2); d = funde(d, elip(Q, (.24, -1.22, 1.10), (.25, .46, .50)), .15)
    d = funde(d, cadena(Q, [(.30, -1.25, .95), (.32, -1.00, .62), (.31, -1.44, .40), (.31, -1.30, .10)], [.24, .16, .105, .10], .04), .08); d = funde(d, elip(Q, (.31, -1.14, .08), (.14, .25, .09)), .04)
    d = funde(d, cadena(Q, [(.27, .72, 1.05), (.30, .66, .56), (.30, .80, .10)], [.21, .145, .115], .04), .08); d = funde(d, elip(Q, (.30, .94, .08), (.15, .26, .09)), .04)
    an = np.arctan2(x, z - F(1.74)); ro = np.sqrt(x * x + (z - F(1.74)) ** 2); m = elip(P, (0, .82, 1.66), (.55, .54, .72)) - (pliegues(an * F(4.6) + onda(y * F(4.2) + ro * F(2.5), 3) * F(1.6), 3, .8) - F(.35)) * F(.13) * paso(.18, .42, ro); m = funde(m, elip(P, (0, 1.05, 1.18), (.34, .36, .46)) - (pliegues(x * F(8) + onda(z * F(5), 5), 7) - F(.4)) * F(.07), .15); d = funde(d, m, .10)
    h = elip(P, (0, 1.32, 1.94), (.27, .34, .29)); h = funde(h, cajaE(P, (0, 1.64, 1.82), (.145, .18, .125), .07), .10); h = funde(h, elip(P, (0, 1.60, 1.66), (.12, .16, .07)), .04); h = funde(h, elip(P, (0, 1.825, 1.905), (.075, .045, .045)), .03); h = funde(h, capsula(Q, (.05, 1.56, 2.05), (.18, 1.47, 2.05), .05), .05); h = resta(h, elip(Q, (.125, 1.60, 1.985), (.05, .045, .032)), .03); h = resta(h, elip(P, (0, 1.80, 1.735), (.17, .12, .016)), .02); h = funde(h, elip(Q, (.25, 1.20, 2.22), (.095, .055, .11)), .04); d = funde(d, h, .05)
    d = funde(d, cadena(P, [(0, -1.62, 1.35), (.06, -1.95, 1.05), (.14, -2.05, .62), (.10, -2.20, .30)], [.08, .06, .05, .10], .03), .05); return np.minimum(d, figura(P, (.98, .95, 0), 1.75, der=(1.2, 1.0, 5.2), izq=(-1.8, .5, 5.0), sem=5)) if nino else d
LEON = Escultura("leon", _leon, (-.80, -2.45, -.02), (1.55, 2.0, 2.6), .019, (4200, 1200, 300, 80), BR)

_le = {}
def _texto(M, renglones, p, alto, entre, m, ancho):
    """Letras de bronce planas, en renglones centrados en p (miran a +Y)."""
    if M.q > 1: return
    ru = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
    for i, t in enumerate(renglones):
        k = (t, 3 if M.q == 0 else 1)
        if k not in _le:
            c = bpy.data.curves.new("le", "FONT"); c.body = t; c.size = 1; c.resolution_u = k[1]; c.space_character = 1.08
            if os.path.exists(ru): c.font = bpy.data.fonts.load(ru, check_existing=True)
            o = bpy.data.objects.new("le", c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles(); V = np.array([v.co[:] for v in me.vertices]); I = np.array([w.vertices[:] for w in me.loop_triangles]); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me); T = V[I]; T[..., 0] -= (V[:, 0].min() + V[:, 0].max()) / 2; T[..., 1] -= .33; _le[k] = (T, np.ptp(V[:, 0]))
        T, w = _le[k]; e = min(alto / .66, ancho / w); z = p[2] + (len(renglones) / 2 - .5 - i) * entre * alto; Q = np.stack([p[0] - T[..., 0] * e, np.full(T.shape[:2], p[1]), z + T[..., 1] * e], -1); s = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])[:, 1]; Q[s < 0] = Q[s < 0][:, ::-1]; Q = Q[np.abs(s) > 1e-9]; N = np.zeros_like(Q); N[..., 1] = 1; M._add(Q, N, Q[..., (0, 2)].copy(), m, .1)
def angel(M):
    # gradas redondas: 9 de antes y 14 que se agregaron porque la ciudad se hunde y el monumento no
    n = 23; R0, R1, alto = 18.6, 12.2, 3.45
    if M.q == 0:
        P = [(R0 + .05, -2.5)]
        for i in range(n): r = R0 - (R0 - R1) * i / n; P += [(r, alto * i / n), (r, alto * (i + 1) / n)]
        M.torno(P, "piedra_piso", 72, arista=20)
    else: M.torno([(R0, -2.5), (R0, .0), (R1, alto)], "piedra_piso", (72, 44, 28, 14)[min(M.q, 3)], arista=20)
    M._poli([(R1 * math.cos(TAU * i / 48), R1 * math.sin(TAU * i / 48)) for i in range(48)] if M.q < 2 else [(R1 * math.cos(TAU * i / 16), R1 * math.sin(TAU * i / 16)) for i in range(16)], alto, 1, "piedra_piso")
    z = alto
    # pedestal: cuerpo cuadrado con las esquinas adelantadas
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = (sx * 5.35, sy * 5.35); M.caja((c[0] - 1.75, c[1] - 1.75, z), (c[0] + 1.75, c[1] + 1.75, z + .7), PI_, "z", ch=0); M.caja((c[0] - 1.45, c[1] - 1.45, z + .7), (c[0] + 1.45, c[1] + 1.45, z + 2.7), PI_, "zZ", ch=0); cornisa(M, 1.45, 1.45, [(0, z + 2.7), (.22, z + 2.82), (.22, z + 3.0), (-.05, z + 3.08)], PI_, c); techo(M, 1.40, 1.40, z + 3.08, PI_, c)
            with M.en((c[0], c[1], z + 3.06), rz=math.degrees(math.atan2(-sx, sy))): SENTADA.en(M, .03)
    q = lambda h, h2, a: [(-h, -h2, a), (h, -h2, a), (h, h2, a), (-h, h2, a)]; H = 4.55
    M.caja((-H - .5, -H - .5, z), (H + .5, H + .5, z + 1.1), PI_, "z", ch=0); cornisa(M, H, H, [(0, z + 1.1), (0, z + 5.9), (.30, z + 6.1), (.30, z + 6.35), (.62, z + 6.55), (.62, z + 6.85), (-.6, z + 7.0)], PI_); techo(M, H - .6, H - .6, z + 7.0, PI_)
    def cara():
        with M.hasta(2): M.caja((-2.6, H - .02, z + 2.1), (2.6, H + .10, z + 5.1), MAR, "y", ch=0)
        with M.hasta(1):
            for i in range(3):   # guirnaldas colgadas de la cornisa
                x0 = -4.05 + 2.7 * i; n = 8 if M.q == 0 else 4; M.tubo([(x0 + 2.7 * j / n, H + .14, z + 5.78 - .62 * (1 - (2 * j / n - 1) ** 2)) for j in range(n + 1)], [.075 + .06 * (1 - (2 * j / n - 1) ** 2) for j in range(n + 1)], PI_, 6)
            for i in range(4): M.esfera((-4.05 + 2.7 * i, H + .10, z + 5.78), .16, PI_, 8, esc=(1, .7, 1))
    giros4(M, cara)
    _texto(M, ["LA NACI\u00d3N", "A LOS H\u00c9ROES", "DE LA INDEPENDENCIA"], (0, H + .115, z + 3.62), .40, 1.62, BR, 4.7)
    with M.hasta(1):   # en las otras caras, una corona de laurel
        for i in range(1, 4):
            with M.en((0, 0, 0), rz=90 * i):
                M.toro((0, H + .16, z + 3.6), .78, .105, BR, 24, 6, eje=(0, 1, 0))
                with M.hasta(0):
                    for j in range(22):
                        t = TAU * (j + .5) / 22; g = 1 if j < 11 else -1; c_, s_ = math.sin(t), -math.cos(t); u = np.array((c_, 0, s_)); v = np.array((math.cos(t), 0, math.sin(t))) * g; o = np.array((0, H + .24, z + 3.6)) + u * .78
                        for e in (-1, 1): M.tri(tuple(o - v * .05), tuple(o + v * .10 + u * e * .05), tuple(o + v * .20 + u * e * .20 + np.array((0, .05, 0))), BR, n=(0, 1, 0))
    with M.en((0, 9.4, alto)): M.caja((-1.1, -2.3, 0), (1.6, 1.9, .55), PI_, "z", ch=0);
    with M.en((0, 9.4, alto + .54)): LEON.en(M, .03)
    # zocalo de la columna, con los heroes
    z += 7.0; M.torno([(3.35, z), (3.35, z + .55), (3.05, z + .62), (3.05, z + 1.05), (2.55, z + 1.15), (2.55, z + 1.5)], PI_, 40, arista=25)
    for a, r, h in ((0, 3.72, .0), (62, 3.55, 0), (-62, 3.55, 0), (137, 3.55, 0), (-137, 3.55, 0)):
        t = math.radians(a); x, y = r * math.sin(t), r * math.cos(t)
        with M.en((x, y, z), rz=-a): M.caja((-.55, -.55, -.3), (.55, .55, .5 + (.55 if a == 0 else 0)), PI_, "z", ch=0)
        with M.en((x, y, z + .5 + (.55 if a == 0 else 0)), rz=-a):
            HEROE.en(M, .03)
            if a == 0:   # el del medio lleva la bandera
                M.barra((.42, .47, .3), (.50, .40, 4.35), .035, MAR, 6)
                with M.hasta(1):
                    n = 7; L = [[(.50 + .20 * f * math.sin(f * 5 + g * 1.5) + .55 * f, .40 - .30 * f + .12 * math.sin(f * 7 + g), 4.25 - 1.35 * g - .75 * f * f) for g in (0, .33, .66, 1)] for f in (i / n for i in range(n + 1))]; M.loft(L, MAR, cerrado=False, liso=70); M.loft([q[::-1] for q in L], MAR, cerrado=False, liso=70)
    # fuste: tambor con guirnaldas, anillos con los nombres y palmas
    P = [(2.55, z + 1.5), (2.62, z + 1.7), (2.50, z + 1.95), (2.22, z + 2.1), (2.10, z + 2.4), (2.06, z + 6.6), (2.20, z + 6.7), (2.20, z + 7.05), (1.98, z + 7.2)]
    zf, zt, r0, r1 = z + 7.2, z + 24.6, 1.94, 1.66
    for k in range(4):
        a, b = zf + (zt - zf) * (k / 4), zf + (zt - zf) * ((k + 1) / 4); ra, rb = r0 + (r1 - r0) * k / 4, r0 + (r1 - r0) * (k + 1) / 4; P += [(ra, a + .02), (rb, b - .62), (rb + .13, b - .55), (rb + .13, b - .12), (rb, b - .05)]
    M.torno(P if M.q < 2 else [(2.55, z + 1.5), (2.08, z + 2.3), (2.08, z + 7.1), (r0, zf), (r1, zt)], PI_, 40, arista=25)
    with M.hasta(1):
        for k in range(8):
            t0, t1 = TAU * k / 8, TAU * (k + 1) / 8; f = lambda u, zz, r: ((r) * math.sin(t0 + (t1 - t0) * u), (r) * math.cos(t0 + (t1 - t0) * u), zz)
            M.tubo([f(0, z + 6.0, 2.14), f(.25, z + 5.45, 2.20), f(.5, z + 5.25, 2.22), f(.75, z + 5.45, 2.20), f(1, z + 6.0, 2.14)], .13, MAR, 6, .6, 3); M.tubo([f(0, z + 6.1, 2.16), f(0, z + 3.4, 2.14)], .10, MAR, 5)
        with M.hasta(0):
            for k in range(3):
                za = zf + (zt - zf) * k / 4; rr = r0 + (r1 - r0) * (k + .3) / 4
                for i in range(6):
                    t = TAU * (i + .5 * (k % 2)) / 6; u = np.array((math.sin(t), math.cos(t), 0)); v = np.array((math.cos(t), -math.sin(t), 0)); L = [(u * (rr + .02) + v * (.05 * math.sin(j * 1.3)), za + .5 + j * .28) for j in range(9)]
                    for j, (p, zz) in enumerate(L[:-1]):
                        for s in (-1, 1): p0 = p + np.array((0, 0, zz)); p1 = p0 + v * s * .26 + u * .05 + np.array((0, 0, .24)); M.tri(tuple(p0 + np.array((0, 0, .13))), tuple(p0 - np.array((0, 0, .02))), tuple(p1), PI_, n=tuple(u))
    # capitel: campana, dos vueltas de hojas, cuatro aguilas y el mirador
    M.torno([(r1, zt), (r1 + .16, zt + .08), (r1 + .16, zt + .26), (r1 - .04, zt + .34), (r1 + .02, zt + 1.3), (r1 + .42, zt + 2.2), (r1 + .62, zt + 2.5)] if M.q < 2 else [(r1, zt), (r1, zt + 1.2), (r1 + .62, zt + 2.5)], PI_, 40, arista=30)
    with M.hasta(1):
        for v, (za, h, sal, n_) in enumerate(((zt + .36, 1.05, .30, 12), (zt + 1.0, 1.35, .46, 12))):
            for i in range(n_):
                t = TAU * (i + .5 * v) / n_; u = np.array((math.sin(t), math.cos(t), 0)); w = np.array((math.cos(t), -math.sin(t), 0)); S_ = []
                for g, (e, o, a) in enumerate(((0, .02, .30), (.45, .06, .34), (.80, .16, .26), (1.0, .32, .10), (.93, .42, .03))): p = u * (r1 + .02 + o * sal / .32 + .10 * v * e) + np.array((0, 0, za + h * e)); S_.append([tuple(p - w * a), tuple(p + u * .07), tuple(p + w * a)])
                M.loft(S_, PI_, cerrado=False, liso=60)
    A = 2.55; za = zt + 2.5; M.caja((-A, -A, za), (A, A, za + .45), PI_, ch=0); cornisa(M, A, A, [(0, za + .45), (.22, za + .55), (.22, za + .75), (-.05, za + .82)], PI_); techo(M, A - .05, A - .05, za + .82, PI_)
    for i in range(4):
        with M.en((0, 0, 0), rz=45 + 90 * i):   # las aguilas, con las alas abiertas
            y0 = 2.55
            with M.hasta(2): M.esfera((0, y0, zt + 1.55), .42, PI_, 10, esc=(.8, .9, 1.45)); M.esfera((0, y0 + .16, zt + 2.2), .20, PI_, 8)
            for s in (-1, 1): M.loft([[(s * .15, y0 + .02, zt + 1.85), (s * .15, y0 + .02, zt + 1.05)], [(s * .75, y0 - .12, zt + 2.35), (s * .70, y0 - .12, zt + 1.05)], [(s * 1.20, y0 - .42, zt + 2.42), (s * 1.12, y0 - .42, zt + 1.35)]], PI_, cerrado=False, liso=60)
    with M.hasta(1):   # la baranda del mirador
        B = A - .12; zb = za + .82
        for h in (.35, .95):
            for s in (-1, 1): M.barra((-B, s * B, zb + h), (B, s * B, zb + h), .045, BR, 6); M.barra((s * B, -B, zb + h), (s * B, B, zb + h), .045, BR, 6)
        with M.hasta(0):
            for i in range(-4, 5):
                for s in (-1, 1): M.barra((i * B / 4, s * B, zb), (i * B / 4, s * B, zb + .95), .035, BR, 5); M.barra((s * B, i * B / 4, zb), (s * B, i * B / 4, zb + .95), .035, BR, 5)
    zc = za + .82; M.torno([(1.45, zc), (1.45, zc + .25), (1.18, zc + .4), (1.05, zc + 1.5), (1.22, zc + 1.62), (1.22, zc + 1.82), (.55, zc + 1.95)], PI_, 28, arista=30); M.esfera((0, 0, zc + 2.12), .52, ORO, 20)
    with M.en((0, .02, zc + 2.55)): VICTORIA.en(M, .04)
    alumbra(M, [((9 * a, 9 * b, 4.2), 1.0, 16) for a in (-1, 1) for b in (-1, 1)] + [((6 * a, 6 * b, 11.5), .9, 26) for a in (-1, 1) for b in (-1, 1)] + [((0, 5, zc + .5), .9, 9), ((4, -3, zc + .5), .8, 9), ((-4, -3, zc + .5), .8, 9)], .06)
def angel_cuerpos():
    """Lo que frena: las gradas por tramos, el pedestal y la columna."""
    r = lambda R, n=8: [round(R * f(TAU * (i + .5) / n), 2) for i in range(n) for f in (math.cos, math.sin)]
    return [[-1, round(3.45 * (i + 1) / 6, 2)] + r(18.6 - 6.4 * i / 6, 12) for i in range(6)] + [[3.45, 6.5, -7.1, -7.1, 7.1, 7.1], [3.45, 10.4, -5, -5, 5, 5], [10.4, 17.6, -2.6, -2.6, 2.6, 2.6], [17.6, 35, -1.9, -1.9, 1.9, 1.9], [35, 38.4, -2.7, -2.7, 2.7, 2.7], [38.4, 46, -1, -1, 1, 1]]

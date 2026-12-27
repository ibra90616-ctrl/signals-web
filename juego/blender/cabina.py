#!/usr/bin/env python3
"""Lo que se ve desde el asiento (paquete "cabina"):
  auto_cifra_0 .. 9, _R, _N, _D, _guion   numeros de las pantallas: planos, mirando a +Z, de 1 m de alto (el juego los achica), centrados en su celda y apoyados en y = 0
  auto_torogoz__pantalla                  la pantalla del Torogoz: cuentavueltas, nafta, carga de la bateria y rotulos. Ejes: +X derecha del que maneja, +Y arriba, +Z hacia el; origen en el eje del cuentavueltas
  auto_torogoz__aguja, __aguja_chica      agujas apuntando a +Y con su eje en el origen
  <persona>__puno_i, __puno_d             manos cerradas alrededor del aro del volante. Marco de la mano de personas.py (muneca en el origen, pulgar +Y, dedos -Z); el enganche "agarre" es el centro del aro
Uso:  cabina.py [ver]      (ver: hoja de contacto en vez de exportar)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import personas as G
import ignis_bl as B
import centro as C
from centro import *
V3 = lambda x, y, z: np.array((x, y, z), float)
FUENTES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "fuentes"); _fu, _pl = {}, {}
def _plano(texto, fuente, res):
    """Triangulos de un texto: mayusculas de 1 de alto, apoyado en y = 0, desde x = 0."""
    k = (texto, fuente, res)
    if k not in _pl:
        if fuente not in _fu: _fu[fuente] = bpy.data.fonts.load(os.path.join(FUENTES, fuente + ".ttf"))
        c = bpy.data.curves.new("l", "FONT"); c.font = _fu[fuente]; c.body = texto; c.size = 1; c.resolution_u = res; o = bpy.data.objects.new("l", c); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); me.calc_loop_triangles()
        V = np.array([v.co[:] for v in me.vertices]); I = np.array([t.vertices[:] for t in me.loop_triangles]); bpy.data.objects.remove(o); bpy.data.curves.remove(c); bpy.data.meshes.remove(me); P = V[I]; q = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 2]; P = P[np.abs(q) > 1e-10]; q = q[np.abs(q) > 1e-10]; P[q < 0] = P[q < 0][:, ::-1]; _pl[k] = P
    return _pl[k]
def letras(A, texto, x, y, alto, m, z=.0006, fuente="barlowc_semi", al=0, res=2, celda=0):
    """al: -1 desde x, 0 centrado, 1 hasta x. celda: centra en una celda (los numeros no bailan)."""
    H = _plano("H", fuente, res); e = alto / np.ptp(H[..., 1]); P = _plano(texto, fuente, res) * e; a, b = P[..., 0].min(), P[..., 0].max(); P = P + V3(x - (a if al < 0 else b if al > 0 else (a + b) / 2), y, z); N = np.zeros_like(P); N[..., 2] = 1; A._add(P, N, P[..., :2].copy(), m, 0)
def raya(A, x0, y0, x1, y1, w, m, z=.0004): d = V3(x1 - x0, y1 - y0, 0); d /= np.linalg.norm(d); t = V3(-d[1], d[0], 0) * w / 2; a, b = V3(x0, y0, z), V3(x1, y1, z); A.cuad(a - t, b - t, b + t, a + t, m, n=(0, 0, 1))
def arco(A, cx, cy, r0, r1, a0, a1, m, z=.0004, n=0):
    """Angulos en grados desde las 12, positivos en sentido horario."""
    n = n or max(2, int(abs(a1 - a0) / 7)); X = [(90 - a0 - (a1 - a0) * i / n) * RAD for i in range(n + 1)]
    for a, b in zip(X, X[1:]): A.cuad(*(V3(cx + r * math.cos(t), cy + r * math.sin(t), z) for t, r in ((a, r0), (b, r0), (b, r1), (a, r1))), m, n=(0, 0, 1))
def reloj(A, cx, cy, r, a0, a1, n, sub, largo, ancho, m, z=.0004):
    for i in range(n * sub + 1): g = i % sub == 0; a = (90 - a0 - (a1 - a0) * i / (n * sub)) * RAD; q = r - (largo if g else largo * .55); raya(A, cx + q * math.cos(a), cy + q * math.sin(a), cx + r * math.cos(a), cy + r * math.sin(a), ancho if g else ancho * .55, m, z)
BL, RO, CE = "pantalla_clara", "pantalla_roja", "pantalla"
def pantalla():
    """La pantalla mide 32 x 11,5 cm; el cuentavueltas va en el medio, 6 mm arriba del centro."""
    A = Masa(); R = .0500; NG = "plastico_negro"
    # cuentavueltas: 0 a 10 mil en 270 grados; corta a 9250
    A.torno([(R + .0016, -.0012), (R + .0016, .0008), (R + .0004, .0014), (R - .0006, .0004)], "cromado", 72, bd=0); arco(A, 0, 0, R - .0042, R - .0010, 114.75, 135, RO, n=6); arco(A, 0, 0, R - .0014, R - .0008, -135, 114.75, BL, n=48); reloj(A, 0, 0, R - .0018, -135, 135, 10, 5, .0056, .0011, BL)
    for i in range(11): a = (90 + 135 - 27 * i) * RAD; q = .0362 if i < 10 else .0356; letras(A, str(i), q * math.cos(a), q * math.sin(a) - .0036, .0072, BL if i < 9 else RO, fuente="barlowc_negrita")
    letras(A, "x1000", 0, .0205, .0030, CE); letras(A, "rpm", 0, .0160, .0030, CE)
    # nafta, a la izquierda
    x, y, r = -.0985, .0045, .0270; A.torno([(r + .0011, -.0012), (r + .0011, .0006), (r + .0002, .0010), (r - .0004, .0003)], "cromado", 48, c=(x, y, 0), bd=0); reloj(A, x, y, r - .0012, -60, 60, 4, 2, .0042, .0009, BL); arco(A, x, y, r - .0030, r - .0012, -60, -45, RO, z=.0003, n=3); letras(A, "E", x - .0175, y + .0035, .0048, BL); letras(A, "F", x + .0175, y + .0035, .0048, BL); letras(A, "NAFTA", x, y - .0165, .0034, CE)
    # el surtidor
    for a in ((-.0030, -.0098, .0012, -.0098), (-.0030, -.0028, .0012, -.0028), (-.0030, -.0058, .0012, -.0058)): raya(A, x + a[0], y + a[1], x + a[2], y + a[3], .0008, BL)
    for a in ((-.0030, -.0102, -.0030, -.0024), (.0012, -.0102, .0012, -.0024), (.0032, -.0090, .0032, -.0044), (.0012, -.0090, .0032, -.0090), (.0020, -.0030, .0032, -.0044)): raya(A, x + a[0], y + a[1], x + a[2], y + a[3], .0008, BL)
    # velocidad, a la derecha: los numeros los pone el juego en (.0985, .0010)
    letras(A, "km/h", .0985, -.0125, .0048, BL); raya(A, .0650, -.0190, .1320, -.0190, .0005, CE)
    # carga y descarga de la bateria: una barra abajo de cada lado
    for s, t in ((-1, "CARGA"), (1, "IMPULSO")): letras(A, t, s * .0985, -.0300, .0032, CE); [raya(A, s * .0985 - .0225 + .0050 * i, -.0375, s * .0985 - .0190 + .0050 * i, -.0375, .0045, CE if i < (6 if s < 0 else 4) else "plastico_gris") for i in range(10)]
    letras(A, "21°C", -.1420, .0360, .0040, BL, al=-1); letras(A, "TRACCIÓN", .1420, .0360, .0032, CE, al=1); return A
def aguja(L, w, cubo, m=RO):
    A = Masa(); z = .0024; P = [(-w * k, y, z) for y, k in ((-L * .20, .8), (0, .8), (L * .96, .30), (L, .06))]
    for (x0, y0, _), (x1, y1, _) in zip(P, P[1:]): A.cuad((x0, y0, z), (-x0, y0, z), (-x1, y1, z), (x1, y1, z), m, n=(0, 0, 1))
    if cubo: A.torno([(cubo, .0010), (cubo, z + .0014), (cubo * .82, z + .0022), (0, z + .0024)], "plastico_negro", 24, bd=0)
    return A
def cifra(t):
    A = Masa()
    if t == "guion": A.cuad((-.17, .43, 0), (.17, .43, 0), (.17, .55, 0), (-.17, .55, 0), BL, n=(0, 0, 1))
    else: letras(A, t, 0, 0, 1, BL, z=0, fuente="barlowc_negrita", res=3)
    return A
# ---- Manos cerradas. El aro (radio 17 mm) corre a lo largo de +Y y pasa por AGARRE; el pulgar lo abraza por el lado del que maneja
AGARRE = (-.0355, .002, -.0834); DOBLA = ((63, 64, 46), (70, 71, 52), (63, 66, 54), (50, 52, 52))      # DOBLA: grados de cada nudillo, ajustados para que los dedos apoyen en el aro sin meterse
PULGAR = (((-.004, .020, -.026), .0135), ((-.0180, .0400, -.0495), .0118), ((-.0375, .0430, -.0563), .0102), ((-.0580, .0385, -.0650), .0086))
def punos(nombre, H, piel="piel", e=1.0, **q):
    X = G.nueva(nombre, H, **q); k = X.k * e * .985; viejo = G.PULGAR, G.FALANGES; G.PULGAR = PULGAR; G.FALANGES = tuple((*f[:4], d, f[5]) for f, d in zip(viejo[1], DOBLA)); r = []
    for l, s in G.LADOS:
        M = G.mano_campo(s, k); M.loft([(-.012, .021 * k, .0285 * k, .0285 * k), (.006, .0215 * k, .0275 * k, .0275 * k)], k=.008); M.esfera((0, 0, .004 * k), .0252 * k, k=.010); o = G.forma(M, .0013, 1700, piel, G.uv_caja(), en=.0007)
        r.append(Pieza(f"{nombre}__puno_{l}", [o], [("agarre", (AGARRE[0] * s * k, AGARRE[1] * k, AGARRE[2] * k))], lods=(.40, .12), ao=.05))
    G.PULGAR, G.FALANGES = viejo; return r
def construir():
    limpiar(); r = [Pieza("auto_cifra_" + t, [cifra(t).objeto("auto_cifra_" + t)], lods=(), ao=0) for t in [str(i) for i in range(10)] + ["R", "N", "D", "guion"]]
    for n, M in (("pantalla", pantalla()), ("aguja", aguja(.0440, .0011, .0085)), ("aguja_chica", aguja(.0225, .0008, .0036))): n = "auto_torogoz__" + n; r.append(Pieza(n, [M.objeto(n)], lods=(), ao=0))
    r[-3].e = [("aguja_rpm", (0, 0, 0)), ("aguja_nafta", (-.0985, .0045, 0)), ("cifras_vel", (.0985, .0010, .0008), Quaternion(), .021), ("cifra_marcha", (0, -.0320, .0008), Quaternion(), .016)]; return r + punos("vecino_a", 1.68, e=.97, hombro=.160, cadera=.079, cab=.995)
def ver(P, archivo):
    """Hoja rapida: la pantalla de frente y los dos punos desde tres lados, con un aro de prueba."""
    e = bpy.context.scene; O = []; y = 0
    for p in P: p.o.hide_render = True
    def pone(o, M): c = bpy.data.objects.new("v", o.data); e.collection.objects.link(c); c.matrix_world = M; O.append(c)
    D = {p.n: p for p in P}; E = 9.0
    for n in ("pantalla", "aguja", "aguja_chica"): pone(D["auto_torogoz__" + n].o, Matrix.Translation(((-.0985 if n == "aguja_chica" else 0) * E, 0, .55 + (.0045 if n == "aguja_chica" else 0) * E)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Scale(E, 4))
    for i, t in enumerate("128"): pone(D["auto_cifra_" + t].o, Matrix.Translation(((.0985 + (i - 1) * .0125) * E, -.01, .55 + .001 * E)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Scale(.021 * E, 4))
    pone(D["auto_cifra_D"].o, Matrix.Translation((0, -.01, .55 - .032 * E)) @ Matrix.Rotation(math.pi / 2, 4, "X") @ Matrix.Scale(.016 * E, 4))
    for i, (l, a, b) in enumerate((("d", 0, 90), ("d", 60, 90), ("d", 180, 90), ("i", 0, 90), ("d", 0, 180))):
        p = D["vecino_a__puno_" + l]; g = Vector(p.e[0][1]); M = Matrix.Translation((-1.25 + i * .62, 0, -.55)) @ Matrix.Rotation(math.radians(a), 4, "Z") @ Matrix.Rotation(math.radians(b), 4, "X") @ Matrix.Scale(3.4, 4) @ Matrix.Translation(-g); pone(p.o, M); bpy.ops.mesh.primitive_cylinder_add(radius=.0165, depth=.24, vertices=32); c = bpy.context.object; c.matrix_world = M @ Matrix.Translation(g) @ Matrix.Rotation(math.pi / 2, 4, "X"); O.append(c)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); e.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = 3.3; cam.location = (0, -12, 0); cam.rotation_euler = (math.pi / 2, 0, 0); e.camera = cam; li = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); li.data.energy = 3; li.rotation_euler = (math.radians(50), 0, math.radians(-38)); e.collection.objects.link(li)
    w = e.world or bpy.data.worlds.new("w"); e.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.35, .38, .42, 1); e.render.engine = "CYCLES"; e.render.resolution_x, e.render.resolution_y = 1500, 1000; e.cycles.samples = 12; e.cycles.use_denoising = True; e.render.filepath = archivo; e.render.image_settings.file_format = "JPEG"; bpy.ops.render.render(write_still=True)
if __name__ == "__main__":
    P = construir()
    for p in P: p.o.data.calc_loop_triangles(); print(f"{p.n:34s} {len(p.o.data.loop_triangles):6d}")
    if sys.argv[1:2] == ["ver"]: ver(P, sys.argv[2])
    else: exportar("cabina", P)

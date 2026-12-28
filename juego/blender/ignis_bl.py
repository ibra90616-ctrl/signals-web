"""Biblioteca de modelado para Blender: piezas procedurales con UV en metros, sombreado por angulo,
oclusion ambiental horneada con Cycles, niveles de detalle y exportacion al formato .imp del motor Ignis.

Convenciones: metros, Z arriba, eje del cohete en +Z. Materiales por nombre (datos/materiales.json).
Capa de vertices 'zona' (0..1): cuanto se estira ese vertice en piezas de largo variable.
"""
import bpy, bmesh, math, json, os, struct, zlib, time, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAU = math.tau
_mats = {}

def limpiar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    s = bpy.context.scene
    s.render.engine = "CYCLES"; s.cycles.device = "CPU"; s.render.threads_mode = "FIXED"; s.render.threads = int(os.environ.get("HILOS", "3"))
    s.world = bpy.data.worlds.new("m")

VEJEZ = float(os.environ.get("VEJEZ", "0.55"))  # desgaste de la vista previa (el del juego lo hace el sombreador)
def _envejecer(nt, b, clase):
    """Aproximacion del desgaste del motor para los renders de revision: mugre, manchas y aristas peladas."""
    N, K = nt.nodes, nt.links; co = b.inputs["Base Color"]; ru = b.inputs["Roughness"]
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, .45); K.new(tc.outputs["Generated"], mp.inputs["Vector"])
    def ruido(esc, det):
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = esc; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = .68; K.new(mp.outputs["Vector"], n.inputs["Vector"]); return next(o for o in n.outputs if o.name in ("Fac", "Factor", "Value") or o.type == "VALUE")
    def rango(v, a, c, m=1.0): r = N.new("ShaderNodeMapRange"); K.new(v, r.inputs["Value"]); r.inputs["From Min"].default_value = a; r.inputs["From Max"].default_value = c; r.inputs["To Max"].default_value = m; return next(o for o in r.outputs if o.enabled)
    def mezclar(f, color, modo="MIX"):
        x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = modo; K.new(f, x.inputs["Factor"]); a = next(i for i in x.inputs if i.name == "A" and i.type == "RGBA"); c = next(i for i in x.inputs if i.name == "B" and i.type == "RGBA"); c.default_value = (*color, 1)
        if co.links: K.new(co.links[0].from_socket, a)
        else: a.default_value = co.default_value
        K.new(next(o for o in x.outputs if o.type == "RGBA"), co)
    v = VEJEZ; n1, n2 = ruido(5, 9), ruido(22, 6)
    mezclar(rango(n1, .47, .74, .85 * v), {2: (.42, .38, .33), 3: (.30, .15, .07), 6: (.55, .50, .44), 5: (.45, .34, .22), 9: (.45, .38, .30)}.get(clase, (.30, .26, .21)), "MULTIPLY")
    if clase in (1, 3, 4, 5, 8):
        g = N.new("ShaderNodeNewGeometry"); bv = N.new("ShaderNodeBevel"); bv.samples = 3; bv.name = "borde"; bv.inputs["Radius"].default_value = .012; dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; K.new(bv.outputs["Normal"], dt.inputs[0]); K.new(g.outputs["Normal"], dt.inputs[1])
        iv = N.new("ShaderNodeMath"); iv.operation = "SUBTRACT"; iv.inputs[0].default_value = 1; K.new(dt.outputs["Value"], iv.inputs[1]); m = N.new("ShaderNodeMath"); m.operation = "MULTIPLY"; K.new(iv.outputs[0], m.inputs[0]); K.new(rango(n2, .36, .66), m.inputs[1])
        mezclar(rango(m.outputs[0], .015, .05, min(1, 1.6 * v)), {1: (.36, .35, .33), 3: (.24, .11, .05), 4: (.62, .61, .58), 5: (.62, .52, .38), 8: (.30, .30, .31)}[clase])
    a = N.new("ShaderNodeMath"); a.operation = "MULTIPLY_ADD"; a.use_clamp = True; K.new(rango(n1, .4, .75, .35 * v), a.inputs[0]); a.inputs[1].default_value = 1
    if ru.links: K.new(ru.links[0].from_socket, a.inputs[2])
    else: a.inputs[2].default_value = ru.default_value
    K.new(a.outputs[0], ru)

def _radio_borde(r):
    for m in _mats.values():
        q = m.node_tree.nodes.get("borde")
        if q: q.inputs["Radius"].default_value = r

def _defs():
    if not hasattr(_defs, "d"):
        _defs.d = json.load(open(os.path.join(RAIZ, "datos", "materiales.json"), encoding="utf8"))
    return _defs.d

def mat(nombre):
    """Material de Blender equivalente al del motor (para verlo en el .blend)."""
    if nombre in _mats: return _mats[nombre]
    d = _defs()["materiales"].get(nombre)
    if d is None: raise KeyError(f"material desconocido: {nombre}")
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    h = d.get("color", "ffffff"); lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    rgb = [lin(int(h[i:i + 2], 16) / 255) * d.get("brillo", 1) for i in (0, 2, 4)]
    capa = d.get("capa", "liso"); f = os.path.join(RAIZ, "datos", "texturas", "mat", capa)
    esc = 1.0 / d.get("tam", 1.0)
    if os.path.exists(f + "_c.jpg"):
        tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (esc, esc, esc)
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(f + "_c.jpg", check_existing=True); nt.links.new(mp.outputs["Vector"], t.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 1.0
        nt.links.new(t.outputs["Color"], mx.inputs["A"]); mx.inputs["B"].default_value = (*rgb, 1); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        tm = nt.nodes.new("ShaderNodeTexImage"); tm.image = bpy.data.images.load(f + "_m.jpg", check_existing=True); tm.image.colorspace_settings.name = "Non-Color"; nt.links.new(mp.outputs["Vector"], tm.inputs["Vector"])
        sp = nt.nodes.new("ShaderNodeSeparateColor"); nt.links.new(tm.outputs["Color"], sp.inputs["Color"])
        r = nt.nodes.new("ShaderNodeMath"); r.operation = "MULTIPLY"; r.inputs[1].default_value = d.get("rug", 1.0); r.use_clamp = True
        nt.links.new(sp.outputs["Red"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Roughness"])
        if d.get("metal", -1) < 0: nt.links.new(sp.outputs["Green"], b.inputs["Metallic"])
        else: b.inputs["Metallic"].default_value = d["metal"]
        tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(f + "_n.jpg", check_existing=True); tn.image.colorspace_settings.name = "Non-Color"; nt.links.new(mp.outputs["Vector"], tn.inputs["Vector"])
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = d.get("relieve", 1.0); nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    else:
        b.inputs["Base Color"].default_value = (*rgb, 1); b.inputs["Roughness"].default_value = min(1, d.get("rug", 0.6)); b.inputs["Metallic"].default_value = max(0, d.get("metal", 0))
    if "calco" in d.get("marcas", []):
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.join(RAIZ, "datos", "texturas", "calcos.png"), check_existing=True); uvn = nt.nodes.new("ShaderNodeUVMap"); nt.links.new(uvn.outputs["UV"], t.inputs["Vector"])
        for l in list(b.inputs["Base Color"].links): nt.links.remove(l)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"]); nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if d.get("vejez") and VEJEZ > 0: _envejecer(nt, b, d["vejez"])
    if "vidrio" in d.get("marcas", []): b.inputs["Transmission Weight"].default_value = 0.9; b.inputs["Roughness"].default_value = 0.05
    if d.get("emision", 0) > 0: b.inputs["Emission Color"].default_value = (*rgb, 1); b.inputs["Emission Strength"].default_value = d["emision"]
    m.diffuse_color = (*rgb, 1); _mats[nombre] = m
    return m

# ---------------------------------------------------------------- mallas
def obj(nombre, verts, caras, material, uvs=None, zona=None, mascara=None, suave=40, cerrar=False):
    """Crea un objeto. uvs: por esquina (lista paralela a caras). material: nombre o lista por cara."""
    me = bpy.data.meshes.new(nombre); me.from_pydata([tuple(v) for v in verts], [], caras); me.update()
    o = bpy.data.objects.new(nombre, me); bpy.context.collection.objects.link(o)
    if isinstance(material, str): me.materials.append(mat(material))
    else:
        ns = [];
        for m in material:
            if m not in ns: ns.append(m); me.materials.append(mat(m))
        me.polygons.foreach_set("material_index", [ns.index(m) for m in material])
    uv = me.uv_layers.new(name="UV")
    if uvs is not None:
        a = np.array([c for f in uvs for c in f], np.float32).reshape(-1); uv.data.foreach_set("uv", a)
    else: caja_uv(o)
    if zona is not None: _attr(me, "zona", zona)
    if mascara is not None: _attr(me, "mascara", mascara)
    sombreado(o, suave); return o

def _attr(me, n, v):
    a = me.attributes.get(n) or me.attributes.new(n, "FLOAT", "POINT")
    v = np.broadcast_to(np.asarray(v, np.float32), (len(me.vertices),)); a.data.foreach_set("value", v.copy())

_calcos = None
def _calco_uv(n):
    global _calcos
    if _calcos is None: _calcos = json.load(open(os.path.join(RAIZ, "datos", "calcos.json"), encoding="utf8"))
    if n not in _calcos: raise KeyError(f"calcomania desconocida: {n} (ver datos/calcos.json)")
    return _calcos[n]
def _calco_malla(n, nu, nv, f):
    u0, v0, u1, v1, _ = _calco_uv(n); vs = [f(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]; m = nu + 1; fs, uv = [], []
    for j in range(nv):
        for i in range(nu):
            fs.append((j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i)); uv.append([(u0 + (u1 - u0) * a / nu, v0 + (v1 - v0) * b / nv) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
    return obj("calco_" + n, vs, fs, "calco", uv)
def calco(n, pos, normal, alto, giro=0.0, ancho=None, sep=None):
    """Calcomania plana centrada en pos, mirando hacia 'normal'; alto en metros (ancho sale de la proporcion). giro en radianes. En superficies horizontales 'arriba' es +Y."""
    w = ancho or alto * _calco_uv(n)[4]; k = Vector(normal).normalized(); up = Vector((0, 0, 1)) if abs(k.z) < .95 else Vector((0, 1, 0)); x = up.cross(k).normalized(); y = k.cross(x); c, s_ = math.cos(giro), math.sin(giro); X, Y_ = x * c + y * s_, y * c - x * s_
    o = Vector(pos) + k * (sep if sep is not None else max(.0004, alto * .004)); return _calco_malla(n, 1, 1, lambda a, b: o + X * ((a - .5) * w) + Y_ * ((b - .5) * alto))
def calco_cil(n, R, angulo, z, alto, giro=0.0, ancho=None, R2=None, z2=None, sep=None):
    """Calcomania pegada a un cilindro de radio R alrededor de Z, centrada en (angulo, z). Con R2 y z2 se adapta a un cono: el radio va de R (en z) a R2 (en z2)."""
    w = ancho or alto * _calco_uv(n)[4]; e = sep if sep is not None else max(.0004, R * .0016); c, s_ = math.cos(giro), math.sin(giro); ex = abs(w * c) + abs(alto * s_); nu = max(2, math.ceil(ex / R / math.radians(3)))
    def f(a, b):
        x, y = (a - .5) * w, (b - .5) * alto; q, zz = x * c - y * s_, z + x * s_ + y * c; r = R + ((R2 - R) * (zz - z) / (z2 - z) if R2 is not None and z2 is not None else 0) + e; t = angulo + q / R; return (r * math.cos(t), r * math.sin(t), zz)
    return _calco_malla(n, nu, nu if giro else (4 if R2 is not None else 1), f)

def zona(o, f):
    """f(x,y,z)->0..1 : asigna la zona de estirado."""
    _attr(o.data, "zona", [f(*v.co) for v in o.data.vertices]); return o

def mascara(o, f):
    _attr(o.data, "mascara", [f(*v.co) if callable(f) else f for v in o.data.vertices]); return o

def sombreado(o, ang=40):
    me = o.data; me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(ang)); me.update()

def caja_uv(o, escala=1.0):
    """Proyeccion por caja en metros segun la normal de cada cara (en coordenadas del objeto)."""
    me = o.data; uv = me.uv_layers.active or me.uv_layers.new(name="UV"); n = len(me.loops)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vi = np.empty(n, np.int32); me.loops.foreach_get("vertex_index", vi)
    pn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get("normal", pn); pn = pn.reshape(-1, 3)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", lt); fi = np.repeat(np.arange(len(me.polygons)), lt)
    p = co[vi]; a = np.abs(pn[fi]); out = np.empty((n, 2), np.float32); ax = a.argmax(1)
    s = np.sign(pn[fi, ax]); s[s == 0] = 1
    for k, (i, j) in enumerate(((1, 2), (0, 2), (0, 1))):
        q = ax == k; sg = s[q] if k != 1 else -s[q]; out[q, 0] = p[q, i] * sg; out[q, 1] = p[q, j]
    uv.data.foreach_set("uv", (out * escala).reshape(-1)); return o

def torno(nombre, perfil, material, lados=64, zonas=None, suave=40, ang=(0, TAU), tapa=(False, False), uv_r=None, mascaras=None):
    """Superficie de revolucion. perfil: [(r,z),...] de abajo hacia arriba por fuera. UV: u = angulo*radio medio, v = longitud de arco (m).
    material puede ser lista por tramo (len(perfil)-1). zonas: por punto del perfil."""
    P = [(max(r, 0.0), z) for r, z in perfil]; n = len(P); full = abs(ang[1] - ang[0] - TAU) < 1e-6; m = lados if full else lados + 1
    vs, idx, zs, ms = [], [], [], []
    for i, (r, z) in enumerate(P):
        if r < 1e-7: idx.append([len(vs)] * m); vs.append((0, 0, z)); zs.append(zonas[i] if zonas else 0); ms.append(mascaras[i] if mascaras else 0)
        else:
            fila = []
            for k in range(m):
                a = ang[0] + (ang[1] - ang[0]) * k / lados; fila.append(len(vs)); vs.append((r * math.cos(a), r * math.sin(a), z)); zs.append(zonas[i] if zonas else 0); ms.append(mascaras[i] if mascaras else 0)
            idx.append(fila)
    arc = [0.0]
    for i in range(1, n): arc.append(arc[-1] + math.hypot(P[i][0] - P[i - 1][0], P[i][1] - P[i - 1][1]))
    rm = uv_r or max(r for r, _ in P); per = TAU * rm; rep = max(1, round(per)) if per > 0.5 else per  # la costura cierra en metros enteros
    caras, uvs, mts = [], [], []; ml = material if isinstance(material, list) else None
    for i in range(n - 1):
        for k in range(lados):
            k2 = (k + 1) % m if full else k + 1
            a, b, c, d = idx[i][k], idx[i][k2], idx[i + 1][k2], idx[i + 1][k]; u0, u1 = rep * k / lados, rep * (k + 1) / lados; v0, v1 = arc[i], arc[i + 1]
            if a == b and c == d: continue
            if a == b: caras.append((a, c, d)); uvs.append(((u0, v0), (u1, v1), (u0, v1)))
            elif c == d: caras.append((a, b, c)); uvs.append(((u0, v0), (u1, v0), (u0, v1)))
            else: caras.append((a, b, c, d)); uvs.append(((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
            if ml: mts.append(ml[i])
    for lado, t in enumerate(tapa):
        i = 0 if lado == 0 else n - 1
        if t and P[i][0] > 1e-7:
            f = idx[i][::-1] if lado == 0 else idx[i]; caras.append(tuple(f)); uvs.append([(vs[j][0], vs[j][1]) for j in f])
            if ml: mts.append(ml[0 if lado == 0 else -1])
    return obj(nombre, vs, caras, mts if ml else material, uvs, zs if zonas else None, ms if mascaras else None, suave)

def cilindro(nombre, r, z0, z1, material, lados=48, bisel=0.0, **k):
    p = [(r, z0), (r, z1)] if bisel <= 0 else [(r - bisel, z0), (r, z0 + bisel), (r, z1 - bisel), (r - bisel, z1)]
    return torno(nombre, p, material, lados, tapa=(True, True), **k)

def caja(nombre, tam, material, centro=(0, 0, 0), bisel=0.0, seg=2, rot=None, suave=35):
    x, y, z = [t / 2 for t in tam]
    vs = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    fs = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = obj(nombre, vs, fs, material, suave=suave)
    if bisel > 0: biselar(o, bisel, seg); caja_uv(o); sombreado(o, suave)
    if rot: o.data.transform(Euler(rot).to_matrix().to_4x4())
    o.data.transform(Matrix.Translation(centro)); o.data.update(); return o

def biselar(o, ancho, seg=2, ang=30, perfil=0.5):
    m = o.modifiers.new("b", "BEVEL"); m.width = ancho; m.segments = seg; m.limit_method = "ANGLE"; m.angle_limit = math.radians(ang); m.harden_normals = False; m.use_clamp_overlap = True; m.profile = perfil
    aplicar(o); return o

def aplicar(o):
    """Aplica todos los modificadores."""
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear(); vieja = o.data; o.data = me; bpy.data.meshes.remove(vieja); return o

def placa(nombre, contorno, grosor, material, plano="XZ", bisel=0.0, agujeros=(), suave=30):
    """Extruye un contorno 2D (con agujeros). plano: ejes del dibujo; el grosor queda centrado en el eje restante."""
    from mathutils.geometry import tessellate_polygon
    loops = [list(contorno)] + [list(a) for a in agujeros]; flat = [p for l in loops for p in l]
    tris = tessellate_polygon([[Vector((p[0], p[1], 0)) for p in l] for l in loops]); n = len(flat); h = grosor / 2
    def P(p, w): return {"XZ": (p[0], w, p[1]), "XY": (p[0], p[1], w), "YZ": (w, p[0], p[1])}[plano]
    vs = [P(p, -h) for p in flat] + [P(p, h) for p in flat]; fs = [tuple(t) for t in tris] + [tuple(i + n for i in t[::-1]) for t in tris]; k = 0
    for l in loops:
        m = len(l)
        for i in range(m): a, b = k + i, k + (i + 1) % m; fs.append((a, b, b + n, a + n))
        k += m
    o = obj(nombre, vs, fs, material, suave=suave); arreglar_normales(o)
    if len(agujeros) == 0: disolver(o)
    if bisel > 0: biselar(o, bisel, 2)
    caja_uv(o); sombreado(o, suave); return o

def disolver(o, ang=1.0):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(ang), verts=bm.verts, edges=bm.edges); bm.to_mesh(o.data); bm.free(); o.data.update()

def arreglar_normales(o):
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free(); o.data.update(); return o

def tubo(nombre, puntos, r, material, lados=12, curva=0.0, cerrado=False, tapas=True, seg=6, zonas=None):
    """Tubo a lo largo de una polilinea; curva = radio de redondeo de los codos. r puede ser lista por punto."""
    P = [Vector(p) for p in puntos]; R = list(r) if isinstance(r, (list, tuple)) else [r] * len(P); Z = list(zonas) if zonas else [0] * len(P)
    if curva > 0 and len(P) > 2:
        Q, RR, ZZ = [P[0]], [R[0]], [Z[0]]
        for i in range(1, len(P) - 1):
            a, b, c = P[i - 1], P[i], P[i + 1]; d1, d2 = (a - b), (c - b); q = min(curva, d1.length * .49, d2.length * .49); p1, p2 = b + d1.normalized() * q, b + d2.normalized() * q
            for s in range(seg + 1): t = s / seg; Q.append((p1 * (1 - t) + b * t) * (1 - t) + (b * (1 - t) + p2 * t) * t); RR.append(R[i]); ZZ.append(Z[i])
        Q.append(P[-1]); RR.append(R[-1]); ZZ.append(Z[-1]); P, R, Z = Q, RR, ZZ
    n = len(P); T = []
    for i in range(n):
        if cerrado: t = P[(i + 1) % n] - P[i - 1]
        else: t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]
        T.append(t.normalized() if t.length > 1e-9 else Vector((0, 0, 1)))
    u = T[0].orthogonal().normalized(); vs, fs, uvs, zs = [], [], [], []; arc = 0.0; arcs = []
    for i in range(n):
        if i: arc += (P[i] - P[i - 1]).length; q = T[i - 1].rotation_difference(T[i]); u = (q @ u); u = (u - T[i] * u.dot(T[i])).normalized()
        w = T[i].cross(u); arcs.append(arc)
        for k in range(lados): a = TAU * k / lados; vs.append(P[i] + (u * math.cos(a) + w * math.sin(a)) * R[i]); zs.append(Z[i])
    m = n if cerrado else n - 1; per = TAU * max(R)
    for i in range(m):
        for k in range(lados):
            k2 = (k + 1) % lados; j = (i + 1) % n; a0 = arcs[i]; a1 = arcs[j] if j else arc + (P[0] - P[-1]).length
            fs.append((i * lados + k, i * lados + k2, j * lados + k2, j * lados + k)); u0, u1 = per * k / lados, per * (k + 1) / lados; uvs.append(((a0, u0), (a0, u1), (a1, u1), (a1, u0)))
    if tapas and not cerrado:
        for f in (tuple(range(lados))[::-1], tuple(range((n - 1) * lados, n * lados))): fs.append(f); uvs.append([(vs[j][0], vs[j][1]) for j in f])
    return obj(nombre, vs, fs, material, uvs, zs if zonas else None, None, 50)

def esfera(nombre, r, material, centro=(0, 0, 0), lados=32, esc=(1, 1, 1)):
    n = lados // 2; p = [(r * math.sin(math.pi * i / n), -r * math.cos(math.pi * i / n)) for i in range(n + 1)]; o = torno(nombre, p, material, lados); o.data.transform(Matrix.Translation(centro) @ Matrix.Diagonal((*esc, 1))); return o

def toro(nombre, R, r, material, z=0, lados=48, sec=12):
    return tubo(nombre, [(R * math.cos(TAU * i / lados), R * math.sin(TAU * i / lados), z) for i in range(lados)], r, material, sec, cerrado=True)

def mover(o, t=(0, 0, 0), rot=None, esc=None):
    M = Matrix.Translation(t)
    if rot: M = M @ Euler(rot).to_matrix().to_4x4()
    if esc: M = M @ Matrix.Diagonal((*((esc,) * 3 if isinstance(esc, (int, float)) else esc), 1))
    for q in (o if isinstance(o, (list, tuple)) else [o]):
        q.data.transform(M)
        if M.determinant() < 0: q.data.flip_normals()
        q.data.update()
    return o

def copia(o):
    c = o.copy(); c.data = o.data.copy(); bpy.context.collection.objects.link(c); return c

def anillo(o, n, radio=0.0, fase=0.0, borrar=True):
    """n copias alrededor de Z (cada una desplazada 'radio' en su X local)."""
    r = []
    for i in range(n): c = copia(o); c.data.transform(Matrix.Rotation(fase + TAU * i / n, 4, "Z") @ Matrix.Translation((radio, 0, 0))); r.append(c)
    if borrar: quitar(o)
    return unir(r)

def quitar(*os_):
    for o in os_: me = o.data; bpy.data.objects.remove(o); me.users == 0 and bpy.data.meshes.remove(me)

def pernos(nombre, R, z, n, material, r=0.012, h=0.01, eje="Z", fase=0.0):
    """Anillo de pernos hexagonales. eje Z: cabeza arriba; R: cabeza hacia afuera."""
    b = torno(nombre, [(r, 0), (r, h * .8), (r * .85, h), (0, h)], material, 6, suave=20)
    if eje == "R": b.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y")); b.data.transform(Matrix.Translation((0, 0, z)))
    else: b.data.transform(Matrix.Translation((0, 0, z)))
    return anillo(b, n, R, fase)

def unir(objs, nombre=None):
    objs = [o for o in objs if o]
    if len(objs) == 1:
        if nombre: objs[0].name = nombre
        return objs[0]
    for o in objs:  # union consistente de atributos
        for a in ("zona", "mascara"):
            if o.data.attributes.get(a) is None: _attr(o.data, a, 0.0)
    with bpy.context.temp_override(active_object=objs[0], object=objs[0], selected_objects=objs, selected_editable_objects=objs): bpy.ops.object.join()
    if nombre: objs[0].name = nombre
    return objs[0]

def booleana(a, b, op="DIFFERENCE", borrar=True):
    m = a.modifiers.new("bo", "BOOLEAN"); m.operation = op; m.object = b; m.solver = "EXACT"; aplicar(a)
    if borrar: quitar(b)
    return a

def suavizar(o, n=1):
    m = o.modifiers.new("s", "SUBSURF"); m.levels = m.render_levels = n; aplicar(o); sombreado(o, 60); return o

def barra(nombre, a, b, r, material, lados=8): return tubo(nombre, [a, b], r, material, lados)

def viga(nombre, a, b, ancho, alto, material, bisel=0.0):
    a, b = Vector(a), Vector(b); d = b - a; o = caja(nombre, (ancho, alto, d.length), material, (0, 0, d.length / 2), bisel)
    o.data.transform(Matrix.Translation(a) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()); o.data.update(); return o

def celosia(nombre, a, b, lado, r, material, tramo=None, diag=True, lados=6):
    """Torre reticulada de seccion cuadrada entre a y b."""
    a, b = Vector(a), Vector(b); L = (b - a).length; tr = tramo or lado; n = max(1, round(L / tr)); h = L / n; e = lado / 2; C = [(-e, -e), (e, -e), (e, e), (-e, e)]; O = []
    for x, y in C: O.append(barra("l", (x, y, 0), (x, y, L), r, material, lados))
    for i in range(n + 1):
        for k in range(4): p, q = C[k], C[(k + 1) % 4]; O.append(barra("l", (*p, i * h), (*q, i * h), r * .7, material, max(4, lados - 2)))
    if diag:
        for i in range(n):
            for k in range(4):
                p, q = C[k], C[(k + 1) % 4]
                if i % 2: p, q = q, p
                O.append(barra("l", (*p, i * h), (*q, (i + 1) * h), r * .6, material, max(4, lados - 2)))
    o = unir(O, nombre); o.data.transform(Matrix.Translation(a) @ (b - a).to_track_quat("Z", "Y").to_matrix().to_4x4()); o.data.update(); return o

def mezcla(a, b, t): return a + (b - a) * t

# ---------------------------------------------------------------- ensamblado y exportacion
class Pieza:
    """Una malla exportable con enganches, casco de contacto y colisionadores."""
    def __init__(s, nombre, objs, enganches=None, casco=None, largo=0.0, lods=(0.45, 0.16), cajas=None, ao=0.6, extra=None, lod_obj=None):
        s.n = nombre; s.o = unir(list(objs), nombre); s.calcos = _separar_calcos(s.o); s.e = enganches or []; s.casco = casco; s.largo = largo; s.lods = lods; s.cajas = cajas or []; s.ao = ao; s.x = extra or {}; s.lod_obj = lod_obj

def _separar_calcos(o):
    """Saca las caras con material 'calco' a un objeto propio: no participan de la oclusion ni de la decimacion."""
    k = [i for i, m in enumerate(o.data.materials) if m and m.name.split(".")[0] == "calco"]
    if not k: return None
    c = copia(o); c.name = o.name + "_calcos"
    for q, dentro in ((c, True), (o, False)):
        bm = bmesh.new(); bm.from_mesh(q.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index in k) != dentro], context="FACES"); bm.to_mesh(q.data); bm.free(); q.data.update()
    return c if len(c.data.polygons) else None

def hornear_ao(o, dist, muestras=48, suelo=False, pareja=0):
    """Oclusion por esquina de cara, en el atributo AO. 'pareja' (metros, o True = .12) corrige las caras de ese lado para arriba: ver parejar_ao."""
    me = o.data; ca = me.color_attributes.get("AO") or me.color_attributes.new("AO", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = ca; me.color_attributes.render_color_index = list(me.color_attributes).index(ca)
    sc = bpy.context.scene; sc.cycles.samples = muestras; sc.render.bake.target = "VERTEX_COLORS"; sc.world.light_settings.distance = dist
    otros = [(q, q.hide_render) for q in bpy.data.objects if q is not o]
    for q, _ in otros: q.hide_render = True
    piso = None
    if suelo:
        z = min(v.co.z for v in me.vertices); piso = obj("piso", [(-500, -500, z - .001), (500, -500, z - .001), (500, 500, z - .001), (-500, 500, z - .001)], [(0, 1, 2, 3)], me.materials[0].name)
    bpy.context.view_layer.update()
    for q in list(bpy.context.scene.objects):
        if q: q.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    # Los vidrios no deben oscurecer: se hornea igual y el motor los ignora
    bpy.ops.object.bake(type="AO")
    for q, h in otros: q.hide_render = h
    if piso: quitar(piso)
    if pareja: return parejar_ao(o, dist, pareja)
    a = np.empty(len(me.loops) * 4, np.float32); ca.data.foreach_get("color", a); return a.reshape(-1, 4)[:, 0]

def parejar_ao(o, dist, lado=True, G=16, techo=.9, chicas=0):
    """Quita las manchas negras de la oclusion horneada en las chapas grandes. Cycles la mide justo en las esquinas de cada cara, y muchas esquinas quedan debajo
    de un cordon de soldadura, un larguero o una cinta: el pano entero salia oscuro (y el motor le suma mugre a la sombra). Aca se mide tambien puertas adentro de
    cada cara, a .2, .45 y .75 del camino al centro, se descarta la peor de las tres (puede haber caido tapada) y se aclara la esquina que mentia; nunca oscurece.
    El arreglo va por punto y no por cara: todas las que comparten la esquina y miran para el mismo lado reciben lo mismo, y no queda un borde recto entre dos
    panos. Solo cuentan las caras con algun lado de mas de 'lado' metros (True = .12), con peso entero desde el triple. 'chicas' (metros, 0 = no) suma las que
    pasan ese tamano mas chico, pero solo si las esquinas dan casi negro y el medio esta despejado: tramos de cano que nacen y mueren adentro de una brida."""
    from mathutils.bvhtree import BVHTree
    lado = .12 if lado is True else float(lado); me = o.data; ca = me.color_attributes["AO"]; a = np.empty(len(me.loops) * 4, np.float32); ca.data.foreach_get("color", a); a = a.reshape(-1, 4); me.calc_loop_triangles()
    V = [v.co.copy() for v in me.vertices]; T = BVHTree.FromPolygons(V, [tuple(t.vertices) for t in me.loop_triangles]); rayo = [(math.sqrt((i + .5) / G), i * 2.39996) for i in range(G)]; P = {}; vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", vi); n_ = 0
    clave = lambda v: (round(v.x, 4), round(v.y, 4), round(v.z, 4))
    for p in me.polygons:
        vs = [V[i] for i in p.vertices]; w = .9 * min(1.0, (max((vs[i] - vs[i - 1]).length for i in range(len(vs))) - lado) / (2 * lado))
        if (w <= 0 and not chicas) or min(a[i, 0] for i in p.loop_indices) > techo: continue
        c = sum(vs, Vector()) / len(vs); n = p.normal.copy(); x = n.orthogonal().normalized(); y = n.cross(x)
        if chicas and w < .9 and (media := sum(a[i, 0] for i in p.loop_indices) / len(vs)) < .5 and max((vs[i] - vs[i - 1]).length for i in range(len(vs))) > chicas:
            g = (n_ := n_ + 1) * 2.4; ve = sum(T.ray_cast(c + n * 3e-4, x * (d * math.cos(b + g)) + y * (d * math.sin(b + g)) + n * math.sqrt(max(0.0, 1 - d * d)), dist)[0] is None for d, b in rayo) / G; w = max(w, .9 * min(1.0, (ve - media - .2) / .2))
        if w <= 0: continue
        for i, v in zip(p.loop_indices, vs):
            m = []
            for f in (.2, .45, .75):
                q = v.lerp(c, f) + n * 3e-4; g = (n_ := n_ + 1) * 2.4; m.append(sum(T.ray_cast(q, x * (d * math.cos(b + g)) + y * (d * math.sin(b + g)) + n * math.sqrt(max(0.0, 1 - d * d)), dist)[0] is None for d, b in rayo) / G)
            P.setdefault(clave(v), []).append((n, w, sum(sorted(m)[1:]) / 2))
    for p in me.polygons:   # todas las caras que llegan al punto, tambien las chicas
        n = p.normal
        for i in p.loop_indices:
            b = [(w, m) for k, w, m in P.get(clave(V[vi[i]]), ()) if k.dot(n) > .9]
            if b: w = max(q[0] for q in b); a[i, :3] = max(a[i, 0], a[i, 0] * (1 - w) + w * sum(q[0] * q[1] for q in b) / sum(q[0] for q in b))
    ca.data.foreach_set("color", a.ravel()); me.update(); return a[:, 0]

def _oct(n):
    s = np.abs(n).sum(1, keepdims=True); s[s == 0] = 1; n = n / s; x, y = n[:, 0].copy(), n[:, 1].copy(); neg = n[:, 2] < 0
    sx = np.where(x >= 0, 1, -1); sy = np.where(y >= 0, 1, -1); ax = (1 - np.abs(y)) * sx; ay = (1 - np.abs(x)) * sy; x[neg] = ax[neg]; y[neg] = ay[neg]
    q = np.stack([x, y], 1); return np.clip(np.rint(q * 32767), -32767, 32767).astype(np.int16)

VT = np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("uv", "<f4", 2), ("c", "u1", 4), ("m", "u1"), ("z", "u1"), ("f", "u1"), ("_", "u1")])

def _malla(o, matidx, ao=None):
    """Convierte la malla de Blender a vertices unicos + indices."""
    me = o.data
    if len(me.polygons) == 0: return np.zeros(0, VT), np.zeros(0, np.uint32)
    bm = bmesh.new(); bm.from_mesh(me)
    ng = [f for f in bm.faces if len(f.verts) > 4]
    if ng: bmesh.ops.triangulate(bm, faces=ng); bm.to_mesh(me)
    bm.free()
    try: me.calc_tangents()
    except Exception: pass
    me.calc_loop_triangles(); nl = len(me.loops); nv = len(me.vertices)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vi = np.empty(nl, np.int32); me.loops.foreach_get("vertex_index", vi)
    cn = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get("vector", cn); cn = cn.reshape(-1, 3)
    tg = np.empty(nl * 3, np.float32); me.loops.foreach_get("tangent", tg); tg = tg.reshape(-1, 3)
    bs = np.empty(nl, np.float32); me.loops.foreach_get("bitangent_sign", bs)
    uv = np.zeros(nl * 2, np.float32)
    if me.uv_layers.active: me.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(-1, 2); np_ = len(me.polygons); lt = np.empty(np_, np.int32); me.polygons.foreach_get("loop_total", lt); mi = np.empty(np_, np.int32); me.polygons.foreach_get("material_index", mi)
    lm = np.array([matidx(m.name) if m else 0 for m in me.materials] or [0], np.int32)[np.repeat(mi, lt)]
    def at(n):
        a = me.attributes.get(n)
        if a is None or a.domain != "POINT": return np.zeros(nl, np.float32)
        q = np.empty(nv, np.float32); a.data.foreach_get("value", q); return q[vi]
    V = np.zeros(nl, VT); V["p"] = co[vi]; V["n"] = _oct(cn); V["t"] = _oct(np.nan_to_num(tg)); V["uv"] = uv
    if ao is None:
        ca = me.color_attributes.get("AO")
        if ca is not None: a = np.empty(nl * 4, np.float32); ca.data.foreach_get("color", a); ao = a.reshape(-1, 4)[:, 0]
        else: ao = np.ones(nl, np.float32)
    V["c"][:, 0] = np.clip(ao * 255, 0, 255); V["c"][:, 1] = _bordes(me, co, vi); V["c"][:, 2] = np.clip(at("mascara") * 255, 0, 255); V["c"][:, 3] = np.clip(at("emision") * 255, 0, 255)
    V["m"] = lm; V["z"] = np.clip(np.rint(at("zona") * 255), 0, 255); V["f"] = (bs < 0).astype(np.uint8)
    V["p"] = np.round(V["p"], 5) + 0.0; V["uv"] = np.round(V["uv"], 4) + 0.0
    q = V.copy(); q["c"] = (q["c"] // 6) * 6; q["n"] = (q["n"] // 64) * 64; q["t"] = (q["t"] // 1024) * 1024
    _, ini, inv = np.unique(q.view(np.dtype((np.void, VT.itemsize))), return_index=True, return_inverse=True); inv = inv.reshape(-1)
    tr = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get("loops", tr); I = inv[tr]
    # orden de aparicion para mejor cache y compresion
    _, primero = np.unique(I, return_index=True); orden = I[np.sort(primero)]; nuevo = np.full(len(ini), 0, np.int64); nuevo[orden] = np.arange(len(orden)); I = nuevo[I]; W = V[ini][orden]
    t = I.reshape(-1, 3); ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2]); return W, t[ok].reshape(-1).astype(np.uint32)

def _bordes(me, co, vi):
    """Convexidad por vertice (0..255) para el desgaste de bordes."""
    ne = len(me.edges);
    if ne == 0: return np.zeros(len(vi), np.uint8)
    bm = bmesh.new(); bm.from_mesh(me); acc = np.zeros(len(co), np.float32); cnt = np.zeros(len(co), np.float32)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            a = e.calc_face_angle_signed(0.0)
            for v in e.verts: acc[v.index] += max(a, 0); cnt[v.index] += 1
    bm.free(); r = np.clip(acc / np.maximum(cnt, 1) / 0.7, 0, 1); return (r[vi] * 255).astype(np.uint8)

def _flujo(a, paso):
    b = np.frombuffer(a.tobytes(), np.uint8).reshape(-1, paso).T; d = np.empty_like(b);
    if b.shape[1]: d[:, 0] = b[:, 0]; d[:, 1:] = b[:, 1:] - b[:, :-1]
    c = zlib.compress(d.tobytes(), 9); return struct.pack("<I", len(c)) + c

def _casco(o, n=26):
    """Puntos representativos del contorno para el contacto con el suelo."""
    v = np.array([p.co[:] for p in o.data.vertices], np.float32); c = (v.min(0) + v.max(0)) / 2; q = v - c; D = []
    for i in range(n): z = 1 - 2 * (i + .5) / n; a = i * 2.399963; r = math.sqrt(1 - z * z); D.append((r * math.cos(a), r * math.sin(a), z))
    D += [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1), (.7, .7, -.1), (-.7, .7, -.1), (.7, -.7, -.1), (-.7, -.7, -.1)]
    s = sorted(set((q @ np.array(D, np.float32).T).argmax(0).tolist())); return [[round(float(x), 4) for x in v[i]] for i in s]

def normales_finas(P0, T0, N0, P, T, base):
    """Normal por esquina de un LOD, copiada de la malla fina en el punto mas cercano que mire para el mismo lado. Decimar borra los bordes vivos
    (las caras planas quedan infladas) y recalcularlos por angulo facetea los tubos. N0 y base: (triangulos, 3, 3); base se usa donde no hay de donde copiar."""
    from mathutils.bvhtree import BVHTree
    B = BVHTree.FromPolygons(P0.tolist(), T0.tolist()); e = P[T].astype(np.float64); g = np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]); a2 = np.linalg.norm(g, axis=1); g /= np.maximum(a2, 1e-20)[:, None]
    s = e + .04 * (e.mean(1, keepdims=True) - e); lado = np.linalg.norm(e - np.roll(e, 1, axis=1), axis=2).max(1); cerca = np.minimum(.03 * float(np.linalg.norm(np.ptp(P0, axis=0))), .15 * a2 / np.maximum(lado, 1e-12))   # cuanto se puede alejar: poco, en relacion a la pieza y a la cara
    F = np.full(T.shape, -1, np.int64); Q = np.zeros(e.shape)
    for i in range(len(T)):
        h = Vector(g[i])
        for j in range(3):
            v = Vector(s[i, j]); q, n, k, d = B.find_nearest(v)
            if k is None: continue
            if n.dot(h) < .9995:   # en un canto o en el reverso de una chapa: se prefiere la cara vecina que mira igual que esta
                r = d * 1.5 + cerca[i] + 1e-6; m = None
                for q2, n2, k2, d2 in B.find_nearest_range(v, r):
                    a = n2.dot(h); c = d2 / r + 20 * (1 - a)
                    if a > .35 and (m is None or c < m[0]): m = (c, q2, k2)
                if m is None: continue
                q, k = m[1:]
            F[i, j] = k; Q[i, j] = q
    A = P0[T0[F]].astype(np.float64); u, v, w = A[..., 1, :] - A[..., 0, :], A[..., 2, :] - A[..., 0, :], Q - A[..., 0, :]; p = lambda x, y: (x * y).sum(-1)
    de = p(u, u) * p(v, v) - p(u, v) ** 2; mal = de < 1e-20; de = np.where(mal, 1, de); b = np.where(mal, 1 / 3, (p(v, v) * p(w, u) - p(u, v) * p(w, v)) / de); c = np.where(mal, 1 / 3, (p(u, u) * p(w, v) - p(u, v) * p(w, u)) / de)
    k = np.clip(np.stack([1 - b - c, b, c], -1), 0, 1); un = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12); N = np.where((F < 0)[..., None], base, un((N0[F] * k[..., None]).sum(-2)))
    N = un(N + g[:, None] * np.maximum(0, .15 - (N * g[:, None]).sum(-1, keepdims=True))).reshape(-1, 3)
    # las esquinas que comparten punto y casi la misma normal se igualan: sombreado continuo y menos vertices
    _, z = np.unique(np.round(e.reshape(-1, 3), 5), axis=0, return_inverse=True); z = z.reshape(-1); o = np.argsort(z, kind="stable"); n = np.bincount(z); ini = np.cumsum(n) - n; m = n[z[o]]
    x = np.repeat(np.arange(len(o)), m); y = np.arange(len(x)) - np.repeat(np.cumsum(m) - m, m) + np.repeat(ini[z[o]], m); x, y = o[x], o[y]
    for _ in range(3): ok = (N[x] * N[y]).sum(-1) > .94; S = np.stack([np.bincount(x[ok], N[y[ok], q], len(N)) for q in range(3)], -1); N = un(S)
    return N.reshape(-1, 3, 3).astype(np.float32)

def _afinar(c, o):
    """Pone en el LOD c las normales de la malla fina o."""
    def datos(me):
        me.calc_loop_triangles(); n = len(me.loop_triangles); T = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("vertices", T); L = np.empty(n * 3, np.int32); me.loop_triangles.foreach_get("loops", L)
        P = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", P); N = np.empty(len(me.loops) * 3, np.float32); me.corner_normals.foreach_get("vector", N); N = N.reshape(-1, 3); return P.reshape(-1, 3), T.reshape(-1, 3), L.reshape(-1, 3), N
    bm = bmesh.new(); bm.from_mesh(c.data); bmesh.ops.triangulate(bm, faces=bm.faces[:]); bm.to_mesh(c.data); bm.free(); c.data.set_sharp_from_angle(angle=math.radians(38))
    P0, T0, L0, N0 = datos(o.data); P, T, L, N = datos(c.data)
    if len(T) and len(T0): N[L] = normales_finas(P0, T0, N0[L0], P, T, N[L]); c.data.normals_split_custom_set(N.tolist())

def piso_ao(o, minimos):
    """Oclusion minima por material {nombre: valor}. Para la pared que se estira: debajo de lo que lleva atornillado queda negra, y al alargar la pieza esa parte sale a la vista."""
    me = o.data; ca = me.color_attributes["AO"]; a = np.empty(len(me.loops) * 4, np.float32); ca.data.foreach_get("color", a); a = a.reshape(-1, 4); m = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("material_index", m); n = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_total", n)
    v = np.array([minimos.get(q.name.split(".")[0], 0) if q else 0 for q in me.materials] or [0], np.float32)[np.repeat(m, n)]; a[:, :3] = np.maximum(a[:, :3], v[:, None]); ca.data.foreach_set("color", a.ravel())

def exportar(archivo, piezas, blend=None, ao_muestras=48):
    """Hornea, crea LOD y escribe datos/modelos/<archivo>.imp"""
    t0 = time.time(); mats = [];
    def mi(n):
        n = n.split(".")[0]
        if n not in mats: mats.append(n)
        return mats.index(n)
    J, blob, tot = [], [], 0
    if blend:
        os.makedirs(os.path.join(RAIZ, "blender", "modelos"), exist_ok=True); x = y = alto = 0.0  # ordenados en una grilla para verlos en Blender
        for p in piezas:
            b = [v.co for v in p.o.data.vertices]; w = max(max(abs(c.x) for c in b), .05) * 2; h = max(max(abs(c.y) for c in b), .05) * 2; p.o.location = (x + w / 2, y, 0); x += w * 1.25; alto = max(alto, h)
            if x > 60: x = 0; y += alto * 1.4; alto = 0
        bpy.ops.file.make_paths_relative() if bpy.data.filepath else None
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(RAIZ, "blender", "modelos", blend + ".blend"), compress=True, relative_remap=True)
        for p in piezas: p.o.location = (0, 0, 0)
    for p in piezas:
        o = p.o; o.data.validate(clean_customdata=False); piso = p.x.pop("_piso", None); pareja = p.x.pop("_pareja", 0)   # extra=dict(_pareja=True o metros, _piso={material: minimo}): ver parejar_ao y piso_ao; no pasan al archivo
        if p.ao > 0:
            hornear_ao(o, p.ao, ao_muestras, p.x.pop("_suelo", False))
            if pareja: parejar_ao(o, p.ao, pareja)
            if piso: piso_ao(o, piso)
        CW, CI = _malla(p.calcos, mi) if p.calcos else (np.zeros(0, VT), np.zeros(0, np.uint32)); con = lambda w, i: (np.concatenate([w, CW]), np.concatenate([i, CI + len(w)]).astype(np.uint32)) if len(CI) else (w, i)
        L = []; W, I = _malla(o, mi); L.append((*con(W, I), 0.0)); casco = p.casco if p.casco is not None else _casco(o)
        for k, c in enumerate(p.lod_obj or []): w2, i2 = _malla(c, mi, None); L.append((w2, i2, .4 / (k + 1))); quitar(c)
        for r in ([] if p.lod_obj else p.lods):
            if len(I) < 600: break
            c = copia(o); m = c.modifiers.new("d", "DECIMATE"); m.ratio = r; m.use_collapse_triangulate = True; aplicar(c); _afinar(c, o); w2, i2 = _malla(c, mi); quitar(c)
            if len(i2) < 36 or len(i2) > len(L[-1][1]) * .8: continue
            L.append((*(con(w2, i2) if len(L) == 1 else (w2, i2)), r))
        J.append(dict(n=p.n, largo=p.largo, lod=[dict(v=len(w), i=len(i), e=e) for w, i, e in L], enganches=[dict(n=e[0], p=[round(c, 5) for c in e[1]], **({"r": [e[2].x, e[2].y, e[2].z, e[2].w]} if len(e) > 2 and e[2] is not None else {}), **({"s": e[3]} if len(e) > 3 else {})) for e in p.e], casco=casco, cajas=[[list(a), list(b)] for a, b in p.cajas], x=p.x))
        for w, i, _ in L: blob += [_flujo(w, VT.itemsize), _flujo(i, 4)]
        tot += len(W)
    js = json.dumps(dict(materiales=mats, mallas=J), separators=(",", ":")).encode(); jc = zlib.compress(js, 9)
    os.makedirs(os.path.join(RAIZ, "datos", "modelos"), exist_ok=True); f = os.path.join(RAIZ, "datos", "modelos", archivo + ".imp")
    with open(f, "wb") as h: h.write(b"IGMP" + struct.pack("<III", 1, len(js), len(jc)) + jc + b"".join(blob))
    print(f"[{archivo}] {len(piezas)} mallas, {tot/1000:.0f}k vertices, {os.path.getsize(f)/1e6:.2f} MB, {time.time()-t0:.0f}s", flush=True)

def vista_previa(objs, archivo, dist=2.2, az=35, el=18, res=(900, 900), muestras=24, fondo=(.55, .62, .7), centro=None, sol=4.0):
    """Render rapido con Cycles para revisar el modelo."""
    s = bpy.context.scene; objs = [q for o in (objs if isinstance(objs, (list, tuple)) else [objs]) for q in ((o.o, o.calcos) if isinstance(o, Pieza) else (o,)) if q]
    for q in bpy.data.objects: q.hide_render = q not in objs
    P = np.array([o.matrix_world @ v.co for o in objs for v in o.data.vertices]); lo, hi = P.min(0), P.max(0); c = Vector(centro) if centro else Vector((lo + hi) / 2); R = float(np.linalg.norm(hi - lo)) / 2; _radio_borde(R * .012)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); a, e = math.radians(az), math.radians(el); d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); cam.location = c + d * R * dist * 1.35; cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.lens = 50; cam.data.clip_end = R * 100 + 100; cam.data.clip_start = R * .01; s.camera = cam
    li = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); li.data.energy = sol; li.data.angle = .02; li.rotation_euler = (math.radians(48), 0, math.radians(az + 60)); s.collection.objects.link(li)
    w = s.world; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (*fondo, 1); bg.inputs[1].default_value = .9
    s.render.resolution_x, s.render.resolution_y = res; s.cycles.samples = muestras; s.cycles.use_denoising = True; s.view_settings.view_transform = "AgX"; s.render.filepath = archivo; s.render.image_settings.file_format = "PNG" if archivo.endswith("png") else "JPEG"
    bpy.ops.render.render(write_still=True); bpy.data.objects.remove(cam); bpy.data.objects.remove(li)
    for q in bpy.data.objects: q.hide_render = False

def hoja(piezas, archivo, cols=6, celda=300, muestras=12, az=35, el=16, fondo=(.42, .47, .53)):
    """Hoja de contacto: cada elemento es una Pieza, o (titulo, [Pieza | (Pieza, (x,y,z)) | (Pieza, (x,y,z), (rx,ry,rz))]) para ver un conjunto armado."""
    from PIL import Image, ImageDraw
    _radio_borde(.012); s = bpy.context.scene; tmp = []; tit = []; n = len(piezas); filas = -(-n // cols)
    for q in bpy.data.objects: q.hide_render = True
    for i, it in enumerate(piezas):
        t, partes = (it.n, [it]) if isinstance(it, Pieza) else it; g = []; tit.append(t)
        for p in partes:
            p = p if isinstance(p, tuple) else (p, (0, 0, 0)); c = unir([copia(q) for q in ((p[0].o, p[0].calcos) if isinstance(p[0], Pieza) else (p[0],)) if q]); c.hide_render = False
            c.data.transform(Matrix.Translation(p[1]) @ (Euler(p[2]).to_matrix().to_4x4() if len(p) > 2 else Matrix())); g.append(c)
        R = Matrix.Rotation(math.radians(el), 4, "X") @ Matrix.Rotation(math.radians(-90 + az), 4, "Z")
        for c in g: c.data.transform(R)
        co = np.concatenate([np.array([v.co[:] for v in c.data.vertices], np.float32) for c in g]); lo, hi = co.min(0), co.max(0); k = .88 / max(hi[0] - lo[0], hi[2] - lo[2], 1e-6); m = (lo + hi) / 2
        M = Matrix.Translation((i % cols + .5, 0, -(i // cols) - .5)) @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(m))
        for c in g: c.data.transform(M); c.data.update(); tmp.append(c)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); s.collection.objects.link(cam); cam.data.type = "ORTHO"; cam.data.ortho_scale = max(cols, filas); cam.location = (cols / 2, -20, -filas / 2); cam.rotation_euler = (math.pi / 2, 0, 0); s.camera = cam
    li = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); li.data.energy = 4; li.data.angle = .03; li.rotation_euler = (math.radians(50), math.radians(-28), 0); s.collection.objects.link(li)
    w = s.world; w.use_nodes = True; bg = next(q for q in w.node_tree.nodes if q.type == "BACKGROUND"); bg.inputs[0].default_value = (*fondo, 1); bg.inputs[1].default_value = .9
    s.render.resolution_x, s.render.resolution_y = cols * celda, filas * celda; s.cycles.samples = muestras; s.cycles.use_denoising = True; s.view_settings.view_transform = "AgX"; s.render.filepath = archivo; s.render.image_settings.file_format = "JPEG"
    bpy.ops.render.render(write_still=True); bpy.data.objects.remove(cam); bpy.data.objects.remove(li); quitar(*tmp)
    im = Image.open(archivo); d = ImageDraw.Draw(im)
    for i, t in enumerate(tit): d.text((i % cols * celda + 6, i // cols * celda + 4), t, fill=(255, 255, 160))
    im.save(archivo, quality=88)
    for q in bpy.data.objects: q.hide_render = False

_cat = None
def pieza_cat(id):
    """Ficha del catalogo (datos/piezas.json): d y l por defecto = medidas con que se modela."""
    global _cat
    if _cat is None: _cat = {e["id"]: e for e in json.load(open(os.path.join(RAIZ, "datos", "piezas.json"), encoding="utf8"))["piezas"]}
    return _cat[id]
def medidas(id): e = pieza_cat(id); return e["d"][2], e["l"][2]

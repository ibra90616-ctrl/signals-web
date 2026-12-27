"""Estudio de fotos en Blender (modulo bpy, Cycles por CPU) para los productos de los anuncios: materiales, modelado, luces y camara.
Unidades: decimetros comodos (un producto mide entre 1 y 3); Z arriba; la camara mira hacia +Y salvo que se diga otra cosa."""
import math, os, random, sys, time, warnings
warnings.filterwarnings('ignore')
import bpy, bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import FUENTES, RAIZ, TMP

TAU = math.tau; REND = TMP + '/renders'; ETIQ = TMP + '/etiquetas'
BOCETO = os.environ.get('BOCETO')          # BOCETO=1: chico y con pocas muestras, para mirar la composicion
HILOS = int(os.environ.get('HILOS', '2')); ESCALA = float(os.environ.get('ESCALA', '.8')); MUESTRAS = float(os.environ.get('MUESTRAS', '.55'))   # las celdas son de 384 x 768: con .8 sobra resolucion
def lin(h):
    if not isinstance(h, str): return tuple(h[:3])
    f = lambda c: c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4; h = h.lstrip('#'); return tuple(f(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))
def rad(*g): return tuple(math.radians(a) for a in g)

# ---------------------------------------------------------------- escena
def escena(w, h, spp=72, transp=True, vista='Khronos PBR Neutral', look=None, expo=0.0, rebotes=8, semilla=1):
    bpy.ops.wm.read_factory_settings(use_empty=True); random.seed(semilla); np.random.seed(semilla); s = bpy.context.scene; r = s.render; r.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'
    k = .45 if BOCETO else ESCALA; r.resolution_x, r.resolution_y, r.resolution_percentage = round(w * k), round(h * k), 100; r.threads_mode = 'FIXED'; r.threads = HILOS; r.film_transparent = transp
    c.samples = 20 if BOCETO else round(spp * MUESTRAS); c.use_adaptive_sampling = True; c.adaptive_threshold = .03 if BOCETO else .015; c.use_denoising = True; c.denoising_prefilter = 'ACCURATE'; c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; c.use_light_tree = True
    c.max_bounces = rebotes; c.diffuse_bounces = 3; c.glossy_bounces = 5; c.transmission_bounces = rebotes; c.transparent_max_bounces = 12; c.caustics_reflective = False; c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.blur_glossy = .6; c.film_exposure = 1
    s.view_settings.view_transform = vista; s.view_settings.look = look or 'None'; s.view_settings.exposure = expo; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA' if transp else 'RGB'; r.image_settings.color_depth = '8'; r.image_settings.compression = 40
    s.world = bpy.data.worlds.new('m'); mundo('#8a93a0', '#30343c', .35); return s
def mundo(arriba, abajo, k=1.0, camara=None):
    """Cielo de dos colores (relleno suave y reflejos). camara: color que ve la camara (si no es transparente)."""
    w = bpy.context.scene.world; w.use_nodes = True; N, K = w.node_tree.nodes, w.node_tree.links; N.clear(); o = N.new('ShaderNodeOutputWorld'); b = N.new('ShaderNodeBackground'); g = N.new('ShaderNodeTexCoord'); sp = N.new('ShaderNodeSeparateXYZ'); m = N.new('ShaderNodeMapRange'); r = N.new('ShaderNodeValToRGB')
    K.new(g.outputs['Generated'], sp.inputs[0]); K.new(sp.outputs['Z'], m.inputs['Value']); m.inputs['From Min'].default_value = -.6; m.inputs['From Max'].default_value = .8; K.new(m.outputs[0], r.inputs[0]); e = r.color_ramp.elements; e[0].color = (*lin(abajo), 1); e[1].color = (*lin(arriba), 1); K.new(r.outputs[0], b.inputs['Color']); b.inputs['Strength'].default_value = k
    if camara:
        c = N.new('ShaderNodeBackground'); c.inputs['Color'].default_value = (*lin(camara), 1); lp = N.new('ShaderNodeLightPath'); mx = N.new('ShaderNodeMixShader'); K.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); K.new(b.outputs[0], mx.inputs[1]); K.new(c.outputs[0], mx.inputs[2]); K.new(mx.outputs[0], o.inputs[0])
    else: K.new(b.outputs[0], o.inputs[0])
def camara(pos, mira=(0, 0, 0), lente=85, fstop=None, foco=None, giro=0, corre=(0, 0), orto=None):
    c = bpy.data.cameras.new('c'); o = bpy.data.objects.new('c', c); bpy.context.collection.objects.link(o); o.location = pos; d = Vector(mira) - Vector(pos); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); c.lens = lente; c.clip_end = 5000; c.clip_start = .01; c.shift_x, c.shift_y = corre
    if giro: o.rotation_euler = (o.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(giro), 3, 'Z')).to_euler()
    if fstop: c.dof.use_dof = True; c.dof.aperture_fstop = fstop; c.dof.focus_distance = (Vector(foco) - Vector(pos)).length if foco is not None else d.length; c.dof.aperture_blades = 7
    if orto: c.type = 'ORTHO'; c.ortho_scale = orto
    bpy.context.scene.camera = o; return o
def panel(pos, mira, tam, watts, color='#ffffff', visible=False, forma=None, apertura=None):
    """Caja de luz. tam: lado o (ancho, alto). visible: si la ve la camara. apertura: concentra el haz (grados)."""
    l = bpy.data.lights.new('l', 'AREA'); l.shape = forma or 'RECTANGLE'; l.size, l.size_y = tam if isinstance(tam, (tuple, list)) else (tam, tam); l.energy = watts; l.color = lin(color); o = bpy.data.objects.new('l', l); bpy.context.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); o.visible_camera = visible
    if apertura: l.spread = math.radians(apertura)
    return o
def foco(pos, mira, watts, color='#ffffff', ang=40, suave=.3, radio=.1): l = bpy.data.lights.new('f', 'SPOT'); l.energy = watts; l.color = lin(color); l.spot_size = math.radians(ang); l.spot_blend = suave; l.shadow_soft_size = radio; o = bpy.data.objects.new('f', l); bpy.context.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(mira) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); return o
def punto(pos, watts, color='#ffffff', radio=.05): l = bpy.data.lights.new('p', 'POINT'); l.energy = watts; l.color = lin(color); l.shadow_soft_size = radio; o = bpy.data.objects.new('p', l); bpy.context.collection.objects.link(o); o.location = pos; o.visible_camera = o.visible_glossy = o.visible_transmission = False; return o
def sol(ang, fuerza, color='#ffffff', blando=2): l = bpy.data.lights.new('s', 'SUN'); l.energy = fuerza; l.color = lin(color); l.angle = math.radians(blando); o = bpy.data.objects.new('s', l); bpy.context.collection.objects.link(o); o.rotation_euler = rad(*ang); return o
def estudio(k=1.0, d=4.0, calido='#fff3e2', frio='#dfeaff', c=(0, 0, 1)):
    """Tres cajas de luz clasicas alrededor de c: principal a la izquierda, relleno a la derecha y contraluz arriba atras."""
    x, y, z = c; panel((x - d, y - d * .7, z + d * .8), c, (d * .6, d * .9), 260 * k * d * d / 16, calido); panel((x + d * 1.1, y - d * .3, z + d * .2), c, (d * .35, d * 1.1), 110 * k * d * d / 16, frio); panel((x + d * .2, y + d * .9, z + d * 1.1), c, (d * 1.0, d * .5), 190 * k * d * d / 16, '#ffffff')
def foto(nombre):
    os.makedirs(REND, exist_ok=True); f = f'{REND}/{nombre}{"_b" if BOCETO else ""}.png'; s = bpy.context.scene; s.render.filepath = f; t = time.time(); bpy.ops.render.render(write_still=True); print(f'{nombre}: {time.time() - t:.0f} s {s.render.resolution_x}x{s.render.resolution_y}', flush=True); return f

# ---------------------------------------------------------------- materiales
class Mat:
    """Material con atajos para armar nodos. m = Mat(color, rug=.4, ...); m.ruido(...), m.relieve(...), m.pintar(...)"""
    def __init__(s, color='#ffffff', rug=.5, metal=0, barniz=0, barniz_rug=.04, trans=0, ior=1.5, sss=0, sss_r=(1, .35, .2), sss_e=.1, emi=None, k=0, pelusa=0, pelusa_c='#ffffff', alfa=1, spec=.5, anis=0, tinte=None, film=0, disp=0, difusa=0):
        s.m = bpy.data.materials.new('m'); s.m.use_nodes = True; s.N, s.K = s.m.node_tree.nodes, s.m.node_tree.links; s.b = next(n for n in s.N if n.type == 'BSDF_PRINCIPLED'); I = s.b.inputs
        for n, v in (('Base Color', (*lin(color), 1)), ('Roughness', rug), ('Metallic', metal), ('Coat Weight', barniz), ('Coat Roughness', barniz_rug), ('Transmission Weight', trans), ('IOR', ior), ('Subsurface Weight', sss), ('Subsurface Radius', sss_r), ('Subsurface Scale', sss_e), ('Sheen Weight', pelusa), ('Sheen Tint', (*lin(pelusa_c), 1)), ('Alpha', alfa), ('Specular IOR Level', spec), ('Anisotropic', anis), ('Thin Film Thickness', film), ('Transmission Dispersion Scale', disp), ('Diffuse Roughness', difusa)): I[n].default_value = v
        if tinte: I['Coat Tint'].default_value = (*lin(tinte), 1)
        if emi: I['Emission Color'].default_value = (*lin(emi), 1); I['Emission Strength'].default_value = k
    def n(s, t, **v):
        x = s.N.new('ShaderNode' + t)
        for a, b in v.items():
            if hasattr(x, a): setattr(x, a, b)
            else: x.inputs[a.replace('_', ' ')].default_value = b
        return x
    def coord(s, tipo='Object', esc=(1, 1, 1), giro=(0, 0, 0)): c = s.n('TexCoord'); p = s.N.new('ShaderNodeMapping'); p.inputs['Scale'].default_value = esc if isinstance(esc, tuple) else (esc,) * 3; p.inputs['Rotation'].default_value = rad(*giro); s.K.new(c.outputs[tipo], p.inputs[0]); return p.outputs[0]
    def ruido(s, esc=5, det=6, rug=.55, tipo='Object', estira=(1, 1, 1), dist=0): x = s.N.new('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = esc; x.inputs['Detail'].default_value = det; x.inputs['Roughness'].default_value = rug; x.inputs['Distortion'].default_value = dist; s.K.new(s.coord(tipo, estira), x.inputs['Vector']); return x.outputs[0]
    def celdas(s, esc=5, tipo='Object', rasgo='F1', estira=(1, 1, 1), azar=1.0): x = s.N.new('ShaderNodeTexVoronoi'); x.feature = rasgo; x.inputs['Scale'].default_value = esc; x.inputs['Randomness'].default_value = azar; s.K.new(s.coord(tipo, estira), x.inputs['Vector']); return x.outputs[0]
    def ondas(s, esc=5, dist=0, det=2, eje='X', tipo='Object', perfil='SIN', giro=(0, 0, 0), estira=(1, 1, 1), clase='BANDS'): x = s.N.new('ShaderNodeTexWave'); x.wave_type = clase; x.wave_profile = perfil; x.inputs['Scale'].default_value = esc; x.inputs['Distortion'].default_value = dist; x.inputs['Detail'].default_value = det; (setattr(x, 'bands_direction', eje) if clase == 'BANDS' else setattr(x, 'rings_direction', eje)); s.K.new(s.coord(tipo, estira, giro), x.inputs['Vector']); return x.outputs[1]
    def rampa(s, v, *P, modo='LINEAR'):
        x = s.N.new('ShaderNodeValToRGB'); s.K.new(v, x.inputs[0]); r = x.color_ramp; r.interpolation = modo; e = r.elements
        while len(e) < len(P): e.new(.5)
        for q, (t, c) in zip(e, P): pass
        for i, (t, c) in enumerate(P): e[i].position = t; e[i].color = (*(lin(c) if isinstance(c, str) else (c, c, c)), 1)
        return x.outputs[0]
    def rango(s, v, a, b, c=0.0, d=1.0): x = s.N.new('ShaderNodeMapRange'); s.K.new(v, x.inputs[0]); x.inputs[1].default_value = a; x.inputs[2].default_value = b; x.inputs[3].default_value = c; x.inputs[4].default_value = d; return x.outputs[0]
    def cuenta(s, op, a, b=None):
        x = s.N.new('ShaderNodeMath'); x.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): x.inputs[i].default_value = v
            else: s.K.new(v, x.inputs[i])
        return x.outputs[0]
    def mezcla(s, f, a, b, modo='MIX'):
        x = s.N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = modo
        if isinstance(f, (int, float)): x.inputs[0].default_value = f
        else: s.K.new(f, x.inputs[0])
        for i, v in ((6, a), (7, b)):
            if isinstance(v, str): x.inputs[i].default_value = (*lin(v), 1)
            else: s.K.new(v, x.inputs[i])
        return x.outputs[2]
    def imagen(s, f, tipo='UV', color=True, esc=(1, 1, 1), repetir='REPEAT', suave='Cubic'): x = s.N.new('ShaderNodeTexImage'); x.image = bpy.data.images.load(f, check_existing=True); x.extension = repetir; x.interpolation = suave; s.K.new(s.coord(tipo, esc), x.inputs['Vector']); (None if color else setattr(x.image.colorspace_settings, 'name', 'Non-Color')); return x
    def pon(s, donde, v): s.K.new(v, s.b.inputs[donde]); return s
    def pintar(s, v): return s.pon('Base Color', v)
    def relieve(s, v, k=.3, d=.02, luego=None):
        x = s.N.new('ShaderNodeBump'); x.inputs['Strength'].default_value = k; x.inputs['Distance'].default_value = d; s.K.new(v, x.inputs['Height'])
        if s.b.inputs['Normal'].links: s.K.new(s.b.inputs['Normal'].links[0].from_socket, x.inputs['Normal'])
        s.K.new(x.outputs[0], s.b.inputs['Normal']); return s
    def factor(s): """Cuanto mira la superficie hacia el costado (0 de frente, 1 al borde)."""; x = s.N.new('ShaderNodeLayerWeight'); x.inputs[0].default_value = .4; return x.outputs[1]
def vidrio(color='#ffffff', rug=0, ior=1.48, sombra=.0, **o):
    """Vidrio o agua. Sin causticas la luz no pasaria: los rayos de sombra lo ven transparente, tenido de su color. sombra: cuanto oscurece igual."""
    m = Mat(color, rug=rug, trans=1, ior=ior, **o); N, K = m.N, m.K; s = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); t = N.new('ShaderNodeBsdfTransparent'); c = lin(color); t.inputs[0].default_value = (*[v * (1 - sombra) for v in c], 1); p = N.new('ShaderNodeLightPath'); x = N.new('ShaderNodeMixShader'); K.new(m.cuenta('MAXIMUM', p.outputs['Is Shadow Ray'], p.outputs['Is Diffuse Ray']), x.inputs[0]); K.new(m.b.outputs[0], x.inputs[1]); K.new(t.outputs[0], x.inputs[2]); K.new(x.outputs[0], s.inputs[0]); return m
def oro(rug=.18): return Mat('#f3c063', rug=rug, metal=1)
def acero(rug=.2, c='#d9dde2'): return Mat(c, rug=rug, metal=1)
def luminoso(c, k=5): return Mat('#000000', emi=c, k=k, spec=0)

# ---------------------------------------------------------------- mallas
def _obj(n, me, m=None):
    o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
    for x in (m if isinstance(m, (list, tuple)) else [m] if m else []): me.materials.append(x.m if isinstance(x, Mat) else x)
    return o
def liso(o, ang=40):
    me = o.data; me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(ang)); me.update(); return o
def malla(n, V, F, m=None, uv=None, ang=40, mi=None):
    me = bpy.data.meshes.new(n); me.from_pydata([tuple(v) for v in V], [], F); me.validate(); me.update(); o = _obj(n, me, m)
    if uv is not None: l = me.uv_layers.new(name='UV'); l.data.foreach_set('uv', np.array([uv[i] for f in F for i in f], 'f4').reshape(-1) if len(uv) == len(V) else np.array(uv, 'f4').reshape(-1))
    if mi is not None: me.polygons.foreach_set('material_index', mi)
    return liso(o, ang)
def curva(P, n=12, cerrada=False):
    """Catmull-Rom por los puntos (2D o 3D): perfiles suaves con pocos datos."""
    P = [Vector(p if len(p) == 3 else (*p, 0)) for p in P]; d = len(P); R = []; g = lambda i: P[i % d] if cerrada else P[min(max(i, 0), d - 1)]
    for i in range(d if cerrada else d - 1):
        a, b, c, e = g(i - 1), g(i), g(i + 1), g(i + 2)
        for k in range(n): t = k / n; R.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - e) * t * t + (3 * b - a - 3 * c + e) * t ** 3))
    if not cerrada: R.append(P[-1])
    return R
def curva2(P, n=12, cerrada=False): return [(v.x, v.y) for v in curva(P, n, cerrada)]
def torno(perfil, m=None, lados=96, ang=35, arco=(0, TAU), n='torno', mi=None, radio=None):
    """Superficie de revolucion alrededor de Z. perfil [(r, z)] de abajo hacia arriba por afuera. UV: u = vuelta, v = largo del perfil (0..1). radio(ang, r, z) deforma."""
    P = [(max(r, 0), z) for r, z in perfil]; lleno = abs(arco[1] - arco[0] - TAU) < 1e-6; L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    V, F, U, MI = [], [], [], []; q = lados + 1
    for (r, z), l in zip(P, L):
        for k in range(q): a = arco[0] + (arco[1] - arco[0]) * k / lados; rr = radio(a, r, z) if radio else r; V.append((rr * math.cos(a), rr * math.sin(a), z)); U.append((k / lados, l / L[-1]))
    for i in range(len(P) - 1):
        for k in range(lados): a = i * q + k; F.append((a, a + 1, a + q + 1, a + q)); MI.append(mi[i] if mi else 0)
    o = malla(n, V, F, m, U, 180, MI if mi else None); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.dissolve_degenerate(b, edges=b.edges, dist=1e-6); b.to_mesh(o.data); b.free(); return liso(o, ang)
def mod(o, tipo, **k):
    x = o.modifiers.new(tipo, tipo)
    for a, b in k.items(): setattr(x, a, b)
    return o
def sub(o, n=2): return liso(mod(o, 'SUBSURF', levels=n, render_levels=n), 180)
def bisel(o, w=.02, seg=3, ang=35): mod(o, 'BEVEL', width=w, segments=seg, limit_method='ANGLE', angle_limit=math.radians(ang), harden_normals=False); return o
def caja(tam, m=None, r=0.0, seg=4, pos=(0, 0, 0), giro=(0, 0, 0), n='caja', cortes=0):
    b = bmesh.new(); bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=tam, verts=b.verts)
    if cortes: bmesh.ops.subdivide_edges(b, edges=b.edges, cuts=cortes, use_grid_fill=True)
    me = bpy.data.meshes.new(n); b.to_mesh(me); b.free(); o = _obj(n, me, m)
    if r: bisel(o, r, seg)
    o.location = pos; o.rotation_euler = rad(*giro); return liso(o, 40)
def esfera(r, m=None, pos=(0, 0, 0), esc=(1, 1, 1), giro=(0, 0, 0), seg=48, n='esfera'):
    b = bmesh.new(); b.loops.layers.uv.new('UV'); bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg // 2, radius=r, calc_uvs=True); me = bpy.data.meshes.new(n); b.to_mesh(me); b.free(); o = _obj(n, me, m); o.location = pos; o.scale = esc; o.rotation_euler = rad(*giro); return liso(o, 180)
def ico(r, m=None, pos=(0, 0, 0), n=5, esc=(1, 1, 1), giro=(0, 0, 0)): b = bmesh.new(); bmesh.ops.create_icosphere(b, subdivisions=n, radius=r); me = bpy.data.meshes.new('ico'); b.to_mesh(me); b.free(); o = _obj('ico', me, m); o.location = pos; o.scale = esc; o.rotation_euler = rad(*giro); return liso(o, 180)
def toro(R, r, m=None, pos=(0, 0, 0), giro=(0, 0, 0), seg=96, lados=24, arco=(0, TAU), esc=(1, 1, 1)): o = torno([(R + r * math.cos(a), r * math.sin(a)) for a in [TAU * i / lados for i in range(lados + 1)]], m, seg, 180, arco); o.location = pos; o.rotation_euler = rad(*giro); o.scale = esc; return o
def cil(r, h, m=None, pos=(0, 0, 0), giro=(0, 0, 0), b=.0, lados=64, r2=None): r2 = r if r2 is None else r2; P = [(0, 0), (r - b, 0)] + ([(r, b)] if b else [(r, 0)]) + ([(r2, h - b)] if b else [(r2, h)]) + [(r2 - b, h), (0, h)]; o = torno([p for i, p in enumerate(P) if i == 0 or p != P[i - 1]], m, lados, 30); o.location = pos; o.rotation_euler = rad(*giro); return o
def tubo(P, r, m=None, cerrado=False, res=8, suave=True, n='tubo', radios=None, tapas=True, paso=6):
    """Tubo por una lista de puntos 3D."""
    c = bpy.data.curves.new(n, 'CURVE'); c.dimensions = '3D'; c.bevel_depth = r; c.bevel_resolution = res; c.use_fill_caps = tapas; Q = curva(P, paso, cerrado) if suave else [Vector(p) for p in P]; s = c.splines.new('POLY'); s.points.add(len(Q) - 1); s.use_cyclic_u = cerrado; s.use_smooth = True
    for i, (p, q) in enumerate(zip(s.points, Q)): p.co = (*q, 1); p.radius = 1 if not radios else (np.interp(i / (len(Q) - 1), np.linspace(0, 1, len(radios)), radios))
    return _obj(n, c, m)
def lamina(contornos, alto, m=None, b=.0, seg=3, n='lamina', pos=(0, 0, 0), giro=(0, 0, 0), res=2):
    """Extruye uno o varios contornos cerrados 2D (los de adentro quedan como agujeros). Centrada en z = 0."""
    c = bpy.data.curves.new(n, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = max(alto / 2 - b, 0); c.bevel_depth = b; c.bevel_resolution = seg; c.resolution_u = res
    for P in (contornos if isinstance(contornos[0][0], (tuple, list, Vector)) else [contornos]):
        s = c.splines.new('POLY'); s.points.add(len(P) - 1); s.use_cyclic_u = True; s.use_smooth = False
        for p, q in zip(s.points, P): p.co = (q[0], q[1], 0, 1)
    o = _obj(n, c, m); o.location = pos; o.rotation_euler = rad(*giro); return o
def texto3d(t, k, tam, prof=.1, b=.01, m=None, pos=(0, 0, 0), giro=(90, 0, 0), ancla='CENTER', sep=1.0, linea=1.0, seg=3):
    c = bpy.data.curves.new('t', 'FONT'); c.body = t; c.font = bpy.data.fonts.load(FUENTES[k][0], check_existing=True); c.size = tam; c.extrude = max(prof / 2 - b, 0); c.bevel_depth = b; c.bevel_resolution = seg; c.align_x = ancla; c.align_y = 'CENTER'; c.space_character = sep; c.space_line = linea; o = _obj('t', c, m); o.location = pos; o.rotation_euler = rad(*giro); return o
def en_malla(o):
    """Convierte curvas y modificadores en malla fija (para deformarla vertice por vertice)."""
    d = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(d); me = bpy.data.meshes.new_from_object(e, preserve_all_data_layers=True, depsgraph=d); n = bpy.data.objects.new(o.name, me); bpy.context.collection.objects.link(n); n.matrix_world = o.matrix_world.copy(); bpy.data.objects.remove(o); return n
def puntos(o): a = np.empty(len(o.data.vertices) * 3, 'f4'); o.data.vertices.foreach_get('co', a); return a.reshape(-1, 3)
def mover(o, a): o.data.vertices.foreach_set('co', np.asarray(a, 'f4').reshape(-1)); o.data.update(); return o
def deformar(o, f): """f(array n x 3) -> array n x 3"""; return mover(o, f(puntos(o).copy()))
def abollar(o, k=.05, esc=2.0, oct=3, semilla=0, eje=None):
    """Desplaza cada vertice por su normal con ruido fractal: masas, panes, piedras."""
    a = puntos(o); n = np.empty_like(a).reshape(-1); o.data.vertices.foreach_get('normal', n); n = n.reshape(-1, 3); d = np.array([noise.fractal(Vector(p) * esc + Vector((semilla * 7.3, semilla * 3.1, 0)), 1.0, 2.0, oct) for p in a], 'f4')[:, None]; return mover(o, a + (n if eje is None else np.array(eje, 'f4')) * d * k)
def copia(o, pos=None, giro=None, esc=None):
    c = o.copy(); bpy.context.collection.objects.link(c)
    if pos is not None: c.location = pos
    if giro is not None: c.rotation_euler = rad(*giro)
    if esc is not None: c.scale = (esc,) * 3 if isinstance(esc, (int, float)) else esc
    return c
def grupo(objs, pos=(0, 0, 0), giro=(0, 0, 0), esc=1.0):
    """Cuelga objetos de un vacio para moverlos juntos."""
    e = bpy.data.objects.new('g', None); bpy.context.collection.objects.link(e)
    for o in objs:
        if o.parent is None: o.parent = e
    e.location = pos; e.rotation_euler = rad(*giro); e.scale = (esc,) * 3 if isinstance(esc, (int, float)) else esc; return e
def todos(): return [o for o in bpy.context.scene.objects if o.type in ('MESH', 'CURVE', 'FONT', 'META', 'EMPTY') and o.parent is None]
def piso(m, z=0, tam=60): b = tam / 2; return malla('piso', [(-b, -b, z), (b, -b, z), (b, b, z), (-b, b, z)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
def infinito(m, y=6, z=0, r=2.5, ancho=60, alto=40, frente=30):
    """Fondo sin fin: piso que sube en curva por atras."""
    P = [(-frente, z)] + [(y + r * math.sin(a), z + r - r * math.cos(a)) for a in [math.pi / 2 * i / 24 for i in range(25)]] + [(y + r, z + alto)]; V = [(x, p[0], p[1]) for p in P for x in (-ancho / 2, ancho / 2)]; return malla('inf', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P) - 1)], m, ang=180)
def sombra_piso(z=0, tam=40): o = piso(Mat('#ffffff', rug=1), z, tam); o.is_shadow_catcher = True; return o
def gotas(sup, n, r0, r1, m, semilla=1, aplasta=.55, filtro=None):
    """Gotas de condensacion pegadas a la superficie de un objeto (muestreo por area)."""
    d = bpy.context.evaluated_depsgraph_get(); e = sup.evaluated_get(d); me = e.to_mesh(); me.calc_loop_triangles(); T = me.loop_triangles; M = e.matrix_world; R = M.to_3x3(); A = np.array([t.area for t in T]); rg = np.random.default_rng(semilla); el = rg.choice(len(T), n * 2, p=A / A.sum()); base = esfera(1, m, seg=16); base.location = (0, 0, -9999); base.hide_render = True; hechas = []; Q = []
    for i in el:
        if len(hechas) >= n: break
        t = T[i]; u, v = rg.random(2); (u, v) = (1 - u, 1 - v) if u + v > 1 else (u, v); a, b, c = (me.vertices[k].co for k in t.vertices); p = M @ (a + (b - a) * u + (c - a) * v); nn = (R @ t.normal).normalized(); r = r0 + (r1 - r0) * rg.random() ** 5
        if filtro and not filtro(p, nn): continue
        if any((p - q).length < (r + s) * .95 for q, s in Q[-900:]): continue
        o = base.copy(); o.hide_render = False; bpy.context.collection.objects.link(o); o.location = p; o.rotation_euler = nn.to_track_quat('Z', 'Y').to_euler(); f = 1 + .25 * rg.random(); o.scale = (r, r * f, r * aplasta); hechas.append(o); Q.append((p, r))
    e.to_mesh_clear(); return hechas
def juntar(objs):
    """Une varias mallas (con sus transformaciones) en una sola."""
    bpy.context.view_layer.update(); V, F, k = [], [], 0; d = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        e = o.evaluated_get(d); me = e.to_mesh(); M = np.array(e.matrix_world); a = np.empty(len(me.vertices) * 3, 'f4'); me.vertices.foreach_get('co', a); a = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; V.append(a); F += [tuple(k + i for i in p.vertices) for p in me.polygons]; k += len(a); e.to_mesh_clear()
    mt = [m for m in objs[0].data.materials]; [bpy.data.objects.remove(o) for o in objs]; o = malla('junto', np.concatenate(V), F, ang=180); [o.data.materials.append(m) for m in mt]; return o
def remallar(objs, voxel=.03, suave=6, k=.5): o = juntar(objs); mod(o, 'REMESH', mode='VOXEL', voxel_size=voxel, use_smooth_shade=True); mod(o, 'SMOOTH', factor=k, iterations=suave); return o
def nube(P, m, pos=(0, 0, 0), esc=1.0, voxel=.035, suave=5): return [remallar([ico(r * esc, m, (pos[0] + x * esc, pos[1] + y * esc, pos[2] + z * esc), 4) for x, y, z, r in P], voxel * esc, suave)]
def hielo(l, m, pos=(0, 0, 0), giro=(0, 0, 0), semilla=1): o = caja((l, l, l), None, 0, cortes=3); o.data.materials.append(m.m); deformar(o, lambda a: a * (1 - .10 * (np.abs(a) > l * .49).sum(1, keepdims=True).clip(0, 2) / 2)); abollar(o, .05 * l, 2.2 / l, 2, semilla); sub(o, 2); o.location = pos; o.rotation_euler = rad(*giro); return o
def fundido(P, m, res=.06, umbral=.6):
    """Bolas que se funden entre si (liquidos, espuma). P = [(x, y, z, r), ...]. Cada llamada es una familia aparte."""
    fundido.n = getattr(fundido, 'n', 0) + 1; n = 'liq' + ''.join(chr(97 + int(c)) for c in str(fundido.n)); b = bpy.data.metaballs.new(n); b.resolution = res; b.render_resolution = res; b.threshold = umbral; o = bpy.data.objects.new(n, b); bpy.context.collection.objects.link(o)
    for x, y, z, r in P: e = b.elements.new(); e.co = (x, y, z); e.radius = r * 1.6
    b.materials.append(m.m); return o
def madera(c1='#6b3d1f', c2='#a06a3c', esc=1.0, eje=0, rug=.45, barniz=.15):
    """Veta larga a lo largo de un eje (0 = X, 1 = Y, 2 = Z)."""
    m = Mat(c1, rug=rug, barniz=barniz, barniz_rug=.2); e = [6 * esc] * 3; e[eje] = .5 * esc; a = m.ruido(1, 6, .6, estira=tuple(e), dist=.6); e2 = [38 * esc] * 3; e2[eje] = 1.2 * esc; b = m.ruido(1, 3, .6, estira=tuple(e2)); v = m.cuenta('ADD', m.cuenta('MULTIPLY', a, .72), m.cuenta('MULTIPLY', b, .28)); m.pintar(m.rampa(v, (.34, c1), (.50, c2), (.58, c1), (.70, c2))); m.relieve(b, .15, .01); return m
def colorear(o, C):
    """Color por vertice (lineal); se lee en el material con m.atributo()."""
    a = o.data.color_attributes.new('col', 'FLOAT_COLOR', 'POINT'); C = np.asarray(C, 'f4'); a.data.foreach_set('color', np.concatenate([C, np.ones((len(C), 1), 'f4')], 1).reshape(-1)); return o
def _atributo(s, n='col'): x = s.N.new('ShaderNodeAttribute'); x.attribute_name = n; return x.outputs[0]
Mat.atributo = _atributo
def ruido3(P, esc=1.0, oct=4, semilla=0):
    """Ruido fractal por punto (n x 3), entre -1 y 1 mas o menos."""
    d = Vector((semilla * 17.31, semilla * 5.7, semilla * 9.1)); return np.array([noise.fractal(Vector(p) * esc + d, 1.0, 2.0, oct) for p in P], 'f4')
def ln(h): return np.array(lin(h), 'f4')
def entre(a, b, t): t = np.clip(t, 0, 1)[..., None]; return ln(a) * (1 - t) + ln(b) * t if isinstance(a, str) else a * (1 - t) + (ln(b) if isinstance(b, str) else b) * t
def suave(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def vapor(pos, alto, ancho, n=5, k=.5, semilla=1):
    """Hilos de vapor: laminas onduladas casi transparentes."""
    rg = np.random.default_rng(semilla); m = Mat('#ffffff', rug=1, emi='#ffffff', k=.55); L = m.N.new('ShaderNodeSeparateXYZ'); m.K.new(m.coord('UV'), L.inputs[0]); u = m.cuenta('MULTIPLY', L.outputs[0], m.cuenta('SUBTRACT', 1.0, L.outputs[0])); v = m.cuenta('MULTIPLY', m.rango(L.outputs[1], 0, .25), m.rango(L.outputs[1], 1, .35)); q = m.rango(m.ruido(1.6, 4, .6, 'Object', (2.2, 2.2, .7), 1.5), .38, .72); m.pon('Alpha', m.cuenta('MULTIPLY', m.cuenta('MULTIPLY', m.cuenta('MULTIPLY', u, 4 * k), v), q))
    for i in range(n):
        x0, y0, f, g = rg.normal(0, .28) * ancho, rg.normal(0, .2) * ancho, rg.random() * TAU, rg.random() * 2 + 2; V, U = [], []; w = ancho * (.35 + .3 * rg.random())
        for j in range(41):
            t = j / 40; cx = x0 + ancho * .22 * math.sin(f + t * g) * t; tw = f + t * 1.6
            for q_ in (0, 1): V.append((pos[0] + cx + (q_ - .5) * w * (1 + t) * math.cos(tw * .4), pos[1] + y0 + (q_ - .5) * w * math.sin(tw * .4), pos[2] + alto * t * (.8 + .2 * rg.random() if j == 0 else 1))); U.append((q_, t))
        o = malla('vapor', V, [(2 * j, 2 * j + 1, 2 * j + 3, 2 * j + 2) for j in range(40)], m, U, 180); o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
def rrect(w, h, r, n=14, x=0, y=0):
    """Contorno de un rectangulo de puntas redondas."""
    P = []
    for cx, cy, a0 in ((w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90), (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)): P += [(x + cx + r * math.cos(math.radians(a0 + 90 * i / n)), y + cy + r * math.sin(math.radians(a0 + 90 * i / n))) for i in range(n + 1)]
    return P
def loft(R, m=None, cerrado=True, tapas=True, ang=40, uv=True, n='loft'):
    """Une anillos de igual cantidad de puntos (R[i][j] = xyz) en una malla."""
    a = np.array(R, 'f4'); I, J = a.shape[:2]; q = J if cerrado else J - 1; V = a.reshape(-1, 3); F = [(i * J + j, i * J + (j + 1) % J, (i + 1) * J + (j + 1) % J, (i + 1) * J + j) for i in range(I - 1) for j in range(q)]
    if tapas and cerrado: F += [tuple(range(J))[::-1], tuple((I - 1) * J + j for j in range(J))]
    return malla(n, V, F, m, [(i / (I - 1), j / max(J - 1, 1)) for i in range(I) for j in range(J)] if uv else None, ang)
def cinta(P, r, colores, m=None, lados=28, paso=14, radios=None, aplasta=1.0, suave=True):
    """Tubo macizo con un degrade de colores a lo largo (color por vertice)."""
    Q = [Vector(p) for p in P] if not suave else curva(P, paso); T = [(Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized() for i in range(len(Q))]; N = T[0].orthogonal().normalized(); A, C = [], []; cols = [ln(c) for c in colores]; L = [0.0]
    for a, b in zip(Q, Q[1:]): L.append(L[-1] + (b - a).length)
    for i, (q, t) in enumerate(zip(Q, T)):
        N = (N - t * N.dot(t)).normalized(); B = t.cross(N); u = L[i] / L[-1]; e = min(L[i], L[-1] - L[i]); R = r * (np.interp(u, np.linspace(0, 1, len(radios)), radios) if radios else 1); R = R * math.sqrt(max(1 - max(0, 1 - e / R) ** 2, 1e-4)); A.append([q + (N * math.cos(w) + B * math.sin(w) * aplasta) * R for w in [TAU * k / lados for k in range(lados)]]); k = u * (len(cols) - 1); j = min(int(k), len(cols) - 2); C += [cols[j] + (cols[j + 1] - cols[j]) * (k - j)] * lados
    if m is None: m = Mat('#ffffff', rug=.16, barniz=1, barniz_rug=.03, sss=.15, sss_r=(1, .6, .6), sss_e=.05); m.pintar(m.atributo())
    return colorear(loft(A, m, ang=180), np.array(C))
def disco_uv(r, m, z=0, r0=0.0, n=128):
    """Disco (o aro) con la imagen centrada: UV = posicion."""
    V, F, k = [], [], 6
    for i in range(k + 1):
        for j in range(n): a = TAU * j / n; q = r0 + (r - r0) * i / k; V.append((q * math.cos(a), q * math.sin(a), z))
    for i in range(k):
        for j in range(n): F.append((i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n))
    return malla('disco', V, F, m, [(.5 + v[0] / r / 2, .5 + v[1] / r / 2) for v in V], 180)
def burbuja(film=420, k=.9):
    """Pompa de jabon: transparente de frente, espejo de colores en el borde."""
    m = Mat('#ffffff', rug=.02, metal=1); I = m.b.inputs; I['Thin Film Thickness'].default_value = film; I['Thin Film IOR'].default_value = 1.6; N, K = m.N, m.K; s = next(n for n in N if n.type == 'OUTPUT_MATERIAL'); t = N.new('ShaderNodeBsdfTransparent'); x = N.new('ShaderNodeMixShader'); w = N.new('ShaderNodeLayerWeight'); w.inputs[0].default_value = .22; K.new(m.cuenta('ADD', m.cuenta('MULTIPLY', w.outputs[1], k), .06), x.inputs[0]); K.new(t.outputs[0], x.inputs[1]); K.new(m.b.outputs[0], x.inputs[2]); K.new(x.outputs[0], s.inputs[0]); return m
def seda(m, tam, z=0.0, alto=.22, semilla=1, libre=None, n=240, giro=35, esc=1.0):
    """Tela con pliegues sobre el piso. libre = (x, y, radio) queda aplastado (donde se apoya el producto)."""
    V, F = [], []; c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); g = np.linspace(-tam / 2, tam / 2, n); X, Y = np.meshgrid(g, g); U, W = (X * c + Y * s) * esc, (-X * s + Y * c) * esc; P = np.stack([U * .42, W * 1.15, U * 0], -1).reshape(-1, 3); a = ruido3(P, 1.0, 2, semilla).reshape(X.shape); b = ruido3(P * np.array([1.4, 2.3, 1]), 1.0, 2, semilla + 3).reshape(X.shape); h = (1 - np.abs(a) * 1.7) ** 3 * .8 + (1 - np.abs(b) * 1.9) ** 3 * .28; h = np.maximum(h, 0) * alto
    if libre: d = np.hypot(X - libre[0], Y - libre[1]); h *= np.clip((d - libre[2]) / (libre[2] * .8), 0, 1) ** 1.2
    V = np.stack([X, Y, h + z], -1).reshape(-1, 3); F = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(n - 1) for j in range(n - 1)]; o = malla('seda', V, F, m, ang=180); mod(o, 'SMOOTH', factor=.5, iterations=6); return o

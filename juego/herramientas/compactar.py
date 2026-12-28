#!/usr/bin/env python3
"""Arma una copia liviana de datos/ para poder mandar el juego por chat. NUNCA toca los originales: lee de una carpeta y escribe en otra.
El juego lee la copia sin cambiar una linea de codigo: mismos nombres, mismos formatos.
Uso: compactar.py <datos> <salida> [--nivel 1|2|3]      (3 = lo mas chico; empaquetar.sh sube de nivel solo si no entra)
Que hace con cada cosa:
  modelos/*.imp        redondea posiciones a menos de un milimetro y normales a 0,1 grados, y saca el nivel de detalle intermedio
  texturas/mat, desgaste  pasan de JPEG a ondas (.igf): la mitad del peso con el mismo error
  planetas/*           van igual: relieve, color, agua y luces ya salen comprimidos con ondas (herramientas/planetas/onda.py)
  texturas/calcos.png  letreros a 2048 px y 256 colores
  texturas/carteles, disenos  anuncios, letras de los negocios y dibujos de la pintura: de JPEG y PNG a ondas
  planetas/*.igf, nubes  solo lo que se mira (color, luces, nubes) va con un paso un poco mas grande
Los modelos se comprimen con LZMA, que el juego sabe leer (src/core/lzma.cpp): un cuarto menos que con zlib. Los modelos quedan en la version 3 del formato: numeros
enteros en vez de decimales, sin tangentes (el juego las recalcula) y un solo flujo por clase de dato para todo el paquete (ver 'modelo' aca y MeshLib::parse en el juego). Todo lo demas va igual."""
import contextlib, hashlib, inspect, io, json, lzma, os, shutil, struct, sys, types, zlib
from multiprocessing import Pool
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
# paso de las ondas: materiales (color, normales, mascara), desgaste | k: calcos en px | cerca: hasta cuantos vertices se deja un solo nivel | lejos: desde cuantos se saca el nivel fino
# pesa: entre cuanto y cuanto (kB) tiene que pesar cada textura (color, normales, mascara). A las muy movidas (hojas, grava), donde el error no se nota, se les agranda el paso hasta que entran; a las lisas (acero, pintura), donde un rayon se ve de lejos, se les achica hasta el minimo de FINO
# pos: en cuantas partes se divide el largo de la pieza (nivel fino, nivel lejano) | piso: 2^piso metros es lo mas fino que se guarda, por chica que sea la pieza | nor: paso de las normales, de 32767 | uv: 2^-uv es el paso de la textura | col: paso de la oclusion y del desgaste | cuatro: que niveles quedan de los modelos que traen cuatro
FINA = dict(pos=(32768, 8192), piso=(-18, -18), nor=(32, 256), uv=11, col=8.5, cuatro=(0, 1, 2, 3))
NIVEL = {1: dict(FINA, mat=(13, 40, 44), pesa=((20, 50), (24, 72), (8, 20)), des=30, k=2048, cerca=4000, lejos=1 << 30, onda=1., planetas=1.),
         2: dict(FINA, pos=(16384, 4096), piso=(-14, -12), nor=(64, 256), uv=10, col=17, cuatro=(0, 2), mat=(15, 46, 52), pesa=((17, 43), (21, 62), (7, 17)), des=36, k=2048, cerca=9000, lejos=1 << 30, onda=1.25, planetas=1.4),
         3: dict(FINA, pos=(8192, 4096), piso=(-13, -11), nor=(64, 256), uv=10, col=17, cuatro=(0, 2), mat=(26, 76, 90), pesa=((9, 24), (10, 34), (4, 10)), des=64, k=1024, cerca=12000, lejos=30000, onda=1.6, planetas=2.)}
GRUESAS = tuple('planetas/%s.igf' % q for q in ('suelo_lejos', 'suelo_cerca', 'luna_c', 'marte_c', 'mercurio_c', 'venus_c', 'tierra_c', 'tierra_luces', 'sitios_c', 'sitios_fc'))   # solo lo que se mira: el relieve y el agua no se tocan, o las naves guardadas quedarian flotando
MUCHOS = ('vegetacion.imp', 'arboles.imp', 'cesped.imp', 'gente.imp', 'monumentos.imp', 'plazas.imp')   # se dibujan de a miles, o se miran desde lejos y desde cerca: conservan sus cuatro niveles
FINO = (5, 4, 10)
VERT = np.dtype([('p', '<f4', 3), ('n', '<i2', 2), ('t', '<i2', 2), ('uv', '<f4', 2), ('c', 'u1', 4), ('m', 'u1'), ('z', 'u1'), ('f', 'u1'), ('q', 'u1')])

def z(d, formas=((3, 0, 0), (0, 0, 0))):   # bloque LZMA: 'L', un byte con los parametros y el flujo crudo; se queda con la mejor de varias maneras de comprimir
    r = None; dic = max(4096, 1 << max(len(d) - 1, 1).bit_length())
    for lc, lp, pb in formas: q = bytes([76, (pb * 5 + lp) * 9 + lc]) + lzma.compress(d, format=lzma.FORMAT_RAW, filters=[dict(id=lzma.FILTER_LZMA1, preset=9 | lzma.PRESET_EXTREME, lc=lc, lp=lp, pb=pb, dict_size=min(dic, 1 << 26), nice_len=273)]); r = q if r is None or len(q) < len(r) else r
    return r

# ---------- Modelos ----------
def abrir(d, n, paso): a = np.frombuffer(zlib.decompress(d), 'u1').reshape(paso, n); return np.cumsum(a, axis=1, dtype='u1').T.copy()
def peso(a): t = a.T; e = t.copy(); e[:, 1:] -= t[:, :-1]; return len(zlib.compress(e.tobytes(), 9))   # solo para elegir el orden de los vertices
def planos(a):   # (n, k) enteros -> diferencia con el vertice de antes, signo al final y un plano por byte; devuelve cuantos bytes hacen falta
    d = np.diff(a.astype('i8'), axis=0, prepend=np.zeros((1, a.shape[1]), 'i8')); u = (d << 1) ^ (d >> 63); n = max(1, (int(u.max()).bit_length() + 7) // 8) if u.size else 1; return n, b''.join((u >> 8 * j & 255).astype('u1').T.tobytes() for j in range(n))
def reordenar(V, I):   # vertices vecinos seguidos: comprime mejor; el dibujo es el mismo
    T = I.reshape(-1, 3); c = V['p'][T].mean(1); lo = c.min(0); g = np.clip((c - lo) / max(float(np.ptp(c, axis=0).max()), 1e-6) * 1023, 0, 1023).astype('u8')
    def abre(x): x = (x | x << 16) & 0x030000FF; x = (x | x << 8) & 0x0300F00F; x = (x | x << 4) & 0x030C30C3; return (x | x << 2) & 0x09249249
    n = V['n'][T[:, 0]]; o = np.lexsort((abre(g[:, 0]) | abre(g[:, 1]) << np.uint64(1) | abre(g[:, 2]) << np.uint64(2), n[:, 1] >> 13, n[:, 0] >> 13, V['m'][T[:, 0]])); T = T[o].reshape(-1)
    u, pos = np.unique(T, return_index=True); orden = u[np.argsort(pos)]; inv = np.zeros(len(V), '<u4'); inv[orden] = np.arange(len(orden)); return V[orden], inv[T].astype('<u4')
def soldar(V, I):   # Blender guarda la normal de cada esquina con un error minimo, y con eso el mismo punto salia repetido hasta seis veces: se juntan los que estan en el mismo lugar, con la misma textura, y miran para el mismo lado (1,3 grados)
    q = V.copy(); q['n'] = 0; q['t'] = 0; q['c'][:, :2] = 0; g = np.unique(q.view(np.dtype((np.void, V.dtype.itemsize))), return_inverse=True)[1].reshape(-1); N, T, A = octa(V['n']), octa(V['t']), V['c'][:, :2].astype('i4'); rep = np.arange(len(V)); pend = rep.copy()
    while len(pend):
        gi = g[pend]; u, pri = np.unique(gi, return_index=True); r = pend[pri][np.searchsorted(u, gi)]; ok = ((N[pend] * N[r]).sum(1) > .99974) & ((T[pend] * T[r]).sum(1) > .97) & (abs(A[pend] - A[r]).max(1) <= 18); rep[pend[ok]] = r[ok]; pend = pend[~ok]
    I = rep[I]; u, pos = np.unique(I, return_index=True); orden = u[np.argsort(pos)]; inv = np.zeros(len(V), '<u4'); inv[orden] = np.arange(len(orden)); return V[orden], inv[I].astype('<u4')
def octa(a): x, y = np.clip(a.astype('f8') / 32767, -1, 1).T; z_ = 1 - abs(x) - abs(y); m = z_ < 0; q = np.stack([np.where(m, (1 - abs(y)) * np.where(x >= 0, 1, -1), x), np.where(m, (1 - abs(x)) * np.where(y >= 0, 1, -1), y), z_], 1); return q / np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-12)
def largo1(x): l = np.linalg.norm(x, axis=1, keepdims=True); return np.where(l > 1e-12, x / np.maximum(l, 1e-12), 0)
def giros(V, I):   # tangentes: el juego las recalcula (promedio de los triangulos vecinos pesado por el angulo de la esquina: 'tangentes' en src/gfx/mesh.cpp, mismas cuentas) y aca se guarda solo el giro que falta, en 256 partes de vuelta; por debajo de 3,5 grados no se nota y va cero
    T = I.reshape(-1, 3).astype('i8'); P, U, N = V['p'].astype('f8'), V['uv'].astype('f8'), octa(V['n']); a, b, c = (P[T[:, k]] for k in range(3)); r, s = U[T[:, 1]] - U[T[:, 0]], U[T[:, 2]] - U[T[:, 0]]; ar = r[:, 0] * s[:, 1] - r[:, 1] * s[:, 0]
    d = largo1(((b - a) * s[:, 1:] - (c - a) * r[:, 1:]) * np.where(ar < 0, -1, 1)[:, None]); d[abs(ar) < 1e-14] = 0; B = np.zeros_like(P)
    for k in range(3):
        v = T[:, k]; n = N[v]; pr = lambda x: largo1(x - n * (x * n).sum(1, keepdims=True)); w = np.arccos(np.clip((pr(P[T[:, (k + 1) % 3]] - P[v]) * pr(P[T[:, (k + 2) % 3]] - P[v])).sum(1), -1, 1)); g = pr(d) * w[:, None]
        for e in range(3): B[:, e] += np.bincount(v, g[:, e], len(V))
    l = np.linalg.norm(B, axis=1, keepdims=True); eje = np.where(abs(N[:, 2:]) < .9, np.array([[0., 0, 1]]), np.array([[1., 0, 0]])); B = np.where(l > 1e-6, B / np.maximum(l, 1e-6), largo1(np.cross(eje, N))); C = np.cross(N, B); t = octa(V['t']); g = np.arctan2((t * C).sum(1), (t * B).sum(1)); q = np.where(abs(g) < np.radians(3.5), 0, np.round(g * 128 / np.pi)).astype('i8'); q = (q + 128) % 256 - 128
    return 1, ((q << 1) ^ (q >> 63)).astype('u1').tobytes()
def modelo(a):
    src, dst, N, calcos = a; b = open(src, 'rb').read(); assert b[:4] == b'IGMP', src; ver, jl, jc = struct.unpack_from('<III', b, 4); J = json.loads(zlib.decompress(b[16:16 + jc])); p = 16 + jc; sal = [[] for _ in range(7)]; dec = np.array([m in calcos for m in J['materiales']] + [False] * 256)
    for m in J['mallas']:
        F = []
        for l in m['lod']:
            r = []
            for _ in range(2): c, = struct.unpack_from('<I', b, p); r.append(b[p + 4:p + 4 + c]); p += 4 + c
            F.append((l, r))
        n = len(F); v0 = F[0][0]['v']; f = n - 2 if n > 2 and F[-1][0]['v'] < .05 * F[-2][0]['v'] else n - 1; m['lod'] = []   # si el nivel lejano es demasiado tosco (las torres de luz pierden los reflectores) queda el del medio
        q = (list(range(n)) if os.path.basename(src) in MUCHOS else [i for i in N['cuatro'] if i < n]) if n > 3 else [0] if v0 < N['cerca'] or n == 1 else [f] if v0 > N['lejos'] else [0, f]   # cuatro niveles: plantas y rocas, que se dibujan de a miles y necesitan los livianos
        for k in q:
            l, (vb, ib) = F[k]; V = abrir(vb, l['v'], 36).reshape(-1).view(VERT).copy(); I = abrir(ib, l['i'], 4).reshape(-1).view('<u4').copy(); ex = [V]; ix = [I]
            if k and dec.any():   # los letreros que el nivel lejano perdio se traen del nivel fino: si no, desaparecen al alejarse
                W = abrir(F[0][1][0], v0, 36).reshape(-1).view(VERT); T = abrir(F[0][1][1], F[0][0]['i'], 4).reshape(-1).view('<u4').reshape(-1, 3); s = dec[W['m'][T[:, 0]]]
                if s.any() and not dec[V['m']].any(): u, inv = np.unique(T[s], return_inverse=True); ex.append(W[u]); ix.append((inv + len(V)).astype('<u4').reshape(-1))
            V = np.concatenate(ex); I = np.concatenate(ix); tam = max(float(np.ptp(V['p'], axis=0).max()) if len(V) else 1, 1e-3); paso = 2.0 ** np.clip(np.round(np.log2(tam / N['pos'][k > 0])), N['piso'][k > 0], -8 if k else -10); V['p'] = np.round(V['p'].astype('f8') / paso) * paso
            uu = np.where(dec[V['m']], 2.0 ** -16, 2.0 ** -N['uv'])[:, None]; V['uv'] = np.round(V['uv'].astype('f8') / uu) * uu
            for c, e in (('n', float(N['nor'][k > 0])), ('t', 512. if k else 256.)): V[c] = np.clip(np.round(V[c] / e) * e, -32767, 32767)
            for c in (0, 1): V['c'][:, c] = np.minimum(255, np.round(V['c'][:, c] / N['col']) * N['col'])
            V['p'][V['p'] == 0] = 0; V['uv'][V['uv'] == 0] = 0   # sin ceros negativos
            V, I = soldar(V, I)
            if k: V2, I2 = reordenar(V, I); V, I = (V2, I2) if sum(peso(x.view('u1').reshape(-1, s)) for x, s in ((V2, 36), (I2, 4))) < sum(peso(x.view('u1').reshape(-1, s)) for x, s in ((V, 36), (I, 4))) else (V, I)
            uu = np.where(dec[V['m']], 2.0 ** -16, 2.0 ** -N['uv'])[:, None]; pn, pt = N['nor'][k > 0], 512 if k else 256; h = np.maximum.accumulate(np.concatenate([[-1], I.astype('i8')]))[:-1] + 1; col = V['c'].astype('i8'); col[:, :2] = np.round(col[:, :2] / N['col']); assert not V['q'].any()
            K = [planos(x) for x in (np.round(V['p'].astype('f8') / paso), np.round(V['n'] / pn), np.round(V['uv'].astype('f8') / uu), col, np.stack([V['m'], V['z'], V['f']], 1))]; K.insert(2, giros(V, I)); hi = h - I.astype('i8'); hi = (hi << 1) ^ (hi >> 63); ni = max(1, (int(hi.max()).bit_length() + 7) // 8) if len(I) else 1
            for q_, (_, b_) in zip(sal, K): q_.append(b_)
            sal[6].append(b''.join((hi >> 8 * j & 255).astype('u1').tobytes() for j in range(ni))); m['lod'].append(dict(l, v=len(V), i=len(I), k=[int(np.log2(paso)), pn, pt] + [n_ for n_, _ in K] + [ni]))   # indice = el mas alto usado hasta ahora + 1 - lo guardado
    J['calco'] = [int(m in calcos) for m in J['materiales']]; J['uv'] = N['uv']; J['col'] = N['col']; js = json.dumps(J, separators=(',', ':')).encode(); c = z(js); b = b'IGMP' + struct.pack('<III', 3, len(js), len(c)) + c
    for q_ in sal: d = b''.join(q_); c = z(d); b += struct.pack('<II', len(d), len(c)) + c
    open(dst, 'wb').write(b); return dst

# ---------- Imagenes ----------
def foto(a):   # t: 0 color, 1 normales (dos canales: el tercero se recalcula), 2 mascaras (cada canal por su lado)
    src, dst, paso, t, pesa = a; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'planetas')); import onda
    im = np.asarray(Image.open(src).convert('RGB'), 'f4'); P = im[None] if t == 0 else im[None, ..., :2] if t == 1 else im.transpose(2, 0, 1)[..., None]
    for _ in range(6):
        with open(os.devnull, 'w') as n, contextlib.redirect_stdout(n): onda.guardar_fotos(dst, P, [paso, paso * 1.6, paso * 1.6] if t == 0 else [paso] * P.shape[-1])
        b = os.path.getsize(dst) / 1e3
        if not pesa or pesa[0] * .85 <= b <= pesa[1] * 1.04 or b < pesa[0] and paso <= FINO[t]: break
        paso = paso * (b / pesa[1]) ** .80 if b > pesa[1] else max(FINO[t], paso * max(b / pesa[0], .15) ** .70)
    return dst
def cuadros(a):   # una imagen cualquiera -> cuadrados con ondas y el tamano al final (ver enOndas en src/gfx/device.cpp)
    src, dst, paso, L, C = a; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'planetas')); import onda
    im = np.asarray(Image.open(src).convert('RGB' if C == 3 else 'L'), 'f4'); H, W = im.shape[:2]; im = im.reshape(H, W, -1); ny, nx = -(-H // L), -(-W // L); q = np.pad(im, ((0, ny * L - H), (0, nx * L - W), (0, 0)), mode='edge'); P = np.stack([q[y * L:y * L + L, x * L:x * L + L] for y in range(ny) for x in range(nx)])
    with open(os.devnull, 'w') as n, contextlib.redirect_stdout(n): onda.guardar_fotos(dst, P, [paso, paso * 1.6, paso * 1.6] if C == 3 else [paso])
    with open(dst, 'ab') as o: o.write(b'IGFR' + struct.pack('<II', W, H))
    return dst
def grueso(a):   # imagenes de los planetas que ya vienen con ondas: el mismo contenido con un paso mas grande
    src, dst, k = a; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'planetas')); import onda
    b = open(src, 'rb').read(); N, L, C = struct.unpack_from('<III', b, 4); p = 16; o = [b[:16]]
    for _ in range(L * C):
        n, = struct.unpack_from('<I', b, p); q = b[p + 4:p + 4 + n]; p += 4 + n; paso, _, nf = struct.unpack_from('<ffI', q); d = onda.codifica(onda.decodifica(q, N), paso * k, pasos=list(struct.unpack_from(f'<{nf}f', q, 12))); d = d if len(d) < len(q) else q; o.append(struct.pack('<I', len(d)) + d)
    open(dst, 'wb').write(b''.join(o)); return dst
def fuente(f, vis):   # el texto de una funcion y de todo lo que usa: si algo de eso cambia, lo guardado con la version anterior no sirve
    if f in vis or f not in globals(): return ''
    vis.add(f); g = globals()[f]
    if not isinstance(g, types.FunctionType): return '' if isinstance(g, (type, types.ModuleType)) else repr(g)
    r, C = inspect.getsource(g), [g.__code__]
    while C: c = C.pop(); r += ''.join(fuente(n, vis) for n in c.co_names); C += [q for q in c.co_consts if isinstance(q, types.CodeType)]
    return r
def guardado(a):   # lo que ya se comprimio con el mismo original y los mismos parametros no se vuelve a hacer
    f, a, cache, firma = a; h = hashlib.sha256((firma + f + repr([sorted(q) if isinstance(q, set) else q for q in a[2:]])).encode()); h.update(open(a[0], 'rb').read()); c = os.path.join(cache, h.hexdigest()[:40])
    if not os.path.exists(c): globals()[f](a); shutil.copyfile(a[1], c + f'.{os.getpid()}'); os.replace(c + f'.{os.getpid()}', c)
    else: shutil.copyfile(c, a[1]); os.utime(c)
    return a[1]
def calcos(a):
    src, dst, N = a; k = N['k']; o = np.asarray(Image.open(src).convert('RGBA'), 'f4'); w = o.shape[0] // k; A = o[..., 3:]; m = lambda x: x.reshape(k, w, k, w, -1).mean((1, 3)); al = m(A); c = np.where(al > 0, m(o[..., :3] * A) / np.maximum(al, 1e-3), 0)   # promedio pesado por la transparencia: sin bordes oscuros
    Image.fromarray(np.clip(np.concatenate([c, al], -1) + .5, 0, 255).astype('u1')).quantize(256, method=Image.Quantize.FASTOCTREE).save(dst, 'PNG', optimize=True); return dst

def main():
    A = sys.argv[1:]; nivel = int(A.pop(A.index('--nivel') + 1)) if '--nivel' in A else 1; A = [a for a in A if a != '--nivel']; src, dst = os.path.realpath(A[0]), os.path.abspath(A[1]); N = NIVEL[nivel]
    assert not os.path.realpath(dst).startswith(src), 'la salida no puede estar dentro de datos/'
    mats = json.load(open(src + '/materiales.json', encoding='utf8'))['materiales']; cal = {k for k, v in mats.items() if 'calco' in v.get('marcas', [])}; T = []; total = 0
    for raiz, _, fs in os.walk(src, followlinks=True):
        for f in fs:
            s = os.path.join(raiz, f); r = os.path.relpath(s, src); d = os.path.join(dst, r); os.makedirs(os.path.dirname(d), exist_ok=True); total += os.path.getsize(s)
            if r.startswith('modelos/') and f.endswith('.imp'): T.append((modelo, (s, d, {k: N[k] for k in ('pos', 'piso', 'nor', 'uv', 'col', 'cuatro', 'cerca', 'lejos')}, cal)))
            elif r.startswith('texturas/mat/') and f.endswith('.jpg'): t = 'cnm'.index(f[-5]); T.append((foto, (s, d[:-3] + 'igf', N['mat'][t], t, N['pesa'][t])))
            elif r.startswith('texturas/desgaste') and f.endswith('.jpg'): T.append((foto, (s, d[:-3] + 'igf', N['des'], 2, 0)))
            elif r == 'texturas/calcos.png': T.append((calcos, (s, d, {'k': N['k']})))
            elif N['onda'] > 1 and r.startswith('texturas/carteles/anun_'): T.append((cuadros, (s, d[:-3] + 'igf', 14 * N['onda'], 1024, 3)))
            elif N['onda'] > 1 and r.startswith('texturas/carteles/letras_'): T.append((cuadros, (s, d[:-3] + 'igf', 5 * N['onda'], 512, 1)))
            elif N['onda'] > 1 and r == 'planetas/tierra_nubes.jpg': T.append((cuadros, (s, d[:-3] + 'igf', 10 * N['onda'], 2048, 1)))
            elif N['onda'] > 1 and r == 'planetas/nubes_detalle.jpg': T.append((cuadros, (s, d[:-3] + 'igf', 14 * N['onda'], 1024, 1)))
            elif r.startswith('texturas/disenos/') and os.path.getsize(s) > 15000: T.append((cuadros, (s, d[:-3] + 'igf', 8., 512, 3)))
            elif N['onda'] > 1 and r in GRUESAS: T.append((grueso, (s, d, N['planetas'])))
            else: shutil.copyfile(s, d)
    T.sort(key=lambda t: -os.path.getsize(t[1][0])); aca = os.path.dirname(os.path.abspath(__file__)); cache = os.path.join(os.path.dirname(dst), 'cache-datos'); os.makedirs(cache, exist_ok=True); onda = open(os.path.join(aca, 'planetas/onda.py'), encoding='utf8').read(); firma = {}
    for f in {f for f, _ in T}: t = fuente(f.__name__, set()); firma[f.__name__] = hashlib.sha256((t + (onda if 'onda' in t else '')).encode()).hexdigest()
    with Pool(int(os.environ.get('HILOS', 2))) as P:
        for r in [P.apply_async(guardado, ((f.__name__, a, cache, firma[f.__name__]),)) for f, a in T]: r.get()
    g = {}
    for raiz, _, fs in os.walk(dst):
        for f in fs: r = os.path.relpath(os.path.join(raiz, f), dst).split('/'); k = r[0] if len(r) > 1 else 'sueltos'; g[k] = g.get(k, 0) + os.path.getsize(os.path.join(raiz, f))
    print(f'nivel {nivel}: {total / 1e6:.1f} MB -> {sum(g.values()) / 1e6:.1f} MB  (' + ', '.join(f'{k} {v / 1e6:.1f}' for k, v in sorted(g.items(), key=lambda q: -q[1]) if v > 5e4) + ')')
if __name__ == '__main__': main()

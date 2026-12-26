#!/usr/bin/env python3
"""Arma una copia liviana de datos/ para poder mandar el juego por chat. NUNCA toca los originales: lee de una carpeta y escribe en otra.
El juego lee la copia sin cambiar una linea de codigo: mismos nombres, mismos formatos.
Uso: compactar.py <datos> <salida> [--nivel 1|2|3]      (3 = lo mas chico; empaquetar.sh sube de nivel solo si no entra)
Que hace con cada cosa:
  modelos/*.imp        redondea posiciones a menos de un milimetro y normales a 0,1 grados, y saca el nivel de detalle intermedio
  planetas/*_h.bin     relieve a la mitad de resolucion, con las alturas redondeadas a 8 m (el detalle fino lo inventa el juego igual)
  imagenes             misma medida en pixeles, mas comprimidas: a cada archivo se le da un tope de peso y se usa la mejor calidad que entra
  texturas/calcos.png  letreros a 2048 px y 256 colores
Modelos y relieve se comprimen con LZMA, que el juego sabe leer (src/core/lzma.cpp): un cuarto menos que con zlib. Los modelos quedan en la version 2 del formato: numeros
enteros en vez de decimales y un solo flujo por clase de dato para todo el paquete (ver 'modelo' aca y MeshLib::parse en el juego). Todo lo demas va igual."""
import io, json, lzma, os, shutil, struct, sys, zlib
from multiprocessing import Pool
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
# rd, rd2: divisor del relieve (Tierra, Luna y Marte; Mercurio y Venus) | rp: paso de altura en m | topes en kB: color de planetas, materiales (color, normales, mascara), desgaste | k: calcos en px | cerca: hasta cuantos vertices se deja un solo nivel | lejos: desde cuantos se saca el nivel fino
NIVEL = {1: dict(rd=2, rd2=2, rp=8, color=270, mat=(60, 112, 30), des=380, k=2048, cerca=4000, lejos=1 << 30), 2: dict(rd=2, rd2=4, rp=8, color=230, mat=(48, 90, 24), des=300, k=2048, cerca=9000, lejos=1 << 30), 3: dict(rd=4, rd2=4, rp=8, color=150, mat=(30, 52, 16), des=160, k=1024, cerca=12000, lejos=30000)}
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
def modelo(a):
    src, dst, N, calcos = a; b = open(src, 'rb').read(); assert b[:4] == b'IGMP', src; ver, jl, jc = struct.unpack_from('<III', b, 4); J = json.loads(zlib.decompress(b[16:16 + jc])); p = 16 + jc; sal = [[] for _ in range(7)]; dec = np.array([m in calcos for m in J['materiales']] + [False] * 256)
    for m in J['mallas']:
        F = []
        for l in m['lod']:
            r = []
            for _ in range(2): c, = struct.unpack_from('<I', b, p); r.append(b[p + 4:p + 4 + c]); p += 4 + c
            F.append((l, r))
        n = len(F); v0 = F[0][0]['v']; f = n - 2 if n > 2 and F[-1][0]['v'] < .05 * F[-2][0]['v'] else n - 1; m['lod'] = []   # si el nivel lejano es demasiado tosco (las torres de luz pierden los reflectores) queda el del medio
        q = list(range(n)) if n > 3 else [0] if v0 < N['cerca'] or n == 1 else [f] if v0 > N['lejos'] else [0, f]   # cuatro niveles: plantas y rocas, que se dibujan de a miles y necesitan los livianos
        for k in q:
            l, (vb, ib) = F[k]; V = abrir(vb, l['v'], 36).reshape(-1).view(VERT).copy(); I = abrir(ib, l['i'], 4).reshape(-1).view('<u4').copy(); ex = [V]; ix = [I]
            if k and dec.any():   # los letreros que el nivel lejano perdio se traen del nivel fino: si no, desaparecen al alejarse
                W = abrir(F[0][1][0], v0, 36).reshape(-1).view(VERT); T = abrir(F[0][1][1], F[0][0]['i'], 4).reshape(-1).view('<u4').reshape(-1, 3); s = dec[W['m'][T[:, 0]]]
                if s.any() and not dec[V['m']].any(): u, inv = np.unique(T[s], return_inverse=True); ex.append(W[u]); ix.append((inv + len(V)).astype('<u4').reshape(-1))
            V = np.concatenate(ex); I = np.concatenate(ix); tam = max(float(np.ptp(V['p'], axis=0).max()) if len(V) else 1, 1e-3); paso = 2.0 ** np.clip(np.round(np.log2(tam / (8192 if k else 32768))), -18, -8 if k else -10); V['p'] = np.round(V['p'].astype('f8') / paso) * paso
            uu = np.where(dec[V['m']], 2.0 ** -16, 2.0 ** -11)[:, None]; V['uv'] = np.round(V['uv'].astype('f8') / uu) * uu
            for c, e in (('n', 256. if k else 32.), ('t', 512. if k else 256.)): V[c] = np.clip(np.round(V[c] / e) * e, -32767, 32767)
            for c in (0, 1): V['c'][:, c] = np.minimum(255, np.round(V['c'][:, c] / 8.5) * 8.5)
            V['p'][V['p'] == 0] = 0; V['uv'][V['uv'] == 0] = 0   # sin ceros negativos
            if k: V2, I2 = reordenar(V, I); V, I = (V2, I2) if sum(peso(x.view('u1').reshape(-1, s)) for x, s in ((V2, 36), (I2, 4))) < sum(peso(x.view('u1').reshape(-1, s)) for x, s in ((V, 36), (I, 4))) else (V, I)
            uu = np.where(dec[V['m']], 2.0 ** -16, 2.0 ** -11)[:, None]; pn, pt = (256, 512) if k else (32, 256); h = np.maximum.accumulate(np.concatenate([[-1], I.astype('i8')]))[:-1] + 1; col = V['c'].astype('i8'); col[:, :2] = np.round(col[:, :2] / 8.5); assert not V['q'].any()
            K = [planos(x) for x in (np.round(V['p'].astype('f8') / paso), np.round(V['n'] / pn), np.round(V['t'] / pt), np.round(V['uv'].astype('f8') / uu), col, np.stack([V['m'], V['z'], V['f']], 1))]; hi = h - I.astype('i8'); hi = (hi << 1) ^ (hi >> 63); ni = max(1, (int(hi.max()).bit_length() + 7) // 8) if len(I) else 1
            for q_, (_, b_) in zip(sal, K): q_.append(b_)
            sal[6].append(b''.join((hi >> 8 * j & 255).astype('u1').tobytes() for j in range(ni))); m['lod'].append(dict(l, v=len(V), i=len(I), k=[int(np.log2(paso)), pn, pt] + [n_ for n_, _ in K] + [ni]))   # indice = el mas alto usado hasta ahora + 1 - lo guardado
    J['calco'] = [int(m in calcos) for m in J['materiales']]; js = json.dumps(J, separators=(',', ':')).encode(); c = z(js); b = b'IGMP' + struct.pack('<III', 2, len(js), len(c)) + c
    for q_ in sal: d = b''.join(q_); c = z(d); b += struct.pack('<II', len(d), len(c)) + c
    open(dst, 'wb').write(b); return dst

# ---------- Relieve ----------
def direccion(f, s, t):   # igual que Terrain::dirOf
    u = np.ones_like(s); d = [(u, -t, -s), (-u, -t, s), (s, u, t), (s, -u, -t), (s, -t, u), (-s, -t, -u)][f]; return np.stack(d, -1)
def cara(d):   # inversa de la anterior
    a = np.abs(d); e = a.argmax(-1); M = np.take_along_axis(d, e[..., None], -1)[..., 0]; f = e * 2 + (M < 0); d = d / np.abs(M)[..., None]; x, y, w = d[..., 0], d[..., 1], d[..., 2]
    s = np.choose(f, [-w, w, x, x, x, -x]); t = np.choose(f, [-y, -y, w, -w, -y, -y]); return f, s, t
def relieve(a):
    src, dst, N = a; b = open(src, 'rb').read(); assert b[:4] == b'IGHT', src; m, bo, lo, st = struct.unpack_from('<iiff', b, 4); p = 20; n = m - 2 * bo; k = N['rd2'] if os.path.basename(src)[:3] in ('mer', 'ven') else N['rd']; H = []
    for _ in range(6):
        c, = struct.unpack_from('<I', b, p); t = np.frombuffer(zlib.decompress(b[p + 4:p + 4 + c]), 'u1').reshape(2, m, m); p += 4 + c; v = t[0].astype('u2') | (t[1].astype('u2') << 8); r = (v >> 1) ^ (0 - (v & 1)).astype('u2')
        # deshace la prediccion: fila 0 acumulada; columna 0 acumulada; lo demas es la suma en dos direcciones
        H.append(np.cumsum(np.cumsum(r, axis=0, dtype='u2'), axis=1, dtype='u2')[bo:-bo, bo:-bo].astype('f4'))
    g = n // k; R = np.stack([h.reshape(g, k, g, k).mean((1, 3)) for h in H])
    if os.path.basename(src).startswith('tierra'): z0 = (-60 - lo) / st; hondo = R < z0; R = np.where(hondo, z0 - np.round((z0 - R) * st / 200) * 200 / st, R)   # el fondo del mar no se ve: escalones de 200 m
    M = g + 2 * bo; q = (np.arange(M) - bo + .5) / g * 2 - 1; S, T = np.meshgrid(q, q); fuera = (np.abs(S) > 1) | (np.abs(T) > 1); paso = max(st, float(N['rp'])); sal = b'IGHT' + struct.pack('<iiff', M, bo, lo, paso)
    for f in range(6):   # el borde de cada cara se toma de las caras vecinas
        E = np.zeros((M, M), 'f4'); E[bo:-bo, bo:-bo] = R[f]; F, s, t = cara(direccion(f, S[fuera], T[fuera])); x, y = np.clip((s + 1) * .5 * g - .5, 0, g - 1.001), np.clip((t + 1) * .5 * g - .5, 0, g - 1.001); i, j = x.astype(int), y.astype(int); u, w = x - i, y - j
        E[fuera] = (R[F, j, i] * (1 - u) + R[F, j, i + 1] * u) * (1 - w) + (R[F, j + 1, i] * (1 - u) + R[F, j + 1, i + 1] * u) * w; h = np.clip(np.round(E * st / paso), 0, 65535).astype('u2'); pr = np.zeros_like(h); pr[0, 1:] = h[0, :-1]; pr[1:, 0] = h[:-1, 0]; pr[1:, 1:] = h[1:, :-1] + h[:-1, 1:] - h[:-1, :-1]
        r = (h - pr).astype('u2'); v = ((r << 1) ^ (0 - (r >> 15)).astype('u2')).astype('u2'); c = z((v & 255).astype('u1').tobytes() + (v >> 8).astype('u1').tobytes()); sal += struct.pack('<I', len(c)) + c
    open(dst, 'wb').write(sal); return dst

# ---------- Imagenes ----------
TABLAS = {}
def jpg(im, q, sub):   # como 'quality', pero el promedio de cada bloque se guarda fino: cuesta poco y evita que cambie el tono y que aparezcan manchas de color en lo liso
    if q not in TABLAS: f = io.BytesIO(); Image.new('RGB', (16, 16)).save(f, 'JPEG', quality=q); t = Image.open(f).quantization; TABLAS[q] = [[min(v, (10, 5)[k] if i == 0 else 12 if k and i in (1, 2, 8) else 255) for i, v in enumerate(t[k])] for k in (0, 1)]
    f = io.BytesIO(); im.save(f, 'JPEG', qtables=TABLAS[q], optimize=True, progressive=True, subsampling=sub); return f.getvalue()
def imagen(a):   # la mejor calidad que entra en el tope; las que ya son chicas quedan casi iguales
    src, dst, kb, sub = a; im = Image.open(src).convert('RGB'); d = open(src, 'rb').read(); a, b, r = 8, 88, None
    if len(d) > kb * 1000:
        while a <= b: q = (a + b) // 2; e = jpg(im, q, sub); r, a, b = (e, q + 1, b) if len(e) <= kb * 1000 else (r, a, q - 1)
        d = r if r else jpg(im, 8, 2)
    else: e = jpg(im, 80, sub); d = e if len(e) < len(d) * .9 else d
    open(dst, 'wb').write(d); return dst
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
            if r.startswith('modelos/') and f.endswith('.imp'): T.append((modelo, (s, d, N, cal)))
            elif r.startswith('planetas/') and f.endswith('_h.bin'): T.append((relieve, (s, d, N)))
            elif r in ('planetas/tierra_nubes.jpg', 'planetas/tierra_luces.jpg'): shutil.copyfile(s, d)   # en gris y ya a su medida
            elif r.startswith('planetas/') and f.endswith('.jpg'): T.append((imagen, (s, d, N['color'], 2)))
            elif r.startswith('texturas/mat/') and f.endswith('.jpg'): t = 'cnm'.index(f[-5]); T.append((imagen, (s, d, N['mat'][t], 0 if t == 1 else 2)))
            elif r.startswith('texturas/desgaste') and f.endswith('.jpg'): T.append((imagen, (s, d, N['des'], 0)))
            elif r == 'texturas/calcos.png': T.append((calcos, (s, d, N)))
            else: shutil.copyfile(s, d)
    T.sort(key=lambda t: -os.path.getsize(t[1][0]))
    with Pool(int(os.environ.get('HILOS', 2))) as P:
        for r in [P.apply_async(f, (a,)) for f, a in T]: r.get()
    g = {}
    for raiz, _, fs in os.walk(dst):
        for f in fs: r = os.path.relpath(os.path.join(raiz, f), dst).split('/'); k = r[0] if len(r) > 1 else 'sueltos'; g[k] = g.get(k, 0) + os.path.getsize(os.path.join(raiz, f))
    print(f'nivel {nivel}: {total / 1e6:.1f} MB -> {sum(g.values()) / 1e6:.1f} MB  (' + ', '.join(f'{k} {v / 1e6:.1f}' for k, v in sorted(g.items(), key=lambda q: -q[1]) if v > 5e4) + ')')
if __name__ == '__main__': main()

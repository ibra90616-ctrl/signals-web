#!/usr/bin/env python3
"""Diseños para tubos, tanques, narices y aletas: mascaras de 2 colores guardadas como campo de distancia (bordes nitidos a cualquier escala).
Cada diseño: PNG 512x512, R = color 2, G = color 3 (0.5 = borde, el valor crece hacia adentro). u da una vuelta al cilindro, v=0 abajo.
modo: est = se estira a todo el largo; rep = se repite cada 'per' circunferencias; base / tope = anclado abajo / arriba con alto 'per' circunferencias.
Tambien genera las texturas de desgaste (desgaste_a/b.jpg). Uso: disenos.py [hoja.jpg]"""
import os, sys, math, json, random
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont
AQ = os.path.dirname(os.path.abspath(__file__)); DAT = os.path.join(AQ, "..", "..", "datos"); G = 1536; S = 512; SPR = 30.0
Y, X = np.meshgrid(1 - (np.arange(G) + .5) / G, (np.arange(G) + .5) / G, indexing="ij")  # Y=0 abajo
def F(n, t): return ImageFont.truetype(f"{AQ}/fuentes/{n}.ttf", int(t))
def espectro(beta, sem, lo=1, hi=1e9, N=G):
    r = np.random.default_rng(sem); f = np.fft.fft2(r.standard_normal((N, N))); k = np.hypot(np.fft.fftfreq(N)[:, None], np.fft.fftfreq(N)[None]) * N; k[0, 0] = 1
    a = np.fft.ifft2(f * k ** (-beta / 2) * ((k >= lo) & (k <= hi))).real; return (a - a.mean()) / a.std()
def poli(P, rep=1):
    """Poligono en coordenadas (u, v); se dibuja tambien corrido una vuelta para cerrar la costura."""
    im = Image.new("L", (G, G), 0); d = ImageDraw.Draw(im)
    for k in range(rep):
        for w in (-1, 0, 1): d.polygon([(((x + k) / rep + w) * G, (1 - y) * G) for x, y in P], fill=1)
    return np.asarray(im).astype(bool)
def circ(cx, cy, r, asp=1.0):
    dx = np.abs(X - cx); dx = np.minimum(dx, 1 - dx); return np.hypot(dx, (Y - cy) * asp) < r
def estr(cx, cy, R, r=None, n=5, f=math.pi / 2, asp=1.0): r = r or R * .42; return poli([(cx + (R if i % 2 == 0 else r) * math.cos(f + i * math.pi / n), cy + (R if i % 2 == 0 else r) * math.sin(f + i * math.pi / n) / asp) for i in range(2 * n)])
def texto_v(t, fuente, ancho, cx=.25):
    """Texto vertical (se lee de abajo hacia arriba)."""
    f = F(fuente, 900); b = f.getbbox(t); im = Image.new("L", (b[2] - b[0] + 20, b[3] - b[1] + 20), 0); ImageDraw.Draw(im).text((10 - b[0], 10 - b[1]), t, font=f, fill=255); im = im.rotate(90, expand=True).resize((int(ancho * G), int(G * .84)), Image.LANCZOS); o = Image.new("L", (G, G), 0)
    for c in (cx, cx + .5): o.paste(im, (int((c - ancho / 2) * G), int(G * .08)))
    return np.asarray(o) > 127
Z = np.zeros((G, G), bool)
def fr(a, b): return (Y >= a) & (Y < b)
def lista():
    D = []
    def A(id, es, en, modo, per, c2, c3=None, rep=0): D.append((dict(id=id, n=[es, en], modo=modo, per=per), c2, Z if c3 is None else c3))
    A("liso", "Liso", "Plain", "est", 1, Z)
    A("franja", "Franja central", "Center band", "est", 1, fr(.40, .60), fr(.36, .385) | fr(.615, .64))
    A("franjas_dos", "Dos franjas", "Two bands", "est", 1, fr(.14, .27) | fr(.73, .86), fr(.29, .305) | fr(.695, .71))
    A("franjas_cinco", "Franjas en escala", "Stepped bands", "est", 1, fr(.08, .24) | fr(.30, .41) | fr(.47, .545) | fr(.605, .65) | fr(.71, .735))
    A("base_oscura", "Base oscura", "Dark base", "est", 1, fr(0, .3), fr(.3, .325) | fr(.35, .36))
    A("tope", "Punta de color", "Color tip", "est", 1, fr(.68, 1.01), fr(.64, .665))
    A("mitades", "Mitad y mitad", "Half and half", "est", 1, X < .5, ((X > .485) & (X < .5)) | (X > .985))
    A("ajedrez", "Ajedrez", "Checkers", "rep", .25, ((X * 8).astype(int) + (Y * 2).astype(int)) % 2 == 0)
    A("ajedrez_chico", "Ajedrez de carrera", "Race checkers", "est", 1, fr(.42, .62) & (((X * 16).astype(int) + (Y * 30).astype(int)) % 2 == 0), fr(.395, .412) | fr(.628, .645))
    A("rollo", "Cuadros de seguimiento", "Roll pattern", "est", 1, ((X * 4).astype(int) % 2 == 0) & fr(.5, .97) | ((X * 4).astype(int) % 2 == 1) & fr(.03, .5))
    A("rollo_clasico", "Clásico lunar", "Moon classic", "est", 1, fr(.0, .10) | fr(.86, .96) | (((X * 4).astype(int) % 2 == 0) & fr(.10, .46)) | (((X * 4).astype(int) % 2 == 1) & fr(.62, .86)))
    A("espiral", "Espiral", "Spiral", "rep", 1, ((X * 1 + Y) % 1) < .36, (((X + Y) % 1) > .42) & (((X + Y) % 1) < .48))
    A("espiral_fina", "Bastón de caramelo", "Candy cane", "rep", .5, ((X * 2 + Y) % 1) < .5)
    A("verticales", "Rayas verticales", "Vertical stripes", "est", 1, ((X * 6) % 1) < .42)
    A("carrera", "Franjas de carrera", "Racing stripes", "est", 1, ((X > .185) & (X < .235)) | ((X > .265) & (X < .315)) | ((X > .685) & (X < .735)) | ((X > .765) & (X < .815)), ((X > .165) & (X < .176)) | ((X > .324) & (X < .335)) | ((X > .665) & (X < .676)) | ((X > .824) & (X < .835)))
    t = np.abs(((X * 2) % 1) - .5) * 2; A("galones", "Galones", "Chevrons", "rep", .5, ((Y * 1 + t * .5) % .5) < .2, None)
    A("galon_unico", "Punta de flecha", "Arrowhead", "est", 1, (Y - .30 * (1 - t) > .30) & (Y - .30 * (1 - t) < .46), (Y - .30 * (1 - t) > .50) & (Y - .30 * (1 - t) < .53))
    z = np.abs(((X * 5) % 1) - .5) * 2; A("rayo", "Rayo", "Lightning", "rep", .5, np.abs(Y - .5 - (z - .5) * .5) < .12, (np.abs(Y - .5 - (z - .5) * .5) < .19) & (np.abs(Y - .5 - (z - .5) * .5) > .15))
    r = random.Random(4); a = np.zeros((G, G), bool); b = a.copy()
    for k in range(9):
        u = (k + .5) / 9; h = r.uniform(.55, .97); w = .075; L = [(u - w * (1 - (q / 14) ** 1.4) * (1 + .25 * math.sin(q * .8 + k)) + .035 * math.sin(q * .55 + k * 2), h * q / 14) for q in range(15)]; R_ = [(u + w * (1 - (q / 14) ** 1.4) + .035 * math.sin(q * .55 + k * 2), h * q / 14) for q in range(15)]
        a |= poli([(u - w, -.05)] + L + R_[::-1] + [(u + w, -.05)]); L2 = [(u + (x - u) * .52, y * .6) for x, y in L]; R2 = [(u + (x - u) * .52, y * .6) for x, y in R_]; b |= poli([(u - w * .5, -.05)] + L2 + R2[::-1] + [(u + w * .5, -.05)])
    A("llamas", "Llamas", "Flames", "base", .55, (a | fr(0, .10)) & ~b, b)
    A("dientes", "Dientes", "Teeth", "rep", .5, Y < .30 + .32 * (1 - np.abs(((X * 7) % 1) - .5) * 2), None)
    boca = Z.copy(); di = Z.copy(); 
    for c in (.25, .75):
        dx = (X - c + .5) % 1 - .5; m = (np.abs(dx) < .21) & (Y > .30 + dx * dx * 2.2) & (Y < .46 + dx * dx * 3.4); boca |= m; dt = np.abs((dx * 26) % 1 - .5) * 2; di |= m & ((Y < .30 + dx * dx * 2.2 + .055 * dt) | (Y > .46 + dx * dx * 3.4 - .065 * dt)); ox = np.minimum(np.abs(dx - .10), np.abs(dx + .10)); boca |= np.hypot(ox, (Y - .68) * .9) < .042
    A("tiburon", "Tiburón", "Shark", "est", 1, boca & ~di, di)
    r = random.Random(9); a = Z.copy(); b = Z.copy(); P = []
    for _ in range(400):
        x, y, q = r.random(), r.uniform(.03, .97), r.choice([.055, .038, .026, .018])
        if all(min(abs(x - c[0]), 1 - abs(x - c[0])) + abs(y - c[1]) > (q + c[2]) * 1.35 for c in P) and len(P) < 60: P.append((x, y, q)); e = estr(x, y, q, f=r.random() * 6); a, b = (a | e, b) if len(P) % 4 else (a, b | e)
    A("estrellas", "Estrellas", "Stars", "rep", 1, a, b); A("estrella_grande", "Estrella grande", "Big star", "est", 1, estr(.25, .5, .16, asp=1) | estr(.75, .5, .16), (circ(.25, .5, .205) & ~circ(.25, .5, .188)) | (circ(.75, .5, .205) & ~circ(.75, .5, .188)))
    A("diana", "Diana", "Roundel", "est", 1, (circ(.25, .5, .19) & ~circ(.25, .5, .12)) | (circ(.75, .5, .19) & ~circ(.75, .5, .12)), circ(.25, .5, .065) | circ(.75, .5, .065))
    n = espectro(3.2, 21, 3, 26); A("camuflaje", "Camuflaje", "Camouflage", "rep", 1, n > .55, n < -.62); n = espectro(3.0, 23, 5, 40); A("vaca", "Manchas", "Cow spots", "rep", 1, n > .55)
    q = np.round(espectro(2.4, 25, 2, 14, 48) * 2) / 2; q = np.kron(q, np.ones((G // 48, G // 48))); A("digital", "Camuflaje digital", "Digital camo", "rep", 1, q > .6, q < -.8)
    qx, qy = 16, 14 * 1; best = np.full((G, G), 1e9); sg = best.copy(); idc = np.zeros((G, G), int)
    for j in range(-1, 17):
        for i in range(-1, 18): cx, cy = (i + .5 * (j % 2)) / 16, j / 16 * 1.0; d = np.hypot(X - cx, (Y - cy) * .866); m = d < best; sg = np.where(m, best, np.minimum(sg, d)); idc = np.where(m, (j % 16) * 16 + i % 16, idc); best = np.where(m, d, best)
    hx = (sg - best) > .006; rn = np.random.default_rng(3).random(256)[idc]; yc = (idc // 16) / 16; A("hexagonos", "Hexágonos", "Hexagons", "est", 1, hx & (rn > yc * 1.15), hx & (rn > .86) & (yc > .25)); A("panal", "Panal", "Honeycomb", "rep", .866, ~hx)
    px = np.random.default_rng(6).random((28, 24)); px = np.kron(px, np.ones((G // 28 + 1, G // 24)))[:G, :G]; yy = np.floor(Y * 28) / 28; A("pixeles", "Píxeles", "Pixels", "est", 1, px > yy * 1.25 - .02, (px < .06) & (yy > .35))
    A("ondas", "Olas", "Waves", "est", 1, Y < .34 + .05 * np.sin(X * math.tau * 4) + .02 * np.sin(X * math.tau * 9 + 1), np.abs(Y - .43 - .05 * np.sin(X * math.tau * 4 + .6)) < .016); A("ondas_rep", "Marea", "Tide", "rep", .33, ((Y + .09 * np.sin(X * math.tau * 5)) % 1) < .45)
    A("diagonal", "Corte diagonal", "Diagonal cut", "est", 1, Y < .28 + .44 * (np.abs(X - .5) * 2), np.abs(Y - .34 - .44 * (np.abs(X - .5) * 2)) < .014)
    s = Y + .16 * np.cos(X * math.tau); A("retro", "Retro setentoso", "Seventies", "est", 1, ((s > .40) & (s < .47)) | ((s > .58) & (s < .65)), (s > .49) & (s < .56)); A("arcoiris", "Bandas curvas", "Curved bands", "est", 1, ((s * 9) % 2 < 1) & (s > .28) & (s < .74))
    A("flechas", "Flechas", "Arrows", "rep", .5, poli([(.12, .15), (.38, .15), (.38, .48), (.5, .48), (.25, .9), (0, .48), (.12, .48)], 4)); 
    tr = ((X * 8 + Y * 4) % 1) + ((X * 8 - Y * 4) % 1); k = ((np.floor(X * 8 + Y * 4) * 7 + np.floor(X * 8 - Y * 4) * 13 + (tr > 1) * 5) % 8).astype(int) % 5; A("facetas", "Facetas", "Facets", "rep", .5, (k == 0) | (k == 2), k == 3)
    n = espectro(3.6, 31, 2, 12); A("topografico", "Curvas de nivel", "Contour lines", "rep", 1, np.abs((n * 2.6) % 1 - .5) < .07)
    r = random.Random(12); a = Z.copy(); b = Z.copy()
    for i in range(150): e = circ(r.random(), r.random(), abs(r.gauss(0, .016)) + .004); a, b = (a | e, b) if i % 3 else (a, b | e)
    for i in range(7):
        cx, cy = r.random(), r.uniform(.12, .88); e = circ(cx, cy, r.uniform(.03, .06))
        for _ in range(14): t_ = r.random() * math.tau; q = r.uniform(.05, .11); e |= circ(cx + q * math.cos(t_), cy + q * math.sin(t_), r.uniform(.004, .014))
        a, b = (a | e, b) if i % 2 else (a, b | e)
    A("salpicado", "Salpicado", "Splatter", "rep", 1, a & ~b, b)
    A("peligro", "Rayas de peligro", "Hazard band", "est", 1, fr(.06, .20) & (((X * 14 + Y * 4) % 1) < .5), fr(.045, .06) | fr(.20, .215)); A("peligro_total", "Peligro total", "Full hazard", "rep", .5, ((X * 6 + Y * 3) % 1) < .5)
    dr = np.abs(((X * 6) % 1) - .5) + np.abs(((Y * 3) % 1) - .5); A("rombos", "Rombos", "Argyle", "rep", .5, dr < .36, np.abs(dr - .5) < .02)
    lx, ly = (X * 10) % 1 - .5, (Y * 10) % 1 - .5; l2, l3 = (X * 10 + .5) % 1 - .5, (Y * 10 + .5) % 1 - .5; A("lunares", "Lunares", "Polka dots", "rep", 1, (np.hypot(lx, ly) < .24) | (np.hypot(l2, l3) < .24))
    n = espectro(3.4, 41, 2, 10); A("cebra", "Cebra", "Zebra", "rep", 1, ((Y * 9 + n * .55 + np.abs(((X * 2) % 1) - .5) * 1.4) % 1) < .46)
    j = np.floor(Y * 12); ex = (X * 12 + .5 * (j % 2)) % 1 - .5; ey = (Y * 12) % 1; A("escamas", "Escamas", "Scales", "rep", 1, np.abs(np.hypot(ex, ey) - .52) < .05, None)
    n = espectro(3.0, 51, 2) ; m = espectro(2.6, 52, 3); r = random.Random(3); a = n * .8 + m * .5 > .55; b = Z.copy()
    for _ in range(170): b |= circ(r.random(), r.random(), r.choice([.0035, .005, .009]))
    A("galaxia", "Galaxia", "Galaxy", "rep", 1, a & ~b, b)
    A("circuitos", "Circuitos", "Circuits", "rep", 1, *_circuito())
    for id, t, fu in (("letras_marte", "MARTE", "russo-one"), ("letras_luna", "A LA LUNA", "russo-one"), ("letras_patio", "DEL PATIO", "alfa-slab-one"), ("letras_7", "VUELO 7", "saira-stencil-one"), ("letras_uno", "UNO", "black-ops-one")): A(id, "Letras: " + t.title(), "Lettering: " + t.title(), "est", 1, texto_v(t, fu, .17 if len(t) > 4 else .24))
    A("remiendos", "Remiendos", "Patchwork", "rep", 1, *_remiendos())
    A("parches_viejos", "Paneles cambiados", "Swapped panels", "rep", 1, *_paneles())
    return D
def _circuito():
    r = random.Random(7); im = Image.new("L", (G, G), 0); d = ImageDraw.Draw(im); g = G / 32; b = Image.new("L", (G, G), 0); e = ImageDraw.Draw(b)
    for _ in range(46):
        x, y = r.randrange(32), r.randrange(32); P = [(x, y)]
        for _ in range(r.randint(2, 4)): dx, dy = r.choice([(1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, 1)]); l = r.randint(2, 6); x += dx * l; y += dy * l; P.append((x, y))
        for wx in (-1, 0, 1):
            for wy in (-1, 0, 1):
                Q = [((u + wx * 32) * g, (v + wy * 32) * g) for u, v in P]; d.line(Q, fill=1, width=int(g * .24), joint="curve")
                for u, v in (Q[0], Q[-1]): e.ellipse([u - g * .34, v - g * .34, u + g * .34, v + g * .34], fill=1)
    return np.asarray(im).astype(bool) & ~np.asarray(b).astype(bool), np.asarray(b).astype(bool)
def _remiendos():
    r = random.Random(17); a, b = Z.copy(), Z.copy()
    for i in range(16):
        cx, cy, w, h, t = r.random(), r.random(), r.uniform(.05, .13), r.uniform(.04, .10), r.uniform(-.2, .2); e = Z.copy(); c, s = math.cos(t), math.sin(t)
        for wx in (-1, 0, 1):
            for wy in (-1, 0, 1): u, v = X - cx - wx, Y - cy - wy; e |= (np.abs(u * c + v * s) < w / 2) & (np.abs(v * c - u * s) < h / 2)
        a, b = (a | e, b & ~e) if i % 3 else (a & ~e, b | e)
    return a, b
def _paneles():
    t = np.random.default_rng(19).random((8, 8)); j, i = np.floor(Y * 8).astype(int) % 8, (np.floor(X * 8 + .5 * (np.floor(Y * 8) % 2)).astype(int)) % 8; q = t[j, i]; m = (np.abs(((X * 8 + .5 * (np.floor(Y * 8) % 2)) % 1) - .5) < .485) & (np.abs(((Y * 8) % 1) - .5) < .485); return (q > .82) & m, (q < .10) & m
def campo(m, modo):
    """Mascara -> campo de distancia de 8 bits (cierra en u; en v solo si se repite)."""
    if not m.any(): return np.zeros((S, S), np.uint8)
    p = int(SPR * 1.5); q = np.pad(m, ((0, 0), (p, p)), mode="wrap"); q = np.pad(q, ((p, p), (0, 0)), mode="wrap" if modo == "rep" else "edge"); d = ndi.distance_transform_edt(q) - ndi.distance_transform_edt(~q); d = d[p:-p, p:-p]; d = np.clip(.5 + d / (2 * SPR), 0, 1); k = G // S; return np.rint(d.reshape(S, k, S, k).mean((1, 3)) * 255).astype(np.uint8)
def desgaste():
    """a: R rayones, G mugre, B saltado (umbral). b: R chorreado, G manchas grandes, B polvo/grano."""
    N = 1024; im = Image.new("L", (N * 2, N * 2), 0); d = ImageDraw.Draw(im); r = random.Random(1)
    for i in range(520):
        x, y = r.uniform(0, 2 * N), r.uniform(0, 2 * N); a = r.gauss(1.57, .9) if i % 3 else r.uniform(0, 3.14); l = abs(r.gauss(0, 190)) + 20; v = r.randint(50, 255); w = r.choice([1, 1, 1, 2, 2, 3]); c = r.uniform(-.25, .25); P = [(x + math.cos(a + c * t / 6) * l * t / 6, y + math.sin(a + c * t / 6) * l * t / 6) for t in range(7)]
        for wx in (-2 * N, 0, 2 * N):
            for wy in (-2 * N, 0, 2 * N): d.line([(u + wx, q + wy) for u, q in P], fill=v, width=w)
    ray = np.asarray(im.resize((N, N), Image.LANCZOS), np.float32) / 255; no = lambda q: (q - q.min()) / (q.max() - q.min()); e = lambda *a: espectro(*a, N=N)
    ray = np.clip(ray + np.clip(e(1.0, 61, 60) - 2.2, 0, 1) * .5, 0, 1); mug = np.clip(.5 + .19 * e(2.3, 62, 2) + .07 * e(1.0, 63, 40), 0, 1); sal = np.clip(.5 + .16 * e(1.9, 64, 5) + .11 * e(1.0, 65, 50), 0, 1)
    ran = np.random.default_rng(66); y = np.arange(N); cho = np.zeros((N, N), np.float32); x = np.arange(N)
    for _ in range(230):
        c, s, y0, L, f = ran.uniform(0, N), ran.uniform(1, 8), ran.uniform(0, N), ran.uniform(120, 850), ran.uniform(.2, .9); dx = np.abs(x - c); dx = np.minimum(dx, N - dx); t = ((y - y0) % N) / L; pr = np.where(t < 1, np.minimum(t * 14, 1) * (1 - t) ** 1.2, 0); q = np.exp(-(dx / s) ** 2); cho = 1 - (1 - cho) * (1 - f * pr[:, None] * q[None])
    cho = np.clip(cho * (.85 + .25 * e(1.4, 67, 12)), 0, 1); man = np.clip(.5 + .2 * e(3.0, 68, 1, 60), 0, 1); pol = np.clip(.5 + .17 * e(.6, 69, 30) + .1 * e(1.8, 70, 6), 0, 1)
    for n, c in (("a", (ray, mug, sal)), ("b", (cho, man, pol))): Image.fromarray(np.rint(np.stack(c, 2) * 255).astype(np.uint8)).save(f"{DAT}/texturas/desgaste_{n}.jpg", quality=90, subsampling=0)
if __name__ == "__main__":
    os.makedirs(DAT + "/texturas/disenos", exist_ok=True); D = lista(); J = []
    for i, (j, a, b) in enumerate(D): Image.fromarray(np.stack([campo(a, j["modo"]), campo(b, j["modo"]), np.zeros((S, S), np.uint8)], 2)).save(f"{DAT}/texturas/disenos/{j['id']}.png", optimize=True); J.append(j)
    with open(DAT + "/disenos.json", "w", encoding="utf8") as f: f.write("[\n" + ",\n".join(json.dumps(j, ensure_ascii=False) for j in J) + "\n]\n")
    desgaste(); print(len(D), "disenos,", sum(os.path.getsize(f"{DAT}/texturas/disenos/{j['id']}.png") for j in J) // 1024, "KB")
    if len(sys.argv) > 1:
        PAL = [((235, 232, 222), (190, 36, 28), (24, 24, 28)), ((238, 236, 228), (26, 28, 34), (214, 90, 26)), ((30, 66, 120), (240, 236, 226), (236, 180, 30)), ((222, 178, 60), (40, 40, 44), (180, 40, 30)), ((120, 134, 96), (70, 80, 56), (176, 164, 122)), ((30, 26, 52), (110, 50, 140), (240, 236, 250))]
        w, h, cols = 120, 330, 14; H = Image.new("RGB", (w * cols, (h + 22) * -(-len(D) // cols)), (120, 128, 138)); d = ImageDraw.Draw(H); da = np.asarray(Image.open(f"{DAT}/texturas/desgaste_a.jpg"), np.float32) / 255; db = np.asarray(Image.open(f"{DAT}/texturas/desgaste_b.jpg"), np.float32) / 255
        for i, (j, _, _) in enumerate(D):
            t = np.asarray(Image.open(f"{DAT}/texturas/disenos/{j['id']}.png"), np.float32)[..., :2] / 255; tw, th = 96, h - 10; yy, xx = np.meshgrid(1 - (np.arange(th) + .5) / th, (np.arange(tw) + .5) / tw * 2 - 1, indexing="ij"); an = np.arcsin(np.clip(xx, -1, 1)) / math.tau + .25; asp = th / (tw * math.pi); v = yy if j["modo"] == "est" else (yy * asp / j["per"]) % 1 if j["modo"] == "rep" else np.clip(yy * asp / j["per"], 0, .999) if j["modo"] == "base" else np.clip(1 - (1 - yy) * asp / j["per"], 0, .999)
            sm = lambda c: np.clip((ndi.map_coordinates(t[..., c], [(1 - v) * S - .5, (an % 1) * S - .5], order=1, mode="wrap") - .5) * 18 + .5, 0, 1)[..., None]; p = [np.array(c, np.float32) for c in PAL[4 if j["id"] in ("camuflaje", "digital") else 5 if j["id"] == "galaxia" else i % 4]]
            col = p[0] * (1 - sm(0)) + p[1] * sm(0); col = col * (1 - sm(1)) + p[2] * sm(1); U, V = ((an * 1100) % 1024).astype(int), (((1 - yy) * 1100 + i * 90) % 1024).astype(int); g = da[V, U]; q = db[V, U]; ch = np.clip((g[..., 2] - .70) / .03, 0, 1)[..., None]; col = col * (1 - ch) + np.array([128, 124, 112]) * ch; col = col * (1 - .55 * np.clip((g[..., 1] - .45) * 2.2, 0, 1) - .45 * q[..., 0])[..., None]; col = col * (1 - .35 * g[..., 0:1]) + 200 * .35 * g[..., 0:1]; lu = np.clip(.35 + .75 * np.sqrt(np.clip(1 - (xx + .35) ** 2, 0, 1)), 0, 1.05)[..., None]
            H.paste(Image.fromarray(np.clip(col * lu, 0, 255).astype(np.uint8)), (i % cols * w + 12, i // cols * (h + 22) + 20)); d.text((i % cols * w + 4, i // cols * (h + 22) + 3), j["id"], fill=(255, 255, 170), font=F("barlow", 13))
        H.save(sys.argv[1], quality=90)

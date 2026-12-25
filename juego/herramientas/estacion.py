#!/usr/bin/env python3
"""Arma datos/naves/iss.json: la estacion completa hecha con las piezas del catalogo (mismo formato que src/sim/craft.cpp).
Ejes de la nave en orbita: +Z hacia adelante, +Y hacia la Tierra, +X a estribor. Uso: python3 herramientas/estacion.py"""
import json, math, os
R_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAT = {p["id"]: p for p in json.load(open(os.path.join(R_, "datos/piezas.json"), encoding="utf8"))["piezas"]}
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1); G = math.pi / 180

# ---- cuaterniones (x, y, z, w), igual que el motor
def eje(v, a): s = math.sin(a / 2); return (v[0] * s, v[1] * s, v[2] * s, math.cos(a / 2))
def mul(*qs):
    a = qs[0]
    for b in qs[1:]: a = (a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1], a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0], a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3], a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2])
    return a
def inv(q): return (-q[0], -q[1], -q[2], q[3])
def rot(q, v): r = mul(q, (*v, 0), inv(q)); return r[:3]
def mas(*vs): return tuple(map(sum, zip(*vs)))
def por(v, k): return tuple(x * k for x in v)
def marco(x, y, z):
    """Cuaternion de la base (x, y, z)."""
    m = [[x[i], y[i], z[i]] for i in range(3)]; t = m[0][0] + m[1][1] + m[2][2]
    if t > 0: s = math.sqrt(t + 1) * 2; return ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, s / 4)
    i = max(range(3), key=lambda k: m[k][k]); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(1 + m[i][i] - m[j][j] - m[k][k]) * 2; q = [0, 0, 0, 0]; q[i] = s / 4; q[j] = (m[j][i] + m[i][j]) / s; q[k] = (m[k][i] + m[i][k]) / s; q[3] = (m[k][j] - m[j][k]) / s; return tuple(q)

class Pieza:
    def __init__(s, id, u, D, L, D2): s.id, s.u, s.D, s.L, s.D2, s.pos, s.rot, s.o = id, u, D, L, D2, (0, 0, 0), (0, 0, 0, 1), {"id": id, "u": u}
    def nudos(s):
        """[(posicion, giro, es_tapa)] como partNodes()."""
        x = CAT[s.id].get("x", {}); n = [((0, 0, 0), (0, 0, 0, 1), False), ((0, 0, s.L), (0, 0, 0, 1), True)]
        if x.get("seis"): c = [(s.L / 2, 90 * i, s.D / 2) for i in range(4)]
        else: kd, kl = s.D / CAT[s.id]["d"][2], s.L / CAT[s.id]["l"][2]; c = [(z * kl, a, r * kd) for z, a, r, _ in x.get("caras", [])]
        return n + [((r * math.cos(a * G), r * math.sin(a * G), z), mul(eje(Z, a * G), eje(Y, math.pi / 2)), True) for z, a, r in c]
    def en(s, p): return mas(s.pos, rot(s.rot, p))

N = []; USADOS = set()
def nueva(id, D=None, L=None, D2=None, color=None, vejez=.5, **c):
    d = CAT[id]; p = Pieza(id, len(N) + 1, D or d["d"][2], L or d["l"][2], D2 or (d.get("x", {}).get("d2", 0) * (D or d["d"][2]) / d["d"][2])); N.append(p)
    assert d["d"][0] - 1e-9 <= p.D <= d["d"][1] + 1e-9 and d["l"][0] - 1e-9 <= p.L <= d["l"][1] + 1e-9, (id, p.D, p.L)
    p.o["m"] = [p.D, p.L] + ([round(p.D2, 4)] if p.D2 else [])
    if c: p.o["c"] = c
    p.o["t"] = {"d": "liso", "c": color or ["ece9e0", "5a5e63", "b8b4a8"], "v": vejez}; return p
def unir(p, padre, pn=1, cn=0, giro=0):
    """Nudo contra nudo (AK::Stack). giro en grados."""
    n, q, tapa = padre.nudos()[pn]; t = giro * G; p.rot = mul(padre.rot, q, eje(Z, t))
    if (cn == 1) if tapa else (cn == 0): p.rot = mul(p.rot, eje(X, math.pi))
    p.pos = mas(padre.en(n), por(rot(p.rot, (0, 0, p.L if cn == 1 else 0)), -1)); p.o.update(p=padre.u, a=[1, pn, cn, 0, 0, t, .5]); USADOS.update({(padre.u, pn), (p.u, cn)}); return p
def pegar(p, padre, z, az, giro=0):
    """Contra la piel del padre (AK::Surface), para piezas laterales y cajas."""
    d = CAT[p.id]; r = mul(padre.rot, eje(Z, az * G)); R = padre.D / 2; p.pos = padre.en((R * math.cos(az * G), R * math.sin(az * G), z)); t = giro * G
    assert d.get("rad") in (1, 2); p.rot = mul(r, eje(X, t)) if d["rad"] == 1 else mul(r, eje(Y, math.pi / 2), eje(Z, t)); p.o.update(p=padre.u, a=[2, 1, 0, z, az * G, t, .5]); return p
def fijar(p, padre, pos, q, z, az):
    """Pieza de pila contra la piel del padre pero en una posicion y un giro exactos: resuelve el corrimiento 'd' y el giro propio 'g'."""
    r = mul(padre.rot, eje(Z, az * G)); R = padre.D / 2; s = mas(por(rot(r, X), max(p.D, p.D2) / 2), por(rot(r, (0, 0, .5 * p.L)), -1)); d = rot(inv(padre.rot), mas(pos, por(s, -1), por(padre.pos, -1)))
    p.o.update(p=padre.u, a=[2, 1, 0, z, az * G, 0, .5], d=[round(v, 9) for v in mas(d, (-R * math.cos(az * G), -R * math.sin(az * G), -z))], g=list(mul(inv(r), q))); p.pos, p.rot = pos, q; return p

# ---- eje principal, de popa a proa
A, B, C_ = ["ece9e0", "5a5e63", "b8b4a8"], ["dedacd", "6b6a62", "a49c88"], ["e6e6e2", "3f464d", "c2b48a"]
srv = nueva("est_servicio", color=B, vejez=.62, trip=3); srv.rot = eje(Z, -math.pi / 2); srv.o["g"] = list(srv.rot)
rem = unir(nueva("est_remolcador", color=C_), srv, 0, 1); unir(nueva("puerto_acople", 1.4, .35, color=A), rem, 0, 0)
crg = unir(nueva("est_carga", color=B, vejez=.66), srv, 1, 0, 180); ad1 = unir(nueva("est_adaptador"), crg, 1, 1)
n1 = unir(nueva("est_nodo", L=5.5, color=A, vejez=.58, trip=0), ad1, 0, 0, 90); lab = unir(nueva("est_laboratorio", color=A, vejez=.52, trip=2), n1)
n2 = unir(nueva("est_nodo", L=7.2, color=C_, trip=2), lab); ad2 = unir(nueva("est_adaptador"), n2); unir(nueva("puerto_acople", 1.4, .35), ad2)
EST, NAD, BAB, CEN = 2, 3, 4, 5   # nudos laterales de un nodo sin girar: estribor, la Tierra, babor, el cielo
# ---- alrededor de los nodos
ad3 = unir(nueva("est_adaptador"), n2, CEN); unir(nueva("puerto_acople", 1.4, .35), ad3); unir(nueva("puerto_acople_g", 2.3, .5, color=A), n2, NAD)
unir(nueva("est_laboratorio", 4.48, 6.87, color=C_, trip=0), n2, EST, 0, 0); jap = unir(nueva("est_lab_grande", color=A, trip=0), n2, BAB, 0, 90); unir(nueva("est_logistica", color=A), jap, 2)
unir(nueva("est_esclusa", color=C_), n1, EST); n3 = unir(nueva("est_nodo", color=A, trip=0), n1, BAB); unir(nueva("est_logistica", L=6.67, color=B, vejez=.6), n3, 4); unir(nueva("est_cupula", color=A, trip=0), n3, 5)
z1 = unir(nueva("viga_celosia", 3.2, 2.4, vejez=.6), n1, CEN); unir(nueva("giroscopio_cmg", 3.0, 1.4), z1)
# ---- segmento de popa: modulos hacia la Tierra
mlm = unir(nueva("est_carga", 4.25, 13.0, color=A, vejez=.4), srv, 3, 1); unir(nueva("puerto_acople", 1.4, .35), mlm, 0, 0); mrm = unir(nueva("habitat", 2.35, 6.0, color=B, trip=0), crg, 2); unir(nueva("puerto_acople", 1.4, .35), mrm)
# ---- viga transversal: el centro apoya sobre el laboratorio
c = lab.en((0, 0, lab.L / 2)); s0 = nueva("est_viga_centro", vejez=.55); fijar(s0, lab, mas(c, (-s0.L / 2, -5.2, 0)), marco(Z, (0, -1, 0), X), lab.L / 2, -90)
lados = []
for pn in (1, 0):   # estribor y babor
    v = unir(nueva("est_viga", vejez=.55), s0, pn, 0); j1 = unir(nueva("est_junta_solar", vejez=.55), v); e = unir(nueva("viga_celosia", 4.2, 3.5, vejez=.6), j1); j2 = unir(nueva("est_junta_solar", vejez=.5), e); lados.append((v, j1, j2))
    pegar(nueva("est_radiador", vejez=.5), v, v.L / 2, 180)
    for j in (j1, j2):
        for az in (90, -90): pegar(nueva("est_ala_solar", vejez=.55), j, j.L - 2.6, az)
        pegar(nueva("radiador_ala", 2.7, 3.2, vejez=.5), j, 6.52, 180)
v, w = lados[0][0], lados[1][0]
pegar(nueva("est_brazo", vejez=.5), v, 5.2, 0, 90); pegar(nueva("est_plataforma", vejez=.55), v, 10.6, 90); pegar(nueva("est_plataforma", vejez=.5), w, 10.6, 90); pegar(nueva("est_plataforma", vejez=.45), w, 3.4, -90)
# ---- mando: computadora, motores de actitud y paneles del modulo de servicio
pegar(nueva("computadora_vuelo", .5, .25), srv, 1.95, 20)
for a in (45, 135, 225, 315): pegar(nueva("rcs_cuadruple", .6, .6), srv, 1.95, a)
for a in (90, 270): pegar(nueva("panel_ala", 2.5, 3.0, vejez=.6), srv, 4.15, a)

if __name__ == "__main__":
    j = {"version": 1, "nombre": "Estación Espacial Internacional", "nombre_en": "International Space Station", "nota": "Ocho alas solares, catorce módulos y seis puertos libres. La armaron entre muchos, durante años, y todavía le agregan cosas.", "nota_en": "Eight solar wings, fourteen modules and six free ports. Many hands built it over the years, and it is still growing.", "autor": "", "sig": len(N) + 1, "sim": 1, "piezas": []}
    for p in N: o = p.o; j["piezas"].append({k: o[k] for k in ("id", "u", "p", "a", "d", "g", "m", "c", "t") if k in o})
    f = os.path.join(R_, "datos/naves/iss.json"); os.makedirs(os.path.dirname(f), exist_ok=True); open(f, "w", encoding="utf8").write(json.dumps(j, ensure_ascii=False, separators=(",", ":")))
    m = sum(CAT[p.id]["m"] * (p.D / CAT[p.id]["d"][2]) ** 1.6 * (p.L / CAT[p.id]["l"][2]) for p in N); xs = [p.en((0, 0, z))[0] for p in N for z in (0, p.L)]
    libres = [p.id + "@" + ",".join(f"{v:.1f}" for v in p.en((0, 0, p.L))) for p in N if CAT[p.id]["tipo"] == "acople" and not ({(p.u, 0), (p.u, 1)} <= USADOS)]
    assert len(libres) == 6 and sum(CAT[p.id]["tipo"] in ("habitat", "esclusa") for p in N) == 14 and len(N) <= 60, "la nota de la nave dice otra cosa"
    print(f"{f}: {len(N)} piezas, {m/1000:.0f} t en seco sin tanques, viga {max(xs)-min(xs):.1f} m, {len(libres)} puertos libres"); print("  " + "\n  ".join(libres))

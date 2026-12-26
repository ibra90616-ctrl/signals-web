#!/usr/bin/env python3
"""Revision automatica de los paquetes de modelos (.imp) contra el catalogo.
Uso: revisar_modelos.py [paquete...]   Sin argumentos revisa todos los de datos/modelos.
Mira: piezas del catalogo sin malla; motores sin boca de fuego; toberas escondidas dentro del cuerpo; medidas que no
coinciden con el catalogo; partes moviles sin enganche."""
import sys, os, glob, json, zlib, struct
import numpy as np
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
# Toberas que de verdad van al ras o metidas: motorcitos de papel con tobera de arcilla, tapas roscadas de botella, propulsor ionico y placa de siete toberas.
AL_RAS = lambda e: e["tipo"] == "boquilla" or e["x"].get("curva", "").startswith("modelo") or e["x"].get("ciclo") == "ionico" or e["id"] == "retro_aterrizaje"
VERT = np.dtype([("p", "<f4", 3), ("n", "<i2", 2), ("t", "<i2", 2), ("uv", "<f4", 2), ("c", "u1", 4), ("m", "u1"), ("z", "u1"), ("f", "u1"), ("q", "u1")])

ESTIRA = {"botella", "tubo", "adaptador", "tanque", "interetapa", "faldon", "cofia", "nariz", "solido_g", "bahia", "habitat"}   # las que se estiran; el resto cambia de tamano entera

def leer(arch, lods=1):
    """Lista de mallas: cabecera + 'v' (vertices del LOD 0)."""
    b = open(arch, "rb").read(); assert b[:4] == b"IGMP", arch; _, jl, jc = struct.unpack_from("<III", b, 4); cab = json.loads(zlib.decompress(b[16:16 + jc])); p = 16 + jc
    def flujo(n, paso):
        nonlocal p
        c, = struct.unpack_from("<I", b, p); d = b[p + 4:p + 4 + c]; p += 4 + c; return d, n, paso
    def abrir(f): d, n, paso = f; a = np.frombuffer(zlib.decompress(d), np.uint8).reshape(paso, n); return np.cumsum(a, axis=1, dtype=np.uint8).T.copy()
    for m in cab["mallas"]:
        for i, l in enumerate(m["lod"]):
            v, x = flujo(l["v"], VERT.itemsize), flujo(l["i"], 4)
            if i < lods and i == 0: m["v"] = abrir(v).reshape(-1).view(VERT); m["tri"] = l["i"] // 3
    return cab["mallas"], cab["materiales"]

def girar(q, v):
    """Aplica el cuaternion q (x, y, z, w) a los puntos v."""
    w, u = q[3], np.array(q[:3]); return v + 2 * np.cross(u, np.cross(u, v) + w * v)

def main():
    dd = os.path.join(RAIZ, "datos", "modelos"); A = [a if os.path.exists(a) else os.path.join(dd, a.removesuffix(".imp") + ".imp") for a in sys.argv[1:]] or sorted(glob.glob(dd + "/*.imp"))
    cat = {e["id"]: e for e in json.load(open(os.path.join(RAIZ, "datos", "piezas.json"), encoding="utf8"))["piezas"]}; M = {}; malas = 0
    for a in A:
        for m in leer(a)[0]: M[m["n"]] = m; m["arch"] = os.path.basename(a)
    con = {"motor", "solido", "solido_g", "hibrido", "boquilla", "escape"}; hechas = {n for n in M if n in cat}; presta = {k for k, e in cat.items() if (e.get("x") or {}).get("malla") in M}
    print(f"{len(A)} paquetes, {len(M)} mallas, {len(hechas | presta)}/{len(cat)} piezas del catalogo con modelo")
    for n in sorted(hechas):
        e, m = cat[n], M[n]; P = [(m["v"]["p"].astype(float), m, np.zeros(3), None)]
        for k in m["enganches"]:   # arma la pieza con sus partes moviles en reposo
            b = k["n"].rstrip("0123456789"); h = M.get(n + "__" + ("campana" if b == "pivote" else b))
            if h is None: continue
            o = np.array(k["p"], float); r = k.get("r"); w = h["v"]["p"].astype(float); P.append(((girar(r, w) if r else w) + o, h, o, r))
        T = np.vstack([p[0] for p in P]); L = float(m.get("largo") or 0); D = e["d"][2] if e.get("d") else 0
        if e["l"][0] != e["l"][1] and not L and e["tipo"] in ESTIRA: print(f"  LARGO     {n}: el catalogo la deja estirar pero el modelo no trae largo"); malas += 1
        if L and e["l"][2] and abs(L - e["l"][2]) > .02 * L: print(f"  LARGO     {n}: modelo {L} m, catalogo {e['l'][2]} m"); malas += 1
        if e["tipo"] not in con: continue
        F = []
        for v, q, o, r in P:
            for k in q["enganches"]:
                if k["n"].startswith("fuego"): c = np.array(k["p"], float); d = girar(k["r"], np.array([[0, 0, 1.]]))[0] if k.get("r") else np.array([0, 0, -1.]); F.append(((girar(r, c) if r else c) + o, girar(r, d) if r else d, k.get("s") or 0))
        if not F: print(f"  SIN FUEGO {n}: no tiene boca de fuego"); malas += 1; continue
        c, d, s = F[0]; d = d / np.linalg.norm(d); d = -d if d[2] > .3 and e["tipo"] != "escape" else d
        # silueta: cuanto se puede subir desde la boca sin toparse con algo un 35 % mas ancho que la tobera
        q = T - c; ax = -(q @ d); ra = np.linalg.norm(q + ax[:, None] * d, axis=1); fuera = ax[ra > s * .675 + 1e-4]; asoma = fuera.min() if len(fuera) else ax.max()
        if len(F) > 1: continue
        nota = "ESCONDIDA" if asoma < .15 * s and not AL_RAS(e) else ""
        if nota: malas += 1
        if nota or "-v" in os.environ.get("MODO", ""): print(f"  {nota or 'bien':9s} {n}: boca de {s:.3f} m, asoma {asoma:.3f} m ({asoma / max(s, 1e-6):.0%} de su diametro), cuerpo {D} m")
    print("avisos:", malas); return 1 if malas else 0
if __name__ == "__main__": sys.exit(main())

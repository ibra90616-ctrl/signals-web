#!/usr/bin/env python3
"""Saca de los modelos los puntos que la fisica necesita (toberas de control, patas, ruedas, salida del paracaidas) y los
guarda en datos/enganches.json. Asi lo que empuja en la simulacion sale del mismo lugar donde se dibuja.
Medidas en metros del tamano por defecto de la pieza; la simulacion las escala con el diametro elegido."""
import os, sys, glob, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from revisar_modelos import leer, girar, RAIZ

def main():
    cat = [e["id"] for e in json.load(open(os.path.join(RAIZ, "datos", "piezas.json"), encoding="utf8"))["piezas"]]; M = {}
    for a in sorted(glob.glob(os.path.join(RAIZ, "datos", "modelos", "*.imp"))):
        for m in leer(a)[0]: M[m["n"]] = m
    def pts(m, pre): return [k for k in m["enganches"] if k["n"].rstrip("0123456789") == pre]
    def eje(k): return girar(k["r"], np.array([[0, 0, 1.]]))[0] if k.get("r") else np.array([0, 0, 1.])
    r3 = lambda v: [round(float(x), 4) + 0. for x in v]; O = {}
    for n in cat:
        m = M.get(n)
        if not m: continue
        o = {}
        if (t := pts(m, "tob")): o["tob"] = [r3(k["p"]) + r3(eje(k)) + [round(k.get("s") or .05, 4)] for k in t]
        if (t := pts(m, "pata")) and n + "__pata" in M: o["pata"] = r3(t[0]["p"]); o["pie"] = r3((pts(M[n + "__pata"], "pie") or [{"p": [0, 0, 0]}])[0]["p"])
        if (t := pts(m, "rueda")) and n + "__rueda" in M: v = M[n + "__rueda"]["v"]["p"]; o["ruedas"] = [r3(k["p"]) for k in t]; o["radio"] = round(float(v[:, 2].max() - v[:, 2].min()) / 2, 4)
        if (t := pts(m, "copa")): o["copa"] = r3(t[0]["p"])
        if (t := pts(m, "pivote")) and len(t) > 1: o["bocas"] = [r3(k["p"]) for k in t]
        elif (t := pts(m, "fuego")) and len(t) > 1: o["bocas"] = [r3(k["p"]) for k in t]
        if o: O[n] = o
    s = "{\n" + ",\n".join(f' "{k}": {json.dumps(v, separators=(",", ":"))}' for k, v in O.items()) + "\n}\n"; f = os.path.join(RAIZ, "datos", "enganches.json"); open(f, "w").write(s); print(f"{len(O)} piezas con puntos de enganche -> {os.path.relpath(f, RAIZ)} ({len(s) / 1000:.1f} kB)")

if __name__ == "__main__": main()

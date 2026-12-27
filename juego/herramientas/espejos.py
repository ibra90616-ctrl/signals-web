#!/usr/bin/env python3
"""Acomoda los espejos de un auto como lo hace cualquiera al subirse: gira las normales del vidrio (no la forma) para que, desde el ojo del que maneja, se vea hacia atras.
Uso: espejos.py paquete.imp malla [curva]        malla: la del cuerpo (auto_<id>); las partes auto_<id>__<parte> se ubican por el enganche <parte>. Tambien lo llama importar_vehiculo.py
curva: radio (m) de los espejos de afuera, que son un poco convexos para abarcar mas (1,5 si no se dice); el de adentro es plano."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from oclusion import leer
from cambiar_malla import armar
un = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)
def octe(n):
    n = n / np.abs(n).sum(1, keepdims=True); e = n[:, :2].copy(); k = n[:, 2] < 0; x, y = e[k, 0].copy(), e[k, 1].copy(); e[k, 0] = (1 - np.abs(y)) * np.where(x >= 0, 1, -1); e[k, 1] = (1 - np.abs(x)) * np.where(y >= 0, 1, -1); return np.round(e * 32767).astype(np.int16)
def cascaras(P, I):
    """Un numero por triangulo: a que pedazo suelto pertenece."""
    u, v = np.unique(np.round(P[I].reshape(-1, 3), 4), axis=0, return_inverse=True); T = v.reshape(-1, 3); p = np.arange(len(u))
    def f(a):
        while p[a] != a: p[a] = p[p[a]]; a = p[a]
        return a
    for a, b, c in T: a = f(a); p[f(b)] = a; p[f(c)] = a
    return np.array([f(t[0]) for t in T])
def orienta(J, S, cuerpo, curva=1.5):
    """S: lista de (vertices, indices), un par por nivel, en el orden del indice. Cambia los vertices en el lugar y devuelve cuantos espejos encontro."""
    if "espejo" not in J["materiales"]: return 0
    k = J["materiales"].index("espejo"); E = {e["n"]: np.array(e["p"], float) for m in J["mallas"] if m["n"] == cuerpo for e in m["enganches"]}; ojo = E["ojo"]; i = 0; n = 0
    for m in J["mallas"]:
        parte = m["n"][len(cuerpo) + 2:]; mia = m["n"] == cuerpo or m["n"].startswith(cuerpo + "__"); o = E.get(parte, np.zeros(3)) if parte else np.zeros(3)
        for l in range(len(m["lod"])):
            V, I = S[i]; i += 1
            if not mia: continue
            I = np.asarray(I).reshape(-1, 3); T = I[V["m"][I[:, 0]] == k]
            if not len(T): continue
            q = cascaras(V["p"], T)
            for c in np.unique(q):
                v = np.unique(T[q == c]); P = V["p"][v].astype(float) + o; C = (P.min(0) + P.max(0)) / 2; fuera = abs(C[0]) > .5; n += l == 0
                r = un(np.array([.05 * np.sign(C[0]) if fuera else 0, -1, -.035 if fuera else -.012])); N = un(un(ojo - C) + r)      # hacia atras, un pelo hacia afuera y hacia abajo
                D = P - C; D -= N * (D @ N)[:, None]; V["n"][v] = octe(un(N + D * (1 / curva if fuera else 0)))
    return n
if __name__ == "__main__":
    f, cu = sys.argv[1:3]; J, _, S = leer(f); n = orienta(J, S, cu, float(sys.argv[3]) if len(sys.argv) > 3 else 1.5); assert n, "no hay ningun espejo"; open(f, "wb").write(armar(J, S)); print(f"{os.path.basename(f)}: {n} espejos de {cu} orientados")

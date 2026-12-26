#!/usr/bin/env python3
"""Cambia mallas sueltas de un paquete .imp por las de otro, sin tocar el resto (para no volver a armar todo cuando se corrige un solo modelo).
Uso: cambiar_malla.py destino.imp origen.imp [malla ...]      (sin nombres: todas las del origen). Las que no estan en el destino se agregan al final.
El origen sale, por ejemplo, de: PRUEBA=/ruta python3 blender/barrio.py solo tendedero parrilla ; despues oclusion.py -p sobre ese archivo."""
import json, os, struct, sys, zlib
import numpy as np
from oclusion import leer, flujo
def armar(J, pares):
    """El archivo completo: encabezado, indice y flujos, en el mismo orden de siempre."""
    js = json.dumps(J, separators=(",", ":")).encode(); c = zlib.compress(js, 9); return b"IGMP" + struct.pack("<III", 1, len(js), len(c)) + c + b"".join(flujo(V, 36) + flujo(I, 4) for V, I in pares)
if __name__ == "__main__":
    d, o, *cu = sys.argv[1:]; Jd, _, Sd = leer(d); Jo, _, So = leer(o)
    def porMalla(J, S): s = iter(S); return [(M, [next(s) for _ in M["lod"]]) for M in J["mallas"]]
    D = porMalla(Jd, Sd); O_ = {M["n"]: (M, l) for M, l in porMalla(Jo, So) if not cu or M["n"] in cu}; mat = list(Jd["materiales"]); falta = [n for n in cu if n not in O_]; assert not falta, f"no estan en {o}: {falta}"
    for n, (M, l) in O_.items():
        t = []
        for m in Jo["materiales"]:
            if m not in mat and any((V["m"] == Jo["materiales"].index(m)).any() for V, _ in l): mat.append(m); print("   material nuevo:", m)
            t.append(mat.index(m) if m in mat else 0)
        for V, _ in l: V["m"] = np.array(t, np.uint8)[V["m"]]
        k = [i for i, (Q, _) in enumerate(D) if Q["n"] == n]; antes = sum(len(V) for V, _ in D[k[0]][1]) if k else 0
        if k: D[k[0]] = (M, l)
        else: D.append((M, l))
        print(f"   {n}: {antes} -> {sum(len(V) for V, _ in l)} vertices")
    Jd["materiales"] = mat; Jd["mallas"] = [M for M, _ in D]; b = armar(Jd, [x for _, l in D for x in l]); open(d + ".tmp", "wb").write(b); os.replace(d + ".tmp", d); print(f"{os.path.basename(d)}: {len(D)} mallas, {len(b)/1e6:.2f} MB")

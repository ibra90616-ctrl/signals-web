#!/usr/bin/env python3
"""Compila todos los sombreadores con glslangValidator (con sus #include y variantes) sin abrir el juego."""
import re, subprocess, sys, os, tempfile
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "sombreadores")
VAR = {"malla.vs.glsl": ["", "SOMBRA 1", "CAPA 0", "CAPA 1"], "malla.fs.glsl": ["", "SOMBRA 1", "CAPA 1"], "lut.cs.glsl": ["MODO 0", "MODO 1", "MODO 2"]}
def inc(f, seen):
    o = []
    for l in open(os.path.join(D, f), encoding="utf-8"):
        m = re.match(r'#include "(.*)"', l)
        if not m: o.append(l)
        elif m[1] not in seen: seen.add(m[1]); o.append(inc(m[1], seen))
    return "".join(o)
mal = 0; quien = sys.argv[1:]
for f in sorted(os.listdir(D)):
    m = re.match(r".*\.(vs|fs|cs)\.glsl$", f)
    if not m or (quien and not any(q in f for q in quien)): continue
    txt = open(os.path.join(D, f), encoding="utf-8").read(); v = re.search(r"// variantes: (.*)", txt); vs = [x.strip() for x in v[1].split("|")] if v else VAR.get(f, [""])
    for d in vs:
        s = "#version 450 core\n" + "".join(f"#define {x.replace('=', ' ')}\n" if " " in x or "=" in x else f"#define {x} 1\n" for x in d.split(";") if x) + inc(f, set()); ext = {"vs": "vert", "fs": "frag", "cs": "comp"}[m[1]]
        with tempfile.NamedTemporaryFile("w", suffix="." + ext, delete=False) as t: t.write(s)
        r = subprocess.run(["glslangValidator", t.name], capture_output=True, text=True); os.unlink(t.name); e = [l for l in r.stdout.splitlines() if "ERROR" in l and "compilation" not in l][:8]
        if e:
            mal += 1; L = s.splitlines(); print(f"MAL {f} [{d}]")
            for x in e:
                q = re.search(r":(\d+):", x); print("  ", x, "\n      >", L[int(q[1]) - 1].strip()[:260] if q else "")
print("sombreadores con error:", mal); sys.exit(1 if mal else 0)

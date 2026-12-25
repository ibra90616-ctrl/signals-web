#!/usr/bin/env python3
"""Busca codigo que haya quedado adentro de un comentario // en medio de una linea larga (las lineas densas de este proyecto se prestan a eso)."""
import re, sys, glob, os
raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); mal = 0
señal = re.compile(r"\bcase PT::|\bcase \w+::\w+:|\bif \(.*\) .*;|\bfor \(.*;.*;|\breturn [^;]*;|\bbreak;|\bcontinue;|\w+\([^)]*\);\s*(\w|\})|[\w\])]\s[-+*]?= [^;]+;|^\s*\}\s*(else|while)?")
def comentario(l):
    """posicion del // que empieza un comentario, sin contar los que estan entre comillas"""
    q = None; i = 0
    while i < len(l) - 1:
        c = l[i]
        if q:
            if c == "\\": i += 2; continue
            if c == q: q = None
        elif c in "\"'" and not (c == "'" and i and l[i-1].isalnum()): q = c
        elif l.startswith("/*", i):
            j = l.find("*/", i + 2)
            if j < 0: return -1
            i = j + 2; continue
        elif l.startswith("//", i): return i
        i += 1
    return -1
for f in sorted(glob.glob(raiz + "/src/**/*.[ch]*", recursive=True) + glob.glob(raiz + "/tests/**/*.[ch]*", recursive=True) + glob.glob(raiz + "/datos/sombreadores/*.glsl")):
    for n, l in enumerate(open(f, encoding="utf-8", errors="replace"), 1):
        k = comentario(l)
        if k <= 0 or not l[:k].strip(): continue
        t = l[k + 2:]
        if señal.search(t): mal += 1; print(f"{os.path.relpath(f, raiz)}:{n}: {t.strip()[:170]}")
print(f"{mal} sospechas"); sys.exit(1 if mal else 0)

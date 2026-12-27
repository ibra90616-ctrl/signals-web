#!/usr/bin/env python3
"""Convierte iconos SVG (Lucide, licencia ISC) en polilineas para la interfaz: datos/iconos.json.
Uso: python3 -I iconos.py <lucide-static-*.tgz> <salida.json>"""
import sys, tarfile, re, math, json
import xml.etree.ElementTree as ET
QUIERO = """play pause fast-forward skip-forward undo-2 redo-2 save folder-open trash-2 settings house x check plus minus search rocket map globe moon sun crosshair target compass navigation camera eye eye-off paintbrush palette move-3d rotate-3d scale-3d copy flip-horizontal-2 layers list grid-3x3 gauge thermometer zap battery-charging fuel droplet droplets wind flame anchor link unlink box package wrench hammer user users footprints car satellite satellite-dish orbit timer clock calendar triangle-alert info circle-question-mark lock lock-open chevron-right chevron-left chevron-up chevron-down arrow-up arrow-down arrow-left arrow-right volume-2 volume-x music monitor mouse gamepad-2 keyboard languages log-out flag star trophy banknote coins briefcase building building-2 graduation-cap book-open clipboard-list truck factory tree-pine mountain waves magnet plug radio radio-tower shield snowflake cylinder cone circle-dot square triangle hexagon weight ruler scan maximize minimize lightbulb power refresh-cw download upload image pipette cloud cloud-rain cloud-sun plane-takeoff plane-landing bomb atom telescope drill pickaxe hand mouse-pointer-2 combine split merge arrow-left-right arrow-down-up door-open heart-pulse hard-hat wallet chart-line file-text bell circle circle-check circle-x sliders-horizontal move rotate-cw step-forward sparkles beaker umbrella between-vertical-start separator-horizontal align-center-vertical ellipsis menu award store egg git-branch arrow-down-to-line bot move-diagonal trending-up scissors map-pin plane shuffle history cloud-lightning dices tower-control route bookmark car-front""".split()

def nums(s): return [float(x) for x in re.findall(r'[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?', s)]
def arco(x1, y1, rx, ry, phi, fa, fs, x2, y2):
    if rx == 0 or ry == 0: return [(x2, y2)]
    p = math.radians(phi); c, s = math.cos(p), math.sin(p); dx, dy = (x1 - x2) / 2, (y1 - y2) / 2; xp, yp = c * dx + s * dy, -s * dx + c * dy; rx, ry = abs(rx), abs(ry); l = xp * xp / rx / rx + yp * yp / ry / ry
    if l > 1: rx *= math.sqrt(l); ry *= math.sqrt(l)
    q = max(0, (rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp) / (rx * rx * yp * yp + ry * ry * xp * xp)); k = math.sqrt(q) * (-1 if fa == fs else 1); cxp, cyp = k * rx * yp / ry, -k * ry * xp / rx
    cx, cy = c * cxp - s * cyp + (x1 + x2) / 2, s * cxp + c * cyp + (y1 + y2) / 2; a0 = math.atan2((yp - cyp) / ry, (xp - cxp) / rx); a1 = math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx); d = a1 - a0
    if fs and d < 0: d += 2 * math.pi
    if not fs and d > 0: d -= 2 * math.pi
    n = max(2, int(abs(d) * math.sqrt(max(rx, ry)) * 2.2) + 1); o = []
    for i in range(1, n + 1):
        a = a0 + d * i / n; X, Y = rx * math.cos(a), ry * math.sin(a); o.append((c * X - s * Y + cx, s * X + c * Y + cy))
    o[-1] = (x2, y2); return o
def camino(d):
    tk = re.findall(r'[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?', d); out = []; cur = []; x = y = sx = sy = 0; i = 0; cmd = ''; pc = None
    # los indicadores de los arcos pueden venir pegados: se separan aparte
    def leer(n):
        nonlocal i; v = [float(t) for t in tk[i:i + n]]; i += n; return v
    d2 = []
    while i < len(tk):
        if re.match(r'[A-Za-z]', tk[i]): cmd = tk[i]; i += 1
        r = cmd.islower(); C = cmd.upper()
        if C == 'Z':
            if cur: cur.append((sx, sy)); out.append(cur); cur = []
            x, y = sx, sy; continue
        if C == 'M':
            a, b = leer(2); x, y = (x + a, y + b) if r else (a, b)
            if len(cur) > 1: out.append(cur)
            cur = [(x, y)]; sx, sy = x, y; cmd = 'l' if r else 'L'; pc = None; continue
        if not cur: cur = [(x, y)]
        if C == 'L': a, b = leer(2); x, y = (x + a, y + b) if r else (a, b); cur.append((x, y)); pc = None
        elif C == 'H': a, = leer(1); x = x + a if r else a; cur.append((x, y)); pc = None
        elif C == 'V': a, = leer(1); y = y + a if r else a; cur.append((x, y)); pc = None
        elif C in 'CS':
            v = leer(6 if C == 'C' else 4)
            if r: v = [q + (x if k % 2 == 0 else y) for k, q in enumerate(v)]
            if C == 'S': v = ([2 * x - pc[0], 2 * y - pc[1]] if pc else [x, y]) + v
            x0, y0 = x, y; n = 8
            for k in range(1, n + 1): t = k / n; u = 1 - t; cur.append((u**3 * x0 + 3 * u * u * t * v[0] + 3 * u * t * t * v[2] + t**3 * v[4], u**3 * y0 + 3 * u * u * t * v[1] + 3 * u * t * t * v[3] + t**3 * v[5]))
            pc = (v[2], v[3]); x, y = v[4], v[5]
        elif C in 'QT':
            v = leer(4 if C == 'Q' else 2)
            if r: v = [q + (x if k % 2 == 0 else y) for k, q in enumerate(v)]
            if C == 'T': v = ([2 * x - pc[0], 2 * y - pc[1]] if pc else [x, y]) + v
            x0, y0 = x, y
            for k in range(1, 7): t = k / 6; u = 1 - t; cur.append((u * u * x0 + 2 * u * t * v[0] + t * t * v[2], u * u * y0 + 2 * u * t * v[1] + t * t * v[3]))
            pc = (v[0], v[1]); x, y = v[2], v[3]
        elif C == 'A':
            rx, ry, ph = leer(3); fl = ''; k = i; resto = []   # indicadores de un digito, quiza pegados al numero siguiente
            while len(resto) < 2:
                t = tk[i]
                if len(t) > 1: resto.append(int(t[0])); tk[i] = t[1:]
                else: resto.append(int(t)); i += 1
            a, b = leer(2); X, Y = (x + a, y + b) if r else (a, b); cur += arco(x, y, rx, ry, ph, resto[0], resto[1], X, Y); x, y = X, Y; pc = None
    if len(cur) > 1: out.append(cur)
    elif len(cur) == 1: out.append([cur[0], (cur[0][0] + .01, cur[0][1])])
    return out
def simplifica(p, e=.045):
    if len(p) < 3: return p
    (x0, y0), (x1, y1) = p[0], p[-1]; L = math.hypot(x1 - x0, y1 - y0); m = 0; k = 0
    for i in range(1, len(p) - 1):
        d = abs((x1 - x0) * (y0 - p[i][1]) - (x0 - p[i][0]) * (y1 - y0)) / L if L > 1e-9 else math.hypot(p[i][0] - x0, p[i][1] - y0)
        if d > m: m, k = d, i
    return simplifica(p[:k + 1], e)[:-1] + simplifica(p[k:], e) if m > e else [p[0], p[-1]]
def main(tgz, sal):
    T = tarfile.open(tgz); nom = {m.name.split('/')[-1][:-4]: m for m in T.getmembers() if '/icons/' in m.name and m.name.endswith('.svg')}; o = {}
    for q in QUIERO:
        if q not in nom: print('no esta', q); continue
        r = ET.fromstring(T.extractfile(nom[q]).read()); L = []
        for e in r.iter():
            t = e.tag.split('}')[-1]; g = lambda k, z=0: float(e.get(k, z))
            if t == 'path': L += camino(e.get('d'))
            elif t == 'line': L.append([(g('x1'), g('y1')), (g('x2'), g('y2'))])
            elif t in ('polyline', 'polygon'): v = nums(e.get('points')); p = list(zip(v[::2], v[1::2])); L.append(p + [p[0]] if t == 'polygon' else p)
            elif t in ('circle', 'ellipse'): a, b = (g('r'), g('r')) if t == 'circle' else (g('rx'), g('ry')); n = max(8, int(9 * math.sqrt(max(a, b)))); L.append([(g('cx') + a * math.cos(2 * math.pi * i / n), g('cy') + b * math.sin(2 * math.pi * i / n)) for i in range(n + 1)])
            elif t == 'rect':
                x, y, w, h = g('x'), g('y'), g('width'), g('height'); rr = min(g('rx', e.get('ry', 0)), w / 2, h / 2); p = []
                for cx, cy, a0 in ((x + w - rr, y + rr, -90), (x + w - rr, y + h - rr, 0), (x + rr, y + h - rr, 90), (x + rr, y + rr, 180)):
                    for i in range(4 if rr > 0 else 1): a = math.radians(a0 + (90 * i / 3 if rr > 0 else 45)); p.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
                L.append(p + [p[0]])
        o[q] = [[round(c, 2) for pt in simplifica(l) for c in pt] for l in L]
    json.dump(o, open(sal, 'w'), separators=(',', ':')); print(len(o), 'iconos,', sum(len(l) // 2 - 1 for v in o.values() for l in v), 'segmentos')
main(sys.argv[1], sys.argv[2])

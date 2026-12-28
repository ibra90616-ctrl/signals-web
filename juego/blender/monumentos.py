"""Monumentos famosos del mundo (paquete 'monumentos'): lo que con los datos del mapa sale como un bloque, aca va modelado.
datos/mundo/monumentos.json dice donde va cada uno, para donde mira y que edificios del mapa reemplaza.

Todos: Z arriba, +Y el frente, origen en el centro a la altura del suelo (con cimiento hacia abajo para que ninguna cuesta los deje en el aire).

Los modelos estan en monu_figuras.py y monu_edificios.py; lo comun, en monu_util.py.

Uso:  monumentos.py                 construye y exporta todo
      monumentos.py lugares         escribe datos/mundo/monumentos.json
      monumentos.py vistas id [nivel] [alto en m] [cx cy cz]   tres vistas para revisar un modelo
      monumentos.py ao id ...       deja en cache la oclusion de esos
      monumentos.py foto id az el dist [lod]
      monumentos.py tris [ids]
"""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from monu_util import *
from monu_figuras import *
from monu_edificios import *
from monu_edificios import _ew, _ei
from monu_puente import puente_torre, puente_cuerpos
from monu_angel import angel, angel_cuerpos
from monu_catedrales import santa_ana, santa_ana_cuerpos, san_salvador, san_salvador_cuerpos

# ================================================================= donde va cada uno
def _patas():
    """Lo que frena de la torre: cada pata por tramos (sigue la inclinacion), los dos pisos y la aguja."""
    o = [[-1, 4.6, 34.5, 34.5, 66, 66]]
    for a, b in ((4.6, 15), (15, 27), (27, 40), (40, 53), (58, 74), (74, 92), (92, 112)): m = (a + b) / 2; o.append([a, b, round(_ei(m), 1), round(_ei(m), 1), round(_ew(m), 1), round(_ew(m), 1)])
    return o + [[52.5, 57.8, 0, 13, 35.3, 35.3], [112.2, 116.1, 0, 3.5, 20.5, 20.5], [116.1, 150, 0, 0, 14, 14], [150, 200, 0, 0, 10, 10], [200, 268, 0, 0, 7, 7], [268, 286, 0, 0, 9.4, 9.4], [286, 330, 0, 0, 2, 2]]
from math import cos as _cos, sin as _sin
def _columnas():
    """Las columnas del Partenon que siguen en pie: se puede caminar entre ellas."""
    return [[1.5, 12.0, round(x - .8, 2), round(y - .8, 2), round(x + .8, 2), round(y + .8, 2)] for x, y in COL_PARTENON]
def _opera_cuerpos():
    """El podio y, encima, el bulto de cada concha en dos alturas."""
    o = [[-7, 8.6, -69.8, -63.0, -56.0, -5.0, -58.9, 10.3, -54.5, 29.2, -55.5, 48.5, -25.3, 52.4, -1.0, 46.5, 2.0, 27.7, 0, 12.8, 4.5, 11.8, 19.8, 31.6, 38.6, 27.7, 54.5, 16.3, 47.6, -12.4, 38.1, -25.3, 18.3, -107.6, 7.6, -108.4, -76.1, -88.5]]
    for ox, oy, rum, k, w, L in ((-30.0, -10.5, 2.2, 1.0, 1.0, ((-62, -28, 15, 40), (-26, 20, 18, 58), (20, 36, 18, 46), (36, 58, 15, 34))), (27.7, -11.1, 24.4, .83, .74, ((-62, -28, 15, 33), (-26, 20, 18, 47), (20, 36, 18, 38), (36, 58, 15, 28)))):
        for a, b, m, z in L: r = rum * .0174533; q = lambda t, l: (round(ox + _sin(r) * t * k + _cos(r) * l * w, 1), round(oy + _cos(r) * t * k - _sin(r) * l * w, 1)); o.append([8.6, 8.6 + (z - 8.6) * .5, *q(a, -m), *q(b, -m), *q(b, m), *q(a, m)]); o.append([8.6 + (z - 8.6) * .5, z, *q(a + 6, -m * .5), *q(b - 4, -m * .5), *q(b - 4, m * .5), *q(a + 6, m * .5)])
    return o + [[8.6, 19, -69, -104, -53, -78]]
def LUGARES():
    return [
        dict(malla="mon_eiffel", es="Torre Eiffel", en="Eiffel Tower", la=48.858260, lo=2.294500, rumbo=314.3, rep=4, plana=78, quita=[[0, 0, 80]], cuerpos=_patas()),
        dict(malla="mon_cristo", es="Cristo Redentor", en="Christ the Redeemer", la=-22.951900, lo=-43.210500, rumbo=82, plana=16, alt=706, sube=.6, quita=[[0, 0, 95]], cuerpos=[[-6, .1, -9.5, -9, 9.5, -9, 9.5, 15, 5.2, 24, -5.2, 24, -9.5, 15], [0, 8, -4.4, -4.0, 4.4, 4.0], [8, 38, -3.6, -2.8, 3.6, 2.8], [25, 33.5, -14, -1.4, 14, 1.4]]),
        dict(malla="mon_salvador", es="El Salvador del Mundo", en="The Divine Saviour of the World", la=13.701280, lo=-89.224450, rumbo=94.6, plana=9, quita=[[0, 0, 9]], cuerpos=[[-1, 1.1, -5.7, -5.7, 5.7, 5.7], [1.1, 11.0, -2.8, -2.8, 2.8, 2.8], [11.0, 18.4, -1.1, -1.1, 1.1, 1.1]]),
        dict(malla="mon_arco", es="Arco de Triunfo", en="Arc de Triomphe", la=48.873778, lo=2.295040, rumbo=115.4, plana=34, quita=[[0, 0, 30]], cuerpos=[[-1, 29.3, sx * 7.35, sy * 4.25, sx * 22.4, sy * 11.1] for sx in (-1, 1) for sy in (-1, 1)] + [[18.7, 29.3, sx * 7.35, -4.25, sx * 22.4, 4.25] for sx in (-1, 1)] + [[29.3, 49.5, -22.4, -11.1, 22.4, 11.1]]),
        dict(malla="mon_coliseo", es="Coliseo", en="Colosseum", la=41.890205, lo=12.492325, rumbo=15.3, plana=100, quita=[[0, 0, 100]], cuerpos=coliseo_cuerpos()),
        dict(malla="mon_libertad", es="Estatua de la Libertad", en="Statue of Liberty", la=40.689252, lo=-74.044531, rumbo=147, sube=2, quita=[[0, 0, 24, 5000]], cuerpos=[[0, 19, -19.5, -19.5, 19.5, 19.5], [19, 46.9, -9.4, -9.4, 9.4, 9.4], [46.9, 93, -4.4, -4.4, 4.4, 4.4]]),
        dict(malla="mon_reloj", es="Big Ben", en="Big Ben", la=51.500700, lo=-0.124573, rumbo=6.5, rep=4, reloj=[6.88, 55.1], quita=[[0, 0, 9, 400]], cuerpos=[[-1, 61, 0, 0, 6.6, 6.6], [61, 78, 0, 0, 4.9, 4.9], [78, 96, 0, 0, 1.6, 1.6]]),
        dict(malla="mon_taj", es="Taj Mahal", en="Taj Mahal", la=27.175023, lo=78.042090, rumbo=180, rep=4, plana=52, quita=[[0, 0, 70, 9500], [44.6, 44.6, 8], [-44.6, 44.6, 8], [44.6, -44.6, 8], [-44.6, -44.6, 8]], cuerpos=[[-1, 6.7, 0, 0, 47.5, 47.5], [6.7, 32, 0, 0, 28.4, 0, 28.4, 20.5, 20.5, 28.4, 0, 28.4], [32, 66, 0, 0, 9.4, 9.4], [6.7, 46, 41.9, 41.9, 47.3, 47.3]]),
        dict(malla="mon_pisa", es="Torre de Pisa", en="Leaning Tower of Pisa", la=43.723007, lo=10.396633, rumbo=0, rep=3, inclina=3.97, hacia=180, quita=[[0, 0, 10, 420]], cuerpos=[[-1, 56] + [round(7.3 * f((-30 + 24 * j) * 0.0174533), 2) for j in range(6) for f in (_cos, _sin)] + [0, 0]]),
        dict(malla="mon_partenon", es="Partenón", en="Parthenon", la=37.971503, lo=23.726617, rumbo=347, plana=40, quita=[[0, 0, 40]], cuerpos=[[-2, 1.6, -36, -16.7, 36, 16.7]] + _columnas() + [[12.0, 15.8, -34.4, s * 13.3, 34.4, s * 15.1] for s in (-1, 1)] + [[12.0, 17.5, s * 32.6, -13.3, s * 34.4, 13.3] for s in (-1, 1)]),
        dict(malla="mon_opera", es="Ópera de Sídney", en="Sydney Opera House", la=-33.856780, lo=151.215300, rumbo=0, alt=4, quita=[[-10, -20, 74]], cuerpos=_opera_cuerpos()),
        dict(malla="mon_basilio", es="Catedral de San Basilio", en="Saint Basil's Cathedral", la=55.752486, lo=37.623063, rumbo=0, plana=24, quita=[[0, 0, 36]], cuerpos=[[-1, 12, -18.4, -7.6, -7.6, -18.4, 7.6, -18.4, 18.4, -7.6, 18.4, 7.6, 7.6, 18.4, -7.6, 18.4, -18.4, 7.6], [12, 34, -8, -8, 8, 8], [34, 62, -3.2, -3.2, 3.2, 3.2], [-1, 33, 22.8, -7.6, 31.4, 1.0]] + [[12, 38, round(14.3 * _sin(a * .0174533), 1) - 4, round(14.3 * _cos(a * .0174533), 1) - 4, round(14.3 * _sin(a * .0174533), 1) + 4, round(14.3 * _cos(a * .0174533), 1) + 4] for a in (64, 152, 241, 335)]),
        dict(malla="mon_puente", es="Puente de la Torre", en="Tower Bridge", la=51.505515, lo=-0.0753655, rumbo=22.8, alt=0, rep=2, quita=[[0, 41.4, 30], [0, -41.4, 30], [0, 138, 18], [0, -138, 18]], cuerpos=puente_cuerpos()),
        dict(malla="mon_angel", es="Ángel de la Independencia", en="Angel of Independence", la=19.427001, lo=-99.167669, rumbo=66.4, plana=20, quita=[[0, 0, 20]], cuerpos=angel_cuerpos()),
        dict(malla="mon_santa_ana", es="Catedral de Santa Ana", en="Santa Ana Cathedral", la=13.994983, lo=-89.555567, rumbo=278.6, sube=1.2, quita=[[0, 0, 30, 3200], [0, 0, 60, 60]], cuerpos=santa_ana_cuerpos()),
        dict(malla="mon_san_salvador", es="Catedral Metropolitana de San Salvador", en="Metropolitan Cathedral of San Salvador", la=13.698519, lo=-89.191080, rumbo=185.9, sube=.6, quita=[[0, 0, 32, 3200], [0, 36, 17, 60], [32.7, 32.1, 9, 130]], cuerpos=san_salvador_cuerpos()),
    ]
def lugares():
    import json
    r = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos", "mundo", "monumentos.json"); L = LUGARES()
    open(r, "w", encoding="utf8").write("[\n" + ",\n".join(json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in L) + "\n]\n"); print(len(L), "monumentos en", os.path.normpath(r))

def ver(id, q=0, vistas=None, px=(620, 900), zoom=None, centro=None):
    """Hoja con varias vistas ortograficas (acimut desde el frente, elevacion)."""
    from PIL import Image
    vistas = vistas or [tuple(float(y) for y in x.split(",")) for x in os.environ.get("VISTAS", "60,8 0,4 180,8").split()]
    mo = {m.n: m for m in MODELOS}[id]; p = mo.pieza(False, q); rep = (mo.x or {}).get("rep", 1); G = [p.o]
    for k in range(1, rep): o = p.o.copy(); o.matrix_world = Matrix.Rotation(TAU * k / rep, 4, "Z"); bpy.context.collection.objects.link(o); G.append(o)
    V = np.array([v.co[:] for v in p.o.data.vertices]); V = V[V[:, 2] > -.5]; lo, hi = V.min(0), V.max(0); c = np.array(centro) if centro else (lo + hi) / 2; c = c * ((0, 0, 1) if rep > 1 and not centro else (1, 1, 1)); H = zoom or (hi[2] - lo[2]) * 1.08; W = H * px[0] / px[1]; im = []
    for i, (a, e) in enumerate(vistas): a, e = (90 - a) * RAD, e * RAD; d = np.array((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))); f = os.path.join(TMP, f"_{i}.jpg"); foto(G, f, tuple(c + d * 900), tuple(c), res=px, muestras=int(os.environ.get("MU", 10)), sol=(3.6, 42, (math.degrees(a) + 50)), orto=max(H, W)); im.append(Image.open(f))
    o = Image.new("RGB", (px[0] * len(im), px[1])); [o.paste(x, (px[0] * i, 0)) for i, x in enumerate(im)]; o.save(os.path.join(TMP, id + "_ver.jpg"), quality=90)

MODELOS = [Modelo("mon_cristo", cristo, 5.0, (.35, .7, 1.4), None, 40, lod=3), Modelo("mon_eiffel", eiffel, 6.0, (0, 0, 0), None, 24, {"rep": 4}, lod=3),
           Modelo("mon_salvador", salvador, 2.2, (.06, .18, .45), None, 48, lod=3), Modelo("mon_libertad", libertad, 6.0, (.25, .8, 1.8), None, 40, lod=3),
           Modelo("mon_arco", arco, 5.0, (.2, .7, 1.8), None, 40, lod=3),
           Modelo("mon_reloj", torre_reloj, 5.0, (0, .3, .8), None, 40, {"rep": 4}, lod=3), Modelo("mon_reloj_hora", aguja_hora, 1.0, (0, 0), None, 16, lod=1), Modelo("mon_reloj_minuto", aguja_minuto, 1.0, (0, 0), None, 16, lod=1),
           Modelo("mon_coliseo", coliseo, 6.0, (0, .3, 1.0), None, 32, lod=3),
           Modelo("mon_taj", taj, 6.0, (0, .3, 1.0), None, 32, {"rep": 4}, lod=3), Modelo("mon_pisa", pisa, 3.0, (0, .2, .6), None, 32, {"rep": 3}, lod=3), Modelo("mon_partenon", partenon, 5.0, (0, .2, .6), None, 32, lod=3),
           Modelo("mon_opera", opera, 6.0, (0, .3, 1.0), None, 32, lod=3), Modelo("mon_basilio", basilio, 4.0, (0, .3, .9), None, 32, lod=3),
           Modelo("mon_puente", puente_torre, 5.0, (0, .3, .9), None, 32, {"rep": 2}, lod=3), Modelo("mon_angel", angel, 4.0, (.03, .15, .5), None, 40, lod=3),
           Modelo("mon_santa_ana", santa_ana, 4.0, (.05, .2, .6), None, 32, lod=3), Modelo("mon_san_salvador", san_salvador, 5.0, (.05, .2, .7), None, 32, lod=3)]
if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "vistas": os.makedirs(TMP, exist_ok=True); limpiar(); a = [float(x) for x in sys.argv[3:]]; ver(sys.argv[2], int(a[0]) if a else 0, zoom=a[1] if len(a) > 1 else None, centro=a[2:5] if len(a) > 4 else None)
    elif sys.argv[1:] == ["lugares"]: lugares()
    else: principal("monumentos", MODELOS)

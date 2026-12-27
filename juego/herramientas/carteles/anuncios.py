#!/usr/bin/env python3
"""Compone los 72 anuncios y arma las tres planchas.  Uso: anuncios.py [clave ...]   (sin claves: todos).  Las imagenes en 3D salen de productos.py (TMP/renders)."""
import json, os, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import *
from lamina import *
from campanas import HOJAS
from disenos import DISENOS

LETRA_IDIOMA = {'ja': 'jasans', 'zh': 'zhsans', 'ko': 'kosans'}
def provisorio(L, d):
    """Afiche solo de letras, para lo que todavia no tiene imagen."""
    k, idi, marca, tit, baj, c1, c2, f = d; w, h = L.w, L.h; L.degrade(mezcla(c1, '#ffffff', .12), c1, mezcla(c1, '#000000', .35), ang=60); L.disco(w * .5, h * .56, min(w, h) * .40, c2, .22); L.rayos(w * .5, h * .56, 12, c2, .10); l = LETRA_IDIOMA.get(idi, 'anton'); P = marca.split(' ') if w < 700 else [marca]; mx = h * .46 / len(P)
    y = h * .5 - min(w * .11, mx * .55) * len(P); y = L.pila(P, f, w / 2, y, w * .78, c2, maximo=mx, sombra=(0, 4, 6, .5)); L.texto(tit, l, w / 2, h * .86, w * .8, h * .07, '#ffffff')
def hacer(d, w, h):
    L = Lamina(w, h, d[5]); f = DISENOS.get(d[0])
    try:
        if not f: raise FileNotFoundError
        f(L); ok = True
    except FileNotFoundError: L = Lamina(w, h, d[5]); provisorio(L, d); ok = False
    return L.final(), ok
def borde(im): a = np.asarray(im, 'f4'); b = max(4, min(im.size) // 24); m = np.zeros(a.shape[:2], bool); m[:b] = m[-b:] = True; m[:, :b] = m[:, -b:] = True; return hexa(a[m].mean(0))

def main():
    q = sys.argv[1:]; os.makedirs(TMP + '/anuncios', exist_ok=True); os.makedirs(SALIDA, exist_ok=True); J = {}; prov = os.environ.get('PROVISORIO'); falta = []
    if not os.path.exists(TMP + '/letras.json'): sys.exit('falta letras.json: correr antes letras.py. No se toco ninguna plancha.')
    for w, h, _, _, C in HOJAS.values():
        for d in C:
            f = f'{TMP}/anuncios/{d[0]}.png'
            if not q or d[0] in q or not os.path.exists(f):
                im, ok = hacer(d, w, h)
                if ok or prov: im.save(f)
                if not ok: falta.append(d[0])
    if falta and not prov: sys.exit('sin imagen en 3D: ' + ' '.join(falta) + '\nCorrer antes nubes.py y productos.py (o PROVISORIO=1 para que salgan con afiches solo de letras). No se toco ninguna plancha.')
    for hoja, (w, h, nc, nf, C) in HOJAS.items():
        P = Image.new('RGB', (w * nc, h * nf)); J[hoja] = []
        for i, d in enumerate(C): im = Image.open(f'{TMP}/anuncios/{d[0]}.png').convert('RGB'); P.paste(im, (i % nc * w, i // nc * h)); J[hoja].append({'n': d[0], 'idioma': d[1], 'fondo': borde(im)})
        P.save(f'{SALIDA}/anun_{hoja}.jpg', quality=CALIDAD, optimize=True, progressive=False, subsampling=0); print(f'anun_{hoja}.jpg', P.size, os.path.getsize(f'{SALIDA}/anun_{hoja}.jpg') // 1024, 'KB')
    L = json.load(open(TMP + '/letras.json', encoding='utf8')); J['letras'] = {i: [{k: v for k, v in x.items() if k[0] != '_'} for x in L[i]] for i in L}
    t = json.dumps(J, ensure_ascii=False, separators=(',', ':')).replace('},{', '},\n{').replace('":[{', '":[\n{'); json.loads(t); open(SALIDA + '/carteles.json', 'w', encoding='utf8').write(t + '\n')
CALIDAD = int(os.environ.get('CALIDAD', '80'))   # y color entero (4:4:4): con el color a media resolucion se ensucian los bordes de las letras rojas y los neones
if __name__ == '__main__': main()

"""Zona de aterrizaje de la Tierra -> datos/modelos/zona.imp: losa redonda de 86 m para que vuelvan las primeras etapas.
Uso: zona.py | zona.py tris | zona.py ao pista_tierra"""
import os
os.environ.setdefault("IGNIS_TMP", "/tmp/claude-0/s/832086539575/scratchpad/bl/zona")
from bases import *

def pista_tierra(M):
    """Losa de 86 m con borde de grava, circulo y cruz pintados y gastados, quemaduras de aterrizajes viejos, luces al ras y cuatro caniones de agua. Tapa en z = 0,10."""
    R = M.rnd; z = .10; n = (64, 40, 24)[M.q]; M.torno([(48.5, -.35), (46.5, .0), (43.4, .045), (43.0, .05)], "grava", n, bd=0); M.torno([(43.4, -.2), (43.4, .085), (43.36, .10), (43.0, .10)], "hormigon", n, bd=0)
    M._poli([(43.0 * math.cos(a), 43.0 * math.sin(a)) for a in np.arange(n) * TAU / n], z, 1, "hormigon_losas")
    circulo(M, (0, 0), 38.0, .9, "linea_blanca", z + .012, n, roto=.10); circulo(M, (0, 0), 13.0, .9, "linea_blanca", z + .012, 48, roto=.14)
    [linea(M, (4.2 * math.cos(a), 4.2 * math.sin(a)), (11.6 * math.cos(a), 11.6 * math.sin(a)), 1.5, "linea_amarilla", z + .012, .12) for a in np.arange(4) * TAU / 4 + TAU / 8]
    if M.q < 2:
        [M.calco(k, (x, y, z), UP, t, g, sep=e) for k, x, y, t, g, e in (("quemadura_0", .6, -.4, 26, 20, .022), ("quemadura_1", -5.5, 6.2, 15, 100, .026), ("quemadura_0", 7.5, 3.2, 12, 210, .03), ("hollin_0", 3.4, -6.0, 18, 60, .034), ("hollin_0", -9, -4, 14, 130, .038), ("polvo_gris", -18, -16, 18, 0, .026), ("polvo_gris", 20, -9, 16, 80, .026), ("polvo_gris", 4, 24, 20, 30, .026))]
    if M.q == 0: [M.col((-w, -h, -1.0), (w, h, z)) for w, h in ((42.4, 10), (38, 20), (30.5, 30.5), (20, 38), (10, 42.4))]   # el choque de la losa, en cinco cajas
    for i in range(16):   # luces al ras del borde
        a = TAU * (i + .5) / 16; x, y = 41.4 * math.cos(a), 41.4 * math.sin(a); M.cil((x, y, z - .01), (x, y, z + .05), .19, "galvanizado", 12, bd=.6); M.cil((x, y, z + .05), (x, y, z + .085), .13, "led_ambar" if i % 4 else "luz_blanca", 12)
    for i in range(4):    # caniones de agua contra incendios
        a = TAU * i / 4 + .2
        with M.en((45.2 * math.cos(a), 45.2 * math.sin(a), .02), rz=math.degrees(a) + 90):
            M.caja((-.65, -.65, -.1), (.65, .65, .3), "hormigon"); M.cil((0, 0, .3), (0, 0, 1.15), .11, "pintura_roja", 14, bd=.7); M.cil((0, 0, 1.15), (0, 0, 1.42), .16, "pintura_roja", 14, bd=.7); M.barra((0, .12, 1.32), (0, 1.55, 1.95), .07, "galvanizado", 12); M.barra((0, 1.5, 1.93), (0, 1.72, 2.02), .095, "laton", 12); M.barra((-.9, 0, .32), (0, 0, .32), .09, "pintura_roja", 12)

if __name__ == "__main__": principal("zona", [Modelo("pista_tierra", pista_tierra, 1.0, (.08, .6), muestras=16, semilla=3)])

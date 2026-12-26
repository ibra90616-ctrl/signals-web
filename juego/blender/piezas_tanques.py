#!/usr/bin/env python3
"""Paquete 'tanques': narices, cofias (con __mitad) y tanques de todas las formas.
Uso: piezas_tanques.py [ver id1 id2 ...]   (utilidades en piezas_agua.py y piezas_potencia.py)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from piezas_potencia import *
from piezas_agua import _punto

# =============================================================== herrajes comunes
def linea(R, ang, z0, z1, r, m, zf, paso=1.6, sep=.045, ma="aluminio", bridas=(), fuelle=None, lados=14, mb="acero", codo=2.2, Ri=None):
    """Cano externo: sale de la pared, corre pegado al tanque con abrazaderas y vuelve a entrar. bridas/fuelle: alturas."""
    X = R + sep + r; c, s = math.cos(ang), math.sin(ang); P = lambda q, z: (q * c, q * s, z); k = r * codo; Ri = Ri or R; x, y = X * c, X * s
    O = [tubo("li", [P(Ri - r, z0), P(X, z0), P(X, z0 + k * 1.3), P(X, z1 - k * 1.3), P(X, z1), P(Ri - r, z1)], r, m, lados, k, zonas=[zf(z0)] * 3 + [zf(z1)] * 3, seg=5)]
    for z in (z0, z1): O.append(Zc(hacia(rev([(r * 1.0, r * .55), (r * 1.55, r * .5), (r * 1.62, r * .42), (r * 1.62, -r * .3)][::-1], ma, 20, 0, 30), V3(P(R, z)), V3((c, s, 0))), zf(z)))
    n = max(1, round((z1 - z0 - 3 * k) / paso))
    for i in range(n + 1): z = mezcla(z0 + k * 1.7, z1 - k * 1.7, i / n); O.append(abrazadera(x, y, z, r * 1.01, ma, r * .42, r * .10, zf(z), sep + r * .5, 12 if r > .08 else 10))
    for z in bridas:
        b = [rev([(r, z - r * .22), (r * 1.42, z - r * .20), (r * 1.42, z - r * .02), (r * 1.36, z), (r * 1.42, z + r * .02), (r * 1.42, z + r * .20), (r, z + r * .22)], ma, 20, zf(z), 25), clavos(aro(r * 1.22, z + r * .20, 8, .2, "Z"), r * .11, r * .10, mb, "hexl", zf(z), otro="laton", cada=[3]), clavos(aro(r * 1.22, z - r * .20, 8, .2, "-Z"), r * .11, r * .10, mb, "hexl", zf(z))]; mover(b, (x, y, 0)); O += b
    if fuelle: b = rev([(r, fuelle - r * 1.1)] + [(r * (1.22 if i % 2 else 1.03), fuelle - r + 2 * r * i / 14) for i in range(15)] + [(r, fuelle + r * 1.1)], "inox", 18, zf(fuelle), 25); mover(b, (x, y, 0)); O.append(b)
    return O
def valvula(rf, ang, z, t, zn, m="aluminio", mc="plastico_rojo", s=0.0, cadena=True, off=0.0):
    """Boca de llenado o venteo con brida, cuerpo y tapa. t = radio de la brida."""
    p, n = _punto(rf, ang, s, z, off); O = [rev([(t, -t * .25), (t, t * .16), (t * .95, t * .20), (t * .66, t * .20), (t * .62, t * .30), (t * .62, t * .75), (t * .72, t * .80), (t * .72, t * .95)], m, 20, 0, 30), rev([(t * .72, t * .95), (t * .66, t * .98), (t * .66, t * 1.25), (t * .60, t * 1.32), (0, t * 1.34)], mc, 8, 0, 30), clavos(aro(t * .82, t * .20, 8, .2, "Z"), t * .085, t * .08, "acero", "hex", otro="laton", cada=[2], falta=[5] if t > .08 else [])]; hacia(O, p, n)
    if cadena: u = V3((0, 0, 1)).cross(n).normalized(); O.append(tubo("cd", [p + n * t * 1.15 + u * t * .60, p + n * t * .9 + u * t * 1.0 - V3((0, 0, t * .5)), p + n * t * .25 + u * t * 1.15 + V3((0, 0, -t * .1)), p + n * t * .06 + u * t * 1.12 + V3((0, 0, t * .3))], t * .035, "acero", 4, t * .3, seg=3))
    return Zc(O, zn)
def umbilical(rf, ang, z, w, h, zn, m="aluminio", sem=0, n=5):
    """Placa de umbilicales con acoples y conectores."""
    e = w * .07; k = w * .11; O = [chapa(rf, ang, z, w, h, e, m, w * .08, 6, 1, zn), clavos(contorno(rf, ang, z, w * .88, h * .86, 5, 4, 0, zn, e), w * .018, w * .014, "acero", "hex", otro="laton", cada=[4], falta=[9])]
    S = [(-.26, .16, 1.25, "aluminio_oro"), (.20, .16, 1.0, "acero"), (-.28, -.20, .8, "acero"), (-.02, -.20, .8, "aluminio_oro"), (.26, -.18, .95, "aluminio_negro")][:n]
    for u, v, f, mm in S: p, nn = _punto(rf, ang, u * w, z + v * h, e); q = k * f; O.append(Zc(hacia(rev([(q, 0), (q, q * .55), (q * .86, q * .68), (q * .70, q * .68), (q * .70, q * .30), (0, q * .30)], mm, 16, 0, 30), p, nn), zn))
    return O
def gajos(rf, n, z0, z1, m, a, h, zf, fase=0.0, tramos=8, remaches=None, r=.008):
    """Costuras longitudinales y sus remaches."""
    O = []
    for i in range(n):
        g = fase + TAU * i / n; O.append(costura(rf, g, z0, z1, m, a, h, zf, tramos))
        if remaches:
            S = []
            for t in lin(0, 1, remaches):
                z = mezcla(z0 + a, z1 - a * 2, t)
                for d in (-a * .30, a * .30): p, nn = _punto(rf, g, d, z, h * .8); S.append((p, nn, zf(z)))
            O.append(clavos(S, r, r * .55, "aluminio", "rem0", lados=5, otro="laton", cada=[(7 * i + 3) % len(S)]))
    return O
def anillo_junta(rf, z, w, e, m, zf, lados=64, bul=0, r=.01, tipo="hex", mb="acero", falta=(), otro="laton", cada=()):
    """Banda de union sobre r = rf(z), con bulones."""
    zc = zf(z); d = (rf(z + w / 2) - rf(z - w / 2)) / w if callable(rf) else 0; q = (lambda t: rf(z + t)) if callable(rf) else (lambda t: rf)
    O = [rev([(q(-w / 2) - .002, z - w / 2), (q(-w * .42) + e, z - w * .42), (q(w * .42) + e, z + w * .42), (q(w / 2) - .002, z + w / 2)], m, lados, zf if abs(d) > .04 else zc, 25)]
    if bul: O.append(clavos(aro(q(0) + e, z, bul, .03, zn=zc, d=d), r, r * .6, mb, tipo, otro=otro, cada=list(cada), falta=falta))
    return O
def base_nariz(R, m="aluminio", e=.03, h=.075, n=48, r=.010, mi="imprimacion", lados=64, p=.12, rw=None):
    """Aro de base de una nariz con el mamparo de cierre visto de abajo."""
    return [rev([(R - e, 0), (R - .010, 0), (R, .010), (R, h - .008), (R - .004, h)] + ([(rw - .003, h + .006)] if rw else []), m, lados, 0, 30), rev([(R - e, p), (R - e, 0)], mi, lados, 0), rev([(0, p), (R - e, p)], mi, lados, 0), clavos(aro(R, h * .52, n, .02, zn=0), r, r * .6, "acero", "hex", otro="laton", cada=[n // 5, n - 9], falta=[n // 2 + 3])] + [rad(caja("vi", (.7 * R, .03 * R, .05 * R), "aluminio", (0, 0, 0), 0), TAU * i / 6, R * .58, p - .015 * R, 0) for i in range(6)] + [rev([(.24 * R, p), (.24 * R, p - .045 * R), (.20 * R, p - .05 * R), (0, p - .05 * R)][::-1], "aluminio", 32, 0, 30)]
def lineal(L): return lambda z: min(1.0, max(0.0, z / L))
def rf_nariz(P): f = interp(P); return lambda z: max(1e-4, f(z))

# =============================================================== NARICES
def _piel(P, m, zf, lados=64, z0=None, z1=None, corr=0.0, golpes=None):
    Q = [(r + corr, z) for r, z in P if (z0 is None or z > z0 + 1e-6) and (z1 is None or z < z1 - 1e-6)]; f = interp(P)
    if z0 is not None: Q = [(f(z0) + corr, z0)] + Q
    if z1 is not None: Q = Q + [(f(z1) + corr, z1)]
    o = rev(Q, m, lados, zf, 50); return abollar(o, golpes) if golpes else o
@pieza("nariz_conica")
def nariz_conica(id):
    D, L = medidas(id); R = D / 2; zf = lineal(L); P = perfil_nariz("cono", R, L, 15, .13); rf = rf_nariz(P); zt = 5.10; g = [(5.3, 1.9, .5, .014), (1.9, 3.1, .35, .010)]
    P = sorted(set(P) | {(rf(z), z) for z in (1.6, 1.75, 2.0, 2.2, 2.95, 3.1, 3.25)}, key=lambda q: (q[1], -q[0]))
    O = base_nariz(R, e=.055, rw=rf(.075)) + [_piel(P, "librea", zf, 64, .075, zt, 0, g), rev([(rf(zt), zt), (rf(zt) - .006, zt), (rf(zt) - .006, zt + .012), (rf(zt + .02) + .003, zt + .02)] + [(r + .003, z) for r, z in P if z > zt + .1], "titanio", 48, zf, 40), rev([(rf(zt) - .004, zt - .002), (rf(zt) - .004, zt + .016)], "titanio_quemado", 48, zf(zt))]
    O += gajos(rf, 8, .10, zt - .03, "librea", .085, .0028, zf, .12, 5, 17, .0085)
    for z, b in ((1.70, 56), (3.25, 36)): O += anillo_junta(rf, z, .11, .005, "librea", zf, 64, b, .0085, "rem", "aluminio", (b // 3,), "laton", (4, b - 6))
    O += [clavos([(p, n, zf(.95)) for p, n in [_punto(rf, a, 0, .95, .004) for a in (.55, .55 + pi / 2, .55 + pi, .55 + 1.5 * pi)]], .014, .003, "hollin", "tapa")] + [chapa(rf, a, .95, .11, .11, .004, "aluminio_cepillado", .05, 3, 1, zf) for a in (.55, .55 + pi / 2, .55 + pi, .55 + 1.5 * pi)]
    O += tapa_registro(rf, .98, .62, .52, .58, .009, "pintura_vieja", .0095, 5, 6, zf) + [parche(rf, 5.25, 1.98, .62, .46, .006, "aluminio", .0095, 8, 6, zf, .04, falta=[3], otro="laton", cada=[10]), chapa(rf, .49, 2.38, .50, .58, .0028, "imprimacion", .06, 5, 3, zf), chapa(rf, 2.7, .95, .55, .42, .0028, "pintura_vieja", .05, 5, 2, zf)]
    # tubo de Pitot y tira pararrayos
    O += [Zc([rev([(.030, L - .02), (.024, L + .015), (.013, L + .03), (.013, L + .20), (.010, L + .215), (.006, L + .215), (.006, L + .10)], ["titanio", "titanio", "acero", "acero", "acero", "hollin"], 16, 1, 40)], 1), costura(rf, 2.15, .12, zt - .1, "cobre", .028, .004, zf, 5)]
    O += [cals("no_tocar", rf, .55 + .10, .82, .065, 0, zf), cals("serie_4", rf, .72, 1.45, .13, 0, zf), cals("inspeccion", rf, 1.30, .62, .15, .05, zf), cals("saltado_1", rf, .85, 3.7, .42, 0, zf), cals("negro_chorreado_0", rf, .98, .24, .30, 0, zf), cals("izar", rf, .50, 1.14, .15, 0, zf), cals("rasponazo_2", rf, .55, 2.95, .34, .7, zf)]
    return pz(id, O, ao=.6)
@pieza("nariz_ogival")
def nariz_ogival(id):
    D, L = medidas(id); R = D / 2; zf = lineal(L); P = perfil_nariz("ojiva", R, L, 22, .17); rf = rf_nariz(P); zt = 6.25; g = [(5.0, 2.6, .6, .016), (1.2, 4.3, .4, .010)]; P = sorted(set(P) | {(rf(z), z) for z in (2.1, 2.35, 2.6, 2.85, 3.1, 4.0, 4.2, 4.4, 4.6)}, key=lambda q: (q[1], -q[0]))
    O = base_nariz(R, rw=rf(.075)) + [_piel(P, "librea", zf, 64, .075, zt, 0, g), rev([(rf(zt), zt), (rf(zt) - .006, zt), (rf(zt) - .006, zt + .014), (rf(zt + .024) + .003, zt + .024)] + [(r + .003, z) for r, z in P if z > zt + .08], "aluminio_cepillado", 48, zf, 40)]
    O += gajos(rf, 6, .10, zt - .03, "librea", .095, .003, zf, .30, 12, 20, .009)
    for z, b in ((1.45, 60), (3.55, 48), (5.35, 24)): O += anillo_junta(rf, z, .10, .005, "librea", zf, 64, b, .0085, "rem", "aluminio", (b // 4,), "laton", (6, b - 11))
    # tomas estaticas, puerta de servicio con cerrojos, venteo con persiana
    for a in (.9, .9 + pi / 2, .9 + pi, .9 + 1.5 * pi): O += [chapa(rf, a, .55, .12, .12, .004, "aluminio_cepillado", .055, 3, 1, zf), clavos([(*_punto(rf, a, d, .55 + e_, .004), zf(.55)) for d, e_ in ((0, 0), (-.03, 0), (.03, 0), (0, .03), (0, -.03))], .008, .002, "hollin", "tapa")]
    O += tapa_registro(rf, .42, .82, .60, .74, .010, "librea", .010, 5, 7, zf) + [clavos([(*_punto(rf, .42, .235, .82 + d, .010), zf(.82 + d)) for d in (-.22, .22)], .024, .012, "acero", "allen")]
    O += [chapa(rf, 2.45, .75, .46, .30, .012, "aluminio", .03, 4, 1, zf)] + [chapa(rf, 2.45, .75 + d, .36, .030, .024, "aluminio_negro", .008, 3, 1, zf(.75)) for d in (-.09, -.03, .03, .09)]
    O += [parche(rf, 4.95, 2.65, .70, .50, .006, "aluminio", .010, 9, 6, zf, -.05, falta=[5], otro="laton", cada=[12]), chapa(rf, .85, 2.3, .64, .48, .003, "imprimacion", .07, 6, 3, zf), chapa(rf, .10, 4.4, .40, .55, .003, "pintura_vieja", .05, 4, 4, zf), cinta(rf, 1.35, 1.95, .42, .055, "cinta_plata", .0012, zf(1.95), .12, 6, 1, 3)]
    O += [Zc(rev([(.05, L - .012), (.040, L + .02), (.018, L + .035), (.018, L + .10), (.010, L + .125), (0, L + .13)], "acero", 16, 1, 40), 1)]
    O += [cals("serie_0", rf, .72, 1.75, .15, 0, zf), cals("mira", rf, .74, 3.05, .30, 0, zf), cals("no_tocar", rf, .98, .40, .065, 0, zf), cals("negro_chorreado_1", rf, 2.45, .38, .42, 0, zf), cals("oxido_chorreado_1", rf, .42, .28, .30, 0, zf), cals("saltado_2", rf, .55, 4.75, .5, 0, zf), cals("rasponazo_1", rf, 1.15, 3.2, .40, .9, zf)]
    return pz(id, O, ao=.6)
@pieza("nariz_haack")
def nariz_haack(id):
    D, L = medidas(id); R = D / 2; zf = lineal(L); P = perfil_nariz("haack", R, L, 34); rf = rf_nariz(P); za_, zb_, zt = .62, 6.7, 7.62; O = base_nariz(R, "aluminio_cepillado", .035, .075, 56, .010, "carbono_mate", rw=rf(.075))
    O += [_piel(P, "carbono", zf, 64, .075, za_), _piel(P, "librea", zf, 64, za_, zb_, .0018, [(5.2, 2.9, .5, .010)]), _piel(P, "carbono", zf, 64, zb_, zt), rev([(rf(zt), zt), (rf(zt) - .006, zt), (rf(zt) - .006, zt + .012), (rf(zt + .02) + .003, zt + .02)] + [(r + .003, z) for r, z in P if z > zt + .03 and r > 0] + [(0, L)], "carbono_carbono", 40, zf, 50)]
    for z in (za_, zb_): O.append(rev([(rf(z) - .001, z - .012), (rf(z) + .0045, z - .004), (rf(z) + .0045, z + .004), (rf(z) - .001, z + .012)], "librea", 64, zf(z), 40))
    # medias cascaras coladas: dos juntas largas con tapajuntas, tornillos rasantes
    O += [costura(lambda z: rf(z) + .0015, a, .10, zb_ - .02, "librea", .16, .004, zf, 16) for a in (.20, .20 + pi)] + [clavos([(*_punto(rf, a, d, z, .0045), zf(z)) for a in (.20, .20 + pi) for z in lin(.8, zb_ - .3, 16) for d in (-.045, .045)], .011, .0012, "aluminio_negro", "tapa", otro="laton", cada=[9, 40], falta=[21])]
    # toma tipo NACA, ventana de radio, tapas ovaladas
    O += [chapa(rf, .78, 1.35, .30, .66, .0045, "aluminio_negro", .14, 5, 3, zf), chapa(rf, .78, 1.24, .19, .36, .006, "hollin", .09, 4, 2, zf), chapa(rf, 1.42, 3.9, .46, .80, .004, "fibra_vidrio", .22, 6, 4, zf), clavos(contorno(rf, 1.42, 3.9, .34, .70, 3, 7, 0, zf, .004), .009, .002, "aluminio", "tapa", otro="laton", cada=[4])]
    O += tapa_registro(rf, 2.6, 1.2, .50, .50, .007, "librea", .009, 4, 4, zf) + [chapa(rf, .55, .33, .42, .24, .0035, "fibra_vidrio", .05, 6, 1, zf), chapa(rf, 5.25, 2.95, .72, .60, .003, "carbono_mate", .10, 7, 4, zf), chapa(rf, 5.25, 2.95, .95, .82, .0018, "imprimacion", .12, 8, 5, zf), costura(lambda z: rf(z) + .002, 3.6, .15, 7.3, "cobre", .030, .004, zf, 18)]
    O += [clavos([(*_punto(rf, a, 0, .40, .001), zf(.4)) for a in (1.1, 1.1 + pi / 2, 1.1 + pi, 1.1 + 1.5 * pi)], .013, .002, "hollin", "tapa"), cals("no_tocar", rf, 1.0, .46, .060, 0, zf, sep=.0058), cals("serie_8", rf, .60, 2.35, .16, 0, zf, sep=.0058), cals("aprobado", rf, 2.6, .80, .13, .08, zf, sep=.0058), cals("hollin_0", rf, .7, 7.05, .5, 0, zf, sep=.0058), cals("saltado_0", rf, .35, 5.2, .5, 0, zf, sep=.0058), cals("rasponazo_0", rf, 1.0, 3.1, .36, .5, zf, sep=.0058), cals("negro_chorreado_0", rf, .78, .84, .34, 0, zf, sep=.0058)]
    return pz(id, O, ao=.6)
def cordon_rf(rf, z, m, a=.02, h=.004, zn=0.0, lados=64, arco=None):
    """Cordon circunferencial apoyado sobre una pared inclinada r = rf(z): domos, esferas, conos."""
    zi = zn(z) if callable(zn) else zn; d = a / 2 * max(.15, _punto(rf, 0, 0, z)[1].x); p = [_punto(rf, 0, 0, z + t * d, o)[0] for t, o in ((-1, -h * .15), (-.44, h * .8), (0, h), (.44, h * .8), (1, -h * .15))]; p = [(q.x, q.z) for q in (p if lados < 64 else p[::2])]
    if arco: g = TAU / lados; i0, i1 = round(arco[0] / g), round(arco[1] / g); return rev(p, m, max(1, i1 - i0), zi, 60, ang=(i0 * g, max(i1, i0 + 1) * g))
    return rev(p, m, lados, zi, 60)
def rf_domo(R, z, h): return lambda q: R * math.sqrt(max(1e-6, 1 - ((q - z) / h) ** 2))
def _anillos_inox(rf, Z, zf, n, m="librea_inox", a=.05, h=.0045, fase=0.0, tramos=2, mt="inox_usado"):
    """Costuras de una virola de acero: circunferenciales y verticales corridas de anillo a anillo."""
    O = [cordon_rf(rf, z, mt if i % 3 == 1 else m, a, h, zf) for i, z in enumerate(Z[1:-1])]
    for i in range(len(Z) - 1):
        for k in range(n): O.append(costura(rf, fase + TAU * (k + (.5 if i % 2 else 0) + .13 * (i % 3)) / n, Z[i] + .01, Z[i + 1] - .01, mt if (i + k) % 4 == 2 else m, a, h, zf, tramos))
    return O
@pieza("nariz_acero")
def nariz_acero(id):
    D, L = medidas(id); R = D / 2; zf = lineal(L); P = perfil_nariz("ojiva", R, L, 24, 1.05); rf = rf_nariz(P); Z = [.09, 1.9, 3.72, 5.5, 7.2, 8.8, 10.3, 11.75]; g = [(5.1, 2.8, .9, .030), (.5, 4.6, .8, .026), (1.5, 6.4, .7, .022), (2.6, 1.2, .8, .024)]
    P = sorted(set(P) | {(rf(z), z) for z in Z + [2.4, 2.8, 3.2, 4.2, 4.6, 5.0, 6.0, 6.4, 6.8]}, key=lambda q: (q[1], -q[0]))
    O = base_nariz(R, "inox", .04, .09, 72, .014, "inox_usado", p=.16, rw=rf(.09)) + [_piel(P, "librea_inox", zf, 64, .09, None, 0, g)] + _anillos_inox(rf, Z, zf, 5, a=.06, h=.006, fase=.35, tramos=3) + [cordon_rf(rf, Z[-1] + .035, "titanio_quemado", .07, .006, zf)]
    O += [costura(rf, .2 + TAU * i / 12, Z[-1] + .03, L - .30, "librea_inox", .05, .005, zf, 7) for i in range(12)] + [Zc(rev([(rf(L - .30) + .004, L - .31), (rf(L - .29) + .012, L - .29), (rf(L - .06) + .012, L - .06), (.10, L + .010), (0, L + .012)], "inox_usado", 40, 1, 50), 1)]
    # orejas de izaje, venteo, registro, placas de refuerzo con tinte de calor
    for a in (.62, .62 + pi): O += [chapa(rf, a, 8.05, .62, .52, .016, "inox_usado", .10, 4, 2, zf), rad(placa("or", [(-.02, -.20), (.10, -.16), (.17, 0), (.10, .16), (-.02, .20)], .05, "inox_usado", "XZ", .006, [[(.095 + .045 * math.cos(t), .045 * math.sin(t)) for t in lin(0, TAU, 13)[:-1]]]), a, rf(8.05) + .01, 8.05, zf(8.05), -.30)]
    O += tapa_registro(rf, .95, 1.02, .85, 1.05, .016, "inox_usado", .016, 6, 8, zf) + [chapa(rf, 5.05, 2.85, 1.25, .95, .008, "inox_usado", .14, 8, 4, zf, .04), chapa(rf, .28, 4.75, .80, .62, .007, "librea_inox", .30, 7, 4, zf), chapa(rf, .28, 4.75, .85, .67, .004, "titanio_quemado", .33, 7, 4, zf)] + valvula(rf, 1.45, 5.0, .20, zf(5), "inox", "hollin", 0, False)
    O += [cals("quemadura_0", rf, .55, 3.70, .7, 0, zf, sep=.008), cals("izar", rf, .62, 7.45, .30, 0, zf), cals("serie_2", rf, .80, 2.75, .36, 0, zf), cals("no_pisar", rf, .45, 1.55, .16, 0, zf), cals("oxido_chorreado_0", rf, .62, 6.75, 1.1, 0, zf), cals("oxido_chorreado_2", rf, 1.2, 3.1, 1.0, 0, zf), cals("negro_chorreado_1", rf, 1.45, 4.25, 1.2, 0, zf), cals("mano", rf, 1.15, .75, .17, .3, zf), cals("hollin_1", rf, .5, 11.0, 1.2, 0, zf)]
    return pz(id, O, ao=1.0, extra=dict(_pareja=True))
class Oblicua:
    """Superficie de punta corrida: cada seccion es un circulo con el centro desplazado en x."""
    def __init__(s, rf, cx): s.rf, s.cx = rf, cx
    def __call__(s, z): return s.rf(z)
    def p0(s, a, z): return V3((s.cx(z) + s.rf(z) * math.cos(a), s.rf(z) * math.sin(a), z))
    def punto(s, ang, d, z, off=0.0):
        a = ang + d / max(s.rf(z), 1e-4); e = 2e-3; p = s.p0(a, z); n = (s.p0(a + e, z) - s.p0(a - e, z)).cross(s.p0(a, z + e) - s.p0(a, z - e)).normalized(); return p + n * off, n
@pieza("nariz_acelerador")
def nariz_acelerador(id):
    D, L = medidas(id); R = D / 2; zf = lineal(L); P = perfil_nariz("ojiva", R, L, 20, .15); rf0 = rf_nariz(P); k = .80; ob = Oblicua(rf0, lambda z: -(R - rf0(z)) * k); zt = 2.62; Z = sorted({.06, .3, .6, .9, 1.2, 1.5, 1.75, 2.0, 2.2, 2.4, zt}); n = 64
    fila = lambda z, o=0.0: [tuple(ob.punto(TAU * i / n, 0, z, o)[0]) for i in range(n)]; O = base_nariz(R, "aluminio", .022, .06, 36, .0075, p=.09, rw=R - .0005) + [sup([fila(z) for z in Z], "librea", zf, True, 50)]
    ca = [(math.cos(t), math.sin(t)) for t in lin(0, pi / 2, 6)]; zc = lambda q: zt + .014 + (L - zt - .014) * q; tip = [fila(zt, -.006), fila(zt + .012, -.006), fila(zt + .02, .003)] + [[tuple(ob.p0(TAU * i / n, z) + V3((0, 0, 0))) for i in range(n)] for z in lin(zt + .10, L - .012, 5)] + [[(ob.cx(L), 0, L)] * n]; O.append(sup(tip, "aluminio_cepillado", zf, True, 50))
    # la cara que da al nucleo es casi recta; costuras, junta media y remaches
    O += gajos(ob, 5, .09, zt - .03, "librea", .055, .0022, zf, pi / 5, 9, 15, .0058)
    for z in (1.05, 1.95): O.append(sup([[tuple(ob.punto(TAU * i / n, 0, z + d, o)[0]) for i in range(n)] for d, o in ((-.035, -.001), (-.030, .0035), (.030, .0035), (.035, -.001))], "librea", zf(z), True, 25)); O.append(clavos([(*ob.punto(TAU * i / 34 + .03, 0, z, .0035), zf(z)) for i in range(34)], .0060, .0036, "aluminio", "rem", otro="laton", cada=[5, 28], falta=[13]))
    O += tapa_registro(ob, .55, .52, .34, .40, .007, "pintura_vieja", .0068, 4, 5, zf) + [parche(ob, 5.2, 1.45, .36, .28, .0045, "aluminio", .0062, 6, 5, zf, .05, falta=[2], otro="laton", cada=[9]), chapa(ob, 1.47, 1.50, .34, .28, .002, "imprimacion", .04, 5, 3, zf), cinta(ob, .12, 1.66, .26, .034, "cinta_plata", .0030, zf(1.66), .1, 5, 1, 2)]
    # baliza de separacion y carcasa de cables
    O += [costura(ob, 1.9, .10, 2.30, "librea", .10, .022, zf, 9), clavos([(*ob.punto(1.9, 0, z, .022), zf(z)) for z in lin(.25, 2.2, 8)], .0062, .004, "acero", "allen", otro="laton", cada=[3])]
    p, nn = ob.punto(.1, 0, 2.28, 0); O += Zc([hacia(rev([(.050, -.01), (.050, .008), (.040, .014), (.034, .040), (.020, .056), (0, .060)], ["aluminio", "aluminio", "aluminio", "vidrio_oscuro", "vidrio_oscuro"], 18, 0, 40), p, nn)], zf(2.28))
    O += [cals("serie_1", ob, .95, .92, .075, 0, zf, sep=.001), cals("flecha", ob, .94, 1.60, .24, pi / 2, zf, sep=.001), cals("inspeccion", ob, 1.15, .35, .10, -.05, zf, sep=.001), cals("saltado_1", ob, .95, 2.15, .22, 0, zf, sep=.001), cals("rasponazo_0", ob, .30, 1.30, .18, .6, zf, sep=.001), cals("negro_chorreado_0", ob, .55, .24, .16, 0, zf, sep=.001)]
    return pz(id, O, ao=.35)
@pieza("nariz_roma")
def nariz_roma(id):
    D, L = medidas(id); R = D / 2; zf = lineal(L); rn = .34; hb = .30  # banda pintada, cono y casquete esferico
    th = math.radians(24); rt = rn * math.cos(th); zc = L - rn; zt = zc + rn * math.sin(th); P = [(R, hb), (R - .002, hb + .02)] + [(mezcla(R - .004, rt, t), mezcla(hb + .05, zt, t)) for t in lin(0, 1, 7)] + [(rn * math.cos(t), zc + rn * math.sin(t)) for t in lin(th, pi / 2, 9)[1:]]; rf = rf_nariz([(R, 0)] + P)
    O = base_nariz(R, "aluminio", .02, .05, 30, .0068, p=.08) + [rev([(R - .004, .05), (R, .054), (R, hb - .020), (R - .005, hb - .016), (R - .005, hb - .004), (R - .012, hb - .002)], "librea", 64, zf, 30), rev([(R - .012, hb - .002)] + P[:9], "ablativo", 64, zf, 50), rev(P[8:], "ablativo_quemado", 64, zf, 60)]
    # tapones del ablativo en circulos, ventana de antena, sellos entre paños
    for z, m in ((.42, 20), (.58, 18), (.74, 14)): O.append(clavos([(*_punto(rf, TAU * i / m + z * 3, 0, z, 0), zf(z)) for i in range(m)], .017, .0022, "corcho", "tapa", otro="ablativo_quemado", cada=[3, 8, 13]))
    O += [costura(rf, .3 + TAU * i / 6, hb + .01, zt - .02, "goma_roja" if i == 2 else "hollin", .010, .0012, zf, 5) for i in range(6)] + [cordon_rf(rf, zt, "hollin", .014, .0018, zf)]
    O += [chapa(rf, .72, .50, .17, .13, .0040, "ablativo_quemado", .03, 4, 2, zf), chapa(rf, .72, .50, .13, .09, .0060, "vidrio_oscuro", .02, 4, 2, zf), chapa(rf, 2.0, .62, .12, .15, .0025, "corcho", .03, 4, 3, zf), chapa(rf, 5.4, .46, .19, .12, .0025, "espuma_rosa", .03, 5, 2, zf)]
    q = random.Random(4)  # carbonizado que chorrea desde la punta
    for i in range(15): k = i % 5 in (1, 4); h = q.uniform(.14, .22) if k else q.uniform(.26, .46); O.append(cals(("negro_chorreado_0", "hollin_1", "negro_chorreado_1", "negro_chorreado_0", "hollin_0")[i % 5], rf, TAU * i / 15 + q.uniform(-.10, .10), zt + .012 - h * .44, h, pi if k else q.uniform(-.06, .06), zf, h * (1.5 if k else q.uniform(.55, .9)), sep=.0016 + .0003 * (i % 4)))
    O += [clavos(aro(R, .19, 28, .05, zn=zf(.19)), .0062, .004, "acero", "allen", otro="laton", cada=[4, 21], falta=[11])] + tapa_registro(R, 1.15, .165, .17, .12, .005, "pintura_vieja", .0055, 3, 3, zf(.165)) + [clavos([(*_punto(R, a, 0, .13, 0), zf(.13)) for a in (.45, .45 + pi / 2, .45 + pi, .45 + 1.5 * pi)], .010, .002, "hollin", "tapa")]
    O += [cal("no_tocar", R, .20, .165, .034, 0, zf(.165)), cal("serie_9", R, .72, .235, .036, 0, zf(.235)), cal("cuidado_caliente", R, .72, .135, .060, 0, zf(.135)), cal("quemadura_1", R, 1.9, .24, .16, 0, zf(.24)), cal("hollin_0", R, .3, .245, .12, 0, zf(.245))]
    return pz(id, O, ao=.28)
@pieza("aguja_aerodinamica")
def aguja_aerodinamica(id):
    D, L = medidas(id); R = D / 2; z0, z1 = .46, L - .16; zf = lambda z: min(1, max(0, (z - z0) / (z1 - z0))); dom = lambda z: R * math.cos(math.asin(min(.99, max(0, (z - .05) / .30)))) ** .8
    O = base_nariz(R, "aluminio", .016, .045, 20, .0055, p=.06, rw=R - .004) + [rev([(R - .004, .045), (R, .050)] + [(R * math.cos(t) ** .8 if t < 1.2 else .085, .05 + .30 * math.sin(t)) for t in lin(.12, 1.18, 9)] + [(.092, .352)], "librea", 48, 0, 50), rev([(.092, .352), (.098, .356), (.098, .400), (.088, .408), (.074, .408), (.074, .455), (.071, .46), (.058, .462)], "titanio", 32, 0, 30), clavos(aro(.098, .378, 8, .2, zn=0), .0075, .005, "acero", "allen", otro="laton", cada=[2], falta=[5])]
    # tramos telescopicos con collares
    T = [(.060, .40, .92), (.046, .90, 1.42), (.033, 1.40, 1.90)]
    for i, (r, a, b) in enumerate(T):
        O.append(rev([(r, a), (r, mezcla(a, b, .5)), (r, b)], ["librea", "librea"] if i == 0 else ["titanio", "titanio"], 24, zf, 40)); q = b; rn = r * 1.22; O += [rev([(r, q - .045), (rn, q - .040), (rn, q - .004), (r * .98, q), (T[i + 1][0] if i < 2 else r * .8, q + .002)], "aluminio_oro" if i % 2 else "titanio_quemado", 24, zf(q), 30), clavos(aro(rn, q - .022, 6, .3 * i, zn=zf(q)), r * .11, r * .06, "acero", "allen")]
    for r, a, b in T[:1]: O += [cinta(r, 1.0, .66, .10, .035, "cinta_plata", .0006, zf(.66), .1, sem=2)]
    O += [rev([(.028, 1.89), (.028, L - .150)], "acero", 20, zf, 40), rev([(.028, L - .150), (.040, L - .145), (.055, L - .120), (.060, L - .098)], "titanio_quemado", 24, 1, 40), rev([(.060, L - .098), (.150, L - .086), (.158, L - .078), (.158, L - .068)], "titanio", 40, 1, 30), rev([(.158, L - .068), (.156, L - .060), (.142, L - .036), (.112, L - .016), (.065, L - .003), (0, L)], ["carbono_carbono"] * 2 + ["ablativo_quemado"] * 3, 40, 1, 60), clavos(aro(.110, L - .0905, 8, .2, "-Z", 1), .0062, .004, "acero", "hex", otro="laton", cada=[1])]
    for i in range(4): O.append(Zc(rad(placa("re", [(0, 0), (.115, .205 - .235), (.115, .222 - .235), (.0, .120)], .008, "librea", "XZ"), TAU * i / 4 + .4, .088, .335), 0))
    O += [chapa(dom, 1.9, .12, .12, .07, .003, "pintura_vieja", .01, 4, 3, 0), cal("no_tocar", R, .72, .085, .024, 0, 0, sep=.0012), cal("rayas", .060, .70, .60, .040, 0, zf(.6)), cal("hollin_1", .060, .9, .80, .09, 0, zf(.8)), cals("precaucion", dom, .35, .17, .062, 0, 0, sep=.0008)]
    return pz(id, O, ao=.15)

# --- cofias
def media(P, m, zf, lados=36, suave=50, alreves=False, **k):
    """Medio torno del lado +X con la UV en metros."""
    o = rev(P, m, lados, zf, suave, ang=(-pi / 2 + k.pop("luz", 0), pi / 2 - k.pop("luz2", 0)), **k); uv = o.data.uv_layers.active; a = np.empty(len(o.data.loops) * 2, np.float32); uv.data.foreach_get("uv", a); a[::2] *= .5; uv.data.foreach_set("uv", a); return o
def _cofia(id, P, zcil, zoj, zb, zr, cos):
    """P: perfil exterior completo; zcil: fin del cilindro; zoj: zona ahi. zb: base de la mitad; zr: radio(z)."""
    D, L = medidas(id); R = D / 2; rf = rf_nariz(P); e = .055; zf = lambda z: 0 if z <= zb else (zoj * (z - zb) / (zcil - zb) if z < zcil else min(1, zoj + (1 - zoj) * (z - zcil) / (L - zcil))); Rm = max(r for r, _ in P)
    # malla fija: aro base con canal de separacion, empujadores y bulones
    F = [rev([(R - .075, 0), (R - .012, 0), (R, .012), (R, zb - .105), (R - .012, zb - .098), (R - .012, zb - .072), (R, zb - .065), (R, zb - .006), (R - .010, zb - .003), (R - .075, zb - .003)], ["aluminio", "aluminio", "librea", "librea", "aluminio_negro", "librea", "librea", "librea", "aluminio"], 72, 0, 30), rev([(R - .075, zb - .003), (R - .075, 0)], "imprimacion", 72, 0), rev([(R - .16, .040), (R - .075, .040)], "aluminio", 72, 0), rev([(R - .075, .060), (R - .16, .060)], "aluminio", 72, 0), rev([(R - .16, .060), (R - .16, .040)], "aluminio", 72, 0)]
    F += [clavos(aro(R, .055, 72, .02, zn=0), .012, .007, "acero", "hex", otro="laton", cada=[11, 50], falta=[32]), clavos(aro(R, zb - .035, 48, .05, zn=0), .009, .005, "aluminio", "rem", otro="laton", cada=[20])]
    for i in range(8): a = TAU * (i + .5) / 8; F += Zc([rad([cano(0, 0, .030, .058, zb + .10, "acero", 14), cano(0, 0, .042, .058, .16, "aluminio_oro", 14)], a, R - .125, 0)], 0)
    F += umbilical(R, 2.2, zb * .46, .52, zb * .46, 0) + [cal("precaucion", R, .30, zb * .42, zb * .36, 0, 0), cal("serie_5", R, .74, zb * .45, .10, 0, 0), chapa(R, 5.2, zb * .45, .42, zb * .36, .004, "pintura_vieja", .03, 5, 1, 0), cal("rayas", R + .0005, 1.45, zb - .035, .050, 0, 0), cal("oxido_chorreado_1", R, 2.2, zb * .14, .10, 0, 0)]
    # mitad: piel, borde de cierre con riel, interior acolchado con costillas
    Q = [(R - .016, zb), (R - .003, zb + .004)] + [q for q in P if q[1] > zb + .02]; Q = sorted(Q, key=lambda q: (q[1], -q[0])); g = cos.get("golpes", []); lz = .0012; M = [abollar(media(Q, "librea", zf, 40), g)]
    ri = lambda z: max(.02, rf(z) - e / max(.45, math.cos(math.atan(abs(rf(z + .05) - rf(max(zb, z - .05))) / .1)))); zi = sorted(set(lin(zb, zcil, 7)) | set(lin(zcil, L - .22, 9)) | set(cos.get("quiebres", []))); M.append(media([(ri(z), z) for z in zi[::-1]], "manta", zf, 32)); M.append(media([(ri(zb), zb), (R - .016, zb)], "aluminio", zf, 40, 30)); M.append(media([(0, L - .22), (ri(L - .22), L - .22)], "manta", zf, 32)); M.append(sup([[(0, k * rf(z), z) for k in (1, .5, 0, -.5, -1)] for z in (L - .22, L - .17, L - .12, L - .07, L - .03, L - .004)], "aluminio", zf, suave=30))
    for s in (1, -1):  # cara del corte
        F2 = [[(0, s * (ri(z) - .055), z), (0, s * (rf(z) - .001), z)] for z in zi]; o = sup(F2, "aluminio", zf, suave=30, alreves=s > 0); M.append(o)
        rl = [[(x, s * (ri(z) + dy), z) for x, dy in ((.0, -.055), (.075, -.055), (.075, .004))] for z in zi]; o = sup(rl, "aluminio_cepillado", zf, suave=25, alreves=s < 0); M.append(o)
        S = [(V3((.040, s * (ri(z) - .055), z)), V3((0, -s, 0)), zf(z)) for z in lin(zb + .2, L - 1.6, 26)]; M.append(clavos(S, .012, .008, "acero", "hex", otro="laton", cada=[7, 19], falta=[13]))
        for z in lin(zb + .9, zcil - .4, 4): M += Zc([caja("pe", (.13, .09, .20), "aluminio_negro", (.075, s * (ri(z) - .10), z), .01, 1), tubo("pi", [(.075, s * (ri(z) - .10), z + .05), (.004, s * (ri(z) - .10), z + .05)], .026, "acero", 12)], zf(z))
    # tapajuntas exterior sobre el corte y casquete de punta
    for s in (1, -1): M.append(sup([[tuple(_punto(rf, s * pi / 2, -s * d, z, o)[0]) for d, o in ((lz, -.002), (lz, .010), (.050, .010), (.062, -.001))] for z in [zb + .05] + lin(zb + .3, zcil, 5) + lin(zcil, L - .45, 9)[1:]], "librea", zf, suave=30, alreves=s > 0))
    zt = L - .52; M.append(media([(rf(zt) + .001, zt), (rf(zt) + .009, zt + .008)] + [(r + .009, z) for r, z in P if zt + .03 < z < L - .001] + [(0, L)], cos.get("punta", "titanio"), zf, 28))
    # costillas y larguerillos sobre el acolchado
    zz = lin(zb + .75, zcil - .15, 5) + lin(zcil + .55, L - 2.0, 4)
    for z in zz: r = ri(z); M.append(media([(r + .004, z + .030), (r - .050, z + .026), (r - .050, z - .026), (r + .004, z - .030)], "aluminio", lambda q, v=zf(z): v, 32, 25, luz=.035, luz2=.035))
    for i in range(7):
        a = -pi / 2 + pi * (i + .5) / 7; M.append(sup([[tuple(_punto(ri, a, d, z, o)[0]) for d, o in ((-.028, .003), (-.022, -.030), (.022, -.030), (.028, .003))] for z in [zb + .10] + lin(zb + .75, zcil, 4) + lin(zcil, L - 1.6, 6)[1:]], "aluminio", zf, suave=25, alreves=True))
    q = random.Random(7); B = []  # botones del acolchado
    for i, z in enumerate(lin(zb + .35, L - 2.4, 15)):
        for k in range(7): a = -pi / 2 + pi * (k + (.25 if i % 2 else .75)) / 7; p, n = _punto(ri, a, 0, z, -.002); B.append((p, -n, zf(z)))
    M.append(clavos(B, .022, .008, "plastico_gris", "rem0", lados=6, otro="laton", cada=[31]))
    M += cos["extra"](rf, zf, ri); return [pz(id, F, [("mitad0", (0, 0, 0)), ("mitad1", (0, 0, 0), Quaternion((0, 0, 1), pi))], ao=.30, extra=dict(zonas=dict(mitad0=0, mitad1=0))), sub(id + "__mitad", M, ao=.8, largo=L)]
def _detalle_cofia(rf, zf, ri, zcil, zb, L):
    """Puertas de acceso, venteos, corcho, sensores y huellas de uso de la media cascara."""
    M = []; za_ = mezcla(zb, zcil, .20); M += tapa_registro(rf, .62, za_, .78, .92, .012, "librea", .011, 6, 7, zf) + [clavos([(*_punto(rf, .62, .30, za_ + d, .012), zf(za_)) for d in (-.3, 0, .3)], .024, .010, "acero", "allen"), cal("no_abrir", rf(za_), .62, za_ - .05, .20, 0, zf(za_), sep=.016)]
    M += tapa_registro(rf, -.75, mezcla(zb, zcil, .62), .60, .60, .010, "pintura_vieja", .010, 5, 5, zf)
    for a in (-1.18, -.28, .18, 1.12): z = mezcla(zb, zcil, .43); M += [chapa(rf, a, z, .34, .22, .010, "aluminio", .04, 4, 1, zf)] + [chapa(rf, a, z + d, .26, .034, .022, "aluminio_negro", .01, 2, 1, zf(z)) for d in (-.055, 0, .055)] + [cals("negro_chorreado_%d" % (0 if a < 0 else 1), rf, a, z - .42, .55, 0, zf)]
    for t in (.33, .80): z = mezcla(zb, zcil, t); M += [media([(rf(z) - .001, z - .055), (rf(z) + .005, z - .047), (rf(z) + .005, z + .047), (rf(z) - .001, z + .055)], "librea", lambda q, v=zf(z): v, 40, 25), clavos([(*_punto(rf, a, 0, z + d, .005), zf(z)) for a in lin(-1.48, 1.48, 30) for d in (-.024, .024)], .0085, .005, "aluminio", "rem", otro="laton", cada=[9, 44], falta=[27])]
    z = mezcla(zcil, L, .55); M += [chapa(rf, a, z, .50, .9, .008, "corcho", .10, 5, 4, zf) for a in (-.9, .75)] + [parche(rf, -.35, mezcla(zb, zcil, .84), .80, .58, .007, "aluminio", .0105, 8, 6, zf, .04, falta=[4], otro="laton", cada=[11]), chapa(rf, .95, mezcla(zb, zcil, .66), 1.0, .72, .003, "imprimacion", .1, 7, 1, zf), cinta(rf, .20, mezcla(zb, zcil, .85), .62, .07, "cinta_plata", .0016, zf(mezcla(zb, zcil, .85)), .1, 6, 1, 5)]
    M += [cals("serie_3", rf, .62, mezcla(zb, zcil, .55), .24, 0, zf, sep=.003), cals("fragil", rf, -.55, mezcla(zb, zcil, .24), .46, .02, zf, sep=.003), cals("izar", rf, .25, mezcla(zb, zcil, .92), .26, 0, zf, sep=.003), cals("saltado_2", rf, .4, mezcla(zcil, L, .3), .8, 0, zf, sep=.003), cals("rasponazo_1", rf, .85, mezcla(zb, zcil, .75), .6, .6, zf, sep=.003)]
    # interior: panel de etiqueta y cableado
    zc = mezcla(zb, zcil, .5); cb = lambda a: [tuple(_punto(ri, a + .03 * math.sin(z * 1.7), 0, z, -.045)[0]) for z in lin(zb + .2, zcil, 7)]
    M += [tubo("cb", cb(.35), .014, "plastico_naranja", 6, zonas=[zf(z) for z in lin(zb + .2, zcil, 7)]), tubo("cb", cb(.31), .011, "goma", 6, zonas=[zf(z) for z in lin(zb + .2, zcil, 7)]), Zc(rad(caja("ca", (.12, .42, .30), "aluminio_negro", (0, 0, 0), .015, 1), .33, ri(zcil) - .08, zcil - .1), zf(zcil - .1))]
    return M
@pieza("cofia")
def cofia(id):
    D, L = medidas(id); R = D / 2; zb, zc = .42, 8.1; P = [(R, 0), (R, zb), (R, 1.6), (R, 3.1), (R, 4.6), (R, 6.1), (R, 7.2)] + perfil_nariz("ojiva", R, L - zc, 15, .42, zc); P = sorted(set(P), key=lambda q: (q[1], -q[0]))
    return _cofia(id, P, zc, .75, zb, None, dict(golpes=[(-.9, 5.4, .7, .014), (.35, 3.0, .6, .010)], extra=lambda rf, zf, ri: _detalle_cofia(rf, zf, ri, zc, zb, L)))
@pieza("cofia_ancha")
def cofia_ancha(id):
    D, L = medidas(id); R = D / 2; Rw = R * pieza_cat(id)["x"]["ancho"]; zb, zc = .38, 8.3; P = [(R, 0), (R, zb), (R, zb + .10), (R + .03, zb + .22), (Rw - .03, 1.95), (Rw, 2.12), (Rw, 3.4), (Rw, 4.8), (Rw, 6.2), (Rw, 7.4)] + perfil_nariz("ojiva", Rw, L - zc, 15, .42, zc); P = sorted(set(P), key=lambda q: (q[1], -q[0]))
    def ex(rf, zf, ri): z = 1.22; return _detalle_cofia(rf, zf, ri, zc, 1.75, L) + [sup([[tuple(_punto(rf, a, d, q, o)[0]) for d, o in ((-.045, -.002), (-.035, .030), (.035, .030), (.045, -.002))] for q in lin(.66, 1.86, 3)], "librea", zf, suave=30) for a in lin(-1.35, 1.35, 9)] + [cals("no_pisar", rf, .25, 1.25, .17, 0, zf, sep=.004)]
    return _cofia(id, P, zc, .75, zb, None, dict(golpes=[(-.9, 5.4, .7, .014), (.35, 3.6, .6, .010)], extra=ex, punta="aluminio_cepillado", quiebres=[zb + .10, zb + .22, .9, 1.3, 1.95, 2.12]))

# =============================================================== TANQUES
def extremo(R, L, zf, h=.075, bul=48, r=.010, e=.022, p=.70, hd=.60, md="aluminio", mi="imprimacion", mr="librea", lados=64, ner=24, abajo=False, boca=True, sem=0, ranura=True, na="aluminio", b=.13):
    """Extremo de un tanque: aro de union con bulones (D exacto), faldon con domo rehundido, boca de hombre y sumidero o venteo."""
    q = random.Random(sem + abajo); s = -1 if abajo else 1; Z = lambda d: L - s * d; g = R * .0035
    P = [(R - g * 2, 0), (R, g * 2), (R, h - .010), (R - g, h - .006), (R - g, h + .006), (R, h + .010), (R, b)] if ranura else [(R - g * 2, 0), (R, g * 2), (R, b)]; Q = [(a, Z(d)) for a, d in P]; m = [na, na, mr, mr, mr, mr] if ranura else [na, mr]
    zc = 0 if abajo else 1; O = [rev(Q if abajo else Q[::-1], m if abajo else m[::-1], lados, zc, 30)] + tope(R - g * 2, L, e, p, hd, na, mi, md, lados, zc, ner, abajo, bul // 2)
    f = [int(q.random() * bul) for _ in range(5)]; O.append(clavos(aro(R, Z(h * .55), bul, .02, zn=zc), r, r * .62, "acero", "hexl", otro=q.choice(["laton", "titanio_quemado", "acero_oscuro"]), cada=f[:3], falta=f[3:4]))
    if boca and md:
        Rd = R - g * 2 - e; O.append(tapa_domo(Rd, Z(p), hd, .8 + abajo, .50 * Rd, .17 * R, na, zn=zc, abajo=abajo, n=12)); zz = alt_domo(Rd, Z(p), hd, 0, abajo)
        c = [rev([(.13 * R, -.02 * R), (.13 * R, .012 * R), (.12 * R, .018 * R), (.085 * R, .018 * R), (.085 * R, .055 * R), (.10 * R, .058 * R), (.10 * R, .070 * R), (0, .070 * R)], na, 20, 0, 30), clavos(aro(.107 * R, .018 * R, 8, .1, "Z"), .008 * R, .007 * R, "acero", "hexl")]; hacia(c, V3((0, 0, zz)), V3((0, 0, s))); O += Zc(c, zc)
        O += [cordon_rf(rf_domo(Rd, Z(p), hd), alt_domo(Rd, Z(p), hd, Rd * .72, abajo), na, R * .024, R * .0025, zc, lados)] + [Zc(sup([[V3((r_ * math.cos(a) - d * math.sin(a), r_ * math.sin(a) + d * math.cos(a), alt_domo(Rd, Z(p), hd, r_, abajo) + s * o)) for d, o in ((-.012 * R, -.001), (-.004 * R, .002 * R), (.004 * R, .002 * R), (.012 * R, -.001))] for r_ in lin(Rd * .73, Rd * .985, 4)], na, 0, suave=60, alreves=not abajo), zc) for a in [TAU * (i + .25) / 8 for i in range(8)]]
    return O
def _pared(R, zf, b0, b1, m, golpes=(), extra=(), lados=64, corr=0.0, n=7): return abollar(rev([(R + corr, z) for z in filas(b0, b1, golpes, extra, n)], m, lados, zf, 50), golpes) if golpes else rev([(R + corr, z) for z in filas(b0, b1, (), extra)], m, lados, zf, 50)
def verticales(R, Z, zf, n, m, a, h, fase=0.0, otro=None):
    """Soldaduras verticales corridas de virola a virola."""
    O = []
    for i in range(len(Z) - 1):
        for k in range(n): O.append(costura(R, fase + TAU * (k + (.35 if i % 2 else 0) + .10 * (i % 3)) / n, Z[i] + a * .3, Z[i + 1] - a * .3, otro if otro and (i * 2 + k) % 5 == 1 else m, a, h, zf, 1))
    return O
@pieza("tanque_aluminio")
def tanque_aluminio(id):
    D, L = medidas(id); R = D / 2; b0, b1 = .13, L - .13; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); g = [(5.15, 7.7, .62, .018), (1.15, 3.5, .5, .013), (.1, 10.2, .45, .012)]; Z = [b0] + lin(.62, L - .62, 6) + [b1]
    O = extremo(R, 0, zf, abajo=True, sem=3, p=.74, hd=.66) + extremo(R, L, zf, sem=5, p=.74, hd=.66) + [_pared(R, zf, b0, b1, "librea", g, Z)]
    O += [cordon(R, z, "librea", .055, .005, zf) for z in Z[1:-1]] + verticales(R, Z[1:-1], zf, 3, "librea", .045, .0045, 1.17) + [cordon(R + .001, Z[3], "aluminio", .11, .004, zf, 64, (.15, .75)), costura(R, 2.55, .13, .60, "librea", .045, .0045, zf)]
    O += [clavos(aro(R, z, 60, .02 * i, zn=zf(z)), .0095, .0055, "aluminio", "rem0", otro="laton", cada=[7 + i * 11, 44], falta=[29 - i * 5]) for i, z in enumerate((.30, .50, L - .50, L - .30))]
    # bandeja de cables, linea de alimentacion del tanque de arriba, presurizacion fina
    O += canaleta(R, 1.52, .42, L - .42, .28, .095, "librea", zf, 1.3) + linea(R, 2.28, .52, L - .52, .105, "pintura_blanca", zf, 1.7, .05, bridas=(zf and 4.2, 8.3), fuelle=L - 1.55) + linea(R, 1.90, .70, L - .75, .022, "acero", zf, 1.1, .03, codo=4)
    # llenado y drenaje abajo, venteo arriba, registro, remiendos
    O += umbilical(R, .30, .86, .52, .46, zf(.86)) + valvula(R, .92, .86, .085, zf(.86)) + valvula(R, .62, L - .85, .10, zf(L - .85), "aluminio", "aluminio_oro", cadena=False) + tapa_registro(R, 5.55, .90, .56, .56, .011, "pintura_vieja", .011, 5, 5, zf(.9))
    O += [parche(R, 5.05, 7.75, .85, .62, .007, "aluminio", .0115, 9, 6, zf(7.75), .03, falta=[6], otro="laton", cada=[14]), chapa(R, .20, 8.55, 1.0, .72, .003, "imprimacion", .1, 7, 1, zf(8.55)), chapa(R, 1.05, 5.1, .46, .62, .003, "pintura_vieja", .08, 5, 1, zf(5.1)), chapa(R, .75, 2.35, .42, .30, .012, "aluminio", .04, 5, 1, zf(2.35)), precinto(_punto(R, .95, .11, .80, .02)[0], (math.cos(1), math.sin(1), 0), .055, zn=zf(.86))]
    O += [cal("lox", R, .66, 6.25, .62, 0, zf(6.25)), cal("placa_tanque", R, .75, 2.35, .24, 0, zf(2.35), sep=.0135), cal("llenado", R, .30, 1.20, .095, 0, zf(.86)), cal("drenaje", R, .92, 1.08, .075, 0, zf(.86)), cal("venteo", R, .62, L - 1.10, .10, 0, zf(L - .85)), cal("serie_4", R, .60, 9.55, .17, 0, zf(9.55)), cal("oxido_chorreado_0", R, .92, .42, .45, 0, zf(.42)), cal("negro_chorreado_0", R, .62, L - 1.60, .75, 0, zf(L - 1.6)), cal("saltado_0", R, .95, 7.1, .5, 0, zf(7.1)), cal("rasponazo_1", R, .30, 4.0, .45, .8, zf(4))]
    return pz(id, O, ao=.6)
@pieza("tanque_alli")
def tanque_alli(id):
    D, L = medidas(id); R = D / 2; b0, b1 = .13, L - .13; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); Z = [b0, .85, 3.35, 6.0, 8.65, L - .85, b1]; g = [(5.2, 4.7, .6, .014), (.35, 9.9, .5, .012)]
    O = extremo(R, 0, zf, abajo=True, sem=8, p=.74, hd=.66, md="isorejilla", mi="isorejilla", ner=0) + extremo(R, L, zf, sem=2, p=.74, hd=.66, md="isorejilla", mi="isorejilla", ner=0)
    # virolas: dos pintadas, dos con la rejilla de aleacion a la vista
    O += [_pared(R, zf, Z[0], Z[2], "librea", (), (Z[1],)), _pared(R, zf, Z[2], Z[3], "isorejilla", g[:1], (), 64, -.006), _pared(R, zf, Z[3], Z[5], "librea", g[1:], (Z[4],)), _pared(R, zf, Z[5], Z[6], "isorejilla", (), (), 64, -.006)]
    for za, zb in ((Z[2], Z[3]), (Z[5], Z[6])):
        n = 32; O += [sup([[_punto(R, TAU * i / n, d, z, o)[0] for d, o in ((-.009, -.007), (-.007, .0), (.007, .0), (.009, -.007))] for z in (za + .05, zb - .05)], "isorejilla", zf, suave=25) for i in range(n)]
        k = 7 if zb - za > 1.5 else 2
        for j in range(1, k): z = mezcla(za, zb, j / k); O.append(rev([(R - .007, z - .009), (R, z - .007), (R, z + .007), (R - .007, z + .009)], "isorejilla", 64, zf(z), 25))
    # soldaduras por friccion: franjas lisas, con un tramo retocado
    for z in Z[1:-1]: O.append(rev([(R - .004, z - .060), (R + .003, z - .054), (R + .003, z + .054), (R - .004, z + .060)], "aluminio_cepillado", 64, zf(z), 25))
    O += [sup([[_punto(R, 2.75 + pi * k + .4 * (i % 2), d, z, o)[0] for d, o in ((-.050, -.002), (-.045, .003), (.045, .003), (.050, -.002))] for z in (Z[i] + .06, Z[i + 1] - .06)], "aluminio_cepillado", zf, suave=25) for i in range(1, 5) for k in range(2)] + [cordon(R + .002, Z[3], "titanio_quemado", .07, .004, zf, 64, (.8, 1.25))]
    O += canaleta(R, 1.50, .35, L - .35, .34, .075, "librea", zf, 1.05) + linea(R, 2.05, .48, L - .48, .040, "aluminio_cepillado", zf, 1.2, .035, codo=3) + linea(R, 2.20, .48, L - .48, .028, "acero", zf, 1.2, .035, codo=4) + linea(R, 5.6, .55, L - .55, .090, "librea", zf, 1.9, .05, bridas=(6.6,), fuelle=2.1)
    O += umbilical(R, .15, .50, .44, .34, zf(.5), "aluminio_cepillado") + valvula(R, .80, .50, .075, zf(.5), "aluminio", "plastico_azul") + valvula(R, .95, L - .48, .085, 1, "aluminio_cepillado", "aluminio_oro", cadena=False) + tapa_registro(R, .62, 1.55, .62, .62, .010, "librea", .010, 6, 6, zf(1.55), otro="titanio_quemado")
    O += [parche(R, 5.0, 4.75, .62, .80, .006, "aluminio", .010, 7, 8, zf(4.75), 0, falta=[3], otro="laton", cada=[17]), chapa(R, 1.13, 6.80, .62, .46, .003, "imprimacion", .1, 6, 1, zf(6.8)), chapa(R, .15, 9.75, .60, .44, .003, "pintura_vieja", .08, 5, 1, zf(9.75)), chapa(R, 3.0, 2.0, .60, .44, .010, "aluminio", .05, 5, 1, zf(2))]
    O += [cal("ch4", R, .60, 7.45, .62, 0, zf(7.45)), cal("placa_tanque", R, .62, 2.35, .22, 0, zf(2.35)), cal("inspeccion", R, .98, 2.05, .13, .06, zf(2.05)), cal("serie_8", R, .55, 9.95, .16, 0, zf(9.95)), cal("no_pisar", R, 1.05, 3.05, .12, 0, zf(3.05)), cal("negro_chorreado_1", R, .95, L - .95, .55, 0, zf(L - .95)), cal("oxido_chorreado_1", R, 1.35, 1.0, .5, 0, zf(1)), cal("rasponazo_2", R, .25, 6.6, .4, .5, zf(6.6)), cal("aprobado", R, .55, 4.55, .16, -.08, zf(4.55), sep=.004)]
    return pz(id, O, ao=.6)
@pieza("tanque_inox")
def tanque_inox(id):
    D, L = medidas(id); R = D / 2; b0, b1 = .20, L - .20; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); n = 12; Z = [b0] + lin(b0, b1, n + 1)[1:-1] + [b1]; g = [(5.0, 11.8, 1.3, .045), (.35, 6.4, 1.1, .036), (1.3, 15.6, 1.0, .034), (.9, 9.7, .8, .028), (2.8, 5.0, 1.0, .03)]
    O = extremo(R, 0, zf, .09, 72, .015, .035, 1.75, 1.60, "inox", "inox_usado", "librea_inox", abajo=True, sem=1, ner=36, na="inox_usado", b=.20) + extremo(R, L, zf, .09, 72, .015, .035, 1.75, 1.60, "inox", "inox_usado", "librea_inox", sem=4, ner=36, na="inox_usado", b=.20)
    # virolas apenas combadas entre soldaduras
    zs = sorted(set(filas(b0, b1, g, Z, 7)) | {mezcla(Z[i], Z[i + 1], .5) for i in range(n)}); co = lambda z: .007 * math.sin(pi * ((z - b0) / (b1 - b0) * n % 1)); O.append(abollar(rev([(R + co(z), z) for z in zs], "librea_inox", 64, zf, 50), g))
    O += [cordon(R, z, "inox_usado" if i % 3 == 1 else "librea_inox", .065, .0065, zf) for i, z in enumerate(Z[1:-1])] + [costura(R + .003, .4 + TAU * (k + (.5 if i % 2 else 0) + .13 * (i % 3)) / 4, Z[i] + .02, Z[i + 1] - .02, "inox_usado" if (i + k) % 4 == 0 else "librea_inox", .06, .0065, zf, 2) for i in range(n) for k in range(4)]
    # larguerillos soldados cerca de las puntas
    for z0, z1, zc in ((.24, 1.30, 0), (L - 1.30, L - .24, 1)):
        for i in range(60):
            a = TAU * (i + .5) / 60
            if min(abs((a - q + pi) % TAU - pi) for q in (1.45, .42 if zc == 0 else 9)) < .075: continue
            O.append(sup([[_punto(R, a, d, z, o * k)[0] for d, o in ((-.040, -.004), (-.024, .045), (.024, .045), (.040, -.004))] for z, k in ((z0, .15), (z0 + .10, 1), (z1 - .10, 1), (z1, .15))], "librea_inox", zc, suave=30))
    O += canaleta(R, 1.45, .55, L - .55, .62, .20, "librea_inox", zf, 1.85, "inox_usado", ncol=5) + linea(R, 2.05, 1.65, L - 1.65, .13, "inox", zf, 1.85, .07, "inox_usado", bridas=(8.1, 14.2), fuelle=L - 3.2) + linea(R, 2.22, 1.65, L - 1.65, .055, "inox_usado", zf, 1.85, .06, "inox_usado", codo=3)
    # placa de carga rapida, venteos, registro, puntos de izaje, refuerzos con tinte de calor
    O += umbilical(R, .42, .95, 1.10, .95, zf(.95), "inox_usado") + valvula(R, .75, L - 1.85, .19, zf(L - 1.85), "inox", "hollin", cadena=False) + valvula(R, .95, L - 1.85, .13, zf(L - 1.85), "inox", "hollin", cadena=False) + tapa_registro(R, .95, 2.45, .95, 1.15, .016, "inox_usado", .017, 6, 8, zf(2.45))
    for a in (.30, .30 + pi): O += [chapa(R, a, L - 2.35, .80, .70, .018, "inox_usado", .12, 5, 1, zf(L - 2.35)), rad(placa("or", [(-.02, -.26), (.13, -.20), (.22, 0), (.13, .20), (-.02, .26)], .07, "inox_usado", "XZ", .008, [[(.12 + .055 * math.cos(t), .055 * math.sin(t)) for t in lin(0, TAU, 13)[:-1]]]), a, R + .012, L - 2.35, zf(L - 2.35))]
    O += [chapa(R, 4.95, 11.9, 1.7, 1.25, .010, "inox_usado", .2, 9, 1, zf(11.9), .03), chapa(R, 4.95, 11.9, 1.78, 1.33, .005, "titanio_quemado", .23, 9, 1, zf(11.9), .03), chapa(R + .003, .62, 6.55, 1.0, .72, .009, "librea_inox", .35, 7, 1, zf(6.55)), chapa(R + .003, .62, 6.55, 1.05, .77, .005, "titanio_quemado", .38, 7, 1, zf(6.55)), cordon(R + .002, Z[5], "titanio_quemado", .075, .0065, zf, 64, (.25, .95)), cordon(R + .002, Z[8], "titanio_quemado", .075, .0065, zf, 64, (.85, 1.30)), cal("quemadura_0", R + .006, .5, Z[5] - .05, .7, 0, zf(Z[5]), sep=.009), cal("quemadura_1", R + .006, 1.1, Z[8] - .02, .6, 0, zf(Z[8]), sep=.009)]
    O += [cal("ch4", R + .006, .62, 12.0, 1.10, 0, zf(12)), cal("placa_tanque", R, .92, 3.55, .34, 0, zf(3.55), sep=.014), cal("serie_6", R + .006, .62, 8.55, .34, 0, zf(8.55)), cal("venteo", R, .85, L - 2.35, .20, 0, zf(L - 1.85), sep=.014), cal("llenado", R, .42, 1.72, .17, 0, zf(.95), sep=.012), cal("izar", R + .005, .30, L - 2.95, .28, 0, zf(L - 2.95), sep=.012), cal("oxido_chorreado_0", R + .006, 1.05, 5.4, 1.5, 0, zf(5.4), sep=.01), cal("oxido_chorreado_2", R + .006, .25, 9.6, 1.4, 0, zf(9.6), sep=.01), cal("negro_chorreado_1", R + .006, .75, L - 3.3, 1.7, 0, zf(L - 3.3), sep=.01), cal("mano", R + .006, 1.12, 1.75, .18, .3, zf(1.75), sep=.012), cal("rasponazo_1", R + .006, .15, 13.6, .9, .7, zf(13.6), sep=.01)]
    return pz(id, O, ao=1.1, extra=dict(_pareja=True))
@pieza("tanque_compuesto")
def tanque_compuesto(id):
    D, L = medidas(id); R = D / 2; b0, b1 = .10, L - .10; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); p0, p1 = 1.35, 4.65; g = [(5.1, 3.3, .32, .006)]
    O = extremo(R, 0, zf, .055, 40, .0075, .016, .42, .36, "carbono", "carbono_mate", "aluminio", abajo=True, sem=6, ner=0, b=.10) + extremo(R, L, zf, .055, 40, .0075, .016, .42, .36, "carbono", "carbono_mate", "aluminio", sem=7, ner=0, b=.10)
    O += [_pared(R, zf, b0, p0, "carbono"), _pared(R, zf, p0, p1, "librea", g, (2.2, 3.8), 64, .0015), _pared(R, zf, p1, b1, "carbono")] + [rev([(R - .001, z - .010), (R + .0035, z - .004), (R + .0035, z + .004), (R - .001, z + .010)], "librea", 64, zf(z), 40) for z in (p0, p1)]
    # zunchos y cruces de fibra del bobinado
    for z, h in ((.30, .20), (.62, .10), (L - .62, .10), (L - .30, .20)): O.append(rev([(R, z - h / 2), (R + .005, z - h / 2 + .008), (R + .005, z + h / 2 - .008), (R, z + h / 2)], "carbono_mate", 64, zf(z), 25))
    for i in range(20): s = 1 if i % 2 else -1; zc = 1.0 if i < 10 else L - 1.0; O.append(sup([[_punto(R, TAU * i / 10 + s * t * .28, w, zc - .22 + .44 * t, .0022)[0] for w in (-.026, .026)] for t in lin(0, 1, 5)], "carbono_mate", zf(zc), suave=60))
    O += canaleta(R, 1.55, .22, L - .22, .13, .040, "librea", zf, .80, "aluminio_cepillado") + linea(R, 2.15, .32, L - .32, .030, "titanio", zf, .95, .025, "titanio", codo=3) + umbilical(R, .25, .46, .26, .20, zf(.46), "aluminio_cepillado") + valvula(R, .80, .47, .045, zf(.47), "titanio", "plastico_rojo") + valvula(R, .72, L - .46, .050, zf(L - .46), "titanio", "aluminio_oro", cadena=False)
    # sensores de deformacion con sus cables, reparacion de tela, cinta
    for a, z in ((.98, 1.05), (.35, 1.05), (.62, L - 1.05)): O += [chapa(R, a, z, .050, .034, .003, "cobre", .006, 2, 1, zf(z)), Zc(tubo("ca", [_punto(R, a, .02, z, .004)[0], _punto(R, a, .10, z + .015, .006)[0], _punto(R, a, .16, z - .06, .006)[0], _punto(R, a, .24, z - .05, .006)[0]], .0028, "plastico_blanco", 5, .03, seg=3), zf(z))]
    O += [chapa(R, 5.15, 3.35, .52, .46, .003, "carbono_mate", .08, 7, 1, zf(3.35), .06), chapa(R, 5.15, 3.35, .66, .60, .0018, "imprimacion", .10, 7, 1, zf(3.35), .06), cinta(R, .42, 1.18, .30, .045, "cinta_plata", .0009, zf(1.18), .08, 6, 1, 7), chapa(R, 1.12, 4.0, .30, .24, .002, "pintura_vieja", .04, 5, 1, zf(4)), tapa_registro(R, 5.6, .55, .26, .26, .006, "aluminio", .0062, 4, 4, zf(.55))]
    O += [cal("lox", R + .0015, .72, 3.35, .30, 0, zf(3.35)), cal("placa_tanque", R + .0015, .72, 2.35, .125, 0, zf(2.35)), cal("serie_2", R + .0015, .72, 4.35, .085, 0, zf(4.35)), cal("no_tocar", R, .70, 1.10, .045, 0, zf(1.1), sep=.005), cal("alta_presion", R + .0015, .72, 1.70, .20, 0, zf(1.7)), cal("saltado_1", R + .0015, .40, 2.9, .24, 0, zf(2.9)), cal("rasponazo_0", R + .0015, 1.05, 3.4, .20, .5, zf(3.4))]
    return pz(id, O, ao=.35)
@pieza("tanque_globo")
def tanque_globo(id):
    D, L = medidas(id); R = D / 2; b0, b1 = .11, L - .11; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); n = 11; Z = lin(b0, b1, n + 1); g = [(5.1, 5.2, .42, .012), (.35, 2.9, .36, .010), (1.2, 6.3, .30, .008), (.8, 4.0, .25, .006)]
    O = extremo(R, 0, zf, .06, 48, .0085, .014, .60, .54, "inox_pulido", "inox", "librea_inox", abajo=True, sem=9, ner=0, na="inox", b=.11) + extremo(R, L, zf, .06, 48, .0085, .014, .60, .54, "inox_pulido", "inox", "librea_inox", sem=12, ner=0, na="inox", b=.11)
    # chapa finisima inflada: cada virola se abomba entre las costuras
    zs = sorted(set(filas(b0, b1, g, Z, 7)) | {mezcla(Z[i], Z[i + 1], t) for i in range(n) for t in (.25, .75)}); co = lambda z: .010 * math.sin(pi * (((z - b0) / (b1 - b0) * n) % 1)) ** .7 if 1e-6 < ((z - b0) / (b1 - b0) * n) % 1 < 1 - 1e-6 else 0
    ws = [i for i in range(len(zs) - 1)]; ml = ["inox_pulido" if int(((zs[i] + zs[i + 1]) / 2 - b0) / (b1 - b0) * n) in (2, 8) else "librea_inox" for i in ws]; O.append(abollar(rev([(R - .004 + co(z), z) for z in zs], ml, 64, zf, 60), g))
    for i, z in enumerate(Z[1:-1]):  # solape soldado por puntos
        O.append(rev([(R - .0045, z - .032), (R - .0005, z), (R - .0045, z + .032)], "inox_usado" if i % 4 == 2 else "librea_inox", 64, zf(z), 25)); O.append(clavos(aro(R - .001, z, 72, .01 * i, zn=zf(z)), .0062, .0012, "inox_usado", "rem0", lados=5))
    O += [costura(R - .002, .9 + 2.4 * i, Z[i] + .03, Z[i + 1] - .03, "librea_inox", .036, .003, zf, 3) for i in range(n)]
    O += linea(R, 1.75, .42, L - .42, .048, "inox", zf, 1.25, .045, "inox", codo=3, fuelle=3.0) + canaleta(R, 1.40, .30, L - .30, .16, .045, "librea_inox", zf, .82, "inox_usado")
    # botellon chico y manometro que mantienen la presion en tierra
    a = .22; c, s = math.cos(a), math.sin(a); q = (R + .075); zc = zf(.62); O += Zc([rev([(0, .30), (.035, .305), (.058, .335), (.062, .37), (.062, .72), (.056, .76), (.030, .795), (.016, .80), (.016, .83)], "plastico_verde", 24, 0, 45), rev([(.022, .83), (.022, .865), (.012, .87), (0, .87)], "laton", 8, 0, 30)], zc); mover(O[-1], (q * c, q * s, 0)); mover(O[-2], (q * c, q * s, 0))
    for z in (.42, .66): O.append(abrazadera(q * c, q * s, z, .063, "inox_usado", .03, .003, zc, .02, 20))
    pm, nm = _punto(R, .52, 0, .86, 0); O += Zc([tubo("ma", [(q * c, q * s, .85), (q * c, q * s, .92), _punto(R, .36, 0, .95, .04)[0], _punto(R, .52, 0, .92, .03)[0], _punto(R, .52, 0, .86, .0)[0]], .007, "cobre", 7, .03), hacia(rev([(.0, 0), (.058, 0), (.062, .004), (.062, .034), (.056, .038), (.052, .034), (0, .033)], ["laton"] * 5 + ["plastico_blanco"], 24, 0, 30), pm + nm * .035, nm), hacia([caja("ag", (.004, .052, .001), "plastico_rojo", (0, .014, .0345), 0, rot=(0, 0, -.8)), rev([(.052, .036), (0, .0365)], "vidrio", 20)], pm + nm * .035, nm)], zc)
    O += umbilical(R, .95, .55, .34, .26, zf(.55), "inox_usado", n=3) + valvula(R, .85, L - .50, .070, zf(L - .5), "inox", "aluminio_oro", cadena=False) + [chapa(R - .001, 5.05, 5.25, .52, .40, .004, "inox_usado", .06, 6, 1, zf(5.25), .05), cal("quemadura_1", R + .006, .28, 7.1, .55, 0, zf(7.1), sep=.004), cinta(R + .003, 1.05, 2.45, .36, .05, "cinta_plata", .0011, zf(2.45), -.07, 6, 1, 4)]
    O += [cal("alta_presion", R + .006, .66, 3.35, .42, 0, zf(3.35), sep=.004), cal("no_tocar", R + .006, .66, 2.72, .11, 0, zf(2.72), sep=.004), cal("lox", R + .006, .66, 5.05, .50, 0, zf(5.05), sep=.004), cal("placa_tanque", R + .006, .66, 1.72, .20, 0, zf(1.72), sep=.004), cal("serie_7", R + .006, .66, 7.35, .14, 0, zf(7.35), sep=.004), cal("oxido_chorreado_1", R + .006, 1.0, 1.05, .6, 0, zf(1.05), sep=.004), cal("mano", R + .006, .30, 1.45, .17, -.3, zf(1.45), sep=.004), cal("rasponazo_2", R + .006, 1.1, 5.9, .4, .4, zf(5.9), sep=.004)]
    return pz(id, O, ao=.5)

@pieza("tanque_criogenico")
def tanque_criogenico(id):
    D, L = medidas(id); R = D / 2; b0, b1 = .55, L - .55; r0, r1 = 7.15, 8.85; Rf = R - .006
    def zf(z): return 0 if z <= b0 else (.5 * (z - b0) / (r0 - b0) if z < r0 else (.5 if z <= r1 else (.5 + .5 * (z - r1) / (b1 - r1) if z < b1 else 1.0)))
    O = extremo(R, 0, zf, .09, 60, .013, .030, 1.00, .90, "aluminio", "imprimacion", "librea", abajo=True, sem=11, ner=28, b=.144) + extremo(R, L, zf, .09, 60, .013, .030, 1.00, .90, "aluminio", "imprimacion", "librea", sem=14, ner=28, b=.144)
    O += [rev([(R, .144), (R, b0 - .02), (Rf - .002, b0)], "librea", 64, 0, 30), rev([(Rf - .002, b1), (R, b1 + .02), (R, L - .144)], "librea", 64, 1, 30)]
    # espuma rociada: superficie irregular con la marca de cada pasada
    q = random.Random(21); n = 64
    for za, zb, k in ((b0, r0, 13), (r1, b1, 13)):
        F = [[((Rf + (0 if i in (0, k) else q.uniform(-.011, .004))) * math.cos(TAU * j / n), (Rf + (0 if i in (0, k) else q.uniform(-.011, .004))) * math.sin(TAU * j / n), mezcla(za, zb, i / k)) for j in range(n)] for i in range(k + 1)]; O.append(sup(F, "espuma_naranja", zf, True, 60))
        for t in (.30, .66): z = mezcla(za, zb, t); O.append(rev([(Rf - .012, z - .055), (Rf + .006, z), (Rf - .012, z + .055)], "espuma_naranja", 64, zf(z), 60))
    # franja central con larguerillos por fuera, pintada
    m = 108; W = []
    for z, k in ((r0, 0), (r0 + .10, 0), (r0 + .16, 1), (r1 - .16, 1), (r1 - .10, 0), (r1, 0)): W.append([((R + (.030 if j % 4 in (1, 2) and k else -.004)) * math.cos(TAU * j / (m * 4 / 2)), (R + (.030 if j % 4 in (1, 2) and k else -.004)) * math.sin(TAU * j / (m * 4 / 2)), z) for j in range(m * 2)])
    O.append(sup(W, "librea", .5, True, 25)); O += [rev([(R - .01, z - .07), (R + .012, z - .062), (R + .012, z + .062), (R - .01, z + .07)], "librea", 64, .5, 25) for z in (r0, r1)] + [clavos(aro(R + .012, z, 72, .02, zn=.5), .012, .007, "aluminio", "rem0", otro="laton", cada=[13, 50], falta=[31]) for z in (r0, r1)]
    # linea de oxigeno espumada con fuelle, dos de presurizacion y bandeja
    O += linea(R, 2.10, .95, L - .95, .17, "espuma_naranja", zf, 1.75, .06, bridas=(6.2, 11.2), fuelle=L - 2.6, codo=2.4) + linea(R, 1.88, 1.0, L - .8, .035, "acero", zf, 1.55, .05, codo=4) + linea(R, 1.94, 1.0, L - .8, .024, "acero", zf, 1.55, .05, codo=4) + canaleta(R, 1.55, .75, r0 - .22, .34, .10, "librea", zf, 1.35) + canaleta(R, 1.55, r1 + .22, L - .75, .34, .10, "librea", zf, 1.35)
    O += umbilical(R + .026, .50, mezcla(r0, r1, .5), .80, .78, .5) + tapa_registro(R + .026, 1.08, mezcla(r0, r1, .5), .85, .92, .014, "pintura_vieja", .014, 6, 7, .5) + valvula(R, .35, .34, .10, 0, "aluminio", "plastico_rojo") + valvula(R, .80, L - .34, .12, 1, "aluminio", "aluminio_oro", cadena=False)
    # zonas lijadas y remendadas con otra espuma, corcho junto a los herrajes, escarcha
    for a, z, w, h, m_ in ((.45, 4.9, .85, .60, "espuma_blanca"), (.95, 3.15, .45, .45, "espuma_rosa"), (.30, 11.6, 1.10, .75, "espuma_rosa"), (1.10, 12.9, .50, .38, "espuma_blanca"), (5.2, 5.6, 1.3, .9, "espuma_blanca"), (2.9, 10.4, .8, .6, "espuma_rosa"), (4.1, 3.0, .7, .5, "espuma_rosa"), (.68, 13.9, .34, .30, "corcho"), (5.7, 12.4, .5, .9, "corcho")): O.append(chapa(Rf, a, z, w, h, .010, m_, min(w, h) * .32, 6, 2, zf(z), q.uniform(-.2, .2), arruga=lambda s, t: .003 * math.sin(s * 23 + z) * math.cos(t * 19)))
    for a, z, w, h in ((.74, L - .75, .42, .20), (.86, L - .70, .22, .14), (2.10, 6.05, .42, .16), (2.12, L - 2.95, .46, .20), (.36, .62, .30, .10)): O.append(chapa(R + (.03 if a < 2 else .02), a, z, w, h, .030, "hielo", h * .45, 5, 3, zf(z), .1, arruga=lambda s, t: .014 * math.sin(s * 47) * math.sin(t * 61 + 1)))
    for a in (pi - .30, pi + .30): O += Zc([chapa(R, a, r1 + .55, .34, .46, .05, "aluminio", .05, 4, 1), rad(caja("he", (.10, .12, .26), "acero", (.05, 0, 0), .02, 1), a, R + .04, r1 + .55), clavos(contorno(R, a, r1 + .55, .25, .36, 3, 3, 0, 0, .05), .017, .012, "acero", "hex", otro="laton", cada=[2])], zf(r1 + .55))
    O += [cal("lh2", R, .70, 10.4, .75, 0, zf(10.4), sep=.014), cal("placa_tanque", R, .75, .345, .22, 0, 0), cal("no_tocar", R, .72, 2.35, .16, 0, zf(2.35), sep=.014), cal("serie_3", R, .62, L - .345, .15, 0, 1), chapa(R + .026, .50, r1 - .30, .60, .17, .008, "librea", .025, 6, 1, .5), clavos(contorno(R + .026, .50, r1 - .30, .55, .12, 3, 2, 0, .5, .008), .008, .005, "acero", "allen", otro="laton", cada=[2]), cal("llenado", R + .034, .50, r1 - .30, .10, 0, .5, sep=.004), cal("mira", R, .40, 13.0, .42, 0, zf(13), sep=.014), cal("negro_chorreado_0", R, .80, L - 1.05, .7, 0, zf(L - 1.05), sep=.014), cal("humedad_0", R, 1.15, 1.35, 1.1, 0, zf(1.35), sep=.014), cal("oxido_chorreado_1", R + .03, 1.10, r0 - .35, .55, 0, zf(r0 - .35), sep=.005), cal("mano", R, .28, 1.70, .18, .2, zf(1.7), sep=.014)]
    return pz(id, O, ao=.75)
def rf_esf(r, zc, k=1.0): return lambda z: r * math.sqrt(max(1e-6, 1 - ((z - zc) / (r * k)) ** 2))
def esf(r, zc, m, lados=48, n=14, zn=0.0, z0=None, z1=None, k=1.0):
    """Casquete esferico entre las alturas z0 y z1."""
    a = math.asin(max(-1, ((z0 if z0 is not None else zc - r * k) - zc) / (r * k))); b = math.asin(min(1, ((z1 if z1 is not None else zc + r * k) - zc) / (r * k))); return rev([(max(0, r * math.cos(t)) if abs(abs(t) - pi / 2) > 1e-6 else 0, zc + r * k * math.sin(t)) for t in lin(a, b, n)], m, lados, zn, 60)
def aro_marco(R, z, h, w, m="librea", n=24, r=.008, zn=0.0, mb="acero", lados=48, bis=None, cara=True):
    """Aro de seccion rectangular con el diametro exterior exacto R, entre z y z+h."""
    b = bis or h * .08; q = R - w; return [rev([(q, z), (R - b, z), (R, z + b), (R, z + h - b), (R - b, z + h), (q, z + h), (q, z)], m, lados, zn, 30), clavos(aro(R, z + h / 2, n, .06, zn=zn), r, r * .6, mb, "hexl", otro="laton", cada=[n // 4], falta=[n * 2 // 3])] + ([clavos(aro(R - w / 2, z if zn < .5 else z + h, n // 2, .1, "-Z" if zn < .5 else "Z", zn), r * .9, r * .06, "hollin", "tapa")] if cara else [])
def tirante(a, b, r, m, za, zb, mt="aluminio", lados=8):
    """Barra con terminales de horquilla."""
    a, b = V3(a), V3(b); d = (b - a).normalized(); l = (b - a).length; o = tubo("ti", [a, a + d * r * 3, a + d * r * 4.5, b - d * r * 4.5, b - d * r * 3, b], [r * .62, r * .62, r, r, r * .62, r * .62], m, lados, zonas=[za, za, za, zb, zb, zb]); return [o]
@pieza("tanque_esferico")
def tanque_esferico(id):
    D, L = medidas(id); R = D / 2; r = .628; zc = L / 2; rf = rf_esf(r, zc); h = .048; O = aro_marco(R, 0, h, .048, "librea", 24, .0075, 0) + aro_marco(R, L - h, h, .048, "librea", 24, .0075, 1)
    O += [esf(r, zc, "titanio", 48, 6, .5, None, zc - .44), esf(r, zc, "librea", 48, 8, .5, zc - .44, zc - .012), rev([(r - .001, zc - .012), (r + .006, zc - .010), (r + .006, zc + .010), (r - .001, zc + .012)], "titanio", 48, .5, 25), esf(r, zc, "librea", 48, 8, .5, zc + .012, zc + .44), esf(r, zc, "titanio", 48, 6, .5, zc + .44)]
    for s in (-1, 1): O.append(cordon_rf(rf, zc + s * .44, "titanio_quemado", .016, .002, .5, 48)); O += [costura(rf, .35 + TAU * i / 6 + (.5 if s > 0 else 0), min(zc + s * .03, zc + s * .43), max(zc + s * .03, zc + s * .43), "librea", .016, .0018, .5, 6) for i in range(6)]
    # cinturon con orejas y tirantes en V hasta los aros
    O += [rev([(r + .004, zc - .016), (r + .036, zc - .014), (r + .036, zc + .014), (r + .004, zc + .016)], "aluminio", 48, .5, 25)]
    for i in range(8):
        a = TAU * (i + .5) / 8; O.append(rad(caja("or", (.040, .070, .060), "aluminio", (0, 0, 0), .005, 1), a, r + .036, zc, .5)); O.append(rad(clavos([(V3((.02, d, 0)), V3((1, 0, 0))) for d in (-.02, .02)], .0075, .006, "acero", "hex", otro="laton", cada=[1] if i % 3 == 0 else []), a, r + .036, zc, .5))
        for s in (-1, 1):
            for k in (-1, 1):
                b = a + k * TAU / 16 * .92; ze = h * .8 if s < 0 else L - h * .8; O += tirante(((r + .040) * math.cos(a + k * .035), (r + .040) * math.sin(a + k * .035), zc + s * .018), ((R - .024) * math.cos(b), (R - .024) * math.sin(b), ze), .0105, "librea" if s < 0 else "librea", .5, 0 if s < 0 else 1)
    # polos: bridas, valvula, linea que baja al aro
    for s in (-1, 1): O.append(Zc(hacia([rev([(.078, -.012), (.078, .010), (.072, .013), (.045, .013), (.045, .034), (.052, .036), (.052, .046), (0, .046)], "titanio", 28, 0, 30), clavos(aro(.062, .013, 10, .1, "Z"), .0052, .0045, "acero", "hexl", otro="laton", cada=[3])], V3((0, 0, zc + s * r)), V3((0, 0, s))), .5))
    zt = zc + r + .018; O += [Zc(tubo("li", [(.03, .02, zt), (.13, .09, zt), (.36, .25, zt - .045), (.49, .34, zt - .15), (.50, .35, zt - .22)], .014, "acero", 9, .05), .5), Zc(tubo("lb", [(.03, -.02, zc - r - .018), (.16, -.10, zc - r - .015), (.40, -.25, zc - r + .08), (.51, -.32, zc - r + .20)], .018, "acero", 9, .05), .5)]
    O += Zc(valvula(rf, .55, zc + .36, .040, .5, "aluminio", "plastico_rojo"), .5) + [chapa(rf, 1.15, zc - .20, .30, .26, .0022, "mli_plata", .03, 6, 5, .5, .1, arruga=lambda s, t: .0022 * math.sin(s * 80) * math.sin(t * 95)), cinta(rf, 1.15, zc - .07, .33, .030, "cinta_plata", .0008, .5, .1, 7, 2, 3), cinta(rf, 1.15, zc - .33, .33, .030, "cinta_plata", .0008, .5, .1, 7, 2, 4), chapa(rf, .15, zc + .16, .17, .13, .0018, "imprimacion", .03, 5, 3, .5), chapa(rf, 4.4, zc - .15, .24, .20, .003, "aluminio", .03, 5, 4, .5), clavos(contorno(rf, 4.4, zc - .15, .20, .16, 4, 4, 0, .5, .003), .0048, .003, "aluminio", "rem", otro="laton", cada=[5])]
    O += [cals("placa_tanque", rf, .72, zc + .22, .080, 0, .5), cals("alta_presion", rf, .72, zc + .10, .095, 0, .5), cals("serie_4", rf, .62, zc - .10, .042, 0, .5), cals("saltado_0", rf, .30, zc - .25, .14, 0, .5), cals("rasponazo_0", rf, 1.25, zc + .24, .12, .5, .5)]
    return pz(id, O, ao=.25)
@pieza("tanque_toroidal")
def tanque_toroidal(id):
    D, L = medidas(id); R = D / 2; zc = L / 2; a, b = .300, .318; Rm = R - .012 - a; zl = lineal(L); rf = lambda z: Rm + a * math.sqrt(max(1e-4, 1 - ((z - zc) / b) ** 2)); n, k = 60, 22
    P = [[((Rm + a * math.cos(t)) * math.cos(TAU * j / n), (Rm + a * math.cos(t)) * math.sin(TAU * j / n), zc + b * math.sin(t)) for j in range(n)] for t in lin(-pi, pi, k + 1)]; tor = sup(P, "librea", zl, True, 70); O = [tor]
    O += aro_marco(R, 0, .040, .15, "librea", 36, .008, 0, lados=60) + aro_marco(R, L - .040, .040, .15, "librea", 36, .008, 1, lados=60)
    # gajos soldados y cunas radiales
    for i in range(8):
        g = TAU * (i + .35) / 8; O.append(sup([[((Rm + (a + o) * math.cos(t)) * math.cos(g + d), (Rm + (a + o) * math.cos(t)) * math.sin(g + d), zc + (b + o) * math.sin(t)) for d, o in ((-.013, -.001), (0, .004), (.013, -.001))] for t in lin(-pi, pi, 21)], "titanio_quemado" if i == 1 else "librea", zl, suave=60))
    for i in range(16):
        g = TAU * i / 16
        for s in (-1, 1):
            A = [(Rm + (a - .004) * math.cos(t), zc + s * (b - .004) * math.sin(t)) for t in lin(.35, 1.75, 7)]; z0 = .038 if s < 0 else L - .038; q = placa("cu", [(R - .012, z0), (R - .012, mezcla(z0, A[0][1], .8))] + A + [(A[-1][0], z0)], .012, "aluminio", "XZ"); zona(q, lambda x, y, z: zl(z)); O.append(rad(q, g, 0, 0))
        if i % 2 == 0: O.append(sup([[((Rm + (a + o) * math.cos(t)) * math.cos(g + d), (Rm + (a + o) * math.cos(t)) * math.sin(g + d), zc + (b + o) * math.sin(t)) for d, o in ((-.022, 0), (-.022, .005), (.022, .005), (.022, 0))] for t in lin(-1.35, 1.35, 13)], "aluminio_oro", zl, suave=30))
    # colector al centro con tres bajadas
    z0 = zc - .05
    for i in range(3): g = TAU * i / 3 + .5; c, s = math.cos(g), math.sin(g); O += [Zc(tubo("co", [((Rm - a * .8) * c, (Rm - a * .8) * s, zc - b * .55), ((Rm - a * 1.15) * c, (Rm - a * 1.15) * s, zc - b * .62), (.30 * c, .30 * s, z0 - .05), (.05 * c, .05 * s, z0 - .05)], .034, "aluminio_cepillado", 12, .08), .4), Zc(abrazadera(.42 * c, .42 * s, z0 - .062, .036, "acero", .024, .004, 0, None, 12), .4)]
    O += Zc([rev([(0, z0 - .17), (.052, z0 - .17), (.052, z0 - .155), (.085, z0 - .15), (.085, z0 + .035), (.075, z0 + .045), (.040, z0 + .05), (.040, z0 + .09), (0, z0 + .09)], "aluminio", 28, 0, 30), clavos(aro(.066, z0 + .047, 8, .1, "Z"), .006, .005, "acero", "hexl", otro="laton", cada=[2]), caja("se", (.05, .10, .07), "aluminio_negro", (.10, 0, z0 - .06), .006, 1), tubo("w", [(.12, .02, z0 - .03), (.20, .06, z0 + .03), (.30, .12, z0 - .01), (Rm - a * .93, .22, zc - .08)], .006, "plastico_naranja", 6, .04)], .4)
    O += valvula(rf, .62, zc + .17, .050, zl(zc + .17), "aluminio", "plastico_rojo") + umbilical(rf, .20, zc, .24, .20, .5, n=4) + [parche(rf, 5.0, zc, .34, .24, .004, "aluminio", .0062, 7, 5, zl, .05, nu=8, nv=4, falta=[3], otro="laton", cada=[9]), chapa(rf, .925, zc - .04, .19, .20, .002, "imprimacion", .035, 5, 4, zl), cinta(rf, 1.62, zc + .08, .24, .034, "cinta_plata", .0008, .55, .1, 6, 2, 4)]
    O += [cals("rp1", rf, 1.31, zc - .02, .17, 0, zl, sep=.004), cals("placa_tanque", rf, .42, zc + .02, .085, 0, zl, sep=.002), cals("serie_6", rf, 1.31, zc + .13, .040, 0, zl), cals("oxido_chorreado_0", rf, .62, zc - .07, .26, 0, zl), cals("saltado_1", rf, .75, zc - .19, .13, 0, zl), cals("rasponazo_2", rf, 1.75, zc - .05, .14, .6, zl)]
    return pz(id, O, ao=.30)
@pieza("tanque_conico")
def tanque_conico(id):
    D, L = medidas(id); R = D / 2; r2 = pieza_cat(id)["x"]["d2"] / 2; b0, b1 = .13, L - .12; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); rf = lambda z: R + (r2 - R) * zf(z); g = [(5.1, 2.9, .5, .014), (1.2, 3.8, .4, .010)]
    O = extremo(R, 0, zf, abajo=True, sem=21, e=.068, p=.58, hd=.50) + extremo(r2, L, zf, .070, 36, .009, .020, .52, .46, sem=22, lados=64, ner=20, b=.12)
    zs = filas(b0, b1, g, lin(b0, b1, 11)); O.append(abollar(rev([(rf(z), z) for z in zs], "librea", 64, zf, 50), g)); Z = [.55, 1.75, 2.95, 4.15]
    for i, z in enumerate(Z): O.append(rev([(rf(z - .028) - .001, z - .028), (rf(z) + .006, z), (rf(z + .028) - .001, z + .028)], "aluminio" if i == 2 else "librea", 64, zf(z), 60))
    O += [costura(rf, 1.22 + TAU * (k + (.35 if i % 2 else 0)) / 4, za, zb, "librea", .045, .0045, zf, 3) for i, (za, zb) in enumerate(zip([b0 + .05] + Z, Z + [b1 - .05])) for k in range(4)] + [clavos(aro(rf(z), z, 56, .02, zn=zf(z), d=(r2 - R) / (b1 - b0)), .0095, .0055, "aluminio", "rem0", otro="laton", cada=[12], falta=[33]) for z in (.30, .42, L - .42, L - .30)]
    O += canaleta(rf, 1.52, .40, L - .36, .26, .085, "librea", zf, 1.02, nz=5)
    # linea externa que acompana el cono
    a, r = 2.15, .080; c, s = math.cos(a), math.sin(a); X = lambda z, o: ((rf(z) + o) * c, (rf(z) + o) * s, z); zz = lin(.85, L - .85, 6); O.append(tubo("li", [X(.55, -r), X(.55, .05 + r), X(.72, .05 + r)] + [X(z, .05 + r) for z in zz] + [X(L - .72, .05 + r), X(L - .55, .05 + r), X(L - .55, -r)], r, "pintura_blanca", 14, .15, zonas=[zf(.55)] * 2 + [zf(.72)] + [zf(z) for z in zz] + [zf(L - .72)] + [zf(L - .55)] * 2, seg=3))
    for z in (.55, L - .55): O.append(Zc(hacia(rev([(r * 1.62, -r * .3), (r * 1.62, r * .42), (r * 1.55, r * .5), (r, r * .55)], "aluminio", 20, 0, 30), V3(X(z, 0)), V3((c, s, .2))), zf(z)))
    for z in (1.15, 2.25, 3.4): O.append(abrazadera(*X(z, .05 + r), r * 1.01, "aluminio", .036, .009, zf(z), .09, 12))
    O += umbilical(rf, .32, .82, .46, .42, zf(.82)) + valvula(rf, .85, .82, .080, zf(.82)) + valvula(rf, .70, L - .62, .085, zf(L - .62), "aluminio", "aluminio_oro", cadena=False) + tapa_registro(rf, 5.65, 1.12, .54, .54, .010, "pintura_vieja", .011, 5, 5, zf)
    O += [parche(rf, 5.05, 2.95, .75, .55, .006, "aluminio", .0105, 8, 6, zf, .04, falta=[5], otro="laton", cada=[13]), chapa(rf, .47, 3.68, .50, .42, .003, "imprimacion", .08, 6, 3, zf), chapa(rf, 1.17, 3.45, .36, .46, .003, "pintura_vieja", .07, 5, 3, zf)]
    O += [cals("rp1", rf, .68, 2.40, .52, 0, zf, sep=.008), cals("placa_tanque", rf, .72, 1.42, .20, 0, zf, sep=.004), cals("llenado", rf, .32, 1.16, .090, 0, zf), cals("venteo", rf, .70, L - .90, .080, 0, zf), cals("serie_0", rf, .70, 3.25, .13, 0, zf), cals("oxido_chorreado_2", rf, .85, .42, .40, 0, zf), cals("negro_chorreado_1", rf, .70, L - 1.30, .60, 0, zf, sep=.004), cals("rasponazo_1", rf, .35, 2.05, .36, .7, zf)]
    return pz(id, O, ao=.55)
@pieza("tanque_descarte")
def tanque_descarte(id):
    D, L = medidas(id); R = D / 2; h0, h1 = 2.35, 3.05; b0, b1 = h0, L - h1; zf = lambda z: min(1, max(0, (z - b0) / (b1 - b0))); PT = perfil_nariz("ojiva", R, h1, 15, .10, b1); PB = [(r, h0 - z) for r, z in perfil_nariz("ojiva", R, h0, 13, .16)][::-1]; rf = rf_nariz(PB[:-1] + PT); g = [(5.3, 5.2, .5, .015), (.95, 7.9, .45, .012), (.3, 4.0, .4, .010)]
    O = [rev(PB, "librea", 56, 0, 50), _pared(R, zf, b0, b1, "librea", g, (5.0, 7.5), 56), rev([q for q in PT if q[1] < L - .34] + [(rf(L - .34), L - .34)], "librea", 56, 1, 50), rev([(rf(L - .34) - .003, L - .34), (rf(L - .33) + .002, L - .33)] + [(r + .002, z) for r, z in PT if z > L - .30], "aluminio_cepillado", 32, 1, 50), rev([(0, -.004), (.05, 0), (.085, .018), (.094, .05), (.088, .056)], "aluminio", 24, 0, 40)]
    # juntas, remaches, costuras
    for z in (b0, 4.85, 7.35, b1): O += anillo_junta(R, z, .11, .005, "librea", zf, 56, 48, .0085, "rem0", "aluminio", (17,), "laton", (6, 33))
    for z in (1.15, L - 1.45): O.append(rev([(rf(z - .03) - .001, z - .03), (rf(z) + .005, z), (rf(z + .03) - .001, z + .03)], "librea", 56, zf(z), 60))
    O += [costura(R, 1.05 + TAU * (k + .3 * i) / 3, za, zb, "librea", .042, .004, zf, 1) for i, (za, zb) in enumerate(((b0 + .07, 4.78), (4.92, 7.28), (7.42, b1 - .07))) for k in range(3)] + [costura(rf, .55 + TAU * k / 5, L - h1 + .08, L - .42, "librea", .042, .0035, 1, 10) for k in range(5)] + [costura(rf, .95 + TAU * k / 5, .20, h0 - .08, "librea", .042, .0035, 0, 9) for k in range(5)]
    # herrajes hacia el nucleo (lado -X): adelante rotula con marco, atras dos barras y codo de alimentacion
    z = b1 - .55; O += Zc([rev([(R - .002, z - .10), (R + .012, z - .09), (R + .012, z + .09), (R - .002, z + .10)], "aluminio", 56, 0, 25), clavos(aro(R + .012, z, 40, .05), .012, .008, "acero", "hexl", otro="laton", cada=[9, 24], falta=[31]), chapa(R + .010, pi, z, .52, .42, .030, "aluminio", .05, 6, 1), rad([caja("so", (.085, .30, .26), "acero", (.035, 0, 0), .025, 1), tubo("pa", [(.055, -.19, 0), (.055, .19, 0)], .042, "acero_oscuro", 12)], pi, R + .035, z), clavos(contorno(R + .010, pi, z, .42, .32, 4, 4, 0, 0, .030), .016, .012, "acero", "hex", otro="laton", cada=[5])], zf(z))
    z = b0 + .60; O += Zc([rev([(R - .002, z - .10), (R + .012, z - .09), (R + .012, z + .09), (R - .002, z + .10)], "aluminio", 56, 0, 25), clavos(aro(R + .012, z, 40, .05), .012, .008, "acero", "hexl", otro="laton", cada=[13], falta=[20])] + [w for d in (-.42, .42) for w in (chapa(R + .010, pi + d, z, .30, .36, .028, "aluminio", .04, 4, 1), rad([caja("so", (.080, .12, .22), "acero", (.03, 0, 0), .02, 1), tubo("pa", [(.05, -.10, 0), (.05, .10, 0)], .034, "acero_oscuro", 12)], pi + d, R + .033, z), clavos(contorno(R + .010, pi + d, z, .23, .29, 3, 3, 0, 0, .028), .014, .010, "acero", "hex", otro="laton", cada=[2] if d > 0 else []))], zf(z))
    z = h0 - .52; O += Zc([tubo("al", [((rf(z) - .10) * -1, 0, z), (-(rf(z) + .02), 0, z), (-(R + .10), 0, z + .05)], .11, "aluminio_cepillado", 16, .06), rad([rev([(.11, -.03), (.165, -.028), (.165, .0), (.11, .002)], "aluminio", 24, 0, 25)], 0, 0, 0)], 0); hacia(O[-1], V3((-(R + .085), 0, z + .045)), V3((-1, 0, .3)))
    O += canaleta(R, pi - .36, b0 + 1.0, b1 - 1.0, .16, .055, "librea", zf, 1.15) + valvula(rf, .75, b1 + .62, .070, 1, "aluminio", "aluminio_oro", cadena=False) + valvula(rf, .62, h0 - .55, .075, 0, "aluminio", "plastico_rojo") + tapa_registro(R, .40, 3.40, .46, .46, .009, "pintura_vieja", .009, 5, 5, zf(3.4))
    O += [Zc(rev([(.055, L - .012), (.040, L + .015), (.016, L + .03), (.016, L + .13), (.0, L + .15)], "acero", 12, 1, 40), 1), parche(R, 5.2, 5.3, .70, .50, .006, "aluminio", .0095, 8, 6, zf(5.3), -.05, falta=[4], otro="laton", cada=[11]), chapa(R, .66, 8.25, .72, .50, .003, "imprimacion", .08, 6, 1, zf(8.25)), chapa(rf, .9, 1.55, .5, .42, .003, "pintura_vieja", .07, 5, 4, 0), cinta(R, 1.02, 4.30, .34, .050, "cinta_plata", .0011, zf(4.3), .1, 6, 1, 2), cordon(R + .001, 6.1, "aluminio", .075, .005, zf, 64, (.2, .7))]
    O += [cal("rp1", R, .72, 6.65, .55, 0, zf(6.65)), cal("izar", R, .72, b1 - .22, .17, 0, 1), cal("izar", R, .72, b0 + .26, .17, 0, 0), cal("placa_tanque", R, .76, 3.62, .18, 0, zf(3.62)), cal("serie_9", R, .72, 8.85, .15, 0, zf(8.85)), cal("no_pisar", R, 1.15, 5.65, .12, 0, zf(5.65)), cals("oxido_chorreado_0", rf, .62, h0 - 1.0, .5, 0, 0, sep=.004), cals("negro_chorreado_0", rf, .75, b1 + .18, .6, 0, 1, sep=.004), cal("saltado_2", R, .40, 7.6, .4, 0, zf(7.6)), cal("rasponazo_1", R, 1.0, 3.4, .35, .6, zf(3.4)), cal("rayas", R + .013, .72, b1 - .55, .10, 0, zf(b1 - .55))]
    return pz(id, O, ao=.55)
@pieza("tanque_cabecera")
def tanque_cabecera(id):
    D, L = medidas(id); R = D / 2; r = .935; zc = 1.12; rf = rf_esf(r, zc); h = .065; zs = .60; rs = rf(zs); zf = lambda z: .5 * min(1, max(0, (z - h) / (zs - h))) if z < zs else .5
    O = aro_marco(R, 0, h, .070, "librea_inox", 32, .0095, 0, lados=56) + aro_marco(R, L - h, h, .070, "librea_inox", 32, .0095, 1, lados=56)
    O += [rev([(R - .070, h), (rs + .012, zs)], "librea_inox", 56, zf, 40), rev([(rs - .004, zs), (R - .071, h)], "inox_usado", 56, zf, 40), cordon(rs + .012, zs + .004, "inox_usado", .040, .008, .5, 56)]
    for i in range(20): a = TAU * (i + .5) / 20; O.append(sup([[V3((q * math.cos(a) - d * math.sin(a), q * math.sin(a) + d * math.cos(a), z)) for d, q in ((-.012, u), (-.010, u + .026 * k), (.010, u + .026 * k), (.012, u))] for u, z, k in ((R - .072, h, .1), (mezcla(R - .070, rs + .012, .12), mezcla(h, zs, .12), 1), (mezcla(R - .070, rs + .012, .88), mezcla(h, zs, .88), 1), (rs + .010, zs, .1))], "librea_inox", zf, suave=30))
    # esfera de acero con gajos; casquete superior aislado
    zi = zc + .42; O += [esf(r, zc, "librea_inox", 56, 13, .5, None, zi), esf(r + .030, zc, "espuma_blanca", 56, 9, .5, zi - .02, None), rev([(rf(zi - .04), zi - .04), (rf_esf(r + .030, zc)(zi - .02), zi - .02)], "espuma_blanca", 56, .5, 40), rev([(rf_esf(r + .032, zc)(zi - .02), zi - .022), (rf_esf(r + .032, zc)(zi + .04), zi + .04)], "cinta_plata", 56, .5, 60)]
    O += [Zc(rev([(r - .002, zc - .055), (r + .034, zc - .045), (r + .034, zc + .045), (r - .002, zc + .055)], "inox_usado", 56, .5, 25), .5), clavos(aro(r + .034, zc, 28, .04, zn=.5), .011, .008, "acero", "hexl", otro="laton", cada=[6, 19], falta=[12])] + [costura(rf, .30 + TAU * i / 8, zs + .05, zc - .07, "inox_usado" if i % 3 == 0 else "librea_inox", .030, .003, .5, 4) for i in range(8)] + [costura(rf, .70 + TAU * i / 8, zc + .07, zi - .05, "librea_inox", .030, .003, .5, 4) for i in range(8)]
    for i in range(6):  # patas superiores
        a = TAU * (i + .25) / 6; c, s = math.cos(a), math.sin(a); O += [Zc(rad(caja("me", (.050, .16, .12), "inox_usado", (0, 0, 0), .010, 1), a, r + .045, zc), .5)] + tirante(((r + .055) * c, (r + .055) * s, zc + .04), ((R - .036) * c, (R - .036) * s, L - h * .9), .020, "librea_inox", .5, 1)
        for k in (-1, 1): b = a + k * TAU / 12 * .9; O += tirante(((r + .055) * c, (r + .055) * s, zc + .05), ((R - .036) * math.cos(b), (R - .036) * math.sin(b), L - h * .9), .011, "acero", .5, 1)
    # bajante central, venteo superior con valvula, sonda de nivel
    zb = zc - r; O += [rev([(.115, 0), (.115, .030), (.075, .034), (.075, zb + .03)][::1], "inox", 24, lambda z: zf(z), 30), rev([(0, .004), (.075, .004), (.075, 0), (.115, 0)][::1], "inox_usado", 24, 0, 30), clavos(aro(.097, 0, 10, .1, "-Z", 0), .0075, .006, "acero", "hexl", otro="laton", cada=[4])]
    zt = zc + r + .03; O += Zc([rev([(.14, zt - .03), (.14, zt + .014), (.13, zt + .020), (.075, zt + .020), (.075, zt + .040), (0, zt + .040)], "inox", 28, 0, 30), clavos(aro(.107, zt + .020, 12, .1, "Z"), .0085, .007, "acero", "hexl", otro="laton", cada=[5], falta=[9]), tubo("ve", [(.03, .02, zt + .03), (.05, .035, zt + .052), (.36, .25, zt + .02), (.66, .46, zt - .20), (.70, .49, zt - .33)], .026, "inox", 10, .10), caja("va", (.10, .09, .075), "aluminio_negro", (.36, .25, zt + .02), .010, 1, rot=(0, .35, .6)), tubo("w", [(-.04, .02, zt + .03), (-.14, .08, zt + .035), (-.50, .30, zt - .13), (-.80, .47, zt - .52)], .009, "plastico_naranja", 7, .10)], .5)
    O += valvula(rf, .72, zc + .24, .060, .5, "inox", "plastico_rojo") + [chapa(rf, 1.18, zc - .22, .28, .22, .006, "inox_usado", .08, 6, 4, .5), chapa(rf, 1.18, zc - .22, .31, .25, .003, "titanio_quemado", .09, 6, 4, .5), chapa(rf_esf(r + .030, zc), .35, zc + .62, .30, .22, .008, "espuma_rosa", .08, 5, 4, .5), cinta(rf_esf(r + .030, zc), 1.2, zc + .60, .34, .045, "cinta_plata", .001, .5, .3, 6, 2, 6)]
    O += [cals("ch4", rf, .62, zc - .24, .17, 0, .5, sep=.004), cals("placa_tanque", rf, .28, zc - .20, .095, 0, .5), cal("serie_1", R, .72, L - h / 2, .036, 0, 1), cals("oxido_chorreado_1", rf, 1.0, zc - .22, .26, 0, .5), cals("oxido_chorreado_2", lambda z: mezcla(R - .070, rs + .012, min(1, max(0, (z - h) / (zs - h)))), .55, .35, .30, 0, zf), cals("mano", rf, .85, zc + .30, .15, .4, .5)]
    return pz(id, O, ao=.35)
@pieza("tanque_hidracina")
def tanque_hidracina(id):
    D, L = medidas(id); R = D / 2; r = .328; zc = L / 2; rf = rf_esf(r, zc); h = .026; O = aro_marco(R, 0, h, .034, "librea", 16, .0045, 0) + aro_marco(R, L - h, h, .034, "librea", 16, .0045, 1)
    O += [esf(r, zc, "titanio", 44, 11, .5, None, zc - .010), esf(r, zc, "titanio", 44, 11, .5, zc + .010, None), rev([(r - .001, zc - .012), (r + .020, zc - .012), (r + .022, zc - .010), (r + .022, zc + .010), (r + .020, zc + .012), (r - .001, zc + .012)], "librea", 44, .5, 30), clavos(aro(r + .011, zc + .012, 32, .05, "Z", .5) + aro(r + .011, zc - .012, 32, .05, "-Z", .5), .0040, .0036, "acero", "hexl", otro="laton", cada=[7, 22, 45], falta=[13])]
    O += [cordon_rf(rf, zc + s * .10, "titanio_quemado", .008, .0012, .5, 44) for s in (-1, 1)]
    # cuatro postes con pies y orejas en la brida del diafragma
    for i in range(4):
        a = TAU * (i + .5) / 4; c, s = math.cos(a), math.sin(a); q = R - .017; O += [rad(caja("or", (.030, .060, .018), "librea", (0, 0, 0), .003, 1), a, r + .026, zc, .5), tubo("po", [(q * c, q * s, h * .8), (q * c, q * s, zc), (q * c, q * s, L - h * .8)], .0085, "titanio", 10, zonas=[0, .5, 1])]
        for z, zn in ((h, 0), (L - h - .012, 1), (zc - .018, .5), (zc + .009, .5)): t = rev([(.0135, z), (.0135, z + .012)], "aluminio", 6, zn, 20, tapa=(True, True)); mover(t, (q * c, q * s, 0)); O.append(t)
    # boca de liquido abajo con filtro y caneria, boca de gas arriba
    zb, zt = zc - r, zc + r; O += Zc([rev([(0, zb - .022), (.014, zb - .022), (.014, zb - .012), (.026, zb - .010), (.030, zb + .004), (.036, zb + .010)], "titanio", 20, 0, 40), rev([(.036, zt - .010), (.030, zt - .004), (.026, zt + .010), (.014, zt + .012), (.014, zt + .020), (0, zt + .020)], "titanio", 20, 0, 40), tubo("li", [(0, 0, zb - .016), (.05, .035, zb - .016), (.16, .11, zb - .010), (.245, .17, zb + .06), (.262, .182, zb + .16)], .0062, "acero", 8, .025), tubo("lg", [(0, 0, zt + .015), (-.05, .03, zt + .015), (-.17, .10, zt + .0), (-.25, .15, zt - .08), (-.27, .16, zt - .19)], .0050, "acero", 8, .025)], .5)
    f = [rev([(0, -.045), (.010, -.043), (.015, -.034), (.015, .034), (.010, .043), (0, .045)], "acero", 16, 0, 40), rev([(.0155, -.006), (.0155, .006)], "aluminio_oro", 16)]; hacia(f, V3((.105, .0725, zb - .013)), V3((.8, .56, .05))); O.append(Zc(f, .5))
    # calefactores pegados, termistores, manta, conector
    for a, z, w, h_ in ((.85, -.12, .13, .10), (.20, -.12, .13, .10), (2.2, .12, .13, .10), (4.0, .12, .13, .10)): O.append(chapa(rf, a, zc + z, w, h_, .0011, "mli_ambar", .008, 5, 4, .5)); p0 = _punto(rf, a, w * .35, zc + z + (h_ * .5 if z < 0 else -h_ * .5), .002)[0]; O.append(Zc(tubo("w", [p0, _punto(rf, a, w * .45, zc + z * .35, .006)[0], _punto(lambda q: r + .022, a, w * .55, zc - .004, .004)[0], _punto(lambda q: r + .022, a + .35, 0, zc + .002, .004)[0]], .0016, "plastico_blanco", 5, .012, seg=2), .5))
    O += [Zc(rad(caja("cn", (.022, .050, .036), "aluminio_negro", (0, 0, 0), .003, 1), 1.25, r + .032, zc), .5), chapa(rf, .55, zc + .15, .16, .13, .0016, "mli_plata", .02, 5, 4, .5, .15, arruga=lambda s, t: .0014 * math.sin(s * 120) * math.sin(t * 140)), cinta(rf, .55, zc + .215, .18, .018, "cinta_plata", .0005, .5, .15, 5, 2, 3)]
    O += [cals("corrosivo", rf, 1.02, zc + .11, .075, 0, .5), cals("placa_tanque", rf, 1.55, zc + .11, .045, 0, .5), cals("hipergolico", rf, .53, zc - .205, .040, 0, .5), cal("serie_7", R, .72, h / 2, .015, 0, 0), cals("quemadura_0", rf, 1.6, zc - .10, .10, 0, .5)]
    return pz(id, O, ao=.14)
def copv(r, z0, z1, hd, rb, zf, banda=None, mb="librea", lados=40, md="carbono_mate", mc="carbono", cx=0.0, cy=0.0, zunchos=(), sem=0, nd=8):
    """Botellon bobinado: domos elipticos, cilindro con zunchos, banda pintable y cruces de fibra en los hombros."""
    t0 = math.asin(rb / r); A = [(r * math.sin(t), z0 + hd - hd * math.cos(t)) for t in lin(t0, pi / 2, nd)]; B = [(q, z0 + z1 - z) for q, z in A[::-1]]; O = [rev(A, md, lados, zf, 60), rev(B, md, lados, zf, 60)]; za, zb = z0 + hd, z1 - hd
    if banda: O += [rev([(r, za), (r, banda[0])], mc, lados, zf, 50), rev([(r - .0002, banda[0] - .001), (r + r * .006, banda[0] + r * .01), (r + r * .006, mezcla(banda[0], banda[1], .5)), (r + r * .006, banda[1] - r * .01), (r - .0002, banda[1] + .001)], mb, lados, zf, 50), rev([(r, banda[1]), (r, zb)], mc, lados, zf, 50)]
    else: O.append(rev([(r, za), (r, zb)], mc, lados, zf, 50))
    for z, h in zunchos: O.append(rev([(r - .0002, z - h / 2), (r + r * .014, z - h * .42), (r + r * .014, z + h * .42), (r - .0002, z + h / 2)], md, lados, zf(z), 25))
    dm = lambda s: (lambda z: r * math.sqrt(max(1e-4, 1 - ((za - z) / hd) ** 2)) if s < 0 else r * math.sqrt(max(1e-4, 1 - ((z - zb) / hd) ** 2))); n = 9
    for s in (-1, 1):
        for i in range(n * 2): k = 1 if i % 2 else -1; O.append(sup([[_punto(dm(s), TAU * i / (2 * n) + k * t * .8, w * r * .045 * (1 - .35 * t), (za - hd * .80 * t if s < 0 else zb + hd * .80 * t), r * .006)[0] for w in ((1, -1) if s < 0 else (-1, 1))] for t in lin(0, 1, 5)], mc, 0 if s < 0 else 1, suave=60))
    if cx or cy: mover(O, (cx, cy, 0))
    return O
def boquilla_copv(z, s, r, m="titanio", mt="acero", zn=0.0, cx=0.0, cy=0.0, ciega=False):
    """Boquilla metalica del polo, con tuerca y racor (o ciega). s = 1 arriba, -1 abajo."""
    if ciega: o = [rev([(r * 1.5, -r * .5), (r * 1.35, r * .1), (r, r * .3), (r, r * .9), (r * .92, r), (r * .45, r), (r * .40, r * .8), (0, r * .8)], m, 20, 0, 40)]; hacia(o, V3((cx, cy, z)), V3((0, 0, s))); return Zc(o, zn)
    o = [rev([(r * 1.5, -r * .5), (r * 1.35, r * .1), (r, r * .3), (r, r * .9), (r * .92, r)], m, 20, 0, 40), torno("tu", [(r * .92, r), (r * .92, r * 1.7)], mt, 6, tapa=(False, True), zonas=[0, 0], suave=20), rev([(r * .5, r * 1.7), (r * .5, r * 2.3), (0, r * 2.3)], "laton", 12, 0, 30)]; hacia(o, V3((cx, cy, z)), V3((0, 0, s))); return Zc(o, zn)
@pieza("tanque_xenon")
def tanque_xenon(id):
    D, L = medidas(id); R = D / 2; r = .268; z0, z1 = .068, L - .068; hd = .19; za, zb = z0 + hd, z1 - hd; zf = lambda z: min(1, max(0, (z - za) / (zb - za))); h = .030
    O = aro_marco(R, 0, h, .030, "librea", 18, .0045, 0) + aro_marco(R, L - h, h, .030, "librea", 18, .0045, 1) + copv(r, z0, z1, hd, .030, zf, (za + .055, zb - .055), zunchos=((za + .020, .030), (zb - .020, .030)))
    for z, s, zn in ((z0, -1, 0), (z1, 1, 1)):
        O += boquilla_copv(z + s * .006, s, .024, zn=zn)
        for i in range(6): a = TAU * (i + .5) / 6; c, q = math.cos(a), math.sin(a); O += [Zc(viga("ra", (.036 * c, .036 * q, z + s * .010), ((R - .020) * c, (R - .020) * q, h * .55 if s < 0 else L - h * .55), .010, .022, "librea"), zn)]
        O.append(Zc(rev([(.030, z + s * .002), (.050, z + s * .002), (.050, z + s * .018), (.030, z + s * .018)][::1] if s > 0 else [(.030, z - .018), (.050, z - .018), (.050, z - .002), (.030, z - .002)], "aluminio", 24, 0, 25), zn))
    for i in range(4):  # flejes que guian la dilatacion
        a = TAU * (i + .1) / 4; c, q = math.cos(a), math.sin(a); O.append(tubo("po", [((R - .013) * c, (R - .013) * q, h * .8), ((R - .013) * c, (R - .013) * q, L - h * .8)], .0060, "titanio", 8, zonas=[0, 1]))
    O += [Zc(tubo("li", [(0, 0, L - .005 - .010), (.040, .028, L - .008), (.13, .09, L - .012), (.205, .143, L - .06), (.222, .155, L - .13)], .0045, "acero", 8, .02), 1), Zc(rad([caja("tr", (.020, .032, .046), "aluminio_negro", (0, 0, 0), .003, 1), tubo("w", [(0, 0, -.022), (.004, 0, -.05), (-.004, .03, -.085)], .0022, "plastico_naranja", 5, .01)], .61, r + .012, zb + .02), 1)]
    O += [cinta(r + .0016, 1.28, mezcla(za, zb, .30), .12, .022, "cinta_plata", .0005, .3, .1, 6, 1, 2), chapa(r + .0016, 1.15, mezcla(za, zb, .72), .11, .075, .0008, "imprimacion", .012, 5, 1, .72), chapa(r + .0016, 5.0, L / 2, .15, .13, .0012, "fibra_vidrio", .02, 6, 1, .5), chapa(r + .0016, .18, L / 2 - .05, .040, .030, .0018, "cobre", .004, 2, 1, .42)]
    O += [cal("gas_comprimido", r + .0016, .72, L / 2 + .052, .085, 0, zf(L / 2 + .05)), cal("alta_presion", r + .0016, .72, L / 2 - .055, .058, 0, zf(L / 2 - .055)), cal("placa_tanque", r + .0016, 1.45, L / 2, .046, 0, .5), cal("serie_9", R, .72, h / 2, .016, 0, 0), cal("rasponazo_1", r + .0016, .35, L / 2 + .06, .06, .7, .6), cal("saltado_1", r + .0016, .95, za + .085, .05, 0, zf(za + .085))]
    return pz(id, O, ao=.12)
@pieza("copv_helio")
def copv_helio(id):
    D, L = medidas(id); R = D / 2; r = .120; q = .172; e = .018; z0, z1 = .062, L - .062; hd = .080; za, zb = z0 + hd, z1 - hd; zf = lambda z: min(1, max(0, (z - za) / (zb - za))); O = []
    # platos con alivianados
    ag = [[(.055 * math.cos(t) + 0, .055 * math.sin(t)) for t in lin(0, TAU, 17)[:-1]]] + [[(.188 * math.cos(a) + .026 * math.cos(t), .188 * math.sin(a) + .026 * math.sin(t)) for t in lin(0, TAU, 13)[:-1]] for a in (0, pi / 2, pi, 1.5 * pi)]
    for z, zn in ((e / 2, 0), (L - e / 2, 1)): p = placa("pl", [(R * .985 * math.cos(t), R * .985 * math.sin(t)) for t in lin(0, TAU, 49)[:-1]], e * .7, "aluminio_cepillado", "XY", 0, ag); mover(p, (0, 0, z)); O.append(Zc(p, zn))
    for z, zn in ((0, 0), (L - .034, 1)): O += aro_marco(R, z, .034, .012, "librea", 20, .0045, zn, cara=False)
    for i in range(4):
        a = pi / 4 + i * pi / 2; c, s = math.cos(a), math.sin(a); O += copv(r, z0, z1, hd, .018, zf, (za + .16, zb - .16), lados=32, cx=q * c, cy=q * s, zunchos=((za + .03, .04), (za + .11, .024), (zb - .03, .04), (zb - .11, .024)), nd=6) + boquilla_copv(z0 + .002, -1, .0155, zn=0, cx=q * c, cy=q * s) + boquilla_copv(z1 - .002, 1, .0155, zn=1, cx=q * c, cy=q * s)
        b = i * pi / 2; O.append(tubo("ti", [(.262 * math.cos(b), .262 * math.sin(b), e), (.262 * math.cos(b), .262 * math.sin(b), L - e)], .0075, "titanio", 8, zonas=[0, 1])); O += [clavos([(V3((.262 * math.cos(b), .262 * math.sin(b), z)), V3((0, 0, k)), zn) for z, k, zn in ((e, 1, 0), (L - e, -1, 1))], .015, .012, "acero", "hex", otro="laton", cada=[0] if i == 1 else [])]
        O.append(Zc(tubo("co", [(q * c, q * s, L - .030), (q * c * .82, q * s * .82, L - .026), (.060 * c, .060 * s, L - .026), (.018 * c, .018 * s, L - .040)], .0052, "acero", 8, .014), 1))
    # separadores de goma, colector con valvula y manometro
    for t in (.28, .72): z = mezcla(za, zb, t); O.append(Zc(rev([(.030, z - .020), (.050, z - .020), (.050, z + .020), (.030, z + .020)], "goma", 20, 0, 25), t)); O.append(tubo("ej", [(0, 0, e), (0, 0, L - .10)], .020, "aluminio", 12, zonas=[0, 1])) if t < .5 else None
    for t in (.28, .72):  # flejes alrededor de las cuatro
        z = mezcla(za, zb, t); P = []; 
        for i in range(4):
            a = pi / 4 + i * pi / 2; P += [(q * math.cos(a) + (r + .004) * math.cos(a + d), q * math.sin(a) + (r + .004) * math.sin(a + d)) for d in lin(-pi / 4, pi / 4, 6)]
        O.append(Zc(sup([[(x, y, z - .011) for x, y in P], [(x * 1.004, y * 1.004, z - .010) for x, y in P], [(x * 1.004, y * 1.004, z + .010) for x, y in P], [(x, y, z + .011) for x, y in P], [(x, y, z - .011) for x, y in P]], "acero", 0, True, 40), t))
    O += Zc([rev([(0, L - .075), (.030, L - .075), (.030, L - .030), (.024, L - .024), (.012, L - .024), (.012, L - .006), (0, L - .006)], "aluminio_oro", 20, 0, 30), caja("so", (.034, .034, .036), "plastico_negro", (.045, 0, L - .052), .004, 1), tubo("w", [(.055, .010, L - .036), (.080, .030, L - .022), (.150, .060, L - .020), (.255, .085, L - .024)], .0028, "plastico_rojo", 6, .015)], 1)
    a = pi / 4; X = lambda n_: (q * math.cos(a), q * math.sin(a)); O2 = [cal("he", r + .0012, .72, mezcla(za, zb, .56), .12, 0, .56), cal("alta_presion", r + .0012, .72, mezcla(za, zb, .40), .058, 0, .40), cal("placa_tanque", r + .0012, .72, mezcla(za, zb, .770), .040, 0, .74), cal("rasponazo_0", r + .0012, 1.25, mezcla(za, zb, .64), .06, .6, .64), cinta(r + .0012, .2, mezcla(za, zb, .47), .07, .018, "cinta_plata", .0004, .47, .08, 5, 1, 2)]; mover(O2, (*X(0), 0)); O += O2
    O3 = [cal("he", r + .0012, .2, mezcla(za, zb, .56), .12, 0, .56), chapa(r + .0012, .55, mezcla(za, zb, .44), .07, .05, .0007, "imprimacion", .008, 4, 1, .44)]; mover(O3, (q * math.cos(-a), q * math.sin(-a), 0)); O4 = [cal("he", r + .0012, 1.45, mezcla(za, zb, .56), .12, 0, .56), cal("serie_3", r + .0012, 1.45, mezcla(za, zb, .42), .020, 0, .42)]; mover(O4, (q * math.cos(3 * a), q * math.sin(3 * a), 0)); O += O3 + O4
    return pz(id, O, ao=.12)
@pieza("botella_nitrogeno")
def botella_nitrogeno(id):
    D, L = medidas(id); R = D / 2; r = .160; z0, z1 = .030, L - .105; hd = .095; za, zb = z0 + hd, z1 - hd; zf = lambda z: min(1, max(0, (z - za) / (zb - za)))
    O = copv(r, z0, z1, hd, .024, zf, (za + .05, zb - .05), zunchos=((za + .020, .026), (zb - .020, .026)), lados=36)
    # pie de goma y collar protector con ventanas, los dos del diametro nominal
    O += [rev([(R - .012, 0), (R - .003, 0), (R, .003), (R, .050), (R - .004, .058), (r - .012, .066), (r - .040, .056), (R - .014, .036), (R - .012, 0)], "goma", 40, 0, 30)] + boquilla_copv(z0 + .002, -1, .020, m="aluminio", ciega=True)
    V = [(TAU * i / 4 + .30, TAU * i / 4 + 1.27, L - .085, L - .032) for i in range(4)]; O += pared_hueca(R, .006, L - .150, L - .003, V, "librea", "librea", 40, lambda z: 1); O += [Zc(rev([(R, L - .003), (R - .0015, L), (R - .0045, L), (R - .006, L - .003)], "goma", 40, 1, 40), 1), rev([(r - .0105, L - .168), (R - .001, L - .152), (R, L - .150)], "librea", 40, 1, 40), rev([(R - .006, L - .149), (R - .0075, L - .151), (r - .0105, L - .167)], "librea", 40, 1, 40), clavos(aro(R, L - .140, 8, .2, zn=1), .0050, .0032, "acero", "allen", otro="laton", cada=[2], falta=[5])]
    # valvula con volante, manometro y salida
    zt = z1 - .004; O += Zc([rev([(.034, zt - .008), (.030, zt + .004), (.022, zt + .008), (.022, zt + .018), (.016, zt + .020), (.016, zt + .052), (.010, zt + .056), (.010, zt + .070)], "laton", 20, 0, 35), acostar([rev([(.0095, .012), (.0095, .036), (.0125, .037), (.0125, .046), (.0060, .046), (.0060, .040), (0, .040)], "laton", 14, 0, 30)])], 1); mover(O[-1][-1] if isinstance(O[-1], list) else O[-1], (0, 0, zt + .034))
    vol = [toro("vo", .026, .0045, "plastico_negro", zt + .075, 24, 8), rev([(.008, zt + .066), (.008, zt + .080), (0, zt + .081)], "acero", 10, 0, 30)] + [viga("ra", (0, 0, zt + .074), (.026 * math.cos(b), .026 * math.sin(b), zt + .075), .005, .004, "plastico_negro") for b in (0, TAU / 3, 2 * TAU / 3)]; O += Zc(vol, 1)
    man = [rev([(0, 0), (.019, 0), (.0205, .002), (.0205, .011), (.0185, .013), (.0175, .011), (0, .0108)], ["laton"] * 5 + ["plastico_blanco"], 22, 0, 30), caja("ag", (.0016, .015, .0004), "plastico_rojo", (.002, .004, .0113), 0, rot=(0, 0, -.6)), rev([(.0172, .0124), (0, .0126)], "vidrio", 18)]; n = V3((math.cos(.7), math.sin(.7), .55)).normalized(); hacia(man, V3((.034 * math.cos(.7), .034 * math.sin(.7), zt + .046)), n); O += Zc(man, 1) + [Zc(tubo("mm", [(.010 * math.cos(.7), .010 * math.sin(.7), zt + .034), (.036 * math.cos(.7), .036 * math.sin(.7), zt + .047)], .0040, "laton", 8), 1)]
    O += [cal("n2", r + .001, .72, mezcla(za, zb, .60), .085, 0, .60), cal("gas_comprimido", r + .001, .72, mezcla(za, zb, .32), .062, 0, .32), cal("inspeccion", r + .001, 1.65, mezcla(za, zb, .5), .032, .05, .5), cal("rasponazo_2", r + .001, 1.1, mezcla(za, zb, .7), .05, .5, .7), cal("alta_presion", r + .001, .05, mezcla(za, zb, .5), .036, 0, .5), chapa(r + .001, 5.2, mezcla(za, zb, .5), .09, .07, .0007, "pintura_vieja", .012, 5, 1, .5), cinta(r + .001, 1.75, mezcla(za, zb, .75), .07, .016, "cinta_aislante", .0004, .75, .05, 5, 1, 1)]
    return pz(id, O, ao=.09)

ORDEN = [e["id"] for e in json.load(open(os.path.join(RAIZ, "datos", "piezas.json"), encoding="utf8"))["piezas"] if e["cat"] in ("narices", "tanques")]
if __name__ == "__main__": principal("tanques", ORDEN)

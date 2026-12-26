#!/usr/bin/env python3
"""Catalogo de piezas -> datos/piezas.json (una pieza por linea). Fuente unica para la simulacion, el editor y los modelos.

Campos: id, n[es,en], cat, tipo, niv (0 agua .. 5 interplanetario), d[min,max,def] diametro m, l[min,max,def] largo m,
 m masa seca a tamano por defecto (0 = la calcula la simulacion), me exponente de masa con la escala, $ costo, T temperatura maxima K,
 imp tolerancia de impacto m/s, rad 1 = se pega al costado, sin 1 = no acepta piezas al costado; x = datos propios del tipo.
La malla se llama igual que la pieza y se modela en metros al tamano por defecto."""
import json, os
L = []
def P(id, es, en, cat, tipo, niv, d, l, m, c, T=800, imp=12, rad=0, me=2.6, **x):
    f = lambda v: [v, v, v] if not isinstance(v, (list, tuple)) else list(v)
    e = dict(id=id, n=[es, en], cat=cat, tipo=tipo, niv=niv, d=f(d), l=f(l), m=m, c=c, T=T, imp=imp); 
    if rad: e["rad"] = rad
    if me != 2.6: e["me"] = me
    if x: e["x"] = x
    assert id not in [q["id"] for q in L], id; L.append(e)

# ===== AGUA Y PATIO =====
A = "agua"
P("botella_500", "Botella PET de 0,5 L", "0.5 L PET bottle", A, "botella", 0, .065, .205, .024, 0, 345, 9, vol=.00053, pmax=11.5, pet=1)
P("botella_1500", "Botella PET de 1,5 L", "1.5 L PET bottle", A, "botella", 0, .088, .315, .042, 0, 345, 9, vol=.00156, pmax=10.5, pet=1)
P("botella_2000", "Botella PET de 2 L", "2 L PET bottle", A, "botella", 0, .108, .315, .050, 0, 345, 9, vol=.00208, pmax=10.0, pet=1)
P("botella_3000", "Botella PET de 3 L", "3 L PET bottle", A, "botella", 0, .122, .36, .068, 1, 345, 9, vol=.00312, pmax=9.0, pet=1)
P("botella_fibra", "Botella reforzada con fibra", "Fiber-wrapped bottle", A, "botella", 0, .112, .315, .135, 18, 390, 14, vol=.00208, pmax=24, pet=0)
P("acople_botella", "Acople de botellas", "Bottle coupler", A, "acople_agua", 0, .034, .055, .012, 3, 345, 10)
P("boquilla_217", "Boquilla abierta 21,7 mm", "Open neck nozzle 21.7 mm", A, "boquilla", 0, .034, .03, .006, 0, 345, 12, garganta=.0217, cd=.97)
P("boquilla_15", "Boquilla 15 mm", "15 mm nozzle", A, "boquilla", 0, .034, .045, .011, 2, 345, 12, garganta=.015, cd=.96)
P("boquilla_9", "Boquilla 9 mm de manguera", "9 mm hose-fitting nozzle", A, "boquilla", 0, .034, .055, .014, 4, 345, 12, garganta=.009, cd=.95)
P("aleta_carton", "Aleta de cartón", "Cardboard fin", A, "aleta", 0, [.04, .3, .10], [.05, .4, .14], .006, 0, 400, 6, rad=1, mat="carton", esp=.004, punta=.45, flecha=.55)
P("aleta_coroplast", "Aleta de plástico corrugado", "Corrugated plastic fin", A, "aleta", 0, [.04, .3, .10], [.05, .4, .13], .009, 1, 360, 9, rad=1, mat="coroplast", esp=.004, punta=.5, flecha=.4)
P("aleta_impresa", "Aleta impresa en 3D", "3D-printed fin", A, "aleta", 0, [.04, .25, .09], [.05, .3, .12], .014, 3, 340, 11, rad=1, mat="pla", esp=.003, punta=.4, flecha=.7, perfil=1)
P("cono_papel", "Cono de papel", "Paper cone", A, "nariz", 0, [.06, .13, .108], [.08, .3, .17], .012, 0, 420, 4, forma="cono", pared=.0006)
P("punta_tenis", "Punta de pelota de tenis", "Tennis ball nose", A, "nariz", 0, .108, .12, .075, 2, 400, 25, forma="esfera")
P("cono_botella", "Punta de botella cortada", "Cut-bottle nose", A, "nariz", 0, .108, .13, .022, 0, 345, 9, forma="ojiva", pared=.0004)
P("lastre_arcilla", "Lastre de arcilla", "Clay ballast", A, "lastre", 0, [.03, .12, .07], .02, .05, 0, 900, 40, mmin=.005, mmax=.4)
P("paracaidas_bolsa", "Paracaídas de bolsa", "Garbage-bag parachute", A, "paracaidas", 0, .108, .12, .03, 1, 360, 9, area=.55, cd=.75, qmax=220, clase="bolsa")
P("temporizador", "Temporizador de cuerda", "Wind-up timer", A, "temporizador", 0, .035, .04, .014, 3, 350, 10, rad=1, tmax=12)
P("capsula_huevo", "Cápsula para huevo", "Egg capsule", A, "carga", 0, .108, .17, .095, 2, 345, 7, clase="huevo", fragil=1)
P("camara_mini", "Cámara en miniatura", "Mini camera", A, "camara", 0, .03, .045, .018, 25, 340, 12, rad=1)
P("altimetro_mini", "Altímetro de bolsillo", "Pocket altimeter", A, "sensor", 0, .025, .04, .010, 30, 340, 12, rad=1, clase="altimetro")

# ===== MODELISMO =====
A = "modelismo"
P("tubo_carton", "Tubo de cartón", "Cardboard tube", A, "tubo", 1, [.013, .11, .025], [.04, 1.5, .32], 0, 0, 480, 7, mat="carton", pared=.00035)
P("ojiva_plastica", "Ojiva de plástico", "Plastic ogive", A, "nariz", 1, [.013, .11, .025], [.02, .5, .10], 0, 2, 360, 12, forma="ojiva", pared=.0012, mat="plastico")
P("cono_balsa", "Cono de balsa", "Balsa cone", A, "nariz", 1, [.013, .11, .025], [.02, .4, .075], 0, 2, 480, 9, forma="cono", mat="balsa", solido=1)
P("nariz_eliptica", "Nariz elíptica", "Elliptical nose", A, "nariz", 1, [.013, .11, .025], [.015, .3, .045], 0, 2, 360, 12, forma="elipse", pared=.0012, mat="plastico")
P("reduccion_modelo", "Reducción", "Transition", A, "adaptador", 1, [.013, .2, .034], [.015, .3, .045], 0, 1, 480, 8, d2=.025, mat="balsa", pared=.002)
P("acople_modelo", "Acople de tubos", "Tube coupler", A, "estructura", 1, [.013, .11, .025], [.01, .1, .02], .003, 0, 480, 10, mat="carton")
P("aleta_balsa", "Aleta de balsa", "Balsa fin", A, "aleta", 1, [.02, .2, .05], [.02, .25, .06], .0025, 0, 480, 6, rad=1, mat="balsa", esp=.0024, punta=.55, flecha=.6)
P("aleta_plastica", "Aleta de plástico", "Plastic fin", A, "aleta", 1, [.02, .2, .045], [.02, .25, .055], .003, 1, 360, 11, rad=1, mat="plastico", esp=.0016, punta=.35, flecha=.9, perfil=1)
P("aleta_contrachapada", "Aleta de contrachapado", "Plywood fin", A, "aleta", 1, [.03, .3, .08], [.04, .4, .11], .014, 2, 500, 12, rad=1, mat="contrachapado", esp=.003, punta=.5, flecha=.5)
P("soporte_motor", "Soporte de motor", "Motor mount", A, "estructura", 1, [.02, .11, .025], [.03, .2, .07], .006, 1, 520, 10, mat="carton", porta=1)
for i, n, D, Lo, tot, prop, It, Fm, tb, dl in (("a8", "A8-3", .0175, .07, .0162, .0031, 2.5, 9.7, .73, 3), ("b6", "B6-4", .0175, .07, .0201, .0056, 4.9, 12.1, .85, 4), ("c6", "C6-5", .0175, .07, .0257, .0108, 8.8, 14.1, 1.86, 5),
        ("d12", "D12-5", .024, .07, .0426, .0211, 16.8, 29.7, 1.65, 5), ("e12", "E12-6", .024, .095, .0589, .0359, 27.2, 33.8, 2.44, 6), ("f15", "F15-6", .029, .114, .102, .060, 49.6, 25.3, 3.45, 6), ("g80", "G80-7", .029, .124, .128, .0625, 136.6, 108.6, 1.69, 7)):
    P("motor_" + i, "Motor " + n, n + " motor", A, "solido", 1, D, Lo, round(tot - prop, 4), dict(a=3, b=3, c=4, d=6, e=8, f=18, g=35)[i[0]], 700, 12, curva="modelo_" + ("bp" if i not in ("g80",) else "ap"), prop=prop, It=It, Fmax=Fm, tb=tb, retardo=dl, eyeccion=1, color=i[0])
P("guia_lanzamiento", "Guía de varilla", "Launch lug", A, "guia", 1, .005, .05, .0006, 0, 450, 10, rad=1)
P("cinta_freno", "Cinta de freno", "Streamer", A, "paracaidas", 1, [.018, .06, .025], .05, .004, 1, 420, 12, area=.05, cd=.35, qmax=2500, clase="cinta")
P("paracaidas_modelo", "Paracaídas de modelismo", "Model parachute", A, "paracaidas", 1, [.018, .11, .025], [.04, .15, .06], .008, 3, 400, 12, area=.16, cd=.78, qmax=900, clase="redondo")
P("bahia_transparente", "Bahía transparente", "Clear payload bay", A, "bahia", 1, [.018, .11, .025], [.04, .4, .1], .009, 3, 350, 9)
P("altimetro_modelo", "Altímetro con eyección", "Ejection altimeter", A, "sensor", 1, .02, .06, .012, 45, 350, 12, rad=1, clase="altimetro", dispara=1)

# ===== ALTA POTENCIA =====
A = "potencia"
P("tubo_fibra", "Tubo de fibra de vidrio", "Fiberglass tube", A, "tubo", 2, [.038, .5, .102], [.15, 4, 1.2], 0, 60, 480, 16, mat="fibra", pared=.0016)
P("tubo_carbono", "Tubo de fibra de carbono", "Carbon fiber tube", A, "tubo", 2, [.038, .8, .102], [.15, 5, 1.2], 0, 210, 520, 20, mat="carbono", pared=.0014)
P("nariz_vk", "Nariz Von Kármán con punta metálica", "Von Karman nose, metal tip", A, "nariz", 2, [.038, .8, .102], [.12, 3, .51], 0, 90, 900, 18, forma="vonkarman", mat="fibra", pared=.0018)
P("aleta_g10", "Aleta G10", "G10 fin", A, "aleta", 2, [.05, .6, .13], [.08, .9, .24], .19, 25, 520, 18, rad=1, mat="fibra", esp=.0032, punta=.4, flecha=.8, perfil=1)
P("aleta_carbono", "Aleta de carbono", "Carbon fin", A, "aleta", 2, [.05, .8, .12], [.08, 1.2, .24], .12, 80, 560, 22, rad=1, mat="carbono", esp=.0032, punta=.35, flecha=1.1, perfil=1)
P("aleta_aluminio", "Aleta de aluminio", "Aluminium fin", A, "aleta", 2, [.05, 1, .13], [.08, 1.5, .26], .34, 70, 700, 25, rad=1, mat="aluminio", esp=.0048, punta=.35, flecha=1.0, perfil=1)
for i, D, Lo, tot, prop, It, Fm, tb, c in (("h128", .029, .194, .206, .094, 172.9, 190, 1.29, 60), ("i284", .038, .298, .561, .306, 600.5, 390, 2.0, 95), ("j350", .038, .337, .651, .361, 697.3, 480, 1.92, 110), ("k550", .054, .41, 1.487, .89, 1539, 830, 3.1, 180),
        ("l1150", .075, .53, 3.674, 1.902, 3489, 1310, 3.1, 330), ("m1939", .098, .732, 8.988, 5.72, 10482, 2430, 5.6, 620), ("n2000", .098, 1.046, 12.28, 7.66, 13347, 2990, 6.9, 850), ("o5280", .15, .91, 23.5, 15.2, 30580, 6500, 5.9, 1900)):
    P("motor_" + i, "Motor " + i.upper(), i.upper() + " motor", A, "solido", 2, D, Lo, round(tot - prop, 3), c, 800, 22, curva="ap", prop=prop, It=It, Fmax=Fm, tb=tb, retardo=0)
P("motor_hibrido", "Motor híbrido N₂O", "N2O hybrid motor", A, "hibrido", 2, [.054, .4, .102], [.6, 5, 1.7], 6.2, 900, 800, 20, F=2600, isp=212, isp_sl=205, dens=700, grif=1)
P("bahia_avionica", "Bahía de aviónica", "Avionics bay", A, "sensor", 2, [.038, .8, .102], [.08, .8, .25], .55, 240, 430, 18, clase="altimetro", dispara=1, mando=1)
P("paracaidas_piloto_hp", "Paracaídas piloto", "Drogue parachute", A, "paracaidas", 2, [.038, .5, .102], [.08, .6, .15], .22, 45, 420, 18, area=.65, cd=1.4, qmax=9000, clase="cruz", piloto=1)
P("paracaidas_principal_hp", "Paracaídas principal", "Main parachute", A, "paracaidas", 2, [.038, .5, .102], [.12, 1, .3], .75, 160, 420, 18, area=7.3, cd=1.9, qmax=700, clase="redondo")
P("radiofaro_gps", "Radiofaro GPS", "GPS beacon", A, "sensor", 2, .03, .11, .07, 190, 360, 20, rad=1, clase="baliza")
P("frenos_aire", "Frenos de aire", "Airbrakes", A, "frenos", 2, [.075, 12, .102], [.08, 6, .14], .6, 280, 600, 16, cda=1.1)
P("separador_hp", "Separador por carga de pólvora", "Black-powder separator", A, "desacople", 2, [.038, .5, .102], [.05, .4, .1], .28, 60, 520, 16, dv=3, metodo="piro")
P("boton_riel", "Botón de riel", "Rail button", A, "guia", 2, .012, .02, .006, 4, 450, 25, rad=1, riel=1)
P("camara_externa", "Cámara carenada", "Shrouded camera", A, "camara", 2, .035, .14, .09, 85, 420, 18, rad=1)

# ===== NARICES Y COFIAS =====
A = "narices"
P("nariz_conica", "Nariz cónica", "Conical nose", A, "nariz", 3, [.2, 25, 3.7], [.2, 60, 6], 0, 60000, 1100, 14, forma="cono", mat="aluminio", pared=.004)
P("nariz_ogival", "Nariz ogival", "Ogive nose", A, "nariz", 3, [.2, 25, 3.7], [.2, 60, 7], 0, 70000, 1100, 14, forma="ojiva", mat="aluminio", pared=.004)
P("nariz_haack", "Nariz Haack de compuesto", "Composite Haack nose", A, "nariz", 3, [.2, 20, 3.7], [.2, 60, 8], 0, 140000, 1000, 14, forma="haack", mat="carbono", pared=.006)
P("nariz_acero", "Nariz de acero inoxidable", "Stainless steel nose", A, "nariz", 4, [1, 20, 9], [1, 60, 13], 0, 180000, 1500, 18, forma="ojiva", mat="inox", pared=.004)
P("nariz_carga", "Punta con puerta de carga", "Cargo door nose", A, "nariz", 4, [1, 20, 9], [1, 60, 17], 0, 420000, 1500, 18, forma="ojiva", mat="inox", pared=.005, puerta=1, puerta_ang=110, cascara=1)
P("nariz_acelerador", "Nariz inclinada de acelerador", "Slanted booster nose", A, "nariz", 3, [.2, 12, 1.6], [.2, 20, 3], 0, 30000, 1000, 14, forma="oblicua", mat="compuesto", pared=.005)
P("nariz_roma", "Nariz roma de reentrada", "Blunt reentry nose", A, "nariz", 3, [.1, 12, 1.2], [.1, 10, 1.1], 0, 90000, 2600, 16, forma="roma", mat="ablativo", pared=.02)
P("aguja_aerodinamica", "Aguja aerodinámica", "Aerospike spike", A, "aguja", 3, [.1, 6, .6], [.3, 12, 2.2], 45, 25000, 1900, 14)
P("cofia", "Cofia de carga útil", "Payload fairing", A, "cofia", 3, [.4, 25, 5.2], [1, 60, 13], 0, 900000, 1000, 10, mat="sandwich", forma="ojiva")
P("cofia_ancha", "Cofia ensanchada", "Hammerhead fairing", A, "cofia", 3, [.4, 20, 3.7], [1, 60, 13], 0, 1100000, 1000, 10, mat="sandwich", forma="ancha", ancho=1.4)

# ===== TANQUES =====
A = "tanques"
P("tanque_aluminio", "Tanque de aluminio 2219", "Al 2219 tank", A, "tanque", 3, [.2, 20, 3.7], [.2, 90, 12], 0, 0, 480, 9, mat="al2219", domos="elipse")
P("tanque_alli", "Tanque de aluminio-litio", "Al-Li tank", A, "tanque", 3, [.2, 20, 3.7], [.2, 90, 12], 0, 0, 480, 9, mat="alli", domos="elipse")
P("tanque_inox", "Tanque de acero inoxidable", "Stainless steel tank", A, "tanque", 4, [.5, 25, 9], [.5, 120, 22], 0, 0, 1100, 16, mat="inox", domos="elipse")
P("tanque_compuesto", "Tanque de fibra de carbono", "Carbon composite tank", A, "tanque", 3, [.2, 14, 1.8], [.2, 60, 6], 0, 0, 430, 11, mat="carbono", domos="elipse")
P("tanque_globo", "Tanque globo presurizado", "Pressure-stabilised balloon tank", A, "tanque", 3, [.5, 12, 3.05], [.5, 60, 9], 0, 0, 1000, 6, mat="inox_fino", domos="elipse", globo=1)
P("tanque_criogenico", "Tanque criogénico con espuma", "Foam-insulated cryo tank", A, "tanque", 3, [.5, 20, 5], [.5, 90, 16], 0, 0, 520, 8, mat="alli_espuma", domos="elipse", aislado=1)
P("tanque_esferico", "Tanque esférico", "Spherical tank", A, "tanque", 3, [.15, 12, 1.4], [.15, 12, 1.4], 0, 0, 480, 10, mat="ti", domos="esfera")
P("tanque_toroidal", "Tanque toroidal", "Toroidal tank", A, "tanque", 3, [.4, 15, 2.6], [.1, 4, .7], 0, 0, 480, 10, mat="al2219", domos="toro")
P("tanque_conico", "Tanque cónico", "Conical tank", A, "tanque", 3, [.3, 20, 3.7], [.3, 60, 5], 0, 0, 480, 9, mat="al2219", domos="cono", d2=2.6)
P("tanque_descarte", "Tanque lateral descartable", "Drop tank", A, "tanque", 3, [.2, 12, 2.4], [1, 70, 13], 0, 0, 520, 9, mat="alli", domos="ojiva")
P("tanque_cabecera", "Tanque de cabecera para aterrizaje", "Landing header tank", A, "tanque", 4, [.3, 8, 2.2], [.3, 8, 2.2], 0, 0, 500, 12, mat="inox", domos="esfera", aislado=1, cabecera=1)
P("tanque_hidracina", "Tanque de hidracina con diafragma", "Hydrazine diaphragm tank", A, "tanque", 3, [.15, 4, .75], [.15, 4, .75], 0, 0, 480, 12, mat="ti", domos="esfera", prop="n2h4", diafragma=1)
P("tanque_xenon", "Tanque de xenón", "Xenon tank", A, "tanque", 4, [.15, 3, .6], [.2, 6, .9], 0, 0, 480, 12, mat="copv", domos="elipse", prop="xe")
P("copv_helio", "Botellones de helio (COPV)", "Helium COPV bottles", A, "presurizador", 3, [.1, 4, .6], [.2, 6, 1.1], 0, 0, 450, 12, rad=2, gas="he", pbar=380)
P("botella_nitrogeno", "Botella de nitrógeno", "Nitrogen bottle", A, "tanque", 3, [.05, 2, .35], [.1, 4, .7], 0, 0, 480, 14, rad=2, mat="copv", domos="elipse", prop="n2")

# ===== MOTORES LIQUIDOS =====  F vacio kN, isp vac/nivel del mar, Pc bar, relacion de expansion, De salida m, camaras
A = "motores"
def M(id, es, en, niv, D, Lo, m, c, prop, F, iv, isl, pc, eps, De, ciclo, est, card, enc, arr, nc=1, **x):
    P(id, es, en, A, "motor", niv, D, Lo, m, c, 1400, 12, me=2.5, prop=prop, F=F, isp=iv, isp_sl=isl, pc=pc, eps=eps, de=De, ciclo=ciclo, est=est, card=card, enc=enc, arr=arr, nc=nc, **x)
M("motor_pavesa", "Pavesa — alcohol y LOX", "Pavesa — alcohol/LOX", 3, .16, .42, 9.5, 9000, "etoh_lox", 5.4, 252, 216, 20, 4, .098, "presion", .5, 5, 1, .6)
M("motor_geiser", "Géiser — peróxido", "Geyser — peroxide", 3, .18, .45, 14, 12000, "h2o2", 10, 165, 145, 25, 5, .115, "mono", .3, 0, 50, .3)
M("motor_brasa", "Brasa — queroseno a presión", "Brasa — pressure-fed kerolox", 3, .75, 1.35, 52, 180000, "rp1_lox", 31, 317, 0, 9.3, 60, .72, "presion", .6, 5, 3, .8, vac=1)
M("motor_ascua", "Ascua — bomba eléctrica", "Ascua — electric pump", 3, .28, .72, 35, 260000, "rp1_lox", 27, 317, 291, 80, 12, .17, "electrico", .5, 5, 3, 1.0, kw=95)
M("motor_ascua_v", "Ascua V — vacío", "Ascua V — vacuum", 3, .95, 1.7, 48, 340000, "rp1_lox", 26.5, 343, 0, 80, 120, .92, "electrico", .5, 5, 6, 1.0, vac=1, kw=95)
M("motor_forja", "Forja — generador de gas", "Forja — gas generator", 3, 1.05, 2.9, 470, 1100000, "rp1_lox", 914, 311, 282, 97, 16, .94, "generador", .4, 6, 4, 1.6)
M("motor_forja_v", "Forja V — vacío", "Forja V — vacuum", 3, 3.3, 4.1, 630, 1500000, "rp1_lox", 981, 348, 0, 97, 165, 3.2, "generador", .39, 5, 6, 1.6, vac=1)
M("motor_coloso", "Coloso — el gigante", "Coloso — the giant", 4, 3.8, 5.8, 8400, 16000000, "rp1_lox", 7770, 304, 263, 70, 16, 3.66, "generador", 1, 6, 1, 3.2)
M("motor_boyero", "Boyero — ciclo cerrado rico en LOX", "Boyero — ox-rich staged", 4, 1.6, 3.7, 1240, 5200000, "rp1_lox", 1680, 331, 297, 148, 27, 1.49, "escalonado", .5, 6, 2, 2.2)
M("motor_gemelo", "Gemelo — dos cámaras", "Gemelo — twin chamber", 4, 3.1, 3.6, 5480, 14000000, "rp1_lox", 4150, 338, 311, 257, 36, 1.45, "escalonado", .47, 8, 1, 2.6, 2)
M("motor_cuarteto", "Cuarteto — cuatro cámaras y vernieres", "Cuarteto — four chambers + verniers", 3, 2.1, 2.7, 1090, 2300000, "rp1_lox", 1020, 320, 263, 61, 19, .72, "generador", .7, 0, 1, 2.0, 4, vernier=45)
M("motor_centella", "Centella — metano, flujo completo", "Centella — full-flow methalox", 4, 1.45, 3.1, 1630, 1900000, "ch4_lox", 2450, 350, 327, 300, 34.3, 1.3, "completo", .4, 15, 40, 1.4)
M("motor_centella_v", "Centella V — vacío", "Centella V — vacuum", 4, 2.45, 4.6, 1750, 2300000, "ch4_lox", 2530, 375, 0, 300, 110, 2.36, "completo", .4, 3, 40, 1.4, vac=1)
M("motor_helios", "Helios — hidrógeno, ciclo escalonado", "Helios — staged hydrolox", 4, 2.5, 4.3, 3180, 38000000, "lh2_lox", 2279, 452, 366, 206, 69, 2.3, "escalonado", .67, 10, 1, 3.4)
M("motor_baguala", "Baguala — hidrógeno, primera etapa", "Baguala — hydrolox booster", 4, 2.6, 5.2, 6740, 17000000, "lh2_lox", 3560, 412, 362, 102, 21.5, 2.43, "generador", .57, 6, 1, 2.8)
M("motor_nevada", "Nevada — hidrógeno, segunda etapa", "Nevada — hydrolox upper", 4, 2.1, 3.4, 1790, 9000000, "lh2_lox", 1033, 421, 0, 53, 27.5, 2.0, "generador", .8, 7, 3, 2.6, vac=1)
M("motor_boreal", "Boreal — expansor de hidrógeno", "Boreal — hydrogen expander", 4, 2.2, 4.1, 300, 12000000, "lh2_lox", 110, 462, 0, 44, 280, 2.14, "expansor", .4, 4, 15, 2.0, vac=1)
M("motor_alba", "Alba — hipergólico orbital", "Alba — orbital hypergolic", 3, 1.35, 2.2, 111, 2600000, "mmh_nto", 30, 324, 0, 11, 83, 1.3, "presion", 1, 6, 30, .35, vac=1)
M("motor_seda", "Seda — descenso regulable", "Seda — throttleable descent", 4, 1.55, 2.3, 179, 6000000, "mmh_nto", 45, 311, 0, 7.6, 47.5, 1.5, "presion", .1, 6, 12, .5, vac=1)
M("motor_despegue_lunar", "Zafiro — ascenso lunar", "Zafiro — lunar ascent", 4, .85, 1.25, 82, 3500000, "mmh_nto", 16, 311, 0, 8.3, 45.6, .79, "presion", 1, 0, 20, .3, vac=1)
M("motor_guardian", "Guardián — aborto y aterrizaje", "Guardian — abort and landing", 4, .36, 1.05, 62, 900000, "mmh_nto", 78, 262, 240, 69, 9, .285, "presion", .2, 0, 20, .1, rad=0)
M("motor_vernier", "Vernier", "Vernier", 3, .18, .5, 24, 90000, "rp1_lox", 4.6, 246, 206, 25, 6, .097, "generador", 1, 35, 2, .5)
M("motor_gota", "Gota — hidracina 440 N", "Gota — 440 N hydrazine", 3, .16, .32, 2.1, 160000, "n2h4", .445, 235, 0, 14, 60, .13, "mono", .4, 0, 5000, .05, vac=1)
M("motor_gota_xl", "Gota XL — hidracina 3 kN", "Gota XL — 3 kN hydrazine", 3, .32, .65, 9, 420000, "n2h4", 3.1, 238, 0, 20, 70, .29, "mono", .1, 0, 5000, .08, vac=1)
M("motor_suspiro", "Suspiro — iónico de xenón", "Suspiro — xenon ion", 4, .65, .55, 45, 8000000, "xe", .00237, 3500, 0, 0, 0, .55, "ionico", .2, 8, 100000, 5, vac=1, kw=60)
M("motor_nucleo", "Quilla — térmico nuclear", "Quilla — nuclear thermal", 5, 2.1, 6.4, 3400, 250000000, "lh2", 111, 900, 0, 70, 300, 1.95, "nuclear", .3, 4, 60, 12, vac=1)
M("motor_aeropua", "Aeropúa — tobera de altura variable", "Aeropua — altitude compensating", 4, 3.2, 1.9, 3400, 24000000, "lh2_lox", 1180, 436, 345, 58, 58, 3.0, "generador", .5, 3, 2, 2.0, puntual=1)   # no se inclina: abre mas un lado del anillo que el otro, y eso empuja de costado como tres grados de cardan
# Clases historicas que faltaban: alcohol, generador de gas clasico, hipergolicos de lanzador, cuatro camaras y sosten de hidrogeno.
M("motor_alambique", "Alambique — alcohol y oxígeno", "Alambique — alcohol and oxygen", 3, 1.3, 3.0, 860, 650000, "etoh_lox", 393, 241, 215, 21.9, 3.6, .746, "generador", .6, 0, 1, 2.6)
M("motor_yunque", "Yunque — generador de gas clásico", "Yunque — classic gas generator", 3, 1.5, 2.7, 960, 900000, "rp1_lox", 1030, 292, 262, 48.5, 8, 1.15, "generador", .9, 9, 1, 1.8)
M("motor_yunta", "Yunta — hipergólico de dos cámaras", "Yunta — twin-chamber hypergolic", 4, 2.6, 3.1, 740, 1800000, "mmh_nto", 2172, 297, 259, 54, 8, 1.1, "generador", 1, 5, 1, 1.2, 2)
M("motor_zorzal", "Zorzal — hipergólico de segunda etapa", "Zorzal — second-stage hypergolic", 4, 1.75, 2.8, 500, 1200000, "mmh_nto", 445, 316, 0, 57, 49, 1.64, "generador", 1, 4, 2, 1.0, vac=1)
M("motor_carancho", "Carancho — hipergólico de lanzador", "Carancho — booster hypergolic", 4, 1.2, 2.9, 790, 850000, "mmh_nto", 780, 287, 256, 57, 10.5, 1.05, "generador", 1, 6, 1, 1.2)
M("motor_carancho_v", "Carancho V — vacío", "Carancho V — vacuum", 4, 1.9, 3.5, 900, 950000, "mmh_nto", 805, 297, 0, 57, 31, 1.8, "generador", 1, 5, 1, 1.2, vac=1)
M("motor_malambo", "Malambo — hipergólico de ciclo cerrado", "Malambo — staged-combustion hypergolic", 4, 1.55, 3.0, 1180, 2600000, "mmh_nto", 1745, 316, 287, 157, 26.2, 1.43, "escalonado", .9, 7, 1, 1.6)
M("motor_chacarera", "Chacarera — hipergólico cerrado de vacío", "Chacarera — staged vacuum hypergolic", 4, 1.6, 2.35, 565, 1900000, "mmh_nto", 582, 326.5, 0, 148, 81, 1.48, "escalonado", .9, 4, 1, 1.4, vac=1)
M("motor_cacique", "Cacique — cuatro cámaras, el más fuerte", "Cacique — four chambers, the strongest", 4, 3.8, 4.1, 9500, 26000000, "rp1_lox", 7904, 337, 309, 245, 36.9, 1.43, "escalonado", .5, 6, 1, 3.0, 4)
M("motor_baqueano", "Baqueano — ciclo cerrado de una cámara", "Baqueano — single-chamber staged", 4, 1.7, 3.9, 2290, 9000000, "rp1_lox", 2090, 337.5, 311, 262, 37, 1.45, "escalonado", .3, 8, 1, 2.4)
M("motor_ronda", "Ronda — cuatro cámaras de vacío", "Ronda — four vacuum chambers", 3, 2.25, 1.6, 408, 900000, "rp1_lox", 298, 326, 0, 68, 82, .79, "generador", 1, 0, 1, 1.4, 4, vac=1, vernier=45)
M("motor_zonda", "Zonda — hidrógeno, etapa de sostén", "Zonda — hydrolox sustainer", 4, 2.3, 3.6, 1900, 14000000, "lh2_lox", 1390, 432, 320, 117, 58, 2.15, "generador", .8, 7, 1, 3.0)
M("motor_brisa", "Brisa — expansor chico de hidrógeno", "Brisa — small hydrogen expander", 4, 1.25, 2.1, 168, 8000000, "lh2_lox", 99, 449, 0, 42, 84, 1.16, "expansor", .3, 4, 10, 1.8, vac=1)
M("motor_vidala", "Vidala — hipergólico grande a presión", "Vidala — large pressure-fed hypergolic", 4, 2.6, 3.9, 295, 3500000, "mmh_nto", 91.2, 314.5, 0, 6.9, 62.5, 2.47, "presion", 1, 6, 50, .4, vac=1)
P("motor_propio", "Motor de diseño propio", "Your own engine design", A, "motor", 3, [.05, 24, 1.2], [.1, 40, 2.6], 0, 0, 1400, 12, me=2.5, prop="ch4_lox", F=1000, isp=340, isp_sl=310, pc=150, eps=25, de=1.1, ciclo="generador", est=.5, card=8, enc=5, arr=1.6, nc=1, propio=1)

# ===== SOLIDOS =====
A = "solidos"
P("acelerador_delgado", "Acelerador sólido delgado", "Slim solid booster", A, "solido_g", 3, [.2, 5, 1.6], [1, 60, 17], 0, 0, 900, 12, isp=279, isp_sl=248, tb=94, fm=.905, grano="neutro", card=0)
P("acelerador_corto", "Booster corto de despegue", "Short take-off booster", A, "solido_g", 3, [.1, 1.5, .42], [.5, 10, 3.4], 0, 0, 900, 12, isp=232, isp_sl=212, tb=3.2, fm=.62, grano="cruz", card=0, malla="acelerador_delgado")
P("acelerador_monolitico", "Acelerador monolítico de carbono", "Monolithic carbon booster", A, "solido_g", 3, [.5, 8, 3.4], [2, 60, 11.5], 0, 0, 900, 12, isp=279, isp_sl=247, tb=130, fm=.925, grano="regresivo", card=6)
P("acelerador_segmentado", "Acelerador de segmentos de acero", "Segmented steel booster", A, "solido_g", 4, [1, 12, 3.71], [6, 90, 38], 0, 0, 1000, 16, isp=268, isp_sl=242, tb=124, fm=.865, grano="silla", card=8, seg=1)
P("motor_estrella", "Estrella — motor de apogeo", "Estrella — kick motor", A, "solido_g", 3, [.2, 3, 1.24], [.3, 4.5, 1.75], 0, 0, 1000, 12, isp=292, isp_sl=0, tb=65, fm=.94, grano="neutro", card=0, vac=1)
P("motor_separacion", "Cohete de separación", "Separation motor", A, "solido_g", 3, [.05, 1, .3], [.2, 3, .85], 0, 0, 900, 12, rad=1, isp=240, isp_sl=215, tb=.8, fm=.62, grano="neutro", card=0, inclin=30)
P("motor_ulaje", "Cohete de asentamiento", "Ullage motor", A, "solido_g", 3, [.05, 1, .2], [.2, 3, .75], 0, 0, 900, 12, rad=1, isp=245, isp_sl=218, tb=3.8, fm=.66, grano="neutro", card=0)
P("retro_aterrizaje", "Retrocohete de toque suave", "Soft-landing retro", A, "solido_g", 3, [.05, 1.2, .3], [.1, 2, .32], 0, 0, 900, 14, rad=1, isp=230, isp_sl=205, tb=.6, fm=.55, grano="neutro", card=0)

# ===== ESTRUCTURA =====
A = "estructura"
P("interetapa", "Interetapa", "Interstage", A, "interetapa", 3, [.2, 25, 3.7], [.2, 20, 5], 0, 0, 700, 10, mat="carbono", d2=3.7)
P("interetapa_celosia", "Interetapa de celosía", "Open truss interstage", A, "interetapa", 3, [.3, 15, 3], [.2, 10, 1.6], 0, 0, 900, 10, mat="acero", d2=3, abierta=1)
P("adaptador", "Adaptador cónico", "Conical adapter", A, "adaptador", 3, [.2, 25, 5], [.1, 20, 2], 0, 0, 700, 11, d2=3.7, mat="aluminio", pared=.005)
P("faldon", "Faldón de motores", "Engine skirt", A, "faldon", 3, [.3, 25, 3.7], [.2, 12, 2.2], 0, 0, 1300, 14, mat="aluminio")
P("faldon_inox", "Faldón de acero", "Steel engine skirt", A, "faldon", 4, [.3, 25, 9], [.2, 12, 4.5], 0, 0, 1500, 16, mat="inox")
P("placa_motores", "Estructura de empuje multimotor", "Multi-engine thrust structure", A, "placa_motores", 3, [.3, 25, 3.7], [.1, 4, .9], 0, 0, 1300, 16, mat="aluminio", nmax=37)
P("seccion_reforzada", "Sección con larguerillos", "Stringer-stiffened section", A, "estructura", 3, [.2, 25, 3.7], [.1, 20, 2], 0, 0, 750, 14, mat="aluminio", cascara=1)
P("viga_celosia", "Viga de celosía", "Truss beam", A, "estructura", 3, [.2, 6, 1], [.5, 40, 4], 60, 20000, 900, 16, mat="acero", celosia=1)
P("nodo_multiple", "Nodo de seis caras", "Six-way hub", A, "estructura", 3, [.2, 5, 1.2], [.2, 5, 1.2], 90, 25000, 800, 16, mat="aluminio", seis=1)
P("pilon_radial", "Pilón lateral", "Radial pylon", A, "estructura", 3, [.1, 3, .4], [.2, 8, 1.6], 55, 16000, 800, 16, rad=1, mat="acero", pilon=1)
P("puntal", "Puntal de refuerzo", "Strut", A, "puntal", 3, [.02, .6, .1], [.1, 30, 1], 6, 2000, 900, 16, rad=1)
P("linea_alimentacion", "Línea de alimentación cruzada", "Crossfeed line", A, "alimentacion", 4, [.03, 1.2, .2], [.1, 30, 1], 12, 60000, 500, 10, rad=1)
P("bandeja_cables", "Bandeja de cables", "Cable raceway", A, "estructura", 3, [.03, 1, .25], [.3, 60, 6], 24, 4000, 700, 12, rad=1, bandeja=1)
P("adaptador_carga", "Adaptador de carga útil", "Payload attach fitting", A, "adaptador", 3, [.2, 12, 2.6], [.1, 6, 1], 0, 0, 600, 12, d2=1.2, mat="carbono", pared=.004, carga=1)
P("contrapeso", "Masa de ensayo", "Mass simulator", A, "lastre", 3, [.1, 12, 1.5], [.1, 12, 1.2], 1000, 2000, 1500, 30, mmin=1, mmax=200000)

# ===== SEPARACION =====
A = "separacion"
P("separador_piro", "Separador pirotécnico", "Pyrotechnic decoupler", A, "desacople", 3, [.2, 25, 3.7], [.05, 3, .35], 0, 0, 750, 11, metodo="piro", dv=.6, choque=1)
P("separador_neumatico", "Separador de empujadores neumáticos", "Pneumatic pusher separator", A, "desacople", 3, [.2, 25, 3.7], [.05, 3, .4], 0, 0, 700, 11, metodo="neumatico", dv=1.6)
P("banda_marman", "Banda Marman", "Marman clamp band", A, "desacople", 3, [.1, 6, 1.2], [.03, 1, .12], 0, 0, 650, 11, metodo="banda", dv=.5)
P("anillo_caliente", "Anillo de separación en caliente", "Hot-staging ring", A, "desacople", 4, [.5, 25, 9], [.2, 6, 1.8], 0, 0, 1500, 14, metodo="caliente", dv=.2, ventilado=1)
P("separador_radial", "Separador lateral", "Radial decoupler", A, "desacople", 3, [.05, 4, .5], [.1, 10, 1.2], 45, 12000, 750, 12, rad=1, metodo="piro", dv=1.2, radial=1)
P("separador_radial_neumatico", "Separador lateral neumático", "Pneumatic radial separator", A, "desacople", 3, [.05, 4, .5], [.1, 10, 1.4], 70, 30000, 750, 12, rad=1, metodo="neumatico", dv=2.6, radial=1)

# ===== CONTROL =====
A = "control"
P("rueda_reaccion_s", "Ruedas de reacción de cubesat", "Cubesat reaction wheels", A, "rueda", 3, [.05, .4, .1], [.02, .3, .06], .7, 40000, 420, 12, torque=.02, h=.1, w=3)
P("rueda_reaccion_m", "Ruedas de reacción", "Reaction wheels", A, "rueda", 3, [.3, 3, 1], [.1, 1, .3], 48, 900000, 450, 12, torque=1.2, h=75, w=60)
P("giroscopio_cmg", "Giróscopos de control (CMG)", "Control moment gyros", A, "rueda", 5, [1, 8, 2.6], [.4, 4, 1.2], 1100, 24000000, 450, 12, torque=1000, h=19000, w=800)
P("rcs_frio", "Propulsores de gas frío", "Cold-gas thrusters", A, "rcs", 3, [.05, 1.5, .25], [.05, 1.5, .25], 4, 40000, 700, 12, rad=1, prop="n2", F=.4, isp=70, isp_sl=62, tob=3)
P("rcs_cuadruple", "Bloque RCS cuádruple", "RCS quad", A, "rcs", 3, [.1, 1.5, .42], [.1, 1.5, .42], 11, 600000, 1300, 12, rad=1, prop="mmh_nto", F=.445, isp=290, isp_sl=0, tob=4)
P("rcs_hidracina", "Propulsores de hidracina", "Hydrazine thrusters", A, "rcs", 3, [.05, 1, .2], [.05, 1, .2], 2.4, 250000, 1200, 12, rad=1, prop="n2h4", F=.022, isp=225, isp_sl=0, tob=4)
P("rcs_metano", "Propulsores de gas caliente", "Hot-gas thrusters", A, "rcs", 4, [.2, 4, .8], [.2, 4, .8], 85, 1500000, 1300, 14, rad=1, prop="ch4_lox", F=60, isp=270, isp_sl=210, tob=3)
P("rejilla_aluminio", "Aleta de rejilla de aluminio", "Aluminium grid fin", A, "rejilla", 3, [.2, 5, 1.2], [.2, 5, 1.3], 95, 120000, 820, 14, rad=1, mat="aluminio")
P("rejilla_titanio", "Aleta de rejilla de titanio", "Titanium grid fin", A, "rejilla", 4, [.2, 8, 1.6], [.2, 8, 2.0], 420, 900000, 1500, 18, rad=1, mat="titanio")
P("aleta_grande", "Aleta estabilizadora", "Stabiliser fin", A, "aleta", 3, [.3, 12, 1.6], [.4, 15, 2.8], 120, 40000, 1000, 14, rad=1, mat="aluminio", esp=.08, punta=.4, flecha=.9, perfil=2)
P("aleta_movil", "Aleta con timón", "Steerable fin", A, "aleta", 3, [.3, 12, 1.5], [.4, 15, 2.4], 190, 150000, 1000, 14, rad=1, mat="aluminio", esp=.09, punta=.45, flecha=.7, perfil=2, movil=25)
P("canard", "Canard", "Canard", A, "aleta", 3, [.1, 5, .6], [.1, 5, .5], 14, 60000, 1100, 14, rad=1, mat="titanio", esp=.03, punta=.45, flecha=.9, perfil=2, movil=30)
P("flap_delantero", "Flap delantero", "Forward flap", A, "flap", 4, [.5, 14, 2.6], [1, 25, 5.5], 2100, 1200000, 1600, 16, rad=1, mat="inox", lado=1)
P("flap_trasero", "Flap trasero", "Aft flap", A, "flap", 4, [.5, 18, 4.2], [1, 30, 8.5], 4200, 1800000, 1600, 16, rad=1, mat="inox", lado=-1)
P("timon_gases", "Timones de chorro", "Jet vanes", A, "timon", 3, [.1, 4, 1], [.05, 1.5, .35], 38, 30000, 2900, 12, mat="grafito", ang=20)

# ===== AVIONICA =====
A = "avionica"
P("nucleo_sonda", "Núcleo de sonda", "Probe core", A, "mando", 3, [.2, 4, 1.2], [.1, 2, .45], 110, 2500000, 450, 12, sas=1, trip=0, bat=1.8, w=40, torque=.4)
P("computadora_vuelo", "Computadora de vuelo", "Flight computer", A, "mando", 3, [.1, 1.2, .35], [.05, .8, .2], 14, 900000, 420, 14, rad=2, sas=1, trip=0, bat=.4, w=60, auto=1)
P("anillo_instrumentos", "Anillo de instrumentos", "Instrument ring", A, "mando", 3, [.3, 20, 3.7], [.1, 3, .5], 380, 4000000, 600, 12, sas=1, trip=0, bat=12, w=250, auto=1)
P("imu", "Unidad inercial", "Inertial measurement unit", A, "sensor", 3, [.05, .5, .2], [.05, .5, .14], 6, 700000, 420, 16, rad=1, clase="imu", w=25)
P("receptor_gps", "Receptor GPS", "GPS receiver", A, "sensor", 3, [.03, .3, .12], [.02, .2, .06], .9, 60000, 420, 16, rad=1, prof=.3, clase="gps", w=6)
P("rastreador_estrellas", "Rastreador de estrellas", "Star tracker", A, "sensor", 3, [.05, .5, .18], [.08, .6, .3], 3.2, 900000, 400, 12, rad=1, clase="estrellas", w=9)
P("radar_altimetro", "Radar de aterrizaje", "Landing radar", A, "sensor", 3, [.1, 1.5, .5], [.05, .6, .22], 12, 800000, 700, 14, rad=1, clase="radar", w=60)
P("transmisor", "Transmisor de telemetría", "Telemetry transmitter", A, "antena", 3, [.05, .5, .22], [.05, .4, .12], 4.5, 300000, 430, 16, rad=1, alcance=2.5e6, w=40)
P("antena_latigo", "Antena de látigo", "Whip antenna", A, "antena", 3, [.02, .3, .06], [.1, 5, .9], .6, 8000, 600, 9, rad=1, alcance=6e5, w=4)
P("antena_parche", "Antena de parche", "Patch antenna", A, "antena", 3, [.05, 1, .3], [.05, 1, .3], 1.4, 60000, 900, 16, rad=1, prof=.12, alcance=5e6, w=15)
P("antena_parabolica", "Antena parabólica", "Dish antenna", A, "antena", 3, [.3, 8, 1.5], [.3, 8, 1.3], 26, 2500000, 500, 8, rad=1, prof=.32, alcance=6e9, w=110, plato=1)
P("antena_desplegable", "Antena de malla desplegable", "Deployable mesh antenna", A, "antena", 4, [1, 15, 4.6], [.5, 6, 1.7], 62, 9000000, 480, 7, rad=1, prof=.18, alcance=6e11, w=220, plato=1, abre=1)
P("caja_negra", "Caja negra", "Flight data recorder", A, "sensor", 3, [.05, .5, .2], [.05, .6, .24], 9, 90000, 1500, 150, rad=1, clase="negra", w=5)
P("terminacion_vuelo", "Sistema de terminación de vuelo", "Flight termination system", A, "fts", 3, [.05, .6, .2], [.1, 6, .8], 16, 250000, 600, 14, rad=1, w=5)
P("camara_bordo", "Cámara de a bordo", "Onboard camera", A, "camara", 3, [.05, .5, .16], [.05, .8, .28], 1.6, 30000, 700, 14, rad=1)
P("baliza_luz", "Luz de baliza", "Strobe beacon", A, "luz", 3, [.03, .4, .1], [.02, .4, .08], .5, 4000, 600, 14, rad=1, w=12, lm=2500, parpadeo=1)
P("foco", "Foco de aterrizaje", "Landing floodlight", A, "luz", 3, [.05, 1, .24], [.05, 1, .22], 3.4, 9000, 600, 14, rad=1, w=160, lm=22000)

# ===== ENERGIA Y CALOR =====
A = "energia"
P("bateria_litio", "Batería de litio", "Lithium battery", A, "bateria", 3, [.05, 1, .3], [.05, 1, .22], 12, 90000, 360, 12, rad=2, kwh=2)
P("bateria_anillo", "Banco de baterías", "Battery ring", A, "bateria", 3, [.3, 12, 1.5], [.1, 3, .3], 280, 1500000, 360, 12, kwh=48)
P("panel_fijo", "Panel solar de superficie", "Body-mounted solar panel", A, "panel", 3, [.1, 6, .6], [.1, 12, 1.2], 2.6, 250000, 420, 8, rad=1, prof=.09, efi=.29)
P("panel_ala", "Ala solar desplegable", "Deployable solar wing", A, "panel", 3, [.3, 8, 1.6], [.3, 8, 1.4], 68, 5000000, 420, 6, rad=1, prof=.4, efi=.30, alas=5)
P("panel_abanico", "Panel solar de abanico", "Fan solar array", A, "panel", 4, [1, 16, 5], [.5, 6, 1.5], 72, 9000000, 420, 6, rad=1, efi=.31, abanico=1)
P("panel_gigante", "Panel enrollable gigante", "Giant roll-out array", A, "panel", 5, [1, 12, 4], [.3, 5, 1], 330, 30000000, 420, 6, rad=1, prof=.15, efi=.32, rollo=18)
P("rtg", "Generador de radioisótopos", "Radioisotope generator", A, "generador", 4, [.2, 2, .64], [.2, 2, .66], 45, 90000000, 900, 16, rad=2, w=110, calor=2000, clase="rtg")
P("celda_combustible", "Celda de combustible", "Fuel cell", A, "generador", 4, [.2, 3, .45], [.2, 3, 1.1], 118, 12000000, 500, 12, rad=2, w=12000, calor=8000, clase="celda", prop="lh2_lox", kgkwh=.42)
P("reactor", "Reactor de fisión", "Fission reactor", A, "generador", 5, [.5, 6, 1.5], [.8, 12, 3.4], 1500, 200000000, 1000, 16, w=10000, calor=35000, clase="reactor")
P("radiador_fijo", "Radiador de superficie", "Body radiator", A, "radiador", 4, [.1, 8, 1], [.1, 12, 1.6], 11, 300000, 700, 9, rad=1, prof=.13)
P("radiador_ala", "Radiador desplegable", "Deployable radiator", A, "radiador", 4, [.3, 10, 1.8], [.3, 8, 1.2], 160, 6000000, 700, 6, rad=1, prof=.32, alas=5)

# ===== RECUPERACION Y ATERRIZAJE =====
A = "aterrizaje"
P("paracaidas_piloto", "Paracaídas piloto grande", "Large drogue", A, "paracaidas", 3, [.2, 3, .6], [.2, 3, .7], 55, 300000, 700, 14, rad=2, area=38, cd=.55, qmax=26000, clase="cintas", piloto=1)
P("paracaidas_principal", "Paracaídas principales en racimo", "Main parachute cluster", A, "paracaidas", 3, [.3, 4, 1], [.3, 4, .9], 240, 900000, 700, 14, rad=2, area=2900, cd=.8, qmax=4500, clase="racimo", n=3)
P("paracaidas_nariz", "Nariz con paracaídas", "Parachute nose cone", A, "paracaidas", 3, [.2, 6, 1.2], [.2, 6, 1], 95, 250000, 1300, 14, area=520, cd=.8, qmax=5000, clase="redondo", nariz=1)
P("paracaidas_supersonico", "Paracaídas supersónico para Marte", "Supersonic Mars parachute", A, "paracaidas", 4, [.3, 4, .9], [.3, 4, .9], 90, 6000000, 700, 14, rad=2, area=363, cd=.62, qmax=1100, machmax=2.2, clase="dgb")
P("pata_ligera", "Pata de aterrizaje ligera", "Light landing leg", A, "pata", 3, [.1, 3, .5], [.3, 4, 1.2], 22, 60000, 900, 16, rad=1, carga=2500, carrera=.25, abre=105)
P("pata_mediana", "Pata plegable de carbono", "Folding carbon leg", A, "pata", 3, [.5, 6, 1.8], [2, 20, 8.5], 520, 900000, 1100, 18, rad=1, carga=16000, carrera=.9, abre=118)
P("pata_pesada", "Pata de faldón para nave gigante", "Heavy skirt leg", A, "pata", 4, [.3, 5, 1], [.5, 8, 2.4], 900, 700000, 1500, 20, rad=1, carga=60000, carrera=.7, abre=0, extiende=1.6)
P("pata_lunar", "Pata lunar con plato", "Lunar landing leg", A, "pata", 4, [.5, 8, 2.2], [.5, 8, 2.6], 55, 900000, 900, 16, rad=1, prof=.17, carga=6500, carrera=.6, abre=62)
P("airbag", "Bolsas de aire", "Airbags", A, "airbag", 4, [.3, 5, 1.2], [.2, 2, .4], 60, 700000, 700, 25, rad=2, absorbe=22)
P("escudo_ablativo", "Escudo térmico ablativo", "Ablative heat shield", A, "escudo", 3, [.2, 16, 4], [.05, 3, .6], 0, 0, 3300, 14, clase="ablativo", esp=.05)
P("escudo_losetas", "Losetas térmicas", "Ceramic tile panel", A, "escudo", 4, [.3, 25, 4], [.3, 30, 5], 0, 0, 1650, 8, rad=1, clase="losetas", esp=.06)
P("losetas_punta", "Losetas de punta", "Nose tiles", A, "escudo", 4, [1, 20, 9], [1, 60, 13], 0, 0, 1650, 8, rad=1, clase="losetas", esp=.06, prof=.015, punta=1)
P("escudo_inflable", "Escudo térmico inflable", "Inflatable heat shield", A, "escudo", 5, [1, 25, 6], [.3, 6, 1.4], 0, 0, 1700, 8, clase="inflable", esp=.03, factor=3)
P("pasador_captura", "Pasadores de captura con torre", "Tower catch pins", A, "pasador", 4, [.2, 3, .7], [.2, 3, .6], 260, 300000, 1300, 22, rad=1, carga=200000)
P("rueda_rover", "Rueda motorizada", "Powered wheel", A, "rueda_suelo", 4, [.15, 3, .55], [.15, 3, .55], 24, 200000, 500, 14, rad=1, kw=.4, carga=1200, vmax=6)

# ===== TRIPULACION =====
A = "tripulacion"
P("capsula_mono", "Cápsula de un tripulante", "Single-seat capsule", A, "capsula", 3, [.8, 4, 1.9], [.9, 4.5, 2.1], 1150, 20000000, 1500, 14, trip=1, bat=13, dias=2, rcs=.11, prop="h2o2", pm=30, cd=1.5)
P("capsula_esfera", "Esfera — cápsula de una persona", "Sphere — one-person capsule", A, "capsula", 3, [1.2, 5, 2.3], [1.2, 5, 2.3], 2460, 24000000, 1700, 13, trip=1, bat=20, dias=10, rcs=0, forma="esfera", cd=1.0, abl=420)
P("capsula_campana", "Campana — cápsula de tres personas", "Bell — three-person capsule", A, "capsula", 3, [1.4, 5, 2.2], [1.4, 5.2, 2.24], 2900, 48000000, 1700, 13, trip=3, bat=25, dias=4, rcs=.1, prop="h2o2", pm=30, forma="campana", cd=1.4, abl=230)
P("modulo_orbital", "Módulo orbital", "Orbital module", A, "habitat", 3, [1.4, 6, 2.25], [1.5, 7, 2.6], 1250, 30000000, 450, 8, trip=0, dias=12, bat=5)
P("capsula_trio", "Cápsula de cuatro tripulantes", "Four-seat capsule", A, "capsula", 4, [1.5, 8, 4], [1.5, 7, 3.4], 6200, 90000000, 1600, 13, trip=4, bat=45, dias=8, rcs=.4, prop="mmh_nto", pm=220, cd=1.55)
P("capsula_siete", "Cápsula de siete tripulantes", "Seven-seat capsule", A, "capsula", 4, [1.5, 8, 4.4], [1.5, 9, 4.6], 7800, 140000000, 1700, 13, trip=7, bat=70, dias=10, rcs=.4, prop="mmh_nto", pm=900, cd=1.5)
P("cabina_nave", "Proa tripulada de nave gigante", "Giant ship crew bow", A, "capsula", 5, [4, 20, 9], [6, 50, 17], 38000, 700000000, 1550, 16, trip=40, bat=400, dias=300, rcs=0, forma="ojiva", cd=.25)
P("cabina_alunizaje", "Cabina de módulo lunar", "Lunar lander cabin", A, "capsula", 4, [1.5, 9, 4.2], [1.2, 6, 2.6], 2100, 160000000, 500, 8, trip=2, bat=32, dias=4, rcs=.445, prop="mmh_nto", pm=280, cd=1.2)
P("habitat", "Módulo habitable", "Habitation module", A, "habitat", 5, [2, 12, 4.4], [2, 20, 7], 11000, 200000000, 550, 10, trip=4, dias=180, bat=60)
P("habitat_inflable", "Hábitat inflable", "Inflatable habitat", A, "habitat", 5, [1.5, 9, 3.2], [2, 18, 6], 9000, 180000000, 520, 8, trip=6, dias=200, bat=60, infla=2.1)
P("laboratorio", "Laboratorio", "Laboratory", A, "habitat", 5, [2, 12, 4.4], [2, 16, 6], 9500, 260000000, 550, 10, trip=2, dias=60, ciencia=1, bat=40)
P("invernadero", "Invernadero", "Greenhouse", A, "habitat", 5, [2, 12, 4.4], [2, 16, 6], 7200, 120000000, 450, 9, trip=0, dias=0, cultivo=3, bat=20)
P("cupula", "Cúpula de observación", "Observation cupola", A, "habitat", 5, [1, 6, 2.95], [.6, 4, 1.5], 1800, 60000000, 500, 9, trip=1, dias=5, rad=2)
P("esclusa", "Esclusa", "Airlock", A, "esclusa", 4, [1, 6, 1.9], [1, 6, 2.2], 950, 30000000, 550, 11, rad=2)
P("soporte_vital", "Soporte vital de ciclo cerrado", "Closed-loop life support", A, "soporte", 5, [.5, 6, 1.6], [.4, 5, 1.2], 1400, 80000000, 450, 11, recic=.93, w=3500, trip=6)
P("puerto_acople", "Puerto de acople", "Docking port", A, "acople", 4, [.4, 4, 1.4], [.1, 2, .35], 160, 9000000, 600, 12)
P("puerto_acople_g", "Puerto de acople andrógino pesado", "Heavy berthing port", A, "acople", 5, [1, 8, 2.8], [.2, 3, .6], 620, 25000000, 700, 13)
P("torre_escape", "Torre de escape", "Launch escape tower", A, "escape", 4, [.3, 4, 1.1], [2, 20, 9], 1900, 18000000, 900, 14, prop=1550, F=1150, tb=3.2, isp=235)
P("escalera", "Escalera", "Ladder", A, "escalera", 4, [.2, 1, .45], [.5, 40, 3], 9, 3000, 700, 14, rad=1)
P("asiento_exterior", "Asiento exterior", "External seat", A, "asiento", 4, [.5, 1.2, .7], [.6, 1.6, 1.1], 28, 15000, 420, 14, rad=1)

# ===== CARGAS UTILES =====
A = "cargas"
P("cubesat", "Cubesat 3U", "3U cubesat", A, "satelite", 3, .1, .34, 4, 150000, 380, 9, clase="tecnologia", w=8, bat=.04)
P("dispensador_cubesats", "Dispensador de cubesats", "Cubesat dispenser", A, "dispensador", 3, [.3, 4, 1], [.2, 3, .6], 38, 400000, 450, 12, n=12)
P("satelite_com", "Satélite de comunicaciones", "Communications satellite", A, "satelite", 3, [.8, 6, 2.4], [1, 12, 4.8], 3400, 90000000, 400, 8, clase="com", w=12000, bat=20, prop="mmh_nto", pm=1900)
P("satelite_tierra", "Satélite de observación", "Earth-observation satellite", A, "satelite", 3, [.4, 4, 1.3], [.6, 6, 2.2], 620, 60000000, 400, 8, clase="tierra", w=1200, bat=4)
P("satelite_meteo", "Satélite meteorológico", "Weather satellite", A, "satelite", 3, [.8, 5, 2], [1, 8, 3.2], 1900, 80000000, 400, 8, clase="meteo", w=2000, bat=8)
P("satelite_navegacion", "Satélite de navegación", "Navigation satellite", A, "satelite", 3, [.6, 5, 1.8], [.8, 6, 2.4], 1100, 70000000, 400, 8, clase="nav", w=1900, bat=6)
P("satelite_plano", "Satélites planos apilados", "Flat-stack satellites", A, "satelite", 4, [1, 10, 3.6], [.5, 20, 5], 13500, 30000000, 420, 9, clase="constelacion", w=4000, bat=40, n=22)
P("telescopio_espacial", "Telescopio espacial", "Space telescope", A, "satelite", 4, [1, 10, 4.2], [2, 25, 12], 10800, 900000000, 390, 7, clase="telescopio", w=5000, bat=20)
P("rover_explorador", "Rover explorador", "Exploration rover", A, "rover", 4, [.8, 4, 2.6], [.6, 3, 2], 890, 250000000, 420, 9, clase="robot", w=110, bat=1.2, vmax=.8, kw=.5)
P("rover_tripulado", "Rover tripulado", "Crewed rover", A, "rover", 4, [1.2, 5, 2.4], [.8, 3, 1.5], 230, 40000000, 420, 9, clase="tripulado", trip=2, bat=8.7, vmax=5, kw=1.2)
P("modulo_base", "Módulo de base", "Base module", A, "modulo", 5, [2, 14, 5], [2, 20, 5], 12000, 150000000, 500, 10, trip=4, dias=120)
P("planta_isru", "Planta de combustible (ISRU)", "Propellant plant (ISRU)", A, "isru", 5, [.6, 10, 2.6], [.6, 10, 2.8], 2600, 120000000, 600, 10, kw=60, kgdia=140)
P("perforadora", "Perforadora de hielo", "Ice drill", A, "perforadora", 5, [.3, 5, 1.1], [.6, 10, 2.8], 420, 40000000, 700, 12, rad=1, kw=8, kgdia=260)
P("estacion_cientifica", "Estación científica de superficie", "Surface science station", A, "ciencia", 4, [.4, 4, 1.5], [.3, 3, 1], 160, 35000000, 420, 9, rad=2, w=75)
P("contenedor", "Contenedor de carga", "Cargo container", A, "bahia", 3, [.4, 14, 2.4], [.4, 20, 3], 420, 60000, 600, 12, cap=350)
P("bandera", "Bandera", "Flag", A, "bandera", 4, .3, 2.2, 4, 400, 500, 12, rad=1)

# ===== TIERRA =====
A = "tierra"
P("lanzador_agua", "Lanzador con inflador", "Pump launcher", A, "lanzador", 0, .3, .25, 3, 15, 500, 30, clase="agua", tubo=.2, pbomba=11)
P("varilla_guia", "Varilla de lanzamiento", "Launch rod", A, "lanzador", 1, .3, [.6, 2, 1.0], 1.5, 12, 900, 30, clase="varilla")
P("riel_lanzamiento", "Riel de lanzamiento", "Launch rail", A, "lanzador", 2, 1, [1.5, 10, 3.6], 40, 400, 900, 30, clase="riel")
P("abrazadera", "Brazo de sujeción con umbilical", "Hold-down clamp with umbilical", A, "abrazadera", 3, [.3, 8, 1.2], [1, 60, 6], 4000, 100000, 1500, 40, rad=1)
P("mastil_umbilical", "Mástil umbilical", "Umbilical mast", A, "abrazadera", 3, [.5, 10, 2], [5, 150, 30], 40000, 900000, 1200, 40, rad=1, mastil=1)

# ===== ESTACION ESPACIAL =====
# caras = puertos laterales [altura m, azimut grados, radio m, diametro m] con las medidas por defecto; seis=1 da cuatro a media altura.
A = "estacion"
P("est_servicio", "Módulo de servicio", "Service module", A, "habitat", 5, [3.75, 4.55, 4.15], [11.8, 14.4, 13.1], 24500, 420000000, 550, 10, trip=3, dias=180, bat=60, caras=[[11.72, 0, 1.3, 1.5], [11.72, 180, 1.3, 1.5]])
P("est_carga", "Módulo de carga", "Cargo block", A, "habitat", 4, [3.7, 4.5, 4.1], [11.3, 13.9, 12.6], 24000, 260000000, 550, 10, trip=0, dias=60, bat=30, caras=[[11.3, 0, 1.3, 1.5]])
P("est_nodo", "Nodo de seis puertos", "Six-port node", A, "habitat", 5, [4.05, 4.95, 4.5], [5.4, 7.3, 6.7], 18000, 240000000, 500, 10, trip=4, dias=60, bat=20, seis=1)
P("est_laboratorio", "Laboratorio orbital", "Orbital laboratory", A, "habitat", 5, [3.85, 4.75, 4.3], [6.8, 9.4, 8.5], 24000, 380000000, 500, 10, trip=2, dias=90, ciencia=1, bat=30)
P("est_lab_grande", "Laboratorio grande con plataforma", "Large laboratory with porch", A, "habitat", 5, [3.95, 4.85, 4.4], [10.1, 12.3, 11.2], 27500, 520000000, 500, 10, trip=2, dias=90, ciencia=2, bat=40, caras=[[3.1, 0, 2.2, 2.2]])
P("est_logistica", "Módulo logístico", "Logistics module", A, "habitat", 4, [3.95, 4.85, 4.4], [3.8, 7.1, 4.2], 9500, 110000000, 500, 10, trip=0, dias=120, bat=10)
P("est_cupula", "Cúpula de siete ventanas", "Seven-window cupola", A, "habitat", 5, [2.65, 3.25, 2.95], [1.35, 1.65, 1.5], 1880, 70000000, 500, 9, rad=2, trip=1, dias=5)
P("est_esclusa", "Esclusa de dos cámaras", "Two-chamber airlock", A, "esclusa", 5, [3.6, 4.4, 4], [4.95, 6.05, 5.5], 8900, 190000000, 500, 10)
P("est_adaptador", "Adaptador presurizado", "Pressurized adapter", A, "estructura", 4, [2.15, 2.65, 2.4], [1.7, 2.1, 1.9], 1450, 40000000, 500, 11, d2=1.4)
P("est_viga", "Viga de estación equipada", "Outfitted station truss", A, "estructura", 5, [4.1, 5.1, 4.6], [12.3, 15.1, 13.7], 14100, 300000000, 600, 12)
P("est_viga_centro", "Viga central de estación", "Central station truss", A, "estructura", 5, [4.1, 5.1, 4.6], [12, 14.8, 13.4], 13900, 320000000, 600, 12)
P("est_junta_solar", "Viga con junta solar y baterías", "Truss with solar joint and batteries", A, "estructura", 5, [4.1, 5.1, 4.6], [12.3, 15.1, 13.7], 17200, 390000000, 600, 12, bat=86)
P("est_ala_solar", "Ala solar de estación", "Station solar wing", A, "panel", 5, [10.4, 12.8, 11.6], [.9, 1.1, 1], 1100, 90000000, 420, 6, rad=1, efi=.11, rollo=26, prof=.2)
P("est_radiador", "Radiador de estación", "Station radiator", A, "radiador", 5, [2.6, 3.2, 2.9], [9.4, 11.4, 10.4], 3700, 60000000, 600, 6, rad=1, alas=8, prof=.45)
P("est_brazo", "Brazo robótico de 17 m", "17 m robotic arm", A, "estructura", 5, [6.8, 8.4, 7.6], [.9, 1.1, 1], 1800, 250000000, 450, 10, rad=1, brazo=1, prof=.2)
P("est_deposito", "Depósito orbital de propelente", "Orbital propellant depot", A, "tanque", 5, [3.8, 4.6, 4.2], [8.1, 9.9, 9], 0, 0, 480, 8, mat="al2219", domos="elipse", aislado=1)
P("est_remolcador", "Remolcador de estación", "Station tug", A, "tanque", 5, [2.35, 2.85, 2.6], [2.9, 3.5, 3.2], 0, 0, 550, 10, mat="al2219", domos="elipse", prop="mmh_nto", diafragma=1, F=.49, isp=300, tob=16)
P("est_plataforma", "Plataforma exterior con repuestos", "External spares platform", A, "estructura", 5, [3.05, 3.75, 3.4], [3.9, 4.7, 4.3], 6200, 60000000, 500, 10, rad=1, prof=.5)

CAT = [("agua", "Agua y patio", "Water & backyard"), ("modelismo", "Modelismo", "Model rocketry"), ("potencia", "Alta potencia", "High power"), ("tripulacion", "Tripulación", "Crew"), ("avionica", "Aviónica", "Avionics"), ("tanques", "Tanques", "Tanks"), ("motores", "Motores", "Engines"),
       ("solidos", "Sólidos", "Solids"), ("narices", "Narices y cofias", "Noses & fairings"), ("estructura", "Estructura", "Structure"), ("separacion", "Separación", "Separation"), ("control", "Control", "Control"), ("energia", "Energía y calor", "Power & thermal"),
       ("aterrizaje", "Recuperación", "Recovery"), ("cargas", "Cargas útiles", "Payloads"), ("tierra", "Tierra", "Ground"), ("estacion", "Estación espacial", "Space station")]
if __name__ == "__main__":
    R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "datos"); cats = [c[0] for c in CAT]
    for e in L: assert e["cat"] in cats, e["id"]
    for e in L:
        if e["tipo"] == "motor" and "propio" not in e["x"]:
            x = e["x"]; ae = 3.14159265 * x["de"] ** 2 / 4 * x["nc"]; md = x["F"] * 1000 / (x["isp"] * 9.80665) if x["isp"] else 0
            if x["isp_sl"]: s = (x["F"] * 1000 - 101325 * ae) / (md * 9.80665); print(f"{e['id']:22s} isp nm tabla {x['isp_sl']} fisica {s:.0f}  dif {100*(s/x['isp_sl']-1):+.1f}%  T/W {x['F']*1000/9.80665/e['m']:.0f}") if abs(s / x["isp_sl"] - 1) > .03 else None
    with open(R + "/piezas.json", "w", encoding="utf8") as f: f.write('{"categorias":' + json.dumps([dict(id=a, n=[b, c]) for a, b, c in CAT], ensure_ascii=False) + ',\n"piezas":[\n' + ",\n".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) for e in L) + "\n]}\n")
    print(len(L), "piezas;", {c: sum(e["cat"] == c for e in L) for c in cats})

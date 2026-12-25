#!/usr/bin/env python3
"""Genera datos/materiales.json: la paleta de materiales del juego (nombre -> capa de textura + parametros).
Columnas: nombre, capa, color, metros por textura, rugosidad x, metal (-1 = de la textura), relieve, marcas, extra"""
import json, os
P = """
librea pintura ffffff 1.2 .8 0 .5 pintura
librea_inox placas e9edf0 4 .75 1 .7 pintura
librea_mate liso ffffff 1 1.3 0 .3 pintura
pintura_blanca pintura f2f3f2 1.2 .8 0 .5 pintura
pintura_negra pintura 1a1b1d 1.2 .85 0 .5
pintura_gris pintura 8b9096 1.2 .85 0 .5
pintura_gris_osc pintura 3c4046 1.2 .9 0 .5
pintura_roja pintura c0221c 1.2 .8 0 .5
pintura_naranja pintura e8691b 1.2 .8 0 .5
pintura_amarilla pintura f0b90f 1.2 .8 0 .5
pintura_azul pintura 1d4f9c 1.2 .8 0 .5
pintura_verde pintura 2f7a45 1.2 .8 0 .5
pintura_vieja pintura_vieja e6e6e1 2 1 0 1
pintura_crema pintura e8dfc6 1.2 .9 0 .5
imprimacion pintura b9a43a 1.2 1.1 0 .5
aluminio aluminio e8eaec 1.5 .8 1 .7
aluminio_cepillado acero dfe2e6 .8 .7 1 .8
aluminio_oro acero_liso d9b45a 1 .8 1 .6
aluminio_negro aluminio 2b2d30 1.5 .9 1 .7
isorejilla aluminio c9d3bd 1.5 .8 1 .7
acero acero c9ccd0 .8 .9 1 1
acero_oscuro acero_liso 6d7176 1 1 1 .8
acero_estructura pintura 9aa1a8 1.2 .95 0 .6
acero_rojo pintura a8322a 1.2 .95 0 .6
inox placas e6eaee 4 .55 1 .7
inox_pulido acero_liso eceff2 2 .35 1 .4
inox_usado metal_rayado d8d6d2 2 1.4 1 1
titanio titanio a9a49c 1 .9 1 .7
titanio_quemado titanio 8a7fa0 1 .8 1 .7
inconel metal_usado b3aca2 1 .8 1 .8
niobio acero_liso 6b6f86 1 .75 1 .6
cobre cobre ffffff .6 .8 1 1
laton acero d8b25a .6 .7 1 .8
galvanizado galvanizado c9ccce 1.5 1.6 1 .6
oxidado oxidado ffffff 2 1 -1 1
oxido oxido ffffff 2 1 0 1
hierro hierro 4b4a48 1.5 1.1 1 1
carbono fibra_carbono ffffff .32 1 0 .8 laca
carbono_mate fibra_carbono d8d8d8 .32 1.8 0 .6
carbono_carbono fibra_carbono 6a6a6c .6 2.2 0 1
fibra_vidrio fibra_vidrio e8ebd8 .25 1 0 .6
fibra_vidrio_verde fibra_vidrio 9fb97e .25 .9 0 .6
tobera_canales canales d2cfca .4 1 1 1
tobera_cobre canales c98a63 .4 1 1 1
tobera_negra canales 55565a .4 1.2 1 .8
hollin liso 141312 1 1.8 0 .6
grafito liso 2a2a2c 1 1.3 .1 .5
espuma_naranja espuma c8763a 1.5 1 0 1
espuma_blanca espuma eceae2 1.5 1 0 .8
espuma_rosa espuma d79a90 1 1 0 .6
corcho corcho ffffff .5 1.1 0 1
mli_oro mli e2a83a .35 1 1 1
mli_plata mli e6e8ec .35 .9 1 1
mli_negro mli 26262b .35 1.6 .2 1
mli_ambar mli b8741f .35 1 1 1
losetas losetas ffffff 2.4 1 0 1
losetas_blancas losetas f0f0f0 2.4 1 0 1 . {"brillo":7}
ablativo ablativo ffffff 1 1 0 1
ablativo_quemado ablativo 3a2c24 1 1.1 0 1
manta manta ffffff 1 1 0 1
goma goma 1b1b1c .5 1.6 0 .7
goma_roja goma a82a20 .5 1.4 0 .6
plastico_blanco plastico f1f1ee .6 .8 0 .5
plastico_negro plastico 17181a .6 .9 0 .5
plastico_gris plastico 8f9296 .6 .9 0 .5
plastico_rojo plastico cc2a22 .6 .75 0 .5
plastico_azul plastico 1f5fc0 .6 .75 0 .5
plastico_verde plastico 2f9e4c .6 .75 0 .5
plastico_amarillo plastico f2c21a .6 .75 0 .5
plastico_naranja plastico f07a1c .6 .75 0 .5
pet liso d8eef0 1 .1 0 0 vidrio {"aux":0.12}
pet_verde liso 5cc27a 1 .1 0 0 vidrio {"aux":0.35}
pet_azul liso 6fb4e6 1 .1 0 0 vidrio {"aux":0.3}
agua_tanque liso 7fc3dc 1 .06 0 0 vidrio {"aux":0.45}
etiqueta plastico e23b30 .6 .6 0 .3 pintura
cinta_plata acero_liso b9bcc0 .3 1.5 .6 1
cinta_aislante plastico 1c1c1e .3 .7 0 1
papel liso f7f5ee 1 1.6 0 .4 pintura
carton carton ffffff .4 1 0 1
carton_pintado liso ffffff 1 1.2 0 .4 pintura
balsa contrachapado ffe9c0 .35 1.2 0 .7 . {"brillo":2.1}
contrachapado contrachapado ffffff .7 1 0 1
madera tablas ffffff 1.6 1 0 1
madera_vieja tablas_viejas ffffff 1.8 1 0 1
osb osb ffffff 1.2 1 0 1
terraza terraza c9a27c 1.6 1 0 1
cerca cerca ffffff 1.8 1 0 1
piso_madera piso_madera ffffff 2 .7 0 1
revestimiento revestimiento f2efe6 2 1 0 1 pintura
nylon_naranja nylon f2701a 1 1 0 .6 tela,doble
nylon_blanco nylon f6f6f4 1 1 0 .6 tela,doble
nylon_rojo nylon d3261f 1 1 0 .6 tela,doble
nylon_azul nylon 1f58b8 1 1 0 .6 tela,doble
nylon_librea nylon ffffff 1 1 0 .6 tela,doble,pintura
bolsa_plastica liso f4f4f8 1 .4 0 0 vidrio,doble {"aux":0.55}
cuerda tela d9d3c2 .1 1.3 0 1
kevlar tela d8c25a .15 1.2 0 1
tela_traje manta f0efe9 .6 1 0 .8 tela
tela_azul tela 2f4f86 .4 1.1 0 .8 tela
tela_gris tela 74777c .4 1.1 0 .8 tela
tela_naranja tela e2661c .4 1.1 0 .8 tela
acolchado acolchado 5c6470 .8 1 0 1 tela
arcilla goma a86a4a .4 2 0 1
tenis tela d3e14a .12 1.6 0 1 tela
vidrio liso cfe0e4 1 .06 0 0 vidrio {"aux":0.15}
vidrio_oscuro liso 1c2226 1 .06 0 0 laca
vidrio_dorado liso d8a03a 1 .12 1 0
vidrio_edificio liso 3c5561 1 .08 .3 0 laca
panel_solar panel_solar ffffff 1 .8 0 .5 laca
panel_solar_oro mli c79a3d .5 1.2 1 .3
circuito circuito ffffff .12 1 -1 1
espejo liso f4f6f8 1 .05 1 0
led_rojo liso ff2a18 1 1 0 0 emisivo {"emision":14}
led_verde liso 22ff60 1 1 0 0 emisivo {"emision":10}
led_azul liso 3c9cff 1 1 0 0 emisivo {"emision":12}
led_ambar liso ffa21a 1 1 0 0 emisivo {"emision":14}
luz_blanca liso fff2dc 1 1 0 0 emisivo {"emision":60}
luz_fria liso e6f1ff 1 1 0 0 emisivo {"emision":60}
luz_calida liso ffd29a 1 1 0 0 emisivo {"emision":30}
pantalla liso 5fc6ff 1 1 0 0 emisivo {"emision":2.5}
rejilla rejilla ffffff 1.2 1 1 1 recorte,doble
calco liso ffffff 1 1.1 0 0 calco
chapa_diamante chapa_diamante b8bcc0 1 1.4 1 1
chapa_blanca chapa_corrugada eceef0 2 1.2 0 1 pintura
chapa_gris chapa_corrugada 9aa2a8 2 1.2 0 1
chapa_azul chapa_corrugada 2f5f93 2 1.2 0 1
hormigon hormigon ffffff 4 1.1 0 1
hormigon_claro hormigon_pared ffffff 4 1.1 0 1
hormigon_losas hormigon_losas ffffff 8 1.1 0 1
hormigon_arido hormigon_arido ffffff 3 1 0 1
hormigon_quemado hormigon 5a5550 4 1.2 0 1
ladrillo ladrillo ffffff 1.6 1 0 1
ladrillo_refractario bloque cfa27a 2.4 1 0 1
bloque bloque c9c7c1 3.2 1 0 1
estuco estuco efe9dc 2.5 1.1 0 1 pintura
asfalto asfalto ffffff 3 1.1 0 1
asfalto_viejo asfalto_viejo ffffff 4 1.1 0 1
epoxi_gris hormigon b9bfc4 6 .45 0 .25 laca
epoxi_blanco liso e6e8ea 4 .4 0 .2 laca
epoxi_azul liso 27496e 4 .4 0 .2 laca
linea_amarilla pintura_vieja f2bd18 2 1 0 .5
linea_blanca pintura_vieja f5f5f2 2 1 0 .5
linea_roja pintura_vieja c5271f 2 1 0 .5
linea_negra pintura_vieja 1a1a1b 2 1 0 .5
tejas tejas ffffff 2.2 1 0 1
tejas_rojas tejas_rojas ffffff 2.4 1 0 1
azulejo azulejo eef2f4 1.2 1 0 1
yeso estuco f4f2ec 3 1.2 0 .4 pintura
corteza corteza ffffff 1 1 0 1
corteza2 corteza2 ffffff 1 1 0 1
hojas liso 4f7f35 1 1.2 0 0 follaje,doble
hojas_palma liso 5b8a3a 1 1.1 0 0 follaje,doble
hojas_pino liso 3a5f37 1 1.2 0 0 follaje,doble
hojas_seco liso 9b8a55 1 1.2 0 0 follaje,doble
cultivo cultivo ffffff .8 1 0 1 follaje
roca roca ffffff 2.5 1 0 1
roca_luna regolito c9c4bc 2 1 0 1.3
roca_marte marte_piedra e0a884 2.5 1 0 1
regolito regolito ffffff 3 1 0 1
regolito_sinter regolito 8c8780 1.5 .8 0 .5
marte_suelo marte_suelo ffffff 3 1 0 1
marte_hormigon hormigon c98f68 4 1.1 0 1
arena arena ffffff 2 1.1 0 1
grava grava ffffff 1.5 1.1 0 1
tierra laterita b9a07e 2 1.1 0 1 . {"brillo":1.8}
piel liso d9a07c 1 1.1 0 0
hielo nieve e8f3fa 1.5 .5 0 .8
"""
# Como envejece cada material (lo usa el sombreador): 1 pintura sobre metal, 2 metal que no se oxida, 3 hierro/acero, 4 plastico y goma,
# 5 papel/carton/madera, 6 tela, 7 mineral, 8 compuesto, 9 proteccion termica, 0 no envejece
def vejez(n, capa, marcas):
    if any(m in marcas for m in ("emisivo", "vidrio", "follaje", "calco")) or n.startswith(("vidrio", "espejo", "piel", "hielo", "hollin", "regolito", "marte_suelo", "arena", "grava", "tierra", "roca", "corteza", "cultivo", "agua")): return 0
    if n in ("papel", "carton", "carton_pintado", "balsa", "contrachapado", "osb", "etiqueta") or n.startswith(("madera", "terraza", "cerca", "piso_madera", "revestimiento")): return 5
    if n.startswith(("acero_estructura", "acero_rojo", "librea", "pintura", "imprimacion", "chapa_blanca", "chapa_gris", "chapa_azul", "linea_", "epoxi")): return 7 if n.startswith("epoxi") else 2 if n == "librea_inox" else 1
    if n.startswith(("aluminio", "isorejilla", "inox", "titanio", "inconel", "niobio", "cobre", "laton", "tobera", "galvanizado", "circuito")): return 2
    if n.startswith(("acero", "hierro", "oxid", "chapa_diamante", "rejilla")): return 3
    if n.startswith(("carbono", "fibra", "grafito", "panel_solar")): return 8
    if n.startswith(("espuma", "corcho", "mli", "losetas", "ablativo", "manta", "poliestireno")): return 9
    if n.startswith(("nylon", "tela", "acolchado", "cuerda", "kevlar", "tenis")): return 6
    if n.startswith(("hormigon", "ladrillo", "bloque", "estuco", "asfalto", "tejas", "azulejo", "yeso", "marte_hormigon")): return 7
    return 4
D = {}; capas = []
for l in P.strip().splitlines():
    c = l.split(None, 8); n, capa, col, tam, rug, met, rel = c[:7]; mk = c[7] if len(c) > 7 else "."; ex = json.loads(c[8]) if len(c) > 8 else {}
    if mk.startswith("{"): ex = json.loads(" ".join(c[7:])); mk = "."
    d = dict(capa=capa, color=col, tam=float(tam), rug=float(rug), metal=float(met), relieve=float(rel)); 
    if mk != ".": d["marcas"] = mk.split(",")
    q = vejez(n, capa, d.get("marcas", []));
    if q: d["vejez"] = q
    d.update(ex); D[n] = d; capa in capas or capas.append(capa)
for c in "pasto pasto_seco pasto_tierra arena grava laterita roca acantilado playa nieve regolito marte_suelo marte_piedra poliestireno plastico_usado hormigon".split(): c in capas or capas.append(c)
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "datos")
with open(R + "/materiales.json", "w", encoding="utf8") as f:
    f.write('{"capas":' + json.dumps(capas) + ',\n"materiales":{\n' + ",\n".join(json.dumps(k) + ":" + json.dumps(v) for k, v in D.items()) + "\n}}\n")
print(len(D), "materiales,", len(capas), "capas"); falta = [c for c in capas if not os.path.exists(f"{R}/texturas/mat/{c}_m.jpg")]; print("faltan texturas:", falta)

#!/usr/bin/env python3
"""Genera datos/materiales.json: la paleta de materiales del juego (nombre -> capa de textura + parametros).
Columnas: nombre, capa, color, metros por textura, rugosidad x, metal (-1 = de la textura), relieve, marcas, extra"""
import json, os
P = """
librea pintura ffffff 1.2 .8 0 .5 pintura
librea_inox placas e9edf0 4 .62 1 .7 pintura
librea_mate liso ffffff 1 1.3 0 .3 pintura
librea_auto liso ffffff 1 .42 0 0 pintura,laca
negro_laca liso 1d1d1f 1 .45 0 0 laca {"vejez":1}
carbono_fino fibra_carbono ffffff .10 1 0 .8 laca
llanta_plata liso ebedef 1 .72 .72 0 . {"vejez":2}
disco_ceramico liso 6b6b6d 1 .9 .3 0 . {"vejez":3}
pinza_roja liso c21416 1 .6 0 0 laca {"vejez":1}
panal panal ffffff .15 1 -1 1 . {"vejez":3}
optica_roja liso b4080f 1 .16 0 0 laca {"vejez":1}
optica_ambar liso f29a26 1 .24 0 0 laca {"vejez":1}
optica_clara liso f4f6fa 1 .5 0 0 laca {"vejez":1}
cuero_rojo goma b5191c .3 .78 0 .5
alcantara tela 464648 .10 .95 0 .7 tela
satinado_negro liso 47474a 1 .62 .2 0
pintura_blanca pintura f2f3f2 1.2 .8 0 .5 pintura
esmalte_blanco pintura f2f3f2 1.2 .8 0 .5 . {"vejez":1}
pintura_negra pintura 1a1b1d 1.2 .85 0 .5
pintura_gris pintura 8b9096 1.2 .85 0 .5
pintura_gris_osc pintura 3c4046 1.2 .9 0 .5
pintura_roja pintura c0221c 1.2 .8 0 .5
pintura_naranja pintura e8691b 1.2 .8 0 .5
pintura_amarilla pintura f0b90f 1.2 .8 0 .5
pintura_azul pintura 1d4f9c 1.2 .8 0 .5
pintura_verde pintura 2f7a45 1.2 .8 0 .5
pintura_celeste pintura 8ea6b2 1.2 .8 0 .4
pintura_bordo pintura 62282a 1.2 .75 0 .4
pintura_arena pintura b8a57e 1.2 .8 0 .4
pintura_musgo pintura 56634c 1.2 .85 0 .4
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
titanio titanio a9a49c 1 .9 1 .7 . {"brillo":1.35}
titanio_quemado titanio 8a7fa0 1 .8 1 .7
inconel metal_usado b3aca2 1 .8 1 .8
niobio acero_liso 6b6f86 1 .75 1 .6
cobre cobre ffffff .6 .8 1 1 . {"brillo":1.6}
laton acero d8b25a .6 .7 1 .8
galvanizado galvanizado c9ccce 1.5 1.6 1 .6
oxidado oxidado ffffff 2 1 -1 1
oxido oxido ffffff 2 1 0 1
hierro hierro 6a6866 1.5 1.1 1 1
carbono fibra_carbono ffffff .32 1 0 .8 laca
carbono_mate fibra_carbono d8d8d8 .32 1.8 0 .6
carbono_carbono fibra_carbono b0b0b2 .6 2.2 0 1
fibra_vidrio fibra_vidrio e8ebd8 .25 1 0 .6
fibra_vidrio_verde fibra_vidrio 9fb97e .25 .9 0 .6
tobera_canales canales d2cfca .4 1 1 1
tobera_cobre canales c98a63 .4 1 1 1
tobera_negra canales 55565a .4 1.2 1 .8
hollin liso 141312 1 1.8 0 .6
grafito liso 2a2a2c 1 1.3 .1 .5
espuma_naranja espuma c8763a 1.5 1 0 1 espuma
espuma_blanca espuma eceae2 1.5 1 0 .8 espuma
espuma_rosa espuma d79a90 1 1 0 .6 espuma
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
goma goma 2c2c2d .5 1.6 0 .7
goma_roja goma a82a20 .5 1.4 0 .6
plastico_blanco plastico f1f1ee .6 .8 0 .5
plastico_negro plastico 242528 .6 .9 0 .5
plastico_gris plastico 8f9296 .6 .9 0 .5
plastico_rojo plastico cc2a22 .6 .75 0 .5
plastico_azul plastico 1f5fc0 .6 .75 0 .5
plastico_verde plastico 2f9e4c .6 .75 0 .5
plastico_amarillo plastico f2c21a .6 .75 0 .5
plastico_naranja plastico f07a1c .6 .75 0 .5
plastico_rosa plastico e58a92 .6 .85 0 .5
plastico_viejo_verde plastico_usado 5e7f63 .8 1.15 0 .5
plastico_viejo_azul plastico_usado 5b7ca3 .8 1.15 0 .5
plastico_viejo_rojo plastico_usado b2594e .8 1.15 0 .5
plastico_viejo_blanco plastico_usado dcd8c8 .8 1.15 0 .5
plastico_viejo_gris plastico_usado 85878a .8 1.15 0 .5
plastico_viejo_negro plastico_usado 3a3b3d .8 1.15 0 .5
plastico_viejo_amarillo plastico_usado d9b957 .8 1.15 0 .5
plastico_viejo_naranja plastico_usado cc7f4b .8 1.15 0 .5
pet liso d8eef0 1 .1 0 0 vidrio {"aux":0.12}
pet_verde liso 5cc27a 1 .1 0 0 vidrio {"aux":0.35}
pet_azul liso 6fb4e6 1 .1 0 0 vidrio {"aux":0.3}
agua_tanque liso 7fc3dc 1 .06 0 0 vidrio {"aux":0.45}
agua_pileta liso 7fd0d6 1 .05 0 0 vidrio,agua
agua_fuente liso a4cdc8 1 .05 0 0 vidrio,agua,emisivo {"aux":0.95,"emision":0.0016}
agua_chorro liso eef4f6 1 .28 0 0 chorro,doble,emisivo {"aux":0.4,"emision":0.004}
agua_espuma liso f2f6f7 1 .55 0 0 chorro,doble,emisivo {"aux":0.9,"emision":0.003}
acero_espejo acero_liso e6e9ea 2 .20 1 .25 . {"vejez":0}
etiqueta plastico e23b30 .6 .6 0 .3 pintura
cinta_plata acero_liso b9bcc0 .3 1.5 .6 1
cinta_aislante plastico 28282b .3 .7 0 1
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
cerca_gris cerca c4c3c2 1.8 1 0 1
madera_azul tablas_viejas 6c8db0 1.8 1 0 1 . {"brillo":1.4}
madera_verde tablas_viejas 86a67e 1.8 1 0 1 . {"brillo":1.2}
madera_roja tablas_viejas b85a48 1.8 1 0 1 . {"brillo":1.4}
madera_blanca tablas_viejas f0eee6 1.8 1 0 1 . {"brillo":2.0}
piso_madera piso_madera ffffff 2 .7 0 1
revestimiento revestimiento f2efe6 2 1 0 1 pintura
revestimiento_azul revestimiento 86a0b0 2 1 0 1
revestimiento_crema revestimiento e6d9b4 2 1 0 1
nylon_naranja nylon f2701a 1 1 0 .6 tela,doble
nylon_blanco nylon f6f6f4 1 1 0 .6 tela,doble
nylon_rojo nylon d3261f 1 1 0 .6 tela,doble
nylon_azul nylon 1f58b8 1 1 0 .6 tela,doble
nylon_celeste nylon 7395ad 1 1.1 0 .6 tela,doble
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
vidrio liso cfe0e4 1 .06 0 0 vidrio {"aux":0.05}
vidrio_auto liso b9c2c4 1 .05 0 0 vidrio {"aux":0.03}
vidrio_claro liso f3f6f7 1 .04 0 0 vidrio {"aux":0.03}
vidrio_lechoso liso b9c6ae 1 .34 0 0 vidrio,doble {"aux":0.5}
vidrio_oscuro liso 1c2226 1 .06 0 0 laca
mosquitero liso 6f7776 1 .16 0 0 vidrio,doble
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
pantalla_clara liso e7edf3 1 1 0 0 emisivo {"emision":1.6}
pantalla_roja liso ff3020 1 1 0 0 emisivo {"emision":2.2}
rejilla rejilla ffffff 1.2 1 1 1 recorte,doble
calco liso ffffff 1 1.1 0 0 calco
chapa_diamante chapa_diamante b8bcc0 1 1.4 1 1
chapa_blanca chapa_corrugada eceef0 2 1.2 0 1 pintura
chapa_gris chapa_corrugada 9aa2a8 2 1.2 0 1
chapa_azul chapa_corrugada 2f5f93 2 1.2 0 1
hormigon hormigon ffffff 4 1.1 0 1
hormigon_claro hormigon_pared ffffff 4 1.1 0 .4
hormigon_losas hormigon_losas ffffff 8 1.1 0 1
hormigon_arido hormigon_arido ffffff 3 1 0 1
hormigon_quemado hormigon 5a5550 4 1.2 0 1
ladrillo ladrillo ffffff 1.6 1 0 1
ladrillo_casa ladrillo ffffff 1.05 1 0 1
ladrillo_refractario bloque cfa27a 2.4 1 0 1
bloque bloque c9c7c1 3.2 1 0 1
bloque_crema bloque e6dcc2 1.6 1 0 1
bloque_casa bloque c9c7c1 1.6 1 0 1
estuco estuco efe9dc 2.5 1.1 0 1 pintura
estuco_salmon estuco e8bfa4 2.5 1.1 0 1
estuco_celeste estuco a7c3c8 2.5 1.1 0 1
estuco_amarillo estuco e8d09a 2.5 1.1 0 1
asfalto asfalto ffffff 3 1.1 0 1
asfalto_viejo asfalto_viejo ffffff 4 1.1 0 1
asfalto_calle asfalto_viejo a9abad 4 1.1 0 1
asfalto_parche asfalto a2a2a4 3 1.1 0 1
fondo_pileta estuco 9fdce6 2.5 1 0 1
epoxi_gris hormigon b9bfc4 6 .45 0 .25 laca
patente liso ffffff 1 .8 0 0 patente {"vejez":1}
epoxi_blanco liso e6e8ea 4 .4 0 .2 laca
epoxi_azul liso 27496e 4 .4 0 .2 laca
linea_amarilla pintura_vieja f2bd18 2 1 0 .5
linea_blanca pintura_vieja f5f5f2 2 1 0 .5
linea_roja pintura_vieja c5271f 2 1 0 .5
linea_negra pintura_vieja 262628 2 1 0 .5
tejas tejas ffffff 2.2 1 0 1
tejas_rojas tejas_rojas ffffff 2.4 1 0 1
tejas_grises tejas d4d8dc 2.2 1 0 1 . {"brillo":1.7}
tejas_marrones tejas dcb696 2.2 1 0 1 . {"brillo":1.6}
tejas_curtidas tejas_rojas bcf4ff 2.4 1.1 0 1 . {"brillo":1.75}
azulejo azulejo eef2f4 1.2 1 0 1
yeso estuco f4f2ec 3 1.2 0 .4 pintura
corteza corteza ffffff 1 1 0 1
corteza2 corteza2 ffffff 1 1 0 1
hojas liso 4f7f35 1 1.2 0 0 follaje,doble
hojas_palma hojas_palma ffffff 1 1.9 0 1 follaje,doble,recorte
hojas_palma_clara hojas_palma f8f4dc 1 1.9 0 1 follaje,doble,recorte {"brillo":1.12}
hojas_palma_seca hojas_palma ffcf9a 1 1.9 0 1 follaje,doble,recorte {"brillo":1.9}
hojas_pino hojas_pino ffffff 1 1.9 0 1 follaje,doble,recorte
hojas_pino_claro hojas_pino f2efc8 1 1.9 0 1 follaje,doble,recorte {"brillo":1.25}
hojas_roble hojas_roble ffffff 1 1.9 0 1 follaje,doble,recorte
hojas_roble_claro hojas_roble f3f0cc 1 1.9 0 1 follaje,doble,recorte {"brillo":1.22}
musgo hojas_roble f6f8ee 1 1.9 0 1 follaje,doble,recorte
hojas_arbusto hojas_arbusto ffffff 1 1.9 0 1 follaje,doble,recorte
hojas_arbusto_claro hojas_arbusto f3efc6 1 1.9 0 1 follaje,doble,recorte {"brillo":1.22}
pasto_hoja pasto_matas c4e0a6 1 1.9 0 .8 follaje,doble,recorte
pasto_hoja_claro pasto_matas e2eaa8 1 1.9 0 .8 follaje,doble,recorte {"brillo":1.12}
flor_roja pasto_matas e0304a 1 1.9 0 1 follaje,doble,recorte
corteza_palma corteza_palma ffffff 1 1 0 .9
corteza_pino corteza d6b8a0 1 1 0 1
corteza_rama corteza2 b4a798 1 1 0 1
hojas_seco liso 9b8a55 1 1.2 0 0 follaje,doble
cultivo cultivo ffffff .8 1 0 1 follaje
roca roca ffffff 2.5 1 0 1
roca_luna roca_basalto a8a49c 1.6 1 0 1
roca_marte roca_basalto b98e6f 1.6 1 0 1
roca_venus roca_basalto 82796e 1.6 1 0 1
roca_mercurio roca_basalto 7c7670 1.6 1 0 1
regolito regolito 9a9997 3 1 0 1
regolito_sinter regolito 7f7e7c 1.5 .8 0 .5
marte_huella marte_suelo 8f827d 2 1 0 1
marte_suelo marte_suelo c2b7b2 3 1 0 1
marte_hormigon hormigon c98f68 4 1.1 0 1
arena arena ffffff 2 1.1 0 1
grava grava ffffff 1.5 1.1 0 1
tierra laterita b9a07e 2 1.1 0 1 . {"brillo":1.8}
piel liso d9a07c 1 1.1 0 0 piel
piel_clara liso e9b898 1 1.1 0 0 piel
piel_media liso b67c56 1 1.1 0 0 piel
piel_oscura liso 7a4f37 1 1.05 0 0 piel
labios liso c0796a 1 .9 0 0
labios_osc liso 70443a 1 .9 0 0
ojo liso f1ede6 1 .35 0 0 laca
iris_marron liso 4a2a16 1 .3 0 0 laca
iris_claro liso 5f7f8c 1 .3 0 0 laca
pelo_negro acero 1c1715 .25 1 0 1.2
pelo_castano acero 4b2f1d .25 1 0 1.2
algodon_celeste fibra_vidrio 93b3d1 .16 1.9 0 .8 tela
pelo_canoso acero b8b3ab .25 1.1 0 1.2
traje_blanco nylon ebe8e0 .2 1.35 0 .8 tela
traje_gris nylon 8b8f94 .2 1.35 0 .8 tela
traje_polvo nylon a4998a .2 1.5 0 .8 tela
traje_sucio nylon cdc5b7 .2 1.45 0 .8 tela
traje_naranja nylon de5f1c .2 1.3 0 .9 tela
jean tela 41587c .12 1.15 0 .8 tela {"brillo":1.45}
jean_osc tela 2b3950 .12 1.15 0 .8 tela {"brillo":1.45}
algodon_blanco fibra_vidrio f5f1ec .16 1.9 0 .8 tela
algodon_gris fibra_vidrio 94979d .16 1.9 0 .8 tela
algodon_negro fibra_vidrio 27272b .16 1.9 0 .8 tela
algodon_rojo fibra_vidrio a83c2b .16 1.9 0 .8 tela
algodon_bordo fibra_vidrio 6a221d .16 1.9 0 .8 tela
algodon_azul fibra_vidrio 33558c .16 1.9 0 .8 tela
algodon_verde fibra_vidrio 4d7a48 .16 1.9 0 .8 tela
algodon_mostaza fibra_vidrio d79b2c .16 1.9 0 .8 tela
gabardina tela a58d66 .1 1.2 0 .7 tela {"brillo":1.45}
cuero_marron goma 5b3a24 .3 .8 0 .5
cuero_negro goma 201e1d .3 .75 0 .5
chaleco_fluo nylon cfe61e .3 1.2 0 .5 tela
reflectante acero_liso d5d8da .3 1.1 .35 .5
cuero_blanco goma f0ede6 .3 .8 0 .5 . {"brillo":1.2}
hielo nieve e8f3fa 1.5 .5 0 .8
librea_auto liso ffffff 1 .42 0 0 pintura,laca
cromado liso eceef0 1 .10 1 0
optica liso d9dde0 1 .16 1 0
plastico_tablero plastico 292b2f .35 1.25 0 .9
tela_asiento tela 3a3d42 .25 1.15 0 1 tela
alfombra manta 26282b .3 1.4 0 1 tela
"""
# Arboles de ciudad y de jardin (blender/arboles.py): sus capas van despues de todas las otras para no correr los numeros de capa que ya se usan.
P_ARBOLES = """
hojas_ciudad hojas_ciudad ffffff 1 2.2 0 1 follaje,doble,recorte
hojas_ciudad_claro hojas_ciudad f6f3cf 1 2.2 0 1 follaje,doble,recorte {"brillo":1.25}
hojas_ciudad_oscuro hojas_ciudad d3dccb 1 2.2 0 1 follaje,doble,recorte {"brillo":0.82}
hojas_ciudad_fria hojas_ciudad cfe0dc 1 2.2 0 1 follaje,doble,recorte
hojas_tropical hojas_tropical ffffff 1 2.3 0 1 follaje,doble,recorte
hojas_tropical_claro hojas_tropical f7f2c6 1 2.3 0 1 follaje,doble,recorte {"brillo":1.3}
hojas_tropical_oscuro hojas_tropical ced9c6 1 2.3 0 1 follaje,doble,recorte {"brillo":0.82}
hojas_tropical_seca hojas_tropical f0b478 1 1.9 0 1 follaje,doble,recorte {"brillo":1.7}
flor_rosa flores_arbol ef9edc 1 1.6 0 .7 follaje,doble,recorte {"brillo":1.95}
flor_rosa_claro flores_arbol f5c6ee 1 1.6 0 .7 follaje,doble,recorte {"brillo":2.1}
flor_flamboyan flores_arbol f25a26 1 1.6 0 .8 follaje,doble,recorte {"brillo":1.55}
flor_lila flores_arbol 9a7cf2 1 1.6 0 .7 follaje,doble,recorte {"brillo":1.65}
flor_fucsia flores_arbol e636b0 1 1.6 0 .7 follaje,doble,recorte {"brillo":1.5}
flor_lila_claro flores_arbol b8a2fa 1 1.6 0 .7 follaje,doble,recorte {"brillo":1.75}
flor_fucsia_claro flores_arbol f262c4 1 1.6 0 .7 follaje,doble,recorte {"brillo":1.6}
flor_escarlata flores_arbol e23a22 1 1.6 0 .8 follaje,doble,recorte {"brillo":1.45}
flor_amarilla flores_arbol fbd238 1 1.6 0 .8 follaje,doble,recorte {"brillo":1.9}
flor_blanca flores_arbol ffffff 1 1.6 0 .8 follaje,doble,recorte {"brillo":1.6}
corteza_platano roca ece2c4 1.3 1.05 0 .5
corteza_abedul pintura_vieja ffffff .8 1.1 0 .5
corteza_eucalipto corteza_palma f2e4d2 1.6 1 0 .5 . {"brillo":1.6}
corteza_palma_real hormigon_pared dcd9d0 2.4 1 0 .7
corteza_gris corteza2 cfcac2 1 1 0 .8 . {"brillo":1.25}
corteza_lisa corteza2 d8d0c4 1.8 .95 0 .35 . {"brillo":1.7}
corteza_abeto corteza 94857a 1 1 0 1
capitel_palma liso 6a8a4c 1 .75 0 0 . {"vejez":0}
coco_fruta liso 8b9440 1 .8 0 0 . {"vejez":0}
"""
# Los monumentos (blender/monumentos.py). Marca "banado": de noche lo alumbran reflectores calidos (cuanto a cada parte va en el modelo)
P_MONU = """
piedra_jabon hormigon_pared cdcec2 3 1 0 .5 banado {"vejez":7,"emision":0.00176}
piedra_clara hormigon_pared d2c8b2 3 1 0 .5 banado {"vejez":7,"emision":0.00168}
piedra_piso hormigon_losas c4beb2 3 1 0 .8 . {"vejez":7}
granito_oscuro hormigon_pared 55524f 2.4 .62 0 .3 banado {"vejez":7,"emision":0.00168}
marmol_blanco hormigon_pared e6e3dc 3 .8 0 .25 banado {"vejez":7,"emision":0.00176}
travertino hormigon_pared c6b496 3.4 1.05 0 .9 banado {"vejez":7,"emision":0.00168}
ladrillo_romano ladrillo 8d8d74 2.6 1.1 0 1 banado {"vejez":7,"emision":0.00168}
ruina roca b1aca0 3 1.05 0 .9 banado {"vejez":7,"emision":0.00126}
hierro_pardo pintura 8a6b4c 1.2 1.05 0 .5 banado {"vejez":1,"emision":0.010}
hierro_fino pintura 8a6b4c 1.2 1.05 0 .3 banado,doble {"vejez":1,"emision":0.010}
hierro_negro pintura 2b2f34 1.2 .95 0 .5 . {"vejez":1}
cobre_verde hormigon_pared 8ab5a2 4 .85 0 .35 banado {"vejez":7,"emision":0.00189}
pan_de_oro liso f4c552 1 .8 1 0 banado {"vejez":2,"emision":0.004}
globo_mar pintura 4f8fc0 1.2 .9 0 .4 banado {"vejez":1,"emision":0.00168}
globo_tierra pintura 7aa05c 1.2 1 0 .5 banado {"vejez":1,"emision":0.00168}
esfera_reloj liso fbf6e6 1 .5 0 0 banado {"vejez":0,"emision":0.014}
azulejo_marfil azulejo fbf6ea 2.4 .8 0 .5 banado {"vejez":7,"emision":0.00189}
granito_rosa hormigon_losas ad9789 3 1 0 .7 banado {"vejez":7,"emision":0.00126}
vidrio_bronce liso 5a4836 1 .1 .25 0 laca {"emision":0.0015}
ladrillo_rojo ladrillo 875e51 2.2 1.05 0 1 banado {"vejez":7,"emision":0.00168}
cupula_roja pintura b83a2c 1.4 .8 0 .4 banado {"vejez":1,"emision":0.00168}
cupula_verde pintura 3f8a5c 1.4 .8 0 .4 banado {"vejez":1,"emision":0.00168}
cupula_azul pintura 2f64a8 1.4 .8 0 .4 banado {"vejez":1,"emision":0.00168}
cupula_blanca pintura f0ede4 1.4 .8 0 .4 banado {"vejez":1,"emision":0.00168}
cupula_ocre pintura d9a23c 1.4 .8 0 .4 banado {"vejez":1,"emision":0.00168}
granito_claro hormigon_pared b8ab9b 2.6 .95 0 .7 banado {"vejez":7,"emision":0.00168}
azul_prusia pintura 24345f 1.2 .8 0 .3 banado {"vejez":1,"emision":0.004}
naranja_puente pintura c4502f 2.2 .95 0 .5 banado {"vejez":1,"emision":0.005}
azul_puente pintura 6f9cc6 1.6 .9 0 .5 banado {"vejez":1,"emision":0.005}
azul_fino pintura 6f9cc6 1.6 .9 0 .3 banado,doble {"vejez":1,"emision":0.005}
blanco_fino pintura e8e6df 1.6 .9 0 .3 banado,doble {"vejez":1,"emision":0.003}
pizarra tejas 5c626b 2.4 .9 0 .7 banado {"vejez":7,"emision":0.00126}
ladrillo_dorado ladrillo a3baa0 2.2 1.05 0 1 banado {"vejez":7,"emision":0.00168}
arena_circo arena b4ab9f 4 1.05 0 .6 . {"vejez":0}
bronce_viejo hormigon_pared 5b5142 2.4 .58 0 .3 banado {"vejez":7,"emision":0.0017}
marmol_viejo hormigon_pared d8c8af 2.6 .95 0 .8 banado {"vejez":7,"emision":0.00176}
bronce_verde hormigon_pared 566353 2.4 .60 0 .3 banado {"vejez":7,"emision":0.0017}
fondo_fuente azulejo 86a5a4 1.2 .60 0 .5 banado {"vejez":7,"emision":0.0022}
marmol_piso hormigon_losas dbd6ca 3 .8 0 .5 . {"vejez":7}
revoque_crema estuco e4dcc9 2.5 1.05 0 .5 banado {"vejez":7,"emision":0.00176}
revoque_blanco estuco f1ede4 2.5 1.05 0 .4 banado {"vejez":7,"emision":0.00176}
vitral liso 2b3642 1 .2 .1 0 laca,banado {"vejez":0,"emision":0.010}
mosaico_crema azulejo efe6cb 1.6 .75 0 .4 banado {"vejez":7,"emision":0.00176}
mosaico_amarillo azulejo efd676 1.6 .7 0 .4 banado {"vejez":7,"emision":0.00176}
mosaico_azul azulejo 3d6db4 1.6 .7 0 .4 banado {"vejez":7,"emision":0.0024}
lamina_blanca chapa_corrugada dedcd4 2 .9 0 .5 banado {"vejez":7,"emision":0.0009}
lamina_gris chapa_corrugada 94999a 2 .9 0 .6 banado {"vejez":7,"emision":0.0009}
"""
# Como envejece cada material (lo usa el sombreador): 1 pintura sobre metal, 2 metal que no se oxida, 3 hierro/acero, 4 plastico y goma,
# 5 papel/carton/madera, 6 tela, 7 mineral, 8 compuesto, 9 proteccion termica, 0 no envejece
def vejez(n, capa, marcas):
    if any(m in marcas for m in ("emisivo", "vidrio", "follaje", "calco")) or n.startswith(("vidrio", "espejo", "piel", "pelo_", "ojo", "iris", "labios", "hielo", "hollin", "regolito", "marte_suelo", "arena", "grava", "tierra", "roca", "corteza", "cultivo", "agua")): return 0
    if n in ("papel", "carton", "carton_pintado", "balsa", "contrachapado", "osb", "etiqueta") or n.startswith(("madera", "terraza", "cerca", "piso_madera", "revestimiento")): return 5
    if n.startswith(("acero_estructura", "acero_rojo", "librea", "pintura", "imprimacion", "chapa_blanca", "chapa_gris", "chapa_azul", "linea_", "epoxi")): return 7 if n.startswith("epoxi") else 2 if n == "librea_inox" else 1
    if n.startswith(("aluminio", "isorejilla", "inox", "titanio", "inconel", "niobio", "cobre", "laton", "tobera", "galvanizado", "circuito")): return 2
    if n.startswith(("acero", "hierro", "oxid", "chapa_diamante", "rejilla")): return 3
    if n.startswith(("carbono", "fibra", "grafito", "panel_solar")): return 8
    if n.startswith(("espuma", "corcho", "mli", "losetas", "ablativo", "manta", "poliestireno")): return 9
    if n.startswith(("nylon", "tela", "acolchado", "cuerda", "kevlar", "tenis", "traje_", "jean", "algodon", "gabardina", "chaleco")): return 6
    if n.startswith(("hormigon", "ladrillo", "bloque", "estuco", "asfalto", "tejas", "azulejo", "yeso", "marte_hormigon")): return 7
    return 4
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "datos")
D = {}; capas = json.load(open(R + "/materiales.json", encoding="utf8"))["capas"] if os.path.exists(R + "/materiales.json") else []   # las capas no cambian de numero: las nuevas van al final
def leer(T):
    for l in T.strip().splitlines():
        c = l.split(None, 8); n, capa, col, tam, rug, met, rel = c[:7]; mk = c[7] if len(c) > 7 else "."; ex = json.loads(c[8]) if len(c) > 8 else {}
        if mk.startswith("{"): ex = json.loads(" ".join(c[7:])); mk = "."
        d = dict(capa=capa, color=col, tam=float(tam), rug=float(rug), metal=float(met), relieve=float(rel)); 
        if mk != ".": d["marcas"] = mk.split(",")
        q = vejez(n, capa, d.get("marcas", []));
        if q: d["vejez"] = q
        d.update(ex); D[n] = d; capa in capas or capas.append(capa)
leer(P)
for c in "pasto pasto_seco pasto_tierra arena grava laterita roca acantilado playa nieve regolito marte_suelo marte_piedra poliestireno plastico_usado hormigon hojarasca".split(): c in capas or capas.append(c)
leer(P_ARBOLES)
# En los monumentos el color de la tabla es el que se ve: se descuenta lo oscura que es la foto de cada textura (el promedio de su brillo, medido)
CLARO = {"hormigon_pared": .24, "hormigon_losas": .26, "ladrillo": .10, "roca": .35, "pintura": .79, "liso": .79, "azulejo": .78, "tejas": .077, "arena": .345, "estuco": .775, "chapa_corrugada": .774}
antes = set(D); leer(P_MONU)
for k in D:
    if k not in antes: D[k]["brillo"] = round(1 / CLARO[D[k]["capa"]], 2)
assert len(D) <= 4000, f"{len(D)} materiales"
with open(R + "/materiales.json.tmp", "w", encoding="utf8") as f:   # aparte y despues se renombra: otros programas lo leen todo el tiempo
    f.write('{"capas":' + json.dumps(capas) + ',\n"materiales":{\n' + ",\n".join(json.dumps(k) + ":" + json.dumps(v) for k, v in D.items()) + "\n}}\n")
os.replace(R + "/materiales.json.tmp", R + "/materiales.json")
print(len(D), "materiales,", len(capas), "capas"); falta = [c for c in capas if not os.path.exists(f"{R}/texturas/mat/{c}_m.jpg")]; print("faltan texturas:", falta)

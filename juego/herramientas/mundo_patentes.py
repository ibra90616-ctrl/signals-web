#!/usr/bin/env python3
"""Formatos de las patentes de autos de cada pais (y de cada estado, provincia o ciudad donde cambian) y las letras que Barlow no tiene.
Uso: python3 herramientas/mundo_patentes.py <carpeta con geonamescache-*.whl> <carpeta usr/share/fonts con las Noto>
Salida: datos/mundo/patentes.json y datos/fuentes/patentes.ttf (letras chinas, japonesas, coreanas, tailandesas y arabigas de Noto Sans, SIL OFL).
Los formatos son los de uso comun; los numeros los sortea el juego. Campos: t tamano; f fondo (varios: degrade de arriba a abajo; franjas: sin degrade); k tinta; s letras y numeros (# cifra, ^ del 1 al 9, @ letra,
* hexadecimal, ~ letra de al2, {c} codigo del lugar, {n} su nombre, {N} en mayusculas); s2 otro formato que lleva una parte; cab y pie: lo escrito arriba y abajo, con kc y kp su color; sup: franja de arriba (Mercosur);
ue: banda azul de la izquierda con las estrellas (estre) y la sigla; der: banda de la derecha; clases: lo que cambia en taxi, bus, carga, moto y oficial; atras: lo que cambia en la de atras; isla: no llegan autos de otros paises."""
import glob, json, math, os, sys, zipfile
import numpy as np
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# tamano: ancho, alto, malla (0 corta, 1 mediana, 2 larga), y del medio de las letras, su alto, ancho maximo, alto de lo de arriba y de lo de abajo (todo sobre el alto o el ancho de la chapa)
TAM = dict(us=(305, 152, 0, .465, .47, .90, .115, .085), eu=(520, 112, 2, .50, .69, .93, .1, .1), ms=(400, 130, 1, .385, .53, .90, .1, .1), cn=(440, 140, 1, .50, .66, .92, .1, .1), jp=(330, 165, 0, .34, .50, .9, .24, .1), au=(372, 134, 1, .56, .60, .92, .1, .11), tw=(380, 160, 1, .50, .60, .92, .1, .1), th=(340, 150, 0, .64, .46, .90, .1, .22), gb=(520, 111, 2, .50, .71, .95, .1, .1), mx=(300, 150, 0, .47, .44, .90, .13, .10))
def E(ue, s, estre=True, **k): return dict(t='eu', ue=ue, s=s, **(dict(estre=True) if estre else {}), **k)
def U(cab, s, f='f6f6f2', k='17181a', **o): return dict(t=o.pop('t', 'us'), cab=cab, s=s, f=f.split(','), k=k, **o)
P = {}
# ---------- America
P['SV'] = U('EL SALVADOR', 'P###-###', 'a9cbea,fbfbf8,fbfbf8,a9cbea'[:20], '141518', s2='P***-***', pie='CENTRO AMÉRICA', kc='1c3f86', kp='1c3f86', clases=dict(taxi=dict(s='A###-###', s2='A###-###'), bus=dict(s='AB##-###', s2='MB##-###'), carga=dict(s='C###-###', s2='C###-###'), moto=dict(s='M###-###', s2='M###-###'), oficial=dict(s='N##-###', s2='N##-###')))
P['GT'] = dict(t='ms', y=.46, a=.47, ac=.1, ap=.095, f=['f8f8f6'], s='P-###@@@', sup='GUATEMALA', ks='1d5fae', pie='CENTRO AMÉRICA', alf='BCDFGHJKLMNPQRSTVWXYZ', clases=dict(taxi=dict(s='A-###@@@'), bus=dict(s='C-###@@@'), carga=dict(s='C-###@@@'), moto=dict(s='M-###@@@'), oficial=dict(s='O-###@@@')))
P['HN'] = U('HONDURAS', 'H@@ ####', 'ffffff,d6e7f5,ffffff', '17181a', pie='CENTROAMÉRICA', kc='1c5aa6', kp='1c5aa6', clases=dict(taxi=dict(s='T@@ ####'), bus=dict(s='A@@ ####')))
P['NI'] = U('NICARAGUA', '{c} ### ###', 'ffffff,cfe1f3,ffffff', '17181a', pie='CENTROAMÉRICA', kc='1c3f86', kp='1c3f86', anc=[(12.13, -86.25, 'M'), (12.43, -86.88, 'LE'), (11.93, -85.96, 'GR'), (11.97, -86.09, 'MY'), (12.63, -87.13, 'CH'), (13.09, -86.36, 'ES'), (12.93, -85.92, 'MT')])
P['CR'] = U('COSTA RICA', '@@@-###', 'fbfbf8', '1b3d8f', pie='CENTRO AMÉRICA', alf='BCDFGHJKLMNPQRSTVWXYZ', clases=dict(taxi=dict(s='TSJ-####', k='b3202c'), bus=dict(s='SJB #####'), carga=dict(s='CL ######'), oficial=dict(s='###-###')))
P['PA'] = U('PANAMÁ', '@@####', 'ffffff,dfeaf6', '1b2a55', kc='b3202c'); P['BZ'] = U('BELIZE', 'C-#####', 'f6f6f2', '1b7a45', kc='1b7a45')
P['MX'] = dict(U('{N}', '@@@-###-@', 'ffffff,eef0ee', '17181a', pie='MÉXICO', kc='7a1f2b', kp='1d6b3a'), t='mx', anc='MX', clases=dict(taxi=dict(s='A-###-@@@'), carga=dict(s='@@-####-@')))
P['CO'] = U('', '@@@·###', 'f5c21b', '17181a', pie='{n}', anc=[(4.71, -74.07, 'BOGOTÁ D.C.'), (6.25, -75.57, 'MEDELLÍN'), (3.45, -76.53, 'CALI'), (10.97, -74.79, 'BARRANQUILLA'), (10.39, -75.50, 'CARTAGENA'), (7.12, -73.12, 'BUCARAMANGA'), (4.81, -75.70, 'PEREIRA'), (11.24, -74.20, 'SANTA MARTA'), (7.89, -72.50, 'CÚCUTA'), (5.07, -75.51, 'MANIZALES'), (4.44, -75.23, 'IBAGUÉ'), (2.93, -75.28, 'NEIVA'), (4.15, -73.63, 'VILLAVICENCIO'), (1.21, -77.28, 'PASTO')], clases={k: dict(f=['f6f6f2']) for k in ('taxi', 'bus', 'carga')})
P['VE'] = U('VENEZUELA', '@@###@@', 'f8f8f4', '17181a', pie='{n}', kc='1b3d8f', kp='1b3d8f', anc=[(10.49, -66.90, 'DISTRITO CAPITAL'), (10.35, -67.04, 'MIRANDA'), (10.65, -71.63, 'ZULIA'), (10.17, -68.0, 'CARABOBO'), (10.07, -69.33, 'LARA'), (10.25, -67.59, 'ARAGUA'), (8.30, -62.72, 'BOLÍVAR'), (10.13, -64.69, 'ANZOÁTEGUI'), (7.77, -72.22, 'TÁCHIRA'), (8.59, -71.15, 'MÉRIDA'), (10.96, -63.87, 'NUEVA ESPARTA')])
P['EC'] = U('ECUADOR', '{c}@@-####', 'f8f8f4', '17181a', anc=[(-.19, -78.49, 'P'), (-2.19, -79.89, 'G'), (-2.9, -79.0, 'A'), (-1.02, -80.45, 'M'), (-1.25, -78.62, 'T'), (-3.26, -79.96, 'O'), (-3.99, -79.2, 'L'), (.35, -78.12, 'I'), (-.94, -78.61, 'X')])
P['PE'] = U('PERÚ', '@#@-###', 'f8f8f4', '17181a', kc='b3202c'); P['BO'] = U('BOLIVIA', '####-@@@', 'f8f8f4', '1b3d8f'); P['CL'] = dict(t='tw', f=['f8f8f6'], k='17181a', s='@@·@@·##', pie='CHILE', alf='BCDFGHJKLPRSTVWXYZ', y=.56, a=.56)
for c, n, s in (('AR', 'REPÚBLICA ARGENTINA', '@@ ### @@'), ('BR', 'BRASIL', '@@@#@##'), ('UY', 'URUGUAY', '@@@ ####'), ('PY', 'PARAGUAY', '@@@@ ###')): P[c] = dict(t='ms', f=['f8f8f6'], sup=n, s=s)
P['BR']['clases'] = {k: dict(k='b3202c') for k in ('taxi', 'bus', 'carga')}
P['CU'] = dict(E('CUBA', 'P### ###', False), kue='2a5caa'); P['DO'] = U('REPÚBLICA DOMINICANA', 'A######', 'fbfbf8,dbe8f5', '17181a', kc='1b3d8f', isla=1); P['HT'] = U('HAÏTI', '@@-#####', 'f8f8f4', '1b3d8f', isla=1); P['JM'] = U('JAMAICA', '#### @@', 'f8f8f4', '1b3d8f', isla=1); P['PR'] = U('PUERTO RICO', '@@@·###', 'cfe3f4,ffffff', '1b2a55', pie='Isla del Encanto', isla=1); P['TT'] = U('', 'P@@ ####', '17181a', 'f4f4f0', isla=1); P['CU']['isla'] = 1
EEUU = """AL|Alabama|cfe3f2,f6f3dc,9fc7e0|1b2a4a||Heart of Dixie|##@@###
AK|ALASKA|f3bd1c|1e3f8a||The Last Frontier|@@@ ###
AZ|ARIZONA|8c7fb8,ecc9a0,f6f0e2|2b2f63||Grand Canyon State|@@@#@#
AR|Arkansas|ffffff,dfe9f1|1b2a55|b3202c|The Natural State|@@@ ##@
CA|California|fbfbf8|1c3a80|b3202c||#@@@###
CO|COLORADO|1c6b45,f4f6f2,f4f6f2|14573a|ffffff||@@@-@##
CT|CONNECTICUT|7fabd8,ffffff|1b2a55||Constitution State|@@·#####
DE|DELAWARE|10295c|e8c35a||THE FIRST STATE|######
DC|WASHINGTON, DC|fbfbf8|1b3f8f|b3202c||@@ ####
FL|FLORIDA|ffffff,eaf3df|1d6b3a||SUNSHINE STATE|@@@ @##
GA|GEORGIA|ffffff,f8dcc0|1b2a55|||@@@####
HI|HAWAII|fbfbf8,f3d9e2|17181a||ALOHA STATE|@@@ ###
ID|IDAHO|d1493f,ffffff,5a83bf|1b2a55|ffffff|FAMOUS POTATOES|#@ @####
IL|Illinois|d3e4f2,ffffff|b3202c|1b3f8f|Land of Lincoln|@@ #####
IN|INDIANA|ffffff,d5dff0|1b2a55|||###@@@
IA|IOWA|cfe0ec,fbfbf8|1b2a55|||@@@ ###
KS|KANSAS|d3e3f0,ffffff|1b2a55|||####@@@
KY|KENTUCKY|e3edf5|1b3f8f|||@#@###
LA|LOUISIANA|fbfbf8|1b2a55||SPORTSMAN'S PARADISE|### @@@
ME|MAINE|f3f0e0|17181a|1d5b3a|VACATIONLAND|### @@
MD|MARYLAND|fbfbf8|17181a|||#@@####
MA|Massachusetts|fbfbf8|b3202c|1b3f8f|The Spirit of America|#@@ @##
MI|MICHIGAN|fbfbf8|1b3f8f||GREAT LAKES STATE|@@@ ####
MN|Minnesota|cfe3ef,ffffff,d8e8d2|1b2a55|1b5a8f|10,000 lakes|@@@-###
MS|MISSISSIPPI|f6f0dc|1b2a55|||@@@ ####
MO|MISSOURI|ffffff,dfe8f3|1b2a55||SHOW-ME STATE|@@# @#@
MT|MONTANA|2f5fa5|f4f6f8||TREASURE STATE|#-#####@
NE|NEBRASKA|eaeff3|17181a|||@@@ ###
NV|NEVADA|a5c9e2,f3e6c8|1b2a55||The Silver State|##@·###
NH|NEW HAMPSHIRE|d5e6d6,ffffff|1d5b3a||LIVE FREE OR DIE|### ####
NJ|NEW JERSEY|f2d860,fdfbf0|17181a||Garden State|@##-@@@
NM|NEW MEXICO|1a9c9c|f7d23a||Land of Enchantment|@@@·###
NY|NEW YORK|fbfcfd,e3ebf5|1c3f7f||EXCELSIOR|@@@-####
NC|NORTH CAROLINA|ffffff,dfeaf5|1b3f8f|b3202c|First in Flight|@@@-####
ND|NORTH DAKOTA|a5c9e2,f2e2bf|17181a|||### @@@
OH|OHIO|bcdcf0,f8f2dc|1b2a55|||@@@ ####
OK|OKLAHOMA|ffffff,d7e6f2|1b2a55|b3202c||@@@-###
OR|Oregon|cdd9ea,ffffff|1b2a55|||### @@@
PA|PENNSYLVANIA|1f4f95,ffffff,ffffff,f1c72e|1b2a55|ffffff||@@@-####
RI|RHODE ISLAND|ffffff,bfdcec|1b2a55||Ocean State|#@@ ###
SC|SOUTH CAROLINA|fbfbf8|1b2a55|||@@@ ###
SD|SOUTH DAKOTA|e5edf4|1b2a55|||#@@ ###
TN|TENNESSEE|1b3a66|f4f6f8||The Volunteer State|@@@ ####
TX|TEXAS|fbfbf8|17181a||The Lone Star State|@@@-####
UT|UTAH|dfeaf3,f3dcc4|1b2a55|||@## #@@
VT|VERMONT|1d5b3a|f4f6f2||Green Mountain State|@@@ ###
VA|VIRGINIA|fbfbf8|1b3f8f|||@@@-####
WA|WASHINGTON|ffffff,c3d8ea|1b2a55|b3202c|EVERGREEN STATE|@@@####
WV|WEST VIRGINIA|1b3f8f,ffffff,f3c63c|1b3f8f|ffffff||#@@ ###
WI|WISCONSIN|fbfbf8|17181a|b3202c|America's Dairyland|@@@-####
WY|WYOMING|bfd8ea,ecd6b4|5a2d14|||##-#####"""
def estados(t):
    z = {}
    for l in t.split('\n'): c, n, f, k, kc, pie, s = l.split('|'); z[c] = dict(n=n, f=f.split(','), k=k, s=s, **(dict(kc=kc) if kc else {}), **(dict(pie=pie) if pie else {}))
    return z
P['US'] = dict(t='us', cab='{n}', s='@@@ ####', anc='US', z=estados(EEUU)); P['US']['z']['NY']['clases'] = dict(taxi=dict(s='#@##@'))
P['CA'] = dict(t='us', cab='{n}', s='@@@ ###', anc='CA', z=estados("""ON|ONTARIO|fbfbf8|1c3f8f||YOURS TO DISCOVER|@@@@·###
QC|Québec|fbfbf8|1c3f8f||Je me souviens|@## @@@
BC|BRITISH COLUMBIA|fbfbf8|1c3f8f|||@@# ##@
AB|ALBERTA|fbfbf8|b3202c|||@@@-####
MB|MANITOBA|dfecf4,ffffff|1b2a55|||@@@ ###
SK|SASKATCHEWAN|fbfbf8|1d6b3a|||### @@@
NS|NOVA SCOTIA|ffffff,cfe0ee|1c3f8f|||@@@ ###
NB|NEW NOUVEAU BRUNSWICK|fbfbf8|b3202c|||@@@ ###
NL|NEWFOUNDLAND & LABRADOR|fbfbf8|1c3f8f|||@@@ ###
PE|PRINCE EDWARD ISLAND|ffffff,d9e8f3|1b2a55|||## ###
YT|YUKON|f0e2bd,ffffff|1b2a55|||@@@##
NT|NORTHWEST TERRITORIES|e6f0f6|1b2a55|||######
NU|NUNAVUT|cfe3f2,ffffff|1b2a55|||### ###"""))
# ---------- Europa
P['ES'] = E('E', '#### @@@', alf='BCDFGHJKLMNPRSTVWXYZ', clases=dict(taxi=dict(atr=1))); P['PT'] = E('P', '@@·##·@@'); P['FR'] = E('F', '@@-###-@@', der='{c}', anc='FR'); P['IT'] = E('I', '@@ ###@@', der='{c}', anc=[(41.9, 12.5, 'RM'), (45.46, 9.19, 'MI'), (40.85, 14.27, 'NA'), (45.07, 7.69, 'TO'), (38.12, 13.36, 'PA'), (44.41, 8.93, 'GE'), (44.49, 11.34, 'BO'), (43.77, 11.25, 'FI'), (41.12, 16.87, 'BA'), (37.5, 15.09, 'CT'), (45.44, 12.33, 'VE'), (45.44, 10.99, 'VR'), (38.19, 15.55, 'ME'), (45.41, 11.88, 'PD'), (45.65, 13.78, 'TS'), (43.11, 12.39, 'PG'), (39.22, 9.12, 'CA'), (40.68, 14.76, 'SA'), (43.62, 13.52, 'AN')])
P['DE'] = E('D', '{c} @@ ####', s2='{c} @ ####', borde='17181a', anc='DE'); P['AT'] = E('A', '{c} #####@', s2='{c} ###@@', anc=[(48.21, 16.37, 'W'), (47.07, 15.44, 'G'), (48.31, 14.29, 'L'), (47.8, 13.05, 'S'), (47.27, 11.39, 'I'), (46.62, 14.31, 'K'), (48.2, 15.62, 'P'), (47.5, 9.75, 'B'), (47.85, 16.52, 'E')], borde='b3202c'); P['BE'] = E('B', '#-@@@-###', k='9c1b1f', borde='9c1b1f'); P['NL'] = E('NL', '@@-###-@', f=['f3bf12'], borde='17181a', alf='BDFGHJKLNPRSTVXZ'); P['LU'] = E('L', '@@####', f=['f3bf12']); P['DK'] = E('DK', '@@ ## ###', borde='b3202c')
P['SE'] = E('S', '@@@ ###', s2='@@@ ##@'); P['FI'] = E('FIN', '@@@-###'); P['PL'] = E('PL', '{c} #####', s2='{c} ####@', anc=[(52.23, 21.01, 'WA'), (50.06, 19.94, 'KR'), (51.76, 19.46, 'EL'), (51.11, 17.03, 'DW'), (52.41, 16.93, 'PO'), (54.35, 18.65, 'GD'), (54.52, 18.53, 'GA'), (53.43, 14.55, 'ZS'), (53.12, 18.01, 'CB'), (51.25, 22.57, 'LU'), (50.26, 19.02, 'SK'), (53.13, 23.16, 'BI'), (50.04, 22.0, 'RZ'), (50.67, 17.93, 'OP'), (50.87, 20.63, 'TK'), (53.78, 20.48, 'NO')])
P['CZ'] = E('CZ', '#{c}# ####', anc=[(50.08, 14.43, 'A'), (49.2, 16.61, 'B'), (49.83, 18.28, 'T'), (49.75, 13.38, 'P'), (50.77, 15.06, 'L'), (48.97, 14.47, 'C'), (49.59, 17.25, 'M'), (50.21, 15.83, 'H'), (50.66, 14.03, 'U')]); P['SK'] = E('SK', '@@ ###@@'); P['HU'] = E('H', '@@@@-###'); P['SI'] = E('SLO', '{c} @@-###', borde='1d8a4a', anc=[(46.06, 14.51, 'LJ'), (46.56, 15.65, 'MB'), (46.23, 15.26, 'CE'), (45.55, 13.73, 'KP'), (46.24, 14.36, 'KR')]); P['HR'] = E('HR', '{c} ####-@@', anc=[(45.81, 15.98, 'ZG'), (43.51, 16.44, 'ST'), (45.33, 14.44, 'RI'), (45.55, 18.7, 'OS'), (44.12, 15.23, 'ZD'), (44.87, 13.85, 'PU'), (42.65, 18.09, 'DU')])
P['RO'] = E('RO', '{c} ## @@@', anc=[(44.43, 26.1, 'B'), (46.77, 23.6, 'CJ'), (45.75, 21.23, 'TM'), (47.16, 27.59, 'IS'), (44.17, 28.63, 'CT'), (45.65, 25.6, 'BV'), (45.8, 24.15, 'SB'), (44.32, 23.8, 'DJ'), (45.44, 28.05, 'GL'), (47.07, 21.92, 'BH'), (44.94, 26.02, 'PH')]); P['BG'] = E('BG', '{c} #### @@', alf='ABEKMHOPCTYX', anc=[(42.7, 23.32, 'CB'), (42.14, 24.75, 'PB'), (43.21, 27.91, 'B'), (42.5, 27.47, 'A'), (43.85, 25.95, 'P'), (42.43, 25.63, 'CT'), (43.41, 24.62, 'EH')])
P['GR'] = E('GR', '@@@-####', alf='ABEZHIKMNOPTYX', clases=dict(taxi=dict(f=['f3bf12']))); P['CY'] = E('CY', '@@@ ###'); P['MT'] = E('M', '@@@ ###'); P['IE'] = E('IRL', '2#1-{c}-####', s2='2#2-{c}-#####', anc=[(53.35, -6.26, 'D'), (51.9, -8.47, 'C'), (52.66, -8.63, 'L'), (53.27, -9.05, 'G'), (52.26, -7.11, 'W'), (53.0, -6.1, 'WW'), (53.2, -6.8, 'KE')]); P['EE'] = E('EST', '### @@@'); P['LV'] = E('LV', '@@-####'); P['LT'] = E('LT', '@@@ ###')
P['GB'] = dict(t='gb', s='{c}@## @@@', f=['f8f8f6'], alf='ABCDEFGHJKLMNOPRSTUVWXYZ', atras=dict(f=['f3bf12']), isla=1, anc=[(51.5, -.12, 'L'), (52.48, -1.9, 'B'), (53.48, -2.24, 'M'), (55.95, -3.19, 'S'), (55.86, -4.25, 'S'), (57.15, -2.1, 'S'), (51.48, -3.18, 'C'), (53.8, -1.55, 'Y'), (54.97, -1.61, 'N'), (52.2, .12, 'E'), (52.95, -1.15, 'F'), (51.27, .52, 'G'), (50.91, -1.4, 'H'), (51.88, -.42, 'K'), (51.75, -1.26, 'O'), (53.41, -2.98, 'D'), (53.76, -2.7, 'P'), (51.45, -.97, 'R'), (52.19, -2.22, 'V'), (51.45, -2.59, 'W'), (50.72, -3.53, 'W'), (52.63, 1.3, 'A')])
P['CH'] = dict(U('', '{c}·######', 'f8f8f6', '17181a'), anc='CH', y=.5, a=.42); P['LI'] = U('', 'FL·#####', '17181a', 'f4f4f0', y=.5, a=.42); P['NO'] = dict(E('N', '@@ #####', False), kue='1b3f8f'); P['IS'] = E('IS', '@@ @##', False, k='1b3f8f', isla=1)
P['RS'] = E('SRB', '{c} ###-@@', False, anc=[(44.79, 20.45, 'BG'), (45.26, 19.83, 'NS'), (43.32, 21.9, 'NI'), (44.01, 20.91, 'KG'), (46.1, 19.67, 'SU')]); P['BA'] = E('BIH', '@##-@-###', False, alf='AEJKMOT'); P['ME'] = E('MNE', '{c} @@###', False, anc=[(42.43, 19.26, 'PG'), (42.29, 18.84, 'BD'), (42.78, 18.95, 'NK')]); P['MK'] = E('MK', '{c} ####-@@', False, anc=[(42.0, 21.43, 'SK'), (41.03, 21.33, 'BT'), (41.12, 20.8, 'OH')]); P['AL'] = E('AL', '@@ ###@@', False); P['MD'] = E('MD', '@@@ ###', False)
P['UA'] = E('UA', '{c} #### @@', False, alf='ABEKMHOPCTX', kue='1f5fbf', anc=[(50.45, 30.52, 'KA'), (49.84, 24.03, 'BC'), (46.48, 30.72, 'BH'), (49.99, 36.23, 'AX'), (48.46, 35.05, 'AE'), (47.84, 35.14, 'AP'), (49.23, 28.47, 'AB'), (50.75, 25.33, 'AC')]); P['BY'] = E('BY', '#### @@-7', False, alf='ABEKMHOPCTX', kue='1d8a4a')
P['RU'] = dict(t='eu', s='@ ### @@', alf='ABEKMHOPCTYX', der='{c}', kue='ffffff', borde='17181a', anc=[(55.75, 37.62, '77'), (59.93, 30.34, '78'), (55.03, 82.92, '54'), (56.84, 60.6, '96'), (55.79, 49.11, '116'), (56.33, 44.0, '152'), (55.16, 61.4, '174'), (53.2, 50.15, '163'), (54.99, 73.37, '55'), (47.24, 39.71, '161'), (54.74, 55.97, '102'), (56.01, 92.87, '124'), (51.67, 39.18, '136'), (58.01, 56.25, '159'), (48.71, 44.51, '134'), (45.04, 38.98, '123'), (43.12, 131.9, '125'), (52.29, 104.3, '138'), (54.71, 20.51, '39'), (68.97, 33.07, '51')], clases={k: dict(f=['f3bf12']) for k in ('taxi', 'bus')})
P['TR'] = E('TR', '{c} @@@ ###', False, s2='{c} @@ ####', anc=[(41.01, 28.98, '34'), (39.93, 32.86, '06'), (38.42, 27.14, '35'), (40.19, 29.06, '16'), (36.9, 30.7, '07'), (37.0, 35.32, '01'), (37.87, 32.48, '42'), (37.06, 37.38, '27'), (37.16, 38.79, '63'), (36.81, 34.64, '33'), (37.91, 40.23, '21'), (38.73, 35.48, '38'), (41.29, 36.33, '55'), (41.0, 39.72, '61'), (39.9, 41.27, '25'), (37.22, 28.36, '48'), (37.78, 29.09, '20'), (39.78, 30.52, '26'), (40.77, 29.94, '41'), (39.65, 27.88, '10'), (38.49, 43.38, '65')], alf='ABCDEFGHKLMNPRSTUVYZ'); P['GE'] = E('GE', '@@-###-@@', False); P['AM'] = E('AM', '## @@ ###', False); P['AZ'] = E('AZ', '10-@@-###', False); P['KZ'] = E('KZ', '### @@@ 02', False, kue='1f9fc0'); P['UZ'] = E('UZ', '01 @###@@', False)
# ---------- Asia
P['JP'] = dict(t='jp', jp=1, cab='{n} 3##', s='##-##', al2='さすせそたちつてとなにぬねのはひふほまみむめもやゆよらりるろ', f=['f4f6f2'], k='1c6b42', isla=1, anc='JP', clases=dict(taxi=dict(f=['1c6b42'], k='f4f6f2', cab='{n} 5##', al2='あいうえかきくけこを'), bus=dict(f=['1c6b42'], k='f4f6f2', cab='{n} 2##', al2='あいうえかきくけこを'), carga=dict(cab='{n} 1##')))
P['CN'] = dict(t='cn', s='{c}@·#####', s2='{c}@·#@###', f=['1550a8'], k='f6f8fa', borde='f6f8fa', alf='ABCDEFGHJKLMNP', anc='CN', clases=dict(bus=dict(f=['f3bf12'], k='17181a', borde='17181a'), carga=dict(f=['f3bf12'], k='17181a', borde='17181a')))
P['KR'] = E('KOR', '1##~ ####', False, al2='가나다라마거너더러머버서어저고노도로모보소오조구누두루무부수우주', kue='1b4f9c', isla=1, clases=dict(taxi=dict(f=['f3bf12'], al2='바사아자'), bus=dict(f=['f3bf12'], al2='바사아자'))); P['KP'] = dict(t='eu', s='##·###', f=['f8f8f4'], isla=1); P['TW'] = dict(t='tw', s='@@@-####', f=['f8f8f6'], isla=1, clases=dict(taxi=dict(k='b3202c')))
P['HK'] = dict(t='gb', s='@@ ####', f=['f8f8f6'], atras=dict(f=['f3bf12']), isla=1); P['MO'] = dict(t='gb', s='M@·##·##', f=['17181a'], k='f4f4f0', isla=1); P['IN'] = E('IND', '{c} ##@@####', False, anc='IN', clases={k: dict(f=['f3bf12']) for k in ('taxi', 'bus', 'carga')}); P['PK'] = U('{n}', '@@@-####', 'f8f8f4', '17181a', anc=[(31.55, 74.34, 'PUNJAB'), (24.86, 67.01, 'SINDH'), (33.69, 73.05, 'ICT-ISLAMABAD'), (34.01, 71.58, 'KHYBER PAKHTUNKHWA'), (30.18, 67.0, 'BALOCHISTAN'), (31.42, 73.08, 'PUNJAB'), (30.2, 71.47, 'PUNJAB'), (25.39, 68.37, 'SINDH')], kc='1d6b3a')
P['LK'] = dict(t='gb', s='WP C@@-####', f=['f8f8f6'], atras=dict(f=['f3bf12']), isla=1); P['NP'] = U('', '~ # ~ ####', 'b3202c', 'f4f4f0', al2='बक', dig='०१२३४५६७८९', y=.5); P['TH'] = dict(t='th', s='#~~ ####', pie='{n}', f=['f8f8f6'], al2='กขคฆงจฉชฌญฎฐธนพภวศษสฬอฮ', anc=[(13.75, 100.5, 'กรุงเทพมหานคร'), (18.79, 98.98, 'เชียงใหม่'), (7.88, 98.39, 'ภูเก็ต'), (13.36, 100.98, 'ชลบุรี'), (14.97, 102.1, 'นครราชสีมา'), (16.43, 102.83, 'ขอนแก่น'), (7.19, 100.6, 'สงขลา'), (17.41, 102.79, 'อุดรธานี')], clases=dict(taxi=dict(f=['f3bf12'])))
P['MY'] = dict(t='gb', s='{c}@@ ####', f=['141518'], k='f4f4f0', anc=[(3.14, 101.69, 'W'), (3.07, 101.52, 'B'), (1.49, 103.74, 'J'), (5.41, 100.33, 'P'), (4.6, 101.08, 'A'), (2.19, 102.25, 'M'), (5.98, 116.07, 'S'), (1.55, 110.36, 'Q')]); P['SG'] = dict(t='gb', s='S@@####@', f=['141518'], k='f4f4f0'); P['ID'] = dict(t='au', s='{c} #### @@', s2='{c} #### @@@', f=['f8f8f6'], pie='0#·2#', isla=1, anc=[(-6.2, 106.85, 'B'), (-6.91, 107.61, 'D'), (-7.25, 112.75, 'L'), (-8.65, 115.22, 'DK'), (-7.8, 110.37, 'AB'), (-6.97, 110.42, 'H'), (3.59, 98.67, 'BK'), (-5.14, 119.42, 'DD'), (-7.98, 112.63, 'N'), (-2.98, 104.76, 'BG'), (-.95, 100.35, 'BA'), (-1.27, 116.83, 'KT')])
P['PH'] = U('', '@@@ ####', 'f8f8f6', '17181a', pie='PILIPINAS', kp='1d6b3a', isla=1); P['VN'] = dict(t='gb', s='{c}@-###.##', f=['f8f8f6'], alf='ABCDEFGHK', anc=[(21.03, 105.85, '30'), (10.78, 106.7, '51'), (16.06, 108.22, '43'), (20.84, 106.68, '15'), (10.03, 105.78, '65'), (12.24, 109.19, '79'), (16.46, 107.59, '75')], clases=dict(taxi=dict(f=['f3bf12']))); P['KH'] = dict(U('', '#@@-####', 'f8f8f6', '1b3f8f'), t='ms', y=.60, a=.54, ap=.15, pie='{n}', anc=[(11.56, 104.92, 'PHNOM PENH'), (13.36, 103.86, 'SIEM REAP'), (10.61, 103.52, 'PREAH SIHANOUK'), (13.1, 103.2, 'BATTAMBANG')]); P['LA'] = dict(t='ms', s='~~ ####', f=['f3bf12'], al2='ABKL'); P['MM'] = dict(t='ms', cab='YGN', s='#@-####', f=['141518'], k='f4f4f0')
P['IL'] = E('IL', '###-##-###', False, f=['f3bf12'], isla=1); P['SA'] = dict(t='us', ar=1, s='#### @@@', alf='ABJDRSXTEGKLZNHUV', f=['f8f8f6']); P['AE'] = dict(t='gb', s='{n}  @ #####', f=['f8f8f6'], anc=[(25.2, 55.27, 'DUBAI'), (24.45, 54.38, 'A.D.'), (25.35, 55.4, 'SHJ'), (25.4, 55.48, 'AJMAN'), (25.79, 55.95, 'RAK')]); P['QA'] = E('QATAR', '######', False, kue='7a1f3b'); P['KW'] = dict(U('KUWAIT', '##·#####', 'f8f8f6'), y=.45); P['BH'] = dict(t='gb', s='######', f=['f8f8f6'], k='17181a', isla=1); P['OM'] = dict(t='gb', s='##### @@', f=['f3bf12']); P['JO'] = dict(t='gb', s='##-#####', f=['f8f8f6']); P['LB'] = E('LB', '@ ######', False, alf='BGMNOSTZ')
P['IR'] = E('I.R.', '## ~ ### - ##', False, al2='بجدسصطقلمنوهی', dig='۰۱۲۳۴۵۶۷۸۹', kue='1b3f8f'); P['IQ'] = dict(t='gb', s='## @ #####', f=['f8f8f6']); P['EG'] = dict(t='ms', y=.45, a=.42, sup='EGYPT', s='#### ~ ~ ~', al2='ابجدرسصطعفقلمنهوى', dig='٠١٢٣٤٥٦٧٨٩', f=['f8f8f6'], ks='2a86c8', clases=dict(taxi=dict(ks='e0761e'), bus=dict(ks='7f8a92'), carga=dict(ks='b3202c')))
# ---------- Africa y Oceania
P['MA'] = dict(t='gb', s='##### - ~ - {c}', al2='ابدهوطي', f=['f8f8f6'], anc=[(33.57, -7.59, '6'), (34.02, -6.84, '1'), (31.63, -8.0, '26'), (34.03, -5.0, '15'), (35.76, -5.83, '40'), (30.43, -9.6, '33'), (34.68, -1.91, '48'), (33.89, -5.55, '17')]); P['DZ'] = dict(t='gb', s='##### 12# {c}', f=['f8f8f6'], atras=dict(f=['f3bf12']), anc=[(36.75, 3.06, '16'), (35.7, -.63, '31'), (36.37, 6.61, '25'), (36.9, 7.77, '23'), (36.19, 5.41, '19'), (34.88, -1.31, '13'), (36.47, 2.83, '09')]); P['TN'] = dict(t='gb', s='2## \ufeb2\ufee7\ufeee\ufe97 ####', f=['141518'], k='f4f4f0')
P['ZA'] = dict(t='gb', s='@@ ##@@ {c}', f=['f8f8f6'], k='1b3f6b', alf='BCDFGHJKLMNPRSTVWXYZ', anc=[(-26.2, 28.05, 'GP'), (-25.75, 28.19, 'GP'), (-29.86, 31.02, 'ZN'), (-33.92, 18.42, 'CA'), (-33.96, 25.6, 'EC'), (-32.98, 27.87, 'EC'), (-29.12, 26.21, 'FS'), (-25.47, 30.97, 'MP'), (-23.9, 29.45, 'L'), (-25.85, 25.64, 'NW'), (-28.74, 24.76, 'NC')], z=dict(CA=dict(s='CA ###-###', n='CA'))); P['NG'] = U('{n}', '@@@-###@@', 'f8f8f6', '1b3f8f', pie='FEDERAL REPUBLIC OF NIGERIA', kc='1d6b3a', anc=[(6.52, 3.38, 'LAGOS'), (9.06, 7.49, 'ABUJA'), (12.0, 8.52, 'KANO'), (4.82, 7.05, 'RIVERS'), (7.38, 3.95, 'OYO'), (6.34, 5.62, 'EDO'), (6.45, 7.5, 'ENUGU'), (10.52, 7.44, 'KADUNA')]); P['KE'] = dict(t='gb', s='K@@ ###@', f=['f8f8f6'], atras=dict(f=['f3bf12'])); P['GH'] = dict(t='gb', s='GR ####-2#', f=['f8f8f6'], atras=dict(f=['f3bf12'])); P['TZ'] = dict(t='gb', s='T ### @@@', f=['f8f8f6'], atras=dict(f=['f3bf12'])); P['UG'] = dict(t='gb', s='U@@ ###@', f=['f8f8f6'], atras=dict(f=['f3bf12'])); P['MZ'] = dict(t='gb', s='@@@ ### MC', f=['f8f8f6']); P['AO'] = dict(t='gb', s='LD-##-##-@@', f=['f8f8f6']); P['CI'] = dict(t='gb', s='####@@ 01', f=['f8f8f6'], k='1b3f8f'); P['SN'] = dict(t='gb', s='DK-####-@@', f=['1550a8'], k='f6f8fa'); P['ZW'] = dict(t='gb', s='@@@ ####', f=['f3bf12']); P['ET'] = dict(t='ms', cab='ETHIOPIA', s='2 ######', f=['f8f8f6'], k='1b3f8f'); P['MG'] = dict(t='gb', s='#### T@@', f=['17181a'], k='f4f4f0', isla=1)
P['AU'] = dict(t='au', pie='{n}', s='@@@ ###', anc='AU', isla=1, z=estados("""NSW|NEW SOUTH WALES|f3bf12|17181a|||@@ ## @@
VIC|VICTORIA|f8f8f6|1b3f8f|||1@@ #@@
QLD|QUEENSLAND|f8f8f6|7a1f2b|||###·@@#
WA|WESTERN AUSTRALIA|cfe1f0,ffffff|1b2a55|||1@@@·###
SA|SOUTH AUSTRALIA|f8f8f6|17181a|||S### @@@
TAS|TASMANIA|f8f8f6|1b3f8f|||@ ## @@
ACT|CANBERRA ACT|f8f8f6|1b3f8f|||Y@@·##@
NT|NORTHERN TERRITORY|f8f8f6|b0521c|||C@ ## @@""")); P['NZ'] = dict(t='au', s='@@@###', y=.5, a=.62, f=['f8f8f6'], isla=1)
BASE = dict(t='us', cab='{N}', s='@@@ ####', f=['f7f7f3'], k='17181a')
ESTILOS = {'2': dict(E('', '@@ ### @@', False), cab=''), '3': dict(E('', '@@ ### @@', False), cab=''), '11': dict(E('', '@ ### @@', False), cab=''), '12': dict(t='gb', cab='', s='@@## @@@'), '5': dict(t='gb', cab='', s='@@ #### @'), '4': dict(t='gb', cab='', s='## #####'), '9': dict(t='ms', s='@@ ####'), '10': dict(t='au', cab='', pie='{N}', s='@@ ####')}
# ---------- Que estado o provincia es cada lugar: las ciudades que hacen falta para que "la mas cercana" acierte
ADM = dict(US=None, CA={'01': 'AB', '02': 'BC', '03': 'MB', '04': 'NB', '05': 'NL', '07': 'NS', '08': 'ON', '09': 'PE', '10': 'QC', '11': 'SK', '12': 'YT', '13': 'NT', '14': 'NU'}, AU={'01': 'ACT', '02': 'NSW', '03': 'NT', '04': 'QLD', '05': 'SA', '06': 'TAS', '07': 'VIC', '08': 'WA'}, CH=None,
    MX={f'{i + 1:02d}': n for i, n in enumerate('AGUASCALIENTES,BAJA CALIFORNIA,BAJA CALIFORNIA SUR,CAMPECHE,CHIAPAS,CHIHUAHUA,COAHUILA,COLIMA,CIUDAD DE MÉXICO,DURANGO,GUANAJUATO,GUERRERO,HIDALGO,JALISCO,ESTADO DE MÉXICO,MICHOACÁN,MORELOS,NAYARIT,NUEVO LEÓN,OAXACA,PUEBLA,QUERÉTARO,QUINTANA ROO,SAN LUIS POTOSÍ,SINALOA,SONORA,TABASCO,TAMAULIPAS,TLAXCALA,VERACRUZ,YUCATÁN,ZACATECAS'.split(','))},
    CN=dict(zip('01 02 03 04 05 06 07 08 09 10 11 12 13 14 15 16 18 19 20 21 22 23 24 25 26 28 29 30 31 32 33'.split(), '皖浙赣苏吉青闽黑豫冀湘鄂新藏甘桂贵辽蒙宁京沪晋鲁陕津云粤琼川渝')),
    IN={'01': 'AN', '02': 'AP', '03': 'AS', '05': 'CH', '07': 'DL', '09': 'GJ', '10': 'HR', '11': 'HP', '12': 'JK', '13': 'KL', '16': 'MH', '17': 'MN', '18': 'ML', '19': 'KA', '20': 'NL', '21': 'OD', '22': 'PY', '23': 'PB', '24': 'RJ', '25': 'TN', '26': 'TR', '28': 'WB', '29': 'SK', '30': 'AR', '31': 'MZ', '33': 'GA', '34': 'BR', '35': 'MP', '36': 'UP', '37': 'CG', '38': 'JH', '39': 'UK', '40': 'TS'})
JP = '品川 35.62 139.74,練馬 35.75 139.66,足立 35.78 139.8,多摩 35.68 139.43,八王子 35.66 139.32,世田谷 35.64 139.64,杉並 35.7 139.63,江東 35.67 139.82,新宿 35.7 139.7,横浜 35.44 139.64,川崎 35.53 139.7,湘南 35.33 139.4,相模 35.57 139.37,千葉 35.61 140.12,習志野 35.69 140.02,柏 35.86 139.97,成田 35.78 140.32,大宮 35.91 139.63,川口 35.81 139.72,所沢 35.8 139.47,水戸 36.37 140.47,宇都宮 36.56 139.88,前橋 36.39 139.06,静岡 34.98 138.38,浜松 34.71 137.73,名古屋 35.18 136.91,豊橋 34.77 137.39,岐阜 35.42 136.76,三重 34.73 136.51,京都 35.01 135.77,大阪 34.76 135.52,和泉 34.5 135.43,堺 34.57 135.48,神戸 34.69 135.19,姫路 34.82 134.69,奈良 34.69 135.8,和歌山 34.23 135.17,岡山 34.66 133.93,広島 34.39 132.46,福岡 33.59 130.4,北九州 33.88 130.88,熊本 32.8 130.71,長崎 32.75 129.88,大分 33.24 131.61,宮崎 31.91 131.42,鹿児島 31.6 130.56,沖縄 26.21 127.68,札幌 43.06 141.35,旭川 43.77 142.36,函館 41.77 140.73,仙台 38.27 140.87,新潟 37.92 139.04,長野 36.65 138.18,富山 36.7 137.21,金沢 36.56 136.66,福井 36.06 136.22,青森 40.82 140.74,盛岡 39.7 141.15,秋田 39.72 140.1,山形 38.24 140.36,福島 37.76 140.47,香川 34.34 134.05,愛媛 33.84 132.77,高知 33.56 133.53,徳島 34.07 134.55'
DE = 'B 52.52 13.4,HH 53.55 9.99,M 48.14 11.58,K 50.94 6.96,F 50.11 8.68,S 48.78 9.18,D 51.23 6.78,DO 51.51 7.47,E 51.46 7.01,L 51.34 12.37,HB 53.08 8.8,DD 51.05 13.74,H 52.37 9.73,N 49.45 11.08,DU 51.43 6.76,BO 51.48 7.22,W 51.26 7.15,BI 52.02 8.53,BN 50.73 7.1,MS 51.96 7.63,KA 49.01 8.4,MA 49.49 8.47,A 48.37 10.9,WI 50.08 8.24,MZ 50 8.27,KI 54.32 10.13,FR 48 7.85,MD 52.12 11.63,EF 50.98 11.03,HRO 54.09 12.14,KS 51.31 9.49,SB 49.24 7,P 52.39 13.06,OL 53.14 8.21,OS 52.28 8.05,HD 49.4 8.69,UL 48.4 9.99,WÜ 49.79 9.95,R 49.01 12.1,AC 50.78 6.08,KO 50.36 7.59,TR 49.75 6.64,BS 52.27 10.52,GÖ 51.54 9.93,HL 53.87 10.69,C 50.83 12.92,J 50.93 11.59,SN 53.63 11.41,CB 51.76 14.33,PA 48.57 13.43'
FR = '75 48.857 2.352,92 48.84 2.22,93 48.91 2.45,94 48.78 2.46,78 48.8 2.13,13 43.3 5.37,69 45.76 4.84,31 43.6 1.44,06 43.7 7.27,44 47.22 -1.55,67 48.58 7.75,34 43.61 3.88,33 44.84 -.58,59 50.63 3.06,35 48.11 -1.68,51 49.26 4.03,76 49.44 1.1,42 45.44 4.39,83 43.12 5.93,38 45.19 5.72,21 47.32 5.04,49 47.47 -.55,30 43.84 4.36,63 45.78 3.08,29 48.39 -4.49,37 47.39 .69,80 49.89 2.3,87 45.83 1.26,66 42.7 2.9,57 49.12 6.18,54 48.69 6.18,25 47.24 6.02,45 47.9 1.91,14 49.18 -.37,68 47.75 7.34,64 43.3 -.37,17 46.16 -1.15,2A 41.92 8.74,2B 42.7 9.45,86 46.58 .34'
def lista(t): return [(float(b), float(c), a) for a, b, c in (q.split() for q in t.split(','))]
def anclas(C, pais):
    """Empieza con la ciudad mas grande de cada estado y agrega las peor resueltas hasta que casi toda la gente queda en su estado."""
    m = ADM[pais]; q = [(c['latitude'], c['longitude'], m[c['admin1code']] if m else c['admin1code'], c['population']) for c in C if c['countrycode'] == pais and (m is None or c['admin1code'] in m) and c['admin1code'] not in ('', '00')]; q.sort(key=lambda c: -c[3])
    la, lo = np.radians([c[0] for c in q]), np.radians([c[1] for c in q]); D = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1); z = np.array([c[2] for c in q]); w = np.array([max(c[3], 500) for c in q], float); A = [int(np.nonzero(z == k)[0][0]) for k in sorted(set(z))]
    while True:
        cerca = np.argmax(D @ D[A].T, 1); mal = z != z[np.array(A)][cerca]; e = w[mal].sum() / w.sum()
        if e < .008 or len(A) > 230: break
        for i in np.nonzero(mal)[0][np.argsort(-w[mal])][:6]: A.append(int(i))
    print(f'{pais}: {len(A)} anclas, {100 * e:.2f} % de la gente en otro estado'); return [(round(q[i][0], 2), round(q[i][1], 2), str(z[i])) for i in A]
def fuente(noto, textos):
    """Una sola fuente chica con las letras que faltan en Barlow, todas a la misma altura que sus mayusculas (700 de 1000)."""
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.pens.cu2quPen import Cu2QuPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    from fontTools.ttLib import TTFont
    B = TTFont(os.path.join(RAIZ, 'datos', 'fuentes', 'barlowc_negrita.ttf')).getBestCmap(); cps = sorted({ord(c) for t in textos for c in t if ord(c) > 0x7f and ord(c) not in B})
    def de(c): return ('opentype/noto/NotoSansCJK-Bold.ttc', 0 if 0x3040 <= c < 0x3100 else 1 if c >= 0xac00 else 2) if 0x2e80 <= c < 0xd7b0 else ('truetype/noto/NotoSansThai-Bold.ttf', -1) if 0xe00 <= c < 0xe80 else ('truetype/noto/NotoSansArabic-Bold.ttf', -1) if 0x600 <= c < 0x700 or 0xfb50 <= c < 0xff00 else ('truetype/noto/NotoSansDevanagari-Bold.ttf', -1)
    F, G, M, falta = {}, {'.notdef': TTGlyphPen(None).glyph()}, {'.notdef': (500, 0)}, []; cm = {}
    for c in cps:
        k = de(c); f = F.get(k) or F.setdefault(k, TTFont(os.path.join(noto, k[0]), **(dict(fontNumber=k[1]) if k[1] >= 0 else {}))); n = f.getBestCmap().get(c)
        if n is None: falta.append(chr(c)); continue
        S = f.getGlyphSet(); u = 1000 / f['head'].unitsPerEm; e, dy = (.79 * u, 62) if 0x2e80 <= c < 0xd7b0 else (1.18 * u, 0) if 0xe00 <= c < 0xe80 else (.98 * u, 0); p = TTGlyphPen(None); r = DecomposingRecordingPen(S); S[n].draw(r); r.replay(TransformPen(Cu2QuPen(p, 1.0, reverse_direction='glyf' not in f), (e, 0, 0, e, 0, dy))); g = f'u{c:04X}'; G[g] = p.glyph(); b = BoundsPen(S); S[n].draw(b); M[g] = (round(S[n].width * e), round((b.bounds or (0,))[0] * e)); cm[c] = g
    if falta: print('sin letra:', ''.join(falta))
    b = FontBuilder(1000, isTTF=True); b.setupGlyphOrder(list(G)); b.setupCharacterMap(cm); b.setupGlyf(G); b.setupHorizontalMetrics(M); b.setupHorizontalHeader(ascent=900, descent=-250); b.setupNameTable(dict(familyName='Patentes', styleName='Bold', copyright='Glyphs from Noto Sans, Copyright 2010-2023 Google LLC and Adobe', licenseDescription='SIL Open Font License 1.1', licenseInfoURL='https://openfontlicense.org')); b.setupOS2(sTypoAscender=900, sTypoDescender=-250, usWinAscent=1000, usWinDescent=300); b.setupPost(keepGlyphNames=False); s = os.path.join(RAIZ, 'datos', 'fuentes', 'patentes.ttf'); b.save(s); print(f'fuente: {len(cm)} letras, {os.path.getsize(s) / 1e3:.0f} kB')
def main():
    z = zipfile.ZipFile(sorted(glob.glob(sys.argv[1] + '/geonamescache-*.whl'))[-1]); C = [c for c in json.loads(z.read('geonamescache/data/cities5000.json')).values()]
    for k, p in P.items():
        a = p.get('anc'); p['anc'] = lista(dict(JP=JP, DE=DE, FR=FR)[a]) if a in ('JP', 'DE', 'FR') else anclas(C, a) if isinstance(a, str) else a
        if p['anc'] is None: del p['anc']
        if p.get('f') and isinstance(p['f'], str): p['f'] = p['f'].split(',')
    P['ES'].pop('clases'); P['SV']['f'] = ['a9cbea', 'fbfbf8', 'a9cbea']
    j = dict(tam=TAM, base=BASE, estilos=ESTILOS, paises=P); t = json.dumps(j, ensure_ascii=False, separators=(',', ':')); s = os.path.join(RAIZ, 'datos', 'mundo', 'patentes.json'); open(s, 'w', encoding='utf-8').write(t); print(f'{len(P)} paises, {len(t.encode()) / 1e3:.0f} kB'); fuente(sys.argv[2], [t, '٠١٢٣٤٥٦٧٨٩ابحدرسصطعقكلمنهوى'])
if __name__ == '__main__': main()

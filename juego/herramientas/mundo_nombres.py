#!/usr/bin/env python3
"""Como se llaman en castellano las ciudades del mundo que tienen nombre propio en castellano (Londres, Pekin, Nueva York...).
Uso: python3 herramientas/mundo_nombres.py
Lee datos/mundo/ciudades.bin y paises.json; escribe datos/mundo/nombres_es.json: {pais: {nombre en la lista: nombre en castellano}}. Avisa los que no encuentra."""
import json, lzma, os, struct
D = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'datos', 'mundo')
N = """GB:London=Londres|Edinburgh=Edimburgo
FR:Paris=París|Marseille=Marsella|Bordeaux=Burdeos|Nice=Niza|Strasbourg=Estrasburgo|Toulon=Tolón|Avignon=Aviñón|Perpignan=Perpiñán|Bayonne=Bayona|Orléans=Orleans
IT:Rome=Roma|Milan=Milán|Turin=Turín|Naples=Nápoles|Florence=Florencia|Venice=Venecia|Genoa=Génova|Bologna=Bolonia|Bergamo=Bérgamo|Trento=Trento|Bolzano=Bolzano
DE:Berlin=Berlín|Hamburg=Hamburgo|Munich=Múnich|Köln=Colonia|Frankfurt am Main=Fráncfort|Nuremberg=Núremberg|Dresden=Dresde|Freiburg=Friburgo|Aachen=Aquisgrán|Mainz=Maguncia|Regensburg=Ratisbona|Trier=Tréveris|Augsburg=Augsburgo|Würzburg=Wurzburgo|Magdeburg=Magdeburgo|Wolfsburg=Wolfsburgo|Göttingen=Gotinga
NL:Amsterdam=Ámsterdam|Rotterdam=Róterdam|The Hague=La Haya
BE:Brussels=Bruselas|Antwerp=Amberes|Gent=Gante|Brugge=Brujas|Leuven=Lovaina|Liège=Lieja
CH:Zürich=Zúrich|Geneva=Ginebra|Basel=Basilea|Bern=Berna|Lausanne=Lausana|Luzern=Lucerna
AT:Vienna=Viena|Salzburg=Salzburgo
PT:Lisbon=Lisboa|Porto=Oporto|Coimbra=Coímbra
ES:A Coruña=La Coruña|Palma=Palma de Mallorca|Donostia / San Sebastián=San Sebastián|Gasteiz / Vitoria=Vitoria|Pamplona=Pamplona|Girona=Gerona|Lleida=Lérida|Ourense=Orense
GR:Athens=Atenas|Thessaloníki=Salónica|Piraeus=El Pireo|Corfu=Corfú|Sparta=Esparta
PL:Warsaw=Varsovia|Kraków=Cracovia|Wrocław=Breslavia|Poznań=Poznan
CZ:Prague=Praga
DK:Copenhagen=Copenhague
SE:Stockholm=Estocolmo|Gothenburg=Gotemburgo|Uppsala=Upsala
RU:Moscow=Moscú|Saint Petersburg=San Petersburgo|Volgograd=Volgogrado|Yekaterinburg=Ekaterimburgo|Kaliningrad=Kaliningrado|Novosibirsk=Novosibirsk|Arkhangel’sk=Arcángel|Murmansk=Múrmansk
UA:Kyiv=Kiev|Kharkiv=Járkov|Lviv=Leópolis|Odesa=Odesa
RO:Bucharest=Bucarest
RS:Belgrade=Belgrado
BG:Sofia=Sofía
SI:Ljubljana=Liubliana
TR:Istanbul=Estambul|İzmir=Esmirna
EG:Cairo=El Cairo|Alexandria=Alejandría|Giza=Guiza|Port Said=Puerto Saíd
MA:Marrakesh=Marrakech|Fes=Fez|Tangier=Tánger
DZ:Algiers=Argel|Oran=Orán
TN:Tunis=Túnez
LY:Tripoli=Trípoli
SD:Khartoum=Jartum
ET:Addis Ababa=Adís Abeba
CM:Yaoundé=Yaundé
TD:N'Djamena=Yamena
ZA:Cape Town=Ciudad del Cabo|Johannesburg=Johannesburgo
IL:Jerusalem=Jerusalén|Nazareth=Nazaret
PS:Bethlehem=Belén
JO:Amman=Amán
SY:Damascus=Damasco|Aleppo=Alepo
IQ:Baghdad=Bagdad|Basrah=Basora
IR:Tehran=Teherán|Isfahan=Isfahán
SA:Riyadh=Riad|Mecca=La Meca|Jeddah=Yeda
AE:Dubai=Dubái|Abu Dhabi=Abu Dabi
KW:Kuwait City=Ciudad de Kuwait
OM:Muscat=Mascate
YE:Sanaa=Saná|Aden=Adén
IN:Mumbai=Bombay|New Delhi=Nueva Delhi|Kolkata=Calcuta|Varanasi=Benarés
BD:Dhaka=Daca
NP:Kathmandu=Katmandú
CN:Beijing=Pekín|Shanghai=Shanghái|Guangzhou=Cantón|Nanjing=Nankín|Lhasa=Lasa
TW:Taipei=Taipéi
MN:Ulan Bator=Ulán Bator
KP:Pyongyang=Pionyang
KR:Seoul=Seúl
JP:Tokyo=Tokio|Kyoto=Kioto
VN:Hanoi=Hanói|Ho Chi Minh City=Ciudad Ho Chi Minh
KH:Phnom Penh=Nom Pen
LA:Vientiane=Vientián
MM:Yangon=Rangún
SG:Singapore=Singapur
ID:Jakarta=Yakarta
PH:Quezon City=Ciudad Quezón
AU:Sydney=Sídney|Canberra=Camberra
US:New York City=Nueva York|Philadelphia=Filadelfia|New Orleans=Nueva Orleans|Los Angeles=Los Ángeles|Washington=Washington D. C.
CA:Québec=Quebec|Montréal=Montreal
MX:Mexico City=Ciudad de México
GT:Guatemala City=Ciudad de Guatemala
CU:Havana=La Habana
HT:Port-au-Prince=Puerto Príncipe
PA:Panama City=Ciudad de Panamá
BZ:Belize City=Ciudad de Belice
BR:Rio de Janeiro=Río de Janeiro|Brasília=Brasilia
IE:Dublin=Dublín
IS:Reykjavík=Reikiavik
EE:Tallinn=Tallin
LT:Vilnius=Vilna
MD:Chisinau=Chisináu
MK:Skopje=Skopie
MC:Monaco=Mónaco
LU:Luxembourg=Luxemburgo
MT:Valletta=La Valeta
VA:Vatican City=Ciudad del Vaticano
GE:Tbilisi=Tiflis
AM:Yerevan=Ereván
AZ:Baku=Bakú
UZ:Tashkent=Taskent|Samarkand=Samarcanda
TM:Ashgabat=Asjabad
SO:Mogadishu=Mogadiscio
KM:Moroni=Moroni"""
b = open(os.path.join(D, 'ciudades.bin'), 'rb').read(); assert b[:4] == b'IGCI'; _, n, k = struct.unpack_from('<III', b, 4); p = 16; q = []
for _ in range(k):
    a, c = struct.unpack_from('<II', b, p); d = b[p + 8:p + 8 + c]; p += 8 + c; pr = d[1]; pb, r = divmod(pr, 45); lp, lc = divmod(r, 9)
    q.append(lzma.decompress(d[2:], format=lzma.FORMAT_RAW, filters=[dict(id=lzma.FILTER_LZMA1, lc=lc, lp=lp, pb=pb, dict_size=1 << 24)])[:a])
P = [x['c'] for x in json.load(open(os.path.join(D, 'paises.json')))]; nom = q[4].decode().split('\n'); hay = {(P[q[0][i]], nom[i]) for i in range(n)}; o = {}; falta = []
for l in N.split('\n'):
    c, r = l.split(':', 1)
    for x in r.split('|'):
        a, e = x.split('=')
        if (c, a) in hay:
            if a != e: o.setdefault(c, {})[a] = e
        else: falta.append(c + ' ' + a)
json.dump(o, open(os.path.join(D, 'nombres_es.json'), 'w'), ensure_ascii=False, separators=(',', ':')); print(sum(len(v) for v in o.values()), 'nombres; no estan en la lista:', ', '.join(falta))

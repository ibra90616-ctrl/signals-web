#!/usr/bin/env python3
"""Lista de ciudades y aeropuertos del mundo entero para la pantalla "Mundo abierto", y las costumbres de cada pais (por que mano se maneja, de que color es la linea del medio, que estilo de casas).
Uso: python3 herramientas/mundo_lugares.py <carpeta con geonamescache-*.whl y airportsdata-*.whl> [poblacion minima: 1000]
Fuentes: GeoNames (CC BY 4.0) por el paquete geonamescache; airportsdata (MIT); nombres de paises de CLDR (licencia Unicode) por el paquete babel.
Salida: datos/mundo/ciudades.bin, aeropuertos.bin y paises.json"""
import csv, glob, io, json, lzma, math, os, struct, sys, zipfile
import numpy as np
from babel import Locale
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SAL = os.path.join(RAIZ, 'datos', 'mundo'); os.makedirs(SAL, exist_ok=True)
carpeta = sys.argv[1]; minimo = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
IZQ = set('GB IE AU NZ JP IN PK BD LK NP BT TH MY SG ID BN TL PG HK MO ZA NA BW ZW ZM MZ MW TZ KE UG LS SZ MU SC CY MT JM TT BB BS AG DM GD KN LC VC GY SR BM KY TC VG VI AI MS FK SH FJ KI NR SB TO TV WS CK NU TK PN NF CX CC GG JE IM MV'.split())
AMA = set('US CA MX GT BZ SV HN NI CR PA CO VE EC PE BO CL PY AR UY BR CU DO HT PR JM BS TT NO CN TW KR JP PH TH LA KH IL SA AE QA KW BH OM GY SR VI KY AG GU'.split())
E = {}
for k, v in {0: 'MX GT BZ SV HN NI CR PA CO VE EC PE BO CL PY AR UY BR CU DO HT PR JM TT BB AG DM GD KN LC VC GY SR GF GP MQ BM AW CW BQ SX MF BL', 1: 'US CA BS KY TC VG VI AI MS GU', 2: 'DE AT CH NL BE LU DK SE NO FI IS PL CZ SK HU SI LI EE LV LT FO GL FR AX SJ', 3: 'ES PT IT GR HR AL ME MT CY AD MC SM VA GI MK BA RS TR', 4: 'MA DZ TN LY EG SD MR EH SA AE QA KW BH OM YE JO LB SY IQ IR IL PS AF PK TM UZ TJ DJ', 5: 'SN GM GW GN SL LR CI GH TG BJ NG NE ML BF TD CM CF GQ GA CG CD AO ZM ZW MW MZ TZ KE UG RW BI ET ER SO SS NA BW ZA LS SZ MG KM MU SC RE YT CV ST SH', 6: 'IN BD LK NP BT MV', 7: 'CN KR KP TW HK MO MN', 8: 'JP', 9: 'TH VN LA KH MM MY SG ID BN PH TL PG FJ SB VU WS TO KI NR TV PW FM MH MP AS GU CK NU TK WF PF NC', 10: 'AU NZ NF CX CC', 11: 'RU UA BY MD RO BG GE AM AZ KZ KG XK', 12: 'GB IE IM GG JE FK'}.items():
    for c in v.split(): E.setdefault(c, k)

def z(d):
    mejor = None
    for lc, lp, pb in ((3, 0, 0), (4, 0, 0), (0, 1, 1), (3, 0, 2)):
        q = bytes([76, (pb * 5 + lp) * 9 + lc]) + lzma.compress(d, format=lzma.FORMAT_RAW, filters=[dict(id=lzma.FILTER_LZMA1, preset=9 | lzma.PRESET_EXTREME, lc=lc, lp=lp, pb=pb, dict_size=1 << 24, nice_len=273)]); mejor = q if mejor is None or len(q) < len(mejor) else mejor
    return mejor
def bloques(magia, n, partes):  # magia, version, cantidad; despues cada parte: largo crudo, largo comprimido, datos
    o = magia + struct.pack('<III', 1, n, len(partes))
    for p in partes: q = z(p); o += struct.pack('<II', len(p), len(q)) + q
    return o
def planos(a): return np.asarray(a, dtype='<u2').view(np.uint8).reshape(-1, 2).T.tobytes()   # bajos y altos por separado

g = zipfile.ZipFile(sorted(glob.glob(carpeta + '/geonamescache-*.whl'))[-1]); base = {500: 'cities500', 1000: 'cities1000', 5000: 'cities5000', 15000: 'cities15000'}[minimo]
C = list(json.loads(g.read(f'geonamescache/data/{base}.json')).values()); P = json.loads(g.read('geonamescache/data/countries.json')); es, en = Locale('es').territories, Locale('en').territories
pais = sorted(set(c['countrycode'] for c in C) | set(P)); idx = {c: i for i, c in enumerate(pais)}
json.dump([dict(c=c, es=es.get(c, P.get(c, {}).get('name', c)), en=en.get(c, P.get(c, {}).get('name', c)), **({'izq': 1} if c in IZQ else {}), **({'ama': 1} if c in AMA else {}), e=E.get(c, 0)) for c in pais], open(os.path.join(SAL, 'paises.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
u = lambda la, lo: (min(65535, max(0, round((la + 90) / 180 * 65535))), round((lo + 180) / 360 * 65536) % 65536)
# un barrio pegado a otro con el mismo nombre no suma
C.sort(key=lambda c: (idx[c['countrycode']], -c['population'], c['name'])); la, lo = zip(*[u(c['latitude'], c['longitude']) for c in C])
b = bloques(b'IGCI', len(C), [bytes(idx[c['countrycode']] for c in C), bytes(min(255, round(20 * math.log10(max(1, c['population'])))) for c in C), planos(la), planos(lo), '\n'.join(c['name'].replace('\n', ' ') for c in C).encode()]); open(os.path.join(SAL, 'ciudades.bin'), 'wb').write(b); print(len(C), 'ciudades,', len(b), 'bytes')
a = zipfile.ZipFile(sorted(glob.glob(carpeta + '/airportsdata-*.whl'))[-1]); A = [r for r in csv.DictReader(io.StringIO(a.read('airportsdata/airports.csv').decode('utf-8'))) if r['country'] in idx and (r['iata'] or (len(r['icao']) == 4 and r['icao'].isalpha())) and not any(w in r['name'].lower() for w in ('heliport', 'helipad', 'seaplane'))]
A.sort(key=lambda r: (idx[r['country']], r['iata'] == '', r['name'])); la, lo = zip(*[u(float(r['lat']), float(r['lon'])) for r in A])
b = bloques(b'IGAE', len(A), [bytes(idx[r['country']] for r in A), planos(la), planos(lo), '\n'.join(f"{r['iata']}\t{r['icao']}\t{r['name']}\t{r['city']}".replace('\n', ' ') for r in A).encode()]); open(os.path.join(SAL, 'aeropuertos.bin'), 'wb').write(b); print(len(A), 'aeropuertos,', len(b), 'bytes')

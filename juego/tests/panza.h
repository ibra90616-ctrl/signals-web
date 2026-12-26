// Nave gigante de acero que vuelve entera: cae de panza sostenida por cuatro flaps, endereza con los motores y se posa. Armado comun a las pruebas y a la nave de serie, y banco para soltarla en cualquier punto del regreso.
#pragma once
#include "torre.h"
namespace ig {

// La panza mira hacia +X de la nave; los flaps van a los lados (rumbo +Y y -Y), el segundo espejado para que los dos se plieguen hacia el lomo.
struct Entera { int cab = -1, nariz = -1, aro = -1, tanque = -1, placa = -1, faldon = -1, cabecera = -1; std::vector<int> mar, vacio, flaps, patas, losetas; };
struct GustoEntera { double L = 27, lleno = 1, carga = 100000, cab = 3.7, punta = 20, alza = 8, ancho = 2.6, alto = 5.8, ancho2 = 4.8, alto2 = 12; bool patas = true, pasadores = false, losetas = true; };
inline int losetasEn(Craft& c, int p, double z, double L) { return c.add("escudo_losetas", p, piel(z + L / 2, 0), P(c, p).D, L); }   // media cascara sobre la piel de la pieza, mirando a +X
inline Entera naveEntera(Craft& c, const GustoEntera& G = {}) {
    // La raiz es la punta con la puerta de carga (que abre para su +Y): va girada un cuarto de vuelta para que la puerta quede en el lomo. Lo que se le pega usa rumbos propios (gz); de ahi para abajo todo vuelve a los ejes de la nave.
    Entera n; const double D = 9, gz = -PI / 2, h = (G.punta - 17) * .64; n.nariz = n.cab = c.add("nariz_carga", -1, {}, D, G.punta); P(c, n.nariz).at.turn = dquat::axisAngle({0, 0, 1}, PI / 2); if (G.carga > 0) { const int k = c.add("contrapeso", n.nariz, dentro(1.2), 5.4, 6); P(c, k).cfg.mass = G.carga; }
    n.cabecera = c.add("tanque_cabecera", n.nariz, dentro(11.3 + h), G.cab, G.cab); P(c, n.cabecera).cfg.prop = P_CH4LOX;   // en la punta, arriba de la bisagra
    n.aro = c.stack("anillo_instrumentos", n.nariz, true, D, .6); P(c, n.aro).at.twist = gz; c.add("bateria_anillo", n.aro, dentro(.05), 4, .5); n.tanque = tanque(c, "tanque_inox", n.aro, true, P_CH4LOX, D, G.L); P(c, n.tanque).cfg.press = 6; P(c, n.tanque).cfg.fill = G.lleno;
    n.placa = c.stack("placa_motores", n.tanque, true, D, 1.2); P(c, n.placa).cfg.nc = 7; P(c, n.placa).cfg.wall = .45; P(c, n.placa).D2 = 2.45; const int sv = c.nextSym++, sm = c.nextSym++;
    for (int k = 0; k < 3; k++) { const int m = c.add("motor_centella_v", n.placa, nudo(2 + 2 * k, 1)); P(c, m).sym = sv; n.vacio.push_back(m); } for (int k = 0; k < 3; k++) { const double a = PI / 2 + PI / 3 + k * TAU / 3; const int m = c.add("motor_centella", n.placa, nudo(8, 1)); P(c, m).at.off = {.92 * std::cos(a), .92 * std::sin(a), 0}; P(c, m).sym = sm; n.mar.push_back(m); }   // los tres de vacio en la corona, los tres de abajo juntos en el centro
    n.faldon = c.stack("faldon_inox", n.placa, true, D, 4.5); P(c, n.faldon).cfg.wall = 1.2;   // con el propulsor empujando a 3 g la union de abajo quedaba al 97 % en orbita polar
   
    for (int k = 0; k < 2; k++) { const double az = k ? -PI / 2 : PI / 2; int f = c.add("flap_delantero", n.nariz, piel(G.alza, az + gz), G.ancho, G.alto, 0); P(c, f).mirror = k; n.flaps.push_back(f); f = c.add("flap_trasero", n.tanque, piel(1.2, az), G.ancho2, G.alto2); P(c, f).mirror = k; n.flaps.push_back(f); }
    for (int i = 0; i < 2; i++) { const int s = c.nextSym++; P(c, n.flaps[(size_t)i]).sym = P(c, n.flaps[(size_t)i + 2]).sym = s; }
    if (G.losetas) { n.losetas = {c.add("losetas_punta", n.nariz, piel(G.punta / 2, gz)), losetasEn(c, n.tanque, 0, G.L + .6), losetasEn(c, n.faldon, 0, 5.7)}; }
    if (G.patas) { const int s = c.nextSym++; for (int k = 0; k < 6; k++) { const double az = (k / 2) * TAU / 3 + PI / 3 + (k & 1 ? .38 : -.38); const int f = c.add("pata_pesada", n.faldon, piel(1.6, az), 1.25, 2.9); P(c, f).at.off = {-.9 * std::cos(az), -.9 * std::sin(az), 0}; P(c, f).sym = s; n.patas.push_back(f); } }   // adentro del faldon, de a dos entre las toberas grandes
    if (G.pasadores) c.ring("pasador_captura", n.nariz, 2, 1, PI / 2 + gz, 1.95, 1.7);
    for (int en = 0; en < 2; en++) { const int s = c.nextSym++; for (int k = 0; k < 4; k++) { const double az = PI + (k & 1 ? 1 : -1) * (k & 2 ? .30 : .75), z = en ? 1. : (k & 2 ? 15.6 : 14.1) + h - 1.9; const int r = c.add("rcs_metano", en ? n.tanque : n.nariz, piel(z, en ? az : az + gz), 1.1, 1.1); P(c, r).sym = s; if (k & 2) P(c, r).at.twist = PI / 2; } }   // en el lomo: los de adelante, arriba de la puerta
    return n;
}
inline Craft cEntera(const GustoEntera& G = {}) { Craft c; c.name = "Nave entera"; naveEntera(c, G); c.layout(); c.autoStage(); return c; }

// El conjunto completo: la nave arriba del propulsor de torre, unidos por un anillo de separacion en caliente. sat: diametro de la pila de satelites planos (cero: sin carga), que sale de costado por la puerta del lomo.
struct Conjunto { Entera n; int anillo = -1, tanque = -1, suelta = -1, sat = -1; };
struct GustoConjunto { GustoEntera nave; double Lb = 63, sat = 5.8, satL = 7; };
inline Conjunto conjunto(Craft& c, const GustoConjunto& G = {}) {
    Conjunto k; k.n = naveEntera(c, G.nave); if (G.sat > 0) { k.suelta = c.add("dispensador_cubesats", k.n.nariz, dentro(.75), 4, .4); k.sat = c.stack("satelite_plano", k.suelta, false, G.sat, G.satL); }   // parada en el piso de la bodega
    k.anillo = c.stack("anillo_caliente", k.n.faldon, true, 9, 1.8); k.tanque = propulsorTorre(c, k.anillo, G.Lb); return k;
}
inline Craft cConjunto(const GustoConjunto& G = {}) { Craft c; c.name = "Conjunto entero"; conjunto(c, G); c.layout(); c.autoStage(); return c; }

// Banco: suelta la nave con la panza al aire en cualquier punto del regreso.
struct Panza : Torre {
    dvec3 losa = geoDir(25.978 * DEG, -97.168 * DEG);              // zona de aterrizaje del sur, a 2.5 km de la torre
    Panza(double viento = .15) : Torre(viento) { if (Terrain::get().flatMask(EARTH, losa) < .999) Terrain::get().addFlat(EARTH, 25.978 * DEG, -97.168 * DEG, 120, 300); }
    static dquat pose(const dvec3& va, const dvec3& arriba, double alfa) { const dvec3 s = normalize(arriba - va * dot(arriba, va)), z = va * std::cos(alfa) + s * std::sin(alfa), x = va * std::sin(alfa) - s * std::cos(alfa); return fromMat3(dmat3(x, cross(z, x), z)); }   // va: hacia donde va; alfa: angulo entre la nariz y va; arriba: hacia donde levanta la nariz
    // A 'alto' metros sobre lat, lon, a V m/s respecto del suelo con angulo gama (rad, positivo sube) hacia el rumbo az (desde el norte)
    Vessel* echa(const Craft& c, double lat, double lon, double alto, double V, double gama, double az, double alfa, int etapa = 1) { const dvec3 d = geoDir(lat, lon); const dmat3 E = enuBasis(d); const dquat Q = bodyRot(EARTH, w.t); const dvec3 u = Q * d, h = Q * (E.c[0] * std::sin(az) + E.c[1] * std::cos(az)), va = h * std::cos(gama) + u * std::sin(gama), r = u * (body(EARTH).radius + alto); return pone(c, EARTH, r, cross(bodyOmega(EARTH, w.t), r) + va * V, pose(va, std::fabs(dot(va, u)) > .98 ? h : u, alfa), etapa); }
    double alfa() { Vessel* s = v(); return s && length(s->lastU) > 1 ? std::acos(clampv(s->lastU.z / length(s->lastU), -1., 1.)) : 0; }
};

} // namespace ig

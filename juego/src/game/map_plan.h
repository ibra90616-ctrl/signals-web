// Ignis — mapa: trayectoria completa con maniobras, planificador de viajes (fecha de salida x duracion) y encuentros entre naves.
// Solo cuentas: no toca el mundo ni la pantalla, asi puede correr en otro hilo y probarse solo.
#pragma once
#include "game/map_calc.h"
#include "sim/autopilot.h"

namespace ig::mapa {

// ---------- Trayectoria ----------
struct LegX { Leg l; Conic c; int node = -1; bool dup = false; };                                 // node: despues de que maniobra viene (-1: ninguna); dup: repite una vuelta ya dibujada
struct NodeX { bool ok = false; BodyId b = NO_BODY; double t = 0; dvec3 r, v, w; dmat3 ax; };     // v antes y w despues de la quema; ax: a favor, normal, hacia afuera
struct Course { std::vector<LegX> legs; std::vector<NodeX> nodes; };
// Como predict(), pero llega a las maniobras que estan varias vueltas mas adelante y guarda el estado en cada una.
Course course(BodyId b, double t, const dvec3& r, const dvec3& v, const std::vector<Maneuver>& mv, int maxLegs, double horizon);
// Donde y cuando toca el suelo un tramo que termina en choque (con el relieve si hay). pos: en el marco fijo del cuerpo.
bool impact(const Conic& c, double tHit, bool relief, double& t, dvec3& pos);
// Cuanto dura una quema de dv con lo que tiene la nave, etapa por etapa; NaN si no alcanza.
double burnTime(const BurnPlan& p, double dv);

// ---------- Viajes ----------
enum class TripKind : u8 { None, Planet, Moon, Home, Cruise };                                    // planeta a planeta, Tierra a Luna, Luna a Tierra, y ya viajando alrededor del Sol
struct TripReq { BodyId b = EARTH; double t = 0; dvec3 r, v; bool orbit = false; BodyId to = MOON; double park = 0; };   // orbit: la nave esta en orbita (si no, se supone una orbita baja de altura park)
struct TripMap {
    TripKind kind = TripKind::None; BodyId from = EARTH, to = MOON; int n = 0, m = 0; double t0 = 0, dt = 0, tof0 = 0, dtof = 0; std::vector<float> dep, arr;   // [i * m + j]: i fecha, j duracion; m/s; NaN si no hay camino
    double date(double i) const { return t0 + (i + .5) * dt; } double tof(double j) const { return tof0 + (j + .5) * dtof; } float cost(int i, int j, bool brake) const { size_t k = (size_t)(i * m + j); return dep[k] + (brake ? arr[k] : 0); } bool best(bool brake, int& i, int& j) const;
};
TripKind tripKind(BodyId from, BodyId to);
bool tripMap(const TripReq& q, TripMap& o, std::atomic<float>* prog = nullptr, const std::atomic<bool>* stop = nullptr);
struct TripPlan { bool ok = false; Maneuver mv; double tArr = 0, dvArr = 0, alt = 0; };           // tArr: llegada (paso mas cercano); dvArr: frenado para quedar en orbita; alt: altura del paso
// Maniobra exacta para salir cerca de 'date' y tardar 'tof'. alt: a que altura pasar por el destino. free: puede mover un poco la fecha y la duracion para gastar menos; wArr: cuanto pesa el frenado al elegir.
bool tripPlan(const TripReq& q, TripKind k, double date, double tof, double alt, bool free, TripPlan& o, double wArr = .15);
// Lo mismo para la casilla (i, j) del mapa; si la cuenta exacta sale mucho mas cara que lo que decia el mapa (cerca de media vuelta pasa), prueba las fechas de al lado.
bool tripNear(const TripReq& q, const TripMap& m, int i, int j, double alt, bool free, bool brake, TripPlan& o);
// Retoque en pleno viaje: maniobra chica en 'tb' para pasar por 'to' (que gira alrededor de q.b) a la altura pedida, llegando mas o menos a la hora 'tA'.
bool tripFix(const TripReq& q, double tb, double tA, double alt, TripPlan& o);
// Lo mismo, eligiendo la hora de llegada que menos gasta alrededor de 'tA' (la gravedad del destino adelanta la llegada: pedir la hora justa sale caro).
bool tripTrim(const TripReq& q, double tb, double tA, double alt, TripPlan& o);
double parkAlt(BodyId b);                                                                          // altura de una orbita baja comoda
double entryAlt(BodyId b);                                                                         // altura a la que hay que apuntar para frenar con el aire (o sobrevolar bajo, si no hay)

// ---------- Encuentros ----------
struct Meet { std::vector<Maneuver> mv; double tMeet = 0, dv = 0; };
bool meet(BodyId b, double t, const dvec3& r, const dvec3& v, const dvec3& tr, const dvec3& tv, bool hurry, Meet& o);
// Lambert con vueltas completas (N) y sus dos ramas.
bool lambertN(double mu, const dvec3& r1, const dvec3& r2, double tof, const dvec3& n, int N, bool right, dvec3& v1, dvec3& v2);
// Velocidad que hace falta en r para escapar con velocidad 'vinf' (vector) en el infinito.
dvec3 escapeV(double mu, const dvec3& r, const dvec3& vinf);

} // namespace ig::mapa

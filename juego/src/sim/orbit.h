// Ignis — orbitas: propagacion por variables universales, elementos, Lambert y conicas parcheadas.
// Todo en el marco inercial (ecliptica J2000) centrado en el cuerpo indicado.
#pragma once
#include "sim/body.h"

namespace ig {

// Avanza dt segundos por la conica. Sirve para elipses, parabolas e hiperbolas, y para dt negativo.
bool kepler(double mu, const dvec3& r0, const dvec3& v0, double dt, dvec3& r, dvec3& v);

struct Elements {
    double a = 0, e = 0, inc = 0, raan = 0, argp = 0, nu = 0;   // a < 0 en hiperbolas; angulos en rad
    double p = 0, h = 0, energy = 0, period = 0, rp = 0, ra = 0; // period y ra infinitos si escapa
    dvec3 hv, ev;                                                // normal de la orbita (con modulo) y vector excentricidad
};
Elements elements(double mu, const dvec3& r, const dvec3& v);
void fromElements(double mu, const Elements& el, dvec3& r, dvec3& v);           // usa a (o p si a = 0), e, inc, raan, argp, nu
double timeBetween(double mu, const Elements& el, double nu0, double nu1);       // tiempo de nu0 a nu1 hacia adelante (en hiperbolas puede dar negativo)
double timeToRadius(double mu, const dvec3& r, const dvec3& v, double R, bool outbound); // proximo cruce del radio R; NaN si no llega
inline double timeToPeri(double mu, const Elements& el) { return timeBetween(mu, el, el.nu, 0); }
inline double timeToApo(double mu, const Elements& el) { return el.e < 1 ? timeBetween(mu, el, el.nu, PI) : NAN; }
double circularV(double mu, double r);

// Conica que une r1 con r2 en 'tof' segundos (Izzo, sin vueltas completas). n: lado de la normal deseada.
bool lambert(double mu, const dvec3& r1, const dvec3& r2, double tof, const dvec3& n, dvec3& v1, dvec3& v2);

// ---------- Esferas de influencia ----------
void rebase(BodyId from, BodyId to, double t, dvec3& r, dvec3& v);               // cambia de cuerpo de referencia
BodyId soiAt(BodyId cur, double t, const dvec3& r);                              // cuerpo que manda en ese punto (r respecto de cur)

// Maniobra: delta-v en ejes de la orbita (x a favor de la velocidad, y normal, z hacia afuera).
struct Maneuver { double t = 0; dvec3 dv; };
dmat3 orbitAxes(const dvec3& r, const dvec3& v);                                 // columnas: a favor, normal, hacia afuera
enum class LegEnd : u8 { Horizon, Escape, Encounter, Impact, Burn, Closed };
struct Leg { BodyId body = EARTH; double t0 = 0, t1 = 0; dvec3 r0, v0; LegEnd end = LegEnd::Horizon; BodyId next = NO_BODY; double tAir = NAN; }; // tAir: entrada a la atmosfera
std::vector<Leg> predict(BodyId b, double t, const dvec3& r, const dvec3& v, const std::vector<Maneuver>& mv, int maxLegs, double horizon);

} // namespace ig

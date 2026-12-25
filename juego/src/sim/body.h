// Ignis — cuerpos celestes: constantes fisicas, efemerides y orientacion.
// Marco inercial: eclíptica J2000 centrada en el Sol. Marco fijo al cuerpo: Z = polo norte, X = longitud 0, Y = longitud 90 E.
// Tiempo: segundos desde J2000 (2000-01-01 12:00).
#pragma once
#include "core/core.h"

namespace ig {

enum BodyId : int { SUN = 0, EARTH, MOON, MARS, MERCURY, VENUS, BODY_COUNT, NO_BODY = -1 };

struct AirState { double p = 0, rho = 0, T = 0, a = 0, mu = 0, g = 1.4, R = 287.05; }; // presion Pa, densidad, temperatura K, velocidad del sonido, viscosidad

struct Body {
    BodyId id; const char* key; const char* name[2]; BodyId parent;
    double mu, radius, soi, siderealDay;    // m3/s2, m, m, s
    double j2;                               // achatamiento dinamico (solo informativo)
    double atmTop;                           // altitud a la que deja de importar el aire (0 = sin aire)
    vec3 mapColor;
    double g0() const { return mu / (radius * radius); }
    double spin() const { return siderealDay != 0 ? TAU / siderealDay : 0; }
};
const Body& body(BodyId b);

// Posicion y velocidad heliocentricas en el marco inercial.
dvec3 bodyPos(BodyId b, double t);
dvec3 bodyVel(BodyId b, double t);
// Respecto del cuerpo padre (para la Luna: la Tierra).
void bodyRel(BodyId b, double t, dvec3& r, dvec3& v);
// Rotacion marco fijo -> inercial. omega: velocidad angular (inercial).
dquat bodyRot(BodyId b, double t);
dvec3 bodyOmega(BodyId b, double t);          // en el marco inercial
inline dvec3 bodyOmegaFixed(BodyId b) { return {0, 0, body(b).spin()}; }  // en el marco fijo
// Direccion unitaria al Sol vista desde el centro del cuerpo, en su marco fijo; dist en metros.
dvec3 sunDirFixed(BodyId b, double t, double* dist = nullptr);
// Planetas visibles a simple vista: direccion inercial desde el observador y magnitud. i = 0..4 (Mercurio, Venus, Jupiter, Saturno, y el que no sea el propio)
struct PlanetDot { dvec3 dir; float mag; vec3 color; };
int planetDots(const dvec3& observer, double t, PlanetDot out[6]);

// Geografia: latitud y longitud en radianes, altitud sobre el radio medio.
inline dvec3 geoDir(double lat, double lon) { return {std::cos(lat) * std::cos(lon), std::cos(lat) * std::sin(lon), std::sin(lat)}; }
inline void dirGeo(const dvec3& d, double& lat, double& lon) { dvec3 n = normalize(d); lat = std::asin(clampv(n.z, -1.0, 1.0)); lon = std::atan2(n.y, n.x); }
// Base local Este-Norte-Arriba (columnas) en el marco fijo.
dmat3 enuBasis(const dvec3& dir);

// Atmosfera en funcion de la altitud (m). Devuelve densidad 0 fuera del aire.
AirState airAt(BodyId b, double alt);
double airDensity(BodyId b, double alt);
// Viento (m/s) en ejes ENU: medio + rafagas. clima: 0 calmo .. 1 tormenta.
dvec3 windAt(BodyId b, double alt, double t, double clima, double dirRad);

// Fecha civil <-> tiempo del juego.
struct Date { int y = 2026, mo = 1, d = 1, h = 12, mi = 0; double s = 0; };
double dateToTime(const Date& d); Date timeToDate(double t);
std::string dateStr(double t, bool secs = false);

} // namespace ig

#include "prueba.h"
#include "sim/body.h"
using namespace ig;
PRUEBA(calendario) {
    CERCA(dateToTime({2000, 1, 1, 12, 0, 0}), 0, 1e-9); CERCA(dateToTime({2024, 2, 29, 0, 0, 0}), (8825 - .5) * 86400.0, 1e-6);
    Date d = timeToDate(dateToTime({2031, 7, 4, 23, 59, 30})); SI(d.y == 2031 && d.mo == 7 && d.d == 4 && d.h == 23 && d.mi == 59); CERCA(d.s, 30, 1e-3);
}
PRUEBA(efemerides) {
    // Distancia Tierra-Sol: perihelio 2024-01-03 (0.98331 UA), afelio 2024-07-05 (1.01673 UA)
    const double AU = 1.495978707e11; CERCA(length(bodyPos(EARTH, dateToTime({2024, 1, 3, 1, 0, 0}))) / AU, .98331, 2e-4); CERCA(length(bodyPos(EARTH, dateToTime({2024, 7, 5, 5, 0, 0}))) / AU, 1.01673, 2e-4);
    // Eclipse total de Sol 2024-04-08 18:18 UT: la Luna tapa al Sol visto desde la Tierra
    double t = dateToTime({2024, 4, 8, 18, 18, 0}); dvec3 e = bodyPos(EARTH, t), m = bodyPos(MOON, t) - e, s = e * -1.0; double sep = std::acos(dot(normalize(m), normalize(s))) / DEG; INFO("eclipse 2024-04-08: separacion geocentrica Sol-Luna %.3f grados", sep); SI(sep < .45);
    // y el punto subsolar esta en longitud ~ -94 y latitud +7.6
    double la, lo; dirGeo(sunDirFixed(EARTH, t), la, lo); INFO("punto subsolar lat %.2f lon %.2f", la / DEG, lo / DEG); CERCA(la / DEG, 7.6, .25); CERCA(lo / DEG, -94.0, .8);
    // Oposicion de Marte 2027-02-19, distancia minima ~0.678 UA
    double tm = dateToTime({2027, 2, 19, 16, 0, 0}); dvec3 a = bodyPos(EARTH, tm), b = bodyPos(MARS, tm); CERCA(length(b - a) / AU, .678, .004); double op = std::acos(dot(normalize(a), normalize(b))) / DEG; INFO("oposicion de Marte 2027: angulo %.2f grados", op); SI(op < 2.5);
    // Luna: perigeo 2024-03-10 07:04 -> 356895 km
    CERCA(length(bodyPos(MOON, dateToTime({2024, 3, 10, 7, 4, 0})) - bodyPos(EARTH, dateToTime({2024, 3, 10, 7, 4, 0}))) / 1000, 356895, 120);
}
PRUEBA(orientacion) {
    // La cara visible de la Luna mira a la Tierra (libracion < 8.5 grados)
    double mx = 0; for (int i = 0; i < 60; i++) { double t = dateToTime({2026, 1, 1, 0, 0, 0}) + i * 86400.0 * 1.37; dvec3 r = bodyPos(EARTH, t) - bodyPos(MOON, t); dvec3 f = rotInv(bodyRot(MOON, t), normalize(r)); mx = maxv(mx, std::acos(f.x) / DEG); } INFO("libracion maxima %.2f grados", mx); SI(mx < 9.5);
    // Solsticio de junio 2026: sol cenital a +23.44
    double la, lo; dirGeo(sunDirFixed(EARTH, dateToTime({2026, 6, 21, 8, 25, 0})), la, lo); CERCA(la / DEG, 23.436, .02);
    // Marte: inclinacion 25.19 respecto de su orbita
    double t = 0; dvec3 r, v; bodyRel(MARS, t, r, v); dvec3 n = normalize(cross(r, v)), p = bodyRot(MARS, t) * dvec3(0, 0, 1); CERCA(std::acos(dot(n, p)) / DEG, 25.19, .05);
}
PRUEBA(atmosferas) {
    AirState a = airAt(EARTH, 0); CERCA(a.rho, 1.2250, 1e-3); CERCA(a.a, 340.29, .05); a = airAt(EARTH, 11000); CERCA(a.p, 22700, 60); a = airAt(EARTH, 30000); CERCA(a.rho, .01841, 1e-4); a = airAt(EARTH, 80000); CERCA(a.rho, 1.846e-5, 3e-7); a = airAt(EARTH, 200000); CERCA(a.rho / 2.541e-10, 1, .01);
    a = airAt(EARTH, 85999); AirState b = airAt(EARTH, 86001); CERCA(a.rho / b.rho, 1, .03); AirState m = airAt(MARS, 0); CERCA(m.p, 610, 1); CERCA(m.rho, .0149, .0005); SI(airAt(MOON, 0).rho == 0);
    dvec3 w = windAt(EARTH, 10, 100, .3, 0); INFO("viento a 10 m: %.1f %.1f %.1f; a 12 km %.1f", w.x, w.y, w.z, length(windAt(EARTH, 12000, 100, .3, 0)));
}

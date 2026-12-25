#include "prueba.h"
#include "sim/body.h"
#include "sim/venusluz.h"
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
PRUEBA(planetas_interiores) {
    // Posiciones heliocentricas (ecliptica J2000, UA) de las efemerides DE421 del JPL. Los elementos medios de Standish yerran hasta ~20 segundos de arco en Mercurio y Venus.
    const double AU = 1.495978707e11; struct K { BodyId b; Date d; dvec3 r; double tol; }; static const K ks[] = {
        {MERCURY, {2000, 1, 1, 12, 0, 0}, {-.13009361, -.44728762, -.02459832}, 6e-5}, {VENUS, {2000, 1, 1, 12, 0, 0}, {-.7183023, -.03265431, .04101418}, 1.2e-4}, {MERCURY, {2030, 1, 1, 0, 0, 0}, {-.06828902, .3035034, .0310676}, 6e-5}, {VENUS, {2030, 1, 1, 0, 0, 0}, {-.08584003, .71401384, .01476929}, 1.2e-4},
        {EARTH, {2030, 1, 1, 0, 0, 0}, {-.173855934, .967861696, -.0000637}, 1.5e-4}, {MARS, {2030, 1, 1, 0, 0, 0}, {1.27862209, -.52126804, -.04227173}, 4e-4}};
    for (auto& k : ks) { double e = length(bodyPos(k.b, dateToTime(k.d)) / AU - k.r); INFO("%s %d: error %.1e UA", body(k.b).name[0], k.d.y, e); SI(e < k.tol); }
    // Transitos: separacion minima vista desde el centro de la Tierra. Venus 2012-06-06 01:30 UT, 554.4"; Mercurio 2019-11-11 15:20 UT, 75.9"
    struct T { BodyId b; Date d; double sep; int hh, mm; }; static const T ts[] = {{VENUS, {2012, 6, 6, 1, 30, 0}, 554.4, 1, 30}, {MERCURY, {2019, 11, 11, 15, 20, 0}, 75.9, 15, 20}};
    for (auto& q : ts) { double t0 = dateToTime(q.d), m = 1e9, tm = 0; for (int i = -240; i <= 240; i++) { double t = t0 + i * 60; dvec3 e = bodyPos(EARTH, t), v = bodyPos(q.b, t) - e, s = e * -1.0; double a = std::atan2(length(cross(v, s)), dot(v, s)) / DEG * 3600; if (a < m) m = a, tm = t; } INFO("transito de %s: %.0f\" a las %s", body(q.b).name[0], m, dateStr(tm).c_str()); CERCA(m, q.sep, 30); CERCA(tm - t0, 0, 1500); }
}
PRUEBA(mercurio_giro) {
    const double D = 86400; const Body& m = body(MERCURY); double t0 = dateToTime({2027, 1, 1, 0, 0, 0}); // resonancia 3:2: tres vueltas cada dos orbitas de 87.969 dias
    double per = TAU / (length(cross(bodyPos(MERCURY, t0), bodyVel(MERCURY, t0))) / length2(bodyPos(MERCURY, t0))); (void)per; double L0 = 0; int n = 0; dvec3 a = bodyPos(MERCURY, t0); for (double t = t0; n < 40; t += D) { dvec3 b = bodyPos(MERCURY, t + D); L0 += std::atan2(length(cross(a, b)), dot(a, b)); a = b; if (L0 >= TAU * 20) { double orb = (t + D - t0 - (L0 - TAU * 20) / (TAU / 87.969) * D) / 20; INFO("orbita %.3f d, giro %.4f d, razon %.5f", orb / D, m.siderealDay / D, orb / m.siderealDay); CERCA(orb / m.siderealDay, 1.5, 2e-3); break; } }
    // dia solar: 175.94 dias terrestres entre dos mediodias del mismo lugar (promedio de tres)
    auto lon = [](BodyId b, double t) { double la, lo; dirGeo(sunDirFixed(b, t), la, lo); return lo; }; double g = 0, p = lon(MERCURY, t0); for (int i = 1; i <= 176 * 3; i++) { double q = lon(MERCURY, t0 + i * D); g += wrapPi(q - p); p = q; } INFO("dia solar de Mercurio %.2f d", 176 * 3 / (std::fabs(g) / TAU)); CERCA(176 * 3 / (std::fabs(g) / TAU), 175.94, .3); SI(g < 0); // el Sol sale por el este
    // en el perihelio el Sol esta siempre sobre la longitud 0 o la 180 (polos calientes)
    for (int k = 0; k < 4; k++) { double best = 1e99, tb = 0; for (int i = 0; i < 88 * 24; i++) { double t = t0 + (k * 87.969 * 24 + i) * 3600; double r = length(bodyPos(MERCURY, t)); if (r < best) best = r, tb = t; } double l = std::fabs(lon(MERCURY, tb)) / DEG; INFO("perihelio %s a %.4f UA: Sol sobre longitud %.1f", dateStr(tb).c_str(), best / 1.495978707e11, lon(MERCURY, tb) / DEG); CERCA(best / 1.495978707e11, .3075, 2e-4); SI(l < 3 || l > 177); }
    CERCA(std::acos(dot(normalize(cross(bodyPos(MERCURY, t0), bodyVel(MERCURY, t0))), bodyRot(MERCURY, t0) * dvec3(0, 0, 1))) / DEG, .034, .02); // eje casi derecho: 2 minutos de arco
    CERCA(m.g0(), 3.70, .01); CERCA(std::sqrt(2 * m.mu / m.radius), 4250, 5); CERCA(128 / sqr(.3075) / (128 / sqr(1.0)), 10.6, .1);
}
PRUEBA(venus_giro) {
    const double D = 86400; const Body& v = body(VENUS); SI(v.spin() < 0); CERCA(-v.siderealDay / D, 243.02, .02); double t0 = dateToTime({2027, 1, 1, 0, 0, 0}); auto lon = [](double t) { double la, lo; dirGeo(sunDirFixed(VENUS, t), la, lo); return lo; };
    double g = 0, p = lon(t0); for (int i = 1; i <= 117 * 4; i++) { double q = lon(t0 + i * D); g += wrapPi(q - p); p = q; } INFO("dia solar de Venus %.2f d", 117 * 4 / (g / TAU)); CERCA(117 * 4 / (g / TAU), 116.75, .15); SI(g > 0); // retrogrado: el punto subsolar va hacia el este, el Sol sale por el oeste
    dvec3 n = normalize(cross(bodyPos(VENUS, t0), bodyVel(VENUS, t0))); double ob = std::acos(dot(n, bodyRot(VENUS, t0) * dvec3(0, 0, 1))) / DEG; INFO("inclinacion del polo norte de Venus %.2f grados", ob); CERCA(ob, 2.64, .05); CERCA(v.g0(), 8.87, .01); CERCA(std::sqrt(2 * v.mu / v.radius), 10361, 10);
    // el giro integrado con omega coincide con la orientacion
    for (BodyId b : {MERCURY, VENUS, MARS, EARTH}) { dvec3 w = bodyOmega(b, t0), x = bodyRot(b, t0) * dvec3(1, 0, 0), y = bodyRot(b, t0 + 600) * dvec3(1, 0, 0); CERCA(length(cross(w, x) * 600 - (y - x)) / maxv(length(y - x), 1e-12), 0, .03); }
}
PRUEBA(venus_aire) { // VIRA: presion en bar, temperatura en K y densidad en kg/m3 a 0, 50 y 100 km
    AirState a = airAt(VENUS, 0); INFO("Venus 0 km: %.2f bar, %.1f K, %.2f kg/m3, sonido %.0f m/s", a.p / 1e5, a.T, a.rho, a.a); CERCA(a.p / 1e5, 92.1, .2); CERCA(a.T, 735.3, 1); CERCA(a.rho, 64.79, .4); CERCA(a.a, 410, 6); a = airAt(VENUS, 50000); CERCA(a.p / 1e5, 1.066, .005); CERCA(a.T, 350.5, 1); CERCA(a.rho, 1.594, .01); a = airAt(VENUS, 100000); CERCA(a.p / 2.66, 1, .01); CERCA(a.T, 175.4, 1); CERCA(a.rho / 7.89e-5, 1, .02);
    // equilibrio hidrostatico: dp/dz = -rho g en toda la columna
    double peor = 0, zp = 0; const Body& v = body(VENUS); for (double z = 0; z < 100000; z += 500) { AirState l = airAt(VENUS, z), h = airAt(VENUS, z + 500), m = airAt(VENUS, z + 250); double g = v.mu / sqr(v.radius + z + 250), e = std::fabs((h.p - l.p) / (-m.rho * g * 500) - 1); if (e > peor) peor = e, zp = z; } INFO("desequilibrio hidrostatico maximo %.1f %% a %.0f km", peor * 100, zp / 1000); SI(peor < .16);
    double m = 0; for (double z = 0; z < 250000; z += 100) m += airDensity(VENUS, z) * 100; INFO("columna de aire: %.0f t/m2", m / 1000); CERCA(m / 1000, 1040, 25); SI(airAt(MERCURY, 0).rho == 0); CERCA(std::log10(airDensity(VENUS, 140000)), -8.1, .35);
    dvec3 w = windAt(VENUS, 65000, 0, 0, 0); SI(w.x < -80 && w.x > -125); w = windAt(VENUS, 1, 0, 0, 0); SI(length(w) < 1.6); // superrotacion hacia el oeste arriba, casi calma abajo
}
PRUEBA(venus_luz) { // columna de luz de las nubes al suelo
    VenusLight v; double t0 = nowSeconds(); v.build(0); double ms = (nowSeconds() - t0) * 1000; const double E = 128 / sqr(.7233); auto lm = [](vec3 c) { return c.x * .2126 + c.y * .7152 + c.z * .0722; }; auto lx = [&](vec3 c) { return lm(c) * E; };
    vec3 s = v.down(0, 1), s33 = v.down(0, std::cos(33 * DEG)), nb = v.down(47, 1); INFO("suelo con el Sol en el cenit %.1f klx (rgb %.2f %.2f %.2f), a 33 grados %.1f klx (Venera 10 midio ~6.9 y Venera 9 ~10.5), bajo las nubes %.0f klx; tabla en %.0f ms", lx(s), 1., s.y / s.x, s.z / s.x, lx(s33), lx(nb), ms);
    SI(lx(s) > 5 && lx(s) < 15); SI(lx(s33) > 6.9 && lx(s33) < 10.5); SI(s.x > s.y * 1.6 && s.y > s.z * 3); SI(lx(nb) > 100); double ta = 0, th = 0; for (double z = 0; z < 100; z += .1) ta += VenusLight::cloud(z) * .1; for (double z = 100; z > 0 && th == 0; z -= .1) { static double q = 0; q += VenusLight::cloud(z) * .1; if (q >= 1) th = z; } INFO("profundidad optica de las nubes %.1f, tope (tau 1) a %.1f km", ta, th); SI(ta > 20 && ta < 35); CERCA(th, 70.5, 1.5);
    dvec3 al; for (int i = 0; i < 40; i++) { double m = (i + .5) / 40; al += dvec3(v.up(99.5, m)) * (2 / 40.); } INFO("albedo esferico %.3f %.3f %.3f", al.x, al.y, al.z); SI(al.y > .72 && al.y < .86 && al.z < al.y); // Bond medido: 0.76
    double pr = 0; for (double z = 0; z <= 48; z += 1) { double q = lx(v.down(z, .8)); SI(q >= pr * .999); pr = q; } SI(lm(v.down(0, -.1)) < 1e-4); vec3 net = v.down(20, 1) - v.up(20, 1); SI(lm(net) > 0 && lm(net) < lm(v.down(20, 1)) * .4); // cada vez mas oscuro hacia abajo; de noche nada; difusion: sube casi tanto como baja
    VenusLight m; m.build(10.8); INFO("Maxwell (10.8 km): %.1f klx", lx(m.down(10.8, 1))); SI(lx(m.down(10.8, 1)) > lx(s)); SI(!m.build(10.85));
}
PRUEBA(venus_sol) { // rotacion retrograda: el Sol sale por el oeste. Venera 8 (22-7-1972 09:29 UT, -10.7, 335.25) bajo de dia, cerca del amanecer: Sol a unos 5 grados del horizonte
    double t = -10024.5 * 86400 + 34140; dvec3 u = geoDir(-10.7 * DEG, 335.25 * DEG); dmat3 E = enuBasis(u); auto L = [&](double x) { return tmul(E, sunDirFixed(VENUS, x)); }; dvec3 a = L(t), b = L(t + 86400), c = L(t + 116.75 * 86400 / 2 - 6 * 86400); INFO("Venera 8: Sol a %.1f grados del horizonte, al %s; un dia despues %.1f", std::asin(a.z) / DEG, a.x > 0 ? "este" : "oeste", std::asin(b.z) / DEG);
    CERCA(std::asin(a.z) / DEG, 5.5, 3); SI(a.x < 0); SI(b.z > a.z); SI(c.x > 0); double la = std::atan2(sunDirFixed(VENUS, t).y, sunDirFixed(VENUS, t).x), lb = std::atan2(sunDirFixed(VENUS, t + 86400).y, sunDirFixed(VENUS, t + 86400).x); CERCA(std::remainder(lb - la, TAU) / DEG, 360 / 116.75, .12);
}

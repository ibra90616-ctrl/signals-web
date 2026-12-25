// Pruebas del mapa: camara, conicas en pantalla, recorte, maxima cercania y planificador. No usan graficos.
#include "prueba.h"
#include "game/map_plan.cpp"   // el mapa vive en el motor, que las pruebas no enlazan: se compila aca
using namespace ig; using namespace ig::mapa;

static void circ(double alt, double inc, double ph, dvec3& r, dvec3& v, BodyId b = EARTH) { const Body& B = body(b); double R = B.radius + alt, V = circularV(B.mu, R); dvec3 u(std::cos(ph), std::sin(ph) * std::cos(inc), std::sin(ph) * std::sin(inc)), w(-std::sin(ph), std::cos(ph) * std::cos(inc), std::cos(ph) * std::sin(inc)); r = u * R; v = w * V; }

PRUEBA(mapa_conica) {
    Rng g(5); double er = 0, et = 0, ei = 0; int n = 0; for (int i = 0; i < 600; i++) { double mu = body(EARTH).mu; dvec3 a = g.dir() * g.range(6.6e6, 3e8), b = g.dir() * (std::sqrt(2 * mu / length(a)) * g.range(.15, 1.8)); Conic c = conic(EARTH, 100, INFINITY, a, b); if (!c.ok || std::fabs(c.e - 1) < 1e-4) continue; n++;
        er = maxv(er, length(c.at(c.n0) - a) / length(a)); double dt = c.e < 1 ? g.range(0, 2.7) * c.T : g.range(0, 4e5); dvec3 p, q; kepler(mu, a, b, dt, p, q); double nu = c.nuAt(100 + dt); et = maxv(et, length(c.at(nu) - p) / length(p)); er = maxv(er, length(c.vel(nu) - q) / length(q)); ei = maxv(ei, std::fabs(c.timeAt(nu) - 100 - dt) / maxv(1., dt)); }
    INFO("%d conicas: estado inicial y velocidad %.1e, propagada %.1e, tiempo ida y vuelta %.1e", n, er, et, ei); SI(n > 500); SI(er < 1e-5); SI(et < 1e-5); SI(ei < 1e-7);
    dvec3 r, v; circ(400e3, .9, 1, r, v); v *= 1.05; Conic c = conic(EARTH, 0, 0, r, v, true); SI(c.closed); CERCA(c.at(0).x * 0 + length(c.at(0)), c.rp, 1); CERCA(length(c.at(PI)), c.ra, 1); double t = c.pass(PI, 3.3 * c.T); SI(t >= 3.3 * c.T && t < 4.3 * c.T); CERCA(length(c.at(c.nuAt(t))), c.ra, 10);
}
PRUEBA(mapa_linea) {   // la linea dibujada no se aparta de la curva, y se corta bien contra el plano cercano
    dvec3 r, v; circ(400e3, .9, 1, r, v); v *= 1.3; Conic c = conic(EARTH, 0, 0, r, v, true); Rng g(8); size_t mx = 0; double worst = 0; int near = 0;
    for (int k = 0; k < 200; k++) {
        Cam m; m.F = 1303; dvec3 d = g.dir(); m.pos = d * std::exp(g.range(std::log(6.9e6), std::log(9e8))); m.z = normalize(d * -1.0 + g.dir() * .35); m.x = normalize(cross(m.z, anyPerp(m.z))); m.y = cross(m.x, m.z); m.zn = 1e3; Ball b{{0, 0, 0}, body(EARTH).radius}; Trace t; Tracer w{m, c, {0, 0, 0}, &b, 1, .35, 1920, 1080, 10, t}; w.run(c.n0, c.n1, 32); mx = maxv(mx, t.p.size());
        for (int i = 0; i < 90; i++) { double nu = g.range(c.n0, c.n1); vec2 s; if (!m.proj(c.at(nu), s) || s.x < 0 || s.y < 0 || s.x > 1920 || s.y > 1080) continue; float e = 1e9f; for (int q = 0; q < t.runs(); q++) for (int j = t.from(q); j + 1 < t.to(q); j++) { vec2 A = t.p[(size_t)j].s, B = t.p[(size_t)j + 1].s, D = B - A; double l = dot(dvec2(D), dvec2(D)), u = l > 0 ? clampv(dot(dvec2(s - A), dvec2(D)) / l, 0., 1.) : 0; e = minv(e, (float)length(dvec2(s) - (dvec2(A) + dvec2(D) * u))); } worst = maxv(worst, (double)e); near++; }
        Hit h = nearest(t, {960, 540}); if (h.d < 1e8f) { sharpen(m, c, {0, 0, 0}, {960, 540}, h, .05); vec2 s; SI(m.proj(c.at(h.nu), s)); }
    }
    INFO("%d puntos: apartamiento maximo %.2f, hasta %zu puntos por orbita", near, worst, mx); SI(near > 3000); SI(worst < 1.5); SI(mx < 700);
    Cam m; m.pos = {0, -2e7, 0}; m.F = 1000; Ball b{{0, 0, 0}, 6.371e6}; SI(hidden(m, {0, 1e7, 0}, &b, 1)); SI(!hidden(m, {0, -1e7, 0}, &b, 1)); SI(!hidden(m, {1.3e7, 1e7, 0}, &b, 1)); CERCA(raySphere(m.pos, m.z, {0, 0, 0}, 6.371e6), 2e7 - 6.371e6, 1);
    vec2 a(-100, 50), z(300, 50); SI(clipSeg(a, z, 0, 0, 200, 100)); CERCA(a.x, 0, 1e-3); CERCA(z.x, 200, 1e-3); a = {-50, -50}; z = {-10, 300}; SI(!clipSeg(a, z, 0, 0, 200, 100)); float ph = 0, tot = 0; int nd = 0; dashes({0, 0}, {100, 0}, 6, 4, ph, [&](vec2 p, vec2 q) { tot += q.x - p.x; nd++; }); CERCA(tot, 60, .1); SI(nd == 10); dashes({0, 0}, {3, 0}, 6, 4, ph, [&](vec2 p, vec2 q) { tot += q.x - p.x; }); CERCA(tot, 63, .1);
}
PRUEBA(mapa_relacion) {
    dvec3 r, v, a, b; circ(400e3, 0, 0, r, v); circ(400e3, .3, .2, a, b); Conic c = conic(EARTH, 0, 0, r, v, true), d = conic(EARTH, 0, 0, a, b, true); double an = 0, dn = 0, ang = 0; SI(planeNodes(c, d.W, an, dn, ang)); CERCA(ang, .3, 1e-9); dvec3 p = c.at(an), q = c.vel(an); CERCA(dot(p, d.W) / length(p), 0, 1e-9); SI(dot(q, d.W) > 0); SI(dot(c.vel(dn), d.W) < 0);
    auto fa = [&](double t, dvec3& x, dvec3& y) { c.state(t, x, y); }; auto fb = [&](double t, dvec3& x, dvec3& y) { d.state(t, x, y); }; Near n = closest(fa, fb, 0, 2 * c.T, 100); double best = 1e30; for (int i = 0; i < 20000; i++) { dvec3 x, y, z, w; fa(2 * c.T * i / 20000, x, y); fb(2 * c.T * i / 20000, z, w); best = minv(best, length(x - z)); } INFO("maxima cercania %.1f km a %.0f m/s (a mano %.1f km)", n.d / 1e3, n.v, best / 1e3); CERCA(n.d, best, 2e3);
}
PRUEBA(mapa_maniobras) {   // una maniobra 25 vueltas adelante tiene que aparecer igual, y dar el mismo resultado
    dvec3 r, v; circ(400e3, .9, 1, r, v); double mu = body(EARTH).mu; Elements e = elements(mu, r, v); double t0 = dateToTime({2027, 4, 10, 14, 0, 0}); Maneuver a, b; a.t = t0 + 25.4 * e.period; a.dv = {120, 0, 0}; b.t = a.t + .5 * e.period * 1.02; b.dv = {110, 5, 0};
    Course c = course(EARTH, t0, r, v, {a, b}, 12, 5 * 86400.); SI(c.nodes.size() == 2 && c.nodes[0].ok && c.nodes[1].ok); dvec3 p, q; kepler(mu, r, v, a.t - t0, p, q); CERCA(length(c.nodes[0].r - p), 0, 1); Elements f = elements(mu, c.nodes[1].r, c.nodes[1].w); INFO("tramos %zu, orbita final %.0f x %.0f km", c.legs.size(), (f.ra - body(EARTH).radius) / 1e3, (f.rp - body(EARTH).radius) / 1e3); SI(f.rp > e.rp + 1e5); int last = -9; for (auto& g : c.legs) last = g.node; SI(last == 1);
}
PRUEBA(mapa_lambert_vueltas) {
    double mu = body(EARTH).mu; Rng g(4); int n = 0; double er = 0; for (int i = 0; i < 600; i++) { dvec3 a, u, c, w; circ(g.range(2e5, 9e5), .5, g.range(0, 6), a, u); circ(g.range(2e5, 9e5), .52, g.range(0, 6), c, w); int N = g.irange(1, 5); double tof = 5600 * g.range(N + .2, N + 1.4); dvec3 x, y, p, q; if (!lambertN(mu, a, c, tof, cross(a, u), N, g.chance(.5), x, y)) continue; n++; kepler(mu, a, x, tof, p, q); double T = elements(mu, a, x).period; if (T > tof) SI(false); er = maxv(er, length(p - c) / length(c)); } INFO("%d casos, error %.1e", n, er); SI(n > 150); SI(er < 1e-5);
}
PRUEBA(mapa_encuentro) {
    double t0 = dateToTime({2027, 4, 10, 14, 0, 0}), mu = body(EARTH).mu; struct K { const char* n; double h1, h2, di, ph, lim; } ks[] = {{"misma orbita, 100 grados adelante", 400e3, 400e3, 0, 1.75, 330}, {"mas alto", 220e3, 420e3, .003, .8, 260}, {"geoestacionaria", 250e3, 35.786e6, .0, 2, 4100}, {"muy cerca", 400e3, 400.1e3, .0002, .002, 40}};
    for (auto& k : ks) { dvec3 r, v, a, b; circ(k.h1, .9, 0, r, v); circ(k.h2, .9 + k.di, k.ph, a, b); double c0 = nowSeconds(); Meet m; bool ok = meet(EARTH, t0, r, v, a, b, false, m); double ms = (nowSeconds() - c0) * 1000; SI(ok); if (!ok) continue; Course c = course(EARTH, t0, r, v, m.mv, 12, 86400.); SI(c.nodes[1].ok); dvec3 p, q; kepler(mu, a, b, m.tMeet - t0, p, q); INFO("%s: %.0f m/s en %.1f h, queda a %.0f m (%.0f ms)", k.n, m.dv, (m.tMeet - t0) / 3600, length(c.nodes[1].r - p), ms); SI(length(c.nodes[1].r - p) < 200); SI(length(c.nodes[1].w - q) < 1); SI(m.dv < k.lim); }
}
static void trip(const char* nm, BodyId from, BodyId to, const dvec3& r, const dvec3& v, double lim) {
    double t0 = dateToTime({2027, 4, 10, 14, 0, 0}); TripReq q; q.b = from; q.to = to; q.t = t0; q.r = r; q.v = v; q.orbit = true; TripMap m; double c0 = nowSeconds(); bool ok = tripMap(q, m); double c1 = nowSeconds(); SI(ok); if (!ok) return; int i, j; m.best(false, i, j); TripPlan p; bool k = tripPlan(q, m.kind, m.date(i), m.tof(j), parkAlt(to), true, p); double c2 = nowSeconds();
    INFO("%s: grilla %.0f m/s; maniobra %s %.0f m/s, sale en %.1f dias, llega en %.1f, pasa a %.0f km, frenar %.0f m/s (%.0f + %.0f ms)", nm, m.cost(i, j, false), k ? "bien" : "NO", length(p.mv.dv), (p.mv.t - t0) / 86400, (p.tArr - t0) / 86400, p.alt / 1e3, p.dvArr, (c1 - c0) * 1e3, (c2 - c1) * 1e3); SI(k); SI(length(p.mv.dv) < lim); CERCA(p.alt, parkAlt(to), 60e3);
}
PRUEBA(mapa_viajes) {
    dvec3 r, v; circ(300e3, .55, 1, r, v); trip("Tierra a Luna", EARTH, MOON, r, v, 3400); trip("Tierra a Marte", EARTH, MARS, r, v, 4700); trip("Tierra a Venus", EARTH, VENUS, r, v, 4700); trip("Tierra a Mercurio", EARTH, MERCURY, r, v, 7500); circ(100e3, .3, 1, r, v, MARS); trip("Marte a Tierra", MARS, EARTH, r, v, 3800);
    dvec3 p = bodyPos(EARTH, dateToTime({2027, 4, 10, 14, 0, 0})), u = bodyVel(EARTH, dateToTime({2027, 4, 10, 14, 0, 0})); trip("Sol a Marte", SUN, MARS, p * 1.1, u * .97, 9000);
}
PRUEBA(mapa_vuelta) {   // de la Luna a la Tierra, apuntando a reentrar
    dvec3 r, v; circ(100e3, .2, 1, r, v, MOON); double t0 = dateToTime({2027, 4, 10, 14, 0, 0}); TripReq q; q.b = MOON; q.to = EARTH; q.t = t0; q.r = r; q.v = v; q.orbit = true; TripMap m; double c0 = nowSeconds(); SI(tripMap(q, m)); int i, j; SI(m.best(false, i, j)); TripPlan p; bool k = tripPlan(q, m.kind, m.date(i), m.tof(j), entryAlt(EARTH), true, p); INFO("grilla %.0f, maniobra %s %.0f m/s, sale en %.1f dias, llega en %.1f, perigeo %.1f km (%.0f ms)", m.cost(i, j, false), k ? "bien" : "NO", length(p.mv.dv), (p.mv.t - t0) / 86400, (p.tArr - t0) / 86400, p.alt / 1e3, (nowSeconds() - c0) * 1e3); SI(k); SI(length(p.mv.dv) < 1100); CERCA(p.alt, entryAlt(EARTH), 8e3);
}
PRUEBA(mapa_retoque) {   // a mitad de camino, corrige una salida imperfecta
    dvec3 r, v; circ(300e3, .55, 1, r, v); double t0 = dateToTime({2027, 4, 10, 14, 0, 0}); TripReq q; q.b = EARTH; q.to = MOON; q.t = t0; q.r = r; q.v = v; q.orbit = true; TripMap m; SI(tripMap(q, m)); int i, j; m.best(false, i, j); TripPlan p; SI(tripPlan(q, m.kind, m.date(i), m.tof(j), 100e3, true, p)); Maneuver mv = p.mv; mv.dv.x += 1.5; Course c = course(EARTH, t0, r, v, {mv}, 10, 20 * 86400.); SI(c.nodes[0].ok); dvec3 a, b; double t1 = mv.t + 20 * 3600; kepler(body(EARTH).mu, c.nodes[0].r, c.nodes[0].w, t1 - mv.t, a, b);
    TripReq z = q; z.t = t1; z.r = a; z.v = b; TripPlan f; bool k = tripFix(z, t1 + 600, p.tArr, 100e3, f); INFO("retoque %s: %.1f m/s, pasa a %.1f km", k ? "bien" : "NO", length(f.mv.dv), f.alt / 1e3); SI(k); SI(length(f.mv.dv) < 60); CERCA(f.alt, 100e3, 15e3);
}

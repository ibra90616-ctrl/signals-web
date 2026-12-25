#include "game/skyframe.h"

namespace ig {
void skyFrame(FrameDesc& f, Renderer& r, BodyId b, double t) {
    f.body = b; f.time = t; dquat q = bodyRot(b, t); f.bodyRot = q; dvec3 obs = bodyPos(b, t) + q * f.view.pos; f.moonLux = 0;
    if (b == SUN) { f.sunDist = length(obs); f.sun = rotInv(q, obs * (-1 / maxv(f.sunDist, 1.))); f.terrain = false; } else f.sun = sunDirFixed(b, t, &f.sunDist); // en viaje entre planetas el marco es el del Sol
    // Astros: los que se resuelven en el disco van con su cara, su fase y su tamano; los demas, como puntos con su magnitud.
    struct Q { SkyBody s; dvec3 dir; }; Q qs[BODY_COUNT]; int n = 0; const double px = f.view.fov / 1080;
    for (int k = 1; k < BODY_COUNT; k++) { BodyId o = (BodyId)k; if (o == b) continue; dvec3 po = bodyPos(o, t), d = po - obs; double l = length(d), au = length(po) / 1.495978707e11; if (l < body(o).radius * 1.001) continue; Q x; x.dir = d / l; x.s.id = o; x.s.dir = rotInv(q, x.dir); x.s.ang = std::asin(minv(1.0, body(o).radius / l)); x.s.dist = (float)(1 / (au * au));
        if (o == MOON && b == EARTH) { f.moonDir = x.s.dir; double g = PI - std::acos(clampv(dot(x.dir, normalize(po * -1.0)), -1., 1.)), a = std::fabs(g) / DEG; f.moonLux = 2.6e-4 * std::pow(10., -0.4 * (0.026 * a + 4e-9 * a * a * a * a)); }
        if (x.s.ang < px * 1.4) { if (o == MOON) { double c = clampv(dot(x.dir, normalize(po)), -1., 1.), g = std::acos(c) / DEG, m = .21 + 5 * std::log10(l / 1.495978707e11 * au) + .026 * g + 4e-9 * g * g * g * g; r.star(vec3(x.dir), (float)m, .9f); } continue; }
        x.s.toFixed = toMat3(bodyRot(o, t).conj() * q); int i = n++; while (i > 0 && qs[i - 1].s.ang < x.s.ang) { qs[i] = qs[i - 1]; i--; } qs[i] = x; }
    for (int i = 0; i < minv(n, 3); i++) r.add(qs[i].s);
    PlanetDot pd[6]; int m = planetDots(obs, t, pd); for (int i = 0; i < m; i++) { bool ya = false; for (int k = 0; k < n; k++) ya |= dot(pd[i].dir, qs[k].dir) > 1 - 1e-10; if (!ya) r.star(vec3(pd[i].dir), pd[i].mag, pd[i].color.x > pd[i].color.z * 1.15f ? 1.1f : .3f); }
}
double timeForSun(BodyId b, double lat, double lon, double t0, double elev, bool afternoon) {
    dvec3 u = geoDir(lat, lon); auto E = [&](double t) { return std::asin(clampv(dot(sunDirFixed(b, t), u), -1., 1.)); }; double day = b == MOON ? 29.53 * 86400 : b == MARS ? 88775.244 : b == MERCURY ? 176 * 86400. : b == VENUS ? 116.75 * 86400 : 86400, dt = day / 288, best = t0, bd = 1e9; 
    for (int i = 0; i < 288; i++) { double t = t0 + i * dt, a = E(t), c = E(t + dt); if ((c < a) != afternoon) continue; double d = std::fabs(a - elev); if (d < bd) { bd = d; best = t; } } double lo = best - dt, hi = best + dt; for (int i = 0; i < 40; i++) { double m = (lo + hi) / 2; bool up = E(m) < elev; if (afternoon) up = !up; (up ? lo : hi) = m; } double r = (lo + hi) / 2; return std::fabs(E(r) - elev) < .02 ? r : best;
}
} // namespace ig

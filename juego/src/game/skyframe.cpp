#include "game/skyframe.h"

namespace ig {
void skyFrame(FrameDesc& f, Renderer& r, BodyId b, double t) {
    f.body = b; f.time = t; f.sun = sunDirFixed(b, t, &f.sunDist); dquat q = bodyRot(b, t); f.bodyRot = q; dvec3 obs = bodyPos(b, t) + q * f.view.pos; f.moonLux = 0;
    auto other = [&](BodyId o) { dvec3 d = bodyPos(o, t) - obs; double l = length(d); SkyBody s; s.id = o; s.dir = rotInv(q, d / l); s.ang = std::asin(minv(1.0, body(o).radius / l)); dquat qo = bodyRot(o, t); s.toFixed = toMat3(qo.conj() * q);
        dvec3 sd = normalize(bodyPos(o, t) * -1.0); double au = length(bodyPos(o, t)) / 1.495978707e11; s.dist = (float)(1 / (au * au)); if (s.ang > 1.2e-4) r.add(s); return std::pair<dvec3, dvec3>(d / l, sd); };
    if (b == EARTH) { auto m = other(MOON); f.moonDir = rotInv(q, m.first); double c = dot(m.first, m.second), ph = std::acos(clampv(c, -1., 1.)); double g = PI - ph; double a = std::fabs(g) / DEG; f.moonLux = 2.6e-4 * std::pow(10., -0.4 * (0.026 * a + 4e-9 * a * a * a * a)); }
    else if (b == MOON) { auto e = other(EARTH); (void)e; }
    PlanetDot pd[6]; int n = planetDots(obs, t, pd); for (int i = 0; i < n; i++) r.star(vec3(pd[i].dir), pd[i].mag, pd[i].color.x > pd[i].color.z * 1.15f ? 1.1f : .3f);
}
double timeForSun(BodyId b, double lat, double lon, double t0, double elev, bool afternoon) {
    dvec3 u = geoDir(lat, lon); auto E = [&](double t) { return std::asin(clampv(dot(sunDirFixed(b, t), u), -1., 1.)); }; double day = b == MOON ? 29.53 * 86400 : b == MARS ? 88775.244 : b == MERCURY ? 176 * 86400. : b == VENUS ? 116.75 * 86400 : 86400, dt = day / 288, best = t0, bd = 1e9; 
    for (int i = 0; i < 288; i++) { double t = t0 + i * dt, a = E(t), c = E(t + dt); if ((c < a) != afternoon) continue; double d = std::fabs(a - elev); if (d < bd) { bd = d; best = t; } } double lo = best - dt, hi = best + dt; for (int i = 0; i < 40; i++) { double m = (lo + hi) / 2; bool up = E(m) < elev; if (afternoon) up = !up; (up ? lo : hi) = m; } double r = (lo + hi) / 2; return std::fabs(E(r) - elev) < .02 ? r : best;
}
} // namespace ig

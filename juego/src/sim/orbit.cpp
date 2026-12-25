#include "sim/orbit.h"

namespace ig {

static void stumpff(double z, double& c2, double& c3) {
    if (z > 1e-4) { double s = std::sqrt(z); c2 = (1 - std::cos(s)) / z; c3 = (s - std::sin(s)) / (s * z); }
    else if (z < -1e-4) { double s = std::sqrt(-z); c2 = (1 - std::cosh(s)) / z; c3 = (std::sinh(s) - s) / (s * -z); }
    else { c2 = .5 - z / 24 + z * z / 720; c3 = 1. / 6 - z / 120 + z * z / 5040; }
}

bool kepler(double mu, const dvec3& r0, const dvec3& v0, double dt, dvec3& r, dvec3& v) {
    if (dt == 0) { r = r0; v = v0; return true; }
    double R = length(r0), sm = std::sqrt(mu), rv = dot(r0, v0) / sm, al = 2 / R - dot(v0, v0) / mu;
    if (al > 1e-9 / R) { double T = TAU / (sm * al * std::sqrt(al)); if (std::fabs(dt) > T) dt = std::fmod(dt, T); }
    double x;
    if (al > 1e-9 / R) x = sm * dt * al;
    else if (al < -1e-9 / R) { double sg = dt < 0 ? -1 : 1, a = 1 / al; double q = -2 * mu * al * dt / (dot(r0, v0) + sg * std::sqrt(-mu * a) * (1 - R * al)); x = q > 0 ? sg * std::sqrt(-a) * std::log(q) : sm * dt / R; }
    else x = sm * dt / R;
    // La cuenta del tiempo crece siempre con x (su derivada es la distancia), asi que la raiz es unica y queda encerrada entre lo y hi: si el paso de Laguerre-Conway se sale o se desborda (escapes largos), se parte al medio.
    bool ok = false; double c2 = .5, c3 = 1. / 6, z = 0, k = 1 - al * R, lo = dt > 0 ? 0 : -INFINITY, hi = dt > 0 ? INFINITY : 0, ancho = INFINITY; if (!std::isfinite(x) || x * dt <= 0) x = sm * dt / R;
    const double tope = al < 0 ? 600 / std::sqrt(-al) : INFINITY; if (std::fabs(x) > tope) x = dt > 0 ? tope : -tope;
    for (int i = 0; i < 200; i++) {
        z = al * x * x; stumpff(z, c2, c3);
        double F = rv * x * x * c2 + k * x * x * x * c3 + R * x - sm * dt, d = rv * x * (1 - z * c3) + k * x * x * c2 + R, dd = rv * (1 - z * c2) + k * x * (1 - z * c3); if (!std::isfinite(F)) F = x > 0 ? INFINITY : -INFINITY; if (F > 0) hi = minv(hi, x); else lo = maxv(lo, x); if (F == 0) { ok = true; break; }
        double s = std::sqrt(std::fabs(16 * d * d - 20 * F * dd)), dx = -5 * F / (d + (d < 0 ? -s : s)), y = x + dx; if (al < 0) { const double G = std::fabs(F + sm * dt), H = sm * std::fabs(dt); if (G > 8 * H) y = x - (x > 0 ? 1 : -1) * std::log(G / H) / std::sqrt(-al), dx = y - x; }   // muy pasado: ahi la cuenta es una exponencial y se vuelve de un salto
        bool parte = false; if (i % 4 == 3) { parte = hi - lo > ancho * .5; ancho = hi - lo; } if (parte || !std::isfinite(y) || y <= lo || y >= hi) { y = std::isfinite(lo) && std::isfinite(hi) ? (lo + hi) / 2 : x * 2; dx = y - x; } x = y;
        if (std::fabs(dx) <= 1e-13 * maxv(1., std::fabs(x)) || (i > 40 && std::fabs(dx) <= 1e-12 * std::fabs(x))) { ok = true; break; }
    }
    z = al * x * x; stumpff(z, c2, c3); double f = 1 - x * x / R * c2, g = dt - x * x * x / sm * c3; r = r0 * f + v0 * g; double rm = length(r), fd = sm / (rm * R) * x * (z * c3 - 1), gd = 1 - x * x / rm * c2; v = r0 * fd + v0 * gd; return ok;
}

Elements elements(double mu, const dvec3& r, const dvec3& v) {
    Elements o; double R = length(r), V2 = dot(v, v); o.hv = cross(r, v); o.h = length(o.hv); o.ev = cross(v, o.hv) / mu - r / R; o.e = length(o.ev); o.energy = V2 / 2 - mu / R; o.p = o.h * o.h / mu; o.a = std::fabs(o.energy) > 1e-12 ? -mu / (2 * o.energy) : INFINITY;
    o.rp = o.p / (1 + o.e); o.ra = o.e < 1 ? o.a * (1 + o.e) : INFINITY; o.period = o.e < 1 ? TAU * std::sqrt(o.a * o.a * o.a / mu) : INFINITY;
    dvec3 n(-o.hv.y, o.hv.x, 0); double N = length(n), H = maxv(o.h, 1e-300); o.inc = std::acos(clampv(o.hv.z / H, -1., 1.)); bool eq = N < 1e-9 * H, ci = o.e < 1e-9; dvec3 hu = o.hv / H; dvec3 nn = eq ? dvec3(1, 0, 0) : n / N;
    o.raan = eq ? 0 : wrapTau(std::atan2(n.y, n.x)); dvec3 m = cross(hu, nn); if (eq) m = normalize(cross(hu, nn)); dvec3 pe = ci ? nn : o.ev / o.e, qe = cross(hu, pe); o.argp = ci ? 0 : wrapTau(std::atan2(dot(o.ev, m), dot(o.ev, nn))); o.nu = std::atan2(dot(r, qe), dot(r, pe)); return o;
}
void fromElements(double mu, const Elements& o, dvec3& r, dvec3& v) {
    double p = o.a != 0 && std::isfinite(o.a) ? o.a * (1 - o.e * o.e) : o.p, R = p / (1 + o.e * std::cos(o.nu)), s = std::sqrt(mu / p); double cO = std::cos(o.raan), sO = std::sin(o.raan), cw = std::cos(o.argp), sw = std::sin(o.argp), ci = std::cos(o.inc), si = std::sin(o.inc);
    dvec3 P(cO * cw - sO * sw * ci, sO * cw + cO * sw * ci, sw * si), Q(-cO * sw - sO * cw * ci, -sO * sw + cO * cw * ci, cw * si); r = P * (R * std::cos(o.nu)) + Q * (R * std::sin(o.nu)); v = P * (-s * std::sin(o.nu)) + Q * (s * (o.e + std::cos(o.nu)));
}
double circularV(double mu, double r) { return std::sqrt(mu / r); }

// Tiempo desde el periapsis hasta la anomalia verdadera nu (-pi..pi).
static double fromPeri(double mu, const Elements& o, double nu) {
    if (std::fabs(o.e - 1) < 1e-8) { double D = std::tan(nu / 2); return .5 * std::sqrt(o.p * o.p * o.p / mu) * (D + D * D * D / 3); }
    if (o.e < 1) { double E = 2 * std::atan2(std::sqrt(1 - o.e) * std::sin(nu / 2), std::sqrt(1 + o.e) * std::cos(nu / 2)); return (E - o.e * std::sin(E)) * std::sqrt(o.a * o.a * o.a / mu); }
    double u = std::sqrt((o.e - 1) / (o.e + 1)) * std::tan(nu / 2); if (std::fabs(u) >= 1) return u > 0 ? INFINITY : -INFINITY; double F = 2 * std::atanh(u); return (o.e * std::sinh(F) - F) * std::sqrt(-o.a * o.a * o.a / mu);
}
double timeBetween(double mu, const Elements& o, double n0, double n1) { double d = fromPeri(mu, o, wrapPi(n1)) - fromPeri(mu, o, wrapPi(n0)); if (o.e < 1) { d = std::fmod(d, o.period); if (d < 0) d += o.period; } return d; }
double timeToRadius(double mu, const dvec3& r, const dvec3& v, double R, bool out) {
    Elements o = elements(mu, r, v); if (o.e < 1e-9) return NAN; double c = (o.p / R - 1) / o.e; if (c < -1 || c > 1) return NAN; double n = std::acos(c); double t = timeBetween(mu, o, o.nu, out ? n : -n); return t < 0 || !std::isfinite(t) ? NAN : t;
}

// ---------- Lambert ----------
static double hyp2(double z) { double S = 1, C = 1; for (int j = 0; j < 200; j++) { C *= (3. + j) * (1. + j) / (2.5 + j) * z / (j + 1); S += C; if (std::fabs(C) < 1e-13) break; } return S; }
static double x2tof(double x, double la) {
    double d = std::fabs(x - 1), l2 = la * la;
    if (d < .2 && d > .01) {
        double a = 1 / (1 - x * x); if (a > 0) { double al = 2 * std::acos(x), be = 2 * std::asin(std::sqrt(l2 / a)); if (la < 0) be = -be; return a * std::sqrt(a) * ((al - std::sin(al)) - (be - std::sin(be))) / 2; }
        double al = 2 * std::acosh(x), be = 2 * std::asinh(std::sqrt(-l2 / a)); if (la < 0) be = -be; return -a * std::sqrt(-a) * ((be - std::sinh(be)) - (al - std::sinh(al))) / 2;
    }
    double E = x * x - 1, z = std::sqrt(1 + l2 * E); if (d <= .01) { double et = z - la * x, S1 = .5 * (1 - la - x * et), Q = 4. / 3 * hyp2(S1); return (et * et * et * Q + 4 * la * et) / 2; }
    double y = std::sqrt(std::fabs(E)), g = x * z - la * E, D = E < 0 ? std::acos(clampv(g, -1., 1.)) : std::log(y * (z - la * x) + g); return (x - la * z - D / y) / E;
}
bool lambert(double mu, const dvec3& r1, const dvec3& r2, double tof, const dvec3& n, dvec3& v1, dvec3& v2) {
    double c = length(r2 - r1), R1 = length(r1), R2 = length(r2), s = (R1 + R2 + c) / 2; if (tof <= 0 || c < 1e-9 * s) return false; dvec3 u1 = r1 / R1, u2 = r2 / R2, h = cross(u1, u2); if (length(h) < 1e-10) h = n - u1 * dot(n, u1); h = normalize(h);
    double l2 = maxv(0., 1 - c / s), la = std::sqrt(l2); dvec3 t1, t2; if (dot(h, n) < 0) { la = -la; t1 = cross(u1, h); t2 = cross(u2, h); } else { t1 = cross(h, u1); t2 = cross(h, u2); }
    double T = std::sqrt(2 * mu / (s * s * s)) * tof, l3 = l2 * la, T0 = std::acos(la) + la * std::sqrt(1 - l2), T1 = 2. / 3 * (1 - l3), x; if (T >= T0) x = -(T - T0) / (T - T0 + 4); else if (T <= T1) x = T1 * (T1 - T) / (.4 * (1 - l2 * l3) * T) + 1; else x = std::pow(T / T0, .6931471805599453 / std::log(T1 / T0)) - 1;
    bool ok = false; for (int i = 0; i < 30; i++) { double t = x2tof(x, la), q = 1 - x * x, y = std::sqrt(1 - l2 * q), y3 = y * y * y, D = (3 * t * x - 2 + 2 * l3 * x / y) / q, D2 = (3 * t + 5 * x * D + 2 * (1 - l2) * l3 / y3) / q, D3 = (7 * x * D2 + 8 * D - 6 * (1 - l2) * l2 * l3 * x / (y3 * y * y)) / q, e = t - T, dx = e * (D * D - e * D2 / 2) / (D * (D * D - e * D2) + D3 * e * e / 6); if (!std::isfinite(dx)) return false; x -= dx; if (std::fabs(dx) < 1e-12) { ok = true; break; } }
    if (!ok && std::fabs(x2tof(x, la) - T) > 1e-6 * T) return false; double ga = std::sqrt(mu * s / 2), rho = (R1 - R2) / c, sg = std::sqrt(maxv(0., 1 - rho * rho)), y = std::sqrt(1 - l2 + l2 * x * x); double a = la * y - x, b = rho * (la * y + x), vt = ga * sg * (y + la * x);
    v1 = u1 * (ga * (a - b) / R1) + t1 * (vt / R1); v2 = u2 * (-ga * (a + b) / R2) + t2 * (vt / R2); return std::isfinite(length2(v1)) && std::isfinite(length2(v2));
}

// ---------- Conicas parcheadas ----------
void rebase(BodyId from, BodyId to, double t, dvec3& r, dvec3& v) {
    if (from == to) return; if (from == MOON && to == EARTH) { dvec3 p, w; bodyRel(MOON, t, p, w); r += p; v += w; return; } if (from == EARTH && to == MOON) { dvec3 p, w; bodyRel(MOON, t, p, w); r -= p; v -= w; return; }
    r += bodyPos(from, t) - bodyPos(to, t); v += bodyVel(from, t) - bodyVel(to, t);
}
static const struct { BodyId b; double lo, hi; } PLAN[] = {{EARTH, 1.47e11, 1.522e11}, {MARS, 2.06e11, 2.5e11}, {MERCURY, 4.59e10, 6.99e10}, {VENUS, 1.074e11, 1.0895e11}};   // distancias minima y maxima al Sol
BodyId soiAt(BodyId cur, double t, const dvec3& r) {
    dvec3 p, w; if (cur == MOON) { if (length(r) <= body(MOON).soi) return MOON; bodyRel(MOON, t, p, w); return soiAt(EARTH, t, r + p); }
    if (cur == EARTH) { bodyRel(MOON, t, p, w); if (length(r - p) < body(MOON).soi) return MOON; } if (cur != SUN) return length(r) <= body(cur).soi ? cur : soiAt(SUN, t, r + bodyPos(cur, t));
    double R = length(r); for (auto& q : PLAN) { double S = body(q.b).soi; if (R < q.lo - S || R > q.hi + S) continue; dvec3 e = r - bodyPos(q.b, t); if (length(e) < S) { if (q.b != EARTH) return q.b; bodyRel(MOON, t, p, w); return length(e - p) < body(MOON).soi ? MOON : EARTH; } } return SUN;
}
dmat3 orbitAxes(const dvec3& r, const dvec3& v) { dvec3 p = normalize(v), n = normalize(cross(r, v)); return dmat3(p, n, cross(p, n)); }

std::vector<Leg> predict(BodyId b, double t, const dvec3& r0, const dvec3& v0, const std::vector<Maneuver>& mv, int maxLegs, double hor) {
    std::vector<Leg> L; dvec3 r = r0, v = v0; size_t im = 0; while (im < mv.size() && mv[im].t < t) im++; double tEnd = t + hor;
    while ((int)L.size() < maxLegs && t < tEnd) {
        Leg g; g.body = b; g.t0 = t; g.r0 = r; g.v0 = v; const Body& B = body(b); double mu = B.mu; Elements o = elements(mu, r, v); double t1 = tEnd; g.end = LegEnd::Horizon; bool closed = o.e < 1 && o.ra < B.soi; const bool pend = im < mv.size() && mv[im].t < tEnd; if (closed && !pend && t + o.period < t1) { t1 = t + o.period; g.end = LegEnd::Closed; }   // con una maniobra pendiente sigue dando vueltas hasta ella
        if (b != SUN && !closed) { double d = timeToRadius(mu, r, v, B.soi, true); if (std::isfinite(d) && t + d < t1) { t1 = t + d; g.end = LegEnd::Escape; g.next = body(b).parent; } }
        if (o.rp < B.radius && length(r) > B.radius) { double d = timeToRadius(mu, r, v, B.radius, false); if (std::isfinite(d) && t + d < t1) { t1 = t + d; g.end = LegEnd::Impact; } }
        if (B.atmTop > 0 && o.rp < B.radius + B.atmTop && length(r) > B.radius + B.atmTop) { double d = timeToRadius(mu, r, v, B.radius + B.atmTop, false); if (std::isfinite(d)) g.tAir = t + d; }
        bool burn = im < mv.size() && mv[im].t < t1; if (burn) { t1 = mv[im].t; g.end = LegEnd::Burn; }
        for (int ci = 0; ci < (b == EARTH ? 1 : b == SUN ? 4 : 0); ci++) { BodyId c = b == EARTH ? MOON : PLAN[ci].b; double S = body(c).soi, Rc = b == EARTH ? 3.55e8 : PLAN[ci].lo, Rx = b == EARTH ? 4.07e8 : PLAN[ci].hi; if (o.ra < Rc - S || o.rp > Rx + S) continue;   // encuentro con un cuerpo hijo
            auto dist = [&](double tt) { dvec3 a, w, p, q; kepler(mu, r, v, tt - t, a, w); bodyRel(c, tt, p, q); return length(a - p) - S; }; double span = t1 - t; int n = clampv((int)(span / (b == EARTH ? 5400. : 86400. * 1.5)), 24, 900); double pa = t, da = dist(t), pp = t, dp = da; bool in = da < 0;
            for (int i = 1; i <= n; i++) { double tt = t + span * i / n, d = dist(tt); double lo = 0, hi = 0; bool hit = false; if (!in && d < 0) { lo = pa; hi = tt; hit = true; } else if (!in && i > 1 && da < dp && da < d && da < S * 2 + maxv(dp, d) - da) { double x0 = pp, x1 = tt; for (int k = 0; k < 40; k++) { double m1 = x0 + (x1 - x0) * .382, m2 = x0 + (x1 - x0) * .618; if (dist(m1) < dist(m2)) x1 = m2; else x0 = m1; } double m = (x0 + x1) / 2; if (dist(m) < 0) { lo = pp; hi = m; hit = true; } }
                if (hit) { for (int k = 0; k < 50; k++) { double m = (lo + hi) / 2; (dist(m) < 0 ? hi : lo) = m; } if (hi < t1) { t1 = hi; g.end = LegEnd::Encounter; g.next = c; burn = false; } break; } if (d > 0) in = false; pp = pa; dp = da; pa = tt; da = d; } }
        g.t1 = t1; L.push_back(g); if (g.end == LegEnd::Horizon || g.end == LegEnd::Closed || g.end == LegEnd::Impact) break; dvec3 a, w; kepler(mu, r, v, t1 - t, a, w); r = a; v = w; t = t1;
        if (g.end == LegEnd::Burn) { v += orbitAxes(r, v) * mv[im].dv; im++; } else { rebase(b, g.next, t, r, v); b = g.next; if (g.end == LegEnd::Escape) r *= 1 + 1e-9; }
    }
    return L;
}

} // namespace ig

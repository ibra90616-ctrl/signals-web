#include "game/map_plan.h"

namespace ig::mapa {

static const double DAY = 86400; static const dvec3 ZN(0, 0, 1);

// ---------- Trayectoria con maniobras ----------
Course course(BodyId b, double t, const dvec3& r0, const dvec3& v0, const std::vector<Maneuver>& mv, int maxLegs, double hor) {
    Course o; o.nodes.resize(mv.size()); dvec3 r = r0, v = v0; int src = -1; size_t k = 0; bool rep = false;
    for (int guard = 0; guard < 40 && (int)o.legs.size() < maxLegs; guard++) {
        while (k < mv.size() && mv[k].t < t) k++; bool want = k < mv.size(); const Body& B = body(b); Elements el = elements(B.mu, r, v);
        bool kids = b == SUN || (b == EARTH && el.ra > 2.8e8);                                   // puede cruzarse con un astro mas chico en alguna vuelta: no conviene saltearlas
        if (want && el.e < 1 && el.ra < B.soi && el.rp > B.radius && !kids && mv[k].t > t + el.period) { // faltan varias vueltas: el estado se repite, se salta el tiempo entero
            LegX x; x.l.body = b; x.l.t0 = t; x.l.t1 = t + el.period; x.l.r0 = r; x.l.v0 = v; x.l.end = LegEnd::Closed; x.c = conic(b, t, x.l.t1, r, v, true); x.node = src; x.dup = rep; o.legs.push_back(x); t += std::floor((mv[k].t - t) / el.period) * el.period; rep = true; }
        std::vector<Maneuver> one; if (want) one.push_back(mv[k]); std::vector<Leg> L = predict(b, t, r, v, one, maxv(1, maxLegs - (int)o.legs.size()), want ? mv[k].t - t + 1 : hor); int j = -1; for (size_t i = 0; i < L.size(); i++) if (L[i].end == LegEnd::Burn) { j = (int)i; break; }
        for (size_t i = 0; i < (j >= 0 ? (size_t)j + 1 : L.size()); i++) { LegX x; x.l = L[i]; x.c = conic(L[i].body, L[i].t0, L[i].t1, L[i].r0, L[i].v0, L[i].end == LegEnd::Closed); x.node = src; x.dup = rep && i == 0;
            if (x.c.ok && x.c.e < 1 && !x.c.closed && x.l.t1 - x.l.t0 > x.c.T * 1.0001) { LegX w = x; double k = std::floor((x.l.t1 - x.l.t0) / x.c.T) * x.c.T; w.c = conic(x.l.body, x.l.t0, 0, x.l.r0, x.l.v0, true); w.l.t1 = w.c.t1; w.l.end = LegEnd::Closed; o.legs.push_back(w); x.l.t0 += k; x.c.t0 += k; x.c.n1 = maxv(x.c.n0, x.c.nuAt(x.l.t1)); x.dup = true; }   // un tramo de muchas vueltas: una entera y el resto hasta el final
            o.legs.push_back(x); }
        if (j >= 0) { const Leg& g = L[(size_t)j]; NodeX& q = o.nodes[k]; kepler(body(g.body).mu, g.r0, g.v0, g.t1 - g.t0, q.r, q.v); q.ax = orbitAxes(q.r, q.v); q.w = q.v + q.ax * mv[k].dv; q.ok = true; q.b = b = g.body; q.t = t = g.t1; r = q.r; v = q.w; src = (int)k++; rep = false; continue; }
        if (want && !L.empty() && L.back().end == LegEnd::Closed) { const Leg& g = L.back(); b = g.body; t = g.t1; r = g.r0; v = g.v0; rep = true; continue; } break;
    }
    return o;
}
bool impact(const Conic& c, double tHit, bool relief, double& t, dvec3& pos) {
    const Body& B = body(c.b); auto fix = [&](double tt) { return rotInv(bodyRot(c.b, tt), c.at(c.nuAt(tt))); }; t = tHit; if (!c.ok) return false;
    if (relief && Terrain::get().ready(c.b)) { // baja desde la montana mas alta hasta el pozo mas hondo y busca donde se cruza con el suelo
        double nz = c.nuAt(tHit), hi = c.b == MARS ? 22e3 : c.b == VENUS ? 12e3 : 10e3; auto in = [&](double R) { double x = (c.p / R - 1) / c.e; double u = -std::acos(clampv(x, -1., 1.)); while (u < nz - PI) u += TAU; while (u > nz + PI) u -= TAU; return u; };
        double a = maxv(c.n0, in(B.radius + hi)), z = in(B.radius - 9e3); if (z < a) z = nz; auto alt = [&](double u) { double tt = c.timeAt(u); return c.rad(u) - B.radius - Terrain::get().surfaceAlt(c.b, normalize(rotInv(bodyRot(c.b, tt), c.at(u)))); };
        double p = a; for (int i = 1; i <= 72; i++) { double u = a + (z - a) * i / 72; if (alt(u) < 0) { for (int k = 0; k < 24; k++) { double m = (p + u) / 2; (alt(m) < 0 ? u : p) = m; } t = c.timeAt(u); break; } p = u; } }
    pos = fix(t); return true;
}
double burnTime(const BurnPlan& p, double dv) { double t = 0; for (auto& s : p.seg) { if (s.F <= 0 || s.mdot <= 0 || s.dt <= 0) continue; double ve = s.F / s.mdot, m1 = s.m0 - s.mdot * s.dt; if (m1 <= 0) continue; double d = ve * std::log(s.m0 / m1); if (d >= dv) return t + s.m0 / s.mdot * (1 - std::exp(-dv / ve)); dv -= d; t += s.dt; } return NAN; }

// ---------- Lambert con vueltas ----------
static double hyp(double z) { double S = 1, C = 1; for (int j = 0; j < 200; j++) { C *= (3. + j) * (1. + j) / (2.5 + j) * z / (j + 1); S += C; if (std::fabs(C) < 1e-13) break; } return S; }
static double xt(double x, double la, int N) {
    double d = std::fabs(x - 1), l2 = la * la, E = x * x - 1;
    if (d < .2 && d > .01 && E < 0) { double a = 1 / -E, al = 2 * std::acos(x), be = 2 * std::asin(std::sqrt(l2 / a)); if (la < 0) be = -be; return a * std::sqrt(a) * ((al - std::sin(al)) - (be - std::sin(be)) + TAU * N) / 2; }
    double z = std::sqrt(1 + l2 * E); if (d <= .01) { double et = z - la * x, S1 = .5 * (1 - la - x * et), Q = 4. / 3 * hyp(S1); return (et * et * et * Q + 4 * la * et) / 2 + N * PI / std::pow(std::fabs(E), 1.5); }
    double y = std::sqrt(std::fabs(E)), g = x * z - la * E, D = E < 0 ? N * PI + std::acos(clampv(g, -1., 1.)) : std::log(y * (z - la * x) + g); return (x - la * z - D / y) / E;
}
bool lambertN(double mu, const dvec3& r1, const dvec3& r2, double tof, const dvec3& n, int N, bool right, dvec3& v1, dvec3& v2) {
    if (N <= 0) return lambert(mu, r1, r2, tof, n, v1, v2); double c = length(r2 - r1), R1 = length(r1), R2 = length(r2), s = (R1 + R2 + c) / 2; if (tof <= 0 || c < 1e-9 * s) return false; dvec3 u1 = r1 / R1, u2 = r2 / R2, h = cross(u1, u2); if (length(h) < 1e-10) h = n - u1 * dot(n, u1); h = normalize(h);
    double l2 = maxv(0., 1 - c / s), la = std::sqrt(l2); dvec3 t1, t2; if (dot(h, n) < 0) { la = -la; t1 = cross(u1, h); t2 = cross(u2, h); } else { t1 = cross(h, u1); t2 = cross(h, u2); } double T = std::sqrt(2 * mu / (s * s * s)) * tof, l3 = l2 * la;
    auto der = [&](double x, double t, double& D, double& D2, double& D3) { double q = 1 - x * x, y = std::sqrt(1 - l2 * q), y3 = y * y * y; D = (3 * t * x - 2 + 2 * l3 * x / y) / q; D2 = (3 * t + 5 * x * D + 2 * (1 - l2) * l3 / y3) / q; D3 = (7 * x * D2 + 8 * D - 6 * (1 - l2) * l2 * l3 * x / (y3 * y * y)) / q; };
    double T0 = std::acos(la) + la * std::sqrt(1 - l2) + N * PI; if (T < T0) { double x = 0, tm = T0, D, D2, D3; for (int i = 0; i < 14; i++) { der(x, tm, D, D2, D3); double dx = D != 0 ? D * D2 / (D2 * D2 - D * D3 / 2) : 0; x -= dx; if (!(std::fabs(x) < 1)) return false; tm = xt(x, la, N); if (std::fabs(dx) < 1e-12) break; } if (tm > T) return false; }
    double k = right ? std::pow(8 * T / (N * PI), 2. / 3) : std::pow((N * PI + PI) / (8 * T), 2. / 3), x = (k - 1) / (k + 1); bool ok = false;
    for (int i = 0; i < 30; i++) { double t = xt(x, la, N), D, D2, D3; der(x, t, D, D2, D3); double e = t - T, dx = e * (D * D - e * D2 / 2) / (D * (D * D - e * D2) + D3 * e * e / 6); if (!std::isfinite(dx)) return false; x -= dx; if (!(std::fabs(x) < 1)) return false; if (std::fabs(dx) < 1e-12) { ok = true; break; } }
    if (!ok && std::fabs(xt(x, la, N) - T) > 1e-6 * T) return false; double ga = std::sqrt(mu * s / 2), rho = (R1 - R2) / c, sg = std::sqrt(maxv(0., 1 - rho * rho)), y = std::sqrt(1 - l2 + l2 * x * x), a = la * y - x, b = rho * (la * y + x), vt = ga * sg * (y + la * x);
    v1 = u1 * (ga * (a - b) / R1) + t1 * (vt / R1); v2 = u2 * (-ga * (a + b) / R2) + t2 * (vt / R2); return std::isfinite(length2(v1)) && std::isfinite(length2(v2));
}
dvec3 escapeV(double mu, const dvec3& r, const dvec3& vi) { double R = length(r), V = length(vi); if (V < 1e-6) return normalize(r) * std::sqrt(2 * mu / R); dvec3 s = vi / V, u = r / R; double D = std::sqrt(mu / (R * maxv(1e-9, 1 + dot(u, s))) + V * V / 4); return s * (D + V / 2) + u * (D - V / 2); }

// ---------- Viajes ----------
double parkAlt(BodyId b) { return b == EARTH ? 200e3 : b == MARS ? 250e3 : b == VENUS ? 320e3 : 100e3; }
double entryAlt(BodyId b) { return b == EARTH ? 45e3 : b == MARS ? 25e3 : b == VENUS ? 85e3 : 60e3; }
TripKind tripKind(BodyId a, BodyId b) {
    if (a == b || b == SUN || a == NO_BODY || b == NO_BODY) return TripKind::None; if (a == EARTH && b == MOON) return TripKind::Moon; if (a == MOON && b == EARTH) return TripKind::Home; if (a == MOON || b == MOON) return TripKind::None; return a == SUN ? TripKind::Cruise : TripKind::Planet;
}
bool TripMap::best(bool brake, int& i, int& j) const { float b = 1e30f; i = j = -1; for (int a = 0; a < n; a++) for (int c = 0; c < m; c++) { float v = cost(a, c, brake); if (std::isfinite(v) && v < b) { b = v; i = a; j = c; } } return i >= 0; }
static double periapsis(double mu, const dvec3& r, const dvec3& v) { double H2 = length2(cross(r, v)), en = dot(v, v) / 2 - mu / length(r), e = std::sqrt(maxv(0., 1 + 2 * en * H2 / (mu * mu))); return H2 / mu / (1 + e); }
// Tiempo desde el punto mas bajo rp hasta el radio r con energia E.
static double climb(double mu, double rp, double r, double E) {
    if (std::fabs(E) < 1e-3) E = -1e-3; double a = -mu / (2 * E), e = 1 - rp / a, c = (1 - r / a) / e; if (a > 0) { double x = std::acos(clampv(c, -1., 1.)); return std::sqrt(a * a * a / mu) * (x - e * std::sin(x)); } double F = std::acosh(maxv(1., c)); return std::sqrt(-a * a * a / mu) * (e * std::sinh(F) - F);
}
static double energyFor(double mu, double rp, double r, double tof) { double lo = -mu / (rp + r) * (1 - 1e-12), hi = mu / rp * .35; if (climb(mu, rp, r, lo) <= tof) return lo; for (int i = 0; i < 46; i++) { double m = (lo + hi) / 2; (climb(mu, rp, r, m) > tof ? lo : hi) = m; } return (lo + hi) / 2; }

struct Solver {
    struct Sol { double nu = 0, t = 0, E = 0; dvec3 vinf, vg; }; TripReq q; TripKind k; Conic c; bool orb = false; double mu = 0, muP = 0, lim = 0, park = 0; BodyId par = SUN; std::vector<double> U; std::vector<dvec3> R, V; static constexpr int K = 48;
    Solver(const TripReq& a, TripKind b) : q(a), k(b) {
        const Body& B = body(q.b); mu = B.mu; par = B.parent; if (par == NO_BODY) par = SUN; muP = body(par).mu; park = B.radius + (q.park > 0 ? q.park : parkAlt(q.b)); lim = B.radius + maxv(B.atmTop * .72, 8e3); if (q.orbit) { c = conic(q.b, q.t, INFINITY, q.r, q.v); orb = c.ok && c.e < 1 && c.rp > B.radius && (k == TripKind::Cruise || c.ra < B.soi); lim = minv(lim, c.rp - 1); }
        if (orb && k != TripKind::Cruise) for (int i = 0; i < K; i++) { double u = c.nuOf(c.M(c.n0) + TAU * i / K); U.push_back(u); R.push_back(c.at(u)); V.push_back(c.vel(u)); }
    }
    double cap(double vi) const { const Body& B = body(q.to); double rp = B.radius + parkAlt(q.to); return std::sqrt(vi * vi + 2 * B.mu / rp) - std::sqrt(B.mu / rp); }
    double inj(double vi) const { return std::sqrt(vi * vi + 2 * mu / park) - std::sqrt(mu / park); }
    double out(const dvec3& r, const dvec3& v, const dvec3& vi) const { dvec3 w = escapeV(mu, r, vi); double d = length(w - v); return dot(r, w) < 0 && periapsis(mu, r, w) < lim ? d + 1e5 : d; }   // no vale escapar pasando por adentro del planeta
    double phase(const dvec3& vi, double& nu) const { double b = 1e30; int k0 = 0; for (int i = 0; i < K; i++) { double d = out(R[(size_t)i], V[(size_t)i], vi); if (d < b) { b = d; k0 = i; } } nu = U[(size_t)k0]; return b; }
    double tune(const dvec3& vi, double& nu, double w) const { double a = nu - w, b = nu + w; auto f = [&](double u) { return out(c.at(u), c.vel(u), vi); }; for (int i = 0; i < 40; i++) { double x = a + (b - a) * .382, y = a + (b - a) * .618; if (f(x) < f(y)) b = y; else a = x; } nu = (a + b) / 2; return f(nu); }
    double when(double nu, double t) const { double x = c.timeAt(nu); x += std::ceil((t - c.T / 2 - x) / c.T) * c.T; while (x < q.t + 30) x += c.T; return x; }   // paso por esa anomalia mas cercano a t, siempre en el futuro
    bool cell(double date, double tof, double& dep, double& arr, Sol* s = nullptr) const {
        if (k == TripKind::Planet || k == TripKind::Cruise) {
            dvec3 r1, v1, a, b, r2 = bodyPos(q.to, date + tof), v2 = bodyVel(q.to, date + tof); if (k == TripKind::Cruise) c.state(date, r1, v1); else { r1 = bodyPos(q.b, date); v1 = bodyVel(q.b, date); } if (!lambert(muP, r1, r2, tof, ZN, a, b)) return false;
            dvec3 vi = a - v1; double nu = 0; dep = k == TripKind::Cruise ? length(vi) : orb ? phase(vi, nu) : inj(length(vi)); arr = cap(length(b - v2)); if (s) { s->nu = nu; s->t = k == TripKind::Cruise ? date : orb ? when(nu, date) : date; s->vinf = vi; } return std::isfinite(dep + arr);
        }
        if (k == TripKind::Moon) {
            dvec3 pm, vm; double ta = date + tof; bodyRel(MOON, ta, pm, vm); double rm = length(pm); if (!orb) { double E = energyFor(mu, park, rm, tof), h = park * std::sqrt(2 * (E + mu / park)), vt = h / rm, vr2 = maxv(0., 2 * (E + mu / rm) - vt * vt); dep = h / park - std::sqrt(mu / park); arr = cap(std::sqrt(vr2 + sqr(vt - length(vm)))); return true; }
            double b = 1e30; dvec3 u = pm / rm; for (int i = 0; i < K; i++) { const dvec3 &r = R[(size_t)i], &v = V[(size_t)i]; double R1 = length(r); if (R1 < .4 * rm && dot(r, u) > -.25 * R1) continue; double t = when(U[(size_t)i], date); if (std::fabs(t - date) > maxv(c.T, .6 * DAY) || ta - t < .7 * DAY) continue; dvec3 w, x; if (!lambert(mu, r, pm, ta - t, c.W, w, x)) continue;
                double d = length(w - v); if (d >= b || (dot(r, w) < 0 && periapsis(mu, r, w) < lim)) continue; b = d; arr = cap(length(x - vm)); if (s) { s->nu = U[(size_t)i]; s->t = t; } } dep = b; return b < 1e29;
        }
        if (k == TripKind::Home) {
            dvec3 pm, vm; bodyRel(MOON, date, pm, vm); double rm = length(pm), rp = body(EARTH).radius + entryAlt(EARTH), E = energyFor(muP, rp, rm, tof), vt = rp * std::sqrt(2 * (E + muP / rp)) / rm, vr = -std::sqrt(maxv(0., 2 * (E + muP / rm) - vt * vt)); dvec3 u = pm / rm, e1 = normalize(vm - u * dot(vm, u)), e2 = cross(u, e1); double b = 1e30;
            for (int i = -8; i <= 8; i++) { double f = i * 11 * DEG; dvec3 vg = u * vr + (e1 * std::cos(f) + e2 * std::sin(f)) * vt, vi = vg - vm; double nu = 0, d = orb ? phase(vi, nu) : inj(length(vi)); if (d < b) { b = d; if (s) { s->nu = nu; s->vinf = vi; s->vg = vg; s->E = E; s->t = orb ? when(nu, date) : date; } } }
            dep = b; double rl = body(EARTH).radius + parkAlt(EARTH); arr = std::sqrt(2 * (E + muP / rl)) - std::sqrt(muP / rl); return b < 1e29;
        }
        return false;
    }
};

bool tripMap(const TripReq& q, TripMap& o, std::atomic<float>* prog, const std::atomic<bool>* stop) {
    o = TripMap(); o.kind = tripKind(q.b, q.to); o.from = q.b; o.to = q.to; if (o.kind == TripKind::None) return false; Solver S(q, o.kind); double muS = body(SUN).mu, t0 = q.t + 600, span = 0, lo = 0, hi = 0;
    if (o.kind == TripKind::Planet) { Elements a = elements(muS, bodyPos(q.b, q.t), bodyVel(q.b, q.t)), b = elements(muS, bodyPos(q.to, q.t), bodyVel(q.to, q.t)); double sy = 1 / std::fabs(1 / a.period - 1 / b.period), H = PI * std::sqrt(std::pow((a.a + b.a) / 2, 3) / muS); span = clampv(sy * 1.06, 60 * DAY, 1000 * DAY); lo = .4 * H; hi = 1.7 * H; o.n = 96; o.m = 60; }
    else if (o.kind == TripKind::Cruise) { if (!S.c.ok) return false; Elements b = elements(muS, bodyPos(q.to, q.t), bodyVel(q.to, q.t)); double a = S.c.e < 1 ? S.c.a : length(q.r), H = PI * std::sqrt(std::pow((a + b.a) / 2, 3) / muS); span = clampv(.55 * (S.c.e < 1 ? S.c.T : 2 * H), 40 * DAY, 700 * DAY); lo = 12 * DAY; hi = 1.7 * H; o.n = 96; o.m = 60; }
    else { span = 27.6 * DAY; lo = o.kind == TripKind::Moon ? 2.2 * DAY : 2.3 * DAY; hi = o.kind == TripKind::Moon ? 6 * DAY : 5.2 * DAY; o.n = 84; o.m = 40; }
    o.t0 = t0; o.dt = span / o.n; o.tof0 = lo; o.dtof = (hi - lo) / o.m; o.dep.assign((size_t)(o.n * o.m), NAN); o.arr.assign((size_t)(o.n * o.m), NAN);
    for (int i = 0; i < o.n; i++) { if (stop && *stop) return false; for (int j = 0; j < o.m; j++) { double d = 0, a = 0; if (S.cell(o.date(i), o.tof(j), d, a) && d < 9e4) { o.dep[(size_t)(i * o.m + j)] = (float)d; o.arr[(size_t)(i * o.m + j)] = (float)a; } } if (prog) *prog = (float)(i + 1) / (float)o.n; }
    int bi, bj; return o.best(false, bi, bj);
}

// Paso por el destino: entrada a su zona de gravedad o, si no entra, el punto mas cercano. r y v relativos al destino.
struct Pass { bool in = false; double t = 0, d = 0; dvec3 r, v; };
static Pass reach(const Conic& c, BodyId to, double ta, double tb, int n) {
    auto fa = [&](double t, dvec3& r, dvec3& v) { c.state(t, r, v); }; auto fb = [&](double t, dvec3& r, dvec3& v) { bodyRel(to, t, r, v); }; auto D = [&](double t) { dvec3 a, b, u, w; fa(t, a, u); fb(t, b, w); return length(a - b); }; double S = body(to).soi; Near q = closest(fa, fb, ta, tb, n, 1, 0); Pass p; p.t = q.t; p.d = q.d;
    if (q.d < S) { // la entrada puede quedar antes de la ventana: se camina hacia atras hasta el comienzo del tramo
        double st = maxv(20., S / maxv(50., q.v) / 24), x = q.t; int k = 0; while (x > c.t0 && D(x) < S && ++k < 900) x -= st; if (x > c.t0 && k < 900) { double hi = x + st; for (int i = 0; i < 50; i++) { double m = (x + hi) / 2; (D(m) < S ? hi : x) = m; } p.t = hi; p.in = true; } }
    dvec3 a, b, u, w; fa(p.t, a, u); fb(p.t, b, w); p.r = a - b; p.v = u - w; return p;
}
// Cuanto hay que correr la punteria para pasar a la distancia rp del centro, dando vueltas en el sentido en que gira el astro (en la Luna al reves: si el motor no enciende, la nave vuelve sola a la Tierra).
static dvec3 aimFix(const Pass& p, BodyId to, double rp) {
    const Body& B = body(to); double V = length(p.v), en = V * V / 2 - B.mu / length(p.r); dvec3 u = p.v / V, b = p.r - u * dot(p.r, u), n = bodyRot(to, p.t) * ZN * (to == MOON ? -1. : 1.), m = n - u * dot(n, u); if (length(m) < .05) m = anyPerp(u); m = normalize(m); double h = rp * std::sqrt(maxv(0., 2 * (en + B.mu / rp))); return cross(u, m) * (h / V) - b;
}
// Se comprueba con la misma prediccion que ve el jugador: pasa de verdad por el destino, cuando y a que altura.
static bool check(const TripReq& q, TripPlan& o) {
    o.ok = false; Course cs = course(q.b, q.t, q.r, q.v, {o.mv}, 10, maxv(o.tArr - q.t, 0.) + 60 * DAY); for (auto& g : cs.legs) if (g.node == 0 && g.l.body == q.to && g.c.ok) { Elements e = elements(g.c.mu, g.l.r0, g.l.v0); o.alt = e.rp - body(q.to).radius; double t = g.c.e < 1 ? g.c.pass(0, g.l.t0) : g.l.t0 + maxv(0., timeToPeri(g.c.mu, e)); if (std::isfinite(t)) o.tArr = t; double rl = body(q.to).radius + parkAlt(q.to); o.dvArr = std::sqrt(maxv(0., 2 * (e.energy + g.c.mu / rl))) - std::sqrt(g.c.mu / rl); return o.ok = true; } return false;
}
bool tripFix(const TripReq& q, double tb, double tA, double alt, TripPlan& o) {
    o = TripPlan(); if (body(q.to).parent != q.b || tA - tb < 600) return false; Conic c = conic(q.b, q.t, INFINITY, q.r, q.v); if (!c.ok) return false; double mu = body(q.b).mu, rp = body(q.to).radius + alt, W = minv(q.b == SUN ? 30 * DAY : 1.5 * DAY, .3 * (tA - tb)); dvec3 r, v, w, x, aim(0), p, u; c.state(tb, r, v); bool done = false;
    for (int it = 0; it < 24 && !done; it++) { bodyRel(q.to, tA, p, u); if (!lambert(mu, r, p + aim, tA - tb, q.b == SUN ? ZN : c.W, w, x)) return false; Conic h = conic(q.b, tb, tA + 2 * W, r, w); if (!h.ok) return false; Pass z = reach(h, q.to, tA - W, tA + W, 90); dvec3 f = aimFix(z, q.to, rp); double fx = length(f), mx = .9 * body(q.to).soi + .5 * z.d; if (fx > mx) f = f * (mx / fx); aim += f; if (fx < 2e3) done = true; }
    o.mv.t = tb; o.mv.dv = tmul(orbitAxes(r, v), w - v); o.tArr = tA; return check(q, o);
}
bool tripTrim(const TripReq& q, double tb, double tA, double alt, TripPlan& o) {
    const double T = tA - tb, H = q.to == MOON ? minv(.5 * 86400, .15 * T) : minv(5 * 86400., .05 * T); bool ok = false; double mejor = 1e30, xm = 0; auto prueba = [&](double x) { TripPlan p; const double c = tA + x > tb + 3600 && tripFix(q, tb, tA + x, alt, p) ? length(p.mv.dv) : 1e30; if (c < mejor) { mejor = c; xm = x; o = p; ok = true; } return c; };
    for (double x : {0., .5, -.5, 1., -1., 1.6, 2.4}) prueba(x * H); if (!ok) return false; double a = xm - H * .5, b = xm + H * .5, x = a + (b - a) * .382, y = a + (b - a) * .618, fx = prueba(x), fy = prueba(y); for (int i = 0; i < 9 && b - a > 60; i++) { if (fx < fy) { b = y; y = x; fy = fx; x = a + (b - a) * .382; fx = prueba(x); } else { a = x; x = y; fx = fy; y = a + (b - a) * .618; fy = prueba(y); } } return true;
}
bool tripNear(const TripReq& q, const TripMap& m, int i, int j, double alt, bool free, bool brake, TripPlan& o) {
    struct Op { double x; int i, j; }; std::vector<Op> op; for (int a = 0; a < m.n; a++) for (int c = 0; c < m.m; c++) { const double x = m.cost(a, c, brake); if (std::isfinite(x) && ((a == i && c == j) || m.date(a) > q.t + 120)) op.push_back({a == i && c == j ? -1e30 : x + 25. * std::abs(a - i) + 25. * std::abs(c - j), a, c}); }
    std::sort(op.begin(), op.end(), [](const Op& a, const Op& b) { return a.x < b.x; }); std::vector<Op> ya; double mejor = 1e30; for (auto& k : op) { if (ya.size() >= 40 || mejor < 250) break; bool cerca = false; for (auto& h : ya) if (std::abs(h.i - k.i) < 2 && std::abs(h.j - k.j) < 2) cerca = true; if (cerca) continue; ya.push_back(k); const size_t z = (size_t)(k.i * m.m + k.j);
        for (int f = 0; f < 2; f++) { TripPlan p; if (!tripPlan(q, m.kind, m.date(k.i), m.tof(k.j), alt, f == 0 ? free : !free, p, brake ? 1 : .15)) continue; const double de = length(p.mv.dv) - m.dep[z] + (brake ? maxv(0., p.dvArr - m.arr[z]) : 0); if (de < mejor) { mejor = de; o = p; } if (mejor < 250) break; } }
    return mejor < 1e29;
}
bool tripPlan(const TripReq& q0, TripKind k, double date, double tof, double alt, bool freeDate, TripPlan& o, double wa) {
    o = TripPlan(); if (k == TripKind::None) return false; Solver S(q0, k); const TripReq& q = S.q; if (k == TripKind::Cruise ? !S.c.ok : !S.orb) return false; double dep = 0, arr = 0, rp = body(q.to).radius + alt; Solver::Sol s; date = maxv(date, q.t + 120);
    if (freeDate) { double c0 = S.cell(date, tof, dep, arr) ? dep + wa * arr : 1e30, sd = k == TripKind::Planet || k == TripKind::Cruise ? 5 * DAY : .3 * DAY, sf = sd; for (int i = 0; i < 60 && sd > 600; i++) { bool up = false; for (int z = 0; z < 4; z++) { double a = date + (z == 0 ? sd : z == 1 ? -sd : 0), b = tof + (z == 2 ? sf : z == 3 ? -sf : 0); if (a < q.t + 120 || b < DAY) continue; if (S.cell(a, b, dep, arr) && dep + wa * arr < c0) { c0 = dep + wa * arr; date = a; tof = b; up = true; } } if (!up) { sd /= 2; sf /= 2; } } }
    double tA = date + tof; if (k == TripKind::Cruise) return tripFix(q, date, tA, alt, o); if (!S.cell(date, tof, dep, arr, &s)) return false; dvec3 r, v, w, x, aim(0); double tb = s.t, nu = s.nu; const Body& B = body(q.b); bool done = false;
    if (k == TripKind::Planet) {
        dvec3 vi = s.vinf; S.tune(vi, nu, TAU / Solver::K * 1.5); tb = S.when(nu, date);
        for (int it = 0; it < 24 && !done; it++) { S.tune(vi, nu, it < 3 ? .1 : .01); tb = S.when(nu, tb); r = S.c.at(nu); v = S.c.vel(nu); w = escapeV(S.mu, r, vi); double d = timeToRadius(S.mu, r, w, B.soi, true); if (!std::isfinite(d)) return false; dvec3 re, ve, need; kepler(S.mu, r, w, d, re, ve); double te = tb + d; rebase(q.b, S.par, te, re, ve); double fx = 0;
            if (it > 1) { Conic h = conic(S.par, te, tA + 30 * DAY, re, ve); if (!h.ok) return false; double W = minv(40 * DAY, .3 * tof); Pass p = reach(h, q.to, maxv(te, tA - W), tA + W, 60); dvec3 f = aimFix(p, q.to, rp); fx = length(f); double mx = .8 * body(q.to).soi + .5 * p.d; if (fx > mx) f = f * (mx / fx); aim += f; }
            if (!lambert(S.muP, re, bodyPos(q.to, tA) + aim, tA - te, ZN, need, x)) return false; dvec3 dl = need - ve; if (it > 2 && fx < 3e3 && length(dl) < .02) done = true; vi += dl; }
    } else if (k == TripKind::Moon) {
        auto go = [&](double u, double& t, dvec3& w1) { dvec3 pm, vm, z; bodyRel(MOON, tA, pm, vm); t = S.when(u, tb); return lambert(S.mu, S.c.at(u), pm + aim, tA - t, S.c.W, w1, z) ? length(w1 - S.c.vel(u)) : 1e9; };
        for (int it = 0; it < 24 && !done; it++) { double a = nu - (it < 3 ? .22 : .02), b = nu + (it < 3 ? .22 : .02), t; for (int i = 0; i < 32; i++) { double y = a + (b - a) * .382, z = a + (b - a) * .618; if (go(y, t, w) < go(z, t, w)) b = z; else a = y; } nu = (a + b) / 2; if (go(nu, t, w) > 1e8) return false; tb = t; r = S.c.at(nu); v = S.c.vel(nu);
            Conic h = conic(EARTH, tb, tA + 3 * DAY, r, w); if (!h.ok) return false; Pass p = reach(h, MOON, tb + .25 * (tA - tb), tA + 1.5 * DAY, 90); dvec3 f = aimFix(p, MOON, rp); double fx = length(f); if (fx > 6e7) f = f * (6e7 / fx); aim += f; if (it > 2 && fx < 2e3) done = true; }
    } else {
        dvec3 vi = s.vinf; S.tune(vi, nu, TAU / Solver::K * 1.5); tb = S.when(nu, date); for (int it = 0; it < 30 && !done; it++) { S.tune(vi, nu, it < 3 ? .1 : .01); tb = S.when(nu, tb); r = S.c.at(nu); v = S.c.vel(nu); w = escapeV(S.mu, r, vi); double d = timeToRadius(S.mu, r, w, B.soi, true); if (!std::isfinite(d)) return false; dvec3 re, ve; kepler(S.mu, r, w, d, re, ve); double te = tb + d; rebase(q.b, EARTH, te, re, ve);
            double Rm = length(re), vt = rp * std::sqrt(maxv(0., 2 * (s.E + S.muP / rp))) / Rm, vr = -std::sqrt(maxv(0., 2 * (s.E + S.muP / Rm) - vt * vt)); dvec3 u = re / Rm, m = normalize(s.vg - u * dot(s.vg, u)), dl = u * vr + m * vt - ve; vi += dl; if (length(dl) < .002) { done = true; Elements e = elements(S.muP, re, ve); tA = te + timeToPeri(S.muP, e); } }
    }
    o.mv.t = tb; o.mv.dv = tmul(orbitAxes(r, v), w - v); o.tArr = tA; return check(q, o);
}

// ---------- Encuentro entre dos naves ----------
bool meet(BodyId b, double t, const dvec3& r, const dvec3& v, const dvec3& tr, const dvec3& tv, bool hurry, Meet& o) {
    const Body& B = body(b); Conic A = conic(b, t, INFINITY, r, v), C = conic(b, t, INFINITY, tr, tv); if (!A.ok || !C.ok || A.e >= 1 || C.e >= 1 || A.ra > B.soi || C.ra > B.soi) return false; double df = std::fabs(1 / A.T - 1 / C.T), Sy = df > 1e-3 / A.T ? 1 / df : INFINITY, Pt = TAU * std::sqrt(std::pow((A.a + C.a) / 2, 3) / B.mu), span = std::isfinite(Sy) ? clampv(1.08 * Sy, 1.05 * A.T, (hurry ? 8. : 26.) * A.T) : 1.05 * A.T;
    double lim = minv(B.radius + maxv(B.atmTop, 14e3) + 6e3, minv(A.rp, C.rp) - 1), hi = span > 4 * A.T ? 2.3 : hurry ? 3.4 : 14.5, wt = (hurry ? 45. : 3.) / Pt; int n1 = clampv((int)(span / A.T * 18), 18, 480), n2 = (int)(hi * 13); struct Best { double c = 1e30, t1 = 0, tf = 0; int N = 0; bool R = false; } bs;
    auto cost = [&](double t1, double tf, int N, bool R, dvec3* w1, dvec3* w2) { dvec3 a, u, c, w, x, y; A.state(t1, a, u); C.state(t1 + tf, c, w); if (!lambertN(B.mu, a, c, tf, A.W, N, R, x, y)) return 1e30; if (N > 0 || (dot(a, x) < 0 && dot(c, y) > 0)) if (periapsis(B.mu, a, x) < lim) return 1e30; if (w1) *w1 = x; if (w2) *w2 = y; return length(x - u) + length(w - y) + wt * (t1 - t + tf); };
    double tmin = TAU * std::sqrt(std::pow((lim + minv(A.rp, C.rp)) / 2, 3) / B.mu); for (int i = 0; i < n1; i++) { double t1 = t + 90 + span * i / n1; for (int j = 0; j < n2; j++) { double tf = Pt * (.18 + (hi - .18) * j / (n2 - 1)); int nm = minv(15, (int)(tf / tmin)); for (int N = 0; N <= nm; N++) for (int R = 0; R < (N ? 2 : 1); R++) { double c = cost(t1, tf, N, R, nullptr, nullptr); if (c < bs.c) bs = {c, t1, tf, N, R != 0}; } } }
    if (bs.c > 1e29) return false; double a = span / n1, d = Pt * hi / n2; for (int i = 0; i < 200 && a > .05; i++) { bool up = false; for (int z = 0; z < 8; z++) { static const double DX[] = {1, -1, 0, 0, 1, 1, -1, -1}, DY[] = {0, 0, 1, -1, 1, -1, 1, -1}; double x = bs.t1 + a * DX[z], y = bs.tf + d * DY[z]; if (x < t + 60 || y < Pt * .05) continue; double c = cost(x, y, bs.N, bs.R, nullptr, nullptr); if (c < bs.c) { bs.c = c; bs.t1 = x; bs.tf = y; up = true; } } if (!up) { a /= 2; d /= 2; } }
    dvec3 r1, v1, r2, v2, w1, w2; A.state(bs.t1, r1, v1); C.state(bs.t1 + bs.tf, r2, v2); if (cost(bs.t1, bs.tf, bs.N, bs.R, &w1, &w2) > 1e29) return false; Maneuver m1, m2; m1.t = bs.t1; m1.dv = tmul(orbitAxes(r1, v1), w1 - v1); m2.t = bs.t1 + bs.tf; m2.dv = tmul(orbitAxes(r2, w2), v2 - w2); o.mv = {m1, m2}; o.tMeet = m2.t; o.dv = length(m1.dv) + length(m2.dv); return true;
}

} // namespace ig::mapa

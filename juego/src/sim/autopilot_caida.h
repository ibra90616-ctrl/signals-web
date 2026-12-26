// Prevision de la caida con aire, compartida por los tramos del piloto que bajan de cola, con escudo o de panza.
#pragma once
#include "sim/autopilot_util.h"

namespace ig {

// ---------- Prevision ----------
// Tres grados de libertad en el marco fijo del cuerpo (gira con el): peso, arrastre de la nave cayendo de cola y quemas en contra de la velocidad.
struct Quema { const Emp* E = nullptr; double alt = 0, v = 0, k = 1; };                        // quema de entrada: prende al bajar de esa altura y corta a esa velocidad
struct Tela { double CA = 0, abre = 0, rizo = 1e30; };                                         // paracaidas armado que todavia no se abrio: area por coeficiente, altura sobre el suelo a la que abre y presion por encima de la cual sale rizado
struct Caida {
    double mu, R, W, top, esc; BodyId b; const std::vector<double>& cd; const std::vector<dvec3>* vto; double dz, alza = 0; const std::vector<double>* sus = nullptr; struct P { dvec3 r, v; double m = 0, t = 0, q = 0, g = 0, h = 0, sube = 0, tela = -1; bool ok = false, dentro = false; };   // alza: sustentacion hacia arriba por unidad de resistencia (capsulas); con sus, que parte apunta hacia arriba de la que da esa tabla por Mach (naves que caen de panza); sube: altura que vuelve a ganar despues de haber entrado
    Caida(BodyId b, const std::vector<double>& cd, double esc = 1, const std::vector<dvec3>* vto = nullptr) : mu(body(b).mu), R(body(b).radius), W(body(b).spin()), top(body(b).atmTop), esc(esc), b(b), cd(cd), vto(vto), dz(body(b).atmTop * .5 / VT) {}
    static constexpr int VT = 100; dvec3 viento(const dvec3& r, double d) const { if (!vto || vto->empty()) return {}; double x = maxv(0., d - R) / dz; if (x >= VT - 1) return {}; size_t i = (size_t)x; dvec3 e = (*vto)[i] + ((*vto)[i + 1] - (*vto)[i]) * (x - i), E = normalize(dvec3(-r.y, r.x, 0)), N = cross(r / d, E); return E * e.x + N * e.y; }   // viento medio por alturas, en ejes este-norte
    static double tabla(const std::vector<double>& t, double M) { const double x = minv(M / .25, t.size() - 1.001); const size_t i = (size_t)x; return mixd(t[i], t[i + 1], x - i); }
    double gira = 0, desde = 0, barre = 0; mutable double arriba = 0;   // cambio de lado de una nave de panza: en los primeros gira segundos la sustentacion recorre barre radianes desde el angulo desde (0: hacia arriba) y despues queda en alza
    double area(double M) const { return tabla(cd, M) * esc + colg; }
    std::vector<Tela> telas; double suelo = 0; mutable double colg = 0;   // colg: lo que suman en este momento los paracaidas
    void abren(P& s, double al) const { colg = 0; if (telas.empty() || dot(s.v, s.r) >= 0) return; double q = -1; for (auto& p : telas) if (al - suelo < p.abre) { if (s.tela < 0) s.tela = s.t; if (q < 0) q = .5 * airAt(b, maxv(-3e3, al)).rho * length2(s.v); colg += p.CA * (q > p.rizo && s.t - s.tela < 9 ? .1156 : 1); } }
    dvec3 acel(const dvec3& r, const dvec3& v, double m, double F, double A, double& q, double& x) const { const double d = length(r), V = length(v); dvec3 a = r * (-mu / (d * d * d)) + dvec3(2 * W * v.y + W * W * r.x, -2 * W * v.x + W * W * r.y, 0); double pa = 0; x = q = 0; if (d - R < top) { const AirState s = airAt(b, maxv(-3e3, d - R)); const dvec3 va = v - viento(r, d); const double Va = length(va); q = .5 * s.rho * Va * Va; x = q * area(Va / maxv(1., s.a)) / m; pa = s.p; if (Va > 1e-6) { a -= va * (x / Va); const double ar = gira > 0 ? arriba : alza; if (ar != 0) { const dvec3 n = r / d - va * (dot(r, va) / (d * Va * Va)); const double l = length(n); if (l > 1e-6) a += n * (x * (sus ? ar * tabla(*sus, Va / maxv(1., s.a)) : ar) / l); } } } if (F > 0 && V > 1e-6) { const double y = maxv(0., F - pa * A) / m; x += y; a -= v * (y / V); } return a; }
    void paso(P& s, double h, double F, double A, double md) const { double q, x, q0, x0; const double m = s.m - md * h * .5; dvec3 a1 = acel(s.r, s.v, m, F, A, q0, x0), r2 = s.r + s.v * (h / 2), v2 = s.v + a1 * (h / 2), a2 = acel(r2, v2, m, F, A, q, x), r3 = s.r + v2 * (h / 2), v3 = s.v + a2 * (h / 2), a3 = acel(r3, v3, m, F, A, q, x), r4 = s.r + v3 * h, v4 = s.v + a3 * h, a4 = acel(r4, v4, m, F, A, q, x); s.r += (s.v + v2 * 2 + v3 * 2 + v4) * (h / 6); s.v += (a1 + a2 * 2 + a3 * 2 + a4) * (h / 6); s.m -= md * h; s.t += h; s.q = maxv(s.q, q0); s.g = maxv(s.g, x0); }
    double tranco(const P& s) const { const double d = length(s.r), al = d - R, vr = std::fabs(dot(s.v, s.r)) / d, V = length(s.v); if (al > top) return clampv((al - top) / maxv(50., vr) * .5, .5, 25.); double q, x; acel(s.r, s.v, s.m, 0, 0, q, x); return clampv(minv(al > top * .6 ? 2. : 900 / maxv(40., vr), .3 * V / maxv(.05, x)), .02, 6.); }
    // Cae hasta la altura hs sobre el radio medio.
    P cae(P s, double hs, const Quema& e = {}) const { bool hecha = !e.E; const double t0 = s.t; for (int i = 0; i < 6000 && s.t < 40000; i++) { const double tg = s.t - t0; arriba = tg < gira ? std::cos(desde + barre * minv(1., (tg + .5) / gira)) : alza; const double al = length(s.r) - R; abren(s, al); if (al < top * .7) s.dentro = true; if (s.dentro) s.sube = maxv(s.sube, al); if (al <= hs && dot(s.v, s.r) < 0) { s.ok = true; break; } double h = tranco(s); if (tg < gira) h = minv(h, 1.); if (!hecha && al < e.alt && dot(s.v, s.r) < 0) { const double V = length(s.v); if (V <= e.v) hecha = true; else { double a = e.E->F * e.k / s.m; h = minv(minv(h, 2.), maxv(.05, (V - e.v) / a)); paso(s, h, e.E->F * e.k, e.E->A, e.E->md * e.k); continue; } } P a = s; paso(s, h, 0, 0, 0); const double a1 = length(s.r) - R; if (a1 < hs && dot(s.v, s.r) < 0 && al > hs) { double f = (al - hs) / maxv(1e-9, al - a1); a.q = s.q; a.g = s.g; paso(a, h * f, 0, 0, 0); a.ok = true; s = a; break; } } s.h = length(s.r) - R; colg = 0; return s; }
    // Frena en contra de la velocidad con el motor al k de su empuje hasta la rapidez vf. h: altura donde lo logra; si toca antes hs, cuanto mas abajo haria falta.
    P frena(P s, const Emp& E, double k, double vf, double hs, double demora) const {
        if (demora > 0) { double q = s.q, g = s.g; paso(s, demora, 0, 0, 0); s.q = maxv(q, s.q); s.g = maxv(g, s.g); } const double t0 = s.t; for (int i = 0; i < 900; i++) { const double V = length(s.v), al = length(s.r) - R; double q, x; acel(s.r, s.v, s.m, E.F * k, E.A, q, x); const double g = mu / sqr(length(s.r)), neta = maxv(.2, x - g * maxv(0., -dot(s.v, s.r) / maxv(1e-9, V * length(s.r)))); if (V <= vf) { s.ok = true; s.h = al; return s; } if (al < hs) { s.h = al - (V * V - vf * vf) / (2 * neta); return s; } if (s.t - t0 > 400 || s.m < 1) break; double h = clampv(.06 * V / maxv(.5, x), .02, 1.5); h = minv(h, maxv(.01, (V - vf) / neta)); paso(s, h, E.F * k, E.A, E.md * k); }
        s.h = -1e6; return s; }
};

// Copia de la nave en la posicion en que cae: patas guardadas y rejillas abiertas.
inline std::shared_ptr<Vessel> copiaCaida(const Vessel& v) { auto m = std::make_shared<Vessel>(v); m->curThrust = 0; for (auto& p : m->parts) { p.thrust = 0; if (p.is(PT::Leg)) p.dep = 0; if (p.is(PT::GridFin)) { p.dep = 1; p.defl = 0; } } return m; }
inline std::vector<double> tablaCola(Vessel& m, BodyId b, double eje) { std::vector<double> t; AirState A = airAt(b, b == EARTH ? 9e3 : b == MARS ? 4e3 : 56e3); for (int i = 0; i <= 28; i++) { double M = maxv(.15, i * .25), q = .5 * A.rho * sqr(M * A.a); dvec3 F, T; m.airForces(A, dvec3(0, 0, -eje * M * A.a), F, T); t.push_back(maxv(1e-6, F.z * eje / q)); } return t; }
inline dvec3 plano(const dvec3& e, const dvec3& u) { return e - u * dot(e, u); }
bool ajuste(const Vessel& v, double t, const Caida& C, const Quema& eb, const dvec3& toca, double dura, const dvec3& gol, double hs, Maneuver& m);   // correccion en el vacio hacia el lugar

// ---------- Naves que caen de panza ----------
inline bool conFlaps(const Vessel& v) { return length2(v.panza()) > .5; }
inline double holgura(const Vessel& v) { return conFlaps(v) ? 1.22 : 1.45; }   // empuje sobre peso que tiene que sobrar para el final: la nave de panza llega con lo justo de motores, asi puede flotar
double alfaPanza(double M);                                    // angulo de ataque previsto por Mach: acostada a medias arriba, de plano al final
void tablaPanza(Vessel& m, BodyId b, std::vector<double>& cd, std::vector<double>& sus);   // area de resistencia y sustentacion por unidad de resistencia, por Mach, con los flaps repartidos para sostener ese angulo
constexpr double PANZA_K = .62;                                // que parte de la sustentacion apunta hacia arriba en el plan: queda margen para alargar y para acortar

// Donde la frenada le entrega la nave al tramo final: altura sobre el radio medio y rapidez. fn: que parte de los motores sigue andando despues; piso: altura del centro de masa con la nave apoyada.
struct Remate { double h = 0, v = 0; bool flota = false; };
inline Remate remate(const Vessel& v, const Emp& E, double pa, double fn, double m, double g, double piso) { Remate q; const double am = E.mx(pa) * fn / m - g, an = E.mi(pa) * fn / m - g, ad = an + .55 * (am - an); q.flota = E.mi(pa) * fn < .84 * m * g; const double al = q.flota ? clampv(18 * minv(am, 12.), 40., 160.) : clampv(22 * ad, clampv(v.len * .9, 25., 60.), conFlaps(v) ? 90. : 450.); q.h = piso + al; q.v = q.flota ? minv(std::sqrt(maxv(0., am) * al) * .7, 22.) : std::sqrt(sqr(1.4) + 2 * maxv(0., ad) * al); return q; }

} // namespace ig

// Ayudas internas del piloto automatico, compartidas entre sus archivos.
#pragma once
#include "sim/autopilot.h"

namespace ig {

static const dvec3 ZZ(0, 0, 1); static const double G0 = 9.80665;
inline double thrustNow(const Vessel& v, double pa) { return maxv(1., v.maxThrust(pa)); }
inline bool burning(const Vessel& v) { for (auto& p : v.parts) if (p.thrust > 0 && !p.is(PT::Rcs)) return true; return false; }
inline double tailDv(const Vessel& v) { double s = 0; for (auto& p : v.parts) if (p.is(PT::Engine) && p.thrust > 0) s += p.thrust * (p.e.spool * .10 + .01); return s / v.mass; }   // lo que todavia empuja despues del corte
// Hasta donde se puede abrir el acelerador sin que el empuje, si pasa corrido del centro de masa, le gane a lo que la nave tiene para apuntar: cardanes, chorros y ruedas.
inline double giroLim(const Vessel& v) {
    dvec3 M(0), g(0), q(0); for (auto& p : v.parts) { if (p.k.torque > 0 && !p.dead && !p.off && v.charge > 0) { q.x += p.k.torque; q.y += p.k.torque; } if (!p.is(PT::Engine) || !p.active || p.dead || p.stby) continue; const double F = p.e.F * p.cfg.thr, s = p.cfg.gimbal ? (p.e.gimbal > 0 ? std::sin(p.e.gimbal) : p.e.vernier > 0 ? .13 * std::sin(p.e.vernier) : 0) : 0; const dvec3 a = p.at3({0, 0, p.L * .8}) - v.com; M += cross(a, p.rot * ZZ) * F; for (const dvec3& e : {dvec3(1, 0, 0), dvec3(0, 1, 0)}) { const dvec3 m = cross(a, p.rot * e) * (F * s); g.x += std::fabs(m.x); g.y += std::fabs(m.y); } }
    for (auto& t : v.rcs) if (!v.parts[(size_t)t.part].off && v.propLeft(t.part, t.prop) > 1e-3) { const dvec3 m = cross(t.p - v.com, t.d * t.F); q.x += std::fabs(m.x) * .5; q.y += std::fabs(m.y) * .5; }
    double k = 1; for (int a = 0; a < 2; a++) { const double f = std::fabs(M[a]) - .8 * g[a]; if (f > 1e-9) k = minv(k, .7 * q[a] / f); } return maxv(k, .02);
}
inline dvec3 pole(BodyId b, double t) { return normalize(bodyRot(b, t) * ZZ); }
inline double rcsAxial(const Vessel& v) { double s = 0; for (auto& t : v.rcs) if (t.d.z > .3 && v.propLeft(t.part, t.prop) > 1e-3) s += t.F * t.d.z; return s; }   // empuje hacia adelante de los chorros
// Giro mas rapido (rad/s) que se puede arrancar y frenar gastando a lo sumo la fraccion f del propelente de los chorros.
inline double giroRcs(const Vessel& v, double f) { double J = 0, M = 0; int k = 0; for (auto& t : v.rcs) { double q = v.propLeft(t.part, t.prop); J = maxv(J, q * t.isp * G0); if (q > 1e-6) { M += std::fabs(t.p.z - v.com.z); k++; } } return k ? f * J * (M / k) / (2 * maxv(1., maxv(v.I.c[0].x, v.I.c[1].y))) : 0; }
// Aceleracion que dan los chorros hacia cada lado de la nave.
struct Lados { dvec3 mas, menos; double lado() const { return minv(minv(mas.x, menos.x), minv(mas.y, menos.y)); } double largo() const { return minv(mas.z, menos.z); } double peor() const { return minv(lado(), largo()); } };
inline Lados lados(const Vessel& v) { Lados l; for (auto& t : v.rcs) { if (v.parts[(size_t)t.part].off || v.propLeft(t.part, t.prop) < 1e-3) continue; for (int a = 0; a < 3; a++) { const double f = t.d[a] * t.F / v.mass; (f > 0 ? l.mas : l.menos)[a] += std::fabs(f); } } return l; }
inline double dvChorros(const Vessel& v) { double J = 0; for (auto& t : v.rcs) J = maxv(J, v.propLeft(t.part, t.prop) * t.isp * G0); return J / v.mass; }
// Lleva la velocidad a la pedida con los chorros, sin cambiar la orientacion. dv: lo que falta, en el marco inercial; tau: en cuantos segundos corregirlo; zona: error que se deja pasar.
inline void empujar(Vessel& v, const Lados& l, const dvec3& dv, double tau, double zona) { const dvec3 e = rotInv(v.q, dv); dvec3 u(0); for (int a = 0; a < 3; a++) { const double am = e[a] > 0 ? l.mas[a] : l.menos[a]; if (std::fabs(e[a]) > zona && am > 1e-6) u[a] = clampv(e[a] / (am * tau), -1., 1.); } v.ctl.trans = u; v.ctl.rcs = true; }
// Aceleracion (marco inercial) que le hace el aire: lo que se siente menos el empuje, las toberas corridas y los chorros.
inline dvec3 delAire(const Vessel& v) { dvec3 F = v.aFelt * v.mass - ZZ * v.curThrust; for (auto& p : v.parts) if (p.thrust > 0 && (p.gim.x != 0 || p.gim.y != 0)) F -= p.rot * dvec3(std::sin(p.gim.x), std::sin(p.gim.y), 0) * p.thrust; for (auto& t : v.rcs) if (t.on > 0) F -= t.d * (t.F * t.on); return v.q * F / v.mass; }
// Segundos que aguanta la bateria con el mando prendido; infinito si algo la recarga o hay tripulacion.
inline double aguante(const Vessel& v) { double kw = 0; for (auto& p : v.parts) { if (p.dead) continue; if (p.is(PT::Panel) || p.is(PT::Generator) || (p.is(PT::Capsule) && p.cfg.crew != 0)) return 1e30; if ((p.is(PT::Command) || p.is(PT::Sensor)) && !p.off) kw += p.k.w; else if (p.is(PT::Wheel) && !p.off) kw += p.k.w * .3; } return kw > 0 ? v.charge / kw * 3600 : 1e30; }

// ---------- Orbita ----------
inline Maneuver bajarA(BodyId b, double t, const dvec3& r, const dvec3& v, double td, double rp) { double mu = body(b).mu; dvec3 a, w; kepler(mu, r, v, td - t, a, w); double R = length(a); dvec3 h = normalize(cross(normalize(cross(a, w)), a)); Maneuver m; m.t = td; m.dv = tmul(orbitAxes(a, w), h * std::sqrt(2 * mu * rp / (R * (R + rp))) - w); return m; }
inline double anguloA(const dvec3& r, const dvec3& s, const dvec3& n) { return wrapTau(std::atan2(dot(cross(r, s), n), dot(r, s))); }   // cuanto falta para pasar sobre s girando alrededor de n
// Lo que queda de la nave despues de soltar todos los separadores: la capsula con su escudo y sus paracaidas.
inline Vessel soloCapsula(const Vessel& v0) { Vessel v = v0; for (int g = 0; g < 40; g++) { int mi = mainPart(v), k = -1; bool dentro = false; for (size_t i = 0; i < v.parts.size() && k < 0; i++) if (v.parts[i].is(PT::Decoupler) || v.parts[i].is(PT::Escape) || v.parts[i].is(PT::Fairing)) { if (!v.parts[i].is(PT::Decoupler)) { if (v.parts[i].parent >= 0) k = (int)i; } else { auto j = v.sepJoints((int)i); if (!j.empty()) k = j[0]; } if (k >= 0) { dentro = false; for (int q = mi; q >= 0; q = v.parts[(size_t)q].parent) if (q == k) dentro = true; } } if (k < 0) break; Vessel o = v.split(k); if (dentro) v = o; } return v; }

// ---------- Motores ----------
// Lo que pueden dar juntos los motores listos: empuje en vacio, perdida por presion, minimo de regulacion, consumo y demora del arranque.
struct Emp {
    double F = 0, A = 0, mn = 0, md = 0, sp = 0; int n = 0;
    double mx(double pa) const { return maxv(0., F - pa * A); } double mi(double pa) const { return maxv(0., F * mn - pa * A); }
    double mando(double T, double pa) const { return F > 0 ? clampv((T + pa * A) / F, mn, 1.) : 0; } double ve() const { return md > 0 ? F / md : 3000; }
};
inline Emp emp(const Vessel& v) { Emp e; for (auto& p : v.parts) if (p.is(PT::Engine) && p.active && !p.dead && !p.stby) { double k = p.cfg.thr; e.F += p.e.F * k; e.A += p.e.areaEff(); e.mn = maxv(e.mn, p.e.thrMin); e.md += p.e.mdot() * k; e.sp = maxv(e.sp, p.e.spool); e.n++; } return e; }
inline std::vector<int> vivos(const Vessel& v) { std::vector<int> o; for (size_t i = 0; i < v.parts.size(); i++) { const VPart& p = v.parts[i]; if (!p.is(PT::Engine) || p.dead || p.stby || (p.stage > maxv(1, v.stage) && !p.active) || (p.rot * ZZ).z < .9 || (p.es == ES::Off && p.ign <= 0) || v.propLeft((int)i, p.e.prop) <= 1e-3 * v.propCap((int)i, p.e.prop)) continue; o.push_back((int)i); } return o; }
constexpr double PESO_PANZA = 350, PESO_TOPE = 560;   // masa sobre superficie de frenado (kg/m2) con que conviene entrar de panza, y la que ya funde los flaps
inline double propMotor(const Vessel& v) { double s = 0; std::vector<int> vio; for (int i : vivos(v)) { int g = v.parts[(size_t)i].group * 100 + v.parts[(size_t)i].e.prop; if (std::find(vio.begin(), vio.end(), g) != vio.end()) continue; vio.push_back(g); s += v.propLeft(i, v.parts[(size_t)i].e.prop); } return s; }
// Deja andando los n motores mas centrados y mejor repartidos; devuelve cuanto quedo corrido el empuje (m).
inline double elegir(Vessel& v, const std::vector<int>& L, int n, bool aplica = true) {
    if (L.empty()) return 0; n = clampv(n, 1, (int)L.size()); std::vector<int> mejor; double bj = 1e30, bs = 0; for (int modo = 0; modo < 2; modo++) { std::vector<int> s; dvec2 S(0, 0); double rr = 0; while ((int)s.size() < n) { int bk = -1; double b = 1e30; for (int i : L) { if (std::find(s.begin(), s.end(), i) != s.end()) continue; dvec3 d = v.parts[(size_t)i].at3({0, 0, 0}) - v.com; double r2 = d.x * d.x + d.y * d.y; if (modo && s.empty() && r2 < .01) continue; double j = sqr(S.x + d.x) + sqr(S.y + d.y) + .02 * r2; if (j < b) { b = j; bk = i; } } if (bk < 0) break; dvec3 d = v.parts[(size_t)bk].at3({0, 0, 0}) - v.com; S.x += d.x; S.y += d.y; rr += d.x * d.x + d.y * d.y; s.push_back(bk); } if ((int)s.size() < n) continue; double x = std::hypot(S.x, S.y) / n, j = x * 10 + std::sqrt(rr / n); if (j < bj) { bj = j; bs = x; mejor = s; } }
    if (aplica) for (int i : L) { VPart& p = v.parts[(size_t)i]; p.active = std::find(mejor.begin(), mejor.end(), i) != mejor.end(); } return bs;
}
// Si los cardanes compensan sin esfuerzo que el empuje pase a x metros del centro de masa. A las naves con flaps, que se posan con uno o dos de sus motores del medio, se les deja usar hasta el 40 % del giro de la tobera.
inline bool centrado(const Vessel& v, double x) { if (x <= .06 * v.len / 10 + .02) return true; if (length2(v.panza()) < .5) return false; double z = 0, g = 0; int n = 0; for (auto& p : v.parts) if (p.is(PT::Engine) && p.active && !p.dead) z += p.at3({0, 0, p.L * .8}).z, g = maxv(g, p.e.gimbal), n++; return n && x < std::tan(.4 * g) * maxv(1., v.com.z - z / n); }
// Cuantos motores conviene usar para posarse: los menos posibles que todavia frenen con holgura.
inline int cuantos(const Vessel& v0, const std::vector<int>& L, double masa, double g, double pa, double holgura) { Vessel v = v0; int n = 1; for (; n < (int)L.size(); n++) { double x = elegir(v, L, n); if (!centrado(v, x)) continue; if (emp(v).mx(pa) > holgura * masa * g) break; } return n; }

// Segundos que tarda la nave en ponerse como se le pide: los propios del mando, o mas si toberas, chorros y aletas la giran despacio.
inline double giraA(const Vessel& v) { return maxv(1e-4, minv(v.authority.x / maxv(1., v.I.c[0].x), v.authority.y / maxv(1., v.I.c[1].y))); }   // aceleracion de giro, rad/s2
inline bool suelto(const Vessel& v) { for (size_t i = 0; i < v.parts.size(); i++) if (const VPart& p = v.parts[i]; p.is(PT::Engine) && p.active && !p.dead && p.e.F > 3000 && v.cabecera((int)i, p.e.prop) < p.e.mdot() * 3) return true; return false; }   // hay que asentar el propelente antes de encender: algun motor grande no tiene tanque de cabecera, que esta siempre lleno
inline double demora(const Vessel& v) { return clampv(maxv(2 / (clampv(5.2 / std::sqrt(maxv(v.len, .4)), .5, 6.) * clampv(v.ctl.agil, .3, 3.)), 1.6 * std::sqrt(.1 / giraA(v))), .3, 6.); }

// ---------- Suelo ----------
// Cuanto quedan los pies por debajo del centro de masa con las patas abiertas y la nave derecha.
inline double pies(const Vessel& v) { double z = 0; for (auto& c : v.touch) { const VPart& p = v.parts[(size_t)c.part]; dvec3 lp = c.lp; double ex = 0; if (c.kind == 1) { const PartDef& d = *p.def; lp = (d.legP + d.legF) * (p.D / d.d[2]); } else if (c.kind == 2) ex = p.def->wheelR * p.D / p.def->d[2]; z = minv(z, (p.at3(lp) - v.com).z - ex); } return -z; }
inline double huella(const Vessel& v) { double r = 0; for (auto& c : v.touch) { const VPart& p = v.parts[(size_t)c.part]; dvec3 lp = c.lp; if (c.kind == 1) { const PartDef& d = *p.def; lp = (d.legP + d.legF) * (p.D / d.d[2]); } dvec3 x = p.at3(lp) - v.com; if (x.z < 0) r = maxv(r, std::hypot(x.x, x.y)); } return clampv(r, 1., 30.); }
// Cuanto cuelga por debajo de las patas abiertas algo que no es pata ni rueda (m); muy negativo si no tiene patas.
inline double bajoPatas(const Vessel& v) { double zp = 1e9, zo = 1e9; for (auto& c : v.touch) { const VPart& p = v.parts[(size_t)c.part]; if (c.kind == 1) { const PartDef& d = *p.def; zp = minv(zp, p.at3((d.legP + d.legF) * (p.D / d.d[2])).z); } else if (c.kind != 2) zo = minv(zo, p.at3(c.lp).z); } return zp > 1e8 ? -1e9 : zp - zo; }
// Como queda la nave despues de pedir esa etapa: lo que se suelta se va y los motores que enciende quedan listos.
inline Vessel trasEtapa(const Vessel& v, int et) {
    Vessel m = v; for (int g = 0; g < 12; g++) { const int mi = mainPart(m); int k = -1; for (size_t i = 0; i < m.parts.size() && k < 0; i++) { const VPart& p = m.parts[i]; if (p.stage != et) continue; if (p.corta()) { auto j = m.sepJoints((int)i); if (!j.empty()) k = j[0]; } else if ((p.is(PT::Fairing) || p.is(PT::Escape)) && p.parent >= 0) k = (int)i; } if (k <= 0) break; bool dentro = false; for (int q = mi; q >= 0; q = m.parts[(size_t)q].parent) dentro = dentro || q == k; Vessel o = m.split(k); if (dentro) m = std::move(o); }
    m.stage = et; for (auto& p : m.parts) if (p.stage == et && p.is(PT::Engine)) p.active = true; return m;
}
inline double desnivel(BodyId b, const dvec3& d, double paso) { const Terrain& T = Terrain::get(); dmat3 E = enuBasis(d); double e = paso / body(b).radius, h0 = T.height(b, d), x1 = T.height(b, normalize(d + E.c[0] * e)), x0 = T.height(b, normalize(d - E.c[0] * e)), y1 = T.height(b, normalize(d + E.c[1] * e)), y0 = T.height(b, normalize(d - E.c[1] * e)); return std::hypot(x1 - x0, y1 - y0) / (2 * paso) + (std::fabs(x1 + x0 - 2 * h0) + std::fabs(y1 + y0 - 2 * h0)) / (2 * paso); }
// El lugar parejo mas cercano a d: mira la pendiente a la escala de las patas y la del terreno de alrededor.
inline dvec3 llano(BodyId b, const dvec3& d, double radio, double paso) {
    auto nota = [&](const dvec3& x) { return desnivel(b, x, paso) + desnivel(b, x, paso * 4) * .6; }; double bj = nota(d); dvec3 mejor = d; if (bj < .05) return d; dmat3 E = enuBasis(d); double R = body(b).radius; const int N = 260; for (int k = 1; k <= N; k++) { double r = radio * std::sqrt(k / (double)N), a = k * 2.399963; dvec3 x = normalize(d + (E.c[0] * std::cos(a) + E.c[1] * std::sin(a)) * (r / R)); if (b == EARTH && Terrain::get().ground(b, x).water) continue; double j = nota(x) + .04 * r / radio; if (j < bj) { bj = j; mejor = x; } if (bj < .05) break; } return mejor; }

} // namespace ig

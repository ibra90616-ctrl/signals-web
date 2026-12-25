#include "sim/world.h"

namespace ig {

static const dvec3 ZZ(0, 0, 1);
static double P0(double tnt, double d) { double Z = maxv(.15, d / std::cbrt(maxv(tnt, 1e-6))); return (84 / Z + 270 / (Z * Z) + 700 / (Z * Z * Z)) * 1000; }   // sobrepresion (Pa) a distancia d
Vessel* World::add(Vessel&& v) { vessels.push_back(std::make_unique<Vessel>(std::move(v))); auto* p = vessels.back().get(); p->id = next_++; return p; }
Vessel* World::find(u32 id) { for (auto& v : vessels) if (v->id == id) return v.get(); return nullptr; }
void World::clear() { vessels.clear(); events.clear(); props.clear(); pend_.clear(); apart_.clear(); soft_.clear(); nocap_.clear(); boxes.clear(); focus = 0; warp = 1; acc_ = 0; }

Env World::env(const Vessel& v, double tt) const {
    Env e; e.t = tt; e.rot = bodyRot(v.body, tt); e.om = bodyOmega(v.body, tt); e.wx = wx; e.boxes = v.body == boxBody && !boxes.empty() ? &boxes : nullptr; e.failures = failures; double d = 0; if (v.body == SUN) { d = maxv(length(v.r), 1e9); e.sun = v.r * (-1 / d); e.solar = 1361 * sqr(1.495978707e11 / d); return e; }   // en viaje entre planetas la nave ve el Sol desde donde esta
    dvec3 s = sunDirFixed(v.body, tt, &d); e.sun = e.rot * s; e.solar = 1361 * sqr(1.495978707e11 / d); double c = dot(v.r, e.sun), R = body(v.body).radius; if (c < 0 && length2(v.r) - c * c < R * R) e.solar = 0; return e;
}

Vessel* World::launch(const Craft& c, const LaunchSite& s, int mode) {
    Vessel v = Vessel::fromCraft(c); if (v.parts.empty()) return nullptr; const Body& B = body(s.body); v.body = s.body; dvec3 dir = geoDir(s.lat, s.lon); dmat3 E = enuBasis(dir); double alt = std::isfinite(s.alt) ? s.alt : Terrain::get().surfaceAlt(s.body, dir), g = B.g0(), cy = std::cos(s.yaw), sy = std::sin(s.yaw);
    // la nariz mira hacia donde esta la punta del cohete
    dquat q = fromMat3(dmat3(E * dvec3(cy, sy, 0), E * dvec3(-sy, cy, 0), E * ZZ)); int lv = c.level(); double rodL = 0, tube = 0; bool agua = v.ws.nozzle >= 0;
    for (auto& p : c.parts) if (p.def->type == PT::Launcher) { std::string k = p.def->x["clase"].str(); rodL = k == "agua" ? .22 : p.L; if (k == "agua") tube = p.def->xn("tubo", .2); }
    if (mode == 0) mode = rodL > 0 || (lv <= 2 && v.len < 9) ? 2 : 1; if (mode == 2 && rodL <= 0) { rodL = agua ? .22 : lv <= 1 ? 1 : 3.6; if (agua) tube = .2; }
    if (mode == 3) for (auto& p : v.parts) if (p.is(PT::Leg)) p.dep = p.want = 1;   // apoyada en el suelo de otro mundo: arranca parada sobre las patas abiertas
    auto pie = [&](const Contact& k) { const VPart& p = v.parts[(size_t)k.part]; return p.at3(k.kind == 1 && p.dep > .5 ? (p.def->legP + p.def->legF) * (p.D / p.def->d[2]) : k.lp); };
    double lo = 1e9; for (auto& k : v.touch) { const VPart& p = v.parts[(size_t)k.part]; lo = minv(lo, pie(k).z - (k.kind == 2 ? p.def->wheelR * p.D / p.def->d[2] : 0)); } for (auto& p : v.parts) if (!p.ph.lateral) lo = minv(lo, p.at3({0, 0, 0}).z); double base = alt + (mode == 2 ? agua ? .22 : lv <= 1 ? .12 : .5 : mode == 1 ? 0 : 0) + (mode == 3 ? .002 : 0);
    if (!std::isfinite(s.alt) && mode != 2) { double z = alt, rb = 0; for (auto& k : v.touch) { dvec3 p = pie(k); if (p.z < lo + .15 * v.len) rb = maxv(rb, std::hypot(p.x, p.y)); } for (int k = 0; k < 16 && rb > 0; k++) { double a = TAU * k / 8, rr = rb * (k < 8 ? 1 : .5); z = maxv(z, Terrain::get().surfaceAlt(s.body, normalize(dir * B.radius + E * dvec3(std::cos(a), std::sin(a), 0) * rr))); } base += z - alt; }   // terreno desparejo: apoya en el punto mas alto que queda debajo
    dvec3 up = dir; if (mode == 2 && s.tilt > 0) { dvec3 h = E * dvec3(std::sin(s.tiltDir), std::cos(s.tiltDir), 0); dquat k = fromTo(dir, normalize(dir * std::cos(s.tilt) + h * std::sin(s.tilt))); q = normalize(k * q); up = k * dir; }
    dvec3 pf = dir * (B.radius + base) - q * dvec3(0, 0, lo); dquat Q = bodyRot(s.body, t); v.pinP = pf; v.pinQ = q; v.q = normalize(Q * q); v.r = Q * pf + v.q * v.com; v.v = cross(bodyOmega(s.body, t), v.r); v.w = rotInv(v.q, bodyOmega(s.body, t)); v.ctl.att = v.q; v.ws.tube = tube; v.settle = 1; v.stage = 0; v.ctl.thr = 1; if (v.controllable()) v.ctl.sas = Sas::Hold;
    if (mode == 1) v.held = true; else if (mode == 2) { v.rail = true; v.railD = up; v.railL = rodL; } for (auto& p : v.parts) p.T = B.atmTop > 0 ? airAt(s.body, alt).T : 270; (void)g;
    for (auto& p : c.parts) if (p.def->type == PT::Launcher || p.def->type == PT::Clamp) { GroundProp o; o.def = p.def; o.D = p.D; o.L = p.L; o.D2 = p.D2; o.paint = p.paint; o.body = s.body; o.pos = pf + q * p.pos; o.rot = normalize(q * p.rot); props.push_back(o); }
    Vessel* r = add(std::move(v)); Env e = env(*r, t); r->instruments(e); r->groundT = -1e9; r->instruments(e); if (!focus) focus = r->id; return r;
}
Vessel* World::place(Vessel&& v, BodyId b, const dvec3& r, const dvec3& vel, const dquat& q) { v.body = b; v.r = r; v.v = vel; v.q = q; v.w = dvec3(0); v.ctl.att = q; v.held = v.rail = v.rest = v.coast = false; v.acc = r * (-ig::body(b).mu / (length2(r) * length(r))); v.alp = dvec3(0); v.t0 = t; Vessel* p = add(std::move(v)); Env e = env(*p, t); p->instruments(e); if (!focus) focus = p->id; return p; }

void World::ignition(Vessel& v) { v.release = true; if (v.stage < 1) stage(v); }
void World::stage(Vessel& v) { if (v.stage >= v.stages) return; Env e = env(v, t); e.ev = &events; int s = v.stage + 1; auto hay = [&](int k) { for (auto& p : v.parts) if (p.stage == k) return true; return false; }; while (s < v.stages && !hay(s)) s++; if (v.held || v.rail) v.release = true; v.activate(s, e); }

// ---------- Separaciones y roturas ----------
void World::cut(Vessel& v, int k, std::vector<std::unique_ptr<Vessel>>& born, double dv) {
    if (k <= 0 || k >= (int)v.parts.size()) return; VPart& c = v.parts[(size_t)k]; dvec3 jp = c.Jp, jn = c.Jn; Vessel o = v.split(k); double m = o.mass * v.mass / (o.mass + v.mass);
    if (dv > 0) { auto kick = [&](Vessel& s, double g) { dvec3 J = jn * (m * dv * g), a = jp; s.v += s.q * (J / s.mass); s.w += s.Iinv * cross(a - s.com, J) * .35; }; kick(o, 1); kick(v, -1); }
    auto falta = [&](const Vessel& s) { int n = 0; for (auto& p : s.parts) if (!p.dead && p.stage > v.stage) n++; return n; };
    auto gente = [](const Vessel& s) { for (auto& p : s.parts) if (p.is(PT::Capsule) && p.def->xn("trip") > 0 && p.cfg.crew != 0) return true; return false; }; const bool salva = v.ctl.abort && gente(o) != gente(v);
    if (salva ? gente(o) : o.controllable() && (!v.controllable() || (falta(o) > 0 && falta(v) == 0))) { std::swap(v, o); std::swap(v.id, o.id); }   // la identidad sigue al pedazo que se puede manejar; si los dos pueden, al que todavia tiene etapas por delante
    
    const VPart* sat = nullptr; for (auto& p : o.parts) if (p.is(PT::Satellite) && !p.dead) { sat = &p; break; }
    o.debris = !o.controllable() && !sat; o.name = sat && !o.controllable() ? sat->def->name[0] : v.name; if (o.debris) { o.ctl.thr = maxv(o.ctl.thr, 0.); o.ctl.sas = Sas::Off; o.ctl.rot = dvec3(0); } auto p = std::make_unique<Vessel>(std::move(o)); p->id = next_++; apart_[((u64)minv(p->id, v.id) << 32) | maxv(p->id, v.id)] = t + 4; born.push_back(std::move(p));
}
void World::separate(Vessel& v, int k, Env& e, std::vector<std::unique_ptr<Vessel>>& born) {
    VPart& p = v.parts[(size_t)k]; p.sep = false; double dv = p.def->xn("dv", 1) * p.cfg.force; v.emit(e, Ev::Separate, k, p.D);
    if (p.is(PT::Fairing)) { // se abre en dos mitades
        VPart f = p; f.sep = false; f.parent = -1; f.half = true; f.shield = false; f.dry *= .5; int par = p.parent; Vessel base = v; if (par < 0) return; for (auto& c : v.parts) if (c.parent == k) c.parent = par; std::vector<VPart> q; std::vector<int> m(v.parts.size(), -1); for (size_t i = 0; i < v.parts.size(); i++) if ((int)i != k) { m[i] = (int)q.size(); q.push_back(v.parts[i]); } for (auto& c : q) if (c.parent >= 0) c.parent = m[(size_t)c.parent]; v.parts.swap(q); v.rebuild(); v.massProps(true);
        for (int i = 0; i < 2; i++) { Vessel h = base; h.parts.clear(); f.halfId = i; f.ph.com = {(i ? -.55 : .55) * f.D / 2, 0, f.L * .42}; h.parts.push_back(f); h.rebuild(); h.massProps(true); h.name = "Cofia"; h.debris = true; h.held = h.rail = false; h.ctl = Controls(); h.t0 = v.t0; dvec3 x = f.rot * dvec3(i ? -1 : 1, 0, 0); h.v += h.q * (x * 2.6); h.w += f.rot * dvec3(0, i ? -.22 : .22, 0); auto o = std::make_unique<Vessel>(std::move(h)); o->id = next_++; apart_[((u64)minv(o->id, v.id) << 32) | maxv(o->id, v.id)] = t + 6; born.push_back(std::move(o)); } return; }
    if (p.is(PT::Dispenser)) { // cada satelite sale a resorte por su boca, a lo largo de su eje; los que salen juntos llevan velocidades apenas distintas
        const int uid = p.uid; for (int g = 0; g < 64; g++) { int d = -1, c = -1; for (size_t i = 0; i < v.parts.size(); i++) if (v.parts[i].uid == uid) d = (int)i; for (size_t i = 0; i < v.parts.size() && c < 0; i++) if (d >= 0 && v.parts[i].parent == d) c = (int)i; if (c < 0) break; const dvec3 ax = v.q * (v.parts[(size_t)c].rot * ZZ); const double M = v.mass; cut(v, c, born); Vessel& o = *born.back(); const double u = dv * (1 + .06 * g); o.v += ax * (u * (M - o.mass) / M); v.v -= ax * (u * o.mass / M); } return; }
    if (p.is(PT::Decoupler)) p.dead = true; if (p.def->x["radial"].b()) { const int uid = p.uid; for (int g = 0; g < 8 && k >= 0; g++) { auto j = v.sepJoints(k); if (j.empty()) break; cut(v, j[0], born, dv); k = -1; for (size_t i = 0; i < v.parts.size(); i++) if (v.parts[i].uid == uid) k = (int)i; } return; }
    auto j = v.sepJoints(k); if (!j.empty()) cut(v, j[0], born, dv);
}
void World::remove(Vessel& v, int k, Env& e, bool boom, std::vector<std::unique_ptr<Vessel>>& born) {
    if (k < 0 || k >= (int)v.parts.size()) return; int uid = v.parts[(size_t)k].uid; auto idx = [&] { for (size_t i = 0; i < v.parts.size(); i++) if (v.parts[i].uid == uid) return (int)i; return -1; };
    for (int g = 0; g < 200; g++) { int i = idx(), c = -1; if (i < 0) break; for (size_t j = 0; j < v.parts.size(); j++) if (v.parts[j].parent == i) c = (int)j; if (c < 0) break; u32 keep = v.id; cut(v, c, born); (void)keep; if (idx() < 0) { // la pieza quedo en el otro pedazo
            for (auto& b : born) for (size_t j = 0; j < b->parts.size(); j++) if (b->parts[j].uid == uid && b.get() != &v) { Vessel& o = *b; remove(o, (int)j, e, boom, born); return; } return; } }
    int i = idx(); if (i < 0) return; VPart& p = v.parts[(size_t)i]; double kg = p.ox + p.fu, tnt = 0; if (kg > 0) { double f = p.is(PT::SolidL) || p.is(PT::SolidS) || p.is(PT::Escape) ? .10 : p.is(PT::Bottle) ? 0 : p.ph.propId >= 0 ? propInfo(p.ph.propId).tnt * (p.is(PT::Tank) && propInfo(p.ph.propId).of > 0 ? minv(1., minv(p.ox, p.fu) * 4 / maxv(kg, 1e-9)) : .4) : .05; tnt = kg * f; } if (p.ph.press > 1e6) tnt += p.ph.press * p.ph.vol / 4.6e6;
    bool ex = boom || tnt > .02; v.emit(e, ex && tnt > .002 ? Ev::Explode : Ev::Crush, i, ex ? std::cbrt(maxv(tnt, .001)) : p.D); if (tnt > .02) { dvec3 c = p.ph.lateral ? p.com : p.at3({0, 0, p.L / 2}); pend_.push_back({v.body, rotInv(e.rot, v.worldAt(c)), tnt, v.id, t + .03}); }
    if (v.parts.size() == 1) { v.parts.clear(); return; } if (p.parent < 0) { cut(v, 1, born); int j = idx(); if (j >= 0 && v.parts.size() == 1) v.parts.clear(); else for (auto& b : born) if (b->parts.size() == 1 && b->parts[0].uid == uid) b->parts.clear(); return; }
    std::vector<std::unique_ptr<Vessel>> tmp; cut(v, i, tmp); if (v.parts.size() == 1 && v.parts[0].uid == uid) { std::swap(*tmp[0], v); u32 a = v.id; v.id = tmp[0]->id; tmp[0]->id = a; }
}
void World::blast(BodyId b, const dvec3& x, double tnt, u32 src) {
    double W = std::cbrt(tnt); for (auto& vp : vessels) { Vessel& v = *vp; if (v.body != b || v.parts.empty()) continue; dquat Q = bodyRot(b, t); dvec3 c = Q * x; double d0 = length(v.r - c); if (d0 > v.radius + 40 * W) continue; bool wake = false;
        for (size_t i = 0; i < v.parts.size(); i++) { VPart& p = v.parts[i]; dvec3 pc = v.worldAt(p.ph.lateral ? p.com : p.at3({0, 0, p.L / 2})); double d = maxv(.05, length(pc - c) - .5 * maxv(p.D, p.ph.lateral ? 0. : p.L * .5)), Z = maxv(.15, d / W), P = (84 / Z + 270 / (Z * Z) + 700 / (Z * Z * Z)) * 1000; if (body(b).atmTop <= 0) P *= .25; double lim = p.is(PT::Tank) || p.is(PT::Fairing) || p.is(PT::Panel) ? 9e4 : p.is(PT::Engine) || p.is(PT::SolidL) ? 5e5 : p.is(PT::Capsule) ? 3e5 : 1.8e5; bool resto = (p.ox + p.fu) > 0; if (P > lim * 2.2 || (P > lim && resto)) { bool queda = !resto && p.def->imp > 9.5 && vessels.size() < 55 && hash01(hash3(p.uid, (i32)v.id, 31)) < (p.is(PT::Engine) ? .9 : P < lim * 60 ? .65 : .35);   // los pedazos duros salen volando en vez de desaparecer
                if (!queda) { if (std::find(v.booms.begin(), v.booms.end(), (int)i) == v.booms.end()) v.booms.push_back((int)i); } else if (p.parent >= 0) { v.cuts.push_back((int)i); v.why.push_back("la onda expansiva lo arranco"); } } else if (P > lim && p.parent >= 0) { v.cuts.push_back((int)i); v.why.push_back("la onda expansiva lo arranco"); }
            dvec3 dir = normalize(pc - c); double A = p.ph.lateral ? p.D * p.L : maxv(p.D * p.L, .1 * p.D * p.D), imp = minv(230 * W * W / maxv(d, .3) * A * .5, p.m * 40); v.v += dir * (imp / v.mass); v.w += v.Iinv * cross(p.com - v.com, rotInv(v.q, dir) * imp) * .4; wake = true; } if (wake) { v.rest = false; if (v.held && P0(tnt, d0) > 4e4) v.held = false; } }
    (void)src;
}
void World::settle(Vessel& v, Env& e, std::vector<std::unique_ptr<Vessel>>& born) {
    auto uidOf = [&](int i) { return i >= 0 && i < (int)v.parts.size() ? v.parts[(size_t)i].uid : -1; }; auto idx = [&](int u) { for (size_t i = 0; i < v.parts.size(); i++) if (v.parts[i].uid == u) return (int)i; return -1; };
    if (!v.crushed.empty() || !v.booms.empty()) { std::vector<int> c, b; for (int i : v.crushed) c.push_back(uidOf(i)); for (int i : v.booms) b.push_back(uidOf(i)); v.crushed.clear(); v.booms.clear(); v.cuts.clear(); v.why.clear(); std::vector<std::pair<int, bool>> all; for (int u : b) all.push_back({u, true}); for (int u : c) all.push_back({u, false}); for (auto& a : all) { int i = idx(a.first); if (i >= 0) { remove(v, i, e, a.second, born); continue; } for (size_t k = 0; k < born.size(); k++) { int j = -1; for (size_t q = 0; q < born[k]->parts.size(); q++) if (born[k]->parts[q].uid == a.first) j = (int)q; if (j >= 0) { remove(*born[k], j, e, a.second, born); break; } } } if (v.parts.empty()) return; }
    if (!v.cuts.empty()) { std::vector<std::pair<int, std::string>> c; for (size_t i = 0; i < v.cuts.size(); i++) c.push_back({uidOf(v.cuts[i]), i < v.why.size() ? v.why[i] : ""}); v.cuts.clear(); v.why.clear(); for (auto& a : c) { int i = idx(a.first); if (i > 0) { v.emit(e, Ev::Break, i, v.parts[(size_t)i].D, a.second); cut(v, i, born); } } }
    for (int g = 0; g < 40; g++) { int k = -1; for (size_t i = 0; i < v.parts.size(); i++) if (v.parts[i].sep) k = (int)i; if (k < 0) break; separate(v, k, e, born); }
}

// Choque entre vehiculos: puntos de uno contra los cuerpos del otro.
void World::collide(Vessel& a, Vessel& b, double h) {
    auto pass = [&](Vessel& A, Vessel& C) { for (auto& t0 : A.touch) { VPart& pa = A.parts[(size_t)t0.part]; dvec3 xa = pa.at3(t0.lp), X = A.worldAt(xa), xc = C.com + rotInv(C.q, X - C.r); if (length(xc - C.com) > C.radius) continue; for (size_t i = 0; i < C.parts.size(); i++) { VPart& pc = C.parts[i]; if (pc.g.kind != 1 || pc.half) continue; dvec3 l = rotInv(pc.rot, xc - pc.pos); if (l.z < 0 || l.z > pc.L) continue; double rr = std::hypot(l.x, l.y), R = radiusAt(*pc.def, pc.ph, l.z); if (rr >= R || isShell(*pc.def)) continue; double pr = R - rr, pz = minv(l.z, pc.L - l.z); dvec3 n = pr < pz ? dvec3(l.x, l.y, 0) / maxv(rr, 1e-6) : dvec3(0, 0, l.z < pc.L / 2 ? -1 : 1); double pen = minv(pr, pz); dvec3 N = C.q * (pc.rot * n), rel = A.velAt(xa) - C.velAt(xc); double vn = dot(rel, N); dvec3 na = rotInv(A.q, N), nc = rotInv(C.q, N), ra = cross(xa - A.com, na), rc = cross(xc - C.com, nc); double me = 1 / (1 / A.mass + 1 / C.mass + dot(ra, A.Iinv * ra) + dot(rc, C.Iinv * rc)); double J = maxv(0., -vn * 1.15 + minv(pen * 4, 1.5)) * me; if (J <= 0) break; if (-vn > pa.def->imp) A.crushed.push_back(t0.part); if (-vn > pc.def->imp * 1.2) C.crushed.push_back((int)i); A.v += N * (J / A.mass); A.w += A.Iinv * cross(xa - A.com, na * J); C.v -= N * (J / C.mass); C.w -= C.Iinv * cross(xc - C.com, nc * J); A.rest = C.rest = false; if (-vn > .5) { SimEvent ev; ev.type = Ev::Touch; ev.vessel = A.id; ev.uid = pa.uid; ev.body = A.body; dquat Q = bodyRot(A.body, t); ev.pos = rotInv(Q, X); ev.size = -vn; ev.t = t; events.push_back(ev); } break; } } }; (void)h; pass(a, b); pass(b, a);
}

void World::soi(Vessel& v) { if (v.rest || v.held || v.rail) return; BodyId b = soiAt(v.body, t, v.r); if (b != v.body) { rebase(v.body, b, t, v.r, v.v); v.body = b; v.acc = v.r * (-ig::body(b).mu / (length2(v.r) * length(v.r))); v.coast = false; v.groundT = -1e9; } }
bool World::railsOk(const Vessel& v, std::string* why) const {
    auto no = [&](const char* s) { if (why) *why = s; return false; }; if (v.rest || v.held || (v.rail && v.railS <= 0 && !v.powered())) return true; const Body& B = body(v.body); if (v.powered() || v.ws.on) return no("motor encendido"); if (B.atmTop > 0 && v.fl.alt < B.atmTop) return no("dentro de la atmósfera"); if (v.nTouch) return no("en movimiento sobre el suelo"); if (B.atmTop <= 0 && v.fl.agl < 8000) { Elements o = elements(B.mu, v.r, v.v); if (o.rp < B.radius + 9000) return no("demasiado cerca del suelo"); } return true;
}
double World::maxWarp(const Vessel& v, std::string* why) const { if (!railsOk(v, why)) return 4; if (v.rest || v.held || v.rail) return 1e5; double a = v.fl.alt; return a < 3e5 ? 100 : a < 1e6 ? 1000 : a < 1e7 ? 1e4 : a < 1e8 ? 1e5 : 1e6; }
void World::rails(Vessel& v, double dt) {
    if (v.rest || v.held || v.rail) { Env e = env(v, t); e.ev = &events; dquat q0 = v.q; v.q = normalize(e.rot * v.pinQ); v.r = e.rot * (v.rail ? v.pinP + v.railD * v.railS : v.pinP) + v.q * v.com; v.v = cross(e.om, v.r); v.w = rotInv(v.q, e.om); v.deploys(e, dt); v.instruments(e); (void)q0; return; }
    dvec3 a, b; kepler(body(v.body).mu, v.r, v.v, dt, a, b); v.r = a; v.v = b; v.acc = v.alp = dvec3(0); v.coast = true; Env e = env(v, t); e.ev = &events; bool ok = false; dvec3 d = v.sasDir(e, ok); if (ok) { v.q = normalize(fromTo(v.nose(), d) * v.q); v.w = dvec3(0); } else if (warp > 50) v.w = dvec3(0); else { dvec3 w = v.w; double l = length(w) * dt; if (l > 1e-9) v.q = normalize(v.q * dquat::axisAngle(normalize(w), l)); } v.ctl.att = v.q; v.aFelt = v.aInst = dvec3(0); v.heatStep(e, AirState(), dvec3(0), minv(dt, 60.)); v.deploys(e, dt); v.instruments(e);
}
void World::prune() {
    BodyId fb = EARTH; dvec3 fr; double ft = -1e30; if (const Vessel* f = find(focus)) { fb = f->body; fr = f->r; ft = f->t0; }
    vessels.erase(std::remove_if(vessels.begin(), vessels.end(), [&](const std::unique_ptr<Vessel>& v) { return v->parts.empty() || !std::isfinite(length2(v->r)) || (v->debris && v->id != focus && v->rest && v->mass < .2 && vessels.size() > 30); }), vessels.end()); while (vessels.size() > 70) { size_t k = 0; double m = 1e300; for (size_t i = 0; i < vessels.size(); i++) if (vessels[i]->debris && vessels[i]->id != focus && vessels[i]->mass < m) { m = vessels[i]->mass; k = i; } if (m > 1e299) break; vessels.erase(vessels.begin() + (long)k); }
    if (focus && !find(focus)) { u32 b = 0; double m = -1; for (auto& v : vessels) { if (v->body != fb || v->t0 != ft || !(length(v->r - fr) < 3e4)) continue; /* solo restos del mismo vuelo: si no queda nada no salta a otra nave */ double s = v->mass * (v->controllable() ? 1e6 : 1); if (s > m) { m = s; b = v->id; } } focus = b; } for (auto i = apart_.begin(); i != apart_.end();) if (i->second < t) i = apart_.erase(i); else ++i;
}
void World::advance(double dt) {
    const double slice = 1. / 50; int n = maxv(1, (int)std::ceil(dt / slice - 1e-9)); double H = dt / n;
    for (int s = 0; s < n; s++) {
        double t1 = t + H; std::vector<std::unique_ptr<Vessel>> born; for (size_t i = 0; i < vessels.size(); i++) { Vessel& v = *vessels[i]; if (v.parts.empty()) continue; double tt = t; int guard = 0; Env e = env(v, tt); e.ev = &events; double left = H; while (left > 1e-9 && !v.parts.empty() && guard++ < 400) { double h = minv(left, v.stepSize()); if (left - h < h * .25) h = left; tt += h; left -= h; e.t = tt; e.rot = bodyRot(v.body, tt); v.step(e, h); bool sep = !v.cuts.empty() || !v.booms.empty() || !v.crushed.empty(); if (!sep) for (auto& p : v.parts) if (p.sep) { sep = true; break; } if (sep) { size_t b0 = born.size(); double tk = t; t = tt; settle(v, e, born); t = tk; for (size_t k = b0; k < born.size(); k++) if (left > 1e-9 && !born[k]->parts.empty()) born[k]->tRest = -left; } } }
        t = t1; for (auto& b : born) if (!b->parts.empty()) vessels.push_back(std::move(b)); if (vessels.size() > 1) for (size_t i = 0; i < vessels.size(); i++) for (size_t j = i + 1; j < vessels.size(); j++) { Vessel &a = *vessels[i], &b = *vessels[j]; if (a.body != b.body || a.parts.empty() || b.parts.empty() || (a.rest && b.rest) || length(a.r - b.r) > a.radius + b.radius) continue; if (apart_.count(((u64)minv(a.id, b.id) << 32) | maxv(a.id, b.id))) continue; collide(a, b, H); }
        std::vector<Blast> now; for (size_t i = 0; i < pend_.size();) if (pend_[i].at <= t) { now.push_back(pend_[i]); pend_.erase(pend_.begin() + (long)i); } else i++; for (auto& b : now) blast(b.b, b.p, b.tnt, b.src); capture(H); for (auto& v : vessels) soi(*v); prune();
    }
}
void World::update(double real) {
    if (paused) return; real = minv(real, .1); Vessel* f = active(); if (f) warp = minv(warp, maxWarp(*f)); if (warp <= 4) { advance(real * warp); return; }
    double left = real * warp; while (left > 1e-9) { double dt = minv(left, warp > 1e4 ? 600. : warp > 500 ? 30. : 2.); if (f && f->body != SUN && !f->rest && !f->held && !f->rail) { const Body& B = body(f->body); if (B.atmTop > 0) { double x = timeToRadius(B.mu, f->r, f->v, B.radius + B.atmTop, false); if (std::isfinite(x) && x < dt) { dt = maxv(x, .02); warp = 1; left = dt; } } } t += dt; for (auto& v : vessels) { if (railsOk(*v)) { rails(*v, dt); soi(*v); } else if (dt < 5) { Env e = env(*v, t); e.ev = &events; int n = (int)std::ceil(dt / .04); for (int i = 0; i < n && !v->parts.empty(); i++) { e.t = t - dt + dt * (i + 1) / n; e.rot = bodyRot(v->body, e.t); v->step(e, dt / n); } v->cuts.clear(); v->why.clear(); } else v->parts.clear(); } prune(); left -= dt; f = active(); if (f && !railsOk(*f)) { warp = minv(warp, 4.); break; } }
}

} // namespace ig

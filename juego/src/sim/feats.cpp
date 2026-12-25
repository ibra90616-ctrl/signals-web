// Ignis — hazanas. Las condiciones estan contadas en palabras en datos/logros.json ("cuando"); aca van en el mismo orden de ideas: despegar, lo que paso, quedar quieto, y lo que se mira cada tanto.
#include "sim/feats.h"
#include "sim/goals.h"
#include "sim/terrain.h"

namespace ig {

enum : u32 { F_ORB = 1, F_MOON = 2, F_ESC = 4, F_BOOM = 8, F_CUT = 16, F_AGUA = 32 };   // estuvo en orbita | alguien piso la Luna | torre de escape usada con gente | algo de ese lanzamiento exploto | separo algo | salio empujado solo por agua
static const double GEO = 35786e3;
static const Vessel* byId(const World& w, u32 id) { for (auto& v : w.vessels) if (v && v->id == id) return v.get(); return nullptr; }
static double lowest(BodyId b) { return b == EARTH ? 1.3e5 : maxv(1e4, body(b).atmTop); }                                       // altura minima de una orbita que dura
static bool space(const Vessel& v) { return !v.rest && !v.fl.ground && v.fl.alt > (v.body == EARTH ? 1e5 : 2e3); }
static bool shot(const VPart& p) { return p.is(PT::Engine) || p.is(PT::SolidS) || p.is(PT::Hybrid) || (p.is(PT::SolidL) && p.def->id != "motor_separacion" && p.def->id != "motor_ulaje" && p.def->id != "retro_aterrizaje"); }   // motores que empujan una etapa
static double useful(const Vessel& v) {   // lo que sirve arriba: cargas, naves, modulos y propelente, sin el peso de los tanques
    double m = 0; for (auto& p : v.parts) if (!p.dead) switch (p.def->type) { case PT::Ballast: case PT::Cargo: case PT::Satellite: case PT::Dispenser: case PT::Module: case PT::Habitat: case PT::Airlock: case PT::LifeSupport: case PT::Capsule: case PT::Rover: case PT::Isru: case PT::Science: m += p.m; break; default: m += p.propMass(); } return m;
}

Feats& Feats::get() { static Feats f; return f; }
void Feats::win(const char* id) { if (said_.insert(id).second && unlock) unlock(id); }
void Feats::sum(const char* id, double v) { if (add) add(id, v); }
void Feats::top(const char* id, double v) { if (best) best(id, v); }
void Feats::world(BodyId b, const char* id) { win(id); const u32 k = 1u << (int)b; if (!(worlds_ & k)) { worlds_ |= k; dirty_ = true; } int n = 0; for (u32 x = worlds_; x; x &= x - 1) n++; top("mundos", n); }
bool Feats::came(const Launch& l, BodyId b) { return l.from != (int)b || (l.f & F_ORB); }
Feats::Launch* Feats::of(double t0) { if (!(t0 >= 0)) return nullptr; auto it = L_.lower_bound(t0 - 2e-3); return it != L_.end() && it->first <= t0 + 2e-3 ? &it->second : nullptr; }   // con tolerancia: la hora pasa por un archivo de texto
bool Feats::station(const Vessel& v) {   // la estacion internacional: sus piezas propias (mismo criterio que goals.cpp), o un conjunto de modulos de cientos de toneladas que nadie lanzo desde el suelo
    if (v.body != EARTH) return false; int est = 0, mods = 0; for (auto& p : v.parts) est += p.def->id.compare(0, 4, "est_") == 0, mods += p.is(PT::Module) || p.is(PT::Habitat); if (est >= 15) return true; if (mods < 6 || v.mass < 2e5) return false;
    auto put = [&](double t) { Launch* l = of(t); return t < 0 || (l && l->from < 0); }; bool any = put(v.t0); for (auto& g : v.ligas) any = any || put(g.ta) || put(g.tb); return any;
}
void Feats::mark(const Vessel& v, u32 f) { if (!f) return; auto m = [&](double t) { if (Launch* l = of(t)) if ((l->f & f) != f) l->f |= f, dirty_ = true; }; m(v.t0); for (auto& g : v.ligas) m(g.ta), m(g.tb); }
u32 Feats::flags(const Vessel& v) { u32 f = 0; auto m = [&](double t) { if (Launch* l = of(t)) f |= l->f; }; m(v.t0); for (auto& g : v.ligas) m(g.ta), m(g.tb); return f; }
void Feats::clear() { L_.clear(); S_.clear(); said_.clear(); flown_.clear(); lost_.clear(); acc_ = isru_ = km_ = save_ = 0; worlds_ = 0; dirty_ = false; file_.clear(); }

// ---------- Lo que se recuerda entre partidas ----------
void Feats::open(const std::string& f) {
    clear(); file_ = f; std::string s; Json j; if (!fs::exists(f) || !fs::readText(f, s) || !Json::parse(s, j)) return; for (auto& q : j["piezas"].arr()) flown_.insert(q.str()); isru_ = j["isru"].num(); worlds_ = (u32)j["mundos"].num();
    for (auto& q : j["vuelos"].arr()) { Launch l; l.alt0 = q[1].num(); l.from = q[2].i(); l.f = (u32)q[3].num(); l.at = toVec3(q[4]); L_[q[(size_t)0].num()] = l; }
}
void Feats::save() {
    if (!dirty_ || file_.empty()) return; dirty_ = false; while (L_.size() > 300) L_.erase(L_.begin()); Json j = Json::object(), p = Json::array(), v = Json::array(); for (auto& q : flown_) p.push(q);
    for (auto& q : L_) { Json a = Json::array(); a.push(q.first); a.push(q.second.alt0); a.push(q.second.from); a.push((double)q.second.f); a.push(toJson(q.second.at)); v.push(a); } j.set("piezas", p); j.set("isru", isru_); j.set("mundos", (double)worlds_); j.set("vuelos", v); std::string s = j.dump(0); fs::writeAtomic(file_, s.data(), s.size());
}
void Feats::close() { if (km_ > 0) sum("rover_km", km_), km_ = 0; save(); }

// ---------- Despegar ----------
void Feats::lift(const Vessel& v, Launch& l) {
    static const char* KIT[] = {"motor_a8", "motor_b6", "motor_c6", "motor_d12", "motor_e12", "motor_f15", "motor_g80"}; int n = 0; bool liq = false, kit = false;
    for (auto& p : v.parts) { if (flown_.insert(p.def->id).second) dirty_ = true; if (!shot(p) || !(p.thrust > 0 || (!p.is(PT::Engine) && p.tb >= 0))) continue; n++; l.lit.insert(p.uid); liq = liq || p.is(PT::Engine); for (auto k : KIT) if (p.def->id == k) kit = true; }
    if (!n && v.ws.nozzle >= 0) l.f |= F_AGUA; if (kit) win("MODELO"); if (liq) win("LIQUIDO"); if (n >= 30) win("MUCHOS_MOTORES"); top("masa_t", v.mass / 1000); top("piezas_distintas", (double)flown_.size()); sum("vuelos", 1);
}

// ---------- Lo que fue pasando ----------
void Feats::events(World& w) {
    const double T = w.t; const Vessel* act = w.active(); for (auto& e : w.events) {
        const Vessel* v = byId(w, e.vessel); auto k = S_.find(e.vessel); const double t0 = v ? v->t0 : k != S_.end() ? k->second.t0 : act ? act->t0 : -1; Launch* l = of(t0); Ship* s = l ? &S_[e.vessel] : nullptr; if (s) s->t0 = t0; const bool high = v && v->fl.agl > 20;
        switch (e.type) {
        case Ev::Burst: win("REVENTON"); break;
        case Ev::Ignite: if (l && v) for (auto& p : v->parts) if (p.uid == e.uid && shot(p) && l->lit.insert(p.uid).second && high) l->tIgn = T; break;
        case Ev::Separate: if (l) { l->f |= F_CUT; if (high) l->tSep = T; } break;
        case Ev::Chute: if (s) { s->chutes++; if (s->ch0 < 0) s->ch0 = T; else if (T - s->ch0 > 3) s->two = true; } break;
        case Ev::ChuteTorn: if (s && s->chutes > 0) s->chutes--; break;
        case Ev::Melt: if (e.body == VENUS) win("APLASTADO"); break;                                   // despues llega el Crush o el Explode de la misma pieza
        case Ev::Break: case Ev::Crush: case Ev::Explode: if (s) s->broke = true; if (l && e.type == Ev::Explode) l->f |= F_BOOM; if (e.type != Ev::Break) sum("piezas_rotas", 1); if (e.type == Ev::Crush && e.body == VENUS && v && !v->fl.ground && v->fl.press > 5e5) win("APLASTADO");
            lost_.push_back(T); lost_.erase(std::remove_if(lost_.begin(), lost_.end(), [&](double x) { return x < T - 10 || x > T; }), lost_.end()); if (lost_.size() >= 50) win("ESPECTACULAR"); break;
        case Ev::Touch: if (l && e.size > 1000) win("FRENO_DE_SUELO"); break;
        case Ev::Dock: { if (!v) break; bool mine = v->t0 >= 0; for (auto& g : v->ligas) mine = mine || g.ta >= 0 || g.tb >= 0; if (mine && space(*v)) { win("ACOPLE"); if (station(*v)) win("VISITA_EEI"); } mark(*v, flags(*v) & F_MOON); break; }   // la gente puede pasar de una nave a la otra
        default: break;
        }
        if (l && l->tSep >= 0 && l->tIgn >= 0) win("DOS_ETAPAS");
    }
}

// ---------- Quedar quieto ----------
void Feats::land(const Vessel& v, Ship& s, Launch& l, double t) {
    const bool ok = !s.broke, ctl = v.controllable() && !v.debris, lejos = came(l, v.body); const double hm = v.fl.altmax - (l.from == (int)EARTH ? l.alt0 : 0); const u32 f = flags(v); if (ok && !v.debris && hm > 5) sum("aterrizajes", 1);
    if (v.body == EARTH) {
        if (ok && s.chutes > 0 && hm > 30) win("PARACAIDAS"); if (ok && s.two && hm > 1000) win("DOBLE_RECUPERACION"); if (hm > 50 && v.fl.gmax < 40) for (auto& p : v.parts) if (!p.dead && p.def->id == "capsula_huevo") win("HUEVO");
        if (crewOf(v) > 0) { if (f & F_ORB) win("REENTRADA"); if (f & F_MOON) win("VUELTA_LUNA"); if ((f & F_ESC) && (f & F_BOOM)) win("ABORTO"); }
        bool eng = false, leg = false; for (auto& p : v.parts) if (!p.dead) eng = eng || p.is(PT::Engine), leg = leg || p.is(PT::Leg) || p.is(PT::CatchPin); if (ok && eng && leg && !crewOf(v) && l.from == (int)EARTH && (l.f & F_CUT) && (v.fl.altmax > 4e4 || v.fl.vmax > 1000) && v.fl.vmax < 5000 && dot(v.nose(), normalize(v.r)) > .8) { win("PRIMERA_ETAPA"); l.back.insert(v.id); if (l.back.size() > 1) win("SINCRONIZADO"); }
    }
    if (!ctl) return; if (v.body == MOON && ok && lejos) world(MOON, "ALUNIZAJE"); if (v.body == MERCURY && lejos) world(MERCURY, "MERCURIO");
    if (v.body == MARS) { if (lejos) world(MARS, "MARTE"); const dvec3 d = normalize(rotInv(bodyRot(MARS, t), v.r)); const double R = body(MARS).radius; if (v.fl.alt > 18e3 && length(d - geoDir(18.65 * DEG, 226.2 * DEG)) * R < 1e5 && (lejos || length(d - l.at) * R > 1e5)) win("OLIMPO"); }
}

// ---------- Un cuadro ----------
void Feats::step(World& w, double dt) {
    for (auto& q : w.vessels) if (q && q->t0 >= 0 && !of(q->t0)) {   // hora de despegue nueva: o acaba de salir del suelo, o empezo en orbita, o viene de una partida de la que no hay datos
        const Vessel& v = *q; Launch l; const bool near = v.fl.agl < 60 + v.len * 3, now = w.t - v.t0 < 3 + 4 * dt * w.warp; l.from = !now ? (int)EARTH : near ? (int)v.body : -1; l.alt0 = now && near ? v.fl.alt : v.fl.alt - maxv(0., v.fl.agl); l.at = normalize(rotInv(bodyRot(v.body, w.t), v.r)); if (now && near && !v.debris) lift(v, l); L_[v.t0] = l; dirty_ = true;
    }
    events(w); const double T = w.t, sdt = dt * minv(w.warp, 4.); for (auto& q : w.vessels) {
        if (!q) continue; const Vessel& v = *q; Launch* l = of(v.t0); if (!l || v.held) continue; Ship& s = S_[v.id]; if (s.t0 != v.t0) s = Ship(), s.t0 = v.t0; const bool touch = v.rest || v.fl.ground || v.fl.water;
        if (v.fl.agl > maxv(.8, v.len * .8) || (v.fl.met > 1.2 && !touch)) { if (s.down) s.broke = s.two = false, s.chutes = 0, s.ch0 = -1; s.air = true; s.down = false; } if (v.fl.agl > 1e4) s.broke = false;   // lo que se rompio mucho antes de bajar no cuenta
        s.still = s.air && touch && (v.rest || length(v.v - cross(bodyOmega(v.body, T), v.r)) < .4) ? s.still + sdt : 0; if (s.still > 1.5 && !s.down) { s.down = true; land(v, s, *l, T); } if (v.body == VENUS && s.still > 10 && !s.broke && v.controllable() && came(*l, VENUS)) world(VENUS, "VENUS");
    }
    if (const Vessel* f = w.active()) if ((f->body == MOON || f->body == MARS || f->body == MERCURY) && f->nTouch > 0 && f->fl.hs > .05) for (auto& p : f->parts) if (p.is(PT::RoverWheel) || p.is(PT::Rover)) { km_ += f->fl.hs * dt * w.warp / 1000; if (km_ > .05) sum("rover_km", km_), km_ = 0; break; }
    acc_ += dt; if (acc_ > .25) acc_ = 0, slow(w); save_ += dt; if (save_ > 10) { save_ = 0; save(); if (S_.size() > 400) for (auto i = S_.begin(); i != S_.end();) i = byId(w, i->first) ? std::next(i) : S_.erase(i); }
}

// ---------- Lo que alcanza con mirar cuatro veces por segundo ----------
void Feats::slow(World& w) {
    const Vessel *f = w.active(), *iss = nullptr; std::map<double, double> kg; for (auto& q : w.vessels) {
        if (!q) continue; const Vessel& v = *q; if (station(v)) iss = &v; Launch* l = of(v.t0); if (!l || v.held) continue; const Body& B = body(v.body); const double alt = v.fl.alt, h = alt - l->alt0; const bool home = v.body == EARTH && l->from == (int)EARTH; Ship& s = S_[v.id]; if (s.links != v.ligas.size()) s.links = v.ligas.size(), s.flow = 0, s.fuel = -1;
        if (home && !v.debris) { if (l->f & F_AGUA) { if (h > 5) win("PRIMER_AGUA"); if (h > 100) win("CIEN_METROS"); } if (h > 1000) win("KILOMETRO"); if (v.fl.vs > 0 && alt < 8e4) { if (v.fl.mach > 1) win("SUPERSONICO"); if (v.fl.mach > 5) win("HIPERSONICO"); } if (alt > 1e5) win("KARMAN"); top("altura_km", alt / 1000); top("velocidad", v.fl.vmax); }
        if (v.ctl.abort && crewOf(v) > 0) for (auto& p : v.parts) if (p.is(PT::Escape) && p.tb >= 0) mark(v, F_ESC);
        if (v.body == MARS && (v.rest || v.fl.ground)) { bool on = false; double fu = 0; for (auto& p : v.parts) { on = on || (p.is(PT::Isru) && !p.dead); fu += p.propMass(); } if (on) { if (s.fuel >= 0 && fu > s.fuel) isru_ += fu - s.fuel, dirty_ = true; s.fuel = fu; if (isru_ >= 1000) win("COMBUSTIBLE_MARTE"); } }
        double sat = 0; for (auto& p : v.parts) if (!p.dead && p.is(PT::Satellite)) sat += p.m; const bool sola = sat > .55 * v.mass; if ((v.debris && !sola) || v.powered() || !space(v)) continue;
        const Elements e = elements(B.mu, v.r, v.v); const double rp = e.rp - B.radius, ra = e.e < 1 ? e.ra - B.radius : 1e30; if (home && e.e >= 1 && alt > 1.5e5 && !v.debris) win("ESCAPE"); if (e.e >= 1 || rp < lowest(v.body)) continue;
        if (sola && rp > 2e5) { win("SATELITE"); const double c = dot(normalize(cross(v.r, v.v)), bodyRot(v.body, w.t) * dvec3(0, 0, 1)); if (v.body == EARTH && std::fabs(rp - GEO) < 3e5 && std::fabs(ra - GEO) < 3e5 && c > std::cos(2 * DEG)) win("GEOESTACIONARIO"); }
        if (v.debris) continue; mark(v, F_ORB); if (home) win("ORBITA"); if (v.body == MOON) win("ORBITA_LUNAR"); if (home && v.ligas.empty()) kg[v.t0] += useful(v);
        if (!v.ligas.empty() && !station(v)) { std::set<double> t; auto in = [&](double x) { Launch* o = of(x); if (x >= 0 && (!o || o->from >= 0)) t.insert(x); }; in(v.t0); for (auto& g : v.ligas) in(g.ta), in(g.tb); bool casa = false; for (auto& p : v.parts) casa = casa || (!p.dead && (p.is(PT::Habitat) || p.is(PT::Module) || p.is(PT::Capsule))); if (casa && t.size() >= 3) win("ESTACION_PROPIA"); }
    }
    for (auto& k : kg) top("carga_t", k.second / 1000); if (!f) return;
    if (iss && f != iss && f->t0 >= 0 && f->body == EARTH && length(f->r - iss->r) < iss->radius + f->radius + 100 && length(f->v - iss->v) < 1) { double d = 1e9; for (auto& p : iss->parts) d = minv(d, length(iss->worldAt(p.com) - f->r)); if (d - f->radius < 100) win("VISITA_EEI"); }
    if ((f->body == MOON || f->body == MARS) && (f->rest || f->fl.ground)) {
        bool casa = false, luz = false, ant = false, inv = false; for (auto& o : w.vessels) if (o && o->body == f->body && !o->debris && (o->rest || o->fl.ground) && length(o->r - f->r) < 500) for (auto& p : o->parts) { if (p.dead) continue; if (p.def->id == "invernadero") inv = true; else if (p.is(PT::Module) || (p.is(PT::Habitat) && p.def->id != "cupula")) { Launch* l = of(o->t0); casa = casa || (l && came(*l, o->body)); } luz = luz || p.is(PT::Panel) || p.is(PT::Generator); ant = ant || p.is(PT::Antenna); }
        if (casa && luz && ant && f->body == MOON) win("BASE_LUNAR"); if (casa && luz && inv && f->body == MARS) win("BASE_MARTE");
    }
}

// ---------- La persona y el trasvase ----------
void Feats::person(World& w, BodyId b, const dvec3& x) {
    const double alt = length(x) - body(b).radius; if (alt > 1e5) win("PASEO"); if (b != MOON && b != MARS) return; const char* id = b == MOON ? "CAMINAR_LUNA" : "CAMINAR_MARTE"; const Vessel* v = w.active(); Launch* l = v ? of(v->t0) : nullptr; if (!l || !came(*l, b) || (said_.count(id) && (b == MARS || (l->f & F_MOON)))) return;
    if (alt - Terrain::get().ground(b, normalize(x)).h > .5) return; win(id); if (b == MOON) mark(*v, F_MOON);
}
void Feats::flow(const Vessel& v, int a, int b, double kg) {
    if (!(kg > 0) || a < 0 || b < 0 || v.ligas.empty() || !space(v)) return; auto side = [&](int i, const Liga& g) { for (; i >= 0; i = v.parts[(size_t)i].parent) { const VPart& p = v.parts[(size_t)i]; const int u = p.parent >= 0 ? v.parts[(size_t)p.parent].uid : -1; if ((p.uid == g.a && u == g.b) || (p.uid == g.b && u == g.a)) return true; } return false; };   // de que lado del acople esta una pieza
    bool other = false; for (auto& g : v.ligas) other = other || side(a, g) != side(b, g); if (!other) return; Ship& s = S_[v.id]; if (s.links != v.ligas.size()) s.links = v.ligas.size(), s.flow = 0; if ((s.flow += kg) >= 1e4) win("REABASTECER");
}

} // namespace ig

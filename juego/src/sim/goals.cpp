// Ignis — objetivos de los trabajos.
#include "sim/goals.h"

namespace ig {

static const Vessel* w_find(const World& w, u32 id) { for (auto& v : w.vessels) if (v && v->id == id) return v.get(); return nullptr; }
static const char* KN[] = {"alt", "banda", "vel", "mach", "tiempo", "suave", "cerca", "lejos", "pieza", "etapas", "pintura", "gmax", "masa", "orbita", "satelite", "aterriza", "tripulacion", "regreso", "acople", "trasvase", "sobrevuelo", "bandera", "camina", "maneja", "estacion", "base", "etapa_vuelve", "isru", "peso_orbita"};
static const char* BN[][3] = {{"tierra", "la Tierra", "Earth"}, {"luna", "la Luna", "the Moon"}, {"marte", "Marte", "Mars"}, {"mercurio", "Mercurio", "Mercury"}, {"venus", "Venus", "Venus"}, {"sol", "el Sol", "the Sun"}}; static const BodyId BI[] = {EARTH, MOON, MARS, MERCURY, VENUS, SUN};
static const char* bodyTxt(BodyId b, int l) { for (int i = 0; i < 6; i++) if (BI[i] == b) return BN[i][1 + (l ? 1 : 0)]; return "?"; }
const char* goalBody(BodyId b) { for (int i = 0; i < 6; i++) if (BI[i] == b) return BN[i][0]; return ""; }
struct Hue { const char *id, *es, *en; double h, w; }; static const Hue HU[] = {{"rojo", "rojo", "red", 0, 18}, {"naranja", "naranja", "orange", 28, 14}, {"amarillo", "amarillo", "yellow", 52, 14}, {"verde", "verde", "green", 125, 45}, {"azul", "azul", "blue", 215, 35}, {"violeta", "violeta", "purple", 280, 25}, {"rosa", "rosa", "pink", 325, 22}};

bool goalLoad(const Json& j, Goal& g, std::string* err, const std::string& desde) {
    std::string t = j["tipo"].str(); int k = -1; for (int i = 0; i < (int)GK::COUNT; i++) if (t == KN[i]) k = i; if (k < 0) { if (err) *err = "objetivo desconocido: " + t; return false; }
    g.k = (GK)k; g.a = j["a"].num(0); g.b = j["b"].num(0); g.c = j["c"].num(0); g.d = j["d"].num(0); g.n = j["n"].i(1); g.id = j["id"].str(); std::string b = j["en"].str("tierra"); bool ok = false; for (int i = 0; i < 6; i++) if (b == BN[i][0]) { g.body = BI[i]; ok = true; } if (!ok) { if (err) *err = "astro desconocido: " + b; return false; }
    g.from = NO_BODY; const std::string d = j["desde"].str(g.k == GK::Home ? desde : std::string()); if (!d.empty()) { for (int i = 0; i < 6; i++) if (d == BN[i][0]) g.from = BI[i]; if (g.from == NO_BODY) { if (err) *err = "astro desconocido: " + d; return false; } }
    if (j["txt"].isArr()) { g.txt[0] = j["txt"][(size_t)0].str(); g.txt[1] = j["txt"][(size_t)1].str(); } return true;
}
static std::string mts(double m, int l) { std::string s = m < 1000 ? strf(m < 10 && m != std::floor(m) ? "%.1f m" : "%.0f m", m) : strf(m < 1e4 && std::fmod(m, 1000) > 1 ? "%.1f km" : "%.0f km", m / 1000); if (!l) for (auto& ch : s) if (ch == '.') ch = ','; if (m >= 1e6) { std::string n = strf("%.0f", m / 1000), o; int k = 0; for (size_t i = n.size(); i-- > 0;) { o.insert(o.begin(), n[i]); if (++k % 3 == 0 && i) o.insert(0, l ? "," : "."); } return o + " km"; } return s; }
static std::string kgs(double k, int l) { std::string s = k < 1 ? strf("%.0f g", k * 1000) : k < 1000 ? strf("%.0f kg", k) : strf(k < 1e4 && std::fmod(k, 1000) > 1 ? "%.1f t" : "%.0f t", k / 1000); if (!l) for (auto& ch : s) if (ch == '.') ch = ','; return s; }
static std::string partTxt(const std::string& id, int l, int n) {
    if (auto* d = Catalog::get().find(id)) return d->name[l]; struct K { const char *id, *es, *es2, *en, *en2; }; static const K T_[] = {{"paracaidas", "paracaídas", "paracaídas", "parachute", "parachutes"}, {"satelite", "satélite", "satélites", "satellite", "satellites"}, {"camara", "cámara", "cámaras", "camera", "cameras"}, {"sensor", "sensor", "sensores", "sensor", "sensors"}, {"hibrido", "motor híbrido", "motores híbridos", "hybrid motor", "hybrid motors"}, {"botella", "botella", "botellas", "bottle", "bottles"}, {"motor", "motor", "motores", "engine", "engines"}, {"rover", "rover", "rovers", "rover", "rovers"}, {"capsula", "cápsula", "cápsulas", "capsule", "capsules"}, {"habitat", "módulo habitable", "módulos habitables", "habitable module", "habitable modules"}, {"modulo", "módulo de base", "módulos de base", "base module", "base modules"}, {"escudo", "escudo térmico", "escudos térmicos", "heat shield", "heat shields"}, {"isru", "planta de combustible", "plantas de combustible", "fuel plant", "fuel plants"}, {"carga", "carga", "cargas", "payload", "payloads"}, {"frenos", "frenos de aire", "frenos de aire", "air brakes", "air brakes"}, {"ciencia", "estación científica", "estaciones científicas", "science station", "science stations"}, {"desacople", "separador", "separadores", "separator", "separators"}};
    for (auto& k : T_) if (id == k.id) return l ? (n > 1 ? k.en2 : k.en) : (n > 1 ? k.es2 : k.es); return id;
}
std::string goalText(const Goal& g, int l) {
    if (!g.txt[l].empty()) return g.txt[l]; std::string A = mts(g.a, l), B = mts(g.b, l), W = bodyTxt(g.body, l), P = g.id.empty() ? "" : partTxt(g.id, l, g.n); auto con = [&] { return P.empty() ? std::string() : (l ? " with: " : " con: ") + P; }; auto num = [&](double v, const char* f) { std::string s = strf(f, v); if (!l) for (auto& ch : s) if (ch == '.') ch = ','; return s; };
    switch (g.k) {
    case GK::Alt: return (l ? "Climb to " : "Subir a ") + A + (l ? " or more" : " o más") + con();
    case GK::Band: return l ? "Peak between " + A + " and " + B : "Que el punto más alto quede entre " + A + " y " + B;
    case GK::Vel: return l ? "Go faster than " + num(g.a, "%.0f m/s") : "Pasar los " + num(g.a, "%.0f m/s");
    case GK::Mach: return g.a <= 1.001 ? (l ? "Break the sound barrier" : "Romper la barrera del sonido") : l ? "Reach Mach " + num(g.a, "%.1f") : "Llegar a Mach " + num(g.a, "%.1f");
    case GK::Time: return g.a < 120 ? (l ? "Stay in the air for " : "Estar en el aire ") + num(g.a, "%.0f") + (l ? " seconds" : " segundos") : (l ? "Stay in the air for " : "Estar en el aire ") + num(g.a / 60, "%.0f") + (l ? " minutes" : " minutos");
    case GK::Soft: return l ? "Touch down in one piece at " + num(g.a, "%.0f m/s") + " or less" : "Que llegue entero al suelo, a " + num(g.a, "%.0f m/s") + " o menos";
    case GK::Near: return l ? "Land within " + A + " of the pad" : "Caer a menos de " + A + " de la plataforma";
    case GK::Far: return l ? "Land more than " + A + " away" : "Caer a más de " + A + " de distancia";
    case GK::Part: return g.n > 1 ? (l ? "Carry " : "Llevar ") + std::to_string(g.n) + " × " + P : (l ? "Carry on board: " : "Llevar a bordo: ") + P;
    case GK::Stages: return l ? "Fly with " + std::to_string(g.n) + " stages that fire one after another" : "Volar con " + std::to_string(g.n) + " etapas que se encienden una detrás de otra";
    case GK::Paint: { std::string c; for (auto& h : HU) if (g.id == h.id) c = l ? h.en : h.es; return l ? "Paint most of it " + c : "Que sea casi todo " + c; }
    case GK::Gmax: return l ? "Never go over " + num(g.a, "%.0f g") : "No pasar nunca de " + num(g.a, "%.0f g");
    case GK::Mass: return g.b > 0 ? (l ? "Weigh less than " : "Que pese menos de ") + kgs(g.b, l) : (l ? "Weigh more than " : "Que pese más de ") + kgs(g.a, l) + (l ? " at liftoff" : " al despegar");
    case GK::Orbit: case GK::Sat: {
        std::string w = g.k == GK::Orbit ? (l ? "Orbit " : "Orbitar ") + W + con() : (l ? "Release into orbit" : "Soltar en órbita") + std::string(g.body == EARTH ? "" : (l ? " around " : " de ") + W) + ": " + (g.n > 1 ? std::to_string(g.n) + " × " : "") + P; if (g.b > 0) w += (l ? ", between " : ", entre ") + A + (l ? " and " : " y ") + B; else w += (l ? ", at least " : ", a más de ") + A + (l ? " high" : ""); if (g.c > 0 && g.d <= 0) w += (l ? ", tilt over " : ", inclinación mayor a ") + num(g.c, "%.0f°"); else if (g.d > 0) w += g.c > 0 ? (l ? ", tilt " : ", inclinación ") + num(g.c, "%.0f") + (l ? " to " : " a ") + num(g.d, "%.0f°") : (l ? ", tilt under " : ", inclinación menor a ") + num(g.d, "%.0f°"); return w; }
    case GK::Land: return (l ? "Land on " : "Posarse en ") + W + con() + (g.a > 0 ? (l ? ", at " : ", a ") + num(g.a, "%.0f m/s") + (l ? " or less" : " o menos") : "");
    case GK::Crew: return g.n > 1 ? (l ? "Take " : "Llevar ") + std::to_string(g.n) + (l ? " people on board" : " personas a bordo") : l ? "Take a person on board" : "Llevar una persona a bordo";
    case GK::Home: { const std::string v = g.a > 0 ? (l ? ", touching down at " : ", tocando a ") + num(g.a, "%.0f m/s") + (l ? " or less" : " o menos") : ""; if (g.from == NO_BODY) return (l ? "Bring everyone back to Earth alive" : "Traer a todos de vuelta a la Tierra, vivos") + v; const std::string F = bodyTxt(g.from, l); return (l ? "Bring " + (g.n > 1 ? std::to_string(g.n) + " people" : std::string("someone")) + " back from " + F + " to Earth alive" : "Traer " + (g.n > 1 ? std::to_string(g.n) + " personas" : std::string("a alguien")) + " desde " + F + " hasta la Tierra, con vida") + v; }
    case GK::Dock: return g.id == "iss" ? (l ? "Dock with the International Space Station" : "Acoplar con la Estación Espacial Internacional") : l ? "Dock two ships" : "Acoplar dos naves";
    case GK::Flow: return l ? "Pump " + kgs(g.a, l) + " of propellant from one ship to another" : "Pasar " + kgs(g.a, l) + " de propelente de una nave a otra";
    case GK::Flyby: return l ? "Pass within " + A + " of " + W : "Pasar a menos de " + A + " de " + W;
    case GK::Flag: return l ? "Plant a flag on " + W : "Plantar una bandera en " + W;
    case GK::Walk: return l ? "Walk " + A + " on " + W : "Caminar " + A + " en " + W;
    case GK::Drive: return l ? "Drive " + A + " on " + W : "Manejar " + A + " en " + W;
    case GK::Station: return (l ? "Station in orbit" : "Estación en órbita") + std::string(g.body == EARTH ? "" : (l ? " of " : " de ") + W) + (l ? " with " : " con ") + std::to_string(g.n) + (l ? " docked modules" : " módulos acoplados") + (g.c > 0 ? (l ? " and " : " y ") + num(g.c, "%.0f") + (l ? " people living there" : " personas viviendo") : "");
    case GK::Base: return (l ? "Base on " : "Base en ") + W + (l ? " with " : " con ") + std::to_string(g.n) + (g.n > 1 ? (l ? " modules" : " módulos") : (l ? " module" : " módulo")) + (l ? ", power" : ", energía") + (g.c > 0 ? (l ? " and " : " y ") + num(g.c, "%.0f") + (l ? " people" : " personas") : "");
    case GK::Booster: return l ? "Land the first stage standing, at " + num(g.a, "%.0f m/s") + " or less" : "Que la primera etapa vuelva y se pose, a " + num(g.a, "%.0f m/s") + " o menos";
    case GK::Isru: return l ? "Make " + kgs(g.a, l) + " of propellant on " + W : "Fabricar " + kgs(g.a, l) + " de propelente en " + W;
    case GK::Haul: return l ? "Put " + kgs(g.a, l) + " or more into orbit in a single flight" : "Poner " + kgs(g.a, l) + " o más en órbita en un solo vuelo";
    default: return "?";
    }
}

// ---------- Tripulacion ----------
int seatsOf(const PartDef& d) { return (int)d.xn("trip"); }
int seatsOf(const VPart& p) { return p.dead ? 0 : p.is(PT::Seat) ? 1 : (int)p.def->xn("trip"); }
int crewOf(const VPart& p) { int s = seatsOf(p); return !s ? 0 : p.is(PT::Seat) ? (p.cfg.crew > 0 ? 1 : 0) : p.cfg.crew < 0 ? s : minv(p.cfg.crew, s); }
int crewOf(const Vessel& v) { int n = 0; for (auto& p : v.parts) n += crewOf(p); return n; }

// ---------- Lo que se sabe del diseno ----------
static bool match(const PartDef& d, const std::string& id) { return id.empty() || d.id == id || d.typeId == id; }
bool goalDesign(const Goal& g, const Craft& c, double mass, double* have) {
    double h = 0; bool ok = false;
    if (g.k == GK::Part) { for (auto& p : c.parts) if (match(*p.def, g.id)) h++; ok = h >= g.n; } else if (g.k == GK::Mass) { h = mass; ok = mass > 0 && mass >= g.a && (g.b <= 0 || mass <= g.b); }
    else if (g.k == GK::Crew) { for (auto& p : c.parts) { int s = seatsOf(*p.def); if (s > 0) h += p.cfg.crew < 0 ? s : minv(p.cfg.crew, s); } ok = h >= g.n; }
    else if (g.k == GK::Paint) {
        double hh = 0, w = 20; for (auto& q : HU) if (g.id == q.id) hh = q.h, w = q.w; double tot = 0, on = 0; for (auto& p : c.parts) { PT t = p.def->type; if (t != PT::Bottle && t != PT::Tube && t != PT::Nose && t != PT::Tank && t != PT::Fin && t != PT::Adapter && t != PT::SolidL && t != PT::Fairing && t != PT::Interstage && t != PT::Skirt) continue; double A = maxv(p.ph.wet, 1e-6); tot += A; u32 k = p.paint.c[0]; double r = (k >> 16 & 255) / 255., G = (k >> 8 & 255) / 255., b = (k & 255) / 255., M = maxv(r, maxv(G, b)), m = minv(r, minv(G, b)), d = M - m; if (M < .22 || d < .3 * M) continue; double H = M == r ? std::fmod((G - b) / d + 6, 6) : M == G ? (b - r) / d + 2 : (r - G) / d + 4; H *= 60; double e = std::fabs(H - hh); if (e > 180) e = 360 - e; if (e <= w) on += A; } h = tot > 0 ? on / tot : 0; ok = h >= .5; }
    if (have) *have = h; return ok;
}

// ---------- Seguimiento ----------
void Tracker::set(size_t i, bool ok, double v) { val[i] = v; if (ok && st[i] == 0) st[i] = 1; }
void Tracker::begin(const std::vector<Goal>& g, const Craft& c, World& w, u32 id, const std::vector<u8>* keep) {
    goals = g; st.assign(g.size(), 0); val.assign(g.size(), 0); hold.assign(g.size(), 0); ships.clear(); burns.clear(); on = true; over = false; lost = 0; first = main = id; const Vessel* v = w.find(id); if (!v) { on = false; return; }
    b0 = v->body; lastR = v->r; pad = rotInv(bodyRot(b0, w.t), v->r); padAlt = length(pad) - body(b0).radius; if (keep && keep->size() == g.size()) for (size_t i = 0; i < g.size(); i++) if ((*keep)[i] == 1 && !g[i].design()) st[i] = 1;
    for (size_t i = 0; i < g.size(); i++) if (g[i].design()) { double h = 0; bool ok = goalDesign(g[i], c, v->mass, &h); val[i] = h; st[i] = ok ? 1 : 2; }
}
void Tracker::events(const World& w) {
    if (!on) return; for (auto& e : w.events) {
        if (e.type == Ev::Dock) { if (!w_find(w, main)) main = e.vessel; for (size_t i = 0; i < goals.size(); i++) if (goals[i].k == GK::Dock && st[i] != 1) { const Vessel* v = w_find(w, e.vessel); int est = 0; if (v) for (auto& p : v->parts) if (p.def->id.rfind("est_", 0) == 0) est++; bool iss = est >= 15; if (goals[i].id.empty() || (goals[i].id == "iss" && iss)) set(i, true, 1); } }
        if (e.vessel < first) continue; Ship& s = ships[e.vessel]; switch (e.type) { case Ev::Touch: if (s.air) s.touch = maxv(s.touch, e.size); break; case Ev::Crush: case Ev::Explode: s.crash = true; [[fallthrough]]; case Ev::Burst: case Ev::Melt: s.broke = true; break; case Ev::Ignite: { const Vessel* v = w_find(w, e.vessel); if (v) for (auto& p : v->parts) if (p.uid == e.uid && std::find(burns.begin(), burns.end(), p.stage) == burns.end()) burns.push_back(p.stage); break; } default: break; }
    }
}
const Vessel* Tracker::pick(const World& w, const Goal& g) const { const Vessel* m = w_find(w, main); if (g.id.empty()) return m; auto has = [&](const Vessel& v) { for (auto& p : v.parts) if (!p.dead && match(*p.def, g.id)) return true; return false; }; if (m && has(*m)) return m; for (auto& v : w.vessels) if (v && v->id >= first && has(*v)) return v.get(); return nullptr; }
void Tracker::step(World& w, double dt) {
    if (!on || over) return; double sdt = dt * maxv(1., w.warp); const Vessel* m = w_find(w, main); if (!m) { lost += dt; if (lost > 2) over = true; } else lost = 0;
    for (auto& v : w.vessels) if (v && v->id >= first) { Ship& s = ships[v->id]; s.alt = maxv(s.alt, v->fl.altmax); if (v->held || (v->rail && v->t0 < 0)) continue; bool touch = v->rest || v->fl.ground || v->fl.water; if (v->fl.agl > maxv(.8, v->len * .8) || (v->fl.met > 1.2 && !touch)) { if (!s.air || s.down) s.touch = 0, s.crash = false; s.air = true; s.down = false; } double sp = length(v->v - cross(bodyOmega(v->body, w.t), v->r)); s.still = s.air && touch && (v->rest || sp < .4) ? s.still + dt * minv(w.warp, 4.) : 0; if (s.still > 1.2) s.down = true; }
    bool mainDown = m && ships[main].down, crewLost = false; (void)crewLost;
    for (size_t i = 0; i < goals.size(); i++) {
        const Goal& g = goals[i]; if (st[i] || g.design()) continue; const Vessel* v = pick(w, g); Ship none; const Ship& S = v ? ships[v->id] : none; auto still3 = [&](bool c, double need) { hold[i] = c ? hold[i] + dt * minv(w.warp, 10.) : 0; return hold[i] >= need; };
        switch (g.k) {
        case GK::Alt: if (v && v->body == g.body) { double h = v->fl.altmax - (g.a < 5e4 ? padAlt : 0); set(i, h >= g.a, maxv(val[i], h)); } break;
        case GK::Band: if (v) { double h = v->fl.altmax - (g.b < 5e4 ? padAlt : 0); val[i] = maxv(val[i], h); if (S.air && v->fl.vs < -.5 && v->fl.altmax - v->fl.alt > maxv(1., .02 * h)) st[i] = val[i] >= g.a && val[i] <= g.b ? 1 : 2; else if (val[i] > g.b) st[i] = 2; } break;
        case GK::Vel: if (v) set(i, v->fl.vmax >= g.a, v->fl.vmax); break; case GK::Mach: if (v) { val[i] = maxv(val[i], v->fl.mach); set(i, val[i] >= g.a, val[i]); } break;
        case GK::Time: if (v && v->t0 > 0 && !S.down) set(i, w.t - v->t0 >= g.a && S.air, w.t - v->t0); break;
        case GK::Soft: if (v && S.down) { val[i] = S.touch; st[i] = !S.broke && S.touch <= g.a ? 1 : 2; } break;
        case GK::Near: case GK::Far: if (v && v->body == b0) { double d = length(rotInv(bodyRot(b0, w.t), v->r) - pad); val[i] = d; if (S.down) st[i] = (g.k == GK::Near ? d <= g.a : d >= g.a) ? 1 : 2; } break;
        case GK::Stages: set(i, (int)burns.size() >= g.n, (double)burns.size()); break;
        case GK::Gmax: if (m) { val[i] = m->fl.gmax; if (m->fl.gmax > g.a && ships[main].air && !ships[main].down) st[i] = 2; } break;
        case GK::Orbit: case GK::Sat: {
            int n = 0; bool any = false; for (auto& o : w.vessels) { if (!o || o->id < first || o->body != g.body || o->debris) continue; double mine = 0; bool has = g.id.empty(); for (auto& p : o->parts) if (!g.id.empty() && !p.dead && match(*p.def, g.id)) has = true, mine += p.m; if (!has || (g.k == GK::Orbit && g.id.empty() && o->id != main) || (g.k == GK::Sat && mine < .55 * o->mass)) continue; const Body& B = body(g.body); Elements e = elements(B.mu, o->r, o->v); double rp = e.rp - B.radius, ra = e.e < 1 ? e.ra - B.radius : 1e30; dvec3 h = normalize(cross(o->r, o->v)), pole = bodyRot(g.body, w.t) * dvec3(0, 0, 1); double inc = std::acos(clampv(dot(h, pole), -1., 1.)) / DEG; if (o->fl.alt > 5e4 || g.body != EARTH) { any = true; val[i] = maxv(val[i], rp); } if (e.e < 1 && rp >= g.a && (g.b <= 0 || ra <= g.b) && inc >= g.c && (g.d <= 0 || inc <= g.d) && !o->powered()) n++; }
            if (!any) val[i] = 0; if (still3(n >= (g.k == GK::Sat ? g.n : 1), 2.)) st[i] = 1; break; }
        case GK::Land: if (v && v->body == g.body && S.down && !v->debris && !S.broke) { val[i] = S.touch; st[i] = g.a <= 0 || S.touch <= g.a ? 1 : 2; } break;
        case GK::Home: { bool rest = true; for (size_t k = 0; k < goals.size(); k++) if (k != i && !goals[k].rule() && st[k] != 1) rest = false; if (!rest) break; bool mal = false; for (auto& o : w.vessels) if (o && o->body == EARTH && !o->debris && (o->id >= first || o->id == w.focus) && ships[o->id].down && crewOf(*o) >= maxv(1, g.n) && (g.from == NO_BODY || o->been >> g.from & 1)) { const Ship& s = ships[o->id]; val[i] = s.touch; if (!s.crash && (g.a <= 0 || s.touch <= g.a)) { st[i] = 1; break; } mal = true; } if (mal && st[i] != 1) st[i] = 2; break; }   // entera, sin pasarse de la velocidad y viniendo de donde se pidio
        case GK::Flyby: if (v && v->body == g.body) { double h = v->fl.alt; val[i] = val[i] <= 0 ? h : minv(val[i], h); if (h <= g.a && h > 0) st[i] = 1; } break;
        case GK::Drive: { const Vessel* f = w_find(w, w.focus); if (f && f->body == g.body && f->nTouch > 0 && f->fl.hs > .05) for (auto& p : f->parts) if (p.is(PT::RoverWheel) || p.is(PT::Rover)) { val[i] += f->fl.hs * sdt; break; } set(i, val[i] >= g.a, val[i]); break; }
        case GK::Station: { double best = 0; bool ok = false; for (auto& o : w.vessels) { if (!o || o->debris || o->body != g.body) continue; const Body& B = body(g.body); Elements e = elements(B.mu, o->r, o->v); if (e.e >= 1 || e.rp - B.radius < maxv(1.2e5, B.atmTop * .9) * (g.body == EARTH ? 1 : .1)) continue; int mods = 0, est = 0, pw = 0; for (auto& p : o->parts) { if (p.dead) continue; if (p.is(PT::Habitat) || p.is(PT::Module) || p.is(PT::Airlock) || p.is(PT::Capsule)) mods++; if (p.is(PT::Panel) || p.is(PT::Generator)) pw++; if (p.def->id.rfind("est_", 0) == 0) est++; } if (est >= 15 && o->id < first) continue; best = maxv(best, (double)mods); if (mods >= g.n && pw > 0 && crewOf(*o) >= g.c) ok = true; } val[i] = best; if (still3(ok, 2.)) st[i] = 1; break; }
        case GK::Base: { const Vessel* f = w_find(w, w.focus); if (!f || f->body != g.body) break; int mods = 0, cr = 0, pw = 0; for (auto& o : w.vessels) if (o && o->body == g.body && !o->debris && (o->fl.ground || o->rest) && length(o->r - f->r) < 2500) { cr += crewOf(*o); for (auto& p : o->parts) { if (p.dead) continue; if (p.is(PT::Habitat) || p.is(PT::Module)) mods++; if (p.is(PT::Panel) || p.is(PT::Generator)) pw++; } } val[i] = mods; if (still3(mods >= g.n && pw > 0 && cr >= g.c, 2.)) st[i] = 1; break; }
        case GK::Booster: for (auto& o : w.vessels) if (o && o->id >= first && o->id != main && o->body == EARTH && ships[o->id].down && !ships[o->id].broke) { bool eng = false; for (auto& p : o->parts) if (p.is(PT::Engine) && !p.dead) eng = true; if (eng && o->nose().x * normalize(o->r).x + o->nose().y * normalize(o->r).y + o->nose().z * normalize(o->r).z > .8 && ships[o->id].touch <= g.a) { val[i] = ships[o->id].touch; st[i] = 1; } } break;
        case GK::Isru: for (auto& o : w.vessels) if (o && o->body == g.body && (o->fl.ground || o->rest)) { bool pl = false; double fu = 0; for (auto& p : o->parts) { if (p.is(PT::Isru) && !p.dead) pl = true; fu += p.propMass(); } if (!pl) continue; Ship& s = ships[o->id]; if (s.fuel >= 0 && fu > s.fuel) val[i] += fu - s.fuel; s.fuel = fu; } set(i, val[i] >= g.a, val[i]); break;
        case GK::Haul: { double kg = 0; const Body& B = body(g.body); for (auto& o : w.vessels) if (o && o->id >= first && o->body == g.body) { Elements e = elements(B.mu, o->r, o->v); if (e.e < 1 && e.rp - B.radius >= g.b) kg += o->mass; } val[i] = maxv(val[i], kg); if (still3(kg >= g.a, 2.)) st[i] = 1; break; }
        default: break;
        }
    }
    if (mainDown && m && m->body == b0) { bool wait = false; for (size_t i = 0; i < goals.size(); i++) if (st[i] == 0 && (goals[i].k == GK::Home || goals[i].k == GK::Booster || goals[i].k == GK::Flag || goals[i].k == GK::Walk || goals[i].k == GK::Drive || goals[i].k == GK::Sat || goals[i].k == GK::Base || goals[i].k == GK::Isru)) wait = true; if (!wait) over = true; }
}
void Tracker::flag(BodyId b) { if (on) for (size_t i = 0; i < goals.size(); i++) if (goals[i].k == GK::Flag && goals[i].body == b) set(i, true, 1); }
void Tracker::walked(BodyId b, double m) { if (on) for (size_t i = 0; i < goals.size(); i++) if (goals[i].k == GK::Walk && goals[i].body == b && st[i] != 1) set(i, val[i] + m >= goals[i].a, val[i] + m); }
void Tracker::flow(double kg) { if (on) for (size_t i = 0; i < goals.size(); i++) if (goals[i].k == GK::Flow && st[i] != 1) set(i, val[i] + kg >= goals[i].a, val[i] + kg); }
bool Tracker::all() const { if (goals.empty()) return false; for (size_t i = 0; i < goals.size(); i++) if (st[i] != 1 && !(goals[i].rule() && st[i] == 0)) return false; return true; }
bool Tracker::failed() const { for (auto s : st) if (s == 2) return true; return false; }
int Tracker::count() const { int n = 0; for (size_t i = 0; i < goals.size(); i++) if (st[i] == 1) n++; return n; }
Json Tracker::save() const {
    Json j = Json::object(); j.set("on", on); j.set("fin", over); j.set("primera", (double)first); j.set("nave", (double)main); j.set("astro", (double)(int)b0); Json p = Json::array(); for (int i = 0; i < 3; i++) p.push(pad[i]); j.set("base", p); Json s = Json::array(), v = Json::array(), b = Json::array(); for (auto x : st) s.push((double)x); for (auto x : val) v.push(x); for (auto x : burns) b.push((double)x); j.set("st", s); j.set("val", v); j.set("etapas", b);
    Json sh = Json::array(); for (auto& k : ships) { Json q = Json::array(); q.push((double)k.first); q.push(k.second.touch); q.push(k.second.alt); q.push(k.second.fuel); q.push((double)((k.second.broke ? 1 : 0) | (k.second.air ? 2 : 0) | (k.second.down ? 4 : 0) | (k.second.crash ? 8 : 0))); sh.push(q); } j.set("naves", sh); return j;
}
bool Tracker::load(const Json& j, const std::vector<Goal>& g) {
    if (!j.isObj() || j["st"].size() != g.size()) { on = false; return false; } goals = g; on = j["on"].b(); over = j["fin"].b(); first = (u32)j["primera"].num(); main = (u32)j["nave"].num(); b0 = (BodyId)j["astro"].i((int)EARTH); pad = dvec3(j["base"][(size_t)0].num(), j["base"][1].num(), j["base"][2].num()); padAlt = length(pad) - body(b0).radius; st.clear(); val.clear(); hold.assign(g.size(), 0); burns.clear(); ships.clear(); lost = 0;
    for (size_t i = 0; i < g.size(); i++) { st.push_back((u8)j["st"][i].i(0)); val.push_back(j["val"][i].num(0)); } for (auto& b : j["etapas"].arr()) burns.push_back(b.i(0)); for (auto& q : j["naves"].arr()) { Ship s; s.touch = q[1].num(); s.alt = q[2].num(); s.fuel = q[3].num(-1); int f = q[4].i(0); s.broke = f & 1; s.air = f & 2; s.down = f & 4; s.crash = f & 8; ships[(u32)q[(size_t)0].num()] = s; } return true;
}

} // namespace ig

// Naves de serie: cada una se arma en flota.h, se vuela en su lugar de despegue y tiene que cumplir las metas de los trabajos que la sugieren.
// Para regenerar datos/naves: NAVES=1 ./build/pruebas flota_archivos  (NAVES=hp_cert1,condor1 regenera solo esas)
#include "prueba.h"
#include "flota.h"
#include <map>
#include <set>
using namespace ig;

namespace {
struct Medida { double alto = 0, mach = 0, vel = 0, t = 0, lejos = 0, toque = 0, g = 0, q = 0; int roturas = 0; std::map<std::string, bool> cumple; std::string falta; };

// Vuelo sin piloto (agua, modelismo, alta potencia): enciende, suelta etapas a las horas de la receta y espera a que quede quieta.
Medida vuelo(const Ficha& f, double viento) {
    Medida m; Craft c = nave(f); LaunchSite s; int modo = 0; sitio(f.lugar, s, modo); World w; w.t = hora(); w.wx.wind = viento; Vessel* v = w.launch(c, s, modo); const u32 id = v->id; const double t0 = w.t, a0 = v->fl.alt; auto T = trabajos(); std::vector<Tracker> tr; std::vector<std::string> nom;
    for (auto& t : T) for (auto* k : f.trabajos) if (t.id == k) { tr.emplace_back(); tr.back().begin(t.metas, c, w, id); nom.push_back(t.id); } v->ctl.thr = 1; if (v->controllable()) { v->ctl.sas = Sas::Hold; v->ctl.att = v->q; } w.ignition(*v); size_t et = 0; double tq = 0; const dvec3 p0 = rotInv(bodyRot(EARTH, w.t), v->r);
    while (w.t - t0 < 1500) {
        if (et < f.r.etapas.size() && w.t - t0 >= f.r.etapas[et]) { w.stage(*v); et++; } w.advance(.05); for (auto& t : tr) t.events(w); for (auto& e : w.events) if (e.vessel == id) { if (e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Melt || e.type == Ev::Burst || e.type == Ev::Explode || e.type == Ev::ChuteTorn) m.roturas++; if (e.type == Ev::Touch) m.toque = maxv(m.toque, (double)e.size); }
        w.events.clear(); for (auto& t : tr) t.step(w, .05); v = w.find(id); if (!v) break; m.alto = maxv(m.alto, v->fl.alt - a0); m.mach = maxv(m.mach, v->fl.mach); m.vel = v->fl.vmax; m.g = v->fl.gmax; m.q = v->fl.qmax; m.lejos = length(rotInv(bodyRot(EARTH, w.t), v->r) - p0); if (v->rest && m.alto > 2) { if (tq == 0) tq = w.t; if (w.t - tq > 2) break; }
    }
    m.t = (tq > 0 ? tq : w.t) - t0; for (size_t i = 0; i < tr.size(); i++) { m.cumple[nom[i]] = tr[i].all(); for (size_t k = 0; k < tr[i].goals.size(); k++) if (tr[i].st[k] != 1) m.falta += nom[i] + ": " + goalText(tr[i].goals[k], 0) + strf(" (%.1f); ", tr[i].val[k]); } return m;
}

// Piezas que se pueden tener en el capitulo del trabajo: las que presta el cliente, las que se compran hasta ese capitulo o las que ya vienen con el nivel.
const char* CAPS[] = {"patio", "club", "potencia", "empresa", "orbita", "gigantes", "luna", "marte", "abierto"}; const int NIVEL[] = {0, 1, 2, 3, 3, 4, 4, 5, 5};
int cap(const std::string& s) { for (int i = 0; i < 9; i++) if (s == CAPS[i]) return i; return 8; }
std::string prohibidas(const Craft& c, const Trabajo& t) {
    static std::map<std::string, int> de; if (de.empty()) { Json j = leerJson(fs::data("historia/mejoras.json")); for (auto& k : j["mejoras"].arr()) for (auto& p : k["p"].arr()) de[p.str()] = cap(k["cap"].str()); } std::set<std::string> o; const int k = cap(t.cap);
    for (auto& p : c.parts) { const std::string& id = p.def->id; if (std::find(t.presta.begin(), t.presta.end(), id) != t.presta.end()) continue; auto i = de.find(id); if (i != de.end() ? i->second > k : p.def->level > NIVEL[k]) o.insert(id); } std::string s; for (auto& x : o) s += x + " "; return s;
}

// Vuelo con piloto automatico: sube a la orbita de la receta y despues hace lo que diga 'luego'. Si la primera etapa puede volver, otro piloto la trae de regreso al mismo tiempo, igual que en el juego.
struct Mision { bool orbita = false, fin = false; double ap = 0, pe = 0, inc = 0, t = 0, masa = 0, prop = 0, dv = 0, q = 0, g = 0; std::string msg, falta; std::map<std::string, bool> cumple; };
bool puedeVolver(const Vessel& v) { bool c = false, p = false, m = false; for (auto& x : v.parts) { c |= x.is(PT::Command); p |= x.is(PT::Leg); m |= x.is(PT::Engine); } return c && p && m; }
Craft archivo(const char* id) { Json j = leerJson(fs::data(strf("naves/%s.json", id))); Craft c; std::string e; c.load(j, &e); c.layout(); return c; }
// Una nave que ya esta arriba: gasta 'etapas' etapas y queda sola en la orbita pedida.
u32 arriba(World& w, const Craft& c, int etapas, const dvec3& r, const dvec3& v, double lleno = 1) {
    auto ejes = [&] { dvec3 z = normalize(v), y = -normalize(r - z * dot(r, z)); return fromMat3(dmat3(cross(y, z), y, z)); }; std::vector<u32> antes; for (auto& o : w.vessels) antes.push_back(o->id); World h; h.t = w.t; Vessel* k = h.place(Vessel::fromCraft(c), EARTH, r, v, ejes()); const u32 id = k->id; for (int i = 0; i < etapas; i++) { h.stage(*k); h.advance(3); k = h.find(id); } Vessel s = *k; s.stage = etapas ? s.stage : s.stages; for (auto& p : s.parts) { if (p.is(PT::Tank)) { p.ox *= lleno; p.fu *= lleno; } if (p.is(PT::Panel)) p.want = p.dep = 1; } s.ctl.panels = true; s.ctl.sas = Sas::Prograde; s.ctl.thr = 0; return w.place(std::move(s), EARTH, r, v, ejes())->id;
}
// El plano de una orbita que pasa sobre el lugar de despegue dentro de 'espera' segundos, y donde tiene que estar el objetivo para que la nave le llegue 'fase' grados por detras.
void orbitaBlanco(const World& w, const LaunchSite& s, double inc, double alt, double espera, double fase, dvec3& r, dvec3& v) {
    const double t1 = w.t + espera, a = body(EARTH).radius + alt, n = std::sqrt(body(EARTH).mu / (a * a * a)); const dquat Q = bodyRot(EARTH, t1); const dvec3 u = Q * geoDir(s.lat, s.lon), pol = Q * dvec3(0, 0, 1), pp = normalize(pol - u * dot(pol, u)), q = cross(u, pp); const double x = clampv(std::cos(inc) / std::cos(s.lat), -1., 1.), y = std::sqrt(1 - x * x); dvec3 h = pp * x + q * y; if (dot(cross(h, u), pol) < 0) h = pp * x - q * y; const double th = (17 + fase) * DEG - n * (espera + 500); const dvec3 d = dquat::axisAngle(h, th) * u; r = d * a; v = cross(h, d) * (n * a);
}
Mision mision(const Ficha& f, bool entera = true) {
    Mision m; Craft c = nave(f); LaunchSite s; int modo = 0; sitio(f.lugar, s, modo); World w; w.t = hora(); w.wx.wind = .15; Vessel* v = w.launch(c, s, modo); u32 id = v->id, blanco = 0; const double t0 = w.t; const dvec3 base = normalize(rotInv(bodyRot(v->body, w.t), v->r)); auto T = trabajos(); std::vector<Tracker> tr; std::vector<std::string> nom; for (auto& t : T) for (auto* k : f.trabajos) if (t.id == k) { tr.emplace_back(); tr.back().begin(t.metas, c, w, id); nom.push_back(t.id); }
    if (entera && !strcmp(f.r.luego, "acoplar")) { dvec3 a, b; const bool est = !strcmp(f.id, "capsula_estacion"); orbitaBlanco(w, s, f.r.inc, est ? 420e3 : 300e3, 420, est ? 22 : 9, a, b); blanco = est ? arriba(w, archivo("iss"), 0, a, b) : arriba(w, c, 3, a, b, .04); w.focus = id; v = w.find(id); }
    Autopilot ap, vuelta; u32 suelta = 0; auto da = [&](double dt) { if (dt > .3) { w.warp = dt / .05; w.update(.05); w.warp = 1; } else w.advance(dt); for (auto& t : tr) { t.events(w); t.step(w, dt); } if (f.r.reserva > 0 && !suelta) for (auto& o : w.vessels) if (o->id != id && puedeVolver(*o)) { suelta = o->id; ApParams q; q.site = base; q.hasSite = true; vuelta.start(AP::Return, q, w, *o); } w.events.clear(); v = w.find(id); if (!v && blanco) if (Vessel* o = w.find(blanco)) for (auto& g : o->ligas) if (g.ia == id || g.ib == id) { v = o; id = blanco; break; } return v != nullptr; };
    auto sigue = [&](Autopilot& a, double tmax) { const double h = w.t; while (w.t - h < tmax && !a.done && !a.failed) { a.update(w, *v, .05); double k = clampv(a.warpHint(w, *v), 1., v->fl.alt > 1e6 ? 1000. : 50.); Vessel* o = suelta && !vuelta.done && !vuelta.failed ? w.find(suelta) : nullptr; if (o) { vuelta.update(w, *o, .05); k = 1; } if (v->fl.alt < 150e3 && v->fl.rho > 0) k = 1; if (!da(.05 * k)) { m.msg = strf("se perdio la nave a los %.1f s", w.t - t0); return false; } } m.msg = a.msg[0]; return a.done; };
    ApParams p; p.alt = f.r.alt; p.inc = f.r.inc; p.reserve = f.r.reserva; p.target = blanco; ap.start(AP::Ascent, p, w, *v); if (sigue(ap, 12000)) { m.orbita = true; const Body& B = body(v->body); Elements o = elements(B.mu, v->r, v->v); m.ap = o.ra - B.radius; m.pe = o.rp - B.radius; m.inc = std::acos(clampv(dot(normalize(cross(v->r, v->v)), normalize(bodyRot(v->body, w.t) * dvec3(0, 0, 1))), -1., 1.)) / DEG; m.masa = v->mass; for (auto& x : v->parts) if (x.is(PT::Tank)) m.prop += x.ox + x.fu; m.dv = burnPlan(*v).dv(); m.q = v->fl.qmax; m.g = v->fl.gmax; m.t = w.t - t0; m.fin = true; const std::string L = entera ? f.r.luego : "";
        if (L == "acoplar") { // suelta la etapa si todavia la lleva, va hasta la otra nave, acopla y, si es tanquero, le pasa propelente
            const bool cap = !strcmp(f.id, "capsula_estacion"); if (cap) { w.stage(*v); for (int k = 0; k < 200 && v; k++) da(.05); } const double p0 = [&] { double q = 0; for (auto& x : v->parts) q += x.propMass(); return q; }(), h = w.t; m.fin = false; if (v) { ap.start(AP::Dock, p, w, *v); m.fin = sigue(ap, 1e5); } if (v && m.fin) { double q = 0; for (auto& x : v->parts) q += x.propMass(); INFO("%s: acopla %.1f h despues de llegar a la orbita; %.0f kg de propelente antes de salir", f.id, (w.t - h) / 3600, p0); (void)q; }
            if (v && m.fin && !cap) { int de = -1, a = -1; for (size_t i = 0; i < v->parts.size(); i++) if (v->parts[i].is(PT::Tank) && v->parts[i].ph.propId == P_RP1LOX) { if (de < 0 || v->parts[i].propMass() > v->parts[(size_t)de].propMass()) de = (int)i; if (a < 0 || v->parts[i].propMass() < v->parts[(size_t)a].propMass()) a = (int)i; } double kg = 0; for (int k = 0; k < 240 && de >= 0 && a != de; k++) { double x = w.transfer(*v, de, a, 50); kg += x; for (auto& t : tr) t.flow(x); if (!da(.05)) break; } INFO("%s: pasa %.0f kg de un tanque al otro", f.id, kg); } for (int k = 0; k < 100 && v; k++) da(.05); }
        if (L == "bajar") { ApParams q; ap.start(AP::Entry, q, w, *v); m.fin = sigue(ap, 2e5); for (int k = 0; k < 100 && v; k++) da(.05); if (v) INFO("%s: %s, %zu piezas", f.id, ap.msg[0].c_str(), v->parts.size()); }
        if (L == "soltar") { w.stage(*v); for (int k = 0; k < 600 && v; k++) da(.05); }
        if (L == "soltar" && v && !strcmp(f.id, "estacion_nucleo")) { // primera visita: con la capsula acoplada ya son tres modulos y gente adentro
            const dquat g = dquat::axisAngle(normalize(cross(v->r, v->v)), -1500 / length(v->r)); INFO("%s: suelta la etapa y queda en %.1f t con %zu bocas", f.id, v->mass / 1000, v->bocas.size()); const u32 n = arriba(w, archivo("capsula_estacion"), 4, g * v->r, g * v->v); Autopilot d; ApParams q; q.target = id; w.focus = n; d.start(AP::Dock, q, w, *w.find(n)); m.fin = false; const double h = w.t; while (w.t - h < 4000 && !d.done && !d.failed) { Vessel* k = w.find(n); if (!k) k = w.find(id); if (!k) break; d.update(w, *k, .05); if (!da(.05)) break; } m.fin = d.done; m.msg = d.msg[0]; if (v) INFO("%s: visita acoplada en %.0f s; %.1f t, %zu piezas", f.id, w.t - h, v->mass / 1000, v->parts.size()); for (int k = 0; k < 100 && v; k++) da(.05); }
        if (L == "geo") { std::vector<Maneuver> M; m.fin = false; if (planGeo(v->body, w.t, v->r, v->v, M)) { INFO("%s: subida %.0f m/s, arriba %.0f m/s a las %.1f h", f.id, length(M[0].dv), length(M[1].dv), (M[1].t - w.t) / 3600); ap.nodes = {M[0]}; ap.start(AP::Node, p, w, *v); if (sigue(ap, 1e5)) { w.stage(*v); for (int k = 0; k < 400 && v; k++) da(.05); if (v) { ap.nodes = {M[1]}; ap.start(AP::Node, p, w, *v); m.fin = sigue(ap, 1e5); for (int k = 0; k < 200 && v; k++) da(.05); } } } }
        for (double h = w.t; suelta && !vuelta.done && !vuelta.failed && w.t - h < 900; ) { Vessel* b = w.find(suelta); if (!b) break; vuelta.update(w, *b, .05); if (!da(.05)) break; } if (suelta) { m.msg = vuelta.msg[0]; for (int k = 0; k < 100 && v; k++) da(.05); } }
    for (size_t i = 0; i < tr.size(); i++) { m.cumple[nom[i]] = tr[i].all(); for (size_t k = 0; k < tr[i].goals.size(); k++) if (tr[i].st[k] != 1) m.falta += nom[i] + ": " + goalText(tr[i].goals[k], 0) + strf(" (%.1f); ", tr[i].val[k]); } return m;
}

// Lo que se muestra en el catalogo: datos medidos volando.
void medirNave(const Ficha& f, const Craft& c, Json& m) {
    (void)c; if (f.r.alt > 0) { Mision v = mision(f, false); if (v.orbita) { m.set("orbita", std::round(v.pe / 1000)); m.set("inc", std::round(v.inc * 10) / 10); m.set("sobra", std::round(v.prop)); m.set("dvOrbita", std::round(v.dv)); m.set("subida", std::round(v.t)); m.set("g", std::round(v.g * 10) / 10); m.set("q", std::round(v.q / 1000)); } return; }
    if (!strcmp(f.lugar, "orbita")) return;   /* ya esta arriba: alcanza con lo que dice la cuenta */
    Medida v = vuelo(f, .15); m.set("alto", std::round(v.alto)); m.set("vel", std::round(v.vel)); m.set("mach", std::round(v.mach * 100) / 100); m.set("g", std::round(v.g)); m.set("aire", std::round(v.t)); m.set("lejos", std::round(v.lejos)); if (v.roturas == 0) m.set("toque", std::round(v.toque * 10) / 10); }

void revisar(const char* cat, double estab) {
    auto T = trabajos(); for (auto& f : flota()) if (!strcmp(f.cat, cat)) {
        Craft c = nave(f); CraftStats st = craftStats(c); int graves = 0; for (auto& n : st.notes) if (n.level > 1) { graves++; INFO("%s: %s", f.id, n.es.c_str()); } SI(graves == 0); SI(st.stab >= estab); for (auto& t : T) for (auto* k : f.trabajos) if (t.id == k) { std::string p = prohibidas(c, t); if (!p.empty()) INFO("%s usa piezas que no hay en %s: %s", f.id, t.cap.c_str(), p.c_str()); SI(p.empty()); }
        std::map<std::string, bool> ok; Medida m; std::vector<double> V = {.15}; if (!strcmp(f.id, "agua_paracaidas")) V.push_back(.03);   // el invernadero se vuela un dia sin viento, como dice la pista
        for (double viento : V) { Medida q = vuelo(f, viento); for (auto& k : q.cumple) ok[k.first] = ok[k.first] || k.second; if (viento == V[0]) m = q; } INFO("%s: %.0f m, M %.2f, %.0f s en el aire, cae a %.0f m, toca a %.1f m/s; %.3g kg, estabilidad %.1f, cuesta %.0f", f.id, m.alto, m.mach, m.t, m.lejos, m.toque, st.mass, st.stab, st.cost);
        for (auto& k : ok) { if (!k.second) INFO("%s no cumple %s: %s", f.id, k.first.c_str(), m.falta.c_str()); SI(k.second); }
    }
}
}

PRUEBA(flota_agua) { listo({EARTH}); revisar("agua", 1); }
PRUEBA(flota_modelo) { listo({EARTH}); revisar("modelo", 1.2); }
PRUEBA(flota_potencia) { listo({EARTH}); revisar("potencia", 1); }
PRUEBA(flota_empresa) { listo({EARTH}); revisar("empresa", 1); }

// Naves que suben con piloto: llegan a la orbita de la receta, cumplen las metas y no usan nada que no se pueda comprar en ese capitulo.
static void volar(const char* id) {
    listo({EARTH}); const Ficha& f = *ficha(id); Craft c = nave(f); CraftStats st = craftStats(c); for (auto& n : st.notes) if (n.level > 1) { INFO("%s: %s", id, n.es.c_str()); SI(false); } for (auto& t : trabajos()) for (auto* k : f.trabajos) if (t.id == k) { std::string p = prohibidas(c, t); if (!p.empty()) INFO("%s usa piezas que no hay en %s: %s", id, t.cap.c_str(), p.c_str()); SI(p.empty()); }
    Mision m = mision(f); INFO("%s: %.1f t, %d piezas, %.1f M; %.0f x %.0f km a %.1f grados en %.0f s, %.2f t en orbita con %.2f t de propelente y %.0f m/s; q %.0f kPa, %.1f g; %s", id, st.mass / 1000, st.parts, st.cost / 1e6, m.pe / 1000, m.ap / 1000, m.inc, m.t, m.masa / 1000, m.prop / 1000, m.dv, m.q / 1000, m.g, m.msg.c_str());
    SI(m.orbita); SI(m.pe > f.r.alt - 12e3); SI(m.ap < f.r.alt + 15e3); if (std::isfinite(f.r.inc)) CERCA(m.inc, f.r.inc / DEG, .4); SI(m.g < 6); SI(m.q < 45e3); for (auto& k : m.cumple) { if (!k.second) INFO("%s no cumple %s: %s", id, k.first.c_str(), m.falta.c_str()); SI(k.second); }
}
// Copias de cohetes reales: tienen que llegar a su orbita sin romperse. g: tope de aceleracion (los de verdad tampoco eran suaves).
static void copia(const char* id, double g = 6, double q = 45, double arriba = 20) {
    listo({EARTH}); const Ficha& f = *ficha(id); Craft c = nave(f); CraftStats st = craftStats(c); for (auto& n : st.notes) if (n.level > 1) { INFO("%s: %s", id, n.es.c_str()); SI(false); } Mision m = mision(f); INFO("%s: %.1f t, %.1f m, %d piezas; %.0f x %.0f km a %.1f grados en %.0f s, %.2f t en orbita con %.2f t de propelente y %.0f m/s; q %.0f kPa, %.1f g; %s", id, st.mass / 1000, st.len, st.parts, m.pe / 1000, m.ap / 1000, m.inc, m.t, m.masa / 1000, m.prop / 1000, m.dv, m.q / 1000, m.g, m.msg.c_str());
    SI(m.orbita); SI(m.fin); SI(m.pe > f.r.alt - 15e3); SI(m.ap < f.r.alt + arriba * 1e3); if (std::isfinite(f.r.inc)) CERCA(m.inc, f.r.inc / DEG, arriba > 100 ? 1. : .5); /* la última etapa sólida no se puede cortar ni corregir */ SI(m.g < g); SI(m.q < q * 1e3);
}
PRUEBA(real_sputnik) { copia("real_sputnik", 8, 45, 80); }
PRUEBA(real_vostok) { copia("real_vostok"); }
PRUEBA(real_soyuz) { copia("real_soyuz"); }
PRUEBA(real_atlas) { copia("real_atlas", 9); }
PRUEBA(real_gemini) { copia("real_gemini", 8); }
PRUEBA(real_saturno1b) { copia("real_saturno1b"); }
PRUEBA(real_saturno5) { copia("real_saturno5"); }
PRUEBA(real_kosmos) { copia("real_kosmos"); }
PRUEBA(real_proton) { copia("real_proton"); }
PRUEBA(real_n1) { copia("real_n1"); }
PRUEBA(real_zenit) { copia("real_zenit"); }
PRUEBA(real_energia) { copia("real_energia"); }
PRUEBA(real_europeo88) { copia("real_europeo88"); }
PRUEBA(real_europeo96) { copia("real_europeo96"); }
PRUEBA(real_nueve) { copia("real_nueve"); }
PRUEBA(real_h2a) { copia("real_h2a"); }
PRUEBA(real_lm1) { copia("real_lm1", 24, 45, 40000); }
PRUEBA(real_lm2f) { copia("real_lm2f"); }
PRUEBA(real_lm5) { copia("real_lm5"); }
PRUEBA(real_lvm3) { copia("real_lvm3"); }
PRUEBA(real_sls) { copia("real_sls"); }
PRUEBA(real_titan3c) { copia("real_titan3c"); }
PRUEBA(real_pslv) { copia("real_pslv", 6, 80); }
PRUEBA(real_lucero) { copia("real_lucero", 6, 80); }
PRUEBA(real_nova) { copia("real_nova"); }
PRUEBA(real_dragon) { copia("real_dragon"); }
// Los chicos con ultimas etapas solidas: no se pueden apagar, asi que la orbita sale estirada; de verdad tambien.
PRUEBA(real_juno) { copia("real_juno", 48, 45, 1500); }
PRUEBA(real_vanguard) { copia("real_vanguard", 24, 45, 9000); }
PRUEBA(real_scout) { copia("real_scout", 18, 120, 3500); }
PRUEBA(real_lambda) { copia("real_lambda", 40, 240, 9000); }
PRUEBA(real_ss520) { copia("real_ss520", 55, 300, 7000); }
PRUEBA(real_diamant) { copia("real_diamant", 28, 45, 6500); }
// Inventados.
PRUEBA(inv_picaflor) { copia("inv_picaflor"); }
PRUEBA(inv_malvon) { copia("inv_malvon", 9, 130, 1500); }
PRUEBA(inv_nandu) { copia("inv_nandu", 7, 85, 60); }
PRUEBA(inv_condor27) { copia("inv_condor27"); }
PRUEBA(inv_ceibo) { copia("inv_ceibo"); }
PRUEBA(inv_tresmarias) { copia("inv_tresmarias"); }
PRUEBA(inv_paloborracho) { copia("inv_paloborracho"); }
PRUEBA(inv_deuntiron) { copia("inv_deuntiron", 9); }
PRUEBA(inv_cincoesquinas) { copia("inv_cincoesquinas"); }
PRUEBA(inv_yacare) { copia("inv_yacare"); }
PRUEBA(inv_huemul) { copia("inv_huemul"); }
PRUEBA(inv_lobizon) { copia("inv_lobizon"); }

// Derecho para arriba, sin piloto, soltando cada etapa a la hora de la receta: la altura tiene que ser la que alcanzaron los de verdad.
static void recto(const char* id, double lo, double hi, double toque = 12) {
    listo({EARTH}); const Ficha& f = *ficha(id); Craft c = nave(f); CraftStats st = craftStats(c); for (auto& n : st.notes) if (n.level > 1) { INFO("%s: %s", id, n.es.c_str()); SI(false); } const Medida m = vuelo(f, .15); INFO("%s: %.4g kg, %.2f m; sube %.1f km, %.0f m/s (M %.1f), %.1f g, q %.0f kPa; cae a %.1f km y toca a %.1f m/s a los %.0f s; %d roturas", id, st.mass, st.len, m.alto / 1000, m.vel, m.mach, m.g, m.q / 1000, m.lejos / 1000, m.toque, m.t, m.roturas); SI(m.alto > lo * 1000); SI(m.alto < hi * 1000); if (toque > 0) SI(m.toque < toque);
}
PRUEBA(real_a4) { recto("real_a4", 170, 206, 0); }   // 20 de junio de 1944: 176 km. Caia entero, no traia paracaidas
PRUEBA(real_redstone) { recto("real_redstone", 270, 330); }   // el vuelo de verdad salio inclinado: 187 km
PRUEBA(real_wac) { recto("real_wac", 70, 95); }   // 70-80 km
PRUEBA(real_canopus) { recto("real_canopus", 80, 100); }   // 82-100 km
PRUEBA(real_rigel) { recto("real_rigel", 290, 340); }   // 310-320 km
PRUEBA(real_vsb30) { recto("real_vsb30", 240, 280); }   // 240-270 km
PRUEBA(real_littlejoe) { recto("real_littlejoe", 60, 95); }
PRUEBA(inv_saturnito) { recto("inv_saturnito", .35, .7, 8); }
PRUEBA(inv_sifones) { recto("inv_sifones", .06, .2, 12); }

// Saltan, se quedan flotando y se posan de cola en otro lugar.
static void salta(const char* id, double alto) {
    listo({EARTH}); const Ficha& f = *ficha(id); Craft c = nave(f); LaunchSite s; int modo = 0; sitio(f.lugar, s, modo); World w; w.t = hora(); w.wx.wind = .2; Vessel* v = w.launch(c, s, modo); const u32 id_ = v->id; w.focus = id_; const double a0 = v->fl.alt, t0 = w.t; v->ctl.sas = Sas::Direction; v->ctl.dir = normalize(v->r); v->ctl.thr = 1; w.ignition(*v);
    int malas = 0; double toque = 0; auto da = [&] { w.update(1 / 30.); for (auto& e : w.events) malas += e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Explode || e.type == Ev::Burst || e.type == Ev::Melt; w.events.clear(); v = w.find(id_); return v != nullptr; };
    while (v && w.t - t0 < 60 && v->fl.alt - a0 < alto) { const double m = v->mass, F = v->curThrust / maxv(.05, v->ctl.thr); v->ctl.dir = normalize(v->r); v->ctl.thr = v->fl.vs > 8 && F > 0 ? clampv(m * 9.8 / F, .1, 1.) : 1; if (!da()) break; } SI(v != nullptr); if (!v) return; SI(v->fl.alt - a0 >= alto);
    Autopilot ap; ap.start(AP::Hover, ApParams(), w, *v); double t1 = w.t, h0 = 0, dh = 0; while (w.t - t1 < 25 && !ap.failed && v) { ap.update(w, *v, 1 / 30.); if (!da()) break; if (w.t - t1 > 15) { if (h0 == 0) h0 = v->fl.alt; dh = maxv(dh, std::fabs(v->fl.alt - h0)); } } SI(v != nullptr && !ap.failed); SI(dh < 1); if (!v) return;
    const std::string flota_ = ap.msg[0]; ap.stop(*v); ap.start(AP::Land, ApParams(), w, *v); t1 = w.t; while (w.t - t1 < 120 && !ap.done && !ap.failed && v) { ap.update(w, *v, 1 / 30.); const double vs = v->fl.vs; const bool aire = !v->nTouch; if (!da()) break; if (aire && v->nTouch) toque = maxv(toque, -vs); } SI(v != nullptr && ap.done); if (!v) return; const double derecha = dot(v->q * dvec3(0, 0, 1), normalize(v->r));
    INFO("%s: %.0f kg; %s; %s Toca a %.1f m/s y queda parada (%.3f), %d roturas", id, v->mass, flota_.c_str(), ap.msg[0].c_str(), toque, derecha, malas); SI(derecha > .98); SI(toque < 3); SI(malas == 0);
}
PRUEBA(real_dcx) { salta("real_dcx", 60); }
PRUEBA(inv_mamboreta) { salta("inv_mamboreta", 40); }

// Paseo corto al espacio volado a mano: corta el motor cuando la punta pasa los cien kilometros, suelta la capsula y arma los paracaidas; el cohete vuelve solo.
PRUEBA(real_once) { // real: 105-107 km; el cohete se posa a los siete minutos y medio, la capsula a los diez y pico
    listo({EARTH}); const Ficha& f = *ficha("real_once"); Craft c = nave(f); LaunchSite s, z; int modo = 0, mz = 0; sitio(f.lugar, s, modo); sitio("zona", z, mz); World w; w.t = hora(); w.wx.wind = .15; Vessel* v = w.launch(c, s, modo); const u32 id = v->id; w.focus = id; const double t0 = w.t; v->ctl.sas = Sas::Hold; v->ctl.att = v->q; v->ctl.thr = 1; w.ignition(*v); const Body& B = body(EARTH);
    int malas = 0; double tope = 0, tc = 0, tb = 0, toca = 0; u32 b = 0; int paso = 0; Autopilot ap; bool casa = false;
    while (w.t - t0 < 1200) { if (paso == 0 && w.t - t0 > 30 && elements(B.mu, v->r, v->v).ra - B.radius > 104e3) { v->ctl.thr = 0; paso = 1; tc = w.t; } if (paso == 1 && w.t - tc > 6) { w.stage(*v); paso = 2; tc = w.t; } if (paso == 2 && w.t - tc > 4) { w.stage(*v); paso = 3; }
        if (paso >= 2 && !b) for (auto& o : w.vessels) if (o->id != id && puedeVolver(*o)) { b = o->id; SI(vuelveSola(*o)); ApParams q; q.site = geoDir(z.lat, z.lon); q.hasSite = true; ap.start(AP::Return, q, w, *o); INFO("se separan a %.1f km con %.0f kg de propelente en el cohete", o->fl.alt / 1000, [&] { double k = 0; for (auto& x : o->parts) if (x.is(PT::Tank)) k += x.propMass(); return k; }()); }
        if (b && !ap.done && !ap.failed) if (Vessel* o = w.find(b)) ap.update(w, *o, .05); w.advance(.05); for (auto& e : w.events) if (e.vessel == id || e.vessel == b) malas += e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Explode || e.type == Ev::Burst || e.type == Ev::Melt || e.type == Ev::ChuteTorn; w.events.clear(); const double vs = v->fl.vs; const bool aire = !v->nTouch; v = w.find(id); if (!v) break; if (aire && v->nTouch && paso == 3) toca = maxv(toca, -vs); tope = maxv(tope, v->fl.alt); if (ap.done && tb == 0) tb = w.t; if (v->rest && (ap.done || ap.failed)) break; }
    SI(v != nullptr); if (!v) return; INFO("Once Minutos: %.1f km; el cohete: %s (%.0f s); la capsula toca a %.1f m/s a los %.0f s, %.1f g; %d roturas", tope / 1000, ap.msg[0].c_str(), tb - t0, toca, w.t - t0, v->fl.gmax, malas); casa = ap.done; SI(casa); SI(tope > 100e3); SI(tope < 112e3); SI(toca < 9); SI(malas == 0);
}
// La misma vuelta con viento de brisa a temporal, cortando antes o despues y con cuadros lentos o rapidos: tiene que tocar sin correrse de costado y arriba de la losa (43 m de radio).
PRUEBA(real_once_viento) {
    listo({EARTH}); const Ficha& f = *ficha("real_once"); const Body& B = body(EARTH); double peor = 0, lejos = 0; for (int k = 0; k < 9; k++) {
        Craft c = nave(f); LaunchSite s, z; int modo = 0, mz = 0; sitio(f.lugar, s, modo); sitio("zona", z, mz); World w; w.t = hora() + 60 * k; w.wx.wind = .05 * (k + 1); w.wx.dir = 2.4 * k; Vessel* v = w.launch(c, s, modo); const u32 id = v->id; w.focus = id; const double t0 = w.t, dt = k % 3 == 0 ? .0167 : k % 3 == 1 ? .05 : .1; v->ctl.sas = Sas::Hold; v->ctl.att = v->q; v->ctl.thr = 1; w.ignition(*v); int paso = 0, malas = 0; double tc = 0, vh = 0, d = 1e9; u32 b = 0; Autopilot ap;
        while (w.t - t0 < 700) { v = w.find(id); if (!v) break; if (paso == 0 && w.t - t0 > 30 && elements(B.mu, v->r, v->v).ra - B.radius > 101e3 + 900 * k) { v->ctl.thr = 0; paso = 1; tc = w.t; } if (paso == 1 && w.t - tc > 6) { w.stage(*v); paso = 2; tc = w.t; } if (paso == 2 && w.t - tc > 4) { w.stage(*v); paso = 3; }
            if (paso >= 2 && !b) for (auto& o : w.vessels) if (o->id != id && puedeVolver(*o)) { b = o->id; ApParams q; q.site = geoDir(z.lat, z.lon); q.hasSite = true; ap.start(AP::Return, q, w, *o); } Vessel* o = b ? w.find(b) : nullptr; if (b && !o) break; if (o) { ap.update(w, *o, dt); if (!o->nTouch && o->fl.agl < 40) vh = o->fl.hs; }
            w.advance(dt); for (auto& e : w.events) if (e.vessel == b && b) malas += e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Explode || e.type == Ev::Burst || e.type == Ev::Melt; w.events.clear(); if (ap.done || ap.failed) break; }
        if (const Vessel* o = b ? w.find(b) : nullptr) d = length(normalize(rotInv(bodyRot(EARTH, w.t), o->r)) - geoDir(z.lat, z.lon)) * B.radius; peor = maxv(peor, vh); lejos = maxv(lejos, d); SI(ap.done && malas == 0 && vh < 1.5 && d < 40); if (!ap.done || malas || vh >= 1.5 || d >= 40 || std::getenv("VER")) INFO("viento %.2f, paso %.3f: %s; de costado %.1f m/s, a %.0f m, %d roturas", w.wx.wind, dt, ap.msg[0].c_str(), vh, d, malas); }
    INFO("nueve vueltas con viento: de costado %.1f m/s y a %.0f m, la peor", peor, lejos);
}
// Las que ya empiezan en orbita: alcanza con que tengan con que ir a donde dice la nota.
PRUEBA(inv_espacio) {
    listo({EARTH}); struct E { const char* id; double dv; }; for (E e : {E{"inv_bichito", 12000}, E{"inv_yaguarete", 7800}}) { Craft c = nave(*ficha(e.id)); CraftStats st = craftStats(c); INFO("%s: %.0f kg, %.1f m, %.0f m/s en %.1f dias de empuje", e.id, st.mass, st.len, st.plan.dv(), st.plan.time() / 86400); SI(st.plan.dv() > e.dv); SI(st.control); }
}

PRUEBA(flota_condor1) { volar("condor1"); }
PRUEBA(flota_cubesats) { volar("condor1_cubesats"); }
PRUEBA(flota_polar) { volar("condor1_polar"); }
PRUEBA(flota_geo) { volar("condor_geo"); }
PRUEBA(flota_vuelve) { volar("condor_vuelve"); }
PRUEBA(flota_gigante) { volar("gigante"); }
PRUEBA(flota_visita) { volar("capsula_estacion"); }
PRUEBA(flota_tanquero) { volar("tanquero"); }
PRUEBA(flota_estacion) { volar("estacion_nucleo"); }
PRUEBA(flota_capsula) { volar("capsula_orbita"); }

// Los archivos de datos/naves son lo que arma este programa; con NAVES se vuelven a escribir.
PRUEBA(flota_archivos) {
    listo({EARTH}); const char* e = std::getenv("NAVES"); const std::string dir = fs::data("naves/"), cuales = e ? strf(",%s,", e) : ""; Json ant = leerJson(dir + "indice.json"), ind = Json::array(); int mal = 0;
    for (auto& f : flota()) {
        Craft c = nave(f); Json j = c.save(), rec = Json::object(); j.set("nombre_en", f.en); j.set("nota_en", f.nota_en); j.set("cat", f.cat); const std::string arch = dir + f.id + ".json"; Json viejo; for (auto& k : ant.arr()) if (k["id"].str() == f.id) viejo = k;
        if (!f.r.etapas.empty()) { Json t = Json::array(); for (double x : f.r.etapas) t.push(x); rec.set("etapas", t); } if (f.r.alt > 0) { rec.set("ap", "ascenso"); rec.set("alt", f.r.alt); if (std::isfinite(f.r.inc)) rec.set("inc", f.r.inc); } if (f.r.reserva > 0) rec.set("reserva", f.r.reserva); if (*f.r.luego) rec.set("luego", f.r.luego); if (rec.size()) j.set("vuelo", rec);
        const bool toca = e && (cuales == ",1," || cuales.find(std::string(",") + f.id + ",") != std::string::npos); if (!toca) { Json h = leerJson(arch); bool igual = h["piezas"].dump() == j["piezas"].dump() && h["nombre_en"].str() == f.en; Craft d; std::string er; bool carga = d.load(h, &er); if (!igual || !carga) { mal++; INFO("%s: el archivo no es el que arma el generador %s", f.id, er.c_str()); } if (!viejo.isNull()) ind.push(viejo); continue; }
        CraftStats st = craftStats(c); Json m = Json::object(); m.set("masa", std::round(st.mass * 1e4) / 1e4); m.set("largo", std::round(st.len * 100) / 100); m.set("piezas", st.parts); m.set("costo", std::round(st.cost)); if (st.plan.dv() > 0) m.set("dv", std::round(st.plan.dv())); medirNave(f, c, m);
        std::string txt = j.dump(0); SI(fs::writeAtomic(arch, txt.data(), txt.size())); Json k = Json::object(), n = Json::array(), d = Json::array(), tr = Json::array(); n.push(f.es); n.push(f.en); d.push(f.nota); d.push(f.nota_en); for (auto* t : f.trabajos) tr.push(t); k.set("id", f.id); k.set("name", n); k.set("desc", d); k.set("cat", f.cat); k.set("lugar", f.lugar); k.set("trabajos", tr); if (rec.size()) k.set("vuelo", rec); k.set("medido", m); ind.push(k); INFO("escrita %s", f.id);
    }
    for (auto& k : ant.arr()) if (!ficha(k["id"].str())) ind.push(k);   // las que escriben otros programas (Luna, planetas) se dejan como estan
    SI(mal == 0); if (e) { std::string txt = ind.dump(1); SI(fs::writeAtomic(dir + "indice.json", txt.data(), txt.size())); }
}

// ---------- Aborto con torre de escape ----------
PRUEBA(aborto_torre) { // real: los ensayos desde la mesa suben 1,8-2 km y bajan a 1-2 km; en vuelo, 14-17 g de punta
    listo({EARTH}); struct Caso { double t; bool sas; const char* q; }; for (Caso k : {Caso{-1, true, "en la mesa"}, Caso{62, true, "a los 62 s de vuelo"}, Caso{62, false, "a los 62 s y con el SAS apagado"}}) { const double ta = k.t;
        World w; w.t = hora(); w.wx.wind = .15; w.resist = 1; Craft c = archivo("capsula_orbita"); LaunchSite s; s.lat = 28.608 * DEG; s.lon = -80.604 * DEG; Vessel* v = w.launch(c, s, 1); SI(v != nullptr); if (!v) return; const u32 id = v->id; w.focus = id; w.advance(1); v = w.find(id); Autopilot ap; ApParams p; p.alt = 220e3; p.inc = 28.7 * DEG; if (ta > 0) { w.stage(*v); v->release = true; ap.start(AP::Ascent, p, w, *v); const double t0 = w.t; while (w.t - t0 < ta && v) { ap.update(w, *v, 1 / 30.); w.update(1 / 30.); v = w.find(id); } } SI(v != nullptr); if (!v) continue; w.events.clear();
        v->ctl.abort = true; for (auto& q : v->parts) if (q.is(PT::Engine)) q.active = false; for (size_t i = 0; i < v->parts.size(); i++) if (v->parts[i].is(PT::Escape)) { SI(w.toggle(*v, (int)i)); break; } if (!k.sas) { ap.stop(*v); v->ctl.sas = Sas::Off; } const double tb = w.t; const dvec3 f0 = normalize(rotInv(bodyRot(EARTH, w.t), v->r)); double g = 0, alto = 0, baja = 0, cerca = 1e9; bool roto = false;
        while (w.t - tb < 700) { ap.update(w, *v, 1 / 60.); w.update(1 / 60.); v = w.find(id); if (!v) break; for (auto& e : w.events) if (e.vessel == id && (e.type == Ev::Break || e.type == Ev::ChuteTorn || e.type == Ev::Crush || e.type == Ev::Explode)) roto = true; w.events.clear(); if (v->nTouch || v->fl.water || v->rest) break; baja = -v->fl.vs; g = maxv(g, length(v->aFelt) / 9.80665); alto = maxv(alto, v->fl.agl); if (w.t - tb > 1 && w.t - tb < 60) for (auto& o : w.vessels) if (o->id != id) for (auto& q : o->parts) if (q.is(PT::Tank)) cerca = minv(cerca, length(o->r - v->r)); }
        SI(v != nullptr); if (!v) continue; const double lejos = length(normalize(rotInv(bodyRot(EARTH, w.t), v->r)) - f0) * body(EARTH).radius; INFO("%s: hasta %.0f m, %.1f g, toca a %.1f m/s a %.0f m de donde salió, %.0f s; el cohete nunca a menos de %.0f m", k.q, alto, g, baja, lejos, w.t - tb, cerca); SI(!roto); SI(g < 19); SI(baja > 4 && baja < 9); SI(lejos > 500); SI(alto > 1200); SI(ap.mode == AP::Off); SI(sano(w)); bool gente = false; for (auto& q : v->parts) if (q.is(PT::Capsule) && !q.dead) gente = true; SI(gente);
        if (ta < 0) { bool mesa = false; for (auto& o : w.vessels) if (o->held && o->parts.size() > 20) mesa = true; SI(mesa); }
    }
}

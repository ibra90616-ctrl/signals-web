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
    for (auto& t : T) for (auto* k : f.trabajos) if (t.id == k) { tr.emplace_back(); tr.back().begin(t.metas, c, w, id); nom.push_back(t.id); } w.ignition(*v); size_t et = 0; double tq = 0; const dvec3 p0 = rotInv(bodyRot(EARTH, w.t), v->r);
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

// Lo que se muestra en el catalogo: datos medidos volando.
void medirNave(const Ficha& f, const Craft& c, Json& m) { (void)c; if (f.r.alt > 0) return; Medida v = vuelo(f, .15); m.set("alto", std::round(v.alto)); m.set("vel", std::round(v.vel)); m.set("mach", std::round(v.mach * 100) / 100); m.set("g", std::round(v.g)); m.set("aire", std::round(v.t)); m.set("lejos", std::round(v.lejos)); if (v.roturas == 0) m.set("toque", std::round(v.toque * 10) / 10); }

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

// Los archivos de datos/naves son lo que arma este programa; con NAVES se vuelven a escribir.
PRUEBA(flota_archivos) {
    listo({EARTH}); const char* e = std::getenv("NAVES"); const std::string dir = fs::data("naves/"), cuales = e ? strf(",%s,", e) : ""; Json ant = leerJson(dir + "indice.json"), ind = Json::array(); int mal = 0;
    for (auto& f : flota()) {
        Craft c = nave(f); Json j = c.save(), rec = Json::object(); j.set("nombre_en", f.en); j.set("nota_en", f.nota_en); const std::string arch = dir + f.id + ".json"; Json viejo; for (auto& k : ant.arr()) if (k["id"].str() == f.id) viejo = k;
        if (!f.r.etapas.empty()) { Json t = Json::array(); for (double x : f.r.etapas) t.push(x); rec.set("etapas", t); } if (f.r.alt > 0) { rec.set("ap", "ascenso"); rec.set("alt", f.r.alt); if (std::isfinite(f.r.inc)) rec.set("inc", f.r.inc); } if (f.r.reserva > 0) rec.set("reserva", f.r.reserva); if (*f.r.luego) rec.set("luego", f.r.luego); if (rec.size()) j.set("vuelo", rec);
        const bool toca = e && (cuales == ",1," || cuales.find(std::string(",") + f.id + ",") != std::string::npos); if (!toca) { Json h = leerJson(arch); bool igual = h["piezas"].dump() == j["piezas"].dump() && h["nombre_en"].str() == f.en; Craft d; std::string er; bool carga = d.load(h, &er); if (!igual || !carga) { mal++; INFO("%s: el archivo no es el que arma el generador %s", f.id, er.c_str()); } if (!viejo.isNull()) ind.push(viejo); continue; }
        CraftStats st = craftStats(c); Json m = Json::object(); m.set("masa", std::round(st.mass * 1e4) / 1e4); m.set("largo", std::round(st.len * 100) / 100); m.set("piezas", st.parts); m.set("costo", std::round(st.cost)); if (st.plan.dv() > 0) m.set("dv", std::round(st.plan.dv())); medirNave(f, c, m);
        std::string txt = j.dump(0); SI(fs::writeAtomic(arch, txt.data(), txt.size())); Json k = Json::object(), n = Json::array(), d = Json::array(), tr = Json::array(); n.push(f.es); n.push(f.en); d.push(f.nota); d.push(f.nota_en); for (auto* t : f.trabajos) tr.push(t); k.set("id", f.id); k.set("name", n); k.set("desc", d); k.set("cat", f.cat); k.set("lugar", f.lugar); k.set("trabajos", tr); if (rec.size()) k.set("vuelo", rec); k.set("medido", m); ind.push(k); INFO("escrita %s", f.id);
    }
    SI(mal == 0); if (e) { std::string txt = ind.dump(1); SI(fs::writeAtomic(dir + "indice.json", txt.data(), txt.size())); }
}

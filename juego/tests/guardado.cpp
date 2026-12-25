// Guardar y cargar el universo: ida y vuelta exacta y continuacion identica, bit a bit.
#include "prueba.h"
#include "naves.h"
#include <cstring>
using namespace ig;

static Json leer(const std::string& s) { Json j; Json::parse(s, j); return j; }
static bool igual(const dvec3& a, const dvec3& b) { return std::memcmp(&a, &b, sizeof(dvec3)) == 0; }
// Guarda, carga en otro mundo, compara el texto y sigue los dos a la par.
static void idaVuelta(World& w, const char* que, double seguir = 4) {
    std::string a = w.save().dump(); std::string err; World z; bool ok = z.load(leer(a), &err); SI(ok); if (!ok) { INFO("%s: no cargo: %s", que, err.c_str()); return; } std::string b = z.save().dump(); SI(a == b); if (a != b) { size_t i = 0; while (i < a.size() && i < b.size() && a[i] == b[i]) i++; INFO("%s: difiere en %zu: ...%s | ...%s", que, i, a.substr(i > 60 ? i - 60 : 0, 120).c_str(), b.substr(i > 60 ? i - 60 : 0, 120).c_str()); }
    SI(z.vessels.size() == w.vessels.size()); size_t e0 = w.events.size(); int n = (int)(seguir * 60), malos = 0; double t0 = w.t; for (int i = 0; i < n && !malos; i++) { w.advance(1. / 60); z.advance(1. / 60); if (w.vessels.size() != z.vessels.size() || w.t != z.t) { malos++; INFO("%s: a los %.3f s hay %zu y %zu naves", que, w.t - t0, w.vessels.size(), z.vessels.size()); break; } for (size_t k = 0; k < w.vessels.size(); k++) { const Vessel &x = *w.vessels[k], &y = *z.vessels[k]; if (x.id != y.id || !igual(x.r, y.r) || !igual(x.v, y.v) || !igual(x.w, y.w) || x.mass != y.mass || x.parts.size() != y.parts.size()) { malos++; INFO("%s: a los %.3f s se separa la nave %u (dr %.3g, dv %.3g, dw %.3g, dm %.3g)", que, w.t - t0, x.id, length(x.r - y.r), length(x.v - y.v), length(x.w - y.w), x.mass - y.mass); break; } } }
    SI(malos == 0); SI(w.events.size() - e0 == z.events.size()); INFO("%-34s %7zu bytes, %zu naves, %zu piezas", que, a.size(), w.vessels.size(), w.vessels.empty() ? 0 : w.vessels[0]->parts.size());
}
PRUEBA(guardado_vuelos) {
    listo({MOON}); { World w; w.t = hora(); Vessel* v = w.launch(cAgua(), PATIO); w.ignition(*v); w.advance(.045); idaVuelta(w, "agua soplando"); }
    { World w; w.t = hora(); Vessel* v = w.launch(cAlfa("motor_c6"), PATIO); w.ignition(*v); w.advance(1); idaVuelta(w, "modelo con motor", 12); }
    { World w; w.t = hora(); w.wx.wind = .5; Vessel* v = w.launch(cLanzador(), PATIO); w.launch(cAlfa("motor_a8"), {EARTH, 28.6 * DEG, -80.62 * DEG}); w.advance(.5); idaVuelta(w, "lanzador en la mesa", 1); w.ignition(*v); w.advance(1); idaVuelta(w, "arrancando", 3); w.advance(20); idaVuelta(w, "subiendo", 4); v = w.active(); w.stage(*v); w.advance(.2); idaVuelta(w, "separando", 4); }
    { World w; w.t = hora(); Vessel* v = w.launch(cPesado(), PATIO); w.ignition(*v); w.advance(12); idaVuelta(w, "con solidos y puntales", 3); v = w.active(); v->parts[3].sep = v->parts[3].is(PT::Decoupler); for (size_t i = 0; i < v->parts.size(); i++) if (v->parts[i].is(PT::Tank)) { v->booms.push_back((int)i); break; } w.advance(.5); SI(w.vessels.size() > 3); idaVuelta(w, "explotado", 5); }
}
PRUEBA(guardado_paradas) {
    listo({MOON}); { World w; w.t = hora(); LaunchSite s = PATIO; Vessel* v = w.launch(cCapsula(), s, 3); u32 id = v->id; for (int i = 0; i < 60 * 30 && !w.find(id)->rest; i++) w.advance(1. / 60); SI(w.find(id)->rest); idaVuelta(w, "capsula apoyada"); }
    { World w; w.t = hora(); dvec3 r, v0; orbita(EARTH, w.t, 3500, 28 * DEG, 0, 2, r, v0); Env e; Vessel* v = w.place(Vessel::fromCraft(cCapsula()), EARTH, r, cross(bodyOmega(EARTH, w.t), r) - normalize(r) * 90, fromTo(dvec3(0, 0, 1), normalize(r))); u32 id = v->id; for (auto& p : v->parts) if (p.is(PT::Chute)) p.armed = true; w.advance(6); idaVuelta(w, "bajo paracaidas", 10); (void)id; (void)e; }
    { World w; w.t = hora(); LaunchSite s{MOON, 10 * DEG, 12 * DEG}; w.launch(cLunar(), s, 3); w.advance(1); idaVuelta(w, "modulo lunar asentandose", 8); }
}
PRUEBA(guardado_orbita) {
    listo(); World w; w.t = hora(); auto poner = [&](const Craft& c, double alt) { dvec3 r, v; orbita(EARTH, w.t, alt, 51.6 * DEG, 0, .3, r, v); return w.place(Vessel::fromCraft(c), EARTH, r, v, dquat()); }; Vessel* s = poner(cEstacion(), 408e3); u32 id = s->id; s->name = "Estación \"Uno\""; s->ctl.panels = true; s->ctl.sas = Sas::Hold; for (int k = 0; k < 2; k++) { Vessel* b = poner(k ? cModulo() : cRemolque(), 410e3); b->name = strf("Visita %d", k); int p = -1, q = b->bocas[0].part; s = w.find(id); for (auto& x : s->bocas) if (!x.busy && p < 0) p = x.part; SI(w.dock(id, p, b->id, q)); }
    GroundProp g; g.def = Catalog::get().find("riel_lanzamiento"); g.D = 1; g.L = 3.6; g.pos = {1, 2, 3}; w.props.push_back(g); Collider bx; bx.c = {6.3e6, 1, 2}; bx.h = {1, 2, 3}; w.boxes.push_back(bx); w.advance(1); idaVuelta(w, "estacion con dos visitas", 3); s = w.find(id); SI(s->ligas.size() == 2); std::string a = w.save().dump(); World z; SI(z.load(leer(a))); s = z.find(id); SI(s->name == "Estación \"Uno\""); int k = -1; for (auto& p : s->bocas) if (p.busy) k = p.part; u32 o = z.undock(*s, k); SI(o != 0); SI(z.find(o) && z.find(o)->name.find("Visita") == 0); SI(z.props.size() == 1 && z.boxes.size() == 1);
    { World y; y.t = hora(); dvec3 r, v; orbita(EARTH, y.t, 408e3, 51.6 * DEG, 0, .3, r, v); Vessel *a1 = y.place(Vessel::fromCraft(cModulo()), EARTH, r, v, dquat()), *b1 = y.place(Vessel::fromCraft(cRemolque()), EARTH, r, v, dquat()); const Port &p = a1->bocas[0], &q = b1->bocas[0]; b1->q = fromTo(b1->q * q.d, -(a1->q * p.d)) * b1->q; b1->r = a1->worldAt(p.p) + a1->q * p.d * .22 - b1->q * (q.p - b1->com); b1->v = a1->v; y.advance(.5); SI(a1->capt); idaVuelta(y, "en plena captura", 5); SI(y.vessels.size() == 1); }
}
PRUEBA(guardado_errores) { // una partida danada no toca el mundo que esta corriendo
    listo(); World w; w.t = hora(); Vessel* v = w.launch(cAlfa("motor_a8"), PATIO); u32 id = v->id; std::string err; Json j = w.save(); SI(!w.load(Json::object(), &err)); SI(!err.empty()); std::string a = j.dump(); size_t k = a.find("ojiva_plastica"); SI(k != std::string::npos); a.replace(k, 14, "ojiva_perdida_"); err.clear(); SI(!w.load(leer(a), &err)); SI(err.find("ojiva_perdida_") != std::string::npos); SI(w.find(id) != nullptr && w.vessels.size() == 1); INFO("%s", err.c_str());
}

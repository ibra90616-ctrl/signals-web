// Naves de serie para ir lejos: se revisa cada una en el taller, se vuela el viaje como lo haria el jugador (piloto automatico, planificador del mapa y etapas) y se mira si cumple las metas de su trabajo.
// Para regenerar datos/naves: NAVES=1 ./build/pruebas lejos_archivos  (NAVES=luna_orbita,marte_sonda regenera solo esas; INDICE=datos/naves/indice.json mide el ascenso y pone al dia sus entradas del catalogo). VER=1 muestra el relato de cada vuelo.
#include "prueba.h"
#include "flota_lejos.h"
#include "game/map_plan.h"
#include <map>
#include <set>
using namespace ig;

namespace {
// Un viaje completo: la nave, su piloto y las metas de los trabajos que la sugieren.
// Chofer: mira el suelo que viene por siete caminos, dobla para esquivar los pozos y afloja donde no hay como esquivarlos.
void conduce(World& w, Vessel& s, double gas) {
    const VPart* a = nullptr; for (auto& p : s.parts) if (p.is(PT::Rover)) a = &p; if (!a) return; dquat Q = bodyRot(s.body, w.t); dvec3 up = normalize(rotInv(Q, s.r)), f = rotInv(Q, s.q * (a->rot * dvec3(1, 0, 0))); f = normalize(f - up * dot(f, up)); dvec3 de = cross(f, up); auto& T = Terrain::get(); const double R = body(s.body).radius, g = body(s.body).mu / (R * R), k = a->D / 2.4, v = maxv(.3, s.fl.hs), bat = 1.48 * k, giro = minv(.52, std::atan(bat * .5 * g * .3 / maxv(.05, v * v))), largo = 3 + v * 3; double mejor = 1e9, pend = 1, vol = 0;
    for (int i = -3; i <= 3; i++) { double st = i / 3., Rt = i ? bat * .5 / std::tan(st * giro) : 1e9, c = .004 * i * i, m = 0, h0[2] = {0, 0}; for (double l = .4; l < largo; l += .4) { double an = l / Rt, x = i ? Rt * std::sin(an) : l, y = i ? Rt * (1 - std::cos(an)) : 0, h[2]; for (int q = 0; q < 2; q++) { double t = (q ? .62 : -.62) * k; h[q] = T.height(s.body, normalize(up + (f * (x - std::sin(an) * t) + de * (y + std::cos(an) * t)) / R)); if (l > .5) { double p = std::fabs(h[q] - h0[q]) / .4; c += p * p * (p > .2 ? 4 : 1) / (1 + .1 * l); if (l < 1.5 + 2.2 * v) m = maxv(m, p); } h0[q] = h[q]; } double p = std::fabs(h[1] - h[0]) / (1.24 * k); c += p * p * 2; m = maxv(m, p * .8); } if (c < mejor) { mejor = c; pend = m; vol = st; } }
    s.ctl.steer = vol; s.ctl.brakes = false; s.ctl.drive = gas * clampv(1.35 - pend * 3.2, .22, 1.);
}
struct Viaje {
    const Ficha& f; World w; u32 id = 0; double t0 = 0, toca = 0, gmax = 0, qmax = 0, carga = 0; std::string floja; Autopilot ap; std::vector<Tracker> tr; std::vector<std::string> nom; std::string msg; int roturas = 0, saltos = 0; bool ver = std::getenv("VER") != nullptr, limpia = true; std::string ult;
    explicit Viaje(const Ficha& k) : f(k) { w.t = hora(); w.wx.wind = .15; }
    Vessel* v() { return w.find(id); }
    void metas(const Craft& c) { for (auto& t : trabajos()) for (auto* k : f.trabajos) if (t.id == k) { tr.emplace_back(); tr.back().begin(t.metas, c, w, id); nom.push_back(t.id); } t0 = w.t; }
    void despega() { Craft c = nave(f); LaunchSite s; int modo = 0; sitio(f.lugar, s, modo); id = w.launch(c, s, modo)->id; metas(c); }
    void di(const char* q) { if (!ver) return; Vessel* s = v(); if (!s) { printf("  [%9.0f] %s: no hay nave\n", w.t - t0, q); return; } const Body& B = body(s->body); Elements o = elements(B.mu, s->r, s->v); printf("  [%9.0f s = %6.1f d] %s | %s: alt %.0f km, %.0f x %.0f km, %.0f m/s, %.2f t, quedan %.0f m/s, carga %.1f/%.1f kWh, etapa %d/%d\n", w.t - t0, (w.t - t0) / 86400, q, B.name[0], s->fl.alt / 1e3, (o.rp - B.radius) / 1e3, (o.ra - B.radius) / 1e3, length(s->v), s->mass / 1e3, burnPlan(*s).dv(), s->charge, s->chargeMax, s->stage, s->stages); }
    // Lo que pasa entre un cuadro y el siguiente: roturas, golpes y metas.
    bool mira(double dt) {
        for (auto& t : tr) { t.events(w); t.step(w, dt); } for (auto& e : w.events) { const bool mal = e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Melt || e.type == Ev::Burst || e.type == Ev::Explode || e.type == Ev::ChuteTorn || e.type == Ev::StartFail; if (e.vessel == id) { if (mal) roturas++; if (e.type == Ev::Touch) toca = maxv(toca, (double)e.size); } if (ver && (mal || e.type == Ev::Separate || e.type == Ev::Eject)) { const char* q = "?"; for (auto& o : w.vessels) for (auto& p : o->parts) if (p.uid == e.uid) q = p.def->id.c_str(); printf("     (%.1f) %s nave %u: suceso %d en %s %.3g %s\n", e.t - t0, e.vessel == id ? "" : "otra", e.vessel, (int)e.type, q, (double)e.size, e.text.c_str()); } }
        w.events.clear(); if (limpia) w.vessels.erase(std::remove_if(w.vessels.begin(), w.vessels.end(), [&](auto& o) { return o->debris && o->id != id; }), w.vessels.end());   // las etapas gastadas no hacen falta
        Vessel* s = v(); if (!s) { msg = "se perdio la nave"; return false; } gmax = maxv(gmax, s->fl.gload); qmax = maxv(qmax, s->fl.q); for (auto& p : s->parts) if (p.load > carga) { carga = p.load; floja = strf("%s a los %.0f s", p.def->id.c_str(), w.t - t0); } return true;
    }
    double rapido(double k) { return clampv(k, 1., w.maxWarp(*v()) > 4 ? 1e6 : 4.); }   // en orbita libre se acelera todo lo que haga falta, aunque el juego de cerca de un astro permita menos
    bool cuadro(double warp) { // red de seguridad: si la nave apareciera en cualquier lado (le pasaba a kepler() en las trayectorias de escape), vuelve atras y prueba con otro paso; cierre() exige que no haya pasado nunca
        const double a = w.t; Vessel* s = v(); const dvec3 r0 = s->r, v0 = s->v; const BodyId b0 = s->body; for (int i = 0; i < 8; i++) { w.warp = warp; w.update(1 / 30.); s = v(); if (!s || warp <= 60 || s->rest || (length(bodyPos(s->body, w.t) + s->r - bodyPos(b0, a) - r0 - (bodyPos(b0, w.t) - bodyPos(b0, a))) < 1.6 * (w.t - a) * (length(v0) + length(s->v) + (s->body == b0 ? 0. : 5e4)) && length(s->v) < 6e4)) break; w.t = a; s->r = r0; s->v = v0; s->body = b0; warp = i == 0 ? warp * .83 : i == 1 ? minv(warp, 9000.) : i == 2 ? minv(warp, 450.) : warp * .6; saltos++; } return mira(w.t - a);
    }
    bool corre(AP m, const ApParams& p, double tmax, const char* q) {
        Vessel* s = v(); if (!s) return false; ap.start(m, p, w, *s); const double h = w.t; while (w.t - h < tmax && !ap.done && !ap.failed) { const double k = rapido(ap.warpHint(w, *s)); ap.update(w, *s, k / 30); if (ver) { std::string x; for (char ch : ap.msg[0]) if (!strchr("0123456789.-", ch)) x += ch; if (x != ult) { ult = x; printf("     (%.0f) %s\n", w.t - t0, ap.msg[0].c_str()); } } if (!cuadro(k)) return false; s = v(); }
        msg = ap.msg[0]; const bool ok = ap.done; ap.stop(*s); if (!ok) INFO("%s, %s: %s", f.id, q, ap.failed ? msg.c_str() : "no termino a tiempo"); di(q); return ok;
    }
    bool sube(double alt) { ApParams p; p.alt = alt; const bool ok = corre(AP::Ascent, p, 12000, "en orbita"); paneles(true); return ok; }   // una vez arriba se abren los paneles para esperar la fecha de salida
    // Deja pasar el tiempo sin tocar nada, tan rapido como permite el juego.
    bool espera(double hasta) { while (w.t < hasta) if (!cuadro(rapido((hasta - w.t) * 2))) return false; return true; }
    // Pone en orbita la carga sola, sin las etapas de abajo ya soltadas (cortes) y con los tanques a 'lleno': para probar la bajada en muchos lugares sin repetir el viaje.
    static Craft sinLanzador(Craft c, int cortes) { c.layout(); while (cortes-- > 0) { int k = -1; for (size_t i = 0; i < c.parts.size(); i++) if (c.parts[i].def->type == PT::Decoupler && c.parts[i].stage > 0 && c.parts[i].parent >= 0 && c.parts[i].at.kind == AK::Stack && c.parts[i].at.pn == 0) { int j = (int)i; bool alto = true; for (int q = c.parts[i].parent; q >= 0; q = c.parts[(size_t)q].parent) if (c.parts[(size_t)q].def->type == PT::Decoupler) alto = false; if (alto && (k < 0 || c.parts[(size_t)j].stage < c.parts[(size_t)k].stage)) k = j; } if (k < 0) break; c.remove(k); } c.layout(); int m = 99; for (auto& p : c.parts) if (p.stage > 0) m = minv(m, p.stage); for (auto& p : c.parts) if (p.stage > 0) p.stage -= m - 1; return c; }   // quedan las etapas de la nave entera, corridas
    void coloca(int cortes, BodyId b, double alt, double inc, double raan, double u, double lleno) {
        Craft c = sinLanzador(nave(f), cortes); dvec3 r, x; orbita(b, w.t, alt, inc * DEG, raan * DEG, u * DEG, r, x); Vessel* s = w.place(Vessel::fromCraft(c), b, r, x, fromTo(dvec3(0, 0, 1), normalize(x))); id = w.focus = s->id; s->stage = 0; for (auto& p : s->parts) if (p.is(PT::Tank)) { p.ox *= lleno; p.fu *= lleno; } s->massProps(false); w.stage(*s); tr.clear(); nom.clear(); metas(nave(f)); di("colocada");
    }
    void paneles(bool on) { if (Vessel* s = v()) s->ctl.panels = on; }
    bool etapa(const char* q, double s = 8) { Vessel* k = v(); if (!k) return false; w.stage(*k); const double h = w.t; while (w.t - h < s) if (!cuadro(1)) return false; di(q); return true; }
    // Salida hacia otro astro con el planificador del mapa, como con el boton "pronto y barata"; freno: contar lo que cuesta quedar en orbita al llegar.
    bool viaje(BodyId to, double alt, bool freno, double* llega = nullptr) {
        Vessel* s = v(); mapa::TripReq q; q.b = s->body; q.t = w.t; q.r = s->r; q.v = s->v; q.orbit = true; q.to = to; mapa::TripMap m; if (!mapa::tripMap(q, m)) { msg = "sin camino"; return false; } struct O { double x; int i, j; }; std::vector<O> op; for (int a = 0; a < m.n; a++) for (int c = 0; c < m.m; c++) { double x = m.cost(a, c, freno); if (std::isfinite(x) && m.date(a) > w.t + 60) op.push_back({x + (to == MOON || m.kind == mapa::TripKind::Home ? 60. : 9.) * (m.date(a) - w.t + m.tof(c) * .3) / 86400, a, c}); } std::sort(op.begin(), op.end(), [](const O& a, const O& b) { return a.x < b.x; });
        mapa::TripPlan o; bool ok = false; for (int vez = 0; vez < 2 && !ok; vez++) { std::vector<size_t> ya; for (size_t k = 0; k < op.size() && ya.size() < 60 && !ok && op[k].x < op[0].x + 700; k++) { bool lejos = true; for (size_t h : ya) if (std::abs(op[h].i - op[k].i) < 2 - vez && std::abs(op[h].j - op[k].j) < 2 - vez) lejos = false; if (!lejos) continue; ya.push_back(k); const size_t c = (size_t)(op[k].i * m.m + op[k].j); for (bool libre : {true, false}) if (!ok) ok = mapa::tripPlan(q, m.kind, m.date(op[k].i), m.tof(op[k].j), alt, libre, o, freno ? 1 : .15) && length(o.mv.dv) < m.dep[c] + 250 && (!freno || o.dvArr < m.arr[c] + 250); } } if (!ok) { msg = "sin plan"; return false; }   // cerca de media vuelta el planificador a veces devuelve un viaje carisimo: se prueba la fecha que sigue, como haria cualquiera al ver el precio
        if (ver) printf("  plan a %s: %.0f m/s en %.1f dias, %.0f de viaje, pasa a %.0f km, frenar %.0f m/s\n", body(to).name[0], length(o.mv.dv), (o.mv.t - w.t) / 86400, (o.tArr - o.mv.t) / 86400, o.alt / 1e3, o.dvArr); if (llega) *llega = o.tArr; if (o.mv.t - w.t > 2 * 86400) { w.jump(o.mv.t - 30000); w.events.clear(); if (!v()) { msg = "se perdio esperando la fecha"; return false; } di("paso el tiempo"); } ap.nodes = {o.mv}; return corre(AP::Node, {}, o.mv.t - w.t + 4000, "salida");   // la espera larga se saltea como en el libro de cuentas del juego
    }
    // Retoque de rumbo a mitad de camino, como el boton del mapa.
    bool retoca(BodyId to, double alt, double tA) { Vessel* s = v(); mapa::TripReq q; q.b = s->body; q.t = w.t; q.r = s->r; q.v = s->v; q.orbit = true; q.to = to; mapa::TripPlan o; if (!mapa::tripFix(q, w.t + 600, tA, alt, o)) { msg = "sin retoque"; di("sin retoque"); return false; } if (ver) printf("  retoque de %.1f m/s, pasa a %.0f km\n", length(o.mv.dv), o.alt / 1e3); if (length(o.mv.dv) < .02) return true; dvec3 r1, v1; const double mu = body(s->body).mu; kepler(mu, s->r, s->v, o.mv.t - w.t, r1, v1); v1 += orbitAxes(r1, v1) * o.mv.dv; ap.nodes = {o.mv}; const bool ok = corre(AP::Node, {}, 4000, "retoque"); if ((s = v()) && ver) { dvec3 r2, v2; kepler(mu, r1, v1, w.t - o.mv.t, r2, v2); printf("  error del retoque: %.2f m/s y %.0f m\n", length(s->v - v2), length(s->r - r2)); } return ok; }
    bool hastaAstro(BodyId b, double tmax) { const double h = w.t; while (v() && v()->body != b && w.t - h < tmax) if (!cuadro(rapido(2e5))) return false; di("llegada"); return v() && v()->body == b; }
    // Ida completa: salida, soltar el lanzador, retoque de rumbo y espera hasta el otro astro.
    bool ida(BodyId to, double alt, bool freno, const char* suelta = "sin lanzador", double dias = 1, double tope = 6) { double ta = 0; return viaje(to, alt, freno, &ta) && etapa(suelta) && espera(w.t + dias * 86400) && retoca(to, alt, ta) && espera(ta - (tope < 50 ? 1.2 : 12) * 86400) && retoca(to, alt, ta) && hastaAstro(to, tope * 86400); }   // y otro retoque chiquito poco antes de llegar: medio metro por segundo de error el primer dia son cientos de km al final
    // Vuelta a casa: deja el punto bajo a 'alt', suelta la etapa de servicio, pone el escudo adelante, arma los paracaidas y espera el suelo.
    bool reentra(double alt, double alto = 300e3, int etapas = 1) {
        Vessel* s = v(); { std::vector<Maneuver> o; const double d = 1800; dvec3 r, x; kepler(body(s->body).mu, s->r, s->v, d, r, x); const Body& B = body(s->body); dvec3 h = normalize(cross(r, x)), u = normalize(r), e = cross(h, u); auto baja = [&](double k) { Elements q = elements(B.mu, r, x + e * k); return q.rp - B.radius; }; double a = -400, b = 400; for (int i = 0; i < 60; i++) { double m = (a + b) / 2; (baja(m) < alt ? a : b) = m; } Maneuver m; m.t = w.t + d; m.dv = tmul(orbitAxes(r, x), e * ((a + b) / 2)); if (ver) printf("  punto bajo en %.0f km; retoque de %.1f m/s\n", (elements(B.mu, s->r, s->v).rp - B.radius) / 1e3, length(m.dv)); if (length(m.dv) > .05) { ap.nodes = {m}; if (!corre(AP::Node, {}, 6000, "rumbo a casa")) return false; } }
        while (v() && v()->fl.alt > alto) if (!cuadro(rapido((v()->fl.alt - alto) / 11200 * 12))) return false; di("antes de entrar"); for (int i = 0; i < etapas; i++) if (!etapa("capsula sola", 5)) return false; s = v(); s->ctl.sas = Sas::Retrograde; s->ctl.rcs = true; const double h = w.t; gmax = 0; qmax = 0; bool armo = false; while (w.t - h < 6000) { s = v(); if (!s) return false; if (!armo && s->fl.alt < 80e3) { w.stage(*s); armo = true; } if (s->nTouch || s->fl.water || s->rest) break; if (!cuadro(1)) return false; } di("abajo"); return espera(w.t + 20);
    }
    // Deja pasar dias parada en el suelo, como con los botones del libro de cuentas, y mira que la energia alcance de noche.
    bool inverna(int dias) { double lo = 1; for (int i = 0; i < dias * 4; i++) { w.jump(w.t + 21600); w.events.clear(); const Vessel* s = v(); if (!s) { INFO("se perdio a los %.1f dias", i * .25); return false; } lo = minv(lo, s->charge / maxv(1e-9, s->chargeMax)); } INFO("%s: %d dias en el suelo, la bateria bajo hasta %.0f %%", f.id, dias, lo * 100); di("despues de esperar"); return lo > .05; }
    // La tecla de un grupo de accion: toca una por una las piezas que lo tienen, como en el juego.
    bool tecla(int g, const char* q, double seg = 40) { std::vector<int> us; Vessel* s = v(); if (!s) return false; for (auto& p : s->parts) if (p.groups >> (g - 1) & 1) us.push_back(p.uid); for (int u : us) if ((s = v())) for (size_t i = 0; i < s->parts.size(); i++) if (s->parts[i].uid == u) { w.toggle(*s, (int)i); break; } const double h = w.t; while (w.t - h < seg) if (!cuadro(4)) return false; di(q); return !us.empty() && v(); }
    // Espera en el suelo, de a medio dia, hasta que el trabajo quede cumplido.
    bool junta(int dias) { const double h = w.t; for (int i = 0; i < dias * 2 && !cumple(); i++) { w.jump(w.t + 43200); if (!mira(43200)) return false; } INFO("%s: %.1f dias en el suelo hasta cumplir", f.id, (w.t - h) / 86400); di("despues de juntar"); return cumple(); }
    // Maneja derecho, sin volcar, hasta juntar los metros que pide el trabajo.
    bool maneja(double tmax, double gas = 1) { Vessel* s = v(); limpia = false; if (!s) return false; if (ver) for (auto& p : s->parts) printf("   %s en %.2f %.2f %.2f masa %.0f\n", p.def->id.c_str(), p.pos.x, p.pos.y, p.pos.z, p.m); const double h = w.t; double vm = 0, vuelco = 0, gira = 0; dvec3 p0 = rotInv(bodyRot(s->body, w.t), s->r); while (w.t - h < tmax && !cumple()) { s = v(); if (w.t > gira) { conduce(w, *s, gas); gira = w.t + .2; } if (!cuadro(1)) return false; s = v(); vm = maxv(vm, s->fl.hs); vuelco = maxv(vuelco, 90 - s->fl.pitch / DEG); if (ver) { dvec3 up = normalize(rotInv(bodyRot(s->body, w.t), s->r)), n = Terrain::get().ground(s->body, up).n; printf("   %.1f s: %.1f m, %.2f m/s, vs %.2f, inclinado %.1f, toca %d, ladera %.1f\n", w.t - h, length(rotInv(bodyRot(s->body, w.t), s->r) - p0), s->fl.hs, s->fl.vs, 90 - s->fl.pitch / DEG, (int)s->nTouch, std::acos(clampv(dot(n, up), -1., 1.)) / DEG); } } s->ctl.drive = s->ctl.steer = 0; s->ctl.brakes = true; INFO("%s: manejo %.0f s hasta %.0f m, a %.1f m/s como mucho, inclinado hasta %.0f grados, le quedan %.1f kWh", f.id, w.t - h, length(rotInv(bodyRot(s->body, w.t), s->r) - p0), vm, vuelco, s->charge); di("despues de manejar"); return cumple(); }
    void cierre() { INFO("%s: %.1f dias, %.1f g, q %.0f kPa, union mas cargada %.0f %% (%s), toca a %.1f m/s, %d roturas%s; falta: %s", f.id, (w.t - t0) / 86400, gmax, qmax / 1e3, carga * 100, floja.c_str(), toca, roturas, saltos ? strf(", %d saltos de kepler()", saltos).c_str() : "", falta().c_str()); SI(roturas == 0); SI(saltos == 0); SI(cumple()); }
    bool cumple() const { for (auto& t : tr) if (!t.all()) return false; return !tr.empty(); }
    std::string falta() const { std::string s; for (size_t i = 0; i < tr.size(); i++) for (size_t k = 0; k < tr[i].goals.size(); k++) if (tr[i].st[k] != 1) s += nom[i] + ": " + goalText(tr[i].goals[k], 0) + strf(" (%.1f); ", tr[i].val[k]); return s; }
};

// Piezas que se pueden tener en el capitulo del trabajo (ver flota.cpp).
const char* CAPS[] = {"patio", "club", "potencia", "empresa", "orbita", "gigantes", "luna", "marte", "abierto"}; const int NIVEL[] = {0, 1, 2, 3, 3, 4, 4, 5, 5};
int cap(const std::string& s) { for (int i = 0; i < 9; i++) if (s == CAPS[i]) return i; return 8; }
std::string prohibidas(const Craft& c, const Trabajo& t) {
    static std::map<std::string, int> de; if (de.empty()) { Json j = leerJson(fs::data("historia/mejoras.json")); for (auto& k : j["mejoras"].arr()) for (auto& p : k["p"].arr()) de[p.str()] = cap(k["cap"].str()); } std::set<std::string> o; const int k = cap(t.cap);
    for (auto& p : c.parts) { const std::string& id = p.def->id; if (std::find(t.presta.begin(), t.presta.end(), id) != t.presta.end()) continue; auto i = de.find(id); if (i != de.end() ? i->second > k : p.def->level > NIVEL[k]) o.insert(id); } std::string s; for (auto& x : o) s += x + " "; return s;
}
void taller(const Ficha& f) { // sin avisos graves y sin piezas que no se puedan comprar todavia
    Craft c = nave(f); CraftStats st = craftStats(c); for (auto& n : st.notes) if (n.level > 1) { INFO("%s: %s", f.id, n.es.c_str()); SI(false); } for (auto& t : trabajos()) for (auto* k : f.trabajos) if (t.id == k) { std::string p = prohibidas(c, t); if (!p.empty()) INFO("%s usa piezas que no hay en %s: %s", f.id, t.cap.c_str(), p.c_str()); SI(p.empty()); }
    INFO("%s: %.1f t, %d piezas, %.1f m, %.1f M, %.0f m/s", f.id, st.mass / 1000, st.parts, st.len, st.cost / 1e6, st.plan.dv());
}
const Ficha& ver_(const char* id) { const Ficha* f = fichaLejos(id); SI(f != nullptr); return *f; }
}

PRUEBA(lejos_taller) { listo({EARTH}); for (auto& f : flotaLejos()) taller(f); }

PRUEBA(lejos_sobrevuelo) { // sube, sale hacia la Luna y pasa cerca con la sonda ya suelta
    listo({EARTH, MOON}); Viaje j(ver_("luna_sobrevuelo")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MOON, 100e3, false)); SI(j.espera(j.w.t + 86400)); j.di("despues"); j.cierre();
}
PRUEBA(lejos_orbita) {
    listo({EARTH, MOON}); Viaje j(ver_("luna_orbita")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MOON, 100e3, true)); SI(j.corre(AP::Circularize, {}, 2 * 86400, "en orbita de la Luna")); SI(j.espera(j.w.t + 7200)); j.cierre();
}
PRUEBA(lejos_alunizador) {
    listo({EARTH, MOON}); Viaje j(ver_("luna_alunizador")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MOON, 100e3, true)); SI(j.corre(AP::Circularize, {}, 2 * 86400, "en orbita de la Luna")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 30)); j.cierre();
}
PRUEBA(lejos_suelta) { // llega a la Luna con la etapa del viaje todavia enganchada debajo de las patas: el piloto la suelta antes de bajar, y si el modulo solo no llega, frena con ella y la suelta arriba del lugar
    listo({MOON}); { Viaje j(ver_("luna_alunizador")); j.coloca(1, MOON, 100e3, 13, 30, 0, 1); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.toca < 2.5 && j.roturas == 0); if (Vessel* s = j.v()) { double x = 0; for (auto& t : s->rcs) x += t.on; SI(s->rest && x == 0); } INFO("lleno y solo: %s (toca a %.1f m/s)", j.msg.c_str(), j.toca); }
    for (double q : {1., .42}) { Viaje j(ver_("luna_alunizador")); Craft c = nave(j.f); c.layout(); int k = -1; for (size_t i = 0; i < c.parts.size(); i++) if (c.parts[i].def->type == PT::Decoupler && c.parts[i].stage > 0 && c.parts[i].parent >= 0 && c.parts[i].at.kind == AK::Stack && (k < 0 || c.parts[i].stage < c.parts[(size_t)k].stage)) k = (int)i;
        SI(k > 0); c.remove(k); c.layout(); int m = 99; for (auto& p : c.parts) if (p.stage > 0) m = minv(m, p.stage); for (auto& p : c.parts) if (p.stage > 0) p.stage -= m - 1; dvec3 r, x; orbita(MOON, j.w.t, 100e3, 13 * DEG, 30 * DEG, 0, r, x); Vessel* s = j.w.place(Vessel::fromCraft(c), MOON, r, x, fromTo(dvec3(0, 0, 1), normalize(x))); j.id = j.w.focus = s->id; s->stage = 0;
        for (auto& p : s->parts) if (p.is(PT::Tank)) { const double f = p.D > 2.5 ? .25 : q; p.ox *= f; p.fu *= f; } s->massProps(false); j.w.stage(*s); j.di("colocada"); const size_t n = s->parts.size(); const double m0 = s->mass; const bool ok = j.corre(AP::Land, {}, 2e5, "en el suelo"); SI(ok); s = j.v(); SI(s && s->parts.size() < n - 3); if (!ok || !s) continue;
        SI(j.espera(j.w.t + 30)); s = j.v(); SI(s && s->fl.pitch > 70 * DEG); SI(j.toca < 2.5); SI(j.roturas == 0); INFO("modulo al %.0f %% con la etapa del viaje, %.0f kg: %s (toca a %.1f m/s)", q * 100, m0, j.msg.c_str(), j.toca); }
}
PRUEBA(lejos_tripulada) { // ida, bajada, paseo (lo anota el juego cuando alguien camina), subida y vuelta a la Tierra
    listo({EARTH, MOON}); Viaje j(ver_("luna_tripulada")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MOON, 100e3, true)); SI(j.corre(AP::Circularize, {}, 2 * 86400, "en orbita de la Luna")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 7200)); for (auto& t : j.tr) { t.flag(MOON); t.walked(MOON, 45); }
    ApParams a; a.alt = 100e3; SI(j.etapa("sin la etapa de bajada", .5)); SI(j.corre(AP::Ascent, a, 6000, "de nuevo en orbita")); SI(j.viaje(EARTH, 50e3, false)); SI(j.hastaAstro(EARTH, 6 * 86400)); SI(j.reentra(50e3)); j.cierre();
}

PRUEBA(lejos_rover) { // baja con el auto colgado, lo suelta y sale a dar una vuelta
    listo({EARTH, MOON}); Viaje j(ver_("luna_rover")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MOON, 100e3, true)); SI(j.corre(AP::Circularize, {}, 2 * 86400, "en orbita de la Luna")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 30)); j.limpia = false; SI(j.etapa("auto suelto", 6)); SI(j.maneja(900)); j.cierre();
}
PRUEBA(lejos_base) { // baja los dos modulos con la gente adentro y pasa una noche entera de catorce dias
    listo({EARTH, MOON}); Viaje j(ver_("luna_base")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MOON, 100e3, true)); SI(j.corre(AP::Circularize, {}, 2 * 86400, "en orbita de la Luna")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 30)); SI(j.cumple()); SI(j.inverna(30)); j.cierre();
}
PRUEBA(lejos_marte_sonda) { // espera la fecha dando vueltas, viaja unos meses y frena sola al llegar
    listo({EARTH, MARS}); Viaje j(ver_("marte_sonda")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MARS, 250e3, true, "sin lanzador", 12, 500)); SI(j.corre(AP::Circularize, {}, 20 * 86400, "en orbita de Marte")); SI(j.espera(j.w.t + 7200)); j.cierre();
}

PRUEBA(lejos_marte_aterrizador) { // la etapa de viaje frena al llegar; despues baja sola la de arriba, con el paracaidas ya armado
    listo({EARTH, MARS}); Viaje j(ver_("marte_aterrizador")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MARS, 250e3, true, "sin lanzador", 12, 500)); SI(j.corre(AP::Circularize, {}, 20 * 86400, "en orbita de Marte")); SI(j.etapa("baja sola")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 30)); j.cierre();
}

PRUEBA(lejos_marte_isru) { // aterriza, abre todo con la tecla 1 y junta los 500 kg
    listo({EARTH, MARS}); Viaje j(ver_("marte_isru")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MARS, 250e3, true, "sin lanzador", 12, 500)); SI(j.corre(AP::Circularize, {}, 20 * 86400, "en orbita de Marte")); SI(j.etapa("baja sola")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 30)); SI(j.tecla(1, "trabajando")); j.paneles(true); SI(j.junta(90)); j.cierre();
}

PRUEBA(lejos_marte_tripulada) { // cuatro personas hasta el suelo de Marte; la bandera y el paseo los anota el juego cuando alguien baja a caminar
    listo({EARTH, MARS}); Viaje j(ver_("marte_tripulada")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MARS, 250e3, true, "sin lanzador", 12, 500)); SI(j.corre(AP::Circularize, {}, 20 * 86400, "en orbita de Marte")); SI(j.etapa("baja sola")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 30)); for (auto& t : j.tr) { t.flag(MARS); t.walked(MARS, 65); } SI(j.inverna(30)); SI(j.espera(j.w.t + 5)); j.cierre();
}
PRUEBA(lejos_marte_base) { // el vuelo entero; despues aparece al lado otra igual, como si fuera el segundo viaje, y entre las dos ya son una ciudad
    listo({EARTH, MARS}); Viaje j(ver_("marte_base")); j.despega(); SI(j.sube(200e3)); SI(j.ida(MARS, 250e3, true, "sin lanzador", 12, 500)); SI(j.corre(AP::Circularize, {}, 20 * 86400, "en orbita de Marte")); SI(j.etapa("baja sola")); SI(j.corre(AP::Land, {}, 2e5, "en el suelo")); SI(j.espera(j.w.t + 30)); Vessel* s = j.v(); SI(s && s->rest); CERCA(j.tr[0].val[0], 3, 0); SI(j.inverna(30));
    if ((s = j.v())) { auto o = std::make_unique<Vessel>(*s); o->id = 9999; const double R = length(o->pinP); o->pinP = normalize(o->pinP + normalize(dvec3(-o->pinP.y, o->pinP.x, 0)) * 300.) * R; j.w.vessels.push_back(std::move(o)); SI(j.espera(j.w.t + 30)); } j.cierre();
}

// Escribe los archivos (NAVES=1 todas, NAVES=id,id algunas) o revisa que los que hay sean los que arma el generador.
PRUEBA(lejos_venus_sonda) { // viaje directo al aire de Venus: suelta la etapa de viaje, frena con el escudo y baja casi una hora en el horno
    listo({EARTH, VENUS}); Viaje j(ver_("venus_sonda")); j.despega(); SI(j.sube(200e3)); SI(j.ida(VENUS, 85e3, false, "sin lanzador", 12, 500)); SI(j.corre(AP::Entry, {}, 4 * 86400, "en el suelo de Venus")); SI(j.espera(j.w.t + 600)); j.cierre();
}
// Lo que muestra el catalogo, medido en un ascenso de verdad: los mismos datos y redondeos que escribe flota.cpp.
static Json medido(const Ficha& f) {
    const CraftStats st = craftStats(nave(f)); Json m = Json::object(); m.set("masa", std::round(st.mass * 1e4) / 1e4); m.set("largo", std::round(st.len * 100) / 100); m.set("piezas", st.parts); m.set("costo", std::round(st.cost)); if (st.plan.dv() > 0) m.set("dv", std::round(st.plan.dv()));
    Viaje j(f); j.despega(); ApParams p; p.alt = f.r.alt; const bool ok = j.corre(AP::Ascent, p, 12000, "en orbita") && j.roturas == 0; SI(ok); if (!ok) return m; const Vessel& v = *j.v(); const Body& B = body(v.body); const Elements o = elements(B.mu, v.r, v.v); double kg = 0; for (auto& x : v.parts) if (x.is(PT::Tank)) kg += x.ox + x.fu;
    m.set("orbita", std::round((o.rp - B.radius) / 1000)); m.set("inc", std::round(std::acos(clampv(dot(normalize(cross(v.r, v.v)), normalize(bodyRot(v.body, j.w.t) * dvec3(0, 0, 1))), -1., 1.)) / DEG * 10) / 10); m.set("sobra", std::round(kg)); m.set("dvOrbita", std::round(burnPlan(v).dv())); m.set("subida", std::round(j.w.t - j.t0)); m.set("g", std::round(v.fl.gmax * 10) / 10); m.set("q", std::round(v.fl.qmax / 1000)); return m;
}
// Con NAVES=... escribe las naves; con INDICE=archivo mide y escribe ademas sus entradas del catalogo en ese archivo, sin tocar las de otros que ya esten ahi.
PRUEBA(lejos_archivos) {
    listo({EARTH}); const char *e = std::getenv("NAVES"), *in = std::getenv("INDICE"); const std::string dir = fs::data("naves/"), cuales = e ? strf(",%s,", e) : ""; std::string viejo; Json ant, ind = Json::array(), mias = Json::array(); if (in && fs::readText(in, viejo)) Json::parse(viejo, ant); int mal = 0;
    for (auto& f : flotaLejos()) {
        Craft c = nave(f); Json j = c.save(), rec = Json::object(); j.set("nombre_en", f.en); j.set("nota_en", f.nota_en); const std::string arch = dir + f.id + ".json"; if (f.r.alt > 0) { rec.set("ap", "ascenso"); rec.set("alt", f.r.alt); if (std::isfinite(f.r.inc)) rec.set("inc", f.r.inc); } if (*f.r.luego) rec.set("luego", f.r.luego); if (rec.size()) j.set("vuelo", rec);
        if (e && (cuales == ",1," || cuales.find(std::string(",") + f.id + ",") != std::string::npos)) { const std::string txt = j.dump(0); SI(fs::writeAtomic(arch, txt.data(), txt.size())); INFO("escrita %s", f.id); if (in) { Json k = Json::object(), n = Json::array(), d = Json::array(), tr = Json::array(); n.push(f.es); n.push(f.en); d.push(f.nota); d.push(f.nota_en); for (auto* t : f.trabajos) tr.push(t); k.set("id", f.id); k.set("name", n); k.set("desc", d); k.set("cat", f.cat); k.set("lugar", f.lugar); k.set("trabajos", tr); if (rec.size()) k.set("vuelo", rec); k.set("medido", medido(f)); mias.push(k); } }
        Json h = leerJson(arch); Craft d; std::string er; const bool carga = d.load(h, &er); if (!carga || h["piezas"].dump() != j["piezas"].dump() || h["nombre_en"].str() != f.en) { mal++; INFO("%s: el archivo no es el que arma el generador %s", f.id, er.c_str()); }
    }
    SI(mal == 0); if (!in || !mias.size()) return; auto esta = [](const Json& l, const std::string& id) -> const Json* { for (auto& k : l.arr()) if (k["id"].str() == id) return &k; return nullptr; };
    for (auto& k : ant.arr()) { const Json* m = esta(mias, k["id"].str()); ind.push(m ? *m : k); } for (auto& k : mias.arr()) if (!esta(ant, k["id"].str())) ind.push(k); const std::string txt = ind.dump(1); SI(fs::writeAtomic(in, txt.data(), txt.size())); INFO("%zu naves en %s", (size_t)ind.size(), in);
}

// El piloto de viaje: lleva naves de serie desde una orbita baja hasta la Luna y los planetas sin que nadie toque nada, con el mismo manejo del tiempo que la escena de vuelo.
#include "prueba.h"
#include "flota.h"
#include "game/viaje.cpp"   // vive en el motor, que las pruebas no enlazan: se compila aca
using namespace ig; using namespace ig::mapa;

namespace {
struct Paseo {
    World w; u32 id = 0; Autopilot ap; Voyage y; double hasta = NAN, t0 = 0; bool ver = std::getenv("VER") != nullptr; int roturas = 0, saltos = 0, cuadros = 0; std::string fin; bool bien = false; const char* nom;
    explicit Paseo(const char* n) : nom(n) { w.t = hora(); w.wx.wind = .15; }
    Vessel* v() { return w.find(id); }
    void di(const char* q) { if (!ver) return; Vessel* s = v(); if (!s) { printf("  %s: no hay nave\n", q); return; } const Body& B = body(s->body); const Elements o = elements(B.mu, s->r, s->v); printf("  [%8.3f d] %s | %s: alt %.0f km, %.0f x %.0f km, %.2f t, quedan %.0f m/s, etapa %d/%d, carga %.1f/%.1f\n", (w.t - t0) / 86400, q, B.name[0], s->fl.alt / 1e3, (o.rp - B.radius) / 1e3, (o.ra - B.radius) / 1e3, s->mass / 1e3, burnPlan(*s).dv(), s->stage, s->stages, s->charge, s->chargeMax); }
    bool mira() { for (auto& e : w.events) if (e.vessel == id && (e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Melt || e.type == Ev::Burst || e.type == Ev::Explode || e.type == Ev::StartFail)) roturas++; w.events.clear(); w.vessels.erase(std::remove_if(w.vessels.begin(), w.vessels.end(), [&](auto& o) { return o->debris && o->id != id; }), w.vessels.end()); cuadros++; return v() != nullptr; }
    static Craft arma(const char* n) { Craft c; std::string e; SI(c.load(leerJson(fs::data(std::string("naves/") + n + ".json")), &e)); return c; }
    // Sube con el piloto de ascenso, como en el juego.
    bool sube(double alt = 200e3) {
        LaunchSite s; int modo = 0; sitio("complejo", s, modo); id = w.launch(arma(nom), s, modo)->id; w.focus = id; t0 = w.t; ApParams p; p.alt = alt; ap.start(AP::Ascent, p, w, *v()); while (w.t - t0 < 12000 && !ap.done && !ap.failed) { Vessel* s2 = v(); const double k = clampv(ap.warpHint(w, *s2), 1., maxv(4., w.maxWarp(*s2))); ap.update(w, *s2, k / 30); w.warp = k; w.update(1 / 30.); if (!mira()) return false; } di("en orbita"); return ap.done;
    }
    // Planea y sale, como el boton del mapa; sigue hasta que el piloto termina.
    bool plan(BodyId a, double alt, bool freno, TripPlan& p) { Vessel* s = v(); TripReq q; q.b = s->body; q.t = w.t; q.r = s->r; q.v = s->v; q.orbit = true; q.to = a; TripMap m; if (!tripMap(q, m)) return false; int bi = -1, bj = -1; double b = 1e30; const double k = m.kind == TripKind::Moon || m.kind == TripKind::Home ? 60 : 9; for (int i = 0; i < m.n; i++) for (int j = 0; j < m.m; j++) { double c = m.cost(i, j, freno); if (!std::isfinite(c)) continue; c += k * (m.date(i) - w.t + m.tof(j) * .3) / 86400; if (c < b && m.date(i) > w.t + 60) { b = c; bi = i; bj = j; } } if (bi < 0 || !tripNear(q, m, bi, bj, alt, true, freno, p)) return false; if (ver) printf("  plan: %.0f m/s dentro de %.1f d, %.1f d de viaje, frenar %.0f m/s, pasa a %.0f km\n", length(p.mv.dv), (p.mv.t - w.t) / 86400, (p.tArr - p.mv.t) / 86400, p.dvArr, p.alt / 1e3); return true; }
    bool viaja(double tmax) {
        const double h = w.t; std::string u; while (y.on() && w.t - h < tmax) {
            Vessel* s = v(); double k = 1; const double mx = w.maxWarp(*s); static const double PASOS[] = {1, 2, 3, 4, 10, 50, 100, 1000, 1e4, 1e5, 1e6};
            if (std::isfinite(hasta)) { const double d = hasta - w.t; if (d <= 0) hasta = NAN; else { const Body& B = body(s->body); const Elements o = elements(B.mu, s->r, s->v); if (d > mx * 15 && w.railsOk(*s) && s->body != SUN && o.e < 1 && o.rp > B.radius + maxv(B.atmTop, 9000.) && o.ra < (s->body == EARTH ? 3.2e8 : B.soi * .9)) { w.jump(hasta); hasta = NAN; saltos++; if (!(s = v())) return false; } else for (double x : PASOS) if (x <= mx && x * .4 < d) k = x; } }
            if (ap.mode != AP::Off) k = maxv(1., minv(k, ap.warpHint(w, *s))); ap.update(w, *s, k / 30); const Voyage::Out o = y.step(w, *s, ap, hasta); if (o != Voyage::Out::None) { if (ver) di(y.msg[0].c_str()); if (o == Voyage::Out::Done || o == Voyage::Out::Fail) { bien = o == Voyage::Out::Done; fin = y.msg[0]; if (ver && !bien) { const NextStage n = nextStage(*s); printf("     sigue etapa %d: suelta %d, sola %d, viva %d, gastada %d, prende %d, masa %.0f, propelente %.1f\n", n.stage, n.drops, n.solo, n.alive, n.spent, n.ignites, n.mass, n.prop); for (size_t i = 0; i < s->parts.size(); i++) { auto& p = s->parts[i]; if (p.is(PT::Engine)) printf("     %s etapa %d activo %d muerto %d encendidos %d estado %d queda %.3f de %.0f\n", p.def->id.c_str(), p.stage, p.active, p.dead, p.ign, (int)p.es, s->propLeft((int)i, p.e.prop), s->propCap((int)i, p.e.prop)); else if (p.is(PT::Tank)) printf("     %s ox %.2f fu %.2f de %.0f\n", p.def->id.c_str(), p.ox, p.fu, p.ph.prop); } } } } if (ver && y.now[0] != u) { u = y.now[0]; printf("     (%.3f d) %s\n", (w.t - t0) / 86400, u.c_str()); } w.warp = k; w.update(1 / 30.); if (!mira()) return false; } return !y.on();
    }
    bool ida(BodyId a, double alt, bool freno, double dias) { TripPlan p; if (!plan(a, alt, freno, p)) { INFO("%s: sin plan", nom); return false; } ap.nodes = {p.mv}; y.leave(w, *v(), ap, hasta, a, p, alt, freno); const double t = w.t; const bool ok = viaja(dias * 86400) && bien; INFO("%s: %s (%.1f dias, %d cuadros, %d roturas)", nom, fin.c_str(), (w.t - t) / 86400, cuadros, roturas); return ok; }
    Elements orb() { return elements(body(v()->body).mu, v()->r, v()->v); }
};
}

PRUEBA(viaje_bajo) { // el retoque que acomoda el punto mas bajo, llegando y en orbitas largas
    Rng g(4); int n = 0; double er = 0, mx = 0; for (int i = 0; i < 400; i++) { const BodyId b = i % 3 == 0 ? MOON : i % 3 == 1 ? MARS : EARTH; const Body& B = body(b); const double D = B.soi * g.range(.3, .95), vi = b == EARTH ? 0 : g.range(300, 5000); const dvec3 u = g.dir(), c = normalize(cross(u, g.dir())); const double V = b == EARTH ? std::sqrt(2 * B.mu / D) * g.range(.4, .97) : std::sqrt(vi * vi + 2 * B.mu / D); const dvec3 r = u * D, v = normalize(u * -1. + c * (g.range(.5, 12) * B.radius / D)) * V; Maneuver m; const double al = g.range(30e3, 900e3); if (!planLow(b, 5, r, v, 600, al, m)) continue; dvec3 a, w; kepler(B.mu, r, v, 600, a, w); w += orbitAxes(a, w) * m.dv; er = maxv(er, std::fabs(elements(B.mu, a, w).rp - B.radius - al)); mx = maxv(mx, length(m.dv)); n++; }
    INFO("%d retoques: error %.2g m, el mas caro %.0f m/s", n, er, mx); SI(n > 380); SI(er < 1);
}
PRUEBA(viaje_luna) { listo({EARTH, MOON}); Paseo j("luna_orbita"); SI(j.sube()); SI(j.ida(MOON, 100e3, true, 45)); SI(j.roturas == 0); if (j.v()) { SI(j.v()->body == MOON); const Elements o = j.orb(); SI(o.e < .05); CERCA(o.rp - body(MOON).radius, 100e3, 25e3); } }
PRUEBA(viaje_luna_paso) { listo({EARTH, MOON}); Paseo j("luna_sobrevuelo"); SI(j.sube()); SI(j.ida(MOON, 100e3, false, 45)); SI(j.roturas == 0); if (j.v()) { SI(j.v()->body == MOON); CERCA(j.orb().rp - body(MOON).radius, 100e3, 12e3); } }
PRUEBA(viaje_marte) { listo({EARTH, MARS}); Paseo j("marte_sonda"); SI(j.sube()); SI(j.ida(MARS, 250e3, true, 1500)); SI(j.roturas == 0); if (j.v()) { SI(j.v()->body == MARS); const Elements o = j.orb(); SI(o.e < .1); CERCA(o.rp - body(MARS).radius, 250e3, 60e3); } }

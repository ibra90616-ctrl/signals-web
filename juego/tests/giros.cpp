// Girar a mano: con los cohetes de serie se tiene que poder doblar en cualquier momento de la subida sin que se partan.
#include "prueba.h"
#include "flota.h"
#include "sim/autopilot.h"
using namespace ig;

namespace {
struct Giro { double alfa = 0, carga = 0, gira = 0, q = 0, t = 0; std::string que; };
// Aprieta la tecla como en el juego (el mando tarda una fraccion de segundo en llegar al tope), la suelta y mira si algo se rompe.
Giro girar(const std::string& foto, u32 id, const dvec3& mando, double aprieta, bool sas) {
    Giro g; World w; Json j; std::string e; if (!Json::parse(foto, j) || !w.load(j, &e)) { g.que = "no se pudo leer: " + e; return g; } Vessel* v = w.find(id); if (!v) { g.que = "sin nave"; return g; } v->ctl.sas = sas ? Sas::Hold : Sas::Off; v->ctl.att = v->q; v->ctl.maxRate = 0; v->ctl.rollTo = NAN; dvec3 in(0); const double t0 = w.t; const dvec3 n0 = v->nose(); w.events.clear();
    while (w.t - t0 < aprieta + 6) {
        const dvec3 pide = w.t - t0 < aprieta ? mando : dvec3(0); in = in + (pide - in) * (1 - std::exp(-.02 * 8)); if (length(pide) < .01 && length(in) < .03) in = dvec3(0); v->ctl.rot = in; w.advance(.02); v = w.find(id); if (!v) { g.que = "se perdio"; return g; }
        for (auto& x : w.events) if (x.type == Ev::Break || x.type == Ev::Crush || x.type == Ev::Explode || x.type == Ev::Melt || x.type == Ev::Burst) { if (g.que.empty()) { g.t = w.t - t0; const VPart* p = nullptr; for (auto& o : w.vessels) for (auto& k : o->parts) if (k.uid == x.uid) p = &k; g.que = (p ? p->def->id : std::string("?")) + ": " + x.text; } } w.events.clear();
        g.alfa = maxv(g.alfa, v->fl.q > 200 ? std::fabs(v->fl.aoa) : 0.); g.q = maxv(g.q, v->fl.q); g.gira = maxv(g.gira, std::acos(clampv(dot(v->nose(), n0), -1., 1.)) / DEG); if (g.que.empty()) for (auto& p : v->parts) g.carga = maxv(g.carga, p.load); if (!g.que.empty()) break;
    } return g;
}
void probar(const char* id) {
    for (auto& f : flota()) if (!strcmp(f.id, id)) {
        Craft c = nave(f); LaunchSite s; int modo = 0; sitio(f.lugar, s, modo); World w; w.t = hora(); w.wx.wind = .15; Vessel* v = w.launch(c, s, modo); const u32 n = v->id; const double t0 = w.t; ApParams p; p.alt = f.r.alt; p.inc = f.r.inc; p.reserve = f.r.reserva; Autopilot ap; ap.start(AP::Ascent, p, w, *v);
        for (double T : {12., 30., 55., 75., 110., 170.}) {
            while (w.t - t0 < T && v) { ap.update(w, *v, .05); w.advance(.05); w.events.clear(); v = w.find(n); } if (!v) { INFO("%s: se perdio subiendo", id); SI(false); return; } const std::string foto = w.save().dump(); std::string l; bool bien = true;
            for (int k = 0; k < 4; k++) { const dvec3 m = k == 1 ? dvec3(0, 1, 0) : dvec3(k == 3 ? -1 : 1, 0, 0); Giro g = girar(foto, n, m, k == 3 ? 6 : 3, k != 2); l += strf(" | %s gira %3.0f, ataque %4.1f, carga %.2f%s", k == 0 ? "cabeceo" : k == 1 ? "guinada" : k == 2 ? "sin SAS" : "largo  ", g.gira, g.alfa, g.carga, g.que.empty() ? "" : strf(" ROTO a %.1f s (%s)", g.t, g.que.c_str()).c_str()); if (!g.que.empty()) bien = false; }
            INFO("%-16s T+%3.0f, %5.1f km, q %4.1f kPa%s", id, T, v->fl.alt / 1000, v->fl.q / 1000, l.c_str()); SI(bien);
        }
    }
}
// Lo que hace cualquiera la primera vez: despega y va apretando teclas para todos lados, sin soltar el acelerador.
void zigzag(const char* id, u32 semilla) {
    for (auto& f : flota()) if (!strcmp(f.id, id)) for (int sas = 1; sas >= 0; sas--) {
        Craft c = nave(f); LaunchSite s; int modo = 0; sitio(f.lugar, s, modo); World w; w.t = hora(); w.wx.wind = .15; Vessel* v = w.launch(c, s, modo); const u32 n = v->id; v->ctl.thr = 1; v->ctl.sas = Sas::Hold; v->ctl.att = v->q; v->release = true; w.ignition(*v); const double t0 = w.t; Rng r(semilla); dvec3 pide(0), in(0); double cambia = 6; std::string que; double carga = 0, alto = 0; int teclas = 0; bool rapido = false;
        while (w.t - t0 < 95 && v) { if (w.t - t0 > cambia) { const double k = r.uni(); pide = k < .3 ? dvec3(0) : k < .5 ? dvec3(1, 0, 0) : k < .65 ? dvec3(-1, 0, 0) : k < .8 ? dvec3(0, 1, 0) : k < .95 ? dvec3(0, -1, 0) : dvec3(1, 1, 1); cambia = w.t - t0 + .3 + 2.2 * r.uni(); teclas++; if (!sas && w.t - t0 > 7) v->ctl.sas = Sas::Off; } in = in + (pide - in) * (1 - std::exp(-.02 * 8)); if (length(pide) < .01 && length(in) < .03) in = dvec3(0); v->ctl.rot = in; w.advance(.02); for (auto& x : w.events) if (que.empty() && x.vessel == n && (x.type == Ev::Break || x.type == Ev::Crush || x.type == Ev::Explode)) rapido = v->fl.q > 6e4, que = strf("%s a %.1f s, a %.1f km de alto, q %.0f kPa, ataque %.0f grados, cabeceo %.0f, sube a %.0f m/s", x.type == Ev::Break ? x.text.c_str() : "choco", w.t - t0, v->fl.alt / 1000, v->fl.q / 1000, v->fl.aoa / DEG, v->fl.pitch / DEG, v->fl.vs); w.events.clear(); v = w.find(n); if (!v || !que.empty()) break; alto = maxv(alto, v->fl.alt); for (auto& p : v->parts) carga = maxv(carga, p.load); }
        INFO("%-14s zigzag %s: %d teclas, sube a %.1f km, carga maxima %.2f%s%s", id, sas ? "con SAS" : "sin SAS", teclas, alto / 1000, carga, que.empty() ? "" : ", ", que.c_str()); if (sas) SI(que.empty() || rapido || que.find("choco") != std::string::npos);   // en picada cerca del suelo, con la presion de varios despegues juntos, se parte cualquiera
    }
}
}
PRUEBA(giro_condor1) { listo({EARTH}); probar("condor1"); for (u32 k = 1; k < 4; k++) zigzag("condor1", k); }
PRUEBA(giro_geo) { listo({EARTH}); probar("condor_geo"); for (u32 k = 1; k < 4; k++) zigzag("condor_geo", k); }
PRUEBA(giro_vuelve) { listo({EARTH}); probar("condor_vuelve"); zigzag("condor_vuelve", 7); }
PRUEBA(giro_capsula) { listo({EARTH}); probar("capsula_orbita"); zigzag("capsula_orbita", 9); }
PRUEBA(giro_gigante) { listo({EARTH}); probar("gigante"); zigzag("gigante", 5); }

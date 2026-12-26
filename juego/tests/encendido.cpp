// Prender un motor despues de mucho rato en el espacio: sin gravedad el propelente flota, la bateria se gasta y con el tiempo acelerado no arranca nada. Nada de eso puede dejar a la nave sin motor.
#include "prueba.h"
#include "naves.h"
#include "sim/llegada.h"
#include "sim/stats.h"
using namespace ig;

static Craft serie(const std::string& n) { std::string t; Json j; Craft c; if (fs::readText(fs::data("naves/" + n + ".json"), t) && Json::parse(t, j)) c.load(j); c.layout(); return c; }
static std::vector<std::string> todas() { std::vector<std::string> o; std::string t; Json j; if (fs::readText(fs::data("naves/indice.json"), t) && Json::parse(t, j)) for (auto& k : (j.isArr() ? j : j["naves"]).arr()) o.push_back(k["id"].str().empty() ? k["archivo"].str() : k["id"].str()); return o; }
static bool activo(const Vessel& v) { for (auto& p : v.parts) if (p.is(PT::Engine) && p.active && !p.dead) return true; return false; }
static double encendidos(const Vessel& v) { double s = 0; for (auto& p : v.parts) if (p.is(PT::Engine) && !p.dead) s += minv(p.ign, 1000.); return s; }
static double potencia(const Vessel& v) { double f = 0, t = 0; for (auto& p : v.parts) if (p.is(PT::Engine) && p.active) f += p.thrust, t += p.e.F * p.cfg.thr; return t > 0 ? f / t : 0; }
struct Intento { bool prendio = false; double tarda = -1, gira = 0; std::string por; int fallos = 0; };
// Lo que hace el jugador: acelerador a fondo (el juego vuelve a preparar los motores que se puedan) y, si no queda ninguno, la etapa que sigue.
static Intento prende(World& w, u32 id, double espera = 14) {
    Intento r; Vessel* v = w.find(id); const double t0 = w.t; const dvec3 n0 = v->nose(); v->ctl.thr = 1; int toca = 0; w.events.clear(); Falta f; v->rearma(v->fl.press, w.limita, f);
    while (w.t - t0 < espera) {
        if (!activo(*v) && toca < 3 && v->stage < v->stages) { w.stage(*v); toca++; v = w.find(id); if (!v) break; v->ctl.thr = 1; } w.update(.02); v = w.find(id); if (!v) break; for (auto& e : w.events) if (e.type == Ev::StartFail && e.vessel == id) r.por = e.text, r.fallos++; w.events.clear();
        if (v->curThrust <= 0) r.gira = maxv(r.gira, std::acos(clampv(dot(n0, v->nose()), -1., 1.)) / DEG); if (potencia(*v) > .7) { r.prendio = true; r.tarda = w.t - t0; break; } }
    return r;
}
static void apaga(World& w, u32 id) { Vessel* v = w.find(id); v->ctl.thr = 0; for (int i = 0; i < 100; i++) w.update(.05); }
static Vessel* enOrbita(World& w, Vessel&& s, double alt = 4e5) { const double R = body(EARTH).radius + alt; Vessel* v = w.place(std::move(s), EARTH, {R, 0, 0}, {0, std::sqrt(body(EARTH).mu / R), 0}, dquat::axisAngle({1, 0, 0}, -PI / 2)); w.focus = v->id; v->ctl.sas = Sas::Hold; v->ctl.att = v->q; return v; }
static bool sirve(const Vessel& s) { if (!s.controllable() || s.ws.nozzle >= 0) return false; for (size_t i = 0; i < s.parts.size(); i++) if (const VPart& p = s.parts[i]; p.is(PT::Engine) && !p.dead && p.ign > 0 && p.e.F > 100 && s.propLeft((int)i, p.e.prop) > 1) return true; return false; }

// Todas las naves de serie, como llegan a la orbita: a la deriva un rato corto, un dia acelerado y un mes de un salto. Siempre tiene que volver a prender, y sin malgastar encendidos.
PRUEBA(encendido_espacio) {
    listo(); int n = 0, mal = 0; double peor = 0, giro = 0; std::string cual; for (auto& id : todas()) {
        Craft c = serie(id); if (c.parts.empty()) continue; Vessel s = comoLlega(c, 9360, false); if (!sirve(s)) continue; n++; World w; w.wx.wind = 0; w.limita = false; const u32 k = enOrbita(w, std::move(s))->id; bool bien = true; std::string que;
        for (int caso = 0; caso < 3 && bien; caso++) {
            if (caso == 0) for (int i = 0; i < 250; i++) w.update(.05); else if (caso == 1) for (int i = 0; i < 700; i++) { w.warp = 1000; w.update(.1); } else w.jump(w.t + 30 * 86400.); Vessel* v = w.find(k); if (!v) { que = "se perdio"; bien = false; break; }
            const double bat = v->chargeMax > 0 ? v->charge / v->chargeMax : 1; w.warp = 1; if (caso && !sirve(*v)) break; /* ya quemo lo poco que le quedaba */ Intento r = prende(w, k); bien = r.prendio && !r.fallos; que = strf("%s: %s %.1f s, %s, giro %.1f°, bateria %.0f %%", caso == 0 ? "12 s" : caso == 1 ? "un dia" : "un mes", r.prendio ? "prende en" : "NO PRENDE", r.tarda, r.por.c_str(), r.gira, bat * 100); if (getenv("VER")) INFO("%-22s %s", id.c_str(), que.c_str());
            if (r.tarda > peor) peor = r.tarda, cual = id; giro = maxv(giro, r.gira); if (w.find(k)) apaga(w, k); else break; }
        if (!bien) { mal++; INFO("%s: %s", id.c_str(), que.c_str()); } SI(bien);
    }
    INFO("%d naves, %d no prenden; la que mas tarda, %.1f s (%s); al asentar giran hasta %.1f grados", n, mal, peor, cual.c_str(), giro); SI(n > 50); SI(peor < 12); SI(giro < 12);
}

// Una nave con motor de un solo encendido y otra de varios, prendidas y apagadas muchas veces.
PRUEBA(encendido_muchas_veces) {
    listo(); for (int limita = 0; limita < 2; limita++) for (const char* id : {"luna_tripulada", "real_once", "inv_cincoesquinas"}) {
        Craft c = serie(id); if (c.parts.empty()) { SI(false); continue; } Vessel s = comoLlega(c, 9360, false); World w; w.wx.wind = 0; w.limita = limita; Vessel* v = enOrbita(w, std::move(s)); const u32 k = v->id; int ok = 0; double antes = 0, gasto = 0;
        for (int i = 0; i < 12; i++) { for (int j = 0; j < 160; j++) w.update(.05); v = w.find(k); antes = encendidos(*v); Intento r = prende(w, k, 9); v = w.find(k); if (!v) break; int on = 0; for (auto& p : v->parts) if (p.is(PT::Engine) && p.active && p.thrust > 0) on++; if (r.prendio) { ok++; gasto = maxv(gasto, antes - encendidos(*v) - on); } if (ok < 2 && !r.prendio) INFO("%s: %s", id, r.por.c_str()); apaga(w, k); if (!w.find(k)) break; }
        INFO("%-18s %s: prendio %d de 12 veces, encendidos perdidos %.0f", id, limita ? "contados" : "libres  ", ok, gasto); SI(gasto <= 0); if (!limita) SI(ok == 12); else SI(ok >= 1);
    }
}

// Con el tiempo acelerado, dar acelerador lo vuelve normal y enciende. Y las partidas guardadas con la nave ya trabada (motor desactivado, sin encendidos y sin bateria) se recuperan.
PRUEBA(encendido_tiempo_y_partidas) {
    listo(); for (const char* id : {"luna_tripulada", "marte_sonda", "real_once"}) {
        Craft c = serie(id); if (c.parts.empty()) { SI(false); continue; } World w; w.limita = false; Vessel* v = enOrbita(w, comoLlega(c, 9360, false)); const u32 k = v->id; for (int i = 0; i < 40; i++) { w.warp = 1000; w.update(.1); } SI(w.warp > 900); v = w.find(k); v->ctl.thr = 1; Falta f; v->rearma(0, false, f); if (!activo(*v)) { w.stage(*v); v = w.find(k); v->ctl.thr = 1; } bool ok = false; for (int i = 0; i < 700 && !ok; i++) { w.update(.02); v = w.find(k); if (!v) break; ok = potencia(*v) > .7; } SI(ok); SI(w.warp <= 4);
        if (!v) continue; apaga(w, k); v = w.find(k); v->charge = 0; for (auto& p : v->parts) if (p.is(PT::Engine)) p.active = false, p.ign = 0; SI(v->controllable()); w.jump(w.t + 5 * 86400.); v = w.find(k); if (!v) { SI(false); continue; } Intento r = prende(w, k); INFO("%s: trabada en una partida vieja, %s en %.1f s %s", id, r.prendio ? "prende" : "NO PRENDE", r.tarda, r.por.c_str()); if (std::string(id) != "real_once") SI(r.prendio);   // la de bombas electricas sin nada de carga no puede
    }
}

// Lo que se le dice al jugador cuando de verdad no hay motor para encender.
PRUEBA(encendido_motivos) {
    listo(); Craft c = serie("luna_tripulada"); World w; Vessel* v = enOrbita(w, comoLlega(c, 9360, false)); Falta f; for (auto& p : v->parts) p.active = false; SI(v->rearma(0, true, f) > 0 && f == Falta::Nada); SI(v->rearma(0, true, f) == 0 && f == Falta::Nada); /* ya hay uno listo */
    for (auto& p : v->parts) if (p.is(PT::Engine)) p.active = false, p.ign = 0; const int st = v->stage; v->stage = v->stages; SI(v->rearma(0, true, f) == 0 && f == Falta::Encendidos); SI(v->rearma(0, false, f) > 0); for (auto& p : v->parts) p.active = false, p.ox = p.fu = 0; SI(v->rearma(0, false, f) == 0 && f == Falta::Propelente); v->stage = 0; SI(v->rearma(0, false, f) == 0 && f == Falta::Etapa); v->stage = v->stages; for (auto& p : v->parts) if (p.is(PT::Engine)) p.dead = true; SI(v->rearma(0, false, f) == 0 && f == Falta::Roto); v->stage = st;
}

// La computadora se guarda una reserva: sin paneles la carga baja hasta ahi y no mas, pase el tiempo que pase; la planta de combustible y las ruedas no la usan gratis.
PRUEBA(encendido_reserva) {
    listo(); Craft c; const int a = c.add("nucleo_sonda", -1, {}, 1.2, 1); (void)a; c.layout(); World w; Vessel* v = enOrbita(w, Vessel::fromCraft(c)); const u32 k = v->id; const double q0 = v->charge; SI(q0 > 0); for (int i = 0; i < 1000; i++) { w.warp = 1000; w.update(.1); } v = w.find(k); const double q1 = v->charge / v->chargeMax; for (int d = 0; d < 20; d++) w.jump(w.t + 20 * 86400.); v = w.find(k); const double q2 = v->charge / v->chargeMax; INFO("carga: %.0f %% al salir, %.1f %% al dia, %.1f %% al año", 100., q1 * 100, q2 * 100); SI(q1 < .9); CERCA(q2, .1, 1e-6); SI(v->controllable());
}

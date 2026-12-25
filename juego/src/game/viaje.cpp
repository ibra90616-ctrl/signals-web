// Ignis — piloto de viaje. Etapas: salida, viaje (con dos o tres retoques), caida hacia el astro (acomoda la altura del paso) y freno para quedar en orbita.
#include "game/viaje.h"

namespace ig {
using namespace mapa;
static constexpr double DIA = 86400;

static const char* const AL[][2] = {{"al Sol", "to the Sun"}, {"a la Tierra", "to Earth"}, {"a la Luna", "to the Moon"}, {"a Marte", "to Mars"}, {"a Mercurio", "to Mercury"}, {"a Venus", "to Venus"}};
static const char* const DE[][2] = {{"del Sol", "the Sun's"}, {"de la Tierra", "Earth's"}, {"de la Luna", "the Moon's"}, {"de Marte", "Mars's"}, {"de Mercurio", "Mercury's"}, {"de Venus", "Venus's"}};
static std::string km(double m) { const long long k = std::llround(m / 1e3); return std::llabs(k) < 10000 ? strf("%lld km", k) : strf("%lld %03lld km", k / 1000, std::llabs(k) % 1000); }
static double topAir(BodyId b) { return maxv(body(b).atmTop, 9e3); }

bool planLow(BodyId b, double t, const dvec3& r, const dvec3& v, double lead, double alt, Maneuver& m) {
    const Body& B = body(b); dvec3 a, w; if (!kepler(B.mu, r, v, lead, a, w)) return false; const dvec3 u = normalize(w), h = normalize(cross(a, w)), e = cross(h, u); const double q = dot(cross(a, e), h), L = dot(cross(a, w), h), rp = B.radius + alt; if (std::fabs(q) < 1 || length2(h) < .5) return false;
    // empuje de costado a la velocidad: cambia el giro alrededor del astro casi sin cambiar la energia. s: hacia donde sube el punto bajo; k0: donde la nave iria derecho al centro
    const double s = q > 0 ? 1 : -1, k0 = -L / std::fabs(q); auto low = [&](double k) { return elements(B.mu, a, w + e * (s * k)).rp; }; double lo = k0 * .9999999, hi = 1; for (int i = 0; i < 40 && low(hi) < rp; i++) hi = hi * 1.6 + 1; if (low(hi) < rp || low(lo) > rp) return false;
    for (int i = 0; i < 70; i++) { const double x = (lo + hi) / 2; (low(x) < rp ? lo : hi) = x; } m.t = t + lead; m.dv = tmul(orbitAxes(a, w), e * (s * (lo + hi) / 2)); return std::isfinite(length2(m.dv));
}
// Hora en la que la nave entra en la zona de gravedad de 'to' (que gira alrededor del mismo astro que la nave) si sigue asi; tb: hora del paso mas cercano.
static double enters(const World& w, const Vessel& v, BodyId to, double tb) {
    const double mu = body(v.body).mu, S = body(to).soi; auto D = [&](double t) { dvec3 a, b, p, q; kepler(mu, v.r, v.v, t - w.t, a, b); bodyRel(to, t, p, q); return length(a - p); }; double x = tb, h = (tb - w.t) / 500; if (h <= 0 || !(D(tb) < S)) return NAN; while (x > w.t && D(x) < S) x -= h; if (x <= w.t) return w.t; double y = x + h; for (int i = 0; i < 40; i++) { const double m = (x + y) / 2; (D(m) < S ? y : x) = m; } return y;
}

const char* Voyage::name(bool en) const { return AL[to][en ? 1 : 0]; }
Voyage::Out Voyage::say(Out o, const std::string& es, const std::string& en) { msg[0] = es; msg[1] = en; return o; }
void Voyage::until(World& w, double& warpTo, double t) { next = t; warpTo = t > w.t + 5 ? t : NAN; }
void Voyage::stop(Vessel& v, Autopilot& ap, double& warpTo) { if (!on()) return; ph = Ph::Off; next = warpTo = NAN; if (v.id == ship && ap.mode == AP::Node) ap.stop(v); now[0].clear(); now[1].clear(); }
Voyage::Out Voyage::fail(Vessel& v, Autopilot& ap, double& warpTo, const std::string& es, const std::string& en) { stop(v, ap, warpTo); return say(Out::Fail, es, en); }
Voyage::Out Voyage::burn(World& w, Vessel& v, Autopilot& ap, double& warpTo, const Maneuver& m, Ph p, const std::string& es, const std::string& en) {
    back_ = ph; ph = p; ap.nodes = {m}; ApParams q; ap.start(AP::Node, q, w, v); const double tb = burnTime(burnPlan(v), length(m.dv)); until(w, warpTo, m.t - (std::isfinite(tb) ? tb / 2 : 0) - 75); now[0] = es; now[1] = en; return say(Out::Info, es, en);
}
void Voyage::leave(World& w, Vessel& v, Autopilot& ap, double& warpTo, BodyId b, const TripPlan& p, double al, bool br) {
    *this = Voyage(); ship = v.id; to = b; tArr = p.tArr; alt = al; brake = br; ph = Ph::Leave; ApParams q; ap.start(AP::Node, q, w, v); const double t = ap.nodes.empty() ? w.t : ap.nodes.front().t; t0 = ap.nodes.empty() ? w.t : ap.nodes.back().t; until(w, warpTo, t - 120); now[0] = strf("Viaje %s: espera la hora de salir", AL[to][0]); now[1] = strf("Trip %s: waiting for the departure time", AL[to][1]);
}
void Voyage::follow(World& w, Vessel& v, double& warpTo, BodyId b, double ta, double al, bool br) { *this = Voyage(); ship = v.id; to = b; tArr = ta; alt = al; brake = br; ph = Ph::Coast; t0 = wait_ = w.t; warpTo = NAN; }

Voyage::Out Voyage::step(World& w, Vessel& v, Autopilot& ap, double& warpTo) {
    if (!on()) return Out::None; if (v.id != ship) { away_ = true; return Out::None; } const bool vuelve = away_; away_ = false; if (v.fl.ground || v.rest || v.held) return fail(v, ap, warpTo, "La nave está en el suelo: el viaje termina acá.", "The ship is on the ground: the trip ends here.");
    if (ph == Ph::Leave || ph == Ph::Fix || ph == Ph::Brake) { // hay una maniobra en marcha
        if (ap.mode == AP::Node) { if (ph == Ph::Leave && w.t > next) { now[0] = "Quema de salida"; now[1] = "Departure burn"; } return Out::None; } if (ap.failed) { const std::string a = ap.msg[0], b = ap.msg[1]; ap.failed = false; if (ph != Ph::Fix) return fail(v, ap, warpTo, "El viaje se detuvo. " + a, "The trip stopped. " + b); ap.nodes.clear(); ap.done = true; } /* un retoque a medias no arruina el viaje: el que sigue lo termina, o al llegar se ve si alcanza */ if (!ap.done && !vuelve) { ph = Ph::Off; next = NAN; return say(Out::Info, "Viaje automático apagado", "Automatic trip turned off"); } ap.done = false; warpTo = next = NAN;
        if (ph == Ph::Brake) return arrived(w, v, ap, warpTo); if (ph == Ph::Leave) { ph = Ph::Coast; const Elements o = elements(body(v.body).mu, v.r, v.v); if (v.body != body(to).parent && o.e < 1 && o.ra < body(v.body).soi) return fail(v, ap, warpTo, "La salida quedó corta: la nave no llega a escapar.", "The departure burn fell short: the ship does not escape."); coast(w, v, ap, warpTo); return say(Out::Info, strf("En viaje %s. Llega en %s", AL[to][0], durStr(tArr - w.t).c_str()), strf("On the way %s. Arrives in %s", AL[to][1], durStr(tArr - w.t).c_str())); }
        ph = back_; wait_ = NAN;
    }
    if (ap.mode != AP::Off) { ph = Ph::Off; next = NAN; return say(Out::Info, "Viaje automático apagado: hay otro piloto en marcha", "Automatic trip turned off: another autopilot is running"); }
    if (!v.controllable()) return fail(v, ap, warpTo, "La nave se quedó sin mando: el viaje se detuvo.", "The ship lost its controls: the trip stopped.");
    return ph == Ph::Fall || v.body == to ? fall(w, v, ap, warpTo) : coast(w, v, ap, warpTo);
}

// ---------- En camino ----------
Voyage::Out Voyage::coast(World& w, Vessel& v, Autopilot& ap, double& warpTo) {
    if (v.body == to) return Out::None; v.ctl.panels = true; if (std::isfinite(wait_) && w.t < wait_ - .5) return Out::None;
    if (v.body != body(to).parent) { // todavia en la zona de gravedad de la que sale (o de una que cruza de paso)
        const Body& B = body(v.body); const double x = timeToRadius(B.mu, v.r, v.v, B.soi * 1.0005, true); if (!std::isfinite(x)) return fail(v, ap, warpTo, "Desde acá la nave no escapa: el viaje se detuvo.", "The ship does not escape from here: the trip stopped."); wait_ = w.t + maxv(x, 30.); until(w, warpTo, wait_); now[0] = strf("Sale de la zona de gravedad %s", DE[v.body][0]); now[1] = strf("Leaving %s gravity", DE[v.body][1]); return Out::None;
    }
    const bool luna = to == MOON; const double T = tArr - w.t;
    if (!sched_) { sched_ = true; cor_.clear(); if (luna) { cor_.push_back(w.t + clampv(.12 * T, 1800., 43200.)); if (T > 60 * 3600) cor_.push_back(tArr - 32 * 3600); } else { cor_.push_back(w.t + minv(2 * DIA, .08 * T)); if (T > 60 * DIA) cor_.push_back(w.t + .5 * T); if (T > 25 * DIA) cor_.push_back(tArr - (to == MERCURY ? 5 : 10) * DIA); } }
    if (T < 600) return fail(v, ap, warpTo, strf("La nave ya no pasa cerca %s. Planeá el viaje de nuevo desde el mapa.", DE[to][0]), strf("The ship no longer passes near %s. Plan the trip again from the map.", body(to).name[1]));
    if (!cor_.empty()) {
        const bool ult = cor_.size() == 1; if (w.t < cor_[0] - .5) { wait_ = cor_[0]; until(w, warpTo, wait_); now[0] = strf("En viaje %s. Sigue: retoque de rumbo", AL[to][0]); now[1] = strf("On the way %s. Next: course correction", AL[to][1]); return Out::None; }
        cor_.erase(cor_.begin()); TripReq q; q.b = v.body; q.t = w.t; q.r = v.r; q.v = v.v; q.orbit = true; q.to = to; TripPlan p; const double lim = ult ? maxv(400., .4 * burnPlan(v).dv()) : luna ? 200 : 400;
        if (tripTrim(q, w.t + 600, tArr, alt, p) && length(p.mv.dv) < lim) { tArr = p.tArr; if (length(p.mv.dv) > (ult ? .04 : .25)) { nFix_++; return burn(w, v, ap, warpTo, p.mv, Ph::Fix, strf("Retoque de rumbo: %.1f m/s", length(p.mv.dv)), strf("Course correction: %.1f m/s", length(p.mv.dv))); } } else if (ult) return fail(v, ap, warpTo, "No encontré cómo corregir el rumbo desde acá. Planeá el viaje de nuevo desde el mapa.", "Couldn't find a way to correct the course from here. Plan the trip again from the map."); return coast(w, v, ap, warpTo);
    }
    double te = enters(w, v, to, tArr); if (!std::isfinite(te)) { if (nLow_++ < 2) { cor_.push_back(w.t); return coast(w, v, ap, warpTo); } return fail(v, ap, warpTo, strf("La nave no llega a la zona de gravedad %s. Planeá el viaje de nuevo desde el mapa.", DE[to][0]), strf("The ship does not reach %s gravity. Plan the trip again from the map.", DE[to][1])); }
    wait_ = te + 900; until(w, warpTo, te); now[0] = strf("En viaje %s. Ya con el rumbo justo", AL[to][0]); now[1] = strf("On the way %s. Right on course", AL[to][1]); return Out::None;
}

// ---------- Llegada ----------
Voyage::Out Voyage::fall(World& w, Vessel& v, Autopilot& ap, double& warpTo) {
    if (v.body != to) { ph = Ph::Coast; wait_ = NAN; return Out::None; } if (ph != Ph::Fall) { ph = Ph::Fall; wait_ = NAN; nLow_ = 0; } if (std::isfinite(wait_) && w.t < wait_ - .5) return Out::None;
    const Body& B = body(to); const Elements o = elements(B.mu, v.r, v.v); const double left = timeToPeri(B.mu, o), low = o.rp - B.radius, err = std::fabs(low - alt); const bool air = alt < B.atmTop, ida = dot(v.r, v.v) < 0 || o.e < 1; if (!ida || !std::isfinite(left)) return fail(v, ap, warpTo, strf("La nave ya pasó de largo %s.", DE[to][0]), strf("The ship already flew past %s.", body(to).name[1])); tArr = w.t + left;
    if (err > (air ? 1500. : maxv(4e3, .08 * alt)) && left > 1500 && nLow_ < 7) { nLow_++; Maneuver m; if (planLow(to, w.t, v.r, v.v, left > 2400 ? 600 : 240, alt, m) && length(m.dv) < maxv(60., .45 * burnPlan(v).dv())) { if (length(m.dv) > .015) { nFix_++; return burn(w, v, ap, warpTo, m, Ph::Fix, strf("Acomoda la altura del paso: %.1f m/s", length(m.dv)), strf("Adjusting the pass altitude: %.1f m/s", length(m.dv))); } } else if (low < topAir(to) && !air) return fail(v, ap, warpTo, strf("Va a chocar y no alcanza el propelente para levantar el paso: el punto más bajo queda a %s.", km(low).c_str()), strf("It is going to crash and there is not enough propellant to raise the pass: the lowest point is at %s.", km(low).c_str())); }
    if (air || !brake) { // al aire o de paso: los ultimos repasos se hacen mas cerca, donde un centimetro por segundo ya casi no mueve la punteria
        const double fin = air ? 5 * 3600 : 3 * 3600; if (left > fin * 1.5) { wait_ = w.t + maxv(1800., (left - fin) * .6); until(w, warpTo, wait_); now[0] = air ? strf("Cae hacia el aire %s: punto bajo en %s", DE[to][0], km(low).c_str()) : strf("Cae hacia el paso: %s de altura", km(low).c_str()); now[1] = air ? strf("Falling toward %s air: lowest point at %s", DE[to][1], km(low).c_str()) : strf("Falling toward the pass: %s altitude", km(low).c_str()); return Out::None; }
        const double ta = air ? timeToRadius(B.mu, v.r, v.v, B.radius + B.atmTop, false) : left; stop(v, ap, warpTo); warpTo = w.t + ta - (air ? 900 : 1200); if (warpTo < w.t + 5) warpTo = NAN; return air ? say(Out::Done, strf("Viaje terminado: entra al aire %s en %s. Soltá lo que no tenga escudo y prendé la reentrada.", DE[to][0], durStr(ta).c_str()), strf("Trip complete: it enters %s atmosphere in %s. Drop whatever has no heat shield and start the reentry pilot.", DE[to][1], durStr(ta).c_str())) : say(Out::Done, strf("Viaje terminado: pasa a %s de altura en %s.", km(low).c_str(), durStr(ta).c_str()), strf("Trip complete: it passes at %s altitude in %s.", km(low).c_str(), durStr(ta).c_str()));
    }
    // freno en el punto mas bajo: redondea si alcanza; si no, deja la orbita mas corta que se pueda
    Maneuver m = planCircularize(to, w.t, v.r, v.v, false); const double have = burnPlan(v).dv() * .97, need = length(m.dv), vp = std::sqrt(2 * (o.energy + B.mu / o.rp)); bool todo = true; if (have < need) { const double vt = vp - have, en = vt * vt / 2 - B.mu / o.rp, ra = -B.mu / en - o.rp; if (en >= 0 || ra > B.soi * .55) return fail(v, ap, warpTo, strf("No alcanza el propelente para frenar: hacen falta %.0f m/s y quedan %.0f. La nave pasa de largo.", need, have), strf("Not enough propellant to brake: it takes %.0f m/s and %.0f are left. The ship will fly past.", need, have)); m.dv = m.dv * (have / need); todo = false; nRound_ = 9; }
    return burn(w, v, ap, warpTo, m, Ph::Brake, todo ? strf("Freno para quedar en órbita: %.0f m/s", length(m.dv)) : strf("Freno con lo que queda: %.0f m/s, para una órbita alargada", length(m.dv)), todo ? strf("Braking into orbit: %.0f m/s", length(m.dv)) : strf("Braking with what is left: %.0f m/s, into a stretched orbit", length(m.dv)));
}
Voyage::Out Voyage::arrived(World& w, Vessel& v, Autopilot& ap, double& warpTo) {
    const Body& B = body(v.body); const Elements o = elements(B.mu, v.r, v.v); const double lo = o.rp - B.radius, hi = o.ra - B.radius; if (o.e >= 1 || hi > B.soi * .95) return fail(v, ap, warpTo, "El freno quedó corto: la nave sigue de largo.", "The braking burn fell short: the ship flies past.");
    if (nRound_ < 2 && (o.e > .03 || lo < topAir(v.body))) { nRound_++; const bool arriba = lo < alt * .8 || lo < topAir(v.body) * 1.1; const Maneuver m = planCircularize(v.body, w.t, v.r, v.v, arriba); if (length(m.dv) < burnPlan(v).dv() * .97 && length(m.dv) > .5) return burn(w, v, ap, warpTo, m, Ph::Brake, strf("Redondea la órbita: %.0f m/s", length(m.dv)), strf("Rounding the orbit: %.0f m/s", length(m.dv))); }
    stop(v, ap, warpTo); return say(Out::Done, strf("Viaje terminado: en órbita %s, a %s x %s.", DE[v.body][0], km(lo).c_str(), km(hi).c_str()), strf("Trip complete: in %s orbit, %s x %s.", DE[v.body][1], km(lo).c_str(), km(hi).c_str()));
}

} // namespace ig

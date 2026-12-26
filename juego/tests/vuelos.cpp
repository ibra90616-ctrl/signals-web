// Vuelos completos comparados con valores reales: del cohete de agua al superpesado, reposo, roturas, calor, paracaidas y descensos en otros mundos.
#include "prueba.h"
#include "naves.h"
#include "sim/autopilot.h"
using namespace ig;

struct Res { double alt = 0, tAp = 0, tFin = 0, vCaida = 0, vmax = 0, gmax = 0, qmax = 0, deriva = 0; std::string fin; bool sano = true; };
// Vuela hasta que queda quieto en el suelo, se destruye o se acaba el tiempo.
static Res volar(World& w, u32 id, double tmax) {
    Res r; Vessel* v = w.find(id); double t0 = w.t, a0 = v->fl.agl; dvec3 p0 = rotInv(bodyRot(v->body, w.t), v->r);
    while (w.t - t0 < tmax) { w.advance(.05); v = w.find(id); r.sano = r.sano && sano(w); if (!v) { r.fin = "destruido"; break; } double a = v->fl.agl - a0; if (a > r.alt) { r.alt = a; r.tAp = w.t - t0; } if (v->fl.vs < -.5) r.vCaida = -v->fl.vs; r.vmax = v->fl.vmax; r.gmax = v->fl.gmax; r.qmax = v->fl.qmax; if (r.alt > 2 && v->rest) { r.fin = "en tierra"; break; } }
    r.tFin = w.t - t0; if (v) r.deriva = length(rotInv(bodyRot(v->body, w.t), v->r) - p0); return r;
}
static void informe(const char* que, const Res& r) { INFO("%s: %.0f m a los %.1f s, vmax %.0f m/s, %.0f g, cae a %.1f m/s, deriva %.0f m; %s a los %.0f s", que, r.alt, r.tAp, r.vmax, r.gmax, r.vCaida, r.deriva, r.fin.c_str(), r.tFin); }

// ---------- Cohetes chicos ----------
PRUEBA(vuelo_agua) { // real: 60-100 m con 2 L, un tercio de agua y 6 bar
    listo(); World w; w.t = hora(); w.wx.wind = .05; auto* v = w.launch(cAgua(), PATIO); w.ignition(*v); Res r = volar(w, v->id, 60); informe("cohete de agua", r); SI(r.alt > 60 && r.alt < 100); SI(r.vCaida < 8); SI(r.fin == "en tierra"); SI(cuenta(w, Ev::Crush) == 0); SI(cuenta(w, Ev::Chute) == 1); SI(r.sano);
}
PRUEBA(vuelo_modelo) { // real: unos 70, 160 y 300 m
    listo(); struct M { const char* id; double lo, hi; }; for (M m : {M{"motor_a8", 60, 105}, M{"motor_b6", 125, 195}, M{"motor_c6", 230, 340}}) { World w; w.t = hora(); w.wx.wind = .08; auto* v = w.launch(cAlfa(m.id), PATIO); w.ignition(*v); Res r = volar(w, v->id, 200); informe(m.id, r); SI(r.alt > m.lo && r.alt < m.hi); SI(r.fin == "en tierra"); SI(r.vCaida < 5); SI(cuenta(w, Ev::Eject) == 1); SI(cuenta(w, Ev::Chute) == 1); SI(cuenta(w, Ev::Crush) + cuenta(w, Ev::Break) == 0); SI(r.sano); }
}
PRUEBA(vuelo_g80) { // real: 400-600 m
    listo(); World w; w.t = hora(); w.wx.wind = .08; auto* v = w.launch(cModeloG(), PATIO); w.ignition(*v); Res r = volar(w, v->id, 260); informe("G80", r); SI(r.alt > 400 && r.alt < 650); SI(r.fin == "en tierra"); SI(r.vCaida < 8); SI(cuenta(w, Ev::Crush) + cuenta(w, Ev::Break) == 0);
}
PRUEBA(vuelo_alta_potencia) { // real: 1500-2000 m; piloto en el apogeo, principal a 200 m
    listo(); World w; w.t = hora(); w.wx.wind = .1; Craft c = cAltaPotencia("motor_k550", .102, .9, .75, .13, 3, 1); auto* v = w.launch(c, PATIO); w.ignition(*v); double a0 = v->fl.agl, a1 = 0, a2 = 0, v1 = 0; u32 id = v->id; size_t k = 0; Res r; double t0 = w.t;
    while (w.t - t0 < 400) { w.advance(.05); v = w.find(id); if (!v) break; double a = v->fl.agl - a0; if (a > r.alt) r.alt = a, r.tAp = w.t - t0; for (; k < w.events.size(); k++) if (w.events[k].type == Ev::Chute) (a1 == 0 ? a1 : a2) = a; if (a2 == 0 && a1 > 0 && a > 250) v1 = -v->fl.vs; if (v->fl.vs < -.5) r.vCaida = -v->fl.vs; if (r.alt > 2 && v->rest) { r.fin = "en tierra"; break; } }
    INFO("K550: %.0f m a los %.1f s; piloto a %.0f m, cae a %.1f m/s; principal a %.0f m, toca a %.1f m/s; %s", r.alt, r.tAp, a1, v1, a2, r.vCaida, r.fin.c_str()); SI(r.alt > 1400 && r.alt < 2000); SI(a1 > r.alt - 15); CERCA(a2, 200, 15); SI(v1 > 10 && v1 < 40); SI(r.vCaida < 7.5); SI(r.fin == "en tierra"); SI(cuenta(w, Ev::Break) + cuenta(w, Ev::Crush) == 0);
}
PRUEBA(vuelo_m) { // real: 3-5 km
    listo(); World w; w.t = hora(); w.wx.wind = .1; auto* v = w.launch(cAltaPotencia("motor_m1939", .15, 1.3, 1.1, .2, 3, 1, 1.7), PATIO); w.ignition(*v); Res r = volar(w, v->id, 600); informe("M1939", r); SI(r.alt > 3000 && r.alt < 5000); SI(r.vmax > 340); SI(r.fin == "en tierra"); SI(r.vCaida < 8); SI(cuenta(w, Ev::Break) + cuenta(w, Ev::Crush) == 0);
}
PRUEBA(vuelo_sonda) { // real, clase V2 en vertical: 160-206 km, quema de 65-70 s
    listo(); World w; w.t = hora(); w.wx.wind = .1; Craft c = cSonda(); auto* v = w.launch(c, PATIO); double m0 = v->mass, tq = 0; w.ignition(*v); u32 id = v->id; double t0 = w.t, alt = 0; while (w.t - t0 < 400 && v) { w.advance(.05); v = w.find(id); if (!v) break; if (v->curThrust > 1000) tq = w.t - t0; alt = maxv(alt, v->fl.alt); if (v->fl.vs < 0 && alt > 5e4) break; }
    SI(v != nullptr); if (!v) return; INFO("sonda de %.1f t: %.0f km, quema %.0f s, vmax %.0f m/s, qmax %.0f kPa, %.1f g", m0 / 1000, alt / 1000, tq, v->fl.vmax, v->fl.qmax / 1000, v->fl.gmax); SI(m0 > 12000 && m0 < 13200); SI(alt > 160e3 && alt < 215e3); SI(tq > 63 && tq < 76); SI(v->fl.vmax > 1400 && v->fl.vmax < 1800); SI(cuenta(w, Ev::Break) == 0);
}

// ---------- Lanzadores, con el piloto automatico ----------
struct Asc { double tSep = 0, tSol = 0, qmax = 0, gmax = 0, t = 0, masa = 0; Elements o; bool ok = false, sano = true; int malos = 0; size_t naves = 0; std::string msg; };
static Asc subir(const Craft& c, double alt, double gl = 4, double inc = NAN) {
    World w; w.t = hora(); w.wx.wind = .15; w.nivela(EARTH, PATIO.lat, PATIO.lon, 30, 90); /* piso parejo, como el de una plataforma */ auto* v = w.launch(c, PATIO); u32 id = v->id; Autopilot ap; ApParams p; p.alt = alt; p.gLimit = gl; if (std::isfinite(inc)) p.inc = inc; Asc r; double t0 = w.t; ap.start(AP::Ascent, p, w, *v);
    while (w.t - t0 < 4000 && !ap.done && !ap.failed) { ap.update(w, *v, 1. / 60); w.advance(1. / 60); v = w.find(id); if (!v) break; if (!sano(w)) r.sano = false; }
    for (auto& e : w.events) if (e.type == Ev::Separate && e.size > 2 && r.tSep == 0) r.tSep = e.t - t0; for (auto& e : w.events) { if (e.type == Ev::Separate && e.size < 2 && e.size > .9 && r.tSol == 0) r.tSol = e.t - t0; if (e.type == Ev::Break || ((e.type == Ev::Crush || e.type == Ev::Explode) && e.t - t0 < (r.tSep > 0 ? r.tSep : 100) + 30)) { r.malos++; if (r.malos < 4) INFO("  %.1f s: %s", e.t - t0, e.text.c_str()); } }
    r.ok = ap.done && v; r.msg = ap.msg[0]; r.t = w.t - t0; r.naves = w.vessels.size(); if (v) { r.qmax = v->fl.qmax; r.gmax = v->fl.gmax; r.masa = v->mass; r.o = elements(body(v->body).mu, v->r, v->v); } return r;
}
static void informe(const char* n, const Asc& r) { double R = body(EARTH).radius; INFO("%s: %.0f x %.0f km a los %.0f s, separa a los %.0f s, q max %.0f kPa, %.1f g, %.1f t en orbita; %s", n, (r.o.ra - R) / 1000, (r.o.rp - R) / 1000, r.t, r.tSep, r.qmax / 1000, r.gmax, r.masa / 1000, r.msg.c_str()); }
static void enOrbita(const Asc& r, double alt) { double R = body(EARTH).radius; SI(r.ok); CERCA((r.o.ra - R) / 1000, alt / 1000, 6); CERCA((r.o.rp - R) / 1000, alt / 1000, 6); SI(r.sano); SI(r.malos == 0); }
PRUEBA(vuelo_lanzador) { // real: 550 t, separacion hacia 150-170 s, 25-40 kPa
    listo(); Craft c = cLanzador(15000); Asc r = subir(c, 200e3); informe("lanzador de dos etapas", r); enOrbita(r, 200e3); SI(r.tSep > 145 && r.tSep < 172); SI(r.qmax > 25e3 && r.qmax < 40e3); SI(r.gmax < 4.6);
}
PRUEBA(vuelo_laterales) { // nucleo de hidrogeno y dos solidos; los solidos caen antes de los dos minutos
    listo(); Asc r = subir(cPesado(17000), 200e3); informe("con aceleradores solidos", r); INFO("  solidos separados a los %.0f s", r.tSol); enOrbita(r, 200e3); SI(r.tSol > 80 && r.tSol < 130); SI(r.gmax < 4.8); SI(r.qmax < 55e3);
}
PRUEBA(vuelo_gigante) { // real: 2900 t, 110 m; separacion hacia 160 s
    listo(); Craft c = cGigante(46000); Asc r = subir(c, 185e3); Vessel v = Vessel::fromCraft(c); INFO("gigante: %.0f t y %.0f m", v.mass / 1000, v.len); informe("gigante de tres etapas", r); enOrbita(r, 185e3); SI(v.mass > 2.8e6 && v.len > 100); SI(r.tSep > 145 && r.tSep < 180);
}
PRUEBA(vuelo_superpesado) { // real: 5000 t, 121 m, 33 motores
    listo(); Craft c = cSuperpesado(100000); Asc r = subir(c, 200e3); Vessel v = Vessel::fromCraft(c); INFO("superpesado: %.0f t y %.0f m", v.mass / 1000, v.len); informe("superpesado", r); enOrbita(r, 200e3); SI(v.mass > 4.8e6 && v.len > 115);
}

// ---------- Suelo ----------
struct Quieto { double corre = 0, gira = 0, baja = 0; bool duerme = false, vivo = false; int roto = 0; };
static Quieto reposo(World& w, u32 id, double asienta, double dura) {
    Quieto q; w.advance(asienta); Vessel* v = w.find(id); if (!v) return q; auto fijo = [&] { return rotInv(bodyRot(v->body, w.t), v->origin()); }; auto eje = [&] { return rotInv(bodyRot(v->body, w.t), v->nose()); }; dvec3 p0 = fijo(), n0 = eje(), up = normalize(p0);
    for (double t = 0; t < dura; t += .25) { w.advance(.25); v = w.find(id); if (!v) return q; dvec3 d = fijo() - p0; q.baja = maxv(q.baja, std::fabs(dot(d, up))); q.corre = maxv(q.corre, length(d - up * dot(d, up))); q.gira = maxv(q.gira, std::acos(clampv(dot(eje(), n0), -1., 1.))); } q.vivo = true; q.duerme = v->rest; q.roto = cuenta(w, Ev::Break) + cuenta(w, Ev::Crush) + cuenta(w, Ev::Explode); return q;
}
static void informe(const char* n, const Quieto& q) { INFO("%s: se corre %.2f mm, baja %.2f mm, gira %.4f grados; duerme %d, roturas %d", n, q.corre * 1000, q.baja * 1000, q.gira / DEG, q.duerme, q.roto); SI(q.vivo); SI(q.corre < .002); SI(q.baja < .002); SI(q.gira < .02 * DEG); SI(q.duerme); SI(q.roto == 0); }
PRUEBA(suelo_reposo) {
    listo({MOON, MARS}); { World w; w.t = hora(); w.nivela(EARTH, PATIO.lat, PATIO.lon, 30, 90); auto* v = w.launch(cLanzador(), PATIO, 3); informe("lanzador de 563 t suelto en el suelo", reposo(w, v->id, 6, 60)); } { World w; w.t = hora(); auto* v = w.launch(cAlfa("motor_c6"), PATIO, 3); informe("modelo parado en sus aletas", reposo(w, v->id, 6, 60)); }
    { World w; w.t = hora(); auto* v = w.launch(cCapsula(), PATIO, 3); informe("capsula sobre el escudo", reposo(w, v->id, 6, 60)); }
    for (double lat : {10., 23.}) { World w; w.t = hora(); LaunchSite s{MOON, lat * DEG, 12 * DEG}; Vessel m = Vessel::fromCraft(cLunar()); dvec3 d = geoDir(s.lat, s.lon); dmat3 E = enuBasis(d); double h = Terrain::get().surfaceAlt(MOON, d); Ground g = Terrain::get().ground(MOON, d); dquat Q = bodyRot(MOON, w.t); for (auto& p : m.parts) if (p.is(PT::Leg)) p.dep = p.want = 1; dvec3 r = Q * (d * (body(MOON).radius + h + 6.5)); u32 id = w.place(std::move(m), MOON, r, cross(bodyOmega(MOON, w.t), r), normalize(Q * fromMat3(E)))->id; Vessel* v = w.find(id); v->ctl.gear = true; w.advance(8); v = w.find(id); SI(v != nullptr); if (!v) continue; INFO("pendiente del terreno %.1f grados, inclinacion del modulo %.1f grados", std::acos(clampv(dot(g.n, d), -1., 1.)) / DEG, 90 - v->fl.pitch / DEG); informe("modulo lunar posado", reposo(w, id, 15, 60)); }
}
PRUEBA(suelo_caida) { // torcidos y sueltos: el lanzador aplasta los motores y explota al pie; la sonda se vuelca sobre sus aletas y se parte al golpear
    listo(); for (int k = 0; k < 3; k++) { World w; w.t = hora(); auto* v = w.launch(k == 0 ? cLanzador() : cSonda(), PATIO, 3); double an = k == 0 ? 8 : k == 1 ? 22 : 5; dvec3 up = normalize(v->r), x = v->q * dvec3(1, 0, 0); v->q = normalize(dquat::axisAngle(cross(up, x), an * DEG) * v->q); v->r += up * (k == 0 ? .28 : k == 1 ? .62 : .16); double t0 = w.t, tb = 0, vm = 0; u32 id = v->id; bool ok = true; while (w.t - t0 < 25) { w.advance(.05); ok = ok && sano(w); for (auto& p : w.vessels) vm = maxv(vm, p->fl.speed); if (tb == 0 && cuenta(w, Ev::Crush) + cuenta(w, Ev::Break) + cuenta(w, Ev::Explode)) tb = w.t - t0; } v = w.find(id);
        INFO("%s a %.0f grados: rompe a los %.1f s, %d roturas, %d explosiones, %d aplastadas, pedazo mas rapido %.0f m/s, quedan %zu", k == 0 ? "lanzador" : "sonda", an, tb, cuenta(w, Ev::Break), cuenta(w, Ev::Explode), cuenta(w, Ev::Crush), vm, w.vessels.size()); SI(ok); SI(vm < 450); if (k < 2) { SI(cuenta(w, Ev::Explode) >= 1); SI(tb > .1 && tb < 7); } else { SI(tb == 0); SI(v && v->fl.pitch > 85 * DEG); SI(v && v->rest); } }   // a 5 grados la sonda vuelve a pararse sola
}

// ---------- Roturas ----------
PRUEBA(rotura_q_maxima) { // atravesado a presion dinamica maxima: se parte por flexion; derecho no
    listo(); for (double ang : {0., 60.}) { World w; w.t = hora(); w.wx.wind = 0; Vessel m = Vessel::fromCraft(cLanzador()); for (auto& p : m.parts) if (p.is(PT::Tank) && p.ph.prop > 2e5) { p.ox *= .55; p.fu *= .55; } m.massProps(false); dvec3 d = geoDir(28.6 * DEG, -80 * DEG); dquat Q = bodyRot(EARTH, w.t); dmat3 E = enuBasis(d); dvec3 n = Q * d, r = n * (body(EARTH).radius + 11500), va = cross(bodyOmega(EARTH, w.t), r) + n * 430.; dquat q = normalize(dquat::axisAngle(Q * (E * dvec3(1, 0, 0)), ang * DEG) * fromTo(dvec3(0, 0, 1), n)); u32 id = w.place(std::move(m), EARTH, r, va, q)->id; double t0 = w.t; std::string why; double tb = 0, q0 = 0; bool ok = true; while (w.t - t0 < 2.5) { w.advance(.02); ok = ok && sano(w); if (auto* v = w.find(id)) q0 = maxv(q0, v->fl.q); if (tb == 0) if (auto* e = primero(w, Ev::Break)) { tb = e->t - t0; why = e->text; } }
        INFO("a %.0f grados y %.0f kPa: %d roturas, la primera a los %.2f s (%s)", ang, q0 / 1000, cuenta(w, Ev::Break), tb, why.c_str()); SI(ok); if (ang == 0) SI(cuenta(w, Ev::Break) == 0); else { SI(cuenta(w, Ev::Break) >= 1); SI(tb < 3); } }
}
PRUEBA(rotura_union_debil) { // una banda chica entre 15 t de carga y el cohete: se corta ahi y no en otro lado
    listo(); World w; w.t = hora(); Craft c; int cg = c.add("contrapeso", -1, {}, 2, 2); P(c, cg).cfg.mass = 15000; c.stack("banda_marman", cg, true, .12, .05); c.stack("adaptador", 1, true, 2, 1.5, .5); int t = tanque(c, "tanque_alli", 2, true, P_RP1LOX, 3.66, 14); motores(c, t, "motor_forja", 5, 3.66, .9, 1.05); c.layout(); c.autoStage(); for (auto& p : c.parts) p.stage = p.def->type == PT::Engine ? 1 : p.def->type == PT::Decoupler ? 2 : 0;
    auto* v = w.launch(c, PATIO); w.ignition(*v); int u1 = P(c, 1).uid, u0 = P(c, 0).uid; w.advance(25); auto* e = primero(w, Ev::Break); SI(e != nullptr); if (e) { INFO("se corto la pieza %d a los %.1f s: %s", e->uid, e->t - hora(), e->text.c_str()); SI(e->uid == u1 || e->uid == u0 || e->uid == P(c, 2).uid); }
}
PRUEBA(rotura_tanque) { // tanque lleno que cae 40 m: estalla y la onda rompe lo que hay al lado; vacio no
    listo(); for (double lleno : {1., 0.}) { World w; w.t = hora(); Craft c; int t = c.add("tanque_alli", -1, {}, 3.66, 8); P(c, t).cfg.prop = P_RP1LOX; P(c, t).cfg.fill = lleno; c.layout(); auto* a = w.launch(c, PATIO, 3); a->rest = false; a->r += normalize(a->r) * 40.; Craft k; k.add("antena_latigo", k.add("contenedor", -1, {}, 2.4, 3), piel(1.5, 0)); k.layout(); LaunchSite s = PATIO; s.lon += 14 / (body(EARTH).radius * std::cos(s.lat)); auto* b = w.launch(k, s, 3); u32 ib = b->id; (void)ib; w.advance(5); auto* e = primero(w, Ev::Explode); double kg = e ? e->size * e->size * e->size : 0; INFO("tanque %s: %d explosiones (%.0f kg de TNT), %d aplastadas, %d rotas", lleno > 0 ? "lleno" : "vacio", cuenta(w, Ev::Explode), kg, cuenta(w, Ev::Crush), cuenta(w, Ev::Break)); SI(sano(w)); if (lleno > 0) { SI(e && kg > 500); SI(cuenta(w, Ev::Explode) + cuenta(w, Ev::Crush) + cuenta(w, Ev::Break) >= 2); } else SI(cuenta(w, Ev::Explode) == 0); }
}
PRUEBA(rotura_motor_vacio) { // tobera de vacio a nivel del mar: el chorro se despega y la rompe; una de mar no
    listo(); for (const char* id : {"motor_forja_v", "motor_forja"}) { World w; w.t = hora(); Craft c; int t = c.add("tanque_alli", -1, {}, 3.66, 6); P(c, t).cfg.prop = P_RP1LOX; c.stack("anillo_instrumentos", t, false, 3.66); c.stack(id, t, true); c.layout(); c.autoStage(); auto* v = w.launch(c, PATIO); u32 k = v->id; w.ignition(*v); w.advance(14); v = w.find(k); INFO("%s al nivel del mar: danos %d, empuje %.0f kN", id, cuenta(w, Ev::EngineDamage), v ? v->curThrust / 1000 : 0.); SI(cuenta(w, Ev::EngineDamage) == (id[11] ? 1 : 0)); }
}

// ---------- Reentradas ----------
struct Reen { double gmax = 0, flujo = 0, Tesc = 0, abl = 1, vPiloto = 0, vTerm = 0, vFin = 0, t = 0, vMar = 0; bool vivo = false, sano = true; int torn = 0; };
// Entra a 120 km con velocidad inercial v y angulo f; libre: sin piloto, la capsula se orienta sola
static Reen entrar(const Craft& c, BodyId b, double alt, double vi, double f, bool libre, double tmax = 2600, double az = 90) {
    World w; w.t = hora(); w.wx.wind = .1; const Body& B = body(b); dvec3 pol = bodyRot(b, w.t) * dvec3(0, 0, 1), e1 = normalize(cross(pol, dvec3(.3, .2, .5))), e2 = cross(pol, e1), r = e1 * (B.radius + alt), h = e2 * std::sin(az * DEG) + pol * std::cos(az * DEG), v0 = (h * std::cos(f * DEG) + e1 * std::sin(f * DEG)) * vi; Vessel m = Vessel::fromCraft(c); Vessel* v = w.place(std::move(m), b, r, v0, fromTo(dvec3(0, 0, 1), -normalize(v0))); u32 id = v->id; w.stage(*v); v->ctl.sas = libre ? Sas::Off : Sas::Retrograde; v->ctl.rcs = !libre; Reen R; double t0 = w.t; bool ab = false;
    while (w.t - t0 < tmax) { w.advance(.05); v = w.find(id); R.sano = R.sano && sano(w); if (!v || !v->controllable()) break; R.gmax = maxv(R.gmax, v->fl.gload * (cuenta(w, Ev::Chute) ? 0 : 1)); R.flujo = maxv(R.flujo, heatStag(b == EARTH ? 1.7415e-4 : 1.9027e-4, v->fl.rho, 4, v->fl.speed)); for (auto& p : v->parts) if (p.is(PT::Shield) || p.abl0 > 0) { R.Tesc = maxv(R.Tesc, p.T); if (p.abl0 > 0) R.abl = p.abl / p.abl0; } double ch = 0; for (auto& p : v->parts) if (p.is(PT::Chute)) ch = maxv(ch, p.dep * p.dep * p.def->xn("area")); if (ch > 5 && ch < 50) R.vPiloto = -v->fl.vs; if (ch > 2000) { R.vTerm = -v->fl.vs; R.vMar = R.vTerm; } if (v->fl.vs < 0) R.vFin = -v->fl.vs; if (v->nTouch || v->fl.water) { ab = true; w.advance(3); break; } }
    v = w.find(id); R.vivo = v && ab && v->controllable(); R.t = w.t - t0; R.torn = cuenta(w, Ev::ChuteTorn); return R;
}
static void informe(const char* n, const Reen& r) { INFO("%s: %.1f g, %.0f W/cm2, escudo a %.0f K (queda %.1f %%), piloto %.0f m/s, toca a %.1f m/s, %.0f s; %s", n, r.gmax, r.flujo / 1e4, r.Tesc, r.abl * 100, r.vPiloto, r.vFin, r.t, r.vivo ? "entera" : "perdida"); }
PRUEBA(reentrada_orbita_baja) { // real: 7-9 g balistica (rolando), ~4 g con sustentacion; principales 6-9 m/s
    listo(); Craft bal = cCapsula(); for (auto& p : bal.parts) if (p.def->type == PT::Capsule) p.ph.com.x = 0; Reen a = entrar(bal, EARTH, 120e3, 7800, -1.5, false); informe("balistica", a); SI(a.vivo && a.sano); SI(a.gmax > 7 && a.gmax < 9.5); SI(a.vFin > 5.5 && a.vFin < 9); SI(a.abl > .9 && a.abl < 1); SI(a.torn == 0);
    Reen b = entrar(cCapsula(), EARTH, 120e3, 7800, -1.5, false); informe("con sustentacion, sin guiado", b); SI(b.vivo); SI(b.gmax < a.gmax - .8);
    Reen l = entrar(cCapsula(), EARTH, 120e3, 7800, -1.5, true); informe("sin control ninguno", l); SI(l.vivo); SI(l.gmax < 9);
    Reen s = entrar(cCapsula(false), EARTH, 120e3, 7800, -1.5, false); informe("sin escudo", s); SI(!s.vivo); SI(s.sano);
}
PRUEBA(reentrada_capsulas_clasicas) { // real: la esfera baja en balistica con 8-9 g y se endereza sola por el peso abajo; la campana 8-9 g balistica y 3-4 g cuando va guiada; las dos llevan el escudo pegado al casco
    listo(); for (int k = 0; k < 2; k++) for (int modo = 0; modo < 3; modo++) {
        Craft c; int cap = c.add(k ? "capsula_campana" : "capsula_esfera", -1, {}); int m = c.stack("paracaidas_principal", cap, false, .72, .6); P(c, m).cfg.deployAlt = 3000; int d = c.stack("paracaidas_piloto", m, false, .45, .45); P(c, d).cfg.deployAlt = 8000; c.layout(); c.autoStage(); if (modo == 0) for (auto& p : c.parts) if (p.def->type == PT::Capsule) p.ph.com.x = 0;
        Reen a = entrar(c, EARTH, 120e3, 7850, modo == 2 ? -2.6 : -1.5, k == 0 || modo == 1); double ab = 0; { Vessel v = Vessel::fromCraft(c); for (auto& p : v.parts) ab = maxv(ab, p.abl0); } informe(strf("%s, %s", k ? "campana" : "esfera", modo == 0 ? "balistica" : modo == 1 ? "suelta, se endereza sola" : "entrada empinada").c_str(), a); INFO("   lleva %.0f kg de escudo", ab); SI(a.vivo); SI(a.sano); SI(a.gmax > (k ? 3 : 6) && a.gmax < (modo == 2 ? 15 : 10)); SI(a.vFin > 4 && a.vFin < 11); SI(a.torn == 0); }
}
PRUEBA(reentrada_lunar) { // real: 11 km/s, ~6-7 g con sustentacion, mucho mas en balistica; flujo 3-5 veces el de orbita baja
    listo(); Reen a = entrar(cCapsula(), EARTH, 120e3, 11000, -5.8, false); informe("vuelta de la Luna a -5,8 grados", a); SI(a.vivo); SI(a.gmax > 5 && a.gmax < 9); SI(a.flujo > 1.2e6); Reen b = entrar(cCapsula(), EARTH, 120e3, 11000, -8, false); informe("a -8 grados", b); SI(b.gmax > 14); Reen c = entrar(cCapsula(), EARTH, 120e3, 11000, -4.0, false, 1500); informe("a -4 grados rebota o alarga", c); SI(c.gmax < 5);
}

// ---------- Descensos en otros mundos ----------
static double terminal(World& w, u32 id, double hasta) { double t0 = w.t, vf = 0; while (w.t - t0 < 4000) { w.advance(.05); auto* v = w.find(id); if (!v) break; vf = -v->fl.vs; if (v->fl.agl < hasta || v->nTouch) break; } return vf; }
static Vessel* soltar(World& w, const Craft& c, BodyId b, double lat, double lon, double agl, double vs = 0) { Vessel m = Vessel::fromCraft(c); dvec3 d = geoDir(lat * DEG, lon * DEG); dquat Q = bodyRot(b, w.t); dvec3 n = Q * d, r = n * (body(b).radius + Terrain::get().surfaceAlt(b, d) + agl); return w.place(std::move(m), b, r, cross(bodyOmega(b, w.t), r) + n * vs, normalize(Q * fromMat3(enuBasis(d)))); }
PRUEBA(descenso_marte) { // real: 2,8 t con 363 m2 bajan a 80-100 m/s a 2 km de altura; con eso solo no alcanza para posarse
    listo({MARS}); World w; w.t = hora(); w.wx.wind = 0; Craft c; int k = c.add("contrapeso", -1, {}, 2.4, 2); P(c, k).cfg.mass = 2650; int s = c.stack("nucleo_sonda", k, false, 1.2); int p = c.stack("paracaidas_supersonico", s, false); P(c, p).cfg.deployAlt = 9000; c.layout(); c.autoStage(); auto* v = soltar(w, c, MARS, 18, 77, 10000, -350); u32 id = v->id; w.stage(*v); double v2 = terminal(w, id, 300); v = w.find(id); SI(v != nullptr); if (v) { double teo = std::sqrt(2 * v->mass * 3.71 / (v->fl.rho * (.62 * 363 + 4))); INFO("Marte: %.0f kg con 363 m2 caen a %.0f m/s (formula %.0f), densidad %.4f; toca y se rompe", v->mass, v2, teo, v->fl.rho); CERCA(v2, teo, teo * .1); SI(v2 > 60 && v2 < 110); } w.advance(60); SI(cuenta(w, Ev::Crush) + cuenta(w, Ev::Explode) > 0); SI(cuenta(w, Ev::ChuteTorn) == 0);
}
PRUEBA(descenso_venus) { // real: sonda de 760 kg con disco de 2,1 m llega a 7-8 m/s con 92 bar y 735 K, y dura cerca de una hora
    listo({VENUS}); World w; w.t = hora(); w.wx.wind = 0; Craft c; int k = c.add("contrapeso", -1, {}, 2.1, 1.2); P(c, k).cfg.mass = 750; c.layout(); auto* v = soltar(w, c, VENUS, 5, 30, 3000, -10); u32 id = v->id; double vf = terminal(w, id, 30); v = w.find(id); SI(v != nullptr); if (!v) return; AirState a = airAt(VENUS, v->fl.alt); INFO("Venus: cae a %.1f m/s; %.0f bar, %.0f K, %.0f kg/m3", vf, a.p / 1e5, a.T, a.rho); SI(vf > 5.5 && vf < 11); SI(a.p > 85e5 && a.p < 98e5); SI(a.T > 725 && a.T < 745);
    World u; u.t = hora(); u.wx.wind = 0; Craft d; int s = d.add("nucleo_sonda", -1, {}); (void)s; d.layout(); auto* q = soltar(u, d, VENUS, 5, 30, 20, 0); u32 iq = q->id; double t0 = u.t, tm = 0; while (u.t - t0 < 7200) { u.advance(1); if (!u.find(iq)) { tm = u.t - t0; break; } } INFO("  una sonda sin proteccion se funde en %.0f s", tm); SI(tm > 20 && tm < 7200);
}
PRUEBA(descenso_sin_aire) { // caida libre: v = raiz(2 g h)
    listo({MOON, MERCURY}); for (BodyId b : {MOON, MERCURY}) { World w; w.t = hora(); Craft c; int k = c.add("contrapeso", -1, {}, 1, 1); (void)k; c.layout(); auto* v = soltar(w, c, b, 8, 20, 200.5); u32 id = v->id; double a0 = v->fl.agl, vf = 0; while (true) { w.advance(.01); v = w.find(id); if (!v || v->nTouch) break; vf = -v->fl.vs; if (v->fl.agl < 1.2) break; } double g = body(b).g0(), teo = std::sqrt(2 * g * (a0 - (v ? v->fl.agl : 1))); INFO("%s: g %.2f, cae 200 m y llega a %.2f m/s (formula %.2f)", b == MOON ? "Luna" : "Mercurio", g, vf, teo); CERCA(vf, teo, .15); }
    World w; w.t = hora(); auto* v = soltar(w, cLunar(), MOON, 10, 12, 60, 0); u32 id = v->id; for (auto& p : v->parts) if (p.is(PT::Leg)) p.dep = p.want = 1; w.advance(25); v = w.find(id); INFO("modulo lunar soltado desde 60 m (14 m/s): %d roturas y %d aplastadas", cuenta(w, Ev::Break), cuenta(w, Ev::Crush)); SI(cuenta(w, Ev::Break) + cuenta(w, Ev::Crush) + cuenta(w, Ev::Explode) > 0); SI(sano(w));
}

// ---------- Separaciones ----------
PRUEBA(separacion_limpia) { // etapa, solidos y cofia: cada pedazo se aleja, sin choques falsos ni energia inventada
    listo(); World w; w.t = hora(); Vessel m = Vessel::fromCraft(cPesado(17000)); dvec3 d = geoDir(10 * DEG, 0); dquat Q = bodyRot(EARTH, w.t); dvec3 n = Q * d, r = n * (body(EARTH).radius + 400e3), t = normalize(cross(dvec3(0, 0, 1), n)); u32 id = w.place(std::move(m), EARTH, r, t * circularV(body(EARTH).mu, length(r)), fromTo(dvec3(0, 0, 1), t))->id; auto P0 = [&] { dvec3 p(0); double M = 0; for (auto& v : w.vessels) { p += v->v * v->mass; M += v->mass; } return p / M; };
    int et = 0; for (int s = 0; s < 6; s++) { Vessel* v = w.find(id); if (!v || v->stage >= v->stages) break; dvec3 p0 = P0(); v->ctl.thr = 0; for (auto& p : v->parts) if (p.is(PT::SolidL)) p.dead = true; w.stage(*v); double t0 = w.t; w.advance(.04); dvec3 pc(0); double Mc = 0; for (auto& o : w.vessels) { pc += o->r * o->mass; Mc += o->mass; } pc = pc / Mc; double dv = length(P0() - p0 + normalize(pc) * (body(EARTH).mu / length2(pc) * (w.t - t0))); w.advance(6); et++; double lej = 1e9, wm = 0, vr = 0; v = w.find(id); for (auto& o : w.vessels) if (o->id != id) { lej = minv(lej, length(o->r - v->r)); wm = maxv(wm, length(o->w)); vr = maxv(vr, length(o->v - v->v)); } INFO("etapa %d: %zu cuerpos, el mas cercano a %.1f m, relativa %.1f m/s, giro %.2f rad/s, cambio del centro de masa %.4f m/s", v->stage, w.vessels.size(), lej > 1e8 ? 0 : lej, vr, wm, dv); SI(dv < .004); SI(vr < 25); SI(wm < 1.2); SI(sano(w)); }
    SI(et >= 4); SI(cuenta(w, Ev::Crush) + cuenta(w, Ev::Break) + cuenta(w, Ev::Explode) == 0); SI(cuenta(w, Ev::Touch) == 0); int cof = 0; for (auto& v : w.vessels) if (v->parts.size() == 1 && v->parts[0].half) cof++; SI(cof == 2);
}
PRUEBA(vuelo_avisa_paracaidas) { // el paracaidas se abre con su propia cuenta (tela que se infla con el viento), no como una pata o un panel: tiene que avisar que se abrio y tardar lo suyo
    listo(); World w; w.t = hora(); w.wx.wind = .05; Vessel* v = w.launch(cModeloG(), PATIO); const u32 id = v->id; w.ignition(*v); int ab = 0, des = 0; double t1 = -1, t2 = -1; for (int i = 0; i < 1200 && t2 < 0; i++) { w.advance(.05); for (auto& e : w.events) { ab += e.type == Ev::Chute; des += e.type == Ev::Deploy; } w.events.clear(); v = w.find(id); if (!v) break; for (auto& p : v->parts) if (p.is(PT::Chute)) { if (p.dep > 0 && t1 < 0) t1 = w.t; if (p.dep > .95) t2 = w.t; } }
    INFO("avisos de apertura %d, de despliegue %d; de abrirse a lleno %.2f s", ab, des, t2 - t1); SI(ab == 1); SI(des == 0); SI(t2 > t1 && t2 - t1 < 3);
}

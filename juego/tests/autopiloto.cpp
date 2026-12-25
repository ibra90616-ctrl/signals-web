// Piloto automatico de punta a punta: planificacion de viajes, aterrizajes con y sin aire, regreso del acelerador, reentrada, encuentro, acople y rovers. Corre como en el juego: cuadros de 1/30 s y el tiempo acelerado que pide el propio piloto.
#include "prueba.h"
#include "naves.h"
#include "sim/autopilot.h"
using namespace ig;

struct Pil { bool ok = false, sano = true; double t = 0, toca = 0, gmax = 0, qmax = 0; std::string msg; };
static Pil manejar(World& w, u32 id, AP modo, const ApParams& p, double tmax, std::function<bool(World&, Vessel&)> cada = {}) {
    Pil r; Autopilot ap; Vessel* v = w.find(id); if (!v) return r; const double t0 = w.t, dt = 1 / 30.; ap.start(modo, p, w, *v); while (w.t - t0 < tmax && !ap.done && !ap.failed) { w.warp = ap.warpHint(w, *v); ap.update(w, *v, dt * w.warp); w.update(dt); v = w.find(id); if (!v) break; if (!v->nTouch && !v->fl.water) r.toca = -v->fl.vs; r.gmax = maxv(r.gmax, v->fl.gload); r.qmax = maxv(r.qmax, v->fl.q); if (!sano(w)) r.sano = false; if (cada && !cada(w, *v)) break; }
    w.warp = 1; r.ok = ap.done && v; r.t = w.t - t0; r.msg = ap.msg[0]; return r;
}
static double queda(const Vessel& v) { double s = 0; for (auto& p : v.parts) if (p.is(PT::Tank)) s += p.ox + p.fu; return s; }
static double lejos(const World& w, const Vessel& v, const dvec3& sitio) { return length(rotInv(bodyRot(v.body, w.t), normalize(v.r)) - normalize(sitio)) * body(v.body).radius; }

// ---------- Planificacion ----------
// Altura (km) a la que pasa por el destino la trayectoria prevista, o NAN si no llega.
static double pasa(BodyId b, double t, const dvec3& r, const dvec3& v, const Maneuver& m, BodyId a, double dias) { for (auto& L : predict(b, t, r, v, {m}, 8, dias * 86400)) if (L.body == a && a != b) { Elements e = elements(body(a).mu, L.r0, L.v0); return (e.rp - body(a).radius) / 1000; } return NAN; }
PRUEBA(plan_viajes) { // real: Luna 3,05-3,2 km/s en 3-5 dias; Marte 3,6-4,3 km/s; Venus 3,5-3,9; Mercurio directo 5,5-7,5; de vuelta desde la Luna 0,8-0,95
    double t = dateToTime({2026, 6, 1, 16, 0, 0}); dvec3 r, v; Maneuver m; double ta = 0; struct C { BodyId de, a; double alt, dv0, dv1, d0, d1, h0, h1; };
    for (C c : {C{EARTH, MOON, 200e3, 3050, 3300, 2.5, 6.5, 40, 400}, C{EARTH, MARS, 250e3, 3500, 4400, 180, 420, 80, 900}, C{EARTH, VENUS, 250e3, 3300, 4300, 90, 260, 150, 1500}, C{EARTH, MERCURY, 250e3, 5200, 8200, 70, 200, 30, 1500}, C{MOON, EARTH, 100e3, 750, 1150, 2.5, 6, 20, 90}, C{MARS, EARTH, 300e3, 1900, 2900, 180, 420, 20, 100}, C{VENUS, EARTH, 400e3, 2900, 4200, 90, 260, 20, 100}}) {
        orbita(c.de, t, c.alt, (c.de == EARTH ? 28.6 : 20) * DEG, .4, .3, r, v); bool ok = planTransfer(c.de, t, r, v, c.a, m, &ta); SI(ok); if (!ok) continue; double dias = (ta - m.t) / 86400, h = pasa(c.de, t, r, v, m, c.a, (ta - t) / 86400 + 40); INFO("%s -> %s: %.0f m/s, sale en %.1f dias, viaja %.1f y pasa a %.0f km", body(c.de).name[0], body(c.a).name[0], length(m.dv), (m.t - t) / 86400, dias, h); SI(length(m.dv) > c.dv0 && length(m.dv) < c.dv1); SI(dias > c.d0 && dias < c.d1); SI(h > c.h0 && h < c.h1); }
}
PRUEBA(plan_citas) { // dos quemas y quedan juntas: 200 -> 420 km cuesta unos 125 m/s
    double t = dateToTime({2026, 6, 1, 16, 0, 0}); struct C { const char* q; double a1, u1, a2, u2, dinc, tope; }; for (C c : {C{"200 a 420 km", 200e3, 0, 420e3, 1.57, 0, 135}, C{"misma orbita, media vuelta atras", 420e3, 0, 420e3, 3.1, 0, 170}, C{"10 km atras", 420e3, 0, 420e3, .00147, 0, 6}, C{"un grado de plano", 250e3, 0, 420e3, 1, 1, 260}}) {
        dvec3 r, v, tr, tv; orbita(EARTH, t, c.a1, 51.6 * DEG, 0, c.u1, r, v); orbita(EARTH, t, c.a2, (51.6 + c.dinc) * DEG, 0, c.u2, tr, tv); std::vector<Maneuver> o; bool ok = planRendezvous(EARTH, t, r, v, tr, tv, o); SI(ok && o.size() == 2); if (!ok || o.size() != 2) continue; const double mu = body(EARTH).mu; dvec3 a, b, x, y; kepler(mu, r, v, o[0].t - t, a, b); b += orbitAxes(a, b) * o[0].dv; { dvec3 a0 = a, b0 = b; kepler(mu, a0, b0, o[1].t - o[0].t, a, b); } b += orbitAxes(a, b) * o[1].dv; kepler(mu, tr, tv, o[1].t - t, x, y); INFO("%s: %.1f + %.1f m/s en %.1f h; quedan a %.0f m y %.3f m/s", c.q, length(o[0].dv), length(o[1].dv), (o[1].t - t) / 3600, length(a - x), length(b - y)); SI(length(a - x) < 2000); SI(length(b - y) < .5); SI(length(o[0].dv) + length(o[1].dv) < c.tope); }
}
PRUEBA(plan_ventanas) { // real: a Marte cada 26 meses, 5,6-6 km/s contando la frenada en orbita baja
    double t = dateToTime({2026, 6, 1, 16, 0, 0}); struct C { BodyId a; double dias, v0, v1; }; for (C c : {C{MARS, 800, 5200, 6300}, C{VENUS, 600, 6500, 7600}, C{MOON, 28, 3800, 4200}}) { Porkchop p = porkchop(EARTH, c.a, t, c.dias * 86400, 80, 60); SI(p.bi >= 0); if (p.bi < 0) continue; double dv = p.dv[(size_t)(p.bi * p.m + p.bj)]; INFO("ventana a %s: %.0f m/s, sale en %.0f dias, viaje de %.0f", body(c.a).name[0], dv, p.bi * p.dt / 86400, (p.tof0 + p.bj * p.dtof) / 86400); SI(dv > c.v0 && dv < c.v1); }
}
PRUEBA(plan_prediccion) { // una maniobra a muchos dias de aca se dibuja igual
    double t = hora(); dvec3 r, v; orbita(EARTH, t, 300e3, .5, 0, 0, r, v); Maneuver m; m.t = t + 40 * 86400.; m.dv = {200, 0, 0}; auto L = predict(EARTH, t, r, v, {m}, 8, 400 * 86400.); SI(L.size() >= 2); if (L.size() < 2) return; CERCA(L[0].t1, m.t, 1); Elements e = elements(body(EARTH).mu, L[1].r0, L[1].v0); SI(e.ra - e.rp > 300e3);
}

// ---------- Aterrizajes sin aire ----------
static Vessel* enOrbita(World& w, const Craft& c, BodyId b, double alt, double inc, double raan, double u) { dvec3 r, v; orbita(b, w.t, alt, inc * DEG, raan * DEG, u * DEG, r, v); Vessel* s = w.place(Vessel::fromCraft(c), b, r, v, fromTo(dvec3(0, 0, 1), normalize(v))); w.focus = s->id; s->stage = 1; for (auto& p : s->parts) if (p.is(PT::Engine) && p.stage == 1) p.active = true; return s; }
static void posada(World& w, u32 id, const Pil& r, const char* que, double vmax, const dvec3* sitio, double tol) { Vessel* v = w.find(id); SI(r.ok && v); SI(r.sano); INFO("%s: %s (toca a %.1f m/s, %.1f g, %.1f h)", que, r.msg.c_str(), r.toca, r.gmax, r.t / 3600); if (!v) return; w.advance(20); v = w.find(id); SI(v != nullptr); if (!v) return; SI(r.toca < vmax); SI(v->fl.pitch > 70 * DEG); SI(v->fl.speed < .05); SI(cuenta(w, Ev::Break) + cuenta(w, Ev::Crush) == 0); if (sitio) SI(lejos(w, *v, *sitio) < tol); }
PRUEBA(piloto_luna) { // real: bajar desde 100 km cuesta 2040-2100 m/s al modulo lunar de 15 t
    listo({MOON}); { World w; w.t = hora(); u32 id = enOrbita(w, cLunar(), MOON, 100e3, 10, 30, 0)->id; double m0 = w.find(id)->mass, q0 = queda(*w.find(id)); Pil r = manejar(w, id, AP::Land, {}, 2e5); posada(w, id, r, "Luna, donde caiga", 2, nullptr, 0); if (Vessel* v = w.find(id)) { double dv = 311 * 9.80665 * std::log(m0 / (m0 - q0 + queda(*v))); INFO("  gasto %.0f m/s", dv); SI(dv > 1750 && dv < 2150); } }
    { World w; w.t = hora(); u32 id = enOrbita(w, cLunar(), MOON, 60e3, 90, 30, 0)->id; ApParams p; p.hasSite = true; p.site = geoDir(-89.6 * DEG, 0); Pil r = manejar(w, id, AP::Land, p, 40 * 86400.); posada(w, id, r, "polo sur", 2, &p.site, 260); }
    { World w; w.t = hora(); u32 id = enOrbita(w, cLunar(), MOON, 100e3, 10, 30, 0)->id; ApParams p; p.hasSite = true; p.site = geoDir(.67 * DEG, 23.47 * DEG); Pil r = manejar(w, id, AP::Land, p, 40 * 86400.); posada(w, id, r, "Tranquilidad", 2, &p.site, 60); }
    { World w; w.t = hora(); u32 id = enOrbita(w, cLunar(), MOON, 100e3, 0, 30, 0)->id; ApParams p; p.hasSite = true; p.site = geoDir(26.1 * DEG, 3.6 * DEG); Pil r = manejar(w, id, AP::Land, p, 40 * 86400.); INFO("lejos del plano: %s", r.msg.c_str()); SI(!r.ok); SI(r.t < 10); SI(r.msg.find("m/s") != std::string::npos); }
}
PRUEBA(piloto_mercurio) { // g 3,7 m/s2 y 3 km/s de orbita: un aterrizador liviano
    listo({MERCURY}); World w; w.t = hora(); u32 id = enOrbita(w, cPosador(1.2, 50), MERCURY, 100e3, 40, 30, 0)->id; Pil r = manejar(w, id, AP::Land, {}, 2e5); posada(w, id, r, "Mercurio", 2.5, nullptr, 0);
    World u; u.t = hora(); id = enOrbita(u, cPosador(2.6, 200), MERCURY, 100e3, 40, 30, 0)->id; r = manejar(u, id, AP::Land, {}, 2e5); INFO("muy pesado: %s", r.msg.c_str()); SI(!r.ok && r.t < 10);
}

// ---------- Primera etapa que vuelve ----------
// Recien separada a 'dist' km de la plataforma, subiendo con angulo g y velocidad V respecto del suelo.
static u32 separada(World& w, double lleno, double alt, double V, double g, double dist) { const double R = body(EARTH).radius; dvec3 d0 = geoDir(PATIO.lat, PATIO.lon), e0 = enuBasis(d0).c[0], d1 = normalize(d0 * std::cos(dist / R) + e0 * std::sin(dist / R)); dmat3 E = enuBasis(d1); dquat Q = bodyRot(EARTH, w.t); dvec3 r = Q * d1 * (R + alt), u = Q * (E.c[0] * std::cos(g * DEG) + d1 * std::sin(g * DEG)); Vessel* s = w.place(Vessel::fromCraft(cPropulsor(lleno)), EARTH, r, u * V + cross(bodyOmega(EARTH, w.t), r), fromTo(dvec3(0, 0, 1), u)); s->stage = 1; for (auto& p : s->parts) if (p.is(PT::Engine)) { p.active = true; p.ign -= 1; } w.focus = s->id; return s->id; }
PRUEBA(piloto_vuelve_base) { // real: 15-17 % de reserva para volver a la plataforma, toca a 1-3 m/s a menos de 10 m del centro
    listo(); ApParams p; p.hasSite = true; p.site = geoDir(PATIO.lat, PATIO.lon); for (double viento : {.15, .4}) { World w; w.t = hora(); w.wx.wind = viento; u32 id = separada(w, .17, 68e3, 1650, 38, 60e3); Pil r = manejar(w, id, AP::Return, p, 1500); posada(w, id, r, viento < .3 ? "vuelve a la base" : "con viento fuerte", 3, &p.site, 15); SI(r.gmax < 8); SI(r.qmax < 80e3); }
    World w; w.t = hora(); w.wx.wind = .15; u32 id = separada(w, .045, 70e3, 1900, 30, 100e3); Pil r = manejar(w, id, AP::Return, p, 1500); INFO("sin reserva: %s", r.msg.c_str()); SI(!r.ok && r.t < 10);
}
PRUEBA(piloto_barcaza) { // real: con 8-10 % de reserva, sin volver atras; plataforma de 90 x 52 m
    listo(); World w; w.t = hora(); w.wx.wind = .15; const double R = body(EARTH).radius, s = 540e3 / R; dvec3 d0 = geoDir(PATIO.lat, PATIO.lon), sb = normalize(d0 * std::cos(s) + enuBasis(d0).c[0] * std::sin(s)); Collider x; x.B = enuBasis(sb); x.h = {45, 26, 3}; x.c = sb * (R + 2); x.mu = .8; w.boxes = {x}; w.boxBody = EARTH; u32 id = separada(w, .10, 70e3, 2000, 30, 60e3); ApParams p; p.hasSite = true; p.site = sb; Pil r = manejar(w, id, AP::Return, p, 1500); posada(w, id, r, "barcaza", 4.5, &p.site, 12);
}
PRUEBA(piloto_frenada_corta) { // casi vacia: el motor al minimo empuja mas que el peso, una sola frenada hasta el suelo
    listo(); World w; w.t = hora(); w.wx.wind = .15; dvec3 d = geoDir(PATIO.lat, PATIO.lon); dquat Q = bodyRot(EARTH, w.t); dvec3 r = Q * d * (body(EARTH).radius + 8000), vr = normalize(Q * (enuBasis(d).c[0] * .1 - d)); Vessel* s = w.place(Vessel::fromCraft(cPropulsor(.025)), EARTH, r, vr * 200. + cross(bodyOmega(EARTH, w.t), r), fromTo(dvec3(0, 0, 1), -vr)); s->stage = 1; for (auto& p : s->parts) if (p.is(PT::Engine)) p.active = true; u32 id = s->id; w.focus = id; Pil q = manejar(w, id, AP::Land, {}, 400); posada(w, id, q, "etapa casi vacia", 4, nullptr, 0);
}

// Bajadas con motor que antes terminaban mal: varios paracaidas abiertos a la vez, un lugar exacto en Marte y el ultimo tramo con un motor que no puede quedarse flotando.
#include "bajada.h"
#include "flota_lejos.h"
#include "sim/goals.h"
using namespace ig;

namespace {
// Aterrizador con n paracaidas repartidos arriba: al prender los motores tiene que soltarlos a todos.
Craft cVarios(int n, const char* tela, double d, double alto, double lleno = .5) {
    Craft c; c.name = "Varios"; int k = c.add("nucleo_sonda", -1, {}, 2.4, .45), t = tanque(c, "tanque_aluminio", k, true, P_MMHNTO, 2.4, 1.1); P(c, t).cfg.fill = lleno; colgados(c, "motor_guardian", t, {{.5, 0}, {-.5, 0}}, .5); c.ring("pata_lunar", t, 4, .3, PI / 4, 3.2, 3.2); c.ring("rcs_cuadruple", t, 4, .8, 0, .6, .34); const int s = c.nextSym++;
    for (int i = 0; i < n; i++) { const double a = i * TAU / n; Attach q = nudo(1, 0); q.off = {n > 1 ? .7 * std::cos(a) : 0, n > 1 ? .7 * std::sin(a) : 0, 0}; const int p = c.add(tela, k, q, d, .8); P(c, p).sym = s; P(c, p).cfg.deployAlt = alto; } c.layout(); c.autoStage(); return c;
}
// La parte de una nave de serie que llega a Marte: lo que queda despues del ultimo separador bajo el escudo.
Craft cLlega(const char* id) { Craft c = nave(*fichaLejos(id)); c.layout(); for (size_t i = 0; i < c.parts.size(); i++) if (c.parts[i].def->type == PT::Decoupler && c.parts[i].parent >= 0 && P(c, c.parts[i].parent).def->type == PT::Shield) { c.remove((int)i); break; } c.layout(); int m = 99; for (auto& p : c.parts) if (p.stage > 0) m = minv(m, p.stage); for (auto& p : c.parts) if (p.stage > 0) p.stage -= m - 1; return c; }
}

PRUEBA(bajada_varios_paracaidas) { // con uno solo suelto, los otros la frenan de mas, el motor se apaga y se cae cuando la tela se desinfla
    listo({EARTH, MARS}); for (int n : {1, 2, 3}) for (BodyId b : {MARS, EARTH}) { const bool m = b == MARS; Bajada j; Vessel* s = j.suelta(cVarios(n, m ? "paracaidas_supersonico" : "paracaidas_nariz", m ? .8 : .7, m ? 6000 : 4000), b, 5 * DEG, m ? 20 * DEG : -60 * DEG, 5000, -90, 15); for (auto& p : s->parts) if (p.is(PT::Chute)) p.armed = true; const bool ok = j.corre(AP::Land, {}, 1500); j.cuenta(strf("%s, %d paracaidas", body(b).name[0], n).c_str()); s = j.v(); int abiertos = 0; if (s) for (auto& p : s->parts) abiertos += p.is(PT::Chute) && !p.dead; SI(ok); SI(j.roturas == 0); SI(j.toca < 2.5); SI(j.lado < 1.5); SI(abiertos == 0); }
}

PRUEBA(bajada_marte_lugar) { // antes caia a 92-202 km: la punteria se media en el horizonte del lugar y no en el de la nave, y nadie corregia la orbita de bajada
    listo({MARS}); struct C { double lat, lon, alt, inc, raan, u; }; for (C c : {C{10, 30, 250e3, 25, 40, 0}, C{18, 77, 300e3, 30, 200, 120}, C{0, 0, 400e3, 80, 90, 180}}) {
        Bajada j; dvec3 r, x; orbita(MARS, j.w.t, c.alt, c.inc * DEG, c.raan * DEG, c.u * DEG, r, x); j.pone(cLlega("marte_base"), MARS, r, x, fromTo(dvec3(0, 0, 1), normalize(x))); ApParams p; p.hasSite = true; p.site = geoDir(c.lat * DEG, c.lon * DEG); const bool ok = j.corre(AP::Land, p, 12 * 86400.); const double d = j.lejos(p.site); j.cuenta(strf("marte_base a %.0f,%.0f, a %.0f m", c.lat, c.lon, d).c_str()); SI(ok); SI(d < 300); SI(j.toca < 2.5); SI(j.lado < 3); SI(j.roturas == 0); SI(j.calor < 1); SI(j.queda() > 500); }
}

PRUEBA(bajada_empuje_minimo) { // el motor, aun al minimo, empuja mas que el peso: una sola frenada. Antes tocaba de costado hasta a 10,8 m/s
    listo({EARTH, MARS}); const Craft pr = cPropulsor(.025), is = cLlega("marte_isru"); struct C { bool marte, lugar; double viento, vh, az; };
    for (C c : {C{false, false, .3, 60, 3.9}, C{false, true, .7, 25, .7}, C{false, true, .3, 60, .7}, C{true, false, .7, 60, .7}, C{true, true, .3, 25, 3.9}, C{true, true, .7, 25, .7}, C{true, true, 0, 60, .7}}) {
        const double la = c.marte ? 5 * DEG : PATIO.lat, lo = c.marte ? 20 * DEG : PATIO.lon, alto = c.marte ? 5000 : 8000, vz = c.marte ? 90 : 200; Bajada j(c.viento); Vessel* s = j.suelta(c.marte ? is : pr, c.marte ? MARS : EARTH, la, lo, alto, -vz, c.vh, c.az, 9); for (auto& p : s->parts) if (p.is(PT::Chute)) p.armed = true; ApParams p; if (c.lugar) { const dvec3 d0 = geoDir(la, lo); const dmat3 E = enuBasis(d0); p.hasSite = true; p.site = normalize(d0 + (E.c[0] * std::sin(c.az) + E.c[1] * std::cos(c.az)) * (c.vh * alto / (vz + 40) * .8 / body(s->body).radius)); }
        const bool ok = j.corre(AP::Land, p, 900); j.cuenta(strf("%s, viento %.1f, %.0f m/s de costado%s", c.marte ? "Marte" : "propulsor", c.viento, c.vh, c.lugar ? ", con lugar" : "").c_str()); SI(ok); SI(j.lado < 2.5); SI(j.toca < 4); SI(j.roturas == 0); }
}

PRUEBA(bajada_meta_regreso) { // la meta de volver mira de donde viene la nave, a que velocidad toca y si se rompio algo
    listo({EARTH}); { Json m; std::string e; Goal g; SI(Json::parse("{\"tipo\": \"regreso\", \"n\": 1, \"a\": 14}", m, &e)); SI(goalLoad(m, g, &e, "marte")); SI(g.from == MARS); SI(goalText(g, 0).find("Marte") != std::string::npos && goalText(g, 1).find("Mars") != std::string::npos); SI(goalLoad(m, g)); SI(g.from == NO_BODY); SI(!goalLoad(m, g, &e, "pluton")); } { bool hay = false; for (auto& t : trabajos()) if (t.id == "volver") for (auto& g : t.metas) hay = hay || (g.k == GK::Home && g.from == MARS && g.a > 0); SI(hay); }
    Craft c; c.name = "Vuelta"; const int k = c.add("capsula_mono", -1, {}, 1.9, 1.7); P(c, k).cfg.crew = 1; const int t = c.add("paracaidas_nariz", k, nudo(1, 0), .7, .6); P(c, t).cfg.deployAlt = 3000; c.layout(); c.autoStage(); struct C { bool piso; double tope; bool rompe; int st; };
    for (C q : {C{true, 14, false, 1}, C{false, 14, false, 0}, C{true, 3, false, 2}, C{true, 14, true, 2}}) {
        Bajada j(0); Vessel* s = j.suelta(c, EARTH, PATIO.lat, PATIO.lon, 3000, -60, 0); s->been = q.piso ? 1u << MARS : 0; for (auto& p : s->parts) if (p.is(PT::Chute)) p.armed = true; Goal g; g.k = GK::Home; g.a = q.tope; g.from = MARS; Tracker T; T.begin({g}, c, j.w, j.id); bool roto = false; for (double t0 = j.w.t; j.w.t - t0 < 600 && !T.over && T.st[0] == 0;) { j.w.update(1 / 30.); if (q.rompe && !roto && s->fl.agl < 200) { roto = true; SimEvent e; e.type = Ev::Crush; e.vessel = j.id; j.w.events.push_back(e); } T.events(j.w); j.w.events.clear(); T.step(j.w, 1 / 30.); if (T.st[0] == 0 && s->rest && j.w.t - t0 > 400) break; }
        INFO("viene de Marte: %s, tope %.0f m/s%s: tocó a %.1f m/s, estado %d", q.piso ? "si" : "no", q.tope, q.rompe ? ", con una rotura" : "", T.val[0], T.st[0]); SI(T.st[0] == q.st); Tracker U; SI(U.load(T.save(), {g})); SI(U.st[0] == T.st[0]); }
}

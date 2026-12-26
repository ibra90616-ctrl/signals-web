// Quebracho: la nave gigante que vuelve entera. Se arma con las mismas funciones que usan las pruebas de la torre y de la caida de panza. Para regenerar el archivo: NAVES=1 INDICE=archivo ./build/pruebas entero_archivo
#pragma once
#include "panza.h"
#include "flota.h"
namespace ig {

inline Craft nQuebracho() {
    Craft c; GustoConjunto G; G.nave.carga = 0; const Conjunto k = conjunto(c, G); c.layout(); c.autoStage(); P(c, k.suelta).cfg.force = 2;
    const u32 ac = 0xc9ccd0, ro = 0x9a3b26, cr = 0xf1e9d8, ne = 0x17181c; const Lata liso{"liso", ac, ro, ne, .45f}, negro{"liso", 0x1c1d21, 0x3a3c42, ac, .35f}; pinta(c, liso);
    pinta(c, {k.n.nariz}, {"tope", ac, ro, ne, .4f}); pinta(c, {k.n.tanque}, {"letras_uno", ac, ro, cr, .5f}); pinta(c, {k.n.faldon, k.n.placa}, {"liso", ac, ro, ne, .6f}); pinta(c, k.n.flaps, {"base_oscura", ac, ro, ne, .4f}); pinta(c, k.n.losetas, negro); pinta(c, k.n.patas, negro); pinta(c, {k.anillo}, {"peligro", ac, ne, ro, .5f}); pinta(c, {k.tanque}, {"franjas_cinco", 0xd6d8db, ro, cr, .4f}); pinta(c, {k.suelta}, negro); pinta(c, {k.sat}, {"liso", 0xb8bcc4, 0x2a4a80, ne, .15f});
    for (size_t i = 0; i < c.parts.size(); i++) { CraftPart& p = c.parts[i]; const std::string& id = p.def->id; if (id == "interetapa") pinta(c, {(int)i}, {"franja", ac, ro, ne, .5f}); if (id == "rejilla_titanio" || id == "pasador_captura") pinta(c, {(int)i}, {"liso", 0x8d9096, ro, ne, .5f}); if (p.def->type == PT::Tank && p.L > 40) p.paint.soot = .12f; } return c;
}
inline const Ficha& fichaQuebracho() {
    static const Ficha F{"gigante_entero", "Quebracho", "Axebreaker", "gigantes", "gigantes",
        "No se tira nada. El propulsor de treinta y tres motores pega la vuelta solo y la torre lo ataja en el aire; la nave reparte cuarenta toneladas de satélites, entra de panza sobre las losetas y se para justo antes de tocar el suelo. Al subir elegí que la primera etapa vuelva a la base; en órbita, \"etapa\" abre la bodega y suelta la carga. Para volver, marcá un lugar en el mapa y pedí el aterrizaje automático: espera solo la vuelta que pasa cerca.",
        "Nothing gets thrown away. The thirty-three-engine booster turns around on its own and the tower catches it in mid-air; the ship hands out forty tonnes of satellites, comes in belly first on its tiles and stands up right before touching the ground. For the climb, choose to bring the first stage back to base; in orbit, \"stage\" opens the bay and releases the cargo. To come home, pick a spot on the map and ask for the automatic landing: it waits by itself for the orbit that passes close by.",
        nQuebracho, {"vuelve"}, {{}, 200e3, 26.1 * DEG, .16, "bajar"}}; return F;
}

// ---------- Banco del vuelo entero ----------
inline double lleva(const Vessel& v) { double k = 0; for (auto& p : v.parts) if (p.is(PT::Tank)) k += p.ox + p.fu; return k; }
// Lo que se va midiendo de cada pedazo en cada tramo.
struct Marca { double carga = 0, calor = 0, g = 0, q = 0; std::string floja, caliente; void mira(const Vessel& v) { g = maxv(g, v.fl.gload); q = maxv(q, v.fl.q); for (auto& p : v.parts) { if (p.load > carga) carga = p.load, floja = p.def->id; if (!p.is(PT::Engine) && p.T / p.def->Tmax > calor) calor = p.T / p.def->Tmax, caliente = strf("%s %.0f K", p.def->id.c_str(), p.T); } } };
struct Entero : Torre { // la nave es 'id'; el propulsor, desde que se suelta, 'pr'
    u32 pr = 0; Autopilot vu; Marca nave, prop; double tsep = 0, toca2 = 0, lado2 = 0; bool toco2 = false; Tracker tr; dvec3 losa = geoDir(25.978 * DEG, -97.168 * DEG); std::string falla;
    Entero(double viento) : Torre(viento) { if (Terrain::get().flatMask(EARTH, losa) < .999) Terrain::get().addFlat(EARTH, 25.978 * DEG, -97.168 * DEG, 120, 300); }
    // Parada arriba de la mesa, como en el juego.
    Vessel* despega(const Craft& c, const Ficha& f) { LaunchSite s; int modo = 0; if (!sitio(f.lugar, s, modo)) return nullptr; const dvec3 q = T->at({0, 0, 21}); dirGeo(q, s.lat, s.lon); s.alt = length(q) - body(EARTH).radius; Vessel* k = w.launch(c, s, modo); if (k) id = w.focus = k->id, t0 = w.t; return k; }
    Vessel* prop_() { return pr ? w.find(pr) : nullptr; }
    // Un cuadro: los dos pilotos, el mundo y las mediciones. Falso si se perdio la nave.
    bool cuadro(double dt) {
        Vessel* s = v(); Vessel* b = prop_(); if (s && ap.mode != AP::Off) ap.update(w, *s, dt); if (b && vu.mode != AP::Off) vu.update(w, *b, dt); w.update(dt); for (auto& e : w.events) if (e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Melt || e.type == Ev::Explode || e.type == Ev::Burst || e.type == Ev::StartFail) { roturas++; falla += strf(" [%.0f s: %d %s]", w.t - t0, (int)e.type, e.text.c_str()); } tr.events(w); tr.step(w, dt); w.events.clear(); s = v(); if (s) nave.mira(*s);
        if (!pr) for (auto& o : w.vessels) if (o->id != id && o->controllable() && !o->debris) { pr = o->id; tsep = w.t; ApParams q; q.site = losa; q.hasSite = true; vu.start(AP::Return, q, w, *o); }   // igual que en el juego: al soltarse, la primera etapa vuelve sola a la zona de aterrizaje; si tiene pasadores busca la torre
        if ((b = prop_())) { prop.mira(*b); if (!toco2) { if (b->nTouch) toco2 = true; else toca2 = -b->fl.vs, lado2 = b->fl.hs; } } return s != nullptr; }
    bool vuela(double tmax, const std::function<bool()>& sigue) { for (double h = w.t; w.t - h < tmax && sigue();) if (!cuadro(1 / 30.)) return false; return true; }
};

} // namespace ig

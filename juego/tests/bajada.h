// Banco para probar bajadas: pone una nave en el aire o en orbita, la maneja el piloto como en el juego y anota como llega. VER=1 muestra el relato.
#pragma once
#include "prueba.h"
#include "naves.h"
#include "sim/autopilot.h"
namespace ig {

struct Bajada {
    World w; u32 id = 0; Autopilot ap; double t0 = 0, toca = 0, lado = 0, gmax = 0, qmax = 0, carga = 0, calor = 0, giro = 0; int roturas = 0; std::string floja, caliente, ult; bool ver = std::getenv("VER") != nullptr, tocada = false;   // toca y lado: velocidad hacia abajo y de costado en el primer contacto; carga: la union mas exigida; calor: temperatura sobre el limite de la pieza mas caliente
    Bajada(double viento = .15) { w.t = hora(); w.wx.wind = viento; t0 = w.t; }
    Vessel* v() { return w.find(id); }
    Vessel* pone(const Craft& c, BodyId b, const dvec3& r, const dvec3& vel, const dquat& q, int etapa = 1) { Vessel* s = w.place(Vessel::fromCraft(c), b, r, vel, q); id = w.focus = s->id; s->stage = etapa; for (auto& p : s->parts) if (p.is(PT::Engine) && p.stage <= maxv(1, etapa)) p.active = true; t0 = w.t; return s; }
    // Sobre un punto del suelo, a 'alto' metros, bajando a vz y de costado a vh hacia el rumbo az (rad desde el norte), con la nariz para arriba.
    Vessel* suelta(const Craft& c, BodyId b, double lat, double lon, double alto, double vz, double vh, double az = PI / 2, int etapa = 1) { const dvec3 d = geoDir(lat, lon); const dmat3 E = enuBasis(d); const dquat Q = bodyRot(b, w.t); const dvec3 r = Q * d * (body(b).radius + Terrain::get().surfaceAlt(b, d) + alto), u = Q * d, h = Q * (E.c[0] * std::sin(az) + E.c[1] * std::cos(az)); return pone(c, b, r, cross(bodyOmega(b, w.t), r) + u * vz + h * vh, fromMat3(dmat3(cross(h, u), h, u)), etapa); }
    double lejos(const dvec3& sitio) { Vessel* s = v(); if (!s) return 1e9; return length(normalize(rotInv(bodyRot(s->body, w.t), s->r)) - normalize(sitio)) * body(s->body).radius; }
    bool mira() {
        for (auto& e : w.events) if (e.vessel == id && (e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Melt || e.type == Ev::Burst || e.type == Ev::Explode || e.type == Ev::ChuteTorn || e.type == Ev::EngineDamage)) { roturas++; if (ver) { const char* q = "?"; for (auto& o : w.vessels) for (auto& p : o->parts) if (p.uid == e.uid) q = p.def->id.c_str(); printf("     (%.1f) suceso %d en %s %.3g %s\n", e.t - t0, (int)e.type, q, (double)e.size, e.text.c_str()); } } w.events.clear();
        Vessel* s = v(); if (!s) return false; if (!tocada) { if (s->nTouch || s->fl.water) tocada = true; else { toca = -s->fl.vs; lado = s->fl.hs; giro = length(s->w) / DEG; } } gmax = maxv(gmax, s->fl.gload); qmax = maxv(qmax, s->fl.q); for (auto& p : s->parts) { if (p.load > carga) { carga = p.load; floja = strf("%s a los %.0f s", p.def->id.c_str(), w.t - t0); } const double k = p.T / p.def->Tmax; if (k > calor) { calor = k; caliente = strf("%s a los %.0f s, %.0f K", p.def->id.c_str(), w.t - t0, p.T); } } return true;
    }
    bool corre(AP m, const ApParams& p, double tmax, std::function<bool(Vessel&)> cada = {}) {
        Vessel* s = v(); if (!s) return false; ap.start(m, p, w, *s); const double h = w.t; double k = 1; while (w.t - h < tmax && !ap.done && !ap.failed) { k = minv(ap.warpHint(w, *s), w.maxWarp(*s) > 4 ? 1e6 : 4.); ap.update(w, *s, k / 30); if (ver) { std::string x; for (char ch : ap.msg[0]) if (!strchr("0123456789.-", ch)) x += ch; if (x != ult) { ult = x; printf("     (%.0f) %s\n", w.t - t0, ap.msg[0].c_str()); } } w.warp = maxv(1., k); w.update(1 / 30.); if (!mira()) return false; s = v(); if (cada && !cada(*s)) break; }
        w.warp = 1; return ap.done;
    }
    double queda() { double k = 0; if (Vessel* s = v()) for (auto& p : s->parts) if (p.is(PT::Tank)) k += p.ox + p.fu; return k; }
    void cuenta(const char* que) { INFO("%s: %s | toca a %.2f m/s y %.2f de costado, %.1f g, q %.1f kPa, union %.0f %% (%s), calor %.0f %% (%s), quedan %.0f kg, %d roturas", que, ap.msg[0].c_str(), toca, lado, gmax, qmax / 1e3, carga * 100, floja.c_str(), calor * 100, caliente.c_str(), queda(), roturas); }
};

} // namespace ig

#include "sim/llegada.h"
#include "sim/world.h"

namespace ig {

static bool solido(const VPart& p) { return p.is(PT::SolidL) || p.is(PT::SolidS) || p.is(PT::Hybrid) || p.is(PT::Escape); }
static bool vuelaSola(const Vessel& v) { // tiene mando y con que maniobrar
    if (!v.controllable()) return false; for (size_t i = 0; i < v.parts.size(); i++) { const VPart& p = v.parts[i]; if (p.dead) continue; if (p.is(PT::Rcs) && v.propLeft((int)i, propId(p.def->x["prop"].str())) > 1) return true; if (p.is(PT::Engine) && p.ign > 0 && v.propLeft((int)i, p.e.prop) > 1) return true; } return false;
}
Vessel comoLlega(const Craft& c, double dv, bool sola) {
    Vessel v = Vessel::fromCraft(c); if (v.parts.empty() || v.ws.nozzle >= 0) return v; const BurnPlan P = burnPlan(v); const double total = P.dv(); if (total < dv * .92 || P.st.empty()) return v; const double need = minv(dv, total * .985); double s = 0; const StageStat* a = nullptr; for (auto& k : P.st) { s += k.dv; if (s >= need) { a = &k; break; } } if (!a) return v;
    // Se sueltan las etapas de verdad, en un mundo aparte y con el acelerador en cero: asi se separan como en el vuelo.
    const int st = a->stage; const double usado = a->dv - (s - need), gasto = a->isp() > 0 ? a->m0 * (1 - std::exp(-usado / (a->isp() * 9.80665))) : 0; Vessel entera = v; for (auto& p : v.parts) if (solido(p) && !p.is(PT::Escape) && p.stage > 0 && p.stage <= st) { p.tb = p.s.tb; p.fu = 0; }
    World W; W.failures = false; const double R = body(EARTH).radius + 4e5; Vessel* q = W.place(std::move(v), EARTH, {R, 0, 0}, {0, std::sqrt(body(EARTH).mu / R), 0}, dquat()); const u32 id = q->id; q->ctl.thr = 0; q->ctl.sas = Sas::Off;
    auto sigue = [&] { if (q->stage >= q->stages) return false; q->ctl.thr = 0; W.stage(*q); for (int k = 0; k < 6; k++) W.advance(.05); W.events.clear(); q = W.find(id); return q && !q->parts.empty(); };
    while (q->stage < st) if (!sigue()) return entera;
    std::vector<int> on; double md = 0; for (size_t i = 0; i < q->parts.size(); i++) { const VPart& p = q->parts[i]; if (p.is(PT::Engine) && p.active && !p.dead) { on.push_back((int)i); md += p.cfg.thr * p.e.mdot(); } } for (int i : on) { VPart& p = q->parts[(size_t)i]; q->drawProp(i, p.e.prop, gasto * p.cfg.thr * p.e.mdot() / maxv(md, 1e-9)); if (p.ign > 1) p.ign -= 1; }
    if (sola) { const Vessel antes = *q; auto queda = [&] { for (auto& p : q->parts) if ((p.is(PT::Engine) || solido(p)) && p.stage > 0 && p.stage <= st) return true; return false; }; bool ok = true; for (int k = 0; k < 4 && queda() && ok; k++) ok = sigue(); if (!ok || queda() || !vuelaSola(*q)) { Vessel r = antes; r.massProps(true); return r; } }
    Vessel r = *q; r.ctl = Controls(); for (auto& p : r.parts) p.T = 290; r.massProps(true); return r;
}

} // namespace ig

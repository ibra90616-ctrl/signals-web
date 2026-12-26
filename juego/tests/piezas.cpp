#include "prueba.h"
#include "sim/parts.h"
using namespace ig;
static PartPhys de(const char* id, double D, double L, PartCfg c = {}, double D2 = 0) { Catalog::get().load(); const PartDef* d = Catalog::get().find(id); if (!d) fatal("no existe %s", id); return partPhys(*d, D, L, D2, c); }
PRUEBA(piezas_masas_reales) {
    PartCfg k; k.prop = P_RP1LOX; auto f9 = de("tanque_alli", 3.66, 41, k); INFO("Falcon 9 S1: propelente %.0f t, tanque %.1f t, pared %.1f mm", f9.prop / 1000, f9.dry / 1000, f9.wall * 1000); CERCA(f9.prop / 1000, 411, 30); SI(f9.dry > 6000 && f9.dry < 13000);
    auto sic = de("tanque_aluminio", 10.06, 30, k); INFO("S-IC: %.0f t, tanque %.0f t", sic.prop / 1000, sic.dry / 1000); CERCA(sic.prop / 1000, 2160, 250); SI(sic.dry > 45000 && sic.dry < 95000);
    k.prop = P_CH4LOX; auto sh = de("tanque_inox", 9, 60, k); INFO("Super Heavy: %.0f t, tanque %.0f t", sh.prop / 1000, sh.dry / 1000); CERCA(sh.prop / 1000, 3400, 350); SI(sh.dry > 55000 && sh.dry < 130000);
    k.prop = P_LH2LOX; auto et = de("tanque_descarte", 8.4, 46.9, k); INFO("Tanque externo: %.0f t, %.1f t seco", et.prop / 1000, et.dry / 1000); CERCA(et.prop / 1000, 735, 130); SI(et.dry > 18000 && et.dry < 40000);
    auto ce = de("tanque_globo", 3.05, 8.6, k); INFO("Centaur: %.1f t, %.0f kg", ce.prop / 1000, ce.dry); CERCA(ce.prop / 1000, 20.8, 4); auto fa = de("cofia", 5.2, 13.1); INFO("Cofia F9: %.0f kg", fa.dry); CERCA(fa.dry, 1900, 500);
}
PRUEBA(piezas_propelente_elegido) {   // cada tanque acepta lo que ofrece el taller y nada mas
    Catalog::get().load(); int n = 0; for (auto& d : Catalog::get().parts) { if (d.type != PT::Tank) continue; auto L = tankProps(d); SI(!L.empty()); for (int q : L) { PartCfg k; k.prop = q; SI(partPhys(d, d.d[2], d.l[2], 0, k).propId == q); n++; } }
    PartCfg k; auto a = de("tanque_hidracina", 1, 1.5, k); k.prop = P_MMHNTO; auto b = de("tanque_hidracina", 1, 1.5, k); SI(a.propId == P_N2H4 && b.propId == P_MMHNTO); INFO("%d combinaciones; hidracina %.0f kg, hipergolico %.0f kg", n, a.prop, b.prop); SI(b.prop > a.prop * 1.05);
    k.prop = P_LH2LOX; SI(de("tanque_xenon", .4, .5, k).propId == P_XE && de("tanque_hidracina", 1, 1.5, k).propId == P_N2H4);
}
PRUEBA(piezas_solidos) {
    Catalog::get().load(); auto* s = Catalog::get().find("acelerador_segmentado"); SolidSpec a = solidSpec(*s, 3.71, 38); INFO("SRB: %.0f t, %.1f MN medio, %.0f s", a.prop / 1000, a.It / a.tb / 1e6, a.tb); CERCA(a.prop / 1000, 500, 40); CERCA(a.It / a.tb / 1e6, 11, 1.6);
    for (const char* id : {"motor_c6", "motor_g80", "motor_m1939"}) { auto& q = Catalog::get().find(id)->sol; double I = 0, mx = 0; for (int i = 0; i < 4000; i++) { double t = q.tb * (i + .5) / 4000, f = solidThrust(q, t); I += f * q.tb / 4000; mx = maxv(mx, f); } INFO("%s: impulso %.1f de %.1f N s, maximo %.1f de %.1f N", id, I, q.It, mx, q.Fmax); CERCA(I / q.It, 1, .03); CERCA(mx / q.Fmax, 1, .12); CERCA(solidBurned(q, q.tb), 1, 1e-6); }
}
PRUEBA(piezas_motores) {
    Catalog::get().load(); auto& e = Catalog::get().find("motor_forja")->eng; INFO("Forja: SL %.0f kN, pe %.2f bar, gasto %.0f kg/s", (e.F - 101325 * e.areaEff()) / 1000, e.pe() / 1e5, e.mdot()); CERCA((e.F - 101325 * e.areaEff()) / 1000, 829, 20); CERCA(e.pe() / 1e5, .72, .25);
    auto m = designEngine(P_RP1LOX, Cycle::GasGen, 97, 16, .94, 1, .1); INFO("disenado tipo Merlin: %.0f kN, %.0f s vac, %.0f s nivel del mar, %.0f kg", m.F / 1000, m.isp, m.ispSl, m.mass); CERCA(m.isp, 311, 12); SI(m.F > 650e3 && m.F < 950e3); SI(m.mass > 330 && m.mass < 700);
    auto r = designEngine(P_CH4LOX, Cycle::FullFlow, 300, 34.3, 1.3, 1, .2); INFO("tipo Raptor: %.0f kN, %.0f s, %.0f s, %.0f kg", r.F / 1000, r.isp, r.ispSl, r.mass); CERCA(r.isp, 350, 15); CERCA(r.F / 1000, 2350, 350);
    auto h = designEngine(P_LH2LOX, Cycle::Staged, 206, 69, 2.3, 1, .17); INFO("tipo RS-25: %.0f kN, %.0f s, %.0f s, %.0f kg", h.F / 1000, h.isp, h.ispSl, h.mass); CERCA(h.isp, 452, 16); for (int n : {1, 3, 5, 9, 13, 33}) { auto v = engineSlots(n, 4.5, 1.3); double md = 1e9, mr = 0; for (size_t i = 0; i < v.size(); i++) { mr = maxv(mr, length(v[i])); for (size_t j = i + 1; j < v.size(); j++) md = minv(md, length(v[i] - v[j])); } INFO("%d motores: distancia minima %.2f m, radio %.2f", n, n > 1 ? md : 0, mr); SI((int)v.size() == n); if (n > 1) SI(md > 1.25); }
}

// Punta con puerta de carga y losetas que forran la piel.
#include "prueba.h"
#include "naves.h"
#include "torre.h"
using namespace ig;

namespace {
// Etapa de orbita con la bodega arriba: computadora y bateria abajo, y la carga parada en el piso sobre un adaptador y un separador.
Craft conBodega(double D = 9, double L = 17, bool satelite = true) {
    Craft c; const int n = c.add("nariz_carga", -1, {}, D, L), a = c.stack("anillo_instrumentos", n, true, D, .6); c.add("bateria_anillo", n, dentro(.1), 3, .4); const int t = tanque(c, "tanque_inox", a, true, P_CH4LOX, D, 12); c.stack("motor_centella_v", t, true);
    if (satelite) { const int k = c.stack("adaptador_carga", a, false, 5, 1.2, 2.4), s = c.stack("banda_marman", k, false, 2.4); c.stack("satelite_com", s, false); } c.layout(); c.autoStage(); return c;
}
}

PRUEBA(bodega_losetas) {
    listo(); Craft c; const int n = c.add("nariz_carga", -1, {}, 8, 20); Attach a = piel(3, -PI / 2); const int l = c.add("losetas_punta", n, a); const int t = c.stack("tanque_inox", n, true, 8, 30), m = c.add("escudo_losetas", t, piel(15, .7), 0, 30); c.layout();
    const CraftPart &N = P(c, n), &L = P(c, l), &T = P(c, t), &M = P(c, m); CERCA(L.D, 8, 1e-9); CERCA(L.L, 20, 1e-9); CERCA(length(L.pos - N.pos), 0, 1e-9); const dvec3 cara = L.rot * dvec3(0, -1, 0); INFO("losetas de punta miran a %.2f %.2f %.2f, %.0f kg", cara.x, cara.y, cara.z, L.ph.dry); CERCA(cara.y, -1, 1e-6);
    CERCA(M.D, 8, 1e-9); CERCA(length(M.pos - T.pos), 0, 1e-9); const dvec3 cm = M.rot * dvec3(0, -1, 0); CERCA(cm.x, std::cos(.7), 1e-6); CERCA(cm.y, std::sin(.7), 1e-6); SI(L.ph.dry > 300 && L.ph.dry < 6000);
    Vessel v = Vessel::fromCraft(c); for (auto& p : v.parts) if (losetas(*p.def)) { SI(p.g.kind == 6); SI(!p.shield); }
}
PRUEBA(bodega_abre) {
    listo(); World w; const Craft c = conBodega(); INFO("%zu piezas, %d etapas", c.parts.size(), c.stages()); const double r = body(EARTH).radius + 300e3; Vessel* v = w.place(Vessel::fromCraft(c), EARTH, {r, 0, 0}, {0, std::sqrt(body(EARTH).mu / r), 0}, dquat()); SI(v != nullptr); if (!v) return; const u32 id = v->id; int kn = -1, ks = -1, kd = -1; for (size_t i = 0; i < v->parts.size(); i++) { if (v->parts[i].is(PT::Nose)) kn = (int)i; if (v->parts[i].is(PT::Satellite)) ks = (int)i; if (v->parts[i].is(PT::Decoupler)) kd = (int)i; } SI(kn >= 0 && ks >= 0 && kd >= 0); if (kn < 0 || ks < 0 || kd < 0) return;
    SI(v->dentro(ks) == kn); SI(v->dentro(kd) == kn); SI(v->parts[(size_t)ks].shield); std::string es, en; w.state(*v, kn, &es, &en); INFO("estado: %s / %s", es.c_str(), en.c_str());
    SI(w.toggle(*v, kd)); double abre = 0, sale = 0; const double t0 = w.t; dvec3 eje; u32 sat = 0; int roto = 0; double cerca = 1e9;
    for (int i = 0; i < 90 * 30; i++) { w.update(1 / 30.); for (auto& e : w.events) roto += e.type == Ev::Break || e.type == Ev::Crush || e.type == Ev::Explode; w.events.clear(); v = w.find(id); if (!v) break; if (!abre) for (auto& p : v->parts) if (p.is(PT::Nose) && p.dep > .999) abre = w.t - t0;
        if (!sat) { for (auto& o : w.vessels) if (o->id != id) sat = o->id, sale = w.t - t0; if (sat) for (auto& p : v->parts) if (p.is(PT::Nose)) eje = v->q * (p.rot * dvec3(0, 1, 0)); } }
    Vessel* o = w.find(sat); SI(o != nullptr); v = w.find(id); if (!o || !v) return; const dvec3 dv = o->v - v->v, d = o->r - v->r; cerca = length(d); INFO("abre en %.1f s, suelta a los %.1f s; se va a %.2f m/s, %.2f por el eje de la puerta; a %.1f m; giros %.3f y %.3f rad/s; roturas %d", abre, sale, length(dv), dot(normalize(d), eje), cerca, length(v->w), length(o->w), roto);
    SI(abre > 5 && abre < 25); SI(sale >= abre - 1.); SI(dot(normalize(d), eje) > .97); SI(cerca > 25); SI(roto == 0); SI(length(v->w) < .02 && length(o->w) < .05);
    SI(w.toggle(*v, 0)); for (int i = 0; i < 20 * 30; i++) w.update(1 / 30.); v = w.find(id); SI(v && v->parts[0].dep < .001);
}
PRUEBA(bodega_aire) { // con viento fuerte no se abre, y si estaba abierta se cierra sola
    listo(); World w; const Craft c = conBodega(9, 17, false); const dvec3 d = geoDir(.4, .2); const double r = body(EARTH).radius + 9e3; const dvec3 u = bodyRot(EARTH, w.t) * d; Vessel* v = w.place(Vessel::fromCraft(c), EARTH, u * r, cross(bodyOmega(EARTH, w.t), u * r) + u * 260., fromTo(dvec3(0, 0, 1), u)); SI(v != nullptr); if (!v) return; const u32 id = v->id; for (int i = 0; i < 6; i++) w.update(1 / 30.); v = w.find(id); if (!v) return; INFO("q %.0f Pa", v->fl.q); SI(v->fl.q > 1500); SI(!w.toggle(*v, 0)); v->parts[0].want = 1; v->parts[0].dep = .6; for (int i = 0; i < 15 * 30; i++) { w.update(1 / 30.); v = w.find(id); if (!v) break; } SI(v && v->parts[0].dep < .6);
}

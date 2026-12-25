// Cohetes de prueba armados por codigo. Las dimensiones salen de vehiculos reales de la misma clase.
#pragma once
#include "sim/world.h"
#include "sim/stats.h"
namespace ig {

inline Attach dentro(double z, int nodo = 0) { Attach a; a.kind = AK::Inside; a.pn = nodo; a.off = {0, 0, z}; return a; }
inline Attach piel(double z, double az, double frac = .5) { Attach a; a.kind = AK::Surface; a.z = z; a.az = az; a.frac = frac; return a; }
inline Attach nudo(int pn, int cn) { Attach a; a.kind = AK::Stack; a.pn = pn; a.cn = cn; return a; }
inline CraftPart& P(Craft& c, int i) { return c.parts[(size_t)i]; }
inline int tanque(Craft& c, const char* id, int padre, bool abajo, Prop pr, double D, double L) { int t = c.stack(id, padre, abajo, D, L); P(c, t).cfg.prop = pr; return t; }
// Placa con n motores iguales colgados de ella. d: diametro que ocupa cada motor.
inline int motores(Craft& c, int padre, const char* mot, int n, double D, double L, double d, std::vector<int>* out = nullptr, double pared = 1) {
    int pl = c.stack("placa_motores", padre, true, D, L); P(c, pl).cfg.nc = n; P(c, pl).cfg.wall = pared; P(c, pl).D2 = d; int s = n > 1 ? c.nextSym++ : 0;
    for (int i = 0; i < n; i++) { int m = c.add(mot, pl, nudo(2 + i, 1)); P(c, m).sym = s; if (out) out->push_back(m); } return pl;
}
inline Craft cAgua(double carga = .33, double bar = 6) {
    Craft c; c.name = "Agua"; int b = c.add("botella_2000", -1, {}); P(c, b).cfg.water = carga; P(c, b).cfg.bar = bar; c.stack("boquilla_217", b, true); int p = c.stack("paracaidas_bolsa", b, false); c.stack("cono_botella", p, false); c.ring("aleta_coroplast", b, 4, .07, 0); c.layout(); int t = c.add("temporizador", p, piel(.05, 0)); P(c, t).cfg.delay = 4.6; c.layout(); c.autoStage(); return c;
}
inline Craft cAlfa(const char* mot) { // modelo chico de 25 mm
    Craft c; c.name = "Alfa"; int tb = c.add("tubo_carton", -1, {}, .025, .25); c.stack("ojiva_plastica", tb, false, .025, .07); c.ring("aleta_balsa", tb, 3, .035, 0, .045, .05); int sm = c.add("soporte_motor", tb, dentro(0), .0245); c.add(mot, sm, dentro(0)); c.add("paracaidas_modelo", tb, dentro(.17), .024); c.layout(); c.autoStage(); return c;
}
inline Craft cModeloG() { // tubo de 56 mm, aletas de contrachapado, motor G80 de 29 mm
    Craft c; c.name = "Ge"; int tb = c.add("tubo_carton", -1, {}, .056, .80); c.stack("ojiva_plastica", tb, false, .056, .22); c.ring("aleta_contrachapada", tb, 4, .06, 0, .075, .11); int sm = c.add("soporte_motor", tb, dentro(0), .054, .15); c.add("motor_g80", sm, dentro(0)); int ch = c.add("paracaidas_modelo", tb, dentro(.52), .05, .1); (void)ch; int l = c.add("lastre_arcilla", tb, dentro(.70), .05); P(c, l).cfg.mass = .12; c.layout(); c.autoStage(); return c;
}
// Alta potencia: tubo de fibra, bahia con altimetro, piloto en el apogeo y principal a 200 m.
inline Craft cAltaPotencia(const char* mot, double D, double L1, double L2, double aleta, int na, double lastre = 0, double grosor = 1) {
    Craft c; c.name = "Alta potencia"; int b = c.add("bahia_avionica", -1, {}, D, .25), mt = c.stack("tubo_fibra", b, true, D, L1), up = c.stack("tubo_fibra", b, false, D, L2); c.stack("nariz_vk", up, false, D, D * 5); const PartDef* md = Catalog::get().find(mot);
    int sm = c.add("soporte_motor", mt, dentro(0), minv(.11, D * .96), .2); c.add(mot, sm, dentro(0)); (void)md; for (int k : c.ring("aleta_g10", mt, na, aleta * .95, 0, aleta, aleta * 1.7)) P(c, k).cfg.wall = grosor; int dr = c.add("paracaidas_piloto_hp", mt, dentro(L1 - .2), D * .95, .15); P(c, dr).cfg.deployAlt = 0; int ma = c.add("paracaidas_principal_hp", up, dentro(.05), D * .95, .3); P(c, ma).cfg.deployAlt = 200; if (lastre > 0) { int l = c.add("contrapeso", up, dentro(L2 - .12), .1, .1); P(c, l).cfg.mass = lastre; }
    c.layout(); c.autoStage(); for (int k : {dr, ma}) P(c, k).stage = 0; return c;
}
// Sonda monoetapa de alcohol y oxigeno, clase V2: 1.65 m, ~12.8 t, 8.7 t de propelente, timones de chorro y aletas.
inline Craft cSonda() {
    Craft c; c.name = "Sonda"; int t = c.add("tanque_aluminio", -1, {}, 1.65, 4.75); P(c, t).cfg.prop = P_ETOHLOX; P(c, t).cfg.wall = 1.6; P(c, t).cfg.fill = .967; int bay = c.stack("contenedor", t, false, 1.65, 1.4); P(c, bay).cfg.mass = 0; int cp = c.stack("nucleo_sonda", bay, false, 1.65, .4); int nz = c.stack("nariz_ogival", cp, false, 1.65, 3.3); (void)nz; int lw = c.add("contrapeso", bay, dentro(.1), 1.2, .9); P(c, lw).cfg.mass = 2900;
    int sk = c.stack("seccion_reforzada", t, true, 1.65, 1.9); int m = c.stack("motor_propio", t, true, .83, 1.7); auto& q = P(c, m).cfg; q.prop = P_ETOHLOX; q.pc = 15; q.eps = 3.4; q.cycle = (int)Cycle::GasGen; q.nc = 1; c.ring("aleta_grande", sk, 4, 1.35, PI / 4, .95, 2.0); c.stack("timon_gases", m, true, .74, .3); c.layout(); c.autoStage(); return c;
}
// Lanzador de dos etapas de queroseno y oxigeno, clase 550 t, 3.66 m.
inline Craft cLanzador(double carga = 15000) {
    Craft c; c.name = "Lanzador"; const double D = 3.66; int cg = c.add("contrapeso", -1, {}, 2.2, 3); P(c, cg).cfg.mass = carga; int sp = c.stack("banda_marman", cg, true, 1.6, .15); int ad = c.stack("adaptador_carga", sp, true, 2.6, 1); int ai = c.stack("anillo_instrumentos", ad, true, D, .5); P(c, ad).D2 = 1.6;
    int t2 = tanque(c, "tanque_alli", ai, true, P_RP1LOX, D, 11.2); c.stack("motor_forja_v", t2, true); int s = c.stack("separador_neumatico", t2, true, D, .4); int in = c.stack("interetapa", s, true, D, 5.6); P(c, in).D2 = D;
    int t1 = tanque(c, "tanque_alli", in, true, P_RP1LOX, D, 39.5); std::vector<int> ms; int pl = motores(c, t1, "motor_forja", 9, D, .9, 1.05, &ms); (void)pl; int cf = c.add("cofia", ai, nudo(1, 0), 5.2, 13.1); (void)cf;
    for (int k = 0; k < 4; k++) { c.add("rcs_frio", in, piel(4.6, PI / 4 + k * PI / 2)); int r = c.add("rcs_frio", ai, piel(.25, PI / 4 + k * PI / 2)); if (k & 1) P(c, r).at.twist = PI / 2; } for (int k = 0; k < 2; k++) { int b = c.add("botella_nitrogeno", in, piel(3.6, k * PI)); P(c, b).D = .5; P(c, b).L = 1.1; b = c.add("botella_nitrogeno", ai, piel(.25, k * PI)); P(c, b).D = .35; P(c, b).L = .45; } c.layout(); c.autoStage(); return c;
}
// Chorros con su tanque alrededor de una pieza: n bloques de cuatro toberas y dos esferas de propelente.
inline void chorros(Craft& c, int padre, double z, int n, double D, double dt) { int s = c.nextSym++; for (int k = 0; k < n; k++) { int r = c.add("rcs_cuadruple", padre, piel(z, PI / 4 + k * TAU / n), D, D); P(c, r).sym = s; } int s2 = c.nextSym++; for (int k = 0; k < 2; k++) { int b = c.add("tanque_esferico", padre, piel(z, k * PI), dt, dt); P(c, b).cfg.prop = P_MMHNTO; P(c, b).sym = s2; } }
// Puntal entre la piel de una pieza y el costado de otra: refuerza la union del acelerador.
inline int puntal(Craft& c, int a, double z, double az, int b, const dvec3& tp, double D) { int k = c.add("puntal", a, piel(z, az), D); P(c, k).target = P(c, b).uid; P(c, k).tpos = tp; return k; }
// Acelerador lateral completo: separador, solido con nariz y puntales arriba y abajo.
inline std::vector<int> solidos(Craft& c, int padre, int n, double zs, double frac, double D, double L, double az0 = 0) {
    std::vector<int> o; int sp = c.nextSym++, sb = c.nextSym++, sn = c.nextSym++; for (int k = 0; k < n; k++) { int s = c.add("separador_radial", padre, piel(zs, az0 + k * TAU / n), 1.1, 2.8); P(c, s).sym = sp; Attach a; a.kind = AK::Side; a.pn = 2; a.frac = frac; int b = c.add("acelerador_segmentado", s, a, D, L); P(c, b).sym = sb; int nz = c.stack("nariz_acelerador", b, false, D, D * 1.3); P(c, nz).sym = sn; double az = az0 + k * TAU / n; for (double dz : {-6., 6.}) for (int m = -1; m <= 1; m += 2) puntal(c, padre, zs + dz, az + m * .5, b, {-D * .42, m * D * .25, frac * L + dz}, .22); o.push_back(b); } return o;
}
// Nucleo de hidrogeno con dos solidos laterales y etapa superior de expansor, clase 750 t.
inline Craft cPesado(double carga = 17000) {
    Craft c; c.name = "Pesado"; const double D = 5.4; int cg = c.add("contrapeso", -1, {}, 3, 3.5); P(c, cg).cfg.mass = carga; int sp = c.stack("banda_marman", cg, true, 2.2, .2); int ad = c.stack("adaptador_carga", sp, true, 4, 1.2); P(c, ad).D2 = 2.2; int ai = c.stack("anillo_instrumentos", ad, true, D, .6);
    int t2 = tanque(c, "tanque_criogenico", ai, true, P_LH2LOX, D, 4.6); c.stack("motor_boreal", t2, true); int s = c.stack("separador_neumatico", t2, true, D, .4); int in = c.stack("interetapa", s, true, D, 5.4); P(c, in).D2 = D;
    int t1 = tanque(c, "tanque_criogenico", in, true, P_LH2LOX, D, 24); motores(c, t1, "motor_helios", 1, D, 1.2, 2.5, nullptr, .35); solidos(c, t1, 2, 9, .52, 2.9, 26); c.add("cofia", ai, nudo(1, 0), D, 15); chorros(c, ai, .3, 4, .42, .6); c.layout(); c.autoStage(); return c;
}
// Gigante lunar de tres etapas, 2900-3000 t y mas de 100 m.
inline Craft cGigante(double carga = 46000) {
    Craft c; c.name = "Gigante"; const double D = 10.1, d = 6.6; int cg = c.add("contrapeso", -1, {}, 4, 6); P(c, cg).cfg.mass = carga; int sp = c.stack("banda_marman", cg, true, 3, .25); int ad = c.stack("adaptador_carga", sp, true, 5, 1.6); P(c, ad).D2 = 3; int ai = c.stack("anillo_instrumentos", ad, true, d, .9);
    int t3 = tanque(c, "tanque_criogenico", ai, true, P_LH2LOX, d, 9.9); c.stack("motor_nevada", t3, true); int s3 = c.stack("separador_piro", t3, true, d, .4); int i3 = c.stack("interetapa", s3, true, D, 5.8); P(c, i3).D2 = d;
    int t2 = tanque(c, "tanque_criogenico", i3, true, P_LH2LOX, D, 17.5); int pl = motores(c, t2, "motor_nevada", 5, D, 1.1, 2.1, nullptr, .3); int s2 = c.stack("separador_piro", pl, true, D, .4); int i2 = c.stack("interetapa", s2, true, D, 5.6); P(c, i2).D2 = D;
    int t1 = tanque(c, "tanque_aluminio", i2, true, P_RP1LOX, D, 28.2); motores(c, t1, "motor_coloso", 5, D, 2.2, 3.8); c.ring("aleta_grande", t1, 4, 2, PI / 4, 2.6, 4.5); c.add("cofia", ai, nudo(1, 0), d, 24); chorros(c, ai, .45, 4, .6, 1.0); c.layout(); c.autoStage(); return c;
}
// Superpesado de metano con 33 motores abajo y nave de acero arriba, 5000 t y 120 m.
inline Craft cSuperpesado(double carga = 100000) {
    Craft c; c.name = "Superpesado"; const double D = 9; int cab = c.add("contenedor", -1, {}, D, 9); P(c, cab).cfg.mass = 0; int cg = c.add("contrapeso", cab, dentro(1), 6, 6); P(c, cg).cfg.mass = carga; int nz = c.stack("nariz_acero", cab, false, D, 13); (void)nz; int ai = c.stack("anillo_instrumentos", cab, true, D, .6);
    int t2 = tanque(c, "tanque_inox", ai, true, P_CH4LOX, D, 27); int pl = c.stack("placa_motores", t2, true, D, 1.2); P(c, pl).cfg.nc = 6; P(c, pl).cfg.wall = .45; P(c, pl).D2 = 2.45; for (int k = 0; k < 6; k++) c.add(k & 1 ? "motor_centella" : "motor_centella_v", pl, nudo(2 + k, 1)); int s2 = c.stack("anillo_caliente", pl, true, D, 1.8); int i2 = c.stack("interetapa", s2, true, D, 4.2); P(c, i2).D2 = D;
    int t1 = tanque(c, "tanque_inox", i2, true, P_CH4LOX, D, 63); P(c, t1).cfg.press = P(c, t2).cfg.press = 6; P(c, t1).cfg.wall = 1.4; motores(c, t1, "motor_centella", 33, D, 1.6, 1.3); chorros(c, ai, .3, 4, 1.2, 1.6); c.ring("rejilla_titanio", i2, 4, 2, PI / 4, 2.6, 2.6); c.layout(); c.autoStage(); return c;
}
// Capsula de cuatro tripulantes con escudo ablativo, paracaidas piloto y principales.
inline Craft cCapsula(bool escudo = true, double alPiloto = 7500, double alPrincipal = 3000) {
    Craft c; c.name = "Capsula"; int cap = c.add("capsula_trio", -1, {}, 4, 3.4); if (escudo) c.stack("escudo_ablativo", cap, true, 4, .6); int m = c.stack("paracaidas_principal", cap, false, 1, .9); P(c, m).cfg.deployAlt = alPrincipal; int d = c.stack("paracaidas_piloto", m, false, .6, .7); P(c, d).cfg.deployAlt = alPiloto; c.layout(); c.autoStage(); return c;
}
// Modulo lunar de dos etapas, 14-15 t: descenso regulable con cuatro patas y etapa de ascenso con dos tripulantes.
inline Craft cLunar() {
    Craft c; c.name = "Modulo lunar"; int cab = c.add("cabina_alunizaje", -1, {}, 4.2, 2.6); int ta = tanque(c, "tanque_aluminio", cab, true, P_MMHNTO, 2.4, .62); c.stack("motor_despegue_lunar", ta, true); c.stack("puerto_acople", cab, false, 1.0, .3);
    int s = c.stack("separador_piro", cab, true, 4.0, .35), f = c.stack("seccion_reforzada", s, true, 4.0, 1.65), td = tanque(c, "tanque_aluminio", f, true, P_MMHNTO, 4.0, .92); int m = c.stack("motor_seda", td, true); P(c, m).at.off = {0, 0, 1.0}; c.ring("pata_lunar", td, 4, .3, PI / 4, 3.5, 4.1); c.layout(); c.autoStage(); return c;
}
// Terreno y sitio de pruebas: dos plataformas planas en la costa.
inline void listo(std::initializer_list<BodyId> otros = {}) { Catalog::get().load(); auto& T = Terrain::get(); static bool plano = false; if (!plano) { plano = true; if (!T.ready(EARTH)) T.load(EARTH); T.addFlat(EARTH, 28.6 * DEG, -80.8 * DEG, 400, 900, 4); T.addFlat(EARTH, 28.6 * DEG, -80.62 * DEG, 400, 900, 5); } for (BodyId b : otros) if (!T.ready(b)) T.load(b); }
static const LaunchSite PATIO{EARTH, 28.6 * DEG, -80.8 * DEG};
inline double hora(int h = 16) { return dateToTime({2026, 6, 1, h, 0, 0}); }
inline int cuenta(const World& w, Ev t, size_t desde = 0) { int n = 0; for (size_t i = desde; i < w.events.size(); i++) n += w.events[i].type == t; return n; }
inline const SimEvent* primero(const World& w, Ev t, size_t desde = 0) { for (size_t i = desde; i < w.events.size(); i++) if (w.events[i].type == t) return &w.events[i]; return nullptr; }
inline bool sano(const World& w) { for (auto& v : w.vessels) if (!std::isfinite(length2(v->r) + length2(v->v) + length2(v->w) + v->q.w + v->mass)) return false; return true; }
} // namespace ig

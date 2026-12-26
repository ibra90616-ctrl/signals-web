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
// Lo que necesita una primera etapa para volver: rejillas y chorros de gas frio arriba, computadora propia y cuatro patas. in: interetapa o tapa de arriba, zi: altura de las rejillas; t1: tanque, zp: altura de las patas.
inline void equipoVuelta(Craft& c, int in, double zi, int t1, double zp, double az = PI / 4) {
    c.ring("rejilla_titanio", in, 4, zi, az, 1.6, 2.0); c.ring("pata_mediana", t1, 4, zp, az + PI / 4, 1.8, 8.5); int s = c.nextSym++, s2 = c.nextSym++; for (int k = 0; k < 4; k++) { int r = c.add("rcs_frio", in, piel(zi - 1, az + PI / 4 + k * PI / 2), .6, .6); P(c, r).sym = s; } for (int k = 0; k < 4; k++) { int b = c.add("botella_nitrogeno", in, piel(zi - 2.2, az + PI / 4 + k * PI / 2)); P(c, b).D = .6; P(c, b).L = 1.5; P(c, b).sym = s2; } int cp = c.add("computadora_vuelo", in, dentro(zi - .6)); P(c, cp).D = .5; P(c, cp).L = .35; int bt = c.add("bateria_litio", in, dentro(zi - 1.4)); (void)bt;
}
// Primera etapa sola, con una tapa en lugar de la segunda: vuelos de prueba del regreso.
inline Craft cPropulsor(double lleno = 1) {
    Craft c; c.name = "Propulsor"; const double D = 3.66; int na = c.add("nariz_ogival", -1, {}, D, 5); int in = c.stack("interetapa", na, true, D, 5.6); P(c, in).D2 = D; int t1 = tanque(c, "tanque_alli", in, true, P_RP1LOX, D, 39.5); P(c, t1).cfg.fill = lleno; motores(c, t1, "motor_forja", 9, D, .9, 1.05); equipoVuelta(c, in, 4.4, t1, 2.9); c.layout(); c.autoStage(); return c;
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
// Aterrizador robot de patas: mando, propelente hipergolico, un motor regulable y chorros. L: largo del tanque.
inline Craft cPosador(double L = 2.2, double carga = 300, const char* mot = "motor_seda") {
    Craft c; c.name = "Aterrizador"; int n = c.add("nucleo_sonda", -1, {}, 2.0, .45); int t = tanque(c, "tanque_aluminio", n, true, P_MMHNTO, 2.4, L); int m = c.stack(mot, t, true); P(c, m).at.off = {0, 0, .9}; c.ring("pata_lunar", t, 4, .3, PI / 4, 3.2, 3.8); c.ring("rcs_cuadruple", t, 4, L - .4, 0, .8, .34); c.ring("panel_ala", t, 2, L * .6, PI / 2, 1.4, 1.2); if (carga > 0) { int k = c.add("contrapeso", n, dentro(.1), .8, .3); P(c, k).cfg.mass = carga; } c.layout(); c.autoStage(); return c;
}
// Remolcador orbital: mando, ruedas de reaccion, propelente hipergolico para trasvasar, chorros en los dos extremos y boca adelante.
inline Craft cRemolque(double lleno = 1) {
    Craft c; c.name = "Remolcador"; int n = c.add("nucleo_sonda", -1, {}, 2.4, .5); c.stack("puerto_acople", n, false, 1.4, .35); int w = c.stack("rueda_reaccion_m", n, true, 2.4, .35); int t = tanque(c, "tanque_aluminio", w, true, P_MMHNTO, 2.4, 2.2); P(c, t).cfg.fill = lleno; int s = c.stack("faldon", t, true, 2.4, .5); (void)s; c.stack("motor_alba", t, true, 1.1); c.ring("rcs_cuadruple", t, 4, .3, PI / 4); c.ring("rcs_cuadruple", t, 4, 1.9, PI / 4); c.ring("panel_ala", t, 2, 1.1, 0, 1.6, 1.4); c.layout(); c.autoStage(); return c;
}
inline Craft cModulo(const char* id = "habitat", double L = 7) { Craft c; c.name = "Modulo"; int h = c.add(id, -1, {}, 4.4, L); c.stack("puerto_acople", h, false, 1.4, .35); c.stack("puerto_acople", h, true, 1.4, .35); c.layout(); c.autoStage(); return c; }
// Estacion de clase internacional: 109 m de viga, modulos presurizados en cruz, ocho alas solares y varias bocas libres. 'equipo' son los bastidores, repuestos y provisiones que lleva adentro cada tramo.
inline Craft cEstacion() {
    Craft c; c.name = "Estacion"; const double D = 4.4; auto cara = [&](const char* id, int padre, int pn, double d, double l) { return c.add(id, padre, nudo(pn, 0), d, l); }; auto boca = [&](int padre, int pn) { return cara("puerto_acople", padre, pn, 1.4, .35); }; auto equipo = [&](int padre, double z, double kg, double d = 2.6) { int k = c.add("contrapeso", padre, dentro(z), d, d * .9); P(c, k).cfg.mass = kg; };
    int u = c.add("nodo_multiple", -1, {}, D, 5.5), lab = c.stack("laboratorio", u, false, D, 8.5), arm = c.stack("nodo_multiple", lab, false, D, 6.7), fr = c.stack("adaptador", arm, false, D, 1.6); P(c, fr).D2 = 2; c.stack("puerto_acople", fr, false, 1.4, .35); int col = cara("laboratorio", arm, 2, D, 6.9), ki = cara("laboratorio", arm, 4, D, 11.2); boca(arm, 5); equipo(lab, 3, 13000); equipo(col, 2, 9500); equipo(ki, 4, 14000); equipo(arm, 2, 7000); equipo(u, 1.5, 6000);
    int tra = cara("nodo_multiple", u, 5, D, 6.7); boca(tra, 1); c.add("cupula", tra, nudo(2, 0), 2.95, 1.5); equipo(tra, 2, 12000); int alm = cara("habitat", tra, 4, D, 6.6); equipo(alm, 2, 9000); int esc = cara("esclusa", u, 2, 3.6, 5.5); equipo(esc, 1.5, 3500, 2); int per = cara("habitat", u, 4, D, 6.6); boca(per, 1); equipo(per, 2, 9000);
    int za = c.stack("habitat", u, true, 4.1, 12.5), nz = c.stack("nodo_multiple", za, true, 4.1, 4.1), zv = c.stack("habitat", nz, true, 4.1, 13), na = cara("laboratorio", nz, 5, 4.2, 13); boca(na, 1); boca(nz, 2); boca(nz, 4); c.stack("puerto_acople", zv, true, 1.4, .35); equipo(za, 7, 8000, 2.2); equipo(zv, 5, 8500, 2.2); equipo(na, 5, 9000, 2.2);
    int s0 = cara("viga_celosia", u, 3, 3, 3.6), nv = c.stack("nodo_multiple", s0, false, D, D); equipo(nv, 1, 9000); for (int l = 0; l < 2; l++) { // la viga: cinco tramos por lado; radiadores y giroscopos adentro, alas solares en las puntas
        int p = nv; const double Ls[5] = {13.7, 13.7, 3.4, 11.2, 10.3}; for (int k = 0; k < 5; k++) { p = k ? c.stack("viga_celosia", p, false, D, Ls[k]) : cara("viga_celosia", p, l ? 4 : 2, D, Ls[k]); equipo(p, Ls[k] * .4, k < 2 ? 12000 : k == 2 ? 1500 : 11000); if (k < 2) for (int a = 0; a < 2; a++) c.add("radiador_ala", p, piel(4 + a * 5.5, PI / 2), 3.4, 3); if (k == 0) for (int a = 0; a < 2; a++) c.add("giroscopio_cmg", p, dentro(1.2 + a * 9.5), 2.2, 1); if (k >= 3) for (int a = 0; a < 2; a++) c.add("panel_gigante", p, piel(5.2, a * PI), 8.5, 2.125); if (k >= 3) for (int a = 0; a < 2; a++) c.add("bateria_anillo", p, dentro(1.2 + a * 7), 2.4, .5); } }
    c.add("nucleo_sonda", za, dentro(3), 2, .4); c.ring("rcs_cuadruple", zv, 4, 1.2, PI / 4, .5, .5); { int s = c.nextSym++; for (int k = 0; k < 4; k++) { int b = c.add("tanque_esferico", zv, piel(3 + (k & 1) * 1.6, k < 2 ? 0 : PI), 1.2, 1.2); P(c, b).cfg.prop = P_MMHNTO; P(c, b).sym = s; } } c.ring("rcs_cuadruple", arm, 4, 3, PI / 4, .5, .5); for (int k = 0; k < 2; k++) { int b = c.add("tanque_esferico", arm, piel(1.2, PI / 4 + k * PI), .8, .8); P(c, b).cfg.prop = P_MMHNTO; }
    c.ring("antena_parabolica", s0, 2, 1.8, 0, 1.4, 1.2); c.ring("baliza_luz", zv, 4, 11, 0); c.ring("baliza_luz", arm, 2, 6, 0); c.ring("escalera", lab, 2, 4, PI / 3, .45, 6); c.ring("escalera", za, 2, 6, PI / 3, .45, 8); c.ring("camara_bordo", nv, 4, 2, PI / 4); c.ring("panel_fijo", za, 2, 9, PI / 2, 2, 3); c.ring("antena_latigo", zv, 3, 12, 0); c.ring("foco", arm, 2, .5, PI / 3); c.ring("rastreador_estrellas", s0, 2, 3, PI / 2); c.ring("transmisor", lab, 2, 1, 0); c.ring("antena_parche", za, 4, 2, PI / 4); c.ring("radiador_fijo", zv, 4, 7, PI / 4, 1.6, 4); c.layout(); for (auto& p : c.parts) p.stage = 0; return c;
}
// Orbita circular con inclinacion dada (respecto del ecuador) y argumento de latitud u.
inline void orbita(BodyId b, double t, double alt, double inc, double raan, double u, dvec3& r, dvec3& v) { const Body& B = body(b); dquat Q = bodyRot(b, t); dquat P0 = Q * dquat::axisAngle({0, 0, 1}, -std::fmod(B.spin() * t, TAU)); double R = B.radius + alt, V = circularV(B.mu, R); dvec3 n = dquat::axisAngle({0, 0, 1}, raan) * dvec3(1, 0, 0), h = dquat::axisAngle(n, inc) * dvec3(0, 0, 1), m = cross(h, n); r = P0 * (n * std::cos(u) + m * std::sin(u)) * R; v = P0 * (m * std::cos(u) - n * std::sin(u)) * V; }
// Terreno y sitio de pruebas: dos plataformas planas en la costa.
inline void listo(std::initializer_list<BodyId> otros = {}) { Catalog::get().load(); auto& T = Terrain::get(); static bool plano = false; if (!plano) { plano = true; if (!T.ready(EARTH)) T.load(EARTH); T.addFlat(EARTH, 28.6 * DEG, -80.8 * DEG, 400, 900, 4); T.addFlat(EARTH, 28.6 * DEG, -80.62 * DEG, 400, 900, 5); } for (BodyId b : otros) if (!T.ready(b)) T.load(b); }
static const LaunchSite PATIO{EARTH, 28.5912 * DEG, -80.8362 * DEG};
inline double hora(int h = 16) { return dateToTime({2026, 6, 1, h, 0, 0}); }
inline int cuenta(const World& w, Ev t, size_t desde = 0) { int n = 0; for (size_t i = desde; i < w.events.size(); i++) n += w.events[i].type == t; return n; }
inline const SimEvent* primero(const World& w, Ev t, size_t desde = 0) { for (size_t i = desde; i < w.events.size(); i++) if (w.events[i].type == t) return &w.events[i]; return nullptr; }
inline bool sano(const World& w) { for (auto& v : w.vessels) if (!std::isfinite(length2(v->r) + length2(v->v) + length2(v->w) + v->q.w + v->mass)) return false; return true; }
} // namespace ig

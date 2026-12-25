// Naves de serie: se arman por codigo, se vuelan con las metas de sus trabajos y se guardan en datos/naves (ver flota.cpp). Para regenerar los archivos: NAVES=1 ./build/pruebas flota_archivos
#pragma once
#include "naves.h"
#include "sim/goals.h"
#include "sim/autopilot.h"
namespace ig {

// Como se vuela: nada (sube solo), etapas a mano a esas horas (segundos desde el despegue) o piloto automatico hasta una orbita.
struct Receta { std::vector<double> etapas; double alt = 0, inc = NAN, reserva = 0; const char* luego = ""; };
struct Ficha { const char *id, *es, *en, *cat, *lugar, *nota, *nota_en; std::function<Craft()> arma; std::vector<const char*> trabajos; Receta r; };

// ---------- Pintura ----------
struct Lata { const char* d; u32 a, b, c; float gasto; };
// Pinta todo con el mismo esquema; cada pieza queda gastada un poco distinto, como en un cohete armado en casa.
inline void pinta(Craft& c, const Lata& l, float mugre = 0) { for (auto& p : c.parts) { p.paint.design = l.d; p.paint.c[0] = l.a; p.paint.c[1] = l.b; p.paint.c[2] = l.c; p.paint.wear = (float)clampv(l.gasto + .16 * (hash01(hash3(p.uid, 5, 11)) - .5), .04, 1.); p.paint.soot = mugre; } }
inline void pinta(Craft& c, std::initializer_list<int> v, const Lata& l) { for (int i : v) if (i >= 0) { auto& p = P(c, i); p.paint.design = l.d; p.paint.c[0] = l.a; p.paint.c[1] = l.b; p.paint.c[2] = l.c; p.paint.wear = (float)clampv(l.gasto + .16 * (hash01(hash3(p.uid, 5, 11)) - .5), .04, 1.); } }
inline void pinta(Craft& c, const std::vector<int>& v, const Lata& l) { for (int i : v) pinta(c, {i}, l); }
// Aletas alternadas de dos colores.
inline void aletas(Craft& c, const std::vector<int>& v, const Lata& l, u32 otro) { for (size_t i = 0; i < v.size(); i++) { Lata q = l; if (i & 1) std::swap(q.a, otro); pinta(c, {v[i]}, q); if (i & 1) std::swap(q.a, otro); } }
inline int arcilla(Craft& c, int padre, double z, double kg, double D = .07) { int l = c.add("lastre_arcilla", padre, dentro(z), D); P(c, l).cfg.mass = kg; return l; }

// ---------- El patio: botellas, agua y aire ----------
inline Craft nAguaPrimera() {
    Craft c; int b = c.add("botella_2000", -1, {}); P(c, b).cfg.water = .33; P(c, b).cfg.bar = 5; c.stack("boquilla_217", b, true); int n = c.stack("cono_papel", b, false, .108, .24); auto f = c.ring("aleta_carton", b, 3, .035, 0, .15, .14); arcilla(c, n, .03, .07, .08); c.layout(); c.autoStage(); pinta(c, {"liso", 0xb9d7e6, 0xffffff, 0xd9a441, .55f}); pinta(c, {n}, {"espiral_fina", 0xf2efe6, 0xc8321e, 0x1c1c20, .4f}); pinta(c, f, {"liso", 0xc9a06a, 0x8a6236, 0x2a2018, .7f}); return c;
}
inline Craft nAguaParacaidas() {
    Craft c; int b = c.add("botella_2000", -1, {}); P(c, b).cfg.water = .33; P(c, b).cfg.bar = 4.5; c.stack("boquilla_217", b, true); int p = c.stack("paracaidas_bolsa", b, false), n = c.stack("cono_botella", p, false); auto f = c.ring("aleta_carton", b, 4, .035, 0, .12, .14); arcilla(c, n, .02, .03, .08); c.layout(); int t = c.add("temporizador", p, piel(.06, PI / 4)); P(c, t).cfg.delay = 5.2; c.layout(); c.autoStage();
    pinta(c, {"liso", 0xd0281c, 0xf4efe2, 0x1c1c20, .4f}); pinta(c, {b}, {"franja", 0xd0281c, 0xf4efe2, 0x1c1c20, .45f}); pinta(c, {n}, {"tope", 0xd0281c, 0xf4efe2, 0x1c1c20, .35f}); pinta(c, f, {"liso", 0xc42a1a, 0xf4efe2, 0x1c1c20, .6f}); pinta(c, {t}, {"liso", 0xf0ece0, 0x202024, 0xd0281c, .5f}); return c;
}
inline Craft nAguaCamara() {
    Craft c; int b = c.add("botella_2000", -1, {}); P(c, b).cfg.water = .33; P(c, b).cfg.bar = 5.5; c.stack("boquilla_217", b, true); int p = c.stack("paracaidas_bolsa", b, false), n = c.stack("cono_botella", p, false); auto f = c.ring("aleta_carton", b, 4, .035, PI / 4, .12, .14); arcilla(c, n, .02, .02, .08); c.layout(); int t = c.add("temporizador", p, piel(.06, 0)), k = c.add("camara_mini", p, piel(.05, PI)); P(c, t).cfg.delay = 3.6; c.layout(); c.autoStage();
    pinta(c, {"liso", 0x2f78b8, 0xf4f1e8, 0xe8b02a, .45f}); pinta(c, {b}, {"ondas", 0x9fc8de, 0x2f78b8, 0xf4f1e8, .5f}); pinta(c, {n}, {"diana", 0xf4f1e8, 0x2f78b8, 0x1c1c20, .4f}); aletas(c, f, {"liso", 0xe8b02a, 0x2f78b8, 0xf4f1e8, .6f}, 0x2f78b8); pinta(c, {k}, {"liso", 0x202024, 0x404048, 0xc02018, .3f}); return c;
}
inline Craft nAguaHuevo() {
    Craft c; int b = c.add("botella_2000", -1, {}); P(c, b).cfg.water = .32; P(c, b).cfg.bar = 9; c.stack("boquilla_217", b, true); int p = c.stack("paracaidas_bolsa", b, false), h = c.stack("capsula_huevo", p, false), n = c.stack("cono_botella", h, false); auto f = c.ring("aleta_carton", b, 3, .035, 0, .13, .14); c.layout(); int t = c.add("temporizador", p, piel(.06, PI / 3)); P(c, t).cfg.delay = 4.0; c.layout(); c.autoStage();
    pinta(c, {"liso", 0xf6e7b4, 0xe2762a, 0x3a2a1c, .4f}); pinta(c, {b}, {"vaca", 0xf7f2e4, 0xe0a24a, 0x3a2a1c, .45f}); pinta(c, {n}, {"tope", 0xf7f2e4, 0xe2762a, 0x3a2a1c, .35f}); pinta(c, {h}, {"liso", 0xf6e7b4, 0xe2762a, 0x3a2a1c, .3f}); pinta(c, f, {"liso", 0xe2762a, 0xf6e7b4, 0x3a2a1c, .6f}); return c;
}
inline Craft nAguaRecord() {
    Craft c; int b = c.add("botella_1500", -1, {}); int k = c.stack("acople_botella", b, false), a = c.stack("botella_1500", k, false); for (int i : {b, a}) { P(c, i).cfg.water = .30; P(c, i).cfg.bar = 9; } c.stack("boquilla_217", b, true); int n = c.stack("cono_papel", a, false, .088, .22); auto f = c.ring("aleta_carton", b, 4, .08, 0, .09, .16); arcilla(c, n, .05, .035, .06); c.layout(); c.autoStage();
    pinta(c, {"liso", 0x26262c, 0xf0c020, 0xd02818, .4f}); pinta(c, {b}, {"peligro", 0xf0c020, 0x1e1e22, 0xd02818, .5f}); pinta(c, {a}, {"liso", 0xf0c020, 0x1e1e22, 0xd02818, .45f}); pinta(c, {n}, {"espiral", 0xf0c020, 0x1e1e22, 0xd02818, .35f}); pinta(c, f, {"liso", 0x26262c, 0xf0c020, 0xd02818, .6f}); return c;
}

// ---------- El club: carton, balsa y polvora ----------
// Modelo de tubo de carton: D diametro, L largo del tubo, na aletas de cuerda s; el motor va en un soporte adentro del tubo.
struct Modelo { double D = .025, L = .3, nariz = .1; int na = 3; double s = .05, cuerda = .06; const char *mot = "motor_c6", *aleta = "aleta_balsa", *punta = "ojiva_plastica"; double chD = .024, chL = .05, chZ = .17, lastre = 0; };
struct Hecho { int tubo = -1, nariz = -1, motor = -1, tela = -1; std::vector<int> al; };
inline Hecho modelo(Craft& c, const Modelo& m) {
    Hecho h; h.tubo = c.add("tubo_carton", -1, {}, m.D, m.L); h.nariz = c.stack(m.punta, h.tubo, false, m.D, m.nariz); h.al = c.ring(m.aleta, h.tubo, m.na, m.cuerda * .62, 0, m.s, m.cuerda); double dm = Catalog::get().find(m.mot)->d[2], lm = Catalog::get().find(m.mot)->l[2]; int sm = c.add("soporte_motor", h.tubo, dentro(0), clampv(m.D * .97, .02, .11), lm); h.motor = c.add(m.mot, sm, dentro(0)); (void)dm; h.tela = c.add("paracaidas_modelo", h.tubo, dentro(m.chZ), m.chD, m.chL); if (m.lastre > 0) arcilla(c, h.nariz, .012, m.lastre, clampv(m.D * .8, .03, .12)); c.add("guia_lanzamiento", h.tubo, piel(m.L * .45, PI / m.na)); return h;
}
inline Craft nModeloA() { Craft c; auto h = modelo(c, {.034, .30, .10, 3, .05, .06, "motor_c6", "aleta_balsa", "ojiva_plastica", .030, .04, .19, .005}); c.layout(); c.autoStage(); pinta(c, {"liso", 0xf2f0e8, 0xc8281e, 0x1c1c20, .35f}); pinta(c, {h.tubo}, {"franjas_dos", 0xf2f0e8, 0xc8281e, 0x1c1c20, .4f}); pinta(c, {h.nariz}, {"liso", 0xc8281e, 0xf2f0e8, 0x1c1c20, .3f}); aletas(c, h.al, {"liso", 0xc8281e, 0xf2f0e8, 0x1c1c20, .5f}, 0x1c1c20); return c; }
inline Craft nModeloLargo() { Craft c; auto h = modelo(c, {.034, .34, .12, 3, .055, .07, "motor_c6", "aleta_balsa", "ojiva_plastica", .033, .06, .2, 0}); c.layout(); c.autoStage(); pinta(c, {"liso", 0xf6f3ea, 0x7fb0d8, 0xe8c24a, .4f}); pinta(c, {h.tubo}, {"arcoiris", 0xf6f3ea, 0x5f9ccc, 0xe8c24a, .4f}); pinta(c, {h.nariz}, {"liso", 0xe8c24a, 0xf6f3ea, 0x5f9ccc, .35f}); pinta(c, h.al, {"liso", 0x5f9ccc, 0xf6f3ea, 0xe8c24a, .5f}); return c; }
inline Craft nModeloHuevo() {
    Craft c; int t = c.add("tubo_carton", -1, {}, .056, .40); int by = c.stack("bahia_transparente", t, false, .056, .14), nz = c.stack("ojiva_plastica", by, false, .056, .16); auto al = c.ring("aleta_balsa", t, 4, .06, 0, .075, .095); int sm = c.add("soporte_motor", t, dentro(0), .054, .075); c.add("motor_e12", sm, dentro(0)); c.add("paracaidas_modelo", t, dentro(.22), .055, .11); c.add("guia_lanzamiento", t, piel(.2, PI / 4)); c.layout(); c.autoStage();
    pinta(c, {"liso", 0xf4f1e6, 0x3d5fa8, 0xc83a2a, .4f}); pinta(c, {t}, {"diagonal", 0xf4f1e6, 0x3d5fa8, 0xc83a2a, .45f}); pinta(c, {nz}, {"liso", 0x3d5fa8, 0xf4f1e6, 0xc83a2a, .35f}); aletas(c, al, {"liso", 0xc83a2a, 0xf4f1e6, 0x3d5fa8, .55f}, 0x3d5fa8); (void)by; return c;
}
inline Craft nModeloDos() {
    Craft c; auto h = modelo(c, {.025, .24, .08, 3, .04, .05, "motor_c6", "aleta_balsa", "ojiva_plastica", .024, .045, .16, 0}); int ac = c.stack("acople_modelo", h.tubo, true, .025, .02), t1 = c.stack("tubo_carton", ac, true, .025, .09); auto a1 = c.ring("aleta_balsa", t1, 3, .035, 0, .062, .07); int sm = c.add("soporte_motor", t1, dentro(0), .0245, .07); int m1 = c.add("motor_c6", sm, dentro(0)); P(c, m1).cfg.delay = 0; c.layout(); c.autoStage();
    pinta(c, {"liso", 0xf0ede2, 0x2a7a48, 0x1c1c20, .4f}); pinta(c, {h.tubo}, {"letras_uno", 0xf0ede2, 0x2a7a48, 0x1c1c20, .4f}); pinta(c, {h.nariz}, {"liso", 0x2a7a48, 0xf0ede2, 0x1c1c20, .3f}); pinta(c, h.al, {"liso", 0x2a7a48, 0xf0ede2, 0x1c1c20, .5f}); pinta(c, {t1, ac}, {"ajedrez_chico", 0x1c1c20, 0xf0ede2, 0x2a7a48, .55f}); pinta(c, a1, {"liso", 0x1c1c20, 0xf0ede2, 0x2a7a48, .6f}); return c;
}
inline Craft nModeloG() {
    Craft c; int t = c.add("tubo_carton", -1, {}, .056, .80), nz = c.stack("ojiva_plastica", t, false, .056, .22); auto al = c.ring("aleta_contrachapada", t, 4, .06, 0, .075, .11); int sm = c.add("soporte_motor", t, dentro(0), .054, .15); c.add("motor_g80", sm, dentro(0)); c.add("paracaidas_modelo", t, dentro(.52), .03, .08); arcilla(c, t, .70, .12, .05); c.add("guia_lanzamiento", t, piel(.18, PI / 4)); c.add("guia_lanzamiento", t, piel(.6, PI / 4)); c.layout(); c.autoStage();
    pinta(c, {"liso", 0x1f2126, 0xe06a1c, 0xf0ece0, .4f}); pinta(c, {t}, {"llamas", 0x1f2126, 0xe06a1c, 0xf2c23a, .4f}); pinta(c, {nz}, {"liso", 0xe06a1c, 0x1f2126, 0xf0ece0, .35f}); pinta(c, al, {"liso", 0xe06a1c, 0x1f2126, 0xf0ece0, .5f}); return c;
}

// ---------- El desierto: fibra, aluminio y compuesto ----------
// Celula de alta potencia de diametro minimo: tubo de abajo con el motor y el piloto, bahia de avionica, tubo de arriba con el principal y nariz de Von Karman.
struct Hp { int abajo = -1, bahia = -1, arriba = -1, nariz = -1, motor = -1; std::vector<int> al; };
inline Hp hp(Craft& c, const char* mot, double D, double Lm, double La, double Ln, int na, double s, double cu, double principal = 200, double grosor = 1, const char* aleta = "aleta_g10") {
    Hp h; const PartDef* md = Catalog::get().find(mot); h.bahia = c.add("bahia_avionica", -1, {}, D, maxv(.12, D * 2)); h.abajo = c.stack("tubo_fibra", h.bahia, true, D, Lm); h.arriba = c.stack("tubo_fibra", h.bahia, false, D, La); h.nariz = c.stack("nariz_vk", h.arriba, false, D, Ln); int sm = c.add("soporte_motor", h.abajo, dentro(0), minv(.11, D * .94), .2); h.motor = c.add(mot, sm, dentro(0)); h.al = c.ring(aleta, h.abajo, na, cu * .55, 0, s, cu); for (int k : h.al) P(c, k).cfg.wall = grosor; double lp = maxv(.08, D * 1.4), lg = clampv(D * 2.9, .12, 1.); int dr = c.add("paracaidas_piloto_hp", h.abajo, dentro(minv(Lm - lp - .02, md->l[2] + .06)), D * .92, lp); P(c, dr).cfg.deployAlt = 0; int ma = c.add("paracaidas_principal_hp", h.arriba, dentro(.04), D * .92, lg); P(c, ma).cfg.deployAlt = principal; c.add("boton_riel", h.abajo, piel(cu * 1.25, PI / na)); c.add("boton_riel", h.abajo, piel(Lm * .92, PI / na)); return h;
}
inline void armar(Craft& c) { c.layout(); c.autoStage(); for (auto& p : c.parts) if (p.def->type == PT::Chute) p.stage = 0; }   // en los cohetes con altimetro los paracaidas los abre la electronica
inline Craft nHpCert1() {
    Craft c; int t = c.add("tubo_fibra", -1, {}, .054, .92), nz = c.stack("nariz_vk", t, false, .054, .26); auto al = c.ring("aleta_g10", t, 3, .08, 0, .085, .14); int sm = c.add("soporte_motor", t, dentro(0), .051, .19); c.add("motor_h128", sm, dentro(0)); c.add("altimetro_modelo", t, dentro(.50)); int ch = c.add("paracaidas_modelo", t, dentro(.60), .051, .11); P(c, ch).cfg.deployAlt = 0; c.add("boton_riel", t, piel(.18, PI / 3)); c.add("boton_riel", t, piel(.7, PI / 3)); armar(c);
    pinta(c, {"liso", 0xb8231c, 0xf3efe4, 0x17181c, .35f}); pinta(c, {t}, {"carrera", 0xb8231c, 0xf3efe4, 0x17181c, .4f}); pinta(c, {nz}, {"tope", 0xb8231c, 0x17181c, 0xf3efe4, .3f}); pinta(c, al, {"liso", 0x17181c, 0xf3efe4, 0xb8231c, .5f}); return c;
}
inline Craft nHpCert2() { Craft c; auto h = hp(c, "motor_k550", .058, .66, .32, .26, 3, .085, .155, 200, 1.5); armar(c); pinta(c, {"liso", 0xe9e6dc, 0x1d5fa6, 0xe88a1a, .4f}); pinta(c, {h.abajo}, {"rollo", 0xe9e6dc, 0x17181c, 0x1d5fa6, .45f}); pinta(c, {h.arriba}, {"franjas_dos", 0xe9e6dc, 0x1d5fa6, 0xe88a1a, .35f}); pinta(c, {h.bahia}, {"liso", 0xe88a1a, 0x17181c, 0xe9e6dc, .4f}); pinta(c, {h.nariz}, {"tope", 0x1d5fa6, 0xb9bcc0, 0xe9e6dc, .3f}); aletas(c, h.al, {"liso", 0x1d5fa6, 0xe9e6dc, 0xe88a1a, .5f}, 0xe88a1a); return c; }
inline Craft nHpMach() {
    Craft c; int t = c.add("tubo_fibra", -1, {}, .042, .68), nz = c.stack("nariz_vk", t, false, .042, .23); auto al = c.ring("aleta_g10", t, 3, .07, 0, .072, .12); for (int k : al) P(c, k).cfg.wall = 1.7; int sm = c.add("soporte_motor", t, dentro(0), .0395, .2); c.add("motor_j350", sm, dentro(0)); c.add("altimetro_modelo", t, dentro(.46)); int ci = c.add("cinta_freno", t, dentro(.39), .038), ch = c.add("paracaidas_modelo", t, dentro(.54), .039, .11); arcilla(c, nz, .05, .07, .03); P(c, ci).cfg.deployAlt = 0; P(c, ch).cfg.deployAlt = 220; c.add("boton_riel", t, piel(.16, PI / 3)); c.add("boton_riel", t, piel(.62, PI / 3)); armar(c);
    pinta(c, {"liso", 0x15161a, 0xf0c419, 0xe9e6dc, .4f}); pinta(c, {t}, {"rayo", 0x15161a, 0xf0c419, 0xe9e6dc, .4f}); pinta(c, {nz}, {"liso", 0xf0c419, 0x15161a, 0xe9e6dc, .3f}); pinta(c, al, {"liso", 0xf0c419, 0x15161a, 0xe9e6dc, .5f}); return c;
}
inline Craft nHpHibrido() {
    Craft c; int m = c.add("motor_hibrido", -1, {}, .12, 1.0), b = c.stack("bahia_avionica", m, false, .12, .24), up = c.stack("tubo_fibra", b, false, .12, .85), nz = c.stack("nariz_vk", up, false, .12, .5); auto al = c.ring("aleta_g10", m, 4, .14, 0, .13, .26); for (int k : al) P(c, k).cfg.wall = 1.7; int dr = c.add("paracaidas_piloto_hp", up, dentro(.56), .11, .16), ma = c.add("paracaidas_principal_hp", up, dentro(.05), .11, .34); P(c, dr).cfg.deployAlt = 0; P(c, ma).cfg.deployAlt = 250; c.add("boton_riel", m, piel(.36, PI / 4)); c.add("boton_riel", m, piel(.95, PI / 4)); armar(c);
    pinta(c, {"liso", 0x6a3fa0, 0xf2e94e, 0x17181c, .45f}); pinta(c, {m}, {"dientes", 0x6a3fa0, 0xf4f1e6, 0xc22a2a, .5f}); pinta(c, {up}, {"ondas_rep", 0x6a3fa0, 0xf2e94e, 0xf4f1e6, .4f}); pinta(c, {b}, {"liso", 0xf2e94e, 0x17181c, 0x6a3fa0, .4f}); pinta(c, {nz}, {"tope", 0x6a3fa0, 0xf2e94e, 0xf4f1e6, .35f}); aletas(c, al, {"liso", 0xf2e94e, 0x6a3fa0, 0x17181c, .55f}, 0x6a3fa0); return c;
}
inline Craft nHpCert3() { Craft c; auto h = hp(c, "motor_m1939", .105, .96, .48, .56, 4, .145, .25, 250, 1.8); armar(c); pinta(c, {"liso", 0xd9d4c4, 0x5a3a22, 0x17181c, .45f}); pinta(c, {h.abajo}, {"galones", 0xd9d4c4, 0x5a3a22, 0x17181c, .5f}); pinta(c, {h.arriba}, {"liso", 0xd9d4c4, 0x5a3a22, 0x17181c, .4f}); pinta(c, {h.bahia}, {"liso", 0x17181c, 0xd9d4c4, 0x5a3a22, .4f}); pinta(c, {h.nariz}, {"tope", 0x5a3a22, 0xb9bcc0, 0xd9d4c4, .35f}); pinta(c, h.al, {"liso", 0x5a3a22, 0xd9d4c4, 0x17181c, .55f}); return c; }
inline Craft nHpEstrato() {
    Craft c; auto h = hp(c, "motor_n2000", .102, 1.26, .40, .55, 4, .108, .24, 300, 1.8); int sp = c.stack("separador_hp", h.abajo, true, .102, .08), rd = c.stack("reduccion_modelo", sp, true, .156, .2, .102), t1 = c.stack("tubo_fibra", rd, true, .156, 1.03); int sm = c.add("soporte_motor", t1, dentro(0), .11, .2); c.add("motor_o5280", sm, dentro(0)); auto a1 = c.ring("aleta_g10", t1, 4, .15, 0, .15, .27); for (int k : a1) P(c, k).cfg.wall = 1.8; c.add("boton_riel", t1, piel(.4, PI / 4)); c.add("boton_riel", t1, piel(.95, PI / 4)); armar(c); P(c, h.motor).stage = 3;
    pinta(c, {"liso", 0xeef0f2, 0x15161a, 0xd8501c, .06f}); pinta(c, {h.abajo}, {"letras_7", 0xeef0f2, 0x15161a, 0xd8501c, .06f}); pinta(c, {h.arriba}, {"liso", 0x15161a, 0xeef0f2, 0xd8501c, .06f}); pinta(c, {h.nariz}, {"liso", 0x15161a, 0xb9bcc0, 0xeef0f2, .05f}); pinta(c, {h.bahia, sp}, {"liso", 0xd8501c, 0x15161a, 0xeef0f2, .08f}); pinta(c, h.al, {"liso", 0x15161a, 0xeef0f2, 0xd8501c, .08f}); pinta(c, {t1, rd}, {"ajedrez", 0xeef0f2, 0x15161a, 0xd8501c, .12f}); pinta(c, a1, {"liso", 0xd8501c, 0xeef0f2, 0x15161a, .2f}); return c;
}

inline const std::vector<Ficha>& flota() {
    static const std::vector<Ficha> F = {
        {"agua_primera", "Primera botella", "First Bottle", "agua", "patio", "Una botella, tres aletas de caja de zapatos y un poco de arcilla en la punta para que no se dé vuelta.", "One bottle, three shoebox fins and a bit of clay in the tip so it doesn't flip.", nAguaPrimera, {"primera", "unamas"}, {}},
        {"agua_paracaidas", "Medusa", "Jellyfish", "agua", "patio", "Un temporizador de cocina suelta la bolsa cerca del punto más alto. Roja, para el cumple de Nico.", "A kitchen timer lets the bag out near the top. Red, for Nico's birthday.", nAguaParacaidas, {"paracaidas", "arbol", "rojo", "invernadero"}, {}},
        {"agua_camara", "Ojo de pez", "Fisheye", "agua", "patio", "Lleva una cámara chiquita pegada al costado. Sirve para encontrar goteras.", "Carries a tiny camera on its side. Good for finding leaks.", nAguaCamara, {"gotera"}, {}},
        {"agua_huevo", "Gallina voladora", "Flying Hen", "agua", "patio", "Un huevo crudo, goma espuma y mucha fe.", "One raw egg, some foam and a lot of faith.", nAguaHuevo, {"feria"}, {}},
        {"agua_record", "Doble o nada", "Double or Nothing", "agua", "patio", "Dos botellas unidas boca con boca: el doble de aire para pasar los cien metros.", "Two bottles joined mouth to mouth: twice the air to get past a hundred meters.", nAguaRecord, {"record"}, {}},
        {"modelo_a", "Carnet 47", "Member 47", "modelo", "club", "Tubo de cartón, aletas de balsa y un motor C. Con esa arcilla en la punta sube justo a doscientos metros.", "Cardboard tube, balsa fins and a C motor. With that clay in the nose it tops out right at two hundred meters.", nModeloA, {"carnet", "exacto"}, {}},
        {"modelo_largo", "Panadero", "Dandelion", "modelo", "club", "Gordo, liviano y con mucha tela. Baja como una semilla.", "Fat, light and with plenty of cloth. It comes down like a seed.", nModeloLargo, {"flotar"}, {}},
        {"modelo_huevo", "Paloma mensajera", "Carrier Pigeon", "modelo", "club", "Bahía transparente para una carta o un huevo y un paracaídas grande para que el viento haga el resto.", "A clear bay for a letter or an egg and a big parachute so the wind does the rest.", nModeloHuevo, {"correo"}, {}},
        {"modelo_dos", "Relevo", "Relay", "modelo", "club", "El motor de abajo no lleva retardo: con el último suspiro prende al de arriba y se cae solo.", "The bottom motor has no delay: with its last breath it lights the one above and drops away.", nModeloDos, {"dosetapas"}, {}},
        {"modelo_g", "Torbellino", "Whirlwind", "modelo", "club", "Motor G de compuesto, aletas de contrachapado y medio kilómetro de altura.", "Composite G motor, plywood fins and half a kilometer of altitude.", nModeloG, {"torneo"}, {}},
        {"hp_cert1", "Primer examen", "First Exam", "potencia", "desierto", "Motor H, tubo de fibra y un altímetro que abre arriba. Nada raro: la idea es que Ramiro firme.", "H motor, fiberglass tube and an altimeter that opens at the top. Nothing fancy: the idea is for Ramiro to sign.", nHpCert1, {"cert1"}, {}},
        {"hp_cert2", "Cazanubes", "Cloud Chaser", "potencia", "desierto", "Dos paracaídas: el chico en el punto más alto y el grande a doscientos metros del suelo, para no ir a buscarlo a otra provincia.", "Two parachutes: the small one at the top and the big one two hundred meters up, so you don't have to fetch it from another state.", nHpCert2, {"cert2", "nube"}, {}},
        {"hp_mach", "Trueno", "Thunderclap", "potencia", "desierto", "Cuatro centímetros de diámetro y un motor J entero atrás. Todo lo que no empuja, sobra.", "Four centimeters across with a whole J motor behind it. If it doesn't push, it's not there.", nHpMach, {"mach"}, {}},
        {"hp_hibrido", "Carcajada", "Belly Laugh", "potencia", "desierto", "Goma y gas de la risa: se prende, se apaga y se puede volver a llenar en la misma tarde.", "Rubber and laughing gas: it lights, it shuts down, and you can refill it the same afternoon.", nHpHibrido, {"hibrido"}, {}},
        {"hp_cert3", "Gavilán", "Sparrowhawk", "potencia", "desierto", "Motor M en una célula de diámetro mínimo. Pasa los dos mil kilómetros por hora y vuelve colgado de siete metros de tela.", "M motor in a minimum-diameter airframe. Goes past two thousand kilometers per hour and comes home under seven meters of cloth.", nHpCert3, {"cert3"}, {}},
        {"hp_estrato", "Mediodía negro", "Black Noon", "potencia", "desierto", "Un O empuja y un N remata. Soltá la primera apenas se apague (a los 7 s) y aguantá hasta los 24 para encender la segunda: antes hay tanto aire que la fibra se cocina. Pintura pulida: cada raya cuesta metros.", "An O pushes and an N finishes the job. Drop the first stage as soon as it burns out (at 7 s) and hold until 24 to light the second: any earlier and there is so much air the fiberglass cooks. Polished paint: every scratch costs meters.", nHpEstrato, {"estrato"}, {{7.3, 24}}},
    };
    return F;
}
inline const Ficha* ficha(const std::string& id) { for (auto& f : flota()) if (id == f.id) return &f; return nullptr; }
// Nave lista: armada, con nombre y nota.
inline Craft nave(const Ficha& f) { Craft c = f.arma(); c.name = f.es; c.note = f.nota; return c; }

// ---------- Trabajos ----------
inline Json leerJson(const std::string& p) { std::string s; Json j; if (fs::readText(p, s)) Json::parse(s, j); return j; }
struct Trabajo { std::string id, cap, sug; std::vector<Goal> metas; std::vector<std::string> presta; };
inline std::vector<Trabajo> trabajos() { std::vector<Trabajo> o; for (const char* f : {"historia/trabajos1.json", "historia/trabajos2.json"}) { Json j = leerJson(fs::data(f)); for (auto& k : (j.isArr() ? j : j["trabajos"]).arr()) { Trabajo t; t.id = k["id"].str(); t.cap = k["cap"].str(); t.sug = k["sug"].str(); for (auto& m : k["metas"].arr()) { Goal g; if (goalLoad(m, g)) t.metas.push_back(g); } for (auto& p : k["presta"].arr()) t.presta.push_back(p.str()); o.push_back(t); } } return o; }
inline bool sitio(const std::string& id, LaunchSite& s, int& modo) { Json j = leerJson(fs::data("lugares.json")); for (auto& k : j["lugares"].arr()) if (k["id"].str() == id) { s.body = (BodyId)k["cuerpo"].i(1); s.lat = k["lat"].num() * DEG; s.lon = k["lon"].num() * DEG; s.yaw = k["rumbo"].num(0) * DEG; modo = k["modo"].i(0); return true; } return false; }

} // namespace ig

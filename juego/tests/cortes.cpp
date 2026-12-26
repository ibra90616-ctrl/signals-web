// Cortes: por donde se parte el cohete. Pone y saca separadores en cualquier armado, los numera bien, y lo que dicen las palabras es lo que pasa al volar.
#include "armado.h"
#include "sim/stats.h"
#include <filesystem>
#include <set>

namespace {
using fa::Corte;
Attach pila01(int pn, int cn) { Attach a; a.kind = AK::Stack; a.pn = pn; a.cn = cn; return a; }
Attach fa_adentro(int pn) { Attach a; a.kind = AK::Inside; a.pn = pn; return a; }
int faltan(const Craft& c) { int n = 0; for (auto& k : fa::cortes(c)) n += k.falta; return n; }
int puestos(const Craft& c) { int n = 0; for (auto& k : fa::cortes(c)) n += k.puesto && !k.fijo; return n; }
int separadores(const Craft& c) { int n = 0; for (auto& p : c.parts) n += p.def->type == PT::Decoupler; return n; }
bool toma(const Craft& c, Corte::Clase k, bool puesto, Corte& o) { for (auto& x : fa::cortes(c)) if (x.clase == k && x.puesto == puesto) { o = x; return true; } return false; }
std::string pal(const Craft& c, int e, int l = 0) { return stageWords(Vessel::fromCraft(c), e)[(size_t)l]; }
int etapas(const Craft& c) { int m = 0; for (auto& p : c.parts) m = maxv(m, p.stage); return m; }
void cuentaTodo(const Craft& c) { for (auto& k : fa::cortes(c)) INFO("  %-20s %s%s%s cae %zu, etapa %d", k.es.c_str(), k.puesto ? "puesto " : "", k.fijo ? "fijo " : "", k.falta ? "FALTA " : "", k.cae.size(), k.etapa); for (int e = 1; e <= etapas(c); e++) INFO("  %d. %s | %s", e, pal(c, e).c_str(), pal(c, e, 1).c_str()); }
bool leida(const std::string& f, Craft& c) { std::string t, err; Json j; return fs::readText(f, t) && Json::parse(t, j) && c.load(j, &err) && (c.layout(), true); }
std::vector<std::string> archivos() { D("tanque_alli"); std::vector<std::string> v; for (auto& e : std::filesystem::directory_iterator(fs::data("naves"))) if (e.path().extension() == ".json" && e.path().stem() != "indice") v.push_back(e.path().string()); std::sort(v.begin(), v.end()); return v; }
// Dos etapas armadas a mano y sin separador: el motor de arriba apoya en el tanque de abajo.
Craft torreta(int raiz, bool aro) {
    Craft c; c.parts.clear(); auto pon = [&](const char* id, int pa, Attach a, double Dd, double L) { return c.add(id, pa, a, Dd, L); }; D("tanque_alli");
    if (raiz == 0) { const int a = pon("tanque_alli", -1, {}, 3.7, 7), m = pon("motor_forja_v", a, pila01(0, 1), 0, 0); const int b = aro ? pon("tanque_alli", pon("interetapa", a, pila01(0, 1), 3.7, 5), pila01(0, 1), 3.7, 24) : pon("tanque_alli", m, pila01(0, 1), 3.7, 24); pon("motor_coloso", b, pila01(0, 1), 0, 0); }
    else { const int b = pon("tanque_alli", -1, {}, 3.7, 24); pon("motor_coloso", b, pila01(0, 1), 0, 0); if (aro) { const int i = pon("interetapa", b, pila01(1, 0), 3.7, 5), a = pon("tanque_alli", i, pila01(1, 0), 3.7, 7); pon("motor_forja_v", a, pila01(0, 1), 0, 0); } else { const int m = pon("motor_forja_v", b, pila01(1, 0), 0, 0); pon("tanque_alli", m, pila01(1, 0), 3.7, 7); } }
    c.layout(); c.autoStage(); return c;
}
}

PRUEBA(corta_etapa) { // el motor de arriba apoya en el tanque de abajo: aparece el corte, se pone solo y se puede sacar
    for (int raiz : {0, 1}) for (bool aro : {false, true}) {
        Craft c = torreta(raiz, aro); const std::string n = strf("raiz %s, %s interetapa", raiz ? "abajo" : "arriba", aro ? "con" : "sin"); SI(faltan(c) == 1); Corte k; SI(toma(c, Corte::Etapa, false, k)); if (!k.falta) { cuentaTodo(c); continue; } const int ur = c.parts[0].uid; std::set<int> antes; for (auto& p : c.parts) antes.insert(p.uid);
        const auto h = fa::corta(c, k); SI(h.ok); INFO("%s: %s", n.c_str(), h.es.c_str()); sano(c, n); SI(faltan(c) == 0 && puestos(c) == 1); SI(cuenta(c, "separador_neumatico") == 1 && cuenta(c, "interetapa") == 1); SI(c.parts[0].uid == ur); for (int u : antes) SI(c.index(u) >= 0); SI(etapa(c, "motor_coloso") == 1 && etapa(c, "separador_neumatico") == 2 && etapa(c, "motor_forja_v") == 2); SI(pal(c, 2) == "Suelta la etapa de abajo y enciende 1 motor"); SI(pal(c, 2, 1) == "Drops the stage below and lights 1 engine"); if (ver()) { lista(c); cuentaTodo(c); }
        c.autoStage(); SI(etapa(c, "motor_coloso") == 1 && etapa(c, "separador_neumatico") == 2 && etapa(c, "motor_forja_v") == 2); const size_t con = c.parts.size(); Corte q; SI(toma(c, Corte::Etapa, true, q)); SI(q.sep.size() == 1 && q.etapa == 2); const auto s = fa::corta(c, q); SI(s.ok); sano(c, n + ", sin el separador"); SI(separadores(c) == 0 && faltan(c) == 1); if (ver()) lista(c); SI(fa::cortaFaltan(c) == 1); SI(c.parts.size() == con); sano(c, n + ", otra vez"); SI(etapa(c, "motor_forja_v") == 2);
    }
    { Craft c = torreta(0, false); fa::pone(c, D("cofia")); c = torreta(0, false); c.stack("nariz_ogival", 0, false, 3.7, 6); c.layout(); SI(fa::cortaFaltan(c) == 1); sano(c, "con nariz"); }
    { // tres etapas de una sola vez
        Craft c = torreta(0, false); const int m = c.stack("motor_forja_v", 0, false, 0, 0); (void)m; Craft t; t.parts.clear(); const int a = t.add("tanque_alli", -1, {}, 3.7, 4), e = t.add("motor_forja_v", a, pila01(0, 1), 0, 0), b = t.add("tanque_alli", e, pila01(0, 1), 3.7, 9), f = t.add("motor_forja_v", b, pila01(0, 1), 0, 0), g = t.add("tanque_alli", f, pila01(0, 1), 3.7, 24); t.add("motor_coloso", g, pila01(0, 1), 0, 0); t.layout(); t.autoStage(); SI(faltan(t) == 2); SI(fa::cortaFaltan(t) == 2); SI(faltan(t) == 0 && puestos(t) == 2 && separadores(t) == 2); sano(t, "tres etapas"); t.autoStage(); SI(etapas(t) == 3); for (int e2 : {2, 3}) SI(pal(t, e2) == "Suelta la etapa de abajo y enciende 1 motor"); if (ver()) { lista(t); cuentaTodo(t); } }
    { // motores solidos uno arriba del otro: alcanza con el separador, sin interetapa
        Craft c; c.parts.clear(); const int a = c.add("acelerador_monolitico", -1, {}, 2, 5), b = c.add("acelerador_monolitico", a, pila01(0, 1), 2, 9); (void)b; c.layout(); c.autoStage(); SI(faltan(c) == 1); SI(fa::cortaFaltan(c) == 1); sano(c, "solidos apilados"); SI(separadores(c) == 1 && cuenta(c, "interetapa") == 0 && c.parts.size() == 3); if (ver()) { lista(c); cuentaTodo(c); } }
}

PRUEBA(corta_boosters) { // pegados a la piel o en pilones: el separador entra sin moverlos de altura ni girarlos
    D("tanque_alli");
    for (const char* id : {"acelerador_delgado", "acelerador_monolitico"}) for (int n : {1, 2, 4}) for (double fr : {.3, .5}) {
        Craft c; c.parts.clear(); const int t = c.add("tanque_alli", -1, {}, 3.7, 26); c.add("motor_coloso", t, pila01(0, 1), 0, 0); c.ring(id, t, n, 9, .3, 1.8, 11); for (auto& p : c.parts) if (p.def->id == id) p.at.frac = fr; c.layout(); c.autoStage(); const std::string nom = strf("%d %s al %.0f %%", n, id, fr * 100); std::map<int, double> z; std::map<int, double> r; for (auto& p : c.parts) if (p.def->id == id) z[p.uid] = p.pos.z, r[p.uid] = std::hypot(p.pos.x, p.pos.y);
        SI(faltan(c) == 1); Corte k; SI(toma(c, Corte::Booster, false, k)); SI(k.n == n && k.falta && (int)k.marcas.size() == n); const auto h = fa::corta(c, k); SI(h.ok); if (n == 4) INFO("%s: %s", nom.c_str(), h.es.c_str()); sano(c, nom); SI(cuenta(c, "separador_radial") == n && faltan(c) == 0); for (auto& p : c.parts) if (p.def->id == id) { CERCA(p.pos.z, z[p.uid], .02); SI(std::hypot(p.pos.x, p.pos.y) > r[p.uid] + .01); SI((p.rot * dvec3(0, 0, 1)).z > .9999); }
        SI(etapa(c, id) == 1 && etapa(c, "separador_radial") == 2); SI(pal(c, 2) == (n > 1 ? strf("Suelta los %d boosters", n) : std::string("Suelta el booster"))); c.autoStage(); SI(etapa(c, "separador_radial") == 2); Corte q; SI(toma(c, Corte::Booster, true, q)); SI(q.n == n && (int)q.sep.size() == n); const auto s = fa::corta(c, q); SI(s.ok); SI(separadores(c) == 0 && faltan(c) == 1); for (auto& p : c.parts) if (p.def->id == id) { CERCA(p.pos.z, z[p.uid], .02); CERCA(std::hypot(p.pos.x, p.pos.y), r[p.uid], .02); } sano(c, nom + ", sin separadores"); }
    { // en pilones
        Craft c; c.parts.clear(); const int t = c.add("tanque_alli", -1, {}, 3.7, 26); c.add("motor_coloso", t, pila01(0, 1), 0, 0); const auto pi = c.ring("pilon_radial", t, 2, 9, 0, 0, 0); SI(pi.size() == 2); for (int g : pi) { Attach a; a.kind = AK::Side; a.pn = 2; a.frac = .4; const int i = c.add("acelerador_delgado", g, a, 1.6, 10); c.parts[(size_t)i].sym = 9; } c.layout(); c.autoStage(); SI(faltan(c) == 1); const size_t n0 = c.parts.size(); SI(fa::cortaFaltan(c) == 1); sano(c, "de pilones a separadores"); SI(cuenta(c, "pilon_radial") == 0 && cuenta(c, "separador_radial") == 2 && c.parts.size() >= n0); SI(etapa(c, "separador_radial") == 2); if (ver()) { lista(c); cuentaTodo(c); } }
    { // tanque central sin motor: los de afuera son su motor, no se sueltan solos
        Craft c; c.parts.clear(); c.add("tanque_alli", -1, {}, 3.7, 20); c.ring("acelerador_delgado", 0, 4, 8, 0, 1.6, 12); c.layout(); c.autoStage(); SI(faltan(c) == 0); }
}

PRUEBA(corta_carga) { // satelites, capsulas y rovers apoyados directo en el cohete
    D("tanque_alli");
    for (const char* id : {"satelite_com", "satelite_tierra", "telescopio_espacial", "rover_explorador"}) { Craft c; c.parts.clear(); const int s = c.add(id, -1, {}, 0, 0), t = c.add("tanque_alli", s, pila01(0, 1), 3.7, 20); c.add("motor_coloso", t, pila01(0, 1), 0, 0); c.layout(); c.autoStage(); SI(faltan(c) == 1); SI(fa::cortaFaltan(c) == 1); sano(c, id); SI(separadores(c) == 1 && faltan(c) == 0); Corte k; SI(toma(c, Corte::Carga, true, k)); SI(k.etapa == 2); INFO("%s: %s; %s", id, k.es.c_str(), pal(c, 2).c_str()); SI(pal(c, 2).rfind("Suelta el ", 0) == 0); if (ver()) lista(c); }
    { Craft c; c.parts.clear(); const int s = c.add("capsula_trio", -1, {}, 3.7, 0), t = c.add("tanque_alli", s, pila01(0, 1), 3.7, 20); c.stack("paracaidas_principal", s, false, 0, 0); c.add("motor_coloso", t, pila01(0, 1), 0, 0); c.layout(); c.autoStage(); SI(faltan(c) == 1); SI(fa::cortaFaltan(c) == 1); sano(c, "capsula en el tanque"); Corte k; SI(toma(c, Corte::Cabina, true, k)); SI(pal(c, k.etapa).find("Separa la cápsula") != std::string::npos); SI(etapa(c, "paracaidas_principal") > k.etapa); if (ver()) { lista(c); cuentaTodo(c); } }
    { Craft c = base(3.7, 12); fa::pone(c, D("motor_forja"), 3); fa::pone(c, D("satelite_com")); SI(faltan(c) == 0); const int n = separadores(c); SI(n == 1); auto v = fa::cortes(c); for (auto& k : v) if (k.clase == Corte::Cofia) { const auto h = fa::corta(c, k); SI(!h.ok && !h.es.empty()); } SI(separadores(c) == n); }
}

PRUEBA(corta_chicos) { // dos motores de modelismo, uno arriba del otro: el acople hace de separador
    D("tubo_carton"); Craft c; c.parts.clear(); auto motor6 = [&](int t) { const int s = c.add("soporte_motor", t, fa_adentro(0), .0242, .07); c.add("motor_c6", s, fa_adentro(0), .0175, .07); }; const int a = c.add("tubo_carton", -1, {}, .025, .24); c.stack("ojiva_plastica", a, false, .025, .08); motor6(a); const int b = c.add("tubo_carton", a, pila01(0, 1), .025, .09); motor6(b); c.ring("aleta_balsa", b, 3, .035, 0, .062, .07); c.layout(); c.autoStage(); if (ver()) lista(c); SI(faltan(c) == 1); SI(fa::cortaFaltan(c) == 1); SI(cuenta(c, "acople_modelo") == 1 && faltan(c) == 0); sano(c, "modelo de dos etapas"); c.autoStage(); SI(etapa(c, "acople_modelo") == 2); INFO("%s", pal(c, 2).c_str()); SI(pal(c, 2) == "Suelta la etapa de abajo y enciende 1 motor"); Corte k; SI(toma(c, Corte::Etapa, true, k)); SI(fa::corta(c, k).ok); SI(cuenta(c, "acople_modelo") == 0); sano(c, "modelo sin acople"); if (ver()) lista(c);
}

PRUEBA(corta_facil) { // el armado facil avisa que falta un separador y "Completar solo" lo pone
    Craft c = torreta(0, false); c.ring("acelerador_delgado", 2, 2, 9, 0, 1.6, 12); c.layout(); c.autoStage(); auto hay = [&] { for (auto& f : fa::falta(c, craftStats(c))) if (f.cod == fa::F_Corte) { INFO("%s", f.es.c_str()); return true; } return false; }; SI(hay()); const auto h = fa::arregla(c, fa::F_Corte); SI(h.ok); INFO("%s", h.es.c_str()); SI(!hay()); sano(c, "arreglado"); SI(separadores(c) == 3); c = torreta(1, false); { Craft q = c; for (int g = 0; g < 9; g++) { const auto f = fa::falta(q, craftStats(q)); if (f.empty()) break; const auto r = fa::arregla(q, f[0].cod); if (ver()) INFO("  %s -> %s (%zu piezas, %d separadores)", f[0].es.c_str(), r.es.c_str(), q.parts.size(), separadores(q)); if (!r.ok) break; } } fa::completa(c); if (ver()) lista(c); SI(!hay()); SI(separadores(c) >= 1); sano(c, "completado");
}

PRUEBA(corta_manual) { // con las etapas ordenadas a mano, el separador nuevo entra en su lugar y lo demas no cambia de orden
    Craft c = torreta(0, false); c.ring("acelerador_delgado", 2, 2, 9, 0, 1.6, 12); c.stack("cofia", 0, false, 3.7, 8); c.layout(); c.autoStage(); auto e = [&](const char* id) { return etapa(c, id); }; for (auto& p : c.parts) if (p.def->type == PT::Fairing) p.stage = 5; else if (p.def->id == "motor_forja_v") p.stage = 3; else if (p.stage) p.stage = 1;
    SI(fa::cortaFaltan(c) == 2); if (ver()) { lista(c); cuentaTodo(c); } SI(e("motor_coloso") == 1 && e("acelerador_delgado") == 1 && e("separador_radial") == 2 && e("motor_forja_v") == 3 && e("separador_neumatico") == 3 && e("cofia") == 4); SI(etapas(c) == 4);
    Corte k; SI(toma(c, Corte::Booster, true, k)); SI(fa::corta(c, k).ok); SI(e("motor_coloso") == 1 && e("separador_neumatico") == 2 && e("motor_forja_v") == 2 && e("cofia") == 3);
}

PRUEBA(corta_todas) { // en cada nave del juego: nada falta, cada separador aparece una vez, y sacarlo y volverlo a poner deja un cohete sano
    int naves = 0, cortes = 0, sacados = 0, vuelven = 0; for (auto& f : archivos()) {
        Craft c; if (!leida(f, c)) { printf("    no se lee %s\n", f.c_str()); gFallos++; continue; } naves++; const auto v = fa::cortes(c); std::map<int, int> vis; int malos = 0; for (auto& k : v) { cortes++; for (int u : k.sep) vis[u]++; if (k.falta) { malos++; INFO("%s: dice que falta %s", f.c_str(), k.es.c_str()); } SI(!k.es.empty() && !k.en.empty()); SI(!k.marcas.empty()); for (auto& m : k.marcas) SI(std::isfinite(m.p.x + m.p.y + m.p.z) && (m.R > 0 || m.L > 0)); } SI(malos == 0); for (auto& p : c.parts) if (p.def->type == PT::Decoupler) SI(vis[p.uid] == 1); const bool limpia = mal(c).empty();
        for (size_t i = 0; i < v.size(); i++) if (v[i].puesto && !v[i].fijo) { Craft q = c; const auto h = fa::corta(q, v[i]); if (!h.ok) { SI(!h.es.empty() && q.parts.size() == c.parts.size()); if (ver()) INFO("%s: %s no se saca: %s", f.c_str(), v[i].es.c_str(), h.es.c_str()); continue; } sacados++; SI(separadores(q) == separadores(c) - (c.parts[(size_t)c.index(v[i].sep[0])].def->type == PT::Decoupler ? (int)v[i].sep.size() : 0)); if (limpia) sano(q, f + ": sin " + v[i].es); const int fal = faltan(q); if (fal) { const int m = fa::cortaFaltan(q); if (limpia) sano(q, f + ": otra vez " + v[i].es); if (m >= 1 && faltan(q) == 0) vuelven++; else INFO("%s: %s no vuelve", f.c_str(), v[i].es.c_str()); } else if (ver()) INFO("%s: %s queda opcional", f.c_str(), v[i].es.c_str()); }
    } INFO("%d naves, %d cortes, %d separadores sacados, %d vuelven solos", naves, cortes, sacados, vuelven); SI(naves > 30 && cortes > 90 && sacados > 50 && vuelven > sacados / 2);
}

PRUEBA(corta_palabras) { // en el espacio, tecla por tecla: se suelta y se enciende justo lo que dicen las palabras
    int teclas = 0, naves = 0; for (auto& f : archivos()) {
        Craft c; if (!leida(f, c) || etapas(c) < 2 || c.level() < 3) continue; naves++; World w; w.t = hora(); w.failures = false; const double r0 = body(EARTH).radius + 500e3; Vessel* v = w.place(Vessel::fromCraft(c), EARTH, {r0, 0, 0}, {0, std::sqrt(body(EARTH).mu / r0), 0}, dquat()); SI(v != nullptr); if (!v) continue; const u32 id = v->id; w.focus = id;
        for (int g = 0; g < 14; g++) {
            v = w.find(id); if (!v) break; const NextStage s = nextStage(*v); if (!s.stage) break; const std::string p = stageWords(*v, s.stage)[0]; const bool otra = p.rfind("En la parte", 0) == 0; int pide = 0, suelta = 0; { const size_t a = p.find("nciende "); if (a != std::string::npos) pide = atoi(p.c_str() + a + 8); const size_t b = p.find("uelta los "); if (b != std::string::npos) suelta = atoi(p.c_str() + b + 10); const size_t q = p.find(" y ", a == std::string::npos ? 0 : a + 8); if (a != std::string::npos && q != std::string::npos && p.find("booster", q) != std::string::npos) pide += atoi(p.c_str() + q + 3); }
            const size_t e0 = w.events.size(), n0 = w.vessels.size(); const size_t piezas = v->parts.size(); v->ctl.thr = 1; w.stage(*v); for (int k = 0; k < (p.find("satélites") != std::string::npos ? 250 : 45); k++) w.advance(.1); v = w.find(id); if (!v) break; int en = 0, sep = 0; for (size_t k = e0; k < w.events.size(); k++) { en += (w.events[k].type == Ev::Ignite || w.events[k].type == Ev::StartFail) && w.events[k].vessel == id; sep += w.events[k].type == Ev::Separate; } const int nuevas = (int)w.vessels.size() - (int)n0; teclas++;
            const bool dice = p.find("uelta") != std::string::npos || p.find("epara") != std::string::npos; bool bien = !p.empty(); if (!otra) { if (pide && en < pide) bien = false; if (!pide && en && p.find("torre") == std::string::npos && p.find("retrocohetes") == std::string::npos) bien = false; if (suelta && nuevas < 1) bien = false; if (dice != (nuevas > 0 || v->parts.size() < piezas)) bien = false; } SI(bien); if (!bien || ver()) INFO("%s %d. %s -> encendidos %d, sueltos %d, naves nuevas %d", f.c_str(), s.stage, p.c_str(), en, sep, nuevas);
            for (size_t k = 0; k < w.vessels.size();) if (w.vessels[k]->id != id) w.vessels.erase(w.vessels.begin() + (long)k); else k++;   // lo que se fue no vuelve a chocar
        }
    } INFO("%d naves, %d teclas", naves, teclas); SI(naves > 15 && teclas > 60);
}

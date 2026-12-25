// Recorre la historia entera sin dibujar nada: acepta cada trabajo, compra lo que haga falta para el plano sugerido, paga el vuelo,
// da los objetivos por cumplidos y cobra. Sirve para ver que ningun capitulo se trabe por piezas o por plata.
// Uso: prueba_historia [recupera 0..1] [capitulo donde parar] [carpeta de usuario] [ranura 1..3]   (con carpeta deja la partida guardada ahi, lista para abrir en el juego)
#include "game/story.h"
#include "core/core.h"
#include <cstdio>
using namespace ig;
int main(int argc, char** argv) {
    fs::init(std::getenv("IGNIS_DATOS") ? std::getenv("IGNIS_DATOS") : "./"); Jobs::get().start(2); App& A = App::get(); A.test = true; if (!Catalog::get().load()) { printf("no se pudo leer el catalogo\n"); return 1; }
    int stop = argc > 2 ? atoi(argv[2]) : 99; if (argc > 3) { fs::setUserDir(argv[3]); fs::makeDirs(fs::userDir() + "partidas"); } Story& S = Story::get(); if (!S.ready()) { printf("no se pudo leer datos/historia\n"); return 1; } double back = argc > 1 ? atof(argv[1]) : 0; int bad = 0, warn = 0, extra = 0; S.start("Prueba", argc > 4 ? atoi(argv[4]) : 3);
    auto craft = [&](const std::string& id, Craft& c) { std::string s; Json j; return !id.empty() && fs::readText(fs::data("naves/" + id + ".json"), s) && Json::parse(s, j) && c.load(j); };
    auto fly = [&](const SJob& j0, bool have, const Craft& c) { SJob j = j0; S.accept(j.id); double pr = 0, k = have ? S.cost(c, &pr) : 0, m0 = S.money; S.bill = FlightBill(); S.bill.parts = k - pr; S.bill.prop = pr; S.money -= k; if (S.money < 0) { S.debt -= S.money; S.money = 0; } S.trk = Tracker(); S.trk.goals = j.goals; S.trk.st.assign(j.goals.size(), 1); S.trk.val.assign(j.goals.size(), 0); S.trk.on = true; S.trk.first = 1; S.follow(A.world, .1); double r = (k - pr) * back; S.money += r; (void)m0; S.land(A.world); return k; };
    int last = -1; for (int step = 0; step < 400; step++) {
        if (S.chap != last) { last = S.chap; printf("\n== %d. %s   plata %s  deuda %s  %s\n", S.chap + 1, S.chapter().name[0].c_str(), cash(S.money).c_str(), cash(S.debt).c_str(), dayStr(A.world.t).c_str()); }
        if (S.chap >= stop) { S.talk.clear(); if (S.chap >= 3 && S.company.empty()) S.company = "Taller Espacial del Sur"; S.save(); break; } const SJob* j = nullptr; for (auto& q : S.jobs) if (q.chap <= S.chap && !S.done.count(q.id)) { bool ok = true; for (auto& r : q.req) if (!S.done.count(r)) ok = false; if (ok) { j = &q; break; } }
        if (!j) { printf("\nno quedan trabajos: %zu de %zu hechos, capitulo %s\n", S.done.size(), S.jobs.size(), S.chapter().id.c_str()); break; }
        Craft c; bool have = craft(j->craft, c); S.active = j->id; std::string buy; double need = 0; bool stuck = false;
        for (int g = 0; have && g < 40; g++) { auto m = S.missing(c); if (m.empty()) break; const SUp* u = S.partUp(*m[0]); if (!u) { printf("   !! %s usa %s, que todavia no se puede tener (%s)\n", j->craft.c_str(), m[0]->id.c_str(), S.partWhy(*m[0]).c_str()); bad++; break; }
            const SUp* w = u; for (int k = 0; k < 6; k++) { bool ch = false; for (auto& r : w->req) if (!S.have.count(r)) for (auto& q : S.ups) if (q.id == r) { w = &q; ch = true; break; } if (!ch) break; } if (w->prize || w->chap > S.chap) { printf("   !! %s necesita %s, que no esta a la venta en este capitulo\n", j->craft.c_str(), w->id.c_str()); bad++; break; }
            for (int k = 0; k < 30 && S.money < w->cost; k++) { if (S.credit() > w->cost - S.money) { S.borrow(w->cost - S.money); buy += " +prestamo"; break; } if (S.board.empty()) { stuck = true; break; } SJob b = S.board[0]; Craft bc; bool bh = craft(b.craft, bc); fly(b, bh, bc); extra++; S.active = j->id; } if (S.money < w->cost) { printf("   !! no alcanza para %s (%s): plata %s, credito %s\n", w->id.c_str(), cash(w->cost).c_str(), cash(S.money).c_str(), cash(S.credit()).c_str()); bad++; stuck = true; break; }
            need += w->cost; buy += " " + w->id; S.buy(*w); }
        double pr = 0, k = have ? S.cost(c, &pr) : 0; for (int g = 0; g < 30 && have && S.money + S.credit() < k; g++) { if (S.board.empty()) break; SJob b = S.board[0]; Craft bc; bool bh = craft(b.craft, bc); fly(b, bh, bc); extra++; S.active = j->id; } if (have && S.money + S.credit() < k) { printf("   !! no alcanza para el vuelo de %s: cuesta %s, plata %s + credito %s\n", j->id.c_str(), cash(k).c_str(), cash(S.money).c_str(), cash(S.credit()).c_str()); bad++; }
        S.active.clear(); std::string id = j->id, cr = j->craft; double pay = S.payOf(*j); fly(*j, have, c); if (!have) warn++; printf("%-18s %-20s cuesta %10s  paga %10s  plata %10s  deuda %10s%s%s%s\n", id.c_str(), have ? cr.c_str() : ("(falta " + cr + ")").c_str(), cash(k).c_str(), cash(pay).c_str(), cash(S.money).c_str(), cash(S.debt).c_str(), buy.empty() ? "" : "  compra", buy.c_str(), stuck ? " TRABADO" : ""); (void)need;
    }
    printf("\n%d problemas, %d planos que faltan, %d contratos extra para juntar plata, fin: %s, %s\n", bad, warn, extra, S.chapter().id.c_str(), dayStr(A.world.t).c_str()); Jobs::get().stop(); fflush(stdout); std::_Exit(bad ? 1 : 0);
}

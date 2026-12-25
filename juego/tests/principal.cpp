#include "prueba.h"
#include <cstring>
int gFallos = 0, gChequeos = 0;
int main(int argc, char** argv) { // pruebas [filtro ...]
    ig::fs::init(std::getenv("IGNIS_DATOS") ? std::getenv("IGNIS_DATOS") : "./"); ig::Jobs::get().start(3); int n = 0; std::vector<Prueba*> v; for (Prueba* p = Prueba::cab(); p; p = p->sig) v.push_back(p); std::reverse(v.begin(), v.end());
    for (Prueba* p : v) { bool ok = argc < 2; for (int i = 1; i < argc; i++) if (strstr(p->n, argv[i])) ok = true; if (!ok) continue; int a = gFallos; double t0 = ig::nowSeconds(); printf("- %s\n", p->n); fflush(stdout); p->f(); printf("  %s (%.2f s)\n", gFallos == a ? "bien" : "MAL", ig::nowSeconds() - t0); n++; }
    printf("%d pruebas, %d chequeos, %d fallos\n", n, gChequeos, gFallos); ig::Jobs::get().stop(); return gFallos ? 1 : 0;
}

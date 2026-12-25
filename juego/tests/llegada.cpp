// Como llegan las naves a la orbita: sin el lanzador gastado y con lo que sobra de la ultima etapa.
#include "prueba.h"
#include "naves.h"
#include "sim/llegada.h"
#include "sim/stats.h"
using namespace ig;

static Craft deSerie(const char* n) { std::string t; Json j; Craft c; if (fs::readText(fs::data(strf("naves/%s.json", n)), t) && Json::parse(t, j)) c.load(j); c.layout(); return c; }
PRUEBA(llegada_orbita) {
    listo();
    for (const char* n : {"capsula_estacion", "capsula_orbita", "tanquero", "estacion_nucleo", "luna_orbita", "luna_sobrevuelo", "luna_alunizador", "luna_tripulada", "marte_sonda", "marte_aterrizador", "condor1", "condor1_cubesats", "gigante", "iss"}) for (int sola = 0; sola < 2; sola++) {
        Craft c = deSerie(n); if (c.parts.empty()) { INFO("%s: no se pudo leer", n); SI(false); continue; } Vessel a = Vessel::fromCraft(c), v = comoLlega(c, sola ? 9450 : 9360, sola); int cof = 0; for (auto& p : v.parts) if (p.is(PT::Fairing)) cof++;
        INFO("%-18s %s: %3zu de %3zu piezas, %7.1f t de %7.1f t, etapa %d/%d, le quedan %5.0f de %5.0f m/s, %s%s", n, sola ? "estacion" : "orbita  ", v.parts.size(), a.parts.size(), v.mass / 1000, a.mass / 1000, v.stage, v.stages, burnPlan(v).dv(), burnPlan(a).dv(), v.controllable() ? "con mando" : "SIN MANDO", cof ? ", con cofia" : ""); SI(!v.parts.empty()); SI(v.controllable() == a.controllable()); SI(v.mass > 0 && v.mass <= a.mass + 1);
    }
}

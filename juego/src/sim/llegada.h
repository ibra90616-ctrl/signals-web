// Ignis — como llega una nave a la orbita: sin las etapas que gasto para subir y con lo que le sobra a la que la dejo ahi.
#pragma once
#include "sim/stats.h"

namespace ig {

// dv: lo que cuesta la subida (m/s, con perdidas). sola: suelta tambien la ultima etapa del lanzador si lo que queda arriba puede volar por su cuenta (para llegar a una estacion).
// Si el cohete no alcanza la orbita, o no tiene lanzador, vuelve entera.
Vessel comoLlega(const Craft& c, double dv, bool sola);

} // namespace ig

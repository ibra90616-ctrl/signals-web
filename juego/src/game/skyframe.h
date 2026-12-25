// Arma el entorno celeste de un cuadro: Sol, Luna, planetas y orientacion segun el cuerpo y la hora.
#pragma once
#include "gfx/render.h"
#include "sim/body.h"

namespace ig {
// Rellena sol, luna, rotacion y agrega astros y planetas al renderizador. El marco es el fijo del cuerpo 'b'; f.view debe estar puesta.
void skyFrame(FrameDesc& f, Renderer& r, BodyId b, double t);
// Busca la hora (a partir de t0) en que el Sol esta a la elevacion pedida (rad) en un lugar; tarde: si va bajando.
double timeForSun(BodyId b, double lat, double lon, double t0, double elev, bool afternoon);
} // namespace ig

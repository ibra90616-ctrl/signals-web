// Ignis — mundo abierto: la Tierra de verdad, con sus calles, sus casas y su gente. Se maneja un auto, se camina o se vuela por cualquier lugar del planeta.
#pragma once
#include "game/app.h"

namespace ig {

struct SalidaMundo { double lat = 13.6996, lon = -89.1925 /* grados */, rumbo = NAN /* desde el norte hacia el este, grados; NAN: a lo largo de la calle */, hora = 10; int clima = 1; std::string nombre, vehiculo = "torogoz"; int color = 0; bool pie = false /* empezar caminando */, justo = false /* ahi mismo, no en la calle mas cercana */, puente = false /* arriba del puente, no en lo que hay abajo */, zoom = true /* llegar bajando desde el espacio */, sigue = false /* la camara ya viene bajando desde el globo: sin fundido */; double desde = 2.7e6 /* altura desde la que baja (m) */, alto = 0 /* m sobre el suelo: empezar volando */; int mes = 0 /* 1 a 12: a mediados de ese mes, para que el sol le de de frente a lo que se mira; 0: la fecha del juego */; };   // clima: 0 despejado, 1 algunas nubes, 2 nublado, 3 lluvia, 4 tormenta
double fechaMundo(const SalidaMundo& s); std::unique_ptr<Scene> makeAbierto(SalidaMundo s); std::unique_ptr<Scene> makeLugares();   // makeLugares: el globo para elegir a donde ir

} // namespace ig

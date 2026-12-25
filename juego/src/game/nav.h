// Ignis — lo que comparten el tablero de vuelo, el mapa y el piloto automatico: objetivo elegido y cuenta de la maniobra.
#pragma once
#include "game/viaje.h"

namespace ig {

struct Nav {
    int body = NO_BODY; u32 ship = 0; int port = -1, own = -1;      // objetivo: un astro, o una nave con su boca de acople; own: boca propia
    dvec3 site; bool hasSite = false; BodyId siteBody = EARTH;      // lugar elegido para aterrizar (direccion en el marco fijo de su cuerpo)
    double warpTo = NAN;                                            // acelerar el tiempo hasta esta hora (NAN = no)
    dvec3 rem; bool burning = false; double remT = 0;               // delta-v que falta de la maniobra actual (inercial) mientras se ejecuta a mano; remT: hora de la maniobra a la que corresponde
    Voyage voy; bool trip(u32 id) const { return voy.on() && voy.ship == id; }   // piloto de viaje: la nave que lo tiene no se maneja a mano desde el mapa
    void clear() { body = NO_BODY; ship = 0; port = own = -1; }
};
// Posicion y velocidad del objetivo respecto del cuerpo de la nave, en su marco inercial. Falso si no hay objetivo.
bool targetState(const World& w, const Vessel& v, const Nav& n, dvec3& r, dvec3& vel);

} // namespace ig

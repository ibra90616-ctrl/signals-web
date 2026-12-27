// Ignis — pedidos HTTP(S) con rangos, para los mapas del mundo. Windows: WinHTTP. Linux: libcurl, que se busca al arrancar. Si no hay con que pedir, el juego sigue sin mapas.
#pragma once
#include "core/base.h"

namespace ig::red {

struct Resp { int code = 0; std::vector<u8> body; bool ok() const { return code == 200 || code == 206; } };   // code 0: no hubo respuesta (sin internet, tiempo agotado o cortado)
bool available();
// Espera la respuesta; se puede llamar desde cualquier hilo. len 0: el recurso entero. wait: segundos hasta rendirse.
Resp get(const std::string& url, u64 off = 0, u64 len = 0, double wait = 30);
void cut(bool on);                    // true: corta lo que esta en camino y no deja empezar nada (al salir)
u64 bytes();                          // cuanto se bajo desde que arranco
bool offline();                       // true: los ultimos pedidos quedaron sin respuesta
void simulateOffline(bool on);        // pruebas: hace como si no hubiera internet

} // namespace ig::red

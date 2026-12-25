// Ignis — lo que el juego le pide al sistema fuera de la ventana: registro a archivo, informe y volcado al fallar, avisos
// al jugador (siempre en espanol e ingles) y datos de la maquina. Windows y Linux.
#pragma once
#include "core/core.h"

namespace ig::sys {

// Primera linea de main(). Arma el informe de fallos, abre el registro en la carpeta del usuario y atiende --version y --aviso-fallo.
// Si devuelve falso hay que salir enseguida con 'code'.
bool install(int argc, char** argv, int& code);
// Carpeta del usuario, terminada en barra (la misma que Platform::prefDir). Adentro: registro.txt, registro-anterior.txt y fallos/.
const std::string& userDir();
const std::string& exeDir();   // carpeta del ejecutable, terminada en barra
const char* version();
// Dato que sale en el informe de fallos: placa de video, escena, cohete... Volver a llamarla con el mismo nombre lo cambia.
void note(const char* key, const std::string& value);
// Ventana de aviso del sistema, con los dos idiomas. Con IGNIS_SIN_VENTANAS=1 solo va al registro.
void alert(const std::string& es, const std::string& en, bool error = true);
// Platform::init devolvio falso: averigua por que (placa vieja, sin controlador, sin pantalla) y se lo explica al jugador.
void startupFailed();
// Abre una carpeta o un archivo con el programa del sistema.
void openPath(const std::string& path);
// Idioma del sistema para la primera vez: 0 espanol, 1 ingles (cualquier otro idioma). En Windows no existe la variable LANG.
int systemLang();

} // namespace ig::sys

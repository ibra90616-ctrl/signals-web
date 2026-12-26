// Ignis — herramientas internas del armado facil: las comparten facil.cpp y cortes.cpp. Afuera se usa facil.h.
#pragma once
#include "sim/facil.h"

namespace ig::facil {

inline CraftPart& P(Craft& c, int uid) { return c.parts[(size_t)maxv(0, c.index(uid))]; }
inline const CraftPart& P(const Craft& c, int uid) { return c.parts[(size_t)maxv(0, c.index(uid))]; }
bool acelerador(const PartDef& d); bool esMotor(const PartDef& d); bool auxiliar(const PartDef& d); bool axial(const Node& n);
Attach junta(int pn, int cn); Attach costado(double z, double az);
double zBajo(const CraftPart& p); double zAlto(const CraftPart& p); double dAbajo(const CraftPart& p); double dArriba(const CraftPart& p);
bool reraiz(Craft& c, int i);                                                          // esa pieza pasa a ser la raiz (solo si todas las uniones del camino son de pila, sin corrimientos)
void ordena(Craft& c);                                                                 // la raiz primero y los padres antes que los hijos
Hecho no(const std::string& es, const std::string& en); Hecho si(int uid, int n, const std::string& es, const std::string& en);
const PartDef* buena(std::initializer_list<const char*> ids, const Hay& hay);          // la primera de la lista que se puede usar
std::vector<int> secciones(const Craft& c);                                            // por pieza: el separador que la corta de la de al lado, o la raiz
int cuerpoBajo(const Craft& c, const std::vector<int>& pl); std::vector<int> motoresDe(const Craft& c, int i); int encima(const Craft& c, int i);
int inserta(Craft& c, int uid, int nudo, const std::string& id, double D, double L, double D2 = 0);   // mete una pieza justo debajo (0) o encima (1) de otra; devuelve su uid
void desarma(Craft& c, int uid);                                                       // la saca de la pila y junta lo de arriba con lo de abajo
int etapaNueva(Craft& c, int uid, const PartDef* sd = nullptr);                        // separador (ese, o el que convenga) e interetapa debajo de una pieza con motores; devuelve la interetapa
std::vector<int> separadoresDe(const Craft& c, int i);                                 // separadores radiales que cuelgan de esa pieza (uid)
void barras(Craft& c, int uidNucleo, int uidSep);                                      // barras entre el nucleo y el booster grande de ese separador, arriba y abajo

} // namespace ig::facil

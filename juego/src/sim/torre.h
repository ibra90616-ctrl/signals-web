// Ignis — torre de captura: dos brazos con riel que giran sobre bisagras verticales y se cierran alrededor de la nave que baja con pasadores (PT::CatchPin).
// El estado vive en World::towers: la fisica apoya ahi los pasadores, la escena lo dibuja y la partida lo guarda.
#pragma once
#include "sim/vessel.h"

namespace ig {

struct Pines { int n = 0; dvec3 c, ax{1, 0, 0}; double r = 0; };                    // pasadores de una nave: cuantos, centro de las zapatas (ejes de la nave), rumbo del par y distancia al eje
Pines pines(const Vessel& v); dvec3 zapata(const VPart& p, int lado);              // zapata: punto de apoyo en ejes de la pieza (lado -1, 1: puntas; 0: centro)
double casco(const Vessel& v, double z);                                           // radio del cuerpo a esa altura (ejes de la nave)

struct CatchTower {
    std::string id; BodyId body = EARTH; dvec3 o; dmat3 B{dvec3(1, 0, 0), dvec3(0, 1, 0), dvec3(0, 0, 1)};   // marco del lugar, fijo al cuerpo: X este, Y norte, Z arriba, girado con el lugar
    dvec3 piv[2]{{-17, -5.9, 82.5}, {-17, 5.9, 82.5}}; double yaw0[2]{-38 * DEG, 38 * DEG};                 // bisagras de los brazos (0 derecho, 1 izquierdo) y rumbo de cada uno cuando esta abierto; cerrado apunta a +X
    double r0 = 9.6, r1 = 23.6, rail = 2.75, goma = 1.36, hang = 17, floor = 21;                            // de la malla captura_brazo: el riel va de r0 a r1 de la bisagra y esta 'rail' mas arriba; goma: medio ancho con las defensas; hang: donde cuelga la nave; floor: altura de la mesa de abajo
    double arm[2]{0, 0}, av[2]{0, 0}; bool close = false; u32 who = 0;                                      // 0 abierto, 1 cerrado (pasa de 1 si la nave es mas fina); av: por segundo; who: la nave que atrapa o tiene colgada

    double yaw(int i) const { return yaw0[i] * (1 - arm[i]); }
    dvec3 spot() const { return {(piv[0].x + piv[1].x) * .5 + hang, (piv[0].y + piv[1].y) * .5, piv[0].z + rail}; }   // punto de captura: al medio de los brazos cerrados, a la altura del riel
    dvec3 at(const dvec3& p) const { return o + B * p; } dvec3 local(const dvec3& f) const { return tmul(B, f - o); }   // del marco del lugar al fijo del cuerpo y al reves
    dvec3 enBrazo(int i, const dvec3& p) const { const double a = -yaw(i), c = std::cos(a), s = std::sin(a); const dvec3 d = p - piv[i]; return {c * d.x - s * d.y, s * d.x + c * d.y, d.z}; }   // x a lo largo del brazo, y de costado
    double aprieta(const Vessel& v, const dquat& rot, int i, dvec3* pt = nullptr, dvec3* n = nullptr) const;   // cuanto entra la goma del brazo i en el casco (negativo: lo que falta); pt y n: punto y empuje, en el marco del lugar
    void solids(Collider out[4]) const;                                             // cajas de los dos brazos en su posicion actual
    bool fromSite(const Json& site);                                                // lee bisagras y abertura de un sitio (piezas con papel captura_der y captura_izq); falso si no tiene
};
bool loadTower(const std::string& place, CatchTower& t);                            // lugar de datos/lugares.json con torre: la deja puesta en el terreno

} // namespace ig

// Ignis — piloto automatico: ascenso a orbita, maniobras, aterrizaje propulsado, regreso del acelerador, encuentro, acople y manejo de rovers.
// Solo escribe en Vessel::ctl y pide etapas a World; nunca toca la fisica.
#pragma once
#include "sim/world.h"

namespace ig {

enum class AP : u8 { Off, Ascent, Circularize, Node, Land, Return, Hover, Entry, Rendezvous, Dock, Drive };
struct ApParams {
    double alt = 200e3, inc = NAN, lan = NAN, roll = NAN;       // ascenso: altura de la orbita (m), inclinacion (rad, NAN = la minima posible desde ahi) y nodo (NAN = libre; si no, espera la ventana)
    double gLimit = 4, qLimit = 35e3; bool autoStage = true, circularize = true;
    dvec3 site; bool hasSite = false;                            // aterrizaje y regreso: lugar elegido (direccion unitaria en el marco fijo del cuerpo); sin lugar, baja donde caiga
    u32 target = 0; int port = -1, ownPort = -1;                 // encuentro y acople: vehiculo y boca (pieza) de destino y propia; -1 = la mejor
    double speed = 4;                                            // manejo de rovers: m/s hasta 'site'
};
class Autopilot {
public:
    AP mode = AP::Off; ApParams p; std::string msg[2]; bool done = false, failed = false; double eta = NAN;   // msg: que esta haciendo ahora, en espanol y en ingles
    std::vector<Maneuver> nodes;                                 // maniobras por ejecutar (las que planea el jugador en el mapa y las que calcula el piloto)
    void start(AP m, const ApParams& q, World& w, Vessel& v); void stop(Vessel& v);
    void update(World& w, Vessel& v, double dt);                 // una vez por cuadro, antes de World::update
    double warpHint(const World& w, const Vessel& v) const;      // cuanto se puede acelerar el tiempo sin perderse la proxima accion
private:
    int ph_ = 0; double t0_ = 0, tm_ = 0, a_ = 0, b_ = 0, best_ = 1e30; dvec3 x_, y_; std::vector<double> mem_;
};
// Calculos de planificacion que tambien usa el mapa.
Maneuver planCircularize(BodyId b, double t, const dvec3& r, const dvec3& v, bool apo);
Maneuver planChangeAlt(BodyId b, double t, const dvec3& r, const dvec3& v, bool atApo, double newAlt);     // lleva el lado opuesto a esa altura
Maneuver planMatchPlane(BodyId b, double t, const dvec3& r, const dvec3& v, const dvec3& normal);
bool planTransfer(BodyId b, double t, const dvec3& r, const dvec3& v, BodyId to, Maneuver& out, double* tArr = nullptr);   // salida hacia la Luna o hacia otro planeta (elige fecha cercana)
bool planRendezvous(BodyId b, double t, const dvec3& r, const dvec3& v, const dvec3& tr, const dvec3& tv, std::vector<Maneuver>& out);
struct Porkchop { int n = 0, m = 0; double t0 = 0, dt = 0, tof0 = 0, dtof = 0; std::vector<float> dv; int bi = -1, bj = -1; };   // dv total (m/s) por fecha de salida (n) y duracion (m)
Porkchop porkchop(BodyId from, BodyId to, double t0, double span, int n, int m);

} // namespace ig

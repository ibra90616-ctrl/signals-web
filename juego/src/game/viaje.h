// Ignis — piloto de viaje: lleva la nave de un astro a otro encadenando maniobras del piloto automatico (salida, retoques de rumbo y freno al llegar).
// Solo cuentas y ordenes: no toca la pantalla, asi se puede probar solo.
#pragma once
#include "game/map_plan.h"

namespace ig {

class Voyage {
public:
    enum class Ph : u8 { Off, Leave, Coast, Fix, Fall, Brake };
    enum class Out : u8 { None, Info, Done, Fail };                                                  // si despues de un paso hay algo para avisar (msg)
    Ph ph = Ph::Off; u32 ship = 0; BodyId to = MOON; double t0 = 0, tArr = 0, alt = 1e5, next = NAN; bool brake = true;   // t0: hora de la salida; tArr: hora del paso mas cercano; alt: a que altura; next: hora de lo proximo que hace
    std::string msg[2], now[2];                                                                       // el ultimo aviso y en que anda, en espanol y en ingles
    bool on() const { return ph != Ph::Off; } const char* name(bool en) const;                         // "a la Luna"
    void leave(World& w, Vessel& v, Autopilot& ap, double& warpTo, BodyId to, const mapa::TripPlan& p, double alt, bool brake);   // desde una orbita, con la maniobra de salida ya puesta en ap.nodes
    void follow(World& w, Vessel& v, double& warpTo, BodyId to, double tArr, double alt, bool brake);  // ya en camino
    void stop(Vessel& v, Autopilot& ap, double& warpTo);
    Out step(World& w, Vessel& v, Autopilot& ap, double& warpTo);                                      // una vez por cuadro, despues de Autopilot::update. warpTo: hasta que hora se puede acelerar el tiempo
private:
    std::vector<double> cor_; bool sched_ = false; int nFix_ = 0, nLow_ = 0, nRound_ = 0; Ph back_ = Ph::Coast; double wait_ = NAN; bool away_ = false;
    Out say(Out o, const std::string& es, const std::string& en); Out fail(Vessel& v, Autopilot& ap, double& warpTo, const std::string& es, const std::string& en); Out burn(World& w, Vessel& v, Autopilot& ap, double& warpTo, const Maneuver& m, Ph p, const std::string& es, const std::string& en);
    Out coast(World& w, Vessel& v, Autopilot& ap, double& warpTo); Out fall(World& w, Vessel& v, Autopilot& ap, double& warpTo); Out arrived(World& w, Vessel& v, Autopilot& ap, double& warpTo); void until(World& w, double& warpTo, double t);
};
// Maniobra chica dentro de 'lead' segundos para que el punto mas bajo de la trayectoria quede a la altura pedida, sin cambiar de plano ni de sentido.
bool planLow(BodyId b, double t, const dvec3& r, const dvec3& v, double lead, double alt, Maneuver& m);

} // namespace ig

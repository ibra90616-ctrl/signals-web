// Ignis — hazanas: mira el mundo en cada cuadro y avisa que logro de datos/logros.json se gano y que estadistica cambio.
// No sabe nada de Steam ni de la pantalla (la aplicacion le conecta tres funciones), asi que se prueba solo: tests/hazanas.cpp.
#pragma once
#include "sim/world.h"
#include <map>
#include <set>

namespace ig {

class Feats : NoCopy {
public:
    static Feats& get();
    std::function<void(const char*)> unlock; std::function<void(const char*, double)> add, best;   // Steam::unlock, Steam::add y Steam::best
    void open(const std::string& file);                              // lo que hay que recordar entre partidas y no es un logro: piezas que ya volaron, que hizo cada lanzamiento...
    void close();                                                    // guarda si hace falta
    void step(World& w, double dt);                                  // una vez por cuadro, despues de avanzar el mundo y ANTES de vaciar w.events. dt: segundos reales; 0 en pausa
    void person(World& w, BodyId b, const dvec3& fixedPos);          // en cada cuadro en que el jugador maneja a la persona (pies, marco fijo del cuerpo)
    void flow(const Vessel& v, int from, int to, double kg);         // despues de World::transfer: lo que paso de un tanque a otro
    bool won(const std::string& id) const { return said_.count(id) > 0; }   // ganado en esta sesion
    void clear();                                                    // olvida todo (pruebas)
private:
    struct Launch { double alt0 = 0; int from = 0; u32 f = 0; dvec3 at; std::set<u32> back; std::set<int> lit; double tSep = -1, tIgn = -1; };   // un despegue; todos los pedazos comparten la hora de despegue (Vessel::t0), que es la clave
    struct Ship { double t0 = -1, still = 0, ch0 = -1, fuel = -1, flow = 0; size_t links = 0; int chutes = 0; bool air = false, down = false, broke = false, two = false; };
    std::map<double, Launch> L_; std::unordered_map<u32, Ship> S_; std::set<std::string> said_, flown_; std::vector<double> lost_; double acc_ = 0, isru_ = 0, km_ = 0, save_ = 0; u32 worlds_ = 0; bool dirty_ = false; std::string file_;
    static bool came(const Launch& l, BodyId b);   // llego desde otro mundo o desde la orbita: empezar parado en Marte no vale como aterrizar en Marte
    void win(const char* id); void sum(const char* id, double v); void top(const char* id, double v); void world(BodyId b, const char* id);
    Launch* of(double t0); bool station(const Vessel& v); void mark(const Vessel& v, u32 f); u32 flags(const Vessel& v);
    void lift(const Vessel& v, Launch& l); void land(const Vessel& v, Ship& s, Launch& l, double t); void events(World& w); void slow(World& w); void save();
};

} // namespace ig

// Ignis — objetivos de los trabajos: que pide cada uno y si el vuelo lo esta cumpliendo. No dibuja nada: se prueba solo.
#pragma once
#include "sim/world.h"

namespace ig {

enum class GK : u8 { Alt, Band, Vel, Mach, Time, Soft, Near, Far, Part, Stages, Paint, Gmax, Mass, Orbit, Sat, Land, Crew, Home, Dock, Flow, Flyby, Flag, Walk, Drive, Station, Base, Booster, Isru, Haul, COUNT };
// a, b, c, d segun el tipo (metros, m/s, segundos, kg, grados); id: pieza o tipo de pieza que tiene que estar; n: cuantas.
struct Goal {
    GK k = GK::Alt; double a = 0, b = 0, c = 0, d = 0; int n = 1; BodyId body = EARTH, from = NO_BODY; std::string id, txt[2];   // from: la nave que vuelve tiene que haber pisado ese astro
    bool rule() const { return k == GK::Gmax; }                               // regla: se cumple mientras no se rompa
    bool design() const { return k == GK::Part || k == GK::Paint || k == GK::Mass || k == GK::Crew; }   // se sabe mirando el diseno, antes de volar
};
bool goalLoad(const Json& j, Goal& g, std::string* err = nullptr, const std::string& desde = {});   // desde: el del trabajo, si la meta no trae el suyo
const char* goalBody(BodyId b);                                               // como se escribe el astro en los datos
std::string goalText(const Goal& g, int lang);                                // frase corta: "Subir a 100 m o mas"
bool goalDesign(const Goal& g, const Craft& c, double mass, double* have = nullptr);   // objetivos de diseno: el cohete armado ya cumple?
int crewOf(const VPart& p); int crewOf(const Vessel& v); int seatsOf(const PartDef& d); int seatsOf(const VPart& p);

class Tracker {
public:
    std::vector<Goal> goals; std::vector<u8> st; std::vector<double> val;    // st: 0 falta, 1 cumplido, 2 fallado; val: hasta donde se llego
    bool on = false, over = false; u32 first = 0, main = 0;                   // naves de este vuelo: id >= first; main: la que lleva el mando. over: ya se poso (o se perdio) y no hay mas que medir
    void begin(const std::vector<Goal>& g, const Craft& c, World& w, u32 id, const std::vector<u8>* keep = nullptr);
    void events(const World& w); void step(World& w, double dt);
    void flag(BodyId b); void walked(BodyId b, double m); void flow(double kg);
    bool all() const; bool failed() const; int count() const;
    Json save() const; bool load(const Json& j, const std::vector<Goal>& g);
private:
    struct Ship { double touch = 0, still = 0, alt = 0, fuel = -1; bool broke = false, air = false, down = false, crash = false; /* crash: algo se aplasto o exploto desde el ultimo despegue */ }; std::unordered_map<u32, Ship> ships; std::vector<int> burns; std::vector<double> hold; BodyId b0 = EARTH; dvec3 pad; double padAlt = 0, lost = 0; dvec3 lastR;
    void set(size_t i, bool ok, double v); const Vessel* pick(const World& w, const Goal& g) const;
};

} // namespace ig

// Ignis — mundo: todos los vehiculos a la vez, separaciones, roturas, explosiones, choques entre vehiculos y paso del tiempo.
#pragma once
#include <functional>
#include "sim/torre.h"

namespace ig {

struct GroundProp { const PartDef* def = nullptr; double D = 0, L = 0, D2 = 0; dvec3 pos; dquat rot; Paint paint; BodyId body = EARTH; };   // equipo de tierra fijo (marco del cuerpo)
struct LaunchSite { BodyId body = EARTH; double lat = 0, lon = 0, alt = NAN, yaw = 0; double tilt = 0, tiltDir = 0; };                // alt: altura donde apoya (NAN = el suelo); tilt: inclinacion de la guia
inline std::vector<Port> ports(const Vessel& v) { return v.bocas; }                               // bocas de acople, libres y ocupadas
struct Fragment { dvec3 pos, vel; double mass = 0, size = 0; };

struct Plano { BodyId b = EARTH; double lat = 0, lon = 0, r1 = 0, r2 = 0, h = 0; };   // suelo emparejado donde no hay base; se guarda con la partida: lo que quedo apoyado ahi tiene que encontrarlo igual

class World : NoCopy {
public:
    void nivela(BodyId b, double lat, double lon, double r1, double r2);   // empareja el suelo para apoyar una nave
    void suelos();                                                          // vuelve a emparejar lo que trajo una partida guardada
    double t = 0; Weather wx; std::vector<std::unique_ptr<Vessel>> vessels; std::vector<SimEvent> events; std::vector<Collider> boxes; BodyId boxBody = EARTH; std::vector<Obstacle> rocks; BodyId rockBody = NO_BODY; std::vector<CatchTower> towers; std::vector<GroundProp> props; std::vector<Plano> planos; u32 focus = 0; bool failures = true, cuida = true, limita = true; double resist = 2; double warp = 1; bool paused = false;
    Vessel* add(Vessel&& v); Vessel* find(u32 id); Vessel* active() { return find(focus); } void clear();
    // Pone el cohete en su lugar de despegue. mode: 0 automatico, 1 mesa con sujecion, 2 guia o varilla, 3 suelto sobre el suelo
    Vessel* launch(const Craft& c, const LaunchSite& s, int mode = 0);
    Vessel* place(Vessel&& v, BodyId b, const dvec3& r, const dvec3& vel, const dquat& q);       // en orbita (marco inercial del cuerpo)
    void update(double realDt);              // avanza realDt * warp
    void advance(double dt);                 // avanza dt con fisica completa
    std::function<void(double)> piloto;      // se llama al empezar cada tramo de fisica completa: asi el piloto automatico corre al ritmo de la simulacion (50 veces por segundo) y no al de los cuadros
    void stage(Vessel& v); void ignition(Vessel& v);   // siguiente etapa; suelta la sujecion cuando empuja lo suficiente
    bool railsOk(const Vessel& v, std::string* why = nullptr) const; double maxWarp(const Vessel& v, std::string* why = nullptr) const;
    void blast(BodyId b, const dvec3& fixedPos, double tnt, u32 src);   // onda expansiva: rompe lo que alcanza
    Env env(const Vessel& v, double tt) const;
    CatchTower* tower(const std::string& id); void addTower(const CatchTower& t);                 // torres de captura; volver a poner una conserva como estaban los brazos
    // Acople: dos naves quedan unidas en un solo vehiculo (b pasa a ser parte de a). La captura es automatica cuando dos bocas compatibles llegan alineadas y despacio.
    bool dock(u32 a, int portA, u32 b, int portB); u32 undock(Vessel& v, int port);              // port: indice de la pieza; undock devuelve el id de la nave que se suelta (0 si no se puede)
    double transfer(Vessel& v, int from, int to, double kg);                                      // trasvase de propelente entre dos tanques del mismo vehiculo; devuelve lo que paso
    Json save() const; bool load(const Json& j, std::string* err = nullptr);                      // universo completo: hora, clima, naves con su estado, equipo de tierra
    void jump(double t2);                                                                         // salta de una vez a otra hora (t2 > t): en orbita sigue su trayectoria, posada queda quieta; lo que iba cayendo por el aire se pierde (evento Info)
    bool toggle(Vessel& v, int part);                                                             // acciona una pieza segun su estado: motor, paracaidas, separador, patas, paneles, boca... Falso si no hizo nada
    int state(const Vessel& v, int part, std::string* es = nullptr, std::string* en = nullptr) const;   // frase corta de estado; 0 apagado, 1 activo, 2 roto
private:
    u32 next_ = 1; double acc_ = 0; void settle(Vessel& v, Env& e, std::vector<std::unique_ptr<Vessel>>& born); void separate(Vessel& v, int k, Env& e, std::vector<std::unique_ptr<Vessel>>& born); void remove(Vessel& v, int k, Env& e, bool boom, std::vector<std::unique_ptr<Vessel>>& born); void cut(Vessel& v, int k, std::vector<std::unique_ptr<Vessel>>& born, double dv = 0); void collide(Vessel& a, Vessel& b, double h); void rails(Vessel& v, double dt); void soi(Vessel& v); void prune(); void torres(double h);
    struct Soft { u32 a = 0, b = 0; int ua = 0, ub = 0; double t0 = 0; }; std::vector<Soft> soft_; std::unordered_map<u64, double> nocap_; void capture(double h); void letGo(size_t i); void park(Vessel& v, const Env& e);   // enganches cerrandose y pares recien soltados que no se vuelven a agarrar hasta alejarse
    struct Blast { BodyId b; dvec3 p; double tnt; u32 src; double at; }; std::vector<Blast> pend_; std::unordered_map<u64, double> apart_;
};

} // namespace ig

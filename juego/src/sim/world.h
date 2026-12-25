// Ignis — mundo: todos los vehiculos a la vez, separaciones, roturas, explosiones, choques entre vehiculos y paso del tiempo.
#pragma once
#include "sim/vessel.h"

namespace ig {

struct GroundProp { const PartDef* def = nullptr; double D = 0, L = 0, D2 = 0; dvec3 pos; dquat rot; Paint paint; BodyId body = EARTH; };   // equipo de tierra fijo (marco del cuerpo)
struct LaunchSite { BodyId body = EARTH; double lat = 0, lon = 0, alt = NAN, yaw = 0; double tilt = 0, tiltDir = 0; };                // alt: altura donde apoya (NAN = el suelo); tilt: inclinacion de la guia
// Boca de acople: lugar, direccion hacia afuera y referencia de giro en ejes del vehiculo.
struct Port { int part = -1; dvec3 p, d, up; double D = 0; bool busy = false; };
std::vector<Port> ports(const Vessel& v);
struct Fragment { dvec3 pos, vel; double mass = 0, size = 0; };

class World : NoCopy {
public:
    double t = 0; Weather wx; std::vector<std::unique_ptr<Vessel>> vessels; std::vector<SimEvent> events; std::vector<Collider> boxes; BodyId boxBody = EARTH; std::vector<GroundProp> props; u32 focus = 0; bool failures = true; double warp = 1; bool paused = false;
    Vessel* add(Vessel&& v); Vessel* find(u32 id); Vessel* active() { return find(focus); } void clear();
    // Pone el cohete en su lugar de despegue. mode: 0 automatico, 1 mesa con sujecion, 2 guia o varilla, 3 suelto sobre el suelo
    Vessel* launch(const Craft& c, const LaunchSite& s, int mode = 0);
    Vessel* place(Vessel&& v, BodyId b, const dvec3& r, const dvec3& vel, const dquat& q);       // en orbita (marco inercial del cuerpo)
    void update(double realDt);              // avanza realDt * warp
    void advance(double dt);                 // avanza dt con fisica completa
    void stage(Vessel& v); void ignition(Vessel& v);   // siguiente etapa; suelta la sujecion cuando empuja lo suficiente
    bool railsOk(const Vessel& v, std::string* why = nullptr) const; double maxWarp(const Vessel& v, std::string* why = nullptr) const;
    void blast(BodyId b, const dvec3& fixedPos, double tnt, u32 src);   // onda expansiva: rompe lo que alcanza
    Env env(const Vessel& v, double tt) const;
    // Acople: dos naves quedan unidas en un solo vehiculo (b pasa a ser parte de a). La captura es automatica cuando dos bocas compatibles llegan alineadas y despacio.
    bool dock(u32 a, int portA, u32 b, int portB); u32 undock(Vessel& v, int port);              // port: indice de la pieza; undock devuelve el id de la nave que se suelta (0 si no se puede)
    double transfer(Vessel& v, int from, int to, double kg);                                      // trasvase de propelente entre dos tanques del mismo vehiculo; devuelve lo que paso
    Json save() const; bool load(const Json& j, std::string* err = nullptr);                      // universo completo: hora, clima, naves con su estado, equipo de tierra
private:
    u32 next_ = 1; double acc_ = 0; void settle(Vessel& v, Env& e, std::vector<std::unique_ptr<Vessel>>& born); void separate(Vessel& v, int k, Env& e, std::vector<std::unique_ptr<Vessel>>& born); void remove(Vessel& v, int k, Env& e, bool boom, std::vector<std::unique_ptr<Vessel>>& born); void cut(Vessel& v, int k, std::vector<std::unique_ptr<Vessel>>& born, double dv = 0); void collide(Vessel& a, Vessel& b, double h); void rails(Vessel& v, double dt); void soi(Vessel& v); void prune();
    struct Blast { BodyId b; dvec3 p; double tnt; u32 src; double at; }; std::vector<Blast> pend_; std::unordered_map<u64, double> apart_;
};

} // namespace ig

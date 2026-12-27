// Ignis — cosas sueltas: el poste que el auto tiro, el tacho que salio volando, un paragolpes, una rueda. Cuerpos rigidos sencillos que ruedan, se apoyan y se duermen.
#pragma once
#include "gfx/render.h"
#include "sim/vehiculo.h"

namespace ig {

class Coche;
struct Resto { MeshDraw d; int luz = -1; dvec3 cg, v, w, I{1, 1, 1}; dquat q; double m = 10, r = .5, t = 0, quieto = 0, tSon = 0; std::vector<vec3> pt; std::vector<vec4> ab; bool duerme = false, rueda = false; u8 suena = 0; };   // d.pos: origen de la malla; cg: desde ahi; pt: puntos que apoyan; suena: 0 metal, 1 plastico, 2 madera, 3 goma

class Restos {
public:
    void vacia() { v_.clear(); } size_t n() const { return v_.size(); } const std::vector<Resto>& todos() const { return v_; }
    Resto& suelta(const MeshDraw& d, double masa, const dvec3& vel, const dvec3& giro, u8 suena = 0);   // vel, giro: del centro de masa, en el marco fijo del planeta
    void empuja(Resto& r, const dvec3& en, const dvec3& dv);                                            // golpe en un punto: ese punto sale a esa velocidad
    void paso(double dt, Entorno& E, const Coche* c, const dvec3& cam);
    void draw(Renderer& R) const;
private:
    std::vector<Resto> v_; u64 id_ = 1; void uno(Resto& r, double dt, Entorno& E, const Coche* c);
};

} // namespace ig

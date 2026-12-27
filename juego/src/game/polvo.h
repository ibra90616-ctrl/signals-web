// Ignis — polvo, humo de gomas, chispas, vidrios, salpicaduras y lluvia del mundo abierto. Cada particula se mueve sola en el marco fijo de la Tierra: el aire la frena, el viento la lleva y el piso la para.
#pragma once
#include "gfx/render.h"
#include "sim/vehiculo.h"

namespace ig {

class Polvo {
public:
    float calidad = 1; vec3 viento;                                                          // viento: m/s, en el marco fijo
    void vacia() { v_.clear(); ch_.clear(); } size_t n() const { return v_.size(); }
    void humo(const dvec3& p, const vec3& v, float r, float cuanto, const vec3& c, float dura = 2, float sube = .5f);          // bocanada blanda: r: radio al salir; cuanto: opacidad
    void tierra(const dvec3& p, const vec3& v, float k, const vec3& c);                       // polvo y terroncitos que levanta una rueda. k: 0..1
    void agua(const dvec3& p, const vec3& v, float k);                                        // salpicadura
    void chispas(const dvec3& p, const vec3& v, const vec3& hacia, int n, float rapido = 7);
    void fuego(const dvec3& p, const vec3& v, float r, float dura = .6f);                      // una llamarada; el humo negro va aparte
    void vidrio(const dvec3& p, const vec3& v, int n);                                        // granitos de vidrio templado
    void pedacitos(const dvec3& p, const vec3& v, int n, const vec3& c, float r = .012f);      // plastico, pintura, astillas
    void hojas(const dvec3& p, const vec3& v, int n, const vec3& c);
    template <class F> void chorros(F&& f) const { for (auto& c : ch_) f(c.p, c.t); } void chorro(const dvec3& p, double seg) { if (ch_.size() < 6) ch_.push_back({p, seg, 0}); } // hidrante roto
    void paso(double dt, const Entorno& E); void salpica(const dvec3& cam, const vec3& fw, const Entorno& E, double dt, double llu); void draw(Renderer& R, const dvec3& cam) const;
private:
    struct G { dvec3 p; vec3 v, c, e; float t = 0, life = 1, r0 = .1f, r1 = .5f, a = 1, k = 1 /* freno del aire (1/s) */, g = 0, sem = 0, rot = 0, sub = 0, z = -1e9f; u8 tipo = 0; bool piso = false; }; struct Ch { dvec3 p; double t; double ac; };
    std::vector<G> v_; std::vector<Ch> ch_; double acS_ = 0; u32 s_ = 2463534242u; float u() { s_ ^= s_ << 13; s_ ^= s_ >> 17; s_ ^= s_ << 5; return (float)(s_ >> 8) * (1.f / 16777216.f); } float b() { return u() * 2 - 1; } vec3 bola() { for (;;) { const vec3 q(b(), b(), b()); if (length2(q) <= 1) return q; } } void pon(G g) { if (v_.size() < (size_t)(1500 * calidad)) { g.sem = u() * .98f; g.rot = u() * 6.28f; v_.push_back(g); } }
};

} // namespace ig

// Piedras y troncos: lo que cae encima queda apoyado y lo que va de costado no los atraviesa.
#include "prueba.h"
#include "naves.h"
using namespace ig;

struct Sitio { dvec3 d, o; dmat3 E; dquat q; };
static Sitio sitio(const LaunchSite& s) { Sitio k; k.d = geoDir(s.lat, s.lon); k.o = k.d * (body(s.body).radius + Terrain::get().surfaceAlt(s.body, k.d)); k.E = enuBasis(k.d); k.q = fromMat3(k.E); return k; }
// Suelta la nave en 'p' (este, norte, arriba respecto del sitio) con velocidad 'u' respecto del suelo; devuelve su recorrido hacia el este y el punto mas bajo que alcanzo.
static Vessel* soltar(World& w, const Craft& c, const LaunchSite& s, const Sitio& k, dvec3 p, dvec3 u) {
    const dquat B = bodyRot(s.body, w.t); const dvec3 r = B * (k.o + k.E * p); return w.place(Vessel::fromCraft(c), s.body, r, B * (k.E * u) + cross(bodyOmega(s.body, w.t), r), B * k.q);
}
PRUEBA(obstaculo_piedra) {
    listo(); World w; w.t = hora(); w.wx.wind = 0; const Sitio k = sitio(PATIO); Craft c; c.add("contrapeso", -1, {}, 2.4, 2); c.layout();
    Obstacle o; o.c = k.o; o.half = {1.5, 1.5, 1}; o.q = k.q; w.rocks.push_back(o); w.rockBody = EARTH; Vessel* v = soltar(w, c, PATIO, k, {0, 0, 2.4}, {}); const u32 id = v->id; w.advance(8); v = w.find(id); SI(v != nullptr); if (!v) return;
    dvec3 p = tmul(k.E, rotInv(bodyRot(EARTH, w.t), v->r) - k.o); INFO("contrapeso sobre una piedra de 1 m: centro a %.2f m del suelo y %.2f m de costado, velocidad %.3f m/s", p.z, std::hypot(p.x, p.y), v->fl.speed); SI(p.z > 1.45 && p.z < 2.2); SI(std::hypot(p.x, p.y) < .5); SI(v->fl.speed < .05); SI(cuenta(w, Ev::Crush) == 0);
}
PRUEBA(obstaculo_tronco) {
    listo(); for (double u : {2.5, 9., 30.}) { World w; w.t = hora(); w.wx.wind = 0; const Sitio k = sitio(PATIO); Obstacle o; o.trunk = true; o.half = {.2, .2, 11}; o.c = k.o + k.E * dvec3(3, 0, 10.5); o.q = k.q; w.rocks.push_back(o); w.rockBody = EARTH;
        Vessel* v = soltar(w, cModeloG(), PATIO, k, {0, 0, 17}, {u, 0, 0}); const u32 id = v->id; double mx = -1e9; bool vivo = true; const size_t n0 = v->parts.size(); for (int i = 0; i < 60 && vivo; i++) { w.advance(.03); v = w.find(id); if (!v) { vivo = false; break; } dvec3 p = tmul(k.E, rotInv(bodyRot(EARTH, w.t), v->r) - k.o); mx = maxv(mx, p.x); }
        INFO("contra un tronco a %.1f m/s: llega hasta %.2f m (el tronco esta a 3 m); %s, %d piezas aplastadas", u, mx, vivo ? "sigue entero" : "se rompio", cuenta(w, Ev::Crush)); SI(mx < 3); SI(mx > 2.2); if (u < 3) { SI(vivo && w.find(id) && w.find(id)->parts.size() == n0); } if (u > 20) SI(cuenta(w, Ev::Crush) + cuenta(w, Ev::Break) > 0 || !vivo); }
}

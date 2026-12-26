// Ignis — dibujo de las piezas: tamano, pintura, desgaste y partes moviles (toberas, patas, paneles, cofias, paracaidas...).
// Lo comparten el taller, el vuelo, las miniaturas y el mapa.
#pragma once
#include "gfx/render.h"
#include "sim/world.h"

namespace ig {

// Una pieza tal como se dibuja. pos y rot en el marco de la escena.
struct PartRef { const PartDef* def = nullptr; const PartPhys* ph = nullptr; const PartCfg* cfg = nullptr; const Paint* paint = nullptr; double D = 1, L = 1, D2 = 0; dvec3 pos; dquat rot; int uid = 0; double zc = 0; bool mirror = false; };   // zc: altura en el cohete, para que los disenos sigan de una pieza a la otra
// Lo que se mueve o cambia. Todo en cero = pieza cerrada, quieta y fria.
struct Pose {
    float dep = 0, defl = 0, spin = 0, steer = 0, water = -1, heat = 290, hot = 290, soot = 0, roll = 0; dvec2 gim; int half = -1; bool popped = false;   // hot: temperatura de la tobera; half: -1 cofia entera, 0 o 1 una mitad
    float infl = 0, boca = 0; bool torn = false; dvec3 cdir{0, 0, 1}; dvec3 sun; u8 mark = 0; float echada = 0; double suelo = 0; dvec3 viento;                                                                        // infl: cuanto se abrio el paracaidas; cdir y sun: ejes de la escena; echada: la punta suelta ya apoyada en el suelo, que esta a esta distancia del centro del mundo (0 si no se sabe)
};
// Una malla ya ubicada. Con at() se sacan sus enganches (llamas, luces, camaras).
struct Piece { const Mesh* m = nullptr; dvec3 p; dquat q; float s = 1, dz = 0, taper = 1, coneK = 0, zk = 1; bool main = false, hide = false, hot = false; int sub = 0; float mirror = 1;
    dvec3 at(const Socket& k) const { return p + q * dvec3(k.at(s, dz, taper, zk)); } dquat rot(const Socket& k) const { return q * dquat(k.rot); } };
void placePart(const PartRef& r, const Pose& s, std::vector<Piece>& out);
void drawPart(std::vector<MeshDraw>& out, const PartRef& r, const Pose& s, u64 key, double t);
PartRef refOf(const CraftPart& p, const dvec3& o, const dquat& q); PartRef refOf(const VPart& p, const dvec3& o, const dquat& q);
bool hitPart(const PartRef& p, const dvec3& ro, const dvec3& rd, double& t, dvec3& lp);   // rayo contra una pieza: distancia y punto tocado en sus ejes
void initCraftView();                                                     // mallas propias: tela de paracaidas, cintas y cuerdas

// ---------- Cohete en vuelo ----------
struct NozzleW { dvec3 p, d; double re = .1; int part = 0; bool rcs = false; };             // en el marco fijo del cuerpo; d: hacia donde sale el gas
class CraftView : NoCopy {
public:
    static CraftView& get(); void reset() { an_.clear(); }
    void tick(const World& w, double dt);                                                  // ruedas que giran, toberas que se calientan y se enfrian
    void draw(Renderer& R, const World& w, const Vessel& v, const dquat& bodyRot, double lod = 0);
    void nozzles(const World& w, const Vessel& v, const dquat& bodyRot, std::vector<NozzleW>& out) const;   // bocas de los motores (todas, prendidas o no)
    bool socket(const Vessel& v, int part, const char* name, const dquat& bodyRot, dvec3& p, dquat& q) const;
    Pose pose(const World& w, const Vessel& v, size_t i, const dquat& bodyRot) const;
    int hover = 0, sel = 0;                                                                 // uid resaltados en el vehiculo activo
private:
    struct An { float hot = 290, spin = 0, steer = 0, echada = 0; dvec2 gim; float defl = 0; double seen = 0; }; std::unordered_map<u64, An> an_; std::vector<MeshDraw> tmp_;
};
// Mallas de una pieza sola, centradas, para las miniaturas; devuelve el radio.
double partIcon(const PartDef& d, std::vector<MeshDraw>& out);

} // namespace ig

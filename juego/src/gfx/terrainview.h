// Ignis — dibujo del terreno: arbol de cuadrantes por cara de cubo con mallas generadas en hilos.
#pragma once
#include "gfx/device.h"
#include "gfx/suelodet.h"
#include "gfx/zonas.h"
#include "gfx/fotoview.h"
#include "sim/terrain.h"

namespace ig {

class TerrainView : NoCopy {
public:
    struct TV { vec3 pos; float dh; u32 n, nc; u8 i, j, asp, mueve; u16 agua[2]; };   // 32 bytes; asp: aspereza del relieve, raiz de m / 4000; agua (media precision): hondura del mar (m), negativa en tierra, y metros hasta la orilla, negativos en tierra; mueve: cuanto oleaje entra (0: no es mar, 255: no se sabe)
    struct Node { int face, level, x, y; int child = -1; int state = 0; int slot = -1; dvec3 center; double radius = 0, size = 0; double hmin = 0, hmax = 0; u64 used = 0; dvec3 up, ex; double uvx = 0, uvy = 0, alt = 0; bool mal = false, rehace = false; u32 serie = 0; }; // state 0 nada, 1 en cola, 2 listo; mal: el suelo cambio desde que se hizo (llegaron calles o relieve); rehace: ya se esta haciendo de nuevo y mientras tanto se ve el viejo
    void init(int slots, int quality); void cupo(int slots);   // cupo: cambia cuantos pedazos de suelo entran, con el juego andando
    void setBody(BodyId b);
    BodyId body() const { return body_; }
    // Elige los trozos visibles. wait: genera todo lo necesario antes de volver (capturas y cargas).
    // fwd y cono (rad): fuera de lo que mira la camara alcanza con menos detalle.
    void update(const dvec3& cam, const dvec3& fwd, double cone, double kLod, bool wait);
    // Sube matrices/instancias y deja la lista lista para dibujar.
    void prepare(const dvec3& cam);
    void draw(const vec4 planes[6], int nPlanes) const;      // con el programa ya activo
    void bindColor(int unit) const; void setLayers(Shader& s) const; vec3 averageColor(const dvec3& dir) const;
    bool colorReady() const { return colorOk_; }
    bool loading() const { return body_ != NO_BODY && body_ != SUN && (!colorOk_ || (body_ == EARTH && (!det_.ready() || !zon_.done()))); }   // falta el color del planeta, las fotos del suelo o las de la zona
    int visible() const { return (int)vis_.size(); } double fit() const { return fit_; } int freeSlots() const { return (int)freeSlots_.size(); } int pending() const { return inFlight_.load(); }
    void pollUploads(int maxN);
    void bindDetail(Shader& s, const dvec3& cam) const { det_.bind(s); if (body_ == EARTH) zon_.bind(s, cam), fot_.bind(s, cam); else s.set("uNRec", 0), s.set("uNSat", 0); } FotoView& fotos() { return fot_; } ZoneView& zones() { return zon_; } GroundDetail& detail() { return det_; }
    static constexpr int N = 64, V = (N + 1) * (N + 1) + 4 * (N + 1);
    void destroy();
private:
    GroundDetail det_; ZoneView zon_; FotoView fot_;
    struct Ready { int node; u32 gen, serie; std::vector<TV> v; double hmin, hmax, radius; dvec3 center; double alt; };
    BodyId body_ = NO_BODY; u32 gen_ = 0; std::vector<Node> nodes_; std::vector<int> freeSlots_; int maxLevel_ = 18, slots_ = 0; u64 frame_ = 0; double k_ = 1.6, fit_ = 1, cone_ = PI; dvec3 fwd_; bool full_ = false; u32 verM_ = 0; std::vector<int> malos_; void cambios();   // fit_: baja sola si no alcanzan los lugares
    Buffer vb_, ib_, inst_, ids_; mutable Buffer cmd_; GLuint vao_ = 0; int idxCount_ = 0; std::vector<int> vis_; std::mutex m_; std::vector<Ready> done_; std::atomic<int> inFlight_{0};
    Texture color_; mutable Texture tmp_; std::atomic<int> colorState_{0}; bool colorOk_ = false; std::vector<std::vector<u8>> colorData_; int colorN_ = 0; bool colorW_ = false; std::vector<u8> avg_; int avgN_ = 0; std::vector<vec4> sph_;
    void request(int n); void select(int n, const dvec3& cam, std::vector<std::pair<double, int>>& want); void split(int n); static Ready build(BodyId b, Node nd, int id, u32 gen); void evict(); bool coarse(const dvec3& cam) const; void loadColor(BodyId b);
};

bool planetFace(BodyId b, int f, int n, Image& im);   // una cara del mapa de color achicada a n x n (astros vistos de lejos)

} // namespace ig

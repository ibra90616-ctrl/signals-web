// Ignis — dibujo de plantas y piedras sueltas (sim/dispersion): celdas alrededor de la camara, descarte y nivel de detalle en GPU.
#pragma once
#include "gfx/device.h"
#include "sim/dispersion.h"

namespace ig {

class ScatterView : NoCopy {
public:
    // Pide las celdas que faltan y sube las que llegaron. calidad: 0 apagado, 1 cerca, 2 normal, 3 lejos. wait: espera a tener todo (capturas).
    void update(BodyId b, const dvec3& cam, int calidad, bool wait);
    // Arma las listas de una pasada (0 camara, 1..4 cascadas de sombra). px: pixeles por radian; texel: metros por texel en las sombras.
    void cull(int pass, const vec4* pl, int np, double px, double texel); void barrier() const;
    void draw(int pass, const mat4* luz);
    bool active() const { return nItems_ > 0; } int items() const { return nItems_; } int cells() const { return (int)cells_.size(); }
    std::vector<dvec4> quita;                                                                              // plantas que ya no estan (volteadas): donde nacen y a que distancia
    bool on = true; void clear(); void destroy(); double msUpdate = 0, msCull = 0; // costo en CPU del ultimo cuadro
    // Para medir: instancias y triangulos que dejo la GPU en una pasada (frena todo, no usar en el juego).
    void count(int pass, int& inst, double& tris) const;
private:
    struct Gpu { vec4 p; i16 q[4]; u8 sp, c[3]; u16 ord, sem; }; struct Cell { int state = 0; dvec3 o; float r = 0; int layer = 0, n = 0; std::vector<int> pg; std::vector<u8> sp; u64 used = 0; u32 serie = 0; bool mal = false; /* mal: el suelo cambio, hay que repartir de nuevo; mientras tanto se ve lo viejo */ }; struct Ready { u64 key; u32 gen, serie; ScatterCell c; }; struct Cmd { u32 n, inst, ini; i32 bv; u32 bi; };
    std::unordered_map<u64, Cell> cells_; std::vector<int> free_; std::mutex m_; std::vector<Ready> done_; std::atomic<int> inFlight_{0}; std::atomic<u32> gen_{0}; BodyId body_ = NO_BODY; int ver_ = -1; u32 verM_ = 0; int nItems_ = 0, cnt_[SPECIES]{}; u64 frame_ = 0; dvec3 cam_; double cal_ = 1; vec4 esp_[SPECIES], cen_[SPECIES]; float umb_[SPECIES]{}; int mesh_[SPECIES]; vec4 capa_[SPECIES]; Texture fA_, fN_; bool init_ = false, ok_ = false; struct Scan { dvec3 pos; u64 frame = 0; double cal = 0; bool left = true; } scan_[SCATTER_LAYERS];
    GLuint vao_ = 0; Buffer ib_, inst_, pag_, lis_[5], cmd_[5], vis_[5]; int nPag_[5]{}; std::vector<vec4> org_; void init(); void horno(); void upload(Ready& r); void drop(Cell& c);
};

} // namespace ig

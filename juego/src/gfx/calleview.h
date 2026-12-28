// Ignis — dibujo de las calles vivas: los autos y la gente de sim/vida.h, y lo que hay en las veredas del mundo real (postes con cables, semaforos, faroles, bancos, puestos).
// Los autos y los objetos van como mallas comunes. La gente tiene su propia pasada: una sola malla por persona con el esqueleto resuelto en la placa, a partir de poses ya calculadas.
#pragma once
#include "gfx/mesh.h"
#include "sim/vida.h"
#include <unordered_set>

namespace ig {

class Renderer; struct FrameDesc; struct MeshDraw;

class CalleView : NoCopy {
public:
    ~CalleView();
    void begin() { on_ = false; }                                                             // cuadro nuevo: si nadie llama a arma, no hay calles vivas
    void monumentos(Renderer& R, const FrameDesc& f);                                         // los modelados a mano (sim/monumentos.h) que se vean desde aca
    void arma(Renderer& R, const FrameDesc& f, const Vida& v);                                // despues de Renderer::begin: pide las mallas de este cuadro y deja listos la gente y los cables
    void gente(const FrameDesc& f, const std::vector<PersonaV>& ge, const dvec3& centro, float radio, Renderer* R = nullptr);                                 // la multitud sola (arma ya la llama)
    void draw(const vec4* pl, int np, double pxK) const; void cables(double pxK) const; void destellos(double pxK, bool suma) const; void shadow(const mat4& luz, const vec4* pl, int np, float tx) const;
    std::vector<dvec3> vuelos; /* las bandadas que recien salieron volando: quien hace los sonidos las lee y las borra */ bool pajaros(bool suelo, dvec3& p) const { double m = 1e18; for (auto& b : ba_) if (!b.second.a.empty() && b.second.suelo == suelo) { const dvec3 q = b.second.c * (body(EARTH).radius + b.second.alt); const double d = length2(q - cam_); if (d < m) { m = d; p = q; } } return m < 1e17; } // la bandada mas cercana (para las fotos)
    float detalle = 1, limpio = 0, cerca = .8f; /* cerca: a la gente que queda a menos de esto (m) de la camara se la esfuma, para que no tape todo */ int faros = 10, faroles = 26;                                          // detalle: hasta donde se ven las cosas chicas (1 = 170 m); cuantas luces de autos y de la calle alumbran de verdad; limpio: a menos de estos metros de la camara no se dibujan autos ni gente (para las fotos)
    const std::unordered_set<u64>* rotos = nullptr; bool suelta(u64 id, MeshDraw& d, int& tipo);                                            // rotos: lo que ya se cayo (idCosa) no se dibuja; suelta: como se dibujaba esa cosa, para tirarla al piso
    int nAutos = 0, nCosas = 0, nCables = 0, nLuces = 0, nTelas = 0, nAves = 0; mutable int nGente = 0; mutable size_t tri = 0;   // dibujado en el ultimo cuadro
private:
    static constexpr int NF = 32;                                                             // cuadros por vuelta de cada animacion
    struct Ob { dvec3 p; quat q; u8 tipo, var; u32 dat; float esc = 1; }; float foco_ = 0; /* cuanto alumbran de noche los reflectores de los monumentos */ struct Tl { std::shared_ptr<const Tesela> t; std::vector<Ob> ob; Buffer lu; int nl = -1; }; std::unordered_map<const Tesela*, Tl> tl_;
    struct Pers { vec4 p, q, a, b; u32 c[4], d[4]; }; struct Cab { vec4 a, b; }; struct Cmd { u32 c, i, f; i32 bv; u32 bi; }; std::vector<vec4> pie_; /* donde esta cada pie en cada momento de cada pose: centro y hacia donde apunta */ std::vector<Pers> pe_; std::vector<u8> pm_; std::vector<Cab> ca_; vec4 ej_[3]; bool on_ = false, listo_ = false; double lejos_ = 300;
    vec3 gui_[A_COUNT][2]; /* los guinos: adelante y atras, del lado derecho */ int mAu_[A_COUNT][4]{}, mRu_[2]{}, mPl_[3]{} /* chapas de patente */, mCo_[C_COUNT][4]{}, mSe_[3]{}, mPa_[3]{}, mGe_[G_COUNT]{}; float rCo_[C_COUNT]{}; Buffer hu_, lb_, tb_, gb_, vb_; Texture tBan_; mutable Buffer pb_, ib_, cb_, kb_; mutable std::vector<u32> ids_; mutable std::vector<Cmd> cmd_;
    // Lo menudo (calleluz.cpp)
    struct Luz { vec4 p, v; u32 c, i, dir, cono; }; struct Tela { vec4 a, b, c; }; struct Ave { vec4 p, q, v; u32 c[4]; }; struct Ave1 { vec2 p, ph{1e6f, 0}; float h = 0 /* suelo bajo sus patas, y donde se midio */, yaw = 0, t = 0, fase = 0; u32 sem = 0; u8 est = 0; }; void viste(MeshDraw& d, const Tesela& t, size_t i, const Ob& o, bool izq) const; size_t nRotos_ = 0; std::vector<dvec3> astas_; /* mastiles caidos */ struct Bandada { dvec3 c; double alt = 0, r = 3; float vuela = -1; u8 tipo = 0; bool suelo = false; std::vector<Ave1> a; };
    std::vector<Luz> lu_; std::vector<Tela> te_, gu_; std::vector<Ave> av_; int nFino_ = 0; /* las primeras, de cerca, van con todo el detalle */ std::unordered_map<u64, Bandada> ba_; bool noche_ = false; dvec3 cam_;
    void fijas(Tl& l); void luces(Renderer& R, const FrameDesc& f, const Vida& v, bool noche); void telas(const FrameDesc& f, const Vista& w, const dvec2& cm); void aves(Renderer& R, const FrameDesc& f, const Vida& v); void cargaBanderas(); static int codigo(const char* c); void dibujaMenudo(double pxK) const;
    void prepara(); void huesos(); int reparte(const vec4* pl, int np, double pxK, bool sombra) const; Tl& tesela(const std::shared_ptr<const Tesela>& t);
};

} // namespace ig

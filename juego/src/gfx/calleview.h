// Ignis — dibujo de las calles vivas: los autos y la gente de sim/vida.h, y lo que hay en las veredas del mundo real (postes con cables, semaforos, faroles, bancos, puestos).
// Los autos y los objetos van como mallas comunes. La gente tiene su propia pasada: una sola malla por persona con el esqueleto resuelto en la placa, a partir de poses ya calculadas.
#pragma once
#include "gfx/mesh.h"
#include "sim/vida.h"

namespace ig {

class Renderer; struct FrameDesc;

class CalleView : NoCopy {
public:
    void begin() { on_ = false; }                                                             // cuadro nuevo: si nadie llama a arma, no hay calles vivas
    void arma(Renderer& R, const FrameDesc& f, const Vida& v);                                // despues de Renderer::begin: pide las mallas de este cuadro y deja listos la gente y los cables
    void gente(const FrameDesc& f, const std::vector<PersonaV>& ge, const dvec3& centro, float radio);                                 // la multitud sola (arma ya la llama)
    void draw(const vec4* pl, int np, double pxK) const; void shadow(const mat4& luz, const vec4* pl, int np, float tx) const;
    float detalle = 1; int faros = 10, faroles = 26;                                          // detalle: hasta donde se ven las cosas chicas (1 = 170 m); cuantas luces de autos y de la calle alumbran de verdad
    int nAutos = 0, nCosas = 0, nCables = 0; mutable int nGente = 0; mutable size_t tri = 0;   // dibujado en el ultimo cuadro
private:
    static constexpr int NF = 32;                                                             // cuadros por vuelta de cada animacion
    struct Ob { dvec3 p; quat q; u8 tipo, var; u32 dat; }; struct Tl { std::shared_ptr<const Tesela> t; std::vector<Ob> ob; }; std::unordered_map<const Tesela*, Tl> tl_;
    struct Pers { vec4 p, q, a, b; u32 c[4], d[4]; }; struct Cab { vec4 a, b; }; struct Cmd { u32 c, i, f; i32 bv; u32 bi; }; std::vector<Pers> pe_; std::vector<u8> pm_; std::vector<Cab> ca_; vec4 ej_[3]; bool on_ = false, listo_ = false; double lejos_ = 300;
    int mAu_[A_COUNT][4]{}, mRu_[2]{}, mCo_[C_COUNT][4]{}, mSe_[3]{}, mPa_[3]{}, mGe_[G_COUNT]{}; float rCo_[C_COUNT]{}; Buffer hu_; mutable Buffer pb_, ib_, cb_, kb_; mutable std::vector<u32> ids_; mutable std::vector<Cmd> cmd_;
    void prepara(); void huesos(); int reparte(const vec4* pl, int np, double pxK, bool sombra) const; const Tl& tesela(const std::shared_ptr<const Tesela>& t);
};

} // namespace ig

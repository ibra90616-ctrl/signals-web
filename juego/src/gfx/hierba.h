// Ignis — la grama: hojas de verdad alrededor de la camara, una por una. El suelo de alrededor se dibuja visto desde arriba en dos mapas (48 m y 192 m de lado) con su color, cuanto pasto hay, que tan alto es y a que altura esta el piso; despues el sombreador de vertices (grama.vs.glsl) planta cada hoja leyendo ahi. Asi nace solo donde el suelo es pasto y siempre del color de ese suelo.
#pragma once
#include "gfx/device.h"
#include "core/math.h"
#include <functional>

namespace ig {

struct FrameDesc;

class Hierba : NoCopy {
public:
    using Suelo = std::function<void(const mat4& m, const vec4* pl, const vec4& centro, const vec4& arriba)>;   // dibuja el suelo con terreno.*.glsl y MAPA=1
    void mapas(const FrameDesc& f, int detalle, u32 ver, const Suelo& dib);                                     // rehace a lo sumo uno por cuadro (los dos si hay que esperar)
    void draw(const FrameDesc& f, const vec4* pl, int np, double pxK);                                          // en el cuadro G, despues del suelo
    vec4 alcance() const { return on_ ? vec4(fin_ * .70f, fin_, 1, 0) : vec4(1, 2, 0, 0); }                     // para el sombreador del suelo: donde hay hojas, abajo hay sombra
    void usaObra(Shader& s, const dvec3& cam) const; void apaga() { on_ = false; nv_[0].ok = nv_[1].ok = false; } void destroy(); int hojas = 0;
private:
    static constexpr int M = 768, NIV = 2, POR = 1024, VERT[3] = {7, 5, 3}; static constexpr double LADO[NIV] = {24, 96};
    struct Niv { dvec3 c, mira; double t = -1e9; u32 ver = 0; bool ok = false; } nv_[NIV]; struct Cua { float x, y, l; u32 s; };
    dvec3 an_; dmat3 B_; bool on_ = false; float fin_ = 0; int det_ = 2; double reloj_ = 0; u32 vt_ = 0; std::unordered_map<u64, float> zs_; std::vector<Cua> cu_; GLuint vao_[3] = {}; Buffer ib_[3], cb_; int ni_[3] = {}; Texture col_[NIV], alt_[NIV], z_; Fbo fb_[NIV];
    Texture ob_; int obN_ = -1; double obLado_ = 0, obMed_ = 0; dvec3 obO_; dmat3 obB_; void obra(const dvec3& cam);
    void crea(); float piso(int i, int j);
};

} // namespace ig

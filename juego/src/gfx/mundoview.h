// Ignis — dibujo del mundo real (sim/mundo.h): edificios, puentes y lo que va pintado sobre el suelo (calles, veredas, pistas, cesped, agua). Cada tesela se sube de a pedazos para que ningun cuadro se trabe, y la vieja se sigue viendo hasta que la nueva esta entera.
#pragma once
#include "gfx/device.h"
#include "sim/mundo.h"

namespace ig {

class Rangos { // reparte lugares dentro de un buffer grande: el primer hueco que alcance
    std::map<u32, u32> l_; u32 tam_ = 0, lib_ = 0;
public:
    void crece(u32 n) { if (n <= tam_) return; const u32 a = tam_; tam_ = n; suelta(a, n - a); } void limpia() { l_.clear(); tam_ = lib_ = 0; } u32 tam() const { return tam_; } u32 libres() const { return lib_; } u32 mayor() const { u32 m = 0; for (auto& x : l_) m = maxv(m, x.second); return m; }
    bool toma(u32 n, u32& ini) { for (auto it = l_.begin(); it != l_.end(); ++it) if (it->second >= n) { ini = it->first; const u32 r = it->second - n; l_.erase(it); if (r) l_[ini + n] = r; lib_ -= n; return true; } return false; }
    void suelta(u32 ini, u32 n) { if (!n) return; lib_ += n; auto it = l_.emplace(ini, n).first; auto s = std::next(it); if (s != l_.end() && s->first == ini + n) { it->second += s->second; l_.erase(s); } if (it != l_.begin()) { auto p = std::prev(it); if (p->first + p->second == ini) { p->second += it->second; l_.erase(it); } } }
};

class MundoView : NoCopy {
public:
    void init(int puntos, float detalle);                                                     // puntos: lado de la cubierta de cada tesela (1024 o 512); detalle: hasta donde se ve lo chiquito (1 = 350 m)
    void update(const dvec3& cam, bool wait);                                                  // cada cuadro, antes de las sombras: sube lo nuevo, suelta lo que quedo lejos y prepara las teselas para esta camara
    void ground(Shader& s) const;                                                              // lo que necesita calles.glsl
    void draw(const vec4* pl, int np, double pxK) const; void shadow(const mat4& luz, const vec4* pl, int np, float tx, bool bajos = false) const;   // bajos: solo lo que se puede ver desde abajo (puentes, aleros, toldos)
    vec3 brilloDe(const LuzF& l, int lengua, float t = -1) const;                                            // luminancia media de noche (kcd/m2)
    bool activo() const { return on_; } int falta() const { return falta_; } size_t bytes() const; void destroy();   // falta: teselas a medio subir
    std::vector<dvec4> quita;                                                                 // tramos de cerco volteados: el medio de cada uno
    u32 cambios = 0;                                                                          // sube cada vez que aparece o se va una tesela
    mutable size_t caras = 0; mutable int lotes = 0;                                          // dibujado en el ultimo cuadro
private:
    static constexpr int NT = 16384; static constexpr u32 PAG = 3u << 20, QMAX = 65536; static constexpr int IDS = 32768;   // PAG: fichas de 32 bytes por pagina (96 MB: menos de lo que aguanta cualquier placa en un solo buffer)
    struct Gt { std::shared_ptr<const Tesela> t; std::shared_ptr<const Pintura> pin; int x = 0, y = 0, pag = -1, capa = -1; u32 ini = 0, nr = 0, nd = 0, hecho = 0, tr = 0, ntr = 0, ce = 0, nce = 0; bool suelo = false, lugar = false; std::vector<Bloque> bl; };
    struct Par { std::unique_ptr<Gt> act, nue; bool sirve = false; }; struct Pag { Buffer b; Rangos r; }; struct Tes { vec4 e, n, u, c; }; struct Fb { vec3 p; float r, d; const Bloque* b; const Gt* g; int t; }; struct Blo { vec4 o, s; }; struct Cmd { u32 c, i, f; i32 bv; u32 bi; };
    std::unordered_map<u64, Par> par_; std::vector<std::unique_ptr<Pag>> pag_; Buffer tram_, celd_, tes_, ib_, ids_; mutable Buffer blo_, cmd_; Rangos rTr_, rCe_; Texture cA_, cB_, an_[3], let_, ico_; Buffer tab_; std::vector<u32> tabC_; std::vector<vec3> medA_[3], medL_[3]; std::vector<int> capas_; GLuint vao_ = 0; int cub_ = 0, falta_ = 0; float det_ = 1; bool on_ = false, izq_ = false; dvec3 cam_; int cx_ = -1, cy_ = -1; double S_ = 1; vec4 ej_[4]; std::vector<Tes> tv_; std::vector<Fb> fb_; mutable std::vector<std::vector<Cmd>> cm_; mutable std::vector<Cmd> todo_; mutable std::vector<Blo> bv_;
    static u64 cla(int x, int y) { return (u64)(u32)x << 32 | (u32)y; } void suelta(std::unique_ptr<Gt>& g); bool lugar(Gt& g); bool sube(Gt& g, size_t& cuota); bool pide(Buffer& b, Rangos& r, u32 n, u32 un, u32& ini); void arma(const vec4* pl, int np, double pxK, float tx, int que = 0) const; /* que: 0 todo, 1 lo macizo, 2 lo calado */ void pinta(Shader& s) const; void capasTex(int n); void carteles(); void usaCarteles() const;
    static const vec4* capas();
};

} // namespace ig

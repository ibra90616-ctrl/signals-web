// Ignis — humo de volumen: la nube del despegue, el vapor y el polvo cerca del suelo. Las bocanadas se vuelcan en una grilla 3D, se calcula cuanta luz llega a cada celda y la pantalla se dibuja recorriendo la grilla por rayo.
#pragma once
#include "gfx/device.h"

namespace ig {

struct ParticleDef;

struct SmokeVol : NoCopy {
    bool on = false;            // hay humo en la grilla en este cuadro
    std::vector<u8> mine;       // por particula del cuadro: 1 si la dibuja el volumen
    vec4 k[4];                  // para los sombreadores (uHumo): tres filas que llevan un punto relativo a la camara a celdas, y (lado de la celda, radio medio, 1 si hay humo, fase del dibujo fino)
    vec3 fijo;                  // corrimiento de la grilla en metros: con el, el dibujo fino queda quieto aunque la caja se mueva
    int spheres = 0, pairs = 0; // para medir
    // Elige la caja, le reparte las particulas marcadas (vol > 0) y las parte en bochas. hint: eje largo preferido (la trinchera), cero si da lo mismo. cal: 0 apagado .. 3. t: hora de la simulacion.
    void plan(const std::vector<ParticleDef>& ps, const dvec3& cam, const vec3& up, const vec3& hint, int cal, double t);
    void fill();                // vuelca las bochas en la grilla
    void light(const vec3& sun, int nLuces);   // espesor hacia el sol y el cielo, y luces locales (el buffer de luces tiene que estar subido)
    void bind() const;          // texturas y buffer para recorrerla
    void bindLight() const { luz_.bind(34); }
    ivec3 bricks() const { return {nx_ / BR, ny_ / BR, nz_ / BR}; }
    void destroy();
private:
    static constexpr int BR = 8; struct Bo { vec4 p, c, v, e; }; // centro y radio (celdas); color y espesor por metro; velocidad (m/s, ejes de la grilla) y radio de la bocanada (m); brillo propio y espesor de la bocanada entera
    int nx_ = 0, ny_ = 0, nz_ = 0; dmat3 B_; dvec3 a_; ivec3 lo_; float h_ = 0; double t_ = 0, fase_ = 0; bool vivo_ = false; Texture A_, V_, G_, D_, luz_, loc_, dir_; Buffer bBo_, bIni_, bIdx_, bLis_;
    std::vector<Bo> bo_; std::vector<u32> id_, ini_, idx_, lis_; std::vector<std::pair<u32, u32>> par_; std::vector<u8> antes_;
    void create(int cal);
};

} // namespace ig

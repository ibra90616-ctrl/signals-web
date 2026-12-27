// Ignis — olas del mar. Un mosaico de olas al azar de una sola octava (de 8 a 16 por lado) se suma a todas las escalas, de 32 m a 6 cm, cada una con su direccion y a la velocidad que le toca por su largo (aguas profundas); las mas largas son ondas sueltas.
// El sombreador es mar.glsl. Las pendientes salen del viento (Cox y Munk) y lo que no llega a verse en un pixel pasa a rugosidad.
#pragma once
#include "gfx/device.h"

namespace ig {

class SeaView : NoCopy {
public:
    static constexpr int NB = 9, NL = 8;                                   // octavas del mosaico y ondas largas
    void update(double dt, const vec3& wind, const vec3& ex, const vec3& ey, bool cut);   // viento a 10 m; ex, ey: ejes de la cara del planeta bajo la camara
    void zona(const dvec3& dir, bool cut);                                 // color del mar de por aca y que tan turbio es, segun el mapa del planeta
    void bind(Shader& s);                                                  // unidad 36 y sus numeros
    static double fase(const dvec3& dir, double t);                        // la fase de la rompiente en un punto, igual que faseOla() en mar.glsl: cada entero es una cresta que llega a la orilla
    void destroy() { t_.destroy(); }
private:
    Texture t_; double reloj_ = 0; float U_ = 5; double az_ = .6; double giro_ = 0; bool lista_ = false; vec4 m_[NB * 2], b_[NB], l_[NL]; float rest_ = 0, alto_ = 1; vec4 col_{.012f, .045f, .062f, .2f}, meta_ = col_; dvec3 donde_{0, 0, 0};
    void mosaico();
};

} // namespace ig

// Ignis — olas del mar. Un mosaico de olas al azar de una sola octava (de 8 a 16 por lado) se suma a todas las escalas, de 32 m a 6 cm, cada una con su direccion y a la velocidad que le toca por su largo (aguas profundas); las mas largas son ondas sueltas.
// El sombreador es mar.glsl. Las pendientes salen del viento (Cox y Munk) y lo que no llega a verse en un pixel pasa a rugosidad.
#pragma once
#include "gfx/device.h"

namespace ig {

class SeaView : NoCopy {
public:
    static constexpr int NB = 9, NL = 8;                                   // octavas del mosaico y ondas largas
    void update(double dt, const vec3& wind, const vec3& ex, const vec3& ey, bool cut);   // viento a 10 m; ex, ey: ejes de la cara del planeta bajo la camara
    void bind(Shader& s);                                                  // unidad 36 y sus numeros
    void destroy() { t_.destroy(); }
private:
    Texture t_; double reloj_ = 0; float U_ = 5; double az_ = .6; double giro_ = 0; bool lista_ = false; vec4 m_[NB * 2], b_[NB], l_[NL]; float rest_ = 0;
    void mosaico();
};

} // namespace ig

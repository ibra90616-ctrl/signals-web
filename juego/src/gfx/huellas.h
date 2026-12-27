// Ignis — lo que dejan las gomas en el suelo: caucho en el asfalto, surcos en la tierra, el pasto y la nieve, agua que se llevan de un charco. Cintas que se van sumando; se borran las mas viejas.
#pragma once
#include "gfx/device.h"

namespace ig {

class Huellas : NoCopy {
public:
    enum Tipo : u8 { GOMA, TIERRA, PASTO, NIEVE, MOJADO };
    void pisa(int rueda, const dvec3& izq, const dvec3& der, float fuerza, int tipo);         // un punto mas de la cinta de esa rueda (0..127): sus dos bordes, en el marco fijo del planeta
    void corta(int rueda) { if (rueda >= 0 && rueda < 128) ci_[rueda].hay = false; } void vacia(); void destroy();
    void draw(const dvec3& cam); bool hay() const { return n_ > 0; }                          // en la pasada de calcos: el estado ya lo puso Renderer
private:
    static constexpr int N = 6144; struct Q { vec4 a, b, c, d; }; struct Cinta { bool hay = false; dvec3 i, d; float f = 0, s = 0; int tipo = 0; };   // a, b: bordes al empezar (con la fuerza y el recorrido); c, d: al terminar (con la fuerza y el tipo)
    std::vector<Q> q_; int sig_ = 0, n_ = 0, de_ = 0, nue_ = 0; Buffer b_; GLuint vao_ = 0; dvec3 o_; Cinta ci_[128];
};

} // namespace ig

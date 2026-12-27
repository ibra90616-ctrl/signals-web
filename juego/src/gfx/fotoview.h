// Ignis — las fotos del satelite que rodean a la camara (sim/satelite.h), en la placa de video. Se suben de a tiras para que no se note; la que se reemplaza queda en pantalla hasta que la nueva esta entera.
#pragma once
#include "gfx/device.h"
#include "sim/satelite.h"

namespace ig {

class FotoView : NoCopy {
public:
    void poll(bool wait);                          // wait: sube de una vez lo que haya
    void bind(Shader& s, const dvec3& cam) const;  // unidad 52 y los planos de cada ventana (zonas.glsl)
    void destroy();
private:
    struct Ven { u32 ver = 0; int capa = -1; dmat3 enu; dvec3 c; double se = 0, co = 1, kx = 1, ky = 1; } v_[Satelite::NIV]; Texture t_; struct { int k = -1, fila = 0, capa = 0; const FotoSat* f = nullptr; } su_;
};

} // namespace ig

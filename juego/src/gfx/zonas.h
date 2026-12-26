// Ignis — fotos de satelite de las zonas donde hay bases, en la placa de video (zonas.glsl). La cuenta de los planos es la misma que en src/sim/terrain_zonas.cpp.
#pragma once
#include "gfx/device.h"

namespace ig {

class ZoneView : NoCopy {
public:
    void poll(bool wait);                             // arranca la carga la primera vez y sube lo que vaya terminando; wait: no vuelve hasta que este todo
    void bind(Shader& s, const dvec3& cam) const;     // unidades 37 a 39, y los planos de la zona mas cercana a la camara
    bool done() const { return paso_ == 4; }
    void destroy();
    int cut = 0;                                      // 1: placas chicas, la mitad de resolucion
private:
    struct Pack { int n = 0, niv = 0, capas = 0; std::vector<u8> px; }; Texture t_[3]; Pack p_[3]; std::vector<int> dat_; std::vector<std::vector<u8>> rgb_; std::atomic<int> listo_{0}; std::atomic<bool> corta_{false}; std::thread th_; int paso_ = 0; bool ok_ = false;
    bool carga(int a); void datos();   // dat_: capa de cada recorte en la textura de datos (-1: no tiene)
};

} // namespace ig

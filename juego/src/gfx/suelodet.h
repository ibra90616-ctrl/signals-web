// Ignis — detalle real del suelo de la Tierra en la placa de video: fotos y relieve de dieciseis paisajes (suelo.glsl) y las pendientes del relieve del planeta, para que las montanas se vean por pixel y no por triangulo.
#pragma once
#include "gfx/device.h"

namespace ig {

class GroundDetail : NoCopy {
public:
    void poll(bool wait);              // arranca la carga la primera vez y sube lo que vaya terminando; wait: no vuelve hasta que este todo
    bool ready() const { return paso_ == 5; }
    void bind(Shader& s) const;        // unidades 31 a 35 y sus numeros
    void destroy();
    int cut = 0;                       // 1: placas chicas, la mitad de resolucion
private:
    struct Capas { int n = 0, niv = 0, cara = 0; std::vector<std::vector<u8>> px; };   // un paquete por capa o cara, con todos sus niveles seguidos
    Texture lejos_, cerca_, pend_, grad_, pais_; Capas dat_[4]; std::atomic<int> listo_{0}; std::atomic<bool> corta_{false}; std::thread th_; int paso_ = 0; vec4 k_[16];
    void carga(); void colores(const char* f, const float* rango, Capas& o); void subir(Texture& t, Capas& c, GLenum fmt, int bs, bool cubo);
};

} // namespace ig

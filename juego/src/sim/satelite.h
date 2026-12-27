// Ignis — la Tierra en fotos: el compuesto de un ano de Sentinel-2 (10 m por punto, ESA WorldCover 2021) alrededor de la camara, en tres ventanas que se corren solas. Se baja de a bloques y queda copiado en disco.
#pragma once
#include "core/math.h"
#include <atomic>
#include <memory>

namespace ig {

// Una ventana de puntos de la cuadricula del satelite (latitud y longitud), sin remuestrear: al correrla, lo que ya estaba queda identico.
struct FotoSat {
    static constexpr int N = 2048; int niv = 0, gr = 12000, sal = 1, x0 = 0, y0 = 0;   // gr: puntos por grado; sal: de a cuantas columnas se juntan lejos del ecuador; x0, y0: esquina noroeste, contando desde 180 O y 90 N
    dvec3 c; dmat3 enu; double se = 0, co = 1, kx = 1, ky = 1;                          // el centro; seno y coseno de su latitud; 1 / ancho y 1 / alto, en radianes
    std::vector<u8> px; mutable std::vector<std::vector<u8>> mip;                       // RGBA: color sRGB y en el cuarto 0 sin dato, 128 agua, 255 tierra; fila 0 al norte. mip: los niveles chicos, que el dibujo libera cuando ya los subio
    u32 ver = 0; bool falta = false;                                                    // falta: algun bloque no se pudo bajar
    bool uv(const dvec3& d, double& u, double& v) const;                                // 0..1 adentro de la ventana
};

class Satelite : NoCopy {
public:
    static constexpr int NIV = 3; static Satelite& get(); ~Satelite();
    bool on = false; int hilos = 4;
    void mira(const dvec3& cam, double alt);                                            // cada cuadro, desde el hilo del dibujo; no espera a nadie
    const FotoSat* foto(int k) const { return v_[k].load(std::memory_order_acquire); }  // 0: 10 m por punto, 1: 40 m, 2: 160 m. Sigue viva unos segundos despues de que otra la reemplaza
    bool color(const dvec3& dir, vec3& c) const;                                        // albedo lineal; verdadero donde hay foto. Desde cualquier hilo
    double listo(int k = 0) const;                                                      // 0..1: cuanto falta de la ventana que rodea a la camara
    void apaga(); void para(); std::string estado() const;                              // apaga: suelta la memoria; para: ademas termina los hilos
private:
    struct Impl; std::unique_ptr<Impl> i_; std::atomic<const FotoSat*> v_[NIV] = {}; Satelite();
};

} // namespace ig

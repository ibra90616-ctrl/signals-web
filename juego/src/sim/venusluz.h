// Venus: campo de luz de la atmosfera entera (CO2 denso + nubes de acido sulfurico), resuelto en vertical por difusion.
// La dispersion simple no sirve con esta profundidad optica (~45 en azul solo por el gas): lo que ilumina el suelo es luz rebotada decenas de veces.
#pragma once
#include "core/math.h"

namespace ig {
struct VenusLight {
    static constexpr int NM = 64, NZ = 128, BANDS = 5; static constexpr double TOP = 100, MU0 = -.12, EXPO = .62; // km sobre 6051.8; coseno cenital minimo; reparto de filas (mas finas cerca del suelo)
    double hg = 1e9;              // altura (km) del suelo de referencia para la que se resolvio
    std::vector<vec4> tab;        // NM x (NZ * BANDS). Bandas: 0 intensidad media difusa / 4pi, 1 tres veces el flujo neto / 4pi (+ hacia arriba), 2 haz directo, 3 dispersion por km (gas rgb, nube a), 4 absorcion por km rgb
    bool build(double groundKm);  // devuelve falso si ya estaba al dia (cambios de menos de 150 m)
    // Consultas en CPU, por unidad de iluminancia solar normal. h: km sobre el radio medio; mu: coseno del angulo cenital del Sol.
    vec3 at(int band, double h, double mu) const;
    vec3 down(double h, double mu) const;   // iluminancia horizontal que baja (difusa + directa)
    vec3 up(double h, double mu) const;     // la que sube
    static vec3 gas(double h); static double cloud(double h); static vec3 absorb(double h); // medio: dispersion del CO2 (1/km), de las nubes (gris) y absorcion
    static constexpr float G = .75f;        // asimetria de las gotas
};
} // namespace ig

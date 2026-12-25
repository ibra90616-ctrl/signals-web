// Ignis — coeficientes aerodinamicos y termicos. Funciones puras: entran numeros sin dimension, salen coeficientes.
// Fuentes: Barrowman, Hoerner, Niskanen (tesis de OpenRocket), Jorgensen, Fleeman, Sutton-Graves.
#pragma once
#include "sim/parts.h"

namespace ig {

double cpStag(double M);                                  // presion de remanso sobre la dinamica
double cdDisc(double M);                                  // disco plano de frente
double cdBase(double M);                                  // cola plana sin chorro
double cdFore(Shape s, double fineness, double M);        // punta de esbeltez L/D, referida al area de la base
double cdCone(double halfAngle, double M);                // hombro conico, referida al area que agrega
double cfSkin(double Re, double M, double relRough);      // rozamiento turbulento (rugosidad relativa al largo)
double cdCross(double Mn, double ReD);                    // cilindro de costado
double finCNa(double AR, double cosSweep, double M);      // pendiente de fuerza normal por radian de una aleta (AR = 2 envergadura^2 / area)
double finCN(double cna, double alpha);                   // fuerza normal completa hasta 90 grados (con perdida)
// Flujo de calor convectivo en el punto de remanso, W/m2. k: 1.7415e-4 aire, 1.9027e-4 CO2.
inline double heatStag(double k, double rho, double rn, double V) { return k * std::sqrt(rho / maxv(rn, .01)) * V * V * V; }

} // namespace ig

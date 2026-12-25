// Ignis — herramientas de sintesis fuera de linea: con esto se fabrican al arrancar los efectos, las tablas de los motores y los instrumentos.
#pragma once
#include "audio/dsp.h"
#include <complex>

namespace ig::snd {

using Buf = std::vector<float>; using cf = std::complex<float>;

void fft(std::vector<cf>& a, bool inv);                     // tamano potencia de 2; la inversa no divide
void norm(Buf& b, float peak = 1); void normRms(Buf& b, float r = 1); void gain(Buf& b, float g);
inline Buf buf(float seconds) { return Buf((size_t)(seconds * SRf), 0.f); }
inline float ad(float t, float a, float tau) { return t < 0 ? 0.f : t < a ? t / a : std::exp(-(t - a) / tau); }                    // ataque lineal y caida exponencial
inline float hump(float t, float a, float b) { if (t <= 0 || t >= b) return 0; float u = t < a ? t / a : (b - t) / (b - a); return u * u * (3 - 2 * u); }   // sube hasta a y baja hasta b, suave

// Ruido periodico de n muestras (potencia de 2) con el espectro de amplitud pedido; RMS 1.
Buf spectral(int n, u32 seed, const std::function<float(float)>& amp);
void slowAM(Buf& u, float hz, float db, u32 seed);          // oleadas lentas log-normales, periodicas
// Frentes de choque: la presion positiva se adelanta y la onda se empina hasta partirse (Burgers, choque debil). disp: adelanto en muestras de una amplitud 1.
void steepen(Buf& u, float disp, bool periodic);
// Tabla tipo "PADsynth": armonicos ensanchados, repetible sin costura. amp(n, hz): amplitud del armonico n; bw: ancho en cents (crece con n^bws); core: parte de la energia en una linea fija (0 conjunto difuso .. 1 un solo instrumento).
Buf padTable(int n, float f0, u32 seed, int harm, float bw, float bws, const std::function<float(int, float)>& amp, const std::function<float(float)>& air = nullptr, float core = 0);

struct Mode { float f, t60, a, ph = 0; };                   // frecuencia, tiempo de caida a -60 dB, amplitud, fase
void modal(Buf& o, float t0, const std::vector<Mode>& m, float amp = 1, float contact = 0);     // suma senoides amortiguadas; contact (s): blandura del golpe, apaga los modos agudos
std::vector<Mode> plate(Rnd& r, float f0, int n, float step, float loss, float tilt);          // chapa o estructura: modos casi equiespaciados; loss: factor de perdida del material
std::vector<Mode> bar(Rnd& r, float f0, int n, float loss, float tilt);                        // barra o cano libre
template <class A, class H> void noise(Buf& o, float t0, float dur, Rnd& r, float q, A amp, H hz, int type = 0) { // ruido por un filtro que se mueve. type: 0 banda, 1 pasa bajos, 2 pasa altos
    Svf f; int i0 = maxv(0, (int)(t0 * SRf)), n = (int)(dur * SRf); float a = 0, da = 0; for (int i = 0; i < n; i++) { float t = (float)i * DT; if (i % 16 == 0) { f.set(hz(t), q); float b = amp(t + 16 * DT); if (!i) a = amp(0); da = (b - a) / 16; } a += da; f.in(r.bi()); size_t k = (size_t)(i0 + i); if (k >= o.size()) break; o[k] += a * 1.7f * (type == 0 ? f.bd * f.k : type == 1 ? f.lo : f.hi); }
}
template <class H, class A> void tone(Buf& o, float t0, float dur, H hz, A amp, std::initializer_list<float> harm = {1.f}) {  // tono con armonicos y altura variable
    double ph = 0; int i0 = maxv(0, (int)(t0 * SRf)), n = (int)(dur * SRf); for (int i = 0; i < n; i++) { float t = (float)i * DT, f = hz(t); ph += (double)f * DT; if (ph >= 1) ph -= 1; float s = 0; int k = 1; for (float h : harm) { if (f * (float)k < 20000) s += h * sinr((float)(ph * k - std::floor(ph * k))); k++; } size_t j = (size_t)(i0 + i); if (j >= o.size()) break; o[j] += s * amp(t); }
}
void blast(Buf& o, float t0, float amp, float tp, float b = 1.2f, float rise = .00006f);        // onda de choque de Friedlander: subida instantanea, fase positiva tp y succion
void add(Buf& o, const Buf& x, float t0 = 0, float g = 1);
void drive(Buf& b, float g);                                // saturacion suave
void cut(Buf& b, float lo, float hi, int order = 1);        // recorte de graves y agudos (0 = no)
void eq(Buf& b, float hz, float q, float db); void shelf(Buf& b, float hz, float db, bool high);
void tail(Buf& o, float t60, float hz, float g, u32 seed, float pre = .01f, float build = .02f);  // cola difusa: convolucion con ruido que decae y se oscurece
void echoes(Buf& o, int n, float t0, float t1, float g, float hz0, float hz1, u32 seed);        // rebotes sueltos cada vez mas graves
void fade(Buf& b, float in, float out);

} // namespace ig::snd

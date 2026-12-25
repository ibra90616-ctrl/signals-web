// Ignis — herramientas de senal para el audio: azar, filtros, reverberacion y limitador. Interno de src/audio.
#pragma once
#include "core/math.h"
#include <atomic>
#include <smmintrin.h>
#include <type_traits>

namespace ig::snd {

constexpr int SR = 48000, BLK = 128;                       // muestras por segundo y por bloque interno
constexpr float SRf = 48000.f, DT = 1.f / SRf, BDT = BLK * DT;
using f4 = __m128;                                         // 4 float a la vez (x86-64-v2)
struct alignas(16) Bus { f4 s[BLK]; };                     // por muestra: izq, der, envio izq, envio der

inline float dbg(float d) { return std::exp(d * .1151292546f); }                 // dB -> ganancia
inline float todb(float g) { return 8.685889638f * std::log(maxv(g, 1e-9f)); }   // ganancia -> dB
inline float mtof(float m) { return 440.f * std::exp2((m - 69) / 12.f); }
inline float cents(float c) { return std::exp2(c / 1200.f); }
inline f4 set1(float x) { return _mm_set1_ps(x); }
inline f4 set4(float a, float b, float c, float d) { return _mm_setr_ps(a, b, c, d); }
inline float sq(float x) { return x * x; }
inline float hsum(f4 v) { f4 t = _mm_add_ps(v, _mm_movehl_ps(v, v)); return _mm_cvtss_f32(_mm_add_ss(t, _mm_shuffle_ps(t, t, 1))); }

// Azar rapido (xorshift). bi(): uniforme [-1, 1); gauss(): aprox. normal, desvio 1.
struct Rnd {
    u32 s; explicit Rnd(u32 k = 1) : s(k * 2654435761u ^ 0x9E3779B9u) { if (!s) s = 77; bits(); bits(); }
    u32 bits() { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return s; }
    float uni() { return (float)(bits() >> 8) * (1.f / 16777216.f); } float bi() { return (float)(i32)bits() * 4.6566129e-10f; }
    float range(float a, float b) { return a + (b - a) * uni(); } bool chance(float p) { return uni() < p; } int irange(int a, int b) { return a + (int)(uni() * (float)(b - a + 1)); }
    float gauss() { return bi() + bi() + bi(); } float jit(float k) { return 1 + k * bi(); }          // factor alrededor de 1
    float expo(float mean) { return -mean * std::log(1.f - uni() * .999999f); }                        // tiempo hasta el proximo suceso de Poisson
    float pick(std::initializer_list<float> l) { return l.begin()[(size_t)(uni() * (float)l.size())]; }
};
struct Rnd4 {                                              // cuatro ruidos blancos independientes
    __m128i s; explicit Rnd4(u32 k = 1) { u32 v[4]; for (u32 i = 0; i < 4; i++) { u32 z = k * 0x9E3779B9u + i * 0x7F4A7C15u + 0x1234567u; z = (z ^ (z >> 16)) * 0x85EBCA6Bu; z = (z ^ (z >> 13)) * 0xC2B2AE35u; v[i] = (z ^ (z >> 16)) | 1u; } s = _mm_setr_epi32((int)v[0], (int)v[1], (int)v[2], (int)v[3]); }   // semillas dispersas: seguidas darian la misma secuencia corrida una muestra
    f4 operator()() { s = _mm_xor_si128(s, _mm_slli_epi32(s, 13)); s = _mm_xor_si128(s, _mm_srli_epi32(s, 17)); s = _mm_xor_si128(s, _mm_slli_epi32(s, 5)); return _mm_cvtepi32_ps(s) * set1(4.6566129e-10f); }
};
// Azar lento y suave: camina entre blancos al azar con la velocidad pedida (Hz). Un valor por llamada.
struct Wander {
    float a = 0, b = 0, t = 1; float step(Rnd& r, float hz, float dt = BDT) { t += hz * dt; if (t >= 1) { t -= std::floor(t); a = b; b = r.bi(); } float u = t * t * (3 - 2 * t); return a + (b - a) * u; }
};

// ---------- Filtros ----------
inline float lpk(float hz) { return 1 - std::exp(-TAU * minv(hz, SRf * .49f) / SRf); }                // coeficiente de un polo
struct One { float z = 0, a = 1; void set(float hz) { a = lpk(hz); } float lp(float x) { z += a * (x - z); return z; } float hp(float x) { z += a * (x - z); return x - z; } };
// Filtro de estado variable (Simper): pasa bajos, banda y altos a la vez; estable aunque se mueva.
struct Svf {
    float a1 = 0, a2 = 0, a3 = 0, k = 1, s1 = 0, s2 = 0, lo = 0, bd = 0, hi = 0;
    void set(float hz, float q) { float g = std::tan(PIf * clampv(hz, 5.f, SRf * .47f) / SRf); k = 1 / q; a1 = 1 / (1 + g * (g + k)); a2 = g * a1; a3 = g * a2; }
    void in(float x) { float v3 = x - s2, v1 = a1 * s1 + a2 * v3, v2 = s2 + a2 * s1 + a3 * v3; s1 = 2 * v1 - s1; s2 = 2 * v2 - s2; lo = v2; bd = v1; hi = x - k * v1 - v2; }
    float lp(float x) { in(x); return lo; } float hp(float x) { in(x); return hi; } float bp(float x) { in(x); return bd * k; }   // bp con pico 1
    void reset() { s1 = s2 = 0; }
};
struct Svf4 {                                              // cuatro filtros en paralelo
    f4 a1, a2, a3, k, s1, s2; Svf4() { a1 = a2 = a3 = k = s1 = s2 = _mm_setzero_ps(); }
    void set(const float* hz, const float* q) {
        alignas(16) float A1[4], A2[4], A3[4], K[4]; for (int i = 0; i < 4; i++) { float g = std::tan(PIf * clampv(hz[i], 5.f, SRf * .45f) / SRf); K[i] = 1 / q[i]; A1[i] = 1 / (1 + g * (g + K[i])); A2[i] = g * A1[i]; A3[i] = g * A2[i]; }
        a1 = _mm_load_ps(A1); a2 = _mm_load_ps(A2); a3 = _mm_load_ps(A3); k = _mm_load_ps(K);
    }
    void in(f4 x, f4& lo, f4& bd, f4& hi) { f4 v3 = x - s2, v1 = a1 * s1 + a2 * v3, v2 = s2 + a2 * s1 + a3 * v3; s1 = v1 + v1 - s1; s2 = v2 + v2 - s2; lo = v2; bd = v1 * k; hi = x - bd - v2; }
};
struct Biquad {                                            // forma transpuesta II; recetas de Bristow-Johnson
    float b0 = 1, b1 = 0, b2 = 0, a1 = 0, a2 = 0, z1 = 0, z2 = 0; float operator()(float x) { float y = b0 * x + z1; z1 = b1 * x - a1 * y + z2; z2 = b2 * x - a2 * y; return y; }
    void norm(double B0, double B1, double B2, double A0, double A1, double A2) { b0 = (float)(B0 / A0); b1 = (float)(B1 / A0); b2 = (float)(B2 / A0); a1 = (float)(A1 / A0); a2 = (float)(A2 / A0); }
    void peak(float hz, float q, float db) { double A = std::pow(10., db / 40.), w = TAU * hz / SR, c = std::cos(w), al = std::sin(w) / (2 * q); norm(1 + al * A, -2 * c, 1 - al * A, 1 + al / A, -2 * c, 1 - al / A); }
    void hpf(float hz, float q) { double w = TAU * hz / SR, c = std::cos(w), al = std::sin(w) / (2 * q); norm((1 + c) / 2, -(1 + c), (1 + c) / 2, 1 + al, -2 * c, 1 - al); }
    void lpf(float hz, float q) { double w = TAU * hz / SR, c = std::cos(w), al = std::sin(w) / (2 * q); norm((1 - c) / 2, 1 - c, (1 - c) / 2, 1 + al, -2 * c, 1 - al); }
    void shelf(float hz, float db, bool high) { double A = std::pow(10., db / 40.), w = TAU * hz / SR, c = std::cos(w), al = std::sin(w) / 2 * std::sqrt(2.), r = 2 * std::sqrt(A) * al, s = high ? 1 : -1;
        norm(A * ((A + 1) + s * (A - 1) * c + r), -2 * s * A * ((A - 1) + s * (A + 1) * c), A * ((A + 1) + s * (A - 1) * c - r), (A + 1) - s * (A - 1) * c + r, 2 * s * ((A - 1) - s * (A + 1) * c), (A + 1) - s * (A - 1) * c - r); }
};
inline float soft(float x) { return x / (1 + std::fabs(x)); }
// Saturacion suave tipo tanh: lineal para senales chicas y tope en 1 cuando |x| >= 3.
inline f4 sat4(f4 x) { const f4 l = set1(3.f); x = _mm_max_ps(_mm_min_ps(x, l), _mm_sub_ps(_mm_setzero_ps(), l)); f4 u = x * x; return x * (set1(27.f) + u) / (set1(27.f) + set1(9.f) * u); }
inline float sat(float x) { x = clampv(x, -3.f, 3.f); float u = x * x; return x * (27 + u) / (27 + 9 * u); }
// Seno para fase en vueltas (error < 2e-4).
inline float sinr(float p) { p -= std::floor(p + .5f); float y = p * (8 - 16 * std::fabs(p)); return y * (.775f + .225f * std::fabs(y)); }

// ---------- Lectura de clips de 16 bits con interpolacion cubica (Catmull-Rom) ----------
inline f4 crw(float f) { const f4 F = set1(f), c1 = set4(-.5f, 0, .5f, 0), c2 = set4(1, -2.5f, 2, -.5f), c3 = set4(-.5f, 1.5f, -1.5f, .5f); return ((c3 * F + c2) * F + c1) * F + set4(0, 1, 0, 0); }
inline float rd1(const i16* p, f4 w) { return hsum(_mm_cvtepi32_ps(_mm_cvtepi16_epi32(_mm_loadl_epi64((const __m128i*)(p - 1)))) * w); }
inline void rd2(const i16* p, f4 w, float& l, float& r) {
    __m128i v = _mm_loadu_si128((const __m128i*)(p - 2)); v = _mm_shuffle_epi8(v, _mm_setr_epi8(0, 1, 4, 5, 8, 9, 12, 13, 2, 3, 6, 7, 10, 11, 14, 15)); l = hsum(_mm_cvtepi32_ps(_mm_cvtepi16_epi32(v)) * w); r = hsum(_mm_cvtepi32_ps(_mm_cvtepi16_epi32(_mm_srli_si128(v, 8))) * w);
}

// ---------- Reverberacion: red de 8 lineas con matriz de Hadamard, difusores a la entrada y lineas moduladas ----------
class Reverb {
public:
    void init(float scale, u32 seed);                       // scale: tamano del recinto (1 ~ sala grande)
    void set(float t60, float hz, float lowCut = 60, float mod = .4f) { t60_ = t60; hz_ = hz; lc_ = lowCut; mod_ = mod; dirty_ = true; }
    void clear();
    // Toma los envios (carriles 2 y 3) de 'in' y suma en 'out' (carriles 0 y 1).
    void process(const Bus& in, Bus& out, float gain);
    float t60() const { return t60_; }
private:
    static constexpr int SZ = 16384; struct alignas(16) Row { f4 a, b; }; std::vector<Row> m_; u32 w_ = 0; float len_[8]{}, ph_[8]{}; f4 za_, zb_, la_, lb_, ga_, gb_, da_, db_, hk_; float t60_ = 2, hz_ = 4000, lc_ = 60, mod_ = .4f, g_ = 0; bool dirty_ = true;
    struct Ap { std::vector<float> b; int n = 1, i = 0; float tick(float x, float g) { float d = b[(size_t)i], y = d - g * x; b[(size_t)i] = x + g * y; if (++i >= n) i = 0; return y; } } ap_[2][4];
};

// Limitador con anticipacion: nunca pasa de 'ceil'. Retardo 2*LA muestras.
class Limiter {
public:
    static constexpr int LA = 72; void reset(); float ceil = .944f, rel = 0;
    void process(float* st, int n); float gr() const { return gmin_; }         // gr: reduccion maxima del ultimo bloque
private:
    float d_[2][LA * 2]{}; int di_ = 0; float env_ = 1, hold_ = 1, box_[LA]{}; int bi_ = 0; double sum_ = LA; float q_[LA + 1]{}; int qt_[LA + 1]{}; int qh_ = 0, qn_ = 0, t_ = 0; float gmin_ = 1;
};

// Medicion de sonoridad (ITU-R BS.1770): filtro K y potencia por bloque de 100 ms.
struct Loudness { Biquad a[2], b[2]; double acc = 0; int n = 0; std::vector<float> pw; Loudness(); void add(const float* st, int frames); float integrated() const; float maxShort(int blocks = 30) const; };

// Cola de un productor y un consumidor, sin bloqueos.
template <class T, int N> struct Ring {
    static_assert(std::is_trivially_copyable_v<T> && (N & (N - 1)) == 0); std::unique_ptr<T[]> q{new T[N]}; alignas(64) std::atomic<u32> w{0}; alignas(64) std::atomic<u32> r{0};
    bool push(const T& x) { u32 a = w.load(std::memory_order_relaxed); if (a - r.load(std::memory_order_acquire) >= (u32)N) return false; q[a & (N - 1)] = x; w.store(a + 1, std::memory_order_release); return true; }
    const T* peek() const { u32 a = r.load(std::memory_order_relaxed); return a == w.load(std::memory_order_acquire) ? nullptr : &q[a & (N - 1)]; } void pop() { r.store(r.load(std::memory_order_relaxed) + 1, std::memory_order_release); }
};
struct FlushDenormals { unsigned o; FlushDenormals() : o(_mm_getcsr()) { _mm_setcsr(o | 0x8040); } ~FlushDenormals() { _mm_setcsr(o); } };

} // namespace ig::snd

// Ignis — banco de sonidos: cada efecto se sintetiza una sola vez al arrancar (en hilos aparte) y queda en memoria en 16 bits.
#pragma once
#include "audio/audio.h"
#include "audio/sintesis.h"
#include <thread>

namespace ig::snd {

struct Clip {                                              // inmutable una vez publicado; d[-PAD] .. d[n + PAD - 1] son validos
    static constexpr int PAD = 4; std::unique_ptr<i16[]> mem; const i16* d = nullptr; int n = 0; int ch = 1; float g = 1; bool loop = false; float root = 60;
};

// Clips internos que no son parte de Snd: transitorios de motores y sucesos de los ambientes.
enum Fx : int { FX0 = (int)Snd::COUNT, FX_IGN_BIG = FX0, FX_IGN_MID, FX_IGN_SMALL, FX_IGN_MODEL, FX_CUT, FX_WATER_POP, FX_GAS,
    FX_KISKADEE, FX_HORNERO, FX_THRUSH, FX_SPARROW, FX_DOVE, FX_TERO, FX_DOG, FX_GULL, FX_THUNDER, FX_TOOLS, FX_YARD, FX_CABIN, FX_GROAN, FX_HORN_FAR, FX_SIREN, FX_HISS, FX_COUNT };
// Tablas en bucle: ruido de chorro con ondas de choque para tres tamanos de motor (joroba en 45, 320 y 1600 Hz a velocidad 1).
enum Tab : int { TAB_JET_LO, TAB_JET_MD, TAB_JET_HI, TAB_JETS, TAB_VOCES = TAB_JETS, TAB_COUNT }; constexpr float TAB_HZ[TAB_JETS] = {45, 320, 1600};   // VOCES: murmullo de gente hablando

class Bank : NoCopy {
public:
    static constexpr int VAR = 8, N = FX_COUNT * VAR;
    ~Bank() { stop(); }
    void start(int threads); void wait(); void halt() { quit_ = true; wait(); } void stop();
    const Clip* get(int s, int v) const { return c_[s * VAR + v].load(std::memory_order_acquire); }
    int vars(int s) const { int n = 0; while (n < VAR && get(s, n)) n++; return n; }
    const Clip* table(int t) const { return t_[t].load(std::memory_order_acquire); }
    float progress() const { int t = total_.load(); return t ? (float)done_.load() / (float)t : 1.f; }
    void add(std::function<void()> f) { jobs_.push_back(std::move(f)); }           // antes de start()
    static const Clip* make(const Buf& L, const Buf* R, float gain = 1, bool loop = false, float root = 60);    // cuantiza a 16 bits con rampa en los extremos
private:
    std::atomic<const Clip*> c_[N]{}, t_[TAB_COUNT]{}; std::vector<std::function<void()>> jobs_; std::vector<std::thread> th_; std::atomic<int> next_{0}, done_{0}, total_{0}; std::atomic<bool> quit_{false};
    void run();
};

// Datos de mezcla de cada efecto.
struct SndInfo { float level /*sonoridad de cerca: dB con filtro K en los 60 ms mas fuertes*/, ref /*m a los que cae 6 dB*/, send /*a la reverberacion*/, pj /*variacion de tono*/, vj /*variacion de volumen dB*/; int prio, var; };
const SndInfo& sndInfo(int s);
void renderSnd(int s, int variant, Buf& L, Buf& R);        // R vacio = mono

} // namespace ig::snd

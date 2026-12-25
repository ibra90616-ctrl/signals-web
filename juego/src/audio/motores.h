// Ignis — sonido de motores cohete en tiempo real. El hilo principal lleva la historia de cada fuente y calcula lo que llega ahora al oido
// (tiempo retardado, Doppler, directividad, absorcion); el hilo de audio sintetiza el ruido con esos parametros.
#pragma once
#include "audio/audio.h"
#include "audio/banco.h"

namespace ig::snd {

struct EngParam {                                          // estado ya "llegado" al oyente de un grupo de motores vecinos
    int id = 0, kind = 0; float g = 0, gs = 0;             // ganancia RMS por aire y por estructura; kind -1: apagar ese grupo
    float fs = 45, f1 = 60, f4 = 2000, tilt = -2.5f, bump = 300;    // joroba con choques (0,02 ve/D); bandas de soplido: la mas grave, la mas aguda, pendiente dB/octava y pico fino (0,2 ve/de)
    float crk = 0, rough = 0, slow = 1;                    // parte de choques 0..1, aspereza, ritmo de las oleadas Hz
    float lpf = 18000, comb = 0, combG = 0, combF = 3000;  // absorcion del aire; reflexion en el suelo: muestras, ganancia, corte
    float pan = 0, front = 1, width = 1, flut = 0;         // -1..1 izquierda-derecha, 1 adelante .. -1 atras, ancho estereo, ondulacion por viento dB
    float send = .2f, ton = 100, thr = 1, inside = 0;      // envio a la reverberacion, segundos desde el encendido, regulacion, cabina
};
struct EngEvent { int fx; float vol, pitch; dvec3 pos; };   // transitorio que hay que disparar ahora

class EngTracker {                                         // hilo principal
public:
    EngTracker(); void engine(const Audio::Engine& e); void clear();
    // Avanza y devuelve los parametros de cada grupo audible y los transitorios que llegan en este cuadro.
    int step(double now, float dt, const Audio::Listener& l, EngParam* out, int max, EngEvent* ev, int& nev, int maxEv);
    static float mapSpl(float spl);                         // nivel sonoro real (dB SPL) -> RMS digital en dBFS
    static constexpr int GROUPS = 12;
private:
    struct In { u64 key = 0; Audio::Engine e; int grp = -1, old = -1; bool fresh = false, used = false, lit = false; }; static constexpr int MAXIN = 192; std::vector<In> in_;
    struct Hist { double t; dvec3 p; vec3 v, d; float F, thr; }; static constexpr int NH = 4096;
    struct Group { bool on = false, att = false; int id = 0, kind = 0; float De = 1, de = 1, ve = 2800, Fmax = 1; std::vector<Hist> h; u32 w = 0; double tOn = -1e9, tOff = -1e9, te = -1e9; bool live = false, moved = false; dvec3 p; vec3 v; }; std::vector<Group> g_; std::vector<int> dead_; int nid_ = 1, age_ = 0; dvec3 lpos_; bool has_ = false;
    bool arrive(const Group& g, double now, const Audio::Listener& l, Hist& h, double& te) const;
};

class EngVoice {                                           // hilo de audio
public:
    int id = 0; bool on = false; int idle = 0; void start(const EngParam& p, u32 seed, const Bank* b); void set(const EngParam& p) { t_ = p; idle = 0; } void render(Bus& out); float level() const { return cur_.g + cur_.gs; } bool silent() const { return cur_.g < 1e-5f && cur_.gs < 1e-5f; } EngParam& target() { return t_; }
private:
    EngParam t_, cur_; Rnd r_; Rnd4 n_, m_; Svf4 a_, b_, air_; f4 ga_, gb_, gab_, gbb_; Wander w_[8]; const Clip* tab_ = nullptr; float tabHz_ = 45; u64 p1_ = 0, p2_ = 0;
    float comb_[2][1024]{}; int ci_ = 0; One cl_[2]; float itd_[2][64]{}; int di_ = 0; One shadow_[2]; float gL_ = 0, gR_ = 0, gS_ = 0, gK_ = 0, combD_ = 0, burst_ = 1, sL_ = 0; float rt_ = 0, ry1_ = 0, ry2_ = 0, rc1_ = 0, rc2_ = 0;
    void bands();
};

} // namespace ig::snd

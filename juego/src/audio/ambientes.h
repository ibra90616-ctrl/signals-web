// Ignis — sonidos continuos (ambientes, viento, maquinas) sintetizados en el hilo de audio: ruido en cuatro bandas con vida propia, tonos, granos y sucesos sueltos del banco.
#pragma once
#include "audio/audio.h"
#include "audio/banco.h"

namespace ig::snd {

struct LoopParam { u64 key = 0; int kind = 0; float g = 0, level = 0, pitch = 1, pan = 0, lpf = 19000, width = 1, send = 0; };
class LoopVoice {
public:
    u64 key = 0; bool on = false; int idle = 0; void start(const LoopParam& p, u32 seed, const Bank* b); void set(const LoopParam& p) { t_ = p; idle = 0; } void render(Bus& out); bool silent() const { return cur_.g < 1e-5f && t_.g < 1e-5f; } LoopParam& target() { return t_; } int kind() const { return cur_.kind; }
private:
    struct Prog { float f[4]{100, 300, 900, 2700}, q[4]{.6f, .6f, .6f, .6f}, g[2][4]{}; float tf[4]{}, ta[4]{}; float rate = 0, f0 = 1000, f1 = 4000, t60 = .004f, ga = 0, gs = .7f; float crk = 0, crkHz = 45; int tab = TAB_JET_LO; };   // lo que cada ambiente decide por bloque
    struct Ev { const Clip* c = nullptr; double pos = 0; float gl = 0, gr = 0, a = 1, zl = 0, zr = 0; }; struct Cri { float f = 4400, ph = 0, t = 0, next = 0, amp = 0, a = 0, pan = 0, pr = 34, len = 1; int np = 3, k = 0; };
    LoopParam t_, cur_; Rnd r_; Rnd4 n_, m_; Svf4 a_, b_, air_; Wander w_[6]; f4 ga_, gb_; float gL_ = 0, gR_ = 0; const Bank* bank_ = nullptr; Ev ev_[5]; float e1_ = 0, e2_ = 0; Cri cri_[6];
    f4 px_, py_, y1_, y2_, c1_, c2_; float ta_[4]{}; float gt_ = 0; int gk_ = 0; float env_ = 0, et_ = 0, wv_[3]{.1f, .45f, .8f}, wp_[3]{8, 9.5f, 7.4f}, wl_[3]{.3f, -.3f, 0}; u64 cp_ = 0, cq_ = 0; float ck_ = 0;
    void program(Prog& p); void events(); void spawn(int fx, float db, float spread); void crickets(float* l, float* r);
};
float loopLevel(int kind);                                  // ganancia nominal dB con level = 1
float loopRef(int kind);                                    // distancia de referencia m

} // namespace ig::snd

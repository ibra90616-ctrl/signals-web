// Ignis — sonidos continuos (ambientes, viento, maquinas) sintetizados en el hilo de audio.
#pragma once
#include "audio/audio.h"
#include "audio/dsp.h"

namespace ig::snd {

struct LoopParam { u64 key = 0; int kind = 0; float g = 0, level = 0, pitch = 1, pan = 0, lpf = 19000, width = 1, send = 0; };
class LoopVoice {
public:
    u64 key = 0; bool on = false; int idle = 0; void start(const LoopParam& p, u32 seed); void set(const LoopParam& p) { t_ = p; idle = 0; } void render(Bus& out); bool silent() const { return cur_.g < 1e-5f && t_.g < 1e-5f; } LoopParam& target() { return t_; } int kind() const { return cur_.kind; }
private:
    LoopParam t_, cur_; Rnd r_; Rnd4 n_, m_; Svf4 a_, b_, air_; Wander w_[6]; f4 ga_, gb_; float gL_ = 0, gR_ = 0; double ph_ = 0; float ev_ = 0; float y1_ = 0, y2_ = 0, c1_ = 0, c2_ = 0;
};
float loopLevel(int kind);                                  // nivel nominal dBFS con level = 1
float loopRef(int kind);                                    // distancia de referencia m

} // namespace ig::snd

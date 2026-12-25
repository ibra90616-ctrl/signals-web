// Ignis — musica generada en vivo: instrumentos propios, temas escritos nota por nota y secuenciador. Corre en el hilo de audio.
#pragma once
#include "audio/audio.h"
#include "audio/dsp.h"
#include "audio/banco.h"

namespace ig::snd {

class Music {
public:
    Music(); void init(Bank& b); void play(int track, float fade); void mood(float k) { mood_ = k; } int notes() const { return active_; }
    void render(float* L, float* R);                        // un bloque
private:
    struct Pluck { bool on = false; std::vector<float> d; int n = 0, i = 0; float lp = 0, g = 0, b = .5f, amp = 0, pan = 0; int age = 0, deck = 0; }; std::vector<Pluck> pk_; struct Pad { float ph[3]{}, f = 0, a = 0, t = 0; int deck = 0; One lp; } pad_[8];
    struct Deck { int tr = 0; float g = 0, dg = 0; double beat = 0; int step = 0; } dk_[2]; int cur_ = 0; Rnd r_{5}; Reverb rv_; Bus in_, out_; float mood_ = -1; int active_ = 0;
    void note(float m, float v, float pan, int deck);
};

} // namespace ig::snd

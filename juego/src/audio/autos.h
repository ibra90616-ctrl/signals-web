// Ignis — sonido de autos, motos, camiones y aviones a helice, explosion por explosion: cada cilindro suelta su soplido en el cano, ahi rebota, se empina y sale por la punta;
// aparte van la aspiracion, las valvulas, la helice, el burro de arranque, las gomas (rodadura y chirrido) y la bocina.
#pragma once
#include "audio/audio.h"
#include "audio/banco.h"

namespace ig::snd {

struct MotD {                                              // como esta hecho un motor, para el oido
    int cil, ban; float ral, corte;                        // cilindros, escapes separados, vueltas minimas y maximas
    float sube, baja, largo, dif, rebota;                  // ms que tarda en subir y en caer el soplido; m de cano; ms de diferencia entre ramales; parte que rebota en la punta
    float sil0, sil1, emp;                                 // Hz donde corta el silenciador, sin carga y a fondo; cuanto se empina la onda (muestras)
    float adm, admF, mec, mecF, zumba;                     // aspiracion: parte y resonancia; valvulas: parte y banda; engranajes: parte
    float gol, turbo, pop; int palas;                      // golpeteo diesel, silbido del turbo, petardeo al soltar, palas de la helice
    float nivel, ref, gira;                                // dB a fondo, m a los que cae 6 dB; cuanto se nota de que lado esta el escape
};
const MotD& motD(int kind);

struct AutoParam {
    u64 key = 0; int kind = 0; float g = 0, rpm = 0, carga = 0, gas = 0;              // rpm: ya con Doppler
    float esc = 1, adm = 1, mec = 1, dentro = 0;                                       // cuanto se oye cada parte desde donde esta el oyente
    float rod = 0, rodF = 1, grava = 0, adoq = 0, moj = 0, chi = 0, chiF = 1, boc = 0, arr = 0;     // gomas, bocina, burro
    float pan = 0, lpf = 19000, width = .2f, send = .1f, dop = 1, gr = 0; u32 sem = 0;     // gr: ganancia de lo que no es motor
};
bool autoParam(const Audio::Auto& a, const Audio::Listener& l, AutoParam& p);           // hilo principal; falso: no se oye

class AutoVoice {                                          // hilo de audio
public:
    u64 key = 0; bool on = false; int idle = 0; void start(const AutoParam& p, u32 seed); void set(const AutoParam& p) { t_ = p; idle = 0; } void render(Bus& out); bool silent() const { return cur_.g + cur_.gr < 1e-5f && t_.g + t_.gr < 1e-5f; } AutoParam& target() { return t_; } int kind() const { return cur_.kind; }
private:
    static constexpr int NP = 1024, NI = 256; struct Cano { float in[NI]{}, d[NP]{}, p1 = 0, p2 = 0; One re, ra, cs; Svf sil, ch; float corta[256]{}; };
    struct Ev { float ph; u8 cil, ban, que; }; Ev ev_[40]; int ne_ = 0, k_ = 0; float fc_[12], dc_[12];               // que: 0 escape, 1 aspiracion, 2 pala
    AutoParam t_, cur_; Rnd r_; Cano c_[2]; float adm_[NI]{}, hel_[NI]{}, a1_ = 0, a2_ = 0, h1_ = 0, h2_ = 0, em_ = 0, ph_ = 0, dph_ = 0, wz_ = 0, wa_ = 0; int i_ = 0, jd_ = 0; Svf ad_[3], me_, go_[3], ro_, rg_, mj_, cab_, cb_, tu_, cr_[2]; One hh_, ha_, sh_[2], ai_[2], jt_, am_; Wander w_[6]; float ms_ = 0, agc_ = 1, gE_[2]{0, 0}, gR_[2]{0, 0}, caAnt_ = 0, popT_ = 0, popA_ = 0, c1_ = 0, c2_ = 0, salto_[2]{0, .37f}, za_[2]{0, 0}, b1_ = 0, b2_ = 0, be_ = 0, tur_ = 0, gt_ = 0, gy1_ = 0, gy2_ = 0, ga_ = 0, gb_ = 0, ap_ = 0;
    void arma(); void mete(float* ring, float t, float a) { const int k = (int)t; const float f = t - (float)k; ring[(i_ + k) & (NI - 1)] += a * (1 - f); ring[(i_ + k + 1) & (NI - 1)] += a * f; }
};

} // namespace ig::snd

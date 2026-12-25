#include "audio/musica.h"

namespace ig::snd {

// Primera version: arpegio pulsado y colchon con progresiones escritas por tema.
struct Tr { float bpm; const char* ch[8]; int pat; float pad, plk; };   // acordes: notas MIDI relativas en texto corto
static const int C[14][8][4] = {{}, {{50, 57, 62, 66}, {43, 55, 62, 66}, {47, 54, 62, 66}, {45, 57, 61, 64}, {50, 57, 62, 66}, {43, 55, 62, 66}, {52, 55, 59, 62}, {45, 57, 61, 64}}, {{43, 55, 59, 62}, {48, 55, 60, 64}, {40, 55, 59, 64}, {50, 57, 62, 66}, {43, 55, 59, 62}, {48, 55, 60, 64}, {50, 57, 60, 66}, {43, 55, 59, 62}},
    {{40, 55, 59, 66}, {48, 55, 59, 64}, {43, 57, 59, 62}, {50, 57, 62, 66}, {40, 55, 59, 66}, {48, 55, 59, 64}, {45, 55, 60, 64}, {47, 57, 62, 66}}, {{45, 52, 60, 64}, {41, 53, 57, 60}, {48, 55, 60, 64}, {43, 55, 59, 62}, {45, 52, 60, 64}, {41, 53, 57, 60}, {38, 53, 57, 62}, {40, 52, 56, 59}}, {{38, 50, 57, 62}, {38, 50, 57, 65}, {34, 50, 58, 62}, {33, 49, 57, 64}, {38, 50, 57, 62}, {43, 50, 58, 62}, {34, 50, 58, 65}, {33, 49, 57, 61}},
    {{38, 50, 57, 65}, {41, 53, 57, 60}, {48, 52, 55, 60}, {43, 50, 59, 62}, {34, 50, 58, 65}, {41, 53, 57, 60}, {48, 52, 55, 64}, {38, 50, 57, 62}}, {{38, 57, 62, 68}, {40, 56, 62, 66}, {38, 57, 61, 66}, {35, 54, 61, 66}, {38, 57, 62, 68}, {40, 56, 62, 66}, {43, 57, 62, 66}, {45, 57, 59, 64}}, {{37, 56, 59, 64}, {33, 56, 61, 64}, {40, 54, 59, 63}, {35, 54, 57, 61}, {37, 56, 59, 64}, {33, 56, 61, 64}, {42, 57, 61, 64}, {44, 56, 60, 63}},
    {{38, 50, 57, 64}, {36, 52, 55, 62}, {38, 50, 57, 65}, {33, 52, 57, 60}, {34, 53, 57, 62}, {36, 52, 55, 60}, {38, 50, 57, 64}, {38, 50, 57, 62}}, {{36, 51, 55, 60}, {32, 51, 56, 60}, {37, 49, 56, 61}, {36, 51, 55, 58}, {36, 51, 55, 60}, {32, 51, 56, 63}, {31, 50, 55, 58}, {36, 48, 55, 63}}, {{42, 57, 61, 68}, {38, 57, 61, 66}, {40, 56, 59, 66}, {35, 54, 59, 62}, {42, 57, 61, 68}, {38, 57, 61, 66}, {33, 56, 61, 64}, {37, 56, 59, 65}},
    {{50, 57, 62, 66}, {43, 55, 59, 62}, {45, 57, 61, 64}, {50, 57, 62, 66}, {43, 59, 62, 67}, {45, 57, 64, 67}, {50, 62, 66, 69}, {50, 62, 66, 69}}, {{47, 54, 59, 62}, {43, 55, 59, 62}, {40, 55, 59, 64}, {42, 54, 57, 61}, {47, 54, 59, 62}, {43, 55, 59, 62}, {43, 55, 59, 66}, {43, 55, 59, 66}}};
static const float BPM[14] = {60, 72, 92, 100, 112, 120, 120, 50, 48, 62, 44, 84, 96, 60}, PAD[14] = {0, .5f, .25f, .4f, .4f, .8f, .9f, 1, .8f, 1, 1, .6f, .9f, .5f}, PLK[14] = {0, .6f, 1, .8f, .8f, .5f, .7f, .35f, .4f, .5f, .3f, .8f, .9f, .6f};

Music::Music() { pk_.resize(24); for (auto& p : pk_) p.d.assign(1200, 0.f); rv_.init(1.1f, 9); rv_.set(3.2f, 5200, 120, .5f); }
void Music::init(Bank&) {}
void Music::play(int t, float fade) { if (dk_[cur_].tr == t) return; float s = 1 / maxv(fade * (float)SR / BLK, 4.f); dk_[cur_].dg = -s; cur_ ^= 1; Deck& d = dk_[cur_]; d.tr = t; d.g = 0; d.dg = s; d.beat = 0; d.step = -1; }
void Music::note(float m, float v, float pan, int deck) { Pluck* b = &pk_[0]; for (auto& p : pk_) { if (!p.on) { b = &p; break; } if (p.age > b->age) b = &p; } float f = mtof(m); b->n = clampv((int)(SRf / f - .5f), 8, 1199); b->i = 0; b->on = true; b->age = 0; b->amp = v; b->pan = pan; b->deck = deck; b->g = std::pow(10.f, -3 / (f * 3.2f)); float z = 0; for (int i = 0; i < b->n; i++) { z += .35f * (r_.bi() - z); b->d[(size_t)i] = z * 2; } b->lp = 0; }
void Music::render(float* Lo, float* Ro) {
    for (int n = 0; n < BLK; n++) { in_.s[n] = out_.s[n] = _mm_setzero_ps(); } active_ = 0;
    for (int k = 0; k < 2; k++) {
        Deck& d = dk_[k]; d.g = clampv(d.g + d.dg, 0.f, 1.f); if (!d.tr || (d.g <= 0 && k != cur_)) { if (k != cur_) d.tr = 0; continue; } d.beat += BPM[d.tr] / 60 * BDT; int st = (int)(d.beat * 2); if (st == d.step) continue; d.step = st; int bar = st / 8, ph = st % 8; if (d.tr >= 12 && bar >= 8) continue; const int* c = C[d.tr][bar % 8]; static const int P[8] = {0, 2, 1, 3, 2, 3, 1, 2};
        if (ph % (d.tr >= 7 && d.tr <= 10 ? 4 : 1) == 0) note((float)c[P[ph]] + (P[ph] && ph > 4 ? 0 : 0), PLK[d.tr] * (ph ? .16f : .24f) * r_.jit(.15f), .3f * r_.bi(), k); if (ph == 0) for (int j = 0; j < 4; j++) { Pad& p = pad_[k * 4 + j]; p.f = mtof((float)c[j]); p.t = PAD[d.tr] * .035f; p.deck = k; p.lp.set(700); }
    }
    for (int k = 0; k < 2; k++) if (!dk_[k].tr || (dk_[k].tr >= 12 && dk_[k].step >= 64)) for (int j = 0; j < 4; j++) pad_[k * 4 + j].t = 0;
    for (auto& p : pk_) if (p.on) { active_++; float gd = dk_[p.deck].g * p.amp; for (int n = 0; n < BLK; n++) { float x = p.d[(size_t)p.i]; p.lp += .62f * (x - p.lp); p.d[(size_t)p.i] = p.lp * p.g; if (++p.i >= p.n) p.i = 0; float y = x * gd; in_.s[n] = in_.s[n] + set4(y * (1 - p.pan), y * (1 + p.pan), y * .35f, y * .35f); } if (++p.age > 1800) p.on = false; }
    for (auto& p : pad_) if (p.a > 1e-5f || p.t > 0) { for (int n = 0; n < BLK; n++) { p.a += (p.t - p.a) * 2e-5f; float x = 0; for (int i = 0; i < 3; i++) { p.ph[i] += p.f * DT * (1 + .0025f * (float)(i - 1)); if (p.ph[i] >= 1) p.ph[i] -= 1; x += 2 * p.ph[i] - 1; } x = p.lp.lp(x) * p.a * dk_[p.deck].g; in_.s[n] = in_.s[n] + set4(x, x, x * .6f, x * .6f); } }
    rv_.process(in_, out_, .4f); for (int n = 0; n < BLK; n++) { alignas(16) float a[4]; _mm_store_ps(a, in_.s[n] + out_.s[n]); Lo[n] = a[0]; Ro[n] = a[1]; }
}

} // namespace ig::snd

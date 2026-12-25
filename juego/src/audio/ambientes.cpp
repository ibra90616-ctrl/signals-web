#include "audio/ambientes.h"

namespace ig::snd {

// Primera version: cuatro bandas de ruido con oleadas mas un tono y granos sueltos, segun tabla.
struct Amb { const char* id; float lv, ref; float f[4], a[4]; float slow, depth; float tone, ta; float rate, gf; };
static const Amb AMB[LOOP_COUNT] = {
    {"viento", -16, 30, {90, 260, 700, 2200}, {1, .7f, .45f, .25f}, 1.2f, .5f, 0, 0, 0, 0}, {"reentrada", -12, 60, {45, 120, 420, 3000}, {1, .8f, .5f, .25f}, 3, .6f, 0, 0, 30, 900}, {"ruedas", -22, 8, {90, 300, 900, 2600}, {.6f, .7f, .5f, .4f}, 5, .6f, 180, .2f, 60, 1800}, {"bombas", -20, 15, {60, 180, 600, 2400}, {.6f, .5f, .4f, .2f}, 2, .2f, 148, .5f, 0, 0},
    {"ventilacion", -20, 20, {500, 1800, 4200, 8000}, {.2f, .5f, .8f, .6f}, 1.4f, .25f, 0, 0, 0, 0}, {"fuego", -20, 12, {70, 240, 1200, 5000}, {1, .5f, .2f, .15f}, 5, .7f, 0, 0, 14, 2400}, {"grillos", -34, 12, {300, 1200, 4300, 4700}, {.05f, .03f, .1f, .1f}, 1, .2f, 4400, .5f, 0, 0}, {"pajaros", -34, 20, {200, 700, 2600, 4200}, {.2f, .15f, .1f, .05f}, .6f, .4f, 0, 0, 2, 3200},
    {"mar", -22, 60, {90, 350, 1100, 3500}, {1, .8f, .6f, .35f}, .18f, .9f, 0, 0, 0, 0}, {"viento_marte", -26, 40, {55, 130, 320, 800}, {1, .7f, .4f, .1f}, .35f, .8f, 0, 0, 6, 1500}, {"viento_venus", -20, 60, {38, 75, 150, 320}, {1, .8f, .4f, .12f}, .16f, .7f, 0, 0, 0, 0}, {"estacion", -30, 10, {110, 290, 800, 2600}, {.8f, .6f, .35f, .15f}, .3f, .08f, 120, .35f, 0, 0},
    {"taller", -34, 15, {60, 200, 700, 2600}, {.8f, .4f, .2f, .1f}, .3f, .25f, 100, .2f, .4f, 1700}, {"lluvia", -26, 40, {400, 1500, 4000, 8500}, {.25f, .4f, .6f, .5f}, .3f, .15f, 0, 0, 45, 3800}, {"brisa", -34, 40, {150, 500, 1800, 4800}, {.6f, .5f, .5f, .4f}, .25f, .8f, 0, 0, 0, 0}, {"centro", -32, 60, {60, 160, 500, 1600}, {1, .6f, .3f, .15f}, .2f, .5f, 98, .25f, .2f, 900},
    {"tela", -18, 15, {70, 220, 800, 2600}, {1, .8f, .5f, .3f}, 9, 1, 0, 0, 0, 0}, {"diluvio", -14, 50, {120, 500, 2000, 6000}, {.6f, .8f, .8f, .5f}, 1.5f, .2f, 0, 0, 0, 0}, {"traje", -34, 3, {180, 700, 1500, 3500}, {.4f, .5f, .3f, .1f}, .3f, 1, 240, .1f, 0, 0}, {"grua", -22, 15, {90, 350, 1200, 3000}, {.5f, .4f, .25f, .1f}, 2, .25f, 210, .6f, 0, 0}};
float loopLevel(int k) { return AMB[k].lv; } float loopRef(int k) { return AMB[k].ref; }

void LoopVoice::start(const LoopParam& p, u32 seed) { *this = LoopVoice(); key = p.key; on = true; t_ = cur_ = p; cur_.g = 0; r_ = Rnd(seed); n_ = Rnd4(seed + 3); m_ = Rnd4(seed + 5); ga_ = gb_ = _mm_setzero_ps(); }
void LoopVoice::render(Bus& out) {
    auto go = [](float& x, float t, float k) { x += (t - x) * k; }; LoopParam& c = cur_; if (idle++ > 90) t_.g *= .97f; go(c.g, t_.g, .06f); go(c.level, t_.level, .08f); go(c.pitch, t_.pitch, .08f); go(c.pan, t_.pan, .15f); go(c.lpf, t_.lpf, .15f); go(c.width, t_.width, .15f); go(c.send, t_.send, .15f); if (silent()) return;
    const Amb& A = AMB[c.kind]; float P = 0, g[4], f[4]; for (int i = 0; i < 4; i++) { f[i] = clampv(A.f[i] * c.pitch, 25.f, 12000.f); float m = std::exp(A.depth * 1.1f * w_[i].step(r_, A.slow * (1 + .4f * (float)i))); g[i] = A.a[i] * m; P += A.a[i] * A.a[i]; } P = 1 / std::sqrt(P); for (int i = 0; i < 4; i++) g[i] *= P / std::sqrt(1.3889e-5f * 1.5708f * f[i] * 1.6f);
    const float Fa[4] = {f[0], f[0], f[1], f[1]}, Q[4] = {.6f, .6f, .6f, .6f}, Fb[4] = {f[2], f[2], f[3], f[3]}, Fl[4] = {c.lpf, c.lpf, c.lpf, c.lpf}; a_.set(Fa, Q); b_.set(Fb, Q); air_.set(Fl, Q); f4 na = set4(g[0], g[0], g[1], g[1]), nb = set4(g[2], g[2], g[3], g[3]), da = (na - ga_) * set1(1.f / BLK), db = (nb - gb_) * set1(1.f / BLK); f4 A0 = ga_, B0 = gb_; ga_ = na; gb_ = nb;
    float p = clampv(c.pan, -1.f, 1.f), tL = c.g * std::sqrt(.5f - .4f * p) * 1.4f, tR = c.g * std::sqrt(.5f + .4f * p) * 1.4f, dL = (tL - gL_) / BLK, dR = (tR - gR_) / BLK; double w = A.tone * c.pitch * DT;
    for (int n = 0; n < BLK; n++) {
        f4 lo, bd, hi, s; a_.in(n_(), lo, bd, hi); s = bd * A0; b_.in(m_(), lo, bd, hi); s = s + bd * B0; A0 = A0 + da; B0 = B0 + db; alignas(16) float S[4]; _mm_store_ps(S, s); float L = S[0] + S[2], R = S[1] + S[3], x = 0;
        if (A.ta > 0) { ph_ += w; if (ph_ >= 1) ph_ -= 1; x += A.ta * (sinr((float)ph_) + .4f * sinr((float)(ph_ * 2)) + .2f * sinr((float)(ph_ * 3))); }
        if (A.rate > 0) { if ((ev_ -= DT) <= 0) { ev_ = r_.expo(1 / (A.rate * maxv(c.pitch, .1f))); float w1 = TAU * A.gf * r_.range(.5f, 1.8f) / SR, d = std::exp(-6.9f / (r_.range(.008f, .05f) * SRf)); c1_ = 2 * d * std::cos(w1); c2_ = d * d; y1_ += std::exp(.8f * r_.gauss()) * std::sin(w1) * 1.2f; } float y = c1_ * y1_ - c2_ * y2_; y2_ = y1_; y1_ = y; x += y; }
        float M = .5f * (L + R) + x, D = .5f * (L - R) * c.width; air_.in(set4(M + D, M - D, 0, 0), lo, bd, hi); _mm_store_ps(S, lo); gL_ += dL; gR_ += dR; L = S[0] * gL_; R = S[1] * gR_; out.s[n] = out.s[n] + set4(L, R, L * c.send, R * c.send);
    }
}

} // namespace ig::snd

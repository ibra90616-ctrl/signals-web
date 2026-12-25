#include "audio/banco.h"

namespace ig::snd {

// ---------- Banco ----------
const Clip* Bank::make(const Buf& L, const Buf* R, float gain, bool loop, float root) {
    auto c = new Clip; c->ch = R ? 2 : 1; c->n = (int)L.size(); c->loop = loop; c->root = root; float pk = 1e-6f; for (float x : L) pk = maxv(pk, std::fabs(x)); if (R) for (float x : *R) pk = maxv(pk, std::fabs(x));
    int P = Clip::PAD, ch = c->ch, n = c->n; c->mem.reset(new i16[(size_t)((n + 2 * P) * ch)]()); i16* d = c->mem.get() + P * ch; float k = 32767.f / pk; c->g = pk / 32767.f * gain; const int fi = 24, fo = 240;
    for (int i = 0; i < n; i++) { float e = 1; if (!loop) { if (i < fi) e = (float)i / fi; if (n - 1 - i < fo) e *= (float)(n - 1 - i) / fo; } for (int j = 0; j < ch; j++) d[i * ch + j] = (i16)std::lround((j ? (*R)[(size_t)i] : L[(size_t)i]) * k * e); }
    if (loop) for (int i = 0; i < P * ch; i++) { d[n * ch + i] = d[i]; d[-1 - i] = d[n * ch - 1 - i]; }
    c->d = d; return c;
}
// Ruido de chorro: joroba ancha en la frecuencia base, oleadas, algo de asimetria hacia la compresion y frentes de choque por propagacion no lineal.
static const Clip* jetTable(int k) {
    static const int LG[] = {19, 18, 17}; int n = 1 << LG[k]; float f0 = TAB_HZ[k]; Buf u = spectral(n, 100 + (u32)k, [f0](float f) { float x = f / f0; return x * x / (1 + x * x * x * std::sqrt(x)) * std::exp(-sqr(sqr(f / 15000))); });
    slowAM(u, f0 / 7, 2.6f, 200 + (u32)k); slowAM(u, f0 / 40, 1.6f, 210 + (u32)k); normRms(u); for (float& x : u) x += .085f * x * x; steepen(u, 1.5f * SRf / (TAU * f0), true); double m = 0; for (float x : u) m += x; for (float& x : u) x -= (float)(m / n); normRms(u); return Bank::make(u, nullptr, 1, true);
}
void Bank::run() { FlushDenormals fd; for (;;) { int i = next_++; if (i >= (int)jobs_.size() || quit_) return; jobs_[(size_t)i](); done_++; } }
void Bank::start(int threads) {
    std::vector<std::function<void()>> mine; auto fx = [&](int a, int b) { for (int s = a; s < b; s++) for (int v = 0; v < sndInfo(s).var; v++) mine.push_back([this, s, v] { Buf L, R; renderSnd(s, v, L, R); c_[s * VAR + v].store(make(L, R.empty() ? nullptr : &R), std::memory_order_release); }); };
    const int ui = (int)Snd::Cash + 1; fx(0, ui); mine.insert(mine.end(), jobs_.begin(), jobs_.end()); jobs_.clear();      // primero la interfaz y los instrumentos (el menu los necesita ya), despues el resto
    fx(ui, FX_COUNT); for (int k = 0; k < TAB_COUNT; k++) mine.push_back([this, k] { t_[k].store(jetTable(k), std::memory_order_release); });
    jobs_ = std::move(mine); total_ = (int)jobs_.size(); done_ = 0; next_ = 0; quit_ = false; for (int i = 0; i < threads; i++) th_.emplace_back([this] { run(); });
}
void Bank::wait() { for (auto& t : th_) t.join(); th_.clear(); }
void Bank::stop() { quit_ = true; wait(); for (auto& c : c_) { delete c.load(); c = nullptr; } for (auto& c : t_) { delete c.load(); c = nullptr; } jobs_.clear(); }

} // namespace ig::snd

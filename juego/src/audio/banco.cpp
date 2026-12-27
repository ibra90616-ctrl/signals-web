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
// Murmullo: mucha gente charlando a la vez. Cada uno con su voz (altura de la garganta), su ritmo de silabas, las resonancias de cada vocal y sus pausas; no se entiende nada, como en la calle.
static const Clip* voces() {
    const int n = 1 << 19; Buf o((size_t)n, 0.f); static const float VO[5][3] = {{750, 1250, 2550}, {450, 1850, 2600}, {300, 2250, 2950}, {480, 900, 2500}, {330, 750, 2400}}; Rnd r(4242);
    for (int k = 0; k < 26; k++) {
        const bool ella = r.chance(.5f); const float f0 = ella ? r.range(178, 238) : r.range(92, 138), fk = ella ? r.range(1.10f, 1.2f) : r.range(.94f, 1.04f), rit = r.range(3.9f, 5.6f), lej = r.uni(), am = dbg(-13 * lej), lp = 4600 * std::pow(.32f, lej); Svf f[3], cs; One l1, l2, sr; l1.set(lp); l2.set(lp); sr.set(ella ? 4200.f : 3300.f); double ph = 0; float hz = f0; int i = (int)(r.uni() * (float)n), fin = i + n - (int)(.4f * SRf);
        while (i < fin) {
            const int si = r.irange(4, 15); const float ent = r.range(.95f, 1.12f); for (int s = 0; s < si && i < fin; s++) { // una frase
                const float* v = VO[r.irange(0, 4)]; const float d = r.range(.7f, 1.35f) / rit, a = am * r.range(.55f, 1.f) * (r.chance(.25f) ? 1.35f : 1.f), m = f0 * ent * (1.12f - .22f * (float)s / (float)si) * (r.chance(.25f) ? 1.14f : 1.f) * r.jit(.04f); for (int j = 0; j < 3; j++) f[j].set(v[j] * fk * r.jit(.05f), 5.f + 2.f * (float)j); const int N = (int)(d * SRf); const bool co = r.chance(.55f); cs.set(r.pick({2400.f, 3600.f, 5200.f}), .9f); const float ca = a * r.range(.10f, .32f), cd = r.range(.02f, .07f);
                for (int q = 0; q < N; q++, i++) { const float t = (float)q * DT, e = hump(t, d * .32f, d * 1.02f); hz += (m - hz) * .0016f; ph += hz * DT; if (ph >= 1) ph -= 1; const float g = sr.lp((float)(ph < .62 ? 2 * ph / .62 - 1 : 1 - 5.2 * (ph - .62)) + .10f * r.bi()); float x = a * e * (1.f * f[0].bp(g) + .62f * f[1].bp(g) + .34f * f[2].bp(g)); if (co && t < cd + .03f) x += ca * hump(t, cd * .5f, cd + .03f) * cs.bp(r.bi()); o[(size_t)(i % n)] += l2.lp(l1.lp(x)); }
            }
            i += (int)(r.range(.25f, 1.9f) * SRf);
        }
    }
    cut(o, 170, 0); normRms(o); return Bank::make(o, nullptr, 1, true);
}
void Bank::run() { FlushDenormals fd; for (;;) { int i = next_++; if (i >= (int)jobs_.size() || quit_) return; jobs_[(size_t)i](); done_++; } }
void Bank::start(int threads) {
    std::vector<std::function<void()>> mine; auto fx = [&](int a, int b) { for (int s = a; s < b; s++) for (int v = 0; v < sndInfo(s).var; v++) mine.push_back([this, s, v] { Buf L, R; renderSnd(s, v, L, R); c_[s * VAR + v].store(make(L, R.empty() ? nullptr : &R), std::memory_order_release); }); };
    const int ui = (int)Snd::Cash + 1; fx(0, ui); mine.insert(mine.end(), jobs_.begin(), jobs_.end()); jobs_.clear();      // primero la interfaz y los instrumentos (el menu los necesita ya), despues el resto
    fx(ui, FX_COUNT); for (int k = 0; k < TAB_COUNT; k++) mine.push_back([this, k] { t_[k].store(k == TAB_VOCES ? voces() : jetTable(k), std::memory_order_release); });
    jobs_ = std::move(mine); total_ = (int)jobs_.size(); done_ = 0; next_ = 0; quit_ = false; for (int i = 0; i < threads; i++) th_.emplace_back([this] { run(); });
}
void Bank::wait() { for (auto& t : th_) t.join(); th_.clear(); }
void Bank::stop() { halt(); for (auto& c : c_) { delete c.load(); c = nullptr; } for (auto& c : t_) { delete c.load(); c = nullptr; } jobs_.clear(); }

} // namespace ig::snd

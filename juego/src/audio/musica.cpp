#include "audio/musica.h"

namespace ig::snd {

static const Song* SG = nullptr;
Music::Music() { air_[0].set(2600); air_[1].set(2600); rv_.init(1.25f, 9); rv_.set(t60_, hz_, 130, .5f); }
Music::~Music() { for (auto& a : z_) for (auto& b : a) for (auto& c : b) delete c.load(); }
void Music::init(Bank& b) {
    SG = songs(); for (int i = 0; i < I_SAMPLED; i++) { const InstDef& d = INSTR[i]; for (int z = 0; z < d.nz; z++) for (int v = 0; v < d.var; v++) b.add([this, i, z, v, &d] { Buf L, R; bool lp = false; renderInst(i, z, v, L, R, lp); z_[i][z][v].store(Bank::make(L, R.empty() ? nullptr : &R, 1, lp, (float)(d.z0 + d.dz * z)), std::memory_order_release); }); }
}
bool Music::have(u32 need) const { for (int i = 0; i < I_SAMPLED; i++) if (need >> i & 1) for (int z = 0; z < INSTR[i].nz; z++) for (int v = 0; v < INSTR[i].var; v++) if (!z_[i][z][v].load(std::memory_order_acquire)) return false; return true; }
void Music::play(int t, float fade) { // el tema que sale se apaga en 'fade'; el que entra arranca limpio desde su comienzo un poco antes de que el otro termine
    if (dk_[cur_].run && dk_[cur_].tr == t) return; bool was = dk_[cur_].run; dk_[cur_].dx = -1 / maxv(fade * (float)SR / BLK, 4.f); cur_ ^= 1; for (auto& v : v_) if (v.c && v.deck == cur_) { v.st = 3; v.e *= dk_[cur_].g; } Deck& d = dk_[cur_]; d = Deck(); d.g = 1; if (t <= 0) return;
    d.tr = t; d.run = true; d.x = 1; d.beat = -(was ? minv(fade * (SG[t].once ? .12f : .5f), 3.f) : .05f) * SG[t].bpm / 60;
}
void Music::clear() { for (auto& v : v_) v.c = nullptr; rv_.clear(); for (int i = 0; i < 2; i++) air_[i].z = 0; for (float& x : lg_) x = 1; dg_ = duck_ = 1; t60_ = 2.4f; hz_ = 4500; rv_.set(t60_, hz_, 130, .5f); wr_ = Wander(); }
void Music::trigger(const Ev& e, int k, int delay) {
    const InstDef& D = INSTR[e.in]; const Song& s = SG[dk_[k].tr]; int z = D.nz > 1 ? clampv((int)std::lround((e.m - (float)D.z0) / (float)D.dz), 0, D.nz - 1) : 0; const Clip* c = z_[D.src][z][D.var > 1 ? r_.irange(0, D.var - 1) : 0].load(std::memory_order_acquire); if (!c) return;
    V* f = nullptr; float w = 1e9f; for (auto& v : v_) { if (!v.c) { f = &v; break; } float q = v.out * (v.st >= 2 ? .2f : 1.f) + (v.wait > 0 ? 1.f : 0.f); if (q < w) { w = q; f = &v; } } V& v = *f; v = V(); v.c = c; v.in = e.in; v.deck = k; v.lay = e.lay & 3;
    float a = clampv(e.v * (1 + .06f * s.hum * r_.gauss()), .02f, 1.25f), p = clampv(e.pan + D.spr * (e.m - 62) / 36, -.9f, .9f); v.g = dbg(D.lv + s.gain + e.g + (D.nz > 1 ? .15f * maxv(0.f, 62 - e.m) : 0.f)) * a * std::sqrt(a) * c->g; v.gl = std::sqrt(.5f - .5f * p) * 1.414f; v.gr = std::sqrt(.5f + .5f * p) * 1.414f; v.gs = D.send * s.wet; v.e = D.att > 0 ? 0.f : 1.f; v.st = D.att > 0 ? 0 : 1; v.out = -1;
    float ct = D.nz > 1 && D.src != I_PIANO && D.src != I_EP ? 1.6f * r_.bi() : D.nz == 1 ? 12 * r_.bi() : 0.f; v.inc = (u64)(std::exp2(((D.nz > 1 ? e.m : 60 + (e.m - 60)) - (D.nz > 1 ? c->root : 60.f)) / 12 + ct / 1200) * 4294967296.0); v.fc = D.fc * std::exp2(D.fv * (a - .6f) * 1.6f + D.kt * (D.nz > 1 ? e.m - 60 : 0.f) / 12); v.wait = maxv(0, delay); v.hold = v.wait + maxv(64, (int)(e.d * 60 / s.bpm * SRf)); v.vp = r_.uni();
    if (D.tab) { v.p = (u64)(r_.uni() * (float)c->n) << 32; v.q = v.p + ((u64)(c->n / 2 - 900) << 32); u64 end = (u64)c->n << 32; if (v.p >= end) v.p -= end; if (v.q >= end) v.q -= end; }
}
void Music::voice(V& v) {
    if (v.wait >= BLK) { v.wait -= BLK; v.hold -= BLK; if (v.st == 3) v.c = nullptr; return; } const InstDef& D = INSTR[v.in]; const Clip& c = *v.c; int n0 = v.wait; v.wait = 0; float age = (float)v.age * BDT; v.age++; if ((v.hold -= BLK) <= 0 && v.st < 2) v.st = 2;
    switch (v.st) { case 0: v.e += BDT / D.att; if (v.e >= 1) { v.e = 1; v.st = 1; } break; case 1: if (D.dec > 0) v.e = D.sus + (v.e - D.sus) * std::exp(-BDT / D.dec); break; case 2: v.e *= std::exp(-BDT / D.rel); break; default: v.e *= .80f; break; }
    float g1 = v.g * v.e * dk_[v.deck].g * lg_[v.lay], g0 = v.out < 0 ? (D.att > 0 ? 0.f : g1) : v.out; v.out = g1; if (v.e < 1.5e-3f && v.st >= 2) { v.c = nullptr; return; }
    u64 inc = v.inc; if (D.vd > 0 && age > D.vw) { v.vp += D.vr * BDT; float u = minv((age - D.vw) * 2.5f, 1.f), x = sinr(v.vp); inc = (u64)((double)inc * (1 + x * u * D.vd * 5.776e-4)); g1 *= 1 + .05f * x * u; v.out = g1; }
    float fc = clampv(v.fc * (D.fe > 0 ? std::exp2(D.fe * std::exp(-age / D.fd)) : 1.f), 60.f, 18000.f), a = lpk(fc * 1.4f); bool svf = D.q > 0; if (svf) v.s1.set(fc, D.q);
    const f4 P = set4(v.gl, v.gr, v.gl * v.gs, v.gr * v.gs), dG = P * set1((g1 - g0) / (float)(BLK - n0)), A = set1(a); f4 G = P * set1(g0), z1 = v.z1, z2 = v.z2; const float fk = 1.f / 4294967296.f; u64 p = v.p, q = v.q; const u64 end = (u64)c.n << 32; const int mode = c.ch == 2 ? 3 : D.tab;
    for (int n = n0; n < BLK; n++) {
        f4 x; if (mode == 2) { f4 l = _mm_cvtepi32_ps(_mm_cvtepi16_epi32(_mm_loadl_epi64((const __m128i*)(c.d + (p >> 32) - 1)))) * crw((float)(u32)p * fk), r = _mm_cvtepi32_ps(_mm_cvtepi16_epi32(_mm_loadl_epi64((const __m128i*)(c.d + (q >> 32) - 1)))) * crw((float)(u32)q * fk); x = _mm_hadd_ps(l, r); x = _mm_hadd_ps(x, x); p += inc; q += inc; if (p >= end) p -= end; if (q >= end) q -= end; }
        else { if (p >= end) { if (mode != 1) { v.c = nullptr; return; } p -= end; } if (mode == 3) { float l, r; rd2(c.d + (p >> 32) * 2, crw((float)(u32)p * fk), l, r); x = set4(l, r, l, r); } else { float l = rd1(c.d + (p >> 32), crw((float)(u32)p * fk)); x = set1(svf ? v.s1.lp(l) : l); } p += inc; }
        if (svf) z2 = x; else { z1 = z1 + A * (x - z1); z2 = z2 + A * (z1 - z2); } in_.s[n] = in_.s[n] + z2 * G; G = G + dG;
    }
    v.p = p; v.q = q; v.z1 = z1; v.z2 = z2;
}
void Music::render(float* Lo, float* Ro) {
    for (int n = 0; n < BLK; n++) in_.s[n] = out_.s[n] = _mm_setzero_ps(); static const float LA[4] = {-1, .12f, .42f, .7f}; for (int l = 0; l < 4; l++) { float t = mood_ < 0 ? 1.f : smoothstep(LA[l], LA[l] + .2f, mood_); lg_[l] += (t - lg_[l]) * .012f; }
    float wt = 0, t6 = 0, hz = 0; for (int k = 0; k < 2; k++) {
        Deck& d = dk_[k]; if (!d.run) continue; const Song& s = SG[d.tr]; d.x = clampv(d.x + d.dx, 0.f, 1.f); d.g = sinr(d.x * .25f); if (d.dx < 0 && d.x <= 0) { d.run = false; for (auto& v : v_) if (v.deck == k) v.c = nullptr; continue; } wt += d.g; t6 += d.g * s.t60; hz += d.g * s.hz; if (!d.end) { if (!have(s.need)) continue; d.end = true; }
        double st = s.bpm / 60. * BDT * (1 + .010 * s.hum * wr_.step(r_, .23f)), nb = d.beat + st; const float LAG = 900;     // margen para que la humanizacion pueda adelantar una nota
        while (d.i < s.ev.size() && s.ev[d.i].t < nb) { const Ev& e = s.ev[d.i++]; if (e.rep && (e.rep == 1) == (d.rep & 1)) continue; float sg = e.in >= I_TIMP && e.in < I_SAMPLED ? 110.f : 250.f; trigger(e, k, (int)((e.t - d.beat) / st * BLK + LAG + clampv(sg * s.hum * r_.gauss(), -850.f, 850.f))); }
        d.beat = nb; if (s.once) { if (nb > s.len + s.bpm / 60 * 9) d.run = false; } else if (nb >= s.len) { d.beat -= s.len - s.loop; d.i = 0; while (d.i < s.ev.size() && s.ev[d.i].t < s.loop - 1e-3f) d.i++; d.rep++; }
    }
    active_ = 0; for (auto& v : v_) if (v.c) { voice(v); active_++; }
    if (wt > .01f) { t60_ += (t6 / wt - t60_) * .01f; hz_ += (hz / wt - hz_) * .01f; if (std::fabs(t60_ - rv_.t60()) > .02f * t60_) rv_.set(t60_, hz_, 130, .5f); } rv_.process(in_, out_, 1.f); float g0 = dg_; dg_ += (duck_ - dg_) * (duck_ < dg_ ? .03f : .006f);
    for (int n = 0; n < BLK; n++) { alignas(16) float a[4]; _mm_store_ps(a, in_.s[n] + out_.s[n]); float g = .8f * (g0 + (dg_ - g0) * (float)n / BLK); Lo[n] = 1.25f * sat((a[0] + .42f * air_[0].hp(a[0])) * g); Ro[n] = 1.25f * sat((a[1] + .42f * air_[1].hp(a[1])) * g); }   // brillo suave y saturacion leve en los picos
}

} // namespace ig::snd

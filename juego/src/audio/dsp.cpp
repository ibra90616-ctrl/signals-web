#include "audio/dsp.h"

namespace ig::snd {

// ---------- Reverberacion ----------
void Reverb::init(float sc, u32 seed) {
    static const float L[8] = {1447, 1777, 2089, 2447, 2837, 3257, 3701, 4177}; static const int A[2][4] = {{142, 107, 379, 277}, {149, 113, 367, 293}}; Rnd r(seed);
    m_.assign(SZ, Row{_mm_setzero_ps(), _mm_setzero_ps()}); for (int i = 0; i < 8; i++) { len_[i] = clampv(L[i] * sc * r.jit(.02f), 60.f, (float)SZ - 200); ph_[i] = r.uni(); }
    float q = std::sqrt(clampv(sc, .15f, 2.5f)); for (int c = 0; c < 2; c++) for (int i = 0; i < 4; i++) { Ap& a = ap_[c][i]; a.n = maxv(7, (int)((float)A[c][i] * q)); a.b.assign((size_t)a.n, 0.f); a.i = 0; }
    za_ = zb_ = la_ = lb_ = _mm_setzero_ps(); w_ = 0; dirty_ = true; g_ = 0;
}
void Reverb::clear() { for (auto& x : m_) x.a = x.b = _mm_setzero_ps(); for (auto& c : ap_) for (auto& a : c) std::fill(a.b.begin(), a.b.end(), 0.f); za_ = zb_ = la_ = lb_ = _mm_setzero_ps(); }
static inline f4 had4(f4 v) { // matriz de Hadamard de 4
    f4 a = _mm_shuffle_ps(v, v, _MM_SHUFFLE(2, 2, 0, 0)), b = _mm_shuffle_ps(v, v, _MM_SHUFFLE(3, 3, 1, 1)); f4 t = _mm_addsub_ps(a, b); t = _mm_shuffle_ps(t, t, _MM_SHUFFLE(2, 3, 0, 1));   // v0+v1, v0-v1, v2+v3, v2-v3
    f4 lo = _mm_movelh_ps(t, t), hi = _mm_movehl_ps(t, t); return _mm_add_ps(lo, _mm_xor_ps(hi, _mm_castsi128_ps(_mm_setr_epi32(0, 0, (int)0x80000000, (int)0x80000000))));
}
void Reverb::process(const Bus& in, Bus& out, float gain) {
    if (dirty_) { alignas(16) float g[8]; for (int i = 0; i < 8; i++) g[i] = std::pow(10.f, -3 * len_[i] / (maxv(t60_, .05f) * SRf)) * .35355339f; ga_ = _mm_load_ps(g); gb_ = _mm_load_ps(g + 4); da_ = db_ = set1(lpk(hz_)); hk_ = set1(lpk(lc_)); dirty_ = false; }
    alignas(16) float p0[8], dp[8]; for (int i = 0; i < 8; i++) { float m = mod_ * 9; float a = len_[i] + m * sinr(ph_[i]); ph_[i] += BDT * (.31f + .083f * (float)i); if (ph_[i] >= 1) ph_[i] -= 1; float b = len_[i] + m * sinr(ph_[i]); p0[i] = a; dp[i] = (b - a) / BLK; }
    f4 pa = _mm_load_ps(p0), pb = _mm_load_ps(p0 + 4); const f4 qa = _mm_load_ps(dp), qb = _mm_load_ps(dp + 4); const Row* M = m_.data(); constexpr u32 K = SZ - 1; float g = g_, dg = (gain - g_) / BLK; g_ = gain;
    for (int n = 0; n < BLK; n++) {
        alignas(16) float s[4]; _mm_store_ps(s, in.s[n]); float l = s[2], r = s[3]; for (int i = 0; i < 4; i++) { float c = i < 2 ? .7f : .6f; l = ap_[0][i].tick(l, c); r = ap_[1][i].tick(r, c); }
        __m128i ia = _mm_cvttps_epi32(pa), ib = _mm_cvttps_epi32(pb); f4 fa = pa - _mm_cvtepi32_ps(ia), fb = pb - _mm_cvtepi32_ps(ib); pa = pa + qa; pb = pb + qb; alignas(16) i32 I[8]; _mm_store_si128((__m128i*)I, ia); _mm_store_si128((__m128i*)(I + 4), ib);
        alignas(16) float x0[8], x1[8]; for (int i = 0; i < 8; i++) { u32 k = w_ - (u32)I[i]; x0[i] = ((const float*)&M[k & K])[i]; x1[i] = ((const float*)&M[(k - 1) & K])[i]; }
        f4 a0 = _mm_load_ps(x0), b0 = _mm_load_ps(x0 + 4); f4 a = a0 + (_mm_load_ps(x1) - a0) * fa, b = b0 + (_mm_load_ps(x1 + 4) - b0) * fb;
        za_ = za_ + da_ * (a - za_); zb_ = zb_ + db_ * (b - zb_); la_ = la_ + hk_ * (za_ - la_); lb_ = lb_ + hk_ * (zb_ - lb_); a = (za_ - la_) * ga_; b = (zb_ - lb_) * gb_;
        f4 o = a + b; o = _mm_add_ps(o, _mm_movehl_ps(o, o)); out.s[n] = _mm_add_ps(out.s[n], _mm_movelh_ps(o, _mm_setzero_ps()) * set1(g)); g += dg;   // pares a la izquierda, impares a la derecha
        f4 ha = had4(a), hb = had4(b); m_[w_ & K].a = ha + hb + set4(l, r, -l, r) * set1(.5f); m_[w_ & K].b = ha - hb + set4(r, l, r, -l) * set1(.5f); w_++;
    }
}

// ---------- Limitador ----------
void Limiter::reset() { std::fill(&d_[0][0], &d_[0][0] + LA * 4, 0.f); di_ = 0; env_ = 1; std::fill(box_, box_ + LA, 1.f); bi_ = 0; sum_ = LA; qh_ = qn_ = t_ = 0; gmin_ = 1; rel = 1 - std::exp(-1.f / (.09f * SRf)); }
void Limiter::process(float* st, int n) {
    if (rel == 0) reset(); gmin_ = 1;
    for (int i = 0; i < n; i++, t_++) {
        float l = st[i * 2], r = st[i * 2 + 1], p = maxv(std::fabs(l), std::fabs(r)), g = p > ceil ? ceil / p : 1.f;
        while (qn_ && q_[(qh_ + qn_ - 1) % (LA + 1)] >= g) qn_--; q_[(qh_ + qn_) % (LA + 1)] = g; qt_[(qh_ + qn_) % (LA + 1)] = t_; qn_++; if (t_ - qt_[qh_] >= LA) { qh_ = (qh_ + 1) % (LA + 1); qn_--; }   // minimo movil
        float m = q_[qh_]; env_ = m < env_ ? m : minv(m, env_ + (1 - env_) * rel); sum_ += env_ - box_[bi_]; box_[bi_] = env_; if (++bi_ >= LA) bi_ = 0; float G = (float)(sum_ / LA); gmin_ = minv(gmin_, G);
        st[i * 2] = d_[0][di_] * G; st[i * 2 + 1] = d_[1][di_] * G; d_[0][di_] = l; d_[1][di_] = r; if (++di_ >= LA * 2 - 2) di_ = 0;
    }
    if (t_ > (1 << 30)) { int b = t_ - LA * 2; for (int& q : qt_) q -= b; t_ -= b; }
    double s = 0; for (float x : box_) s += x; sum_ = s;       // evita que se acumule el error de redondeo
}

// ---------- Sonoridad ----------
Loudness::Loudness() { for (int c = 0; c < 2; c++) { a[c].norm(1.53512485958697, -2.69169618940638, 1.19839281085285, 1, -1.69065929318241, .73248077421585); b[c].norm(1, -2, 1, 1, -1.99004745483398, .99007225036621); } }
void Loudness::add(const float* st, int fr) { for (int i = 0; i < fr; i++) { for (int c = 0; c < 2; c++) { float y = b[c](a[c](st[i * 2 + c])); acc += (double)y * y; } if (++n >= SR / 10) { pw.push_back((float)(acc / n)); acc = 0; n = 0; } } }
static float lufs(double p) { return (float)(-.691 + 10 * std::log10(p + 1e-12)); }
float Loudness::integrated() const {
    std::vector<double> z; for (size_t i = 3; i < pw.size(); i++) z.push_back((pw[i] + pw[i - 1] + pw[i - 2] + pw[i - 3]) / 4.); if (z.empty()) { double s = 0; for (float x : pw) s += x; return lufs(pw.empty() ? 0 : s / (double)pw.size()); }
    double s = 0; int k = 0; for (double x : z) if (lufs(x) > -70) { s += x; k++; } if (!k) return -99; float th = lufs(s / k) - 10; s = 0; k = 0; for (double x : z) if (lufs(x) > maxv(th, -70.f)) { s += x; k++; } return k ? lufs(s / k) : -99;
}
float Loudness::maxShort(int B) const { double m = 0; for (size_t i = 0; i < pw.size(); i++) { double s = 0; int k = 0; for (int j = 0; j < B && (int)i - j >= 0; j++) { s += pw[i - (size_t)j]; k++; } if (k == minv(B, (int)pw.size())) m = maxv(m, s / k); } return lufs(m); }

} // namespace ig::snd

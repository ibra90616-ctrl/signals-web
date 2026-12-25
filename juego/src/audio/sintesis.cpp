#include "audio/sintesis.h"

namespace ig::snd {

void fft(std::vector<cf>& a, bool inv) {
    size_t n = a.size(); for (size_t i = 1, j = 0; i < n; i++) { size_t b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) std::swap(a[i], a[j]); }
    std::vector<cf> w(n / 2); for (size_t i = 0; i < n / 2; i++) { double t = (inv ? TAU : -TAU) * (double)i / (double)n; w[i] = cf((float)std::cos(t), (float)std::sin(t)); }
    for (size_t len = 2; len <= n; len <<= 1) { size_t h = len / 2, st = n / len; for (size_t i = 0; i < n; i += len) for (size_t k = 0; k < h; k++) { cf u = a[i + k], &q = a[i + k + h], &t = w[k * st]; float re = q.real() * t.real() - q.imag() * t.imag(), im = q.real() * t.imag() + q.imag() * t.real(); a[i + k] = cf(u.real() + re, u.imag() + im); q = cf(u.real() - re, u.imag() - im); } }
}
void norm(Buf& b, float p) { float m = 1e-9f; for (float x : b) m = maxv(m, std::fabs(x)); gain(b, p / m); }
void normRms(Buf& b, float r) { double s = 1e-12; for (float x : b) s += (double)x * x; gain(b, r / (float)std::sqrt(s / (double)maxv<size_t>(b.size(), 1))); }
void gain(Buf& b, float g) { for (float& x : b) x *= g; }

// Senal real de n muestras a partir de la mitad positiva de su espectro, con una sola transformada de n/2.
static Buf synth(const std::vector<cf>& S, int n) {
    size_t h = (size_t)n / 2; std::vector<cf> z(h); for (size_t k = 0; k < h; k++) { cf a = k ? S[k] : cf(0, 0), b = k ? std::conj(S[h - k]) : cf(0, 0), s = a + b, d = a - b; float p = (float)k / (float)n, c = sinr(p + .25f), q = sinr(p); cf e(d.real() * c - d.imag() * q, d.real() * q + d.imag() * c); z[k] = cf(s.real() - e.imag(), s.imag() + e.real()); }
    fft(z, true); Buf b((size_t)n); for (size_t i = 0; i < h; i++) { b[i * 2] = z[i].real(); b[i * 2 + 1] = z[i].imag(); } return b;
}
Buf spectral(int n, u32 seed, const std::function<float(float)>& amp) {
    Rnd r(seed); std::vector<cf> s((size_t)n / 2); for (int i = 1; i < n / 2; i++) { float a = amp((float)i * SRf / (float)n), g = std::sqrt(-2 * std::log(1 - r.uni() * .999999f)), p = r.uni(); s[(size_t)i] = cf(a * g * sinr(p + .25f), a * g * sinr(p)); }
    Buf b = synth(s, n); normRms(b); return b;
}
void slowAM(Buf& u, float hz, float db, u32 seed) { // suma de senos de periodo entero: se repite sin costura
    Rnd r(seed); int n = (int)u.size(); float base = SRf / (float)n; int K = 24; std::vector<float> f, p; for (int i = 0; i < K; i++) { float k = std::round(hz * std::sqrt(-std::log(1 - r.uni() * .99f)) * .8f / base); f.push_back(maxv(1.f, k) / (float)n); p.push_back(r.uni()); }
    float g = db * .1151f * std::sqrt(2.f / (float)K), v = 1, d = 0; for (int i = 0; i < n; i++) { if (i % 32 == 0) { float s = 0; for (int k = 0; k < K; k++) s += sinr((float)std::fmod((double)f[(size_t)k] * (i + 32), 1.) + p[(size_t)k]); float t = std::exp(g * s); if (!i) v = t; d = (t - v) / 32; } v += d; u[(size_t)i] *= v; }
}
void steepen(Buf& u, float T, bool per) {
    if (T < .5f) return; size_t n = u.size(); float mx = 0; for (float x : u) mx = maxv(mx, std::fabs(x)); size_t m = minv(n, (size_t)(T * mx * 1.2f) + 16); std::vector<double> F(n + 2 * m); auto at = [&](i64 i) -> float { // tiempo al reves: asi la compresion queda adelante
        i64 k = (i64)n - 1 - i; if (k < 0) return per ? u[(size_t)(k + (i64)n)] : 0.f; if (k >= (i64)n) return per ? u[(size_t)(k - (i64)n)] : 0.f; return u[(size_t)k]; };
    double s = 0; float pv = at(-(i64)m); size_t N = F.size(); for (size_t i = 0; i < N; i++) { float c = at((i64)i - (i64)m); s += .5 * (c + pv); F[i] = s; pv = c; }
    // envolvente inferior de parabolas F(y) + (x - y)^2 / 2T (formula de Hopf-Lax): costo lineal
    std::vector<int> v(N); std::vector<double> z(N + 1); int k = 0; double a = 1. / (2 * T); v[0] = 0; z[0] = -1e18; z[1] = 1e18;
    for (int q = 1; q < (int)N; q++) { double x; for (;;) { int p = v[(size_t)k]; x = ((F[(size_t)q] + a * q * q) - (F[(size_t)p] + a * (double)p * p)) / (2 * a * (q - p)); if (k > 0 && x <= z[(size_t)k]) k--; else break; } if (x <= z[(size_t)k]) { v[0] = q; k = 0; z[0] = -1e18; z[1] = 1e18; continue; } k++; v[(size_t)k] = q; z[(size_t)k] = x; z[(size_t)k + 1] = 1e18; }
    int j = 0; Buf o(n); for (size_t x = 0; x < N; x++) { while (z[(size_t)j + 1] < (double)x) j++; if (x < m || x >= n + m) continue; double y = v[(size_t)j]; float u0 = at((i64)y - (i64)m), du = at((i64)y + 1 - (i64)m) - u0, den = 1 + T * du; double val = ((double)x - y) / T; if (den > .25f) { double yy = y - (y + T * u0 - (double)x) / den; if (std::fabs(yy - y) <= 1.5) val = ((double)x - yy) / T; } o[n - 1 - (x - m)] = (float)val; }
    float p1 = per ? o[n - 1] : 0, p2 = per ? o[n - 2] : 0; for (size_t i = 0; i < n; i++) { float c = o[i], nx = i + 1 < n ? o[i + 1] : per ? o[0] : 0; u[i] = .18f * p2 + .24f * p1 + .34f * c + .24f * nx; p2 = p1; p1 = c; }   // espesor del frente ~ 0,07 ms
}
Buf padTable(int n, float f0, u32 seed, int harm, float bw, float bws, const std::function<float(int, float)>& amp, const std::function<float(float)>& air, float core) {
    std::vector<float> A((size_t)n / 2, 0.f); float df = SRf / (float)n;
    for (int h = 1; h <= harm; h++) { float f = f0 * (float)h; if (f > 18000) break; float a = amp(h, f); if (a <= 1e-6f) continue; float w = maxv((std::exp2(bw / 1200.f) - 1) * f0 * std::pow((float)h, bws), df * .8f), c = f / df, s = w / df; int i0 = maxv(1, (int)(c - 4 * s)), i1 = minv(n / 2 - 1, (int)(c + 4 * s) + 1); float k = a * std::sqrt((1 - core) / s); for (int i = i0; i <= i1; i++) { float x = ((float)i - c) / s; A[(size_t)i] += k * std::exp(-x * x); } size_t ic = (size_t)minv(n / 2 - 1, (int)std::lround(c)); A[ic] = std::sqrt(A[ic] * A[ic] + 1.2533f * core * a * a); }
    if (air) for (int i = 1; i < n / 2; i++) A[(size_t)i] += air((float)i * df) * std::sqrt(df);
    Rnd r(seed); std::vector<cf> s((size_t)n / 2); for (int i = 1; i < n / 2; i++) { float p = r.uni(); s[(size_t)i] = cf(A[(size_t)i] * sinr(p + .25f), A[(size_t)i] * sinr(p)); } Buf b = synth(s, n); normRms(b); return b;
}

void modal(Buf& o, float t0, const std::vector<Mode>& M, float amp, float contact) {
    int i0 = (int)(t0 * SRf); if (i0 < 0) i0 = 0; if (i0 >= (int)o.size()) return; size_t n = M.size();
    for (size_t b = 0; b < n; b += 4) {
        alignas(16) float c[4]{}, s[4]{}, x[4]{}, y[4]{}; float tm = 0; for (size_t j = 0; j < 4 && b + j < n; j++) { const Mode& m = M[b + j]; if (m.f >= SRf * .46f || m.f < 5) continue; float d = std::exp(-6.9078f / (maxv(m.t60, .001f) * SRf)); double w = TAU * m.f / SR; c[j] = (float)(d * std::cos(w)); s[j] = (float)(d * std::sin(w)); float a = m.a * amp; if (contact > 0) { float u = m.f * contact; a /= 1 + u * u * 1.6f; } x[j] = a * std::cos(TAU * m.ph - PIf / 2); y[j] = a * std::sin(TAU * m.ph - PIf / 2); if (std::fabs(a) > 1e-7f) tm = maxv(tm, m.t60 * minv(1.6f, 1 + std::log10(maxv(std::fabs(a), 1e-6f)) / 3 + .4f)); }
        int N = minv((int)o.size() - i0, (int)(tm * SRf) + 64); f4 C = _mm_load_ps(c), S = _mm_load_ps(s), X = _mm_load_ps(x), Y = _mm_load_ps(y); float* p = o.data() + i0; for (int i = 0; i < N; i++) { p[i] += hsum(X); f4 q = C * X - S * Y; Y = S * X + C * Y; X = q; }   // rotacion compleja: afinacion exacta aun en graves
    }
}
std::vector<Mode> plate(Rnd& r, float f0, int n, float st, float loss, float tilt) { std::vector<Mode> m; float f = f0; for (int i = 0; i < n; i++) { m.push_back({f, clampv(2.2f / (loss * f) * r.jit(.35f), .004f, 6.f), std::pow(f / f0, tilt) * r.range(.35f, 1.f) * (r.chance(.5f) ? 1.f : -1.f), 0}); f += f0 * st * r.range(.45f, 1.55f); } return m; }
std::vector<Mode> bar(Rnd& r, float f0, int n, float loss, float tilt) { std::vector<Mode> m; for (int i = 0; i < n; i++) { float k = i == 0 ? 1.f : sqr((2 * i + 3) / 3.011f), f = f0 * (float)k * r.jit(.012f); for (int j = 0; j < 2; j++) m.push_back({f * (1 + (float)j * r.range(.002f, .011f)), clampv(2.2f / (loss * f) * r.jit(.25f), .004f, 6.f), std::pow(f / f0, tilt) * r.range(.4f, 1.f) * (j ? .55f : 1.f), 0}); } return m; }
void blast(Buf& o, float t0, float amp, float tp, float b, float rise) { int i0 = (int)(t0 * SRf), n = (int)(tp * 9 * SRf); for (int i = 0; i < n && (size_t)(i0 + i) < o.size(); i++) { float t = (float)i * DT, x = t / tp; o[(size_t)(i0 + i)] += amp * (1 - x) * std::exp(-b * x) * (1 - std::exp(-t / rise)); } }
void add(Buf& o, const Buf& x, float t0, float g) { size_t k = (size_t)maxv(0.f, t0 * SRf); for (size_t i = 0; i < x.size() && i + k < o.size(); i++) o[i + k] += x[i] * g; }
void drive(Buf& b, float g) { for (float& x : b) x = sat(x * g); }
void cut(Buf& b, float lo, float hi, int ord) { for (int k = 0; k < ord; k++) { if (lo > 0) { Biquad q; q.hpf(lo, .7071f); for (float& x : b) x = q(x); } if (hi > 0) { Biquad q; q.lpf(minv(hi, 21000.f), .7071f); for (float& x : b) x = q(x); } } }
void eq(Buf& b, float hz, float q, float d) { Biquad f; f.peak(hz, q, d); for (float& x : b) x = f(x); }
void shelf(Buf& b, float hz, float d, bool hi) { Biquad f; f.shelf(hz, d, hi); for (float& x : b) x = f(x); }
void tail(Buf& o, float t60, float hz, float g, u32 seed, float pre, float build) { // convolucion con ruido que decae y se oscurece; a un cuarto o media velocidad porque la cola no tiene agudos
    const int D = hz < 2800 ? 4 : 2; const float sr = SRf / (float)D; size_t no = o.size(), n = (no + (size_t)D - 1) / (size_t)D, ir = minv(n, (size_t)(t60 * 1.1f * sr)), N = 1; while (N < n + ir) N <<= 1; std::vector<cf> z(N); { Buf x = o; cut(x, 0, sr * .4f, 2); for (size_t i = 0; i < n; i++) z[i] = cf(x[i * (size_t)D], 0); }
    Rnd r(seed); float y = 0; double e = 1e-9; size_t p = (size_t)(pre * sr); auto lk = [&](float f) { return 1 - std::exp(-TAU * minv(f, sr * .45f) / sr); }; for (size_t i = p; i < ir; i++) { float t = (float)(i - p) / sr, k = lk(maxv(80.f, hz * std::exp(-t / (t60 * .33f)) + hz * .06f)); y += k * (r.bi() - y); float x = y / std::sqrt(k) * std::exp(-6.9f * t / t60) * (1 - std::exp(-t / build)); z[i] = cf(z[i].real(), x); e += x * x; }
    fft(z, false); std::vector<cf> Y(N); for (size_t k = 0; k <= N / 2; k++) { size_t j = (N - k) & (N - 1); cf a = z[k], b = std::conj(z[j]), X = (a + b) * .5f, d = (a - b) * .5f, H(d.imag(), -d.real()); cf q(X.real() * H.real() - X.imag() * H.imag(), X.real() * H.imag() + X.imag() * H.real()); Y[k] = q; Y[j] = std::conj(q); }   // dos senales reales en una transformada
    fft(Y, true); float s = g * std::sqrt((float)D) / ((float)std::sqrt(e) * (float)N); Buf w(no); for (size_t i = 0; i < no; i++) { size_t k = i / (size_t)D; float f = (float)(i % (size_t)D) / (float)D, a = Y[k].real(), b = k + 1 < N ? Y[k + 1].real() : 0.f; w[i] = (a + (b - a) * f) * s; } cut(w, 0, sr * .42f, 2); for (size_t i = 0; i < no; i++) o[i] += w[i];
}
void echoes(Buf& o, int n, float t0, float t1, float g, float h0, float h1, u32 seed) { Rnd r(seed); Buf s = o; for (int k = 0; k < n; k++) { float u = ((float)k + r.uni()) / (float)n, t = t0 * std::pow(t1 / t0, u), a = g * std::pow(t0 / t, .9f) * r.range(.4f, 1.f), c = lpk(h0 * std::pow(h1 / h0, u)); float z = 0, z2 = 0; size_t d = (size_t)(t * SRf); for (size_t i = 0; i + d < o.size(); i++) { z += c * (s[i] - z); z2 += c * (z - z2); o[i + d] += z2 * a; } } }
void fade(Buf& b, float in, float out) { size_t n = b.size(), a = (size_t)(in * SRf), c = (size_t)(out * SRf); for (size_t i = 0; i < a && i < n; i++) b[i] *= (float)i / (float)a; for (size_t i = 0; i < c && i < n; i++) { float u = (float)i / (float)c; b[n - 1 - i] *= u * u * (3 - 2 * u); } }

} // namespace ig::snd

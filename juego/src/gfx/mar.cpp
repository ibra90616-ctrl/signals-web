#include "gfx/mar.h"
#include "sim/terrain.h"
#include "sim/body.h"
#include <complex>
namespace ig {
using cf = std::complex<float>;
static void fft1(cf* a, int n, int paso, std::vector<cf>& w) { // inversa, sin dividir; radio 2 en el lugar
    for (int i = 1, j = 0; i < n; i++) { int b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) std::swap(a[(size_t)i * (size_t)paso], a[(size_t)j * (size_t)paso]); }
    for (int l = 2; l <= n; l <<= 1) for (int i = 0; i < n; i += l) for (int k = 0; k < l / 2; k++) { cf &x = a[(size_t)(i + k) * (size_t)paso], &y = a[(size_t)(i + k + l / 2) * (size_t)paso], z = y * w[(size_t)(k * (n / l))]; y = x - z; x += z; }
}
void SeaView::mosaico() {
    const int N = 256, C = 3; t_.createArray(N, N, C, GL_RGBA8_SNORM, 7); std::vector<i8> px((size_t)N * N * 4 * C); std::vector<cf> w((size_t)N / 2); for (int i = 0; i < N / 2; i++) w[(size_t)i] = std::polar(1.f, (float)(TAU * i / N));
    Jobs::get().parallelFor(C, 1, [&](int c0, int c1) { for (int c = c0; c < c1; c++) {
        Rng r((u64)(77 + c * 13)); const size_t T = (size_t)N * N; std::vector<cf> F[3]; for (auto& f : F) f.assign(T, cf(0)); // altura; corrimiento en x, en y
        for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { const double kx = i < N / 2 ? i : i - N, ky = j < N / 2 ? j : j - N, K = std::sqrt(kx * kx + ky * ky); const double g1 = r.gauss(), g2 = r.gauss(); if (K < 5 || K > 27) continue; // una octava, con los bordes suaves: sumadas a doble escala dan un espectro parejo
            const double o = std::log2(K / 11.3), v = smoothstep(1.0, 0.0, std::fabs(o)), ct = kx / K, D = ct > 0 ? .10 + .90 * ct * ct * ct : .04, a = std::sqrt(v * D) / (K * K); const cf h((float)(g1 * a), (float)(g2 * a)); const size_t q = (size_t)j * N + (size_t)i; F[0][q] = h; F[1][q] = h * cf(0, (float)(-kx / K)); F[2][q] = h * cf(0, (float)(-ky / K)); }
        for (auto& f : F) { for (int j = 0; j < N; j++) fft1(&f[(size_t)j * N], N, 1, w); for (int i = 0; i < N; i++) fft1(&f[(size_t)i], N, N, w); }
        auto lee = [&](const std::vector<cf>& f, float x, float y) { const float fx = std::floor(x), fy = std::floor(y); const int i = (int)fx & (N - 1), j = (int)fy & (N - 1), i1 = (i + 1) & (N - 1), j1 = (j + 1) & (N - 1); const float a = x - fx, b = y - fy; return (f[(size_t)j * N + i].real() * (1 - a) + f[(size_t)j * N + i1].real() * a) * (1 - b) + (f[(size_t)j1 * N + i].real() * (1 - a) + f[(size_t)j1 * N + i1].real() * a) * b; };
        double s2 = 0; for (size_t q = 0; q < T; q++) { const size_t j = q / N, i = q % N; const float a = F[0][j * N + ((i + 1) & (N - 1))].real() - F[0][j * N + ((i + N - 1) & (N - 1))].real(), b = F[0][((j + 1) & (N - 1)) * N + i].real() - F[0][((j + N - 1) & (N - 1)) * N + i].real(); s2 += a * a + b * b; } const float ch = .30f / (float)std::sqrt(s2 / (double)T / 4); // crestas afiladas y valles chatos: las particulas se corren hacia la cresta, como en una ola empinada
        std::vector<float> H(T); for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { float x = (float)i, y = (float)j; for (int k = 0; k < 7; k++) { const float dx = lee(F[1], x, y), dy = lee(F[2], x, y); x = (float)i - ch * dx; y = (float)j - ch * dy; } H[(size_t)j * N + i] = lee(F[0], x, y); }
        std::vector<float> G(T * 3); double sg = 0, sh = 0, mh = 0; for (size_t q = 0; q < T; q++) { const size_t j = q / N, i = q % N; G[q * 3] = (H[j * N + ((i + 1) & (N - 1))] - H[j * N + ((i + N - 1) & (N - 1))]) * .5f; G[q * 3 + 1] = (H[((j + 1) & (N - 1)) * N + i] - H[((j + N - 1) & (N - 1)) * N + i]) * .5f; sg += (double)G[q * 3] * G[q * 3] + (double)G[q * 3 + 1] * G[q * 3 + 1]; mh += H[q]; } mh /= (double)T; for (size_t q = 0; q < T; q++) sh += ((double)H[q] - mh) * ((double)H[q] - mh);
        const float kg = 1 / (float)std::sqrt(sg / (double)T), kh = 1 / (float)std::sqrt(sh / (double)T); auto b8 = [](float v) { return (i8)std::lround(clampv(v / 4, -1.f, 1.f) * 127); };
        for (size_t q = 0; q < T; q++) { const size_t j = q / N, i = q % N; const float hh = (H[q] - (float)mh) * kh, cu = 4 * H[q] - H[j * N + ((i + 1) & (N - 1))] - H[j * N + ((i + N - 1) & (N - 1))] - H[((j + 1) & (N - 1)) * N + i] - H[((j + N - 1) & (N - 1)) * N + i]; i8* o = &px[(T * (size_t)c + q) * 4]; o[0] = b8(G[q * 3] * kg); o[1] = b8(G[q * 3 + 1] * kg); o[2] = b8(hh); o[3] = b8(cu * kg * 1.2f); }
    } });
    glTextureSubImage3D(t_.id, 0, 0, 0, 0, N, N, C, GL_RGBA, GL_BYTE, px.data()); glGenerateTextureMipmap(t_.id); t_.wrap(GL_REPEAT); t_.filter(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); t_.aniso(gSoftGL ? 2.f : 8.f); lista_ = true;
}
// Las coordenadas del suelo (vM) dan la vuelta a los 1024 m: para que no se vea la junta, cada octava usa una matriz de numeros enteros (gira y achica el mosaico y sigue siendo periodica) y las ondas largas, numeros de onda enteros.
void SeaView::update(double dt, const vec3& wind, const vec3& ex, const vec3& ey, bool cut) {
    if (!lista_) { mosaico(); cut = true; } const double wx = dot(wind, ex), wy = dot(wind, ey), V = std::sqrt(wx * wx + wy * wy), az = V > .3 ? std::atan2(wy, wx) : az_; reloj_ = std::fmod(reloj_ + clampv(dt, 0., .1), 36000.);
    if (cut) { U_ = (float)V; az_ = az; giro_ = 0; } else { U_ += ((float)V - U_) * (float)(1 - std::exp(-dt / 25)); const double d = std::remainder(az - az_, TAU); giro_ = std::fabs(d) > .6 ? giro_ + dt : 0; if (giro_ > 40) { az_ = az; giro_ = 0; } } // el mar tarda en enterarse de que cambio el viento
    const double U = clampv((double)U_, .4, 26.), mss = .003 + .00512 * U, lp = clampv(TAU * U * U / (.77 * 9.81) * 1.25, .6, 400.), g = 9.81; double tot = 0; // lp: la ola mas larga que levanta este viento
    auto peso = [&](double l) { return 1 / (1 + std::pow(l / lp, 3.)); }; for (int j = 0; j < NB; j++) tot += peso(22.6 * std::exp2(-j)); for (int j = -3; j < 0; j++) tot += peso(22.6 * std::exp2(-j)); const double por = mss * .86 / maxv(tot + 1.6, 3.); // lo que falta hasta el total son las olitas de menos de 6 cm
    static const float A[2][NB] = {{.16f, -.30f, .24f, -.12f, .38f, -.36f, .10f, .33f, -.22f}, {-.42f, .34f, -.46f, .52f, -.24f, .20f, -.55f, -.28f, .44f}}; // cuanto se aparta cada una del viento
    for (int j = 0; j < NB; j++) { const double M = std::exp2(j + 2), l = 1024 / M / 11.3, K = TAU / l, c = std::sqrt(g / K + 7.4e-5 * K); b_[j] = vec4((float)l, (float)(por * peso(l)), 0, 0);
        for (int q = 0; q < 2; q++) { const double an = az_ + A[q][j], e = q ? .87 : 1.09; int a = (int)std::lround(M * e * std::cos(an)), b = (int)std::lround(M * e * std::sin(an)); if (!a && !b) a = 1; const double R = std::sqrt((double)(a * a + b * b)); m_[j * 2 + q] = vec4((float)a, (float)b, (float)-std::fmod(c * (q ? .93 : 1.06) * reloj_ * R / 1024, 1.0), (float)std::fmod(.37 * j + .61 * q, 1.0)); } }
    for (int i = 0; i < NL; i++) { const double l = 34 * std::pow(1.21, i), an = az_ + (i % 2 ? -1 : 1) * (.08 + .055 * i) + .05; int m = (int)std::lround(1024 / l * std::cos(an)), n = (int)std::lround(1024 / l * std::sin(an)); if (!m && !n) m = 6; const double K = TAU / 1024 * std::sqrt((double)(m * m + n * n)), s = por * peso(TAU / K) * .42 + .00006; /* siempre queda algo de mar de fondo */ l_[i] = vec4((float)(TAU / 1024 * m), (float)(TAU / 1024 * n), (float)std::fmod(-std::sqrt(g * K) * reloj_ + 2.4 * i, TAU), (float)std::sqrt(2 * s)); }
    rest_ = (float)(mss * .14); double v = 0; for (int i = 0; i < NL; i++) v += sqr(.65 * l_[i].w / std::hypot(l_[i].x, l_[i].y)); for (int j = 0; j < 3; j++) v += b_[j].y * sqr(b_[j].x * 1.07 / TAU); alto_ = (float)clampv(4 * std::sqrt(v) * .62, .35, 2.6); // altura significativa mar adentro, y lo que de eso llega a la playa
}
void SeaView::zona(const dvec3& d, bool cut) { // a 3 y a 8 km ya no se ve el fondo ni la espuma: ese es el color propio del agua. Lo rojizo es barro
    const double R = body(EARTH).radius; if (length(d - donde_) * R > 700) { donde_ = d; const dmat3 E = enuBasis(d); vec3 s(0); float n = 0; for (int k = 0; k < 32; k++) { const double a = TAU * (k + .5 * (k & 1)) / 16, r = k < 16 ? 3000 : 8000; const dvec3 q = normalize(d * R + E.c[0] * (r * std::cos(a)) + E.c[1] * (r * std::sin(a))); if (Terrain::get().aguaMapa(q) < .7) continue; vec3 c; Terrain::get().color(EARTH, q, c, true); s += c; n++; }
        if (n > 0) { s = s * (1 / n); meta_ = vec4(s, clampv((s.x / maxv(s.z, .004f) - .26f) / .80f, 0.f, 1.f)); } }
    if (cut) col_ = meta_; else col_ = col_ + (meta_ - col_) * .02f;
}
void SeaView::bind(Shader& s) { if (!lista_) return; s.set("uMarC", col_); t_.bind(36); s.set("uOlaM", m_, NB * 2); s.set("uOlaB", b_, NB); s.set("uOlaL", l_, NL); s.set("uOlaR", vec4(rest_, U_, alto_, 0)); }
double SeaView::fase(const dvec3& dir, double t) {
    double s, q; const dvec3 d = normalize(dir); Terrain::face(d, s, q); const double arc = body(EARTH).radius * PI / 4; auto des = [&](double x) { return (float)std::fmod((std::atan(x) * 4 / PI + 1) * arc, 1024.); }; const vec2 m(des(s), des(q));
    auto fr = [](float x) { return x - std::floor(x); }; auto h2 = [&](vec2 p) { vec3 v(fr(p.x * .1031f), fr(p.y * .1031f), fr(p.x * .1031f)); const float k = dot(v, vec3(v.y + 33.33f, v.z + 33.33f, v.x + 33.33f)); v = v + vec3(k, k, k); return fr((v.x + v.y) * v.z); }; auto rq = [&](vec2 p, float per) { const vec2 i(std::floor(p.x), std::floor(p.y)); vec2 f(p.x - i.x, p.y - i.y); auto mo = [per](float x) { return x - per * std::floor(x / per); }; const vec2 a(mo(i.x), mo(i.y)), b(mo(i.x + 1), mo(i.y + 1)); f = vec2(f.x * f.x * (3 - 2 * f.x), f.y * f.y * (3 - 2 * f.y)); return lerp(lerp(h2(a), h2(vec2(b.x, a.y)), f.x), lerp(h2(vec2(a.x, b.y)), h2(b), f.x), f.y); };
    return std::fmod(std::fmod(t, 86400.), 7200.) / 8 + ((rq(m * (1 / 256.f) + vec2(3, 3), 4) - .5) * 4.2 + (rq(m * (1 / 64.f), 16) - .5) * 1.9 + (rq(m * (1 / 16.f) + vec2(5, 5), 64) - .5) * .7) * .1591549;
}
} // namespace ig

#include "sim/venusluz.h"
#include "sim/body.h"

namespace ig {
static double ss(double a, double b, double x) { return smoothstep(a, b, x); }
vec3 VenusLight::gas(double h) { double n = airDensity(VENUS, h * 1000) / .04344 * 6.022e23 * 1e3; return {(float)(8.07e-31 * n), (float)(1.303e-30 * n), (float)(2.44e-30 * n)}; } // Rayleigh del CO2: 2.45 veces la seccion del aire. En las longitudes centrales de los primarios (620, 550 y 470 nm)
double VenusLight::cloud(double z) { // dispersion de las gotas por km: capa alta (bruma que se afina sobre los 70 km), media, baja y bruma inferior; profundidad optica total ~25
    double a = (z < 66 ? .30 * std::exp(4 / 3.8) * (1 + .03 * (66 - z)) : .30 * std::exp(-(z - 70) / 3.8)) * ss(56, 58, z), m = 1.05 * ss(50, 51, z) * (1 - ss(56.2, 57.8, z)), b = 2.5 * ss(47.4, 48.6, z) * (1 - ss(50, 51, z)), i = .035 * ss(31, 47, z) * (1 - ss(47, 48.5, z)) + .002 * (1 - ss(30, 34, z)); return a + m + b + i;
}
vec3 VenusLight::absorb(double z) { // absorbente azul de la capa alta y vapores de azufre cerca del suelo
    double n = cloud(z), w = ss(56, 62, z) * (1 - ss(72, 80, z)), g = std::exp(-maxv(z - 3, 0.) / 13); return {(float)(n * (.0003 + w * .0014)), (float)(n * (.0009 + w * .0028) + g * .0018), (float)(n * (.0030 + w * .0110) + g * .0060)};
}
static double muOf(int i) { double x = (i + .5) / VenusLight::NM; return VenusLight::MU0 + (1 - VenusLight::MU0) * x * x; }
bool VenusLight::build(double ground) {
    ground = clampv(ground, -3.5, 12.); if (std::fabs(ground - hg) < .15 && !tab.empty()) return false; hg = ground; tab.assign((size_t)NM * NZ * BANDS, {});
    const int N = 260, ND = 256; const double dz = (TOP - hg) / N, R = body(VENUS).radius / 1000, f = G * G, gp = G / (1 + G);
    struct C { dvec3 r, a; double c; }; std::vector<C> m(N); for (int i = 0; i < N; i++) { double z = hg + (i + .5) * dz; m[(size_t)i] = {dvec3(gas(z)), dvec3(absorb(z)), cloud(z)}; }
    // haz directo con el pico hacia adelante descontado (escala delta), en geometria esferica: sirve tambien para el crepusculo
    static std::vector<vec3> dir; if (dir.empty()) {
        std::vector<dvec3> ex(ND + 1); for (int i = 0; i <= ND; i++) { double z = TOP * i / ND; ex[(size_t)i] = dvec3(gas(z)) + dvec3(absorb(z)) + dvec3(1, 1, 1) * (cloud(z) * (1 - f)); } dir.resize((size_t)NM * (ND + 1));
        for (int j = 0; j < NM; j++) for (int i = 0; i <= ND; i++) { double r = R + TOP * i / ND, mu = muOf(j), rt = R + TOP, L = -r * mu + std::sqrt(maxv(rt * rt - r * r * (1 - mu * mu), 0.)); dvec3 od; bool sombra = false; const int K = 96; double ant = 0; for (int k = 0; k < K && !sombra; k++) { double u = (k + 1.) / K, t = L * u, tm = (t + ant) / 2, q = std::sqrt(r * r + tm * tm + 2 * r * mu * tm) - R; if (q < 0) { sombra = true; break; } double x = clampv(q / TOP * ND, 0., ND - .001); int a = (int)x; od += (ex[(size_t)a] * (1 - (x - a)) + ex[(size_t)a + 1] * (x - a)) * (t - ant); ant = t; if (od.x > 40) sombra = true; } dir[(size_t)j * (ND + 1) + (size_t)i] = sombra ? vec3(0.f) : vec3((float)std::exp(-od.x), (float)std::exp(-od.y), (float)std::exp(-od.z)); }
    }
    auto haz = [&](int j, double z) { double x = clampv(z / TOP * ND, 0., ND - .001); int a = (int)x; const vec3* d = &dir[(size_t)j * (ND + 1)]; return dvec3(d[a]) * (1 - (x - a)) + dvec3(d[a + 1]) * (x - a); };
    const double A[3] = {.106, .094, .083}; std::vector<double> a(N), b(N), d(N), e(N), Q(N), Q1(N), bt(N); std::vector<dvec3> phi(N), F(N + 1);
    for (int j = 0; j < NM; j++) {
        double mu = muOf(j); for (int c = 0; c < 3; c++) { // dF/dz = -abs phi + Q;  F = (Q1 - (1/3) dphi/dz) / b_transporte
            for (int i = 0; i < N; i++) { double E = haz(j, hg + (i + .5) * dz)[c], sn = m[(size_t)i].c * (1 - f); Q[(size_t)i] = (m[(size_t)i].r[c] + sn) * E; Q1[(size_t)i] = -gp * mu * sn * E; bt[(size_t)i] = m[(size_t)i].a[c] + m[(size_t)i].r[c] + m[(size_t)i].c * (1 - G); a[(size_t)i] = d[(size_t)i] = 0; b[(size_t)i] = m[(size_t)i].a[c] * dz; e[(size_t)i] = Q[(size_t)i] * dz; }
            for (size_t i = 0; i + 1 < (size_t)N; i++) { double B = .5 * (bt[i] + bt[i + 1]), k = 1 / (3 * B * dz), q = .5 * (Q1[i] + Q1[i + 1]) / B; b[i] += k; d[i] -= k; e[i] -= q; b[i + 1] += k; a[i + 1] -= k; e[i + 1] += q; }
            double r = .5 * (1 - A[c]) / (1 + A[c]); b[0] += r; b[(size_t)N - 1] += .5; for (size_t i = 1; i < (size_t)N; i++) { double w = a[i] / b[i - 1]; b[i] -= w * d[i - 1]; e[i] -= w * e[i - 1]; }
            double x = 0; for (int i = N - 1; i >= 0; i--) { size_t I = (size_t)i; x = i == N - 1 ? e[I] / b[I] : (e[I] - d[I] * x) / b[I]; phi[I][c] = x; } F[0][c] = -r * phi[0][c]; F[(size_t)N][c] = phi[(size_t)N - 1][c] / 2; for (size_t i = 0; i + 1 < (size_t)N; i++) { double B = .5 * (bt[i] + bt[i + 1]); F[i + 1][c] = .5 * (Q1[i] + Q1[i + 1]) / B - (phi[i + 1][c] - phi[i][c]) / (3 * B * dz); }
        }
        for (int k = 0; k < NZ; k++) {
            double y = k / (NZ - 1.0), z = hg + (TOP - hg) * std::pow(y, 1 / EXPO), x = clampv((z - hg) / dz - .5, 0., N - 1.001), g = clampv((z - hg) / dz, 0., N - .001); size_t i = (size_t)x, q = (size_t)g; dvec3 p = phi[i] * (1 - (x - i)) + phi[i + 1] * (x - i), n = F[q] * (1 - (g - q)) + F[q + 1] * (g - q); auto put = [&](int s, const dvec3& v, double w) { tab[((size_t)(s * NZ + k)) * NM + (size_t)j] = vec4(vec3(v), (float)w); };
            put(0, p / (4 * PI), 0); put(1, n * (3 / (4 * PI)), 0); put(2, haz(j, z), 0); put(3, dvec3(gas(z)), cloud(z)); put(4, dvec3(absorb(z)), 0);
        }
    }
    return true;
}
vec3 VenusLight::at(int s, double h, double mu) const {
    if (tab.empty()) return vec3(0.f); double y = std::pow(clampv((h - hg) / (TOP - hg), 0., 1.), EXPO) * (NZ - 1), x = std::sqrt(clampv((mu - MU0) / (1 - MU0), 0., 1.)) * NM - .5; x = clampv(x, 0., NM - 1.001); y = minv(y, NZ - 1.001); int i = (int)x, k = (int)y; float fx = (float)(x - i), fy = (float)(y - k);
    auto T = [&](int a, int b) { return tab[((size_t)(s * NZ + b)) * NM + (size_t)a].xyz(); }; return (T(i, k) * (1 - fx) + T(i + 1, k) * fx) * (1 - fy) + (T(i, k + 1) * (1 - fx) + T(i + 1, k + 1) * fx) * fy;
}
vec3 VenusLight::down(double h, double mu) const { return (at(0, h, mu) - at(1, h, mu) * .666667f) * (float)PI + at(2, h, mu) * (float)maxv(mu, 0.); }
vec3 VenusLight::up(double h, double mu) const { return (at(0, h, mu) + at(1, h, mu) * .666667f) * (float)PI; }
} // namespace ig

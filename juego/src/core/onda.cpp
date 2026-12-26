// Lector de relieves comprimidos con herramientas/planetas/onda.py: onda 9/7 mas codificador de rango con contextos. Con perdida medida: donde el suelo es liso no guarda nada.
// Las vueltas y los contextos tienen que ser los mismos que en _recorre() de ese archivo.
#include "core/core.h"

namespace ig {

namespace {
constexpr int MENOR = 16, NC = 4096;   // banda mas gruesa y cantidad de contextos
struct Lector {   // cada decision lleva dos probabilidades (una aprende rapido, la otra despacio) y se usa el promedio
    const u8 *s, *e; u32 c = 0, r = 0xFFFFFFFFu; int de_mas = 0; u16 p[NC], q[NC];
    Lector(const u8* a, const u8* b) : s(a), e(b) { for (int i = 0; i < NC; i++) p[i] = q[i] = 32768; for (int i = 0; i < 4; i++) c = c << 8 | lee(); }
    u32 lee() { if (s < e) return *s++; de_mas++; return 0; }
    inline int bit(int k) {
        u32 b = (u32)(((u64)r * ((u32)(p[k] + q[k]) >> 1)) >> 16); int v; if (c < b) { r = b; p[k] = (u16)(p[k] + ((65536 - p[k]) >> 4)); q[k] = (u16)(q[k] + ((65536 - q[k]) >> 7)); v = 0; } else { c -= b; r -= b; p[k] = (u16)(p[k] - (p[k] >> 4)); q[k] = (u16)(q[k] - (q[k] >> 7)); v = 1; }
        while (r < 0x1000000u) { r <<= 8; c = c << 8 | lee(); } return v;
    }
    u32 natural(int c0) { int n = 0; while (n < 31 && bit(c0 + minv(n, 30))) n++; u32 w = 1; for (int j = n - 1; j >= 0; j--) w = w << 1 | (u32)bit(c0 + 32 + minv(n, 15) * 4 + minv(n - 1 - j, 3)); return w - 1; }
    i32 entero() { u32 u = natural(1100); return (i32)(u >> 1) ^ -(i32)(u & 1); }
};
inline int clase(int e) { static const u8 T[45] = {0, 1, 2, 3, 4, 5, 6, 6, 7, 7, 7, 8, 8, 8, 8, 9, 9, 9, 9, 9, 9, 10, 10, 10, 10, 10, 10, 10, 10, 10, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11}; return e < 45 ? T[e] : e < 70 ? 12 : e < 120 ? 13 : e < 240 ? 14 : 15; }

bool coeficientes(Lector& L, i32* Q, int N) {
    auto q = [&](int y, int x) -> i32& { return Q[(size_t)y * N + x]; }; auto A = [&](int y, int x) { return std::abs(Q[(size_t)y * N + x]); };
    for (int y = 0; y < MENOR; y++) for (int x = 0; x < MENOR; x++) q(y, x) = (x ? q(y, x - 1) : y ? q(y - 1, x) : 0) + L.entero();
    std::vector<u8> bk; int niv = 0;
    for (int n = MENOR; n < N; n *= 2, niv++) for (int b = 0; b < 3; b++) {
        const int x0 = b == 1 ? 0 : n, y0 = b == 0 ? 0 : n, px = x0 / 2, py = y0 / 2, m = n / 8, fin = minv(niv, 7), W1 = m + 2; const bool hay = n > MENOR; bk.assign((size_t)(m + 1) * W1, 0);
        for (int j = 0; j < m; j++) { if (L.de_mas > 8) return false; for (int i = 0; i < m; i++) {
            const int X = x0 + i * 8, Y = y0 + j * 8; int pa = 0; if (hay) { for (int v = 0; v < 4; v++) for (int u = 0; u < 4; u++) pa += A(py + j * 4 + v, px + i * 4 + u); pa = pa > 7 ? 3 : pa > 2 ? 2 : pa > 0 ? 1 : 0; }
            u8* B = &bk[(size_t)j * W1]; const int lleno = L.bit(3000 + (B[i + 1] + B[W1 + i] + B[i + 2]) * 4 + pa + 16 * b); B[W1 + i + 1] = (u8)lleno; if (!lleno) continue;   // los ceros ya estan puestos
            for (int v = 0; v < 8; v++) for (int u = 0; u < 8; u++) {
                const int x = X + u, y = Y + v; const bool iz = x > x0, ar = y > y0; const int w = iz ? A(y, x - 1) : 0, no = ar ? A(y - 1, x) : 0, nw = iz && ar ? A(y - 1, x - 1) : 0, ne = ar && x + 1 < x0 + n && (v == 0 || u < 7) ? A(y - 1, x + 1) : 0, pp = hay ? A((y - y0) / 2 + py, (x - x0) / 2 + px) : 0;
                int t; if (b == 0) t = 3 * no + 2 * w + (y > y0 + 1 ? A(y - 2, x) : 0) + nw + ne + 2 * pp; else if (b == 1) t = 3 * w + 2 * no + (x > x0 + 1 ? A(y, x - 2) : 0) + nw + ne + 2 * pp + A(y - n, x + n); else t = 2 * w + 2 * no + nw + ne + pp + 2 * A(y, x - n);
                const int k = clase(t); if (!L.bit(64 + b * 16 + k + 48 * fin)) continue;
                const i32 vs = b == 0 ? (ar ? q(y - 1, x) : 0) : b == 1 ? (iz ? q(y, x - 1) : 0) : 0; const int sg = L.bit(3100 + b * 3 + (vs == 0 ? 0 : vs > 0 ? 1 : 2)); i32 g = 1; const int base = 600 + k * 16; while (g < 15 && L.bit(base + g)) g++; if (g == 15) g += (i32)L.natural(900);
                q(y, x) = sg ? -g : g;
            } } }
    }
    return L.de_mas <= 8;
}
// Un nivel de la onda al reves, sobre la esquina de n x n: primero las columnas (de a 16, para no saltar por toda la memoria) y despues las filas.
constexpr float LA = -1.586134342059924f, LB = -.052980118572961f, LC = .882911075530934f, LD = .443506852043971f, LK = 1.149604398860241f;
void sube(float* a, int N, int n, std::vector<float>& t) {
    const int h = n / 2; t.resize((size_t)n * 16 + 16); float* q = t.data();
    for (int c = 0; c < n; c += 16) {
        for (int i = 0; i < h; i++) { const float *g = a + (size_t)i * N + c, *d = a + (size_t)(h + i) * N + c; float *G = q + (size_t)i * 32, *D = G + 16; for (int k = 0; k < 16; k++) { G[k] = g[k] / LK; D[k] = d[k] * LK; } }
        auto G = [&](int i) { return q + (size_t)i * 32; }; auto D = [&](int i) { return q + (size_t)i * 32 + 16; };
        for (int i = 0; i < h; i++) { float *o = G(i), *x = D(maxv(i - 1, 0)), *y = D(i); for (int k = 0; k < 16; k++) o[k] -= LD * (x[k] + y[k]); } for (int i = 0; i < h; i++) { float *o = D(i), *x = G(i), *y = G(minv(i + 1, h - 1)); for (int k = 0; k < 16; k++) o[k] -= LC * (x[k] + y[k]); }
        for (int i = 0; i < h; i++) { float *o = G(i), *x = D(maxv(i - 1, 0)), *y = D(i); for (int k = 0; k < 16; k++) o[k] -= LB * (x[k] + y[k]); } for (int i = 0; i < h; i++) { float *o = D(i), *x = G(i), *y = G(minv(i + 1, h - 1)); for (int k = 0; k < 16; k++) o[k] -= LA * (x[k] + y[k]); }
        for (int y = 0; y < n; y++) memcpy(a + (size_t)y * N + c, q + (size_t)y * 16, 64);
    }
    for (int y = 0; y < n; y++) {
        float *x = a + (size_t)y * N, *g = q, *d = q + h; for (int i = 0; i < h; i++) { g[i] = x[i] / LK; d[i] = x[h + i] * LK; }
        g[0] -= LD * (d[0] + d[0]); for (int i = 1; i < h; i++) g[i] -= LD * (d[i - 1] + d[i]); for (int i = 0; i < h - 1; i++) d[i] -= LC * (g[i] + g[i + 1]); d[h - 1] -= LC * (g[h - 1] + g[h - 1]);
        g[0] -= LB * (d[0] + d[0]); for (int i = 1; i < h; i++) g[i] -= LB * (d[i - 1] + d[i]); for (int i = 0; i < h - 1; i++) d[i] -= LA * (g[i] + g[i + 1]); d[h - 1] -= LA * (g[h - 1] + g[h - 1]); for (int i = 0; i < h; i++) { x[2 * i] = g[i]; x[2 * i + 1] = d[i]; }
    }
}
}

// chico: si no es 0, solo se arma la version de ese lado (las vueltas finas vienen al final y no se leen).
bool leeOnda(const u8* src, size_t len, int N, std::vector<float>& a, int chico) {
    float paso, medio, F[16]; u32 nf; if (len < 20 || N < MENOR * 2 || (N & (N - 1))) return false; memcpy(&paso, src, 4); memcpy(&medio, src + 4, 4); memcpy(&nf, src + 8, 4); if (nf < 1 || nf > 16 || len < 12 + 4 * (size_t)nf + 4 || (MENOR << nf) != N) return false; memcpy(F, src + 12, 4 * (size_t)nf);
    int s = 0; if (chico) while (N > chico && N > MENOR * 2) { N /= 2; s++; } const u8* fin = src + len; const u8* ini = src + 12 + 4 * (size_t)nf;
    a.assign((size_t)N * N, 0.f); static_assert(sizeof(i32) == sizeof(float)); auto L = std::make_unique<Lector>(ini, fin); std::vector<i32> q((size_t)N * N, 0); if (!coeficientes(*L, q.data(), N)) return false;
    int n = N; for (u32 k = (u32)s; k < nf; k++, n /= 2) { const float p = paso * F[k]; for (int y = 0; y < n; y++) for (int x = y < n / 2 ? n / 2 : 0; x < n; x++) { const i32 v = q[(size_t)y * N + x]; if (v) a[(size_t)y * N + x] = (v > 0 ? (float)v - .02f : (float)v + .02f) * p; } }
    for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) a[(size_t)y * N + x] = (float)q[(size_t)y * N + x] * paso * F[nf - 1];
    q = {}; std::vector<float> t; for (n = MENOR * 2; n <= N; n *= 2) sube(a.data(), N, n, t); const float g = 1.f / (float)(1 << s); for (auto& v : a) v = v * g + medio; return true;   // cada vuelta de menos deja los valores al doble
}
// Fotos (guardar_fotos en onda.py): 'IGFO', lado, capas y canales; despues un flujo por capa y canal. Con tres canales o mas, los tres primeros vienen como luz, naranja-azul y verde-violeta.
bool leeFotos(const std::vector<u8>& b, Fotos& o, int solo, int chico) {
    u32 h[3]; if (b.size() < 16 || memcmp(b.data(), "IGFO", 4)) return false; memcpy(h, &b[4], 12); int N = (int)h[0], L = (int)h[1], C = (int)h[2]; if (N < 32 || N > 8192 || (N & (N - 1)) || L < 1 || L > 64 || C < 1 || C > 4) return false;
    std::vector<std::pair<size_t, size_t>> s; size_t p = 16; for (int i = 0; i < L * C; i++) { u32 l; if (p + 4 > b.size()) return false; memcpy(&l, &b[p], 4); p += 4; if (p + l > b.size()) return false; s.push_back({p, l}); p += l; }
    if (solo >= L) return false; if (solo >= 0) { s.assign(s.begin() + solo * C, s.begin() + (solo + 1) * C); L = 1; }
    const int N0 = N; while (chico && N > chico && N > MENOR * 2) N /= 2; const size_t NN = (size_t)N * N; o.n = N; o.capas = L; o.canales = C; o.px.assign(NN * (size_t)(L * C), 0); std::atomic<bool> ok{true};
    Jobs::get().parallelFor(L, 1, [&](int a, int z) { for (int k = a; k < z; k++) { std::vector<float> P[4]; Jobs::get().parallelFor(C, 1, [&](int u, int v) { for (int c = u; c < v; c++) if (!leeOnda(&b[s[(size_t)(k * C + c)].first], s[(size_t)(k * C + c)].second, N0, P[c], chico)) ok = false; }); if (!ok) return;
        u8* d = &o.px[NN * (size_t)(k * C)]; auto r = [](float v) { return (u8)clampv((int)std::lround(v), 0, 255); };
        for (size_t i = 0; i < NN; i++, d += C) { int c = 0; if (C >= 3) { const float y = P[0][i], t = y - P[2][i]; d[0] = r(t + P[1][i]); d[1] = r(y + P[2][i]); d[2] = r(t - P[1][i]); c = 3; } for (; c < C; c++) d[c] = r(P[c][i]); } } });
    return ok;
}

}

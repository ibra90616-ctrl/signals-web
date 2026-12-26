// Descompresor LZMA propio (el formato es publico, de Igor Pavlov): aprieta un cuarto mas que zlib. Solo la parte de leer; los datos los comprime herramientas/compactar.py.
// Bloque: 'L', un byte con (pb * 5 + lp) * 9 + lc, y el flujo crudo. El tamano final se sabe de antes, asi que no hace falta la marca de fin.
#include "core/core.h"

namespace ig {

namespace {
struct Rango {   // decodificador de rango: cada bit sale con una probabilidad que se va aprendiendo
    const u8 *s, *e; u32 r = 0xFFFFFFFFu, c = 0; int de_mas = 0;
    Rango(const u8* a, const u8* b) : s(a), e(b) { s++; for (int i = 0; i < 4; i++) c = c << 8 | lee(); }
    u32 lee() { if (s < e) return *s++; de_mas++; return 0; }
    void norma() { if (r < (1u << 24)) { r <<= 8; c = c << 8 | lee(); } }
    u32 bit(u16& p) { norma(); u32 b = (r >> 11) * p; if (c < b) { r = b; p = (u16)(p + ((2048 - p) >> 5)); return 0; } r -= b; c -= b; p = (u16)(p - (p >> 5)); return 1; }
    u32 directos(int n) { u32 v = 0; while (n--) { norma(); r >>= 1; u32 t = c >= r ? 1u : 0u; if (t) c -= r; v = v << 1 | t; } return v; }
    u32 arbol(u16* p, int n) { u32 m = 1; for (int i = 0; i < n; i++) m = m << 1 | bit(p[m]); return m - (1u << n); }
    u32 reves(u16* p, int n) { u32 m = 1, v = 0; for (int i = 0; i < n; i++) { u32 b = bit(p[m]); m = m << 1 | b; v |= b << i; } return v; }
};
struct Largo { u16 a = 1024, b = 1024, bajo[16][8], medio[16][8], alto[256]; Largo() { for (auto& f : bajo) for (auto& p : f) p = 1024; for (auto& f : medio) for (auto& p : f) p = 1024; for (auto& p : alto) p = 1024; }
    u32 lee(Rango& R, u32 k) { return !R.bit(a) ? R.arbol(bajo[k], 3) : !R.bit(b) ? 8 + R.arbol(medio[k], 3) : 16 + R.arbol(alto, 8); } };
}

bool inflateLzma(const u8* src, size_t n, u8* d, size_t N) {
    if (n < 7 || src[0] != 'L' || src[1] >= 225 || src[2] != 0) return false; int q = src[1]; const int lc = q % 9; q /= 9; const int lp = q % 5, pb = q / 5; if (!N) return true;
    Rango R(src + 2, src + n); std::vector<u16> lit((size_t)0x300 << (lc + lp), 1024); Largo L, LR; u16 esCopia[12][16], esRep[12], g0[12], g1[12], g2[12], corta[12][16], ranura[4][64], lejos[128], fino[16];
    for (auto* p : {&esCopia[0][0], &corta[0][0]}) for (int i = 0; i < 192; i++) p[i] = 1024; for (auto* p : {esRep, g0, g1, g2}) for (int i = 0; i < 12; i++) p[i] = 1024; for (auto& f : ranura) for (auto& p : f) p = 1024; for (auto& p : lejos) p = 1024; for (auto& p : fino) p = 1024;
    size_t k = 0; u32 r0 = 0, r1 = 0, r2 = 0, r3 = 0, st = 0; const u32 mp = (1u << pb) - 1, ml = (1u << lp) - 1;
    while (k < N) {
        const u32 ps = (u32)k & mp; if (R.de_mas > 8) return false;
        if (!R.bit(esCopia[st][ps])) {   // un byte nuevo
            u16* p = &lit[(size_t)0x300 * ((((u32)k & ml) << lc) + (k ? (u32)d[k - 1] >> (8 - lc) : 0u))]; u32 s = 1;
            if (st >= 7) { u32 m = d[k - r0 - 1]; do { u32 a = m >> 7 & 1; m <<= 1; u32 b = R.bit(p[((1 + a) << 8) + s]); s = s << 1 | b; if (a != b) break; } while (s < 256); }
            while (s < 256) s = s << 1 | R.bit(p[s]);
            d[k++] = (u8)s; st = st < 4 ? 0 : st < 10 ? st - 3 : st - 6; continue;
        }
        u32 len;
        if (R.bit(esRep[st])) {   // otra vez una de las ultimas cuatro distancias
            if (!k) return false;
            if (!R.bit(g0[st])) { if (!R.bit(corta[st][ps])) { if (r0 >= k) return false; d[k] = d[k - r0 - 1]; k++; st = st < 7 ? 9 : 11; continue; } }
            else { u32 x; if (!R.bit(g1[st])) x = r1; else { if (!R.bit(g2[st])) x = r2; else { x = r3; r3 = r2; } r2 = r1; } r1 = r0; r0 = x; }
            len = LR.lee(R, ps); st = st < 7 ? 8 : 11;
        } else {
            r3 = r2; r2 = r1; r1 = r0; len = L.lee(R, ps); st = st < 7 ? 7 : 10; u32 s = R.arbol(ranura[minv(len, 3u)], 6);
            if (s >= 4) { int b = (int)(s >> 1) - 1; u32 x = (2 | (s & 1)) << b; if (s < 14) x += R.reves(lejos + x - s, b); else { x += R.directos(b - 4) << 4; x += R.reves(fino, 4); } s = x; }
            r0 = s; if (r0 == 0xFFFFFFFFu) return false;
        }
        len += 2; if (r0 >= k) return false; size_t m = minv((size_t)len, N - k); const u8* o = d + k - r0 - 1; for (size_t i = 0; i < m; i++) d[k + i] = o[i]; k += m;
    }
    return true;
}

}

// Las mismas cuentas que hace edificio.fs.glsl para repartir ventanas y vidrieras en una pared: asi los toldos, los balcones y los aires caen justo donde tienen que caer.
#pragma once
#include "sim/mundo.h"

namespace ig {

inline u32 mz(u32 a, u32 b) { u32 h = a * 0x9E3779B1u ^ b * 0x85EBCA77u; h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; return h ^ h >> 15; }
inline float al(u32 h, u32 k) { return (float)(mz(h, k) & 0xffff) / 65535.f; }
struct Vanos { int nb = 0; float b = 0, an = 0, y0 = 0, y1 = 0; };                                                           // cuantos huecos, cada cuanto (el del medio de cada uno: .25 + (i + .5) * b), medio ancho, antepecho y dintel
inline Vanos vanos(const DatoEd& D, float L) { // L: largo de la fachada redondeado a 10 cm
    const u32 sem = D.semilla & 0xffff; const int uso = (int)(D.uso & 255); const float r1 = al(sem, 1), r2 = al(sem, 2), r3 = al(sem, 3), alto = D.alto; float paso = 3.4f; Vanos v; v.an = .65f; v.y0 = .95f; v.y1 = 2.15f;
    if (uso == 1) { paso = lerp(2.9f, 4.6f, r1); v.an = lerp(.50f, .85f, r2); v.y1 = minv(2.2f, alto - .45f); } else if (uso == 2 || uso == 9 || uso == 17) { paso = lerp(2.6f, 3.8f, r1); v.an = lerp(.55f, .95f, r2); v.y0 = r3 < .3f ? .25f : .9f; v.y1 = alto - lerp(.35f, .7f, r2); } else if (uso == 3 || uso == 8 || uso == 16) { paso = lerp(1.5f, 3.4f, r1); v.an = paso * .5f - lerp(.06f, .5f, r2); v.y0 = r3 < .35f ? .12f : .9f; v.y1 = alto - .5f; } else if (uso == 4) { paso = lerp(3.f, 5.f, r1); v.an = paso * .5f - .3f; v.y0 = .9f; v.y1 = minv(alto - .5f, 2.6f); } else if (uso == 7) { paso = 3.2f; v.an = 1.3f; v.y0 = 1; v.y1 = alto - .5f; }
    if (L < 2.2f) return v; v.nb = maxv(1, (int)std::floor((L - .7f) / paso)); if (uso == 1 || uso == 2 || uso == 9 || uso == 17) v.nb = maxv(v.nb, D.pisos >= 3 ? (L > 5.2f ? 3 : L > 3.4f ? 2 : 1) : L > 4.2f ? 2 : 1); /* las casas angostas de varios pisos llevan dos o tres ventanas por piso */ v.b = (L - .5f) / (float)v.nb; v.an = minv(v.an, v.b * .5f - .22f); return v;
}
inline bool conBalcon(int i, int nb, u32 sem) { if (nb < 3) return true; const float r = al(sem, 40); return r < .42f ? true : r < .62f ? !(i & 1) : r < .80f ? i % 3 != 1 : std::abs(2 * i - (nb - 1)) <= maxv(1, nb / 2); }
inline float anBalcon(const Vanos& v) { return maxv(v.an, minv(.85f, v.b * .5f - .25f)); }                                   // la puerta que da al balcon

} // namespace ig

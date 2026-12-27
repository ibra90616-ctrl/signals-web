// Lo que comparten las partes que arman una tesela del mundo. No es para el resto del juego.
#pragma once
#include "sim/mundo.h"

namespace ig {

struct Cuadricula { // para encontrar rapido lo que esta cerca de un punto
    double ox = 0, oy = 0, c = 1; int nx = 1, ny = 1; std::vector<std::pair<u32, u32>> par; std::vector<u32> cel, lis;
    void ini(double x0, double y0, double x1, double y1, double lado); void pon(double x0, double y0, double x1, double y1, u32 k); void linea(const vec2& a, const vec2& b, double m, u32 k); void cierra();
    template <class F> void en(double x, double y, F&& f) const { const int i = (int)std::floor((x - ox) / c), j = (int)std::floor((y - oy) / c); if (i < 0 || j < 0 || i >= nx || j >= ny || cel.empty()) return; const size_t k = (size_t)j * nx + i; for (u32 q = cel[k]; q < cel[k + 1]; q++) f(lis[q]); }
    template <class F> void caja(double x0, double y0, double x1, double y1, F&& f) const { if (cel.empty()) return; const int a = clampv((int)std::floor((x0 - ox) / c), 0, nx - 1), b = clampv((int)std::floor((x1 - ox) / c), 0, nx - 1), d = clampv((int)std::floor((y0 - oy) / c), 0, ny - 1), e = clampv((int)std::floor((y1 - oy) / c), 0, ny - 1); for (int j = d; j <= e; j++) for (int i = a; i <= b; i++) for (u32 q = cel[(size_t)j * nx + i]; q < cel[(size_t)j * nx + i + 1]; q++) f(lis[q]); }
};

struct Marco { vec3 e, n, u; }; u32 octaN(vec3 n);
struct Armador {
    const Pedido& P; Tesela& T; Pintura& D_; std::vector<float> hwP, veP; std::vector<u8> mar, agua_; bool hayAgua = false; std::function<double(double, double)> alto1, altoP; std::vector<float> den; int dn = 0; double dm = 0, dc = 1;   // hwP, veP: medio ancho y vereda en cada punto
    Armador(const Pedido& p, Tesela& t) : P(p), T(t), D_(*t.pin) {}
    void caminos(); void cadenas(); void anchos(); void pinta(); void pistas(); void relieve(); void usos(); void orilla(); void densidad(); void puentes(); void tramos(); void edificios(); void objetos(); void muros(std::vector<u32>& o); void perfiles(); void nivela();
    double dens(const vec2& p) const; vec2 sale(u32 brazo, float d) const; static u16 media(float f); static float demedia(u16 h); Marco marco(double u, double w) const; vec3 pos(double u, double w, double z) const; bool enCalle(const vec2& p, float margen) const;
    double altura(double u, double w) const { return T.h.empty() ? suelo(u, w) : T.altura(u, w); } double suelo(double u, double w) const;   // suelo: sin relieve propio (teselas lejanas)
};

} // namespace ig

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

// Una cara mientras se arma: metros desde el centro de la tesela (x al este, y al norte) y altitud. da, db: cuanto se dobla la normal hacia cada punta (rad), para lo que es curvo
struct CaraM { vec3 p[4]; u32 e = 0; float u0 = 0, largo = 0, da = 0, db = 0; u8 tipo = 0; u16 cual = 0; };                  // cual: solo en los carteles
struct Molde { // junta caras
    float m = 0; u32 e = 0; std::vector<CaraM> gr, ch;                                                                     // m: medio lado de la tesela; gr: lo que se ve de lejos; ch: lo chiquito
    vec3 en(const vec2& p, float z) const { return {p.x - m, p.y - m, z}; }
    void cara(std::vector<CaraM>& o, const vec3& a, const vec3& b, const vec3& c, const vec3& d, u8 tipo, float u0 = 0, float largo = 0, float da = 0, float db = 0) const { CaraM q; q.p[0] = a; q.p[1] = b; q.p[2] = c; q.p[3] = d; q.e = e; q.u0 = u0; q.largo = largo; q.da = da; q.db = db; q.tipo = tipo; o.push_back(q); }
    void muro(std::vector<CaraM>& o, const vec2& a, const vec2& b, float za0, float zb0, float za1, float zb1, float u0, float largo, u8 tipo, float da = 0, float db = 0) const { cara(o, en(a, za0), en(b, zb0), en(b, zb1), en(a, za1), tipo, u0, largo, da, db); }   // con el lado de afuera a la derecha de a -> b
    void malla(std::vector<CaraM>& o, const std::vector<vec3>& p, const std::vector<u32>& t, u8 tipo, float largo = 0) const; // triangulos: de a dos hacen una cara
    void tapa(std::vector<CaraM>& o, const std::vector<vec2>& p, const std::vector<int>& fin, float z, bool abajo, u8 tipo) const;
    void caja(std::vector<CaraM>& o, const vec2& c, const vec2& ex, float a, float b, float z0, float z1, u8 tipo) const; void cilindro(std::vector<CaraM>& o, const vec2& c, float r, float z0, float z1, u8 tipo, int n = 10) const;
};
struct Lote { std::vector<CaraM> gr, ch; std::vector<std::pair<float, std::pair<u32, u32>>> g; };                         // un bloque en marcha; g: tamano de cada edificio y sus caras en gr

// Rellena un poligono con agujeros en una imagen de n x n, con bordes suaves: f(indice, cobertura 0..1).
template <class F> inline void rellena(const std::vector<std::vector<vec2>>& an, int n, F&& f) {
    float y0 = 1e9f, y1 = -1e9f; for (auto& a : an) for (auto& p : a) { y0 = minv(y0, p.y); y1 = maxv(y1, p.y); } const int j0 = maxv(0, (int)std::floor(y0)), j1 = minv(n - 1, (int)std::floor(y1)); constexpr int S = 4; std::vector<float> x, fila((size_t)n + 1); for (int j = j0; j <= j1; j++) { bool algo = false; int m0 = n, m1 = -1; for (int s = 0; s < S; s++) { const float y = (float)j + ((float)s + .5f) / S; x.clear(); for (auto& a : an) for (size_t i = 0, k = a.size() - 1; i < a.size(); k = i++) { const vec2 &p = a[k], &q = a[i]; if ((p.y <= y) != (q.y <= y)) x.push_back(p.x + (y - p.y) * (q.x - p.x) / (q.y - p.y)); } std::sort(x.begin(), x.end()); for (size_t i = 0; i + 1 < x.size(); i += 2) { const float a = clampv(x[i], 0.f, (float)n), b = clampv(x[i + 1], 0.f, (float)n); if (b <= a) continue; if (!algo) { std::fill(fila.begin(), fila.end(), 0.f); algo = true; } const int ia = minv((int)a, n - 1), ib = minv((int)b, n - 1); m0 = minv(m0, ia); m1 = maxv(m1, ib); if (ia == ib) fila[(size_t)ia] += b - a; else { fila[(size_t)ia] += (float)(ia + 1) - a; for (int k = ia + 1; k < ib; k++) fila[(size_t)k] += 1; fila[(size_t)ib] += b - (float)ib; } } } if (algo) for (int i = m0; i <= m1; i++) if (fila[(size_t)i] > 0) f((size_t)j * n + i, minv(1.f, fila[(size_t)i] / S)); }
}
struct Armador {
    const Pedido& P; Tesela& T; Pintura& D_; std::vector<float> hwP, veP; std::vector<float> dMar; /* metros hasta la costa, positivos en el mar, en cada punto del mapa y MK de margen; vacio si no hay mar */ static constexpr int MK = 36; std::function<double(double, double)> alto1, altoP; std::vector<float> den, far_, tie_; std::vector<std::pair<u32, vec4>> tapa_ /* lo que ya tapan los carteles: arista en ep, y x0, x1, z0, z1 */; struct Porche { vec2 a, d, n; float w, g; }; std::vector<Porche> porches_; std::unordered_map<u32, std::vector<u32>> cPor_; /* corredores con techo delante de las casas: esquina, a lo largo, hacia afuera, ancho y fondo */ int dn = 0; double dm = 0, dc = 1;   // hwP, veP: medio ancho y vereda en cada punto
    Armador(const Pedido& p, Tesela& t) : P(p), T(t), D_(*t.pin) {}
    void caminos(); void cadenas(); void anchos(); void pinta(); void pistas(); void relieve(); void usos(); void aguas(); void orilla(); void oleaje(const std::vector<u8>& mar); void densidad(); void puentes(); void tramos(); void edificios(); void objetos(); void vereda(); void ordena(); void muros(); void perfiles(); void nivela(); void vida(); void centro(); void letreros(); void fachadas(); void banderas(); void jardin(); void jardines(); bool enFachada(const Edificio& e, int i, float& u0, float& L) const; int frenteDe(const Edificio& e, float& cf) const;
    double dens(const vec2& p) const; vec2 sale(u32 brazo, float d) const; static u16 media(float f); static float demedia(u16 h); void bloque(Lote& l); bool enCalle(const vec2& p, float margen) const; bool enPista(const vec2& p) const; bool enCasa(const vec2& p, float margen) const; bool enAgua(const vec2& p) const; bool enPorche(const vec2& p, float margen) const; float vidaEn(const std::vector<u8>& g, const vec2& p) const; bool pon(const vec2& p, float yaw, int tipo, u32 dat = 0, float mCalle = .25f, float mCasa = .25f, bool forzar = false); void enArista(const Arista& a, float x, vec2& p, vec2& t, float& h, float& v) const; u32 nombreH(const Arista& a) const;
    double altura(double u, double w) const { return T.h.empty() ? suelo(u, w) : T.altura(u, w); } double suelo(double u, double w) const;   // suelo: sin relieve propio (teselas lejanas)
};

} // namespace ig

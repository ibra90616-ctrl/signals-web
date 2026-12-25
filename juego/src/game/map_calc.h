// Ignis — mapa: cuentas sin graficos. Camara con recorte, conicas muestreadas segun como se ven en la pantalla,
// punto mas cercano al raton, nudos entre dos planos y maxima cercania. Se prueba solo (tests/mapa.cpp).
#pragma once
#include "sim/orbit.h"

namespace ig::mapa {

// ---------- Camara ----------
struct Cam {                                                          // ejes en el marco inercial; pantalla en unidades de la interfaz
    dvec3 pos, x{1, 0, 0}, y{0, 0, 1}, z{0, 1, 0}; double F = 900, cx = 960, cy = 540, zn = 1;   // x a la derecha, y hacia arriba, z al frente
    dvec3 to(const dvec3& p) const { dvec3 d = p - pos; return {dot(x, d), dot(y, d), dot(z, d)}; }
    dvec2 scr(const dvec3& c) const { return {cx + c.x / c.z * F, cy - c.y / c.z * F}; }
    bool proj(const dvec3& p, vec2& s) const { dvec3 c = to(p); if (!(c.z > zn)) return false; dvec2 q = scr(c); s = {(float)clampv(q.x, -1e6, 1e6), (float)clampv(q.y, -1e6, 1e6)}; return true; }
    dvec3 ray(vec2 s) const { return normalize(z * F + x * (s.x - cx) - y * (s.y - cy)); }
    double px(const dvec3& p, double size) const { double d = length(p - pos); return d > size ? F * size / std::sqrt(d * d - size * size) : 1e5; }   // radio aparente de una esfera
};
struct Ball { dvec3 c; double R = 0; };                               // astro que puede tapar una linea
inline bool hidden(const Cam& c, const dvec3& p, const Ball* b, int n) {
    dvec3 d = p - c.pos; double dd = dot(d, d); if (dd <= 0) return false;
    for (int i = 0; i < n; i++) { dvec3 o = b[i].c - c.pos; double t = dot(o, d) / dd; if (t <= 0) continue; if (t > 1) t = 1; if (length2(d * t - o) < sqr(b[i].R * .9992)) return true; } return false;
}
// Primer cruce de un rayo con una esfera; negativo si no la toca.
inline double raySphere(const dvec3& o, const dvec3& d, const dvec3& c, double R) { dvec3 q = o - c; double b = dot(q, d), k = dot(q, q) - R * R, h = b * b - k; if (h < 0) return -1; h = std::sqrt(h); return -b - h > 0 ? -b - h : -1; }

// ---------- Conica ----------
struct Conic {                                                        // tramo de orbita alrededor de un cuerpo, listo para dibujar
    BodyId b = NO_BODY; double mu = 1, p = 0, e = 0, a = 0, n = 1, T = INFINITY, rp = 0, ra = INFINITY; dvec3 P, Q, W;   // P: hacia el punto mas bajo, Q: 90 grados adelante, W: normal
    double t0 = 0, t1 = 0, n0 = 0, n1 = 0; bool closed = false, ok = false;                                              // desde y hasta: tiempo y anomalia verdadera (corrida: n1 >= n0)
    dvec3 at(double nu) const { double c = std::cos(nu), s = std::sin(nu), r = p / maxv(1e-12, 1 + e * c); return P * (r * c) + Q * (r * s); }
    dvec3 vel(double nu) const { double k = std::sqrt(mu / p); return P * (-k * std::sin(nu)) + Q * (k * (e + std::cos(nu))); }
    double rad(double nu) const { return p / maxv(1e-12, 1 + e * std::cos(nu)); }
    double lim() const { return e >= 1 ? std::acos(-1 / e) : 1e18; }  // anomalia de la asintota
    double M(double nu) const {                                       // anomalia media, corrida por vueltas
        if (e < 1 - 1e-9) { double k = std::floor((nu + PI) / TAU), u = nu - k * TAU, E = 2 * std::atan2(std::sqrt(1 - e) * std::sin(u / 2), std::sqrt(1 + e) * std::cos(u / 2)); return E - e * std::sin(E) + k * TAU; }
        double D = std::tan(clampv(nu, -PI + 1e-9, PI - 1e-9) / 2); if (e <= 1 + 1e-9) return .5 * (D + D * D * D / 3); double F = 2 * std::atanh(clampv(std::sqrt((e - 1) / (e + 1)) * D, -1 + 1e-15, 1 - 1e-15)); return e * std::sinh(F) - F;
    }
    double nuOf(double m) const {
        if (e < 1 - 1e-9) { double k = std::floor((m + PI) / TAU), u = m - k * TAU, lo = -PI, hi = PI, E = e < .7 ? u + e * std::sin(u) : (u < 0 ? -1 : 1) * minv(PI, std::cbrt(6 * std::fabs(u) / maxv(.3, e))); E = clampv(E, lo, hi);
            for (int i = 0; i < 60; i++) { double f = E - e * std::sin(E) - u; if (f > 0) hi = E; else lo = E; double d = f / (1 - e * std::cos(E)), N = E - d; if (!(N > lo && N < hi)) N = (lo + hi) / 2; if (std::fabs(N - E) < 1e-14) { E = N; break; } E = N; } return 2 * std::atan2(std::sqrt(1 + e) * std::sin(E / 2), std::sqrt(1 - e) * std::cos(E / 2)) + k * TAU; }
        if (e <= 1 + 1e-9) { double A = 3 * m, B = std::cbrt(A + std::sqrt(A * A + 1)); return 2 * std::atan(B - 1 / B); }
        double F = std::asinh(m / e); for (int i = 0; i < 50; i++) { double d = (e * std::sinh(F) - F - m) / (e * std::cosh(F) - 1); F -= d; if (std::fabs(d) < 1e-14 * maxv(1., std::fabs(F))) break; } return 2 * std::atan(std::sqrt((e + 1) / (e - 1)) * std::tanh(F / 2));
    }
    double timeAt(double nu) const { return t0 + (M(nu) - M(n0)) / n; }
    double nuAt(double t) const { return nuOf(M(n0) + n * (t - t0)); }
    // Proxima vez que pasa por esa anomalia a partir de t (NaN si el tramo no llega).
    double pass(double nu, double t) const {
        if (closed) { double k = timeAt(nu); return k + std::ceil((t - k) / T) * T; }
        if (e < 1) { nu += std::ceil((n0 - nu) / TAU - 1e-12) * TAU; } else if (std::fabs(nu) >= lim()) return NAN; if (nu < n0 - 1e-9 || nu > n1 + 1e-9) return NAN; double k = timeAt(nu); return k >= t - 1 ? k : NAN;
    }
    void state(double t, dvec3& r, dvec3& v) const { double u = nuAt(t); r = at(u); v = vel(u); }
};
inline Conic conic(BodyId b, double t0, double t1, const dvec3& r, const dvec3& v, bool closed = false) {
    Conic k; k.b = b; k.mu = body(b).mu; k.t0 = t0; k.t1 = t1; dvec3 h = cross(r, v); double H = length(h), R = length(r), V2 = dot(v, v); if (!(R > 0) || !(H > 1e-7 * R * std::sqrt(V2)) || !std::isfinite(H)) return k;   // cae a plomo: no hay curva que dibujar
    k.W = h / H; dvec3 ev = cross(v, h) / k.mu - r / R; k.e = length(ev); k.p = H * H / k.mu; dvec3 P = k.e > 1e-8 ? ev / k.e : r / R; k.P = normalize(P - k.W * dot(P, k.W)); k.Q = cross(k.W, k.P); double en = V2 / 2 - k.mu / R;
    bool par = std::fabs(k.e - 1) <= 1e-9; k.a = par ? INFINITY : -k.mu / (2 * en); if (!par && (k.a > 0) != (k.e < 1)) k.a = k.p / (1 - k.e * k.e); k.n = std::sqrt(k.mu / (par ? k.p * k.p * k.p : std::fabs(k.a * k.a * k.a))); k.T = k.e < 1 && !par ? TAU / k.n : INFINITY; k.rp = k.p / (1 + k.e); k.ra = k.e < 1 ? k.p / (1 - k.e) : INFINITY;
    k.n0 = std::atan2(dot(r, k.Q), dot(r, k.P)); k.closed = closed && k.e < 1 && !par; k.ok = true; if (k.closed) { k.t1 = t0 + k.T; k.n1 = k.n0 + TAU; } else k.n1 = std::isfinite(t1) ? maxv(k.n0, k.nuAt(t1)) : k.e < 1 ? k.n0 + TAU : k.lim() - 1e-3; return k;
}

// ---------- Linea en pantalla ----------
struct Pt { double nu = 0; vec2 s; bool hid = false; };
struct Trace {                                                        // varios trozos seguidos; ini: donde empieza cada uno
    std::vector<Pt> p; std::vector<int> ini;
    void clear() { p.clear(); ini.clear(); } void brk() { if (ini.empty() || ini.back() != (int)p.size()) ini.push_back((int)p.size()); }
    int runs() const { return (int)ini.size(); } int from(int i) const { return ini[(size_t)i]; } int to(int i) const { return i + 1 < (int)ini.size() ? ini[(size_t)i + 1] : (int)p.size(); }
};
// Dibuja el arco [a, b] de la conica corrido por 'off'. Parte cada pedazo hasta que se aparta menos de 'tol' de la recta, corta contra
// el plano cercano y busca el punto justo donde el astro empieza a taparla.
struct Tracer {
    const Cam& c; const Conic& k; dvec3 off; const Ball* b = nullptr; int nb = 0; double tol = .35, w = 1920, h = 1080; int deep = 10; Trace& o;
    struct S { double nu = 0; dvec2 s; bool f = false, h = false; };
    S at(double nu) const { S r; r.nu = nu; dvec3 q = k.at(nu) + off, v = c.to(q); r.f = v.z > c.zn; if (r.f) { r.s = c.scr(v); r.h = nb && hidden(c, q, b, nb); } return r; }
    void put(const S& a) const { o.p.push_back({a.nu, {(float)clampv(a.s.x, -1e6, 1e6), (float)clampv(a.s.y, -1e6, 1e6)}, a.h}); }
    bool out(const S& a, const S& b2) const { return (a.s.x < -20 && b2.s.x < -20) || (a.s.y < -20 && b2.s.y < -20) || (a.s.x > w + 20 && b2.s.x > w + 20) || (a.s.y > h + 20 && b2.s.y > h + 20); }
    void seg(const S& a, const S& z, int d) const {                    // a ya esta puesto; los dos al frente
        double L = length(z.s - a.s); if (d < deep && L > .8) { S m = at((a.nu + z.nu) / 2); if (!m.f) { half(a, z, d); return; } dvec2 q = z.s - a.s, g = m.s - a.s; double dev = std::fabs(q.x * g.y - q.y * g.x) / L; bool mix = a.h != z.h || m.h != a.h; if (((dev > tol || (d < 1 && L > 160)) && !(d > 1 && out(a, z) && out(a, m) && out(m, z))) || (mix && L > 1.6)) { seg(a, m, d + 1); seg(m, z, d + 1); return; } } put(z);
    }
    void half(const S& a, const S& z, int d) const {                   // al menos uno queda detras de la camara
        if (!a.f && !z.f) { if (d > 2) return; S m = at((a.nu + z.nu) / 2); if (!m.f && d > 1) return; half(a, m, d + 1); half(m, z, d + 1); return; }
        if (a.f && z.f) { if (d > 6) { o.brk(); put(z); return; } S m = at((a.nu + z.nu) / 2); half(a, m, d + 1); half(m, z, d + 1); return; }
        S x = a, y = z; for (int i = 0; i < 22; i++) { S m = at((x.nu + y.nu) / 2); (m.f == a.f ? x : y) = m; } if (a.f) { seg(a, x, 3); o.brk(); } else { o.brk(); put(y); seg(y, z, 3); }
    }
    void run(double a, double z, int n) const { S p = at(a); o.brk(); if (p.f) put(p); for (int i = 1; i <= n; i++) { S q = at(a + (z - a) * i / n); if (p.f && q.f) seg(p, q, 0); else half(p, q, 0); p = q; } }
};
struct Hit { float d = 1e9f; double nu = 0; vec2 s; bool hid = false; };
inline Hit nearest(const Trace& t, vec2 m) {
    Hit h; for (int r = 0; r < t.runs(); r++) for (int i = t.from(r); i + 1 < t.to(r); i++) { const Pt &a = t.p[(size_t)i], &b = t.p[(size_t)i + 1]; vec2 d = b.s - a.s; float l = dot(d, d), u = l > 0 ? clampv(dot(m - a.s, d) / l, 0.f, 1.f) : 0; vec2 q = a.s + d * u; float e = length(q - m); if (e < h.d) h = {e, a.nu + (b.nu - a.nu) * u, q, a.hid && b.hid}; } return h;
}
// Afina el punto mas cercano sobre la curva verdadera (la linea la aproxima por tramos rectos).
inline void sharpen(const Cam& c, const Conic& k, const dvec3& off, vec2 m, Hit& h, double w) {
    auto f = [&](double nu) { vec2 s; return c.proj(k.at(nu) + off, s) ? (double)length(s - m) : 1e9; }; double a = h.nu - w, b = h.nu + w; for (int i = 0; i < 26; i++) { double x = a + (b - a) * .382, y = a + (b - a) * .618; if (f(x) < f(y)) b = y; else a = x; } double nu = (a + b) / 2; if (f(nu) <= h.d + 1e-3) { h.nu = nu; c.proj(k.at(nu) + off, h.s); }
}

// ---------- Recorte y guiones ----------
inline bool clipSeg(vec2& a, vec2& b, float x0, float y0, float x1, float y1) {
    float t0 = 0, t1 = 1; vec2 d = b - a; float p[4] = {-d.x, d.x, -d.y, d.y}, q[4] = {a.x - x0, x1 - a.x, a.y - y0, y1 - a.y};
    for (int i = 0; i < 4; i++) { if (p[i] == 0) { if (q[i] < 0) return false; continue; } float r = q[i] / p[i]; if (p[i] < 0) { if (r > t1) return false; t0 = maxv(t0, r); } else { if (r < t0) return false; t1 = minv(t1, r); } } vec2 o = a; a = o + d * t0; b = o + d * t1; return true;
}
// Recorre una linea quebrada en trazos de 'on' separados por 'off'; 'ph' sigue de un pedazo al otro.
template <class F> inline void dashes(vec2 a, vec2 b, float on, float off, float& ph, const F& f) {
    float L = length(b - a), x = 0, per = on + off; if (L <= 0) return; vec2 d = (b - a) / L; while (x < L) { float u = std::fmod(ph, per), r = u < on ? on - u : per - u, s = minv(r, L - x); if (u < on) f(a + d * x, a + d * (x + s)); x += s; ph += s; if (s <= 1e-5f) { ph += 1e-3f; x += 1e-3f; } }
}

// ---------- Etiquetas que no se pisan ----------
struct Spots {
    struct B { float x, y, w, h; }; std::vector<B> v; float W = 1920, H = 1080;
    bool free(const B& b) const { if (b.x < 2 || b.y < 2 || b.x + b.w > W - 2 || b.y + b.h > H - 2) return false; for (auto& o : v) if (b.x < o.x + o.w && o.x < b.x + b.w && b.y < o.y + o.h && o.y < b.y + b.h) return false; return true; }
    void add(const B& b) { v.push_back(b); }
    // Busca lugar para una etiqueta de w x h alrededor de 'a', empezando por el lado 'dir'. Falso si esta todo ocupado.
    bool place(vec2 a, vec2 dir, float w, float h, float gap, vec2& o, float far = 30) {
        float a0 = std::atan2(dir.y, dir.x); static const float K[] = {0, .7f, -.7f, 1.4f, -1.4f, 2.2f, -2.2f, 3.1416f}; for (float r = gap; r < gap + far; r += 14) for (float k : K) { float c = std::cos(a0 + k), s = std::sin(a0 + k); B b{a.x + c * r + (c - 1) * w / 2, a.y + s * r + (s - 1) * h / 2, w, h}; if (free(b)) { add(b); o = {b.x, b.y}; return true; } } return false;
    }
};

// ---------- Relacion entre dos orbitas ----------
// Nudos respecto de un plano de normal n: an = pasa hacia el lado de n, dn = vuelve. Falso si los planos coinciden.
inline bool planeNodes(const Conic& k, const dvec3& n, double& an, double& dn, double& ang) { dvec3 m = normalize(n), L = cross(m, k.W); double s = length(L); ang = std::atan2(s, dot(m, k.W)); if (s < 1e-5) return false; L = L / s; an = std::atan2(dot(L, k.Q), dot(L, k.P)); dn = an > 0 ? an - PI : an + PI; return true; }
struct Near { double t = NAN, d = INFINITY, v = 0; dvec3 a, b; bool edge = true; };          // edge: no hay un minimo adentro de la ventana, es un extremo
// Momento en que dos moviles pasan mas cerca entre t0 y t1. Prefiere el primero si es casi tan bueno como el mejor. fa, fb: (t, r&, v&)
template <class A, class B> inline Near closest(const A& fa, const B& fb, double t0, double t1, int n, double pref = 1.3, double slack = 1e3) {
    Near best; auto D = [&](double t) { dvec3 a, b, u, w; fa(t, a, u); fb(t, b, w); return length(a - b); }; std::vector<double> d((size_t)n + 1); for (int i = 0; i <= n; i++) d[(size_t)i] = D(t0 + (t1 - t0) * i / n); std::vector<Near> c;
    for (int i = 1; i < n; i++) if (d[(size_t)i] <= d[(size_t)i - 1] && d[(size_t)i] < d[(size_t)i + 1]) { double a = t0 + (t1 - t0) * (i - 1) / n, b = t0 + (t1 - t0) * (i + 1) / n; for (int k = 0; k < 44; k++) { double x = a + (b - a) * .382, y = a + (b - a) * .618; if (D(x) < D(y)) b = y; else a = x; } Near q; q.t = (a + b) / 2; q.d = D(q.t); q.edge = false; c.push_back(q); if (q.d < best.d) best = q; }
    if (!c.empty()) { for (auto& q : c) if (q.d <= best.d * pref + slack) { best = q; break; } } else { int i = (int)(std::min_element(d.begin(), d.end()) - d.begin()); best.t = t0 + (t1 - t0) * i / n; best.d = d[(size_t)i]; }
    dvec3 u, w; fa(best.t, best.a, u); fb(best.t, best.b, w); best.v = length(u - w); return best;
}

} // namespace ig::mapa

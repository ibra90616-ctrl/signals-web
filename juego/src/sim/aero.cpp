#include "sim/aero.h"

namespace ig {

double cpStag(double M) { double m2 = M * M; if (M < 1) return 1 + m2 / 4 + m2 * m2 / 40; return 1.84 - .76 / m2 + .166 / (m2 * m2) + .035 / (m2 * m2 * m2); }
double cdDisc(double M) { return .85 * cpStag(M); }
double cdBase(double M) { return M < 1 ? .12 + .13 * M * M : .25 / M; }

// Tablas para esbeltez 3 (von Karman, Haack volumen minimo, elipsoide); la esbeltez entra por la potencia de Niskanen.
static double tab(const double* m, const double* c, int n, double M) { if (M <= m[0]) return c[0]; for (int i = 1; i < n; i++) if (M <= m[i]) return mixd(c[i - 1], c[i], (M - m[i - 1]) / (m[i] - m[i - 1])); return c[n - 1] * std::pow(m[n - 1] / M, .3); }
double cdCone(double th, double M) {
    double s = std::sin(clampv(th, 0., PI / 2)); if (th > 50 * DEG) return mixd(cdCone(50 * DEG, M), cdDisc(M), saturate((th - 50 * DEG) / (35 * DEG)));
    double lo = .8 * s * s, c1 = s, hiM = 1.32, hi = 2.1 * s * s + .5 * s / std::sqrt(hiM * hiM - 1); if (M >= hiM) return minv(cdDisc(M), 2.1 * s * s + .5 * s / std::sqrt(M * M - 1)); if (M <= .7) return lo; if (M <= 1) { double u = (M - .7) / .3; return mixd(lo, c1, u * u * u); } return mixd(c1, hi, smoothstep(1., hiM, M));
}
double cdFore(Shape sh, double f, double M) {
    f = maxv(f, .05); double st = cpStag(M); auto fin = [&](double c3) { return c3 <= 0 ? 0 : minv(st * .92, st * std::pow(c3 / st, std::log(f + 1) / std::log(4.))); };
    static const double mv[] = {.9, .95, 1, 1.05, 1.1, 1.2, 1.4, 1.6, 2, 3}, vk[] = {0, .010, .027, .055, .070, .081, .095, .097, .091, .083}, me[] = {.8, 1, 1.2, 1.25, 1.3, 1.4, 1.6, 2, 3}, el[] = {0, .055, .110, .128, .140, .148, .152, .159, .160};
    switch (sh) {
    case Shape::Cone: return cdCone(std::atan(.5 / f), M);
    case Shape::Ogive: { double c = cdCone(std::atan(.5 / f), M); return M < .75 ? 0 : c * .92 * smoothstep(.75, 1.15, M); }
    case Shape::Haack: return fin(tab(mv, vk, 10, M));
    case Shape::Ellipse: return fin(tab(me, el, 9, M));
    case Shape::Sphere: return mixd(.02, .92, smoothstep(.6, 2.4, M));
    case Shape::Blunt: return cdDisc(M) * 1.02;
    default: return cdDisc(M);
    }
}
double cfSkin(double Re, double M, double rr) {
    if (Re < 1e4) Re = 1e4; double c = 1 / sqr(1.5 * std::log(Re) - 5.6); if (Re < 5e5) c = minv(c, 1.328 / std::sqrt(Re) * 1.6); double cr = .032 * std::pow(maxv(rr, 1e-9), .2); c = maxv(c, cr); return M < 1 ? c * (1 - .1 * M * M) : c / std::pow(1 + .15 * M * M, .58);
}
double cdCross(double M, double Re) { double sub = mixd(1.2, .62, smoothstep(5.2, 5.9, std::log10(maxv(Re, 1.)))); if (M < .4) return sub; if (M < 1) return mixd(sub, 1.75, smoothstep(.4, 1., M)); return mixd(1.75, 1.30, smoothstep(1., 2.6, M)); }
double finCNa(double AR, double cs, double M) {
    auto sub = [&](double m) { double b = std::sqrt(maxv(1e-3, 1 - m * m)); return TAU * AR / (2 + std::sqrt(4 + sqr(b * AR / maxv(cs, .2)))); };
    auto sup = [&](double m) { double b = std::sqrt(m * m - 1), k = b * AR; return 4 / b * (k > 1 ? 1 - .5 / k : k * .5); };
    if (M < .85) return sub(M); if (M > 1.25) return sup(M); return mixd(sub(.85), sup(1.25), smoothstep(.85, 1.25, M));
}
double finCN(double k, double a) { double s = std::sin(a), c = std::fabs(std::cos(a)); return k * s * c * c + 1.65 * s * std::fabs(s); }

} // namespace ig

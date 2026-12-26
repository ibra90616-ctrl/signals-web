// Naves que caen de panza: flaps que se pliegan contra el lomo para repartir la resistencia, y tanques de cabecera que alimentan los motores con la nave acostada.
#include "sim/vessel.h"

namespace ig {

static const dvec3 YY(0, 1, 0), ZZ(0, 0, 1);
static inline double lado(const VPart& p) { return p.mirror ? -1 : 1; }   // el panel gira de +X hacia +Y; el espejado, hacia -Y

// ---------- Un flap ----------
dvec3 plegado(const VPart& p, const dvec3& l) { const double a = p.dep * PI / 2 * lado(p), c = std::cos(a), s = std::sin(a); return {l.x * c - l.y * s, l.x * s + l.y * c, l.z}; }
// Una placa: despacio empuja en proporcion a la velocidad que la cruza; rapido, con el cuadrado (el aire no alcanza a correrse).
dvec3 flapAero(const VPart& p, double dep, const dvec3& u, double rho, double a) {
    const double fo = dep * PI / 2 * lado(p), V = length(u), M = V / maxv(a, 1.); const dvec3 nn(-std::sin(fo), std::cos(fo), 0); const double un = dot(u, nn), x = smoothstep(1., 3., M), cn = (M < 1 ? 1.25 + .3 * smoothstep(.6, 1., M) : 1.55) * V * un * (1 - x) + 1.84 * un * std::fabs(un) * x; return nn * (-.5 * rho * cn * p.g.S);
}
static inline bool vale(const VPart& p) { return p.is(PT::Flap) && !p.dead && !p.shield && p.g.kind == 4; }
// Momento respecto del centro de masa con ese pliegue y el aire de ahora.
static dvec3 par(const Vessel& v, const VPart& p, const AirState& A, double dep) { const double fo = dep * PI / 2 * lado(p); const dvec3 c = p.at3({p.g.cp.x * std::cos(fo), p.g.cp.x * std::sin(fo), p.g.cp.z}), u = rotInv(p.rot, v.lastU + cross(v.w, c - v.com)); return cross(c - v.com, p.rot * flapAero(p, dep, u, A.rho, A.a)); }

dvec3 Vessel::panza() const { dvec3 b(0); int n = 0; for (auto& p : parts) if (p.is(PT::Flap) && !p.dead) { const dvec3 y = p.rot * YY * -lado(p); b += dvec3(y.x, y.y, 0); n++; } return n >= 2 && length(b) > .8 * n ? normalize(b) : dvec3(0); }
dvec3 Vessel::flapDan(const AirState& A, double dep) const { dvec3 s(0); for (auto& p : parts) if (vale(p)) s += par(*this, p, A, dep < 0 ? p.dep : dep); return s; }
dvec3 Vessel::flapPar(const AirState& A) const {
    dvec3 s(0); for (auto& p : parts) if (vale(p)) { dvec3 lo(1e30), hi(-1e30); for (double d : {.06, .3, .5, .75, .97}) { const dvec3 t = par(*this, p, A, d); lo = vmin(lo, t); hi = vmax(hi, t); } s += (hi - lo) * .5; } return s;
}

// ---------- Reparto ----------
// Los flaps no empujan en proporcion al mando: el momento sale del pliegue por una curva. Se resuelve de a pasos (Gauss-Newton) buscando el menor desvio respecto del pliegue de reposo; el que llega a un tope queda ahi y los otros hacen el resto.
void Vessel::flapPide(const AirState& A, const dvec3& T, const dvec3& au, double* f) const {
    const VPart* L[16]; int n = 0; for (auto& p : parts) if (vale(p) && n < 16) L[n++] = &p; if (!n) return; const dvec3 W(1 / maxv(au.x, 1.), 1 / maxv(au.y, 1.), 1 / maxv(au.z, 1.)); const double lo = .04, hi = .98, l0 = 2e-3; for (int i = 0; i < n; i++) f[i] = REPOSO;
    for (int it = 0; it < 7; it++) {
        dvec3 J[16], S(0); for (int i = 0; i < n; i++) { const dvec3 a = par(*this, *L[i], A, f[i] - .02), b = par(*this, *L[i], A, f[i] + .02); J[i] = (b - a) * W * 25.; S += (a + b) * .5; }
        dvec3 e = (T - S) * W; bool fijo[16] = {}; double d[16] = {}, mx = 0; for (int vez = 0; vez < 3; vez++) { // tres pasadas: los que se pasan del tope quedan fijos
            dmat3 M = dmat3::zero(); dvec3 q = e; for (int i = 0; i < n; i++) { if (fijo[i]) { q -= J[i] * d[i]; continue; } for (int a = 0; a < 3; a++) M.c[a] += J[i] * J[i][a]; q -= J[i] * (REPOSO - f[i]); } for (int a = 0; a < 3; a++) M.c[a][a] += l0; const dvec3 y = inverse(M) * q; bool otra = false; for (int i = 0; i < n; i++) if (!fijo[i]) { d[i] = REPOSO - f[i] + dot(J[i], y); if (f[i] + d[i] > hi || f[i] + d[i] < lo) { d[i] = clampv(f[i] + d[i], lo, hi) - f[i]; fijo[i] = otra = true; } } if (!otra) break; }
        for (int i = 0; i < n; i++) { const double x = clampv(d[i], -.3, .3); f[i] = clampv(f[i] + x, lo, hi); mx = maxv(mx, std::fabs(x)); } if (mx < 2e-3) break;
    }
}

dvec3 Vessel::flaps(const AirState& A, const dvec3& T, const dvec3& au, bool manda, bool puede, double h) {
    double f[16]; if (manda) flapPide(A, T, au, f); int n = 0; dvec3 s(0); for (auto& p : parts) if (vale(p) && n < 16) { const double r = (manda ? clampv(1.5 / std::sqrt(maxv(p.L, 1.)), .35, 1.2) : .3) * h; if (puede) p.dep += clampv((manda ? f[n] : clampv(p.want, 0., 1.)) - p.dep, -r, r); n++; if (A.rho > 0) s += par(*this, p, A, p.dep); } return s;   // panel de 9 m: noventa grados en unos dos segundos
}

// Pone los flaps donde la nave no gira con el aire viniendo asi (u, ejes de la nave) y devuelve la fuerza que queda.
dvec3 Vessel::quieta(const AirState& A, const dvec3& u) {
    lastU = u; w = dvec3(0); dvec3 F, M; for (auto& p : parts) if (vale(p)) p.dep = REPOSO; airForces(A, u, F, M); double f[16]; flapPide(A, flapDan(A) - M, flapPar(A), f); int n = 0; for (auto& p : parts) if (vale(p) && n < 16) p.dep = f[n++]; airForces(A, u, F, M); return F;
}

// ---------- Tanques de cabecera ----------
double Vessel::cabecera(int k, int pr) const { double s = 0; for (int t : groups[(size_t)parts[(size_t)k].group].tanks) { const VPart& p = parts[(size_t)t]; if (p.ph.propId == pr && p.k.cabecera && !p.dead) s += p.ox + p.fu; } return s; }

} // namespace ig

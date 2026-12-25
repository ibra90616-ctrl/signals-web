#include "sim/body.h"

namespace ig {

static const double AU = 1.495978707e11, OBL = 23.4392911 * DEG, DAY = 86400.0;
static const Body B[BODY_COUNT] = {
    {SUN, "sol", {"Sol", "Sun"}, NO_BODY, 1.32712440018e20, 6.957e8, 1e30, 2192832.0, 0, 0, {1.f, .85f, .5f}},
    {EARTH, "tierra", {"Tierra", "Earth"}, SUN, 3.986004418e14, 6371000.0, 9.246e8, 86164.0905, 1.08263e-3, 140000.0, {.25f, .5f, .95f}},
    {MOON, "luna", {"Luna", "Moon"}, EARTH, 4.9048695e12, 1737400.0, 6.61e7, 2360591.5, 2.03e-4, 0, {.72f, .72f, .72f}},
    {MARS, "marte", {"Marte", "Mars"}, SUN, 4.282837e13, 3389500.0, 5.77e8, 88642.6632, 1.9605e-3, 125000.0, {.9f, .42f, .22f}},
    {MERCURY, "mercurio", {"Mercurio", "Mercury"}, SUN, 2.2031868551e13, 2439400.0, 1.124e8, 5067027.006, 5.03e-5, 0, {.62f, .58f, .54f}},
    {VENUS, "venus", {"Venus", "Venus"}, SUN, 3.24858592e14, 6051800.0, 6.163e8, -20996797.016, 4.404e-6, 250000.0, {.93f, .80f, .52f}},
};
const Body& body(BodyId b) { return B[clampv((int)b, 0, BODY_COUNT - 1)]; }

// ---------- Efemerides ----------
// Elementos medios de Standish (JPL, 1800-2050): a, e, I, L, perihelio, nodo + variacion por siglo.
struct El { double v[6], d[6]; };
static const El PL[] = {
    {{0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593}, {0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081}},
    {{0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255}, {0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418}},
    {{1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0}, {0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.0}},
    {{1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891}, {0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343}},
    {{5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909}, {-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106}},
    {{9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448}, {-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794}},
};
static dvec3 planetPos(int k, double t) {
    double T = t / (36525.0 * DAY); double e[6]; for (int i = 0; i < 6; i++) e[i] = PL[k].v[i] + PL[k].d[i] * T;
    double a = e[0] * AU, ec = e[1], I = e[2] * DEG, L = e[3], wb = e[4], Om = e[5] * DEG, w = (wb - e[5]) * DEG; double M = wrapPi((L - wb) * DEG), E = M + ec * std::sin(M);
    for (int i = 0; i < 12; i++) { double d = (E - ec * std::sin(E) - M) / (1 - ec * std::cos(E)); E -= d; if (std::fabs(d) < 1e-13) break; }
    double x = a * (std::cos(E) - ec), y = a * std::sqrt(1 - ec * ec) * std::sin(E), cw = std::cos(w), sw = std::sin(w), cO = std::cos(Om), sO = std::sin(Om), cI = std::cos(I), sI = std::sin(I);
    return {(cw * cO - sw * sO * cI) * x + (-sw * cO - cw * sO * cI) * y, (cw * sO + sw * cO * cI) * x + (-sw * sO + cw * cO * cI) * y, sw * sI * x + cw * sI * y};
}
// Luna geocentrica: serie de Meeus truncada (error ~0.05 grados), pasada a la ecliptica J2000.
static dvec3 moonGeo(double t) {
    double T = t / (36525.0 * DAY);
    double Lp = 218.3164477 + 481267.88123421 * T - 0.0015786 * T * T, D = 297.8501921 + 445267.1114034 * T - 0.0018819 * T * T, M = 357.5291092 + 35999.0502909 * T, Mp = 134.9633964 + 477198.8675055 * T + 0.0087414 * T * T, F = 93.2720950 + 483202.0175233 * T - 0.0036539 * T * T;
    double E = 1 - 0.002516 * T;
    struct LR { i8 d, m, mp, f; double l, r; };
    static const LR LT[] = {{0,0,1,0,6288774,-20905355},{2,0,-1,0,1274027,-3699111},{2,0,0,0,658314,-2955968},{0,0,2,0,213618,-569925},{0,1,0,0,-185116,48888},{0,0,0,2,-114332,-3149},{2,0,-2,0,58793,246158},{2,-1,-1,0,57066,-152138},{2,0,1,0,53322,-170733},{2,-1,0,0,45758,-204586},{0,1,-1,0,-40923,-129620},{1,0,0,0,-34720,108743},{0,1,1,0,-30383,104755},{2,0,0,-2,15327,10321},{0,0,1,2,-12528,0},{0,0,1,-2,10980,79661},{4,0,-1,0,10675,-34782},{0,0,3,0,10034,-23210},{4,0,-2,0,8548,-21636},{2,1,-1,0,-7888,24208},{2,1,0,0,-6766,30824},{1,0,-1,0,-5163,-8379},{1,1,0,0,4987,-16675},{2,-1,1,0,4036,-12831},{2,0,2,0,3994,-10445},{4,0,0,0,3861,-11650},{2,0,-3,0,3665,14403},{0,1,-2,0,-2689,-7003},{2,0,-1,2,-2602,0},{2,-1,-2,0,2390,10056},{1,0,1,0,-2348,6322},{2,-2,0,0,2236,-9884}};
    struct BR { i8 d, m, mp, f; double b; };
    static const BR BT[] = {{0,0,0,1,5128122},{0,0,1,1,280602},{0,0,1,-1,277693},{2,0,0,-1,173237},{2,0,-1,1,55413},{2,0,-1,-1,46271},{2,0,0,1,32573},{0,0,2,1,17198},{2,0,1,-1,9266},{0,0,2,-1,8822},{2,-1,0,-1,8216},{2,0,-2,-1,4324},{2,0,1,1,4200},{2,1,0,-1,-3359},{2,-1,-1,1,2463},{2,-1,0,1,2211},{2,-1,-1,-1,2065},{0,1,-1,-1,-1870},{4,0,-1,-1,1828},{0,1,0,1,-1794}};
    double l = 0, r = 0, b = 0;
    for (auto& q : LT) { double a = (q.d * D + q.m * M + q.mp * Mp + q.f * F) * DEG, k = q.m ? (std::abs(q.m) == 2 ? E * E : E) : 1; l += q.l * k * std::sin(a); r += q.r * k * std::cos(a); }
    for (auto& q : BT) { double a = (q.d * D + q.m * M + q.mp * Mp + q.f * F) * DEG, k = q.m ? E : 1; b += q.b * k * std::sin(a); }
    double lon = (Lp + l * 1e-6 - 1.396971 * T) * DEG, lat = b * 1e-6 * DEG, R = 385000560.0 + r; // resta la precesion general
    return {R * std::cos(lat) * std::cos(lon), R * std::cos(lat) * std::sin(lon), R * std::sin(lat)};
}
static const double MOON_MASS_FRAC = 0.0121505856; // Mluna / (Mtierra + Mluna)
dvec3 bodyPos(BodyId b, double t) {
    switch (b) {
        case SUN: return {};
        case EARTH: return planetPos(2, t) - moonGeo(t) * MOON_MASS_FRAC;
        case MOON: return bodyPos(EARTH, t) + moonGeo(t);
        case MARS: return planetPos(3, t);
        case MERCURY: return planetPos(0, t);
        case VENUS: return planetPos(1, t);
        default: return {};
    }
}
dvec3 bodyVel(BodyId b, double t) { if (b == SUN) return {}; double h = b == MOON ? 60 : 600; return (bodyPos(b, t + h) - bodyPos(b, t - h)) / (2 * h); }
void bodyRel(BodyId b, double t, dvec3& r, dvec3& v) {
    if (b == MOON) { double h = 60; r = moonGeo(t); v = (moonGeo(t + h) - moonGeo(t - h)) / (2 * h); } else { r = bodyPos(b, t); v = bodyVel(b, t); }
}
// Polo (AR, Dec) y meridiano origen W segun la IAU, llevados a la ecliptica.
static dquat iau(double ra, double de, double W) {
    dquat q = dquat::axisAngle({0, 0, 1}, ra + PI / 2) * dquat::axisAngle({1, 0, 0}, PI / 2 - de) * dquat::axisAngle({0, 0, 1}, W);
    return dquat::axisAngle({1, 0, 0}, -OBL) * q;
}
dquat bodyRot(BodyId b, double t) {
    double d = t / DAY, T = d / 36525.0;
    switch (b) {
        case EARTH: { double k = std::floor(d), f = d - k; double th = 0.7790572732640 + 0.00273781191135448 * d + f; return dquat::axisAngle({1, 0, 0}, -OBL) * dquat::axisAngle({0, 0, 1}, TAU * (th - std::floor(th))); }
        case MOON: {
            double E1 = (125.045 - 0.0529921 * d) * DEG, E2 = (250.089 - 0.1059842 * d) * DEG, E3 = (260.008 + 13.0120009 * d) * DEG, E4 = (176.625 + 13.3407154 * d) * DEG, E5 = (357.529 + 0.9856003 * d) * DEG;
            double ra = 269.9949 + 0.0031 * T - 3.8787 * std::sin(E1) - 0.1204 * std::sin(E2) + 0.0700 * std::sin(E3) - 0.0172 * std::sin(E4), de = 66.5392 + 0.0130 * T + 1.5419 * std::cos(E1) + 0.0239 * std::cos(E2) - 0.0278 * std::cos(E3) + 0.0068 * std::cos(E4);
            double W = 38.3213 + std::fmod(13.17635815 * d, 360.0) + 3.5610 * std::sin(E1) + 0.1208 * std::sin(E2) - 0.0642 * std::sin(E3) + 0.0158 * std::sin(E4) + 0.0252 * std::sin(E5); return iau(ra * DEG, de * DEG, W * DEG); }
        case MARS: return iau((317.68143 - 0.1061 * T) * DEG, (52.88650 - 0.0609 * T) * DEG, (176.630 + std::fmod(350.89198226 * d, 360.0)) * DEG);
        case MERCURY: { double lib = 0.01067257 * std::sin((174.7910857 + 4.092335 * d) * DEG) - 0.00112309 * std::sin((349.5821714 + 8.184670 * d) * DEG); return iau((281.0103 - 0.0328 * T) * DEG, (61.4155 - 0.0049 * T) * DEG, (329.5988 + std::fmod(6.1385108 * d, 360.0) + lib) * DEG); } // con la libracion forzada de 88 dias
        case VENUS: return iau(272.76 * DEG, 67.16 * DEG, (160.20 - std::fmod(1.4813688 * d, 360.0)) * DEG);
        case SUN: return iau(286.13 * DEG, 63.87 * DEG, (84.176 + std::fmod(14.1844 * d, 360.0)) * DEG);
        default: return {};
    }
}
dvec3 bodyOmega(BodyId b, double t) { return bodyRot(b, t) * dvec3(0, 0, body(b).spin()); }
dvec3 sunDirFixed(BodyId b, double t, double* dist) { dvec3 p = bodyPos(b, t) * -1.0; double L = length(p); if (dist) *dist = L; return L > 0 ? rotInv(bodyRot(b, t), p / L) : dvec3(1, 0, 0); }
int planetDots(const dvec3& ob, double t, PlanetDot out[6]) {
    static const struct { int k; double H; vec3 c; } P[] = {{0, -0.42, {1, .92f, .8f}}, {1, -4.40, {1, .97f, .86f}}, {4, -9.40, {1, .93f, .8f}}, {5, -8.88, {1, .9f, .7f}}, {3, -1.52, {1, .6f, .38f}}, {2, -3.86, {.6f, .75f, 1}}}; int n = 0;
    for (auto& p : P) { dvec3 r = p.k == 2 ? bodyPos(EARTH, t) : planetPos(p.k, t), d = r - ob; double D = length(d), Rs = length(r); if (D < 5e9) continue; double cf = clampv(dot(d, r) / (D * Rs), -1.0, 1.0), ph = std::acos(cf) / PI; double m = p.H + 5 * std::log10(D / AU * Rs / AU) + 2.6 * ph + 1.2 * ph * ph; out[n++] = {d / D, (float)m, p.c}; }
    return n;
}
dmat3 enuBasis(const dvec3& dir) { dvec3 u = normalize(dir), e = cross(dvec3(0, 0, 1), u); if (length2(e) < 1e-12) e = {0, 1, 0}; e = normalize(e); return dmat3(e, cross(u, e), u); }

// ---------- Atmosferas ----------
// Tierra: US Standard Atmosphere 1976 hasta 86 km; termosfera ajustada a la tabla de la misma norma.
static AirState airEarth(double z) {
    static const double R0 = 6356766.0, Rg = 287.05287, g0 = 9.80665; AirState s; s.R = Rg; s.g = 1.4;
    if (z < -5000) z = -5000;
    if (z <= 86000) {
        static const double H[] = {0, 11000, 20000, 32000, 47000, 51000, 71000, 84852}, L[] = {-0.0065, 0, 0.001, 0.0028, 0, -0.0028, -0.002, 0}, T0[] = {288.15, 216.65, 216.65, 228.65, 270.65, 270.65, 214.65, 186.946}, P0[] = {101325, 22632.06, 5474.889, 868.0187, 110.9063, 66.93887, 3.956420, 0.373384};
        double h = R0 * z / (R0 + z); int i = 0; while (i < 6 && h > H[i + 1]) i++;
        double dh = h - H[i]; s.T = T0[i] + L[i] * dh; s.p = L[i] != 0 ? P0[i] * std::pow(T0[i] / s.T, g0 / (Rg * L[i])) : P0[i] * std::exp(-g0 * dh / (Rg * T0[i])); s.rho = s.p / (Rg * s.T);
    } else {
        static const double Z[] = {86, 90, 95, 100, 105, 110, 120, 130, 140, 150, 175, 200, 250, 300, 400, 500, 600, 800, 1000}; static const double Rh[] = {6.958e-6, 3.416e-6, 1.393e-6, 5.604e-7, 2.325e-7, 9.708e-8, 2.222e-8, 8.152e-9, 3.831e-9, 2.076e-9, 6.339e-10, 2.541e-10, 6.073e-11, 1.916e-11, 2.803e-12, 5.215e-13, 1.137e-13, 1.136e-14, 3.561e-15}; static const double Tt[] = {186.87, 186.87, 188.42, 195.08, 208.84, 240, 360, 469, 560, 634, 757, 855, 941, 976, 996, 999, 1000, 1000, 1000}; static const double Mm[] = {28.95, 28.91, 28.73, 28.40, 27.88, 27.27, 26.20, 25.44, 24.75, 24.10, 22.66, 21.30, 19.19, 17.73, 15.98, 14.33, 11.51, 5.54, 3.94};
        double k = z / 1000; if (k >= 1000) return s; int i = 0; while (i < 17 && k > Z[i + 1]) i++; double f = (k - Z[i]) / (Z[i + 1] - Z[i]);
        s.rho = std::exp(mixd(std::log(Rh[i]), std::log(Rh[i + 1]), f)); s.T = mixd(Tt[i], Tt[i + 1], f); s.R = 8314.46 / mixd(Mm[i], Mm[i + 1], f); s.p = s.rho * s.R * s.T;
    }
    s.a = std::sqrt(s.g * s.R * s.T); s.mu = 1.458e-6 * std::pow(s.T, 1.5) / (s.T + 110.4); return s;
}
// Marte: perfil medio (Viking/Pathfinder/MCD simplificado). 610 Pa en el nivel de referencia, CO2.
static AirState airMars(double z) {
    AirState s; s.R = 191.8; s.g = 1.29; if (z > 260000) return s; static const double Z[] = {-9, 0, 5, 10, 20, 30, 40, 60, 80, 100, 120, 160, 260}, Tt[] = {228, 214, 205, 196, 180, 168, 158, 146, 140, 138, 142, 190, 220}, Lp[] = {std::log(1390.0), std::log(610.0), std::log(384.0), std::log(238.0), std::log(85.5), std::log(28.6), std::log(8.9), std::log(0.70), std::log(0.045), std::log(0.0027), std::log(1.75e-4), std::log(3.4e-6), std::log(2.0e-8)};
    double k = maxv(z / 1000, -9.0); int i = 0; while (i < 11 && k > Z[i + 1]) i++; double f = (k - Z[i]) / (Z[i + 1] - Z[i]); s.T = mixd(Tt[i], Tt[i + 1], f); s.p = std::exp(mixd(Lp[i], Lp[i + 1], f)); s.rho = s.p / (s.R * s.T);
    s.a = std::sqrt(s.g * s.R * s.T); s.mu = 1.37e-5 * std::pow(s.T / 273.0, 1.5) * (273.0 + 222.0) / (s.T + 222.0); return s;
}
// Venus: atmosfera de referencia internacional (VIRA, Seiff y otros 1985) hasta 100 km; mas arriba, ajuste a las densidades de frenado aerodinamico (orden de 1e-8 kg/m3 a 140 km).
// CO2 con 3.5 % de N2 (43.44 g/mol). Zc: compresibilidad del CO2 denso de abajo, para dar las densidades de la tabla.
static AirState airVenus(double z) {
    AirState s; s.R = 191.4; s.g = 1.26; if (z > 250000) return s; static const int N = 27; static const double Z[N] = {-3, 0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100, 120, 130, 150, 200, 250};
    static const double Tt[N] = {758.5, 735.3, 696.8, 658.2, 621.2, 580.7, 538.2, 496.9, 455.5, 417.6, 385.4, 350.5, 302.3, 262.8, 243.2, 229.8, 215.4, 197.1, 181, 169.4, 168.2, 175.4, 190, 195, 240, 285, 290}, Pb[N] = {110.3, 92.10, 66.65, 47.39, 33.04, 22.52, 14.93, 9.581, 5.917, 3.501, 1.979, 1.066, .5314, .2357, .09765, .0369, .01363, .00476, .00142, 3.736e-4, 1.016e-4, 2.66e-5, 1.7e-7, 1.87e-8, 6.9e-10, 9e-12, 9e-13}, Zc[N] = {1.017, 1.0100, 1.0021, .9973, .9942, .9937, .9948, .9925, .9935, .9946, .9963, .9969, .9975, .9983, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1.02, 1.08, 1.9, 2.3};
    double k = maxv(z / 1000, -3.0); int i = 0; while (i < N - 2 && k > Z[i + 1]) i++; double f = (k - Z[i]) / (Z[i + 1] - Z[i]); s.T = mixd(Tt[i], Tt[i + 1], f); s.R *= mixd(Zc[i], Zc[i + 1], f);
    if (std::fabs(Tt[i + 1] - Tt[i]) > .5) { double q = std::log(Pb[i + 1] / Pb[i]) / std::log(Tt[i + 1] / Tt[i]); s.p = 1e5 * Pb[i] * std::pow(s.T / Tt[i], q); } else s.p = 1e5 * std::exp(mixd(std::log(Pb[i]), std::log(Pb[i + 1]), f)); // politropica entre filas: sigue el equilibrio hidrostatico
    s.rho = s.p / (s.R * s.T); s.g = remap(s.T, 170., 750., 1.36, 1.19); s.a = std::sqrt(s.g * s.R * s.T); s.mu = 1.37e-5 * std::pow(s.T / 273.0, 1.5) * (273.0 + 222.0) / (s.T + 222.0); return s;
}
AirState airAt(BodyId b, double alt) { return b == EARTH ? airEarth(alt) : b == MARS ? airMars(alt) : b == VENUS ? airVenus(alt) : AirState{}; }
double airDensity(BodyId b, double alt) { return airAt(b, alt).rho; }
dvec3 windAt(BodyId b, double alt, double t, double clima, double dir) {
    if (b == VENUS) { if (alt > 120000) return {}; double z = maxv(alt, 1.), V = .6 + 1.2 * clima + 98 * smoothstep(4000., 66000., z) * (1 - smoothstep(75000., 110000., z)); double gg = (.05 + .1 * clima) * V, L = 60 + z * .1, a = noise2(t * V / L * .7, z / L, 11), c = noise2(t * V / L * .8 + 50, z / L, 14); return {-V + gg * a, gg * c * .8, gg * noise2(t * V / L + 90, z / L, 16) * .5 * saturate(z / 60.)}; } // superrotacion hacia el oeste
    if (b != EARTH && b != MARS) return {}; double top = b == EARTH ? 60000 : 70000; if (alt > top) return {};
    double z = maxv(alt, 0.5), ref = b == EARTH ? 1.0 + 11.0 * clima : 3.0 + 18.0 * clima; // a 10 m
    double cl = z < 400 ? std::pow(maxv(z, 0.4) / 10.0, 0.16) : std::pow(40.0, 0.16) * (1 + (z - 400) / 9000.0); double jet = b == EARTH ? (14 + 26 * clima) * std::exp(-std::pow((z - 11500) / 4200, 2)) : (20 + 30 * clima) * std::exp(-std::pow((z - 45000) / 16000, 2));
    double V = ref * cl * std::exp(-std::pow(z / (b == EARTH ? 38000.0 : 60000.0), 4)) + jet; double giro = dir + 0.35 * std::sin(z / 5200.0 + 1.7) + 0.12 * noise2(t / 260.0, z / 900.0, 71);
    double gu = (0.10 + 0.22 * clima) * V * std::exp(-z / 6000.0), L = 30 + z * 0.12; // turbulencia: escala crece con la altura
    double g1 = noise2(t * V / L * 0.7, z / L, 11) + 0.5 * noise2(t * V / L * 1.9, z / L * 2.1, 12) + 0.25 * noise2(t * V / L * 4.7, z / L * 4.0, 13), g2 = noise2(t * V / L * 0.7 + 50, z / L, 14) + 0.5 * noise2(t * V / L * 2.1 + 9, z / L * 2, 15), g3 = noise2(t * V / L * 1.1 + 90, z / L, 16);
    double W = V + gu * g1 * 1.8; return {W * std::cos(giro) - gu * g2 * 1.4 * std::sin(giro), W * std::sin(giro) + gu * g2 * 1.4 * std::cos(giro), gu * g3 * 0.8 * saturate(z / 60.0)};
}

// ---------- Calendario ----------
static i64 civilDays(int y, int m, int d) { y -= m <= 2; i64 era = (y >= 0 ? y : y - 399) / 400; u32 yoe = (u32)(y - era * 400), doy = (153 * (u32)(m + (m > 2 ? -3 : 9)) + 2) / 5 + (u32)d - 1, doe = yoe * 365 + yoe / 4 - yoe / 100 + doy; return era * 146097 + (i64)doe - 719468; }
static const i64 J2000D = 10957; // dias entre 1970-01-01 y 2000-01-01
double dateToTime(const Date& d) { return (double)(civilDays(d.y, d.mo, d.d) - J2000D) * DAY - 43200.0 + d.h * 3600.0 + d.mi * 60.0 + d.s; }
Date timeToDate(double t) {
    double u = t + 43200.0; i64 z = (i64)std::floor(u / DAY); double r = u - (double)z * DAY; z += J2000D + 719468; i64 era = (z >= 0 ? z : z - 146096) / 146097; u32 doe = (u32)(z - era * 146097), yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365; i64 y = (i64)yoe + era * 400; u32 doy = doe - (365 * yoe + yoe / 4 - yoe / 100), mp = (5 * doy + 2) / 153;
    Date o; o.d = (int)(doy - (153 * mp + 2) / 5 + 1); o.mo = (int)(mp < 10 ? mp + 3 : mp - 9); o.y = (int)(y + (o.mo <= 2)); o.h = (int)(r / 3600); r -= o.h * 3600.0; o.mi = (int)(r / 60); o.s = r - o.mi * 60.0; return o;
}
std::string dateStr(double t, bool secs) { Date d = timeToDate(t); return secs ? strf("%04d-%02d-%02d %02d:%02d:%02d", d.y, d.mo, d.d, d.h, d.mi, (int)d.s) : strf("%04d-%02d-%02d %02d:%02d", d.y, d.mo, d.d, d.h, d.mi); }

} // namespace ig

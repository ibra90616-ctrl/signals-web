#include "sim/terrain.h"
#include "stb/stb_image.h"

namespace ig {

Terrain& Terrain::get() { static Terrain t; return t; }

int Terrain::face(const dvec3& d, double& s, double& t) {
    double ax = std::fabs(d.x), ay = std::fabs(d.y), az = std::fabs(d.z);
    if (ax >= ay && ax >= az) { if (d.x > 0) { s = -d.z / ax; t = -d.y / ax; return 0; } s = d.z / ax; t = -d.y / ax; return 1; }
    if (ay >= az) { if (d.y > 0) { s = d.x / ay; t = d.z / ay; return 2; } s = d.x / ay; t = -d.z / ay; return 3; }
    if (d.z > 0) { s = d.x / az; t = -d.y / az; return 4; } s = -d.x / az; t = -d.y / az; return 5;
}
// Proyecta sobre una cara dada (admite salirse un poco del borde). Falso si esta detras.
static bool onFace(int f, const dvec3& d, double& s, double& t) {
    double m; switch (f) { case 0: m = d.x; s = -d.z; t = -d.y; break; case 1: m = -d.x; s = d.z; t = -d.y; break; case 2: m = d.y; s = d.x; t = d.z; break; case 3: m = -d.y; s = d.x; t = -d.z; break; case 4: m = d.z; s = d.x; t = -d.y; break; default: m = -d.z; s = -d.x; t = -d.y; }
    if (m < 0.3) return false; s /= m; t /= m; return true;
}
dvec3 Terrain::dirOf(int f, double s, double t) {
    dvec3 d; switch (f) { case 0: d = {1, -t, -s}; break; case 1: d = {-1, -t, s}; break; case 2: d = {s, 1, t}; break; case 3: d = {s, -1, -t}; break; case 4: d = {s, -t, 1}; break; default: d = {-s, -t, -1}; }
    return normalize(d);
}

bool Terrain::load(BodyId b) {
    if (b == SUN) return false; static std::mutex mx; std::lock_guard<std::mutex> lk(mx); Data& D = d_[b]; if (D.n) return true; double t0 = nowSeconds();   // el mapa carga relieves desde otro hilo
   
    std::vector<u8> buf; if (!fs::read(fs::data(strf("planetas/%s_h.bin", body(b).key)), buf) || buf.size() < 24 || memcmp(buf.data(), "IGHT", 4)) { LOGE("falta el relieve de %s", body(b).key); return false; }
    int n, bo; memcpy(&n, &buf[4], 4); memcpy(&bo, &buf[8], 4); memcpy(&D.lo, &buf[12], 4); memcpy(&D.step, &buf[16], 4); int m = n; n = m - 2 * bo; D.border = bo; D.m = m;
    size_t off[6], len[6], p = 20; for (int i = 0; i < 6; i++) { u32 l; memcpy(&l, &buf[p], 4); off[i] = p + 4; len[i] = l; p += 4 + l; }
    std::atomic<bool> ok{true}; size_t N = (size_t)m * m;
    Jobs::get().parallelFor(6, 1, [&](int a, int z) { for (int i = a; i < z; i++) {
        std::vector<u8> t(N * 2); if (!inflateZlib(&buf[off[i]], len[i], t.data(), t.size())) { ok = false; continue; } auto& F = D.f[i]; F.resize(N); const u8 *lo = t.data(), *hi = lo + N;
        for (int y = 0; y < m; y++) { u16* r = &F[(size_t)y * m]; const u16* u = y ? r - m : nullptr; for (int x = 0; x < m; x++) { size_t k = (size_t)y * m + x; u16 z16 = (u16)(lo[k] | (hi[k] << 8)), res = (u16)((z16 >> 1) ^ (u16)-(i16)(z16 & 1)); u16 pr = y == 0 ? (x == 0 ? 0 : r[x - 1]) : x == 0 ? u[0] : (u16)(r[x - 1] + u[x] - u[x - 1]); r[x] = (u16)(pr + res); } }
    } });
    if (!ok) { LOGE("relieve de %s danado", body(b).key); return false; }
    if (b == EARTH && w_.empty()) {
        std::vector<u8> wb; if (fs::read(fs::data("planetas/tierra_w.png"), wb)) { int w, h, c; u8* px = stbi_load_from_memory(wb.data(), (int)wb.size(), &w, &h, &c, 1); if (px) { wn_ = w; w_.assign(px, px + (size_t)w * h); stbi_image_free(px); } }
    }
    loadInsets(b); D.n = n; LOGI("relieve de %s: %d px por cara, %d recortes (%.2f s)", body(b).key, n, (int)D.ins.size(), nowSeconds() - t0); return true;
}

static inline void crw(double f, double* w) { double f2 = f * f, f3 = f2 * f; w[0] = -0.5 * f3 + f2 - 0.5 * f; w[1] = 1.5 * f3 - 2.5 * f2 + 1; w[2] = -1.5 * f3 + 2 * f2 + 0.5 * f; w[3] = 0.5 * f3 - 0.5 * f2; }
double Terrain::base(const Data& D, int f, double s, double t, double* rel) const {
    double x = (s + 1) * 0.5 * D.n - 0.5 + D.border, y = (t + 1) * 0.5 * D.n - 0.5 + D.border; int ix = clampv((int)std::floor(x), 1, D.m - 3), iy = clampv((int)std::floor(y), 1, D.m - 3);
    double wx[4], wy[4]; crw(x - ix, wx); crw(y - iy, wy); double h = 0; const u16* F = D.f[f].data() + (size_t)(iy - 1) * D.m + (ix - 1);
    for (int j = 0; j < 4; j++) { const u16* r = F + (size_t)j * D.m; h += wy[j] * (wx[0] * r[0] + wx[1] * r[1] + wx[2] * r[2] + wx[3] * r[3]); }
    if (rel) { // aspereza local: desnivel en 3x3 alrededor de cada uno de los cuatro nodos vecinos, interpolado. Tiene que ser continua: multiplica al detalle, y un salto entre pixeles seria un escalon en el suelo.
        double fx = saturate(x - ix), fy = saturate(y - iy), q[4]; for (int k = 0; k < 4; k++) { const u16* r = F + (size_t)(k >> 1) * D.m + (k & 1); int mn = 65535, mx = 0; for (int j = 0; j < 3; j++, r += D.m) for (int i = 0; i < 3; i++) { int v = r[i]; mn = v < mn ? v : mn; mx = v > mx ? v : mx; } q[k] = mx - mn; }
        *rel = 1.5 * D.step * mixd(mixd(q[0], q[1], fx), mixd(q[2], q[3], fx), fy); }
    return D.lo + h * D.step;
}
double Terrain::waterBase(const dvec3& dir) const {
    if (w_.empty()) return 0; double s, t; int f = face(dir, s, t); double x = (s + 1) * 0.5 * wn_ - 0.5, y = (t + 1) * 0.5 * wn_ - 0.5; int ix = clampv((int)std::floor(x), 0, wn_ - 2), iy = clampv((int)std::floor(y), 0, wn_ - 2); double fx = saturate(x - ix), fy = saturate(y - iy);
    const u8* p = &w_[((size_t)f * wn_ + iy) * wn_ + ix]; return (mixd(mixd(p[0], p[1], fx), mixd(p[wn_], p[wn_ + 1], fx), fy)) / 255.0;
}
// Crateres: una celda por escala y dos capas desplazadas. El centro se elige para que el crater entero quepa en la celda.
// dd: profundidad respecto del radio; al: estiramiento a lo largo de 'eje' (los secundarios caen rasantes y quedan alargados).
// Las celdas del cubo miden menos que en el centro de la cara (hasta 0.71): 'metrica' da el ancho y el alto utiles en ese punto, para que nada se corte en el borde de su celda.
static void metrica(double s, double t, double& ms, double& mt) { double a = 1 + s * s, b = 1 + t * t, n = a + t * t, sn = std::sqrt(maxv(0.0, 1 - s * s * t * t / (a * b))); ms = a * std::sqrt(b) / n * sn; mt = b * std::sqrt(a) / n * sn; }
static double craters(const dvec3& dir, double R, double size, double dens, double degr, u32 seed, double dd = 0.40, double al = 1, const dvec3& eje = {}) {
    double s, t; int f = Terrain::face(dir, s, t); double arc = R * PI / 2; double h = 0; double as = std::atan(s) * (4 / PI), at = std::atan(t) * (4 / PI), ms, mt; metrica(s, t, ms, mt);
    for (int L = 0; L < 2; L++) {
        double k = std::floor(arc / (size * 3.0)); if (k < 1) k = 1; double off = L ? 0.5 : 0.0; double gx = (as * 0.5 + 0.5) * k + off, gy = (at * 0.5 + 0.5) * k + off; double cx = std::floor(gx), cy = std::floor(gy);
        u32 q = hash3((i32)cx, (i32)cy, f * 2 + L, seed); if (hash01(q) > dens) continue; double r1 = hash01(q * 2654435761u), r2 = hash01(q * 1597334677u + 77u), r3 = hash01((q ^ 0x5bd1e995u) * 3266489917u), r4 = hash01((q ^ 0x1b873593u) * 668265263u);
        double rad = minv(size * 0.5 * (0.35 + 0.65 * r3 * r3), 0.45 * 3 * size * minv(ms, mt) / (1.9 * al)), m = rad * 1.9 * al / (size * 3.0); double px = cx + m / ms + (1 - 2 * m / ms) * r1, py = cy + m / mt + (1 - 2 * m / mt) * r2;
        double a = ((px - off) / k * 2 - 1), b = ((py - off) / k * 2 - 1); if (std::fabs(a) > 1.02 || std::fabs(b) > 1.02) continue; dvec3 c = Terrain::dirOf(f, std::tan(a * PI / 4), std::tan(b * PI / 4)); dvec3 dq = dir - c; if (al > 1) { double e = dot(dq, eje); dq -= eje * (e * (1 - 1 / al)); } double x = length(dq) * R / rad; if (x > 1.9) continue;
        double fr = 1 - degr * r4, dep = rad * dd * fr, rim = dep * 0.1875; double in = (x * x - 1) * dep + rim; double fl = -dep * (0.62 + 0.2 * r1) + rim; in = maxv(in, fl); // piso plano
        double ou = rim / (x * x * x * x) * (1 - smoothstep(1.35, 1.9, x)); double w = smoothstep(0.90, 1.12, x); h += in * (1 - w) + ou * w;
    }
    return h;
}
// Losas de basalto (Venera): celdas de Voronoi de 2 m sobre las coordenadas de la cara, con periodo de 1024 m igual que en terreno.fs.glsl.
// Devuelve la altura de la placa (-0.5 .. 0.5) con los bordes redondeados y, en gr, la distancia al borde en metros.
static double slabs(const dvec3& dir, double R, double& gr) {
    double s, t; Terrain::face(dir, s, t); double u = (std::atan(s) * (4 / PI) + 1) * R * PI / 4 * .5, v = (std::atan(t) * (4 / PI) + 1) * R * PI / 4 * .5, fu = std::floor(u), fv = std::floor(v); double d1 = 9, d2 = 9, h1 = 0, h2 = 0;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) {
        i32 X = (i32)((i64)(fu + i) & 511), Y = (i32)((i64)(fv + j) & 511); u32 q = hash3(X, Y, 7, 4242); double ox = .1 + .8 * ((q & 1023) / 1023.), oy = .1 + .8 * ((q >> 10 & 1023) / 1023.), px = fu + i + ox - u, py = fv + j + oy - v, d = std::sqrt(px * px + py * py);
        u32 k = hash3(Y, X, 11, 4242); double h = (k & 1023) / 1023. - .5 - (px * ((k >> 10 & 1023) / 1023. - .5) + py * ((k >> 20 & 1023) / 1023. - .5)) * .55; if (d < d1) { d2 = d1; h2 = h1; d1 = d; h1 = h; } else if (d < d2) { d2 = d; h2 = h; }
    }
    gr = (d2 - d1) * 2; return mixd(h1, h2, .5 * (1 - smoothstep(0., .42, gr)));
}
// Mercurio: regolito viejo y muy golpeado. Mas crateres que la Luna y muchos secundarios: bajitos, alargados y en manchones; los chicos, gastados.
static double mercuryDetail(const dvec3& dir, const dvec3& p, double R, double rel, double tex, double lambda) {
    double out = 0, wl = tex, a = 6 + rel * 0.034; for (int o = 0; o < 12 && wl > lambda * 1.6; o++, wl *= 0.5) { out += a * noise3(p / wl, 1300u + (u32)o) * smoothstep(lambda * 1.6, lambda * 3.2, wl); a *= 0.45; }
    static const double S[] = {4600, 2300, 1150, 600, 310, 158, 80, 40, 20, 10.2, 5.1, 2.6, 1.3}, DD[] = {.36, .35, .33, .31, .28, .25, .22, .19, .165, .15, .14, .13, .12}; for (int i = 0; i < 13; i++) if (S[i] > lambda * 2.2) out += craters(dir, R, S[i], i < 3 ? 0.44 : i < 7 ? 0.52 : 0.55, 0.92, 5100u + (u32)i, DD[i]) * (i < 2 ? 0.8 : 0.72) * smoothstep(lambda * 2.2, lambda * 4.4, S[i]);
    if (lambda < 450) { // campos de secundarios
        double m = noise3(p / 14000.0, 1391) + .45 * noise3(p / 4300.0, 1392), k = smoothstep(-.02, .42, m); if (k > 0) {
            dvec3 g(noise3(p / 60000.0, 1393), noise3(p / 60000.0, 1394), noise3(p / 60000.0, 1395)), e = g - dir * dot(g, dir); double gl = length(e), al = 1 + .4 * smoothstep(.02, .22, gl); e = e / maxv(gl, 1e-9); // donde el campo se anula no hay alargamiento: el eje no puede girar de golpe
            static const double Q[] = {980, 520, 270, 140, 72, 37}; for (int i = 0; i < 6; i++) if (Q[i] > lambda * 2.2) out += craters(dir, R, Q[i], .80, 0.80, 5300u + (u32)i, .19, al, e) * k * .85 * smoothstep(lambda * 2.2, lambda * 4.4, Q[i]); } }
    if (lambda < 12) out += .10 * noise3(p / 11.0, 1396) + (lambda < 2 ? .022 * noise3(p / 1.9, 1397) : 0); return out;
}
// Venus: llanuras de basalto con arrugas, coladas escalonadas, escudos bajos, teselas en los macizos y losas partidas. No hay crateres chicos: el aire frena todo lo que mide menos de unos 30 m.
static double venusDetail(const dvec3& dir, const dvec3& p, double R, double rel, double h, double tex, double lambda) {
    double k = smoothstep(260.0, 1100.0, rel), out = 0, wl = tex * 1.05, a = 9 + rel * 0.055, prev = 1; // k: 0 llanura, 1 macizo de teselas
    for (int o = 0; o < 14 && wl > lambda * 1.6; o++, wl *= 0.5) { double n = noise3(p / wl, 2100u + (u32)o * 7u), r = 1 - std::fabs(n) * 1.8; r = r * r * prev; double v = mixd(n * 0.75, r - 0.42, k); prev = clampv(mixd(1.0, r * 1.5, k), 0.25, 1.1); out += a * v * smoothstep(lambda * 1.6, lambda * 3.2, wl); a *= k > 0.4 ? 0.46 : 0.40; }
    if (lambda < 900 && k < 1) { double w = noise3(p / 31000.0 + dvec3(noise3(p / 47000.0, 2201), noise3(p / 47000.0, 2202), 0) * .9, 2203), c = 1 - std::fabs(w) * 9; if (c > 0) out += (1 - k) * 62 * c * c * (3 - 2 * c) * (.45 + .55 * noise3(p / 9000.0, 2204)) * smoothstep(900.0, 350.0, lambda); } // arrugas de compresion: 1 a 2 km de ancho
    if (lambda < 160) { // coladas: escalones lobulados de 2 a 11 m
        double f = noise3(p / 12500.0, 2210) + .5 * noise3(p / 4700.0, 2211) + .24 * noise3(p / 1500.0, 2212) + .11 * noise3(p / 480.0, 2213) + (lambda < 60 ? .05 * noise3(p / 150.0, 2214) + .012 * noise3(p / 47.0, 2215) : 0); double q = f * 2.7, i = std::floor(q), e = q - i, an = clampv(.075 + lambda * .0016, .075, .4), H = 2 + 9 * hash01(hash3((i32)i, 3, 5, 2216)); double t = saturate(e / an); out += (1 - .8 * k) * (H * t * t * (3 - 2 * t) - H * e) * smoothstep(160.0, 60.0, lambda); }
    if (lambda < 700) { // escudos volcanicos bajos, algunos con boca en la cima
        if (k < 1) { static const double Q[] = {9000, 4200, 1900}; double s, t, ms, mt; int f = Terrain::face(dir, s, t); metrica(s, t, ms, mt); double as = std::atan(s) * (4 / PI), at = std::atan(t) * (4 / PI), arc = R * PI / 2; for (int i = 0; i < 3; i++) {
            double n = std::floor(arc / (Q[i] * 2.4)), gx = (as * .5 + .5) * n, gy = (at * .5 + .5) * n, cx = std::floor(gx), cy = std::floor(gy); u32 q = hash3((i32)cx, (i32)cy, f, 2230u + (u32)i); if (hash01(q) > .5) continue; double r1 = hash01(q * 2654435761u), r2 = hash01(q * 1597334677u + 77u), rad = Q[i] * .5 * (.45 + .55 * hash01(q * 668265263u)), b0 = rad / (Q[i] * 2.4 * ms), b1 = rad / (Q[i] * 2.4 * mt); dvec3 c = Terrain::dirOf(f, std::tan(((cx + b0 + (1 - 2 * b0) * r1) / n * 2 - 1) * PI / 4), std::tan(((cy + b1 + (1 - 2 * b1) * r2) / n * 2 - 1) * PI / 4));
            double x = length(dir - c) * R / rad; if (x >= 1 || hash01(q) > .5 * smoothstep(-.05, .35, noise3(c * R / 90000.0, 2220))) continue; double y = 1 - x * x, H = rad * (.045 + .05 * r1) * (1 - k); out += H * y * y; double pit = rad * .11, w = length(dir - c) * R / pit; if (r2 > .4 && w < 1.6) out -= H * .55 * (1 - smoothstep(.45, 1.15, w)); } } }
    if (lambda < 14) { // superficie tipo Venera: losas apenas inclinadas, con parches de tierra oscura entre medio
        double m = smoothstep(-.22, .12, noise3(p / 74.0, 2240) + .5 * noise3(p / 23.0, 2241)); out += .16 * noise3(p / 13.0, 2242) * smoothstep(14.0, 5.0, lambda); if (lambda < 1.4 && m > 0) { double gr, q = slabs(dir, R, gr); out += .20 * q * m * smoothstep(1.4, .75, lambda); } }
    return out;
}
double Terrain::detail(BodyId b, const dvec3& dir, double rel, double h, double lambda) const {
    double R = body(b).radius, tex = R * PI / 2 / 2048; dvec3 p = dir * R; double out = 0;
    if (b == EARTH) {
        double k = clampv(rel / 900.0, 0.0, 1.4), wl = tex * 1.1, a = rel * 0.075 * (0.35 + 0.65 * k), prev = 1; int o = 0; // cordilleras: crestas; llanuras: ondas suaves
        for (; wl > lambda * 1.6 && o < 14; o++, wl *= 0.5) { double w = smoothstep(lambda * 1.6, lambda * 3.2, wl); double n = noise3(p / wl, 900u + (u32)o * 13u); double r = 1 - std::fabs(n) * 1.8; r = r * r * prev; double v = mixd(n * 0.9, r - 0.42, saturate(k * 1.3)); prev = clampv(mixd(1.0, r * 1.5, saturate(k)), 0.25, 1.1); out += a * v * w; a *= k > 0.35 ? 0.47 : 0.42; }
        if (lambda < 60) out += 0.55 * noise3(p / 85.0, 51) * smoothstep(60.0, 20.0, lambda); if (lambda < 9) out += 0.07 * noise3(p / 9.0, 52); if (lambda < 2) out += 0.018 * noise3(p / 1.7, 53);
        return out;
    }
    if (b == MOON) {
        double und = 0, wl = tex, a = 7 + rel * 0.035; for (int o = 0; o < 11 && wl > lambda * 1.6; o++, wl *= 0.5) { und += a * noise3(p / wl, 300u + (u32)o) * smoothstep(lambda * 1.6, lambda * 3.2, wl); a *= 0.44; } out += und;
        static const double S[] = {2600, 1250, 640, 330, 160, 82, 41, 20, 10.5, 5.2, 2.6, 1.3}; for (int i = 0; i < 12; i++) if (S[i] > lambda * 2.2) out += craters(dir, R, S[i], i < 3 ? 0.34 : i < 7 ? 0.42 : 0.5, 0.88, 1700u + (u32)i) * (i < 2 ? 0.8 : 0.72) * smoothstep(lambda * 2.2, lambda * 4.4, S[i]);
        return out;
    }
    if (b == MERCURY) return mercuryDetail(dir, p, R, rel, tex, lambda);
    if (b == VENUS) return venusDetail(dir, p, R, rel, h, tex, lambda);
    double k = clampv(rel / 700.0, 0.0, 1.3), wl = tex, a = 5 + rel * 0.065, prev = 1; // Marte
    for (int o = 0; o < 13 && wl > lambda * 1.6; o++, wl *= 0.5) { double n = noise3(p / wl, 500u + (u32)o * 7u), r = 1 - std::fabs(n) * 1.8; r = r * r * prev; double v = mixd(n * 0.8, r - 0.42, saturate(k)); prev = clampv(mixd(1.0, r * 1.5, saturate(k)), 0.25, 1.1); out += a * v * smoothstep(lambda * 1.6, lambda * 3.2, wl); a *= 0.45; }
    static const double S[] = {3100, 1500, 720, 340, 150, 60, 24, 9, 4}; for (int i = 0; i < 9; i++) if (S[i] > lambda * 2.2) out += craters(dir, R, S[i], i < 4 ? 0.16 : 0.10, 0.93, 2700u + (u32)i) * 0.6 * smoothstep(lambda * 2.2, lambda * 4.4, S[i]);
    if (lambda < 12) { double z = noise3(p / 420.0, 77), m = smoothstep(0.05, 0.4, z) * (1 - saturate(k * 2)); if (m > 0) { dvec3 q = p; double ph = q.x * 0.71 + q.y * 0.53 + q.z * 0.46 + 14 * noise3(p / 60.0, 78); double w = 0.5 + 0.5 * std::sin(ph * TAU / 23.0); out += m * 0.75 * (w * w * w - 0.3); if (lambda < 0.8) out += m * 0.05 * std::sin(ph * TAU / 1.9 + 3 * noise3(p / 5.0, 79)); } }
    return out;
}
double Terrain::flatMask(BodyId b, const dvec3& dir) const { double m = 0, R = body(b).radius; for (auto& z : d_[b].flat) { double d = length(dir - z.dir) * R; if (d < z.r2) m = maxv(m, 1 - smoothstep(z.r1, z.r2, d)); } return m; }
static bool inside(const Inset& I, const dvec3& dir, double R, double& e, double& n, double& m) { dvec3 q = dir - I.dir; if (length2(q) * R * R > I.half * I.half * 2.1) return false; e = dot(q, I.enu.c[0]) * R; n = dot(q, I.enu.c[1]) * R; m = maxv(std::fabs(e), std::fabs(n)); return m < I.half; }
static double insetH(const Inset& I, double e, double n) {
    double x = (e / I.half * 0.5 + 0.5) * (I.n - 1), y = (n / I.half * 0.5 + 0.5) * (I.n - 1); int ix = clampv((int)x, 1, I.n - 3), iy = clampv((int)y, 1, I.n - 3); double wx[4], wy[4]; crw(x - ix, wx); crw(y - iy, wy); double v = 0; for (int j = 0; j < 4; j++) { const float* r = &I.h[(size_t)(iy - 1 + j) * I.n + ix - 1]; v += wy[j] * (wx[0] * r[0] + wx[1] * r[1] + wx[2] * r[2] + wx[3] * r[3]); } return v; }
double Terrain::water(const dvec3& dir) const { // en los recortes manda su propia costa
    double w = waterBase(dir), R = body(EARTH).radius; for (auto& I : d_[EARTH].ins) { double e, n, m; if (inside(I, dir, R, e, n, m)) w = mixd(w, insetH(I, e, n) < 0 ? 1 : 0, 1 - smoothstep(I.half - I.fade, I.half, m)); } return w;
}
void Terrain::setColor(BodyId b, int n, const std::vector<u8>& rgb) { Data& D = d_[b]; if (D.cn) return; D.col = rgb; D.cn = n; ver_++; }
bool Terrain::color(BodyId b, const dvec3& dir, vec3& c) const {
    static const std::vector<float> G = [] { std::vector<float> g(256); for (int i = 0; i < 256; i++) g[(size_t)i] = srgbToLin(i / 255.f); return g; }(); const Data& D = d_[b]; double R = body(b).radius;
    auto bil = [&](const u8* p, int n, double x, double y) { int ix = clampv((int)std::floor(x), 0, n - 2), iy = clampv((int)std::floor(y), 0, n - 2); float fx = (float)saturate(x - ix), fy = (float)saturate(y - iy); vec3 o; for (int k = 0; k < 3; k++) { const u8* a = p + ((size_t)iy * n + ix) * 3 + k; const u8* q = a + (size_t)n * 3; float u = G[a[0]] + (G[a[3]] - G[a[0]]) * fx, v = G[q[0]] + (G[q[3]] - G[q[0]]) * fx; o[k] = u + (v - u) * fy; } return o; };
    if (D.cn) { double s, t; int f = face(dir, s, t), n = D.cn; c = bil(&D.col[(size_t)f * n * n * 3], n, (s * .5 + .5) * n - .5, (t * .5 + .5) * n - .5); }
    for (auto& I : D.ins) { double e, n, m; if (!I.cn || !inside(I, dir, R, e, n, m)) continue; float w = (float)(1 - smoothstep(I.half - I.fade, I.half, m)); c = c + (bil(I.rgb.data(), I.cn, (e / I.half * .5 + .5) * I.cn - .5, (n / I.half * .5 + .5) * I.cn - .5) - c) * w; return w > .5f; } return false;
}
double Terrain::height(BodyId b, const dvec3& dir, double lambda) const {
    const Data& D = d_[b]; if (!D.n) return 0; double s, t, rel, R = body(b).radius; int f = face(dir, s, t); double h = base(D, f, s, t, &rel);
    double dl = 5.0 / D.n; if (maxv(std::fabs(s), std::fabs(t)) > 1 - dl) { // cose las caras del cubo
        double sw = 0, sh = 0, sr = 0; for (int g = 0; g < 6; g++) { double a, c, r; if (!onFace(g, dir, a, c)) continue; double w = saturate((1 + dl - maxv(std::fabs(a), std::fabs(c))) / (2 * dl)); if (w <= 0) continue; sh += w * (g == f ? h : base(D, g, a, c, &r)); sr += w * (g == f ? rel : r); sw += w; } h = sh / sw; rel = sr / sw; }
    if (b == EARTH && !w_.empty()) { // costa y lagos coherentes con la mascara de agua
        double w = waterBase(dir); if (h < 250) { if (w > 0.5) h = minv(h, -0.6 - (w - 0.5) * 14); else if (h < 1.2) h = mixd(1.2 + (0.5 - w) * 3.0, h < 0.2 ? 0.8 : h, w < 0.02 && h < -1 ? 1.0 : 0.35); }
        double lnd = 1 - smoothstep(0.35, 0.6, w); h += detail(b, dir, rel * lnd, h, lambda) * (lnd * 0.96 + 0.04);
    } else h += detail(b, dir, rel, h, lambda);
    for (auto& I : D.ins) { double e, n, m; if (!inside(I, dir, R, e, n, m)) continue; double v = insetH(I, e, n);
        dvec3 pp = dir * R; if (lambda < 40) v += 0.35 * noise3(pp / 48.0, 61); if (lambda < 6) v += 0.05 * noise3(pp / 7.0, 62); h = mixd(h, v, 1 - smoothstep(I.half - I.fade, I.half, m)); }
    for (auto& z : D.flat) { double d = length(dir - z.dir) * R; if (d < z.r2) h = mixd(h, z.h, 1 - smoothstep(z.r1, z.r2, d)); }
    return h;
}
double Terrain::surfaceAlt(BodyId b, const dvec3& dir) const { double h = height(b, dir, 1.0); return b == EARTH && h < 0 && water(dir) > 0.25 ? 0.0 : h; }
Ground Terrain::ground(BodyId b, const dvec3& dir) const {
    Ground g; double R = body(b).radius; g.bottom = height(b, dir, 0.6); g.h = g.bottom; g.water = b == EARTH && g.bottom < 0 && water(dir) > 0.25; if (g.water) { g.h = 0; g.n = dir; return g; }
    dmat3 m = enuBasis(dir); double e = 0.8, hx = height(b, normalize(dir + m.c[0] * (e / R)), 0.6), hy = height(b, normalize(dir + m.c[1] * (e / R)), 0.6); g.n = normalize(m.c[2] - m.c[0] * ((hx - g.bottom) / e) - m.c[1] * ((hy - g.bottom) / e)); return g;
}
void Terrain::addFlat(BodyId b, double lat, double lon, double r1, double r2, double h) { FlatZone z; z.dir = geoDir(lat, lon); z.r1 = r1; z.r2 = r2; z.h = std::isnan(h) ? height(b, z.dir, 60) : h; if (b == EARTH && std::isnan(h) && z.h < 1.5) z.h = 1.5; if (!d_[b].flat.add(z)) { LOGW("demasiadas zonas planas en %s", body(b).key); return; } ver_++; }
// Recortes: "IGIN", n, medio lado (m), borde de transicion (m), minimo, paso; luego zlib de u16 en dos planos con delta por fila. Al lado, <archivo sin .bin>.jpg con la foto aerea (fila 0 al sur).
bool Terrain::addInset(BodyId b, const std::string& file, double lat, double lon) {
    std::vector<u8> buf; if (!fs::read(fs::data("lugares/" + file), buf) || buf.size() < 32 || memcmp(buf.data(), "IGIN", 4)) return false; Inset I; float half, fade, lo, st; memcpy(&I.n, &buf[4], 4); memcpy(&half, &buf[8], 4); memcpy(&fade, &buf[12], 4); memcpy(&lo, &buf[16], 4); memcpy(&st, &buf[20], 4); if (I.n < 8 || I.n > 8192) return false;
    size_t N = (size_t)I.n * I.n; std::vector<u8> t(N * 2); if (!inflateZlib(&buf[24], buf.size() - 24, t.data(), t.size())) return false; I.h.resize(N); for (int y = 0; y < I.n; y++) { u16 a = 0; for (int x = 0; x < I.n; x++) { size_t k = (size_t)y * I.n + x; a = (u16)(a + (u16)(t[k] | (t[k + N] << 8))); I.h[k] = lo + a * st; } }
    I.name = file.substr(0, file.rfind('.')); if (fs::read(fs::data("lugares/" + I.name + ".jpg"), buf)) { int w, h, c; u8* px = stbi_load_from_memory(buf.data(), (int)buf.size(), &w, &h, &c, 3); if (px && w == h) { I.cn = w; I.rgb.assign(px, px + (size_t)w * h * 3); } if (px) stbi_image_free(px); }
    I.half = half; I.fade = fade; I.dir = geoDir(lat, lon); I.enu = enuBasis(I.dir); d_[b].ins.push_back(std::move(I)); ver_++; return true;
}
void Terrain::loadInsets(BodyId b) { std::string txt, err; Json j; if (!fs::readText(fs::data("lugares/recortes.json"), txt) || !Json::parse(txt, j, &err)) return; for (auto& k : j["recortes"].arr()) if (k["cuerpo"].i() == (int)b && !addInset(b, k["archivo"].str(), k["lat"].num() * DEG, k["lon"].num() * DEG)) LOGW("recorte de terreno danado o ausente: %s", k["archivo"].str().c_str()); }

} // namespace ig

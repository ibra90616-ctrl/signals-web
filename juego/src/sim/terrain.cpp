#include "sim/terrain.h"
#include "sim/mundo.h"
#include "sim/satelite.h"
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

// Formato de onda.py: 'IGHO', puntos por cara y seis flujos. El borde de cada cara (para interpolar sin mirar a las vecinas) se arma aca.
bool Terrain::loadWave(Data& D, const std::vector<u8>& buf, int& n) {
    memcpy(&n, &buf[4], 4); if (n < 64 || n > 8192 || (n & (n - 1))) return false; size_t off[6], len[6], p = 8; for (int i = 0; i < 6; i++) { u32 l; if (p + 4 > buf.size()) return false; memcpy(&l, &buf[p], 4); off[i] = p + 4; len[i] = l; p += 4 + (size_t)l; if (p > buf.size()) return false; }
    std::vector<float> H[6]; std::atomic<bool> ok{true}; float lo[6], hi[6]; Jobs::get().parallelFor(6, 1, [&](int a, int z) { for (int i = a; i < z; i++) { if (!leeOnda(&buf[off[i]], len[i], n, H[i])) { ok = false; continue; } lo[i] = hi[i] = H[i][0]; for (float v : H[i]) { lo[i] = minv(lo[i], v); hi[i] = maxv(hi[i], v); } } }); if (!ok) return false;
    const int bo = 4, m = n + 2 * bo; D.border = bo; D.m = m; D.lo = std::floor(*std::min_element(lo, lo + 6)); D.step = maxv(.5f, (*std::max_element(hi, hi + 6) - D.lo) / 65000.f);
    Jobs::get().parallelFor(6, 1, [&](int a, int z) { for (int f = a; f < z; f++) { auto& F = D.f[f]; F.resize((size_t)m * m); for (int y = 0; y < m; y++) for (int x = 0; x < m; x++) { double v; int i = x - bo, j = y - bo; if (i >= 0 && j >= 0 && i < n && j < n) v = H[f][(size_t)j * n + i]; else {
        double s, t; int g = face(dirOf(f, (i + .5) / n * 2 - 1, (j + .5) / n * 2 - 1), s, t); double u = clampv((s + 1) * .5 * n - .5, 0., n - 1.001), w = clampv((t + 1) * .5 * n - .5, 0., n - 1.001); int k = (int)u, l = (int)w; const float* q = &H[g][(size_t)l * n + k]; v = mixd(mixd(q[0], q[1], u - k), mixd(q[n], q[n + 1], u - k), w - l); }
        F[(size_t)y * m + x] = (u16)clampv((v - D.lo) / D.step + .5, 0., 65535.); } } }); return true;
}
bool Terrain::load(BodyId b) {
    if (b == SUN) return false; static std::mutex mx; std::lock_guard<std::mutex> lk(mx); Data& D = d_[b]; if (D.n) return true; double t0 = nowSeconds();   // el mapa carga relieves desde otro hilo
   
    std::vector<u8> buf; if (!fs::read(fs::data(strf("planetas/%s_h.bin", body(b).key)), buf) || buf.size() < 48 || (memcmp(buf.data(), "IGHT", 4) && memcmp(buf.data(), "IGHO", 4))) { LOGE("falta el relieve de %s", body(b).key); return false; }
    int n = 0; if (buf[3] == 'O') { if (!loadWave(D, buf, n)) { LOGE("relieve de %s danado", body(b).key); return false; } } else {
    int bo; memcpy(&n, &buf[4], 4); memcpy(&bo, &buf[8], 4); memcpy(&D.lo, &buf[12], 4); memcpy(&D.step, &buf[16], 4); int m = n; n = m - 2 * bo; D.border = bo; D.m = m;
    size_t off[6], len[6], p = 20; for (int i = 0; i < 6; i++) { u32 l; memcpy(&l, &buf[p], 4); off[i] = p + 4; len[i] = l; p += 4 + l; }
    std::atomic<bool> ok{true}; size_t N = (size_t)m * m;
    Jobs::get().parallelFor(6, 1, [&](int a, int z) { for (int i = a; i < z; i++) {
        std::vector<u8> t(N * 2); if (!inflateZlib(&buf[off[i]], len[i], t.data(), t.size())) { ok = false; continue; } auto& F = D.f[i]; F.resize(N); const u8 *lo = t.data(), *hi = lo + N;
        for (int y = 0; y < m; y++) { u16* r = &F[(size_t)y * m]; const u16* u = y ? r - m : nullptr; for (int x = 0; x < m; x++) { size_t k = (size_t)y * m + x; u16 z16 = (u16)(lo[k] | (hi[k] << 8)), res = (u16)((z16 >> 1) ^ (u16)-(i16)(z16 & 1)); u16 pr = y == 0 ? (x == 0 ? 0 : r[x - 1]) : x == 0 ? u[0] : (u16)(r[x - 1] + u[x] - u[x - 1]); r[x] = (u16)(pr + res); } }
    } });
    if (!ok) { LOGE("relieve de %s danado", body(b).key); return false; } }
    if (b == EARTH && !wn_) { loadWater(); loadCrops(); }
    loadInsets(b); D.n = n; if (b == EARTH) loadSoil(); LOGI("relieve de %s: %d px por cara, %d recortes (%.2f s)", body(b).key, n, (int)D.ins.size(), nowSeconds() - t0); return true;
}

static inline void crw(double f, double* w) { double f2 = f * f, f3 = f2 * f; w[0] = -0.5 * f3 + f2 - 0.5 * f; w[1] = 1.5 * f3 - 2.5 * f2 + 1; w[2] = -1.5 * f3 + 2 * f2 + 0.5 * f; w[3] = 0.5 * f3 - 0.5 * f2; }
double Terrain::base(const Data& D, int f, double s, double t, double* rel) const {
    double x = (s + 1) * 0.5 * D.n - 0.5 + D.border, y = (t + 1) * 0.5 * D.n - 0.5 + D.border; const int e = maxv(1, D.n / 2048), ix = clampv((int)std::floor(x), e, D.m - 2 - e), iy = clampv((int)std::floor(y), e, D.m - 2 - e);   // e: la aspereza se mide siempre sobre unos 10 km
    double wx[4], wy[4]; crw(x - ix, wx); crw(y - iy, wy); double h = 0; const u16* F = D.f[f].data() + (size_t)(iy - 1) * D.m + (ix - 1);
    for (int j = 0; j < 4; j++) { const u16* r = F + (size_t)j * D.m; h += wy[j] * (wx[0] * r[0] + wx[1] * r[1] + wx[2] * r[2] + wx[3] * r[3]); }
    if (rel) { // aspereza local: desnivel en 3x3 alrededor de cada uno de los cuatro nodos vecinos, interpolado. Tiene que ser continua: multiplica al detalle, y un salto entre pixeles seria un escalon en el suelo.
        double fx = saturate(x - ix), fy = saturate(y - iy), q[4]; for (int k = 0; k < 4; k++) { const u16* r = F + (size_t)((k >> 1) + 1) * D.m + (k & 1) + 1; int mn = 65535, mx = 0; for (int j = -e; j <= e; j += e) for (int i = -e; i <= e; i += e) { int v = r[(ptrdiff_t)j * D.m + i]; mn = v < mn ? v : mn; mx = v > mx ? v : mx; } q[k] = mx - mn; }
        *rel = 1.5 * D.step * mixd(mixd(q[0], q[1], fx), mixd(q[2], q[3], fx), fy); }
    return D.lo + h * D.step;
}
// Agua: que parte de cada punto del mapa es mar o lago (satelite). Casi todo es agua o tierra parejas: se guarda en cuadros de 32 x 32 y los parejos ocupan un solo numero.
void Terrain::loadWater() {
    std::vector<u8> b; if (!fs::read(fs::data("planetas/tierra_agua.igf"), b)) { LOGE("falta planetas/tierra_agua.igf"); return; } int n = 0;
    for (int f = 0; f < 6; f++) { Fotos F; if (!leeFotos(b, F, f) || F.canales != 1) { LOGE("planetas/tierra_agua.igf danado"); w_.clear(); wi_.clear(); return; } n = F.n; const int m = n / 32; if (!f) wi_.assign((size_t)6 * m * m, 0);
        for (int j = 0; j < m; j++) for (int i = 0; i < m; i++) { const u8* p = &F.px[(size_t)j * 32 * n + (size_t)i * 32]; int lo = 255, hi = 0; for (int y = 0; y < 32; y++) for (int x = 0; x < 32; x++) { const int v = p[(size_t)y * n + x]; lo = minv(lo, v); hi = maxv(hi, v); } u32& k = wi_[((size_t)f * m + j) * m + i];
            if (hi < 14) k = 0; else if (lo > 241) k = 255; else { k = 256 + (u32)(w_.size() / 1024); for (int y = 0; y < 32; y++) w_.insert(w_.end(), p + (size_t)y * n, p + (size_t)y * n + 32); } } }
    wn_ = n;
}
// La costa entre punto y punto del mapa: recortada donde el terreno es aspero, lisa donde es llano y arenoso. La misma cuenta esta en costa.glsl.
double Terrain::waterBase(const dvec3& dir, double rel) const {
    if (!wn_) return 0; double s, t; int f = face(dir, s, t); double x = (s + 1) * 0.5 * wn_ - 0.5, y = (t + 1) * 0.5 * wn_ - 0.5; int ix = clampv((int)std::floor(x), 0, wn_ - 2), iy = clampv((int)std::floor(y), 0, wn_ - 2); double fx = saturate(x - ix), fy = saturate(y - iy);
    double w = mixd(mixd(waterAt(f, ix, iy), waterAt(f, ix + 1, iy), fx), mixd(waterAt(f, ix, iy + 1), waterAt(f, ix + 1, iy + 1), fx), fy) / 255.0; if (w < .04 || w > .96) return w;
    double n = 0, a = 1, wl = 2600; const dvec3 p = dir * body(EARTH).radius; for (int o = 0; o < 4; o++, wl *= .5, a *= .55) n += a * noise3(p / wl, 1500u + (u32)o); return saturate(w + n * 4 * w * (1 - w) * (.06 + .22 * smoothstep(8., 160., rel)));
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
void Terrain::demFace(BodyId b, int f, int y0, int y1, float* o) const { const Data& D = d_[b]; for (int y = y0; y < y1; y++) for (int x = -1; x <= D.n; x++) *o++ = D.lo + D.step * D.f[f][(size_t)(y + D.border) * D.m + (size_t)(x + D.border)]; }

// ---- Detalle real del suelo ----
// Misma cuenta que mosaico() y uvCelda() en mosaico.glsl: si se cambia una, cambia la otra.
struct Celda { dvec3 u, v; double w, du, dv; int t; };
static void pcg3(u32* v) { for (int i = 0; i < 3; i++) v[i] = v[i] * 1664525u + 1013904223u; v[0] += v[1] * v[2]; v[1] += v[2] * v[0]; v[2] += v[0] * v[1]; for (int i = 0; i < 3; i++) v[i] ^= v[i] >> 16; v[0] += v[1] * v[2]; v[1] += v[2] * v[0]; v[2] += v[0] * v[1]; }
static void mosaico(const Suelo& S, const dvec3& d, Celda k[3]) {
    static const int UV[4][2][9] = {{{0, 1, 0, 0, 0, 1, 1, 0, 0}, {0, 0, 1, 1, 0, 0, 0, 1, 0}}, {{0, 1, 0, 0, -1, 0, 0, 0, 1}, {0, 0, 1, 0, 0, 1, 1, 0, 0}}, {{0, 0, 1, 0, 0, -1, 1, 0, 0}, {1, 0, 0, 1, 0, 0, 0, 1, 0}}, {{1, 0, 0, -1, 0, 0, 0, 1, 0}, {0, 1, 0, 0, 1, 0, 0, 0, 1}}}; constexpr double ORO = 1.61803399, n = Suelo::CELDAS;
    static const std::array<std::array<dvec3, 3>, 4> CR = [] { std::array<std::array<dvec3, 3>, 4> r; for (size_t c = 0; c < 4; c++) { dvec3 A[3]; for (int j = 0; j < 3; j++) A[j] = {UV[c][0][j * 3] + ORO * UV[c][1][j * 3], UV[c][0][j * 3 + 1] + ORO * UV[c][1][j * 3 + 1], UV[c][0][j * 3 + 2] + ORO * UV[c][1][j * 3 + 2]}; r[c] = {cross(A[1], A[2]), cross(A[2], A[0]), cross(A[0], A[1])}; } return r; }();
    const int s[3] = {d.x < 0 ? -1 : 1, d.y < 0 ? -1 : 1, d.z < 0 ? -1 : 1}; dvec3 q(std::fabs(d.x), std::fabs(d.y), std::fabs(d.z)); double m = (q.x + q.y + q.z) * .57735027, b = q.x * .35682209 + q.z * .93417236, e = q.x * .93417236 + q.y * .35682209, f = q.y * .93417236 + q.z * .35682209; const size_t c = m >= maxv(b, maxv(e, f)) ? 0 : b >= maxv(e, f) ? 1 : e >= f ? 2 : 3;
    double l[3] = {dot(q, CR[c][0]), dot(q, CR[c][1]), dot(q, CR[c][2])}, g = n / (l[0] + l[1] + l[2]); int i[3]; double r[3]; for (int j = 0; j < 3; j++) { l[j] *= g; i[j] = (int)std::floor(l[j]); r[j] = l[j] - i[j]; } const bool u = r[0] + r[1] + r[2] < 1.5; double sw = 0;
    struct Memo { i32 k[4] = {-1, 0, 0, 0}; const Suelo* s = nullptr; Celda c; }; static thread_local Memo M[64];   // los puntos vecinos caen siempre en las mismas celdas
    for (int j = 0; j < 3; j++) {
        i32 P[3] = {}, Q[3] = {}; for (int a = 0; a < 3; a++) { int gg = i[a] + ((a == j) == u ? 1 : 0); for (int x = 0; x < 3; x++) { P[x] += UV[c][0][a * 3 + x] * gg; Q[x] += UV[c][1][a * 3 + x] * gg; } } u32 h[3]; for (int x = 0; x < 3; x++) h[x] = (u32)(P[x] * s[x] + 512 * (Q[x] * s[x]) + 400000);
        Memo& z = M[(h[0] * 7u + h[1] * 13u + h[2] * 29u) & 63]; if (z.s != &S || z.k[0] != (i32)h[0] || z.k[1] != (i32)h[1] || z.k[2] != (i32)h[2]) { for (int x = 0; x < 3; x++) z.k[x] = (i32)h[x]; z.s = &S; pcg3(h);
            dvec3 o = normalize(dvec3(s[0] * (P[0] + ORO * Q[0]), s[1] * (P[1] + ORO * Q[1]), s[2] * (P[2] + ORO * Q[2]))), ex = normalize(std::fabs(o.z) < .985 ? dvec3(-o.y, o.x, 0) : dvec3(0, -o.z, o.y)), no = cross(o, ex); const double an = (h[0] >> 8) / 16777216. * 6.2832, ca = std::cos(an), sa = std::sin(an), K = 6371000. / Suelo::LADO; z.c.u = (ex * ca + no * sa) * K; z.c.v = (ex * sa - no * ca) * K; z.c.du = (h[1] >> 8) / 16777216.; z.c.dv = (h[2] >> 8) / 16777216.;
            double a, t; int fa = Terrain::face(o, a, t), x = clampv((int)((a + 1) * .5 * S.cn), 0, S.cn - 1), y = clampv((int)((t + 1) * .5 * S.cn), 0, S.cn - 1); z.c.t = minv<int>(S.mapa[(((size_t)fa * S.cn + y) * S.cn + x) * 3], Suelo::NC - 1); }
        k[j] = z.c; double w = saturate(u ? r[j] : 1 - r[j]); k[j].w = w * w; sw += w * w; }
    for (int j = 0; j < 3; j++) k[j].w /= sw;
}
void Terrain::loadSoil() {
    Suelo& S = suelo_; std::vector<u8> b, m; std::string tx, err; Json j; if (!fs::read(fs::data("planetas/suelo_relieve.bin"), b) || !fs::read(fs::data("planetas/tierra_paisaje.png"), m) || !fs::readText(fs::data("planetas/suelo.json"), tx) || !Json::parse(tx, j, &err) || b.size() < 80 || memcmp(b.data(), "IGHO", 4)) { LOGW("falta el detalle del suelo"); return; }
    int w = 0, h = 0, c = 0; u8* px = stbi_load_from_memory(m.data(), (int)m.size(), &w, &h, &c, 3); if (!px || h != w * 6) { if (px) stbi_image_free(px); LOGW("mapa de paisajes danado"); return; } S.cn = w; S.mapa.assign(px, px + (size_t)w * h * 3); stbi_image_free(px);
    size_t off[Suelo::NC], len[Suelo::NC], p = 8; for (int i = 0; i < Suelo::NC; i++) { u32 l; if (p + 4 > b.size()) return; memcpy(&l, &b[p], 4); off[i] = p + 4; len[i] = l; p += 4 + (size_t)l; if (p > b.size()) return; } std::atomic<bool> ok{true};
    Jobs::get().parallelFor(Suelo::NC, 1, [&](int a, int z) { for (int i = a; i < z; i++) { std::vector<float> H; if (!leeOnda(&b[off[i]], len[i], Suelo::N, H)) { ok = false; continue; } float mx = 1; for (float v : H) mx = maxv(mx, std::fabs(v)); const float e = S.esc[i] = mx / 32000.f; int n = Suelo::N;
        for (int L = 0; L < Suelo::NIV; L++, n /= 2) { auto& O = S.h[i][L]; O.resize((size_t)n * n); for (size_t k = 0; k < O.size(); k++) O[k] = (i16)std::lround(H[k] / e); std::vector<float> G((size_t)(n / 2) * (n / 2)); for (int y = 0; y < n / 2; y++) for (int x = 0; x < n / 2; x++) { const float* q = &H[(size_t)y * 2 * n + (size_t)x * 2]; G[(size_t)y * (n / 2) + x] = (q[0] + q[1] + q[n] + q[n + 1]) * .25f; } H = std::move(G); } } }); if (!ok) { LOGW("detalle del suelo danado"); return; }
    for (int i = 0; i < Suelo::NC; i++) { S.lejos[i] = (float)j["lejos"][(size_t)i].num(.5); S.cerca[i] = (float)j["cerca"][(size_t)i].num(.5); double la = j["lugar"][(size_t)i][(size_t)0].num(), lo = j["lugar"][(size_t)i][(size_t)1].num(), su = 0; for (int y = -4; y <= 4; y++) for (int x = -4; x <= 4; x++) { double s, t, r; int f = face(geoDir((la + y * .1) * DEG, (lo + x * .1 / std::cos(la * DEG)) * DEG), s, t); base(d_[EARTH], f, s, t, &r); su += r; } S.rel[i] = (float)maxv(su / 81, 12.); }
    S.ok = true;
}
double Terrain::soilH(const dvec3& dir, double rel, double lambda) const {
    const Suelo& S = suelo_; int L = lambda <= 100 ? 0 : maxv(0, (int)std::lround(std::log2(lambda / 100))); if (L >= Suelo::NIV) return 0; Celda k[3]; mosaico(S, dir, k); const int n = Suelo::N >> L, m = n - 1; double o = 0, q = 0;
    for (auto& c : k) { q += c.w * c.w; if (c.w < .004) continue; const i16* F = S.h[c.t][L].data(); double x = (dot(dir, c.u) + c.du) * n - .5, y = (dot(dir, c.v) + c.dv) * n - .5, fx = std::floor(x), fy = std::floor(y), wx[4], wy[4], v = 0; crw(x - fx, wx); crw(y - fy, wy); const int ix = (int)fx, iy = (int)fy;
        for (int j = 0; j < 4; j++) { const i16* r = F + (size_t)((iy - 1 + j) & m) * n; v += wy[j] * (wx[0] * r[(ix - 1) & m] + wx[1] * r[ix & m] + wx[2] * r[(ix + 1) & m] + wx[3] * r[(ix + 2) & m]); } o += c.w * v * S.esc[c.t] * minv(rel / S.rel[c.t], 1.5); }
    return o / std::sqrt(q);
}
double Terrain::detail(BodyId b, const dvec3& dir, double rel, double h, double lambda, double kh, double paso) const {   // kh: cuanto manda el relieve real de la zona, que tiene un punto cada `paso` metros: de ahi para arriba no se inventa nada
    double R = body(b).radius, tex = R * PI / 2 / 2048; dvec3 p = dir * R; double out = 0;
    if (b == EARTH) {
        double k = clampv(rel / 900.0, 0.0, 1.4), wl = tex * 1.1, a = rel * 0.075 * (0.35 + 0.65 * k), prev = 1; int o = 0; // cordilleras: crestas; llanuras: ondas suaves
        if (suelo_.ok) { out = soilH(dir, rel, lambda); if (kh > 0) out -= kh * soilH(dir, rel, maxv(lambda, 2 * paso)); const double q = k > 0.35 ? 0.47 : 0.42; o = 5; wl /= 32; a *= q * q * q * q * q; }   // de 5 km a 200 m, relieve de verdad; el ruido sigue de ahi para abajo
        for (; wl > lambda * 1.6 && o < 14; o++, wl *= 0.5) { double w = smoothstep(lambda * 1.6, lambda * 3.2, wl); if (kh > 0) w *= 1 - kh * smoothstep(1.5 * paso, 3.5 * paso, wl); double n = noise3(p / wl, 900u + (u32)o * 13u); double r = 1 - std::fabs(n) * 1.8; r = r * r * prev; double v = mixd(n * 0.9, r - 0.42, saturate(k * 1.3)); prev = clampv(mixd(1.0, r * 1.5, saturate(k)), 0.25, 1.1); out += a * v * w; a *= k > 0.35 ? 0.47 : 0.42; }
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
    double me; if (Mundo::get().agua(dir, me)) return me > 0 ? 1 : 0;
    double w = waterBase(dir), R = body(EARTH).radius; { Orilla o; if (shore(dir, w, o)) w = mixd(w, o.agua, o.k); } for (auto& I : d_[EARTH].ins) { double e, n, m; if (inside(I, dir, R, e, n, m)) w = mixd(w, insetH(I, e, n) < 0 ? 1 : 0, 1 - smoothstep(I.half - I.fade, I.half, m)); } return w;
}
void Terrain::setColor(BodyId b, int n, const std::vector<u8>& rgb) { Data& D = d_[b]; if (D.cn) return; D.col = rgb; D.cn = n; ver_++; }
int Terrain::color(BodyId b, const dvec3& dir, vec3& c, bool soloMapa) const {
    static const std::vector<float> G = [] { std::vector<float> g(256); for (int i = 0; i < 256; i++) g[(size_t)i] = srgbToLin(i / 255.f); return g; }(); const Data& D = d_[b]; double R = body(b).radius;
    auto bil = [&](const u8* p, int n, double x, double y) { int ix = clampv((int)std::floor(x), 0, n - 2), iy = clampv((int)std::floor(y), 0, n - 2); float fx = (float)saturate(x - ix), fy = (float)saturate(y - iy); vec3 o; for (int k = 0; k < 3; k++) { const u8* a = p + ((size_t)iy * n + ix) * 3 + k; const u8* q = a + (size_t)n * 3; float u = G[a[0]] + (G[a[3]] - G[a[0]]) * fx, v = G[q[0]] + (G[q[3]] - G[q[0]]) * fx; o[k] = u + (v - u) * fy; } return o; };
    if (D.cn) { double s, t; int f = face(dir, s, t), n = D.cn; c = bil(&D.col[(size_t)f * n * n * 3], n, (s * .5 + .5) * n - .5, (t * .5 + .5) * n - .5); } if (soloMapa) return 0;
    const bool foto = b == EARTH && Satelite::get().color(dir, c); if (b == EARTH && cropColor(dir, c)) return 1; if (foto) return 2;
    for (auto& I : D.ins) { double e, n, m; if (!I.cn || !inside(I, dir, R, e, n, m)) continue; float w = (float)(1 - smoothstep(I.half - I.fade, I.half, m)); c = c + (bil(I.rgb.data(), I.cn, (e / I.half * .5 + .5) * I.cn - .5, (n / I.half * .5 + .5) * I.cn - .5) - c) * w; return w > .5f; } return 0;
}
double Terrain::natural(BodyId b, const dvec3& dir, double lambda, double* rough) const { // el relieve del astro, sin las cosas del juego
    const Data& D = d_[b]; double s, t, rel; int f = face(dir, s, t); double h = base(D, f, s, t, &rel);
    double dl = 5.0 / D.n; if (maxv(std::fabs(s), std::fabs(t)) > 1 - dl) { // cose las caras del cubo
        double sw = 0, sh = 0, sr = 0; for (int g = 0; g < 6; g++) { double a, c, r; if (!onFace(g, dir, a, c)) continue; double w = saturate((1 + dl - maxv(std::fabs(a), std::fabs(c))) / (2 * dl)); if (w <= 0) continue; sh += w * (g == f ? h : base(D, g, a, c, &r)); sr += w * (g == f ? rel : r); sw += w; } h = sh / sw; rel = sr / sw; }
    if (b == EARTH && wn_) { // costa y lagos coherentes con la mascara de agua
        double w = waterBase(dir, rel); Orilla o; const bool zona = shore(dir, w, o); AlturaM am; if (Mundo::get().relieve(dir, am)) am.k *= 1 - (zona ? o.k : 0); const double hz = h, rz = rel; if (o.kh > 0) { h = mixd(h, o.h, o.kh); rel *= 1 - .92 * o.kh * o.liso; } const double h0 = h; if (h < 250) { if (w > 0.5) h = minv(h, -0.6 - (w - 0.5) * 14); else if (h < 1.2) h = mixd(1.2 + (0.5 - w) * 3.0, h < 0.2 ? 0.8 : h, w < 0.02 && h < -1 ? 1.0 : 0.35); }
        if (zona && h0 < 250) { const double L = std::fabs(o.d), y = o.d > 0 ? -.085 * std::cbrt(L * L) - .03 * minv(1., L) : .04 * minv(1., L) + 1.9 * (1 - std::exp(-L / 26)) + o.alto * smoothstep(20., 200., L); h = mixd(h, o.d > 0 ? mixd(y, minv(h0, y), o.mar * o.mar * smoothstep(300., 2400., L)) : mixd(y, maxv(h0, y), o.tierra), o.k); w = mixd(w, o.agua, o.k); }   // cerca de las bases la orilla sale de fotos de satelite; el fondo baja como en una playa de arena (perfil de Dean: la distancia a la 2/3)
        double lnd = 1 - smoothstep(0.35, 0.6, w); rel *= lnd; h += detail(b, dir, rel, h, lambda, o.kh, o.paso) * ((lnd * 0.96 + 0.04) * mixd(1, .25 + .75 * o.tierra, o.k)); if (zona && o.d < 0 && h < 3) { const double fl = minv(.9, .05 - .03 * o.d); h = mixd(h, .5 * (h + fl + std::sqrt(sqr(h - fl) + .12)), o.k); } /* donde la foto muestra tierra no puede quedar un pozo bajo el nivel del mar */
        if (am.k > 0) { /* relieve de satelite de esta parte del mundo: manda sobre el del planeta, y de ahi para abajo sigue el mismo detalle */ double g = am.h, r = rz * .5; const bool mar = g < .6 && (w > .02 || g < -.5); if (mar) g = minv(g, -.5 - 9 * maxv(0., w - .45)); else g = maxv(g, .8); r *= mar ? .02 : smoothstep(.8, 9., g); g += detail(b, dir, r, g, lambda, 1, am.paso) * (mar ? .05 : smoothstep(.8, 4., g)); h = mixd(h, g, am.k); rel = mixd(rel, r, am.k); } (void)hz;
    } else h += detail(b, dir, rel, h, lambda);
    if (rough) *rough = rel;
    return h;
}
double Terrain::sinCalles(const dvec3& dir, double paso) const { return d_[EARTH].n ? natural(EARTH, dir, paso, nullptr) : 0; }
double Terrain::height(BodyId b, const dvec3& dir, double lambda, double* rough) const {
    const Data& D = d_[b]; if (!D.n) return 0; double h, R = body(b).radius, ht, kt, su; if (b == EARTH && Mundo::get().tesela(dir, ht, kt, su)) { double g = 0; if (kt < .9999) g = natural(b, dir, lambda, rough); else if (rough) *rough = 0; if (lambda < 9 && su < 1) { const dvec3 p = dir * R; ht += (1 - su) * (.06 * noise3(p / 9.0, 52) + (lambda < 2 ? .016 * noise3(p / 1.7, 53) : 0)); } h = mixd(g, ht, kt); } else h = natural(b, dir, lambda, rough);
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

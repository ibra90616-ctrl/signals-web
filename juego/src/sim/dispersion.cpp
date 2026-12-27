#include "sim/dispersion.h"
#include "sim/mundo.h"

namespace ig {

// Medidas de datos/modelos/vegetacion.imp (cajas de choque a escala 1).
static const Species SP[SPECIES] = {
    {"pasto_a", SpKind::Grass, {-.19f, -.22f, 0}, {.25f, .22f, .27f}}, {"pasto_b", SpKind::Grass, {-.36f, -.24f, 0}, {.35f, .31f, .62f}}, {"pasto_c", SpKind::Grass, {-.28f, -.31f, 0}, {.24f, .24f, .51f}}, {"pasto_d", SpKind::Grass, {-.24f, -.39f, 0}, {.26f, .35f, .25f}},
    {"helecho", SpKind::Fern, {-.64f, -.73f, 0}, {.74f, .65f, .5f}}, {"arbusto_a", SpKind::Bush, {-.12f, -.12f, -.1f}, {.12f, .12f, 1}}, {"arbusto_b", SpKind::Bush, {-.88f, -.8f, 0}, {.87f, .9f, 1.17f}}, {"arbusto_c", SpKind::Bush, {-1.43f, -1.36f, 0}, {1.39f, 1.4f, 1.91f}},
    {"palmera_a", SpKind::Tree, {-.17f, -.17f, -.1f}, {.17f, .17f, 6}}, {"palmera_b", SpKind::Tree, {-.16f, -.16f, -.1f}, {.16f, .16f, 8}}, {"palmera_c", SpKind::Tree, {-.19f, -.19f, -.1f}, {.19f, .19f, 4}}, {"palmito_a", SpKind::Bush, {-.98f, -1.07f, 0}, {1.04f, 1.03f, 1.23f}}, {"palmito_b", SpKind::Bush, {-1.4f, -1.58f, 0}, {1.46f, 1.59f, 1.44f}},
    {"pino_a", SpKind::Tree, {-.2f, -.2f, -.1f}, {.2f, .2f, 8}}, {"pino_b", SpKind::Tree, {-.23f, -.23f, -.1f}, {.23f, .23f, 9}}, {"pino_c", SpKind::Tree, {-.16f, -.16f, -.1f}, {.16f, .16f, 6}}, {"roble_a", SpKind::Tree, {-.42f, -.42f, -.1f}, {.42f, .42f, 2.2f}}, {"roble_b", SpKind::Tree, {-.36f, -.36f, -.1f}, {.36f, .36f, 2}}, {"roble_c", SpKind::Tree, {-.52f, -.52f, -.1f}, {.52f, .52f, 2.4f}},
    {"tronco", SpKind::Log, {-1.85f, -.22f, -.1f}, {1.85f, .26f, .4f}},
    {"roca_tierra_a", SpKind::Rock, {-.58f, -.67f, -.1f}, {.65f, .51f, 1.04f}}, {"roca_tierra_b", SpKind::Rock, {-1.04f, -.74f, -.1f}, {1.32f, .76f, .58f}}, {"roca_tierra_c", SpKind::Rock, {-.36f, -.5f, -.1f}, {.6f, .33f, .33f}},
    {"roca_luna_a", SpKind::Rock, {-.84f, -.43f, -.1f}, {.56f, .56f, 1.02f}}, {"roca_luna_b", SpKind::Rock, {-.7f, -.7f, -.1f}, {.69f, .82f, .78f}}, {"roca_luna_c", SpKind::Rock, {-.73f, -.59f, -.1f}, {1.06f, .87f, 1.14f}}, {"roca_luna_d", SpKind::Rock, {-.27f, -.56f, -.1f}, {.62f, .7f, .33f}},
    {"roca_marte_a", SpKind::Rock, {-.47f, -.57f, -.1f}, {1.06f, .6f, .85f}}, {"roca_marte_b", SpKind::Rock, {-.91f, -.54f, -.1f}, {.42f, .37f, .67f}}, {"roca_marte_c", SpKind::Rock, {-1.48f, -.96f, -.1f}, {1.04f, .74f, .68f}}, {"roca_marte_d", SpKind::Rock, {-.4f, -.62f, -.1f}, {.61f, .49f, .36f}},
    {"roca_venus_a", SpKind::Rock, {-.84f, -1.96f, -.1f}, {1.93f, .86f, .31f}}, {"roca_venus_b", SpKind::Rock, {-1.15f, -.76f, -.1f}, {.91f, .82f, .57f}}, {"roca_venus_c", SpKind::Rock, {-.91f, -.83f, -.1f}, {.76f, .67f, .18f}},
    {"roca_mercurio_a", SpKind::Rock, {-.64f, -.58f, -.1f}, {.58f, .94f, .99f}}, {"roca_mercurio_b", SpKind::Rock, {-.89f, -.45f, -.1f}, {.84f, .96f, 1.12f}}, {"roca_mercurio_c", SpKind::Rock, {-.45f, -.61f, -.1f}, {.55f, .55f, .35f}},
    {"cesped_a", SpKind::Grass, {-.42f, -.43f, 0}, {.44f, .34f, .09f}}, {"cesped_b", SpKind::Grass, {-.34f, -.41f, 0}, {.48f, .45f, .07f}}, {"cesped_c", SpKind::Grass, {-.37f, -.41f, 0}, {.42f, .45f, .11f}},
    {"mantillo_a", SpKind::Litter, {-.55f, -.6f, 0}, {.57f, .56f, .07f}}, {"mantillo_b", SpKind::Litter, {-.59f, -.53f, 0}, {.58f, .59f, .07f}}};
enum { PASTO = 0, HELECHO = 4, ARB_A, ARB_B, ARB_C, PALMERA, PALMITO = 11, PINO = 13, ROBLE = 16, TRONCO = 19, R_TIERRA = 20, R_LUNA = 23, R_MARTE = 27, R_VENUS = 31, R_MERC = 34, CESPED = 37, MANTILLO = 40 };
const Species& species(int i) { return SP[clampv(i, 0, SPECIES - 1)]; }

const ScatterLayer& scatterLayer(BodyId b, int L) {
    static const ScatterLayer T[3] = {{128, 15, 2400}, {32, 12, 280}, {8, 16, 96}}, P[3] = {{128, 12, 1100}, {32, 12, 230}, {8, 12, 44}}; return (b == EARTH ? T : P)[clampv(L, 0, 2)];
}
int scatterSide(BodyId b, int L) { return (int)std::floor(body(b).radius * PI / 2 / scatterLayer(b, L).cell); }
static u64 mk(int L, int f, int x, int y) { return (u64)L << 60 | (u64)f << 56 | (u64)(u32)y << 28 | (u32)x; }
u64 scatterKey(BodyId b, int L, const dvec3& dir) { double s, t; int f = Terrain::face(dir, s, t), n = scatterSide(b, L); return mk(L, f, clampv((int)((std::atan(s) * (2 / PI) + .5) * n), 0, n - 1), clampv((int)((std::atan(t) * (2 / PI) + .5) * n), 0, n - 1)); }
static dvec3 dirAt(int f, double u, double v) { return Terrain::dirOf(f, std::tan((u * 2 - 1) * PI / 4), std::tan((v * 2 - 1) * PI / 4)); }
dvec3 scatterDir(BodyId b, u64 k) { double n = scatterSide(b, scatterLayerOf(k)); return dirAt((int)(k >> 56) & 7, ((k & 0xfffffff) + .5) / n, ((k >> 28 & 0xfffffff) + .5) / n); }

// ---------- Cuantas piedras hay ----------
static double e1(double x) { // integral exponencial E1 (Abramowitz y Stegun 5.1.53 y 5.1.56)
    if (x <= 1) return -std::log(x) - .57721566 + x * (.99999193 + x * (-.24991055 + x * (.05519968 + x * (-.00976004 + x * .00107857))));
    return std::exp(-x) / x * ((x * (x * (x * (x + 8.5733287401) + 18.059016973) + 8.6347608925) + .2677737343) / (x * (x * (x * (x + 9.5733223454) + 25.6329561486) + 21.0996530827) + 3.9584969228));
}
double rockDensity(BodyId b, double D, double w) {
    double mm = D * 1000, L5 = std::log(1.25e4 * std::pow(mm, -2.65)), L7 = std::log(7.9e3 * std::pow(mm, -1.82)); // recuentos de las Surveyor V (Tranquilidad) y VII (eyeccion de Tycho): Shoemaker y Morris 1969
    switch (b) {
    case MOON: return std::exp(mixd(L5, L7, w));
    case MERCURY: return .45 * std::exp(mixd(L5, L7, w * .8));       // sin recuentos desde el suelo: como la Luna, con menos piedras porque se gastan mas rapido
    case MARS: { double k = .012 + .11 * w * w, q = 1.79 + .152 / k, x = q * D; return 4 / PI * k * q * (std::exp(-x) / D - q * e1(x)); } // Golombek y otros: area cubierta k exp(-q D)
    case VENUS: return D > 2.6 ? 0 : (.25 + w) * .0125 * std::pow(D, -1.95) * (1 - sqr(D / 2.6)); // laminas y cascotes; nada grande
    case EARTH: return w * .0032 * std::pow(D, -2.3);
    default: return 0; }
}
struct Rk { double pr, p, lo, hi; };
static Rk rockLaw(BodyId b, int L, double w) { static const double E[4] = {7, 1.2, .35, .07}; double hi = b == VENUS ? minv(E[L], 2.6) : E[L], lo = E[L + 1], a = rockDensity(b, lo, w), z = rockDensity(b, hi, w); auto& S = scatterLayer(b, L); double ar = S.cell / S.grid; Rk r; r.lo = lo; r.hi = hi; r.pr = maxv(0., a - z) * ar * ar * .8; /* .8: las celdas del cubo miden en promedio un 20 % menos */ r.p = clampv(std::log(maxv(a, 1e-12) / maxv(z, a * 1e-4)) / std::log(hi / lo), .6, 7.); return r; }

// ---------- Que crece en la Tierra ----------
struct Bio { double forest, veg, bare, open, liso; vec3 c; bool fino; }; // liso: arena o costra clara y pareja (playas, lagos secos), donde no crece ni se junta nada
static Bio bio(const dvec3& dir, const dvec3& p, double slope) {
    const Terrain& T = Terrain::get(); Bio o; vec3 c(.06f, .07f, .045f); bool fine = T.color(EARTH, dir, c); o.c = c; o.fino = fine; double s = c.x + c.y + c.z + 1e-4, g = (2 * c.y - c.x - c.z) / s, br = .2126 * c.x + .7152 * c.y + .0722 * c.z; o.veg = smoothstep(.015, .15, g) * (1 - smoothstep(.16, .28, br));
    double tree = smoothstep(.05, .20, g) * (1 - smoothstep(fine ? .046 : .055, fine ? .074 : .11, br)), n = noise3(p / 310, 7001) * .6 + noise3(p / 92, 7002) * .4; o.forest = fine ? smoothstep(.30, .62, tree + n * .22) : smoothstep(-.14, .14, tree - .5 + n * .75) * smoothstep(.02, .3, tree); o.forest *= 1 - smoothstep(.7, 1.1, slope); o.open = o.veg * (1 - o.forest); o.bare = 1 - o.veg; o.liso = smoothstep(.20, .29, br) * (1 - smoothstep(.10, .35, slope)); return o;
}
// Manchones de pasto y suelo claro: la misma cuenta que hace terreno.fs.glsl donde hay foto de la zona. El azar va en float, como en la placa.
static float azarF(float x, float y) { auto fr = [](float v) { return v - std::floor(v); }; float a = fr(x * .1031f), b = fr(y * .1031f), c = a, d = a * (b + 33.33f) + b * (c + 33.33f) + c * (a + 33.33f); a += d; b += d; c += d; return fr((a + b) * c); }
static double vq(double x, double y, int per) { double i = std::floor(x), j = std::floor(y), u = x - i, v = y - j; auto md = [per](double k) { return (float)(k - per * std::floor(k / per)); }; float a = md(i), b = md(j), c = md(i + 1), d = md(j + 1); u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); return mixd(mixd(azarF(a, b), azarF(c, b), u), mixd(azarF(a, d), azarF(c, d), u), v); }
struct Mancha { double k, t, co; vec3 c; };                              // k: 0 pasto, 1 suelo claro; t: cuanto suelo claro hay alrededor; co: si aca se mezclan; c: albedo del manchon
static Mancha mancha(const dvec3& dir, double R, const vec3& c) {
    double s, t; Terrain::face(dir, s, t); const double x = (std::atan(s) * (4 / PI) + 1) * R * PI / 4, y = (std::atan(t) * (4 / PI) + 1) * R * PI / 4, b0 = .2126 * c.x + .7152 * c.y + .0722 * c.z, g0 = (2 * c.y - c.x - c.z) / (c.x + c.y + c.z + 1e-4); Mancha m; m.co = smoothstep(.015, .05, g0); m.t = mixd(1, clampv((b0 - .052) / .168, 0., 1.), m.co);
    double no = vq(x / 16 + 5, y / 16 + 5, 64) * .42 + vq(x / 8 + 13, y / 8 + 13, 128) * .28 + vq(x / 2 + 3, y / 2 + 3, 512) * .18 + vq(x * 2 + 9, y * 2 + 9, 2048) * .12; m.k = smoothstep(.44, .56, m.t + clampv((no - .5) * 2.6, -.5, .5));
    const vec3 P(.046f, .058f, .024f), B(.262f, .222f, .170f); auto me = [](const vec3& a, const vec3& b, double q) { return a + (b - a) * (float)q; }; vec3 n = me(P, B, m.k), q = me(P, B, m.t), z(c.x * n.x / q.x, c.y * n.y / q.y, c.z * n.z / q.z); auto lu = [](const vec3& v) { return .2126f * v.x + .7152f * v.y + .0722f * v.z; }; m.c = me(z, me(P * (1 / lu(P)), B * (1 / lu(B)), m.k) * lu(z), .62 * smoothstep(0., .1, m.t)); return m;
}
static std::mutex obM; static std::shared_ptr<const std::vector<Obra>> obV; static std::atomic<int> obN{0};
void setObras(std::vector<Obra> v) { auto p = std::make_shared<const std::vector<Obra>>(std::move(v)); std::lock_guard<std::mutex> g(obM); obV = p; obN++; }
int obrasVersion() { return obN; }
std::shared_ptr<const std::vector<Obra>> obras() { std::lock_guard<std::mutex> g(obM); return obV; }
// Arboles de ciudad: que especie hay en una calle o en un patio segun el clima. k: al azar en cada arbol; t: al azar por zona (una misma cuadra lleva la misma)
static int especieCiudad(double lat, double h, int tipo, double t, double k) {
    const double pal = lat < 24 ? (tipo == 1 ? .30 : .22) : lat < 37 ? .24 : lat < 41 ? .05 : 0, pin = lat < 24 ? (h > 1500 ? .22 : .02) : lat < 37 ? .14 : lat < 50 ? (tipo == 1 ? .04 : .18) : lat < 57 ? (tipo == 1 ? .06 : .30) : .62, q = tipo == 1 ? t : k; const int v = minv(2, (int)(std::fmod(k * 7.13, 1.) * 3)); return q < pal ? PALMERA + v : q < pal + pin ? PINO + v : ROBLE + v;
}
static const double ALTO_ARBOL[19] = {0, 0, 0, 0, 0, 0, 0, 0, 6.4, 8.6, 4.4, 0, 0, 15.2, 17.6, 12.2, 9.6, 8.2, 11.8};   // m, de las mallas a escala 1
static double H(u32& q) { q = q * 1664525u + 1013904223u; u32 x = q ^ q >> 15; x *= 0x2C1B3C6Du; return hash01(x ^ x >> 13); }
void scatterCell(BodyId b, u64 key, ScatterCell& o) {
    const Terrain& T = Terrain::get(); int L = scatterLayerOf(key), f = (int)(key >> 56) & 7, X = (int)(key & 0xfffffff), Y = (int)(key >> 28 & 0xfffffff), G = scatterLayer(b, L).grid; double R = body(b).radius, n = scatterSide(b, L); dvec3 cd = scatterDir(b, key); o.o = cd * (R + T.height(b, cd, 4)); o.v.clear(); o.r = 0; const bool earth = b == EARTH;
    std::shared_ptr<const std::vector<Obra>> obs; const Obra* ob = nullptr; if (earth && L == 2) { { std::lock_guard<std::mutex> g(obM); obs = obV; } if (obs) for (auto& k : *obs) { dvec3 w = cd * R - k.o; if (k.b == b && std::fabs(dot(w, k.B.c[0])) < k.half + 8 && std::fabs(dot(w, k.B.c[1])) < k.half + 8 && std::fabs(dot(w, k.B.c[2])) < 200) { ob = &k; break; } } }
    if (!ob && T.flatMask(b, cd) >= .999 && L == 2) { bool all = true; for (int k = 0; k < 4 && all; k++) all = T.flatMask(b, dirAt(f, (X + (k & 1)) / n, (Y + (k >> 1)) / n)) >= .999; if (all) return; }
    // En la capa fina las alturas salen de una grilla de 1 m: alcanza para el pasto y es diez veces mas barato.
    constexpr int M = 9; double hg[M * M]; if (L == 2) for (int j = 0; j < M; j++) for (int i = 0; i < M; i++) hg[j * M + i] = T.height(b, dirAt(f, (X + i / double(M - 1)) / n, (Y + j / double(M - 1)) / n), .8);
    double lat = std::fabs(std::asin(clampv(cd.z, -1., 1.))) / DEG; const Mundo& W = Mundo::get(); const bool real = earth && W.vista();
    for (int j = 0; j < G; j++) for (int i = 0; i < G; i++) {
        u32 q = hash3(X * G + i, Y * G + j, f * 4 + L, 7100u + (u32)b); double a = (i + .06 + .88 * H(q)) / G, c = (j + .06 + .88 * H(q)) / G, pick = H(q), rs = H(q); dvec3 d = dirAt(f, (X + a) / n, (Y + c) / n), p = d * R; double fm = T.flatMask(b, d); bool obra = false; double lx = 0, ly = 0; if (ob) { dvec3 w = p - ob->o; lx = dot(w, ob->B.c[0]); ly = dot(w, ob->B.c[1]); int ix = (int)std::floor((lx + ob->half) / ob->cell), iy = (int)std::floor((ly + ob->half) / ob->cell); obra = ix > 0 && iy > 0 && ix < ob->n - 1 && iy < ob->n - 1; if (obra && ob->tapa[(size_t)iy * ob->n + ix]) continue; if (obra && fm > .5) for (int k = -1; k <= 1; k++) for (int m = -1; m <= 1; m++) fm = maxv(fm, ob->tapa[(size_t)(iy + k) * ob->n + ix + m] ? 2. : 0.); } if (fm > (L < 2 ? .12 : .5) && !obra) continue;
        int sp = -1; double s = 1, h, sl = -1, bosque = 0; dvec3 nr = d; vec3 tint(.12f); CubreM cu; const bool mu = real && W.cubre(d, cu); if (mu && (cu.agua > -.4 || cu.pavimento > .4f || cu.centro > .32f || W.ocupado(d, L == 0 ? 1.3 : L == 1 ? .8 : .06))) continue; /* calles, casas y agua del mundo real */ if (mu && L == 0 && cu.ciudad > .55f) continue; /* en la ciudad los arboles son los del mapa, mas abajo */
        auto suelo = [&](double e) { // altura y normal en el punto
            if (L == 2) { double x = a * (M - 1), y = c * (M - 1); int ix = minv((int)x, M - 2), iy = minv((int)y, M - 2); x -= ix; y -= iy; const double* g = &hg[iy * M + ix]; h = mixd(mixd(g[0], g[1], x), mixd(g[M], g[M + 1], x), y); dvec3 u = dirAt(f, (X + a + .01) / n, (Y + c) / n) - d, v = dirAt(f, (X + a) / n, (Y + c + .01) / n) - d; double w = .01 * (M - 1); dvec3 t1 = u * R + d * (mixd(g[1] - g[0], g[M + 1] - g[M], y) * w), t2 = v * R + d * (mixd(g[M] - g[0], g[M + 1] - g[1], x) * w); nr = normalize(cross(t1, t2)); if (dot(nr, d) < 0) nr = -nr; }
            else { h = T.height(b, d, 1); if (e > 0) { dmat3 B = enuBasis(d); double hx = T.height(b, normalize(d + B.c[0] * (e / R)), 1), hy = T.height(b, normalize(d + B.c[1] * (e / R)), 1); nr = normalize(d * e - B.c[0] * (hx - h) - B.c[1] * (hy - h)); } }
            double cs = clampv(dot(nr, d), .02, 1.); sl = std::sqrt(1 - cs * cs) / cs; };
        auto piedra = [&](double w, int base, int cnt, double dens) { Rk k = rockLaw(b, L, w); if (pick >= k.pr * dens) return; double D = k.lo * std::pow(1 - rs * (1 - std::pow(k.lo / k.hi, k.p)), -1 / k.p); sp = base + minv(cnt - 1, (int)(H(q) * cnt)); s = D / (SP[sp].hi.x - SP[sp].lo.x + SP[sp].hi.y - SP[sp].lo.y) * 2; };
        if (!earth) {
            double w = noise3(p / 1300, 7201) + .55 * noise3(p / 310, 7202) + .3 * noise3(p / 85, 7203); w = smoothstep(-.15, .95, w); // manchones: cerca de crateres frescos hay mas
            if (b == VENUS) w = smoothstep(.1, -.35, noise3(p / 74, 2240) + .5 * noise3(p / 23, 2241)) * .8 + w * .3; // cascotes sobre todo en los parches de tierra, no arriba de las losas
            static const int BS[6] = {0, 0, R_LUNA, R_MARTE, R_MERC, R_VENUS}, CN[6] = {0, 0, 4, 4, 3, 3}; piedra(minv(1., w), BS[b], CN[b], 1); if (sp < 0) continue; suelo(maxv(.4, .5 * s)); if (sl > .85) continue; tint = vec3(b == MOON ? .122f : b == MARS ? .3f : .09f); T.color(b, d, tint);
        } else {
            suelo(L == 2 ? 0 : L == 1 ? .6 : 2.5); if (h < .3 || sl > 1.3) continue; Bio B = bio(d, p, sl); tint = B.c; bool hecho = false; const double urb = mu ? maxv(smoothstep(.05, .4, (double)cu.ciudad), (double)maxv(cu.cesped, cu.tierra)) : 0.; if (mu) { B.forest *= 1 - urb; if (cu.bosque > .3f) B.forest = maxv(B.forest, .94 * (double)cu.bosque); B.open = B.veg * (1 - B.forest) * (1 - urb); }
            if (mu && L > 0 && urb > .3 && cu.bosque < .3f) { // patios, parques y baldios: las mismas cuentas que hace calles.glsl para pintar el suelo
                double s_, t_; Terrain::face(d, s_, t_); const double x = (std::atan(s_) * (4 / PI) + 1) * R * PI / 4, y = (std::atan(t_) * (4 / PI) + 1) * R * PI / 4, gv = (2 * B.c.y - B.c.x - B.c.z) / (B.c.x + B.c.y + B.c.z + 1e-4), ver = maxv(smoothstep(-.03, .12, gv), cu.t->verde / 255.), g3 = vq(x * 2 + 3, y * 2 + 3, 2048), uc = cu.t->uCesped / 255., ve = smoothstep(uc - .03, uc + .03, vq(x / 8, y / 8, 128) * .45 + vq(x / 32 + 5, y / 32 + 5, 32) * .30 + vq(x / 3.2 + 9, y / 3.2 + 9, 320) * .25 + (g3 - .5) * .10), pas = clampv(cu.cesped + ve * cu.ciudad * (1 - cu.tierra), 0., 1.); const vec3 V(.050f, .102f, .019f), S_(.141f, .124f, .050f);
                if (L == 1) { if (pick < .028 * cu.ciudad + .010 * cu.cesped) { const double k = H(q); sp = lat < 26 && k < .22 ? PALMITO : k < .70 ? ARB_B : k < .9 ? ARB_A : ARB_C; s = .55 + .5 * rs; } else continue; }
                else { if (pick > pas * .16) { /* el pasto lo ponen las hojas una por una (gfx/hierba): esto son los yuyos y los treboles sueltos */ if (pick > .985) { sp = R_TIERRA + minv(2, (int)(H(q) * 3)); s = .05 + .05 * rs; } else continue; } else { const double k = H(q); const bool yuyo = k > (cu.cesped > .5f ? .94 : .72); sp = yuyo ? PASTO + (k > .95 ? 3 : 0) : CESPED + (int)(std::fmod(k * 11, 1.) * 2.999); s = yuyo ? .5 + .45 * rs : .92 + .36 * rs; tint = (S_ + (V - S_) * (float)minv(1., ver * (cu.cesped > .5f ? 1.3 : 1.))) * (yuyo ? .60f : .74f); /* la hoja ancha deja pasar mas luz que el cesped: con el mismo color saltaba a la vista */ } }
                hecho = true; }
            else if (mu && urb > .3 && cu.bosque < .3f) continue;
            if (!hecho && L == 2 && (obra || B.fino)) { // cesped de las bases y manchones de pasto de la foto
                double cesp = 0; if (obra) for (auto& z : ob->suelo) { double w = 1 - smoothstep(z.r1, z.r2, std::hypot(lx - z.x, ly - z.y) + noise3(p / 19, 7017) * .35 * (z.r2 - z.r1)); cesp = z.type == 4 ? maxv(cesp, w) : cesp * (1 - w); }
                if (cesp > .02 || fm > .5) { hecho = true; Mancha m = mancha(d, R, B.c); const bool borde = fm > 1.5, mio = H(q) < cesp; double k = H(q), pr = mio ? .16 : B.fino ? (1 - m.k) * .95 + .03 : B.veg * .5; if (pick > pr) { if (!mio && m.k > .5 && pick > .80) { double D = .026 * std::pow(1 - rs * .985, -.42); sp = R_TIERRA + minv(2, (int)(H(q) * 3)); s = D / (SP[sp].hi.x - SP[sp].lo.x + SP[sp].hi.y - SP[sp].lo.y) * 2; tint = m.c; } if (sp < 0) continue; } else { tint = mio ? vec3(.050f, .102f, .019f) : m.c; bool yuyo = k < (borde ? .24 : mio ? .07 : m.k > .5 ? .8 : .10); k = H(q); sp = yuyo ? PASTO + (k > .55 ? 3 : 0) : CESPED + (int)(k * 2.999); s = yuyo ? .45 + .40 * rs : (mio ? .86 : 1.) + .34 * rs; } }
                if (B.forest < .3) { Mancha m = mancha(d, R, B.c); if (m.k > .5 && H(q) > .10) continue; tint = m.c; double pr = maxv(B.open, m.t < .97 ? .9 * (1 - m.k) : 0.); if (pick < .72 * pr) { sp = CESPED + (int)(H(q) * 2.999); s = 1.15 + .85 * rs; hecho = true; } } }
            if (!hecho) { double t = noise3(p / 520, 7010) + .45 * noise3(p / 140, 7011), costa = 1 - smoothstep(25., 70., h), cal = 1 - smoothstep(30., 33., lat); if (h < 1.1) B.forest *= .15; /* orilla: solo pastos */ bosque = B.forest; if ((B.liso > 0 && H(q) < B.liso * .985) || (h < 1.5 && B.c.y > .13f)) continue; /* ni en la arena que moja el mar */
            if (L == 0) {
                double pr = B.forest * .86 + B.open * .022 * smoothstep(-.1, .5, noise3(p / 260, 7012)); if (pick < pr) { double k = H(q); // bosque segun la region
                    if (cal * costa > .5) sp = t < -.06 ? (k < .88 ? PINO + (int)(k * 3.4) : PALMERA + (int)((k - .88) * 24)) : t < .28 ? (k < .52 ? ROBLE + (int)(k * 5.7) : k < .86 ? PALMERA + (int)((k - .52) * 8.8) : PINO + (int)((k - .86) * 21)) : (k < .7 ? PALMERA + (int)(k * 4.2) : ROBLE + (int)((k - .7) * 9.9));
                    else if (lat < 23) sp = k < .7 ? ROBLE + (int)(k * 4.2) : PALMERA + (int)((k - .7) * 9.9); else if (lat > 52 || h > 1700) sp = PINO + minv(2, (int)(k * 3)); else sp = t < .05 ? PINO + (int)(k * 2.99) : ROBLE + (int)(k * 2.99);
                    s = .72 + .5 * rs; if (B.forest < .4) s *= .85; }
                else if (B.bare > .3) piedra(1, R_TIERRA, 3, B.bare * (.03 + smoothstep(.12, .6, sl)));
            } else if (L == 1) {
                double pal = cal * costa, k = H(q), pr = B.forest * (.30 + .12 * noise3(p / 18, 7013)) + B.open * .035 * smoothstep(-.2, .4, noise3(p / 45, 7014)) + (1 - B.veg) * .012 * smoothstep(.01, .05, sl);
                if (pick < pr) { if (B.forest > .35) { if (pal > .5) sp = t < .1 ? (k < .86 ? PALMITO + (int)(k * 2.3) : ARB_B) : (k < .5 ? HELECHO : k < .8 ? PALMITO + (k < .65) : ARB_A); else sp = k < .55 ? HELECHO : k < .8 ? ARB_B : ARB_A; if (k > .985) sp = TRONCO; } else sp = pal > .5 && k < .35 ? PALMITO : k < .8 ? ARB_B : k < .93 ? ARB_A : ARB_C; s = .65 + .6 * rs; }
                else if (B.bare > .2) piedra(1, R_TIERRA, 3, B.bare * (.05 + smoothstep(.1, .5, sl)));
            } else {
                double ma = noise3(p / 6.5, 7015), pr = B.open * .92 + B.forest * .30 + (1 - B.veg) * .015; pr *= .55 + .45 * smoothstep(-.5, .25, ma); if (pick < pr) { double k = H(q), alto = smoothstep(-.1, .35, noise3(p / 33, 7016)) * .6 + (h < 1.6 ? .5 : 0); sp = k < alto ? PASTO + 1 + (k * 2 < alto) : PASTO + (k > .6 ? 3 : 0); s = .75 + .6 * rs; }
                else if (B.forest > .3 && pick < pr + .46 * B.forest) { double k = H(q); if (k < .24 * smoothstep(-.25, .3, ma)) { sp = HELECHO; s = .26 + .34 * rs; } else { sp = MANTILLO + (k > .62); s = .80 + .45 * rs; float v = (float)H(q); tint = vec3(.088f, .057f, .033f) * (.65f + .8f * v); } } /* piso del bosque: hojas y ramitas caidas, y helechos chicos en manchones */
                else if (B.bare > .2) piedra(1, R_TIERRA, 3, B.bare * (.08 + smoothstep(.1, .5, sl)));
            } }
            if (sp < 0) continue;
        }
        const Species& e = SP[sp]; double yaw = H(q) * TAU, i1 = H(q) - .5, i2 = H(q) - .5; dvec3 up = e.kind == SpKind::Tree ? normalize(d + (nr - d) * .05 + enuBasis(d) * dvec3(i1, i2, 0) * .05) : e.kind == SpKind::Rock || e.kind == SpKind::Log ? nr : normalize(d + (nr - d) * .8); dmat3 B = enuBasis(d); dvec3 x = B.c[0] * std::cos(yaw) + B.c[1] * std::sin(yaw); x = normalize(x - up * dot(x, up)); dmat3 m(x, cross(up, x), up);
        double hun = e.kind == SpKind::Rock ? (.05 + .22 * H(q)) * e.hi.z * s : e.kind == SpKind::Tree ? .06 + sl * .25 : sl * .06; ScatterItem z; z.p = vec3(d * (R + h) - up * hun - o.o); z.s = (float)s; z.q = quat(fromMat3(m)); z.sp = (u8)sp; z.bosque = (u8)std::lround(bosque * 3); z.rank = (float)H(q); z.seed = (float)H(q); z.tint = tint; o.r = maxv(o.r, length(z.p) + (float)s * maxv(e.hi.z, maxv(e.hi.x, e.hi.y)) * 2.2f); o.v.push_back(z);
    }
    if (!real || L) return; CubreM c0; if (!W.cubre(cd, c0)) { bool algo = false; for (int k = 0; k < 4 && !algo; k++) algo = W.cubre(dirAt(f, (X + (k & 1)) / n, (Y + (k >> 1)) / n), c0); if (!algo) return; } // los arboles que trae el mapa, y los de las veredas y los patios
    const Vista* V = W.vista(); const dvec2 m0 = merc::of(cd); for (int dj = -1; dj <= 1; dj++) for (int di = -1; di <= 1; di++) { const Tesela* t = V->en(c0.t->x + di, c0.t->y + dj); if (!t || t->arb.empty()) continue; const vec2 c(t->local(m0)); if (c.x < -140 || c.y < -140 || c.x > t->S + 140 || c.y > t->S + 140) continue;
        for (auto& a : t->arb) { if (std::fabs(a.p.x - c.x) > 130 || std::fabs(a.p.y - c.y) > 130) continue; const dvec3 d = t->dir(a.p.x, a.p.y); if (scatterKey(b, 0, d) != key || T.flatMask(b, d) > .12) continue; u32 q = hash3((int)(a.p.x * 16), (int)(a.p.y * 16), t->x, 7300u + (u32)t->y); const dvec3 p = d * R; const double k = H(q), z0 = T.height(b, d, 1), zona = clampv(.5 + noise3(p / 210, 7411) * .9 + noise3(p / 60, 7412) * .3, 0., 1.); const int sp = especieCiudad(lat, z0, a.tipo, zona, k); const Species& e = SP[sp]; double s = clampv(a.h / ALTO_ARBOL[sp], .30, 1.25); if (sp >= PALMERA && sp < PALMERA + 3) s = clampv(.75 + .06 * a.h, .8, 1.35);
            const double yaw = H(q) * TAU, i1 = H(q) - .5, i2 = H(q) - .5; const dmat3 B = enuBasis(d); const dvec3 up = normalize(d + B * dvec3(i1, i2, 0) * .05); dvec3 x = B.c[0] * std::cos(yaw) + B.c[1] * std::sin(yaw); x = normalize(x - up * dot(x, up)); ScatterItem z; z.p = vec3(d * (R + z0) - up * .08 - o.o); z.s = (float)s; z.q = quat(fromMat3(dmat3(x, cross(up, x), up))); z.sp = (u8)sp; z.rank = (float)H(q); z.seed = (float)H(q); z.tint = vec3(.075f, .085f, .042f); o.r = maxv(o.r, length(z.p) + (float)s * maxv(e.hi.z, maxv(e.hi.x, e.hi.y)) * 2.2f); o.v.push_back(z); } }
}

// ---------- Choques ----------
double obstacleGap(const Obstacle& o, const dvec3& p, dvec3& n) {
    dvec3 v = o.q.conj() * (p - o.c), h = o.half; if (o.trunk) { double r = (h.x + h.y) * .5, l = std::hypot(v.x, v.y), dz = std::fabs(v.z) - h.z; if (dz > l - r && dz > 0) { n = o.q * dvec3(0, 0, v.z > 0 ? 1 : -1); return dz; } n = l > 1e-6 ? o.q * (dvec3(v.x, v.y, 0) * (1 / l)) : o.q * dvec3(1, 0, 0); return maxv(l - r, dz); }
    dvec3 a(v.x / h.x, v.y / h.y, v.z / h.z); double k = length(a); if (k < 1e-6) { n = o.q * dvec3(0, 0, 1); return -minv(h.x, minv(h.y, h.z)); } dvec3 g(a.x / h.x, a.y / h.y, a.z / h.z); double gl = length(g); n = o.q * (g * (1 / gl)); return k * (k - 1) / gl; // primer orden: exacto sobre la superficie
}
bool plantaCerca(BodyId b, const dvec3& p, ScatterItem& it, dvec3& o) {
    const double R = body(b).radius; const dvec3 d = normalize(p); const dmat3 E = enuBasis(d); double mj = 1; bool ok = false; u64 ya[9]; int n = 0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { const double m = scatterLayer(b, 0).cell * .3; const u64 k = scatterKey(b, 0, normalize(d + (E.c[0] * (i * m) + E.c[1] * (j * m)) * (1 / R))); bool s = false; for (int z = 0; z < n; z++) s |= ya[z] == k; if (s) continue; ya[n++] = k; ScatterCell c; scatterCell(b, k, c); for (auto& z : c.v) { if (SP[z.sp].kind != SpKind::Tree) continue; const dvec3 w = c.o + dvec3(z.p) - p; const double l = length(w - d * dot(w, d)); if (l < mj) mj = l, it = z, o = c.o, ok = true; } } return ok; }
void rocksNear(BodyId b, const dvec3& dir, double radius, std::vector<Obstacle>& out) {
    out.clear(); if (b == SUN || !Terrain::get().ready(b)) return; struct C { ScatterCell c; u64 used; }; static std::mutex mu; static std::unordered_map<u64, C> cache; static u64 tick = 0; static int ver = -1; static u32 verM = 0; static BodyId cb = NO_BODY; std::lock_guard<std::mutex> g(mu); if (cb != b || ver != Terrain::get().version() || (b == EARTH && verM != Mundo::get().version())) { cache.clear(); cb = b; ver = Terrain::get().version(); verM = Mundo::get().version(); }
    double R = body(b).radius; dmat3 E = enuBasis(dir); dvec3 P = dir; tick++;
    for (int L = 0; L < 2; L++) { double ce = scatterLayer(b, L).cell * .7, m = radius + 6; int k = (int)std::ceil(m / ce); u64 seen[128]; int ns = 0; for (int j = -k; j <= k; j++) for (int i = -k; i <= k; i++) {
        u64 key = scatterKey(b, L, normalize(dir + (E.c[0] * (i * m / k) + E.c[1] * (j * m / k)) * (1 / R))); bool ya = false; for (int z = 0; z < ns; z++) ya |= seen[z] == key; if (ya || ns >= 128) continue; seen[ns++] = key; auto it = cache.find(key); if (it == cache.end()) { it = cache.emplace(key, C{}).first; scatterCell(b, key, it->second.c); } it->second.used = tick;
        for (auto& z : it->second.c.v) { const Species& s = SP[z.sp]; if (s.kind != SpKind::Rock && s.kind != SpKind::Tree && s.kind != SpKind::Log) continue; dvec3 q = it->second.c.o + dvec3(z.p), w = q - P * dot(q, P); double ext = z.s * maxv(s.hi.x - s.lo.x, s.hi.y - s.lo.y) * .6; if (length(w) > radius + ext || dot(q, P) < 0) continue; Obstacle o; o.q = dquat(z.q); o.half = dvec3(s.hi - s.lo) * (.5 * z.s); o.c = q + o.q * (dvec3(s.hi + s.lo) * (.5 * z.s)); o.trunk = s.kind == SpKind::Tree; out.push_back(o); } } }
    if (cache.size() > 600) for (auto it = cache.begin(); it != cache.end();) it = it->second.used + 400 < tick ? cache.erase(it) : std::next(it);
}

} // namespace ig

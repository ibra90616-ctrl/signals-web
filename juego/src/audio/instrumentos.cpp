// Instrumentos: cada uno se calcula al arrancar con su modelo (cuerda pulsada, cuerda golpeada, laminas, parches, conjuntos con armonicos ensanchados).
#include "audio/musica.h"

namespace ig::snd {

const InstDef INSTR[INST] = {
    //            fuente    z0  dz  nz var tabla  nivel  at   caida sost  rel   corte  fuerza kt  envio  vib cents Hz demora  q  apertura caida reparto
    /*piano*/    {I_PIANO,  28, 4, 18, 1, 0, 0,    0,    0,    1,    .20f, 6000,  1.6f, .25f, .22f, 0, 5, .3f, 0, 0, .2f, .55f},
    /*guitarra*/ {I_GUITAR, 38, 3, 16, 2, 0, 1,    0,    0,    1,    .10f, 8000,  1.4f, .2f,  .20f, 0, 5, .3f, 0, 0, .2f, .15f},
    /*bajo*/     {I_BASS,   26, 4, 8,  1, 0, 2,    0,    0,    1,    .10f, 1500,  1.f,  .2f,  .06f},
    /*piano el.*/{I_EP,     34, 5, 12, 1, 0, 0,    0,    0,    1,    .16f, 3800,  1.6f, .2f,  .24f, 0, 5, .3f, 0, 0, .2f, .35f},
    /*cuerdas*/  {I_STR,    34, 5, 13, 1,  2, 0,    .34f, 0,    1,    .42f, 4300,  1.7f, .35f, .42f, 5, 5.1f, .35f},
    /*coro*/     {I_CHOIR,  38, 5, 10, 1,  2, 4,    .55f, 0,    1,    .60f, 4200,  1.2f, .2f,  .55f, 6, 4.6f, .4f},
    /*trompa*/   {I_HORN,   34, 5, 10, 1, 1, 4,    .11f, .35f, .82f, .20f, 1800,  2.f,  .35f, .40f, 5, 4.9f, .5f},
    /*vidrio*/   {I_GLASS,  40, 6, 10, 1,  2, 4,    1.1f, 0,    1,    1.3f, 5200,  .8f,  .1f,  .60f, 3, 3.1f, .8f},
    /*pulso*/    {I_SAW,    28, 6, 10, 1, 1, 10,    .004f, .32f, .22f, .09f, 480,  1.6f, .45f, .22f, 0, 5, .3f, 1.1f, 2.3f, .16f},
    /*subgrave*/ {I_SUB,    30, 12, 3, 1, 1, 2,    .02f, 0,    1,    .12f, 900,   .4f,  .2f,  .02f},
    /*celesta*/  {I_CEL,    55, 4, 13, 1, 0, 0,    0,    0,    1,    .5f,  8500,  1.f,  .1f,  .50f, 0, 5, .3f, 0, 0, .2f, .5f},
    /*kalimba*/  {I_KAL,    50, 4, 11, 1, 0, 1,    0,    0,    1,    .25f, 7000,  1.f,  .1f,  .28f, 0, 5, .3f, 0, 0, .2f, .5f},
    /*marimba*/  {I_MAR,    43, 4, 12, 1, 0, 3,    0,    0,    1,    .20f, 9000,  1.2f, .1f,  .24f, 0, 5, .3f, 0, 0, .2f, .5f},
    /*cristal*/  {I_CRY,    50, 4, 13, 1, 0, 2,    0,    0,    1,    .35f, 9000,  1.f,  .1f,  .45f, 0, 5, .3f, 0, 0, .2f, .6f},
    /*quena*/    {I_QUENA,  57, 4, 9,  1, 1, -1,    .055f, 0,   1,    .10f, 5200,  1.f,  .2f,  .50f, 17, 5.3f, .28f},
    /*timbal*/   {I_TIMP,   36, 4, 5,  1, 0, 2,    0,    0,    1,    .28f,  2600,  1.6f, 0,    .40f},
    /*bombo*/    {I_BOMBO,  60, 1, 1,  2, 0, 6,    0,    0,    1,    .3f,  2600,  1.8f, 0,    .30f},
    /*aro*/      {I_ARO,    60, 1, 1,  2, 0, 11,    0,    0,    1,    .2f,  8000,  1.f,  0,    .30f},
    /*taiko*/    {I_TAIKO,  60, 1, 1,  2, 0, 5,    0,    0,    1,    .4f,  2200,  2.f,  0,    .40f},
    /*redoblante*/{I_SNARE, 60, 1, 1,  2, 0, 10,    0,    0,    1,    .1f,  8000,  1.4f, 0,    .30f},
    /*semillas*/ {I_SHAKER, 60, 1, 1,  2, 0, 11,    0,    0,    1,    .1f,  14000, .5f,  0,    .15f},
    /*tic*/      {I_TICK,   60, 1, 1,  2, 0, 7,    0,    0,    1,    .1f,  9000,  1.f,  0,    .35f},
    /*caja china*/{I_BLOCK, 60, 1, 1,  2, 0, 10,    0,    0,    1,    .1f,  8000,  1.f,  0,    .30f},
    /*platillo que crece*/{I_SWELL, 60, 1, 1, 1, 0, 4, 0, 0,   1,    .4f,  12000, .5f,  0,    .30f},
    /*platillo*/ {I_CRASH,  60, 1, 1,  1, 0, 7,    0,    0,    1,    .8f,  11000, 1.f,  0,    .35f},
    /*bombo suave*/{I_KICK, 60, 1, 1,  1, 0, 3,    0,    0,    1,    .1f,  1800,  1.f,  0,    .06f},
    /*charles*/  {I_HAT,    60, 1, 1,  2, 0, 11,    0,    0,    1,    .05f, 14000, .6f,  0,    .12f},
    /*yunque*/   {I_ANVIL,  60, 1, 1,  2, 0, 9,    0,    0,    1,    .4f,  7000,  1.4f, 0,    .40f},
    /*gong*/     {I_GONG,   60, 1, 1,  1, 0, 6,    0,    0,    1,    1.f,  3000,  1.f,  0,    .40f},
    /*cuerdas cortas*/{I_STR, 34, 5, 13, 1,  2, 8,   .012f, .16f, .30f, .07f, 4800, 1.7f, .35f, .30f},
    /*trompa solista*/{I_HORN, 34, 5, 10, 1, 1, -1,  .07f, .25f, .88f, .16f, 2500,  2.f,  .35f, .45f, 9, 5.1f, .45f},
};

// Cuerda pulsada: parciales con la amplitud que da el punto de pulsacion, dos planos de vibracion apenas desafinados y la caja de la guitarra.
static float body(float f, bool bass) { static const float F[] = {102, 204, 392, 545, 812, 2300}, Q[] = {7, 6, 7, 7, 5, 1.1f}, A[] = {1.5f, 1.7f, .9f, .7f, .5f, .5f}; float s = .42f; for (int i = 0; i < 6; i++) { float x = Q[i] * (f / F[i] - F[i] / f); s += A[i] / std::sqrt(1 + x * x); } if (bass) s = .8f + .3f * s; return s * std::sqrt(f / (f + 90)); }
static void pluck(Buf& o, Rnd& r, float f0, float pos, float bright, float T0, bool bass) {
    std::vector<Mode> m; float B = bass ? 6e-5f : 3.2e-5f * f0 / 200; int N = minv(64, (int)(11000 / f0)); for (int n = 1; n <= N; n++) { float f = f0 * (float)n * std::sqrt(1 + B * (float)(n * n)), a = std::fabs(std::sin(PIf * (float)n * pos)) / (float)n * std::exp(-f / bright) * body(f, bass) * r.jit(.12f), t = T0 / (1 + .0016f * f + sq(f / 2600)) * r.jit(.18f), d = f * (cents(r.range(.6f, 2.f)) - 1); m.push_back({f - d * .3f, t * .55f, a * .72f, 0}); m.push_back({f + d * .7f, t * 1.25f, a * .36f, .06f}); } modal(o, .001f, m, 1);
    float k = bass ? .5f : 1; modal(o, .001f, {{101, .16f, .10f * k, 0}, {206, .12f, .13f * k, 0}, {395, .07f, .07f * k, 0}, {560, .05f, .04f * k, 0}}, 1, .0004f); noise(o, 0, .05f, r, .7f, [=](float t) { return .10f * k * ad(t, .0006f, .0045f); }, [](float) { return 2100.f; }); noise(o, 0, .2f, r, .8f, [=](float t) { return .012f * ad(t, .002f, .04f); }, [](float) { return 900.f; });   // cuerpo, yema del dedo
}
static void strike(Buf& L, Buf& R, Rnd& r, float m) { // piano vertical con fieltro: martillo blando, tres cuerdas, doble caida
    float f0 = mtof(m), B = 1.7e-4f * std::exp2((m - 45) / 10); int N = minv(42, (int)(9500 / f0)); std::vector<Mode> a, b; for (int n = 1; n <= N; n++) {
        float f = f0 * (float)n * std::sqrt(1 + B * (float)(n * n)), hard = 950 + 4.6f * f0, A = (.12f + std::fabs(std::sin(PIf * (float)n * .118f))) / std::pow((float)n, .75f) * std::exp(-std::pow(f / hard, 1.05f)) * std::sqrt(f / (f + 130)), T = clampv(15 * std::pow(200 / f0, .5f) / (1 + std::pow(f / 700, 1.15f)), .12f, 14.f) * r.jit(.12f), d = f * (std::exp2(r.range(.35f, 1.1f) / 1200) - 1);
        for (int c = 0; c < 2; c++) { auto& q = c ? b : a; float g = A * r.jit(.16f); float ph = n == 1 ? 0.f : r.uni(); q.push_back({f - d * .5f, T * .42f, g * .75f, ph}); q.push_back({f + d, T * 1.35f, g * .24f, ph + .08f}); } }
    modal(L, .002f, a, 1); modal(R, .002f, b, 1); Buf k = buf(.35f); modal(k, .001f, {{74, .10f, .3f, 0}, {118, .12f, .34f, 0}, {187, .09f, .26f, 0}, {310, .06f, .16f, 0}, {520, .04f, .08f, 0}}, .10f, .0012f); noise(k, 0, .12f, r, .6f, [](float t) { return .030f * ad(t, .002f, .016f); }, [](float) { return 650.f; }); add(L, k); add(R, k, .0003f, .9f); }
static void lamina(Buf& o, Rnd& r, float f0, std::initializer_list<Mode> k, float T, float soft) { std::vector<Mode> m; for (const Mode& x : k) { float f = f0 * x.f; m.push_back({f, T * x.t60, x.a, 0}); m.push_back({f * (1 + .0009f * r.uni()), T * x.t60 * .8f, x.a * .35f, .1f}); } modal(o, .001f, m, 1, soft); }
static Buf metal(Rnd& r, float T, float lo, float hi, int n) { Buf o = buf(T); std::vector<Mode> m; for (int i = 0; i < n; i++) { float f = lo * std::pow(hi / lo, r.uni()); m.push_back({f, clampv(T * 1.3f / (1 + sq(f / 5200)), .2f, T * 1.6f), r.range(.4f, 1.f) * std::pow(f / 1000, .15f), r.uni()}); } modal(o, 0, m, 1); return o; }

static float kloud(const Buf& L, const Buf& R, float win) { // valor eficaz con filtro K de la ventana mas fuerte
    const int W = (int)(win * SRf), H = W / 4; double best = 1e-9; for (const Buf* b : {&L, &R}) { if (b->empty()) continue; Loudness k; std::vector<double> e(1, 0); double s = 0; for (size_t i = 0; i < b->size(); i++) { float y = k.b[0](k.a[0]((*b)[i])); s += y * y; if ((i + 1) % (size_t)H == 0) e.push_back(s); } e.push_back(s); for (size_t i = 0; i + 1 < e.size(); i++) best = maxv(best, (e[minv(i + 4, e.size() - 1)] - e[i]) / W); } return (float)std::sqrt(best);
}
void renderInst(int in, int zi, int var, Buf& L, Buf& R, bool& loop) {
    const InstDef& d = INSTR[in]; float m = (float)(d.z0 + d.dz * zi), f0 = mtof(m); Rnd r((u32)(in * 911 + zi * 37 + var * 7 + 3)); loop = d.tab > 0; L.clear(); R.clear(); const int N = 1 << 17, H = 1 << 16; u32 sd = r.bits();
    switch (in) {
    case I_PIANO: L = buf(clampv(6.2f - .045f * (m - 28), 2.2f, 5.6f)); R = L; strike(L, R, r, m); cut(L, 34, 0); cut(R, 34, 0); fade(L, .0035f, 1.f); fade(R, .0035f, 1.f); break;
    case I_GUITAR: L = buf(clampv(4.6f - .05f * (m - 38), 2.f, 4.6f)); pluck(L, r, f0, var ? .215f : .175f, 2600, 6.2f, false); cut(L, 60, 0); fade(L, 0, .9f); break;
    case I_BASS: L = buf(3.4f); pluck(L, r, f0, .24f, 900, 5.5f, true); drive(L, .8f); fade(L, 0, .9f); break;
    case I_EP: L = buf(4.2f); lamina(L, r, f0, {{1, 1, 1, 0}, {2, .8f, .22f, 0}, {3, .6f, .1f, 0}, {4, .45f, .04f, 0}, {6.27f, .09f, .10f, 0}, {17.5f, .02f, .05f, 0}}, clampv(6.f * std::pow(200 / f0, .4f), 1.6f, 7.f), .00012f); for (float& x : L) x = sat(x * 1.1f + .10f * x * x) - .0f; cut(L, 40, 0); fade(L, 0, 1.2f); break;
    case I_STR: L = padTable(N, f0, sd, minv(230, (int)(15000 / f0)), 34, 1.f, [](int n, float f) { static const float F[] = {290, 460, 700, 1150, 2900}, G[] = {1.2f, 1.1f, .7f, .8f, .9f}; float s = .55f; for (int i = 0; i < 5; i++) s += G[i] * std::exp(-sq(std::log2(f / F[i]) / .33f)); return s / std::pow((float)n, 1.05f) * std::exp(-f / 7500); }, [](float f) { return .00018f * std::exp(-sq(std::log2(maxv(f, 1.f) / 2400) / 1.1f)); }, .12f); break;
    case I_CHOIR: L = padTable(N, f0, sd, minv(200, (int)(13000 / f0)), 26, .9f, [](int n, float f) { static const float F[] = {520, 920, 2650, 3500}, G[] = {1.6f, 1.05f, .34f, .2f}, W[] = {.28f, .22f, .16f, .16f}; float s = .10f; for (int i = 0; i < 4; i++) s += G[i] * std::exp(-sq(std::log2(f / F[i]) / W[i])); return s / std::pow((float)n, .55f); }, [](float f) { return .00030f * std::exp(-sq(std::log2(maxv(f, 1.f) / 3000) / .9f)); }, .12f); break;
    case I_HORN: L = padTable(N, f0, sd, minv(110, (int)(9000 / f0)), 9, 1.f, [](int n, float f) { return (.5f + 1.1f * std::exp(-sq(std::log2(f / 480) / .8f))) / (std::pow((float)n, .55f) * (1 + std::pow(f / 1500, 2.6f))); }, nullptr, .82f); break;
    case I_GLASS: L = padTable(N, f0, sd, 12, 11, .8f, [](int n, float) { static const float A[13] = {0, 1, .5f, .32f, .1f, .2f, .05f, .03f, .12f, .02f, .04f, 0, .05f}; return A[n]; }, [](float f) { return .00008f * std::exp(-sq(std::log2(maxv(f, 1.f) / 5000) / .8f)); }, .35f); break;
    case I_SAW: L = padTable(H, f0, sd, minv(220, (int)(15000 / f0)), 7, 1.f, [](int n, float f) { return std::exp(-f / 9000) / (float)n; }, nullptr, .7f); break;
    case I_SUB: { int cyc = (int)std::round(f0 * (float)H / SRf); L = Buf((size_t)H); for (int i = 0; i < H; i++) { float p = (float)std::fmod((double)i * cyc / H, 1.); L[(size_t)i] = 1.3f * (sinr(p) + .16f * sinr(p * 2) + .06f * sinr(p * 3)); } break; }
    case I_CEL: L = buf(clampv(4.2f - .04f * (m - 55), 1.8f, 4.2f)); lamina(L, r, f0, {{1, 1, 1, 0}, {2.76f, .22f, .16f, 0}, {4.02f, .3f, .05f, 0}, {5.4f, .08f, .08f, 0}, {8.93f, .03f, .04f, 0}}, clampv(4.4f * std::pow(500 / f0, .45f), 1.f, 5.f), .00016f); noise(L, 0, .03f, r, .8f, [](float t) { return .03f * ad(t, .0004f, .004f); }, [](float) { return 1800.f; }); fade(L, 0, .8f); break;
    case I_KAL: L = buf(1.9f); lamina(L, r, f0, {{1, 1, 1, 0}, {2.01f, .4f, .06f, 0}, {5.92f, .10f, .13f, 0}, {11.6f, .03f, .05f, 0}}, clampv(1.9f * std::pow(400 / f0, .35f), .7f, 2.3f), .00014f); modal(L, .001f, {{172, .09f, .16f, 0}, {330, .06f, .08f, 0}}, 1, .0006f); fade(L, 0, .5f); break;
    case I_MAR: L = buf(1.5f); lamina(L, r, f0, {{1, 1, 1, 0}, {3.93f, .16f, .20f, 0}, {9.3f, .04f, .06f, 0}}, clampv(1.15f * std::pow(300 / f0, .5f), .3f, 1.9f), .0003f); noise(L, 0, .03f, r, .8f, [](float t) { return .05f * ad(t, .0004f, .003f); }, [](float) { return 1200.f; }); fade(L, 0, .4f); break;
    case I_CRY: L = buf(2.6f); lamina(L, r, f0, {{1, 1, .8f, 0}, {2.32f, .55f, .32f, 0}, {4.25f, .3f, .18f, 0}, {6.63f, .16f, .10f, 0}, {9.38f, .09f, .05f, 0}}, clampv(2.8f * std::pow(400 / f0, .4f), .9f, 3.4f), .00006f); fade(L, 0, .8f); break;
    case I_QUENA: L = padTable(N, f0, sd, 9, 3.2f, 1.f, [](int n, float) { static const float A[10] = {0, 1, .36f, .24f, .07f, .06f, .025f, .02f, .01f, .008f}; return A[n]; }, [f0](float f) { return .0034f * (std::exp(-sq(std::log2(maxv(f, 1.f) / (f0 * 1.5f)) / .8f)) + .5f * std::exp(-sq(std::log2(maxv(f, 1.f) / 4200) / .7f))); }, .9f); break;
    // --- percusion ---
    case I_TIMP: L = buf(3.f); modal(L, .001f, {{f0, 2.6f, 1, 0}, {f0 * 1.5f, 1.9f, .6f, 0}, {f0 * 1.985f, 1.4f, .4f, 0}, {f0 * 2.44f, 1.f, .25f, 0}, {f0 * 2.89f, .8f, .16f, 0}, {f0 * .84f, .35f, .5f, 0}}, 1, .0012f); noise(L, 0, .1f, r, .6f, [](float t) { return .25f * ad(t, .001f, .012f); }, [](float) { return 420.f; }, 1); fade(L, 0, .8f); break;
    case I_BOMBO: { L = buf(1.6f); float f = 61 * r.jit(.02f); tone(L, .001f, 1.4f, [=](float t) { return f * (1 + .42f * std::exp(-t / .028f)); }, [](float t) { return minv(1.f, t / .0015f) * std::exp(-t / .24f); }); modal(L, .001f, {{f * 1.62f, .5f, .34f, 0}, {f * 2.2f, .35f, .2f, 0}, {f * 2.95f, .25f, .12f, 0}, {f * 3.6f, .18f, .08f, 0}}, 1, .001f); noise(L, 0, .2f, r, .6f, [](float t) { return .32f * ad(t, .0008f, .014f); }, [](float) { return 700.f; }, 1); fade(L, 0, .4f); break; }
    case I_ARO: L = buf(.35f); modal(L, .001f, {{880 * r.jit(.03f), .07f, .7f, 0}, {1460 * r.jit(.03f), .05f, .6f, 0}, {2320, .035f, .4f, 0}, {3700, .02f, .25f, 0}}, 1, .00012f); noise(L, 0, .03f, r, .8f, [](float t) { return .4f * ad(t, .0003f, .003f); }, [](float) { return 2600.f; }); break;
    case I_TAIKO: { L = buf(2.4f); float f = 54 * r.jit(.02f); tone(L, .001f, 2.2f, [=](float t) { return f * (1 + .55f * std::exp(-t / .035f)); }, [](float t) { return minv(1.f, t / .0012f) * (.75f * std::exp(-t / .16f) + .35f * std::exp(-t / .5f)); }); modal(L, .001f, {{f * 1.59f, .8f, .42f, 0}, {f * 2.14f, .6f, .26f, 0}, {f * 2.65f, .45f, .18f, 0}, {f * 3.5f, .3f, .12f, 0}, {f * 4.6f, .2f, .08f, 0}}, 1, .0008f); noise(L, 0, .3f, r, .6f, [](float t) { return .55f * ad(t, .0006f, .018f); }, [](float t) { return 500 + 1800 * std::exp(-t / .02f); }, 1); tail(L, .9f, 900, .12f, 5); fade(L, 0, .7f); break; }
    case I_SNARE: L = buf(.5f); modal(L, .001f, {{188, .12f, .5f, 0}, {331, .09f, .35f, 0}, {472, .06f, .2f, 0}}, 1, .0004f); noise(L, 0, .4f, r, .5f, [](float t) { return .55f * ad(t, .0008f, .05f); }, [](float) { return 3800.f; }); noise(L, 0, .4f, r, .7f, [](float t) { return .2f * ad(t, .003f, .09f); }, [](float) { return 6500.f; }); fade(L, 0, .15f); break;
    case I_SHAKER: L = buf(.16f); noise(L, 0, .15f, r, .8f, [=](float t) { return .5f * hump(t, var ? .035f : .022f, .085f); }, [](float) { return 7200.f; }); noise(L, 0, .15f, r, 1.4f, [=](float t) { return .3f * hump(t, var ? .035f : .022f, .1f); }, [](float) { return 4300.f; }); break;
    case I_TICK: L = buf(.2f); modal(L, .001f, {{var ? 1720.f : 2060.f, .035f, .7f, 0}, {3390, .02f, .4f, 0}, {5200, .012f, .3f, 0}, {620, .04f, .25f, 0}}, 1, .00008f); noise(L, 0, .02f, r, .8f, [](float t) { return .25f * ad(t, .0002f, .0015f); }, [](float) { return 4200.f; }); break;
    case I_BLOCK: { L = buf(.3f); float f = var ? 760.f : 1010.f; modal(L, .001f, {{f, .09f, 1, 0}, {f * 1.51f, .05f, .4f, 0}, {f * 2.68f, .03f, .2f, 0}}, 1, .00015f); noise(L, 0, .02f, r, .8f, [](float t) { return .2f * ad(t, .0003f, .002f); }, [](float) { return 2500.f; }); break; }
    case I_SWELL: case I_CRASH: { float T = in == I_SWELL ? 5.f : 4.5f; L = metal(r, T, 340, 12500, 150); R = metal(r, T, 340, 12500, 150); for (Buf* o : {&L, &R}) { normRms(*o, .2f); if (in == I_SWELL) { for (size_t i = 0; i < o->size(); i++) (*o)[i] = 0; Buf q = metal(r, T, 340, 12500, 90); std::reverse(q.begin(), q.end()); normRms(q, .2f); noise(q, 0, T, r, .5f, [](float t) { return .16f * std::pow(minv(t / 3.4f, 1.f), 2.2f); }, [](float t) { return 3000 + 1200 * t; }); for (size_t i = 0; i < q.size(); i++) { float t = (float)i * DT, e = t < 3.4f ? std::pow(t / 3.4f, 2.6f) : std::exp(-(t - 3.4f) / .45f); (*o)[i] = q[i] * e; } } else noise(*o, 0, T, r, .5f, [](float t) { return .5f * ad(t, .002f, .35f) + .1f * ad(t, .01f, 1.1f); }, [](float t) { return 6200 - 700 * t; }); cut(*o, 280, 0); fade(*o, .01f, 1.2f); } break; }
    case I_KICK: L = buf(.6f); tone(L, .001f, .5f, [](float t) { return 47 + 62 * std::exp(-t / .022f); }, [](float t) { return minv(1.f, t / .002f) * std::exp(-t / .1f); }); noise(L, 0, .05f, r, .7f, [](float t) { return .12f * ad(t, .0008f, .006f); }, [](float) { return 900.f; }); fade(L, 0, .2f); break;
    case I_HAT: L = metal(r, .2f, 3800, 14000, 40); normRms(L, .2f); for (size_t i = 0; i < L.size(); i++) L[i] *= std::exp(-(float)i * DT / (var ? .035f : .018f)); noise(L, 0, .15f, r, .5f, [=](float t) { return .5f * ad(t, .0004f, var ? .03f : .015f); }, [](float) { return 8500.f; }, 2); fade(L, 0, .05f); break;
    case I_ANVIL: L = buf(1.8f); modal(L, .001f, bar(r, var ? 1180.f : 940.f, 6, .0036f, -.15f), 1, .0001f); noise(L, 0, .03f, r, .8f, [](float t) { return .3f * ad(t, .0002f, .003f); }, [](float) { return 3600.f; }); modal(L, .001f, {{210, .08f, .3f, 0}}, 1); tail(L, 1.2f, 2600, .14f, 9); fade(L, 0, .5f); break;
    case I_GONG: { L = buf(7.5f); R = buf(7.5f); for (Buf* o : {&L, &R}) { std::vector<Mode> q; for (int i = 0; i < 70; i++) { float f = 58 * std::pow(18.f, r.uni()); q.push_back({f, 7.5f / (1 + f / 700), r.range(.3f, 1.f) / std::pow(f / 58, .35f), r.uni()}); } q.push_back({64.f, 8, 2.4f, 0}); q.push_back({96.5f, 7, 1.4f, 0}); modal(*o, .001f, q, 1, .002f); for (size_t i = 0; i < o->size(); i++) { float t = (float)i * DT; (*o)[i] *= .35f + .65f * minv(1.f, t / .25f); } fade(*o, .002f, 2.5f); } break; }
    default: L = buf(.1f); break;
    }
    float g = .1f / kloud(L, R, in >= I_TIMP ? .1f : .25f); gain(L, g); if (!R.empty()) gain(R, g);      // todas las notas con la misma sonoridad: -20 dB con filtro K en la ventana mas fuerte
}

} // namespace ig::snd

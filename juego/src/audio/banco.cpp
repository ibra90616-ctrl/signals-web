#include "audio/banco.h"

namespace ig::snd {

// ---------- Banco ----------
const Clip* Bank::make(const Buf& L, const Buf* R, float gain, bool loop, float root) {
    auto c = new Clip; c->ch = R ? 2 : 1; c->n = (int)L.size(); c->loop = loop; c->root = root; float pk = 1e-6f; for (float x : L) pk = maxv(pk, std::fabs(x)); if (R) for (float x : *R) pk = maxv(pk, std::fabs(x));
    int P = Clip::PAD, ch = c->ch, n = c->n; c->mem.reset(new i16[(size_t)((n + 2 * P) * ch)]()); i16* d = c->mem.get() + P * ch; float k = 32767.f / pk; c->g = pk / 32767.f * gain; const int fi = 24, fo = 240;
    for (int i = 0; i < n; i++) { float e = 1; if (!loop) { if (i < fi) e = (float)i / fi; if (n - 1 - i < fo) e *= (float)(n - 1 - i) / fo; } for (int j = 0; j < ch; j++) d[i * ch + j] = (i16)std::lround((j ? (*R)[(size_t)i] : L[(size_t)i]) * k * e); }
    if (loop) for (int i = 0; i < P * ch; i++) { d[n * ch + i] = d[i]; d[-1 - i] = d[n * ch - 1 - i]; }
    c->d = d; return c;
}
void Bank::run() { FlushDenormals fd; for (;;) { int i = next_++; if (i >= (int)jobs_.size() || quit_) return; jobs_[(size_t)i](); done_++; } }
void Bank::start(int threads) {
    std::vector<std::function<void()>> mine; for (int s = 0; s < FX_COUNT; s++) for (int v = 0; v < sndInfo(s).var; v++) mine.push_back([this, s, v] { Buf L, R; renderSnd(s, v, L, R); c_[s * VAR + v].store(make(L, R.empty() ? nullptr : &R), std::memory_order_release); });
    jobs_.insert(jobs_.begin(), mine.begin(), mine.end()); total_ = (int)jobs_.size(); done_ = 0; next_ = 0; quit_ = false; for (int i = 0; i < threads; i++) th_.emplace_back([this] { run(); });
}
void Bank::wait() { for (auto& t : th_) t.join(); th_.clear(); }
void Bank::stop() { quit_ = true; wait(); for (auto& c : c_) { delete c.load(); c = nullptr; } jobs_.clear(); }

// ---------- Primera version: receta unica por tabla (golpe grave + ruido filtrado + modos + granos) ----------
struct Rec { const char* id; float dur; float tf0, tf1, ttau, ta; float nf0, nf1, nq, natt, ntau, na; float mf; int mn; float msp, mt, ma; float grate, gdur, ga; SndInfo i; };
static const Rec REC[] = {
    // id           dur   golpe f0 f1 tau  amp   ruido f0  f1   q   ataque tau  amp    modos f n  razon t60  amp  granos/s dur amp   nivel ref envio tono vol prio var
    {"UiHover",     .06f, 0, 0, 0, 0,            3500, 2500, .8f, .001f, .008f, .3f,   1900, 2, 1.51f, .04f, .5f,  0, 0, 0,          {-26, 1, 0, .02f, 1, 1, 3}},
    {"UiClick",     .1f,  420, 220, .012f, .5f,  3200, 1800, .8f, .0005f, .006f, .5f,  1250, 2, 1.5f, .06f, .5f,   0, 0, 0,          {-17, 1, 0, .02f, 1, 2, 3}},
    {"UiBack",      .12f, 320, 160, .015f, .6f,  2200, 1200, .8f, .0005f, .007f, .4f,  840, 2, 1.5f, .07f, .5f,    0, 0, 0,          {-17, 1, 0, .02f, 1, 2, 3}},
    {"UiError",     .32f, 180, 150, .1f, .8f,    900, 600, .7f, .002f, .05f, .2f,      233, 3, 2.02f, .22f, .5f,   0, 0, 0,          {-15, 1, 0, 0, 0, 3, 1}},
    {"UiOpen",      .35f, 0, 0, 0, 0,            700, 3200, 1.2f, .09f, .08f, .4f,     587, 3, 1.5f, .25f, .3f,    0, 0, 0,          {-19, 1, 0, 0, 0, 2, 1}},
    {"UiTab",       .09f, 520, 340, .01f, .4f,   2800, 2000, .8f, .0005f, .005f, .4f,  1480, 2, 1.5f, .05f, .5f,   0, 0, 0,          {-19, 1, 0, .02f, 1, 2, 3}},
    {"PartPick",    .16f, 260, 340, .02f, .5f,   2600, 3400, 1, .002f, .02f, .4f,      980, 4, 1.62f, .09f, .5f,   0, 0, 0,          {-16, 1, 0, .04f, 1, 2, 3}},
    {"PartSnap",    .3f,  190, 90, .03f, 1,      2400, 1200, .7f, .0004f, .012f, .7f,  760, 7, 1.47f, .22f, .6f,   0, 0, 0,          {-12, 1, 0, .04f, 1, 3, 4}},
    {"PartDrop",    .35f, 140, 70, .05f, 1,      1200, 600, .6f, .0006f, .02f, .5f,    430, 6, 1.6f, .18f, .4f,    0, 0, 0,          {-14, 1, 0, .05f, 1, 2, 3}},
    {"PartDelete",  .35f, 240, 60, .06f, .6f,    3000, 400, .9f, .002f, .06f, .6f,     0, 0, 0, 0, 0,              90, .2f, .3f,     {-15, 1, 0, .03f, 1, 2, 3}},
    {"PartRotate",  .09f, 380, 300, .008f, .4f,  3800, 3000, 1, .0004f, .005f, .5f,    1700, 3, 1.4f, .04f, .5f,   0, 0, 0,          {-20, 1, 0, .05f, 1, 1, 4}},
    {"Paint",       .55f, 0, 0, 0, 0,            5200, 4200, .7f, .03f, .16f, 1,       0, 0, 0, 0, 0,              0, 0, 0,          {-18, 1, 0, .05f, 1, 2, 3}},
    {"Save",        .9f,  0, 0, 0, 0,            0, 0, 1, 0, 0, 0,                     587, 3, 1.498f, .8f, 1,     0, 0, 0,          {-17, 1, 0, 0, 0, 3, 1}},
    {"Achievement", 2.4f, 0, 0, 0, 0,            0, 0, 1, 0, 0, 0,                     587, 5, 1.335f, 2.f, 1,     0, 0, 0,          {-12, 1, 0, 0, 0, 5, 1}},
    {"Cash",        .9f,  300, 180, .02f, .4f,   4200, 3000, .8f, .0005f, .02f, .4f,   2100, 6, 1.31f, .6f, .7f,   22, .3f, .5f,     {-14, 1, 0, .02f, 1, 3, 2}},
    {"StageClick",  .18f, 260, 130, .012f, 1,    2600, 1500, .8f, .0004f, .007f, .8f,  900, 5, 1.55f, .07f, .6f,   0, 0, 0,          {-12, 2, .1f, .03f, 1, 5, 3}},
    {"Pyro",        1.4f, 150, 48, .07f, 1.4f,   5000, 300, .5f, .0002f, .05f, 1.6f,   420, 8, 1.42f, .5f, .4f,    60, .3f, .5f,     {-2, 16, .35f, .05f, 1, 7, 3}},
    {"Pneumatic",   .8f,  110, 60, .05f, .8f,    3200, 1200, .6f, .004f, .14f, 1,      310, 5, 1.6f, .15f, .5f,    0, 0, 0,          {-8, 9, .2f, .05f, 1, 6, 3}},
    {"Latch",       .3f,  180, 100, .015f, .8f,  2400, 1600, .7f, .0004f, .01f, .8f,   620, 7, 1.5f, .16f, .7f,    0, 0, 0,          {-11, 4, .15f, .04f, 1, 5, 4}},
    {"ValveOpen",   1.1f, 220, 110, .012f, .7f,  4200, 3000, .6f, .02f, .3f, .7f,      800, 4, 1.6f, .06f, .5f,    0, 0, 0,          {-14, 5, .15f, .05f, 1, 4, 3}},
    {"Igniter",     1.f,  90, 60, .06f, .5f,     1800, 900, .5f, .02f, .25f, .8f,      0, 0, 0, 0, 0,              140, .8f, .8f,    {-10, 7, .2f, .05f, 1, 5, 3}},
    {"Umbilical",   1.1f, 120, 60, .04f, 1,      3400, 1400, .6f, .002f, .2f, .8f,     260, 7, 1.52f, .35f, .5f,   0, 0, 0,          {-7, 12, .3f, .04f, 1, 6, 2}},
    {"ClampRelease", 1.4f, 85, 38, .1f, 1.6f,    1500, 500, .5f, .0008f, .05f, .9f,    150, 9, 1.46f, .7f, .8f,    0, 0, 0,          {-4, 18, .35f, .04f, 1, 7, 2}},
    {"WaterSplash", 1.3f, 240, 110, .05f, .7f,   2600, 1100, .5f, .006f, .2f, 1,       0, 0, 0, 0, 0,              120, .9f, .5f,    {-8, 8, .2f, .06f, 1, 5, 3}},
    {"WaterBurst",  1.2f, 200, 80, .04f, 1.3f,   3600, 900, .5f, .0004f, .09f, 1.4f,   0, 0, 0, 0, 0,              110, .8f, .5f,    {-3, 12, .25f, .06f, 1, 7, 3}},
    {"ExplosionSmall", 2.4f, 120, 40, .16f, 1.4f, 3500, 160, .4f, .0004f, .2f, 1.8f,   0, 0, 0, 0, 0,              40, 1, .4f,       {-1, 45, .5f, .06f, 1, 8, 3}},
    {"Explosion",   4.5f, 85, 28, .35f, 1.4f,    2600, 90, .4f, .0006f, .55f, 2,       0, 0, 0, 0, 0,              35, 2.2f, .4f,    {0, 120, .6f, .05f, 1, 9, 3}},
    {"ExplosionBig", 7.f, 60, 21, .7f, 1.5f,     2000, 60, .4f, .001f, 1.1f, 2,        0, 0, 0, 0, 0,              25, 4, .4f,       {0, 320, .7f, .05f, 1, 10, 3}},
    {"MetalBreak",  1.7f, 130, 55, .05f, 1.2f,   3800, 1200, .5f, .0003f, .06f, 1.2f,  210, 14, 1.31f, .8f, .6f,   45, .8f, .5f,     {-3, 20, .35f, .08f, 1, 7, 4}},
    {"MetalCrush",  1.9f, 90, 50, .1f, 1,        1600, 700, .5f, .02f, .3f, .7f,       160, 12, 1.33f, .5f, .6f,   70, 1.2f, .8f,    {-4, 20, .35f, .08f, 1, 7, 3}},
    {"WoodCrack",   .7f,  260, 140, .015f, .8f,  3000, 1500, .7f, .0002f, .01f, 1.1f,  520, 8, 1.41f, .05f, .9f,   60, .35f, .7f,    {-6, 7, .2f, .1f, 1, 5, 4}},
    {"PlasticPop",  .4f,  320, 190, .02f, 1.2f,  3400, 1800, .7f, .0002f, .015f, .9f,  700, 5, 1.6f, .04f, .5f,    80, .15f, .4f,    {-7, 6, .2f, .08f, 1, 5, 4}},
    {"Clank",       .9f,  0, 0, 0, 0,            4200, 3000, .7f, .0002f, .004f, .7f,  780, 9, 1.37f, .55f, 1,     0, 0, 0,          {-10, 5, .25f, .12f, 2, 4, 5}},
    {"ChuteDeploy", 1.2f, 160, 80, .03f, .7f,    2600, 1200, .5f, .02f, .25f, 1,       0, 0, 0, 0, 0,              50, .9f, .6f,     {-7, 14, .3f, .06f, 1, 6, 3}},
    {"ChuteOpen",   1.6f, 95, 45, .09f, 1.6f,    1400, 400, .5f, .003f, .1f, 1.4f,     0, 0, 0, 0, 0,              24, 1.2f, .8f,    {-3, 25, .35f, .06f, 1, 7, 3}},
    {"ChuteTear",   1.1f, 0, 0, 0, 0,            2800, 3600, .6f, .02f, .25f, .8f,     0, 0, 0, 0, 0,              190, .8f, 1,      {-6, 14, .25f, .08f, 1, 6, 3}},
    {"GroundHit",   1.1f, 80, 36, .07f, 1.6f,    900, 250, .5f, .001f, .06f, 1.2f,     0, 0, 0, 0, 0,              60, .5f, .4f,     {-4, 16, .3f, .08f, 1, 6, 3}},
    {"LegDeploy",   1.6f, 100, 55, .06f, 1,      2600, 1300, .6f, .05f, .3f, .7f,      240, 8, 1.45f, .4f, .7f,    0, 0, 0,          {-7, 14, .3f, .04f, 1, 6, 2}},
    {"Servo",       .6f,  0, 0, 0, 0,            1800, 2200, 1.5f, .04f, .2f, .3f,     640, 4, 2.f, .5f, .5f,      0, 0, 0,          {-16, 4, .15f, .05f, 1, 3, 3}},
    {"DockContact", 1.3f, 75, 48, .08f, 1.4f,    800, 400, .6f, .002f, .05f, .7f,      130, 8, 1.41f, .6f, .6f,    0, 0, 0,          {-8, 10, .2f, .04f, 1, 6, 2}},
    {"DockLatch",   1.6f, 110, 60, .04f, 1.2f,   1700, 900, .7f, .0008f, .02f, .8f,    280, 8, 1.44f, .3f, .7f,    6, 1.2f, 1,       {-8, 10, .2f, .03f, 1, 6, 2}},
    {"Beep",        .14f, 0, 0, 0, 0,            0, 0, 1, 0, 0, 0,                     1000, 1, 2, .8f, 1,         0, 0, 0,          {-16, 5, .1f, 0, 0, 5, 1}},
    {"BeepHigh",    .5f,  0, 0, 0, 0,            0, 0, 1, 0, 0, 0,                     2000, 1, 2, 2.5f, 1,        0, 0, 0,          {-16, 5, .1f, 0, 0, 6, 1}},
    {"Alarm",       1.2f, 0, 0, 0, 0,            0, 0, 1, 0, 0, 0,                     880, 3, 2, 3.f, 1,          0, 0, 0,          {-13, 6, .15f, 0, 0, 8, 1}},
    {"RadioIn",     .27f, 0, 0, 0, 0,            2500, 2500, .7f, .002f, .1f, .1f,     2525, 1, 2, 9.f, 1,         0, 0, 0,          {-20, 1, 0, 0, 0, 5, 1}},
    {"RadioOut",    .27f, 0, 0, 0, 0,            2500, 2500, .7f, .002f, .1f, .1f,     2475, 1, 2, 9.f, 1,         0, 0, 0,          {-20, 1, 0, 0, 0, 5, 1}},
    {"SonicBoom",   3.2f, 38, 20, .12f, 2,       700, 90, .4f, .0005f, .25f, 1.4f,     0, 0, 0, 0, 0,              0, 0, 0,          {-1, 3000, .6f, .04f, 1, 9, 3}},
    {"DoorOpen",    .9f,  160, 90, .02f, .7f,    1800, 1100, .7f, .001f, .015f, .7f,   420, 6, 1.5f, .1f, .6f,     0, 0, 0,          {-13, 4, .25f, .04f, 1, 4, 3}},
    {"DoorClose",   .8f,  95, 50, .05f, 1.4f,    1200, 500, .6f, .0008f, .03f, .9f,    240, 7, 1.5f, .16f, .6f,    0, 0, 0,          {-10, 5, .3f, .04f, 1, 4, 3}},
    {"PumpBike",    .7f,  120, 90, .03f, .4f,    1500, 2600, .7f, .12f, .12f, 1,       0, 0, 0, 0, 0,              0, 0, 0,          {-14, 3, .1f, .04f, 1, 4, 4}},
    {"FootGrass",   .32f, 95, 60, .025f, .8f,    3200, 2000, .5f, .012f, .05f, .6f,    0, 0, 0, 0, 0,              260, .2f, .7f,    {-20, 2.5f, .05f, .08f, 2, 1, 6}},
    {"FootConcrete", .3f, 120, 70, .015f, 1,     1900, 1100, .6f, .001f, .02f, .8f,    340, 5, 1.6f, .04f, .5f,    90, .12f, .3f,    {-18, 3, .12f, .08f, 2, 1, 6}},
    {"FootMetal",   .6f,  130, 80, .015f, .8f,   2200, 1500, .6f, .0008f, .012f, .6f,  260, 9, 1.43f, .3f, .8f,    0, 0, 0,          {-16, 4, .2f, .06f, 2, 1, 6}},
    {"FootRegolith", .4f, 80, 50, .03f, 1,       700, 420, .5f, .015f, .07f, 1,        0, 0, 0, 0, 0,              200, .25f, .5f,   {-20, 2, 0, .08f, 2, 1, 6}},
    {"Jump",        .4f,  110, 60, .03f, .7f,    1300, 700, .5f, .02f, .07f, .8f,      0, 0, 0, 0, 0,              120, .2f, .4f,    {-20, 2, .05f, .08f, 2, 1, 3}},
    {"Breath",      2.6f, 0, 0, 0, 0,            900, 1300, .7f, .5f, .5f, 1,          0, 0, 0, 0, 0,              0, 0, 0,          {-24, 1, 0, .04f, 1, 2, 3}},
    {"IgnBig",      2.6f, 58, 26, .22f, 2,       1600, 120, .4f, .003f, .35f, 1.6f,    0, 0, 0, 0, 0,              50, 1.2f, .5f,    {-2, 260, .5f, .05f, 1, 9, 3}},
    {"IgnMid",      1.4f, 95, 45, .12f, 1.6f,    2600, 300, .4f, .002f, .18f, 1.4f,    0, 0, 0, 0, 0,              60, .6f, .5f,     {-5, 60, .4f, .05f, 1, 8, 3}},
    {"IgnSmall",    .6f,  180, 90, .05f, 1.2f,   4200, 900, .5f, .001f, .07f, 1.2f,    0, 0, 0, 0, 0,              80, .2f, .5f,     {-9, 14, .25f, .05f, 1, 6, 3}},
    {"IgnModel",    .25f, 400, 220, .015f, .8f,  6000, 3000, .6f, .001f, .03f, 1.2f,   0, 0, 0, 0, 0,              120, .1f, .5f,    {-12, 6, .15f, .05f, 1, 5, 3}},
    {"Cut",         1.6f, 60, 32, .15f, .8f,     900, 160, .5f, .01f, .3f, 1.2f,       0, 0, 0, 0, 0,              30, .8f, .5f,     {-9, 150, .5f, .05f, 1, 7, 3}},
    {"WaterPop",    .5f,  230, 120, .03f, 1.4f,  2400, 1200, .5f, .002f, .06f, 1.2f,   0, 0, 0, 0, 0,              60, .25f, .4f,    {-7, 9, .25f, .06f, 1, 6, 3}},
    {"Gas",         .3f,  140, 80, .02f, .6f,    4600, 3200, .6f, .003f, .05f, 1,      0, 0, 0, 0, 0,              0, 0, 0,          {-14, 8, .15f, .05f, 1, 4, 3}},
};
static_assert(sizeof REC / sizeof *REC == FX_COUNT);
const SndInfo& sndInfo(int s) { return REC[s].i; }

void renderSnd(int s, int v, Buf& L, Buf& R) {
    const Rec& c = REC[s]; Rnd r((u32)(s * 97 + v * 13 + 5)); int N = (int)(c.dur * SRf); L.assign((size_t)N, 0.f); float k = r.jit(.06f);
    if (c.ta > 0) { double ph = 0; for (int i = 0; i < N; i++) { float t = i * DT, f = c.tf1 + (c.tf0 - c.tf1) * std::exp(-t / (c.ttau * .5f)); ph += f * k * DT; L[(size_t)i] += c.ta * std::sin(TAU * ph) * std::exp(-t / c.ttau) * minv(1.f, t / .0015f); } }
    if (c.na > 0) { Svf f; for (int i = 0; i < N; i++) { float t = i * DT; if (i % 32 == 0) f.set((c.nf1 + (c.nf0 - c.nf1) * std::exp(-t / (c.ntau * .8f))) * k, c.nq); L[(size_t)i] += c.na * 1.6f * f.bp(r.bi()) * minv(1.f, t / c.natt) * std::exp(-maxv(0.f, t - c.natt) / c.ntau); } }
    float f = c.mf * k; for (int m = 0; m < c.mn; m++) { float t60 = c.mt / (1 + .25f * (float)m), w = TAU * f / SR, d = std::exp(-6.9f / (t60 * SRf)), a = c.ma / (1 + .35f * (float)m) * r.jit(.3f); double y1 = 0, y2 = -std::sin(w), c1 = 2 * d * std::cos(w), c2 = d * d; if (f < SR * .45f) for (int i = 0; i < N; i++) { double y = c1 * y1 - c2 * y2; y2 = y1; y1 = y; L[(size_t)i] += (float)y * a * .5f; } f *= c.msp * r.jit(.05f); }
    if (c.ga > 0) for (float t = r.expo(1 / c.grate); t < c.gdur; t += r.expo(1 / c.grate)) { float a = c.ga * std::exp(r.gauss() * .8f) * (1 - t / c.gdur), fq = r.range(700, 4200), dq = std::exp(-6.9f / (.012f * SRf)), w = TAU * fq / SR; double y1 = 0, y2 = -std::sin(w); for (int i = (int)(t * SRf), j = 0; i < N && j < 1200; i++, j++) { double y = 2 * dq * std::cos(w) * y1 - dq * dq * y2; y2 = y1; y1 = y; L[(size_t)i] += (float)y * a * .4f; } }
    float pk = 1e-6f; for (float& x : L) { x = sat(x); pk = maxv(pk, std::fabs(x)); } float g = dbg(c.i.level) / pk; for (float& x : L) x *= g;
}

} // namespace ig::snd

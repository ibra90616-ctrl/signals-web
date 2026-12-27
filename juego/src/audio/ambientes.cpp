#include "core/core.h"
#include "audio/ambientes.h"

namespace ig::snd {

struct Amb { float lv, ref; };                              // nivel nominal (calibrado midiendo) y distancia de referencia
static const Amb AMB[LOOP_COUNT] = {{-24, 30}, {-18, 60}, {-31, 8}, {-27, 15}, {-35, 20}, {-30, 12}, {-23, 12}, {-35, 20}, {-35, 60}, {-35, 40}, {-32, 60}, {-41, 10}, {-39.5f, 15}, {-32, 40}, {-40, 40}, {-40, 60}, {-22.5f, 15}, {-23, 50}, {-39.5f, 3}, {-27, 15}, {-33, 60}, {-33, 8}, {-23, 8}, {-31, 8}, {-23, 6}, {-26, 9}, {-25, 26}};
float loopLevel(int k) { return AMB[k].lv; } float loopRef(int k) { return AMB[k].ref; }

void LoopVoice::start(const LoopParam& p, u32 seed, const Bank* b) {
    *this = LoopVoice(); key = p.key; on = true; bank_ = b; t_ = cur_ = p; cur_.g = 0; r_ = Rnd(seed); n_ = Rnd4(seed + 3); m_ = Rnd4(seed + 5); ga_ = gb_ = y1_ = y2_ = c1_ = c2_ = py_ = _mm_setzero_ps(); px_ = set1(1); e1_ = r_.range(.4f, 3.f); e2_ = r_.range(9, 30); cp_ = (u64)(r_.uni() * 100000) << 32; cq_ = (u64)(r_.uni() * 100000) << 32;
    for (int i = 0; i < 6; i++) { Cri& c = cri_[i]; c.f = i == 5 ? 3080 * r_.jit(.02f) : r_.range(4150, 4950); c.pr = i == 5 ? 47.f : r_.range(28, 37); c.np = r_.irange(3, 4); c.pan = r_.range(-.85f, .85f); c.a = i == 5 ? .16f : r_.range(.25f, 1.f) * (i < 2 ? 1.f : .5f); c.next = r_.range(0, 1.5f); c.len = r_.range(.36f, .62f); c.t = r_.range(3, 12); }
}
// Un suceso suelto del banco (un pajaro, un martillazo): en algun lado, mas cerca o mas lejos.
void LoopVoice::spawn(int fx, float db, float spread) {
    int n = bank_->vars(fx); if (!n) return; for (auto& e : ev_) if (!e.c) { float far = r_.uni(), p = clampv(cur_.pan + spread * r_.bi() * maxv(cur_.width, .15f), -.95f, .95f), g = dbg(db - 11 * far); e = Ev(); e.c = bank_->get(fx, r_.irange(0, n - 1)); g *= e.c->g / dbg(AMB[cur_.kind].lv); e.gl = g * std::sqrt(.5f - .5f * p) * 1.3f; e.gr = g * std::sqrt(.5f + .5f * p) * 1.3f; e.a = lpk(11000 * std::pow(.28f, far)); return; }
}
void LoopVoice::events() {
    e1_ -= BDT; e2_ -= BDT; bool a = e1_ <= 0, b = e2_ <= 0; if (!a && !b) return; switch (cur_.kind) {
        case L_BIRDS: if (a) { float u = r_.uni(); spawn(u < .40f ? FX_SPARROW : u < .56f ? FX_KISKADEE : u < .73f ? FX_DOVE : u < .89f ? FX_THRUSH : FX_HORNERO, 0, .9f); e1_ = .6f + r_.expo(2.7f); } if (b) { spawn(FX_DOG, -2, .8f); e2_ = r_.range(35, 85); } break;
        case L_CRICKETS: if (a) { if (r_.chance(.3f)) spawn(FX_TERO, -3, .9f); e1_ = r_.range(35, 90); } if (b) { spawn(FX_DOG, 0, .8f); e2_ = r_.range(28, 70); } break;
        case L_SEA: if (a) { spawn(FX_GULL, 0, .9f); e1_ = r_.range(9, 34); } break; case L_WORKSHOP: if (a) { spawn(FX_TOOLS, 0, .8f); e1_ = r_.range(4, 13); } break;
        case L_SPACEPORT: if (a) { spawn(FX_YARD, 0, .8f); e1_ = r_.range(8, 22); } if (b) { spawn(r_.chance(.5f) ? FX_SPARROW : FX_TERO, -5, .9f); e2_ = r_.range(18, 50); } break;
        case L_STATION: if (a) { spawn(FX_CABIN, 0, .7f); e1_ = r_.range(6, 19); } break; case L_VENUS: if (a) { spawn(FX_GROAN, 0, .5f); e1_ = r_.range(7, 19); } break; case L_RAIN: if (b) { if (cur_.level > .45f) spawn(FX_THUNDER, 0, .3f); e2_ = r_.range(38, 110); } if (a) e1_ = 99; break;
        case L_CITY: if (a) { const float u = r_.uni(); spawn(u < .62f ? FX_HORN_FAR : u < .80f ? FX_HISS : FX_DOG, u < .62f ? -2 : -5, .9f); e1_ = r_.expo(9.f / maxv(cur_.pitch, .15f)) + .8f; } if (b) { if (cur_.level > .45f) spawn(FX_SIREN, -3, .6f); e2_ = r_.range(55, 170); } break; default: e1_ = e2_ = 99; break; }
}
// Como suena cada cosa ahora. g: parte de cada banda (izquierda, derecha); tf/ta: tonos; rate..gs: granos por segundo, alturas, duracion, fuerza y dispersion.
void LoopVoice::program(Prog& p) {
    const LoopParam& c = cur_; float lv = clampv(c.level, 0.f, 1.5f), s = clampv(c.pitch, .02f, 4.f); auto w = [&](int i, float hz) { return w_[i].step(r_, hz); }; auto F = [&](float a, float b, float d, float e) { p.f[0] = a; p.f[1] = b; p.f[2] = d; p.f[3] = e; }; auto Q = [&](float a, float b, float d, float e) { p.q[0] = a; p.q[1] = b; p.q[2] = d; p.q[3] = e; };
    auto G = [&](float a, float b, float d, float e) { const float x[4] = {a, b, d, e}; for (int i = 0; i < 4; i++) p.g[0][i] = p.g[1][i] = x[i]; }; auto T = [&](float f0, float a, float f1, float b, float f2, float d, float f3, float e) { p.tf[0] = f0; p.ta[0] = a; p.tf[1] = f1; p.ta[1] = b; p.tf[2] = f2; p.ta[2] = d; p.tf[3] = f3; p.ta[3] = e; }; auto grain = [&](float rate, float f0, float f1, float t60, float a, float sg) { p.rate = rate; p.f0 = f0; p.f1 = f1; p.t60 = t60; p.ga = a; p.gs = sg; };
    switch (c.kind) {
        case L_WIND: { s = clampv(s, .3f, 2.6f); float gu = std::exp(.5f * w(0, 1.1f * s) + .4f * w(1, 5.5f * s)), hs = std::pow(s, .8f); F(66 * s, 185 * s, 600 * s * (1 + .12f * w(4, .8f)), 2500 * hs); Q(.6f, .6f, s < 1 ? 1.8f : .7f, .5f); G(gu, .85f * gu, (.32f + .35f * lv) * std::exp(.7f * w(2, 2.4f * s)), (.07f + .28f * lv) * std::exp(.7f * w(3, 4.5f))); break; }
        case L_REENTRY: { float gu = std::exp(.45f * w(0, 1.8f) + .4f * w(1, 8)); F(40, 104, 430, 3700); G(gu, .8f * gu, .42f * std::exp(.5f * w(2, 5)), .2f * std::exp(1.1f * w(3, 12))); p.crk = (.5f + .7f * lv) * std::exp(.6f * w(4, 4)); p.crkHz = 48; grain(34, 1300, 6500, .0035f, .4f, 1); break; }
        case L_WHEELS: { float v = clampv(s, 0.f, 3.f), b = std::sqrt(minv(v, 1.6f)) * std::exp(.9f * w(0, .6f + 5 * v) + .4f * w(1, 2 + 11 * v)); F(78, 250, 950, 3000); G(.8f * b, .7f * b, .5f * b, .32f * b); grain(150 * v, 520, 3900, .0055f, .55f * minv(1.f, v * 2), .8f); float a = minv(1.f, v * 3) * (1 + .2f * w(2, 3)); T(92 * v + 30, .16f * a, 276 * v + 90, .12f * a, 644 * v + 210, .09f * a, 1480 * v + 480, .05f * a); break; }
        case L_PUMPS: { float a = 1 + .1f * w(0, .7f); F(120, 470, 1750, 5200); G(.35f, .3f, .3f, .16f); T(147 * s, .5f * a, 295.3f * s, .32f, 441 * s, .2f * (1 + .2f * w(1, 1.3f)), 1323 * s, .11f); break; }
        case L_VENT: { float a = std::exp(.22f * w(0, 1.4f) + .1f * w(1, 9)), b = std::exp(.6f * w(2, .35f)); F(300, 1450, 3900 * (1 + .06f * w(3, .4f)), 8300); Q(.6f, .6f, .9f, .6f); G(.14f * b, .32f * a, .8f * a * b, .7f * a * b); break; }
        case L_FIRE: { float l = std::exp(1.f * w(0, 4) + .7f * w(1, 11)), h = std::exp(.8f * w(2, 6)); F(46, 128, 430, 3000); G(.8f * l, .7f * l, .24f * l, .06f * h); grain(11 + 10 * lv, 850, 6800, .0028f, 2.3f, 1.05f); break; }
        case L_CRICKETS: { float a = std::exp(.4f * w(0, .2f)); F(170, 480, 1500, 4600); G(.013f * a, .009f * a, .004f, .004f); break; }
        case L_BIRDS: { float a = std::exp(.6f * w(0, .15f)); F(160, 460, 2400, 5200); G(.05f * a, .035f * a, .016f * a, .016f * a); break; }
        case L_SEA: { // tres olas superpuestas: se levanta, rompe y se retira por la arena
            float g[2][4] = {{.34f, .16f, .05f, .03f}, {.34f, .16f, .05f, .03f}}; for (int i = 0; i < 3; i++) { float& u = wv_[i]; u += BDT / wp_[i]; if (u >= 1) { u -= 1; wp_[i] = r_.range(6.8f, 11.5f); wl_[i] = r_.range(-.6f, .6f); } float t = (u - .36f) * wp_[i], sw = hump(u, .37f, .7f), cr = t > 0 ? minv(1.f, t / .3f) * std::exp(-t / 1.25f) : 0.f, wa = hump(u - .38f, .17f, .62f); const float b[4] = {.75f * sw + .5f * cr, .35f * sw + .85f * cr, .85f * cr + .16f * wa, .42f * cr + .3f * wa}; for (int k = 0; k < 4; k++) { g[0][k] += b[k] * (1 - .5f * wl_[i]); g[1][k] += b[k] * (1 + .5f * wl_[i]); } }
            float a = std::exp(.2f * w(0, 3)); for (int k = 0; k < 4; k++) { p.g[0][k] = g[0][k] * a; p.g[1][k] = g[1][k] * a; } F(82, 320, 1150, 4300); Q(.6f, .5f, .5f, .45f); break; }
        case L_MARS: { float gu = std::exp(.95f * w(0, .15f) + .4f * w(1, .65f)); F(56, 112 * (1 + .3f * w(2, .22f)), 262 * (1 + .38f * w(3, .3f)), 640); Q(.7f, 2.4f, 3, .7f); G(.6f * gu, gu, .6f * gu * std::sqrt(gu), .1f * gu * gu); grain(7 * gu * gu, 450, 1300, .004f, .10f, .8f); break; }     // aire fino: silbido hueco y polvo contra el casco
        case L_VENUS: { float su = std::exp(.85f * w(0, .1f) + .35f * w(1, .45f)); F(34, 63 * (1 + .16f * w(2, .17f)), 120 * (1 + .1f * w(3, .3f)), 250); Q(.8f, 1.8f, 1.1f, .7f); G(su, su, .5f * su, .13f * su * su); break; }                                                                                                                     // aire 65 veces mas denso: marejada lenta y grave
        case L_STATION: { float a = 1 + .12f * w(0, .3f); F(96, 235, 720, 2400); Q(.8f, .8f, .6f, .5f); G(.5f, .6f * a, .42f, .17f); T(118.3f, .2f, 236.9f, .16f * a, 355.6f, .08f, 592, .035f * (1 + .3f * w(1, .6f))); break; }
        case L_WORKSHOP: { F(78, 210, 700, 2500); G(.5f * std::exp(.3f * w(0, .2f)), .25f, .1f, .05f); T(100, .13f, 200, .09f, 300, .05f, 600, .025f); break; }
        case L_RAIN: { float a = std::exp(.16f * w(0, .25f)); F(260, 1300, 4100, 9200); Q(.6f, .5f, .5f, .5f); G(.13f, .3f * a, .7f * a, .62f * a); grain(170 * lv + 20, 1500, 8000, .0032f, .8f, .85f); break; }
        case L_BREEZE: { float gu = std::exp(.9f * w(0, .12f) + .45f * w(1, .5f)), le = gu * std::sqrt(gu) * std::exp(.4f * w(2, 6.5f)); F(125, 400, 2500 * (1 + .14f * w(3, .4f)), 5600); G(.8f * gu, .5f * gu, .30f * le, .36f * le); break; }
        case L_SPACEPORT: { float gu = std::exp(.7f * w(0, .1f) + .35f * w(1, .5f)); F(54, 155, 470, 1800); G(gu, .6f * gu, .22f * gu, .09f); T(99.4f, .13f, 149.1f, .05f, 198.8f, .07f, 298.2f, .03f); break; }
        case L_CHUTE: { et_ -= BDT; if (et_ <= 0) { env_ = maxv(env_, r_.range(.45f, 1.25f)); et_ = r_.range(.06f, .15f) / clampv(s, .4f, 2.5f); } env_ *= .905f; float e = .22f + env_, b = std::exp(.4f * w(0, 2)); F(84, 250, 880, 2700); G(e * b, .9f * e * b, .5f * e, .26f * e * (.4f + env_)); break; }
        case L_DELUGE: { float a = std::exp(.18f * w(0, 3)); F(88, 400, 1700, 5800); Q(.6f, .5f, .5f, .5f); G(.65f * a, .8f, .8f * std::exp(.12f * w(1, 5)), .6f); grain(120, 700, 4200, .004f, .3f, .8f); break; }
        case L_SUIT: { // una respiracion cada 4,4 s: entra aire (mas agudo), sale aire (mas grave), pausa
            et_ += BDT / (4.4f * (1 + .1f * w(0, .1f))) * clampv(s, .5f, 2.5f); if (et_ >= 1) et_ -= 1; float in = std::pow(hump(et_ - .02f, .2f, .35f), 1.3f), ou = std::pow(hump(et_ - .44f, .09f, .4f), 1.2f), k = 1 + .1f * in - .12f * ou; F(520 * k, 1150 * k, 2250 * k, 3500 * k); Q(2.6f, 2.8f, 2.8f, 2); G(.05f + .5f * in + 1.1f * ou, .04f + .8f * in + .75f * ou, .03f + .75f * in + .36f * ou, .02f + .5f * in + .12f * ou); T(238, .042f, 476.5f, .026f, 716, .012f, 1190, .008f); break; }
        case L_CITY: { // transito lejano: un rumor que nunca para, con autos que se acercan y se van por cada lado
            const float a = std::exp(.55f * w(0, .11f) + .25f * w(1, .5f)), b = std::exp(.55f * w(2, .13f) + .25f * w(3, .45f)); F(58, 170, 560, 1700); Q(.6f, .55f, .5f, .5f); const float v[4] = {.80f, .62f, .34f, .11f}; for (int i = 0; i < 4; i++) { p.g[0][i] = v[i] * (i ? a : .5f * (a + b)); p.g[1][i] = v[i] * (i ? b : .5f * (a + b)); } break; }
        case L_CROWD: { const float a = std::exp(.22f * w(0, .3f)); F(190, 520, 1500, 3600); G(.03f, .05f * a, .035f * a, .012f); p.crk = .95f * a; p.crkHz = 45 * s; p.tab = TAB_VOCES; break; }
        case L_SCRAPE: { const float a = std::exp(.6f * w(0, 13) + .5f * w(1, 37)), b = std::exp(.9f * w(2, 9)); F(330, 1150, 2700, 5600); Q(.8f, 1.2f, 1.4f, .7f); G(.45f * a, .60f * a, .55f * a * b, .38f * a); T(1240 * s * (1 + .03f * w(3, 6)), .20f * b * a, 1873 * s, .13f * a, 2950 * s * (1 + .02f * w(4, 5)), .12f * b, 3710 * s, .08f * a); grain(150, 700, 5200, .006f, .5f, .9f); break; }
        case L_ROOF: { const float a = std::exp(.14f * w(0, .3f)); F(170, 480, 1350, 3300); Q(.7f, .6f, .6f, .5f); G(.30f, .42f * a, .30f * a, .10f); grain(230 * lv + 30, 260, 2700, .007f, .85f, .85f); break; }
        case L_STALL: { const float k = 1 + .015f * w(0, 9) + .02f * lv; F(500, 1100, 2100, 3600); G(.03f, .05f, .05f, .03f); T(512 * k, .55f, 1024 * k, .42f, 1536 * k, .30f, 2560 * k, .20f); break; }
        case L_SURF: { // cada ola suena cuando se la ve llegar: crece el rumor, se desploma y el agua vuelve silbando por la arena. La fase es la misma del dibujo (faseOla en mar.glsl)
            const float f = maxv(c.pitch, 0.f), n = std::floor(f), t = (f - n) * 8.f; auto am = [](float q) { return .50f + 1.f * hash01(hash3((int)q, 5, 3, 1)); }; const float A = am(n), B = am(n + 1), k = clampv((t - 3.6f) / 4.4f, 0.f, 1.f), sw = B * k * k + A * std::exp(-t / .40f), cr = A * minv(1.f, .15f + t / .22f) * (.72f * std::exp(-t / .85f) + .28f * std::exp(-t / 2.4f)) + .30f * B * sqr(clampv((t - 6.8f) / 1.2f, 0.f, 1.f)), wa = A * hump(t - .6f, 1.5f, 5.6f), a = std::exp(.24f * w(0, 3)), b = std::exp(.30f * w(1, 7));
            F(74, 290, 1050, 4100); Q(.6f, .5f, .5f, .45f); G((.16f + .85f * sw + .75f * cr) * a, (.08f + .36f * sw + 1.10f * cr) * a, (.03f + .10f * sw + 1.05f * cr + .14f * wa) * b, (.015f + .04f * sw + .46f * cr + .34f * wa) * b); grain(4 + 46 * wa + 60 * cr, 1400, 7600, .0036f, .30f, .8f); break; }
        case L_JET_WATER: { const float a = std::exp(.2f * w(0, 4)); F(210, 900, 3100, 7600); Q(.6f, .5f, .5f, .5f); G(.32f * a, .50f * a, .75f, .62f * std::exp(.12f * w(1, 7))); grain(110, 600, 3600, .005f, .35f, .85f); break; }
        default: { float a = 1 + .15f * w(0, 2); F(100, 410, 1500, 3600); G(.3f, .3f, .18f, .09f); T(105 * s, .28f * a, 210 * s, .5f, 315 * s, .24f * a, 1260 * s, .12f); grain(4 * s, 700, 1900, .03f, .5f, .8f); break; }                                                                                                                                       // grua
    }
}
// Grillos: cada uno frota en tandas de 3 o 4 pulsos, se calla de a ratos y tiene su lugar. El ultimo es de arbol: trino largo.
void LoopVoice::crickets(float* L, float* R) {
    for (int i = 0; i < 6; i++) {
        Cri& c = cri_[i]; if ((c.t -= BDT) <= 0) { c.amp = c.amp > 0 ? 0.f : 1.f; c.t = c.amp > 0 ? r_.range(6, 22) : r_.range(2, 9); } float w = c.f * DT, gl = c.a * std::sqrt(.5f - .5f * c.pan), gr = c.a * std::sqrt(.5f + .5f * c.pan), per = c.pr, T = i == 5 ? 1e9f : (float)c.np / per;
        for (int n = 0; n < BLK; n++) { c.next += DT; if (c.next > c.len + (c.amp > 0 ? 0.f : .4f)) { c.next = 0; c.k = c.amp > 0; } float t = c.next; if (!c.k || t > T) continue; float u = t * per; u -= std::floor(u); float e = u < .62f ? hump(u, .32f, .62f) : 0.f; c.ph += w; if (c.ph >= 1) c.ph -= 1; float x = e * (sinr(c.ph) + .12f * sinr(c.ph * 2)); L[n] += x * gl; R[n] += x * gr; } if (i == 5) c.k = c.amp > 0;
    }
}
void LoopVoice::render(Bus& out) {
    auto go = [](float& x, float t, float k) { x += (t - x) * k; }; LoopParam& c = cur_; if (idle++ > 300) t_.g *= .97f; go(c.g, t_.g, .05f); go(c.level, t_.level, .06f); go(c.pitch, t_.pitch, .06f); go(c.pan, t_.pan, .12f); go(c.lpf, t_.lpf, .12f); go(c.width, t_.width, .12f); go(c.send, t_.send, .12f); if (silent()) return;
    Prog p; program(p); events(); float gl[4], gr[4]; for (int i = 0; i < 4; i++) { p.f[i] = clampv(p.f[i], 22.f, 12000.f); float k = 1 / std::sqrt(1.3889e-5f * 1.5708f * p.f[i] / p.q[i]); gl[i] = p.g[0][i] * k; gr[i] = p.g[1][i] * k; }
    const float Fa[4] = {p.f[0], p.f[0], p.f[1], p.f[1]}, Qa[4] = {p.q[0], p.q[0], p.q[1], p.q[1]}, Fb[4] = {p.f[2], p.f[2], p.f[3], p.f[3]}, Qb[4] = {p.q[2], p.q[2], p.q[3], p.q[3]}, Fl[4] = {c.lpf, c.lpf, c.lpf, c.lpf}, Ql[4] = {.6f, .6f, .6f, .6f}; a_.set(Fa, Qa); b_.set(Fb, Qb); air_.set(Fl, Ql);
    const f4 K = set1(1.f / BLK); f4 na = set4(gl[0], gr[0], gl[1], gr[1]), nb = set4(gl[2], gr[2], gl[3], gr[3]), da = (na - ga_) * K, db = (nb - gb_) * K, A0 = ga_, B0 = gb_; ga_ = na; gb_ = nb;
    float q = clampv(c.pan, -1.f, 1.f), tL = c.g * std::sqrt(.5f - .4f * q) * 1.4f, tR = c.g * std::sqrt(.5f + .4f * q) * 1.4f, dL = (tL - gL_) / BLK, dR = (tR - gR_) / BLK; float xl[BLK]{}, xr[BLK]{}; if (c.kind == L_CRICKETS) crickets(xl, xr);
    // tonos: cuatro osciladores por rotacion
    bool tn = p.ta[0] + p.ta[1] + p.ta[2] + p.ta[3] + ta_[0] + ta_[1] > 0; float cs[4], sn[4]; for (int i = 0; i < 4; i++) { float w = p.tf[i] * DT; cs[i] = sinr(w + .25f); sn[i] = sinr(w); } f4 C = _mm_loadu_ps(cs), S = _mm_loadu_ps(sn), X = px_, Y = py_, ta = _mm_loadu_ps(ta_), dt = (_mm_loadu_ps(p.ta) - ta) * K; memcpy(ta_, p.ta, sizeof ta_);
    // ruido con ondas de choque (reentrada)
    const Clip* tab = p.crk > 0 && bank_ ? bank_->table(p.tab) : nullptr; const u64 inc = (u64)(p.crkHz / 45 * 4294967296.0), end = tab ? (u64)tab->n << 32 : 0; if (tab) { cp_ %= end; cq_ %= end; } float k0 = ck_, dk = (p.crk - ck_) / BLK; ck_ = tab ? p.crk : 0; const float fk = 1.f / 4294967296.f, tg = tab ? tab->g : 0;
    f4 y1 = y1_, y2 = y2_; bool gn = p.rate > 0;
    for (int n = 0; n < BLK; n++) {
        f4 lo, bd, hi, s; a_.in(n_(), lo, bd, hi); s = bd * A0; b_.in(m_(), lo, bd, hi); s = s + bd * B0; A0 = A0 + da; B0 = B0 + db; s = _mm_add_ps(s, _mm_movehl_ps(s, s)); alignas(16) float v[4]; _mm_store_ps(v, s); float L = v[0], R = v[1], M = 0;
        if (tn) { M += hsum(X * ta); ta = ta + dt; f4 t = C * X - S * Y; Y = S * X + C * Y; X = t; }
        if (tab) { L += k0 * tg * rd1(tab->d + (cp_ >> 32), crw((float)(u32)cp_ * fk)); R += k0 * tg * rd1(tab->d + (cq_ >> 32), crw((float)(u32)cq_ * fk)); k0 += dk; cp_ += inc; if (cp_ >= end) cp_ -= end; cq_ += inc; if (cq_ >= end) cq_ -= end; }
        if (gn) { if ((gt_ -= DT) <= 0) { gt_ = r_.expo(1 / p.rate); float w = TAU * p.f0 * std::pow(p.f1 / p.f0, r_.uni()) * DT, d = std::exp(-6.9f / (p.t60 * r_.range(.6f, 2.2f) * SRf)); alignas(16) float a[4], b[4], e[4]; _mm_store_ps(a, c1_); _mm_store_ps(b, c2_); _mm_store_ps(e, y1); int k = gk_ = (gk_ + 1) & 3; a[k] = 2 * d * std::cos(w); b[k] = d * d; e[k] += p.ga * std::exp(p.gs * minv(r_.gauss(), 1.6f)) * std::sin(w) * (r_.chance(.5f) ? 1.f : -1.f); c1_ = _mm_load_ps(a); c2_ = _mm_load_ps(b); y1 = _mm_load_ps(e); } f4 y = c1_ * y1 - c2_ * y2; y2 = y1; y1 = y; _mm_store_ps(v, y); L += v[0] + .45f * v[2] + .3f * v[3]; R += v[1] + .45f * v[3] + .3f * v[2]; }
        float m = .5f * (L + R) + M, d = .5f * (L - R) * c.width; xl[n] += m + d; xr[n] += m - d;
    }
    y1_ = y1; y2_ = y2; { f4 e = X * X + Y * Y, k = set1(1.5f) - set1(.5f) * e; px_ = X * k; py_ = Y * k; }
    for (auto& e : ev_) if (e.c) { const Clip& k = *e.c; for (int n = 0; n < BLK; n++) { int i = (int)e.pos; if (i >= k.n) { e.c = nullptr; break; } float l, r; if (k.ch == 2) { l = k.d[i * 2]; r = k.d[i * 2 + 1]; } else l = r = k.d[i]; e.zl += e.a * (l - e.zl); e.zr += e.a * (r - e.zr); xl[n] += e.zl * e.gl; xr[n] += e.zr * e.gr; e.pos += 1; } }
    for (int n = 0; n < BLK; n++) { f4 lo, bd, hi; air_.in(set4(xl[n], xr[n], 0, 0), lo, bd, hi); alignas(16) float v[4]; _mm_store_ps(v, lo); gL_ += dL; gR_ += dR; float L = v[0] * gL_, R = v[1] * gR_; out.s[n] = out.s[n] + set4(L, R, L * c.send, R * c.send); }
}

} // namespace ig::snd

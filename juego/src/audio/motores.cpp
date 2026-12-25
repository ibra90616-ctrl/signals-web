#include "audio/motores.h"

namespace ig::snd {

// ---------- Hilo principal: historia y propagacion ----------
EngTracker::EngTracker() { in_.resize(MAXIN); g_.resize(GROUPS); for (auto& g : g_) g.h.resize(NH); dead_.reserve(256); }
void EngTracker::clear() { for (auto& i : in_) i = In(); for (auto& g : g_) { if (g.on && dead_.size() < 200) dead_.push_back(g.id); g.on = false; } age_ = 0; }
void EngTracker::engine(const Audio::Engine& e) {
    In* f = nullptr; for (auto& i : in_) { if (i.used && i.key == e.key) { f = &i; break; } if (!i.used && !f) f = &i; } if (!f) return;
    if (!f->used || f->key != e.key) *f = In(); else if (f->e.kind != e.kind || f->e.attached != e.attached) { f->old = f->grp; f->grp = -1; } f->key = e.key; f->e = e; f->used = f->fresh = true;
}
float EngTracker::mapSpl(float L) { // compresion de los ~140 dB reales al rango de unos parlantes
    static const float X[] = {30, 60, 80, 100, 115, 130, 145, 160, 180}, Y[] = {-80, -50, -38.5f, -28, -21, -15, -10.5f, -7.5f, -6}; if (L <= X[0]) return Y[0] - (X[0] - L); for (int i = 1; i < 9; i++) if (L < X[i]) return Y[i - 1] + (Y[i] - Y[i - 1]) * (L - X[i - 1]) / (X[i] - X[i - 1]); return Y[8];
}
// Busca el instante de emision cuyo sonido llega ahora. El oyente se extrapola hacia atras con su velocidad actual: una camara que viaja con la nave la oye sin quedarse atras.
bool EngTracker::arrive(const Group& g, double now, const Audio::Listener& l, Hist& o, double& te) const {
    u32 n = minv<u32>(g.w, NH); if (!n) return false; if (g.att || l.air < 1e-6f) { o = g.h[(g.w - 1) % NH]; te = now; return true; }
    double c = maxv(l.c, 50.f), T = maxv((now - g.h[(g.w - n) % NH].t) / n, 1e-3), vs = c + 1.6 * length(dvec3(g.v) - l.vel) + 60;   // vs: a lo sumo esto se acerca el frente por segundo de historia; permite saltear cuadros
    auto E = [&](u32 i, const Hist*& h) { h = &g.h[(g.w - 1 - i) % NH]; double age = now - h->t; return c * age - length(h->p - (l.pos - l.vel * age)); };   // >= 0: ya llego
    for (u32 i = 0; i < n;) {
        const Hist *h, *q; double ex = E(i, h); if (ex < 0) { i += maxv<u32>(1, (u32)minv(-ex / vs / T * .8, 4096.)); if (i >= n && i - n < NH) { i = n - 1; if (E(i, h) < 0) break; } continue; }
        while (i > 0) { double e2 = E(i - 1, q); if (e2 >= 0) { i--; ex = e2; h = q; continue; } double f = ex / maxv(ex - e2, 1e-9); float u = (float)f; o = *h; o.p = lerp(h->p, q->p, f); o.v = lerp(h->v, q->v, u); o.d = lerp(h->d, q->d, u); o.F = h->F + (q->F - h->F) * u; o.thr = h->thr + (q->thr - h->thr) * u; te = h->t + (q->t - h->t) * f; return true; }
        o = *h; te = h->t; return true;
    }
    if (g.w > NH) { o = g.h[g.w % NH]; te = o.t; return true; } return false;
}
int EngTracker::step(double now, float dt, const Audio::Listener& l, EngParam* out, int max, EngEvent* ev, int& nev, int maxEv) {
    nev = 0; if (has_ && distance(l.pos, lpos_) > 2000 + 20 * length(l.vel) * dt && length(l.pos - lpos_) > 1e6) clear(); lpos_ = l.pos; has_ = true;   // cambio de marco de referencia: la historia ya no sirve
    dvec3 zen = l.zen; if (length2(zen) < .5) zen = length(l.pos) > 2e5 ? normalize(l.pos) : dvec3(0, 0, 1);
    int no = 0; for (int id : dead_) if (no < max) { out[no] = EngParam(); out[no].id = id; out[no++].kind = -1; } dead_.clear(); bool start = age_ < 2; age_++;   // start: recien empieza la escena; lo que ya venia encendido no hace ruido de encendido
    // reparto en grupos: mismo tipo, cerca entre si para este oyente
    for (auto& i : in_) if (i.used) {
        if (!i.fresh) { i.e.thrust = 0; i.e.throttle = 0; }
        if (i.grp >= 0) { Group& g = g_[(size_t)i.grp]; double d = distance(i.e.pos, l.pos); if (!g.on || distance(i.e.pos, g.p) > maxv(12., .5 * d) + length(dvec3(g.v)) * dt * 3) { i.old = i.grp; i.grp = -1; } }
        if (i.grp < 0 && i.fresh) {
            int best = -1; double bd = 1e30, d = distance(i.e.pos, l.pos); for (int k = 0; k < GROUPS; k++) { Group& g = g_[(size_t)k]; if (!g.on || g.kind != i.e.kind || g.att != i.e.attached || length(vec3(i.e.vel) - g.v) > 40) continue; double q = distance(i.e.pos, g.p + dvec3(g.v) * (double)dt); if (q < maxv(6., .2 * d) && q < bd) { bd = q; best = k; } }
            if (best < 0) { for (int k = 0; k < GROUPS && best < 0; k++) if (!g_[(size_t)k].on) best = k; if (best >= 0) { // si viene de otro grupo (se separo una etapa, cambio la camara) hereda la historia: se sigue oyendo lo que ya estaba en el aire
                Group& g = g_[(size_t)best]; const Group* o = i.old >= 0 && g_[(size_t)i.old].on && g_[(size_t)i.old].kind == i.e.kind ? &g_[(size_t)i.old] : nullptr; g.id = nid_++; g.kind = i.e.kind; g.att = i.e.attached; g.moved = false; g.p = i.e.pos; g.v = vec3(i.e.vel); if (o) { g.h = o->h; g.w = o->w; g.tOn = o->tOn; g.tOff = o->tOff; g.te = o->te; g.live = o->live; g.Fmax = o->Fmax; g.De = o->De; g.de = o->de; g.ve = o->ve; } else { g.w = 0; g.tOn = g.tOff = g.te = -1e9; g.live = (i.lit || start) && i.e.thrust > 0; g.Fmax = 1; } g.on = true; } }
            if (i.old >= 0) g_[(size_t)i.old].moved = true; i.old = -1; i.grp = best;
        }
    }
    for (int k = 0; k < GROUPS; k++) { Group& g = g_[(size_t)k]; if (!g.on || !g.moved) continue; g.moved = false; bool any = false; for (auto& i : in_) any |= i.used && i.grp == k; if (!any) { g.on = false; if (no < max) { out[no] = EngParam(); out[no].id = g.id; out[no++].kind = -1; } } }   // se quedo vacio: el nuevo grupo lo reemplaza sin sonido de corte
    static const float EFF[EK_COUNT] = {1, 1.35f, .02f, .3f, .8f, 0, .35f};       // rendimiento acustico respecto del 0,6 % de la potencia del chorro
    vec3 fw = vec3(normalize(l.fwd)), rt = vec3(normalize(cross(l.fwd, l.up))); float air = clampv(l.air, 0.f, 60.f), ka = air > 1e-6f ? minv(std::pow(air, .35f), 1.7f) : 0.f, mu = clampv(l.muffle, 0.f, 1.f), cs = maxv(l.c, 50.f);
    for (int k = 0; k < GROUPS; k++) {
        Group& g = g_[(size_t)k]; if (!g.on) continue; double F = 0, W = 0, de2 = 0, dm = 0, ve = 0, th = 0; dvec3 p, v, d; int n = 0; bool fresh = false;
        for (auto& i : in_) if (i.used && i.grp == k) { double w = i.e.thrust + 1e-3; F += i.e.thrust; W += w; p += i.e.pos * w; v += i.e.vel * w; d += i.e.dir * w; if (i.e.thrust > 0) { de2 += sqr(i.e.de); dm = maxv(dm, (double)i.e.de); } ve += i.e.ve * w; th += i.e.throttle * w; n++; fresh |= i.fresh; }
        if (n) { g.p = p / W; g.v = vec3(v / W); if (F > 0) { g.De = (float)std::sqrt(de2); g.de = (float)dm; g.ve = (float)(ve / W); } } else g.p += dvec3(g.v) * (double)dt;
        g.Fmax = maxv(g.Fmax, (float)F); bool live = F > g.Fmax * .004 && F > 1e-3; if (live && !g.live) g.tOn = now; if (!live && g.live) g.tOff = now; g.live = live;
        if (!g.w || now - g.h[(g.w - 1) % NH].t > 1. / 75) g.h[g.w++ % NH] = {now, g.p, g.v, n ? vec3(normalize(d)) : vec3(0, 0, -1), (float)F, n ? (float)(th / W) : 0.f}; else if (g.att) { Hist& h = g.h[(g.w - 1) % NH]; h.F = (float)F; h.p = g.p; h.v = g.v; }
        Hist h; double te; if (!arrive(g, now, l, h, te)) { g.te = minv(g.te, g.h[(g.w - minv<u32>(g.w, NH)) % NH].t - 1e-4); continue; } dvec3 rel = h.p - (l.pos - l.vel * (now - te)); double dist = maxv(length(rel), .3); vec3 nd = vec3(rel / dist); float fd = (float)dist;
        int kd = clampv(g.kind, 0, EK_COUNT - 1); float De = maxv(g.De, .003f), vek = maxv(g.ve, 20.f), Fn = kd != EK_COLDGAS && kd != EK_WATER && now - g.tOn < .5 ? maxv(g.Fmax, minv(1e6f * De * De, 60 * g.Fmax)) : g.Fmax, big = std::log10(maxv(Fn, 1.f)), P = .003f * h.F * vek * EFF[kd];   // potencia acustica, W
        // transitorios: se disparan cuando el instante de emision cruza el encendido o el corte
        auto fire = [&](int fx, float lv, float pit) { if (nev < maxEv) ev[nev++] = {fx, dbg(lv), pit, h.p}; }; bool rocket = kd == EK_LIQUID || kd == EK_SOLID || kd == EK_HYDROGEN;
        if (te > g.te && (ka > 0 || g.att)) {
            float lv = clampv((big - 6.3f) * 4 + 4.5f * smoothstep(5.4f, 6.f, big), -8.f, 7.f), pit = clampv(1.9f - .14f * big, .75f, 1.4f);
            if (g.tOn > g.te && g.tOn <= te && te - g.tOn < .5) { if (kd == EK_MODEL) fire(FX_IGN_MODEL, 0, clampv(1.5f - .25f * big, .7f, 1.4f)); else if (kd == EK_COLDGAS) fire(FX_GAS, clampv((big - 2) * 5, -10.f, 6.f), clampv(1.5f - .16f * big, .6f, 1.5f)); else if (rocket) fire(big > 5.6f ? FX_IGN_BIG : big > 4.2f ? FX_IGN_MID : FX_IGN_SMALL, lv, pit); }
            if (g.tOff > g.te && g.tOff <= te && te - g.tOff < .5) { if (kd == EK_WATER) fire(FX_WATER_POP, 0, 1); else if (rocket && big > 4.2f) fire(FX_CUT, lv, pit); }
        }
        g.te = te; if (!g.live && te > g.tOff + 4 && now > g.tOff + 4 && !fresh) { g.on = false; continue; } if (no >= max) continue;
        // s2 = 1: el chorro apunta al oyente; -1: el oyente esta del lado de la nariz. El maximo queda a unos 60 grados del chorro (NASA SP-8072)
        float s2 = -dot(nd, h.d), DI = 7.5f * std::exp(-sqr((s2 - .5f) / .38f)) - 9.f * smoothstep(-.1f, -1.f, s2) - 5.f * smoothstep(.82f, 1.f, s2) - 1.5f; if (kd == EK_WATER || kd == EK_COLDGAS) DI *= .5f;
        double dh = dot(rel, zen), hs = maxv(dh + l.h, .2), hor = std::sqrt(maxv(0., dist * dist - dh * dh)); float pwl = 10 * std::log10(P + 1e-12f) + 120, spl = pwl - 11 - 20 * std::log10(maxv(fd, De * 1.5f)) + DI + 3 - 4.343f * (float)maxv(0., dh) / 8500.f;   // el aire ralo de arriba irradia menos
        EngParam& q = out[no++]; q = EngParam(); q.id = g.id; q.kind = kd; q.thr = h.thr; q.ton = (float)(te - g.tOn); float D = clampv(cs / maxv(cs + dot(h.v - vec3(l.vel), nd), cs * .33f), .35f, 2.6f);      // Doppler
        float fl = .02f * vek / De * D, fm = .2f * vek / maxv(g.de, .003f) * D; if (kd == EK_WATER) { fl = 380 * D; fm = 1900 * D; } if (kd == EK_COLDGAS) fl = maxv(fl, 900.f);
        q.fs = minv(std::sqrt(fl * fl + 23 * 23), 3600.f); q.f1 = std::sqrt(fl * fl + 34 * 34); q.f4 = clampv(maxv(fm * 3, q.f1 * 30), q.f1 * 2.2f, 9500.f); q.bump = clampv(fm, 60.f, 9500.f); q.tilt = -2.2f - 1.2f * s2 + (kd == EK_HYDROGEN ? .7f : 0) - (kd == EK_SOLID ? .2f : 0);
        q.crk = smoothstep(2.2f, 6.f, std::log10(maxv(h.F, 1.f))) * (.6f + .4f * std::exp(-sqr((s2 - .45f) / .55f))); q.rough = .1f; q.slow = clampv(fl * .08f, .45f, 9.f);
        switch (kd) { case EK_SOLID: q.crk = minv(1.f, q.crk * 1.25f + .1f); q.rough = .45f; break; case EK_HYDROGEN: q.crk *= .4f; q.rough = 0; break; case EK_MODEL: q.crk = .35f; q.rough = .5f; break; case EK_WATER: q.crk = .1f; q.rough = .4f; break; case EK_COLDGAS: q.crk = 0; q.rough = .05f; break; default: break; }
        q.g = h.F > 0 ? dbg(mapSpl(spl)) * ka : 0; if (g.att && l.inside) q.g *= .3f * (1 - smoothstep(.85f, 1.15f, length(vec3(l.vel)) / cs) * .97f); else if (l.inside) q.g *= .22f; q.g *= 1 - .8f * mu; if (rocket) q.g *= 1 - .55f * smoothstep(4.6f, 6.2f, big) * std::exp(-maxv(q.ton, 0.f) / .5f);         // en cabina y supersonico, el ruido de afuera no alcanza a la nave
        if (g.att && h.F > 0) q.gs = dbg(mapSpl(pwl - (l.inside ? 42.f : 50.f)) - (l.inside ? 5.f : 9.f)); if (kd == EK_ION && g.att) q.gs = .012f * h.thr; q.inside = l.inside ? 1.f : 0.f;
        q.lpf = clampv(1000.f * std::pow(6.f / (.005f * fd), .6667f), 70.f, 19000.f) * (1 + 2.2f * q.crk); if (cs < 270 && air < .1f) q.lpf = minv(q.lpf, 1000.f * std::pow(6.f / (.1f * fd), .6667f)); if (air > 5) q.lpf = minv(q.lpf, 2600.f); if (l.inside) q.lpf = minv(q.lpf, 750.f); q.lpf = maxv(q.lpf * (1 - .7f * mu), 60.f);
        double dd = std::sqrt(hor * hor + sqr(hs + l.h)) - std::sqrt(hor * hor + sqr(hs - l.h)); q.comb = clampv((float)(dd / cs) * SRf, 1.f, 1000.f); q.combG = l.inside || l.h <= 0 || g.att || air < 1e-4f ? 0.f : .4f * std::exp(-fd / 5000.f); q.combF = 900 + 3600 * std::exp(-fd / 500.f);     // la turbulencia borra la interferencia en los agudos
        q.pan = dot(nd, rt); q.front = dot(nd, fw); q.width = clampv(De * 14 / fd + .35f, 0.f, 1.f); q.flut = g.att ? 0.f : .8f + 5.2f * (1 - std::exp(-fd / 2800.f)); q.send = (g.att && l.inside ? .02f : .10f + .25f * (1 - std::exp(-fd / 900.f))) * minv(1.f, air * 2);
    }
    for (auto& i : in_) { if (i.used && !i.fresh) i.used = false; i.lit = i.fresh && i.e.thrust > 0; i.fresh = false; }
    return no;
}

// ---------- Hilo de audio: sintesis ----------
void EngVoice::start(const EngParam& p, u32 seed, const Bank* bk) {
    *this = EngVoice(); id = p.id; on = true; t_ = cur_ = p; cur_.g = cur_.gs = 0; r_ = Rnd(seed); n_ = Rnd4(seed + 1); m_ = Rnd4(seed + 2); ga_ = gb_ = gab_ = gbb_ = _mm_setzero_ps(); combD_ = p.comb;
    int b = 0; for (int i = 1; i < TAB_COUNT; i++) if (std::fabs(std::log(p.fs / TAB_HZ[i])) < std::fabs(std::log(p.fs / TAB_HZ[b]))) b = i; tab_ = bk->table(b); tabHz_ = TAB_HZ[b]; if (tab_) { p1_ = (u64)(r_.uni() * (float)tab_->n) << 32; p2_ = (u64)(r_.uni() * (float)tab_->n) << 32; } bands(); ga_ = gab_; gb_ = gbb_;
}
void EngVoice::bands() {
    float f[4], q[4], g[4], P = 0, r = std::pow(maxv(cur_.f4 / cur_.f1, 1.05f), 1.f / 3); for (int i = 0; i < 4; i++) { f[i] = minv(cur_.f1 * std::pow(r, (float)i), 11000.f); q[i] = i == 0 ? .6f : .5f; g[i] = dbg(cur_.tilt * std::log2(f[i] / cur_.f1) + 4.f * std::exp(-sqr(std::log2(f[i] / cur_.bump) / 1.2f))); P += g[i] * g[i]; }
    float K = 1 / std::sqrt(P); for (int i = 0; i < 4; i++) g[i] *= K / std::sqrt(1.3889e-5f * 1.5708f * f[i] / q[i]);                                   // ruido blanco -> RMS 1 entre las cuatro bandas
    const float Fa[4] = {f[0], f[0], f[1], f[1]}, Qa[4] = {q[0], q[0], q[1], q[1]}, Fb[4] = {f[2], f[2], f[3], f[3]}, Qb[4] = {q[2], q[2], q[3], q[3]}; a_.set(Fa, Qa); b_.set(Fb, Qb);
    float s = cur_.slow, u = minv(cur_.ton * 1.2f, 1.f), k = (.36f + .5f * cur_.rough) * (1 + 1.6f * (1 - u)) * (1 + .5f * (1 - minv(cur_.thr, 1.f))), m0 = std::exp(k * w_[0].step(r_, s) + .5f * k * w_[1].step(r_, s * 3.7f)), m1 = std::exp(k * w_[2].step(r_, s * 1.7f) + .4f * k * w_[3].step(r_, s * 6)), m2 = std::exp(k * .8f * w_[4].step(r_, s * 2.6f)), m3 = std::exp(k * .7f * w_[5].step(r_, s * 4.1f));
    gab_ = set4(g[0] * m0, g[0] * m0, g[1] * m1, g[1] * m1); gbb_ = set4(g[2] * m2, g[2] * m2, g[3] * m3, g[3] * m3); burst_ = std::exp((.35f + .8f * k * (1 - u)) * w_[6].step(r_, 1.2f + s * 2) + .25f * k * w_[0].b);
}
void EngVoice::render(Bus& out) {
    auto go = [](float& x, float t, float k) { x += (t - x) * k; }; const float K = .16f; EngParam& c = cur_; if (idle++ > 300) { t_.g *= .97f; t_.gs *= .97f; }   // 0,8 s sin noticias (el juego se trabo): apagarse
    go(c.g, t_.g, t_.g > c.g ? .35f : .07f); go(c.gs, t_.gs, t_.gs > c.gs ? .3f : .06f); go(c.fs, t_.fs, K); go(c.f1, t_.f1, K); go(c.f4, t_.f4, K); go(c.tilt, t_.tilt, K); go(c.bump, t_.bump, K); go(c.crk, t_.crk, K); go(c.lpf, t_.lpf, K); go(c.pan, t_.pan, K); go(c.front, t_.front, K); go(c.width, t_.width, K); go(c.flut, t_.flut, K); go(c.send, t_.send, K); go(c.comb, t_.comb, K); go(c.combG, t_.combG, K); go(c.combF, t_.combF, K); go(c.inside, t_.inside, K); c.rough = t_.rough; c.slow = t_.slow; c.thr = t_.thr; c.kind = t_.kind; c.ton = t_.ton;
    if (silent() && t_.g + t_.gs < 1e-5f) return;
    f4 g0a = ga_, g0b = gb_; bands(); f4 da = (gab_ - g0a) * set1(1.f / BLK), db = (gbb_ - g0b) * set1(1.f / BLK); ga_ = gab_; gb_ = gbb_;
    float wv = w_[7].step(r_, .45f), fl = c.flut > 0 ? dbg(c.flut * (.65f * wv + .5f * w_[1].b)) : 1.f, lp = c.lpf * std::exp(c.flut * .06f * wv); const float Fq[4] = {lp, lp, 140, 62}, Qq[4] = {.55f, .55f, .8f, 2.2f}; air_.set(Fq, Qq);
    float tk = tab_ ? (.32f + .60f * c.crk) : 0, ck = std::sqrt(tk) * burst_, nk = std::sqrt(1 - tk) * (1 - .35f * c.crk), g = c.g * fl, p = clampv(c.pan, -1.f, 1.f), tL = g * std::sqrt(.5f - .40f * p) * 1.35f, tR = g * std::sqrt(.5f + .40f * p) * 1.35f, tS = c.gs * 1.5f, dgL = (tL - gL_) / BLK, dgR = (tR - gR_) / BLK, dgS = (tS - gS_) / BLK, k0 = gK_ > 0 ? gK_ : ck, dgK = (ck - k0) / BLK; gK_ = ck;
    float back = c.front < 0 ? 1 + .45f * c.front : 1.f; shadow_[0].set((16000 - 11500 * maxv(0.f, p)) * back); shadow_[1].set((16000 - 11500 * maxv(0.f, -p)) * back); cl_[0].set(c.combF); cl_[1] .a = cl_[0].a; int iL = (int)(maxv(0.f, p) * 30), iR = (int)(maxv(0.f, -p) * 30); float cd0 = combD_, dcd = (c.comb - combD_) / BLK; combD_ = c.comb; const float w = c.width, ro = c.rough;
    const u64 inc = (u64)(clampv(c.fs / tabHz_, .05f, 6.f) * 4294967296.0), end = tab_ ? (u64)tab_->n << 32 : 0; const float fk = 1.f / 4294967296.f, tg = tab_ ? tab_->g : 0; float rat = c.inside > .5f || c.gs > .05f ? c.gs * c.inside * 6.5f : 0;
    for (int n = 0; n < BLK; n++) {
        f4 lo, bd, hi, s; a_.in(n_(), lo, bd, hi); s = bd * g0a; b_.in(m_(), lo, bd, hi); s = s + bd * g0b; g0a = g0a + da; g0b = g0b + db; alignas(16) float S[4]; _mm_store_ps(S, s); float t1 = 0, t2 = 0;
        if (tab_) { t1 = rd1(tab_->d + (p1_ >> 32), crw((float)(u32)p1_ * fk)) * tg; t2 = rd1(tab_->d + (p2_ >> 32), crw((float)(u32)p2_ * fk)) * tg; p1_ += inc; if (p1_ >= end) p1_ -= end; p2_ += inc; if (p2_ >= end) p2_ -= end; }
        float am = nk * maxv(.1f, 1 + ro * t1), M = .5f * (S[0] + S[1] + S[2] + S[3]) * am * 1.2f + k0 * t1, D = (.5f * (S[0] - S[1] + S[2] - S[3]) * am + .62f * k0 * t2) * w, L = M + D, R = M - D; k0 += dgK;
        air_.in(set4(L, R, M, M), lo, bd, hi); alignas(16) float a[4], b[4]; _mm_store_ps(a, lo); _mm_store_ps(b, bd); L = a[0]; R = a[1]; float st = a[2] + .9f * b[3];
        if (rat > 0) { if ((rt_ -= DT) <= 0) { rt_ = r_.expo(.045f); float w1 = TAU * r_.range(700, 2600) / SR, d = std::exp(-6.9f / (r_.range(.006f, .022f) * SRf)); rc1_ = 2 * d * std::cos(w1); rc2_ = d * d; ry1_ += std::exp(.7f * r_.gauss()) * std::sin(w1) * rat * c.gs; } float y = rc1_ * ry1_ - rc2_ * ry2_; ry2_ = ry1_; ry1_ = y; }   // paneles que vibran
        comb_[0][ci_] = cl_[0].lp(L); comb_[1][ci_] = cl_[1].lp(R); float cd = cd0 + dcd * (float)n; int ic = (int)cd; float fc = cd - (float)ic; int j = (ci_ - ic) & 1023, j1 = (j - 1) & 1023; L += c.combG * (comb_[0][j] + (comb_[0][j1] - comb_[0][j]) * fc); R += c.combG * (comb_[1][j] + (comb_[1][j1] - comb_[1][j]) * fc); ci_ = (ci_ + 1) & 1023;
        itd_[0][di_] = L; itd_[1][di_] = R; L = shadow_[0].lp(itd_[0][(di_ - iL) & 63]); R = shadow_[1].lp(itd_[1][(di_ - iR) & 63]); di_ = (di_ + 1) & 63;
        gL_ += dgL; gR_ += dgR; gS_ += dgS; st = st * gS_ + ry1_; L = L * gL_ + st; R = R * gR_ + st; out.s[n] = out.s[n] + set4(L, R, L * c.send, R * c.send);
    }
}

} // namespace ig::snd

#include "audio/motores.h"
#include "audio/banco.h"

namespace ig::snd {

// ---------- Hilo principal: historia y propagacion ----------
EngTracker::EngTracker() { in_.resize(MAXIN); g_.resize(GROUPS); for (auto& g : g_) g.h.resize(NH); }
void EngTracker::clear() { for (auto& i : in_) i.used = false; for (auto& g : g_) g.on = false; }
void EngTracker::engine(const Audio::Engine& e) {
    In* f = nullptr; for (auto& i : in_) { if (i.used && i.key == e.key) { f = &i; break; } if (!i.used && !f) f = &i; } if (!f) return;
    if (!f->used || f->key != e.key || f->e.kind != e.kind || f->e.attached != e.attached) f->grp = -1; f->key = e.key; f->e = e; f->used = f->fresh = true;
}
float EngTracker::mapSpl(float L) { // compresion de los ~140 dB reales al rango de unos parlantes
    static const float X[] = {30, 60, 80, 100, 115, 130, 145, 160, 180}, Y[] = {-80, -50, -38.5f, -28, -21, -15, -10.5f, -7.5f, -6}; if (L <= X[0]) return Y[0] - (X[0] - L); for (int i = 1; i < 9; i++) if (L < X[i]) return Y[i - 1] + (Y[i] - Y[i - 1]) * (L - X[i - 1]) / (X[i] - X[i - 1]); return Y[8];
}
// Busca el instante de emision cuyo sonido llega ahora. El oyente se extrapola hacia atras con su velocidad actual: una camara que viaja con la nave la oye sin quedarse atras.
bool EngTracker::arrive(const Group& g, double now, const Audio::Listener& l, Hist& o, double& te) const {
    u32 n = minv<u32>(g.w, NH); if (!n) return false; if (g.att || l.air < 1e-6f) { o = g.h[(g.w - 1) % NH]; te = now; return true; }
    double c = maxv(l.c, 50.f), prev = 0; const Hist* q = nullptr;
    for (u32 i = 0; i < n; i++) {
        const Hist& h = g.h[(g.w - 1 - i) % NH]; double age = now - h.t; dvec3 rel = h.p - (l.pos - l.vel * age); double ex = c * age - length(rel);   // ex >= 0: ya llego
        if (ex >= 0) { double f = q ? ex / maxv(ex - prev, 1e-9) : 0; o = h; te = h.t; if (q && f < 1) { float u = (float)f; o.p = lerp(h.p, q->p, f); o.v = lerp(h.v, q->v, u); o.d = lerp(h.d, q->d, u); o.F = h.F + (q->F - h.F) * u; o.thr = h.thr + (q->thr - h.thr) * u; te = h.t + (q->t - h.t) * f; } return true; }
        prev = ex; q = &h;
    }
    if (g.w > NH) { o = g.h[g.w % NH]; te = o.t; return true; } return false;
}
int EngTracker::step(double now, float dt, const Audio::Listener& l, EngParam* out, int max, EngEvent* ev, int& nev, int maxEv) {
    nev = 0; if (has_ && distance(l.pos, lpos_) > 2000 + 20 * length(l.vel) * dt && length(l.pos - lpos_) > 1e6) clear(); lpos_ = l.pos; has_ = true;   // cambio de marco de referencia: la historia ya no sirve
    dvec3 zen = l.zen; if (length2(zen) < .5) zen = length(l.pos) > 2e5 ? normalize(l.pos) : dvec3(0, 0, 1);
    // reparto en grupos: mismo tipo, cerca entre si para este oyente
    for (auto& i : in_) if (i.used) {
        if (!i.fresh) { i.e.thrust = 0; i.e.throttle = 0; }
        if (i.grp >= 0) { Group& g = g_[(size_t)i.grp]; double d = distance(i.e.pos, l.pos); if (!g.on || distance(i.e.pos, g.p) > maxv(12., .5 * d) + length(dvec3(g.v)) * dt * 3) i.grp = -1; }
        if (i.grp < 0 && i.fresh) {
            int best = -1; double bd = 1e30, d = distance(i.e.pos, l.pos); for (int k = 0; k < GROUPS; k++) { Group& g = g_[(size_t)k]; if (!g.on || g.kind != i.e.kind || g.att != i.e.attached || length(vec3(i.e.vel) - g.v) > 40) continue; double q = distance(i.e.pos, g.p + dvec3(g.v) * (double)dt); if (q < maxv(6., .2 * d) && q < bd) { bd = q; best = k; } }
            if (best < 0) { for (int k = 0; k < GROUPS && best < 0; k++) if (!g_[(size_t)k].on) best = k; if (best >= 0) { Group& g = g_[(size_t)best]; g.on = true; g.id = nid_++; g.kind = i.e.kind; g.att = i.e.attached; g.w = 0; g.tOn = g.tOff = -1e9; g.te = -1e9; g.live = false; g.Fmax = 1; g.p = i.e.pos; g.v = vec3(i.e.vel); } }
            i.grp = best;
        }
    }
    int no = 0; for (int k = 0; k < GROUPS; k++) {
        Group& g = g_[(size_t)k]; if (!g.on) continue; double F = 0, W = 0, de2 = 0, dm = 0, ve = 0, th = 0; dvec3 p, v, d; int n = 0;
        for (auto& i : in_) if (i.used && i.grp == k) { double w = i.e.thrust + 1e-3; F += i.e.thrust; W += w; p += i.e.pos * w; v += i.e.vel * w; d += i.e.dir * w; if (i.e.thrust > 0) { de2 += sqr(i.e.de); dm = maxv(dm, (double)i.e.de); } ve += i.e.ve * w; th += i.e.throttle * w; n++; }
        if (n) { g.p = p / W; g.v = vec3(v / W); if (F > 0) { g.De = (float)std::sqrt(de2); g.de = (float)dm; g.ve = (float)(ve / W); } } else g.p += dvec3(g.v) * (double)dt;
        g.Fmax = maxv(g.Fmax, (float)F); bool live = F > g.Fmax * .004 && F > 1e-3; if (live && !g.live) g.tOn = now; if (!live && g.live) g.tOff = now; g.live = live;
        if (!g.w || now - g.h[(g.w - 1) % NH].t > 1. / 75) { Hist& h = g.h[g.w++ % NH]; h = {now, g.p, g.v, n ? vec3(normalize(d)) : vec3(0, 0, -1), (float)F, n ? (float)(th / W) : 0.f}; } else { Hist& h = g.h[(g.w - 1) % NH]; if (g.att) { h.F = (float)F; h.p = g.p; h.v = g.v; } }
        Hist h; double te; if (!arrive(g, now, l, h, te)) continue;
        dvec3 rel = h.p - (l.pos - l.vel * (now - te)); double dist = maxv(length(rel), .3); vec3 nd = vec3(rel / dist); vec3 fw = vec3(normalize(l.fwd)), rt = vec3(normalize(cross(l.fwd, l.up)));
        // transitorios: se disparan cuando el instante de emision cruza el suceso
        double dte = te - g.te; float air = clampv(l.air, 0.f, 60.f), ka = air > 1e-6f ? std::pow(air, .35f) : 0.f; ka = minv(ka, 1.7f);
        float De = maxv(g.De, .003f), vek = maxv(g.ve, 20.f), P = .003f * h.F * vek; static const float eff[] = {1, 1.35f, .02f, .3f, .8f, 0, .35f}; P *= eff[clampv(g.kind, 0, 6)]; float Pm = .003f * g.Fmax * vek * eff[clampv(g.kind, 0, 6)];
        float cth = -dot(nd, h.d), s2 = cth; // 1: el chorro apunta al oyente; -1: el oyente esta del lado de la nariz
        float DI = 7.5f * std::exp(-sqr((s2 - .5f) / .38f)) - 9.f * smoothstep(-.1f, -1.f, s2) - 5.f * smoothstep(.82f, 1.f, s2) - 1.5f; if (g.kind == EK_WATER || g.kind == EK_COLDGAS) DI *= .5f;
        float pwl = 10 * std::log10(P + 1e-12f) + 120, spl = pwl - 11 - 20 * std::log10((float)maxv(dist, (double)De * 1.5)) + DI + 3;
        double dh = dot(rel, zen), hs = maxv(dh + l.h, .2), hor = std::sqrt(maxv(0., dist * dist - dh * dh)); float thin = std::exp(-(float)maxv(0., dh) / 8500.f); spl += 10 * std::log10(thin + 1e-9f);
        if (h.F > 0 && l.vel.x == l.vel.x) {} auto fire = [&](int fx, float lv, float pit) { if (nev < maxEv) ev[nev++] = {fx, dbg(lv), pit, h.p, 0, 0}; };
        if (g.te > -1e8 && dte > 0 && dte < .5 && P + Pm > 0 && (ka > 0 || g.att)) {
            float big = std::log10(maxv(g.Fmax, 1.f));
            if (g.tOn > g.te && g.tOn <= te) { if (g.kind == EK_MODEL) fire(FX_IGN_MODEL, 0, clampv(1.5f - .25f * big, .7f, 1.4f)); else if (g.kind == EK_COLDGAS) fire(FX_GAS, clampv((big - 2) * 5, -10.f, 6.f), clampv(1.5f - .16f * big, .6f, 1.5f)); else if (g.kind <= EK_SOLID || g.kind == EK_HYDROGEN) fire(big > 5.6f ? FX_IGN_BIG : big > 4.2f ? FX_IGN_MID : FX_IGN_SMALL, clampv((big - 6.3f) * 4, -8.f, 3.f), clampv(1.9f - .14f * big, .75f, 1.4f)); }
            if (g.tOff > g.te && g.tOff <= te) { if (g.kind == EK_WATER) fire(FX_WATER_POP, 0, 1); else if ((g.kind <= EK_SOLID || g.kind == EK_HYDROGEN) && big > 4.2f) fire(FX_CUT, clampv((big - 6.3f) * 4, -8.f, 3.f), clampv(1.9f - .14f * big, .75f, 1.4f)); }
        }
        g.te = te; if (!g.live && te > g.tOff + 4 && now > g.tOff + 4) { bool used = false; for (auto& i : in_) if (i.used && i.fresh && i.grp == k) used = true; if (!used) { g.on = false; continue; } }
        if (no >= max) continue; EngParam& q = out[no++]; q = EngParam(); q.id = g.id; q.kind = g.kind; q.thr = h.thr; q.ton = (float)(te - g.tOn); float D = l.c > 0 ? l.c / maxv(l.c + dot(h.v - vec3(l.vel), nd), l.c * .33f) : 1.f; D = clampv(D, .35f, 2.6f);
        float fl = .02f * vek / De * D, fm = .2f * vek / maxv(g.de, .003f) * D; if (g.kind == EK_WATER) { fl = 380 * D; fm = 1900 * D; } if (g.kind == EK_COLDGAS) fl = maxv(fl, 900.f);
        q.f1 = std::sqrt(fl * fl + 36 * 36); q.f4 = clampv(maxv(fm * 3, q.f1 * 30), q.f1 * 2.2f, 9500.f); q.bump = clampv(fm, 60.f, 9500.f); q.tilt = -2.6f - 1.1f * s2 + (g.kind == EK_HYDROGEN ? .5f : 0) - (g.kind == EK_SOLID ? .2f : 0);
        float F6 = std::log10(maxv(h.F, 1.f)); q.crk = smoothstep(3.6f, 6.4f, F6) * (.55f + .45f * std::exp(-sqr((s2 - .45f) / .5f))); q.rough = .1f; q.lam = clampv(q.f1 * .8f, 26.f, 900.f); q.slow = clampv(fl * .08f, .5f, 9.f);
        switch (g.kind) { case EK_SOLID: q.crk = minv(1.f, q.crk * 1.3f + .1f); q.rough = .45f; break; case EK_HYDROGEN: q.crk *= .4f; q.rough = 0; break; case EK_MODEL: q.crk = .22f; q.rough = .5f; q.lam = 420; break; case EK_WATER: q.crk = 0; q.rough = .35f; q.lam = 140; break; case EK_COLDGAS: q.crk = 0; q.rough = .05f; break; default: break; }
        float near = h.F > 0 ? dbg(mapSpl(spl)) * ka : 0; if (air < 1e-6f) near = 0; float vv = length(vec3(l.vel)); if (g.att && l.inside) near *= .3f * (1 - smoothstep(.85f, 1.15f, vv / maxv(l.c, 50.f)) * .97f); else if (l.inside) near *= .22f; q.g = near * (1 - .8f * clampv(l.muffle, 0.f, 1.f));
        if (g.att && h.F > 0) q.gs = dbg(mapSpl(pwl - (l.inside ? 42.f : 50.f)) - (l.inside ? 5.f : 9.f)); if (g.kind == EK_ION && g.att) q.gs = .012f * h.thr; q.inside = l.inside ? 1.f : 0.f;
        q.lpf = clampv(1000.f * std::pow(6.f / (.005f * (float)dist), .6667f), 70.f, 19000.f) * (1 + .5f * q.crk); if (l.c < 270 && air < .1f) q.lpf = minv(q.lpf, 1000.f * std::pow(6.f / (.1f * (float)dist), .6667f)); if (air > 5) q.lpf = minv(q.lpf, 2600.f); if (l.inside) q.lpf = minv(q.lpf, 750.f); q.lpf *= 1 - .7f * clampv(l.muffle, 0.f, 1.f); q.lpf = maxv(q.lpf, 60.f);
        double dd = std::sqrt(hor * hor + sqr(hs + l.h)) - std::sqrt(hor * hor + sqr(hs - l.h)); q.comb = clampv((float)(dd / maxv(l.c, 50.f)) * SRf, 1.f, 1000.f); q.combG = l.inside || l.h <= 0 || g.att ? 0.f : .55f;
        q.pan = dot(nd, rt); q.front = dot(nd, fw); q.width = clampv((float)(De * 14 / dist) + .35f, 0.f, 1.f); q.flut = g.att ? 0.f : 5.5f * (1 - std::exp(-(float)dist / 2800.f)); q.send = (g.att && l.inside ? .02f : .10f + .25f * (1 - std::exp(-(float)dist / 900.f))) * minv(1.f, air * 2);
    }
    for (auto& i : in_) { if (i.used && !i.fresh) i.used = false; i.fresh = false; }
    return no;
}

// ---------- Hilo de audio: sintesis ----------
void EngVoice::start(const EngParam& p, u32 seed) { *this = EngVoice(); id = p.id; on = true; t_ = p; cur_ = p; cur_.g = cur_.gs = 0; r_ = Rnd(seed); n_ = Rnd4(seed + 1); m_ = Rnd4(seed + 2); hp_ = ga_ = gb_ = gab_ = gbb_ = _mm_setzero_ps(); for (auto& t : tr_) t.n = 1 + (int)(r_.uni() * 600); smooth_[0].set(7000); smooth_[1].set(7000); for (auto& d : dc_) d.set(18); combD_ = p.comb; bands(); ga_ = gab_; gb_ = gbb_; }
void EngVoice::bands() {
    float f[4], q[4], g[4], P = 0; float r = std::pow(maxv(cur_.f4 / cur_.f1, 1.05f), 1.f / 3); for (int i = 0; i < 4; i++) { f[i] = minv(cur_.f1 * std::pow(r, (float)i), 11000.f); q[i] = i == 0 ? .6f : .5f; float o = std::log2(f[i] / cur_.f1), L = cur_.tilt * o + 3.5f * std::exp(-sqr(std::log2(f[i] / cur_.bump) / 1.2f)); g[i] = dbg(L); P += g[i] * g[i]; }
    float K = 1 / std::sqrt(P); for (int i = 0; i < 4; i++) g[i] *= K / std::sqrt(1.3889e-5f * 1.5708f * f[i] / q[i]);                                   // ruido blanco -> RMS 1 por banda
    const float Fa[4] = {f[0], f[0], f[1], f[1]}, Qa[4] = {q[0], q[0], q[1], q[1]}, Fb[4] = {f[2], f[2], f[3], f[3]}, Qb[4] = {q[2], q[2], q[3], q[3]}; a_.set(Fa, Qa); b_.set(Fb, Qb);
    float s = cur_.slow, u = minv(cur_.ton * 1.2f, 1.f), k = (.34f + .5f * cur_.rough) * (1 + 1.6f * (1 - u)), m0 = std::exp(k * w_[0].step(r_, s) + .5f * k * w_[1].step(r_, s * 3.7f)), m1 = std::exp(k * w_[2].step(r_, s * 1.7f) + .4f * k * w_[3].step(r_, s * 6)), m2 = std::exp(k * .8f * w_[4].step(r_, s * 2.6f)), m3 = std::exp(k * .7f * w_[5].step(r_, s * 4.1f));
    gab_ = set4(g[0] * m0, g[0] * m0, g[1] * m1, g[1] * m1); gbb_ = set4(g[2] * m2, g[2] * m2, g[3] * m3, g[3] * m3); burst_ = std::exp(.6f * w_[6].step(r_, 2.5f + s));
}
void EngVoice::render(Bus& out) {
    auto go = [](float& x, float t, float k) { x += (t - x) * k; }; const float K = .16f; EngParam& c = cur_; if (idle++ > 130) { t_.g *= .96f; t_.gs *= .96f; }   // sin noticias del juego: apagarse
    go(c.g, t_.g, t_.g > c.g ? .35f : .07f); go(c.gs, t_.gs, t_.gs > c.gs ? .3f : .06f); go(c.f1, t_.f1, K); go(c.f4, t_.f4, K); go(c.tilt, t_.tilt, K); go(c.bump, t_.bump, K); go(c.crk, t_.crk, K); go(c.lpf, t_.lpf, K); go(c.pan, t_.pan, K); go(c.front, t_.front, K); go(c.width, t_.width, K); go(c.flut, t_.flut, K); go(c.send, t_.send, K); go(c.comb, t_.comb, K); go(c.combG, t_.combG, K); go(c.inside, t_.inside, K); c.lam = t_.lam; c.rough = t_.rough; c.slow = t_.slow; c.thr = t_.thr; c.kind = t_.kind; c.ton = t_.ton;
    if (silent() && t_.g + t_.gs < 1e-5f) { ci_ = (ci_ + BLK) & 1023; return; }
    f4 g0a = ga_, g0b = gb_; bands(); f4 da = (gab_ - g0a) * set1(1.f / BLK), db = (gbb_ - g0b) * set1(1.f / BLK); ga_ = gab_; gb_ = gbb_;
    float fl = c.flut > 0 ? dbg(c.flut * (.6f * w_[7].step(r_, .45f) + .5f * w_[1].b)) : 1.f, lp = c.lpf * (c.flut > 0 ? std::exp(c.flut * .06f * w_[7].a) : 1.f); const float Fq[4] = {lp, lp, 140, 62}, Qq[4] = {.55f, .55f, .8f, 2.2f}; air_.set(Fq, Qq);
    float ck = .75f * c.crk * burst_, nk = std::sqrt(maxv(0.f, 1 - .45f * c.crk)), g = c.g * fl, p = clampv(c.pan, -1.f, 1.f), tL = g * std::sqrt(.5f - .40f * p) * 1.2f, tR = g * std::sqrt(.5f + .40f * p) * 1.2f, tS = c.gs * 1.5f, dgL = (tL - gL_) / BLK, dgR = (tR - gR_) / BLK, dgS = (tS - gS_) / BLK;
    float back = c.front < 0 ? 1 + .45f * c.front : 1.f; shadow_[0].set((16000 - 11500 * maxv(0.f, p)) * back); shadow_[1].set((16000 - 11500 * maxv(0.f, -p)) * back); int iL = (int)(maxv(0.f, p) * 30), iR = (int)(maxv(0.f, -p) * 30); float cd0 = combD_, dcd = (c.comb - combD_) / BLK; combD_ = c.comb; float w = c.width;
    for (int n = 0; n < BLK; n++) {
        f4 lo, bd, hi, s; a_.in(n_(), lo, bd, hi); s = bd * g0a; b_.in(m_(), lo, bd, hi); s = s + bd * g0b; g0a = g0a + da; g0b = g0b + db;
        float t[3]; for (int i = 0; i < 3; i++) { Tr& q = tr_[i]; if (--q.n <= 0) { static const float mul[3] = {1, 2.3f, 5.3f}, amp[3] = {1, .6f, .38f}; float T = SRf / (c.lam * mul[i]) * (.4f + .6f * minv(r_.expo(1), 4.f)), A = std::exp(.62f * r_.gauss()) * amp[i]; q.n = maxv(6, (int)T); q.v = A; q.tg = -.58f * A; q.k = 2.5f / T; } else q.v += (q.tg - q.v) * q.k; t[i] = q.v; }
        alignas(16) float S[4]; _mm_store_ps(S, s); float ro = 1 + c.rough * (t[1] + t[2]); float L = (S[0] + S[2]) * nk * ro + ck * (t[0] + t[1] * 1.3f), R = (S[1] + S[3]) * nk * ro + ck * (t[0] + t[2] * 1.6f); float M = .5f * (L + R), D = .5f * (L - R) * w; L = M + D; R = M - D;
        f4 y; air_.in(set4(L, R, M, M), lo, bd, hi); alignas(16) float a[4], b[4]; _mm_store_ps(a, lo); _mm_store_ps(b, bd); (void)y; L = a[0]; R = a[1]; float st = a[2] + .9f * b[3];
        comb_[0][ci_] = L; comb_[1][ci_] = R; float cd = cd0 + dcd * (float)n; int ic = (int)cd; float fc = cd - (float)ic; int j = (ci_ - ic) & 1023, j1 = (j - 1) & 1023; L += c.combG * (comb_[0][j] + (comb_[0][j1] - comb_[0][j]) * fc); R += c.combG * (comb_[1][j] + (comb_[1][j1] - comb_[1][j]) * fc); ci_ = (ci_ + 1) & 1023;
        itd_[0][di_] = L; itd_[1][di_] = R; L = shadow_[0].lp(itd_[0][(di_ - iL) & 63]); R = shadow_[1].lp(itd_[1][(di_ - iR) & 63]); di_ = (di_ + 1) & 63;
        gL_ += dgL; gR_ += dgR; gS_ += dgS; L = L * gL_ + st * gS_; R = R * gR_ + st * gS_; out.s[n] = out.s[n] + set4(L, R, L * c.send, R * c.send);
    }
}

} // namespace ig::snd

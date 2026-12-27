#include "audio/autos.h"
#include "audio/motores.h"
#include "core/core.h"

namespace ig::snd {

// Nafteros comunes, V12 deportivo, diesel grande, moto chica y avion a helice.
static const MotD MOT[MK_COUNT] = {
    //cil ban ral   corte sube  baja largo dif  rebota sil0  sil1  emp   adm  admF mec   mecF  zumba gol  turbo pop palas nivel ref gira
    {4,  1, 800,  6500, .40f, 2.1f, 2.7f, .75f, .52f, 520,  1700,  3.f, .50f, 185, .42f, 2700, .10f, 0,   0,   0,  0, -15.f, 7, .55f},
    {12, 2, 1000, 9250, .20f, .95f, 1.45f, .16f, .46f, 1900, 9000, 15.f, .85f, 330, .55f, 3600, .22f, 0,   0,   1,  0, -8.5f, 8, .45f},
    {6,  1, 650,  2600, .45f, 2.6f, 3.2f, .60f, .50f, 420,  1000,  3.f, .35f, 120, .80f, 1900, .25f, 1,   .5f, 0,  0, -12.f, 10, .35f},
    {1,  1, 1500, 9500, .26f, 1.5f, .85f, 0,    .50f, 1300, 4200,  7.f, .40f, 420, .60f, 3400, .12f, 0,   0,   .25f, 0, -14.f, 7, .4f},
    {4,  2, 650,  2700, .24f, 1.7f, .75f, .30f, .42f, 2300, 4200,  9.f, .35f, 150, .55f, 2100, .10f, 0,   0,   0,  2, -7.f, 14, .3f},
};
const MotD& motD(int k) { return MOT[clampv(k, 0, (int)MK_COUNT - 1)]; }

// ---------- Hilo principal: que llega al oido ----------
bool autoParam(const Audio::Auto& a, const Audio::Listener& l, AutoParam& p) {
    const MotD& M = motD(a.kind); const float air = clampv(l.air, 0.f, 60.f), ka = air > 1e-6f ? minv(std::pow(air, .35f), 1.7f) : 0.f, cs = maxv(l.c, 50.f), mu = clampv(l.muffle, 0.f, 1.f); const bool den = a.propio && l.inside;
    const dvec3 rel = a.pos - l.pos; const float d = (float)length(rel); const vec3 n = d > .05f ? vec3(rel / (double)d) : vec3(l.fwd), ade = vec3(a.ade), rt = vec3(normalize(cross(l.fwd, l.up))); const float at = 1 / (1 + maxv(0.f, d - 1.5f) / M.ref), va = (float)length(a.vel);
    p = AutoParam(); p.key = a.key; p.kind = clampv(a.kind, 0, (int)MK_COUNT - 1); p.sem = (u32)(a.key * 2654435761u); p.dop = a.propio ? 1.f : clampv(cs / maxv(cs + dot(vec3(a.vel - l.vel), n), cs * .35f), .5f, 1.9f);
    float g = ka * at * (1 - .6f * mu); if (l.inside && !a.propio) g *= .30f; if (g * dbg(M.nivel) < 3e-5f && !(a.boc > 0)) return false;
    p.g = a.rpm > 60 || a.arranca > 0 ? g * dbg(M.nivel) : 0; p.rpm = maxv(a.rpm, 0.f) * p.dop; p.carga = clampv(a.carga, -1.f, 1.f); p.gas = clampv(a.gas, 0.f, 1.f); p.arr = a.arranca; const float atras = dot(n, ade);         // 1: el oyente esta atras del auto
    if (den) { p.dentro = 1; p.esc = a.kind == MK_AVION ? .8f : .42f; p.adm = 1.15f; p.mec = .9f; p.lpf = a.kind == MK_AVION ? 2600.f : a.kind == MK_V12 ? 5200.f : 1900.f; p.g *= a.kind == MK_AVION ? .55f : a.kind == MK_V12 ? .80f : .50f; } else { p.esc = 1 + M.gira * atras; p.adm = 1 - .55f * atras * (a.kind == MK_V12 ? .3f : 1.f); p.mec = 1 - .5f * atras; p.lpf = clampv(1000.f * std::pow(6.f / (.005f * maxv(d, 1.f)), .6667f), 80.f, 19000.f); if (atras < 0) p.lpf = minv(p.lpf, 15000 + 7000 * atras); if (l.inside) p.lpf = minv(p.lpf, 750.f); } p.lpf *= 1 - .75f * mu;
    // gomas contra el piso: el ruido crece con la velocidad (unos 30 dB cada vez que se multiplica por diez)
    const float rk = std::pow(clampv(va / 28.f, 0.f, 3.f), 1.5f) * clampv(a.apoya, 0.f, 1.5f), lr = a.kind == MK_DIESEL ? -14.f : a.kind == MK_MOTO ? -25.f : a.propio ? -21.f : -18.5f; p.gr = ka * (1 - .6f * mu) / (1 + maxv(0.f, d - 1.5f) / 6) * (l.inside && !a.propio ? .30f : 1.f); p.rod = rk * dbg(lr) * (den ? 1.1f : 1.f); p.rodF = p.dop * (a.kind == MK_DIESEL ? .72f : 1.f) * (.86f + .28f * (float)hash01(p.sem)); p.moj = a.mojado * std::pow(clampv(va / 22.f, 0.f, 2.f), 1.7f) * dbg(-20) * (den ? .4f : 1.f);
    p.grava = a.piso == 1 ? std::sqrt(clampv(va / 12.f, 0.f, 1.6f)) * dbg(-19) : a.piso == 2 ? std::sqrt(clampv(va / 14.f, 0.f, 1.4f)) * dbg(-29) : 0.f; p.adoq = a.piso == 3 ? clampv(va / .12f, 0.f, 400.f) : 0.f; if (a.piso == 2) p.rod *= .45f;
    p.chi = std::pow(clampv(a.chirrido, 0.f, 1.2f), 1.3f) * dbg(a.propio ? -13.f : -16.f) * (den ? .45f : 1.f); p.chiF = a.chF * p.dop; p.boc = a.boc * dbg(a.propio && den ? -15.f : -10.f) * (a.kind == MK_DIESEL ? 1.3f : 1.f);
    const float k = d / (d + .8f); p.pan = den ? 0.f : dot(n, rt) * k; p.width = clampv(3.2f / (d + 1), .04f, .8f) * (den ? .5f : 1.f); p.send = den ? .02f : .10f + .22f * (1 - std::exp(-d / 60.f)); return true;
}

// ---------- Hilo de audio ----------
void AutoVoice::start(const AutoParam& p, u32 seed) { *this = AutoVoice(); key = p.key; on = true; t_ = cur_ = p; cur_.g = cur_.gr = 0; cur_.chi = cur_.boc = 0; r_ = Rnd(seed ^ p.sem); ph_ = r_.uni(); arma(); dph_ = p.rpm / 120 * DT; }
// Orden de encendido: en el V12 las dos bancadas se alternan y, como la V no es de 60 grados justos, el paso es apenas desparejo
void AutoVoice::arma() {
    const MotD& M = motD(cur_.kind); Rnd q(cur_.sem | 1); ne_ = 0; for (int i = 0; i < M.cil; i++) { float ph = ((float)i + .02f) / (float)M.cil; if (M.cil == 12) ph += (i & 1 ? 2.5f : -2.5f) / 720; if (M.palas) ph += (i & 1 ? .006f : -.006f); fc_[i] = 1 + .07f * q.bi(); dc_[i] = M.dif * SRf * .001f * (q.uni() + (M.cil == 4 && (i == 1 || i == 2) ? .6f : 0.f)); ev_[ne_++] = {ph - std::floor(ph), (u8)i, (u8)(M.ban > 1 ? i & 1 : 0), 0}; float pa = ph + .43f; ev_[ne_++] = {pa - std::floor(pa), (u8)i, (u8)(i & 1), 1}; }
    for (int i = 0; i < M.palas * 2; i++) { const float ph = ((float)i + .37f) / (float)(M.palas * 2); ev_[ne_++] = {ph, (u8)i, 0, 2}; } std::sort(ev_, ev_ + ne_, [](const Ev& a, const Ev& b) { return a.ph < b.ph; }); k_ = 0; while (k_ < ne_ && ev_[k_].ph <= ph_) k_++;
}
void AutoVoice::render(Bus& out) {
    auto go = [](float& x, float t, float k) { x += (t - x) * k; }; AutoParam& c = cur_; if (idle++ > 220) t_.g *= .96f, t_.gr *= .96f, t_.boc = 0; if (t_.kind != c.kind) { c.kind = t_.kind; arma(); }
    const float K = .10f; go(c.g, t_.g, .07f); go(c.gr, t_.gr, .07f); go(c.rpm, t_.rpm, .16f); go(c.carga, t_.carga, .22f); go(c.gas, t_.gas, .16f); go(c.esc, t_.esc, K); go(c.adm, t_.adm, K); go(c.mec, t_.mec, K); go(c.dentro, t_.dentro, .2f); go(c.rod, t_.rod, K); go(c.rodF, t_.rodF, K); go(c.grava, t_.grava, K); go(c.adoq, t_.adoq, K); go(c.moj, t_.moj, K); go(c.chi, t_.chi, t_.chi > c.chi ? .20f : .06f); go(c.chiF, t_.chiF, .08f); go(c.boc, t_.boc, t_.boc > c.boc ? .30f : .12f); go(c.arr, t_.arr, .15f); go(c.pan, t_.pan, .12f); go(c.lpf, t_.lpf, K); go(c.width, t_.width, K); go(c.send, t_.send, K); go(c.dop, t_.dop, .12f); if (silent()) return;
    const MotD& M = motD(c.kind); const float rn = clampv(c.rpm / M.corte, 0.f, 1.15f), ca = clampv(c.carga, 0.f, 1.f), lento = 1 - smoothstep(M.ral * 1.1f, M.ral * 2.2f, c.rpm); float bE[BLK], bD[BLK], bA[BLK], bM[BLK]; const bool gira = c.rpm > 60 && c.g > 1e-5f;
    if (gira) {
        // las vueltas nunca son perfectas: en ralenti hasta se escuchan las explosiones que salen mas flojas
        const float vag = 1 + lento * .012f * w_[0].step(r_, 1.7f) + .0022f * w_[1].step(r_, 9), dp1 = c.rpm * vag / 120 * DT, ddp = (dp1 - dph_) / BLK; float dph = dph_; dph_ = dp1; const float sg = lerp(.17f, .035f, minv(1.f, ca * 1.4f + rn * .6f)), am = c.carga > .015f ? .13f + .87f * std::pow(ca, .8f) : .07f;
        const float ts = M.sube * (1.25f - .45f * ca), tb = M.baja * (1.12f - .3f * ca), d1 = std::exp(-1000.f * DT / tb), d2 = std::exp(-1000.f * DT / ts), tm = std::log(tb / ts) * tb * ts / (tb - ts), pn = 1 / (std::exp(-tm / tb) - std::exp(-tm / ts)); const float asb = std::exp(-1000.f * DT / (1.9f * (M.cil == 12 ? .62f : 1.f))), ass = std::exp(-1000.f * DT / (.55f * (M.cil == 12 ? .55f : 1.f)));
        // petardeo: al soltar el acelerador en vueltas altas queda nafta sin quemar que explota en el escape
        if (M.pop > 0) { if (caAnt_ > .45f && c.carga < .12f && rn > .42f) popA_ = maxv(popA_, M.pop * rn); caAnt_ = maxv(c.carga, caAnt_ - BDT * 5); popA_ *= c.carga > .2f ? .9f : .9975f; }
        const float cg = 430 + 170 * ca, Lp = clampv(2 * M.largo / cg * SRf, 30.f, (float)NP - 40), lpR = 900 + 1500 * ca, em = M.emp * std::pow(ca, .7f) * (.35f + .65f * rn), si = lerp(M.sil0, M.sil1, clampv(ca * (.35f + .75f * rn) + .25f * rn * rn, 0.f, 1.f)), ks = .30f * ca * (.3f + rn), hum = (float)M.cil / (float)M.ban, bom = .22f * (.35f + .65f * ca) * (1 - .4f * rn);
        for (int b = 0; b < M.ban; b++) { c_[b].re.set(lpR); c_[b].ra.set(clampv(420 + 900 * rn, 300.f, 1500.f)); c_[b].sil.set(si, .75f); c_[b].ch.set(1700 + 1900 * ca, .5f); c_[b].cs.set(28); } const float fa = M.admF * (.9f + .2f * rn) * c.dop; ad_[0].set(fa, 3.2f); ad_[1].set(fa * 2.15f, 2.8f); ad_[2].set(fa * 3.7f, 1.8f); ha_.set(90); me_.set(M.mecF * c.dop, .9f); if (M.gol > 0) { go_[0].set(820 * c.dop, 5); go_[1].set(1650 * c.dop, 6); go_[2].set(2900 * c.dop, 5); }
        const float aa = (.10f + .90f * std::pow(c.gas, 1.2f)) * (.35f + .65f * rn), dm = std::exp(-1000.f * DT / .8f), mm = (.12f + .88f * std::pow(rn, 1.4f)), zf = M.cil == 12 ? 33.f : M.palas ? 13.f : 21.f, gk = M.gol * (1.15f - .55f * ca) * (1.1f - .6f * rn); float ph = ph_; const float mach = M.palas ? minv(1.05f, c.rpm / 2700 * .79f) : 0.f, hA = M.palas ? 2.6f * std::pow(mach, 3.4f) * (.45f + .55f * ca) : 0.f, hs = std::exp(-1000.f * DT / .28f), hb = std::exp(-1000.f * DT / .75f); hh_.set(300);
        for (int n = 0; n < BLK; n++) {
            dph += ddp; ph += dph; i_ = (i_ + 1) & (NI - 1); float knock = 0;
            for (;;) {
                if (k_ >= ne_) { if (ph < 1) break; ph -= 1; k_ = 0; continue; } const Ev& e = ev_[k_]; if (ph < e.ph) break; k_++; const float hace = minv((ph - e.ph) / maxv(dph, 1e-9f), 1.f), t = 1 - hace;
                if (e.que == 0) { float a = am * fc_[e.cil] * (1 + sg * r_.gauss()); if (lento > .3f && M.pop > 0 && r_.chance(.05f)) a *= .35f; if (popA_ > .05f && c.carga < .15f && r_.chance(.10f * popA_)) a += r_.range(.7f, 2.1f) * popA_; mete(c_[e.ban].in, t + dc_[e.cil], a); if (gk > 0) knock += gk * (.7f + .5f * r_.gauss()); em_ += .55f + .3f * r_.bi(); }
                else if (e.que == 1) { mete(adm_, t, aa * fc_[e.cil] * (1 + .06f * r_.gauss()) * (e.ban ? .8f : 1.f)); em_ += .75f + .35f * r_.bi(); } else mete(hel_, t, hA * (1 + .03f * r_.gauss()) * (e.cil & 1 ? 1.04f : .96f));
            }
            float E = 0, D = 0; for (int b = 0; b < M.ban; b++) {
                Cano& k = c_[b]; const float x = k.in[i_]; k.in[i_] = 0; k.p1 = k.p1 * d1 + x; k.p2 = k.p2 * d2 + x; float y = (k.p1 - k.p2) * pn; y += bom * sinr(ph * hum + (b ? .5f : 0.f)); y -= k.cs.lp(y);                               // soplido mas el bombeo del piston, sin la parte continua
                const int j = jd_; const float q = (float)j - Lp + (float)NP; const int j0 = (int)q; const float f = q - (float)j0; const float rb = k.d[j0 & (NP - 1)] + (k.d[(j0 + 1) & (NP - 1)] - k.d[j0 & (NP - 1)]) * f; const float v = y - M.rebota * k.re.lp(rb); k.d[j & (NP - 1)] = v;
                float s = v; if (em > .2f) { const float at = 38, u = k.d[(j - 38) & (NP - 1)], qq = (float)j - at + clampv(em * u, -34.f, 34.f) + (float)NP; const int a0 = (int)qq; const float ff = qq - (float)a0; s = k.d[a0 & (NP - 1)] + (k.d[(a0 + 1) & (NP - 1)] - k.d[a0 & (NP - 1)]) * ff; }                                                                                     // empinado: lo que tiene mas presion llega antes
                const float so = s > 0 ? s * s : 0.f, ru = k.ch.bp(r_.bi()) * so * ks * 2.6f, o = k.sil.lp(k.ra.hp(s) + .22f * s + ru); E += o; D += b ? -o : o;
            }
            jd_ = (jd_ + 1) & (NP - 1); if (M.palas) { const float x = hel_[i_]; hel_[i_] = 0; h1_ = h1_ * hb + x; h2_ = h2_ * hs + x; const float y = hh_.hp((h1_ - h2_) * 1.9f); E += y; }
            const float x = adm_[i_]; adm_[i_] = 0; a1_ = a1_ * asb + x; a2_ = a2_ * ass + x; float y = -(a1_ - a2_) * 1.6f; y = ha_.hp(y) * (1 + .10f * r_.bi()); bA[n] = .30f * y + ad_[0].bp(y) + .85f * ad_[1].bp(y) + .55f * ad_[2].bp(y);
            em_ *= dm; float m = me_.bp(r_.bi()) * em_ * mm; m += M.zumba * mm * .10f * (sinr(ph * zf) + .5f * sinr(ph * zf * 2 + .2f)); if (M.gol > 0) { const float kn = knock * 2.2f; m += 1.3f * go_[0].bp(kn) + 1.6f * go_[1].bp(kn) + .9f * go_[2].bp(kn); } bM[n] = m; bE[n] = E; bD[n] = D;
        }
        ph_ = ph; if (M.turbo > 0) { go(tur_, ca * rn, .004f); if (tur_ > .03f) { const float f = (1800 + 5200 * tur_) * c.dop * DT; for (int n = 0; n < BLK; n++) { wz_ += f; if (wz_ >= 1) wz_ -= 1; bM[n] += M.turbo * .22f * tur_ * sinr(wz_); } } }
        // nivel parejo entre motores: el timbre sale de la cuenta de arriba, el volumen sigue a las vueltas y a la carga
        float sq = 0; for (int n = 0; n < BLK; n++) { const float s = c.esc * bE[n] + M.adm * c.adm * bA[n] + M.mec * c.mec * bM[n]; bE[n] = s; bD[n] *= c.esc; sq += s * s; } sq /= BLK; const float dt = sq > ms_ ? .030f : .010f; if (ms_ <= 0) ms_ = sq; ms_ += (sq - ms_) * dt;
        const float ob = dbg(-17 + 8 * std::pow(rn, .7f) + 9 * std::pow(ca, .7f) * (.35f + .65f * std::sqrt(rn))), k0 = agc_, k1 = minv(ob / std::sqrt(ms_ + 1e-7f), 60.f); agc_ += (k1 - agc_) * .05f; for (int n = 0; n < BLK; n++) { const float k = k0 + (agc_ - k0) * ((float)n / BLK); bE[n] *= k; bD[n] *= k; } if (c.dentro > .02f) { cab_.set(92, 2.4f); cb_.set(178, 2.2f); for (int n = 0; n < BLK; n++) { const float s = bE[n]; bE[n] = s + c.dentro * (.75f * cab_.bp(s) + .35f * cb_.bp(s)); } }
    } else { for (int n = 0; n < BLK; n++) bE[n] = bD[n] = 0; ms_ = 0; agc_ = 1; dph_ = c.rpm / 120 * DT; popA_ = 0; }
    if (c.arr > .01f) { // burro de arranque: gira pesado, se frena en cada compresion
        const float f0 = 415 * c.dop, m0 = (float)M.cil * .5f; tu_.set(1300, 1.1f); for (int n = 0; n < BLK; n++) { ap_ += 3.4f * DT; if (ap_ >= 1) ap_ -= 1; const float co = .5f + .5f * sinr(ap_ * m0 + .25f), f = f0 * (1 - .16f * co); wa_ += f * DT; if (wa_ >= 1) wa_ -= 1; const float s = sinr(wa_) + .7f * sinr(wa_ * 2 + .1f) + .45f * sinr(wa_ * 3) + .3f * sinr(wa_ * 5 + .3f); bE[n] += c.arr * (.10f + .09f * co) * (s + 1.4f * tu_.bp(r_.bi())); } if (!gira) for (int n = 0; n < BLK; n++) bE[n] *= .6f; }
    // gomas, bocina
    float rL[BLK], rD[BLK]; const bool rueda = c.rod + c.moj + c.grava > 1e-5f, chi = c.chi > 2e-4f, boc = c.boc > 2e-4f; for (int n = 0; n < BLK; n++) rL[n] = rD[n] = 0;
    if (rueda) {
        ro_.set(880 * c.rodF, .55f); rg_.set(150, .7f); mj_.set(4200 * c.rodF, .5f); const float be = 1 + .10f * w_[2].step(r_, 6), ka = 1.9f * c.rod * be, kg = c.rod * lerp(1.1f, 4.4f, c.dentro) * (1 + .25f * w_[3].step(r_, 11)), km = c.moj * 2.0f, rate = c.grava > 0 ? 900 * c.grava / dbg(-19) : 0; const float da = c.adoq * DT;
        for (int n = 0; n < BLK; n++) {
            const float w = r_.bi(), w2 = r_.bi(); float a = ka * ro_.bp(w), g = kg * rg_.lp(w2); if (c.adoq > 1) { b2_ += da; if (b2_ >= 1) b2_ -= 1; const float e = sinr(b2_); a *= 1 + .7f * e; g += c.rod * 1.6f * e * (1 + .4f * w); } if (km > 1e-6f) a += km * mj_.bp(w2);
            if (rate > 0) { if ((gt_ -= DT) <= 0) { gt_ = r_.expo(1 / rate); const float f = TAU * r_.range(700, 5200) * DT, de = std::exp(-6.9f / (r_.range(.002f, .007f) * SRf)); ga_ = 2 * de * std::cos(f); gb_ = de * de; gy1_ += std::exp(.8f * minv(r_.gauss(), 1.5f)) * std::sin(f) * (w > 0 ? 1.f : -1.f); } const float y = ga_ * gy1_ - gb_ * gy2_; gy2_ = gy1_; gy1_ = y; a += c.grava * 1.5f * y; } rL[n] = a + g; rD[n] = .45f * a * w2;
        }
    }
    if (chi) { // la goma se agarra y se suelta: un tono agudo que tiembla, porque los tacos saltan unas seis veces por segundo, montado sobre un roce ancho
        const float ni = clampv(c.chi * lerp(4.6f, 10.f, c.dentro), 0.f, 1.f), tono = smoothstep(.10f, .50f, ni); float fz[2], z1[2]; for (int i = 0; i < 2; i++) { const float v = w_[4 + i].step(r_, 1.9f); salto_[i] += (5.4f + 1.3f * (float)i + 1.2f * v) * BDT; salto_[i] -= std::floor(salto_[i]); const float h = .5f + .5f * sinr(salto_[i]); fz[i] = (i ? 1490.f : 1180.f) * c.chiF * (1 + .045f * v + .05f * (h - .5f)); z1[i] = tono * lerp(.35f, 1.f, h * h); cr_[i].set(fz[i] * (i ? 1.3f : .8f), 1.1f); }
        jt_.set(70); am_.set(40); const float dz0 = (z1[0] - za_[0]) / BLK, dz1 = (z1[1] - za_[1]) / BLK, kr = 1.9f - .7f * tono; auto voz = [](float p) { return sinr(p) + .42f * sinr(p * 2 + .13f) + .26f * sinr(p * 3 + .4f) + .15f * sinr(p * 4) + .08f * sinr(p * 5 + .2f); };
        for (int n = 0; n < BLK; n++) { const float j = jt_.lp(r_.bi()) * 5.5f, a = maxv(.2f, 1 + 6.f * am_.lp(r_.bi())), w = r_.bi(); za_[0] += dz0; za_[1] += dz1; c1_ += fz[0] * (1 + .022f * j) * DT; c2_ += fz[1] * (1 - .020f * j) * DT; if (c1_ >= 1) c1_ -= 1; if (c2_ >= 1) c2_ -= 1; rL[n] += c.chi * (a * .58f * sat(za_[0] * voz(c1_) + .85f * za_[1] * voz(c2_) + .30f * tono * w) + kr * (cr_[0].bp(w) + .8f * cr_[1].bp(r_.bi()))); }
    } else za_[0] = za_[1] = 0;
    if (boc) { // bocina de dos notas; la de camion, de aire, mas grave
        const bool gr = c.kind == MK_DIESEL; const float q = .94f + .12f * (float)hash01(c.sem ^ 77u), f1 = (gr ? 262.f : c.kind == MK_MOTO ? 455.f : 408.f) * q * c.dop, f2 = f1 * (c.kind == MK_MOTO ? 1.004f : 1.223f); for (int n = 0; n < BLK; n++) { b1_ += f1 * DT; be_ += f2 * DT; if (b1_ >= 1) b1_ -= 1; if (be_ >= 1) be_ -= 1; auto nota = [](float p) { return sat(2.4f * sinr(p) + 1.1f * sinr(p * 2 + .08f)) + .55f * sinr(p * 5 + .2f) + .60f * sinr(p * 6 + .5f) + .40f * sinr(p * 7) + .25f * sinr(p * 9 + .3f); }; rL[n] += c.boc * .42f * (nota(b1_) + nota(be_)); }
    }
    // al oido: aire, lado, ancho
    ai_[0].set(c.lpf * (1 - .55f * maxv(0.f, c.pan))); ai_[1].set(c.lpf * (1 - .55f * maxv(0.f, -c.pan))); sh_[0].a = ai_[0].a; sh_[1].a = ai_[1].a; const float p = clampv(c.pan, -1.f, 1.f), pl = std::sqrt(.5f - .42f * p) * 1.35f, pr = std::sqrt(.5f + .42f * p) * 1.35f, tE[2] = {c.g * pl, c.g * pr}, tR[2] = {c.gr * pl, c.gr * pr}; float g0 = gE_[0], g1 = gE_[1], r0 = gR_[0], r1 = gR_[1]; const float dg0 = (tE[0] - g0) / BLK, dg1 = (tE[1] - g1) / BLK, dr0 = (tR[0] - r0) / BLK, dr1 = (tR[1] - r1) / BLK, w = c.width;
    for (int n = 0; n < BLK; n++) { g0 += dg0; g1 += dg1; r0 += dr0; r1 += dr1; float L = (bE[n] + w * bD[n]) * g0 + (rL[n] + w * rD[n]) * r0, R = (bE[n] - w * bD[n]) * g1 + (rL[n] - w * rD[n]) * r1; L = sh_[0].lp(ai_[0].lp(L)); R = sh_[1].lp(ai_[1].lp(R)); out.s[n] = out.s[n] + set4(L, R, L * c.send, R * c.send); } gE_[0] = g0; gE_[1] = g1; gR_[0] = r0; gR_[1] = r1;
}

} // namespace ig::snd

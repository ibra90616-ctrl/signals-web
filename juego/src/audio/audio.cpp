#include "audio/audio.h"
#include "audio/ambientes.h"
#include "audio/autos.h"
#include "audio/banco.h"
#include "audio/motores.h"
#include "audio/musica.h"
#include "plat/platform.h"
#include <chrono>

namespace ig {
using namespace snd;

// ---------- Mensajes del hilo principal al de audio ----------
struct MPlay { int id = 0, var = 0; float vol = 1, pitch = 1, pan = 0, lpf = 0; bool world = false, moves = false; dvec3 pos, vel; double delay = 0; };
struct MVol { float master, sfx, music, ui, amb; };
struct MMusic { int track; float fade; };
struct MLis { dvec3 pos; vec3 fwd, up, rt, vel; float air, c, muffle, room, craft, pared[2]; bool inside; };
struct Msg { enum K : int { Play, Eng, Lp, Aut, Lis, Vol, Mus, Mood, Pause, Stop } k; alignas(8) unsigned char raw[168]; };
template <class T> static Msg msg(Msg::K k, const T& v) { static_assert(std::is_trivially_copyable_v<T> && sizeof(T) <= sizeof(Msg::raw)); Msg m; m.k = k; memcpy(m.raw, &v, sizeof v); return m; }
template <class T> static T get(const Msg& m) { T v; memcpy(&v, m.raw, sizeof v); return v; }

// ---------- Hilo de audio ----------
struct Voice {
    const Clip* c = nullptr; int id = 0, prio = 0; bool world = false, die = false; u64 pos = 0, inc = 0; float vol = 1, pan = 0, ref = 1, send = 0, lpf = 0, fade = 1; double rate = 1; dvec3 p, v; f4 g, gt, a, z; int itL = 0, itR = 0; bool fresh = true; float lev = 0;
};
struct Mixer {
    Ring<Msg, 4096> q; Bank* bank = nullptr; static constexpr int NV = 56, MAXV = 40, NP = 96, NL = 24; Voice v[NV]; struct Pend { MPlay m; bool on = false; } pend[NP]; EngVoice eng[EngTracker::GROUPS + 8]; LoopVoice loops[NL]; static constexpr int NA = 14; AutoVoice autos[NA]; std::vector<float> eco = std::vector<float>(16384, 0.f); u32 ew = 0; struct Rebote { float d = 400, g = 0; One f; } reb[2]; Music music; Reverb field, hall; Limiter lim; MLis L{}; MVol vt{1, 1, 1, 1, 1}, vc{0, 0, 0, 0, 0}; Rnd r{1234};
    Bus sfx, amb, ui, wet, car; alignas(16) float ml[BLK], mr[BLK]; float out[BLK * 2]; int at = BLK; bool paused = false; float pg = 1; Biquad hp[2]; One det[2]; float env = 0, slow = -60, cg = 1, roomc = 0, airc = 1; std::atomic<float> cpu{0}, cpuMax{0}, peak{0}, rms{0}; std::atomic<int> nv{0}, ne{0}, nl{0}, nn{0}, drop{0}, bad{0}, mdone{0};
    void init(Bank* b) { bank = b; field.init(2.3f, 3); field.set(2.6f, 1500, 45, .5f); hall.init(.95f, 4); hall.set(1.9f, 4200, 90, .4f); lim.reset(); hp[0].hpf(20, .7071f); hp[1].hpf(20, .7071f); det[0].set(90); det[1].set(90); L.pos = {}; L.fwd = {0, 1, 0}; L.up = {0, 0, 1}; L.rt = {1, 0, 0}; L.air = 1; L.c = 340; L.craft = 40; music.init(*b); }
    void begin(const MPlay& m) {
        const Clip* c = bank->get(m.id, m.var); if (!c) return; const SndInfo& in = sndInfo(m.id); int live = 0; Voice *f = nullptr, *w = nullptr; float wl = 1e9f; for (auto& x : v) { if (!x.c) { if (!f) f = &x; continue; } if (x.die) continue; live++; float s = (float)x.prio * 12 + todb(x.lev + 1e-4f); if (s < wl) { wl = s; w = &x; } }
        if (live >= MAXV) { if (w && wl > (float)in.prio * 12 + todb(m.vol + 1e-4f)) return; if (w) w->die = true; } if (!f) return;
        Voice& x = *f; x = Voice(); x.c = c; x.id = m.id; x.prio = in.prio; x.world = m.world; x.vol = m.vol * c->g * dbg(in.vj * r.bi()); x.rate = clampv(m.pitch * (1 + in.pj * r.bi()), .1f, 8.f); x.pan = m.pan; x.ref = in.ref; x.send = in.send; x.lpf = m.lpf; x.p = m.pos; x.v = m.vel; x.g = x.gt = x.z = _mm_setzero_ps(); x.a = set1(1);
    }
    void place(Voice& x) { // ganancias y filtro del bloque
        float g = x.vol, gl, gr, lp = 19000, sd = 0, dop = 1; if (!x.world) { gl = g * std::sqrt(.5f - .5f * x.pan) * 1.414f; gr = g * std::sqrt(.5f + .5f * x.pan) * 1.414f; x.itL = x.itR = 0; }
        else {
            dvec3 rel = x.p - L.pos; float d = (float)length(rel); vec3 n = d > 1e-3f ? vec3(rel / (double)d) : L.fwd; float air = clampv(L.air, 0.f, 60.f), ka = air > 1e-6f ? minv(std::pow(air, .35f), 1.7f) : 0.f; float at = 1 / (1 + d / x.ref), ga = ka * at, la = 1000.f * std::pow(6.f / (.005f * maxv(d, 1.f)), .6667f); bool near = d < 3.5f;
            if (L.c < 270 && air < .1f) la = minv(la, 1000.f * std::pow(6.f / (.1f * maxv(d, 1.f)), .6667f)); if (air > 5) la = minv(la, 2600.f); if (L.inside) { if (near) ga = at; else { ga *= .22f; la = minv(la, 750.f); } }
            float gs = d < 3.5f && L.inside ? 0.f : (L.inside ? .5f : .4f) * (1 - smoothstep(L.craft * .8f, L.craft * 1.6f, d)) * minv(1.f, 14 / (d + 6)) * (L.inside ? 1.f : saturate(1 - air * 8)); float wa = ga * ga, ws = gs * gs, s = wa + ws; float g0 = std::sqrt(s); lp = s > 0 ? std::exp((std::log(clampv(la, 60.f, 19000.f)) * wa + std::log(L.inside ? 650.f : 420.f) * ws) / s) : 400; float mu = clampv(L.muffle, 0.f, 1.f); g *= g0 * (1 - .6f * mu); lp *= 1 - .75f * mu; if (x.lpf > 0) lp = minv(lp, x.lpf);
            float k = d / (d + .6f), p = dot(n, L.rt) * k, fr = dot(n, L.fwd); if (fr < 0) lp = minv(lp, 15000 + 6500 * fr * k); gl = g * std::sqrt(.5f - .42f * p) * 1.3f; gr = g * std::sqrt(.5f + .42f * p) * 1.3f; x.itL = (int)(maxv(0.f, p) * 30); x.itR = (int)(maxv(0.f, -p) * 30);
            float vr = dot(vec3(x.v) - L.vel, n), c = maxv(L.c, 50.f); dop = clampv(c / maxv(c + vr, c * .35f), .5f, 2.f); sd = x.send * (L.inside && !near ? .3f : 1.f) * (1 + minv(1.5f, d / (x.ref * 4))); x.p += x.v * (double)BDT;
        }
        x.lev = maxv(gl, gr); x.gt = set4(gl, gr, gl * sd, gr * sd); float al = lpk(lp); f4 A = set1(al); if (x.world) { float p = clampv((x.itL - x.itR) / 30.f, -1.f, 1.f); A = set4(lpk(lp * (1 - .6f * maxv(0.f, p))), lpk(lp * (1 - .6f * maxv(0.f, -p))), 0, 0); A = _mm_movelh_ps(A, A); } x.a = A; x.inc = (u64)(x.rate * dop * 4294967296.0); if (x.fresh) { x.g = x.gt; x.fresh = false; }
    }
    void render(Voice& x, Bus& o) {
        const Clip& c = *x.c; f4 gt = x.gt; if (x.die) gt = _mm_setzero_ps(); f4 g = x.g, dg = (gt - g) * set1(1.f / BLK), z = x.z; const f4 a = x.a; u64 ps = x.pos; const u64 in = x.inc; int iL = x.itL, iR = x.itR; bool two = iL != iR; const float fk = 1.f / 4294967296.f; int N = c.n;
        for (int n = 0; n < BLK; n++) {
            int i = (int)(ps >> 32); if (i >= N) { x.c = nullptr; return; } f4 w = crw((float)(u32)ps * fk); float l, r2; if (c.ch == 2) rd2(c.d + i * 2, w, l, r2); else if (two) { int a1 = i - iL, b1 = i - iR; l = a1 >= -1 ? rd1(c.d + a1, w) : 0; r2 = b1 >= -1 ? rd1(c.d + b1, w) : 0; } else l = r2 = rd1(c.d + i, w);
            z = z + a * (_mm_movelh_ps(set4(l, r2, 0, 0), z) - z); o.s[n] = o.s[n] + _mm_movehl_ps(z, z) * g; g = g + dg; ps += in;
        }
        x.pos = ps; x.g = gt; x.z = z; if (x.die) x.c = nullptr;
    }
    void handle(const Msg& m) {
        switch (m.k) {
            case Msg::Play: { MPlay p = ::ig::get<MPlay>(m); if (p.delay < BDT) begin(p); else { Pend* f = nullptr; for (auto& e : pend) if (!e.on) { f = &e; break; } if (f) { f->m = p; f->on = true; } else drop++; } break; }
            case Msg::Eng: { EngParam p = ::ig::get<EngParam>(m); EngVoice *f = nullptr, *e = nullptr; for (auto& x : eng) { if (x.on && x.id == p.id) { f = &x; break; } if (!x.on && !e) e = &x; } if (p.kind < 0) { if (f) { f->idle = 0; f->target().g = f->target().gs = 0; } } else if (f) f->set(p); else if (e && p.g + p.gs > 1e-5f) e->start(p, r.bits(), bank); break; }
            case Msg::Lp: { LoopParam p = ::ig::get<LoopParam>(m); LoopVoice *f = nullptr, *e = nullptr; for (auto& x : loops) { if (x.on && x.key == p.key && x.kind() == p.kind) { f = &x; break; } if (!x.on && !e) e = &x; } if (f) f->set(p); else if (e && p.g > 1e-5f) e->start(p, r.bits(), bank); break; }
            case Msg::Aut: { AutoParam p = ::ig::get<AutoParam>(m); AutoVoice *f = nullptr, *e = nullptr; for (auto& x : autos) { if (x.on && x.key == p.key) { f = &x; break; } if (!x.on && !e) e = &x; } if (f) f->set(p); else if (e && p.g + p.gr > 1e-5f) e->start(p, r.bits()); break; }
            case Msg::Lis: L = ::ig::get<MLis>(m); break; case Msg::Vol: vt = ::ig::get<MVol>(m); break; case Msg::Mus: { MMusic u = ::ig::get<MMusic>(m); music.play(u.track, u.fade); break; } case Msg::Mood: music.mood(::ig::get<float>(m)); break; case Msg::Pause: paused = ::ig::get<bool>(m); break;
            case Msg::Stop: for (auto& x : v) if (x.c && x.world) x.die = true; for (auto& e : pend) if (e.m.world) e.on = false; for (auto& x : eng) x.target().g = x.target().gs = 0; for (auto& x : loops) x.target().g = 0; for (auto& x : autos) x.target().g = x.target().gr = x.target().boc = 0; break;
        }
    }
    // Autos en una calle con edificios: el motor rebota en las fachadas de los dos lados, y de una a la otra.
    void calle() {
        for (int n = 0; n < BLK; n++) car.s[n] = _mm_setzero_ps(); bool any = false; for (auto& x : autos) if (x.on) { x.render(car); if (x.silent() && x.idle > 40) x.on = false; else any = true; }
        const float cs = maxv(L.c, 50.f); for (int s = 0; s < 2; s++) { Rebote& q = reb[s]; const float w = L.pared[s], D = 6, d = w > 0 ? clampv((std::sqrt(D * D + 4 * w * w) - D) / cs * SRf, 24.f, 7600.f) : q.d, g = w > 0 && !L.inside ? .46f * (1 - smoothstep(14.f, 34.f, w)) * 9 / (9 + w) : 0.f; const bool salta = std::fabs(d - q.d) > 260; q.g += ((salta ? 0.f : g) - q.g) * (salta ? .06f : .02f); if (salta) { if (q.g < .004f) q.d = d; } else q.d += clampv(d - q.d, -2.2f, 2.2f); q.f.set(3400); }
        if (!any && reb[0].g + reb[1].g < 1e-3f) { ew += BLK; for (int n = 0; n < BLK; n++) eco[(ew - 1 - (u32)n) & 16383] = 0; return; }
        const float d0 = reb[0].d, d1 = reb[1].d, g0 = reb[0].g, g1 = reb[1].g, dd = minv(d0 + d1, 16000.f), gg = g0 * g1 * 1.1f; auto rd = [&](float d) { const u32 i = (u32)d; const float f = d - (float)i; const float a = eco[(ew - i) & 16383], b = eco[(ew - i - 1) & 16383]; return a + (b - a) * f; };
        for (int n = 0; n < BLK; n++) { alignas(16) float v[4]; _mm_store_ps(v, car.s[n]); eco[ew & 16383] = .5f * (v[0] + v[1]); const float a = g0 > 1e-4f ? g0 * reb[0].f.lp(rd(d0)) : 0.f, b = g1 > 1e-4f ? g1 * reb[1].f.lp(rd(d1)) : 0.f, c = gg > 1e-4f ? gg * rd(dd) : 0.f, l = 1.25f * a + .35f * b + c, q = 1.25f * b + .35f * a + c; sfx.s[n] = sfx.s[n] + car.s[n] + set4(l, q, l * .35f, q * .35f); ew++; }
    }
    void block() {
        while (const Msg* m = q.peek()) { handle(*m); q.pop(); }
        for (int n = 0; n < BLK; n++) sfx.s[n] = amb.s[n] = ui.s[n] = wet.s[n] = _mm_setzero_ps(); int a = 0, b = 0, c = 0; float pt = paused ? 0.f : 1.f, p0 = pg; pg += (pt - pg) * .045f; if (pg < 2e-4f && paused) pg = 0; if (pg > .9995f) pg = 1; bool world = pg > 0 || p0 > 0;
        if (world) for (auto& e : pend) if (e.on && e.m.world && (e.m.delay -= BDT) < BDT) { e.on = false; begin(e.m); } for (auto& e : pend) if (e.on && !e.m.world && (e.m.delay -= BDT) < BDT) { e.on = false; begin(e.m); }
        for (auto& x : v) if (x.c && (world || !x.world)) { place(x); a++; render(x, x.world ? sfx : ui); }
        if (world) { for (auto& e : eng) if (e.on) { e.render(sfx); if (e.silent() && e.idle > 40) e.on = false; else b++; } calle(); for (auto& l : loops) if (l.on) { l.render(amb); if (l.silent() && l.idle > 40) l.on = false; else c++; } }
        // volumenes con curva de oido y rampa por bloque
        auto cur = [](float x) { x = clampv(x, 0.f, 1.5f); return x * x; }; MVol v0 = vc; auto go = [&](float& x, float t) { x += (cur(t) - x) * .12f; }; go(vc.master, vt.master); go(vc.sfx, vt.sfx); go(vc.music, vt.music); go(vc.ui, vt.ui); go(vc.amb, vt.amb);
        if (world) {
            const float K = 1.f / BLK; for (int n = 0; n < BLK; n++) { float u = (float)n * K; sfx.s[n] = sfx.s[n] * set1(v0.sfx + (vc.sfx - v0.sfx) * u) + amb.s[n] * set1(v0.amb + (vc.amb - v0.amb) * u); }
            roomc += (clampv(L.room, 0.f, 1.f) - roomc) * .03f; float ka = L.air > 1e-6f ? minv(1.f, std::pow(L.air, .35f)) : 0.f; airc += (ka - airc) * .05f; field.process(sfx, wet, .9f * (1 - roomc) * airc); hall.process(sfx, wet, 1.1f * roomc * maxv(airc, .0f));
            float e = 0; for (int n = 0; n < BLK; n++) { sfx.s[n] = sfx.s[n] + wet.s[n]; alignas(16) float s[4]; _mm_store_ps(s, sfx.s[n]); float x = det[0].hp(s[0]), y = det[1].hp(s[1]); e += x * x + y * y; } e = e / (2 * BLK); env += (e - env) * (e > env ? .22f : .012f);
            float lv = 4.3429448f * std::log(env + 1e-10f), over = lv + 15, gr = over < -4 ? 0 : over > 4 ? over * .62f : .62f * sqr(over + 4) / 16; slow += (maxv(lv, -60.f) - slow) * BDT / (lv > slow ? 9.f : 3.5f); gr += clampv((slow + 24) * .42f, 0.f, 5.f);   // el oido se acostumbra: un rugido sostenido baja hasta 5 dB en unos segundos
            float g0 = cg, g1 = dbg(-gr); cg = g1; for (int n = 0; n < BLK; n++) { float u = (float)n * K; sfx.s[n] = sat4(sfx.s[n] * set1((g0 + (g1 - g0) * u) * .8f)) * set1(1.25f * (p0 + (pg - p0) * u)); }
            music.duck(1 - .5f * smoothstep(-26.f, -10.f, lv + todb(vc.sfx + 1e-6f)));                      // la musica cede hasta 6 dB cuando rugen los motores
        } else { for (int n = 0; n < BLK; n++) sfx.s[n] = _mm_setzero_ps(); music.duck(1); }
        music.render(ml, mr); float pk = 0, sq = 0; for (int n = 0; n < BLK; n++) { float u = (float)n / BLK; alignas(16) float s[4], w[4]; _mm_store_ps(s, sfx.s[n]); _mm_store_ps(w, ui.s[n]); float gm = v0.music + (vc.music - v0.music) * u, gu = v0.ui + (vc.ui - v0.ui) * u, G = v0.master + (vc.master - v0.master) * u; out[n * 2] = hp[0]((s[0] + w[0] * gu + ml[n] * gm) * G); out[n * 2 + 1] = hp[1]((s[1] + w[1] * gu + mr[n] * gm) * G); }
        lim.process(out, BLK); for (float& x : out) { x = clampv(x, -.98f, .98f); pk = maxv(pk, std::fabs(x)); sq += x * x; } peak = maxv(pk, peak.load() * .996f); rms = rms.load() + (sq / (2 * BLK) - rms.load()) * .01f; nv = a; ne = b; nl = c; nn = music.notes(); mdone = music.done(); if (!(sq < 1e6f)) purge();
    }
    void purge() { // algo dejo de ser un numero: se vacian colas y filtros para no quedar mudos el resto de la partida
        memset(out, 0, sizeof out); for (auto& x : v) x.c = nullptr; for (auto& x : eng) x.on = false; for (auto& x : loops) x.on = false; for (auto& x : autos) x.on = false; std::fill(eco.begin(), eco.end(), 0.f); field.clear(); hall.clear(); music.clear(); lim.reset(); for (int i = 0; i < 2; i++) { hp[i].z1 = hp[i].z2 = det[i].z = 0; } env = 0; slow = -60; cg = 1; roomc = 0; airc = 1; peak = 0; rms = 0; bad++;
    }
    void pull(float* o, int fr) {
        FlushDenormals fd; auto t0 = std::chrono::steady_clock::now(); int need = fr; while (fr > 0) { if (at >= BLK) { block(); at = 0; } int n = minv(fr, BLK - at); memcpy(o, out + at * 2, (size_t)n * 2 * sizeof(float)); o += n * 2; at += n; fr -= n; }
        float u = (float)(std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count() * SR / maxv(need, 1)); cpu = cpu.load() + (u - cpu.load()) * .02f; cpuMax = maxv(u, cpuMax.load() * .999f);
    }
};

// ---------- Hilo principal ----------
static bool fin(const dvec3& v) { return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z); }
static bool fin(double a, double b = 0, double c = 0, double d = 0) { return std::isfinite(a) && std::isfinite(b) && std::isfinite(c) && std::isfinite(d); }
struct Audio::Impl {
    Bank bank; Mixer mx; EngTracker trk; Listener lis; double now = 0; bool ok = false, paused = false; Platform* plat = nullptr; Rnd r{99}; u8 last[FX_COUNT]{}; int track = 0, prev = 0; float mt = 0; MVol sent{-1, 0, 0, 0, 0};
    struct LIn { Loop l; LoopParam p; bool used = false, was = false; }; std::vector<LIn> loops{64}; int nl = 0; struct AIn { AutoParam p; float f = 0; int era = 0; }; std::vector<AIn> autos; std::vector<u64> sonaban; struct Fast { u64 key = 0; float m = 0; bool used = false, fresh = false; dvec3 pos, vel; float len = 10; }; std::vector<Fast> fast{32};
    void push(const Msg& m) { if (!mx.q.push(m)) mx.drop++; }
    void send(int id, const dvec3* pos, const dvec3* vel, float vol, float pitch, float pan, double delay, float lpf = 0) {
        if (!ok || !(vol > 0) || !(delay < 120) || !fin(vol, pitch, pan)) return; vol = minv(vol, 8.f); int n = bank.vars(id); if (!n) return; int k = n > 1 ? (last[id] + r.irange(1, n - 1)) % n : 0; last[id] = (u8)k; MPlay m; m.id = id; m.var = k; m.vol = vol; m.pitch = pitch; m.pan = clampv(pan, -1.f, 1.f); m.delay = maxv(delay, 0.); m.lpf = lpf; if (pos) { m.world = true; m.pos = *pos; m.vel = *vel; } push(msg(Msg::Play, m));
    }
};
Audio& Audio::get() { static Audio a; return a; }
Audio::~Audio() { if (d_) d_->bank.halt(); }              // el juego cierra con shutdown(); si no lo hizo, la plataforma ya puede no existir: solo se frenan los hilos
bool Audio::init(Platform& p) {
    shutdown(); d_ = new Impl; d_->plat = &p; d_->mx.init(&d_->bank); d_->ok = true; d_->bank.start(clampv((int)std::thread::hardware_concurrency() / 2, 2, 4));
    if (!p.openAudio([](float* o, int n, void* u) { ((Mixer*)u)->pull(o, n); }, &d_->mx)) { delete d_; d_ = nullptr; return false; } return true;
}
bool Audio::initOffline(int th) { shutdown(); d_ = new Impl; d_->mx.init(&d_->bank); d_->ok = true; d_->bank.start(maxv(th, 1)); d_->bank.wait(); return true; }
void Audio::render(float* o, int n) { if (d_) d_->mx.pull(o, n); else memset(o, 0, (size_t)n * 2 * sizeof(float)); }
void Audio::shutdown() { if (!d_) return; if (d_->plat) d_->plat->closeAudio(); d_->bank.stop(); delete d_; d_ = nullptr; }
void Audio::play(Snd s, float vol, float pitch, float pan) { if (d_) d_->send((int)s, nullptr, nullptr, vol, pitch, pan, 0); }
void Audio::playAt(Snd s, const dvec3& pos, float vol, float pitch, double delay) { if (!d_) return; const Listener& l = d_->lis; dvec3 v; if (length(l.vel) > 15 && distance(pos, l.pos) < 150) v = l.vel; playAt(s, pos, v, vol, pitch, delay); }   // lo que suena al lado de un oyente que se mueve rapido viaja con el
void Audio::playAt(Snd s, const dvec3& pos, const dvec3& vel, float vol, float pitch, double delay) {
    if (!d_ || !fin(pos) || !fin(vel)) return; const Listener& l = d_->lis; double d = distance(pos, l.pos); if (l.air > 1e-6f && d > 3) delay += d / maxv(l.c, 50.f); else if (l.air <= 1e-6f && d > l.craft * 1.6) return; if (20 * std::log10(vol / (1 + (float)d / sndInfo((int)s).ref) + 1e-9f) < -75) return; d_->send((int)s, &pos, &vel, vol, pitch, 0, delay);
}
void Audio::listener(const Listener& l) { if (d_ && fin(l.pos) && fin(l.fwd) && fin(l.up) && fin(l.vel) && fin(l.zen) && fin(l.air, l.c, l.muffle, l.room) && fin(l.h, l.craft)) { Listener& q = d_->lis; q = l; q.air = clampv(l.air, 0.f, 100.f); q.c = clampv(l.c, 50.f, 3000.f); q.muffle = saturate(l.muffle); q.room = saturate(l.room); q.h = maxv(l.h, 0.f); q.craft = maxv(l.craft, 1.f); } }
void Audio::engine(const Engine& e) { if (d_ && fin(e.pos) && fin(e.vel) && fin(e.dir) && fin(e.thrust, e.throttle, e.de, e.ve)) { Engine q = e; q.thrust = clampv(e.thrust, 0.f, 1e9f); q.ve = clampv(e.ve, 0.f, 1e6f); q.de = clampv(e.de, 0.f, 100.f); d_->trk.engine(q); } }
void Audio::loop(const Loop& l) { if (!d_ || l.kind < 0 || l.kind >= LOOP_COUNT || !fin(l.pos) || !fin(l.level, l.pitch)) return; Impl::LIn* f = nullptr; for (auto& x : d_->loops) { bool busy = x.used || x.was; if (busy && x.l.key == l.key && x.l.kind == l.kind) { f = &x; break; } if (!busy && !f) f = &x; } if (f) { f->l = l; f->l.level = clampv(l.level, 0.f, 4.f); f->used = true; } }
void Audio::coche(const Auto& a) { if (!d_ || !fin(a.pos) || !fin(a.vel) || !fin(a.ade) || !fin(a.rpm, a.carga, a.gas, a.chirrido) || d_->autos.size() >= 64) return; Impl::AIn q; if (!autoParam(a, d_->lis, q.p)) return; q.f = q.p.g + q.p.gr * .6f + q.p.boc * q.p.gr * 3 + (a.propio ? 10.f : 0.f); d_->autos.push_back(q); }
void Audio::fastBody(u64 key, const dvec3& pos, const dvec3& vel, float len) { if (!d_ || !fin(pos) || !fin(vel) || !(len > 0)) return; Impl::Fast* f = nullptr; for (auto& x : d_->fast) { if (x.used && x.key == key) { f = &x; break; } if (!x.used && !f) f = &x; } if (!f) return; if (!f->used || f->key != key) f->m = 0; f->key = key; f->used = f->fresh = true; f->pos = pos; f->vel = vel; f->len = len; }
void Audio::music(Track t, float fade) { if (!d_ || d_->track == (int)t || (int)t < 0 || (int)t >= TRACKS) return; fade = fade >= 0 ? minv(fade, 30.f) : 3.f; int o = d_->track; d_->prev = t != Track::Triumph ? 0 : o < (int)Track::Triumph ? o : d_->prev; d_->mt = 0; d_->track = (int)t; d_->push(msg(Msg::Mus, MMusic{(int)t, fade})); }
void Audio::intensity(float k) { if (d_) d_->push(msg(Msg::Mood, k)); }
void Audio::pause(bool on) { if (!d_ || d_->paused == on) return; d_->paused = on; d_->push(msg(Msg::Pause, on)); }
void Audio::stopWorld() { if (!d_) return; d_->trk.clear(); for (auto& l : d_->loops) l.used = l.was = false; for (auto& f : d_->fast) f.used = false; d_->autos.clear(); d_->sonaban.clear(); d_->push(msg(Msg::Stop, 0)); }
void Audio::update(float dt) {
    if (!d_) return; dt = dt > 0 ? minv(dt, .5f) : 0.f; Impl& D = *d_; const Listener& l = D.lis; MVol v{volMaster, volSfx, volMusic, volUi, volAmb}; if (memcmp(&v, &D.sent, sizeof v)) { D.sent = v; D.push(msg(Msg::Vol, v)); }
    D.mt += dt; if (D.prev && D.mt > 10 && D.mx.mdone) music((Track)D.prev, 1);                    // termino el triunfo: vuelve el tema que habia
    if (D.paused) { for (auto& x : D.loops) x.used = false; D.autos.clear(); return; } D.now += dt;
    vec3 fw = vec3(normalize(l.fwd)), rt = vec3(normalize(cross(l.fwd, l.up))); D.push(msg(Msg::Lis, MLis{l.pos, fw, vec3(normalize(l.up)), rt, vec3(l.vel), l.air, l.c, l.muffle, l.room, l.craft, {l.pared[0], l.pared[1]}, l.inside}));
    { // los mas fuertes; el que ya sonaba tiene preferencia para que no entren y salgan
        for (auto& q : D.autos) if (std::find(D.sonaban.begin(), D.sonaban.end(), q.p.key) != D.sonaban.end()) q.f *= 1.35f; const size_t N = minv(D.autos.size(), (size_t)Mixer::NA); std::partial_sort(D.autos.begin(), D.autos.begin() + (std::ptrdiff_t)N, D.autos.end(), [](const Impl::AIn& a, const Impl::AIn& b) { return a.f > b.f; }); D.autos.resize(N); D.sonaban.clear(); for (auto& q : D.autos) { D.push(msg(Msg::Aut, q.p)); D.sonaban.push_back(q.p.key); } D.autos.clear();
    }
    EngParam ep[EngTracker::GROUPS * 2]; EngEvent ev[8]; int ne = 0, n = D.trk.step(D.now, dt, l, ep, EngTracker::GROUPS * 2, ev, ne, 8); for (int i = 0; i < n; i++) D.push(msg(Msg::Eng, ep[i])); for (int i = 0; i < ne; i++) { dvec3 ve = distance(ev[i].pos, l.pos) < 200 ? l.vel : dvec3(); D.send(ev[i].fx, &ev[i].pos, &ve, ev[i].vol, ev[i].pitch, 0, 0); }
    float ka = l.air > 1e-6f ? minv(std::pow(l.air, .35f), 1.7f) : 0.f;
    for (auto& x : D.loops) if (!x.used) { if (x.was) { x.was = false; x.p.g = 0; D.push(msg(Msg::Lp, x.p)); } }      // dejo de llegar: que se apague
    else {
        x.used = false; x.was = true; const Loop& q = x.l; LoopParam& p = x.p; p = LoopParam(); p.key = q.key; p.kind = q.kind; p.level = q.level; p.pitch = q.pitch; float g = dbg(loopLevel(q.kind)) * maxv(q.level, 0.f); if (!q.ui) { dvec3 rel = q.pos - l.pos; double d = length(rel); g *= 1 / (1 + (float)d / loopRef(q.kind)); if (l.inside && d > 3.5) { g *= .3f; p.lpf = 700; } else p.lpf = clampv(1000.f * std::pow(6.f / (.005f * maxv((float)d, 1.f)), .6667f), 80.f, 19000.f); if (d > l.craft || !l.inside) g *= ka; vec3 nd = vec3(normalize(rel)); p.pan = dot(nd, rt) * (float)(d / (d + 1)); p.width = clampv(loopRef(q.kind) / (float)(d + 1) * .5f, .1f, 1.f); p.send = .15f; } else p.send = .04f; g *= 1 - .6f * clampv(l.muffle, 0.f, 1.f); p.g = g; D.push(msg(Msg::Lp, p));
    }
    for (auto& f : D.fast) if (f.used) { if (!f.fresh) { f.used = false; continue; } f.fresh = false; dvec3 rel = f.pos - l.pos; double d = length(rel); float m = (float)(-dot(f.vel - l.vel, rel / maxv(d, 1.)) / maxv(l.c, 50.f)); if (f.m > 1 && m <= 1 && l.air > .02f && d > 30) { float k = clampv(std::pow(f.len / 35.f, .75f), .05f, 2.2f) * clampv(std::pow(4000.f / (float)maxv(d, 200.), .75f), .02f, 3.f); D.send((int)Snd::SonicBoom, &f.pos, &l.vel, k, clampv(std::pow(35.f / f.len, .5f), .6f, 3.f), 0, d / maxv(l.c, 50.f)); } f.m = m; }
}
bool Audio::ready() const { return d_ && d_->bank.progress() >= 1; }
float Audio::progress() const { return d_ ? d_->bank.progress() : 1; }
Audio::Stats Audio::stats() const { Stats s; if (!d_) return s; const Mixer& m = d_->mx; s.cpu = m.cpu; s.cpuMax = m.cpuMax; s.peak = todb(m.peak); s.rms = 10 * std::log10(m.rms + 1e-10f); s.voices = m.nv; s.engines = m.ne; s.loops = m.nl; s.notes = m.nn; s.dropped = m.drop; return s; }

const char* Audio::name(Snd s) {
    static const char* N[] = {"UiHover", "UiClick", "UiBack", "UiError", "UiOpen", "UiTab", "PartPick", "PartSnap", "PartDrop", "PartDelete", "PartRotate", "Paint", "Save", "Achievement", "Cash", "StageClick", "Pyro", "Pneumatic", "Latch", "ValveOpen", "Igniter", "Umbilical", "ClampRelease", "WaterSplash", "WaterBurst", "ExplosionSmall", "Explosion", "ExplosionBig", "MetalBreak", "MetalCrush", "WoodCrack", "PlasticPop", "Clank", "ChuteDeploy", "ChuteOpen", "ChuteTear", "GroundHit", "LegDeploy", "Servo", "DockContact", "DockLatch", "Beep", "BeepHigh", "Alarm", "RadioIn", "RadioOut", "SonicBoom", "DoorOpen", "DoorClose", "PumpBike", "FootGrass", "FootConcrete", "FootMetal", "FootRegolith", "Jump", "Breath", "CarDoorOpen", "CarDoorClose", "BlinkOn", "BlinkOff", "HandBrake", "GearClunk", "CrashLight", "CrashHeavy", "GlassBreak", "TyreThump", "SuspHit", "WingFlap", "ThunderNear", "ThunderFar"};
    static_assert(sizeof N / sizeof *N == (size_t)Snd::COUNT); return (int)s >= 0 && s < Snd::COUNT ? N[(int)s] : "?";
}
const char* Audio::name(Track t) { static const char* N[] = {"None", "Menu", "Neighborhood", "Workshop", "Industry", "Launch", "Ascent", "Orbit", "Moon", "Mars", "Venus", "Mercury", "Triumph", "Failure"}; static_assert(sizeof N / sizeof *N == TRACKS); return (int)t >= 0 && (int)t < TRACKS ? N[(int)t] : "?"; }
const char* Audio::loopName(int k) { static const char* N[] = {"viento", "reentrada", "ruedas", "bombas", "ventilacion", "fuego", "grillos", "pajaros", "mar", "viento_marte", "viento_venus", "estacion", "taller", "lluvia", "brisa", "centro_espacial", "paracaidas", "diluvio", "traje", "grua", "ciudad", "gente", "raspa", "techo", "perdida", "chorro", "rompiente"}; static_assert(sizeof N / sizeof *N == LOOP_COUNT); return k >= 0 && k < LOOP_COUNT ? N[k] : "?"; }
const char* Audio::engineName(int k) { static const char* N[] = {"liquido", "solido", "agua", "gas_frio", "hidrogeno", "ionico", "modelismo"}; static_assert(sizeof N / sizeof *N == EK_COUNT); return k >= 0 && k < EK_COUNT ? N[k] : "?"; }

} // namespace ig

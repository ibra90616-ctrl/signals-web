// Ignis — efectos de vuelo: llamas, estelas, nube del despegue, polvo, agua, explosiones, restos, separaciones, reentrada, chorros chicos, venteos, sacudida y luces.
// Todo se guarda en el marco fijo del cuerpo. Las particulas y las estelas tienen formula cerrada en funcion de la edad: no se integra nada cuadro a cuadro (salvo los
// pedazos que rebotan), asi que un paso grande no las desestabiliza y nada puede crecer sin limite.
#include "game/fx.h"
#include "sim/aero.h"

namespace ig {
namespace {

const dvec3 Z0(0, 0, 1);
struct Rnd { u32 h = 2463534242u; float u() { h ^= h << 13; h ^= h >> 17; h ^= h << 5; return (float)(h >> 8) * (1.f / 16777216.f); } float s() { return u() * 2 - 1; } float r(float a, float b) { return a + (b - a) * u(); } vec3 ball() { for (int i = 0; i < 8; i++) { vec3 v(s(), s(), s()); if (length2(v) <= 1) return v; } return {0, 0, 0}; } vec3 dir() { float z = s(), a = u() * (float)TAU, q = std::sqrt(maxv(0.f, 1 - z * z)); return {q * std::cos(a), q * std::sin(a), z}; } };
float sat(float x) { return clampv(x, 0.f, 1.f); }
float ss(float a, float b, float x) { return smoothstep(a, b, x); }
vec3 mix3(const vec3& a, const vec3& b, float k) { return a + (b - a) * k; }
float luma(const vec3& c) { return c.x * .2126f + c.y * .7152f + c.z * .0722f; }
bool finite3(const dvec3& v) { return std::isfinite(v.x) && std::isfinite(v.y) && std::isfinite(v.z); }

// ---------- Aspecto de cada chorro ----------
// Las clases 0..9 son los propelentes liquidos (Prop); despues, solidos, hibridos y agua.
enum Cls : int { C_SOLID = PROP_COUNT, C_SMALL, C_BLACK, C_HYBRID, C_WATER, C_COUNT };
struct Look { vec3 c1, c2; float br, op, di, len, ex, sp, soot, scat, vac; float kap; vec3 smoke; float tev, steam, lux, spr; };  // br: brillo; op: opacidad; di: diamantes; len: largo en radios; ex: caida; vac: brillo que queda en el vacio; kap: m2 de humo por kg de gas; tev: s que tarda en evaporarse (0 = nunca); steam: agua del escape, para la condensacion; lux: luz que da; spr: cuanto se abre
const Look LOOK[C_COUNT] = {
    /* rp1  */ {{1.f, .84f, .55f}, {1.f, .42f, .12f}, 170, .10f, .5f, 52, 1.4f, 60, .75f, 0, .10f, 1.7f, {.46f, .42f, .38f}, 0, .28f, 1.f, .070f},
    /* ch4  */ {{.84f, .78f, 1.f}, {.70f, .44f, .96f}, 26, .015f, 1.5f, 44, 1.3f, 70, .05f, 0, .12f, .06f, {.75f, .75f, .76f}, 0, .45f, .42f, .060f},
    /* lh2  */ {{.86f, .90f, 1.f}, {.42f, .52f, 1.f}, 6.5f, .006f, 2.2f, 34, 1.2f, 80, 0, 0, .25f, 0, {.9f, .9f, .92f}, 0, 1.f, .10f, .045f},
    /* etoh */ {{1.f, .78f, .50f}, {1.f, .46f, .20f}, 95, .05f, 1.1f, 46, 1.35f, 60, .15f, 0, .12f, .12f, {.66f, .64f, .62f}, 0, .5f, .6f, .060f},
    /* mmh  */ {{1.f, .84f, .72f}, {1.f, .50f, .34f}, 9, .012f, 1.2f, 38, 1.2f, 60, 0, .02f, .30f, .10f, {.72f, .42f, .22f}, 0, .25f, .12f, .045f},
    /* h2o2 */ {{.96f, .98f, 1.f}, {.86f, .90f, .95f}, .25f, .02f, .5f, 40, 1.1f, 50, 0, .55f, .3f, 5.f, {.93f, .94f, .95f}, 3.2f, .6f, 0, .06f},
    /* n2h4 */ {{.92f, .95f, 1.f}, {.75f, .82f, 1.f}, 1.2f, .01f, .5f, 34, 1.1f, 50, 0, .07f, .5f, .3f, {.9f, .9f, .92f}, 2.f, .2f, 0, .05f},
    /* n2   */ {{.95f, .97f, 1.f}, {.90f, .94f, 1.f}, 0, .01f, 0, 30, 1.1f, 40, 0, .30f, .6f, .8f, {.95f, .96f, .98f}, 1.1f, 0, 0, .06f},
    /* xe   */ {{.62f, .80f, 1.f}, {.22f, .42f, 1.f}, 9, 0, 0, 40, 1.4f, 0, 0, 0, 1, 0, {1, 1, 1}, 0, 0, .15f, 0},
    /* lh2 nuclear */ {{1.f, .84f, .92f}, {.72f, .62f, 1.f}, 3.2f, .003f, .8f, 40, 1.2f, 80, 0, 0, .8f, 0, {.9f, .9f, .92f}, 0, .1f, .08f, .05f},
    /* solido grande   */ {{1.f, .86f, .62f}, {1.f, .56f, .24f}, 520, .75f, 0, 46, 1.4f, 60, 0, 0, .30f, 330, {.86f, .84f, .82f}, 0, .15f, 1.5f, .045f},
    /* compuesto chico */ {{1.f, .88f, .68f}, {1.f, .54f, .22f}, 420, .55f, .25f, 40, 1.5f, 40, 0, 0, .35f, 330, {.88f, .87f, .86f}, 0, .1f, 1.2f, .045f},
    /* polvora negra   */ {{1.f, .80f, .46f}, {1.f, .46f, .14f}, 120, .30f, 0, 17, 1.6f, 30, .2f, 0, .4f, 1300, {.90f, .90f, .915f}, 0, .1f, .5f, .05f},
    /* hibrido         */ {{1.f, .80f, .50f}, {1.f, .48f, .18f}, 120, .08f, 1.f, 42, 1.4f, 50, .3f, 0, .15f, 12, {.80f, .79f, .78f}, 0, .3f, .8f, .060f},
    /* agua            */ {{.95f, .97f, 1.f}, {.95f, .97f, 1.f}, 0, 0, 0, 30, 1, 30, 0, 0, 1, 22, {.93f, .95f, .97f}, .38f, 0, 0, .05f},
};

// ---------- Particula suelta ----------
enum : u8 { F_GROUND = 1, F_BAL = 2, F_AXIS = 4, F_DIE = 8 };   // no baja del piso; balistica (vi = gravedad); alargada segun su velocidad; muere al tocar el piso
struct Puff {
    dvec3 p; vec3 v0, vi; float Td = 1; double t = 0; float life = 1, r0 = 1, r1 = 0, Tg = 1, r2 = 0; vec3 c{1, 1, 1}; float a = 1, in = .05f, pw = 1; vec3 e; float Te = .3f, rot = 0, spin = 0, gz = -1e9f, str = 0, heat = 0, Th = 1, seed = 0, soft = 0; u8 ty = 0, fl = 0;
};
// ---------- Estela ----------
struct Tn { dvec3 p; vec3 d, w, co; double t = 0, s = 0; float V = 0, m = 0, A = 1, u0 = 1, hg = 1e9f, k = 1, cond = 0; };   // boca, sentido del gas, viento, corrimiento hacia el centro del grupo; nacimiento y recorrido; velocidad, gasto de humo (m2/s), empuje del chorro, velocidad inicial, distancia al piso, expansion por falta de aire, condensacion
struct Trail { u64 key = 0; int cls = 0; float re = .1f, R0 = .1f, sep = 0; int sib = 0, sn = 1; std::vector<Tn> n; bool live = false; double end = 0; u32 seed = 0; };
// ---------- Chorro prendido en este cuadro ----------
struct Jet { dvec3 p; vec3 d; float re = .1f, lv = 1, pe = 6e4f, F = 0, m = 0, on = 1, wet = 0; int cls = 0, cl = -1, uid = 0; u32 vid = 0; };
struct Group { u32 vid = 0; int cls = 0, uid = 0, n = 0; dvec3 p; vec3 d; float R = 0, re = 0, F = 0, m = 0, lv = 0, pe = 0, on = 1e9f, wet = 0, pa = 0, rho = 0, V = 0, hg = 1e9f, sep = 0; vec3 w, co; int sib = 0, sn = 1; dvec3 vg; bool pad = false; };
struct Eng { float lv = 0, on = 0, off = 1e9f; bool lit = false; u64 seen = 0; float acc = 0; dvec3 lp; bool lpOk = false; };

} // namespace

struct Fx::Impl {
    Fx& F; Fx::Pad& pad; explicit Impl(Fx& f) : F(f), pad(f.pad) {}
    double t = 0; BodyId b = NO_BODY; dvec3 cam, camV, up, G0; bool camOk = false; u64 fr = 0; Rnd rn; dmat3 E; double R = 6.371e6, g = 9.8; vec3 windK[14]; static constexpr double WZ[14] = {0, 3, 12, 45, 150, 500, 1500, 3500, 7000, 11000, 15000, 22000, 35000, 55000};
    std::vector<Puff> P; std::vector<Trail> T; std::vector<Jet> J; std::vector<Group> GR; std::unordered_map<u64, Eng> eng; std::vector<NozzleW> nz; std::vector<LightDef> li; float stK = 1; int stations = 0, drawn = 0;
    struct Cell { float h; }; std::vector<float> hm; dvec3 hO; dmat3 hB; double hC = 0; static constexpr int HN = 65; int hq = 0;

    size_t cap() const { return (size_t)(6000 * clampv(F.quality, .3f, 1.5f)); }
    // ---------- Ambiente ----------
    vec3 wind(double alt) const { int i = 0; while (i < 12 && alt > WZ[i + 1]) i++; float k = sat((float)((alt - WZ[i]) / (WZ[i + 1] - WZ[i]))); return mix3(windK[i], windK[i + 1], k); }
    // Altura del suelo (m sobre el radio medio) cerca de la escena: grilla que se llena a medida que se pregunta.
    void reliefAt(const dvec3& p, double cell) { dvec3 d = normalize(p); if (hC > 0 && std::fabs(hC - cell) < .3 * cell && length(p - hO) < hC * HN * .22) return; hC = cell; hB = enuBasis(d); hO = d * R; hm.assign((size_t)HN * HN, NAN); }
    double ground(const dvec3& p) {
        if (!(hC > 0)) return 0; dvec3 q = p - hO; double x = dot(q, hB.c[0]) / hC + (HN - 1) * .5, y = dot(q, hB.c[1]) / hC + (HN - 1) * .5; x = clampv(x, 0., HN - 1.001); y = clampv(y, 0., HN - 1.001); int i = (int)x, j = (int)y; double u = x - i, v = y - j;
        auto at = [&](int a, int c) { float& h = hm[(size_t)c * HN + a]; if (std::isnan(h)) { if (hq > 90) { float o = hm[(size_t)(HN / 2) * HN + HN / 2]; return std::isnan(o) ? 0. : (double)o; } hq++; dvec3 d = normalize(hO + hB.c[0] * ((a - (HN - 1) * .5) * hC) + hB.c[1] * ((c - (HN - 1) * .5) * hC)); h = (float)Terrain::get().surfaceAlt(b, d); } return (double)h; };
        return mixd(mixd(at(i, j), at(i + 1, j), u), mixd(at(i, j + 1), at(i + 1, j + 1), u), v);
    }
    double agl(const dvec3& p) { return length(p) - R - ground(p); }
    double altOf(const dvec3& p) const { return length(p) - R; }

    // ---------- Particulas ----------
    void put(Renderer& Rr, const ParticleDef& z) { Rr.add(z); drawn++; }
    bool room(float w = 1) const { return P.size() < (size_t)(cap() * w); }
    void add(Puff q) { if (P.size() >= cap() || !finite3(q.p) || !(q.life > 0) || !(q.r0 >= 0)) return; q.seed = rn.u() * .989f; if (q.rot == 0) q.rot = rn.u() * (float)TAU; P.push_back(q); }
    // Lugar y velocidad a la edad 'a'. Con aire: arrastre lineal hacia vi (viento mas caida o empuje termico). Sin aire: tiro parabolico.
    static vec3 shift(const Puff& q, float a) { if (q.fl & F_BAL) return q.v0 * a + q.vi * (.5f * a * a); float k = q.Td * (1 - std::exp(-a / q.Td)); return q.vi * a + (q.v0 - q.vi) * k; }
    static vec3 vel(const Puff& q, float a) { if (q.fl & F_BAL) return q.v0 + q.vi * a; return q.vi + (q.v0 - q.vi) * std::exp(-a / q.Td); }

    // ---------- Estelas ----------
    static float reach(float A, float u0, float V, float a, float& sp) { // cuanto se aleja del cohete el gas respecto del aire quieto, y a que velocidad va todavia: chorro turbulento que se frena (x ~ raiz de t)
        float t0 = A / (4 * u0 * u0), q = std::sqrt(A * (a + t0)), g = q - std::sqrt(A * t0), d = 1 + V * g / (2 * A) * 1.6f; sp = .5f * A / q / (d * d); return g / d; }
    static float radius(const Trail& T, const Tn& n, float x, float a) { float q = minv(x, 300 * T.R0) / (22 * T.R0); return (T.R0 * (1 + 2.9f * std::pow(q, .42f)) + .28f * std::sqrt(std::sqrt(std::sqrt(n.A * .2f) + .02f)) * std::pow(a, .55f) * std::sqrt(std::sqrt(n.A * .2f) + .05f) * .28f) * n.k; }
    void trails(double dt); void feed(const Group& g, double dt); void drawTrails(Renderer& R, const FrameDesc& f, double pxK);
    // ---------- Contra el piso ----------
    struct Wash { u32 vid = 0; double F = 0, st = 0, sol = 0, re2 = 0, w = 0; dvec3 p, vg; vec3 d, smoke, glow; float hg = 1e9f, lux = 0, on = 1e9f, V = 0; }; std::vector<Wash> WS; dvec3 gcP; vec3 gcC; bool gcOk = false, gcW = false; std::unordered_map<u32, double> scorch; float ga = 0;
    void wash(double dt); void padCloud(const Wash& s, double dt); void groundJet(const Wash& s, double dt, double rho, double pa); int cnt(double n) { return n <= 0 ? 0 : (int)minv(n + rn.u(), 600.); }
    vec3 soil(const dvec3& p, bool& wet) { if (!gcOk || length(p - gcP) > 40) { gcOk = Renderer::get().terrain.body() == b; gcP = p; dvec3 d = normalize(p); auto& TV = Renderer::get().terrain; vec3 c = TV.body() == b ? TV.averageColor(d) : vec3(.2f); if (!(c.x + c.y + c.z > .01f)) c = vec3(.12f); Ground G = Terrain::get().ground(b, d); gcW = G.water; gcC = c; } wet = gcW; return gcC; }
    // ---------- Cada cuadro ----------
    void jets(const World& w, const dquat& rot, double dt); void groups(const World& w, const dquat& rot, double dt); void water(const World& w, const Vessel& v, const dquat& rot, const NozzleW& n, Eng& e, double dt, const dvec3& vg);
    void drawJets(Renderer& R, const FrameDesc& f, double pxK); void drawPuffs(Renderer& R, const FrameDesc& f, double pxK); void lights(Renderer& R, const FrameDesc& f);
};

Fx& Fx::get() { static Fx f; return f; }
void Fx::init() { if (!i_) i_ = std::make_unique<Impl>(*this); reset(); }
int Fx::count() const { return i_ ? i_->drawn : 0; }
void Fx::clear() { shake = 0; if (!i_) return; double t = i_->t; Rnd r = i_->rn; i_ = std::make_unique<Impl>(*this); i_->t = t; i_->rn = r; }
void Fx::reset() { pad = Pad(); clear(); }
void Fx::events(const World& w, const std::vector<SimEvent>& ev) { if (!i_) init(); (void)w; (void)ev; }

void Fx::update(const World& w, BodyId body_, const dquat& bodyRot, const dvec3& cam, double dt) {
    if (!i_) init(); if (i_->b != body_) { clear(); i_->b = body_; } Impl& I = *i_; dt = std::isfinite(dt) ? clampv(dt, 0., 1e5) : 0; I.fr++; I.t += dt; I.hq = 0; const Body& B = body(body_); I.R = B.radius; I.g = B.g0(); if (I.camOk && dt > 1e-6) { dvec3 v = (cam - I.cam) / dt; I.camV = length(v) < 2e4 ? v : dvec3(0); } I.cam = cam; I.camOk = true; I.up = normalize(cam); I.E = enuBasis(I.up);
    { double h0 = Terrain::get().ready(body_) ? 0 : 0; (void)h0; for (int k = 0; k < 14; k++) { dvec3 q = windAt(body_, Impl::WZ[k], w.t, w.wx.wind, w.wx.dir); I.windK[k] = vec3(I.E * q); } }
    I.jets(w, bodyRot, dt); I.groups(w, bodyRot, dt); I.trails(dt);
    for (size_t i = 0; i < I.P.size();) { auto& q = I.P[i]; if (I.t - q.t > q.life) { q = I.P.back(); I.P.pop_back(); } else i++; }
}

// ---------- Que chorros estan prendidos ----------
void Fx::Impl::jets(const World& w, const dquat& rot, double dt) {
    J.clear(); dquat inv = rot.conj(); dvec3 om = bodyOmega(b, w.t);
    for (auto& vp : w.vessels) {
        if (!vp || vp->body != b) continue; const Vessel& v = *vp; dvec3 o = inv * v.origin(); if (length(o - cam) > 4e5) continue; bool any = false; for (auto& p : v.parts) if (p.thrust > 0 || p.es == ES::Run || p.es == ES::Start || p.es == ES::Stop) { any = true; break; } if (v.ws.on) any = true;
        if (!any) for (auto& p : v.parts) { auto it = eng.find(((u64)v.id << 32) | (u32)p.uid); if (it != eng.end() && it->second.lv > .004f) { any = true; break; } } if (!any) continue;
        nz.clear(); CraftView::get().nozzles(w, v, rot, nz); dvec3 vg = inv * (v.v - cross(om, v.r)); double pa = airAt(b, altOf(o)).p; int last = -1; Eng* e = nullptr;
        for (size_t i = 0; i < nz.size(); i++) {
            auto& n = nz[i]; const VPart& p = v.parts[(size_t)n.part]; bool first = n.part != last; if (first) { last = n.part; e = &eng[((u64)v.id << 32) | (u32)p.uid]; } int k = 0; for (size_t j = i; j < nz.size() && nz[j].part == n.part; j++) k++; if (!first) k = 0;
            if (p.is(PT::WaterNozzle)) { if (first) { e->seen = fr; if (v.ws.on && v.ws.nozzle == n.part) { water(w, v, rot, n, *e, dt, vg); Jet j; j.p = n.p; j.d = vec3(n.d); j.re = (float)n.re; j.vid = v.id; j.uid = p.uid; j.cls = C_WATER; double dP = maxv(v.ws.P - pa, 0.), Ae = PI * n.re * n.re; j.wet = v.ws.mw > 1e-5; j.F = (float)(Ae * dP * (j.wet ? 2 : 1.3)); j.m = j.wet ? 0 : (float)(Ae * v.ws.P * .0024); j.lv = (float)sat((float)(dP / 2.5e5)); j.pe = (float)pa; if (dP > 500) J.push_back(j); } else e->lpOk = false; } continue; }
            Jet j; j.p = n.p; j.d = vec3(n.d); j.re = (float)n.re; j.vid = v.id; j.uid = p.uid; bool eng1 = p.is(PT::Engine); double Fm = eng1 ? p.e.F : p.s.Fmax > 0 ? p.s.Fmax : 1.1 * p.s.It / maxv(p.s.tb, .05); float want = (float)(Fm > 0 ? clampv(p.thrust / Fm, 0., 1.3) : 0.); if (eng1) want = p.thrust > 0 ? (float)clampv(p.thr, .02, 1.2) : 0;
            if (first) { bool lit = p.thrust > 0; if (lit && !e->lit) { e->on = 0; } if (!lit && e->lit) e->off = 0; e->lit = lit; e->on += (float)dt; e->off += (float)dt; float tau = want > e->lv ? .05f : .16f; e->lv += (want - e->lv) * (dt > 0 ? 1 - std::exp(-(float)dt / tau) : 0); if (e->lv < .003f && !lit) e->lv = 0; e->seen = fr; }
            if (e->lv <= .003f) continue; int nn = 1; for (size_t q = i; q < nz.size() && nz[q].part == n.part; q++) nn = maxv(nn, (int)(q - i + 1)); for (size_t q = i; q-- > 0 && nz[q].part == n.part;) nn++; // cuantas bocas tiene la pieza
            j.lv = e->lv; j.on = e->on; j.F = (float)Fm * e->lv / nn; j.m = (float)maxv(p.mdot, p.thrust > 0 ? p.thrust / 2500. : 0.) / nn; if (!e->lit) j.m = 0;
            if (eng1) { j.cls = clampv(p.e.prop, 0, (int)PROP_COUNT - 1); j.pe = (float)maxv(p.e.pe(), 200.); if (p.e.spike && pa > 0) j.pe = (float)clampv((double)j.pe, pa * .8, pa * 3); }
            else if (p.is(PT::Hybrid)) { j.cls = C_HYBRID; j.pe = 9e4f; } else if (p.is(PT::SolidS)) { j.cls = p.s.curve == 0 ? C_BLACK : C_SMALL; j.pe = 1.1e5f; } else { j.cls = p.D < .22 ? C_SMALL : C_SOLID; j.pe = p.s.vac ? 6e3f : 70e3f; }
            if (!(j.re > 0) || !std::isfinite(j.re) || !finite3(j.p)) continue; J.push_back(j);
        }
    }
    for (auto it = eng.begin(); it != eng.end();) it = it->second.seen + 240 < fr ? eng.erase(it) : std::next(it);
}

// Junta los chorros vecinos y paralelos del mismo tipo: de cada grupo sale una estela, una luz y un golpe contra el piso.
void Fx::Impl::groups(const World& w, const dquat& rot, double dt) {
    GR.clear(); dquat inv = rot.conj(); dvec3 om = bodyOmega(b, w.t);
    for (auto& j : J) { int k = -1; for (size_t i = 0; i < GR.size(); i++) { auto& g = GR[i]; if (g.vid != j.vid || g.cls != j.cls || dot(g.d, j.d) < .96f) continue; vec3 q(j.p - g.p); q = q - g.d * dot(q, g.d); float lim = j.cls >= C_SOLID ? (g.R + j.re) * 1.15f : maxv(3.4f * (g.R + j.re), 1.f * j.re); if (length(q) < lim) { k = (int)i; break; } }
        if (k < 0) { Group g; g.vid = j.vid; g.cls = j.cls; g.uid = j.uid; g.p = j.p; g.d = j.d; g.R = j.re; GR.push_back(g); k = (int)GR.size() - 1; } auto& g = GR[(size_t)k]; j.cl = k; float n = (float)g.n; vec3 q(j.p - g.p); vec3 l = q - g.d * dot(q, g.d); g.p = g.p + dvec3(q * (1 / (n + 1))); g.R = maxv(g.R + length(l) * n / (n + 1) * .5f, length(l) * n / (n + 1) + j.re); g.d = normalize(g.d * n + j.d); g.re += j.re * j.re; g.F += j.F; g.m += j.m; g.lv += j.lv; g.pe += j.pe; g.on = minv(g.on, j.on); g.wet = maxv(g.wet, j.wet); g.uid = minv(g.uid, j.uid); g.n++; }
    for (auto& g : GR) { g.re = std::sqrt(g.re); g.lv /= g.n; g.pe /= g.n; float R0 = 0; for (auto& j : J) if (j.cl == (int)(&g - GR.data())) { vec3 q(j.p - g.p); q = q - g.d * dot(q, g.d); R0 = maxv(R0, length(q) + j.re); } g.R = R0; }
    double cell = 2; for (auto& g : GR) { double a = length(g.p - cam); if (a < 5e4) cell = maxv(cell, clampv(std::pow((double)g.F, .33) * .055, 1., 14.)); } dvec3 near = cam; double bd = 1e18; for (auto& g : GR) { double d = length(g.p - cam); if (d < bd) bd = d, near = g.p; } if (bd < 5e4 || altOf(cam) < 5e4) reliefAt(bd < 5e4 ? near : cam, cell);
    for (size_t i = 0; i < GR.size(); i++) {
        auto& g = GR[i]; const Vessel* v = nullptr; for (auto& x : w.vessels) if (x && x->id == g.vid) { v = x.get(); break; } if (!v) continue; g.vg = inv * (v->v - cross(om, v->r)); double alt = altOf(g.p); AirState A = airAt(b, alt); g.pa = (float)A.p; g.rho = (float)A.rho; double h = agl(g.p); g.w = wind(minv(alt, maxv(h, 0.))); vec3 va = vec3(g.vg) - g.w; g.V = maxv(0.f, -dot(va, g.d)); dvec3 u = normalize(g.p); double dn = -dot(dvec3(g.d), u); g.hg = dn > .15 ? (float)(maxv(h, 0.) / dn) : 1e9f;
        int n = 0; dvec3 c; for (auto& o : GR) if (o.vid == g.vid && o.cls == g.cls && o.cls >= C_SOLID && dot(o.d, g.d) > .97f && std::fabs(o.R - g.R) < .3f * g.R) { if (&o < &g) g.sib++; c = c + (o.p - g.p); n++; } g.sn = maxv(n, 1); if (n > 1) { vec3 q(c / n); g.co = q - g.d * dot(q, g.d); g.sep = length(g.co); }
        feed(g, dt);
    }
    wash(dt);
    // Las que ya no reciben gas quedan flotando.
    for (auto& T_ : T) { bool ok = false; for (auto& g : GR) if ((((u64)g.vid << 32) | ((u64)(g.cls & 31) << 27) | (u64)(g.uid & 0x7ffffff)) == T_.key && g.m > 0) ok = true; if (T_.live && !ok) { T_.live = false; T_.end = t; } }
}

// ---------- Nube del despegue y polvo ----------
void Fx::Impl::wash(double dt) {
    WS.clear(); if (dt <= 0) return; for (auto& g : GR) { if (g.cls == P_XE || g.F < .5f || (g.cls == C_WATER && !g.wet)) continue; const Look& L = LOOK[g.cls]; Wash* s = nullptr; for (auto& x : WS) if (x.vid == g.vid) s = &x; if (!s) { WS.push_back({}); s = &WS.back(); s->vid = g.vid; s->vg = g.vg; } double n = s->w + g.F, k = g.F / n, st = minv(1., .12 + .14 * std::sqrt((double)L.kap)); s->p = s->p + (g.p - s->p) * k; s->d = normalize(s->d * (float)(1 - k) + g.d * (float)k); s->smoke = mix3(s->smoke, L.smoke, (float)k); s->glow = mix3(s->glow, mix3(L.c1, L.c2, .7f), (float)k); s->F += g.F; s->st += (st - s->st) * k; s->sol += ((g.cls >= C_SOLID && g.cls <= C_BLACK ? 1. : 0.) - s->sol) * k; s->lux += (L.lux - s->lux) * (float)k; s->re2 += sqr(g.re); s->hg = minv(s->hg, g.hg); s->on = minv(s->on, g.on); s->V = maxv(s->V, g.V); s->w = n; }
    if (pad.on && pad.deluge > .02) { bool hay = false; for (auto& s : WS) if (length(s.p - pad.stand) < 400 * pad.size) hay = true; if (!hay) { // el diluvio se abre antes del encendido: agua pulverizada sobre la cubierta y en la boca de la trinchera
        double z = pad.size; dvec3 u = normalize(pad.up), l = cross(u, pad.dir); float q = clampv(F.quality, .3f, 1.5f); for (int i = cnt(46 * pad.deluge * q * dt); i-- > 0;) { double a = rn.u() * TAU; dvec3 e = pad.dir * std::cos(a) + l * std::sin(a); Puff k; bool foso = rn.u() < .4f; k.p = foso ? pad.pit + (pad.dir * rn.r(-4, 5) + l * (rn.s() * 5) + u * rn.r(.5f, 3)) * z : pad.stand + (e * rn.r(3, 8) - u * 4.4) * z; k.v0 = vec3(foso ? pad.dir * rn.r(4, 11) + u * rn.r(.5f, 2) : e * rn.r(2, 6) + u * rn.r(1, 4)); k.vi = wind(4) * .5f + vec3(u) * -.3f; k.Td = rn.r(.7f, 1.6f); k.t = t - rn.u() * dt; k.life = rn.r(2.5f, 6); k.r0 = (float)z * rn.r(.6f, 1.3f); k.r1 = (float)z * rn.r(1.4f, 3.2f); k.Tg = 1.4f; k.c = {.93f, .94f, .95f}; k.a = .34f * (float)pad.deluge; k.soft = .75f; k.in = .5f; k.pw = 1.2f; k.spin = rn.s() * .3f; add(k); } } }
    for (auto& s : WS) { double alt = altOf(s.p); AirState A = airAt(b, alt); if (pad.on) { dvec3 q = s.p - pad.stand; double h = dot(q, pad.up), r = length(q - pad.up * h); if (r < 26 * pad.size + .3 * maxv(h, 0.) && h > -15 * pad.size) { padCloud(s, dt); continue; } } if (s.hg < 1e8f) groundJet(s, dt, A.rho, A.p); }
}
// La nube que sale por la trinchera y la que salta sobre la cubierta. Medidas para un lanzador mediano (13 MN); k las escala con el empuje.
void Fx::Impl::padCloud(const Wash& s, double dt) {
    const double k = clampv(std::pow(s.F / 1.3e7, .36), .07, 1.75), kt = std::sqrt(k), z = pad.size, h = maxv(dot(s.p - pad.stand, pad.up), 0.), H = 62 * k; dvec3 u = normalize(pad.up), D = normalize(pad.dir - u * dot(pad.dir, u)), l = cross(u, D); float q = clampv(F.quality, .3f, 1.5f), dl = (float)clampv(pad.deluge, 0., 1.); vec3 W = wind(12), U(u), Dv(D), Lv(l);
    double It = 1 - smoothstep(.5 * H, 1.35 * H, h), Id = (.35 + .65 * smoothstep(4 * k, 24 * k, h)) * (1 - smoothstep(1.0 * H, 2.6 * H, h)); if (It + Id <= 0) return; float st = minv(1.f, (float)s.st + .62f * dl), big = 1 + .28f * dl; vec3 col = mix3(mix3(s.smoke, {.88f, .865f, .84f}, .5f), {.94f, .945f, .95f}, dl * (1 - .55f * (float)s.sol)); float rate = 170 * q * (.45f + .55f * minv(1.f, st * 1.2f)); double gz0 = ground(pad.pit + D * (20 * k)), gz1 = ground(pad.pit + D * (110 * k)), gd = ground(pad.stand + D * (12 * z)); bool cub = altOf(pad.stand) - gd > 2;
    auto pinta = [&](Puff& p, float w) { float g = rn.r(-.05f, .05f); p.c = {clampv(col.x + g, .1f, .97f), clampv(col.y + g, .1f, .97f), clampv(col.z + g, .1f, .97f)}; p.a = .97f * st * w; p.e = s.glow * (15 * s.lux / 1.5f); p.Te = (float)(.42 * kt); p.in = (float)(.10 * kt); p.pw = .9f; p.soft = .45f * (1 - st); p.spin = rn.s() * .35f; p.fl = F_GROUND; p.t = t - rn.u() * dt; };
    for (int i = cnt(rate * .6 * It * dt); i-- > 0;) { float bb = std::sqrt(rn.u()), an = rn.u() * (float)TAU, ca = std::cos(an) * bb, sa = std::sin(an) * bb, up_ = .62f + .60f * sa, qz = rn.r(.30f, .72f) * big, f = rn.r(.72f, 1.18f); Puff p; pinta(p, 1); p.p = pad.pit + (D * (rn.r(-5, 1)) + l * (ca * 4.6) + u * (1 + 2.4 * up_)) * z;
        p.v0 = Dv * (float)(62 * kt * f) + Lv * (float)(ca * 9.6 * kt) + U * (float)(up_ * 8.2 * kt); p.Td = (float)(2.4 * kt); p.vi = W * .75f + Dv * (float)(3.2 * kt) + Lv * (float)(ca * 1.1 * kt) + U * (float)((up_ * .55 + 3.4f * sqr(rn.u()) * (1 - .2f * dl)) * kt); p.life = (float)(rn.r(20, 44) * std::sqrt(kt)); p.r0 = (float)(3.6 * minv(k, 1.) * qz); p.r1 = (float)(19 * k * qz); p.Tg = (float)(2.5 * kt); p.r2 = (float)(.95 * kt * qz); p.gz = (float)minv(gz0, gz1); add(p); }
    for (int i = cnt(rate * .4 * Id * dt); i-- > 0;) { float bb = std::sqrt(rn.u()), an = rn.u() * (float)TAU, ca = std::cos(an) * bb, sa = std::sin(an) * bb, up_ = .45f + .50f * sa, a = rn.u() * (float)TAU, qz = rn.r(.32f, .74f) * big; dvec3 e = D * std::cos(a) + l * std::sin(a); vec3 E3(e); Puff p; pinta(p, .95f); p.p = pad.stand + e * (rn.r(3, 7) * k) - u * (cub ? 4.4 * z : .2) + u * (1.6 * k * up_);
        p.v0 = E3 * (float)((21 + ca * 4) * kt * rn.r(.7f, 1.2f)) + U * (float)(up_ * 5 * kt); p.Td = (float)(1.6 * kt); p.vi = W * .75f + E3 * (float)((1.5 + ca * .7) * kt) + U * (float)((up_ * .5 + rn.r(.8f, 2.3f)) * kt); p.life = (float)(rn.r(13, 30) * std::sqrt(kt)); p.r0 = (float)(2.6 * k * qz); p.r1 = (float)(6.4 * k * qz); p.Tg = (float)(1.6 * kt); p.r2 = (float)(.85 * kt * qz); p.gz = (float)(cub ? gd : ground(p.p)); add(p); }
}
// El chorro pega en el suelo y se abre en anillo pegado al piso. Con aire el polvo se frena y queda flotando; sin aire sale en abanico rasante, recto, y cae.
void Fx::Impl::groundJet(const Wash& s, double dt, double rho, double pa) {
    double re = std::sqrt(s.re2), T0 = clampv(.85 * std::pow(s.F / 1e3, .22), .22, 7.), hm = rho < 1e-4 ? 156 * re : 60 * re + .5 * std::sqrt(std::sqrt(s.F / rho) * T0); if (s.hg > hm || s.V > 180) return; dvec3 u = normalize(s.p), c = s.p + dvec3(s.d * s.hg); double gz = ground(c); c = normalize(c) * (R + gz); if (length(c - cam) > 3e4) return; bool wet = false; vec3 so = soil(c, wet); float I = (float)(1 - smoothstep(.35 * hm, hm, (double)s.hg)), q = clampv(F.quality, .3f, 1.5f), lum = luma(so); vec3 lat = s.d - vec3(u) * dot(s.d, vec3(u)); vec3 U(u), X = anyPerp(U), Y = cross(U, X), G = vec3(u) * (float)-g;
    if (rho < 1e-4) { // vacio: abanico de polvo en linea recta
        double v0 = clampv(26 * std::pow(s.F, .24), 30., 900.); vec3 col = vmin(mix3(so, vec3(lum), .3f) * (maxv(lum * 1.9f, .21f) / maxv(lum, .02f)), vec3(.8f)); float rate = 420 * q * I, sz = (float)clampv(std::pow(s.F / 4e4, .33), .12, 3.);
        for (int i = cnt(rate * dt); i-- > 0;) { float a = rn.u() * (float)TAU, el = rn.r(.003f, .026f), v = (float)v0 * rn.r(.25f, 1.f); vec3 e = X * std::cos(a) + Y * std::sin(a); Puff p; p.p = c + dvec3(e * (float)(re * rn.r(1.5f, 4.f) + .25 * s.hg)) + u * (.05 * sz); p.v0 = e * v + U * (v * el); p.vi = G; p.fl = F_BAL | F_AXIS | F_GROUND; p.gz = (float)gz; p.t = t - rn.u() * dt; p.life = rn.r(.35f, 1.05f); p.r0 = .16f * sz; p.r2 = v * rn.r(.018f, .055f); p.str = rn.r(.05f, .13f); p.c = col * rn.r(.85f, 1.15f); p.a = rn.r(.07f, .19f) * I; p.soft = 1; p.pw = 1.3f; p.in = .02f; add(p); }
        for (int i = cnt(24 * q * I * dt); i-- > 0;) { float a = rn.u() * (float)TAU, v = (float)v0 * rn.r(.03f, .16f); vec3 e = X * std::cos(a) + Y * std::sin(a); Puff p; p.p = c + dvec3(e * (float)(re * 2)); p.v0 = e * v + U * (v * rn.r(.15f, .7f)); p.vi = G; p.fl = F_BAL | F_DIE; p.gz = (float)gz; p.t = t; p.life = 9; p.r0 = rn.r(.008f, .035f) * sz; p.ty = 2; p.str = .01f; p.c = col; p.a = 1; p.pw = .1f; p.in = .01f; add(p); }
    } else { // con aire: chorro de pared, r ~ raiz(2kt)
        double K = .5 * std::sqrt(s.F / rho), T1 = T0 * (rho > 10 ? 2.2 : 1), S = std::sqrt(2 * K * T1), Td = T1 * .42; bool pin = std::pow(S, 1.) < 4; float smo = minv(1.f, (float)s.st * 1.15f), suelo = wet ? .55f : (pin ? .30f : .62f) * (b == EARTH ? .8f : 1.f); (void)pa; vec3 dust = wet ? vec3(.92f, .94f, .96f) : mix3(so * (.62f / maxv(lum, .08f)) * .72f, so, .35f), hum = s.smoke; dust = vmin(dust, vec3(.92f)); float rate = maxv(150.f, 190.f / (float)T1) * q * I; float rise = (float)clampv(.09 * std::sqrt(S), .02, 1.4), inc = length(lat);
        vec3 W = wind(maxv(S * .1, 1.)); for (int i = cnt(rate * dt); i-- > 0;) { float a = (ga = std::fmod(ga + 2.39996f, (float)TAU)) + rn.s() * .25f, f = pin ? .10f + .92f * std::pow(rn.u(), .85f) : rn.r(.35f, 1.12f), qz = rn.r(.55f, 1.1f), ele = rn.u() * rn.u(); vec3 e = normalize(X * std::cos(a) + Y * std::sin(a) + lat * (1.4f * inc)); bool hu = rn.u() < smo / (smo + suelo + .01f); Puff p; p.p = c + dvec3(e * (float)(re * rn.r(1.f, 3.f) + .10 * s.hg)) + u * (.02 * S); p.v0 = e * (float)(S / Td * f) + U * (float)(S / Td * .16 * ele); p.Td = (float)Td; p.vi = W * .8f + e * (float)(.045 * S / T1) + U * (rise * rn.r(.2f, 1.f) * (hu ? 1.6f : 1.f)); p.t = t - rn.u() * dt; p.life = (float)(rn.r(2.6f, 6.5f) * std::pow(S, .42)) * (b == VENUS ? 2.f : b == MARS ? 1.5f : 1.f); p.r0 = (float)(re * .9 + .020 * S) * qz; p.r1 = (float)((pin ? .20 : .145) * S) * qz * (.6f + .5f * f); p.str = (float)Td * .45f; p.Tg = (float)(T1 * .55); p.r2 = (float)(.012 * S) * qz; p.c = (hu ? hum : dust) * rn.r(.92f, 1.06f); p.a = (hu ? minv(.92f, smo) * (pin ? .55f : 1.f) : suelo) * I * rn.r(.7f, 1.f) * (pin ? 1.1f - .5f * f : 1.f); p.soft = hu ? (pin ? .4f : .2f * (1 - smo)) : .32f; p.pw = 1.15f; p.in = (float)(T1 * .05); p.e = s.glow * (9 * s.lux * maxv(0.f, 1 - s.hg / (float)(18 * re))); p.Te = (float)(.10 * T1); p.spin = rn.s() * .5f; p.fl = F_GROUND | F_AXIS; p.gz = (float)gz; add(p); }
        if (wet) for (int i = cnt(90 * q * I * dt); i-- > 0;) { float a = rn.u() * (float)TAU; vec3 e = X * std::cos(a) + Y * std::sin(a); Puff p; p.p = c + dvec3(e * (float)(re * 2)); p.v0 = e * (float)(S / Td * rn.r(.1f, .5f)) + U * (float)(S / Td * rn.r(.08f, .3f)); p.Td = 1.2f; p.vi = W * .4f + G * .9f; p.t = t; p.life = 4; p.r0 = (float)(rn.r(.004f, .012f) * std::pow(S, .4)); p.ty = 2; p.str = .02f; p.c = {.9f, .95f, 1.f}; p.a = .8f; p.pw = .2f; p.fl = F_DIE; p.gz = (float)gz; add(p); }
        else if (s.F > 40) for (int i = cnt((pin ? 14 : 30) * q * I * dt); i-- > 0;) { float a = rn.u() * (float)TAU; vec3 e = X * std::cos(a) + Y * std::sin(a); Puff p; p.p = c + dvec3(e * (float)(re * 2)); p.v0 = e * (float)(S / Td * rn.r(.05f, .35f)) + U * (float)(S / Td * rn.r(.05f, .22f)); p.Td = 2.5f; p.vi = G * 2.2f; p.t = t; p.life = 5; p.r0 = (float)(rn.r(.0015f, .006f) * std::pow(S, .55)); p.ty = 2; p.str = .012f; p.c = so * .7f; p.a = 1; p.pw = .1f; p.fl = F_DIE; p.gz = (float)gz; add(p); } // piedritas
    }
    double& sc = scorch[s.vid]; if (sc < 4 && s.hg < 16 * re && !wet) { double n = dt * 2.2; if (cnt(n)) { sc += 1; Puff p; p.p = c + dvec3(X * rn.s() + Y * rn.s()) * (re * .7); p.v0 = p.vi = vec3(0.f); p.t = t; p.life = 900; p.r0 = (float)(re * rn.r(3.f, 4.6f) + .12f * s.hg); p.ty = 4; p.c = rho < 1e-4 ? so * 1.15f : vec3(.018f, .016f, .015f); p.a = rho < 1e-4 ? .25f : .42f; p.in = .8f; p.pw = .4f; add(p); } }
}

// ---------- Estelas de humo ----------
void Fx::Impl::feed(const Group& g, double dt) {
    const Look& L = LOOK[g.cls]; double alt = altOf(g.p); if (g.m <= 0 || g.pa <= 0) return; AirState A = airAt(b, alt); float moist = b == EARTH ? .35f + .65f * (float)std::exp(-sqr((alt - 9500) / 2600)) : b == MARS ? .1f : 0, cond = L.steam * moist * ss(241.f, 224.f, (float)A.T) * ss(1500.f, 9000.f, g.pa) * 26; float kap = L.kap; if (L.tev > 0 && b != EARTH) kap *= .3f; if (kap + cond <= .02f) return;
    u64 key = ((u64)g.vid << 32) | ((u64)(g.cls & 31) << 27) | (u64)(g.uid & 0x7ffffff); Trail* tr = nullptr; for (auto& q : T) if (q.key == key && q.live) { tr = &q; break; } if (!tr) { if (T.size() >= 48) return; T.push_back({}); tr = &T.back(); tr->key = key; tr->cls = g.cls; tr->live = true; tr->seed = hash3((int)g.uid, (int)g.vid, (int)T.size()); }
    float ps = std::pow(maxv(101325.f / maxv(g.pa, 5.f), .02f), .26f); tr->re = g.re; tr->R0 = g.n > 1 ? maxv(g.R * .8f, g.re) : g.re; tr->sib = g.sib; tr->sn = g.sn; tr->sep = g.sep;
    Tn n; n.p = g.p; n.d = g.d; n.w = g.w; n.co = g.sib == 0 ? g.co : vec3(0.f); n.t = t; n.V = g.V; n.m = g.m * kap; n.A = 5 * std::sqrt(maxv(g.F, .1f) / maxv(g.rho, .004f)); n.u0 = clampv(200.f + 60.f * std::sqrt(n.A), 60.f, 900.f); if (g.F < 200) n.u0 = clampv(20.f + g.F * 2.f, 20.f, 300.f); n.hg = g.hg; n.k = clampv(ps, .5f, 9.f); n.cond = g.m * cond;
    if (n.V > 2300) n.u0 = 40; auto& N = tr->n; if (!N.empty()) { const Tn& l = N.back(); double ds = (n.V + n.u0) * (t - l.t); n.s = l.s + maxv(ds, 0.); if (length(n.p - l.p) > maxv(3e3, n.V * dt * 6)) { tr->live = false; tr->end = t; return; } } else n.s = 0;
    bool push = N.size() < 2; if (!push) { const Tn& q = N[N.size() - 2]; push = t - q.t > .07 || dot(q.d, n.d) < .9995f || length(n.p - q.p) > maxv(6.f * tr->R0, n.V * .06f); } if (push) N.push_back(n); else N.back() = n;
    if (N.size() > 5000) { std::vector<Tn> o; o.reserve(N.size()); size_t k = N.size() * 3 / 4; for (size_t i = 0; i < N.size(); i++) if (i >= k || !(i & 1)) o.push_back(N[i]); N.swap(o); }
}
void Fx::Impl::trails(double) {
    for (size_t i = 0; i < T.size();) {
        Trail& r = T[i]; const Look& L = LOOK[r.cls]; double lim = L.tev > 0 ? L.tev * 5 : 420; size_t k = 0; while (k < r.n.size() && t - r.n[k].t > lim) k++; if (k > 64 || k == r.n.size()) r.n.erase(r.n.begin(), r.n.begin() + (long)k);
        if (r.n.empty() || (!r.live && r.n.size() < 2)) { if (i + 1 < T.size()) T[i] = std::move(T.back()); T.pop_back(); } else i++;
    }
}
void Fx::Impl::drawTrails(Renderer& Rr, const FrameDesc& f, double pxK) {
    stations = 0; int lim = (int)(2700 * clampv(F.quality, .3f, 1.5f)); vec3 fw(normalize(f.view.fwd)); float cone = (float)std::cos(minv(1.45, std::atan(std::tan(f.view.fov / 2) * 2.1) + .12));
    for (auto& r : T) {
        const Look& L = LOOK[r.cls]; if (r.n.size() < 2) continue; const double base = maxv(.22 * r.R0, 1e-4);
        for (size_t i = r.n.size() - 1; i > 0; i--) {
            const Tn &a = r.n[i - 1], &c = r.n[i]; if (c.s <= a.s) continue; float ta = (float)(t - (a.t + c.t) * .5), sp, S = reach(a.A, a.u0, a.V, maxv(ta, 1e-3f), sp), x = a.V * ta + S; float rr = radius(r, a, x, ta); dvec3 mid = (a.p + c.p) * .5 + dvec3(a.d * S + a.w * maxv(0.f, ta - .4f)); vec3 q(mid - f.view.pos); float D = length(q), seg = (float)length(c.p - a.p);
            if (D > rr * 6 + seg && dot(q, fw) < D * cone) continue; float px = (float)(rr * pxK / maxv(D, rr)); if (px < .25f) continue;
            float tr1 = (a.m * (L.tev > 0 ? std::exp(-ta / L.tev) : 1) + a.cond * ss(6.f, 26.f, x / r.R0)) / ((a.V + sp + 1.5f) * 1.7f * rr); if (tr1 < .012f) continue;
            float need = rr * (px > 26 ? .36f : px > 10 ? .36f + (26 - px) * .04f : 1.0f + (10 - px) * .22f) * stK; float dsig = need * (a.V + a.u0) / (a.V + sp + .3f); double lx = std::log2(maxv(dsig / base, 1.)); int lv = minv((int)lx, 40); float fr2 = (float)(lx - lv); double st = base * std::ldexp(1., lv);
            i64 k0 = (i64)std::ceil(a.s / st), k1 = (i64)std::ceil(c.s / st); if (k1 - k0 > 400) k0 = k1 - 400;
            for (i64 k = k0; k < k1; k++) {
                float w = k & 1 ? 1 - fr2 : 1 + fr2; if (w < .02f) continue; double sg = k * st; float u = (float)((sg - a.s) / (c.s - a.s)); u32 h = hash3((i32)((k << lv) & 0x7fffffff), (i32)((k << lv) >> 31), (i32)r.seed); auto rh = [&](int z) { return (float)hash01(h * (2654435761u + 2u * (u32)z) + (u32)z * 40503u); };
                float e = (float)(t - (a.t + (c.t - a.t) * u)); if (e < 0) continue; float V = a.V + (c.V - a.V) * u, s1, S1 = reach(a.A, a.u0, V, e, s1), xx = V * e + S1; if (S1 > a.hg * 1.13f && V < 80) continue; float ro = radius(r, a, xx, e);
                float beg = r.cls == C_BLACK || r.cls == C_SMALL ? ss(13.f, 42.f, xx / r.R0) : L.kap > 50 ? ss(7.f, 30.f, xx / r.R0 / std::sqrt(a.k)) : ss(30.f, 90.f, xx / r.R0 / std::sqrt(a.k)); float mm = a.m + (c.m - a.m) * u, cc = a.cond + (c.cond - a.cond) * u; if (r.cls < PROP_COUNT && r.R0 > r.re * 1.1f) beg = ss(12.f, 42.f, xx / r.R0 / std::sqrt(a.k));
                float od = (mm * beg * (L.tev > 0 ? std::exp(-e / L.tev) : 1) + cc * ss(8.f, 30.f, xx / r.R0)) / ((V + s1 + 1.5f) * 1.7f * ro); if (r.sn > 1) { float jn = ss(1.3f, 2.6f, ro / maxv(r.sep, .01f)); od *= r.sib ? 1 - jn : 1 + (r.sn - 1) * jn; } if (od < .006f) continue;
                float dx = (float)st * (V + s1) / (V + a.u0), pe = ro * (float)pxK / maxv(D, ro); int mm2 = pe > 60 ? 3 : pe > 16 ? 2 : 1; float capA = .62f + .22f * sat(e / 6), fg = a.hg < 1e8f && V < 80 ? 1 - ss(.86f, 1.12f, S1 / a.hg) : 1; vec3 X = anyPerp(a.d), Y = cross(a.d, X); float me = .42f * sat(e * .22f); vec3 mv = X * (std::sin((float)std::fmod(sg / (r.R0 * 260), TAU) + r.seed % 7) * me) + Y * (std::cos((float)std::fmod(sg / (r.R0 * 330), TAU) + r.seed % 11) * me);
                dvec3 pb = a.p + (c.p - a.p) * (double)u + dvec3(a.d * S1 + a.w * maxv(0.f, e - .4f) + mv * ro); if (r.sib == 0 && r.sn > 1) pb = pb + dvec3(a.co * ss(1.3f, 2.6f, ro / maxv(r.sep, .01f)));
                for (int q2 = 0; q2 < mm2; q2++) { // cerca, varias bochas mas chicas por estacion: mas detalle con el mismo espesor
                    int z0 = q2 * 8; float Rp = ro * (.72f + .50f * rh(z0 + 1)) * (mm2 == 1 ? 1.f : mm2 == 2 ? .84f : .74f), tp = od * w * dx * ro * ro * .90f / (1.1f * Rp * Rp * Rp * mm2), al = minv((1 - std::exp(-tp)) * fg, capA); if (al < .004f) continue; float an = rh(z0 + 2) * (float)TAU + (rh(z0 + 3) - .5f) * 1.6f * std::log(1 + e * .7f), of = std::sqrt(rh(z0 + 4)) * (mm2 == 1 ? .52f : .66f);
                    ParticleDef z; z.pos = vec3(pb + dvec3((X * (std::cos(an) * of) + Y * (std::sin(an) * of) + a.d * (mm2 > 1 ? (rh(z0 + 8) - .5f) * minv(dx / ro, 3.f) : 0.f)) * ro) - f.view.pos); z.size = Rp; z.color = mix3(L.smoke, {.93f, .94f, .96f}, cc > 0 ? cc / (cc + mm + 1e-6f) : 0.f); z.alpha = al; float gl = L.kap > 50 ? 18 * std::exp(-xx / (22 * r.R0 * std::sqrt(a.k))) : 7 * std::exp(-xx / (40 * r.R0)); z.emit = L.c2 * vec3(1.f, 1.f, .92f) * (gl * minv(1.f, L.br / 300));
                    z.heat = r.cls == C_WATER ? .9f : L.tev > 0 ? .6f : L.kap < 20 ? .35f : 0; z.rot = rh(z0 + 5) * (float)TAU + e * (rh(z0 + 6) - .5f) * .25f; z.type = rh(z0 + 7) * .98f; float ha = dx * .62f; if (ha > Rp * .12f) z.axis = a.d * minv(ha, Rp * 7); put(Rr, z); }
                stations++;
            }
            if (stations > lim * 2) break;
        }
    }
    if (stations > lim) stK *= 1.12f; else if (stations < lim * .75f) stK = maxv(1.f, stK * .97f); stK = minv(stK, 12.f);
}

// ---------- Cohete de agua ----------
void Fx::Impl::water(const World& w, const Vessel& v, const dquat& rot, const NozzleW& n, Eng& e, double dt, const dvec3& vg) {
    (void)w; (void)rot; if (dt <= 0) return; if (v.ws.mw > e.acc) e.acc = (float)v.ws.mw; double pa = maxv(airAt(b, altOf(n.p)).p, 1.), dP = maxv(v.ws.P - pa, 0.); dvec3 p0 = e.lpOk && length(e.lp - n.p) < 50 ? e.lp : n.p; e.lp = n.p; e.lpOk = true; if (v.ws.mw <= 1e-5 || dP < 500) return;
    dvec3 u = normalize(n.p); float gr = (float)ground(n.p), re = (float)n.re, q = clampv(F.quality, .3f, 1.5f), uj = (float)std::sqrt(2 * dP / 998) * .96f, dm = (float)(PI * n.re * n.re * uj * 998 * dt), frac = minv(1.f, dm / maxv(e.acc, .01f)); vec3 W = wind(maxv(agl(n.p), 0.)), dn = vec3(u) * (float)-g, D(n.d), X = anyPerp(D), Y = cross(D, X); vec3 vv(vg);
    // El agua sale toda en una decima de segundo: la cantidad va con la masa que sale, no con el tiempo.
    int nb = (int)(200 * frac * q + rn.u()), nd = (int)(620 * frac * q + rn.u()), ng = (int)(9 * frac + rn.u()); float big = std::pow(maxv(e.acc, .05f) / .66f, .33f);
    for (int i = 0; i < nb; i++) { float k = (i + rn.u()) / nb, ag = (1 - k) * (float)dt, an = rn.u() * (float)TAU, sp = std::sqrt(rn.u()) * .10f; Puff z; z.v0 = vv + D * (uj * rn.r(.70f, 1.f)) + (X * std::cos(an) + Y * std::sin(an)) * (uj * sp); z.p = p0 + (n.p - p0) * (double)k; z.t = t - ag; z.Td = rn.r(.16f, .42f); z.vi = W * .7f + dn * (z.Td * .8f); z.life = rn.r(.30f, .95f); z.r0 = re * rn.r(.8f, 1.4f); z.r1 = rn.r(.10f, .28f) * big; z.Tg = .30f; z.r2 = .08f; z.c = {.93f, .95f, .97f}; z.a = rn.r(.18f, .45f); z.soft = .8f; z.pw = 2.4f; z.in = .006f; z.str = .018f; z.fl = F_AXIS | F_GROUND; z.gz = gr; add(z); }
    for (int i = 0; i < nd; i++) { float k = rn.u(), ag = (1 - k) * (float)dt, an = rn.u() * (float)TAU, sp = rn.u() * .17f; Puff z; z.v0 = vv + D * (uj * rn.r(.5f, 1.f)) + (X * std::cos(an) + Y * std::sin(an)) * (uj * sp); z.p = p0 + (n.p - p0) * (double)k; z.t = t - ag; z.Td = rn.r(.35f, .95f); z.vi = W * .5f + dn * z.Td; z.life = 3; z.r0 = rn.r(.0010f, .0032f) * big; z.ty = 2; z.c = {.9f, .95f, 1.f}; z.a = .8f; z.str = .014f; z.in = .001f; z.pw = .2f; z.fl = F_DIE; z.gz = gr; add(z); }
    if (agl(n.p) < 5) for (int i = 0; i < ng; i++) { Puff z; float h = (float)agl(n.p); z.p = n.p - u * (double)h + dvec3(X * rn.s() + Y * rn.s()) * (.12 + .10 * h); z.v0 = z.vi = vec3(0.f); z.t = t + .04; z.life = 240; z.r0 = .10f * big; z.r1 = rn.r(.25f, .6f) * big; z.Tg = .4f; z.ty = 4; z.c = {.030f, .031f, .032f}; z.a = .5f; z.in = .3f; z.pw = .5f; add(z); }
}

// ---------- Dibujo ----------
void Fx::Impl::drawPuffs(Renderer& Rr, const FrameDesc& f, double pxK) {
    vec3 cv(camV); float pxI = (float)(1 / pxK); for (auto& q : P) {
        float a = (float)(t - q.t); if (a < 0 || a > q.life) continue; vec3 s = shift(q, a); dvec3 w = q.p + dvec3(s); float r = q.r0 + (q.r1 > 0 ? q.r1 * (1 - std::exp(-a / q.Tg)) : 0) + q.r2 * a; if (!(r > 0)) continue;
        if (q.gz > -1e8f && q.ty != 4) { double l = length(w), h = l - R - q.gz; if (h < r * .4) { if (q.fl & F_DIE) { if (h < 0) continue; } else if (q.fl & F_GROUND) w = w * ((R + q.gz + r * .4) / l); } }
        ParticleDef z; z.pos = vec3(w - f.view.pos); z.size = r; z.color = q.c; float k = a / q.life; z.alpha = q.a * minv(1.f, a / q.in) * std::pow(1 - k, q.pw); if (z.alpha < .003f && q.ty != 1) continue; z.emit = q.e * (q.Te > 0 ? std::exp(-a / q.Te) : 1.f); z.rot = q.rot + q.spin * (1 - std::exp(-a * .5f)) * 2; z.type = q.ty + q.seed; z.heat = q.ty == 0 ? q.soft : q.heat > 0 ? q.heat * std::exp(-a / q.Th) : q.heat < 0 ? -q.heat : 0;
        if (q.str > 0) { vec3 v = vel(q, a); if (q.ty == 1 || q.ty == 2) z.stretch = (v - (length2(cv) > 100 ? cv : vec3(0.f))) * q.str; else if (q.fl & F_AXIS) z.axis = v * minv(q.str, a * .8f); }
        if (q.ty == 1 || q.ty == 2) { float mn = length(z.pos) * pxI * (q.ty == 1 ? .7f : .55f); if (z.size < mn) { z.alpha *= maxv(z.size / mn, .08f); z.size = mn; } } put(Rr, z);
    }
}
void Fx::Impl::drawJets(Renderer& Rr, const FrameDesc& f, double pxK) {
    for (size_t gi = 0; gi < GR.size(); gi++) {
        auto& g = GR[gi]; const Look& L = LOOK[g.cls]; float D = (float)length(g.p - f.view.pos), pa = maxv(g.pa, 5.f); bool sol = g.cls >= C_SOLID && g.cls <= C_BLACK; float air = std::pow(sat(pa / 4.2e4f), .6f), bk = L.vac + (1 - L.vac) * air; float th = sol ? .35f + .65f * sat(g.lv) : .30f + .70f * sat(g.lv);
        float px = (float)(g.re / std::sqrt((float)g.n) * pxK / maxv(D, .1f)); bool each = g.n <= 9 && (px > .9f || g.n == 1), merged = !each && g.n > 1; int shown = 0;
        auto mk = [&](const dvec3& p, const vec3& d, float re, float lv, float pe, float on, float seed) {
            PlumeDef q; float pr = pe * (sol ? 1 : maxv(lv, .15f)) / pa; q.pos = p; q.dir = d; q.re = re; q.pr = pr; q.rmax = re * clampv(1.6f + 1.5f * std::pow(pr, .45f), 2.f, 40.f) + re * (sol ? 2.6f : 2.1f); q.len = re * L.len * clampv(std::pow(pr, .25f), .8f, 3.f) * th; q.diam = L.di * ss(.05f, .4f, lv); q.seed = seed; q.speed = L.sp * std::sqrt(maxv(re / .5f, .02f)); q.expo = L.ex; q.spread = L.spr; q.c1 = L.c1; q.c2 = L.c2; q.bright = L.br * bk * (.25f + .75f * minv(lv, 1.f)); q.opac = L.op * (.4f + .6f * air); q.soot = L.soot * air; q.scat = (L.scat * (.35f + .65f * air) + (sol ? .012f : L.steam > .2f ? .0035f : 0.f) * ss(.25f, 0.f, air)) * lv;
            if (g.cls == C_WATER) { q.pr = 1; q.scat = g.wet > 0 ? 1.7f : .30f * lv; q.len = re * (g.wet > 0 ? 34 + 40 * lv : 46 * lv + 8); q.rmax = re * 5; q.spread = g.wet > 0 ? .055f : .10f; q.expo = g.wet > 0 ? .45f : .9f; q.opac = 0; q.bright = 0; q.speed = 40; }
            if (g.cls == P_XE) { q.mode = 3; q.len = re * L.len; q.rmax = re * 3.2f; q.pr = 1; q.bright = L.br * lv; }
            if (on < .7f && !sol) { float k = 1 - ss(.25f, .7f, on); if (g.cls == P_RP1LOX) { q.c1 = mix3(q.c1, {.62f, 1.f, .50f}, k * .9f); q.c2 = mix3(q.c2, {.25f, 1.f, .30f}, k * .8f); q.bright *= 1 + k; } else if (g.cls != P_XE && L.br > 5) { q.c2 = mix3(q.c2, {1.f, .55f, .18f}, k * .8f); q.c1 = mix3(q.c1, {1.f, .82f, .45f}, k * .6f); q.bright = maxv(q.bright, 60 * k * lv); } }
            if (sol && on < .35f) q.bright *= 1 + 1.2f * (1 - on / .35f); float pw = re * 1.6f * (float)pxK / maxv(D, 1.f); if (pw < 1.3f) { float k = minv(1.3f / maxv(pw, 1e-4f), 60.f); q.re *= k; q.rmax *= k; q.bright /= k; q.scat /= k; q.opac /= k; q.len = maxv(q.len, q.re * 3); } return q; };
        for (auto& j : J) if (j.cl == (int)gi) { if (!each && (!merged || px < .9f)) continue; PlumeDef q = mk(j.p, j.d, j.re, j.lv, j.pe, j.on, (float)hash01(hash3(j.uid, shown, 3)) * 7); if (merged) { q.len = minv(q.len, j.re * 26); q.rmax = j.re * 2.4f; q.expo = 1.7f; q.bright *= .8f; } else if (g.n > 1) q.len *= std::pow((float)g.n, .40f); if (q.bright > .01f || q.scat > .002f) Rr.add(q); shown++; }
        if (merged) { float re = g.R * .92f, fill = g.re / maxv(g.R, .01f); PlumeDef q = mk(g.p, g.d, re, g.lv, g.pe, g.on, .37f); float l1 = g.re / std::sqrt((float)g.n) * L.len * clampv(std::pow(q.pr, .25f), .8f, 3.f) * th; q.len = maxv(q.len * .55f, l1 * std::pow((float)g.n, .42f)); q.bright *= maxv(fill, .35f) * clampv(.55f * std::sqrt((float)g.n), 1.15f, 3.6f); q.opac *= 1.6f; q.diam *= .45f; q.rmax = maxv(re * 2.2f, q.rmax * .8f); Rr.add(q); }
    }
}
void Fx::Impl::lights(Renderer& Rr, const FrameDesc& f) {
    li.clear(); struct V { u32 id; dvec3 p; vec3 c; float w, R; }; std::vector<V> vs; for (auto& g : GR) { const Look& L = LOOK[g.cls]; if (L.lux <= 0) continue; float pa = maxv(g.pa, 5.f), air = L.vac + (1 - L.vac) * std::pow(sat(pa / 4.2e4f), .6f), I = 7000 * L.lux * std::pow(maxv(g.F, .1f) / 1.1e7f, .8f) * air; if (g.on < .4f && g.cls >= C_SOLID) I *= 1.6f; float len = g.re / std::sqrt((float)g.n) * L.len * .36f; if (len > g.hg * .8f) len = g.hg * .8f; dvec3 p = g.p + dvec3(g.d * len); vec3 c = mix3(L.c1, L.c2, .55f) * I; V* v = nullptr; for (auto& x : vs) if (x.id == g.vid) v = &x; if (!v) { vs.push_back({g.vid, p, c, I, 0}); } else { float w = v->w + I; v->p = v->p + (p - v->p) * (double)(I / w); v->c += c; v->w = w; } }
    for (auto& v : vs) { LightDef l; l.pos = v.p; float fl = 1 + .07f * (float)noise2(t * 17, v.id * 3.7, 5) + .05f * (float)noise2(t * 41, v.id * 1.3, 6); l.color = v.c * fl; l.radius = clampv(1.9f * std::sqrt(v.w), .6f, 420.f); li.push_back(l); }
    std::sort(li.begin(), li.end(), [&](const LightDef& a, const LightDef& c) { auto k = [&](const LightDef& l) { return (l.color.x + l.color.y + l.color.z) / (length2(vec3(l.pos - f.view.pos)) + 50.f); }; return k(a) > k(c); }); for (size_t i = 0; i < li.size() && i < 8; i++) Rr.add(li[i]);
}
void Fx::draw(Renderer& R, const FrameDesc& f, const World& w, const dquat& bodyRot) {
    if (!i_ || i_->b != f.body) return; (void)w; (void)bodyRot; Impl& I = *i_; I.drawn = 0; double pxK = maxv(200., R.cfg().scale * 1080.) * .5 / std::tan(f.view.fov / 2); I.drawTrails(R, f, pxK); I.drawPuffs(R, f, pxK); I.drawJets(R, f, pxK); I.lights(R, f);
}

} // namespace ig

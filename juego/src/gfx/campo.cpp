#include "gfx/campo.h"
#include "gfx/mesh.h"
#include "gfx/mundoview.h"
#include "gfx/render.h"
#include "sim/terrain.h"
#include "sim/world.h"

namespace ig {

static inline float h01(u32 h, int k) { return (float)(hash3((int)h, k, 77, 3) & 0xffff) / 65535.f; } // el mismo azar que calleview: cada farol tiene un solo color

void CampoLuz::crea() {
    if (atlas_.id) return; atlas_.create3D(N, N, NZ * 4 * NIV, GL_RGBA16F); crudo_.create3D(N, N, NZ * 4, GL_RGBA16F); mapa_.create2D(M, M, GL_RGBA32F, Texture::mips(M) - 2); mapa_.wrap(GL_CLAMP_TO_EDGE); pisoN_.create2D(M, M, GL_R32F, 4); pisoN_.wrap(GL_CLAMP_TO_EDGE); piso_.createArray(M, M, NIV, GL_R32F, 1); piso_.wrap(GL_CLAMP_TO_EDGE);
    for (int i = 0; i < 5; i++) { z_[i].create2D(M, M, GL_DEPTH_COMPONENT32F); z_[i].filter(GL_NEAREST, GL_NEAREST); fb_[i].create({}, &z_[i]); }
    // Rayos: franjas de altura, mas finas cerca del horizonte, que es por donde se cuela la luz en una calle
    static const float B[9] = {-1, -.62f, -.22f, 0, .13f, .32f, .56f, .81f, 1}; static const int C[8] = {2, 4, 4, 8, 8, 7, 5, 2}; float az = 0; for (int b = 0; b < 8; b++) { const float z = (B[b] + B[b + 1]) * .5f, r = std::sqrt(1 - z * z); az += 2.399963f; for (int k = 0; k < C[b]; k++) { const float a = az + (float)TAU * (float)k / (float)C[b]; dir_.push_back(vec4(std::cos(a) * r, std::sin(a) * r, z, (B[b + 1] - B[b]) * .5f / (float)C[b])); } }
}
void CampoLuz::destroy() { for (Texture* t : {&atlas_, &crudo_, &mapa_, &pisoN_, &piso_}) t->destroy(); for (int i = 0; i < 5; i++) z_[i].destroy(), fb_[i].destroy(); bl_.destroy(); le_.clear(); dir_.clear(); apaga(); }

// ---------- Que alumbra ----------
const std::vector<CampoLuz::LuzE>& CampoLuz::lucesDe(const Tesela& t, const MundoView& mu) { // en ejes del planeta, desde el centro de la tesela
    auto it = le_.find(&t); if (it != le_.end() && it->second.first == t.num) return it->second.second; auto& par = le_[&t]; par.first = t.num; auto& o = par.second; o.clear(); const double R = body(EARTH).radius; const dmat3 E = enuBasis(normalize(t.o)); auto en = [&](double u, double w, double z) { return vec3(t.dir(u, w) * (R + z) - t.o); }; auto& ML = MeshLib::get(); const int len = clampv<int>(regionDe(t.dir(t.S * .5, t.S * .5)).lengua, 0, L_COUNT - 1);
    vec3 cab[3] = {vec3(0, 0, 8.3f), vec3(0, 0, 8.3f), vec3(0, 0, 3.6f)}; static const char* MO[3] = {"calle_farol", "calle_farol_b", "calle_farol_plaza"}; for (int k = 0; k < 3; k++) { if (const Mesh* m = ML.find(MO[k])) if (const Socket* s = m->socket("luz")) cab[k] = s->pos; }
    for (size_t i = 0; i < t.cosas.size(); i++) { const Cosa& c = t.cosas[i]; const int k = c.tipo == C_FAROL ? 0 : c.tipo == C_FAROLB ? 1 : c.tipo == C_FAROLP ? 2 : -1; if (k >= 0) { const bool calida = h01(hash3((int)i, t.x, t.y, 17), 5) < .35f; const float cs = std::cos(c.yaw), sn = std::sin(c.yaw); o.push_back({en(c.p.x + cab[k].x * cs - cab[k].y * sn, c.p.y + cab[k].x * sn + cab[k].y * cs, c.z + cab[k].z), k == 2 ? vec3(0.f) : vec3(0, 0, -1), (calida ? vec3(1.f, .62f, .28f) : vec3(1.f, .86f, .68f)) * (k == 2 ? .55f : 2.1f), 0}); }
        else if (c.tipo == C_PUESTO || c.tipo == C_KIOSCO || c.tipo == C_PARADA || c.tipo == C_INFO) o.push_back({en(c.p.x, c.p.y, c.z + 2.1), vec3(0.f), vec3(1.f, .84f, .60f) * (c.tipo == C_KIOSCO ? .26f : .11f), 0}); }
    // Los edificios: se juntan de a manchas de unos diez metros que miran para el mismo lado
    struct G { dvec3 p; vec3 n, i; float a = 0, w = 0; }; std::unordered_map<u64, G> g; for (auto& l : t.alum) { const vec3 n((float)l.n[0] / 127.f, (float)l.n[1] / 127.f, (float)l.n[2] / 127.f); const vec3 L = mu.brilloDe(l, len) * ((float)l.k / 255.f); const float w = l.a * (L.x + L.y + L.z); if (w < 1e-4f) continue; const int f = l.n[2] < -90 ? 9 : std::abs(l.n[0]) + std::abs(l.n[1]) < 20 ? 10 : (int)std::floor((std::atan2(n.y, n.x) + PIf) / (PIf / 4) + .5f) & 7; const u64 k = (u64)(u32)(int)std::floor(l.p.x / 10) << 40 | (u64)(u32)((int)std::floor(l.p.y / 10) & 0xffff) << 20 | (u64)((u32)((int)std::floor(l.p.z / 10) & 0xfff) << 4 | (u32)f); G& q = g[k]; q.p += dvec3(l.p) * (double)w; q.n = q.n + n * w; q.i = q.i + L * l.a; q.a += l.a; q.w += w; }
    for (auto& k : g) { const G& q = k.second; const dvec3 p = q.p * (1. / q.w); const float ln = length(q.n) / q.w; o.push_back({en(p.x, p.y, p.z), ln > .5f ? normalize(q.n) : vec3(0.f), q.i, q.a}); } (void)E; return o;
}
void CampoLuz::junta(const MundoView& mu) { // las que llegan a la caja que se esta haciendo, de la mas fuerte a la mas floja
    lc_.clear(); nl_ = 0; const Vista* w = Mundo::get().vista(); if (w && ob_.noche) { const double H = lado(obra_), c = 2 * H / N; std::vector<const Tesela*> hay; for (auto& t : w->t) { if (!t || !t->conVias) continue; hay.push_back(t.get()); const vec3 d(t->o - ob_.c); const float rt = (float)(t->S * .75 + H + 100); if (std::fabs(dot(d, ob_.e)) > rt || std::fabs(dot(d, ob_.n)) > rt) continue; const dmat3 E = enuBasis(normalize(t->o)); const vec3 te(E.c[0]), tn(E.c[1]), tu(E.c[2]);
            for (auto& l : lucesDe(*t, mu)) { const vec3 p = d + l.p; const float x = dot(p, ob_.e), y = dot(p, ob_.n); const float I = maxv(l.i.x, maxv(l.i.y, l.i.z)), r = clampv(std::sqrt(I / .0022f), (float)maxv(9., c * 1.6), 95.f); if (std::fabs(x) > H + r || std::fabs(y) > H + r || (obra_ == 2 && I < .35f)) continue; const vec3 n = te * l.n.x + tn * l.n.y + tu * l.n.z; lc_.push_back({vec4(x, y, dot(p, ob_.u), r), vec4(dot(n, ob_.e), dot(n, ob_.n), dot(n, ob_.u), l.a), vec4(l.i, I)}); } }
        for (auto it = le_.begin(); it != le_.end();) it = std::find(hay.begin(), hay.end(), it->first) == hay.end() ? le_.erase(it) : std::next(it); std::sort(lc_.begin(), lc_.end(), [](const LuzC& a, const LuzC& b) { return a.c.w > b.c.w; }); if (lc_.size() > 9000) lc_.resize(9000); }
    nl_ = luces = (int)lc_.size(); if (lc_.empty()) lc_.push_back({}); bl_.stream(lc_.data(), lc_.size() * sizeof(LuzC));
}

// ---------- Cada caja ----------
bool CampoLuz::planea(const FrameDesc& f, const MundoView& mu, bool todo) { // cual hace mas falta rehacer
    const dvec3 cam = f.view.pos, up = normalize(cam); const double R = body(EARTH).radius, alt = length(cam) - R - Terrain::get().height(EARTH, up); int cual = -1; double peor = 1; const dvec3 sol = normalize(f.sun); const bool noche = dot(sol, up) < .07;
    // Ejes fijos en el centro de la tesela del mapa: asi las celdas caen siempre en los mismos lugares y nada titila al rehacer
    const dvec2 m = merc::of(up); const double NT = 16384; const dvec3 an = merc::dir((std::floor(m.x * NT) + .5) / NT, (std::floor(m.y * NT) + .5) / NT); const dmat3 B = enuBasis(an);
    dvec3 fw = f.view.fwd - up * dot(f.view.fwd, up); const double lf = length(fw); if (lf > 1e-6) fw = fw * (1 / maxv(lf, .35));
    for (int l = 0; l < NIV; l++) { Niv& n = nv_[l]; const double H = lado(l), c = 2 * H / N, paso = c * 4; if (alt > H * (l == 0 ? 2.2 : 1.6)) { n.ok = false; continue; } const dvec3 q = up * R + fw * (H * .3); const double x = std::floor(dot(q, B.c[0]) / paso + .5) * paso, y = std::floor(dot(q, B.c[1]) / paso + .5) * paso; const dvec3 dd = normalize(an * R + B.c[0] * x + B.c[1] * y); const double hz = Terrain::get().height(EARTH, dd); const dvec3 ce = an * (R + std::floor(hz / 8) * 8) + B.c[0] * x + B.c[1] * y;
        double k; if (!n.ok) k = 1e6 - l; else { const dvec3 dc = ce - n.c; const double d = std::hypot(dot(dc, B.c[0]), dot(dc, B.c[1])); k = maxv(d / (H * .28), (reloj_ - n.t) / (l == 0 ? 2.5 : l == 1 ? 6. : 14.)); if (n.serie != mu.cambios) k = maxv(k, 3.); if (length(n.sol - sol) > .012) k = maxv(k, 2.); if (n.noche != noche) k = 1e5; if (todo) k = d > H * .28 || n.serie != mu.cambios || length(n.sol - sol) > .012 || n.noche != noche ? k : 0; }
        if (k > peor) { peor = k; cual = l; ob_ = {ce, vec3(B.c[0]), vec3(B.c[1]), vec3(B.c[2]), reloj_, sol, mu.cambios, false, noche}; } }
    if (cual < 0) return false; obra_ = cual; fase_ = 0; return true;
}
void CampoLuz::mapas(const FrameDesc& f, const Dibuja& dib) { // la ciudad vista desde arriba
    const double H = lado(obra_), tx = 2 * H / M; const vec3 o(ob_.c - f.view.pos); const float R = (float)H; mat4 v, p; v.c[0] = {ob_.e.x, ob_.n.x, ob_.u.x, 0}; v.c[1] = {ob_.e.y, ob_.n.y, ob_.u.y, 0}; v.c[2] = {ob_.e.z, ob_.n.z, ob_.u.z, 0}; v.c[3] = {-dot(ob_.e, o), -dot(ob_.n, o), -dot(ob_.u, o), 1}; p.c[0] = {1 / R, 0, 0, 0}; p.c[1] = {0, 1 / R, 0, 0}; p.c[2] = {0, 0, (float)(1 / (2 * Z)), 0}; p.c[3] = {0, 0, .5f, 1}; const mat4 m = p * v;
    const vec4 pl[4] = {vec4(ob_.e, R - dot(ob_.e, o)), vec4(-ob_.e, R + dot(ob_.e, o)), vec4(ob_.n, R - dot(ob_.n, o)), vec4(-ob_.n, R + dot(ob_.n, o))}; glEnable(GL_DEPTH_TEST); glDepthMask(GL_TRUE); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glDisable(GL_POLYGON_OFFSET_FILL); const float c0 = 0, c1 = 1;
    auto pasa = [&](int k, int que, bool abajo) { fb_[k].bind(); glClearNamedFramebufferfv(fb_[k].id, GL_DEPTH, 0, abajo ? &c1 : &c0); glDepthFunc(abajo ? GL_LESS : GL_GREATER); if (que >= 0) dib(que, m, pl, tx); }; pasa(0, 0, false); pasa(1, 1, false); glEnable(GL_CULL_FACE); glCullFace(GL_FRONT); pasa(2, 2, true); glCullFace(GL_BACK); glDisable(GL_CULL_FACE); const bool ar = obra_ < 2; if (ar) dib(3, m, pl, tx); pasa(3, ar ? 4 : -1, false); pasa(4, ar ? 4 : -1, true); glDepthFunc(GL_GREATER);
    Shader& s = ShaderLib::get().compute("campo.cs.glsl", "PASO=0"); s.use(); s.set("uNv", vec4(R, (float)(2 * H / N), 0, (float)Z)); s.set("uPisoC", 0.f); for (int i = 0; i < 5; i++) z_[i].bind(i); glBindImageTexture(0, mapa_.id, 0, GL_FALSE, 0, GL_WRITE_ONLY, GL_RGBA32F); glBindImageTexture(1, pisoN_.id, 0, GL_FALSE, 0, GL_WRITE_ONLY, GL_R32F); glDispatchCompute(M / 8, M / 8, 1); glMemoryBarrier(GL_TEXTURE_FETCH_BARRIER_BIT | GL_SHADER_IMAGE_ACCESS_BARRIER_BIT | GL_TEXTURE_UPDATE_BARRIER_BIT); glGenerateTextureMipmap(mapa_.id); glGenerateTextureMipmap(pisoN_.id);
}
void CampoLuz::rayos(const FrameDesc& f, int z0, int n, float unidad, const vec3& suelo) {
    const double H = lado(obra_); Shader& s = ShaderLib::get().compute("campo.cs.glsl", "PASO=1"); s.use(); s.set("uNv", vec4((float)H, (float)(2 * H / N), obra_ == 0 ? 4.f : obra_ == 1 ? 7.f : 11.f, (float)Z)); s.set("uNL", nl_); s.set("uNR", (int)dir_.size()); s.set("uZ0", z0); s.set("uDir", dir_.data(), (int)dir_.size()); s.set("uEE", ob_.e); s.set("uEN", ob_.n); s.set("uEU", ob_.u); s.set("uCC", vec3(ob_.c - f.view.pos)); const int es = regionDe(normalize(ob_.c)).estilo;
    static const vec3 PA[13] = {{.44f, .39f, .32f}, {.26f, .23f, .20f}, {.40f, .36f, .31f}, {.50f, .43f, .33f}, {.48f, .41f, .32f}, {.42f, .36f, .28f}, {.42f, .37f, .31f}, {.36f, .34f, .32f}, {.40f, .39f, .37f}, {.42f, .39f, .35f}, {.36f, .32f, .28f}, {.38f, .35f, .31f}, {.27f, .22f, .18f}}; const vec3 pa = PA[clampv(es, 0, 12)]; s.set("uSue", lerp(suelo, vec3(.19f, .185f, .175f), .6f)); s.set("uPar", pa); s.set("uTec", vec3(.26f, .235f, .21f)); s.set("uVen", ob_.noche ? vec3(1.f, .80f, .55f) * .0022f : vec3(0.f)); s.set("uAmbE", unidad); mapa_.bind(0); pisoN_.bind(1); bl_.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glBindImageTexture(0, crudo_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F); glDispatchCompute(N / 8, N / 8, (GLuint)n);
}
void CampoLuz::cierra() { // tapa los huecos, lo pasa al atlas y desde aca se usa
    glMemoryBarrier(GL_TEXTURE_FETCH_BARRIER_BIT | GL_SHADER_IMAGE_ACCESS_BARRIER_BIT); Shader& s = ShaderLib::get().compute("campo.cs.glsl", "PASO=2"); s.use(); s.set("uNivelC", obra_); crudo_.bind(0); glBindImageTexture(0, atlas_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F); glDispatchCompute(N / 8, N / 8, NZ); glCopyImageSubData(pisoN_.id, GL_TEXTURE_2D, 0, 0, 0, 0, piso_.id, GL_TEXTURE_2D_ARRAY, 0, 0, 0, obra_, M, M, 1); glMemoryBarrier(GL_TEXTURE_FETCH_BARRIER_BIT | GL_TEXTURE_UPDATE_BARRIER_BIT); ob_.ok = true; nv_[obra_] = ob_; obra_ = -1; hechos++;
}
void CampoLuz::paso(const FrameDesc& f, const MundoView& mu, const Dibuja& dib, float unidad, const vec3& suelo) {
    crea(); reloj_ += minv((float)f.dt, .5f) * 1.0; const bool todo = f.waitTerrain; for (int vez = 0; vez < (todo ? NIV : 1); vez++) {
        if (obra_ < 0 && !planea(f, mu, todo)) return; if (fase_ == 0) { junta(mu); mapas(f, dib); fase_ = 1; if (!todo) return; } const int CORTE = 8, por = NZ / CORTE; if (todo) { for (; fase_ <= CORTE; fase_++) rayos(f, (fase_ - 1) * por, por, unidad, suelo); cierra(); continue; } if (fase_ <= CORTE) { rayos(f, (fase_ - 1) * por, por, unidad, suelo); fase_++; } else cierra(); }
}
void CampoLuz::usa(Shader& s, const dvec3& cam) const { vec4 v[12]; for (int l = 0; l < NIV; l++) { const Niv& n = nv_[l]; const float H = (float)lado(l); v[l * 4] = vec4(n.e, H); v[l * 4 + 1] = vec4(n.n, l == 0 ? 4.f : l == 1 ? 7.f : 11.f); v[l * 4 + 2] = vec4(n.u, 2 * H / N); v[l * 4 + 3] = vec4(vec3(n.c - cam), on && n.ok ? 1.f : 0.f); } s.set("uCampo", v, 12); if (atlas_.id) { atlas_.bind(49); piso_.bind(50); } }

} // namespace ig

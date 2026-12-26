#include "gfx/render.h"
#include "gfx/humo.h"
#include "core/core.h"

namespace ig {

static float azar(u32 h, u32 k) { return (float)hash01(h * (2 * k + 1) + k * 7919u); }
// Direcciones bien repartidas para los lobulos: n puntos en espiral.
static const vec3* repartidas(int n) {
    static vec3 D[12][12]; static bool ok = false; if (!ok) { for (int m = 1; m <= 12; m++) for (int i = 0; i < m; i++) { float z = 1 - (2 * i + 1.f) / m, r = std::sqrt(maxv(0.f, 1 - z * z)), a = 2.39996323f * i; D[m - 1][i] = {r * std::cos(a), r * std::sin(a), z}; } ok = true; } return D[clampv(n, 1, 12) - 1];
}

void SmokeVol::create(int cal) {
    static const int N[4][3] = {{0, 0, 0}, {160, 80, 40}, {256, 128, 64}, {320, 160, 80}}; const int* q = N[clampv(cal, 1, 3)]; if (nx_ == q[0]) return; destroy(); nx_ = q[0]; ny_ = q[1]; nz_ = q[2];
    A_.create3D(nx_, ny_, nz_, GL_RGBA16F); V_.create3D(nx_, ny_, nz_, GL_RGBA16F); G_.create3D(nx_, ny_, nz_, GL_RGBA16F); D_.create3D(nx_, ny_, nz_, GL_RG16F); luz_.create3D(nx_ / 2, ny_ / 2, nz_ / 2, GL_RGBA16F); loc_.create3D(nx_ / 2, ny_ / 2, nz_ / 2, GL_RGBA16F); dir_.create3D(nx_ / 2, ny_ / 2, nz_ / 2, GL_RGBA16F);
    const float z[4] = {}; for (const Texture* t : {&A_, &V_, &G_, &D_, &luz_, &loc_, &dir_}) glClearTexImage(t->id, 0, GL_RGBA, GL_FLOAT, z); antes_.assign((size_t)(nx_ / BR) * (ny_ / BR) * (nz_ / BR), 0); h_ = 0; vivo_ = false; repartidas(1); /* la tabla se arma aca y no en los hilos */
}
void SmokeVol::destroy() { for (Texture* t : {&A_, &V_, &G_, &D_, &luz_, &loc_, &dir_}) t->destroy(); for (Buffer* b : {&bBo_, &bIni_, &bIdx_, &bLis_}) b->destroy(); nx_ = ny_ = nz_ = 0; vivo_ = on = false; }

void SmokeVol::plan(const std::vector<ParticleDef>& ps, const dvec3& cam, const vec3& up, const vec3& hint, int cal, double t) {
    const double dt = clampv(t - t_, 0., 1.); t_ = t; on = false; k[3] = vec4(0); spheres = pairs = 0; mine.assign(ps.size(), 0); if (cal <= 0) { vivo_ = false; return; }
    id_.clear(); dvec3 c(0); double wn = 0, rm = 0; for (size_t i = 0; i < ps.size(); i++) { auto& p = ps[i]; if (p.vol <= 0 || p.alpha < .012f) continue; id_.push_back((u32)i); double w = p.alpha * p.size * p.size / (length2(p.pos) + p.size * p.size * 6.f); c += dvec3(p.pos) * w; wn += w; rm += p.size * w; }
    if (id_.size() < 4 || !(wn > 0)) { vivo_ = false; return; } c = c * (1 / wn); rm /= wn; create(cal); fase_ = std::fmod(fase_ + dt / clampv(rm * .2, .12, 2.5), 6100.); // el dibujo fino se renueva mas rapido en las nubes chicas; con una fase que sigue no salta cuando la grilla cambia de tamano
    // ---------- ejes: quedan fijos mientras dure la nube ----------
    if (!vivo_ || length(cam + c - a_) > 4000 * maxv(1.f, h_)) {
        dvec3 u(up), x = dvec3(hint) - u * dot(dvec3(hint), u); if (length(x) < .1) { double s[3] = {}; dmat3 E = enuBasis(u); for (u32 i : id_) { dvec3 q = tmul(E, dvec3(ps[i].pos) - c); double w = ps[i].alpha * ps[i].size; s[0] += w * q.x * q.x; s[1] += w * q.x * q.y; s[2] += w * q.y * q.y; } double an = .5 * std::atan2(2 * s[1], s[0] - s[2]); x = E.c[0] * std::cos(an) + E.c[1] * std::sin(an); }
        x = normalize(x); B_.c[0] = x; B_.c[1] = cross(u, x); B_.c[2] = u; a_ = cam + c; h_ = 0; vivo_ = true;
    }
    // ---------- caja: lo que esta cerca del centro de lo que se ve grande; lo demas sigue como particula suelta ----------
    auto loc = [&](const vec3& p) { return vec3(tmul(B_, cam - a_ + dvec3(p))); }; double s2 = 0; for (u32 i : id_) { auto& p = ps[i]; double w = p.alpha * p.size * p.size / (length2(p.pos) + p.size * p.size * 6.f); s2 += w * length2(dvec3(p.pos) - c); }
    const float cut = (float)(3.6 * std::sqrt(s2 / wn) + 3 * rm), hmax = (float)rm * .55f; vec3 cl = loc(vec3(c)), mn(1e9f), mx(-1e9f), top(nx_ * hmax * .5f, ny_ * hmax * .5f, nz_ * hmax * .5f); for (u32 i : id_) {
        auto& p = ps[i]; vec3 q = loc(p.pos); float r = p.size * 1.3f + length(p.axis); if (length(q - cl) > cut + r) continue; bool fuera = false; for (int j = 0; j < 3; j++) if (std::fabs(q[j] - cl[j]) > top[j] - r) fuera = true; if (fuera) continue; for (int j = 0; j < 3; j++) { mn[j] = minv(mn[j], q[j] - r); mx[j] = maxv(mx[j], q[j] + r); } }
    if (!(mx.x > mn.x)) return; const int N[3] = {nx_, ny_, nz_}; float need = (float)rm * .09f; for (int j = 0; j < 3; j++) need = maxv(need, (mx[j] - mn[j]) / (float)(N[j] - 12)); // 12: margen y lo que se pierde al correr la caja de a bloques
    if (h_ <= 0 || h_ < need || h_ > need * 1.7f) { h_ = .004f * std::pow(1.25f, std::ceil(std::log(need * 1.06f / .004f) / std::log(1.25f))); lo_ = {1 << 20, 0, 0}; }
    bool cabe = true; for (int j = 0; j < 3; j++) { const float a = mn[j] / h_ - (float)lo_[j], b = mx[j] / h_ - (float)lo_[j]; if (a < 1.5f || b > (float)N[j] - 1.5f) cabe = false; } if (!cabe) for (int j = 0; j < 3; j++) { const float m = j == 2 ? mn[j] / h_ - 2 : (mn[j] + mx[j]) * .5f / h_ - (float)N[j] * .5f; lo_[j] = (int)std::floor(m / BR + (j == 2 ? 0.f : .5f)) * BR; }
    // ---------- bochas: cada bocanada lleva lobulos que giran con ella ----------
    const int tope = cal >= 3 ? 48000 : cal == 2 ? 32000 : 14000; struct It { u32 i; vec3 q; }; static std::vector<It> it; it.clear(); for (u32 i : id_) { auto& p = ps[i]; vec3 q = loc(p.pos) * (1 / h_) - vec3((float)lo_.x, (float)lo_.y, (float)lo_.z); float r = (p.size * 1.3f + length(p.axis)) / h_; bool cab = true; for (int j = 0; j < 3; j++) if (q[j] - r < 1 || q[j] + r > (float)N[j] - 1) cab = false; if (!cab) continue; mine[i] = 1; it.push_back({i, q}); } if (it.empty()) return;
    const int nl = (int)it.size() * 9 <= tope ? 8 : (int)it.size() * 7 <= tope ? 6 : (int)it.size() * 5 <= tope ? 4 : 0, M = 1 + nl; bo_.assign(it.size() * (size_t)M, Bo{}); const mat3 R(transpose(B_));
    Jobs::get().parallelFor((int)it.size(), 64, [&](int a, int z) { for (int n = a; n < z; n++) {
        auto& p = ps[it[(size_t)n].i]; const vec3 q = it[(size_t)n].q; Bo* o = &bo_[(size_t)n * (size_t)M]; const float r = p.size / h_, la = length(p.axis) / h_, tau = -std::log(1 - minv(p.alpha, .97f)), s0 = tau / (1.067f * p.size); const u32 h = hash3((int)(p.type * 1e6f), 17, 5); const vec4 v(R * p.vel, p.size), e(p.emit, tau * (1 - .8f * minv(p.heat, 1.f))); // el polvo y la niebla no tienen borde nitido
        auto pone = [&](Bo& b, const vec3& x, float rr, float s) { const float r1 = maxv(rr, 1.3f), f = rr / r1; b.p = vec4(x, r1); b.c = vec4(p.color, s * f * f * f); b.v = v; b.e = e; };
        if (la > r * .35f) { const vec3 ax = R * p.axis * (1 / h_); const int m = minv(M, 2 + (int)(la / (r * .55f))); for (int j = 0; j < m; j++) pone(o[j], q + ax * (m > 1 ? 2.f * j / (m - 1) - 1 : 0.f), r, s0 * minv(1.f, 1.1f * la / (r * m) + .35f)); continue; }
        const float en = smoothstep(2.f, 3.6f, r); const int k2 = en > 0 ? nl : 0; pone(o[0], q, k2 ? r * (1 - .13f * en) : r, s0); if (!k2) continue; const vec3* D = repartidas(k2); /* las bochas chicas no llevan lobulos: no se verian; entran de a poco */ const quat g = normalize(quat::axisAngle(normalize(vec3(azar(h, 1) - .5f, azar(h, 2) - .5f, azar(h, 3) - .49f)), azar(h, 4) * 6.28f) * quat::axisAngle(normalize(vec3(azar(h, 5) - .5f, azar(h, 6) - .5f, .2f)), p.rot));
        for (int j = 0; j < k2; j++) { const float u1 = azar(h, 10 + (u32)j * 2), u2 = azar(h, 11 + (u32)j * 2); pone(o[1 + j], q + g * D[j] * (r * (.58f + .16f * u2)), r * (.34f + .22f * u1), s0 * en); }
    } });
    // ---------- que bochas tocan cada bloque de 8x8x8 ----------
    const int X = nx_ / BR, Y = ny_ / BR, Z = nz_ / BR; const size_t nb = (size_t)X * Y * Z; par_.clear(); for (size_t i = 0; i < bo_.size(); i++) {
        const vec4& p = bo_[i].p; const float r = p.w; if (r <= 0) continue; spheres++; const int x0 = maxv(0, (int)((p.x - r) / BR)), x1 = minv(X - 1, (int)((p.x + r) / BR)), y0 = maxv(0, (int)((p.y - r) / BR)), y1 = minv(Y - 1, (int)((p.y + r) / BR)), z0 = maxv(0, (int)((p.z - r) / BR)), z1 = minv(Z - 1, (int)((p.z + r) / BR));
        auto lejos = [](float c, int b) { const float a = (float)(b * BR), d = c < a ? a - c : c > a + BR ? c - a - BR : 0.f; return d * d; }; for (int z = z0; z <= z1; z++) { const float dz = lejos(p.z, z); for (int y = y0; y <= y1; y++) { const float dy = dz + lejos(p.y, y); if (dy >= r * r) continue; for (int x = x0; x <= x1; x++) if (dy + lejos(p.x, x) < r * r) par_.push_back({(u32)((z * Y + y) * X + x), (u32)i}); } } }
    ini_.assign(nb + 1, 0); for (auto& q : par_) ini_[q.first + 1]++; for (size_t i = 0; i < nb; i++) ini_[i + 1] += ini_[i]; idx_.resize(par_.size() + 1); { static std::vector<u32> w; w.assign(ini_.begin(), ini_.end()); for (auto& q : par_) idx_[w[q.first]++] = q.second; }
    lis_.clear(); for (size_t i = 0; i < nb; i++) { const bool hay = ini_[i + 1] > ini_[i]; if (hay || antes_[i]) lis_.push_back((u32)i); antes_[i] = hay; } pairs = (int)par_.size();
    // ---------- de un punto relativo a la camara a celdas ----------
    const dvec3 o = tmul(B_, cam - a_); for (int j = 0; j < 3; j++) k[j] = vec4(vec3(B_.c[j]) * (1 / h_), (float)(o[j] / h_ - lo_[j])); k[3] = vec4(h_, (float)rm, 1, (float)fase_); fijo = vec3((float)lo_.x, (float)lo_.y, (float)lo_.z) * h_; on = true;
}
void SmokeVol::fill() {
    if (!on) return; bBo_.stream(bo_.data(), bo_.size() * sizeof(Bo)); bIni_.stream(ini_.data(), ini_.size() * 4); bIdx_.stream(idx_.data(), idx_.size() * 4); bLis_.stream(lis_.data(), lis_.size() * 4); if (lis_.empty()) return;
    bBo_.bindBase(GL_SHADER_STORAGE_BUFFER, 4); bIni_.bindBase(GL_SHADER_STORAGE_BUFFER, 5); bIdx_.bindBase(GL_SHADER_STORAGE_BUFFER, 6); bLis_.bindBase(GL_SHADER_STORAGE_BUFFER, 7); Shader& s = ShaderLib::get().compute("humo.cs.glsl", "MODO=0"); s.use(); const ivec3 b = bricks(); s.set("uNB", vec3((float)b.x, (float)b.y, (float)b.z)); s.set("uH", h_);
    glBindImageTexture(0, A_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F); glBindImageTexture(1, V_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F); glBindImageTexture(2, G_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F); glBindImageTexture(3, D_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RG16F); glDispatchCompute((GLuint)lis_.size(), 1, 1); glMemoryBarrier(GL_ALL_BARRIER_BITS);
}
void SmokeVol::light(const vec3& sun, int nLuces) {
    if (!on) return; Shader& s = ShaderLib::get().compute("humo.cs.glsl", "MODO=1"); s.use(); s.set("uHumo", k, 4); s.set("uNL", minv(nLuces, 10)); s.set("uS", normalize(vec3(dot(k[0].xyz(), sun), dot(k[1].xyz(), sun), dot(k[2].xyz(), sun)))); A_.bind(31); V_.bind(32); G_.bind(33); D_.bind(40); bIni_.bindBase(GL_SHADER_STORAGE_BUFFER, 5); glBindImageTexture(0, luz_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F); glBindImageTexture(1, loc_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F); glBindImageTexture(2, dir_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA16F);
    glDispatchCompute((GLuint)(nx_ / 8), (GLuint)(ny_ / 8), (GLuint)(nz_ / 8)); glMemoryBarrier(GL_ALL_BARRIER_BITS);
}
void SmokeVol::bind() const { A_.bind(31); V_.bind(32); G_.bind(33); D_.bind(40); luz_.bind(34); loc_.bind(35); dir_.bind(41); bIni_.bindBase(GL_SHADER_STORAGE_BUFFER, 5); }

} // namespace ig

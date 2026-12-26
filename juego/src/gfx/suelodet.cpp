#include "gfx/suelodet.h"
#include "sim/terrain.h"

namespace ig {

static u64 huella(const std::vector<u8>& b, u64 h = 14695981039346656037ull) { for (u8 v : b) h = (h ^ v) * 1099511628211ull; return h; }

// Fotos: logaritmo del cociente con el color de alrededor. Al achicar se promedia el cociente, no el logaritmo: asi de lejos el suelo no se aclara ni se oscurece.
void GroundDetail::colores(const char* f, const float* rango, Capas& o) {
    std::vector<u8> b; if (!fs::read(fs::data(strf("planetas/suelo_%s.igf", f)), b)) { LOGW("falta planetas/suelo_%s.igf", f); return; } const u64 fir = huella(b); std::string cf = fs::userDir().empty() ? "" : fs::userDir() + strf(gSoftGL ? "cache/suelo_%s_v1s.bc" : "cache/suelo_%s_v1.bc", f); const size_t bp = gSoftGL ? 64 : 16;
    const int N = 1024, NC = 16, C0 = cut ? 1 : 0; o.n = N >> C0; o.niv = Texture::mips(o.n) - 2; o.px.assign(NC, {}); size_t uno = 0; for (int m = 0, w = o.n; m < o.niv; m++, w /= 2) uno += (size_t)(w / 4) * (w / 4) * bp;
    if (!C0 && !cf.empty()) { std::vector<u8> g; if (fs::read(cf, g) && g.size() == uno * NC + 8 && !memcmp(&g[uno * NC], &fir, 8)) { for (int i = 0; i < NC; i++) o.px[(size_t)i].assign(g.begin() + (long)(uno * i), g.begin() + (long)(uno * (i + 1))); return; } }
    Fotos F; if (!leeFotos(b, F) || F.n != N || F.capas != NC || F.canales != 4) { LOGW("planetas/suelo_%s.igf danado", f); o.px.clear(); return; }
    Jobs::get().parallelFor(NC, 1, [&](int a, int z) { for (int i = a; i < z && !corta_; i++) {
        std::vector<u8> p(F.capa(i), F.capa(i) + (size_t)N * N * 4); float ex[256]; for (int v = 0; v < 256; v++) ex[v] = std::exp((v / 127.5f - 1) * rango[i]); int w = N;
        for (int m = 0; m < o.niv + C0; m++) { if (m >= C0) { auto c = gSoftGL ? p : compressBC(p.data(), w, w, 7); o.px[(size_t)i].insert(o.px[(size_t)i].end(), c.begin(), c.end()); } std::vector<u8> q((size_t)(w / 2) * (w / 2) * 4);
            for (int y = 0; y < w / 2; y++) for (int x = 0; x < w / 2; x++) { const u8* s = &p[((size_t)y * 2 * w + (size_t)x * 2) * 4]; const u8* t = s + (size_t)w * 4; u8* d = &q[((size_t)y * (w / 2) + x) * 4]; for (int c = 0; c < 3; c++) d[c] = (u8)clampv((int)std::lround((std::log((ex[s[c]] + ex[s[c + 4]] + ex[t[c]] + ex[t[c + 4]]) * .25f) / rango[i] + 1) * 127.5f), 0, 255); d[3] = (u8)((s[3] + s[7] + t[3] + t[7] + 2) / 4); } p = std::move(q); w /= 2; } } });
    if (!C0 && !cf.empty() && !corta_) { std::vector<u8> g; g.reserve(uno * NC + 8); for (auto& c : o.px) g.insert(g.end(), c.begin(), c.end()); for (int i = 0; i < 8; i++) g.push_back((u8)(fir >> (8 * i))); if (g.size() == uno * NC + 8) fs::writeAtomic(cf, g.data(), g.size()); }
}
// Pendientes (dos canales, metros por metro) con todos sus niveles. cod: como se guarda cada valor en 0..255.
template <class F> static std::vector<u8> pendientes(std::vector<vec2> g, int w, int niv, int salta, F cod) {
    std::vector<u8> o, p; for (int m = 0; m < niv + salta; m++) { if (m >= salta) { p.resize((size_t)w * w * 4); for (size_t i = 0; i < (size_t)w * w; i++) { p[i * 4] = cod(g[i].x); p[i * 4 + 1] = cod(g[i].y); } auto c = gSoftGL ? std::vector<u8>() : compressBC(p.data(), w, w, 5); if (gSoftGL) for (size_t i = 0; i < (size_t)w * w; i++) { c.push_back(p[i * 4]); c.push_back(p[i * 4 + 1]); } o.insert(o.end(), c.begin(), c.end()); }
        const int q = w / 2; for (int y = 0; y < q; y++) for (int x = 0; x < q; x++) { const vec2* s = &g[(size_t)y * 2 * w + (size_t)x * 2]; g[(size_t)y * q + x] = (s[0] + s[1] + s[w] + s[w + 1]) * .25f; } w = q; } return o;   // cada renglon chico se escribe donde ya se leyo
}
void GroundDetail::carga() {
    Terrain& T = Terrain::get(); double t0 = nowSeconds(); if (!T.load(EARTH) || !T.soil().ok) return; const Suelo& S = T.soil(); const int NC = Suelo::NC, N = Suelo::N, C0 = cut ? 1 : 0;
    colores("lejos", S.lejos, dat_[0]); colores("cerca", S.cerca, dat_[1]); if (corta_ || dat_[0].px.empty() || dat_[1].px.empty()) return; double t1 = nowSeconds(); float mx[Suelo::NC];
    { Capas& o = dat_[2]; o.n = N >> C0; o.niv = Texture::mips(o.n) - 2; o.px.assign(NC, {}); Jobs::get().parallelFor(NC, 1, [&](int a, int z) { for (int i = a; i < z; i++) { const i16* h = S.h[i][0].data(); std::vector<vec2> g((size_t)N * N); float m = .02f; const float K = S.esc[i] / (float)(2 * Suelo::LADO / N); for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { auto H = [&](int u, int v) { return (float)h[(size_t)(v & (N - 1)) * N + (u & (N - 1))]; }; vec2 q((H(x + 1, y) - H(x - 1, y)) * K, (H(x, y + 1) - H(x, y - 1)) * K); g[(size_t)y * N + x] = q; m = maxv(m, maxv(std::fabs(q.x), std::fabs(q.y))); } mx[i] = m; o.px[(size_t)i] = pendientes(std::move(g), N, o.niv, C0, [m](float v) { return (u8)clampv((int)std::lround((v / m * .5f + .5f) * 255), 0, 255); }); } }); }
    { Capas& o = dat_[3]; const int M = T.demSize(EARTH), D = C0 + (M > 4096 ? 1 : 0); const double R = body(EARTH).radius; o.n = M >> D; o.niv = Texture::mips(o.n) - 2; o.px.assign(6, {});
        for (int f = 0; f < 6 && !corta_; f++) { std::vector<vec2> g((size_t)M * M); Jobs::get().parallelFor(M, 64, [&](int a, int z) { std::vector<float> h((size_t)(z - a + 2) * (M + 2)); T.demFace(EARTH, f, a - 1, z + 1, h.data()); for (int y = a; y < z; y++) for (int x = 0; x < M; x++) {
                const double s = (x + .5) / M * 2 - 1, t = (y + .5) / M * 2 - 1, l = std::sqrt(1 + s * s + t * t); const float* q = &h[(size_t)(y - a + 1) * (M + 2) + (size_t)x + 1]; const double hs = (q[1] - q[-1]) * M / 4, ht = (q[M + 2] - q[-(M + 2)]) * M / 4;   // derivada por unidad de s y de t
                dvec3 d = Terrain::dirOf(f, s, t), cs = Terrain::dirOf(f, 1, 0) * std::sqrt(2.0) - Terrain::dirOf(f, 0, 0), ct = Terrain::dirOf(f, 0, 1) * std::sqrt(2.0) - Terrain::dirOf(f, 0, 0), es = (cs - d * dot(d, cs)) / l, et = (ct - d * dot(d, ct)) / l; double ss = dot(es, es), tt = dot(et, et), st = dot(es, et), de = ss * tt - st * st; dvec3 G = (es * ((hs * tt - ht * st) / de) + et * ((ht * ss - hs * st) / de)) / R;
                dvec3 e = std::fabs(d.z) < .99999 ? normalize(dvec3(-d.y, d.x, 0)) : dvec3(1, 0, 0), n = cross(d, e); g[(size_t)y * M + x] = vec2((float)dot(G, e), (float)dot(G, n)); } });
            o.px[(size_t)f] = pendientes(std::move(g), M, o.niv, D, [](float v) { float r = std::sqrt(minv(std::fabs(v), 1.f)); return (u8)clampv((int)std::lround((v < 0 ? -r : r) * 127.5f + 127.5f), 0, 255); }); } }
    for (int i = 0; i < NC; i++) k_[i] = {S.lejos[i], S.cerca[i], mx[i], S.rel[i]};
    LOGI("detalle del suelo: fotos %.2f s, pendientes %.2f s", t1 - t0, nowSeconds() - t1); listo_ = corta_ ? 0 : 2;
}
void GroundDetail::subir(Texture& t, Capas& c, GLenum fmt, int bs, bool cubo) {
    const bool rg = fmt == GL_COMPRESSED_RG_RGTC2; if (gSoftGL) fmt = rg ? GL_RG8 : GL_RGBA8;
    if (cubo) t.createCube(c.n, fmt, c.niv); else t.createArray(c.n, c.n, (int)c.px.size(), fmt, c.niv);
    for (size_t i = 0; i < c.px.size(); i++) { size_t off = 0; for (int m = 0, w = c.n; m < c.niv; m++, w /= 2) { size_t sz = (size_t)(w / 4) * (w / 4) * bs; if (gSoftGL) { sz *= rg ? 2 : 4; glTextureSubImage3D(t.id, m, 0, 0, (GLint)i, w, w, 1, rg ? GL_RG : GL_RGBA, GL_UNSIGNED_BYTE, &c.px[i][off]); } else glCompressedTextureSubImage3D(t.id, m, 0, 0, (GLint)i, w, w, 1, fmt, (GLsizei)sz, &c.px[i][off]); off += sz; } }
    if (!cubo) t.wrap(GL_REPEAT); t.aniso(gSoftGL ? 1 : 8); c = {};
}
void GroundDetail::poll(bool wait) {
    if (paso_ == 5) return; if (!paso_) { paso_ = 1; th_ = std::thread([this] { carga(); if (listo_ != 2) listo_ = 1; }); } if (wait) while (!listo_) std::this_thread::sleep_for(std::chrono::milliseconds(3)); if (listo_ != 2) return; if (th_.joinable()) th_.join();
    do { switch (paso_) { case 1: subir(lejos_, dat_[0], GL_COMPRESSED_RGBA_BPTC_UNORM, 16, false); break; case 2: subir(cerca_, dat_[1], GL_COMPRESSED_RGBA_BPTC_UNORM, 16, false); break; case 3: subir(pend_, dat_[2], GL_COMPRESSED_RG_RGTC2, 16, false); break;
        default: { subir(grad_, dat_[3], GL_COMPRESSED_RG_RGTC2, 16, true); const Suelo& S = Terrain::get().soil(); pais_.createCube(S.cn, GL_RGB8); pais_.filter(GL_NEAREST, GL_NEAREST); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTextureSubImage3D(pais_.id, 0, 0, 0, 0, S.cn, S.cn, 6, GL_RGB, GL_UNSIGNED_BYTE, S.mapa.data()); } } paso_++; } while (wait && paso_ < 5);
}
void GroundDetail::bind(Shader& s) const { const bool ok = ready(); s.set("uSueOk", ok ? 1.f : 0.f); if (!ok) return; lejos_.bind(31); cerca_.bind(32); pend_.bind(33); grad_.bind(34); pais_.bind(35); s.set("uSue", k_, 16); }
void GroundDetail::destroy() { corta_ = true; if (th_.joinable()) th_.join(); lejos_.destroy(); cerca_.destroy(); pend_.destroy(); grad_.destroy(); pais_.destroy(); }

} // namespace ig

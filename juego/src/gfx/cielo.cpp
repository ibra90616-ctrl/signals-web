// Ignis — el cielo: estrellas, Via Lactea, nubes y clima de la Tierra, auroras, luces de ciudades y destello del Sol.
#include "gfx/render.h"
#include "sim/body.h"

namespace ig {

static ShaderLib& SL() { return ShaderLib::get(); }

// Inercial (ecliptica J2000) -> galactico: x al centro de la galaxia, z al polo norte.
const dmat3& galMat() {
    static const dmat3 G = [] { double o = 23.4392911 * DEG; auto eq = [&](double ra, double de) { dvec3 q(std::cos(de) * std::cos(ra), std::cos(de) * std::sin(ra), std::sin(de)); return dvec3(q.x, q.y * std::cos(o) + q.z * std::sin(o), -q.y * std::sin(o) + q.z * std::cos(o)); }; dvec3 z = eq(192.85948 * DEG, 27.12825 * DEG), x = eq(266.405 * DEG, -28.936 * DEG); x = normalize(x - z * dot(x, z)); return transpose(dmat3(x, cross(z, x), z)); }(); return G;
}

// ---------- Estrellas ----------
// Las 28 mil que se ven a simple vista son las reales (Hipparcos). Las mas debiles se inventan, repartidas como en la galaxia: la mayoria en la Via Lactea, en racimos y con huecos de polvo.
void Renderer::loadStars() {
    std::vector<u8> b; if (!fs::read(fs::data("planetas/estrellas.bin"), b) || b.size() < 24) return; i32 n0 = 0; memcpy(&n0, b.data(), 4); n0 = minv<i32>(n0, (i32)((b.size() - 4) / 20)); const int NF = 230000, L = 64; std::vector<ES> v((size_t)n0 + NF); memcpy((void*)v.data(), &b[4], (size_t)n0 * 20); const dmat3 I = transpose(galMat());
    Jobs::get().parallelFor(L, 1, [&](int a, int z) { for (int k = a; k < z; k++) { Rng r(7000 + (u64)k); for (int i = NF / L * k, e = k == L - 1 ? NF : NF / L * (k + 1); i < e; i++) { // el orden no importa para el brillo: con menos estrellas se dibuja solo el principio de cada tanda
        dvec3 g; double m = 0; for (int q = 0; q < 24; q++) { double u = r.uni(); if (u < .26) { g = r.dir(); if (r.uni() < .55 + .45 * std::exp(-std::fabs(g.z) * 3)) break; continue; } double l = r.uni() < .5 ? r.gauss() * .85 : r.range(-PI, PI), h = u < .70 ? .075 : .20, la = -std::log(r.uni() + 1e-12) * h * (r.uni() < .5 ? -1 : 1); if (std::fabs(la) > 1.4) continue; g = {std::cos(la) * std::cos(l), std::cos(la) * std::sin(l), std::sin(la)}; double c = fbm(g * 7.0, 4, 2.1, .55, 90) + .5 * fbm(g * 31.0, 3, 2.1, .55, 91); if (r.uni() < smoothstep(-.55, .75, c)) break; }
        m = 10.7 + std::log10(r.uni() + 1e-9) / .33; if (m < 7.45) m = 7.45 + r.uni() * 1.5; double t = r.uni(), bv = t < .22 ? r.range(-.25, .15) : t < .72 ? r.range(.25, .95) : r.range(1., 1.75); v[(size_t)(n0 + i)] = {vec3(normalize(I * g)), (float)m, (float)bv}; } } });
    { std::vector<ES> w((size_t)NF); size_t j = 0; for (int s = 0; s < NF / L + L && j < w.size(); s++) for (int k = 0; k < L; k++) { int a = NF / L * k, e = k == L - 1 ? NF : NF / L * (k + 1); if (a + s < e && j < w.size()) w[j++] = v[(size_t)(n0 + a + s)]; } std::copy(w.begin(), w.end(), v.begin() + n0); } // intercaladas: cortar la lista no deja zonas vacias
    nReal_ = n0; nStars_ = n0 + NF; bStar_.create(v.size() * 20 + 4096 * 20, nullptr); bStar_.update(0, v.size() * 20, v.data());
    glCreateVertexArrays(1, &starVao_); glVertexArrayVertexBuffer(starVao_, 0, bStar_.id, 0, 20); glEnableVertexArrayAttrib(starVao_, 0); glVertexArrayAttribFormat(starVao_, 0, 4, GL_FLOAT, false, 0); glVertexArrayAttribBinding(starVao_, 0, 0); glEnableVertexArrayAttrib(starVao_, 1); glVertexArrayAttribFormat(starVao_, 1, 1, GL_FLOAT, false, 16); glVertexArrayAttribBinding(starVao_, 1, 0);
}
void Renderer::drawStars(const FrameDesc& f, Targets& t) {
    if (!f.stars || f.interior || !t.full || !starVao_) return; size_t n = minv<size_t>(extraStars_.size(), 4000); if (n) bStar_.update((size_t)nStars_ * 20, n * 20, extraStars_.data()); static const int Q[3] = {0, 60000, 230000}; int fi = minv(nStars_ - nReal_, Q[clampv(cfg_.stars, 0, 2)]);
    Shader& e = SL().gfx("estrella.vs.glsl", "estrella.fs.glsl"); e.use(); e.set("uInert", transpose(mat3(toMat3(f.bodyRot)))); e.set("uGanancia", 1.f); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_GEQUAL); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); glBindVertexArray(starVao_); glDrawArrays(GL_POINTS, 0, nReal_ + fi); if (n) glDrawArrays(GL_POINTS, nStars_, (GLsizei)n);
}

// ---------- Ruido 3D ----------
void Renderer::makeNoise() { // repetible: r Perlin-Worley, gba Worley cada vez mas fino; con cache en disco
    const int N = 128; const size_t NB = (size_t)N * N * N * 4; std::vector<u8> d; std::string cf = fs::userDir().empty() ? "" : fs::userDir() + "cache/ruido_v4.bin"; double t0 = nowSeconds();
    if (cf.empty() || !fs::read(cf, d) || d.size() != NB) {
        d.resize(NB); auto wor = [](vec3 p, int per, u32 seed) { float m = 9; int X = (int)std::floor(p.x), Y = (int)std::floor(p.y), Z = (int)std::floor(p.z); for (int k = -1; k <= 1; k++) for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int a = ((X + i) % per + per) % per, b = ((Y + j) % per + per) % per, c = ((Z + k) % per + per) % per; u32 h = hash3(a, b, c, seed); vec3 q((float)(X + i) + (h & 1023) / 1023.f, (float)(Y + j) + ((h >> 10) & 1023) / 1023.f, (float)(Z + k) + ((h >> 20) & 1023) / 1023.f); m = minv(m, length2(q - p)); } return 1 - minv(1.f, std::sqrt(m)); };
        auto per = [](vec3 p, int pr, u32 seed) { int X = (int)std::floor(p.x), Y = (int)std::floor(p.y), Z = (int)std::floor(p.z); vec3 f(p.x - X, p.y - Y, p.z - Z); auto fd = [](float t) { return t * t * t * (t * (t * 6 - 15) + 10); }; auto g = [&](int i, int j, int k) { u32 h = hash3((X + i) % pr, (Y + j) % pr, (Z + k) % pr, seed) >> 28; static const float G[16][3] = {{1,1,0},{-1,1,0},{1,-1,0},{-1,-1,0},{1,0,1},{-1,0,1},{1,0,-1},{-1,0,-1},{0,1,1},{0,-1,1},{0,1,-1},{0,-1,-1},{1,1,0},{-1,1,0},{0,-1,1},{0,-1,-1}}; return G[h][0] * (f.x - i) + G[h][1] * (f.y - j) + G[h][2] * (f.z - k); }; float u = fd(f.x), v = fd(f.y), w = fd(f.z); auto L = [](float a, float b, float t) { return a + (b - a) * t; }; return L(L(L(g(0,0,0), g(1,0,0), u), L(g(0,1,0), g(1,1,0), u), v), L(L(g(0,0,1), g(1,0,1), u), L(g(0,1,1), g(1,1,1), u), v), w); };
        Jobs::get().parallelFor(N, 1, [&](int a, int b) { for (int z = a; z < b; z++) for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { vec3 p((x + .5f) / N, (y + .5f) / N, (z + .5f) / N); float pf = 0, am = .5f; for (int o = 0; o < 5; o++) { int f = 4 << o; pf += am * per(p * (float)f, f, 3u + (u32)o); am *= .5f; } pf = saturate(pf * 1.1f + .5f); float w0 = wor(p * 4.f, 4, 11) * .625f + wor(p * 8.f, 8, 12) * .25f + wor(p * 16.f, 16, 13) * .125f, w1 = wor(p * 8.f, 8, 21) * .625f + wor(p * 16.f, 16, 22) * .25f + wor(p * 32.f, 32, 23) * .125f, w2 = wor(p * 16.f, 16, 31) * .65f + wor(p * 32.f, 32, 32) * .35f; float pw = saturate(remap(pf, 0.f, 1.f, w0, 1.f) * 1.15f - .15f); u8* q = &d[(((size_t)z * N + y) * N + x) * 4]; q[0] = (u8)(pw * 255); q[1] = (u8)(saturate(w0) * 255); q[2] = (u8)(saturate(w1) * 255); q[3] = (u8)(saturate(w2) * 255); } });
        if (!cf.empty()) fs::writeAtomic(cf, d.data(), d.size());
    }
    noise_.create3D(N, N, N, GL_RGBA8, 7); glTextureSubImage3D(noise_.id, 0, 0, 0, 0, N, N, N, GL_RGBA, GL_UNSIGNED_BYTE, d.data()); glGenerateTextureMipmap(noise_.id); noise_.wrap(GL_REPEAT); LOGI("ruido de nubes (%.1f s)", nowSeconds() - t0);
}

// ---------- Mapas del cielo ----------
static bool mapa(Texture& T, const char* f, int w) { // gris, con niveles; da la vuelta en longitud
    Image im; if (!loadImage(fs::data(f), im, 1) || im.w < 8) { LOGW("falta %s", f); im.w = im.h = 8; im.px.assign(64, 0); } (void)w; T.create2D(im.w, im.h, GL_R8, Texture::mips(minv(im.w, im.h))); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTextureSubImage2D(T.id, 0, 0, 0, im.w, im.h, GL_RED, GL_UNSIGNED_BYTE, im.px.data()); glPixelStorei(GL_UNPACK_ALIGNMENT, 4); glGenerateTextureMipmap(T.id); T.filter(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); glTextureParameteri(T.id, GL_TEXTURE_WRAP_S, GL_REPEAT); glTextureParameteri(T.id, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE); return im.w > 8;
}
// Luces de la noche, medidas por satelite: octavas sobre 0,4 nW/cm2/sr. Los niveles chicos promedian la luz y no las octavas: de lejos una ciudad brilla lo mismo.
void Renderer::loadLights() {
    luces_.createCube(1, GL_R8, 1); const u8 z[8] = {}; for (int k = 0; k < 6; k++) glTextureSubImage3D(luces_.id, 0, 0, 0, k, 1, 1, 1, GL_RED, GL_UNSIGNED_BYTE, z);
    auto b = std::make_shared<std::vector<u8>>(); u32 N = 0; if (!fs::read(fs::data("planetas/tierra_luces.igf"), *b) || b->size() < 16) { LOGE("falta planetas/tierra_luces.igf"); return; } memcpy(&N, &(*b)[4], 4); if (N < 256 || N > 8192 || (N & (N - 1))) { LOGE("planetas/tierra_luces.igf danado"); return; }
    auto d = luzD_ = std::make_shared<LuzDat>(); d->n = (int)N; d->niv = Texture::mips((int)N) - 2; double t0 = nowSeconds();
    for (int k = 0; k < 6; k++) Jobs::get().push([d, b, k, t0] {
        Fotos F; std::vector<u8> p; if (leeFotos(*b, F, k) && F.n == d->n && F.canales == 1) p = std::move(F.px); else p.assign((size_t)d->n * d->n, 0); static float L[256]; static std::once_flag una; std::call_once(una, [] { for (int i = 0; i < 256; i++) L[i] = std::exp2(i / 255.f * 12) - 1; });
        for (int m = 0, w = d->n; m < d->niv; m++, w /= 2) {
            if (gSoftGL) d->px[k].insert(d->px[k].end(), p.begin(), p.end()); else { auto c = compressBC4(p.data(), w, w); d->px[k].insert(d->px[k].end(), c.begin(), c.end()); }
            std::vector<u8> q((size_t)(w / 2) * (w / 2)); for (int y = 0; y < w / 2; y++) for (int x = 0; x < w / 2; x++) { const u8 *a = &p[(size_t)(y * 2) * w + x * 2], *c = a + w; q[(size_t)y * (w / 2) + x] = (a[0] | a[1] | c[0] | c[1]) ? (u8)minv(255.f, std::log2((L[a[0]] + L[a[1]] + L[c[0]] + L[c[1]]) * .25f + 1) * (255.f / 12) + .5f) : 0; } p.swap(q); }
        if (--d->faltan == 0) LOGI("luces de la noche: %d px por cara (%.1f s)", d->n, nowSeconds() - t0); });
}
void Renderer::pollLights() {
    if (!luzD_ || luzD_->faltan > 0) return; auto& d = *luzD_; const GLenum fm = gSoftGL ? GL_R8 : GL_COMPRESSED_RED_RGTC1; luces_.destroy(); luces_.createCube(d.n, fm, d.niv); glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    for (int k = 0; k < 6; k++) { size_t o = 0; for (int m = 0, w = d.n; m < d.niv; m++, w /= 2) { const size_t s = gSoftGL ? (size_t)w * w : (size_t)(w / 4) * (w / 4) * 8; if (gSoftGL) glTextureSubImage3D(luces_.id, m, 0, 0, k, w, w, 1, GL_RED, GL_UNSIGNED_BYTE, &d.px[k][o]); else glCompressedTextureSubImage3D(luces_.id, m, 0, 0, k, w, w, 1, fm, (GLsizei)s, &d.px[k][o]); o += s; } } luzD_.reset();
}
void Renderer::makeSky() {
    double t0 = nowSeconds(); const int C = cfg_.detail >= 1 ? 1024 : 512, V = cfg_.detail >= 1 ? 1024 : 512; { Texture m; mapa(m, "planetas/tierra_nubes.jpg", 4096); clima_.createCube(C, GL_RGBA8, 9); Shader& s = SL().compute("clima.cs.glsl"); s.use(); m.bind(8); glBindImageTexture(0, clima_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_RGBA8); for (int k = 0; k < 6; k++) { s.set("uCara", k); glDispatchCompute((GLuint)(C + 7) / 8, (GLuint)(C + 7) / 8, 1); glFlush(); } glMemoryBarrier(GL_ALL_BARRIER_BITS); glGenerateTextureMipmap(clima_.id); m.destroy(); } loadLights();
    { Image im; const int W = 1024, NL = 6; if (!loadImage(fs::data("planetas/nubes_detalle.jpg"), im, 1) || im.w != W || im.h != W * NL) { LOGW("falta planetas/nubes_detalle.jpg"); im.px.assign((size_t)W * W * NL, 128); } nubDet_.createArray(W, W, NL, GL_R8, Texture::mips(W)); glTextureSubImage3D(nubDet_.id, 0, 0, 0, 0, W, W, NL, GL_RED, GL_UNSIGNED_BYTE, im.px.data()); glGenerateTextureMipmap(nubDet_.id); } // detalle fino de las nubes, en rango
    via_.createCube(V, GL_R11F_G11F_B10F, 7); Shader& s = SL().compute("via.cs.glsl"); s.use(); glBindImageTexture(0, via_.id, 0, GL_TRUE, 0, GL_WRITE_ONLY, GL_R11F_G11F_B10F); const int P = 256; for (int k = 0; k < 6; k++) for (int y = 0; y < V; y += P) for (int x = 0; x < V; x += P) { s.set("uCara", k); s.set("uOrig", ivec2(x, y)); glDispatchCompute(P / 8, P / 8, 1); glFlush(); } // de a pedazos: una placa lenta no llega a pasarse del tiempo que Windows le da a cada pedido
    glMemoryBarrier(GL_ALL_BARRIER_BITS); glGenerateTextureMipmap(via_.id); via_.aniso(2); if (getenv("IGNIS_PERF")) glFinish(); LOGI("cielo: clima y Via Lactea (%.1f s)", nowSeconds() - t0);
}

// Valores del cielo que comparten todos los sombreadores. el: altura del Sol; dip: cuanto baja el horizonte por la altura.
void Renderer::skyUb(const FrameDesc& f, double el, double dip) {
    UB& b = ub_; double g = std::fmod(f.time * 1.15e-6, TAU); if (g < 0) g += TAU; double ev = std::fmod(f.time * .0011, 2e4); if (ev < 0) ev += 2e4; bool sit = length2(f.weatherAt) > .5; if (sit || cut_ || length2(climaAt_) == 0) climaAt_ = sit ? f.weatherAt : length(f.view.pos) < body(f.body).radius + 3e4 ? normalize(f.view.pos) : dvec3(1e-3); static const float K[3] = {.6f, 1.f, 1.f}, KV[3] = {.8f, 1.6f, 1.9f}; float k = K[clampv(cfg_.stars, 0, 2)];
    b.nube = {(float)std::cos(g), (float)std::sin(g), (float)ev, .012f}; b.espacio = {k, KV[clampv(cfg_.stars, 0, 2)], f.body == EARTH ? (float)mixd(clampv(preExp_ / 150., 0., 1.), 1., smoothstep(3e4, 9e4, length(f.view.pos) - body(f.body).radius)) : 0.f, (float)smoothstep(-dip - .012, -dip + .006, el)}; b.nube.w *= maxv(.3f, minv(1.f, preExp_ / 150)); /* con el ojo acostumbrado a los faros o a las llamas, las ciudades lejanas, la aurora y el cielo de noche no se ven */ b.local = vec4(vec3(climaAt_), (float)(std::pow(clampv((double)f.clouds, 0., 1.), 1.55) + clampv((double)f.clouds - 1, 0., 1.))); /* mas de 1: el cielo se cierra del todo (lluvia, tormenta) */
    double obj = 1.05, alt = length(f.view.pos) - body(f.body).radius; if (f.body == EARTH && alt < 2e5) { auto& T = Terrain::get(); dvec3 d = normalize(f.view.pos); dmat3 M = enuBasis(d); double h = 0; for (int i = 0; i < 7; i++) { double an = i * TAU / 6, q = i < 6 ? 9e3 / 6.371e6 : 0; h = maxv(h, T.height(EARTH, normalize(d + M * dvec3(std::cos(an) * q, std::sin(an) * q, 0)), 1500)); } obj = 1.05 + clampv(h / 1000, 0., 5.); }
    baseN_ = cut_ ? obj : mixd(baseN_, obj, 1 - std::exp(-f.dt / 9)); b.capa = {(float)baseN_, (float)smoothstep(2.5e4, 9e4, alt), f.body == EARTH ? (float)(.70 * smoothstep(2e2, 5e3, alt)) : 0.f, f.body == EARTH ? (float)(.85 * smoothstep(1.2e4, 4.5e4, alt)) : 0.f};   // sobre una meseta las nubes van mas altas
}

// ---------- Nubes, aurora y brillo del aire ----------
void Renderer::clouds(const FrameDesc& f, Targets& t) {
    t.hayNubes = false; if (f.body != EARTH || f.interior || !t.full || cfg_.clouds < 0) { t.memNubes = false; return; } static const int N[4] = {0, 26, 48, 84}; const int n = N[clampv(cfg_.clouds, 0, 3)]; glDisable(GL_DEPTH_TEST); glDisable(GL_BLEND); t.depthCp.bind(12); clima_.bind(14); noise_.bind(15); irr_.bind(18); nubDet_.bind(30);
    { Shader& s = SL().gfx("tri.vs.glsl", "nubes.fs.glsl"); s.use(); s.set("uPasos", n); t.cloudF.bind(); drawFullscreen(); }
    { const int a = t.ch, b = 1 - a; Shader& m = SL().gfx("tri.vs.glsl", "nubestemp.fs.glsl"); m.use(); m.set("uCorte", cut_ || !t.memNubes ? 1.f : 0.f); t.cloud.bind(8); t.cloudD.bind(9); t.cloudA.bind(10); t.cloudH[a].bind(11); t.cloudHD[a].bind(13); t.cloudHA[a].bind(14); t.cloudHF[b].bind(); drawFullscreen(); t.ch = b; t.memNubes = true; }
    Shader& c = SL().gfx("tri.vs.glsl", "nubescomp.fs.glsl"); c.use(); t.cloudH[t.ch].bind(8); t.cloudHA[t.ch].bind(10); clima_.bind(14); t.light.bind(); glEnable(GL_BLEND); glBlendFuncSeparate(GL_ONE, GL_SRC_ALPHA, GL_ZERO, GL_ONE); drawFullscreen(); glDisable(GL_BLEND); t.hayNubes = true;
}

// ---------- Destello del Sol en la lente ----------
void Renderer::glare(const FrameDesc& f, Targets& t) { // se suma al primer nivel del brillo: es suave y no entra en la historia del antialias
    if (f.interior || !f.bodies || t.bloom.empty()) return; const View& V = f.view; vec4 q = ub_.vpn * vec4(vec3(f.sun), 0.f); if (q.w <= .02f) return; vec2 p(q.x / q.w * .5f + .5f, q.y / q.w * .5f + .5f); if (p.x < -.35f || p.x > 1.35f || p.y < -.35f || p.y > 1.35f) return; (void)V;
    Shader& s = SL().gfx("destello.vs.glsl", "destello.fs.glsl"); s.use(); s.set("uPos", p); s.set("uNub", t.hayNubes ? 1.f : 0.f); t.depthCp.bind(12); t.cloudH[t.ch].bind(9); t.bloomF[0].bind(); glDisable(GL_DEPTH_TEST); glEnable(GL_BLEND); glBlendFunc(GL_ONE, GL_ONE); drawFullscreen(); glDisable(GL_BLEND);
}

} // namespace ig

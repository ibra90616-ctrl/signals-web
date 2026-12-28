#include "gfx/terrainview.h"
#include "gfx/mesh.h"
#include "sim/mundo.h"

namespace ig {

static double warp(double a) { return std::tan(a * PI / 4); }

void TerrainView::init(int slots, int) {
    slots_ = slots; vb_.create((size_t)slots * V * sizeof(TV)); freeSlots_.clear(); for (int i = slots - 1; i >= 0; i--) freeSlots_.push_back(i);
    std::vector<u32> ix; int W = N + 1; for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) { u32 a = (u32)(j * W + i), b = a + 1, c = a + (u32)W, d = c + 1; if ((i ^ j) & 1) { u32 q[6] = {a, b, d, a, d, c}; ix.insert(ix.end(), q, q + 6); } else { u32 q[6] = {a, b, c, b, d, c}; ix.insert(ix.end(), q, q + 6); } }
    int base = W * W; for (int e = 0; e < 4; e++) for (int i = 0; i < N; i++) { auto edge = [&](int k) { return (u32)(e == 0 ? k : e == 1 ? N * W + k : e == 2 ? k * W : k * W + N); }; u32 a = edge(i), b = edge(i + 1), c = (u32)(base + e * W + i), d = c + 1; u32 q[12] = {a, c, b, b, c, d, a, b, c, b, d, c}; ix.insert(ix.end(), q, q + 12); }
    idxCount_ = (int)ix.size(); ib_.create(ix.size() * 4, ix.data()); std::vector<u32> id(4096); for (u32 i = 0; i < id.size(); i++) id[i] = i; ids_.create(id.size() * 4, id.data());
    glCreateVertexArrays(1, &vao_); glVertexArrayVertexBuffer(vao_, 0, vb_.id, 0, sizeof(TV)); glVertexArrayVertexBuffer(vao_, 1, ids_.id, 0, 4); glVertexArrayBindingDivisor(vao_, 1, 1); glVertexArrayElementBuffer(vao_, ib_.id);
    auto at = [&](GLuint i, int n, GLenum t, bool nm, size_t off) { glEnableVertexArrayAttrib(vao_, i); glVertexArrayAttribFormat(vao_, i, n, t, nm, (GLuint)off); glVertexArrayAttribBinding(vao_, i, 0); };
    at(0, 3, GL_FLOAT, false, offsetof(TV, pos)); at(1, 1, GL_FLOAT, false, offsetof(TV, dh)); at(2, 2, GL_SHORT, true, offsetof(TV, n)); at(3, 2, GL_SHORT, true, offsetof(TV, nc)); glEnableVertexArrayAttrib(vao_, 4); glVertexArrayAttribIFormat(vao_, 4, 4, GL_UNSIGNED_BYTE, offsetof(TV, i)); glVertexArrayAttribBinding(vao_, 4, 0); at(5, 2, GL_HALF_FLOAT, false, offsetof(TV, agua));
    glEnableVertexArrayAttrib(vao_, 6); glVertexArrayAttribIFormat(vao_, 6, 1, GL_UNSIGNED_INT, 0); glVertexArrayAttribBinding(vao_, 6, 1);
}
void TerrainView::destroy() { det_.destroy(); zon_.destroy(); fot_.destroy(); while (inFlight_ > 0) std::this_thread::sleep_for(std::chrono::milliseconds(2)); vb_.destroy(); ib_.destroy(); inst_.destroy(); ids_.destroy(); cmd_.destroy(); color_.destroy(); tmp_.destroy(); if (vao_) glDeleteVertexArrays(1, &vao_); vao_ = 0; }

void TerrainView::cupo(int n) { if (n == slots_ || !vao_) return; const BodyId b = body_; while (inFlight_ > 0) std::this_thread::sleep_for(std::chrono::milliseconds(1)); slots_ = n; vb_.destroy(); vb_.create((size_t)n * V * sizeof(TV)); glVertexArrayVertexBuffer(vao_, 0, vb_.id, 0, sizeof(TV)); body_ = NO_BODY; fit_ = 1; setBody(b); }
void TerrainView::setBody(BodyId b) {
    if (b == body_) return; body_ = b; gen_++; { std::lock_guard<std::mutex> g(m_); done_.clear(); } nodes_.clear(); vis_.clear(); freeSlots_.clear(); for (int i = slots_ - 1; i >= 0; i--) freeSlots_.push_back(i); colorOk_ = false;
    if (b == SUN || b == NO_BODY) return; Terrain::get().load(b); double arc = ig::body(b).radius * PI / 2; maxLevel_ = 0; while (arc / (1 << maxLevel_) / N > 0.62) maxLevel_++;
    for (int f = 0; f < 6; f++) { Node n; n.face = f; n.level = n.x = n.y = 0; nodes_.push_back(n); } for (int f = 0; f < 6; f++) { Node& n = nodes_[(size_t)f]; n.size = arc; n.center = Terrain::dirOf(f, 0, 0) * ig::body(b).radius; n.radius = arc * 0.75; } loadColor(b);
}

TerrainView::Ready TerrainView::build(BodyId b, Node nd, int id, u32 gen) {
    const Terrain& T = Terrain::get(); Ready r; r.node = id; r.gen = gen; double R = ig::body(b).radius, inv = 2.0 / (1 << nd.level), a0 = -1 + nd.x * inv, b0 = -1 + nd.y * inv, st = inv / N, sp = nd.size / N; const int W = N + 1, G = N + 3;
    std::vector<dvec3> P((size_t)G * G), D((size_t)G * G); std::vector<double> H((size_t)G * G), As((size_t)G * G); std::vector<float> wa, wd; std::vector<u8> wx, pg((size_t)G * G, 0); double hmin = 1e9, hmax = -1e9; bool earth = b == EARTH; if (earth) { wa.assign((size_t)G * G, -2.f); wd.assign((size_t)G * G, -100.f); wx.assign((size_t)G * G, 0); }
    // El mar se dibuja a su nivel y se guarda cuanto hay hasta el fondo; en tierra, el alto del suelo con signo: la orilla cruza el triangulo por donde toca y no por los vertices. Los lagos quedan a la altura del relieve
    auto mar = [&](const dvec3& d, double h, size_t k) { if (h > 4) return h; CostaM c; const double nv = h < 0 ? nivelMar(d) : 0, hr = h - nv; float a = -2, x = -100; u8 q = 0; if (Mundo::get().costa(d, c)) { if (!c.mar) { if (k != ~(size_t)0) { wa[k] = a; wd[k] = x; } return h; } a = (float)-minv(hr, 2.); x = (float)(c.m >= 79 ? maxv(80., minv(std::pow(maxv(-hr, 0.) / .085, 1.5), 400.)) : c.m); q = (u8)clampv((int)std::lround(c.mueve * 254), 3, 254); if (hr < 0 && c.m > -4) h = nv; } else if (hr < 0 && T.water(d) > .25) { a = (float)-hr; x = (float)minv(std::pow(-hr / .085, 1.5), 400.); q = 255; h = nv; } else if (hr >= 0) { a = (float)-minv(hr, 2.); x = (float)(-hr / .1); q = 255; }
        if (k != ~(size_t)0) { wa[k] = minv(a, 200.f); wd[k] = x; wx[k] = q; } return h; };
    // Murallones y muelles: los vertices que quedan a menos de una celda de la pared se corren hasta ella, unos arriba y otros abajo, y asi la pared sale a pique en vez de una rampa. 1: corrido; 2: cerca (ahi la normal es la del piso)
    auto pega = [&](dvec3& d) -> u8 { CostaM c; const Mundo& M = Mundo::get(); if (!M.costa(d, c) || c.muro > 1e8) return 0; const double m0 = c.muro, am = std::fabs(m0), me = m0 > 0 ? .06 : -.06; if (am > 3.6 * sp + .5) return 0; if (am > 1.38 * sp) return 2; const dmat3 E = enuBasis(d); dvec3 p = d; double m = m0; for (int v = 0; v < 3; v++) { double g[2]; for (int a = 0; a < 2; a++) { CostaM u, w; if (!M.costa(normalize(p * R + E.c[a] * 1.3), u) || !M.costa(normalize(p * R - E.c[a] * 1.3), w) || u.muro > 1e8 || w.muro > 1e8) return 2; g[a] = u.muro - w.muro; } const double l = std::hypot(g[0], g[1]); if (l < 1e-3) return 2; p = normalize(p * R + (E.c[0] * g[0] + E.c[1] * g[1]) * ((me - m) / l)); if (!M.costa(p, c) || c.muro > 1e8) return 2; m = c.muro; if (std::fabs(m - me) < .02) break; } if (std::fabs(m - me) > .35 || (m > 0) != (m0 > 0)) return 2; d = p; return 1; };
    dvec3 cd = Terrain::dirOf(nd.face, warp(a0 + inv / 2), warp(b0 + inv / 2));
    for (int j = 0; j < G; j++) for (int i = 0; i < G; i++) { size_t k = (size_t)j * G + i; dvec3 d = Terrain::dirOf(nd.face, warp(a0 + (i - 1) * st), warp(b0 + (j - 1) * st)); if (earth && sp < 9) pg[k] = pega(d); double h = T.height(b, d, sp, &As[k]); if (earth) h = mar(d, h, k); if (CostaM c; pg[k] == 1 && Mundo::get().costa(d, c) && c.muro < 0) { wa[k] = -8; wd[k] = (float)c.m; wx[k] = c.mar || c.m > -15.9 ? (u8)clampv((int)std::lround(c.mueve * 254), 3, 254) : (u8)(c.alto > 1.2f); } /* -8: canto de una pared. De rio, sin oleaje: 1 si es un murallon, 0 si es la barranca de tierra del campo */ D[k] = d; H[k] = h; P[k] = d * (R + h); if (i > 0 && j > 0 && i <= W && j <= W) { hmin = minv(hmin, h); hmax = maxv(hmax, h); } }
    // Malla del nivel padre para el morfado
    const int M = N / 2 + 3; std::vector<dvec3> C((size_t)M * M); for (int j = 0; j < M; j++) for (int i = 0; i < M; i++) { size_t k = (size_t)(1 + (j - 1) * 2 + 0) * G + (size_t)(1 + (i - 1) * 2); dvec3 d; int gi = 1 + (i - 1) * 2, gj = 1 + (j - 1) * 2; if (gi >= 0 && gj >= 0 && gi < G && gj < G) d = D[k]; else d = Terrain::dirOf(nd.face, warp(a0 + (gi - 1) * st), warp(b0 + (gj - 1) * st)); double h = nd.level ? T.height(b, d, sp * 2) : T.height(b, d, sp); if (earth) h = mar(d, h, ~(size_t)0); C[(size_t)j * M + i] = d * (R + h); }
    double hc = T.height(b, cd, sp); r.center = cd * (R + hc); r.alt = hc; r.hmin = hmin; r.hmax = hmax; r.v.resize(V); double rad = 0; double sk = maxv(sp * 3.0, nd.size * 0.012 + (hmax - hmin) * 0.06);
    // el orden de cara (s,t) puede quedar zurdo: se corrige la normal con la direccion radial
    for (int j = 0; j < W; j++) for (int i = 0; i < W; i++) {
        size_t k = (size_t)(j + 1) * G + (i + 1); TV& v = r.v[(size_t)j * W + i]; dvec3 p = P[k] - r.center; v.pos = vec3(p); rad = maxv(rad, length(p)); dvec3 n = normalize(cross(P[k + 1] - P[k - 1], P[k + G] - P[k - G])); if (dot(n, D[k]) < 0) n = -n; v.n = octEncode(vec3(n));
        int ci = i / 2 + 1, cj = j / 2 + 1; auto c = [&](int x, int y) -> const dvec3& { return C[(size_t)y * M + x]; }; dvec3 q; if (!(i & 1) && !(j & 1)) q = c(ci, cj); else if ((i & 1) && !(j & 1)) q = (c(ci, cj) + c(ci + 1, cj)) * 0.5; else if (!(i & 1)) q = (c(ci, cj) + c(ci, cj + 1)) * 0.5; else q = (((i / 2) ^ (j / 2)) & 1) ? (c(ci, cj) + c(ci + 1, cj + 1)) * 0.5 : (c(ci + 1, cj) + c(ci, cj + 1)) * 0.5;
        v.dh = (float)(dot(q, D[k]) - (R + H[k])); int x0 = maxv(ci - 1, 0), x1 = minv(ci + 1, M - 1), y0 = maxv(cj - 1, 0), y1 = minv(cj + 1, M - 1); dvec3 m = normalize(cross(c(x1, cj) - c(x0, cj), c(ci, y1) - c(ci, y0))); if (dot(m, D[k]) < 0) m = -m; v.nc = octEncode(vec3(m)); v.i = (u8)i; v.j = (u8)j; v.asp = (u8)std::lround(std::sqrt(clampv(As[k] / 4000, 0., 1.)) * 255); v.mueve = earth ? wx[k] : 0; v.agua[0] = mediaF(earth ? wa[k] : -2.f); v.agua[1] = mediaF(earth ? wd[k] : -100.f); if (pg[k]) { v.n = v.nc = octEncode(vec3(D[k])); v.dh = 0; }
    }
    for (int e = 0; e < 4; e++) for (int i = 0; i < W; i++) { int k = e == 0 ? i : e == 1 ? N * W + i : e == 2 ? i * W : i * W + N; TV v = r.v[(size_t)k]; v.pos = v.pos - vec3(D[(size_t)(v.j + 1) * G + v.i + 1] * sk); r.v[(size_t)(W * W + e * W + i)] = v; }
    r.radius = rad + sk; return r;
}
void TerrainView::request(int n) {
    Node& nd = nodes_[(size_t)n]; if (nd.state == 2) nd.rehace = true; else nd.state = 1; nd.mal = false; nd.serie++; inFlight_++; Node cp = nd; u32 g = gen_; BodyId b = body_;
    Jobs::get().push([this, cp, n, g, b] { if (g == gen_) { Ready r = build(b, cp, n, g); r.serie = cp.serie; std::lock_guard<std::mutex> l(m_); done_.push_back(std::move(r)); } inFlight_--; });
}
void TerrainView::pollUploads(int maxN) {
    std::vector<Ready> t; { std::lock_guard<std::mutex> l(m_); while (!done_.empty() && (int)t.size() < maxN) { t.push_back(std::move(done_.back())); done_.pop_back(); } }
    for (auto& r : t) { if (r.gen != gen_ || r.serie != nodes_[(size_t)r.node].serie) continue; const bool otra = nodes_[(size_t)r.node].slot >= 0; if (!otra && freeSlots_.empty()) evict(); Node& nd = nodes_[(size_t)r.node]; nd.rehace = false; if (!otra) { if (freeSlots_.empty()) { nd.state = 0; full_ = true; continue; } nd.slot = freeSlots_.back(); freeSlots_.pop_back(); } vb_.update((size_t)nd.slot * V * sizeof(TV), V * sizeof(TV), r.v.data()); nd.center = r.center; nd.radius = r.radius; nd.hmin = r.hmin; nd.hmax = r.hmax; nd.alt = r.alt; nd.state = 2; nd.used = frame_;
        nd.up = normalize(nd.center); double inv = 2.0 / (1 << nd.level), a = -1 + nd.x * inv, b = -1 + nd.y * inv; dvec3 p = Terrain::dirOf(nd.face, warp(a + inv * 0.5), warp(b + inv * 0.5)), q = Terrain::dirOf(nd.face, warp(a + inv * 0.5 + 1e-5), warp(b + inv * 0.5)); nd.ex = normalize(q - p); double arc = ig::body(body_).radius * PI / 4; nd.uvx = std::fmod((a + 1) * arc, 1024.0); nd.uvy = std::fmod((b + 1) * arc, 1024.0); }
    if (colorState_ == 2 && !colorOk_ && !colorData_.empty()) { // color del planeta listo
        const int S = colorN_, lv = Texture::mips(S) - 2; const GLenum fm = gSoftGL ? GL_SRGB8_ALPHA8 : GL_COMPRESSED_SRGB_ALPHA_BPTC_UNORM; color_.createCube(S, fm, lv); color_.aniso(gSoftGL ? 1 : 8);
        for (int f = 0; f < 6; f++) { size_t off = 0; for (int m = 0, w = S; m < lv; m++, w /= 2) { const size_t sz = (size_t)(w / 4) * (w / 4) * (gSoftGL ? 64 : 16); const u8* p = &colorData_[(size_t)f][off]; if (gSoftGL) glTextureSubImage3D(color_.id, m, 0, 0, f, w, w, 1, GL_RGBA, GL_UNSIGNED_BYTE, p); else glCompressedTextureSubImage3D(color_.id, m, 0, 0, f, w, w, 1, fm, (GLsizei)sz, p); off += sz; } }
        colorData_.clear(); colorOk_ = true; colorState_ = 0;
    }
}
void TerrainView::evict() { // libera las mallas menos usadas que no esten a la vista
    std::vector<std::pair<u64, int>> c; for (size_t i = 0; i < nodes_.size(); i++) if (nodes_[i].slot >= 0 && nodes_[i].used + 2 < frame_ && nodes_[i].level > 0) c.push_back({nodes_[i].used, (int)i}); size_t k = minv<size_t>(c.size(), 48); std::partial_sort(c.begin(), c.begin() + (long)k, c.end()); for (size_t i = 0; i < k; i++) { Node& n = nodes_[(size_t)c[i].second]; freeSlots_.push_back(n.slot); n.slot = -1; n.state = 0; n.mal = n.rehace = false; n.serie++; }
}
void TerrainView::split(int n) { if (nodes_[(size_t)n].child >= 0) return; int c = (int)nodes_.size(); Node p = nodes_[(size_t)n]; double R = ig::body(body_).radius; for (int i = 0; i < 4; i++) { Node q; q.face = p.face; q.level = p.level + 1; q.x = p.x * 2 + (i & 1); q.y = p.y * 2 + (i >> 1); q.size = p.size / 2; double inv = 2.0 / (1 << q.level); q.center = Terrain::dirOf(q.face, warp(-1 + (q.x + 0.5) * inv), warp(-1 + (q.y + 0.5) * inv)) * (R + p.alt); q.radius = q.size * 0.8 + (p.hmax - p.hmin) * 0.5; q.alt = p.alt; q.hmin = p.hmin; q.hmax = p.hmax; nodes_.push_back(q); } nodes_[(size_t)n].child = c; }
void TerrainView::select(int n, const dvec3& cam, std::vector<std::pair<double, int>>& want) {
    Node& nd = nodes_[(size_t)n]; nd.used = frame_; double d = maxv(0.0, length(cam - nd.center) - nd.radius); double R = ig::body(body_).radius, Rm = R + minv(0.0, nd.hmin); // horizonte
    double cl = length(cam); if (cl > Rm && nd.level > 1) { double an = std::acos(clampv(dot(cam, nd.center) / (cl * length(nd.center)), -1.0, 1.0)) - nd.radius / R * 1.1; if (an > std::acos(Rm / cl) + std::acos(clampv(Rm / (R + maxv(nd.hmax, 1.0) + 50), 0.0, 1.0)) + 0.002) { if (nd.state != 2) { if (nd.state == 0) want.push_back({1e9 + d, n}); } return; } }
    if (nd.state != 2) { if (nd.state == 0) want.push_back({nd.level * 1.0 + (nd.level ? d / nd.size : 0) * 0.01, n}); return; }
    double kk = k_; if (d > 0 && cone_ < PI) { dvec3 q = nd.center - cam; double l = length(q); if (std::acos(clampv(dot(q, fwd_) / l, -1.0, 1.0)) - std::asin(minv(1.0, nd.radius / l)) > cone_) kk *= .42; }
    bool sp = nd.level < maxLevel_ && d < nd.size * kk; if (sp) { split(n); int c = nodes_[(size_t)n].child; bool ok = true; for (int i = 0; i < 4; i++) { Node& q = nodes_[(size_t)(c + i)]; q.used = frame_; if (q.state != 2) { ok = false; if (q.state == 0) want.push_back({maxv(0.0, length(cam - q.center) - q.radius) / q.size + q.level * 0.02, c + i}); } } if (ok) { for (int i = 0; i < 4; i++) select(c + i, cam, want); return; } }
    vis_.push_back(n); const Node& ya = nodes_[(size_t)n]; if (ya.mal && !ya.rehace) malos_.push_back(n);   // no con nd: split agranda la lista y puede mudarla
}
void TerrainView::cambios() { // que trozos hay que rehacer porque llego (o se fue) un pedazo del mundo real
    auto& M = Mundo::get(); const u32 v = M.version(); if (v == verM_) return; std::vector<Mundo::Cambio> c; M.cambios(verM_, c); verM_ = v; if (c.empty()) return; const double R = ig::body(EARTH).radius; for (auto& n : nodes_) { if (!n.state || n.size > 60000) continue; const dvec3 d = normalize(n.center); for (auto& q : c) { if (q.color) continue; const double x = length(d - q.dir) * R, r = n.size * .75; if (x - r < q.r1 && x + r > q.r0) { n.mal = true; break; } } }
}
void TerrainView::update(const dvec3& cam, const dvec3& fwd, double cone, double k, bool wait) {
    if (body_ == NO_BODY || body_ == SUN) return;
    fwd_ = fwd; cone_ = cone; frame_++; if (body_ == EARTH) { det_.poll(wait); zon_.poll(wait); cambios(); }
    if (nodes_.size() > 60000) { // poda ocasional del arbol
        while (inFlight_ > 0) std::this_thread::sleep_for(std::chrono::milliseconds(1));
        { std::lock_guard<std::mutex> l(m_); done_.clear(); }
        gen_++; std::vector<Node> old; old.swap(nodes_); freeSlots_.clear(); for (int i = slots_ - 1; i >= 0; i--) freeSlots_.push_back(i);
        for (int f = 0; f < 6; f++) { Node q = old[(size_t)f]; q.child = -1; q.state = 0; q.slot = -1; nodes_.push_back(q); }
        wait = true;
    }
    double t0 = nowSeconds(); bool prisa = false; // recien cargado o tras un salto grande: lo que hay bajo la camara es demasiado grueso (la costa saldria como mar) y se espera al detalle minimo de la zona
    for (int it = 0; it < (wait || prisa ? 400 : 1); it++) {
        k_ = k * fit_ * (prisa ? .55 : 1.); full_ = false; pollUploads(wait ? 100000 : 10); vis_.clear(); malos_.clear();
        std::vector<std::pair<double, int>> want; for (int f = 0; f < 6; f++) select(f, cam, want);
        if (!wait && (it == 0 || prisa)) { bool g = coarse(cam); if (g && !prisa) { prisa = true; k_ = k * fit_ * .55; vis_.clear(); malos_.clear(); want.clear(); for (int f = 0; f < 6; f++) select(f, cam, want); } else if (!g && prisa) { LOGI("terreno: detalle minimo listo en %.2f s (%d trozos)", nowSeconds() - t0, (int)vis_.size()); break; } }
        size_t need = 0; for (auto& w : want) need += w.first < 1e8;
        if (need > freeSlots_.size()) evict();
        if (full_ || need > freeSlots_.size() + (wait || prisa ? 0u : 24u)) { // no entra: menos detalle en vez de generar y tirar sin parar
            fit_ = maxv(.2, fit_ * (wait || prisa ? .86 : .985)); if (wait || prisa) { frame_ += 4; continue; }
        } else if (!wait && fit_ < 1 && freeSlots_.size() > (size_t)slots_ / 6) fit_ = minv(1.0, fit_ * 1.003);
        std::sort(want.begin(), want.end()); int room = wait || prisa ? 100000 : maxv(0, Jobs::get().threads() * 3 - inFlight_.load());
        for (auto& w : want) { if (room-- <= 0) break; if (w.first > 1e8 && (wait || prisa)) continue; request(w.second); }
        if (room > 0 && !malos_.empty()) { std::vector<std::pair<double, int>> m; for (int n : malos_) m.push_back({length(nodes_[(size_t)n].center - cam) - nodes_[(size_t)n].radius, n}); std::sort(m.begin(), m.end()); for (auto& w : m) { if (room-- <= 0) break; request(w.second); } }
        if (!wait && !prisa) break;
        while (inFlight_ > 0) std::this_thread::sleep_for(std::chrono::microseconds(300));
        if (prisa) { pollUploads(100000); continue; }
        if (!need && done_.empty() && malos_.empty() && (colorOk_ || colorState_ == 0)) break;
    }
}
bool TerrainView::coarse(const dvec3& cam) const { // el trozo que se dibuja bajo la camara tiene celdas enormes para la altura a la que esta
    double s, t, cl = length(cam); int f = Terrain::face(cam / cl, s, t); double a = std::atan(s) * (4 / PI), b = std::atan(t) * (4 / PI); for (int n : vis_) { const Node& q = nodes_[(size_t)n]; if (q.face != f) continue; int m = 1 << q.level; if (minv(m - 1, (int)((a + 1) * .5 * m)) != q.x || minv(m - 1, (int)((b + 1) * .5 * m)) != q.y) continue; return q.level < maxLevel_ && q.size / N > maxv(45.0, .12 * (cl - ig::body(body_).radius - q.alt)); } return true;
}
void TerrainView::prepare(const dvec3& cam) {
    struct Ch { vec4 p, uv, up, ex; }; std::vector<Ch> c; c.reserve(vis_.size()); sph_.clear();
    for (int n : vis_) { const Node& q = nodes_[(size_t)n]; vec3 o(q.center - cam); float s = (float)q.size; c.push_back({vec4(o, s), vec4((float)q.uvx, (float)q.uvy, (float)(1.5 * k_ * q.size), (float)(2.0 * k_ * q.size)), vec4(vec3(q.up), (float)q.alt), vec4(vec3(q.ex), 0)}); if (q.level == 0) { c.back().uv.z = 1e9f; c.back().uv.w = 2e9f; } sph_.push_back(vec4(o, (float)q.radius)); }
    if (!c.empty()) inst_.stream(c.data(), c.size() * sizeof(Ch));
}
void TerrainView::draw(const vec4* pl, int np) const {
    if (vis_.empty()) return; struct Cmd { u32 c, i, f; i32 bv; u32 bi; }; std::vector<Cmd> cm; for (size_t i = 0; i < vis_.size(); i++) { bool in = true; for (int k = 0; k < np && in; k++) if (dot(pl[k].xyz(), sph_[i].xyz()) + pl[k].w < -sph_[i].w) in = false; if (in) cm.push_back({(u32)idxCount_, 1, 0, nodes_[(size_t)vis_[i]].slot * V, (u32)i}); } if (cm.empty()) return;
    cmd_.stream(cm.data(), cm.size() * sizeof(Cmd)); glBindVertexArray(vao_); inst_.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glBindBuffer(GL_DRAW_INDIRECT_BUFFER, cmd_.id); glMultiDrawElementsIndirect(GL_TRIANGLES, GL_UNSIGNED_INT, nullptr, (GLsizei)cm.size(), 0);
}
void TerrainView::setLayers(Shader& s) const { // numeros de las capas de suelo dentro de la textura de materiales
    static const char* N[16] = {"roca", "regolito", "marte_piedra", "marte_suelo", "arena", "grava", "laterita", "nieve", "pasto", "pasto_seco", "pasto_tierra", "acantilado", "playa", "roca_basalto", "hojarasca", ""}; static float L[16]; static size_t cnt = 0; auto& l = MeshLib::get().layers;
    if (cnt != l.size()) { cnt = l.size(); for (int i = 0; i < 16; i++) { L[i] = 0; bool ok = !*N[i]; for (size_t k = 0; k < l.size(); k++) if (l[k] == N[i]) { L[i] = (float)k; ok = true; } if (!ok) LOGW("falta la capa de suelo %s", N[i]); } }
    vec4 v[4]; for (int i = 0; i < 4; i++) v[i] = {L[i * 4], L[i * 4 + 1], L[i * 4 + 2], L[i * 4 + 3]}; s.set("uCapas", v, 4);
}
void TerrainView::bindColor(int unit) const { // mientras se descomprime el mapa, el color medio del cuerpo
    if (colorOk_) { color_.bind(unit); return; } static const u8 M[BODY_COUNT][3] = {{255, 255, 255}, {92, 96, 78}, {97, 95, 92}, {160, 112, 76}, {96, 91, 85}, {92, 87, 82}}; if (!tmp_.id) tmp_.createCube(1, GL_SRGB8_ALPHA8); u8 p[24]; for (int i = 0; i < 24; i++) p[i] = i % 4 == 3 ? 255 : M[clampv((int)body_, 0, BODY_COUNT - 1)][i % 4]; glTextureSubImage3D(tmp_.id, 0, 0, 0, 0, 1, 1, 6, GL_RGBA, GL_UNSIGNED_BYTE, p); tmp_.bind(unit);
}
// Color de los planetas: <cuerpo>_c.igf (seis caras). La Tierra lleva ademas el agua en el cuarto canal, para que la costa salga punto por punto. Comprimido para la placa (BC7) queda guardado en la carpeta del usuario; si el mapa cambia se rehace solo.
bool planetFace(BodyId b, int f, int n, Image& im) { // una cara achicada a n x n, para los astros vistos de lejos
    std::vector<u8> s; Fotos F; if (!fs::read(fs::data(strf("planetas/%s_c.igf", body(b).key)), s) || !leeFotos(s, F, f, n) || F.canales < 3) return false; im.w = im.h = F.n; im.n = 4; im.px.resize((size_t)F.n * F.n * 4); for (size_t i = 0; i < (size_t)F.n * F.n; i++) { memcpy(&im.px[i * 4], &F.px[i * (size_t)F.canales], 3); im.px[i * 4 + 3] = 255; } return true;
}
void TerrainView::loadColor(BodyId b) {
    while (colorState_ == 1) std::this_thread::sleep_for(std::chrono::milliseconds(2)); colorState_ = 1; colorData_.assign(6, {}); avgN_ = 512; avg_.assign((size_t)6 * avgN_ * avgN_ * 3, 128); std::string key = ig::body(b).key; double t0 = nowSeconds();
    struct Src { std::vector<u8> c, w; u64 fir = 14695981039346656037ull; std::atomic<int> left{6}; bool mal = false; }; auto s = std::make_shared<Src>(); u32 N = 0; if (fs::read(fs::data("planetas/" + key + "_c.igf"), s->c) && s->c.size() > 16) memcpy(&N, &s->c[4], 4); if (N < 1024 || N > 8192 || (N & (N - 1))) { LOGE("falta planetas/%s_c.igf", key.c_str()); s->mal = true; N = 1024; }
    if (b == EARTH && !fs::read(fs::data("planetas/tierra_agua.igf"), s->w)) s->w.clear(); for (auto* v : {&s->c, &s->w}) for (u8 x : *v) s->fir = (s->fir ^ x) * 1099511628211ull; colorN_ = (int)N; colorW_ = !s->w.empty();
    for (int f = 0; f < 6; f++) Jobs::get().push([this, f, key, s, t0, S = (int)N, bb = b] {
        const int lv = Texture::mips(S) - 2, A = avgN_; const size_t bp = gSoftGL ? 64 : 16, an = (size_t)A * A * 3; size_t want = 0; for (int m = 0, w = S; m < lv; m++, w /= 2) want += (size_t)(w / 4) * (w / 4) * bp; auto& o = colorData_[(size_t)f]; const std::string cf = fs::userDir().empty() ? "" : fs::userDir() + strf(gSoftGL ? "cache/%s_c%d_v4s.bc" : "cache/%s_c%d_v4.bc", key.c_str(), f);
        if (!cf.empty() && fs::read(cf, o) && o.size() == want + an + 8 && !memcmp(&o[want + an], &s->fir, 8)) memcpy(&avg_[(size_t)f * an], &o[want], an);
        else {
            o.clear(); std::vector<u8> px((size_t)S * S * 4, 110); Fotos F; if (!s->mal && leeFotos(s->c, F, f) && F.canales >= 3) for (size_t i = 0; i < (size_t)S * S; i++) { memcpy(&px[i * 4], &F.px[i * (size_t)F.canales], 3); px[i * 4 + 3] = 0; } if (colorW_ && leeFotos(s->w, F, f) && F.n == S && F.canales == 1) for (size_t i = 0; i < (size_t)S * S; i++) px[i * 4 + 3] = F.px[i]; F = {};
            for (int m = 0, w = S; m < lv; m++) { if (w == A) for (int i = 0; i < A * A; i++) for (int c = 0; c < 3; c++) avg_[(size_t)f * an + (size_t)i * 3 + c] = px[(size_t)i * 4 + c]; if (gSoftGL) o.insert(o.end(), px.begin(), px.end()); else { auto bc = compressBC(px.data(), w, w, 7); o.insert(o.end(), bc.begin(), bc.end()); } if (m + 1 < lv) { px = downsample2(px.data(), w, w, true); w /= 2; } }
            o.insert(o.end(), avg_.begin() + (long)((size_t)f * an), avg_.begin() + (long)((size_t)(f + 1) * an)); for (int i = 0; i < 8; i++) o.push_back((u8)(s->fir >> (8 * i))); if (!cf.empty() && !s->mal) { fs::writeAtomic(cf, o.data(), o.size()); for (int v = 1; v < 4; v++) { std::string old = fs::userDir() + strf("cache/%s_c%d_v%d.bc", key.c_str(), f, v); if (fs::exists(old)) fs::remove(old); } }
        }
        if (--s->left == 0) { Terrain::get().setColor(bb, avgN_, avg_); LOGI("color de %s: %d px por cara (%.1f s)", key.c_str(), S, nowSeconds() - t0); colorState_ = 2; } });
}
vec3 TerrainView::averageColor(const dvec3& dir) const { vec3 c(0.2f); if (body_ > SUN) Terrain::get().color(body_, dir, c); return c; }

} // namespace ig

#include "gfx/hierba.h"
#include "gfx/render.h"
#include "sim/terrain.h"
#include "sim/dispersion.h"
#include "sim/mundo.h"

namespace ig {

// Por nivel de detalle de las opciones: lado de los cuadros de 1024 hojas y desde donde hasta donde llega cada tanda (m)
struct Tanda { float l, r0, r1; }; static const Tanda TA[4][3] = {{{2.0f, 0, 6}, {4.6f, 4.6f, 16}, {0, 0, 0}}, {{1.5f, 0, 7}, {3.4f, 5.4f, 21}, {7.2f, 16, 42}}, {{1.2f, 0, 8}, {2.6f, 6.2f, 26}, {5.6f, 20, 66}}, {{1.0f, 0, 10}, {2.1f, 7.8f, 32}, {4.6f, 25, 70}}};
constexpr double PASO = 8; // cada cuanto se mide la altura del suelo para saber que cuadros se ven

void Hierba::crea() {
    if (z_.id) return; z_.create2D(M, M, GL_DEPTH_COMPONENT32F); for (int k = 0; k < NIV; k++) { col_[k].create2D(M, M, GL_RGBA8); alt_[k].create2D(M, M, GL_RG32F); for (Texture* t : {&col_[k], &alt_[k]}) { t->filter(GL_LINEAR, GL_LINEAR); t->wrap(GL_CLAMP_TO_EDGE); } fb_[k].create({&col_[k], &alt_[k]}, &z_); }
    for (int k = 0; k < 3; k++) { std::vector<u16> i; const int nv = VERT[k], n = nv / 2; for (int b = 0; b < POR; b++) { const int o = b * nv; auto t = [&](int a, int c, int d) { i.push_back((u16)(o + a)); i.push_back((u16)(o + c)); i.push_back((u16)(o + d)); }; for (int j = 0; j + 1 < n; j++) { t(2 * j, 2 * j + 1, 2 * j + 2); t(2 * j + 2, 2 * j + 1, 2 * j + 3); } t(2 * n - 2, 2 * n - 1, 2 * n); } ni_[k] = (int)i.size(); ib_[k].create(i.size() * 2, i.data()); glCreateVertexArrays(1, &vao_[k]); glVertexArrayElementBuffer(vao_[k], ib_[k].id); }
}
void Hierba::destroy() { for (int k = 0; k < NIV; k++) { col_[k].destroy(); alt_[k].destroy(); fb_[k].destroy(); } z_.destroy(); ob_.destroy(); obLado_ = 0; obN_ = -1; for (int k = 0; k < 3; k++) { ib_[k].destroy(); if (vao_[k]) glDeleteVertexArrays(1, &vao_[k]); vao_[k] = 0; } cb_.destroy(); zs_.clear(); apaga(); }
float Hierba::piso(int i, int j) { // altura del suelo en la grilla de 8 m, sobre el ancla
    const u64 k = (u64)(u32)i << 32 | (u32)j; auto it = zs_.find(k); if (it != zs_.end()) return it->second; const double R = body(EARTH).radius; const dvec3 q = an_ * R + B_.c[0] * (i * PASO) + B_.c[1] * (j * PASO), d = normalize(q); const float z = (float)(dot(d * (R + Terrain::get().height(EARTH, d, 4)), an_) - R); zs_[k] = z; return z;
}
void Hierba::obra(const dvec3& cam) { // la huella de lo que el juego puso sobre el suelo en el lugar mas cercano
    auto v = obras(); const Obra* o = nullptr; double d = 400; if (v) for (auto& k : *v) { const double q = length(k.o - cam) - k.half * 1.5; if (k.b == EARTH && k.n > 0 && q < d) d = q, o = &k; } if (!o) { obLado_ = 0; obN_ = -1; return; } if (obN_ == obrasVersion() && length(o->o - obO_) < 1) return; obN_ = obrasVersion(); obO_ = o->o; obB_ = o->B; ob_.destroy(); ob_.create2D(o->n, o->n, GL_R8); ob_.filter(GL_LINEAR, GL_LINEAR); ob_.wrap(GL_CLAMP_TO_EDGE); std::vector<u8> q(o->tapa); for (auto& x : q) x = x ? 255 : 0; glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTextureSubImage2D(ob_.id, 0, 0, 0, o->n, o->n, GL_RED, GL_UNSIGNED_BYTE, q.data()); glPixelStorei(GL_UNPACK_ALIGNMENT, 4); obLado_ = o->n * o->cell; obMed_ = o->half;
}
void Hierba::usaObra(Shader& s, const dvec3& cam) const { vec4 v[2] = {vec4(0, 0, 0, -9), vec4(0, 0, 0, -9)}; if (obLado_ > 0) { for (int k = 0; k < 2; k++) v[k] = vec4(vec3(obB_.c[k] * (1 / obLado_)), (float)((dot(cam - obO_, obB_.c[k]) + obMed_) / obLado_)); ob_.bind(51); } s.set("uObra", v, 2); }
void Hierba::mapas(const FrameDesc& f, int detalle, u32 ver, const Suelo& dib) {
    const dvec3 cam = f.view.pos, up = normalize(cam); const double R = body(EARTH).radius; det_ = clampv(detalle, 0, 3); fin_ = maxv(TA[det_][1].r1, TA[det_][2].r1); reloj_ += minv(f.dt, .5); const double sobre = length(cam) - R - Terrain::get().height(EARTH, up, 4); if (sobre > fin_ || sobre < -50) { apaga(); return; } crea(); on_ = true; obra(cam);
    // Los cuadros y las hojas se cuentan desde un ancla fija en el planeta; cambia recien cuando la camara esta a mas de 3 km
    if (dot(up, an_) < 1 - .5 * sqr(3000 / R) || length(an_) < .5) { an_ = up; B_ = enuBasis(up); nv_[0].ok = nv_[1].ok = false; zs_.clear(); } if (vt_ != ver || zs_.size() > 20000) { zs_.clear(); vt_ = ver; }
    for (int vez = 0; vez < (f.waitTerrain ? NIV : 1); vez++) {
        int cual = -1; double peor = 1; for (int k = 0; k < NIV; k++) { const Niv& n = nv_[k]; double p; if (!n.ok) p = 1e6 - k; else { const dvec3 w = cam - n.c; p = std::hypot(dot(w, B_.c[0]), dot(w, B_.c[1])) / (LADO[k] * .24); if (n.ver != ver) p += 3; if (!f.waitTerrain) p = maxv(p, (reloj_ - n.t) / (k ? 5. : 1.7)); if (dot(n.mira, f.view.fwd) < .75) p = maxv(p, 1.5); } if (p > peor) peor = p, cual = k; }
        if (cual < 0) return; const double H = LADO[cual], tx = 2 * H / M; const double x = std::floor(dot(cam, B_.c[0]) / tx + .5) * tx, y = std::floor(dot(cam, B_.c[1]) / tx + .5) * tx, hz = dot(up * (R + Terrain::get().height(EARTH, up, 4)), an_); Niv& n = nv_[cual]; n = {B_.c[0] * x + B_.c[1] * y + an_ * hz, f.view.fwd, reloj_, ver, true};
        const vec3 e(B_.c[0]), nn(B_.c[1]), u(B_.c[2]), o(n.c - cam); const float r = (float)H, Z = 400; mat4 v, p; v.c[0] = {e.x, nn.x, u.x, 0}; v.c[1] = {e.y, nn.y, u.y, 0}; v.c[2] = {e.z, nn.z, u.z, 0}; v.c[3] = {-dot(e, o), -dot(nn, o), -dot(u, o), 1}; p.c[0] = {1 / r, 0, 0, 0}; p.c[1] = {0, 1 / r, 0, 0}; p.c[2] = {0, 0, 1 / (2 * Z), 0}; p.c[3] = {0, 0, .5f, 1};
        const vec4 pl[4] = {vec4(e, r - dot(e, o)), vec4(-e, r + dot(e, o)), vec4(nn, r - dot(nn, o)), vec4(-nn, r + dot(nn, o))}; fb_[cual].bind(); const float c0[4] = {0, 0, 0, 0}; glDepthMask(GL_TRUE); glClearNamedFramebufferfv(fb_[cual].id, GL_COLOR, 0, c0); glClearNamedFramebufferfv(fb_[cual].id, GL_COLOR, 1, c0); glClearNamedFramebufferfv(fb_[cual].id, GL_DEPTH, 0, c0); glEnable(GL_DEPTH_TEST); glDepthFunc(GL_GREATER); glDisable(GL_BLEND); glDisable(GL_CULL_FACE); glDisable(GL_POLYGON_OFFSET_FILL); dib(p * v, pl, vec4(o, r), vec4(u, 0));
    }
}
void Hierba::draw(const FrameDesc& f, const vec4* pl, int np, double pxK) {
    hojas = 0; if (!on_ || !nv_[0].ok) return; const dvec3 cam = f.view.pos; const double R = body(EARTH).radius, cx = dot(cam, B_.c[0]), cy = dot(cam, B_.c[1]), cz = dot(cam, an_) - R; const vec3 e(B_.c[0]), n(B_.c[1]), u(B_.c[2]); cu_.clear(); int de[4] = {};
    for (int k = 0; k < 3; k++) { const Tanda& t = TA[det_][k]; de[k] = (int)cu_.size(); if (t.l <= 0) continue; const double l = t.l; const int a = (int)std::floor((cx - t.r1) / l), b = (int)std::floor((cx + t.r1) / l), c = (int)std::floor((cy - t.r1) / l), d = (int)std::floor((cy + t.r1) / l); const float m = (float)(l * .71);
        for (int j = c; j <= d; j++) for (int i = a; i <= b; i++) { const double X = (i + .5) * l, Y = (j + .5) * l; const float x = (float)(X - cx), y = (float)(Y - cy), h = std::hypot(x, y); if (h - m > t.r1) continue;
            const int gi = (int)std::floor(X / PASO), gj = (int)std::floor(Y / PASO); const float z0 = piso(gi, gj), z1 = piso(gi + 1, gj), z2 = piso(gi, gj + 1), z3 = piso(gi + 1, gj + 1), lo = minv(minv(z0, z1), minv(z2, z3)), hi = maxv(maxv(z0, z1), maxv(z2, z3)), z = (lo + hi) * .5f - (float)cz, ra = m + (hi - lo) * .5f + .9f, r = std::sqrt(h * h + z * z); if (r - ra > t.r1 || r + ra < t.r0 * .78f) continue;
            const vec3 q = e * x + n * y + u * z; bool in = true; for (int w = 0; w < np && in; w++) if (dot(pl[w].xyz(), q) + pl[w].w < -ra) in = false; if (in) cu_.push_back({(float)(i * l - cx), (float)(j * l - cy), t.l, hash3(i, j, k, 991)}); } }
    de[3] = (int)cu_.size(); hojas = de[3] * POR; if (cu_.empty()) return; cb_.stream(cu_.data(), cu_.size() * sizeof(Cua));
    Shader& s = ShaderLib::get().gfx("grama.vs.glsl", "grama.fs.glsl"); s.use(); s.set("uGe", vec4(e, (float)std::fmod(cx, 1024.))); s.set("uGn", vec4(n, (float)std::fmod(cy, 1024.))); s.set("uGu", vec4(u, 0)); vec4 mm[2]; for (int k = 0; k < NIV; k++) { const vec3 o(nv_[k].c - cam); mm[k] = vec4(dot(o, e), dot(o, n), dot(o, u), nv_[k].ok ? (float)LADO[k] : 0.f); col_[k].bind(k); alt_[k].bind(2 + k); } s.set("uGm", mm, 2); cb_.bindBase(GL_SHADER_STORAGE_BUFFER, 0);
    for (int k = 0; k < 3; k++) { const int c = de[k + 1] - de[k]; if (c <= 0) continue; const Tanda& t = TA[det_][k]; s.set("uGk", vec4((float)k, t.r0, t.r1, (float)(1 / pxK))); s.set("uGd", vec2(t.l, (float)de[k])); s.set("uNv", VERT[k]); glBindVertexArray(vao_[k]); glDrawElementsInstancedBaseVertexBaseInstance(GL_TRIANGLES, ni_[k], GL_UNSIGNED_SHORT, nullptr, c, 0, 0); }
}

} // namespace ig

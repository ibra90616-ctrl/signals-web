#include "gfx/huellas.h"
namespace ig {

void Huellas::vacia() { sig_ = n_ = nue_ = 0; for (auto& c : ci_) c.hay = false; }
void Huellas::destroy() { b_.destroy(); if (vao_) glDeleteVertexArrays(1, &vao_), vao_ = 0; vacia(); }
void Huellas::pisa(int k, const dvec3& iz, const dvec3& de, float f, int tipo) {
    if (k < 0 || k >= 128) return; Cinta& c = ci_[k]; if (f < .02f) { c.hay = false; return; } const dvec3 m = (iz + de) * .5; if (!n_ && !nue_) o_ = m; if (length(m - o_) > 30e3) { vacia(); o_ = m; } if (!c.hay || c.tipo != tipo) { c.hay = true; c.i = iz; c.d = de; c.f = f; c.tipo = tipo; c.s = 0; return; }
    const double l = length(m - (c.i + c.d) * .5); if (l < .14) { c.f = maxv(c.f, f); return; } if (l > 3.5) { c.i = iz; c.d = de; c.f = f; return; } if (q_.empty()) q_.resize(N); Q& q = q_[(size_t)sig_]; q.a = vec4(vec3(c.i - o_), c.f); q.b = vec4(vec3(c.d - o_), c.s); q.c = vec4(vec3(iz - o_), f); q.d = vec4(vec3(de - o_), (float)tipo + minv(.99f, (float)l * .25f)); if (!nue_) de_ = sig_; sig_ = (sig_ + 1) % N; nue_ = minv(nue_ + 1, N); n_ = minv(n_ + 1, N); c.i = iz; c.d = de; c.f = f; c.s = std::fmod(c.s + (float)l, 64.f);
}
void Huellas::draw(const dvec3& cam) {
    if (!n_) return; if (!b_.id) b_.create(N * sizeof(Q), nullptr, GL_DYNAMIC_DRAW), de_ = 0, nue_ = n_; if (!vao_) glCreateVertexArrays(1, &vao_);
    if (nue_) { const int a = minv(nue_, N - de_); b_.update((size_t)de_ * sizeof(Q), (size_t)a * sizeof(Q), &q_[(size_t)de_]); if (nue_ > a) b_.update(0, (size_t)(nue_ - a) * sizeof(Q), q_.data()); nue_ = 0; }
    Shader& s = ShaderLib::get().gfx("huella.vs.glsl", "huella.fs.glsl"); s.use(); s.set("uO", vec3(o_ - cam)); s.set("uSig", sig_); s.set("uTot", N); glBindVertexArray(vao_); b_.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glDrawArrays(GL_TRIANGLES, 0, n_ * 6);
}

} // namespace ig

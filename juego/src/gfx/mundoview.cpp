#include "gfx/mundoview.h"
#include "gfx/mesh.h"

namespace ig {

// Numero de cada capa de materiales que usan calles.glsl y edificio.fs.glsl (MC(i)), buscada por nombre: la lista puede cambiar de orden.
const vec4* MundoView::capas() {
    static const char* N[24] = {"asfalto_viejo", "asfalto", "hormigon", "hormigon_losas", "hormigon_arido", "grava", "pasto", "pasto_tierra", "estuco", "ladrillo", "bloque", "hormigon_pared", "chapa_corrugada", "revestimiento", "pasto_seco", "tejas", "tejas_rojas", "azulejo", "panel_solar", "terraza", "roca", "arena", "hojarasca", "tablas_viejas"}; static vec4 v[6]; static size_t cnt = 0; auto& l = MeshLib::get().layers;
    if (cnt != l.size()) { cnt = l.size(); for (int i = 0; i < 24; i++) { float q = 0; bool ok = false; for (size_t k = 0; k < l.size(); k++) if (l[k] == N[i]) { q = (float)k; ok = true; } if (!ok) LOGW("mundo: falta la capa %s", N[i]); (&v[i / 4].x)[i % 4] = q; } } return v;
}
void MundoView::init(int puntos, float det) {
    det_ = det; if (!vao_) {
        std::vector<u32> ix((size_t)QMAX * 6); for (u32 i = 0; i < QMAX; i++) { const u32 a = i * 4, q[6] = {a, a + 1, a + 2, a, a + 2, a + 3}; memcpy(&ix[(size_t)i * 6], q, 24); } ib_.create(ix.size() * 4, ix.data()); std::vector<u32> id(IDS); for (u32 i = 0; i < IDS; i++) id[i] = i; ids_.create(id.size() * 4, id.data());
        glCreateVertexArrays(1, &vao_); glVertexArrayVertexBuffer(vao_, 1, ids_.id, 0, 4); glVertexArrayBindingDivisor(vao_, 1, 1); glVertexArrayElementBuffer(vao_, ib_.id); glEnableVertexArrayAttrib(vao_, 6); glVertexArrayAttribIFormat(vao_, 6, 1, GL_UNSIGNED_INT, 0); glVertexArrayAttribBinding(vao_, 6, 1);
    }
    if (puntos != cub_) { cub_ = puntos; for (auto& p : par_) { suelta(p.second.act); suelta(p.second.nue); } par_.clear(); cA_.destroy(); cB_.destroy(); capas_.clear(); }
}
void MundoView::capasTex(int n) { // lugares para las cubiertas: tantos como teselas puede haber cerca, y algunos de mas para las que se estan cambiando
    if (cA_.id && cA_.d >= n) return; for (auto& p : par_) { suelta(p.second.act); suelta(p.second.nue); } par_.clear(); cA_.destroy(); cB_.destroy(); const int lv = Texture::mips(cub_); cA_.createArray(cub_, cub_, n, GL_RGBA8, lv); cB_.createArray(cub_, cub_, n, GL_RG8, lv); for (Texture* t : {&cA_, &cB_}) { t->filter(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); t->wrap(GL_CLAMP_TO_EDGE); t->aniso(gSoftGL ? 1.f : 8.f); } capas_.clear(); for (int i = n - 1; i >= 0; i--) capas_.push_back(i); LOGI("mundo: %d cubiertas de %d px", n, cub_);
}
void MundoView::destroy() { for (auto& p : par_) { suelta(p.second.act); suelta(p.second.nue); } par_.clear(); for (auto& p : pag_) p->b.destroy(); pag_.clear(); for (Buffer* b : {&tram_, &celd_, &tes_, &ib_, &ids_, &blo_, &cmd_}) b->destroy(); for (Texture* t : {&an_[0], &an_[1], &an_[2], &let_, &ico_}) t->destroy(); tab_.destroy(); rTr_.limpia(); rCe_.limpia(); cA_.destroy(); cB_.destroy(); capas_.clear(); if (vao_) glDeleteVertexArrays(1, &vao_); vao_ = 0; cub_ = 0; on_ = false; fb_.clear(); }
size_t MundoView::bytes() const { size_t n = pag_.size() * (size_t)PAG * 32 + tram_.size + celd_.size; if (cA_.id) n += (size_t)cA_.d * cub_ * cub_ * 8; return n; }

// ---------- Lugar en la placa ----------
void MundoView::suelta(std::unique_ptr<Gt>& g) { if (!g) return; if (g->pag >= 0) pag_[(size_t)g->pag]->r.suelta(g->ini, g->nr); if (g->capa >= 0) capas_.push_back(g->capa); if (g->ntr) rTr_.suelta(g->tr, g->ntr); if (g->nce) rCe_.suelta(g->ce, g->nce); g.reset(); }
bool MundoView::pide(Buffer& b, Rangos& r, u32 n, u32 un, u32& ini) { // en un buffer que crece cuando no alcanza
    if (!n) { ini = 0; return true; } if (r.toma(n, ini)) return true; const u32 a = r.tam(), t = maxv(a + a / 2, a + maxv(n, (4u << 20) / un)); if ((u64)t * un > (128u << 20)) return false; Buffer q; q.create((size_t)t * un); if (b.id) glCopyNamedBufferSubData(b.id, q.id, 0, 0, (GLsizeiptr)((size_t)a * un)); b.destroy(); b = q; r.crece(t); return r.toma(n, ini);
}
bool MundoView::lugar(Gt& g) {
    const Pintura& P = *g.pin; g.bl = P.bl; g.nd = (u32)P.de.size(); g.nr = (u32)(P.de.size() + P.ca.size()); if (g.nr) { for (size_t i = 0; i < pag_.size() && g.pag < 0; i++) if (pag_[i]->r.toma(g.nr, g.ini)) g.pag = (int)i; if (g.pag < 0) { if (g.nr > PAG || pag_.size() >= 24) { g.nr = 0; return false; } auto p = std::make_unique<Pag>(); p->b.create((size_t)PAG * 32); p->r.crece(PAG); p->r.toma(g.nr, g.ini); g.pag = (int)pag_.size(); pag_.push_back(std::move(p)); LOGI("mundo: %zu paginas de edificios", pag_.size()); } }
    if (!g.t->cubA.empty() && !capas_.empty()) { u32 a = 0, b = 0; const u32 n = (u32)g.t->tramos.size(), m = (u32)(g.t->celda.size() + g.t->lista.size()); if (m && pide(tram_, rTr_, n, sizeof(Tramo), a)) { g.tr = a; g.ntr = n; if (pide(celd_, rCe_, m, 4, b)) { g.ce = b; g.nce = m; g.capa = capas_.back(); capas_.pop_back(); } } }
    g.lugar = true; return true;
}
bool MundoView::sube(Gt& g, size_t& cuota) { // sube un pedazo; true: ya esta todo
    const Pintura& P = *g.pin; const Tesela& T = *g.t; const u32 nd = (u32)P.de.size(); while (g.hecho < g.nr) { if (!cuota) return false; const bool d = g.hecho < nd; const u32 q = minv(d ? nd - g.hecho : g.nr - g.hecho, (u32)clampv<size_t>(cuota / 32, 1024, PAG)); pag_[(size_t)g.pag]->b.update((size_t)(g.ini + g.hecho) * 32, (size_t)q * 32, d ? (const void*)&P.de[g.hecho] : (const void*)&P.ca[g.hecho - nd]); g.hecho += q; cuota -= minv<size_t>(cuota, (size_t)q * 32); }
    if (g.capa >= 0 && !g.suelo) { if (!cuota) return false; if (g.ntr) tram_.update((size_t)g.tr * sizeof(Tramo), T.tramos.size() * sizeof(Tramo), T.tramos.data()); celd_.update((size_t)g.ce * 4, T.celda.size() * 4, T.celda.data()); if (!T.lista.empty()) celd_.update((size_t)(g.ce + T.celda.size()) * 4, T.lista.size() * 4, T.lista.data());
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1); std::vector<u8> ma, mb; const std::vector<u8>*A = &P.mA, *B = &P.mB; if (A->empty()) { achicaCub(T.cubA, 4, ma); achicaCub(T.cubB, 2, mb); A = &ma; B = &mb; } size_t oa = 0, ob = 0; int n = 0; for (int w = Tesela::K; w >= 1; w >>= 1) { const u8 *a = w == Tesela::K ? T.cubA.data() : A->data() + oa, *b = w == Tesela::K ? T.cubB.data() : B->data() + ob; if (w != Tesela::K) { oa += (size_t)w * w * 4; ob += (size_t)w * w * 2; } if (w > cub_) continue; glTextureSubImage3D(cA_.id, n, 0, 0, g.capa, w, w, 1, GL_RGBA, GL_UNSIGNED_BYTE, a); glTextureSubImage3D(cB_.id, n, 0, 0, g.capa, w, w, 1, GL_RG, GL_UNSIGNED_BYTE, b); n++; } glPixelStorei(GL_UNPACK_ALIGNMENT, 4); cuota -= minv<size_t>(cuota, (size_t)cub_ * cub_ * 8); }
    g.suelo = true; return true;
}

// ---------- Cada cuadro ----------
static vec3 aMundo(const vec4* T, const vec3& q) { const float k = T[0].w, iR = T[3].w, E = q.x * (1 - k * q.y), N = q.y + .5f * k * (q.x * q.x - q.y * q.y), f = 1 + q.z * iR; return T[3].xyz() + (T[0].xyz() * E + T[1].xyz() * N) * f + T[2].xyz() * (q.z - (E * E + N * N) * .5f * iR); }   // la misma cuenta que edificio.vs.glsl
static void ejes(int x, int y, const dvec3& cam, vec4* o, double* S = nullptr) { const double N = 16384, R = body(EARTH).radius; const dvec3 d = merc::dir((x + .5) / N, (y + .5) / N); const dmat3 B = enuBasis(d); o[0] = vec4(vec3(B.c[0]), (float)(std::tan(std::asin(clampv(d.z, -1., 1.))) / R)); o[1] = vec4(vec3(B.c[1]), 0); o[2] = vec4(vec3(B.c[2]), 0); o[3] = vec4(vec3(d * R - cam), (float)(1 / R)); if (S) *S = merc::metros((y + .5) / N, R) / N; }
void MundoView::update(const dvec3& cam, bool wait) {
    Mundo& M = Mundo::get(); const Vista* v = M.activo() ? M.vista() : nullptr; cam_ = cam; fb_.clear(); tv_.clear(); caras = 0; lotes = 0; falta_ = 0; if (!v || !vao_) { if (!par_.empty()) { for (auto& p : par_) { suelta(p.second.act); suelta(p.second.nue); } par_.clear(); } on_ = false; return; }
    carteles(); const int L = 2 * M.cfg.cerca + 1; capasTex(L * L + 2 * L + 4); for (auto& p : par_) p.second.sirve = false;
    for (int j = 0; j < v->n; j++) for (int i = 0; i < v->n; i++) { auto& t = v->t[(size_t)j * v->n + i]; if (!t) continue; Par& p = par_[cla(t->x, t->y)]; p.sirve = true; if (p.act && p.act->t == t) { suelta(p.nue); continue; } if (p.nue && p.nue->t == t) continue; suelta(p.nue); auto pin = M.pintura(t.get()); if (!pin) continue; /* ya se habia soltado: el mundo la arma de nuevo */ p.nue = std::make_unique<Gt>(); Gt& g = *p.nue; g.t = t; g.pin = pin; g.x = t->x; g.y = t->y; }
    std::vector<std::pair<double, Par*>> cola; for (auto it = par_.begin(); it != par_.end();) { Par& p = it->second; if (!p.sirve) { cambios += p.act != nullptr; suelta(p.act); suelta(p.nue); it = par_.erase(it); continue; } if (p.nue) cola.push_back({length(p.nue->t->o - cam), &p}); ++it; } std::sort(cola.begin(), cola.end(), [](auto& a, auto& b) { return a.first < b.first; });
    size_t cuota = wait ? (size_t)1 << 40 : (size_t)8 << 20; for (auto& c : cola) { if (!cuota) break; Par& p = *c.second; Gt& g = *p.nue; if (!g.lugar && !lugar(g)) { LOGW("mundo: no entra la tesela %d/%d", g.x, g.y); g.lugar = true; } if (!sube(g, cuota)) continue; g.pin.reset(); M.suelta(g.t.get()); suelta(p.act); p.act = std::move(p.nue); cambios++; }
    for (auto& p : par_) falta_ += p.second.nue != nullptr;
    // Donde esta la camara
    const dvec2 m = merc::of(normalize(cam)); const int cx = clampv((int)(m.x * NT), 0, NT - 1), cy = clampv((int)(m.y * NT), 0, NT - 1); if (cx != cx_ || cy != cy_) { cx_ = cx; cy_ = cy; izq_ = regionDe(normalize(cam)).izquierda; } ejes(cx, cy, cam, ej_, &S_);
    // Bloques de este cuadro, del mas cercano al mas lejano
    for (auto& w : par_) { const Gt* g = w.second.act.get(); if (!g || g->pag < 0) continue; Tes t; ejes(g->x, g->y, cam, &t.e); const int k = (int)tv_.size(); tv_.push_back(t); for (auto& b : g->bl) { if (!b.n && !b.n2) continue; const vec3 q = aMundo(&tv_.back().e, b.c); fb_.push_back({q, b.r, maxv(0.f, length(q) - b.r), &b, g, k}); } } std::sort(fb_.begin(), fb_.end(), [](const Fb& a, const Fb& b) { return a.d < b.d; }); if (!tv_.empty()) tes_.stream(tv_.data(), tv_.size() * sizeof(Tes)); on_ = true;
}
void MundoView::arma(const vec4* pl, int np, double pxK, float tx, int que) const { // elige que se dibuja: lo que entra en estos planos y no es mas chico que un par de pixeles (o de puntos de la sombra: tx)
    cm_.resize(pag_.size()); for (auto& c : cm_) c.clear(); bv_.clear(); todo_.clear();
    for (auto& f : fb_) { bool in = true; for (int k = 0; k < np && in; k++) if (dot(pl[k].xyz(), f.p) + pl[k].w < -f.r) in = false; if (!in || bv_.size() + 8 > IDS) continue; const Bloque& b = *f.b; const float mn = tx > 0 ? tx * 2.5f : (float)(2.2 * f.d / pxK); int k = 3; while (k > 0 && CHICO[k] > mn) k--; const u32 nd = f.g->nd; auto pon = [&](u32 ini, u32 n) { if (!n) return; for (u32 i = 0; i < n; i += QMAX) { const u32 q = minv(n - i, QMAX); cm_[(size_t)f.g->pag].push_back({q * 6, 1, 0, (i32)((f.g->ini + nd + ini + i) * 4), (u32)bv_.size()}); bv_.push_back({vec4(b.o, (float)f.t), vec4(b.s, (float)f.g->ini)}); caras += q; lotes++; } };
        if (que != 2) pon(b.ini, b.hasta[k]); if (tx > 0 ? tx < .12f : f.d < 350 * det_) { if (que == 2) pon(b.ini2 + b.n2 - b.n3, b.n3); else pon(b.ini2, que ? b.n2 - b.n3 : b.n2); } }
    for (auto& c : cm_) todo_.insert(todo_.end(), c.begin(), c.end());
}
void MundoView::pinta(Shader& s) const { // con el programa ya activo
    { vec4 qu[24]; const int nq = masCerca(quita, cam_, qu); s.set("uNQui", nq); if (nq) s.set("uQui", qu, nq); }
    blo_.stream(bv_.data(), bv_.size() * sizeof(Blo)); cmd_.stream(todo_.data(), todo_.size() * sizeof(Cmd)); glBindVertexArray(vao_); blo_.bindBase(GL_SHADER_STORAGE_BUFFER, 1); tes_.bindBase(GL_SHADER_STORAGE_BUFFER, 2); glBindBuffer(GL_DRAW_INDIRECT_BUFFER, cmd_.id); size_t o = 0; for (size_t p = 0; p < cm_.size(); p++) { if (cm_[p].empty()) continue; pag_[p]->b.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glMultiDrawElementsIndirect(GL_TRIANGLES, GL_UNSIGNED_INT, (void*)(o * sizeof(Cmd)), (GLsizei)cm_[p].size(), 0); o += cm_[p].size(); }
}
void MundoView::draw(const vec4* pl, int np, double pxK) const {
    if (!on_ || fb_.empty()) return; arma(pl, np, pxK, 0); if (todo_.empty()) return; Shader& s = ShaderLib::get().gfx("edificio.vs.glsl", "edificio.fs.glsl"); s.use(); auto& M = MeshLib::get(); M.tAlb.bind(0); M.tNrm.bind(1); M.tOrm.bind(2); M.usaRelieve(); s.set("uMuC", capas(), 6); s.set("uMuIz", izq_ ? 1.f : 0.f); usaCarteles(); glEnable(GL_CULL_FACE); glCullFace(GL_BACK); pinta(s); glDisable(GL_CULL_FACE);
}
void MundoView::shadow(const mat4& luz, const vec4* pl, int np, float tx, bool bajos) const { if (!on_ || fb_.empty()) return; const size_t c = caras; const int l = lotes; arma(pl, np, 1, tx, 1); if (!todo_.empty()) { Shader& s = ShaderLib::get().gfx("edificio.vs.glsl", "nada.fs.glsl", bajos ? "SOMBRA=1;BAJOS=1" : "SOMBRA=1"); s.use(); s.set("uLuz", luz); pinta(s); } if (!bajos && tx < .12f) { arma(pl, np, 1, tx, 2); if (!todo_.empty()) { Shader& s = ShaderLib::get().gfx("edificio.vs.glsl", "calado.fs.glsl", "SOMBRA=1;CALADO=1"); s.use(); s.set("uLuz", luz); pinta(s); } } caras = c; lotes = l; }
void MundoView::ground(Shader& s) const {
    s.set("uMuOn", on_ && cA_.id ? 1 : 0); if (!on_ || !cA_.id) return; const float iR = ej_[3].w; const dvec3 q = -dvec3(ej_[3].xyz()); auto w = [&](int i) { return vec4(ej_[i].xyz(), (float)dot(q, dvec3(ej_[i].xyz()))); }; s.set("uMuE", w(0)); s.set("uMuN", w(1)); s.set("uMuU", w(2)); s.set("uMuK", vec4(ej_[0].w, (float)(1 / S_), iR, 0)); s.set("uMuC", capas(), 6); s.set("uMuIz", izq_ ? 1.f : 0.f); i32 t[49 * 4];
    for (int j = -3; j <= 3; j++) for (int i = -3; i <= 3; i++) { i32* o = &t[((j + 3) * 7 + i + 3) * 4]; o[0] = -1; o[1] = o[2] = o[3] = 0; auto it = par_.find(cla(((cx_ + i) % NT + NT) % NT, cy_ - j)); if (it == par_.end() || !it->second.act || it->second.act->capa < 0) continue; const Gt& g = *it->second.act; o[0] = g.capa | (i32)g.t->verde << 8 | (i32)g.t->uCesped << 16 | (i32)(g.t->uCemento & 127) << 24; o[1] = (i32)g.ce; o[2] = (i32)g.tr; const float S = (float)g.t->S; memcpy(&o[3], &S, 4); } glProgramUniform4iv(s.prog, s.loc("uMuT"), 49, t); cA_.bind(42); cB_.bind(43); tram_.bindBase(GL_SHADER_STORAGE_BUFFER, 1); celd_.bindBase(GL_SHADER_STORAGE_BUFFER, 2);
}

} // namespace ig

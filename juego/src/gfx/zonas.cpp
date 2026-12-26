#include "gfx/zonas.h"
#include "sim/terrain.h"

namespace ig {

// Color de un archivo de recortes con el agua en el cuarto canal, con todos sus niveles. Comprimido para la placa (BC7) queda guardado en la carpeta del usuario.
bool ZoneView::carga(int a) {
    static const char* N[2] = {"sitios_c", "sitios_fc"}; auto& R = Terrain::get().crops(); std::vector<u8> b; if (!fs::read(fs::data(strf("planetas/%s.igf", N[a])), b)) { LOGW("falta planetas/%s.igf", N[a]); return false; } Fotos F; if (!leeFotos(b, F) || F.canales != 3) { LOGW("planetas/%s.igf danado", N[a]); return false; }
    u64 h = 14695981039346656037ull; for (u8 v : b) h = (h ^ v) * 1099511628211ull; const int C0 = cut ? 1 : 0; Pack& p = p_[a]; p.n = F.n >> C0; p.niv = Texture::mips(p.n) - 2; p.capas = F.capas; const size_t bp = gSoftGL ? 64 : 16; size_t uno = 0; for (int m = 0, w = p.n; m < p.niv; m++, w /= 2) uno += (size_t)(w / 4) * (w / 4) * bp;
    std::vector<const Recorte*> de((size_t)F.capas, nullptr); for (size_t i = 0; i < R.size(); i++) if (R[i].archivo == a && R[i].capa < F.capas && R[i].n == F.n) { de[(size_t)R[i].capa] = &R[i]; if (R[i].half < 1e5) { const u8* q = F.capa(R[i].capa); rgb_[i].assign(q, q + (size_t)F.n * F.n * 3); } } /* la vegetacion solo mira cerca */
    for (auto* r : de) if (r) for (size_t i = 0; i < r->agua.size(); i += 7) h = (h ^ r->agua[i]) * 1099511628211ull; const std::string cf = fs::userDir().empty() || gSoftGL || C0 ? "" : fs::userDir() + strf("cache/%s_v1.bc", N[a]);
    if (!cf.empty() && fs::read(cf, p.px) && p.px.size() == uno * (size_t)p.capas + 8 && !memcmp(&p.px[uno * (size_t)p.capas], &h, 8)) return true; p.px.assign(uno * (size_t)p.capas + 8, 0);
    Jobs::get().parallelFor(p.capas, 1, [&](int u, int v) { for (int k = u; k < v && !corta_; k++) { const u8* s = F.capa(k); std::vector<u8> q((size_t)F.n * F.n * 4); for (size_t i = 0; i < (size_t)F.n * F.n; i++) { memcpy(&q[i * 4], s + i * 3, 3); q[i * 4 + 3] = de[(size_t)k] ? de[(size_t)k]->agua[i] : 0; }
        size_t off = uno * (size_t)k; int w = F.n; for (int m = 0; m < p.niv + C0; m++) { if (m >= C0) { if (gSoftGL) { memcpy(&p.px[off], q.data(), (size_t)w * w * 4); off += (size_t)w * w * 4; } else { auto c = compressBC(q.data(), w, w, 7); memcpy(&p.px[off], c.data(), c.size()); off += c.size(); } } if (m + 1 < p.niv + C0) { q = downsample2(q.data(), w, w, true); w /= 2; } } } });
    memcpy(&p.px[uno * (size_t)p.capas], &h, 8); if (!cf.empty() && !corta_) fs::writeAtomic(cf, p.px.data(), p.px.size()); return !corta_;
}
// Hasta donde llega el oleaje: se parte del mar abierto y se avanza por el agua sin pasar por canales angostos. Las lagunas detras de las islas quedan afuera y son mansas.
// Los recortes finos (padre) arrancan de lo que ya se sabe en el grueso: una laguna a cien metros de la playa no tiene olas.
static std::vector<float> oleaje(const Recorte& r, int n, const Recorte* pr = nullptr, const std::vector<float>* po = nullptr) {
    const int k = r.n / n, T = n * n; const float px = (float)(r.half * 2 / n); std::vector<u8> m((size_t)T); for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { int s = 0; for (int j = 0; j < k; j++) for (int i = 0; i < k; i++) s += r.agua[(size_t)(y * k + j) * r.n + x * k + i]; m[(size_t)y * n + x] = s > 128 * k * k; }
    auto vec = [&](int p, auto&& f) { const int x = p % n, y = p / n; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if ((i || j) && x + i >= 0 && y + j >= 0 && x + i < n && y + j < n) f(p + j * n + i); };
    std::vector<int> d((size_t)T, 1 << 20), c; for (int p = 0; p < T; p++) if (!m[(size_t)p]) { d[(size_t)p] = 0; c.push_back(p); } for (size_t i = 0; i < c.size(); i++) { const int p = c[i]; vec(p, [&](int q) { if (d[(size_t)q] > d[(size_t)p] + 1) { d[(size_t)q] = d[(size_t)p] + 1; c.push_back(q); } }); }
    std::vector<u8> v((size_t)T, 0); const int ancho = pr ? 2 : maxv(2, (int)std::lround(700 / px)), lejos = (int)((pr ? 300 : 15000) / px); c.clear();
    auto padre = [&](int p) { const double q = r.half * 2 / n, x = (p % n + .5) * q - r.half, y = (p / n + .5) * q - r.half; const dvec3 w = r.enu.c[0] * x + r.enu.c[1] * y + r.dir * body(EARTH).radius; const double h = body(EARTH).radius / dot(w, pr->dir) / pr->half; const int m2 = (int)std::lround(std::sqrt((double)po->size())), i = clampv((int)((dot(w, pr->enu.c[0]) * h * .5 + .5) * m2), 0, m2 - 1), j = clampv((int)((dot(w, pr->enu.c[1]) * h * .5 + .5) * m2), 0, m2 - 1); return (*po)[(size_t)j * m2 + i] > .95f; };
    for (int p = 0; p < T; p++) if (d[(size_t)p] > lejos && (!pr || padre(p))) { v[(size_t)p] = 1; c.push_back(p); } for (size_t i = 0; i < c.size(); i++) vec(c[i], [&](int q) { if (!v[(size_t)q] && d[(size_t)q] > ancho) { v[(size_t)q] = 1; c.push_back(q); } });
    for (int vuelta = 0; vuelta < ancho + 1; vuelta++) { std::vector<int> b; for (int p : c) vec(p, [&](int q) { if (!v[(size_t)q] && m[(size_t)q]) { v[(size_t)q] = 1; b.push_back(q); } }); c = std::move(b); }
    std::vector<float> o((size_t)T); std::vector<int> cual((size_t)T, -1); c.clear(); for (int p = 0; p < T; p++) if (m[(size_t)p]) { cual[(size_t)p] = v[(size_t)p]; c.push_back(p); } for (size_t i = 0; i < c.size(); i++) vec(c[i], [&](int q) { if (cual[(size_t)q] < 0) { cual[(size_t)q] = cual[(size_t)c[i]]; c.push_back(q); } });   // la tierra toma lo del agua mas cercana
    for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { float s = 0; int t = 0; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) if (x + i >= 0 && y + j >= 0 && x + i < n && y + j < n) { s += (float)(cual[(size_t)(y + j) * n + x + i] != 0); t++; } o[(size_t)y * n + x] = s / (float)t; } return o;
}
void ZoneView::datos() {
    auto& R = Terrain::get().crops(); dat_.assign(R.size(), -1); std::vector<const Recorte*> L; for (size_t i = 0; i < R.size(); i++) { dat_[i] = (int)L.size(); L.push_back(&R[i]); }
    Pack& p = p_[2]; p.n = 1024; p.niv = Texture::mips(p.n) - 2; p.capas = (int)L.size(); size_t uno = 0; for (int m = 0, w = p.n; m < p.niv; m++, w /= 2) uno += (size_t)w * w * 4; p.px.assign(uno * L.size(), 0);
    std::vector<std::vector<float>> O(L.size()); for (int vez = 0; vez < 2; vez++) Jobs::get().parallelFor(p.capas, 1, [&](int u, int v) { for (int k = u; k < v && !corta_; k++) { const Recorte& r = *L[(size_t)k]; const bool fino = r.half < 3e4; if (fino != (vez == 1)) continue; int q = -1; if (fino) for (int i = 0; i < p.capas; i++) if (L[(size_t)i]->zona == r.zona && L[(size_t)i]->half > 3e4 && (q < 0 || L[(size_t)i]->half < L[(size_t)q]->half)) q = i; O[(size_t)k] = q >= 0 ? oleaje(r, p.n, L[(size_t)q], &O[(size_t)q]) : oleaje(r, p.n); } });
    Jobs::get().parallelFor(p.capas, 1, [&](int u, int v) { for (int k = u; k < v && !corta_; k++) { const Recorte& r = *L[(size_t)k]; int n = p.n; std::vector<vec3> g((size_t)n * n, vec3(0, 0, 1)); { auto& o = O[(size_t)k]; for (size_t i = 0; i < o.size(); i++) g[i].z = o[i]; }
        if (r.hn == n) { const float q = (float)(n / (4 * r.half)); for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { auto H = [&](int a, int b) { return r.h[(size_t)clampv(b, 0, n - 1) * n + clampv(a, 0, n - 1)]; }; vec3& z = g[(size_t)y * n + x]; z.x = (H(x + 1, y) - H(x - 1, y)) * q; z.y = (H(x, y + 1) - H(x, y - 1)) * q; } }
        auto cod = [](float a) { const float s = std::sqrt(minv(std::fabs(a), 1.f)); return (u8)clampv((int)std::lround((a < 0 ? -s : s) * 127.5f + 127.5f), 0, 255); }; size_t off = uno * (size_t)k;
        for (int m = 0; m < p.niv; m++, n /= 2) { for (int i = 0; i < n * n; i++) { u8* d = &p.px[off + (size_t)i * 4]; d[0] = cod(g[(size_t)i].x); d[1] = cod(g[(size_t)i].y); d[2] = (u8)std::lround(saturate(g[(size_t)i].z) * 255); d[3] = 255; } off += (size_t)n * n * 4; const int w = n / 2; for (int y = 0; y < w; y++) for (int x = 0; x < w; x++) { const vec3* s = &g[(size_t)y * 2 * n + (size_t)x * 2]; g[(size_t)y * w + x] = (s[0] + s[1] + s[n] + s[n + 1]) * .25f; } } } });
}
void ZoneView::poll(bool wait) {
    if (paso_ == 4) return; if (!paso_) { paso_ = 1; th_ = std::thread([this] { double t0 = nowSeconds(); Terrain& T = Terrain::get(); bool b = T.load(EARTH) && !T.crops().empty(); if (b) { rgb_.assign(T.crops().size(), {}); datos(); b = carga(0) && carga(1); } if (b) LOGI("zonas reales: %d recortes (%.1f s)", (int)T.crops().size(), nowSeconds() - t0); listo_ = b ? 2 : 1; }); }
    if (wait) while (!listo_) std::this_thread::sleep_for(std::chrono::milliseconds(3)); if (!listo_) return; if (th_.joinable()) th_.join(); if (listo_ != 2) { paso_ = 4; return; }
    do { const int a = paso_ - 1; Pack& p = p_[a]; const bool cruda = gSoftGL || a == 2; const GLenum fmt = a == 2 ? GL_RGBA8 : gSoftGL ? GL_SRGB8_ALPHA8 : GL_COMPRESSED_SRGB_ALPHA_BPTC_UNORM; t_[a].createArray(p.n, p.n, p.capas, fmt, p.niv); size_t off = 0; for (int k = 0; k < p.capas; k++) for (int m = 0, w = p.n; m < p.niv; m++, w /= 2) { const size_t sz = (size_t)(w / 4) * (w / 4) * (cruda ? 64 : 16); if (cruda) glTextureSubImage3D(t_[a].id, m, 0, 0, k, w, w, 1, GL_RGBA, GL_UNSIGNED_BYTE, &p.px[off]); else glCompressedTextureSubImage3D(t_[a].id, m, 0, 0, k, w, w, 1, fmt, (GLsizei)sz, &p.px[off]); off += sz; }
        t_[a].wrap(GL_CLAMP_TO_EDGE); t_[a].aniso(gSoftGL ? 1 : 8); p = {}; paso_++; } while (wait && paso_ < 4);
    if (paso_ == 4) { ok_ = true; for (size_t i = 0; i < rgb_.size(); i++) if (!rgb_[i].empty()) Terrain::get().setCropColor(i, std::move(rgb_[i])); rgb_.clear(); }
}
void ZoneView::bind(Shader& s, const dvec3& cam) const {
    int n = 0; vec4 u[24], w[6]; if (ok_) { auto& R = Terrain::get().crops(); const dvec3 d = normalize(cam); double mj = std::cos(3500e3 / body(EARTH).radius); int z = -1; for (auto& r : R) if (r.half > 1e5 && dot(d, r.dir) > mj) { mj = dot(d, r.dir); z = r.zona; }
        for (size_t i = 0; i < R.size(); i++) { const Recorte& r = R[i]; if (r.zona != z || n >= 6) continue; w[n] = {(float)dat_[i], r.hn == 1024 ? 1.f : 0.f, 1.f, (float)(r.half / 512)}; for (int k = 0; k < 3; k++) { const dvec3 e = k < 2 ? r.enu.c[k] : r.dir; u[n * 4 + k] = vec4(vec3(e), (float)dot(cam, e)); } u[n * 4 + 3] = {(float)r.half, (float)r.capa, (float)r.archivo, (float)body(EARTH).radius}; n++; } for (int k = 0; k < 3; k++) t_[k].bind(37 + k); }
    s.set("uNRec", paso_ < 4 ? -1 : n); /* -1: todavia cargando */ if (n) { s.set("uRec", u, n * 4); s.set("uRecD", w, n); }
}
void ZoneView::destroy() { corta_ = true; if (th_.joinable()) th_.join(); for (auto& t : t_) t.destroy(); }

} // namespace ig

#include "sim/teselas.h"
#include "core/core.h"
#include "core/red.h"
#include <filesystem>
#include <system_error>

extern "C" char* stbi_zlib_decode_noheader_malloc(char const* buffer, int len, int* outlen); extern "C" int stbi_zlib_decode_noheader_buffer(char* obuffer, int olen, const char* ibuffer, int ilen);

namespace ig {

namespace merc {
dvec2 of(const dvec3& d) { const double z = clampv(d.z, -.99999, .99999); return {std::atan2(d.y, d.x) / TAU + .5, .5 - std::atanh(z) / TAU}; }   // asinh(tan(lat)) = atanh(sen(lat))
dvec3 dir(double mx, double my) { const double lo = (mx - .5) * TAU, z = std::tanh((.5 - my) * TAU), c = std::sqrt(maxv(0., 1 - z * z)); return {c * std::cos(lo), c * std::sin(lo), z}; }
double metros(double my, double R) { return TAU * R / std::cosh((.5 - my) * TAU); }
}

bool gunzip(const u8* s, size_t n, std::vector<u8>& out) {
    if (n < 18 || s[0] != 0x1f || s[1] != 0x8b || s[2] != 8) return false; const u8 f = s[3]; size_t p = 10; if (f & 4) { if (p + 2 > n) return false; p += 2 + (size_t)(s[p] | s[p + 1] << 8); } for (int k = 0; k < 2; k++) if (f & (k ? 16 : 8)) { while (p < n && s[p]) p++; p++; } if (f & 2) p += 2; if (p + 8 >= n) return false;
    u32 len; memcpy(&len, s + n - 4, 4); if (len > (256u << 20)) return false; out.resize(len); return len == 0 || stbi_zlib_decode_noheader_buffer((char*)out.data(), (int)len, (const char*)s + p, (int)(n - p)) == (int)len;   /* con la cola del gzip incluida: el descompresor quiere tener de donde leer despues del ultimo codigo */
}

// ---------- Copia en disco ----------
namespace copia {
static std::atomic<u64> usado{0}; static std::atomic<bool> contado{false};
std::string ruta(const std::string& rel) { return fs::userDir().empty() ? "" : fs::userDir() + "mundo/" + rel; }
bool lee(const std::string& rel, std::vector<u8>& o) { std::string p = ruta(rel); return !p.empty() && fs::exists(p) && fs::read(p, o); }
void guarda(const std::string& rel, const std::vector<u8>& d) { std::string p = ruta(rel); if (p.empty()) return; size_t b = p.rfind('/'); static std::mutex m; static std::unordered_map<std::string, bool> hechas; { std::lock_guard<std::mutex> g(m); std::string c = p.substr(0, b); if (!hechas[c]) { fs::makeDirs(c); hechas[c] = true; } } if (fs::writeAtomic(p, d.data(), d.size())) usado += d.size(); }
u64 ocupa() { return usado; }
static std::filesystem::path aRuta(const std::string& s) { return std::filesystem::path(std::u8string(s.begin(), s.end())); }
void poda(u64 tope) {
    namespace sf = std::filesystem; std::error_code e; std::string r = ruta(""); if (r.empty() || !sf::exists(aRuta(r), e)) return; struct A { sf::file_time_type t; u64 n; sf::path p; }; std::vector<A> v; u64 s = 0; for (auto it = sf::recursive_directory_iterator(aRuta(r), sf::directory_options::skip_permission_denied, e); !e && it != sf::recursive_directory_iterator(); it.increment(e)) { std::error_code q; if (!it->is_regular_file(q)) continue; A a; a.n = it->file_size(q); a.t = it->last_write_time(q); a.p = it->path(); if (!q) { s += a.n; v.push_back(std::move(a)); } }
    if (s > tope) { std::sort(v.begin(), v.end(), [](auto& a, auto& b) { return a.t < b.t; }); int k = 0; for (auto& a : v) { if (s < tope * 8 / 10) break; std::error_code q; if (sf::remove(a.p, q)) { s -= a.n; k++; } } LOGI("copia de los mapas: se borraron %d archivos viejos", k); } usado = s; contado = true;
}
}
int recurso(const std::string& url, const std::string& rel, std::vector<u8>& o, u64 off, u64 len, bool anotaFalta) {
    if (!rel.empty() && copia::lee(rel, o)) return o.empty() ? 0 : 1; for (int v = 0; v < 3; v++) { auto r = red::get(url, off, len); if (r.ok()) { o = std::move(r.body); if (!rel.empty()) copia::guarda(rel, o); return 1; } if (r.code == 404 || r.code == 403 || r.code == 416) { if (!rel.empty() && anotaFalta) copia::guarda(rel, {}); o.clear(); return 0; } if (!r.code && red::offline()) break; } return -1;
}

// ---------- PMTiles ----------
u64 Mapa::id(int z, u32 x, u32 y) {
    u64 a = ((1ull << (2 * z)) - 1) / 3, d = 0; const u32 n = 1u << z; for (u32 s = n / 2; s > 0; s /= 2) { const u32 rx = (x & s) ? 1 : 0, ry = (y & s) ? 1 : 0; d += (u64)s * s * ((3 * rx) ^ ry); if (!ry) { if (rx) { x = n - 1 - x; y = n - 1 - y; } std::swap(x, y); } } return a + d;
}
Mapa::DirP Mapa::dir(const std::vector<u8>& b) {
    auto D = std::make_shared<Dir>(); const u8 *p = b.data(), *e = p + b.size(); const size_t n = (size_t)Mvt::vint(p, e); if (!n || n > b.size()) return nullptr; D->id.resize(n); D->off.resize(n); D->run.resize(n); D->len.resize(n); u64 x = 0; for (auto& v : D->id) { x += Mvt::vint(p, e); v = x; } for (auto& v : D->run) v = (u32)Mvt::vint(p, e); for (auto& v : D->len) v = (u32)Mvt::vint(p, e);
    for (size_t i = 0; i < n; i++) { u64 v = Mvt::vint(p, e); D->off[i] = v == 0 && i ? D->off[i - 1] + D->len[i - 1] : v - 1; } return D;
}
bool Mapa::lee(const std::string& nombre, u64 off, u64 len, std::vector<u8>& o) { const std::string rel = tema_ + "/" + sello_ + "/" + nombre; return recurso(url_, rel, o, off, len, false) == 1 && o.size() == len; }
Mapa::DirP Mapa::baja(u64 off, u64 len, const std::string& nombre) { std::vector<u8> b, d; if (!lee(nombre, off, len, b)) return nullptr; if (comp_ == 2) { if (!gunzip(b.data(), b.size(), d)) { LOGW("mapa %s: indice danado (%s)", tema_.c_str(), nombre.c_str()); return nullptr; } } else d = std::move(b); return dir(d); }
bool Mapa::abre() {
    if (listo_) return true; if (nowSeconds() < reintento_) return false; reintento_ = nowSeconds() + 4; std::vector<u8> h; if (!lee("cabeza.bin", 0, 16384, h) || memcmp(h.data(), "PMTiles", 7) || h[7] != 3) return false; u64 q[8]; memcpy(q, &h[8], 64); comp_ = h[97]; zmax_ = h[101]; if (h[98] != 2 && h[98] != 1) { LOGW("mapa %s: compresion %d desconocida", tema_.c_str(), h[98]); return false; }
    if (q[0] + q[1] > h.size()) return false; std::vector<u8> r(h.begin() + (long)q[0], h.begin() + (long)(q[0] + q[1])), d; if (comp_ == 2) { if (!gunzip(r.data(), r.size(), d)) return false; } else d = std::move(r); raiz_ = dir(d); hoja_ = q[4]; datos_ = q[6]; listo_ = raiz_ != nullptr; return listo_;
}
Mapa::Res Mapa::tile(int z, int x, int y, std::vector<u8>& out) {
    const std::string rel = strf("%s/t/%d/%d/%d.bin", tema_.c_str(), z, x, y); std::vector<u8> b; if (copia::lee(rel, b)) { if (b.empty()) return NoHay; if (gunzip(b.data(), b.size(), out)) return Bien; }
    DirP D; { std::lock_guard<std::mutex> g(m_); if (!abre()) return Fallo; D = raiz_; } const u64 t = id(z, (u32)x, (u32)y);
    for (int k = 0; k < 4; k++) {
        size_t i = (size_t)(std::upper_bound(D->id.begin(), D->id.end(), t) - D->id.begin()); if (!i) break; i--;
        if (D->run[i]) { if (t - D->id[i] >= D->run[i]) break; for (int v = 0; v < 3; v++) { auto r = red::get(url_, datos_ + D->off[i], D->len[i]); if (r.ok() && r.body.size() == D->len[i]) { if (!gunzip(r.body.data(), r.body.size(), out)) return Fallo; copia::guarda(rel, r.body); return Bien; } if (!r.code && red::offline()) break; } return Fallo; }
        const u64 o = D->off[i]; const u32 l = D->len[i]; DirP q; { std::lock_guard<std::mutex> g(m_); auto it = hojas_.find(o); if (it != hojas_.end()) { q = it->second.first; it->second.second = ++uso_; } }
        if (!q) { q = baja(hoja_ + o, l, strf("hoja_%llu.bin", (unsigned long long)o)); if (!q) return Fallo; std::lock_guard<std::mutex> g(m_); hojas_[o] = {q, ++uso_}; if (hojas_.size() > 96) { auto m = hojas_.begin(); for (auto it = hojas_.begin(); it != hojas_.end(); ++it) if (it->second.second < m->second.second) m = it; hojas_.erase(m); } }
        D = q;
    }
    copia::guarda(rel, {}); return NoHay;
}

// ---------- Teselas vectoriales ----------
static bool campo(const u8*& p, const u8* e, int& f, int& w, u64& v, const u8*& s, const u8*& se) { // siguiente campo de un mensaje protobuf
    if (p >= e) return false; const u64 k = Mvt::vint(p, e); f = (int)(k >> 3); w = (int)(k & 7); if (w == 0) v = Mvt::vint(p, e); else if (w == 2) { const u64 n = Mvt::vint(p, e); if (n > (u64)(e - p)) return false; s = p; se = p + n; p = se; } else if (w == 5) { if (e - p < 4) return false; s = p; p += 4; se = p; } else if (w == 1) { if (e - p < 8) return false; s = p; p += 8; se = p; } else return false; return true;
}
bool Mvt::lee(const std::vector<u8>& b) {
    capas.clear(); const u8 *p = b.data(), *e = p + b.size(), *s = nullptr, *se = nullptr; int f, w; u64 v = 0; while (campo(p, e, f, w, v, s, se)) if (f == 3 && w == 2) {
        Capa c; const u8 *q = s, *qe = se; while (campo(q, qe, f, w, v, s, se)) {
            if (f == 1) c.nombre = {(const char*)s, (size_t)(se - s)}; else if (f == 5) c.extent = maxv(1, (int)v); else if (f == 3) c.claves.push_back({(const char*)s, (size_t)(se - s)});
            else if (f == 4) { Val x; const u8 *a = s, *ae = se; while (campo(a, ae, f, w, v, s, se)) { if (f == 1) { x.t = 1; x.s = {(const char*)s, (size_t)(se - s)}; } else if (f == 2) { float z; memcpy(&z, s, 4); x.t = 2; x.n = z; } else if (f == 3) { double z; memcpy(&z, s, 8); x.t = 2; x.n = z; } else if (f == 4) { x.t = 2; x.n = (double)(i64)v; } else if (f == 5) { x.t = 2; x.n = (double)v; } else if (f == 6) { x.t = 2; x.n = (double)((i64)(v >> 1) ^ -(i64)(v & 1)); } else if (f == 7) { x.t = 3; x.n = v ? 1 : 0; } } c.vals.push_back(x); }
            else if (f == 2) { Elem x; const u8 *a = s, *ae = se; while (campo(a, ae, f, w, v, s, se)) { if (f == 2) { x.tg = s; x.tgE = se; } else if (f == 3) x.tipo = (u8)v; else if (f == 4) { x.ge = s; x.geE = se; } } if (x.ge) c.el.push_back(x); } }
        capas.push_back(std::move(c)); } return !capas.empty();
}
void Mvt::tiras(const Elem& e, std::vector<std::vector<std::pair<int, int>>>& out) {
    out.clear(); const u8* p = e.ge; int x = 0, y = 0; auto z = [](u64 v) { return (int)((i64)(v >> 1) ^ -(i64)(v & 1)); }; while (p < e.geE) { const u32 c = (u32)vint(p, e.geE), id = c & 7; u32 n = c >> 3; if (id == 7) continue; if (id != 1 && id != 2) break; for (; n && p < e.geE; n--) { x += z(vint(p, e.geE)); y += z(vint(p, e.geE)); if (id == 1 && (e.tipo != 1 || out.empty())) out.emplace_back(); if (out.empty()) out.emplace_back(); if (out.back().empty() || out.back().back() != std::pair{x, y}) out.back().push_back({x, y}); } }
    if (e.tipo == 3) for (auto& t : out) while (t.size() > 1 && t.front() == t.back()) t.pop_back();
}

} // namespace ig

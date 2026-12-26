// Zonas reales de la Tierra: recortes de satelite alrededor de las bases. El agua y el relieve los usa la fisica; el color, el dibujo y la vegetacion.
#include "sim/terrain.h"

namespace ig {

void Terrain::loadCrops() {
    std::string txt, err; Json j; if (!fs::readText(fs::data("planetas/sitios.json"), txt) || !Json::parse(txt, j, &err)) { LOGW("faltan las zonas reales de la Tierra (planetas/sitios.json)"); return; } static const char* A[2] = {"planetas/sitios_agua.igf", "planetas/sitios_fagua.igf"}; Fotos F[2]; for (int i = 0; i < 2; i++) { std::vector<u8> b; if (!fs::read(fs::data(A[i]), b) || !leeFotos(b, F[i]) || F[i].canales != 1) { LOGW("falta %s", A[i]); return; } }
    std::vector<u8> hb; fs::read(fs::data("planetas/sitios_h.bin"), hb); for (auto& k : j["recortes"].arr()) { Recorte r; r.zona = (int)k["zona"].i(); r.archivo = k["fino"].i() ? 1 : 0; r.capa = (int)k["capa"].i(); r.half = k["km"].num() * 500; r.orilla = maxv(10., k["orilla"].num()); r.dir = geoDir(k["lat"].num() * DEG, k["lon"].num() * DEG); r.enu = enuBasis(r.dir); const Fotos& f = F[r.archivo]; if (r.capa < 0 || r.capa >= f.capas || r.half < 100) { LOGW("planetas/sitios.json danado"); rec_.clear(); return; } r.n = f.n; const u8* p = f.capa(r.capa); r.agua.assign(p, p + (size_t)f.n * f.n);
        const size_t hi = (size_t)k["alto_en"].i(), hl = (size_t)k["alto_b"].i(); if (hl && hi + hl <= hb.size() && leeOnda(&hb[hi], hl, (int)k["alto_n"].i(), r.h)) r.hn = (int)k["alto_n"].i(); else r.h.clear(); rec_.push_back(std::move(r)); }
    std::stable_sort(rec_.begin(), rec_.end(), [](const Recorte& a, const Recorte& b) { return a.zona != b.zona ? a.zona < b.zona : a.half > b.half; });   // de grueso a fino
    for (auto& r : rec_) if (r.zona == (int)zon_.size()) zon_.push_back({r.dir, std::cos(r.half * 1.4143 / body(EARTH).radius)});
}
// Lugar de una direccion en el plano del recorte, de -1 a 1; el peso cae a cero antes del borde.
static inline double lugar(const Recorte& r, const dvec3& d, double& x, double& y) { const double u = dot(d, r.dir); if (u < .9) return 0; const double q = body(EARTH).radius / (u * r.half); x = dot(d, r.enu.c[0]) * q; y = dot(d, r.enu.c[1]) * q; const double m = maxv(std::fabs(x), std::fabs(y)); return m >= .98 ? 0 : 1 - smoothstep(.84, .98, m); }
template <class T> static inline double bilineal(const T* p, int n, double x, double y) { x = (x * .5 + .5) * n - .5; y = (y * .5 + .5) * n - .5; const int i = clampv((int)std::floor(x), 0, n - 2), j = clampv((int)std::floor(y), 0, n - 2); const double fx = saturate(x - i), fy = saturate(y - j); const T* q = p + (size_t)j * n + i; return mixd(mixd(q[0], q[1], fx), mixd(q[n], q[n + 1], fx), fy); }
static inline double bicubico(const float* p, int n, double x, double y, double& rango) { x = (x * .5 + .5) * n - .5; y = (y * .5 + .5) * n - .5; const int i = clampv((int)std::floor(x), 1, n - 3), j = clampv((int)std::floor(y), 1, n - 3); double a[4], b[4], v = 0; auto cr = [](double t, double* w) { w[0] = ((-t + 2) * t - 1) * t * .5; w[1] = ((3 * t - 5) * t * t + 2) * .5; w[2] = ((-3 * t + 4) * t + 1) * t * .5; w[3] = (t - 1) * t * t * .5; }; cr(x - i, a); cr(y - j, b); float lo = 1e9f, hi = -1e9f; for (int k = 0; k < 4; k++) { const float* q = p + (size_t)(j - 1 + k) * n + i - 1; v += b[k] * (a[0] * q[0] + a[1] * q[1] + a[2] * q[2] + a[3] * q[3]); for (int c = 0; c < 4; c++) { lo = minv(lo, q[c]); hi = maxv(hi, q[c]); } } rango = hi - lo; return v; }
bool Terrain::shore(const dvec3& dir, double w, Orilla& o) const {
    int z = -1; for (size_t i = 0; i < zon_.size(); i++) if (dot(dir, zon_[i].first) > zon_[i].second) z = (int)i; if (z < 0) return false;
    o.agua = w; o.mar = maxv(0., 2 * w - 1); o.alto = maxv(0., 1 - 2 * w); o.d = (2 * w - 1) * 2400; for (auto& r : rec_) { if (r.zona != z) continue; double x, y; const double f = lugar(r, dir, x, y); if (f <= 0) continue; const double v = bilineal(r.agua.data(), r.n, x, y) / 255, s = 2 * v - 1, t = std::fabs(s);
        o.agua = mixd(o.agua, v, f); o.d = mixd(o.d, mixd(r.orilla * s * t, s > 0 ? maxv(r.orilla, o.d) : -maxv(r.orilla, -o.d), smoothstep(.86, 1., t)), f); /* lejos de la orilla sigue la cuenta del recorte mas ancho */ o.k = maxv(o.k, f); if (r.hn) { double ra; const double h = bicubico(r.h.data(), r.hn, x, y, ra), pa = r.half * 2 / r.hn; o.h = o.kh > 0 ? mixd(o.h, h, f) : h; o.kh = maxv(o.kh, f); o.paso = mixd(o.paso, pa, f); o.liso = mixd(o.liso, 1 - saturate(ra / (.09 * pa)), f); } }
    o.tierra = smoothstep(12., 400., -o.d); return o.k > 0;
}
void Terrain::setCropColor(size_t i, std::vector<u8>&& rgb) { if (i >= rec_.size() || i > 31 || (rgbOk_ >> i & 1) || rgb.size() != (size_t)rec_[i].n * rec_[i].n * 3) return; rec_[i].rgb = std::move(rgb); rgbOk_ |= 1u << i; ver_++; }
bool Terrain::cropColor(const dvec3& dir, vec3& c) const {
    static const std::vector<float> G = [] { std::vector<float> g(256); for (int i = 0; i < 256; i++) g[(size_t)i] = srgbToLin(i / 255.f); return g; }(); int z = -1; for (size_t i = 0; i < zon_.size(); i++) if (dot(dir, zon_[i].first) > zon_[i].second) z = (int)i; if (z < 0) return false; bool hay = false;
    const u32 ok = rgbOk_; for (size_t e = 0; e < rec_.size() && e < 32; e++) { const Recorte& r = rec_[e]; if (r.zona != z || !(ok >> e & 1)) continue; double x, y; const float f = (float)lugar(r, dir, x, y); if (f <= 0) continue; const int n = r.n; const double u = (x * .5 + .5) * n - .5, v = (y * .5 + .5) * n - .5; const int i = clampv((int)std::floor(u), 0, n - 2), j = clampv((int)std::floor(v), 0, n - 2); const float fx = (float)saturate(u - i), fy = (float)saturate(v - j); vec3 q; for (int k = 0; k < 3; k++) { const u8* p = &r.rgb[((size_t)j * n + i) * 3 + k]; const u8* s = p + (size_t)n * 3; const float a = G[p[0]] + (G[p[3]] - G[p[0]]) * fx, b = G[s[0]] + (G[s[3]] - G[s[0]]) * fx; q[k] = a + (b - a) * fy; } c = c + (q - c) * f; hay = hay || f > .5f; }
    return hay;
}

} // namespace ig

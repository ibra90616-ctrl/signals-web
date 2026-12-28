// Ignis — monumentos: donde va cada uno, que edificios del mapa reemplaza y que lugar ocupa.
#include "core/core.h"
#include "sim/body.h"
#include "sim/monumentos.h"
#include "sim/mundo_dentro.h"
#include "sim/terrain.h"

namespace ig {

dvec2 MonuM::aMapa(const vec2& p) const { const double c = std::cos((double)rumbo), s = std::sin((double)rumbo); return {(p.x * c + p.y * s) * esc, (p.y * c - p.x * s) * esc}; }

const std::vector<MonuM>& monumentosM() {
    static const std::vector<MonuM> L = [] {
        std::vector<MonuM> o; std::string tx, err; Json j; if (!fs::readText(fs::data("mundo/monumentos.json"), tx) || !Json::parse(tx, j, &err)) { LOGI("monumentos: no se pudo leer la lista (%s)", err.c_str()); return o; }
        for (auto& e : j.arr()) {
            MonuM m; m.malla = e["malla"].str(); m.es = e["es"].str(); m.en = e["en"].str(m.es); m.la = e["la"].num(); m.lo = e["lo"].num(); m.rumbo = (float)(e["rumbo"].num() * DEG); m.esc = (float)e["esc"].num(1); m.sube = (float)e["sube"].num(0); m.plana = (float)e["plana"].num(0); m.alt = e["alt"].num(-1e9); m.rep = maxv(1, e["rep"].i(1)); m.inclina = (float)(e["inclina"].num(0) * DEG); m.hacia = (float)(e["hacia"].num(0) * DEG); if (e["reloj"].isArr()) m.reloj = vec2((float)e["reloj"][(size_t)0].num(), (float)e["reloj"][1].num()); m.dir = geoDir(m.la * DEG, m.lo * DEG); m.m = merc::of(m.dir); if (m.malla.empty()) continue;
            for (auto& q : e["quita"].arr()) { MonuM::Quita z; z.c = vec2((float)q[(size_t)0].num(), (float)q[1].num()); z.r = (float)q[2].num(); if (q.size() > 3) z.area = (float)q[3].num(); if (q.size() > 4) z.desde = (float)q[4].num(); m.quita.push_back(z); }
            for (auto& q : e["cuerpos"].arr()) { MonuM::Cuerpo z; z.z0 = (float)q[(size_t)0].num(); z.z1 = (float)q[1].num(); std::vector<float> v; for (size_t i = 2; i < q.size(); i++) v.push_back((float)q[i].num()); if (v.size() == 4) z.p = {{v[0], v[1]}, {v[2], v[1]}, {v[2], v[3]}, {v[0], v[3]}}; /* dos esquinas: un rectangulo */ else for (size_t i = 0; i + 1 < v.size(); i += 2) z.p.push_back({v[i], v[i + 1]}); if (z.p.size() < 3) continue;
                for (int k = 0; k < m.rep; k++) { const float a = (float)(TAU * k / m.rep), c = std::cos(a), s = std::sin(a); MonuM::Cuerpo w = z; for (auto& p : w.p) p = vec2(p.x * c - p.y * s, p.x * s + p.y * c); m.cuerpos.push_back(w); } }
            m.r = 20; for (auto& q : m.quita) m.r = maxv(m.r, length(q.c) + q.r); for (auto& c : m.cuerpos) for (auto& p : c.p) m.r = maxv(m.r, length(p) * m.esc); m.r = maxv(m.r, m.plana * 1.4f); o.push_back(std::move(m)); }
        return o; }();
    return L;
}

double pisoMonu(const MonuM& m) { return (m.alt > -1e8 ? m.alt : Terrain::get().height(EARTH, m.dir, .25)) + m.sube; }

// Lo que el mapa trae donde va un monumento se saca; quedan sus cuerpos, que ocupan el lugar y frenan pero no se dibujan (clase 20)
void Armador::monumentos(std::vector<const EdifCrudo*>& li, std::vector<EdifCrudo>& mas) const {
    const double U = T.S / 4096; int num = 0; for (auto& m : monumentosM()) {
        num++; const double X = (m.m.x * 16384 - T.x) * 4096, Y = (m.m.y * 16384 - T.y) * 4096, R = m.r / U + 64; if (X < -R || Y < -R || X > 4096 + R || Y > 4096 + R) continue;
        for (auto& q : m.quita) { const dvec2 c = m.aMapa(q.c); const double qx = X + c.x / U, qy = Y - c.y / U, rr = sqr(q.r / U); size_t n = 0; for (auto* e : li) { bool sale = false; if (!e->an.empty() && !e->an[0].empty()) { const auto& a = e->an[0]; double sx = 0, sy = 0, A = 0; for (size_t i = 0, k = a.size() - 1; i < a.size(); k = i++) { sx += a[i].first; sy += a[i].second; A += (double)a[k].first * a[i].second - (double)a[i].first * a[k].second; } sx /= (double)a.size(); sy /= (double)a.size(); sale = sqr(sx - qx) + sqr(sy - qy) < rr && std::fabs(A) * .5 * U * U < q.area && (q.desde < 0 || e->minimo >= q.desde || e->alto > q.desde); } if (!sale) li[n++] = e; } li.resize(n); }
        if (P.todo) for (size_t k = 0; k < m.cuerpos.size(); k++) { const auto& b = m.cuerpos[k]; EdifCrudo e; e.id = 0x4D4F4E5500000000ull | (u64)num << 16 | k; e.clase = 20; e.techo = 1; e.minimo = b.z0 > .5f ? b.z0 * m.esc : 0.f; e.alto = b.z1 * m.esc; std::vector<std::pair<int, int>> p; for (auto& w : b.p) { const dvec2 c = m.aMapa(w); p.push_back({(int)std::lround(X + c.x / U), (int)std::lround(Y - c.y / U)}); } e.an.push_back(std::move(p)); mas.push_back(std::move(e)); } }
}
// Alrededor de los que lo piden, el suelo es parejo: el radar les deja una loma (son mas altos que lo que tienen al lado). W: puntos por lado de g, con m de margen. niv: a que altura quedo cada uno (la primera vez se llena, despues se respeta)
void Armador::explanadas(std::vector<float>& g, int W, int m, std::vector<float>& niv) const {
    struct Llano { dvec2 m; float plana; double alt; }; static const std::vector<Llano> L = [] { std::vector<Llano> o; for (auto& q : monumentosM()) if (q.plana > 0) o.push_back({q.m, q.plana, q.alt}); o.push_back({merc::of(geoDir(20.6835 * DEG, -88.5690 * DEG)), 200, 37}); /* la explanada del Castillo de Chichen Itza */ return o; }();
    const double d = T.S / (W - 1 - 2 * m); const bool nue = niv.empty(); if (nue) niv.assign(L.size(), -1e9f); for (size_t k = 0; k < L.size(); k++) {
        const auto& q = L[k]; const double X = (q.m.x * 16384 - T.x) * T.S / d + m, Y = (1 - (q.m.y * 16384 - T.y)) * T.S / d + m, r = q.plana / d, R = maxv(r * 1.45, r + 2.2); if (X < -R || Y < -R || X > W + R || Y > W + R) continue;
        if (nue) { double s = 0; int n = 0; for (int a = 0; a < 48; a++) { const double t = TAU * a / 48, x = X + std::cos(t) * (r + .5 * (R - r)), y = Y + std::sin(t) * (r + .5 * (R - r)); const int i = (int)std::lround(x), j = (int)std::lround(y); if (i < 0 || j < 0 || i >= W || j >= W) continue; s += g[(size_t)j * W + i]; n++; } if (q.alt > -1e8) niv[k] = (float)q.alt; else if (n == 48) niv[k] = (float)(s / n); } /* la tesela que no lo ve entero no lo toca; el margen alcanza para que las dos de un borde lo vean igual */
        const float z = niv[k]; if (z < -1e8f) continue; for (int j = maxv(0, (int)(Y - R)); j <= minv(W - 1, (int)(Y + R) + 1); j++) for (int i = maxv(0, (int)(X - R)); i <= minv(W - 1, (int)(X + R) + 1); i++) { float& v = g[(size_t)j * W + i]; v = lerp(z, v, (float)smoothstep(r, R, std::hypot(i - X, j - Y))); } }
}

} // namespace ig

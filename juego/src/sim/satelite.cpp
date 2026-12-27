// Las fotos del satelite: que ventanas hacen falta, que bloques del GeoTIFF las cubren, y de las bandas medidas al color que ve el ojo (la misma receta que herramientas/planetas/procesar.py).
#include "sim/satelite.h"
#include "sim/body.h"
#include "sim/mundo.h"
#include "sim/teselas.h"
#include "core/core.h"
#include "core/red.h"
#include <condition_variable>
#include <deque>
#include <mutex>
#include <thread>

namespace ig {

static constexpr int GR[Satelite::NIV] = {12000, 3000, 750}, TB = 1024; static const double HASTA[Satelite::NIV] = {26e3, 95e3, 420e3};   // puntos por grado, lado de los bloques y altura hasta la que sirve cada ventana

// ---------- De la medida al color ----------
struct Tablas { u8 a[4096]; float l[256]; Tablas() { for (int i = 0; i < 4096; i++) { const double q = i / 4095., v = q * q; a[i] = (u8)clampv((int)std::lround((v <= .0031308 ? v * 12.92 : 1.055 * std::pow(v, 1 / 2.4) - .055) * 255), 0, 255); } for (int i = 0; i < 256; i++) l[i] = srgbToLin((float)i / 255.f); } };
static const Tablas& tab() { static const Tablas t; return t; }
static inline u8 aSrgb(float v) { return tab().a[(int)(std::sqrt(clampv(v, 0.f, 1.f)) * 4095.f + .5f)]; }
static inline void revela(const float* b, u8* o) { // b: reflectancia en rojo, verde, azul e infrarrojo cercano
    const float r = b[0], g = b[1], a = b[2], n = b[3]; if (r + g + a <= 0) { o[0] = o[1] = o[2] = o[3] = 0; return; }
    auto ojo = [](float r_, float g_, float a_) { return vec3(-.192f * a_ + .564f * g_ + .629f * r_, .265f * a_ + .724f * g_ + .011f * r_, 1.427f * a_ - .412f * g_ - .014f * r_); }; const float nd = (n - r) / maxv(n + r, 1e-3f), nw = (g - n) / maxv(g + n, 1e-3f), bri = smoothstep(0.f, .07f, (r - n) / maxv(r + n, 1e-3f)) * smoothstep(-.06f, 0.f, (a - r) / maxv(a + r, 1e-3f)) * (1 - smoothstep(.16f, .24f, n)) /* mar con reflejo del sol: parejo en los tres colores y cae en el infrarrojo, que en tierra siempre sube */, ag = maxv(bri, smoothstep(.02f, .22f, nw) * (1 - smoothstep(.07f, .13f, n)));
    float v = clampv((nd - .34f) / .42f, 0.f, 1.f); v = v * v * (3 - 2 * v) * .72f * clampv((.16f - g) / .08f, 0.f, 1.f); vec3 c = ojo(r, g, a); for (int k = 0; k < 3; k++) c[k] = maxv(c[k], .002f); const float Y = .2126f * c.x + .7152f * c.y + .0722f * c.z; c = c * (1 - v) + vec3(.76f, 1.12f, .50f) * (Y * v);
    if (ag > 0) { const float s = minv(n, .05f) * .8f + maxv(0.f, minv(n, .2f) - .05f); vec3 w = ojo(maxv(r - s, r * .22f), maxv(g - s, g * .22f), maxv(a - s, a * .22f)); w = vec3(maxv(w.x, .0026f), maxv(w.y, .0060f), maxv(w.z, .0080f)) * .92f; c = c + (w - c) * ag; }   // el agua: sin el brillo del sol, que es lo que devuelve en el infrarrojo
    o[0] = aSrgb(c.x); o[1] = aSrgb(c.y); o[2] = aSrgb(c.z); o[3] = (u8)(255.f - 127.f * ag + .5f);   // 255 tierra, 128 agua, 0 sin dato: asi entre el agua y lo que falta no queda un hilo de tierra
}
static void mitad(const u8* s, int w, std::vector<u8>& o) { // un nivel mas chico: el promedio de los que tienen dato
    const int n = w / 2; const float* L = tab().l; o.resize((size_t)n * n * 4); for (int y = 0; y < n; y++) for (int x = 0; x < n; x++) { const u8* p = s + ((size_t)y * 2 * w + (size_t)x * 2) * 4; const u8* q[4] = {p, p + 4, p + (size_t)w * 4, p + (size_t)w * 4 + 4}; float c[3] = {0, 0, 0}; int a = 0, k = 0; for (auto* z : q) if (z[3]) { for (int i = 0; i < 3; i++) c[i] += L[z[i]]; a += z[3]; k++; } u8* d = &o[((size_t)y * n + x) * 4]; if (k < 2) { d[0] = d[1] = d[2] = d[3] = 0; continue; } for (int i = 0; i < 3; i++) d[i] = aSrgb(c[i] / (float)k); d[3] = (u8)(a / k); }
}

bool FotoSat::uv(const dvec3& d, double& u, double& v) const { // la misma cuenta que satelite() en zonas.glsl
    const double x = dot(d, enu.c[0]), y = dot(d, enu.c[1]), z = dot(d, c); if (z < .9) return false; const double A = z * co - y * se; if (A < 1e-3) return false; const double t = x / A, D = A * std::sqrt(1 + t * t), e = x * x / (A + D), q = (y - se * e) / (z + co * e); u = (t - t * t * t / 3) * kx + .5; v = .5 - (q - q * q * q / 3) * ky; return u > 0 && v > 0 && u < 1 && v < 1;
}

// ---------- Los hilos ----------
struct Satelite::Impl {
    struct Nivel { int W = 0, tb = 0; std::vector<u64> of, sz; }; struct Cab { std::mutex m; bool lista = false; double otra = 0; std::string url, nom; std::vector<Nivel> n; };   // el indice de un archivo de un grado por un grado; sin niveles: ahi no hay foto (mar abierto)
    struct Obra { std::unique_ptr<FotoSat> f; int k = 0, tot = 0; std::atomic<int> faltan{0}; std::atomic<bool> corta{false}; bool primera = false; }; using ObraP = std::shared_ptr<Obra>;
    struct Tarea { ObraP o; int a = 0, g = 0, bx = 0, by = 0, X = 0, Y = 0; double pr = 0; };   // X, Y: punto de la cuadricula donde empieza el grado
    Satelite& S; mutable std::mutex m; std::condition_variable cv; bool salir = false; std::vector<std::thread> h; std::vector<Tarea> cola; ObraP ob[NIV]; double otra[NIV] = {}; u32 ver = 0; std::string raiz; std::unordered_map<int, std::shared_ptr<Cab>> cabs; std::deque<std::pair<double, const FotoSat*>> viejas; std::atomic<u64> bloques{0};
    explicit Impl(Satelite& s) : S(s) {}

    bool abre(Cab& c) { // con su candado puesto
        std::vector<u8> b; const int r = recurso(c.url, "fotos/" + c.nom + "/cab.bin", b, 0, 32768); if (r < 0) return false; if (!r || b.size() < 16) return true; const bool big = b[2] == 43; auto leeN = [&](u64 p, int n) { u64 v = 0; if (p + (u64)n <= b.size()) memcpy(&v, &b[(size_t)p], (size_t)n); return v; }; if (b[0] != 'I' || b[1] != 'I') return true;
        for (u64 p = big ? leeN(8, 8) : leeN(4, 4); p && p + 8 < b.size();) { const u64 n = big ? leeN(p, 8) : leeN(p, 2); const u64 q = p + (big ? 8 : 2), s = big ? 20 : 12; Nivel z; int comp = 0; for (u64 i = 0; i < n && i < 100; i++) { const u64 e = q + i * s; const int tag = (int)leeN(e, 2), ty = (int)leeN(e + 2, 2); const u64 c1 = big ? leeN(e + 4, 8) : leeN(e + 4, 4); u64 v = e + (big ? 12 : 8); const int un = ty == 3 ? 2 : ty == 16 ? 8 : ty == 4 ? 4 : 1; if (c1 * (u64)un > (big ? 8u : 4u)) v = big ? leeN(v, 8) : leeN(v, 4);
                if (tag == 256) z.W = (int)leeN(v, un); else if (tag == 259) comp = (int)leeN(v, un); else if (tag == 322) z.tb = (int)leeN(v, un); else if (tag == 324 || tag == 325) { auto& w = tag == 324 ? z.of : z.sz; if (c1 > 400 || v + c1 * (u64)un > b.size()) continue; for (u64 j = 0; j < c1; j++) w.push_back(leeN(v + j * (u64)un, un)); } }
            if (z.tb == TB && comp == 8 && !z.of.empty() && z.of.size() == z.sz.size()) c.n.push_back(std::move(z)); p = big ? leeN(q + n * s, 8) : leeN(q + n * s, 4); }
        if (c.n.empty()) LOGW("fotos: no entiendo %s", c.nom.c_str()); return true;
    }
    std::shared_ptr<Cab> cabeza(int a, int g) { // a, g: esquina suroeste en grados. Vacio: no hay internet
        std::shared_ptr<Cab> c; { std::lock_guard<std::mutex> l(m); auto& q = cabs[(a + 90) * 400 + g + 180]; if (!q) { q = std::make_shared<Cab>(); const std::string la = strf("%c%02d", a < 0 ? 'S' : 'N', std::abs(a)); q->nom = la + strf("%c%03d", g < 0 ? 'W' : 'E', std::abs(g)); q->url = raiz + la + "/ESA_WorldCover_10m_2021_v200_" + q->nom + "_S2RGBNIR.tif"; } c = q; }
        std::lock_guard<std::mutex> l(c->m); if (!c->lista) { if (nowSeconds() < c->otra) return nullptr; c->lista = abre(*c); if (!c->lista) { c->otra = nowSeconds() + 5; return nullptr; } } return c;
    }
    bool bloque(const Tarea& t) { // baja un bloque y lo copia donde va; falso: fallo la red
        FotoSat& f = *t.o->f; auto c = cabeza(t.a, t.g); if (!c) return false; const Nivel* z = nullptr; for (auto& q : c->n) if (q.W == f.gr) z = &q; if (!z) return true; const int nx = (z->W + TB - 1) / TB, i = t.by * nx + t.bx; if ((size_t)i >= z->of.size() || !z->sz[(size_t)i]) return true;
        std::vector<u8> b; const int r = recurso(c->url, strf("fotos/%s/%d_%d.bin", c->nom.c_str(), f.gr, i), b, z->of[(size_t)i], z->sz[(size_t)i], false); if (r <= 0) return false; if (t.o->corta) return true; std::vector<u16> p((size_t)TB * TB * 4); if (!inflateZlib(b.data(), b.size(), (u8*)p.data(), p.size() * 2)) { LOGW("fotos: bloque danado %s %d", c->nom.c_str(), i); return true; } bloques++;
        const int N = FotoSat::N, s = f.sal, X = t.X + t.bx * TB, Y = t.Y + t.by * TB, w = minv(TB, z->W - t.bx * TB), al = minv(TB, z->W - t.by * TB), y0 = maxv(0, f.y0 - Y), y1 = minv(al, f.y0 + N - Y); for (int y = y0; y < y1; y++) { u16* q = &p[(size_t)y * TB * 4]; for (int x = 4; x < TB * 4; x++) q[x] = (u16)(q[x] + q[x - 4]);
            u8* d = &f.px[(size_t)(Y + y - f.y0) * N * 4]; const int i0 = maxv(0, (X - f.x0 + s - 1) / s), i1 = minv(N, (X + w - f.x0) / s); for (int k = i0; k < i1; k++) { const int x = f.x0 + k * s - X; if (x < 0 || x + s > w) continue; float e[4] = {0, 0, 0, 0}; for (int j = 0; j < s; j++) for (int v = 0; v < 4; v++) e[v] += q[(x + j) * 4 + v]; const float es = 1.f / (10000.f * (float)s); for (float& v : e) v *= es; revela(e, d + (size_t)k * 4); } } return true;
    }
    void termina(const ObraP& o) { // el ultimo bloque: niveles chicos y a publicar
        if (o->corta) return; FotoSat* f = o->f.get(); int w = FotoSat::N; const u8* s = f->px.data(); f->mip.reserve(12); while (w > 1) { f->mip.emplace_back(); mitad(s, w, f->mip.back()); s = f->mip.back().data(); w /= 2; }
        const dvec3 c = f->c; const int k = o->k; const double r1 = PI / GR[k] / 180 * FotoSat::N * .5 * 1.42 * body(EARTH).radius; { std::lock_guard<std::mutex> l(m); if (o->corta) return; f->ver = ++ver; otra[k] = f->falta ? nowSeconds() + 12 : 1e18; const FotoSat* a = S.v_[k].exchange(o->f.release(), std::memory_order_acq_rel); const double t = nowSeconds(); if (a) viejas.push_back({t + 12, a}); if (ob[k] == o) ob[k] = nullptr; } if (o->primera && k != 1) Mundo::get().avisa(c, r1);   // recien ahora se sabe el color de este lugar: la vegetacion se acomoda
    }
    void corre() {
        std::unique_lock<std::mutex> l(m); for (;;) { cv.wait(l, [&] { return salir || !cola.empty(); }); if (salir) return; size_t j = 0; for (size_t i = 1; i < cola.size(); i++) if (cola[i].pr < cola[j].pr) j = i; Tarea t = std::move(cola[j]); cola[j] = std::move(cola.back()); cola.pop_back(); l.unlock();
            if (!t.o->corta && !bloque(t) && !t.o->corta) t.o->f->falta = true; if (--t.o->faltan == 0) termina(t.o); t.o = nullptr; l.lock(); }
    }
    void empieza(int k, int X, int Y, int sal) { // con el candado puesto. X, Y: el punto del centro
        const int N = FotoSat::N, gr = GR[k]; auto o = std::make_shared<Obra>(); o->k = k; o->f = std::make_unique<FotoSat>(); FotoSat& f = *o->f; f.niv = k; f.gr = gr; f.sal = sal; f.x0 = (int)std::floor((double)(X - N * sal / 2) / (64 * sal) + .5) * 64 * sal; f.y0 = clampv((int)std::floor((double)(Y - N / 2) / 64 + .5) * 64, 0, 180 * gr - N);
        const double lo = ((f.x0 + N * sal * .5) / gr - 180) * DEG, la = (90 - (f.y0 + N * .5) / gr) * DEG; f.c = geoDir(la, lo); f.enu = enuBasis(f.c); f.se = std::sin(la); f.co = std::cos(la); f.kx = gr / (N * sal * DEG); f.ky = gr / (N * DEG); f.px.assign((size_t)N * N * 4, 0);
        int cx0 = 0, cx1 = 0, cy0 = 0, cy1 = 0; const FotoSat* v = S.foto(k); if (v && v->sal == sal && !v->falta) { // lo que ya estaba en la anterior se copia
            cx0 = maxv(f.x0, v->x0); cx1 = minv(f.x0, v->x0) + N * sal; cy0 = maxv(f.y0, v->y0); cy1 = minv(f.y0, v->y0) + N; if (cx1 > cx0 && cy1 > cy0) for (int y = cy0; y < cy1; y++) memcpy(&f.px[((size_t)(y - f.y0) * N + (size_t)((cx0 - f.x0) / sal)) * 4], &v->px[((size_t)(y - v->y0) * N + (size_t)((cx0 - v->x0) / sal)) * 4], (size_t)((cx1 - cx0) / sal) * 4); else cx0 = cx1 = cy0 = cy1 = 0; }
        o->primera = cx1 <= cx0; if (ob[k]) { ob[k]->corta = true; std::erase_if(cola, [&](const Tarea& t) { return t.o == ob[k]; }); } auto piso = [](int a, int b) { return a >= 0 ? a / b : -((-a + b - 1) / b); }; int n = 0; std::vector<Tarea> T;
        for (int gy = f.y0 / gr; gy <= (f.y0 + N - 1) / gr; gy++) for (int gx = piso(f.x0, gr); gx <= piso(f.x0 + N * sal - 1, gr); gx++) for (int by = 0; by * TB < gr; by++) for (int bx = 0; bx * TB < gr; bx++) { const int x0 = maxv(f.x0, gx * gr + bx * TB), x1 = minv(f.x0 + N * sal, gx * gr + minv(gr, (bx + 1) * TB)), y0 = maxv(f.y0, gy * gr + by * TB), y1 = minv(f.y0 + N, gy * gr + minv(gr, (by + 1) * TB)); if (x1 <= x0 || y1 <= y0 || (x0 >= cx0 && x1 <= cx1 && y0 >= cy0 && y1 <= cy1)) continue;
            Tarea t; t.o = o; t.a = 89 - gy; t.g = (((gx % 360) + 360) % 360) - 180; t.bx = bx; t.by = by; t.X = gx * gr; t.Y = gy * gr; const double ex = ((x0 + x1) * .5 - (f.x0 + N * sal * .5)) / (N * sal), ey = ((y0 + y1) * .5 - (f.y0 + N * .5)) / N; t.pr = (k == 2 ? 0 : k == 0 ? 1.2 : 2.6) + std::hypot(ex, ey) * 2; T.push_back(std::move(t)); n++; }
        o->tot = o->faltan = n; ob[k] = o; otra[k] = 1e18; for (auto& t : T) cola.push_back(std::move(t)); if (!n) { o->faltan = 1; Tarea t; t.o = o; t.a = 95; cola.push_back(std::move(t)); } cv.notify_all();   // nada nuevo que bajar: igual la termina un hilo
    }
};

Satelite::Satelite() : i_(std::make_unique<Impl>(*this)) {}
Satelite::~Satelite() { para(); }
Satelite& Satelite::get() { static Satelite s; return s; }
void Satelite::mira(const dvec3& cam, double alt) {
    if (!on) return; Impl& I = *i_; if (I.h.empty()) { if (!red::available()) { on = false; return; } std::string t, e; Json j; if (fs::readText(fs::data("mundo/fuentes.json"), t)) Json::parse(t, j, &e); I.raiz = j["fotos"].str(); if (I.raiz.empty()) { on = false; return; } I.salir = false; for (int k = 0; k < clampv(hilos, 1, 8); k++) I.h.emplace_back([&I] { I.corre(); }); }
    const dvec3 d = normalize(cam); const double z = clampv(d.z, -1., 1.), la = std::asin(z) / DEG, lo = std::atan2(d.y, d.x) / DEG, co = std::sqrt(1 - z * z), t = nowSeconds(); std::lock_guard<std::mutex> l(I.m); while (!I.viejas.empty() && I.viejas.front().first < t) { delete I.viejas.front().second; I.viejas.pop_front(); } if (std::fabs(la) > 82) return;
    for (int k : {2, 0, 1}) { if (alt > HASTA[k]) continue; const int N = FotoSat::N, gr = GR[k]; const double X = (lo + 180) * gr, Y = (90 - la) * gr; const FotoSat* f = I.ob[k] ? I.ob[k]->f.get() : foto(k); int sal = co > .58 ? 1 : co > .29 ? 2 : 4; double lejos = 9; if (f) { if (f->sal != sal && co > (f->sal == 1 ? .54 : f->sal == 2 ? .27 : 0) && co < (f->sal == 1 ? 2 : f->sal == 2 ? .62 : .31)) sal = f->sal; double x = X - (f->x0 + N * f->sal * .5); if (x > 180. * gr) x -= 360. * gr; if (x < -180. * gr) x += 360. * gr; lejos = maxv(std::fabs(x) / (N * f->sal), std::fabs(Y - (f->y0 + N * .5)) / N); if (f->sal != sal) lejos = 9; }
        if (lejos > (I.ob[k] ? .45 : .15) || (!I.ob[k] && t > I.otra[k])) I.empieza(k, (int)X, (int)Y, sal); }
}
bool Satelite::color(const dvec3& dir, vec3& c) const {
    const float* L = tab().l; bool hay = false; for (int k = NIV - 1; k >= 0; k--) { const FotoSat* f = foto(k); double u, v; if (!f || !f->uv(dir, u, v)) continue; const double b = maxv(std::fabs(u - .5), std::fabs(v - .5)) * 2; const float w = (float)(1 - smoothstep(.84, .98, b)); if (w <= 0) continue; const int N = FotoSat::N; const double x = u * N - .5, y = v * N - .5; const int i = clampv((int)std::floor(x), 0, N - 2), j = clampv((int)std::floor(y), 0, N - 2); const float fx = (float)saturate(x - i), fy = (float)saturate(y - j); const u8* p = &f->px[((size_t)j * N + i) * 4]; const u8* q[4] = {p, p + 4, p + (size_t)N * 4, p + (size_t)N * 4 + 4}; const float g[4] = {(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy};
        vec3 s; float a = 0; for (int n = 0; n < 4; n++) { const float h = q[n][3] ? g[n] : 0; for (int z = 0; z < 3; z++) s[z] += L[q[n][z]] * h; a += h; } if (a < .02f) continue; c = c + (s / a - c) * (w * a); hay = hay || w * a > .5f; } return hay;
}
double Satelite::listo(int k) const { if (!on) return 1; Impl& I = *i_; std::lock_guard<std::mutex> l(I.m); if (I.ob[k]) return I.ob[k]->tot ? 1 - (double)I.ob[k]->faltan / I.ob[k]->tot : .99; return foto(k) ? 1 : 0; }
std::string Satelite::estado() const { Impl& I = *i_; std::lock_guard<std::mutex> l(I.m); std::string s = "fotos"; for (int k = 0; k < NIV; k++) { const FotoSat* f = foto(k); s += strf(" %d:%s", GR[k], f ? (f->falta ? "a medias" : "si") : "no"); if (I.ob[k]) s += strf("(%d/%d)", I.ob[k]->tot - I.ob[k]->faltan, I.ob[k]->tot); } return s + strf(", %llu bloques", (unsigned long long)I.bloques); }
void Satelite::apaga() { Impl& I = *i_; std::lock_guard<std::mutex> l(I.m); for (auto& o : I.ob) { if (o) o->corta = true; o = nullptr; } I.cola.clear(); const double t = nowSeconds(); for (auto& v : v_) if (const FotoSat* a = v.exchange(nullptr, std::memory_order_acq_rel)) I.viejas.push_back({t + 12, a}); }
void Satelite::para() { apaga(); Impl& I = *i_; { std::lock_guard<std::mutex> l(I.m); I.salir = true; } if (!I.h.empty()) { red::cut(true); I.cv.notify_all(); for (auto& h : I.h) h.join(); I.h.clear(); red::cut(false); } for (auto& v : I.viejas) delete v.second; I.viejas.clear(); }

} // namespace ig

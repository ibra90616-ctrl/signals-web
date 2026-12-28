#include "core/core.h"
#include <cstdarg>
#include <chrono>
#include <filesystem>
#include <fstream>
#include <unordered_set>
#define STBI_NO_HDR
#define STBI_NO_LINEAR
#include "stb/stb_image.h"

namespace ig {

// ---------- Registro ----------
static std::mutex gLogM; static FILE* gLogF = nullptr;
void setLogFile(const std::string& p) {
#ifdef _WIN32
    gLogF = _wfopen(std::filesystem::path(std::u8string(p.begin(), p.end())).c_str(), L"w");   // rutas con acentos
#else
    gLogF = fopen(p.c_str(), "w");
#endif
}
void (*gOnFatal)(const char*) = nullptr;   // lo pone sys::install (plat/system.cpp): ventana de aviso e informe
void logf(LogLevel l, const char* fmt, ...) {
    char b[2048]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a);
    const char* t = l == LogLevel::Info ? "[i]" : l == LogLevel::Warn ? "[!]" : "[X]";
    std::lock_guard<std::mutex> g(gLogM);
    fprintf(stderr, "%s %s\n", t, b);
    if (gLogF) { fprintf(gLogF, "%8.3f %s %s\n", nowSeconds(), t, b); fflush(gLogF); }
}
void fatal(const char* fmt, ...) {
    char b[2048]; va_list a; va_start(a, fmt); vsnprintf(b, sizeof b, fmt, a); va_end(a);
    LOGE("FATAL: %s", b);
    if (gOnFatal) gOnFatal(b);
    std::fflush(nullptr); std::_Exit(3);
}
std::string durStr(double s) {
    if (!std::isfinite(s)) return "--"; const long long t = (long long)std::llround(maxv(0., s)); if (t < 100) return strf("%lld s", t); if (t < 3600) return strf("%lld min %02lld s", t / 60, t % 60); if (t < 86400) return strf("%lld h %02lld min", t / 3600, t / 60 % 60); return strf("%lld d %lld h", t / 86400, t / 3600 % 24);
}
std::string strf(const char* fmt, ...) {
    va_list a; va_start(a, fmt); va_list c; va_copy(c, a); int n = vsnprintf(nullptr, 0, fmt, a); va_end(a);
    std::string s((size_t)maxv(n, 0), 0); vsnprintf(s.data(), s.size() + 1, fmt, c); va_end(c); return s;
}
double nowSeconds() {
    static const auto t0 = std::chrono::steady_clock::now();
    return std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
}

// ---------- Hilos ----------
Jobs& Jobs::get() { static Jobs j; return j; }
void Jobs::start(int n) { if (!th_.empty()) return; quit_ = false; for (int i = 0; i < n; i++) th_.emplace_back([this] { run(); }); }
void Jobs::stop() { { std::lock_guard<std::mutex> g(m_); quit_ = true; q_.clear(); } cv_.notify_all(); for (auto& t : th_) t.join(); th_.clear(); pending_ = 0; }
void Jobs::push(std::function<void()> f, bool front) {
    pending_++;
    if (th_.empty()) { f(); pending_--; return; }
    { std::lock_guard<std::mutex> g(m_); if (front) q_.push_front(std::move(f)); else q_.push_back(std::move(f)); }
    cv_.notify_one();
}
void Jobs::run() {
    for (;;) {
        std::function<void()> f;
        { std::unique_lock<std::mutex> g(m_); cv_.wait(g, [this] { return quit_ || !q_.empty(); }); if (quit_) return; f = std::move(q_.front()); q_.pop_front(); }
        f(); pending_--;
    }
}
void Jobs::parallelFor(int n, int grain, const std::function<void(int, int)>& f) {
    if (n <= 0) return;
    if (th_.empty() || n <= grain) { f(0, n); return; }
    struct St { std::atomic<int> next{0}, done{0}; int total; std::mutex m; std::condition_variable cv; };
    auto st = std::make_shared<St>(); int blocks = (n + grain - 1) / grain; st->total = blocks;
    const auto* pf = &f;
    auto work = [st, pf, n, grain, blocks] {
        for (;;) {
            int b = st->next.fetch_add(1); if (b >= blocks) return;
            (*pf)(b * grain, minv(n, (b + 1) * grain));
            if (st->done.fetch_add(1) + 1 == blocks) { std::lock_guard<std::mutex> g(st->m); st->cv.notify_all(); }
        }
    };
    int k = minv((int)th_.size(), blocks - 1);
    for (int i = 0; i < k; i++) push(work, true);
    work();
    std::unique_lock<std::mutex> g(st->m); st->cv.wait(g, [&] { return st->done.load() == st->total; });
}

// ---------- Archivos ----------
namespace fs {
namespace sf = std::filesystem;
static std::string gData, gUser;
static sf::path P(const std::string& p) { return sf::path(std::u8string(p.begin(), p.end())); }
bool exists(const std::string& p) { std::error_code e; return sf::exists(P(p), e); }
void init(const std::string& exeDir) {
    std::vector<std::string> c = {exeDir + "datos/", exeDir + "../datos/", exeDir + "../../datos/", exeDir + "../juego/datos/", "datos/", "juego/datos/"};
    if (const char* e = getenv("IGNIS_DATOS")) c.insert(c.begin(), std::string(e) + "/");
    for (auto& p : c) if (exists(p + "piezas.json")) { gData = p; LOGI("datos: %s", p.c_str()); return; }
    fatal("No se encontro la carpeta 'datos' junto al ejecutable.");
}
const std::string& dataDir() { return gData; }
std::string data(const std::string& r) { return gData + r; }
// Que archivos de cache/ se usaron: cada version prepara los suyos, y los de la anterior quedarian ocupando disco para siempre
static std::mutex mUsa; static std::unordered_set<std::string> gUsa;
static void usa(const std::string& p) { static const std::string C = "cache/"; if (gUser.empty() || p.compare(0, gUser.size(), gUser) != 0 || p.compare(gUser.size(), C.size(), C) != 0) return; std::lock_guard<std::mutex> g(mUsa); gUsa.insert(p.substr(gUser.size() + C.size())); }
u64 limpiaCache(double dias) {
    if (gUser.empty()) return 0; std::lock_guard<std::mutex> g(mUsa); if (gUsa.empty()) return 0; const auto ya = sf::file_time_type::clock::now(); u64 total = 0; int n = 0; std::vector<sf::path> fuera; std::error_code e;
    for (auto& i : sf::directory_iterator(P(gUser + "cache/"), e)) { std::error_code q; if (!i.is_regular_file(q)) continue; auto u = i.path().filename().u8string(), x = i.path().extension().u8string(); const std::string s(u.begin(), u.end()), ext(x.begin(), x.end()); if (ext != ".bc" && ext != ".bct" && ext != ".bca" && ext != ".rel" && ext != ".bin" && ext != ".tmp") continue;
        const auto t = sf::last_write_time(i.path(), q); if (q) continue; const double d = std::chrono::duration<double>(ya - t).count() / 86400; if (gUsa.count(s)) { if (d > 1) sf::last_write_time(i.path(), ya, q); /* sigue en uso: la cuenta empieza de nuevo */ } else if (d >= dias) fuera.push_back(i.path()); }
    for (auto& p : fuera) { std::error_code q; const u64 b = (u64)sf::file_size(p, q); if (!q && sf::remove(p, q)) { total += b; n++; } } if (n) LOGI("cache: %d archivos viejos borrados, %.0f MB", n, (double)total / 1e6); return total;
}
bool read(const std::string& p, std::vector<u8>& out) {
    usa(p); std::ifstream f(P(p), std::ios::binary | std::ios::ate); if (!f) return false;
    std::streamsize n = f.tellg(); f.seekg(0); out.resize((size_t)n); if (n) f.read((char*)out.data(), n); return (bool)f;
}
bool readText(const std::string& p, std::string& out) { std::vector<u8> b; if (!read(p, b)) return false; out.assign((char*)b.data(), b.size()); return true; }
bool makeDirs(const std::string& p) { std::error_code e; sf::create_directories(P(p), e); return !e; }
bool writeAtomic(const std::string& p, const void* d, size_t n) {
    usa(p); std::string t = p + ".tmp";
    { std::ofstream f(P(t), std::ios::binary); if (!f) return false; f.write((const char*)d, (std::streamsize)n); if (!f) return false; }
    std::error_code e; sf::rename(P(t), P(p), e); if (e) { sf::remove(P(p), e); sf::rename(P(t), P(p), e); } return !e;
}
std::vector<std::string> list(const std::string& dir, const std::string& ext) {
    std::vector<std::string> r; std::error_code e;
    for (auto& i : sf::directory_iterator(P(dir), e)) { auto u = i.path().filename().u8string(); std::string s(u.begin(), u.end()); if (s.size() >= ext.size() && s.compare(s.size() - ext.size(), ext.size(), ext) == 0) r.push_back(s); }
    std::sort(r.begin(), r.end()); return r;
}
bool remove(const std::string& p) { std::error_code e; return sf::remove(P(p), e); }
void setUserDir(const std::string& p) { gUser = p; makeDirs(p); }
const std::string& userDir() { return gUser; }
}
bool inflateZlib(const u8* src, size_t n, u8* dst, size_t dstN) {
    if (n > 2 && src[0] == 'L') return inflateLzma(src, n, dst, dstN);
    return stbi_zlib_decode_buffer((char*)dst, (int)dstN, (const char*)src, (int)n) == (int)dstN;
}

// ---------- JSON ----------
const Json& Json::operator[](const char* k) const { static const Json z; for (auto& p : o_) if (p.first == k) return p.second; return z; }
Json& Json::set(const std::string& k, Json v) { t_ = Obj; for (auto& p : o_) if (p.first == k) { p.second = std::move(v); return *this; } o_.emplace_back(k, std::move(v)); return *this; }
Json& Json::push(Json v) { t_ = Arr; a_.push_back(std::move(v)); return *this; }
static void jstr(std::string& o, const std::string& s) {
    o += '"';
    for (char c : s) { switch (c) { case '"': o += "\\\""; break; case '\\': o += "\\\\"; break; case '\n': o += "\\n"; break; case '\t': o += "\\t"; break; case '\r': break;
        default: if ((u8)c < 32) o += strf("\\u%04x", c); else o += c; } }
    o += '"';
}
void Json::write(std::string& o, int ind, int lvl) const {
    auto nl = [&](int l) { if (ind) { o += '\n'; o.append((size_t)(ind * l), ' '); } };
    switch (t_) {
        case Null: o += "null"; break; case Bool: o += n_ != 0 ? "true" : "false"; break;
        case Num: if (!std::isfinite(n_)) o += "0"; else if (n_ == std::floor(n_) && std::fabs(n_) < 1e15) o += strf("%lld", (long long)n_); else { char b[40]; for (int k = 15; k < 18; k++) { snprintf(b, sizeof b, "%.*g", k, n_); if (std::strtod(b, nullptr) == n_) break; } o += b; } break;   /* lo mas corto que se lee igual */
        case Str: jstr(o, s_); break;
        case Arr: { o += '['; bool simple = true; for (auto& e : a_) if (e.t_ == Arr || e.t_ == Obj) simple = false;
            for (size_t i = 0; i < a_.size(); i++) { if (i) o += ','; if (!simple) nl(lvl + 1); a_[i].write(o, ind, lvl + 1); } if (!simple && !a_.empty()) nl(lvl); o += ']'; break; }
        case Obj: o += '{'; for (size_t i = 0; i < o_.size(); i++) { if (i) o += ','; nl(lvl + 1); jstr(o, o_[i].first); o += ind ? ": " : ":"; o_[i].second.write(o, ind, lvl + 1); } if (!o_.empty()) nl(lvl); o += '}'; break;
    }
}
std::string Json::dump(int indent) const { std::string o; write(o, indent, 0); return o; }
namespace {
struct JP {
    const char* p; const char* e; std::string err; int depth = 0;
    void ws() { for (;;) { while (p < e && (*p == ' ' || *p == '\n' || *p == '\t' || *p == '\r')) p++; if (p + 1 < e && p[0] == '/' && p[1] == '/') { while (p < e && *p != '\n') p++; } else return; } }
    bool fail(const char* m) { if (err.empty()) err = m; return false; }
    bool str(std::string& s) {
        if (p >= e || *p != '"') return fail("se esperaba texto"); p++;
        while (p < e && *p != '"') {
            if (*p == '\\' && p + 1 < e) { p++; switch (*p) { case 'n': s += '\n'; break; case 't': s += '\t'; break; case 'r': break; case 'b': case 'f': break;
                case 'u': { if (e - p < 5) return fail("escape"); u32 c = (u32)strtoul(std::string(p + 1, p + 5).c_str(), nullptr, 16); p += 4;
                    if (c < 0x80) s += (char)c; else if (c < 0x800) { s += (char)(0xC0 | (c >> 6)); s += (char)(0x80 | (c & 63)); } else { s += (char)(0xE0 | (c >> 12)); s += (char)(0x80 | ((c >> 6) & 63)); s += (char)(0x80 | (c & 63)); } break; }
                default: s += *p; } p++; }
            else s += *p++;
        }
        if (p >= e) return fail("texto sin cerrar"); p++; return true;
    }
    bool val(Json& o) {
        ws(); if (p >= e) return fail("fin inesperado"); if (++depth > 200) return fail("demasiado anidado");
        bool r = val2(o); depth--; return r;
    }
    bool val2(Json& o) {
        if (*p == '{') { o = Json::object(); p++; ws(); if (p < e && *p == '}') { p++; return true; }
            for (;;) { ws(); std::string k; if (!str(k)) return false; ws(); if (p >= e || *p != ':') return fail("se esperaba :"); p++; Json v; if (!val(v)) return false; o.set(k, std::move(v)); ws();
                if (p < e && *p == ',') { p++; ws(); if (p < e && *p == '}') { p++; return true; } continue; } if (p < e && *p == '}') { p++; return true; } return fail("objeto mal formado"); } }
        if (*p == '[') { o = Json::array(); p++; ws(); if (p < e && *p == ']') { p++; return true; }
            for (;;) { Json v; if (!val(v)) return false; o.push(std::move(v)); ws(); if (p < e && *p == ',') { p++; ws(); if (p < e && *p == ']') { p++; return true; } continue; } if (p < e && *p == ']') { p++; return true; } return fail("arreglo mal formado"); } }
        if (*p == '"') { std::string s; if (!str(s)) return false; o = Json(std::move(s)); return true; }
        if (e - p >= 4 && !strncmp(p, "true", 4)) { p += 4; o = Json(true); return true; }
        if (e - p >= 5 && !strncmp(p, "false", 5)) { p += 5; o = Json(false); return true; }
        if (e - p >= 4 && !strncmp(p, "null", 4)) { p += 4; o = Json(); return true; }
        char* q; double d = strtod(p, &q); if (q == p) return fail("valor invalido"); p = q; o = Json(d); return true;
    }
};
}
bool Json::parse(const std::string& t, Json& out, std::string* err) {
    JP j{t.data(), t.data() + t.size(), {}, 0}; bool ok = j.val(out);
    if (!ok && err) { int ln = 1; for (const char* c = t.data(); c < j.p; c++) if (*c == '\n') ln++; *err = j.err + strf(" (linea %d)", ln); } return ok;
}
Json toJson(const dvec3& v) { Json a = Json::array(); a.push(v.x); a.push(v.y); a.push(v.z); return a; }
dvec3 toVec3(const Json& j, const dvec3& d) { return j.size() >= 3 ? dvec3(j[(size_t)0].num(), j[1].num(), j[2].num()) : d; }
Json toJson(const dquat& q) { Json a = Json::array(); a.push(q.x); a.push(q.y); a.push(q.z); a.push(q.w); return a; }
dquat toQuat(const Json& j) { return j.size() >= 4 ? normalize(dquat(j[(size_t)0].num(), j[1].num(), j[2].num(), j[3].num())) : dquat(); }

// ---------- Matematica no inline ----------
mat4 transpose(const mat4& m) { mat4 r; for (int i = 0; i < 4; i++) for (int j = 0; j < 4; j++) r.c[i][j] = m.c[j][i]; return r; }
mat4 inverse(const mat4& m) {
    double a[4][8]; for (int r = 0; r < 4; r++) for (int c = 0; c < 4; c++) { a[r][c] = m.c[c][r]; a[r][c + 4] = r == c; }
    for (int i = 0; i < 4; i++) {
        int p = i; for (int r = i + 1; r < 4; r++) if (std::fabs(a[r][i]) > std::fabs(a[p][i])) p = r;
        if (p != i) for (int c = 0; c < 8; c++) std::swap(a[i][c], a[p][c]);
        double d = a[i][i]; if (std::fabs(d) < 1e-300) return mat4();
        for (int c = 0; c < 8; c++) a[i][c] /= d;
        for (int r = 0; r < 4; r++) if (r != i) { double f = a[r][i]; if (f != 0) for (int c = 0; c < 8; c++) a[r][c] -= f * a[i][c]; }
    }
    mat4 o; for (int r = 0; r < 4; r++) for (int c = 0; c < 4; c++) o.c[c][r] = (float)a[r][c + 4]; return o;
}
mat4 perspectiveRevInf(float fovy, float aspect, float zn) {
    float f = 1.0f / std::tan(fovy / 2); mat4 m;
    m.c[0] = {f / aspect, 0, 0, 0}; m.c[1] = {0, f, 0, 0}; m.c[2] = {0, 0, 0, -1}; m.c[3] = {0, 0, zn, 0}; return m;
}
mat4 orthoZO(float l, float r, float b, float t, float n, float f) {
    mat4 m; m.c[0] = {2 / (r - l), 0, 0, 0}; m.c[1] = {0, 2 / (t - b), 0, 0}; m.c[2] = {0, 0, -1 / (f - n), 0};
    m.c[3] = {-(r + l) / (r - l), -(t + b) / (t - b), -n / (f - n), 1}; return m;
}
mat4 viewRot(const vec3& r, const vec3& u, const vec3& f) {
    mat4 m; m.c[0] = {r.x, u.x, -f.x, 0}; m.c[1] = {r.y, u.y, -f.y, 0}; m.c[2] = {r.z, u.z, -f.z, 0}; m.c[3] = {0, 0, 0, 1}; return m;
}
u32 octEncode(const vec3& n0) {
    float s = std::fabs(n0.x) + std::fabs(n0.y) + std::fabs(n0.z); vec3 n = s > 0 ? n0 / s : vec3(0, 0, 1); float x = n.x, y = n.y;
    if (n.z < 0) { float a = (1 - std::fabs(y)) * (x >= 0 ? 1.f : -1.f), b = (1 - std::fabs(x)) * (y >= 0 ? 1.f : -1.f); x = a; y = b; }
    i16 ix = (i16)std::lround(clampv(x, -1.f, 1.f) * 32767.f), iy = (i16)std::lround(clampv(y, -1.f, 1.f) * 32767.f);
    return (u32)(u16)ix | ((u32)(u16)iy << 16);
}
vec3 octDecode(u32 e) {
    float x = (i16)(e & 0xFFFF) / 32767.f, y = (i16)(e >> 16) / 32767.f; vec3 n(x, y, 1 - std::fabs(x) - std::fabs(y));
    if (n.z < 0) { float a = (1 - std::fabs(n.y)) * (n.x >= 0 ? 1.f : -1.f), b = (1 - std::fabs(n.x)) * (n.y >= 0 ? 1.f : -1.f); n.x = a; n.y = b; }
    return normalize(n);
}

// ---------- Ruido ----------
static inline double fade(double t) { return t * t * t * (t * (t * 6 - 15) + 10); }
static inline double dfade(double t) { return 30 * t * t * (t * (t - 2) + 1); }
static const double G3[16][3] = {{1,1,0},{-1,1,0},{1,-1,0},{-1,-1,0},{1,0,1},{-1,0,1},{1,0,-1},{-1,0,-1},{0,1,1},{0,-1,1},{0,1,-1},{0,-1,-1},{1,1,0},{-1,1,0},{0,-1,1},{0,-1,-1}};
double noise3(const dvec3& p, u32 seed) {
    double fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
    i32 ix = (i32)(i64)fx, iy = (i32)(i64)fy, iz = (i32)(i64)fz; double x = p.x - fx, y = p.y - fy, z = p.z - fz;
    double u = fade(x), v = fade(y), w = fade(z);
    auto g = [&](int a, int b, int c) { const double* q = G3[hash3(ix + a, iy + b, iz + c, seed) >> 28]; return q[0] * (x - a) + q[1] * (y - b) + q[2] * (z - c); };
    double x00 = mixd(g(0,0,0), g(1,0,0), u), x10 = mixd(g(0,1,0), g(1,1,0), u), x01 = mixd(g(0,0,1), g(1,0,1), u), x11 = mixd(g(0,1,1), g(1,1,1), u);
    return mixd(mixd(x00, x10, v), mixd(x01, x11, v), w);
}
double noise3d(const dvec3& p, dvec3& gr, u32 seed) {
    double fx = std::floor(p.x), fy = std::floor(p.y), fz = std::floor(p.z);
    i32 ix = (i32)(i64)fx, iy = (i32)(i64)fy, iz = (i32)(i64)fz; double x = p.x - fx, y = p.y - fy, z = p.z - fz;
    double u = fade(x), v = fade(y), w = fade(z), du = dfade(x), dv = dfade(y), dw = dfade(z);
    double n[8]; dvec3 g[8];
    for (int i = 0; i < 8; i++) { int a = i & 1, b = (i >> 1) & 1, c = i >> 2; const double* q = G3[hash3(ix + a, iy + b, iz + c, seed) >> 28]; g[i] = {q[0], q[1], q[2]}; n[i] = q[0] * (x - a) + q[1] * (y - b) + q[2] * (z - c); }
    double k0 = n[0], k1 = n[1] - n[0], k2 = n[2] - n[0], k3 = n[4] - n[0], k4 = n[0] - n[1] - n[2] + n[3], k5 = n[0] - n[2] - n[4] + n[6], k6 = n[0] - n[1] - n[4] + n[5], k7 = -n[0] + n[1] + n[2] - n[3] + n[4] - n[5] - n[6] + n[7];
    dvec3 gg = lerp(lerp(lerp(g[0], g[1], u), lerp(g[2], g[3], u), v), lerp(lerp(g[4], g[5], u), lerp(g[6], g[7], u), v), w);
    gr = gg + dvec3(du * (k1 + k4 * v + k6 * w + k7 * v * w), dv * (k2 + k5 * w + k4 * u + k7 * w * u), dw * (k3 + k6 * u + k5 * v + k7 * u * v));
    return k0 + k1 * u + k2 * v + k3 * w + k4 * u * v + k5 * v * w + k6 * w * u + k7 * u * v * w;
}
double fbm(const dvec3& p0, int oct, double lac, double gain, u32 seed) { double s = 0, a = 1; dvec3 p = p0; for (int i = 0; i < oct; i++) { s += a * noise3(p, seed + (u32)i * 17u); p *= lac; a *= gain; } return s; }
double ridged(const dvec3& p0, int oct, double lac, double gain, u32 seed) {
    double s = 0, a = 1, prev = 1; dvec3 p = p0;
    for (int i = 0; i < oct; i++) { double n = 1 - std::fabs(noise3(p, seed + (u32)i * 17u)) * 1.6; n = n < 0 ? 0 : n; n *= n; s += a * n * prev; prev = n; p *= lac; a *= gain; } return s;
}
double noise2(double x, double y, u32 seed) { return noise3({x, y, 0.37}, seed); }
double fbm2(double x, double y, int oct, u32 seed) { return fbm({x, y, 0.37}, oct, 2.0, 0.5, seed); }

} // namespace ig

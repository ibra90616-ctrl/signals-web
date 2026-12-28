// Ignis — servicios del nucleo: hilos, archivos, JSON, azar y ruido.
#pragma once
#include "core/math.h"
#include <atomic>
#include <mutex>
#include <condition_variable>
#include <thread>
#include <deque>
#include <map>

namespace ig {

// ---------- Hilos de trabajo ----------
class Jobs : NoCopy {
public:
    static Jobs& get();
    void start(int n);
    void stop();
    int threads() const { return (int)th_.size(); }
    void push(std::function<void()> f, bool front = false);
    // Reparte [0,n) en bloques y espera a que terminen (participa tambien el hilo que llama).
    void parallelFor(int n, int grain, const std::function<void(int, int)>& f);
    int pending() const { return pending_.load(); }
private:
    void run();
    std::vector<std::thread> th_; std::deque<std::function<void()>> q_;
    std::mutex m_; std::condition_variable cv_; bool quit_ = false; std::atomic<int> pending_{0};
};

// ---------- Archivos ----------
namespace fs {
void init(const std::string& exeDir);              // localiza la carpeta datos/
const std::string& dataDir();                      // termina en /
std::string data(const std::string& rel);          // ruta completa dentro de datos/
bool exists(const std::string& p);
bool read(const std::string& p, std::vector<u8>& out);
bool readText(const std::string& p, std::string& out);
bool writeAtomic(const std::string& p, const void* d, size_t n); // escribe a .tmp y renombra
bool makeDirs(const std::string& p);
std::vector<std::string> list(const std::string& dir, const std::string& ext);
bool remove(const std::string& p);
void setUserDir(const std::string& p); const std::string& userDir(); // partidas y opciones
u64 limpiaCache(double dias);                      // borra de cache/ lo que esta sesion no uso y nadie toca hace tantos dias (lo que dejan las versiones viejas); devuelve los bytes
}
bool inflateLzma(const u8* src, size_t n, u8* dst, size_t dstN);
bool leeOnda(const u8* src, size_t len, int N, std::vector<float>& a, int chico = 0);   // relieve comprimido (onda.cpp): N x N numeros, N potencia de dos
struct Fotos { int n = 0, capas = 0, canales = 0; std::vector<u8> px; const u8* capa(int k) const { return &px[(size_t)n * n * (size_t)(k * canales)]; } }; bool leeFotos(const std::vector<u8>& b, Fotos& o, int solo = -1, int chico = 0);   // varias capas de n x n; canales intercalados. solo: una capa nada mas; chico: a que lado achicarlas (mucho mas rapido)
bool inflateZlib(const u8* src, size_t n, u8* dst, size_t dstN);   // tambien acepta un bloque LZMA (empieza con 'L')

// ---------- JSON ----------
class Json {
public:
    enum Type { Null, Bool, Num, Str, Arr, Obj };
    Json() = default; Json(bool b) : t_(Bool), n_(b) {} Json(double n) : t_(Num), n_(n) {} Json(int n) : t_(Num), n_(n) {}
    Json(i64 n) : t_(Num), n_((double)n) {} Json(size_t n) : t_(Num), n_((double)n) {}
    Json(const char* s) : t_(Str), s_(s) {} Json(std::string s) : t_(Str), s_(std::move(s)) {}
    static Json array() { Json j; j.t_ = Arr; return j; } static Json object() { Json j; j.t_ = Obj; return j; }
    static bool parse(const std::string& txt, Json& out, std::string* err = nullptr);
    std::string dump(int indent = 0) const;
    Type type() const { return t_; } bool isNull() const { return t_ == Null; } bool isObj() const { return t_ == Obj; } bool isArr() const { return t_ == Arr; }
    double num(double d = 0) const { return t_ == Num || t_ == Bool ? n_ : d; } int i(int d = 0) const { return (int)std::lround(num(d)); }
    bool b(bool d = false) const { return t_ == Bool || t_ == Num ? n_ != 0 : d; }
    const std::string& str() const { static const std::string e; return t_ == Str ? s_ : e; }
    std::string str(const std::string& d) const { return t_ == Str ? s_ : d; }
    size_t size() const { return t_ == Arr ? a_.size() : t_ == Obj ? o_.size() : 0; }
    const Json& operator[](size_t k) const { static const Json z; return k < a_.size() ? a_[k] : z; }
    const Json& operator[](const char* k) const;
    Json& set(const std::string& k, Json v);        // objeto
    Json& push(Json v);                             // arreglo
    const std::vector<std::pair<std::string, Json>>& items() const { return o_; }
    const std::vector<Json>& arr() const { return a_; }
private:
    void write(std::string& o, int ind, int lvl) const;
    Type t_ = Null; double n_ = 0; std::string s_; std::vector<Json> a_; std::vector<std::pair<std::string, Json>> o_;
};
Json toJson(const dvec3& v); dvec3 toVec3(const Json& j, const dvec3& d = {});
Json toJson(const dquat& q); dquat toQuat(const Json& j);

// ---------- Azar ----------
struct Rng {
    u64 s;
    explicit Rng(u64 seed = 1) : s(seed * 0x9E3779B97F4A7C15ull + 0x1234567ull) {}
    u64 next() { s += 0x9E3779B97F4A7C15ull; u64 z = s; z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull; z = (z ^ (z >> 27)) * 0x94D049BB133111EBull; return z ^ (z >> 31); }
    double uni() { return (next() >> 11) * (1.0 / 9007199254740992.0); }
    float unif() { return (float)uni(); }
    double range(double a, double b) { return a + (b - a) * uni(); }
    int irange(int a, int b) { return a + (int)(next() % (u64)(b - a + 1)); } // incluye b
    double gauss() { double u = uni() + 1e-300, v = uni(); return std::sqrt(-2 * std::log(u)) * std::cos(TAU * v); }
    bool chance(double p) { return uni() < p; }
    dvec3 dir() { double z = range(-1, 1), a = range(0, TAU), r = std::sqrt(1 - z * z); return {r * std::cos(a), r * std::sin(a), z}; }
};
inline u32 hash3(i32 x, i32 y, i32 z, u32 seed = 0) {
    u32 h = seed * 0x9E3779B1u ^ (u32)x * 0x85EBCA77u ^ (u32)y * 0xC2B2AE3Du ^ (u32)z * 0x27D4EB2Fu;
    h ^= h >> 15; h *= 0x2C1B3C6Du; h ^= h >> 12; h *= 0x297A2D39u; h ^= h >> 15; return h;
}
inline double hash01(u32 h) { return h * (1.0 / 4294967296.0); }

// ---------- Ruido (entrada en doble precision, estable a escala planetaria) ----------
double noise3(const dvec3& p, u32 seed = 0);                 // gradiente, aprox [-1,1]
double noise3d(const dvec3& p, dvec3& grad, u32 seed = 0);   // con derivada
double fbm(const dvec3& p, int oct, double lac = 2.0, double gain = 0.5, u32 seed = 0);
double ridged(const dvec3& p, int oct, double lac = 2.0, double gain = 0.5, u32 seed = 0);
double noise2(double x, double y, u32 seed = 0);
double fbm2(double x, double y, int oct, u32 seed = 0);

} // namespace ig

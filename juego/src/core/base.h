// Ignis — tipos basicos, registro y utilidades generales.
#pragma once
#include <cstdint>
#include <cstddef>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include <string>
#include <string_view>
#include <vector>
#include <array>
#include <memory>
#include <functional>
#include <unordered_map>
#include <algorithm>
#include <utility>

using u8 = uint8_t;  using u16 = uint16_t; using u32 = uint32_t; using u64 = uint64_t;
using i8 = int8_t;   using i16 = int16_t;  using i32 = int32_t;  using i64 = int64_t;
using f32 = float;   using f64 = double;

namespace ig {

enum class LogLevel { Info, Warn, Error };
void logf(LogLevel l, const char* fmt, ...) __attribute__((format(printf, 2, 3)));
#define LOGI(...) ::ig::logf(::ig::LogLevel::Info, __VA_ARGS__)
#define LOGW(...) ::ig::logf(::ig::LogLevel::Warn, __VA_ARGS__)
#define LOGE(...) ::ig::logf(::ig::LogLevel::Error, __VA_ARGS__)
[[noreturn]] void fatal(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
#define IG_ASSERT(c, ...) do { if (!(c)) ::ig::fatal("fallo interno: %s (%s:%d)", #c, __FILE__, __LINE__); } while (0)

std::string strf(const char* fmt, ...) __attribute__((format(printf, 1, 2)));
std::string durStr(double s);   // "45 s", "12 min 05 s", "3 h 20 min", "12 d 7 h"

// Segundos de reloj real desde el arranque.
double nowSeconds();

struct ScopeTimer {
    const char* name; double t0;
    explicit ScopeTimer(const char* n) : name(n), t0(nowSeconds()) {}
    ~ScopeTimer() { LOGI("%s: %.1f ms", name, (nowSeconds() - t0) * 1000.0); }
};

template <class T> inline T clampv(T x, T a, T b) { return x < a ? a : (x > b ? b : x); }
template <class T> inline T minv(T a, T b) { return a < b ? a : b; }
template <class T> inline T maxv(T a, T b) { return a > b ? a : b; }

// Hash FNV-1a para identificadores de texto.
constexpr u64 hashStr(std::string_view s) {
    u64 h = 1469598103934665603ull;
    for (char c : s) { h ^= (u8)c; h *= 1099511628211ull; }
    return h;
}

struct NoCopy { NoCopy() = default; NoCopy(const NoCopy&) = delete; NoCopy& operator=(const NoCopy&) = delete; };

} // namespace ig

// Ignis — matematica: vectores, matrices y cuaterniones en simple y doble precision.
#pragma once
#include "core/base.h"

namespace ig {

constexpr double PI = 3.14159265358979323846;
constexpr double TAU = 2.0 * PI;
constexpr double DEG = PI / 180.0;
constexpr float PIf = 3.14159265358979f;
constexpr float DEGf = PIf / 180.0f;

template <class T> struct V2 {
    T x{}, y{};
    V2() = default; V2(T a, T b) : x(a), y(b) {} explicit V2(T a) : x(a), y(a) {}
    template <class U> explicit V2(const V2<U>& o) : x((T)o.x), y((T)o.y) {}
    V2 operator+(V2 o) const { return {x + o.x, y + o.y}; } V2 operator-(V2 o) const { return {x - o.x, y - o.y}; }
    V2 operator*(T s) const { return {x * s, y * s}; } V2 operator/(T s) const { return {x / s, y / s}; }
    V2 operator*(V2 o) const { return {x * o.x, y * o.y}; } V2 operator/(V2 o) const { return {x / o.x, y / o.y}; }
    V2 operator-() const { return {-x, -y}; }
    V2& operator+=(V2 o) { x += o.x; y += o.y; return *this; } V2& operator-=(V2 o) { x -= o.x; y -= o.y; return *this; }
    V2& operator*=(T s) { x *= s; y *= s; return *this; }
    bool operator==(const V2& o) const { return x == o.x && y == o.y; }
};
template <class T> struct V3 {
    T x{}, y{}, z{};
    V3() = default; V3(T a, T b, T c) : x(a), y(b), z(c) {} explicit V3(T a) : x(a), y(a), z(a) {}
    template <class U> explicit V3(const V3<U>& o) : x((T)o.x), y((T)o.y), z((T)o.z) {}
    T& operator[](int i) { return (&x)[i]; } const T& operator[](int i) const { return (&x)[i]; }
    V3 operator+(const V3& o) const { return {x + o.x, y + o.y, z + o.z}; }
    V3 operator-(const V3& o) const { return {x - o.x, y - o.y, z - o.z}; }
    V3 operator*(T s) const { return {x * s, y * s, z * s}; } V3 operator/(T s) const { T i = T(1) / s; return {x * i, y * i, z * i}; }
    V3 operator*(const V3& o) const { return {x * o.x, y * o.y, z * o.z}; } V3 operator/(const V3& o) const { return {x / o.x, y / o.y, z / o.z}; }
    V3 operator-() const { return {-x, -y, -z}; }
    V3& operator+=(const V3& o) { x += o.x; y += o.y; z += o.z; return *this; }
    V3& operator-=(const V3& o) { x -= o.x; y -= o.y; z -= o.z; return *this; }
    V3& operator*=(T s) { x *= s; y *= s; z *= s; return *this; } V3& operator/=(T s) { return *this *= T(1) / s; }
    bool operator==(const V3& o) const { return x == o.x && y == o.y && z == o.z; }
    V2<T> xy() const { return {x, y}; }
};
template <class T> struct V4 {
    T x{}, y{}, z{}, w{};
    V4() = default; V4(T a, T b, T c, T d) : x(a), y(b), z(c), w(d) {} V4(const V3<T>& v, T d) : x(v.x), y(v.y), z(v.z), w(d) {}
    explicit V4(T a) : x(a), y(a), z(a), w(a) {}
    T& operator[](int i) { return (&x)[i]; } const T& operator[](int i) const { return (&x)[i]; }
    V4 operator+(const V4& o) const { return {x + o.x, y + o.y, z + o.z, w + o.w}; }
    V4 operator-(const V4& o) const { return {x - o.x, y - o.y, z - o.z, w - o.w}; }
    V4 operator*(T s) const { return {x * s, y * s, z * s, w * s}; }
    V4 operator*(const V4& o) const { return {x * o.x, y * o.y, z * o.z, w * o.w}; }
    V3<T> xyz() const { return {x, y, z}; }
};
template <class T> V2<T> operator*(T s, V2<T> v) { return v * s; }
template <class T> V3<T> operator*(T s, const V3<T>& v) { return v * s; }

using vec2 = V2<float>; using vec3 = V3<float>; using vec4 = V4<float>;
using dvec2 = V2<double>; using dvec3 = V3<double>; using dvec4 = V4<double>;
using ivec2 = V2<int>; using ivec3 = V3<int>;

template <class T> inline T dot(const V2<T>& a, const V2<T>& b) { return a.x * b.x + a.y * b.y; }
template <class T> inline T dot(const V3<T>& a, const V3<T>& b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
template <class T> inline T dot(const V4<T>& a, const V4<T>& b) { return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w; }
template <class T> inline V3<T> cross(const V3<T>& a, const V3<T>& b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
template <class V> inline auto length(const V& v) { return std::sqrt(dot(v, v)); }
template <class V> inline auto length2(const V& v) { return dot(v, v); }
template <class T> inline V3<T> normalize(const V3<T>& v) { T l = length(v); return l > T(0) ? v / l : V3<T>(0, 0, 1); }
template <class T> inline V2<T> normalize(const V2<T>& v) { T l = length(v); return l > T(0) ? v / l : V2<T>(1, 0); }
template <class V> inline auto distance(const V& a, const V& b) { return length(a - b); }
template <class T, class S> inline T lerp(const T& a, const T& b, S t) { return a + (b - a) * t; }
inline double mixd(double a, double b, double t) { return a + (b - a) * t; }
inline float saturate(float x) { return x < 0 ? 0 : (x > 1 ? 1 : x); }
inline double saturate(double x) { return x < 0 ? 0 : (x > 1 ? 1 : x); }
template <class T> inline T smoothstep(T a, T b, T x) { T t = clampv((x - a) / (b - a), T(0), T(1)); return t * t * (T(3) - T(2) * t); }
template <class T> inline T remap(T x, T a, T b, T c, T d) { return c + (d - c) * clampv((x - a) / (b - a), T(0), T(1)); }
template <class T> inline V3<T> vmin(const V3<T>& a, const V3<T>& b) { return {minv(a.x, b.x), minv(a.y, b.y), minv(a.z, b.z)}; }
template <class T> inline V3<T> vmax(const V3<T>& a, const V3<T>& b) { return {maxv(a.x, b.x), maxv(a.y, b.y), maxv(a.z, b.z)}; }
template <class T> inline V3<T> anyPerp(const V3<T>& n) {
    V3<T> a = std::fabs(n.z) < T(0.9) ? V3<T>(0, 0, 1) : V3<T>(1, 0, 0);
    return normalize(cross(a, n));
}
inline double sqr(double x) { return x * x; }
inline double wrapPi(double a) { a = std::fmod(a + PI, TAU); if (a < 0) a += TAU; return a - PI; }
inline double wrapTau(double a) { a = std::fmod(a, TAU); return a < 0 ? a + TAU : a; }

// Matriz 3x3 por columnas.
template <class T> struct M3 {
    V3<T> c[3];
    M3() { c[0] = {1, 0, 0}; c[1] = {0, 1, 0}; c[2] = {0, 0, 1}; }
    M3(const V3<T>& a, const V3<T>& b, const V3<T>& d) { c[0] = a; c[1] = b; c[2] = d; }
    template <class U> explicit M3(const M3<U>& o) { for (int i = 0; i < 3; i++) c[i] = V3<T>(o.c[i]); }
    static M3 diag(T a, T b, T d) { return M3({a, 0, 0}, {0, b, 0}, {0, 0, d}); }
    static M3 zero() { return M3({0, 0, 0}, {0, 0, 0}, {0, 0, 0}); }
    V3<T> operator*(const V3<T>& v) const { return c[0] * v.x + c[1] * v.y + c[2] * v.z; }
    M3 operator*(const M3& o) const { return M3(*this * o.c[0], *this * o.c[1], *this * o.c[2]); }
    M3 operator+(const M3& o) const { return M3(c[0] + o.c[0], c[1] + o.c[1], c[2] + o.c[2]); }
    M3 operator*(T s) const { return M3(c[0] * s, c[1] * s, c[2] * s); }
};
using mat3 = M3<float>; using dmat3 = M3<double>;
template <class T> inline M3<T> transpose(const M3<T>& m) {
    return M3<T>({m.c[0].x, m.c[1].x, m.c[2].x}, {m.c[0].y, m.c[1].y, m.c[2].y}, {m.c[0].z, m.c[1].z, m.c[2].z});
}
template <class T> inline V3<T> tmul(const M3<T>& m, const V3<T>& v) { return {dot(m.c[0], v), dot(m.c[1], v), dot(m.c[2], v)}; } // M^T v
template <class T> inline M3<T> inverse(const M3<T>& m) {
    V3<T> r0 = cross(m.c[1], m.c[2]), r1 = cross(m.c[2], m.c[0]), r2 = cross(m.c[0], m.c[1]);
    T d = dot(m.c[0], r0); T i = d != T(0) ? T(1) / d : T(0);
    return transpose(M3<T>(r0 * i, r1 * i, r2 * i));
}

// Matriz 4x4 por columnas (convencion OpenGL).
struct mat4 {
    vec4 c[4];
    mat4() { c[0] = {1, 0, 0, 0}; c[1] = {0, 1, 0, 0}; c[2] = {0, 0, 1, 0}; c[3] = {0, 0, 0, 1}; }
    mat4(const mat3& r, const vec3& t) { for (int i = 0; i < 3; i++) c[i] = vec4(r.c[i], 0); c[3] = vec4(t, 1); }
    vec4 operator*(const vec4& v) const { return c[0] * v.x + c[1] * v.y + c[2] * v.z + c[3] * v.w; }
    mat4 operator*(const mat4& o) const { mat4 r; for (int i = 0; i < 4; i++) r.c[i] = *this * o.c[i]; return r; }
    const float* data() const { return &c[0].x; }
};
struct dmat4 {
    dvec4 c[4];
    dmat4() { c[0] = {1, 0, 0, 0}; c[1] = {0, 1, 0, 0}; c[2] = {0, 0, 1, 0}; c[3] = {0, 0, 0, 1}; }
};
mat4 inverse(const mat4& m);
mat4 transpose(const mat4& m);
// Perspectiva con profundidad invertida y plano lejano infinito (z: 1 cerca, 0 lejos).
mat4 perspectiveRevInf(float fovy, float aspect, float znear);
mat4 orthoZO(float l, float r, float b, float t, float n, float f); // z de 0 a 1
mat4 viewRot(const vec3& right, const vec3& up, const vec3& fwd);   // solo rotacion: mundo -> camara (-Z al frente)

template <class T> struct Quat {
    T x{0}, y{0}, z{0}, w{1};
    Quat() = default; Quat(T a, T b, T c, T d) : x(a), y(b), z(c), w(d) {}
    template <class U> explicit Quat(const Quat<U>& o) : x((T)o.x), y((T)o.y), z((T)o.z), w((T)o.w) {}
    static Quat axisAngle(const V3<T>& a, T ang) { T s = std::sin(ang / 2); return {a.x * s, a.y * s, a.z * s, std::cos(ang / 2)}; }
    Quat operator*(const Quat& o) const {
        return {w * o.x + x * o.w + y * o.z - z * o.y, w * o.y - x * o.z + y * o.w + z * o.x,
                w * o.z + x * o.y - y * o.x + z * o.w, w * o.w - x * o.x - y * o.y - z * o.z};
    }
    V3<T> operator*(const V3<T>& v) const {
        V3<T> u(x, y, z); V3<T> t = cross(u, v) * T(2); return v + t * w + cross(u, t);
    }
    Quat conj() const { return {-x, -y, -z, w}; }
    Quat operator*(T s) const { return {x * s, y * s, z * s, w * s}; }
    Quat operator+(const Quat& o) const { return {x + o.x, y + o.y, z + o.z, w + o.w}; }
};
using quat = Quat<float>; using dquat = Quat<double>;
template <class T> inline T dot(const Quat<T>& a, const Quat<T>& b) { return a.x * b.x + a.y * b.y + a.z * b.z + a.w * b.w; }
template <class T> inline Quat<T> normalize(const Quat<T>& q) { T l = std::sqrt(dot(q, q)); return l > 0 ? q * (T(1) / l) : Quat<T>(); }
template <class T> inline V3<T> rotInv(const Quat<T>& q, const V3<T>& v) { return q.conj() * v; }
template <class T> inline M3<T> toMat3(const Quat<T>& q) { return M3<T>(q * V3<T>(1, 0, 0), q * V3<T>(0, 1, 0), q * V3<T>(0, 0, 1)); }
template <class T> Quat<T> fromMat3(const M3<T>& m) {
    T t = m.c[0].x + m.c[1].y + m.c[2].z; Quat<T> q;
    if (t > 0) { T s = std::sqrt(t + 1) * 2; q = {(m.c[1].z - m.c[2].y) / s, (m.c[2].x - m.c[0].z) / s, (m.c[0].y - m.c[1].x) / s, s / 4}; }
    else if (m.c[0].x > m.c[1].y && m.c[0].x > m.c[2].z) { T s = std::sqrt(1 + m.c[0].x - m.c[1].y - m.c[2].z) * 2; q = {s / 4, (m.c[0].y + m.c[1].x) / s, (m.c[2].x + m.c[0].z) / s, (m.c[1].z - m.c[2].y) / s}; }
    else if (m.c[1].y > m.c[2].z) { T s = std::sqrt(1 + m.c[1].y - m.c[0].x - m.c[2].z) * 2; q = {(m.c[0].y + m.c[1].x) / s, s / 4, (m.c[1].z + m.c[2].y) / s, (m.c[2].x - m.c[0].z) / s}; }
    else { T s = std::sqrt(1 + m.c[2].z - m.c[0].x - m.c[1].y) * 2; q = {(m.c[2].x + m.c[0].z) / s, (m.c[1].z + m.c[2].y) / s, s / 4, (m.c[0].y - m.c[1].x) / s}; }
    return normalize(q);
}
template <class T> Quat<T> fromTo(const V3<T>& a, const V3<T>& b) { // rotacion minima que lleva a -> b (unitarios)
    T d = dot(a, b);
    if (d < T(-0.999999)) { V3<T> p = anyPerp(a); return {p.x, p.y, p.z, 0}; }
    V3<T> c = cross(a, b); return normalize(Quat<T>(c.x, c.y, c.z, 1 + d));
}
template <class T> Quat<T> slerp(const Quat<T>& a, Quat<T> b, T t) {
    T d = dot(a, b); if (d < 0) { b = b * T(-1); d = -d; }
    if (d > T(0.9995)) return normalize(a * (1 - t) + b * t);
    T th = std::acos(d), s = std::sin(th);
    return a * (std::sin((1 - t) * th) / s) + b * (std::sin(t * th) / s);
}
// Integra una rotacion: q' = exp(w dt / 2) q, con w en el marco del mundo.
inline dquat integrateRot(const dquat& q, const dvec3& w, double dt) {
    double a = length(w) * dt; if (a < 1e-14) return q;
    return normalize(dquat::axisAngle(normalize(w), a) * q);
}

struct AABB {
    vec3 lo{1e30f, 1e30f, 1e30f}, hi{-1e30f, -1e30f, -1e30f};
    void add(const vec3& p) { lo = vmin(lo, p); hi = vmax(hi, p); }
    void add(const AABB& b) { lo = vmin(lo, b.lo); hi = vmax(hi, b.hi); }
    vec3 center() const { return (lo + hi) * 0.5f; } vec3 ext() const { return (hi - lo) * 0.5f; }
    bool valid() const { return hi.x >= lo.x; }
};

// Color sRGB -> lineal.
inline float srgbToLin(float c) { return c <= 0.04045f ? c / 12.92f : std::pow((c + 0.055f) / 1.055f, 2.4f); }
inline vec3 srgb(u32 hex) { return {srgbToLin(((hex >> 16) & 255) / 255.f), srgbToLin(((hex >> 8) & 255) / 255.f), srgbToLin((hex & 255) / 255.f)}; }
u32 octEncode(const vec3& n); // normal en 2x snorm16
vec3 octDecode(u32 e);

} // namespace ig

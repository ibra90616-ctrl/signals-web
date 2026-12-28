#include "core/red.h"
#include <atomic>
#include <mutex>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <winhttp.h>
#else
#include <dlfcn.h>
#endif

namespace ig::red {

static std::atomic<bool> corta{false}, simula{std::getenv("IGNIS_SINRED") != nullptr};   // IGNIS_SINRED=1: como si no hubiera internet
static std::atomic<u64> total{0}; static std::atomic<int> fallos{0}; static const char* QUIEN = "Ignis/1.0";
void cut(bool on) { corta = on; } u64 bytes() { return total; } bool offline() { return fallos >= 3 || simula; } void simulateOffline(bool on) { simula = on; if (!on) fallos = 0; }
static Resp cuenta(Resp r) { if (r.code) { fallos = 0; total += r.body.size(); } else if (!corta) fallos++; return r; }

#ifdef _WIN32
static std::wstring ancho(const std::string& s) { std::wstring w; int n = MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), nullptr, 0); w.resize((size_t)n); MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), w.data(), n); return w; }
struct Sesion {
    HINTERNET s = nullptr; std::mutex m; std::unordered_map<std::string, HINTERNET> con;
    Sesion() {
        s = WinHttpOpen(ancho(QUIEN).c_str(), 4 /* AUTOMATIC_PROXY, Windows 8.1 en adelante */, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0); if (!s) s = WinHttpOpen(ancho(QUIEN).c_str(), WINHTTP_ACCESS_TYPE_DEFAULT_PROXY, WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0); if (!s) return;
        DWORD n = 16; WinHttpSetOption(s, WINHTTP_OPTION_MAX_CONNS_PER_SERVER, &n, sizeof n); DWORD p = WINHTTP_FLAG_SECURE_PROTOCOL_TLS1_2 | 0x2000 /* TLS 1.3 */; if (!WinHttpSetOption(s, WINHTTP_OPTION_SECURE_PROTOCOLS, &p, sizeof p)) { p = WINHTTP_FLAG_SECURE_PROTOCOL_TLS1_2; WinHttpSetOption(s, WINHTTP_OPTION_SECURE_PROTOCOLS, &p, sizeof p); }
    }
    HINTERNET a(const std::string& host, INTERNET_PORT port) { std::lock_guard<std::mutex> g(m); auto& c = con[host]; if (!c) c = WinHttpConnect(s, ancho(host).c_str(), port, 0); return c; }
};
static Sesion& ses() { static Sesion* s = new Sesion; return *s; }   // no se cierra nunca: puede haber hilos bajando mientras el juego termina
bool available() { return ses().s != nullptr; }
Resp get(const std::string& url, u64 off, u64 len, double wait) {
    Resp r; if (corta || simula || !available()) return cuenta(r); size_t a = url.find("://"); if (a == std::string::npos) return r; const bool seg = url.compare(0, 5, "https") == 0; a += 3; size_t b = url.find('/', a); if (b == std::string::npos) return r;
    HINTERNET c = ses().a(url.substr(a, b - a), seg ? INTERNET_DEFAULT_HTTPS_PORT : INTERNET_DEFAULT_HTTP_PORT); if (!c) return cuenta(r); HINTERNET q = WinHttpOpenRequest(c, L"GET", ancho(url.substr(b)).c_str(), nullptr, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, seg ? WINHTTP_FLAG_SECURE : 0); if (!q) return cuenta(r);
    const int ms = (int)(wait * 1000); WinHttpSetTimeouts(q, 10000, 10000, minv(ms, 15000), minv(ms, 15000)); const double fin = nowSeconds() + wait; std::wstring h; if (len) h = ancho(strf("Range: bytes=%llu-%llu", (unsigned long long)off, (unsigned long long)(off + len - 1)));
    if (WinHttpSendRequest(q, h.empty() ? WINHTTP_NO_ADDITIONAL_HEADERS : h.c_str(), h.empty() ? 0 : (DWORD)-1L, WINHTTP_NO_REQUEST_DATA, 0, 0, 0) && WinHttpReceiveResponse(q, nullptr)) {
        DWORD st = 0, n = sizeof st; WinHttpQueryHeaders(q, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, WINHTTP_HEADER_NAME_BY_INDEX, &st, &n, WINHTTP_NO_HEADER_INDEX); r.code = (int)st; if (len) r.body.reserve((size_t)len);
        for (;;) { if (corta || nowSeconds() > fin) { r.code = 0; break; } const size_t k = r.body.size(); r.body.resize(k + 65536); DWORD le = 0; if (!WinHttpReadData(q, &r.body[k], 65536, &le)) { r.code = 0; break; } r.body.resize(k + le); if (!le) break; }
        if (r.ok() && len && r.code == 206 && r.body.size() > len) r.code = 0;
    }
    WinHttpCloseHandle(q); if (!r.code) r.body.clear(); return cuenta(std::move(r));
}
#else
// Solo las pocas funciones de libcurl que hacen falta; los numeros son los de curl/curl.h, que no cambian entre versiones.
enum { URL_ = 10002, RANGE_ = 10007, WFUN = 20011, WDAT = 10001, FOLLOW = 52, TMS = 155, CTMS = 156, NOSIG = 99, UA = 10018, CAINFO = 10065, XFUN = 20219, NOPROG = 43, RCODE = 0x200002 };
struct Curl {
    void* so = nullptr; void* (*init)() = nullptr; int (*set)(void*, int, ...) = nullptr; int (*perform)(void*) = nullptr; int (*info)(void*, int, ...) = nullptr; void (*clean)(void*) = nullptr; void (*reset)(void*) = nullptr; bool ok = false;
    Curl() { for (const char* n : {"libcurl.so.4", "libcurl-gnutls.so.4", "libcurl.so"}) if ((so = dlopen(n, RTLD_NOW | RTLD_LOCAL))) break; if (!so) { LOGW("no esta libcurl: el mundo real queda apagado"); return; } auto f = [&](auto& p, const char* n) { p = reinterpret_cast<std::remove_reference_t<decltype(p)>>(dlsym(so, n)); return p != nullptr; }; int (*gi)(long) = nullptr; ok = f(gi, "curl_global_init") && f(init, "curl_easy_init") && f(set, "curl_easy_setopt") && f(perform, "curl_easy_perform") && f(info, "curl_easy_getinfo") && f(clean, "curl_easy_cleanup") && f(reset, "curl_easy_reset") && gi(3) == 0; }
};
static Curl& cu() { static Curl* c = new Curl; return *c; }
struct Mano { void* h = nullptr; ~Mano() { if (h) cu().clean(h); } };   // una por hilo: guarda la conexion abierta
static size_t junta(char* p, size_t a, size_t b, void* u) { auto* v = (std::vector<u8>*)u; v->insert(v->end(), p, p + a * b); return a * b; }
static int sigue(void*, i64, i64, i64, i64) { return corta ? 1 : 0; }
bool available() { return cu().ok; }
Resp get(const std::string& url, u64 off, u64 len, double wait) {
    Resp r; if (corta || simula || !available()) return cuenta(r); Curl& c = cu(); static thread_local Mano m; if (!m.h) m.h = c.init(); if (!m.h) return cuenta(r); c.reset(m.h); std::string rg = strf("%llu-%llu", (unsigned long long)off, (unsigned long long)(off + len - 1)); static const char* ca = std::getenv("SSL_CERT_FILE") ? std::getenv("SSL_CERT_FILE") : std::getenv("CURL_CA_BUNDLE");
    c.set(m.h, URL_, url.c_str()); if (len) { c.set(m.h, RANGE_, rg.c_str()); r.body.reserve((size_t)len); } c.set(m.h, WFUN, &junta); c.set(m.h, WDAT, &r.body); c.set(m.h, FOLLOW, 1L); c.set(m.h, TMS, (long)(wait * 1000)); c.set(m.h, CTMS, 10000L); c.set(m.h, NOSIG, 1L); c.set(m.h, UA, QUIEN); if (ca) c.set(m.h, CAINFO, ca); c.set(m.h, XFUN, &sigue); c.set(m.h, NOPROG, 0L);
    if (c.perform(m.h) == 0) { long k = 0; c.info(m.h, RCODE, &k); r.code = (int)k; if (r.code == 206 && len && r.body.size() > len) r.code = 0; } if (!r.code) r.body.clear(); return cuenta(std::move(r));
}
#endif

} // namespace ig::red

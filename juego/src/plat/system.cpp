#include "plat/system.h"
#include <SDL3/SDL.h>
#include <cxxabi.h>
#include <csignal>
#include <ctime>
#include <exception>
#include <filesystem>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <dbghelp.h>
#include <shellapi.h>
#include <shlobj.h>
#include <cpuid.h>
#else
#include <cpuid.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <sys/utsname.h>
#include <sys/wait.h>
#include <ucontext.h>
#include <unistd.h>
#include <unwind.h>
#endif
#ifndef IG_VERSION
#define IG_VERSION "0.0.0"
#endif

#ifdef _WIN32
// En las notebooks con dos placas, los controladores buscan estos nombres en el .exe para usar la potente.
extern "C" { __declspec(dllexport) DWORD NvOptimusEnablement = 1; __declspec(dllexport) int AmdPowerXpressRequestHighPerformance = 1; }
#endif

namespace ig {
extern void (*gOnFatal)(const char*); void setLogFile(const std::string& path);   // core.cpp
namespace sys {

static const char* kTitle = "Del Patio a Marte · Backyard to Mars";
static std::string gUser, gExe, gExeDir; static bool gQuiet = false;                       // gQuiet: sin ventanas (pruebas automaticas)
static char gHead[1536], gWhy[768]; static std::atomic<bool> gDown{false};
static struct Note { char k[24], v[200]; } gNotes[12]; static std::mutex gNoteM;

const std::string& userDir() { return gUser; }
const std::string& exeDir() { return gExeDir; }
const char* version() { return IG_VERSION; }
void note(const char* key, const std::string& v) {
    std::lock_guard<std::mutex> g(gNoteM); for (auto& n : gNotes) if (!n.k[0] || !strcmp(n.k, key)) { snprintf(n.v, sizeof n.v, "%s", v.c_str()); snprintf(n.k, sizeof n.k, "%s", key); return; }
}
static void utf8Cut(std::string& s, size_t n) { if (s.size() <= n) return; while (n > 0 && ((u8)s[n] & 0xC0) == 0x80) n--; s.resize(n); }

// ---------- Avisos ----------
static int box(const std::string& text, bool error, const char* b0, const char* b1) {   // devuelve el boton (0 es el de Enter y Escape)
    SDL_MessageBoxButtonData b[2] = {{SDL_MESSAGEBOX_BUTTON_RETURNKEY_DEFAULT | SDL_MESSAGEBOX_BUTTON_ESCAPEKEY_DEFAULT, 0, b0}, {0, 1, b1}};
    SDL_MessageBoxData d{}; d.flags = error ? SDL_MESSAGEBOX_ERROR : SDL_MESSAGEBOX_INFORMATION; d.title = kTitle; d.message = text.c_str(); d.numbuttons = b1 ? 2 : 1; d.buttons = b;
    int id = 0; if (!SDL_ShowMessageBox(&d, &id)) { LOGW("sin ventana de aviso: %s", SDL_GetError()); fprintf(stderr, "\n%s\n", text.c_str()); return 0; } return id;
}
static std::string both(const std::string& es, const std::string& en) { return es + "\n\n———  English  ———\n\n" + en; }
void alert(const std::string& es, const std::string& en, bool error) {
    if (error) LOGE("aviso al jugador: %s", es.c_str()); else LOGI("aviso al jugador: %s", es.c_str()); if (gQuiet) return; box(both(es, en), error, "OK", nullptr);
}

// ---------- Datos de la maquina ----------
static std::string cpuName() {
    unsigned r[12] = {}, m = __get_cpuid_max(0x80000000u, nullptr); if (m < 0x80000004u) return "?"; for (unsigned i = 0; i < 3; i++) __get_cpuid(0x80000002u + i, &r[i * 4], &r[i * 4 + 1], &r[i * 4 + 2], &r[i * 4 + 3]);
    char b[49]; memcpy(b, r, 48); b[48] = 0; std::string s = b; while (!s.empty() && s.back() == ' ') s.pop_back(); size_t a = s.find_first_not_of(' '); return a == std::string::npos ? "?" : s.substr(a);
}

#ifdef _WIN32
// ================================================= Windows =================================================
static std::wstring W(const std::string& s) { int n = MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), nullptr, 0); std::wstring w((size_t)n, 0); MultiByteToWideChar(CP_UTF8, 0, s.data(), (int)s.size(), w.data(), n); return w; }
static std::string U(const wchar_t* w) { int n = WideCharToMultiByte(CP_UTF8, 0, w, -1, nullptr, 0, nullptr, nullptr); if (n <= 1) return {}; std::string s((size_t)n - 1, 0); WideCharToMultiByte(CP_UTF8, 0, w, -1, s.data(), n, nullptr, nullptr); return s; }
static wchar_t gwExe[1024], gwDir[1024], gwBase[1200], gwLog[1024];

static std::string findUser() {
    wchar_t* p = nullptr; std::string s; if (SUCCEEDED(SHGetKnownFolderPath(FOLDERID_RoamingAppData, KF_FLAG_CREATE, nullptr, &p)) && p) s = U(p); if (p) CoTaskMemFree(p); return s.empty() ? std::string() : s + "\\Ignis\\DelPatioAMarte\\";
}
static std::string findExe() { static wchar_t b[2048]; DWORD n = GetModuleFileNameW(nullptr, b, 2048); return n ? U(b) : std::string(); }
static std::string osName() {
    HMODULE nt = GetModuleHandleW(L"ntdll.dll"); OSVERSIONINFOW v{}; v.dwOSVersionInfoSize = sizeof v; typedef LONG(WINAPI * Rtl)(OSVERSIONINFOW*); if (auto f = (Rtl)(void*)GetProcAddress(nt, "RtlGetVersion")) f(&v);
    std::string s = strf("Windows %s (%lu.%lu.%lu)", v.dwBuildNumber >= 22000 ? "11" : v.dwMajorVersion >= 10 ? "10" : "anterior a 10", v.dwMajorVersion, v.dwMinorVersion, v.dwBuildNumber);
    typedef const char*(CDECL * Wv)(); if (auto f = (Wv)(void*)GetProcAddress(nt, "wine_get_version")) s += strf(" sobre Wine %s", f()); return s;
}
static double ramGB() { MEMORYSTATUSEX m{}; m.dwLength = sizeof m; return GlobalMemoryStatusEx(&m) ? (double)m.ullTotalPhys / 1073741824. : 0; }
void openPath(const std::string& p) { if (gQuiet) return; ShellExecuteW(nullptr, L"open", W(p).c_str(), nullptr, nullptr, SW_SHOWNORMAL); }

static void put(HANDLE f, const char* fmt, ...) { static char b[2048]; va_list a; va_start(a, fmt); int n = vsnprintf(b, sizeof b, fmt, a); va_end(a); DWORD w; if (n > 0) WriteFile(f, b, (DWORD)minv(n, (int)sizeof b - 1), &w, nullptr); }
static const char* why(DWORD c) {
    switch (c) { case EXCEPTION_ACCESS_VIOLATION: return "acceso a memoria invalido"; case EXCEPTION_STACK_OVERFLOW: return "se acabo la pila"; case EXCEPTION_ILLEGAL_INSTRUCTION: return "instruccion que el procesador no tiene"; case EXCEPTION_INT_DIVIDE_BY_ZERO: return "division entera por cero";
        case EXCEPTION_IN_PAGE_ERROR: return "error al leer del disco"; case EXCEPTION_PRIV_INSTRUCTION: return "instruccion no permitida"; case EXCEPTION_DATATYPE_MISALIGNMENT: return "dato mal alineado"; case 0xE0494701: return "el juego se detuvo solo"; default: return "excepcion"; }
}
static void where(HANDLE f, int i, DWORD64 a) {
    HMODULE m = nullptr; wchar_t n[512] = L"?"; if (a > 0xffff && GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT, (LPCWSTR)a, &m) && m) GetModuleFileNameW(m, n, 512);
    const wchar_t* b = wcsrchr(n, L'\\'); char c[256]; WideCharToMultiByte(CP_UTF8, 0, b ? b + 1 : n, -1, c, sizeof c, nullptr, nullptr); put(f, "  %2d  %s+0x%llx\r\n", i, c, (unsigned long long)(m ? a - (DWORD64)m : a));
}
static void stack(HANDLE f, CONTEXT c) {
    for (int i = 0; i < 48; i++) {
        where(f, i, c.Rip); DWORD64 base = 0; PRUNTIME_FUNCTION rf = c.Rip ? RtlLookupFunctionEntry(c.Rip, &base, nullptr) : nullptr;
        if (rf) { void* hd = nullptr; DWORD64 ef = 0; RtlVirtualUnwind(UNW_FLAG_NHANDLER, base, c.Rip, rf, &c, &hd, &ef, nullptr); }
        else { DWORD64 r = 0; SIZE_T n = 0; if (!ReadProcessMemory(GetCurrentProcess(), (void*)c.Rsp, &r, 8, &n) || n != 8) break; c.Rip = r; c.Rsp += 8; }
        if (!c.Rip) break;
    }
}
struct Job { EXCEPTION_POINTERS* ep; DWORD tid; }; static Job gJob;
static DWORD WINAPI work(void*) {   // en un hilo aparte: el que fallo puede no tener pila
    SYSTEMTIME t; GetLocalTime(&t); static wchar_t txt[1300], dmp[1300]; wsprintfW(gwBase, L"%s\\fallo-%04d%02d%02d-%02d%02d%02d", gwDir, t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond); wsprintfW(txt, L"%s.txt", gwBase); wsprintfW(dmp, L"%s.dmp", gwBase);
    const EXCEPTION_RECORD& r = *gJob.ep->ExceptionRecord; HANDLE f = CreateFileW(txt, GENERIC_WRITE, FILE_SHARE_READ, nullptr, CREATE_ALWAYS, 0, nullptr);
    if (f != INVALID_HANDLE_VALUE) {
        put(f, "\xEF\xBB\xBF%sFecha: %04d-%02d-%02d %02d:%02d:%02d\r\n", gHead, t.wYear, t.wMonth, t.wDay, t.wHour, t.wMinute, t.wSecond); for (auto& n : gNotes) if (n.k[0]) put(f, "%s: %s\r\n", n.k, n.v);
        put(f, "\r\nMotivo: %s (0x%08lX)", why(r.ExceptionCode), r.ExceptionCode); if (r.ExceptionCode == EXCEPTION_ACCESS_VIOLATION && r.NumberParameters >= 2) put(f, " al %s 0x%llx", r.ExceptionInformation[0] == 1 ? "escribir en" : r.ExceptionInformation[0] == 8 ? "ejecutar" : "leer de", (unsigned long long)r.ExceptionInformation[1]);
        put(f, "\r\n"); if (gWhy[0]) put(f, "Detalle: %s\r\n", gWhy); put(f, "\r\nPila del hilo %lu:\r\n", gJob.tid); stack(f, *gJob.ep->ContextRecord);
        HANDLE l = CreateFileW(gwLog, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, nullptr, OPEN_EXISTING, 0, nullptr);
        if (l != INVALID_HANDLE_VALUE) { LARGE_INTEGER sz; if (GetFileSizeEx(l, &sz) && sz.QuadPart > 12000) { LARGE_INTEGER o; o.QuadPart = sz.QuadPart - 12000; SetFilePointerEx(l, o, nullptr, FILE_BEGIN); } put(f, "\r\nFinal del registro:\r\n"); static char b[4096]; DWORD n = 0, w; while (ReadFile(l, b, sizeof b, &n, nullptr) && n) WriteFile(f, b, n, &w, nullptr); CloseHandle(l); }
        CloseHandle(f);
    }
    if (HMODULE h = LoadLibraryW(L"dbghelp.dll")) {
        typedef BOOL(WINAPI * Mdwd)(HANDLE, DWORD, HANDLE, MINIDUMP_TYPE, PMINIDUMP_EXCEPTION_INFORMATION, PMINIDUMP_USER_STREAM_INFORMATION, PMINIDUMP_CALLBACK_INFORMATION); auto w = (Mdwd)(void*)GetProcAddress(h, "MiniDumpWriteDump");
        HANDLE d = w ? CreateFileW(dmp, GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, 0, nullptr) : INVALID_HANDLE_VALUE; if (d != INVALID_HANDLE_VALUE) { MINIDUMP_EXCEPTION_INFORMATION m{gJob.tid, gJob.ep, FALSE}; BOOL ok = w(GetCurrentProcess(), GetCurrentProcessId(), d, (MINIDUMP_TYPE)(MiniDumpNormal | MiniDumpWithIndirectlyReferencedMemory | MiniDumpWithThreadInfo | MiniDumpWithUnloadedModules), &m, nullptr, nullptr); CloseHandle(d); if (!ok) DeleteFileW(dmp); }
    }
    return 0;
}
static LONG WINAPI onCrash(EXCEPTION_POINTERS* ep) {
    if (gDown.exchange(true)) { Sleep(60000); return EXCEPTION_EXECUTE_HANDLER; }
    gJob = {ep, GetCurrentThreadId()}; if (HANDLE h = CreateThread(nullptr, 512 * 1024, work, nullptr, 0, nullptr)) WaitForSingleObject(h, 20000);
    if (!gQuiet && gwBase[0]) { static wchar_t cmd[2600]; wsprintfW(cmd, L"\"%s\" --aviso-fallo \"%s.txt\"", gwExe, gwBase); STARTUPINFOW si{}; si.cb = sizeof si; PROCESS_INFORMATION pi{}; CreateProcessW(gwExe, cmd, nullptr, nullptr, FALSE, 0, nullptr, nullptr, &si, &pi); }
    TerminateProcess(GetCurrentProcess(), 3); return EXCEPTION_EXECUTE_HANDLER;
}
static void die() { RaiseException(0xE0494701, EXCEPTION_NONCONTINUABLE, 0, nullptr); TerminateProcess(GetCurrentProcess(), 3); }
static void arm() {
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOOPENFILEERRORBOX); ULONG g = 64 * 1024; SetThreadStackGuarantee(&g); SetUnhandledExceptionFilter(onCrash); signal(SIGABRT, [](int) { if (!gWhy[0]) snprintf(gWhy, sizeof gWhy, "abort()"); die(); });
    std::wstring e = W(gExe), d = W(gUser + "fallos"), l = W(gUser + "registro.txt"); lstrcpynW(gwExe, e.c_str(), 1024); lstrcpynW(gwDir, d.c_str(), 1024); lstrcpynW(gwLog, l.c_str(), 1024);
}
static void console() {   // la version final no tiene consola: si se la abrio desde una, escribir ahi
    if (GetStdHandle(STD_ERROR_HANDLE) || !AttachConsole(ATTACH_PARENT_PROCESS)) return; FILE* f = freopen("CONOUT$", "w", stderr); (void)f; f = freopen("CONOUT$", "w", stdout); (void)f; SetConsoleOutputCP(CP_UTF8);
}
static std::vector<std::string> args(int, char**) { int n = 0; std::vector<std::string> r; if (LPWSTR* v = CommandLineToArgvW(GetCommandLineW(), &n)) { for (int i = 0; i < n; i++) r.push_back(U(v[i])); LocalFree(v); } return r; }

#else
// ================================================= Linux =================================================
static char gcExe[1024], gcDir[1024], gcBase[1200], gcLog[1024]; static char gAlt[64 * 1024];

static std::string findUser() { const char* x = getenv("XDG_DATA_HOME"); const char* h = getenv("HOME"); std::string s = x && *x ? std::string(x) : h ? std::string(h) + "/.local/share" : std::string(); return s.empty() ? s : s + "/Ignis/DelPatioAMarte/"; }
static std::string findExe() { char b[1024]; ssize_t n = readlink("/proc/self/exe", b, sizeof b - 1); return n > 0 ? std::string(b, (size_t)n) : std::string(); }
static std::string osName() {
    std::string t, r = "Linux"; if (fs::readText("/etc/os-release", t)) { size_t a = t.find("PRETTY_NAME=\""); if (a != std::string::npos) { a += 13; r = t.substr(a, t.find('"', a) - a); } } utsname u{}; if (!uname(&u)) r += strf(" (nucleo %s)", u.release); return r;
}
static double ramGB() { return (double)sysconf(_SC_PHYS_PAGES) * (double)sysconf(_SC_PAGESIZE) / 1073741824.; }
void openPath(const std::string& p) { if (gQuiet) return; if (pid_t k = fork(); k == 0) { if (fork() == 0) { execlp("xdg-open", "xdg-open", p.c_str(), (char*)nullptr); _exit(1); } _exit(0); } else if (k > 0) waitpid(k, nullptr, 0); }

static void put(int f, const char* fmt, ...) { static char b[2048]; va_list a; va_start(a, fmt); int n = vsnprintf(b, sizeof b, fmt, a); va_end(a); if (n > 0) { ssize_t w = write(f, b, (size_t)minv(n, (int)sizeof b - 1)); (void)w; } }
struct Walk { int f, i; };
static _Unwind_Reason_Code step(_Unwind_Context* c, void* p) {
    auto* w = (Walk*)p; uintptr_t a = _Unwind_GetIP(c); if (!a || w->i >= 48) return _URC_END_OF_STACK; Dl_info d{}; if (dladdr((void*)a, &d) && d.dli_fname) { const char* b = strrchr(d.dli_fname, '/'); put(w->f, "  %2d  %s+0x%zx%s%s\n", w->i, b ? b + 1 : d.dli_fname, (size_t)(a - (uintptr_t)d.dli_fbase), d.dli_sname ? "  " : "", d.dli_sname ? d.dli_sname : ""); } else put(w->f, "  %2d  0x%zx\n", w->i, (size_t)a); w->i++; return _URC_NO_REASON;
}
static void at(int f, const char* k, uintptr_t a) { Dl_info d{}; if (a && dladdr((void*)a, &d) && d.dli_fname) { const char* b = strrchr(d.dli_fname, '/'); put(f, "%s%s+0x%zx\n", k, b ? b + 1 : d.dli_fname, (size_t)(a - (uintptr_t)d.dli_fbase)); } }
static void onSignal(int sig, siginfo_t* si, void* uc) {
    if (gDown.exchange(true)) { sleep(60); _exit(3); }
    time_t now = time(nullptr); tm t{}; localtime_r(&now, &t); snprintf(gcBase, sizeof gcBase, "%s/fallo-%04d%02d%02d-%02d%02d%02d.txt", gcDir, t.tm_year + 1900, t.tm_mon + 1, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec);
    int f = open(gcBase, O_CREAT | O_WRONLY | O_TRUNC | O_CLOEXEC, 0644); if (f >= 0) {
        put(f, "%sFecha: %04d-%02d-%02d %02d:%02d:%02d\n", gHead, t.tm_year + 1900, t.tm_mon + 1, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec); for (auto& n : gNotes) if (n.k[0]) put(f, "%s: %s\n", n.k, n.v);
        put(f, "\nMotivo: %s", sig == SIGSEGV || sig == SIGBUS ? "acceso a memoria invalido" : sig == SIGFPE ? "division entera por cero" : sig == SIGILL ? "instruccion que el procesador no tiene" : "el juego se detuvo solo"); if (sig == SIGSEGV || sig == SIGBUS) put(f, " en 0x%zx", (size_t)si->si_addr); put(f, " (senal %d)\n", sig); if (gWhy[0]) put(f, "Detalle: %s\n", gWhy);
        const greg_t* g = ((ucontext_t*)uc)->uc_mcontext.gregs; at(f, "Lugar: ", (uintptr_t)g[REG_RIP]); if (!g[REG_RIP] && g[REG_RSP]) at(f, "Llamado desde: ", *(const uintptr_t*)g[REG_RSP]);   // salto a una direccion nula
        put(f, "\nPila:\n"); Walk w{f, 0}; _Unwind_Backtrace(step, &w); int l = open(gcLog, O_RDONLY | O_CLOEXEC); if (l >= 0) { off_t z = lseek(l, 0, SEEK_END); lseek(l, z > 12000 ? z - 12000 : 0, SEEK_SET); put(f, "\nFinal del registro:\n"); static char b[4096]; ssize_t n; while ((n = read(l, b, sizeof b)) > 0) { ssize_t k = write(f, b, (size_t)n); (void)k; } close(l); } close(f);
    }
    if (!gQuiet && fork() == 0) { setsid(); sigset_t none; sigemptyset(&none); sigprocmask(SIG_SETMASK, &none, nullptr); execl(gcExe, gcExe, "--aviso-fallo", gcBase, (char*)nullptr); _exit(1); }
    signal(sig, SIG_DFL); raise(sig);
}
static void die() { raise(SIGABRT); _exit(3); }
static void arm() {
    snprintf(gcExe, sizeof gcExe, "%s", gExe.c_str()); snprintf(gcDir, sizeof gcDir, "%sfallos", gUser.c_str()); snprintf(gcLog, sizeof gcLog, "%sregistro.txt", gUser.c_str());
    stack_t s{}; s.ss_sp = gAlt; s.ss_size = sizeof gAlt; sigaltstack(&s, nullptr); struct sigaction a{}; a.sa_sigaction = onSignal; a.sa_flags = SA_SIGINFO | SA_ONSTACK | SA_NODEFER; for (int k : {SIGSEGV, SIGBUS, SIGFPE, SIGILL, SIGABRT}) sigaction(k, &a, nullptr);
}
static void console() {}
static std::vector<std::string> args(int n, char** v) { return {v, v + n}; }
#endif

// ---------- Comun ----------
static void onTerminate() {   // excepcion de C++ que nadie atendio
    if (std::type_info* t = abi::__cxa_current_exception_type()) {
        int st = 0; char* n = abi::__cxa_demangle(t->name(), nullptr, nullptr, &st); try { throw; } catch (const std::exception& e) { snprintf(gWhy, sizeof gWhy, "%s: %s", n ? n : t->name(), e.what()); } catch (...) { snprintf(gWhy, sizeof gWhy, "%s", n ? n : t->name()); } LOGE("excepcion sin atender: %s", gWhy);
    } die();
}
static void onFatal(const char* m) {
    if (strstr(m, "datos")) { alert("No encuentro la carpeta «datos» del juego.\n\nSi lo abriste desde adentro del archivo ZIP, primero descomprimí TODO el ZIP en una carpeta y abrí el juego desde ahí.\nSi lo bajaste de Steam: Propiedades > Archivos instalados > Verificar integridad.",
        "The game's \"datos\" folder is missing.\n\nIf you opened the game from inside the ZIP file, extract the WHOLE ZIP to a folder first and start the game from there.\nOn Steam: Properties > Installed Files > Verify integrity."); return; }
    snprintf(gWhy, sizeof gWhy, "%s", m); if (!gDown) die();
}
static void showCrash(const std::string& rep) {
    size_t cut = rep.find_last_of("/\\"); std::string dir = rep.substr(0, cut), f = rep.substr(cut == std::string::npos ? 0 : cut + 1); int k = box(both("El juego tuvo un problema y se tuvo que cerrar. Perdón.\n\nTus cohetes y partidas guardadas siguen en su lugar.\nQuedó un informe que sirve para arreglarlo (datos del juego y de la PC, nada personal):\n" + f, "The game ran into a problem and had to close. Sorry about that.\n\nYour rockets and saved games are safe.\nA report that helps us fix it was saved (game and PC details, nothing personal):\n" + f), true, "Cerrar / Close", "Abrir carpeta / Open folder"); if (k == 1) openPath(dir);
}
static void clean(const std::string& dir) {   // deja los ultimos 5 fallos
    for (const char* e : {".txt", ".dmp"}) { auto v = fs::list(dir, e); for (size_t i = 0; i + 5 < v.size(); i++) fs::remove(dir + "/" + v[i]); }
}
bool install(int argc, char** argv, int& code) {
    code = 0; gQuiet = getenv("IGNIS_SIN_VENTANAS") != nullptr; auto a = args(argc, argv); console();
    for (size_t i = 1; i < a.size(); i++) { if (a[i] == "--version") { printf("Del Patio a Marte %s\n", IG_VERSION); return false; } if (a[i] == "--aviso-fallo") { if (i + 1 < a.size()) showCrash(a[i + 1]); return false; } }
    gExe = findExe(); gExeDir = gExe.substr(0, gExe.find_last_of("/\\") + 1); gUser = findUser(); if (gUser.empty()) gUser = gExeDir; fs::makeDirs(gUser + "fallos"); clean(gUser + "fallos");
    { std::error_code e; auto P = [](const std::string& s) { return std::filesystem::path(std::u8string(s.begin(), s.end())); }; std::filesystem::remove(P(gUser + "registro-anterior.txt"), e); std::filesystem::rename(P(gUser + "registro.txt"), P(gUser + "registro-anterior.txt"), e); }
    setLogFile(gUser + "registro.txt"); std::string os = osName(), cpu = cpuName(); double ram = ramGB(); utf8Cut(os, 200);
    snprintf(gHead, sizeof gHead, "Del Patio a Marte %s (%s, compilado %s)\nSistema: %s\nProcesador: %s, %u hilos\nMemoria: %.1f GB\n", IG_VERSION,
#ifdef _WIN32
        "Windows x64",
#else
        "Linux x64",
#endif
        __DATE__, os.c_str(), cpu.c_str(), std::thread::hardware_concurrency(), ram);
    LOGI("Del Patio a Marte %s | %s | %s, %u hilos | %.1f GB", IG_VERSION, os.c_str(), cpu.c_str(), std::thread::hardware_concurrency(), ram); LOGI("carpeta del usuario: %s", gUser.c_str());
    if (!getenv("IGNIS_SIN_VOLCADO")) { arm(); std::set_terminate(onTerminate); } gOnFatal = onFatal;
    if (!__builtin_cpu_supports("sse4.2") || !__builtin_cpu_supports("popcnt")) { alert("El procesador de esta PC es demasiado viejo para el juego (hace falta uno de 2010 en adelante, con SSE4.2).", "This PC's processor is too old for the game (it needs one from 2010 or later, with SSE4.2)."); code = 4; return false; }
    return true;
}
int systemLang() {
    int n = 0, r = 0; if (SDL_Locale** l = SDL_GetPreferredLocales(&n)) { if (n > 0 && l[0]->language) r = strcmp(l[0]->language, "es") != 0 && strcmp(l[0]->language, "C") != 0; SDL_free(l); } return r;
}
void startupFailed() {
    std::string err = SDL_GetError(), card, ver; int mj = 0, mn = 0; bool video = SDL_WasInit(SDL_INIT_VIDEO) || SDL_Init(SDL_INIT_VIDEO);
    if (video) {   // un contexto cualquiera dice que placa hay y hasta donde llega
        SDL_GL_ResetAttributes(); SDL_Window* w = SDL_CreateWindow("", 64, 64, SDL_WINDOW_OPENGL | SDL_WINDOW_HIDDEN); SDL_GLContext c = w ? SDL_GL_CreateContext(w) : nullptr;
        if (c) { SDL_GL_MakeCurrent(w, c); typedef const unsigned char*(
#ifdef _WIN32
            __stdcall
#endif
            * Gs)(unsigned); if (auto f = (Gs)SDL_GL_GetProcAddress("glGetString")) { if (auto s = f(0x1F01)) card = (const char*)s; if (auto s = f(0x1F02)) ver = (const char*)s; sscanf(ver.c_str(), "%d.%d", &mj, &mn); } SDL_GL_DestroyContext(c); }
        if (w) SDL_DestroyWindow(w);
    }
    LOGE("no arranco: %s | placa '%s' | OpenGL '%s'", err.c_str(), card.c_str(), ver.c_str());
    if (!video) { alert("No se pudo abrir la pantalla.\n\nDetalle: " + err, "The display could not be opened.\n\nDetails: " + err); return; }
    bool basic = card.empty() || card.find("GDI Generic") != std::string::npos; std::string que = card.empty() ? "?" : card;
    if (basic) alert("La PC no tiene instalado el controlador de la placa de video, o el que tiene no sirve para juegos (OpenGL).\n\nQué hacer: bajá el controlador desde la página del fabricante de tu placa, instalalo, reiniciá la PC y volvé a abrir el juego.\n\nDetalle: " + err,
        "This PC has no graphics driver installed, or the installed one cannot run games (OpenGL).\n\nWhat to do: download the driver from your graphics card maker's website, install it, restart the PC and open the game again.\n\nDetails: " + err);
    else if (mj * 10 + mn < 45) alert(strf("La placa de video de esta PC llega a OpenGL %d.%d y el juego necesita 4.5.\n\nPlaca: %s\n\nQué probar:\n1. Actualizar el controlador desde la página del fabricante de la placa.\n2. Si es una notebook con dos placas: Configuración > Sistema > Pantalla > Gráficos, y elegir «Alto rendimiento» para este juego.\nLas placas de 2015 en adelante suelen servir.", mj, mn, que.c_str()),
        strf("This PC's graphics card supports OpenGL %d.%d and the game needs 4.5.\n\nCard: %s\n\nWhat to try:\n1. Update the driver from the card maker's website.\n2. On a laptop with two graphics cards: Settings > System > Display > Graphics, and pick \"High performance\" for this game.\nCards from 2015 onwards usually work.", mj, mn, que.c_str()));
    else alert("El juego no pudo preparar la placa de video.\n\nPlaca: " + que + "\nOpenGL: " + ver + "\nDetalle: " + err + "\n\nProbá actualizar el controlador de la placa y volver a abrir el juego.", "The game could not set up the graphics card.\n\nCard: " + que + "\nOpenGL: " + ver + "\nDetails: " + err + "\n\nTry updating the graphics driver and opening the game again.");
}

} // namespace sys
} // namespace ig

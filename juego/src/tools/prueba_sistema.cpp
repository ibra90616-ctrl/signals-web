// Prueba de plat/system: arranca como el juego y falla a proposito. Uso: prueba_sistema <caso>
//   nada | memoria | nulo | pila | excepcion | abortar | interno | datos | hilo | placa (con MESA_GL_VERSION_OVERRIDE=3.3 simula una placa vieja)
#include "gfx/gl.h"
#include "plat/platform.h"
#include "plat/system.h"
using namespace ig;
static volatile int gN = 0;
__attribute__((noinline)) static int recursion(int n) { volatile char b[4096]; b[n % 4096] = (char)n; gN = gN + 1; int r = recursion(n + 1); return r + b[(n * 7) % 4096]; }
__attribute__((noinline)) static void escribir(volatile int* p) { *p = 42; }
int main(int argc, char** argv) {
    int code = 0; if (!sys::install(argc, argv, code)) return code;
    std::string c = argc > 1 ? argv[1] : "nada"; Platform p; WindowCfg w; w.title = "prueba"; w.w = 960; w.h = 540;
    if (c != "datos") { if (!p.init(w)) { sys::startupFailed(); return 1; } sys::note("Placa", p.gpu + " | OpenGL " + p.glver); Input in; for (int i = 0; i < 20; i++) { p.pump(in); glClearColor(.05f, .1f, .2f, 1); glClear(GL_COLOR_BUFFER_BIT); p.swap(); } }
    sys::note("Escena", "prueba de fallos: " + c); LOGI("caso %s | carpeta %s | prefDir %s", c.c_str(), sys::userDir().c_str(), p.prefDir.c_str());
    if (c == "memoria") escribir((volatile int*)0x1234); if (c == "nulo") { void (*volatile f)() = nullptr; f(); } if (c == "pila") return recursion(1); if (c == "excepcion") throw std::runtime_error("ejemplo de excepción sin atender"); if (c == "abortar") abort();
    if (c == "interno") IG_ASSERT(argc < 0); if (c == "datos") fs::init("/no/existe/"); if (c == "hilo") { std::thread t([] { escribir((volatile int*)0x5678); }); t.join(); }
    p.shutdown(); LOGI("fin normal"); return 0;
}

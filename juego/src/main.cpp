// Punto de entrada provisional: abre la ventana, crea el contexto y guarda una captura.
#include "plat/platform.h"
#include "gfx/device.h"
#include "gfx/mesh.h"
using namespace ig;
int main(int argc, char** argv) {
    Platform p; WindowCfg c; c.title = "Del Patio a Marte"; c.w = 640; c.h = 360; c.hidden = true;
    if (!p.init(c)) return 1;
    initDevice(); LOGI("GPU %s | GL %s | software %d", p.gpu.c_str(), p.glver.c_str(), p.software);
    glClearColor(.1f, .3f, .6f, 1); glClear(GL_COLOR_BUFFER_BIT);
    std::vector<u8> px(640 * 360 * 3); glPixelStorei(GL_PACK_ALIGNMENT, 1); glReadPixels(0, 0, 640, 360, GL_RGB, GL_UNSIGNED_BYTE, px.data()); LOGI("pixel %d %d %d", px[0], px[1], px[2]);
    p.shutdown(); return 0;
}

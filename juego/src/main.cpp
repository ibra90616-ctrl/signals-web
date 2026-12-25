#include "game/app.h"
#include "plat/system.h"
#include "plat/steam.h"
int main(int argc, char** argv) {
    int code = 0; if (!ig::sys::install(argc, argv, code)) return code;      // registro, informe de fallos, --version
    if (ig::Steam::get().restartIfNeeded(ig::sys::exeDir())) return 0;        // Steam lo vuelve a abrir
    return ig::App::get().run(argc, argv);
}

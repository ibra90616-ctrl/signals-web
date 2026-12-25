#include "gfx/gl.h"
#define X(P, N) PFNGL##P##PROC gl##N = nullptr;
IG_GL_FUNCS(X)
#undef X
namespace ig {
bool loadGL(void* (*gp)(const char*)) {
    bool ok = true;
#define X(P, N) gl##N = (PFNGL##P##PROC)gp("gl" #N); if (!gl##N) { LOGE("falta la funcion de OpenGL gl%s", #N); ok = false; }
    IG_GL_FUNCS(X)
#undef X
    return ok;
}
}

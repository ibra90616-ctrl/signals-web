#include "plat/platform.h"
#include "gfx/device.h"
#include <SDL3/SDL.h>

namespace ig {

bool Platform::init(const WindowCfg& c) {
    SDL_SetAppMetadata("Del Patio a Marte", "1.0", "ignis.delpatioamarte");
    SDL_SetHint(SDL_HINT_JOYSTICK_ALLOW_BACKGROUND_EVENTS, "0");
    if (!SDL_Init(SDL_INIT_VIDEO | SDL_INIT_GAMEPAD)) { LOGE("SDL: %s", SDL_GetError()); return false; }
    const char* bp = SDL_GetBasePath(); exeDir = bp ? bp : "./";
    char* pp = SDL_GetPrefPath("Ignis", "DelPatioAMarte"); prefDir = pp ? pp : "./"; SDL_free(pp);
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_MAJOR_VERSION, 4); SDL_GL_SetAttribute(SDL_GL_CONTEXT_MINOR_VERSION, 5);
    SDL_GL_SetAttribute(SDL_GL_CONTEXT_PROFILE_MASK, SDL_GL_CONTEXT_PROFILE_CORE);
    if (getenv("IGNIS_GLDEBUG")) SDL_GL_SetAttribute(SDL_GL_CONTEXT_FLAGS, SDL_GL_CONTEXT_DEBUG_FLAG);
    SDL_GL_SetAttribute(SDL_GL_DOUBLEBUFFER, 1); SDL_GL_SetAttribute(SDL_GL_DEPTH_SIZE, 0);
    SDL_WindowFlags f = SDL_WINDOW_OPENGL | SDL_WINDOW_RESIZABLE | SDL_WINDOW_HIGH_PIXEL_DENSITY;
    if (c.fullscreen) f |= SDL_WINDOW_FULLSCREEN; if (c.hidden) f |= SDL_WINDOW_HIDDEN;
    SDL_Window* win = SDL_CreateWindow(c.title.c_str(), c.w, c.h, f);
    if (!win) { LOGE("No se pudo crear la ventana: %s", SDL_GetError()); return false; }
    SDL_SetWindowMinimumSize(win, 960, 540); win_ = win;
    SDL_GLContext ctx = SDL_GL_CreateContext(win);
    if (!ctx) { LOGE("No se pudo crear el contexto OpenGL 4.5: %s", SDL_GetError()); return false; }
    ctx_ = (void*)ctx; SDL_GL_MakeCurrent(win, ctx);
    if (!loadGL([](const char* n) -> void* { return (void*)SDL_GL_GetProcAddress(n); })) return false;
    setVsync(c.vsync);
    gpu = (const char*)glGetString(GL_RENDERER); glver = (const char*)glGetString(GL_VERSION);
    software = gpu.find("llvmpipe") != std::string::npos || gpu.find("softpipe") != std::string::npos;
    LOGI("GPU: %s | %s", gpu.c_str(), glver.c_str());
    SDL_GetWindowSizeInPixels(win, &w, &h); scale = SDL_GetWindowDisplayScale(win); initDevice(); return true;
}
void Platform::shutdown() {
    closeAudio(); if (pad_) SDL_CloseGamepad((SDL_Gamepad*)pad_); pad_ = nullptr;
    if (ctx_) SDL_GL_DestroyContext((SDL_GLContext)ctx_); if (win_) SDL_DestroyWindow((SDL_Window*)win_); ctx_ = win_ = nullptr; SDL_Quit();
}
void Platform::swap() { SDL_GL_SwapWindow((SDL_Window*)win_); }
void Platform::show() { SDL_ShowWindow((SDL_Window*)win_); SDL_SyncWindow((SDL_Window*)win_); SDL_GetWindowSizeInPixels((SDL_Window*)win_, &w, &h); scale = SDL_GetWindowDisplayScale((SDL_Window*)win_); }
void Platform::capture(bool on) { SDL_SetWindowRelativeMouseMode((SDL_Window*)win_, on); }
void Platform::setFullscreen(bool on) { SDL_SetWindowFullscreen((SDL_Window*)win_, on); }
void Platform::setVsync(int v) { if (!SDL_GL_SetSwapInterval(v ? -1 : 0)) SDL_GL_SetSwapInterval(v ? 1 : 0); }
void Platform::setSize(int W, int H) { SDL_SetWindowSize((SDL_Window*)win_, W, H); }
void Platform::startText(bool on) { if (on) SDL_StartTextInput((SDL_Window*)win_); else SDL_StopTextInput((SDL_Window*)win_); }
void Platform::rumble(float lo, float hi, int ms) { if (pad_) SDL_RumbleGamepad((SDL_Gamepad*)pad_, (Uint16)(saturate(lo) * 65535), (Uint16)(saturate(hi) * 65535), (Uint32)ms); }
void Platform::openUrl(const char* u) { SDL_OpenURL(u); }
void* Platform::loadLib(const char* p) { return (void*)SDL_LoadObject(p); }
void* Platform::libSym(void* l, const char* n) { return (void*)SDL_LoadFunction((SDL_SharedObject*)l, n); }
void Platform::freeLib(void* l) { SDL_UnloadObject((SDL_SharedObject*)l); }

bool Platform::pump(Input& in) {
    in.clearEdges(); bool run = true; SDL_Event e; float dens = SDL_GetWindowPixelDensity((SDL_Window*)win_); if (dens <= 0) dens = 1;
    while (SDL_PollEvent(&e)) switch (e.type) {
        case SDL_EVENT_QUIT: run = false; break;
        case SDL_EVENT_WINDOW_FOCUS_LOST: focused_ = false; memset(in.down, 0, sizeof in.down); memset(in.mdown, 0, sizeof in.mdown); break;
        case SDL_EVENT_WINDOW_FOCUS_GAINED: focused_ = true; break;
        case SDL_EVENT_WINDOW_PIXEL_SIZE_CHANGED: SDL_GetWindowSizeInPixels((SDL_Window*)win_, &w, &h); scale = SDL_GetWindowDisplayScale((SDL_Window*)win_); break;
        case SDL_EVENT_KEY_DOWN: if (e.key.scancode < 512) { if (!e.key.repeat) in.pressed[e.key.scancode] = true; else if (e.key.scancode == SDL_SCANCODE_BACKSPACE || e.key.scancode == SDL_SCANCODE_DELETE || e.key.scancode == SDL_SCANCODE_LEFT || e.key.scancode == SDL_SCANCODE_RIGHT) in.pressed[e.key.scancode] = true; in.down[e.key.scancode] = true; } break;
        case SDL_EVENT_KEY_UP: if (e.key.scancode < 512) { in.down[e.key.scancode] = false; in.released[e.key.scancode] = true; } break;
        case SDL_EVENT_MOUSE_MOTION: in.mouse = {e.motion.x * dens, e.motion.y * dens}; in.dmouse += vec2(e.motion.xrel, e.motion.yrel); break;
        case SDL_EVENT_MOUSE_BUTTON_DOWN: if (e.button.button < 8) { in.mdown[e.button.button] = in.mpressed[e.button.button] = true; if (e.button.clicks == 2 && e.button.button == 1) in.dbl = true; } break;
        case SDL_EVENT_MOUSE_BUTTON_UP: if (e.button.button < 8) { in.mdown[e.button.button] = false; in.mreleased[e.button.button] = true; } break;
        case SDL_EVENT_MOUSE_WHEEL: in.wheel += e.wheel.y; break;
        case SDL_EVENT_TEXT_INPUT: in.text += e.text.text; break;
        case SDL_EVENT_GAMEPAD_ADDED: if (!pad_) { pad_ = SDL_OpenGamepad(e.gdevice.which); in.hasPad = pad_ != nullptr; } break;
        case SDL_EVENT_GAMEPAD_REMOVED: if (pad_ && SDL_GetGamepadID((SDL_Gamepad*)pad_) == e.gdevice.which) { SDL_CloseGamepad((SDL_Gamepad*)pad_); pad_ = nullptr; in.hasPad = false; memset(in.pdown, 0, sizeof in.pdown); memset(in.axis, 0, sizeof in.axis); } break;
        case SDL_EVENT_GAMEPAD_BUTTON_DOWN: if (e.gbutton.button < 32) in.pdown[e.gbutton.button] = in.ppressed[e.gbutton.button] = true; break;
        case SDL_EVENT_GAMEPAD_BUTTON_UP: if (e.gbutton.button < 32) in.pdown[e.gbutton.button] = false; break;
        default: break;
    }
    if (pad_) for (int i = 0; i < 6; i++) { float v = SDL_GetGamepadAxis((SDL_Gamepad*)pad_, (SDL_GamepadAxis)i) / 32767.f; float dz = i < 4 ? 0.14f : 0.04f; in.axis[i] = std::fabs(v) < dz ? 0.f : (v - (v > 0 ? dz : -dz)) / (1 - dz); }
    return run;
}

void Platform::audioCb(void* self, void* st, int need, int) {
    auto* p = (Platform*)self; int fr = need / (int)(2 * sizeof(float));
    while (fr > 0) { int n = minv(fr, 1024); p->abuf_.assign((size_t)n * 2, 0.f); p->acb_(p->abuf_.data(), n, p->auser_); SDL_PutAudioStreamData((SDL_AudioStream*)st, p->abuf_.data(), n * 2 * (int)sizeof(float)); fr -= n; }
}
bool Platform::openAudio(void (*cb)(float*, int, void*), void* user) {
    if (!SDL_InitSubSystem(SDL_INIT_AUDIO)) { LOGW("sin audio: %s", SDL_GetError()); return false; }
    acb_ = cb; auser_ = user; SDL_AudioSpec s{SDL_AUDIO_F32, 2, 48000};
    SDL_AudioStream* st = SDL_OpenAudioDeviceStream(SDL_AUDIO_DEVICE_DEFAULT_PLAYBACK, &s, [](void* u, SDL_AudioStream* a, int n, int t) { audioCb(u, a, n, t); }, this);
    if (!st) { LOGW("sin audio: %s", SDL_GetError()); return false; }
    audio_ = st; SDL_ResumeAudioStreamDevice(st); return true;
}
void Platform::closeAudio() { if (audio_) SDL_DestroyAudioStream((SDL_AudioStream*)audio_); audio_ = nullptr; }

} // namespace ig
